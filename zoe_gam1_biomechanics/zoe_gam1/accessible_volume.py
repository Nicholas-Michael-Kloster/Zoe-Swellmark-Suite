"""Universal Accessible Volume A_tau(p), exact layer-cake integral, and normalized K_phi(p)."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable, Literal, Optional, Sequence


LensName = Literal["uniform", "early", "late", "luxury", "bandpass"]
SafetyMode = Literal["safety_gated", "pure_linear"]

DEFAULT_TAU_GRID: tuple[float, ...] = tuple(round(i * 0.02, 2) for i in range(51))
QUADRATURE_SUBINTERVALS: tuple[tuple[float, float], ...] = (
    (0.0, 0.50),
    (0.50, 0.55),
    (0.55, 0.85),
    (0.85, 1.0),
)


def ensure_finite(value: float, name: str = "value") -> float:
    """Convert numeric input to float and reject NaN/Inf with ValueError."""
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a real finite number, got bool")
    try:
        numeric = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a real finite number, got {value!r}") from exc
    if not math.isfinite(numeric):
        raise ValueError(f"{name} must be finite (got {numeric!r})")
    return numeric


def ensure_optional_finite(value: Optional[float], name: str = "value") -> Optional[float]:
    """Validate optional float input, returning None if absent and rejecting NaN/Inf."""
    if value is None:
        return None
    return ensure_finite(value, name=name)


def clamp01(value: float) -> float:
    """Clamp finite float to [0.0, 1.0]; reject NaN/Inf with ValueError."""
    numeric = ensure_finite(value, name="score")
    if numeric <= 0.0:
        return 0.0
    if numeric >= 1.0:
        return 1.0
    return numeric


def accessible_volume(scores: Sequence[float], tau: float) -> int:
    """Strict superlevel-set cardinality A_tau(p) = |{x in X : p(x) > tau}|."""
    threshold = ensure_finite(tau, name="tau")
    return sum(1 for px in scores if clamp01(px) > threshold)


def normalized_accessible_volume(scores: Sequence[float], tau: float) -> float:
    """Normalized survival proportion A_tilde_tau(p) = A_tau(p) / |X| in [0.0, 1.0]."""
    threshold = ensure_finite(tau, name="tau")
    if not scores:
        return 0.0
    return accessible_volume(scores, threshold) / float(len(scores))


def exact_staircase_integral(scores: Sequence[float]) -> float:
    """Compute int_0^1 A_tilde_tau(p) d_tau exactly from jump discontinuities.

    By the layer-cake representation on p: X -> [0, 1], this equals mean(p).
    """
    if not scores:
        return 0.0
    jumps = sorted(clamp01(v) for v in scores)
    n = len(jumps)
    area = 0.0
    prev_tau = 0.0
    for idx, tau_jump in enumerate(jumps):
        if tau_jump > prev_tau:
            surviving_fraction = (n - idx) / float(n)
            area += (tau_jump - prev_tau) * surviving_fraction
            prev_tau = tau_jump
    return area


def survival_curve_points(
    scores: Sequence[float],
    taus: Sequence[float] | None = None,
) -> list[tuple[float, float]]:
    """Evaluate step-curve coordinates (tau, A_tilde_tau(p)) across [0.0, 1.0]."""
    grid = DEFAULT_TAU_GRID if taus is None else taus
    validated = [clamp01(s) for s in scores]
    return [(ensure_finite(t, name="tau"), normalized_accessible_volume(validated, t)) for t in grid]


@dataclass(frozen=True)
class PhiLens:
    """Strictly normalized monotonic lens phi: [0, 1] -> [0, 1] with phi(0)=0, phi(1)=1."""

    name: str
    description: str
    _phi_impl: Callable[[float], float]
    _phi_prime_impl: Callable[[float], float]

    def phi(self, tau: float) -> float:
        t = clamp01(tau)
        return float(self._phi_impl(t))

    def phi_prime(self, tau: float) -> float:
        t = ensure_finite(tau, name="tau")
        if t < 0.0 or t > 1.0:
            return 0.0
        return float(self._phi_prime_impl(t))


def _gaussian_cdf(x: float, mu: float, sigma: float) -> float:
    return 0.5 * (1.0 + math.erf((x - mu) / (sigma * math.sqrt(2.0))))


def _make_gaussian_lens(name: str, description: str, mu: float, sigma: float) -> PhiLens:
    f0 = _gaussian_cdf(0.0, mu, sigma)
    f1 = _gaussian_cdf(1.0, mu, sigma)
    denom = f1 - f0
    inv_sqrt_2pi_sigma = 1.0 / (sigma * math.sqrt(2.0 * math.pi) * denom)

    def _phi(t: float) -> float:
        if t <= 0.0:
            return 0.0
        if t >= 1.0:
            return 1.0
        return clamp01((_gaussian_cdf(t, mu, sigma) - f0) / denom)

    def _phi_prime(t: float) -> float:
        if t < 0.0 or t > 1.0:
            return 0.0
        z = (t - mu) / sigma
        return math.exp(-0.5 * z * z) * inv_sqrt_2pi_sigma

    return PhiLens(
        name=name,
        description=description,
        _phi_impl=_phi,
        _phi_prime_impl=_phi_prime,
    )


def _uniform_phi(t: float) -> float:
    return clamp01(t)


def _uniform_phi_prime(t: float) -> float:
    return 1.0 if 0.0 <= t <= 1.0 else 0.0


def _luxury_phi(t: float) -> float:
    if t <= 0.50:
        return 0.0
    if t >= 1.0:
        return 1.0
    return ((t - 0.50) / 0.50) ** 2.75


def _luxury_phi_prime(t: float) -> float:
    if t <= 0.50 or t > 1.0:
        return 0.0
    return 2.75 * (((t - 0.50) / 0.50) ** 1.75) / 0.50


def _bandpass_phi(t: float) -> float:
    if t <= 0.55:
        return 0.0
    if t >= 0.85:
        return 1.0
    u = (t - 0.55) / 0.30
    return u * u * (3.0 - 2.0 * u)


def _bandpass_phi_prime(t: float) -> float:
    if t <= 0.55 or t >= 0.85:
        return 0.0
    u = (t - 0.55) / 0.30
    return 6.0 * u * (1.0 - u) / 0.30


_LENS_REGISTRY: dict[str, PhiLens] = {
    "uniform": PhiLens(
        name="uniform",
        description="Uniform linear lens phi(tau) = tau (recovers mean(p)).",
        _phi_impl=_uniform_phi,
        _phi_prime_impl=_uniform_phi_prime,
    ),
    "early": _make_gaussian_lens(
        name="early",
        description="Normalized Gaussian-bump rehab lens centered at tau=0.70 (sigma=0.10).",
        mu=0.70,
        sigma=0.10,
    ),
    "late": _make_gaussian_lens(
        name="late",
        description="Normalized Gaussian-bump rehab lens centered at tau=0.85 (sigma=0.10).",
        mu=0.85,
        sigma=0.10,
    ),
    "luxury": PhiLens(
        name="luxury",
        description="Hinged convex luxury lens above tau=0.50 with exponent k=2.75.",
        _phi_impl=_luxury_phi,
        _phi_prime_impl=_luxury_phi_prime,
    ),
    "bandpass": PhiLens(
        name="bandpass",
        description="Smoothstep bandpass ramp on [0.55, 0.85].",
        _phi_impl=_bandpass_phi,
        _phi_prime_impl=_bandpass_phi_prime,
    ),
}


def get_phi_lens(name: str) -> PhiLens:
    """Return a registered strictly normalized PhiLens by name."""
    if name not in _LENS_REGISTRY:
        valid = ", ".join(sorted(_LENS_REGISTRY))
        raise ValueError(f"Unknown phi lens {name!r}; expected one of: {valid}")
    return _LENS_REGISTRY[name]


def _resolve_lens(lens: str | PhiLens) -> PhiLens:
    if isinstance(lens, PhiLens):
        return lens
    return get_phi_lens(lens)


def compute_k_phi(scores: Sequence[float], lens: str | PhiLens = "late") -> float:
    """Compute K_phi(p) = (1 / |X|) * sum_{x in X} phi(clamp01(p(x)))."""
    phi_lens = _resolve_lens(lens)
    if not scores:
        return 0.0
    total = sum(phi_lens.phi(clamp01(px)) for px in scores)
    return total / float(len(scores))


def exact_stieltjes_k_phi(scores: Sequence[float], lens: str | PhiLens = "late") -> float:
    """Compute int_0^1 phi'(tau) A_tilde_tau(p) d_tau from jump discontinuities."""
    phi_lens = _resolve_lens(lens)
    if not scores:
        return 0.0
    jumps = sorted(clamp01(v) for v in scores)
    n = len(jumps)
    integral = 0.0
    prev_tau = 0.0
    prev_phi = phi_lens.phi(0.0)
    for idx, tau_jump in enumerate(jumps):
        if tau_jump > prev_tau:
            surviving_fraction = (n - idx) / float(n)
            curr_phi = phi_lens.phi(tau_jump)
            integral += (curr_phi - prev_phi) * surviving_fraction
            prev_tau = tau_jump
            prev_phi = curr_phi
    return integral


def _gauss_legendre_nodes_weights(order: int = 24) -> tuple[list[float], list[float]]:
    """Compute Gauss-Legendre quadrature nodes and weights on [-1, 1] via Newton-Raphson."""
    nodes: list[float] = [0.0] * order
    weights: list[float] = [0.0] * order
    m = (order + 1) // 2
    for i in range(m):
        z = math.cos(math.pi * (i + 0.75) / (order + 0.5))
        for _ in range(30):
            p1 = 1.0
            p2 = 0.0
            for j in range(1, order + 1):
                p3 = p2
                p2 = p1
                p1 = ((2.0 * j - 1.0) * z * p2 - (j - 1.0) * p3) / j
            pp = order * (z * p1 - p2) / (z * z - 1.0)
            z_next = z - p1 / pp
            if abs(z_next - z) < 1e-16:
                z = z_next
                break
            z = z_next
        nodes[i] = -z
        nodes[order - 1 - i] = z
        w = 2.0 / ((1.0 - z * z) * pp * pp)
        weights[i] = w
        weights[order - 1 - i] = w
    return nodes, weights


_GL_NODES, _GL_WEIGHTS = _gauss_legendre_nodes_weights(24)


def verify_lens_normalization(lens: str | PhiLens, tol: float = 1e-12) -> dict[str, float]:
    """Verify phi(0)=0, phi(1)=1 (< tol), monotonicity, and piecewise quadrature of phi'."""
    phi_lens = _resolve_lens(lens)
    phi_0 = phi_lens.phi(0.0)
    phi_1 = phi_lens.phi(1.0)
    phi_0_err = abs(phi_0 - 0.0)
    phi_1_err = abs(phi_1 - 1.0)
    if phi_0_err >= tol:
        raise ValueError(f"Lens {phi_lens.name!r} failed phi(0)=0: err={phi_0_err}")
    if phi_1_err >= tol:
        raise ValueError(f"Lens {phi_lens.name!r} failed phi(1)=1: err={phi_1_err}")

    if phi_lens.phi_prime(-0.01) != 0.0 or phi_lens.phi_prime(1.01) != 0.0:
        raise ValueError(f"Lens {phi_lens.name!r} has non-zero phi_prime outside [0, 1]")

    prev_val = -1.0
    n_grid = 1000
    for idx in range(n_grid + 1):
        tau = idx / float(n_grid)
        val = phi_lens.phi(tau)
        if val + 1e-15 < prev_val:
            raise ValueError(f"Lens {phi_lens.name!r} is non-monotonic at tau={tau}")
        if phi_lens.phi_prime(tau) < -1e-15:
            raise ValueError(f"Lens {phi_lens.name!r} has negative derivative at tau={tau}")
        prev_val = val

    quad_integral = 0.0
    for a, b in QUADRATURE_SUBINTERVALS:
        half = 0.5 * (b - a)
        mid = 0.5 * (a + b)
        sub_integral = 0.0
        for node, weight in zip(_GL_NODES, _GL_WEIGHTS):
            tau = mid + half * node
            sub_integral += weight * phi_lens.phi_prime(tau)
        quad_integral += half * sub_integral

    quad_err = abs(quad_integral - 1.0)
    if quad_err >= 1e-8:
        raise ValueError(
            f"Lens {phi_lens.name!r} quadrature integral of phi' deviated from 1.0: err={quad_err}"
        )

    return {
        "phi_0": phi_0,
        "phi_1": phi_1,
        "phi_0_err": phi_0_err,
        "phi_1_err": phi_1_err,
        "quadrature_int_phi_prime": quad_integral,
        "quadrature_err": quad_err,
        "monotonic": 1.0,
    }


def validate_weight_vector(weights: Sequence[float], context: str = "weights") -> float:
    """Validate non-negative finite weights summing to 1.0 within 1e-9."""
    total = 0.0
    for idx, w in enumerate(weights):
        val = ensure_finite(w, name=f"{context}[{idx}]")
        if val < 0.0:
            raise ValueError(f"{context}[{idx}] must be >= 0.0, got {val}")
        total += val
    if abs(total - 1.0) >= 1e-9:
        raise ValueError(f"{context} must sum to 1.0 within 1e-9, got {total}")
    return total


def compute_step_symmetry(
    step_len_paretic_m: Optional[float],
    step_len_nonparetic_m: Optional[float],
    eps: float = 1e-6,
) -> Optional[float]:
    """Compute 1 - |L_p - L_np| / (L_p + L_np + eps) in [0, 1]."""
    if step_len_paretic_m is None or step_len_nonparetic_m is None:
        return None
    lp = max(0.0, ensure_finite(step_len_paretic_m, name="step_len_paretic_m"))
    lnp = max(0.0, ensure_finite(step_len_nonparetic_m, name="step_len_nonparetic_m"))
    return clamp01(1.0 - abs(lp - lnp) / (lp + lnp + eps))


def compute_comfort_pain_score(
    comfort_rating: Optional[float],
    pain_rating: Optional[float],
) -> Optional[float]:
    """Combine optional comfort and pain ratings into [0, 1]."""
    if comfort_rating is not None and pain_rating is not None:
        comfort_s = clamp01(comfort_rating)
        pain_s = clamp01(1.0 - clamp01(pain_rating))
        return 0.5 * comfort_s + 0.5 * pain_s
    if comfort_rating is not None:
        return clamp01(comfort_rating)
    if pain_rating is not None:
        return clamp01(1.0 - clamp01(pain_rating))
    return None


def weighted_component_mean(
    items: Sequence[tuple[str, Optional[float], float]],
) -> tuple[float, float]:
    """Renormalized weighted mean over non-None component scores."""
    num = sum(val * w for _, val, w in items if val is not None)
    den = sum(w for _, val, w in items if val is not None)
    return (num / den if den > 0.0 else 0.0), den


def apply_safety_gate(
    *,
    safety_mode: SafetyMode,
    instability_penalty_factor: float,
    torque_saturation_gate: float,
    joint_safety_violation: bool,
    stability_intervention: bool,
    torque_saturated: bool,
    load_safety_score: Optional[float],
    pain_rating: Optional[float],
) -> float:
    """Apply universal non-compensatory safety gate across all four device modalities."""
    if safety_mode == "pure_linear":
        return 1.0
    if safety_mode != "safety_gated":
        raise ValueError(f"Invalid safety_mode {safety_mode!r}")

    gate = 1.0
    if stability_intervention or joint_safety_violation:
        gate *= ensure_finite(instability_penalty_factor, name="instability_penalty_factor")
    if torque_saturated:
        gate *= ensure_finite(torque_saturation_gate, name="torque_saturation_gate")
    if load_safety_score is not None and load_safety_score < 0.50:
        gate *= clamp01(load_safety_score) / 0.50
    if pain_rating is not None:
        pain_val = clamp01(pain_rating)
        if pain_val > 0.60:
            gate *= max(0.0, (1.0 - pain_val) / 0.40)
    return max(0.0, gate)
