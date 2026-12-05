"""Black-box acceptance and unit verification suite for zoe_gws_mcp_setup.

Verifier: Sage (-1, 1) on the 9-Sister Honeycomb Council.
Never mutates live ~/.gemini/config/mcp_config.json or ~/.gemini/config/mcp_config.json.bak.
"""

from __future__ import annotations

import json
import os
import re
import stat
import subprocess
from pathlib import Path

import pytest
import yaml

PROJECT_ROOT = Path("/home/cowboy/teamwork_projects/zoe_gws_mcp_setup")
REGISTER_SCRIPT = PROJECT_ROOT / "scripts" / "register_gws_mcp.py"
PROJECT_HANDOFF = PROJECT_ROOT / "AGY_GOOGLE_SITES_AND_TASKS_HANDOFF.md"
DOWNLOADS_HANDOFF = Path("/home/cowboy/Downloads/agy_google_sites_and_tasks_handoff.md")

PYTHON_BIN = "/home/cowboy/security-tools/bin/python3"

LIVE_CONFIG_DIR = Path.home() / ".gemini" / "config"
LIVE_MCP_CONFIG = LIVE_CONFIG_DIR / "mcp_config.json"
LIVE_MCP_BACKUP = LIVE_CONFIG_DIR / "mcp_config.json.bak"

SKILLS_ROOT = Path("/home/cowboy/.agents/skills")
PORTAL_SKILL = SKILLS_ROOT / "google-sites-portal" / "SKILL.md"
TASK_SYNC_SKILL = SKILLS_ROOT / "gws-task-sync" / "SKILL.md"
FIREBASE_SAMPLE = Path("/home/cowboy/.agents/firebase.google-sites.sample.json")

EXPECTED_GWS_ENDPOINTS = {
    "gws-tasks": "https://tasksmcp.googleapis.com/mcp/v1",
    "gws-drive": "https://drivemcp.googleapis.com/mcp/v1",
    "gws-docs": "https://docsmcp.googleapis.com/mcp/v1",
    "gws-calendar": "https://calendarmcp.googleapis.com/mcp/v1",
}

PRESERVED_ZOE_SERVERS = ("zoe-stem-layering", "zoe-shared-reasoning")

CONSTITUTIONAL_INVARIANTS = (
    "advisory_only=True",
    "clinical_action_authorized=False",
    "cure_claim=False",
    "wet_lab_validation_required=True",
    "sentience_claimed=False",
    "zoe_clone_claimed=False",
    "l5_agi_qualified=False",
)


def _parse_skill_frontmatter(text: str) -> dict:
    lines = text.splitlines()
    assert lines and lines[0].strip() == "---", "SKILL.md must start with YAML '---' delimiter"
    closing_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            closing_idx = idx
            break
    assert closing_idx is not None, "SKILL.md missing closing YAML '---' delimiter"
    parsed = yaml.safe_load("\n".join(lines[1:closing_idx]))
    assert isinstance(parsed, dict), "YAML frontmatter must parse as a mapping"
    return parsed


def _run_register(
    args: list[str],
    *,
    home_dir: Path,
    env_overrides: dict[str, str | None] | None = None,
) -> subprocess.CompletedProcess[str]:
    assert REGISTER_SCRIPT.exists(), f"Missing script: {REGISTER_SCRIPT}"
    env = os.environ.copy()
    env["HOME"] = str(home_dir)
    env.pop("AGY_GWS_CLIENT_ID", None)
    env.pop("AGY_GWS_CLIENT_SECRET", None)
    if env_overrides:
        for key, val in env_overrides.items():
            if val is None:
                env.pop(key, None)
            else:
                env[key] = val
    return subprocess.run(
        [PYTHON_BIN, str(REGISTER_SCRIPT), *args],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def _sample_initial_config() -> dict:
    return {
        "mcpServers": {
            "zoe-stem-layering": {
                "command": "/home/cowboy/security-tools/bin/python3",
                "args": ["/media/cowboy/research/zoe-monorepo/scripts/zoe_stem_mcp.py"],
                "env": {},
            },
            "zoe-shared-reasoning": {
                "command": "/home/cowboy/security-tools/bin/python3",
                "args": ["/media/cowboy/research/zoe-monorepo/scripts/zoe_shared_reasoning_mcp.py"],
                "env": {},
            },
            "custom-stdio": {
                "command": "/usr/bin/env",
                "args": ["python3", "-m", "http.server"],
                "env": {"PORT": "8080"},
            },
        },
        "customTopLevel": {"mode": "test", "version": 2},
    }


def _find_header_value(rule: dict, header_key: str) -> str | None:
    for hdr in rule.get("headers", []):
        if hdr.get("key", "").lower() == header_key.lower():
            return hdr.get("value")
    return None


# ---------------------------------------------------------------------------
# 1. Project Handoff Copy Check
# ---------------------------------------------------------------------------


def test_project_handoff_copy_matches_downloads_byte_for_byte() -> None:
    assert DOWNLOADS_HANDOFF.is_file(), f"Missing source handoff: {DOWNLOADS_HANDOFF}"
    assert PROJECT_HANDOFF.is_file(), f"Missing project copy: {PROJECT_HANDOFF}"
    assert PROJECT_HANDOFF.read_bytes() == DOWNLOADS_HANDOFF.read_bytes()


# ---------------------------------------------------------------------------
# 2. Live mcp_config.json & mcp_config.json.bak Checks (Read-Only)
# ---------------------------------------------------------------------------


def test_live_mcp_backup_and_config_preserve_zoe_servers() -> None:
    assert LIVE_MCP_BACKUP.is_file(), f"Missing backup: {LIVE_MCP_BACKUP}"
    assert LIVE_MCP_CONFIG.is_file(), f"Missing live config: {LIVE_MCP_CONFIG}"

    bak_data = json.loads(LIVE_MCP_BACKUP.read_text(encoding="utf-8"))
    live_data = json.loads(LIVE_MCP_CONFIG.read_text(encoding="utf-8"))

    assert isinstance(bak_data, dict) and isinstance(bak_data.get("mcpServers"), dict)
    assert isinstance(live_data, dict) and isinstance(live_data.get("mcpServers"), dict)

    bak_servers = bak_data["mcpServers"]
    live_servers = live_data["mcpServers"]

    for srv in PRESERVED_ZOE_SERVERS:
        assert srv in bak_servers, f"{srv} missing from {LIVE_MCP_BACKUP}"
        assert srv in live_servers, f"{srv} missing from {LIVE_MCP_CONFIG}"
        assert live_servers[srv] == bak_servers[srv]
        assert json.dumps(live_servers[srv], indent=2, sort_keys=False) == json.dumps(
            bak_servers[srv], indent=2, sort_keys=False
        )


# ---------------------------------------------------------------------------
# 3. Read-Only `agy mcp list` Verification (Zero M4 Dependency)
# ---------------------------------------------------------------------------


def test_agy_mcp_list_and_post_merge_state() -> None:
    proc = subprocess.run(
        ["agy", "mcp", "list"],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert proc.returncode == 0, f"agy mcp list failed ({proc.returncode}): {proc.stderr}"

    lines = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    for srv in PRESERVED_ZOE_SERVERS:
        matching = [ln for ln in lines if ln.startswith(srv)]
        assert matching, f"{srv} missing from agy mcp list stdout:\n{proc.stdout}"
        assert "enabled" in matching[0], f"{srv} not enabled in agy mcp list: {matching[0]}"

    live_data = json.loads(LIVE_MCP_CONFIG.read_text(encoding="utf-8"))
    live_servers = live_data["mcpServers"]
    present_gws = [name for name in EXPECTED_GWS_ENDPOINTS if name in live_servers]

    if present_gws:
        # Merged state: all 4 gws-* servers must exist in mcp_config.json AND be listed by agy mcp list.
        assert len(present_gws) == len(EXPECTED_GWS_ENDPOINTS), (
            f"Partial gws-* merge detected in {LIVE_MCP_CONFIG}: {present_gws}"
        )
        for name, expected_url in EXPECTED_GWS_ENDPOINTS.items():
            entry = live_servers[name]
            actual_url = entry.get("serverUrl") or entry.get("url")
            assert actual_url == expected_url, f"{name} URL mismatch: {actual_url!r}"
            matching = [ln for ln in lines if ln.startswith(name)]
            assert matching, f"{name} missing from agy mcp list stdout:\n{proc.stdout}"
            assert "http" in matching[0].lower(), f"{name} unexpected transport line: {matching[0]}"
    else:
        # Rollback state (e.g. if placeholders were rejected by agy mcp list): config matches .bak byte-for-byte.
        assert LIVE_MCP_CONFIG.read_bytes() == LIVE_MCP_BACKUP.read_bytes(), (
            "Without gws-* servers present, live mcp_config.json must match .bak byte-for-byte"
        )


# ---------------------------------------------------------------------------
# 4. Workspace Agent Skills Validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("skill_path", "expected_name"),
    [
        (PORTAL_SKILL, "google-sites-portal"),
        (TASK_SYNC_SKILL, "gws-task-sync"),
    ],
)
def test_skill_frontmatter_and_universal_hygiene(skill_path: Path, expected_name: str) -> None:
    assert skill_path.is_file(), f"Missing skill file: {skill_path}"
    text = skill_path.read_text(encoding="utf-8")

    assert "\u2014" not in text, f"Forbidden U+2014 em dash found in {skill_path}"
    assert re.search(r"\bCRI\b", text) is None, f"Forbidden 'CRI' acronym found in {skill_path}"

    fm = _parse_skill_frontmatter(text)
    assert fm.get("name") == expected_name
    desc = fm.get("description")
    assert isinstance(desc, str) and len(desc.strip()) > 0


def test_google_sites_portal_skill_locks_and_constitution() -> None:
    text = PORTAL_SKILL.read_text(encoding="utf-8")
    lower = text.lower()

    assert "Creative Intelligence" in text

    # Secret-Sauce IP Lock: 0 public formulas/equations
    assert "secret-sauce" in lower or "secret sauce" in lower
    assert "formula" in lower and "equation" in lower
    assert re.search(r"(?:`?0`?|zero|no)\s+public\s+formulas?", lower)

    # Option A IP Lock: 0 raw CAD/STL/APK/ZIP/source downloads
    assert "option a" in lower
    assert re.search(r"(?:`?0`?|zero|no)\s+raw\s+cad", lower)
    for artifact in ("cad", "stl", "apk", "zip", "source"):
        assert artifact in lower, f"Option A IP Lock missing '{artifact}' coverage"

    # Zero-CDN strict-CSP
    assert "zero" in lower and "cdn" in lower
    assert "<style>" in text and "<script>" in text and "<svg>" in text
    assert "frame-ancestors 'self' https://sites.google.com https://*.google.com" in text
    assert "connect-src 'self'" in text
    assert "frame-ancestors 'self'" in text
    assert "/buy" in text or "/checkout" in text or "checkout" in lower

    # All 7 constitutional invariants
    for invariant in CONSTITUTIONAL_INVARIANTS:
        assert invariant in text, f"Missing constitutional invariant: {invariant}"


def test_gws_task_sync_skill_dedup_and_verified_completion() -> None:
    text = TASK_SYNC_SKILL.read_text(encoding="utf-8")
    lower = text.lower()

    if "creative" in lower:
        assert "Creative Intelligence" in text

    assert "gws-tasks" in text
    assert "https://tasksmcp.googleapis.com/mcp/v1" in text
    assert "deduplicat" in lower
    assert "list" in lower and "existing" in lower
    assert "verif" in lower and "complete" in lower


# ---------------------------------------------------------------------------
# 5. Hardened Firebase Sample Config Validation
# ---------------------------------------------------------------------------


def test_firebase_google_sites_sample_config() -> None:
    assert FIREBASE_SAMPLE.is_file(), f"Missing sample config: {FIREBASE_SAMPLE}"
    raw = FIREBASE_SAMPLE.read_text(encoding="utf-8")
    assert "\u2014" not in raw

    data = json.loads(raw)
    assert isinstance(data, dict)
    hosting = data.get("hosting")
    assert isinstance(hosting, dict)
    assert hosting.get("public") == "dist"
    assert hosting.get("cleanUrls") is True

    headers_rules = hosting.get("headers")
    assert isinstance(headers_rules, list) and len(headers_rules) >= 5

    source_to_idx: dict[str, int] = {}
    for idx, rule in enumerate(headers_rules):
        assert isinstance(rule, dict)
        src = rule.get("source")
        if isinstance(src, str):
            source_to_idx[src] = idx

    assert "**" in source_to_idx, "Missing showcase '**' header rule"
    showcase_idx = source_to_idx["**"]
    showcase_csp = _find_header_value(headers_rules[showcase_idx], "Content-Security-Policy")
    assert showcase_csp is not None

    for directive in (
        "default-src 'self'",
        "script-src 'self' 'unsafe-inline'",
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data:",
        "object-src 'none'",
        "base-uri 'self'",
        "connect-src 'self'",
        "frame-ancestors 'self' https://sites.google.com https://*.google.com",
    ):
        assert directive in showcase_csp, f"Showcase CSP missing directive: {directive}"

    for checkout_src in ("/buy", "/buy/**", "/checkout", "/checkout/**"):
        assert checkout_src in source_to_idx, f"Missing commerce/checkout rule: {checkout_src}"
        idx = source_to_idx[checkout_src]
        assert idx > showcase_idx, f"Rule {checkout_src!r} must appear AFTER '**' rule"
        rule = headers_rules[idx]

        csp = _find_header_value(rule, "Content-Security-Policy")
        assert csp is not None, f"{checkout_src} missing Content-Security-Policy"
        for directive in (
            "default-src 'self'",
            "script-src 'self' 'unsafe-inline'",
            "style-src 'self' 'unsafe-inline'",
            "img-src 'self' data:",
            "object-src 'none'",
            "base-uri 'self'",
            "connect-src 'self'",
            "frame-ancestors 'self'",
        ):
            assert directive in csp, f"{checkout_src} CSP missing directive: {directive}"

        assert "sites.google.com" not in csp, f"{checkout_src} must not allow sites.google.com"
        assert "*.google.com" not in csp, f"{checkout_src} must not allow *.google.com"
        assert re.search(r"frame-ancestors\s+'self'\s*(?:;|$)", csp), (
            f"{checkout_src} frame-ancestors must be strictly 'self': {csp!r}"
        )

        xfo = _find_header_value(rule, "X-Frame-Options")
        assert xfo == "SAMEORIGIN", f"{checkout_src} must set X-Frame-Options: SAMEORIGIN"


# ---------------------------------------------------------------------------
# 6. Isolated tmp_path Unit Tests for scripts/register_gws_mcp.py
# ---------------------------------------------------------------------------


def test_register_script_exists_and_is_executable() -> None:
    assert REGISTER_SCRIPT.is_file()
    mode = REGISTER_SCRIPT.stat().st_mode
    assert mode & stat.S_IXUSR, f"{REGISTER_SCRIPT} must be executable"
    first_line = REGISTER_SCRIPT.read_text(encoding="utf-8").splitlines()[0]
    assert first_line.startswith("#!") and "python3" in first_line
    assert "\u2014" not in REGISTER_SCRIPT.read_text(encoding="utf-8")


def test_register_dry_run_leaves_config_and_backup_untouched(tmp_path: Path) -> None:
    cfg = tmp_path / "mcp_config.json"
    bak = tmp_path / "mcp_config.json.bak"
    orig_bytes = (json.dumps(_sample_initial_config(), indent=2) + "\n").encode("utf-8")
    cfg.write_bytes(orig_bytes)

    proc = _run_register(["--config", str(cfg), "--backup", str(bak), "--dry-run"], home_dir=tmp_path)
    assert proc.returncode == 0, proc.stderr
    assert cfg.read_bytes() == orig_bytes
    assert not bak.exists()


def test_register_non_clobbering_backup_and_preserves_existing_servers(tmp_path: Path) -> None:
    cfg = tmp_path / "mcp_config.json"
    bak = tmp_path / "mcp_config.json.bak"
    orig_obj = _sample_initial_config()
    orig_text = json.dumps(orig_obj, indent=2) + "\n"
    orig_bytes = orig_text.encode("utf-8")
    cfg.write_bytes(orig_bytes)

    proc1 = _run_register(["--config", str(cfg), "--backup", str(bak)], home_dir=tmp_path)
    assert proc1.returncode == 0, proc1.stderr
    assert bak.exists()
    assert bak.read_bytes() == orig_bytes

    merged_text = cfg.read_text(encoding="utf-8")
    assert merged_text.endswith("\n")
    merged = json.loads(merged_text)

    # Top-level non-mcpServers key and key order preserved
    assert merged["customTopLevel"] == orig_obj["customTopLevel"]
    assert list(merged.keys()) == list(orig_obj.keys())

    # Existing servers preserved identically (value + key order)
    for srv in ("zoe-stem-layering", "zoe-shared-reasoning", "custom-stdio"):
        assert merged["mcpServers"][srv] == orig_obj["mcpServers"][srv]
        assert json.dumps(merged["mcpServers"][srv], indent=2, sort_keys=False) == json.dumps(
            orig_obj["mcpServers"][srv], indent=2, sort_keys=False
        )

    # All 4 Google Workspace endpoints added with expected schema
    for name, url in EXPECTED_GWS_ENDPOINTS.items():
        entry = merged["mcpServers"][name]
        assert entry["serverUrl"] == url
        assert entry["oauth"] == {
            "clientId": "<YOUR_CLIENT_ID>",
            "clientSecret": "<YOUR_CLIENT_SECRET>",
        }

    # Sentinel modification on .bak must NEVER be overwritten on subsequent runs
    sentinel_bytes = b'{"sentinel": "do-not-clobber"}\n'
    bak.write_bytes(sentinel_bytes)
    proc2 = _run_register(["--config", str(cfg), "--backup", str(bak)], home_dir=tmp_path)
    assert proc2.returncode == 0, proc2.stderr
    assert bak.read_bytes() == sentinel_bytes


def test_register_idempotency(tmp_path: Path) -> None:
    cfg = tmp_path / "mcp_config.json"
    bak = tmp_path / "mcp_config.json.bak"
    cfg.write_text(json.dumps(_sample_initial_config(), indent=2) + "\n", encoding="utf-8")

    proc1 = _run_register(["--config", str(cfg), "--backup", str(bak)], home_dir=tmp_path)
    assert proc1.returncode == 0, proc1.stderr
    first_cfg = cfg.read_bytes()
    first_bak = bak.read_bytes()

    proc2 = _run_register(["--config", str(cfg), "--backup", str(bak)], home_dir=tmp_path)
    assert proc2.returncode == 0, proc2.stderr
    assert cfg.read_bytes() == first_cfg
    assert bak.read_bytes() == first_bak


def test_register_whitespace_normalization_and_secret_redaction(tmp_path: Path) -> None:
    cfg = tmp_path / "mcp_config.json"
    bak = tmp_path / "mcp_config.json.bak"
    cfg.write_text(json.dumps(_sample_initial_config(), indent=2) + "\n", encoding="utf-8")

    # 1. Whitespace-only env vars fall back to placeholder values
    proc_ws = _run_register(
        ["--config", str(cfg), "--backup", str(bak)],
        home_dir=tmp_path,
        env_overrides={
            "AGY_GWS_CLIENT_ID": "   \t\n  ",
            "AGY_GWS_CLIENT_SECRET": "   ",
        },
    )
    assert proc_ws.returncode == 0, proc_ws.stderr
    data_ws = json.loads(cfg.read_text(encoding="utf-8"))
    for name in EXPECTED_GWS_ENDPOINTS:
        assert data_ws["mcpServers"][name]["oauth"] == {
            "clientId": "<YOUR_CLIENT_ID>",
            "clientSecret": "<YOUR_CLIENT_SECRET>",
        }

    # 2. Real dummy secrets (with surrounding whitespace) are stripped in config and redacted in logs
    dummy_id = "DUMMY_CLIENT_ID_SECRET_98765"
    dummy_sec = "DUMMY_CLIENT_SECRET_TOKEN_54321"
    for extra_args in (["--dry-run"], []):
        proc_sec = _run_register(
            ["--config", str(cfg), "--backup", str(bak), *extra_args],
            home_dir=tmp_path,
            env_overrides={
                "AGY_GWS_CLIENT_ID": f"  {dummy_id} \n",
                "AGY_GWS_CLIENT_SECRET": f"\t{dummy_sec}  ",
            },
        )
        assert proc_sec.returncode == 0, proc_sec.stderr
        combined_out = proc_sec.stdout + "\n" + proc_sec.stderr
        assert dummy_id not in combined_out, "AGY_GWS_CLIENT_ID leaked in output!"
        assert dummy_sec not in combined_out, "AGY_GWS_CLIENT_SECRET leaked in output!"
        assert "<REDACTED>" in combined_out

    data_sec = json.loads(cfg.read_text(encoding="utf-8"))
    for name in EXPECTED_GWS_ENDPOINTS:
        assert data_sec["mcpServers"][name]["oauth"] == {
            "clientId": dummy_id,
            "clientSecret": dummy_sec,
        }

    # 3. Subsequent run with whitespace-only env vars preserves existing stored credentials
    proc_keep = _run_register(
        ["--config", str(cfg), "--backup", str(bak)],
        home_dir=tmp_path,
        env_overrides={"AGY_GWS_CLIENT_ID": "  ", "AGY_GWS_CLIENT_SECRET": ""},
    )
    assert proc_keep.returncode == 0, proc_keep.stderr
    data_keep = json.loads(cfg.read_text(encoding="utf-8"))
    for name in EXPECTED_GWS_ENDPOINTS:
        assert data_keep["mcpServers"][name]["oauth"] == {
            "clientId": dummy_id,
            "clientSecret": dummy_sec,
        }


def test_register_restore_and_missing_backup(tmp_path: Path) -> None:
    cfg = tmp_path / "mcp_config.json"
    bak = tmp_path / "mcp_config.json.bak"
    orig_bytes = (json.dumps(_sample_initial_config(), indent=2) + "\n").encode("utf-8")
    cfg.write_bytes(orig_bytes)

    # Missing .bak must fail non-zero and not touch cfg
    proc_missing = _run_register(
        ["--config", str(cfg), "--backup", str(bak), "--restore"], home_dir=tmp_path
    )
    assert proc_missing.returncode != 0
    assert cfg.read_bytes() == orig_bytes

    # Write backup, mutate cfg, then --restore
    bak.write_bytes(orig_bytes)
    cfg.write_bytes(b'{"mcpServers": {}}\n')
    proc_restore = _run_register(
        ["--config", str(cfg), "--backup", str(bak), "--restore"], home_dir=tmp_path
    )
    assert proc_restore.returncode == 0, proc_restore.stderr
    assert cfg.read_bytes() == orig_bytes


def _write_fake_agy(script_path: Path, body: str) -> Path:
    script_path.write_text("#!/usr/bin/env bash\n" + body + "\n", encoding="utf-8")
    script_path.chmod(0o755)
    return script_path


def test_register_verify_agy_rollback_on_failure_and_missing_servers(tmp_path: Path) -> None:
    cfg = tmp_path / "mcp_config.json"
    bak = tmp_path / "mcp_config.json.bak"
    orig_bytes = (json.dumps(_sample_initial_config(), indent=2) + "\n").encode("utf-8")
    cfg.write_bytes(orig_bytes)

    # Subcase A: fake agy exits non-zero
    fail_agy = _write_fake_agy(tmp_path / "agy_fail.sh", "echo 'placeholder rejected' >&2; exit 2")
    proc_a = _run_register(
        ["--config", str(cfg), "--backup", str(bak), "--verify-agy", "--agy-bin", str(fail_agy)],
        home_dir=tmp_path,
    )
    assert proc_a.returncode != 0
    assert cfg.read_bytes() == orig_bytes
    assert bak.read_bytes() == orig_bytes

    # Subcase B: fake agy exits 0 but drops zoe-shared-reasoning
    drop_zoe_agy = _write_fake_agy(
        tmp_path / "agy_drop_zoe.sh",
        "\n".join(
            [
                "cat <<'EOF'",
                "NAME                  TYPE   STATUS   COMMAND/URL",
                "gws-calendar          http   enabled  https://calendarmcp.googleapis.com/mcp/v1",
                "gws-docs              http   enabled  https://docsmcp.googleapis.com/mcp/v1",
                "gws-drive             http   enabled  https://drivemcp.googleapis.com/mcp/v1",
                "gws-tasks             http   enabled  https://tasksmcp.googleapis.com/mcp/v1",
                "zoe-stem-layering     stdio  enabled  /home/cowboy/security-tools/bin/python3 /media/cowboy/research/zoe-monorepo/scripts/zoe_stem_mcp.py",
                "EOF",
            ]
        ),
    )
    proc_b = _run_register(
        [
            "--config",
            str(cfg),
            "--backup",
            str(bak),
            "--verify-agy",
            "--agy-bin",
            str(drop_zoe_agy),
        ],
        home_dir=tmp_path,
    )
    assert proc_b.returncode != 0
    assert cfg.read_bytes() == orig_bytes

    # Subcase C: config did not exist pre-run and fake agy fails -> config remains absent
    new_cfg = tmp_path / "fresh_mcp_config.json"
    new_bak = tmp_path / "fresh_mcp_config.json.bak"
    proc_c = _run_register(
        [
            "--config",
            str(new_cfg),
            "--backup",
            str(new_bak),
            "--verify-agy",
            "--agy-bin",
            str(fail_agy),
        ],
        home_dir=tmp_path,
    )
    assert proc_c.returncode != 0
    assert not new_cfg.exists()

    # Subcase D: happy path with all 6 servers listed
    ok_agy = _write_fake_agy(
        tmp_path / "agy_ok.sh",
        "\n".join(
            [
                "cat <<'EOF'",
                "NAME                  TYPE   STATUS   COMMAND/URL",
                "gws-calendar          http   enabled  https://calendarmcp.googleapis.com/mcp/v1",
                "gws-docs              http   enabled  https://docsmcp.googleapis.com/mcp/v1",
                "gws-drive             http   enabled  https://drivemcp.googleapis.com/mcp/v1",
                "gws-tasks             http   enabled  https://tasksmcp.googleapis.com/mcp/v1",
                "zoe-shared-reasoning  stdio  enabled  /home/cowboy/security-tools/bin/python3 /media/cowboy/research/zoe-monorepo/scripts/zoe_shared_reasoning_mcp.py",
                "zoe-stem-layering     stdio  enabled  /home/cowboy/security-tools/bin/python3 /media/cowboy/research/zoe-monorepo/scripts/zoe_stem_mcp.py",
                "EOF",
            ]
        ),
    )
    proc_d = _run_register(
        ["--config", str(cfg), "--backup", str(bak), "--verify-agy", "--agy-bin", str(ok_agy)],
        home_dir=tmp_path,
    )
    assert proc_d.returncode == 0, proc_d.stderr
    final_data = json.loads(cfg.read_text(encoding="utf-8"))
    for name in (*PRESERVED_ZOE_SERVERS, *EXPECTED_GWS_ENDPOINTS):
        assert name in final_data["mcpServers"]


def test_register_malformed_json_does_not_clobber(tmp_path: Path) -> None:
    cfg = tmp_path / "mcp_config.json"
    bak = tmp_path / "mcp_config.json.bak"
    bad_bytes = b"{invalid json"
    cfg.write_bytes(bad_bytes)

    proc1 = _run_register(["--config", str(cfg), "--backup", str(bak)], home_dir=tmp_path)
    assert proc1.returncode != 0
    assert cfg.read_bytes() == bad_bytes
    assert not bak.exists()

    # Also validate non-dict mcpServers
    bad_schema_bytes = b'{"mcpServers": ["not", "an", "object"]}\n'
    cfg.write_bytes(bad_schema_bytes)
    sentinel_bak = b'{"existing": "backup"}\n'
    bak.write_bytes(sentinel_bak)

    proc2 = _run_register(["--config", str(cfg), "--backup", str(bak)], home_dir=tmp_path)
    assert proc2.returncode != 0
    assert cfg.read_bytes() == bad_schema_bytes
    assert bak.read_bytes() == sentinel_bak
