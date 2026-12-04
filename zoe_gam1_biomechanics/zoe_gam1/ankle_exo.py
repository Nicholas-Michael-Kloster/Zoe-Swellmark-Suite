"""Ankle-exoskeleton cycle scoring engine (p_ankle in [0, 1], hard MTC <= 0 => 0)."""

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
class AnkleCycleEpisode:
    """One ankle-exoskeleton gait cycle with Minimum Toe Clearance (MTC) safety metric."""

    episode_id: str
    subject: str
    session: str
    controller_version: str
    mtc_m: float
    push_off_power_ratio: Optional[float] = None
    dorsi_phase_error_norm: Optional[float] = None
    plantar_phase_error_norm: Optional[float] = None
    peak_ankle_moment_norm: Optional[float] = None
    joint_safety_violation: bool = False
    step_len_paretic_m: Optional[float] = None
    step_len_nonparetic_m: Optional[float] = None
    symmetry_index_override: Optional[float] = None
    user_effort_proxy: Optional[float] = None
    torque_saturated: bool = False
    comfort_rating: Optional[float] = None
    pain_rating: Optional[float] = None
    stability_intervention: bool = False
    week_of_rehab: int = 1


@dataclass(frozen=True)
class AnkleScoringConfig:
    """Tolerances, safety thresholds, and 7-channel weights for p_ankle(x) in [0, 1]."""

    mtc_safe_m: float = 0.018
    sigma_mtc_m: float = 0.008
    target_push_off_ratio: float = 0.90
    sigma_push_off: float = 0.20
    sigma_timing_error: float = 0.10
    safe_ankle_moment_max: float = 1.00
    sigma_moment_norm: float = 0.25
    target_effort: float = 0.45
    sigma_effort: float = 0.22
    torque_saturation_penalty: float = 0.80
    torque_saturation_gate: float = 0.80
    instability_penalty_factor: float = 0.25
    safety_mode: SafetyMode = "safety_gated"

    # Early phase defaults: 0.20 + 0.15 + 0.15 + 0.10 + 0.15 + 0.10 + 0.15 = 1.00
    w_mtc: float = 0.20
    w_push_off: float = 0.15
    w_timing: float = 0.15
    w_load_safety: float = 0.10
    w_symmetry: float = 0.15
    w_effort: float = 0.10
    w_comfort_pain: float = 0.15

    def validate_weights(self) -> float:
        return validate_weight_vector(
            [
                self.w_mtc,
                self.w_push_off,
                self.w_timing,
                self.w_load_safety,
                self.w_symmetry,
                self.w_effort,
                self.w_comfort_pain,
            ],
            context="AnkleScoringConfig.weights",
        )

    @classmethod
    def early_phase(cls, safety_mode: SafetyMode = "safety_gated") -> "AnkleScoringConfig":
        """Early phase ankle curriculum (0.20+0.15+0.15+0.10+0.15+0.10+0.15 = 1.00)."""
        return cls(
            target_push_off_ratio=0.90,
            target_effort=0.45,
            w_mtc=0.20,
            w_push_off=0.15,
            w_timing=0.15,
            w_load_safety=0.10,
            w_symmetry=0.15,
            w_effort=0.10,
            w_comfort_pain=0.15,
            safety_mode=safety_mode,
        )

    @classmethod
    def late_phase(cls, safety_mode: SafetyMode = "safety_gated") -> "AnkleScoringConfig":
        """Late phase ankle curriculum (0.18+0.20+0.12+0.08+0.18+0.14+0.10 = 1.00)."""
        return cls(
            target_push_off_ratio=0.95,
            target_effort=0.60,
            w_mtc=0.18,
            w_push_off=0.20,
            w_timing=0.12,
            w_load_safety=0.08,
            w_symmetry=0.18,
            w_effort=0.14,
            w_comfort_pain=0.10,
            safety_mode=safety_mode,
        )

    @classmethod
    def curriculum_for_week(
        cls,
        week_of_rehab: int,
        safety_mode: SafetyMode = "safety_gated",
    ) -> "AnkleScoringConfig":
        if week_of_rehab <= 3:
            return cls.early_phase(safety_mode=safety_mode)
        return cls.late_phase(safety_mode=safety_mode)


@dataclass(frozen=True)
class AnkleScoreBreakdown:
    """Detailed per-cycle decomposition of p_ankle(x)."""

    episode_id: str
    p_ankle: float
    safety_gate: float
    components: dict[str, float] = field(default_factory=dict)

    @property
    def score(self) -> float:
        return self.p_ankle


def score_ankle_cycle(
    episode: AnkleCycleEpisode,
    config: Optional[AnkleScoringConfig] = None,
) -> AnkleScoreBreakdown:
    """Map one ankle-exoskeleton gait cycle x to p_ankle(x) in [0, 1]."""
    cfg = config or AnkleScoringConfig.early_phase()
    cfg.validate_weights()

    mtc_m = ensure_finite(episode.mtc_m, name="mtc_m")
    push_off_ratio = ensure_optional_finite(episode.push_off_power_ratio, name="push_off_power_ratio")
    dorsi_err = ensure_optional_finite(episode.dorsi_phase_error_norm, name="dorsi_phase_error_norm")
    plantar_err = ensure_optional_finite(episode.plantar_phase_error_norm, name="plantar_phase_error_norm")
    peak_ankle_moment = ensure_optional_finite(episode.peak_ankle_moment_norm, name="peak_ankle_moment_norm")
    symmetry_override = ensure_optional_finite(episode.symmetry_index_override, name="symmetry_index_override")
    user_effort = ensure_optional_finite(episode.user_effort_proxy, name="user_effort_proxy")
    comfort_rating = ensure_optional_finite(episode.comfort_rating, name="comfort_rating")
    pain_rating = ensure_optional_finite(episode.pain_rating, name="pain_rating")

    mtc_safe_m = max(1e-6, ensure_finite(cfg.mtc_safe_m, name="mtc_safe_m"))
    sigma_mtc_m = max(1e-6, ensure_finite(cfg.sigma_mtc_m, name="sigma_mtc_m"))
    target_push_off = ensure_finite(cfg.target_push_off_ratio, name="target_push_off_ratio")
    sigma_push_off = max(1e-6, ensure_finite(cfg.sigma_push_off, name="sigma_push_off"))
    sigma_timing = max(1e-6, ensure_finite(cfg.sigma_timing_error, name="sigma_timing_error"))
    safe_moment = ensure_finite(cfg.safe_ankle_moment_max, name="safe_ankle_moment_max")
    sigma_moment = max(1e-6, ensure_finite(cfg.sigma_moment_norm, name="sigma_moment_norm"))
    target_effort = ensure_finite(cfg.target_effort, name="target_effort")
    sigma_effort = max(1e-6, ensure_finite(cfg.sigma_effort, name="sigma_effort"))
    torque_pen = ensure_finite(cfg.torque_saturation_penalty, name="torque_saturation_penalty")

    # 1. Minimum Toe Clearance (hard MTC <= 0 => mtc_score = 0.0 always)
    if mtc_m <= 0.0:
        mtc_score = 0.0
    elif mtc_m < mtc_safe_m:
        mtc_score = clamp01((mtc_m / mtc_safe_m) * math.exp(-(mtc_safe_m - mtc_m) / sigma_mtc_m))
    else:
        mtc_score = 1.0

    # 2. Paretic push-off power ratio
    push_off_score: Optional[float] = None
    if push_off_ratio is not None:
        deficit = max(0.0, target_push_off - push_off_ratio)
        push_off_score = clamp01(math.exp(-deficit / sigma_push_off))

    # 3. Dorsiflexion + plantarflexion phase timing error
    timing_score: Optional[float] = None
    timing_errs = [max(0.0, err) for err in (dorsi_err, plantar_err) if err is not None]
    if timing_errs:
        mean_err = sum(timing_errs) / float(len(timing_errs))
        raw_timing = math.exp(-mean_err / sigma_timing)
        if episode.torque_saturated:
            raw_timing *= torque_pen
        timing_score = clamp01(raw_timing)

    # 4. Ankle moment load safety
    load_safety_score: Optional[float] = None
    if episode.joint_safety_violation:
        load_safety_score = 0.0
    elif peak_ankle_moment is not None:
        excess = max(0.0, peak_ankle_moment - safe_moment)
        load_safety_score = clamp01(math.exp(-excess / sigma_moment))

    # 5. Step symmetry
    symmetry_score = (
        clamp01(symmetry_override)
        if symmetry_override is not None
        else compute_step_symmetry(episode.step_len_paretic_m, episode.step_len_nonparetic_m)
    )

    # 6. Effort target band
    effort_score: Optional[float] = None
    if user_effort is not None:
        effort_score = clamp01(math.exp(-abs(clamp01(user_effort) - target_effort) / sigma_effort))

    # 7. Comfort and pain
    comfort_pain_score = compute_comfort_pain_score(comfort_rating, pain_rating)

    pairs: list[tuple[str, Optional[float], float]] = [
        ("mtc_score", mtc_score, cfg.w_mtc),
        ("push_off_score", push_off_score, cfg.w_push_off),
        ("timing_score", timing_score, cfg.w_timing),
        ("load_safety_score", load_safety_score, cfg.w_load_safety),
        ("symmetry_score", symmetry_score, cfg.w_symmetry),
        ("effort_score", effort_score, cfg.w_effort),
        ("comfort_pain_score", comfort_pain_score, cfg.w_comfort_pain),
    ]
    linear_blend, total_w = weighted_component_mean(pairs)

    if mtc_m <= 0.0 and cfg.safety_mode == "safety_gated":
        safety_gate = 0.0
    else:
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

    p_ankle = clamp01(linear_blend * safety_gate) if total_w > 0.0 else 0.0
    comp_dict = {name: round(val, 4) for name, val, _ in pairs if val is not None}

    return AnkleScoreBreakdown(
        episode_id=episode.episode_id,
        p_ankle=p_ankle,
        safety_gate=safety_gate,
        components=comp_dict,
    )
