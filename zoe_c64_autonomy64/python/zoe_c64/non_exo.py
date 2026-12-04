"""Universal Dock non-exo scorers (Sit-to-Stand, Overground Free Gait, and 0/1/2 Micro-Scorer).

Framed strictly for non-clinical computational research, archival, and educational instrumentation.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .constants import clamp01, quantize_p

STS_PHASE_WEIGHTS: dict[str, dict[str, float]] = {
    "early": {
        "w_time": 0.15,
        "w_trunk": 0.15,
        "w_stab": 0.30,
        "w_arms": 0.15,
        "w_comf": 0.25,
    },
    "late": {
        "w_time": 0.30,
        "w_trunk": 0.20,
        "w_stab": 0.15,
        "w_arms": 0.25,
        "w_comf": 0.10,
    },
}

FREE_GAIT_PHASE_WEIGHTS: dict[str, dict[str, float]] = {
    "early": {
        "w_speed": 0.15,
        "w_sym": 0.25,
        "w_stab": 0.30,
        "w_effort": 0.10,
        "w_comf": 0.20,
    },
    "late": {
        "w_speed": 0.30,
        "w_sym": 0.25,
        "w_stab": 0.20,
        "w_effort": 0.15,
        "w_comf": 0.10,
    },
}

_MICRO_SCORES: dict[int, float] = {
    0: 0.25,
    1: 0.65,
    2: 0.92,
}


@dataclass
class StsInput:
    """Inputs for the Sit-to-Stand (p_sts) Universal Dock scorer."""

    time_to_stand_s: float = 2.0
    t_ref_s: float = 2.0
    peak_trunk_flexion_deg: float = 30.0
    sway_rms: float = 0.15
    arms_use_level: float = 0.0
    comfort_rating: float = 0.85
    pain_rating: float = 0.0
    stability_flag: int = 1
    rehab_phase: str = "early"


@dataclass
class FreeGaitInput:
    """Inputs for the Overground Free Gait without exo (p_free_gait) scorer."""

    speed_m_s: float = 0.85
    target_speed_m_s: float = 1.0
    step_len_paretic_m: float = 0.52
    step_len_nonparetic_m: float = 0.56
    imu_stability_score: float = 0.85
    user_effort_proxy: float = 0.25
    comfort_rating: float = 0.85
    pain_rating: float = 0.0
    stability_flag: int = 1
    rehab_phase: str = "early"


def _normalize_phase(rehab_phase: str) -> str:
    if not isinstance(rehab_phase, str):
        raise ValueError(f"rehab_phase must be a string ('early' or 'late'), got {rehab_phase!r}")
    norm = rehab_phase.strip().lower()
    if norm not in ("early", "late"):
        raise ValueError(f"invalid rehab_phase {rehab_phase!r}; expected 'early' or 'late'")
    return norm


def _compute_safety_pain_gate(stability_flag: int, pain_clamped: float) -> float:
    stab_gate = 1.0 if stability_flag != 0 else 0.0
    if pain_clamped <= 0.40:
        pain_gate = 1.0
    elif pain_clamped >= 0.70:
        pain_gate = 0.0
    else:
        pain_gate = clamp01(1.0 - (pain_clamped - 0.40) / 0.30)
    return stab_gate * pain_gate


def p_sts(x: StsInput | Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Compute Sit-to-Stand Universal Dock autonomy score p_sts and subscores."""
    if x is None:
        inp = StsInput()
    elif isinstance(x, StsInput):
        inp = x
    elif isinstance(x, Mapping):
        inp = StsInput(**dict(x))
    else:
        raise TypeError(f"expected StsInput or Mapping, got {type(x).__name__}")

    phase = _normalize_phase(inp.rehab_phase)
    weights = dict(STS_PHASE_WEIGHTS[phase])

    t_stand = max(0.0, float(inp.time_to_stand_s))
    t_ref = max(1e-6, float(inp.t_ref_s))
    ratio = t_stand / t_ref
    perf_time_score = clamp01(1.0 - max(0.0, ratio - 1.0) / 1.5)

    trunk_control_score = clamp01(1.0 - max(0.0, float(inp.peak_trunk_flexion_deg) - 35.0) / 40.0)

    stab_flag = 1 if int(inp.stability_flag) != 0 else 0
    if stab_flag == 0:
        stability_score = 0.0
    else:
        stability_score = clamp01(1.0 - max(0.0, float(inp.sway_rms)) / 0.60)

    arms_clamped = clamp01(float(inp.arms_use_level))
    if phase == "early":
        arms_use_score = clamp01(1.0 - 0.30 * arms_clamped)
    else:
        arms_use_score = clamp01(1.0 - 0.90 * arms_clamped)

    comfort_clamped = clamp01(float(inp.comfort_rating))
    pain_clamped = clamp01(float(inp.pain_rating))
    comfort_pain = clamp01(0.5 * comfort_clamped + 0.5 * (1.0 - pain_clamped))

    gate = _compute_safety_pain_gate(stab_flag, pain_clamped)

    p_raw = (
        weights["w_time"] * perf_time_score
        + weights["w_trunk"] * trunk_control_score
        + weights["w_stab"] * stability_score
        + weights["w_arms"] * arms_use_score
        + weights["w_comf"] * comfort_pain
    )
    p_val = clamp01(p_raw * gate)
    p8_byte = quantize_p(p_val)

    return {
        "p": p_val,
        "p_raw": p_raw,
        "gate": gate,
        "perf_time_score": perf_time_score,
        "trunk_control_score": trunk_control_score,
        "stability_score": stability_score,
        "arms_use_score": arms_use_score,
        "comfort_pain": comfort_pain,
        "p8_byte": p8_byte,
        "rehab_phase": phase,
        "weights": weights,
    }


def p_free_gait(x: FreeGaitInput | Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Compute Overground Free Gait (without exo) autonomy score p_free_gait and subscores."""
    if x is None:
        inp = FreeGaitInput()
    elif isinstance(x, FreeGaitInput):
        inp = x
    elif isinstance(x, Mapping):
        inp = FreeGaitInput(**dict(x))
    else:
        raise TypeError(f"expected FreeGaitInput or Mapping, got {type(x).__name__}")

    phase = _normalize_phase(inp.rehab_phase)
    weights = dict(FREE_GAIT_PHASE_WEIGHTS[phase])

    speed = max(0.0, float(inp.speed_m_s))
    target_speed = max(1e-6, float(inp.target_speed_m_s))
    speed_score = clamp01(speed / target_speed)

    s_p = max(0.0, float(inp.step_len_paretic_m))
    s_np = max(0.0, float(inp.step_len_nonparetic_m))
    s_max = max(s_p, s_np)
    if s_max <= 0.0:
        symmetry_score = 0.0
    else:
        symmetry_score = clamp01(min(s_p, s_np) / s_max)

    stab_flag = 1 if int(inp.stability_flag) != 0 else 0
    if stab_flag == 0:
        imu_stability = 0.0
    else:
        imu_stability = clamp01(float(inp.imu_stability_score))

    effort_score = clamp01(1.0 - clamp01(float(inp.user_effort_proxy)))

    comfort_clamped = clamp01(float(inp.comfort_rating))
    pain_clamped = clamp01(float(inp.pain_rating))
    comfort_pain = clamp01(0.5 * comfort_clamped + 0.5 * (1.0 - pain_clamped))

    gate = _compute_safety_pain_gate(stab_flag, pain_clamped)

    p_raw = (
        weights["w_speed"] * speed_score
        + weights["w_sym"] * symmetry_score
        + weights["w_stab"] * imu_stability
        + weights["w_effort"] * effort_score
        + weights["w_comf"] * comfort_pain
    )
    p_val = clamp01(p_raw * gate)
    p8_byte = quantize_p(p_val)

    return {
        "p": p_val,
        "p_raw": p_raw,
        "gate": gate,
        "speed_score": speed_score,
        "symmetry_score": symmetry_score,
        "imu_stability": imu_stability,
        "effort_score": effort_score,
        "comfort_pain": comfort_pain,
        "p8_byte": p8_byte,
        "rehab_phase": phase,
        "weights": weights,
    }


def compute_autonomy_transfer(p_assisted: float, p_free: float) -> dict[str, float]:
    """Compare assisted (e.g. KneeExo_V5) vs unassisted (p_free_gait) autonomy transfer."""
    p_a = float(p_assisted)
    p_f = float(p_free)
    return {
        "p_assisted": p_a,
        "p_free": p_f,
        "delta_transfer": p_f - p_a,
        "transfer_ratio": (p_f / p_a) if p_a > 1e-9 else 0.0,
    }


def score_micro_level(level: int) -> float:
    """Map hand-computable 3-level micro-scorer (0/1/2) to canonical float score."""
    if isinstance(level, bool) or not isinstance(level, int):
        raise ValueError(f"micro level must be integer 0, 1, or 2; got {level!r}")
    if level not in _MICRO_SCORES:
        raise ValueError(f"invalid micro level {level}; expected 0, 1, or 2")
    return _MICRO_SCORES[level]


def byte_to_micro_level(b: int) -> int:
    """Map an 8-bit .P8 byte (0..255) to discrete micro level 0, 1, or 2."""
    b_int = int(b)
    if b_int < 0 or b_int > 255:
        raise ValueError(f"byte must be in 0..255, got {b}")
    if b_int < 115:
        return 0
    if b_int < 201:
        return 1
    return 2
