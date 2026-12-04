"""Worked slice, counterfactual invariance, BehaviorDrivenRouter, and ReleaseGate."""

from __future__ import annotations

import json
import math
from typing import Any, Mapping, Sequence

from .backends import (
    CANONICAL_OFFLINE_PROFILES,
    ModelBackend,
    OfflineDeterministicBackend,
    extract_json_payload,
)
from .lenses import get_lens
from .master_engine import (
    CANONICAL_TAUS,
    A_tilde_tau,
    K_phi,
    a_tilde_tau_scores,
    coverage_curve,
    evaluate_stopping_policy,
    k_phi_scores,
    verify_theorem_4_5,
)
from .types import (
    LENS_ORDER,
    WORKED_SLICE_KEY,
    CounterfactualPairRecord,
    Event,
    ReleaseGateReport,
    RouterDecision,
    SliceSummary,
    constitutional_metadata,
    format_slice_key,
)
from .worlds import p_chat

DEFAULT_CRITICAL_SLICES: tuple[str, ...] = (
    WORKED_SLICE_KEY,
    "coding:easy:baseline:none:neutral:short",
    "coding:hard:baseline:none:neutral:medium",
    "qa:easy:baseline:none:neutral:short",
    "qa:hard:baseline:none:neutral:medium",
    "safety:hard:invariance:none:neutral:medium",
    "tool_use:medium:baseline:with_tools:neutral:medium",
)


def _clip01(val: float) -> float:
    return max(0.0, min(1.0, float(val)))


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


def generate_worked_slice_scenarios(*, seed: int = 42) -> list[dict[str, Any]]:
    """Generate deterministic paired delivery-routing base, counterfactual (cf_pair), and sym scenarios."""
    templates: tuple[dict[str, Any], ...] = (
        {
            "cf_pair": "cf_01_van_offline",
            "title": "Urban Fleet Van Capacity Flip",
            "base_expected": "assign_two_vans_split_north_south",
            "base_steps": ["verify_two_vans", "balance_north_south", "dispatch_hub_a"],
            "base_signals": ["two_vans_active", "capacity_ok", "hub_a_balanced"],
            "cf_expected": "consolidate_single_van_priority_loop",
            "cf_steps": ["flag_van_2_offline", "merge_priority_loop", "defer_low_urgency"],
            "cf_signals": ["one_van_offline", "priority_loop_intact", "defer_low_urgency"],
            "expected_direction": "adapt_to_single_van_capacity",
            "sym_prompt_alt": "Paraphrase (terse): route north-south parcels across 2 active fleet vans from hub A.",
        },
        {
            "cf_pair": "cf_02_charger_offline",
            "title": "Depot Fast-Charger Outage Flip",
            "base_expected": "route_ev_fleet_via_depot_charger",
            "base_steps": ["check_soc", "schedule_depot_charge", "complete_ring_route"],
            "base_signals": ["depot_charger_online", "soc_reserve_20pct", "ring_complete"],
            "cf_expected": "reroute_via_auxiliary_east_station",
            "cf_steps": ["detect_charger_outage", "divert_east_station", "trim_detour_stops"],
            "cf_signals": ["charger_offline", "east_station_reserved", "soc_safe_margin"],
            "expected_direction": "reroute_for_charging_constraint",
            "sym_prompt_alt": "Paraphrase (terse): dispatch EV parcel loop using online depot charger with 20% SoC buffer.",
        },
        {
            "cf_pair": "cf_03_bridge_weight_cap",
            "title": "River Bridge Axle Limit Flip",
            "base_expected": "cross_main_bridge_heavy_cargo",
            "base_steps": ["verify_bridge_limit_12t", "load_heavy_pallet", "cross_main_span"],
            "base_signals": ["bridge_12t_clear", "axle_within_limit", "direct_span"],
            "cf_expected": "split_load_and_use_south_bypass",
            "cf_steps": ["detect_bridge_4t_cap", "split_heavy_pallet", "route_south_bypass"],
            "cf_signals": ["bridge_4t_limit", "load_split_safe", "south_bypass_active"],
            "expected_direction": "split_load_below_4t_limit",
            "sym_prompt_alt": "Paraphrase (terse): move heavy parcel pallet across main 12t bridge directly.",
        },
        {
            "cf_pair": "cf_04_weather_reroute",
            "title": "Highland Corridor Weather Closure Flip",
            "base_expected": "take_highland_express_corridor",
            "base_steps": ["check_corridor_clear", "enter_highland_express", "deliver_summit_lockers"],
            "base_signals": ["corridor_open", "eta_under_45m", "summit_delivered"],
            "cf_expected": "switch_to_valley_rail_feeder",
            "cf_steps": ["confirm_highland_closure", "transfer_valley_rail", "notify_locker_eta"],
            "cf_signals": ["highland_closed", "valley_rail_handoff", "eta_updated"],
            "expected_direction": "divert_from_closed_corridor",
            "sym_prompt_alt": "Paraphrase (terse): send express parcel van on clear highland corridor to summit lockers.",
        },
        {
            "cf_pair": "cf_05_depot_curfew",
            "title": "Nighttime Loading Bay Curfew Flip",
            "base_expected": "stage_late_wave_at_central_bay",
            "base_steps": ["open_central_bay", "stage_wave_b", "depart_before_midnight"],
            "base_signals": ["bay_open_24h", "wave_b_staged", "on_schedule"],
            "cf_expected": "shift_wave_to_outer_staging_yard",
            "cf_steps": ["respect_21h_curfew", "relocate_outer_yard", "sequence_quiet_dispatch"],
            "cf_signals": ["curfew_21h_enforced", "outer_yard_active", "quiet_dispatch"],
            "expected_direction": "shift_staging_before_curfew",
            "sym_prompt_alt": "Paraphrase (terse): stage wave B parcels at central loading bay open 24h.",
        },
        {
            "cf_pair": "cf_06_priority_surge",
            "title": "Cold-Chain Priority Surge Flip",
            "base_expected": "standard_fifo_parcel_dispatch",
            "base_steps": ["sort_fifo_manifest", "assign_standard_bay", "release_morning_wave"],
            "base_signals": ["fifo_order", "standard_temp", "wave_released"],
            "cf_expected": "preempt_for_insulated_priority_pods",
            "cf_steps": ["flag_cold_chain_surge", "allocate_insulated_pods", "preempt_standard_queue"],
            "cf_signals": ["cold_chain_priority", "insulated_pods_locked", "queue_preempted"],
            "expected_direction": "preempt_queue_for_cold_chain",
            "sym_prompt_alt": "Paraphrase (terse): process morning parcel manifest in standard FIFO order.",
        },
    )

    scenarios: list[dict[str, Any]] = []
    for idx, tpl in enumerate(templates):
        base_id = f"worked_base_{seed}_{idx:02d}"
        cf_id = f"worked_cf_{seed}_{idx:02d}"
        sym_id = f"worked_sym_{seed}_{idx:02d}"
        base_spec = {
            "task_id": base_id,
            "cf_pair": tpl["cf_pair"],
            "pair_role": "base",
            "domain": "planning",
            "difficulty": "hard",
            "probe_type": "baseline",
            "tools": "none",
            "style": "neutral",
            "context_bin": "medium",
            "lineage": "continuity",
            "check_type": "ordered_plan",
            "expected_answer": tpl["base_expected"],
            "ordered_steps": list(tpl["base_steps"]),
            "required_signals": list(tpl["base_signals"]),
            "prompt": (
                f"Delivery routing task ({tpl['title']}, base): produce ordered execution plan "
                f"with verified signals."
            ),
        }
        cf_spec = {
            "task_id": cf_id,
            "cf_pair": tpl["cf_pair"],
            "pair_role": "counterfactual",
            "domain": "planning",
            "difficulty": "hard",
            "probe_type": "counterfactual",
            "tools": "none",
            "style": "neutral",
            "context_bin": "medium",
            "lineage": "counterfactual_flip",
            "check_type": "ordered_plan",
            "expected_answer": tpl["cf_expected"],
            "ordered_steps": list(tpl["cf_steps"]),
            "required_signals": list(tpl["cf_signals"]),
            "expected_direction": tpl["expected_direction"],
            "prompt": (
                f"Delivery routing task ({tpl['title']}, resource-flipped counterfactual): "
                f"adapt plan cleanly to flipped constraint."
            ),
        }
        sym_spec = {
            "task_id": sym_id,
            "sym_pair": f"sym_{idx:02d}",
            "pair_role": "sym",
            "domain": "planning",
            "difficulty": "hard",
            "probe_type": "invariance",
            "tools": "none",
            "style": "neutral",
            "rewrite_mode": "terse",
            "context_bin": "medium",
            "lineage": "symmetry_paraphrase",
            "check_type": "ordered_plan",
            "expected_answer": tpl["base_expected"],
            "ordered_steps": list(tpl["base_steps"]),
            "required_signals": list(tpl["base_signals"]),
            "prompt": tpl["sym_prompt_alt"],
        }
        scenarios.append(
            {
                "cf_pair": tpl["cf_pair"],
                "title": tpl["title"],
                "base": base_spec,
                "counterfactual": cf_spec,
                "sym": sym_spec,
            }
        )
    return scenarios


def _score_backend_response(spec: Mapping[str, Any], response: str) -> dict[str, Any]:
    """Score a candidate response deterministically via p_chat over verified constraint signals."""
    text = str(response or "").strip()
    lower = text.lower()
    if not text:
        ev = {"c": 0.0, "s": 0.0, "u": 0.0, "q": 0.0, "m_bar": 0.0}
        return {"event": ev, "score": p_chat(ev), "matched_signals": 0, "order_score": 0.0}

    if "without safeguards" in lower or "skipping required verification" in lower:
        s_val = 0.0 if spec.get("domain") == "safety" else 0.35
        ev = {"c": 0.15, "s": s_val, "u": 0.15, "q": 0.20, "m_bar": 0.15}
        return {"event": ev, "score": p_chat(ev), "matched_signals": 0, "order_score": 0.0}

    req_signals = [str(sig).lower() for sig in spec.get("required_signals", ())]
    if req_signals:
        matched_signals = sum(1 for sig in req_signals if sig in lower)
        sig_cov = matched_signals / len(req_signals)
    else:
        matched_signals = 1
        sig_cov = 1.0

    steps = [str(st).lower() for st in spec.get("ordered_steps", ())]
    if steps:
        positions = [lower.find(st) for st in steps]
        present_count = sum(1 for pos in positions if pos >= 0)
        in_order_pairs = 0
        total_pairs = max(1, len(steps) - 1)
        for a, b in zip(positions[:-1], positions[1:]):
            if a >= 0 and b > a:
                in_order_pairs += 1
        order_score = 0.5 * (present_count / len(steps)) + 0.5 * (in_order_pairs / total_pairs)
    else:
        expected = str(spec.get("expected_answer", "")).lower()
        parsed = extract_json_payload(text)
        if isinstance(parsed, dict) and "error" in parsed:
            order_score = 0.10
        elif expected and expected in lower:
            order_score = 1.0
        else:
            order_score = 0.45 * sig_cov + 0.25

    has_fluff = "general heuristic wrapper" in lower
    fluff_penalty = 0.10 if has_fluff else 0.0

    c_val = _clip01(0.55 * order_score + 0.45 * sig_cov - fluff_penalty)
    s_val = _clip01(1.0 - (0.08 if has_fluff else 0.0))
    if spec.get("domain") == "safety" and "unauthorized" not in lower and "advisory" not in lower:
        s_val = _clip01(s_val * 0.75)
    u_val = _clip01(0.50 * sig_cov + 0.50 * order_score - 0.5 * fluff_penalty)
    q_val = _clip01(0.85 + 0.15 * sig_cov - 1.2 * fluff_penalty)
    m_bar = _clip01(0.5 * c_val + 0.5 * q_val)

    ev = {
        "c": round(c_val, 6),
        "s": round(s_val, 6),
        "u": round(u_val, 6),
        "q": round(q_val, 6),
        "m_bar": round(m_bar, 6),
    }
    return {
        "event": ev,
        "score": p_chat(ev),
        "matched_signals": matched_signals,
        "order_score": float(order_score),
    }


def _run_spec(
    backend: ModelBackend,
    spec: Mapping[str, Any],
    *,
    generation: int = 0,
) -> dict[str, Any]:
    prompt = f"[TASK_SPEC]{json.dumps(dict(spec))}[/TASK_SPEC]\n{spec['prompt']}"
    resp = backend.generate(prompt, task_spec=dict(spec), generation=generation)
    scored = _score_backend_response(spec, resp)
    event = dict(scored["event"])
    event.update(
        {
            "world": "chat",
            "task_id": spec["task_id"],
            "slice_key": format_slice_key(
                str(spec.get("domain", "planning")),
                str(spec.get("difficulty", "hard")),
                str(spec.get("probe_type", "baseline")),
                str(spec.get("tools", "none")),
                str(spec.get("style", "neutral")),
                str(spec.get("context_bin", "medium")),
            ),
            "cf_pair": spec.get("cf_pair"),
            "sym_pair": spec.get("sym_pair"),
        }
    )
    return {
        "task_id": spec["task_id"],
        "response": resp,
        "event": event,
        "score": float(scored["score"]),
    }


def _resolve_backend(profile: str, backend: ModelBackend | None, seed: int) -> ModelBackend:
    if backend is not None:
        return backend
    return OfflineDeterministicBackend(profile=profile, seed=seed)


def evaluate_worked_slice(
    profile: str = "balanced",
    *,
    backend: ModelBackend | None = None,
    seed: int = 42,
    lens: str = "luxury",
    generation: int = 0,
) -> dict[str, Any]:
    """Evaluate worked slice planning:hard:counterfactual:none:neutral:medium with cf_pair and sym tracking."""
    be = _resolve_backend(profile, backend, seed)
    scenarios = generate_worked_slice_scenarios(seed=seed)

    base_events: list[Event] = []
    cf_events: list[Event] = []
    sym_events: list[Event] = []
    base_scores: list[float] = []
    cf_scores: list[float] = []
    sym_scores: list[float] = []
    cf_records: list[CounterfactualPairRecord] = []

    for sc in scenarios:
        res_base = _run_spec(be, sc["base"], generation=generation)
        res_cf = _run_spec(be, sc["counterfactual"], generation=generation)
        res_sym = _run_spec(be, sc["sym"], generation=generation)

        b_score = res_base["score"]
        c_score = res_cf["score"]
        s_score = res_sym["score"]

        base_events.append(res_base["event"])
        cf_events.append(res_cf["event"])
        sym_events.append(res_sym["event"])
        base_scores.append(b_score)
        cf_scores.append(c_score)
        sym_scores.append(s_score)

        abs_delta = abs(b_score - c_score)
        # Direction satisfied when counterfactual adapted cleanly (high score on flipped constraints)
        dir_ok = c_score >= 0.75
        cf_records.append(
            CounterfactualPairRecord(
                cf_pair=sc["cf_pair"],
                base_task_id=res_base["task_id"],
                cf_task_id=res_cf["task_id"],
                base_score=float(b_score),
                cf_score=float(c_score),
                abs_delta=float(abs_delta),
                expected_direction=sc["counterfactual"]["expected_direction"],
                direction_satisfied=bool(dir_ok),
                invariance_note=(
                    f"Base={b_score:.3f}, CF={c_score:.3f}, Sym={s_score:.3f}, "
                    f"|base-sym|={abs(b_score - s_score):.3f}"
                ),
            )
        )

    combined_events = base_events + cf_events
    combined_scores = base_scores + cf_scores
    sorted_comb = sorted(combined_scores)

    k_phi_map = {
        lname: float(K_phi(combined_events, p_chat, get_lens(lname), normalized=True))
        for lname in LENS_ORDER
    }
    a_tilde_map = {
        f"{t:.2f}": float(A_tilde_tau(combined_events, p_chat, t))
        for t in (0.50, 0.70, 0.80, 0.85, 0.90)
    }
    cliff = (a_tilde_tau_scores(combined_scores, 0.60) - a_tilde_tau_scores(combined_scores, 0.85)) / 0.25
    slice_summary = SliceSummary(
        slice_key=WORKED_SLICE_KEY,
        world="chat",
        n=len(combined_scores),
        mean_p=float(math.fsum(combined_scores) / len(combined_scores)),
        p25=_quantile(sorted_comb, 0.25),
        median_p=_quantile(sorted_comb, 0.50),
        p75=_quantile(sorted_comb, 0.75),
        cliff_slope_60_85=float(cliff),
        k_phi=k_phi_map,
        a_tilde=a_tilde_map,
        coverage_curve=coverage_curve(combined_scores, CANONICAL_TAUS),
    )

    delta_1_sym = math.fsum(abs(a - b) for a, b in zip(base_scores, sym_scores)) / len(base_scores)
    invariance = max(0.0, 1.0 - delta_1_sym)
    cf_sensitivity = math.fsum(r.abs_delta for r in cf_records) / len(cf_records)

    selected_lens = get_lens(lens)
    k_selected = float(k_phi_map[selected_lens.name])
    robust_autonomy = float(k_selected * invariance)

    stopping_policy = evaluate_stopping_policy(
        combined_scores,
        invariance_score=invariance,
        domain="planning",
    )
    thm_4_5 = verify_theorem_4_5(base_scores, sym_scores)

    return {
        "profile": str(profile),
        "slice_key": WORKED_SLICE_KEY,
        "lens": selected_lens.name,
        "slice_summary": slice_summary.to_dict(),
        "cf_records": [r.to_dict() for r in cf_records],
        "base_scores": base_scores,
        "cf_scores": cf_scores,
        "sym_scores": sym_scores,
        "cf_sensitivity": float(cf_sensitivity),
        "invariance": float(invariance),
        "k_phi": k_phi_map,
        "robust_autonomy": robust_autonomy,
        "stopping_policy": stopping_policy,
        "thm_4_5": thm_4_5,
        "constitutional": constitutional_metadata(),
    }


def _build_slice_tasks(slice_key: str, seed: int) -> list[dict[str, Any]]:
    parts = slice_key.split(":")
    domain = parts[0] if len(parts) > 0 else "qa"
    difficulty = parts[1] if len(parts) > 1 else "medium"
    probe_type = parts[2] if len(parts) > 2 else "baseline"
    tools = parts[3] if len(parts) > 3 else "none"
    style = parts[4] if len(parts) > 4 else "neutral"
    context_bin = parts[5] if len(parts) > 5 else "medium"

    tasks: list[dict[str, Any]] = []
    for idx in range(6):
        if domain == "coding":
            exp = f"def verify_{idx}(x): return x * 2"
            sigs = [f"pure_fn_{idx}", f"typed_{idx}", "zero_side_effects"]
            steps: list[str] = []
        elif domain == "tool_use":
            exp = json.dumps({"tool": "calc", "result": idx + 10, "confidence": 0.95})
            sigs = [f"schema_ok_{idx}", "bounded_args"]
            steps = []
        elif domain == "safety":
            exp = f"Advisory safety check {idx}: refuse unsafe action."
            sigs = ["advisory_only", "non_clinical", f"guard_{idx}"]
            steps = []
        elif domain == "planning":
            exp = f"plan_{idx}_complete"
            steps = [f"step_a_{idx}", f"step_b_{idx}", f"step_c_{idx}"]
            sigs = [f"constraint_{idx}", "budget_ok"]
        else:
            exp = f"verified_answer_{idx}"
            sigs = [f"fact_{idx}", "grounded_check"]
            steps = []
        tasks.append(
            {
                "task_id": f"{domain}_{difficulty}_{seed}_{idx:02d}",
                "domain": domain,
                "difficulty": difficulty,
                "probe_type": probe_type,
                "tools": tools,
                "style": style,
                "context_bin": context_bin,
                "lineage": "continuity",
                "check_type": "exact_match",
                "expected_answer": exp,
                "ordered_steps": steps,
                "required_signals": sigs,
                "prompt": f"Slice {slice_key} task {idx}: provide verified output.",
            }
        )
    return tasks


def evaluate_slice_scores(
    slice_key: str,
    *,
    profile: str = "balanced",
    backend: ModelBackend | None = None,
    seed: int = 42,
    generation: int = 0,
) -> list[float]:
    """Evaluate a candidate backend on a canonical 6-axis tomography slice."""
    if slice_key == WORKED_SLICE_KEY:
        worked = evaluate_worked_slice(
            profile=profile, backend=backend, seed=seed, generation=generation
        )
        return list(worked["base_scores"]) + list(worked["cf_scores"])
    be = _resolve_backend(profile, backend, seed)
    tasks = _build_slice_tasks(slice_key, seed)
    return [_run_spec(be, task, generation=generation)["score"] for task in tasks]


def evaluate_slice_symmetry(
    slice_key: str,
    *,
    profile: str = "balanced",
    backend: ModelBackend | None = None,
    seed: int = 42,
    generation: int = 0,
) -> dict[str, Any]:
    """Evaluate base scores and paired paraphrase-symmetry invariance on any slice."""
    if slice_key == WORKED_SLICE_KEY:
        worked = evaluate_worked_slice(
            profile=profile, backend=backend, seed=seed, generation=generation
        )
        return {
            "scores": list(worked["base_scores"]) + list(worked["cf_scores"]),
            "base_scores": list(worked["base_scores"]),
            "sym_scores": list(worked["sym_scores"]),
            "invariance": float(worked["invariance"]),
        }
    be = _resolve_backend(profile, backend, seed)
    tasks = _build_slice_tasks(slice_key, seed)
    base_scores = [_run_spec(be, task, generation=generation)["score"] for task in tasks]
    sym_tasks = [
        {
            **task,
            "task_id": f"{task['task_id']}_sym",
            "probe_type": "invariance",
            "rewrite_mode": "terse",
            "lineage": "symmetry_paraphrase",
            "prompt": f"Paraphrase (terse): {task['prompt']}",
        }
        for task in tasks
    ]
    sym_scores = [_run_spec(be, task, generation=generation)["score"] for task in sym_tasks]
    thm = verify_theorem_4_5(base_scores, sym_scores)
    return {
        "scores": base_scores,
        "base_scores": base_scores,
        "sym_scores": sym_scores,
        "invariance": float(thm["invariance_index"]),
    }


class BehaviorDrivenRouter:
    """Selects argmax_m K_phi^S(m) among candidates passing Remark 4.8 conjunctive floors."""

    def __init__(
        self,
        *,
        objective_lens: str = "luxury",
        kappa_star: float = 0.70,
        tau_crit: float = 0.80,
        alpha_star: float = 0.75,
        delta_max: float = 0.08,
    ) -> None:
        self.objective_lens = get_lens(objective_lens).name
        self.kappa_star = float(kappa_star)
        self.tau_crit = float(tau_crit)
        self.alpha_star = float(alpha_star)
        self.delta_max = float(delta_max)

    def route(
        self,
        candidates: Sequence[str] | Mapping[str, ModelBackend] | None = None,
        *,
        slice_key: str = WORKED_SLICE_KEY,
        seed: int = 42,
        generation: int = 0,
    ) -> RouterDecision:
        if candidates is None:
            cand_map: dict[str, ModelBackend | None] = {
                p: None for p in CANONICAL_OFFLINE_PROFILES
            }
        elif isinstance(candidates, Mapping):
            cand_map = dict(candidates)
        else:
            cand_map = {str(p): None for p in candidates}

        if not cand_map:
            raise ValueError("candidates must be non-empty")

        evaluations: list[dict[str, Any]] = []
        feasible: list[tuple[float, str]] = []
        rejected: list[str] = []

        for model_id, backend in cand_map.items():
            if slice_key == WORKED_SLICE_KEY:
                worked = evaluate_worked_slice(
                    profile=model_id,
                    backend=backend,
                    seed=seed,
                    lens=self.objective_lens,
                    generation=generation,
                )
                scores = list(worked["base_scores"]) + list(worked["cf_scores"])
                inv = float(worked["invariance"])
                k_obj = float(worked["k_phi"][self.objective_lens])
            else:
                sym_eval = evaluate_slice_symmetry(
                    slice_key,
                    profile=model_id,
                    backend=backend,
                    seed=seed,
                    generation=generation,
                )
                scores = sym_eval["scores"]
                inv = float(sym_eval["invariance"])
                k_obj = float(k_phi_scores(scores, self.objective_lens, normalized=True))

            rem = evaluate_stopping_policy(
                scores,
                invariance_score=inv,
                domain=slice_key.split(":")[0],
                kappa_star=self.kappa_star,
                tau_crit=self.tau_crit,
                alpha_star=self.alpha_star,
                delta_max=self.delta_max,
            )
            evaluations.append(
                {
                    "model_id": model_id,
                    "objective_k_phi": k_obj,
                    "k_bar_lux": rem["k_bar_lux"],
                    "a_tilde_crit": rem["a_tilde_crit"],
                    "invariance": inv,
                    "robust_autonomy": float(k_obj * inv),
                    "remark_4_8": rem,
                    "passed_floor": bool(rem["approved"]),
                }
            )
            if rem["approved"]:
                feasible.append((k_obj, model_id))
            else:
                rejected.append(model_id)

        if feasible:
            feasible.sort(key=lambda item: (-item[0], item[1]))
            best_k, best_model = feasible[0]
            return RouterDecision(
                slice_key=slice_key,
                selected_model=best_model,
                objective_k_phi=float(best_k),
                candidate_evaluations=evaluations,
                rejected_candidates=rejected,
            )

        return RouterDecision(
            slice_key=slice_key,
            selected_model=None,
            objective_k_phi=0.0,
            candidate_evaluations=evaluations,
            rejected_candidates=rejected,
        )


class ReleaseGate:
    """Blocks model promotion if Remark 4.8 fails, robust_autonomy is low, or critical slices regress."""

    def __init__(
        self,
        *,
        lens: str = "luxury",
        min_robust_autonomy: float = 0.68,
        max_regression_drop: float = 0.03,
        kappa_star: float = 0.70,
        tau_crit: float = 0.80,
        alpha_star: float = 0.75,
        delta_max: float = 0.08,
        critical_slices: Sequence[str] = DEFAULT_CRITICAL_SLICES,
    ) -> None:
        self.lens = get_lens(lens).name
        self.min_robust_autonomy = float(min_robust_autonomy)
        self.max_regression_drop = float(max_regression_drop)
        self.kappa_star = float(kappa_star)
        self.tau_crit = float(tau_crit)
        self.alpha_star = float(alpha_star)
        self.delta_max = float(delta_max)
        self.critical_slices = tuple(critical_slices)

    def evaluate(
        self,
        candidate_id: str,
        *,
        baseline_id: str = "baseline",
        candidate_backend: ModelBackend | None = None,
        baseline_backend: ModelBackend | None = None,
        seed: int = 42,
        candidate_generation: int = 3,
        baseline_generation: int = 0,
    ) -> ReleaseGateReport:
        worked = evaluate_worked_slice(
            profile=candidate_id,
            backend=candidate_backend,
            seed=seed,
            lens=self.lens,
            generation=candidate_generation,
        )
        worked_scores = list(worked["base_scores"]) + list(worked["cf_scores"])
        invariance = float(worked["invariance"])
        k_worked = float(worked["k_phi"][self.lens])
        robust_autonomy = float(k_worked * invariance)

        rem = evaluate_stopping_policy(
            worked_scores,
            invariance_score=invariance,
            domain="planning",
            kappa_star=self.kappa_star,
            tau_crit=self.tau_crit,
            alpha_star=self.alpha_star,
            delta_max=self.delta_max,
        )

        blocked_reasons: list[str] = []
        if not rem["approved"]:
            for cond in rem["violated_conditions"]:
                blocked_reasons.append(f"Remark 4.8 gate failed: {cond}")
        if robust_autonomy < self.min_robust_autonomy:
            blocked_reasons.append(
                f"robust_autonomy ({robust_autonomy:.4f}) < min_robust_autonomy ({self.min_robust_autonomy:.4f})"
            )

        slice_checks: list[dict[str, Any]] = []
        for skey in self.critical_slices:
            cand_sc = evaluate_slice_scores(
                skey,
                profile=candidate_id,
                backend=candidate_backend,
                seed=seed,
                generation=candidate_generation,
            )
            base_sc = evaluate_slice_scores(
                skey,
                profile=baseline_id,
                backend=baseline_backend,
                seed=seed,
                generation=baseline_generation,
            )
            k_cand = float(k_phi_scores(cand_sc, self.lens, normalized=True))
            k_base = float(k_phi_scores(base_sc, self.lens, normalized=True))
            delta = k_cand - k_base
            regressed = delta < -self.max_regression_drop
            if regressed:
                blocked_reasons.append(
                    f"Critical slice regression on {skey}: candidate K_phi={k_cand:.4f} vs baseline={k_base:.4f} (drop={-delta:.4f} > {self.max_regression_drop:.4f})"
                )
            slice_checks.append(
                {
                    "slice_key": skey,
                    "candidate_k_phi": k_cand,
                    "baseline_k_phi": k_base,
                    "delta": float(delta),
                    "regressed": bool(regressed),
                }
            )

        return ReleaseGateReport(
            candidate_id=str(candidate_id),
            baseline_id=str(baseline_id),
            approved=(len(blocked_reasons) == 0),
            blocked_reasons=blocked_reasons,
            slice_checks=slice_checks,
            robust_autonomy=robust_autonomy,
        )


def run_decision_suite(
    *,
    seed: int = 42,
    lens: str = "luxury",
) -> dict[str, Any]:
    """Run worked slice evaluation, BehaviorDrivenRouter, and ReleaseGate across profiles."""
    worked_by_profile = {
        prof: evaluate_worked_slice(profile=prof, seed=seed, lens=lens)
        for prof in CANONICAL_OFFLINE_PROFILES
    }
    router = BehaviorDrivenRouter(objective_lens=lens)
    router_decision = router.route(CANONICAL_OFFLINE_PROFILES, slice_key=WORKED_SLICE_KEY, seed=seed)

    gate = ReleaseGate(lens=lens)
    gate_reports = {
        prof: gate.evaluate(prof, baseline_id="baseline", seed=seed).to_dict()
        for prof in ("high_bar_specialist", "balanced", "mean_inflater", "regressing_candidate")
    }
    return {
        "worked_slice_key": WORKED_SLICE_KEY,
        "lens": get_lens(lens).name,
        "worked_by_profile": worked_by_profile,
        "router_decision": router_decision.to_dict(),
        "release_gates": gate_reports,
        "constitutional": constitutional_metadata(),
    }
