from __future__ import annotations

import math
import os
import struct
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures"

C99_CLI = ROOT / "c99" / "zoe_edge_cli"
CPP17_CLI = ROOT / "cpp17" / "zoe_edge_cli"
RUST_CLI = ROOT / "rust" / "zoe_edge_cli"
RUST_TESTS = ROOT / "rust" / "zoe_edge_tests"
PYTHON_DIR = ROOT / "python"

TOL = 1e-12


def _python_env() -> Dict[str, str]:
    env = os.environ.copy()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{PYTHON_DIR}{os.pathsep}{existing}" if existing else str(PYTHON_DIR)
    return env


def _backends() -> List[Tuple[str, List[str], Dict[str, str]]]:
    py_env = _python_env()
    base_env = os.environ.copy()
    return [
        ("c99", [str(C99_CLI)], base_env),
        ("cpp17", [str(CPP17_CLI)], base_env),
        ("rust", [str(RUST_CLI)], base_env),
        ("python", [sys.executable, "-m", "zoe_edge_stack.cli"], py_env),
    ]


def _parse_kv_line(line: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for tok in line.strip().split():
        if "=" not in tok:
            raise AssertionError(f"Expected key=value token, got {tok!r} in line {line!r}")
        k, v = tok.split("=", 1)
        out[k] = v
    return out


def _run_eval_batch(commands: List[str]) -> Dict[str, List[Dict[str, str]]]:
    stdin_payload = "\n".join(commands) + "\n"
    results: Dict[str, List[Dict[str, str]]] = {}
    for name, cmd, env in _backends():
        proc = subprocess.run(
            cmd + ["eval"],
            input=stdin_payload,
            text=True,
            capture_output=True,
            env=env,
            timeout=30,
        )
        assert proc.returncode == 0, f"{name} eval failed: {proc.stderr}"
        lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
        assert len(lines) == len(commands), (
            f"{name} eval returned {len(lines)} lines for {len(commands)} commands:\n{proc.stdout}"
        )
        results[name] = [_parse_kv_line(ln) for ln in lines]
    return results


# ---------------------------------------------------------------------------
# Independent Mathematical Reference Oracle (from SPEC.md Sections 3 & 5)
# ---------------------------------------------------------------------------

def _clamp01(x: float) -> float:
    if x < 0.0:
        return 0.0
    if x > 1.0:
        return 1.0
    return x


def _all_finite(*vals: float) -> bool:
    return all(math.isfinite(v) for v in vals)


def ref_score_knee(
    stance: float,
    flex: float,
    share: float,
    m_star: float,
    sym: float,
    comfort: float,
    torque: float,
    pain: float,
    stumble: int,
    overload: int,
    valid: int,
    phase: int,
) -> Dict[str, float | int | str]:
    if not valid or not _all_finite(stance, flex, share, m_star, sym, comfort, torque, pain) or torque < 0.0:
        return {"valid": 0, "p": 0.0, "linear_p": 0.0, "gate": 0.0, "instability": 0, "status": "data_incomplete"}
    s_stance = _clamp01(stance)
    s_flex = _clamp01(flex)
    s_effort = math.exp(-abs(_clamp01(share) - _clamp01(m_star)) / 0.22)
    s_sym = _clamp01(sym)
    s_comfort = 0.5 * _clamp01(comfort) + 0.5 * (1.0 - _clamp01(pain))
    if phase == 2:
        linear_p = 0.25 * s_stance + 0.22 * s_flex + 0.20 * s_effort + 0.20 * s_sym + 0.13 * s_comfort
    elif phase == 3:
        linear_p = 0.25 * s_stance + 0.22 * s_flex + 0.23 * s_effort + 0.20 * s_sym + 0.10 * s_comfort
    else:
        linear_p = 0.25 * s_stance + 0.20 * s_flex + 0.15 * s_effort + 0.20 * s_sym + 0.20 * s_comfort
    instab = 1 if (stumble or overload) else 0
    if instab:
        gate = 0.0
    else:
        excess_t = (torque - 0.65) if torque > 0.65 else 0.0
        pain_c = _clamp01(pain)
        pain_gate = 1.0 if pain_c <= 0.60 else _clamp01((1.0 - pain_c) / 0.40)
        torque_gate = 1.0 if excess_t <= 0.20 else math.exp(-(excess_t - 0.20) / 0.15)
        gate = pain_gate * torque_gate
    p = _clamp01(linear_p * gate)
    return {"valid": 1, "p": p, "linear_p": linear_p, "gate": gate, "instability": instab, "status": "ok"}


def ref_score_ankle(
    clear: float,
    push: float,
    share: float,
    m_star: float,
    load: float,
    comfort: float,
    pain: float,
    dropfoot: int,
    overload: int,
    valid: int,
    phase: int,
) -> Dict[str, float | int | str]:
    if not valid or not _all_finite(clear, push, share, m_star, load, comfort, pain) or load < 0.0:
        return {"valid": 0, "p": 0.0, "linear_p": 0.0, "gate": 0.0, "instability": 0, "status": "data_incomplete"}
    s_clear = _clamp01(clear)
    s_push = _clamp01(push)
    s_effort = math.exp(-abs(_clamp01(share) - _clamp01(m_star)) / 0.22)
    excess_load = (load - 0.65) if load > 0.65 else 0.0
    s_load = math.exp(-excess_load / 0.20)
    s_comfort = 0.5 * _clamp01(comfort) + 0.5 * (1.0 - _clamp01(pain))
    if phase == 2:
        linear_p = 0.28 * s_clear + 0.25 * s_push + 0.20 * s_effort + 0.15 * s_load + 0.12 * s_comfort
    elif phase == 3:
        linear_p = 0.28 * s_clear + 0.27 * s_push + 0.22 * s_effort + 0.13 * s_load + 0.10 * s_comfort
    else:
        linear_p = 0.28 * s_clear + 0.22 * s_push + 0.15 * s_effort + 0.15 * s_load + 0.20 * s_comfort
    instab = 1 if (dropfoot or overload) else 0
    if instab:
        gate = 0.0
    else:
        pain_c = _clamp01(pain)
        pain_gate = 1.0 if pain_c <= 0.60 else _clamp01((1.0 - pain_c) / 0.40)
        load_gate = 1.0 if excess_load <= 0.20 else math.exp(-(excess_load - 0.20) / 0.15)
        gate = pain_gate * load_gate
    p = _clamp01(linear_p * gate)
    return {"valid": 1, "p": p, "linear_p": linear_p, "gate": gate, "instability": instab, "status": "ok"}


def ref_score_arm(
    succ: int,
    err: float,
    smooth: float,
    share: float,
    m_star: float,
    comp: float,
    torque: float,
    comfort: float,
    pain: float,
    gate_en: int,
    abort: int,
    valid: int,
    phase: int,
) -> Dict[str, float | int | str]:
    if not valid or not _all_finite(err, smooth, share, m_star, comp, torque, comfort, pain) or err < 0.0 or torque < 0.0:
        return {"valid": 0, "p": 0.0, "linear_p": 0.0, "gate": 0.0, "instability": 0, "status": "data_incomplete"}
    task_score = 0.5 * (1.0 if succ else 0.0) + 0.5 * math.exp(-err / 2.0)
    smooth_score = _clamp01(smooth)
    effort_balance = math.exp(-abs(_clamp01(share) - _clamp01(m_star)) / 0.22)
    comp_control = 1.0 - _clamp01(comp)
    excess_t = (torque - 0.65) if torque > 0.65 else 0.0
    load_safety = math.exp(-excess_t / 0.20)
    comfort_pain = 0.5 * _clamp01(comfort) + 0.5 * (1.0 - _clamp01(pain))
    if phase == 2:
        linear_p = (
            0.28 * task_score + 0.15 * smooth_score + 0.18 * effort_balance
            + 0.15 * comp_control + 0.10 * load_safety + 0.14 * comfort_pain
        )
    elif phase == 3:
        linear_p = (
            0.30 * task_score + 0.15 * smooth_score + 0.20 * effort_balance
            + 0.15 * comp_control + 0.10 * load_safety + 0.10 * comfort_pain
        )
    else:
        linear_p = (
            0.25 * task_score + 0.15 * smooth_score + 0.15 * effort_balance
            + 0.15 * comp_control + 0.10 * load_safety + 0.20 * comfort_pain
        )
    instab = 1 if abort else 0
    if abort:
        gate = 0.0
    elif gate_en:
        pain_c = _clamp01(pain)
        pain_gate = 1.0 if pain_c <= 0.60 else _clamp01((1.0 - pain_c) / 0.40)
        torque_gate = 1.0 if excess_t <= 0.20 else math.exp(-(excess_t - 0.20) / 0.15)
        gate = pain_gate * torque_gate
    else:
        gate = 1.0
    p = _clamp01(linear_p * gate)
    return {"valid": 1, "p": p, "linear_p": linear_p, "gate": gate, "instability": instab, "status": "ok"}


def ref_score_wc(
    dist: float,
    dur: float,
    stops: int,
    jerks: int,
    coll: int,
    near: int,
    interv: int,
    avoid: int,
    succ: int,
    path: float,
    comfort: float,
    anx: float,
    fat: float,
    valid: int,
    phase: int,
) -> Dict[str, float | int | str]:
    if (
        not valid
        or not _all_finite(dist, dur, path, comfort, anx, fat)
        or dur <= 0.0
        or dist < 0.0
        or path < 0.0
        or min(stops, jerks, coll, near, interv, avoid) < 0
    ):
        return {
            "valid": 0, "p": 0.0, "linear_p": 0.0, "safety_score": 0.0,
            "gate": 0.0, "instability": 0, "status": "data_incomplete",
        }
    task_score = 0.50 * (1.0 if succ else 0.0) + 0.50 * math.exp(-path / 0.50)
    if coll > 0:
        safety_score = 0.0
    else:
        safety_score = math.exp(-(0.35 * near + 0.50 * interv + 0.15 * avoid))
    dist_scale = (dist if dist > 1.0 else 1.0) / 10.0
    stops_10 = stops / dist_scale
    jerks_10 = jerks / dist_scale
    smooth_score = math.exp(-(0.35 * stops_10 + 0.65 * jerks_10) / 2.0)
    dur_min = (dur / 60.0) if dur > 60.0 else 1.0
    assist_burden = (interv + 0.5 * avoid) / dur_min
    aut_bal = math.exp(-assist_burden / 1.5)
    comfort_score = 0.40 * _clamp01(comfort) + 0.30 * (1.0 - _clamp01(anx)) + 0.30 * (1.0 - _clamp01(fat))
    if phase == 2:
        linear_p = 0.25 * task_score + 0.25 * safety_score + 0.18 * smooth_score + 0.17 * aut_bal + 0.15 * comfort_score
    elif phase == 3:
        linear_p = 0.30 * task_score + 0.22 * safety_score + 0.18 * smooth_score + 0.20 * aut_bal + 0.10 * comfort_score
    else:
        linear_p = 0.20 * task_score + 0.30 * safety_score + 0.15 * smooth_score + 0.15 * aut_bal + 0.20 * comfort_score
    if coll > 0:
        gate = 0.0
        p = 0.0
        instab = 1
    else:
        gate = 1.0
        p = _clamp01(linear_p)
        instab = 0
    return {
        "valid": 1, "p": p, "linear_p": linear_p, "safety_score": safety_score,
        "gate": gate, "instability": instab, "status": "ok",
    }


def ref_score_coupled(
    pk: float, vk: int, pa: float, va: int, parm: float, varm: int, lam: float, valid: int
) -> Dict[str, float | int | str]:
    if not valid or not vk or not va or not varm or not _all_finite(pk, pa, parm, lam):
        return {"valid": 0, "p": 0.0, "weakest": 0, "instability": 0, "status": "data_incomplete"}
    v0 = _clamp01(pk)
    v1 = _clamp01(pa)
    v2 = _clamp01(parm)
    if v0 <= v1 and v0 <= v2:
        weakest = 0
        min_v = v0
    elif v1 <= v2:
        weakest = 1
        min_v = v1
    else:
        weakest = 2
        min_v = v2
    if min_v <= 0.001:
        return {"valid": 1, "p": 0.0, "weakest": weakest, "instability": 1, "status": "ok"}
    geom = math.pow(v0 * v1 * v2, 1.0 / 3.0)
    lam_c = _clamp01(lam)
    p_coupled = _clamp01(math.pow(min_v, lam_c) * math.pow(geom, 1.0 - lam_c))
    return {"valid": 1, "p": p_coupled, "weakest": weakest, "instability": 0, "status": "ok"}


def ref_kernel(phase: int, uniform: int, tau: float) -> Tuple[float, float]:
    if uniform:
        phi = _clamp01(tau)
        phi_prime = 1.0 if (0.0 <= tau <= 1.0) else 0.0
        return phi, phi_prime
    if phase == 3:
        tau0, power, floor, span = 0.55, 2.6, 0.20, 0.45
        x = _clamp01(tau)
        phi = floor * x + (1.0 - floor) * (math.pow((x - tau0) / span, power) if x > tau0 else 0.0)
        if tau < 0.0 or tau > 1.0:
            phi_prime = 0.0
        elif tau <= tau0:
            phi_prime = floor
        else:
            phi_prime = floor + (1.0 - floor) * (power / span) * math.pow((tau - tau0) / span, power - 1.0)
        return phi, phi_prime
    center, steep, floor = (0.76, 7.0, 0.22) if phase == 2 else (0.68, 6.5, 0.25)

    def sig(v: float) -> float:
        return 1.0 / (1.0 + math.exp(-steep * (v - center)))

    s0 = sig(0.0)
    s1 = sig(1.0)
    span = s1 - s0
    x = _clamp01(tau)
    phi = floor * x + (1.0 - floor) * ((sig(x) - s0) / span)
    if tau < 0.0 or tau > 1.0:
        phi_prime = 0.0
    else:
        st = sig(tau)
        phi_prime = floor + (1.0 - floor) * ((steep * st * (1.0 - st)) / span)
    return phi, phi_prime


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_rust_unit_tests_pass() -> None:
    assert RUST_TESTS.exists(), f"Missing Rust unit test binary: {RUST_TESTS}"
    proc = subprocess.run([str(RUST_TESTS)], capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, f"rust/zoe_edge_tests failed:\n{proc.stdout}\n{proc.stderr}"


def test_five_modalities_four_way_parity() -> None:
    cases = []
    # Knee Gait cases
    knee_vecs = [
        (0.92, 0.88, 0.52, 0.50, 0.85, 0.90, 0.40, 0.10, 0, 0, 1, 1),
        (0.75, 0.80, 0.68, 0.68, 0.78, 0.82, 0.85, 0.60, 0, 0, 1, 2),
        (0.80, 0.85, 0.85, 0.82, 0.88, 0.70, 1.05, 0.75, 0, 0, 1, 3),
        (0.90, 0.90, 0.50, 0.50, 0.90, 0.90, 0.30, 0.10, 1, 0, 1, 0),
        (0.90, 0.90, 0.50, 0.50, 0.90, 0.90, 0.30, 0.10, 0, 1, 1, 1),
        (0.90, 0.90, 0.50, 0.50, 0.90, 0.90, 0.30, 0.10, 0, 0, 0, 1),
        (0.90, 0.90, 0.50, 0.50, 0.90, 0.90, -0.10, 0.10, 0, 0, 1, 1),
        (float("nan"), 0.90, 0.50, 0.50, 0.90, 0.90, 0.30, 0.10, 0, 0, 1, 1),
    ]
    for v in knee_vecs:
        cmd = (
            f"score_knee stance={v[0]} flex={v[1]} share={v[2]} m_star={v[3]} sym={v[4]} "
            f"comfort={v[5]} torque={v[6]} pain={v[7]} stumble={v[8]} overload={v[9]} "
            f"valid={v[10]} phase={v[11]}"
        )
        cases.append(("knee", cmd, ref_score_knee(*v)))

    # Ankle Gait cases
    ankle_vecs = [
        (0.88, 0.84, 0.50, 0.50, 0.55, 0.85, 0.12, 0, 0, 1, 1),
        (0.70, 0.75, 0.65, 0.68, 0.85, 0.72, 0.65, 0, 0, 1, 2),
        (0.91, 0.89, 0.80, 0.82, 1.05, 0.80, 0.85, 0, 0, 1, 3),
        (0.90, 0.90, 0.50, 0.50, 0.50, 0.90, 0.10, 1, 0, 1, 0),
        (0.90, 0.90, 0.50, 0.50, 0.50, 0.90, 0.10, 0, 1, 1, 1),
        (0.90, 0.90, 0.50, 0.50, 0.50, 0.90, 0.10, 0, 0, 0, 1),
        (0.90, 0.90, 0.50, 0.50, -0.05, 0.90, 0.10, 0, 0, 1, 1),
        (0.90, float("inf"), 0.50, 0.50, 0.50, 0.90, 0.10, 0, 0, 1, 1),
    ]
    for v in ankle_vecs:
        cmd = (
            f"score_ankle clear={v[0]} push={v[1]} share={v[2]} m_star={v[3]} load={v[4]} "
            f"comfort={v[5]} pain={v[6]} dropfoot={v[7]} overload={v[8]} valid={v[9]} phase={v[10]}"
        )
        cases.append(("ankle", cmd, ref_score_ankle(*v)))

    # Arm Reach cases
    arm_vecs = [
        (1, 1.8, 0.78, 0.52, 0.50, 0.15, 0.45, 0.85, 0.15, 1, 0, 1, 1),
        (0, 4.5, 0.55, 0.14, 0.68, 0.65, 0.95, 0.60, 0.75, 1, 0, 1, 2),
        (1, 0.6, 0.90, 0.81, 0.82, 0.08, 1.00, 0.88, 0.80, 0, 0, 1, 3),
        (1, 1.0, 0.80, 0.50, 0.50, 0.10, 0.40, 0.90, 0.10, 1, 1, 1, 0),
        (1, 1.0, 0.80, 0.50, 0.50, 0.10, 0.40, 0.90, 0.10, 1, 0, 0, 1),
        (1, -0.2, 0.80, 0.50, 0.50, 0.10, 0.40, 0.90, 0.10, 1, 0, 1, 1),
        (1, 1.0, 0.80, 0.50, 0.50, 0.10, -0.1, 0.90, 0.10, 1, 0, 1, 1),
        (1, 1.0, float("nan"), 0.50, 0.50, 0.10, 0.40, 0.90, 0.10, 1, 0, 1, 1),
    ]
    for v in arm_vecs:
        cmd = (
            f"score_arm succ={v[0]} err={v[1]} smooth={v[2]} share={v[3]} m_star={v[4]} "
            f"comp={v[5]} torque={v[6]} comfort={v[7]} pain={v[8]} gate_en={v[9]} "
            f"abort={v[10]} valid={v[11]} phase={v[12]}"
        )
        cases.append(("arm", cmd, ref_score_arm(*v)))

    # Powered Wheelchair (wc_drive) cases
    wc_vecs = [
        (25.0, 90.0, 1, 1, 0, 0, 0, 1, 1, 0.12, 0.90, 0.10, 0.15, 1, 1),
        (18.0, 75.0, 2, 3, 1, 2, 1, 2, 1, 0.20, 0.80, 0.25, 0.30, 1, 2),  # collision gate!
        (0.4, 30.0, 0, 1, 0, 1, 1, 1, 0, 0.85, 0.65, 0.40, 0.35, 1, 3),   # min clamping
        (15.0, 65.0, 1, 0, 0, 0, 0, 0, 1, 0.05, 0.95, 0.05, 0.05, 1, 0),
        (15.0, 65.0, 1, 0, 0, 0, 0, 0, 1, 0.05, 0.95, 0.05, 0.05, 0, 1),
        (15.0, 0.0, 1, 0, 0, 0, 0, 0, 1, 0.05, 0.95, 0.05, 0.05, 1, 1),
        (-2.0, 60.0, 1, 0, 0, 0, 0, 0, 1, 0.05, 0.95, 0.05, 0.05, 1, 1),
        (15.0, 60.0, -1, 0, 0, 0, 0, 0, 1, 0.05, 0.95, 0.05, 0.05, 1, 1),
        (15.0, 60.0, 0, 0, 0, 0, 0, 0, 1, float("nan"), 0.95, 0.05, 0.05, 1, 1),
    ]
    for v in wc_vecs:
        cmd = (
            f"score_wc dist={v[0]} dur={v[1]} stops={v[2]} jerks={v[3]} coll={v[4]} "
            f"near={v[5]} interv={v[6]} avoid={v[7]} succ={v[8]} path={v[9]} "
            f"comfort={v[10]} anx={v[11]} fat={v[12]} valid={v[13]} phase={v[14]}"
        )
        cases.append(("wc", cmd, ref_score_wc(*v)))

    # Coupled Walk + Carry + Place cases
    coupled_vecs = [
        (0.85, 1, 0.72, 1, 0.64, 1, 0.45, 1),
        (0.55, 1, 0.80, 1, 0.75, 1, 0.45, 1),
        (0.82, 1, 0.60, 1, 0.90, 1, 0.45, 1),
        (0.70, 1, 0.70, 1, 0.70, 1, 0.00, 1),
        (0.70, 1, 0.50, 1, 0.90, 1, 1.00, 1),
        (0.80, 1, 0.001, 1, 0.85, 1, 0.45, 1),  # <= 0.001 instability boundary
        (0.80, 1, 0.0011, 1, 0.85, 1, 0.45, 1),
        (0.80, 1, 0.70, 0, 0.85, 1, 0.45, 1),   # single limb invalid -> incomplete
        (0.80, 1, 0.70, 1, 0.85, 1, 0.45, 0),
        (0.80, 1, float("nan"), 1, 0.85, 1, 0.45, 1),
    ]
    for v in coupled_vecs:
        cmd = (
            f"score_coupled pk={v[0]} vk={v[1]} pa={v[2]} va={v[3]} "
            f"parm={v[4]} varm={v[5]} lam={v[6]} valid={v[7]}"
        )
        cases.append(("coupled", cmd, ref_score_coupled(*v)))

    res = _run_eval_batch([c[1] for c in cases])
    for idx, (kind, cmd, expected) in enumerate(cases):
        parsed_by_lang = {lang: res[lang][idx] for lang in res}
        for lang, got in parsed_by_lang.items():
            assert int(got["valid"]) == expected["valid"], f"{lang} {kind} valid mismatch on {cmd}: {got}"
            assert int(got["instability"]) == expected["instability"], f"{lang} {kind} instab mismatch: {got}"
            assert got["status"] == expected["status"], f"{lang} {kind} status mismatch: {got}"
            assert math.isclose(float(got["p"]), float(expected["p"]), rel_tol=0.0, abs_tol=TOL), (
                f"{lang} {kind} p mismatch: got {got['p']} vs {expected['p']}"
            )
            if kind in ("knee", "ankle", "arm", "wc"):
                for fld in ("linear_p", "gate"):
                    assert math.isclose(float(got[fld]), float(expected[fld]), rel_tol=0.0, abs_tol=TOL), (
                        f"{lang} {kind} {fld} mismatch: got {got[fld]} vs {expected[fld]}"
                    )
            if kind == "wc":
                assert math.isclose(
                    float(got["safety_score"]), float(expected["safety_score"]), rel_tol=0.0, abs_tol=TOL
                )
            if kind == "coupled":
                assert int(got["weakest"]) == expected["weakest"]
        # Cross-language pairwise < 1e-12 check
        ref_lang = parsed_by_lang["python"]
        for lang, got in parsed_by_lang.items():
            assert math.isclose(float(got["p"]), float(ref_lang["p"]), rel_tol=0.0, abs_tol=TOL), (
                f"{lang} vs python p drift: {got['p']} vs {ref_lang['p']}"
            )


def test_kernels_and_stieltjes_quadrature_parity() -> None:
    taus = [-0.2, 0.0, 0.15, 0.55, 0.68, 0.76, 0.85, 1.0, 1.25]
    cmds = []
    expected_k = []
    for phase in (0, 1, 2, 3):
        for uniform in (0, 1):
            for tau in taus:
                cmds.append(f"kernel phase={phase} uniform={uniform} tau={tau}")
                expected_k.append((phase, uniform, tau, ref_kernel(phase, uniform, tau)))

    # Summarize + Stieltjes quadrature test vectors (including boundary equality 0.5, 0.7, 0.85)
    sample_vals = [0.22, 0.50, 0.500001, 0.70, 0.700001, 0.85, 0.850001, 0.94]
    items_valid = ",".join(f"{x}:1" for x in sample_vals)
    items_mixed = items_valid + ",0.99:0,nan:1,1.05:1,-0.1:1"
    sum_cmds = [
        f"summarize phase=1 uniform=0 items={items_valid}",
        f"summarize phase=2 uniform=0 items={items_mixed}",
        f"summarize phase=3 uniform=0 items={items_valid}",
        f"summarize phase=1 uniform=1 items={items_valid}",
        "summarize phase=1 uniform=0 items=none",
        "summarize phase=1 uniform=0 items=0.5:0,nan:1",
    ]
    all_cmds = cmds + sum_cmds
    res = _run_eval_batch(all_cmds)

    for idx, (phase, uniform, tau, (exp_phi, exp_prime)) in enumerate(expected_k):
        for lang in res:
            got = res[lang][idx]
            got_phi = float(got["phi"])
            got_prime = float(got["phi_prime"])
            assert math.isclose(got_phi, exp_phi, rel_tol=0.0, abs_tol=TOL), (
                f"{lang} kernel phase={phase} uniform={uniform} tau={tau} phi={got_phi} != {exp_phi}"
            )
            assert math.isclose(got_prime, exp_prime, rel_tol=0.0, abs_tol=TOL), (
                f"{lang} kernel phase={phase} uniform={uniform} tau={tau} phi_prime={got_prime} != {exp_prime}"
            )
            if tau == 0.0:
                assert math.isclose(got_phi, 0.0, rel_tol=0.0, abs_tol=TOL)
            if tau == 1.0:
                assert math.isclose(got_phi, 1.0, rel_tol=0.0, abs_tol=TOL)

    # Check summarize & Stieltjes quadrature identity
    offset = len(cmds)
    sorted_vals = sorted(sample_vals)
    n_v = len(sorted_vals)
    exp_a50 = sum(1 for x in sorted_vals if x > 0.50) / n_v
    exp_a70 = sum(1 for x in sorted_vals if x > 0.70) / n_v
    exp_a85 = sum(1 for x in sorted_vals if x > 0.85) / n_v
    exp_mean = sum(sorted_vals) / n_v

    for j, phase, uniform, expected_total, expected_valid, expected_inc in [
        (0, 1, 0, 8, 8, 0),
        (1, 2, 0, 12, 8, 4),
        (2, 3, 0, 8, 8, 0),
        (3, 1, 1, 8, 8, 0),
    ]:
        # Piecewise Stieltjes quadrature: sum A_{t_m}(p) * (phi(t_{m+1}) - phi(t_m))
        breaks = [0.0] + sorted_vals + [1.0]
        stieltjes_k = 0.0
        for m in range(len(breaks) - 1):
            t_m, t_next = breaks[m], breaks[m + 1]
            a_tm = sum(1 for x in sorted_vals if x > t_m) / n_v
            stieltjes_k += a_tm * (ref_kernel(phase, uniform, t_next)[0] - ref_kernel(phase, uniform, t_m)[0])
        direct_k = sum(ref_kernel(phase, uniform, x)[0] for x in sorted_vals) / n_v
        assert math.isclose(stieltjes_k, direct_k, rel_tol=0.0, abs_tol=TOL)

        for lang in res:
            got = res[lang][offset + j]
            assert int(got["n_total"]) == expected_total
            assert int(got["n_valid"]) == expected_valid
            assert int(got["incomplete"]) == expected_total - expected_valid
            assert int(got["data_incomplete"]) == (1 if expected_inc > 0 else 0)
            assert math.isclose(float(got["valid_coverage"]), expected_valid / expected_total, rel_tol=0.0, abs_tol=TOL)
            assert math.isclose(float(got["mean_p"]), exp_mean, rel_tol=0.0, abs_tol=TOL)
            assert math.isclose(float(got["k_phi"]), stieltjes_k, rel_tol=0.0, abs_tol=TOL)
            assert math.isclose(float(got["a50"]), exp_a50, rel_tol=0.0, abs_tol=TOL)
            assert math.isclose(float(got["a70"]), exp_a70, rel_tol=0.0, abs_tol=TOL)
            assert math.isclose(float(got["a85"]), exp_a85, rel_tol=0.0, abs_tol=TOL)

    # Empty / all-invalid summarize checks
    for j, exp_total in [(4, 0), (5, 2)]:
        for lang in res:
            got = res[lang][offset + j]
            assert int(got["n_total"]) == exp_total
            assert int(got["n_valid"]) == 0
            assert int(got["data_incomplete"]) == 1
            for fld in ("valid_coverage", "mean_p", "k_phi", "a50", "a70", "a85"):
                assert math.isclose(float(got[fld]), 0.0, rel_tol=0.0, abs_tol=TOL)


def test_ring_buffer_and_s1_p3_rules_parity() -> None:
    cmds = []
    # 1. Empty ring buffer
    cmds.append("ring_run modality=0 items=none")
    # 2. Warm-up gating (W=20 for modality=0: 9 items of p=0.55 -> SAFETY=GREEN, QUALITY=GREEN, PROGRESSION=GREEN)
    items_9 = ",".join(["0.55:0:1"] * 9)
    cmds.append(f"ring_run modality=0 items={items_9}")
    # 3. Exactly warmed up at 10 items of p=0.55 -> SAFETY=GREEN, QUALITY=RED(2), PROGRESSION=RED(2)
    items_10 = ",".join(["0.55:0:1"] * 10)
    cmds.append(f"ring_run modality=0 items={items_10}")
    # 4. Arm W=10 warm-up at 5 items, plus ring wrap-around (12 items where first 2 low p=0.20 get evicted!)
    items_wrap = ",".join(["0.20:0:1"] * 2 + ["0.88:0:1"] * 10)
    cmds.append(f"ring_run modality=2 items={items_wrap}")
    # 5. Immediate hard safety BEFORE warm-up: 1 instability on first item (0.85 is NOT > 0.85)
    cmds.append("ring_run modality=0 items=0.85:1:1")
    # 5b. Strict > 0.85 boundary + non-latest instability: 0.85 then 0.86 -> a85=0.5, safety=YELLOW(1)
    cmds.append("ring_run modality=0 items=0.85:1:1,0.86:0:1")
    # 6. Immediate hard safety BEFORE warm-up: single p=0.30 -> a50=0 < 0.40 -> SAFETY=RED
    cmds.append("ring_run modality=0 items=0.30:0:1")
    # 7. Non-latest instability in last 10 -> SAFETY=YELLOW (1), QUALITY=GREEN (0), PROGRESSION=YELLOW (1)
    items_yel = ",".join(["0.90:1:1"] + ["0.90:0:1"] * 9)
    cmds.append(f"ring_run modality=2 items={items_yel}")
    # 8. Invalid items do NOT overwrite valid slots or alter metrics
    items_inv = ",".join(["0.90:0:1"] * 5 + ["0.10:1:0", "nan:0:1", "1.5:0:1"])
    cmds.append(f"ring_run modality=3 items={items_inv}")

    # Rules S1-P3 tests
    # R1: S1 acute drop (prev a50=0.80 -> latest a50=0.55, diff=0.25)
    cmds.append("rules modality=0 days_no_instab=20 sessions=1:20:0.80:0.60:0.20:0.10:0:0;1:20:0.55:0.40:0.10:0.10:0:0")
    # R2: S2 boundary: total_n_valid=100 (S2=0) vs total_n_valid=101 (S2=1) for gait (<0.60) and arm (<0.50)
    cmds.append("rules modality=0 days_no_instab=5 sessions=1:50:0.55:0.30:0.10:0.10:0:0;1:50:0.55:0.30:0.10:0.10:0:0")
    cmds.append("rules modality=0 days_no_instab=5 sessions=1:51:0.55:0.30:0.10:0.10:0:0;1:50:0.55:0.30:0.10:0.10:0:0")
    cmds.append("rules modality=2 days_no_instab=5 sessions=1:60:0.55:0.40:0.10:0.10:0:0;1:60:0.55:0.40:0.10:0.10:0:0")
    cmds.append("rules modality=2 days_no_instab=5 sessions=1:60:0.48:0.35:0.10:0.10:0:0;1:60:0.49:0.35:0.10:0.10:0:0")
    # R3: Q1 early stagnant low mid-bar
    cmds.append("rules modality=1 days_no_instab=3 sessions=1:20:0.65:0.25:0.05:0.10:0:0;1:20:0.66:0.28:0.05:0.10:0:0")
    # R4: Q2 late plateau (4 late sessions with 0.50<=a70<=0.70 and a85<0.20)
    cmds.append(
        "rules modality=0 days_no_instab=10 sessions="
        "3:20:0.85:0.60:0.15:0.10:0:0;3:20:0.85:0.62:0.18:0.10:0:0;"
        "3:20:0.86:0.65:0.19:0.10:0:0;3:20:0.87:0.68:0.15:0.10:0:0"
    )
    # R5: P1 + P2 + conjunctive gate passed (early phase, 3 strong sessions)
    cmds.append(
        "rules modality=2 days_no_instab=15 sessions="
        "1:15:0.90:0.75:0.35:0.15:0:0;1:15:0.92:0.78:0.40:0.18:0:0;1:15:0.95:0.80:0.45:0.20:0:0"
    )
    # R6: Conjunctive gate passed in late phase (gate_passed=1, P2=0)
    cmds.append("rules modality=3 days_no_instab=20 sessions=3:15:0.90:0.75:0.35:0.15:0:0;3:15:0.92:0.78:0.40:0.10:0:0")
    # R7: P3 strictly 0 when modality != 4, and 1 when modality == 4 & days_no_instab >= 14
    cmds.append("rules modality=4 days_no_instab=13 sessions=2:20:0.85:0.65:0.20:0.10:0:0")
    cmds.append("rules modality=4 days_no_instab=14 sessions=2:20:0.85:0.65:0.20:0.10:0:0")
    # R8: S1 suppresses P1, P2, P3
    cmds.append(
        "rules modality=4 days_no_instab=21 sessions="
        "1:20:0.90:0.75:0.35:0.10:0:0;1:20:0.90:0.75:0.35:0.10:0:0;1:20:0.90:0.75:0.35:0.65:0:0"
    )

    res = _run_eval_batch(cmds)

    expected_ring = [
        dict(n_valid=0, incomplete=0, warmed_up=0, a50=0.0, a70=0.0, a85=0.0, inst10=0, safety=0, quality=0, progression=0),
        dict(n_valid=9, incomplete=0, warmed_up=0, a50=1.0, a70=0.0, a85=0.0, inst10=0, safety=0, quality=0, progression=0),
        dict(n_valid=10, incomplete=0, warmed_up=1, a50=1.0, a70=0.0, a85=0.0, inst10=0, safety=0, quality=2, progression=2),
        dict(n_valid=10, incomplete=0, warmed_up=1, a50=1.0, a70=1.0, a85=1.0, inst10=0, safety=0, quality=0, progression=0),
        dict(n_valid=1, incomplete=0, warmed_up=0, a50=1.0, a70=1.0, a85=0.0, inst10=1, safety=2, quality=0, progression=0),
        dict(n_valid=2, incomplete=0, warmed_up=0, a50=1.0, a70=1.0, a85=0.5, inst10=1, safety=1, quality=0, progression=0),
        dict(n_valid=1, incomplete=0, warmed_up=0, a50=0.0, a70=0.0, a85=0.0, inst10=0, safety=2, quality=0, progression=0),
        dict(n_valid=10, incomplete=0, warmed_up=1, a50=1.0, a70=1.0, a85=1.0, inst10=1, safety=1, quality=0, progression=1),
        dict(n_valid=5, incomplete=3, warmed_up=1, a50=1.0, a70=1.0, a85=1.0, inst10=0, safety=0, quality=0, progression=0),
    ]
    for i, exp in enumerate(expected_ring):
        for lang in res:
            got = res[lang][i]
            assert int(got["advisory_only"]) == 1
            assert int(got["clinical_action_authorized"]) == 0
            for k in ("n_valid", "incomplete", "warmed_up", "inst10", "safety", "quality", "progression"):
                assert int(got[k]) == exp[k], f"{lang} ring[{i}] {k}: {got[k]} != {exp[k]}"
            for k in ("a50", "a70", "a85"):
                assert math.isclose(float(got[k]), exp[k], rel_tol=0.0, abs_tol=TOL)

    expected_rules = [
        dict(S1=1, S2=0, Q1=0, Q2=0, P1=0, P2=0, P3=0, gate_passed=0),
        dict(S1=0, S2=0, Q1=0, Q2=0, P1=0, P2=0, P3=0, gate_passed=0),
        dict(S1=0, S2=1, Q1=0, Q2=0, P1=0, P2=0, P3=0, gate_passed=0),
        dict(S1=0, S2=0, Q1=0, Q2=0, P1=0, P2=0, P3=0, gate_passed=0),
        dict(S1=0, S2=1, Q1=0, Q2=0, P1=0, P2=0, P3=0, gate_passed=0),
        dict(S1=0, S2=0, Q1=1, Q2=0, P1=0, P2=0, P3=0, gate_passed=0),
        dict(S1=0, S2=0, Q1=0, Q2=1, P1=0, P2=0, P3=0, gate_passed=1),
        dict(S1=0, S2=0, Q1=0, Q2=0, P1=1, P2=1, P3=0, gate_passed=1),
        dict(S1=0, S2=0, Q1=0, Q2=0, P1=0, P2=0, P3=0, gate_passed=1),
        dict(S1=0, S2=0, Q1=0, Q2=0, P1=0, P2=0, P3=0, gate_passed=0),
        dict(S1=0, S2=0, Q1=0, Q2=0, P1=0, P2=0, P3=1, gate_passed=0),
        dict(S1=1, S2=0, Q1=0, Q2=0, P1=0, P2=0, P3=0, gate_passed=0),
    ]
    offset = len(expected_ring)
    for j, exp in enumerate(expected_rules):
        for lang in res:
            got = res[lang][offset + j]
            assert int(got["advisory_only"]) == 1
            assert int(got["clinical_action_authorized"]) == 0
            for k, val in exp.items():
                assert int(got[k]) == val, f"{lang} rules[{j}] {k}: {got[k]} != {val}"


def test_pbin_v1_roundtrip_and_bounds_rejection(tmp_path: Path) -> None:
    golden_pbin = FIXTURES / "golden_arm_early.pbin"
    golden_p = FIXTURES / "golden_arm_early.p"
    golden_bytes = golden_pbin.read_bytes()

    # 1. All 4 languages write identical .PBIN bytes matching golden_arm_early.pbin
    vals = [0.805, 0.7412, 0.68, 0.9125, 0.5, 0.7, 0.85, 0.42, 0.61, 0.775, 0.88, 0.645]
    vals_arg = ",".join(str(x) for x in vals)
    written_paths = {}
    for lang, cmd, env in _backends():
        out_path = tmp_path / f"{lang}_out.pbin"
        proc = subprocess.run(
            cmd + ["write-pbin", str(out_path), "2", "1", "SUBJ_0001", "S01", vals_arg],
            capture_output=True,
            text=True,
            env=env,
            timeout=20,
        )
        assert proc.returncode == 0, f"{lang} write-pbin failed: {proc.stderr}"
        assert out_path.read_bytes() == golden_bytes, f"{lang} .PBIN bytes differed from golden APBF fixture"
        written_paths[lang] = out_path

    # 2. All 4 languages read-pbin on golden_arm_early.pbin + cross-written files
    for lang, cmd, env in _backends():
        proc = subprocess.run(
            cmd + ["read-pbin", str(golden_pbin)],
            capture_output=True,
            text=True,
            env=env,
            timeout=20,
        )
        assert proc.returncode == 0, f"{lang} read-pbin failed: {proc.stderr}"
        kv = _parse_kv_line(proc.stdout)
        assert int(kv["p_type"]) == 2
        assert int(kv["phase"]) == 1
        assert int(kv["n"]) == 12
        assert kv["patient_id"] == "SUBJ_0001"
        assert kv["session_id"] == "S01"
        got_vals = [float(x) for x in kv["values"].split(",")]
        assert len(got_vals) == 12
        for gv, ev in zip(got_vals, vals):
            assert abs(gv - ev) <= 1e-6

    # 3. Lossless .P <-> .PBIN conversion across all 4 languages (and N=0 empty .P)
    for lang, cmd, env in _backends():
        pbin_conv = tmp_path / f"{lang}_conv.pbin"
        p_conv = tmp_path / f"{lang}_conv.p"
        r1 = subprocess.run(cmd + ["p-to-pbin", str(golden_p), str(pbin_conv)], capture_output=True, text=True, env=env)
        assert r1.returncode == 0, f"{lang} p-to-pbin failed: {r1.stderr}"
        assert pbin_conv.read_bytes() == golden_bytes
        r2 = subprocess.run(cmd + ["pbin-to-p", str(pbin_conv), str(p_conv)], capture_output=True, text=True, env=env)
        assert r2.returncode == 0, f"{lang} pbin-to-p failed: {r2.stderr}"
        txt = p_conv.read_text(encoding="utf-8")
        assert txt.startswith("# AUTONOMY_P_LOG v1")
        assert "# p_type=arm_reach" in txt
        assert "# rehab_phase=early" in txt
        assert "# patient_id=SUBJ_0001" in txt
        assert "# session_id=S01" in txt
        assert "# advisory_only=true" in txt
        assert "# clinical_action_authorized=false" in txt
        parsed_vals = [float(ln) for ln in txt.splitlines() if ln.strip() and not ln.strip().startswith("#")]
        assert len(parsed_vals) == 12
        for pv, ev in zip(parsed_vals, vals):
            assert abs(pv - ev) <= 1e-6

        # N=0 .P <-> .PBIN
        empty_pbin = tmp_path / f"{lang}_empty.pbin"
        empty_p_out = tmp_path / f"{lang}_empty.p"
        r3 = subprocess.run(cmd + ["p-to-pbin", str(FIXTURES / "golden_plm_empty.p"), str(empty_pbin)], capture_output=True, text=True, env=env)
        assert r3.returncode == 0, f"{lang} empty p-to-pbin failed: {r3.stderr}"
        r4 = subprocess.run(cmd + ["pbin-to-p", str(empty_pbin), str(empty_p_out)], capture_output=True, text=True, env=env)
        assert r4.returncode == 0, f"{lang} empty pbin-to-p failed: {r4.stderr}"

    # 4. Strict malformed / truncated / bounds-violation rejection on read-pbin
    bad_cases: Dict[str, bytes] = {
        "too_short": golden_bytes[:10],
        "bad_magic": b"NOPE" + golden_bytes[4:],
        "bad_version": golden_bytes[:4] + b"\x02" + golden_bytes[5:],
        "bad_ptype": golden_bytes[:5] + b"\x05" + golden_bytes[6:],
        "bad_phase": golden_bytes[:6] + b"\x04" + golden_bytes[7:],
        "bad_reserved": golden_bytes[:7] + b"\x01" + golden_bytes[8:],
        "pid_len_33": struct.pack("<4sBBBBI B B", b"APBF", 1, 2, 1, 0, 0, 33, 0) + b"A" * 33,
        "sid_len_33": struct.pack("<4sBBBBI B B", b"APBF", 1, 2, 1, 0, 0, 0, 33) + b"B" * 33,
        "truncated_payload": golden_bytes[:-1],
        "trailing_byte": golden_bytes + b"\x00",
        "non_ascii_pid": struct.pack("<4sBBBBI B B", b"APBF", 1, 2, 1, 0, 0, 3, 0) + b"A\x80C",
        "nan_value": struct.pack("<4sBBBBI B B f", b"APBF", 1, 2, 1, 0, 1, 0, 0, float("nan")),
        "inf_value": struct.pack("<4sBBBBI B B f", b"APBF", 1, 2, 1, 0, 1, 0, 0, float("inf")),
        "neg_value": struct.pack("<4sBBBBI B B f", b"APBF", 1, 2, 1, 0, 1, 0, 0, -0.01),
        "gt1_value": struct.pack("<4sBBBBI B B f", b"APBF", 1, 2, 1, 0, 1, 0, 0, 1.01),
        "n_overflow": struct.pack("<4sBBBBI B B", b"APBF", 1, 2, 1, 0, 0xFFFFFFFF, 0, 0),
    }
    for case_name, raw in bad_cases.items():
        bad_file = tmp_path / f"bad_{case_name}.pbin"
        bad_file.write_bytes(raw)
        for lang, cmd, env in _backends():
            proc = subprocess.run(
                cmd + ["read-pbin", str(bad_file)],
                capture_output=True,
                text=True,
                env=env,
                timeout=15,
            )
            assert proc.returncode != 0, f"{lang} failed to reject malformed .PBIN case {case_name}"
