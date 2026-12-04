"""Black-box MOS 6502 machine-code execution tests for $C000 CountAboveThresh & ComputeKUniform."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from zoe_c64.constants import GOLDEN_AUTOSMALL_HEX, THRESH_11
from zoe_c64.p8_format import compute_k_uniform_bytes, count_above_bytes

ROOT = Path(__file__).resolve().parent.parent
ASM_PATH = ROOT / "c64" / "asm" / "auto8_6502.asm"
BIN_PATH = ROOT / "c64" / "build" / "auto8_6502.bin"
PRG_PATH = ROOT / "c64" / "build" / "AUTO8ASM.PRG"
P8_TOOL = ROOT / "c99" / "p8_tool"

ADDR_COUNT_ABOVE = 0xC000
ADDR_COMPUTE_K = 0xC003
ADDR_HEADER_SIG = 0xC006
ADDR_DATA_PTR_LO = 0xC010
ADDR_DATA_PTR_HI = 0xC011
ADDR_N_LO = 0xC012
ADDR_N_HI = 0xC013
ADDR_THRESH_VAL = 0xC014
ADDR_COUNT_LO = 0xC015
ADDR_COUNT_HI = 0xC016
ADDR_K_SUM_LO = 0xC017
ADDR_K_SUM_HI = 0xC018
ADDR_K_SCALED = 0xC019
ADDR_K_PCT = 0xC01A
ADDR_F_TABLE = 0xC01B
ADDR_THRESH_TABLE = 0xC030

DATA_BUF_ADDR = 0x2000


def _load_6502_cpu_and_bin():
    from zoe_c64.cpu6502 import CPU6502, assemble_6502

    assert ASM_PATH.is_file(), f"missing {ASM_PATH}"
    assert BIN_PATH.is_file(), f"missing {BIN_PATH}"
    assert PRG_PATH.is_file(), f"missing {PRG_PATH}"

    asm_src = ASM_PATH.read_text(encoding="utf-8")
    assembled_bin, symbols = assemble_6502(asm_src)
    disk_bin = BIN_PATH.read_bytes()
    prg_bytes = PRG_PATH.read_bytes()

    assert assembled_bin == disk_bin, "assembled binary differs from c64/build/auto8_6502.bin"
    assert prg_bytes[:2] == b"\x00\xc0", "AUTO8ASM.PRG must have $C000 LE load header"
    assert prg_bytes[2:] == disk_bin, "AUTO8ASM.PRG payload differs from auto8_6502.bin"

    cpu = CPU6502()
    cpu.ram[0xC000 : 0xC000 + len(disk_bin)] = disk_bin
    return cpu, symbols, disk_bin


def _setup_buffer(cpu, p_bytes: bytes, data_addr: int = DATA_BUF_ADDR) -> None:
    n = len(p_bytes)
    cpu.ram[data_addr : data_addr + n] = p_bytes
    cpu.ram[ADDR_DATA_PTR_LO] = data_addr & 0xFF
    cpu.ram[ADDR_DATA_PTR_HI] = (data_addr >> 8) & 0xFF
    cpu.ram[ADDR_N_LO] = n & 0xFF
    cpu.ram[ADDR_N_HI] = (n >> 8) & 0xFF


def test_6502_abi_header_and_thresh_table() -> None:
    """Verify fixed $C000 ABI layout, AC64 signature, and 11-point THRESH_TABLE."""
    cpu, _, _ = _load_6502_cpu_and_bin()
    assert bytes(cpu.ram[ADDR_HEADER_SIG : ADDR_HEADER_SIG + 4]) == b"AC64"
    assert tuple(cpu.ram[ADDR_THRESH_TABLE : ADDR_THRESH_TABLE + 11]) == THRESH_11


@pytest.mark.parametrize(
    ("name", "p_bytes"),
    [
        ("golden_n10", bytes.fromhex(GOLDEN_AUTOSMALL_HEX)[2:]),
        ("n184_varied", bytes((i * 37 + 13) & 0xFF for i in range(184))),
        ("n255_page_edge", bytes((i * 19 + 5) & 0xFF for i in range(255))),
        ("n256_page_exact", bytes((i * 23 + 11) & 0xFF for i in range(256))),
        ("n300_page_cross_and_24bit", bytes([255] * 300)),
        ("n300_mixed", bytes((i * 29 + 7) & 0xFF for i in range(300))),
        ("n0_empty", b""),
        ("all_zero_n64", bytes([0] * 64)),
        ("all_255_n64", bytes([255] * 64)),
        ("boundary_thresh_exact", bytes(list(THRESH_11) + [t + 1 for t in THRESH_11 if t < 255] + [t - 1 for t in THRESH_11 if t > 0])),
    ],
)
def test_6502_count_and_k_uniform_parity(name: str, p_bytes: bytes, tmp_path: Path) -> None:
    """Assembled $C000 opcodes match Python and C99 across N=0, N=10, N=184, N=300, and boundaries."""
    cpu, _, _ = _load_6502_cpu_and_bin()
    _setup_buffer(cpu, p_bytes)

    # Set BCD decimal flag D=1 before calling to verify CLD protects arithmetic
    cpu.P |= 0x08

    # Test CountAboveThresh ($C000) across representative thresholds
    for thresh in (0, 128, 179, 217, 255):
        cpu.ram[ADDR_THRESH_VAL] = thresh
        cycles = cpu.call(ADDR_COUNT_ABOVE)
        assert cycles > 0
        got_count = cpu.ram[ADDR_COUNT_LO] | (cpu.ram[ADDR_COUNT_HI] << 8)
        expected_count = count_above_bytes(p_bytes, thresh)
        assert got_count == expected_count, f"{name}: thresh={thresh} count {got_count} != {expected_count}"
        # Input DATA_PTR and N must remain unmutated
        assert (cpu.ram[ADDR_DATA_PTR_LO] | (cpu.ram[ADDR_DATA_PTR_HI] << 8)) == DATA_BUF_ADDR
        assert (cpu.ram[ADDR_N_LO] | (cpu.ram[ADDR_N_HI] << 8)) == len(p_bytes)

    # Test ComputeKUniform ($C003)
    cpu.P |= 0x08
    cycles_k = cpu.call(ADDR_COMPUTE_K)
    assert cycles_k > 0

    py_ku = compute_k_uniform_bytes(p_bytes)
    got_f_table = [cpu.ram[ADDR_F_TABLE + k] for k in range(11)]
    got_k_sum = cpu.ram[ADDR_K_SUM_LO] | (cpu.ram[ADDR_K_SUM_HI] << 8)
    got_k_scaled = cpu.ram[ADDR_K_SCALED]
    got_k_pct = cpu.ram[ADDR_K_PCT]

    assert got_f_table == py_ku["f_table"], f"{name}: F_TABLE mismatch"
    assert got_k_sum == py_ku["k_sum"], f"{name}: K_SUM mismatch"
    assert got_k_scaled == py_ku["k_scaled"], f"{name}: K_SCALED mismatch"
    assert got_k_pct == py_ku["k_pct"], f"{name}: K_PCT mismatch"

    # Cross-check against C99 p8_tool inspect
    n = len(p_bytes)
    p8_path = tmp_path / f"{name}.p8"
    p8_path.write_bytes(bytes([n & 0xFF, (n >> 8) & 0xFF]) + p_bytes)
    res = subprocess.run(
        [str(P8_TOOL), "inspect", str(p8_path)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr
    assert f"K_SUM: {got_k_sum}" in res.stdout
    assert f"K_SCALED: {got_k_scaled}" in res.stdout
    assert f"K_PCT: {got_k_pct}" in res.stdout
    assert ("F_TABLE: " + " ".join(str(x) for x in got_f_table)) in res.stdout


def test_6502_max_ram_n48128_default_cycle_limit() -> None:
    """Regression test: N=48128 all-255 buffer completes within default cpu.call() cycle budget."""
    cpu, _, _ = _load_6502_cpu_and_bin()
    p_bytes = bytes([255] * 48128)
    _setup_buffer(cpu, p_bytes, data_addr=0x0400)

    cpu.ram[ADDR_THRESH_VAL] = 128
    cycles_cnt = cpu.call(ADDR_COUNT_ABOVE)
    assert cycles_cnt > 0
    got_count = cpu.ram[ADDR_COUNT_LO] | (cpu.ram[ADDR_COUNT_HI] << 8)
    assert got_count == 48128

    cycles_k = cpu.call(ADDR_COMPUTE_K)
    assert cycles_k > 10_000_000
    got_f_table = [cpu.ram[ADDR_F_TABLE + k] for k in range(11)]
    got_k_sum = cpu.ram[ADDR_K_SUM_LO] | (cpu.ram[ADDR_K_SUM_HI] << 8)
    got_k_scaled = cpu.ram[ADDR_K_SCALED]
    got_k_pct = cpu.ram[ADDR_K_PCT]

    assert got_f_table == [255] * 10 + [0]
    assert got_k_sum == 2550
    assert got_k_scaled == 231
    assert got_k_pct == 90

