"""Hip-exoskeleton cycle scoring engine (p_hip in [0, 1])."""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Optional

from zoe_gam1.accessible_volume import (
    SafetyMode,
    apply_safety_gate,
    clamp01,
    compute_comfort_pain_score,
    ensure_finite,
    ensure_optional_finite,
    validate_weight_vector,
    weighted_component_mean,
)


@dataclass(frozen=True)
class HipCycleEpisode:
    """One hip-exoskeleton gait cycle x in X with optional telemetry channels."""

    episode_id: str
    subject: str
    session: str
    controller_version: str
    hip_flexion_deg: Optional[float] = None
    target_hip_flexion_deg: float = 32.0
    step_height_m: Optional[float] = None
    target_step_height_m: float = 0.12
    peak_hip_moment_norm: Optional[float] = None
    joint_safety_violation: bool = False
    pelvic_symmetry_index: Optional[float] = None
    pelvic_obliquity_deg: Optional[float] = None
    user_effort_proxy: Optional[float] = None
    torque_saturated: bool = False
    comfort_rating: Optional[float] = None
    pain_rating: Optional[float] = None
    stability_intervention: bool = False
    week_of_rehab: int = 1


@dataclass(frozen=True)
class HipScoringConfig:
    """Tolerances, target zones, and weights for p_hip(x) in [0, 1]."""

    sigma_hip_flexion_deg: float = 6.0
    sigma_step_height_m: float = 0.03
    safe_hip_moment_max: float = 1.00
    sigma_moment_norm: float = 0.25
    sigma_pelvic_obliquity_deg: float = 4.0
    target_effort: float = 0.45
    sigma_effort: float = 0.22
    torque_saturation_penalty: float = 0.80
    torque_saturation_gate: float = 0.80
    instability_penalty_factor: float = 0.25
    safety_mode: SafetyMode = "safety_gated"

    # Early phase defaults: 0.22 + 0.20 + 0.20 + 0.13 + 0.25 = 1.00
    w_hip_tracking: float = 0.22
    w_load_safety: float = 0.20
    w_pelvic_symmetry: float = 0.20
    w_effort: float = 0.13
    w_comfort_pain: float = 0.25

    def validate_weights(self) -> float:
        return validate_weight_vector(
            [
                self.w_hip_tracking,
                self.w_load_safety,
                self.w_pelvic_symmetry,
                self.w_effort,
                self.w_comfort_pain,
            ],
            context="HipScoringConfig.weights",
        )

    @classmethod
    def early_phase(cls, safety_mode: SafetyMode = "safety_gated") -> "HipScoringConfig":
        return cls(
            target_effort=0.45,
            w_hip_tracking=0.22,
            w_load_safety=0.20,
            w_pelvic_symmetry=0.20,
            w_effort=0.13,
            w_comfort_pain=0.25,
            safety_mode=safety_mode,
        )

    @classmethod
    def late_phase(cls, safety_mode: SafetyMode = "safety_gated") -> "HipScoringConfig":
        return cls(
            target_effort=0.60,
            w_hip_tracking=0.26,
            w_load_safety=0.12,
            w_pelvic_symmetry=0.25,
            w_effort=0.22,
            w_comfort_pain=0.15,
            safety_mode=safety_mode,
        )

    @classmethod
    def curriculum_for_week(
        cls,
        week_of_rehab: int,
        safety_mode: SafetyMode = "safety_gated",
    ) -> "HipScoringConfig":
        if week_of_rehab <= 3:
            return cls.early_phase(safety_mode=safety_mode)
        return cls.late_phase(safety_mode=safety_mode)


@dataclass(frozen=True)
class HipScoreBreakdown:
    """Detailed per-cycle decomposition of p_hip(x)."""

    episode_id: str
    p_hip: float
    safety_gate: float
    components: dict[str, float] = field(default_factory=dict)

    @property
    def score(self) -> float:
        return self.p_hip


def score_hip_cycle(
    episode: HipCycleEpisode,
    config: Optional[HipScoringConfig] = None,
) -> HipScoreBreakdown:
    """Map one hip-exoskeleton gait cycle x to p_hip(x) in [0, 1]."""
    cfg = config or HipScoringConfig.early_phase()
    cfg.validate_weights()

    hip_flexion = ensure_optional_finite(episode.hip_flexion_deg, name="hip_flexion_deg")
    target_flexion = ensure_finite(episode.target_hip_flexion_deg, name="target_hip_flexion_deg")
    step_height = ensure_optional_finite(episode.step_height_m, name="step_height_m")
    target_step_height = ensure_finite(episode.target_step_height_m, name="target_step_height_m")
    peak_hip_moment = ensure_optional_finite(episode.peak_hip_moment_norm, name="peak_hip_moment_norm")
    pelvic_sym_idx = ensure_optional_finite(episode.pelvic_symmetry_index, name="pelvic_symmetry_index")
    pelvic_obliq = ensure_optional_finite(episode.pelvic_obliquity_deg, name="pelvic_obliquity_deg")
    user_effort = ensure_optional_finite(episode.user_effort_proxy, name="user_effort_proxy")
    comfort_rating = ensure_optional_finite(episode.comfort_rating, name="comfort_rating")
    pain_rating = ensure_optional_finite(episode.pain_rating, name="pain_rating")

    sigma_flex = max(1e-6, ensure_finite(cfg.sigma_hip_flexion_deg, name="sigma_hip_flexion_deg"))
    sigma_step = max(1e-6, ensure_finite(cfg.sigma_step_height_m, name="sigma_step_height_m"))
    safe_moment = ensure_finite(cfg.safe_hip_moment_max, name="safe_hip_moment_max")
    sigma_moment = max(1e-6, ensure_finite(cfg.sigma_moment_norm, name="sigma_moment_norm"))
    sigma_obliq = max(
        1e-6, ensure_finite(cfg.sigma_pelvic_obliquity_deg, name="sigma_pelvic_obliquity_deg")
    )
    target_effort = ensure_finite(cfg.target_effort, name="target_effort")
    sigma_effort = max(1e-6, ensure_finite(cfg.sigma_effort, name="sigma_effort"))

    # 1. Hip flexion / step height tracking
    tracking_vals: list[float] = []
    if hip_flexion is not None:
        tracking_vals.append(clamp01(math.exp(-abs(hip_flexion - target_flexion) / sigma_flex)))
    if step_height is not None:
        tracking_vals.append(clamp01(math.exp(-abs(step_height - target_step_height) / sigma_step)))
    hip_tracking_score: Optional[float] = (
        sum(tracking_vals) / float(len(tracking_vals)) if tracking_vals else None
    )

    # 2. Hip load safety
    load_safety_score: Optional[float] = None
    if episode.joint_safety_violation:
        load_safety_score = 0.0
    elif peak_hip_moment is not None:
        excess = max(0.0, peak_hip_moment - safe_moment)
        load_safety_score = clamp01(math.exp(-excess / sigma_moment))

    # 3. Pelvic symmetry
    pelvic_symmetry_score: Optional[float] = None
    if pelvic_sym_idx is not None:
        pelvic_symmetry_score = clamp01(pelvic_sym_idx)
    elif pelvic_obliq is not None:
        pelvic_symmetry_score = clamp01(math.exp(-abs(pelvic_obliq) / sigma_obliq))

    # 4. Effort
    effort_score: Optional[float] = None
    if user_effort is not None:
        effort_score = clamp01(math.exp(-abs(clamp01(user_effort) - target_effort) / sigma_effort))

    # 5. Comfort and pain
    comfort_pain_score = compute_comfort_pain_score(comfort_rating, pain_rating)

    pairs: list[tuple[str, Optional[float], float]] = [
        ("hip_tracking_score", hip_tracking_score, cfg.w_hip_tracking),
        ("load_safety_score", load_safety_score, cfg.w_load_safety),
        ("pelvic_symmetry_score", pelvic_symmetry_score, cfg.w_pelvic_symmetry),
        ("effort_score", effort_score, cfg.w_effort),
        ("comfort_pain_score", comfort_pain_score, cfg.w_comfort_pain),
    ]
    linear_blend, total_w = weighted_component_mean(pairs)

    safety_gate = apply_safety_gate(
        safety_mode=cfg.safety_mode,
        instability_penalty_factor=cfg.instability_penalty_factor,
        torque_saturation_gate=cfg.torque_saturation_gate,
        joint_safety_violation=episode.joint_safety_violation,
        stability_intervention=episode.stability_intervention,
        torque_saturated=episode.torque_saturated,
        load_safety_score=load_safety_score,
        pain_rating=pain_rating,
    )

    p_hip = clamp01(linear_blend * safety_gate) if total_w > 0.0 else 0.0
    comp_dict = {name: round(val, 4) for name, val, _ in pairs if val is not None}

    return HipScoreBreakdown(
        episode_id=episode.episode_id,
        p_hip=p_hip,
        safety_gate=safety_gate,
        components=comp_dict,
    )
