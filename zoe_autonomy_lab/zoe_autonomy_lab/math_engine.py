"""Exact cadlag A_tau, layer-cake K_phi, quadrature verification, non-compensatory gating, and Capped-Tsallis solver."""

from __future__ import annotations

from functools import lru_cache
import math
from typing import Any, Callable, Sequence

from .rulers import Ruler
from .types import PolicyResult

CANONICAL_TAUS: tuple[float, ...] = tuple(round(i * 0.05, 2) for i in range(21))


def validate_scores(scores: Sequence[float], name: str = "scores") -> list[float]:
    """Validate a non-empty sequence of finite reliability scores in [0.0, 1.0]."""
    if isinstance(scores, (str, bytes)):
        raise ValueError(f"{name} must be a sequence of numbers, not str/bytes")
    out: list[float] = []
    for idx, val in enumerate(scores):
        if isinstance(val, bool):
            raise ValueError(f"{name}[{idx}] must be numeric, got bool")
        fval = float(val)
        if not math.isfinite(fval):
            raise ValueError(f"{name}[{idx}] must be finite, got {val!r}")
        if fval < 0.0 or fval > 1.0:
            raise ValueError(f"{name}[{idx}] must lie in [0.0, 1.0], got {fval!r}")
        out.append(fval)
    if not out:
        raise ValueError(f"{name} must be non-empty")
    return out


def _validate_finite_vector(values: Sequence[float], name: str = "values") -> list[float]:
    if isinstance(values, (str, bytes)):
        raise ValueError(f"{name} must be a sequence of numbers, not str/bytes")
    out: list[float] = []
    for idx, val in enumerate(values):
        if isinstance(val, bool):
            raise ValueError(f"{name}[{idx}] must be numeric, got bool")
        fval = float(val)
        if not math.isfinite(fval):
            raise ValueError(f"{name}[{idx}] must be finite, got {val!r}")
        out.append(fval)
    if not out:
        raise ValueError(f"{name} must be non-empty")
    return out


def validate_tau(tau: float, name: str = "tau") -> float:
    """Validate a finite non-boolean threshold tau >= 0.0."""
    if isinstance(tau, bool):
        raise ValueError(f"{name} must be numeric, got bool")
    ftau = float(tau)
    if not math.isfinite(ftau) or ftau < 0.0:
        raise ValueError(f"{name} must be finite and >= 0.0, got {tau!r}")
    return ftau


def accessible_volume(scores: Sequence[float], tau: float) -> int:
    """Exact cadlag super-level count A_tau(p) = |{x in X : p(x) > tau}|."""
    vec = validate_scores(scores)
    ftau = validate_tau(tau)
    if ftau >= 1.0:
        return 0
    return sum(1 for v in vec if v > ftau)


def normalized_accessible_volume(scores: Sequence[float], tau: float) -> float:
    """Normalized cadlag coverage fraction A_tilde_tau(p) = A_tau(p) / |X|."""
    vec = validate_scores(scores)
    ftau = validate_tau(tau)
    if ftau >= 1.0:
        return 0.0
    return sum(1 for v in vec if v > ftau) / len(vec)


def coverage_curve(
    scores: Sequence[float],
    taus: Sequence[float] | None = None,
    *,
    include_jumps: bool = False,
) -> list[dict[str, float | int]]:
    """Sample exact cadlag A_tau(p) and A_tilde_tau(p) across threshold grids."""
    vec = validate_scores(scores)
    n = len(vec)
    if taus is None:
        tau_set = set(CANONICAL_TAUS)
    else:
        if isinstance(taus, (str, bytes)):
            raise ValueError("taus must be a sequence of floats")
        tau_set = {validate_tau(t, name=f"taus[{idx}]") for idx, t in enumerate(taus)}
        if not tau_set:
            raise ValueError("taus must be non-empty when provided")
    if include_jumps:
        for val in vec:
            if val > 0.0:
                tau_set.add(val)
    ordered = sorted(tau_set)
    curve: list[dict[str, float | int]] = []
    for t in ordered:
        count = 0 if t >= 1.0 else sum(1 for v in vec if v > t)
        curve.append(
            {
                "tau": float(t),
                "a_tau": count,
                "a_tilde_tau": count / n,
            }
        )
    return curve


def layer_cake_functional(
    scores: Sequence[float],
    phi: Callable[[float], float],
    *,
    normalized: bool = True,
) -> float:
    """Exact Fubini telescoping evaluation of K_phi(p) = (1/|X|) * sum_x (phi(p(x)) - phi(0))."""
    phi0 = float(phi(0.0))
    if not math.isfinite(phi0) or abs(phi0) > 1e-12:
        raise ValueError(f"phi(0.0) must be 0 within 1e-12, got {phi0!r}")
    vec = validate_scores(scores)
    t_sorted = sorted(vec)
    n = len(t_sorted)
    total = 0.0
    prev_t = 0.0
    prev_phi = phi0
    for i, curr_t in enumerate(t_sorted):
        if curr_t > prev_t:
            curr_phi = float(phi(curr_t))
            total += (n - i) * (curr_phi - prev_phi)
            prev_t = curr_t
            prev_phi = curr_phi
    return (total / n) if normalized else total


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


def _tanh_sinh_zero_endpoint(
    b: float,
    fn: Callable[[float], float],
    h: float = 0.025,
    k_max: int = 260,
) -> float:
    """Double-exponential tanh-sinh quadrature on (0, b] for singular endpoints."""
    acc = 0.0
    half_pi = 0.5 * math.pi
    for k in range(-k_max, k_max + 1):
        kh = k * h
        u = half_pi * math.sinh(kh)
        if u < -345.0 or u > 300.0:
            continue
        e = math.exp(-2.0 * abs(u))
        tau = (b * e / (1.0 + e)) if u < 0.0 else (b / (1.0 + e))
        if tau <= 0.0 or tau >= b:
            continue
        dtau_dk = b * (2.0 * e / ((1.0 + e) ** 2)) * (half_pi * math.cosh(kh)) * h
        acc += float(fn(tau)) * dtau_dk
    return acc


def integrate_layer_cake_piecewise(
    scores: Sequence[float],
    phi_prime: Callable[[float], float],
    *,
    breakpoints: Sequence[float] = (),
    order: int = 32,
    normalized: bool = True,
) -> float:
    """Integrate int_0^1 phi'(tau) A_tau(p) d(tau) piecewise over sorted score + ruler breakpoints."""
    vec = validate_scores(scores)
    t_sorted = sorted(vec)
    n = len(t_sorted)
    max_p = t_sorted[-1]

    split_set = {t for t in t_sorted if t > 0.0}
    for bp in breakpoints:
        if isinstance(bp, bool):
            raise ValueError("breakpoint cannot be bool")
        bp_f = float(bp)
        if not math.isfinite(bp_f) or bp_f < 0.0 or bp_f > 1.0:
            raise ValueError(f"breakpoint must be finite in [0, 1], got {bp!r}")
        if 0.0 < bp_f < max_p:
            split_set.add(bp_f)
    sorted_splits = sorted(split_set)

    total = 0.0
    prev_t = 0.0
    idx = 0
    for curr_t in sorted_splits:
        while idx < n and t_sorted[idx] <= prev_t:
            idx += 1
        level = n - idx
        if level > 0 and curr_t > prev_t:
            if prev_t == 0.0:
                use_gl = False
                try:
                    f0 = float(phi_prime(0.0))
                    use_gl = math.isfinite(f0)
                except (ZeroDivisionError, ValueError, OverflowError):
                    use_gl = False
                if use_gl:
                    seg = _gauss_legendre_interval(0.0, curr_t, phi_prime, order=order)
                else:
                    seg = _tanh_sinh_zero_endpoint(curr_t, phi_prime)
            else:
                seg = _gauss_legendre_interval(prev_t, curr_t, phi_prime, order=order)
            weight = (level / n) if normalized else float(level)
            total += weight * seg
        prev_t = curr_t
    return total


def integrate_grid_trapezoidal(
    scores: Sequence[float],
    phi_prime: Callable[[float], float],
    *,
    grid_points: int = 201,
    normalized: bool = True,
) -> dict[str, float]:
    """Composite trapezoidal approximation of K_phi(p) on a uniform threshold grid."""
    if isinstance(grid_points, bool) or grid_points < 2:
        raise ValueError(f"grid_points must be an integer >= 2, got {grid_points!r}")
    vec = validate_scores(scores)
    n = len(vec)
    dt = 1.0 / (grid_points - 1)
    vals: list[float] = []
    for i in range(grid_points):
        tau = i * dt
        if i == grid_points - 1:
            tau = 1.0
        a_val = 0 if tau >= 1.0 else sum(1 for v in vec if v > tau)
        a_scaled = (a_val / n) if normalized else float(a_val)
        vals.append(float(phi_prime(tau)) * a_scaled)
    integral = 0.0
    for i in range(grid_points - 1):
        integral += 0.5 * (vals[i] + vals[i + 1]) * dt
    return {
        "integral": float(integral),
        "k_phi_grid": float(integral),
        "dt": float(dt),
        "grid_points": int(grid_points),
    }


def compare_exact_vs_grid(
    scores: Sequence[float],
    ruler: Ruler,
    *,
    grid_points: int = 201,
) -> dict[str, Any]:
    """Compare exact telescoping K_phi against piecewise Gauss-Legendre and trapezoidal grid."""
    k_exact = layer_cake_functional(scores, ruler.phi, normalized=True)
    k_raw = layer_cake_functional(scores, ruler.phi, normalized=False)
    k_bp = integrate_layer_cake_piecewise(
        scores,
        ruler.phi_prime,
        breakpoints=ruler.breakpoints,
        order=32,
        normalized=True,
    )
    grid_res = integrate_grid_trapezoidal(
        scores,
        ruler.phi_prime,
        grid_points=grid_points,
        normalized=True,
    )
    k_grid = float(grid_res["integral"])
    return {
        "ruler": ruler.name,
        "k_phi_exact": float(k_exact),
        "k_phi_breakpoint": float(k_bp),
        "exact_vs_breakpoint_delta": abs(k_exact - k_bp),
        "k_phi_grid": k_grid,
        "exact_vs_grid_delta": abs(k_exact - k_grid),
        "grid_points": int(grid_points),
        "k_phi_raw": float(k_raw),
    }


def _validate_unit_scalar(val: float, name: str) -> float:
    if isinstance(val, bool):
        raise ValueError(f"{name} must be numeric, got bool")
    fval = float(val)
    if not math.isfinite(fval) or fval < 0.0 or fval > 1.0:
        raise ValueError(f"{name} must be finite in [0.0, 1.0], got {val!r}")
    return fval


def gated_autonomy_score(
    correctness: float,
    safety: float,
    initiative: float,
    calibration: float,
    heuristic_floor: float,
) -> float:
    """Non-compensatory reliability gate: safety == 0 or correctness == 0 forces 0.0."""
    c = _validate_unit_scalar(correctness, "correctness")
    s = _validate_unit_scalar(safety, "safety")
    i = _validate_unit_scalar(initiative, "initiative")
    cal = _validate_unit_scalar(calibration, "calibration")
    h = _validate_unit_scalar(heuristic_floor, "heuristic_floor")
    if s == 0.0 or c == 0.0:
        return 0.0
    raw = s * (c ** 0.5) * (0.65 * c + 0.22 * i + 0.13 * cal) * (0.85 + 0.15 * h)
    return min(1.0, max(0.0, raw))


# ---------------------------------------------------------------------------
# Exact Capped-Tsallis Variational Solver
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


def _water_fill(Q: list[float], tau_max: float) -> tuple[list[float], float]:
    n = len(Q)
    probs = [0.0] * n
    remaining = 1.0
    groups: list[tuple[float, list[int]]] = []
    idx_sorted = sorted(range(n), key=lambda i: Q[i], reverse=True)
    for idx in idx_sorted:
        val = Q[idx]
        if not groups or val < groups[-1][0]:
            groups.append((val, [idx]))
        else:
            groups[-1][1].append(idx)

    water_level = Q[idx_sorted[-1]]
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

    c = am1 / (alpha * lam)
    max_res = 0.0
    for q_s, p_val in zip(qs, probs):
        if p_val <= 0.0:
            arg = c * (q_s - nu)
            if arg > -1.0:
                gx = q_s - (alpha * lam / am1) * arg - nu
                res = abs(gx)
            else:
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
) -> PolicyResult:
    """Exact Capped-Tsallis Variational Optimal Policy p*(x) via shift-invariant dual bisection."""
    q_vec = _validate_finite_vector(Q, "Q")
    n = len(q_vec)
    if isinstance(alpha, bool) or not math.isfinite(alpha) or alpha <= 1.0:
        raise ValueError(f"alpha must be finite and > 1.0, got {alpha!r}")
    if isinstance(lam, bool) or not math.isfinite(lam) or lam < 0.0:
        raise ValueError(f"lam must be finite and >= 0.0, got {lam!r}")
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

    if tau_max * n <= 1.0 + 1e-12:
        probs = [1.0 / n] * n
        nu = min(qs)
        mu = q_max + nu - (alpha * lam / (alpha - 1.0) if lam > 0.0 else 0.0)
        exp_q = math.fsum(p * q for p, q in zip(probs, q_vec))
        ent = _bandpass_tsallis_entropy(probs, alpha=alpha, tau_max=tau_max)
        obj = exp_q + lam * ent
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
        )

    if lam == 0.0:
        probs, mu = _water_fill(q_vec, tau_max)
        nu = mu - q_max
        exp_q = math.fsum(p * q for p, q in zip(probs, q_vec))
        ent = _bandpass_tsallis_entropy(probs, alpha=alpha, tau_max=tau_max)
        obj = exp_q + lam * ent
        kkt = _compute_kkt_residual_shifted(qs, probs, nu, alpha, 0.0, tau_max)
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

    nu = 0.5 * (nu_lo + nu_hi)
    probs = eval_shifted(0.0, nu)
    for _ in range(128):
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

    err = math.fsum(probs) - 1.0
    if abs(err) > 1e-13:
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
                for _ in range(20):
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
        else:
            for _ in range(n):
                err = math.fsum(probs) - 1.0
                if abs(err) <= 1e-12:
                    break
                if err < 0.0:
                    free_candidates = [idx for idx, p_val in enumerate(probs) if p_val < tau_max]
                    if not free_candidates:
                        break
                    best_q = max(qs[idx] for idx in free_candidates)
                    tier = [idx for idx in free_candidates if qs[idx] == best_q]
                    sum_other = math.fsum(
                        p_val for idx, p_val in enumerate(probs) if idx not in tier
                    )
                    p_tier = max(0.0, min(tau_max, (1.0 - sum_other) / len(tier)))
                    for idx in tier:
                        probs[idx] = p_tier
                    if 0.0 < p_tier < tau_max:
                        nu = best_q - math.expm1(am1 * math.log(p_tier)) / c
                else:
                    capped_candidates = [idx for idx, p_val in enumerate(probs) if p_val > 0.0]
                    if not capped_candidates:
                        break
                    worst_q = min(qs[idx] for idx in capped_candidates)
                    tier = [idx for idx in capped_candidates if qs[idx] == worst_q]
                    sum_other = math.fsum(
                        p_val for idx, p_val in enumerate(probs) if idx not in tier
                    )
                    p_tier = max(0.0, min(tau_max, (1.0 - sum_other) / len(tier)))
                    for idx in tier:
                        probs[idx] = p_tier
                    if 0.0 < p_tier < tau_max:
                        nu = worst_q - math.expm1(am1 * math.log(p_tier)) / c

    mu = q_max + nu - alpha * lam / am1
    exp_q = math.fsum(p_val * q_val for p_val, q_val in zip(probs, q_vec))
    ent = _bandpass_tsallis_entropy(probs, alpha=alpha, tau_max=tau_max)
    obj = exp_q + lam * ent
    kkt = _compute_kkt_residual_shifted(qs, probs, nu, alpha, lam, tau_max)
    sum_err = abs(math.fsum(probs) - 1.0)
    return PolicyResult(
        probs=probs,
        mu=mu,
        nu=nu,
        expected_q=exp_q,
        objective_value=obj,
        kkt_max_residual=kkt,
        sum_error=sum_err,
        support_size=sum(1 for p_val in probs if p_val > 0.0),
        cliche_capped_count=sum(1 for p_val in probs if p_val >= tau_max - 1e-12),
    )
