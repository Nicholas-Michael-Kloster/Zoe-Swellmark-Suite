"""Black-box acceptance tests for the 4 device scorers and read-only reference parity."""

from __future__ import annotations

from dataclasses import fields
import importlib.util
from pathlib import Path
import sys
import pytest

from zoe_gam1.ankle_exo import (
    AnkleCycleEpisode,
    AnkleScoreBreakdown,
    AnkleScoringConfig,
    score_ankle_cycle,
)
from zoe_gam1.arm_robot import (
    ArmScoreBreakdown,
    ArmScoringConfig,
    ArmTrialEpisode,
    score_arm_cycle,
    score_arm_trial,
)
from zoe_gam1.hip_exo import (
    HipCycleEpisode,
    HipScoreBreakdown,
    HipScoringConfig,
    score_hip_cycle,
)
from zoe_gam1.knee_exo import (
    CycleScoreBreakdown,
    GaitCycleEpisode,
    RehabScoringConfig,
    compute_step_symmetry,
    score_gait_cycle_to_p,
    score_knee_cycle,
)

REFERENCE_KNEE_PATH = Path("/home/cowboy/Downloads/exo_rehab_accessible_volume.py")


def _load_reference_module():
    spec = importlib.util.spec_from_file_location("ref_exo_rehab", REFERENCE_KNEE_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["ref_exo_rehab"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_weight_normalization_across_all_devices_and_curricula():
    # Knee
    for cfg in (
        RehabScoringConfig(),
        RehabScoringConfig.standard_post_stroke_level_walk(),
        RehabScoringConfig.curriculum_for_week(1),
        RehabScoringConfig.curriculum_for_week(2),
        RehabScoringConfig.curriculum_for_week(3),
        RehabScoringConfig.curriculum_for_week(6),
    ):
        total = cfg.validate_weights()
        assert abs(total - 1.0) < 1e-9

    # Ankle (explicit exact 7 weights in early phase)
    early_ankle = AnkleScoringConfig.early_phase()
    early_weights = [
        early_ankle.w_mtc,
        early_ankle.w_push_off,
        early_ankle.w_timing,
        early_ankle.w_load_safety,
        early_ankle.w_symmetry,
        early_ankle.w_effort,
        early_ankle.w_comfort_pain,
    ]
    assert early_weights == pytest.approx([0.20, 0.15, 0.15, 0.10, 0.15, 0.10, 0.15], abs=1e-12)
    for cfg in (
        AnkleScoringConfig(),
        early_ankle,
        AnkleScoringConfig.late_phase(),
        AnkleScoringConfig.curriculum_for_week(1),
        AnkleScoringConfig.curriculum_for_week(3),
        AnkleScoringConfig.curriculum_for_week(4),
        AnkleScoringConfig.curriculum_for_week(6),
    ):
        total = cfg.validate_weights()
        assert abs(total - 1.0) < 1e-9

    # Hip
    for cfg in (
        HipScoringConfig(),
        HipScoringConfig.early_phase(),
        HipScoringConfig.late_phase(),
        HipScoringConfig.curriculum_for_week(2),
        HipScoringConfig.curriculum_for_week(5),
    ):
        total = cfg.validate_weights()
        assert abs(total - 1.0) < 1e-9

    # Arm
    for cfg in (
        ArmScoringConfig(),
        ArmScoringConfig.early_phase(),
        ArmScoringConfig.late_phase(),
        ArmScoringConfig.curriculum_for_week(1),
        ArmScoringConfig.curriculum_for_week(6),
    ):
        total = cfg.validate_weights()
        assert abs(total - 1.0) < 1e-9


def test_ankle_hard_mtc_zero_rule():
    for bad_mtc in (0.0, -0.005):
        ep = AnkleCycleEpisode(
            episode_id="ank_zero",
            subject="subj01",
            session="wk1",
            controller_version="ctrl_v5",
            mtc_m=bad_mtc,
            push_off_power_ratio=0.98,
            dorsi_phase_error_norm=0.01,
            plantar_phase_error_norm=0.01,
            peak_ankle_moment_norm=0.75,
            step_len_paretic_m=0.50,
            step_len_nonparetic_m=0.50,
            user_effort_proxy=0.45,
            comfort_rating=0.95,
            pain_rating=0.02,
        )
        gated = score_ankle_cycle(ep, AnkleScoringConfig.early_phase(safety_mode="safety_gated"))
        assert isinstance(gated, AnkleScoreBreakdown)
        assert gated.components["mtc_score"] == 0.0
        assert gated.safety_gate == 0.0
        assert gated.p_ankle == 0.0
        assert gated.score == 0.0

        linear = score_ankle_cycle(ep, AnkleScoringConfig.early_phase(safety_mode="pure_linear"))
        assert linear.components["mtc_score"] == 0.0
        assert linear.safety_gate == 1.0
        assert linear.p_ankle > 0.50


def test_ankle_mtc_monotonic_up_to_safe_threshold():
    def _eval(mtc: float) -> float:
        ep = AnkleCycleEpisode(
            episode_id=f"ank_{mtc}",
            subject="subj01",
            session="wk1",
            controller_version="ctrl_v5",
            mtc_m=mtc,
        )
        return score_ankle_cycle(ep).components["mtc_score"]

    s_low = _eval(0.005)
    s_mid = _eval(0.012)
    s_safe = _eval(0.018)
    s_high = _eval(0.028)
    assert 0.0 < s_low < s_mid < s_safe == 1.0
    assert s_high == 1.0


def _ideal_knee(**overrides) -> GaitCycleEpisode:
    kwargs = dict(
        episode_id="knee_ideal",
        subject="subj01",
        session="wk4",
        controller_version="ctrl_v5",
        speed_m_s=0.80,
        target_speed_m_s=0.80,
        step_len_paretic_m=0.50,
        step_len_nonparetic_m=0.50,
        peak_knee_moment_norm=0.80,
        user_effort_proxy=0.50,
        phase_error_norm=0.01,
        comfort_rating=0.95,
        pain_rating=0.05,
    )
    kwargs.update(overrides)
    return GaitCycleEpisode(**kwargs)


def _ideal_ankle(**overrides) -> AnkleCycleEpisode:
    kwargs = dict(
        episode_id="ankle_ideal",
        subject="subj01",
        session="wk4",
        controller_version="ctrl_v5",
        mtc_m=0.022,
        push_off_power_ratio=0.95,
        dorsi_phase_error_norm=0.01,
        plantar_phase_error_norm=0.01,
        peak_ankle_moment_norm=0.80,
        step_len_paretic_m=0.50,
        step_len_nonparetic_m=0.50,
        user_effort_proxy=0.45,
        comfort_rating=0.95,
        pain_rating=0.05,
    )
    kwargs.update(overrides)
    return AnkleCycleEpisode(**kwargs)


def _ideal_hip(**overrides) -> HipCycleEpisode:
    kwargs = dict(
        episode_id="hip_ideal",
        subject="subj01",
        session="wk4",
        controller_version="ctrl_v5",
        hip_flexion_deg=32.0,
        target_hip_flexion_deg=32.0,
        step_height_m=0.12,
        target_step_height_m=0.12,
        peak_hip_moment_norm=0.80,
        pelvic_symmetry_index=0.96,
        user_effort_proxy=0.45,
        comfort_rating=0.95,
        pain_rating=0.05,
    )
    kwargs.update(overrides)
    return HipCycleEpisode(**kwargs)


def _ideal_arm(**overrides) -> ArmTrialEpisode:
    kwargs = dict(
        episode_id="arm_ideal",
        subject="subj01",
        session="wk4",
        controller_version="ctrl_v5",
        endpoint_error_m=0.002,
        jerk_norm=1.00,
        active_effort_ratio=0.42,
        peak_shoulder_moment_norm=0.75,
        comfort_rating=0.95,
        pain_rating=0.05,
    )
    kwargs.update(overrides)
    return ArmTrialEpisode(**kwargs)


@pytest.mark.parametrize(
    "builder,scorer,config_cls",
    [
        (_ideal_knee, score_gait_cycle_to_p, RehabScoringConfig),
        (_ideal_ankle, score_ankle_cycle, AnkleScoringConfig),
        (_ideal_hip, score_hip_cycle, HipScoringConfig),
        (_ideal_arm, score_arm_cycle, ArmScoringConfig),
    ],
)
def test_safety_gated_non_compensatory_invariants_all_devices(builder, scorer, config_cls):
    gated_cfg = config_cls(safety_mode="safety_gated")
    linear_cfg = config_cls(safety_mode="pure_linear")

    # Baseline ideal passes luxury bar
    base = scorer(builder(), gated_cfg)
    assert base.score > 0.85
    assert base.safety_gate == pytest.approx(1.0)
    assert base.episode_id

    # 1. Joint safety violation -> non-compensatory < 0.50 in safety_gated
    jsv = scorer(builder(joint_safety_violation=True), gated_cfg)
    assert jsv.safety_gate <= 0.25 + 1e-12
    assert jsv.score < 0.50

    # 2. Stability intervention -> non-compensatory < 0.50 in safety_gated
    stab = scorer(builder(stability_intervention=True), gated_cfg)
    assert stab.safety_gate <= 0.25 + 1e-12
    assert stab.score < 0.50
    stab_lin = scorer(builder(stability_intervention=True), linear_cfg)
    assert stab_lin.safety_gate == pytest.approx(1.0)
    assert stab_lin.score > stab.score

    # 3. Torque saturation -> safety_gate <= 0.80, never passes luxury bar 0.85
    tsat = scorer(builder(torque_saturated=True), gated_cfg)
    assert tsat.safety_gate <= 0.80 + 1e-12
    assert tsat.score < 0.85

    # 4. High pain rating (> 0.60) -> safety_gate drops sharply
    pain = scorer(builder(pain_rating=0.85), gated_cfg)
    assert pain.safety_gate <= ((1.0 - 0.85) / 0.40) + 1e-12
    assert pain.score < 0.50

    # 5. Overload moment -> load_safety_score < 0.50 triggers safety_gate penalty
    if builder is _ideal_knee:
        ov_ep = builder(peak_knee_moment_norm=1.35)
    elif builder is _ideal_ankle:
        ov_ep = builder(peak_ankle_moment_norm=1.35)
    elif builder is _ideal_hip:
        ov_ep = builder(peak_hip_moment_norm=1.35)
    else:
        ov_ep = builder(peak_shoulder_moment_norm=1.35)
    ov = scorer(ov_ep, gated_cfg)
    assert ov.safety_gate < 1.0
    assert ov.score < base.score


def test_graceful_degradation_missing_channels_and_hip_all_none():
    # Hip all-None returns 0.0 cleanly without ZeroDivisionError
    hip_empty = HipCycleEpisode(
        episode_id="hip_none",
        subject="subj01",
        session="wk1",
        controller_version="ctrl_v4",
    )
    hip_res = score_hip_cycle(hip_empty)
    assert isinstance(hip_res, HipScoreBreakdown)
    assert hip_res.p_hip == 0.0
    assert hip_res.score == 0.0

    # Partial Hip channels
    hip_flex_only = HipCycleEpisode(
        episode_id="hip_flex",
        subject="subj01",
        session="wk1",
        controller_version="ctrl_v4",
        hip_flexion_deg=31.0,
        pelvic_obliquity_deg=1.0,
    )
    res_flex = score_hip_cycle(hip_flex_only)
    assert 0.70 < res_flex.p_hip <= 1.0

    # Sparse Knee, Ankle, Arm with optional channels None
    knee_sparse = score_knee_cycle(
        GaitCycleEpisode(
            episode_id="k_sparse",
            subject="s1",
            session="wk1",
            controller_version="ctrl_v5",
            speed_m_s=0.79,
            target_speed_m_s=0.80,
        )
    )
    assert isinstance(knee_sparse, CycleScoreBreakdown)
    assert 0.85 < knee_sparse.p_exo_gait <= 1.0

    ankle_sparse = score_ankle_cycle(
        AnkleCycleEpisode(
            episode_id="a_sparse",
            subject="s1",
            session="wk1",
            controller_version="ctrl_v5",
            mtc_m=0.020,
        )
    )
    assert ankle_sparse.p_ankle == pytest.approx(1.0)

    arm_sparse = score_arm_trial(
        ArmTrialEpisode(
            episode_id="arm_sparse",
            subject="s1",
            session="wk1",
            controller_version="ctrl_v5",
            endpoint_error_m=0.005,
        )
    )
    assert isinstance(arm_sparse, ArmScoreBreakdown)
    assert 0.75 < arm_sparse.p_arm <= 1.0

    # Torque saturated with missing timing channel still gated <= 0.80
    knee_tsat_sparse = score_knee_cycle(
        GaitCycleEpisode(
            episode_id="k_tsat",
            subject="s1",
            session="wk1",
            controller_version="ctrl_v5",
            speed_m_s=0.80,
            target_speed_m_s=0.80,
            torque_saturated=True,
        )
    )
    assert knee_tsat_sparse.p_exo_gait <= 0.80 + 1e-12


@pytest.mark.parametrize("bad_val", [float("nan"), float("inf"), float("-inf")])
def test_nan_inf_rejected_in_device_scorers(bad_val: float):
    with pytest.raises(ValueError):
        score_gait_cycle_to_p(_ideal_knee(speed_m_s=bad_val))
    with pytest.raises(ValueError):
        score_gait_cycle_to_p(_ideal_knee(pain_rating=bad_val))
    with pytest.raises(ValueError):
        score_ankle_cycle(_ideal_ankle(mtc_m=bad_val))
    with pytest.raises(ValueError):
        score_ankle_cycle(_ideal_ankle(push_off_power_ratio=bad_val))
    with pytest.raises(ValueError):
        score_hip_cycle(_ideal_hip(hip_flexion_deg=bad_val))
    with pytest.raises(ValueError):
        score_arm_cycle(_ideal_arm(endpoint_error_m=bad_val))
    with pytest.raises(ValueError):
        score_arm_cycle(_ideal_arm(jerk_norm=bad_val))


def test_differential_parity_with_reference_knee_exo():
    ref = _load_reference_module()

    # Exact field-name & non-clinical environment parity for GaitCycleEpisode
    ref_fields = [(f.name, f.default) for f in fields(ref.GaitCycleEpisode)]
    new_fields = [(f.name, f.default) for f in fields(GaitCycleEpisode)]
    assert [name for name, _ in new_fields] == [name for name, _ in ref_fields]
    new_defaults = dict(new_fields)
    ref_defaults = dict(ref_fields)
    assert new_defaults["environment"] == "research_lab"
    assert ref_defaults["environment"] == "clinic"
    for name, _ in ref_fields:
        if name != "environment":
            assert new_defaults[name] == ref_defaults[name]

    # Step symmetry parity
    assert compute_step_symmetry(0.45, 0.50) == pytest.approx(
        ref.compute_step_symmetry(0.45, 0.50), abs=1e-12
    )
    assert compute_step_symmetry(None, 0.50) is None

    # Differential scoring across non-torque-saturated episodes and curricula
    ref_cohort = ref._build_demo_cohort()
    for week in (1, 3, 6):
        cfg_new = RehabScoringConfig.curriculum_for_week(week)
        cfg_ref = ref.RehabScoringConfig.curriculum_for_week(week)
        for rep in ref_cohort:
            if rep.torque_saturated:
                continue
            ep_new = GaitCycleEpisode(
                episode_id=rep.episode_id,
                subject=rep.subject,
                session=rep.session,
                controller_version=rep.controller_version,
                speed_m_s=rep.speed_m_s,
                target_speed_m_s=rep.target_speed_m_s,
                step_len_paretic_m=rep.step_len_paretic_m,
                step_len_nonparetic_m=rep.step_len_nonparetic_m,
                symmetry_index_override=rep.symmetry_index_override,
                peak_knee_moment_norm=rep.peak_knee_moment_norm,
                joint_safety_violation=rep.joint_safety_violation,
                user_effort_proxy=rep.user_effort_proxy,
                phase_error_norm=rep.phase_error_norm,
                torque_saturated=rep.torque_saturated,
                comfort_rating=rep.comfort_rating,
                pain_rating=rep.pain_rating,
                stability_intervention=rep.stability_intervention,
                task=rep.task,
                environment=rep.environment,
                assist_mode=rep.assist_mode,
                week_of_rehab=rep.week_of_rehab,
            )
            b_new = score_gait_cycle_to_p(ep_new, cfg_new)
            b_ref = ref.score_gait_cycle_to_p(rep, cfg_ref)
            assert abs(b_new.p_exo_gait - b_ref.p_exo_gait) < 1e-12
            assert abs(b_new.p_control - b_ref.p_control) < 1e-12
            assert abs(b_new.p_rehab - b_ref.p_rehab) < 1e-12
            assert abs(b_new.safety_gate - b_ref.safety_gate) < 1e-12
