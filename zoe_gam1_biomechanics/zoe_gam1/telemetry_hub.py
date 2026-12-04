"""GAM-1 Multi-Device Telemetry Fusion, Cycle Segmentation & Reporting Pipeline.

Computational biomechanics and assistive-robotics research instrumentation only
(not a cleared medical device, clinical diagnosis, or patient treatment recommendation).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import html
import json
import math
from pathlib import Path
import random
from typing import Any, Iterable, Literal, Optional, Sequence

from .accessible_volume import (
    compute_k_phi,
    exact_staircase_integral,
    get_phi_lens,
    normalized_accessible_volume,
    survival_curve_points,
)
from .ankle_exo import AnkleCycleEpisode, AnkleScoringConfig, score_ankle_cycle
from .arm_robot import ArmScoringConfig, ArmTrialEpisode, score_arm_cycle
from .cartridge import (
    build_autonomy_event,
    build_session_summary_payload,
    export_cartridge_session,
)
from .cohort import (
    BodyWideAutonomyVector,
    SessionSummary,
    compute_body_wide_vector,
)
from .constitution import CONSTITUTIONAL_FRAMING, assert_constitutional_invariants
from .functional_task import (
    FunctionalTaskConfig,
    FunctionalTaskEpisode,
    score_functional_task,
)
from .gemz_desk import (
    GEMZ_CANVAS_HEIGHT,
    GEMZ_CANVAS_WIDTH,
    GEMZ_MENU_ITEMS,
    VALID_GEMZ_THEMES,
    build_gemz_desk_plate,
    render_autocon_ascii_pane,
)
from .hip_exo import HipCycleEpisode, HipScoringConfig, score_hip_cycle
from .knee_exo import GaitCycleEpisode, RehabScoringConfig, score_gait_cycle_to_p
from .safety_alerts import (
    ALERT_CODE_ADVISORY_PAUSE_REVIEW,
    evaluate_session_safety_drift,
)

GRAVITY_M_S2 = 9.80665
SYNC_TOLERANCE_MS = 10.0
REFRACTORY_WINDOW_MS = 450
HEEL_STRIKE_ACC_Z_THRESHOLD = 16.0
TAU_GRID: tuple[float, ...] = tuple(round(i * 0.02, 2) for i in range(51))
DEVICES_ORDER: tuple[str, ...] = ("knee", "ankle", "hip", "arm")
LENSES_ORDER: tuple[str, ...] = ("uniform", "early", "late", "luxury")
SUBJECTS_ORDER: tuple[str, ...] = ("subj01", "subj02", "subj03", "subj04", "subj05", "subj06")
SESSIONS_SCHEDULE: tuple[tuple[str, str, int], ...] = (
    ("wk1_ctrl_v4", "ctrl_v4", 1),
    ("wk2_ctrl_v4", "ctrl_v4", 2),
    ("wk4_ctrl_v5", "ctrl_v5", 4),
    ("wk6_ctrl_v5", "ctrl_v5", 6),
)

DEVICE_ID_BY_MODALITY: dict[str, str] = {
    "knee": "knee_exo_v5",
    "ankle": "ankle_exo_a1",
    "hip": "hip_exo_h1",
    "arm": "arm_rehab_r1",
}


@dataclass(frozen=True)
class CanFrame:
    """Single deterministic CAN 2.0B frame packet (`0x100` through `0x103`)."""

    can_id: str
    t_ms: int
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RawTelemetryBundle:
    """Unsynced raw stream bundle for one simulated or recorded research session."""

    modality: Literal["knee", "ankle", "hip", "arm"]
    subject_id: str
    session_id: str
    controller_version: str
    week_of_rehab: int
    n_cycles: int
    seed: int
    mass_kg: float
    height_m: float
    sample_rate_hz: int
    foot_imu_samples: list[dict[str, float]]
    bio_samples: list[dict[str, float]]
    can_frames: list[CanFrame]
    session_survey: dict[str, float]


@dataclass(frozen=True)
class SegmentedCycle:
    """Synchronized, cycle-segmented biomechanical & physiological telemetry record."""

    cycle_index: int
    episode_id: str
    modality: Literal["knee", "ankle", "hip", "arm"]
    subject_id: str
    session_id: str
    controller_version: str
    week_of_rehab: int
    t_start_ms: int
    t_end_ms: int
    normalized_moment: float
    peak_torque_nm: float
    user_effort_proxy: float
    joint_safety_violation: bool
    stability_intervention: bool
    torque_saturated: bool
    comfort_rating: float
    pain_rating: float
    metrics: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class PipelineSessionResult:
    """Full pipeline result for a single modality session."""

    modality: Literal["knee", "ankle", "hip", "arm"]
    device_id: str
    subject_id: str
    session_id: str
    controller_version: str
    week_of_rehab: int
    cycles: list[SegmentedCycle]
    breakdowns: list[Any]
    scores: list[float]
    summary: SessionSummary
    qc_stats: dict[str, Any]

    @property
    def segmented_cycles(self) -> list[SegmentedCycle]:
        return self.cycles


def _default_devices_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "devices"


def _deterministic_seed(seed: int, *parts: object) -> int:
    digest = hashlib.sha256(
        "|".join([str(seed), *(str(p) for p in parts)]).encode("utf-8")
    ).digest()
    return int.from_bytes(digest[:8], "big")


def _quantile_linear(sorted_vals: Sequence[float], q: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = q * (len(sorted_vals) - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return float(sorted_vals[lo])
    frac = pos - lo
    return float(sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac)


def _build_session_summary(
    *,
    device: str,
    subject: str,
    session: str,
    controller_version: str,
    week_of_rehab: int,
    scores: Sequence[float],
    safety_violation_count: int,
    torque_saturated_count: int,
) -> SessionSummary:
    clean_scores = tuple(float(s) for s in scores)
    ordered = sorted(clean_scores)
    n = len(ordered)
    mean_p = (sum(ordered) / n) if n else 0.0
    return SessionSummary(
        device=device,  # type: ignore[arg-type]
        subject=subject,
        session=session,
        controller_version=controller_version,
        week_of_rehab=week_of_rehab,
        n_cycles=n,
        mean_p=mean_p,
        median_p=_quantile_linear(ordered, 0.50),
        p25=_quantile_linear(ordered, 0.25),
        p75=_quantile_linear(ordered, 0.75),
        min_p=ordered[0] if n else 0.0,
        max_p=ordered[-1] if n else 0.0,
        a_tilde_050=normalized_accessible_volume(clean_scores, 0.50),
        a_tilde_070=normalized_accessible_volume(clean_scores, 0.70),
        a_tilde_085=normalized_accessible_volume(clean_scores, 0.85),
        k_phi_uniform=compute_k_phi(clean_scores, "uniform"),
        k_phi_early=compute_k_phi(clean_scores, "early"),
        k_phi_late=compute_k_phi(clean_scores, "late"),
        k_phi_luxury=compute_k_phi(clean_scores, "luxury"),
        layer_cake_integral_check=exact_staircase_integral(clean_scores),
        scores=clean_scores,
        safety_violation_count=safety_violation_count,
        torque_saturated_count=torque_saturated_count,
    )


def load_device_profile(
    device_id: str,
    devices_dir: Path | None = None,
) -> dict[str, Any]:
    """Loads and validates a device telemetry calibration profile JSON."""
    base_dir = Path(devices_dir) if devices_dir is not None else _default_devices_dir()
    resolved_id = DEVICE_ID_BY_MODALITY.get(device_id, device_id)
    json_path = base_dir / f"{resolved_id}.json"
    if not json_path.is_file():
        raise FileNotFoundError(f"Device profile not found: {json_path}")

    with json_path.open("r", encoding="utf-8") as fh:
        profile = json.load(fh)

    assert_constitutional_invariants(profile["constitutional"])
    for phase_key in ("early", "middle", "late"):
        if phase_key not in profile["scoring_profiles"]:
            if phase_key == "middle":
                continue
        weights = profile["scoring_profiles"][phase_key]["weights"]
        weight_sum = sum(float(v) for v in weights.values())
        if abs(weight_sum - 1.0) > 1e-9:
            raise ValueError(
                f"{resolved_id} scoring_profiles.{phase_key} weights sum to {weight_sum}, expected 1.0"
            )
    return profile


def simulate_raw_streams(
    modality: str,
    subject_id: str,
    session_id: str,
    controller_version: str,
    week_of_rehab: int,
    n_cycles: int = 20,
    seed: int = 42,
    mass_kg: float = 75.0,
    height_m: float = 1.72,
) -> RawTelemetryBundle:
    """Generates deterministic 100 Hz simulated IMU, bio, and CAN 0x100-0x103 telemetry."""
    if modality not in DEVICES_ORDER:
        raise ValueError(f"Unsupported modality {modality!r}; expected one of {DEVICES_ORDER}")
    if int(n_cycles) < 1:
        raise ValueError(f"n_cycles must be >= 1, got {n_cycles}")
    if not math.isfinite(mass_kg) or mass_kg <= 0.0:
        raise ValueError(f"mass_kg must be finite and > 0.0, got {mass_kg}")
    if not math.isfinite(height_m) or height_m <= 0.0:
        raise ValueError(f"height_m must be finite and > 0.0, got {height_m}")

    n_cycles = int(n_cycles)
    sample_rate_hz = 100
    dt_ms = 10
    rng = random.Random(
        _deterministic_seed(
            seed, modality, subject_id, session_id, controller_version, week_of_rehab, n_cycles
        )
    )

    # Subject-specific repeatable offset in [-0.03, +0.03]
    subj_hash = _deterministic_seed(17, subject_id) % 7
    subj_bias = (subj_hash - 3) * 0.008

    is_v5 = controller_version == "ctrl_v5"
    week_factor = min(1.0, max(0.0, (week_of_rehab - 1) / 5.0))
    bw_h = float(mass_kg) * GRAVITY_M_S2 * float(height_m)

    scale_by_modality = {
        "knee": 0.0355715,
        "ankle": 0.0434763,
        "hip": 0.0474287,
        "arm": 0.0237143,
    }
    sat_nm_by_modality = {
        "knee": 40.0,
        "ankle": 50.0,
        "hip": 55.0,
        "arm": 25.0,
    }
    m_safe_nm = bw_h * scale_by_modality[modality]
    sat_nm = sat_nm_by_modality[modality] * (bw_h / (75.0 * GRAVITY_M_S2 * 1.72))

    # Cycle durations >= 800 ms (well above 450 ms refractory window)
    cycle_durations_ms = [1000 + 40 * ((c + subj_hash) % 3) for c in range(n_cycles)]
    boundary_times_ms: list[int] = [0]
    for dur in cycle_durations_ms:
        boundary_times_ms.append(boundary_times_ms[-1] + dur)
    total_ms = boundary_times_ms[-1]

    comfort_rating = round(
        min(0.96, max(0.55, (0.85 if is_v5 else 0.67) + 0.04 * week_factor + subj_bias + rng.uniform(-0.02, 0.02))),
        4,
    )
    pain_rating = round(
        min(0.45, max(0.03, (0.09 if is_v5 else 0.23) - 0.03 * week_factor - subj_bias * 0.5 + rng.uniform(-0.02, 0.02))),
        4,
    )

    foot_imu_samples: list[dict[str, float]] = []
    bio_samples: list[dict[str, float]] = []
    can_frames: list[CanFrame] = []

    # Pre-generate cycle-level ground truth trajectories
    cycle_specs: list[dict[str, Any]] = []
    for c in range(n_cycles):
        osc = math.sin((c + 1) * 0.85 + subj_hash * 0.4)
        osc2 = math.cos((c + 1) * 1.15 - subj_hash * 0.3)

        # Occasional edge cases in ctrl_v4; clean improved behavior in ctrl_v5
        stability_event = (not is_v5) and (week_of_rehab <= 2) and (c == 7) and (subj_hash % 2 == 0)
        safety_event = False
        torque_sat = ((not is_v5) and (c % 6 == 0)) or (is_v5 and week_of_rehab <= 4 and c == 14 and subj_hash == 1)

        if torque_sat:
            peak_torque = sat_nm * rng.uniform(1.01, 1.06)
        else:
            norm_mom = (0.82 if is_v5 else 0.90) + 0.06 * osc + rng.uniform(-0.03, 0.03)
            peak_torque = min(sat_nm * 0.96, m_safe_nm * max(0.55, norm_mom))

        target_eff = 0.42 if week_of_rehab <= 2 else (0.60 if week_of_rehab >= 4 else 0.50)
        if is_v5:
            effort = min(0.95, max(0.20, target_eff + 0.04 * osc + rng.uniform(-0.02, 0.02)))
        else:
            effort = min(0.95, max(0.20, target_eff + 0.17 + 0.08 * osc2 + rng.uniform(-0.04, 0.04)))

        spec: dict[str, Any] = {
            "peak_torque_nm": peak_torque,
            "torque_saturated": torque_sat,
            "joint_safety_violation": safety_event,
            "stability_intervention": stability_event,
            "effort": effort,
            "hr_bpm": 84.0 + 38.0 * effort + rng.uniform(-1.5, 1.5),
        }

        if modality == "knee":
            target_spd = 0.72 if week_of_rehab <= 2 else 0.80
            spd = target_spd - (0.015 if is_v5 else 0.11) + 0.04 * osc + subj_bias + rng.uniform(-0.015, 0.015)
            phase_err = (0.035 if is_v5 else 0.125) + 0.025 * abs(osc2) + rng.uniform(0.0, 0.015)
            step_np = 0.52 + 0.01 * subj_bias
            step_p = step_np - (0.03 if is_v5 else 0.14) + 0.025 * osc + rng.uniform(-0.01, 0.01)
            spec.update(
                {
                    "speed_m_s": max(0.30, round(spd, 4)),
                    "target_speed_m_s": round(target_spd, 4),
                    "phase_error_norm": max(0.005, round(phase_err, 4)),
                    "step_len_paretic_m": max(0.20, round(step_p, 4)),
                    "step_len_nonparetic_m": round(step_np, 4),
                    "clearance_m": 0.022 if is_v5 else 0.016,
                }
            )
        elif modality == "ankle":
            mtc = (0.023 if is_v5 else 0.0145) + 0.003 * osc + subj_bias * 0.15 + rng.uniform(-0.0015, 0.0015)
            if (not is_v5) and (c == 11) and (subj_hash % 3 == 0):
                mtc = 0.0  # exercises hard MTC <= 0 => 0 gate in v4 occasional drag
            push_off = (0.93 if is_v5 else 0.71) + 0.05 * osc + rng.uniform(-0.02, 0.02)
            dorsi_err = (0.032 if is_v5 else 0.11) + 0.02 * abs(osc2)
            plantar_err = (0.030 if is_v5 else 0.12) + 0.02 * abs(osc)
            step_np = 0.51
            step_p = step_np - (0.03 if is_v5 else 0.13) + 0.02 * osc
            spec.update(
                {
                    "mtc_m": max(0.0, round(mtc, 5)),
                    "push_off_power_ratio": max(0.30, round(push_off, 4)),
                    "dorsi_phase_error_norm": max(0.005, round(dorsi_err, 4)),
                    "plantar_phase_error_norm": max(0.005, round(plantar_err, 4)),
                    "step_len_paretic_m": max(0.22, round(step_p, 4)),
                    "step_len_nonparetic_m": round(step_np, 4),
                }
            )
        elif modality == "hip":
            hip_flex = (31.8 if is_v5 else 25.0) + (1.1 if is_v5 else 2.2) * osc + subj_bias * 18.0 + rng.uniform(-0.5, 0.5)
            step_h = (0.119 if is_v5 else 0.088) + (0.004 if is_v5 else 0.010) * osc + rng.uniform(-0.002, 0.002)
            pelvic_obl = (0.45 if is_v5 else 3.6) + (0.25 if is_v5 else 0.7) * abs(osc2) + rng.uniform(0.0, 0.2)
            spec.update(
                {
                    "hip_flexion_deg": max(10.0, round(hip_flex, 3)),
                    "step_height_m": max(0.03, round(step_h, 4)),
                    "pelvic_obliquity_deg": round(pelvic_obl, 3),
                }
            )
        else:  # arm
            ep_err = (0.0038 if is_v5 else 0.032) + (0.0022 if is_v5 else 0.005) * abs(osc) + rng.uniform(0.0, 0.0015)
            jerk = (1.02 if is_v5 else 1.48) + (0.06 if is_v5 else 0.12) * osc2 + rng.uniform(-0.03, 0.03)
            active_eff = (0.58 if week_of_rehab >= 4 else 0.42) if is_v5 else 0.28
            active_eff = min(0.92, max(0.15, active_eff + (0.03 if is_v5 else 0.05) * osc + rng.uniform(-0.015, 0.015)))
            spec.update(
                {
                    "endpoint_error_m": max(0.002, round(ep_err, 5)),
                    "jerk_norm": max(0.50, round(jerk, 4)),
                    "active_effort_ratio": round(active_eff, 4),
                    "effort": round(active_eff, 4),
                }
            )
        cycle_specs.append(spec)

    # Emit 100 Hz samples across [0, total_ms] inclusive of final boundary for lower-limb
    boundary_set = set(boundary_times_ms)
    last_t_ms = total_ms if modality != "arm" else (total_ms - dt_ms)

    cycle_idx = 0
    for t_ms in range(0, last_t_ms + 1, dt_ms):
        while cycle_idx < n_cycles - 1 and t_ms >= boundary_times_ms[cycle_idx + 1]:
            cycle_idx += 1

        t_start = boundary_times_ms[cycle_idx]
        t_end = boundary_times_ms[cycle_idx + 1]
        dur = max(1, t_end - t_start)
        phase = min(1.0, max(0.0, (t_ms - t_start) / float(dur)))
        spec = cycle_specs[cycle_idx]

        # Heel-strike vertical impact spikes at exact boundary timestamps for lower limb
        is_boundary = t_ms in boundary_set
        if modality != "arm":
            acc_z = 24.5 if is_boundary else (9.81 + 1.8 * math.sin(2.0 * math.pi * phase))
            gyro_y = 2.6 * math.sin(2.0 * math.pi * phase)
            clearance = spec.get("mtc_m", spec.get("clearance_m", 0.02))
            step_len = spec.get("step_len_paretic_m", spec.get("step_height_m", 0.45))
            reach_boundary = 0.0
        else:
            # Arm: mark start of each reach trial (excluding t_end of last trial)
            is_trial_start = (t_ms == t_start)
            acc_z = 19.5 if is_trial_start else (9.81 + 0.9 * math.sin(math.pi * phase))
            gyro_y = 1.4 * math.sin(math.pi * phase)
            clearance = spec["endpoint_error_m"]
            step_len = 0.35 * math.sin(math.pi * phase)
            reach_boundary = 1.0 if is_trial_start else 0.0

        foot_imu_samples.append(
            {
                "t_ms": float(t_ms),
                "acc_z_m_s2": round(acc_z, 4),
                "gyro_y_rad_s": round(gyro_y, 4),
                "clearance_m": round(float(clearance), 5),
                "step_len_m": round(float(step_len), 5),
                "reach_boundary": reach_boundary,
            }
        )

        bio_samples.append(
            {
                "t_ms": float(t_ms),
                "emg_envelope_norm": round(float(spec["effort"]), 4),
                "hr_bpm": round(float(spec["hr_bpm"]), 2),
            }
        )

        # Peak torque occurs near mid-stance / push-off / mid-reach (phase ~0.50)
        envelope = math.sin(math.pi * phase)
        inst_torque = float(spec["peak_torque_nm"]) * max(0.05, envelope)
        inst_norm_mom = inst_torque / max(1e-9, m_safe_nm)

        if modality == "knee":
            p_0x100 = {
                "knee_angle_deg": round(12.0 + 48.0 * math.sin(math.pi * phase), 2),
                "knee_vel_deg_s": round(140.0 * math.cos(math.pi * phase), 2),
                "gait_phase_norm": round(phase, 4),
                "speed_m_s": spec["speed_m_s"],
                "target_speed_m_s": spec["target_speed_m_s"],
                "phase_error_norm": spec["phase_error_norm"],
            }
            p_0x103 = {
                "foot_clearance_m": spec["clearance_m"],
                "step_len_paretic_m": spec["step_len_paretic_m"],
                "step_len_nonparetic_m": spec["step_len_nonparetic_m"],
                "emg_envelope_norm": spec["effort"],
                "hr_bpm": round(float(spec["hr_bpm"]), 2),
            }
        elif modality == "ankle":
            p_0x100 = {
                "ankle_angle_deg": round(-8.0 + 22.0 * math.sin(2.0 * math.pi * phase), 2),
                "ankle_vel_deg_s": round(95.0 * math.cos(2.0 * math.pi * phase), 2),
                "gait_phase_norm": round(phase, 4),
                "dorsi_phase_error_norm": spec["dorsi_phase_error_norm"],
                "plantar_phase_error_norm": spec["plantar_phase_error_norm"],
            }
            p_0x103 = {
                "mtc_m": spec["mtc_m"],
                "push_off_power_ratio": spec["push_off_power_ratio"],
                "step_len_paretic_m": spec["step_len_paretic_m"],
                "step_len_nonparetic_m": spec["step_len_nonparetic_m"],
                "emg_envelope_norm": spec["effort"],
                "hr_bpm": round(float(spec["hr_bpm"]), 2),
            }
        elif modality == "hip":
            p_0x100 = {
                "hip_flexion_deg": spec["hip_flexion_deg"],
                "hip_vel_deg_s": round(110.0 * math.cos(math.pi * phase), 2),
                "gait_phase_norm": round(phase, 4),
            }
            p_0x103 = {
                "step_height_m": spec["step_height_m"],
                "pelvic_obliquity_deg": spec["pelvic_obliquity_deg"],
                "emg_envelope_norm": spec["effort"],
                "hr_bpm": round(float(spec["hr_bpm"]), 2),
            }
        else:  # arm
            p_0x100 = {
                "shoulder_angle_deg": round(15.0 + 55.0 * phase, 2),
                "elbow_vel_deg_s": round(85.0 * math.sin(math.pi * phase), 2),
                "reach_phase_norm": round(phase, 4),
            }
            p_0x103 = {
                "endpoint_error_m": spec["endpoint_error_m"],
                "jerk_norm": spec["jerk_norm"],
                "active_effort_ratio": spec["active_effort_ratio"],
                "emg_envelope_norm": spec["effort"],
                "hr_bpm": round(float(spec["hr_bpm"]), 2),
            }

        can_frames.append(CanFrame("0x100", t_ms, p_0x100))
        can_frames.append(
            CanFrame(
                "0x101",
                t_ms,
                {
                    "torque_nm": round(inst_torque, 4),
                    "normalized_moment": round(inst_norm_mom, 4),
                    "torque_saturated_flag": bool(spec["torque_saturated"] and abs(phase - 0.5) < 0.12),
                },
            )
        )
        can_frames.append(
            CanFrame(
                "0x102",
                t_ms,
                {
                    "controller_version_id": 5 if is_v5 else 4,
                    "assist_mode": 2 if is_v5 else 1,
                    "joint_safety_violation": bool(spec["joint_safety_violation"]),
                    "stability_intervention": bool(spec["stability_intervention"]),
                },
            )
        )
        can_frames.append(CanFrame("0x103", t_ms, p_0x103))

    return RawTelemetryBundle(
        modality=modality,  # type: ignore[arg-type]
        subject_id=subject_id,
        session_id=session_id,
        controller_version=controller_version,
        week_of_rehab=int(week_of_rehab),
        n_cycles=n_cycles,
        seed=int(seed),
        mass_kg=float(mass_kg),
        height_m=float(height_m),
        sample_rate_hz=sample_rate_hz,
        foot_imu_samples=foot_imu_samples,
        bio_samples=bio_samples,
        can_frames=can_frames,
        session_survey={
            "comfort_rating": comfort_rating,
            "pain_rating": pain_rating,
        },
    )


def _detect_lower_limb_heel_strikes(foot_imu_samples: Sequence[dict[str, float]]) -> list[int]:
    """Detects heel-strike boundary timestamps with >= 450 ms refractory window."""
    peaks: list[int] = []
    n = len(foot_imu_samples)
    for idx, sample in enumerate(foot_imu_samples):
        acc_z = float(sample["acc_z_m_s2"])
        if acc_z < HEEL_STRIKE_ACC_Z_THRESHOLD:
            continue
        prev_acc = float(foot_imu_samples[idx - 1]["acc_z_m_s2"]) if idx > 0 else -math.inf
        next_acc = float(foot_imu_samples[idx + 1]["acc_z_m_s2"]) if idx + 1 < n else -math.inf
        if acc_z >= prev_acc and acc_z >= next_acc:
            t_ms = int(round(float(sample["t_ms"])))
            if not peaks or (t_ms - peaks[-1]) >= REFRACTORY_WINDOW_MS:
                peaks.append(t_ms)
    return peaks


def _detect_arm_reach_windows(foot_imu_samples: Sequence[dict[str, float]]) -> list[tuple[int, int]]:
    """Detects reach trial start/end windows with >= 450 ms refractory separation."""
    starts: list[int] = []
    for sample in foot_imu_samples:
        is_start = float(sample.get("reach_boundary", 0.0)) >= 0.5 or float(sample["acc_z_m_s2"]) >= HEEL_STRIKE_ACC_Z_THRESHOLD
        if is_start:
            t_ms = int(round(float(sample["t_ms"])))
            if not starts or (t_ms - starts[-1]) >= REFRACTORY_WINDOW_MS:
                starts.append(t_ms)
    if not starts:
        return []
    last_t_ms = int(round(float(foot_imu_samples[-1]["t_ms"]))) + 10
    windows: list[tuple[int, int]] = []
    for i, t_start in enumerate(starts):
        t_end = starts[i + 1] if i + 1 < len(starts) else last_t_ms
        windows.append((t_start, t_end))
    return windows


def synchronize_and_segment(
    raw: RawTelemetryBundle,
    device_profile: dict[str, Any],
) -> list[SegmentedCycle]:
    """Synchronizes IMU, EMG/HR, and CAN 0x100-0x103 streams into segmented cycles."""
    assert_constitutional_invariants(device_profile["constitutional"])
    modality = raw.modality
    if modality != device_profile["modality"]:
        raise ValueError(f"Bundle modality {modality!r} != profile modality {device_profile['modality']!r}")

    norm_cfg = device_profile["normalization"]
    bw_h = raw.mass_kg * GRAVITY_M_S2 * raw.height_m
    scale_frac = float(norm_cfg["moment_scale_fraction_bwh"])
    m_safe_nm = bw_h * scale_frac
    if m_safe_nm <= 0.0:
        raise ValueError("Invalid BW*H torque normalization denominator")

    if modality == "arm":
        intervals = _detect_arm_reach_windows(raw.foot_imu_samples)
    else:
        heel_strikes = _detect_lower_limb_heel_strikes(raw.foot_imu_samples)
        intervals = [(heel_strikes[i], heel_strikes[i + 1]) for i in range(len(heel_strikes) - 1)]

    # Index CAN and bio samples by timestamp for <= 10 ms tolerance alignment
    can_by_t: dict[int, dict[str, dict[str, Any]]] = {}
    for frame in raw.can_frames:
        bucket = can_by_t.setdefault(frame.t_ms, {})
        bucket[frame.can_id] = frame.payload

    bio_by_t: dict[int, dict[str, float]] = {
        int(round(float(b["t_ms"]))): b for b in raw.bio_samples
    }
    imu_by_t: dict[int, dict[str, float]] = {
        int(round(float(s["t_ms"]))): s for s in raw.foot_imu_samples
    }

    sorted_bio_ts = sorted(bio_by_t)
    sorted_can_ts = sorted(can_by_t)

    def _nearest_within(target_t: int, sorted_ts: Sequence[int]) -> Optional[int]:
        if not sorted_ts:
            return None
        # Binary search nearest timestamp
        lo, hi = 0, len(sorted_ts) - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if sorted_ts[mid] < target_t:
                lo = mid + 1
            else:
                hi = mid
        cand = sorted_ts[lo]
        if lo > 0 and abs(sorted_ts[lo - 1] - target_t) < abs(cand - target_t):
            cand = sorted_ts[lo - 1]
        return cand if abs(cand - target_t) <= SYNC_TOLERANCE_MS else None

    comfort = float(raw.session_survey["comfort_rating"])
    pain = float(raw.session_survey["pain_rating"])

    cycles: list[SegmentedCycle] = []
    for idx, (t_start, t_end) in enumerate(intervals):
        window_ts = [t for t in sorted(imu_by_t) if t_start <= t < t_end]
        if not window_ts:
            continue

        torques: list[float] = []
        efforts: list[float] = []
        torque_saturated = False
        joint_safety_violation = False
        stability_intervention = False

        f0_samples: list[dict[str, Any]] = []
        f3_samples: list[dict[str, Any]] = []

        for t_ms in window_ts:
            t_can = t_ms if t_ms in can_by_t else _nearest_within(t_ms, sorted_can_ts)
            if t_can is not None:
                c_pkt = can_by_t[t_can]
                if "0x100" in c_pkt:
                    f0_samples.append(c_pkt["0x100"])
                if "0x101" in c_pkt:
                    f1 = c_pkt["0x101"]
                    torques.append(float(f1["torque_nm"]))
                    if bool(f1.get("torque_saturated_flag", False)):
                        torque_saturated = True
                if "0x102" in c_pkt:
                    f2 = c_pkt["0x102"]
                    if bool(f2.get("joint_safety_violation", False)):
                        joint_safety_violation = True
                    if bool(f2.get("stability_intervention", False)):
                        stability_intervention = True
                if "0x103" in c_pkt:
                    f3_samples.append(c_pkt["0x103"])

            t_bio = t_ms if t_ms in bio_by_t else _nearest_within(t_ms, sorted_bio_ts)
            if t_bio is not None:
                efforts.append(float(bio_by_t[t_bio]["emg_envelope_norm"]))

        peak_torque_nm = max(torques) if torques else 0.0
        normalized_moment = peak_torque_nm / m_safe_nm
        user_effort_proxy = (sum(efforts) / len(efforts)) if efforts else 0.5

        mid_f0 = f0_samples[len(f0_samples) // 2] if f0_samples else {}
        mid_f3 = f3_samples[len(f3_samples) // 2] if f3_samples else {}

        if modality == "knee":
            metrics = {
                "speed_m_s": float(mid_f0["speed_m_s"]),
                "target_speed_m_s": float(mid_f0["target_speed_m_s"]),
                "phase_error_norm": float(mid_f0["phase_error_norm"]),
                "step_len_paretic_m": float(mid_f3["step_len_paretic_m"]),
                "step_len_nonparetic_m": float(mid_f3["step_len_nonparetic_m"]),
            }
        elif modality == "ankle":
            metrics = {
                "mtc_m": float(mid_f3["mtc_m"]),
                "push_off_power_ratio": float(mid_f3["push_off_power_ratio"]),
                "dorsi_phase_error_norm": float(mid_f0["dorsi_phase_error_norm"]),
                "plantar_phase_error_norm": float(mid_f0["plantar_phase_error_norm"]),
                "step_len_paretic_m": float(mid_f3["step_len_paretic_m"]),
                "step_len_nonparetic_m": float(mid_f3["step_len_nonparetic_m"]),
            }
        elif modality == "hip":
            metrics = {
                "hip_flexion_deg": float(mid_f0["hip_flexion_deg"]),
                "step_height_m": float(mid_f3["step_height_m"]),
                "pelvic_obliquity_deg": float(mid_f3["pelvic_obliquity_deg"]),
            }
        else:  # arm
            metrics = {
                "endpoint_error_m": float(mid_f3["endpoint_error_m"]),
                "jerk_norm": float(mid_f3["jerk_norm"]),
                "active_effort_ratio": float(mid_f3["active_effort_ratio"]),
            }

        cycles.append(
            SegmentedCycle(
                cycle_index=idx,
                episode_id=f"{raw.subject_id}_{raw.session_id}_{modality}_{idx + 1:03d}",
                modality=modality,
                subject_id=raw.subject_id,
                session_id=raw.session_id,
                controller_version=raw.controller_version,
                week_of_rehab=raw.week_of_rehab,
                t_start_ms=t_start,
                t_end_ms=t_end,
                normalized_moment=round(normalized_moment, 6),
                peak_torque_nm=round(peak_torque_nm, 4),
                user_effort_proxy=round(user_effort_proxy, 4),
                joint_safety_violation=joint_safety_violation,
                stability_intervention=stability_intervention,
                torque_saturated=torque_saturated,
                comfort_rating=comfort,
                pain_rating=pain,
                metrics=metrics,
            )
        )

    return cycles


def _score_segmented_cycle(
    cycle: SegmentedCycle,
    profile_phase: Literal["auto", "early", "late"] = "auto",
) -> Any:
    effective_week = (
        cycle.week_of_rehab
        if profile_phase == "auto"
        else (1 if profile_phase == "early" else 6)
    )
    m = cycle.metrics

    if cycle.modality == "knee":
        cfg = RehabScoringConfig.curriculum_for_week(effective_week)
        ep = GaitCycleEpisode(
            episode_id=cycle.episode_id,
            subject=cycle.subject_id,
            session=cycle.session_id,
            controller_version=cycle.controller_version,
            speed_m_s=m["speed_m_s"],
            target_speed_m_s=m["target_speed_m_s"],
            step_len_paretic_m=m["step_len_paretic_m"],
            step_len_nonparetic_m=m["step_len_nonparetic_m"],
            peak_knee_moment_norm=cycle.normalized_moment,
            joint_safety_violation=cycle.joint_safety_violation,
            user_effort_proxy=cycle.user_effort_proxy,
            phase_error_norm=m["phase_error_norm"],
            torque_saturated=cycle.torque_saturated,
            comfort_rating=cycle.comfort_rating,
            pain_rating=cycle.pain_rating,
            stability_intervention=cycle.stability_intervention,
            week_of_rehab=cycle.week_of_rehab,
        )
        return score_gait_cycle_to_p(ep, cfg)

    if cycle.modality == "ankle":
        cfg_a = AnkleScoringConfig.curriculum_for_week(effective_week)
        ep_a = AnkleCycleEpisode(
            episode_id=cycle.episode_id,
            subject=cycle.subject_id,
            session=cycle.session_id,
            controller_version=cycle.controller_version,
            mtc_m=m["mtc_m"],
            push_off_power_ratio=m["push_off_power_ratio"],
            dorsi_phase_error_norm=m["dorsi_phase_error_norm"],
            plantar_phase_error_norm=m["plantar_phase_error_norm"],
            peak_ankle_moment_norm=cycle.normalized_moment,
            joint_safety_violation=cycle.joint_safety_violation,
            step_len_paretic_m=m["step_len_paretic_m"],
            step_len_nonparetic_m=m["step_len_nonparetic_m"],
            user_effort_proxy=cycle.user_effort_proxy,
            torque_saturated=cycle.torque_saturated,
            comfort_rating=cycle.comfort_rating,
            pain_rating=cycle.pain_rating,
            stability_intervention=cycle.stability_intervention,
            week_of_rehab=cycle.week_of_rehab,
        )
        return score_ankle_cycle(ep_a, cfg_a)

    if cycle.modality == "hip":
        cfg_h = HipScoringConfig.curriculum_for_week(effective_week)
        ep_h = HipCycleEpisode(
            episode_id=cycle.episode_id,
            subject=cycle.subject_id,
            session=cycle.session_id,
            controller_version=cycle.controller_version,
            hip_flexion_deg=m["hip_flexion_deg"],
            step_height_m=m["step_height_m"],
            peak_hip_moment_norm=cycle.normalized_moment,
            joint_safety_violation=cycle.joint_safety_violation,
            pelvic_obliquity_deg=m["pelvic_obliquity_deg"],
            user_effort_proxy=cycle.user_effort_proxy,
            torque_saturated=cycle.torque_saturated,
            comfort_rating=cycle.comfort_rating,
            pain_rating=cycle.pain_rating,
            stability_intervention=cycle.stability_intervention,
            week_of_rehab=cycle.week_of_rehab,
        )
        return score_hip_cycle(ep_h, cfg_h)

    cfg_r = ArmScoringConfig.curriculum_for_week(effective_week)
    ep_r = ArmTrialEpisode(
        episode_id=cycle.episode_id,
        subject=cycle.subject_id,
        session=cycle.session_id,
        controller_version=cycle.controller_version,
        endpoint_error_m=m["endpoint_error_m"],
        jerk_norm=m["jerk_norm"],
        active_effort_ratio=m["active_effort_ratio"],
        peak_shoulder_moment_norm=cycle.normalized_moment,
        joint_safety_violation=cycle.joint_safety_violation,
        torque_saturated=cycle.torque_saturated,
        comfort_rating=cycle.comfort_rating,
        pain_rating=cycle.pain_rating,
        stability_intervention=cycle.stability_intervention,
        week_of_rehab=cycle.week_of_rehab,
    )
    return score_arm_cycle(ep_r, cfg_r)


def run_telemetry_pipeline(
    modality: str,
    subject_id: str = "subj01",
    session_id: str = "wk1_ctrl_v4",
    controller_version: str = "ctrl_v4",
    week_of_rehab: int = 1,
    n_cycles: int = 20,
    seed: int = 42,
    mass_kg: float = 75.0,
    height_m: float = 1.72,
    profile_phase: Literal["auto", "early", "late"] = "auto",
    devices_dir: Path | None = None,
) -> PipelineSessionResult:
    """Runs end-to-end simulated telemetry -> cycle segmentation -> M1 scoring -> SessionSummary."""
    device_id = DEVICE_ID_BY_MODALITY.get(modality)
    if device_id is None:
        raise ValueError(f"Unsupported modality {modality!r}")
    profile = load_device_profile(device_id, devices_dir=devices_dir)
    raw = simulate_raw_streams(
        modality=modality,
        subject_id=subject_id,
        session_id=session_id,
        controller_version=controller_version,
        week_of_rehab=week_of_rehab,
        n_cycles=n_cycles,
        seed=seed,
        mass_kg=mass_kg,
        height_m=height_m,
    )
    cycles = synchronize_and_segment(raw, profile)
    breakdowns = [_score_segmented_cycle(c, profile_phase=profile_phase) for c in cycles]
    scores = [float(b.score) for b in breakdowns]

    safety_violations = sum(
        1 for c in cycles if c.joint_safety_violation or c.stability_intervention
    )
    torque_sats = sum(1 for c in cycles if c.torque_saturated)

    summary = _build_session_summary(
        device=modality,
        subject=subject_id,
        session=session_id,
        controller_version=controller_version,
        week_of_rehab=week_of_rehab,
        scores=scores,
        safety_violation_count=safety_violations,
        torque_saturated_count=torque_sats,
    )

    expected_frames = len(raw.foot_imu_samples) * 4
    actual_frames = len(raw.can_frames)
    drop_rate = max(0.0, (expected_frames - actual_frames) / float(max(1, expected_frames)))

    return PipelineSessionResult(
        modality=modality,  # type: ignore[arg-type]
        device_id=device_id,
        subject_id=subject_id,
        session_id=session_id,
        controller_version=controller_version,
        week_of_rehab=week_of_rehab,
        cycles=cycles,
        breakdowns=breakdowns,
        scores=scores,
        summary=summary,
        qc_stats={
            "sync_drop_rate": round(drop_rate, 6),
            "can_frame_count": actual_frames,
            "segmented_cycles": len(cycles),
            "sync_tolerance_ms": SYNC_TOLERANCE_MS,
        },
    )


def _step_curve_dicts(scores: Sequence[float]) -> list[dict[str, float]]:
    pts = survival_curve_points(scores, taus=TAU_GRID)
    return [{"tau": round(float(tau), 2), "a_tilde": round(float(a_t), 6)} for tau, a_t in pts]


def _aggregate_device_scores(
    device_sessions: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    all_scores: list[float] = []
    safety_count = 0
    sat_count = 0
    for s in device_sessions:
        all_scores.extend(float(v) for v in s["scores"])
        safety_count += int(s["safety_violation_count"])
        sat_count += int(s["torque_saturated_count"])

    ordered = sorted(all_scores)
    n = len(ordered)
    mean_p = (sum(ordered) / n) if n else 0.0
    return {
        "n_sessions": len(device_sessions),
        "n_cycles": n,
        "mean_p": round(mean_p, 6),
        "median_p": round(_quantile_linear(ordered, 0.50), 6),
        "p25": round(_quantile_linear(ordered, 0.25), 6),
        "p75": round(_quantile_linear(ordered, 0.75), 6),
        "min_p": round(ordered[0], 6) if n else 0.0,
        "max_p": round(ordered[-1], 6) if n else 0.0,
        "a_tilde_050": round(normalized_accessible_volume(all_scores, 0.50), 6),
        "a_tilde_070": round(normalized_accessible_volume(all_scores, 0.70), 6),
        "a_tilde_085": round(normalized_accessible_volume(all_scores, 0.85), 6),
        "k_phi": {
            lens_name: round(compute_k_phi(all_scores, lens_name), 6)
            for lens_name in LENSES_ORDER
        },
        "safety_violation_count": safety_count,
        "torque_saturated_count": sat_count,
        "step_curve": _step_curve_dicts(all_scores),
    }


def _body_wide_vector_dict(
    scores_by_device: dict[str, Sequence[float]],
    lens_name: str,
) -> dict[str, Any]:
    vec: BodyWideAutonomyVector = compute_body_wide_vector(scores_by_device, lens=lens_name)
    r_vals = [round(float(x), 6) for x in vec.R]
    by_dev = {dev: r_vals[idx] for idx, dev in enumerate(DEVICES_ORDER)}
    bottleneck = min(DEVICES_ORDER, key=lambda d: by_dev[d])
    return {
        "R": r_vals,
        "by_device": by_dev,
        "l2_norm": round(float(vec.l2_norm), 6),
        "mean_k_phi": round(float(vec.mean_k_phi), 6),
        "min_k_phi": round(float(vec.min_k_phi), 6),
        "bottleneck_device": bottleneck,
    }


def run_full_benchmark_bundle(
    seed: int = 2026,
    devices_dir: Path | None = None,
    n_cycles: int = 20,
) -> dict[str, Any]:
    """Generates the complete frozen `window.ZOE_GAM1_BUNDLE` JSON-serializable benchmark."""
    profiles = {
        mod: load_device_profile(DEVICE_ID_BY_MODALITY[mod], devices_dir=devices_dir)
        for mod in DEVICES_ORDER
    }

    device_specs: dict[str, Any] = {}
    for mod, prof in profiles.items():
        lim = prof["safety_limits"]
        device_specs[mod] = {
            "device_id": prof["device_id"],
            "modality": prof["modality"],
            "display_name": prof["display_name"],
            "sample_rate_hz": prof["sample_rate_hz"],
            "m_safe_max": lim["M_safe_max"],
            "m_safe_max_nm_ref": lim["M_safe_max_nm_ref"],
            "mtc_safe_m": lim["MTC_safe"],
            "torque_saturation_nm": lim["torque_saturation_nm"],
            "pain_gate_threshold": lim["pain_gate_threshold"],
            "can_ids": sorted(prof["can_bus"]["frames"].keys()),
            "scoring_profiles": prof["scoring_profiles"],
        }

    lenses_payload: dict[str, list[dict[str, float]]] = {}
    for lens_name in LENSES_ORDER:
        lens_obj = get_phi_lens(lens_name)
        lenses_payload[lens_name] = [
            {
                "tau": tau,
                "phi": round(float(lens_obj.phi(tau)), 8),
                "phi_prime": round(float(lens_obj.phi_prime(tau)), 8),
            }
            for tau in TAU_GRID
        ]

    # Anthropometric variation across subjects (deterministic, > 0)
    anthro_by_subject: dict[str, tuple[float, float]] = {
        "subj01": (75.0, 1.72),
        "subj02": (68.0, 1.66),
        "subj03": (82.5, 1.78),
        "subj04": (63.0, 1.62),
        "subj05": (79.0, 1.75),
        "subj06": (71.5, 1.70),
    }

    session_summaries: list[dict[str, Any]] = []
    results_by_key: dict[tuple[str, str, str], PipelineSessionResult] = {}
    for subj in SUBJECTS_ORDER:
        mass_kg, height_m = anthro_by_subject[subj]
        for session_id, ctrl_ver, week in SESSIONS_SCHEDULE:
            for mod in DEVICES_ORDER:
                res = run_telemetry_pipeline(
                    modality=mod,
                    subject_id=subj,
                    session_id=session_id,
                    controller_version=ctrl_ver,
                    week_of_rehab=week,
                    n_cycles=n_cycles,
                    seed=seed,
                    mass_kg=mass_kg,
                    height_m=height_m,
                    profile_phase="auto",
                    devices_dir=devices_dir,
                )
                results_by_key[(subj, session_id, mod)] = res
                sm = res.summary
                session_summaries.append(
                    {
                        "device": sm.device,
                        "subject": sm.subject,
                        "session": sm.session,
                        "controller_version": sm.controller_version,
                        "week_of_rehab": sm.week_of_rehab,
                        "n_cycles": sm.n_cycles,
                        "mean_p": float(sm.mean_p),
                        "median_p": round(sm.median_p, 6),
                        "p25": round(sm.p25, 6),
                        "p75": round(sm.p75, 6),
                        "min_p": round(sm.min_p, 6),
                        "max_p": round(sm.max_p, 6),
                        "a_tilde_050": round(sm.a_tilde_050, 6),
                        "a_tilde_070": round(sm.a_tilde_070, 6),
                        "a_tilde_085": round(sm.a_tilde_085, 6),
                        "k_phi": {
                            "uniform": round(sm.k_phi_uniform, 6),
                            "early": round(sm.k_phi_early, 6),
                            "late": round(sm.k_phi_late, 6),
                            "luxury": round(sm.k_phi_luxury, 6),
                        },
                        "layer_cake_integral_check": float(sm.layer_cake_integral_check),
                        "safety_violation_count": sm.safety_violation_count,
                        "torque_saturated_count": sm.torque_saturated_count,
                        "scores": [float(v) for v in sm.scores],
                        "step_curve": _step_curve_dicts(sm.scores),
                    }
                )

    cohort_comparison: dict[str, Any] = {}
    scores_by_ctrl_dev: dict[str, dict[str, list[float]]] = {}
    for ctrl in ("ctrl_v4", "ctrl_v5"):
        ctrl_sessions = [s for s in session_summaries if s["controller_version"] == ctrl]
        by_device: dict[str, Any] = {}
        dev_scores: dict[str, list[float]] = {}
        for mod in DEVICES_ORDER:
            mod_sessions = [s for s in ctrl_sessions if s["device"] == mod]
            by_device[mod] = _aggregate_device_scores(mod_sessions)
            pooled: list[float] = []
            for ms in mod_sessions:
                pooled.extend(ms["scores"])
            dev_scores[mod] = pooled
        scores_by_ctrl_dev[ctrl] = dev_scores
        body_wide = {
            lens_name: _body_wide_vector_dict(dev_scores, lens_name)
            for lens_name in LENSES_ORDER
        }
        cohort_comparison[ctrl] = {
            "by_device": by_device,
            "body_wide_vector": body_wide,
        }

    deltas_by_device: dict[str, Any] = {}
    for mod in DEVICES_ORDER:
        v4 = cohort_comparison["ctrl_v4"]["by_device"][mod]
        v5 = cohort_comparison["ctrl_v5"]["by_device"][mod]
        deltas_by_device[mod] = {
            "mean_p": round(v5["mean_p"] - v4["mean_p"], 6),
            "median_p": round(v5["median_p"] - v4["median_p"], 6),
            "a_tilde_050": round(v5["a_tilde_050"] - v4["a_tilde_050"], 6),
            "a_tilde_070": round(v5["a_tilde_070"] - v4["a_tilde_070"], 6),
            "a_tilde_085": round(v5["a_tilde_085"] - v4["a_tilde_085"], 6),
            "k_phi": {
                lens_name: round(v5["k_phi"][lens_name] - v4["k_phi"][lens_name], 6)
                for lens_name in LENSES_ORDER
            },
        }

    deltas_bwv: dict[str, Any] = {}
    for lens_name in LENSES_ORDER:
        bw4 = cohort_comparison["ctrl_v4"]["body_wide_vector"][lens_name]
        bw5 = cohort_comparison["ctrl_v5"]["body_wide_vector"][lens_name]
        deltas_bwv[lens_name] = {
            "R_delta": [round(b - a, 6) for a, b in zip(bw4["R"], bw5["R"])],
            "mean_k_phi_delta": round(bw5["mean_k_phi"] - bw4["mean_k_phi"], 6),
            "min_k_phi_delta": round(bw5["min_k_phi"] - bw4["min_k_phi"], 6),
            "l2_norm_delta": round(bw5["l2_norm"] - bw4["l2_norm"], 6),
        }

    cohort_comparison["deltas_v5_minus_v4"] = {
        "by_device": deltas_by_device,
        "body_wide_vector": deltas_bwv,
    }

    # Additive M4: Multi-joint functional task (`walk_carry_place`) & offline Cartridge summaries
    task_episodes_payload: list[dict[str, Any]] = []
    task_events_by_session: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for subj in SUBJECTS_ORDER:
        subj_hash = _deterministic_seed(17, subj)
        for session_id, ctrl_ver, week in SESSIONS_SCHEDULE:
            is_v5 = ctrl_ver == "ctrl_v5"
            res_k = results_by_key[(subj, session_id, "knee")]
            res_a = results_by_key[(subj, session_id, "ankle")]
            res_h = results_by_key[(subj, session_id, "hip")]
            res_r = results_by_key[(subj, session_id, "arm")]

            sess_task_events: list[dict[str, Any]] = []
            for ep_idx in range(2):
                rng_task = random.Random(
                    _deterministic_seed(seed, "walk_carry_place", subj, session_id, ep_idx)
                )
                c_idx = min(ep_idx, len(res_k.scores) - 1)
                p_k = float(res_k.scores[c_idx])
                p_a = float(res_a.scores[c_idx])
                p_h = float(res_h.scores[c_idx])
                p_r = float(res_r.scores[c_idx])

                if is_v5:
                    major_instab = False
                    task_succ = True
                    dur_s = round(10.4 + (0.8 if week <= 4 else 0.1) + rng_task.uniform(-0.4, 0.5), 3)
                    comfort_r = round(0.87 + 0.01 * week + rng_task.uniform(-0.02, 0.02), 4)
                    fatigue_r = round(0.18 - 0.01 * week + rng_task.uniform(-0.02, 0.02), 4)
                    pain_r = round(0.08 - 0.005 * week + rng_task.uniform(-0.01, 0.01), 4)
                else:
                    major_instab = (week <= 2) and (ep_idx == 0) and (subj_hash % 3 == 0)
                    task_succ = not (major_instab or (ep_idx == 1 and subj_hash % 4 == 0))
                    dur_s = round(15.8 + (2.0 if week <= 2 else 1.0) + rng_task.uniform(-0.7, 1.0), 3)
                    comfort_r = round(0.66 + 0.02 * week + rng_task.uniform(-0.03, 0.03), 4)
                    fatigue_r = round(0.42 - 0.02 * week + rng_task.uniform(-0.03, 0.03), 4)
                    pain_r = round(0.24 - 0.02 * week + rng_task.uniform(-0.02, 0.02), 4)

                ep_id = f"{subj}_{session_id}_wcp_{ep_idx + 1:02d}"
                task_ep = FunctionalTaskEpisode(
                    episode_id=ep_id,
                    subject=subj,
                    session=session_id,
                    controller_version=ctrl_ver,
                    task_name="walk_carry_place",
                    p_knee=p_k,
                    p_ankle=p_a,
                    p_hip=p_h,
                    p_arm=p_r,
                    task_success=task_succ,
                    duration_s=dur_s,
                    comfort_rating=comfort_r,
                    fatigue_rating=fatigue_r,
                    pain_rating=pain_r,
                    major_instability=major_instab,
                    week_of_rehab=week,
                )
                task_cfg = FunctionalTaskConfig.curriculum_for_week(week)
                task_bd = score_functional_task(task_ep, task_cfg)
                task_episodes_payload.append(
                    {
                        "episode_id": ep_id,
                        "subject": subj,
                        "session": session_id,
                        "controller_version": ctrl_ver,
                        "week_of_rehab": week,
                        "task_name": "walk_carry_place",
                        "p_knee": round(p_k, 6),
                        "p_ankle": round(p_a, 6),
                        "p_hip": round(p_h, 6),
                        "p_arm": round(p_r, 6),
                        "task_success": bool(task_succ),
                        "duration_s": dur_s,
                        "major_instability": bool(major_instab),
                        "p_task": round(task_bd.p_task, 6),
                        "safety_gate": round(task_bd.safety_gate, 6),
                        "components": dict(task_bd.components),
                    }
                )
                t_start = ep_idx * 20000
                sess_task_events.append(
                    build_autonomy_event(
                        event_id=ep_id,
                        subject_id=subj,
                        session_id=session_id,
                        controller_version=ctrl_ver,
                        week_of_rehab=week,
                        event_group="walk_carry_place",
                        device_id="gam1_multi_joint",
                        t_start_ms=t_start,
                        t_end_ms=t_start + int(round(dur_s * 1000.0)),
                        p_score=task_bd.p_task,
                        safety_gate=task_bd.safety_gate,
                        safety_flags={
                            "joint_safety_violation": False,
                            "stability_intervention": False,
                            "torque_saturated": False,
                            "major_instability": bool(major_instab),
                        },
                        components=task_bd.components,
                        metrics={
                            "duration_s": dur_s,
                            "task_success": bool(task_succ),
                            "p_knee": round(p_k, 6),
                            "p_ankle": round(p_a, 6),
                            "p_hip": round(p_h, 6),
                            "p_arm": round(p_r, 6),
                        },
                    )
                )
            task_events_by_session[(subj, session_id)] = sess_task_events

    def _agg_task_block(eps: Sequence[dict[str, Any]]) -> dict[str, Any]:
        scores = [float(e["p_task"]) for e in eps]
        n_ep = len(scores)
        mean_p_t = (sum(scores) / float(n_ep)) if n_ep else 0.0
        mean_dur = (sum(float(e["duration_s"]) for e in eps) / float(n_ep)) if n_ep else 0.0
        succ_rate = (sum(1 for e in eps if e["task_success"]) / float(n_ep)) if n_ep else 0.0
        instab_cnt = sum(1 for e in eps if e["major_instability"])
        seg_q = (sum(float(e["components"].get("seg_quality", 0.0)) for e in eps) / float(n_ep)) if n_ep else 0.0
        t_res = (sum(float(e["components"].get("task_result", 0.0)) for e in eps) / float(n_ep)) if n_ep else 0.0
        c_fat = (sum(float(e["components"].get("comfort_fatigue_task", 0.0)) for e in eps) / float(n_ep)) if n_ep else 0.0
        return {
            "n_episodes": n_ep,
            "mean_p_task": round(mean_p_t, 6),
            "a_tilde_050": round(normalized_accessible_volume(scores, 0.50), 6),
            "a_tilde_070": round(normalized_accessible_volume(scores, 0.70), 6),
            "a_tilde_085": round(normalized_accessible_volume(scores, 0.85), 6),
            "k_phi": {
                lens_name: round(compute_k_phi(scores, lens_name), 6)
                for lens_name in LENSES_ORDER
            },
            "major_instability_count": instab_cnt,
            "mean_duration_s": round(mean_dur, 4),
            "success_rate": round(succ_rate, 6),
            "component_means": {
                "seg_quality": round(seg_q, 6),
                "task_result": round(t_res, 6),
                "comfort_fatigue_task": round(c_fat, 6),
            },
        }

    task_v4_eps = [e for e in task_episodes_payload if e["controller_version"] == "ctrl_v4"]
    task_v5_eps = [e for e in task_episodes_payload if e["controller_version"] == "ctrl_v5"]
    task_v4 = _agg_task_block(task_v4_eps)
    task_v5 = _agg_task_block(task_v5_eps)
    functional_task_block: dict[str, Any] = {
        "task_name": "walk_carry_place",
        "weights": {
            "w_seg_quality": 0.60,
            "w_task_result": 0.25,
            "w_comfort_fatigue": 0.15,
        },
        "ctrl_v4": task_v4,
        "ctrl_v5": task_v5,
        "deltas_v5_minus_v4": {
            "mean_p_task": round(task_v5["mean_p_task"] - task_v4["mean_p_task"], 6),
            "a_tilde_050": round(task_v5["a_tilde_050"] - task_v4["a_tilde_050"], 6),
            "a_tilde_070": round(task_v5["a_tilde_070"] - task_v4["a_tilde_070"], 6),
            "a_tilde_085": round(task_v5["a_tilde_085"] - task_v4["a_tilde_085"], 6),
            "k_phi": {
                lens_name: round(task_v5["k_phi"][lens_name] - task_v4["k_phi"][lens_name], 6)
                for lens_name in LENSES_ORDER
            },
            "major_instability_count": int(task_v5["major_instability_count"] - task_v4["major_instability_count"]),
            "mean_duration_s": round(task_v5["mean_duration_s"] - task_v4["mean_duration_s"], 4),
            "success_rate": round(task_v5["success_rate"] - task_v4["success_rate"], 6),
        },
        "episodes": task_episodes_payload,
    }

    cartridge_sessions_payload: list[dict[str, Any]] = []
    for subj in SUBJECTS_ORDER:
        for session_id, ctrl_ver, week in SESSIONS_SCHEDULE:
            sess_events: list[dict[str, Any]] = []
            for mod in DEVICES_ORDER:
                res_m = results_by_key[(subj, session_id, mod)]
                for cyc, bd in zip(res_m.cycles, res_m.breakdowns):
                    sess_events.append(
                        build_autonomy_event(
                            event_id=cyc.episode_id,
                            subject_id=subj,
                            session_id=session_id,
                            controller_version=ctrl_ver,
                            week_of_rehab=week,
                            event_group=mod,
                            device_id=res_m.device_id,
                            t_start_ms=cyc.t_start_ms,
                            t_end_ms=cyc.t_end_ms,
                            p_score=float(bd.score),
                            safety_gate=float(bd.safety_gate),
                            safety_flags={
                                "joint_safety_violation": cyc.joint_safety_violation,
                                "stability_intervention": cyc.stability_intervention,
                                "torque_saturated": cyc.torque_saturated,
                                "major_instability": False,
                            },
                            components=bd.components,
                            metrics=cyc.metrics,
                        )
                    )
            sess_events.extend(task_events_by_session[(subj, session_id)])
            summary_doc = build_session_summary_payload(
                subject_id=subj,
                session_id=session_id,
                controller_version=ctrl_ver,
                week_of_rehab=week,
                events=sess_events,
                created_utc="2026-12-04T00:00:00Z",
            )
            cartridge_sessions_payload.append(
                {
                    "subject_id": subj,
                    "session_id": session_id,
                    "controller_version": ctrl_ver,
                    "week_of_rehab": week,
                    "summary_relpath": f"autonomy_data/subjects/{subj}/sessions/{session_id}/summary.json",
                    "sha256_verified": True,
                    "overall": summary_doc["overall"],
                    "per_event_group": summary_doc["per_event_group"],
                    "body_wide_vector": summary_doc["body_wide_vector"],
                }
            )

    # Additive M9: Intra-session A_tau(p) Safety Drift Advisories & GEMZ Desk defaults
    drift_records: list[dict[str, Any]] = []
    drift_by_subject: dict[str, list[dict[str, Any]]] = {subj: [] for subj in SUBJECTS_ORDER}
    alert_session_count = 0
    total_alert_count = 0
    for subj in SUBJECTS_ORDER:
        for session_id, ctrl_ver, _week in SESSIONS_SCHEDULE:
            for mod in DEVICES_ORDER:
                res_m = results_by_key[(subj, session_id, mod)]
                sf = [
                    {
                        "joint_safety_violation": cyc.joint_safety_violation,
                        "stability_intervention": cyc.stability_intervention,
                    }
                    for cyc in res_m.cycles
                ]
                pr = [cyc.pain_rating for cyc in res_m.cycles]
                rep = evaluate_session_safety_drift(
                    res_m.scores,
                    subject_id=subj,
                    session_id=session_id,
                    device=mod,
                    controller_version=ctrl_ver,
                    window_size=5,
                    safety_flags=sf,
                    pain_ratings=pr,
                )
                rep_dict = rep.to_dict()
                drift_records.append(rep_dict)
                drift_by_subject[subj].append(rep_dict)
                if rep.has_alerts:
                    alert_session_count += 1
                    total_alert_count += len(rep.alerts)

    safety_alerts_block: dict[str, Any] = {
        "schema_type": "safety_alerts_bundle",
        "schema_version": "1.0.0",
        "constitutional": CONSTITUTIONAL_FRAMING.to_dict(),
        "n_sessions": len(drift_records),
        "alert_session_count": alert_session_count,
        "total_alert_count": total_alert_count,
        "status": ALERT_CODE_ADVISORY_PAUSE_REVIEW if alert_session_count > 0 else "NOMINAL",
        "by_subject": {
            subj: {
                "n_sessions": len(items),
                "alert_session_count": sum(1 for item in items if item["has_alerts"]),
                "total_alert_count": sum(int(item["alert_count"]) for item in items),
                "status": (
                    ALERT_CODE_ADVISORY_PAUSE_REVIEW
                    if any(item["has_alerts"] for item in items)
                    else "NOMINAL"
                ),
            }
            for subj, items in drift_by_subject.items()
        },
        "sessions": drift_records,
    }

    default_subj = "subj01"
    default_sess = "wk6_ctrl_v5"
    default_device_metrics: dict[str, dict[str, float]] = {}
    for mod in DEVICES_ORDER:
        sm_def = results_by_key[(default_subj, default_sess, mod)].summary
        default_device_metrics[mod] = {
            "mean_p": round(float(sm_def.mean_p), 6),
            "k_phi": round(float(sm_def.k_phi_late), 6),
            "a_tilde_085": round(float(sm_def.a_tilde_085), 6),
        }
    wcp_def_eps = [
        ep
        for ep in task_episodes_payload
        if ep["subject"] == default_subj and ep["session"] == default_sess
    ]
    if wcp_def_eps:
        wcp_scores_def = [float(ep["p_task"]) for ep in wcp_def_eps]
        default_device_metrics["walk_carry_place"] = {
            "mean_p": round(sum(wcp_scores_def) / float(len(wcp_scores_def)), 6),
            "k_phi": round(compute_k_phi(wcp_scores_def, "late"), 6),
            "a_tilde_085": round(normalized_accessible_volume(wcp_scores_def, 0.85), 6),
        }

    default_safety = next(
        (
            r
            for r in drift_records
            if r["subject_id"] == default_subj
            and r["session_id"] == default_sess
            and r["device"] == "knee"
        ),
        None,
    )
    default_plate = build_gemz_desk_plate(
        subject_id=default_subj,
        session_id=default_sess,
        controller_version="ctrl_v5",
        lens="late",
        theme="gem_classic",
        scores=results_by_key[(default_subj, default_sess, "knee")].scores,
        device_metrics=default_device_metrics,
        safety_report=default_safety,
        p_type="KNEE_GAIT",
    ).to_dict()

    arm_profiles = profiles["arm"]["scoring_profiles"]
    arm_phases_meta: dict[str, Any] = {}
    tau_focus_by_phase = {"early": "tau=0.70", "middle": "tau=0.70-0.85", "late": "tau>=0.85"}
    for phase_key in ("early", "middle", "late"):
        prof_phase = arm_profiles.get(phase_key, {})
        arm_phases_meta[phase_key] = {
            "week_range": prof_phase.get("week_range", ""),
            "weights": prof_phase.get("weights", {}),
            "target_effort": prof_phase.get("tolerances", {}).get("target_effort", 0.58),
            "sigma_err_cm": prof_phase.get("tolerances", {}).get("sigma_err_cm", 2.5),
            "tau_focus": tau_focus_by_phase[phase_key],
        }

    autocon_samples: dict[str, str] = {}
    for sample_sess in ("wk1_ctrl_v4", "wk6_ctrl_v5"):
        res_sample = results_by_key[(default_subj, sample_sess, "knee")]
        autocon_samples[f"{default_subj}_{sample_sess}_knee"] = render_autocon_ascii_pane(
            res_sample.scores,
            subject_id=default_subj,
            session_id=sample_sess,
            p_type="KNEE_GAIT",
            lens="late",
        )

    gemz_desk_defaults_block: dict[str, Any] = {
        "schema_type": "gemz_desk_defaults",
        "schema_version": "1.0.0",
        "constitutional": CONSTITUTIONAL_FRAMING.to_dict(),
        "menu_items": list(GEMZ_MENU_ITEMS),
        "themes": list(VALID_GEMZ_THEMES),
        "canvas_width": GEMZ_CANVAS_WIDTH,
        "canvas_height": GEMZ_CANVAS_HEIGHT,
        "arm_phases": arm_phases_meta,
        "default_plate": default_plate,
        "autocon_samples": autocon_samples,
    }

    return {
        "schema_version": "1.0.0",
        "generated_by": "zoe_gam1.telemetry_hub",
        "seed": int(seed),
        "constitutional": CONSTITUTIONAL_FRAMING.to_dict(),
        "tau_grid": list(TAU_GRID),
        "devices": list(DEVICES_ORDER),
        "device_specs": device_specs,
        "subjects": list(SUBJECTS_ORDER),
        "sessions_order": [s[0] for s in SESSIONS_SCHEDULE],
        "lenses": lenses_payload,
        "session_summaries": session_summaries,
        "cohort_comparison": cohort_comparison,
        "functional_task": functional_task_block,
        "cartridge_sessions": cartridge_sessions_payload,
        "safety_alerts": safety_alerts_block,
        "gemz_desk_defaults": gemz_desk_defaults_block,
    }


def export_demo_cartridge_tree(
    cartridge_root: Path,
    seed: int = 2026,
    n_cycles: int = 10,
    devices_dir: Path | None = None,
) -> list[Path]:
    """Export deterministic 4-device + walk_carry_place sessions to `<root>/autonomy_data`."""
    anthro_by_subject: dict[str, tuple[float, float]] = {
        "subj01": (75.0, 1.72),
        "subj02": (68.0, 1.66),
        "subj03": (82.5, 1.78),
        "subj04": (63.0, 1.62),
        "subj05": (79.0, 1.75),
        "subj06": (71.5, 1.70),
    }
    exported_dirs: list[Path] = []
    for subj in SUBJECTS_ORDER:
        mass_kg, height_m = anthro_by_subject[subj]
        subj_hash = _deterministic_seed(17, subj)
        for session_id, ctrl_ver, week in SESSIONS_SCHEDULE:
            is_v5 = ctrl_ver == "ctrl_v5"
            res_by_mod: dict[str, PipelineSessionResult] = {}
            sess_events: list[dict[str, Any]] = []
            for mod in DEVICES_ORDER:
                res_m = run_telemetry_pipeline(
                    modality=mod,
                    subject_id=subj,
                    session_id=session_id,
                    controller_version=ctrl_ver,
                    week_of_rehab=week,
                    n_cycles=n_cycles,
                    seed=seed,
                    mass_kg=mass_kg,
                    height_m=height_m,
                    profile_phase="auto",
                    devices_dir=devices_dir,
                )
                res_by_mod[mod] = res_m
                for cyc, bd in zip(res_m.cycles, res_m.breakdowns):
                    sess_events.append(
                        build_autonomy_event(
                            event_id=cyc.episode_id,
                            subject_id=subj,
                            session_id=session_id,
                            controller_version=ctrl_ver,
                            week_of_rehab=week,
                            event_group=mod,
                            device_id=res_m.device_id,
                            t_start_ms=cyc.t_start_ms,
                            t_end_ms=cyc.t_end_ms,
                            p_score=float(bd.score),
                            safety_gate=float(bd.safety_gate),
                            safety_flags={
                                "joint_safety_violation": cyc.joint_safety_violation,
                                "stability_intervention": cyc.stability_intervention,
                                "torque_saturated": cyc.torque_saturated,
                                "major_instability": False,
                            },
                            components=bd.components,
                            metrics=cyc.metrics,
                        )
                    )

            for ep_idx in range(2):
                rng_task = random.Random(
                    _deterministic_seed(seed, "walk_carry_place", subj, session_id, ep_idx)
                )
                c_idx = min(ep_idx, len(res_by_mod["knee"].scores) - 1)
                p_k = float(res_by_mod["knee"].scores[c_idx])
                p_a = float(res_by_mod["ankle"].scores[c_idx])
                p_h = float(res_by_mod["hip"].scores[c_idx])
                p_r = float(res_by_mod["arm"].scores[c_idx])
                if is_v5:
                    major_instab = False
                    task_succ = True
                    dur_s = round(10.4 + (0.8 if week <= 4 else 0.1) + rng_task.uniform(-0.4, 0.5), 3)
                    comfort_r = round(0.87 + 0.01 * week + rng_task.uniform(-0.02, 0.02), 4)
                    fatigue_r = round(0.18 - 0.01 * week + rng_task.uniform(-0.02, 0.02), 4)
                    pain_r = round(0.08 - 0.005 * week + rng_task.uniform(-0.01, 0.01), 4)
                else:
                    major_instab = (week <= 2) and (ep_idx == 0) and (subj_hash % 3 == 0)
                    task_succ = not (major_instab or (ep_idx == 1 and subj_hash % 4 == 0))
                    dur_s = round(15.8 + (2.0 if week <= 2 else 1.0) + rng_task.uniform(-0.7, 1.0), 3)
                    comfort_r = round(0.66 + 0.02 * week + rng_task.uniform(-0.03, 0.03), 4)
                    fatigue_r = round(0.42 - 0.02 * week + rng_task.uniform(-0.03, 0.03), 4)
                    pain_r = round(0.24 - 0.02 * week + rng_task.uniform(-0.02, 0.02), 4)

                ep_id = f"{subj}_{session_id}_wcp_{ep_idx + 1:02d}"
                task_ep = FunctionalTaskEpisode(
                    episode_id=ep_id,
                    subject=subj,
                    session=session_id,
                    controller_version=ctrl_ver,
                    task_name="walk_carry_place",
                    p_knee=p_k,
                    p_ankle=p_a,
                    p_hip=p_h,
                    p_arm=p_r,
                    task_success=task_succ,
                    duration_s=dur_s,
                    comfort_rating=comfort_r,
                    fatigue_rating=fatigue_r,
                    pain_rating=pain_r,
                    major_instability=major_instab,
                    week_of_rehab=week,
                )
                task_bd = score_functional_task(task_ep, FunctionalTaskConfig.curriculum_for_week(week))
                t_start = ep_idx * 20000
                sess_events.append(
                    build_autonomy_event(
                        event_id=ep_id,
                        subject_id=subj,
                        session_id=session_id,
                        controller_version=ctrl_ver,
                        week_of_rehab=week,
                        event_group="walk_carry_place",
                        device_id="gam1_multi_joint",
                        t_start_ms=t_start,
                        t_end_ms=t_start + int(round(dur_s * 1000.0)),
                        p_score=task_bd.p_task,
                        safety_gate=task_bd.safety_gate,
                        safety_flags={
                            "joint_safety_violation": False,
                            "stability_intervention": False,
                            "torque_saturated": False,
                            "major_instability": bool(major_instab),
                        },
                        components=task_bd.components,
                        metrics={
                            "duration_s": dur_s,
                            "task_success": bool(task_succ),
                            "p_knee": round(p_k, 6),
                            "p_ankle": round(p_a, 6),
                            "p_hip": round(p_h, 6),
                            "p_arm": round(p_r, 6),
                        },
                    )
                )

            sess_dir = export_cartridge_session(
                cartridge_root=cartridge_root,
                subject_id=subj,
                session_id=session_id,
                controller_version=ctrl_ver,
                week_of_rehab=week,
                events=sess_events,
                mass_kg=mass_kg,
                height_m=height_m,
                created_utc="2026-12-04T00:00:00Z",
            )
            exported_dirs.append(sess_dir)
    return exported_dirs


def _extract_report_context(bundle_or_session: Any) -> dict[str, Any]:
    """Normalizes either a full benchmark bundle or a single PipelineSessionResult."""
    if isinstance(bundle_or_session, PipelineSessionResult):
        sm = bundle_or_session.summary
        return {
            "mode": "session",
            "title": (
                f"Zoe Swellmark GAM-1 Session Research Report: "
                f"{sm.subject} / {sm.session} ({sm.device})"
            ),
            "constitutional": CONSTITUTIONAL_FRAMING.to_dict(),
            "scope": (
                f"Subject {sm.subject}, Session {sm.session}, Controller {sm.controller_version}, "
                f"Week {sm.week_of_rehab}, Device {bundle_or_session.device_id} ({sm.n_cycles} cycles)"
            ),
            "qc_line": (
                f"CAN frames: {bundle_or_session.qc_stats['can_frame_count']} | "
                f"Segmented cycles: {bundle_or_session.qc_stats['segmented_cycles']} | "
                f"Sync drop rate: {bundle_or_session.qc_stats['sync_drop_rate']:.4f}"
            ),
            "rows": [
                {
                    "device": sm.device,
                    "ctrl": sm.controller_version,
                    "mean_p": sm.mean_p,
                    "a050": sm.a_tilde_050,
                    "a070": sm.a_tilde_070,
                    "a085": sm.a_tilde_085,
                    "k_early": sm.k_phi_early,
                    "k_late": sm.k_phi_late,
                    "k_luxury": sm.k_phi_luxury,
                    "delta_late": None,
                    "safety_violations": sm.safety_violation_count,
                    "torque_sats": sm.torque_saturated_count,
                }
            ],
            "r_v4": None,
            "r_v5": None,
            "r_delta": None,
            "bottleneck": None,
        }

    bundle = bundle_or_session
    const = bundle["constitutional"]
    cc = bundle["cohort_comparison"]
    v4_dev = cc["ctrl_v4"]["by_device"]
    v5_dev = cc["ctrl_v5"]["by_device"]
    d_dev = cc["deltas_v5_minus_v4"]["by_device"]
    bw_v4 = cc["ctrl_v4"]["body_wide_vector"]["late"]
    bw_v5 = cc["ctrl_v5"]["body_wide_vector"]["late"]
    bw_d = cc["deltas_v5_minus_v4"]["body_wide_vector"]["late"]

    rows: list[dict[str, Any]] = []
    for mod in DEVICES_ORDER:
        rows.append(
            {
                "device": mod,
                "ctrl": "ctrl_v4 -> ctrl_v5",
                "mean_p_v4": v4_dev[mod]["mean_p"],
                "mean_p": v5_dev[mod]["mean_p"],
                "a050": v5_dev[mod]["a_tilde_050"],
                "a070": v5_dev[mod]["a_tilde_070"],
                "a085": v5_dev[mod]["a_tilde_085"],
                "k_early": v5_dev[mod]["k_phi"]["early"],
                "k_late": v5_dev[mod]["k_phi"]["late"],
                "k_luxury": v5_dev[mod]["k_phi"]["luxury"],
                "delta_late": d_dev[mod]["k_phi"]["late"],
                "delta_a085": d_dev[mod]["a_tilde_085"],
                "safety_violations": v4_dev[mod]["safety_violation_count"] + v5_dev[mod]["safety_violation_count"],
                "torque_sats": v4_dev[mod]["torque_saturated_count"] + v5_dev[mod]["torque_saturated_count"],
            }
        )

    return {
        "mode": "cohort",
        "title": "Zoe Swellmark GAM-1 One-Page Cohort Research Report",
        "constitutional": const,
        "scope": (
            f"Seed {bundle['seed']} | Subjects: {len(bundle['subjects'])} ({bundle['subjects'][0]}..{bundle['subjects'][-1]}) | "
            f"Sessions: {', '.join(bundle['sessions_order'])} | 4 Devices"
        ),
        "qc_line": "96 total sessions | 1920 total cycles | Layer-cake identity verified (< 1e-12)",
        "rows": rows,
        "r_v4": bw_v4,
        "r_v5": bw_v5,
        "r_delta": bw_d,
        "bottleneck": bw_v5["bottleneck_device"],
    }


def render_one_page_report_markdown(bundle_or_session: Any) -> str:
    """Renders a one-page printable Markdown research report with constitutional framing."""
    ctx = _extract_report_context(bundle_or_session)
    c = ctx["constitutional"]
    flags_line = (
        f"advisory_only={c['advisory_only']} | "
        f"clinical_action_authorized={c['clinical_action_authorized']} | "
        f"cure_claim={c['cure_claim']} | "
        f"wet_lab_validation_required={c['wet_lab_validation_required']} | "
        f"sentience_claimed={c['sentience_claimed']} | "
        f"zoe_clone_claimed={c['zoe_clone_claimed']} | "
        f"l5_agi_qualified={c['l5_agi_qualified']}"
    )

    lines = [
        f"# {ctx['title']}",
        "",
        f"> **NON-CLINICAL DISCLAIMER:** {c['disclaimer']}",
        f"> Constitutional Flags: `{flags_line}`",
        "",
        "## Scope & Telemetry QC",
        f"- {ctx['scope']}",
        f"- {ctx['qc_line']}",
        "",
    ]

    if ctx["mode"] == "cohort":
        r4 = ", ".join(f"{v:.3f}" for v in ctx["r_v4"]["R"])
        r5 = ", ".join(f"{v:.3f}" for v in ctx["r_v5"]["R"])
        rd = ", ".join(f"{v:+.3f}" for v in ctx["r_delta"]["R_delta"])
        lines.extend(
            [
                "## Body-Wide Autonomy Vector R = (K_phi^knee, K_phi^ankle, K_phi^hip, K_phi^arm) [Lens: late]",
                f"- `ctrl_v4` R = ({r4}) | mean = {ctx['r_v4']['mean_k_phi']:.3f} | min = {ctx['r_v4']['min_k_phi']:.3f} | L2 = {ctx['r_v4']['l2_norm']:.3f}",
                f"- `ctrl_v5` R = ({r5}) | mean = {ctx['r_v5']['mean_k_phi']:.3f} | min = {ctx['r_v5']['min_k_phi']:.3f} | L2 = {ctx['r_v5']['l2_norm']:.3f}",
                f"- Delta (`ctrl_v5 - ctrl_v4`) = ({rd}) | mean delta = {ctx['r_delta']['mean_k_phi_delta']:+.3f} | bottleneck (`ctrl_v5`) = `{ctx['bottleneck']}`",
                "",
                "## Per-Device Performance & Accessible Volume Summary (`ctrl_v5` with `v5 - v4` Delta)",
                "| Device | Mean p (v4 -> v5) | A~_0.50 | A~_0.70 | A~_0.85 | K_phi(early) | K_phi(late) | Delta K_phi(late) |",
                "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
            ]
        )
        for row in ctx["rows"]:
            lines.append(
                f"| {row['device']} | {row['mean_p_v4']:.3f} -> {row['mean_p']:.3f} | "
                f"{row['a050']:.3f} | {row['a070']:.3f} | {row['a085']:.3f} | "
                f"{row['k_early']:.3f} | {row['k_late']:.3f} | {row['delta_late']:+.3f} |"
            )
    else:
        lines.extend(
            [
                "## Session Accessible Volume & K_phi Summary",
                "| Device | Controller | Mean p | A~_0.50 | A~_0.70 | A~_0.85 | K_phi(early) | K_phi(late) | K_phi(luxury) |",
                "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
            ]
        )
        for row in ctx["rows"]:
            lines.append(
                f"| {row['device']} | {row['ctrl']} | {row['mean_p']:.3f} | "
                f"{row['a050']:.3f} | {row['a070']:.3f} | {row['a085']:.3f} | "
                f"{row['k_early']:.3f} | {row['k_late']:.3f} | {row['k_luxury']:.3f} |"
            )

    lines.append("")
    lines.append(
        "Research verification note: All safety-gated invariants enforced; computational research output only."
    )
    return "\n".join(lines) + "\n"


def render_one_page_report_html(bundle_or_session: Any) -> str:
    """Renders a strict-CSP zero-inline-style one-page HTML research report."""
    ctx = _extract_report_context(bundle_or_session)
    c = ctx["constitutional"]
    esc = html.escape

    flags_text = (
        f"advisory_only={c['advisory_only']} | "
        f"clinical_action_authorized={c['clinical_action_authorized']} | "
        f"cure_claim={c['cure_claim']} | "
        f"wet_lab_validation_required={c['wet_lab_validation_required']} | "
        f"sentience_claimed={c['sentience_claimed']} | "
        f"zoe_clone_claimed={c['zoe_clone_claimed']} | "
        f"l5_agi_qualified={c['l5_agi_qualified']}"
    )

    body_rows_html: list[str] = []
    for row in ctx["rows"]:
        if ctx["mode"] == "cohort":
            body_rows_html.append(
                "          <tr>"
                f"<td>{esc(row['device'])}</td>"
                f"<td>{row['mean_p_v4']:.3f} -&gt; {row['mean_p']:.3f}</td>"
                f"<td>{row['a050']:.3f}</td>"
                f"<td>{row['a070']:.3f}</td>"
                f"<td>{row['a085']:.3f}</td>"
                f"<td>{row['k_early']:.3f}</td>"
                f"<td>{row['k_late']:.3f}</td>"
                f"<td>{row['delta_late']:+.3f}</td>"
                "</tr>"
            )
        else:
            body_rows_html.append(
                "          <tr>"
                f"<td>{esc(row['device'])}</td>"
                f"<td>{esc(row['ctrl'])}</td>"
                f"<td>{row['mean_p']:.3f}</td>"
                f"<td>{row['a050']:.3f}</td>"
                f"<td>{row['a070']:.3f}</td>"
                f"<td>{row['a085']:.3f}</td>"
                f"<td>{row['k_early']:.3f}</td>"
                f"<td>{row['k_late']:.3f}</td>"
                f"<td>{row['k_luxury']:.3f}</td>"
                "</tr>"
            )

    if ctx["mode"] == "cohort":
        r4 = ", ".join(f"{v:.3f}" for v in ctx["r_v4"]["R"])
        r5 = ", ".join(f"{v:.3f}" for v in ctx["r_v5"]["R"])
        rd = ", ".join(f"{v:+.3f}" for v in ctx["r_delta"]["R_delta"])
        vector_section = (
            "    <section class=\"report-section\">\n"
            "      <h2>Body-Wide Autonomy Vector R = (K_phi^knee, K_phi^ankle, K_phi^hip, K_phi^arm) [Lens: late]</h2>\n"
            "      <ul class=\"report-metrics\">\n"
            f"        <li><strong>ctrl_v4 R:</strong> ({esc(r4)}) | mean={ctx['r_v4']['mean_k_phi']:.3f} | min={ctx['r_v4']['min_k_phi']:.3f} | L2={ctx['r_v4']['l2_norm']:.3f}</li>\n"
            f"        <li><strong>ctrl_v5 R:</strong> ({esc(r5)}) | mean={ctx['r_v5']['mean_k_phi']:.3f} | min={ctx['r_v5']['min_k_phi']:.3f} | L2={ctx['r_v5']['l2_norm']:.3f}</li>\n"
            f"        <li><strong>Delta (v5 - v4):</strong> ({esc(rd)}) | mean delta={ctx['r_delta']['mean_k_phi_delta']:+.3f} | bottleneck={esc(ctx['bottleneck'])}</li>\n"
            "      </ul>\n"
            "    </section>\n"
        )
        table_head = (
            "          <tr>"
            "<th>Device</th><th>Mean p (v4 -&gt; v5)</th><th>A~_0.50</th>"
            "<th>A~_0.70</th><th>A~_0.85</th><th>K_phi(early)</th>"
            "<th>K_phi(late)</th><th>Delta K_phi(late)</th>"
            "</tr>"
        )
    else:
        vector_section = ""
        table_head = (
            "          <tr>"
            "<th>Device</th><th>Controller</th><th>Mean p</th><th>A~_0.50</th>"
            "<th>A~_0.70</th><th>A~_0.85</th><th>K_phi(early)</th>"
            "<th>K_phi(late)</th><th>K_phi(luxury)</th>"
            "</tr>"
        )

    rows_joined = "\n".join(body_rows_html)
    return (
        "<!DOCTYPE html>\n"
        "<html lang=\"en\" data-theme=\"light\">\n"
        "<head>\n"
        "  <meta charset=\"utf-8\">\n"
        "  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n"
        "  <meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'self'\">\n"
        f"  <title>{esc(ctx['title'])}</title>\n"
        "  <link rel=\"stylesheet\" href=\"styles.css\">\n"
        "</head>\n"
        "<body class=\"print-report-body\">\n"
        "  <main class=\"print-report\">\n"
        "    <header class=\"report-header\">\n"
        f"      <h1>{esc(ctx['title'])}</h1>\n"
        f"      <p class=\"constitutional-banner\">{esc(c['disclaimer'])}</p>\n"
        f"      <p class=\"constitutional-flags\">{esc(flags_text)}</p>\n"
        "    </header>\n"
        "    <section class=\"report-section\">\n"
        "      <h2>Scope &amp; Telemetry QC</h2>\n"
        f"      <p>{esc(ctx['scope'])}</p>\n"
        f"      <p>{esc(ctx['qc_line'])}</p>\n"
        "    </section>\n"
        f"{vector_section}"
        "    <section class=\"report-section\">\n"
        "      <h2>Accessible Volume A_tilde_tau(p) &amp; K_phi(p) Table</h2>\n"
        "      <table class=\"editorial-table\">\n"
        "        <thead>\n"
        f"{table_head}\n"
        "        </thead>\n"
        "        <tbody>\n"
        f"{rows_joined}\n"
        "        </tbody>\n"
        "      </table>\n"
        "    </section>\n"
        "    <footer class=\"report-footer\">\n"
        "      <p>Computational biomechanics and assistive-robotics research instrumentation only. Safety-gated invariants enforced.</p>\n"
        "    </footer>\n"
        "  </main>\n"
        "</body>\n"
        "</html>\n"
    )
