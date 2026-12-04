"""Five strictly normalized layer-cake evaluation rulers for Zoe Swellmark Autonomy Lab."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable

CANONICAL_RULERS: tuple[str, ...] = (
    "uniform",
    "high_end",
    "luxury_high_bar",
    "ultra_high",
    "swellmark_bandpass",
)

RULER_ALIASES: dict[str, str] = {
    "mean": "uniform",
    "luxury": "luxury_high_bar",
}


def _check_finite_float(val: float, name: str) -> float:
    if isinstance(val, bool):
        raise ValueError(f"{name} must be numeric, got bool")
    fval = float(val)
    if not math.isfinite(fval):
        raise ValueError(f"{name} must be finite, got {val!r}")
    return fval


@dataclass(frozen=True)
class Ruler:
    """Strictly normalized layer-cake kernel (phi(0)=0, phi(1)=1, phi'(tau)>=0)."""

    name: str
    label: str
    description: str
    breakpoints: tuple[float, ...]
    phi: Callable[[float], float]
    phi_prime: Callable[[float], float]
    params: dict[str, float]


def _make_uniform_ruler() -> Ruler:
    def phi(tau: float) -> float:
        t = _check_finite_float(tau, "tau")
        if t <= 0.0:
            return 0.0
        if t >= 1.0:
            return 1.0
        return t

    def phi_prime(tau: float) -> float:
        t = _check_finite_float(tau, "tau")
        return 1.0 if 0.0 <= t <= 1.0 else 0.0

    return Ruler(
        name="uniform",
        label="Uniform (Mean)",
        description="Classical arithmetic mean reliability: phi(tau) = tau, phi'(tau) = 1.0.",
        breakpoints=(),
        phi=phi,
        phi_prime=phi_prime,
        params={},
    )


def _make_high_end_ruler(*, base_weight: float = 0.20, power: float = 3.0) -> Ruler:
    bw = _check_finite_float(base_weight, "base_weight")
    pw = _check_finite_float(power, "power")
    if not (0.0 <= bw < 1.0):
        raise ValueError(f"base_weight must satisfy 0.0 <= base_weight < 1.0, got {bw!r}")
    if pw < 1.0:
        raise ValueError(f"power must be >= 1.0, got {pw!r}")

    def phi(tau: float) -> float:
        t = _check_finite_float(tau, "tau")
        if t <= 0.0:
            return 0.0
        if t >= 1.0:
            return 1.0
        return bw * t + (1.0 - bw) * (t ** pw)

    def phi_prime(tau: float) -> float:
        t = _check_finite_float(tau, "tau")
        if t < 0.0 or t > 1.0:
            return 0.0
        return bw + (1.0 - bw) * pw * (t ** (pw - 1.0))

    return Ruler(
        name="high_end",
        label="High-End Smooth",
        description=(
            "Smooth high-end reliability kernel: "
            "phi(tau) = base_weight*tau + (1 - base_weight)*tau^power."
        ),
        breakpoints=(),
        phi=phi,
        phi_prime=phi_prime,
        params={"base_weight": bw, "power": pw},
    )


def _make_hinged_power_ruler(
    *,
    name: str,
    label: str,
    description: str,
    base_weight: float,
    hinge: float,
    power: float,
) -> Ruler:
    bw = _check_finite_float(base_weight, "base_weight")
    hg = _check_finite_float(hinge, "hinge")
    pw = _check_finite_float(power, "power")
    if not (0.0 <= bw < 1.0):
        raise ValueError(f"base_weight must satisfy 0.0 <= base_weight < 1.0, got {bw!r}")
    if not (0.0 <= hg < 1.0):
        raise ValueError(f"hinge must satisfy 0.0 <= hinge < 1.0, got {hg!r}")
    if pw < 1.0:
        raise ValueError(f"power must be >= 1.0, got {pw!r}")

    span = 1.0 - hg

    def phi(tau: float) -> float:
        t = _check_finite_float(tau, "tau")
        if t <= 0.0:
            return 0.0
        if t >= 1.0:
            return 1.0
        scaled = max(0.0, (t - hg) / span)
        return bw * t + (1.0 - bw) * (scaled ** pw)

    def phi_prime(tau: float) -> float:
        t = _check_finite_float(tau, "tau")
        if t < 0.0 or t > 1.0:
            return 0.0
        if t <= hg:
            return bw
        scaled = (t - hg) / span
        return bw + ((1.0 - bw) * pw / span) * (scaled ** (pw - 1.0))

    bps = (hg,) if 0.0 < hg < 1.0 else ()
    return Ruler(
        name=name,
        label=label,
        description=description,
        breakpoints=bps,
        phi=phi,
        phi_prime=phi_prime,
        params={"base_weight": bw, "hinge": hg, "power": pw},
    )


def _make_bandpass_ruler(*, tau_min: float = 0.50, tau_max: float = 0.90) -> Ruler:
    tmin = _check_finite_float(tau_min, "tau_min")
    tmax = _check_finite_float(tau_max, "tau_max")
    if not (0.0 <= tmin < tmax <= 1.0):
        raise ValueError(f"Require 0.0 <= tau_min < tau_max <= 1.0, got ({tmin!r}, {tmax!r})")

    width = tmax - tmin

    def phi(tau: float) -> float:
        t = _check_finite_float(tau, "tau")
        if t <= 0.0:
            return 0.0
        if t >= 1.0:
            return 1.0
        return max(0.0, min(t, tmax) - tmin) / width

    def phi_prime(tau: float) -> float:
        t = _check_finite_float(tau, "tau")
        return (1.0 / width) if (tmin <= t < tmax) else 0.0

    bps = tuple(bp for bp in (tmin, tmax) if 0.0 < bp < 1.0)
    return Ruler(
        name="swellmark_bandpass",
        label="Swellmark Bandpass",
        description=(
            "Mesoscopic bandpass kernel focusing sensitivity inside [tau_min, tau_max]."
        ),
        breakpoints=bps,
        phi=phi,
        phi_prime=phi_prime,
        params={"tau_min": tmin, "tau_max": tmax},
    )


def list_rulers() -> list[str]:
    """Return canonical ruler names in standard display order."""
    return list(CANONICAL_RULERS)


def get_ruler(name: str, **params: float) -> Ruler:
    """Resolve a canonical ruler (or alias) by name with optional parameters."""
    if not isinstance(name, str):
        raise ValueError(f"ruler name must be str, got {type(name).__name__}")
    key = RULER_ALIASES.get(name.strip().lower(), name.strip().lower())
    if key == "uniform":
        if params:
            raise ValueError(f"uniform ruler accepts no parameters, got {sorted(params)}")
        return _make_uniform_ruler()
    if key == "high_end":
        return _make_high_end_ruler(**params)
    if key == "luxury_high_bar":
        defaults = {"base_weight": 0.10, "hinge": 0.50, "power": 3.0}
        defaults.update(params)
        return _make_hinged_power_ruler(
            name="luxury_high_bar",
            label="Luxury High-Bar",
            description=(
                "Hinged high-bar kernel concentrating 95% of weight on tau >= 0.50."
            ),
            **defaults,
        )
    if key == "ultra_high":
        defaults = {"base_weight": 0.05, "hinge": 0.90, "power": 3.0}
        defaults.update(params)
        return _make_hinged_power_ruler(
            name="ultra_high",
            label="Ultra-High Frontier",
            description=(
                "Strict frontier kernel concentrating 95% of weight above hinge tau = 0.90."
            ),
            **defaults,
        )
    if key == "swellmark_bandpass":
        return _make_bandpass_ruler(**params)
    raise ValueError(
        f"Unknown ruler {name!r}; expected one of {list_rulers()} (aliases: {sorted(RULER_ALIASES)})"
    )
