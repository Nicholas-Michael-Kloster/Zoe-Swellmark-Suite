"""Tests for Zoe Aesthetics Extractor, WCAG theme synthesis, and Style Ingredient Card export."""
from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageDraw
import pytest

from zoe_studio.aesthetics_extractor import (
    contrast_ratio,
    extract_style_ingredient,
    relative_luminance,
)
from zoe_studio.constants import CONSTITUTIONAL_INVARIANTS, STYLE_INGREDIENT_CONTRACT
from zoe_studio.sample_plates import SAMPLE_PLATES, get_sample_plate_image


def _make_symmetric_framed_plate() -> Image.Image:
    img = Image.new("RGB", (320, 220), (242, 234, 218))
    draw = ImageDraw.Draw(img)
    # Border frame
    draw.rectangle([10, 10, 309, 209], outline=(168, 40, 66), width=4)
    # Twin symmetric columns
    draw.rectangle([40, 44, 145, 176], fill=(252, 248, 240), outline=(28, 30, 40), width=2)
    draw.rectangle([175, 44, 280, 176], fill=(252, 248, 240), outline=(28, 30, 40), width=2)
    draw.ellipse([72, 76, 112, 116], fill=(168, 40, 66))
    draw.ellipse([208, 76, 248, 116], fill=(168, 40, 66))
    return img


def test_deterministic_extraction_across_formats(tmp_path: Path) -> None:
    plate = _make_symmetric_framed_plate()
    card_pil = extract_style_ingredient(plate, title="Twin Folio")

    # Save PNG, BMP, WEBP, PPM, JPEG and verify extraction succeeds cleanly
    for fmt, ext in (("PNG", "png"), ("BMP", "bmp"), ("WEBP", "webp"), ("PPM", "ppm"), ("JPEG", "jpg")):
        p = tmp_path / f"sample.{ext}"
        plate.save(p, format=fmt)
        card_from_path = extract_style_ingredient(p, title="Twin Folio")
        assert card_from_path["contract"] == STYLE_INGREDIENT_CONTRACT
        assert card_from_path["wcag_audit"]["all_pass"] is True
        assert card_from_path["dimensions"] == {"width": 320, "height": 220}

    # Exact bit-level determinism on identical PNG bytes
    buf = io.BytesIO()
    plate.save(buf, format="PNG")
    raw = buf.getvalue()
    c1 = extract_style_ingredient(raw, title="Twin Folio")
    c2 = extract_style_ingredient(raw, title="Twin Folio")
    assert c1 == c2
    assert c1["id"] == card_pil["id"] or c1["palette_raw"] == card_pil["palette_raw"]


@pytest.mark.parametrize("plate_id", sorted(SAMPLE_PLATES.keys()))
def test_wcag_aa_aaa_guarantees_on_all_builtin_plates(plate_id: str) -> None:
    img = get_sample_plate_image(plate_id, width=360, height=240)
    card = extract_style_ingredient(img, title=SAMPLE_PLATES[plate_id]["title"])

    assert card["constitutional"] == CONSTITUTIONAL_INVARIANTS
    assert card["wcag_audit"]["all_pass"] is True

    for mode in ("dark", "light"):
        tokens = card["themes"][mode]
        audit = card["wcag_audit"][mode]
        assert audit["passes"] is True
        assert contrast_ratio(tokens["ink"], tokens["ground"]) >= 7.0
        assert contrast_ratio(tokens["ink"], tokens["surface"]) >= 7.0
        assert contrast_ratio(tokens["ink_soft"], tokens["surface"]) >= 4.5
        assert contrast_ratio(tokens["accent_primary"], tokens["surface"]) >= 4.5
        assert contrast_ratio(tokens["accent_ink"], tokens["accent_primary"]) >= 4.5

        if mode == "dark":
            assert relative_luminance(tokens["ground"]) < 0.20
        else:
            assert relative_luminance(tokens["ground"]) > 0.55

    assert "--zs-ground:" in card["css_variables"]
    assert '[data-theme="light"]' in card["css_variables"]
    assert card["gem_spatial_ir"]["schema_version"] == 1


def test_symmetry_margins_columns_and_border_detection() -> None:
    sym_img = _make_symmetric_framed_plate()
    sym_card = extract_style_ingredient(sym_img, title="Symmetric Study")
    assert sym_card["symmetry"]["bilateral_symmetry"] >= 0.90
    assert abs(sym_card["symmetry"]["balance_offset_x"]) <= 0.10
    assert sym_card["composition"]["has_border_frame"] is True
    assert sym_card["composition"]["border_thickness_ratio"] > 0.0
    assert sym_card["proportions"]["column_rhythm"]["columns"] >= 2
    assert 0.0 <= sym_card["proportions"]["whitespace_density"] <= 1.0

    # Strongly asymmetric left-heavy image
    asym_img = Image.new("RGB", (320, 220), (245, 240, 230))
    draw = ImageDraw.Draw(asym_img)
    draw.rectangle([18, 25, 110, 195], fill=(24, 32, 58))
    asym_card = extract_style_ingredient(asym_img, title="Asymmetric Study")
    assert asym_card["symmetry"]["bilateral_symmetry"] < sym_card["symmetry"]["bilateral_symmetry"]
    assert asym_card["symmetry"]["balance_offset_x"] < -0.20
    assert asym_card["proportions"]["margins"]["outer"] > asym_card["proportions"]["margins"]["inner"]


def test_monochrome_image_still_yields_valid_tokens_and_rejects_remote_urls() -> None:
    mono = Image.new("RGB", (120, 90), (88, 88, 92))
    card = extract_style_ingredient(mono, title="Monochrome Slate")
    assert card["wcag_audit"]["all_pass"] is True
    assert card["composition"]["stroke_weight_signature"] in {"hairline", "fine", "medium", "bold"}

    with pytest.raises(ValueError, match="Remote URLs"):
        extract_style_ingredient("https://example.com/image.png")


def test_dark_mode_surface_luminance_capped_on_midtone_and_noise() -> None:
    import numpy as np

    # Mid-gray / mid-tone secondary surface in 0.10-0.12 luminance zone
    mid = Image.new("RGB", (160, 120), (30, 32, 42))
    draw = ImageDraw.Draw(mid)
    draw.rectangle([20, 20, 140, 100], fill=(95, 95, 95))
    card_mid = extract_style_ingredient(mid, title="Midtone Surface")
    assert card_mid["wcag_audit"]["all_pass"] is True
    assert contrast_ratio(card_mid["themes"]["dark"]["ink"], card_mid["themes"]["dark"]["surface"]) >= 7.0

    # High-entropy RGB noise
    rng = np.random.default_rng(42)
    noise = Image.fromarray(rng.integers(0, 256, size=(160, 160, 3), dtype=np.uint8), mode="RGB")
    card_noise = extract_style_ingredient(noise, title="Noise Plate")
    assert card_noise["wcag_audit"]["all_pass"] is True
    assert contrast_ratio(card_noise["themes"]["dark"]["ink"], card_noise["themes"]["dark"]["surface"]) >= 7.0

