#!/usr/bin/env python3
"""Render real macOS upterm window frames into:
1. Rounded-corner live animated WebP (for website 3D CSS HeroMacShowcase)
2. Stereoscopic 3D tilted rounded mockup animated WebP (for README hero_dark/light.webp)
3. Crisp rounded still WebP (for step-by-step DMG install & scene captures)

Supports Pillow (high-precision supersampled AA + true 3D projective perspective)
with an automatic pure-ffmpeg fallback when Pillow is unavailable.
"""

import argparse
import glob
import math
import os
import shutil
import subprocess
import sys
import tempfile

try:
    from PIL import Image, ImageDraw, ImageFilter
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


def solve_perspective_coeffs(src_pts, dst_pts):
    """Return 8-tuple mapping dst (x, y) -> src (u, v) for PIL Image.Transform.PERSPECTIVE."""
    matrix = []
    rhs = []
    for (u, v), (x, y) in zip(src_pts, dst_pts):
        matrix.append([x, y, 1.0, 0.0, 0.0, 0.0, -u * x, -u * y])
        rhs.append(u)
        matrix.append([0.0, 0.0, 0.0, x, y, 1.0, -v * x, -v * y])
        rhs.append(v)

    n = 8
    # Gaussian elimination with partial pivoting
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(matrix[r][col]))
        matrix[col], matrix[piv] = matrix[piv], matrix[col]
        rhs[col], rhs[piv] = rhs[piv], rhs[col]
        div = matrix[col][col]
        if abs(div) < 1e-12:
            raise ValueError("Singular perspective matrix")
        for j in range(col, n):
            matrix[col][j] /= div
        rhs[col] /= div
        for r in range(n):
            if r == col:
                continue
            factor = matrix[r][col]
            for j in range(col, n):
                matrix[r][j] -= factor * matrix[col][j]
            rhs[r] -= factor * rhs[col]
    return tuple(rhs)


def project_3d_quad(w, h, rot_y_deg=-8.5, rot_x_deg=4.2, focal=1900.0, cx=0.0, cy=0.0, scale=1.0):
    """Project a centered WxH rectangle in 3D with Y and X rotations into 2D screen coords."""
    ry = math.radians(rot_y_deg)
    rx = math.radians(rot_x_deg)
    cos_y, sin_y = math.cos(ry), math.sin(ry)
    cos_x, sin_x = math.cos(rx), math.sin(rx)

    hw, hh = w / 2.0, h / 2.0
    corners_3d = [(-hw, -hh, 0.0), (hw, -hh, 0.0), (hw, hh, 0.0), (-hw, hh, 0.0)]
    pts = []
    for x, y, z in corners_3d:
        # Rotate Y then X (matching CSS rotateY then rotateX feel)
        x1 = x * cos_y + z * sin_y
        z1 = -x * sin_y + z * cos_y
        y2 = y * cos_x - z1 * sin_x
        z2 = y * sin_x + z1 * cos_x
        persp = focal / (focal + z2)
        pts.append((cx + x1 * persp * scale, cy + y2 * persp * scale))
    return pts


def make_rounded_mask(width, height, radius, supersample=4):
    """Create a smooth antialiased rounded-rectangle alpha mask."""
    sw, sh, sr = width * supersample, height * supersample, radius * supersample
    mask = Image.new("L", (sw, sh), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle([0, 0, sw - 1, sh - 1], radius=sr, fill=255)
    return mask.resize((width, height), Image.Resampling.LANCZOS)


def trim_outer_transparent(img):
    """Trim fully transparent margins (e.g. macOS screencapture shadow padding) cleanly."""
    rgba = img.convert("RGBA")
    bbox = rgba.getbbox()
    if bbox:
        return rgba.crop(bbox)
    return rgba


def render_rounded_frame_pil(img, target_w=1120, radius=20, mode="dark"):
    rgba = trim_outer_transparent(img)
    ow, oh = rgba.size
    target_h = int(round(oh * (target_w / float(ow))))
    target_h = target_h + (target_h % 2)
    resized = rgba.resize((target_w, target_h), Image.Resampling.LANCZOS)

    mask = make_rounded_mask(target_w, target_h, radius)
    out = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    out.paste(resized, (0, 0), mask)

    # Subtle crisp 1px rim highlight around the rounded macOS window
    rim = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(rim)
    rim_col = (255, 255, 255, 46) if mode == "dark" else (18, 20, 26, 36)
    draw.rounded_rectangle([0, 0, target_w - 1, target_h - 1], radius=radius, outline=rim_col, width=1)
    out = Image.alpha_composite(out, rim)
    return out


def prepare_3d_static_layers_pil(frame_w, frame_h, mode="dark"):
    """Precompute static 3D shadow, machined edge rail, bezel mask, and glass glare layers."""
    canvas_w = 1240
    # Keep proportional height with generous floating margins for 3D perspective + shadow
    screen_w = 1020
    screen_h = int(round(frame_h * (screen_w / float(frame_w))))
    screen_h = screen_h + (screen_h % 2)
    canvas_h = max(720, screen_h + 150)
    canvas_h = canvas_h + (canvas_h % 2)

    cx = canvas_w * 0.495
    cy = canvas_h * 0.475

    # Front rounded screen quad (tilted like Milo hero showcase)
    front_pts = project_3d_quad(screen_w, screen_h, rot_y_deg=-8.2, rot_x_deg=4.2, focal=1850.0, cx=cx, cy=cy)
    # Bezel slightly larger around screen
    bezel_pad = 8
    bezel_pts = project_3d_quad(screen_w + bezel_pad * 2, screen_h + bezel_pad * 2, rot_y_deg=-8.2, rot_x_deg=4.2, focal=1850.0, cx=cx, cy=cy)
    # Machined 3D metallic edge rail behind & shifted slightly right/down for physical thickness
    edge_pts = project_3d_quad(screen_w + bezel_pad * 2 + 4, screen_h + bezel_pad * 2 + 4, rot_y_deg=-8.2, rot_x_deg=4.2, focal=1850.0, cx=cx + 10.0, cy=cy + 8.0)

    src_screen = [(0, 0), (screen_w, 0), (screen_w, screen_h), (0, screen_h)]
    src_bezel = [(0, 0), (screen_w + bezel_pad * 2, 0), (screen_w + bezel_pad * 2, screen_h + bezel_pad * 2), (0, screen_h + bezel_pad * 2)]

    screen_coeffs = solve_perspective_coeffs(src_screen, front_pts)
    bezel_coeffs = solve_perspective_coeffs(src_bezel, bezel_pts)
    edge_coeffs = solve_perspective_coeffs(src_bezel, edge_pts)

    bw = screen_w + bezel_pad * 2
    bh = screen_h + bezel_pad * 2

    # 1. Soft ambient floating drop shadow
    base = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    shadow_flat = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow_flat)
    sh_col = (0, 0, 0, 140) if mode == "dark" else (12, 16, 24, 68)
    sd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=26, fill=sh_col)
    shadow_pts = project_3d_quad(bw, bh, rot_y_deg=-8.2, rot_x_deg=4.2, focal=1850.0, cx=cx + 14.0, cy=cy + 30.0, scale=0.985)
    shadow_coeffs = solve_perspective_coeffs(src_bezel, shadow_pts)
    shadow_layer = shadow_flat.transform((canvas_w, canvas_h), Image.Transform.PERSPECTIVE, shadow_coeffs, Image.Resampling.BICUBIC)
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=22))
    base = Image.alpha_composite(base, shadow_layer)

    # Subtle ambient floor ellipse aura (matching Milo .hero-phone-aura)
    aura = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    ad = ImageDraw.Draw(aura)
    aura_y = int(max(p[1] for p in front_pts)) + 16
    aura_col = (255, 255, 255, 24) if mode == "dark" else (16, 18, 24, 28)
    ad.ellipse([int(canvas_w * 0.14), aura_y - 16, int(canvas_w * 0.86), aura_y + 22], fill=aura_col)
    aura = aura.filter(ImageFilter.GaussianBlur(radius=18))
    base = Image.alpha_composite(base, aura)

    # 2. Machined 3D metallic edge rail
    edge_flat = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    edge_mask = make_rounded_mask(bw, bh, 26)
    edge_grad = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    eg_draw = ImageDraw.Draw(edge_grad)
    for y in range(bh):
        t = y / float(max(1, bh - 1))
        if mode == "dark":
            v = int(66 - 30 * math.sin(t * math.pi * 0.85))
            col = (v, v + 2, v + 8, 255)
        else:
            v = int(94 - 38 * math.sin(t * math.pi * 0.85))
            col = (v, v + 2, v + 8, 255)
        eg_draw.line([(0, y), (bw, y)], fill=col)
    edge_flat.paste(edge_grad, (0, 0), edge_mask)
    edge_warped = edge_flat.transform((canvas_w, canvas_h), Image.Transform.PERSPECTIVE, edge_coeffs, Image.Resampling.BICUBIC)
    base = Image.alpha_composite(base, edge_warped)

    # 3. Front machined bezel chassis
    bezel_flat = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    bezel_mask = make_rounded_mask(bw, bh, 25)
    bezel_fill = Image.new("RGBA", (bw, bh), (24, 25, 30, 255) if mode == "dark" else (34, 36, 42, 255))
    bezel_flat.paste(bezel_fill, (0, 0), bezel_mask)
    bd = ImageDraw.Draw(bezel_flat)
    rim_col = (255, 255, 255, 72) if mode == "dark" else (255, 255, 255, 90)
    bd.rounded_rectangle([1, 1, bw - 2, bh - 2], radius=24, outline=rim_col, width=2)
    bezel_warped = bezel_flat.transform((canvas_w, canvas_h), Image.Transform.PERSPECTIVE, bezel_coeffs, Image.Resampling.BICUBIC)
    base = Image.alpha_composite(base, bezel_warped)

    # 4. Precompute screen rounded mask & subtle diagonal glass glare overlay
    screen_mask = make_rounded_mask(screen_w, screen_h, 19)
    glare_flat = Image.new("RGBA", (screen_w, screen_h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glare_flat)
    # Soft diagonal light sweep across top-left quarter
    for x in range(0, screen_w, 2):
        # Diagonal band centered near top-left
        nx = x / float(screen_w)
        if nx < 0.62:
            alpha = int(max(0.0, (1.0 - nx / 0.62) ** 2) * (24 if mode == "dark" else 18))
            if alpha > 0:
                gd.line([(x, 0), (x - int(screen_h * 0.45), screen_h)], fill=(255, 255, 255, alpha), width=2)
    glare_masked = Image.new("RGBA", (screen_w, screen_h), (0, 0, 0, 0))
    glare_masked.paste(glare_flat, (0, 0), screen_mask)
    glare_warped = glare_masked.transform((canvas_w, canvas_h), Image.Transform.PERSPECTIVE, screen_coeffs, Image.Resampling.BICUBIC)

    return {
        "canvas_size": (canvas_w, canvas_h),
        "screen_size": (screen_w, screen_h),
        "screen_mask": screen_mask,
        "screen_coeffs": screen_coeffs,
        "base": base,
        "glare": glare_warped,
    }


def render_3d_frame_pil(img, layers):
    rgba = trim_outer_transparent(img)
    sw, sh = layers["screen_size"]
    resized = rgba.resize((sw, sh), Image.Resampling.LANCZOS)
    rounded = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    rounded.paste(resized, (0, 0), layers["screen_mask"])
    warped = rounded.transform(
        layers["canvas_size"],
        Image.Transform.PERSPECTIVE,
        layers["screen_coeffs"],
        Image.Resampling.BICUBIC,
    )
    out = Image.alpha_composite(layers["base"], warped)
    out = Image.alpha_composite(out, layers["glare"])
    return out


def encode_webp_anim(frame_dir, out_path, fps=8, quality=80, max_bytes=2200000):
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    for q in [quality, max(62, quality - 10), max(50, quality - 20)]:
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-framerate", str(fps),
            "-i", os.path.join(frame_dir, "f_%04d.png"),
            "-c:v", "libwebp_anim",
            "-loop", "0",
            "-preset", "picture",
            "-quality", str(q),
            "-compression_level", "5",
            out_path,
        ]
        subprocess.run(cmd, check=True)
        sz = os.path.getsize(out_path)
        if sz <= max_bytes:
            return sz, q
    return os.path.getsize(out_path), 50


def encode_single_webp_ffmpeg(src_png, out_path, target_w=1440, radius=18, quality=88):
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    if HAS_PIL:
        im = Image.open(src_png)
        rgba = trim_outer_transparent(im)
        ow, oh = rgba.size
        w = min(ow, target_w)
        w = w - (w % 2)
        h = int(round(oh * (w / float(ow))))
        h = h - (h % 2)
        resized = rgba.resize((w, h), Image.Resampling.LANCZOS)
        if radius > 0:
            mask = make_rounded_mask(w, h, radius)
            out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            out.paste(resized, (0, 0), mask)
            resized = out
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
            tmp_png = tf.name
        try:
            resized.save(tmp_png, "PNG")
            subprocess.run([
                "ffmpeg", "-y", "-v", "error",
                "-i", tmp_png,
                "-c:v", "libwebp",
                "-quality", str(quality),
                "-compression_level", "6",
                out_path,
            ], check=True)
        finally:
            if os.path.exists(tmp_png):
                os.remove(tmp_png)
    else:
        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-i", src_png,
            "-vf", f"scale='min({target_w},iw)':-2:flags=lanczos",
            "-c:v", "libwebp",
            "-quality", str(quality),
            "-compression_level", "6",
            out_path,
        ], check=True)


def ffmpeg_fallback_rounded_anim(frames, out_path, fps=8, target_w=1120, radius=20, quality=80):
    """Pure ffmpeg rounded-corner fallback if Pillow is absent."""
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="upterm_ff_")
    try:
        for idx, fp in enumerate(frames, 1):
            shutil.copy2(fp, os.path.join(tmp, f"f_{idx:04d}.png"))
        r = radius
        geq = (
            f"format=rgba,scale={target_w}:-2:flags=lanczos,"
            f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':"
            f"a='if(gt(abs(W/2-X),W/2-{r})*gt(abs(H/2-Y),H/2-{r}),"
            f"if(lte(hypot({r}-(W/2-abs(W/2-X)),{r}-(H/2-abs(H/2-Y))),{r}),255,0),255)'"
        )
        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-framerate", str(fps),
            "-i", os.path.join(tmp, "f_%04d.png"),
            "-vf", geq,
            "-c:v", "libwebp_anim",
            "-loop", "0",
            "-quality", str(quality),
            "-compression_level", "5",
            out_path,
        ], check=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description="Render rounded & 3D macOS upterm captures")
    ap.add_argument("--frames-dir", help="Directory containing sequential frame_*.png files")
    ap.add_argument("--still", help="Single PNG input to convert to rounded WebP")
    ap.add_argument("--out-still", help="Output WebP path for --still")
    ap.add_argument("--rounded-webp", help="Output clean rounded live animated WebP (for website 3D stage)")
    ap.add_argument("--mockup-webp", help="Output 3D tilted rounded mockup animated WebP (for README)")
    ap.add_argument("--mode", choices=["dark", "light"], default="dark")
    ap.add_argument("--fps", type=int, default=8)
    ap.add_argument("--width", type=int, default=1120)
    ap.add_argument("--radius", type=int, default=20)
    args = ap.parse_args()

    if args.still and args.out_still:
        encode_single_webp_ffmpeg(args.still, args.out_still, target_w=args.width, radius=args.radius)
        print(f"still -> {args.out_still} ({os.path.getsize(args.out_still)} B)")
        return

    if not args.frames_dir:
        ap.error("--frames-dir or --still is required")

    frames = sorted(glob.glob(os.path.join(args.frames_dir, "*.png")))
    if not frames:
        sys.exit(f"error: no PNG frames found in {args.frames_dir}")

    print(f"Processing {len(frames)} real macOS frames (PIL={HAS_PIL}, mode={args.mode}, fps={args.fps})...")

    if not HAS_PIL:
        if args.rounded_webp:
            ffmpeg_fallback_rounded_anim(frames, args.rounded_webp, fps=args.fps, target_w=args.width, radius=args.radius)
            print(f"rounded-webp (ffmpeg fallback) -> {args.rounded_webp} ({os.path.getsize(args.rounded_webp)} B)")
        if args.mockup_webp:
            ffmpeg_fallback_rounded_anim(frames, args.mockup_webp, fps=args.fps, target_w=args.width, radius=args.radius)
            print(f"mockup-webp (ffmpeg fallback) -> {args.mockup_webp} ({os.path.getsize(args.mockup_webp)} B)")
        return

    first = trim_outer_transparent(Image.open(frames[0]))
    fw, fh = first.size

    if args.rounded_webp:
        tmp_r = tempfile.mkdtemp(prefix="upterm_rnd_")
        try:
            for idx, fp in enumerate(frames, 1):
                im = Image.open(fp)
                out = render_rounded_frame_pil(im, target_w=args.width, radius=args.radius, mode=args.mode)
                out.save(os.path.join(tmp_r, f"f_{idx:04d}.png"), "PNG")
            sz, q = encode_webp_anim(tmp_r, args.rounded_webp, fps=args.fps, quality=82, max_bytes=1900000)
            print(f"rounded-webp -> {args.rounded_webp} ({sz} B, q={q}, frames={len(frames)})")
        finally:
            shutil.rmtree(tmp_r, ignore_errors=True)

    if args.mockup_webp:
        tmp_m = tempfile.mkdtemp(prefix="upterm_3d_")
        try:
            layers = prepare_3d_static_layers_pil(fw, fh, mode=args.mode)
            for idx, fp in enumerate(frames, 1):
                im = Image.open(fp)
                out = render_3d_frame_pil(im, layers)
                out.save(os.path.join(tmp_m, f"f_{idx:04d}.png"), "PNG")
            sz, q = encode_webp_anim(tmp_m, args.mockup_webp, fps=args.fps, quality=80, max_bytes=2200000)
            print(f"mockup-webp -> {args.mockup_webp} ({sz} B, q={q}, frames={len(frames)})")
        finally:
            shutil.rmtree(tmp_m, ignore_errors=True)


if __name__ == "__main__":
    main()
