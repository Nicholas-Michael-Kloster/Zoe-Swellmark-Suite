from __future__ import annotations

import math
import re
import struct
import subprocess
from pathlib import Path
from typing import Dict, List

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures"
PLM_FILE = ROOT / "plm" / "autocon.plm"
AUTOCON_BIN = ROOT / "c99" / "autocon"
AUTOCON_SRC = ROOT / "c99" / "src" / "autocon_main.c"
ZOE_EDGE_SRC = ROOT / "c99" / "src" / "zoe_edge.c"


# ---------------------------------------------------------------------------
# Independent PL/M-80 Fixed-Point (0..10000) Reference Model
# ---------------------------------------------------------------------------

def plm_parse_scaled_line(line: str) -> int | None:
    """Exact reference model for PL/M-80 PARSE$SCALED (SPEC.md Section 6)."""
    s = line.lstrip(" \t").rstrip(" \t\r\n")
    if not s or s.startswith("#"):
        return None
    if s[0] not in ("0", "1"):
        raise ValueError(f"Invalid leading char in line: {line!r}")
    int_part = int(s[0])
    pos = 1
    if pos < len(s) and s[pos] != ".":
        raise ValueError(f"Expected '.' or end of line in: {line!r}")
    frac_digits: List[int] = []
    if pos < len(s) and s[pos] == ".":
        pos += 1
        if pos >= len(s):
            raise ValueError(f"Trailing '.' with no digits in: {line!r}")
        while pos < len(s):
            ch = s[pos]
            if not ("0" <= ch <= "9"):
                raise ValueError(f"Non-digit fractional char in: {line!r}")
            frac_digits.append(int(ch))
            pos += 1
    if int_part == 1:
        if any(d != 0 for d in frac_digits):
            raise ValueError(f"Value > 1.0 in: {line!r}")
        return 10000
    # int_part == 0: take up to 4 digits, pad right with 0, round-half-up on 5th digit
    v = 0
    for idx in range(4):
        d = frac_digits[idx] if idx < len(frac_digits) else 0
        v = v * 10 + d
    if len(frac_digits) >= 5 and frac_digits[4] >= 5 and v < 10000:
        v += 1
    return v


def plm_parse_p_file(path: Path) -> List[int]:
    scaled: List[int] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        val = plm_parse_scaled_line(line)
        if val is not None:
            scaled.append(val)
    return scaled


def plm_parse_pbin_file(path: Path) -> List[int]:
    raw = path.read_bytes()
    assert len(raw) >= 14 and raw[:4] == b"APBF"
    magic, ver, p_type, phase, res, n, pid_len, sid_len = struct.unpack("<4sBBBBI B B", raw[:14])
    assert ver == 1 and p_type <= 4 and phase <= 3 and res == 0
    off = 14 + pid_len + sid_len
    assert len(raw) == off + 4 * n
    vals = struct.unpack("<" + "f" * n, raw[off:]) if n > 0 else ()
    out: List[int] = []
    for p in vals:
        assert math.isfinite(p) and 0.0 <= p <= 1.0
        sv = int(math.floor(float(p) * 10000.0 + 0.5))
        if sv < 0:
            sv = 0
        elif sv > 10000:
            sv = 10000
        out.append(sv)
    return out


def plm_compute_metrics(scaled: List[int]) -> Dict[str, object]:
    n = len(scaled)
    hist = [0] * 10
    if n == 0:
        return {
            "N": 0, "MEAN_P": 0, "A_050": 0, "A_070": 0, "A_085": 0,
            "MIN_P": 0, "MAX_P": 0, "HIST": hist, "K_UNIFORM": 0,
        }
    sum_hi = 0
    sum_lo = 0
    cnt_050 = 0
    cnt_070 = 0
    cnt_085 = 0
    min_p = 10000
    max_p = 0
    for v in scaled:
        # Simulate 16-bit (SUM$HI, SUM$LO) unsigned carry arithmetic
        sum_lo += v
        if sum_lo >= 65536:
            sum_hi += sum_lo >> 16
            sum_lo &= 0xFFFF
        if v > 5000:
            cnt_050 += 1
        if v > 7000:
            cnt_070 += 1
        if v > 8500:
            cnt_085 += 1
        if v < min_p:
            min_p = v
        if v > max_p:
            max_p = v
        b = 9 if v == 10000 else (v // 1000)
        hist[b] += 1
    total_sum = (sum_hi << 16) | sum_lo
    assert total_sum == sum(scaled)
    mean_p = total_sum // n
    a_050 = (cnt_050 * 10000) // n
    a_070 = (cnt_070 * 10000) // n
    a_085 = (cnt_085 * 10000) // n
    return {
        "N": n, "MEAN_P": mean_p, "A_050": a_050, "A_070": a_070, "A_085": a_085,
        "MIN_P": min_p, "MAX_P": max_p, "HIST": hist, "K_UNIFORM": mean_p,
    }


def _expected_lines(m: Dict[str, object]) -> Tuple[str, str, str]:
    hist = m["HIST"]
    assert isinstance(hist, list)
    s_line = (
        f"SUMMARY N={m['N']} MEAN_P={m['MEAN_P']} A_050={m['A_050']} "
        f"A_070={m['A_070']} A_085={m['A_085']} MIN_P={m['MIN_P']} MAX_P={m['MAX_P']} "
        f"ADVISORY_ONLY=1 CLINICAL_ACTION_AUTHORIZED=0"
    )
    bins = " ".join(f"B{i}={hist[i]}" for i in range(10))
    h_line = f"HIST {bins} ADVISORY_ONLY=1 CLINICAL_ACTION_AUTHORIZED=0"
    k_line = f"K_UNIFORM={m['K_UNIFORM']} ADVISORY_ONLY=1 CLINICAL_ACTION_AUTHORIZED=0"
    return s_line, h_line, k_line


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_plm_source_structure() -> None:
    assert PLM_FILE.exists(), f"Missing {PLM_FILE}"
    src = PLM_FILE.read_text(encoding="utf-8")
    upper = src.upper()
    assert "AUTOCON:" in upper and "END AUTOCON" in upper
    for token in (
        "PARSE$SCALED",
        "SUMMARY",
        "HIST",
        "COMPUTE$K$UNIFORM",
        "BYTE",
        "ADDRESS",
        "LITERALLY",
        "SUM$HI",
        "SUM$LO",
        "CNT$050",
        "MEAN$P",
    ):
        assert token in upper, f"Missing PL/M-80 identifier/keyword {token} in {PLM_FILE}"
    assert ("MON1" in upper or "MON2" in upper), "Expected CP/M BDOS MON1/MON2 declaration in plm/autocon.plm"


def test_c99_autocon_zero_heap_symbols_and_source() -> None:
    assert AUTOCON_BIN.exists(), f"Missing compiled binary {AUTOCON_BIN}"
    proc = subprocess.run(["/usr/bin/nm", "-u", str(AUTOCON_BIN)], capture_output=True, text=True, timeout=15)
    assert proc.returncode == 0, f"nm failed: {proc.stderr}"
    undefined_syms = set()
    for ln in proc.stdout.splitlines():
        parts = ln.strip().split()
        if parts:
            undefined_syms.add(parts[-1].split("@")[0])
    for heap_fn in ("malloc", "calloc", "realloc", "free"):
        assert heap_fn not in undefined_syms, f"Heap symbol {heap_fn} found in {AUTOCON_BIN}!"

    for src_path in (AUTOCON_SRC, ZOE_EDGE_SRC):
        assert src_path.exists(), f"Missing {src_path}"
        txt = src_path.read_text(encoding="utf-8")
        assert not re.search(r"\b(malloc|calloc|realloc|free)\s*\(", txt), (
            f"Heap allocator call found in {src_path}"
        )


@pytest.mark.parametrize(
    "fixture_name",
    [
        "golden_plm_empty.p",
        "golden_plm_edge.p",
        "golden_arm_early.p",
        "golden_wc_late.p",
        "golden_arm_early.pbin",
    ],
)
def test_plm_semantics_parity_on_fixtures(fixture_name: str) -> None:
    fpath = FIXTURES / fixture_name
    scaled = plm_parse_pbin_file(fpath) if fpath.suffix == ".pbin" else plm_parse_p_file(fpath)
    metrics = plm_compute_metrics(scaled)
    exp_s, exp_h, exp_k = _expected_lines(metrics)

    for mode, expected in [
        ("summary", [exp_s]),
        ("hist", [exp_h]),
        ("k_uniform", [exp_k]),
        ("all", [exp_s, exp_h, exp_k]),
    ]:
        proc = subprocess.run([str(AUTOCON_BIN), mode, str(fpath)], capture_output=True, text=True, timeout=15)
        assert proc.returncode == 0, f"autocon {mode} {fixture_name} failed: {proc.stderr}"
        lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
        assert lines == expected, f"Mismatch for {mode} on {fixture_name}:\ngot: {lines}\nexp: {expected}"


def test_plm_large_n_32bit_sum_carry_and_pbin_roundtrip(tmp_path: Path) -> None:
    # N = 1000 values where total scaled sum >> 65535 (tests 32-bit SUM$HI carry)
    p_file = tmp_path / "large_1000.p"
    lines = [
        "# AUTONOMY_P_LOG v1",
        "# p_type=knee_gait",
        "# rehab_phase=late",
        "# patient_id=SUBJ_LARGE",
        "# session_id=S100",
        "# count=1000",
    ]
    raw_vals = [((i * 73) % 10001) / 10000.0 for i in range(1000)]
    for v in raw_vals:
        lines.append(f"{v:.4f}")
    p_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    scaled = plm_parse_p_file(p_file)
    assert sum(scaled) > 65535
    metrics = plm_compute_metrics(scaled)
    exp_s, exp_h, exp_k = _expected_lines(metrics)

    proc = subprocess.run([str(AUTOCON_BIN), "all", str(p_file)], capture_output=True, text=True, timeout=15)
    assert proc.returncode == 0, proc.stderr
    got_lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
    assert got_lines == [exp_s, exp_h, exp_k]

    # Also test .pbin with autocon
    pbin_file = tmp_path / "large_1000.pbin"
    hdr = struct.pack("<4sBBBBI B B", b"APBF", 1, 0, 3, 0, len(raw_vals), 10, 4)
    pbin_file.write_bytes(hdr + b"SUBJ_LARGE" + b"S100" + struct.pack("<" + "f" * len(raw_vals), *raw_vals))
    scaled_bin = plm_parse_pbin_file(pbin_file)
    m_bin = plm_compute_metrics(scaled_bin)
    exp_bin = list(_expected_lines(m_bin))
    proc2 = subprocess.run([str(AUTOCON_BIN), "all", str(pbin_file)], capture_output=True, text=True, timeout=15)
    assert proc2.returncode == 0, proc2.stderr
    assert [ln.strip() for ln in proc2.stdout.splitlines() if ln.strip()] == exp_bin


@pytest.mark.parametrize("bad_line", ["1.0001", "-0.1", "2.0", "0.abc", "0."])
def test_plm_autocon_rejects_invalid_p_lines(tmp_path: Path, bad_line: str) -> None:
    bad_p = tmp_path / "bad.p"
    bad_p.write_text(f"# AUTONOMY_P_LOG v1\n0.5000\n{bad_line}\n", encoding="utf-8")
    proc = subprocess.run([str(AUTOCON_BIN), "summary", str(bad_p)], capture_output=True, text=True, timeout=15)
    assert proc.returncode != 0, f"c99/autocon failed to reject invalid line {bad_line!r}"
