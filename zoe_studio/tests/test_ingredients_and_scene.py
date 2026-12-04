"""Tests for IngredientsVault, Fieldglass telemetry, SceneBuilder, and StudioEngine."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw
import pytest

from zoe_studio.constants import CONSTITUTIONAL_INVARIANTS
from zoe_studio.engine import StudioEngine
from zoe_studio.ingredients_vault import IngredientsVault, analyze_frame_telemetry


def test_fieldglass_telemetry_and_braille() -> None:
    img = Image.new("RGB", (240, 160), (20, 24, 34))
    draw = ImageDraw.Draw(img)
    draw.rectangle([30, 30, 210, 130], outline=(230, 210, 180), width=3)
    draw.ellipse([90, 50, 150, 110], fill=(190, 52, 80))

    tel = analyze_frame_telemetry(img)
    assert tel["laplacian_focus"] > 0.0
    assert tel["a_tau"] >= 1
    assert 0.0 < tel["a_tau_fill_fraction"] <= 1.0
    assert tel["shannon_entropy_bits"] > 0.0
    assert any(0x2800 <= ord(ch) <= 0x28FF for ch in tel["braille_preview"])


def test_vault_persistence_and_card_loading(tmp_path: Path) -> None:
    vault_file = tmp_path / "vault.json"
    v1 = IngredientsVault(vault_file)
    cards = v1.list_cards()
    assert len(cards) == 4
    assert vault_file.is_file()

    # Extract a new image into vault and verify persistence across reload
    custom_img = Image.new("RGB", (200, 150), (242, 236, 224))
    draw = ImageDraw.Draw(custom_img)
    draw.rectangle([20, 20, 180, 130], outline=(28, 86, 132), width=3)
    saved = v1.extract_and_save(custom_img, title="Custom Cobalt Study")

    v2 = IngredientsVault(vault_file)
    reloaded = v2.get_card(saved["id"])
    assert reloaded["title"] == "Custom Cobalt Study"
    assert reloaded["wcag_audit"]["all_pass"] is True

    with pytest.raises(ValueError, match="Built-in"):
        v2.delete_card(cards[0]["id"])
    assert v2.delete_card(saved["id"]) is True


def test_engine_extract_scene_continuity_and_voice_cues(isolated_engine: StudioEngine) -> None:
    status = isolated_engine.get_status()
    assert status["constitutional"] == CONSTITUTIONAL_INVARIANTS
    assert len(status["vault"]) == 4
    assert status["sequence"]["continuity"]["passed"] is True
    assert len(status["sequence"]["shots"]) == 3

    # Extract a built-in plate and apply it to the storyboard sequence
    extracted = isolated_engine.extract_aesthetics(plate_id="mughal-girih-amber", title="Girih Extracted", save_to_vault=True)
    updated_seq = isolated_engine.update_sequence({
        "primary_style_card_id": extracted["id"],
        "theme_mode": "light",
        "add_shot": {
            "title": "04. Closing Colophon",
            "caption": "Final light-mode vellum plate.",
            "framing_preset": "1:1",
            "duration_sec": 1.8,
            "audio_mood": "vellum",
        },
    })
    assert len(updated_seq["shots"]) == 4
    assert updated_seq["continuity"]["passed"] is True
    assert updated_seq["shots"][0]["resolved_palette"] == extracted["themes"]["light"]

    # Reorder shots and confirm continuity timestamps remain contiguous
    ids_rev = [s["shot_id"] for s in reversed(updated_seq["shots"])]
    reordered = isolated_engine.update_sequence({"reorder_shot_ids": ids_rev})
    assert [s["shot_id"] for s in reordered["shots"]] == ids_rev
    assert reordered["continuity"]["passed"] is True
    assert reordered["shots"][0]["t0"] == 0.0

    # Render WAV audio cues
    audio_res = isolated_engine.render_audio(stereo=True)
    assert audio_res["channels"] == 2
    assert audio_res["byte_length"] > 100
    assert audio_res["honest_identity"]["sentience_claimed"] is False
    assert audio_res["constitutional"] == CONSTITUTIONAL_INVARIANTS
    wav_aid = audio_res["audio_url"].rsplit("/", 1)[-1].split(".", 1)[0]
    wav_bytes = isolated_engine.get_artifact("audio", wav_aid)
    assert wav_bytes is not None and wav_bytes[:4] == b"RIFF"


def test_sequence_update_rejects_invalid_focal_anchor(isolated_engine: StudioEngine) -> None:
    for bad_anchor in ("bad", 123, {"x": "nan", "y": 0.5}, {"x": 0.5, "y": float("inf")}, {"x": True, "y": 0.5}):
        with pytest.raises(ValueError, match="focal_anchor"):
            isolated_engine.update_sequence({"shots": [{"focal_anchor": bad_anchor}]})

