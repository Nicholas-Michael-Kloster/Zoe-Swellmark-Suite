#!/usr/bin/env python3
"""Zoe Swellmark Universal Autonomy Kernel - Python Reference Oracle & CLI.

Constitutional Guardrails:
  advisory_only = True
  clinical_action_authorized = False
  cure_claim = False
  wet_lab_validation_required = True
  sentience_claimed = False
  zoe_clone_claimed = False
  l5_agi_qualified = False
"""

from __future__ import annotations

import json
import math
import re
import struct
import sys
from typing import Any, Sequence

CONSTITUTIONAL_FLAGS = {
    "advisory_only": True,
    "clinical_action_authorized": False,
    "cure_claim": False,
    "wet_lab_validation_required": True,
    "sentience_claimed": False,
    "zoe_clone_claimed": False,
    "l5_agi_qualified": False,
}

T_DEFAULT: tuple[int, ...] = (128, 179, 217)
GRID_11: tuple[int, ...] = (0, 26, 51, 77, 102, 128, 153, 179, 204, 230, 255)
DEFAULT_TAUS: tuple[float, ...] = (0.5, 0.7, 0.85)
GRID_21: tuple[float, ...] = tuple(i / 20.0 for i in range(21))

MAX_P8_N = 1048576
MAX_COMPACT_N = 65535
P8AF_MAGIC = b"P8AF"
P8AF_COLLISION_N = 14416  # 0x3850 little-endian ("P8")

FORBIDDEN_PII_KEYS = frozenset(
    {
        "NAME",
        "FIRST_NAME",
        "LAST_NAME",
        "FULL_NAME",
        "MRN",
        "DOB",
        "SSN",
        "EMAIL",
        "PHONE",
        "ADDRESS",
        "PATIENT_NAME",
    }
)

_LOG_KEYS = ("PAT", "SES", "TYPE", "N", "M", "G", "VG", "K")
_ID_RE = re.compile(r"\A[A-Za-z0-9_.-]{1,64}\Z")
_SSN_LIKE_RE = re.compile(r"[0-9]{3}-[0-9]{2}-[0-9]{4}")
_MRN_PREFIX_RE = re.compile(r"\Amrn", re.IGNORECASE)
_UINT_RE = re.compile(r"\A(?:0|[1-9][0-9]*)\Z")
_FRAC_RE = re.compile(r"\A(?:0(?:\.[0-9]{1,6})?|1(?:\.0{1,6})?)\Z")
_FLOAT_TOKEN_RE = re.compile(r"\A[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)\Z")


def _validate_unit_float(val: Any, label: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"{label} must be a real number")
    fval = float(val)
    if not math.isfinite(fval) or fval < 0.0 or fval > 1.0:
        raise ValueError(f"{label} must be finite within [0.0, 1.0]")
    return fval


def _validate_u8(val: Any, label: str) -> int:
    if isinstance(val, bool) or not isinstance(val, int):
        raise ValueError(f"{label} must be an integer")
    if val < 0 or val > 255:
        raise ValueError(f"{label} must be in [0, 255]")
    return val


def quantize_u8(p: float) -> int:
    """Quantize a finite float in [0.0, 1.0] to uint8 [0..255]."""
    fval = _validate_unit_float(p, "p")
    q = int(math.floor(fval * 255.0 + 0.5))
    if q < 0:
        return 0
    if q > 255:
        return 255
    return q


def _coerce_payload_bytes(payload: bytes | bytearray | memoryview | Sequence[int]) -> bytes:
    if isinstance(payload, (bytes, bytearray, memoryview)):
        raw = bytes(payload)
    else:
        raw = bytes(_validate_u8(v, "payload byte") for v in payload)
    if len(raw) > MAX_P8_N:
        raise ValueError(f"payload length {len(raw)} exceeds max {MAX_P8_N}")
    return raw


def encode_p8_af(payload: bytes | bytearray | memoryview | Sequence[int]) -> bytes:
    """Encode payload bytes using the 16-byte extended P8AF header."""
    raw = _coerce_payload_bytes(payload)
    header = P8AF_MAGIC + struct.pack("<HHII", 1, 0, len(raw), 0)
    return header + raw


def encode_p8_compact(payload: bytes | bytearray | memoryview | Sequence[int]) -> bytes:
    """Encode payload bytes with COMPACT2, upgrading to P8AF on oversize or N=14416 'AF' collision."""
    raw = _coerce_payload_bytes(payload)
    n = len(raw)
    if n > MAX_COMPACT_N or (n == P8AF_COLLISION_N and len(raw) >= 2 and raw[0] == 65 and raw[1] == 70):
        return encode_p8_af(raw)
    return struct.pack("<H", n) + raw


def decode_p8(data: bytes | bytearray | memoryview) -> tuple[str, memoryview]:
    """Decode and validate a .P8 binary buffer (P8AF or COMPACT2)."""
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise ValueError("P8 input must be bytes-like")
    view = memoryview(data)
    total_len = len(view)
    if total_len >= 16 and bytes(view[:4]) == P8AF_MAGIC:
        version, flags, n, reserved = struct.unpack_from("<HHII", view, 4)
        if version != 1:
            raise ValueError(f"Unsupported P8AF version: {version}")
        if flags != 0:
            raise ValueError(f"Unsupported P8AF flags: {flags}")
        if reserved != 0:
            raise ValueError(f"Non-zero P8AF reserved field: {reserved}")
        if n > MAX_P8_N:
            raise ValueError(f"P8AF payload length {n} exceeds max {MAX_P8_N}")
        if total_len != 16 + n:
            raise ValueError(f"P8AF length mismatch: expected {16 + n}, got {total_len}")
        return "P8AF", view[16:]

    if total_len < 2:
        raise ValueError("Buffer too short for COMPACT2 header")
    n = view[0] | (view[1] << 8)
    if total_len != 2 + n:
        raise ValueError(f"COMPACT2 length mismatch: expected {2 + n}, got {total_len}")
    return "COMPACT2", view[2:]


def eval_p8(data: bytes | bytearray | memoryview, thresholds: Sequence[int] = T_DEFAULT) -> dict[str, Any]:
    """Evaluate quantized probabilities from a .P8 binary buffer."""
    thresh_list = [_validate_u8(t, "threshold") for t in thresholds]
    if len(thresh_list) == 0:
        raise ValueError("thresholds cannot be empty")
    header_type, payload = decode_p8(data)
    n = len(payload)

    if n == 0:
        return {
            "format": "P8",
            "header_type": header_type,
            "n": 0,
            "sum_p": 0,
            "mean_p": 0.0,
            "thresholds": thresh_list,
            "counts": [0] * len(thresh_list),
            "fractions": [0.0] * len(thresh_list),
            "grid_11_counts": [0] * 11,
            "K_uniform": 0.0,
            "K_trapezoid": 0.0,
        }

    hist = [0] * 256
    for b in payload:
        hist[b] += 1

    sum_p = sum(i * c for i, c in enumerate(hist) if c)
    mean_p = sum_p / (255.0 * float(n))

    # Build suffix sums: above[t] = count of bytes > t
    above = [0] * 256
    running = 0
    for val in range(255, -1, -1):
        above[val] = running
        running += hist[val]

    counts = [above[t] for t in thresh_list]
    fractions = [c / float(n) for c in counts]
    grid_11_counts = [above[g] for g in GRID_11]
    grid_sum = sum(grid_11_counts)
    k_uniform = grid_sum / (11.0 * float(n))
    mid_sum = sum(grid_11_counts[1:10])
    k_trapezoid = (grid_11_counts[0] * 0.5 + float(mid_sum) + grid_11_counts[10] * 0.5) / (10.0 * float(n))

    return {
        "format": "P8",
        "header_type": header_type,
        "n": n,
        "sum_p": sum_p,
        "mean_p": mean_p,
        "thresholds": thresh_list,
        "counts": counts,
        "fractions": fractions,
        "grid_11_counts": grid_11_counts,
        "K_uniform": k_uniform,
        "K_trapezoid": k_trapezoid,
    }


def autonomy_kernel(
    p_values: Sequence[float],
    taus: Sequence[float] = DEFAULT_TAUS,
) -> dict[str, Any]:
    """Evaluate float64 probability sequence using exact left-to-right IEEE-754 binary64 math."""
    p_list = [_validate_unit_float(p, "p_value") for p in p_values]
    tau_list = [_validate_unit_float(t, "tau") for t in taus]
    if len(tau_list) == 0:
        raise ValueError("taus cannot be empty")
    n = len(p_list)

    if n == 0:
        return {
            "format": "FLOAT",
            "n": 0,
            "mean_p": 0.0,
            "taus": tau_list,
            "A_counts": [0] * len(tau_list),
            "A_fractions": [0.0] * len(tau_list),
            "grid_21_counts": [0] * 21,
            "K_uniform": 0.0,
            "K_trapezoid": 0.0,
        }

    sum_p = 0.0
    for p in p_list:
        sum_p += p
    mean_p = sum_p / float(n)

    a_counts = [sum(1 for p in p_list if p > t) for t in tau_list]
    a_fractions = [c / float(n) for c in a_counts]
    grid_21_counts = [sum(1 for p in p_list if p > (i / 20.0)) for i in range(21)]
    grid21_sum = sum(grid_21_counts)
    k_uniform = grid21_sum / (21.0 * float(n))
    mid_sum = sum(grid_21_counts[1:20])
    k_trapezoid = (grid_21_counts[0] * 0.5 + float(mid_sum) + grid_21_counts[20] * 0.5) / (20.0 * float(n))

    return {
        "format": "FLOAT",
        "n": n,
        "mean_p": mean_p,
        "taus": tau_list,
        "A_counts": a_counts,
        "A_fractions": a_fractions,
        "grid_21_counts": grid_21_counts,
        "K_uniform": k_uniform,
        "K_trapezoid": k_trapezoid,
    }


def validate_log_id(value: str, label: str = "ID") -> str:
    """Validate a .LOG identifier against character, length, and PII firewall rules."""
    if not isinstance(value, str):
        raise ValueError(f"{label} must be a string")
    if not _ID_RE.match(value):
        raise ValueError(f"Invalid {label} format")
    if value in (".", ".."):
        raise ValueError(f"{label} cannot be '.' or '..'")
    if _SSN_LIKE_RE.search(value):
        raise ValueError(f"{label} rejected by PII firewall (SSN-like pattern)")
    if _MRN_PREFIX_RE.match(value):
        raise ValueError(f"{label} rejected by PII firewall (MRN prefix)")
    return value


def parse_log_line(line: str) -> dict[str, Any]:
    """Parse and strictly validate a single .LOG micro-summary line."""
    if not isinstance(line, str) or not line:
        raise ValueError("Empty or non-string .LOG line")
    if any(ord(ch) < 32 or ord(ch) > 126 for ch in line):
        raise ValueError("Control or non-ASCII character in .LOG line")
    if line != line.strip():
        raise ValueError("Leading or trailing whitespace in .LOG line")

    parts = line.split(";")
    if len(parts) != 8:
        raise ValueError(f"Expected 8 fields, got {len(parts)}")

    parsed: dict[str, Any] = {}
    for expected_key, part in zip(_LOG_KEYS, parts):
        if "=" not in part:
            raise ValueError(f"Missing '=' in field: {part}")
        key, val = part.split("=", 1)
        if key.upper() in FORBIDDEN_PII_KEYS:
            raise ValueError(f"Forbidden PII field key: {key}")
        if key != expected_key:
            raise ValueError(f"Expected key {expected_key}, got {key}")
        if key in ("PAT", "SES", "TYPE"):
            parsed[key] = validate_log_id(val, key)
        elif key == "N":
            if not _UINT_RE.match(val):
                raise ValueError(f"Invalid N integer: {val}")
            n_val = int(val)
            if n_val > MAX_P8_N:
                raise ValueError(f"N out of range: {n_val}")
            parsed["N"] = n_val
        else:
            if not _FRAC_RE.match(val):
                raise ValueError(f"Invalid fraction for {key}: {val}")
            f_val = float(val)
            if not math.isfinite(f_val) or f_val < 0.0 or f_val > 1.0:
                raise ValueError(f"Fraction out of range for {key}: {val}")
            parsed[key] = f_val

    if parsed["N"] == 0:
        if any(parsed[k] != 0.0 for k in ("M", "G", "VG", "K")):
            raise ValueError("When N == 0, M, G, VG, and K must all equal 0.0")

    return parsed


def _format_2dp(val: float, label: str) -> str:
    fval = _validate_unit_float(val, label)
    pct = int(math.floor(fval * 100.0 + 0.5))
    if pct < 0:
        pct = 0
    elif pct > 100:
        pct = 100
    return f"{pct // 100}.{pct % 100:02d}"


def format_log_line(pat: str, ses: str, session_type: str, p8_result: dict[str, Any]) -> str:
    """Format a canonical .LOG micro-summary line from a validated eval_p8 result."""
    v_pat = validate_log_id(pat, "PAT")
    v_ses = validate_log_id(ses, "SES")
    v_type = validate_log_id(session_type, "TYPE")
    if not isinstance(p8_result, dict):
        raise ValueError("p8_result must be a dict")
    n = p8_result.get("n")
    if isinstance(n, bool) or not isinstance(n, int) or n < 0 or n > MAX_P8_N:
        raise ValueError("Invalid n in p8_result")
    fractions = p8_result.get("fractions")
    if not isinstance(fractions, (list, tuple)) or len(fractions) < 3:
        raise ValueError("p8_result.fractions must have at least 3 thresholds")

    m_str = _format_2dp(p8_result.get("mean_p"), "mean_p")
    g_str = _format_2dp(fractions[1], "fractions[1]")
    vg_str = _format_2dp(fractions[2], "fractions[2]")
    k_str = _format_2dp(p8_result.get("K_uniform"), "K_uniform")
    return f"PAT={v_pat};SES={v_ses};TYPE={v_type};N={n};M={m_str};G={g_str};VG={vg_str};K={k_str}"


def _parse_float_csv(csv_text: str, allow_empty: bool) -> list[float]:
    if csv_text == "":
        if allow_empty:
            return []
        raise ValueError("Empty CSV is not allowed here")
    tokens = csv_text.split(",")
    out: list[float] = []
    for tok in tokens:
        if not _FLOAT_TOKEN_RE.match(tok):
            raise ValueError(f"Invalid ASCII decimal float token: {tok!r}")
        val = float(tok)
        if not math.isfinite(val) or val < 0.0 or val > 1.0:
            raise ValueError(f"Float token out of [0.0, 1.0]: {tok!r}")
        out.append(0.0 if val == 0.0 else val)
    return out


def canonical_check() -> dict[str, Any]:
    """Run Addendum #1 float and .P8 canonical self-tests."""
    canon_p = [0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75]
    canon_taus = [0.5, 0.7, 0.85]
    float_res = autonomy_kernel(canon_p, canon_taus)

    quantized = [quantize_u8(p) for p in canon_p]
    expected_q = [51, 102, 128, 166, 179, 204, 230, 26, 153, 191]
    if quantized != expected_q:
        raise AssertionError(f"Quantization mismatch: {quantized} != {expected_q}")

    p8_bytes = encode_p8_compact(quantized)
    p8_res = eval_p8(p8_bytes)

    ok = (
        float_res["n"] == 10
        and abs(float_res["mean_p"] - 0.56) < 1e-12
        and float_res["A_counts"] == [6, 3, 1]
        and float_res["A_fractions"] == [0.6, 0.3, 0.1]
        and float_res["grid_21_counts"] == [10, 10, 9, 9, 8, 8, 8, 8, 7, 7, 6, 6, 5, 4, 3, 2, 1, 1, 0, 0, 0]
        and float_res["K_uniform"] == 112.0 / 210.0
        and float_res["K_trapezoid"] == 0.535
        and p8_res["n"] == 10
        and p8_res["sum_p"] == 1430
        and p8_res["mean_p"] == 1430.0 / 2550.0
        and p8_res["counts"] == [6, 3, 1]
        and p8_res["fractions"] == [0.6, 0.3, 0.1]
        and p8_res["grid_11_counts"] == [10, 9, 8, 8, 7, 6, 5, 3, 1, 0, 0]
        and p8_res["K_uniform"] == 57.0 / 110.0
        and p8_res["K_trapezoid"] == 0.52
    )
    if not ok:
        raise AssertionError("Canonical check verification failed")
    return {"float_result": float_res, "p8_result": p8_res, "ok": True}


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        sys.stderr.write("Usage: autonomy_kernel.py <eval-p8|eval-float|parse-log|to-log|canonical-check> ...\n")
        return 1

    cmd = args[0]
    try:
        if cmd == "eval-p8":
            if len(args) != 2:
                raise ValueError("eval-p8 requires <path>")
            with open(args[1], "rb") as fh:
                data = fh.read()
            print(json.dumps(eval_p8(data), separators=(",", ":")))
            return 0

        if cmd == "eval-float":
            if len(args) not in (2, 3):
                raise ValueError("eval-float requires <p_csv> [taus_csv]")
            p_vals = _parse_float_csv(args[1], allow_empty=True)
            taus = _parse_float_csv(args[2], allow_empty=False) if len(args) == 3 else list(DEFAULT_TAUS)
            print(json.dumps(autonomy_kernel(p_vals, taus), separators=(",", ":")))
            return 0

        if cmd == "parse-log":
            if len(args) != 2:
                raise ValueError("parse-log requires <line>")
            print(json.dumps(parse_log_line(args[1]), separators=(",", ":")))
            return 0

        if cmd == "to-log":
            if len(args) != 5:
                raise ValueError("to-log requires <pat> <ses> <type> <path.p8>")
            pat, ses, session_type, path = args[1], args[2], args[3], args[4]
            validate_log_id(pat, "PAT")
            validate_log_id(ses, "SES")
            validate_log_id(session_type, "TYPE")
            with open(path, "rb") as fh:
                data = fh.read()
            p8_res = eval_p8(data)
            print(format_log_line(pat, ses, session_type, p8_res))
            return 0

        if cmd == "canonical-check":
            if len(args) != 1:
                raise ValueError("canonical-check takes no extra arguments")
            print(json.dumps(canonical_check(), separators=(",", ":")))
            return 0

        raise ValueError(f"Unknown subcommand: {cmd}")
    except Exception as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
