"""Deterministic zero-upload local Zoe Aesthetics Extractor & WCAG Theme Synthesizer."""
from __future__ import annotations

import hashlib
import io
import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from .constants import CONSTITUTIONAL_INVARIANTS, STYLE_INGREDIENT_CONTRACT
from .gem_spatial_ir import build_framing_ir

SUPPORTED_FORMATS: frozenset[str] = frozenset({"PNG", "JPEG", "BMP", "WEBP", "PPM"})
MAX_SAMPLE_EDGE = 160


def _clamp_u8(v: float) -> int:
    return int(max(0, min(255, round(v))))


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    r, g, b = (_clamp_u8(rgb[0]), _clamp_u8(rgb[1]), _clamp_u8(rgb[2]))
    return f"#{r:02x}{g:02x}{b:02x}"


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    s = str(hex_color).strip().lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    if len(s) != 6:
        raise ValueError(f"Invalid hex color: {hex_color!r}")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def _srgb_channel_linear(c_u8: float) -> float:
    c = max(0.0, min(1.0, float(c_u8) / 255.0))
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb: tuple[int, int, int] | str) -> float:
    """Exact W3C WCAG 2.1 relative luminance in [0.0, 1.0]."""
    r, g, b = hex_to_rgb(rgb) if isinstance(rgb, str) else rgb
    rl = _srgb_channel_linear(r)
    gl = _srgb_channel_linear(g)
    bl = _srgb_channel_linear(b)
    return 0.2126 * rl + 0.7152 * gl + 0.0722 * bl


def contrast_ratio(fg: tuple[int, int, int] | str, bg: tuple[int, int, int] | str) -> float:
    """Exact W3C WCAG 2.1 contrast ratio in [1.0, 21.0]."""
    l1 = relative_luminance(fg)
    l2 = relative_luminance(bg)
    hi = max(l1, l2)
    lo = min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _rgb_to_opponent(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    """Perceptual opponent-space approximation (L, a, b) for clustering and chroma."""
    r, g, b = (rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0)
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    da = (r - g) * 1.05
    db = (0.5 * (r + g) - b) * 0.95
    return (lum, da, db)


def _chroma(rgb: tuple[int, int, int]) -> float:
    _, da, db = _rgb_to_opponent(rgb)
    return math.hypot(da, db)


def _color_distance(c1: tuple[int, int, int], c2: tuple[int, int, int]) -> float:
    l1, a1, b1 = _rgb_to_opponent(c1)
    l2, a2, b2 = _rgb_to_opponent(c2)
    return math.sqrt((1.4 * (l1 - l2)) ** 2 + (a1 - a2) ** 2 + (b1 - b2) ** 2)


def _mix_rgb(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    u = max(0.0, min(1.0, float(t)))
    return (
        _clamp_u8(c1[0] * (1.0 - u) + c2[0] * u),
        _clamp_u8(c1[1] * (1.0 - u) + c2[1] * u),
        _clamp_u8(c1[2] * (1.0 - u) + c2[2] * u),
    )


def _shift_lightness(rgb: tuple[int, int, int], target_light: bool, t: float) -> tuple[int, int, int]:
    anchor = (255, 255, 255) if target_light else (0, 0, 0)
    return _mix_rgb(rgb, anchor, t)


def adjust_for_contrast(
    fg: tuple[int, int, int] | str,
    bg: tuple[int, int, int] | str,
    min_ratio: float,
    prefer_light: bool | None = None,
) -> tuple[int, int, int]:
    """Deterministically adjust foreground lightness until WCAG contrast >= min_ratio."""
    fg_rgb = hex_to_rgb(fg) if isinstance(fg, str) else tuple(int(v) for v in fg)
    bg_rgb = hex_to_rgb(bg) if isinstance(bg, str) else tuple(int(v) for v in bg)
    if contrast_ratio(fg_rgb, bg_rgb) >= min_ratio:
        return fg_rgb

    bg_lum = relative_luminance(bg_rgb)
    if prefer_light is None:
        # Pick whichever direction can reach higher maximum contrast
        white_cr = contrast_ratio((255, 255, 255), bg_rgb)
        black_cr = contrast_ratio((0, 0, 0), bg_rgb)
        go_light = white_cr >= black_cr
    else:
        go_light = prefer_light
        max_possible = contrast_ratio((255, 255, 255) if go_light else (0, 0, 0), bg_rgb)
        if max_possible < min_ratio:
            go_light = not go_light

    lo, hi = 0.0, 1.0
    best = (255, 255, 255) if go_light else (0, 0, 0)
    for _ in range(28):
        mid = (lo + hi) * 0.5
        cand = _shift_lightness(fg_rgb, go_light, mid)
        if contrast_ratio(cand, bg_rgb) >= min_ratio:
            best = cand
            hi = mid
        else:
            lo = mid

    # Final safety guard in case quantization dipped 0.01 below threshold
    if contrast_ratio(best, bg_rgb) < min_ratio:
        step = min(1.0, hi + 0.04)
        best = _shift_lightness(fg_rgb, go_light, step)
    if contrast_ratio(best, bg_rgb) < min_ratio:
        best = (255, 255, 255) if bg_lum < 0.18 else (0, 0, 0)
    return best


def _load_local_image(source: Path | str | bytes | Image.Image) -> tuple[Image.Image, str]:
    """Load local image strictly offline without network calls."""
    if isinstance(source, Image.Image):
        img = source.copy()
        rgb = img.convert("RGB")
        digest = hashlib.sha256(rgb.tobytes()).hexdigest()
        return rgb, digest

    if isinstance(source, (bytes, bytearray)):
        raw_bytes = bytes(source)
        digest = hashlib.sha256(raw_bytes).hexdigest()
        with Image.open(io.BytesIO(raw_bytes)) as opened:
            fmt = (opened.format or "").upper()
            if fmt and fmt not in SUPPORTED_FORMATS:
                raise ValueError(f"Unsupported image format: {fmt!r}")
            return opened.convert("RGB"), digest

    if isinstance(source, (Path, str)):
        s = str(source).strip()
        lower = s.lower()
        if lower.startswith("http://") or lower.startswith("https://") or lower.startswith("ftp://"):
            raise ValueError("Remote URLs are forbidden; aesthetics extractor is strictly local zero-upload.")
        p = Path(s)
        if not p.is_file():
            raise FileNotFoundError(f"Local image file not found: {p}")
        raw_bytes = p.read_bytes()
        digest = hashlib.sha256(raw_bytes).hexdigest()
        with Image.open(io.BytesIO(raw_bytes)) as opened:
            fmt = (opened.format or "").upper()
            if fmt and fmt not in SUPPORTED_FORMATS:
                raise ValueError(f"Unsupported image format: {fmt!r}")
            return opened.convert("RGB"), digest

    raise TypeError(f"Unsupported image source type: {type(source).__name__}")


def _median_cut_palette(arr: np.ndarray, k_clusters: int = 12) -> list[dict[str, Any]]:
    """Deterministic median-cut quantization with fixed tie-breakers (zero randomness)."""
    h, w, _ = arr.shape
    pixels = arr.reshape(-1, 3).astype(np.int32)
    border_mask = np.zeros((h, w), dtype=bool)
    border_mask[0, :] = True
    border_mask[-1, :] = True
    border_mask[:, 0] = True
    border_mask[:, -1] = True
    border_flat = border_mask.reshape(-1)

    buckets: list[np.ndarray] = [np.arange(len(pixels), dtype=np.int32)]

    while len(buckets) < k_clusters:
        # Pick splittable bucket deterministically: largest (count, range, bucket_idx)
        best_idx = -1
        best_score = (-1, -1)
        best_ch = 0
        for i, idxs in enumerate(buckets):
            if len(idxs) < 8:
                continue
            sub = pixels[idxs]
            ranges = sub.max(axis=0) - sub.min(axis=0)
            ch = int(np.argmax(ranges))
            max_r = int(ranges[ch])
            if max_r <= 4:
                continue
            score = (len(idxs), max_r)
            if score > best_score:
                best_score = score
                best_idx = i
                best_ch = ch
        if best_idx < 0:
            break

        target_idxs = buckets.pop(best_idx)
        sub_vals = pixels[target_idxs]
        # Stable lexicographic sort key for deterministic tie-breaking
        sort_keys = (
            sub_vals[:, best_ch] * 65536
            + sub_vals[:, 0] * 256
            + sub_vals[:, 1]
        )
        order = np.argsort(sort_keys, kind="mergesort")
        ordered = target_idxs[order]
        mid = len(ordered) // 2
        buckets.append(ordered[:mid])
        buckets.append(ordered[mid:])

    clusters: list[dict[str, Any]] = []
    total_px = max(1, len(pixels))
    for idxs in buckets:
        if len(idxs) == 0:
            continue
        sub = pixels[idxs]
        mean_rgb = (
            _clamp_u8(float(sub[:, 0].mean())),
            _clamp_u8(float(sub[:, 1].mean())),
            _clamp_u8(float(sub[:, 2].mean())),
        )
        border_hits = int(border_flat[idxs].sum())
        count = int(len(idxs))
        lum = relative_luminance(mean_rgb)
        chr_val = _chroma(mean_rgb)
        clusters.append({
            "rgb": mean_rgb,
            "hex": rgb_to_hex(mean_rgb),
            "count": count,
            "fraction": count / total_px,
            "border_hits": border_hits,
            "luminance": lum,
            "chroma": chr_val,
        })

    # Sort deterministically by (-count, hex)
    clusters.sort(key=lambda c: (-c["count"], c["hex"]))
    return clusters


def _pick_semantic_palette(clusters: list[dict[str, Any]]) -> dict[str, tuple[int, int, int]]:
    """Assign ground, surface, ink, accent_primary, accent_secondary from clusters."""
    if not clusters:
        return {
            "ground": (18, 20, 28),
            "surface": (28, 31, 44),
            "ink": (244, 238, 226),
            "accent_primary": (196, 58, 86),
            "accent_secondary": (214, 162, 68),
        }

    # Ground: weighted by pixel share + border perimeter share
    total_border = max(1, sum(c["border_hits"] for c in clusters))
    ground_cluster = max(
        clusters,
        key=lambda c: (c["fraction"] * 0.65 + (c["border_hits"] / total_border) * 0.35, -c["chroma"]),
    )
    ground_rgb = ground_cluster["rgb"]
    ground_lum = relative_luminance(ground_rgb)

    # Surface: second distinct structural tone near ground luminance, or synthesized offset
    surface_candidates = [
        c for c in clusters
        if _color_distance(c["rgb"], ground_rgb) >= 0.045
        and _color_distance(c["rgb"], ground_rgb) <= 0.45
    ]
    if surface_candidates:
        surface_cluster = max(surface_candidates, key=lambda c: (c["fraction"] - 0.35 * c["chroma"], c["count"]))
        surface_rgb = surface_cluster["rgb"]
    else:
        surface_rgb = _shift_lightness(ground_rgb, ground_lum < 0.35, 0.09)

    # Ink: highest contrast against ground
    ink_cluster = max(
        clusters,
        key=lambda c: (contrast_ratio(c["rgb"], ground_rgb), -c["chroma"], c["count"]),
    )
    ink_rgb = ink_cluster["rgb"]
    if contrast_ratio(ink_rgb, ground_rgb) < 4.5:
        ink_rgb = adjust_for_contrast(ink_rgb, ground_rgb, 7.0)

    # Accent primary: highest perceptual chroma * mid-luminance weight, distinct from ground/ink
    def accent_score(c: dict[str, Any]) -> float:
        dist_g = _color_distance(c["rgb"], ground_rgb)
        if dist_g < 0.12:
            return -1.0
        mid_w = 1.0 - abs(c["luminance"] - 0.35) * 0.6
        return c["chroma"] * mid_w * (0.65 + 0.35 * min(1.0, c["fraction"] * 8.0))

    accent_sorted = sorted(clusters, key=lambda c: (-accent_score(c), c["hex"]))
    if accent_sorted and accent_score(accent_sorted[0]) > 0.08:
        accent_primary = accent_sorted[0]["rgb"]
    else:
        # Harmonic jewel crimson/teal fallback when source is monochromatic
        accent_primary = (188, 56, 82) if ground_lum < 0.4 else (142, 38, 62)

    # Accent secondary: second distinct chromatic cluster or warm gold harmonic complement
    sec_candidates = [
        c for c in accent_sorted[1:]
        if accent_score(c) > 0.06
        and _color_distance(c["rgb"], accent_primary) >= 0.16
        and _color_distance(c["rgb"], ground_rgb) >= 0.12
    ]
    if sec_candidates:
        accent_secondary = sec_candidates[0]["rgb"]
    else:
        # Complementary shift in RGB channel order
        r, g, b = accent_primary
        accent_secondary = (_clamp_u8(210 - r * 0.25), _clamp_u8(162 - g * 0.1), _clamp_u8(72 + b * 0.35))

    return {
        "ground": ground_rgb,
        "surface": surface_rgb,
        "ink": ink_rgb,
        "accent_primary": accent_primary,
        "accent_secondary": accent_secondary,
    }


def _synthesize_theme(
    palette_raw: dict[str, tuple[int, int, int]],
    mode: str,
) -> tuple[dict[str, str], dict[str, Any]]:
    """Build guaranteed WCAG AA/AAA theme tokens for 'dark' or 'light' mode."""
    g_raw = palette_raw["ground"]
    s_raw = palette_raw["surface"]
    i_raw = palette_raw["ink"]
    a1_raw = palette_raw["accent_primary"]
    a2_raw = palette_raw["accent_secondary"]

    if mode == "dark":
        # Nocturnal ground (deepened while preserving hue, ceiling L <= 0.075 for AAA ink >= 7.0)
        if relative_luminance(g_raw) > 0.075:
            ground = _mix_rgb(g_raw, (12, 14, 20), 0.80)
        else:
            ground = g_raw
        for _ in range(12):
            if relative_luminance(ground) <= 0.075:
                break
            ground = _mix_rgb(ground, (12, 14, 20), 0.40)
        if relative_luminance(ground) > 0.075:
            ground = (14, 16, 22)

        # Slightly elevated nocturnal surface, strictly capped at L <= 0.085 for AAA ink >= 7.0
        if relative_luminance(s_raw) > 0.085 or _color_distance(s_raw, ground) < 0.03:
            surface = _mix_rgb(ground, (255, 255, 255), 0.05)
        else:
            surface = s_raw
        for _ in range(12):
            if relative_luminance(surface) <= 0.085:
                break
            surface = _mix_rgb(surface, (18, 20, 28), 0.40)
        if relative_luminance(surface) > 0.085:
            surface = (20, 22, 32)
        prefer_light_ink = True
        ink_seed = i_raw if relative_luminance(i_raw) > 0.45 else (244, 238, 228)
    else:
        # Daylight vellum polarity (floor L >= 0.50 for AAA ink >= 7.0)
        if relative_luminance(g_raw) < 0.65:
            ground = _mix_rgb(g_raw, (246, 240, 228), 0.84)
        else:
            ground = g_raw
        for _ in range(8):
            if relative_luminance(ground) >= 0.50:
                break
            ground = _mix_rgb(ground, (248, 244, 234), 0.45)
        surface = _mix_rgb(ground, (255, 255, 255), 0.58)
        prefer_light_ink = False
        ink_seed = i_raw if relative_luminance(i_raw) < 0.25 else (26, 24, 30)

    # Guarantee AAA ink on ground & surface (>= 7.0)
    ink = adjust_for_contrast(ink_seed, ground, 7.2, prefer_light=prefer_light_ink)
    if contrast_ratio(ink, surface) < 7.2:
        ink = adjust_for_contrast(ink, surface, 7.2, prefer_light=prefer_light_ink)
    if contrast_ratio(ink, ground) < 7.0 or contrast_ratio(ink, surface) < 7.0:
        cand = (252, 249, 244) if prefer_light_ink else (14, 14, 18)
        if contrast_ratio(cand, ground) >= 7.0 and contrast_ratio(cand, surface) >= 7.0:
            ink = cand
        else:
            ink = (255, 255, 255) if prefer_light_ink else (0, 0, 0)

    # Soft secondary ink (>= 4.5 on both surface and ground)
    ink_soft_seed = _mix_rgb(ink, surface, 0.28)
    ink_soft = adjust_for_contrast(ink_soft_seed, surface, 4.7, prefer_light=prefer_light_ink)
    if contrast_ratio(ink_soft, ground) < 4.5:
        ink_soft = adjust_for_contrast(ink_soft, ground, 4.7, prefer_light=prefer_light_ink)

    # Accent primary >= 4.5 on surface and ground
    accent_primary = adjust_for_contrast(a1_raw, surface, 4.7, prefer_light=prefer_light_ink)
    if contrast_ratio(accent_primary, ground) < 4.5:
        accent_primary = adjust_for_contrast(accent_primary, ground, 4.7, prefer_light=prefer_light_ink)

    accent_secondary = adjust_for_contrast(a2_raw, surface, 4.55, prefer_light=prefer_light_ink)

    # Accent ink (text placed atop accent_primary button/badge) >= 4.5
    white_cr = contrast_ratio((255, 255, 255), accent_primary)
    black_cr = contrast_ratio((14, 14, 18), accent_primary)
    accent_ink = (252, 249, 244) if white_cr >= black_cr else (14, 14, 18)
    if contrast_ratio(accent_ink, accent_primary) < 4.5:
        accent_ink = adjust_for_contrast(accent_ink, accent_primary, 4.7)

    tokens = {
        "ground": rgb_to_hex(ground),
        "surface": rgb_to_hex(surface),
        "ink": rgb_to_hex(ink),
        "ink_soft": rgb_to_hex(ink_soft),
        "accent_primary": rgb_to_hex(accent_primary),
        "accent_secondary": rgb_to_hex(accent_secondary),
        "accent_ink": rgb_to_hex(accent_ink),
    }
    audit = {
        "ink_on_ground": round(contrast_ratio(ink, ground), 2),
        "ink_on_surface": round(contrast_ratio(ink, surface), 2),
        "ink_soft_on_surface": round(contrast_ratio(ink_soft, surface), 2),
        "accent_primary_on_surface": round(contrast_ratio(accent_primary, surface), 2),
        "accent_ink_on_accent_primary": round(contrast_ratio(accent_ink, accent_primary), 2),
    }
    audit["passes"] = (
        audit["ink_on_ground"] >= 7.0
        and audit["ink_on_surface"] >= 7.0
        and audit["ink_soft_on_surface"] >= 4.5
        and audit["accent_primary_on_surface"] >= 4.5
        and audit["accent_ink_on_accent_primary"] >= 4.5
    )
    return tokens, audit


def _compute_spatial_metrics(
    arr: np.ndarray,
    ground_rgb: tuple[int, int, int],
) -> dict[str, Any]:
    """Compute bilateral symmetry, margins, column rhythm, whitespace, border, and focal anchors."""
    h, w, _ = arr.shape
    rgb_f = arr.astype(np.float64) / 255.0
    lum = 0.2126 * rgb_f[:, :, 0] + 0.7152 * rgb_f[:, :, 1] + 0.0722 * rgb_f[:, :, 2]

    # 1. Bilateral symmetry & horizontal balance
    flipped = lum[:, ::-1]
    bilateral_symmetry = float(np.clip(1.0 - np.mean(np.abs(lum - flipped)), 0.0, 1.0))

    # Edge magnitude via finite differences
    gx = np.zeros_like(lum)
    gy = np.zeros_like(lum)
    gx[:, 1:-1] = (lum[:, 2:] - lum[:, :-2]) * 0.5
    gy[1:-1, :] = (lum[2:, :] - lum[:-2, :]) * 0.5
    grad = np.hypot(gx, gy)

    # Saliency mask: distance from ground OR notable gradient energy
    gr = np.array(ground_rgb, dtype=np.float64) / 255.0
    col_diff = np.sqrt(
        1.2 * (rgb_f[:, :, 0] - gr[0]) ** 2
        + 1.5 * (rgb_f[:, :, 1] - gr[1]) ** 2
        + 1.0 * (rgb_f[:, :, 2] - gr[2]) ** 2
    )
    salient = (col_diff > 0.11) | (grad > 0.075)
    sal_weight = np.clip(col_diff + grad * 1.5, 0.0, 2.0)

    total_w = float(np.sum(sal_weight))
    xs = np.linspace(0.0, 1.0, w, dtype=np.float64)[None, :]
    ys = np.linspace(0.0, 1.0, h, dtype=np.float64)[:, None]

    if total_w > 1e-6:
        ax = float(np.sum(xs * sal_weight) / total_w)
        ay = float(np.sum(ys * sal_weight) / total_w)
    else:
        ax, ay = 0.5, 0.5
    balance_offset_x = float(np.clip((ax - 0.5) * 2.0, -1.0, 1.0))

    # 2. Book margins from salient bounding box
    if np.any(salient):
        ys_idx, xs_idx = np.where(salient)
        top_m = min(0.45, float(ys_idx.min()) / max(1, h))
        bot_m = min(0.45, float(h - 1 - ys_idx.max()) / max(1, h))
        inner_m = min(0.45, float(xs_idx.min()) / max(1, w))
        outer_m = min(0.45, float(w - 1 - xs_idx.max()) / max(1, w))
    else:
        top_m = bot_m = inner_m = outer_m = 0.12

    # 3. Whitespace density: low gradient & close to ground luminance
    near_ground = (col_diff <= 0.10) & (grad <= 0.045)
    whitespace_density = float(np.clip(np.mean(near_ground), 0.0, 1.0))

    # 4. Column rhythm via vertical projection valleys
    col_energy = np.mean(salient.astype(np.float64), axis=0)
    # Smooth with a tiny 5-tap box kernel
    kernel = np.ones(5, dtype=np.float64) / 5.0
    col_smooth = np.convolve(col_energy, kernel, mode="same")
    # Count active bands separated by deep valleys inside active span
    active_cols = np.where(col_smooth > 0.10)[0]
    if len(active_cols) >= 6:
        c0, c1 = int(active_cols[0]), int(active_cols[-1])
        span = col_smooth[c0:c1 + 1]
        thresh = max(0.06, float(np.mean(span)) * 0.48)
        above = span > thresh
        transitions = 0
        band_widths: list[int] = []
        cur_w = 0
        in_band = False
        for flag in above:
            if flag and not in_band:
                transitions += 1
                in_band = True
                cur_w = 1
            elif flag and in_band:
                cur_w += 1
            elif not flag and in_band:
                band_widths.append(cur_w)
                in_band = False
                cur_w = 0
        if in_band and cur_w > 0:
            band_widths.append(cur_w)
        columns = int(max(1, min(4, transitions)))
        if len(band_widths) >= 2 and float(np.mean(band_widths)) > 0:
            cv = float(np.std(band_widths) / np.mean(band_widths))
            regularity = float(np.clip(1.0 - cv, 0.0, 1.0))
        else:
            regularity = float(np.clip(0.5 + 0.5 * bilateral_symmetry, 0.0, 1.0))
    else:
        columns = 1
        regularity = float(np.clip(0.5 + 0.5 * bilateral_symmetry, 0.0, 1.0))

    # 5. Border frame detection from perimeter bands
    band_px = max(2, min(h, w) // 16)
    perim_mask = np.zeros((h, w), dtype=bool)
    perim_mask[:band_px, :] = True
    perim_mask[-band_px:, :] = True
    perim_mask[:, :band_px] = True
    perim_mask[:, -band_px:] = True

    interior_mask = ~perim_mask
    perim_grad = float(np.mean(grad[perim_mask]))
    inter_grad = float(np.mean(grad[interior_mask])) if np.any(interior_mask) else 0.0
    # Also check high-contrast ring just inside outer margin
    ring_edges = float(np.mean(grad[perim_mask] > 0.08))
    has_border_frame = bool(ring_edges > 0.14 or (perim_grad > max(0.035, inter_grad * 1.18) and ring_edges > 0.08))
    border_thickness_ratio = round(band_px / max(1, min(h, w)), 4) if has_border_frame else 0.0

    # 6. Stroke weight signature
    edge_density = float(np.mean(grad > 0.065))
    mean_gradient = float(np.mean(grad))
    if edge_density < 0.045:
        stroke_sig = "hairline"
    elif edge_density < 0.11:
        stroke_sig = "fine"
    elif edge_density < 0.22:
        stroke_sig = "medium"
    else:
        stroke_sig = "bold"

    # 7. Rule-of-thirds alignment & recommended framing
    thirds_pts = [(1 / 3, 1 / 3), (2 / 3, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 2 / 3)]
    min_d = min(math.hypot(ax - tx, ay - ty) for tx, ty in thirds_pts)
    thirds_alignment = float(np.clip(1.0 - min_d / 0.45, 0.0, 1.0))

    aspect = w / max(1, h)
    if columns >= 2 or (aspect >= 1.25 and bilateral_symmetry >= 0.72):
        rec_framing = "folio-spread"
    elif aspect >= 1.65:
        rec_framing = "panoramic-16x9"
    elif bilateral_symmetry >= 0.78 and abs(balance_offset_x) <= 0.18:
        rec_framing = "centered-portrait"
    elif thirds_alignment >= 0.55:
        rec_framing = "rule-of-thirds"
    else:
        rec_framing = "folio-spread"

    return {
        "symmetry": {
            "bilateral_symmetry": round(bilateral_symmetry, 4),
            "balance_offset_x": round(balance_offset_x, 4),
        },
        "proportions": {
            "margins": {
                "top": round(top_m, 4),
                "bottom": round(bot_m, 4),
                "inner": round(inner_m, 4),
                "outer": round(outer_m, 4),
            },
            "column_rhythm": {
                "columns": columns,
                "regularity": round(regularity, 4),
            },
            "whitespace_density": round(whitespace_density, 4),
        },
        "composition": {
            "has_border_frame": has_border_frame,
            "border_thickness_ratio": round(border_thickness_ratio, 4),
            "stroke_weight_signature": stroke_sig,
            "edge_density": round(edge_density, 4),
            "mean_gradient": round(mean_gradient, 4),
            "primary_anchor": {"x": round(ax, 4), "y": round(ay, 4)},
            "thirds_alignment": round(thirds_alignment, 4),
            "recommended_framing": rec_framing,
        },
    }


def format_css_variables(themes: dict[str, dict[str, str]]) -> str:
    """Format dark (:root) and light ([data-theme="light"]) CSS custom properties."""
    dark = themes["dark"]
    light = themes["light"]
    lines = [
        ":root {",
        f"  --zs-ground: {dark['ground']};",
        f"  --zs-surface: {dark['surface']};",
        f"  --zs-ink: {dark['ink']};",
        f"  --zs-ink-soft: {dark['ink_soft']};",
        f"  --zs-accent-primary: {dark['accent_primary']};",
        f"  --zs-accent-secondary: {dark['accent_secondary']};",
        f"  --zs-accent-ink: {dark['accent_ink']};",
        "}",
        '[data-theme="light"] {',
        f"  --zs-ground: {light['ground']};",
        f"  --zs-surface: {light['surface']};",
        f"  --zs-ink: {light['ink']};",
        f"  --zs-ink-soft: {light['ink_soft']};",
        f"  --zs-accent-primary: {light['accent_primary']};",
        f"  --zs-accent-secondary: {light['accent_secondary']};",
        f"  --zs-accent-ink: {light['accent_ink']};",
        "}",
    ]
    return "\n".join(lines)


def extract_style_ingredient(
    source: Path | str | bytes | Image.Image,
    title: str = "Untitled Plate",
) -> dict[str, Any]:
    """Deterministically analyze a local image and return a `zoe-style-ingredient/v1` card."""
    img, source_sha256 = _load_local_image(source)
    orig_w, orig_h = img.size

    # Deterministic downsample bounded to MAX_SAMPLE_EDGE
    scale = min(1.0, MAX_SAMPLE_EDGE / max(1, max(orig_w, orig_h)))
    sw = max(8, int(round(orig_w * scale)))
    sh = max(8, int(round(orig_h * scale)))
    sampled = img.resize((sw, sh), Image.Resampling.BILINEAR) if (sw, sh) != (orig_w, orig_h) else img
    arr = np.asarray(sampled, dtype=np.uint8)

    clusters = _median_cut_palette(arr, k_clusters=12)
    palette_raw_rgb = _pick_semantic_palette(clusters)
    palette_raw_hex = {k: rgb_to_hex(v) for k, v in palette_raw_rgb.items()}

    dark_tokens, dark_audit = _synthesize_theme(palette_raw_rgb, "dark")
    light_tokens, light_audit = _synthesize_theme(palette_raw_rgb, "light")
    themes = {"dark": dark_tokens, "light": light_tokens}
    wcag_audit = {
        "dark": dark_audit,
        "light": light_audit,
        "all_pass": bool(dark_audit["passes"] and light_audit["passes"]),
    }

    spatial = _compute_spatial_metrics(arr, palette_raw_rgb["ground"])
    css_vars = format_css_variables(themes)

    clean_title = (str(title).strip() or "Untitled Plate")[:80]
    card_id = f"ing_{source_sha256[:12]}"
    gem_ir = build_framing_ir(
        scene_id=f"{card_id}_grid",
        framing=spatial["composition"]["recommended_framing"],
        margins=spatial["proportions"]["margins"],
        palette=dark_tokens,
        anchor=spatial["composition"]["primary_anchor"],
        title=clean_title,
        caption=f"Extracted layout grid for {clean_title}",
    )

    return {
        "contract": STYLE_INGREDIENT_CONTRACT,
        "id": card_id,
        "title": clean_title,
        "source_sha256": source_sha256,
        "dimensions": {"width": int(orig_w), "height": int(orig_h)},
        "palette_raw": palette_raw_hex,
        "themes": themes,
        "wcag_audit": wcag_audit,
        "symmetry": spatial["symmetry"],
        "proportions": spatial["proportions"],
        "composition": spatial["composition"],
        "css_variables": css_vars,
        "gem_spatial_ir": gem_ir,
        "constitutional": dict(CONSTITUTIONAL_INVARIANTS),
    }
