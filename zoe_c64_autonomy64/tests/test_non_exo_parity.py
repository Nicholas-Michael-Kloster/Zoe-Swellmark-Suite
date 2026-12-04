"""Black-box parity tests for Universal Dock non-exo scorers (Python vs C99)."""

from __future__ import annotations

import math
import subprocess
from pathlib import Path

import pytest

from zoe_c64.constants import TAU_GRID_11, THRESH_11, quantize_p
from zoe_c64.non_exo import (
    FREE_GAIT_PHASE_WEIGHTS,
    STS_PHASE_WEIGHTS,
    FreeGaitInput,
    StsInput,
    byte_to_micro_level,
    compute_autonomy_transfer,
    p_free_gait,
    p_sts,
    score_micro_level,
)

ROOT = Path(__file__).resolve().parent.parent
P8_TOOL = ROOT / "c99" / "p8_tool"
PARITY_TOL = 1e-12


def _parse_kv_output(stdout: str) -> dict[str, float | int]:
    parsed: dict[str, float | int] = {}
    for token in stdout.strip().split():
        key, val = token.split("=", 1)
        if key == "byte":
            parsed[key] = int(val)
        else:
            parsed[key] = float(val)
    return parsed


def _run_p8_tool(*args: str) -> subprocess.CompletedProcess[str]:
    assert P8_TOOL.is_file(), f"missing compiled C99 binary: {P8_TOOL}"
    return subprocess.run(
        [str(P8_TOOL), *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def test_c99_clean_compile_with_werror(tmp_path: Path) -> None:
    """Verify c99/non_exo_p8.c and c99/p8_tool.c compile cleanly under -std=c99 -Wall -Wextra -Werror."""
    out_bin = tmp_path / "p8_tool_check"
    res = subprocess.run(
        [
            "/usr/bin/gcc",
            "-std=c99",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-O2",
            f"-I{ROOT / 'c99'}",
            str(ROOT / "c99" / "non_exo_p8.c"),
            str(ROOT / "c99" / "p8_tool.c"),
            "-o",
            str(out_bin),
            "-lm",
        ],
        text=True,
        capture_output=True,
        check=False,
    )
    assert res.returncode == 0, f"gcc failed: {res.stderr}"
    assert out_bin.is_file()


def test_phase_weights_normalize_strictly_to_one() -> None:
    """Both p_sts and p_free_gait phase weights must sum strictly to 1.00."""
    for phase in ("early", "late"):
        sts_sum = sum(STS_PHASE_WEIGHTS[phase].values())
        gait_sum = sum(FREE_GAIT_PHASE_WEIGHTS[phase].values())
        assert math.isclose(sts_sum, 1.0, rel_tol=0.0, abs_tol=1e-15)
        assert math.isclose(gait_sum, 1.0, rel_tol=0.0, abs_tol=1e-15)


def test_quantize_half_up_and_thresh_grid() -> None:
    """Quantization uses floor(p*255 + 0.5) rather than banker's rounding."""
    assert quantize_p(0.5) == 128
    assert quantize_p(0.7) == 179
    assert quantize_p(0.85) == 217
    assert quantize_p(-0.2) == 0
    assert quantize_p(1.4) == 255
    assert quantize_p(float("nan")) == 0
    expected_thresh = tuple(quantize_p(tau) for tau in TAU_GRID_11)
    assert THRESH_11 == expected_thresh


@pytest.mark.parametrize(
    "case",
    [
        # Default early & late
        (2.0, 2.0, 30.0, 0.15, 0.0, 0.85, 0.0, 1, "early"),
        (2.0, 2.0, 30.0, 0.15, 0.0, 0.85, 0.0, 1, "late"),
        # Early vs late arm support penalty difference
        (2.4, 2.0, 42.0, 0.22, 1.0, 0.80, 0.10, 1, "early"),
        (2.4, 2.0, 42.0, 0.22, 1.0, 0.80, 0.10, 1, "late"),
        # Light arm support
        (3.1, 2.0, 55.0, 0.30, 0.5, 0.70, 0.25, 1, "early"),
        (3.1, 2.0, 55.0, 0.30, 0.5, 0.70, 0.25, 1, "late"),
        # Safety & pain gate boundaries: 0.40, 0.55, 0.70, unstable=0
        (2.0, 2.0, 30.0, 0.10, 0.0, 0.90, 0.40, 1, "early"),
        (2.0, 2.0, 30.0, 0.10, 0.0, 0.90, 0.55, 1, "late"),
        (2.0, 2.0, 30.0, 0.10, 0.0, 0.90, 0.70, 1, "early"),
        (2.0, 2.0, 30.0, 0.10, 0.0, 0.90, 0.85, 1, "late"),
        (2.0, 2.0, 30.0, 0.10, 0.0, 0.90, 0.00, 0, "early"),
        # Out-of-range clamping and edge values
        (-1.0, 0.0, 90.0, 0.90, 1.4, -0.3, 0.50, 1, "late"),
        (0.5, 2.5, 20.0, 0.00, -0.2, 1.5, -0.1, 1, "Early"),
    ],
)
def test_p_sts_python_c99_parity(case: tuple[float, float, float, float, float, float, float, int, str]) -> None:
    """p_sts matches c99/p8_tool sts within < 1e-12 and exact p8_byte."""
    t_s, t_ref, flex, sway, arms, comfort, pain, stab, phase = case
    py_res = p_sts(
        StsInput(
            time_to_stand_s=t_s,
            t_ref_s=t_ref,
            peak_trunk_flexion_deg=flex,
            sway_rms=sway,
            arms_use_level=arms,
            comfort_rating=comfort,
            pain_rating=pain,
            stability_flag=stab,
            rehab_phase=phase,
        )
    )
    proc = _run_p8_tool(
        "sts",
        repr(t_s),
        repr(t_ref),
        repr(flex),
        repr(sway),
        repr(arms),
        repr(comfort),
        repr(pain),
        str(stab),
        phase,
    )
    assert proc.returncode == 0, proc.stderr
    c_res = _parse_kv_output(proc.stdout)

    assert abs(py_res["p"] - float(c_res["p"])) < PARITY_TOL
    assert abs(py_res["p_raw"] - float(c_res["p_raw"])) < PARITY_TOL
    assert abs(py_res["gate"] - float(c_res["gate"])) < PARITY_TOL
    assert py_res["p8_byte"] == c_res["byte"]


def test_p_sts_gate_and_phase_behavior() -> None:
    """Verify non-compensatory safety/pain gate and early vs late phase mechanics."""
    unstable = p_sts(StsInput(stability_flag=0, pain_rating=0.0))
    assert unstable["gate"] == 0.0
    assert unstable["stability_score"] == 0.0
    assert unstable["p"] == 0.0
    assert unstable["p8_byte"] == 0

    pain_40 = p_sts(StsInput(pain_rating=0.40))
    pain_55 = p_sts(StsInput(pain_rating=0.55))
    pain_70 = p_sts(StsInput(pain_rating=0.70))
    assert math.isclose(pain_40["gate"], 1.0, abs_tol=1e-12)
    assert math.isclose(pain_55["gate"], 0.5, abs_tol=1e-12)
    assert pain_70["gate"] == 0.0
    assert pain_70["p"] == 0.0

    # Heavy arms use is penalized far more in late phase than early phase
    early_arms = p_sts(StsInput(arms_use_level=1.0, rehab_phase="early"))
    late_arms = p_sts(StsInput(arms_use_level=1.0, rehab_phase="late"))
    assert early_arms["arms_use_score"] > late_arms["arms_use_score"]
    assert math.isclose(early_arms["arms_use_score"], 0.70, abs_tol=1e-12)
    assert math.isclose(late_arms["arms_use_score"], 0.10, abs_tol=1e-12)

    with pytest.raises(ValueError):
        p_sts(StsInput(rehab_phase="invalid"))


@pytest.mark.parametrize(
    "case",
    [
        (0.85, 1.0, 0.52, 0.56, 0.85, 0.25, 0.85, 0.0, 1, "early"),
        (0.85, 1.0, 0.52, 0.56, 0.85, 0.25, 0.85, 0.0, 1, "late"),
        (0.45, 1.0, 0.30, 0.60, 0.60, 0.65, 0.70, 0.20, 1, "early"),
        (1.15, 1.0, 0.60, 0.58, 0.95, 0.15, 0.90, 0.05, 1, "late"),
        # Symmetry zero-length edge
        (0.80, 1.0, 0.00, 0.00, 0.80, 0.20, 0.80, 0.10, 1, "early"),
        # Safety & pain gate boundaries
        (0.85, 1.0, 0.52, 0.56, 0.85, 0.25, 0.85, 0.40, 1, "late"),
        (0.85, 1.0, 0.52, 0.56, 0.85, 0.25, 0.85, 0.55, 1, "early"),
        (0.85, 1.0, 0.52, 0.56, 0.85, 0.25, 0.85, 0.70, 1, "late"),
        (0.85, 1.0, 0.52, 0.56, 0.85, 0.25, 0.85, 0.00, 0, "early"),
        # Clamping & edge cases
        (-0.2, 0.0, 0.40, 0.80, 1.3, -0.1, 1.2, 0.45, 1, "LATE"),
    ],
)
def test_p_free_gait_python_c99_parity(
    case: tuple[float, float, float, float, float, float, float, float, int, str],
) -> None:
    """p_free_gait matches c99/p8_tool free-gait within < 1e-12 and exact p8_byte."""
    spd, tgt, sp, snp, stab_imu, effort, comfort, pain, stab_flag, phase = case
    py_res = p_free_gait(
        FreeGaitInput(
            speed_m_s=spd,
            target_speed_m_s=tgt,
            step_len_paretic_m=sp,
            step_len_nonparetic_m=snp,
            imu_stability_score=stab_imu,
            user_effort_proxy=effort,
            comfort_rating=comfort,
            pain_rating=pain,
            stability_flag=stab_flag,
            rehab_phase=phase,
        )
    )
    proc = _run_p8_tool(
        "free-gait",
        repr(spd),
        repr(tgt),
        repr(sp),
        repr(snp),
        repr(stab_imu),
        repr(effort),
        repr(comfort),
        repr(pain),
        str(stab_flag),
        phase,
    )
    assert proc.returncode == 0, proc.stderr
    c_res = _parse_kv_output(proc.stdout)

    assert abs(py_res["p"] - float(c_res["p"])) < PARITY_TOL
    assert abs(py_res["p_raw"] - float(c_res["p_raw"])) < PARITY_TOL
    assert abs(py_res["gate"] - float(c_res["gate"])) < PARITY_TOL
    assert py_res["p8_byte"] == c_res["byte"]


def test_p_free_gait_edge_cases_and_transfer() -> None:
    """Verify symmetry=0 guard, instability gate, and autonomy transfer helper."""
    zero_step = p_free_gait(FreeGaitInput(step_len_paretic_m=0.0, step_len_nonparetic_m=0.0))
    assert zero_step["symmetry_score"] == 0.0

    unstable = p_free_gait(FreeGaitInput(stability_flag=0))
    assert unstable["imu_stability"] == 0.0
    assert unstable["gate"] == 0.0
    assert unstable["p"] == 0.0

    transfer = compute_autonomy_transfer(0.80, 0.72)
    assert math.isclose(transfer["delta_transfer"], -0.08, abs_tol=1e-12)
    assert math.isclose(transfer["transfer_ratio"], 0.90, abs_tol=1e-12)

    zero_assisted = compute_autonomy_transfer(0.0, 0.50)
    assert zero_assisted["transfer_ratio"] == 0.0

    with pytest.raises(ValueError):
        p_free_gait(FreeGaitInput(rehab_phase="mid"))


@pytest.mark.parametrize(
    ("level", "expected_p", "expected_byte"),
    [
        (0, 0.25, 64),
        (1, 0.65, 166),
        (2, 0.92, 235),
    ],
)
def test_micro_scorer_python_c99_parity(level: int, expected_p: float, expected_byte: int) -> None:
    """0/1/2 hand-computable micro-scorer matches C99 and byte mappings."""
    val = score_micro_level(level)
    assert math.isclose(val, expected_p, abs_tol=1e-12)
    assert quantize_p(val) == expected_byte
    assert byte_to_micro_level(expected_byte) == level

    proc = _run_p8_tool("micro", str(level))
    assert proc.returncode == 0, proc.stderr
    c_res = _parse_kv_output(proc.stdout)
    assert abs(val - float(c_res["p"])) < PARITY_TOL
    assert c_res["byte"] == expected_byte


def test_micro_scorer_boundaries_and_errors() -> None:
    """Verify byte_to_micro_level thresholds and invalid level handling."""
    assert byte_to_micro_level(0) == 0
    assert byte_to_micro_level(114) == 0
    assert byte_to_micro_level(115) == 1
    assert byte_to_micro_level(200) == 1
    assert byte_to_micro_level(201) == 2
    assert byte_to_micro_level(255) == 2

    for bad in (-1, 3, True):
        with pytest.raises(ValueError):
            score_micro_level(bad)  # type: ignore[arg-type]

    proc = _run_p8_tool("micro", "3")
    assert proc.returncode != 0
