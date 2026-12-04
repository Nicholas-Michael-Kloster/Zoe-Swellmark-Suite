"""Fieldglass-inspired Ingredients telemetry extractor and persistent JSON Vault."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from .aesthetics_extractor import _load_local_image, extract_style_ingredient
from .constants import CONSTITUTIONAL_INVARIANTS, STYLE_INGREDIENT_CONTRACT
from .sample_plates import SAMPLE_PLATES, get_sample_plate_image

# Unicode Braille dot bit offsets per (row 0..3, col 0..1)
_BRAILLE_BITS = (
    (0x01, 0x08),
    (0x02, 0x10),
    (0x04, 0x20),
    (0x40, 0x80),
)


def image_to_braille(img: Image.Image, cols: int = 44) -> str:
    """Render a deterministic 2x4 Unicode Braille specimen preview of a local image."""
    c = max(12, min(80, int(cols)))
    w_px = c * 2
    aspect = img.height / max(1, img.width)
    rows_chars = max(6, min(32, int(round(c * aspect * 0.5))))
    h_px = rows_chars * 4

    gray = img.convert("L").resize((w_px, h_px), Image.Resampling.BILINEAR)
    arr = np.asarray(gray, dtype=np.float64)
    # Use edge-enhanced local contrast so both dark-ground and light-ground plates read clearly
    gx = np.abs(np.diff(arr, axis=1, prepend=arr[:, :1]))
    gy = np.abs(np.diff(arr, axis=0, prepend=arr[:1, :]))
    edge = gx + gy
    med = float(np.median(arr))
    dev = np.abs(arr - med)
    signal = dev * 0.55 + edge * 0.95
    thresh = max(12.0, float(np.percentile(signal, 66)))
    active = signal >= thresh

    lines: list[str] = []
    for r in range(rows_chars):
        chars: list[str] = []
        y0 = r * 4
        for col in range(c):
            x0 = col * 2
            code = 0x2800
            for dy in range(4):
                for dx in range(2):
                    if active[y0 + dy, x0 + dx]:
                        code |= _BRAILLE_BITS[dy][dx]
            chars.append(chr(code))
        lines.append("".join(chars))
    return "\n".join(lines)


def analyze_frame_telemetry(
    source: Path | str | bytes | Image.Image,
    tau: float = 0.004,
    braille_cols: int = 44,
) -> dict[str, Any]:
    """Compute Fieldglass-inspired visual telemetry: Laplacian focus, A_tau(p), entropy, and Braille."""
    img, sha256 = _load_local_image(source)
    # Bounded grayscale downsample for deterministic focus & histogram telemetry
    scale = min(1.0, 240.0 / max(1, max(img.width, img.height)))
    sw = max(16, int(round(img.width * scale)))
    sh = max(16, int(round(img.height * scale)))
    gray_img = img.convert("L").resize((sw, sh), Image.Resampling.BILINEAR)
    g = np.asarray(gray_img, dtype=np.float64)

    # Discrete 2D Laplacian variance (focus sharpness score)
    lap = (
        g[:-2, 1:-1]
        + g[2:, 1:-1]
        + g[1:-1, :-2]
        + g[1:-1, 2:]
        - 4.0 * g[1:-1, 1:-1]
    )
    laplacian_focus = float(np.var(lap))

    # Normalized 256-bin luminance probability distribution p
    hist, _ = np.histogram(g, bins=256, range=(0.0, 256.0))
    total = float(hist.sum())
    p = hist.astype(np.float64) / max(1.0, total)
    nz = p[p > 0.0]
    shannon_entropy_bits = float(-np.sum(nz * np.log2(nz))) if len(nz) > 0 else 0.0

    tau_val = max(0.0, min(0.5, float(tau)))
    a_tau = int(np.sum(p > tau_val))
    fill_fraction = float(a_tau / 256.0)

    return {
        "source_sha256": sha256,
        "dimensions": {"width": int(img.width), "height": int(img.height)},
        "laplacian_focus": round(laplacian_focus, 3),
        "tau": tau_val,
        "a_tau": a_tau,
        "a_tau_fill_fraction": round(fill_fraction, 4),
        "shannon_entropy_bits": round(shannon_entropy_bits, 4),
        "braille_preview": image_to_braille(img, cols=braille_cols),
    }


def validate_style_card(card: dict[str, Any]) -> dict[str, Any]:
    """Validate minimal `zoe-style-ingredient/v1` contract before storing in the Vault."""
    if not isinstance(card, dict):
        raise ValueError("Style card must be a JSON object")
    if card.get("contract") != STYLE_INGREDIENT_CONTRACT:
        raise ValueError(f"Style card contract must be {STYLE_INGREDIENT_CONTRACT!r}")
    for key in ("id", "title", "palette_raw", "themes", "wcag_audit", "proportions", "composition", "gem_spatial_ir"):
        if key not in card:
            raise ValueError(f"Style card missing required field {key!r}")
    themes = card["themes"]
    for mode in ("dark", "light"):
        if mode not in themes or not isinstance(themes[mode], dict):
            raise ValueError(f"Style card themes missing {mode!r}")
        for tok in ("ground", "surface", "ink", "ink_soft", "accent_primary", "accent_secondary", "accent_ink"):
            if tok not in themes[mode]:
                raise ValueError(f"Style card themes.{mode} missing token {tok!r}")
    return card


class IngredientsVault:
    """Persisted JSON vault of Style Ingredient Cards and locked layout invariants."""

    def __init__(self, vault_path: Path | str | None = None) -> None:
        self.vault_path: Path | None = Path(vault_path) if vault_path is not None else None
        self._cards: dict[str, dict[str, Any]] = {}
        self._order: list[str] = []
        self._load_or_seed()

    def _seed_builtin_presets(self) -> None:
        for plate_id, meta in SAMPLE_PLATES.items():
            img = get_sample_plate_image(plate_id, width=320, height=220)
            card = extract_style_ingredient(img, title=meta["title"])
            # Stable deterministic preset IDs for built-ins
            preset_id = f"preset_{plate_id.replace('-', '_')}"
            card["id"] = preset_id
            card["preset_key"] = plate_id
            card["mood"] = meta["mood"]
            card["telemetry"] = analyze_frame_telemetry(img)
            card["locked_invariants"] = {
                "lock_palette": True,
                "lock_margins": True,
                "framing_preset": meta["framing"],
            }
            card["is_builtin"] = True
            self._cards[preset_id] = card
            self._order.append(preset_id)

    def _load_or_seed(self) -> None:
        if self.vault_path is not None and self.vault_path.is_file():
            try:
                raw = json.loads(self.vault_path.read_text(encoding="utf-8"))
                cards = raw.get("cards", [])
                if isinstance(cards, list) and cards:
                    for c in cards:
                        validate_style_card(c)
                        cid = str(c["id"])
                        self._cards[cid] = c
                        self._order.append(cid)
                    return
            except Exception:
                self._cards.clear()
                self._order.clear()
        self._seed_builtin_presets()
        self._persist()

    def _persist(self) -> None:
        if self.vault_path is None:
            return
        self.vault_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema": "zoe-ingredients-vault/v1",
            "constitutional": dict(CONSTITUTIONAL_INVARIANTS),
            "cards": [self._cards[cid] for cid in self._order if cid in self._cards],
        }
        self.vault_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def list_cards(self) -> list[dict[str, Any]]:
        return [dict(self._cards[cid]) for cid in self._order if cid in self._cards]

    def get_card(self, card_id: str) -> dict[str, Any]:
        if card_id not in self._cards:
            raise KeyError(f"Unknown style card id: {card_id!r}")
        return dict(self._cards[card_id])

    def save_card(
        self,
        card: dict[str, Any],
        locked_invariants: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        validate_style_card(card)
        stored = dict(card)
        stored.setdefault("constitutional", dict(CONSTITUTIONAL_INVARIANTS))
        if locked_invariants is not None:
            stored["locked_invariants"] = dict(locked_invariants)
        else:
            stored.setdefault(
                "locked_invariants",
                {
                    "lock_palette": True,
                    "lock_margins": True,
                    "framing_preset": stored.get("composition", {}).get("recommended_framing", "folio-spread"),
                },
            )
        cid = str(stored["id"])
        if cid not in self._cards:
            self._order.append(cid)
        self._cards[cid] = stored
        self._persist()
        return dict(stored)

    def extract_and_save(
        self,
        source: Path | str | bytes | Image.Image,
        title: str = "Extracted Plate",
        locked_invariants: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        card = extract_style_ingredient(source, title=title)
        card["telemetry"] = analyze_frame_telemetry(source)
        card["is_builtin"] = False
        return self.save_card(card, locked_invariants=locked_invariants)

    def delete_card(self, card_id: str) -> bool:
        if card_id not in self._cards:
            return False
        if self._cards[card_id].get("is_builtin"):
            raise ValueError("Built-in studio presets cannot be deleted")
        del self._cards[card_id]
        self._order = [cid for cid in self._order if cid != card_id]
        self._persist()
        return True
