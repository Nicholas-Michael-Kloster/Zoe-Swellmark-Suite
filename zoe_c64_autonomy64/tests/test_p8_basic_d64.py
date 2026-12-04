"""Black-box acceptance tests for .P8 formats, .SEQ summaries, BASIC V2 .PRG, and .D64 images."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

from zoe_c64.constants import (
    GOLDEN_AUTOSMALL_FLOATS,
    GOLDEN_AUTOSMALL_HEX,
    PTYPE_NAMES,
    T_050,
    T_070,
    T_085,
)
from zoe_c64.p8_format import (
    compute_k_uniform_bytes,
    count_above_bytes,
    decode_p8_small,
    decode_p8af,
    encode_p8_small,
    encode_p8af,
    format_auton_seq_block,
)

ROOT = Path(__file__).resolve().parent.parent
P8_TOOL = ROOT / "c99" / "p8_tool"
BUILD_DIR = ROOT / "c64" / "build"
BASIC_DIR = ROOT / "c64" / "basic"

TRACK_SECTORS = (
    [21] * 17
    + [19] * 7
    + [18] * 6
    + [17] * 5
)


def _track_sector_offset(track: int, sector: int) -> int:
    assert 1 <= track <= 35
    assert 0 <= sector < TRACK_SECTORS[track - 1]
    prior_sectors = sum(TRACK_SECTORS[: track - 1])
    return (prior_sectors + sector) * 256


def _independent_extract_d64(d64_bytes: bytes) -> dict[str, tuple[int, bytes, int]]:
    """Independently walk Track 18 directory and T/S chains without calling d64_builder."""
    assert len(d64_bytes) == 174848
    files: dict[str, tuple[int, bytes, int]] = {}
    visited_dir: set[tuple[int, int]] = set()
    t, s = 18, 1
    while t != 0:
        assert (t, s) not in visited_dir, f"directory loop at ({t}, {s})"
        visited_dir.add((t, s))
        off = _track_sector_offset(t, s)
        sec = d64_bytes[off : off + 256]
        next_t, next_s = sec[0], sec[1]
        for slot in range(8):
            ent = sec[slot * 32 : (slot + 1) * 32]
            if slot > 0:
                assert ent[0] == 0 and ent[1] == 0, f"slot {slot} bytes 0..1 must be 0x00"
            ftype = ent[2]
            if ftype == 0:
                continue
            ft, fs = ent[3], ent[4]
            raw_name = ent[5:21]
            name = raw_name.rstrip(b"\xa0").decode("ascii")
            sec_count = ent[30] | (ent[31] << 8)
            chunks: list[bytes] = []
            visited_file: set[tuple[int, int]] = set()
            ct, cs = ft, fs
            while ct != 0:
                assert (ct, cs) not in visited_file, f"file loop in {name} at ({ct}, {cs})"
                visited_file.add((ct, cs))
                coff = _track_sector_offset(ct, cs)
                csec = d64_bytes[coff : coff + 256]
                nt, ns = csec[0], csec[1]
                if nt == 0:
                    assert 1 <= ns <= 255
                    chunks.append(csec[2 : 1 + ns])
                else:
                    chunks.append(csec[2:256])
                ct, cs = nt, ns
            assert len(visited_file) == sec_count, f"sector count mismatch for {name}"
            files[name] = (ftype, b"".join(chunks), sec_count)
        t, s = next_t, next_s
    return files


def test_p8_golden_sample_python_and_c99(tmp_path: Path) -> None:
    """Golden sample matches 0A 00 33 66 80 A6 B3 CC E6 1A 99 BF in Python and C99."""
    expected = bytes.fromhex(GOLDEN_AUTOSMALL_HEX)
    encoded = encode_p8_small(GOLDEN_AUTOSMALL_FLOATS)
    assert encoded == expected
    assert len(encoded) == 12

    n, decoded_bytes = decode_p8_small(encoded)
    assert n == 10
    assert decoded_bytes == list(expected[2:])

    c99_out = tmp_path / "golden.p8"
    res = subprocess.run(
        [str(P8_TOOL), "encode-small", str(c99_out), *[repr(v) for v in GOLDEN_AUTOSMALL_FLOATS]],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr
    assert c99_out.read_bytes() == expected

    # Verify build artifact PTEST.P8 matches golden sample byte-for-byte
    ptest = BUILD_DIR / "PTEST.P8"
    assert ptest.is_file(), f"missing build artifact: {ptest}"
    assert ptest.read_bytes() == expected


def test_p8af_roundtrip_and_c99_inspect_parity(tmp_path: Path) -> None:
    """P8AF roundtrips across all ptypes and matches c99/p8_tool encode-p8af + inspect."""
    samples = [0.0, 0.25, 0.50, 0.65, 0.70, 0.85, 0.92, 1.0] * 40  # N = 320 (>255)
    for ptype in PTYPE_NAMES:
        py_bytes = encode_p8af(samples, ptype=ptype)
        assert len(py_bytes) == 16 + len(samples)
        assert py_bytes[:4] == b"P8AF"
        assert py_bytes[4] == 1
        assert py_bytes[5] == ptype
        assert py_bytes[8:16] == b"\x00" * 8

        meta = decode_p8af(py_bytes)
        assert meta["version"] == 1
        assert meta["ptype"] == ptype
        assert meta["ptype_name"] == PTYPE_NAMES[ptype]
        assert meta["n"] == len(samples)

    c99_p8af = tmp_path / "sample_p8af.p8"
    res = subprocess.run(
        [str(P8_TOOL), "encode-p8af", str(c99_p8af), "5", *[repr(v) for v in samples]],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr
    assert c99_p8af.read_bytes() == encode_p8af(samples, ptype=5)

    insp = subprocess.run(
        [str(P8_TOOL), "inspect", str(c99_p8af)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert insp.returncode == 0, insp.stderr
    py_ku = compute_k_uniform_bytes(decode_p8af(c99_p8af.read_bytes())["bytes"])
    assert "FORMAT: P8AF" in insp.stdout
    assert "PTYPE: 5 (sts)" in insp.stdout
    assert f"N: {py_ku['n']}" in insp.stdout
    assert f"K_SUM: {py_ku['k_sum']}" in insp.stdout
    assert f"K_SCALED: {py_ku['k_scaled']}" in insp.stdout
    assert f"K_PCT: {py_ku['k_pct']}" in insp.stdout
    expected_ftable = "F_TABLE: " + " ".join(str(x) for x in py_ku["f_table"])
    assert expected_ftable in insp.stdout

    # Strict inequality threshold check
    assert count_above_bytes([128, 129, 179, 180, 217, 218], T_050) == 5
    assert count_above_bytes([128, 129, 179, 180, 217, 218], T_070) == 3
    assert count_above_bytes([128, 129, 179, 180, 217, 218], T_085) == 1


def test_seq_format_python_c99_and_build_artifacts(tmp_path: Path) -> None:
    """SUBJ07W3.SEQ and SUBJ07_W3D2_AUTON.TXT are byte-identical with $0D line endings only."""
    py_seq = format_auton_seq_block("SUBJ07", "W3D2", 0, GOLDEN_AUTOSMALL_FLOATS)
    assert b"\n" not in py_seq
    assert py_seq.endswith(b"\r")

    c99_seq = tmp_path / "subj.seq"
    res = subprocess.run(
        [str(P8_TOOL), "export-seq", str(c99_seq), "SUBJ07", "W3D2", "knee_gait", *[repr(v) for v in GOLDEN_AUTOSMALL_FLOATS]],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr
    assert c99_seq.read_bytes() == py_seq

    seq_path = BUILD_DIR / "SUBJ07W3.SEQ"
    txt_path = BUILD_DIR / "SUBJ07_W3D2_AUTON.TXT"
    assert seq_path.is_file() and txt_path.is_file()
    seq_bytes = seq_path.read_bytes()
    assert seq_bytes == txt_path.read_bytes()
    assert b"\n" not in seq_bytes
    assert b"\r" in seq_bytes

    lines = [line for line in seq_bytes.decode("ascii").split("\r") if line]
    assert lines[0].startswith("PATIENT:")
    assert lines[-1] == "END"
    expected_prefixes = [
        "PATIENT:",
        "SESSION:",
        "P_TYPE:",
        "N:",
        "MEAN:",
        "MEDIAN:",
        "P25:",
        "P75:",
        "A_0.50:",
        "A_0.70:",
        "A_0.85:",
        "KPHI:",
        "END",
    ]
    assert len(lines) % 13 == 0
    for block_idx in range(0, len(lines), 13):
        block = lines[block_idx : block_idx + 13]
        for line, prefix in zip(block, expected_prefixes):
            assert line.startswith(prefix), f"unexpected SEQ line {line!r} (expected {prefix!r})"


def test_basic_v2_tokenizer_and_real_c64_programs() -> None:
    """basic_v2.py tokenizes/detokenizes C64 PRGs with valid links and real-hardware rules."""
    from zoe_c64.basic_v2 import detokenize_basic, tokenize_basic, verify_prg_links

    # GET#2 must tokenize GET ($A1) + '#' ($23), whereas INPUT# ($84) and PRINT# ($98) include '#'
    prg_get = tokenize_basic('10 GET#2,A$\n20 INPUT#2,B$\n30 PRINT#2,"OK"\n40 REM GET#2 DATA\n50 DATA 10,20,PRINT')
    assert prg_get[:2] == b"\x01\x08"
    assert verify_prg_links(prg_get) is True
    assert b"\xa1\x23" in prg_get  # GET + '#'
    assert b"\x84" in prg_get      # INPUT#
    assert b"\x98" in prg_get      # PRINT#

    for bas_name, prg_name in (
        ("autocon64.bas", "AUTOCON64.PRG"),
        ("autosmall.bas", "AUTOSMALL.PRG"),
        ("auto8full.bas", "AUTO8FULL.PRG"),
    ):
        bas_path = BASIC_DIR / bas_name
        prg_path = BUILD_DIR / prg_name
        assert bas_path.is_file(), f"missing {bas_path}"
        assert prg_path.is_file(), f"missing {prg_path}"

        src = bas_path.read_text(encoding="utf-8")
        assert "EOF(" not in src.upper(), f"forbidden EOF() in {bas_name}"
        if bas_name == "auto8full.bas":
            assert "SYS 49155" not in src.upper(), "AUTO8FULL must run standalone without AUTO8ASM"
        if bas_name in ("autosmall.bas", "auto8full.bas"):
            assert 'A$<>""' in src.replace(" ", "") or '""<>A$' in src.replace(" ", ""), (
                f"{bas_name} must guard empty GET#2 string for $00 bytes"
            )

        prev_line_num = -1
        for raw_line in src.splitlines():
            stripped = raw_line.strip()
            if not stripped:
                continue
            assert len(stripped) <= 80, f"line exceeds 80 chars in {bas_name}: {stripped}"
            m = re.match(r"^(\d+)\s+", stripped)
            assert m is not None, f"missing line number in {bas_name}: {stripped}"
            lnum = int(m.group(1))
            assert 0 <= lnum <= 63999 and lnum > prev_line_num
            prev_line_num = lnum

        prg_bytes = prg_path.read_bytes()
        assert prg_bytes[:2] == b"\x01\x08"
        assert verify_prg_links(prg_bytes) is True
        detok = detokenize_basic(prg_bytes)
        assert len(detok.strip().splitlines()) == len([ln for ln in src.splitlines() if ln.strip()])
        assert prg_bytes == tokenize_basic(src)


def test_d64_image_integrity_bam_and_extraction() -> None:
    """ZOE_AUTONOMY64.D64 is 174,848 bytes, BAM-verified, and extracts all 8 files byte-for-byte."""
    from zoe_c64.d64_builder import extract_d64_file, read_d64_directory, verify_d64_bam

    d64_path = BUILD_DIR / "ZOE_AUTONOMY64.D64"
    assert d64_path.is_file(), f"missing {d64_path}"
    d64_bytes = d64_path.read_bytes()
    assert len(d64_bytes) == 174848

    assert verify_d64_bam(d64_bytes) is True

    # Verify BAM Track 18 Sector 0 header fields
    bam_off = _track_sector_offset(18, 0)
    bam = d64_bytes[bam_off : bam_off + 256]
    assert bam[0] == 18 and bam[1] == 1
    assert bam[2] == 0x41
    assert bam[0x90:0xA0] == b"SWELLMARK AM-1".ljust(16, b"\xa0")
    assert bam[0xA2:0xA4] == b"64"

    # Independent extractor & directory verification
    ind_files = _independent_extract_d64(d64_bytes)
    dir_entries = read_d64_directory(d64_bytes)

    expected_files = {
        "AUTOCON64": (0x82, BUILD_DIR / "AUTOCON64.PRG"),
        "AUTOSMALL": (0x82, BUILD_DIR / "AUTOSMALL.PRG"),
        "AUTO8FULL": (0x82, BUILD_DIR / "AUTO8FULL.PRG"),
        "AUTO8ASM": (0x82, BUILD_DIR / "AUTO8ASM.PRG"),
        "PTEST.P8": (0x83, BUILD_DIR / "PTEST.P8"),
        "KNEEW3D2.P8": (0x83, BUILD_DIR / "KNEEW3D2.P8"),
        "STSW3D2.P8": (0x83, BUILD_DIR / "STSW3D2.P8"),
        "SUBJ07W3.SEQ": (0x81, BUILD_DIR / "SUBJ07W3.SEQ"),
    }

    assert set(ind_files.keys()) == set(expected_files.keys())
    assert len(dir_entries) == 8

    for fname, (exp_ftype, src_path) in expected_files.items():
        assert src_path.is_file(), f"missing build artifact {src_path}"
        expected_payload = src_path.read_bytes()
        ftype, extracted_ind, _ = ind_files[fname]
        assert ftype == exp_ftype, f"file type mismatch for {fname}"
        assert extracted_ind == expected_payload, f"independent D64 extract mismatch for {fname}"
        assert extract_d64_file(d64_bytes, fname) == expected_payload
