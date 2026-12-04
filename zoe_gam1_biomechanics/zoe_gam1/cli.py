"""Command-line interface for Zoe Swellmark GAM-1 Multi-Device Biomechanics Autonomy Monitor.

Computational biomechanics and assistive-robotics research instrumentation only
(not a cleared medical device, clinical diagnosis, or patient treatment recommendation).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile
from typing import Sequence

from .accessible_volume import (
    compute_k_phi,
    exact_staircase_integral,
    exact_stieltjes_k_phi,
    verify_lens_normalization,
)
from .ankle_exo import AnkleCycleEpisode, AnkleScoringConfig, score_ankle_cycle
from .arm_robot import ArmScoringConfig, ArmTrialEpisode, score_arm_cycle
from .cartridge import (
    build_autonomy_event,
    export_cartridge_session,
    import_cartridge_session,
    list_cartridge_sessions,
    verify_cartridge_session,
)
from .constitution import CONSTITUTIONAL_FRAMING, assert_constitutional_invariants
from .functional_task import (
    FunctionalTaskConfig,
    FunctionalTaskEpisode,
    score_functional_task,
)
from .gemz_desk import build_gemz_desk_plate, render_gemz_desk_svg
from .hip_exo import HipCycleEpisode, HipScoringConfig, score_hip_cycle
from .knee_exo import GaitCycleEpisode, RehabScoringConfig, score_gait_cycle_to_p
from .safety_alerts import ALERT_CODE_ADVISORY_PAUSE_REVIEW, evaluate_session_safety_drift
from .telemetry_hub import (
    DEVICE_ID_BY_MODALITY,
    export_demo_cartridge_tree,
    load_device_profile,
    render_one_page_report_html,
    render_one_page_report_markdown,
    run_full_benchmark_bundle,
    run_telemetry_pipeline,
)


def cmd_verify_all(seed: int = 2026) -> int:
    """Runs deterministic mathematical, constitutional, safety-gate, and pipeline checks."""
    assert_constitutional_invariants(CONSTITUTIONAL_FRAMING.to_dict())

    # 1. Lens normalization & Stieltjes equivalence (< 1e-12)
    sample_scores = [0.22, 0.48, 0.63, 0.77, 0.89, 0.94]
    for lens_name in ("uniform", "early", "late", "luxury", "bandpass"):
        diag = verify_lens_normalization(lens_name, tol=1e-12)
        k_direct = compute_k_phi(sample_scores, lens_name)
        k_stieltjes = exact_stieltjes_k_phi(sample_scores, lens_name)
        if abs(k_direct - k_stieltjes) >= 1e-12:
            raise AssertionError(f"Stieltjes mismatch for {lens_name}: {k_direct} vs {k_stieltjes}")
        print(
            f"[OK] lens={lens_name:<8} phi_0={diag.get('phi_0', 0.0):.1e} "
            f"stieltjes_diff={abs(k_direct - k_stieltjes):.2e}"
        )

    # 2. Layer-cake identity (< 1e-12)
    mean_s = sum(sample_scores) / len(sample_scores)
    lc = exact_staircase_integral(sample_scores)
    if abs(lc - mean_s) >= 1e-12:
        raise AssertionError(f"Layer-cake identity failed: {lc} vs {mean_s}")
    print(f"[OK] layer_cake_diff={abs(lc - mean_s):.2e}")

    # 3. 4-device + functional task weight sums, safety gates, MTC <= 0 => 0, missing-sensor fallback
    for cfg in (
        RehabScoringConfig.curriculum_for_week(1),
        RehabScoringConfig.curriculum_for_week(4),
        RehabScoringConfig.curriculum_for_week(6),
        AnkleScoringConfig.early_phase(),
        AnkleScoringConfig.late_phase(),
        HipScoringConfig.early_phase(),
        HipScoringConfig.late_phase(),
        ArmScoringConfig.early_phase(),
        ArmScoringConfig.late_phase(),
        FunctionalTaskConfig.early_phase(),
        FunctionalTaskConfig.late_phase(),
    ):
        w_sum = cfg.validate_weights()
        if abs(w_sum - 1.0) >= 1e-9:
            raise AssertionError(f"Weight sum != 1.0: {w_sum}")

    knee_unsafe = score_gait_cycle_to_p(
        GaitCycleEpisode(
            episode_id="cli_knee_unsafe",
            subject="subj01",
            session="verify",
            controller_version="ctrl_v5",
            speed_m_s=0.80,
            stability_intervention=True,
        )
    )
    assert knee_unsafe.p_exo_gait < 0.50

    ankle_mtc_zero = score_ankle_cycle(
        AnkleCycleEpisode(
            episode_id="cli_ankle_mtc0",
            subject="subj01",
            session="verify",
            controller_version="ctrl_v5",
            mtc_m=0.0,
            push_off_power_ratio=1.0,
            comfort_rating=0.95,
            pain_rating=0.0,
        )
    )
    assert ankle_mtc_zero.p_ankle == 0.0

    hip_sparse = score_hip_cycle(
        HipCycleEpisode(
            episode_id="cli_hip_sparse",
            subject="subj01",
            session="verify",
            controller_version="ctrl_v5",
        )
    )
    assert hip_sparse.p_hip == 0.0

    arm_sat = score_arm_cycle(
        ArmTrialEpisode(
            episode_id="cli_arm_sat",
            subject="subj01",
            session="verify",
            controller_version="ctrl_v5",
            endpoint_error_m=0.005,
            jerk_norm=1.0,
            active_effort_ratio=0.45,
            torque_saturated=True,
            comfort_rating=0.95,
            pain_rating=0.0,
            task_success=True,
            compensation_score=0.05,
        )
    )
    assert arm_sat.p_arm < 0.85

    task_instab = score_functional_task(
        FunctionalTaskEpisode(
            episode_id="cli_task_instab",
            subject="subj01",
            session="verify",
            controller_version="ctrl_v5",
            p_knee=0.92,
            p_ankle=0.90,
            p_hip=0.91,
            p_arm=0.93,
            task_success=True,
            duration_s=11.0,
            comfort_rating=0.90,
            fatigue_rating=0.15,
            pain_rating=0.05,
            major_instability=True,
        )
    )
    assert task_instab.safety_gate == 0.30
    assert task_instab.p_task < 0.35

    # 4. Device JSON profiles & deterministic telemetry pipeline
    for mod, dev_id in DEVICE_ID_BY_MODALITY.items():
        load_device_profile(dev_id)
        r1 = run_telemetry_pipeline(modality=mod, seed=seed)
        r2 = run_telemetry_pipeline(modality=mod, seed=seed)
        if r1.scores != r2.scores:
            raise AssertionError(f"Non-deterministic telemetry pipeline for {mod}")
        print(
            f"[OK] device={dev_id:<14} cycles={r1.summary.n_cycles} "
            f"mean_p={r1.summary.mean_p:.3f} k_late={r1.summary.k_phi_late:.3f}"
        )

    # 5. Offline Autonomy Cartridge export/verify/tamper-reject self-check
    with tempfile.TemporaryDirectory(prefix="gam1_verify_cart_") as tmp_str:
        tmp_root = Path(tmp_str)
        ev = build_autonomy_event(
            event_id="verify_ev_01",
            subject_id="subj01",
            session_id="wk4_ctrl_v5",
            controller_version="ctrl_v5",
            week_of_rehab=4,
            event_group="walk_carry_place",
            device_id="gam1_multi_joint",
            t_start_ms=0,
            t_end_ms=11000,
            p_score=0.91,
            safety_gate=1.0,
        )
        sess_dir = export_cartridge_session(
            cartridge_root=tmp_root,
            subject_id="subj01",
            session_id="wk4_ctrl_v5",
            controller_version="ctrl_v5",
            week_of_rehab=4,
            events=[ev],
            created_utc="2026-12-04T00:00:00Z",
        )
        ver_ok = verify_cartridge_session(sess_dir)
        assert ver_ok.verified is True
        imp = import_cartridge_session(sess_dir, verify=True)
        assert len(imp.events) == 1

        # Tamper summary.json and confirm rejection
        summary_file = sess_dir / "summary.json"
        summary_file.write_text(
            summary_file.read_text(encoding="utf-8") + " ",
            encoding="utf-8",
        )
        ver_bad = verify_cartridge_session(sess_dir)
        assert ver_bad.verified is False
        print("[OK] cartridge export/verify/tamper-reject verified")

    # 6. GEMZ desk plate + A_tau(p) safety drift advisory check
    drift_rep = evaluate_session_safety_drift(
        [0.85, 0.84, 0.83, 0.82, 0.81, 0.42, 0.41, 0.39, 0.40, 0.38],
        subject_id="subj01",
        session_id="verify_drift",
        device="knee",
    )
    assert drift_rep.status == ALERT_CODE_ADVISORY_PAUSE_REVIEW
    assert drift_rep.advisory_only is True
    assert drift_rep.clinical_action_authorized is False
    plate = build_gemz_desk_plate(safety_report=drift_rep)
    svg_text = render_gemz_desk_svg(plate)
    assert "ADVISORY_PAUSE_REVIEW" in svg_text
    print("[OK] gemz_desk & safety_alerts advisory checks verified")

    print("[PASS] All M1-M9 verification gates passed.")
    return 0


def _sync_forms_directories(root_dir: Path, dashboard_dir: Path, port_dir: Path) -> int:
    """Copy forms/ files byte-for-byte into dashboard/forms/ and port_bundle/forms/."""
    forms_src = root_dir / "forms"
    if not forms_src.is_dir():
        return 0
    synced = 0
    for target_parent in (dashboard_dir, port_dir):
        target_forms = target_parent / "forms"
        target_forms.mkdir(parents=True, exist_ok=True)
        src_names = {p.name for p in forms_src.iterdir() if p.is_file()}
        for existing in target_forms.iterdir():
            if existing.is_file() and existing.name not in src_names:
                existing.unlink()
        for src_file in sorted(forms_src.iterdir()):
            if src_file.is_file():
                shutil.copyfile(src_file, target_forms / src_file.name)
                synced += 1
    return synced // 2


def cmd_export_bundle(root_dir: Path, seed: int = 2026) -> int:
    """Exports frozen `window.ZOE_GAM1_BUNDLE`, synced forms, and one-page MD/HTML sample reports."""
    bundle = run_full_benchmark_bundle(seed=seed)
    payload_json = json.dumps(bundle, indent=2)
    data_js = (
        "// Generated deterministically by zoe_gam1.cli export-bundle\n"
        "// Computational biomechanics and assistive-robotics research instrumentation only.\n"
        f"window.ZOE_GAM1_BUNDLE = {payload_json};\n"
    )

    dashboard_dir = root_dir / "dashboard"
    port_dir = root_dir / "port_bundle"
    dashboard_dir.mkdir(parents=True, exist_ok=True)
    port_dir.mkdir(parents=True, exist_ok=True)

    (dashboard_dir / "data.js").write_text(data_js, encoding="utf-8")
    (port_dir / "data.js").write_text(data_js, encoding="utf-8")
    (port_dir / "report_sample.md").write_text(
        render_one_page_report_markdown(bundle), encoding="utf-8"
    )
    (port_dir / "report_sample.html").write_text(
        render_one_page_report_html(bundle), encoding="utf-8"
    )
    synced_forms = _sync_forms_directories(root_dir, dashboard_dir, port_dir)

    print(
        f"[OK] Exported data.js ({len(bundle['session_summaries'])} sessions), "
        f"synced {synced_forms} forms, report_sample.md, and report_sample.html"
    )
    return 0


def cmd_export_cartridge(root_dir: Path, seed: int = 2026, n_cycles: int = 10) -> int:
    """Exports offline 3-layer Autonomy Cartridge under `<root>/autonomy_data`."""
    dirs = export_demo_cartridge_tree(
        cartridge_root=root_dir,
        seed=seed,
        n_cycles=n_cycles,
    )
    print(f"[OK] Exported {len(dirs)} Autonomy Cartridge sessions under {root_dir / 'autonomy_data'}")
    return 0


def cmd_verify_cartridge(root_dir: Path, session_dir: Path | None = None) -> int:
    """Verifies SHA256SUMS.cartridge and constitutional invariants on cartridge sessions."""
    if session_dir is not None:
        res = verify_cartridge_session(session_dir)
        if not res.verified:
            print(f"[FAIL] {session_dir}: {'; '.join(res.errors)}", file=sys.stderr)
            return 1
        print(
            f"[OK] verified {res.subject_id}/{res.session_id} "
            f"({res.checked_files} files checked)"
        )
        return 0

    sessions = list_cartridge_sessions(root_dir)
    if not sessions:
        print(f"[FAIL] No Autonomy Cartridge sessions found under {root_dir}", file=sys.stderr)
        return 1

    failed = 0
    for item in sessions:
        if item["sha256_verified"]:
            print(
                f"[OK] {item['subject_id']}/{item['session_id']} "
                f"({item['checked_files']} files verified)"
            )
        else:
            failed += 1
            print(
                f"[FAIL] {item['subject_id']}/{item['session_id']}: {'; '.join(item['errors'])}",
                file=sys.stderr,
            )
    if failed:
        return 1
    print(f"[PASS] All {len(sessions)} Autonomy Cartridge sessions verified.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    default_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        prog="zoe_gam1.cli",
        description=(
            "Zoe Swellmark GAM-1 Biomechanics Autonomy Monitor CLI "
            "(computational research instrumentation only)."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_verify = sub.add_parser("verify-all", help="Run mathematical, safety-gate, and pipeline checks.")
    p_verify.add_argument("--seed", type=int, default=2026, help="Deterministic seed (default: 2026)")

    p_export = sub.add_parser("export-bundle", help="Export dashboard/port_bundle data.js and sample reports.")
    p_export.add_argument("--seed", type=int, default=2026, help="Deterministic seed (default: 2026)")
    p_export.add_argument(
        "--root",
        type=Path,
        default=default_root,
        help="Repository root path containing dashboard/ and port_bundle/",
    )

    p_ecart = sub.add_parser("export-cartridge", help="Export offline 3-layer Autonomy Cartridge under <root>/autonomy_data.")
    p_ecart.add_argument("--seed", type=int, default=2026, help="Deterministic seed (default: 2026)")
    p_ecart.add_argument("--n-cycles", type=int, default=10, help="Cycles per device session (default: 10)")
    p_ecart.add_argument(
        "--root",
        type=Path,
        default=default_root,
        help="Cartridge root path (writes under <root>/autonomy_data unless path ends with autonomy_data)",
    )

    p_vcart = sub.add_parser("verify-cartridge", help="Verify offline Autonomy Cartridge SHA256SUMS and invariants.")
    p_vcart.add_argument(
        "--root",
        type=Path,
        default=default_root,
        help="Cartridge root path containing autonomy_data/",
    )
    p_vcart.add_argument(
        "--session-dir",
        type=Path,
        default=None,
        help="Optional single session directory to verify",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.command == "verify-all":
        return cmd_verify_all(seed=args.seed)
    if args.command == "export-bundle":
        return cmd_export_bundle(root_dir=args.root, seed=args.seed)
    if args.command == "export-cartridge":
        return cmd_export_cartridge(root_dir=args.root, seed=args.seed, n_cycles=args.n_cycles)
    if args.command == "verify-cartridge":
        return cmd_verify_cartridge(root_dir=args.root, session_dir=args.session_dir)
    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
