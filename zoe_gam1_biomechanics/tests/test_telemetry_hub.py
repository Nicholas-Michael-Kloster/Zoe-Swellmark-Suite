"""Black-box acceptance tests for device calibration JSONs, telemetry_hub, and reports."""

from __future__ import annotations

import json
from pathlib import Path
import re
import pytest

from zoe_gam1.constitution import assert_constitutional_invariants
from zoe_gam1.telemetry_hub import (
    load_device_profile,
    render_one_page_report_html,
    render_one_page_report_markdown,
    run_full_benchmark_bundle,
    run_telemetry_pipeline,
    simulate_raw_streams,
    synchronize_and_segment,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
DEVICES_DIR = REPO_ROOT / "devices"

DEVICE_FILES = {
    "knee_exo_v5": "knee",
    "ankle_exo_a1": "ankle",
    "hip_exo_h1": "hip",
    "arm_rehab_r1": "arm",
}

EXPECTED_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data:; object-src 'none'; base-uri 'self'"
)


def _extract_weight_sum(profile_block: dict) -> float:
    if "weights" in profile_block and isinstance(profile_block["weights"], dict):
        weights = profile_block["weights"]
    else:
        weights = {k: v for k, v in profile_block.items() if k.startswith("w_") and isinstance(v, (int, float))}
    assert len(weights) >= 5
    for val in weights.values():
        assert val >= 0.0
    return float(sum(weights.values()))


@pytest.mark.parametrize("device_id,modality", list(DEVICE_FILES.items()))
def test_device_calibration_json_schema(device_id: str, modality: str):
    path = DEVICES_DIR / f"{device_id}.json"
    assert path.exists(), f"Missing device profile: {path}"
    data = json.loads(path.read_text(encoding="utf-8"))

    # Also test loader helper
    loaded = load_device_profile(device_id)
    assert loaded == data

    assert data["schema_version"] == "1.0.0"
    assert_constitutional_invariants(data["constitutional"])
    assert data["device_id"] == device_id
    assert data["modality"] == modality
    assert isinstance(data["display_name"], str) and len(data["display_name"]) > 0
    assert data["sample_rate_hz"] == 100

    norm = data["normalization"]
    assert norm["mass_kg_ref"] == 75.0
    assert norm["height_m_ref"] == 1.72
    assert "9.80665" in norm["bw_h_denominator_formula"]
    assert abs(norm["bw_h_ref_nm"] - (75.0 * 9.80665 * 1.72)) < 1e-3
    assert norm["moment_scale_fraction_bwh"] > 0.0

    limits = data["safety_limits"]
    assert limits["M_safe_max"] == 1.0
    assert limits["M_safe_max_nm_ref"] > 0.0
    if modality == "arm":
        assert limits["MTC_safe"] is None
    else:
        assert limits["MTC_safe"] == pytest.approx(0.018)
    assert limits["torque_saturation_nm"] > 0.0
    assert limits["pain_gate_threshold"] == pytest.approx(0.60)

    can_bus = data["can_bus"]
    assert can_bus["bitrate_kbps"] == 1000
    for can_id in ("0x100", "0x101", "0x102", "0x103"):
        assert can_id in can_bus["frames"]

    profiles = data["scoring_profiles"]
    assert abs(_extract_weight_sum(profiles["early"]) - 1.0) < 1e-9
    assert abs(_extract_weight_sum(profiles["late"]) - 1.0) < 1e-9


@pytest.mark.parametrize("modality,device_id", [
    ("knee", "knee_exo_v5"),
    ("ankle", "ankle_exo_a1"),
    ("hip", "hip_exo_h1"),
    ("arm", "arm_rehab_r1"),
])
@pytest.mark.parametrize("n_cycles", [10, 20, 35])
def test_simulate_and_segment_exact_cycle_counts_and_determinism(modality: str, device_id: str, n_cycles: int):
    profile = load_device_profile(device_id)
    raw1 = simulate_raw_streams(
        modality=modality,
        subject_id="subj01",
        session_id="wk2_ctrl_v4",
        controller_version="ctrl_v4",
        week_of_rehab=2,
        n_cycles=n_cycles,
        seed=1234,
    )
    raw2 = simulate_raw_streams(
        modality=modality,
        subject_id="subj01",
        session_id="wk2_ctrl_v4",
        controller_version="ctrl_v4",
        week_of_rehab=2,
        n_cycles=n_cycles,
        seed=1234,
    )
    assert len(raw1.can_frames) == len(raw2.can_frames) > 0
    seen_can_ids = {f.can_id for f in raw1.can_frames}
    assert {"0x100", "0x101", "0x102", "0x103"}.issubset(seen_can_ids)

    seg1 = synchronize_and_segment(raw1, profile)
    seg2 = synchronize_and_segment(raw2, profile)
    assert len(seg1) == n_cycles
    assert len(seg2) == n_cycles
    assert seg1 == seg2


def test_simulate_raw_streams_validation_errors():
    with pytest.raises(ValueError):
        simulate_raw_streams("knee", "subj01", "wk1", "ctrl_v4", 1, n_cycles=0)
    with pytest.raises(ValueError):
        simulate_raw_streams("ankle", "subj01", "wk1", "ctrl_v4", 1, n_cycles=-3)
    with pytest.raises(ValueError):
        simulate_raw_streams("hip", "subj01", "wk1", "ctrl_v4", 1, mass_kg=0.0)
    with pytest.raises(ValueError):
        simulate_raw_streams("arm", "subj01", "wk1", "ctrl_v4", 1, mass_kg=-65.0)
    with pytest.raises(ValueError):
        simulate_raw_streams("knee", "subj01", "wk1", "ctrl_v4", 1, height_m=0.0)
    with pytest.raises(ValueError):
        simulate_raw_streams("ankle", "subj01", "wk1", "ctrl_v4", 1, height_m=-1.7)


@pytest.mark.parametrize("modality", ["knee", "ankle", "hip", "arm"])
def test_run_telemetry_pipeline_returns_valid_summary(modality: str):
    res = run_telemetry_pipeline(
        modality=modality,
        subject_id="subj02",
        session_id="wk4_ctrl_v5",
        controller_version="ctrl_v5",
        week_of_rehab=4,
        n_cycles=20,
        seed=77,
    )
    assert len(res.segmented_cycles) == 20
    assert res.summary.device == modality
    assert res.summary.n_cycles == 20
    assert abs(res.summary.layer_cake_integral_check - res.summary.mean_p) < 1e-12


def test_full_benchmark_bundle_frozen_schema():
    bundle = run_full_benchmark_bundle(seed=2026)

    assert bundle["schema_version"] == "1.0.0"
    assert bundle["seed"] == 2026
    assert_constitutional_invariants(bundle["constitutional"])

    tau_grid = bundle["tau_grid"]
    assert len(tau_grid) == 51
    assert tau_grid[0] == pytest.approx(0.0)
    assert tau_grid[-1] == pytest.approx(1.0)

    assert bundle["devices"] == ["knee", "ankle", "hip", "arm"]
    for dev in ("knee", "ankle", "hip", "arm"):
        spec = bundle["device_specs"][dev]
        assert spec["modality"] == dev
        assert spec["sample_rate_hz"] == 100
        assert spec["can_ids"] == ["0x100", "0x101", "0x102", "0x103"]
        if dev == "arm":
            assert spec["mtc_safe_m"] is None
        else:
            assert spec["mtc_safe_m"] == pytest.approx(0.018)

    assert bundle["subjects"] == ["subj01", "subj02", "subj03", "subj04", "subj05", "subj06"]
    assert len(bundle["sessions_order"]) == 4

    for lens_name in ("uniform", "early", "late", "luxury"):
        pts = bundle["lenses"][lens_name]
        assert len(pts) == 51
        assert abs(pts[0]["phi"] - 0.0) < 1e-12
        assert abs(pts[-1]["phi"] - 1.0) < 1e-12

    summaries = bundle["session_summaries"]
    assert len(summaries) == 4 * 6 * 4  # 4 devices x 6 subjects x 4 sessions
    for row in summaries:
        assert abs(row["layer_cake_integral_check"] - row["mean_p"]) < 1e-12
        assert len(row["step_curve"]) == 51
        assert row["a_tilde_050"] >= row["a_tilde_070"] >= row["a_tilde_085"]

    comp = bundle["cohort_comparison"]
    for ctrl in ("ctrl_v4", "ctrl_v5"):
        assert set(comp[ctrl]["by_device"].keys()) == {"knee", "ankle", "hip", "arm"}
        for dev in ("knee", "ankle", "hip", "arm"):
            assert len(comp[ctrl]["by_device"][dev]["step_curve"]) == 51
        for lens_name in ("uniform", "early", "late", "luxury"):
            vec = comp[ctrl]["body_wide_vector"][lens_name]
            assert len(vec["R"]) == 4
            assert vec["bottleneck_device"] in ("knee", "ankle", "hip", "arm")

    deltas = comp["deltas_v5_minus_v4"]
    assert set(deltas["by_device"].keys()) == {"knee", "ankle", "hip", "arm"}
    for lens_name in ("uniform", "early", "late", "luxury"):
        assert len(deltas["body_wide_vector"][lens_name]["R_delta"]) == 4


def test_one_page_reports_markdown_and_strict_csp_html():
    bundle = run_full_benchmark_bundle(seed=2026)
    md = render_one_page_report_markdown(bundle)
    html = render_one_page_report_html(bundle)

    assert "not a cleared medical device" in md.lower()
    assert "ctrl_v4" in md and "ctrl_v5" in md
    assert "not a cleared medical device" in html.lower()
    assert "ctrl_v4" in html and "ctrl_v5" in html

    # Strict CSP and zero inline style/handler invariants in generated HTML report
    assert EXPECTED_CSP in html
    assert '<link rel="stylesheet" href="styles.css">' in html
    assert "<style" not in html.lower()
    assert not re.search(r"\sstyle\s*=", html, flags=re.IGNORECASE)
    assert not re.search(r"\son[a-z]+\s*=", html, flags=re.IGNORECASE)
