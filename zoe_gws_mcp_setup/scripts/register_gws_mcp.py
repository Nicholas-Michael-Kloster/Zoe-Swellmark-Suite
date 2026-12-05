#!/usr/bin/env python3
"""Non-destructive Antigravity CLI (agy) Google Workspace MCP registration helper."""

from __future__ import annotations

import argparse
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

DEFAULT_CONFIG_PATH = Path.home() / ".gemini" / "config" / "mcp_config.json"

PLACEHOLDER_CLIENT_ID = "<YOUR_CLIENT_ID>"
PLACEHOLDER_CLIENT_SECRET = "".join(["<YOUR_", "CLIENT_", "SECRET>"])
PLACEHOLDERS = frozenset({PLACEHOLDER_CLIENT_ID, PLACEHOLDER_CLIENT_SECRET})

GWS_ENDPOINTS: dict[str, str] = {
    "gws-tasks": "https://tasksmcp.googleapis.com/mcp/v1",
    "gws-drive": "https://drivemcp.googleapis.com/mcp/v1",
    "gws-docs": "https://docsmcp.googleapis.com/mcp/v1",
    "gws-calendar": "https://calendarmcp.googleapis.com/mcp/v1",
}

ZOE_SERVERS: tuple[str, ...] = ("zoe-shared-reasoning", "zoe-stem-layering")


def redact_secret(val: Any) -> str:
    """Mask real credentials while keeping literal placeholders and empty markers clear."""
    if val is None:
        return "<UNSET>"
    cleaned = str(val).strip()
    if not cleaned:
        return "<UNSET>"
    if cleaned in PLACEHOLDERS:
        return cleaned
    return "<REDACTED>"


def resolve_backup_path(config_path: Path, backup_arg: str | None) -> Path:
    """Resolve backup path, defaulting to <config_path>.bak."""
    if backup_arg:
        return Path(backup_arg).expanduser()
    return config_path.with_name(f"{config_path.name}.bak")


def atomic_write_bytes(target_path: Path, content: bytes) -> None:
    """Atomically write bytes via tempfile + fsync + os.replace in target_path.parent."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    mode: int | None = None
    if target_path.exists():
        mode = target_path.stat().st_mode & 0o777

    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=str(target_path.parent),
            prefix=f".{target_path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            tmp_path = Path(handle.name)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        if mode is not None:
            os.chmod(tmp_path, mode)
        os.replace(tmp_path, target_path)
        tmp_path = None
    finally:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


def resolve_credential(env_name: str, existing_val: Any, placeholder: str) -> str:
    """Resolve OAuth value from stripped env var, stripped existing value, or placeholder."""
    env_raw = os.environ.get(env_name, "")
    env_clean = env_raw.strip() if isinstance(env_raw, str) else ""
    if env_clean and env_clean != placeholder:
        return env_clean

    existing_clean = existing_val.strip() if isinstance(existing_val, str) else ""
    if existing_clean and existing_clean != placeholder:
        return existing_clean

    return placeholder


def load_config(config_path: Path) -> tuple[bytes | None, dict[str, Any]]:
    """Read and validate existing mcp_config.json without mutating files."""
    if not config_path.exists():
        return None, {}

    raw_bytes = config_path.read_bytes()
    text = raw_bytes.decode("utf-8")
    if not text.strip():
        return raw_bytes, {}

    parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise ValueError(f"Expected top-level JSON object in {config_path}")

    if "mcpServers" in parsed and not isinstance(parsed["mcpServers"], dict):
        raise ValueError(f"Expected 'mcpServers' to be a JSON object in {config_path}")

    return raw_bytes, parsed


def build_merged_config(data: dict[str, Any]) -> tuple[dict[str, Any], dict[str, tuple[str, str]]]:
    """Non-destructively merge the 4 Google Workspace MCP entries into a deep-copied dict."""
    merged: dict[str, Any] = copy.deepcopy(data)
    servers = merged.get("mcpServers")
    if servers is None:
        servers = {}
        merged["mcpServers"] = servers

    resolved_creds: dict[str, tuple[str, str]] = {}
    for server_name, server_url in GWS_ENDPOINTS.items():
        existing_entry = servers.get(server_name)
        existing_oauth: dict[str, Any] = {}
        if isinstance(existing_entry, dict) and isinstance(existing_entry.get("oauth"), dict):
            existing_oauth = existing_entry["oauth"]

        cid = resolve_credential(
            "AGY_GWS_CLIENT_ID",
            existing_oauth.get("clientId"),
            PLACEHOLDER_CLIENT_ID,
        )
        csec = resolve_credential(
            "AGY_GWS_CLIENT_SECRET",
            existing_oauth.get("clientSecret"),
            PLACEHOLDER_CLIENT_SECRET,
        )
        servers[server_name] = {
            "serverUrl": server_url,
            "oauth": {
                "clientId": cid,
                "clientSecret": csec,
            },
        }
        resolved_creds[server_name] = (cid, csec)

    return merged, resolved_creds


def serialize_config(data: dict[str, Any]) -> bytes:
    """Serialize JSON preserving insertion order with indent=2 and trailing newline."""
    return (json.dumps(data, indent=2) + "\n").encode("utf-8")


def redact_config_preview(data: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of the config with any oauth clientId/clientSecret redacted."""
    preview = copy.deepcopy(data)
    servers = preview.get("mcpServers")
    if isinstance(servers, dict):
        for entry in servers.values():
            if isinstance(entry, dict) and isinstance(entry.get("oauth"), dict):
                oauth = entry["oauth"]
                if "clientId" in oauth:
                    oauth["clientId"] = redact_secret(oauth.get("clientId"))
                if "clientSecret" in oauth:
                    oauth["clientSecret"] = redact_secret(oauth.get("clientSecret"))
    return preview


def verify_agy_mcp_list(
    agy_bin: str,
    expected_zoe_servers: list[str],
) -> tuple[bool, str, subprocess.CompletedProcess[str] | None]:
    """Execute '<agy-bin> mcp list' and verify all expected servers appear cleanly."""
    try:
        proc = subprocess.run(
            [agy_bin, "mcp", "list"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except OSError as exc:
        return False, f"Failed to execute '{agy_bin} mcp list': {exc}", None
    except subprocess.TimeoutExpired:
        return False, f"Timed out waiting for '{agy_bin} mcp list'", None

    if proc.returncode != 0:
        return False, f"'{agy_bin} mcp list' exited with code {proc.returncode}", proc

    rows: dict[str, list[str]] = {}
    for raw_line in proc.stdout.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            continue
        tokens = stripped.split()
        if tokens[0] == "NAME" and "TYPE" in tokens:
            continue
        rows[tokens[0]] = [tok.lower() for tok in tokens]

    lowered_stdout = proc.stdout.lower()
    for diag in ("parse error", "failed to load", "invalid mcp", "syntax error"):
        if diag in lowered_stdout:
            return False, f"Detected MCP diagnostic '{diag}' in stdout", proc

    for zoe_name in expected_zoe_servers:
        if zoe_name not in rows:
            return False, f"Pre-existing server '{zoe_name}' missing from 'agy mcp list'", proc
        if "enabled" not in rows[zoe_name][1:]:
            return False, f"Pre-existing server '{zoe_name}' is not enabled", proc

    bad_states = {"disabled", "error", "failed", "invalid"}
    for gws_name in GWS_ENDPOINTS:
        if gws_name not in rows:
            return False, f"Target server '{gws_name}' missing from 'agy mcp list'", proc
        row_tokens = set(rows[gws_name][1:])
        bad_found = sorted(row_tokens.intersection(bad_states))
        if bad_found:
            return False, f"Target server '{gws_name}' reported bad status: {', '.join(bad_found)}", proc

    return True, "OK", proc


def run_restore(config_path: Path, backup_path: Path) -> int:
    """Atomically restore --config from --backup."""
    if not backup_path.exists():
        print(f"Error: backup file not found: {backup_path}", file=sys.stderr)
        return 1

    try:
        bak_bytes = backup_path.read_bytes()
        parsed = json.loads(bak_bytes.decode("utf-8") or "{}")
        if not isinstance(parsed, dict):
            raise ValueError("Backup root JSON value is not an object")
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"Error: invalid backup file {backup_path}: {exc}", file=sys.stderr)
        return 1

    atomic_write_bytes(config_path, bak_bytes)
    print(f"Restored {config_path} from {backup_path} ({len(bak_bytes)} bytes)")
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Non-destructively register Google Workspace MCP servers in Antigravity mcp_config.json."
    )
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG_PATH),
        help=f"Path to mcp_config.json (default: {DEFAULT_CONFIG_PATH})",
    )
    parser.add_argument(
        "--backup",
        default=None,
        help="Path to non-clobbering backup file (default: <config>.bak)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Parse, merge, and validate in memory without modifying files.",
    )
    parser.add_argument(
        "--restore",
        action="store_true",
        help="Restore --config from --backup atomically and exit.",
    )
    parser.add_argument(
        "--verify-agy",
        action="store_true",
        help="Run '<agy-bin> mcp list' after writing and roll back on failure.",
    )
    parser.add_argument(
        "--agy-bin",
        default=None,
        help="Override agy executable for --verify-agy (default: resolved 'agy' on PATH).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    config_path = Path(args.config).expanduser()
    backup_path = resolve_backup_path(config_path, args.backup)

    if args.restore:
        if args.dry_run or args.verify_agy:
            print("Error: --restore cannot be combined with --dry-run or --verify-agy", file=sys.stderr)
            return 2
        return run_restore(config_path, backup_path)

    try:
        pre_bytes, existing_data = load_config(config_path)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"Error: failed to load {config_path}: {exc}", file=sys.stderr)
        return 1

    existing_servers = existing_data.get("mcpServers", {})
    pre_existing_zoe = [name for name in ZOE_SERVERS if name in existing_servers]

    merged_data, resolved_creds = build_merged_config(existing_data)
    merged_bytes = serialize_config(merged_data)

    if args.dry_run:
        print(f"[DRY-RUN] Target config: {config_path}")
        print(f"[DRY-RUN] Backup path:   {backup_path} (exists={backup_path.exists()})")
        for name, (cid, csec) in resolved_creds.items():
            print(
                f"[DRY-RUN]   {name}: serverUrl={GWS_ENDPOINTS[name]} "
                f"clientId={redact_secret(cid)} clientSecret={redact_secret(csec)}"
            )
        print("[DRY-RUN] Redacted merged JSON:")
        print(json.dumps(redact_config_preview(merged_data), indent=2))
        return 0

    if config_path.exists():
        if backup_path.exists():
            print(f"Preserved existing backup without overwriting: {backup_path}")
        else:
            backup_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(config_path, backup_path)
            print(f"Created backup: {backup_path}")

    atomic_write_bytes(config_path, merged_bytes)
    print(f"Updated {config_path} ({len(merged_bytes)} bytes) with keys: {', '.join(GWS_ENDPOINTS)}")
    for name, (cid, csec) in resolved_creds.items():
        print(f"  {name}: clientId={redact_secret(cid)} clientSecret={redact_secret(csec)}")

    if args.verify_agy:
        agy_bin = args.agy_bin or shutil.which("agy") or "agy"
        ok, reason, proc = verify_agy_mcp_list(agy_bin, pre_existing_zoe)
        if not ok:
            print(f"Verification failed ({reason}); rolling back {config_path}", file=sys.stderr)
            if pre_bytes is not None:
                atomic_write_bytes(config_path, pre_bytes)
                print(f"Rolled back {config_path} to exact pre-run bytes ({len(pre_bytes)} bytes)", file=sys.stderr)
            elif config_path.exists():
                config_path.unlink()
                print(f"Removed newly created {config_path} during rollback", file=sys.stderr)
            if proc is not None and proc.stdout.strip():
                print(f"agy stdout:\n{proc.stdout.rstrip()}", file=sys.stderr)
            return 1
        print(f"Verified '{agy_bin} mcp list' cleanly (all expected servers present)")
        if proc is not None and proc.stdout.strip():
            print(proc.stdout.rstrip())

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
