"""Zoe Swellmark GAM-1 Edge Stack: 5-modality scorers, coupling, kernels, and summary math.

Non-clinical computational research and instrumentation prototype only.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
import math
from typing import Iterable, Sequence

CONSTITUTIONAL_FLAGS: dict[str, bool] = {
    "advisory_only": True,
    "clinical_action_authorized": False,
    "cure_claim": False,
    "wet_lab_validation_required": True,
    "sentience_claimed": False,
    "zoe_clone_claimed": False,
    "l5_agi_qualified": False,
    "actuator_command_issued": False,
}


class PType(IntEnum):
    KNEE_GAIT = 0
    ANKLE_GAIT = 1
    ARM_REACH = 2
    WC_DRIVE = 3
    TASK_WALK_CARRY_PLACE = 4


class RehabPhase(IntEnum):
    UNKNOWN = 0
    EARLY = 1
    MIDDLE = 2
    LATE = 3


class AdvisoryLevel(IntEnum):
    GREEN = 0
    YELLOW = 1
    RED = 2


PTYPE_NAMES: dict[int, str] = {
    int(PType.KNEE_GAIT): "knee_gait",
    int(PType.ANKLE_GAIT): "ankle_gait",
    int(PType.ARM_REACH): "arm_reach",
    int(PType.WC_DRIVE): "wc_drive",
    int(PType.TASK_WALK_CARRY_PLACE): "task_walk_carry_place",
}

NAME_TO_PTYPE: dict[str, PType] = {v: PType(k) for k, v in PTYPE_NAMES.items()}

PHASE_NAMES: dict[int, str] = {
    int(RehabPhase.UNKNOWN): "unknown",
    int(RehabPhase.EARLY): "early",
    int(RehabPhase.MIDDLE): "middle",
    int(RehabPhase.LATE): "late",
}

NAME_TO_PHASE: dict[str, RehabPhase] = {v: RehabPhase(k) for k, v in PHASE_NAMES.items()}


def clamp01(x: float) -> float:
    if x < 0.0:
        return 0.0
    if x > 1.0:
        return 1.0
    return float(x)


def clamp_range(x: float, lo: float, hi: float) -> float:
    if x < lo:
        return float(lo)
    if x > hi:
        return float(hi)
    return float(x)


def _normalize_phase(phase: int) -> RehabPhase:
    if phase == int(RehabPhase.MIDDLE):
        return RehabPhase.MIDDLE
    if phase == int(RehabPhase.LATE):
        return RehabPhase.LATE
    return RehabPhase.EARLY


def _all_finite(values: Iterable[float]) -> bool:
    for val in values:
        if not math.isfinite(val):
            return False
    return True


@dataclass(frozen=True)
class KneeGaitEpisode:
    stance_stability: float
    swing_flexion_score: float
    user_torque_share: float
    m_star: float
    symmetry: float
    comfort: float
    max_assist_torque: float
    pain: float
    stumble_event: bool = False
    overload_event: bool = False
    valid_sensors: bool = True
    rehab_phase: int = int(RehabPhase.EARLY)


@dataclass(frozen=True)
class AnkleGaitEpisode:
    toe_clearance_score: float
    pushoff_timing_score: float
    user_torque_share: float
    m_star: float
    joint_load_norm: float
    comfort: float
    pain: float
    drop_foot_catch: bool = False
    overload_event: bool = False
    valid_sensors: bool = True
    rehab_phase: int = int(RehabPhase.EARLY)


@dataclass(frozen=True)
class ArmReachEpisode:
    task_success: bool
    endpoint_error_cm: float
    smoothness: float
    user_force_share: float
    m_star: float
    compensation: float
    max_assist_torque: float
    comfort: float
    pain: float
    safety_gate_enabled: bool = True
    abort_event: bool = False
    valid_sensors: bool = True
    rehab_phase: int = int(RehabPhase.EARLY)


@dataclass(frozen=True)
class WheelchairEpisode:
    distance_m: float
    duration_s: float
    n_stops: int
    n_jerky_events: int
    collisions: int
    near_collisions: int
    therapist_interventions: int
    avoidance_triggers: int
    task_success: bool
    path_deviation_m: float
    comfort: float
    anxiety: float
    fatigue: float
    valid_sensors: bool = True
    rehab_phase: int = int(RehabPhase.EARLY)


@dataclass(frozen=True)
class CoupledADLEpisode:
    p_knee: float
    valid_knee: bool
    p_ankle: float
    valid_ankle: bool
    p_arm: float
    valid_arm: bool
    lambda_weight: float = 0.45
    valid_sensors: bool = True


@dataclass(frozen=True)
class EpisodeScore:
    valid: bool
    p: float
    linear_p: float
    gate: float
    instability_event: bool
    status: str
    advisory_only: bool = True
    clinical_action_authorized: bool = False
    cure_claim: bool = False
    wet_lab_validation_required: bool = True
    sentience_claimed: bool = False
    zoe_clone_claimed: bool = False
    l5_agi_qualified: bool = False
    actuator_command_issued: bool = False


@dataclass(frozen=True)
class WheelchairScore:
    valid: bool
    p: float
    linear_p: float
    safety_score: float
    gate: float
    instability_event: bool
    status: str
    advisory_only: bool = True
    clinical_action_authorized: bool = False
    cure_claim: bool = False
    wet_lab_validation_required: bool = True
    sentience_claimed: bool = False
    zoe_clone_claimed: bool = False
    l5_agi_qualified: bool = False
    actuator_command_issued: bool = False


@dataclass(frozen=True)
class CoupledScore:
    valid: bool
    p: float
    weakest_index: int
    instability_event: bool
    status: str
    advisory_only: bool = True
    clinical_action_authorized: bool = False
    cure_claim: bool = False
    wet_lab_validation_required: bool = True
    sentience_claimed: bool = False
    zoe_clone_claimed: bool = False
    l5_agi_qualified: bool = False
    actuator_command_issued: bool = False


@dataclass(frozen=True)
class SessionSliceSummary:
    n_total: int
    n_valid: int
    incomplete_count: int
    valid_coverage: float
    mean_p: float
    k_phi: float
    a50: float
    a70: float
    a85: float
    data_incomplete: bool
    status: str
    advisory_only: bool = True
    clinical_action_authorized: bool = False
    cure_claim: bool = False
    wet_lab_validation_required: bool = True
    sentience_claimed: bool = False
    zoe_clone_claimed: bool = False
    l5_agi_qualified: bool = False
    actuator_command_issued: bool = False


def score_knee_gait(ep: KneeGaitEpisode) -> EpisodeScore:
    if (
        not ep.valid_sensors
        or not _all_finite(
            (
                ep.stance_stability,
                ep.swing_flexion_score,
                ep.user_torque_share,
                ep.m_star,
                ep.symmetry,
                ep.comfort,
                ep.max_assist_torque,
                ep.pain,
            )
        )
        or ep.max_assist_torque < 0.0
    ):
        return EpisodeScore(
            valid=False,
            p=0.0,
            linear_p=0.0,
            gate=0.0,
            instability_event=bool(ep.stumble_event or ep.overload_event),
            status="data incomplete",
        )

    s_stance = clamp01(ep.stance_stability)
    s_flex = clamp01(ep.swing_flexion_score)
    s_effort = math.exp(-abs(clamp01(ep.user_torque_share) - clamp01(ep.m_star)) / 0.22)
    s_sym = clamp01(ep.symmetry)
    s_comfort = 0.5 * clamp01(ep.comfort) + 0.5 * (1.0 - clamp01(ep.pain))

    phase = _normalize_phase(int(ep.rehab_phase))
    if phase == RehabPhase.MIDDLE:
        linear_p = (
            0.25 * s_stance
            + 0.22 * s_flex
            + 0.20 * s_effort
            + 0.20 * s_sym
            + 0.13 * s_comfort
        )
    elif phase == RehabPhase.LATE:
        linear_p = (
            0.25 * s_stance
            + 0.22 * s_flex
            + 0.23 * s_effort
            + 0.20 * s_sym
            + 0.10 * s_comfort
        )
    else:
        linear_p = (
            0.25 * s_stance
            + 0.20 * s_flex
            + 0.15 * s_effort
            + 0.20 * s_sym
            + 0.20 * s_comfort
        )

    instability = bool(ep.stumble_event or ep.overload_event)
    if instability:
        gate = 0.0
    else:
        excess_t = (ep.max_assist_torque - 0.65) if ep.max_assist_torque > 0.65 else 0.0
        pain_c = clamp01(ep.pain)
        pain_gate = 1.0 if pain_c <= 0.60 else clamp01((1.0 - pain_c) / 0.40)
        torque_gate = 1.0 if excess_t <= 0.20 else math.exp(-(excess_t - 0.20) / 0.15)
        gate = pain_gate * torque_gate

    p = clamp01(linear_p * gate)
    return EpisodeScore(
        valid=True,
        p=p,
        linear_p=linear_p,
        gate=gate,
        instability_event=instability,
        status="ok",
    )


def score_ankle_gait(ep: AnkleGaitEpisode) -> EpisodeScore:
    if (
        not ep.valid_sensors
        or not _all_finite(
            (
                ep.toe_clearance_score,
                ep.pushoff_timing_score,
                ep.user_torque_share,
                ep.m_star,
                ep.joint_load_norm,
                ep.comfort,
                ep.pain,
            )
        )
        or ep.joint_load_norm < 0.0
    ):
        return EpisodeScore(
            valid=False,
            p=0.0,
            linear_p=0.0,
            gate=0.0,
            instability_event=bool(ep.drop_foot_catch or ep.overload_event),
            status="data incomplete",
        )

    s_clear = clamp01(ep.toe_clearance_score)
    s_push = clamp01(ep.pushoff_timing_score)
    s_effort = math.exp(-abs(clamp01(ep.user_torque_share) - clamp01(ep.m_star)) / 0.22)
    excess_load = (ep.joint_load_norm - 0.65) if ep.joint_load_norm > 0.65 else 0.0
    s_load = math.exp(-excess_load / 0.20)
    s_comfort = 0.5 * clamp01(ep.comfort) + 0.5 * (1.0 - clamp01(ep.pain))

    phase = _normalize_phase(int(ep.rehab_phase))
    if phase == RehabPhase.MIDDLE:
        linear_p = (
            0.28 * s_clear
            + 0.25 * s_push
            + 0.20 * s_effort
            + 0.15 * s_load
            + 0.12 * s_comfort
        )
    elif phase == RehabPhase.LATE:
        linear_p = (
            0.28 * s_clear
            + 0.27 * s_push
            + 0.22 * s_effort
            + 0.13 * s_load
            + 0.10 * s_comfort
        )
    else:
        linear_p = (
            0.28 * s_clear
            + 0.22 * s_push
            + 0.15 * s_effort
            + 0.15 * s_load
            + 0.20 * s_comfort
        )

    instability = bool(ep.drop_foot_catch or ep.overload_event)
    if instability:
        gate = 0.0
    else:
        pain_c = clamp01(ep.pain)
        pain_gate = 1.0 if pain_c <= 0.60 else clamp01((1.0 - pain_c) / 0.40)
        load_gate = 1.0 if excess_load <= 0.20 else math.exp(-(excess_load - 0.20) / 0.15)
        gate = pain_gate * load_gate

    p = clamp01(linear_p * gate)
    return EpisodeScore(
        valid=True,
        p=p,
        linear_p=linear_p,
        gate=gate,
        instability_event=instability,
        status="ok",
    )


def score_arm_reach(ep: ArmReachEpisode) -> EpisodeScore:
    if (
        not ep.valid_sensors
        or not _all_finite(
            (
                ep.endpoint_error_cm,
                ep.smoothness,
                ep.user_force_share,
                ep.m_star,
                ep.compensation,
                ep.max_assist_torque,
                ep.comfort,
                ep.pain,
            )
        )
        or ep.endpoint_error_cm < 0.0
        or ep.max_assist_torque < 0.0
    ):
        return EpisodeScore(
            valid=False,
            p=0.0,
            linear_p=0.0,
            gate=0.0,
            instability_event=bool(ep.abort_event),
            status="data incomplete",
        )

    succ = 1.0 if ep.task_success else 0.0
    endpoint_acc = math.exp(-ep.endpoint_error_cm / 2.0)
    task_score = 0.5 * succ + 0.5 * endpoint_acc
    smooth_score = clamp01(ep.smoothness)
    effort_balance = math.exp(-abs(clamp01(ep.user_force_share) - clamp01(ep.m_star)) / 0.22)
    comp_control = 1.0 - clamp01(ep.compensation)
    excess_t = (ep.max_assist_torque - 0.65) if ep.max_assist_torque > 0.65 else 0.0
    load_safety = math.exp(-excess_t / 0.20)
    comfort_pain = 0.5 * clamp01(ep.comfort) + 0.5 * (1.0 - clamp01(ep.pain))

    phase = _normalize_phase(int(ep.rehab_phase))
    if phase == RehabPhase.MIDDLE:
        linear_p = (
            0.28 * task_score
            + 0.15 * smooth_score
            + 0.18 * effort_balance
            + 0.15 * comp_control
            + 0.10 * load_safety
            + 0.14 * comfort_pain
        )
    elif phase == RehabPhase.LATE:
        linear_p = (
            0.30 * task_score
            + 0.15 * smooth_score
            + 0.20 * effort_balance
            + 0.15 * comp_control
            + 0.10 * load_safety
            + 0.10 * comfort_pain
        )
    else:
        linear_p = (
            0.25 * task_score
            + 0.15 * smooth_score
            + 0.15 * effort_balance
            + 0.15 * comp_control
            + 0.10 * load_safety
            + 0.20 * comfort_pain
        )

    instability = bool(ep.abort_event)
    if ep.abort_event:
        gate = 0.0
    elif ep.safety_gate_enabled:
        pain_c = clamp01(ep.pain)
        pain_gate = 1.0 if pain_c <= 0.60 else clamp01((1.0 - pain_c) / 0.40)
        torque_gate = 1.0 if excess_t <= 0.20 else math.exp(-(excess_t - 0.20) / 0.15)
        gate = pain_gate * torque_gate
    else:
        gate = 1.0

    p = clamp01(linear_p * gate)
    return EpisodeScore(
        valid=True,
        p=p,
        linear_p=linear_p,
        gate=gate,
        instability_event=instability,
        status="ok",
    )


def score_wc_drive(ep: WheelchairEpisode) -> WheelchairScore:
    if (
        not ep.valid_sensors
        or not _all_finite(
            (
                ep.distance_m,
                ep.duration_s,
                ep.path_deviation_m,
                ep.comfort,
                ep.anxiety,
                ep.fatigue,
            )
        )
        or ep.duration_s <= 0.0
        or ep.distance_m < 0.0
        or ep.path_deviation_m < 0.0
        or ep.n_stops < 0
        or ep.n_jerky_events < 0
        or ep.collisions < 0
        or ep.near_collisions < 0
        or ep.therapist_interventions < 0
        or ep.avoidance_triggers < 0
    ):
        return WheelchairScore(
            valid=False,
            p=0.0,
            linear_p=0.0,
            safety_score=0.0,
            gate=0.0,
            instability_event=(ep.collisions > 0),
            status="data incomplete",
        )

    succ = 1.0 if ep.task_success else 0.0
    path_acc = math.exp(-ep.path_deviation_m / 0.50)
    task_score = 0.50 * succ + 0.50 * path_acc

    if ep.collisions > 0:
        safety_score = 0.0
    else:
        safety_score = math.exp(
            -(
                0.35 * float(ep.near_collisions)
                + 0.50 * float(ep.therapist_interventions)
                + 0.15 * float(ep.avoidance_triggers)
            )
        )

    dist_scale = (ep.distance_m if ep.distance_m > 1.0 else 1.0) / 10.0
    stops_per_10m = float(ep.n_stops) / dist_scale
    jerks_per_10m = float(ep.n_jerky_events) / dist_scale
    smooth_score = math.exp(-(0.35 * stops_per_10m + 0.65 * jerks_per_10m) / 2.0)

    dur_min = (ep.duration_s / 60.0) if ep.duration_s > 60.0 else 1.0
    assist_burden = (
        float(ep.therapist_interventions) + 0.5 * float(ep.avoidance_triggers)
    ) / dur_min
    aut_bal = math.exp(-assist_burden / 1.5)

    comfort_score = (
        0.40 * clamp01(ep.comfort)
        + 0.30 * (1.0 - clamp01(ep.anxiety))
        + 0.30 * (1.0 - clamp01(ep.fatigue))
    )

    phase = _normalize_phase(int(ep.rehab_phase))
    if phase == RehabPhase.MIDDLE:
        linear_p = (
            0.25 * task_score
            + 0.25 * safety_score
            + 0.18 * smooth_score
            + 0.17 * aut_bal
            + 0.15 * comfort_score
        )
    elif phase == RehabPhase.LATE:
        linear_p = (
            0.30 * task_score
            + 0.22 * safety_score
            + 0.18 * smooth_score
            + 0.20 * aut_bal
            + 0.10 * comfort_score
        )
    else:
        linear_p = (
            0.20 * task_score
            + 0.30 * safety_score
            + 0.15 * smooth_score
            + 0.15 * aut_bal
            + 0.20 * comfort_score
        )

    if ep.collisions > 0:
        safety_score = 0.0
        gate = 0.0
        p = 0.0
        instability_event = True
    else:
        gate = 1.0
        p = clamp01(linear_p)
        instability_event = False

    return WheelchairScore(
        valid=True,
        p=p,
        linear_p=linear_p,
        safety_score=safety_score,
        gate=gate,
        instability_event=instability_event,
        status="ok",
    )


def score_coupled_adl(ep: CoupledADLEpisode) -> CoupledScore:
    if (
        not ep.valid_sensors
        or not ep.valid_knee
        or not ep.valid_ankle
        or not ep.valid_arm
        or not _all_finite((ep.p_knee, ep.p_ankle, ep.p_arm, ep.lambda_weight))
    ):
        return CoupledScore(
            valid=False,
            p=0.0,
            weakest_index=0,
            instability_event=False,
            status="data incomplete",
        )

    v0 = clamp01(ep.p_knee)
    v1 = clamp01(ep.p_ankle)
    v2 = clamp01(ep.p_arm)

    if v0 <= v1 and v0 <= v2:
        weakest_idx = 0
        min_v = v0
    elif v1 <= v2:
        weakest_idx = 1
        min_v = v1
    else:
        weakest_idx = 2
        min_v = v2

    if min_v <= 0.001:
        return CoupledScore(
            valid=True,
            p=0.0,
            weakest_index=weakest_idx,
            instability_event=True,
            status="ok",
        )

    geom = math.pow(v0 * v1 * v2, 1.0 / 3.0)
    lam = clamp01(ep.lambda_weight)
    p_coupled = clamp01(math.pow(min_v, lam) * math.pow(geom, 1.0 - lam))

    return CoupledScore(
        valid=True,
        p=p_coupled,
        weakest_index=weakest_idx,
        instability_event=False,
        status="ok",
    )


def _logistic_phi(tau: float, center: float, steep: float, floor: float) -> tuple[float, float]:
    def sig(x: float) -> float:
        return 1.0 / (1.0 + math.exp(-steep * (x - center)))

    s0 = sig(0.0)
    s1 = sig(1.0)
    span = s1 - s0
    x = clamp01(tau)
    phi = floor * x + (1.0 - floor) * ((sig(x) - s0) / span)
    if tau < 0.0 or tau > 1.0:
        phi_prime = 0.0
    else:
        st = sig(tau)
        phi_prime = floor + (1.0 - floor) * ((steep * st * (1.0 - st)) / span)
    return phi, phi_prime


def kernel_eval(tau: float, phase: int = int(RehabPhase.EARLY), uniform: bool = False) -> tuple[float, float]:
    if not math.isfinite(tau):
        return 0.0, 0.0

    if uniform:
        phi = clamp01(tau)
        phi_prime = 1.0 if (0.0 <= tau <= 1.0) else 0.0
        return phi, phi_prime

    norm_phase = _normalize_phase(int(phase))
    if norm_phase == RehabPhase.MIDDLE:
        return _logistic_phi(tau, center=0.76, steep=7.0, floor=0.22)
    if norm_phase == RehabPhase.LATE:
        tau0 = 0.55
        power = 2.6
        floor = 0.20
        span = 0.45
        x = clamp01(tau)
        if x > tau0:
            phi = floor * x + (1.0 - floor) * math.pow((x - tau0) / span, power)
        else:
            phi = floor * x
        if tau < 0.0 or tau > 1.0:
            phi_prime = 0.0
        elif tau <= tau0:
            phi_prime = floor
        else:
            phi_prime = floor + (1.0 - floor) * (power / span) * math.pow((tau - tau0) / span, power - 1.0)
        return phi, phi_prime

    return _logistic_phi(tau, center=0.68, steep=6.5, floor=0.25)


def kernel_phi(tau: float, phase: int = int(RehabPhase.EARLY), uniform: bool = False) -> float:
    return kernel_eval(tau, phase=phase, uniform=uniform)[0]


def kernel_phi_prime(tau: float, phase: int = int(RehabPhase.EARLY), uniform: bool = False) -> float:
    return kernel_eval(tau, phase=phase, uniform=uniform)[1]


def summarize_slice(
    items: Sequence[tuple[float, bool]],
    phase: int = int(RehabPhase.EARLY),
    uniform: bool = False,
) -> SessionSliceSummary:
    n_total = len(items)
    valid_ps: list[float] = []
    for p_val, is_valid in items:
        if is_valid and math.isfinite(p_val) and 0.0 <= p_val <= 1.0:
            valid_ps.append(float(p_val))

    n_valid = len(valid_ps)
    incomplete_count = n_total - n_valid

    if n_valid > 0:
        valid_coverage = float(n_valid) / float(n_total)
        mean_p = sum(valid_ps) / float(n_valid)
        k_phi = sum(kernel_phi(p, phase=phase, uniform=uniform) for p in valid_ps) / float(n_valid)
        a50 = float(sum(1 for p in valid_ps if p > 0.50)) / float(n_valid)
        a70 = float(sum(1 for p in valid_ps if p > 0.70)) / float(n_valid)
        a85 = float(sum(1 for p in valid_ps if p > 0.85)) / float(n_valid)
    else:
        valid_coverage = 0.0
        mean_p = 0.0
        k_phi = 0.0
        a50 = 0.0
        a70 = 0.0
        a85 = 0.0

    data_incomplete = (incomplete_count > 0) or (n_valid == 0)
    status = "data incomplete" if data_incomplete else "ok"

    return SessionSliceSummary(
        n_total=n_total,
        n_valid=n_valid,
        incomplete_count=incomplete_count,
        valid_coverage=valid_coverage,
        mean_p=mean_p,
        k_phi=k_phi,
        a50=a50,
        a70=a70,
        a85=a85,
        data_incomplete=data_incomplete,
        status=status,
    )
