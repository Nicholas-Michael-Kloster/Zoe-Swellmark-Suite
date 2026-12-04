"""Black-box acceptance tests for zoe_gam1.accessible_volume (Mono + Sage suite)."""

from __future__ import annotations

import math
import random
import pytest

from zoe_gam1.accessible_volume import (
    PhiLens,
    accessible_volume,
    compute_k_phi,
    clamp01,
    exact_staircase_integral,
    exact_stieltjes_k_phi,
    get_phi_lens,
    normalized_accessible_volume,
    survival_curve_points,
    verify_lens_normalization,
)

ALL_LENS_NAMES = ("uniform", "early", "late", "luxury", "bandpass")


def _simpson(fn, a: float, b: float, n: int = 400) -> float:
    if n % 2 != 0:
        n += 1
    h = (b - a) / n
    total = fn(a) + fn(b)
    for idx in range(1, n):
        coeff = 4.0 if idx % 2 == 1 else 2.0
        total += coeff * fn(a + idx * h)
    return total * h / 3.0


def _piecewise_integral_phi_prime(lens: PhiLens) -> float:
    breakpoints = [0.0, 0.50, 0.55, 0.85, 1.0]
    total = 0.0
    for a, b in zip(breakpoints[:-1], breakpoints[1:]):
        total += _simpson(lens.phi_prime, a, b, n=400)
    return total


def test_clamp01_valid_and_invalid():
    assert clamp01(-0.25) == 0.0
    assert clamp01(0.0) == 0.0
    assert clamp01(0.42) == pytest.approx(0.42)
    assert clamp01(1.0) == 1.0
    assert clamp01(1.75) == 1.0

    for bad in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError):
            clamp01(bad)


@pytest.mark.parametrize("lens_name", ALL_LENS_NAMES)
def test_lens_boundary_normalization_monotonicity_and_quadrature(lens_name: str):
    lens = get_phi_lens(lens_name)
    assert isinstance(lens, PhiLens)

    # Boundary normalization < 1e-12
    assert abs(lens.phi(0.0) - 0.0) < 1e-12
    assert abs(lens.phi(1.0) - 1.0) < 1e-12

    # phi_prime strictly zero outside [0, 1]
    for outside in (-2.0, -0.5, -1e-6, 1.0 + 1e-6, 1.25, 3.0):
        assert lens.phi_prime(outside) == 0.0

    # Monotonicity and non-negativity across fine grid
    grid = [i / 200.0 for i in range(201)]
    vals = [lens.phi(t) for t in grid]
    for a, b in zip(vals[:-1], vals[1:]):
        assert b >= a - 1e-15
    for t in grid:
        assert lens.phi_prime(t) >= 0.0

    # Piecewise quadrature of phi_prime on [0, 1] matches 1.0 within < 1e-8
    quad = _piecewise_integral_phi_prime(lens)
    assert abs(quad - 1.0) < 1e-8

    # Built-in verifier passes
    diag = verify_lens_normalization(lens, tol=1e-12)
    assert isinstance(diag, dict)


def test_unknown_lens_rejected():
    with pytest.raises((ValueError, KeyError)):
        get_phi_lens("nonexistent_lens_xyz")


def test_accessible_volume_strict_superlevel_and_empty():
    assert accessible_volume([], 0.50) == 0
    assert normalized_accessible_volume([], 0.50) == 0.0

    scores = [0.0, 0.50, 0.500001, 0.70, 0.85, 1.0]
    # Strict superlevel set p(x) > tau
    assert accessible_volume(scores, 0.50) == 4
    assert accessible_volume(scores, 0.70) == 2
    assert accessible_volume(scores, 0.85) == 1
    assert accessible_volume(scores, 1.00) == 0
    assert normalized_accessible_volume(scores, 0.50) == pytest.approx(4.0 / 6.0)


def test_empty_score_edge_cases():
    assert exact_staircase_integral([]) == 0.0
    for lens_name in ALL_LENS_NAMES:
        assert compute_k_phi([], lens_name) == 0.0
        assert exact_stieltjes_k_phi([], lens_name) == 0.0


def test_layer_cake_and_stieltjes_identities_across_distributions():
    rng = random.Random(202604)
    distributions = [
        [0.0],
        [1.0],
        [0.0, 0.0, 1.0, 1.0],
        [0.50, 0.50, 0.50, 0.85, 0.85],
        [0.0, 0.25, 0.50, 0.55, 0.70, 0.85, 0.99, 1.0],
        [rng.random() for _ in range(50)],
        [rng.betavariate(0.4, 0.4) for _ in range(80)],
        [min(1.0, max(0.0, 0.82 + 0.12 * math.sin(i * 0.7))) for i in range(60)],
    ]

    for scores in distributions:
        mean_val = sum(scores) / len(scores)
        staircase = exact_staircase_integral(scores)
        assert abs(staircase - mean_val) < 1e-12

        for lens_name in ALL_LENS_NAMES:
            k_direct = compute_k_phi(scores, lens_name)
            k_stieltjes = exact_stieltjes_k_phi(scores, lens_name)
            assert 0.0 <= k_direct <= 1.0
            assert abs(k_direct - k_stieltjes) < 1e-12

        # Uniform lens equals mean(p)
        assert abs(compute_k_phi(scores, "uniform") - mean_val) < 1e-12


def test_survival_curve_points_monotone_and_bounded():
    scores = [0.20, 0.55, 0.72, 0.88, 0.94]
    pts = survival_curve_points(scores)
    assert len(pts) >= 2
    taus = [p[0] for p in pts]
    vals = [p[1] for p in pts]
    assert taus == sorted(taus)
    for v1, v2 in zip(vals[:-1], vals[1:]):
        assert v2 <= v1 + 1e-12
    for v in vals:
        assert 0.0 <= v <= 1.0


@pytest.mark.parametrize("bad_val", [float("nan"), float("inf"), float("-inf")])
def test_nan_inf_rejected_everywhere(bad_val: float):
    bad_scores = [0.6, bad_val, 0.8]
    with pytest.raises(ValueError):
        exact_staircase_integral(bad_scores)
    with pytest.raises(ValueError):
        compute_k_phi(bad_scores, "late")
    with pytest.raises(ValueError):
        exact_stieltjes_k_phi(bad_scores, "early")
    with pytest.raises(ValueError):
        accessible_volume(bad_scores, 0.5)
    with pytest.raises(ValueError):
        normalized_accessible_volume(bad_scores, 0.5)
