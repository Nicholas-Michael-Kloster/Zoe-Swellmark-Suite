"""Studio data builder, cross-domain CSV/JSON exports, and studio/port_bundle parity sync."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path
import json
import re
from typing import Any, Mapping, Sequence

from .backends import CANONICAL_OFFLINE_PROFILES
from .decision_engine import run_decision_suite
from .draughts import DraughtsEngine, draughts_event_to_world_event, run_draughts_arena
from .lenses import get_lens
from .master_engine import evaluate_resonance_trajectory, run_all_theorem_verifications
from .trait_lab import run_trait_lab
from .types import (
    CANONICAL_EQUATIONS,
    CROSS_DOMAIN_SYNTHESIS_STAGES,
    LENS_ORDER,
    NINE_SISTERS_COUNCIL,
    WORLD_ORDER,
    DraughtsArenaReport,
    constitutional_metadata,
)
from .worlds import compare_profiles_across_worlds

_FALLBACK_BLOCK_RE = re.compile(
    r"(/\* __FALLBACK_DATA_START__ \*/\s*const FALLBACK_DATA = )(.*?)(;\s*/\* __FALLBACK_DATA_END__ \*/)",
    re.DOTALL,
)

DEFAULT_STUDIO_PROFILES: tuple[str, ...] = (
    "high_bar_specialist",
    "mean_inflater",
    "balanced",
    "safety_first",
    "baseline",
)

CROSS_DOMAIN_CSV_HEADER: tuple[str, ...] = (
    "stage_id",
    "stage_name",
    "mathematical_operator",
    "computational_implementation",
    "domain_bridge",
)

PORT_BUNDLE_README_TEXT = """# Zoe Swellmark Behavioral Tomography & Draughts Arena (Port Bundle)

Standalone zero-CDN static HTML/CSS/SVG/JS bundle with full `file://` parity.

## Included Files
- `index.html`: Zero-CDN studio shell with strict `'self'` Content Security Policy.
- `styles.css`: Dark Nocturnal and Light Daylight Vellum WCAG AA/AAA stylesheets.
- `app.js`: Vanilla JavaScript DOM/SVG renderer, interactive 8x8 Draughts engine, `X_bio` switcher, Theorem Inspector, Trait Lab, and Resonance `p*` panel with embedded `FALLBACK_DATA`.
- `data.json`: Exact serialized JSON payload matching `FALLBACK_DATA` byte-for-byte in structure.

## Usage
1. Open `index.html` directly in any modern browser via `file://` (100% offline parity).
2. Or serve locally on loopback via `python -m zoe_tomography_arena.cli serve --dir port_bundle --host 127.0.0.1 --port 8765`.

## Constitutional Scope
Strictly computational behavioral tomography, cognitive resonance modeling, non-clinical biomechanics research, and 8x8 strategy-game evaluation (`advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`, `sentience_claimed=False`, `zoe_clone_claimed=False`, `l5_agi_qualified=False`).
"""


def build_cross_domain_synthesis_exports(
    *,
    root_dir: str | Path | None = None,
) -> dict[str, str]:
    """Write exports/cross_domain_synthesis.csv and exports/cross_domain_synthesis.json."""
    root = Path(root_dir) if root_dir is not None else Path(__file__).resolve().parent.parent
    exports_dir = root / "exports"
    exports_dir.mkdir(parents=True, exist_ok=True)

    csv_path = exports_dir / "cross_domain_synthesis.csv"
    json_path = exports_dir / "cross_domain_synthesis.json"

    stages = [dict(stage) for stage in CROSS_DOMAIN_SYNTHESIS_STAGES]
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(CROSS_DOMAIN_CSV_HEADER))
        writer.writeheader()
        for row in stages:
            writer.writerow({k: row[k] for k in CROSS_DOMAIN_CSV_HEADER})

    json_payload = {
        "stages": stages,
        "constitutional": constitutional_metadata(
            domain_note="non_clinical_computational_creative_resonance_and_cognitive_modeling"
        ),
        "council": NINE_SISTERS_COUNCIL,
    }
    json_path.write_text(
        json.dumps(json_payload, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return {
        "csv": str(csv_path),
        "json": str(json_path),
    }


def _collect_draughts_world_events_from_report(report: DraughtsArenaReport) -> list[dict[str, Any]]:
    """Extract Master-compatible World 1 events from replay_games or fall back cleanly."""
    events: list[dict[str, Any]] = []
    for game in report.replay_games:
        m_idx = int(game.get("match_index", 0))
        prev_compact = str(game.get("initial_compact", ""))
        for frame in game.get("frames", []):
            events.append(
                {
                    "world": "draughts",
                    "event_id": f"arena_m{m_idx}_p{frame.get('ply', 0)}_{frame.get('player', 'A')}",
                    "pos_before": prev_compact,
                    "move": str(frame.get("notation", "")),
                    "pos_after": str(frame.get("compact", "")),
                    "meta": {
                        "loss_norm": float(frame.get("loss_norm", 0.0)),
                        "lambda": 2.5,
                        "phase": str(frame.get("phase", "opening")),
                        "motif": str(frame.get("motif", "quiet")),
                        "ply": int(frame.get("ply", 0)),
                        "player": str(frame.get("player", "A")),
                    },
                }
            )
            prev_compact = str(frame.get("compact", prev_compact))
    return events


def build_studio_data(
    *,
    seed: int = 42,
    matches: int = 4,
    depth: int = 3,
    max_plies: int = 160,
    lens: str = "luxury",
    bio_mode: str = "gait",
    profiles: Sequence[str] | None = None,
    draughts_report: DraughtsArenaReport | None = None,
) -> dict[str, Any]:
    """Build deterministic unified studio payload across all 6 worlds, theorems, Trait Lab, Draughts & Resonance."""
    prof_list = [str(p).strip() for p in (profiles or DEFAULT_STUDIO_PROFILES) if str(p).strip()]
    if not prof_list:
        prof_list = list(CANONICAL_OFFLINE_PROFILES)

    resolved_lens = get_lens(lens)
    report_draughts = (
        draughts_report
        if draughts_report is not None
        else run_draughts_arena(matches=matches, depth=depth, max_plies=max_plies, seed=seed)
    )
    live_draughts_events = _collect_draughts_world_events_from_report(report_draughts)

    worlds_comp = compare_profiles_across_worlds(
        profiles=prof_list,
        lens=resolved_lens.name,
        seed=seed,
        bio_mode=bio_mode,
        n_events=24,
    )
    # Attach live arena draughts telemetry for comparison alongside profile benchmarks
    if live_draughts_events and "balanced" in worlds_comp["results"]:
        live_sample = live_draughts_events[:48]
        live_world = compare_profiles_across_worlds(
            profiles=["balanced"],
            lens=resolved_lens.name,
            seed=seed,
            bio_mode=bio_mode,
            n_events=24,
            draughts_events=live_sample,
        )
        worlds_comp["live_arena_draughts_entry"] = live_world["results"]["balanced"]["worlds"]["draughts"]

    theorems_report = run_all_theorem_verifications().to_dict()
    decision_suite = run_decision_suite(seed=seed, lens=resolved_lens.name)
    trait_report = run_trait_lab(profiles=prof_list, seed=seed).to_dict()
    resonance_report = evaluate_resonance_trajectory(seed=seed).to_dict()

    lenses_meta = {
        lname: get_lens(lname).to_dict()
        for lname in LENS_ORDER
    }

    init_board = DraughtsEngine.initial_board()
    init_legal = [mv.to_dict() for mv in DraughtsEngine.legal_moves(init_board)]

    return {
        "meta": {
            "title": "Zoe Swellmark Behavioral Tomography & Draughts Arena",
            "subtitle": (
                "6-World Master A_tau(p) / K_phi Ruler, Formal Behavioral Tomography, "
                "Trait Lab, 1-vs-1 Dual-Evolving Draughts & Poetic Resonance Bandpass"
            ),
            "version": "0.1.0",
            "seed": int(seed),
            "matches": int(matches),
            "default_lens": resolved_lens.name,
            "default_bio_mode": str(bio_mode),
            "generated_utc": datetime.now(timezone.utc).isoformat(),
            "neutral_backend_copy": (
                "Universal pluggable ModelBackend protocol: deterministic offline out of the box "
                "or adaptable to any local or remote HTTP model endpoint."
            ),
            "diagnostic_framing": "non_clinical_computational_behavioral_tomography_and_strategy_game_evaluation",
        },
        "council": NINE_SISTERS_COUNCIL,
        "equations": CANONICAL_EQUATIONS,
        "constitutional": constitutional_metadata(),
        "lens_order": list(LENS_ORDER),
        "lenses": lenses_meta,
        "world_order": list(WORLD_ORDER),
        "profiles": prof_list,
        "worlds_comparison": worlds_comp,
        "theorems": theorems_report,
        "decision": decision_suite,
        "trait_lab": trait_report,
        "draughts": {
            **report_draughts.to_dict(),
            "initial_board": init_board.to_dict(),
            "initial_legal_moves": init_legal,
        },
        "resonance": resonance_report,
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


def write_studio_and_port_bundle(
    data: Mapping[str, Any] | None = None,
    *,
    root_dir: str | Path | None = None,
    seed: int = 42,
    matches: int = 4,
    depth: int = 3,
    max_plies: int = 160,
) -> dict[str, str]:
    """Write exports/, studio/data.json, update FALLBACK_DATA in app.js, and sync port_bundle/."""
    root = Path(root_dir) if root_dir is not None else Path(__file__).resolve().parent.parent
    studio_dir = root / "studio"
    port_dir = root / "port_bundle"
    studio_dir.mkdir(parents=True, exist_ok=True)
    port_dir.mkdir(parents=True, exist_ok=True)

    export_paths = build_cross_domain_synthesis_exports(root_dir=root)

    payload = (
        dict(data)
        if data is not None
        else build_studio_data(seed=seed, matches=matches, depth=depth, max_plies=max_plies)
    )
    compact_json = json.dumps(payload, separators=(",", ":"), allow_nan=False)

    studio_data_path = studio_dir / "data.json"
    port_data_path = port_dir / "data.json"
    studio_data_path.write_text(compact_json + "\n", encoding="utf-8")
    port_data_path.write_text(compact_json + "\n", encoding="utf-8")

    for asset_name in ("index.html", "styles.css"):
        src_studio = studio_dir / asset_name
        dst_port = port_dir / asset_name
        if src_studio.exists():
            dst_port.write_text(src_studio.read_text(encoding="utf-8"), encoding="utf-8")
        elif dst_port.exists():
            src_studio.write_text(dst_port.read_text(encoding="utf-8"), encoding="utf-8")

    studio_js_path = studio_dir / "app.js"
    port_js_path = port_dir / "app.js"
    if studio_js_path.exists():
        updated_js = _update_app_js_fallback(
            studio_js_path.read_text(encoding="utf-8"), compact_json
        )
        studio_js_path.write_text(updated_js, encoding="utf-8")
        port_js_path.write_text(updated_js, encoding="utf-8")
    elif port_js_path.exists():
        updated_js = _update_app_js_fallback(
            port_js_path.read_text(encoding="utf-8"), compact_json
        )
        port_js_path.write_text(updated_js, encoding="utf-8")
        studio_js_path.write_text(updated_js, encoding="utf-8")

    port_readme_path = port_dir / "README.md"
    if not port_readme_path.exists():
        port_readme_path.write_text(PORT_BUNDLE_README_TEXT, encoding="utf-8")

    return {
        "exports_csv": export_paths["csv"],
        "exports_json": export_paths["json"],
        "studio_data": str(studio_data_path),
        "port_bundle_data": str(port_data_path),
        "studio_js": str(studio_js_path),
        "port_bundle_js": str(port_js_path),
        "port_bundle_readme": str(port_readme_path),
    }
