#!/usr/bin/env python3
"""Generate unified upterm brand icons where the terminal glyph itself IS the icon (zero double-nested box)."""

import math
import os
import struct
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def write_png_rgba(path: str, w: int, h: int, pixels: bytearray) -> None:
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    raw = bytearray()
    stride = w * 4
    for y in range(h):
        raw.append(0)
        raw.extend(pixels[y * stride : (y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def render_terminal_icon(size: int, pad_frac: float = 0.09, opaque_bg: bool = False) -> bytearray:
    """Fast analytic-SDF anti-aliased single-shape terminal icon (dark squircle tile + bold >_ prompt, NO extra nested box)."""
    buf = bytearray(size * size * 4)
    half = 32.0 * (1.0 - pad_frac * 2.0)
    rad = half * 0.44
    cx = 32.0
    cy = 32.0
    box_h = half - rad
    inv_size = 64.0 / float(size)
    aa = max(0.08, inv_size * 0.9)
    rim_w = max(0.55, inv_size * 1.1)

    s = half / 28.0
    p1x, p1y = cx - 12.5 * s, cy - 9.0 * s
    p2x, p2y = cx - 1.5 * s, cy
    p3x, p3y = cx - 12.5 * s, cy + 9.0 * s
    u1x, u1y = cx + 2.5 * s, cy + 9.0 * s
    u2x = cx + 14.5 * s
    stroke_r = 2.65 * s

    d1x, d1y = p2x - p1x, p2y - p1y
    l1 = d1x * d1x + d1y * d1y
    d2x, d2y = p3x - p2x, p3y - p2y
    l2 = d2x * d2x + d2y * d2y
    hypot = math.hypot
    inv_2half = 1.0 / (2.0 * half)
    y_top = cy - half

    idx = 0
    for y in range(size):
        v = (y + 0.5) * inv_size
        qy = abs(v - cy) - box_h
        qy_pos = qy if qy > 0.0 else 0.0
        t_grad = (v - y_top) * inv_2half
        if t_grad < 0.0:
            t_grad = 0.0
        elif t_grad > 1.0:
            t_grad = 1.0
        base_r = 24.0 - 11.0 * t_grad
        base_g = 24.0 - 11.0 * t_grad
        base_b = 27.0 - 12.0 * t_grad
        in_glyph_y = (v >= p1y - stroke_r - aa) and (v <= p3y + stroke_r + aa)

        for x in range(size):
            u = (x + 0.5) * inv_size
            qx = abs(u - cx) - box_h
            if qx > 0.0 and qy > 0.0:
                sd = hypot(qx, qy) - rad
            else:
                sd = (qx if qx > qy else qy) - rad

            if sd > aa:
                if opaque_bg:
                    buf[idx] = 17
                    buf[idx + 1] = 17
                    buf[idx + 2] = 19
                    buf[idx + 3] = 255
                idx += 4
                continue

            cov = 1.0 if sd < -aa else (aa - sd) / (2.0 * aa)
            r = base_r
            g = base_g
            b = base_b

            # Subtle 1px outer rim highlight on the squircle edge itself (zero nested inner square)
            if sd > -rim_w:
                rim_t = max(0.0, min(1.0, (sd + rim_w) / rim_w))
                r = r + (56.0 - r) * rim_t * 0.85
                g = g + (56.0 - g) * rim_t * 0.85
                b = b + (64.0 - b) * rim_t * 0.85

            if in_glyph_y:
                # Chevron '>'
                t1 = ((u - p1x) * d1x + (v - p1y) * d1y) / l1
                if t1 < 0.0:
                    t1 = 0.0
                elif t1 > 1.0:
                    t1 = 1.0
                dc1 = hypot(u - (p1x + t1 * d1x), v - (p1y + t1 * d1y))

                t2 = ((u - p2x) * d2x + (v - p2y) * d2y) / l2
                if t2 < 0.0:
                    t2 = 0.0
                elif t2 > 1.0:
                    t2 = 1.0
                dc2 = hypot(u - (p2x + t2 * d2x), v - (p2y + t2 * d2y))
                dc = dc1 if dc1 < dc2 else dc2
                if dc < stroke_r + aa:
                    gc = 1.0 if dc <= stroke_r - aa else (stroke_r + aa - dc) / (2.0 * aa)
                    r = r + (255.0 - r) * gc
                    g = g + (255.0 - g) * gc
                    b = b + (255.0 - b) * gc

                # Underscore '_'
                ux = u1x if u < u1x else (u2x if u > u2x else u)
                du = hypot(u - ux, v - u1y)
                if du < stroke_r + aa:
                    gu = 1.0 if du <= stroke_r - aa else (stroke_r + aa - du) / (2.0 * aa)
                    r = r + (164.0 - r) * gu
                    g = g + (164.0 - g) * gu
                    b = b + (174.0 - b) * gu

            if opaque_bg:
                r = 17.0 + (r - 17.0) * cov
                g = 17.0 + (g - 17.0) * cov
                b = 19.0 + (b - 19.0) * cov
                buf[idx] = int(r + 0.5)
                buf[idx + 1] = int(g + 0.5)
                buf[idx + 2] = int(b + 0.5)
                buf[idx + 3] = 255
            else:
                buf[idx] = int(r + 0.5)
                buf[idx + 1] = int(g + 0.5)
                buf[idx + 2] = int(b + 0.5)
                buf[idx + 3] = int(cov * 255.0 + 0.5)
            idx += 4
    return buf


def make_png_bytes(size: int, pad_frac: float = 0.04) -> bytes:
    pix = render_terminal_icon(size, pad_frac=pad_frac, opaque_bg=False)
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)
    raw = bytearray()
    stride = size * 4
    for y in range(size):
        raw.append(0)
        raw.extend(pix[y * stride : (y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")


def write_ico(path: str, sizes=(16, 32, 48, 64, 128, 256)) -> None:
    imgs = [(sz, make_png_bytes(sz, pad_frac=0.04)) for sz in sizes]
    header = struct.pack("<HHH", 0, 1, len(imgs))
    offset = 6 + 16 * len(imgs)
    entries = bytearray()
    blobs = bytearray()
    for sz, png_bytes in imgs:
        dim = 0 if sz >= 256 else sz
        entries.extend(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(png_bytes), offset))
        blobs.extend(png_bytes)
        offset += len(png_bytes)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(header + bytes(entries) + bytes(blobs))


def main() -> None:
    pix1024 = render_terminal_icon(1024, pad_frac=0.095, opaque_bg=False)
    write_png_rgba(os.path.join(ROOT, "docs/assets/upterm.png"), 1024, 1024, pix1024)

    write_ico(os.path.join(ROOT, "docs/assets/upterm.ico"))
    write_ico(os.path.join(ROOT, "packaging/windows/upterm.ico"))

    pix32 = render_terminal_icon(32, pad_frac=0.03, opaque_bg=False)
    write_png_rgba(os.path.join(ROOT, "website/public/favicon-32x32.png"), 32, 32, pix32)

    pix180 = render_terminal_icon(180, pad_frac=0.0, opaque_bg=True)
    write_png_rgba(os.path.join(ROOT, "website/public/apple-touch-icon.png"), 180, 180, pix180)

    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64" role="img" aria-label="upterm icon">
  <rect x="4" y="4" width="56" height="56" rx="14" fill="#111113" stroke="#27272A" stroke-width="1"/>
  <path d="M19.5 23 L30.5 32 L19.5 41" fill="none" stroke="#FFFFFF" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>
  <line x1="34.5" y1="41" x2="46.5" y2="41" stroke="#A1A1AA" stroke-width="4.5" stroke-linecap="round"/>
</svg>
"""
    for rel in ("website/public/favicon.svg", "docs/assets/logo_dark.svg", "docs/assets/logo_light.svg"):
        with open(os.path.join(ROOT, rel), "w", encoding="utf-8") as f:
            f.write(svg)

    print("Generated clean single-shape upterm brand icons successfully.")


if __name__ == "__main__":
    main()
