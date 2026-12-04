"""Static CSP, zero-CDN, hygiene, non-clinical framing, and constitutional tests."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

WORKSPACE = Path("/home/cowboy/teamwork_projects/zoe_gem1986_workstation")
SDK_DIR = WORKSPACE / "sdk"
WORKSTATION_DIR = WORKSPACE / "workstation"
PORT_BUNDLE_DIR = WORKSPACE / "port_bundle"
TESTS_DIR = WORKSPACE / "tests"

DOWNLOADS_ZIP = Path("/home/cowboy/Downloads/autonomy_cartridge_gem_sdk.zip")
DOWNLOADS_HTML = Path(
    "/home/cowboy/Downloads/autonomy_app_digital_research_gem_1986_clinical_autonomy_workstation.html"
)
EXPECTED_ZIP_SHA256 = "27f30fb491e5891655620c5a648cf7849b33b77b7a18c9f4d6c2a8c358e1ff99"
EXPECTED_HTML_SHA256 = "146b0f359207b91692f8af816424924899045eb9dc5886c3a85f3ba21b5201b2"

EXPECTED_BUNDLE_FILES = [
    "app.js",
    "gem_engine.js",
    "index.html",
    "presets.js",
    "styles.css",
]

# SHA-256 digests of lowercase banned personal creator name tokens
BANNED_NAME_TOKEN_SHA256 = {
    "4da7f1a0c85da550df11f32ee21e48126a15f4f9ca03cc7987eef38e83ce851e",
    "87a8ec19bb5c61cf468147ee90636ee9cd02615c7429ec99701484607c02de23",
}

TEXT_EXTS = {
    ".c",
    ".h",
    ".py",
    ".js",
    ".css",
    ".html",
    ".json",
    ".md",
    ".p",
    ".txt",
}

EXPECTED_CONSTITUTION = {
    "advisory_only": True,
    "clinical_action_authorized": False,
    "cure_claim": False,
    "wet_lab_validation_required": True,
    "sentience_claimed": False,
    "zoe_clone_claimed": False,
    "l5_agi_qualified": False,
}


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _iter_repo_text_files(*roots: Path) -> list[Path]:
    files: list[Path] = []
    for root in roots:
        if not root.exists():
            continue
        for p in sorted(root.rglob("*")):
            if not p.is_file():
                continue
            if "__pycache__" in p.parts:
                continue
            if p.suffix.lower() in TEXT_EXTS or p.suffix == ".P":
                files.append(p)
    return files


def test_source_downloads_sha256_unchanged() -> None:
    assert DOWNLOADS_ZIP.is_file(), f"Missing read-only source zip: {DOWNLOADS_ZIP}"
    assert DOWNLOADS_HTML.is_file(), f"Missing read-only source html: {DOWNLOADS_HTML}"
    assert _sha256_file(DOWNLOADS_ZIP) == EXPECTED_ZIP_SHA256
    assert _sha256_file(DOWNLOADS_HTML) == EXPECTED_HTML_SHA256


def test_workstation_and_port_bundle_byte_synced() -> None:
    ws_files = sorted(p.name for p in WORKSTATION_DIR.iterdir() if p.is_file())
    pb_files = sorted(p.name for p in PORT_BUNDLE_DIR.iterdir() if p.is_file())
    assert ws_files == EXPECTED_BUNDLE_FILES
    assert pb_files == EXPECTED_BUNDLE_FILES

    for fname in EXPECTED_BUNDLE_FILES:
        ws_bytes = (WORKSTATION_DIR / fname).read_bytes()
        pb_bytes = (PORT_BUNDLE_DIR / fname).read_bytes()
        assert ws_bytes == pb_bytes, f"Mismatch between workstation/{fname} and port_bundle/{fname}"


def test_zero_em_dashes_and_zero_personal_names_everywhere() -> None:
    all_files = _iter_repo_text_files(SDK_DIR, WORKSTATION_DIR, PORT_BUNDLE_DIR, TESTS_DIR)
    assert len(all_files) > 0

    for path in all_files:
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(WORKSPACE)
        assert "\u2014" not in text, f"Forbidden U+2014 em dash found in {rel}"

        for raw_tok in re.findall(r"[A-Za-z0-9_]+", text):
            candidates = [raw_tok.lower()]
            if "_" in raw_tok:
                candidates.extend(part.lower() for part in raw_tok.split("_") if part)
            for cand in candidates:
                digest = hashlib.sha256(cand.encode("utf-8")).hexdigest()
                assert digest not in BANNED_NAME_TOKEN_SHA256, (
                    f"Forbidden personal creator name token found in {rel}"
                )


def test_workstation_strict_csp_and_zero_inline_or_network_patterns() -> None:
    for bundle_dir in (WORKSTATION_DIR, PORT_BUNDLE_DIR):
        index_html = (bundle_dir / "index.html").read_text(encoding="utf-8")

        csp_match = re.search(
            r'<meta\s+http-equiv=(?:"Content-Security-Policy"|\'Content-Security-Policy\')\s+content=(?:"([^"]+)"|\'([^\']+)\')',
            index_html,
            re.IGNORECASE,
        )
        assert csp_match is not None, f"Missing CSP meta tag in {bundle_dir / 'index.html'}"
        csp_val = csp_match.group(1) or csp_match.group(2) or ""
        for directive in (
            "default-src 'none'",
            "script-src 'self'",
            "style-src 'self'",
            "img-src 'self' data:",
            "font-src 'self'",
            "connect-src 'none'",
            "base-uri 'none'",
            "form-action 'none'",
        ):
            assert directive in csp_val, f"Missing CSP directive '{directive}' in {bundle_dir.name}"

        assert re.search(
            r'<link\s+rel=["\']icon["\']\s+href=["\']data:,["\']',
            index_html,
            re.IGNORECASE,
        ), "Missing data:, favicon link"
        assert re.search(
            r'<link\s+rel=["\']stylesheet["\']\s+href=["\']styles\.css["\']',
            index_html,
            re.IGNORECASE,
        ), "Missing external styles.css link"

        for script_name in ("gem_engine.js", "presets.js", "app.js"):
            assert re.search(
                rf'<script\b[^>]*\bdefer\b[^>]*\bsrc=["\']{re.escape(script_name)}["\']',
                index_html,
                re.IGNORECASE,
            ) or re.search(
                rf'<script\b[^>]*\bsrc=["\']{re.escape(script_name)}["\'][^>]*\bdefer\b',
                index_html,
                re.IGNORECASE,
            ), f"Missing <script defer src='{script_name}'>"

        assert not re.search(r"<style\b", index_html, re.IGNORECASE), "Inline <style> is forbidden"
        for m in re.finditer(r"<script\b([^>]*)>(.*?)</script>", index_html, re.IGNORECASE | re.DOTALL):
            attrs, body = m.group(1), m.group(2)
            assert re.search(r'\bsrc\s*=\s*["\'][^"\']+["\']', attrs, re.IGNORECASE), (
                "Inline <script> without src is forbidden"
            )
            assert body.strip() == "", "Script tag with src must have empty body"

        assert not re.search(r'\bstyle\s*=', index_html, re.IGNORECASE), "Inline style= attribute forbidden"
        assert not re.search(r'\bon[a-z]+\s*=', index_html, re.IGNORECASE), "Inline on*= handler forbidden"

        for fname in EXPECTED_BUNDLE_FILES:
            content = (bundle_dir / fname).read_text(encoding="utf-8")
            assert not re.search(r"https?://", content, re.IGNORECASE), (
                f"External http(s) URL forbidden in {bundle_dir.name}/{fname}"
            )
            if fname.endswith(".js"):
                assert ".style." not in content, f".style. mutation forbidden in {fname}"
                assert not re.search(r"setAttribute\s*\(\s*['\"]style['\"]", content), (
                    f"setAttribute('style', ...) forbidden in {fname}"
                )
                assert "innerHTML" not in content, f"innerHTML forbidden in {fname}"
                assert "outerHTML" not in content, f"outerHTML forbidden in {fname}"
                assert "insertAdjacentHTML" not in content, f"insertAdjacentHTML forbidden in {fname}"
                assert "document.write" not in content, f"document.write forbidden in {fname}"
                assert not re.search(r"\bfetch\s*\(", content), f"fetch() forbidden in {fname}"
                assert "XMLHttpRequest" not in content, f"XMLHttpRequest forbidden in {fname}"
                assert "WebSocket" not in content, f"WebSocket forbidden in {fname}"


def test_no_positive_clinical_medical_device_claims() -> None:
    files = _iter_repo_text_files(SDK_DIR, WORKSTATION_DIR, PORT_BUNDLE_DIR)
    allowed_neg_prefixes = (
        "non-clinical",
        "non clinical",
        "not a clinical",
        "not clinical",
        "not a cleared clinical",
        "no clinical",
        "zero clinical",
        'zero "clinical"',
        "nonclinical",
    )

    for path in files:
        rel = path.relative_to(WORKSPACE)
        lines = path.read_text(encoding="utf-8").splitlines()
        for lineno, line in enumerate(lines, start=1):
            for match in re.finditer(r"clinical(?:_action_authorized|actionauthorized)?", line, re.IGNORECASE):
                token = match.group(0).lower()
                if token in {"clinical_action_authorized", "clinicalactionauthorized"}:
                    continue
                prefix_window = line[max(0, match.start() - 24) : match.end()].lower()
                if any(neg in prefix_window for neg in allowed_neg_prefixes):
                    continue
                raise AssertionError(
                    f"Disallowed positive 'clinical' medical-device claim in {rel}:{lineno}: {line.strip()}"
                )

    index_html = (WORKSTATION_DIR / "index.html").read_text(encoding="utf-8")
    assert "Zoe Swellmark GEM (1986) Autonomy Workstation" in index_html
    assert "Computational Biomechanics Research Prototype" in index_html
    assert "not a cleared medical device" in index_html.lower()


def test_seven_constitutional_flags_across_sdk_and_workstation() -> None:
    # 1. sdk/autonomy_schemas.json
    schemas = json.loads((SDK_DIR / "autonomy_schemas.json").read_text(encoding="utf-8"))
    const_def = schemas["$defs"]["AutonomyConstitution"]
    props = const_def["properties"]
    for flag, expected in EXPECTED_CONSTITUTION.items():
        assert flag in props, f"Missing constitutional flag {flag} in autonomy_schemas.json"
        prop_spec = props[flag]
        if "const" in prop_spec:
            assert prop_spec["const"] is expected
        elif "enum" in prop_spec:
            assert prop_spec["enum"] == [expected]
        elif "default" in prop_spec:
            assert prop_spec["default"] is expected
        else:
            assert prop_spec.get("type") == "boolean"

    # 2. sdk/autonomy_core.c source contains constitutional defaults
    core_c = (SDK_DIR / "autonomy_core.c").read_text(encoding="utf-8")
    assert "autonomy_get_constitution" in core_c
    for flag in EXPECTED_CONSTITUTION:
        assert flag in core_c

    # 3. workstation/gem_engine.js via Node
    node_code = (
        f"const mod = require({json.dumps(str(WORKSTATION_DIR / 'gem_engine.js'))});\n"
        "const G = (mod && (mod.getConstitution || mod.CONSTITUTION || mod.evaluateVector10)) ? mod : globalThis.GEMEngine;\n"
        "const c = (typeof G.getConstitution === 'function') ? G.getConstitution() : (G.CONSTITUTION || G.evaluateVector10().constitution);\n"
        "console.log(JSON.stringify(c));\n"
    )
    res = subprocess.run(["node", "-e", node_code], capture_output=True, text=True, check=False)
    assert res.returncode == 0, res.stderr
    js_const: dict[str, Any] = json.loads(res.stdout.strip())
    for flag, expected in EXPECTED_CONSTITUTION.items():
        assert js_const[flag] is expected, f"JS constitutional flag {flag} != {expected}"

    # 4. workstation/index.html visible constitutional markers
    html_text = (WORKSTATION_DIR / "index.html").read_text(encoding="utf-8")
    assert "advisory_only" in html_text or "Advisory only" in html_text
    assert "clinical_action_authorized" in html_text or "not a cleared medical device" in html_text.lower()
