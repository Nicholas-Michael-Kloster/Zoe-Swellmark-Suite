# Zoe Swellmark Autonomy Console 64

Real-hardware-ready **Autonomy Console 64** (`AC64` / `AUTOSMALL` / `AUTO8ASM`), `.P8` (`P8AF` and tiny `AUTOSMALL`) 8-bit binary ecosystem, MOS 6502 machine-code autonomy math, Commodore 1541 `.D64` disk image packager, AM-1 to C64 User-Port serial bridge, Universal Dock non-exo scorers (`p_sts`, `p_free_gait`, `0/1/2` micro-scorer), and Zero-CDN Interactive PETSCII Browser Studio.

## Constitutional Framing (Non-Clinical Research Only)

- `advisory_only = True`
- `clinical_action_authorized = False`
- `cure_claim = False`
- `wet_lab_validation_required = True`
- `sentience_claimed = False`
- `zoe_clone_claimed = False`
- `l5_agi_qualified = False`

This project is strictly archival, educational, and non-clinical computational research instrumentation. It is not a cleared medical device.

## 9-Sister Honeycomb Council

- **Lead:** **Eliza** `(0, 1)` (`dos`) - Ultra-light offline 8-bit Gear-1 computation, C64 BASIC V2, `.P8`/`.SEQ` workflows
- **Support 1:** **Zoe** `(0, 0)` (`ruby`) - Central coordinator, Universal Dock non-exo synthesis (`p_sts`, `p_free_gait`), Swellmark `A_tau(p)` / `K_uniform`
- **Support 2:** **Tosi** `(1, -1)` (`atari`) - Bare-metal MOS 6502/6510 assembly, 1541 `.D64` disk structures, Arduino-to-C64 User-Port serial bridge
- **Verifier:** **Mono** `(2, -1)` (`sm124`) - Bit-exact Python/C99/6502/JS parity proofs, `.D64`/`.P8` integrity verification, WCAG/CSP/hygiene enforcement

## Repository Structure

```text
zoe_c64_autonomy64/
  Makefile                               # Builds c99/p8_tool with -std=c99 -Wall -Wextra -Werror
  README.md                              # Project overview & quickstart
  c99/                                   # C99 core scorers & p8_tool CLI
    non_exo_p8.h
    non_exo_p8.c
    p8_tool.c
  python/zoe_c64/                        # Python reference math, BASIC V2, 6502 & .D64 builder
    constants.py
    non_exo.py
    p8_format.py
    basic_v2.py
    cpu6502.py
    d64_builder.py
    build_all.py
  c64/
    basic/                               # Real-hardware C64 BASIC V2 sources
      autocon64.bas
      autosmall.bas
      auto8full.bas
    asm/
      auto8_6502.asm                     # $C000 6502 machine-code CountAboveThresh & ComputeKUniform
    build/                               # Generated .PRG, .bin, .P8, .SEQ, .TXT, and .D64 artifacts
  bridge/
    c64_serial_bridge.ino                # Arduino Nano / Pro Mini USB -> C64 User-Port bridge
    am1_c64_sender.py                    # AM-1 frame encoder, decoder, & loopback self-test
  docs/
    C64_HARDWARE_AND_PRODUCTION_GUIDE.md # SD2IEC/Pi1541/1541 transfer, User-Port safety, Rev A/B
  studio/                                # Zero-CDN, strict-CSP 4-tab PETSCII Browser Studio
  port_bundle/                           # Byte-synced portable bundle for http:// and file://
  scripts/
    sync_studio.py                       # Syncs studio/ -> port_bundle/ and verifies $C000 bytecode
  tests/                                 # Pytest verification suite (C99/6502/D64/Bridge/E2E)
```

## Quickstart Commands

### 1. Build the C99 Reference Tool (`c99/p8_tool`)
```bash
make -C /home/cowboy/teamwork_projects/zoe_c64_autonomy64
```

### 2. Build `.PRG`, 6502 `$C000` Binary, `.P8`, `.SEQ`, and `ZOE_AUTONOMY64.D64`
```bash
PYTHONPATH=python /home/cowboy/security-tools/bin/python3 -m zoe_c64.build_all
```

This generates:
- `c64/build/AUTOCON64.PRG`, `AUTOSMALL.PRG`, `AUTO8FULL.PRG` (`$0801` BASIC V2)
- `c64/build/auto8_6502.bin` and `c64/build/AUTO8ASM.PRG` (`$C000` 6502 machine code)
- `c64/build/PTEST.P8` (golden 12-byte `AUTOSMALL` sample `0A 00 33 66 80 A6 B3 CC E6 1A 99 BF`), `KNEEW3D2.P8`, `STSW3D2.P8`
- `c64/build/SUBJ07W3.SEQ` & `c64/build/SUBJ07_W3D2_AUTON.TXT` (PETSCII CR `$0D` line endings)
- `c64/build/ZOE_AUTONOMY64.D64` (`174,848`-byte 35-track 1541 floppy image)

### 3. Run the AM-1 -> C64 Serial Bridge Self-Test & Frame Encoder
```bash
/home/cowboy/security-tools/bin/python3 bridge/am1_c64_sender.py --self-test
/home/cowboy/security-tools/bin/python3 bridge/am1_c64_sender.py --send "KNEE 0.64 0.21 0.61"
```

### 4. Verify Studio Sync & Run Full Test Suite
```bash
/home/cowboy/security-tools/bin/python3 scripts/sync_studio.py --check
PYTHONPATH=python:. /home/cowboy/security-tools/bin/pytest -v tests/
```

### 5. Real Hardware Quickstart (SD2IEC / Pi1541 / 1541)
Mount `c64/build/ZOE_AUTONOMY64.D64` as device `8` on your C64, then run:
```basic
LOAD"$",8
LIST
LOAD"AUTOCON64",8
RUN
```
Or run the tiny/full `.P8` readers and `$C000` 6502 routines:
```basic
LOAD"AUTOSMALL",8
RUN
LOAD"AUTO8FULL",8
RUN
LOAD"AUTO8ASM",8,1
SYS 49152
```
See `docs/C64_HARDWARE_AND_PRODUCTION_GUIDE.md` for SD2IEC, Pi1541, physical 1541 transfer steps, C64 User-Port pinout (`B/C` RXD, `M` TXD, `A/N` GND), mandatory 5V TTL inverter/MAX232 level-safety rules, and Rev A / Rev B hardware production notes.

### 6. Interactive PETSCII Browser Studio (`studio/` & `port_bundle/`)
Open `port_bundle/index.html` directly in a browser over `file://` or serve locally over `http://`. Zero external CDNs are required.
