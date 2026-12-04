"""Black-box acceptance tests for Milestone 1: C++17 Starter Kit & C64 BASIC V2."""

from __future__ import annotations

import csv
import json
import math
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STARTER_DIR = ROOT / "starter"
BUILD_DIR = STARTER_DIR / "build"
PTEST_PATH = STARTER_DIR / "out" / "ptest.p8"
SAMPLE_GAIT_CSV = STARTER_DIR / "data" / "sample_gait.csv"
C64_BAS_PATH = STARTER_DIR / "c64" / "zoe64_autosmall.bas"

CANONICAL_HEX = "0A00336680A6B3CCE61A99BF"
CANONICAL_BYTES = bytes.fromhex(CANONICAL_HEX)
GAIT_EXPECTED_HEX = "10007F96A9BBC9D8E1EAF0CF84A4C4DDEDB5"


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def _independent_kernel(p_values: list[float], taus: list[float] | None = None) -> dict:
    if not p_values:
        raise ValueError("p_values must be non-empty")
    if taus is None:
        taus = [i / 20.0 for i in range(21)]
    clamped = [_clamp01(float(v)) for v in p_values]
    n = len(clamped)
    mean_p = sum(clamped) / n
    a_tau = [sum(1 for v in clamped if v > t) / n for t in taus]
    if len(taus) >= 2:
        k_uniform = sum(
            0.5 * (a_tau[j] + a_tau[j + 1]) * (taus[j + 1] - taus[j])
            for j in range(len(taus) - 1)
        )
    elif len(taus) == 1:
        k_uniform = a_tau[0]
    else:
        k_uniform = 0.0
    a_safe = sum(1 for v in clamped if v > 0.50) / n
    a_good = sum(1 for v in clamped if v > 0.70) / n
    a_very_good = sum(1 for v in clamped if v > 0.85) / n
    return {
        "n": n,
        "mean_p": mean_p,
        "k_uniform": k_uniform,
        "a_safe": a_safe,
        "a_good": a_good,
        "a_very_good": a_very_good,
        "taus": taus,
        "a_tau": a_tau,
        "p_values": clamped,
    }


def _independent_encode_p8(p_values: list[float]) -> bytes:
    n = len(p_values)
    header = bytes([n & 0xFF, (n >> 8) & 0xFF])
    payload = bytes(
        int(math.floor(_clamp01(float(p)) * 255.0 + 0.5)) for p in p_values
    )
    return header + payload


def _parse_gait_csv_independent(csv_path: Path) -> list[float]:
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames is not None
        lower_map = {col.strip().lower(): col for col in reader.fieldnames}
        required = ("knee_flex_deg", "symmetry", "comfort", "smoothness")
        assert all(k in lower_map for k in required)
        scores: list[float] = []
        for row in reader:
            flex = float(row[lower_map["knee_flex_deg"]].strip())
            sym = float(row[lower_map["symmetry"]].strip())
            comf = float(row[lower_map["comfort"]].strip())
            smth = float(row[lower_map["smoothness"]].strip())
            rom_norm = _clamp01(flex / 65.0)
            sym_norm = _clamp01(sym)
            comf_norm = _clamp01(comf)
            smth_norm = _clamp01(smth)
            p_cycle = _clamp01(
                0.30 * rom_norm + 0.30 * sym_norm + 0.25 * comf_norm + 0.15 * smth_norm
            )
            scores.append(p_cycle)
        return scores


def _find_binary(build_dir: Path, name: str) -> Path:
    direct = build_dir / name
    if direct.is_file():
        return direct
    matches = list(build_dir.rglob(name))
    assert matches, f"Expected compiled binary {name} inside {build_dir}"
    return matches[0]


def test_cmake_build_zero_warnings_and_ctest(tmp_path: Path) -> None:
    cmake_lists = STARTER_DIR / "CMakeLists.txt"
    assert cmake_lists.is_file()
    cmake_text = cmake_lists.read_text(encoding="utf-8")
    assert "\u2014" not in cmake_text
    assert "-Wall" in cmake_text and "-Wextra" in cmake_text and "-Werror" in cmake_text
    assert "17" in cmake_text

    # Canonical build and CTest execution inside starter/build
    cfg = subprocess.run(
        ["cmake", "-S", str(STARTER_DIR), "-B", str(BUILD_DIR)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert cfg.returncode == 0, f"cmake configure failed:\n{cfg.stdout}\n{cfg.stderr}"

    bld = subprocess.run(
        ["cmake", "--build", str(BUILD_DIR)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert bld.returncode == 0, f"cmake build failed:\n{bld.stdout}\n{bld.stderr}"
    assert "warning:" not in (bld.stdout + bld.stderr).lower()

    tst = subprocess.run(
        ["ctest", "--test-dir", str(BUILD_DIR), "--output-on-failure"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert tst.returncode == 0, f"ctest failed:\n{tst.stdout}\n{tst.stderr}"

    # Clean isolated build in tmp_path to guarantee zero compiler warnings on fresh compile
    clean_build = tmp_path / "clean_build"
    cfg_clean = subprocess.run(
        ["cmake", "-S", str(STARTER_DIR), "-B", str(clean_build)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert cfg_clean.returncode == 0, cfg_clean.stderr

    bld_clean = subprocess.run(
        ["cmake", "--build", str(clean_build)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert bld_clean.returncode == 0, bld_clean.stdout + bld_clean.stderr
    combined_clean = (bld_clean.stdout + "\n" + bld_clean.stderr).lower()
    assert "warning:" not in combined_clean, f"Unexpected compiler warning:\n{combined_clean}"

    tst_clean = subprocess.run(
        ["ctest", "--test-dir", str(clean_build), "--output-on-failure"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert tst_clean.returncode == 0, tst_clean.stdout + tst_clean.stderr


def test_zoe_starter_golden_ptest_p8(tmp_path: Path) -> None:
    assert PTEST_PATH.is_file(), f"Missing canonical output {PTEST_PATH}"
    golden_bytes = PTEST_PATH.read_bytes()
    assert len(golden_bytes) == 12
    assert golden_bytes == CANONICAL_BYTES

    exe = _find_binary(BUILD_DIR, "zoe_starter")
    temp_out = tmp_path / "nested" / "ptest.p8"
    res = subprocess.run(
        [str(exe), str(temp_out)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stdout + res.stderr
    assert temp_out.is_file()
    assert temp_out.read_bytes() == CANONICAL_BYTES

    # Verify default output invocation from ROOT writes exact 12 bytes
    res_default = subprocess.run(
        [str(exe)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_default.returncode == 0, res_default.stdout + res_default.stderr
    assert PTEST_PATH.read_bytes() == CANONICAL_BYTES

    out_norm = res.stdout.upper().replace(" ", "")
    assert CANONICAL_HEX in out_norm
    assert "0.56" in res.stdout
    assert "0.535" in res.stdout


def test_zoe_csv_ingest_sample_gait_parity(tmp_path: Path) -> None:
    assert SAMPLE_GAIT_CSV.is_file()
    p_scores = _parse_gait_csv_independent(SAMPLE_GAIT_CSV)
    py_kernel = _independent_kernel(p_scores)
    py_p8 = _independent_encode_p8(p_scores)
    assert py_kernel["n"] == 16
    assert py_p8.hex().upper() == GAIT_EXPECTED_HEX

    ingest_exe = _find_binary(BUILD_DIR, "zoe_csv_ingest")
    out_p8 = tmp_path / "gait.p8"
    out_json = tmp_path / "gait_summary.json"
    res = subprocess.run(
        [str(ingest_exe), str(SAMPLE_GAIT_CSV), str(out_p8), str(out_json)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stdout + res.stderr
    assert out_p8.is_file() and out_json.is_file()
    assert out_p8.read_bytes() == py_p8

    data = json.loads(out_json.read_text(encoding="utf-8"))
    assert data["n"] == py_kernel["n"]
    assert data["mean_p"] == pytest.approx(py_kernel["mean_p"], abs=1e-6)
    assert data["k_uniform"] == pytest.approx(py_kernel["k_uniform"], abs=1e-6)
    assert data["a_safe"] == pytest.approx(py_kernel["a_safe"], abs=1e-6)
    assert data["a_good"] == pytest.approx(py_kernel["a_good"], abs=1e-6)
    assert data["a_very_good"] == pytest.approx(py_kernel["a_very_good"], abs=1e-6)
    assert data["p8_hex"].replace(" ", "").upper() == GAIT_EXPECTED_HEX
    assert len(data["p_values"]) == 16
    for got_p, exp_p in zip(data["p_values"], p_scores):
        assert got_p == pytest.approx(exp_p, abs=1e-5)

    assert data["advisory_only"] is True
    assert data["clinical_action_authorized"] is False
    assert data["cure_claim"] is False
    assert data["wet_lab_validation_required"] is True
    assert data["sentience_claimed"] is False
    assert data["zoe_clone_claimed"] is False
    assert data["l5_agi_qualified"] is False
    assert "\u2014" not in out_json.read_text(encoding="utf-8")

    # Empty CSV must fail cleanly with non-zero exit code
    bad_csv = tmp_path / "empty.csv"
    bad_csv.write_text("cycle_id,knee_flex_deg,symmetry,comfort,smoothness\n", encoding="utf-8")
    bad_res = subprocess.run(
        [str(ingest_exe), str(bad_csv), str(tmp_path / "bad.p8")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert bad_res.returncode != 0


def test_c64_basic_v2_script_contract() -> None:
    assert C64_BAS_PATH.is_file()
    text = C64_BAS_PATH.read_text(encoding="utf-8")
    assert "\u2014" not in text
    assert not any("a" <= ch <= "z" for ch in text), "C64 BASIC V2 must be uppercase only"

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    assert len(lines) >= 10
    for line in lines:
        assert re.match(r"^\d+\s+", line), f"Missing line number in: {line}"

    assert "OPEN 2,8,2" in text
    assert "PTEST.P8,S,R" in text
    assert "GET#2,A$" in text
    assert "S=ST" in text
    assert "ASC(A$+CHR$(0))" in text
    assert "S AND 64" in text
    assert "CLOSE 2" in text
    assert "CHR$(160)" in text
    assert '"ZOE 64 - TINY AUTONOMY ANALYZER"' in text
    assert "% P>0.50" in text
    assert "% P>0.70" in text
    assert "% P>0.85" in text
    assert '"ZOE: LET\'S TALK ABOUT HOW THAT FELT."' in text

    # Verify EOI (ST=64) still processes the last byte before closing channel 2
    idx_open = text.index("OPEN 2,8,2")
    idx_get = text.index("GET#2,A$")
    idx_asc = text.index("ASC(A$+CHR$(0))")
    idx_eoi = text.index("S AND 64")
    idx_close = text.rindex("CLOSE 2")
    assert idx_open < idx_get < idx_asc < idx_close
    assert idx_get < idx_eoi < idx_close
