# Zoe Swellmark Universal Autonomy Kernel - Commodore 64 BASIC V2 Client

## Overview
`micro_and_p8.bas` is an authentic numbered Commodore 64 BASIC V2 reference client for the **Zoe Swellmark Universal Autonomy Kernel**. It evaluates `.P8` binary files (`COMPACT2` 2-byte LE and `P8AF` 16-byte LE headers), parses `.LOG` micro-summary records (`PAT=...;SES=...;TYPE=...;N=...;M=...;G=...;VG=...;K=...`) with PII-key rejection, runs the canonical 10-value `.P8` and 21-point float `autonomy_kernel` checks (`20.0`, `21.0`), and renders 40-column PETSCII bar charts.

## C64 BASIC V2 Engineering Notes

### 1. I/O Status (`ST`) and Zero-Byte `GET#` Handling
- Commodore 64 BASIC V2 has no `EOF` keyword. Stream end-of-information (EOI) and device errors are detected exclusively through the built-in `ST` status variable (`IF (ST AND 64) <> 0` for EOI, `IF ST <> 0` / `IF (ST AND 191) <> 0` for premature end or read errors).
- When reading binary `.P8` payloads via `GET#2,A$`, a `0x00` byte produces an empty string `A$ = ""` without setting EOI. Calling `ASC("")` raises `?ILLEGAL QUANTITY ERROR`, so every byte read uses:
  `GET#2,A$:B=0:IF A$<>"" THEN B=ASC(A$)`

### 2. Variable Naming & Tokenizer Hygiene
- In CBM BASIC V2, only the **first two characters** of a variable name are significant (`SUM` and `SUX` collide!). Every variable in `micro_and_p8.bas` uses a unique 1- or 2-character prefix (`TH`, `CT`, `FR`, `GR`, `GC`, `GS`, `KU`, `KT`, `PF`, `TF`, `AC`, `AF`, `G2`, `U2`, `SP`, `MP`, etc.).
- Because the BASIC V2 PET tokenizer greedily matches reserved keyword substrings anywhere inside unquoted identifiers, no variable name contains any reserved keyword substring (`ST`, `TO`, `FOR`, `IF`, `OR`, `AND`, `ON`, `GO`, `FN`, `AT`, `AS`, `INT`, `LEN`, `VAL`, `ASC`, `MID`, `CHR`, `GET`, `NEW`, `RUN`, `END`, `DIM`, `LET`, `REM`, `NOT`, `ABS`, `SIN`, `COS`, `TAN`, `SQR`, `LOG`, `EXP`, `RND`, `POS`, `TAB`, `SPC`, `USR`, `PEK`, `POK`). `ST` is used solely as the read-only KERNAL status variable.

### 3. Memory & 40-Bit Microsoft Binary Format (MBF) Floating-Point
- Stock C64 BASIC V2 provides ~38,911 BASIC bytes free (`0x0801..0x9FFF`). Accumulators evaluate `.P8` bytes sequentially in constant memory without buffering the entire `.P8` payload in RAM.
- C64 BASIC V2 stores floating-point numbers in 40-bit Microsoft Binary Format (MBF: 1-byte exponent, 32-bit mantissa) rather than 64-bit IEEE-754. Accordingly:
  - `.P8` sample counts (`CT(0..2)`, `GC(0..10)`) and byte sum (`SP`) are integer-exact (within 24-bit exact integer range).
  - BASIC float fractions (`MP`, `FR`, `AF`, `KU`, `KT`) match IEEE-754 reference values within MBF tolerance (`<= 1e-6`).
- Default thresholds `[128, 179, 217]`, 11-point grid `[0, 26, 51, 77, 102, 128, 153, 179, 204, 230, 255]`, and 21-point float grid (`I / 20.0`, `21.0 * N`) all use strict greater-than (`>`).

### 4. Canonical 10-Value Self-Test (`DATA`)
Option `1` evaluates the embedded canonical 10-value `.P8` vector (`51, 102, 128, 166, 179, 204, 230, 26, 153, 191`) and float vector (`0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75`) via the 21-point `autonomy_kernel` subroutine at line `3000`.

## Constitutional & Non-Clinical Research Notice
This C64 reference client is strictly computational research instrumentation:
- `advisory_only = true`
- `clinical_action_authorized = false`
- `cure_claim = false`
- `wet_lab_validation_required = true`
- `sentience_claimed = false`
- `zoe_clone_claimed = false`
- `l5_agi_qualified = false`
