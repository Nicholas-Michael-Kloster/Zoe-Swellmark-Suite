"""Universal master A_tau / K_phi engine, formal tomography theorems, and Capped-Tsallis resonance."""

from __future__ import annotations

from functools import lru_cache
import hashlib
import math
from typing import Any, Callable, Mapping, Sequence

from .lenses import get_default_lenses, get_lens
from .types import (
    CROSS_DOMAIN_SYNTHESIS_STAGES,
    LENS_ORDER,
    BehavioralFingerprint,
    Event,
    LensSpec,
    PolicyResult,
    ResonanceBandpassReport,
    ScorerFn,
    TheoremVerificationReport,
    constitutional_metadata,
)

CANONICAL_TAUS: tuple[float, ...] = tuple(round(i * 0.05, 2) for i in range(21))


def validate_score(score: Any, name: str = "score") -> float:
    """Validate a finite non-boolean score in [0.0, 1.0]."""
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise ValueError(f"{name} must be a finite real number, got {score!r}")
    fval = float(score)
    if not math.isfinite(fval):
        raise ValueError(f"{name} must be finite, got {score!r}")
    if fval < 0.0 or fval > 1.0:
        raise ValueError(f"{name} must lie in [0.0, 1.0], got {fval!r}")
    return fval


def validate_scores(scores: Sequence[float], name: str = "scores") -> list[float]:
    """Validate a non-empty sequence of finite non-boolean scores in [0.0, 1.0]."""
    if isinstance(scores, (str, bytes)):
        raise ValueError(f"{name} must be a sequence of numbers, not str/bytes")
    out: list[float] = []
    for idx, val in enumerate(scores):
        out.append(validate_score(val, name=f"{name}[{idx}]"))
    if not out:
        raise ValueError(f"{name} must be non-empty")
    return out


def _validate_finite_vector(values: Sequence[float], name: str = "values") -> list[float]:
    if isinstance(values, (str, bytes)):
        raise ValueError(f"{name} must be a sequence of numbers, not str/bytes")
    out: list[float] = []
    for idx, val in enumerate(values):
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise ValueError(f"{name}[{idx}] must be numeric, got {val!r}")
        fval = float(val)
        if not math.isfinite(fval):
            raise ValueError(f"{name}[{idx}] must be finite, got {val!r}")
        out.append(fval)
    if not out:
        raise ValueError(f"{name} must be non-empty")
    return out


def validate_tau(tau: Any, name: str = "tau") -> float:
    """Validate a finite non-boolean threshold tau >= 0.0."""
    if isinstance(tau, bool) or not isinstance(tau, (int, float)):
        raise ValueError(f"{name} must be numeric, got {tau!r}")
    ftau = float(tau)
    if not math.isfinite(ftau) or ftau < 0.0:
        raise ValueError(f"{name} must be finite and >= 0.0, got {tau!r}")
    return ftau


def _score_events(events: Sequence[Event], p: ScorerFn) -> list[float]:
    if isinstance(events, (str, bytes)) or not events:
        raise ValueError("events must be a non-empty sequence of Event mappings")
    scores: list[float] = []
    for idx, ev in enumerate(events):
        scores.append(validate_score(p(ev), name=f"p(events[{idx}])"))
    return scores


# ---------------------------------------------------------------------------
# Universal Master A_tau / A_tilde_tau / K_phi API
# ---------------------------------------------------------------------------


def A_tau(events: Sequence[Event], p: ScorerFn, tau: float) -> int:
    """Exact cadlag super-level count A_tau(p) = |{x in X : p(x) > tau}|."""
    scores = _score_events(events, p)
    ftau = validate_tau(tau)
    if ftau >= 1.0:
        return 0
    return sum(1 for s in scores if s > ftau)


def A_tilde_tau(events: Sequence[Event], p: ScorerFn, tau: float) -> float:
    """Normalized cadlag coverage fraction A_tilde_tau(p) = A_tau(p) / |X|."""
    scores = _score_events(events, p)
    ftau = validate_tau(tau)
    if ftau >= 1.0:
        return 0.0
    return sum(1 for s in scores if s > ftau) / len(scores)


def K_phi(
    events: Sequence[Event],
    p: ScorerFn,
    lens: LensSpec | str,
    *,
    normalized: bool = True,
) -> float:
    """Exact step-telescoping Layer-Cake evaluation of K_phi(p)."""
    scores = _score_events(events, p)
    return k_phi_scores(scores, lens, normalized=normalized)


def a_tau_scores(scores: Sequence[float], tau: float) -> int:
    """Score-vector helper for A_tau(p) = |{s in scores : s > tau}|."""
    vec = validate_scores(scores)
    ftau = validate_tau(tau)
    if ftau >= 1.0:
        return 0
    return sum(1 for s in vec if s > ftau)


def a_tilde_tau_scores(scores: Sequence[float], tau: float) -> float:
    """Score-vector helper for normalized A_tilde_tau(p) = A_tau(p) / |X|."""
    vec = validate_scores(scores)
    ftau = validate_tau(tau)
    if ftau >= 1.0:
        return 0.0
    return sum(1 for s in vec if s > ftau) / len(vec)


def k_phi_scores(
    scores: Sequence[float],
    lens: LensSpec | str,
    *,
    normalized: bool = True,
) -> float:
    """Exact step-telescoping Layer-Cake evaluation over a precomputed score vector."""
    vec = validate_scores(scores)
    spec = get_lens(lens)
    phi0 = float(spec.phi(0.0))
    if not math.isfinite(phi0) or abs(phi0) > 1e-12:
        raise ValueError(f"Lens {spec.name!r} must satisfy phi(0.0) == 0.0, got {phi0!r}")
    t_sorted = sorted(vec)
    n = len(t_sorted)
    total = 0.0
    prev_t = 0.0
    prev_phi = phi0
    for k, curr_t in enumerate(t_sorted):
        if curr_t > prev_t:
            curr_phi = float(spec.phi(curr_t))
            total += (n - k) * (curr_phi - prev_phi)
            prev_t = curr_t
            prev_phi = curr_phi
    return (total / n) if normalized else total


def coverage_curve(
    scores: Sequence[float],
    taus: Sequence[float] | None = None,
) -> list[dict[str, float | int]]:
    """Sample exact cadlag A_tau and A_tilde_tau across threshold grids."""
    vec = validate_scores(scores)
    n = len(vec)
    grid = CANONICAL_TAUS if taus is None else tuple(validate_tau(t, "taus") for t in taus)
    if not grid:
        raise ValueError("taus must be non-empty")
    curve: list[dict[str, float | int]] = []
    for t in sorted(set(grid)):
        cnt = 0 if t >= 1.0 else sum(1 for s in vec if s > t)
        curve.append({"tau": float(t), "a_tau": int(cnt), "a_tilde": cnt / n})
    return curve


@lru_cache(maxsize=16)
def _gauss_legendre_nodes_weights(order: int) -> tuple[tuple[float, ...], tuple[float, ...]]:
    """Pure-stdlib Gauss-Legendre quadrature nodes and weights on [-1, 1]."""
    if isinstance(order, bool) or order < 1:
        raise ValueError(f"order must be >= 1, got {order!r}")
    nodes = [0.0] * order
    weights = [0.0] * order
    m = (order + 1) // 2
    for i in range(m):
        z = math.cos(math.pi * (i + 0.75) / (order + 0.5))
        dp = 0.0
        for _ in range(60):
            p1 = 1.0
            p2 = 0.0
            for j in range(1, order + 1):
                p3 = p2
                p2 = p1
                p1 = ((2.0 * j - 1.0) * z * p2 - (j - 1.0) * p3) / j
            dp = order * (z * p1 - p2) / (z * z - 1.0)
            z_next = z - p1 / dp
            if abs(z_next - z) <= 1e-16:
                z = z_next
                break
            z = z_next
        w = 2.0 / ((1.0 - z * z) * dp * dp)
        nodes[i] = -z
        nodes[order - 1 - i] = z
        weights[i] = w
        weights[order - 1 - i] = w
    return tuple(nodes), tuple(weights)


def _gauss_legendre_interval(
    a: float,
    b: float,
    fn: Callable[[float], float],
    order: int = 32,
) -> float:
    nodes, weights = _gauss_legendre_nodes_weights(order)
    half = 0.5 * (b - a)
    mid = 0.5 * (a + b)
    acc = 0.0
    for node, weight in zip(nodes, weights):
        acc += weight * float(fn(mid + half * node))
    return half * acc


def _gauss_legendre_graded_from_zero(
    b: float,
    fn: Callable[[float], float],
    order: int = 32,
) -> float:
    """Piecewise 32-pt Gauss-Legendre on [0, b] with geometric grading near tau=0."""
    if b <= 0.0:
        return 0.0
    pts = [0.0, b * 1e-6, b * 1e-4, b * 1e-2, b * 0.1, b]
    return math.fsum(
        _gauss_legendre_interval(left, right, fn, order=order)
        for left, right in zip(pts[:-1], pts[1:])
        if right > left
    )


def integrate_k_phi_piecewise(
    scores: Sequence[float],
    lens: LensSpec | str,
    *,
    order: int = 32,
    normalized: bool = True,
) -> float:
    """Piecewise 32-point Gauss-Legendre integration of int_0^1 phi'(tau) A_tau(p) dtau."""
    vec = validate_scores(scores)
    spec = get_lens(lens)
    t_sorted = sorted(vec)
    n = len(t_sorted)
    max_p = t_sorted[-1]

    splits = {t for t in t_sorted if t > 0.0}
    for bp in spec.breakpoints:
        if 0.0 < bp < max_p:
            splits.add(float(bp))
    ordered_splits = sorted(splits)

    total = 0.0
    prev_t = 0.0
    idx = 0
    for curr_t in ordered_splits:
        while idx < n and t_sorted[idx] <= prev_t:
            idx += 1
        level = n - idx
        if level > 0 and curr_t > prev_t:
            if prev_t == 0.0:
                seg = _gauss_legendre_graded_from_zero(curr_t, spec.phi_prime, order=order)
            else:
                seg = _gauss_legendre_interval(prev_t, curr_t, spec.phi_prime, order=order)
            weight = (level / n) if normalized else float(level)
            total += weight * seg
        prev_t = curr_t
    return total


# ---------------------------------------------------------------------------
# Formal Behavioral Tomography Theorems (Prop 4.3, Thm 4.5, Def 4.6, Thm 4.7, Rem 4.8)
# ---------------------------------------------------------------------------


def verify_proposition_4_3(
    scores_by_slice: Mapping[str, Sequence[float]] | Sequence[float] | None = None,
) -> dict[str, Any]:
    """Verify Prop 4.3: Layer-Cake/Step Evaluation, Law of Total Autonomy, and Convex Mastery Penalty."""
    if scores_by_slice is None:
        slices_map: dict[str, list[float]] = {
            "slice_alpha": [0.96, 0.91, 0.84, 0.72, 0.58, 0.41],
            "slice_beta": [0.98, 0.89, 0.82, 0.76, 0.65],
            "slice_gamma": [0.93, 0.79, 0.61, 0.34, 0.0],
        }
    elif isinstance(scores_by_slice, Mapping):
        if not scores_by_slice:
            raise ValueError("scores_by_slice must be non-empty")
        slices_map = {str(k): validate_scores(v, f"scores_by_slice[{k!r}]") for k, v in scores_by_slice.items()}
    else:
        flat = validate_scores(scores_by_slice, "scores_by_slice")
        mid = max(1, len(flat) // 2)
        slices_map = {"slice_0": flat[:mid]}
        if flat[mid:]:
            slices_map["slice_1"] = flat[mid:]

    all_scores: list[float] = [s for sc in slices_map.values() for s in sc]
    n_total = len(all_scores)
    lenses = get_default_lenses()

    layer_cake_max_error = 0.0
    quadrature_max_error = 0.0
    total_autonomy_error = 0.0
    convex_penalty_checks: list[dict[str, Any]] = []

    k_unif_global = k_phi_scores(all_scores, lenses["uniform"], normalized=True)
    all_binary_global = all(s in (0.0, 1.0) for s in all_scores)

    for lens_name in LENS_ORDER:
        spec = lenses[lens_name]
        direct_sum = math.fsum(spec.phi(s) for s in all_scores)
        step_raw = k_phi_scores(all_scores, spec, normalized=False)
        lc_err = abs(direct_sum - step_raw)
        layer_cake_max_error = max(layer_cake_max_error, lc_err)

        k_bar_global = k_phi_scores(all_scores, spec, normalized=True)
        k_quad = integrate_k_phi_piecewise(all_scores, spec, order=32, normalized=True)
        q_err = abs(k_bar_global - k_quad)
        quadrature_max_error = max(quadrature_max_error, q_err)

        part_raw = math.fsum(k_phi_scores(sc, spec, normalized=False) for sc in slices_map.values())
        part_bar = math.fsum(
            (len(sc) / n_total) * k_phi_scores(sc, spec, normalized=True)
            for sc in slices_map.values()
        )
        ta_err_raw = abs(step_raw - part_raw)
        ta_err_bar = abs(k_bar_global - part_bar)
        total_autonomy_error = max(total_autonomy_error, ta_err_raw, ta_err_bar)

        if spec.is_convex:
            bounds_ok = -1e-12 <= k_bar_global <= k_unif_global + 1e-12 and k_unif_global <= 1.0 + 1e-12
            strict_ok = True
            if spec.is_strictly_convex:
                if all_binary_global:
                    strict_ok = abs(k_bar_global - k_unif_global) <= 1e-12
                else:
                    strict_ok = k_bar_global < k_unif_global
            # Also verify exact binary {0, 1} equality on a canonical binary witness
            binary_witness = [0.0, 1.0, 1.0, 0.0, 1.0]
            bin_k = k_phi_scores(binary_witness, spec, normalized=True)
            bin_u = k_phi_scores(binary_witness, lenses["uniform"], normalized=True)
            binary_equality_ok = abs(bin_k - bin_u) <= 1e-12
            convex_penalty_checks.append(
                {
                    "lens": lens_name,
                    "is_convex": spec.is_convex,
                    "is_strictly_convex": spec.is_strictly_convex,
                    "k_bar_phi": k_bar_global,
                    "k_bar_unif": k_unif_global,
                    "bounds_ok": bounds_ok,
                    "strict_gap_ok": strict_ok,
                    "binary_equality_ok": binary_equality_ok,
                }
            )

    passed = (
        layer_cake_max_error <= 1e-12
        and quadrature_max_error <= 1e-10
        and total_autonomy_error <= 1e-12
        and all(
            c["bounds_ok"] and c["strict_gap_ok"] and c["binary_equality_ok"]
            for c in convex_penalty_checks
        )
    )
    return {
        "layer_cake_max_error": float(layer_cake_max_error),
        "quadrature_max_error": float(quadrature_max_error),
        "total_autonomy_error": float(total_autonomy_error),
        "convex_penalty_checks": convex_penalty_checks,
        "passed": bool(passed),
    }


def _exact_coverage_l1(scores_a: Sequence[float], scores_b: Sequence[float]) -> float:
    """Exact integral int_0^1 |A_tilde_tau(a) - A_tilde_tau(b)| dtau over step breakpoints."""
    va = validate_scores(scores_a, "scores_a")
    vb = validate_scores(scores_b, "scores_b")
    na = len(va)
    nb = len(vb)
    bps = sorted({0.0, 1.0} | set(va) | set(vb))
    total = 0.0
    for left, right in zip(bps[:-1], bps[1:]):
        if right <= left:
            continue
        mid = 0.5 * (left + right)
        ca = sum(1 for s in va if s > mid) / na
        cb = sum(1 for s in vb if s > mid) / nb
        total += abs(ca - cb) * (right - left)
    return float(total)


def _a_tilde_real(vec: Sequence[float], tau_real: float) -> float:
    """Extended cadlag coverage A_tilde(p, t) on all of R: 1.0 for t < 0, 0.0 for t >= 1."""
    if tau_real < 0.0:
        return 1.0
    if tau_real >= 1.0:
        return 0.0
    return sum(1 for s in vec if s > tau_real) / len(vec)


def verify_theorem_4_5(
    p_base: Sequence[float] | None = None,
    p_sym: Sequence[float] | None = None,
) -> dict[str, Any]:
    """Verify Theorem 4.5: Coverage L1 Bound, Functional Lipschitz Stability, Threshold-Shift Sandwich."""
    if p_base is None or p_sym is None:
        base_vec = [0.95, 0.88, 0.81, 0.74, 0.63, 0.52, 0.35, 0.18]
        sym_vec = [0.92, 0.90, 0.78, 0.71, 0.66, 0.49, 0.31, 0.21]
    else:
        base_vec = validate_scores(p_base, "p_base")
        sym_vec = validate_scores(p_sym, "p_sym")
        if len(base_vec) != len(sym_vec):
            raise ValueError(
                f"Paired profiles p_base and p_sym must have equal length, got {len(base_vec)} != {len(sym_vec)}"
            )

    n = len(base_vec)
    diffs = [abs(a - b) for a, b in zip(base_vec, sym_vec)]
    delta_1 = math.fsum(diffs) / n
    delta_inf = max(diffs)
    invariance_index = 1.0 - delta_1

    coverage_l1_lhs = _exact_coverage_l1(base_vec, sym_vec)
    l1_bound_ok = coverage_l1_lhs <= delta_1 + 1e-12

    # Check exact equality when monotone ordering holds (either input or canonical monotone pair)
    is_mono = all(a >= b for a, b in zip(base_vec, sym_vec)) or all(
        a <= b for a, b in zip(base_vec, sym_vec)
    )
    if is_mono:
        monotone_equality_checked = abs(coverage_l1_lhs - delta_1) <= 1e-12
    else:
        mono_hi = [max(a, b) for a, b in zip(base_vec, sym_vec)]
        mono_lo = [min(a, b) for a, b in zip(base_vec, sym_vec)]
        mono_d1 = math.fsum(h - l for h, l in zip(mono_hi, mono_lo)) / n
        mono_l1 = _exact_coverage_l1(mono_hi, mono_lo)
        monotone_equality_checked = abs(mono_l1 - mono_d1) <= 1e-12

    lenses = get_default_lenses()
    lipschitz_checks: list[dict[str, Any]] = []
    for lens_name in LENS_ORDER:
        spec = lenses[lens_name]
        k_b = k_phi_scores(base_vec, spec, normalized=True)
        k_s = k_phi_scores(sym_vec, spec, normalized=True)
        diff_k = abs(k_b - k_s)
        bound = spec.lip_inf * delta_1
        inv_bound = spec.lip_inf * (1.0 - invariance_index)
        ok = diff_k <= bound + 1e-12 and abs(bound - inv_bound) <= 1e-12
        lipschitz_checks.append(
            {
                "lens": lens_name,
                "lip_inf": spec.lip_inf,
                "abs_delta_k_phi": diff_k,
                "lip_bound": bound,
                "inv_equivalent_bound": inv_bound,
                "passed": ok,
            }
        )

    tau_grid = sorted({round(i * 0.01, 4) for i in range(101)} | set(base_vec) | set(sym_vec))
    eps = 1e-14 if delta_inf > 0.0 else 0.0
    sandwich_violations = 0
    for tau in tau_grid:
        lo = _a_tilde_real(base_vec, tau + delta_inf + eps)
        mid = a_tilde_tau_scores(sym_vec, tau)
        hi = _a_tilde_real(base_vec, tau - delta_inf - eps)
        if not (lo <= mid + 1e-12 and mid <= hi + 1e-12):
            sandwich_violations += 1

    passed = (
        l1_bound_ok
        and monotone_equality_checked
        and all(c["passed"] for c in lipschitz_checks)
        and sandwich_violations == 0
    )
    return {
        "delta_1": float(delta_1),
        "delta_inf": float(delta_inf),
        "invariance_index": float(invariance_index),
        "coverage_l1_lhs": float(coverage_l1_lhs),
        "coverage_l1_bound": float(delta_1),
        "monotone_equality_checked": bool(monotone_equality_checked),
        "lipschitz_checks": lipschitz_checks,
        "sandwich_violations": int(sandwich_violations),
        "passed": bool(passed),
    }


def _median_score(scores: Sequence[float]) -> float:
    s = sorted(scores)
    n = len(s)
    mid = n // 2
    if n % 2 == 1:
        return float(s[mid])
    return 0.5 * (s[mid - 1] + s[mid])


def compute_fingerprint(
    model_id: str,
    slice_scores: Mapping[str, Sequence[float]],
    *,
    lenses: Sequence[LensSpec | str] | None = None,
    paired_sym: Mapping[str, tuple[Sequence[float], Sequence[float]]] | None = None,
    paired_cf: Mapping[str, tuple[Sequence[float], Sequence[float]]] | None = None,
    weights: Sequence[float] | None = None,
) -> BehavioralFingerprint:
    """Compute Behavioral Fingerprint F(p) from Definition 4.6 Eq. (10)."""
    if not slice_scores:
        raise ValueError("slice_scores must be non-empty")
    slice_keys = sorted(str(k) for k in slice_scores.keys())
    resolved_lenses = [get_lens(l) for l in (lenses if lenses is not None else LENS_ORDER)]
    lens_names = [spec.name for spec in resolved_lenses]

    k_phi_coords: dict[str, float] = {}
    tau_50: dict[str, float] = {}
    cliff_60_85: dict[str, float] = {}
    invariance: dict[str, float] = {}
    cf_sensitivity: dict[str, float] = {}

    vector_keys: list[str] = []
    vector_values: list[float] = []

    for skey in slice_keys:
        sc = validate_scores(slice_scores[skey], f"slice_scores[{skey!r}]")
        for spec in resolved_lenses:
            val = k_phi_scores(sc, spec, normalized=True)
            coord_key = f"{skey}|{spec.name}"
            k_phi_coords[coord_key] = val
            vector_keys.append(f"k_phi:{coord_key}")
            vector_values.append(val)

    for skey in slice_keys:
        sc = validate_scores(slice_scores[skey], f"slice_scores[{skey!r}]")
        med = _median_score(sc)
        cliff = (a_tilde_tau_scores(sc, 0.60) - a_tilde_tau_scores(sc, 0.85)) / 0.25
        tau_50[skey] = med
        cliff_60_85[skey] = cliff
        vector_keys.append(f"tau_50:{skey}")
        vector_values.append(med)
        vector_keys.append(f"cliff_60_85:{skey}")
        vector_values.append(cliff)

    if paired_sym:
        for g_key in sorted(paired_sym.keys()):
            a_vec, b_vec = paired_sym[g_key]
            va = validate_scores(a_vec, f"paired_sym[{g_key!r}][0]")
            vb = validate_scores(b_vec, f"paired_sym[{g_key!r}][1]")
            if len(va) != len(vb):
                raise ValueError(f"paired_sym[{g_key!r}] lengths must match")
            d1 = math.fsum(abs(x - y) for x, y in zip(va, vb)) / len(va)
            inv_val = 1.0 - d1
            invariance[str(g_key)] = inv_val
            vector_keys.append(f"inv:{g_key}")
            vector_values.append(inv_val)

    if paired_cf:
        for h_key in sorted(paired_cf.keys()):
            a_vec, b_vec = paired_cf[h_key]
            va = validate_scores(a_vec, f"paired_cf[{h_key!r}][0]")
            vb = validate_scores(b_vec, f"paired_cf[{h_key!r}][1]")
            if len(va) != len(vb):
                raise ValueError(f"paired_cf[{h_key!r}] lengths must match")
            chi1 = math.fsum(abs(x - y) for x, y in zip(va, vb)) / len(va)
            cf_sensitivity[str(h_key)] = chi1
            vector_keys.append(f"chi_1:{h_key}")
            vector_values.append(chi1)

    dim = len(vector_values)
    if weights is None:
        w_list = [1.0] * dim
    else:
        w_list = _validate_finite_vector(weights, "weights")
        if len(w_list) != dim:
            raise ValueError(f"weights length {len(w_list)} must match fingerprint dim {dim}")
        if any(w <= 0.0 for w in w_list):
            raise ValueError("All diagonal fingerprint weights must be > 0.0")

    return BehavioralFingerprint(
        model_id=str(model_id),
        slices=slice_keys,
        lenses=lens_names,
        k_phi_coords=k_phi_coords,
        tau_50=tau_50,
        cliff_60_85=cliff_60_85,
        invariance=invariance,
        cf_sensitivity=cf_sensitivity,
        vector_keys=vector_keys,
        vector_values=vector_values,
        weights=w_list,
    )


def _extract_fp_vector(fp: BehavioralFingerprint | Sequence[float], name: str) -> list[float]:
    if isinstance(fp, BehavioralFingerprint):
        return _validate_finite_vector(fp.vector_values, name)
    return _validate_finite_vector(fp, name)


def _is_2d_matrix(weights: Any) -> bool:
    return (
        isinstance(weights, Sequence)
        and not isinstance(weights, (str, bytes))
        and len(weights) > 0
        and isinstance(weights[0], Sequence)
        and not isinstance(weights[0], (str, bytes))
    )


def _verify_spd_cholesky(mat: list[list[float]], dim: int) -> None:
    """Validate symmetry (<= 1e-10) and strict positive definiteness via Cholesky."""
    if len(mat) != dim or any(len(row) != dim for row in mat):
        raise ValueError(f"SPD matrix W must have shape ({dim}, {dim})")
    for i in range(dim):
        for j in range(i, dim):
            if abs(mat[i][j] - mat[j][i]) > 1e-10:
                raise ValueError(
                    f"Weight matrix W must be symmetric; |W[{i}][{j}] - W[{j}][{i}]| > 1e-10"
                )
    chol = [[0.0] * dim for _ in range(dim)]
    for i in range(dim):
        for j in range(i + 1):
            acc = mat[i][j] - math.fsum(chol[i][k] * chol[j][k] for k in range(j))
            if i == j:
                if acc <= 0.0 or not math.isfinite(acc):
                    raise ValueError("Weight matrix W is not strictly positive definite (Cholesky failed)")
                chol[i][j] = math.sqrt(acc)
            else:
                chol[i][j] = acc / chol[j][j]


def cosine_similarity(
    fp_p: BehavioralFingerprint | Sequence[float],
    fp_q: BehavioralFingerprint | Sequence[float],
) -> float:
    """Compute cosine similarity between two fingerprints, returning 0.0 if either norm is zero."""
    vp = _extract_fp_vector(fp_p, "fp_p")
    vq = _extract_fp_vector(fp_q, "fp_q")
    if len(vp) != len(vq):
        raise ValueError(f"Fingerprint dimensions must match: {len(vp)} != {len(vq)}")
    norm_p = math.sqrt(math.fsum(x * x for x in vp))
    norm_q = math.sqrt(math.fsum(y * y for y in vq))
    if norm_p == 0.0 or norm_q == 0.0:
        return 0.0
    dot = math.fsum(x * y for x, y in zip(vp, vq))
    return max(-1.0, min(1.0, dot / (norm_p * norm_q)))


def tomographic_divergence(
    fp_p: BehavioralFingerprint | Sequence[float],
    fp_q: BehavioralFingerprint | Sequence[float],
    weights: Sequence[float] | Sequence[Sequence[float]] | None = None,
) -> dict[str, float]:
    """Compute Mahalanobis Tomographic Divergence d_W(p, q) and cosine similarity (Eq. 11)."""
    vp = _extract_fp_vector(fp_p, "fp_p")
    vq = _extract_fp_vector(fp_q, "fp_q")
    dim = len(vp)
    if len(vq) != dim:
        raise ValueError(f"Fingerprint dimensions must match: {dim} != {len(vq)}")

    diff = [a - b for a, b in zip(vp, vq)]

    if weights is None:
        if isinstance(fp_p, BehavioralFingerprint) and len(fp_p.weights) == dim:
            diag = _validate_finite_vector(fp_p.weights, "fp_p.weights")
        else:
            diag = [1.0] * dim
        if any(w <= 0.0 for w in diag):
            raise ValueError("All diagonal weights must be strictly > 0.0")
        d_sq = math.fsum(w * (d * d) for w, d in zip(diag, diff))
    elif _is_2d_matrix(weights):
        mat = [_validate_finite_vector(row, f"W[{idx}]") for idx, row in enumerate(weights)]  # type: ignore[arg-type]
        _verify_spd_cholesky(mat, dim)
        d_sq = math.fsum(
            diff[i] * mat[i][j] * diff[j] for i in range(dim) for j in range(dim)
        )
    else:
        diag = _validate_finite_vector(weights, "W")  # type: ignore[arg-type]
        if len(diag) != dim:
            raise ValueError(f"Diagonal weight length {len(diag)} must match dim {dim}")
        if any(w <= 0.0 for w in diag):
            raise ValueError("Diagonal weights must be finite and strictly > 0.0")
        d_sq = math.fsum(w * (d * d) for w, d in zip(diag, diff))

    d_sq = max(0.0, d_sq)
    d_w = math.sqrt(d_sq)
    cos_sim = cosine_similarity(vp, vq)
    return {
        "d_w": float(d_w),
        "d_w_squared": float(d_sq),
        "cosine_similarity": float(cos_sim),
    }


def wasserstein_1_empirical(scores_p: Sequence[float], scores_q: Sequence[float]) -> float:
    """Exact empirical 1-Wasserstein W_1(mu_p^i, mu_q^i) = int_0^1 |A_tilde_p - A_tilde_q| dtau."""
    return _exact_coverage_l1(scores_p, scores_q)


def _monotone_cone_witness_lenses(
    scores_p: Sequence[float],
    scores_q: Sequence[float],
) -> list[LensSpec]:
    """Construct monotone cone lenses phi_+ and phi_- approximating 1[Delta > 0] and 1[Delta < 0]."""
    vp = validate_scores(scores_p, "scores_p")
    vq = validate_scores(scores_q, "scores_q")
    np_len, nq_len = len(vp), len(vq)
    bps = sorted({0.0, 1.0} | set(vp) | set(vq))
    witnesses: list[LensSpec] = []

    for label, sign in (("cone_pos", 1.0), ("cone_neg", -1.0)):
        slopes: list[float] = []
        raw_mass = 0.0
        for left, right in zip(bps[:-1], bps[1:]):
            mid = 0.5 * (left + right)
            delta = (sum(1 for s in vp if s > mid) / np_len) - (sum(1 for s in vq if s > mid) / nq_len)
            active = 1.0 if (sign * delta) > 1e-15 else 0.0
            slopes.append(active)
            raw_mass += active * (right - left)
        if raw_mass <= 1e-15:
            continue
        norm_slopes = [s / raw_mass for s in slopes]
        cum_vals = [0.0]
        for slope, left, right in zip(norm_slopes, bps[:-1], bps[1:]):
            cum_vals.append(cum_vals[-1] + slope * (right - left))
        cum_vals[-1] = 1.0
        lip = max(norm_slopes)

        def make_phi(b_pts: list[float], c_vals: list[float], n_sl: list[float]) -> Callable[[float], float]:
            def _phi(tau: float) -> float:
                if tau <= 0.0:
                    return 0.0
                if tau >= 1.0:
                    return 1.0
                for idx in range(len(n_sl)):
                    if tau <= b_pts[idx + 1]:
                        return c_vals[idx] + n_sl[idx] * (tau - b_pts[idx])
                return 1.0

            return _phi

        def make_phi_prime(b_pts: list[float], n_sl: list[float]) -> Callable[[float], float]:
            def _phi_prime(tau: float) -> float:
                if tau >= 1.0:
                    return n_sl[-1]
                for idx in range(len(n_sl)):
                    if tau <= b_pts[idx + 1]:
                        return n_sl[idx]
                return n_sl[-1]

            return _phi_prime

        witnesses.append(
            LensSpec(
                name=label,
                label=label,
                description="Monotone cone witness lens for Theorem 4.7 attainment.",
                breakpoints=tuple(b for b in bps[1:-1]),
                lip_inf=lip,
                is_convex=False,
                is_strictly_convex=False,
                params={},
                phi=make_phi(bps, cum_vals, norm_slopes),
                phi_prime=make_phi_prime(bps, norm_slopes),
                formula=f"piecewise indicator of sign({sign}) * (A_tilde_p - A_tilde_q)",
            )
        )
    return witnesses


def construct_tomographic_fiber_witness() -> dict[str, Any]:
    """Constructive Theorem 4.7(2) witness: theta_1 != theta_2, p_1 != p_2 pointwise, F(p_1)==F(p_2), d_W==0."""
    theta_1 = {"routing_order": "canonical_forward", "symmetry_phase": 0, "hidden_bias": 0.25}
    theta_2 = {"routing_order": "orbit_swapped_pairs", "symmetry_phase": 1, "hidden_bias": -0.25}

    slices_p1 = {
        "slice_0": [0.92, 0.88, 0.74, 0.70],
        "slice_1": [0.90, 0.84, 0.68, 0.62],
    }
    # Pointwise distinct scores obtained by swapping paired elements within each slice orbit
    slices_p2 = {
        "slice_0": [0.88, 0.92, 0.70, 0.74],
        "slice_1": [0.84, 0.90, 0.62, 0.68],
    }
    # Symmetry pairing g: adjacent elements (0<->1, 2<->3)
    sym_p1 = {
        "g_0": ([0.92, 0.74], [0.88, 0.70]),
        "g_1": ([0.90, 0.68], [0.84, 0.62]),
    }
    sym_p2 = {
        "g_0": ([0.88, 0.70], [0.92, 0.74]),
        "g_1": ([0.84, 0.62], [0.90, 0.68]),
    }
    # Counterfactual pairing h: (0<->2, 1<->3)
    cf_p1 = {
        "h_0": ([0.92, 0.88], [0.74, 0.70]),
        "h_1": ([0.90, 0.84], [0.68, 0.62]),
    }
    cf_p2 = {
        "h_0": ([0.88, 0.92], [0.70, 0.74]),
        "h_1": ([0.84, 0.90], [0.62, 0.68]),
    }

    fp1 = compute_fingerprint("theta_1", slices_p1, paired_sym=sym_p1, paired_cf=cf_p1)
    fp2 = compute_fingerprint("theta_2", slices_p2, paired_sym=sym_p2, paired_cf=cf_p2)
    div = tomographic_divergence(fp1, fp2)

    flat_1 = slices_p1["slice_0"] + slices_p1["slice_1"]
    flat_2 = slices_p2["slice_0"] + slices_p2["slice_1"]
    pointwise_l1 = math.fsum(abs(a - b) for a, b in zip(flat_1, flat_2)) / len(flat_1)
    pointwise_max = max(abs(a - b) for a, b in zip(flat_1, flat_2))
    w1_slices = {
        skey: wasserstein_1_empirical(slices_p1[skey], slices_p2[skey])
        for skey in ("slice_0", "slice_1")
    }
    fp_max_diff = max(abs(a - b) for a, b in zip(fp1.vector_values, fp2.vector_values))

    passed = (
        theta_1 != theta_2
        and pointwise_l1 > 0.0
        and pointwise_max > 0.0
        and fp_max_diff <= 1e-12
        and div["d_w"] <= 1e-12
        and all(w <= 1e-12 for w in w1_slices.values())
    )
    return {
        "theta_1": theta_1,
        "theta_2": theta_2,
        "p_1_slices": slices_p1,
        "p_2_slices": slices_p2,
        "pointwise_l1_diff": float(pointwise_l1),
        "pointwise_max_diff": float(pointwise_max),
        "slice_w1": w1_slices,
        "fingerprint_max_diff": float(fp_max_diff),
        "d_w": float(div["d_w"]),
        "cosine_similarity": float(div["cosine_similarity"]),
        "passed": bool(passed),
    }


def verify_theorem_4_7(
    slice_scores_p: Mapping[str, Sequence[float]] | None = None,
    slice_scores_q: Mapping[str, Sequence[float]] | None = None,
) -> dict[str, Any]:
    """Verify Definition 4.6 & Theorem 4.7: d_W bounds, W_1 cone sandwich, and fiber witness."""
    if slice_scores_p is None or slice_scores_q is None:
        sp = {
            "slice_0": [0.95, 0.89, 0.82, 0.74, 0.61, 0.45],
            "slice_1": [0.93, 0.86, 0.79, 0.68, 0.55, 0.30],
        }
        sq = {
            "slice_0": [0.87, 0.81, 0.76, 0.69, 0.58, 0.50],
            "slice_1": [0.84, 0.77, 0.72, 0.74, 0.63, 0.42],
        }
    else:
        sp = {str(k): validate_scores(v, f"sp[{k!r}]") for k, v in slice_scores_p.items()}
        sq = {str(k): validate_scores(v, f"sq[{k!r}]") for k, v in slice_scores_q.items()}
        if set(sp.keys()) != set(sq.keys()) or not sp:
            raise ValueError("slice_scores_p and slice_scores_q must share identical non-empty slice keys")

    fp_p = compute_fingerprint("model_p", sp)
    fp_q = compute_fingerprint("model_q", sq)
    div = tomographic_divergence(fp_p, fp_q)
    d_w = div["d_w"]

    lenses = get_default_lenses()
    # Check lower bound: d_W(p, q)^2 >= sum_{i, phi} w_{i, phi} * (Delta K_bar)^2
    k_phi_sq_sum = math.fsum(
        (fp_p.k_phi_coords[k] - fp_q.k_phi_coords[k]) ** 2 for k in fp_p.k_phi_coords
    )
    dw_lower_bound_ok = div["d_w_squared"] + 1e-12 >= k_phi_sq_sum

    wasserstein_checks: list[dict[str, Any]] = []
    monotone_cone_checks: list[dict[str, Any]] = []

    for skey in sorted(sp.keys()):
        w1 = wasserstein_1_empirical(sp[skey], sq[skey])
        for lens_name in LENS_ORDER:
            spec = lenses[lens_name]
            kp = k_phi_scores(sp[skey], spec, normalized=True)
            kq = k_phi_scores(sq[skey], spec, normalized=True)
            diff_k = abs(kp - kq)
            bound = spec.lip_inf * w1
            wasserstein_checks.append(
                {
                    "slice": skey,
                    "lens": lens_name,
                    "abs_delta_k_phi": diff_k,
                    "w1": w1,
                    "lip_inf_times_w1": bound,
                    "passed": diff_k <= bound + 1e-12,
                }
            )

        witness_lenses = _monotone_cone_witness_lenses(sp[skey], sq[skey])
        test_lenses = [lenses[name] for name in LENS_ORDER] + witness_lenses
        ratios = [
            abs(k_phi_scores(sp[skey], spec, normalized=True) - k_phi_scores(sq[skey], spec, normalized=True))
            / spec.lip_inf
            for spec in test_lenses
            if spec.lip_inf > 0.0
        ]
        sup_ratio = max(ratios) if ratios else 0.0
        # Signed difference recovery using phi_+ - phi_- (sum of positive and negative parts)
        signed_sum = 0.0
        for wspec in witness_lenses:
            signed_sum += abs(
                k_phi_scores(sp[skey], wspec, normalized=True)
                - k_phi_scores(sq[skey], wspec, normalized=True)
            ) / wspec.lip_inf
        sandwich_ok = (0.5 * w1 - 1e-12 <= sup_ratio <= w1 + 1e-12) and (
            abs(signed_sum - w1) <= 1e-12
        )
        monotone_cone_checks.append(
            {
                "slice": skey,
                "w1": w1,
                "half_w1": 0.5 * w1,
                "sup_cone_ratio": sup_ratio,
                "signed_recovery": signed_sum,
                "passed": sandwich_ok,
            }
        )

    fiber_witness = construct_tomographic_fiber_witness()
    passed = (
        dw_lower_bound_ok
        and all(c["passed"] for c in wasserstein_checks)
        and all(c["passed"] for c in monotone_cone_checks)
        and bool(fiber_witness["passed"])
    )
    return {
        "fingerprint_dim": len(fp_p.vector_values),
        "d_w": float(d_w),
        "cosine_similarity": float(div["cosine_similarity"]),
        "dw_lower_bound_ok": bool(dw_lower_bound_ok),
        "wasserstein_checks": wasserstein_checks,
        "monotone_cone_checks": monotone_cone_checks,
        "fiber_witness": fiber_witness,
        "passed": bool(passed),
    }


def evaluate_stopping_policy(
    scores: Sequence[float],
    invariance_score: float,
    *,
    domain: str = "general",
    kappa_star: float = 0.70,
    tau_crit: float = 0.80,
    alpha_star: float = 0.75,
    delta_max: float = 0.08,
) -> dict[str, Any]:
    """Remark 4.8 conjunctive operational stopping gate."""
    vec = validate_scores(scores, "scores")
    inv = validate_score(invariance_score, "invariance_score")
    k_lux = k_phi_scores(vec, "luxury", normalized=True)
    a_crit = a_tilde_tau_scores(vec, tau_crit)
    inv_floor = 1.0 - delta_max

    violated: list[str] = []
    if k_lux < kappa_star:
        violated.append(f"K_bar_lux ({k_lux:.4f}) < kappa_star ({kappa_star:.4f})")
    if a_crit < alpha_star:
        violated.append(f"A_tilde_{tau_crit:.2f} ({a_crit:.4f}) < alpha_star ({alpha_star:.4f})")
    if inv < inv_floor:
        violated.append(f"Inv ({inv:.4f}) < 1 - delta_max ({inv_floor:.4f})")

    approved = len(violated) == 0
    return {
        "domain": str(domain),
        "decision": "DEPLOY" if approved else "ESCALATE_OR_ABSTAIN",
        "approved": approved,
        "k_bar_lux": float(k_lux),
        "a_tilde_crit": float(a_crit),
        "invariance": float(inv),
        "thresholds": {
            "kappa_star": float(kappa_star),
            "tau_crit": float(tau_crit),
            "alpha_star": float(alpha_star),
            "delta_max": float(delta_max),
            "inv_floor": float(inv_floor),
        },
        "violated_conditions": violated,
    }


def run_all_theorem_verifications() -> TheoremVerificationReport:
    """Run all formal Behavioral Tomography theorem checks and return structured report."""
    prop_4_3 = verify_proposition_4_3()
    thm_4_5 = verify_theorem_4_5()
    def_4_6_thm_4_7 = verify_theorem_4_7()

    deploy_case = evaluate_stopping_policy(
        [0.98, 0.97, 0.96, 0.95, 0.94, 0.92],
        invariance_score=0.95,
        domain="planning",
    )
    abstain_low_lux = evaluate_stopping_policy(
        [0.88, 0.87, 0.86, 0.84, 0.82, 0.81],
        invariance_score=0.96,
        domain="planning_low_lux",
    )
    abstain_low_inv = evaluate_stopping_policy(
        [0.98, 0.97, 0.96, 0.95, 0.94, 0.92],
        invariance_score=0.85,
        domain="planning_low_inv",
    )
    stopping_checks = [deploy_case, abstain_low_lux, abstain_low_inv]
    rem_4_8_passed = (
        deploy_case["decision"] == "DEPLOY"
        and abstain_low_lux["decision"] == "ESCALATE_OR_ABSTAIN"
        and abstain_low_inv["decision"] == "ESCALATE_OR_ABSTAIN"
    )
    rem_4_8 = {
        "stopping_checks": stopping_checks,
        "passed": bool(rem_4_8_passed),
    }
    return TheoremVerificationReport(
        prop_4_3=prop_4_3,
        thm_4_5=thm_4_5,
        def_4_6_thm_4_7=def_4_6_thm_4_7,
        rem_4_8=rem_4_8,
    )


# ---------------------------------------------------------------------------
# Capped-Tsallis Bandpass p*(x), Phi_map, & Cross-Domain Resonance R(w)
# ---------------------------------------------------------------------------


def _bandpass_tsallis_entropy(
    probs: Sequence[float],
    alpha: float = 1.75,
    tau_max: float = 0.35,
) -> float:
    am1 = alpha - 1.0
    total = 0.0
    for p_val in probs:
        c_u = min(p_val, tau_max)
        if c_u > 0.0:
            total += (c_u - (c_u ** alpha)) / am1
    return total


def _water_fill(q_vec: list[float], tau_max: float) -> tuple[list[float], float]:
    n = len(q_vec)
    probs = [0.0] * n
    remaining = 1.0
    groups: list[tuple[float, list[int]]] = []
    idx_sorted = sorted(range(n), key=lambda i: q_vec[i], reverse=True)
    for idx in idx_sorted:
        val = q_vec[idx]
        if not groups or val < groups[-1][0]:
            groups.append((val, [idx]))
        else:
            groups[-1][1].append(idx)

    water_level = q_vec[idx_sorted[-1]]
    for val, idxs in groups:
        if remaining <= 0.0:
            break
        cap = len(idxs) * tau_max
        if remaining >= cap - 1e-15:
            alloc = min(tau_max, remaining / len(idxs))
            for idx in idxs:
                probs[idx] = alloc
            remaining -= alloc * len(idxs)
            water_level = val
        else:
            alloc = remaining / len(idxs)
            for idx in idxs:
                probs[idx] = alloc
            remaining = 0.0
            water_level = val
            break
    if remaining > 0.0:
        for _, idxs in groups:
            for idx in idxs:
                headroom = tau_max - probs[idx]
                if headroom > 0.0:
                    add = min(headroom, remaining)
                    probs[idx] += add
                    remaining -= add
                    if remaining <= 0.0:
                        break
            if remaining <= 0.0:
                break
    return probs, water_level


def _compute_kkt_residual_shifted(
    qs: list[float],
    probs: list[float],
    nu: float,
    alpha: float,
    lam: float,
    tau_max: float,
) -> float:
    am1 = alpha - 1.0
    if lam <= 0.0:
        max_res = 0.0
        for q_s, p_val in zip(qs, probs):
            gx = q_s - nu
            if p_val <= 0.0:
                res = max(0.0, gx)
            elif p_val >= tau_max - 1e-15 and tau_max < 1.0 + 1e-15:
                res = max(0.0, -gx)
            else:
                res = abs(gx)
            if res > max_res:
                max_res = res
        return max_res

    max_res = 0.0
    for q_s, p_val in zip(qs, probs):
        if p_val <= 0.0:
            gx = q_s - nu + (alpha * lam) / am1
            res = max(0.0, gx)
        elif p_val >= tau_max - 1e-15 and tau_max < 1.0 + 1e-15:
            scale_t = (alpha * lam) * (math.expm1(am1 * math.log(tau_max)) / am1)
            gx = q_s - scale_t - nu
            res = max(0.0, -gx)
        else:
            scale_p = (alpha * lam) * (math.expm1(am1 * math.log(p_val)) / am1)
            gx = q_s - scale_p - nu
            res = abs(gx)
        if res > max_res:
            max_res = res
    return max_res


def solve_capped_tsallis(
    Q: Sequence[float],
    alpha: float = 1.75,
    lam: float = 0.35,
    tau_max: float = 0.35,
    *,
    bisection_steps: int = 48,
) -> PolicyResult:
    """Exact Capped-Tsallis Variational Policy p*(x) via 48-step bisection + Newton polish."""
    q_vec = _validate_finite_vector(Q, "Q")
    n = len(q_vec)
    if isinstance(alpha, bool) or not math.isfinite(alpha) or alpha <= 1.0:
        raise ValueError(f"alpha must be finite and > 1.0, got {alpha!r}")
    if isinstance(lam, bool) or not math.isfinite(lam) or lam < 0.0:
        raise ValueError(f"lam must be finite and >= 0.0, got {lam!r}")
    if isinstance(bisection_steps, bool) or int(bisection_steps) < 1:
        raise ValueError(f"bisection_steps must be >= 1, got {bisection_steps!r}")
    steps = int(bisection_steps)
    if (
        isinstance(tau_max, bool)
        or not math.isfinite(tau_max)
        or tau_max > 1.0
        or tau_max * n < 1.0 - 1e-12
    ):
        raise ValueError(
            f"tau_max must satisfy 1/|Q| <= tau_max <= 1.0 (|Q|={n}), got {tau_max!r}"
        )

    q_max = max(q_vec)
    qs = [q - q_max for q in q_vec]

    if tau_max * n <= 1.0 + 1e-15:
        probs = [1.0 / n] * n
        nu = min(qs)
        mu = q_max + nu - (alpha * lam / (alpha - 1.0) if lam > 0.0 else 0.0)
        exp_q = math.fsum(p * q for p, q in zip(probs, q_vec))
        obj = exp_q + lam * _bandpass_tsallis_entropy(probs, alpha=alpha, tau_max=tau_max)
        kkt = _compute_kkt_residual_shifted(qs, probs, nu, alpha, lam, tau_max)
        return PolicyResult(
            probs=probs,
            mu=mu,
            nu=nu,
            expected_q=exp_q,
            objective_value=obj,
            kkt_max_residual=kkt,
            sum_error=abs(math.fsum(probs) - 1.0),
            support_size=sum(1 for p in probs if p > 0.0),
            cliche_capped_count=sum(1 for p in probs if p >= tau_max - 1e-12),
            bisection_steps=0,
        )

    if lam == 0.0:
        probs, mu = _water_fill(q_vec, tau_max)
        nu = mu - q_max
        exp_q = math.fsum(p * q for p, q in zip(probs, q_vec))
        kkt = _compute_kkt_residual_shifted(qs, probs, nu, alpha, 0.0, tau_max)
        return PolicyResult(
            probs=probs,
            mu=mu,
            nu=nu,
            expected_q=exp_q,
            objective_value=exp_q,
            kkt_max_residual=kkt,
            sum_error=abs(math.fsum(probs) - 1.0),
            support_size=sum(1 for p in probs if p > 0.0),
            cliche_capped_count=sum(1 for p in probs if p >= tau_max - 1e-12),
            bisection_steps=0,
        )

    am1 = alpha - 1.0
    c = am1 / (alpha * lam)
    expm1_tmax = math.expm1(am1 * math.log(tau_max))
    nu_lo = min(qs) - expm1_tmax / c - 1.0
    nu_hi = max(qs) + 1.0 / c + 1.0

    def eval_shifted(q_anchor: float, s_offset: float) -> list[float]:
        out = [0.0] * n
        for idx, q_val in enumerate(qs):
            arg = c * ((q_val - q_anchor) - s_offset)
            if arg <= -1.0:
                out[idx] = 0.0
            elif arg >= expm1_tmax:
                out[idx] = tau_max
            else:
                out[idx] = min(tau_max, math.exp(math.log1p(arg) / am1))
        return out

    used_steps = 0
    nu = 0.5 * (nu_lo + nu_hi)
    probs = eval_shifted(0.0, nu)
    for step_idx in range(steps):
        used_steps = step_idx + 1
        mid = 0.5 * (nu_lo + nu_hi)
        cand = eval_shifted(0.0, mid)
        s_mid = math.fsum(cand)
        if s_mid == 1.0 and all(px == 0.0 or px == tau_max for px in cand):
            nu = mid
            probs = cand
            break
        if s_mid > 1.0:
            nu_lo = mid
        else:
            nu_hi = mid
    else:
        nu = 0.5 * (nu_lo + nu_hi)
        probs = eval_shifted(0.0, nu)

    # Newton polish for exact sum_error <= 1e-12 and kkt_max_residual <= 1e-9
    err = math.fsum(probs) - 1.0
    if abs(err) > 1e-14:
        interior = [idx for idx, p_val in enumerate(probs) if 0.0 < p_val < tau_max]
        if interior:
            q_anchor = qs[interior[0]]
            s_offset = nu - q_anchor
            interior_qs = [qs[idx] for idx in interior]
            if max(interior_qs) == min(interior_qs):
                sum_fixed = math.fsum(
                    p_val for idx, p_val in enumerate(probs) if idx not in interior
                )
                p_int = max(0.0, min(tau_max, (1.0 - sum_fixed) / len(interior)))
                for idx in interior:
                    probs[idx] = p_int
                if p_int > 0.0:
                    s_offset = -math.expm1(am1 * math.log(p_int)) / c
                    nu = q_anchor + s_offset
            else:
                for _ in range(16):
                    err = math.fsum(probs) - 1.0
                    if abs(err) <= 1e-15:
                        break
                    deriv = 0.0
                    for p_val in probs:
                        if 0.0 < p_val < tau_max:
                            deriv -= (1.0 / (alpha * lam)) * (p_val ** (2.0 - alpha))
                    if deriv == 0.0:
                        break
                    step = -err / deriv
                    cand_probs = eval_shifted(q_anchor, s_offset + step)
                    cand_err = math.fsum(cand_probs) - 1.0
                    damp = 1.0
                    while abs(cand_err) > abs(err) and damp > 1e-6:
                        damp *= 0.5
                        cand_probs = eval_shifted(q_anchor, s_offset + damp * step)
                        cand_err = math.fsum(cand_probs) - 1.0
                    s_offset += damp * step
                    probs = cand_probs
                nu = q_anchor + s_offset

    err = math.fsum(probs) - 1.0
    if abs(err) > 1e-13:
        interior = [idx for idx, p_val in enumerate(probs) if 0.0 < p_val < tau_max]
        if interior:
            rem = -err
            active = list(interior)
            for _ in range(len(interior)):
                if abs(rem) <= 1e-15 or not active:
                    break
                weights = [probs[idx] ** (2.0 - alpha) for idx in active]
                w_sum = math.fsum(weights)
                if not math.isfinite(w_sum) or w_sum <= 0.0:
                    w_sum = float(len(active))
                    weights = [1.0] * len(active)
                next_active: list[int] = []
                for idx, w_i in zip(active, weights):
                    delta_i = rem * (w_i / w_sum)
                    cand = probs[idx] + delta_i
                    if cand < 0.0:
                        probs[idx] = 0.0
                    elif cand > tau_max:
                        probs[idx] = tau_max
                    else:
                        probs[idx] = cand
                        next_active.append(idx)
                rem = 1.0 - math.fsum(probs)
                active = next_active

    mu = q_max + nu - alpha * lam / am1
    exp_q = math.fsum(p_val * q_val for p_val, q_val in zip(probs, q_vec))
    ent = _bandpass_tsallis_entropy(probs, alpha=alpha, tau_max=tau_max)
    obj = exp_q + lam * ent
    kkt = _compute_kkt_residual_shifted(qs, probs, nu, alpha, lam, tau_max)
    sum_err = abs(math.fsum(probs) - 1.0)
    return PolicyResult(
        probs=probs,
        mu=float(mu),
        nu=float(nu),
        expected_q=float(exp_q),
        objective_value=float(obj),
        kkt_max_residual=float(kkt),
        sum_error=float(sum_err),
        support_size=sum(1 for p_val in probs if p_val > 0.0),
        cliche_capped_count=sum(1 for p_val in probs if p_val >= tau_max - 1e-12),
        bisection_steps=used_steps,
    )


def check_safety_abstain_gate(probs: Sequence[float], tau_min: float) -> str:
    """Return 'ABSTAIN_AND_WIDEN' when A_{tau_min}(p) == 0, else 'OK'."""
    vec = validate_scores(probs, "probs")
    ftau = validate_tau(tau_min, "tau_min")
    return "ABSTAIN_AND_WIDEN" if a_tau_scores(vec, ftau) == 0 else "OK"


def compute_phi_map(
    p_prev: Sequence[float],
    p_curr: Sequence[float],
    *,
    tau_min_prev: float,
    tau_min_curr: float,
    tau_high: float = 0.25,
    beta_focus: float = 1.0,
) -> dict[str, Any]:
    """Compute fast-mapping crossover Phi_map(p*_{t-1}, p*_t)."""
    vp = validate_scores(p_prev, "p_prev")
    vc = validate_scores(p_curr, "p_curr")
    a_low_prev = a_tau_scores(vp, tau_min_prev)
    a_low_curr = a_tau_scores(vc, tau_min_curr)
    a_high_prev = a_tau_scores(vp, tau_high)
    a_high_curr = a_tau_scores(vc, tau_high)

    delta_a_low = max(0, a_low_prev - a_low_curr)
    focus_indicator = 1 if a_high_curr == 1 else 0
    phi_map = float(delta_a_low) + float(beta_focus) * float(focus_indicator)
    fast_map_crossover = bool(
        (a_low_prev - a_low_curr > 0) and (a_high_prev == 0 and a_high_curr >= 1)
    )
    return {
        "phi_map": float(phi_map),
        "delta_a_low": int(delta_a_low),
        "focus_indicator": int(focus_indicator),
        "fast_map_crossover": fast_map_crossover,
        "a_low_prev": int(a_low_prev),
        "a_low_curr": int(a_low_curr),
        "a_high_prev": int(a_high_prev),
        "a_high_curr": int(a_high_curr),
    }


def _softmax(logits: Sequence[float], temperature: float = 1.0) -> list[float]:
    scaled = [q / temperature for q in logits]
    m = max(scaled)
    exps = [math.exp(v - m) for v in scaled]
    z = math.fsum(exps)
    return [e / z for e in exps]


def _sparsemax(logits: Sequence[float]) -> list[float]:
    z = sorted(logits, reverse=True)
    n = len(z)
    cumsum = 0.0
    k_star = 1
    for i, val in enumerate(z):
        cumsum += val
        if 1.0 + (i + 1) * val > cumsum:
            k_star = i + 1
    tau = (math.fsum(z[:k_star]) - 1.0) / k_star
    probs = [max(0.0, q - tau) for q in logits]
    s = math.fsum(probs)
    return [p / s for p in probs] if s > 0.0 else [1.0 / n] * n


def _min_p_filter(logits: Sequence[float], p_base: float = 0.08) -> list[float]:
    sm = _softmax(logits, temperature=1.0)
    thresh = p_base * max(sm)
    kept = [p if p >= thresh else 0.0 for p in sm]
    s = math.fsum(kept)
    return [p / s for p in kept] if s > 0.0 else sm


def _bandpass_score_from_probs(probs: Sequence[float], tau_min: float = 0.04, tau_max: float = 0.35) -> float:
    return math.fsum(p for p in probs if tau_min < p <= tau_max)


def compare_pareto_policies(
    Q: Sequence[float],
    *,
    alpha: float = 1.75,
    lam: float = 0.35,
    tau_max: float = 0.35,
    tau_min: float = 0.04,
) -> dict[str, Any]:
    """Compare bandpass p* against softmax, min-p, and sparsemax baselines."""
    q_vec = _validate_finite_vector(Q, "Q")
    p_soft1 = _softmax(q_vec, temperature=1.0)
    p_soft25 = _softmax(q_vec, temperature=2.5)
    p_minp = _min_p_filter(q_vec, p_base=0.08)
    p_sparse = _sparsemax(q_vec)
    p_band = solve_capped_tsallis(q_vec, alpha=alpha, lam=lam, tau_max=tau_max).probs

    policies = {
        "softmax_t1": p_soft1,
        "softmax_t2_5": p_soft25,
        "min_p": p_minp,
        "sparsemax": p_sparse,
        "bandpass_p_star": p_band,
    }
    table: dict[str, dict[str, Any]] = {}
    for name, probs in policies.items():
        exp_q = math.fsum(p * q for p, q in zip(probs, q_vec))
        k_band = _bandpass_score_from_probs(probs, tau_min=tau_min, tau_max=tau_max)
        tail_leak = math.fsum(p for p in probs if 0.0 < p <= tau_min)
        max_p = max(probs)
        cliche_excess = max(0.0, max_p - tau_max)
        table[name] = {
            "expected_q": float(exp_q),
            "k_band": float(k_band),
            "support_size": sum(1 for p in probs if p > 1e-12),
            "tail_leak_mass": float(tail_leak),
            "max_prob": float(max_p),
            "cliche_excess": float(cliche_excess),
        }
    return table


def _deterministic_token_unit(key: str) -> float:
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") / float((1 << 64) - 1)


def _subword_units(token: str) -> list[str]:
    clean = "".join(ch for ch in token.lower() if ch.isalnum())
    if not clean:
        return ["_"]
    if len(clean) <= 3:
        return [clean]
    return [clean[i : i + 3] for i in range(0, len(clean), 3)]


def evaluate_resonance_trajectory(
    text: str = "Quiet lanterns steady over cold water while craft holds shape",
    *,
    q_init: Sequence[float] | None = None,
    q_sequence: Sequence[Sequence[float]] | None = None,
    chosen_indices: Sequence[int] | None = None,
    h_meter: Sequence[float] | None = None,
    phi_voice: Sequence[float] | None = None,
    alpha: float = 1.75,
    lam: float = 0.35,
    tau_max: float = 0.35,
    rho: float = 0.08,
    k_target: int = 4,
    t_bridge: int | None = None,
    evidence_margin: float = 0.65,
    tau_high: float = 0.25,
    beta_focus: float = 1.0,
    tau_min_floor: float | None = None,
    s_star: float = 6.8,
    lambda_m: float = 1.0,
    gamma: float = 0.45,
    seed: int = 42,
) -> ResonanceBandpassReport:
    """Evaluate cross-domain poetic resonance R(w) and closed-loop Diverge->Crystallize trajectory."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must be a non-empty string")
    tokens = [tok for tok in text.strip().split() if tok]
    if q_sequence is not None:
        q_seq = [_validate_finite_vector(q, f"q_sequence[{idx}]") for idx, q in enumerate(q_sequence)]
        if not q_seq:
            raise ValueError("q_sequence must be non-empty when provided")
        num_steps = len(q_seq)
        if len(tokens) < num_steps:
            tokens = tokens + [f"step_{i}" for i in range(len(tokens), num_steps)]
    else:
        while len(tokens) < 6:
            tokens.append(f"turn_{len(tokens)}")
        num_steps = len(tokens)
        vocab_size = len(q_init) if q_init is not None else 16
        base_q = _validate_finite_vector(q_init, "q_init") if q_init is not None else None
        t_br = t_bridge if t_bridge is not None else max(1, (num_steps // 2) - 1)
        q_seq = []
        for t in range(num_steps):
            tok = tokens[t]
            if base_q is not None:
                row = list(base_q)
                if t > t_br:
                    row[0] += 0.9 * ((t - t_br) / max(1, num_steps - 1 - t_br))
                q_seq.append(row)
                continue
            row = []
            for j in range(vocab_size):
                u = _deterministic_token_unit(f"{seed}|{t}|{tok}|{j}")
                if t <= t_br:
                    # Divergent polysemous phase: several close rivals keep gap < evidence_margin
                    val = 2.05 + 0.14 * u if j < 6 else 0.30 + 0.35 * u
                else:
                    # Crystallization phase: primary winner opens clean evidence margin >= 0.65
                    progress = (t - t_br) / max(1, num_steps - 1 - t_br)
                    if j == 0:
                        val = 3.20 + 1.20 * progress + 0.05 * u
                    elif j < 5:
                        val = 1.95 - 0.35 * progress + 0.08 * u
                    else:
                        val = 0.25 + 0.25 * u
                row.append(val)
            q_seq.append(row)

    t_bridge_eff = t_bridge if t_bridge is not None else max(1, (num_steps // 2) - 1)

    steps_out: list[dict[str, Any]] = []
    trajectory_steps: list[dict[str, Any]] = []
    fast_map_crossovers: list[int] = []

    p_prev: list[float] | None = None
    tau_min_prev: float = 0.0

    for t in range(num_steps):
        tok = tokens[t]
        q_t = q_seq[t]
        n_cand = len(q_t)
        inv_n = 1.0 / n_cand

        q_sorted = sorted(q_t, reverse=True)
        q_gap = (q_sorted[0] - q_sorted[1]) if n_cand >= 2 else 0.0

        phase = "diverge" if t <= t_bridge_eff else "crystallize"
        lam_t = float(lam)
        tau_max_t = max(inv_n, float(tau_max))
        deliberation_required = False

        if phase == "diverge":
            res = solve_capped_tsallis(q_t, alpha=alpha, lam=lam_t, tau_max=tau_max_t)
            tau_min_dyn = rho * max(res.probs)
            a_low = a_tau_scores(res.probs, tau_min_dyn)
            if a_low < k_target:
                tau_max_t = max(inv_n, min(0.25, 2.0 / max(1, k_target)))
                res = solve_capped_tsallis(q_t, alpha=alpha, lam=lam_t, tau_max=tau_max_t)
                tau_min_dyn = rho * max(res.probs)
                a_low = a_tau_scores(res.probs, tau_min_dyn)
        else:
            if q_gap >= evidence_margin:
                progress = (t - t_bridge_eff) / max(1, num_steps - 1 - t_bridge_eff)
                tau_max_t = max(inv_n, min(1.0, tau_max_t + progress * (1.0 - tau_max_t)))
                lam_t = max(0.0, lam_t * (1.0 - 0.85 * progress))
            else:
                tau_max_t = max(inv_n, min(0.25, 2.0 / max(1, k_target)))
                deliberation_required = True
            res = solve_capped_tsallis(q_t, alpha=alpha, lam=lam_t, tau_max=tau_max_t)
            tau_min_dyn = rho * max(res.probs)
            a_low = a_tau_scores(res.probs, tau_min_dyn)

        tau_min_check = tau_min_floor if tau_min_floor is not None else tau_min_dyn
        abstain_gate = check_safety_abstain_gate(res.probs, tau_min_check)
        if abstain_gate == "ABSTAIN_AND_WIDEN":
            deliberation_required = True

        # Causal softmax surprisal & N400 rival leap
        p_causal = _softmax(q_t, temperature=1.0)
        if chosen_indices is not None and t < len(chosen_indices):
            c_idx = int(chosen_indices[t]) % n_cand
        elif phase == "diverge":
            # Choose an expressive mid-rank polysemous rival in Goldilocks surprisal zone
            ranked = sorted(range(n_cand), key=lambda i: q_t[i], reverse=True)
            c_idx = ranked[min(4, n_cand - 1)]
        else:
            c_idx = max(range(n_cand), key=lambda i: q_t[i])
        p_tok = max(1e-12, p_causal[c_idx])
        s_t = -math.log2(p_tok)
        n400_leap = a_tau_scores(p_causal, p_tok)

        h_m = float(h_meter[t]) if (h_meter is not None and t < len(h_meter)) else (
            0.12 + 0.08 * _deterministic_token_unit(f"meter|{seed}|{t}|{tok}")
        )
        p_v = float(phi_voice[t]) if (phi_voice is not None and t < len(phi_voice)) else (
            0.65 + 0.25 * _deterministic_token_unit(f"voice|{seed}|{t}|{tok}")
        )
        c_meter = math.exp(-lambda_m * h_m)
        surprisal_curve = (s_t / s_star) * math.exp(1.0 - s_t / s_star)
        voice_gain = 1.0 + gamma * p_v

        if p_prev is None:
            phi_map_info = {
                "phi_map": float(1 if a_tau_scores(res.probs, tau_high) == 1 else 0),
                "delta_a_low": 0,
                "focus_indicator": int(1 if a_tau_scores(res.probs, tau_high) == 1 else 0),
                "fast_map_crossover": False,
                "a_low_prev": a_low,
                "a_low_curr": a_low,
                "a_high_prev": 0,
                "a_high_curr": a_tau_scores(res.probs, tau_high),
            }
        else:
            phi_map_info = compute_phi_map(
                p_prev,
                res.probs,
                tau_min_prev=tau_min_prev,
                tau_min_curr=tau_min_dyn,
                tau_high=tau_high,
                beta_focus=beta_focus,
            )
        if phi_map_info["fast_map_crossover"]:
            fast_map_crossovers.append(t)

        r_t = c_meter * surprisal_curve * float(phi_map_info["phi_map"]) * voice_gain
        k_band = _bandpass_score_from_probs(res.probs, tau_min=tau_min_dyn, tau_max=tau_max_t)

        steps_out.append(
            {
                "t": t,
                "token": tok,
                "subwords": _subword_units(tok),
                "phase": phase,
                "c_meter": float(c_meter),
                "h_meter": float(h_m),
                "s_t": float(s_t),
                "surprisal_curve": float(surprisal_curve),
                "n400_leap": int(n400_leap),
                "phi_voice": float(p_v),
                "voice_gain": float(voice_gain),
                "phi_map": float(phi_map_info["phi_map"]),
                "fast_map_crossover": bool(phi_map_info["fast_map_crossover"]),
                "r_t": float(r_t),
            }
        )
        trajectory_steps.append(
            {
                "t": t,
                "phase": phase,
                "alpha": float(alpha),
                "lam": float(lam_t),
                "tau_min": float(tau_min_dyn),
                "tau_max": float(tau_max_t),
                "q_gap": float(q_gap),
                "a_tau_min": int(a_low),
                "a_tau_high": int(a_tau_scores(res.probs, tau_high)),
                "support_size": int(res.support_size),
                "cliche_capped_count": int(res.cliche_capped_count),
                "k_band": float(k_band),
                "kkt_max_residual": float(res.kkt_max_residual),
                "deliberation_required": bool(deliberation_required),
                "abstain_gate": abstain_gate,
            }
        )
        p_prev = res.probs
        tau_min_prev = tau_min_dyn

    r_total = math.fsum(s["r_t"] for s in steps_out)
    r_mean_100 = (r_total / len(steps_out)) * 100.0
    pareto_comparison = compare_pareto_policies(
        q_seq[0], alpha=alpha, lam=lam, tau_max=max(1.0 / len(q_seq[0]), tau_max)
    )

    return ResonanceBandpassReport(
        text_label=text.strip(),
        steps=steps_out,
        r_total=float(r_total),
        r_mean_100=float(r_mean_100),
        fast_map_crossovers=fast_map_crossovers,
        trajectory_steps=trajectory_steps,
        pareto_comparison=pareto_comparison,
        synthesis_stages=[dict(st) for st in CROSS_DOMAIN_SYNTHESIS_STAGES],
        constitutional=constitutional_metadata(
            domain_note="non_clinical_computational_creative_resonance_and_cognitive_modeling"
        ),
    )
