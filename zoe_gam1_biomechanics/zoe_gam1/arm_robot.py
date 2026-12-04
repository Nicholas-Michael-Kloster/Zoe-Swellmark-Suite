"""Upper-limb assistive-robot trial scoring engine (p_arm in [0, 1])."""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Literal, Optional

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
class ArmTrialEpisode:
    """One upper-limb assistive-robot reaching trial x in X."""

    episode_id: str
    subject: str
    session: str
    controller_version: str
    endpoint_error_m: float
    jerk_norm: Optional[float] = None
    active_effort_ratio: Optional[float] = None
    peak_shoulder_moment_norm: Optional[float] = None
    joint_safety_violation: bool = False
    torque_saturated: bool = False
    comfort_rating: Optional[float] = None
    pain_rating: Optional[float] = None
    stability_intervention: bool = False
    week_of_rehab: int = 1
    endpoint_error_cm: Optional[float] = None
    task_success: Optional[bool | float] = None
    user_force_share: Optional[float] = None
    compensation_score: Optional[float] = None
    phase: Optional[str] = None


@dataclass(frozen=True)
class ArmScoringConfig:
    """Tolerances, target zones, and 6-channel weights for p_arm(x) in [0, 1]."""

    sigma_endpoint_m: float = 0.025
    sigma_err_cm: float = 2.5
    target_jerk_norm: float = 1.00
    sigma_jerk_norm: float = 0.45
    target_effort: float = 0.42
    sigma_effort: float = 0.22
    safe_shoulder_moment_max: float = 1.00
    sigma_moment_norm: float = 0.25
    torque_saturation_penalty: float = 0.80
    torque_saturation_gate: float = 0.80
    instability_penalty_factor: float = 0.25
    safety_mode: SafetyMode = "safety_gated"

    # Early phase defaults: 0.25 + 0.15 + 0.15 + 0.15 + 0.10 + 0.20 = 1.00
    w_task: float = 0.25
    w_smoothness: float = 0.15
    w_effort_balance: float = 0.15
    w_compensation_control: float = 0.15
    w_load_safety: float = 0.10
    w_comfort_pain: float = 0.20

    @property
    def w_endpoint_accuracy(self) -> float:
        return self.w_task

    @property
    def w_shoulder_safety(self) -> float:
        return self.w_load_safety

    def validate_weights(self) -> float:
        return validate_weight_vector(
            [
                self.w_task,
                self.w_smoothness,
                self.w_effort_balance,
                self.w_compensation_control,
                self.w_load_safety,
                self.w_comfort_pain,
            ],
            context="ArmScoringConfig.weights",
        )

    @classmethod
    def early_phase(cls, safety_mode: SafetyMode = "safety_gated") -> "ArmScoringConfig":
        """Early phase curriculum (0.25+0.15+0.15+0.15+0.10+0.20 = 1.00, target_effort=0.42)."""
        return cls(
            target_effort=0.42,
            w_task=0.25,
            w_smoothness=0.15,
            w_effort_balance=0.15,
            w_compensation_control=0.15,
            w_load_safety=0.10,
            w_comfort_pain=0.20,
            safety_mode=safety_mode,
        )

    @classmethod
    def middle_phase(cls, safety_mode: SafetyMode = "safety_gated") -> "ArmScoringConfig":
        """Middle phase curriculum (0.28+0.17+0.18+0.15+0.10+0.12 = 1.00, target_effort=0.67)."""
        return cls(
            target_effort=0.67,
            w_task=0.28,
            w_smoothness=0.17,
            w_effort_balance=0.18,
            w_compensation_control=0.15,
            w_load_safety=0.10,
            w_comfort_pain=0.12,
            safety_mode=safety_mode,
        )

    @classmethod
    def late_phase(cls, safety_mode: SafetyMode = "safety_gated") -> "ArmScoringConfig":
        """Late phase curriculum (0.30+0.15+0.20+0.15+0.10+0.10 = 1.00, target_effort=0.58)."""
        return cls(
            target_effort=0.58,
            w_task=0.30,
            w_smoothness=0.15,
            w_effort_balance=0.20,
            w_compensation_control=0.15,
            w_load_safety=0.10,
            w_comfort_pain=0.10,
            safety_mode=safety_mode,
        )

    @classmethod
    def from_phase(
        cls,
        phase: Literal["early", "middle", "mid", "late"] | int,
        safety_mode: SafetyMode = "safety_gated",
    ) -> "ArmScoringConfig":
        """Resolve early/middle/late ArmScoringConfig from phase name or integer index."""
        if isinstance(phase, bool):
            raise ValueError(f"Invalid arm phase {phase!r}; expected early/middle/late or 0/1/2")
        if isinstance(phase, int):
            if phase == 0:
                return cls.early_phase(safety_mode=safety_mode)
            if phase == 1:
                return cls.middle_phase(safety_mode=safety_mode)
            if phase == 2:
                return cls.late_phase(safety_mode=safety_mode)
            raise ValueError(f"Invalid arm phase index {phase!r}; expected 0, 1, or 2")
        if isinstance(phase, str):
            token = phase.strip().lower()
            if token == "early":
                return cls.early_phase(safety_mode=safety_mode)
            if token in ("middle", "mid"):
                return cls.middle_phase(safety_mode=safety_mode)
            if token == "late":
                return cls.late_phase(safety_mode=safety_mode)
        raise ValueError(
            f"Unknown arm phase {phase!r}; expected 'early', 'middle', 'mid', 'late', or 0/1/2"
        )

    @classmethod
    def curriculum_for_week(
        cls,
        week_of_rehab: int,
        safety_mode: SafetyMode = "safety_gated",
        three_phase: bool = False,
    ) -> "ArmScoringConfig":
        if three_phase:
            if week_of_rehab <= 2:
                return cls.early_phase(safety_mode=safety_mode)
            if week_of_rehab <= 4:
                return cls.middle_phase(safety_mode=safety_mode)
            return cls.late_phase(safety_mode=safety_mode)
        if week_of_rehab <= 3:
            return cls.early_phase(safety_mode=safety_mode)
        return cls.late_phase(safety_mode=safety_mode)


@dataclass(frozen=True)
class ArmScoreBreakdown:
    """Detailed per-trial decomposition of p_arm(x)."""

    episode_id: str
    p_arm: float
    safety_gate: float
    components: dict[str, float] = field(default_factory=dict)

    @property
    def score(self) -> float:
        return self.p_arm


def score_arm_cycle(
    episode: ArmTrialEpisode,
    config: Optional[ArmScoringConfig] = None,
) -> ArmScoreBreakdown:
    """Map one upper-limb assistive-robot trial x to p_arm(x) in [0, 1]."""
    if config is not None:
        cfg = config
    elif episode.phase is not None:
        cfg = ArmScoringConfig.from_phase(episode.phase)
    else:
        cfg = ArmScoringConfig.early_phase()
    cfg.validate_weights()

    endpoint_error_m = ensure_finite(episode.endpoint_error_m, name="endpoint_error_m")
    endpoint_error_cm = ensure_optional_finite(episode.endpoint_error_cm, name="endpoint_error_cm")
    jerk_norm = ensure_optional_finite(episode.jerk_norm, name="jerk_norm")
    active_effort = ensure_optional_finite(episode.active_effort_ratio, name="active_effort_ratio")
    user_force_share = ensure_optional_finite(episode.user_force_share, name="user_force_share")
    compensation_raw = ensure_optional_finite(episode.compensation_score, name="compensation_score")
    peak_shoulder = ensure_optional_finite(
        episode.peak_shoulder_moment_norm, name="peak_shoulder_moment_norm"
    )
    comfort_rating = ensure_optional_finite(episode.comfort_rating, name="comfort_rating")
    pain_rating = ensure_optional_finite(episode.pain_rating, name="pain_rating")

    sigma_endpoint_m = ensure_finite(cfg.sigma_endpoint_m, name="sigma_endpoint_m")
    sigma_err_cm_raw = ensure_finite(cfg.sigma_err_cm, name="sigma_err_cm")
    if abs(sigma_err_cm_raw - 2.5) > 1e-12:
        effective_sigma_cm = max(1e-6, sigma_err_cm_raw)
    elif abs(sigma_endpoint_m - 0.025) > 1e-12:
        effective_sigma_cm = max(1e-6, sigma_endpoint_m * 100.0)
    else:
        effective_sigma_cm = 2.5

    target_jerk = ensure_finite(cfg.target_jerk_norm, name="target_jerk_norm")
    sigma_jerk = max(1e-6, ensure_finite(cfg.sigma_jerk_norm, name="sigma_jerk_norm"))
    target_effort = ensure_finite(cfg.target_effort, name="target_effort")
    sigma_effort = max(1e-6, ensure_finite(cfg.sigma_effort, name="sigma_effort"))
    safe_moment = ensure_finite(cfg.safe_shoulder_moment_max, name="safe_shoulder_moment_max")
    sigma_moment = max(1e-6, ensure_finite(cfg.sigma_moment_norm, name="sigma_moment_norm"))

    # 1. Task performance (endpoint accuracy + optional task_success)
    err_cm = abs(endpoint_error_cm) if endpoint_error_cm is not None else abs(endpoint_error_m) * 100.0
    err_term = math.exp(-err_cm / effective_sigma_cm)
    if episode.task_success is not None:
        if isinstance(episode.task_success, bool):
            succ = 1.0 if episode.task_success else 0.0
        else:
            succ = clamp01(ensure_finite(episode.task_success, name="task_success"))
        task_score = clamp01(0.5 * succ + 0.5 * err_term)
    else:
        task_score = clamp01(err_term)

    # 2. Trajectory smoothness (jerk proxy)
    smoothness_score: Optional[float] = None
    if jerk_norm is not None:
        smoothness_score = clamp01(math.exp(-abs(jerk_norm - target_jerk) / sigma_jerk))

    # 3. Active effort balance (user_force_share overrides active_effort_ratio)
    effort_balance_score: Optional[float] = None
    force_share = user_force_share if user_force_share is not None else active_effort
    if force_share is not None:
        effort_balance_score = clamp01(
            math.exp(-abs(clamp01(force_share) - target_effort) / sigma_effort)
        )

    # 4. Compensation control (trunk/scapular compensation proxy)
    compensation_control_score: Optional[float] = None
    if compensation_raw is not None:
        compensation_control_score = clamp01(1.0 - clamp01(compensation_raw))

    # 5. Shoulder moment load safety
    load_safety_score: Optional[float] = None
    if episode.joint_safety_violation:
        load_safety_score = 0.0
    elif peak_shoulder is not None:
        excess = max(0.0, peak_shoulder - safe_moment)
        load_safety_score = clamp01(math.exp(-excess / sigma_moment))

    # 6. Comfort and pain
    comfort_pain_score = compute_comfort_pain_score(comfort_rating, pain_rating)

    pairs: list[tuple[str, Optional[float], float]] = [
        ("task_score", task_score, cfg.w_task),
        ("smoothness_score", smoothness_score, cfg.w_smoothness),
        ("effort_balance_score", effort_balance_score, cfg.w_effort_balance),
        ("compensation_control_score", compensation_control_score, cfg.w_compensation_control),
        ("load_safety_score", load_safety_score, cfg.w_load_safety),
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

    p_arm = clamp01(linear_blend * safety_gate) if total_w > 0.0 else 0.0
    comp_dict = {name: round(val, 4) for name, val, _ in pairs if val is not None}

    return ArmScoreBreakdown(
        episode_id=episode.episode_id,
        p_arm=p_arm,
        safety_gate=safety_gate,
        components=comp_dict,
    )


score_arm_trial = score_arm_cycle
