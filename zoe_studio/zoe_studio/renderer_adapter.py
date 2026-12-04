"""Pluggable BYO Renderer Adapter contract, Registry, and 3 built-in reference adapters."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import hashlib
import html
import io
import json
from typing import Any, Protocol, runtime_checkable

from PIL import Image, ImageDraw

from .aesthetics_extractor import hex_to_rgb
from .constants import CONSTITUTIONAL_INVARIANTS
from .gem_spatial_ir import ir_to_svg, verify_spatial_ir


@dataclass
class ValidationResult:
    """Result returned by `RendererAdapter.validate_scene(scene_bundle)`."""

    valid: bool
    adapter_id: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": bool(self.valid),
            "adapter_id": self.adapter_id,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
        }


@dataclass
class RenderArtifact:
    """Single rendered shot artifact produced by `render_shot(...)`."""

    shot_id: str
    format: str
    mime_type: str
    filename: str
    data: bytes
    sha256: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.sha256:
            self.sha256 = hashlib.sha256(self.data).hexdigest()

    def to_summary(self) -> dict[str, Any]:
        return {
            "shot_id": self.shot_id,
            "format": self.format,
            "mime_type": self.mime_type,
            "filename": self.filename,
            "byte_length": len(self.data),
            "sha256": self.sha256,
            "metadata": dict(self.metadata),
        }


@dataclass
class SequenceArtifact:
    """Complete rendered sequence output produced by `render_sequence(...)`."""

    adapter_id: str
    sequence_id: str
    primary_format: str
    mime_type: str
    filename: str
    data: bytes
    shot_artifacts: list[RenderArtifact] = field(default_factory=list)
    sha256: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.sha256:
            self.sha256 = hashlib.sha256(self.data).hexdigest()

    def to_summary(self) -> dict[str, Any]:
        return {
            "adapter_id": self.adapter_id,
            "sequence_id": self.sequence_id,
            "primary_format": self.primary_format,
            "mime_type": self.mime_type,
            "filename": self.filename,
            "byte_length": len(self.data),
            "sha256": self.sha256,
            "shots": [s.to_summary() for s in self.shot_artifacts],
            "metadata": dict(self.metadata),
            "constitutional": dict(CONSTITUTIONAL_INVARIANTS),
        }


@runtime_checkable
class RendererAdapterProtocol(Protocol):
    """Structural typing protocol for pluggable BYO renderer adapters."""

    adapter_id: str
    display_name: str
    supported_formats: tuple[str, ...]

    def validate_scene(self, scene_bundle: dict[str, Any]) -> ValidationResult: ...
    def render_shot(
        self,
        shot: dict[str, Any],
        style_card: dict[str, Any],
        spatial_ir: dict[str, Any],
    ) -> RenderArtifact: ...
    def render_sequence(self, scene_bundle: dict[str, Any]) -> SequenceArtifact: ...


class RendererAdapter(ABC):
    """Abstract base class for pluggable BYO renderer adapters."""

    adapter_id: str = ""
    display_name: str = ""
    supported_formats: tuple[str, ...] = ()

    @abstractmethod
    def validate_scene(self, scene_bundle: dict[str, Any]) -> ValidationResult:
        raise NotImplementedError

    @abstractmethod
    def render_shot(
        self,
        shot: dict[str, Any],
        style_card: dict[str, Any],
        spatial_ir: dict[str, Any],
    ) -> RenderArtifact:
        raise NotImplementedError

    @abstractmethod
    def render_sequence(self, scene_bundle: dict[str, Any]) -> SequenceArtifact:
        raise NotImplementedError


def _validate_common_bundle(adapter_id: str, scene_bundle: dict[str, Any]) -> ValidationResult:
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(scene_bundle, dict):
        return ValidationResult(valid=False, adapter_id=adapter_id, errors=["scene_bundle must be a dict"])
    seq = scene_bundle.get("sequence")
    if not isinstance(seq, dict):
        errors.append("scene_bundle missing sequence dict")
        return ValidationResult(valid=False, adapter_id=adapter_id, errors=errors)
    shots = seq.get("shots")
    if not isinstance(shots, list) or not shots:
        errors.append("sequence must contain at least one shot")
        return ValidationResult(valid=False, adapter_id=adapter_id, errors=errors)

    for idx, shot in enumerate(shots):
        ir = shot.get("gem_spatial_ir")
        if not isinstance(ir, dict):
            errors.append(f"shots[{idx}] missing gem_spatial_ir")
            continue
        rep = verify_spatial_ir(ir)
        if not rep.get("passed"):
            errors.append(f"shots[{idx}] failed GEM Spatial IR verification")

    cont = seq.get("continuity") or {}
    if not cont.get("passed", True):
        warnings.append("Sequence continuity check reported warnings")

    return ValidationResult(valid=len(errors) == 0, adapter_id=adapter_id, errors=errors, warnings=warnings)


class SvgFolioAdapter(RendererAdapter):
    """Built-in adapter emitting per-shot SVG plates + combined HTML contact sheet."""

    adapter_id = "svg-folio"
    display_name = "SVG Folio & Contact Sheet"
    supported_formats = ("svg", "html")

    def validate_scene(self, scene_bundle: dict[str, Any]) -> ValidationResult:
        return _validate_common_bundle(self.adapter_id, scene_bundle)

    def render_shot(
        self,
        shot: dict[str, Any],
        style_card: dict[str, Any],
        spatial_ir: dict[str, Any],
    ) -> RenderArtifact:
        palette = shot.get("resolved_palette") or style_card.get("themes", {}).get("dark") or {}
        svg_text = ir_to_svg(spatial_ir, theme_tokens=palette, show_grid=True, width_px=720)
        data = svg_text.encode("utf-8")
        sid = str(shot.get("shot_id", "shot"))
        return RenderArtifact(
            shot_id=sid,
            format="svg",
            mime_type="image/svg+xml",
            filename=f"{sid}.svg",
            data=data,
            metadata={"framing": shot.get("framing_preset", "folio-spread")},
        )

    def render_sequence(self, scene_bundle: dict[str, Any]) -> SequenceArtifact:
        val = self.validate_scene(scene_bundle)
        if not val.valid:
            raise ValueError(f"Scene validation failed: {val.errors}")
        seq = scene_bundle["sequence"]
        cards = scene_bundle.get("style_cards", {})
        primary_card = scene_bundle["primary_style_card"]

        shot_artifacts: list[RenderArtifact] = []
        figure_blocks: list[str] = []
        for shot in seq["shots"]:
            card = cards.get(shot.get("style_card_id"), primary_card)
            art = self.render_shot(shot, card, shot["gem_spatial_ir"])
            shot_artifacts.append(art)
            svg_markup = art.data.decode("utf-8")
            figure_blocks.append(
                "<section>"
                f"<h2>{html.escape(str(shot.get('title', shot['shot_id'])))}</h2>"
                f"<p>{html.escape(str(shot.get('caption', '')))}</p>"
                f"<p>Window: {shot.get('t0', 0):.2f}s - {shot.get('t1', 0):.2f}s | "
                f"Framing: {html.escape(str(shot.get('framing_preset', 'folio-spread')))}</p>"
                f"{svg_markup}"
                "</section>"
            )

        html_doc = "\n".join([
            "<!doctype html>",
            '<html lang="en">',
            "<head>",
            '<meta charset="utf-8">',
            f"<title>{html.escape(str(seq.get('title', 'Zoe Studio Contact Sheet')))}</title>",
            "</head>",
            "<body>",
            f"<h1>{html.escape(str(seq.get('title', 'Zoe Studio Contact Sheet')))}</h1>",
            "<p>Advisory creative storyboard folio - zero cloud uploads, local GEM Spatial IR.</p>",
            *figure_blocks,
            "</body>",
            "</html>",
        ])
        seq_id = str(seq.get("sequence_id", "default-folio"))
        return SequenceArtifact(
            adapter_id=self.adapter_id,
            sequence_id=seq_id,
            primary_format="html",
            mime_type="text/html",
            filename=f"{seq_id}_contact_sheet.html",
            data=html_doc.encode("utf-8"),
            shot_artifacts=shot_artifacts,
            metadata={"shot_count": len(shot_artifacts)},
        )


class JsonIrBundleAdapter(RendererAdapter):
    """Built-in adapter emitting deterministic SHA-256-sealed JSON + Spatial IR + CSS bundle."""

    adapter_id = "json-ir-bundle"
    display_name = "SHA-256 Sealed JSON + IR + CSS Bundle"
    supported_formats = ("json",)

    def validate_scene(self, scene_bundle: dict[str, Any]) -> ValidationResult:
        return _validate_common_bundle(self.adapter_id, scene_bundle)

    def render_shot(
        self,
        shot: dict[str, Any],
        style_card: dict[str, Any],
        spatial_ir: dict[str, Any],
    ) -> RenderArtifact:
        sid = str(shot.get("shot_id", "shot"))
        payload = {
            "shot_id": sid,
            "title": shot.get("title"),
            "caption": shot.get("caption"),
            "t0": shot.get("t0"),
            "t1": shot.get("t1"),
            "framing_preset": shot.get("framing_preset"),
            "resolved_palette": shot.get("resolved_palette"),
            "css_variables": style_card.get("css_variables", ""),
            "gem_spatial_ir": spatial_ir,
            "ir_verification": shot.get("ir_verification"),
            "constitutional": dict(CONSTITUTIONAL_INVARIANTS),
        }
        data = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return RenderArtifact(
            shot_id=sid,
            format="json",
            mime_type="application/json",
            filename=f"{sid}_ir.json",
            data=data,
        )

    def render_sequence(self, scene_bundle: dict[str, Any]) -> SequenceArtifact:
        val = self.validate_scene(scene_bundle)
        if not val.valid:
            raise ValueError(f"Scene validation failed: {val.errors}")
        seq = scene_bundle["sequence"]
        cards = scene_bundle.get("style_cards", {})
        primary_card = scene_bundle["primary_style_card"]

        shot_artifacts = [
            self.render_shot(s, cards.get(s.get("style_card_id"), primary_card), s["gem_spatial_ir"])
            for s in seq["shots"]
        ]
        bundle = {
            "bundle_contract": "zoe-studio-ir-bundle/v1",
            "sequence_id": seq.get("sequence_id"),
            "title": seq.get("title"),
            "theme_mode": seq.get("theme_mode"),
            "css_variables": primary_card.get("css_variables", ""),
            "wcag_audit": primary_card.get("wcag_audit"),
            "continuity": seq.get("continuity"),
            "shots": [
                {
                    "shot_id": art.shot_id,
                    "sha256": art.sha256,
                    "payload": json.loads(art.data.decode("utf-8")),
                }
                for art in shot_artifacts
            ],
            "constitutional": dict(CONSTITUTIONAL_INVARIANTS),
        }
        data = json.dumps(bundle, indent=2, sort_keys=True, ensure_ascii=False).encode("utf-8")
        seq_id = str(seq.get("sequence_id", "default-folio"))
        return SequenceArtifact(
            adapter_id=self.adapter_id,
            sequence_id=seq_id,
            primary_format="json",
            mime_type="application/json",
            filename=f"{seq_id}_bundle.json",
            data=data,
            shot_artifacts=shot_artifacts,
            metadata={"shot_count": len(shot_artifacts)},
        )


class RasterPpmPreviewAdapter(RendererAdapter):
    """Built-in adapter emitting deterministic raster PPM & PNG preview frames."""

    adapter_id = "raster-ppm-preview"
    display_name = "Deterministic Raster PPM/PNG Preview"
    supported_formats = ("ppm", "png")

    def _draw_shot_image(self, shot: dict[str, Any], spatial_ir: dict[str, Any], width: int = 360) -> Image.Image:
        cw = float(spatial_ir["canvas"]["width"])
        ch = float(spatial_ir["canvas"]["height"])
        height = max(120, int(round(width * (ch / cw))))
        sx = width / cw
        sy = height / ch

        pal = shot.get("resolved_palette") or {}
        ground_rgb = hex_to_rgb(pal.get("ground", "#12131a"))
        img = Image.new("RGB", (width, height), ground_rgb)
        draw = ImageDraw.Draw(img)

        def _col(val: Any, fallback: tuple[int, int, int]) -> tuple[int, int, int] | None:
            if not isinstance(val, str) or val.lower() == "none":
                return None
            if val.startswith("#"):
                return hex_to_rgb(val)
            return fallback

        for obj in spatial_ir["objects"]:
            otype = obj["type"]
            fill_c = _col(obj.get("fill", "none"), ground_rgb)
            stroke_c = _col(obj.get("stroke", "none"), (240, 234, 224))
            lw = max(1, int(round(float(obj.get("width", 12)) * min(sx, sy))))
            if otype == "rectangle":
                x0, y0, x1, y1 = obj["bounds"]
                draw.rectangle([x0 * sx, y0 * sy, x1 * sx, y1 * sy], fill=fill_c, outline=stroke_c, width=lw)
            elif otype == "ellipse":
                x0, y0, x1, y1 = obj["bounds"]
                draw.ellipse([x0 * sx, y0 * sy, x1 * sx, y1 * sy], fill=fill_c, outline=stroke_c, width=lw)
            elif otype == "line":
                (x0, y0), (x1, y1) = obj["points"]
                draw.line([x0 * sx, y0 * sy, x1 * sx, y1 * sy], fill=stroke_c or (240, 234, 224), width=lw)
            elif otype == "polyline":
                pts = [(p[0] * sx, p[1] * sy) for p in obj["points"]]
                draw.line(pts, fill=stroke_c or (240, 234, 224), width=lw)
            elif otype == "polygon":
                pts = [(p[0] * sx, p[1] * sy) for p in obj["points"]]
                draw.polygon(pts, fill=fill_c, outline=stroke_c)
            elif otype == "text":
                tx = float(obj["x"]) * sx
                ty = max(4.0, float(obj["y"]) * sy - 10.0)
                draw.text((tx, ty), str(obj.get("text", "")), fill=fill_c or (245, 240, 232))

        return img

    @staticmethod
    def _encode_ppm_p6(img: Image.Image) -> bytes:
        rgb = img.convert("RGB")
        header = f"P6\n{rgb.width} {rgb.height}\n255\n".encode("ascii")
        return header + rgb.tobytes()

    def validate_scene(self, scene_bundle: dict[str, Any]) -> ValidationResult:
        return _validate_common_bundle(self.adapter_id, scene_bundle)

    def render_shot(
        self,
        shot: dict[str, Any],
        style_card: dict[str, Any],
        spatial_ir: dict[str, Any],
    ) -> RenderArtifact:
        img = self._draw_shot_image(shot, spatial_ir, width=360)
        ppm_bytes = self._encode_ppm_p6(img)
        sid = str(shot.get("shot_id", "shot"))
        return RenderArtifact(
            shot_id=sid,
            format="ppm",
            mime_type="image/x-portable-pixmap",
            filename=f"{sid}.ppm",
            data=ppm_bytes,
            metadata={"width": img.width, "height": img.height},
        )

    def render_sequence(self, scene_bundle: dict[str, Any]) -> SequenceArtifact:
        val = self.validate_scene(scene_bundle)
        if not val.valid:
            raise ValueError(f"Scene validation failed: {val.errors}")
        seq = scene_bundle["sequence"]
        cards = scene_bundle.get("style_cards", {})
        primary_card = scene_bundle["primary_style_card"]

        frames: list[Image.Image] = []
        shot_artifacts: list[RenderArtifact] = []
        for shot in seq["shots"]:
            card = cards.get(shot.get("style_card_id"), primary_card)
            img = self._draw_shot_image(shot, shot["gem_spatial_ir"], width=360)
            frames.append(img)
            shot_artifacts.append(self.render_shot(shot, card, shot["gem_spatial_ir"]))

        gap = 12
        total_w = sum(f.width for f in frames) + gap * max(0, len(frames) - 1)
        max_h = max(f.height for f in frames)
        strip = Image.new("RGB", (total_w, max_h), (16, 18, 24))
        x = 0
        for f in frames:
            strip.paste(f, (x, (max_h - f.height) // 2))
            x += f.width + gap

        buf = io.BytesIO()
        strip.save(buf, format="PNG")
        seq_id = str(seq.get("sequence_id", "default-folio"))
        return SequenceArtifact(
            adapter_id=self.adapter_id,
            sequence_id=seq_id,
            primary_format="png",
            mime_type="image/png",
            filename=f"{seq_id}_storyboard.png",
            data=buf.getvalue(),
            shot_artifacts=shot_artifacts,
            metadata={"width": strip.width, "height": strip.height, "shot_count": len(frames)},
        )


class AdapterRegistry:
    """Registry managing built-in and caller-supplied BYO RendererAdapters."""

    def __init__(self) -> None:
        self._adapters: dict[str, RendererAdapterProtocol] = {}
        self.register_adapter(SvgFolioAdapter())
        self.register_adapter(JsonIrBundleAdapter())
        self.register_adapter(RasterPpmPreviewAdapter())

    def register_adapter(self, adapter: RendererAdapterProtocol, replace: bool = True) -> None:
        aid = getattr(adapter, "adapter_id", "")
        if not isinstance(aid, str) or not aid.strip():
            raise ValueError("Adapter must define a non-empty string adapter_id")
        for method_name in ("validate_scene", "render_shot", "render_sequence"):
            if not callable(getattr(adapter, method_name, None)):
                raise TypeError(f"Adapter {aid!r} missing required callable method {method_name!r}")
        if not replace and aid in self._adapters:
            raise ValueError(f"Adapter {aid!r} is already registered")
        self._adapters[aid] = adapter

    def unregister(self, adapter_id: str) -> bool:
        if adapter_id in ("svg-folio", "json-ir-bundle", "raster-ppm-preview"):
            raise ValueError("Built-in adapters cannot be unregistered")
        return self._adapters.pop(adapter_id, None) is not None

    def get(self, adapter_id: str) -> RendererAdapterProtocol:
        if adapter_id not in self._adapters:
            raise KeyError(f"Unknown renderer adapter: {adapter_id!r}")
        return self._adapters[adapter_id]

    def list_adapters(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for aid, ad in self._adapters.items():
            out.append({
                "adapter_id": aid,
                "display_name": str(getattr(ad, "display_name", aid)),
                "supported_formats": list(getattr(ad, "supported_formats", ())),
                "is_builtin": aid in ("svg-folio", "json-ir-bundle", "raster-ppm-preview"),
            })
        return out
