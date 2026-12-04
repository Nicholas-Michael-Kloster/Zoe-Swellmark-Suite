"""Tests for built-in RendererAdapters and custom BYO RendererAdapter registration & execution."""
from __future__ import annotations

import json
from typing import Any

from zoe_studio.engine import StudioEngine
from zoe_studio.renderer_adapter import (
    RenderArtifact,
    RendererAdapter,
    SequenceArtifact,
    ValidationResult,
)


class CustomMarkdownStoryboardAdapter(RendererAdapter):
    """Example custom BYO renderer adapter registered at runtime."""

    adapter_id = "byo-markdown-folio"
    display_name = "BYO Markdown Storyboard Exporter"
    supported_formats = ("md",)

    def validate_scene(self, scene_bundle: dict[str, Any]) -> ValidationResult:
        seq = scene_bundle.get("sequence") or {}
        shots = seq.get("shots") or []
        if not shots:
            return ValidationResult(valid=False, adapter_id=self.adapter_id, errors=["no shots"])
        return ValidationResult(valid=True, adapter_id=self.adapter_id)

    def render_shot(
        self,
        shot: dict[str, Any],
        style_card: dict[str, Any],
        spatial_ir: dict[str, Any],
    ) -> RenderArtifact:
        pal = shot.get("resolved_palette") or style_card["themes"]["dark"]
        md = "\n".join([
            f"## {shot['title']}",
            f"- Window: {shot['t0']}s to {shot['t1']}s",
            f"- Framing: {shot['framing_preset']} ({spatial_ir['canvas']['width']}x{spatial_ir['canvas']['height']})",
            f"- Ground: `{pal['ground']}` | Accent: `{pal['accent_primary']}`",
            f"- Caption: {shot['caption']}",
        ])
        return RenderArtifact(
            shot_id=shot["shot_id"],
            format="md",
            mime_type="text/markdown",
            filename=f"{shot['shot_id']}.md",
            data=md.encode("utf-8"),
        )

    def render_sequence(self, scene_bundle: dict[str, Any]) -> SequenceArtifact:
        seq = scene_bundle["sequence"]
        cards = scene_bundle["style_cards"]
        primary = scene_bundle["primary_style_card"]
        shot_arts = [
            self.render_shot(s, cards.get(s["style_card_id"], primary), s["gem_spatial_ir"])
            for s in seq["shots"]
        ]
        doc = f"# {seq['title']}\n\n" + "\n\n".join(a.data.decode("utf-8") for a in shot_arts)
        return SequenceArtifact(
            adapter_id=self.adapter_id,
            sequence_id=seq["sequence_id"],
            primary_format="md",
            mime_type="text/markdown",
            filename=f"{seq['sequence_id']}.md",
            data=doc.encode("utf-8"),
            shot_artifacts=shot_arts,
        )


def test_builtin_adapters_execution(isolated_engine: StudioEngine) -> None:
    adapters = {a["adapter_id"] for a in isolated_engine.list_adapters()}
    assert {"svg-folio", "json-ir-bundle", "raster-ppm-preview"} <= adapters

    # 1. svg-folio
    svg_res = isolated_engine.run_adapter("svg-folio")
    assert svg_res["ok"] is True
    assert svg_res["primary_format"] == "html"
    assert len(svg_res["shots"]) == 3
    aid = svg_res["artifact_url"].rsplit("/", 1)[-1].split(".", 1)[0]
    html_bytes = isolated_engine.get_artifact("render", aid)
    assert html_bytes is not None and b"<svg" in html_bytes

    # 2. json-ir-bundle
    json_res = isolated_engine.run_adapter("json-ir-bundle")
    assert json_res["ok"] is True
    jaid = json_res["artifact_url"].rsplit("/", 1)[-1].split(".", 1)[0]
    bundle = json.loads(isolated_engine.get_artifact("render", jaid).decode("utf-8"))
    assert bundle["bundle_contract"] == "zoe-studio-ir-bundle/v1"
    assert len(bundle["shots"]) == 3
    assert bundle["constitutional"]["advisory_only"] is True

    # 3. raster-ppm-preview
    ppm_res = isolated_engine.run_adapter("raster-ppm-preview")
    assert ppm_res["ok"] is True
    assert ppm_res["primary_format"] == "png"
    assert ppm_res["shots"][0]["format"] == "ppm"
    shot_aid = ppm_res["shots"][0]["artifact_url"].rsplit("/", 1)[-1].split(".", 1)[0]
    ppm_bytes = isolated_engine.get_artifact("render", shot_aid)
    assert ppm_bytes is not None and ppm_bytes.startswith(b"P6\n")


def test_custom_byo_renderer_adapter_registration_and_run(isolated_engine: StudioEngine) -> None:
    custom = CustomMarkdownStoryboardAdapter()
    reg_info = isolated_engine.register_adapter(custom)
    assert reg_info["adapter_id"] == "byo-markdown-folio"

    run_res = isolated_engine.run_adapter("byo-markdown-folio")
    assert run_res["ok"] is True
    assert run_res["primary_format"] == "md"
    assert len(run_res["shots"]) == 3

    aid = run_res["artifact_url"].rsplit("/", 1)[-1].split(".", 1)[0]
    md_text = isolated_engine.get_artifact("render", aid).decode("utf-8")
    assert "# Zoe Creative Renaissance Storyboard" in md_text
    assert "## 01. Opening Thesis" in md_text
