"""A_tau(p) intra-session safety drift alerts and advisory pause/review evaluator.

Computational biomechanics and assistive-robotics research instrumentation only
(not a cleared medical device, clinical diagnosis, or patient treatment recommendation).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Optional

from zoe_gam1.accessible_volume import (
    clamp01,
    ensure_finite,
    ensure_optional_finite,
    normalized_accessible_volume,
)
from zoe_gam1.constitution import CONSTITUTIONAL_FRAMING, NON_CLINICAL_DISCLAIMER


ALERT_CODE_ADVISORY_PAUSE_REVIEW = "ADVISORY_PAUSE_REVIEW"
PAIN_GATE_THRESHOLD = 0.60


def _extract_safety_flag(item: Any) -> bool:
    """Interpret bool/int or mapping safety flag record for one cycle."""
    if isinstance(item, bool):
        return item
    if isinstance(item, int):
        return item != 0
    if isinstance(item, Mapping):
        nested = item.get("safety_flags")
        if isinstance(nested, Mapping):
            return any(
                bool(nested.get(k, False))
                for k in ("joint_safety_violation", "stability_intervention", "major_instability")
            )
        return any(
            bool(item.get(k, False))
            for k in ("joint_safety_violation", "stability_intervention", "major_instability")
        )
    return bool(item)


@dataclass(frozen=True)
class SafetyDriftAlert:
    """Single rolling-window A_0.50 drift or repeated safety/pain-gate advisory."""

    alert_code: str
    severity: str
    window_start_idx: int
    window_end_idx: int
    baseline_a_050: float
    rolling_a_050: float
    a_050_drop: float
    safety_flag_count: int
    pain_flag_count: int
    reasons: tuple[str, ...]
    advisory_only: bool = True
    clinical_action_authorized: bool = False
    message: str = ""

    def __post_init__(self) -> None:
        if self.advisory_only is not True or self.clinical_action_authorized is not False:
            raise ValueError(
                "SafetyDriftAlert must enforce advisory_only=True and clinical_action_authorized=False"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "alert_code": self.alert_code,
            "severity": self.severity,
            "window_start_idx": self.window_start_idx,
            "window_end_idx": self.window_end_idx,
            "baseline_a_050": self.baseline_a_050,
            "rolling_a_050": self.rolling_a_050,
            "a_050_drop": self.a_050_drop,
            "safety_flag_count": self.safety_flag_count,
            "pain_flag_count": self.pain_flag_count,
            "reasons": list(self.reasons),
            "advisory_only": self.advisory_only,
            "clinical_action_authorized": self.clinical_action_authorized,
            "message": self.message,
        }


@dataclass(frozen=True)
class SessionDriftReport:
    """Intra-session A_tau(p) safety drift report with strict constitutional framing."""

    subject_id: str
    session_id: str
    device: str
    controller_version: str
    n_cycles: int
    window_size: int
    baseline_a_050: float
    min_rolling_a_050: float
    max_a_050_drop: float
    status: str
    alerts: tuple[SafetyDriftAlert, ...] = ()
    schema_type: str = "safety_drift_report"
    schema_version: str = "1.0.0"
    advisory_only: bool = True
    clinical_action_authorized: bool = False
    constitutional: dict[str, object] = field(
        default_factory=lambda: CONSTITUTIONAL_FRAMING.to_dict()
    )

    def __post_init__(self) -> None:
        if self.advisory_only is not True or self.clinical_action_authorized is not False:
            raise ValueError(
                "SessionDriftReport must enforce advisory_only=True and clinical_action_authorized=False"
            )

    @property
    def has_alerts(self) -> bool:
        return len(self.alerts) > 0

    @property
    def cure_claim(self) -> bool:
        return False

    @property
    def wet_lab_validation_required(self) -> bool:
        return True

    @property
    def sentience_claimed(self) -> bool:
        return False

    @property
    def zoe_clone_claimed(self) -> bool:
        return False

    @property
    def l5_agi_qualified(self) -> bool:
        return False

    @property
    def disclaimer(self) -> str:
        return NON_CLINICAL_DISCLAIMER

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_type": self.schema_type,
            "schema_version": self.schema_version,
            "constitutional": dict(self.constitutional),
            "advisory_only": self.advisory_only,
            "clinical_action_authorized": self.clinical_action_authorized,
            "cure_claim": self.cure_claim,
            "wet_lab_validation_required": self.wet_lab_validation_required,
            "sentience_claimed": self.sentience_claimed,
            "zoe_clone_claimed": self.zoe_clone_claimed,
            "l5_agi_qualified": self.l5_agi_qualified,
            "disclaimer": self.disclaimer,
            "subject_id": self.subject_id,
            "session_id": self.session_id,
            "device": self.device,
            "controller_version": self.controller_version,
            "n_cycles": self.n_cycles,
            "window_size": self.window_size,
            "baseline_a_050": self.baseline_a_050,
            "min_rolling_a_050": self.min_rolling_a_050,
            "max_a_050_drop": self.max_a_050_drop,
            "status": self.status,
            "has_alerts": self.has_alerts,
            "alert_count": len(self.alerts),
            "alerts": [a.to_dict() for a in self.alerts],
        }


def evaluate_session_safety_drift(
    scores: Sequence[float],
    *,
    subject_id: str = "subj01",
    session_id: str = "session_01",
    device: str = "knee",
    controller_version: str = "ctrl_v5",
    window_size: int = 5,
    safety_flags: Optional[Sequence[Any]] = None,
    pain_ratings: Optional[Sequence[Optional[float]]] = None,
    drop_threshold: float = 0.15,
    floor_threshold: float = 0.60,
    flag_threshold: int = 2,
) -> SessionDriftReport:
    """Evaluate intra-session A_0.50 drop, floor breach, and repeated safety/pain flags.

    Triggers ADVISORY_PAUSE_REVIEW (advisory_only=True, clinical_action_authorized=False)
    when any rolling window exhibits:
      1. baseline_a_050 - rolling_a_050 >= drop_threshold (default 0.15), OR
      2. rolling_a_050 < floor_threshold (default 0.60), OR
      3. safety_flag_count + pain_flag_count >= flag_threshold (default 2) or
         either individual count >= flag_threshold.
    """
    if isinstance(window_size, bool) or int(window_size) < 1:
        raise ValueError(f"window_size must be an integer >= 1, got {window_size!r}")
    w_req = int(window_size)
    drop_thr = ensure_finite(drop_threshold, name="drop_threshold")
    floor_thr = ensure_finite(floor_threshold, name="floor_threshold")
    if isinstance(flag_threshold, bool) or int(flag_threshold) < 1:
        raise ValueError(f"flag_threshold must be an integer >= 1, got {flag_threshold!r}")
    flag_thr = int(flag_threshold)

    validated_scores = [clamp01(s) for s in scores]
    n = len(validated_scores)

    if safety_flags is not None:
        if len(safety_flags) != n:
            raise ValueError(
                f"safety_flags length ({len(safety_flags)}) must match scores length ({n})"
            )
        parsed_safety = [_extract_safety_flag(item) for item in safety_flags]
    else:
        parsed_safety = [False] * n

    if pain_ratings is not None:
        if len(pain_ratings) != n:
            raise ValueError(
                f"pain_ratings length ({len(pain_ratings)}) must match scores length ({n})"
            )
        parsed_pain: list[bool] = []
        for val in pain_ratings:
            finite_val = ensure_optional_finite(val, name="pain_rating")
            parsed_pain.append(finite_val is not None and clamp01(finite_val) > PAIN_GATE_THRESHOLD)
    else:
        parsed_pain = [False] * n

    if n == 0:
        return SessionDriftReport(
            subject_id=subject_id,
            session_id=session_id,
            device=device,
            controller_version=controller_version,
            n_cycles=0,
            window_size=w_req,
            baseline_a_050=0.0,
            min_rolling_a_050=0.0,
            max_a_050_drop=0.0,
            status="NOMINAL",
            alerts=(),
        )

    eff_w = min(w_req, n)
    baseline_a_050 = normalized_accessible_volume(validated_scores[:eff_w], 0.50)

    alerts: list[SafetyDriftAlert] = []
    min_rolling = 1.0
    max_drop = 0.0

    for start in range(0, n - eff_w + 1):
        end = start + eff_w
        win_scores = validated_scores[start:end]
        rolling_a_050 = normalized_accessible_volume(win_scores, 0.50)
        drop = max(0.0, baseline_a_050 - rolling_a_050)
        min_rolling = min(min_rolling, rolling_a_050)
        max_drop = max(max_drop, drop)

        s_count = sum(1 for flag in parsed_safety[start:end] if flag)
        p_count = sum(1 for flag in parsed_pain[start:end] if flag)
        combined_flags = s_count + p_count

        reasons: list[str] = []
        if drop + 1e-12 >= drop_thr:
            reasons.append(f"rolling_a050_drop>={drop_thr:.2f}")
        if rolling_a_050 + 1e-12 < floor_thr:
            reasons.append(f"rolling_a050<{floor_thr:.2f}")
        if s_count >= flag_thr:
            reasons.append(f"repeated_safety_flags>={flag_thr}")
        if p_count >= flag_thr:
            reasons.append(f"repeated_pain_gate_flags>={flag_thr}")
        if combined_flags >= flag_thr and s_count > 0 and p_count > 0:
            reasons.append(f"combined_safety_pain_flags>={flag_thr}")

        if reasons:
            severity = "high" if (rolling_a_050 < 0.45 or combined_flags >= flag_thr + 1) else "advisory"
            msg = (
                f"Advisory pause/review on cycles [{start}..{end - 1}]: "
                + ", ".join(reasons)
                + f" (rolling A_0.50={rolling_a_050:.3f}, baseline={baseline_a_050:.3f}). "
                + NON_CLINICAL_DISCLAIMER
            )
            alerts.append(
                SafetyDriftAlert(
                    alert_code=ALERT_CODE_ADVISORY_PAUSE_REVIEW,
                    severity=severity,
                    window_start_idx=start,
                    window_end_idx=end - 1,
                    baseline_a_050=baseline_a_050,
                    rolling_a_050=rolling_a_050,
                    a_050_drop=drop,
                    safety_flag_count=s_count,
                    pain_flag_count=p_count,
                    reasons=tuple(reasons),
                    message=msg,
                )
            )

    status = ALERT_CODE_ADVISORY_PAUSE_REVIEW if alerts else "NOMINAL"
    return SessionDriftReport(
        subject_id=subject_id,
        session_id=session_id,
        device=device,
        controller_version=controller_version,
        n_cycles=n,
        window_size=eff_w,
        baseline_a_050=baseline_a_050,
        min_rolling_a_050=min_rolling,
        max_a_050_drop=max_drop,
        status=status,
        alerts=tuple(alerts),
    )


def _coerce_session_record(item: Any) -> dict[str, Any]:
    if isinstance(item, Mapping):
        if "overall" in item and "subject_id" in item:
            overall = item["overall"] if isinstance(item["overall"], Mapping) else {}
            return {
                "subject": str(item.get("subject_id", "subj01")),
                "session": str(item.get("session_id", "session_01")),
                "device": str(item.get("device", "overall")),
                "controller_version": str(item.get("controller_version", "ctrl_v5")),
                "scores": list(overall.get("scores", ())),
                "safety_flags": item.get("safety_flags"),
                "pain_ratings": item.get("pain_ratings"),
            }
        return {
            "subject": str(item.get("subject", item.get("subject_id", "subj01"))),
            "session": str(item.get("session", item.get("session_id", "session_01"))),
            "device": str(item.get("device", item.get("modality", "knee"))),
            "controller_version": str(item.get("controller_version", "ctrl_v5")),
            "scores": list(item.get("scores", ())),
            "safety_flags": item.get("safety_flags"),
            "pain_ratings": item.get("pain_ratings"),
        }
    return {
        "subject": str(getattr(item, "subject", "subj01")),
        "session": str(getattr(item, "session", "session_01")),
        "device": str(getattr(item, "device", "knee")),
        "controller_version": str(getattr(item, "controller_version", "ctrl_v5")),
        "scores": list(getattr(item, "scores", ())),
        "safety_flags": getattr(item, "safety_flags", None),
        "pain_ratings": getattr(item, "pain_ratings", None),
    }


def evaluate_subject_alerts(
    sessions: Sequence[Any],
    subject_id: Optional[str] = None,
    *,
    window_size: int = 5,
    drop_threshold: float = 0.15,
    floor_threshold: float = 0.60,
    flag_threshold: int = 2,
) -> dict[str, Any]:
    """Evaluate A_tau(p) safety drift advisories across sessions for a participant or cohort."""
    reports: list[dict[str, Any]] = []
    alert_sessions = 0
    total_alerts = 0

    for raw_item in sessions:
        rec = _coerce_session_record(raw_item)
        if subject_id is not None and rec["subject"] != subject_id:
            continue
        report = evaluate_session_safety_drift(
            rec["scores"],
            subject_id=rec["subject"],
            session_id=rec["session"],
            device=rec["device"],
            controller_version=rec["controller_version"],
            window_size=window_size,
            safety_flags=rec["safety_flags"],
            pain_ratings=rec["pain_ratings"],
            drop_threshold=drop_threshold,
            floor_threshold=floor_threshold,
            flag_threshold=flag_threshold,
        )
        if report.has_alerts:
            alert_sessions += 1
            total_alerts += len(report.alerts)
        reports.append(report.to_dict())

    overall_status = ALERT_CODE_ADVISORY_PAUSE_REVIEW if alert_sessions > 0 else "NOMINAL"
    return {
        "schema_type": "subject_safety_alerts",
        "schema_version": "1.0.0",
        "constitutional": CONSTITUTIONAL_FRAMING.to_dict(),
        **CONSTITUTIONAL_FRAMING.to_dict(),
        "subject_id": subject_id if subject_id is not None else "all",
        "n_sessions": len(reports),
        "alert_session_count": alert_sessions,
        "total_alert_count": total_alerts,
        "status": overall_status,
        "sessions": reports,
    }
