#!/usr/bin/env python3
"""Clipboard & stdout helper for the 21-page NuClide Google Sites Embed Bundle.

Usage:
  python3 scripts/copy_embed.py <1..21 | slug> [--stdout | --url | --manifest PATH]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def default_manifest_path() -> Path:
    repo_root = Path(__file__).resolve().parent.parent
    return repo_root / "manifest" / "google_sites_manifest.json"


def normalize_token(value: str) -> str:
    return value.strip().lower().strip("/").replace("_", "-")


def resolve_page(pages: list[dict[str, Any]], selector: str) -> dict[str, Any] | None:
    raw = selector.strip()
    if not raw:
        return None

    if raw.isdigit():
        idx = int(raw)
        for page in pages:
            if int(page.get("index", -1)) == idx:
                return page

    low = raw.lower().strip("/")
    for page in pages:
        candidates = [
            str(page.get("slug", "")).lower(),
            str(page.get("route_slug", "")).lower(),
            str(page.get("custom_url_path", "")).lower().strip("/"),
            str(page.get("page_title", "")).lower(),
            str(page.get("nav_label", "")).lower(),
        ]
        if low in candidates:
            return page

    norm = normalize_token(raw)
    for page in pages:
        slug = str(page.get("slug", ""))
        slug_no_prefix = slug.split("_", 1)[1] if "_" in slug and slug.split("_", 1)[0].isdigit() else slug
        norm_candidates = [
            normalize_token(slug),
            normalize_token(slug_no_prefix),
            normalize_token(str(page.get("route_slug", ""))),
            normalize_token(str(page.get("custom_url_path", ""))),
            normalize_token(str(page.get("page_title", ""))),
        ]
        if norm in norm_candidates:
            return page

    return None


def resolve_embed_path(manifest_path: Path, embed_file: str) -> Path:
    rel = Path(embed_file)
    if rel.is_absolute():
        return rel
    # Manifest normally lives at <bundle_root>/manifest/google_sites_manifest.json
    manifest_parent_root = manifest_path.resolve().parent.parent
    candidate = (manifest_parent_root / rel).resolve()
    if candidate.exists():
        return candidate
    repo_root = Path(__file__).resolve().parent.parent
    return (repo_root / rel).resolve()


def copy_to_system_clipboard(payload: str) -> tuple[bool, str]:
    encoded = payload.encode("utf-8")
    candidates: list[tuple[str, list[str], bool]] = [
        ("wl-copy", ["wl-copy"], bool(os.environ.get("WAYLAND_DISPLAY"))),
        ("xclip", ["xclip", "-selection", "clipboard"], bool(os.environ.get("DISPLAY"))),
        ("xsel", ["xsel", "--clipboard", "--input"], bool(os.environ.get("DISPLAY"))),
    ]

    for name, cmd, env_ready in candidates:
        exe = shutil.which(name)
        if not exe or not env_ready:
            continue
        try:
            subprocess.run(
                [exe, *cmd[1:]],
                input=encoded,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                timeout=5,
                check=True,
            )
            return True, name
        except (subprocess.SubprocessError, OSError):
            continue

    return False, "none"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Print or copy a compiled Google Sites embed HTML (or live URL fallback) by index 1..21 or slug."
    )
    parser.add_argument(
        "target",
        help="Route index (1..21) or slug (e.g., 1, 01_home, home, autonomy-lab, unified-architecture, research-universe, aza-studio-v3, ablation-v3, 21_ablation_v3_portal).",
    )
    parser.add_argument(
        "--stdout",
        action="store_true",
        help="Print the embed HTML (or URL with --url) directly to stdout.",
    )
    parser.add_argument(
        "--url",
        action="store_true",
        help="Target live_url_embed_fallback instead of the full embed HTML file.",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=default_manifest_path(),
        help="Path to google_sites_manifest.json (default: manifest/google_sites_manifest.json).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    manifest_path = args.manifest.resolve()

    if not manifest_path.is_file():
        print(f"Error: manifest file not found: {manifest_path}", file=sys.stderr)
        print("Run scripts/build_google_sites_bundle.py first to generate the manifest and embeds.", file=sys.stderr)
        return 1

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Error: failed to read manifest {manifest_path}: {exc}", file=sys.stderr)
        return 1

    pages = manifest.get("pages")
    if not isinstance(pages, list) or not pages:
        print(f"Error: manifest has no pages list: {manifest_path}", file=sys.stderr)
        return 1

    page = resolve_page(pages, args.target)
    if page is None:
        valid = ", ".join(f"{int(p['index']):02d}:{p.get('route_slug', p.get('slug'))}" for p in pages)
        print(f"Error: unknown route '{args.target}'. Valid routes: {valid}", file=sys.stderr)
        return 2

    idx = int(page["index"])
    title = str(page.get("page_title", page.get("slug", "")))

    if args.url:
        live_url = str(page.get("live_url_embed_fallback", "")).strip()
        if not live_url:
            print(f"Error: route {idx:02d} ({title}) has no live_url_embed_fallback.", file=sys.stderr)
            return 1
        if args.stdout:
            sys.stdout.write(live_url + "\n")
            return 0
        copied, backend = copy_to_system_clipboard(live_url)
        if copied:
            print(f"Copied live URL for {idx:02d} {title} via {backend}: {live_url}")
        else:
            print(
                f"Headless clipboard unavailable; live URL for {idx:02d} {title}: {live_url} "
                f"(use --stdout to print directly)"
            )
        return 0

    embed_file = str(page.get("embed_file", "")).strip()
    if not embed_file:
        print(f"Error: route {idx:02d} ({title}) has no embed_file in manifest.", file=sys.stderr)
        return 1

    embed_path = resolve_embed_path(manifest_path, embed_file)
    if not embed_path.is_file():
        print(f"Error: embed HTML file not found: {embed_path}", file=sys.stderr)
        return 1

    raw_bytes = embed_path.read_bytes()
    sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
    html_text = raw_bytes.decode("utf-8")

    if args.stdout:
        sys.stdout.write(html_text)
        return 0

    copied, backend = copy_to_system_clipboard(html_text)
    if copied:
        print(
            f"Copied embed HTML for {idx:02d} {title} via {backend} "
            f"({len(raw_bytes):,} bytes, sha256:{sha256_hex[:12]}, path:{embed_path})"
        )
    else:
        print(
            f"Headless clipboard unavailable for {idx:02d} {title}: "
            f"{len(raw_bytes):,} bytes, sha256:{sha256_hex}, path:{embed_path} "
            f"(use --stdout to print full HTML)"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
