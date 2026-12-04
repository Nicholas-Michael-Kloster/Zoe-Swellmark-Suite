"""End-to-end build pipeline for Zoe Swellmark Autonomy Console 64 artifacts and .D64 disk image.

Framed strictly for non-clinical computational research, archival, and educational instrumentation.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from .basic_v2 import detokenize_basic, tokenize_basic, verify_prg_links
from .constants import GOLDEN_AUTOSMALL_FLOATS, GOLDEN_AUTOSMALL_HEX
from .cpu6502 import CPU6502, assemble_6502
from .d64_builder import (
    D64_SIZE_BYTES,
    D64Builder,
    extract_d64_file,
    read_d64_directory,
    verify_d64_bam,
)
from .non_exo import FreeGaitInput, StsInput, p_free_gait, p_sts
from .p8_format import (
    compute_k_uniform_bytes,
    decode_p8af,
    encode_p8_small,
    encode_p8af,
    format_auton_seq,
)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _generate_knee_gait_values(n: int = 184) -> list[float]:
    """Deterministic representative knee-gait autonomy series (N=184) in [0.35, 0.96]."""
    vals: list[float] = []
    for i in range(n):
        phase = (2.0 * math.pi * i) / 37.0
        trend = 0.68 + 0.16 * math.sin(phase) + 0.08 * math.cos(0.5 * phase)
        vals.append(round(max(0.35, min(0.96, trend)), 4))
    return vals


def _generate_sts_values() -> list[float]:
    """Deterministic Sit-to-Stand (p_sts) series computed from Universal Dock inputs."""
    samples: list[float] = []
    for i in range(24):
        phase = "early" if i < 12 else "late"
        res = p_sts(
            StsInput(
                time_to_stand_s=2.6 - 0.04 * i,
                t_ref_s=2.0,
                peak_trunk_flexion_deg=42.0 - 0.5 * i,
                sway_rms=0.22 - 0.004 * i,
                arms_use_level=0.5 if i < 10 else 0.0,
                comfort_rating=0.80 + 0.005 * i,
                pain_rating=max(0.0, 0.15 - 0.005 * i),
                stability_flag=1,
                rehab_phase=phase,
            )
        )
        samples.append(res["p"])
    return samples


def _generate_free_gait_values() -> list[float]:
    """Deterministic Overground Free Gait (p_free_gait) series for multi-block .SEQ summary."""
    samples: list[float] = []
    for i in range(32):
        phase = "early" if i < 16 else "late"
        res = p_free_gait(
            FreeGaitInput(
                speed_m_s=0.68 + 0.01 * i,
                target_speed_m_s=1.0,
                step_len_paretic_m=0.46 + 0.003 * i,
                step_len_nonparetic_m=0.55,
                imu_stability_score=0.78 + 0.005 * i,
                user_effort_proxy=max(0.10, 0.38 - 0.006 * i),
                comfort_rating=0.82 + 0.004 * i,
                pain_rating=max(0.0, 0.12 - 0.003 * i),
                stability_flag=1,
                rehab_phase=phase,
            )
        )
        samples.append(res["p"])
    return samples


def build_all(root_dir: Path | None = None) -> dict[str, Any]:
    """Build all C64 BASIC .PRG files, 6502 binary, .P8/.SEQ samples, and .D64 disk image."""
    root = Path(root_dir) if root_dir is not None else _repo_root()
    basic_dir = root / "c64" / "basic"
    asm_dir = root / "c64" / "asm"
    build_dir = root / "c64" / "build"
    build_dir.mkdir(parents=True, exist_ok=True)

    # 1. Tokenize BASIC V2 programs -> .PRG
    prg_specs = [
        ("autocon64.bas", "AUTOCON64.PRG", "AUTOCON64"),
        ("autosmall.bas", "AUTOSMALL.PRG", "AUTOSMALL"),
        ("auto8full.bas", "AUTO8FULL.PRG", "AUTO8FULL"),
    ]
    prg_blobs: dict[str, bytes] = {}
    for src_name, out_name, d64_name in prg_specs:
        src_text = (basic_dir / src_name).read_text(encoding="ascii")
        prg_bytes = tokenize_basic(src_text)
        if not verify_prg_links(prg_bytes):
            raise RuntimeError(f"PRG link verification failed for {out_name}")
        _ = detokenize_basic(prg_bytes)
        (build_dir / out_name).write_bytes(prg_bytes)
        prg_blobs[d64_name] = prg_bytes

    # 2. Assemble 6502 machine code ($C000) -> auto8_6502.bin & AUTO8ASM.PRG
    asm_source = (asm_dir / "auto8_6502.asm").read_text(encoding="ascii")
    bin_6502, symbols = assemble_6502(asm_source)
    auto8asm_prg = b"\x00\xc0" + bin_6502
    (build_dir / "auto8_6502.bin").write_bytes(bin_6502)
    (build_dir / "AUTO8ASM.PRG").write_bytes(auto8asm_prg)

    # Verify 6502 execution parity against compute_k_uniform_bytes across N=0, 10, 184, 300
    knee_vals = _generate_knee_gait_values(184)
    knee_p8af = encode_p8af(knee_vals, ptype=0)
    knee_bytes = decode_p8af(knee_p8af)["bytes"]

    for test_name, test_bytes in [
        ("N=0", []),
        ("N=10_golden", list(encode_p8_small(GOLDEN_AUTOSMALL_FLOATS)[2:])),
        ("N=184_knee", knee_bytes),
        ("N=300_page_cross", [(i * 17) % 256 for i in range(300)]),
    ]:
        cpu = CPU6502()
        cpu.load_bytes(0xC000, bin_6502)
        cpu.load_bytes(0x0400, bytes(test_bytes))
        cpu.write_word(0xC010, 0x0400)
        cpu.write_word(0xC012, len(test_bytes))
        cpu.call(0xC003)
        expected = compute_k_uniform_bytes(test_bytes)
        got_f = [cpu.read_byte(0xC01B + k) for k in range(11)]
        got_sum = cpu.read_word(0xC017)
        got_scaled = cpu.read_byte(0xC019)
        got_pct = cpu.read_byte(0xC01A)
        if (
            got_f != expected["f_table"]
            or got_sum != expected["k_sum"]
            or got_scaled != expected["k_scaled"]
            or got_pct != expected["k_pct"]
        ):
            raise RuntimeError(f"6502 parity mismatch on {test_name}")

    # 3. Generate .P8 and .SEQ / .TXT artifacts
    ptest_bytes = encode_p8_small(GOLDEN_AUTOSMALL_FLOATS)
    if ptest_bytes.hex().upper() != GOLDEN_AUTOSMALL_HEX:
        raise RuntimeError("PTEST.P8 golden hex mismatch")
    (build_dir / "PTEST.P8").write_bytes(ptest_bytes)

    (build_dir / "KNEEW3D2.P8").write_bytes(knee_p8af)

    sts_vals = _generate_sts_values()
    sts_p8af = encode_p8af(sts_vals, ptype=5)
    (build_dir / "STSW3D2.P8").write_bytes(sts_p8af)

    free_gait_vals = _generate_free_gait_values()
    seq_bytes = format_auton_seq(
        [
            ("SUBJ07", "W3D2", 0, knee_vals),
            ("SUBJ07", "W3D2", 5, sts_vals),
            ("SUBJ07", "W3D2", 6, free_gait_vals),
        ]
    )
    (build_dir / "SUBJ07W3.SEQ").write_bytes(seq_bytes)
    (build_dir / "SUBJ07_W3D2_AUTON.TXT").write_bytes(seq_bytes)

    # 4. Pack 174,848-byte Commodore 1541 .D64 disk image (8 files)
    builder = D64Builder(disk_name="SWELLMARK AM-1", disk_id="64", dos_type="2A")
    disk_files = [
        ("AUTOCON64", prg_blobs["AUTOCON64"], "PRG"),
        ("AUTOSMALL", prg_blobs["AUTOSMALL"], "PRG"),
        ("AUTO8FULL", prg_blobs["AUTO8FULL"], "PRG"),
        ("AUTO8ASM", auto8asm_prg, "PRG"),
        ("PTEST.P8", ptest_bytes, "USR"),
        ("KNEEW3D2.P8", knee_p8af, "USR"),
        ("STSW3D2.P8", sts_p8af, "USR"),
        ("SUBJ07W3.SEQ", seq_bytes, "SEQ"),
    ]
    for fname, payload, ftype in disk_files:
        builder.add_file(fname, payload, ftype)

    d64_bytes = builder.build()
    if len(d64_bytes) != D64_SIZE_BYTES:
        raise RuntimeError(f".D64 size {len(d64_bytes)} != {D64_SIZE_BYTES}")
    if not verify_d64_bam(d64_bytes):
        raise RuntimeError("verify_d64_bam failed on generated .D64")

    for fname, payload, _ in disk_files:
        extracted = extract_d64_file(d64_bytes, fname)
        if extracted != payload:
            raise RuntimeError(f"roundtrip extraction mismatch for {fname}")

    d64_path = build_dir / "ZOE_AUTONOMY64.D64"
    d64_path.write_bytes(d64_bytes)

    return {
        "symbols": symbols,
        "asm_len": len(bin_6502),
        "asm_end": 0xC000 + len(bin_6502),
        "d64_size": len(d64_bytes),
        "directory": read_d64_directory(d64_bytes),
    }


def main() -> None:
    report = build_all()
    syms = report["symbols"]
    print(f"CountAboveThresh = ${syms['CountAboveThresh']:04X}")
    print(f"ComputeKUniform  = ${syms['ComputeKUniform']:04X}")
    print(f"auto8_6502.bin   = {report['asm_len']} bytes ($C000..${report['asm_end'] - 1:04X}, end=${report['asm_end']:04X})")
    print(f"ZOE_AUTONOMY64.D64 = {report['d64_size']} bytes, {len(report['directory'])} files:")
    for entry in report["directory"]:
        print(
            f"  {entry['name']:<16} {entry['type_name']:<4} "
            f"sectors={entry['sector_count']:<3} start=({entry['start_track']},{entry['start_sector']})"
        )


if __name__ == "__main__":
    main()
