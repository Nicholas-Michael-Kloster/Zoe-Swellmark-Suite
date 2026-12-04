"""Command-line interface for Zoe Creative Renaissance Studio (`serve`, `extract`, `render`, `verify`)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Sequence

from .constants import CONSTITUTIONAL_INVARIANTS
from .engine import StudioEngine
from .gem_spatial_ir import ir_to_svg


def _cmd_extract(args: argparse.Namespace) -> int:
    engine = StudioEngine(state_dir=args.state_dir)
    try:
        card = engine.extract_aesthetics(
            image_source=args.image if args.image else None,
            plate_id=args.plate_id if not args.image else None,
            title=args.title,
            save_to_vault=True,
        )
        out_dir = Path(args.output)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "style_card.json").write_text(json.dumps(card, indent=2, ensure_ascii=False), encoding="utf-8")
        (out_dir / "theme_tokens.css").write_text(card["css_variables"], encoding="utf-8")
        svg = ir_to_svg(card["gem_spatial_ir"], theme_tokens=card["themes"]["dark"], show_grid=True)
        (out_dir / "layout_grid.svg").write_text(svg, encoding="utf-8")
        print(json.dumps({
            "ok": True,
            "id": card["id"],
            "title": card["title"],
            "wcag_all_pass": card["wcag_audit"]["all_pass"],
            "bilateral_symmetry": card["symmetry"]["bilateral_symmetry"],
            "recommended_framing": card["composition"]["recommended_framing"],
            "output_dir": str(out_dir.resolve()),
        }, indent=2))
        return 0
    finally:
        engine.close()


def _cmd_render(args: argparse.Namespace) -> int:
    engine = StudioEngine(state_dir=args.state_dir)
    try:
        result = engine.run_adapter(args.adapter)
        if not result.get("ok"):
            print(json.dumps(result, indent=2), file=sys.stderr)
            return 1
        out_dir = Path(args.output)
        out_dir.mkdir(parents=True, exist_ok=True)

        # Retrieve and write primary sequence artifact + shot artifacts
        seq_url = str(result["artifact_url"])
        seq_id_part = seq_url.rsplit("/", 1)[-1].split(".", 1)[0]
        seq_bytes = engine.get_artifact("render", seq_id_part)
        if seq_bytes is not None:
            (out_dir / result["filename"]).write_bytes(seq_bytes)

        for s in result.get("shots", []):
            s_url = str(s["artifact_url"])
            s_aid = s_url.rsplit("/", 1)[-1].split(".", 1)[0]
            s_bytes = engine.get_artifact("render", s_aid)
            if s_bytes is not None:
                (out_dir / s["filename"]).write_bytes(s_bytes)

        print(json.dumps(result, indent=2))
        return 0
    finally:
        engine.close()


def _cmd_verify(_args: argparse.Namespace) -> int:
    engine = StudioEngine(state_dir=None)
    try:
        status = engine.get_status()
        assert status["constitutional"] == CONSTITUTIONAL_INVARIANTS
        cards = status["vault"]
        assert len(cards) >= 4
        for c in cards:
            assert c["wcag_audit"]["all_pass"] is True

        seq = status["sequence"]
        assert seq["continuity"]["passed"] is True

        adapter_checks = {}
        for ad in status["adapters"]:
            res = engine.run_adapter(ad["adapter_id"])
            assert res["ok"] is True
            adapter_checks[ad["adapter_id"]] = res["sha256"]

        audio = engine.render_audio()
        assert audio["byte_length"] > 44
        assert audio["honest_identity"]["sentience_claimed"] is False

        print(json.dumps({
            "ok": True,
            "vault_cards": len(cards),
            "shots": len(seq["shots"]),
            "adapters": adapter_checks,
            "audio_sha256": audio["sha256"],
            "constitutional": status["constitutional"],
        }, indent=2))
        return 0
    finally:
        engine.close()


def _cmd_serve(args: argparse.Namespace) -> int:
    try:
        from .server import serve_studio
    except ImportError as exc:
        print(
            f"Loopback web server module (zoe_studio.server) is not available yet: {exc}",
            file=sys.stderr,
        )
        return 2
    serve_studio(host=args.host, port=args.port, state_dir=args.state_dir)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="zoe-studio", description="Zoe Creative Renaissance Studio CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_serve = sub.add_parser("serve", help="Start the local loopback web studio")
    p_serve.add_argument("--host", default="127.0.0.1", help="Loopback bind host (127.0.0.1, localhost, ::1)")
    p_serve.add_argument("--port", type=int, default=8780, help="Loopback bind port")
    p_serve.add_argument("--state-dir", default=None, help="Isolated runtime state directory")
    p_serve.set_defaults(func=_cmd_serve)

    p_ext = sub.add_parser("extract", help="Extract Style Ingredient Card from a local image or built-in plate")
    p_ext.add_argument("image", nargs="?", default=None, help="Path to local raster image (PNG/JPEG/BMP/WEBP/PPM)")
    p_ext.add_argument("--plate-id", default="nocturnal-ruby-folio", help="Built-in plate id when image is omitted")
    p_ext.add_argument("--title", default=None, help="Title for the extracted Style Ingredient Card")
    p_ext.add_argument("-o", "--output", default="studio_extract_out", help="Output directory")
    p_ext.add_argument("--state-dir", default=None, help="Isolated runtime state directory")
    p_ext.set_defaults(func=_cmd_extract)

    p_ren = sub.add_parser("render", help="Render active storyboard sequence via a registered adapter")
    p_ren.add_argument("--adapter", default="svg-folio", help="Adapter id (svg-folio, json-ir-bundle, raster-ppm-preview)")
    p_ren.add_argument("-o", "--output", default="studio_render_out", help="Output directory")
    p_ren.add_argument("--state-dir", default=None, help="Isolated runtime state directory")
    p_ren.set_defaults(func=_cmd_render)

    p_ver = sub.add_parser("verify", help="Verify all clean-room studio subsystems and invariants")
    p_ver.set_defaults(func=_cmd_verify)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
