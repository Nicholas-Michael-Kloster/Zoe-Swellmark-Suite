"""Black-box acceptance tests for the AM-1 to C64 User-Port serial bridge."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from bridge import am1_c64_sender as sender

ROOT = Path(__file__).resolve().parent.parent
INO_PATH = ROOT / "bridge" / "c64_serial_bridge.ino"
SENDER_PATH = ROOT / "bridge" / "am1_c64_sender.py"


def test_loopback_self_test() -> None:
    """Built-in loopback self-test passes."""
    assert sender.run_loopback_self_test() is True


def test_parse_am1_line_valid_and_invalid() -> None:
    """AM-1 line parser validates tag syntax, token count, and finite floats."""
    assert sender.parse_am1_line("KNEE 0.64 0.21 0.61\n") == ("KNEE", 0.64, 0.21, 0.61)
    assert sender.parse_am1_line("  STS  0.1 0.5 0.9 \r\n") == ("STS", 0.1, 0.5, 0.9)
    assert sender.parse_am1_line("A1 0 1 -0.5") == ("A1", 0.0, 1.0, -0.5)

    invalid_lines = [
        "",
        "   ",
        "KNEE 0.5 0.5",
        "KNEE 0.5 0.5 0.5 0.5",
        "knee 0.5 0.5 0.5",
        "TOOLONG 0.5 0.5 0.5",
        "K-1 0.5 0.5 0.5",
        "KNEE nan 0.5 0.5",
        "KNEE 0.5 inf 0.5",
        "KNEE 0.5 0.5 -inf",
        "KNEE abc 0.5 0.5",
    ]
    for line in invalid_lines:
        with pytest.raises(ValueError):
            sender.parse_am1_line(line)


def test_encode_decode_roundtrip_and_checksum() -> None:
    """Wire frame encoding, XOR checksum, padding, and clamping roundtrip accurately."""
    frame = sender.encode_c64_frame("KNEE", 0.64, 0.21, 0.61)
    assert frame.endswith(b"\r")
    assert frame.startswith(b"$KNEE,163,54,156*")
    decoded = sender.decode_c64_frame(frame)
    assert decoded["tag"] == "KNEE"
    assert decoded["raw_tag"] == "KNEE"
    assert decoded["b1"] == 163
    assert decoded["b2"] == 54
    assert decoded["b3"] == 156
    assert decoded["bytes"] == (163, 54, 156)

    # Short tag padding and finite clamping
    sts_frame = sender.encode_c64_frame("STS", -0.5, 0.70, 1.5)
    sts_dec = sender.decode_c64_frame(sts_frame)
    assert sts_dec["tag"] == "STS"
    assert sts_dec["raw_tag"] == "STS "
    assert sts_dec["bytes"] == (0, 179, 255)


def test_decode_rejects_corrupt_frames() -> None:
    """Corrupt checksums, missing delimiters, out-of-range uint8, and bad tags are rejected."""
    valid = sender.encode_c64_frame("GAIT", 0.2, 0.5, 0.8)
    bad_chk = valid[:-3] + (b"00" if valid[-3:-1] != b"00" else b"FF") + b"\r"

    corrupt_frames: list[bytes] = [
        bad_chk,
        valid[1:],
        valid[:-1],
        b"$GAIT,51,128,204\r",
        b"$GAIT,51,128\r",
        b"$GAIT,51,128,204*ZZ\r",
        b"$GAIT\n,51,128,204*00\r",
        b"$gait,51,128,204*00\r",
        b"\xff$GAIT,51,128,204*00\r",
    ]

    # Out-of-bounds uint8 with an otherwise valid XOR checksum
    body = b"GAIT,256,128,204"
    chk = 0
    for b in body:
        chk ^= b
    corrupt_frames.append(b"$" + body + f"*{chk:02X}\r".encode("ascii"))

    for bad in corrupt_frames:
        with pytest.raises(ValueError):
            sender.decode_c64_frame(bad)

    for non_finite in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError):
            sender.encode_c64_frame("KNEE", non_finite, 0.5, 0.5)


def test_cli_self_test_and_dry_run_send() -> None:
    """CLI --self-test and --send dry-run succeed without touching hardware."""
    res_self = subprocess.run(
        [sys.executable, str(SENDER_PATH), "--self-test"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert res_self.returncode == 0, res_self.stderr
    assert "SELF_TEST_OK=True" in res_self.stdout

    res_send = subprocess.run(
        [sys.executable, str(SENDER_PATH), "--send", "KNEE 0.64 0.21 0.61"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert res_send.returncode == 0, res_send.stderr
    assert "ENCODED_FRAME=$KNEE,163,54,156*" in res_send.stdout
    assert "NO_PORT_REQUESTED" in res_send.stdout


def test_arduino_sketch_pins_baud_and_safety_docs() -> None:
    """bridge/c64_serial_bridge.ino includes required pins, bauds, framing, and level-shift safety."""
    assert INO_PATH.is_file()
    text = INO_PATH.read_text(encoding="utf-8")
    for token in (
        "115200",
        "1200",
        "300",
        "2400",
        "SoftwareSerial",
        "C64_RX_PIN = 10",
        "C64_TX_PIN = 11",
        "Pin A",
        "Pin B",
        "Pin C",
        "Pin M",
        "74LS04",
        "MAX232",
        "advisory_only = True",
        "clinical_action_authorized = False",
    ):
        assert token in text, f"missing expected token {token!r} in {INO_PATH}"
