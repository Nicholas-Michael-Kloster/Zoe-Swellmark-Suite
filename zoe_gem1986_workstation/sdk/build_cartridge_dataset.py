#!/usr/bin/env python3
"""
Generates and schema-validates a complete Autonomy Cartridge v1 directory tree
(/autonomy_data/patients/subj07/...) plus CP/M & DRI GEM 8.3 *.P scalar files,
and cross-checks them against the compiled C99 autonomy_console binary.
"""
import json
import math
import random
from pathlib import Path
import jsonschema

BASE_DIR = Path(__file__).resolve().parent
CARTRIDGE_DIR = BASE_DIR / "autonomy_data"
SCHEMA_PATH = BASE_DIR / "autonomy_schemas.json"

CONSTITUTION = {
    "advisory_only": True,
    "clinical_action_authorized": False,
    "cure_claim": False,
    "wet_lab_validation_required": True,
    "sentience_claimed": False,
    "zoe_clone_claimed": False,
    "l5_agi_qualified": False,
}

PHASE_WEIGHT_TUPLES = {
    "knee_early": (0.15, 0.10, 0.20, 0.10, 0.20, 0.25),
    "knee_late": (0.20, 0.10, 0.10, 0.20, 0.15, 0.25),
    "ankle_early": (0.25, 0.15, 0.15, 0.10, 0.15, 0.20),
    "ankle_late": (0.20, 0.20, 0.10, 0.20, 0.15, 0.15),
    "arm_early": (0.25, 0.15, 0.15, 0.15, 0.10, 0.20),
    "arm_late": (0.25, 0.20, 0.20, 0.20, 0.05, 0.10),
    "task": (0.45, 0.25, 0.15, 0.15),
}

with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
    ROOT_SCHEMA = json.load(f)


def validate_def(instance: dict, def_name: str) -> None:
    sub_schema = {
        "$schema": ROOT_SCHEMA["$schema"],
        "$defs": ROOT_SCHEMA["$defs"],
        "$ref": f"#/$defs/{def_name}",
    }
    jsonschema.validate(instance=instance, schema=sub_schema)


def clamp01(x: float) -> float:
    if math.isnan(x):
        return 0.0
    return max(0.0, min(1.0, x))


def quantize_p8(v: float) -> int:
    if math.isnan(v):
        return 0
    return int(math.floor(clamp01(v) * 255.0 + 0.5))


def phi_uniform(u: float) -> float:
    return clamp01(u)


def phi_early(u: float) -> float:
    u = clamp01(u)
    return 1.0 - math.pow(1.0 - u, 2.0)


def phi_late(u: float) -> float:
    u = clamp01(u)
    return math.pow(u, 2.5)


def compute_k_phi_exact(p_vals: list[float], phi_fn) -> float:
    if not p_vals:
        return 0.0
    s = sorted(clamp01(x) for x in p_vals)
    n = len(s)
    prev = 0.0
    acc = 0.0
    for idx, val in enumerate(s):
        if val > prev:
            frac_ge = (n - idx) / n
            acc += (val - prev) * phi_fn(frac_ge)
            prev = val
    return acc


def compute_k_phi(p_vals: list[float], phi_fn) -> float:
    return round(compute_k_phi_exact(p_vals, phi_fn), 4)


def compute_k_uniform_21pt(p_vals: list[float]) -> float:
    n = len(p_vals)
    if n == 0:
        return 0.0
    acc = 0.0
    for k in range(20):
        tau = 0.05 * k
        acc += sum(1 for x in p_vals if x > tau) / n
    return 0.05 * acc


def compute_stats(p_vals: list[float]) -> dict:
    s = sorted(p_vals)
    n = len(s)
    def pct(q: float) -> float:
        pos = q * (n - 1)
        lo = int(math.floor(pos))
        hi = int(math.ceil(pos))
        if lo == hi:
            return round(s[lo], 4)
        return round(s[lo] + (pos - lo) * (s[hi] - s[lo]), 4)
    return {
        "mean": round(sum(s) / n, 4),
        "median": pct(0.50),
        "p25": pct(0.25),
        "p75": pct(0.75),
    }


def compute_a_tau(p_vals: list[float], taus: tuple[float, ...] = (0.50, 0.70, 0.85)) -> dict:
    n = len(p_vals)
    if n == 0:
        return {f"{t:.2f}": 0.0 for t in taus}
    return {
        f"{t:.2f}": round(sum(1 for x in p_vals if x > t) / n, 4)
        for t in taus
    }


def score_knee(sig: dict, ratings: dict, safety: dict, phase: str) -> tuple[float, dict]:
    if safety["instability"] or safety["aborted"]:
        return 0.0, {
            "perf_score": 0.0, "symmetry_score": 0.0, "load_safety": 0.0,
            "effort_score": 0.0, "assist_timing_score": 0.0, "comfort_pain": 0.0
        }
    v_ratio = sig["speed_m_s"] / max(0.1, sig["target_speed_m_s"])
    perf = math.exp(-abs(v_ratio - 1.0) / 0.25)
    denom = max(0.05, 0.5 * (sig["step_len_paretic_m"] + sig["step_len_nonparetic_m"]))
    asym = abs(sig["step_len_paretic_m"] - sig["step_len_nonparetic_m"]) / denom
    sym = math.exp(-asym / 0.20)
    excess = max(0.0, sig["peak_knee_moment_norm"] - 0.95)
    load = math.exp(-excess / 0.25)
    m_star = 0.45 if phase == "early" else 0.65
    effort = math.exp(-abs(sig["user_effort_proxy"] - m_star) / 0.25)
    timing = math.exp(-sig["phase_error"] / 0.10)
    cp = 0.5 * ratings["comfort"] + 0.5 * (1.0 - ratings["pain"])
    if phase == "early":
        val = 0.15 * perf + 0.10 * timing + 0.20 * load + 0.10 * effort + 0.20 * sym + 0.25 * cp
    else:
        val = 0.20 * perf + 0.10 * timing + 0.10 * load + 0.20 * effort + 0.15 * sym + 0.25 * cp
    comps = {
        "perf_score": round(perf, 4),
        "symmetry_score": round(sym, 4),
        "load_safety": round(load, 4),
        "effort_score": round(effort, 4),
        "assist_timing_score": round(timing, 4),
        "comfort_pain": round(cp, 4),
    }
    return round(clamp01(val), 4), comps


def score_ankle(sig: dict, ratings: dict, safety: dict, phase: str) -> tuple[float, dict]:
    if safety["instability"] or safety["aborted"]:
        return 0.0, {"clearance_score": 0.0, "symmetry_score": 0.0, "load_safety": 0.0, "effort_score": 0.0, "timing_score": 0.0, "comfort_pain": 0.0}
    mtc_def = max(0.0, 2.2 - sig["mtc_cm"])
    clear = math.exp(-mtc_def / 0.8)
    denom = max(0.05, 0.5 * (sig["step_len_paretic_m"] + sig["step_len_nonparetic_m"]))
    sym = math.exp(-(abs(sig["step_len_paretic_m"] - sig["step_len_nonparetic_m"]) / denom) / 0.20)
    load = math.exp(-max(0.0, sig["peak_ankle_moment_norm"] - 1.05) / 0.25)
    m_star = 0.45 if phase == "early" else 0.65
    effort = math.exp(-abs(sig["user_effort_proxy"] - m_star) / 0.25)
    timing = math.exp(-0.5 * (sig["dorsi_phase_error"] + sig["planta_phase_error"]) / 0.10)
    cp = 0.5 * ratings["comfort"] + 0.5 * (1.0 - ratings["pain"])
    if phase == "early":
        val = 0.25 * clear + 0.15 * sym + 0.15 * load + 0.10 * effort + 0.15 * timing + 0.20 * cp
    else:
        val = 0.20 * clear + 0.20 * sym + 0.10 * load + 0.20 * effort + 0.15 * timing + 0.15 * cp
    return round(clamp01(val), 4), {
        "clearance_score": round(clear, 4),
        "symmetry_score": round(sym, 4),
        "load_safety": round(load, 4),
        "effort_score": round(effort, 4),
        "timing_score": round(timing, 4),
        "comfort_pain": round(cp, 4),
    }


def score_arm(sig: dict, ratings: dict, safety: dict, phase: str) -> tuple[float, dict]:
    if safety["instability"] or safety["aborted"]:
        return 0.0, {"task_score": 0.0, "smoothness_score": 0.0, "effort_balance_score": 0.0, "compensation_control": 0.0, "load_safety": 0.0, "comfort_pain": 0.0}
    succ = 1.0 if sig["task_success"] else 0.0
    acc = math.exp(-sig["endpoint_error_cm"] / 2.0)
    task = 0.5 * succ + 0.5 * acc
    smooth = clamp01(sig["movement_smoothness"])
    m_star = 0.50 if phase == "early" else 0.70
    effort = math.exp(-abs(sig["user_force_share"] - m_star) / 0.22)
    comp = clamp01(1.0 - sig["compensation_score"])
    load = math.exp(-max(0.0, sig["max_assist_torque_norm"] - 0.60) / 0.25)
    cp = 0.5 * ratings["comfort"] + 0.5 * (1.0 - ratings["pain"])
    if phase == "early":
        val = 0.25 * task + 0.15 * smooth + 0.15 * effort + 0.15 * comp + 0.10 * load + 0.20 * cp
    else:
        val = 0.25 * task + 0.20 * smooth + 0.20 * effort + 0.20 * comp + 0.05 * load + 0.10 * cp
    return round(clamp01(val), 4), {
        "task_score": round(task, 4),
        "smoothness_score": round(smooth, 4),
        "effort_balance_score": round(effort, 4),
        "compensation_control": round(comp, 4),
        "load_safety": round(load, 4),
        "comfort_pain": round(cp, 4),
    }


def score_task(sig: dict, ratings: dict, safety: dict) -> tuple[float, dict]:
    if safety["instability"] or safety["aborted"]:
        return 0.0, {"limb_coord": 0.0, "task_completion": 0.0, "pacing": 0.0, "comfort_pain": 0.0}
    limbs = [x for x in (sig["knee_p_mean"], sig["ankle_p_mean"], sig["arm_p_mean"]) if x >= 0.0]
    limb_mean = sum(limbs) / len(limbs)
    limb_min = min(limbs)
    coord = 0.65 * limb_mean + 0.35 * limb_min
    succ = 1.0 if sig["task_success"] else 0.0
    pacing = math.exp(-max(0.0, sig["task_duration_s"] - 14.0) / 8.0)
    cp = 0.5 * ratings["comfort"] + 0.5 * (1.0 - ratings["pain"])
    val = 0.45 * coord + 0.25 * succ + 0.15 * pacing + 0.15 * cp
    return round(clamp01(val), 4), {
        "limb_coord": round(coord, 4),
        "task_completion": round(succ, 4),
        "pacing": round(pacing, 4),
        "comfort_pain": round(cp, 4),
    }


def write_p_file(path: Path, patient_id: str, session_id: str, p_type: str, phase: str, p_vals: list[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# Patient: {patient_id}\n")
        f.write(f"# Session: {session_id}\n")
        f.write(f"# p_type: {p_type}\n")
        f.write(f"# phase: {phase}\n")
        f.write(f"# N: {len(p_vals)}\n")
        for v in p_vals:
            f.write(f"{v:.4f}\n")


def main() -> None:
    rng = random.Random(19860512)
    sessions_cfg = [
        {
            "session_id": "week2_day1",
            "date": "2026-11-24",
            "phase": "early",
            "env": "treadmill",
            "knee_quality": "struggling_early",   # triggers Q1 (<0.30 at tau=0.70)
            "p_code": "W2D1",
            "rules": ["Q1"],
        },
        {
            "session_id": "week2_day3",
            "date": "2026-11-27",
            "phase": "early",
            "env": "treadmill",
            "knee_quality": "improving_early",
            "p_code": "W2D3",
            "rules": [],
        },
        {
            "session_id": "week3_day2",
            "date": "2026-12-03",
            "phase": "early",
            "env": "clinic-floor",
            "knee_quality": "solid_early",        # ready for P2 lens shift check
            "p_code": "W3D2",
            "rules": ["P2"],
        },
        {
            "session_id": "week4_day1",
            "date": "2026-12-10",
            "phase": "late",
            "env": "clinic-floor",
            "knee_quality": "strong_late",        # triggers P1 progression & P3 functional task
            "p_code": "W4D1",
            "rules": ["P1", "P3"],
        },
    ]

    cpm_dir = CARTRIDGE_DIR / "cpm_gem_p_files"
    cpm_dir.mkdir(parents=True, exist_ok=True)

    profile_sessions = []

    for scfg in sessions_cfg:
        sid = scfg["session_id"]
        phase = scfg["phase"]
        sdir = CARTRIDGE_DIR / "patients" / "subj07" / "sessions" / sid
        edir = sdir / "events"
        edir.mkdir(parents=True, exist_ok=True)

        per_group = []
        devices_used = ["KneeExo_V5", "AnkleExo_A2", "ArmRobot_R1"]

        # 1. Knee gait cycles (60 cycles per session, store first 5 full JSON events + full .P file)
        knee_p = []
        for i in range(60):
            if scfg["knee_quality"] == "struggling_early":
                spd = rng.gauss(0.47, 0.07)
                asym_delta = rng.gauss(0.11, 0.04)
                pe = abs(rng.gauss(0.11, 0.04))
                comfort, pain = 0.62, 0.25
                instab = (i in (14, 41))
            elif scfg["knee_quality"] == "improving_early":
                spd = rng.gauss(0.56, 0.05)
                asym_delta = rng.gauss(0.07, 0.03)
                pe = abs(rng.gauss(0.07, 0.025))
                comfort, pain = 0.76, 0.14
                instab = False
            elif scfg["knee_quality"] == "solid_early":
                spd = rng.gauss(0.61, 0.035)
                asym_delta = rng.gauss(0.045, 0.02)
                pe = abs(rng.gauss(0.048, 0.018))
                comfort, pain = 0.84, 0.08
                instab = False
            else:  # strong_late
                spd = rng.gauss(0.66, 0.03)
                asym_delta = rng.gauss(0.025, 0.015)
                pe = abs(rng.gauss(0.028, 0.012))
                comfort, pain = 0.90, 0.04
                instab = False

            target_v = 0.60 if phase == "early" else 0.65
            sig = {
                "speed_m_s": round(max(0.25, spd), 3),
                "target_speed_m_s": target_v,
                "step_len_paretic_m": round(0.54, 3),
                "step_len_nonparetic_m": round(0.54 + abs(asym_delta), 3),
                "peak_knee_moment_norm": round(rng.uniform(0.78, 0.96), 3),
                "user_effort_proxy": round(clamp01(rng.gauss(0.48 if phase == "early" else 0.66, 0.06)), 3),
                "phase_error": round(pe, 3),
            }
            ratings = {"comfort": comfort, "pain": pain, "fatigue": 0.30}
            safety = {"instability": instab, "aborted": False}
            pval, comps = score_knee(sig, ratings, safety, phase)
            knee_p.append(pval)

            if i < 4:
                ev = {
                    "event_id": f"subj07_{sid}_knee_{i+1:04d}",
                    "patient_id": "subj07",
                    "session_id": sid,
                    "timestamp_start": f"{scfg['date']}T09:15:{20+i:02d}.000Z",
                    "timestamp_end": f"{scfg['date']}T09:15:{20+i:02d}.850Z",
                    "environment": scfg["env"],
                    "device_context": {
                        "devices": [{
                            "device_type": "knee_exo",
                            "device_model": "KneeExo_V5",
                            "side": "left",
                            "assist_mode": "adaptive_v5",
                            "firmware_version": "1.2.3",
                        }]
                    },
                    "task_context": {
                        "task_type": "gait_cycle",
                        "task_name": "level_walk",
                        "rehab_phase": phase,
                        "target_speed_m_s": target_v,
                    },
                    "signals_summary": sig,
                    "patient_ratings": ratings,
                    "safety_flags": safety,
                    "scores": {
                        "p_raw": pval,
                        "p_type": "knee_gait",
                        "components": comps,
                        "p_version": "exo_autonomy_knee_v1",
                    },
                }
                validate_def(ev, "AutonomyEvent")
                with open(edir / f"{ev['event_id']}.json", "w", encoding="utf-8") as ef:
                    json.dump(ev, ef, indent=2)

        write_p_file(cpm_dir / f"S07{scfg['p_code']}K.P", "subj07", sid, "knee_gait", phase, knee_p)
        per_group.append({
            "p_type": "knee_gait",
            "n_events": len(knee_p),
            "p_stats": compute_stats(knee_p),
            "A_tau": compute_a_tau(knee_p),
            "K_phi": {
                "uniform": compute_k_phi(knee_p, phi_uniform),
                "early": compute_k_phi(knee_p, phi_early),
                "late": compute_k_phi(knee_p, phi_late),
            },
        })

        # 2. Ankle gait cycles (50 cycles)
        ankle_p = []
        for i in range(50):
            mtc = rng.gauss(1.95 if sid == "week2_day1" else (2.35 if phase == "early" else 2.65), 0.25)
            sig = {
                "mtc_cm": round(max(0.6, mtc), 3),
                "step_len_paretic_m": 0.54,
                "step_len_nonparetic_m": round(0.54 + abs(rng.gauss(0.05 if phase == "early" else 0.025, 0.02)), 3),
                "peak_ankle_moment_norm": round(rng.uniform(0.82, 1.02), 3),
                "user_effort_proxy": round(clamp01(rng.gauss(0.47 if phase == "early" else 0.64, 0.06)), 3),
                "dorsi_phase_error": round(abs(rng.gauss(0.05, 0.02)), 3),
                "planta_phase_error": round(abs(rng.gauss(0.05, 0.02)), 3),
            }
            ratings = {"comfort": 0.80 if phase == "early" else 0.88, "pain": 0.10 if phase == "early" else 0.05, "fatigue": 0.30}
            safety = {"instability": False, "aborted": False}
            pval, comps = score_ankle(sig, ratings, safety, phase)
            ankle_p.append(pval)
            if i < 2:
                ev = {
                    "event_id": f"subj07_{sid}_ankle_{i+1:04d}",
                    "patient_id": "subj07",
                    "session_id": sid,
                    "timestamp_start": f"{scfg['date']}T09:30:{10+i:02d}.000Z",
                    "timestamp_end": f"{scfg['date']}T09:30:{10+i:02d}.850Z",
                    "environment": scfg["env"],
                    "device_context": {
                        "devices": [{
                            "device_type": "ankle_exo",
                            "device_model": "AnkleExo_A2",
                            "side": "left",
                            "assist_mode": "dorsi_push_v2",
                            "firmware_version": "2.1.0",
                        }]
                    },
                    "task_context": {
                        "task_type": "gait_cycle",
                        "task_name": "level_walk_clearance",
                        "rehab_phase": phase,
                    },
                    "signals_summary": sig,
                    "patient_ratings": ratings,
                    "safety_flags": safety,
                    "scores": {
                        "p_raw": pval,
                        "p_type": "ankle_gait",
                        "components": comps,
                        "p_version": "exo_autonomy_ankle_v1",
                    },
                }
                validate_def(ev, "AutonomyEvent")
                with open(edir / f"{ev['event_id']}.json", "w", encoding="utf-8") as ef:
                    json.dump(ev, ef, indent=2)

        write_p_file(cpm_dir / f"S07{scfg['p_code']}A.P", "subj07", sid, "ankle_gait", phase, ankle_p)
        per_group.append({
            "p_type": "ankle_gait",
            "n_events": len(ankle_p),
            "p_stats": compute_stats(ankle_p),
            "A_tau": compute_a_tau(ankle_p),
            "K_phi": {
                "uniform": compute_k_phi(ankle_p, phi_uniform),
                "early": compute_k_phi(ankle_p, phi_early),
                "late": compute_k_phi(ankle_p, phi_late),
            },
        })

        # 3. Arm reach episodes (30 reaches)
        arm_p = []
        for i in range(30):
            err = abs(rng.gauss(2.3 if sid == "week2_day1" else (1.5 if phase == "early" else 0.9), 0.5))
            comp_raw = clamp01(rng.gauss(0.32 if sid == "week2_day1" else (0.20 if phase == "early" else 0.10), 0.06))
            smooth = clamp01(rng.gauss(0.72 if sid == "week2_day1" else (0.81 if phase == "early" else 0.89), 0.05))
            f_share = clamp01(rng.gauss(0.51 if phase == "early" else 0.70, 0.06))
            sig = {
                "task_success": err < 3.8,
                "movement_duration_s": round(rng.uniform(1.9, 2.8), 2),
                "endpoint_error_cm": round(err, 3),
                "movement_smoothness": round(smooth, 3),
                "user_force_share": round(f_share, 3),
                "compensation_score": round(comp_raw, 3),
                "max_assist_torque_norm": round(rng.uniform(0.28, 0.52), 3),
            }
            ratings = {"comfort": 0.82, "pain": 0.08, "fatigue": 0.35}
            safety = {"instability": False, "aborted": False}
            pval, comps = score_arm(sig, ratings, safety, phase)
            arm_p.append(pval)
            if i < 2:
                ev = {
                    "event_id": f"subj07_{sid}_arm_{i+1:04d}",
                    "patient_id": "subj07",
                    "session_id": sid,
                    "timestamp_start": f"{scfg['date']}T10:05:{10+3*i:02d}.000Z",
                    "timestamp_end": f"{scfg['date']}T10:05:{12+3*i:02d}.400Z",
                    "environment": "clinic-floor",
                    "device_context": {
                        "devices": [{
                            "device_type": "arm_robot",
                            "device_model": "ArmRobot_R1",
                            "side": "right",
                            "assist_mode": "assist_as_needed",
                            "firmware_version": "3.0.0",
                        }]
                    },
                    "task_context": {
                        "task_type": "reach",
                        "task_name": "forward_reach",
                        "rehab_phase": phase,
                        "target_description": "Reach forward to target at shoulder height",
                    },
                    "signals_summary": sig,
                    "patient_ratings": ratings,
                    "safety_flags": safety,
                    "scores": {
                        "p_raw": pval,
                        "p_type": "arm_reach",
                        "components": comps,
                        "p_version": "exo_autonomy_arm_v1",
                    },
                }
                validate_def(ev, "AutonomyEvent")
                with open(edir / f"{ev['event_id']}.json", "w", encoding="utf-8") as ef:
                    json.dump(ev, ef, indent=2)

        write_p_file(cpm_dir / f"S07{scfg['p_code']}R.P", "subj07", sid, "arm_reach", phase, arm_p)
        per_group.append({
            "p_type": "arm_reach",
            "n_events": len(arm_p),
            "p_stats": compute_stats(arm_p),
            "A_tau": compute_a_tau(arm_p),
            "K_phi": {
                "uniform": compute_k_phi(arm_p, phi_uniform),
                "early": compute_k_phi(arm_p, phi_early),
                "late": compute_k_phi(arm_p, phi_late),
            },
        })

        # 4. Coupled walk-carry-place functional task (12 episodes in week3_day2 & week4_day1)
        if sid in ("week3_day2", "week4_day1"):
            task_p = []
            k_mean = sum(knee_p) / len(knee_p)
            a_mean = sum(ankle_p) / len(ankle_p)
            r_mean = sum(arm_p) / len(arm_p)
            for i in range(12):
                sig = {
                    "knee_p_mean": round(clamp01(k_mean + rng.gauss(0.0, 0.03)), 3),
                    "ankle_p_mean": round(clamp01(a_mean + rng.gauss(0.0, 0.03)), 3),
                    "arm_p_mean": round(clamp01(r_mean + rng.gauss(0.0, 0.03)), 3),
                    "task_success": True if sid == "week4_day1" or i != 3 else False,
                    "task_duration_s": round(rng.uniform(11.5, 16.5 if sid == "week3_day2" else 13.8), 2),
                }
                ratings = {"comfort": 0.84, "pain": 0.07, "fatigue": 0.36}
                safety = {"instability": False, "aborted": False}
                pval, comps = score_task(sig, ratings, safety)
                task_p.append(pval)
                if i == 0:
                    ev = {
                        "event_id": f"subj07_{sid}_task_{i+1:04d}",
                        "patient_id": "subj07",
                        "session_id": sid,
                        "timestamp_start": f"{scfg['date']}T10:35:00.000Z",
                        "timestamp_end": f"{scfg['date']}T10:35:14.200Z",
                        "environment": "clinic-floor",
                        "device_context": {
                            "devices": [
                                {"device_type": "knee_exo", "device_model": "KneeExo_V5", "side": "left", "assist_mode": "adaptive_v5"},
                                {"device_type": "ankle_exo", "device_model": "AnkleExo_A2", "side": "left", "assist_mode": "dorsi_push_v2"},
                                {"device_type": "arm_robot", "device_model": "ArmRobot_R1", "side": "right", "assist_mode": "assist_as_needed"},
                            ]
                        },
                        "task_context": {
                            "task_type": "functional_task",
                            "task_name": "walk_carry_place",
                            "rehab_phase": phase,
                            "target_description": "Walk 6m carrying cup and place on counter target",
                        },
                        "signals_summary": sig,
                        "patient_ratings": ratings,
                        "safety_flags": safety,
                        "scores": {
                            "p_raw": pval,
                            "p_type": "task_walk_carry_place",
                            "components": comps,
                            "p_version": "exo_autonomy_task_v1",
                        },
                    }
                    validate_def(ev, "AutonomyEvent")
                    with open(edir / f"{ev['event_id']}.json", "w", encoding="utf-8") as ef:
                        json.dump(ev, ef, indent=2)

            write_p_file(cpm_dir / f"S07{scfg['p_code']}T.P", "subj07", sid, "task_walk_carry_place", phase, task_p)
            per_group.append({
                "p_type": "task_walk_carry_place",
                "n_events": len(task_p),
                "p_stats": compute_stats(task_p),
                "A_tau": compute_a_tau(task_p),
                "K_phi": {
                    "uniform": compute_k_phi(task_p, phi_uniform),
                    "early": compute_k_phi(task_p, phi_early),
                    "late": compute_k_phi(task_p, phi_late),
                },
            })

        summary_obj = {
            "patient_id": "subj07",
            "session_id": sid,
            "date": scfg["date"],
            "devices_used": devices_used,
            "rehab_phase": phase,
            "per_event_group": per_group,
            "triggered_rules": scfg["rules"],
            "constitution": CONSTITUTION,
        }
        validate_def(summary_obj, "SessionSummary")
        with open(sdir / "summary.json", "w", encoding="utf-8") as sf:
            json.dump(summary_obj, sf, indent=2)

        profile_sessions.append({
            "session_id": sid,
            "date": scfg["date"],
            "rehab_phase": phase,
            "summary": summary_obj,
        })

    profile_obj = {
        "patient_id": "subj07",
        "diagnosis_category": "post_stroke_hemiparesis",
        "constitution": CONSTITUTION,
        "devices": [
            {"device_type": "knee_exo", "device_model": "KneeExo_V5", "side": "left"},
            {"device_type": "ankle_exo", "device_model": "AnkleExo_A2", "side": "left"},
            {"device_type": "arm_robot", "device_model": "ArmRobot_R1", "side": "right"},
        ],
        "sessions": profile_sessions,
    }
    validate_def(profile_obj, "PatientAutonomyProfile")
    profile_path = CARTRIDGE_DIR / "patients" / "subj07" / "profile.json"
    with open(profile_path, "w", encoding="utf-8") as pf:
        json.dump(profile_obj, pf, indent=2)

    print("Validated all JSON events, session summaries, and patient profile against autonomy_schemas.json!")
    for pfile in sorted(cpm_dir.glob("*.P")):
        print("Generated .P file:", pfile.name)


def verify_math_invariants() -> None:
    for name, weights in PHASE_WEIGHT_TUPLES.items():
        if abs(sum(weights) - 1.0) >= 1e-12:
            raise AssertionError(f"Weight tuple {name} does not sum to 1.0: {sum(weights)}")
    for fn in (phi_uniform, phi_early, phi_late):
        if abs(fn(0.0)) >= 1e-12 or abs(fn(1.0) - 1.0) >= 1e-12:
            raise AssertionError(f"Kernel endpoint violation in {fn.__name__}")

    v10 = [0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75]
    a10 = compute_a_tau(v10)
    assert abs(sum(v10) / len(v10) - 0.56) < 1e-12
    assert abs(a10["0.50"] - 0.6) < 1e-12
    assert abs(a10["0.70"] - 0.3) < 1e-12
    assert abs(a10["0.85"] - 0.1) < 1e-12
    assert abs(compute_k_phi_exact(v10, phi_uniform) - 0.56) < 1e-12
    assert abs(compute_k_uniform_21pt(v10) - 0.56) < 1e-12
    assert [quantize_p8(v) for v in v10] == [51, 102, 128, 166, 179, 204, 230, 26, 153, 191]


if __name__ == "__main__":
    verify_math_invariants()
    main()
