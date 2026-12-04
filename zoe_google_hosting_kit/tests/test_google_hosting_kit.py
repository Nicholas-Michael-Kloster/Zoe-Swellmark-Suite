"""Black-box acceptance and regression tests for zoe_google_hosting_kit."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml


KIT_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = KIT_ROOT / "scripts" / "prepare_google_hosting.sh"
TEMPLATES_DIR = KIT_ROOT / "templates"
RUNBOOK_PATH = KIT_ROOT / "docs" / "GOOGLE_HOSTING_AND_HYBRID_SITES_RUNBOOK.md"

REF_SCRIPT_PATH = Path("/home/cowboy/Downloads/migrate_to_google_hosting.bash")
REF_SCRIPT_SHA256 = "7cef8c39ac2622e3b2a2fa0f76a235181da92456d077fda89e4be621927bef33"
REF_PROMPT_PATH = Path("/home/cowboy/Downloads/antigravity_google_migration_prompt.md")
REF_PROMPT_SHA256 = "aaaab558ed8c57f91b372734eefcf591c95428503ab50e3fedfb73e067232f6c"
LIVE_SITE_DIR = Path("/media/cowboy/research/nuclide-research.com")

SHOWCASE_ROUTES = [
    "/autonomy-lab/**",
    "/tomography-arena/**",
    "/poetic-resonance/**",
    "/gam1-biomechanics/**",
    "/edge-stack/**",
    "/slides/**",
    "/zoe/**",
]

SHOWCASE_URLS = [
    "https://nuclide-research.com/autonomy-lab/",
    "https://nuclide-research.com/tomography-arena/",
    "https://nuclide-research.com/poetic-resonance/",
    "https://nuclide-research.com/gam1-biomechanics/",
    "https://nuclide-research.com/edge-stack/",
    "https://nuclide-research.com/slides/",
    "https://nuclide-research.com/zoe/",
]

REQUIRED_IGNORE_GLOBS = [
    "firebase.json",
    ".firebaserc",
    "**/.*",
    ".git/**",
    ".github/**",
    "node_modules/**",
    "**/node_modules/**",
    ".migration_backup/**",
    "tests/**",
    "*.py",
    "**/*.py",
    "SHA256SUMS.site",
    "reseal.py",
    ".github-tos-audit.json",
    "package.json",
    "package-lock.json",
    "CNAME",
]

STRICT_CSP_DIRECTIVES = [
    "default-src 'none'",
    "script-src 'self'",
    "style-src 'self'",
    "img-src 'self' data:",
    "font-src 'self'",
    "connect-src 'none'",
    "base-uri 'none'",
    "form-action 'none'",
]

REQUIRED_HEADERS_ON_WILDCARD = {
    "Strict-Transport-Security",
    "X-Content-Type-Options",
    "Referrer-Policy",
    "Permissions-Policy",
    "Content-Security-Policy",
}


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _snapshot_tree(root: Path) -> dict[str, str]:
    snap: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if p.is_dir():
            snap[rel] = "<DIR>"
        elif p.is_symlink():
            snap[rel] = f"<SYMLINK:{os.readlink(p)}>"
        else:
            snap[rel] = _sha256_file(p)
    return snap


def _copy_site_sandbox(tmp_path: Path, name: str = "site") -> Path:
    dest = tmp_path / name
    shutil.copytree(
        LIVE_SITE_DIR,
        dest,
        ignore=shutil.ignore_patterns(".git"),
        symlinks=True,
    )
    return dest


def _run_kit(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(SCRIPT_PATH), *args],
        cwd=str(cwd or KIT_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )


def _header_map(rule: dict) -> dict[str, str]:
    return {item["key"]: item["value"] for item in rule.get("headers", [])}


def _assert_strict_csp_directives(csp_value: str) -> None:
    for directive in STRICT_CSP_DIRECTIVES:
        assert directive in csp_value, f"Missing CSP directive: {directive} in {csp_value!r}"


def test_reference_script_sha256_unmodified() -> None:
    assert REF_SCRIPT_PATH.is_file(), f"Missing reference script: {REF_SCRIPT_PATH}"
    assert _sha256_file(REF_SCRIPT_PATH) == REF_SCRIPT_SHA256
    assert REF_PROMPT_PATH.is_file(), f"Missing reference prompt: {REF_PROMPT_PATH}"
    assert _sha256_file(REF_PROMPT_PATH) == REF_PROMPT_SHA256


def test_script_executable_and_syntax() -> None:
    assert SCRIPT_PATH.is_file(), f"Missing script: {SCRIPT_PATH}"
    assert os.access(SCRIPT_PATH, os.X_OK), f"Script is not executable: {SCRIPT_PATH}"

    content = SCRIPT_PATH.read_text(encoding="utf-8")
    assert content.startswith("#!/usr/bin/env bash"), "Missing #!/usr/bin/env bash shebang"
    assert "set -euo pipefail" in content, "Missing set -euo pipefail"

    syntax = subprocess.run(["bash", "-n", str(SCRIPT_PATH)], capture_output=True, text=True, check=False)
    assert syntax.returncode == 0, f"bash -n failed: {syntax.stderr}"

    help_res = _run_kit(["--help"])
    assert help_res.returncode == 0, f"--help failed: {help_res.stderr}"
    help_text = help_res.stdout + help_res.stderr
    for flag in [
        "--target-dir",
        "--project",
        "--domain",
        "--build-dir",
        "--allow-sites-embed",
        "--dry-run",
        "--dual-host",
        "--cutover-remove-gh-pages",
        "--confirm-dns-verified",
        "--preview",
        "--deploy",
    ]:
        assert flag in help_text, f"Flag {flag} missing from --help output"


def test_golden_templates_valid_and_hardened() -> None:
    fb_path = TEMPLATES_DIR / "firebase.json"
    rc_path = TEMPLATES_DIR / "firebaserc.json"
    wf_path = TEMPLATES_DIR / "google-firebase-deploy.yml"
    manifest_path = TEMPLATES_DIR / "GOOGLE_SITES_EMBED_MANIFEST.json"

    for p in (fb_path, rc_path, wf_path, manifest_path):
        assert p.is_file(), f"Missing template: {p}"

    fb_raw = fb_path.read_text(encoding="utf-8")
    fb = json.loads(fb_raw)
    hosting = fb["hosting"]
    assert hosting["public"] == "."
    assert hosting["cleanUrls"] is False
    assert hosting["trailingSlash"] is True

    ignore_list = hosting["ignore"]
    for glob in REQUIRED_IGNORE_GLOBS:
        assert glob in ignore_list, f"Missing ignore glob {glob!r} in templates/firebase.json"

    assert "Access-Control-Allow-Origin" not in fb_raw
    assert "sites.google.com" not in fb_raw
    assert "*.google.com" not in fb_raw
    assert not re.search(r"\b(stl|dxf|scad|pbin)\b", fb_raw, re.IGNORECASE)

    rules = hosting["headers"]
    wildcard_rules = [r for r in rules if r.get("source") == "**"]
    assert len(wildcard_rules) >= 1, "Missing '**' header rule in templates/firebase.json"
    wc_headers = _header_map(wildcard_rules[0])
    assert REQUIRED_HEADERS_ON_WILDCARD.issubset(wc_headers.keys())
    assert wc_headers["X-Content-Type-Options"] == "nosniff"
    assert wc_headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "max-age=63072000" in wc_headers["Strict-Transport-Security"]
    _assert_strict_csp_directives(wc_headers["Content-Security-Policy"])
    assert "frame-ancestors 'self';" in wc_headers["Content-Security-Policy"]

    rc = json.loads(rc_path.read_text(encoding="utf-8"))
    assert rc["projects"]["default"] == "nuclide-research-web"

    wf_raw = wf_path.read_text(encoding="utf-8")
    wf = yaml.safe_load(wf_raw)
    on_section = wf.get("on") if "on" in wf else wf.get(True)
    assert isinstance(on_section, dict), "Workflow missing 'on' trigger mapping"
    assert "workflow_dispatch" in on_section
    assert "push" in on_section

    job = wf["jobs"]["build_and_deploy"]
    job_if = str(job.get("if", ""))
    assert "workflow_dispatch" in job_if
    assert "vars.ENABLE_FIREBASE_DEPLOY == 'true'" in job_if

    steps = job["steps"]
    setup_node_steps = [s for s in steps if str(s.get("uses", "")).startswith("actions/setup-node")]
    assert len(setup_node_steps) == 1
    node_with = setup_node_steps[0].get("with", {})
    assert str(node_with.get("node-version")) == "22"
    assert node_with.get("cache") != "npm", "Unconditional cache: npm breaks repos without package-lock.json"

    build_steps = [s for s in steps if "run" in s and "npm run build" in str(s["run"])]
    for bs in build_steps:
        run_cmd = str(bs["run"])
        assert "package.json" in run_cmd and "scripts" in run_cmd and "build" in run_cmd, (
            "Workflow must check package.json scripts.build before running npm run build"
        )

    deploy_steps = [
        s for s in steps if str(s.get("uses", "")).startswith("FirebaseExtended/action-hosting-deploy")
    ]
    assert len(deploy_steps) == 1
    assert deploy_steps[0]["with"]["projectId"] == "nuclide-research-web"

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["portal_domain"] == "portal.nuclide-research.com"
    assert manifest["origin_domain"] == "nuclide-research.com"

    showcases = manifest["embeddable_showcases"]
    assert len(showcases) == 7
    found_urls = {entry["url"] for entry in showcases}
    assert found_urls == set(SHOWCASE_URLS)
    for entry in showcases:
        assert entry["google_sites_embed_mode"] == "Full page embed"
        assert entry["allow_sites_embed_csp"] is True

    protected = manifest["protected_non_embeddable_routes"]
    buy_entries = [p for p in protected if p.get("route") == "/buy/" or p.get("header_glob") == "/buy/**"]
    assert len(buy_entries) >= 1, "/buy/ must be listed in protected_non_embeddable_routes"
    assert buy_entries[0]["embed_allowed"] is False
    assert buy_entries[0]["frame_ancestors"] == "'self'"

    assert isinstance(manifest["workspace_pairing_checklist"], list)
    assert len(manifest["workspace_pairing_checklist"]) > 0

    assert manifest["constitutional_invariants"] == {
        "advisory_only": True,
        "clinical_action_authorized": False,
        "cure_claim": False,
        "wet_lab_validation_required": True,
        "sentience_claimed": False,
        "zoe_clone_claimed": False,
        "l5_agi_qualified": False,
    }


def test_sandbox_dry_run_makes_zero_writes(tmp_path: Path) -> None:
    site = _copy_site_sandbox(tmp_path)
    before = _snapshot_tree(site)

    res = _run_kit(["--target-dir", str(site), "--dry-run"])
    assert res.returncode == 0, f"dry-run failed: stdout={res.stdout}\nstderr={res.stderr}"

    after = _snapshot_tree(site)
    assert after == before, "Dry-run modified the target sandbox directory"


def test_sandbox_dual_host_default_and_idempotency(tmp_path: Path) -> None:
    site = _copy_site_sandbox(tmp_path)
    cname_before = (site / "CNAME").read_bytes()
    nojekyll_before = (site / ".nojekyll").read_bytes()

    res1 = _run_kit(["--target-dir", str(site)])
    assert res1.returncode == 0, f"dual-host run failed: stdout={res1.stdout}\nstderr={res1.stderr}"

    assert (site / "CNAME").read_bytes() == cname_before
    assert (site / ".nojekyll").read_bytes() == nojekyll_before
    assert not (site / ".migration_backup").exists()

    fb_raw = (site / "firebase.json").read_text(encoding="utf-8")
    fb = json.loads(fb_raw)
    hosting = fb["hosting"]
    assert hosting["public"] == "."
    assert hosting["cleanUrls"] is False
    assert hosting["trailingSlash"] is True
    for glob in REQUIRED_IGNORE_GLOBS:
        assert glob in hosting["ignore"], f"Missing ignore glob {glob!r} in generated firebase.json"

    assert "Access-Control-Allow-Origin" not in fb_raw
    assert "sites.google.com" not in fb_raw
    assert "*.google.com" not in fb_raw
    assert not re.search(r"\b(stl|dxf|scad|pbin)\b", fb_raw, re.IGNORECASE)

    wc_rules = [r for r in hosting["headers"] if r.get("source") == "**"]
    assert len(wc_rules) == 1
    wc_headers = _header_map(wc_rules[0])
    assert REQUIRED_HEADERS_ON_WILDCARD.issubset(wc_headers.keys())
    _assert_strict_csp_directives(wc_headers["Content-Security-Policy"])
    assert "frame-ancestors 'self';" in wc_headers["Content-Security-Policy"]

    rc = json.loads((site / ".firebaserc").read_text(encoding="utf-8"))
    assert rc["projects"]["default"] == "nuclide-research-web"

    wf = yaml.safe_load((site / ".github" / "workflows" / "google-firebase-deploy.yml").read_text(encoding="utf-8"))
    assert wf["jobs"]["build_and_deploy"]["steps"][-1]["with"]["projectId"] == "nuclide-research-web"

    generated_files = [
        site / "firebase.json",
        site / ".firebaserc",
        site / ".github" / "workflows" / "google-firebase-deploy.yml",
        site / ".gitignore",
    ]
    first_pass = {p: p.read_bytes() for p in generated_files if p.exists()}

    res2 = _run_kit(["--target-dir", str(site)])
    assert res2.returncode == 0, f"second dual-host run failed: {res2.stderr}"

    second_pass = {p: p.read_bytes() for p in generated_files if p.exists()}
    assert second_pass == first_pass, "Repeated dual-host run was not idempotent"

    if (site / ".gitignore").exists():
        lines = (site / ".gitignore").read_text(encoding="utf-8").splitlines()
        assert lines.count(".firebase/") <= 1
        assert lines.count(".migration_backup/") <= 1


def test_sandbox_package_json_without_build_script_uses_root_dot(tmp_path: Path) -> None:
    site = _copy_site_sandbox(tmp_path)
    (site / "package.json").write_text(
        json.dumps({"name": "site-tests", "scripts": {"test": "node --test"}}),
        encoding="utf-8",
    )

    res = _run_kit(["--target-dir", str(site)])
    assert res.returncode == 0, f"run failed: {res.stderr}"

    fb = json.loads((site / "firebase.json").read_text(encoding="utf-8"))
    assert fb["hosting"]["public"] == "."


def test_sandbox_astro_build_dir_detection_and_cli_hardening(tmp_path: Path) -> None:
    astro_site = tmp_path / "astro_site"
    astro_site.mkdir()
    (astro_site / "package.json").write_text(
        json.dumps({
            "name": "astro-demo",
            "dependencies": {"astro": "^4.0.0"},
            "scripts": {"build": "echo ok"},
        }),
        encoding="utf-8",
    )

    dry_astro = _run_kit(["--target-dir", str(astro_site), "--dry-run"])
    assert dry_astro.returncode == 0, f"unbuilt astro dry-run failed: {dry_astro.stderr}"
    assert "dist" in (dry_astro.stdout + dry_astro.stderr)
    assert not (astro_site / "firebase.json").exists()

    (astro_site / "dist").mkdir()
    (astro_site / "dist" / "index.html").write_text("<!doctype html><html></html>", encoding="utf-8")
    live_astro = _run_kit(["--target-dir", str(astro_site)])
    assert live_astro.returncode == 0, f"built astro run failed: {live_astro.stderr}"
    fb_astro = json.loads((astro_site / "firebase.json").read_text(encoding="utf-8"))
    assert fb_astro["hosting"]["public"] == "dist"

    empty_site = tmp_path / "empty_site"
    empty_site.mkdir()
    for extra in (["--dry-run"], []):
        missing_res = _run_kit(["--target-dir", str(empty_site), *extra])
        assert missing_res.returncode == 2, f"Expected exit 2 for missing index.html, got {missing_res.returncode}"
        assert not (empty_site / "firebase.json").exists()
        assert not (empty_site / ".firebaserc").exists()
        assert not (empty_site / ".github").exists()

    traversal = _run_kit(["--target-dir", str(astro_site), "--build-dir", "../escape"])
    assert traversal.returncode == 1

    abs_escape = _run_kit(["--target-dir", str(astro_site), "--build-dir", "/abs/escape"])
    assert abs_escape.returncode == 1

    missing_val = _run_kit(["--target-dir", str(astro_site), "--project"])
    assert missing_val.returncode == 1
    assert "unbound variable" not in missing_val.stderr.lower()


def test_sandbox_allow_sites_embed_scoped_and_buy_protected(tmp_path: Path) -> None:
    site = _copy_site_sandbox(tmp_path)
    res = _run_kit(["--target-dir", str(site), "--allow-sites-embed"])
    assert res.returncode == 0, f"--allow-sites-embed failed: {res.stderr}"

    fb = json.loads((site / "firebase.json").read_text(encoding="utf-8"))
    rules = fb["hosting"]["headers"]
    sources = [r["source"] for r in rules]

    wc_idx = sources.index("**")
    wc_csp = _header_map(rules[wc_idx])["Content-Security-Policy"]
    _assert_strict_csp_directives(wc_csp)
    assert "frame-ancestors 'self';" in wc_csp
    assert "sites.google.com" not in wc_csp
    assert "*.google.com" not in wc_csp

    showcase_indices: list[int] = []
    for route in SHOWCASE_ROUTES:
        assert route in sources, f"Showcase route {route} missing from headers"
        idx = sources.index(route)
        showcase_indices.append(idx)
        csp = _header_map(rules[idx])["Content-Security-Policy"]
        _assert_strict_csp_directives(csp)
        assert "frame-ancestors 'self' https://sites.google.com https://*.google.com;" in csp

    for idx, r in enumerate(rules):
        src = r["source"]
        if src not in SHOWCASE_ROUTES:
            csp = _header_map(r).get("Content-Security-Policy", "")
            assert "sites.google.com" not in csp, f"Unexpected sites.google.com on {src}"
            assert "*.google.com" not in csp, f"Unexpected *.google.com on {src}"

    assert "/buy/**" in sources, "Explicit /buy/** header rule must be present"
    buy_idx = len(sources) - 1 - sources[::-1].index("/buy/**")
    assert buy_idx > max(showcase_indices), "/buy/** rule must appear after showcase rules"
    buy_csp = _header_map(rules[buy_idx])["Content-Security-Policy"]
    _assert_strict_csp_directives(buy_csp)
    assert "frame-ancestors 'self';" in buy_csp
    assert "sites.google.com" not in buy_csp
    assert "*.google.com" not in buy_csp
    assert "/values/**" not in SHOWCASE_ROUTES


def test_cutover_dual_flag_gating(tmp_path: Path) -> None:
    site = _copy_site_sandbox(tmp_path)
    cname_orig = (site / "CNAME").read_bytes()
    nojekyll_orig = (site / ".nojekyll").read_bytes()

    res_single_1 = _run_kit(["--target-dir", str(site), "--cutover-remove-gh-pages"])
    assert res_single_1.returncode == 2
    assert (site / "CNAME").read_bytes() == cname_orig
    assert (site / ".nojekyll").read_bytes() == nojekyll_orig
    assert not (site / ".migration_backup").exists()

    res_single_2 = _run_kit(["--target-dir", str(site), "--confirm-dns-verified"])
    assert res_single_2.returncode == 2
    assert (site / "CNAME").read_bytes() == cname_orig
    assert (site / ".nojekyll").read_bytes() == nojekyll_orig
    assert not (site / ".migration_backup").exists()

    res_conflict = _run_kit([
        "--target-dir",
        str(site),
        "--dual-host",
        "--cutover-remove-gh-pages",
        "--confirm-dns-verified",
    ])
    assert res_conflict.returncode == 1
    assert (site / "CNAME").read_bytes() == cname_orig
    assert (site / ".nojekyll").read_bytes() == nojekyll_orig
    assert not (site / ".migration_backup").exists()

    res_cutover = _run_kit([
        "--target-dir",
        str(site),
        "--cutover-remove-gh-pages",
        "--confirm-dns-verified",
    ])
    assert res_cutover.returncode == 0, f"paired cutover failed: {res_cutover.stderr}"
    assert not (site / "CNAME").exists()
    assert not (site / ".nojekyll").exists()

    backup_dirs = list((site / ".migration_backup").iterdir())
    assert len(backup_dirs) == 1 and backup_dirs[0].is_dir()
    assert (backup_dirs[0] / "CNAME").read_bytes() == cname_orig
    assert (backup_dirs[0] / ".nojekyll").read_bytes() == nojekyll_orig

    res_repeat = _run_kit([
        "--target-dir",
        str(site),
        "--cutover-remove-gh-pages",
        "--confirm-dns-verified",
    ])
    assert res_repeat.returncode == 0


def test_runbook_sections_and_hygiene_across_all_deliverables() -> None:
    assert RUNBOOK_PATH.is_file(), f"Missing runbook: {RUNBOOK_PATH}"
    runbook = RUNBOOK_PATH.read_text(encoding="utf-8")

    required_tokens = [
        "GitHub Pages Live Now",
        "Firebase Hosting CDN",
        "portal.nuclide-research.com",
        "Full page embed",
        "GOOGLE_SITES_EMBED_MANIFEST.json",
        "feat/google-firebase-hosting",
        "1440x900",
        "390x844",
        "Settings -> Pages",
        "185.199.108.",
        "hosting-site=",
        "ghs.googlehosted.com",
        "TXT",
        "MX",
        "301",
        "Rollback",
        "Option A",
        "/buy/",
        "advisory_only=True",
        "clinical_action_authorized=False",
        "cure_claim=False",
        "wet_lab_validation_required=True",
        "sentience_claimed=False",
        "zoe_clone_claimed=False",
        "l5_agi_qualified=False",
    ]
    for token in required_tokens:
        assert token in runbook, f"Runbook missing required token/section: {token!r}"

    firebase_a_ips = ("199.36.158.100", "151.101.1.195", "151.101.65.195")
    assert any(ip in runbook for ip in firebase_a_ips), (
        f"Runbook missing Firebase @ A record guidance ({', '.join(firebase_a_ips)})"
    )

    em_dash = chr(0x2014)
    blocked_names = [
        "".join(chr(c) for c in (110, 105, 99, 104, 111, 108, 97, 115)),
        "".join(chr(c) for c in (107, 108, 111, 115, 116, 101, 114)),
        "".join(chr(c) for c in (110, 105, 99, 107)),
    ]
    name_re = re.compile(r"\b(?:" + "|".join(blocked_names) + r")\b", re.IGNORECASE)

    for subdir in ("scripts", "templates", "docs", "tests"):
        base = KIT_ROOT / subdir
        assert base.is_dir(), f"Missing deliverable directory: {base}"
        for fpath in sorted(base.rglob("*")):
            if not fpath.is_file() or "__pycache__" in fpath.parts or fpath.suffix == ".pyc":
                continue
            text = fpath.read_text(encoding="utf-8")
            assert em_dash not in text, f"Found U+2014 em dash in {fpath}"
            match = name_re.search(text)
            assert match is None, f"Found blocked personal name {match.group(0)!r} in {fpath}"

    live_cname = LIVE_SITE_DIR / "CNAME"
    live_nojekyll = LIVE_SITE_DIR / ".nojekyll"
    assert live_cname.is_file(), "Live site CNAME was removed or missing"
    assert live_nojekyll.is_file(), "Live site .nojekyll was removed or missing"
    assert "nuclide-research.com" in live_cname.read_text(encoding="utf-8")
