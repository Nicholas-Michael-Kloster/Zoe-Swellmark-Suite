"""Deterministic locally generated Renaissance and GEM sample plates (zero downloads)."""
from __future__ import annotations

import io
import math
from typing import Any

from PIL import Image, ImageDraw

SAMPLE_PLATES: dict[str, dict[str, Any]] = {
    "nocturnal-ruby-folio": {
        "plate_id": "nocturnal-ruby-folio",
        "title": "Nocturnal Ruby Folio",
        "mood": "ruby",
        "framing": "folio-spread",
        "description": "Deep obsidian folio spread with crimson ruby border and symmetric twin-column plates.",
    },
    "daylight-botanical-vellum": {
        "plate_id": "daylight-botanical-vellum",
        "title": "Daylight Botanical Vellum",
        "mood": "vellum",
        "framing": "folio-spread",
        "description": "Warm vellum manuscript spread with emerald botanical stem study and amber seals.",
    },
    "mughal-girih-amber": {
        "plate_id": "mughal-girih-amber",
        "title": "Mughal Girih Amber",
        "mood": "amber",
        "framing": "1:1",
        "description": "Indigo star-polygon girih rosette framed in gold ochre and turquoise teal.",
    },
    "renaissance-blueprint": {
        "plate_id": "renaissance-blueprint",
        "title": "Renaissance Blueprint",
        "mood": "teal",
        "framing": "4:3",
        "description": "Prussian-cobalt architectural elevation with ivory rule grid and vermilion focal node.",
    },
}


def list_sample_plates() -> list[dict[str, Any]]:
    """Return metadata for all built-in deterministic sample plates."""
    return [dict(meta) for meta in SAMPLE_PLATES.values()]


def _draw_nocturnal_ruby(width: int, height: int) -> Image.Image:
    img = Image.new("RGB", (width, height), (14, 15, 22))
    draw = ImageDraw.Draw(img)

    # Outer ruby border frame
    pad = max(6, int(min(width, height) * 0.04))
    draw.rectangle([pad, pad, width - 1 - pad, height - 1 - pad], outline=(182, 42, 68), width=max(3, pad // 3))
    inner = pad + max(6, pad // 2)
    draw.rectangle([inner, inner, width - 1 - inner, height - 1 - inner], fill=(24, 26, 36), outline=(218, 168, 92), width=2)

    # Symmetric two-page folio panels with central gutter
    mx = int(width * 0.10)
    my = int(height * 0.12)
    gutter = max(8, int(width * 0.04))
    mid = width // 2
    left_box = [mx, my, mid - gutter // 2, height - my]
    right_box = [mid + gutter // 2, my, width - mx, height - my]
    draw.rectangle(left_box, fill=(32, 34, 48), outline=(182, 42, 68), width=2)
    draw.rectangle(right_box, fill=(32, 34, 48), outline=(182, 42, 68), width=2)

    # Symmetric geometric arches & typography lines
    for box in (left_box, right_box):
        bx0, by0, bx1, by1 = box
        cx = (bx0 + bx1) // 2
        bw = bx1 - bx0
        bh = by1 - by0
        r = max(8, int(min(bw, bh) * 0.22))
        cy = by0 + int(bh * 0.34)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(238, 228, 210), width=2)
        draw.ellipse([cx - r // 2, cy - r // 2, cx + r // 2, cy + r // 2], fill=(182, 42, 68), outline=(218, 168, 92), width=2)
        for row in range(4):
            y = by0 + int(bh * (0.64 + row * 0.07))
            inset = int(bw * 0.16)
            draw.line([bx0 + inset, y, bx1 - inset, y], fill=(234, 224, 206), width=2)

    return img


def _draw_botanical_vellum(width: int, height: int) -> Image.Image:
    img = Image.new("RGB", (width, height), (244, 236, 218))
    draw = ImageDraw.Draw(img)

    # Subtle vellum folio margin panels
    mx = int(width * 0.11)
    my = int(height * 0.13)
    gutter = max(8, int(width * 0.05))
    mid = width // 2
    draw.rectangle([mx, my, mid - gutter // 2, height - my], fill=(252, 248, 238), outline=(184, 152, 108), width=2)
    draw.rectangle([mid + gutter // 2, my, width - mx, height - my], fill=(252, 248, 238), outline=(184, 152, 108), width=2)

    # Left page: ruled study lines + amber colophon seal
    lx0, ly0, lx1, ly1 = mx, my, mid - gutter // 2, height - my
    for idx in range(7):
        y = ly0 + int((ly1 - ly0) * (0.20 + idx * 0.085))
        inset = int((lx1 - lx0) * 0.14)
        draw.line([lx0 + inset, y, lx1 - inset, y], fill=(42, 34, 28), width=2)
    seal_r = max(7, int(min(width, height) * 0.05))
    sx = (lx0 + lx1) // 2
    sy = ly0 + int((ly1 - ly0) * 0.84)
    draw.ellipse([sx - seal_r, sy - seal_r, sx + seal_r, sy + seal_r], fill=(196, 122, 34), outline=(42, 34, 28), width=2)

    # Right page: asymmetric botanical stem and leaves
    rx0, ry0, rx1, ry1 = mid + gutter // 2, my, width - mx, height - my
    stem_x = int(rx0 + (rx1 - rx0) * 0.46)
    stem_top = ry0 + int((ry1 - ry0) * 0.18)
    stem_bot = ry1 - int((ry1 - ry0) * 0.16)
    draw.line([stem_x, stem_bot, stem_x + int((rx1 - rx0) * 0.06), stem_top], fill=(32, 108, 72), width=3)

    for k in range(5):
        t = k / 4.0
        ly = int(stem_bot - t * (stem_bot - stem_top) * 0.85)
        lx = int(stem_x + t * (rx1 - rx0) * 0.05)
        side = -1 if k % 2 == 0 else 1
        lw = max(8, int((rx1 - rx0) * 0.18))
        lh = max(5, int((ry1 - ry0) * 0.06))
        box = [min(lx, lx + side * lw), ly - lh, max(lx, lx + side * lw), ly + lh]
        draw.ellipse(box, fill=(44, 128, 86), outline=(28, 42, 34), width=2)

    # Blossom crown
    bx = stem_x + int((rx1 - rx0) * 0.06)
    by = stem_top
    br = max(7, int(min(width, height) * 0.045))
    draw.ellipse([bx - br, by - br, bx + br, by + br], fill=(196, 122, 34), outline=(42, 34, 28), width=2)
    return img


def _draw_mughal_girih(width: int, height: int) -> Image.Image:
    img = Image.new("RGB", (width, height), (18, 28, 56))
    draw = ImageDraw.Draw(img)

    pad = max(8, int(min(width, height) * 0.055))
    draw.rectangle([pad, pad, width - 1 - pad, height - 1 - pad], outline=(224, 168, 48), width=max(3, pad // 3))
    pad2 = pad + max(6, pad // 2)
    draw.rectangle([pad2, pad2, width - 1 - pad2, height - 1 - pad2], fill=(24, 38, 72), outline=(42, 168, 162), width=2)

    cx = width / 2.0
    cy = height / 2.0
    r_outer = min(width, height) * 0.31
    r_inner = r_outer * 0.48
    pts: list[tuple[float, float]] = []
    for i in range(20):
        ang = (math.pi * i) / 10.0 - math.pi / 2.0
        rad = r_outer if i % 2 == 0 else r_inner
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    draw.polygon(pts, fill=(224, 168, 48), outline=(248, 240, 218))

    r_mid = r_inner * 0.78
    pts_mid: list[tuple[float, float]] = []
    for i in range(10):
        ang = (2.0 * math.pi * i) / 10.0 - math.pi / 2.0
        pts_mid.append((cx + r_mid * math.cos(ang), cy + r_mid * math.sin(ang)))
    draw.polygon(pts_mid, fill=(42, 168, 162), outline=(18, 28, 56))

    r_core = r_mid * 0.42
    draw.ellipse([cx - r_core, cy - r_core, cx + r_core, cy + r_core], fill=(248, 240, 218), outline=(18, 28, 56), width=2)
    return img


def _draw_renaissance_blueprint(width: int, height: int) -> Image.Image:
    img = Image.new("RGB", (width, height), (20, 56, 108))
    draw = ImageDraw.Draw(img)

    # Fine blueprint grid across 3 columns
    mx = int(width * 0.08)
    my = int(height * 0.10)
    gx0, gy0, gx1, gy1 = mx, my, width - mx, height - my
    draw.rectangle([gx0, gy0, gx1, gy1], fill=(24, 68, 128), outline=(238, 244, 252), width=2)

    cols = 3
    col_w = (gx1 - gx0) / cols
    for c in range(1, cols):
        x = int(gx0 + c * col_w)
        draw.line([x, gy0, x, gy1], fill=(142, 188, 232), width=1)

    for c in range(cols):
        cx0 = int(gx0 + c * col_w + col_w * 0.12)
        cx1 = int(gx0 + (c + 1) * col_w - col_w * 0.12)
        cy0 = gy0 + int((gy1 - gy0) * 0.18)
        cy1 = gy1 - int((gy1 - gy0) * 0.18)
        draw.rectangle([cx0, cy0, cx1, cy1], outline=(238, 244, 252), width=2)
        arch_r = (cx1 - cx0) // 2
        draw.arc([cx0, cy0, cx1, cy0 + arch_r * 2], 180, 360, fill=(238, 244, 252), width=2)

    # Focal node on first third intersection
    fx = int(gx0 + (gx1 - gx0) * 0.333)
    fy = int(gy0 + (gy1 - gy0) * 0.38)
    fr = max(6, int(min(width, height) * 0.045))
    draw.ellipse([fx - fr, fy - fr, fx + fr, fy + fr], fill=(226, 78, 52), outline=(238, 244, 252), width=2)
    return img


def get_sample_plate_image(plate_id: str, width: int = 480, height: int = 320) -> Image.Image:
    """Generate a deterministic local sample plate PIL Image."""
    if plate_id not in SAMPLE_PLATES:
        raise KeyError(f"Unknown sample plate: {plate_id!r}")
    w = max(64, int(width))
    h = max(64, int(height))
    if plate_id == "nocturnal-ruby-folio":
        return _draw_nocturnal_ruby(w, h)
    if plate_id == "daylight-botanical-vellum":
        return _draw_botanical_vellum(w, h)
    if plate_id == "mughal-girih-amber":
        return _draw_mughal_girih(w, h)
    return _draw_renaissance_blueprint(w, h)


def render_plate_png(plate_id: str, width: int = 480, height: int = 320) -> bytes:
    """Encode a built-in deterministic sample plate as PNG bytes."""
    img = get_sample_plate_image(plate_id, width=width, height=height)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
