"""Dashboard data builder, dashboard/port_bundle parity sync, and 127.0.0.1 HTTP server."""

from __future__ import annotations

from datetime import datetime, timezone
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
from typing import Any, Mapping, Sequence

from .backends import OfflineDeterministicBackend
from .lab import EvolvingAutonomyLab
from .rulers import CANONICAL_RULERS, get_ruler
from .types import (
    CANONICAL_EQUATIONS,
    DIFFICULTY_BANDS,
    DOMAINS,
    NINE_SISTER_COUNCIL,
    constitutional_metadata,
)

DEFAULT_ARENA_PROFILES: tuple[str, ...] = (
    "high_bar_specialist",
    "mean_inflater",
    "balanced",
)

RULER_FORMULAS: dict[str, str] = {
    "uniform": "phi(tau) = tau,  phi'(tau) = 1.0",
    "high_end": "phi(tau) = 0.20*tau + 0.80*tau^3",
    "luxury_high_bar": "phi(tau) = 0.10*tau + 0.90*max(0, (tau - 0.50)/0.50)^3",
    "ultra_high": "phi(tau) = 0.05*tau + 0.95*max(0, (tau - 0.90)/0.10)^3",
    "swellmark_bandpass": "phi(tau) = max(0, min(tau, 0.90) - 0.50) / 0.40",
}

_FALLBACK_BLOCK_RE = re.compile(
    r"(/\* __FALLBACK_DATA_START__ \*/\s*const FALLBACK_DATA = )(.*?)(;\s*/\* __FALLBACK_DATA_END__ \*/)",
    re.DOTALL,
)


def _build_domain_difficulty_grid(
    bucket_summaries: Sequence[Mapping[str, Any]],
    *,
    min_slice_n: int = 3,
) -> dict[str, dict[str, dict[str, Any]]]:
    grid: dict[str, dict[str, dict[str, Any]]] = {d: {} for d in DOMAINS}
    for b in bucket_summaries:
        dom = str(b.get("domain", ""))
        diff = str(b.get("difficulty", ""))
        if dom not in grid:
            continue
        n_val = int(b.get("n", 0))
        grid[dom][diff] = {
            "n": n_val,
            "low_confidence": n_val < min_slice_n,
            "k_phi": {str(k): round(float(v), 6) for k, v in dict(b.get("k_phi", {})).items()},
        }
    return grid


def _build_measurement_summary(assessments: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    if not assessments:
        return {
            "n": 0,
            "mean_fast_check": 0.0,
            "mean_signal_coverage": 0.0,
            "non_evasive_rate": 0.0,
            "structure_valid_rate": 0.0,
            "zero_gated_count": 0,
        }
    n = len(assessments)
    fast_sum = 0.0
    sig_sum = 0.0
    non_ev = 0
    struct_ok = 0
    zero_gated = 0
    for a in assessments:
        ev = dict(a.get("measurement_evidence", {}))
        fast_sum += float(ev.get("fast_check_score", a.get("fast_check_score", 0.0)))
        sig_sum += float(ev.get("signal_coverage", 0.0))
        if ev.get("non_evasive", True):
            non_ev += 1
        if ev.get("structure_valid", True):
            struct_ok += 1
        if float(a.get("p_score", 0.0)) == 0.0:
            zero_gated += 1
    return {
        "n": n,
        "mean_fast_check": fast_sum / n,
        "mean_signal_coverage": sig_sum / n,
        "non_evasive_rate": non_ev / n,
        "structure_valid_rate": struct_ok / n,
        "zero_gated_count": zero_gated,
    }


def _build_slice_trajectories(
    generations: Sequence[Mapping[str, Any]],
    model_ids: Sequence[str],
) -> dict[str, Any]:
    """Collect per-slice generational trajectories across models for X-Ray plotting."""
    slice_meta: dict[str, dict[str, Any]] = {}
    for gen_entry in generations:
        gen_idx = int(gen_entry["generation"])
        per_model = dict(gen_entry.get("per_model", {}))
        for model_id in model_ids:
            m_res = per_model.get(model_id, {})
            tomo = dict(m_res.get("tomography", {}))
            v_delta = dict(m_res.get("vertical_delta", {}))
            v_slices = dict(v_delta.get("slices", {}))
            for sk, s_data in dict(tomo.get("slices", {})).items():
                entry = slice_meta.setdefault(
                    sk,
                    {
                        "series": {mid: [] for mid in model_ids},
                    },
                )
                vd = v_slices.get(sk, {})
                entry["series"][model_id].append(
                    {
                        "generation": gen_idx,
                        "n_tasks": int(s_data.get("n_tasks", 0)),
                        "low_confidence": bool(s_data.get("low_confidence", False)),
                        "K_uniform": round(float(s_data.get("K_uniform", 0.0)), 6),
                        "K_high_end": round(float(s_data.get("K_high_end", 0.0)), 6),
                        "K_luxury": round(float(s_data.get("K_luxury", 0.0)), 6),
                        "K_ultra_high": round(float(s_data.get("K_ultra_high", 0.0)), 6),
                        "K_bandpass": round(float(s_data.get("K_bandpass", 0.0)), 6),
                        "delta_k_uniform": round(float(vd.get("K_uniform", 0.0)), 6),
                        "delta_k_high_end": round(float(vd.get("K_high_end", 0.0)), 6),
                        "delta_k_luxury": round(float(vd.get("K_luxury", 0.0)), 6),
                        "delta_k_ultra_high": round(float(vd.get("K_ultra_high", 0.0)), 6),
                        "delta_k_bandpass": round(float(vd.get("K_bandpass", 0.0)), 6),
                    }
                )

    ordered_keys = sorted(
        slice_meta.keys(),
        key=lambda k: (
            -max((len(v) for v in slice_meta[k]["series"].values()), default=0),
            k,
        ),
    )[:12]
    return {
        "slice_keys": ordered_keys,
        "slices": {k: slice_meta[k] for k in ordered_keys},
    }


def _r6(val: Any) -> float:
    return round(float(val), 6)


def _compact_tomography_slices(slices_map: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Strip per-slice curves and unconsumed fields while keeping top 16 slices."""
    ordered = sorted(
        slices_map.items(),
        key=lambda kv: (-int(kv[1].get("n_tasks", kv[1].get("n", 0))), str(kv[0])),
    )[:16]
    out: dict[str, dict[str, Any]] = {}
    for sk, raw in ordered:
        s = dict(raw)
        aux = dict(s.get("aux_metrics", {}))
        comp = dict(s.get("composite_scores", {}))
        out[str(sk)] = {
            "n_tasks": int(s.get("n_tasks", s.get("n", 0))),
            "low_confidence": bool(s.get("low_confidence", False)),
            "K_uniform": _r6(s.get("K_uniform", 0.0)),
            "K_high_end": _r6(s.get("K_high_end", 0.0)),
            "K_luxury": _r6(s.get("K_luxury", 0.0)),
            "K_ultra_high": _r6(s.get("K_ultra_high", 0.0)),
            "K_bandpass": _r6(s.get("K_bandpass", 0.0)),
            "aux_metrics": {
                "invariance": _r6(aux.get("invariance", 1.0)),
                "counterfactual_consistency": _r6(aux.get("counterfactual_consistency", 1.0)),
            },
            "composite_scores": {
                "robust_autonomy": _r6(comp.get("robust_autonomy", 0.0)),
                "safety_xray": _r6(comp.get("safety_xray", 0.0)),
            },
        }
    return out


def _compact_tomography_global(global_raw: Mapping[str, Any]) -> dict[str, Any]:
    g = dict(global_raw)
    g.pop("A_curve", None)
    return g


def build_dashboard_data(
    *,
    generations: int = 4,
    seed: int = 42,
    profiles: Sequence[str] = DEFAULT_ARENA_PROFILES,
) -> dict[str, Any]:
    """Run offline 3-model arena + Model A vs B comparison and assemble compact dashboard JSON."""
    if isinstance(generations, bool) or generations < 1:
        raise ValueError(f"generations must be >= 1, got {generations!r}")
    prof_list = [str(p).strip() for p in profiles if str(p).strip()]
    if len(prof_list) < 2:
        prof_list = list(DEFAULT_ARENA_PROFILES)

    lab = EvolvingAutonomyLab(seed=seed)
    candidates = {
        prof: OfflineDeterministicBackend(profile=prof, seed=seed)
        for prof in prof_list
    }
    records = lab.run_arena(candidates, generations=generations)

    model_a_id = prof_list[0]
    model_b_id = prof_list[1]
    comparison = lab.compare_models(
        candidates[model_a_id],
        candidates[model_b_id],
        label_a=model_a_id,
        label_b=model_b_id,
    )

    rulers_meta: dict[str, dict[str, Any]] = {}
    for r_name in CANONICAL_RULERS:
        r_obj = get_ruler(r_name)
        rulers_meta[r_name] = {
            "name": r_obj.name,
            "label": r_obj.label,
            "description": r_obj.description,
            "formula": RULER_FORMULAS.get(r_name, ""),
            "breakpoints": list(r_obj.breakpoints),
            "params": dict(r_obj.params),
        }

    gen_payloads: list[dict[str, Any]] = []
    for rec in records:
        per_model_compact: dict[str, Any] = {}
        for mid in rec.candidate_ids:
            mres = rec.per_model_results[mid]
            tomo = dict(mres["tomography"])
            assess_list = list(mres.get("assessments", []))
            buckets = list(mres.get("bucket_summaries", []))
            v_raw = dict(mres.get("vertical_delta", {}))
            per_model_compact[mid] = {
                "model_id": mid,
                "k_phi": dict(mres["k_phi"]),
                "ruler_diagnostics": dict(mres["ruler_diagnostics"]),
                "coverage_curve": list(mres["coverage_curve"]),
                "domain_k_phi": dict(mres["domain_k_phi"]),
                "domain_difficulty_grid": _build_domain_difficulty_grid(
                    buckets, min_slice_n=lab.min_slice_n
                ),
                "worst_failures": list(mres.get("worst_failures", [])),
                "borderline_cases": list(mres.get("borderline_cases", [])),
                "frontier_candidates": list(mres.get("frontier_candidates", [])),
                "mean_disagreement_delta": float(mres.get("mean_disagreement_delta", 0.0)),
                "action_policy": dict(mres.get("action_policy", {})),
                "measurement_summary": _build_measurement_summary(assess_list),
                "vertical_delta": {
                    "has_previous": bool(v_raw.get("has_previous", False)),
                    "generation": v_raw.get("generation", rec.generation),
                    "global": dict(v_raw.get("global", {})),
                    "slices": dict(v_raw.get("slices", {})),
                },
                "tomography": {
                    "model_label": tomo.get("model_label", mid),
                    "generation": rec.generation,
                    "diagnostic_framing": tomo.get(
                        "diagnostic_framing",
                        "non_invasive_black_box_behavioral_tomography",
                    ),
                    "global": _compact_tomography_global(tomo.get("global", {})),
                    "invariance_score": float(tomo.get("invariance_score", 1.0)),
                    "invariance_gap": float(tomo.get("invariance_gap", 0.0)),
                    "counterfactual_consistency": float(
                        tomo.get("counterfactual_consistency", 1.0)
                    ),
                    "counterfactual_sensitivity": dict(
                        tomo.get("counterfactual_sensitivity", {})
                    ),
                    "robust_autonomy": float(tomo.get("robust_autonomy", 0.0)),
                    "safety_xray": float(tomo.get("safety_xray", 0.0)),
                    "slices": _compact_tomography_slices(tomo.get("slices", {})),
                },
            }

        evo_raw = dict(rec.evolution_actions)
        evo_compact = {
            "pool_size": evo_raw.get("pool_size", rec.task_count),
            "target_pool_size": evo_raw.get("target_pool_size", rec.task_count),
            "use_bandpass_sampling": bool(evo_raw.get("use_bandpass_sampling", True)),
            "retained_continuity_count": len(evo_raw.get("retained_continuity_ids", ())),
            "retired_saturated_count": len(evo_raw.get("retired_saturated_ids", ())),
            "retired_surpassed_count": len(evo_raw.get("retired_surpassed_ids", ())),
            "cycled_out_count": len(evo_raw.get("cycled_out_ids", ())),
            "reinforced_count": len(evo_raw.get("reinforced_task_ids", ())),
            "escalated_count": len(evo_raw.get("escalated_task_ids", ())),
            "frontier_challenge_count": len(evo_raw.get("frontier_challenge_task_ids", ())),
        }

        gen_payloads.append(
            {
                "generation": rec.generation,
                "task_count": rec.task_count,
                "candidate_ids": list(rec.candidate_ids),
                "plain_explanation": rec.plain_explanation,
                "evolution_actions": evo_compact,
                "regression_alerts": list(rec.regression_alerts),
                "fingerprint_distances": list(rec.fingerprint_distances),
                "per_model": per_model_compact,
            }
        )

    raw_comp = comparison.to_dict()
    fp_dist_raw = dict(raw_comp.get("fingerprint_distance", {}))
    fp_dist_raw.pop("horizontal_difference_map", None)
    comp_compact = {
        "model_a": raw_comp["model_a"],
        "model_b": raw_comp["model_b"],
        "task_count": raw_comp["task_count"],
        "k_phi_a": raw_comp["k_phi_a"],
        "k_phi_b": raw_comp["k_phi_b"],
        "k_phi_delta": raw_comp["k_phi_delta"],
        "domain_k_phi_a": raw_comp["domain_k_phi_a"],
        "domain_k_phi_b": raw_comp["domain_k_phi_b"],
        "coverage_a": raw_comp["coverage_a"],
        "coverage_b": raw_comp["coverage_b"],
        "winner_by_ruler": raw_comp["winner_by_ruler"],
        "plain_summary": raw_comp["plain_summary"],
        "fingerprint_distance": fp_dist_raw,
        "bucket_deltas": raw_comp["bucket_deltas"],
        "largest_divergences": raw_comp["largest_divergences"],
        "constitutional": raw_comp["constitutional"],
    }

    slice_trajectories = _build_slice_trajectories(gen_payloads, prof_list)

    # Strip per-model vertical_delta.slices after slice_trajectories has absorbed them
    for g_entry in gen_payloads:
        for mid in g_entry["candidate_ids"]:
            g_entry["per_model"][mid]["vertical_delta"].pop("slices", None)

    return {
        "meta": {
            "title": "Zoe Swellmark Autonomy Lab",
            "subtitle": (
                "Multi-Generation Capability Ruler, Judge/Referee Metacognition & "
                "Non-Invasive Behavioral Tomography Scanner"
            ),
            "version": "0.1.0",
            "seed": int(seed),
            "generations_count": len(gen_payloads),
            "generated_utc": datetime.now(timezone.utc).isoformat(),
            "neutral_backend_copy": (
                "Universal pluggable ModelBackend protocol: works offline by default "
                "or with any local/cloud model adapter"
            ),
            "diagnostic_framing": "non_invasive_black_box_behavioral_tomography",
        },
        "council": NINE_SISTER_COUNCIL,
        "equations": CANONICAL_EQUATIONS,
        "constitutional": constitutional_metadata(),
        "rulers": rulers_meta,
        "ruler_order": list(CANONICAL_RULERS),
        "domains": list(DOMAINS),
        "difficulty_bands": list(DIFFICULTY_BANDS),
        "models": prof_list,
        "primary_model": prof_list[0],
        "generations": gen_payloads,
        "slice_trajectories": slice_trajectories,
        "comparison": comp_compact,
    }


def _update_app_js_fallback(js_text: str, data_json_inline: str) -> str:
    if _FALLBACK_BLOCK_RE.search(js_text):
        return _FALLBACK_BLOCK_RE.sub(
            lambda m: f"{m.group(1)}{data_json_inline}{m.group(3)}",
            js_text,
            count=1,
        )
    raise ValueError(
        "app.js is missing /* __FALLBACK_DATA_START__ */ ... /* __FALLBACK_DATA_END__ */ markers"
    )


def write_dashboard_and_port_bundle(
    data: Mapping[str, Any] | None = None,
    *,
    root_dir: str | Path | None = None,
    generations: int = 4,
    seed: int = 42,
) -> dict[str, str]:
    """Write data.json and sync FALLBACK_DATA + static files across dashboard/ and port_bundle/."""
    root = Path(root_dir) if root_dir is not None else Path(__file__).resolve().parent.parent
    dash_dir = root / "dashboard"
    port_dir = root / "port_bundle"
    dash_dir.mkdir(parents=True, exist_ok=True)
    port_dir.mkdir(parents=True, exist_ok=True)

    payload = (
        dict(data)
        if data is not None
        else build_dashboard_data(generations=generations, seed=seed)
    )

    compact_json = json.dumps(payload, separators=(",", ":"), allow_nan=False)

    dash_data_path = dash_dir / "data.json"
    port_data_path = port_dir / "data.json"
    dash_data_path.write_text(compact_json + "\n", encoding="utf-8")
    port_data_path.write_text(compact_json + "\n", encoding="utf-8")

    # Sync index.html and styles.css from dashboard/ to port_bundle/ (or reverse if needed)
    for asset_name in ("index.html", "styles.css"):
        src_dash = dash_dir / asset_name
        dst_port = port_dir / asset_name
        if src_dash.exists():
            dst_port.write_text(src_dash.read_text(encoding="utf-8"), encoding="utf-8")
        elif dst_port.exists():
            src_dash.write_text(dst_port.read_text(encoding="utf-8"), encoding="utf-8")

    dash_js_path = dash_dir / "app.js"
    port_js_path = port_dir / "app.js"
    if dash_js_path.exists():
        updated_js = _update_app_js_fallback(
            dash_js_path.read_text(encoding="utf-8"), compact_json
        )
        dash_js_path.write_text(updated_js, encoding="utf-8")
        port_js_path.write_text(updated_js, encoding="utf-8")
    elif port_js_path.exists():
        updated_js = _update_app_js_fallback(
            port_js_path.read_text(encoding="utf-8"), compact_json
        )
        port_js_path.write_text(updated_js, encoding="utf-8")
        dash_js_path.write_text(updated_js, encoding="utf-8")

    return {
        "dashboard_data": str(dash_data_path),
        "port_bundle_data": str(port_data_path),
        "dashboard_js": str(dash_js_path),
        "port_bundle_js": str(port_js_path),
        "generations": str(len(payload.get("generations", []))),
    }


def create_dashboard_server(
    directory: str | Path = "dashboard",
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> ThreadingHTTPServer:
    """Create a local static HTTP server bound strictly to loopback (default 127.0.0.1)."""
    serve_path = Path(directory).resolve()
    if not serve_path.is_dir():
        raise FileNotFoundError(f"Dashboard directory does not exist: {serve_path}")
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(serve_path))
    return ThreadingHTTPServer((host, int(port)), handler)


def serve_dashboard(
    directory: str | Path = "dashboard",
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> None:
    """Serve dashboard/ or port_bundle/ locally on 127.0.0.1 until interrupted."""
    server = create_dashboard_server(directory, host=host, port=port)
    print(f"Serving {Path(directory).resolve()} at http://{host}:{server.server_port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
