"""8-bit .P8 binary encoders/decoders (AUTOSMALL and P8AF), K_uniform integer math, and C64 .SEQ exporter.

Framed strictly for non-clinical computational research, archival, and educational instrumentation.
"""

from __future__ import annotations

import math
import struct
from collections.abc import Sequence
from typing import Any

from .constants import (
    P8AF_HEADER_SIZE,
    P8AF_MAGIC,
    P8AF_VERSION,
    PTYPE_BY_NAME,
    PTYPE_NAMES,
    PTYPE_SEQ_LABELS,
    TAU_GRID_11,
    THRESH_11,
    quantize_p,
)


def encode_p8_small(p_values: Sequence[float]) -> bytes:
    """Encode float autonomy values into tiny AUTOSMALL .P8 format (2-byte LE N + N uint8 bytes)."""
    n = len(p_values)
    if n > 0xFFFF:
        raise ValueError(f"AUTOSMALL .P8 supports at most 65535 samples, got {n}")
    header = struct.pack("<H", n)
    payload = bytes(quantize_p(p) for p in p_values)
    return header + payload


def decode_p8_small(data: bytes | bytearray | memoryview) -> tuple[int, list[int]]:
    """Decode tiny AUTOSMALL .P8 bytes into (N, list[int])."""
    buf = bytes(data)
    if len(buf) < 2:
        raise ValueError(f"AUTOSMALL .P8 buffer too short ({len(buf)} bytes, need >= 2)")
    (n,) = struct.unpack_from("<H", buf, 0)
    expected_len = 2 + n
    if len(buf) != expected_len:
        raise ValueError(f"AUTOSMALL .P8 length mismatch: header N={n} expects {expected_len} bytes, got {len(buf)}")
    return n, list(buf[2:])


def encode_p8af(p_values: Sequence[float], ptype: int = 0, version: int = P8AF_VERSION) -> bytes:
    """Encode float autonomy values into full 16-byte-header P8AF .P8 format."""
    if isinstance(ptype, bool) or not isinstance(ptype, int) or ptype not in PTYPE_NAMES:
        raise ValueError(f"invalid ptype {ptype!r}; expected integer 0..6")
    if isinstance(version, bool) or not isinstance(version, int) or version < 1 or version > 255:
        raise ValueError(f"invalid P8AF version {version!r}; expected 1..255")
    n = len(p_values)
    if n > 0xFFFF:
        raise ValueError(f"P8AF .P8 supports at most 65535 samples, got {n}")
    header = P8AF_MAGIC + struct.pack("<BBH8s", version, ptype, n, b"\x00" * 8)
    payload = bytes(quantize_p(p) for p in p_values)
    return header + payload


def decode_p8af(data: bytes | bytearray | memoryview) -> dict[str, Any]:
    """Decode a full P8AF .P8 binary buffer into metadata and uint8 byte list."""
    buf = bytes(data)
    if len(buf) < P8AF_HEADER_SIZE:
        raise ValueError(f"P8AF buffer too short ({len(buf)} bytes, need >= {P8AF_HEADER_SIZE})")
    if buf[:4] != P8AF_MAGIC:
        raise ValueError(f"invalid P8AF magic {buf[:4]!r}; expected {P8AF_MAGIC!r}")
    version, ptype, n = struct.unpack_from("<BBH", buf, 4)
    expected_len = P8AF_HEADER_SIZE + n
    if len(buf) != expected_len:
        raise ValueError(f"P8AF length mismatch: header N={n} expects {expected_len} bytes, got {len(buf)}")
    ptype_name = PTYPE_NAMES.get(ptype, f"unknown_{ptype}")
    return {
        "version": version,
        "ptype": ptype,
        "ptype_name": ptype_name,
        "n": n,
        "bytes": list(buf[P8AF_HEADER_SIZE:]),
    }


def count_above_bytes(p_bytes: Sequence[int] | bytes | bytearray, thresh: int) -> int:
    """Count uint8 samples strictly greater than thresh (b > thresh)."""
    t = int(thresh)
    return sum(1 for b in p_bytes if int(b) > t)


def compute_k_uniform_bytes(p_bytes: Sequence[int] | bytes | bytearray) -> dict[str, Any]:
    """Compute exact 11-point integer K_uniform metrics over uint8 .P8 bytes."""
    data = [int(b) for b in p_bytes]
    for b in data:
        if b < 0 or b > 255:
            raise ValueError(f"p_byte out of range 0..255: {b}")
    n = len(data)
    counts = [count_above_bytes(data, t) for t in THRESH_11]
    if n == 0:
        f_table = [0] * 11
        k_sum = 0
        k_scaled = 0
        k_pct = 0
    else:
        f_table = [(c * 255) // n for c in counts]
        k_sum = sum(f_table)
        k_scaled = k_sum // 11
        k_pct = (k_scaled * 100) // 255
    return {
        "n": n,
        "counts": counts,
        "f_table": f_table,
        "k_sum": k_sum,
        "k_scaled": k_scaled,
        "k_pct": k_pct,
    }


def _percentile_linear(sorted_vals: Sequence[float], q: float) -> float:
    n = len(sorted_vals)
    if n == 0:
        return 0.0
    idx = q * float(n - 1)
    lo = math.floor(idx)
    hi = math.ceil(idx)
    return sorted_vals[lo] + (idx - float(lo)) * (sorted_vals[hi] - sorted_vals[lo])


def compute_summary_stats(p_values: Sequence[float]) -> dict[str, float | int]:
    """Compute summary statistics, linear-interpolated quartiles, A_tau coverages, and K_phi."""
    vals = [float(p) for p in p_values]
    n = len(vals)
    if n == 0:
        return {
            "n": 0,
            "mean": 0.0,
            "median": 0.0,
            "p25": 0.0,
            "p75": 0.0,
            "a_050": 0.0,
            "a_070": 0.0,
            "a_085": 0.0,
            "k_phi": 0.0,
        }

    mean = sum(vals) / float(n)
    sorted_vals = sorted(vals)
    p25 = _percentile_linear(sorted_vals, 0.25)
    median = _percentile_linear(sorted_vals, 0.50)
    p75 = _percentile_linear(sorted_vals, 0.75)

    a_050 = sum(1 for v in vals if v > 0.50) / float(n)
    a_070 = sum(1 for v in vals if v > 0.70) / float(n)
    a_085 = sum(1 for v in vals if v > 0.85) / float(n)
    k_phi = sum((sum(1 for v in vals if v > tau) / float(n)) for tau in TAU_GRID_11) / 11.0

    return {
        "n": n,
        "mean": mean,
        "median": median,
        "p25": p25,
        "p75": p75,
        "a_050": a_050,
        "a_070": a_070,
        "a_085": a_085,
        "k_phi": k_phi,
    }


def _resolve_seq_ptype_label(ptype: int | str) -> str:
    if isinstance(ptype, int) and not isinstance(ptype, bool):
        if ptype not in PTYPE_SEQ_LABELS:
            raise ValueError(f"invalid ptype {ptype}; expected 0..6")
        return PTYPE_SEQ_LABELS[ptype]
    if isinstance(ptype, str):
        stripped = ptype.strip()
        if stripped.isdigit():
            code = int(stripped)
            if code in PTYPE_SEQ_LABELS:
                return PTYPE_SEQ_LABELS[code]
        low = stripped.lower()
        if low in PTYPE_BY_NAME:
            return PTYPE_SEQ_LABELS[PTYPE_BY_NAME[low]]
        up = stripped.upper()
        if up in PTYPE_SEQ_LABELS.values():
            return up
        raise ValueError(f"unknown ptype {ptype!r}")
    raise ValueError(f"invalid ptype {ptype!r}")


def format_auton_seq_block(
    patient: str,
    session: str,
    ptype: int | str,
    p_values: Sequence[float],
) -> bytes:
    """Format one C64 .SEQ summary block with single CR (0x0D) line terminators and zero LF (0x0A)."""
    patient_id = str(patient).strip().upper()
    session_id = str(session).strip().upper()
    if not patient_id or "\n" in patient_id or "\r" in patient_id:
        raise ValueError(f"invalid patient identifier: {patient!r}")
    if not session_id or "\n" in session_id or "\r" in session_id:
        raise ValueError(f"invalid session identifier: {session!r}")

    ptype_label = _resolve_seq_ptype_label(ptype)
    stats = compute_summary_stats(p_values)

    lines = [
        f"PATIENT:{patient_id}",
        f"SESSION:{session_id}",
        f"P_TYPE:{ptype_label}",
        f"N:{stats['n']}",
        f"MEAN:{stats['mean']:.3f}",
        f"MEDIAN:{stats['median']:.3f}",
        f"P25:{stats['p25']:.3f}",
        f"P75:{stats['p75']:.3f}",
        f"A_0.50:{stats['a_050']:.3f}",
        f"A_0.70:{stats['a_070']:.3f}",
        f"A_0.85:{stats['a_085']:.3f}",
        f"KPHI:{stats['k_phi']:.3f}",
        "END",
    ]
    payload = ("\r".join(lines) + "\r").encode("ascii")
    return payload


def format_auton_seq(blocks: Sequence[bytes | bytearray | str | tuple[Any, ...] | dict[str, Any]]) -> bytes:
    """Concatenate one or more .SEQ summary blocks with CR-only line endings."""
    parts: list[bytes] = []
    for block in blocks:
        if isinstance(block, (bytes, bytearray)):
            raw = bytes(block)
        elif isinstance(block, str):
            raw = block.encode("ascii")
        elif isinstance(block, tuple) and len(block) == 4:
            raw = format_auton_seq_block(block[0], block[1], block[2], block[3])
        elif isinstance(block, dict):
            raw = format_auton_seq_block(
                block["patient"],
                block["session"],
                block["ptype"],
                block["p_values"],
            )
        else:
            raise TypeError(f"unsupported block type in format_auton_seq: {type(block).__name__}")
        if b"\n" in raw:
            raise ValueError("SEQ block must not contain LF (0x0A)")
        parts.append(raw)
    return b"".join(parts)
