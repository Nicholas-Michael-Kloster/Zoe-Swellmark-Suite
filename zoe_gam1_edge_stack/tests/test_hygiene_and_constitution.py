from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parent.parent

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "target", ".mypy_cache", ".ruff_cache"}
BINARY_SUFFIXES = {".o", ".rlib", ".a", ".so", ".dylib", ".dll", ".exe", ".pbin", ".png", ".jpg", ".pdf", ".pyc"}
BINARY_FILENAMES = {"autocon", "zoe_edge_cli", "zoe_edge_tests"}

EM_DASH = chr(0x2014)

# Encoded forbidden personal creator identifiers so this test file remains clean under self-scan.
FORBIDDEN_PERSONAL_HEX = [
    "6b6c6f73746572",      # surname
    "6e6963686f6c6173",    # given name
    "6e2e6b2e",            # initials 2-letter
    "6e2e6d2e6b2e",        # initials 3-letter
    "64722e206b",          # title + initial
]


def _iter_text_files(base: Path) -> Iterable[Path]:
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() in BINARY_SUFFIXES or path.name in BINARY_FILENAMES:
            continue
        raw = path.read_bytes()
        if b"\x00" in raw:
            continue
        yield path


def test_zero_em_dashes_and_zero_personal_names() -> None:
    forbidden_terms = [bytes.fromhex(h).decode("ascii") for h in FORBIDDEN_PERSONAL_HEX]
    em_dash_hits = []
    personal_hits = []

    for fpath in _iter_text_files(ROOT):
        text = fpath.read_text(encoding="utf-8", errors="replace")
        rel = fpath.relative_to(ROOT)
        if EM_DASH in text:
            em_dash_hits.append(str(rel))
        lowered = text.lower()
        for term in forbidden_terms:
            if term in lowered:
                personal_hits.append((str(rel), term))

    assert not em_dash_hits, f"Found U+2014 em dashes in: {em_dash_hits}"
    assert not personal_hits, f"Found personal name/initial leaks in: {personal_hits}"


def test_studio_and_port_bundle_security_hygiene() -> None:
    for folder_name in ("studio", "port_bundle"):
        folder = ROOT / folder_name
        assert folder.is_dir(), f"Missing directory {folder}"
        for fname in ("index.html", "styles.css", "engine.js", "presets.js", "app.js"):
            fpath = folder / fname
            assert fpath.exists(), f"Missing {fpath}"
            txt = fpath.read_text(encoding="utf-8")
            # Zero external CDN or remote URLs (allow local 127.0.0.1 or w3.org SVG namespace only if ever needed, never http/https scripts/cdns)
            urls = re.findall(r"https?://[^\s'\"<>)]+", txt, flags=re.I)
            bad_urls = [u for u in urls if not u.startswith("http://127.0.0.1")]
            assert not bad_urls, f"External URL found in {fpath}: {bad_urls}"
            if fname.endswith(".html"):
                assert "<style" not in txt.lower(), f"Inline <style> found in {fpath}"
                assert not re.search(r"\sstyle\s*=", txt, re.I), f"Inline style= found in {fpath}"
                assert not re.search(r"\son[a-z]+\s*=", txt, re.I), f"Inline on*= handler found in {fpath}"
            if fname.endswith(".js"):
                assert ".style." not in txt, f"JS .style. mutation found in {fpath}"


def test_c99_zero_heap_allocation() -> None:
    for rel in ("c99/src/autocon_main.c", "c99/src/zoe_edge.c"):
        fpath = ROOT / rel
        assert fpath.exists(), f"Missing {fpath}"
        txt = fpath.read_text(encoding="utf-8")
        assert not re.search(r"\b(malloc|calloc|realloc|free)\s*\(", txt), (
            f"Dynamic heap allocation found in {rel}"
        )


def test_docs_and_constitutional_invariants() -> None:
    expected_docs = [
        "README.md",
        "docs/REGULATORY_AND_QA_PACKET.md",
        "docs/GREEN_TIME_TRAINING_GUIDE.md",
        "docs/PILOT_STUDY_PROTOCOL_SPIRIT_CONSORT.md",
        "docs/PHASED_PRODUCTION_ROADMAP.md",
    ]
    for rel in expected_docs:
        fpath = ROOT / rel
        assert fpath.exists(), f"Missing required doc: {rel}"
        txt = fpath.read_text(encoding="utf-8")
        assert "Swellmark" in txt, f"Missing Zoe Swellmark branding in {rel}"

    reg_doc = (ROOT / "docs/REGULATORY_AND_QA_PACKET.md").read_text(encoding="utf-8")
    for flag in (
        "advisory_only",
        "clinical_action_authorized",
        "cure_claim",
        "wet_lab_validation_required",
        "sentience_claimed",
        "zoe_clone_claimed",
        "l5_agi_qualified",
    ):
        assert flag in reg_doc, f"Missing constitutional invariant {flag} in docs/REGULATORY_AND_QA_PACKET.md"

    studio_blob = "\n".join(
        (ROOT / "studio" / f).read_text(encoding="utf-8")
        for f in ("index.html", "engine.js", "presets.js", "app.js")
    )
    assert "Swellmark" in studio_blob
    assert "advisory_only" in studio_blob
    assert "clinical_action_authorized" in studio_blob
    assert "cure_claim" in studio_blob


def test_git_init_readiness() -> None:
    for req_file in (".gitignore", "Makefile", "README.md", "pyproject.toml", "rust/Cargo.toml"):
        assert (ROOT / req_file).exists(), f"Missing scaffold file {req_file}"
    for req_dir in (
        "c99", "cpp17", "rust", "python/zoe_edge_stack", "plm", "docs", "studio", "port_bundle", "tests"
    ):
        assert (ROOT / req_dir).is_dir(), f"Missing directory {req_dir}"

    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    for pattern in ("__pycache__", ".pytest_cache", "*.o"):
        assert pattern in gitignore, f"Expected {pattern!r} in .gitignore"
    assert ("*.rlib" in gitignore or "libzoe_edge.rlib" in gitignore), "Expected .rlib ignore rule in .gitignore"
