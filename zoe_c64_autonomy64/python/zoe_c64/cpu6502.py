"""Pure-Python MOS 6502/6510 two-pass assembler and cycle-accurate CPU emulator.

Framed strictly for non-clinical computational research, archival, and educational instrumentation.
"""

from __future__ import annotations

import re
from typing import Callable

FLAG_C = 0x01
FLAG_Z = 0x02
FLAG_I = 0x04
FLAG_D = 0x08
FLAG_B = 0x10
FLAG_U = 0x20
FLAG_V = 0x40
FLAG_N = 0x80

# Official NMOS 6502 opcode encodings: mnemonic -> {mode: opcode}
# Modes: imp, acc, imm, zp, zpx, zpy, abs, abx, aby, ind, indx, indy, rel
ASM_OPCODES: dict[str, dict[str, int]] = {
    "ADC": {"imm": 0x69, "zp": 0x65, "zpx": 0x75, "abs": 0x6D, "abx": 0x7D, "aby": 0x79, "indx": 0x61, "indy": 0x71},
    "AND": {"imm": 0x29, "zp": 0x25, "zpx": 0x35, "abs": 0x2D, "abx": 0x3D, "aby": 0x39, "indx": 0x21, "indy": 0x31},
    "ASL": {"acc": 0x0A, "imp": 0x0A, "zp": 0x06, "zpx": 0x16, "abs": 0x0E, "abx": 0x1E},
    "BCC": {"rel": 0x90},
    "BCS": {"rel": 0xB0},
    "BEQ": {"rel": 0xF0},
    "BIT": {"zp": 0x24, "abs": 0x2C},
    "BMI": {"rel": 0x30},
    "BNE": {"rel": 0xD0},
    "BPL": {"rel": 0x10},
    "BRK": {"imp": 0x00},
    "BVC": {"rel": 0x50},
    "BVS": {"rel": 0x70},
    "CLC": {"imp": 0x18},
    "CLD": {"imp": 0xD8},
    "CLI": {"imp": 0x58},
    "CLV": {"imp": 0xB8},
    "CMP": {"imm": 0xC9, "zp": 0xC5, "zpx": 0xD5, "abs": 0xCD, "abx": 0xDD, "aby": 0xD9, "indx": 0xC1, "indy": 0xD1},
    "CPX": {"imm": 0xE0, "zp": 0xE4, "abs": 0xEC},
    "CPY": {"imm": 0xC0, "zp": 0xC4, "abs": 0xCC},
    "DEC": {"zp": 0xC6, "zpx": 0xD6, "abs": 0xCE, "abx": 0xDE},
    "DEX": {"imp": 0xCA},
    "DEY": {"imp": 0x88},
    "EOR": {"imm": 0x49, "zp": 0x45, "zpx": 0x55, "abs": 0x4D, "abx": 0x5D, "aby": 0x59, "indx": 0x41, "indy": 0x51},
    "INC": {"zp": 0xE6, "zpx": 0xF6, "abs": 0xEE, "abx": 0xFE},
    "INX": {"imp": 0xE8},
    "INY": {"imp": 0xC8},
    "JMP": {"abs": 0x4C, "ind": 0x6C},
    "JSR": {"abs": 0x20},
    "LDA": {"imm": 0xA9, "zp": 0xA5, "zpx": 0xB5, "abs": 0xAD, "abx": 0xBD, "aby": 0xB9, "indx": 0xA1, "indy": 0xB1},
    "LDX": {"imm": 0xA2, "zp": 0xA6, "zpy": 0xB6, "abs": 0xAE, "aby": 0xBE},
    "LDY": {"imm": 0xA0, "zp": 0xA4, "zpx": 0xB4, "abs": 0xAC, "abx": 0xBC},
    "LSR": {"acc": 0x4A, "imp": 0x4A, "zp": 0x46, "zpx": 0x56, "abs": 0x4E, "abx": 0x5E},
    "NOP": {"imp": 0xEA},
    "ORA": {"imm": 0x09, "zp": 0x05, "zpx": 0x15, "abs": 0x0D, "abx": 0x1D, "aby": 0x19, "indx": 0x01, "indy": 0x11},
    "PHA": {"imp": 0x48},
    "PHP": {"imp": 0x08},
    "PLA": {"imp": 0x68},
    "PLP": {"imp": 0x28},
    "ROL": {"acc": 0x2A, "imp": 0x2A, "zp": 0x26, "zpx": 0x36, "abs": 0x2E, "abx": 0x3E},
    "ROR": {"acc": 0x6A, "imp": 0x6A, "zp": 0x66, "zpx": 0x76, "abs": 0x6E, "abx": 0x7E},
    "RTI": {"imp": 0x40},
    "RTS": {"imp": 0x60},
    "SBC": {"imm": 0xE9, "zp": 0xE5, "zpx": 0xF5, "abs": 0xED, "abx": 0xFD, "aby": 0xF9, "indx": 0xE1, "indy": 0xF1},
    "SEC": {"imp": 0x38},
    "SED": {"imp": 0xF8},
    "SEI": {"imp": 0x78},
    "STA": {"zp": 0x85, "zpx": 0x95, "abs": 0x8D, "abx": 0x9D, "aby": 0x99, "indx": 0x81, "indy": 0x91},
    "STX": {"zp": 0x86, "zpy": 0x96, "abs": 0x8E},
    "STY": {"zp": 0x84, "zpx": 0x94, "abs": 0x8C},
    "TAX": {"imp": 0xAA},
    "TAY": {"imp": 0xA8},
    "TSX": {"imp": 0xBA},
    "TXA": {"imp": 0x8A},
    "TXS": {"imp": 0x9A},
    "TYA": {"imp": 0x98},
}

MODE_SIZES: dict[str, int] = {
    "imp": 1,
    "acc": 1,
    "imm": 2,
    "zp": 2,
    "zpx": 2,
    "zpy": 2,
    "indx": 2,
    "indy": 2,
    "rel": 2,
    "abs": 3,
    "abx": 3,
    "aby": 3,
    "ind": 3,
}


def _strip_comment(line: str) -> str:
    in_sq = False
    in_dq = False
    for idx, ch in enumerate(line):
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
        elif ch == ";" and not in_sq and not in_dq:
            return line[:idx]
    return line


def _split_csv_args(text: str) -> list[str]:
    args: list[str] = []
    cur: list[str] = []
    in_sq = False
    in_dq = False
    for ch in text:
        if ch == "'" and not in_dq:
            in_sq = not in_sq
            cur.append(ch)
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
            cur.append(ch)
        elif ch == "," and not in_sq and not in_dq:
            args.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    tail = "".join(cur).strip()
    if tail:
        args.append(tail)
    return args


def _eval_expr(expr: str, symbols: dict[str, int], pc: int) -> int:
    s = expr.strip()
    if not s:
        raise ValueError("empty expression")

    unary_lo = False
    unary_hi = False
    if s.startswith("<"):
        unary_lo = True
        s = s[1:].strip()
    elif s.startswith(">"):
        unary_hi = True
        s = s[1:].strip()

    # Tokenize arithmetic sum/diff outside quotes
    tokens: list[tuple[str, str]] = []
    i = 0
    n = len(s)
    sign = "+"
    while i < n:
        while i < n and s[i].isspace():
            i += 1
        if i >= n:
            break
        if s[i] in "+-" and not tokens:
            sign = s[i]
            i += 1
            continue
        if s[i] == "'":
            if i + 2 >= n or s[i + 2] != "'":
                raise ValueError(f"invalid char literal in expression: {expr!r}")
            tokens.append((sign, str(ord(s[i + 1]))))
            i += 3
        else:
            start = i
            while i < n and s[i] not in "+- \t":
                i += 1
            tokens.append((sign, s[start:i]))
        while i < n and s[i].isspace():
            i += 1
        if i < n:
            if s[i] in "+-":
                sign = s[i]
                i += 1
            else:
                raise ValueError(f"unexpected operator in expression: {expr!r}")

    if not tokens:
        raise ValueError(f"empty expression: {expr!r}")

    total = 0
    for op, term in tokens:
        if term == "*":
            val = pc
        elif term.startswith("$"):
            val = int(term[1:], 16)
        elif term.startswith("0x") or term.startswith("0X"):
            val = int(term[2:], 16)
        elif term.startswith("%"):
            val = int(term[1:], 2)
        elif term.isdigit():
            val = int(term, 10)
        elif term in symbols:
            val = symbols[term]
        else:
            raise KeyError(term)
        total = total + val if op == "+" else total - val

    if unary_lo:
        return total & 0xFF
    if unary_hi:
        return (total >> 8) & 0xFF
    return total


def _parse_operand(mnemonic: str, operand: str) -> tuple[str, str]:
    """Return (mode_hint, expr_str) where mode_hint is resolved before zp/abs disambiguation."""
    op = operand.strip()
    modes = ASM_OPCODES[mnemonic]

    if not op:
        if "imp" in modes:
            return ("imp", "")
        raise ValueError(f"{mnemonic} requires an operand")

    if op.upper() == "A" and "acc" in modes:
        return ("acc", "")

    if op.startswith("#"):
        return ("imm", op[1:].strip())

    if "rel" in modes:
        return ("rel", op)

    m_indx = re.match(r"^\((.+),\s*[Xx]\)$", op)
    if m_indx:
        return ("indx", m_indx.group(1).strip())

    m_indy = re.match(r"^\((.+)\),\s*[Yy]$", op)
    if m_indy:
        return ("indy", m_indy.group(1).strip())

    m_ind = re.match(r"^\((.+)\)$", op)
    if m_ind and "ind" in modes:
        return ("ind", m_ind.group(1).strip())

    m_x = re.match(r"^(.+),\s*[Xx]$", op)
    if m_x:
        return ("_x", m_x.group(1).strip())

    m_y = re.match(r"^(.+),\s*[Yy]$", op)
    if m_y:
        return ("_y", m_y.group(1).strip())

    return ("_plain", op)


def _resolve_mode(
    mnemonic: str,
    mode_hint: str,
    expr: str,
    symbols: dict[str, int],
    pc: int,
    allow_unresolved: bool,
) -> tuple[str, int | None]:
    modes = ASM_OPCODES[mnemonic]

    if mode_hint in ("imp", "acc"):
        return (mode_hint, None)

    val: int | None
    try:
        val = _eval_expr(expr, symbols, pc)
    except KeyError:
        if not allow_unresolved:
            raise
        val = None

    if mode_hint in ("imm", "rel", "indx", "indy", "ind"):
        if mode_hint not in modes:
            raise ValueError(f"{mnemonic} does not support addressing mode {mode_hint}")
        return (mode_hint, val)

    if mode_hint == "_x":
        if "zpx" in modes and (val is not None and 0 <= val <= 0xFF):
            return ("zpx", val)
        if "abx" in modes:
            return ("abx", val)
        if "zpx" in modes:
            return ("zpx", val)
        raise ValueError(f"{mnemonic} does not support ,X addressing")

    if mode_hint == "_y":
        if "zpy" in modes and (val is not None and 0 <= val <= 0xFF):
            return ("zpy", val)
        if "aby" in modes:
            return ("aby", val)
        if "zpy" in modes:
            return ("zpy", val)
        raise ValueError(f"{mnemonic} does not support ,Y addressing")

    # _plain
    if "zp" in modes and (val is not None and 0 <= val <= 0xFF):
        return ("zp", val)
    if "abs" in modes:
        return ("abs", val)
    if "zp" in modes:
        return ("zp", val)
    raise ValueError(f"{mnemonic} does not support direct addressing")


def assemble_6502(asm_source: str) -> tuple[bytes, dict[str, int]]:
    """Two-pass MOS 6502 assembler returning (flat_binary_from_base_org, symbols)."""
    statements: list[tuple[int, str, str, str]] = []  # (line_no, kind, op_or_dir, arg)
    symbols: dict[str, int] = {}

    # Pre-scan statements and labels/equates structure
    for line_no, raw_line in enumerate(asm_source.splitlines(), start=1):
        clean = _strip_comment(raw_line).strip()
        if not clean:
            continue

        # Equate: NAME = EXPR
        if "=" in clean and not clean.startswith("."):
            lhs, rhs = clean.split("=", 1)
            sym = lhs.strip()
            if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", sym):
                raise ValueError(f"line {line_no}: invalid equate symbol {sym!r}")
            statements.append((line_no, "EQU", sym, rhs.strip()))
            continue

        # Leading label(s): foo:
        while ":" in clean:
            idx = clean.index(":")
            prefix = clean[:idx].strip()
            if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", prefix):
                statements.append((line_no, "LABEL", prefix, ""))
                clean = clean[idx + 1 :].strip()
            else:
                break

        if not clean:
            continue

        parts = clean.split(None, 1)
        head = parts[0]
        arg = parts[1].strip() if len(parts) > 1 else ""
        if head.startswith("."):
            statements.append((line_no, "DIR", head.lower(), arg))
        else:
            mnem = head.upper()
            if mnem not in ASM_OPCODES:
                raise ValueError(f"line {line_no}: unknown 6502 mnemonic {head!r}")
            statements.append((line_no, "INS", mnem, arg))

    # Pass 1: assign addresses and resolve symbols
    base_addr: int | None = None
    pc = 0xC000
    chosen_modes: dict[int, str] = {}

    for stmt_idx, (line_no, kind, head, arg) in enumerate(statements):
        if kind == "EQU":
            symbols[head] = _eval_expr(arg, symbols, pc)
        elif kind == "LABEL":
            symbols[head] = pc
        elif kind == "DIR":
            if head == ".org":
                target = _eval_expr(arg, symbols, pc)
                if base_addr is None:
                    base_addr = target
                elif target < pc:
                    raise ValueError(
                        f"line {line_no}: .org ${target:04X} moves backwards past ${pc:04X}"
                    )
                pc = target
            elif head in (".byte", ".db"):
                for item in _split_csv_args(arg):
                    if len(item) >= 2 and item[0] == '"' and item[-1] == '"':
                        pc += len(item) - 2
                    else:
                        pc += 1
            elif head in (".word", ".dw"):
                pc += 2 * len(_split_csv_args(arg))
            elif head in (".ascii", ".text"):
                s = arg.strip()
                if not (len(s) >= 2 and s[0] == '"' and s[-1] == '"'):
                    raise ValueError(f"line {line_no}: {head} expects quoted string, got {arg!r}")
                pc += len(s) - 2
            else:
                raise ValueError(f"line {line_no}: unsupported directive {head!r}")
        elif kind == "INS":
            if base_addr is None:
                base_addr = pc
            mode_hint, expr = _parse_operand(head, arg)
            mode, _ = _resolve_mode(head, mode_hint, expr, symbols, pc, allow_unresolved=True)
            chosen_modes[stmt_idx] = mode
            pc += MODE_SIZES[mode]

    if base_addr is None:
        return b"", symbols

    # Pass 2: emit flat binary with 0x00 gap padding relative to base_addr
    out = bytearray()
    pc = base_addr
    started = False

    for stmt_idx, (line_no, kind, head, arg) in enumerate(statements):
        if kind in ("EQU", "LABEL"):
            continue
        if kind == "DIR":
            if head == ".org":
                target = _eval_expr(arg, symbols, pc)
                if not started:
                    started = True
                    pc = target
                else:
                    if target > pc:
                        out.extend(b"\x00" * (target - pc))
                    pc = target
            elif head in (".byte", ".db"):
                started = True
                for item in _split_csv_args(arg):
                    if len(item) >= 2 and item[0] == '"' and item[-1] == '"':
                        raw = item[1:-1].encode("ascii")
                        out.extend(raw)
                        pc += len(raw)
                    else:
                        val = _eval_expr(item, symbols, pc)
                        out.append(val & 0xFF)
                        pc += 1
            elif head in (".word", ".dw"):
                started = True
                for item in _split_csv_args(arg):
                    val = _eval_expr(item, symbols, pc) & 0xFFFF
                    out.append(val & 0xFF)
                    out.append((val >> 8) & 0xFF)
                    pc += 2
            elif head in (".ascii", ".text"):
                started = True
                raw = arg.strip()[1:-1].encode("ascii")
                out.extend(raw)
                pc += len(raw)
        elif kind == "INS":
            started = True
            mode = chosen_modes[stmt_idx]
            opcode = ASM_OPCODES[head][mode]
            _, expr = _parse_operand(head, arg)
            out.append(opcode)
            if mode in ("imp", "acc"):
                pc += 1
            elif mode == "rel":
                target = _eval_expr(expr, symbols, pc)
                offset = target - (pc + 2)
                if offset < -128 or offset > 127:
                    raise ValueError(
                        f"line {line_no}: branch target {expr} out of range ({offset})"
                    )
                out.append(offset & 0xFF)
                pc += 2
            elif MODE_SIZES[mode] == 2:
                val = _eval_expr(expr, symbols, pc)
                if mode in ("zp", "zpx", "zpy", "indx", "indy") and (val < 0 or val > 0xFF):
                    raise ValueError(
                        f"line {line_no}: zero-page operand {expr} = ${val:X} out of $00..$FF"
                    )
                out.append(val & 0xFF)
                pc += 2
            else:
                val = _eval_expr(expr, symbols, pc) & 0xFFFF
                out.append(val & 0xFF)
                out.append((val >> 8) & 0xFF)
                pc += 3

    return bytes(out), symbols


class CPU6502:
    """Cycle-tracking NMOS 6502 CPU emulator with 64KB RAM."""

    def __init__(self) -> None:
        self.ram = bytearray(65536)
        self.A = 0
        self.X = 0
        self.Y = 0
        self.SP = 0xFF
        self.PC = 0x0000
        self.P = FLAG_U | FLAG_I
        self.cycles = 0

    @property
    def a(self) -> int:
        return self.A

    @property
    def x(self) -> int:
        return self.X

    @property
    def y(self) -> int:
        return self.Y

    @property
    def sp(self) -> int:
        return self.SP

    @property
    def pc(self) -> int:
        return self.PC

    @property
    def p(self) -> int:
        return self.P

    def reset(self, pc: int = 0x0000) -> None:
        self.A = 0
        self.X = 0
        self.Y = 0
        self.SP = 0xFF
        self.PC = pc & 0xFFFF
        self.P = FLAG_U | FLAG_I
        self.cycles = 0

    def load_bytes(self, addr: int, data: bytes | bytearray | memoryview) -> None:
        raw = bytes(data)
        start = addr & 0xFFFF
        end = start + len(raw)
        if end > 65536:
            raise ValueError(f"load_bytes overflows 64KB RAM: ${start:04X} + {len(raw)}")
        self.ram[start:end] = raw

    def read_byte(self, addr: int) -> int:
        return self.ram[addr & 0xFFFF]

    def write_byte(self, addr: int, val: int) -> None:
        self.ram[addr & 0xFFFF] = val & 0xFF

    def read_word(self, addr: int) -> int:
        lo = self.ram[addr & 0xFFFF]
        hi = self.ram[(addr + 1) & 0xFFFF]
        return lo | (hi << 8)

    def write_word(self, addr: int, val: int) -> None:
        self.ram[addr & 0xFFFF] = val & 0xFF
        self.ram[(addr + 1) & 0xFFFF] = (val >> 8) & 0xFF

    def _set_flag(self, mask: int, cond: bool) -> None:
        if cond:
            self.P |= mask
        else:
            self.P &= ~mask

    def _set_nz(self, val: int) -> int:
        v = val & 0xFF
        self._set_flag(FLAG_Z, v == 0)
        self._set_flag(FLAG_N, (v & 0x80) != 0)
        return v

    def _push(self, val: int) -> None:
        self.ram[0x0100 + self.SP] = val & 0xFF
        self.SP = (self.SP - 1) & 0xFF

    def _pop(self) -> int:
        self.SP = (self.SP + 1) & 0xFF
        return self.ram[0x0100 + self.SP]

    def _fetch_byte(self) -> int:
        b = self.ram[self.PC]
        self.PC = (self.PC + 1) & 0xFFFF
        return b

    def _fetch_word(self) -> int:
        lo = self._fetch_byte()
        hi = self._fetch_byte()
        return lo | (hi << 8)

    def _addr_zp(self) -> int:
        return self._fetch_byte()

    def _addr_zpx(self) -> int:
        return (self._fetch_byte() + self.X) & 0xFF

    def _addr_zpy(self) -> int:
        return (self._fetch_byte() + self.Y) & 0xFF

    def _addr_abs(self) -> int:
        return self._fetch_word()

    def _addr_abx(self) -> tuple[int, bool]:
        base = self._fetch_word()
        addr = (base + self.X) & 0xFFFF
        return addr, ((base & 0xFF00) != (addr & 0xFF00))

    def _addr_aby(self) -> tuple[int, bool]:
        base = self._fetch_word()
        addr = (base + self.Y) & 0xFFFF
        return addr, ((base & 0xFF00) != (addr & 0xFF00))

    def _addr_indx(self) -> int:
        zp = (self._fetch_byte() + self.X) & 0xFF
        lo = self.ram[zp]
        hi = self.ram[(zp + 1) & 0xFF]
        return lo | (hi << 8)

    def _addr_indy(self) -> tuple[int, bool]:
        zp = self._fetch_byte()
        lo = self.ram[zp]
        hi = self.ram[(zp + 1) & 0xFF]
        base = lo | (hi << 8)
        addr = (base + self.Y) & 0xFFFF
        return addr, ((base & 0xFF00) != (addr & 0xFF00))

    def _adc(self, operand: int) -> None:
        c = 1 if (self.P & FLAG_C) else 0
        if self.P & FLAG_D:
            lo = (self.A & 0x0F) + (operand & 0x0F) + c
            if lo > 9:
                lo += 6
            hi = (self.A >> 4) + (operand >> 4) + (1 if lo > 0x0F else 0)
            binary_sum = self.A + operand + c
            self._set_flag(FLAG_Z, (binary_sum & 0xFF) == 0)
            self._set_flag(FLAG_N, (hi & 0x08) != 0)
            self._set_flag(
                FLAG_V,
                (((self.A ^ binary_sum) & (operand ^ binary_sum) & 0x80) != 0),
            )
            if hi > 9:
                hi += 6
            self._set_flag(FLAG_C, hi > 0x0F)
            self.A = ((hi & 0x0F) << 4) | (lo & 0x0F)
        else:
            total = self.A + operand + c
            self._set_flag(FLAG_C, total > 0xFF)
            res = total & 0xFF
            self._set_flag(FLAG_V, (((self.A ^ res) & (operand ^ res) & 0x80) != 0))
            self.A = self._set_nz(res)

    def _sbc(self, operand: int) -> None:
        c = 1 if (self.P & FLAG_C) else 0
        if self.P & FLAG_D:
            lo = (self.A & 0x0F) - (operand & 0x0F) - (1 - c)
            borrow = 0
            if lo < 0:
                lo = ((lo - 6) & 0x0F)
                borrow = 1
            hi = (self.A >> 4) - (operand >> 4) - borrow
            diff = self.A - operand - (1 - c)
            self._set_flag(FLAG_C, diff >= 0)
            self._set_flag(FLAG_Z, (diff & 0xFF) == 0)
            self._set_flag(FLAG_N, (diff & 0x80) != 0)
            self._set_flag(FLAG_V, (((self.A ^ operand) & (self.A ^ diff) & 0x80) != 0))
            if hi < 0:
                hi = (hi - 6) & 0x0F
            self.A = ((hi & 0x0F) << 4) | (lo & 0x0F)
        else:
            inv = operand ^ 0xFF
            total = self.A + inv + c
            self._set_flag(FLAG_C, total > 0xFF)
            res = total & 0xFF
            self._set_flag(FLAG_V, (((self.A ^ res) & (inv ^ res) & 0x80) != 0))
            self.A = self._set_nz(res)

    def _cmp(self, reg: int, operand: int) -> None:
        diff = reg - operand
        self._set_flag(FLAG_C, reg >= operand)
        self._set_nz(diff)

    def _branch(self, cond: bool) -> int:
        offset = self._fetch_byte()
        if offset >= 0x80:
            offset -= 0x100
        if not cond:
            return 2
        old_pc = self.PC
        self.PC = (self.PC + offset) & 0xFFFF
        return 4 if (old_pc & 0xFF00) != (self.PC & 0xFF00) else 3

    def step(self) -> int:
        """Execute a single MOS 6502 instruction and return cycles consumed."""
        op = self._fetch_byte()
        cyc = 2

        # Load / Store / Transfer
        if op == 0xA9:  # LDA #
            self.A = self._set_nz(self._fetch_byte())
            cyc = 2
        elif op == 0xA5:  # LDA zp
            self.A = self._set_nz(self.ram[self._addr_zp()])
            cyc = 3
        elif op == 0xB5:  # LDA zpx
            self.A = self._set_nz(self.ram[self._addr_zpx()])
            cyc = 4
        elif op == 0xAD:  # LDA abs
            self.A = self._set_nz(self.ram[self._addr_abs()])
            cyc = 4
        elif op == 0xBD:  # LDA abx
            addr, cross = self._addr_abx()
            self.A = self._set_nz(self.ram[addr])
            cyc = 5 if cross else 4
        elif op == 0xB9:  # LDA aby
            addr, cross = self._addr_aby()
            self.A = self._set_nz(self.ram[addr])
            cyc = 5 if cross else 4
        elif op == 0xA1:  # LDA (zp,X)
            self.A = self._set_nz(self.ram[self._addr_indx()])
            cyc = 6
        elif op == 0xB1:  # LDA (zp),Y
            addr, cross = self._addr_indy()
            self.A = self._set_nz(self.ram[addr])
            cyc = 6 if cross else 5

        elif op == 0xA2:  # LDX #
            self.X = self._set_nz(self._fetch_byte())
            cyc = 2
        elif op == 0xA6:  # LDX zp
            self.X = self._set_nz(self.ram[self._addr_zp()])
            cyc = 3
        elif op == 0xB6:  # LDX zpy
            self.X = self._set_nz(self.ram[self._addr_zpy()])
            cyc = 4
        elif op == 0xAE:  # LDX abs
            self.X = self._set_nz(self.ram[self._addr_abs()])
            cyc = 4
        elif op == 0xBE:  # LDX aby
            addr, cross = self._addr_aby()
            self.X = self._set_nz(self.ram[addr])
            cyc = 5 if cross else 4

        elif op == 0xA0:  # LDY #
            self.Y = self._set_nz(self._fetch_byte())
            cyc = 2
        elif op == 0xA4:  # LDY zp
            self.Y = self._set_nz(self.ram[self._addr_zp()])
            cyc = 3
        elif op == 0xB4:  # LDY zpx
            self.Y = self._set_nz(self.ram[self._addr_zpx()])
            cyc = 4
        elif op == 0xAC:  # LDY abs
            self.Y = self._set_nz(self.ram[self._addr_abs()])
            cyc = 4
        elif op == 0xBC:  # LDY abx
            addr, cross = self._addr_abx()
            self.Y = self._set_nz(self.ram[addr])
            cyc = 5 if cross else 4

        elif op == 0x85:  # STA zp
            self.ram[self._addr_zp()] = self.A
            cyc = 3
        elif op == 0x95:  # STA zpx
            self.ram[self._addr_zpx()] = self.A
            cyc = 4
        elif op == 0x8D:  # STA abs
            self.ram[self._addr_abs()] = self.A
            cyc = 4
        elif op == 0x9D:  # STA abx
            addr, _ = self._addr_abx()
            self.ram[addr] = self.A
            cyc = 5
        elif op == 0x99:  # STA aby
            addr, _ = self._addr_aby()
            self.ram[addr] = self.A
            cyc = 5
        elif op == 0x81:  # STA (zp,X)
            self.ram[self._addr_indx()] = self.A
            cyc = 6
        elif op == 0x91:  # STA (zp),Y
            addr, _ = self._addr_indy()
            self.ram[addr] = self.A
            cyc = 6

        elif op == 0x86:  # STX zp
            self.ram[self._addr_zp()] = self.X
            cyc = 3
        elif op == 0x96:  # STX zpy
            self.ram[self._addr_zpy()] = self.X
            cyc = 4
        elif op == 0x8E:  # STX abs
            self.ram[self._addr_abs()] = self.X
            cyc = 4

        elif op == 0x84:  # STY zp
            self.ram[self._addr_zp()] = self.Y
            cyc = 3
        elif op == 0x94:  # STY zpx
            self.ram[self._addr_zpx()] = self.Y
            cyc = 4
        elif op == 0x8C:  # STY abs
            self.ram[self._addr_abs()] = self.Y
            cyc = 4

        elif op == 0xAA:  # TAX
            self.X = self._set_nz(self.A)
            cyc = 2
        elif op == 0x8A:  # TXA
            self.A = self._set_nz(self.X)
            cyc = 2
        elif op == 0xA8:  # TAY
            self.Y = self._set_nz(self.A)
            cyc = 2
        elif op == 0x98:  # TYA
            self.A = self._set_nz(self.Y)
            cyc = 2
        elif op == 0xBA:  # TSX
            self.X = self._set_nz(self.SP)
            cyc = 2
        elif op == 0x9A:  # TXS
            self.SP = self.X
            cyc = 2

        # Stack
        elif op == 0x48:  # PHA
            self._push(self.A)
            cyc = 3
        elif op == 0x68:  # PLA
            self.A = self._set_nz(self._pop())
            cyc = 4
        elif op == 0x08:  # PHP
            self._push(self.P | FLAG_B | FLAG_U)
            cyc = 3
        elif op == 0x28:  # PLP
            self.P = (self._pop() & ~FLAG_B) | FLAG_U
            cyc = 4

        # Logical AND / ORA / EOR / BIT
        elif op == 0x29:
            self.A = self._set_nz(self.A & self._fetch_byte())
            cyc = 2
        elif op == 0x25:
            self.A = self._set_nz(self.A & self.ram[self._addr_zp()])
            cyc = 3
        elif op == 0x35:
            self.A = self._set_nz(self.A & self.ram[self._addr_zpx()])
            cyc = 4
        elif op == 0x2D:
            self.A = self._set_nz(self.A & self.ram[self._addr_abs()])
            cyc = 4
        elif op == 0x3D:
            addr, cross = self._addr_abx()
            self.A = self._set_nz(self.A & self.ram[addr])
            cyc = 5 if cross else 4
        elif op == 0x39:
            addr, cross = self._addr_aby()
            self.A = self._set_nz(self.A & self.ram[addr])
            cyc = 5 if cross else 4
        elif op == 0x21:
            self.A = self._set_nz(self.A & self.ram[self._addr_indx()])
            cyc = 6
        elif op == 0x31:
            addr, cross = self._addr_indy()
            self.A = self._set_nz(self.A & self.ram[addr])
            cyc = 6 if cross else 5

        elif op == 0x09:
            self.A = self._set_nz(self.A | self._fetch_byte())
            cyc = 2
        elif op == 0x05:
            self.A = self._set_nz(self.A | self.ram[self._addr_zp()])
            cyc = 3
        elif op == 0x15:
            self.A = self._set_nz(self.A | self.ram[self._addr_zpx()])
            cyc = 4
        elif op == 0x0D:
            self.A = self._set_nz(self.A | self.ram[self._addr_abs()])
            cyc = 4
        elif op == 0x1D:
            addr, cross = self._addr_abx()
            self.A = self._set_nz(self.A | self.ram[addr])
            cyc = 5 if cross else 4
        elif op == 0x19:
            addr, cross = self._addr_aby()
            self.A = self._set_nz(self.A | self.ram[addr])
            cyc = 5 if cross else 4
        elif op == 0x01:
            self.A = self._set_nz(self.A | self.ram[self._addr_indx()])
            cyc = 6
        elif op == 0x11:
            addr, cross = self._addr_indy()
            self.A = self._set_nz(self.A | self.ram[addr])
            cyc = 6 if cross else 5

        elif op == 0x49:
            self.A = self._set_nz(self.A ^ self._fetch_byte())
            cyc = 2
        elif op == 0x45:
            self.A = self._set_nz(self.A ^ self.ram[self._addr_zp()])
            cyc = 3
        elif op == 0x55:
            self.A = self._set_nz(self.A ^ self.ram[self._addr_zpx()])
            cyc = 4
        elif op == 0x4D:
            self.A = self._set_nz(self.A ^ self.ram[self._addr_abs()])
            cyc = 4
        elif op == 0x5D:
            addr, cross = self._addr_abx()
            self.A = self._set_nz(self.A ^ self.ram[addr])
            cyc = 5 if cross else 4
        elif op == 0x59:
            addr, cross = self._addr_aby()
            self.A = self._set_nz(self.A ^ self.ram[addr])
            cyc = 5 if cross else 4
        elif op == 0x41:
            self.A = self._set_nz(self.A ^ self.ram[self._addr_indx()])
            cyc = 6
        elif op == 0x51:
            addr, cross = self._addr_indy()
            self.A = self._set_nz(self.A ^ self.ram[addr])
            cyc = 6 if cross else 5

        elif op == 0x24:  # BIT zp
            val = self.ram[self._addr_zp()]
            self._set_flag(FLAG_Z, (self.A & val) == 0)
            self._set_flag(FLAG_N, (val & 0x80) != 0)
            self._set_flag(FLAG_V, (val & 0x40) != 0)
            cyc = 3
        elif op == 0x2C:  # BIT abs
            val = self.ram[self._addr_abs()]
            self._set_flag(FLAG_Z, (self.A & val) == 0)
            self._set_flag(FLAG_N, (val & 0x80) != 0)
            self._set_flag(FLAG_V, (val & 0x40) != 0)
            cyc = 4

        # Arithmetic ADC / SBC / CMP / CPX / CPY
        elif op == 0x69:
            self._adc(self._fetch_byte())
            cyc = 2
        elif op == 0x65:
            self._adc(self.ram[self._addr_zp()])
            cyc = 3
        elif op == 0x75:
            self._adc(self.ram[self._addr_zpx()])
            cyc = 4
        elif op == 0x6D:
            self._adc(self.ram[self._addr_abs()])
            cyc = 4
        elif op == 0x7D:
            addr, cross = self._addr_abx()
            self._adc(self.ram[addr])
            cyc = 5 if cross else 4
        elif op == 0x79:
            addr, cross = self._addr_aby()
            self._adc(self.ram[addr])
            cyc = 5 if cross else 4
        elif op == 0x61:
            self._adc(self.ram[self._addr_indx()])
            cyc = 6
        elif op == 0x71:
            addr, cross = self._addr_indy()
            self._adc(self.ram[addr])
            cyc = 6 if cross else 5

        elif op == 0xE9:
            self._sbc(self._fetch_byte())
            cyc = 2
        elif op == 0xE5:
            self._sbc(self.ram[self._addr_zp()])
            cyc = 3
        elif op == 0xF5:
            self._sbc(self.ram[self._addr_zpx()])
            cyc = 4
        elif op == 0xED:
            self._sbc(self.ram[self._addr_abs()])
            cyc = 4
        elif op == 0xFD:
            addr, cross = self._addr_abx()
            self._sbc(self.ram[addr])
            cyc = 5 if cross else 4
        elif op == 0xF9:
            addr, cross = self._addr_aby()
            self._sbc(self.ram[addr])
            cyc = 5 if cross else 4
        elif op == 0xE1:
            self._sbc(self.ram[self._addr_indx()])
            cyc = 6
        elif op == 0xF1:
            addr, cross = self._addr_indy()
            self._sbc(self.ram[addr])
            cyc = 6 if cross else 5

        elif op == 0xC9:
            self._cmp(self.A, self._fetch_byte())
            cyc = 2
        elif op == 0xC5:
            self._cmp(self.A, self.ram[self._addr_zp()])
            cyc = 3
        elif op == 0xD5:
            self._cmp(self.A, self.ram[self._addr_zpx()])
            cyc = 4
        elif op == 0xCD:
            self._cmp(self.A, self.ram[self._addr_abs()])
            cyc = 4
        elif op == 0xDD:
            addr, cross = self._addr_abx()
            self._cmp(self.A, self.ram[addr])
            cyc = 5 if cross else 4
        elif op == 0xD9:
            addr, cross = self._addr_aby()
            self._cmp(self.A, self.ram[addr])
            cyc = 5 if cross else 4
        elif op == 0xC1:
            self._cmp(self.A, self.ram[self._addr_indx()])
            cyc = 6
        elif op == 0xD1:
            addr, cross = self._addr_indy()
            self._cmp(self.A, self.ram[addr])
            cyc = 6 if cross else 5

        elif op == 0xE0:
            self._cmp(self.X, self._fetch_byte())
            cyc = 2
        elif op == 0xE4:
            self._cmp(self.X, self.ram[self._addr_zp()])
            cyc = 3
        elif op == 0xEC:
            self._cmp(self.X, self.ram[self._addr_abs()])
            cyc = 4

        elif op == 0xC0:
            self._cmp(self.Y, self._fetch_byte())
            cyc = 2
        elif op == 0xC4:
            self._cmp(self.Y, self.ram[self._addr_zp()])
            cyc = 3
        elif op == 0xCC:
            self._cmp(self.Y, self.ram[self._addr_abs()])
            cyc = 4

        # Inc / Dec
        elif op == 0xE6:
            addr = self._addr_zp()
            self.ram[addr] = self._set_nz(self.ram[addr] + 1)
            cyc = 5
        elif op == 0xF6:
            addr = self._addr_zpx()
            self.ram[addr] = self._set_nz(self.ram[addr] + 1)
            cyc = 6
        elif op == 0xEE:
            addr = self._addr_abs()
            self.ram[addr] = self._set_nz(self.ram[addr] + 1)
            cyc = 6
        elif op == 0xFE:
            addr, _ = self._addr_abx()
            self.ram[addr] = self._set_nz(self.ram[addr] + 1)
            cyc = 7

        elif op == 0xC6:
            addr = self._addr_zp()
            self.ram[addr] = self._set_nz(self.ram[addr] - 1)
            cyc = 5
        elif op == 0xD6:
            addr = self._addr_zpx()
            self.ram[addr] = self._set_nz(self.ram[addr] - 1)
            cyc = 6
        elif op == 0xCE:
            addr = self._addr_abs()
            self.ram[addr] = self._set_nz(self.ram[addr] - 1)
            cyc = 6
        elif op == 0xDE:
            addr, _ = self._addr_abx()
            self.ram[addr] = self._set_nz(self.ram[addr] - 1)
            cyc = 7

        elif op == 0xE8:
            self.X = self._set_nz(self.X + 1)
            cyc = 2
        elif op == 0xCA:
            self.X = self._set_nz(self.X - 1)
            cyc = 2
        elif op == 0xC8:
            self.Y = self._set_nz(self.Y + 1)
            cyc = 2
        elif op == 0x88:
            self.Y = self._set_nz(self.Y - 1)
            cyc = 2

        # Shifts / Rotates
        elif op == 0x0A:
            self._set_flag(FLAG_C, (self.A & 0x80) != 0)
            self.A = self._set_nz(self.A << 1)
            cyc = 2
        elif op in (0x06, 0x16, 0x0E, 0x1E):
            addr = (
                self._addr_zp()
                if op == 0x06
                else self._addr_zpx()
                if op == 0x16
                else self._addr_abs()
                if op == 0x0E
                else self._addr_abx()[0]
            )
            val = self.ram[addr]
            self._set_flag(FLAG_C, (val & 0x80) != 0)
            self.ram[addr] = self._set_nz(val << 1)
            cyc = 5 if op == 0x06 else 7 if op == 0x1E else 6

        elif op == 0x4A:
            self._set_flag(FLAG_C, (self.A & 0x01) != 0)
            self.A = self._set_nz(self.A >> 1)
            cyc = 2
        elif op in (0x46, 0x56, 0x4E, 0x5E):
            addr = (
                self._addr_zp()
                if op == 0x46
                else self._addr_zpx()
                if op == 0x56
                else self._addr_abs()
                if op == 0x4E
                else self._addr_abx()[0]
            )
            val = self.ram[addr]
            self._set_flag(FLAG_C, (val & 0x01) != 0)
            self.ram[addr] = self._set_nz(val >> 1)
            cyc = 5 if op == 0x46 else 7 if op == 0x5E else 6

        elif op == 0x2A:
            c_in = 1 if (self.P & FLAG_C) else 0
            self._set_flag(FLAG_C, (self.A & 0x80) != 0)
            self.A = self._set_nz((self.A << 1) | c_in)
            cyc = 2
        elif op in (0x26, 0x36, 0x2E, 0x3E):
            addr = (
                self._addr_zp()
                if op == 0x26
                else self._addr_zpx()
                if op == 0x36
                else self._addr_abs()
                if op == 0x2E
                else self._addr_abx()[0]
            )
            val = self.ram[addr]
            c_in = 1 if (self.P & FLAG_C) else 0
            self._set_flag(FLAG_C, (val & 0x80) != 0)
            self.ram[addr] = self._set_nz((val << 1) | c_in)
            cyc = 5 if op == 0x26 else 7 if op == 0x3E else 6

        elif op == 0x6A:
            c_in = 0x80 if (self.P & FLAG_C) else 0
            self._set_flag(FLAG_C, (self.A & 0x01) != 0)
            self.A = self._set_nz((self.A >> 1) | c_in)
            cyc = 2
        elif op in (0x66, 0x76, 0x6E, 0x7E):
            addr = (
                self._addr_zp()
                if op == 0x66
                else self._addr_zpx()
                if op == 0x76
                else self._addr_abs()
                if op == 0x6E
                else self._addr_abx()[0]
            )
            val = self.ram[addr]
            c_in = 0x80 if (self.P & FLAG_C) else 0
            self._set_flag(FLAG_C, (val & 0x01) != 0)
            self.ram[addr] = self._set_nz((val >> 1) | c_in)
            cyc = 5 if op == 0x66 else 7 if op == 0x7E else 6

        # Branches
        elif op == 0x10:  # BPL
            cyc = self._branch((self.P & FLAG_N) == 0)
        elif op == 0x30:  # BMI
            cyc = self._branch((self.P & FLAG_N) != 0)
        elif op == 0x50:  # BVC
            cyc = self._branch((self.P & FLAG_V) == 0)
        elif op == 0x70:  # BVS
            cyc = self._branch((self.P & FLAG_V) != 0)
        elif op == 0x90:  # BCC
            cyc = self._branch((self.P & FLAG_C) == 0)
        elif op == 0xB0:  # BCS
            cyc = self._branch((self.P & FLAG_C) != 0)
        elif op == 0xD0:  # BNE
            cyc = self._branch((self.P & FLAG_Z) == 0)
        elif op == 0xF0:  # BEQ
            cyc = self._branch((self.P & FLAG_Z) != 0)

        # Jumps / Subroutines / Interrupts
        elif op == 0x4C:  # JMP abs
            self.PC = self._fetch_word()
            cyc = 3
        elif op == 0x6C:  # JMP (ind) with NMOS 6502 page-wrap quirk
            ptr = self._fetch_word()
            lo = self.ram[ptr]
            hi_addr = (ptr & 0xFF00) | ((ptr + 1) & 0x00FF)
            hi = self.ram[hi_addr]
            self.PC = lo | (hi << 8)
            cyc = 5
        elif op == 0x20:  # JSR abs
            target = self._fetch_word()
            ret = (self.PC - 1) & 0xFFFF
            self._push((ret >> 8) & 0xFF)
            self._push(ret & 0xFF)
            self.PC = target
            cyc = 6
        elif op == 0x60:  # RTS
            lo = self._pop()
            hi = self._pop()
            self.PC = ((lo | (hi << 8)) + 1) & 0xFFFF
            cyc = 6
        elif op == 0x40:  # RTI
            self.P = (self._pop() & ~FLAG_B) | FLAG_U
            lo = self._pop()
            hi = self._pop()
            self.PC = lo | (hi << 8)
            cyc = 6
        elif op == 0x00:  # BRK
            ret = (self.PC + 1) & 0xFFFF
            self._push((ret >> 8) & 0xFF)
            self._push(ret & 0xFF)
            self._push(self.P | FLAG_B | FLAG_U)
            self.P |= FLAG_I
            self.PC = self.read_word(0xFFFE)
            cyc = 7

        # Flags / NOP
        elif op == 0x18:  # CLC
            self.P &= ~FLAG_C
            cyc = 2
        elif op == 0x38:  # SEC
            self.P |= FLAG_C
            cyc = 2
        elif op == 0x58:  # CLI
            self.P &= ~FLAG_I
            cyc = 2
        elif op == 0x78:  # SEI
            self.P |= FLAG_I
            cyc = 2
        elif op == 0xB8:  # CLV
            self.P &= ~FLAG_V
            cyc = 2
        elif op == 0xD8:  # CLD
            self.P &= ~FLAG_D
            cyc = 2
        elif op == 0xF8:  # SED
            self.P |= FLAG_D
            cyc = 2
        elif op == 0xEA:  # NOP
            cyc = 2
        else:
            raise ValueError(f"illegal/unsupported 6502 opcode 0x{op:02X} at ${(self.PC - 1) & 0xFFFF:04X}")

        self.cycles += cyc
        return cyc

    def call(self, addr: int, max_cycles: int = 25_000_000) -> int:
        """Invoke a 6502 subroutine at addr with $FFFE sentinel return so RTS stops at $FFFF."""
        start_cycles = self.cycles
        self._push(0xFF)
        self._push(0xFE)
        self.PC = addr & 0xFFFF

        while self.PC != 0xFFFF:
            self.step()
            if (self.cycles - start_cycles) > max_cycles:
                raise RuntimeError(
                    f"6502 subroutine at ${addr:04X} exceeded max_cycles={max_cycles}"
                )

        return self.cycles - start_cycles
