"""Black-box acceptance tests for enhanced p_arm, p_task (walk_carry_place), and Autonomy Cartridge."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import pytest

from zoe_gam1.arm_robot import (
    ArmScoreBreakdown,
    ArmScoringConfig,
    ArmTrialEpisode,
    score_arm_cycle,
)
from zoe_gam1.cartridge import (
    CartridgeVerificationResult,
    ImportedCartridgeSession,
    build_autonomy_event,
    export_cartridge_session,
    import_cartridge_session,
    list_cartridge_sessions,
    verify_cartridge_session,
)
from zoe_gam1.constitution import assert_constitutional_invariants
from zoe_gam1.functional_task import (
    FunctionalTaskBreakdown,
    FunctionalTaskConfig,
    FunctionalTaskEpisode,
    score_functional_task,
    score_walk_carry_place,
)


def test_enhanced_arm_6channel_weights_and_curricula():
    early = ArmScoringConfig.early_phase()
    assert [
        early.w_task,
        early.w_smoothness,
        early.w_effort_balance,
        early.w_compensation_control,
        early.w_load_safety,
        early.w_comfort_pain,
    ] == pytest.approx([0.25, 0.15, 0.15, 0.15, 0.10, 0.20], abs=1e-12)
    assert early.target_effort == pytest.approx(0.42, abs=1e-12)
    assert abs(early.validate_weights() - 1.0) < 1e-9

    late = ArmScoringConfig.late_phase()
    assert [
        late.w_task,
        late.w_smoothness,
        late.w_effort_balance,
        late.w_compensation_control,
        late.w_load_safety,
        late.w_comfort_pain,
    ] == pytest.approx([0.30, 0.15, 0.20, 0.15, 0.10, 0.10], abs=1e-12)
    assert late.target_effort == pytest.approx(0.58, abs=1e-12)
    assert abs(late.validate_weights() - 1.0) < 1e-9

    assert ArmScoringConfig.curriculum_for_week(3) == early
    assert ArmScoringConfig.curriculum_for_week(4) == late
    assert early.w_endpoint_accuracy == early.w_task
    assert early.w_shoulder_safety == early.w_load_safety


def test_enhanced_arm_scoring_formula_legacy_fallback_and_safety_gates():
    # Full 6-channel scoring exact check (late curriculum)
    ep_full = ArmTrialEpisode(
        episode_id="arm_full_1",
        subject="subj01",
        session="wk5",
        controller_version="ctrl_v5",
        endpoint_error_m=0.010,
        endpoint_error_cm=1.25,
        task_success=True,
        jerk_norm=1.05,
        active_effort_ratio=0.30,
        user_force_share=0.58,  # overrides active_effort_ratio
        compensation_score=0.12,
        peak_shoulder_moment_norm=0.82,
        comfort_rating=0.90,
        pain_rating=0.10,
        week_of_rehab=5,
    )
    cfg_late = ArmScoringConfig.late_phase()
    bd_full = score_arm_cycle(ep_full, cfg_late)
    assert isinstance(bd_full, ArmScoreBreakdown)
    assert bd_full.safety_gate == pytest.approx(1.0, abs=1e-12)

    expected_task = 0.5 * 1.0 + 0.5 * math.exp(-1.25 / 2.5)
    expected_smooth = math.exp(-abs(1.05 - 1.00) / 0.45)
    expected_effort = math.exp(-abs(0.58 - 0.58) / 0.22)
    expected_comp = 1.0 - 0.12
    expected_load = 1.0
    expected_comf = 0.5 * 0.90 + 0.5 * 0.90
    expected_p = (
        0.30 * expected_task
        + 0.15 * expected_smooth
        + 0.20 * expected_effort
        + 0.15 * expected_comp
        + 0.10 * expected_load
        + 0.10 * expected_comf
    )
    assert bd_full.p_arm == pytest.approx(expected_p, abs=1e-12)
    assert set(bd_full.components.keys()) == {
        "task_score",
        "smoothness_score",
        "effort_balance_score",
        "compensation_control_score",
        "load_safety_score",
        "comfort_pain_score",
    }

    # Legacy task_success=None fallback: task_score = exp(-err_cm / sigma_err_cm)
    ep_legacy = ArmTrialEpisode(
        episode_id="arm_legacy",
        subject="subj01",
        session="wk1",
        controller_version="ctrl_v4",
        endpoint_error_m=0.025,
        jerk_norm=1.0,
        active_effort_ratio=0.42,
        peak_shoulder_moment_norm=0.70,
        comfort_rating=0.90,
        pain_rating=0.10,
    )
    bd_legacy = score_arm_cycle(ep_legacy, ArmScoringConfig.early_phase())
    assert bd_legacy.components["task_score"] == pytest.approx(round(math.exp(-1.0), 4), abs=1e-4)
    assert "compensation_control_score" not in bd_legacy.components

    # Safety gates
    ep_unsafe = ArmTrialEpisode(
        episode_id="arm_unsafe",
        subject="subj01",
        session="wk5",
        controller_version="ctrl_v5",
        endpoint_error_m=0.002,
        task_success=True,
        jerk_norm=1.0,
        user_force_share=0.58,
        compensation_score=0.05,
        peak_shoulder_moment_norm=0.75,
        comfort_rating=0.95,
        pain_rating=0.05,
        joint_safety_violation=True,
    )
    bd_unsafe = score_arm_cycle(ep_unsafe, cfg_late)
    assert bd_unsafe.safety_gate == pytest.approx(0.0, abs=1e-12)
    assert bd_unsafe.p_arm == pytest.approx(0.0, abs=1e-12)

    ep_stab = ArmTrialEpisode(
        episode_id="arm_stab",
        subject="subj01",
        session="wk5",
        controller_version="ctrl_v5",
        endpoint_error_m=0.002,
        task_success=True,
        jerk_norm=1.0,
        user_force_share=0.58,
        compensation_score=0.05,
        peak_shoulder_moment_norm=0.75,
        comfort_rating=0.95,
        pain_rating=0.05,
        stability_intervention=True,
    )
    bd_stab = score_arm_cycle(ep_stab, cfg_late)
    assert bd_stab.safety_gate == pytest.approx(0.25, abs=1e-12)
    assert bd_stab.p_arm < 0.30

    ep_sat = ArmTrialEpisode(
        episode_id="arm_sat",
        subject="subj01",
        session="wk5",
        controller_version="ctrl_v5",
        endpoint_error_m=0.002,
        task_success=True,
        torque_saturated=True,
    )
    bd_sat = score_arm_cycle(ep_sat, cfg_late)
    assert bd_sat.safety_gate == pytest.approx(0.80, abs=1e-12)
    assert bd_sat.p_arm <= 0.80 + 1e-12


def test_functional_task_weights_scoring_and_major_instability_gate():
    cfg_default = FunctionalTaskConfig()
    assert [
        cfg_default.w_seg_quality,
        cfg_default.w_task_result,
        cfg_default.w_comfort_fatigue,
    ] == pytest.approx([0.60, 0.25, 0.15], abs=1e-12)
    assert abs(cfg_default.validate_weights() - 1.0) < 1e-9

    cfg_early = FunctionalTaskConfig.curriculum_for_week(2)
    cfg_late = FunctionalTaskConfig.curriculum_for_week(6)
    assert cfg_early.t_ref_s == pytest.approx(14.0, abs=1e-12)
    assert cfg_late.t_ref_s == pytest.approx(11.0, abs=1e-12)

    ep = FunctionalTaskEpisode(
        episode_id="ft_01",
        subject="subj02",
        session="wk5_ctrl_v5",
        controller_version="ctrl_v5",
        task_name="walk_carry_place",
        p_knee=0.86,
        p_ankle=0.82,
        p_hip=None,  # graceful missing hip segment
        p_arm=0.88,
        task_success=True,
        duration_s=13.0,
        comfort_rating=0.90,
        fatigue_rating=0.20,
        pain_rating=0.10,
        week_of_rehab=5,
    )
    bd = score_functional_task(ep, cfg_late)
    assert isinstance(bd, FunctionalTaskBreakdown)
    assert bd.task_name == "walk_carry_place"
    assert bd.safety_gate == pytest.approx(1.0, abs=1e-12)

    seg_q = (0.86 + 0.82 + 0.88) / 3.0
    task_res = 0.5 * 1.0 + 0.5 * math.exp(-(13.0 - 11.0) / 6.0)
    comf_fat = (0.90 + 0.80 + 0.90) / 3.0
    expected = 0.60 * seg_q + 0.25 * task_res + 0.15 * comf_fat
    assert bd.p_task == pytest.approx(expected, abs=1e-12)
    assert bd.score == pytest.approx(expected, abs=1e-12)
    assert score_walk_carry_place(ep, cfg_late).p_task == pytest.approx(expected, abs=1e-12)

    # Major instability multiplies by 0.30 in safety_gated mode, 1.0 in pure_linear
    ep_instab = FunctionalTaskEpisode(
        episode_id="ft_instab",
        subject="subj02",
        session="wk5_ctrl_v5",
        controller_version="ctrl_v5",
        p_knee=0.86,
        p_ankle=0.82,
        p_arm=0.88,
        task_success=True,
        duration_s=13.0,
        comfort_rating=0.90,
        fatigue_rating=0.20,
        pain_rating=0.10,
        major_instability=True,
        week_of_rehab=5,
    )
    bd_gated = score_functional_task(ep_instab, cfg_late)
    assert bd_gated.safety_gate == pytest.approx(0.30, abs=1e-12)
    assert bd_gated.p_task == pytest.approx(expected * 0.30, abs=1e-12)

    bd_linear = score_functional_task(
        ep_instab, FunctionalTaskConfig.late_phase(safety_mode="pure_linear")
    )
    assert bd_linear.safety_gate == pytest.approx(1.0, abs=1e-12)
    assert bd_linear.p_task == pytest.approx(expected, abs=1e-12)

    # All-None segments & comfort/fatigue degrades gracefully to task_result only
    ep_minimal = FunctionalTaskEpisode(
        episode_id="ft_min",
        subject="subj02",
        session="wk1",
        controller_version="ctrl_v4",
        task_success=False,
        duration_s=20.0,
    )
    bd_min = score_functional_task(ep_minimal, cfg_early)
    exp_min = 0.5 * math.exp(-(20.0 - 14.0) / 6.0)
    assert bd_min.p_task == pytest.approx(exp_min, abs=1e-12)


@pytest.mark.parametrize("bad_val", [float("nan"), float("inf"), float("-inf")])
def test_arm_addendum_and_functional_task_reject_nan_inf(bad_val: float):
    with pytest.raises(ValueError):
        score_arm_cycle(
            ArmTrialEpisode(
                episode_id="bad",
                subject="s1",
                session="wk1",
                controller_version="ctrl_v4",
                endpoint_error_m=0.01,
                compensation_score=bad_val,
            )
        )
    with pytest.raises(ValueError):
        score_functional_task(
            FunctionalTaskEpisode(
                episode_id="bad_ft",
                subject="s1",
                session="wk1",
                controller_version="ctrl_v4",
                p_knee=bad_val,
            )
        )
    with pytest.raises(ValueError):
        score_functional_task(
            FunctionalTaskEpisode(
                episode_id="bad_ft2",
                subject="s1",
                session="wk1",
                controller_version="ctrl_v4",
                duration_s=bad_val,
            )
        )


def _sample_cartridge_events(subject_id: str, session_id: str, ctrl: str, week: int, boost: float = 0.0):
    return [
        build_autonomy_event(
            event_id=f"{session_id}_knee_01",
            subject_id=subject_id,
            session_id=session_id,
            controller_version=ctrl,
            week_of_rehab=week,
            event_group="knee",
            device_id="knee_exo_v5",
            t_start_ms=0,
            t_end_ms=1000,
            p_score=min(0.99, 0.62 + boost),
            safety_gate=1.0,
            components={"perf_score": 0.90},
            metrics={"speed_m_s": 0.78},
        ),
        build_autonomy_event(
            event_id=f"{session_id}_ankle_01",
            subject_id=subject_id,
            session_id=session_id,
            controller_version=ctrl,
            week_of_rehab=week,
            event_group="ankle",
            device_id="ankle_exo_a1",
            t_start_ms=1000,
            t_end_ms=2000,
            p_score=min(0.99, 0.58 + boost),
            safety_gate=1.0,
            components={"mtc_score": 0.95},
            metrics={"mtc_m": 0.021},
        ),
        build_autonomy_event(
            event_id=f"{session_id}_arm_01",
            subject_id=subject_id,
            session_id=session_id,
            controller_version=ctrl,
            week_of_rehab=week,
            event_group="arm",
            device_id="arm_rehab_r1",
            t_start_ms=2000,
            t_end_ms=3000,
            p_score=min(0.99, 0.64 + boost),
            safety_gate=1.0,
            components={"task_score": 0.92},
            metrics={"endpoint_error_cm": 1.1},
        ),
        build_autonomy_event(
            event_id=f"{session_id}_wcp_01",
            subject_id=subject_id,
            session_id=session_id,
            controller_version=ctrl,
            week_of_rehab=week,
            event_group="walk_carry_place",
            device_id="multi_joint_task",
            t_start_ms=3000,
            t_end_ms=15000,
            p_score=min(0.99, 0.60 + boost),
            safety_gate=1.0,
            components={"seg_quality": 0.85, "task_result": 0.88},
            metrics={"duration_s": 12.0},
        ),
    ]


def test_cartridge_3layer_export_verify_import_and_longitudinal_profile(tmp_path: Path):
    ev_wk1 = _sample_cartridge_events("subj01", "wk1_ctrl_v4", "ctrl_v4", 1, boost=0.0)
    ev_wk6 = _sample_cartridge_events("subj01", "wk6_ctrl_v5", "ctrl_v5", 6, boost=0.25)

    sess1 = export_cartridge_session(
        tmp_path,
        subject_id="subj01",
        session_id="wk1_ctrl_v4",
        controller_version="ctrl_v4",
        week_of_rehab=1,
        events=ev_wk1,
        created_utc="2026-12-04T20:00:00Z",
    )
    sess2 = export_cartridge_session(
        tmp_path,
        subject_id="subj01",
        session_id="wk6_ctrl_v5",
        controller_version="ctrl_v5",
        week_of_rehab=6,
        events=ev_wk6,
        created_utc="2026-12-04T20:05:00Z",
    )

    assert sess1 == tmp_path / "autonomy_data" / "subjects" / "subj01" / "sessions" / "wk1_ctrl_v4"
    assert (sess1 / "SHA256SUMS.cartridge").is_file()
    assert (sess1 / "summary.json").is_file()
    assert (sess2 / "SHA256SUMS.cartridge").is_file()

    ver2 = verify_cartridge_session(sess2)
    assert isinstance(ver2, CartridgeVerificationResult)
    assert ver2.verified is True
    assert ver2.checked_files >= 5
    assert ver2.errors == ()

    imported = import_cartridge_session(sess2, verify=True)
    assert isinstance(imported, ImportedCartridgeSession)
    assert imported.summary["schema_type"] == "session_summary"
    assert imported.summary["schema_version"] == "1.0.0"
    assert_constitutional_invariants(imported.summary)
    assert set(imported.summary["per_event_group"].keys()) == {"knee", "ankle", "arm", "walk_carry_place"}
    assert "body_wide_vector" in imported.summary
    assert len(imported.events) == 4
    for ev in imported.events:
        assert ev["schema_type"] == "autonomy_event"
        assert_constitutional_invariants(ev)

    prof = imported.subject_profile
    assert prof is not None
    assert prof["schema_type"] == "subject_profile"
    assert_constitutional_invariants(prof)
    assert prof["longitudinal_delta"]["n_sessions"] == 2
    assert prof["longitudinal_delta"]["latest_minus_earliest_mean_p"] > 0.20

    listed = list_cartridge_sessions(tmp_path)
    assert len(listed) == 2
    assert all(item["sha256_verified"] is True for item in listed)


def test_cartridge_tamper_unhashed_traversal_and_constitutional_drift_rejected(tmp_path: Path):
    events = _sample_cartridge_events("subj03", "wk4_ctrl_v5", "ctrl_v5", 4, boost=0.20)
    sess_dir = export_cartridge_session(
        tmp_path,
        subject_id="subj03",
        session_id="wk4_ctrl_v5",
        controller_version="ctrl_v5",
        week_of_rehab=4,
        events=events,
    )

    # 1. File tampering detected via SHA256SUMS.cartridge
    summary_path = sess_dir / "summary.json"
    orig_summary_text = summary_path.read_text(encoding="utf-8")
    tampered_summary = json.loads(orig_summary_text)
    tampered_summary["overall"]["mean_p"] = 0.9999
    summary_path.write_text(json.dumps(tampered_summary, indent=2) + "\n", encoding="utf-8")

    ver_tampered = verify_cartridge_session(sess_dir)
    assert ver_tampered.verified is False
    assert any("SHA-256 mismatch" in e for e in ver_tampered.errors)
    with pytest.raises(ValueError):
        import_cartridge_session(sess_dir, verify=True)

    # Restore valid summary.json
    summary_path.write_text(orig_summary_text, encoding="utf-8")
    assert verify_cartridge_session(sess_dir).verified is True

    # 2. Unhashed extra event JSON detected
    extra_ev = build_autonomy_event(
        event_id="wk4_ctrl_v5_unhashed",
        subject_id="subj03",
        session_id="wk4_ctrl_v5",
        controller_version="ctrl_v5",
        week_of_rehab=4,
        event_group="knee",
        device_id="knee_exo_v5",
        t_start_ms=5000,
        t_end_ms=6000,
        p_score=0.90,
        safety_gate=1.0,
    )
    extra_path = sess_dir / "events" / "wk4_ctrl_v5_unhashed.json"
    extra_path.write_text(json.dumps(extra_ev, indent=2) + "\n", encoding="utf-8")
    ver_extra = verify_cartridge_session(sess_dir)
    assert ver_extra.verified is False
    assert any("not listed in SHA256SUMS.cartridge" in e for e in ver_extra.errors)
    extra_path.unlink()
    assert verify_cartridge_session(sess_dir).verified is True

    # 3. Path traversal in SHA256SUMS.cartridge rejected
    manifest_path = sess_dir / "SHA256SUMS.cartridge"
    orig_manifest = manifest_path.read_text(encoding="utf-8")
    fake_digest = "0" * 64
    manifest_path.write_text(
        orig_manifest + f"{fake_digest}  ../../outside.json\n",
        encoding="utf-8",
    )
    ver_trav = verify_cartridge_session(sess_dir)
    assert ver_trav.verified is False
    assert any("traversal" in e.lower() for e in ver_trav.errors)
    manifest_path.write_text(orig_manifest, encoding="utf-8")

    # 4. Unsafe identifier rejected on export
    with pytest.raises(ValueError):
        export_cartridge_session(
            tmp_path,
            subject_id="../bad",
            session_id="wk1",
            controller_version="ctrl_v4",
            week_of_rehab=1,
            events=events,
        )

    # 5. Constitutional drift rejected even if SHA-256 manifest is re-computed
    drift_doc = json.loads(orig_summary_text)
    drift_doc["constitutional"]["clinical_action_authorized"] = True
    drift_text = json.dumps(drift_doc, indent=2) + "\n"
    summary_path.write_text(drift_text, encoding="utf-8")
    new_hash = hashlib.sha256(drift_text.encode("utf-8")).hexdigest()
    updated_lines = []
    for ln in orig_manifest.splitlines():
        if ln.endswith("  summary.json"):
            updated_lines.append(f"{new_hash}  summary.json")
        else:
            updated_lines.append(ln)
    manifest_path.write_text("\n".join(updated_lines) + "\n", encoding="utf-8")

    ver_drift = verify_cartridge_session(sess_dir)
    assert ver_drift.verified is False
    assert any("constitutional" in e.lower() or "clinical_action_authorized" in e.lower() for e in ver_drift.errors)
    with pytest.raises(ValueError):
        import_cartridge_session(sess_dir, verify=True)
