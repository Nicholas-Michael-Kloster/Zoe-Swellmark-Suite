#!/usr/bin/env python3
"""Synchronize studio/ -> port_bundle/ and verify byte-exact parity + $C000 6502 bytecode.

Non-clinical computational research, archival, and educational instrumentation only.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
STUDIO_DIR = REPO_ROOT / "studio"
PORT_DIR = REPO_ROOT / "port_bundle"
AUTO8_BIN = REPO_ROOT / "c64" / "build" / "auto8_6502.bin"

STUDIO_FILES = (
    "index.html",
    "styles.css",
    "app.js",
    "c64_engine.js",
    "presets.js",
)


def extract_embedded_6502_bytes(engine_text: str) -> bytes:
    """Extract the embedded AUTO8_6502_BYTES Uint8Array literal from studio/c64_engine.js."""
    match = re.search(
        r"AUTO8_6502_BYTES\s*=\s*new\s+Uint8Array\(\s*\[([^\]]+)\]\s*\)",
        engine_text,
        flags=re.DOTALL,
    )
    if not match:
        match = re.search(
            r"new\s+Uint8Array\(\s*\[([^\]]+)\]\s*\)",
            engine_text,
            flags=re.DOTALL,
        )
    if not match:
        raise ValueError("Could not locate new Uint8Array([...]) in studio/c64_engine.js")

    raw_tokens = [tok.strip() for tok in match.group(1).split(",") if tok.strip()]
    parsed = [int(tok, 0) for tok in raw_tokens]
    return bytes(parsed)


def verify_embedded_6502() -> tuple[bool, str]:
    if not AUTO8_BIN.exists():
        return True, f"SKIP: {AUTO8_BIN} not present yet"

    engine_path = STUDIO_DIR / "c64_engine.js"
    if not engine_path.exists():
        return False, f"MISSING: {engine_path}"

    expected = AUTO8_BIN.read_bytes()
    embedded = extract_embedded_6502_bytes(engine_path.read_text(encoding="utf-8"))
    if embedded != expected:
        return (
            False,
            f"BYTECODE MISMATCH: c64_engine.js embedded {len(embedded)} bytes != "
            f"{AUTO8_BIN.name} ({len(expected)} bytes)",
        )
    return True, f"OK: embedded 6502 bytecode matches {AUTO8_BIN.name} ({len(expected)} bytes)"


def sync_files() -> int:
    PORT_DIR.mkdir(parents=True, exist_ok=True)
    for name in STUDIO_FILES:
        src = STUDIO_DIR / name
        dst = PORT_DIR / name
        if not src.exists():
            print(f"ERROR: missing source file {src}", file=sys.stderr)
            return 1
        dst.write_bytes(src.read_bytes())
        print(f"SYNCED: {src.relative_to(REPO_ROOT)} -> {dst.relative_to(REPO_ROOT)}")

    ok_bin, msg_bin = verify_embedded_6502()
    print(msg_bin)
    return 0 if ok_bin else 1


def check_files() -> int:
    ok = True
    for name in STUDIO_FILES:
        src = STUDIO_DIR / name
        dst = PORT_DIR / name
        if not src.exists():
            print(f"ERROR: missing {src.relative_to(REPO_ROOT)}", file=sys.stderr)
            ok = False
            continue
        if not dst.exists():
            print(f"ERROR: missing {dst.relative_to(REPO_ROOT)}", file=sys.stderr)
            ok = False
            continue
        src_bytes = src.read_bytes()
        dst_bytes = dst.read_bytes()
        if src_bytes != dst_bytes:
            print(
                f"MISMATCH: {src.relative_to(REPO_ROOT)} ({len(src_bytes)} B) != "
                f"{dst.relative_to(REPO_ROOT)} ({len(dst_bytes)} B)",
                file=sys.stderr,
            )
            ok = False
        else:
            print(f"OK: {name} byte-identical ({len(src_bytes)} bytes)")

    ok_bin, msg_bin = verify_embedded_6502()
    if ok_bin:
        print(msg_bin)
    else:
        print(msg_bin, file=sys.stderr)
        ok = False

    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sync and verify studio/ <-> port_bundle/")
    parser.add_argument("--check", action="store_true", help="Verify byte-identical sync and 6502 bytecode")
    args = parser.parse_args(argv)
    return check_files() if args.check else sync_files()


if __name__ == "__main__":
    raise SystemExit(main())
