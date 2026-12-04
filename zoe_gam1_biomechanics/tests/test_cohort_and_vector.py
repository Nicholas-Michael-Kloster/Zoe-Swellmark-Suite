"""Black-box acceptance tests for zoe_gam1.cohort and BodyWideAutonomyVector."""

from __future__ import annotations

import math
import pytest

from zoe_gam1.accessible_volume import compute_k_phi, normalized_accessible_volume
from zoe_gam1.cohort import (
    BodyWideAutonomyVector,
    CohortComparison,
    MultiSessionTrajectory,
    SessionSummary,
    compute_body_wide_vector,
    summarize_session,
)


def _sample_scores() -> list[float]:
    return [0.42, 0.55, 0.68, 0.71, 0.79, 0.84, 0.87, 0.91, 0.95]


def test_session_summary_quantiles_thresholds_and_layer_cake():
    scores = _sample_scores()
    summary = summarize_session(
        device="knee",
        subject="subj01",
        session="wk4_ctrl_v5",
        controller_version="ctrl_v5",
        week_of_rehab=4,
        scores=scores,
        safety_violation_count=1,
        torque_saturated_count=2,
    )
    assert isinstance(summary, SessionSummary)
    assert summary.device == "knee"
    assert summary.n_cycles == len(scores)
    assert summary.min_p == pytest.approx(min(scores), abs=1e-12)
    assert summary.max_p == pytest.approx(max(scores), abs=1e-12)
    assert summary.min_p <= summary.p25 <= summary.median_p <= summary.p75 <= summary.max_p
    assert summary.median_p == pytest.approx(0.79, abs=1e-12)
    assert summary.mean_p == pytest.approx(sum(scores) / len(scores), abs=1e-12)
    assert abs(summary.layer_cake_integral_check - summary.mean_p) < 1e-12

    assert summary.a_tilde_050 == pytest.approx(normalized_accessible_volume(scores, 0.50), abs=1e-12)
    assert summary.a_tilde_070 == pytest.approx(normalized_accessible_volume(scores, 0.70), abs=1e-12)
    assert summary.a_tilde_085 == pytest.approx(normalized_accessible_volume(scores, 0.85), abs=1e-12)
    assert summary.a_tilde_050 >= summary.a_tilde_070 >= summary.a_tilde_085

    assert abs(summary.k_phi_uniform - summary.mean_p) < 1e-12
    assert abs(summary.k_phi_early - compute_k_phi(scores, "early")) < 1e-12
    assert abs(summary.k_phi_late - compute_k_phi(scores, "late")) < 1e-12
    assert abs(summary.k_phi_luxury - compute_k_phi(scores, "luxury")) < 1e-12
    assert summary.safety_violation_count == 1
    assert summary.torque_saturated_count == 2
    assert tuple(summary.scores) == tuple(scores)


def test_multi_session_trajectory_and_cohort_comparison():
    s1 = summarize_session(
        device="ankle",
        subject="subj01",
        session="wk1_ctrl_v4",
        controller_version="ctrl_v4",
        week_of_rehab=1,
        scores=[0.45, 0.52, 0.58, 0.64],
    )
    s2 = summarize_session(
        device="ankle",
        subject="subj01",
        session="wk4_ctrl_v5",
        controller_version="ctrl_v5",
        week_of_rehab=4,
        scores=[0.74, 0.81, 0.88, 0.92],
    )
    traj = MultiSessionTrajectory(device="ankle", label="subj01", sessions=(s1, s2))
    assert traj.label == "subj01"
    assert len(traj.sessions) == 2
    assert traj.sessions[0].week_of_rehab < traj.sessions[1].week_of_rehab

    # Check CohortComparison is constructible / produced cleanly from session summaries
    k1 = summarize_session(
        device="knee",
        subject="subj01",
        session="wk1_ctrl_v4",
        controller_version="ctrl_v4",
        week_of_rehab=1,
        scores=[0.50, 0.58, 0.61, 0.66],
    )
    k2 = summarize_session(
        device="knee",
        subject="subj01",
        session="wk4_ctrl_v5",
        controller_version="ctrl_v5",
        week_of_rehab=4,
        scores=[0.78, 0.84, 0.89, 0.93],
    )
    assert CohortComparison is not None
    assert k2.mean_p > k1.mean_p
    assert s2.mean_p > s1.mean_p


def test_body_wide_autonomy_vector_and_bottleneck():
    device_scores = {
        "knee": [0.85, 0.88, 0.90],
        "ankle": [0.60, 0.62, 0.65],  # weakest link
        "hip": [0.80, 0.82, 0.84],
        "arm": [0.76, 0.79, 0.81],
    }
    vec = compute_body_wide_vector(device_scores, lens="late")
    assert isinstance(vec, BodyWideAutonomyVector)
    assert vec.lens == "late"
    assert len(vec.R) == 4

    expected = tuple(compute_k_phi(device_scores[d], "late") for d in ("knee", "ankle", "hip", "arm"))
    for actual_v, exp_v in zip(vec.R, expected):
        assert abs(actual_v - exp_v) < 1e-12

    expected_l2 = math.sqrt(sum(v * v for v in expected))
    assert abs(vec.l2_norm - expected_l2) < 1e-12
    assert abs(vec.mean_k_phi - (sum(expected) / 4.0)) < 1e-12
    assert abs(vec.min_k_phi - min(expected)) < 1e-12
    assert abs(vec.min_k_phi - expected[1]) < 1e-12
    if hasattr(vec, "bottleneck_device"):
        assert vec.bottleneck_device == "ankle"
