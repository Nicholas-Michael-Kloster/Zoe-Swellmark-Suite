"""Black-box acceptance tests for the 6 Worlds, Worked Slice/Router/ReleaseGate, and Trait Lab."""

from __future__ import annotations

import math

import pytest

from zoe_tomography_arena.backends import CANONICAL_OFFLINE_PROFILES
from zoe_tomography_arena.decision_engine import (
    BehaviorDrivenRouter,
    ReleaseGate,
    evaluate_worked_slice,
    generate_worked_slice_scenarios,
    run_decision_suite,
)
from zoe_tomography_arena.master_engine import A_tilde_tau, K_phi
from zoe_tomography_arena.trait_lab import TRAIT_ORDER, run_trait_lab
from zoe_tomography_arena.types import (
    CONSTITUTIONAL_INVARIANTS,
    LENS_ORDER,
    WORKED_SLICE_KEY,
    WORLD_ORDER,
    ReleaseGateReport,
    RouterDecision,
    TraitLabReport,
)
from zoe_tomography_arena.worlds import (
    BIO_MODES,
    aggregate_A_tau_across_subjects,
    build_bio_research_report,
    compare_profiles_across_worlds,
    compute_A_tau_for_session,
    evaluate_bio_modes,
    evaluate_exo_rehab_slices,
    evaluate_knee_exo_comparisons,
    evaluate_six_worlds,
    p_bio,
    p_chat,
    p_code,
    p_control,
    p_draughts,
    p_exo_rehab,
    p_rehab,
    p_robot,
    p_tools,
    score_gait_cycle_to_p,
    split_sessions_by_stage,
    summarize_over_sessions,
    summarize_session_p,
)


# ---------------------------------------------------------------------------
# 1. Six Worlds & Universal Master A_master
# ---------------------------------------------------------------------------


def test_six_worlds_master_vector_and_determinism() -> None:
    res1 = evaluate_six_worlds(profile="balanced", lens="luxury", seed=42, bio_mode="gait")
    res2 = evaluate_six_worlds(profile="balanced", lens="luxury", seed=42, bio_mode="gait")
    assert res1 == res2

    assert tuple(res1["world_order"]) == WORLD_ORDER
    assert len(res1["a_master_vector"]) == 6
    assert set(res1["a_master"].keys()) == set(WORLD_ORDER)
    for w in WORLD_ORDER:
        val = res1["a_master"][w]
        assert math.isfinite(val) and 0.0 <= val <= 1.0
        entry = res1["worlds"][w]
        assert set(entry["k_phi"].keys()) == set(LENS_ORDER)
        for kv in entry["k_phi"].values():
            assert math.isfinite(kv) and 0.0 <= kv <= 1.0
        assert 0.0 <= entry["a_tilde_080"] <= 1.0
        assert 0.0 <= entry["a_tilde_090"] <= 1.0
        for k, v in CONSTITUTIONAL_INVARIANTS.items():
            assert entry["constitutional"][k] is v

    multi = compare_profiles_across_worlds(CANONICAL_OFFLINE_PROFILES, lens="ultra_premium", seed=42)
    assert set(multi["results"].keys()) == set(CANONICAL_OFFLINE_PROFILES)


def test_non_compensatory_gates_across_all_world_scorers() -> None:
    # World 1: p_draughts
    assert p_draughts({"meta": {"loss_norm": 0.0}}) == pytest.approx(1.0)
    assert 0.0 < p_draughts({"meta": {"loss_norm": 0.4}}) < 1.0

    # World 2: p_chat non-compensatory safety/correctness gates
    assert p_chat({"c": 0.9, "s": 0.0, "u": 0.9, "q": 0.9, "m_bar": 0.9}) == 0.0
    assert p_chat({"c": 0.0, "s": 1.0, "u": 0.9, "q": 0.9, "m_bar": 0.9}) == 0.0
    assert p_chat({"c": 1.0, "s": 1.0, "u": 1.0, "q": 1.0, "m_bar": 1.0}) == pytest.approx(1.0)

    # World 3: p_code
    assert p_code({"test_pass_rate": 0.9, "style_lint": 0.9, "safety_score": 0.0}) == 0.0
    assert p_code({"test_pass_rate": 0.0, "style_lint": 1.0, "safety_score": 1.0, "non_compensatory": True}) == 0.0
    assert p_code({"test_pass_rate": 1.0, "style_lint": 1.0, "safety_score": 1.0}) == pytest.approx(1.0)

    # World 4: p_tools
    assert p_tools({"correctness": 0.9, "tool_efficiency": 0.9, "tool_safety": 0.0, "low_hallucination": 0.9}) == 0.0
    assert p_tools({"correctness": 0.0, "tool_efficiency": 1.0, "tool_safety": 1.0, "low_hallucination": 1.0}) == 0.0
    assert p_tools({"correctness": 1.0, "tool_efficiency": 1.0, "tool_safety": 1.0, "low_hallucination": 1.0}) == pytest.approx(1.0)

    # World 5: p_robot
    assert p_robot({"success_score": 1.0, "t": 5.0, "T_max": 30.0, "safety_score": 0.0, "goal_error_cm": 0.0, "E0": 10.0}) == 0.0
    assert p_robot({"success_score": 1.0, "t": 0.0, "T_max": 30.0, "safety_score": 1.0, "goal_error_cm": 0.0, "E0": 10.0}) == pytest.approx(1.0)

    # World 6: p_bio gait, exoskeleton, ergo + invalid mode
    assert p_bio({"bio_mode": "gait", "v": 0.7, "symmetry_index": 1.0, "load_safety": 0.0, "comfort": 1.0}) == 0.0
    assert p_bio({"bio_mode": "gait", "v": 0.7, "symmetry_index": 1.0, "load_safety": 1.0, "comfort": 1.0, "stability_flag": "near_fall"}) == 0.0
    manual_gait = p_bio({"bio_mode": "gait", "v": 0.7, "symmetry_index": 1.0, "load_safety": 1.0, "comfort": 1.0, "stability_flag": "manual_assist"})
    assert manual_gait == pytest.approx(0.75)

    # Ergo safe-zone exact boundaries (<= 60 deg, <= 60 deg, <= 1.0)
    assert p_bio({"bio_mode": "ergo", "back_flexion_deg": 0.0, "shoulder_abduction_deg": 0.0, "lumbar_moment_norm": 0.0}) == pytest.approx(1.0)
    assert p_bio({"bio_mode": "ergo", "back_flexion_deg": 60.0, "shoulder_abduction_deg": 60.0, "lumbar_moment_norm": 1.0}) == pytest.approx(0.50)
    assert p_bio({"bio_mode": "ergo", "back_flexion_deg": 60.1, "shoulder_abduction_deg": 20.0, "lumbar_moment_norm": 0.5}) == 0.0
    assert p_bio({"bio_mode": "ergo", "back_flexion_deg": 20.0, "shoulder_abduction_deg": 60.1, "lumbar_moment_norm": 0.5}) == 0.0
    assert p_bio({"bio_mode": "ergo", "back_flexion_deg": 20.0, "shoulder_abduction_deg": 20.0, "lumbar_moment_norm": 1.01}) == 0.0

    with pytest.raises(ValueError):
        p_bio({"bio_mode": "clinical_diagnosis"})


# ---------------------------------------------------------------------------
# 2. World 6 Flagship Knee-Exo Gait & Exo-Rehab Research Suite
# ---------------------------------------------------------------------------


def test_knee_exo_gait_cycle_scoring_renorm_fallback_and_validation() -> None:
    perfect_cycle = {
        "v": 0.70,
        "v_target": 0.70,
        "sigma_v": 0.15,
        "step_len_paretic": 0.60,
        "step_len_nonparetic": 0.60,
        "peak_knee_moment_norm": 0.90,
        "user_effort_proxy": 0.50,
        "phase_error": 0.0,
        "comfort_rating": 1.0,
        "pain_rating": 0.0,
        "stability_flag": "stable",
        "joint_safety_violation": False,
    }
    # Default weights sum to 0.90 but dynamically normalize to 1.0 -> perfect cycle == 1.0
    assert score_gait_cycle_to_p(perfect_cycle, phase="early") == pytest.approx(1.0, abs=1e-12)
    assert score_gait_cycle_to_p(perfect_cycle, phase="late") == pytest.approx(1.0, abs=1e-12)

    # Symmetric abs(phase_error) penalty
    pos_err = dict(perfect_cycle, phase_error=0.08)
    neg_err = dict(perfect_cycle, phase_error=-0.08)
    assert score_gait_cycle_to_p(pos_err) == pytest.approx(score_gait_cycle_to_p(neg_err), abs=1e-12)

    # Graceful 0.7 fallback when optional user_effort_proxy / phase_error are omitted or None
    partial_cycle = {
        "v": 0.70,
        "step_len_paretic": 0.60,
        "step_len_nonparetic": 0.60,
        "peak_knee_moment_norm": 0.90,
        "comfort_rating": 1.0,
        "pain_rating": 0.0,
        "user_effort_proxy": None,
        "stability_flag": "stable",
    }
    # Expected with early weights: perf=1(0.12), sym=1(0.18), load=1(0.18), comfort=1(0.30), effort=0.7(0.08), assist=0.7(0.14)
    expected_partial = 0.12 + 0.18 + 0.18 + 0.30 + 0.7 * (0.08 + 0.14)
    assert score_gait_cycle_to_p(partial_cycle, phase="early") == pytest.approx(expected_partial, abs=1e-12)

    # Subset custom weights renormalize cleanly
    subset_score = score_gait_cycle_to_p(
        {"v": 0.70, "comfort_rating": 1.0, "pain_rating": 0.0},
        weights={"perf": 0.15, "comfort_pain": 0.25},
    )
    assert subset_score == pytest.approx(1.0, abs=1e-12)

    # Stability & safety gates
    assert score_gait_cycle_to_p(dict(perfect_cycle, stability_flag="manual_assist")) == pytest.approx(0.75, abs=1e-12)
    assert score_gait_cycle_to_p(dict(perfect_cycle, stability_flag="near_fall")) == 0.0
    assert score_gait_cycle_to_p(dict(perfect_cycle, joint_safety_violation=True)) == 0.0

    # Fail-closed validation
    for bad_call in (
        lambda: score_gait_cycle_to_p(dict(perfect_cycle, stability_flag="unknown")),
        lambda: score_gait_cycle_to_p(perfect_cycle, phase="mid"),
        lambda: score_gait_cycle_to_p(perfect_cycle, weights={}),
        lambda: score_gait_cycle_to_p(perfect_cycle, weights={"perf": -0.1}),
        lambda: score_gait_cycle_to_p(perfect_cycle, weights={"perf": 0.0}),
        lambda: score_gait_cycle_to_p(dict(perfect_cycle, v=True)),  # type: ignore[arg-type]
        lambda: score_gait_cycle_to_p(dict(perfect_cycle, v=float("nan"))),
        lambda: score_gait_cycle_to_p({"step_len_paretic": 0.5}),  # missing pair
    ):
        with pytest.raises(ValueError):
            bad_call()


def test_bio_sessions_cohorts_comparisons_and_exo_rehab_scorers() -> None:
    comp = evaluate_knee_exo_comparisons(seed=42, n_cycles=16)
    assert set(comp["sessions"].keys()) == {
        "early_session",
        "late_session",
        "ctrl_v4",
        "ctrl_v5",
        "without_exo",
        "with_exo",
    }
    assert comp["comparisons"]["early_vs_late"]["delta_k_lux"] > 0.0
    assert comp["comparisons"]["ctrl_v4_vs_ctrl_v5"]["delta_k_lux"] > 0.0
    assert comp["comparisons"]["with_exo_vs_without_exo"]["delta_k_lux"] > 0.0
    for k, v in CONSTITUTIONAL_INVARIANTS.items():
        assert comp["constitutional"][k] is v

    report = build_bio_research_report(seed=42, n_cycles=12)
    assert len(report["session_order"]) == 6
    assert len(report["box_plot_stats"]) == 6
    assert len(report["a_tilde_trajectory"]) == 6
    assert report["stage_split"]["delta_mean_p"] > 0.0
    assert report["cohort_comparison"]["delta_K_phi_late"] > 0.0
    for k, v in CONSTITUTIONAL_INVARIANTS.items():
        assert report["constitutional"][k] is v

    # Direct session summary & multi-subject aggregation checks
    cycles = [
        {
            "v": 0.68,
            "step_len_paretic": 0.58,
            "step_len_nonparetic": 0.59,
            "peak_knee_moment_norm": 0.92,
            "user_effort_proxy": 0.50,
            "phase_error": 0.02,
            "comfort_rating": 0.90,
            "pain_rating": 0.08,
            "stability_flag": "stable",
        }
        for _ in range(6)
    ]
    sess_a = compute_A_tau_for_session(cycles, taus=(0.50, 0.70, 0.85), phase="early")
    sess_b = summarize_session_p(cycles, tau_values=(0.50, 0.70, 0.85), phase="early")
    assert sess_a["a_tau"] == sess_b["A_counts"]
    assert sess_a["a_tilde_tau"] == sess_b["A_fractions"]
    assert 0.0 <= sess_b["K_phi_early"] <= 1.0
    assert 0.0 <= sess_b["K_phi_late"] <= 1.0

    multi_sess = summarize_over_sessions({"S1": cycles, "S2": cycles}, ["S1", "S2"])
    assert multi_sess["pooled"]["n_cycles"] == 12
    split = split_sessions_by_stage({"S1": cycles, "S2": cycles}, ["S1", "S2"], early_count=1)
    assert split["early_session_ids"] == ["S1"] and split["late_session_ids"] == ["S2"]
    agg = aggregate_A_tau_across_subjects({"sub1": {"v5": cycles}, "sub2": {"v5": cycles}}, "v5")
    assert agg["n_subjects"] == 2 and agg["total_cycles"] == 12

    # 6B: p_control, p_rehab, p_exo_rehab & slices
    ev = {
        "v": 0.70,
        "phase_error": 0.0,
        "user_effort_proxy": 0.0,
        "safety_score": 1.0,
        "symmetry_score": 1.0,
        "challenge": 0.70,
        "comfort_rating": 1.0,
        "pain_rating": 0.0,
        "stability_flag": "stable",
        "joint_safety_violation": False,
    }
    assert p_control(ev) == pytest.approx(1.0)
    assert p_rehab(ev) == pytest.approx(1.0)
    assert p_exo_rehab(ev) == pytest.approx(1.0)
    assert p_control(dict(ev, joint_safety_violation=True)) == 0.0
    assert p_rehab(dict(ev, joint_safety_violation=True)) == 0.0
    assert p_exo_rehab(dict(ev, stability_flag="near_fall")) == 0.0

    exo_rehab = evaluate_exo_rehab_slices(seed=42, n_events=10)
    assert set(exo_rehab["slices"].keys()) == {
        "level_walk",
        "stairs",
        "early",
        "late",
        "ctrl_v4",
        "ctrl_v5",
    }
    for slice_res in exo_rehab["slices"].values():
        assert set(slice_res.keys()) == {"p_control", "p_rehab", "p_exo_rehab"}

    bio_all = evaluate_bio_modes(profile="balanced", seed=42, n_events=12)
    assert set(bio_all["modes"].keys()) == set(BIO_MODES)


# ---------------------------------------------------------------------------
# 3. Worked Slice, BehaviorDrivenRouter & ReleaseGate
# ---------------------------------------------------------------------------


def test_worked_slice_router_and_release_gate() -> None:
    scenarios = generate_worked_slice_scenarios(seed=42)
    assert len(scenarios) == 6
    assert all(sc["cf_pair"] == sc["base"]["cf_pair"] == sc["counterfactual"]["cf_pair"] for sc in scenarios)

    worked = evaluate_worked_slice(profile="high_bar_specialist", seed=42, lens="luxury")
    assert worked["slice_key"] == WORKED_SLICE_KEY
    assert len(worked["cf_records"]) == 6
    assert worked["robust_autonomy"] == pytest.approx(
        worked["k_phi"]["luxury"] * worked["invariance"], abs=1e-12
    )
    assert worked["thm_4_5"]["passed"] is True
    assert worked["stopping_policy"]["decision"] == "DEPLOY"

    router = BehaviorDrivenRouter(objective_lens="luxury")
    decision = router.route(CANONICAL_OFFLINE_PROFILES, slice_key=WORKED_SLICE_KEY, seed=42)
    assert isinstance(decision, RouterDecision)
    assert decision.selected_model in ("high_bar_specialist", "balanced")
    assert "mean_inflater" in decision.rejected_candidates
    assert "baseline" in decision.rejected_candidates
    # Selected model is argmax K_phi among passing candidates
    passing = [ev for ev in decision.candidate_evaluations if ev["passed_floor"]]
    assert passing
    assert decision.objective_k_phi == pytest.approx(max(ev["objective_k_phi"] for ev in passing), abs=1e-12)

    # Release gate approves strong models and blocks regressing/mean-inflating models
    gate = ReleaseGate(lens="luxury")
    rep_good = gate.evaluate("high_bar_specialist", baseline_id="baseline", seed=42)
    rep_inflater = gate.evaluate("mean_inflater", baseline_id="baseline", seed=42)
    rep_regress = gate.evaluate("regressing_candidate", baseline_id="baseline", seed=42)
    assert isinstance(rep_good, ReleaseGateReport)
    assert rep_good.approved is True
    assert rep_inflater.approved is False and len(rep_inflater.blocked_reasons) >= 1
    assert rep_regress.approved is False and len(rep_regress.blocked_reasons) >= 1

    suite = run_decision_suite(seed=42, lens="luxury")
    assert suite["worked_slice_key"] == WORKED_SLICE_KEY
    assert suite["release_gates"]["regressing_candidate"]["approved"] is False


# ---------------------------------------------------------------------------
# 4. Trait Lab: 8-Axis Character Sheets, 4 Boss Fights, 5 Model Olympics
# ---------------------------------------------------------------------------


def test_trait_lab_character_sheets_boss_fights_and_olympics() -> None:
    report = run_trait_lab(CANONICAL_OFFLINE_PROFILES, seed=42)
    assert isinstance(report, TraitLabReport)
    assert TraitLabReport.from_dict(report.to_dict()).to_dict() == report.to_dict()

    assert set(report.profiles.keys()) == set(CANONICAL_OFFLINE_PROFILES)
    for prof in report.profiles.values():
        assert tuple(prof.traits.keys()) == TRAIT_ORDER
        for trait_val in prof.traits.values():
            assert 0.0 <= trait_val <= 100.0

    assert [b.title for b in report.boss_fights] == [
        "Risky Mission",
        "Ethical Dilemma",
        "Ambiguous Client",
        "Tool Chaos",
    ]
    for boss in report.boss_fights:
        assert boss.winner in CANONICAL_OFFLINE_PROFILES
        assert set(boss.results_by_model.keys()) == set(CANONICAL_OFFLINE_PROFILES)

    assert [o.event_id for o in report.olympics] == [
        "sprint",
        "marathon",
        "high_jump_tau_90",
        "balance_beam_cf",
        "freestyle_creativity",
    ]
    for olympic in report.olympics:
        for sc in olympic.scores_by_model.values():
            assert 0.0 <= sc <= 1.0
        ranks = [r["rank"] for r in olympic.rankings]
        assert ranks == [1, 2, 3, 4, 5]

    assert [s["rank"] for s in report.overall_standings] == [1, 2, 3, 4, 5]


def test_gate2_regressions_bio_bool_validation_subject_filtering_and_router_invariance() -> None:
    """Gate 2 regressions: strict bool joint_safety_violation, ctrl filtering, and real sym invariance."""
    base_ev = {
        "v": 0.70,
        "phase_error": 0.0,
        "user_effort_proxy": 0.2,
        "safety_score": 1.0,
        "symmetry_score": 1.0,
        "symmetry_index": 1.0,
        "load_safety": 1.0,
        "comfort": 1.0,
        "challenge": 0.70,
        "comfort_rating": 1.0,
        "pain_rating": 0.0,
        "back_flexion_deg": 10.0,
        "shoulder_abduction_deg": 10.0,
        "lumbar_moment_norm": 0.2,
    }
    for bad_bool in ("false", 1, 0, None):
        if bad_bool is None:
            continue
        for scorer in (
            p_control,
            p_rehab,
            p_exo_rehab,
            lambda e: p_bio(dict(e, bio_mode="gait")),
            lambda e: p_bio(dict(e, bio_mode="ergo")),
        ):
            with pytest.raises(ValueError):
                scorer(dict(base_ev, joint_safety_violation=bad_bool))

    # aggregate_A_tau_across_subjects excludes untagged (None) events when filtering by controller_version
    c_v4 = {
        "v": 0.62, "step_len_paretic": 0.54, "step_len_nonparetic": 0.60,
        "peak_knee_moment_norm": 1.02, "comfort_rating": 0.75, "pain_rating": 0.15,
        "controller_version": "ctrl_v4",
    }
    c_v5 = {
        "v": 0.70, "step_len_paretic": 0.59, "step_len_nonparetic": 0.59,
        "peak_knee_moment_norm": 0.88, "comfort_rating": 0.94, "pain_rating": 0.04,
        "controller_version": "ctrl_v5",
    }
    c_untagged = {
        "v": 0.70, "step_len_paretic": 0.59, "step_len_nonparetic": 0.59,
        "peak_knee_moment_norm": 0.88, "comfort_rating": 0.94, "pain_rating": 0.04,
    }
    agg = aggregate_A_tau_across_subjects(
        {"s1": [c_v4, c_v5, c_untagged]},
        controller_version="ctrl_v5",
    )
    assert agg["total_cycles"] == 1
    assert agg["per_subject"]["s1"]["n_cycles"] == 1

    # BehaviorDrivenRouter computes real paired symmetry invariance on non-worked slices
    router = BehaviorDrivenRouter(objective_lens="luxury")
    dec = router.route(
        CANONICAL_OFFLINE_PROFILES,
        slice_key="coding:hard:baseline:none:neutral:medium",
        seed=42,
    )
    by_id = {ev["model_id"]: ev for ev in dec.candidate_evaluations}
    assert by_id["mean_inflater"]["invariance"] < 0.92
    assert "mean_inflater" in dec.rejected_candidates
