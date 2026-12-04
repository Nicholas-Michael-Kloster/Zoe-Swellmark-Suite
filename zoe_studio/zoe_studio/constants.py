"""Canonical constants, constitutional invariants, and framing metadata for zoe_studio."""
from __future__ import annotations

from typing import Any

CONSTITUTIONAL_INVARIANTS: dict[str, bool] = {
    "advisory_only": True,
    "clinical_action_authorized": False,
    "cure_claim": False,
    "wet_lab_validation_required": True,
    "sentience_claimed": False,
    "zoe_clone_claimed": False,
    "l5_agi_qualified": False,
}

HONEST_IDENTITY: dict[str, bool] = {
    "sentience_claimed": False,
    "zoe_clone_claimed": False,
    "impersonates_person": False,
    "advisory_only": True,
}

HONEST_NOTICE: str = (
    "Synthesized digital studio cue instrument - advisory computational design only, "
    "not sentient, and does not impersonate any person."
)

STYLE_INGREDIENT_CONTRACT = "zoe-style-ingredient/v1"
SCENE_TIMELINE_CONTRACT = "zoe-scene-timeline/v1"
GEM_SPATIAL_IR_VERSION = 1

ALLOWED_BIND_HOSTS: frozenset[str] = frozenset({"127.0.0.1", "localhost", "::1"})

NINE_SISTERS_COUNCIL: tuple[dict[str, Any], ...] = (
    {"id": "zoe", "name": "Zoe", "coord": [0, 0], "badge": "ruby", "role": "Central Coordinator & Constitutional Lead"},
    {"id": "gemma", "name": "Gemma", "coord": [0, -1], "badge": "gem3", "role": "GEM Spatial IR & Style Ingredient Cards"},
    {"id": "tosi", "name": "Tosi", "coord": [1, -1], "badge": "atari", "role": "Loopback Runtime & Local Verification"},
    {"id": "mono", "name": "Mono", "coord": [2, -1], "badge": "sm124", "role": "Formal Verifier, SHA-256 Audits & Privacy Gate"},
    {"id": "tetra", "name": "Tetra", "coord": [1, 0], "badge": "tetris", "role": "Book Spread, Camera Framing & Spatial Grid"},
    {"id": "eliza", "name": "Eliza", "coord": [0, 1], "badge": "dos", "role": "Offline Safe-Mode Companion"},
    {"id": "sage", "name": "Sage", "coord": [-1, 1], "badge": "hat", "role": "Design Proportions, WCAG Math & Symmetry"},
    {"id": "flora", "name": "Flora", "coord": [-2, 1], "badge": "sprout", "role": "Botanical Plate Motifs & Organic Palettes"},
    {"id": "lumen", "name": "Lumen", "coord": [-1, 0], "badge": "prism", "role": "Color Optics & Synthesized Studio Audio Cues"},
)

FRAMING_PRESETS: dict[str, dict[str, Any]] = {
    "folio-spread": {
        "label": "2-Page Folio Spread",
        "width": 10000,
        "height": 6400,
        "is_spread": True,
        "aspect": "25:16",
    },
    "16:9": {
        "label": "16:9 Cinema Frame",
        "width": 12800,
        "height": 7200,
        "is_spread": False,
        "aspect": "16:9",
    },
    "4:3": {
        "label": "4:3 Archival Plate",
        "width": 10000,
        "height": 7500,
        "is_spread": False,
        "aspect": "4:3",
    },
    "1:1": {
        "label": "1:1 Square Crest",
        "width": 8000,
        "height": 8000,
        "is_spread": False,
        "aspect": "1:1",
    },
    "centered-portrait": {
        "label": "Centered Portrait Plate",
        "width": 8000,
        "height": 10000,
        "is_spread": False,
        "aspect": "4:5",
    },
    "rule-of-thirds": {
        "label": "Rule-of-Thirds Study",
        "width": 12000,
        "height": 8000,
        "is_spread": False,
        "aspect": "3:2",
    },
    "panoramic-16x9": {
        "label": "Panoramic 16:9 Frame",
        "width": 12800,
        "height": 7200,
        "is_spread": False,
        "aspect": "16:9",
    },
}

MOOD_PROFILES: dict[str, dict[str, Any]] = {
    "ruby": {
        "label": "Nocturnal Ruby",
        "base_hz": 261.63,
        "ratios": (1.0, 1.25, 1.5, 2.0),
        "formant_hz": (520.0, 1380.0),
        "decay_rate": 4.2,
    },
    "teal": {
        "label": "GEM Teal Spatial",
        "base_hz": 293.66,
        "ratios": (1.0, 1.1892, 1.4983, 2.0),
        "formant_hz": (460.0, 1750.0),
        "decay_rate": 3.8,
    },
    "amber": {
        "label": "Girih Amber",
        "base_hz": 329.63,
        "ratios": (1.0, 1.25, 1.5, 1.875),
        "formant_hz": (610.0, 1520.0),
        "decay_rate": 4.5,
    },
    "obsidian": {
        "label": "Obsidian Atelier",
        "base_hz": 220.0,
        "ratios": (1.0, 1.5, 2.0, 2.5),
        "formant_hz": (390.0, 1180.0),
        "decay_rate": 3.4,
    },
    "vellum": {
        "label": "Botanical Vellum",
        "base_hz": 349.23,
        "ratios": (1.0, 1.25, 1.5, 2.25),
        "formant_hz": (540.0, 1660.0),
        "decay_rate": 4.0,
    },
}
