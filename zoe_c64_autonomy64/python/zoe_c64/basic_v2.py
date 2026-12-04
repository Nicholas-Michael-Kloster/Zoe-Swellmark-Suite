"""Commodore 64 BASIC V2 tokenizer, detokenizer, and PRG link-pointer verifier.

Framed strictly for non-clinical computational research, archival, and educational instrumentation.
"""

from __future__ import annotations

import struct

DEFAULT_BASIC_START = 0x0801
MAX_LINE_NUMBER = 63999
MAX_SOURCE_LINE_LEN = 80

# Canonical Commodore 64 BASIC V2 token table ($80..$CB)
BASIC_V2_TOKENS: dict[int, str] = {
    0x80: "END",
    0x81: "FOR",
    0x82: "NEXT",
    0x83: "DATA",
    0x84: "INPUT#",
    0x85: "INPUT",
    0x86: "DIM",
    0x87: "READ",
    0x88: "LET",
    0x89: "GOTO",
    0x8A: "RUN",
    0x8B: "IF",
    0x8C: "RESTORE",
    0x8D: "GOSUB",
    0x8E: "RETURN",
    0x8F: "REM",
    0x90: "STOP",
    0x91: "ON",
    0x92: "WAIT",
    0x93: "LOAD",
    0x94: "SAVE",
    0x95: "VERIFY",
    0x96: "DEF",
    0x97: "POKE",
    0x98: "PRINT#",
    0x99: "PRINT",
    0x9A: "CONT",
    0x9B: "LIST",
    0x9C: "CLR",
    0x9D: "CMD",
    0x9E: "SYS",
    0x9F: "OPEN",
    0xA0: "CLOSE",
    0xA1: "GET",
    0xA2: "NEW",
    0xA3: "TAB(",
    0xA4: "TO",
    0xA5: "FN",
    0xA6: "SPC(",
    0xA7: "THEN",
    0xA8: "NOT",
    0xA9: "STEP",
    0xAA: "+",
    0xAB: "-",
    0xAC: "*",
    0xAD: "/",
    0xAE: "^",
    0xAF: "AND",
    0xB0: "OR",
    0xB1: ">",
    0xB2: "=",
    0xB3: "<",
    0xB4: "SGN",
    0xB5: "INT",
    0xB6: "ABS",
    0xB7: "USR",
    0xB8: "FRE",
    0xB9: "POS",
    0xBA: "SQR",
    0xBB: "RND",
    0xBC: "LOG",
    0xBD: "EXP",
    0xBE: "COS",
    0xBF: "SIN",
    0xC0: "TAN",
    0xC1: "ATN",
    0xC2: "PEEK",
    0xC3: "LEN",
    0xC4: "STR$",
    0xC5: "VAL",
    0xC6: "ASC",
    0xC7: "CHR$",
    0xC8: "LEFT$",
    0xC9: "RIGHT$",
    0xCA: "MID$",
    0xCB: "GO",
}

# Sorted longest-first for greedy longest-match crunching (e.g. INPUT# before INPUT, GOTO before GO)
_TOKEN_PAIRS_BY_LEN: list[tuple[str, int]] = sorted(
    ((kw, tok) for tok, kw in BASIC_V2_TOKENS.items()),
    key=lambda item: (-len(item[0]), item[1]),
)

_TOKEN_DATA = 0x83
_TOKEN_REM = 0x8F
_TOKEN_PRINT = 0x99


def _crunch_line_body(body: str) -> bytes:
    """Crunch a single C64 BASIC V2 line body (after line number) into tokenized PETSCII bytes."""
    out = bytearray()
    n = len(body)
    i = 0
    in_quotes = False
    in_rem = False
    in_data = False

    while i < n:
        ch = body[i]
        code = ord(ch)

        if in_rem:
            if code > 0xFF:
                raise ValueError(f"non-8bit character in REM tail: {ch!r}")
            out.append(code)
            i += 1
            continue

        if ch == '"':
            in_quotes = not in_quotes
            out.append(0x22)
            i += 1
            continue

        if in_quotes:
            if code > 0xFF:
                raise ValueError(f"non-8bit character in string literal: {ch!r}")
            out.append(code)
            i += 1
            continue

        if in_data:
            if ch == ":":
                in_data = False
                out.append(0x3A)
                i += 1
                continue
            if code > 0xFF:
                raise ValueError(f"non-8bit character in DATA payload: {ch!r}")
            out.append(code)
            i += 1
            continue

        if ch == "?":
            out.append(_TOKEN_PRINT)
            i += 1
            continue

        upper_rest = body[i:].upper()
        matched_tok: int | None = None
        matched_len = 0
        for kw, tok in _TOKEN_PAIRS_BY_LEN:
            if upper_rest.startswith(kw):
                matched_tok = tok
                matched_len = len(kw)
                break

        if matched_tok is not None:
            out.append(matched_tok)
            i += matched_len
            if matched_tok == _TOKEN_REM:
                in_rem = True
            elif matched_tok == _TOKEN_DATA:
                in_data = True
            continue

        if "a" <= ch <= "z":
            out.append(ord(ch.upper()))
        elif 0x20 <= code <= 0xFF:
            out.append(code)
        else:
            raise ValueError(f"unsupported character {ch!r} (0x{code:02X}) in BASIC line")
        i += 1

    return bytes(out)


def tokenize_basic(source: str, start_addr: int = DEFAULT_BASIC_START) -> bytes:
    """Tokenize C64 BASIC V2 source text into a $0801-linked .PRG binary."""
    if start_addr < 0 or start_addr > 0xFFFF:
        raise ValueError(f"invalid start_addr 0x{start_addr:04X}")

    prg = bytearray(struct.pack("<H", start_addr))
    addr = start_addr
    prev_line_num = -1

    for raw_line in source.splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            continue
        if len(line) > MAX_SOURCE_LINE_LEN:
            raise ValueError(
                f"BASIC source line exceeds {MAX_SOURCE_LINE_LEN} chars ({len(line)}): {line!r}"
            )

        stripped = line.lstrip()
        idx = 0
        while idx < len(stripped) and stripped[idx].isdigit():
            idx += 1
        if idx == 0:
            raise ValueError(f"missing BASIC line number on line: {line!r}")

        line_num = int(stripped[:idx])
        if line_num < 0 or line_num > MAX_LINE_NUMBER:
            raise ValueError(f"line number {line_num} out of 0..{MAX_LINE_NUMBER} range")
        if line_num <= prev_line_num:
            raise ValueError(
                f"BASIC line numbers must be strictly increasing: {line_num} after {prev_line_num}"
            )
        prev_line_num = line_num

        rest = stripped[idx:]
        if rest.startswith(" "):
            rest = rest[1:]

        crunched = _crunch_line_body(rest)
        line_bytes_len = 2 + 2 + len(crunched) + 1
        next_addr = addr + line_bytes_len
        if next_addr >= 0xFFFF:
            raise ValueError("BASIC program exceeds 64KB address space")

        prg.extend(struct.pack("<HH", next_addr, line_num))
        prg.extend(crunched)
        prg.append(0x00)
        addr = next_addr

    prg.extend(b"\x00\x00")
    return bytes(prg)


def verify_prg_links(prg_bytes: bytes | bytearray | memoryview) -> bool:
    """Validate .PRG load address, linked-list next pointers, EOL $00, and $00 $00 EOP marker."""
    buf = bytes(prg_bytes)
    if len(buf) < 4:
        return False

    (start_addr,) = struct.unpack_from("<H", buf, 0)
    offset = 2
    addr = start_addr
    prev_line_num = -1

    while True:
        if offset + 2 > len(buf):
            return False
        (next_addr,) = struct.unpack_from("<H", buf, offset)
        if next_addr == 0:
            return offset + 2 == len(buf)

        if next_addr <= addr:
            return False
        delta = next_addr - addr
        next_offset = offset + delta
        if delta < 5 or next_offset + 2 > len(buf):
            return False

        (line_num,) = struct.unpack_from("<H", buf, offset + 2)
        if line_num > MAX_LINE_NUMBER or line_num <= prev_line_num:
            return False
        prev_line_num = line_num

        if buf[next_offset - 1] != 0x00:
            return False
        if b"\x00" in buf[offset + 4 : next_offset - 1]:
            return False

        offset = next_offset
        addr = next_addr


def detokenize_basic(prg_bytes: bytes | bytearray | memoryview) -> str:
    """Detokenize a C64 BASIC V2 .PRG binary after verifying link-pointer integrity."""
    buf = bytes(prg_bytes)
    if not verify_prg_links(buf):
        raise ValueError("invalid C64 BASIC V2 .PRG link pointers or structure")

    (start_addr,) = struct.unpack_from("<H", buf, 0)
    offset = 2
    addr = start_addr
    lines: list[str] = []

    while True:
        (next_addr,) = struct.unpack_from("<H", buf, offset)
        if next_addr == 0:
            break

        next_offset = offset + (next_addr - addr)
        (line_num,) = struct.unpack_from("<H", buf, offset + 2)
        body_bytes = buf[offset + 4 : next_offset - 1]

        out: list[str] = []
        in_quotes = False
        in_rem = False
        in_data = False
        for b in body_bytes:
            if in_rem:
                out.append(chr(b))
            elif b == 0x22:
                in_quotes = not in_quotes
                out.append('"')
            elif in_quotes:
                out.append(chr(b))
            elif in_data:
                if b == 0x3A:
                    in_data = False
                out.append(chr(b))
            elif b >= 0x80:
                kw = BASIC_V2_TOKENS.get(b)
                if kw is None:
                    raise ValueError(f"unknown BASIC V2 token byte 0x{b:02X} on line {line_num}")
                out.append(kw)
                if b == _TOKEN_REM:
                    in_rem = True
                elif b == _TOKEN_DATA:
                    in_data = True
            else:
                out.append(chr(b))

        lines.append(f"{line_num} {''.join(out)}")
        offset = next_offset
        addr = next_addr

    return "\n".join(lines) + ("\n" if lines else "")
