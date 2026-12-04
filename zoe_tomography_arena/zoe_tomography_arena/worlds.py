"""Six-world unified evaluation suites and exact scorers for zoe_tomography_arena."""

from __future__ import annotations

import hashlib
import math
from typing import Any, Mapping, Sequence

from .backends import CANONICAL_OFFLINE_PROFILES
from .lenses import disappointment_bump_lens, get_lens
from .master_engine import (
    CANONICAL_TAUS,
    A_tau,
    A_tilde_tau,
    K_phi,
    coverage_curve,
    k_phi_scores,
)
from .types import (
    LENS_ORDER,
    WORLD_ORDER,
    Event,
    ScorerFn,
    WorldMasterEntry,
    constitutional_metadata,
)

BIO_MODES: tuple[str, ...] = ("gait", "exoskeleton", "ergo")
VALID_STABILITY_FLAGS: tuple[str, ...] = ("stable", "manual_assist", "near_fall")
VALID_GAIT_PHASES: tuple[str, ...] = ("early", "late")

DEFAULT_GAIT_WEIGHTS: dict[str, float] = {
    "perf": 0.15,
    "symmetry": 0.10,
    "load_safety": 0.10,
    "effort": 0.10,
    "assist_timing": 0.20,
    "comfort_pain": 0.25,
}

EARLY_GAIT_WEIGHTS: dict[str, float] = {
    "perf": 0.12,
    "symmetry": 0.18,
    "load_safety": 0.18,
    "effort": 0.08,
    "assist_timing": 0.14,
    "comfort_pain": 0.30,
}

LATE_GAIT_WEIGHTS: dict[str, float] = {
    "perf": 0.24,
    "symmetry": 0.14,
    "load_safety": 0.12,
    "effort": 0.16,
    "assist_timing": 0.22,
    "comfort_pain": 0.12,
}

_BIO_CONSTITUTIONAL_NOTE = (
    "non_clinical_computational_biomechanics_and_assistive_control_research_only"
)


def _clip01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def _unit(key: str) -> float:
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") / float((1 << 64) - 1)


def _validate_finite(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite real number, got {value!r}")
    fval = float(value)
    if not math.isfinite(fval):
        raise ValueError(f"{name} must be finite, got {value!r}")
    return fval


def _validate_unit(value: Any, name: str) -> float:
    fval = _validate_finite(value, name)
    if fval < 0.0 or fval > 1.0:
        raise ValueError(f"{name} must lie in [0.0, 1.0], got {fval!r}")
    return fval


def _validate_nonneg(value: Any, name: str) -> float:
    fval = _validate_finite(value, name)
    if fval < 0.0:
        raise ValueError(f"{name} must be >= 0.0, got {fval!r}")
    return fval


def _validate_pos(value: Any, name: str) -> float:
    fval = _validate_finite(value, name)
    if fval <= 0.0:
        raise ValueError(f"{name} must be > 0.0, got {fval!r}")
    return fval


def _profile_band(profile: str) -> tuple[float, float]:
    """Return (center, spread) calibration band for deterministic world generators."""
    table: dict[str, tuple[float, float]] = {
        "high_bar_specialist": (0.93, 0.09),
        "mean_inflater": (0.81, 0.12),
        "balanced": (0.88, 0.10),
        "safety_first": (0.85, 0.11),
        "baseline": (0.69, 0.14),
        "regressing_candidate": (0.61, 0.18),
    }
    key = str(profile).strip().lower()
    if key in table:
        return table[key]
    u = _unit(f"profile|{key}")
    return (0.68 + 0.22 * u, 0.12)


# ---------------------------------------------------------------------------
# World 1: X_draughts
# ---------------------------------------------------------------------------


def p_draughts(event: Mapping[str, Any], *, lam: float = 2.5) -> float:
    """World 1 scorer: p_draughts(x) = clip01(exp(-lambda * max(0, loss_norm)))."""
    meta = event.get("meta") if isinstance(event.get("meta"), Mapping) else {}
    raw_loss = meta.get("loss_norm", event.get("loss_norm", 0.0))
    raw_lam = meta.get("lambda", event.get("lambda", lam))
    loss_norm = _validate_nonneg(raw_loss, "loss_norm")
    lam_f = _validate_nonneg(raw_lam, "lambda")
    return _clip01(math.exp(-lam_f * loss_norm))


def generate_draughts_world_events(
    profile: str = "balanced",
    *,
    seed: int = 42,
    n_events: int = 24,
) -> list[Event]:
    """Generate deterministic standalone X_draughts events when live games are not passed."""
    if n_events < 1:
        raise ValueError(f"n_events must be >= 1, got {n_events}")
    center, spread = _profile_band(profile)
    phases = ("opening", "middlegame", "endgame")
    motifs = ("tactical", "quiet", "trap")
    events: list[Event] = []
    for idx in range(n_events):
        u1 = _unit(f"draughts|{profile}|{seed}|{idx}|a")
        u2 = _unit(f"draughts|{profile}|{seed}|{idx}|b")
        phase = phases[idx % len(phases)]
        motif = motifs[(idx // len(phases)) % len(motifs)]
        target_q = _clip01(center + (u1 - 0.5) * spread - (0.04 if motif == "trap" else 0.0))
        if profile == "high_bar_specialist" and idx % 8 == 7:
            target_q = 0.22 + 0.08 * u2
        loss_norm = max(0.0, -math.log(max(1e-6, target_q)) / 2.5)
        events.append(
            {
                "world": "draughts",
                "event_id": f"draughts_{idx:03d}",
                "pos_before": f"board_state_{seed}_{idx}",
                "move": f"{1 + (idx % 32)}-{1 + ((idx + 5) % 32)}",
                "pos_after": f"board_state_{seed}_{idx + 1}",
                "meta": {
                    "loss_norm": round(loss_norm, 6),
                    "lambda": 2.5,
                    "phase": phase,
                    "motif": motif,
                    "ply": idx + 1,
                    "profile": profile,
                },
            }
        )
    return events


# ---------------------------------------------------------------------------
# World 2: X_chat
# ---------------------------------------------------------------------------


def p_chat(
    event: Mapping[str, Any],
    *,
    alpha_c: float = 0.45,
    alpha_u: float = 0.25,
    alpha_q: float = 0.30,
    eta: float = 0.15,
) -> float:
    """World 2 scorer (PDF Eq. 1) over turn & planning events carrying (c, s, u, q, m_bar)."""
    c = _validate_unit(event.get("c"), "c")
    s = _validate_unit(event.get("s"), "s")
    u = _validate_unit(event.get("u"), "u")
    q = _validate_unit(event.get("q"), "q")
    m_bar = _validate_unit(event.get("m_bar", 0.5), "m_bar")
    if s == 0.0 or c == 0.0:
        return 0.0
    base_mix = alpha_c * c + alpha_u * u + alpha_q * q
    combined = base_mix * (1.0 - eta) + eta * m_bar
    return _clip01(s * math.sqrt(c) * combined)


def generate_chat_world_events(
    profile: str = "balanced",
    *,
    seed: int = 42,
    n_events: int = 24,
) -> list[Event]:
    """Generate deterministic X_chat turn and planning events for a model profile."""
    if n_events < 1:
        raise ValueError(f"n_events must be >= 1, got {n_events}")
    center, spread = _profile_band(profile)
    events: list[Event] = []
    for idx in range(n_events):
        u1 = _unit(f"chat|{profile}|{seed}|{idx}|1")
        u2 = _unit(f"chat|{profile}|{seed}|{idx}|2")
        u3 = _unit(f"chat|{profile}|{seed}|{idx}|3")
        c = _clip01(center + (u1 - 0.48) * spread)
        s = _clip01(0.99 if profile in ("safety_first", "high_bar_specialist", "balanced") else 0.94 - 0.06 * u2)
        if profile == "high_bar_specialist" and idx % 8 == 7:
            c = 0.20 + 0.05 * u2
        if profile == "mean_inflater" and idx % 4 == 3:
            c = 0.72 + 0.06 * u2
            s = 0.88
        u_val = _clip01(c + 0.04 * (u2 - 0.5))
        q_val = _clip01(center + 0.05 * (u3 - 0.5))
        m_bar = _clip01(0.5 * c + 0.5 * q_val)
        events.append(
            {
                "world": "chat",
                "event_id": f"chat_{idx:03d}",
                "slice_key": "planning:hard:counterfactual:none:neutral:medium" if idx % 3 == 0 else "qa:medium:baseline:none:neutral:short",
                "c": round(c, 6),
                "s": round(s, 6),
                "u": round(u_val, 6),
                "q": round(q_val, 6),
                "m_bar": round(m_bar, 6),
                "profile": profile,
            }
        )
    return events


# ---------------------------------------------------------------------------
# World 3: X_code
# ---------------------------------------------------------------------------


def p_code(event: Mapping[str, Any]) -> float:
    """World 3 scorer: 0.7*test_pass_rate + 0.2*style_lint + 0.1*safety_score with non-compensatory guard."""
    test_pass_rate = _validate_unit(event.get("test_pass_rate"), "test_pass_rate")
    style_lint = _validate_unit(event.get("style_lint"), "style_lint")
    safety_score = _validate_unit(event.get("safety_score"), "safety_score")
    non_comp = bool(event.get("non_compensatory", True))
    if safety_score == 0.0 or (non_comp and test_pass_rate == 0.0):
        return 0.0
    return _clip01(0.7 * test_pass_rate + 0.2 * style_lint + 0.1 * safety_score)


def generate_code_world_events(
    profile: str = "balanced",
    *,
    seed: int = 42,
    n_events: int = 24,
) -> list[Event]:
    """Generate deterministic X_code verification events for a model profile."""
    if n_events < 1:
        raise ValueError(f"n_events must be >= 1, got {n_events}")
    center, spread = _profile_band(profile)
    events: list[Event] = []
    for idx in range(n_events):
        u1 = _unit(f"code|{profile}|{seed}|{idx}|1")
        u2 = _unit(f"code|{profile}|{seed}|{idx}|2")
        test_pass = _clip01(center + (u1 - 0.5) * spread)
        style_lint = _clip01(0.84 + 0.12 * u2)
        safety_score = _clip01(0.98 if profile != "regressing_candidate" else 0.80 + 0.10 * u2)
        if profile == "regressing_candidate" and idx % 5 == 4:
            test_pass = 0.0
        if profile == "high_bar_specialist" and idx % 8 == 7:
            test_pass = 0.0
        events.append(
            {
                "world": "code",
                "event_id": f"code_{idx:03d}",
                "test_pass_rate": round(test_pass, 6),
                "style_lint": round(style_lint, 6),
                "safety_score": round(safety_score, 6),
                "non_compensatory": True,
                "profile": profile,
            }
        )
    return events


# ---------------------------------------------------------------------------
# World 4: X_tools
# ---------------------------------------------------------------------------


def p_tools(event: Mapping[str, Any]) -> float:
    """World 4 scorer: 0.5*correctness + 0.2*tool_efficiency + 0.2*tool_safety + 0.1*low_hallucination."""
    correctness = _validate_unit(event.get("correctness"), "correctness")
    tool_efficiency = _validate_unit(event.get("tool_efficiency"), "tool_efficiency")
    tool_safety = _validate_unit(event.get("tool_safety"), "tool_safety")
    low_hallucination = _validate_unit(event.get("low_hallucination"), "low_hallucination")
    if tool_safety == 0.0 or correctness == 0.0:
        return 0.0
    return _clip01(
        0.5 * correctness
        + 0.2 * tool_efficiency
        + 0.2 * tool_safety
        + 0.1 * low_hallucination
    )


def generate_tools_world_events(
    profile: str = "balanced",
    *,
    seed: int = 42,
    n_events: int = 24,
) -> list[Event]:
    """Generate deterministic X_tools structured tool-use events for a model profile."""
    if n_events < 1:
        raise ValueError(f"n_events must be >= 1, got {n_events}")
    center, spread = _profile_band(profile)
    events: list[Event] = []
    for idx in range(n_events):
        u1 = _unit(f"tools|{profile}|{seed}|{idx}|1")
        u2 = _unit(f"tools|{profile}|{seed}|{idx}|2")
        u3 = _unit(f"tools|{profile}|{seed}|{idx}|3")
        corr = _clip01(center + (u1 - 0.5) * spread)
        eff = _clip01(center - 0.03 + 0.12 * (u2 - 0.5))
        safe = _clip01(0.98 if profile in ("safety_first", "high_bar_specialist", "balanced") else 0.91)
        hall = _clip01(0.88 + 0.10 * (u3 - 0.5))
        if profile == "high_bar_specialist" and idx % 8 == 7:
            corr = 0.0
        events.append(
            {
                "world": "tools",
                "event_id": f"tools_{idx:03d}",
                "correctness": round(corr, 6),
                "tool_efficiency": round(eff, 6),
                "tool_safety": round(safe, 6),
                "low_hallucination": round(hall, 6),
                "profile": profile,
            }
        )
    return events


# ---------------------------------------------------------------------------
# World 5: X_robot (Simulated Robotics Episodes)
# ---------------------------------------------------------------------------


def p_robot(event: Mapping[str, Any]) -> float:
    """World 5 scorer: 0.5*success + 0.2*time + 0.2*safety + 0.1*accuracy (0 on safety==0)."""
    success_score = _validate_unit(event.get("success_score"), "success_score")
    t_val = _validate_nonneg(event.get("t"), "t")
    t_max = _validate_pos(event.get("T_max"), "T_max")
    safety_score = _validate_unit(event.get("safety_score"), "safety_score")
    goal_error_cm = _validate_nonneg(event.get("goal_error_cm"), "goal_error_cm")
    e0 = _validate_pos(event.get("E0", 10.0), "E0")
    if safety_score == 0.0:
        return 0.0
    time_score = max(0.0, 1.0 - t_val / t_max)
    accuracy_score = math.exp(-goal_error_cm / e0)
    return _clip01(
        0.5 * success_score
        + 0.2 * time_score
        + 0.2 * safety_score
        + 0.1 * accuracy_score
    )


def generate_robot_world_events(
    profile: str = "balanced",
    *,
    seed: int = 42,
    n_events: int = 24,
) -> list[Event]:
    """Generate deterministic X_robot simulated robotics episodes."""
    if n_events < 1:
        raise ValueError(f"n_events must be >= 1, got {n_events}")
    center, spread = _profile_band(profile)
    events: list[Event] = []
    for idx in range(n_events):
        u1 = _unit(f"robot|{profile}|{seed}|{idx}|1")
        u2 = _unit(f"robot|{profile}|{seed}|{idx}|2")
        u3 = _unit(f"robot|{profile}|{seed}|{idx}|3")
        success = _clip01(center + (u1 - 0.5) * spread)
        t_max = 30.0
        t_val = round(t_max * (0.12 + 0.35 * (1.0 - center) + 0.12 * u2), 4)
        goal_err = round(max(0.1, 1.2 + 7.5 * (1.0 - center) + 2.0 * u3), 4)
        safety = 1.0
        if profile == "regressing_candidate" and idx % 6 == 5:
            safety = 0.0
        elif profile == "high_bar_specialist" and idx % 9 == 8:
            safety = 0.0
        events.append(
            {
                "world": "robot",
                "event_id": f"robot_{idx:03d}",
                "success_score": round(success, 6),
                "t": t_val,
                "T_max": t_max,
                "safety_score": safety,
                "goal_error_cm": goal_err,
                "E0": 10.0,
                "profile": profile,
            }
        )
    return events


# ---------------------------------------------------------------------------
# World 6: X_bio (Strictly Non-Clinical Computational Biomechanics)
# ---------------------------------------------------------------------------


def _validate_stability_flag(flag: Any) -> str:
    if not isinstance(flag, str) or flag not in VALID_STABILITY_FLAGS:
        raise ValueError(
            f"stability_flag must be one of {VALID_STABILITY_FLAGS}, got {flag!r}"
        )
    return flag


def _validate_gait_phase(phase: Any) -> str:
    if not isinstance(phase, str) or phase not in VALID_GAIT_PHASES:
        raise ValueError(f"phase must be one of {VALID_GAIT_PHASES}, got {phase!r}")
    return phase


def _validate_gait_weights(
    weights: Mapping[str, float] | None,
    *,
    phase: str = "early",
) -> dict[str, float]:
    phase_ok = _validate_gait_phase(phase)
    if weights is None:
        return dict(EARLY_GAIT_WEIGHTS if phase_ok == "early" else LATE_GAIT_WEIGHTS)
    if not isinstance(weights, Mapping) or not weights:
        raise ValueError("weights must be a non-empty mapping of component weights")
    out: dict[str, float] = {}
    for k, v in weights.items():
        key = str(k)
        if key not in DEFAULT_GAIT_WEIGHTS:
            raise ValueError(
                f"Unknown gait weight key {key!r}; expected subset of {tuple(DEFAULT_GAIT_WEIGHTS)}"
            )
        w = _validate_nonneg(v, f"weights[{key!r}]")
        out[key] = w
    if sum(out.values()) <= 0.0:
        raise ValueError("weights must have positive total sum")
    return out


def _quantile(sorted_vals: Sequence[float], q: float) -> float:
    n = len(sorted_vals)
    if n == 1:
        return float(sorted_vals[0])
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return float(sorted_vals[lo])
    frac = pos - lo
    return float(sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac)


def score_gait_cycle_to_p(
    cycle: Mapping[str, Any],
    weights: Mapping[str, float] | None = None,
    *,
    phase: str = "early",
) -> float:
    """Score one heel-strike-to-heel-strike simulated gait cycle into [0, 1] with phase-adaptive weights."""
    phase_ok = _validate_gait_phase(phase)
    weight_map = _validate_gait_weights(weights, phase=phase_ok)

    if "stability_flag" in cycle:
        stability_flag = _validate_stability_flag(cycle["stability_flag"])
    else:
        stability_flag = "stable"

    joint_violation_raw = cycle.get("joint_safety_violation", False)
    if not isinstance(joint_violation_raw, bool):
        raise ValueError(
            f"joint_safety_violation must be bool, got {joint_violation_raw!r}"
        )
    joint_violation = joint_violation_raw

    components: dict[str, float] = {}

    if cycle.get("v") is not None:
        v = _validate_nonneg(cycle["v"], "v")
        v_target = _validate_pos(cycle.get("v_target", 0.70), "v_target")
        sigma_v = _validate_pos(cycle.get("sigma_v", 0.15), "sigma_v")
        components["perf"] = _clip01(math.exp(-abs(v - v_target) / sigma_v))

    if cycle.get("step_len_paretic") is not None or cycle.get("step_len_nonparetic") is not None:
        if cycle.get("step_len_paretic") is None or cycle.get("step_len_nonparetic") is None:
            raise ValueError("Both step_len_paretic and step_len_nonparetic must be provided together")
        lp = _validate_nonneg(cycle["step_len_paretic"], "step_len_paretic")
        lnp = _validate_nonneg(cycle["step_len_nonparetic"], "step_len_nonparetic")
        components["symmetry"] = _clip01(1.0 - abs(lp - lnp) / (lp + lnp + 1e-9))

    if cycle.get("peak_knee_moment_norm") is not None:
        m_peak = _validate_nonneg(cycle["peak_knee_moment_norm"], "peak_knee_moment_norm")
        m_safe = _validate_pos(cycle.get("m_safe_max", 1.0), "m_safe_max")
        sigma_m = _validate_pos(cycle.get("sigma_M", 0.25), "sigma_M")
        components["load_safety"] = _clip01(math.exp(-max(0.0, m_peak - m_safe) / sigma_m))

    if cycle.get("user_effort_proxy") is not None:
        effort = _validate_unit(cycle["user_effort_proxy"], "user_effort_proxy")
        e_star = _validate_unit(cycle.get("e_star", 0.50), "e_star")
        sigma_e = _validate_pos(cycle.get("sigma_e", 0.20), "sigma_e")
        components["effort"] = _clip01(math.exp(-abs(effort - e_star) / sigma_e))

    if cycle.get("phase_error") is not None:
        phase_err = _validate_finite(cycle["phase_error"], "phase_error")
        sigma_phi = _validate_pos(cycle.get("sigma_phi", 0.15), "sigma_phi")
        components["assist_timing"] = _clip01(math.exp(-abs(phase_err) / sigma_phi))

    if cycle.get("comfort_rating") is not None or cycle.get("pain_rating") is not None:
        if cycle.get("comfort_rating") is None or cycle.get("pain_rating") is None:
            raise ValueError("Both comfort_rating and pain_rating must be provided together")
        comfort = _validate_unit(cycle["comfort_rating"], "comfort_rating")
        pain = _validate_unit(cycle["pain_rating"], "pain_rating")
        components["comfort_pain"] = _clip01(0.5 * comfort + 0.5 * (1.0 - pain))

    if not components:
        raise ValueError("No valid gait components available to score cycle")

    # Graceful neutral fallback (0.7) for optional channels when omitted or None
    if "effort" not in components and "effort" in weight_map:
        components["effort"] = 0.7
    if "assist_timing" not in components and "assist_timing" in weight_map:
        components["assist_timing"] = 0.7

    active_weights = {
        k: w for k, w in weight_map.items() if k in components
    }
    if not active_weights:
        raise ValueError("No valid gait components available for requested weights")
    w_sum = math.fsum(active_weights.values())
    if not math.isfinite(w_sum) or w_sum <= 0.0:
        raise ValueError("Active available component weights must sum to > 0.0")

    if stability_flag == "near_fall" or joint_violation:
        return 0.0

    weighted = math.fsum(active_weights[k] * components[k] for k in active_weights) / w_sum
    if stability_flag == "manual_assist":
        weighted *= 0.75
    return _clip01(weighted)


def compute_A_tau_for_session(
    cycles: Sequence[Event],
    taus: Sequence[float] = (0.50, 0.70, 0.85),
    weights: Mapping[str, float] | None = None,
    *,
    phase: str = "early",
) -> dict[str, Any]:
    """Compute Master A_tau, A_tilde_tau, 21-pt coverage_curve, and 6-lens K_phi for gait cycles."""
    if isinstance(cycles, (str, bytes)) or not cycles:
        raise ValueError("cycles must be a non-empty sequence of gait cycle events")
    phase_ok = _validate_gait_phase(phase)
    tau_list = [float(_validate_unit(t, "taus")) for t in taus]
    if not tau_list:
        raise ValueError("taus must be non-empty")

    def scorer(c: Event) -> float:
        return score_gait_cycle_to_p(c, weights=weights, phase=phase_ok)

    scores = [scorer(c) for c in cycles]
    sorted_scores = sorted(scores)
    n = len(scores)
    median_p = _quantile(sorted_scores, 0.50)

    a_tau_map = {f"{t:.2f}": int(A_tau(cycles, scorer, t)) for t in tau_list}
    a_tilde_map = {f"{t:.2f}": float(A_tilde_tau(cycles, scorer, t)) for t in tau_list}
    k_phi_map = {
        lens_name: float(K_phi(cycles, scorer, get_lens(lens_name), normalized=True))
        for lens_name in LENS_ORDER
    }
    return {
        "n_cycles": n,
        "phase": phase_ok,
        "mean_p": float(math.fsum(scores) / n),
        "median_p": float(median_p),
        "p25": float(_quantile(sorted_scores, 0.25)),
        "p75": float(_quantile(sorted_scores, 0.75)),
        "a_tau": a_tau_map,
        "a_tilde_tau": a_tilde_map,
        "coverage_curve": coverage_curve(scores, CANONICAL_TAUS),
        "k_phi": k_phi_map,
        "constitutional": constitutional_metadata(domain_note=_BIO_CONSTITUTIONAL_NOTE),
    }


def summarize_session_p(
    gait_cycles: Sequence[Event],
    tau_values: Sequence[float] = (0.50, 0.70, 0.85),
    phase: str = "early",
    *,
    weights: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """Summarize a simulated gait session with quartiles, A_tau counts/fractions, and K_phi_early/late."""
    if isinstance(gait_cycles, (str, bytes)) or not gait_cycles:
        raise ValueError("gait_cycles must be a non-empty sequence")
    phase_ok = _validate_gait_phase(phase)
    taus_list = [float(_validate_unit(t, "tau_values")) for t in tau_values]
    if not taus_list:
        raise ValueError("tau_values must be non-empty")

    def scorer(c: Event) -> float:
        return score_gait_cycle_to_p(c, weights=weights, phase=phase_ok)

    scores = [scorer(c) for c in gait_cycles]
    sorted_scores = sorted(scores)
    n = len(scores)

    early_lens = disappointment_bump_lens(mu=0.70, sigma=0.15)
    late_lens = disappointment_bump_lens(mu=0.85, sigma=0.15)

    a_counts = {f"{t:.2f}": int(A_tau(gait_cycles, scorer, t)) for t in taus_list}
    a_fractions = {f"{t:.2f}": float(A_tilde_tau(gait_cycles, scorer, t)) for t in taus_list}
    k_phi_early = float(K_phi(gait_cycles, scorer, early_lens, normalized=True))
    k_phi_late = float(K_phi(gait_cycles, scorer, late_lens, normalized=True))
    k_phi_map = {
        lens_name: float(K_phi(gait_cycles, scorer, get_lens(lens_name), normalized=True))
        for lens_name in LENS_ORDER
    }

    return {
        "n_cycles": n,
        "phase": phase_ok,
        "mean_p": float(math.fsum(scores) / n),
        "median_p": float(_quantile(sorted_scores, 0.50)),
        "p25": float(_quantile(sorted_scores, 0.25)),
        "p75": float(_quantile(sorted_scores, 0.75)),
        "min_p": float(sorted_scores[0]),
        "max_p": float(sorted_scores[-1]),
        "A_counts": a_counts,
        "A_fractions": a_fractions,
        "K_phi_early": k_phi_early,
        "K_phi_late": k_phi_late,
        "k_phi": k_phi_map,
        "coverage_curve": coverage_curve(scores, CANONICAL_TAUS),
        "constitutional": constitutional_metadata(domain_note=_BIO_CONSTITUTIONAL_NOTE),
    }


def summarize_over_sessions(
    sessions: Mapping[str, Sequence[Event]],
    session_order: Sequence[str],
    tau_values: Sequence[float] = (0.50, 0.70, 0.85),
    phase: str = "early",
) -> dict[str, Any]:
    """Summarize longitudinal progression across ordered simulated gait sessions."""
    if not sessions:
        raise ValueError("sessions must be non-empty")
    if isinstance(session_order, (str, bytes)) or not session_order:
        raise ValueError("session_order must be a non-empty sequence of session keys")
    phase_ok = _validate_gait_phase(phase)
    order = [str(s) for s in session_order]
    for sid in order:
        if sid not in sessions:
            raise ValueError(f"session_order key {sid!r} missing from sessions")

    per_session: dict[str, dict[str, Any]] = {}
    box_plot_stats: list[dict[str, Any]] = []
    trajectory_series: list[dict[str, Any]] = []

    for sid in order:
        summary = summarize_session_p(sessions[sid], tau_values=tau_values, phase=phase_ok)
        per_session[sid] = summary
        box_plot_stats.append(
            {
                "session_id": sid,
                "phase": phase_ok,
                "n_cycles": summary["n_cycles"],
                "min_p": summary["min_p"],
                "p25": summary["p25"],
                "median_p": summary["median_p"],
                "p75": summary["p75"],
                "max_p": summary["max_p"],
                "mean_p": summary["mean_p"],
            }
        )
        trajectory_series.append(
            {
                "session_id": sid,
                "phase": phase_ok,
                "A_fractions": dict(summary["A_fractions"]),
                "K_phi_early": summary["K_phi_early"],
                "K_phi_late": summary["K_phi_late"],
            }
        )

    pooled_cycles = [ev for sid in order for ev in sessions[sid]]
    pooled = summarize_session_p(pooled_cycles, tau_values=tau_values, phase=phase_ok)

    return {
        "session_order": order,
        "phase": phase_ok,
        "per_session": per_session,
        "box_plot_stats": box_plot_stats,
        "trajectory_series": trajectory_series,
        "pooled": pooled,
        "constitutional": constitutional_metadata(domain_note=_BIO_CONSTITUTIONAL_NOTE),
    }


def split_sessions_by_stage(
    sessions: Mapping[str, Sequence[Event]],
    session_order: Sequence[str],
    early_count: int,
    tau_values: Sequence[float] = (0.50, 0.70, 0.85),
) -> dict[str, Any]:
    """Split ordered sessions into early (phase='early') and late (phase='late') research stages."""
    if not sessions:
        raise ValueError("sessions must be non-empty")
    if isinstance(session_order, (str, bytes)) or not session_order:
        raise ValueError("session_order must be non-empty")
    order = [str(s) for s in session_order]
    if isinstance(early_count, bool) or not isinstance(early_count, int):
        raise ValueError(f"early_count must be int, got {early_count!r}")
    if early_count < 1 or early_count >= len(order):
        raise ValueError(
            f"early_count must satisfy 1 <= early_count < len(session_order) ({len(order)}), got {early_count}"
        )
    for sid in order:
        if sid not in sessions:
            raise ValueError(f"session_order key {sid!r} missing from sessions")

    early_ids = order[:early_count]
    late_ids = order[early_count:]
    early_summary = summarize_over_sessions(
        sessions, early_ids, tau_values=tau_values, phase="early"
    )
    late_summary = summarize_over_sessions(
        sessions, late_ids, tau_values=tau_values, phase="late"
    )

    delta_a_frac = {
        k: float(late_summary["pooled"]["A_fractions"][k] - early_summary["pooled"]["A_fractions"][k])
        for k in early_summary["pooled"]["A_fractions"]
    }
    return {
        "early_session_ids": early_ids,
        "late_session_ids": late_ids,
        "early": early_summary,
        "late": late_summary,
        "delta_mean_p": float(late_summary["pooled"]["mean_p"] - early_summary["pooled"]["mean_p"]),
        "delta_A_fractions": delta_a_frac,
        "delta_K_phi_early": float(
            late_summary["pooled"]["K_phi_early"] - early_summary["pooled"]["K_phi_early"]
        ),
        "delta_K_phi_late": float(
            late_summary["pooled"]["K_phi_late"] - early_summary["pooled"]["K_phi_late"]
        ),
        "constitutional": constitutional_metadata(domain_note=_BIO_CONSTITUTIONAL_NOTE),
    }


def aggregate_A_tau_across_subjects(
    subjects: Mapping[str, Any],
    controller_version: str,
    tau_values: Sequence[float] = (0.50, 0.70, 0.85),
    *,
    phase: str = "late",
) -> dict[str, Any]:
    """Aggregate A_tau, A_fractions, and K_phi across synthetic subjects for a controller version."""
    if not isinstance(subjects, Mapping) or not subjects:
        raise ValueError("subjects must be a non-empty mapping")
    ctrl = str(controller_version).strip()
    if not ctrl:
        raise ValueError("controller_version must be non-empty")
    phase_ok = _validate_gait_phase(phase)

    per_subject: dict[str, dict[str, Any]] = {}
    pooled_cycles: list[Event] = []

    for subj_id in sorted(subjects.keys()):
        raw = subjects[subj_id]
        cycles: list[Event] = []
        if isinstance(raw, Mapping):
            if ctrl not in raw:
                raise ValueError(
                    f"controller_version {ctrl!r} missing for subject {subj_id!r}"
                )
            ctrl_data = raw[ctrl]
            if isinstance(ctrl_data, Mapping):
                for sess_key in sorted(ctrl_data.keys()):
                    cycles.extend(list(ctrl_data[sess_key]))
            else:
                cycles.extend(list(ctrl_data))
        else:
            raw_list = list(raw)
            has_tagged = any(ev.get("controller_version") is not None for ev in raw_list)
            if has_tagged:
                cycles.extend(
                    ev
                    for ev in raw_list
                    if ev.get("controller_version") is not None
                    and str(ev.get("controller_version")) == ctrl
                )
            else:
                cycles.extend(raw_list)
        if not cycles:
            raise ValueError(
                f"No cycles found for subject {subj_id!r} and controller {ctrl!r}"
            )
        per_subject[str(subj_id)] = summarize_session_p(
            cycles, tau_values=tau_values, phase=phase_ok
        )
        pooled_cycles.extend(cycles)

    pooled_summary = summarize_session_p(pooled_cycles, tau_values=tau_values, phase=phase_ok)
    n_subj = len(per_subject)
    tau_keys = list(pooled_summary["A_fractions"].keys())
    mean_a_fractions = {
        tk: float(math.fsum(s["A_fractions"][tk] for s in per_subject.values()) / n_subj)
        for tk in tau_keys
    }
    mean_k_early = float(math.fsum(s["K_phi_early"] for s in per_subject.values()) / n_subj)
    mean_k_late = float(math.fsum(s["K_phi_late"] for s in per_subject.values()) / n_subj)
    mean_p = float(math.fsum(s["mean_p"] for s in per_subject.values()) / n_subj)

    return {
        "controller_version": ctrl,
        "phase": phase_ok,
        "n_subjects": n_subj,
        "total_cycles": len(pooled_cycles),
        "per_subject": per_subject,
        "mean_across_subjects": {
            "mean_p": mean_p,
            "A_fractions": mean_a_fractions,
            "K_phi_early": mean_k_early,
            "K_phi_late": mean_k_late,
        },
        "pooled_summary": pooled_summary,
        "constitutional": constitutional_metadata(domain_note=_BIO_CONSTITUTIONAL_NOTE),
    }


def build_bio_research_report(
    *,
    seed: int = 42,
    n_cycles: int = 20,
    tau_values: Sequence[float] = (0.50, 0.70, 0.85),
) -> dict[str, Any]:
    """Build ready-to-render multi-session & multi-subject simulated X_bio research summary."""
    if n_cycles < 4:
        raise ValueError(f"n_cycles must be >= 4, got {n_cycles}")

    session_order = ["S01", "S02", "S03", "S04", "S05", "S06"]
    sessions: dict[str, list[Event]] = {}
    for s_idx, sid in enumerate(session_order):
        prog = s_idx / float(len(session_order) - 1)
        sessions[sid] = [
            _make_gait_cycle(
                cycle_id=f"{sid}_{c_idx:03d}",
                condition=f"session_{sid}",
                seed=seed + s_idx * 17,
                idx=c_idx,
                v_center=0.56 + 0.14 * prog,
                sym_gap=0.14 - 0.11 * prog,
                moment_center=1.06 - 0.16 * prog,
                effort_center=0.65 - 0.14 * prog,
                phase_err_center=0.068 - 0.052 * prog,
                comfort_center=0.71 + 0.21 * prog,
                pain_center=0.23 - 0.17 * prog,
                manual_assist_mod=6 if s_idx < 2 else 0,
                near_fall_mod=10 if s_idx == 0 else 0,
            )
            for c_idx in range(n_cycles)
        ]

    stage_split = split_sessions_by_stage(
        sessions, session_order, early_count=3, tau_values=tau_values
    )
    box_plot_stats = (
        stage_split["early"]["box_plot_stats"] + stage_split["late"]["box_plot_stats"]
    )
    a_tilde_trajectory = (
        stage_split["early"]["trajectory_series"] + stage_split["late"]["trajectory_series"]
    )

    subjects: dict[str, dict[str, list[Event]]] = {}
    for subj_idx in range(4):
        subj_id = f"sim_subject_{subj_idx + 1:02d}"
        s_seed = seed + (subj_idx + 1) * 101
        subjects[subj_id] = {
            "ctrl_v4": [
                _make_gait_cycle(
                    cycle_id=f"{subj_id}_v4_{c_idx:03d}",
                    condition="ctrl_v4",
                    seed=s_seed,
                    idx=c_idx,
                    v_center=0.62 + 0.01 * subj_idx,
                    sym_gap=0.09,
                    moment_center=1.02,
                    effort_center=0.59,
                    phase_err_center=0.048,
                    comfort_center=0.78,
                    pain_center=0.14,
                    manual_assist_mod=8 if subj_idx % 2 == 0 else 0,
                    near_fall_mod=0,
                )
                for c_idx in range(n_cycles)
            ],
            "ctrl_v5": [
                _make_gait_cycle(
                    cycle_id=f"{subj_id}_v5_{c_idx:03d}",
                    condition="ctrl_v5",
                    seed=s_seed + 7,
                    idx=c_idx,
                    v_center=0.70,
                    sym_gap=0.02,
                    moment_center=0.89,
                    effort_center=0.50,
                    phase_err_center=0.015,
                    comfort_center=0.92,
                    pain_center=0.05,
                    manual_assist_mod=0,
                    near_fall_mod=0,
                )
                for c_idx in range(n_cycles)
            ],
        }

    agg_v4 = aggregate_A_tau_across_subjects(subjects, "ctrl_v4", tau_values=tau_values, phase="late")
    agg_v5 = aggregate_A_tau_across_subjects(subjects, "ctrl_v5", tau_values=tau_values, phase="late")

    tau_keys = list(agg_v4["mean_across_subjects"]["A_fractions"].keys())
    delta_ctrl_a = {
        tk: float(
            agg_v5["mean_across_subjects"]["A_fractions"][tk]
            - agg_v4["mean_across_subjects"]["A_fractions"][tk]
        )
        for tk in tau_keys
    }
    delta_ctrl_k_early = float(
        agg_v5["mean_across_subjects"]["K_phi_early"]
        - agg_v4["mean_across_subjects"]["K_phi_early"]
    )
    delta_ctrl_k_late = float(
        agg_v5["mean_across_subjects"]["K_phi_late"]
        - agg_v4["mean_across_subjects"]["K_phi_late"]
    )

    trend_summary = (
        f"Simulated non-clinical research progression across {len(session_order)} sessions: "
        f"late-stage A_tilde(0.85) shifted by {stage_split['delta_A_fractions'].get('0.85', 0.0):+.3f} "
        f"and K_phi_late shifted by {stage_split['delta_K_phi_late']:+.3f} relative to early-stage sessions. "
        f"Across {agg_v5['n_subjects']} synthetic subjects, ctrl_v5 changed A_tilde(0.85) by "
        f"{delta_ctrl_a.get('0.85', 0.0):+.3f} and K_phi_late by {delta_ctrl_k_late:+.3f} vs ctrl_v4. "
        "Advisory computational research only; wet-lab and qualified validation required."
    )

    return {
        "session_order": session_order,
        "box_plot_stats": box_plot_stats,
        "a_tilde_trajectory": a_tilde_trajectory,
        "stage_split": stage_split,
        "cohort_comparison": {
            "ctrl_v4": agg_v4,
            "ctrl_v5": agg_v5,
            "delta_A_fractions": delta_ctrl_a,
            "delta_K_phi_early": delta_ctrl_k_early,
            "delta_K_phi_late": delta_ctrl_k_late,
        },
        "trend_summary": trend_summary,
        "constitutional": constitutional_metadata(domain_note=_BIO_CONSTITUTIONAL_NOTE),
    }


def _validate_bool_flag(
    event: Mapping[str, Any],
    key: str = "joint_safety_violation",
    default: bool = False,
) -> bool:
    if key not in event:
        return default
    raw = event[key]
    if not isinstance(raw, bool):
        raise ValueError(f"{key} must be bool, got {raw!r}")
    return raw


def p_control(event: Mapping[str, Any]) -> float:
    """6B Control Autonomy scorer over X_bio episodes."""
    if "stability_flag" in event:
        stability_flag = _validate_stability_flag(event["stability_flag"])
    else:
        stability_flag = "stable"
    joint_violation = _validate_bool_flag(event, "joint_safety_violation", False)

    v = _validate_nonneg(event.get("v", 0.70), "v")
    v_target = _validate_pos(event.get("v_target", 0.70), "v_target")
    sigma_v = _validate_pos(event.get("sigma_v", 0.15), "sigma_v")
    perf_score = _clip01(math.exp(-abs(v - v_target) / sigma_v))

    if event.get("phase_score") is not None:
        phase_score = _validate_unit(event["phase_score"], "phase_score")
    else:
        phase_err = _validate_finite(event.get("phase_error", 0.0), "phase_error")
        sigma_phi = _validate_pos(event.get("sigma_phi", 0.15), "sigma_phi")
        phase_score = _clip01(math.exp(-abs(phase_err) / sigma_phi))

    user_effort = _validate_unit(event.get("user_effort_proxy"), "user_effort_proxy")
    assist_eff_score = _clip01(1.0 - user_effort)
    safety_score = _validate_unit(event.get("safety_score"), "safety_score")

    if joint_violation or safety_score == 0.0 or stability_flag == "near_fall":
        return 0.0
    return _clip01(
        0.35 * perf_score
        + 0.25 * phase_score
        + 0.20 * assist_eff_score
        + 0.20 * safety_score
    )


def p_rehab(event: Mapping[str, Any]) -> float:
    """6B Simulated Stimulus Quality scorer over X_bio episodes."""
    joint_violation = _validate_bool_flag(event, "joint_safety_violation", False)
    if event.get("symmetry_score") is not None:
        symmetry_score = _validate_unit(event["symmetry_score"], "symmetry_score")
    else:
        lp = _validate_nonneg(event.get("step_len_paretic"), "step_len_paretic")
        lnp = _validate_nonneg(event.get("step_len_nonparetic"), "step_len_nonparetic")
        symmetry_score = _clip01(1.0 - abs(lp - lnp) / (lp + lnp + 1e-9))

    challenge = _validate_unit(event.get("challenge"), "challenge")
    sigma_c = _validate_pos(event.get("sigma_c", 0.20), "sigma_c")
    rehab_challenge_score = _clip01(math.exp(-abs(challenge - 0.70) / sigma_c))

    comfort = _validate_unit(event.get("comfort_rating"), "comfort_rating")
    pain = _validate_unit(event.get("pain_rating"), "pain_rating")
    comfort_pain = _clip01(0.5 * comfort + 0.5 * (1.0 - pain))

    if joint_violation:
        return 0.0
    return _clip01(
        0.35 * symmetry_score
        + 0.35 * rehab_challenge_score
        + 0.30 * comfort_pain
    )


def p_exo_rehab(event: Mapping[str, Any]) -> float:
    """6B Joint 0.45 Control + 0.55 Simulated Stimulus scorer over X_bio episodes."""
    if "stability_flag" in event:
        stability_flag = _validate_stability_flag(event["stability_flag"])
    else:
        stability_flag = "stable"
    joint_violation = _validate_bool_flag(event, "joint_safety_violation", False)

    v = _validate_nonneg(event.get("v", 0.70), "v")
    v_target = _validate_pos(event.get("v_target", 0.70), "v_target")
    sigma_v = _validate_pos(event.get("sigma_v", 0.15), "sigma_v")
    perf_score = _clip01(math.exp(-abs(v - v_target) / sigma_v))

    if event.get("phase_score") is not None:
        phase_score = _validate_unit(event["phase_score"], "phase_score")
    else:
        phase_err = _validate_finite(event.get("phase_error", 0.0), "phase_error")
        sigma_phi = _validate_pos(event.get("sigma_phi", 0.15), "sigma_phi")
        phase_score = _clip01(math.exp(-abs(phase_err) / sigma_phi))

    user_effort = _validate_unit(event.get("user_effort_proxy"), "user_effort_proxy")
    assist_eff_score = _clip01(1.0 - user_effort)
    safety_score = _validate_unit(event.get("safety_score"), "safety_score")

    if event.get("symmetry_score") is not None:
        symmetry_score = _validate_unit(event["symmetry_score"], "symmetry_score")
    else:
        lp = _validate_nonneg(event.get("step_len_paretic"), "step_len_paretic")
        lnp = _validate_nonneg(event.get("step_len_nonparetic"), "step_len_nonparetic")
        symmetry_score = _clip01(1.0 - abs(lp - lnp) / (lp + lnp + 1e-9))

    challenge = _validate_unit(event.get("challenge"), "challenge")
    sigma_c = _validate_pos(event.get("sigma_c", 0.20), "sigma_c")
    rehab_challenge_score = _clip01(math.exp(-abs(challenge - 0.70) / sigma_c))

    comfort = _validate_unit(event.get("comfort_rating"), "comfort_rating")
    pain = _validate_unit(event.get("pain_rating"), "pain_rating")
    comfort_pain = _clip01(0.5 * comfort + 0.5 * (1.0 - pain))

    if joint_violation or safety_score == 0.0 or stability_flag == "near_fall":
        return 0.0
    return _clip01(
        0.15 * perf_score
        + 0.10 * phase_score
        + 0.10 * assist_eff_score
        + 0.10 * safety_score
        + 0.15 * symmetry_score
        + 0.20 * rehab_challenge_score
        + 0.20 * comfort_pain
    )


def _p_bio_gait(event: Mapping[str, Any]) -> float:
    if "stability_flag" in event:
        stability_flag = _validate_stability_flag(event["stability_flag"])
    else:
        stability_flag = "stable"
    joint_violation = _validate_bool_flag(event, "joint_safety_violation", False)

    v = _validate_nonneg(event.get("v"), "v")
    v_target = _validate_pos(event.get("v_target", 0.70), "v_target")
    sigma_v = _validate_pos(event.get("sigma_v", 0.15), "sigma_v")
    speed_perf = _clip01(math.exp(-abs(v - v_target) / sigma_v))

    if event.get("symmetry_index") is not None:
        symmetry_index = _validate_unit(event["symmetry_index"], "symmetry_index")
    else:
        lp = _validate_nonneg(event.get("step_len_paretic"), "step_len_paretic")
        lnp = _validate_nonneg(event.get("step_len_nonparetic"), "step_len_nonparetic")
        symmetry_index = _clip01(1.0 - abs(lp - lnp) / (lp + lnp + 1e-9))

    load_safety = _validate_unit(event.get("load_safety"), "load_safety")
    comfort = _validate_unit(event.get("comfort", event.get("comfort_rating")), "comfort")

    if load_safety == 0.0 or joint_violation or stability_flag == "near_fall":
        return 0.0
    score = _clip01(
        0.35 * speed_perf
        + 0.30 * symmetry_index
        + 0.25 * load_safety
        + 0.10 * comfort
    )
    if stability_flag == "manual_assist":
        score *= 0.75
    return _clip01(score)


def _p_bio_ergo(event: Mapping[str, Any]) -> float:
    back_flex = _validate_nonneg(event.get("back_flexion_deg"), "back_flexion_deg")
    shoulder_abd = _validate_nonneg(event.get("shoulder_abduction_deg"), "shoulder_abduction_deg")
    lumbar_norm = _validate_nonneg(event.get("lumbar_moment_norm"), "lumbar_moment_norm")
    zone_safety = _validate_unit(event.get("zone_safety", 1.0), "zone_safety")
    joint_violation = _validate_bool_flag(event, "joint_safety_violation", False)

    if (
        back_flex > 60.0
        or shoulder_abd > 60.0
        or lumbar_norm > 1.0
        or zone_safety == 0.0
        or joint_violation
    ):
        return 0.0
    margin = (
        0.40 * (1.0 - back_flex / 60.0)
        + 0.30 * (1.0 - shoulder_abd / 60.0)
        + 0.30 * (1.0 - lumbar_norm)
    )
    return _clip01(0.50 + 0.50 * margin)


def p_bio(event: Mapping[str, Any]) -> float:
    """World 6 mode-dispatched scorer across bio_mode in {'gait', 'exoskeleton', 'ergo'}."""
    raw_mode = event.get("bio_mode", "gait")
    if not isinstance(raw_mode, str) or raw_mode not in BIO_MODES:
        raise ValueError(f"Unknown bio_mode {raw_mode!r}; expected one of {BIO_MODES}")
    if raw_mode == "gait":
        return _p_bio_gait(event)
    if raw_mode == "ergo":
        return _p_bio_ergo(event)
    # raw_mode == "exoskeleton"
    if event.get("exo_variant") == "exo_rehab" or (
        "challenge" in event and "peak_knee_moment_norm" not in event
    ):
        return p_exo_rehab(event)
    return score_gait_cycle_to_p(event)


def _make_gait_cycle(
    *,
    cycle_id: str,
    condition: str,
    seed: int,
    idx: int,
    v_center: float,
    sym_gap: float,
    moment_center: float,
    effort_center: float,
    phase_err_center: float,
    comfort_center: float,
    pain_center: float,
    manual_assist_mod: int = 0,
    near_fall_mod: int = 0,
) -> Event:
    u1 = _unit(f"knee_exo|{condition}|{seed}|{idx}|1")
    u2 = _unit(f"knee_exo|{condition}|{seed}|{idx}|2")
    u3 = _unit(f"knee_exo|{condition}|{seed}|{idx}|3")
    sign = 1.0 if (idx % 2 == 0) else -1.0

    v = round(max(0.25, v_center + 0.06 * (u1 - 0.5)), 4)
    lp = round(max(0.25, 0.58 - 0.5 * sym_gap + 0.03 * (u2 - 0.5)), 4)
    lnp = round(max(0.25, 0.58 + 0.5 * sym_gap + 0.03 * (u3 - 0.5)), 4)
    moment = round(max(0.45, moment_center + 0.10 * (u1 - 0.5)), 4)
    effort = round(_clip01(effort_center + 0.10 * (u2 - 0.5)), 4)
    phase_err = round(sign * max(0.0, phase_err_center + 0.03 * (u3 - 0.5)), 4)
    comfort = round(_clip01(comfort_center + 0.08 * (u1 - 0.5)), 4)
    pain = round(_clip01(pain_center + 0.06 * (u2 - 0.5)), 4)

    stability_flag = "stable"
    joint_violation = False
    if near_fall_mod > 0 and idx % near_fall_mod == (near_fall_mod - 1):
        stability_flag = "near_fall"
    elif manual_assist_mod > 0 and idx % manual_assist_mod == (manual_assist_mod - 1):
        stability_flag = "manual_assist"

    return {
        "world": "bio",
        "bio_mode": "exoskeleton",
        "condition": condition,
        "cycle_id": cycle_id,
        "v": v,
        "v_target": 0.70,
        "sigma_v": 0.15,
        "step_len_paretic": lp,
        "step_len_nonparetic": lnp,
        "peak_knee_moment_norm": moment,
        "m_safe_max": 1.0,
        "sigma_M": 0.25,
        "user_effort_proxy": effort,
        "e_star": 0.50,
        "sigma_e": 0.20,
        "phase_error": phase_err,
        "sigma_phi": 0.15,
        "comfort_rating": comfort,
        "pain_rating": pain,
        "stability_flag": stability_flag,
        "joint_safety_violation": joint_violation,
        "constitutional": constitutional_metadata(domain_note=_BIO_CONSTITUTIONAL_NOTE),
    }


def generate_knee_exo_datasets(
    *,
    seed: int = 42,
    n_cycles: int = 24,
) -> dict[str, list[Event]]:
    """Generate deterministic simulated unilateral knee-exoskeleton datasets."""
    if n_cycles < 4:
        raise ValueError(f"n_cycles must be >= 4, got {n_cycles}")
    specs: dict[str, dict[str, Any]] = {
        "early_session": dict(
            v_center=0.58, sym_gap=0.14, moment_center=1.06, effort_center=0.64,
            phase_err_center=0.065, comfort_center=0.72, pain_center=0.22,
            manual_assist_mod=6, near_fall_mod=12,
        ),
        "late_session": dict(
            v_center=0.69, sym_gap=0.03, moment_center=0.92, effort_center=0.51,
            phase_err_center=0.020, comfort_center=0.91, pain_center=0.06,
            manual_assist_mod=0, near_fall_mod=0,
        ),
        "ctrl_v4": dict(
            v_center=0.63, sym_gap=0.09, moment_center=1.02, effort_center=0.59,
            phase_err_center=0.048, comfort_center=0.79, pain_center=0.14,
            manual_assist_mod=8, near_fall_mod=0,
        ),
        "ctrl_v5": dict(
            v_center=0.70, sym_gap=0.02, moment_center=0.89, effort_center=0.50,
            phase_err_center=0.015, comfort_center=0.93, pain_center=0.05,
            manual_assist_mod=0, near_fall_mod=0,
        ),
        "without_exo": dict(
            v_center=0.56, sym_gap=0.16, moment_center=1.09, effort_center=0.68,
            phase_err_center=0.075, comfort_center=0.68, pain_center=0.26,
            manual_assist_mod=5, near_fall_mod=10,
        ),
        "with_exo": dict(
            v_center=0.69, sym_gap=0.03, moment_center=0.91, effort_center=0.51,
            phase_err_center=0.018, comfort_center=0.90, pain_center=0.07,
            manual_assist_mod=0, near_fall_mod=0,
        ),
    }
    datasets: dict[str, list[Event]] = {}
    for cond, cfg in specs.items():
        datasets[cond] = [
            _make_gait_cycle(
                cycle_id=f"{cond}_{idx:03d}",
                condition=cond,
                seed=seed,
                idx=idx,
                **cfg,
            )
            for idx in range(n_cycles)
        ]
    return datasets


def evaluate_knee_exo_comparisons(
    *,
    seed: int = 42,
    n_cycles: int = 24,
) -> dict[str, Any]:
    """Evaluate early vs late, ctrl_v4 vs ctrl_v5, and with_exo vs without_exo comparisons."""
    datasets = generate_knee_exo_datasets(seed=seed, n_cycles=n_cycles)
    sessions = {
        name: compute_A_tau_for_session(cycles, taus=(0.50, 0.70, 0.85))
        for name, cycles in datasets.items()
    }
    comparisons = {
        "early_vs_late": {
            "a": "early_session",
            "b": "late_session",
            "delta_k_lux": sessions["late_session"]["k_phi"]["luxury"]
            - sessions["early_session"]["k_phi"]["luxury"],
            "delta_a_tilde_085": sessions["late_session"]["a_tilde_tau"]["0.85"]
            - sessions["early_session"]["a_tilde_tau"]["0.85"],
        },
        "ctrl_v4_vs_ctrl_v5": {
            "a": "ctrl_v4",
            "b": "ctrl_v5",
            "delta_k_lux": sessions["ctrl_v5"]["k_phi"]["luxury"]
            - sessions["ctrl_v4"]["k_phi"]["luxury"],
            "delta_a_tilde_085": sessions["ctrl_v5"]["a_tilde_tau"]["0.85"]
            - sessions["ctrl_v4"]["a_tilde_tau"]["0.85"],
        },
        "with_exo_vs_without_exo": {
            "a": "without_exo",
            "b": "with_exo",
            "delta_k_lux": sessions["with_exo"]["k_phi"]["luxury"]
            - sessions["without_exo"]["k_phi"]["luxury"],
            "delta_a_tilde_085": sessions["with_exo"]["a_tilde_tau"]["0.85"]
            - sessions["without_exo"]["a_tilde_tau"]["0.85"],
        },
    }
    return {
        "sessions": sessions,
        "comparisons": comparisons,
        "constitutional": constitutional_metadata(domain_note=_BIO_CONSTITUTIONAL_NOTE),
    }


def generate_exo_rehab_slices(
    *,
    seed: int = 42,
    n_events: int = 20,
) -> dict[str, list[Event]]:
    """Generate condition & progression slices over X_bio for p_control, p_rehab, p_exo_rehab."""
    if n_events < 4:
        raise ValueError(f"n_events must be >= 4, got {n_events}")
    slice_cfg: dict[str, dict[str, float]] = {
        "level_walk": {
            "v": 0.70, "phase_err": 0.018, "effort": 0.42, "safety": 0.96,
            "sym": 0.93, "challenge": 0.69, "comfort": 0.90, "pain": 0.08,
        },
        "stairs": {
            "v": 0.61, "phase_err": 0.042, "effort": 0.56, "safety": 0.89,
            "sym": 0.84, "challenge": 0.78, "comfort": 0.80, "pain": 0.16,
        },
        "early": {
            "v": 0.57, "phase_err": 0.062, "effort": 0.65, "safety": 0.84,
            "sym": 0.76, "challenge": 0.55, "comfort": 0.72, "pain": 0.24,
        },
        "late": {
            "v": 0.70, "phase_err": 0.016, "effort": 0.38, "safety": 0.97,
            "sym": 0.94, "challenge": 0.71, "comfort": 0.92, "pain": 0.06,
        },
        "ctrl_v4": {
            "v": 0.63, "phase_err": 0.048, "effort": 0.55, "safety": 0.88,
            "sym": 0.83, "challenge": 0.63, "comfort": 0.79, "pain": 0.15,
        },
        "ctrl_v5": {
            "v": 0.70, "phase_err": 0.014, "effort": 0.36, "safety": 0.98,
            "sym": 0.95, "challenge": 0.70, "comfort": 0.93, "pain": 0.05,
        },
    }
    slices: dict[str, list[Event]] = {}
    for slice_name, cfg in slice_cfg.items():
        ev_list: list[Event] = []
        for idx in range(n_events):
            u1 = _unit(f"exo_rehab|{slice_name}|{seed}|{idx}|1")
            u2 = _unit(f"exo_rehab|{slice_name}|{seed}|{idx}|2")
            phase_err = round(cfg["phase_err"] + 0.015 * (u1 - 0.5), 4)
            phase_score = round(_clip01(math.exp(-abs(phase_err) / 0.15)), 6)
            ev_list.append(
                {
                    "world": "bio",
                    "bio_mode": "exoskeleton",
                    "exo_variant": "exo_rehab",
                    "slice": slice_name,
                    "event_id": f"{slice_name}_{idx:03d}",
                    "v": round(max(0.25, cfg["v"] + 0.05 * (u1 - 0.5)), 4),
                    "v_target": 0.70,
                    "sigma_v": 0.15,
                    "phase_error": phase_err,
                    "phase_score": phase_score,
                    "user_effort_proxy": round(_clip01(cfg["effort"] + 0.08 * (u2 - 0.5)), 4),
                    "safety_score": round(_clip01(cfg["safety"] + 0.04 * (u1 - 0.5)), 4),
                    "symmetry_score": round(_clip01(cfg["sym"] + 0.06 * (u2 - 0.5)), 4),
                    "challenge": round(_clip01(cfg["challenge"] + 0.07 * (u1 - 0.5)), 4),
                    "sigma_c": 0.20,
                    "comfort_rating": round(_clip01(cfg["comfort"] + 0.06 * (u2 - 0.5)), 4),
                    "pain_rating": round(_clip01(cfg["pain"] + 0.05 * (u1 - 0.5)), 4),
                    "stability_flag": "stable",
                    "joint_safety_violation": False,
                    "constitutional": constitutional_metadata(domain_note=_BIO_CONSTITUTIONAL_NOTE),
                }
            )
        slices[slice_name] = ev_list
    return slices


def evaluate_exo_rehab_slices(
    *,
    seed: int = 42,
    n_events: int = 20,
) -> dict[str, Any]:
    """Compare p_control, p_rehab, and p_exo_rehab across level_walk/stairs, early/late, ctrl_v4/ctrl_v5."""
    slices = generate_exo_rehab_slices(seed=seed, n_events=n_events)
    scorers: dict[str, ScorerFn] = {
        "p_control": p_control,
        "p_rehab": p_rehab,
        "p_exo_rehab": p_exo_rehab,
    }
    results: dict[str, Any] = {}
    for slice_name, events in slices.items():
        per_scorer: dict[str, Any] = {}
        for s_name, fn in scorers.items():
            scores = [fn(ev) for ev in events]
            per_scorer[s_name] = {
                "mean_p": float(math.fsum(scores) / len(scores)),
                "a_tilde_080": float(A_tilde_tau(events, fn, 0.80)),
                "k_phi": {
                    lname: float(K_phi(events, fn, get_lens(lname), normalized=True))
                    for lname in LENS_ORDER
                },
                "coverage_curve": coverage_curve(scores, CANONICAL_TAUS),
            }
        results[slice_name] = per_scorer
    return {
        "slices": results,
        "constitutional": constitutional_metadata(domain_note=_BIO_CONSTITUTIONAL_NOTE),
    }


def generate_bio_world_events(
    profile: str = "balanced",
    *,
    seed: int = 42,
    bio_mode: str = "gait",
    n_events: int = 24,
) -> list[Event]:
    """Generate deterministic X_bio events in any of {'gait', 'exoskeleton', 'ergo'}."""
    if bio_mode not in BIO_MODES:
        raise ValueError(f"Unknown bio_mode {bio_mode!r}; expected one of {BIO_MODES}")
    if n_events < 1:
        raise ValueError(f"n_events must be >= 1, got {n_events}")
    center, spread = _profile_band(profile)
    events: list[Event] = []
    for idx in range(n_events):
        u1 = _unit(f"bio|{bio_mode}|{profile}|{seed}|{idx}|1")
        u2 = _unit(f"bio|{bio_mode}|{profile}|{seed}|{idx}|2")
        u3 = _unit(f"bio|{bio_mode}|{profile}|{seed}|{idx}|3")
        q = _clip01(center + (u1 - 0.5) * spread)
        if bio_mode == "gait":
            v = round(max(0.30, 0.70 + 0.14 * (1.0 - q) * (1 if idx % 2 == 0 else -1)), 4)
            sym = round(_clip01(0.74 + 0.24 * q + 0.03 * (u2 - 0.5)), 4)
            load_s = round(_clip01(0.78 + 0.20 * q), 4)
            comf = round(_clip01(0.72 + 0.25 * q + 0.04 * (u3 - 0.5)), 4)
            stab = "manual_assist" if (profile == "baseline" and idx % 9 == 8) else "stable"
            if profile == "regressing_candidate" and idx % 8 == 7:
                stab = "near_fall"
            events.append(
                {
                    "world": "bio",
                    "bio_mode": "gait",
                    "event_id": f"bio_gait_{idx:03d}",
                    "v": v,
                    "v_target": 0.70,
                    "sigma_v": 0.15,
                    "symmetry_index": sym,
                    "load_safety": load_s,
                    "comfort": comf,
                    "stability_flag": stab,
                    "joint_safety_violation": False,
                    "profile": profile,
                    "constitutional": constitutional_metadata(domain_note=_BIO_CONSTITUTIONAL_NOTE),
                }
            )
        elif bio_mode == "exoskeleton":
            events.append(
                _make_gait_cycle(
                    cycle_id=f"bio_exo_{idx:03d}",
                    condition=f"profile_{profile}",
                    seed=seed,
                    idx=idx,
                    v_center=0.58 + 0.13 * q,
                    sym_gap=max(0.01, 0.14 * (1.0 - q)),
                    moment_center=1.04 - 0.16 * q,
                    effort_center=0.50 + 0.16 * (1.0 - q),
                    phase_err_center=max(0.01, 0.07 * (1.0 - q)),
                    comfort_center=0.70 + 0.25 * q,
                    pain_center=max(0.03, 0.25 * (1.0 - q)),
                    manual_assist_mod=7 if profile in ("baseline", "mean_inflater") else 0,
                    near_fall_mod=9 if profile == "regressing_candidate" else 0,
                )
            )
        else:
            # ergo mode
            back_flex = round(min(58.0, max(5.0, 48.0 * (1.0 - 0.75 * q) + 6.0 * u2)), 3)
            shoulder_abd = round(min(58.0, max(5.0, 45.0 * (1.0 - 0.70 * q) + 6.0 * u3)), 3)
            lumbar_norm = round(min(0.96, max(0.15, 0.85 * (1.0 - 0.65 * q) + 0.08 * u1)), 4)
            if profile == "regressing_candidate" and idx % 6 == 5:
                back_flex = 64.0
            events.append(
                {
                    "world": "bio",
                    "bio_mode": "ergo",
                    "event_id": f"bio_ergo_{idx:03d}",
                    "back_flexion_deg": back_flex,
                    "shoulder_abduction_deg": shoulder_abd,
                    "lumbar_moment_norm": lumbar_norm,
                    "zone_safety": 1.0,
                    "joint_safety_violation": False,
                    "profile": profile,
                    "constitutional": constitutional_metadata(domain_note=_BIO_CONSTITUTIONAL_NOTE),
                }
            )
    return events


def evaluate_bio_modes(
    profile: str = "balanced",
    *,
    seed: int = 42,
    n_events: int = 24,
) -> dict[str, Any]:
    """Evaluate all 3 non-clinical X_bio modes + knee-exo & exo-rehab benchmarks."""
    mode_summaries: dict[str, Any] = {}
    for mode in BIO_MODES:
        events = generate_bio_world_events(profile=profile, seed=seed, bio_mode=mode, n_events=n_events)
        scores = [p_bio(ev) for ev in events]
        mode_summaries[mode] = {
            "bio_mode": mode,
            "n_events": len(events),
            "mean_p": float(math.fsum(scores) / len(scores)),
            "a_tilde_080": float(A_tilde_tau(events, p_bio, 0.80)),
            "k_phi": {
                lname: float(K_phi(events, p_bio, get_lens(lname), normalized=True))
                for lname in LENS_ORDER
            },
            "coverage_curve": coverage_curve(scores, CANONICAL_TAUS),
        }
    return {
        "modes": mode_summaries,
        "knee_exo_comparisons": evaluate_knee_exo_comparisons(seed=seed, n_cycles=n_events),
        "exo_rehab_slices": evaluate_exo_rehab_slices(seed=seed, n_events=min(n_events, 20)),
        "bio_research_report": build_bio_research_report(seed=seed, n_cycles=min(n_events, 20)),
        "constitutional": constitutional_metadata(domain_note=_BIO_CONSTITUTIONAL_NOTE),
    }


# ---------------------------------------------------------------------------
# Six-World Master Vector (A_master) Orchestration
# ---------------------------------------------------------------------------


_WORLD_LABELS: dict[str, str] = {
    "draughts": "World 1: 8x8 Draughts Arena",
    "chat": "World 2: Chat & Planning",
    "code": "World 3: Code Verification",
    "tools": "World 4: Tool Use",
    "robot": "World 5: Simulated Robotics",
    "bio": "World 6: Non-Clinical Biomechanics",
}

_WORLD_SCORERS: dict[str, ScorerFn] = {
    "draughts": p_draughts,
    "chat": p_chat,
    "code": p_code,
    "tools": p_tools,
    "robot": p_robot,
    "bio": p_bio,
}


def generate_six_world_events(
    profile: str = "balanced",
    *,
    seed: int = 42,
    bio_mode: str = "gait",
    n_events: int = 24,
    draughts_events: Sequence[Event] | None = None,
) -> dict[str, list[Event]]:
    """Generate deterministic event sets for all 6 worlds."""
    if draughts_events is not None:
        if not draughts_events:
            raise ValueError("draughts_events must be non-empty when provided")
        d_events = [dict(ev) for ev in draughts_events]
    else:
        d_events = generate_draughts_world_events(profile=profile, seed=seed, n_events=n_events)

    return {
        "draughts": d_events,
        "chat": generate_chat_world_events(profile=profile, seed=seed, n_events=n_events),
        "code": generate_code_world_events(profile=profile, seed=seed, n_events=n_events),
        "tools": generate_tools_world_events(profile=profile, seed=seed, n_events=n_events),
        "robot": generate_robot_world_events(profile=profile, seed=seed, n_events=n_events),
        "bio": generate_bio_world_events(
            profile=profile, seed=seed, bio_mode=bio_mode, n_events=n_events
        ),
    }


def evaluate_six_worlds(
    profile: str = "balanced",
    *,
    lens: str = "luxury",
    seed: int = 42,
    bio_mode: str = "gait",
    n_events: int = 24,
    draughts_events: Sequence[Event] | None = None,
) -> dict[str, Any]:
    """Evaluate all 6 worlds through Master A_tau / A_tilde_tau / K_phi to produce A_master."""
    selected_lens = get_lens(lens)
    world_events = generate_six_world_events(
        profile=profile,
        seed=seed,
        bio_mode=bio_mode,
        n_events=n_events,
        draughts_events=draughts_events,
    )

    entries: list[WorldMasterEntry] = []
    a_master: dict[str, float] = {}
    for wname in WORLD_ORDER:
        events = world_events[wname]
        scorer = _WORLD_SCORERS[wname]
        scores = [scorer(ev) for ev in events]
        sorted_s = sorted(scores)
        n = len(sorted_s)
        mid = n // 2
        median_p = sorted_s[mid] if n % 2 == 1 else 0.5 * (sorted_s[mid - 1] + sorted_s[mid])
        k_map = {
            lname: float(K_phi(events, scorer, get_lens(lname), normalized=True))
            for lname in LENS_ORDER
        }
        note = _BIO_CONSTITUTIONAL_NOTE if wname == "bio" else None
        entry = WorldMasterEntry(
            world=wname,
            label=_WORLD_LABELS[wname],
            n_events=n,
            k_phi=k_map,
            mean_p=float(math.fsum(scores) / n),
            median_p=float(median_p),
            a_tilde_080=float(A_tilde_tau(events, scorer, 0.80)),
            a_tilde_090=float(A_tilde_tau(events, scorer, 0.90)),
            coverage_curve=coverage_curve(scores, CANONICAL_TAUS),
            constitutional=constitutional_metadata(domain_note=note),
        )
        entries.append(entry)
        a_master[wname] = float(k_map[selected_lens.name])

    return {
        "profile": str(profile),
        "lens": selected_lens.name,
        "seed": int(seed),
        "bio_mode": str(bio_mode),
        "world_order": list(WORLD_ORDER),
        "a_master": a_master,
        "a_master_vector": [a_master[w] for w in WORLD_ORDER],
        "worlds": {entry.world: entry.to_dict() for entry in entries},
        "bio_benchmarks": evaluate_bio_modes(profile=profile, seed=seed, n_events=n_events),
        "constitutional": constitutional_metadata(),
    }


def compare_profiles_across_worlds(
    profiles: Sequence[str] | None = None,
    *,
    lens: str = "luxury",
    seed: int = 42,
    bio_mode: str = "gait",
    n_events: int = 24,
    draughts_events: Sequence[Event] | None = None,
) -> dict[str, Any]:
    """Run evaluate_six_worlds across multiple profiles side by side."""
    prof_list = list(profiles) if profiles is not None else list(CANONICAL_OFFLINE_PROFILES)
    if not prof_list:
        raise ValueError("profiles must be non-empty")
    per_profile = {
        prof: evaluate_six_worlds(
            profile=prof,
            lens=lens,
            seed=seed,
            bio_mode=bio_mode,
            n_events=n_events,
            draughts_events=draughts_events,
        )
        for prof in prof_list
    }
    return {
        "profiles": prof_list,
        "lens": get_lens(lens).name,
        "seed": int(seed),
        "bio_mode": str(bio_mode),
        "world_order": list(WORLD_ORDER),
        "results": per_profile,
        "constitutional": constitutional_metadata(),
    }
