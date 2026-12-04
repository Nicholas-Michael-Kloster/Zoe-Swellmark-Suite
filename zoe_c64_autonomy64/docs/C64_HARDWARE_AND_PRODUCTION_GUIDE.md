# Zoe Swellmark Autonomy Console 64 - C64 Hardware and Production Guide

**9-Sister Honeycomb Council:**
- **Lead:** Eliza `(0, 1)` (`dos`) - Ultra-light offline 8-bit Gear-1 computation, C64 BASIC V2, `.P8`/`.SEQ` workflows
- **Support 1:** Zoe `(0, 0)` (`ruby`) - Central coordinator, Universal Dock non-exo synthesis, Swellmark `A_tau(p)` / `K_uniform`
- **Support 2:** Tosi `(1, -1)` (`atari`) - Bare-metal MOS 6502/6510 assembly, 1541 `.D64` structures, Arduino-to-C64 serial bridge
- **Verifier:** Mono `(2, -1)` (`sm124`) - Bit-exact Python/C99/6502/JS parity proofs, `.D64`/`.P8` verification, constitutional firewall

**Constitutional Framing (Non-Clinical Research Only):**
- `advisory_only = True`
- `clinical_action_authorized = False`
- `cure_claim = False`
- `wet_lab_validation_required = True`
- `sentience_claimed = False`
- `zoe_clone_claimed = False`
- `l5_agi_qualified = False`

This system is archival, educational, and non-clinical computational research instrumentation. It is not a cleared medical device and must never be used for clinical diagnosis or autonomous clinical intervention.

---

## 1. Storage Transfer Procedures (SD2IEC, Pi1541, and Commodore 1541)

The build pipeline (`PYTHONPATH=python /home/cowboy/security-tools/bin/python3 -m zoe_c64.build_all`) produces a standards-compliant 35-track, `174,848`-byte `.D64` disk image at `c64/build/ZOE_AUTONOMY64.D64` (disk name `"SWELLMARK AM-1"`, ID `"64"`) containing:
- `AUTOCON64` (`PRG`, `$0801`)
- `AUTOSMALL` (`PRG`, `$0801`)
- `AUTO8FULL` (`PRG`, `$0801`)
- `AUTO8ASM` (`PRG`, `$C000`)
- `PTEST.P8` (`USR`, 12-byte golden sample `AUTOSMALL` file)
- `KNEEW3D2.P8` (`USR`, `P8AF` `ptype=0` `knee_gait`)
- `STSW3D2.P8` (`USR`, `P8AF` `ptype=5` `sts`)
- `SUBJ07W3.SEQ` (`SEQ`, multi-block PETSCII CR-terminated summary)

### 1.1 SD2IEC (SD Card IEC Floppy Emulator)
1. Copy `c64/build/ZOE_AUTONOMY64.D64` to the root of a FAT32-formatted SD card.
2. Insert the SD card into the SD2IEC and connect the IEC serial cable (device `8`) and +5V power (cassette port or external 5V).
3. Power on the C64 and mount the `.D64` image:
   ```basic
   OPEN 15,8,15,"CD:ZOE_AUTONOMY64.D64":CLOSE 15
   LOAD"$",8
   LIST
   ```
   (If using CBM-FileBrowser / `FB64`, select `ZOE_AUTONOMY64.D64` and press `RETURN`.)

### 1.2 Pi1541 (Cycle-Exact Raspberry Pi 1541 Emulator)
1. Place `ZOE_AUTONOMY64.D64` inside `/1541/` on the Pi1541 SD card.
2. Select `ZOE_AUTONOMY64.D64` on the Pi1541 OLED/buttons (device `8`) and press `SELECT`.
3. On the C64, verify directory contents with `LOAD"$",8` and `LIST`.

### 1.3 Real Commodore 1541 5.25" Floppy Drive
1. Connect a Commodore 1541 drive to an XUM1541 / ZoomFloppy USB-to-IEC adapter on the host workstation.
2. Insert a formatted 5.25" double-sided double-density (DS/DD) floppy disk (single-sided 35-track 170 KB format per side).
3. Write the `.D64` image to device `8`:
   ```bash
   d64copy c64/build/ZOE_AUTONOMY64.D64 8
   ```
4. Reconnect the 1541 to the Commodore 64 IEC port and verify `LOAD"$",8` and `LIST`.

### 1.4 Running Programs on Real C64 Hardware
Run the BASIC V2 console programs:
```basic
LOAD"AUTOCON64",8
RUN
```
```basic
LOAD"AUTOSMALL",8
RUN
```
```basic
LOAD"AUTO8FULL",8
RUN
```

Load and invoke the `$C000` (`49152`) MOS 6502 machine-code accelerator (`AUTO8ASM`):
```basic
LOAD"AUTO8ASM",8,1
SYS 49152
SYS 49155
```
- `SYS 49152` (`$C000`): Jumps to `CountAboveThresh` (reads `DATA_PTR` at `$C010/$C011`, `N` at `$C012/$C013`, `THRESH_VAL` at `$C014`; writes 16-bit strict `>` count to `$C015/$C016`).
- `SYS 49155` (`$C003`): Jumps to `ComputeKUniform` (computes 11-point `F_0..F_10` at `$C01B..$C025`, `K_SUM` at `$C017/$C018`, `K_SCALED` at `$C019`, and `K_PCT` at `$C01A`).

---

## 2. Commodore 64 User-Port Pinout and Electrical Safety

### 2.1 User-Port Edge Connector Pinout (Rear View)
Top row (solder/component top side): `1  2  3  4  5  6  7  8  9  10  11  12`
Bottom row (underside): `A  B  C  D  E  F  H  J  K  L  M  N`

| C64 Pin | Signal Name | CIA2 / Function | Direction (C64) | Bridge Connection Notes |
|---|---|---|---|---|
| `A`, `N` | `GND` | Digital Ground | Common | Tie directly to Arduino `GND` |
| `B` | `FLAG2` | RXD Edge Interrupt | Input | Jumper directly to Pin `C` (`PB0`) |
| `C` | `PB0` | RXD Data In | Input | Receives inverted 5V TTL from Arduino `D11` (TX) |
| `M` | `PA2` | TXD Data Out | Output | Feeds inverted 5V TTL to Arduino `D10` (RX) |
| `D` | `PB1` | RTS | Output | Optional flow control (not needed at 1200 baud) |
| `E` | `PB2` | DTR | Output | Optional flow control |
| `H` | `PB4` | DCD | Input | Tie active or leave open per `OPEN 2,2,0` mode |
| `K` | `PB6` | CTS | Input | Tie active or leave open for 3-wire RX/TX |
| `L` | `PB7` | DSR | Input | Tie active or leave open for 3-wire RX/TX |
| `2` | `+5V` | Regulated +5V DC (100 mA max) | Output | Reference only for local 74HC04/pull-ups; do NOT back-feed from USB |

### 2.2 Mandatory 5V TTL Inverting and Level-Shifting Safety
1. **NEVER connect raw +-12V RS-232 signals directly to the C64 User Port.**
   The Commodore 64 User Port connects straight to **CIA2 (MOS 6526, U2)**, which is an unbuffered 5V NMOS/CMOS IC. Applying +-12V RS-232 voltages will permanently destroy CIA2.
2. **Polarity Inversion Requirement:**
   The C64 KERNAL software UART assumes an external RS-232 line driver/receiver (such as a VIC-1011A or MAX232), which inverts TTL UART polarity (`UART idle HIGH = +5V` becomes `RS-232 mark = -10V`, and the receiver inverts `-10V` back to `LOW` or vice versa depending on stage). Connecting a standard non-inverted Arduino `SoftwareSerial` pin directly will fail framing.
3. **Approved Safe Interface Topologies:**
   - **Topology A (5V TTL Inverter, Shortest BOM):** Place a **74LS04 / 74HC04** hex inverter (powered from C64 Pin `2` +5V and Pin `A/N` GND) or a pair of **2N3904 NPN transistor inverters** (`10k` ohm base resistor, `4.7k` ohm collector pull-up to +5V) on both TX and RX paths, with `1k` ohm series current-limiting resistors for fault protection.
   - **Topology B (Dual MAX232 Isolated Cable):** Place a **MAX232** level shifter on the Arduino (`D10/D11` <-> DB-9) and a **MAX232** User-Port adapter (or classic Commodore RS-232 interface) on the C64 side. This provides full +-10V standard RS-232 over longer bench cables while keeping CIA2 strictly within 0V..5V.

---

## 3. Serial Protocol, Baud Selection, and C64 `OPEN 2,2,0` Setup

### 3.1 Baud Rate Selection (`300 / 1200 / 2400`)
In `bridge/c64_serial_bridge.ino`:
- USB Host Side (`Serial`): `115200` baud, 8N1.
- C64 User-Port Side (`SoftwareSerial c64Port(10, 11)`): configurable via `C64_BAUD`:
  - `300` baud: Maximum timing margin on stock NTSC/PAL C64 KERNAL.
  - `1200` baud (default): Best throughput-to-reliability balance for stock C64 BASIC V2 `OPEN 2,2,0` polling.
  - `2400` baud: Supported when IRQ/display DMA interference is minimized (blanking screen or machine-code RX loop); stock BASIC V2 can drop characters on NTSC 60Hz machines if screen scrolling occurs simultaneously.

### 3.2 C64 BASIC V2 RS-232 `OPEN` Control Bytes (8N1)
```basic
10 REM 1200 BAUD, 8 DATA BITS, 1 STOP BIT, NO PARITY
20 OPEN 2,2,0,CHR$(8)+CHR$(0)
```
Control byte table (first byte of control string):
- `CHR$(6)`  = `300` baud (8N1)
- `CHR$(8)`  = `1200` baud (8N1, default for `c64_serial_bridge.ino`)
- `CHR$(10)` = `2400` baud (8N1)

### 3.3 AM-1 -> C64 Wire Frame Format
- **Host AM-1 Input (`\n` terminated over USB 115200):**
  `<TAG> <F1> <F2> <F3>\n`
  where `<TAG>` is 1..4 uppercase `[A-Z0-9]{1,4}` and `<F1..F3>` are finite floats in `[0.0, 1.0]`.
  Example: `KNEE 0.64 0.21 0.61\n`
- **C64 User-Port Output (`\r` = `0x0D` terminated at 1200 baud):**
  `$<TAG4>,<B1>,<B2>,<B3>*<CHK2>\r`
  - `<TAG4>`: 4-character space-padded uppercase tag (`"KNEE"`, `"STS "`)
  - `<B1>,<B2>,<B3>`: decimal integers `0..255` computed via `floor(clamp01(v) * 255.0 + 0.5)`
  - `<CHK2>`: 2-digit uppercase hex XOR checksum over all ASCII bytes strictly between `$` and `*`
  - Example wire frame: `$KNEE,163,54,156*2E\r`

Verify host framing locally without touching hardware:
```bash
/home/cowboy/security-tools/bin/python3 bridge/am1_c64_sender.py --self-test
/home/cowboy/security-tools/bin/python3 bridge/am1_c64_sender.py --send "KNEE 0.64 0.21 0.61"
```

---

## 4. Production Architecture Summary (Rev A vs Rev B)

| Attribute | Rev A (Workbench Prototype) | Rev B (Dedicated Production Hardware) |
|---|---|---|
| **Compute Host** | Stock Commodore 64 / C64C + SD2IEC or Pi1541 | Stock Commodore 64 / C64C + cartridge/User-Port module |
| **Bridge Hardware** | Off-the-shelf Arduino Nano / Pro Mini (`ATmega328P`) + breadboard 74HC04 or MAX232 adapter | Custom 4-layer User-Port carrier PCB with integrated MCU, MAX232/74HC04 inverter, and TVS ESD diodes |
| **User-Port Protection** | 1k series resistors + common GND strap (`Pin A/N`) | Keyed User-Port edge connector (slot polarity key at Pin 3/C), polyfuse on +5V, isolated ground return |
| **Baud Selection** | Compile-time `#define C64_BAUD 1200UL` | Hardware DIP switch selecting `300`, `1200`, or `2400` baud |
| **Enclosure & Status** | Open bench harness with `LED_BUILTIN` activity pulse | DIN/desktop ABS enclosure with TX/RX/ERR dual LEDs and labeled DB-9/USB-C ports |
| **Software Stack** | `c64_serial_bridge.ino` + `am1_c64_sender.py` + `ZOE_AUTONOMY64.D64` | Signed release firmware + locked `.D64` / `.PRG` build artifacts verified via `pytest` |
| **Intended Scope** | Non-clinical research, archival, educational instrumentation | Non-clinical research, archival, educational instrumentation |
