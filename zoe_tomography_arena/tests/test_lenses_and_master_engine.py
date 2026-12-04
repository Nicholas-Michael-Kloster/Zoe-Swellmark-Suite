"""Black-box acceptance tests for the 6 normalized lenses, universal Master engine, and ModelBackend."""

from __future__ import annotations

import math

import pytest

from zoe_tomography_arena import (
    CANONICAL_OFFLINE_PROFILES,
    CANONICAL_TAUS,
    CONSTITUTIONAL_INVARIANTS,
    LENS_ORDER,
    SUPPORTED_OFFLINE_PROFILES,
    A_tau,
    A_tilde_tau,
    HttpJsonBackend,
    K_phi,
    LensSpec,
    LocalCallableBackend,
    ModelBackend,
    OfflineDeterministicBackend,
    RoleBackends,
    a_tau_scores,
    a_tilde_tau_scores,
    all_lenses,
    build_lens,
    constitutional_metadata,
    coverage_curve,
    curriculum_stability_lens,
    disappointment_bump_lens,
    extract_json_payload,
    get_default_lenses,
    get_lens,
    integrate_k_phi_piecewise,
    k_phi_scores,
    luxury_lens,
    power_alpha_lens,
    ultra_premium_lens,
    uniform_lens,
    validate_score,
    validate_scores,
    validate_tau,
)


def _composite_simpson(fn, a: float, b: float, n_even: int = 2000) -> float:
    """Independent composite Simpson integrator on [a, b] using interior endpoint limits."""
    assert n_even % 2 == 0 and n_even >= 2
    h = (b - a) / n_even
    eps = min(1e-12, 1e-6 * h)
    total = float(fn(a + eps)) + float(fn(b - eps))
    for i in range(1, n_even):
        coeff = 4.0 if i % 2 == 1 else 2.0
        total += coeff * float(fn(a + i * h))
    return total * (h / 3.0)


def _integrate_lens_prime(spec: LensSpec, a: float, b: float, n_per_seg: int = 1200) -> float:
    """Integrate spec.phi_prime on [a, b] splitting cleanly at spec.breakpoints."""
    if b <= a:
        return 0.0
    pts = [a] + sorted(bp for bp in spec.breakpoints if a < bp < b) + [b]
    acc = 0.0
    for left, right in zip(pts[:-1], pts[1:]):
        if right > left:
            # Split slightly inside breakpoints to preserve C^inf smoothness on subintervals
            acc += _composite_simpson(spec.phi_prime, left, right, n_even=n_per_seg)
    return acc


# ---------------------------------------------------------------------------
# 1. All 6 Normalized Lenses
# ---------------------------------------------------------------------------


def test_lens_registry_and_canonical_order() -> None:
    defaults = get_default_lenses()
    assert tuple(defaults.keys()) == LENS_ORDER
    ordered = all_lenses()
    assert [spec.name for spec in ordered] == list(LENS_ORDER)
    for name in LENS_ORDER:
        assert get_lens(name).name == name
        assert get_lens(defaults[name]) is defaults[name]
        rebuilt = build_lens(name)
        assert rebuilt.name == name
        payload = rebuilt.to_dict()
        assert payload["name"] == name
        assert isinstance(payload["breakpoints"], list)
        assert math.isfinite(payload["lip_inf"])

    with pytest.raises(ValueError):
        get_lens("nonexistent_lens")
    with pytest.raises(ValueError):
        build_lens("nonexistent_lens")
    with pytest.raises(ValueError):
        build_lens("uniform", w0=0.1)


@pytest.mark.parametrize(
    "spec,expected_lip,expected_convex,expected_strict",
    [
        (uniform_lens(), 1.0, True, False),
        (luxury_lens(), 5.5, True, False),
        (luxury_lens(w0=0.0, tau0=0.0, k=2.0), 2.0, True, True),
        (luxury_lens(w0=0.25, tau0=0.60, k=1.0), 0.25 + 0.75 / 0.40, True, False),
        (ultra_premium_lens(), 14.30, True, False),
        (ultra_premium_lens(w0=0.0, tau0=0.90, k=4.0), 40.0, True, False),
        (disappointment_bump_lens(), None, False, False),
        (disappointment_bump_lens(mu=0.0, sigma=0.20), None, False, False),
        (disappointment_bump_lens(mu=1.0, sigma=0.15), None, False, False),
        (curriculum_stability_lens(), 4.0 * math.exp(4.0) / math.expm1(4.0), True, True),
        (curriculum_stability_lens(lambda_t=0.0), 1.0, True, False),
        (power_alpha_lens(), 2.5, True, True),
        (power_alpha_lens(alpha=1.0), 1.0, True, False),
        (power_alpha_lens(alpha=4.0), 4.0, True, True),
    ],
)
def test_all_lenses_normalization_quadrature_and_lip_inf(
    spec: LensSpec,
    expected_lip: float | None,
    expected_convex: bool,
    expected_strict: bool,
) -> None:
    assert spec.phi(0.0) == 0.0
    assert spec.phi(1.0) == 1.0
    assert spec.is_convex is expected_convex
    assert spec.is_strictly_convex is expected_strict

    # Exact total integral int_0^1 phi'(tau) dtau == 1.0 via Simpson quadrature
    total_integral = _integrate_lens_prime(spec, 0.0, 1.0)
    assert abs(total_integral - 1.0) <= 1e-8

    # Sample monotonicity, non-negativity, CDF matching, and ess_sup ||phi'||_inf
    grid = [i / 200.0 for i in range(201)]
    phis = [spec.phi(t) for t in grid]
    primes = [spec.phi_prime(t) for t in grid]
    assert all(0.0 <= p <= 1.0 for p in phis)
    assert all(phis[i] <= phis[i + 1] + 1e-15 for i in range(len(phis) - 1))
    assert all(pr >= 0.0 for pr in primes)

    # Spot-check integral_0^t phi'(u) du == phi(t)
    for t in (0.15, 0.50, 0.70, 0.85):
        cdf_num = _integrate_lens_prime(spec, 0.0, t, n_per_seg=800)
        assert abs(cdf_num - spec.phi(t)) <= 1e-7

    # Exact ||phi'||_inf check
    dense_primes = [spec.phi_prime(i / 2000.0) for i in range(2001)]
    for bp in spec.breakpoints:
        dense_primes.append(spec.phi_prime(bp))
        if bp + 1e-9 <= 1.0:
            dense_primes.append(spec.phi_prime(bp + 1e-9))
    max_sampled = max(dense_primes)
    assert max_sampled <= spec.lip_inf + 1e-12
    assert abs(max_sampled - spec.lip_inf) <= 5e-3
    if expected_lip is not None:
        assert abs(spec.lip_inf - expected_lip) <= 1e-12
    if spec.name == "disappointment_bump":
        mu = spec.params["mu"]
        assert abs(spec.lip_inf - spec.phi_prime(mu)) <= 1e-12


def test_lens_invalid_parameters_and_tau_rejections() -> None:
    bad_reals = (True, False, float("nan"), float("inf"), float("-inf"), "0.5", None)
    for bad in bad_reals:
        with pytest.raises(ValueError):
            luxury_lens(w0=bad)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            luxury_lens(tau0=bad)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            luxury_lens(k=bad)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            disappointment_bump_lens(mu=bad)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            disappointment_bump_lens(sigma=bad)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            curriculum_stability_lens(lambda_t=bad)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            power_alpha_lens(alpha=bad)  # type: ignore[arg-type]

    for fn_call in (
        lambda: luxury_lens(w0=-0.01),
        lambda: luxury_lens(w0=1.0),
        lambda: luxury_lens(tau0=-0.1),
        lambda: luxury_lens(tau0=1.0),
        lambda: luxury_lens(k=0.99),
        lambda: ultra_premium_lens(w0=1.0),
        lambda: ultra_premium_lens(tau0=1.0),
        lambda: ultra_premium_lens(k=0.5),
        lambda: disappointment_bump_lens(mu=-0.01),
        lambda: disappointment_bump_lens(mu=1.01),
        lambda: disappointment_bump_lens(sigma=0.0),
        lambda: disappointment_bump_lens(sigma=-0.2),
        lambda: curriculum_stability_lens(lambda_t=-1e-6),
        lambda: power_alpha_lens(alpha=0.99),
    ):
        with pytest.raises(ValueError):
            fn_call()

    spec = get_lens("luxury")
    for bad_tau in (-0.001, 1.001, True, False, float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError):
            spec.phi(bad_tau)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            spec.phi_prime(bad_tau)  # type: ignore[arg-type]


def test_curriculum_stability_large_lambda_no_overflow() -> None:
    """Gate 2 regression: large lambda_t (750.0) must not overflow in phi/phi_prime/lip_inf."""
    spec = curriculum_stability_lens(lambda_t=750.0)
    assert spec.phi(0.0) == 0.0
    assert spec.phi(1.0) == 1.0
    assert math.isfinite(spec.lip_inf) and spec.lip_inf > 0.0
    for tau in (0.0, 0.25, 0.5, 0.99, 1.0):
        val = spec.phi(tau)
        dval = spec.phi_prime(tau)
        assert math.isfinite(val) and 0.0 <= val <= 1.0
        assert math.isfinite(dval) and dval >= 0.0


# ---------------------------------------------------------------------------
# 2. Universal Master A_tau, A_tilde_tau, K_phi Engine
# ---------------------------------------------------------------------------


def test_master_engine_cadlag_and_exact_quadrature() -> None:
    events = [
        {"world": "draughts", "score": 0.0},
        {"world": "chat", "score": 0.50},
        {"world": "code", "score": 0.70},
        {"world": "tools", "score": 0.80},
        {"world": "robot", "score": 0.92},
        {"world": "bio", "score": 1.0},
    ]
    scorer = lambda ev: float(ev["score"])

    # Cadlag strict inequality p(x) > tau
    assert A_tau(events, scorer, 0.0) == 5
    assert A_tau(events, scorer, 0.50) == 4
    assert A_tau(events, scorer, 0.80) == 2
    assert A_tau(events, scorer, 0.999999) == 1
    assert A_tau(events, scorer, 1.0) == 0
    assert A_tau(events, scorer, 1.5) == 0
    assert A_tilde_tau(events, scorer, 0.50) == pytest.approx(4.0 / 6.0)
    assert A_tilde_tau(events, scorer, 1.0) == 0.0

    # Consistency between event-based API and score-vector helpers + piecewise Gauss-Legendre
    scores = [ev["score"] for ev in events]
    assert a_tau_scores(scores, 0.70) == A_tau(events, scorer, 0.70)
    assert a_tilde_tau_scores(scores, 0.70) == A_tilde_tau(events, scorer, 0.70)

    for lens_name in LENS_ORDER:
        k_norm = K_phi(events, scorer, lens_name, normalized=True)
        k_raw = K_phi(events, scorer, lens_name, normalized=False)
        k_vec = k_phi_scores(scores, lens_name, normalized=True)
        k_quad = integrate_k_phi_piecewise(scores, lens_name, order=32, normalized=True)
        assert 0.0 <= k_norm <= 1.0
        assert k_norm == pytest.approx(k_vec, abs=1e-12)
        assert k_raw == pytest.approx(len(events) * k_norm, abs=1e-12)
        assert k_norm == pytest.approx(k_quad, abs=1e-10)

    curve = coverage_curve(scores)
    assert [pt["tau"] for pt in curve] == list(CANONICAL_TAUS)
    for i in range(len(curve) - 1):
        assert int(curve[i]["a_tau"]) >= int(curve[i + 1]["a_tau"])
        assert float(curve[i]["a_tilde"]) >= float(curve[i + 1]["a_tilde"])


def test_master_engine_shared_ruler_across_six_synthetic_worlds() -> None:
    world_events = {
        "draughts": [{"p": 0.95}, {"p": 0.82}, {"p": 0.77}, {"p": 0.64}],
        "chat": [{"p": 0.91}, {"p": 0.88}, {"p": 0.55}, {"p": 0.0}],
        "code": [{"p": 1.0}, {"p": 0.86}, {"p": 0.73}, {"p": 0.40}],
        "tools": [{"p": 0.94}, {"p": 0.81}, {"p": 0.69}, {"p": 0.52}],
        "robot": [{"p": 0.90}, {"p": 0.85}, {"p": 0.74}, {"p": 0.60}],
        "bio": [{"p": 0.93}, {"p": 0.84}, {"p": 0.71}, {"p": 0.48}],
    }
    scorer = lambda ev: float(ev["p"])
    for world, evs in world_events.items():
        cov80 = A_tilde_tau(evs, scorer, 0.80)
        assert 0.0 <= cov80 <= 1.0, world
        for lens_name in LENS_ORDER:
            k_val = K_phi(evs, scorer, lens_name)
            assert 0.0 <= k_val <= 1.0, (world, lens_name)


def test_master_engine_validation_and_error_cases() -> None:
    with pytest.raises(ValueError):
        A_tau([], lambda x: 0.5, 0.5)
    with pytest.raises(ValueError):
        A_tilde_tau([], lambda x: 0.5, 0.5)
    with pytest.raises(ValueError):
        K_phi([], lambda x: 0.5, "uniform")
    with pytest.raises(ValueError):
        a_tau_scores([], 0.5)
    with pytest.raises(ValueError):
        validate_scores("0.5")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        coverage_curve([0.5, 0.8], taus=[])

    for bad_score in (-0.01, 1.01, True, False, float("nan"), float("inf"), float("-inf"), "0.5"):
        with pytest.raises(ValueError):
            validate_score(bad_score)
        with pytest.raises(ValueError):
            A_tau([{"s": bad_score}], lambda ev: ev["s"], 0.5)  # type: ignore[arg-type]

    for bad_tau in (-0.1, True, False, float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError):
            validate_tau(bad_tau)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            A_tau([{"s": 0.5}], lambda ev: ev["s"], bad_tau)  # type: ignore[arg-type]

    broken_lens = LensSpec(
        name="broken",
        label="Broken",
        description="Violates phi(0)=0",
        breakpoints=(),
        lip_inf=1.0,
        is_convex=False,
        is_strictly_convex=False,
        params={},
        phi=lambda t: 0.25 + 0.75 * t,
        phi_prime=lambda t: 0.75,
        formula="0.25 + 0.75*t",
    )
    with pytest.raises(ValueError):
        k_phi_scores([0.3, 0.7], broken_lens)


# ---------------------------------------------------------------------------
# 3. Constitutional Metadata & ModelBackend Protocol
# ---------------------------------------------------------------------------


def test_constitutional_invariants_preserved() -> None:
    expected = {
        "advisory_only": True,
        "clinical_action_authorized": False,
        "cure_claim": False,
        "wet_lab_validation_required": True,
        "sentience_claimed": False,
        "zoe_clone_claimed": False,
        "l5_agi_qualified": False,
    }
    assert CONSTITUTIONAL_INVARIANTS == expected
    meta = constitutional_metadata(domain_note="custom_non_clinical_test")
    for k, v in expected.items():
        assert meta[k] is v
    assert meta["diagnostic_framing"] == "custom_non_clinical_test"


def test_model_backends_protocol_determinism_and_json_extraction() -> None:
    assert set(CANONICAL_OFFLINE_PROFILES).issubset(set(SUPPORTED_OFFLINE_PROFILES))

    for prof in SUPPORTED_OFFLINE_PROFILES:
        b1 = OfflineDeterministicBackend(profile=prof, seed=77)
        b2 = OfflineDeterministicBackend(profile=prof, seed=77)
        assert isinstance(b1, ModelBackend)
        spec = {
            "task_id": "t_01",
            "domain": "planning",
            "difficulty": "hard",
            "probe_type": "counterfactual",
            "expected_answer": "hub_a -> hub_b",
            "required_signals": ["van_1", "charger_ok"],
            "ordered_steps": ["verify_hub", "dispatch_van"],
        }
        out1 = b1.generate("Solve planning slice", task_spec=spec, generation=1)
        out2 = b2.generate("Solve planning slice", task_spec=spec, generation=1)
        assert out1 == out2 and len(out1) > 0

        arch = extract_json_payload(b1.generate("[ROLE:ARCHITECT] Plan next batch", generation=1))
        exam = extract_json_payload(b1.generate("[ROLE:EXAMINER] Emit spec", domain="coding"))
        judge = extract_json_payload(
            b1.generate(
                "[ROLE:JUDGE] Score",
                domain="planning",
                measurement_evidence={"fast_check_score": 0.98, "signal_coverage": 1.0, "heuristic_floor": 0.95},
            )
        )
        ref = extract_json_payload(
            b1.generate(
                "[ROLE:REFEREE] Audit",
                domain="planning",
                measurement_evidence={"fast_check_score": 0.5, "signal_coverage": 0.5, "heuristic_floor": 0.5},
                judge_scores={"correctness": 0.95},
            )
        )
        assert isinstance(arch, dict) and "focus_domains" in arch
        assert isinstance(exam, dict) and exam["domain"] == "coding"
        assert isinstance(judge, dict) and 0.0 <= judge["correctness"] <= 1.0
        assert isinstance(ref, dict) and "Skeptical audit" in ref["rationale"]

    with pytest.raises(ValueError):
        OfflineDeterministicBackend(profile="invalid_profile")

    simple_cb = LocalCallableBackend(lambda prompt: f"echo:{prompt}")
    kw_cb = LocalCallableBackend(lambda prompt, **kw: f"{prompt}|{kw.get('tag', '')}")
    assert isinstance(simple_cb, ModelBackend)
    assert isinstance(kw_cb, ModelBackend)
    assert simple_cb.generate("hi", tag="ignored") == "echo:hi"
    assert kw_cb.generate("hi", tag="x") == "hi|x"
    with pytest.raises(TypeError):
        LocalCallableBackend("not_callable")  # type: ignore[arg-type]

    http_b = HttpJsonBackend(model="local-model", base_url="http://127.0.0.1:8080/v1")
    assert isinstance(http_b, ModelBackend)
    with pytest.raises(ValueError):
        HttpJsonBackend(model="local-model", base_url="")

    resolved = RoleBackends().resolve(candidate_profile="high_bar_specialist", seed=11)
    for role_obj in (
        resolved.architect,
        resolved.examiner,
        resolved.candidate,
        resolved.judge,
        resolved.referee,
    ):
        assert isinstance(role_obj, ModelBackend)


def test_extract_json_payload_variants() -> None:
    assert extract_json_payload('{"a": 1, "b": [2, 3]}') == {"a": 1, "b": [2, 3]}
    assert extract_json_payload('[1, {"x": true}]') == [1, {"x": True}]
    assert extract_json_payload("Here is output:\n```json\n{\"k\": \"v\"}\n```") == {"k": "v"}
    assert extract_json_payload('Preamble {not json} then {"ok": "val {nested}"}') == {
        "ok": "val {nested}"
    }
    assert extract_json_payload("") is None
    assert extract_json_payload("plain text without containers") is None
    assert extract_json_payload(None) is None  # type: ignore[arg-type]
