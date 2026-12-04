"""Multi-shot storyboard continuity timeline and GEM Spatial IR shot builder."""
from __future__ import annotations

import copy
import math
from typing import Any

from .constants import (
    CONSTITUTIONAL_INVARIANTS,
    FRAMING_PRESETS,
    SCENE_TIMELINE_CONTRACT,
)
from .gem_spatial_ir import (
    GemTransactionLog,
    build_framing_ir,
    verify_spatial_ir,
)
from .ingredients_vault import IngredientsVault


def _normalize_margins(raw: dict[str, Any] | None) -> dict[str, float]:
    base = {"top": 0.10, "bottom": 0.12, "inner": 0.08, "outer": 0.08}
    if not isinstance(raw, dict):
        return base
    out: dict[str, float] = {}
    for k, dv in base.items():
        val = raw.get(k, dv)
        if not isinstance(val, (int, float)) or isinstance(val, bool) or not math.isfinite(float(val)):
            raise ValueError(f"Margin {k!r} must be finite numeric, got {val!r}")
        out[k] = round(max(0.02, min(0.42, float(val))), 4)
    return out


def _normalize_focal_anchor(
    raw: Any,
    fallback: dict[str, Any] | None = None,
) -> dict[str, float]:
    if raw is None:
        source = fallback if isinstance(fallback, dict) else {"x": 0.5, "y": 0.45}
    elif isinstance(raw, dict):
        source = raw
    else:
        raise ValueError(f"focal_anchor must be an object with numeric x and y, got {type(raw).__name__}")

    coords: dict[str, float] = {}
    for axis, default_val in (("x", 0.5), ("y", 0.45)):
        val = source.get(axis, default_val)
        if isinstance(val, bool) or val is None:
            raise ValueError(f"focal_anchor.{axis} must be a finite number, got {val!r}")
        try:
            f = float(val)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"focal_anchor.{axis} must be a finite number, got {val!r}") from exc
        if not math.isfinite(f):
            raise ValueError(f"focal_anchor.{axis} must be finite, got {val!r}")
        coords[axis] = round(max(0.1, min(0.9, f)), 4)
    return coords


class SceneBuilder:
    """Builds, updates, and validates multi-shot Scene Builder sequences."""

    def create_default_sequence(
        self,
        vault: IngredientsVault,
        sequence_id: str = "default-folio",
        style_card_id: str = "preset_nocturnal_ruby_folio",
        theme_mode: str = "dark",
    ) -> dict[str, Any]:
        cards = vault.list_cards()
        if not cards:
            raise RuntimeError("IngredientsVault has no seeded style cards")
        chosen_id = style_card_id
        try:
            vault.get_card(chosen_id)
        except KeyError:
            chosen_id = cards[0]["id"]

        sequence = {
            "contract": SCENE_TIMELINE_CONTRACT,
            "sequence_id": sequence_id,
            "title": "Zoe Creative Renaissance Storyboard",
            "primary_style_card_id": chosen_id,
            "theme_mode": "light" if theme_mode == "light" else "dark",
            "lock_palette": True,
            "shots": [
                {
                    "shot_id": "shot_01",
                    "title": "01. Opening Thesis",
                    "caption": "Establish editorial ground, folio margins, and focal anchor.",
                    "motif": "Portrait Plate",
                    "style_card_id": chosen_id,
                    "framing_preset": "folio-spread",
                    "audio_mood": "ruby",
                    "duration_sec": 2.4,
                    "focal_anchor": {"x": 0.5, "y": 0.42},
                    "lock_palette": True,
                },
                {
                    "shot_id": "shot_02",
                    "title": "02. Spatial Evidence",
                    "caption": "Project GEM Spatial IR frame geometry and symmetry vectors.",
                    "motif": "GEM Vector Crest",
                    "style_card_id": chosen_id,
                    "framing_preset": "4:3",
                    "audio_mood": "teal",
                    "duration_sec": 2.8,
                    "focal_anchor": {"x": 0.38, "y": 0.44},
                    "lock_palette": True,
                },
                {
                    "shot_id": "shot_03",
                    "title": "03. Honest Boundary",
                    "caption": "Seal advisory-only provenance, WCAG audit, and output capsule.",
                    "motif": "Folio Spread",
                    "style_card_id": chosen_id,
                    "framing_preset": "16:9",
                    "audio_mood": "amber",
                    "duration_sec": 2.4,
                    "focal_anchor": {"x": 0.62, "y": 0.48},
                    "lock_palette": True,
                },
            ],
            "constitutional": dict(CONSTITUTIONAL_INVARIANTS),
        }
        return self.compile_sequence(sequence, vault)

    def compile_sequence(
        self,
        sequence: dict[str, Any],
        vault: IngredientsVault,
    ) -> dict[str, Any]:
        """Resolve inherited Style Ingredient tokens, compute t0..t1, and verify GEM Spatial IR."""
        seq = copy.deepcopy(sequence)
        seq.setdefault("contract", SCENE_TIMELINE_CONTRACT)
        seq.setdefault("sequence_id", "default-folio")
        seq.setdefault("title", "Zoe Creative Renaissance Storyboard")
        theme_mode = "light" if seq.get("theme_mode") == "light" else "dark"
        seq["theme_mode"] = theme_mode
        global_lock = bool(seq.get("lock_palette", True))
        seq["lock_palette"] = global_lock

        cards_by_id = {c["id"]: c for c in vault.list_cards()}
        default_card_id = seq.get("primary_style_card_id") or next(iter(cards_by_id))
        if default_card_id not in cards_by_id:
            default_card_id = next(iter(cards_by_id))
        seq["primary_style_card_id"] = default_card_id

        raw_shots = seq.get("shots")
        if not isinstance(raw_shots, list) or not raw_shots:
            raise ValueError("Sequence must contain at least one shot")

        t_cursor = 0.0
        compiled_shots: list[dict[str, Any]] = []
        for idx, raw in enumerate(raw_shots):
            if not isinstance(raw, dict):
                raise ValueError(f"shots[{idx}] must be an object")
            shot = copy.deepcopy(raw)
            shot_id = str(shot.get("shot_id") or f"shot_{idx + 1:02d}").strip()
            shot["shot_id"] = shot_id
            shot["index"] = idx
            shot["title"] = str(shot.get("title") or f"Shot {idx + 1}").strip()[:80]
            shot["caption"] = str(shot.get("caption") or "").strip()[:240]
            shot["motif"] = str(shot.get("motif") or "Folio Spread").strip()

            lock_shot = bool(shot.get("lock_palette", global_lock))
            shot["lock_palette"] = lock_shot
            card_id = default_card_id if (global_lock and lock_shot) else str(shot.get("style_card_id") or default_card_id)
            if card_id not in cards_by_id:
                raise KeyError(f"Shot {shot_id!r} references unknown style_card_id {card_id!r}")
            shot["style_card_id"] = card_id
            card = cards_by_id[card_id]

            dur = shot.get("duration_sec", 2.4)
            if isinstance(dur, bool) or not isinstance(dur, (int, float)) or not math.isfinite(float(dur)) or float(dur) <= 0:
                raise ValueError(f"Shot {shot_id!r} duration_sec must be finite and > 0, got {dur!r}")
            dur_f = round(max(0.25, min(60.0, float(dur))), 3)
            shot["duration_sec"] = dur_f
            shot["t0"] = round(t_cursor, 3)
            t_cursor += dur_f
            shot["t1"] = round(t_cursor, 3)

            framing = str(shot.get("framing_preset") or card.get("composition", {}).get("recommended_framing") or "folio-spread")
            if framing not in FRAMING_PRESETS:
                framing = "folio-spread"
            shot["framing_preset"] = framing

            palette = dict(card["themes"][theme_mode])
            if not lock_shot and isinstance(shot.get("palette_override"), dict):
                for pk, pv in shot["palette_override"].items():
                    if pk in palette and isinstance(pv, str):
                        palette[pk] = pv
            shot["resolved_palette"] = palette

            margins = _normalize_margins(shot.get("margins") or card.get("proportions", {}).get("margins"))
            shot["margins"] = margins

            raw_anchor = shot.get("focal_anchor") if "focal_anchor" in shot else None
            fallback_anchor = card.get("composition", {}).get("primary_anchor")
            shot["focal_anchor"] = _normalize_focal_anchor(raw_anchor, fallback_anchor)
            shot["audio_mood"] = str(shot.get("audio_mood") or card.get("mood") or "ruby")

            tx = GemTransactionLog(scene_id=f"{seq['sequence_id']}_{shot_id}")
            tx.record_state(f"Inherited style card {card_id} ({theme_mode})")
            tx.record_begin(framing)
            spatial_ir = build_framing_ir(
                scene_id=f"{seq['sequence_id']}_{shot_id}",
                framing=framing,
                margins=margins,
                palette=palette,
                anchor=shot["focal_anchor"],
                camera_rect=shot.get("camera_rect"),
                title=shot["title"],
                caption=shot["caption"],
            )
            ir_report = verify_spatial_ir(spatial_ir)
            tx.record_emit(spatial_ir, ir_report)

            shot["gem_spatial_ir"] = spatial_ir
            shot["ir_verification"] = ir_report
            shot["gem_transaction"] = tx.to_dict()
            compiled_shots.append(shot)

        seq["shots"] = compiled_shots
        seq["total_duration_sec"] = round(t_cursor, 3)
        seq["constitutional"] = dict(CONSTITUTIONAL_INVARIANTS)
        seq["continuity"] = self.validate_continuity(seq, vault)
        return seq

    def update_sequence(
        self,
        current: dict[str, Any],
        vault: IngredientsVault,
        updates: dict[str, Any],
    ) -> dict[str, Any]:
        """Apply partial updates (title, theme_mode, primary_style_card_id, shots, reorder) and recompile."""
        if not isinstance(updates, dict):
            raise ValueError("Sequence updates must be an object")
        seq = copy.deepcopy(current)

        for key in ("title", "primary_style_card_id", "theme_mode", "lock_palette"):
            if key in updates and updates[key] is not None:
                seq[key] = updates[key]

        if "shots" in updates and updates["shots"] is not None:
            if not isinstance(updates["shots"], list) or not updates["shots"]:
                raise ValueError("updates.shots must be a non-empty list")
            seq["shots"] = copy.deepcopy(updates["shots"])

        if "add_shot" in updates and isinstance(updates["add_shot"], dict):
            new_shot = copy.deepcopy(updates["add_shot"])
            existing_ids = {s.get("shot_id") for s in seq["shots"]}
            if not new_shot.get("shot_id") or new_shot["shot_id"] in existing_ids:
                new_shot["shot_id"] = f"shot_{len(seq['shots']) + 1:02d}"
            seq["shots"].append(new_shot)

        if "remove_shot_id" in updates and updates["remove_shot_id"]:
            rid = str(updates["remove_shot_id"])
            filtered = [s for s in seq["shots"] if s.get("shot_id") != rid]
            if not filtered:
                raise ValueError("Cannot remove the last remaining shot in a sequence")
            seq["shots"] = filtered

        if "reorder_shot_ids" in updates and isinstance(updates["reorder_shot_ids"], list):
            by_id = {s["shot_id"]: s for s in seq["shots"]}
            reordered = [by_id[sid] for sid in updates["reorder_shot_ids"] if sid in by_id]
            for s in seq["shots"]:
                if s["shot_id"] not in set(updates["reorder_shot_ids"]):
                    reordered.append(s)
            if reordered:
                seq["shots"] = reordered

        return self.compile_sequence(seq, vault)

    def validate_continuity(
        self,
        sequence: dict[str, Any],
        vault: IngredientsVault,
    ) -> dict[str, Any]:
        """Verify cross-shot temporal monotonicity, locked palette invariants, and GEM IR checks."""
        issues: list[str] = []
        shots = sequence.get("shots") or []
        if not shots:
            issues.append("Sequence contains zero shots")

        primary_id = sequence.get("primary_style_card_id")
        theme_mode = "light" if sequence.get("theme_mode") == "light" else "dark"
        global_lock = bool(sequence.get("lock_palette", True))
        expected_palette = None
        if primary_id:
            try:
                expected_palette = vault.get_card(primary_id)["themes"][theme_mode]
            except KeyError:
                issues.append(f"Primary style card {primary_id!r} missing from vault")

        prev_t1 = 0.0
        for idx, shot in enumerate(shots):
            sid = shot.get("shot_id", f"shot_{idx}")
            dur = float(shot.get("duration_sec", 0.0))
            t0 = float(shot.get("t0", -1.0))
            t1 = float(shot.get("t1", -1.0))
            if not (math.isfinite(dur) and dur > 0.0):
                issues.append(f"{sid}: non-positive or non-finite duration {dur}")
            if abs(t0 - prev_t1) > 0.01:
                issues.append(f"{sid}: temporal gap/overlap (t0={t0}, expected {prev_t1})")
            if t1 <= t0:
                issues.append(f"{sid}: t1 ({t1}) must exceed t0 ({t0})")
            prev_t1 = t1

            margins = shot.get("margins") or {}
            if margins.get("inner", 0) + margins.get("outer", 0) >= 0.9:
                issues.append(f"{sid}: horizontal margins leave insufficient safe stage")
            if margins.get("top", 0) + margins.get("bottom", 0) >= 0.9:
                issues.append(f"{sid}: vertical margins leave insufficient safe stage")

            if global_lock and shot.get("lock_palette", True) and expected_palette is not None:
                if shot.get("resolved_palette") != expected_palette:
                    issues.append(f"{sid}: locked palette diverged from primary card {primary_id!r}")

            ir_rep = shot.get("ir_verification") or {}
            if not ir_rep.get("passed", False):
                issues.append(f"{sid}: GEM Spatial IR verification failed")

        return {
            "passed": len(issues) == 0,
            "shot_count": len(shots),
            "total_duration_sec": round(prev_t1, 3),
            "issues": issues,
        }

    def build_scene_bundle(
        self,
        sequence: dict[str, Any],
        vault: IngredientsVault,
    ) -> dict[str, Any]:
        """Assemble complete bundle consumed by RendererAdapters."""
        primary_card = vault.get_card(sequence["primary_style_card_id"])
        cards = {c["id"]: c for c in vault.list_cards()}
        return {
            "contract": SCENE_TIMELINE_CONTRACT,
            "sequence": sequence,
            "primary_style_card": primary_card,
            "style_cards": cards,
            "constitutional": dict(CONSTITUTIONAL_INVARIANTS),
        }
