"""3-way numerical parity (< 1e-12) and native compilation tests for C99 and Rust edge_core."""

from __future__ import annotations

import math
from pathlib import Path
import random
import subprocess
import pytest

from zoe_gam1.accessible_volume import (
    accessible_volume,
    compute_k_phi,
    exact_staircase_integral,
    exact_stieltjes_k_phi,
    get_phi_lens,
    normalized_accessible_volume,
)
from zoe_gam1.ankle_exo import AnkleCycleEpisode, AnkleScoringConfig, score_ankle_cycle
from zoe_gam1.arm_robot import ArmScoringConfig, ArmTrialEpisode, score_arm_cycle
from zoe_gam1.functional_task import (
    FunctionalTaskConfig,
    FunctionalTaskEpisode,
    score_functional_task,
)
from zoe_gam1.knee_exo import GaitCycleEpisode, RehabScoringConfig, score_gait_cycle_to_p

REPO_ROOT = Path(__file__).resolve().parents[1]
C_SCORER = REPO_ROOT / "edge_core" / "c" / "gam1_scorer.c"
C_TEST = REPO_ROOT / "edge_core" / "c" / "test_gam1_c.c"
RUST_SCORER = REPO_ROOT / "edge_core" / "rust" / "gam1_scorer.rs"
RUSTC_BIN = "/home/cowboy/.cargo/bin/rustc"
GCC_BIN = "gcc"


def _fmt_opt(val: float | None) -> str:
    if val is None:
        return "none"
    if math.isnan(val):
        return "nan"
    if math.isinf(val):
        return "inf" if val > 0 else "-inf"
    return f"{val:.17g}"


def _fmt_req(val: float) -> str:
    if math.isnan(val):
        return "nan"
    if math.isinf(val):
        return "inf" if val > 0 else "-inf"
    return f"{val:.17g}"


def _fmt_bool(flag: bool) -> str:
    return "1" if flag else "0"


def _compile_edge_binaries(build_dir: Path) -> tuple[Path, Path]:
    c_bin = build_dir / "gam1_c_test"
    rust_test_bin = build_dir / "gam1_rust_test"
    rust_parity_bin = build_dir / "gam1_rust_parity"

    subprocess.run(
        [
            GCC_BIN,
            "-std=c99",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-O2",
            str(C_SCORER),
            str(C_TEST),
            "-lm",
            "-o",
            str(c_bin),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        [
            RUSTC_BIN,
            "--edition",
            "2021",
            "-O",
            "--test",
            str(RUST_SCORER),
            "-o",
            str(rust_test_bin),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        [
            RUSTC_BIN,
            "--edition",
            "2021",
            "-O",
            str(RUST_SCORER),
            "-o",
            str(rust_parity_bin),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return c_bin, rust_test_bin, rust_parity_bin  # type: ignore[return-value]


def test_c99_and_rust_compile_clean_and_pass_native_unit_tests(tmp_path: Path):
    c_bin, rust_test_bin, _rust_parity = _compile_edge_binaries(tmp_path)  # type: ignore[misc]

    c_res = subprocess.run([str(c_bin)], check=True, capture_output=True, text=True)
    assert "ALL C99 UNIT TESTS PASSED" in c_res.stdout

    r_res = subprocess.run([str(rust_test_bin)], check=True, capture_output=True, text=True)
    assert "test result: ok" in r_res.stdout


def test_three_way_numerical_parity_under_1e_12(tmp_path: Path):
    c_bin, _rust_test_bin, rust_parity_bin = _compile_edge_binaries(tmp_path)  # type: ignore[misc]

    rng = random.Random(20261204)
    parity_lines: list[str] = []
    expected_records: list[tuple[str, list[float] | None]] = []

    def _opt(prob_none: float, lo: float, hi: float) -> float | None:
        if rng.random() < prob_none:
            return None
        return rng.uniform(lo, hi)

    # 1. KNEE vectors (14 randomized + edge cases)
    knee_cases = [
        # (week, mode, speed, target, lp, lnp, sym_ovr, mom, jsv, eff, phase_err, tsat, comf, pain, stab)
        (1, "safety_gated", 0.78, 0.80, None, None, None, None, False, None, None, False, None, None, False),
        (4, "safety_gated", 0.80, 0.80, 0.50, 0.52, None, 1.30, False, 0.50, 0.04, True, 0.90, 0.72, True),
        (7, "pure_linear", 0.72, 0.82, 0.45, 0.51, 0.91, 1.15, True, 0.62, 0.08, True, 0.85, 0.85, True),
    ]
    for idx in range(12):
        week = rng.choice([1, 2, 3, 5, 6, 8])
        mode = rng.choice(["safety_gated", "pure_linear"])
        knee_cases.append(
            (
                week,
                mode,
                rng.uniform(0.35, 1.10),
                rng.uniform(0.65, 0.95),
                _opt(0.25, 0.35, 0.65),
                _opt(0.25, 0.35, 0.65),
                _opt(0.70, 0.50, 1.00),
                _opt(0.20, 0.40, 1.40),
                rng.random() < 0.15,
                _opt(0.20, 0.10, 0.95),
                _opt(0.20, 0.00, 0.30),
                rng.random() < 0.20,
                _opt(0.20, 0.30, 1.00),
                _opt(0.20, 0.00, 0.90),
                rng.random() < 0.15,
            )
        )

    for idx, case in enumerate(knee_cases):
        (
            week, mode, speed, target, lp, lnp, sym_ovr, mom,
            jsv, eff, phase_err, tsat, comf, pain, stab,
        ) = case
        ep = GaitCycleEpisode(
            episode_id=f"k_{idx}",
            subject="s1",
            session="wk",
            controller_version="ctrl_v5",
            speed_m_s=speed,
            target_speed_m_s=target,
            step_len_paretic_m=lp,
            step_len_nonparetic_m=lnp,
            symmetry_index_override=sym_ovr,
            peak_knee_moment_norm=mom,
            joint_safety_violation=jsv,
            user_effort_proxy=eff,
            phase_error_norm=phase_err,
            torque_saturated=tsat,
            comfort_rating=comf,
            pain_rating=pain,
            stability_intervention=stab,
            week_of_rehab=week,
        )
        cfg = RehabScoringConfig.curriculum_for_week(week, safety_mode=mode)  # type: ignore[arg-type]
        bd = score_gait_cycle_to_p(ep, cfg)
        parity_lines.append(
            " ".join([
                "KNEE", str(week), mode, _fmt_req(speed), _fmt_req(target),
                _fmt_opt(lp), _fmt_opt(lnp), _fmt_opt(sym_ovr), _fmt_opt(mom),
                _fmt_bool(jsv), _fmt_opt(eff), _fmt_opt(phase_err), _fmt_bool(tsat),
                _fmt_opt(comf), _fmt_opt(pain), _fmt_bool(stab),
            ])
        )
        expected_records.append(("KNEE", [bd.p_exo_gait, bd.p_control, bd.p_rehab, bd.safety_gate]))

    # 2. ANKLE vectors (MTC <= 0 edges + randomized)
    ankle_cases = [
        (2, "safety_gated", 0.0, 0.98, 0.01, 0.01, 0.75, False, 0.50, 0.50, None, 0.45, False, 0.95, 0.02, False),
        (2, "safety_gated", -0.004, 0.98, 0.01, 0.01, 0.75, False, 0.50, 0.50, None, 0.45, False, 0.95, 0.02, False),
        (2, "pure_linear", 0.0, 0.98, 0.01, 0.01, 0.75, False, 0.50, 0.50, None, 0.45, False, 0.95, 0.02, False),
        (5, "safety_gated", 0.020, None, None, None, None, False, None, None, None, None, True, None, None, False),
    ]
    for _ in range(12):
        week = rng.choice([1, 3, 4, 6])
        mode = rng.choice(["safety_gated", "pure_linear"])
        ankle_cases.append(
            (
                week,
                mode,
                rng.uniform(0.001, 0.030),
                _opt(0.2, 0.50, 1.15),
                _opt(0.25, 0.00, 0.25),
                _opt(0.25, 0.00, 0.25),
                _opt(0.2, 0.50, 1.35),
                rng.random() < 0.15,
                _opt(0.25, 0.35, 0.65),
                _opt(0.25, 0.35, 0.65),
                _opt(0.7, 0.60, 1.00),
                _opt(0.2, 0.15, 0.90),
                rng.random() < 0.20,
                _opt(0.2, 0.30, 1.00),
                _opt(0.2, 0.00, 0.90),
                rng.random() < 0.15,
            )
        )

    for idx, case in enumerate(ankle_cases):
        (
            week, mode, mtc, push, dorsi, plantar, mom, jsv,
            lp, lnp, sym_ovr, eff, tsat, comf, pain, stab,
        ) = case
        ep = AnkleCycleEpisode(
            episode_id=f"a_{idx}",
            subject="s1",
            session="wk",
            controller_version="ctrl_v5",
            mtc_m=mtc,
            push_off_power_ratio=push,
            dorsi_phase_error_norm=dorsi,
            plantar_phase_error_norm=plantar,
            peak_ankle_moment_norm=mom,
            joint_safety_violation=jsv,
            step_len_paretic_m=lp,
            step_len_nonparetic_m=lnp,
            symmetry_index_override=sym_ovr,
            user_effort_proxy=eff,
            torque_saturated=tsat,
            comfort_rating=comf,
            pain_rating=pain,
            stability_intervention=stab,
            week_of_rehab=week,
        )
        cfg = AnkleScoringConfig.curriculum_for_week(week, safety_mode=mode)  # type: ignore[arg-type]
        bd = score_ankle_cycle(ep, cfg)
        parity_lines.append(
            " ".join([
                "ANKLE", str(week), mode, _fmt_req(mtc), _fmt_opt(push),
                _fmt_opt(dorsi), _fmt_opt(plantar), _fmt_opt(mom), _fmt_bool(jsv),
                _fmt_opt(lp), _fmt_opt(lnp), _fmt_opt(sym_ovr), _fmt_opt(eff),
                _fmt_bool(tsat), _fmt_opt(comf), _fmt_opt(pain), _fmt_bool(stab),
            ])
        )
        expected_records.append(("ANKLE", [bd.p_ankle, bd.safety_gate]))

    # 3. ARM vectors (legacy task_success=None + 6-channel + missing channels)
    arm_cases = [
        (2, "safety_gated", 0.015, None, None, 1.02, 0.44, None, None, 0.78, False, False, 0.88, 0.08, False),
        (5, "safety_gated", 0.008, 1.1, 1.0, 0.98, 0.30, 0.58, 0.12, 0.85, False, False, 0.92, 0.05, False),
        (5, "safety_gated", 0.025, None, 0.0, None, None, None, None, None, False, True, None, 0.75, True),
    ]
    for _ in range(12):
        week = rng.choice([1, 3, 4, 6])
        mode = rng.choice(["safety_gated", "pure_linear"])
        arm_cases.append(
            (
                week,
                mode,
                rng.uniform(0.001, 0.060),
                _opt(0.5, 0.1, 6.0),
                _opt(0.25, 0.0, 1.0),
                _opt(0.2, 0.5, 1.6),
                _opt(0.25, 0.1, 0.9),
                _opt(0.5, 0.1, 0.9),
                _opt(0.2, 0.0, 0.6),
                _opt(0.2, 0.4, 1.35),
                rng.random() < 0.15,
                rng.random() < 0.20,
                _opt(0.2, 0.3, 1.0),
                _opt(0.2, 0.0, 0.9),
                rng.random() < 0.15,
            )
        )

    for idx, case in enumerate(arm_cases):
        (
            week, mode, err_m, err_cm, succ, jerk, act_eff, u_share,
            comp_s, mom, jsv, tsat, comf, pain, stab,
        ) = case
        ep = ArmTrialEpisode(
            episode_id=f"arm_{idx}",
            subject="s1",
            session="wk",
            controller_version="ctrl_v5",
            endpoint_error_m=err_m,
            endpoint_error_cm=err_cm,
            task_success=succ,
            jerk_norm=jerk,
            active_effort_ratio=act_eff,
            user_force_share=u_share,
            compensation_score=comp_s,
            peak_shoulder_moment_norm=mom,
            joint_safety_violation=jsv,
            torque_saturated=tsat,
            comfort_rating=comf,
            pain_rating=pain,
            stability_intervention=stab,
            week_of_rehab=week,
        )
        cfg = ArmScoringConfig.curriculum_for_week(week, safety_mode=mode)  # type: ignore[arg-type]
        bd = score_arm_cycle(ep, cfg)
        parity_lines.append(
            " ".join([
                "ARM", str(week), mode, _fmt_req(err_m), _fmt_opt(err_cm),
                _fmt_opt(succ), _fmt_opt(jerk), _fmt_opt(act_eff), _fmt_opt(u_share),
                _fmt_opt(comp_s), _fmt_opt(mom), _fmt_bool(jsv), _fmt_bool(tsat),
                _fmt_opt(comf), _fmt_opt(pain), _fmt_bool(stab),
            ])
        )
        expected_records.append(("ARM", [bd.p_arm, bd.safety_gate]))

    # 4. TASK vectors (walk_carry_place + major_instability + missing segments)
    task_cases = [
        (2, "safety_gated", None, None, None, None, 0.0, 18.0, None, None, None, None, False, False, False),
        (5, "safety_gated", 0.86, 0.84, None, 0.88, 1.0, 12.5, None, 0.90, 0.20, 0.10, True, False, False),
        (5, "pure_linear", 0.86, 0.84, 0.80, 0.88, 1.0, 12.5, 10.0, 0.90, 0.20, 0.78, True, True, True),
    ]
    for _ in range(12):
        week = rng.choice([1, 3, 4, 6])
        mode = rng.choice(["safety_gated", "pure_linear"])
        task_cases.append(
            (
                week,
                mode,
                _opt(0.25, 0.2, 0.98),
                _opt(0.25, 0.2, 0.98),
                _opt(0.25, 0.2, 0.98),
                _opt(0.25, 0.2, 0.98),
                rng.choice([0.0, 0.5, 1.0]),
                rng.uniform(8.0, 24.0),
                _opt(0.6, 9.0, 15.0),
                _opt(0.2, 0.3, 1.0),
                _opt(0.2, 0.0, 0.8),
                _opt(0.2, 0.0, 0.9),
                rng.random() < 0.2,
                rng.random() < 0.15,
                rng.random() < 0.2,
            )
        )

    for idx, case in enumerate(task_cases):
        (
            week, mode, pk, pa, ph, pr, succ, dur, ref_dur,
            comf, fat, pain, minst, jsv, tsat,
        ) = case
        ep = FunctionalTaskEpisode(
            episode_id=f"ft_{idx}",
            subject="s1",
            session="wk",
            controller_version="ctrl_v5",
            p_knee=pk,
            p_ankle=pa,
            p_hip=ph,
            p_arm=pr,
            task_success=succ,
            duration_s=dur,
            reference_duration_s=ref_dur,
            comfort_rating=comf,
            fatigue_rating=fat,
            pain_rating=pain,
            major_instability=minst,
            joint_safety_violation=jsv,
            torque_saturated=tsat,
            week_of_rehab=week,
        )
        cfg = FunctionalTaskConfig.curriculum_for_week(week, safety_mode=mode)  # type: ignore[arg-type]
        bd = score_functional_task(ep, cfg)
        parity_lines.append(
            " ".join([
                "TASK", str(week), mode, _fmt_opt(pk), _fmt_opt(pa), _fmt_opt(ph), _fmt_opt(pr),
                _fmt_req(succ), _fmt_req(dur), _fmt_opt(ref_dur), _fmt_opt(comf),
                _fmt_opt(fat), _fmt_opt(pain), _fmt_bool(minst), _fmt_bool(jsv), _fmt_bool(tsat),
            ])
        )
        expected_records.append(("TASK", [bd.p_task, bd.safety_gate]))

    # 5. LENS vectors (all 5 lenses across boundary + interior taus)
    for lens_name in ("uniform", "early", "late", "luxury", "bandpass"):
        lens = get_phi_lens(lens_name)
        for tau in (0.0, 0.25, 0.50, 0.55, 0.70, 0.85, 1.0):
            parity_lines.append(f"LENS {lens_name} {_fmt_req(tau)}")
            expected_records.append(("LENS", [lens.phi(tau), lens.phi_prime(tau)]))

    # 6. VOLUME vectors (empty + small + randomized distributions across all 5 lenses)
    score_slices = [
        [],
        [0.0, 0.50, 0.70, 0.85, 1.0],
        [rng.uniform(0.0, 1.0) for _ in range(30)],
        [rng.uniform(0.55, 0.99) for _ in range(40)],
    ]
    for lens_name in ("uniform", "early", "late", "luxury", "bandpass"):
        for sc in score_slices:
            tau = rng.choice([0.50, 0.70, 0.85])
            a_tau = float(accessible_volume(sc, tau))
            a_tilde = normalized_accessible_volume(sc, tau)
            k_phi = compute_k_phi(sc, lens_name)
            stieltjes = exact_stieltjes_k_phi(sc, lens_name)
            staircase = exact_staircase_integral(sc)
            sc_tokens = " ".join(_fmt_req(v) for v in sc)
            line = f"VOLUME {lens_name} {_fmt_req(tau)} {len(sc)}"
            if sc_tokens:
                line += " " + sc_tokens
            parity_lines.append(line)
            expected_records.append(("VOLUME", [a_tau, a_tilde, k_phi, stieltjes, staircase]))

    # 7. NaN / Inf rejection parity (C99 & Rust must emit ERR, Python raises ValueError)
    parity_lines.extend([
        "KNEE 1 safety_gated nan 0.80 none none none none 0 none none 0 none none 0",
        "ANKLE 1 safety_gated inf none none none none 0 none none none none 0 none none 0",
        "ARM 1 safety_gated 0.01 none none none none none nan none 0 0 none none 0",
        "TASK 1 safety_gated -inf none none none 1.0 12.0 none none none none 0 0 0",
        "LENS late nan",
        "VOLUME late 0.7 2 0.5 inf",
    ])
    expected_records.extend([("ERR", None)] * 6)

    assert len(parity_lines) >= 100
    stdin_payload = "\n".join(parity_lines) + "\n"

    c_out = subprocess.run(
        [str(c_bin), "--parity"],
        input=stdin_payload,
        check=True,
        capture_output=True,
        text=True,
    )
    r_out = subprocess.run(
        [str(rust_parity_bin), "--parity"],
        input=stdin_payload,
        check=True,
        capture_output=True,
        text=True,
    )

    c_lines = [ln.strip() for ln in c_out.stdout.splitlines() if ln.strip()]
    r_lines = [ln.strip() for ln in r_out.stdout.splitlines() if ln.strip()]
    assert len(c_lines) == len(expected_records)
    assert len(r_lines) == len(expected_records)

    for idx, ((kind, py_vals), c_ln, r_ln) in enumerate(zip(expected_records, c_lines, r_lines)):
        if kind == "ERR":
            assert c_ln.startswith("ERR "), f"Line {idx}: C99 did not reject invalid input: {c_ln}"
            assert r_ln.startswith("ERR "), f"Line {idx}: Rust did not reject invalid input: {r_ln}"
            continue

        assert py_vals is not None
        c_parts = c_ln.split()
        r_parts = r_ln.split()
        assert c_parts[0] == "OK", f"Line {idx} ({kind}) C99 error: {c_ln}"
        assert r_parts[0] == "OK", f"Line {idx} ({kind}) Rust error: {r_ln}"
        c_nums = [float(x) for x in c_parts[1:]]
        r_nums = [float(x) for x in r_parts[1:]]
        assert len(c_nums) == len(py_vals)
        assert len(r_nums) == len(py_vals)

        for col_i, (py_v, c_v, r_v) in enumerate(zip(py_vals, c_nums, r_nums)):
            assert abs(py_v - c_v) < 1e-12, (
                f"Line {idx} ({kind}) col {col_i}: Python {py_v} vs C99 {c_v}"
            )
            assert abs(py_v - r_v) < 1e-12, (
                f"Line {idx} ({kind}) col {col_i}: Python {py_v} vs Rust {r_v}"
            )
            assert abs(c_v - r_v) < 1e-12, (
                f"Line {idx} ({kind}) col {col_i}: C99 {c_v} vs Rust {r_v}"
            )
