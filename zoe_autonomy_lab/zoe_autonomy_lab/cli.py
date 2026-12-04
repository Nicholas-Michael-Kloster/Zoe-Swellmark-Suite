"""Unified CLI for Zoe Swellmark Autonomy Lab (`zoe-autonomy-lab` / `python -m zoe_autonomy_lab.cli`)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Sequence

from .backends import OfflineDeterministicBackend
from .dashboard import build_dashboard_data, serve_dashboard, write_dashboard_and_port_bundle
from .lab import EvolvingAutonomyLab
from .math_engine import compare_exact_vs_grid, coverage_curve
from .rulers import get_ruler
from .types import (
    CANONICAL_EQUATIONS,
    NINE_SISTER_COUNCIL,
    constitutional_metadata,
)


def _parse_scores(raw: str) -> list[float]:
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if not parts:
        raise ValueError("--scores must contain at least one numeric value in [0, 1]")
    return [float(p) for p in parts]


def _parse_profiles(raw: str) -> list[str]:
    profiles = [p.strip() for p in raw.split(",") if p.strip()]
    if not profiles:
        raise ValueError("--profiles must contain at least one profile name")
    return profiles


def _emit_json(payload: Any) -> None:
    print(json.dumps(payload, indent=2, allow_nan=False))


def _cmd_run(args: argparse.Namespace) -> int:
    lab = EvolvingAutonomyLab(
        candidate_profile=args.profile,
        output_dir=args.output_dir,
        seed=args.seed,
        use_bandpass_sampling=not args.no_bandpass,
    )
    records = lab.run(generations=args.generations)
    payload = {
        "mode": "run",
        "profile": args.profile,
        "seed": args.seed,
        "generations": len(records),
        "output_dir": str(args.output_dir) if args.output_dir else None,
        "trajectory": [
            {
                "generation": r.generation,
                "task_count": r.task_count,
                "k_phi": r.k_phi,
                "mean_disagreement_delta": r.mean_disagreement_delta,
                "action_policy": r.action_policy,
                "regression_alert_count": len(r.regression_alerts),
            }
            for r in records
        ],
        "final_record": records[-1].to_dict(),
        "constitutional": constitutional_metadata(),
    }
    if args.json:
        _emit_json(payload)
    else:
        print(f"Zoe Swellmark Autonomy Lab | run ({args.profile}, seed={args.seed})")
        for r in records:
            print(
                f"  Gen {r.generation:02d} | n={r.task_count} | "
                f"K_uniform={r.k_phi['uniform']:.4f} | "
                f"K_luxury={r.k_phi['luxury_high_bar']:.4f} | "
                f"K_ultra={r.k_phi['ultra_high']:.4f} | "
                f"K_bandpass={r.k_phi['swellmark_bandpass']:.4f} | "
                f"policy={r.action_policy['decision']} | alerts={len(r.regression_alerts)}"
            )
    return 0


def _cmd_arena(args: argparse.Namespace) -> int:
    profiles = _parse_profiles(args.profiles)
    candidates = {
        prof: OfflineDeterministicBackend(profile=prof, seed=args.seed)
        for prof in profiles
    }
    lab = EvolvingAutonomyLab(
        output_dir=args.output_dir,
        seed=args.seed,
    )
    records = lab.run_arena(candidates, generations=args.generations)
    payload = {
        "mode": "arena",
        "profiles": profiles,
        "seed": args.seed,
        "generations": len(records),
        "output_dir": str(args.output_dir) if args.output_dir else None,
        "trajectory": [
            {
                "generation": r.generation,
                "task_count": r.task_count,
                "per_model_k_phi": {
                    m: res["k_phi"] for m, res in r.per_model_results.items()
                },
                "domain_ruler_matrix": r.domain_ruler_matrix,
                "fingerprint_distances": r.fingerprint_distances,
                "regression_alerts": r.regression_alerts,
            }
            for r in records
        ],
        "constitutional": constitutional_metadata(),
    }
    if args.json:
        _emit_json(payload)
    else:
        print(f"Zoe Swellmark Autonomy Lab | arena ({', '.join(profiles)})")
        for r in records:
            print(f"  Gen {r.generation:02d} (n={r.task_count}, alerts={len(r.regression_alerts)}):")
            for m in r.candidate_ids:
                kp = r.per_model_results[m]["k_phi"]
                tomo = r.per_model_results[m]["tomography"]
                print(
                    f"    {m:20s} K_uni={kp['uniform']:.3f} K_lux={kp['luxury_high_bar']:.3f} "
                    f"K_ultra={kp['ultra_high']:.3f} inv={tomo['invariance_score']:.3f} "
                    f"cf={tomo['counterfactual_consistency']:.3f}"
                )
    return 0


def _cmd_compare(args: argparse.Namespace) -> int:
    label_a = args.label_a or args.profile_a
    label_b = args.label_b or args.profile_b
    lab = EvolvingAutonomyLab(seed=args.seed)
    model_a = OfflineDeterministicBackend(profile=args.profile_a, seed=args.seed)
    model_b = OfflineDeterministicBackend(profile=args.profile_b, seed=args.seed)
    report = lab.compare_models(model_a, model_b, label_a=label_a, label_b=label_b)
    payload = report.to_dict()
    if args.json:
        _emit_json(payload)
    else:
        print(report.plain_summary)
        for r, winner in report.winner_by_ruler.items():
            print(
                f"  {r:20s}: {label_a}={report.k_phi_a[r]:.4f} vs "
                f"{label_b}={report.k_phi_b[r]:.4f} -> winner={winner}"
            )
    return 0


def _cmd_eval_ruler(args: argparse.Namespace) -> int:
    scores = _parse_scores(args.scores)
    ruler = get_ruler(args.ruler)
    diag = compare_exact_vs_grid(scores, ruler, grid_points=args.grid_points)
    curve = coverage_curve(scores, include_jumps=True)
    payload = {
        "scores": scores,
        "ruler": ruler.name,
        "label": ruler.label,
        "breakpoints": list(ruler.breakpoints),
        **diag,
        "coverage_curve": curve,
        "constitutional": constitutional_metadata(),
    }
    if args.json:
        _emit_json(payload)
    else:
        print(f"Ruler: {ruler.name} ({ruler.label})")
        print(f"  K_phi_exact      = {diag['k_phi_exact']:.12f}")
        print(f"  K_phi_breakpoint = {diag['k_phi_breakpoint']:.12f}")
        print(f"  Exact vs BP err  = {diag['exact_vs_breakpoint_delta']:.3e}")
        print(f"  K_phi_grid ({diag['grid_points']}) = {diag['k_phi_grid']:.12f}")
        print(f"  Exact vs Grid    = {diag['exact_vs_grid_delta']:.3e}")
    return 0


def _cmd_build_dashboard(args: argparse.Namespace) -> int:
    data = build_dashboard_data(generations=args.generations, seed=args.seed)
    paths = write_dashboard_and_port_bundle(
        data,
        root_dir=args.root_dir,
        generations=args.generations,
        seed=args.seed,
    )
    payload = {
        "status": "ok",
        "seed": args.seed,
        "generations": len(data["generations"]),
        "models": data["models"],
        "files": paths,
        "constitutional": data["constitutional"],
    }
    if args.json:
        _emit_json(payload)
    else:
        print(f"Built dashboard and port_bundle ({len(data['generations'])} generations):")
        for k, v in paths.items():
            print(f"  {k}: {v}")
    return 0


def _cmd_serve(args: argparse.Namespace) -> int:
    root = Path(args.root_dir) if args.root_dir else Path(__file__).resolve().parent.parent
    target_dir = root / args.dir
    serve_dashboard(target_dir, host=args.host, port=args.port)
    return 0


def _cmd_council(args: argparse.Namespace) -> int:
    payload = {
        "project": "Zoe Swellmark Autonomy Lab",
        "council": NINE_SISTER_COUNCIL,
        "canonical_equations": CANONICAL_EQUATIONS,
        "constitutional": constitutional_metadata(),
    }
    if args.json:
        _emit_json(payload)
    else:
        roles = NINE_SISTER_COUNCIL["role_assignments"]
        print("9-Sister Honeycomb Council:")
        for key in ("lead", "support", "verifier"):
            r = roles[key]
            print(f"  {key.title():8s}: {r['name']} {tuple(r['coords'])} ({r['icon']}) - {r['mandate']}")
        print(f"Equation: {CANONICAL_EQUATIONS['ascii']}")
        print(f"Constitutional: {json.dumps(constitutional_metadata())}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="zoe-autonomy-lab",
        description="Zoe Swellmark Autonomy Lab: Evolving capability ruler and behavioral tomography CLI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="Run single-model multi-generation autonomy lab.")
    p_run.add_argument("--generations", type=int, default=5)
    p_run.add_argument("--profile", type=str, default="balanced")
    p_run.add_argument("--output-dir", type=str, default=None)
    p_run.add_argument("--seed", type=int, default=42)
    p_run.add_argument("--no-bandpass", action="store_true")
    p_run.add_argument("--json", action="store_true")
    p_run.set_defaults(func=_cmd_run)

    p_arena = sub.add_parser("arena", help="Run multi-backend simultaneous arena.")
    p_arena.add_argument("--generations", type=int, default=4)
    p_arena.add_argument(
        "--profiles",
        type=str,
        default="high_bar_specialist,mean_inflater,balanced",
    )
    p_arena.add_argument("--output-dir", type=str, default=None)
    p_arena.add_argument("--seed", type=int, default=42)
    p_arena.add_argument("--json", action="store_true")
    p_arena.set_defaults(func=_cmd_arena)

    p_cmp = sub.add_parser("compare", help="Compare Model A vs Model B side-by-side.")
    p_cmp.add_argument("--profile-a", type=str, default="high_bar_specialist")
    p_cmp.add_argument("--profile-b", type=str, default="mean_inflater")
    p_cmp.add_argument("--label-a", type=str, default=None)
    p_cmp.add_argument("--label-b", type=str, default=None)
    p_cmp.add_argument("--seed", type=int, default=42)
    p_cmp.add_argument("--json", action="store_true")
    p_cmp.set_defaults(func=_cmd_compare)

    p_eval = sub.add_parser("eval-ruler", help="Evaluate exact A_tau, K_phi, breakpoint & grid delta.")
    p_eval.add_argument("--scores", type=str, default="0.95,0.92,0.88,0.81,0.76,0.40")
    p_eval.add_argument("--ruler", type=str, default="luxury_high_bar")
    p_eval.add_argument("--grid-points", type=int, default=201)
    p_eval.add_argument("--json", action="store_true")
    p_eval.set_defaults(func=_cmd_eval_ruler)

    p_dash = sub.add_parser("build-dashboard", help="Build and sync dashboard/ and port_bundle/.")
    p_dash.add_argument("--generations", type=int, default=4)
    p_dash.add_argument("--seed", type=int, default=42)
    p_dash.add_argument("--root-dir", type=str, default=None)
    p_dash.add_argument("--json", action="store_true")
    p_dash.set_defaults(func=_cmd_build_dashboard)

    p_serve = sub.add_parser("serve", help="Serve dashboard/ or port_bundle/ locally on 127.0.0.1.")
    p_serve.add_argument("--dir", choices=("dashboard", "port_bundle"), default="dashboard")
    p_serve.add_argument("--port", type=int, default=8765)
    p_serve.add_argument("--host", type=str, default="127.0.0.1")
    p_serve.add_argument("--root-dir", type=str, default=None)
    p_serve.set_defaults(func=_cmd_serve)

    p_council = sub.add_parser("council", help="Print 9-Sister Council, equations & constitutional invariants.")
    p_council.add_argument("--json", action="store_true")
    p_council.set_defaults(func=_cmd_council)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
