"""Constitutional, branding, typography, offline CSP, and studio sync hygiene tests."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from bridge import am1_c64_sender
from zoe_c64.constants import CONSTITUTIONAL_NOTICE

ROOT = Path(__file__).resolve().parent.parent

TEXT_EXTENSIONS = {
    ".py",
    ".c",
    ".h",
    ".ino",
    ".md",
    ".bas",
    ".asm",
    ".html",
    ".css",
    ".js",
    ".txt",
}

SKIP_DIRS = {"__pycache__", ".git", ".pytest_cache"}

# Encoded tokens so forbidden personal identifiers do not appear literally in test code.
_FORBIDDEN_NAME_TOKENS = (
    bytes.fromhex("6e6963686f6c6173").decode("ascii"),
    bytes.fromhex("6b6c6f73746572").decode("ascii"),
)

_FORBIDDEN_CDN_RE = re.compile(
    r"https?://(?:cdn\.|unpkg\.com|cdn\.jsdelivr\.net|cdnjs\.cloudflare\.com|"
    r"fonts\.googleapis\.com|fonts\.gstatic\.com|ajax\.googleapis\.com)",
    re.IGNORECASE,
)


def _iter_repo_text_files() -> list[Path]:
    files: list[Path] = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.name == "Makefile" or path.suffix.lower() in TEXT_EXTENSIONS:
            # Skip binary/CR-only archival host copies in c64/build/ if desired,
            # though SUBJ07_W3D2_AUTON.TXT is ASCII text and safe to scan too.
            files.append(path)
    return files


def test_zero_em_dash_and_zero_personal_names_and_zero_cdns() -> None:
    """Every repo text file has zero U+2014 em dashes, zero personal names, and zero CDN URLs."""
    text_files = _iter_repo_text_files()
    assert text_files, "expected non-empty repository file set"

    em_dash = "\u2014"
    for path in text_files:
        raw = path.read_text(encoding="utf-8")
        assert em_dash not in raw, f"U+2014 em dash found in {path.relative_to(ROOT)}"

        lower = raw.lower()
        for token in _FORBIDDEN_NAME_TOKENS:
            assert token not in lower, f"forbidden personal identifier found in {path.relative_to(ROOT)}"

        assert not _FORBIDDEN_CDN_RE.search(raw), f"external CDN URL found in {path.relative_to(ROOT)}"


def test_constitutional_invariants_in_code_and_docs() -> None:
    """Constitutional non-clinical invariants hold across Python modules and documentation."""
    expected = {
        "advisory_only": True,
        "clinical_action_authorized": False,
        "cure_claim": False,
        "wet_lab_validation_required": True,
        "sentience_claimed": False,
        "zoe_clone_claimed": False,
        "l5_agi_qualified": False,
    }
    for key, val in expected.items():
        assert CONSTITUTIONAL_NOTICE[key] is val
        assert am1_c64_sender.CONSTITUTIONAL_FLAGS[key] is val

    for doc_rel in ("README.md", "docs/C64_HARDWARE_AND_PRODUCTION_GUIDE.md"):
        doc_path = ROOT / doc_rel
        assert doc_path.is_file(), f"missing {doc_rel}"
        doc_text = doc_path.read_text(encoding="utf-8")
        assert "advisory_only" in doc_text
        assert "clinical_action_authorized" in doc_text
        assert "not a cleared medical device" in doc_text.lower()


def test_sync_studio_check_passes() -> None:
    """scripts/sync_studio.py --check verifies byte-sync of studio/, port_bundle/, and $C000 bytecode."""
    sync_script = ROOT / "scripts" / "sync_studio.py"
    assert sync_script.is_file(), f"missing {sync_script}"
    res = subprocess.run(
        [sys.executable, str(sync_script), "--check"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert res.returncode == 0, f"sync_studio.py --check failed:\n{res.stdout}\n{res.stderr}"
