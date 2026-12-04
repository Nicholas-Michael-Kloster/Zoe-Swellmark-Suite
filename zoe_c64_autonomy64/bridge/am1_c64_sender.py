#!/usr/bin/env python3
"""
Zoe Swellmark Autonomy Console 64 - AM-1 to C64 User-Port Serial Protocol Bridge.

Non-clinical computational research, archival, and educational instrumentation only.
advisory_only=True, clinical_action_authorized=False, cure_claim=False,
wet_lab_validation_required=True, sentience_claimed=False,
zoe_clone_claimed=False, l5_agi_qualified=False.

9-Sister Honeycomb Council:
  Lead: Eliza (0,1) | Support: Zoe (0,0), Tosi (1,-1) | Verifier: Mono (2,-1)
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from typing import Any

CONSTITUTIONAL_FLAGS: dict[str, bool] = {
    "advisory_only": True,
    "clinical_action_authorized": False,
    "cure_claim": False,
    "wet_lab_validation_required": True,
    "sentience_claimed": False,
    "zoe_clone_claimed": False,
    "l5_agi_qualified": False,
}

_TAG_RE = re.compile(r"^[A-Z0-9]{1,4}$")
_HEX2_RE = re.compile(r"^[0-9A-Fa-f]{2}$")
_UINT_RE = re.compile(r"^[0-9]{1,3}$")


def clamp01(x: float) -> float:
    """Clamp a finite float to [0.0, 1.0]."""
    if x < 0.0:
        return 0.0
    if x > 1.0:
        return 1.0
    return float(x)


def quantize_p(v: float) -> int:
    """Quantize a finite float in [0.0, 1.0] to uint8 using floor(clamp01(v)*255 + 0.5)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):
        raise ValueError(f"Expected finite numeric value, got {v!r}")
    return int(math.floor(clamp01(float(v)) * 255.0 + 0.5))


def _xor_checksum(payload_bytes: bytes) -> int:
    chk = 0
    for byte in payload_bytes:
        chk ^= byte
    return chk & 0xFF


def parse_am1_line(line: str) -> tuple[str, float, float, float]:
    """
    Parse an AM-1 USB serial ASCII line of the form '<TAG> <F1> <F2> <F3>'.

    Validates a 1..4 char uppercase tag [A-Z0-9]{1,4} and 3 finite floats.
    Raises ValueError on invalid input.
    """
    if not isinstance(line, str):
        raise ValueError("Input line must be a str")
    stripped = line.strip()
    if not stripped:
        raise ValueError("Empty AM-1 line")
    parts = stripped.split()
    if len(parts) != 4:
        raise ValueError(f"Expected 4 tokens (<TAG> <F1> <F2> <F3>), got {len(parts)}")

    tag = parts[0]
    if not _TAG_RE.fullmatch(tag):
        raise ValueError(f"Invalid tag {tag!r}: must match ^[A-Z0-9]{{1,4}}$")

    vals: list[float] = []
    for idx, token in enumerate(parts[1:], start=1):
        try:
            val = float(token)
        except ValueError as exc:
            raise ValueError(f"Invalid float token at position {idx}: {token!r}") from exc
        if not math.isfinite(val):
            raise ValueError(f"Non-finite float at position {idx}: {token!r}")
        vals.append(val)

    return tag, vals[0], vals[1], vals[2]


def encode_c64_frame(tag: str, v1: float, v2: float, v3: float) -> bytes:
    """
    Encode (tag, v1, v2, v3) into a C64 User-Port wire packet:
      $<TAG4>,<B1>,<B2>,<B3>*<CHK2>\\r
    Rejects invalid tags or non-finite (NaN/Inf) floats with ValueError.
    Clamps finite floats to [0.0, 1.0] before 8-bit quantization.
    """
    if not isinstance(tag, str) or not _TAG_RE.fullmatch(tag):
        raise ValueError(f"Invalid tag {tag!r}: must match ^[A-Z0-9]{{1,4}}$")

    b1 = quantize_p(v1)
    b2 = quantize_p(v2)
    b3 = quantize_p(v3)
    tag4 = f"{tag:<4}"
    body = f"{tag4},{b1},{b2},{b3}".encode("ascii")
    chk = _xor_checksum(body)
    return b"$" + body + f"*{chk:02X}\r".encode("ascii")


def decode_c64_frame(frame: bytes | str) -> dict[str, Any]:
    """
    Decode and verify a C64 User-Port wire packet '$<TAG4>,<B1>,<B2>,<B3>*<CHK2>\\r'.
    Raises ValueError on malformed framing, checksum mismatch, or out-of-range bytes.
    """
    if isinstance(frame, (bytes, bytearray)):
        try:
            text = bytes(frame).decode("ascii")
        except UnicodeDecodeError as exc:
            raise ValueError("Wire frame contains non-ASCII bytes") from exc
    elif isinstance(frame, str):
        text = frame
    else:
        raise ValueError(f"Unsupported frame type: {type(frame).__name__}")

    if not text.startswith("$") or not text.endswith("\r"):
        raise ValueError("Frame must start with '$' and end with '\\r' (0x0D)")

    inner = text[1:-1]
    if "\r" in inner or "\n" in inner:
        raise ValueError("Unexpected newline inside frame body")

    if inner.count("*") != 1:
        raise ValueError("Frame must contain exactly one '*' checksum delimiter")

    body_str, chk_str = inner.split("*", 1)
    if not _HEX2_RE.fullmatch(chk_str):
        raise ValueError(f"Invalid 2-hex checksum field: {chk_str!r}")

    expected_chk = _xor_checksum(body_str.encode("ascii"))
    given_chk = int(chk_str, 16)
    if given_chk != expected_chk:
        raise ValueError(
            f"Checksum mismatch: got 0x{given_chk:02X}, expected 0x{expected_chk:02X}"
        )

    fields = body_str.split(",")
    if len(fields) != 4:
        raise ValueError(f"Expected 4 comma-separated payload fields, got {len(fields)}")

    raw_tag = fields[0]
    if len(raw_tag) != 4:
        raise ValueError(f"Wire tag must be 4 characters, got {raw_tag!r}")

    stripped_tag = raw_tag.rstrip(" ")
    if not _TAG_RE.fullmatch(stripped_tag) or raw_tag != f"{stripped_tag:<4}":
        raise ValueError(f"Invalid wire tag {raw_tag!r}")

    parsed_bytes: list[int] = []
    for idx, field in enumerate(fields[1:], start=1):
        if not _UINT_RE.fullmatch(field):
            raise ValueError(f"Invalid uint8 decimal field {idx}: {field!r}")
        val = int(field, 10)
        if val < 0 or val > 255:
            raise ValueError(f"Byte field {idx} out of uint8 bounds [0..255]: {val}")
        parsed_bytes.append(val)

    b1, b2, b3 = parsed_bytes
    chk_hex = f"{expected_chk:02X}"
    return {
        "tag": stripped_tag,
        "raw_tag": raw_tag,
        "bytes": (b1, b2, b3),
        "values": (b1 / 255.0, b2 / 255.0, b3 / 255.0),
        "b1": b1,
        "b2": b2,
        "b3": b3,
        "checksum": chk_hex,
    }


def _expect_value_error(fn: Any, *args: Any) -> None:
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f"Expected ValueError from {fn.__name__}{args!r}")


def run_loopback_self_test() -> bool:
    """Verify AM-1 line parsing, wire encoding, decoding, clamping, and error rejection."""
    tag, v1, v2, v3 = parse_am1_line("KNEE 0.64 0.21 0.61\n")
    assert (tag, v1, v2, v3) == ("KNEE", 0.64, 0.21, 0.61)

    frame = encode_c64_frame(tag, v1, v2, v3)
    assert frame.startswith(b"$KNEE,163,54,156*") and frame.endswith(b"\r")
    decoded = decode_c64_frame(frame)
    assert decoded["tag"] == "KNEE"
    assert decoded["raw_tag"] == "KNEE"
    assert decoded["bytes"] == (163, 54, 156)
    assert decoded["b1"] == 163 and decoded["b2"] == 54 and decoded["b3"] == 156

    # Short tag padding ("STS" -> "STS ") and clamping finite out-of-range inputs
    sts_tag, s1, s2, s3 = parse_am1_line("STS -0.25 0.70 1.35")
    sts_frame = encode_c64_frame(sts_tag, s1, s2, s3)
    sts_dec = decode_c64_frame(sts_frame)
    assert sts_dec["tag"] == "STS"
    assert sts_dec["raw_tag"] == "STS "
    assert sts_dec["bytes"] == (0, 179, 255)
    assert abs(sts_dec["values"][1] - (179.0 / 255.0)) < 1e-15

    # Golden rounding boundary (0.5 -> 128, 0.7 -> 179)
    half_dec = decode_c64_frame(encode_c64_frame("AUTO", 0.0, 0.5, 0.7))
    assert half_dec["bytes"] == (0, 128, 179)

    # Reject invalid lines, NaN/Inf, bad checksums, bad framing, and >255 bytes
    _expect_value_error(parse_am1_line, "knee 0.5 0.5 0.5")
    _expect_value_error(parse_am1_line, "TOOLONG 0.5 0.5 0.5")
    _expect_value_error(parse_am1_line, "KNEE 0.5 nan 0.5")
    _expect_value_error(parse_am1_line, "KNEE 0.5 inf 0.5")
    _expect_value_error(parse_am1_line, "KNEE 0.5 0.5")
    _expect_value_error(encode_c64_frame, "KNEE", float("nan"), 0.5, 0.5)
    _expect_value_error(encode_c64_frame, "KNEE", 0.5, float("inf"), 0.5)

    # Corrupt checksum
    corrupt_chk = frame[:-2] + (b"00" if frame[-3:-1] != b"00" else b"FF") + b"\r"
    _expect_value_error(decode_c64_frame, corrupt_chk)
    _expect_value_error(decode_c64_frame, frame[1:])  # Missing '$'
    _expect_value_error(decode_c64_frame, frame[:-1])  # Missing '\r'
    _expect_value_error(decode_c64_frame, b"$KNEE,163,54,156\r")  # Missing '*'

    # Corrupt >255 value with valid checksum
    bad_body = b"KNEE,256,54,156"
    bad_chk = _xor_checksum(bad_body)
    _expect_value_error(decode_c64_frame, b"$" + bad_body + f"*{bad_chk:02X}\r".encode("ascii"))

    return True


def _send_over_serial(port: str, baud: int, payload: bytes) -> None:
    try:
        import serial  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "pyserial is not installed; omit --port for dry-run frame output or install pyserial."
        ) from exc

    with serial.Serial(port, baudrate=baud, timeout=1.0) as ser:
        ser.write(payload)
        ser.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Zoe Swellmark Autonomy Console 64 - AM-1 to C64 Serial Bridge Tool"
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run loopback frame encode/decode and validation self-test.",
    )
    parser.add_argument(
        "--send",
        type=str,
        default=None,
        help="AM-1 line to encode (e.g. 'KNEE 0.64 0.21 0.61').",
    )
    parser.add_argument(
        "--port",
        type=str,
        default=None,
        help="Optional serial device path (if omitted, prints frame without opening hardware).",
    )
    parser.add_argument(
        "--baud",
        type=int,
        default=115200,
        help="Serial baud rate when --port is supplied (default: 115200).",
    )
    args = parser.parse_args(argv)

    if not args.self_test and args.send is None:
        parser.print_help()
        return 0

    if args.self_test:
        ok = run_loopback_self_test()
        print(f"SELF_TEST_OK={ok}")

    if args.send is not None:
        tag, v1, v2, v3 = parse_am1_line(args.send)
        frame = encode_c64_frame(tag, v1, v2, v3)
        decoded = decode_c64_frame(frame)
        printable = frame.decode("ascii").rstrip("\r")
        print(f"ENCODED_FRAME={printable}\\r")
        print(
            f"DECODED tag={decoded['tag']} raw_tag={decoded['raw_tag']!r} "
            f"bytes={decoded['bytes']} checksum={decoded['checksum']}"
        )
        if args.port:
            _send_over_serial(args.port, args.baud, (args.send.strip() + "\n").encode("ascii"))
            print(f"SERIAL_SENT port={args.port} baud={args.baud}")
        else:
            print("NO_PORT_REQUESTED: dry-run complete (no hardware port opened).")

    return 0


if __name__ == "__main__":
    sys.exit(main())
