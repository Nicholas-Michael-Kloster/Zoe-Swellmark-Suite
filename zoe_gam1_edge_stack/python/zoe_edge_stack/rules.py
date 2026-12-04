"""Zoe Swellmark GAM-1 Edge Stack: Longitudinal protocol rule engine (S1-P3).

Non-clinical computational research and instrumentation prototype only.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .scorers import PType, RehabPhase


@dataclass(frozen=True)
class SessionSummary:
    rehab_phase: int
    n_valid: int
    a50: float
    a70: float
    a85: float
    mean_pain: float
    aborts: int
    instability_count: int
    p_type: int = int(PType.ARM_REACH)
    n_total: int = 0
    incomplete_count: int = 0
    k_phi: float = 0.0


@dataclass(frozen=True)
class RuleEvaluation:
    s1: bool
    s2: bool
    q1: bool
    q2: bool
    p1: bool
    p2: bool
    p3: bool
    conjunctive_gate_passed: bool
    advisory_only: bool = True
    clinical_action_authorized: bool = False
    cure_claim: bool = False
    wet_lab_validation_required: bool = True
    sentience_claimed: bool = False
    zoe_clone_claimed: bool = False
    l5_agi_qualified: bool = False
    actuator_command_issued: bool = False


def evaluate_rules(
    modality: int,
    sessions: Sequence[SessionSummary],
    days_without_major_instability: int = 0,
) -> RuleEvaluation:
    mod = int(modality)
    if mod < 0 or mod > 4:
        raise ValueError(f"invalid modality: {modality!r}")

    m = len(sessions)
    if m == 0:
        return RuleEvaluation(
            s1=False,
            s2=False,
            q1=False,
            q2=False,
            p1=False,
            p2=False,
            p3=False,
            conjunctive_gate_passed=False,
        )

    latest = sessions[-1]

    s1 = (
        latest.instability_count >= 2
        or latest.aborts >= 1
        or latest.a50 < 0.40
        or latest.mean_pain > 0.60
        or (m >= 2 and (sessions[-2].a50 - latest.a50) >= 0.25)
    )

    total_n_valid = sum(max(0, s.n_valid) for s in sessions)
    if total_n_valid > 0:
        pooled_a50 = sum(max(0, s.n_valid) * s.a50 for s in sessions) / float(total_n_valid)
    else:
        pooled_a50 = 0.0

    s2_threshold = (
        0.60
        if mod
        in (
            int(PType.KNEE_GAIT),
            int(PType.ANKLE_GAIT),
            int(PType.TASK_WALK_CARRY_PLACE),
        )
        else 0.50
    )
    s2 = (total_n_valid > 100) and (pooled_a50 < s2_threshold)

    raw_phase = int(latest.rehab_phase)
    if (
        raw_phase in (int(RehabPhase.UNKNOWN), int(RehabPhase.EARLY))
        or raw_phase < 0
        or raw_phase > 3
    ):
        norm_phase = int(RehabPhase.EARLY)
    else:
        norm_phase = raw_phase

    is_early_or_unknown = norm_phase == int(RehabPhase.EARLY)
    q1 = (
        is_early_or_unknown
        and m >= 2
        and sessions[-1].a70 < 0.30
        and sessions[-2].a70 < 0.30
        and abs(sessions[-1].a70 - sessions[-2].a70) < 0.05
    )

    q2 = (
        norm_phase == int(RehabPhase.LATE)
        and m >= 4
        and all(0.50 <= s.a70 <= 0.70 and s.a85 < 0.20 for s in sessions[-4:])
    )

    p1 = (
        (not s1)
        and (not s2)
        and m >= 3
        and all(s.a70 > 0.70 and s.a85 > 0.30 for s in sessions[-3:])
    )

    conjunctive_gate_passed = (
        (not s1)
        and (not s2)
        and m >= 2
        and all(
            s.a70 >= 0.65 and s.mean_pain <= 0.20 and s.aborts == 0
            for s in sessions[-2:]
        )
    )
    p2 = conjunctive_gate_passed and is_early_or_unknown

    if mod == int(PType.TASK_WALK_CARRY_PLACE):
        p3 = (
            (not s1)
            and (not s2)
            and days_without_major_instability >= 14
            and latest.a70 > 0.60
            and latest.instability_count == 0
            and latest.aborts == 0
        )
    else:
        p3 = False

    return RuleEvaluation(
        s1=s1,
        s2=s2,
        q1=q1,
        q2=q2,
        p1=p1,
        p2=p2,
        p3=p3,
        conjunctive_gate_passed=conjunctive_gate_passed,
    )
