"""Strictly normalized distortion lenses phi'(tau) on [0, 1] with exact ||phi'||_inf."""

from __future__ import annotations

import math
from typing import Any

from .types import LENS_ORDER, LensSpec


def _validate_real(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite real number, got {value!r}")
    fval = float(value)
    if not math.isfinite(fval):
        raise ValueError(f"{name} must be finite, got {value!r}")
    return fval


def _validate_tau(tau: Any) -> float:
    t = _validate_real(tau, "tau")
    if t < 0.0 or t > 1.0:
        raise ValueError(f"tau must lie in [0.0, 1.0], got {tau!r}")
    return t


def uniform_lens() -> LensSpec:
    """Uniform baseline lens: phi(tau) = tau, phi'(tau) = 1.0."""

    def phi(tau: float) -> float:
        return _validate_tau(tau)

    def phi_prime(tau: float) -> float:
        _validate_tau(tau)
        return 1.0

    return LensSpec(
        name="uniform",
        label="Uniform",
        description="Uniform linear weighting across all thresholds tau in [0, 1].",
        breakpoints=(),
        lip_inf=1.0,
        is_convex=True,
        is_strictly_convex=False,
        params={},
        phi=phi,
        phi_prime=phi_prime,
        formula="phi(tau) = tau; phi'(tau) = 1.0",
    )


def _hinged_lens(
    *,
    name: str,
    label: str,
    description: str,
    w0: float,
    tau0: float,
    k: float,
) -> LensSpec:
    w0_f = _validate_real(w0, "w0")
    tau0_f = _validate_real(tau0, "tau0")
    k_f = _validate_real(k, "k")
    if not (0.0 <= w0_f < 1.0):
        raise ValueError(f"w0 must satisfy 0.0 <= w0 < 1.0, got {w0_f}")
    if not (0.0 <= tau0_f < 1.0):
        raise ValueError(f"tau0 must satisfy 0.0 <= tau0 < 1.0, got {tau0_f}")
    if k_f < 1.0:
        raise ValueError(f"k must satisfy k >= 1.0, got {k_f}")

    span = 1.0 - tau0_f
    scale = k_f * (1.0 - w0_f) / span
    lip_inf = w0_f + scale

    def phi(tau: float) -> float:
        t = _validate_tau(tau)
        if t == 0.0:
            return 0.0
        if t == 1.0:
            return 1.0
        if t <= tau0_f:
            return w0_f * t
        u = (t - tau0_f) / span
        return w0_f * t + (1.0 - w0_f) * (u ** k_f)

    def phi_prime(tau: float) -> float:
        t = _validate_tau(tau)
        if t < tau0_f:
            return w0_f
        if t == tau0_f:
            return w0_f + scale if k_f == 1.0 else w0_f
        u = (t - tau0_f) / span
        return w0_f + scale * (u ** (k_f - 1.0))

    return LensSpec(
        name=name,
        label=label,
        description=description,
        breakpoints=(tau0_f,),
        lip_inf=lip_inf,
        is_convex=True,
        is_strictly_convex=(w0_f == 0.0 and k_f > 1.0 and tau0_f == 0.0),
        params={"w0": w0_f, "tau0": tau0_f, "k": k_f},
        phi=phi,
        phi_prime=phi_prime,
        formula=(
            f"phi(tau) = {w0_f}*tau + {1.0 - w0_f}*max(0, (tau - {tau0_f})/{span})^{k_f}"
        ),
    )


def luxury_lens(*, w0: float = 0.10, tau0: float = 0.50, k: float = 3.0) -> LensSpec:
    """Hinged Luxury lens concentrating slope above tau0=0.50 with floor w0=0.10."""
    return _hinged_lens(
        name="luxury",
        label="Luxury",
        description="Hinged high-bar lens emphasizing mastery above tau0=0.50.",
        w0=w0,
        tau0=tau0,
        k=k,
    )


def ultra_premium_lens(*, w0: float = 0.05, tau0: float = 0.80, k: float = 3.0) -> LensSpec:
    """Ultra-Premium lens with concentrated spike for tau >= 0.80."""
    return _hinged_lens(
        name="ultra_premium",
        label="Ultra-Premium",
        description="Concentrated tail-excellence lens focused on tau >= 0.80.",
        w0=w0,
        tau0=tau0,
        k=k,
    )


def disappointment_bump_lens(*, mu: float = 0.70, sigma: float = 0.08) -> LensSpec:
    """Normalized Gaussian bump lens centered around mu=0.70 with width sigma=0.08."""
    mu_f = _validate_real(mu, "mu")
    sigma_f = _validate_real(sigma, "sigma")
    if not (0.0 <= mu_f <= 1.0):
        raise ValueError(f"mu must satisfy 0.0 <= mu <= 1.0, got {mu_f}")
    if sigma_f <= 0.0:
        raise ValueError(f"sigma must satisfy sigma > 0.0, got {sigma_f}")

    inv_s_sqrt2 = 1.0 / (sigma_f * math.sqrt(2.0))
    z0 = -mu_f * inv_s_sqrt2
    z1 = (1.0 - mu_f) * inv_s_sqrt2
    erf0 = math.erf(z0)
    erf1 = math.erf(z1)
    denom = erf1 - erf0
    if not math.isfinite(denom) or denom <= 0.0:
        raise ValueError(
            f"disappointment_bump numerical normalization collapsed for mu={mu_f}, sigma={sigma_f}"
        )
    norm_const = sigma_f * math.sqrt(math.pi / 2.0) * denom

    def phi(tau: float) -> float:
        t = _validate_tau(tau)
        if t == 0.0:
            return 0.0
        if t == 1.0:
            return 1.0
        val = (math.erf((t - mu_f) * inv_s_sqrt2) - erf0) / denom
        return max(0.0, min(1.0, val))

    def phi_prime(tau: float) -> float:
        t = _validate_tau(tau)
        z = (t - mu_f) / sigma_f
        return math.exp(-0.5 * z * z) / norm_const

    lip_inf = max(phi_prime(0.0), phi_prime(1.0), phi_prime(mu_f))

    return LensSpec(
        name="disappointment_bump",
        label="Disappointment Bump",
        description="Normalized Gaussian bump highlighting mid-high disappointment cliffs near tau=0.70.",
        breakpoints=(),
        lip_inf=lip_inf,
        is_convex=False,
        is_strictly_convex=False,
        params={"mu": mu_f, "sigma": sigma_f},
        phi=phi,
        phi_prime=phi_prime,
        formula=f"phi'(tau) proportional to exp(-0.5*((tau - {mu_f})/{sigma_f})^2) normalized on [0, 1]",
    )


def curriculum_stability_lens(*, lambda_t: float = 4.0) -> LensSpec:
    """Exponential curriculum-stability lens: phi'(tau; t) proportional to exp(lambda_t * tau)."""
    lam = _validate_real(lambda_t, "lambda_t")
    if lam < 0.0:
        raise ValueError(f"lambda_t must satisfy lambda_t >= 0.0, got {lam}")

    if lam == 0.0:
        def phi_zero(tau: float) -> float:
            return _validate_tau(tau)

        def phi_prime_zero(tau: float) -> float:
            _validate_tau(tau)
            return 1.0

        return LensSpec(
            name="curriculum_stability",
            label="Curriculum Stability",
            description="Exponential tilt phi'(tau) proportional to exp(lambda_t * tau).",
            breakpoints=(),
            lip_inf=1.0,
            is_convex=True,
            is_strictly_convex=False,
            params={"lambda_t": 0.0},
            phi=phi_zero,
            phi_prime=phi_prime_zero,
            formula="phi(tau) = tau; phi'(tau) = 1.0 (lambda_t = 0.0)",
        )

    if lam < 1.0:
        denom = math.expm1(lam)
        lip_inf = lam * math.exp(lam) / denom

        def phi(tau: float) -> float:
            t = _validate_tau(tau)
            if t == 0.0:
                return 0.0
            if t == 1.0:
                return 1.0
            return math.expm1(lam * t) / denom

        def phi_prime(tau: float) -> float:
            t = _validate_tau(tau)
            return lam * math.exp(lam * t) / denom
    else:
        denom = -math.expm1(-lam)
        exp_neg_lam = math.exp(-lam)
        lip_inf = lam / denom

        def phi(tau: float) -> float:
            t = _validate_tau(tau)
            if t == 0.0:
                return 0.0
            if t == 1.0:
                return 1.0
            return (math.exp(lam * (t - 1.0)) - exp_neg_lam) / denom

        def phi_prime(tau: float) -> float:
            t = _validate_tau(tau)
            return lam * math.exp(lam * (t - 1.0)) / denom

    return LensSpec(
        name="curriculum_stability",
        label="Curriculum Stability",
        description="Exponential tilt phi'(tau) proportional to exp(lambda_t * tau) for progressive mastery.",
        breakpoints=(),
        lip_inf=lip_inf,
        is_convex=True,
        is_strictly_convex=True,
        params={"lambda_t": lam},
        phi=phi,
        phi_prime=phi_prime,
        formula=f"phi(tau) = expm1({lam}*tau) / expm1({lam})",
    )


def power_alpha_lens(*, alpha: float = 2.5) -> LensSpec:
    """Strictly convex power lens: phi(tau) = tau^alpha with alpha >= 1.0."""
    a = _validate_real(alpha, "alpha")
    if a < 1.0:
        raise ValueError(f"alpha must satisfy alpha >= 1.0, got {a}")

    def phi(tau: float) -> float:
        t = _validate_tau(tau)
        if t == 0.0:
            return 0.0
        if t == 1.0:
            return 1.0
        return t ** a

    def phi_prime(tau: float) -> float:
        t = _validate_tau(tau)
        if a == 1.0:
            return 1.0
        if t == 0.0:
            return 0.0
        return a * (t ** (a - 1.0))

    return LensSpec(
        name="power_alpha",
        label="Power Alpha",
        description="Power distortion phi(tau) = tau^alpha emphasizing upper-tail reliability.",
        breakpoints=(),
        lip_inf=a,
        is_convex=True,
        is_strictly_convex=(a > 1.0),
        params={"alpha": a},
        phi=phi,
        phi_prime=phi_prime,
        formula=f"phi(tau) = tau^{a}; phi'(tau) = {a} * tau^({a - 1.0})",
    )


def build_lens(name: str, **kwargs: Any) -> LensSpec:
    """Build a canonical lens by name with optional parameters."""
    key = str(name).strip().lower()
    if key == "uniform":
        if kwargs:
            raise ValueError(f"uniform lens does not accept parameters, got {kwargs}")
        return uniform_lens()
    if key == "luxury":
        return luxury_lens(**kwargs)
    if key == "ultra_premium":
        return ultra_premium_lens(**kwargs)
    if key == "disappointment_bump":
        return disappointment_bump_lens(**kwargs)
    if key == "curriculum_stability":
        return curriculum_stability_lens(**kwargs)
    if key == "power_alpha":
        return power_alpha_lens(**kwargs)
    raise ValueError(f"Unknown lens {name!r}; expected one of {LENS_ORDER}")


_DEFAULT_LENSES: dict[str, LensSpec] = {
    "uniform": uniform_lens(),
    "luxury": luxury_lens(),
    "ultra_premium": ultra_premium_lens(),
    "disappointment_bump": disappointment_bump_lens(),
    "curriculum_stability": curriculum_stability_lens(),
    "power_alpha": power_alpha_lens(),
}


def get_lens(lens: LensSpec | str) -> LensSpec:
    """Resolve a LensSpec or canonical lens name."""
    if isinstance(lens, LensSpec):
        return lens
    key = str(lens).strip().lower()
    if key not in _DEFAULT_LENSES:
        raise ValueError(f"Unknown lens {lens!r}; expected one of {LENS_ORDER}")
    return _DEFAULT_LENSES[key]


def get_default_lenses() -> dict[str, LensSpec]:
    """Return an ordered dict mapping canonical lens names to default LensSpec instances."""
    return {name: _DEFAULT_LENSES[name] for name in LENS_ORDER}


def all_lenses() -> list[LensSpec]:
    """Return default LensSpec instances in canonical LENS_ORDER."""
    return [_DEFAULT_LENSES[name] for name in LENS_ORDER]
