"""Session summaries, multi-session trajectories, cohort comparison, and body-wide vector R."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import math
from typing import Any, Literal

from zoe_gam1.accessible_volume import (
    DEFAULT_TAU_GRID,
    clamp01,
    compute_k_phi,
    exact_staircase_integral,
    get_phi_lens,
    normalized_accessible_volume,
    survival_curve_points,
)


DeviceModality = Literal["knee", "ankle", "hip", "arm"]
CANONICAL_DEVICES: tuple[DeviceModality, ...] = ("knee", "ankle", "hip", "arm")
CANONICAL_LENSES: tuple[str, ...] = ("uniform", "early", "late", "luxury")


def _linear_quantile(sorted_vals: Sequence[float], q: float) -> float:
    """Linear-interpolated quantile on sorted values in [0, 1]."""
    n = len(sorted_vals)
    if n == 0:
        return 0.0
    if n == 1:
        return float(sorted_vals[0])
    pos = q * (n - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    frac = pos - lo
    return float(sorted_vals[lo]) * (1.0 - frac) + float(sorted_vals[hi]) * frac


def _validate_device(device: str) -> DeviceModality:
    if device not in CANONICAL_DEVICES:
        valid = ", ".join(CANONICAL_DEVICES)
        raise ValueError(f"Unknown device modality {device!r}; expected one of: {valid}")
    return device  # type: ignore[return-value]


@dataclass(frozen=True)
class SessionSummary:
    """Aggregated accessible-volume and K_phi summary for a single device session."""

    device: DeviceModality
    subject: str
    session: str
    controller_version: str
    week_of_rehab: int
    n_cycles: int
    mean_p: float
    median_p: float
    p25: float
    p75: float
    min_p: float
    max_p: float
    a_tilde_050: float
    a_tilde_070: float
    a_tilde_085: float
    k_phi_uniform: float
    k_phi_early: float
    k_phi_late: float
    k_phi_luxury: float
    layer_cake_integral_check: float
    scores: tuple[float, ...]
    safety_violation_count: int = 0
    torque_saturated_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        step_curve = [
            {"tau": tau, "a_tilde": a_tilde}
            for tau, a_tilde in survival_curve_points(self.scores, DEFAULT_TAU_GRID)
        ]
        return {
            "device": self.device,
            "subject": self.subject,
            "session": self.session,
            "controller_version": self.controller_version,
            "week_of_rehab": self.week_of_rehab,
            "n_cycles": self.n_cycles,
            "mean_p": self.mean_p,
            "median_p": self.median_p,
            "p25": self.p25,
            "p75": self.p75,
            "min_p": self.min_p,
            "max_p": self.max_p,
            "a_tilde_050": self.a_tilde_050,
            "a_tilde_070": self.a_tilde_070,
            "a_tilde_085": self.a_tilde_085,
            "k_phi": {
                "uniform": self.k_phi_uniform,
                "early": self.k_phi_early,
                "late": self.k_phi_late,
                "luxury": self.k_phi_luxury,
            },
            "layer_cake_integral_check": self.layer_cake_integral_check,
            "safety_violation_count": self.safety_violation_count,
            "torque_saturated_count": self.torque_saturated_count,
            "scores": list(self.scores),
            "step_curve": step_curve,
        }


def summarize_session(
    scores: Sequence[float],
    device: DeviceModality = "knee",
    subject: str = "subj01",
    session: str = "session_01",
    controller_version: str = "ctrl_v5",
    week_of_rehab: int = 1,
    safety_violation_count: int = 0,
    torque_saturated_count: int = 0,
) -> SessionSummary:
    """Compute exact SessionSummary metrics over per-cycle quality scores."""
    dev = _validate_device(device)
    validated = tuple(clamp01(s) for s in scores)
    n = len(validated)
    if n == 0:
        return SessionSummary(
            device=dev,
            subject=subject,
            session=session,
            controller_version=controller_version,
            week_of_rehab=int(week_of_rehab),
            n_cycles=0,
            mean_p=0.0,
            median_p=0.0,
            p25=0.0,
            p75=0.0,
            min_p=0.0,
            max_p=0.0,
            a_tilde_050=0.0,
            a_tilde_070=0.0,
            a_tilde_085=0.0,
            k_phi_uniform=0.0,
            k_phi_early=0.0,
            k_phi_late=0.0,
            k_phi_luxury=0.0,
            layer_cake_integral_check=0.0,
            scores=(),
            safety_violation_count=int(safety_violation_count),
            torque_saturated_count=int(torque_saturated_count),
        )

    ordered = sorted(validated)
    mean_p = sum(validated) / float(n)
    return SessionSummary(
        device=dev,
        subject=subject,
        session=session,
        controller_version=controller_version,
        week_of_rehab=int(week_of_rehab),
        n_cycles=n,
        mean_p=mean_p,
        median_p=_linear_quantile(ordered, 0.50),
        p25=_linear_quantile(ordered, 0.25),
        p75=_linear_quantile(ordered, 0.75),
        min_p=ordered[0],
        max_p=ordered[-1],
        a_tilde_050=normalized_accessible_volume(validated, 0.50),
        a_tilde_070=normalized_accessible_volume(validated, 0.70),
        a_tilde_085=normalized_accessible_volume(validated, 0.85),
        k_phi_uniform=compute_k_phi(validated, "uniform"),
        k_phi_early=compute_k_phi(validated, "early"),
        k_phi_late=compute_k_phi(validated, "late"),
        k_phi_luxury=compute_k_phi(validated, "luxury"),
        layer_cake_integral_check=exact_staircase_integral(validated),
        scores=validated,
        safety_violation_count=int(safety_violation_count),
        torque_saturated_count=int(torque_saturated_count),
    )


@dataclass(frozen=True)
class MultiSessionTrajectory:
    """Ordered sequence of SessionSummary across weeks/sessions for a subject or cohort."""

    device: DeviceModality
    label: str
    sessions: tuple[SessionSummary, ...]

    def __post_init__(self) -> None:
        _validate_device(self.device)
        for item in self.sessions:
            if item.device != self.device:
                raise ValueError(
                    f"MultiSessionTrajectory({self.device!r}) received mismatched session device {item.device!r}"
                )

    @classmethod
    def from_sessions(
        cls,
        sessions: Sequence[SessionSummary],
        device: DeviceModality | None = None,
        label: str = "cohort",
        sort_by_week: bool = True,
    ) -> "MultiSessionTrajectory":
        if not sessions:
            dev = _validate_device(device or "knee")
            return cls(device=dev, label=label, sessions=())
        dev = _validate_device(device or sessions[0].device)
        ordered = (
            tuple(sorted(sessions, key=lambda s: (s.week_of_rehab, s.session, s.subject)))
            if sort_by_week
            else tuple(sessions)
        )
        return cls(device=dev, label=label, sessions=ordered)

    def mean_p_series(self) -> list[float]:
        return [s.mean_p for s in self.sessions]

    def a_tilde_series(self, tau: float) -> list[float]:
        return [normalized_accessible_volume(s.scores, tau) for s in self.sessions]

    def k_phi_series(self, lens: str = "late") -> list[float]:
        get_phi_lens(lens)
        attr_map = {
            "uniform": "k_phi_uniform",
            "early": "k_phi_early",
            "late": "k_phi_late",
            "luxury": "k_phi_luxury",
        }
        if lens in attr_map:
            attr = attr_map[lens]
            return [float(getattr(s, attr)) for s in self.sessions]
        return [compute_k_phi(s.scores, lens) for s in self.sessions]

    def delta_last_minus_first(self, lens: str = "late") -> float:
        series = self.k_phi_series(lens)
        if len(series) < 2:
            return 0.0
        return series[-1] - series[0]


@dataclass(frozen=True)
class BodyWideAutonomyVector:
    """Unified 4-device autonomy vector R = (K_phi^knee, K_phi^ankle, K_phi^hip, K_phi^arm)."""

    R: tuple[float, float, float, float]
    lens: str
    l2_norm: float
    mean_k_phi: float
    min_k_phi: float
    bottleneck_device: DeviceModality
    by_device: dict[str, float]

    def to_dict(self) -> dict[str, Any]:
        return {
            "R": list(self.R),
            "by_device": dict(self.by_device),
            "l2_norm": self.l2_norm,
            "mean_k_phi": self.mean_k_phi,
            "min_k_phi": self.min_k_phi,
            "bottleneck_device": self.bottleneck_device,
        }


def compute_body_wide_vector(
    device_scores: Mapping[str, Sequence[float]],
    lens: str = "late",
) -> BodyWideAutonomyVector:
    """Compute R = (K_phi^knee, K_phi^ankle, K_phi^hip, K_phi^arm) and bottleneck device."""
    phi_lens = get_phi_lens(lens)
    unknown = set(device_scores.keys()) - set(CANONICAL_DEVICES)
    if unknown:
        raise ValueError(f"Unknown device keys in device_scores: {sorted(unknown)}")

    by_device: dict[str, float] = {}
    vals: list[float] = []
    for dev in CANONICAL_DEVICES:
        scores = device_scores.get(dev, ())
        k_val = compute_k_phi(scores, phi_lens)
        by_device[dev] = k_val
        vals.append(k_val)

    r_tuple = (vals[0], vals[1], vals[2], vals[3])
    l2_norm = math.sqrt(sum(v * v for v in r_tuple))
    mean_k = sum(r_tuple) / 4.0
    min_k = min(r_tuple)
    bottleneck = CANONICAL_DEVICES[r_tuple.index(min_k)]

    return BodyWideAutonomyVector(
        R=r_tuple,
        lens=phi_lens.name,
        l2_norm=l2_norm,
        mean_k_phi=mean_k,
        min_k_phi=min_k,
        bottleneck_device=bottleneck,
        by_device=by_device,
    )


def _aggregate_device_sessions(sessions: Sequence[SessionSummary]) -> dict[str, Any]:
    pooled_scores: list[float] = []
    safety_violations = 0
    torque_sats = 0
    for s in sessions:
        pooled_scores.extend(s.scores)
        safety_violations += s.safety_violation_count
        torque_sats += s.torque_saturated_count

    n_sessions = len(sessions)
    n_cycles = len(pooled_scores)
    if n_cycles == 0:
        return {
            "n_sessions": n_sessions,
            "n_cycles": 0,
            "mean_p": 0.0,
            "median_p": 0.0,
            "p25": 0.0,
            "p75": 0.0,
            "min_p": 0.0,
            "max_p": 0.0,
            "a_tilde_050": 0.0,
            "a_tilde_070": 0.0,
            "a_tilde_085": 0.0,
            "k_phi": {lens: 0.0 for lens in CANONICAL_LENSES},
            "safety_violation_count": safety_violations,
            "torque_saturated_count": torque_sats,
            "step_curve": [
                {"tau": tau, "a_tilde": 0.0} for tau in DEFAULT_TAU_GRID
            ],
        }

    ordered = sorted(pooled_scores)
    return {
        "n_sessions": n_sessions,
        "n_cycles": n_cycles,
        "mean_p": sum(pooled_scores) / float(n_cycles),
        "median_p": _linear_quantile(ordered, 0.50),
        "p25": _linear_quantile(ordered, 0.25),
        "p75": _linear_quantile(ordered, 0.75),
        "min_p": ordered[0],
        "max_p": ordered[-1],
        "a_tilde_050": normalized_accessible_volume(pooled_scores, 0.50),
        "a_tilde_070": normalized_accessible_volume(pooled_scores, 0.70),
        "a_tilde_085": normalized_accessible_volume(pooled_scores, 0.85),
        "k_phi": {lens: compute_k_phi(pooled_scores, lens) for lens in CANONICAL_LENSES},
        "safety_violation_count": safety_violations,
        "torque_saturated_count": torque_sats,
        "step_curve": [
            {"tau": tau, "a_tilde": a_tilde}
            for tau, a_tilde in survival_curve_points(pooled_scores, DEFAULT_TAU_GRID)
        ],
    }


@dataclass(frozen=True)
class CohortComparison:
    """Multi-subject, multi-device cohort comparison between baseline and candidate controllers."""

    baseline_controller: str
    candidate_controller: str
    n_sessions: int
    ctrl_v4: dict[str, Any]
    ctrl_v5: dict[str, Any]
    deltas_v5_minus_v4: dict[str, Any]
    by_controller: dict[str, dict[str, Any]]

    @property
    def delta_ctrl_v5_minus_v4(self) -> dict[str, Any]:
        return self.deltas_v5_minus_v4

    def to_dict(self) -> dict[str, Any]:
        return {
            self.baseline_controller: self.ctrl_v4,
            self.candidate_controller: self.ctrl_v5,
            "deltas_v5_minus_v4": self.deltas_v5_minus_v4,
        }


def compare_controllers(
    summaries: Sequence[SessionSummary],
    baseline_controller: str = "ctrl_v4",
    candidate_controller: str = "ctrl_v5",
) -> CohortComparison:
    """Aggregate sessions by controller & device and compute deltas and body-wide vectors."""
    grouped: dict[str, dict[DeviceModality, list[SessionSummary]]] = {}
    for summary in summaries:
        ctrl_bucket = grouped.setdefault(summary.controller_version, {d: [] for d in CANONICAL_DEVICES})
        ctrl_bucket[summary.device].append(summary)

    def _build_controller_block(ctrl_name: str) -> dict[str, Any]:
        dev_buckets = grouped.get(ctrl_name, {d: [] for d in CANONICAL_DEVICES})
        by_device: dict[str, Any] = {}
        pooled_by_device: dict[str, list[float]] = {}
        for dev in CANONICAL_DEVICES:
            dev_sessions = dev_buckets.get(dev, [])
            by_device[dev] = _aggregate_device_sessions(dev_sessions)
            scores: list[float] = []
            for s in dev_sessions:
                scores.extend(s.scores)
            pooled_by_device[dev] = scores

        body_wide_vector: dict[str, Any] = {}
        for lens in CANONICAL_LENSES:
            vec = compute_body_wide_vector(pooled_by_device, lens=lens)
            body_wide_vector[lens] = vec.to_dict()

        return {
            "by_device": by_device,
            "body_wide_vector": body_wide_vector,
        }

    all_controllers = sorted(set(grouped.keys()) | {baseline_controller, candidate_controller})
    by_controller = {ctrl: _build_controller_block(ctrl) for ctrl in all_controllers}

    base_block = by_controller[baseline_controller]
    cand_block = by_controller[candidate_controller]

    delta_by_device: dict[str, Any] = {}
    for dev in CANONICAL_DEVICES:
        b = base_block["by_device"][dev]
        c = cand_block["by_device"][dev]
        delta_by_device[dev] = {
            "mean_p": c["mean_p"] - b["mean_p"],
            "median_p": c["median_p"] - b["median_p"],
            "a_tilde_050": c["a_tilde_050"] - b["a_tilde_050"],
            "a_tilde_070": c["a_tilde_070"] - b["a_tilde_070"],
            "a_tilde_085": c["a_tilde_085"] - b["a_tilde_085"],
            "k_phi": {
                lens: c["k_phi"][lens] - b["k_phi"][lens]
                for lens in CANONICAL_LENSES
            },
        }

    delta_bwv: dict[str, Any] = {}
    for lens in CANONICAL_LENSES:
        b_vec = base_block["body_wide_vector"][lens]
        c_vec = cand_block["body_wide_vector"][lens]
        delta_bwv[lens] = {
            "R_delta": [c_val - b_val for c_val, b_val in zip(c_vec["R"], b_vec["R"])],
            "mean_k_phi_delta": c_vec["mean_k_phi"] - b_vec["mean_k_phi"],
            "min_k_phi_delta": c_vec["min_k_phi"] - b_vec["min_k_phi"],
            "l2_norm_delta": c_vec["l2_norm"] - b_vec["l2_norm"],
        }

    deltas = {
        "by_device": delta_by_device,
        "body_wide_vector": delta_bwv,
    }

    return CohortComparison(
        baseline_controller=baseline_controller,
        candidate_controller=candidate_controller,
        n_sessions=len(summaries),
        ctrl_v4=base_block,
        ctrl_v5=cand_block,
        deltas_v5_minus_v4=deltas,
        by_controller=by_controller,
    )
