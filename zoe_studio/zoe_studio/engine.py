"""Thread-safe StudioEngine orchestrating Vault, Aesthetics Extractor, GEM IR, Scene Builder, Audio & Adapters."""
from __future__ import annotations

from collections import OrderedDict
import json
from pathlib import Path
import tempfile
import threading
from typing import Any

from .aesthetics_extractor import extract_style_ingredient
from .constants import (
    CONSTITUTIONAL_INVARIANTS,
    FRAMING_PRESETS,
    HONEST_IDENTITY,
    HONEST_NOTICE,
    MOOD_PROFILES,
    NINE_SISTERS_COUNCIL,
)
from .ingredients_vault import IngredientsVault, analyze_frame_telemetry
from .renderer_adapter import AdapterRegistry, RendererAdapterProtocol, SequenceArtifact
from .sample_plates import get_sample_plate_image, list_sample_plates, render_plate_png
from .scene_builder import SceneBuilder
from .voice_cues import DEFAULT_SAMPLE_RATE, build_audio_manifest


class StudioEngine:
    """Thread-safe stateful orchestrator for Zoe Creative Renaissance Studio."""

    def __init__(self, state_dir: str | Path | None = None, max_artifacts: int = 96) -> None:
        self.lock = threading.RLock()
        self._temp_dir: tempfile.TemporaryDirectory[str] | None = None
        if state_dir is not None:
            self.state_dir: Path | None = Path(state_dir)
            self.state_dir.mkdir(parents=True, exist_ok=True)
            self._work_dir = self.state_dir
        else:
            self.state_dir = None
            self._temp_dir = tempfile.TemporaryDirectory(prefix="zoe_studio_state_")
            self._work_dir = Path(self._temp_dir.name)

        self.vault = IngredientsVault(self._work_dir / "vault.json")
        self.scene_builder = SceneBuilder()
        self.adapters = AdapterRegistry()

        self._sequence_path = self._work_dir / "sequence.json"
        self._sequences: dict[str, dict[str, Any]] = {}
        self.active_sequence_id = "default-folio"
        self._load_or_init_sequence()

        self._max_artifacts = max(16, int(max_artifacts))
        self._artifacts: OrderedDict[str, dict[str, Any]] = OrderedDict()
        self._artifact_seq = 0

    def close(self) -> None:
        with self.lock:
            self._artifacts.clear()
            if self._temp_dir is not None:
                self._temp_dir.cleanup()
                self._temp_dir = None

    def _load_or_init_sequence(self) -> None:
        if self._sequence_path.is_file():
            try:
                loaded = json.loads(self._sequence_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict) and loaded.get("shots"):
                    compiled = self.scene_builder.compile_sequence(loaded, self.vault)
                    sid = str(compiled["sequence_id"])
                    self._sequences[sid] = compiled
                    self.active_sequence_id = sid
                    return
            except Exception:
                pass
        default_seq = self.scene_builder.create_default_sequence(self.vault, sequence_id=self.active_sequence_id)
        self._sequences[self.active_sequence_id] = default_seq
        self._persist_sequence()

    def _persist_sequence(self) -> None:
        try:
            self._sequence_path.parent.mkdir(parents=True, exist_ok=True)
            seq = self._sequences[self.active_sequence_id]
            self._sequence_path.write_text(json.dumps(seq, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass

    def _store_artifact(
        self,
        kind: str,
        ext: str,
        mime_type: str,
        filename: str,
        data: bytes,
    ) -> dict[str, Any]:
        with self.lock:
            self._artifact_seq += 1
            aid = f"{self._artifact_seq:08x}"
            record = {
                "id": aid,
                "kind": kind,
                "ext": ext,
                "mime_type": mime_type,
                "filename": filename,
                "url": f"/api/{kind}/{aid}.{ext}",
                "data": bytes(data),
            }
            self._artifacts[aid] = record
            while len(self._artifacts) > self._max_artifacts:
                self._artifacts.popitem(last=False)
            return {k: v for k, v in record.items() if k != "data"}

    def get_artifact(self, kind: str, artifact_id: str) -> bytes | None:
        with self.lock:
            rec = self._artifacts.get(artifact_id)
            if rec is None or rec["kind"] != kind:
                return None
            return rec["data"]

    def get_artifact_record(self, kind: str, artifact_id: str) -> dict[str, Any] | None:
        with self.lock:
            rec = self._artifacts.get(artifact_id)
            if rec is None or rec["kind"] != kind:
                return None
            return dict(rec)

    def get_sample_plate_png(self, plate_id: str, width: int = 480, height: int = 320) -> bytes:
        return render_plate_png(plate_id, width=width, height=height)

    def get_status(self) -> dict[str, Any]:
        with self.lock:
            seq = self._sequences[self.active_sequence_id]
            return {
                "studio": "Zoe Creative Renaissance Studio",
                "version": "0.1.0",
                "constitutional": dict(CONSTITUTIONAL_INVARIANTS),
                "honest_identity": dict(HONEST_IDENTITY),
                "honest_notice": HONEST_NOTICE,
                "council": list(NINE_SISTERS_COUNCIL),
                "framing_presets": {k: dict(v) for k, v in FRAMING_PRESETS.items()},
                "mood_profiles": {k: {"label": v["label"], "base_hz": v["base_hz"]} for k, v in MOOD_PROFILES.items()},
                "sample_plates": list_sample_plates(),
                "vault": self.vault.list_cards(),
                "active_sequence_id": self.active_sequence_id,
                "sequence": seq,
                "adapters": self.adapters.list_adapters(),
            }

    def list_vault(self) -> list[dict[str, Any]]:
        with self.lock:
            return self.vault.list_cards()

    def save_style_card(
        self,
        card: dict[str, Any],
        locked_invariants: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        with self.lock:
            saved = self.vault.save_card(card, locked_invariants=locked_invariants)
            # Recompile sequence in case updated card is active
            seq = self._sequences[self.active_sequence_id]
            self._sequences[self.active_sequence_id] = self.scene_builder.compile_sequence(seq, self.vault)
            self._persist_sequence()
            return saved

    def extract_aesthetics(
        self,
        image_source: Any = None,
        plate_id: str | None = None,
        title: str | None = None,
        save_to_vault: bool = True,
    ) -> dict[str, Any]:
        """Extract Style Ingredient Card + Fieldglass telemetry from a local image or built-in plate."""
        if image_source is None and not plate_id:
            raise ValueError("Provide either image_source or plate_id")

        if plate_id is not None and image_source is None:
            img = get_sample_plate_image(plate_id, width=480, height=320)
            eff_title = title or plate_id.replace("-", " ").title()
            source: Any = img
        else:
            source = image_source
            eff_title = title or "Extracted Plate"

        card = extract_style_ingredient(source, title=eff_title)
        card["telemetry"] = analyze_frame_telemetry(source)
        card["is_builtin"] = False
        if plate_id:
            card["plate_id"] = plate_id

        with self.lock:
            if save_to_vault:
                card = self.vault.save_card(card)
        return card

    def get_sequence(self, sequence_id: str | None = None) -> dict[str, Any]:
        with self.lock:
            sid = sequence_id or self.active_sequence_id
            if sid not in self._sequences:
                raise KeyError(f"Unknown sequence_id: {sid!r}")
            return dict(self._sequences[sid])

    def update_sequence(
        self,
        updates: dict[str, Any],
        sequence_id: str | None = None,
    ) -> dict[str, Any]:
        with self.lock:
            sid = sequence_id or self.active_sequence_id
            if sid not in self._sequences:
                raise KeyError(f"Unknown sequence_id: {sid!r}")
            updated = self.scene_builder.update_sequence(self._sequences[sid], self.vault, updates)
            self._sequences[sid] = updated
            if sid == self.active_sequence_id:
                self._persist_sequence()
            return updated

    def register_adapter(self, adapter: RendererAdapterProtocol, replace: bool = True) -> dict[str, Any]:
        with self.lock:
            self.adapters.register_adapter(adapter, replace=replace)
            return {
                "adapter_id": adapter.adapter_id,
                "display_name": str(getattr(adapter, "display_name", adapter.adapter_id)),
                "supported_formats": list(getattr(adapter, "supported_formats", ())),
            }

    def list_adapters(self) -> list[dict[str, Any]]:
        with self.lock:
            return self.adapters.list_adapters()

    def run_adapter(
        self,
        adapter_id: str,
        sequence_id: str | None = None,
    ) -> dict[str, Any]:
        """Validate scene and execute a built-in or custom BYO RendererAdapter."""
        with self.lock:
            sid = sequence_id or self.active_sequence_id
            if sid not in self._sequences:
                raise KeyError(f"Unknown sequence_id: {sid!r}")
            seq = self._sequences[sid]
            bundle = self.scene_builder.build_scene_bundle(seq, self.vault)
            adapter = self.adapters.get(adapter_id)

            validation = adapter.validate_scene(bundle)
            if not validation.valid:
                return {
                    "ok": False,
                    "adapter_id": adapter_id,
                    "sequence_id": sid,
                    "validation": validation.to_dict(),
                    "constitutional": dict(CONSTITUTIONAL_INVARIANTS),
                }

            seq_artifact: SequenceArtifact = adapter.render_sequence(bundle)
            seq_store = self._store_artifact(
                kind="render",
                ext=seq_artifact.primary_format,
                mime_type=seq_artifact.mime_type,
                filename=seq_artifact.filename,
                data=seq_artifact.data,
            )

            shot_summaries: list[dict[str, Any]] = []
            for s_art in seq_artifact.shot_artifacts:
                s_store = self._store_artifact(
                    kind="render",
                    ext=s_art.format,
                    mime_type=s_art.mime_type,
                    filename=s_art.filename,
                    data=s_art.data,
                )
                summary = s_art.to_summary()
                summary["artifact_url"] = s_store["url"]
                shot_summaries.append(summary)

            out = seq_artifact.to_summary()
            out["ok"] = True
            out["validation"] = validation.to_dict()
            out["artifact_url"] = seq_store["url"]
            out["shots"] = shot_summaries
            return out

    def render_audio(
        self,
        sequence_id: str | None = None,
        mood: str | None = None,
        stereo: bool = False,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
    ) -> dict[str, Any]:
        """Synthesize WAV audio cue & cadence track for the active or named sequence."""
        with self.lock:
            sid = sequence_id or self.active_sequence_id
            if sid not in self._sequences:
                raise KeyError(f"Unknown sequence_id: {sid!r}")
            seq = self._sequences[sid]
            shots = seq["shots"]
            default_mood = mood or str(shots[0].get("audio_mood", "ruby"))
            wav_bytes, manifest = build_audio_manifest(
                shots=shots,
                sample_rate=sample_rate,
                stereo=stereo,
                default_mood=default_mood,
            )
            stored = self._store_artifact(
                kind="audio",
                ext="wav",
                mime_type="audio/wav",
                filename=f"{sid}_cues.wav",
                data=wav_bytes,
            )
            manifest["audio_url"] = stored["url"]
            manifest["sequence_id"] = sid
            return manifest
