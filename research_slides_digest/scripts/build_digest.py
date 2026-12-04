#!/usr/bin/env python3
"""Deterministic CLI entrypoint for NuClide Research Slides Digest (M1 -> M2).

Runs:
1. M1 Swellmark selector (if output/slides_manifest.json is missing or --reselect is passed)
2. M2 OpenXML (.pptx) widescreen builder -> decks/*.pptx
3. M2 Zero-CDN fine-press web exporter -> web/*
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.pptx_builder import build_all_decks  # noqa: E402
from src.swellmark_selector import run_selector  # noqa: E402
from src.web_exporter import export_web_bundle  # noqa: E402


def build_digest(root: Path = PROJECT_ROOT, *, reselect: bool = False) -> dict[str, object]:
    config_path = root / "config" / "research_config.json"
    output_dir = root / "output"
    manifest_path = output_dir / "slides_manifest.json"
    decks_dir = root / "decks"
    web_dir = root / "web"

    if reselect or not manifest_path.is_file():
        sel_paths = run_selector(config_path=config_path, output_dir=output_dir)
        manifest_path = Path(sel_paths["manifest"])

    deck_paths = build_all_decks(manifest_path=manifest_path, decks_dir=decks_dir)
    web_res = export_web_bundle(
        manifest_path=manifest_path,
        decks_dir=decks_dir,
        web_dir=web_dir,
    )
    return {
        "manifest": manifest_path,
        "decks": deck_paths,
        "web": web_res,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build NuClide Research Slides Digest (.pptx + web).")
    parser.add_argument("--root", type=Path, default=PROJECT_ROOT, help="Project root directory")
    parser.add_argument(
        "--reselect",
        action="store_true",
        help="Re-run M1 Swellmark selector before building decks and web bundle",
    )
    args = parser.parse_args(argv)

    res = build_digest(args.root.resolve(), reselect=args.reselect)
    decks = res["decks"]
    web_res = res["web"]
    print(f"Manifest: {res['manifest']}")
    print(f"Built {len(decks)} .pptx decks in {args.root / 'decks'}")
    print(f"Exported web bundle to {web_res['index'].parent} ({len(web_res['decks'])} web decks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
