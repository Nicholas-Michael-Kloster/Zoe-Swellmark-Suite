"""Multi-joint functional task scoring engine (p_task, e.g. walk_carry_place)."""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Optional

from zoe_gam1.accessible_volume import (
    SafetyMode,
    clamp01,
    ensure_finite,
    ensure_optional_finite,
    validate_weight_vector,
    weighted_component_mean,
)


@dataclass(frozen=True)
class FunctionalTaskEpisode:
    """One multi-joint functional task episode fusing segment scores and task metrics."""

    episode_id: str
    subject: str
    session: str
    controller_version: str
    task_name: str = "walk_carry_place"
    p_knee: Optional[float] = None
    p_ankle: Optional[float] = None
    p_hip: Optional[float] = None
    p_arm: Optional[float] = None
    task_success: bool | float = True
    duration_s: float = 12.0
    reference_duration_s: Optional[float] = None
    comfort_rating: Optional[float] = None
    fatigue_rating: Optional[float] = None
    pain_rating: Optional[float] = None
    major_instability: bool = False
    joint_safety_violation: bool = False
    torque_saturated: bool = False
    week_of_rehab: int = 1


@dataclass(frozen=True)
class FunctionalTaskConfig:
    """Weights and tolerances for multi-joint functional task score p_task in [0, 1]."""

    w_seg_quality: float = 0.60
    w_task_result: float = 0.25
    w_comfort_fatigue: float = 0.15
    t_ref_s: float = 12.0
    sigma_duration_s: float = 6.0
    major_instability_penalty: float = 0.30
    torque_saturation_gate: float = 0.80
    safety_mode: SafetyMode = "safety_gated"

    def validate_weights(self) -> float:
        return validate_weight_vector(
            [self.w_seg_quality, self.w_task_result, self.w_comfort_fatigue],
            context="FunctionalTaskConfig.weights",
        )

    @classmethod
    def early_phase(cls, safety_mode: SafetyMode = "safety_gated") -> "FunctionalTaskConfig":
        """Early phase functional task curriculum (t_ref_s=14.0)."""
        return cls(t_ref_s=14.0, safety_mode=safety_mode)

    @classmethod
    def late_phase(cls, safety_mode: SafetyMode = "safety_gated") -> "FunctionalTaskConfig":
        """Late phase functional task curriculum (t_ref_s=11.0)."""
        return cls(t_ref_s=11.0, safety_mode=safety_mode)

    @classmethod
    def curriculum_for_week(
        cls,
        week_of_rehab: int,
        safety_mode: SafetyMode = "safety_gated",
    ) -> "FunctionalTaskConfig":
        if week_of_rehab <= 3:
            return cls.early_phase(safety_mode=safety_mode)
        return cls.late_phase(safety_mode=safety_mode)


@dataclass(frozen=True)
class FunctionalTaskBreakdown:
    """Detailed per-episode decomposition of p_task."""

    episode_id: str
    task_name: str
    p_task: float
    safety_gate: float
    components: dict[str, float] = field(default_factory=dict)

    @property
    def score(self) -> float:
        return self.p_task


def score_functional_task(
    episode: FunctionalTaskEpisode,
    config: Optional[FunctionalTaskConfig] = None,
) -> FunctionalTaskBreakdown:
    """Map one multi-joint functional task episode to p_task in [0, 1]."""
    cfg = config or FunctionalTaskConfig()
    cfg.validate_weights()

    p_knee = ensure_optional_finite(episode.p_knee, name="p_knee")
    p_ankle = ensure_optional_finite(episode.p_ankle, name="p_ankle")
    p_hip = ensure_optional_finite(episode.p_hip, name="p_hip")
    p_arm = ensure_optional_finite(episode.p_arm, name="p_arm")

    if isinstance(episode.task_success, bool):
        succ = 1.0 if episode.task_success else 0.0
    else:
        succ = clamp01(ensure_finite(episode.task_success, name="task_success"))

    duration_s = ensure_finite(episode.duration_s, name="duration_s")
    ref_dur_override = ensure_optional_finite(
        episode.reference_duration_s, name="reference_duration_s"
    )
    t_ref = (
        ref_dur_override
        if ref_dur_override is not None
        else ensure_finite(cfg.t_ref_s, name="t_ref_s")
    )
    sigma_dur = max(1e-6, ensure_finite(cfg.sigma_duration_s, name="sigma_duration_s"))

    comfort_rating = ensure_optional_finite(episode.comfort_rating, name="comfort_rating")
    fatigue_rating = ensure_optional_finite(episode.fatigue_rating, name="fatigue_rating")
    pain_rating = ensure_optional_finite(episode.pain_rating, name="pain_rating")

    # 1. Active segment quality (arithmetic mean of non-None segment scores)
    seg_vals = [clamp01(v) for v in (p_knee, p_ankle, p_hip, p_arm) if v is not None]
    seg_quality: Optional[float] = (
        sum(seg_vals) / float(len(seg_vals)) if seg_vals else None
    )

    # 2. Task completion + duration result
    excess_dur = max(0.0, duration_s - t_ref)
    task_result = clamp01(0.5 * succ + 0.5 * math.exp(-excess_dur / sigma_dur))

    # 3. Comfort / fatigue / pain blend
    cf_vals: list[float] = []
    if comfort_rating is not None:
        cf_vals.append(clamp01(comfort_rating))
    if fatigue_rating is not None:
        cf_vals.append(clamp01(1.0 - clamp01(fatigue_rating)))
    if pain_rating is not None:
        cf_vals.append(clamp01(1.0 - clamp01(pain_rating)))
    comfort_fatigue_task: Optional[float] = (
        sum(cf_vals) / float(len(cf_vals)) if cf_vals else None
    )

    pairs: list[tuple[str, Optional[float], float]] = [
        ("seg_quality", seg_quality, cfg.w_seg_quality),
        ("task_result", task_result, cfg.w_task_result),
        ("comfort_fatigue_task", comfort_fatigue_task, cfg.w_comfort_fatigue),
    ]
    linear_blend, total_w = weighted_component_mean(pairs)

    if cfg.safety_mode == "pure_linear":
        safety_gate = 1.0
    elif cfg.safety_mode == "safety_gated":
        safety_gate = 1.0
        if episode.major_instability or episode.joint_safety_violation:
            safety_gate *= ensure_finite(
                cfg.major_instability_penalty, name="major_instability_penalty"
            )
        if episode.torque_saturated:
            safety_gate *= ensure_finite(
                cfg.torque_saturation_gate, name="torque_saturation_gate"
            )
        if pain_rating is not None:
            pain_val = clamp01(pain_rating)
            if pain_val > 0.60:
                safety_gate *= max(0.0, (1.0 - pain_val) / 0.40)
        safety_gate = max(0.0, safety_gate)
    else:
        raise ValueError(f"Invalid safety_mode {cfg.safety_mode!r}")

    p_task = clamp01(linear_blend * safety_gate) if total_w > 0.0 else 0.0
    comp_dict = {name: round(val, 4) for name, val, _ in pairs if val is not None}

    return FunctionalTaskBreakdown(
        episode_id=episode.episode_id,
        task_name=episode.task_name,
        p_task=p_task,
        safety_gate=safety_gate,
        components=comp_dict,
    )


score_walk_carry_place = score_functional_task
