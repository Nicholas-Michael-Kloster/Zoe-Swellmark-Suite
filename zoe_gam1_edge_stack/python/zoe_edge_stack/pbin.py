"""Zoe Swellmark GAM-1 Edge Stack: Ultra-compact binary .PBIN v1 (APBF) and .P text I/O.

Non-clinical computational research and instrumentation prototype only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from pathlib import Path
import struct
from typing import Iterable, Sequence

from .scorers import (
    NAME_TO_PHASE,
    NAME_TO_PTYPE,
    PHASE_NAMES,
    PTYPE_NAMES,
    PType,
    RehabPhase,
)

PBIN_MAGIC = b"APBF"
PBIN_VERSION = 0x01
PBIN_HEADER_SIZE = 14
MAX_ID_LEN = 32


class PBinError(ValueError):
    """Raised when a .PBIN or .P payload fails strict validation."""


def _validate_ascii_id(value: str, field_name: str) -> bytes:
    try:
        raw = value.encode("ascii")
    except UnicodeEncodeError as exc:
        raise PBinError(f"{field_name} must be pure ASCII") from exc
    if len(raw) > MAX_ID_LEN:
        raise PBinError(f"{field_name} exceeds {MAX_ID_LEN} bytes")
    for b in raw:
        if b < 0x20 or b > 0x7E:
            raise PBinError(f"{field_name} contains non-printable ASCII byte 0x{b:02x}")
    return raw


def _validate_decoded_ascii_id(raw: bytes, field_name: str) -> str:
    if len(raw) > MAX_ID_LEN:
        raise PBinError(f"{field_name} exceeds {MAX_ID_LEN} bytes")
    for b in raw:
        if b < 0x20 or b > 0x7E:
            raise PBinError(f"{field_name} contains non-printable ASCII byte 0x{b:02x}")
    return raw.decode("ascii")


def _validate_p_type(p_type: int) -> int:
    if isinstance(p_type, bool) or not isinstance(p_type, int) or p_type < 0 or p_type > 4:
        raise PBinError(f"invalid p_type: {p_type!r}")
    return int(p_type)


def _validate_rehab_phase(rehab_phase: int) -> int:
    if (
        isinstance(rehab_phase, bool)
        or not isinstance(rehab_phase, int)
        or rehab_phase < 0
        or rehab_phase > 3
    ):
        raise PBinError(f"invalid rehab_phase: {rehab_phase!r}")
    return int(rehab_phase)


def _validate_p_values(p_values: Iterable[float]) -> list[float]:
    out: list[float] = []
    for idx, val in enumerate(p_values):
        fval = float(val)
        if not math.isfinite(fval) or fval < 0.0 or fval > 1.0:
            raise PBinError(f"p_values[{idx}] out of [0.0, 1.0] or non-finite: {val!r}")
        out.append(fval)
    return out


@dataclass
class PBinDocument:
    p_type: int
    rehab_phase: int
    patient_id: str = ""
    session_id: str = ""
    p_values: list[float] = field(default_factory=list)
    advisory_only: bool = True
    clinical_action_authorized: bool = False
    cure_claim: bool = False
    wet_lab_validation_required: bool = True
    sentience_claimed: bool = False
    zoe_clone_claimed: bool = False
    l5_agi_qualified: bool = False
    actuator_command_issued: bool = False

    def __post_init__(self) -> None:
        self.p_type = _validate_p_type(int(self.p_type))
        self.rehab_phase = _validate_rehab_phase(int(self.rehab_phase))
        _validate_ascii_id(self.patient_id, "patient_id")
        _validate_ascii_id(self.session_id, "session_id")
        self.p_values = _validate_p_values(self.p_values)


def encode_pbin(doc: PBinDocument) -> bytes:
    p_type = _validate_p_type(int(doc.p_type))
    rehab_phase = _validate_rehab_phase(int(doc.rehab_phase))
    pid_bytes = _validate_ascii_id(doc.patient_id, "patient_id")
    sid_bytes = _validate_ascii_id(doc.session_id, "session_id")
    vals = _validate_p_values(doc.p_values)
    n = len(vals)
    if n > 0xFFFFFFFF:
        raise PBinError("N exceeds uint32 range")

    header = struct.pack(
        "<4sBBBBI BB".replace(" ", ""),
        PBIN_MAGIC,
        PBIN_VERSION,
        p_type,
        rehab_phase,
        0x00,
        n,
        len(pid_bytes),
        len(sid_bytes),
    )

    if n == 0:
        payload = b""
    else:
        packed_vals = bytearray(4 * n)
        offset = 0
        for v in vals:
            struct.pack_into("<f", packed_vals, offset, v)
            f32 = struct.unpack_from("<f", packed_vals, offset)[0]
            if not math.isfinite(f32) or f32 < 0.0 or f32 > 1.0:
                raise PBinError(f"float32 value out of [0, 1]: {f32!r}")
            offset += 4
        payload = bytes(packed_vals)

    return header + pid_bytes + sid_bytes + payload


def decode_pbin(data: bytes) -> PBinDocument:
    if len(data) < PBIN_HEADER_SIZE:
        raise PBinError(f"truncated .PBIN header: {len(data)} bytes < {PBIN_HEADER_SIZE}")

    magic, version, p_type, rehab_phase, reserved, n, pid_len, sid_len = struct.unpack_from(
        "<4sBBBBIBB", data, 0
    )

    if magic != PBIN_MAGIC:
        raise PBinError(f"invalid magic: {magic!r}")
    if version != PBIN_VERSION:
        raise PBinError(f"unsupported version: {version}")
    if p_type > 4:
        raise PBinError(f"invalid p_type: {p_type}")
    if rehab_phase > 3:
        raise PBinError(f"invalid rehab_phase: {rehab_phase}")
    if reserved != 0x00:
        raise PBinError(f"non-zero reserved byte: 0x{reserved:02x}")
    if pid_len > MAX_ID_LEN:
        raise PBinError(f"patient_id_len exceeds {MAX_ID_LEN}: {pid_len}")
    if sid_len > MAX_ID_LEN:
        raise PBinError(f"session_id_len exceeds {MAX_ID_LEN}: {sid_len}")
    if n > (0xFFFFFFFF - PBIN_HEADER_SIZE - pid_len - sid_len) // 4:
        raise PBinError("element count N causes size overflow")

    expected_size = PBIN_HEADER_SIZE + pid_len + sid_len + 4 * n
    if len(data) != expected_size:
        raise PBinError(
            f"size mismatch: got {len(data)} bytes, expected {expected_size}"
        )

    pos = PBIN_HEADER_SIZE
    patient_id = _validate_decoded_ascii_id(data[pos : pos + pid_len], "patient_id")
    pos += pid_len
    session_id = _validate_decoded_ascii_id(data[pos : pos + sid_len], "session_id")
    pos += sid_len

    p_values: list[float] = []
    if n > 0:
        unpacked = struct.unpack_from(f"<{n}f", data, pos)
        for idx, val in enumerate(unpacked):
            if not math.isfinite(val) or val < 0.0 or val > 1.0:
                raise PBinError(
                    f"decoded p_values[{idx}] out of [0.0, 1.0] or non-finite: {val!r}"
                )
            p_values.append(float(val))

    return PBinDocument(
        p_type=p_type,
        rehab_phase=rehab_phase,
        patient_id=patient_id,
        session_id=session_id,
        p_values=p_values,
    )


def write_pbin(path: str | Path, doc: PBinDocument) -> Path:
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(encode_pbin(doc))
    return out_path


def read_pbin(path: str | Path) -> PBinDocument:
    in_path = Path(path)
    return decode_pbin(in_path.read_bytes())


def _parse_ptype_token(token: str) -> int:
    key = token.strip()
    if key in NAME_TO_PTYPE:
        return int(NAME_TO_PTYPE[key])
    try:
        val = int(key, 10)
    except ValueError as exc:
        raise PBinError(f"invalid p_type token in .P file: {token!r}") from exc
    return _validate_p_type(val)


def _parse_phase_token(token: str) -> int:
    key = token.strip()
    if key in NAME_TO_PHASE:
        return int(NAME_TO_PHASE[key])
    try:
        val = int(key, 10)
    except ValueError as exc:
        raise PBinError(f"invalid rehab_phase token in .P file: {token!r}") from exc
    return _validate_rehab_phase(val)


def format_p_text(doc: PBinDocument) -> str:
    p_type = _validate_p_type(int(doc.p_type))
    rehab_phase = _validate_rehab_phase(int(doc.rehab_phase))
    _validate_ascii_id(doc.patient_id, "patient_id")
    _validate_ascii_id(doc.session_id, "session_id")
    vals = _validate_p_values(doc.p_values)

    lines = [
        "# AUTONOMY_P_LOG v1",
        f"# p_type={PTYPE_NAMES[p_type]}",
        f"# rehab_phase={PHASE_NAMES[rehab_phase]}",
        f"# patient_id={doc.patient_id}",
        f"# session_id={doc.session_id}",
        f"# count={len(vals)}",
        "# advisory_only=true",
        "# clinical_action_authorized=false",
    ]
    for v in vals:
        lines.append(f"{v:.8f}")
    return "\n".join(lines) + "\n"


def parse_p_text(text: str) -> PBinDocument:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "# AUTONOMY_P_LOG v1":
        raise PBinError(".P file line 1 must be exactly '# AUTONOMY_P_LOG v1'")

    p_type = int(PType.ARM_REACH)
    rehab_phase = int(RehabPhase.UNKNOWN)
    patient_id = ""
    session_id = ""
    declared_count: int | None = None
    p_values: list[float] = []

    for lineno, raw_line in enumerate(lines[1:], start=2):
        stripped = raw_line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            comment_body = stripped[1:].strip()
            if "=" in comment_body:
                key, val = comment_body.split("=", 1)
                key = key.strip()
                val = val.strip()
                if key == "p_type":
                    p_type = _parse_ptype_token(val)
                elif key == "rehab_phase":
                    rehab_phase = _parse_phase_token(val)
                elif key == "patient_id":
                    _validate_ascii_id(val, "patient_id")
                    patient_id = val
                elif key == "session_id":
                    _validate_ascii_id(val, "session_id")
                    session_id = val
                elif key == "count":
                    try:
                        declared_count = int(val, 10)
                    except ValueError as exc:
                        raise PBinError(f"invalid # count= on line {lineno}: {val!r}") from exc
                    if declared_count < 0:
                        raise PBinError(f"negative # count= on line {lineno}: {declared_count}")
            continue

        try:
            fval = float(stripped)
        except ValueError as exc:
            raise PBinError(f"non-numeric .P value on line {lineno}: {stripped!r}") from exc
        if not math.isfinite(fval) or fval < 0.0 or fval > 1.0:
            raise PBinError(f"out-of-range .P value on line {lineno}: {stripped!r}")
        p_values.append(fval)

    if declared_count is not None and len(p_values) != declared_count:
        raise PBinError(
            f".P count mismatch: declared {declared_count}, parsed {len(p_values)}"
        )

    return PBinDocument(
        p_type=p_type,
        rehab_phase=rehab_phase,
        patient_id=patient_id,
        session_id=session_id,
        p_values=p_values,
    )


def write_p_text(path: str | Path, doc: PBinDocument) -> Path:
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(format_p_text(doc), encoding="ascii")
    return out_path


def read_p_text(path: str | Path) -> PBinDocument:
    in_path = Path(path)
    return parse_p_text(in_path.read_text(encoding="utf-8"))


def p_to_pbin(in_p_path: str | Path, out_pbin_path: str | Path) -> PBinDocument:
    doc = read_p_text(in_p_path)
    write_pbin(out_pbin_path, doc)
    return doc


def pbin_to_p(in_pbin_path: str | Path, out_p_path: str | Path) -> PBinDocument:
    doc = read_pbin(in_pbin_path)
    write_p_text(out_p_path, doc)
    return doc
