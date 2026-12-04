"""Hygiene, strict CSP, zero-CDN, isolation, and constitutional acceptance tests."""

from __future__ import annotations

import hashlib
from pathlib import Path
import re
import pytest

from zoe_gam1.constitution import (
    CONSTITUTIONAL_FRAMING,
    ConstitutionalFraming,
    assert_constitutional_invariants,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
SCAN_EXTENSIONS = {".py", ".md", ".json", ".html", ".css", ".js", ".toml"}
IGNORE_DIRS = {"__pycache__", ".pytest_cache", ".git", ".venv"}

# SHA-256 digests of lowercased personal name tokens forbidden anywhere in the repo
FORBIDDEN_NAME_TOKEN_SHA256 = {
    "4da7f1a0c85da550df11f32ee21e48126a15f4f9ca03cc7987eef38e83ce851e",
    "a6b70a8a5074fc12ed70d61d05fffa30a5bec120ed140cf009b8a6302328360b",
    "34550715062af006ac4fab288de67ecb44793c3a05c475227241535f6ef7a81b",
}

EXPECTED_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data:; object-src 'none'; base-uri 'self'"
)

FORBIDDEN_CDN_HOSTS = (
    "fonts.googleapis.com",
    "fonts.gstatic.com",
    "unpkg.com",
    "cdn.jsdelivr.net",
    "cdnjs.cloudflare.com",
    "stackpath.bootstrapcdn.com",
)

FORBIDDEN_VENDOR_TERMS = (
    "ekso",
    "rewalk",
    "cyberdyne",
    "hocoma",
    "bionik",
    "parker hannifin",
    "indego",
    "wandercraft",
    "trexo",
    "stm32",
    "nvidia",
    "bosch",
    "ti.com",
    "texas instruments",
    "nordic semiconductor",
    "maxon",
)

REF_PY_PATH = Path("/home/cowboy/Downloads/exo_rehab_accessible_volume.py")
REF_PY_SHA256 = "35c30b5e95458a9eb2bd263e7d5fb55815286a795446d02b7914f8d60a9faa98"
REF_HTML_SHA256 = "54e47b958e7ee94f0989d8331c459f99d1339eea78ec140bf8119c23c69cbff9"


def _iter_project_files():
    for path in sorted(REPO_ROOT.rglob("*")):
        if not path.is_file():
            continue
        if any(part in IGNORE_DIRS for part in path.parts):
            continue
        if path.suffix.lower() in SCAN_EXTENSIONS:
            yield path


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def test_constitutional_framing_flags_and_disclaimer():
    assert isinstance(CONSTITUTIONAL_FRAMING, ConstitutionalFraming)
    assert CONSTITUTIONAL_FRAMING.advisory_only is True
    assert CONSTITUTIONAL_FRAMING.clinical_action_authorized is False
    assert CONSTITUTIONAL_FRAMING.cure_claim is False
    assert CONSTITUTIONAL_FRAMING.wet_lab_validation_required is True
    assert CONSTITUTIONAL_FRAMING.sentience_claimed is False
    assert CONSTITUTIONAL_FRAMING.zoe_clone_claimed is False
    assert CONSTITUTIONAL_FRAMING.l5_agi_qualified is False
    assert "not a cleared medical device" in CONSTITUTIONAL_FRAMING.disclaimer.lower()

    assert_constitutional_invariants(CONSTITUTIONAL_FRAMING)
    assert_constitutional_invariants(CONSTITUTIONAL_FRAMING.to_dict())

    bad = dict(CONSTITUTIONAL_FRAMING.to_dict())
    bad["clinical_action_authorized"] = True
    with pytest.raises((AssertionError, ValueError)):
        assert_constitutional_invariants(bad)


def test_zero_em_dashes_and_zero_personal_names_everywhere():
    em_dash = "\u2014"
    files = list(_iter_project_files())
    assert len(files) >= 10

    for path in files:
        text = path.read_text(encoding="utf-8")
        assert em_dash not in text, f"Forbidden U+2014 em dash found in {path}"

        for token in re.findall(r"[a-zA-Z]+", text):
            digest = hashlib.sha256(token.lower().encode("utf-8")).hexdigest()
            assert digest not in FORBIDDEN_NAME_TOKEN_SHA256, (
                f"Forbidden personal name token found in {path}"
            )


def test_dashboard_and_port_bundle_zero_cdn_strict_csp_and_no_inline_code():
    for folder_name in ("dashboard", "port_bundle"):
        folder = REPO_ROOT / folder_name
        assert folder.is_dir(), f"Missing directory {folder}"
        html_files = list(folder.glob("*.html"))
        assert html_files, f"No HTML files in {folder}"

        for html_path in html_files:
            html = html_path.read_text(encoding="utf-8")
            assert EXPECTED_CSP in html, f"Missing strict CSP in {html_path}"
            assert "<style" not in html.lower(), f"Inline <style> tag in {html_path}"
            assert not re.search(r"\sstyle\s*=", html, flags=re.IGNORECASE), (
                f"Inline style= attribute in {html_path}"
            )
            assert not re.search(r"\son[a-z]+\s*=", html, flags=re.IGNORECASE), (
                f"Inline on*= event handler in {html_path}"
            )
            for host in FORBIDDEN_CDN_HOSTS:
                assert host not in html.lower(), f"External CDN host {host} in {html_path}"

        for asset in list(folder.glob("*.js")) + list(folder.glob("*.css")):
            text = asset.read_text(encoding="utf-8")
            for host in FORBIDDEN_CDN_HOSTS:
                assert host not in text.lower(), f"External CDN host {host} in {asset}"
            assert "http://" not in text.lower() and "https://" not in text.lower(), (
                f"Remote URL found in {asset}"
            )

        app_js = (folder / "app.js").read_text(encoding="utf-8")
        assert ".style." not in app_js, f"Direct element.style.* mutation in {folder / 'app.js'}"
        assert "setAttribute(\"style\"" not in app_js and "setAttribute('style'" not in app_js
        assert "fetch(" not in app_js, f"Unexpected fetch() breaking file:// parity in {folder / 'app.js'}"


def test_port_bundle_self_contained_and_vendor_neutral():
    port_dir = REPO_ROOT / "port_bundle"
    required = (
        "index.html",
        "styles.css",
        "app.js",
        "data.js",
        "report_sample.md",
        "report_sample.html",
        "README_PORTABLE.md",
    )
    for name in required:
        assert (port_dir / name).is_file(), f"Missing port_bundle/{name}"

    for path in port_dir.iterdir():
        if not path.is_file() or path.suffix.lower() not in SCAN_EXTENSIONS:
            continue
        text = path.read_text(encoding="utf-8")
        low = text.lower()
        assert "../" not in text, f"Parent path escape ../ found in {path}"
        for vendor in FORBIDDEN_VENDOR_TERMS:
            assert not re.search(r"\b" + re.escape(vendor) + r"\b", low), (
                f"Vendor endorsement term '{vendor}' found in {path}"
            )


def test_required_docs_contain_non_clinical_disclaimer():
    required_docs = [
        REPO_ROOT / "README.md",
        REPO_ROOT / "GAM1_HARDWARE_BLUEPRINT.md",
        REPO_ROOT / "RESEARCH_SOP_CHECKLIST.md",
        REPO_ROOT / "port_bundle" / "report_sample.md",
        REPO_ROOT / "port_bundle" / "report_sample.html",
        REPO_ROOT / "port_bundle" / "README_PORTABLE.md",
        REPO_ROOT / "dashboard" / "index.html",
        REPO_ROOT / "port_bundle" / "index.html",
    ]
    for path in required_docs:
        assert path.is_file(), f"Missing doc/UI file: {path}"
        low = path.read_text(encoding="utf-8").lower()
        assert "not a cleared medical device" in low, f"Missing disclaimer in {path}"


def test_read_only_reference_inputs_checksums_unchanged():
    assert REF_PY_PATH.is_file()
    assert _sha256_file(REF_PY_PATH) == REF_PY_SHA256

    html_matches = list(
        Path("/home/cowboy/Downloads").glob("*_behavioral_tomography_suite_visual_architecture_verification_summary.html")
    )
    assert len(html_matches) == 1
    assert _sha256_file(html_matches[0]) == REF_HTML_SHA256
