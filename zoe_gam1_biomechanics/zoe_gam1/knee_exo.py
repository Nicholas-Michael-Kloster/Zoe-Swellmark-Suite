"""Knee-exoskeleton cycle scoring engine (p_knee_gait in [0, 1])."""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Optional

from zoe_gam1.accessible_volume import (
    SafetyMode,
    apply_safety_gate,
    clamp01,
    compute_comfort_pain_score,
    compute_step_symmetry,
    ensure_finite,
    ensure_optional_finite,
    validate_weight_vector,
    weighted_component_mean,
)


@dataclass(frozen=True)
class GaitCycleEpisode:
    """One exo-assisted paretic gait cycle (heel-strike to heel-strike) x in X."""

    episode_id: str
    subject: str
    session: str
    controller_version: str
    speed_m_s: float
    target_speed_m_s: float = 0.80
    step_len_paretic_m: Optional[float] = None
    step_len_nonparetic_m: Optional[float] = None
    symmetry_index_override: Optional[float] = None
    peak_knee_moment_norm: Optional[float] = None
    joint_safety_violation: bool = False
    user_effort_proxy: Optional[float] = None
    phase_error_norm: Optional[float] = None
    torque_saturated: bool = False
    comfort_rating: Optional[float] = None
    pain_rating: Optional[float] = None
    stability_intervention: bool = False
    task: str = "level_walk"
    environment: str = "research_lab"
    assist_mode: str = "adaptive"
    week_of_rehab: int = 1


@dataclass(frozen=True)
class RehabScoringConfig:
    """Tolerances, target zones, and weights for p_knee_gait(x) in [0, 1]."""

    sigma_speed_m_s: float = 0.15
    safe_knee_moment_max: float = 1.00
    sigma_moment_norm: float = 0.25
    target_effort: float = 0.50
    sigma_effort: float = 0.22
    sigma_phase_error: float = 0.12
    torque_saturation_penalty: float = 0.80
    torque_saturation_gate: float = 0.80

    w_perf_speed: float = 0.15
    w_assist_timing: float = 0.10
    w_load_safety: float = 0.10
    w_effort_zone: float = 0.10
    w_symmetry: float = 0.20
    w_comfort_pain: float = 0.35

    safety_mode: SafetyMode = "safety_gated"
    instability_penalty_factor: float = 0.25

    def validate_weights(self) -> float:
        return validate_weight_vector(
            [
                self.w_perf_speed,
                self.w_assist_timing,
                self.w_load_safety,
                self.w_effort_zone,
                self.w_symmetry,
                self.w_comfort_pain,
            ],
            context="RehabScoringConfig.weights",
        )

    @classmethod
    def standard_post_stroke_level_walk(
        cls,
        safety_mode: SafetyMode = "safety_gated",
    ) -> "RehabScoringConfig":
        """Mid-phase balanced profile (weights sum to 1.00)."""
        return cls(
            w_perf_speed=0.15,
            w_assist_timing=0.10,
            w_load_safety=0.10,
            w_effort_zone=0.15,
            w_symmetry=0.25,
            w_comfort_pain=0.25,
            safety_mode=safety_mode,
        )

    @classmethod
    def curriculum_for_week(
        cls,
        week_of_rehab: int,
        safety_mode: SafetyMode = "safety_gated",
    ) -> "RehabScoringConfig":
        """Adapt target effort and component weights across Early / Mid / Late weeks."""
        if week_of_rehab <= 2:
            return cls(
                sigma_speed_m_s=0.18,
                target_effort=0.42,
                w_perf_speed=0.12,
                w_assist_timing=0.13,
                w_load_safety=0.18,
                w_effort_zone=0.12,
                w_symmetry=0.17,
                w_comfort_pain=0.28,
                safety_mode=safety_mode,
            )
        if week_of_rehab <= 5:
            return cls.standard_post_stroke_level_walk(safety_mode=safety_mode)
        return cls(
            sigma_speed_m_s=0.12,
            target_effort=0.62,
            w_perf_speed=0.16,
            w_assist_timing=0.08,
            w_load_safety=0.10,
            w_effort_zone=0.22,
            w_symmetry=0.26,
            w_comfort_pain=0.18,
            safety_mode=safety_mode,
        )


@dataclass(frozen=True)
class CycleScoreBreakdown:
    """Detailed per-cycle decomposition of p_exo_gait(x) plus control/rehab sub-indices."""

    episode_id: str
    p_exo_gait: float
    p_control: float
    p_rehab: float
    safety_gate: float
    components: dict[str, float] = field(default_factory=dict)

    @property
    def score(self) -> float:
        return self.p_exo_gait


def score_gait_cycle_to_p(
    episode: GaitCycleEpisode,
    config: Optional[RehabScoringConfig] = None,
) -> CycleScoreBreakdown:
    """Map one knee-exoskeleton gait cycle x to p_exo_gait(x) in [0, 1]."""
    cfg = config or RehabScoringConfig.standard_post_stroke_level_walk()
    cfg.validate_weights()

    speed_m_s = ensure_finite(episode.speed_m_s, name="speed_m_s")
    target_speed_m_s = ensure_finite(episode.target_speed_m_s, name="target_speed_m_s")
    phase_error_norm = ensure_optional_finite(episode.phase_error_norm, name="phase_error_norm")
    peak_knee_moment_norm = ensure_optional_finite(
        episode.peak_knee_moment_norm, name="peak_knee_moment_norm"
    )
    user_effort_proxy = ensure_optional_finite(episode.user_effort_proxy, name="user_effort_proxy")
    symmetry_override = ensure_optional_finite(
        episode.symmetry_index_override, name="symmetry_index_override"
    )
    comfort_rating = ensure_optional_finite(episode.comfort_rating, name="comfort_rating")
    pain_rating = ensure_optional_finite(episode.pain_rating, name="pain_rating")

    sigma_speed = max(1e-6, ensure_finite(cfg.sigma_speed_m_s, name="sigma_speed_m_s"))
    sigma_phase = max(1e-6, ensure_finite(cfg.sigma_phase_error, name="sigma_phase_error"))
    safe_moment = ensure_finite(cfg.safe_knee_moment_max, name="safe_knee_moment_max")
    sigma_moment = max(1e-6, ensure_finite(cfg.sigma_moment_norm, name="sigma_moment_norm"))
    target_effort = ensure_finite(cfg.target_effort, name="target_effort")
    sigma_effort = max(1e-6, ensure_finite(cfg.sigma_effort, name="sigma_effort"))
    torque_pen = ensure_finite(cfg.torque_saturation_penalty, name="torque_saturation_penalty")

    speed_err = abs(speed_m_s - target_speed_m_s)
    perf_score = clamp01(math.exp(-speed_err / sigma_speed))

    assist_timing_score: Optional[float] = None
    if phase_error_norm is not None:
        raw_timing = math.exp(-max(0.0, phase_error_norm) / sigma_phase)
        if episode.torque_saturated and cfg.safety_mode == "safety_gated":
            raw_timing *= torque_pen
        elif episode.torque_saturated:
            raw_timing *= torque_pen
        assist_timing_score = clamp01(raw_timing)

    load_safety_score: Optional[float] = None
    if episode.joint_safety_violation:
        load_safety_score = 0.0
    elif peak_knee_moment_norm is not None:
        excess = max(0.0, peak_knee_moment_norm - safe_moment)
        load_safety_score = clamp01(math.exp(-excess / sigma_moment))

    effort_score: Optional[float] = None
    if user_effort_proxy is not None:
        effort_dev = abs(clamp01(user_effort_proxy) - target_effort)
        effort_score = clamp01(math.exp(-effort_dev / sigma_effort))

    symmetry_score = (
        clamp01(symmetry_override)
        if symmetry_override is not None
        else compute_step_symmetry(episode.step_len_paretic_m, episode.step_len_nonparetic_m)
    )

    comfort_pain_score = compute_comfort_pain_score(comfort_rating, pain_rating)

    control_pairs: list[tuple[str, Optional[float], float]] = [
        ("perf_score", perf_score, cfg.w_perf_speed),
        ("assist_timing_score", assist_timing_score, cfg.w_assist_timing),
        ("load_safety_score", load_safety_score, cfg.w_load_safety),
    ]
    rehab_pairs: list[tuple[str, Optional[float], float]] = [
        ("effort_score", effort_score, cfg.w_effort_zone),
        ("symmetry_score", symmetry_score, cfg.w_symmetry),
        ("comfort_pain_score", comfort_pain_score, cfg.w_comfort_pain),
    ]

    p_control_raw, ctrl_w = weighted_component_mean(control_pairs)
    p_rehab_raw, rehab_w = weighted_component_mean(rehab_pairs)
    total_w = ctrl_w + rehab_w
    linear_blend = ((p_control_raw * ctrl_w) + (p_rehab_raw * rehab_w)) / total_w if total_w > 0.0 else 0.0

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

    p_exo_gait = clamp01(linear_blend * safety_gate) if total_w > 0.0 else 0.0
    p_control = clamp01(p_control_raw * (0.0 if episode.joint_safety_violation else 1.0))
    p_rehab = clamp01(
        p_rehab_raw
        * (cfg.instability_penalty_factor if (episode.stability_intervention and cfg.safety_mode == "safety_gated") else 1.0)
    )

    comp_dict = {
        name: round(val, 4)
        for name, val, _ in (control_pairs + rehab_pairs)
        if val is not None
    }

    return CycleScoreBreakdown(
        episode_id=episode.episode_id,
        p_exo_gait=p_exo_gait,
        p_control=p_control,
        p_rehab=p_rehab,
        safety_gate=safety_gate,
        components=comp_dict,
    )


score_knee_cycle = score_gait_cycle_to_p
