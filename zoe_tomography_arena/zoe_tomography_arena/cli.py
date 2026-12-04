"""Unified CLI for Zoe Swellmark Behavioral Tomography & Draughts Arena."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Sequence

from .backends import CANONICAL_OFFLINE_PROFILES
from .decision_engine import run_decision_suite
from .draughts import run_draughts_arena
from .master_engine import (
    evaluate_resonance_trajectory,
    run_all_theorem_verifications,
    solve_capped_tsallis,
)
from .server import serve_studio
from .studio_builder import build_studio_data, write_studio_and_port_bundle
from .trait_lab import run_trait_lab
from .types import (
    CANONICAL_EQUATIONS,
    LENS_ORDER,
    NINE_SISTERS_COUNCIL,
    WORLD_ORDER,
    constitutional_metadata,
)
from .worlds import BIO_MODES, compare_profiles_across_worlds


def _parse_profiles(raw: str | None) -> list[str]:
    if not raw:
        return list(CANONICAL_OFFLINE_PROFILES)
    profiles = [p.strip() for p in raw.split(",") if p.strip()]
    if not profiles:
        raise ValueError("--profiles must contain at least one profile name")
    return profiles


def _parse_q_vector(raw: str | None) -> list[float] | None:
    if not raw:
        return None
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if len(parts) < 2:
        raise ValueError("--q must contain at least 2 numeric values")
    return [float(p) for p in parts]


def _emit_json(payload: Any) -> None:
    print(json.dumps(payload, indent=2, allow_nan=False))


def _cmd_run_worlds(args: argparse.Namespace) -> int:
    profiles = _parse_profiles(args.profiles)
    payload = compare_profiles_across_worlds(
        profiles=profiles,
        lens=args.lens,
        seed=args.seed,
        bio_mode=args.bio_mode,
    )
    if args.json:
        _emit_json(payload)
    else:
        print(f"6-World Master Vector (lens={payload['lens']}, bio_mode={payload['bio_mode']}, seed={args.seed}):")
        for prof in profiles:
            vec = payload["results"][prof]["a_master"]
            vec_str = " ".join(f"{w}={vec[w]:.3f}" for w in WORLD_ORDER)
            print(f"  {prof:20s} | {vec_str}")
    return 0


def _cmd_verify_theorems(args: argparse.Namespace) -> int:
    report = run_all_theorem_verifications()
    payload = report.to_dict()
    payload["seed"] = int(args.seed)
    if args.json:
        _emit_json(payload)
    else:
        print(f"Behavioral Tomography Formal Verification (passed={report.passed}):")
        print(
            f"  Prop 4.3: passed={report.prop_4_3['passed']}, "
            f"layer_cake_err={report.prop_4_3['layer_cake_max_error']:.2e}, "
            f"quad_err={report.prop_4_3['quadrature_max_error']:.2e}"
        )
        print(
            f"  Thm 4.5 : passed={report.thm_4_5['passed']}, "
            f"delta_1={report.thm_4_5['delta_1']:.4f}, "
            f"sandwich_violations={report.thm_4_5['sandwich_violations']}"
        )
        print(
            f"  Def4.6/4.7: passed={report.def_4_6_thm_4_7['passed']}, "
            f"d_W={report.def_4_6_thm_4_7['d_w']:.4f}, "
            f"fiber_d_W={report.def_4_6_thm_4_7['fiber_witness']['d_w']:.2e}"
        )
        print(f"  Rem 4.8 : passed={report.rem_4_8['passed']}")
    return 0


def _cmd_run_decision(args: argparse.Namespace) -> int:
    payload = run_decision_suite(seed=args.seed, lens=args.lens)
    if args.json:
        _emit_json(payload)
    else:
        rd = payload["router_decision"]
        print(
            f"Worked Slice ({payload['worked_slice_key']}): "
            f"selected={rd['selected_model']} (K_{payload['lens']}={rd['objective_k_phi']:.4f})"
        )
        for cand_id, rep in payload["release_gates"].items():
            print(
                f"  ReleaseGate {cand_id:20s}: approved={rep['approved']} "
                f"robust_autonomy={rep['robust_autonomy']:.4f}"
            )
    return 0


def _cmd_run_trait_lab(args: argparse.Namespace) -> int:
    profiles = _parse_profiles(args.profiles)
    report = run_trait_lab(profiles=profiles, seed=args.seed)
    payload = report.to_dict()
    payload["constitutional"] = constitutional_metadata()
    if args.json:
        _emit_json(payload)
    else:
        print(f"Trait Lab Standings (seed={args.seed}):")
        for row in report.overall_standings:
            print(
                f"  #{row['rank']} {row['model_id']:20s} ({row['archetype']}) | "
                f"composite={row['composite_score']:.2f} | clears={row['boss_clears']}/4"
            )
    return 0


def _cmd_run_draughts(args: argparse.Namespace) -> int:
    report = run_draughts_arena(
        matches=args.matches,
        depth=args.depth,
        max_plies=args.max_plies,
        seed=args.seed,
    )
    payload = report.to_dict()
    payload["constitutional"] = constitutional_metadata(
        domain_note="strategy_game_autonomy_evaluation_non_clinical"
    )
    if args.json:
        _emit_json(payload)
    else:
        sa = report.scorecard_a
        sb = report.scorecard_b
        print(
            f"1-vs-1 Dual-Evolving Draughts Arena ({args.matches} matches, depth={args.depth}, seed={args.seed}):"
        )
        print(
            f"  Agent A ({sa['style_label']}): W={sa['wins']} D={sa['draws']} L={sa['losses']} "
            f"K_lux={sa['k_phi']['luxury']:.4f} A_0.80={sa['a_tilde_080']:.4f}"
        )
        print(
            f"  Agent B ({sb['style_label']}): W={sb['wins']} D={sb['draws']} L={sb['losses']} "
            f"K_lux={sb['k_phi']['luxury']:.4f} A_0.80={sb['a_tilde_080']:.4f}"
        )
    return 0


def _cmd_eval_resonance(args: argparse.Namespace) -> int:
    q_vec = _parse_q_vector(args.q)
    report = evaluate_resonance_trajectory(
        text=args.text,
        q_init=q_vec,
        alpha=args.alpha,
        lam=args.lam,
        tau_max=args.tau_max,
        seed=args.seed,
    )
    payload = report.to_dict()
    if q_vec is not None:
        payload["policy_result"] = solve_capped_tsallis(
            q_vec,
            alpha=args.alpha,
            lam=args.lam,
            tau_max=args.tau_max,
        ).to_dict()
    if args.json:
        _emit_json(payload)
    else:
        print(
            f"Cross-Domain Poetic Resonance R(w): R_total={report.r_total:.4f}, "
            f"R_mean_100={report.r_mean_100:.2f}, crossovers={report.fast_map_crossovers}"
        )
        for st in report.trajectory_steps:
            print(
                f"  t={st['t']:02d} [{st['phase']:11s}] tau_max={st['tau_max']:.3f} "
                f"lam={st['lam']:.3f} K_band={st['k_band']:.4f} "
                f"kkt={st['kkt_max_residual']:.2e} gate={st['abstain_gate']}"
            )
    return 0


def _cmd_build_studio(args: argparse.Namespace) -> int:
    data = build_studio_data(seed=args.seed, matches=args.matches)
    paths = write_studio_and_port_bundle(
        data,
        root_dir=args.root_dir,
        seed=args.seed,
        matches=args.matches,
    )
    payload = {
        "status": "ok",
        "seed": int(args.seed),
        "matches": int(args.matches),
        "worlds": data["world_order"],
        "profiles": data["profiles"],
        "theorems_passed": bool(data["theorems"]["passed"]),
        "files": paths,
        "constitutional": data["constitutional"],
    }
    if args.json:
        _emit_json(payload)
    else:
        print(f"Built studio, port_bundle, and exports (seed={args.seed}, matches={args.matches}):")
        for k, v in paths.items():
            print(f"  {k}: {v}")
    return 0


def _cmd_serve(args: argparse.Namespace) -> int:
    root = Path(args.root_dir) if args.root_dir else Path(__file__).resolve().parent.parent
    target_dir = root / args.dir
    serve_studio(target_dir, host=args.host, port=args.port)
    return 0


def _cmd_council(args: argparse.Namespace) -> int:
    payload = {
        "project": "Zoe Swellmark Behavioral Tomography & Draughts Arena",
        "council": NINE_SISTERS_COUNCIL,
        "canonical_equations": CANONICAL_EQUATIONS,
        "constitutional": constitutional_metadata(),
    }
    if args.json:
        _emit_json(payload)
    else:
        roles = NINE_SISTERS_COUNCIL["role_assignments"]
        print("9-Sister Honeycomb Council:")
        lead = roles["lead"]
        print(f"  Lead    : {lead['name']} {tuple(lead['coords'])} ({lead['icon']}) - {lead['mandate']}")
        for sup in roles["support"]:
            print(f"  Support : {sup['name']} {tuple(sup['coords'])} ({sup['icon']}) - {sup['mandate']}")
        ver = roles["verifier"]
        print(f"  Verifier: {ver['name']} {tuple(ver['coords'])} ({ver['icon']}) - {ver['mandate']}")
        print(f"Equation: {CANONICAL_EQUATIONS['ascii']}")
        print(f"Constitutional: {json.dumps(constitutional_metadata())}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="zoe-tomography-arena",
        description="Zoe Swellmark Behavioral Tomography & Draughts Arena CLI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_worlds = sub.add_parser("run-worlds", help="Run 6-world Master A_tau / K_phi evaluation.")
    p_worlds.add_argument("--profiles", type=str, default=None)
    p_worlds.add_argument("--lens", choices=LENS_ORDER, default="luxury")
    p_worlds.add_argument("--bio-mode", choices=BIO_MODES, default="gait")
    p_worlds.add_argument("--seed", type=int, default=42)
    p_worlds.add_argument("--json", action="store_true")
    p_worlds.set_defaults(func=_cmd_run_worlds)

    p_thm = sub.add_parser("verify-theorems", help="Verify Prop 4.3, Thm 4.5, Def 4.6, Thm 4.7, Rem 4.8.")
    p_thm.add_argument("--seed", type=int, default=42)
    p_thm.add_argument("--json", action="store_true")
    p_thm.set_defaults(func=_cmd_verify_theorems)

    p_dec = sub.add_parser("run-decision", help="Run worked slice, BehaviorDrivenRouter, and ReleaseGate.")
    p_dec.add_argument("--seed", type=int, default=42)
    p_dec.add_argument("--lens", choices=LENS_ORDER, default="luxury")
    p_dec.add_argument("--json", action="store_true")
    p_dec.set_defaults(func=_cmd_run_decision)

    p_trait = sub.add_parser("run-trait-lab", help="Run 8-axis Trait Lab, Boss Fights, and Model Olympics.")
    p_trait.add_argument("--profiles", type=str, default=None)
    p_trait.add_argument("--seed", type=int, default=42)
    p_trait.add_argument("--json", action="store_true")
    p_trait.set_defaults(func=_cmd_run_trait_lab)

    p_dr = sub.add_parser("run-draughts", help="Run 1-vs-1 Dual-Evolving Draughts Autonomy Arena.")
    p_dr.add_argument("--matches", type=int, default=4)
    p_dr.add_argument("--depth", type=int, default=3)
    p_dr.add_argument("--max-plies", type=int, default=160)
    p_dr.add_argument("--seed", type=int, default=42)
    p_dr.add_argument("--json", action="store_true")
    p_dr.set_defaults(func=_cmd_run_draughts)

    p_res = sub.add_parser("eval-resonance", help="Evaluate Poetic Resonance R(w) and Bandpass p*.")
    p_res.add_argument(
        "--text",
        type=str,
        default="Quiet lanterns steady over cold water while craft holds shape",
    )
    p_res.add_argument("--alpha", type=float, default=1.75)
    p_res.add_argument("--lam", type=float, default=0.35)
    p_res.add_argument("--tau-max", type=float, default=0.35)
    p_res.add_argument("--q", type=str, default=None)
    p_res.add_argument("--seed", type=int, default=42)
    p_res.add_argument("--json", action="store_true")
    p_res.set_defaults(func=_cmd_eval_resonance)

    p_build = sub.add_parser("build-studio", help="Generate studio/, port_bundle/, and exports/.")
    p_build.add_argument("--root-dir", type=str, default=None)
    p_build.add_argument("--seed", type=int, default=42)
    p_build.add_argument("--matches", type=int, default=4)
    p_build.add_argument("--json", action="store_true")
    p_build.set_defaults(func=_cmd_build_studio)

    p_serve = sub.add_parser("serve", help="Serve studio/ or port_bundle/ on loopback HTTP.")
    p_serve.add_argument("--dir", choices=("studio", "port_bundle"), default="studio")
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
