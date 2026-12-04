"""Source-level contract, C64 BASIC V2, docs, and hygiene tests."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLIENTS_DIR = ROOT / "clients"
DOCS_DIR = ROOT / "docs"
SPEC_DIR = ROOT / "spec"

CONSTITUTIONAL_FLAGS = (
    "advisory_only",
    "clinical_action_authorized",
    "cure_claim",
    "wet_lab_validation_required",
    "sentience_claimed",
    "zoe_clone_claimed",
    "l5_agi_qualified",
)

LOG_KEYS = ("PAT=", "SES=", "TYPE=", "N=", "M=", "G=", "VG=", "K=")


def _read(rel: str) -> str:
    path = ROOT / rel
    assert path.is_file(), f"Missing required file: {rel}"
    return path.read_text(encoding="utf-8")


def test_ios_swift_client_contract() -> None:
    swift_kernel = _read("clients/ios/AutonomyKernel.swift")
    swift_view = _read("clients/ios/AutonomyDashboardView.swift")
    readme_ios = _read("clients/ios/README_IOS.md")

    for val in ("128", "179", "217"):
        assert val in swift_kernel, f"AutonomyKernel.swift missing threshold {val}"
    for g in ("0", "26", "51", "77", "102", "128", "153", "179", "204", "230", "255"):
        assert g in swift_kernel, f"AutonomyKernel.swift missing 11-point grid value {g}"
    assert "P8AF" in swift_kernel
    assert "20.0" in swift_kernel or "21" in swift_kernel
    assert ">" in swift_kernel
    assert "autonomyKernel" in swift_kernel
    for key in LOG_KEYS:
        assert key in swift_kernel, f"AutonomyKernel.swift missing .LOG key {key}"
    # Unanchored SSN pattern so embedded SSN substrings are rejected
    assert re.search(
        r"(?:\\\\d\{3\}|\\d\{3\}|\[0-9\]\{3\})-(?:\\\\d\{2\}|\\d\{2\}|\[0-9\]\{2\})-(?:\\\\d\{4\}|\\d\{4\}|\[0-9\]\{4\})",
        swift_kernel,
    ), "AutonomyKernel.swift missing SSN-like regex"
    assert not re.search(
        r"\^[^\"\n]*(?:\\\\d\{3\}|\\d\{3\}|\[0-9\]\{3\})-(?:\\\\d\{2\}|\\d\{2\}|\[0-9\]\{2\})-(?:\\\\d\{4\}|\\d\{4\}|\[0-9\]\{4\})[^\"\n]*\$",
        swift_kernel,
    ), "AutonomyKernel.swift SSN regex must be unanchored (no ^ / $)"
    assert "am1.local" in swift_kernel
    assert "URLSession" in swift_kernel
    assert "FileManager" in swift_kernel or "JSONDecoder" in swift_kernel

    assert "fileImporter" in swift_view
    assert "non-clinical" in (swift_view + readme_ios).lower()
    combined_ios = swift_kernel + "\n" + swift_view + "\n" + readme_ios
    for flag in CONSTITUTIONAL_FLAGS:
        assert flag in combined_ios, f"iOS package missing constitutional flag {flag}"


def test_android_kotlin_client_contract() -> None:
    kt_kernel = _read("clients/android/AutonomyKernel.kt")
    kt_screen = _read("clients/android/CartTabletScreen.kt")
    readme_android = _read("clients/android/README_ANDROID.md")

    for val in ("128", "179", "217"):
        assert val in kt_kernel, f"AutonomyKernel.kt missing threshold {val}"
    for g in ("0", "26", "51", "77", "102", "128", "153", "179", "204", "230", "255"):
        assert g in kt_kernel, f"AutonomyKernel.kt missing 11-point grid value {g}"
    assert "P8AF" in kt_kernel
    assert "20.0" in kt_kernel or "21" in kt_kernel
    assert ">" in kt_kernel
    assert "autonomyKernel" in kt_kernel
    for key in LOG_KEYS:
        assert key in kt_kernel, f"AutonomyKernel.kt missing .LOG key {key}"
    # Unanchored SSN pattern using containsMatchIn so embedded SSN substrings are rejected
    assert re.search(
        r"(?:\\\\d\{3\}|\\d\{3\}|\[0-9\]\{3\})-(?:\\\\d\{2\}|\\d\{2\}|\[0-9\]\{2\})-(?:\\\\d\{4\}|\\d\{4\}|\[0-9\]\{4\})",
        kt_kernel,
    ), "AutonomyKernel.kt missing SSN-like regex"
    assert not re.search(
        r"\^[^\"\n]*(?:\\\\d\{3\}|\\d\{3\}|\[0-9\]\{3\})-(?:\\\\d\{2\}|\\d\{2\}|\[0-9\]\{2\})-(?:\\\\d\{4\}|\\d\{4\}|\[0-9\]\{4\})[^\"\n]*\$",
        kt_kernel,
    ), "AutonomyKernel.kt SSN regex must be unanchored (no ^ / $)"
    assert "containsMatchIn" in kt_kernel, (
        "AutonomyKernel.kt must use containsMatchIn for unanchored SSN substring rejection"
    )

    for btn in ("Start Session", "End Block", "End Session", "Instability"):
        assert btn in kt_screen, f"CartTabletScreen.kt missing control {btn!r}"
    assert "56.dp" in kt_screen or "56" in kt_screen
    assert "AM-1" in kt_screen or "am1" in kt_screen.lower()
    assert "offline" in (kt_kernel + kt_screen + readme_android).lower()
    combined_android = kt_kernel + "\n" + kt_screen + "\n" + readme_android
    assert "non-clinical" in combined_android.lower()
    for flag in CONSTITUTIONAL_FLAGS:
        assert flag in combined_android, f"Android package missing constitutional flag {flag}"


def test_c64_basic_v2_client_contract() -> None:
    bas = _read("clients/c64/micro_and_p8.bas")
    readme_c64 = _read("clients/c64/README_C64.md")

    bas_upper = bas.upper()
    assert "EOF(" not in bas_upper, "C64 BASIC V2 MUST NOT use non-existent EOF()"
    assert re.search(r"\bST\b", bas_upper), "C64 BASIC V2 must check ST status variable"
    assert "GET#" in bas_upper, "C64 BASIC V2 must use GET# for binary .P8 reads"
    # Verify GET# zero-byte empty-string handling (ASC fails on "")
    assert '""' in bas and "ASC(" in bas_upper

    # Verify ascending BASIC line numbers
    prev_num = -1
    non_empty = [ln.strip() for ln in bas.splitlines() if ln.strip()]
    assert non_empty, "micro_and_p8.bas must not be empty"
    for ln in non_empty:
        m = re.match(r"^(\d+)\s+\S", ln)
        assert m, f"C64 BASIC V2 line missing integer line number: {ln!r}"
        line_num = int(m.group(1))
        assert line_num > prev_num, f"C64 line numbers not ascending: {line_num} <= {prev_num}"
        prev_num = line_num

    for val in ("128", "179", "217"):
        assert val in bas, f"micro_and_p8.bas missing threshold {val}"
    for byte_val in ("51", "102", "128", "166", "179", "204", "230", "26", "153", "191"):
        assert byte_val in bas, f"micro_and_p8.bas missing canonical vector byte {byte_val}"
    assert "P8AF" in bas_upper
    assert ">" in bas
    for key in LOG_KEYS:
        assert key in bas_upper, f"micro_and_p8.bas missing .LOG key {key}"
    assert "20" in bas and "21" in bas

    combined_c64 = bas + "\n" + readme_c64
    assert "mbf" in readme_c64.lower() or "microsoft binary format" in readme_c64.lower()
    assert "1e-6" in readme_c64.lower() or "10^-6" in readme_c64
    assert "st" in readme_c64.lower()
    assert "non-clinical" in combined_c64.lower()
    for flag in CONSTITUTIONAL_FLAGS:
        assert flag in combined_c64, f"C64 package missing constitutional flag {flag}"


def test_spec_and_architecture_docs_contract() -> None:
    data_contract = _read("spec/DATA_CONTRACT.md")
    arch_doc = _read("docs/MULTI_PLATFORM_ARCHITECTURE.md")

    for term in ("COMPACT2", "P8AF", "128", "179", "217", "GRID_11", "21", "K_uniform"):
        assert term in data_contract, f"DATA_CONTRACT.md missing {term}"
    for key in LOG_KEYS:
        assert key in data_contract, f"DATA_CONTRACT.md missing .LOG key {key}"
    for flag in CONSTITUTIONAL_FLAGS:
        assert flag in data_contract, f"DATA_CONTRACT.md missing constitutional flag {flag}"

    arch_lower = arch_doc.lower()
    # 5 universal design rules
    assert "p(x)" in arch_doc or "edge" in arch_lower
    assert "a_tau" in arch_lower or "k_uniform" in arch_lower
    assert ".p8" in arch_lower and ".log" in arch_lower and "json" in arch_lower
    assert "0.50" in arch_doc and "0.70" in arch_doc and "0.85" in arch_doc
    assert "128" in arch_doc and "179" in arch_doc and "217" in arch_doc
    # 4 phases
    for phase in ("phase 1", "phase 2", "phase 3", "phase 4"):
        assert phase in arch_lower, f"MULTI_PLATFORM_ARCHITECTURE.md missing {phase}"
    # 9-Sister council
    for sister in ("tosi", "zoe", "eliza", "mono"):
        assert sister in arch_lower, f"MULTI_PLATFORM_ARCHITECTURE.md missing sister {sister}"
    for flag in CONSTITUTIONAL_FLAGS:
        assert flag in arch_doc, f"MULTI_PLATFORM_ARCHITECTURE.md missing constitutional flag {flag}"


def test_repo_wide_hygiene_zero_em_dash_and_zero_personal_names() -> None:
    skip_dirs = {".git", "__pycache__", "build", ".pytest_cache", "node_modules"}
    binary_exts = {".p8", ".rlib", ".o", ".class", ".png", ".jpg", ".jpeg", ".gif", ".ico", ".woff2"}

    # Construct forbidden personal-name tokens dynamically so zero personal names appear literally
    forbidden_name_tokens = (
        bytes([110, 105, 99, 104, 111, 108, 97, 115]).decode("ascii"),
        bytes([107, 108, 111, 115, 116, 101, 114]).decode("ascii"),
        bytes([110, 46, 109, 46, 107, 46]).decode("ascii"),
        bytes([110, 46, 107, 46]).decode("ascii"),
    )
    ssn_re = re.compile(r"(?:^|[^0-9-])\d{3}-\d{2}-\d{4}(?:$|[^0-9-])")

    checked_files = 0
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        if any(part in skip_dirs for part in path.relative_to(ROOT).parts):
            continue
        if path.suffix.lower() in binary_exts:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        checked_files += 1
        rel = path.relative_to(ROOT)

        assert "\u2014" not in text, f"Forbidden U+2014 em dash found in {rel}"
        lower = text.lower()
        for tok in forbidden_name_tokens:
            assert tok not in lower, f"Forbidden personal name/initial token found in {rel}"
        forbidden_archive_tok = "poetry" + "-archive"
        assert forbidden_archive_tok not in lower, f"Forbidden private path in {rel}"

        # Check for accidental SSN-like PII literals (allow synthetic dummy 123-45-6789 only in tests/ and kernels/ unit tests)
        is_test_area = rel.parts and rel.parts[0] in {"tests", "kernels"}
        for m in ssn_re.finditer(text):
            if is_test_area and "123-45-6789" in m.group(0):
                continue
            raise AssertionError(f"SSN-like pattern found in {rel}: {m.group(0)!r}")

    assert checked_files > 0
