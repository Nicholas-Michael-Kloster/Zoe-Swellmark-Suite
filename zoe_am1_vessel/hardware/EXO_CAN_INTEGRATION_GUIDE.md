# Zoe Swellmark AM-1 Autonomy Monitor - Exoskeleton CAN 2.0A Integration Guide

**Constitutional Framing:** Non-clinical computational research and instrumentation prototype (`advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`, `sentience_claimed=False`, `zoe_clone_claimed=False`, `l5_agi_qualified=False`).

---

## 1. Electrical & Bus Safety Rules (Strictly Receive-Only Rev A)

1. **Bitrate & Frame Format:** `500 kbps` **CAN 2.0A** (11-bit standard identifier).
2. **Receive-Only (`listen-only on`) Policy:** AM-1 Rev A MUST NEVER transmit CAN data frames, remote frames (`RTR`), or error/ACK interference onto the exoskeleton control bus. Configure SocketCAN strictly as:
   ```bash
   sudo ip link set can0 down
   sudo ip link set can0 type can bitrate 500000 listen-only on
   sudo ip link set can0 up
   ```
   (Verify with `ip -details link show can0` that `LISTEN-ONLY` is active.)
3. **CiA 303-1 DB9 Female Connector Pinout** (`X = 140.0 mm, Z = 28.0 mm`, cutout `31.0 x 12.5 mm`):
   - **Pin 2:** `CAN_L`
   - **Pin 3:** `GND` (Signal Reference)
   - **Pin 7:** `CAN_H`
   - **Pin 5:** Cable Shield (chassis/earth drain at one end only)
   - **Pins 1, 4, 6, 8, 9:** No Connect (`NC`) - do NOT pass exoskeleton traction power onto DB9 Pin 9.
4. **120 Ohm Termination:**
   - Enable the `120 Ohm` termination jumper on the Waveshare RS485 CAN HAT **ONLY** if AM-1 is wired as a physical end-node of the bus.
   - If AM-1 taps mid-bus via a Y-splitter between two already-terminated exoskeleton nodes, leave the AM-1 jumper **OPEN**.
   - With all bus power OFF, verify `CAN_H` to `CAN_L` resistance measures `~60 Ohm` (two `120 Ohm` terminators in parallel).

---

## 2. Binary CAN Replay Frame Record (`Am1CanFrameRecord`, 16 Bytes)

For offline replay (`edge_daemon --replay-can <file>`) and deterministic simulation (`sim/exo_can_sim.cpp`), CAN frames are serialized as packed little-endian `16-byte` records (`static_assert(sizeof(Am1CanFrameRecord) == 16)`):

| Byte Offset | Size | C++ Type | Field | Notes |
| :---: | :---: | :--- | :--- | :--- |
| `0..3` | 4 B | `uint32_t` | `timestamp_ms` | Monotonic capture timestamp in milliseconds (LE) |
| `4..5` | 2 B | `uint16_t` | `can_id` | Standard 11-bit CAN ID (`0x100..0x1FF`, LE) |
| `6` | 1 B | `uint8_t` | `dlc` | Data Length Code (`0..8`) |
| `7` | 1 B | `uint8_t` | `flags` | `0x00` = normal, `0x01` = fault / instability marker |
| `8..15` | 8 B | `uint8_t[8]` | `data[8]` | Little-endian CAN payload (zero-padded after `dlc`) |

---

## 3. Canonical Exoskeleton Telemetry CAN IDs (`0x100..0x1FF`)

All multi-byte payload integers are **little-endian**.

### `0x100` - Joint Angle & Angular Velocity (`dlc = 4`)
| Payload Offset | Size | Type | Field | Scaling / Units |
| :---: | :---: | :--- | :--- | :--- |
| `0..1` | 2 B | `int16_t` | `angle_x100_deg` | `angle_deg = raw / 100.0` (degrees) |
| `2..3` | 2 B | `int16_t` | `vel_x100_dps` | `vel_dps = raw / 100.0` (deg/s) |

### `0x101` - Assist Torque & Motor Current (`dlc = 4`)
| Payload Offset | Size | Type | Field | Scaling / Units |
| :---: | :---: | :--- | :--- | :--- |
| `0..1` | 2 B | `int16_t` | `torque_x100_nm` | `torque_nm = raw / 100.0` (N*m) |
| `2..3` | 2 B | `int16_t` | `current_ma` | Signed actuator phase/bus current in mA |

### `0x102` - Gait Phase & Foot Contact (`dlc = 3`)
| Payload Offset | Size | Type | Field | Scaling / Units |
| :---: | :---: | :--- | :--- | :--- |
| `0..1` | 2 B | `uint16_t` | `phase_x10000` | `gait_phase_0_1 = raw / 10000.0` (`0..10000` -> `0.0..1.0`) |
| `2` | 1 B | `uint8_t` | `foot_contact` | `0` = swing, `1` = stance / ground contact |

### `0x103` - Assist Mode & Gain State (`dlc = 3`)
| Payload Offset | Size | Type | Field | Scaling / Units |
| :---: | :---: | :--- | :--- | :--- |
| `0` | 1 B | `uint8_t` | `assist_mode` | `0` = transparent/off, `1..255` = vendor assist profile |
| `1` | 1 B | `uint8_t` | `pattern_id` | Active gait pattern identifier |
| `2` | 1 B | `uint8_t` | `gain_pct` | Assist gain percentage (`0..100`) |

### `0x10F` - Exoskeleton Clock Sync (`dlc = 4`)
| Payload Offset | Size | Type | Field | Scaling / Units |
| :---: | :---: | :--- | :--- | :--- |
| `0..3` | 4 B | `uint32_t` | `exo_clock_ms` | Exoskeleton internal millisecond clock (LE) |

### `0x1FF` - Safety Status & Sequence Heartbeat (`dlc = 3`)
| Payload Offset | Size | Type | Field | Scaling / Units |
| :---: | :---: | :--- | :--- | :--- |
| `0` | 1 B | `uint8_t` | `status_flags` | `0x01` = OK, `0x02` = instability/fault (`!status_ok`) |
| `1..2` | 2 B | `uint16_t` | `seq` | Rolling 16-bit sequence counter for drop detection |

---

## 4. Bench Replay Verification

Verify the CAN binary capture and scoring pipeline offline without exoskeleton hardware:

```bash
./autonomy-monitor/build/exo_can_sim --out-file /tmp/exo_demo.can --cycles 12 --rate-hz 100 --seed 42 --instability-cycle 7
./autonomy-monitor/build/edge_daemon --replay-can /tmp/exo_demo.can --once --subject SUBJ001 --session BENCH01 --output-dir /tmp/am1_out
```

Confirm `instability_alerts >= 1` and `advisory_only=True` in `/tmp/am1_out/SUBJ001_BENCH01_KNEE_SUMMARY.txt`.
