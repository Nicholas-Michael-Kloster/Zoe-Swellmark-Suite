"""Tests for clean-room GEM Spatial IR validator, assertions, framing presets, and SVG emitter."""
from __future__ import annotations

import pytest

from zoe_studio.gem_spatial_ir import (
    GemTransactionLog,
    SpatialIRError,
    build_framing_ir,
    ir_to_svg,
    verify_spatial_ir,
)


def test_all_seven_spatial_assertions_pass_and_fail_cleanly() -> None:
    doc = {
        "schema_version": 1,
        "id": "house_study",
        "canvas": {"width": 10000, "height": 6000},
        "objects": [
            {"id": "body", "type": "rectangle", "bounds": [2000, 2000, 8000, 5500], "fill": "#1e2230", "stroke": "#f5efe6", "width": 20},
            {"id": "roof", "type": "polygon", "points": [[1800, 2000], [5000, 600], [8200, 2000]], "fill": "#b62a44", "stroke": "#f5efe6", "width": 20},
            {"id": "win_l", "type": "rectangle", "bounds": [2600, 2600, 3600, 3400], "fill": "#d8a84a", "stroke": "#f5efe6", "width": 16},
            {"id": "win_r", "type": "rectangle", "bounds": [6400, 2600, 7400, 3400], "fill": "#d8a84a", "stroke": "#f5efe6", "width": 16},
            {"id": "ridge_tie", "type": "line", "points": [[5000, 600], [5000, 2000]], "stroke": "#f5efe6", "width": 12},
            {"id": "label", "type": "text", "x": 4500, "y": 4800, "text": "GEM HOUSE", "size": 200, "fill": "#f5efe6"},
        ],
        "constraints": [
            {"type": "inside_canvas", "object": "*"},
            {"type": "contains", "outer": "body", "inner": "win_l"},
            {"type": "contains", "outer": "body", "inner": "win_r"},
            {"type": "touches", "a": "body", "b": "roof"},
            {"type": "symmetric", "a": "win_l", "b": "win_r", "axis": "x", "center": 5000},
            {"type": "aligned", "a": "win_l", "b": "win_r", "edge": "top"},
            {"type": "nonoverlap", "a": "win_l", "b": "win_r"},
            {"type": "connected", "line": "ridge_tie", "target": "body", "anchor": "top"},
        ],
    }
    report = verify_spatial_ir(doc)
    assert report["passed"] is True
    assert report["checked_count"] == 8
    assert report["failed_count"] == 0

    svg = ir_to_svg(doc)
    assert "<svg" in svg
    assert 'id="win_l"' in svg
    assert "GEM HOUSE" in svg

    # Break symmetry & nonoverlap and confirm deterministic failure
    bad = {
        **doc,
        "objects": [
            o if o["id"] != "win_r" else {**o, "bounds": [3000, 2600, 4000, 3400]}
            for o in doc["objects"]
        ],
    }
    bad_report = verify_spatial_ir(bad)
    assert bad_report["passed"] is False
    failed_types = {r["type"] for r in bad_report["results"] if not r["passed"]}
    assert "symmetric" in failed_types
    assert "nonoverlap" in failed_types


@pytest.mark.parametrize("preset", ["folio-spread", "16:9", "4:3", "1:1", "centered-portrait", "rule-of-thirds"])
def test_build_framing_ir_and_transaction_log(preset: str) -> None:
    tx = GemTransactionLog(scene_id=f"tx_{preset}")
    tx.record_state("seed")
    tx.record_begin(preset)
    doc = build_framing_ir(scene_id=f"frame_{preset}", framing=preset, title=f"Study {preset}")
    rep = verify_spatial_ir(doc)
    emit_entry = tx.record_emit(doc, rep)

    assert rep["passed"] is True
    assert emit_entry["passed"] is True
    assert len(emit_entry["sha256"]) == 64
    assert [s["phase"] for s in tx.steps] == ["gem state", "gem begin", "gem emit"]


def test_malformed_spatial_ir_rejected() -> None:
    with pytest.raises(SpatialIRError):
        verify_spatial_ir({"schema_version": 1, "id": "bad", "canvas": {"width": 100, "height": 100}, "objects": [], "unknown": 1})

    with pytest.raises(SpatialIRError):
        verify_spatial_ir({
            "schema_version": 1,
            "id": "oob",
            "canvas": {"width": 1000, "height": 1000},
            "objects": [{"id": "r", "type": "rectangle", "bounds": [0, 0, 50000, 100]}],
        })
