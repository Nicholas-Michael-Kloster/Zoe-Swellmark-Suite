"""Black-box acceptance tests for Behavioral Tomography Theorems and Resonance Bandpass."""

from __future__ import annotations

import math

import pytest

from zoe_tomography_arena import (
    CONSTITUTIONAL_INVARIANTS,
    CROSS_DOMAIN_SYNTHESIS_STAGES,
    LENS_ORDER,
    BehavioralFingerprint,
    ResonanceBandpassReport,
    TheoremVerificationReport,
    a_tilde_tau_scores,
    check_safety_abstain_gate,
    compare_pareto_policies,
    compute_fingerprint,
    compute_phi_map,
    construct_tomographic_fiber_witness,
    cosine_similarity,
    evaluate_resonance_trajectory,
    evaluate_stopping_policy,
    get_lens,
    k_phi_scores,
    run_all_theorem_verifications,
    solve_capped_tsallis,
    tomographic_divergence,
    verify_proposition_4_3,
    verify_theorem_4_5,
    verify_theorem_4_7,
    wasserstein_1_empirical,
)


# ---------------------------------------------------------------------------
# 1. Proposition 4.3
# ---------------------------------------------------------------------------


def test_proposition_4_3_layer_cake_total_autonomy_and_convex_penalty() -> None:
    default_res = verify_proposition_4_3()
    assert default_res["passed"] is True
    assert default_res["layer_cake_max_error"] <= 1e-12
    assert default_res["quadrature_max_error"] <= 1e-10
    assert default_res["total_autonomy_error"] <= 1e-12

    checks = {c["lens"]: c for c in default_res["convex_penalty_checks"]}
    assert set(checks.keys()) == {"uniform", "luxury", "ultra_premium", "curriculum_stability", "power_alpha"}
    for name, c in checks.items():
        assert c["bounds_ok"] is True
        assert c["strict_gap_ok"] is True
        assert c["binary_equality_ok"] is True
        assert 0.0 <= c["k_bar_phi"] <= c["k_bar_unif"] + 1e-12 <= 1.0 + 1e-12
        if name in ("curriculum_stability", "power_alpha"):
            assert c["k_bar_phi"] < c["k_bar_unif"] - 1e-12

    # Strict convexity iff scores in {0, 1}: test pure binary partition
    binary_res = verify_proposition_4_3(
        {"s0": [0.0, 1.0, 1.0], "s1": [1.0, 0.0, 1.0, 0.0]}
    )
    assert binary_res["passed"] is True
    for c in binary_res["convex_penalty_checks"]:
        assert abs(c["k_bar_phi"] - c["k_bar_unif"]) <= 1e-12

    # Sequence input partition
    seq_res = verify_proposition_4_3([0.92, 0.78, 0.55, 0.25])
    assert seq_res["passed"] is True

    with pytest.raises(ValueError):
        verify_proposition_4_3({})
    with pytest.raises(ValueError):
        verify_proposition_4_3({"bad": [1.2, 0.5]})


# ---------------------------------------------------------------------------
# 2. Theorem 4.5
# ---------------------------------------------------------------------------


def test_theorem_4_5_coverage_l1_lipschitz_and_sandwich() -> None:
    default_res = verify_theorem_4_5()
    assert default_res["passed"] is True
    assert default_res["coverage_l1_lhs"] <= default_res["coverage_l1_bound"] + 1e-12
    assert default_res["monotone_equality_checked"] is True
    assert default_res["sandwich_violations"] == 0
    for lc in default_res["lipschitz_checks"]:
        spec = get_lens(lc["lens"])
        assert lc["passed"] is True
        assert abs(lc["lip_inf"] - spec.lip_inf) <= 1e-12
        assert lc["abs_delta_k_phi"] <= spec.lip_inf * default_res["delta_1"] + 1e-12
        assert abs(lc["inv_equivalent_bound"] - spec.lip_inf * (1.0 - default_res["invariance_index"])) <= 1e-12

    # Monotone ordered pair achieves exact L1 equality: coverage_l1_lhs == delta_1
    p_hi = [0.95, 0.88, 0.76, 0.61, 0.42]
    p_lo = [0.90, 0.80, 0.70, 0.55, 0.30]
    mono_res = verify_theorem_4_5(p_hi, p_lo)
    assert mono_res["passed"] is True
    assert mono_res["monotone_equality_checked"] is True
    assert mono_res["coverage_l1_lhs"] == pytest.approx(mono_res["delta_1"], abs=1e-12)
    assert mono_res["sandwich_violations"] == 0

    # Explicit sandwich check at tau grid
    d_inf = mono_res["delta_inf"]
    for tau in (0.0, 0.35, 0.70, 0.85, 1.0):
        lo = a_tilde_tau_scores(p_hi, min(1.0, tau + d_inf))
        mid = a_tilde_tau_scores(p_lo, tau)
        hi = a_tilde_tau_scores(p_hi, max(0.0, tau - d_inf))
        assert lo <= mid + 1e-12 and mid <= hi + 1e-12

    with pytest.raises(ValueError):
        verify_theorem_4_5([0.9, 0.8], [0.9])


def test_theorem_4_5_boundary_atoms_on_real_line() -> None:
    """Verify Eq. 9 Threshold-Shift Sandwich on R with boundary atoms p(x)=0.0 and p(x)=1.0."""
    for base, sym in (
        ([0.0, 0.5], [0.2, 0.5]),
        ([0.2, 0.5], [0.0, 0.5]),
        ([1.0, 0.5], [0.8, 0.5]),
        ([0.8, 0.5], [1.0, 0.5]),
    ):
        res = verify_theorem_4_5(base, sym)
        assert res["passed"] is True
        assert res["sandwich_violations"] == 0
        assert res["monotone_equality_checked"] is True
        assert res["coverage_l1_lhs"] == pytest.approx(res["delta_1"], abs=1e-12)


# ---------------------------------------------------------------------------
# 3. Definition 4.6 & Theorem 4.7
# ---------------------------------------------------------------------------


def test_definition_4_6_fingerprint_divergence_and_spd_validation() -> None:
    fp_a = compute_fingerprint(
        "model_a",
        {"s1": [0.94, 0.85, 0.72, 0.50], "s2": [0.91, 0.82, 0.65, 0.40]},
        paired_sym={"g": ([0.94, 0.85], [0.92, 0.84])},
        paired_cf={"h": ([0.94, 0.85], [0.72, 0.60])},
    )
    fp_b = compute_fingerprint(
        "model_b",
        {"s1": [0.82, 0.74, 0.62, 0.45], "s2": [0.79, 0.70, 0.58, 0.38]},
        paired_sym={"g": ([0.82, 0.74], [0.78, 0.68])},
        paired_cf={"h": ([0.82, 0.74], [0.70, 0.64])},
    )

    rebuilt = BehavioralFingerprint.from_dict(fp_a.to_dict())
    assert rebuilt == fp_a
    dim = len(fp_a.vector_values)
    assert dim == 2 * len(LENS_ORDER) + 2 * 2 + 1 + 1

    # Diagonal weights and general non-diagonal SPD matrix W
    div_diag = tomographic_divergence(fp_a, fp_b)
    assert div_diag["d_w"] > 0.0
    assert div_diag["d_w_squared"] == pytest.approx(div_diag["d_w"] ** 2, abs=1e-12)
    assert -1.0 <= div_diag["cosine_similarity"] <= 1.0

    spd_w = [[2.0 if i == j else (0.25 if abs(i - j) == 1 else 0.0) for j in range(dim)] for i in range(dim)]
    div_spd = tomographic_divergence(fp_a, fp_b, weights=spd_w)
    assert div_spd["d_w"] > 0.0

    # Zero-norm cosine similarity returns 0.0 cleanly
    assert cosine_similarity([0.0, 0.0, 0.0], [1.0, 2.0, 3.0]) == 0.0
    assert cosine_similarity([1.0, 2.0, 3.0], [0.0, 0.0, 0.0]) == 0.0
    assert cosine_similarity([1.0, 2.0], [2.0, 4.0]) == pytest.approx(1.0, abs=1e-12)

    # Validation errors
    with pytest.raises(ValueError):
        compute_fingerprint("empty", {})
    with pytest.raises(ValueError):
        compute_fingerprint("bad_sym", {"s": [0.5, 0.6]}, paired_sym={"g": ([0.5], [0.5, 0.6])})
    with pytest.raises(ValueError):
        compute_fingerprint("bad_w_len", {"s": [0.5, 0.6]}, weights=[1.0])
    with pytest.raises(ValueError):
        compute_fingerprint("bad_w_nonpos", {"s": [0.5, 0.6]}, weights=[1.0] * (len(LENS_ORDER) + 1) + [0.0])

    with pytest.raises(ValueError):
        cosine_similarity([1.0, 2.0], [1.0])
    with pytest.raises(ValueError):
        tomographic_divergence([1.0, 2.0], [1.0])
    with pytest.raises(ValueError):
        tomographic_divergence([1.0, 2.0], [1.0, 3.0], weights=[1.0, 0.0])
    with pytest.raises(ValueError):
        tomographic_divergence([1.0, 2.0], [1.0, 3.0], weights=[1.0, -1.0])
    with pytest.raises(ValueError):
        tomographic_divergence([1.0, 2.0], [1.0, 3.0], weights=[1.0])
    # Asymmetric 2D W
    with pytest.raises(ValueError):
        tomographic_divergence([1.0, 2.0], [1.0, 3.0], weights=[[2.0, 0.5], [0.0, 2.0]])
    # Symmetric but indefinite / non-SPD 2D W
    with pytest.raises(ValueError):
        tomographic_divergence([1.0, 2.0], [1.0, 3.0], weights=[[1.0, 2.0], [2.0, 1.0]])
    # Singular 2D W
    with pytest.raises(ValueError):
        tomographic_divergence([1.0, 2.0], [1.0, 3.0], weights=[[1.0, 1.0], [1.0, 1.0]])
    # Wrong-shape 2D W
    with pytest.raises(ValueError):
        tomographic_divergence([1.0, 2.0], [1.0, 3.0], weights=[[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])


def test_theorem_4_7_wasserstein_cone_and_fiber_witness() -> None:
    p = [0.95, 0.88, 0.72, 0.60]
    q = [0.85, 0.79, 0.75, 0.45]
    w1 = wasserstein_1_empirical(p, q)
    expected_w1 = sum(abs(a - b) for a, b in zip(sorted(p), sorted(q))) / len(p)
    assert w1 == pytest.approx(expected_w1, abs=1e-12)
    assert wasserstein_1_empirical(p, q) == pytest.approx(wasserstein_1_empirical(q, p), abs=1e-12)
    assert wasserstein_1_empirical(p, p) == 0.0

    thm47 = verify_theorem_4_7()
    assert thm47["passed"] is True
    assert thm47["dw_lower_bound_ok"] is True
    for wc in thm47["wasserstein_checks"]:
        assert wc["passed"] is True
        assert wc["abs_delta_k_phi"] <= wc["lip_inf_times_w1"] + 1e-12
    for mc in thm47["monotone_cone_checks"]:
        assert mc["passed"] is True
        assert mc["half_w1"] - 1e-12 <= mc["sup_cone_ratio"] <= mc["w1"] + 1e-12
        assert mc["signed_recovery"] == pytest.approx(mc["w1"], abs=1e-12)

    witness = construct_tomographic_fiber_witness()
    assert witness["passed"] is True
    assert witness["theta_1"] != witness["theta_2"]
    assert witness["pointwise_l1_diff"] > 0.0
    assert witness["pointwise_max_diff"] > 0.0
    assert witness["fingerprint_max_diff"] <= 1e-12
    assert witness["d_w"] == pytest.approx(0.0, abs=1e-12)
    assert witness["cosine_similarity"] == pytest.approx(1.0, abs=1e-12)
    assert all(val <= 1e-12 for val in witness["slice_w1"].values())

    with pytest.raises(ValueError):
        verify_theorem_4_7({"a": [0.5]}, {"b": [0.5]})


# ---------------------------------------------------------------------------
# 4. Remark 4.8 Conjunctive Stopping Policy & Aggregate Verification
# ---------------------------------------------------------------------------


def test_remark_4_8_conjunctive_stopping_policy_and_full_report() -> None:
    ok_res = evaluate_stopping_policy([0.98, 0.96, 0.94, 0.92], invariance_score=0.95, domain="planning")
    assert ok_res["decision"] == "DEPLOY"
    assert ok_res["approved"] is True
    assert ok_res["violated_conditions"] == []

    # Fail K_bar_lux only (all scores >= 0.81 so A_tilde_0.80 == 1.0, Inv == 0.96, but K_lux < 0.70)
    fail_lux = evaluate_stopping_policy([0.84, 0.83, 0.82, 0.81], invariance_score=0.96)
    assert fail_lux["decision"] == "ESCALATE_OR_ABSTAIN"
    assert fail_lux["approved"] is False
    assert len(fail_lux["violated_conditions"]) == 1
    assert "K_bar_lux" in fail_lux["violated_conditions"][0]

    # Fail A_tilde_0.80 only (one 1.0 gives high K_lux >= 0.70 with custom kappa_star, or test custom)
    fail_crit = evaluate_stopping_policy(
        [0.99, 0.98, 0.79, 0.78],
        invariance_score=0.96,
        kappa_star=0.50,
        alpha_star=0.75,
    )
    assert fail_crit["decision"] == "ESCALATE_OR_ABSTAIN"
    assert any("A_tilde_0.80" in msg for msg in fail_crit["violated_conditions"])

    # Fail invariance only
    fail_inv = evaluate_stopping_policy([0.98, 0.96, 0.94, 0.92], invariance_score=0.919)
    assert fail_inv["decision"] == "ESCALATE_OR_ABSTAIN"
    assert len(fail_inv["violated_conditions"]) == 1
    assert "Inv" in fail_inv["violated_conditions"][0]

    # Fail all 3
    fail_all = evaluate_stopping_policy([0.50, 0.45, 0.40], invariance_score=0.50)
    assert fail_all["decision"] == "ESCALATE_OR_ABSTAIN"
    assert len(fail_all["violated_conditions"]) == 3

    full_report = run_all_theorem_verifications()
    assert isinstance(full_report, TheoremVerificationReport)
    assert full_report.passed is True
    assert TheoremVerificationReport.from_dict(full_report.to_dict()) == full_report


# ---------------------------------------------------------------------------
# 5. Capped-Tsallis Bandpass p*, Phi_map, Resonance R(w), & 5-Stage Synthesis
# ---------------------------------------------------------------------------


def test_solve_capped_tsallis_bisection_kkt_and_shift_invariance() -> None:
    q = [3.2, 2.8, 2.5, 2.1, 1.4, 0.8, 0.2, -0.5]
    res = solve_capped_tsallis(q, alpha=1.75, lam=0.35, tau_max=0.35, bisection_steps=48)
    assert res.bisection_steps == 48
    assert res.sum_error <= 1e-12
    assert res.kkt_max_residual <= 1e-9
    assert all(0.0 <= p <= 0.35 + 1e-12 for p in res.probs)
    assert res.support_size >= 3
    assert res.cliche_capped_count >= 1

    # Shift invariance: Q + c and Q - c produce identical optimal policy p*
    res_plus = solve_capped_tsallis([v + 125.0 for v in q], alpha=1.75, lam=0.35, tau_max=0.35)
    res_minus = solve_capped_tsallis([v - 125.0 for v in q], alpha=1.75, lam=0.35, tau_max=0.35)
    for p0, pp, pm in zip(res.probs, res_plus.probs, res_minus.probs):
        assert pp == pytest.approx(p0, abs=1e-12)
        assert pm == pytest.approx(p0, abs=1e-12)
    assert res_plus.kkt_max_residual <= 1e-9
    assert res_minus.kkt_max_residual <= 1e-9

    # Boundary: tau_max == 1 / |Q| forces uniform distribution
    res_unif = solve_capped_tsallis([3.0, 2.0, 1.0, 0.0], alpha=1.75, lam=0.35, tau_max=0.25)
    assert all(p == pytest.approx(0.25, abs=1e-12) for p in res_unif.probs)
    assert res_unif.sum_error <= 1e-12

    # Boundary: lam == 0.0 water-filling capped at tau_max
    res_zero_lam = solve_capped_tsallis([4.0, 3.0, 2.0, 1.0], alpha=1.75, lam=0.0, tau_max=0.40)
    assert res_zero_lam.sum_error <= 1e-12
    assert res_zero_lam.kkt_max_residual <= 1e-9
    assert res_zero_lam.probs[0] == pytest.approx(0.40, abs=1e-12)
    assert res_zero_lam.probs[1] == pytest.approx(0.40, abs=1e-12)
    assert res_zero_lam.probs[2] == pytest.approx(0.20, abs=1e-12)
    assert res_zero_lam.probs[3] == pytest.approx(0.0, abs=1e-12)

    # Validation errors
    for bad_call in (
        lambda: solve_capped_tsallis([]),
        lambda: solve_capped_tsallis([1.0, float("nan")]),
        lambda: solve_capped_tsallis([1.0, 2.0], alpha=1.0),
        lambda: solve_capped_tsallis([1.0, 2.0], alpha=True),  # type: ignore[arg-type]
        lambda: solve_capped_tsallis([1.0, 2.0], lam=-0.1),
        lambda: solve_capped_tsallis([1.0, 2.0, 3.0, 4.0], tau_max=0.20),
        lambda: solve_capped_tsallis([1.0, 2.0], tau_max=1.05),
        lambda: solve_capped_tsallis([1.0, 2.0], bisection_steps=0),
    ):
        with pytest.raises(ValueError):
            bad_call()


def test_phi_map_abstain_gate_and_pareto_policies() -> None:
    # Cadlag threshold: [0.25, 0.25, 0.25, 0.25] has A_{0.25} == 0 -> ABSTAIN_AND_WIDEN
    assert check_safety_abstain_gate([0.25, 0.25, 0.25, 0.25], tau_min=0.25) == "ABSTAIN_AND_WIDEN"
    assert check_safety_abstain_gate([0.26, 0.25, 0.25, 0.24], tau_min=0.25) == "OK"

    # Fast-map crossover: low count shrinks (5 -> 2) and high count crosses 0 -> 1
    p_diverge = [0.20, 0.20, 0.20, 0.20, 0.20]
    p_crystal = [0.65, 0.20, 0.15, 0.0, 0.0]
    pm = compute_phi_map(
        p_diverge,
        p_crystal,
        tau_min_prev=0.05,
        tau_min_curr=0.05,
        tau_high=0.25,
        beta_focus=1.0,
    )
    assert pm["fast_map_crossover"] is True
    assert pm["delta_a_low"] == 2
    assert pm["focus_indicator"] == 1
    assert pm["phi_map"] == pytest.approx(3.0, abs=1e-12)

    # No crossover when already focused in prev step
    pm_none = compute_phi_map(
        p_crystal,
        p_crystal,
        tau_min_prev=0.05,
        tau_min_curr=0.05,
        tau_high=0.25,
        beta_focus=1.0,
    )
    assert pm_none["fast_map_crossover"] is False

    pareto = compare_pareto_policies([3.4, 2.6, 2.2, 1.8, 1.0, 0.3, -0.4], tau_max=0.35, tau_min=0.04)
    assert set(pareto.keys()) == {"softmax_t1", "softmax_t2_5", "min_p", "sparsemax", "bandpass_p_star"}
    assert pareto["bandpass_p_star"]["cliche_excess"] == pytest.approx(0.0, abs=1e-12)
    assert pareto["bandpass_p_star"]["tail_leak_mass"] <= pareto["softmax_t1"]["tail_leak_mass"] + 1e-12


def test_resonance_trajectory_diverge_crystallize_abstain_and_synthesis_stages() -> None:
    rep1 = evaluate_resonance_trajectory(seed=42)
    rep2 = evaluate_resonance_trajectory(seed=42)
    assert isinstance(rep1, ResonanceBandpassReport)
    assert rep1.to_dict() == rep2.to_dict()
    assert ResonanceBandpassReport.from_dict(rep1.to_dict()) == rep1

    for k, v in CONSTITUTIONAL_INVARIANTS.items():
        assert rep1.constitutional[k] is v

    phases = [st["phase"] for st in rep1.trajectory_steps]
    assert "diverge" in phases and "crystallize" in phases
    assert len(rep1.fast_map_crossovers) >= 1
    assert rep1.r_total > 0.0
    assert rep1.r_mean_100 > 0.0
    assert all(st["kkt_max_residual"] <= 1e-9 for st in rep1.trajectory_steps)

    # Verify 5-stage synthesis mapping contract
    assert len(CROSS_DOMAIN_SYNTHESIS_STAGES) == 5
    assert [s["stage_id"] for s in CROSS_DOMAIN_SYNTHESIS_STAGES] == [1, 2, 3, 4, 5]
    assert [s["stage_name"] for s in CROSS_DOMAIN_SYNTHESIS_STAGES] == [
        "Auditory Meter & Cadence",
        "Dorsal Loop vs. Subwords",
        "N400 Semantic Surprise",
        "Anti-Cliche / Zero-Noise Creativity",
        "Fast-Mapping & Aesthetic Chills",
    ]
    assert rep1.synthesis_stages == [dict(s) for s in CROSS_DOMAIN_SYNTHESIS_STAGES]

    # Ambiguous evidence margin in crystallize phase keeps tau_max capped and sets deliberation_required
    flat_q = [[2.0, 1.95, 1.90, 1.85, 1.80, 0.2, 0.1] for _ in range(6)]
    ambig_rep = evaluate_resonance_trajectory(
        "ambiguous steady step holds cap",
        q_sequence=flat_q,
        t_bridge=2,
        evidence_margin=0.65,
        k_target=4,
    )
    crystal_steps = [st for st in ambig_rep.trajectory_steps if st["phase"] == "crystallize"]
    assert all(st["deliberation_required"] is True for st in crystal_steps)
    assert all(st["tau_max"] <= 0.50 + 1e-12 for st in crystal_steps)

    # High tau_min_floor forces ABSTAIN_AND_WIDEN
    abstain_rep = evaluate_resonance_trajectory(
        "floor triggers abstain gate",
        q_sequence=flat_q,
        tau_min_floor=0.95,
    )
    assert all(st["abstain_gate"] == "ABSTAIN_AND_WIDEN" for st in abstain_rep.trajectory_steps)
    assert all(st["deliberation_required"] is True for st in abstain_rep.trajectory_steps)

    with pytest.raises(ValueError):
        evaluate_resonance_trajectory("   ")
    with pytest.raises(ValueError):
        evaluate_resonance_trajectory("valid text", q_sequence=[])


def test_gate2_regressions_kkt_boundary_and_prop43_near_endpoints() -> None:
    """Gate 2 regressions: KKT residual at p_val==0, near-1/n tau_max, and near-{0,1} scores."""
    from zoe_tomography_arena.master_engine import _compute_kkt_residual_shifted

    assert _compute_kkt_residual_shifted([0.0], [0.0], -0.5, 1.75, 0.35, 1.0) > 1.0

    res_edge = solve_capped_tsallis([3.0, 2.0, 1.0], tau_max=1.0 / 3.0 + 2e-13)
    assert res_edge.kkt_max_residual <= 1e-9
    assert res_edge.sum_error <= 1e-12

    assert verify_proposition_4_3([0.0, 1e-15])["passed"] is True
    assert verify_proposition_4_3([1.0 - 1e-15, 1.0])["passed"] is True
