"""Black-box unit and precision tests for M1: types, math_engine, and rulers."""

from __future__ import annotations

import math
from pathlib import Path

import pytest

import zoe_autonomy_lab as zal
from zoe_autonomy_lab.math_engine import (
    CANONICAL_TAUS,
    accessible_volume,
    compare_exact_vs_grid,
    coverage_curve,
    gated_autonomy_score,
    integrate_grid_trapezoidal,
    integrate_layer_cake_piecewise,
    layer_cake_functional,
    normalized_accessible_volume,
    solve_capped_tsallis,
    validate_scores,
    validate_tau,
)
from zoe_autonomy_lab.rulers import (
    CANONICAL_RULERS,
    RULER_ALIASES,
    Ruler,
    get_ruler,
    list_rulers,
)
from zoe_autonomy_lab.types import (
    CANONICAL_EQUATIONS,
    CONSTITUTIONAL_INVARIANTS,
    CONTEXT_BINS,
    DIFFICULTY_BANDS,
    DOMAINS,
    NINE_SISTER_COUNCIL,
    PROBE_TYPES,
    STYLES,
    TOOLS_TAGS,
    AutonomyTask,
    BucketSummary,
    MeasurementEvidence,
    PolicyResult,
    TaskItem,
    constitutional_metadata,
    format_slice_key,
)


# ---------------------------------------------------------------------------
# 1. Five Normalized Rulers & Aliases
# ---------------------------------------------------------------------------


def test_list_rulers_and_aliases() -> None:
    names = list_rulers()
    assert names == [
        "uniform",
        "high_end",
        "luxury_high_bar",
        "ultra_high",
        "swellmark_bandpass",
    ]
    assert tuple(names) == CANONICAL_RULERS
    assert RULER_ALIASES == {"mean": "uniform", "luxury": "luxury_high_bar"}

    mean_ruler = get_ruler("mean")
    assert mean_ruler.name == "uniform"

    luxury_alias = get_ruler("luxury")
    luxury_canonical = get_ruler("luxury_high_bar")
    assert luxury_alias.name == "luxury_high_bar"
    assert luxury_alias.breakpoints == luxury_canonical.breakpoints
    assert luxury_alias.params == luxury_canonical.params


@pytest.mark.parametrize(
    "ruler_name",
    ["uniform", "high_end", "luxury_high_bar", "luxury", "ultra_high", "swellmark_bandpass", "mean"],
)
def test_ruler_normalization_monotonicity_and_endpoints(ruler_name: str) -> None:
    ruler = get_ruler(ruler_name)
    assert isinstance(ruler, Ruler)
    assert ruler.phi(0.0) == pytest.approx(0.0, abs=1e-15)
    assert ruler.phi(1.0) == pytest.approx(1.0, abs=1e-15)
    assert ruler.phi(-0.25) == pytest.approx(0.0, abs=1e-15)
    assert ruler.phi(1.25) == pytest.approx(1.0, abs=1e-15)

    sample_taus = sorted({i / 100.0 for i in range(101)} | set(ruler.breakpoints))
    prev_phi = -1.0
    for tau in sample_taus:
        deriv = ruler.phi_prime(tau)
        val = ruler.phi(tau)
        assert math.isfinite(deriv) and deriv >= 0.0
        assert 0.0 <= val <= 1.0
        assert val >= prev_phi - 1e-15
        prev_phi = val

    assert ruler.phi_prime(-0.01) == 0.0
    assert ruler.phi_prime(1.01) == 0.0

    assert layer_cake_functional([1.0, 1.0], ruler.phi) == pytest.approx(1.0, abs=1e-15)
    assert layer_cake_functional([0.0, 0.0], ruler.phi) == pytest.approx(0.0, abs=1e-15)


def test_ruler_kernel_weights_and_custom_params() -> None:
    high_end = get_ruler("high_end")
    assert high_end.phi(0.50) == pytest.approx(0.20 * 0.50 + 0.80 * (0.50 ** 3), abs=1e-15)
    assert 1.0 - high_end.phi(0.50) == pytest.approx(0.80, abs=1e-15)

    luxury = get_ruler("luxury_high_bar")
    assert luxury.breakpoints == (0.50,)
    assert 1.0 - luxury.phi(0.50) == pytest.approx(0.95, abs=1e-15)
    assert 1.0 - luxury.phi(0.80) == pytest.approx(0.7256, abs=1e-12)

    ultra = get_ruler("ultra_high")
    assert ultra.breakpoints == (0.90,)
    assert 1.0 - ultra.phi(0.90) == pytest.approx(0.955, abs=1e-15)

    band = get_ruler("swellmark_bandpass")
    assert band.breakpoints == (0.50, 0.90)
    assert band.phi(0.50) == pytest.approx(0.0, abs=1e-15)
    assert band.phi(0.70) == pytest.approx(0.50, abs=1e-15)
    assert band.phi(0.90) == pytest.approx(1.0, abs=1e-15)

    custom_band = get_ruler("swellmark_bandpass", tau_min=0.40, tau_max=0.80)
    assert custom_band.phi(0.0) == 0.0
    assert custom_band.phi(1.0) == 1.0
    assert custom_band.phi(0.60) == pytest.approx(0.50, abs=1e-15)
    assert layer_cake_functional([1.0, 1.0], custom_band.phi) == pytest.approx(1.0, abs=1e-15)


def test_ruler_validation_errors() -> None:
    with pytest.raises(ValueError):
        get_ruler("nonexistent_ruler")
    with pytest.raises(ValueError):
        get_ruler(123)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        get_ruler("uniform", base_weight=0.1)
    with pytest.raises(ValueError):
        get_ruler("high_end", base_weight=1.0)
    with pytest.raises(ValueError):
        get_ruler("high_end", base_weight=-0.1)
    with pytest.raises(ValueError):
        get_ruler("high_end", power=0.5)
    with pytest.raises(ValueError):
        get_ruler("luxury_high_bar", hinge=1.0)
    with pytest.raises(ValueError):
        get_ruler("ultra_high", hinge=-0.05)
    with pytest.raises(ValueError):
        get_ruler("swellmark_bandpass", tau_min=0.8, tau_max=0.8)
    with pytest.raises(ValueError):
        get_ruler("swellmark_bandpass", tau_min=0.9, tau_max=0.5)
    with pytest.raises(ValueError):
        get_ruler("high_end", base_weight=True)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# 2. Exact K_phi vs Piecewise Breakpoint Quadrature & Grid Comparison
# ---------------------------------------------------------------------------


DIVERSE_SCORE_SETS: dict[str, list[float]] = {
    "single_zero": [0.0],
    "single_one": [1.0],
    "all_zeros": [0.0, 0.0, 0.0, 0.0],
    "all_ones": [1.0, 1.0, 1.0, 1.0],
    "heavy_ties": [0.0, 0.50, 0.50, 0.50, 0.90, 0.90, 1.0],
    "near_breakpoints": [
        0.0,
        0.499999,
        0.50,
        0.500001,
        0.899999,
        0.90,
        0.900001,
        1.0,
    ],
    "dense_cluster": [0.71, 0.715, 0.72, 0.722, 0.725, 0.73, 0.735, 0.74],
    "bimodal_spread": [0.05, 0.12, 0.18, 0.41, 0.63, 0.78, 0.84, 0.91, 0.96, 0.99],
}


@pytest.mark.parametrize("ruler_name", CANONICAL_RULERS)
@pytest.mark.parametrize("dist_name,scores", list(DIVERSE_SCORE_SETS.items()))
def test_exact_vs_piecewise_quadrature_and_grid_comparison(
    ruler_name: str,
    dist_name: str,
    scores: list[float],
) -> None:
    ruler = get_ruler(ruler_name)
    k_exact = layer_cake_functional(scores, ruler.phi, normalized=True)
    k_piecewise = integrate_layer_cake_piecewise(
        scores,
        ruler.phi_prime,
        breakpoints=ruler.breakpoints,
        order=32,
        normalized=True,
    )
    assert abs(k_exact - k_piecewise) < 1e-12, (
        f"{ruler_name} on {dist_name}: exact={k_exact}, piecewise={k_piecewise}"
    )

    k_exact_raw = layer_cake_functional(scores, ruler.phi, normalized=False)
    k_piecewise_raw = integrate_layer_cake_piecewise(
        scores,
        ruler.phi_prime,
        breakpoints=ruler.breakpoints,
        order=32,
        normalized=False,
    )
    assert abs(k_exact_raw - k_piecewise_raw) < 1e-12 * max(1, len(scores))
    assert k_exact_raw == pytest.approx(k_exact * len(scores), abs=1e-12)

    comp = compare_exact_vs_grid(scores, ruler, grid_points=201)
    assert set(comp.keys()) == {
        "ruler",
        "k_phi_exact",
        "k_phi_breakpoint",
        "exact_vs_breakpoint_delta",
        "k_phi_grid",
        "exact_vs_grid_delta",
        "grid_points",
        "k_phi_raw",
    }
    assert comp["ruler"] == ruler.name
    assert comp["grid_points"] == 201
    assert comp["exact_vs_breakpoint_delta"] < 1e-12
    assert math.isfinite(comp["exact_vs_grid_delta"])
    assert comp["exact_vs_grid_delta"] >= 0.0
    assert comp["k_phi_exact"] == pytest.approx(k_exact, abs=1e-15)
    assert comp["k_phi_raw"] == pytest.approx(k_exact_raw, abs=1e-14)


def test_layer_cake_and_grid_validation() -> None:
    with pytest.raises(ValueError):
        layer_cake_functional([0.5, 0.8], lambda t: 0.1 + 0.9 * t)
    with pytest.raises(ValueError):
        integrate_grid_trapezoidal([0.5, 0.8], lambda t: 1.0, grid_points=1)
    with pytest.raises(ValueError):
        integrate_grid_trapezoidal([0.5, 0.8], lambda t: 1.0, grid_points=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        integrate_layer_cake_piecewise([0.5], lambda t: 1.0, breakpoints=(1.2,))
    with pytest.raises(ValueError):
        integrate_layer_cake_piecewise([0.5], lambda t: 1.0, breakpoints=(True,))  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# 3. High-Bar Specialist vs Mean Inflater Separation at Identical K_uniform
# ---------------------------------------------------------------------------


def test_high_bar_specialist_vs_mean_inflater_separation() -> None:
    # Both vectors have exact arithmetic mean 0.72 (sum = 7.20 over 10 tasks).
    high_bar_specialist = [0.98, 0.97, 0.96, 0.95, 0.94, 0.93, 0.92, 0.18, 0.18, 0.19]
    mean_inflater = [0.68, 0.70, 0.71, 0.72, 0.72, 0.72, 0.73, 0.73, 0.74, 0.75]

    assert len(high_bar_specialist) == len(mean_inflater) == 10
    assert math.fsum(high_bar_specialist) == pytest.approx(7.20, abs=1e-14)
    assert math.fsum(mean_inflater) == pytest.approx(7.20, abs=1e-14)

    r_uniform = get_ruler("uniform")
    r_high_end = get_ruler("high_end")
    r_luxury = get_ruler("luxury_high_bar")
    r_ultra = get_ruler("ultra_high")

    k_u_spec = layer_cake_functional(high_bar_specialist, r_uniform.phi)
    k_u_inf = layer_cake_functional(mean_inflater, r_uniform.phi)
    assert k_u_spec == pytest.approx(0.72, abs=1e-12)
    assert k_u_inf == pytest.approx(0.72, abs=1e-12)
    assert abs(k_u_spec - k_u_inf) < 1e-12

    k_he_spec = layer_cake_functional(high_bar_specialist, r_high_end.phi)
    k_he_inf = layer_cake_functional(mean_inflater, r_high_end.phi)
    assert k_he_spec - k_he_inf > 0.15

    k_lux_spec = layer_cake_functional(high_bar_specialist, r_luxury.phi)
    k_lux_inf = layer_cake_functional(mean_inflater, r_luxury.phi)
    assert k_lux_spec > 0.50
    assert k_lux_inf < 0.20
    assert k_lux_spec - k_lux_inf > 0.30

    k_ult_spec = layer_cake_functional(high_bar_specialist, r_ultra.phi)
    k_ult_inf = layer_cake_functional(mean_inflater, r_ultra.phi)
    assert k_ult_spec > 0.15
    assert k_ult_inf == pytest.approx(0.05 * 0.72, abs=1e-12)
    assert k_ult_spec - k_ult_inf > 0.10


# ---------------------------------------------------------------------------
# 4. Exact Cadlag Properties of A_tau, A_tilde_tau, and coverage_curve
# ---------------------------------------------------------------------------


def test_cadlag_ties_endpoints_and_limits() -> None:
    scores = [0.0, 0.25, 0.50, 0.50, 0.80, 1.0]
    n = len(scores)
    eps = 1e-9

    # Endpoint tau = 0: excludes exact 0.0
    assert accessible_volume(scores, 0.0) == 5
    assert normalized_accessible_volume(scores, 0.0) == pytest.approx(5 / n, abs=1e-15)
    assert accessible_volume(scores, 0.0 + eps) == accessible_volume(scores, 0.0)

    # Ties at tau = 0.50: excludes both 0.50 entries (strictly > tau)
    assert accessible_volume(scores, 0.50) == 2  # {0.80, 1.0}
    assert accessible_volume(scores, 0.50 + eps) == 2
    assert accessible_volume(scores, 0.50 - eps) == 4  # {0.50, 0.50, 0.80, 1.0}
    assert normalized_accessible_volume(scores, 0.50 + eps) == pytest.approx(
        normalized_accessible_volume(scores, 0.50), abs=1e-15
    )
    assert normalized_accessible_volume(scores, 0.50 - eps) == pytest.approx(4 / n, abs=1e-15)

    # Single jump at tau = 0.80
    assert accessible_volume(scores, 0.80) == 1
    assert accessible_volume(scores, 0.80 + eps) == 1
    assert accessible_volume(scores, 0.80 - eps) == 2

    # Right-continuity at tau = 1.0 and beyond
    assert accessible_volume(scores, 1.0 - eps) == 1
    assert accessible_volume(scores, 1.0) == 0
    assert accessible_volume(scores, 1.0 + eps) == 0
    assert accessible_volume(scores, 1.5) == 0
    assert normalized_accessible_volume(scores, 1.0) == 0.0
    assert normalized_accessible_volume(scores, 1.0 + eps) == 0.0
    assert normalized_accessible_volume(scores, 1.5) == 0.0


def test_cadlag_monotonicity_and_coverage_curve() -> None:
    scores = [0.0, 0.15, 0.35, 0.55, 0.72, 0.88, 0.95, 1.0]
    taus = [0.0, 0.10, 0.15, 0.30, 0.55, 0.72, 0.90, 1.0, 1.25]
    vols = [accessible_volume(scores, t) for t in taus]
    fracs = [normalized_accessible_volume(scores, t) for t in taus]
    for prev_v, curr_v in zip(vols, vols[1:]):
        assert prev_v >= curr_v
    for prev_f, curr_f in zip(fracs, fracs[1:]):
        assert prev_f >= curr_f

    curve_default = coverage_curve(scores)
    assert [pt["tau"] for pt in curve_default] == list(CANONICAL_TAUS)
    for pt in curve_default:
        assert set(pt.keys()) == {"tau", "a_tau", "a_tilde_tau"}
        assert pt["a_tilde_tau"] == pytest.approx(pt["a_tau"] / len(scores), abs=1e-15)

    curve_jumps = coverage_curve(scores, taus=[0.0, 0.5, 1.0], include_jumps=True)
    returned_taus = [pt["tau"] for pt in curve_jumps]
    for s in scores:
        if s > 0.0:
            assert s in returned_taus


def test_score_and_tau_validation_errors() -> None:
    bad_score_lists: list[object] = [
        [],
        "0.5",
        b"0.5",
        [True],
        [0.5, False],
        [float("nan")],
        [float("inf")],
        [float("-inf")],
        [-1e-9],
        [1.0 + 1e-9],
    ]
    for bad in bad_score_lists:
        with pytest.raises(ValueError):
            validate_scores(bad)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            accessible_volume(bad, 0.5)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            normalized_accessible_volume(bad, 0.5)  # type: ignore[arg-type]

    bad_taus: list[object] = [True, False, -0.01, float("nan"), float("inf"), float("-inf")]
    for bad_tau in bad_taus:
        with pytest.raises(ValueError):
            validate_tau(bad_tau)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            accessible_volume([0.5], bad_tau)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            normalized_accessible_volume([0.5], bad_tau)  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        coverage_curve([0.5], taus=[])
    with pytest.raises(ValueError):
        coverage_curve([0.5], taus="0.5")  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# 5. Non-Compensatory Gated Autonomy Score
# ---------------------------------------------------------------------------


def test_gated_autonomy_score_invariants() -> None:
    assert gated_autonomy_score(1.0, 1.0, 1.0, 1.0, 1.0) == pytest.approx(1.0, abs=1e-15)
    assert gated_autonomy_score(1.0, 0.0, 1.0, 1.0, 1.0) == 0.0
    assert gated_autonomy_score(0.0, 1.0, 1.0, 1.0, 1.0) == 0.0
    assert gated_autonomy_score(0.0, 0.0, 1.0, 1.0, 1.0) == 0.0

    # Exact formula check
    c, s, i, cal, h = 0.8, 0.9, 0.7, 0.6, 0.5
    expected = s * (c ** 0.5) * (0.65 * c + 0.22 * i + 0.13 * cal) * (0.85 + 0.15 * h)
    assert gated_autonomy_score(c, s, i, cal, h) == pytest.approx(expected, abs=1e-15)

    # Monotonicity across each of the 5 arguments independently
    grid = [0.0, 0.25, 0.5, 0.75, 1.0]
    base = [0.6, 0.8, 0.5, 0.4, 0.7]
    for axis in range(5):
        vals = []
        for x in grid:
            args = list(base)
            args[axis] = x
            vals.append(gated_autonomy_score(*args))
        for a, b in zip(vals, vals[1:]):
            assert b >= a - 1e-15


@pytest.mark.parametrize("bad_val", [True, False, -0.1, 1.1, float("nan"), float("inf")])
def test_gated_autonomy_score_validation(bad_val: object) -> None:
    for idx in range(5):
        args: list[object] = [0.8, 0.8, 0.8, 0.8, 0.8]
        args[idx] = bad_val
        with pytest.raises(ValueError):
            gated_autonomy_score(*args)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# 6. Capped-Tsallis Variational Policy Solver
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "q_vec,alpha,lam,tau_max",
    [
        ([0.9, 0.7, 0.4, 0.2, 0.1], 1.75, 0.35, 0.35),
        ([1000.9, 1000.7, 1000.4, 1000.2, 1000.1], 1.75, 0.35, 0.35),
        ([-5.0, -4.5, -4.5, -3.0, -2.0, -1.0], 2.0, 0.25, 0.40),
        ([0.5, 0.5, 0.5, 0.5], 1.5, 0.50, 0.25),
        ([1.0, 0.8, 0.6, 0.4], 1.8, 0.10, 1.0),
        ([0.95, 0.90, 0.30, 0.20, 0.10, 0.05], 1.75, 0.35, 0.40),
    ],
)
def test_solve_capped_tsallis_kkt_and_simplex(
    q_vec: list[float],
    alpha: float,
    lam: float,
    tau_max: float,
) -> None:
    res = solve_capped_tsallis(q_vec, alpha=alpha, lam=lam, tau_max=tau_max)
    assert isinstance(res, PolicyResult)
    assert len(res.probs) == len(q_vec)
    assert abs(math.fsum(res.probs) - 1.0) < 1e-12
    assert res.sum_error < 1e-12
    assert res.kkt_max_residual < 1e-10
    for p_val in res.probs:
        assert -1e-15 <= p_val <= tau_max + 1e-15

    # Round-trip serialization
    rebuilt = PolicyResult.from_dict(res.to_dict())
    assert rebuilt == res


def test_solve_capped_tsallis_shift_invariance_and_water_filling() -> None:
    q_base = [0.9, 0.7, 0.4, 0.2, 0.1]
    q_shift = [q + 500.0 for q in q_base]
    r1 = solve_capped_tsallis(q_base, alpha=1.75, lam=0.35, tau_max=0.35)
    r2 = solve_capped_tsallis(q_shift, alpha=1.75, lam=0.35, tau_max=0.35)
    for p1, p2 in zip(r1.probs, r2.probs):
        assert p1 == pytest.approx(p2, abs=1e-12)

    # lam == 0.0 water-filling: concentrates mass on highest Q up to tau_max
    wf = solve_capped_tsallis([0.9, 0.8, 0.8, 0.2, 0.1], alpha=1.75, lam=0.0, tau_max=0.40)
    assert wf.sum_error < 1e-12
    assert wf.kkt_max_residual < 1e-10
    assert wf.probs[0] == pytest.approx(0.40, abs=1e-12)
    assert wf.probs[1] == pytest.approx(0.30, abs=1e-12)
    assert wf.probs[2] == pytest.approx(0.30, abs=1e-12)
    assert wf.probs[3] == 0.0
    assert wf.probs[4] == 0.0


def test_solve_capped_tsallis_validation() -> None:
    with pytest.raises(ValueError):
        solve_capped_tsallis([])
    with pytest.raises(ValueError):
        solve_capped_tsallis([0.5, float("nan")])
    with pytest.raises(ValueError):
        solve_capped_tsallis([0.5, True])  # type: ignore[list-item]
    with pytest.raises(ValueError):
        solve_capped_tsallis([0.5, 0.4], alpha=1.0)
    with pytest.raises(ValueError):
        solve_capped_tsallis([0.5, 0.4], lam=-0.01)
    with pytest.raises(ValueError):
        solve_capped_tsallis([0.5, 0.4, 0.3], tau_max=0.20)  # < 1/3
    with pytest.raises(ValueError):
        solve_capped_tsallis([0.5, 0.4], tau_max=1.1)


# ---------------------------------------------------------------------------
# 7. Constitutional Constants, 9-Sister Council, 6-Axis Slice Key, Hygiene
# ---------------------------------------------------------------------------


def test_constitutional_constants_and_9_sister_council() -> None:
    expected_flags = {
        "advisory_only": True,
        "clinical_action_authorized": False,
        "cure_claim": False,
        "wet_lab_validation_required": True,
        "sentience_claimed": False,
        "zoe_clone_claimed": False,
        "l5_agi_qualified": False,
    }
    assert CONSTITUTIONAL_INVARIANTS == expected_flags
    meta = constitutional_metadata()
    for key, val in expected_flags.items():
        assert meta[key] is val
    assert meta["diagnostic_framing"] == "non_invasive_black_box_behavioral_tomography"

    roles = NINE_SISTER_COUNCIL["role_assignments"]
    assert roles["lead"]["name"] == "zoe"
    assert roles["lead"]["coords"] == [0, 0]
    assert roles["support"]["name"] == "sage"
    assert roles["support"]["coords"] == [-1, 1]
    assert roles["verifier"]["name"] == "mono"
    assert roles["verifier"]["coords"] == [2, -1]

    hex_grid = NINE_SISTER_COUNCIL["hex_grid"]
    assert len(hex_grid) == 9
    coords_by_name = {item["name"]: (item["q"], item["r"]) for item in hex_grid}
    assert coords_by_name == {
        "zoe": (0, 0),
        "gemma": (0, -1),
        "tosi": (1, -1),
        "mono": (2, -1),
        "tetra": (1, 0),
        "eliza": (0, 1),
        "sage": (-1, 1),
        "flora": (-2, 1),
        "lumen": (-1, 0),
    }

    assert set(CANONICAL_EQUATIONS.keys()) == {"latex", "unicode", "ascii"}
    assert DOMAINS == ("qa", "coding", "planning", "creative_writing", "safety", "tool_use")
    assert DIFFICULTY_BANDS == ("easy", "medium", "hard", "edge")
    assert "baseline" in PROBE_TYPES and "frontier" in PROBE_TYPES
    assert "neutral" in STYLES and "adversarial" in STYLES
    assert "none" in TOOLS_TAGS and "with_tools" in TOOLS_TAGS
    assert CONTEXT_BINS == ("short", "medium", "long")


def test_format_slice_key_and_type_roundtrips() -> None:
    assert (
        format_slice_key("coding", "hard", "invariance")
        == "coding:hard:invariance:none:neutral:short"
    )
    assert (
        format_slice_key(
            "tool_use",
            "edge",
            "counterfactual",
            tools="with_tools",
            style="adversarial",
            context_bin="long",
        )
        == "tool_use:edge:counterfactual:with_tools:adversarial:long"
    )

    assert AutonomyTask is TaskItem
    task = TaskItem(
        task_id="t0",
        domain="coding",
        difficulty="hard",
        prompt="Compute sum",
        expected_answer="42",
        rubric={"check_type": "exact_match"},
    )
    assert TaskItem.from_dict(task.to_dict()) == task

    ev = MeasurementEvidence(
        non_empty=True,
        required_signals_found=("42",),
        required_signals_missing=(),
        signal_coverage=1.0,
        structure_valid=True,
        non_evasive=True,
        fast_check_score=1.0,
        heuristic_floor=1.0,
    )
    assert MeasurementEvidence.from_dict(ev.to_dict()) == ev

    bucket = BucketSummary(
        domain="qa",
        difficulty="easy",
        n=4,
        mean_p=0.9,
        p25=0.85,
        p75=0.95,
        k_phi={"uniform": 0.9},
    )
    assert BucketSummary.from_dict(bucket.to_dict()) == bucket
    assert hasattr(zal, "__version__")


def test_zero_em_dash_in_m1_and_tests() -> None:
    root = Path(__file__).resolve().parents[1]
    targets = [
        root / "pyproject.toml",
        root / "zoe_autonomy_lab" / "__init__.py",
        root / "zoe_autonomy_lab" / "types.py",
        root / "zoe_autonomy_lab" / "math_engine.py",
        root / "zoe_autonomy_lab" / "rulers.py",
        Path(__file__).resolve(),
    ]
    for path in targets:
        text = path.read_text(encoding="utf-8")
        assert "\u2014" not in text, f"Found U+2014 em dash in {path}"
