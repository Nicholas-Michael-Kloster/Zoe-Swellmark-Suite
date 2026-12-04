# Zoe Swellmark AM-1 Autonomy Monitor - Upper-Limb Robot UDP Integration Guide

**Constitutional Framing:** Non-clinical computational research and instrumentation prototype (`advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`, `sentience_claimed=False`, `zoe_clone_claimed=False`, `l5_agi_qualified=False`).

---

## 1. Network Transport Specification

- **Protocol:** Connectionless UDP/IPv4, strictly **receive-only** on AM-1.
- **Port:** `45000` (default bind `127.0.0.1` for local simulator or dedicated isolated cart Ethernet VLAN via rear RJ45 port at `X = 88.5 mm, Z = 19.0 mm`).
- **Endianness:** Little-endian (`<`) for all multi-byte integers and IEEE-754 single-precision `float32` fields.
- **Safety Invariant:** AM-1 never sends trajectory commands, force setpoints, or acknowledgment gates back to the upper-limb rehabilitation robot.

---

## 2. `RobotStreamPacket` (`48` Bytes, `packet_type = 0`)

High-rate kinematic and assist-fraction stream (`50-200 Hz` typical).
Python `struct` format string: **`"<BBHI10f"`** (exact size = `48` bytes).

| Offset | Size | Struct Code | Field | Description / Units |
| :---: | :---: | :---: | :--- | :--- |
| `0` | 1 B | `B` | `version` | Protocol version (`1`) |
| `1` | 1 B | `B` | `packet_type` | `0` (`RobotStreamPacket`) |
| `2..3` | 2 B | `H` | `seq` | Rolling sequence counter |
| `4..7` | 4 B | `I` | `timestamp_ms` | Robot controller clock in milliseconds |
| `8..11` | 4 B | `f` | `ee_x_m` | End-effector X position (meters) |
| `12..15` | 4 B | `f` | `ee_y_m` | End-effector Y position (meters) |
| `16..19` | 4 B | `f` | `ee_z_m` | End-effector Z position (meters) |
| `20..23` | 4 B | `f` | `vx_mps` | End-effector X velocity (m/s) |
| `24..27` | 4 B | `f` | `vy_mps` | End-effector Y velocity (m/s) |
| `28..31` | 4 B | `f` | `vz_mps` | End-effector Z velocity (m/s) |
| `32..35` | 4 B | `f` | `assist_fraction` | Normalized robotic assist fraction (`0.0..1.0`) |
| `36..39` | 4 B | `f` | `force_n` | Measured interaction force magnitude (Newtons) |
| `40..43` | 4 B | `f` | `target_dist_m` | Euclidean distance to reach target (meters) |
| `44..47` | 4 B | `f` | `jerk_metric` | Normalized trajectory jerk metric (`0.0..1.0`) |

---

## 3. `RobotEventPacket` (`32` Bytes, `packet_type = 1`)

Emitted once at the completion (or timeout) of each reach episode.
Python `struct` format string: **`"<BBHIIBBH4f"`** (exact size = `32` bytes).

| Offset | Size | Struct Code | Field | Description / Units |
| :---: | :---: | :--- | :--- | :--- |
| `0` | 1 B | `B` | `version` | Protocol version (`1`) |
| `1` | 1 B | `B` | `packet_type` | `1` (`RobotEventPacket`) |
| `2..3` | 2 B | `H` | `seq` | Rolling sequence counter |
| `4..7` | 4 B | `I` | `timestamp_ms` | Episode completion timestamp (ms) |
| `8..11` | 4 B | `I` | `episode_id` | Monotonic episode identifier |
| `12` | 1 B | `B` | `event_code` | `1` = reach complete, `2` = timeout, `3` = safety stop |
| `13` | 1 B | `B` | `target_reached` | `1` = reached, `0` = not reached |
| `14..15` | 2 B | `H` | `flags` | Bitfield (`0x0001` = high jerk / instability flag) |
| `16..19` | 4 B | `f` | `duration_s` | Episode duration (seconds) |
| `20..23` | 4 B | `f` | `path_length_ratio` | Actual path / straight-line ideal (`>= 1.0`) |
| `24..27` | 4 B | `f` | `assist_fraction` | Mean robotic assist fraction (`0.0..1.0`) |
| `28..31` | 4 B | `f` | `accuracy_err_cm` | Final radial target error (cm) |

---

## 4. Mapping into `ArmReachEpisode` Scoring

`ArmReachEpisode` scores each completed episode using `ARM_REACH_WEIGHTS = { 0.30, 0.25, 0.20, 0.15, 0.10 }`:

1. `c[0] = 1.0 - clamp01(assist_fraction)` (weight `0.30`)
2. `c[1] = target_reached ? 1.0 : 0.25` (weight `0.25`)
3. `c[2] = path_length_ratio <= 1.0 ? 1.0 : clamp01(1.0 / path_length_ratio)` (weight `0.20`)
4. `c[3] = clamp01(1.0 - accuracy_err_cm / 15.0)` (weight `0.15`)
5. `c[4] = 1.0 - clamp01(jerk_metric)` (from matching stream window, weight `0.10`)

---

## 5. Loopback Simulator & Automated Verification

Run the built-in loopback UDP roundtrip test and simulator:

```bash
python3 sim/test_arm_robot_udp.py
python3 sim/arm_robot_sim.py --host 127.0.0.1 --port 45000 --episodes 3
```
