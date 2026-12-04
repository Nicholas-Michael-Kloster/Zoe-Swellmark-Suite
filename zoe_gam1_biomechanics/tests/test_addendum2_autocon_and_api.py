"""Addendum #2 verification tests: zero-heap AUTOCON CLI, CP/M formats, 3-way parity, and embedded C99/Rust APIs."""

from __future__ import annotations

import math
import os
from pathlib import Path
import random
import re
import struct
import subprocess

import pytest

from zoe_gam1.accessible_volume import (
    accessible_volume,
    compute_k_phi,
    normalized_accessible_volume,
)
from zoe_gam1.arm_robot import ArmScoringConfig, ArmTrialEpisode, score_arm_cycle
from zoe_gam1.cartridge import (
    export_cartridge_session,
    export_cpm_formats,
    import_cartridge_session,
    verify_cartridge_session,
)
from zoe_gam1.constitution import CONSTITUTIONAL_FRAMING
from zoe_gam1.functional_task import FunctionalTaskEpisode, score_functional_task
from zoe_gam1.knee_exo import GaitCycleEpisode, RehabScoringConfig, score_gait_cycle_to_p
from zoe_gam1.ankle_exo import AnkleCycleEpisode, AnkleScoringConfig, score_ankle_cycle


REPO_ROOT = Path(__file__).resolve().parents[1]
AUTOCON_SRC = REPO_ROOT / "edge_core" / "c" / "autocon.c"
AUTOCON_BIN = REPO_ROOT / "edge_core" / "c" / "autocon"
C_HEADER = REPO_ROOT / "edge_core" / "c" / "gam1_scorer.h"
C_SCORER = REPO_ROOT / "edge_core" / "c" / "gam1_scorer.c"
C_TEST = REPO_ROOT / "edge_core" / "c" / "test_gam1_c.c"
RUST_SCORER = REPO_ROOT / "edge_core" / "rust" / "gam1_scorer.rs"

GCC_BIN = "gcc"
NM_BIN = "nm"
RUSTC_BIN = "/home/cowboy/.cargo/bin/rustc"


def _strip_c_comments(source: str) -> str:
    no_block = re.sub(r"/\*.*?\*/", " ", source, flags=re.DOTALL)
    return re.sub(r"//[^\n]*", " ", no_block)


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


def _make_sample_events(
    *,
    subject_id: str,
    session_id: str,
    controller_version: str,
    week_of_rehab: int,
    knee_scores: list[float],
    arm_scores: list[float],
    task_scores: list[float],
) -> list[dict[str, object]]:
    events: list[dict[str, object]] = []
    t_ms = 0
    for idx, score in enumerate(knee_scores):
        events.append(
            {
                "event_id": f"ev_knee_{idx:02d}",
                "subject_id": subject_id,
                "session_id": session_id,
                "controller_version": controller_version,
                "week_of_rehab": week_of_rehab,
                "event_group": "knee",
                "device_id": "knee_exo_v5",
                "t_start_ms": t_ms,
                "t_end_ms": t_ms + 1000,
                "p_score": score,
                "safety_gate": 1.0,
                "safety_flags": {
                    "joint_safety_violation": False,
                    "stability_intervention": False,
                    "torque_saturated": False,
                    "major_instability": False,
                },
                "components": {"perf_score": score},
                "metrics": {"speed_m_s": 0.78},
            }
        )
        t_ms += 1000
    for idx, score in enumerate(arm_scores):
        events.append(
            {
                "event_id": f"ev_arm_{idx:02d}",
                "subject_id": subject_id,
                "session_id": session_id,
                "controller_version": controller_version,
                "week_of_rehab": week_of_rehab,
                "event_group": "arm",
                "device_id": "arm_rehab_r1",
                "t_start_ms": t_ms,
                "t_end_ms": t_ms + 1200,
                "p_score": score,
                "safety_gate": 1.0,
                "safety_flags": {
                    "joint_safety_violation": False,
                    "stability_intervention": False,
                    "torque_saturated": False,
                    "major_instability": False,
                },
                "components": {"task_score": score},
                "metrics": {"endpoint_error_cm": 1.2},
            }
        )
        t_ms += 1200
    for idx, score in enumerate(task_scores):
        events.append(
            {
                "event_id": f"ev_task_{idx:02d}",
                "subject_id": subject_id,
                "session_id": session_id,
                "controller_version": controller_version,
                "week_of_rehab": week_of_rehab,
                "event_group": "walk_carry_place",
                "device_id": "multi_joint",
                "t_start_ms": t_ms,
                "t_end_ms": t_ms + 11500,
                "p_score": score,
                "safety_gate": 1.0,
                "safety_flags": {
                    "joint_safety_violation": False,
                    "stability_intervention": False,
                    "torque_saturated": False,
                    "major_instability": False,
                },
                "components": {"seg_quality": score},
                "metrics": {"duration_s": 11.5},
            }
        )
        t_ms += 11500
    return events


def test_autocon_zero_heap_static_compile_and_nm_check(tmp_path: Path):
    assert AUTOCON_SRC.is_file()
    source = AUTOCON_SRC.read_text(encoding="utf-8")
    code_only = _strip_c_comments(source)

    for forbidden_fn in ("malloc", "calloc", "realloc", "free"):
        assert not re.search(rf"\b{forbidden_fn}\b", code_only), (
            f"Forbidden heap allocator '{forbidden_fn}' found in {AUTOCON_SRC}"
        )

    compiled = tmp_path / "autocon"
    res = subprocess.run(
        [
            GCC_BIN,
            "-std=c99",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-O2",
            str(AUTOCON_SRC),
            "-lm",
            "-o",
            str(compiled),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    assert res.stderr.strip() == ""
    assert compiled.is_file()

    assert AUTOCON_BIN.is_file(), f"Missing compiled binary: {AUTOCON_BIN}"
    assert os.access(AUTOCON_BIN, os.X_OK), f"Binary not executable: {AUTOCON_BIN}"

    for binary in (compiled, AUTOCON_BIN):
        nm_res = subprocess.run(
            [NM_BIN, "-u", str(binary)],
            check=True,
            capture_output=True,
            text=True,
        )
        undef_symbols = nm_res.stdout.splitlines()
        for sym in ("malloc", "calloc", "realloc", "free"):
            assert not any(
                re.search(rf"\b{sym}(?:@|$)", line) for line in undef_symbols
            ), f"Heap symbol '{sym}' found in nm -u output of {binary}"


def test_cpm_portable_formats_export_verify_and_tamper_rejection(tmp_path: Path):
    knee_scores = [0.62, 0.74, 0.81, 0.88, 0.93]
    arm_scores = [0.55, 0.71, 0.86, 0.91]
    task_scores = [0.68, 0.84, 0.89]
    events = _make_sample_events(
        subject_id="SUBJ07",
        session_id="WEEK3DAY2",
        controller_version="ctrl_v5",
        week_of_rehab=3,
        knee_scores=knee_scores,
        arm_scores=arm_scores,
        task_scores=task_scores,
    )

    session_dir = export_cartridge_session(
        tmp_path,
        subject_id="SUBJ07",
        session_id="WEEK3DAY2",
        controller_version="ctrl_v5",
        week_of_rehab=3,
        events=events,
        created_utc="2026-12-04T20:00:00Z",
    )

    cpm_dir = session_dir / "cpm"
    assert cpm_dir.is_dir()

    knee_p = cpm_dir / "SUBJ07_WEEK3DAY2_KNEE_GAIT.p"
    knee_pbin = cpm_dir / "SUBJ07_WEEK3DAY2_KNEE_GAIT.pbin"
    arm_p = cpm_dir / "SUBJ07_WEEK3DAY2_ARM_REACH.p"
    arm_pbin = cpm_dir / "SUBJ07_WEEK3DAY2_ARM_REACH.pbin"
    task_p = cpm_dir / "SUBJ07_WEEK3DAY2_WALK_CARRY_PLACE.p"
    task_pbin = cpm_dir / "SUBJ07_WEEK3DAY2_WALK_CARRY_PLACE.pbin"
    overall_p = cpm_dir / "SUBJ07_WEEK3DAY2_OVERALL.p"
    overall_pbin = cpm_dir / "SUBJ07_WEEK3DAY2_OVERALL.pbin"
    summary_txt = cpm_dir / "SUBJ07_WEEK3DAY2_SUMMARY.txt"

    for path in (
        knee_p,
        knee_pbin,
        arm_p,
        arm_pbin,
        task_p,
        task_pbin,
        overall_p,
        overall_pbin,
        summary_txt,
    ):
        assert path.is_file(), f"Expected CP/M file missing: {path}"

    # Verify .p text log format
    p_lines = knee_p.read_text(encoding="utf-8").splitlines()
    assert p_lines[0] == "# AUTONOMY_P_LOG v1"
    assert p_lines[1] == "# advisory_only=true clinical_action_authorized=false"
    assert "# subject_id=SUBJ07" in p_lines
    assert "# session_id=WEEK3DAY2" in p_lines
    assert "# p_type=KNEE_GAIT" in p_lines
    assert f"# count={len(knee_scores)}" in p_lines
    parsed_vals = [float(ln) for ln in p_lines if not ln.startswith("#")]
    assert len(parsed_vals) == len(knee_scores)
    for got, exp in zip(parsed_vals, knee_scores):
        assert abs(got - exp) < 1e-12

    # Verify .pbin exact 52 + 8*N little-endian format
    raw_pbin = knee_pbin.read_bytes()
    assert len(raw_pbin) == 52 + 8 * len(knee_scores)
    subj_b, sess_b, ptype_b, count_u32 = struct.unpack("<16s16s16sI", raw_pbin[:52])
    assert subj_b.rstrip(b"\x00").decode("ascii") == "SUBJ07"
    assert sess_b.rstrip(b"\x00").decode("ascii") == "WEEK3DAY2"
    assert ptype_b.rstrip(b"\x00").decode("ascii") == "KNEE_GAIT"
    assert count_u32 == len(knee_scores)
    unpacked = struct.unpack(f"<{count_u32}d", raw_pbin[52:])
    for got, exp in zip(unpacked, knee_scores):
        assert abs(got - exp) < 1e-15

    # Verify _SUMMARY.txt format
    sum_lines = summary_txt.read_text(encoding="utf-8").splitlines()
    assert sum_lines[0] == "# AUTONOMY_SESSION_SUMMARY v1"
    assert sum_lines[1] == "# advisory_only=true clinical_action_authorized=false"
    assert "subject_id: SUBJ07" in sum_lines
    assert "session_id: WEEK3DAY2" in sum_lines
    assert any(ln.startswith("p_type: KNEE_GAIT |") for ln in sum_lines)
    assert any(ln.startswith("p_type: ARM_REACH |") for ln in sum_lines)
    assert any(ln.startswith("p_type: WALK_CARRY_PLACE |") for ln in sum_lines)
    assert any(ln.startswith("p_type: OVERALL |") for ln in sum_lines)

    # Verify SHA256SUMS.cartridge covers all CP/M files and passes verification/import
    manifest_text = (session_dir / "SHA256SUMS.cartridge").read_text(encoding="utf-8")
    for rel in (
        "cpm/SUBJ07_WEEK3DAY2_KNEE_GAIT.p",
        "cpm/SUBJ07_WEEK3DAY2_KNEE_GAIT.pbin",
        "cpm/SUBJ07_WEEK3DAY2_SUMMARY.txt",
        "summary.json",
    ):
        assert rel in manifest_text

    ver_ok = verify_cartridge_session(session_dir)
    assert ver_ok.verified is True
    assert ver_ok.errors == ()
    imported = import_cartridge_session(session_dir, verify=True)
    assert imported.summary["subject_id"] == "SUBJ07"

    # Also test direct export_cpm_formats call
    re_emitted = export_cpm_formats(session_dir, imported.summary, imported.events)
    assert len(re_emitted) == 9

    # Tamper rejection: modify .pbin payload
    orig_pbin = knee_pbin.read_bytes()
    tampered_pbin = orig_pbin[:-1] + bytes([orig_pbin[-1] ^ 0x01])
    knee_pbin.write_bytes(tampered_pbin)
    ver_bad_pbin = verify_cartridge_session(session_dir)
    assert ver_bad_pbin.verified is False
    assert any("SUBJ07_WEEK3DAY2_KNEE_GAIT.pbin" in err for err in ver_bad_pbin.errors)
    with pytest.raises(ValueError):
        import_cartridge_session(session_dir, verify=True)
    knee_pbin.write_bytes(orig_pbin)

    # Tamper rejection: modify .p score line
    orig_p = knee_p.read_text(encoding="utf-8")
    knee_p.write_text(orig_p.replace("0.620000", "0.990000", 1), encoding="utf-8")
    ver_bad_p = verify_cartridge_session(session_dir)
    assert ver_bad_p.verified is False
    assert any("SUBJ07_WEEK3DAY2_KNEE_GAIT.p" in err for err in ver_bad_p.errors)
    knee_p.write_text(orig_p, encoding="utf-8")
    assert verify_cartridge_session(session_dir).verified is True


def test_autocon_cli_summary_hist_trend_and_error_cases(tmp_path: Path):
    # Export 2 longitudinal sessions for SUBJ07
    s1_knee = [0.25, 0.42, 0.55, 0.61, 0.68, 0.72, 0.76, 0.81]
    s1_arm = [0.35, 0.52, 0.66, 0.73]
    s2_knee = [0.58, 0.71, 0.78, 0.84, 0.87, 0.90, 0.92, 0.95]
    s2_arm = [0.64, 0.77, 0.86, 0.91]

    s1_dir = export_cartridge_session(
        tmp_path,
        subject_id="SUBJ07",
        session_id="WK1_CTRL_V4",
        controller_version="ctrl_v4",
        week_of_rehab=1,
        events=_make_sample_events(
            subject_id="SUBJ07",
            session_id="WK1_CTRL_V4",
            controller_version="ctrl_v4",
            week_of_rehab=1,
            knee_scores=s1_knee,
            arm_scores=s1_arm,
            task_scores=[0.60, 0.71],
        ),
    )
    s2_dir = export_cartridge_session(
        tmp_path,
        subject_id="SUBJ07",
        session_id="WK6_CTRL_V5",
        controller_version="ctrl_v5",
        week_of_rehab=6,
        events=_make_sample_events(
            subject_id="SUBJ07",
            session_id="WK6_CTRL_V5",
            controller_version="ctrl_v5",
            week_of_rehab=6,
            knee_scores=s2_knee,
            arm_scores=s2_arm,
            task_scores=[0.82, 0.90],
        ),
    )

    p_file = s2_dir / "cpm" / "SUBJ07_WK6_CTRL_V5_KNEE_GAIT.p"
    pbin_file = s2_dir / "cpm" / "SUBJ07_WK6_CTRL_V5_KNEE_GAIT.pbin"

    expected_mean = sum(s2_knee) / len(s2_knee)
    expected_a050 = normalized_accessible_volume(s2_knee, 0.50)
    expected_a070 = normalized_accessible_volume(s2_knee, 0.70)
    expected_a085 = normalized_accessible_volume(s2_knee, 0.85)
    expected_k_unif = compute_k_phi(s2_knee, "uniform")

    # 1. `autocon summary` on both .p and .pbin
    for target in (p_file, pbin_file):
        res = subprocess.run(
            [str(AUTOCON_BIN), "summary", str(target)],
            check=True,
            capture_output=True,
            text=True,
        )
        out = res.stdout
        assert "=== AUTOCON SUMMARY ===" in out
        assert "advisory_only=true clinical_action_authorized=false" in out
        assert "not a cleared medical device" in out.lower()
        assert "subject_id         : SUBJ07" in out
        assert "session_id         : WK6_CTRL_V5" in out
        assert "p_type             : KNEE_GAIT" in out
        assert f"N                  : {len(s2_knee)}" in out

        def _extract_val(label: str) -> float:
            m = re.search(rf"^{re.escape(label)}\s*:\s*([0-9.]+)", out, flags=re.MULTILINE)
            assert m is not None, f"Missing '{label}' in autocon summary output:\n{out}"
            return float(m.group(1))

        assert abs(_extract_val("mean") - expected_mean) < 1e-5
        assert abs(_extract_val("A_0.50") - expected_a050) < 1e-5
        assert abs(_extract_val("A_0.70") - expected_a070) < 1e-5
        assert abs(_extract_val("A_0.85") - expected_a085) < 1e-5
        assert abs(_extract_val("K_uniform") - expected_k_unif) < 1e-5

    # 2. `autocon hist` on .p and .pbin
    for target in (p_file, pbin_file):
        h_res = subprocess.run(
            [str(AUTOCON_BIN), "hist", str(target)],
            check=True,
            capture_output=True,
            text=True,
        )
        h_out = h_res.stdout
        assert "=== AUTOCON HISTOGRAM ===" in h_out
        assert "advisory_only=true clinical_action_authorized=false" in h_out
        bin_lines = [ln for ln in h_out.splitlines() if ln.startswith("[0.")]
        assert len(bin_lines) == 10
        assert bin_lines[0].startswith("[0.0-0.1)")
        assert bin_lines[9].startswith("[0.9-1.0]")
        bin_counts = [int(ln.split("|")[2].strip().split()[0]) for ln in bin_lines]
        assert sum(bin_counts) == len(s2_knee)

    # 3. `autocon trend` across cartridge tree (OVERALL default and KNEE_GAIT)
    sessions_root = s1_dir.parent
    t_overall = subprocess.run(
        [str(AUTOCON_BIN), "trend", "SUBJ07", str(sessions_root)],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "=== AUTOCON TREND ===" in t_overall.stdout
    assert "advisory_only=true clinical_action_authorized=false" in t_overall.stdout
    assert "WK1_CTRL_V4" in t_overall.stdout
    assert "WK6_CTRL_V5" in t_overall.stdout
    assert "SPARKLINE_MEAN" in t_overall.stdout
    assert "SPARKLINE_K_LATE" in t_overall.stdout
    assert "DELTA_LATEST_FIRST" in t_overall.stdout
    assert t_overall.stdout.index("WK1_CTRL_V4") < t_overall.stdout.index("WK6_CTRL_V5")

    t_knee = subprocess.run(
        [str(AUTOCON_BIN), "trend", "SUBJ07", str(tmp_path), "KNEE_GAIT"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "p_type=KNEE_GAIT sessions=2" in t_knee.stdout

    # 4. Non-zero exit on malformed or missing inputs
    missing = subprocess.run(
        [str(AUTOCON_BIN), "summary", str(tmp_path / "does_not_exist.p")],
        capture_output=True,
        text=True,
    )
    assert missing.returncode != 0

    bad_p = tmp_path / "bad.p"
    bad_p.write_text("# BAD_HEADER v0\n0.5\n", encoding="utf-8")
    bad_p_res = subprocess.run(
        [str(AUTOCON_BIN), "summary", str(bad_p)],
        capture_output=True,
        text=True,
    )
    assert bad_p_res.returncode != 0

    bad_pbin = tmp_path / "truncated.pbin"
    bad_pbin.write_bytes(b"\x00" * 16)
    bad_pbin_res = subprocess.run(
        [str(AUTOCON_BIN), "hist", str(bad_pbin)],
        capture_output=True,
        text=True,
    )
    assert bad_pbin_res.returncode != 0

    bad_trend = subprocess.run(
        [str(AUTOCON_BIN), "trend", "NO_SUCH_SUBJ", str(tmp_path)],
        capture_output=True,
        text=True,
    )
    assert bad_trend.returncode != 0


def test_three_way_arm_phase_and_kphi_callback_parity_under_1e_12(tmp_path: Path):
    c_bin = tmp_path / "gam1_c_test"
    r_parity = tmp_path / "gam1_rust_parity"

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
            str(RUST_SCORER),
            "-o",
            str(r_parity),
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    rng = random.Random(20261205)
    parity_lines: list[str] = []
    expected: list[tuple[str, list[float] | None]] = []

    phase_tokens = [
        ("0", 0),
        ("early", "early"),
        ("1", 1),
        ("middle", "middle"),
        ("mid", "mid"),
        ("2", 2),
        ("late", "late"),
    ]
    for p_tok, p_py in phase_tokens:
        for mode in ("safety_gated", "pure_linear"):
            err_m = rng.uniform(0.002, 0.050)
            err_cm = rng.uniform(0.2, 4.5) if rng.random() < 0.5 else None
            succ = rng.choice([None, 0.0, 0.5, 1.0])
            jerk = rng.uniform(0.7, 1.4) if rng.random() < 0.8 else None
            act_eff = rng.uniform(0.2, 0.85) if rng.random() < 0.7 else None
            u_share = rng.uniform(0.2, 0.85) if rng.random() < 0.6 else None
            comp_s = rng.uniform(0.0, 0.45) if rng.random() < 0.8 else None
            mom = rng.uniform(0.5, 1.3) if rng.random() < 0.8 else None
            jsv = rng.random() < 0.15
            tsat = rng.random() < 0.2
            comf = rng.uniform(0.4, 1.0) if rng.random() < 0.8 else None
            pain = rng.uniform(0.0, 0.85) if rng.random() < 0.8 else None
            stab = rng.random() < 0.15

            ep = ArmTrialEpisode(
                episode_id="arm_p",
                subject="s",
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
            )
            cfg = ArmScoringConfig.from_phase(p_py, safety_mode=mode)  # type: ignore[arg-type]
            bd = score_arm_cycle(ep, cfg)
            parity_lines.append(
                " ".join(
                    [
                        "ARM_PHASE",
                        p_tok,
                        mode,
                        _fmt_req(err_m),
                        _fmt_opt(err_cm),
                        _fmt_opt(succ),
                        _fmt_opt(jerk),
                        _fmt_opt(act_eff),
                        _fmt_opt(u_share),
                        _fmt_opt(comp_s),
                        _fmt_opt(mom),
                        _fmt_bool(jsv),
                        _fmt_bool(tsat),
                        _fmt_opt(comf),
                        _fmt_opt(pain),
                        _fmt_bool(stab),
                    ]
                )
            )
            expected.append(("ARM_PHASE", [bd.p_arm]))

    score_sets = [
        [],
        [0.0, 0.4999, 0.50, 0.5005, 0.55, 0.70, 0.85, 1.0],
        [rng.uniform(0.0, 1.0) for _ in range(35)],
        [rng.uniform(0.50, 0.99) for _ in range(25)],
    ]
    for lens_name in ("uniform", "early", "late", "luxury", "bandpass"):
        for sc in score_sets:
            k_phi = compute_k_phi(sc, lens_name)
            a050 = normalized_accessible_volume(sc, 0.50)
            a070 = normalized_accessible_volume(sc, 0.70)
            a085 = normalized_accessible_volume(sc, 0.85)
            toks = " ".join(_fmt_req(v) for v in sc)
            line = f"KPHI_CALLBACK {lens_name} {len(sc)}" + (f" {toks}" if toks else "")
            parity_lines.append(line)
            expected.append(("KPHI_CALLBACK", [k_phi, a050, a070, a085]))

    parity_lines.extend(
        [
            "ARM_PHASE invalid_phase safety_gated 0.01 none none none none none none none 0 0 none none 0",
            "ARM_PHASE 1 safety_gated nan none none none none none none none 0 0 none none 0",
            "KPHI_CALLBACK luxury 2 0.60 inf",
        ]
    )
    expected.extend([("ERR", None)] * 3)

    stdin_payload = "\n".join(parity_lines) + "\n"
    c_out = subprocess.run(
        [str(c_bin), "--parity"],
        input=stdin_payload,
        check=True,
        capture_output=True,
        text=True,
    )
    r_out = subprocess.run(
        [str(r_parity), "--parity"],
        input=stdin_payload,
        check=True,
        capture_output=True,
        text=True,
    )

    c_lines = [ln.strip() for ln in c_out.stdout.splitlines() if ln.strip()]
    r_lines = [ln.strip() for ln in r_out.stdout.splitlines() if ln.strip()]
    assert len(c_lines) == len(expected)
    assert len(r_lines) == len(expected)

    for idx, ((kind, py_vals), c_ln, r_ln) in enumerate(zip(expected, c_lines, r_lines)):
        if kind == "ERR":
            assert c_ln.startswith("ERR "), f"Line {idx}: C99 did not reject: {c_ln}"
            assert r_ln.startswith("ERR "), f"Line {idx}: Rust did not reject: {r_ln}"
            continue
        assert py_vals is not None
        c_parts = c_ln.split()
        r_parts = r_ln.split()
        assert c_parts[0] == "OK" and r_parts[0] == "OK"
        c_nums = [float(x) for x in c_parts[1:]]
        r_nums = [float(x) for x in r_parts[1:]]

        if kind == "ARM_PHASE":
            assert len(c_nums) == 7 and len(r_nums) == 7
            assert abs(py_vals[0] - c_nums[0]) < 1e-12
            assert abs(py_vals[0] - r_nums[0]) < 1e-12
            for ci in range(7):
                assert abs(c_nums[ci] - r_nums[ci]) < 1e-12
        else:
            assert len(c_nums) == 4 and len(r_nums) == 4
            for ci, py_v in enumerate(py_vals):
                assert abs(py_v - c_nums[ci]) < 1e-12
                assert abs(py_v - r_nums[ci]) < 1e-12
                assert abs(c_nums[ci] - r_nums[ci]) < 1e-12


def test_addendum2_exact_c99_and_rust_symbols_compile_and_match_python(tmp_path: Path):
    # Reference Python computations for exact cross-check
    py_knee = score_gait_cycle_to_p(
        GaitCycleEpisode(
            episode_id="k",
            subject="s",
            session="wk",
            controller_version="v5",
            speed_m_s=0.77,
            target_speed_m_s=0.80,
            step_len_paretic_m=0.52,
            step_len_nonparetic_m=0.55,
            user_effort_proxy=0.50,
            comfort_rating=0.88,
            pain_rating=0.10,
            week_of_rehab=4,
        ),
        RehabScoringConfig.curriculum_for_week(4),
    ).p_exo_gait

    py_ankle = score_ankle_cycle(
        AnkleCycleEpisode(
            episode_id="a",
            subject="s",
            session="wk",
            controller_version="v5",
            mtc_m=0.021,
            push_off_power_ratio=0.92,
            dorsi_phase_error_norm=0.03,
            plantar_phase_error_norm=0.02,
            comfort_rating=0.90,
            week_of_rehab=4,
        ),
        AnkleScoringConfig.curriculum_for_week(4),
    ).p_ankle

    py_arm_mid = score_arm_cycle(
        ArmTrialEpisode(
            episode_id="r",
            subject="s",
            session="wk",
            controller_version="v5",
            endpoint_error_m=0.012,
            task_success=1.0,
            jerk_norm=1.02,
            user_force_share=0.67,
            compensation_score=0.10,
            peak_shoulder_moment_norm=0.85,
            comfort_rating=0.88,
            pain_rating=0.08,
            phase="middle",
        ),
    ).p_arm

    py_task = score_functional_task(
        FunctionalTaskEpisode(
            episode_id="t",
            subject="s",
            session="wk",
            controller_version="v5",
            p_knee=0.88,
            p_ankle=None,
            p_hip=None,
            p_arm=0.82,
            task_success=1.0,
            duration_s=10.5,
            comfort_rating=0.85,
            fatigue_rating=0.15,
            pain_rating=None,
            week_of_rehab=4,
        )
    ).p_task

    scores = [0.20, 0.50, 0.52, 0.70, 0.85, 0.94]
    py_a050 = accessible_volume(scores, 0.50)
    py_a070 = accessible_volume(scores, 0.70)
    py_a085 = accessible_volume(scores, 0.85)
    py_k_luxury = compute_k_phi(scores, "luxury")

    c_driver = tmp_path / "driver.c"
    c_driver.write_text(
        f"""
#include <math.h>
#include <stdio.h>
#include "{C_HEADER}"

int main(void) {{
    KneeGaitCycle k = knee_gait_cycle_default(0.77);
    AnkleGaitCycle a = ankle_gait_cycle_default(0.021);
    ArmReachEpisode r = arm_reach_episode_default(0.012);
    FunctionalTaskEpisode f = functional_task_episode_default();
    AutonomyScore sk, sa, sr, sf;
    double scores[6] = {{0.20, 0.50, 0.52, 0.70, 0.85, 0.94}};
    double taus[3] = {{0.50, 0.70, 0.85}};
    ATauEntry entries[3];
    PhiPrimeFn fn = phi_prime_luxury;
    double klux;

    if (clamp01((double)NAN) != 0.0 || clamp01(1.25) != 1.0) return 1;

    k.target_speed_m_s = 0.80;
    k.step_len_paretic_m = 0.52;
    k.step_len_nonparetic_m = 0.55;
    k.user_effort_proxy = 0.50;
    k.comfort_rating = 0.88;
    k.pain_rating = 0.10;
    k.week_of_rehab = 4;
    sk = score_knee_gait_cycle(&k);

    a.push_off_power_ratio = 0.92;
    a.dorsi_phase_error_norm = 0.03;
    a.plantar_phase_error_norm = 0.02;
    a.comfort_rating = 0.90;
    a.week_of_rehab = 4;
    sa = score_ankle_gait_cycle(&a);

    r.task_success = 1.0;
    r.jerk_norm = 1.02;
    r.user_force_share = 0.67;
    r.compensation_score = 0.10;
    r.peak_shoulder_moment_norm = 0.85;
    r.comfort_rating = 0.88;
    r.pain_rating = 0.08;
    r.phase = 1;
    sr = score_arm_reach(&r);

    f.p_knee = 0.88;
    f.p_arm = 0.82;
    f.task_success = 1.0;
    f.duration_s = 10.5;
    f.comfort_rating = 0.85;
    f.fatigue_rating = 0.15;
    f.week_of_rehab = 4;
    sf = score_functional_task(&f);

    compute_A_tau(scores, 6, taus, 3, entries);
    klux = compute_K_phi(scores, 6, fn);

    printf("%.17g %.17g %.17g %.17g %d %d %d %.17g\\n",
           sk.value, sa.value, sr.value, sf.value,
           entries[0].count, entries[1].count, entries[2].count, klux);
    return 0;
}}
""",
        encoding="utf-8",
    )

    c_driver_bin = tmp_path / "c_driver"
    c_comp = subprocess.run(
        [
            GCC_BIN,
            "-std=c99",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-O2",
            str(C_SCORER),
            str(c_driver),
            "-lm",
            "-o",
            str(c_driver_bin),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    assert c_comp.stderr.strip() == ""
    c_run = subprocess.run([str(c_driver_bin)], check=True, capture_output=True, text=True)
    c_vals = c_run.stdout.strip().split()
    assert len(c_vals) == 8

    rust_driver = tmp_path / "rust_driver.rs"
    rust_driver.write_text(
        f"""
#[allow(dead_code, unused_imports)]
mod gam1_core {{
    include!("{RUST_SCORER}");
}}

use gam1_core::embedded::{{
    clamp01, compute_A_tau, compute_K_phi, phi_prime_luxury,
    score_ankle_gait_cycle, score_arm_reach, score_functional_task, score_knee_gait_cycle,
    ATauEntry, AnkleGaitCycle, ArmReachEpisode, AutonomyScore, FunctionalTaskEpisode,
    KneeGaitCycle, PhiPrimeFn,
}};

fn main() {{
    assert_eq!(clamp01(f64::NAN), 0.0);
    assert_eq!(clamp01(1.25), 1.0);

    let mut k = KneeGaitCycle::new(0.77);
    k.target_speed_m_s = 0.80;
    k.step_len_paretic_m = 0.52;
    k.step_len_nonparetic_m = 0.55;
    k.user_effort_proxy = 0.50;
    k.comfort_rating = 0.88;
    k.pain_rating = 0.10;
    k.week_of_rehab = 4;
    let sk: AutonomyScore = score_knee_gait_cycle(&k);

    let mut a = AnkleGaitCycle::new(0.021);
    a.push_off_power_ratio = 0.92;
    a.dorsi_phase_error_norm = 0.03;
    a.plantar_phase_error_norm = 0.02;
    a.comfort_rating = 0.90;
    a.week_of_rehab = 4;
    let sa: AutonomyScore = score_ankle_gait_cycle(&a);

    let mut r = ArmReachEpisode::new(0.012);
    r.task_success = 1.0;
    r.jerk_norm = 1.02;
    r.user_force_share = 0.67;
    r.compensation_score = 0.10;
    r.peak_shoulder_moment_norm = 0.85;
    r.comfort_rating = 0.88;
    r.pain_rating = 0.08;
    r.phase = 1;
    let sr: AutonomyScore = score_arm_reach(&r);

    let mut f = FunctionalTaskEpisode::default();
    f.p_knee = 0.88;
    f.p_arm = 0.82;
    f.task_success = 1.0;
    f.duration_s = 10.5;
    f.comfort_rating = 0.85;
    f.fatigue_rating = 0.15;
    f.week_of_rehab = 4;
    let sf: AutonomyScore = score_functional_task(&f);

    let scores = [0.20, 0.50, 0.52, 0.70, 0.85, 0.94];
    let taus = [0.50, 0.70, 0.85];
    let entries: Vec<ATauEntry> = compute_A_tau(&scores, &taus);
    let pfn: PhiPrimeFn = phi_prime_luxury;
    let klux = compute_K_phi(&scores, pfn);

    println!(
        "{{:.17}} {{:.17}} {{:.17}} {{:.17}} {{}} {{}} {{}} {{:.17}}",
        sk.value, sa.value, sr.value, sf.value,
        entries[0].count, entries[1].count, entries[2].count, klux
    );
}}
""",
        encoding="utf-8",
    )

    rust_driver_bin = tmp_path / "rust_driver"
    subprocess.run(
        [
            RUSTC_BIN,
            "--edition",
            "2021",
            "-O",
            str(rust_driver),
            "-o",
            str(rust_driver_bin),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    r_run = subprocess.run([str(rust_driver_bin)], check=True, capture_output=True, text=True)
    r_vals = r_run.stdout.strip().split()
    assert len(r_vals) == 8

    for idx, py_val in enumerate((py_knee, py_ankle, py_arm_mid, py_task)):
        assert abs(float(c_vals[idx]) - py_val) < 1e-12
        assert abs(float(r_vals[idx]) - py_val) < 1e-12

    assert int(c_vals[4]) == py_a050 and int(r_vals[4]) == py_a050
    assert int(c_vals[5]) == py_a070 and int(r_vals[5]) == py_a070
    assert int(c_vals[6]) == py_a085 and int(r_vals[6]) == py_a085
    assert abs(float(c_vals[7]) - py_k_luxury) < 1e-12
    assert abs(float(r_vals[7]) - py_k_luxury) < 1e-12
