#!/usr/bin/env python3
"""Zoe Swellmark AM-1 Rehab Black Box Flight Data Recorder (FDR).

Maintains a circular 300.0 s timeline buffer of timestamped kinematics, p(x),
rolling A_0.5,w / A_0.7,w, and instability markers, exporting deterministic
AUTONOMY_BLACKBOX_FDR_V1 JSON for offline and loopback web rewind.
"""

from __future__ import annotations

import argparse
from collections import deque
from dataclasses import dataclass
import json
import math
from typing import Deque, Dict, List, Optional

CONSTITUTIONAL_INVARIANTS: Dict[str, bool] = {
    "advisory_only": True,
    "clinical_action_authorized": False,
    "cure_claim": False,
    "wet_lab_validation_required": True,
    "sentience_claimed": False,
    "zoe_clone_claimed": False,
    "l5_agi_qualified": False,
}


def clamp01(x: float) -> float:
    """Clamp to [0.0, 1.0]; non-finite (NaN, inf, -inf) maps to 0.0."""
    val = float(x)
    if not math.isfinite(val) or val < 0.0:
        return 0.0
    if val > 1.0:
        return 1.0
    return val


def finite_or(x: float, default: float = 0.0) -> float:
    """Return finite float(x) or default if NaN/inf."""
    val = float(x)
    return val if math.isfinite(val) else default


@dataclass(frozen=True)
class FdrSample:
    t_s: float
    cycle_idx: int
    angle_deg: float
    torque_nm: float
    gait_phase: float
    p_value: float
    a_05_w: float
    a_07_w: float
    instability_flag: bool
    instability_alert: bool
    alert_reason: str


@dataclass(frozen=True)
class InstabilityMarker:
    marker_idx: int
    t_s: float
    cycle_idx: int
    reason: str
    p_value: float
    a_05_w: float
    a_07_w: float


class BlackBoxRecorder:
    """Circular 300.0 s Rehab Black Box FDR buffer."""

    def __init__(
        self,
        subject: str = "SUBJ001",
        session: str = "S01",
        retention_window_s: float = 300.0,
        window_size: int = 10,
    ) -> None:
        if retention_window_s <= 0.0:
            raise ValueError("retention_window_s must be positive")
        if window_size <= 0:
            raise ValueError("window_size must be positive")
        self.subject = subject
        self.session = session
        self.retention_window_s = float(retention_window_s)
        self.window_size = int(window_size)
        self._samples: Deque[FdrSample] = deque()
        self._markers: Deque[InstabilityMarker] = deque()
        self._recent_p: Deque[float] = deque(maxlen=self.window_size)
        self._recent_flags: Deque[bool] = deque(maxlen=self.window_size)
        self._prev_a07_w: Optional[float] = None
        self._total_pushed: int = 0
        self._next_marker_idx: int = 0

    def record(
        self,
        t_s: float,
        cycle_idx: int,
        angle_deg: float,
        torque_nm: float,
        gait_phase: float,
        p_value: float,
        instability_flag: bool = False,
        a_05_w: Optional[float] = None,
        a_07_w: Optional[float] = None,
        alert_reason: Optional[str] = None,
    ) -> FdrSample:
        if not math.isfinite(t_s):
            raise ValueError("t_s must be finite")
        if self._samples and t_s < self._samples[-1].t_s:
            raise ValueError(
                f"Timestamps must be non-decreasing ({t_s} < {self._samples[-1].t_s})"
            )

        p_clamped = clamp01(p_value)
        angle_clean = finite_or(angle_deg, 0.0)
        torque_clean = finite_or(torque_nm, 0.0)
        phase_clean = clamp01(gait_phase)
        self._recent_p.append(p_clamped)
        self._recent_flags.append(bool(instability_flag))

        if a_05_w is None:
            computed_a05 = sum(1 for x in self._recent_p if x > 0.50) / len(self._recent_p)
        else:
            computed_a05 = clamp01(a_05_w)

        if a_07_w is None:
            computed_a07 = sum(1 for x in self._recent_p if x > 0.70) / len(self._recent_p)
        else:
            computed_a07 = clamp01(a_07_w)

        w_len = len(self._recent_p)
        has_flag = any(self._recent_flags)
        computed_alert = False
        computed_reason = ""
        if alert_reason:
            computed_alert = True
            computed_reason = alert_reason
        elif has_flag:
            computed_alert = True
            computed_reason = "kinematic_instability_flag"
        elif w_len >= min(self.window_size, 4) and computed_a05 < (0.40 - 1e-12):
            computed_alert = True
            computed_reason = "low_bandpass_a05"
        elif (
            self._total_pushed >= 3
            and self._prev_a07_w is not None
            and (self._prev_a07_w - computed_a07) >= (0.30 - 1e-12)
        ):
            computed_alert = True
            computed_reason = "sharp_a07_drop"

        sample = FdrSample(
            t_s=round(float(t_s), 6),
            cycle_idx=int(cycle_idx),
            angle_deg=round(angle_clean, 6),
            torque_nm=round(torque_clean, 6),
            gait_phase=round(phase_clean, 6),
            p_value=round(p_clamped, 9),
            a_05_w=round(computed_a05, 9),
            a_07_w=round(computed_a07, 9),
            instability_flag=bool(instability_flag),
            instability_alert=computed_alert,
            alert_reason=computed_reason,
        )
        self._samples.append(sample)
        self._prev_a07_w = computed_a07
        self._total_pushed += 1

        if instability_flag or computed_alert:
            marker_reason = computed_reason or "kinematic_instability_flag"
            self._markers.append(
                InstabilityMarker(
                    marker_idx=self._next_marker_idx,
                    t_s=sample.t_s,
                    cycle_idx=sample.cycle_idx,
                    reason=marker_reason,
                    p_value=sample.p_value,
                    a_05_w=sample.a_05_w,
                    a_07_w=sample.a_07_w,
                )
            )
            self._next_marker_idx += 1

        self._evict_expired(sample.t_s)
        return sample

    def _evict_expired(self, latest_t_s: float) -> None:
        cutoff = latest_t_s - self.retention_window_s - 1e-9
        while self._samples and self._samples[0].t_s < cutoff:
            self._samples.popleft()
        while self._markers and self._markers[0].t_s < cutoff:
            self._markers.popleft()

    @property
    def samples(self) -> List[FdrSample]:
        return list(self._samples)

    @property
    def markers(self) -> List[InstabilityMarker]:
        return list(self._markers)

    def to_dict(self) -> Dict[str, object]:
        samples_list = list(self._samples)
        ts_to_index: Dict[float, int] = {s.t_s: idx for idx, s in enumerate(samples_list)}

        start_s = samples_list[0].t_s if samples_list else 0.0
        end_s = samples_list[-1].t_s if samples_list else 0.0
        span_s = round(end_s - start_s, 6) if samples_list else 0.0

        markers_payload = []
        for m in self._markers:
            markers_payload.append(
                {
                    "marker_idx": m.marker_idx,
                    "t_s": m.t_s,
                    "cycle_idx": m.cycle_idx,
                    "reason": m.reason,
                    "p_value": m.p_value,
                    "a_05_w": m.a_05_w,
                    "a_07_w": m.a_07_w,
                    "sample_index": ts_to_index.get(m.t_s, -1),
                }
            )

        samples_payload = [
            {
                "t_s": s.t_s,
                "cycle_idx": s.cycle_idx,
                "angle_deg": s.angle_deg,
                "torque_nm": s.torque_nm,
                "gait_phase": s.gait_phase,
                "p_value": s.p_value,
                "a_05_w": s.a_05_w,
                "a_07_w": s.a_07_w,
                "instability_flag": s.instability_flag,
                "instability_alert": s.instability_alert,
                "alert_reason": s.alert_reason,
            }
            for s in samples_list
        ]

        return {
            "schema_version": "AUTONOMY_BLACKBOX_FDR_V1",
            "subject": self.subject,
            "session": self.session,
            "retention_window_s": self.retention_window_s,
            "window_size": self.window_size,
            "start_s": start_s,
            "end_s": end_s,
            "span_s": span_s,
            "n_samples": len(samples_payload),
            "n_markers": len(markers_payload),
            "samples": samples_payload,
            "markers": markers_payload,
            "constitutional_invariants": dict(CONSTITUTIONAL_INVARIANTS),
        }

    def export_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, allow_nan=False)


def run_self_test() -> int:
    # Build two independent recorders with identical input stream > 300s
    rec_a = BlackBoxRecorder(subject="SUBJ001", session="S_FDR_TEST", retention_window_s=300.0, window_size=10)
    rec_b = BlackBoxRecorder(subject="SUBJ001", session="S_FDR_TEST", retention_window_s=300.0, window_size=10)

    # 360 seconds at 1.0 s step (exceeds 300.0 s window, evicting t < 59.0 s)
    # Inject early instability at t=10s (must be evicted) and late instability at t=320s (must remain)
    for t in range(360):
        t_s = float(t)
        is_early_fault = (t == 10)
        is_late_fault = (t == 320)
        flag = is_early_fault or is_late_fault
        p_val = 0.42 if flag else 0.86
        angle = 32.0 if flag else 56.0
        torque = 22.0 if flag else 6.0
        phase = (t % 10) / 10.0

        rec_a.record(
            t_s=t_s,
            cycle_idx=t,
            angle_deg=angle,
            torque_nm=torque,
            gait_phase=phase,
            p_value=p_val,
            instability_flag=flag,
        )
        rec_b.record(
            t_s=t_s,
            cycle_idx=t,
            angle_deg=angle,
            torque_nm=torque,
            gait_phase=phase,
            p_value=p_val,
            instability_flag=flag,
        )

    json_a = rec_a.export_json()
    json_b = rec_b.export_json()
    assert json_a == json_b, "BlackBoxRecorder JSON export must be deterministic"

    payload = json.loads(json_a)
    assert payload["schema_version"] == "AUTONOMY_BLACKBOX_FDR_V1"
    assert payload["span_s"] <= 300.0 + 1e-6
    assert payload["start_s"] >= 59.0 - 1e-6, f"Expected ring eviction; start_s={payload['start_s']}"
    assert payload["end_s"] == 359.0
    assert payload["n_samples"] == 301  # 59.0 .. 359.0 inclusive = 301 samples spanning 300.0s

    # Early marker at t=10.0s must have been evicted; late marker at t=320.0s must be indexed
    markers = payload["markers"]
    marker_times = [m["t_s"] for m in markers]
    assert 10.0 not in marker_times, "Expired marker at t=10.0s was not evicted"
    assert 320.0 in marker_times, "Active marker at t=320.0s missing"
    for m in markers:
        idx = m["sample_index"]
        assert 0 <= idx < payload["n_samples"]
        assert payload["samples"][idx]["t_s"] == m["t_s"]

    inv = payload["constitutional_invariants"]
    assert inv["advisory_only"] is True
    assert inv["clinical_action_authorized"] is False
    assert inv["cure_claim"] is False
    assert inv["wet_lab_validation_required"] is True
    assert inv["sentience_claimed"] is False
    assert inv["zoe_clone_claimed"] is False
    assert inv["l5_agi_qualified"] is False

    # Regression check: NaN/inf inputs must clamp p_value to 0.0 (never 1.0) and never emit NaN JSON
    nan_rec = BlackBoxRecorder(subject="SUBJ001", session="S_NAN_GUARD")
    s_nan = nan_rec.record(
        t_s=1.0,
        cycle_idx=0,
        angle_deg=float("nan"),
        torque_nm=float("inf"),
        gait_phase=float("-inf"),
        p_value=float("nan"),
    )
    assert s_nan.p_value == 0.0, f"Expected NaN p_value -> 0.0, got {s_nan.p_value}"
    assert s_nan.angle_deg == 0.0
    assert s_nan.torque_nm == 0.0
    assert s_nan.gait_phase == 0.0
    s_inf = nan_rec.record(
        t_s=2.0,
        cycle_idx=1,
        angle_deg=50.0,
        torque_nm=8.0,
        gait_phase=0.5,
        p_value=float("inf"),
    )
    assert s_inf.p_value == 0.0, f"Expected +inf p_value -> 0.0, got {s_inf.p_value}"
    nan_json = nan_rec.export_json()
    assert "NaN" not in nan_json and "Infinity" not in nan_json

    print(
        f"black_box_recorder --self-test: PASSED "
        f"(n_samples={payload['n_samples']}, span_s={payload['span_s']}, "
        f"n_markers={payload['n_markers']})"
    )
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Zoe Swellmark AM-1 Rehab Black Box FDR (advisory_only=True)"
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run ring eviction, deterministic JSON, and marker indexing self-test",
    )
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
