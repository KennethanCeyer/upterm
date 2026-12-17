#!/usr/bin/env python3
"""Studio-grade 3D Cinema & Drop-Shadow Renderer for upterm hero mockups.

Renders real native upterm captures into:
1. Smoothly orbiting 3D README hero animated WebP (`hero_dark.webp`, `hero_light.webp`)
   with:
   - Physically accurate right-handed 3D camera projection (reclined display tilt + gentle yaw/roll orbit)
   - Multi-slice true 3D extruded anodized chassis (extruded strictly along true +Z depth, never backwards)
   - Physically accurate overhead-left studio directional drop shadow projected via ray-plane intersection
     through 4 ultra-soft Gaussian penumbra strata (zero clipping, zero banding, smooth dynamic response)
   - Choreographed smooth optical close-up pan & zoom showcasing each feature one by one
     (Splits -> Live Themes -> Local Agent & Guardrail -> Inline Media Lightbox & Fuzzy Search)
   - Minimal frosted-glass floating chapter pill (1px hairline border)
2. Clean rounded-corner live animated WebP (`hero_mac_live_dark.webp`, `hero_mac_live_light.webp`)
   for the interactive CSS 3D HeroMacShowcase on the website.
3. Crisp rounded still WebP (`--still`) for DMG install walkthroughs & scene captures.

Requires Pillow (+ optional numpy for accelerated compositing) with automatic ffmpeg fallback.
"""

import argparse
import concurrent.futures
import glob
import math
import os
import shutil
import subprocess
import sys
import tempfile

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import numpy as np
    HAS_NP = True
except ImportError:
    HAS_NP = False


# ---------------------------------------------------------------------------
# Easing & Math Helpers
# ---------------------------------------------------------------------------

def clamp01(t):
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    return t


def smootherstep(t):
    """Quintic C2-continuous S-curve (zero velocity & acceleration at ends)."""
    u = clamp01(t)
    return u * u * u * (u * (u * 6.0 - 15.0) + 10.0)


def lerp(a, b, t):
    return a + (b - a) * t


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


def rotate_point_3d(x, y, z, yaw_deg, pitch_deg, roll_deg=0.0):
    """Rotate 3D point in right-handed screen space (+X right, +Y down, +Z into screen).

    Sign convention:
      - yaw_deg < 0: left edge moves closer (-Z), right edge recedes (+Z),
                     back extrusion (+Z) shifts LEFT (-X).
      - pitch_deg < 0: top edge leans back away from viewer (+Z), bottom moves closer (-Z),
                       back extrusion (+Z) shifts DOWN (+Y) (natural reclined display!).
      - roll_deg: subtle Z-axis tilt.
    """
    rz = math.radians(roll_deg)
    ry = math.radians(yaw_deg)
    rx = math.radians(pitch_deg)

    # 1. Roll around Z
    cz, sz = math.cos(rz), math.sin(rz)
    x0 = x * cz - y * sz
    y0 = x * sz + y * cz
    z0 = z

    # 2. Yaw around Y
    cy, sy = math.cos(ry), math.sin(ry)
    x1 = x0 * cy + z0 * sy
    y1 = y0
    z1 = -x0 * sy + z0 * cy

    # 3. Pitch around X
    cx, sx = math.cos(rx), math.sin(rx)
    x2 = x1
    y2 = y1 * cx - z1 * sx
    z2 = y1 * sx + z1 * cx

    return (x2, y2, z2)


def project_point(p3d, focal, cx, cy, scale=1.0):
    """Perspective projection with camera at (0, 0, -focal) looking toward +Z."""
    x, y, z = p3d
    persp = focal / max(200.0, focal + z)
    return (cx + x * persp * scale, cy + y * persp * scale)


def quad_corners_3d(w, h, z_offset, yaw_deg, pitch_deg, roll_deg=0.0):
    hw, hh = w * 0.5, h * 0.5
    raw = [(-hw, -hh, z_offset), (hw, -hh, z_offset), (hw, hh, z_offset), (-hw, hh, z_offset)]
    return [rotate_point_3d(x, y, z, yaw_deg, pitch_deg, roll_deg) for (x, y, z) in raw]


def project_shadow_quad_3d(corners_3d, z_plane, light_dir, focal, cx, cy, scale=1.0, spread=1.0):
    """Project rotated 3D corners along studio light ray onto shadow-catcher plane z = z_plane.

    light_dir points FROM object TOWARD light source (e.g. (-0.18, -0.82, -0.54)).
    Shadow rays travel along -light_dir = (+0.18, +0.82, +0.54) -> down & gently right!
    Corners closer to camera (smaller z) are higher above z_plane so they cast longer, wider shadows.
    """
    lx, ly, lz = light_dir
    norm = math.sqrt(lx * lx + ly * ly + lz * lz) or 1.0
    # Ray direction from object corner toward backdrop plane (+Z)
    rx, ry, rz = -lx / norm, -ly / norm, -lz / norm
    rz = max(0.25, rz)

    pts_plane = []
    for (x, y, z) in corners_3d:
        dz = max(4.0, z_plane - z)
        t = dz / rz
        sx = x + rx * t
        sy = y + ry * t
        pts_plane.append((sx, sy, z_plane))

    # Optional subtle area-light angular spread around shadow centroid
    if abs(spread - 1.0) > 1e-4:
        mx = sum(p[0] for p in pts_plane) * 0.25
        my = sum(p[1] for p in pts_plane) * 0.25
        pts_plane = [(mx + (p[0] - mx) * spread, my + (p[1] - my) * spread, p[2]) for p in pts_plane]

    return [project_point(p, focal, cx, cy, scale=scale) for p in pts_plane]


# ---------------------------------------------------------------------------
# Mask, Typography & Frame Processing
# ---------------------------------------------------------------------------

def make_rounded_mask(width, height, radius, supersample=4):
    sw, sh, sr = width * supersample, height * supersample, radius * supersample
    mask = Image.new("L", (sw, sh), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle([0, 0, sw - 1, sh - 1], radius=sr, fill=255)
    return mask.resize((width, height), Image.Resampling.LANCZOS)


def trim_outer_transparent(img):
    rgba = img.convert("RGBA")
    bbox = rgba.getbbox()
    if bbox:
        return rgba.crop(bbox)
    return rgba


def load_font(size, bold=True):
    candidates = (
        [
            os.path.expanduser("~/.local/share/fonts/gilroy/Gilroy-Bold.ttf"),
            "/Library/Fonts/Gilroy-Bold.ttf",
            "/System/Library/Fonts/SFNS.ttf",
            "/System/Library/Fonts/HelveticaNeue.ttc",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            os.path.expanduser("~/.local/share/fonts/gilroy/Gilroy-Regular.ttf"),
            "/Library/Fonts/Gilroy-Regular.ttf",
            "/System/Library/Fonts/SFNS.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for fp in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def crop_optical_zoom(img_rgba, out_w, out_h, zoom=1.0, fx=0.5, fy=0.5):
    """High-precision subpixel optical pan & zoom inside native high-res frame.

    Uses full native resolution (e.g. 1520x906) so even 1.45x close-ups stay razor-sharp.
    fx, fy in [0, 1] specify the focal point of interest inside the source frame.
    """
    src_w, src_h = img_rgba.size
    zoom = max(1.0, float(zoom))

    # Maintain exact output aspect ratio while zooming smoothly around (fx, fy)
    target_ar = out_w / float(out_h)
    src_ar = src_w / float(src_h)
    if src_ar >= target_ar:
        base_h = float(src_h)
        base_w = base_h * target_ar
    else:
        base_w = float(src_w)
        base_h = base_w / target_ar

    crop_w = base_w / zoom
    crop_h = base_h / zoom

    # Clamp focal center so the crop box stays strictly inside the native frame
    cx = fx * src_w
    cy = fy * src_h
    x0 = max(0.0, min(src_w - crop_w, cx - crop_w * 0.5))
    y0 = max(0.0, min(src_h - crop_h, cy - crop_h * 0.5))
    x1 = x0 + crop_w
    y1 = y0 + crop_h

    return img_rgba.resize((out_w, out_h), Image.Resampling.LANCZOS, box=(x0, y0, x1, y1))


def render_rounded_frame_pil(img, target_w=1120, target_h=None, radius=18, mode="dark"):
    rgba = trim_outer_transparent(img)
    ow, oh = rgba.size
    if target_h is None:
        target_h = int(round(oh * (target_w / float(ow))))
        target_h = target_h + (target_h % 2)
    resized = crop_optical_zoom(rgba, target_w, target_h, zoom=1.0, fx=0.5, fy=0.5)

    mask = make_rounded_mask(target_w, target_h, radius)
    out = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    out.paste(resized, (0, 0), mask)

    # Crisp 1px specular rim hairline
    rim = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(rim)
    rim_col = (255, 255, 255, 42) if mode == "dark" else (15, 23, 42, 30)
    draw.rounded_rectangle([0, 0, target_w - 1, target_h - 1], radius=radius, outline=rim_col, width=1)
    return Image.alpha_composite(out, rim)


# ---------------------------------------------------------------------------
# Studio 3D Compositor (True Multi-Slice Chassis + Ray-Cast Layered Shadow)
# ---------------------------------------------------------------------------

class Studio3DComposer:
    """Reusable high-precision studio 3D mockup renderer with ray-cast soft shadows."""

    def __init__(self, canvas_w=1340, canvas_h=880, screen_w=906, screen_h=540, radius=16, mode="dark"):
        self.canvas_w = canvas_w
        self.canvas_h = canvas_h
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.radius = radius
        self.mode = mode
        self.focal = 3800.0
        # Studio overhead-front-left softbox key light (from object toward light):
        # casts soft, natural downward & gently rightward shadows (~18..48px drop)
        # that dynamically stretch under the closer/lifted 3D edge and hug the recessed edge.
        self.light_dir = (-0.13, -0.30, -0.945)

        self.screen_mask = make_rounded_mask(screen_w, screen_h, radius, supersample=4)
        self.src_quad = [(0, 0), (screen_w, 0), (screen_w, screen_h), (0, screen_h)]

        # Prebuild shadow template (white solid rounded rect; tinted per stratum)
        self.shadow_mask_flat = make_rounded_mask(screen_w, screen_h, radius + 1, supersample=3)

        # Prebuild 3D chassis slice textures (anodized aluminum / obsidian titanium)
        self.chassis_slices = self._build_chassis_slices()

        # Prebuild crisp 1px front chamfer rim (brighter top-left facing studio light)
        self.front_rim = self._build_front_rim()

        # Prebuild soft diagonal specular glare overlay (very subtle so text stays 100% crisp)
        self.glare_base = self._build_glare_map()

        # Fonts for floating glass chapter badge
        self.font_badge_num = load_font(13, bold=True)
        self.font_badge_txt = load_font(14, bold=True)

    def _build_chassis_slices(self):
        """Build 6 metallic depth slices extruded from z=+1.2 to z=+18.0 (true 3D optical thickness)."""
        slices = []
        w, h = self.screen_w + 2, self.screen_h + 2
        mask = make_rounded_mask(w, h, self.radius + 1, supersample=3)
        z_levels = [18.0, 14.6, 11.2, 7.8, 4.4, 1.2]
        for idx, z in enumerate(z_levels):
            t_depth = idx / float(max(1, len(z_levels) - 1))  # 0=back, 1=front
            grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            draw = ImageDraw.Draw(grad)
            for y in range(h):
                ny = y / float(max(1, h - 1))
                # Subtle brushed anodized sheen along the chassis perimeter
                sheen = 0.5 + 0.5 * math.cos((ny - 0.22) * math.pi * 1.1)
                if self.mode == "dark":
                    base_v = 30 + 34 * t_depth + 16 * sheen
                    col = (int(base_v), int(base_v + 2), int(base_v + 8), 255)
                else:
                    base_v = 144 + 48 * t_depth + 22 * sheen
                    col = (int(base_v), int(base_v + 4), int(base_v + 12), 255)
                draw.line([(0, y), (w, y)], fill=col)
            sl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            sl.paste(grad, (0, 0), mask)
            slices.append((z, w, h, sl))
        return slices

    def _build_front_rim(self):
        """Razor-thin 1px directional specular chamfer rim around the rounded screen."""
        w, h, r = self.screen_w, self.screen_h, self.radius
        # Draw on 2x supersampled canvas for silky 1px hairline
        sw, sh, sr = w * 2, h * 2, r * 2
        rim_hi = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        d = ImageDraw.Draw(rim_hi)
        if self.mode == "dark":
            # Subtle cool-white top-left highlight fading to refined slate border
            d.rounded_rectangle([0, 0, sw - 1, sh - 1], radius=sr, outline=(255, 255, 255, 76), width=2)
        else:
            d.rounded_rectangle([0, 0, sw - 1, sh - 1], radius=sr, outline=(15, 23, 42, 42), width=2)
        rim = rim_hi.resize((w, h), Image.Resampling.LANCZOS)

        # Modulate rim brightness with directional gradient (brighter top-left, softer bottom-right)
        if HAS_NP:
            arr = np.array(rim, dtype=np.float32)
            yy, xx = np.mgrid[0:h, 0:w]
            nx = xx / float(max(1, w - 1))
            ny = yy / float(max(1, h - 1))
            if self.mode == "dark":
                # Brightest at top-left (facing light), crisp 45% around rest
                gain = 0.45 + 0.55 * np.clip(1.0 - (nx * 0.55 + ny * 0.65), 0.0, 1.0)
            else:
                gain = 0.60 + 0.40 * np.clip(nx * 0.45 + ny * 0.55, 0.0, 1.0)
            arr[:, :, 3] = np.clip(arr[:, :, 3] * gain, 0.0, 255.0)
            rim = Image.fromarray(arr.astype(np.uint8), "RGBA")
        return rim

    def _build_glare_map(self):
        """Subtle glass sheen (max 5.5% alpha) so dark/light terminal typography stays razor crisp."""
        w, h = self.screen_w, self.screen_h
        if HAS_NP:
            yy, xx = np.mgrid[0:h, 0:w]
            nx = xx / float(max(1, w - 1))
            ny = yy / float(max(1, h - 1))
            # Soft studio softbox reflection in upper-left quadrant
            diag = np.clip(1.0 - (nx * 0.85 + ny * 1.15), 0.0, 1.0)
            peak = 16.0 if self.mode == "dark" else 13.0
            alpha = (diag ** 2.4) * peak
            arr = np.zeros((h, w, 4), dtype=np.uint8)
            arr[:, :, 0] = 255
            arr[:, :, 1] = 255
            arr[:, :, 2] = 255
            arr[:, :, 3] = np.clip(alpha, 0, 255).astype(np.uint8)
            raw = Image.fromarray(arr, "RGBA")
        else:
            raw = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            d = ImageDraw.Draw(raw)
            for x in range(0, w, 3):
                nx = x / float(w)
                if nx < 0.55:
                    a = int(((1.0 - nx / 0.55) ** 2.2) * (15 if self.mode == "dark" else 12))
                    if a > 0:
                        d.line([(x, 0), (x - int(h * 0.4), h)], fill=(255, 255, 255, a), width=3)
        out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        out.paste(raw, (0, 0), self.screen_mask)
        return out

    def _render_shadow_stratum(self, corners_3d, z_plane, blur_sigma, opacity, rgb, cx, cy, scale, spread=1.0):
        """Render one ray-cast 3D shadow stratum at optimal downsample ratio for silky blur & speed."""
        ds = 4 if blur_sigma >= 36 else (2 if blur_sigma >= 12 else 1)
        cw, ch = self.canvas_w // ds, self.canvas_h // ds
        dst_pts = project_shadow_quad_3d(
            corners_3d, z_plane, self.light_dir, self.focal, cx / ds, cy / ds, scale=scale / ds, spread=spread
        )
        coeffs = solve_perspective_coeffs(self.src_quad, dst_pts)
        warped_mask = self.shadow_mask_flat.transform(
            (cw, ch), Image.Transform.PERSPECTIVE, coeffs, Image.Resampling.BILINEAR
        )
        blurred = warped_mask.filter(ImageFilter.GaussianBlur(radius=blur_sigma / float(ds)))
        if ds > 1:
            blurred = blurred.resize((self.canvas_w, self.canvas_h), Image.Resampling.BICUBIC)

        if HAS_NP:
            a = (np.array(blurred, dtype=np.float32) * opacity).clip(0, 255).astype(np.uint8)
            layer = np.empty((self.canvas_h, self.canvas_w, 4), dtype=np.uint8)
            layer[:, :, 0] = rgb[0]
            layer[:, :, 1] = rgb[1]
            layer[:, :, 2] = rgb[2]
            layer[:, :, 3] = a
            return Image.fromarray(layer, "RGBA")
        else:
            a_scaled = blurred.point(lambda p: int(p * opacity))
            layer = Image.new("RGBA", (self.canvas_w, self.canvas_h), (rgb[0], rgb[1], rgb[2], 0))
            layer.putalpha(a_scaled)
            return layer

    def _render_ambient_glow_and_floor(self, front_pts, float_y, cx, cy):
        """Render subtle dark-mode separation backlight + soft elliptical floor shadow."""
        ds = 4
        cw, ch = self.canvas_w // ds, self.canvas_h // ds
        base = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))

        xs = [p[0] / ds for p in front_pts]
        ys = [p[1] / ds for p in front_pts]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        mid_x = (min_x + max_x) * 0.5
        span_x = (max_x - min_x)

        # 1. On dark GitHub (#0d1117), whisper-soft cool-neutral rim aura behind chassis
        if self.mode == "dark":
            halo = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            hd = ImageDraw.Draw(halo)
            pad_x = span_x * 0.02
            pad_y = (max_y - min_y) * 0.02
            hd.rounded_rectangle(
                [min_x - pad_x, min_y - pad_y, max_x + pad_x, max_y + pad_y],
                radius=10,
                fill=(148, 163, 184, 22),
            )
            halo = halo.filter(ImageFilter.GaussianBlur(radius=9))
            base = Image.alpha_composite(base, halo)

        # 2. Soft floor ambient ellipse resting cleanly below bottom edge
        floor_y = max_y + (22.0 - float_y * 0.35) / ds
        floor_rx = span_x * 0.42
        floor_ry = 16.0 / ds
        floor_cx = mid_x + 10.0 / ds
        f_col = (0, 0, 0, 95) if self.mode == "dark" else (15, 23, 42, 34)
        floor = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        fd = ImageDraw.Draw(floor)
        fd.ellipse(
            [floor_cx - floor_rx, floor_y - floor_ry, floor_cx + floor_rx, floor_y + floor_ry],
            fill=f_col,
        )
        floor = floor.filter(ImageFilter.GaussianBlur(radius=10))
        base = Image.alpha_composite(base, floor)

        return base.resize((self.canvas_w, self.canvas_h), Image.Resampling.BICUBIC)

    def _draw_callout_badge(self, canvas, badge_num, badge_text, opacity, anchor_x, anchor_y):
        """Render a minimal, ultra-crisp 1px-hairline frosted floating feature pill."""
        if opacity <= 0.02 or not badge_text:
            return canvas

        dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        nb = dummy.textbbox((0, 0), badge_num, font=self.font_badge_num)
        tb = dummy.textbbox((0, 0), badge_text, font=self.font_badge_txt)
        nw, nh = nb[2] - nb[0], nb[3] - nb[1]
        tw, th = tb[2] - tb[0], tb[3] - tb[1]

        pad_x = 14
        gap = 9
        pill_w = pad_x * 2 + nw + gap + 6 + gap + tw
        pill_h = 34
        r = 17

        # Render pill with its own soft drop shadow on a local patch
        margin = 24
        pw, ph = pill_w + margin * 2, pill_h + margin * 2
        patch = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))

        # Soft shadow beneath pill
        sh = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sh_col = (0, 0, 0, int(115 * opacity)) if self.mode == "dark" else (15, 23, 42, int(42 * opacity))
        sd.rounded_rectangle([margin + 2, margin + 6, margin + pill_w + 2, margin + pill_h + 6], radius=r, fill=sh_col)
        sh = sh.filter(ImageFilter.GaussianBlur(radius=9))
        patch = Image.alpha_composite(patch, sh)

        # Pill surface (1px hairline border)
        surf = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        pd = ImageDraw.Draw(surf)
        if self.mode == "dark":
            bg_col = (18, 19, 24, int(232 * opacity))
            bd_col = (255, 255, 255, int(46 * opacity))
            num_col = (161, 161, 170, int(255 * opacity))
            dot_col = (244, 244, 245, int(220 * opacity))
            txt_col = (244, 244, 245, int(255 * opacity))
        else:
            bg_col = (255, 255, 255, int(238 * opacity))
            bd_col = (15, 23, 42, int(34 * opacity))
            num_col = (100, 116, 139, int(255 * opacity))
            dot_col = (15, 23, 42, int(210 * opacity))
            txt_col = (15, 23, 42, int(255 * opacity))

        pd.rounded_rectangle([margin, margin, margin + pill_w, margin + pill_h], radius=r, fill=bg_col, outline=bd_col, width=1)

        # Text baseline centering
        tx = margin + pad_x
        cy_pill = margin + pill_h * 0.5
        pd.text((tx, cy_pill - nh * 0.5 - nb[1]), badge_num, font=self.font_badge_num, fill=num_col)
        tx += nw + gap
        # Crisp status dot
        pd.ellipse([tx, cy_pill - 3, tx + 6, cy_pill + 3], fill=dot_col)
        tx += 6 + gap
        pd.text((tx, cy_pill - th * 0.5 - tb[1]), badge_text, font=self.font_badge_txt, fill=txt_col)

        patch = Image.alpha_composite(patch, surf)

        # Composite onto main canvas (top-right aligned to anchor)
        px = int(round(anchor_x - pill_w - margin))
        py = int(round(anchor_y - margin))
        px = max(8, min(self.canvas_w - pw - 8, px))
        py = max(8, min(self.canvas_h - ph - 8, py))
        canvas.alpha_composite(patch, dest=(px, py))
        return canvas

    def render_frame(
        self,
        screen_rgba,
        yaw_deg=-5.5,
        pitch_deg=-4.5,
        roll_deg=-0.4,
        dolly_scale=1.0,
        float_y=0.0,
        zoom=1.0,
        fx=0.5,
        fy=0.5,
        badge_num="",
        badge_text="",
        badge_opacity=0.0,
    ):
        """Render one complete studio-grade 3D frame with physically accurate shadows & chassis."""
        cx = self.canvas_w * 0.492
        cy = self.canvas_h * 0.425 + float_y

        # 1. Exact 3D front quad corners (z = 0)
        front_corners_3d = quad_corners_3d(self.screen_w, self.screen_h, 0.0, yaw_deg, pitch_deg, roll_deg)
        front_pts = [project_point(p, self.focal, cx, cy, scale=dolly_scale) for p in front_corners_3d]
        screen_coeffs = solve_perspective_coeffs(self.src_quad, front_pts)

        # 2. Backdrop ambient separation + floor contact shadow
        canvas = self._render_ambient_glow_and_floor(front_pts, float_y, cx, cy)

        # 3. Physically accurate 3-stratum ray-cast directional studio drop shadow
        #    - Stratum C (wide velvety penumbra, backmost)
        #    - Stratum B (directional core key shadow)
        #    - Stratum A (tight close elevation shadow)
        if self.mode == "dark":
            sh_rgb = (0, 0, 0)
            strata = [
                (112.0, 44.0, 0.28, 1.02),
                (64.0, 22.0, 0.36, 1.00),
                (22.0, 9.0, 0.28, 0.994),
            ]
        else:
            # Cool studio slate shadow (Apple / Linear aesthetic over #ffffff)
            sh_rgb = (15, 23, 42)
            strata = [
                (108.0, 44.0, 0.105, 1.02),
                (62.0, 22.0, 0.145, 1.00),
                (20.0, 9.0, 0.095, 0.994),
            ]

        for z_plane, sigma, opacity, spread in strata:
            layer = self._render_shadow_stratum(
                front_corners_3d, z_plane, sigma, opacity, sh_rgb, cx, cy, dolly_scale, spread=spread
            )
            canvas.alpha_composite(layer)

        # 4. True 3D extruded anodized chassis slices (projected back -> front along +Z!)
        #    Compute tight bounding box around the 3D window so warping/compositing is 3x faster & lossless.
        all_x = [p[0] for p in front_pts]
        all_y = [p[1] for p in front_pts]
        bx0 = max(0, int(math.floor(min(all_x))) - 24)
        by0 = max(0, int(math.floor(min(all_y))) - 24)
        bx1 = min(self.canvas_w, int(math.ceil(max(all_x))) + 24)
        by1 = min(self.canvas_h, int(math.ceil(max(all_y))) + 24)
        bw_box, bh_box = bx1 - bx0, by1 - by0

        card_patch = Image.new("RGBA", (bw_box, bh_box), (0, 0, 0, 0))
        for z_off, sw, sh, slice_img in self.chassis_slices:
            c3d = quad_corners_3d(sw, sh, z_off, yaw_deg, pitch_deg, roll_deg)
            pts = [(px - bx0, py - by0) for (px, py) in (project_point(p, self.focal, cx, cy, scale=dolly_scale) for p in c3d)]
            src_s = [(0, 0), (sw, 0), (sw, sh), (0, sh)]
            coeffs_s = solve_perspective_coeffs(src_s, pts)
            warped_s = slice_img.transform(
                (bw_box, bh_box), Image.Transform.PERSPECTIVE, coeffs_s, Image.Resampling.BILINEAR
            )
            card_patch.alpha_composite(warped_s)

        # 5. Crisp optical pan/zoom inside the rounded screen viewport
        cropped = crop_optical_zoom(screen_rgba, self.screen_w, self.screen_h, zoom=zoom, fx=fx, fy=fy)
        rounded = Image.new("RGBA", (self.screen_w, self.screen_h), (0, 0, 0, 0))
        rounded.paste(cropped, (0, 0), self.screen_mask)

        # Subtle glass sheen + 1px directional specular chamfer rim
        rounded.alpha_composite(self.glare_base)
        rounded.alpha_composite(self.front_rim)

        # High-quality BICUBIC perspective warp onto front 3D plane (in tight patch)
        local_front_pts = [(px - bx0, py - by0) for (px, py) in front_pts]
        local_screen_coeffs = solve_perspective_coeffs(self.src_quad, local_front_pts)
        warped_screen = rounded.transform(
            (bw_box, bh_box), Image.Transform.PERSPECTIVE, local_screen_coeffs, Image.Resampling.BICUBIC
        )
        card_patch.alpha_composite(warped_screen)
        canvas.alpha_composite(card_patch, dest=(bx0, by0))

        # 6. Optional minimal floating glass chapter badge (anchored near top-right corner of 3D card)
        if badge_text and badge_opacity > 0.02:
            tr_x, tr_y = front_pts[1]
            canvas = self._draw_callout_badge(
                canvas,
                badge_num,
                badge_text,
                badge_opacity,
                anchor_x=tr_x + 12.0,
                anchor_y=tr_y - 16.0,
            )

        return canvas


# ---------------------------------------------------------------------------
# Multi-Feature Storyboard Director (Real Native upterm Captures)
# ---------------------------------------------------------------------------

def load_webp_frames(path, indices=None):
    """Decode requested frame indices from an animated WebP into RGBA PIL Images."""
    im = Image.open(path)
    total = getattr(im, "n_frames", 1)
    if indices is None:
        indices = list(range(total))
    out = []
    for idx in indices:
        clamped = max(0, min(total - 1, idx))
        im.seek(clamped)
        out.append(im.convert("RGBA").copy())
    return out


def blend_rgba(img_a, img_b, t):
    if t <= 0.001:
        return img_a
    if t >= 0.999:
        return img_b
    if img_a.size != img_b.size:
        img_b = img_b.resize(img_a.size, Image.Resampling.LANCZOS)
    return Image.blend(img_a, img_b, clamp01(t))


class FlatStudioComposer:
    """Crisp, calm, zero-crop, zero-zoom elevated macOS window studio renderer for README heroes.

    Renders the full 14:9 native macOS Retina capture 1:1 (no perspective blur, no inner zoom,
    no cropping, no camera wobble) on a transparent canvas with a soft multi-layer studio
    drop shadow, 1px specular border rim, and a minimal chapter pill sitting cleanly above
    the window chrome without overlapping any terminal content.
    """

    def __init__(self, canvas_w=1200, canvas_h=796, screen_w=1080, screen_h=694, radius=18, mode="dark"):
        self.canvas_w = canvas_w
        self.canvas_h = canvas_h
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.radius = radius
        self.mode = mode
        self.ox = (canvas_w - screen_w) // 2
        self.oy = 46

        self.screen_mask = make_rounded_mask(screen_w, screen_h, radius, supersample=4)
        self.front_rim = self._build_front_rim()
        self.base_shadow = self._build_base_shadow()
        self.font_badge_num = load_font(12, bold=True)
        self.font_badge_txt = load_font(13, bold=True)

    def _build_front_rim(self):
        w, h, r = self.screen_w, self.screen_h, self.radius
        sw, sh, sr = w * 2, h * 2, r * 2
        rim_hi = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        d = ImageDraw.Draw(rim_hi)
        col = (255, 255, 255, 44) if self.mode == "dark" else (15, 23, 42, 30)
        d.rounded_rectangle([0, 0, sw - 1, sh - 1], radius=sr, outline=col, width=2)
        return rim_hi.resize((w, h), Image.Resampling.LANCZOS)

    def _build_base_shadow(self):
        base = Image.new("RGBA", (self.canvas_w, self.canvas_h), (0, 0, 0, 0))
        x0, y0 = self.ox, self.oy
        x1, y1 = x0 + self.screen_w, y0 + self.screen_h

        if self.mode == "dark":
            # Subtle separation aura on GitHub dark (#0d1117)
            aura = Image.new("RGBA", (self.canvas_w, self.canvas_h), (0, 0, 0, 0))
            ad = ImageDraw.Draw(aura)
            ad.rounded_rectangle([x0 - 2, y0 - 2, x1 + 2, y1 + 2], radius=self.radius + 2, fill=(148, 163, 184, 18))
            aura = aura.filter(ImageFilter.GaussianBlur(radius=10))
            base = Image.alpha_composite(base, aura)
            strata = [
                (0, 18, 22, (0, 0, 0, 102)),
                (0, 9, 11, (0, 0, 0, 118)),
                (0, 3, 4, (0, 0, 0, 96)),
            ]
        else:
            strata = [
                (0, 18, 22, (15, 23, 42, 32)),
                (0, 9, 11, (15, 23, 42, 38)),
                (0, 3, 4, (15, 23, 42, 24)),
            ]

        for dx, dy, blur_r, fill_col in strata:
            sh = Image.new("RGBA", (self.canvas_w, self.canvas_h), (0, 0, 0, 0))
            sd = ImageDraw.Draw(sh)
            sd.rounded_rectangle(
                [x0 + dx, y0 + dy, x1 + dx, y1 + dy],
                radius=self.radius,
                fill=fill_col,
            )
            sh = sh.filter(ImageFilter.GaussianBlur(radius=blur_r))
            base = Image.alpha_composite(base, sh)

        return base

    def _draw_top_pill(self, canvas, badge_num, badge_text, opacity):
        if opacity <= 0.02 or not badge_text:
            return canvas

        dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        nb = dummy.textbbox((0, 0), badge_num, font=self.font_badge_num)
        tb = dummy.textbbox((0, 0), badge_text, font=self.font_badge_txt)
        nw, nh = nb[2] - nb[0], nb[3] - nb[1]
        tw, th = tb[2] - tb[0], tb[3] - tb[1]

        pad_x = 12
        gap = 8
        pill_w = pad_x * 2 + nw + gap + 5 + gap + tw
        pill_h = 28
        r = 14

        surf = Image.new("RGBA", (pill_w + 2, pill_h + 2), (0, 0, 0, 0))
        pd = ImageDraw.Draw(surf)
        if self.mode == "dark":
            bg_col = (20, 20, 22, int(235 * opacity))
            bd_col = (255, 255, 255, int(44 * opacity))
            num_col = (161, 161, 170, int(255 * opacity))
            dot_col = (244, 244, 245, int(210 * opacity))
            txt_col = (244, 244, 245, int(255 * opacity))
        else:
            bg_col = (255, 255, 255, int(242 * opacity))
            bd_col = (15, 23, 42, int(34 * opacity))
            num_col = (100, 116, 139, int(255 * opacity))
            dot_col = (15, 23, 42, int(200 * opacity))
            txt_col = (15, 23, 42, int(255 * opacity))

        pd.rounded_rectangle([0, 0, pill_w, pill_h], radius=r, fill=bg_col, outline=bd_col, width=1)
        tx = pad_x
        cy_pill = pill_h * 0.5
        pd.text((tx, cy_pill - nh * 0.5 - nb[1]), badge_num, font=self.font_badge_num, fill=num_col)
        tx += nw + gap
        pd.ellipse([tx, cy_pill - 2.5, tx + 5, cy_pill + 2.5], fill=dot_col)
        tx += 5 + gap
        pd.text((tx, cy_pill - th * 0.5 - tb[1]), badge_text, font=self.font_badge_txt, fill=txt_col)

        px = self.ox + self.screen_w - pill_w
        py = 8  # Sits cleanly 10px above oy=46 (never overlaps window chrome)
        canvas.alpha_composite(surf, dest=(px, py))
        return canvas

    def render_frame(self, screen_rgba, badge_num="", badge_text="", badge_opacity=0.0):
        canvas = self.base_shadow.copy()
        # 1:1 full-frame resize (zero crop, zero zoom, zero perspective warp)
        resized = screen_rgba.resize((self.screen_w, self.screen_h), Image.Resampling.LANCZOS)
        rounded = Image.new("RGBA", (self.screen_w, self.screen_h), (0, 0, 0, 0))
        rounded.paste(resized, (0, 0), self.screen_mask)
        rounded.alpha_composite(self.front_rim)
        canvas.alpha_composite(rounded, dest=(self.ox, self.oy))
        if badge_text and badge_opacity > 0.02:
            canvas = self._draw_top_pill(canvas, badge_num, badge_text, badge_opacity)
        return canvas


def build_macos_storyboard_timeline(assets_dir, mode="dark", fps=10):
    """Build a calm, razor-sharp, zero-crop 12.8s seamless-looping showcase from 1120x720 macOS Retina captures.

    Zero zoom-in/out, zero cropping, and zero 3D camera wobble so every monospace glyph,
    1px hairline border, Remix Icon, and telemetry sparkline remains 100% intact and readable.
    """
    suf = "dark" if mode == "dark" else "light"
    p_live = os.path.join(assets_dir, f"hero_mac_live_{suf}.webp")
    p_split = os.path.join(assets_dir, f"hero_mac_split_{suf}.webp")
    p_themes = os.path.join(assets_dir, f"hero_mac_themes_{suf}.webp")
    p_typo = os.path.join(assets_dir, f"hero_mac_typography_{suf}.webp")
    p_agent = os.path.join(assets_dir, f"hero_mac_agent_{suf}.webp")
    p_search = os.path.join(assets_dir, f"hero_mac_search_{suf}.webp")

    if not os.path.exists(p_live):
        alt_live = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(assets_dir))), "website", "public", "images", f"hero_mac_live_{suf}.webp")
        if os.path.exists(alt_live):
            p_live = alt_live

    live_im = Image.open(p_live)
    n_live = getattr(live_im, "n_frames", 1)
    # Use full real-time live sequence smoothly across 36 frames
    live_idxs = [int(round(i * max(0, n_live - 1) / 35.0)) for i in range(36)]
    live_seq = load_webp_frames(p_live, live_idxs)

    split_img = load_webp_frames(p_split, [0])[0]
    themes_img = load_webp_frames(p_themes, [0])[0]
    typo_img = load_webp_frames(p_typo, [0])[0] if os.path.exists(p_typo) else themes_img
    agent_img = load_webp_frames(p_agent, [0])[0]
    search_img = load_webp_frames(p_search, [0])[0]

    timeline = []

    def badge_env(i, total_n, fade_frames=3):
        if i < fade_frames:
            return smootherstep((i + 1) / float(fade_frames + 1))
        if i >= total_n - fade_frames:
            return smootherstep((total_n - i) / float(fade_frames + 1))
        return 1.0

    # --- Chapter 0: 01 · Live Terminal & Telemetry (36 frames, 3.6s, completely steady & uncropped) ---
    n0 = 36
    for i in range(n0):
        img = live_seq[i]
        if i >= n0 - 4:
            cf = smootherstep((i - (n0 - 4) + 1) / 5.0)
            img = blend_rgba(img, split_img, cf)
        timeline.append({
            "img": img,
            "badge_num": "01",
            "badge_text": "Shell & Live Telemetry",
            "badge_opacity": badge_env(i, n0),
        })

    # --- Chapter 1: 02 · Nested Splits (22 frames, 2.2s) ---
    n1 = 22
    for i in range(n1):
        img = split_img
        if i >= n1 - 4:
            cf = smootherstep((i - (n1 - 4) + 1) / 5.0)
            img = blend_rgba(img, themes_img, cf)
        timeline.append({
            "img": img,
            "badge_num": "02",
            "badge_text": "Nested Splits",
            "badge_opacity": badge_env(i, n1),
        })

    # --- Chapter 2: 03 · Tabbed Settings & Themes (24 frames, 2.4s) ---
    n2 = 24
    for i in range(n2):
        if i < 10:
            img = themes_img
        elif i < 14:
            img = blend_rgba(themes_img, typo_img, smootherstep((i - 9) / 5.0))
        else:
            img = typo_img
        if i >= n2 - 4:
            cf = smootherstep((i - (n2 - 4) + 1) / 5.0)
            img = blend_rgba(img, agent_img, cf)
        timeline.append({
            "img": img,
            "badge_num": "03",
            "badge_text": "Tabbed Settings & Themes",
            "badge_opacity": badge_env(i, n2),
        })

    # --- Chapter 3: 04 · Bottom Agent Split (22 frames, 2.2s) ---
    n3 = 22
    for i in range(n3):
        img = agent_img
        if i >= n3 - 4:
            cf = smootherstep((i - (n3 - 4) + 1) / 5.0)
            img = blend_rgba(img, search_img, cf)
        timeline.append({
            "img": img,
            "badge_num": "04",
            "badge_text": "Bottom Agent Split",
            "badge_opacity": badge_env(i, n3),
        })

    # --- Chapter 4: 05 · Search & Live Telemetry (24 frames, 2.4s) ---
    n4 = 24
    for i in range(n4):
        img = search_img
        if i >= n4 - 6:
            cf = smootherstep((i - (n4 - 6) + 1) / 7.0)
            img = blend_rgba(search_img, live_seq[0], cf)
        timeline.append({
            "img": img,
            "badge_num": "05",
            "badge_text": "Search & Live Telemetry",
            "badge_opacity": badge_env(i, n4 - 2) if i < n4 - 2 else 0.0,
        })

    return timeline


def build_storyboard_timeline(assets_dir, mode="dark", fps=12):
    """Build a silky ~13.2s seamless-looping 3D feature close-up tour from real native captures.

    Returns list of dicts with:
      img, yaw, pitch, roll, dolly, float_y, zoom, fx, fy, badge_num, badge_text, badge_opacity
    """
    suf = "dark" if mode == "dark" else "light"
    p_split = os.path.join(assets_dir, f"feat_split_{suf}.webp")
    p_themes = os.path.join(assets_dir, f"feat_themes_{suf}.webp")
    p_agent = os.path.join(assets_dir, f"feat_agent_{suf}.webp")
    p_media = os.path.join(assets_dir, f"feat_media_{suf}.webp")

    # Decode curated real frames from each native recording (skipping jarring full-blue drag flash on split f=16..17)
    split_overview = load_webp_frames(p_split, [13, 14, 15, 20, 24, 30])
    split_active = load_webp_frames(p_split, [22, 28, 35, 42, 50, 52, 55, 60, 65, 68])

    if mode == "dark":
        # Cycle Mono Dark -> Brogrammer -> Dracula -> Tokyo Night -> Catppuccin -> Nord -> Mono Dark
        themes_seq = load_webp_frames(p_themes, [1, 2, 3, 4, 5, 6, 7, 1])
    else:
        # Keep Light-mode hero strictly light (never flash dark themes!)
        t_light_a = load_webp_frames(p_themes, [0, 1, 8, 9])
        themes_seq = [
            t_light_a[0],
            t_light_a[1],
            t_light_a[2],
            t_light_a[3],
            t_light_a[2],
            t_light_a[1],
        ]

    agent_seq = load_webp_frames(p_agent, [7, 8, 9, 10, 11, 12, 15, 18, 19, 21, 23, 24])
    media_lightbox_seq = load_webp_frames(p_media, [32, 33, 34, 35, 35])
    media_search_seq = load_webp_frames(p_media, [37, 38, 39, 40, 41, 42])

    # Define choreographed chapters (126 frames @ 10 fps = 12.6s silky seamless loop!)
    timeline = []

    def pick_seq(seq, u):
        idx = int(round(clamp01(u) * (len(seq) - 1)))
        return seq[idx]

    def badge_env(u, start=0.14, end=0.86):
        if u < start or u > end:
            return 0.0
        fade = 0.14
        if u < start + fade:
            return smootherstep((u - start) / fade)
        if u > end - fade:
            return smootherstep((end - u) / fade)
        return 1.0

    # --- Chapter 0: Establishing 3D Hero Overview (14 frames, 1.4s) ---
    n0 = 14
    for i in range(n0):
        u = i / float(n0)
        s = smootherstep(u)
        timeline.append({
            "img": pick_seq(split_overview, u),
            "yaw": lerp(-8.5, -4.5, s),
            "pitch": lerp(-6.2, -5.4, s),
            "dolly": lerp(1.00, 1.015, s),
            "zoom": lerp(1.00, 1.04, s),
            "fx": lerp(0.50, 0.42, s),
            "fy": lerp(0.50, 0.44, s),
            "badge_num": "",
            "badge_text": "",
            "badge_opacity": 0.0,
        })

    # --- Chapter 1: Close-Up 01 — Nested Splits & Multi-Pane Workspace (26 frames, 2.6s) ---
    n1 = 26
    for i in range(n1):
        u = i / float(n1)
        if u < 0.28:
            z_env = smootherstep(u / 0.28)
        elif u < 0.76:
            z_env = 1.0
        else:
            z_env = 1.0 - smootherstep((u - 0.76) / 0.24)
        s = smootherstep(u)
        img = pick_seq(split_active, u)
        if i >= n1 - 4:
            cf = smootherstep((i - (n1 - 4) + 1) / 5.0)
            img = blend_rgba(img, themes_seq[0], cf)
        timeline.append({
            "img": img,
            "yaw": lerp(-4.5, 7.8, s),
            "pitch": lerp(-5.4, -4.6, s),
            "dolly": 1.01 + 0.025 * z_env,
            "zoom": 1.00 + 0.08 * z_env,
            "fx": 0.50,
            "fy": 0.50,
            "badge_num": "01",
            "badge_text": "Nested Splits",
            "badge_opacity": badge_env(u),
        })

    # --- Chapter 2: Close-Up 02 — 88+ Live Themes & Settings (28 frames, 2.8s) ---
    n2 = 28
    for i in range(n2):
        u = i / float(n2)
        if u < 0.26:
            z_env = smootherstep(u / 0.26)
        elif u < 0.78:
            z_env = 1.0
        else:
            z_env = 1.0 - smootherstep((u - 0.78) / 0.22)
        s = smootherstep(u)
        pos = clamp01(u * 0.96) * (len(themes_seq) - 1)
        idx_a = int(math.floor(pos))
        idx_b = min(len(themes_seq) - 1, idx_a + 1)
        frac = smootherstep(pos - idx_a)
        img = blend_rgba(themes_seq[idx_a], themes_seq[idx_b], frac)
        if i >= n2 - 4:
            cf = smootherstep((i - (n2 - 4) + 1) / 5.0)
            img = blend_rgba(img, agent_seq[0], cf)
        timeline.append({
            "img": img,
            "yaw": lerp(7.8, -7.4, s),
            "pitch": lerp(-4.6, -6.0, s),
            "dolly": 1.01 + 0.032 * z_env,
            "zoom": 1.02 + 0.38 * z_env,
            "fx": lerp(0.50, 0.70, z_env),
            "fy": lerp(0.46, 0.36, z_env),
            "badge_num": "02",
            "badge_text": "88+ Live Themes",
            "badge_opacity": badge_env(u),
        })

    # --- Chapter 3: Close-Up 03 — Local @agent & Safety Guardrail (26 frames, 2.6s) ---
    n3 = 26
    for i in range(n3):
        u = i / float(n3)
        if u < 0.26:
            z_env = smootherstep(u / 0.26)
        elif u < 0.76:
            z_env = 1.0
        else:
            z_env = 1.0 - smootherstep((u - 0.76) / 0.24)
        s = smootherstep(u)
        img = pick_seq(agent_seq, u)
        if i >= n3 - 4:
            cf = smootherstep((i - (n3 - 4) + 1) / 5.0)
            img = blend_rgba(img, media_lightbox_seq[0], cf)
        timeline.append({
            "img": img,
            "yaw": lerp(-7.4, 7.2, s),
            "pitch": lerp(-6.0, -4.8, s),
            "dolly": 1.01 + 0.035 * z_env,
            "zoom": 1.02 + 0.42 * z_env,
            "fx": lerp(0.50, 0.66, z_env),
            "fy": lerp(0.50, 0.72, z_env),
            "badge_num": "03",
            "badge_text": "Local Agent & Guardrail",
            "badge_opacity": badge_env(u),
        })

    # --- Chapter 4: Close-Up 04 — Inline Lightbox & Fuzzy Search + Smooth Loop Reset (32 frames, 3.2s) ---
    n4 = 32
    for i in range(n4):
        u = i / float(n4)
        s = smootherstep(u)
        if u < 0.46:
            u_sub = u / 0.46
            z_env = smootherstep(min(1.0, u_sub / 0.35))
            img = pick_seq(media_lightbox_seq, u_sub)
            fx_t, fy_t = 0.48, 0.54
            z_t = 1.02 + 0.36 * z_env
            b_txt = "Inline Media Lightbox"
            b_op = badge_env(u, start=0.08, end=0.44)
        elif u < 0.80:
            u_sub = (u - 0.46) / 0.34
            p_s = smootherstep(min(1.0, u_sub / 0.40))
            img = pick_seq(media_search_seq, u_sub)
            if u_sub < 0.36:
                img = blend_rgba(media_lightbox_seq[-1], media_search_seq[0], smootherstep(u_sub / 0.36))
            fx_t = lerp(0.48, 0.34, p_s)
            fy_t = lerp(0.54, 0.72, p_s)
            z_t = lerp(1.38, 1.40, p_s)
            b_txt = "Fuzzy Command Search"
            b_op = badge_env(u, start=0.48, end=0.78)
        else:
            u_out = (u - 0.80) / 0.20
            out_s = smootherstep(u_out)
            img = blend_rgba(media_search_seq[-1], split_overview[0], out_s)
            fx_t = lerp(0.34, 0.50, out_s)
            fy_t = lerp(0.72, 0.50, out_s)
            z_t = lerp(1.40, 1.00, out_s)
            b_txt = ""
            b_op = 0.0

        dolly_val = 1.00 + 0.032 * clamp01((z_t - 1.00) / 0.40)
        timeline.append({
            "img": img,
            "yaw": lerp(7.2, -8.5, s),
            "pitch": lerp(-4.8, -6.2, s),
            "dolly": dolly_val,
            "zoom": z_t,
            "fx": fx_t,
            "fy": fy_t,
            "badge_num": "04",
            "badge_text": b_txt,
            "badge_opacity": b_op,
        })

    # Add gentle continuous organic roll + vertical levitation sine wave (exact periodic loop!)
    total = len(timeline)
    for idx, step in enumerate(timeline):
        phase = (idx / float(total)) * 2.0 * math.pi
        step["roll"] = step["yaw"] * 0.09
        step["float_y"] = math.sin(phase * 2.0) * 4.5

    return timeline


def build_live_recording_timeline(frame_paths):
    """Build a smoothly orbiting + gentle close-up 3D camera tour around a single live recording."""
    total = len(frame_paths)
    timeline = []
    for idx, fp in enumerate(frame_paths):
        u = idx / float(max(1, total))
        phase = u * 2.0 * math.pi
        # Smooth continuous 3D orbit + mid-recording gentle zoom into active terminal region
        yaw = -5.5 * math.cos(phase)
        pitch = -4.3 + 0.9 * math.sin(phase)
        roll = yaw * 0.08
        float_y = math.sin(phase * 2.0) * 4.0
        # Gentle bell-curve zoom in middle of recording (1.00 -> 1.24 -> 1.00)
        z_bell = 0.5 - 0.5 * math.cos(phase)
        zoom = 1.0 + 0.22 * (z_bell ** 1.4)
        dolly = 1.0 + 0.03 * z_bell
        timeline.append({
            "img_path": fp,
            "yaw": yaw,
            "pitch": pitch,
            "roll": roll,
            "dolly": dolly,
            "float_y": float_y,
            "zoom": zoom,
            "fx": 0.44 + 0.08 * math.sin(phase),
            "fy": 0.44 + 0.06 * math.sin(phase * 2.0),
            "badge_num": "",
            "badge_text": "",
            "badge_opacity": 0.0,
        })
    return timeline


# ---------------------------------------------------------------------------
# Encoders (WebP Anim + Still)
# ---------------------------------------------------------------------------

def encode_webp_anim(frame_dir, out_path, fps=10, quality=72, max_bytes=4200000):
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    for q in [quality, max(62, quality - 10)]:
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-framerate", str(fps),
            "-i", os.path.join(frame_dir, "f_%04d.png"),
            "-c:v", "libwebp_anim",
            "-loop", "0",
            "-preset", "picture",
            "-quality", str(q),
            "-compression_level", "4",
            out_path,
        ]
        subprocess.run(cmd, check=True)
        sz = os.path.getsize(out_path)
        if sz <= max_bytes:
            return sz, q
    return os.path.getsize(out_path), max(62, quality - 10)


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


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="Render studio 3D + soft drop-shadow & rounded upterm captures")
    ap.add_argument("--frames-dir", help="Directory containing sequential frame_*.png files")
    ap.add_argument("--storyboard-dir", help="Directory containing feat_{split,themes,agent,media}_{dark,light}.webp")
    ap.add_argument("--macos-storyboard-dir", help="Directory containing unified 1120x720 macOS hero_mac_{live,split,themes,typography,agent,search}_{dark,light}.webp")
    ap.add_argument("--still", help="Single PNG input to convert to rounded WebP")
    ap.add_argument("--out-still", help="Output WebP path for --still")
    ap.add_argument("--rounded-webp", help="Output clean rounded live animated WebP (for website 3D stage)")
    ap.add_argument("--mockup-webp", help="Output cinematic 3D + soft shadow animated WebP (for README)")
    ap.add_argument("--mode", choices=["dark", "light"], default="dark")
    ap.add_argument("--fps", type=int, default=12)
    ap.add_argument("--width", type=int, default=1120)
    ap.add_argument("--radius", type=int, default=18)
    args = ap.parse_args()

    if args.still and args.out_still:
        encode_single_webp_ffmpeg(args.still, args.out_still, target_w=args.width, radius=args.radius)
        print(f"still -> {args.out_still} ({os.path.getsize(args.out_still)} B)")
        return

    if args.macos_storyboard_dir:
        if not HAS_PIL:
            sys.exit("error: Pillow is required for --macos-storyboard-dir")
        timeline = build_macos_storyboard_timeline(args.macos_storyboard_dir, mode=args.mode, fps=args.fps)
        print(f"Rendering {len(timeline)}-frame macOS Retina zero-crop showcase (mode={args.mode}, fps={args.fps})...")

        if args.mockup_webp:
            tmp_m = tempfile.mkdtemp(prefix="upterm_mac_sb_flat_")
            try:
                composer = FlatStudioComposer(
                    canvas_w=1200,
                    canvas_h=796,
                    screen_w=1080,
                    screen_h=694,
                    radius=18,
                    mode=args.mode,
                )

                def _render_mac_one(item):
                    idx, step = item
                    out = composer.render_frame(
                        step["img"],
                        badge_num=step["badge_num"],
                        badge_text=step["badge_text"],
                        badge_opacity=step["badge_opacity"],
                    )
                    out.save(os.path.join(tmp_m, f"f_{idx:04d}.png"), "PNG", compress_level=1)

                workers = min(4, max(1, os.cpu_count() or 2))
                with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
                    list(ex.map(_render_mac_one, enumerate(timeline, 1)))
                sz, q = encode_webp_anim(tmp_m, args.mockup_webp, fps=args.fps, quality=82, max_bytes=2400000)
                print(f"mockup-webp -> {args.mockup_webp} ({sz} B, q={q}, frames={len(timeline)})")
            finally:
                shutil.rmtree(tmp_m, ignore_errors=True)
        return

    if args.storyboard_dir:
        if not HAS_PIL:
            sys.exit("error: Pillow is required for --storyboard-dir")
        timeline = build_storyboard_timeline(args.storyboard_dir, mode=args.mode, fps=args.fps)
        print(f"Rendering {len(timeline)}-frame 3D feature close-up storyboard (mode={args.mode}, fps={args.fps})...")

        if args.rounded_webp:
            tmp_r = tempfile.mkdtemp(prefix="upterm_sb_rnd_")
            try:
                rw, rh = 1020, 608
                mask = make_rounded_mask(rw, rh, 18)
                rim = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
                rd = ImageDraw.Draw(rim)
                rim_col = (255, 255, 255, 36) if args.mode == "dark" else (15, 23, 42, 26)
                rd.rounded_rectangle([0, 0, rw - 1, rh - 1], radius=18, outline=rim_col, width=1)
                for idx, step in enumerate(timeline, 1):
                    w_zoom = 1.0 + (step["zoom"] - 1.0) * 0.55
                    cropped = crop_optical_zoom(step["img"], rw, rh, zoom=w_zoom, fx=step["fx"], fy=step["fy"])
                    out = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
                    out.paste(cropped, (0, 0), mask)
                    out.alpha_composite(rim)
                    out.save(os.path.join(tmp_r, f"f_{idx:04d}.png"), "PNG", compress_level=1)
                sz, q = encode_webp_anim(tmp_r, args.rounded_webp, fps=args.fps, quality=78, max_bytes=2000000)
                print(f"rounded-webp -> {args.rounded_webp} ({sz} B, q={q}, frames={len(timeline)})")
            finally:
                shutil.rmtree(tmp_r, ignore_errors=True)

        if args.mockup_webp:
            tmp_m = tempfile.mkdtemp(prefix="upterm_sb_3d_")
            try:
                composer = Studio3DComposer(
                    canvas_w=1240,
                    canvas_h=810,
                    screen_w=850,
                    screen_h=506,
                    radius=15,
                    mode=args.mode,
                )

                def _render_one(item):
                    idx, step = item
                    out = composer.render_frame(
                        step["img"],
                        yaw_deg=step["yaw"],
                        pitch_deg=step["pitch"],
                        roll_deg=step["roll"],
                        dolly_scale=step["dolly"],
                        float_y=step["float_y"],
                        zoom=step["zoom"],
                        fx=step["fx"],
                        fy=step["fy"],
                        badge_num=step["badge_num"],
                        badge_text=step["badge_text"],
                        badge_opacity=step["badge_opacity"],
                    )
                    out.save(os.path.join(tmp_m, f"f_{idx:04d}.png"), "PNG", compress_level=1)

                workers = min(4, max(1, os.cpu_count() or 2))
                with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
                    list(ex.map(_render_one, enumerate(timeline, 1)))
                sz, q = encode_webp_anim(tmp_m, args.mockup_webp, fps=args.fps, quality=72, max_bytes=4400000)
                print(f"mockup-webp -> {args.mockup_webp} ({sz} B, q={q}, frames={len(timeline)})")
            finally:
                shutil.rmtree(tmp_m, ignore_errors=True)
        return

    if not args.frames_dir:
        ap.error("--frames-dir, --storyboard-dir, or --still is required")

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
            sz, q = encode_webp_anim(tmp_r, args.rounded_webp, fps=args.fps, quality=82, max_bytes=2100000)
            print(f"rounded-webp -> {args.rounded_webp} ({sz} B, q={q}, frames={len(frames)})")
        finally:
            shutil.rmtree(tmp_r, ignore_errors=True)

    if args.mockup_webp:
        tmp_m = tempfile.mkdtemp(prefix="upterm_3d_")
        try:
            screen_w = 940
            screen_h = int(round(fh * (screen_w / float(fw))))
            screen_h = screen_h + (screen_h % 2)
            canvas_h = max(840, screen_h + 280)
            canvas_h = canvas_h + (canvas_h % 2)
            composer = Studio3DComposer(
                canvas_w=1320,
                canvas_h=canvas_h,
                screen_w=screen_w,
                screen_h=screen_h,
                radius=16,
                mode=args.mode,
            )
            timeline = build_live_recording_timeline(frames)
            for idx, step in enumerate(timeline, 1):
                im = trim_outer_transparent(Image.open(step["img_path"]))
                out = composer.render_frame(
                    im,
                    yaw_deg=step["yaw"],
                    pitch_deg=step["pitch"],
                    roll_deg=step["roll"],
                    dolly_scale=step["dolly"],
                    float_y=step["float_y"],
                    zoom=step["zoom"],
                    fx=step["fx"],
                    fy=step["fy"],
                )
                out.save(os.path.join(tmp_m, f"f_{idx:04d}.png"), "PNG")
            sz, q = encode_webp_anim(tmp_m, args.mockup_webp, fps=args.fps, quality=80, max_bytes=2600000)
            print(f"mockup-webp -> {args.mockup_webp} ({sz} B, q={q}, frames={len(frames)})")
        finally:
            shutil.rmtree(tmp_m, ignore_errors=True)


if __name__ == "__main__":
    main()
