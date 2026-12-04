"""Black-box dataset, JSON Schema, CP/M .P roundtrip, and <1e-12 parity tests."""

from __future__ import annotations

import importlib.util
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

import jsonschema
import pytest

WORKSPACE = Path("/home/cowboy/teamwork_projects/zoe_gem1986_workstation")
SDK_DIR = WORKSPACE / "sdk"
DATA_DIR = SDK_DIR / "autonomy_data"
CPM_DIR = DATA_DIR / "cpm_gem_p_files"
SUBJ07_DIR = DATA_DIR / "patients" / "subj07"
SCHEMA_PATH = SDK_DIR / "autonomy_schemas.json"
BUILD_SCRIPT = SDK_DIR / "build_cartridge_dataset.py"
WORKSTATION_ENGINE = WORKSPACE / "workstation" / "gem_engine.js"
GCC = "/usr/bin/gcc"

CANONICAL_P10 = [0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75]
CANONICAL_P8 = [51, 102, 128, 166, 179, 204, 230, 26, 153, 191]

EXPECTED_P_FILES = [
    "S07W2D1A.P",
    "S07W2D1K.P",
    "S07W2D1R.P",
    "S07W2D3A.P",
    "S07W2D3K.P",
    "S07W2D3R.P",
    "S07W3D2A.P",
    "S07W3D2K.P",
    "S07W3D2R.P",
    "S07W3D2T.P",
    "S07W4D1A.P",
    "S07W4D1K.P",
    "S07W4D1R.P",
    "S07W4D1T.P",
]

SESSION_IDS = ["week2_day1", "week2_day3", "week3_day2", "week4_day1"]


def _load_build_module() -> Any:
    spec = importlib.util.spec_from_file_location("build_cartridge_dataset", BUILD_SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _parse_p_file(path: Path) -> tuple[dict[str, str], list[float]]:
    meta: dict[str, str] = {}
    vals: list[float] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            if ":" in line:
                k, v = line[1:].split(":", 1)
                meta[k.strip()] = v.strip()
        else:
            vals.append(float(line))
    return meta, vals


def _choquet_layer_cake(p_vals: list[float], phi_fn: Callable[[float], float]) -> float:
    if not p_vals:
        return 0.0
    s = sorted(max(0.0, min(1.0, float(x))) for x in p_vals)
    n = len(s)
    prev = 0.0
    acc = 0.0
    for idx, val in enumerate(s):
        if val > prev:
            acc += (val - prev) * phi_fn((n - idx) / n)
            prev = val
    return acc


def _explicit_validate_event(ev: dict[str, Any]) -> None:
    req = (
        "event_id",
        "patient_id",
        "session_id",
        "timestamp_start",
        "timestamp_end",
        "device_context",
        "task_context",
        "signals_summary",
        "safety_flags",
        "scores",
    )
    for key in req:
        assert key in ev, f"Missing required event key {key}"
    assert isinstance(ev["event_id"], str) and len(ev["event_id"]) >= 1
    assert ev["task_context"]["task_type"] in {"gait_cycle", "reach", "functional_task"}
    assert ev["task_context"]["rehab_phase"] in {"early", "middle", "late"}
    assert isinstance(ev["safety_flags"]["instability"], bool)
    assert isinstance(ev["safety_flags"]["aborted"], bool)
    p_raw = ev["scores"]["p_raw"]
    if p_raw is not None:
        assert isinstance(p_raw, (int, float)) and 0.0 <= p_raw <= 1.0
    if "patient_ratings" in ev:
        for rk in ("comfort", "pain", "fatigue"):
            if rk in ev["patient_ratings"]:
                rv = ev["patient_ratings"][rk]
                assert isinstance(rv, (int, float)) and 0.0 <= rv <= 1.0


def _explicit_validate_summary(summary: dict[str, Any]) -> None:
    for key in ("patient_id", "session_id", "date", "devices_used", "rehab_phase", "per_event_group"):
        assert key in summary, f"Missing summary key {key}"
    assert summary["rehab_phase"] in {"early", "middle", "late"}
    assert isinstance(summary["per_event_group"], list) and len(summary["per_event_group"]) >= 1
    for grp in summary["per_event_group"]:
        for gkey in ("p_type", "n_events", "p_stats", "A_tau", "K_phi"):
            assert gkey in grp
        assert isinstance(grp["n_events"], int) and grp["n_events"] >= 0
        for tau_k, tau_v in grp["A_tau"].items():
            assert isinstance(tau_k, str)
            assert isinstance(tau_v, (int, float)) and 0.0 <= tau_v <= 1.0


def _run_node_gem_engine(js_snippet: str) -> dict[str, Any]:
    wrapper = f"""
const path = require("node:path");
const mod = require({json.dumps(str(WORKSTATION_ENGINE))});
const GEMEngine = (mod && (mod.evaluateVector10 || mod.phiUniform || mod.phi_uniform || mod.CONSTITUTION || mod.getConstitution))
  ? mod
  : (mod && mod.GEMEngine ? mod.GEMEngine : globalThis.GEMEngine);
if (!GEMEngine) {{
  throw new Error("GEMEngine not exported from gem_engine.js");
}}
{js_snippet}
"""
    res = subprocess.run(
        ["node", "-e", wrapper],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"node failed:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
    return json.loads(res.stdout.strip())


def test_build_cartridge_dataset_runs_cleanly_and_preserves_files() -> None:
    res = subprocess.run(
        [sys.executable, str(BUILD_SCRIPT)],
        cwd=SDK_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"build_cartridge_dataset.py failed:\n{res.stderr}\n{res.stdout}"
    actual_p = sorted(p.name for p in CPM_DIR.glob("*.P"))
    assert actual_p == sorted(EXPECTED_P_FILES)
    json_files = list(SUBJ07_DIR.rglob("*.json"))
    assert len(json_files) == 39, f"Expected 39 JSONs under subj07/, found {len(json_files)}"


def test_all_39_subj07_jsons_validate_against_schema() -> None:
    root_schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    defs = root_schema["$defs"]
    assert "AutonomyConstitution" in defs
    for owner in ("SessionSummary", "PatientAutonomyProfile"):
        props = defs[owner]["properties"]
        assert "constitution" in props
        assert "constitution" not in defs[owner].get("required", [])

    def validate_with_schema(obj: dict[str, Any], def_name: str) -> None:
        assert jsonschema is not None
        sub = {
            "$schema": root_schema["$schema"],
            "$defs": defs,
            "$ref": f"#/$defs/{def_name}",
        }
        jsonschema.validate(instance=obj, schema=sub)

    profile_path = SUBJ07_DIR / "profile.json"
    assert profile_path.is_file()
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    validate_with_schema(profile, "PatientAutonomyProfile")
    assert profile["patient_id"] == "subj07"
    assert len(profile["sessions"]) == 4

    summary_paths = sorted((SUBJ07_DIR / "sessions").glob("*/summary.json"))
    assert len(summary_paths) == 4
    for sp in summary_paths:
        summary = json.loads(sp.read_text(encoding="utf-8"))
        validate_with_schema(summary, "SessionSummary")
        _explicit_validate_summary(summary)

    event_paths = sorted((SUBJ07_DIR / "sessions").glob("*/events/*.json"))
    assert len(event_paths) == 34
    for ep in event_paths:
        event = json.loads(ep.read_text(encoding="utf-8"))
        validate_with_schema(event, "AutonomyEvent")
        _explicit_validate_event(event)


def test_all_14_p_files_roundtrip_python_and_c(tmp_path: Path) -> None:
    console_bin = tmp_path / "autonomy_console"
    compile_res = subprocess.run(
        [
            GCC,
            "-std=c99",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-pedantic",
            "-O2",
            "-DAUTONOMY_CLI_MAIN",
            str(SDK_DIR / "autonomy_core.c"),
            "-I",
            str(SDK_DIR),
            "-lm",
            "-o",
            str(console_bin),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert compile_res.returncode == 0, compile_res.stderr

    summaries: dict[str, dict[str, Any]] = {}
    for sid in SESSION_IDS:
        summaries[sid] = json.loads(
            (SUBJ07_DIR / "sessions" / sid / "summary.json").read_text(encoding="utf-8")
        )

    p_files = sorted(CPM_DIR.glob("*.P"))
    assert [p.name for p in p_files] == sorted(EXPECTED_P_FILES)

    mod = _load_build_module()

    for pf in p_files:
        meta, vals = _parse_p_file(pf)
        assert meta["Patient"] == "subj07"
        sid = meta["Session"]
        ptype = meta["p_type"]
        expected_n = int(meta["N"])
        assert len(vals) == expected_n and expected_n > 0

        grp = next(g for g in summaries[sid]["per_event_group"] if g["p_type"] == ptype)
        assert grp["n_events"] == expected_n
        assert abs(sum(vals) / len(vals) - grp["p_stats"]["mean"]) < 1e-3

        a_tau_py = mod.compute_a_tau(vals)
        for tau_key in ("0.50", "0.70", "0.85"):
            assert abs(a_tau_py[tau_key] - grp["A_tau"][tau_key]) < 1e-4

        c_res = subprocess.run(
            [str(console_bin), str(pf)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert c_res.returncode == 0, c_res.stderr
        assert f"Events: {expected_n}" in c_res.stdout
        assert sid in c_res.stdout
        assert ptype in c_res.stdout

        m_k = re.search(r"K_uniform\s*=\s*([0-9.]+)", c_res.stdout)
        assert m_k is not None, f"K_uniform not found in C output for {pf.name}:\n{c_res.stdout}"
        assert abs(float(m_k.group(1)) - grp["K_phi"]["uniform"]) < 1e-3

        for tau_str in ("0.50", "0.70", "0.85"):
            m_a = re.search(
                rf"tau\s*=\s*{re.escape(tau_str)}\s*:\s*A_tau\s*=\s*(\d+)\s*/\s*(\d+)",
                c_res.stdout,
            )
            assert m_a is not None, f"tau={tau_str} not found in C output for {pf.name}"
            cnt = int(m_a.group(1))
            tot = int(m_a.group(2))
            assert tot == expected_n
            assert abs((cnt / tot) - grp["A_tau"][tau_str]) < 1e-3


def test_python_phase_weights_sum_to_one_and_phi_boundaries() -> None:
    mod = _load_build_module()

    for phase in ("early", "middle", "late"):
        m_k = 0.45 if phase == "early" else 0.65
        k_val, _ = mod.score_knee(
            {
                "speed_m_s": 0.60,
                "target_speed_m_s": 0.60,
                "step_len_paretic_m": 0.54,
                "step_len_nonparetic_m": 0.54,
                "peak_knee_moment_norm": 0.80,
                "user_effort_proxy": m_k,
                "phase_error": 0.0,
            },
            {"comfort": 1.0, "pain": 0.0, "fatigue": 0.0},
            {"instability": False, "aborted": False},
            phase,
        )
        assert abs(k_val - 1.0) < 1e-12

        a_val, _ = mod.score_ankle(
            {
                "mtc_cm": 2.5,
                "step_len_paretic_m": 0.54,
                "step_len_nonparetic_m": 0.54,
                "peak_ankle_moment_norm": 0.90,
                "user_effort_proxy": m_k,
                "dorsi_phase_error": 0.0,
                "planta_phase_error": 0.0,
            },
            {"comfort": 1.0, "pain": 0.0, "fatigue": 0.0},
            {"instability": False, "aborted": False},
            phase,
        )
        assert abs(a_val - 1.0) < 1e-12

        m_r = 0.50 if phase == "early" else 0.70
        r_val, _ = mod.score_arm(
            {
                "task_success": True,
                "endpoint_error_cm": 0.0,
                "movement_smoothness": 1.0,
                "user_force_share": m_r,
                "compensation_score": 0.0,
                "max_assist_torque_norm": 0.30,
            },
            {"comfort": 1.0, "pain": 0.0, "fatigue": 0.0},
            {"instability": False, "aborted": False},
            phase,
        )
        assert abs(r_val - 1.0) < 1e-12

    t_val, _ = mod.score_task(
        {
            "knee_p_mean": 1.0,
            "ankle_p_mean": 1.0,
            "arm_p_mean": 1.0,
            "task_success": True,
            "task_duration_s": 10.0,
        },
        {"comfort": 1.0, "pain": 0.0, "fatigue": 0.0},
        {"instability": False, "aborted": False},
    )
    assert abs(t_val - 1.0) < 1e-12

    for fn in (mod.phi_uniform, mod.phi_early, mod.phi_late):
        assert abs(fn(0.0)) < 1e-12
        assert abs(fn(1.0) - 1.0) < 1e-12

    js_bounds = _run_node_gem_engine(
        """
const phiU = GEMEngine.phiUniform || GEMEngine.phi_uniform;
const phiE = GEMEngine.phiEarly || GEMEngine.phi_early;
const phiL = GEMEngine.phiLate || GEMEngine.phi_late;
console.log(JSON.stringify({
  u0: phiU(0), u1: phiU(1),
  e0: phiE(0), e1: phiE(1),
  l0: phiL(0), l1: phiL(1),
}));
"""
    )
    for k0, k1 in (("u0", "u1"), ("e0", "e1"), ("l0", "l1")):
        assert abs(js_bounds[k0]) < 1e-12
        assert abs(js_bounds[k1] - 1.0) < 1e-12


def test_canonical_10_value_cross_platform_parity_c_python_js(tmp_path: Path) -> None:
    # 1. C99 --vector10
    console_bin = tmp_path / "autonomy_console"
    compile_res = subprocess.run(
        [
            GCC,
            "-std=c99",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-pedantic",
            "-O2",
            "-DAUTONOMY_CLI_MAIN",
            str(SDK_DIR / "autonomy_core.c"),
            "-I",
            str(SDK_DIR),
            "-lm",
            "-o",
            str(console_bin),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert compile_res.returncode == 0, compile_res.stderr
    c_res = subprocess.run([str(console_bin), "--vector10"], capture_output=True, text=True, check=False)
    assert c_res.returncode == 0, c_res.stderr
    c_out = json.loads(c_res.stdout.strip())

    # 2. Python (build_cartridge_dataset.py + exact Choquet kernels)
    mod = _load_build_module()
    py_mean = sum(CANONICAL_P10) / len(CANONICAL_P10)
    py_a_tau = mod.compute_a_tau(CANONICAL_P10)
    py_k_uniform_exact = _choquet_layer_cake(CANONICAL_P10, mod.phi_uniform)
    py_k_early_exact = _choquet_layer_cake(CANONICAL_P10, mod.phi_early)
    py_k_late_exact = _choquet_layer_cake(CANONICAL_P10, mod.phi_late)
    py_k_21pt = mod.compute_k_uniform_21pt(CANONICAL_P10)
    py_p8 = [mod.quantize_p8(v) for v in CANONICAL_P10]

    # 3. Node GEMEngine.evaluateVector10()
    js_out = _run_node_gem_engine(
        """
const res = GEMEngine.evaluateVector10();
console.log(JSON.stringify(res));
"""
    )

    def pick(obj: dict[str, Any], *keys: str) -> Any:
        low = {k.lower(): v for k, v in obj.items()}
        for k in keys:
            if k in obj:
                return obj[k]
            if k.lower() in low:
                return low[k.lower()]
        raise KeyError(f"Missing {keys} in {sorted(obj.keys())}")

    # Strict < 1e-12 cross-platform parity on meanP, A_tau, K_uniform, K_uniform_21pt, and exact .P8
    c_mean = pick(c_out, "meanP", "mean_p", "mean")
    js_mean = pick(js_out, "meanP", "mean_p", "mean")
    assert abs(c_mean - 0.56) < 1e-12
    assert abs(py_mean - 0.56) < 1e-12
    assert abs(js_mean - 0.56) < 1e-12
    assert abs(c_mean - js_mean) < 1e-12

    c_a = c_out["A_tau"]
    assert isinstance(c_a, dict)
    js_a = pick(js_out, "A_tau", "a_tau")
    for tau_k, expected_a in (("0.50", 0.6), ("0.70", 0.3), ("0.85", 0.1)):
        tau_short = tau_k.rstrip("0") if tau_k != "0.50" else "0.5"
        c_val = pick(c_a, tau_k, tau_short)
        js_val_raw = pick(js_a, tau_k, tau_short)
        js_val = js_val_raw["fraction"] if isinstance(js_val_raw, dict) else js_val_raw
        py_val = py_a_tau[tau_k]
        assert abs(c_val - expected_a) < 1e-12
        assert abs(py_val - expected_a) < 1e-12
        assert abs(js_val - expected_a) < 1e-12

    c_ku = pick(c_out, "K_uniform", "k_uniform")
    js_ku = pick(js_out, "K_uniform", "k_uniform")
    assert abs(c_ku - 0.56) < 1e-12
    assert abs(py_k_uniform_exact - 0.56) < 1e-12
    assert abs(js_ku - 0.56) < 1e-12

    c_k21 = pick(c_out, "K_uniform_21pt", "k_uniform_21pt")
    js_k21 = pick(js_out, "K_uniform_21pt", "k_uniform_21pt")
    assert abs(c_k21 - 0.56) < 1e-12
    assert abs(py_k_21pt - 0.56) < 1e-12
    assert abs(js_k21 - 0.56) < 1e-12

    c_p8 = pick(c_out, "P8", "p8", "p8_quantized")
    js_p8 = pick(js_out, "P8", "p8", "p8_quantized")
    assert c_p8 == CANONICAL_P8
    assert py_p8 == CANONICAL_P8
    assert js_p8 == CANONICAL_P8

    # Python vs JS parity (< 1e-12) on K_early and K_late
    js_ke = pick(js_out, "K_early", "k_early")
    js_kl = pick(js_out, "K_late", "k_late")
    assert abs(py_k_early_exact - js_ke) < 1e-12
    assert abs(py_k_late_exact - js_kl) < 1e-12
