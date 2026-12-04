# Zoe Swellmark AM-1 Autonomy Monitor - Operations, Ergonomics & Training Guide

**Constitutional Framing:** Non-clinical computational research and instrumentation prototype (`advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`, `sentience_claimed=False`, `zoe_clone_claimed=False`, `l5_agi_qualified=False`).

**Operational Golden Rule ("OK without it"):** Standard gait, robot, or therapy sessions MUST ALWAYS proceed without delay even if AM-1 is unplugged, missing a cartridge, or offline. AM-1 is strictly passive, receive-only research instrumentation.

---

## 1. Installation, Startup & Offline Updates

### 1.1 Cart Mounting & Hardware Hookup
1. Bolt or strap the AM-1 Rev A enclosure (`200 x 150 x 60 mm`) onto the therapy cart tray using the two `20.0 x 6.0 mm` bottom floor slots at `(45, 45)` and `(155, 45)`.
2. Connect the **IEC 60601-1 19V DC PSU** (`5.5 x 2.1 mm` barrel plug) to the front DC jack (`X = 174 mm`).
3. Connect the **DB9 Female CAN tap** (`X = 140 mm`) to the exoskeleton telemetry Y-splitter (`500 kbps` CAN 2.0A, `listen-only on`).
4. Insert a labeled **32 GB Autonomy Cartridge** (`AM1_CART`) into the front USB-A port (`X = 104 mm`).
5. Confirm `POWER` LED (`X = 52 mm`) turns solid green and `CART` LED (`X = 76 mm`) turns solid green within `20 s`.

### 1.2 Software Deployment & Offline Cartridge Updates
- `edge_daemon` runs on boot bound strictly to `127.0.0.1:8080` (`--serve-http --bind 127.0.0.1 --port 8080`).
- **Offline Bundle Update Protocol:** No clinic Wi-Fi or cloud access is required or permitted for routine operation.
  1. Stage signed release archive (`am1_release_vX.Y.Z.tar.gz` + `SHA256SUMS`) onto an admin USB cartridge.
  2. Verify checksum locally on the RPi (`sha256sum -c SHA256SUMS`), unpack into `/opt/zoe-am1/`, run `ctest --output-on-failure`, and restart `am1-edge.service`.
  3. Roll back immediately to `/opt/zoe-am1.prev/` if `ctest` or `edge_daemon --demo-session --once` fails.

---

## 2. Failure Modes A-D & Graceful Data-Completeness Degradation

AM-1 never halts a session or pops blocking modal errors. Instead, each session summary records a `completeness` flag and degrades cleanly:

| Mode | Condition | Front Panel / UI Signal | Automated Fallback & Scoring Behavior | Staff Action |
| :--- | :--- | :--- | :--- | :--- |
| **Mode A: Exo CAN Dropout** | Zero CAN frames on `can0` for `> 2.0 s` | `LOG` LED blinks amber; UI banner `CAN_DEGRADED` | Falls back to IMU-only or timer-tagged block logging; Universal Dock unassisted/timed mode preserves session continuity; `completeness = partial_no_can` | Check DB9 thumbscrews at next rest break; continue session normally |
| **Mode B: IMU / HR Dropout** | Foot IMU pods or BLE HR strap disconnected/depleted | `LOG` LED remains green/blue; UI badge `AUX_PARTIAL` | Uses exoskeleton CAN kinematics + default resting HR baseline (`70.0 bpm`) + tablet 0-10 pain/fatigue ratings; `completeness = partial_no_aux` | Re-pair at break if convenient; never delay gait block |
| **Mode C: Missing / Full Cartridge** | No USB drive in `X=104` or `< 100 MB` free | `CART` LED blinks amber (missing) or solid red (full) | Buffers up to `300.0 s` in Black Box FDR RAM ring + `/var/lib/am1/spool`; auto-flushes when valid cartridge is inserted; `completeness = spooled_local` | Insert spare `AM1_CART` drive before cart power-off |
| **Mode D: Tablet / UI Offline or Power Loss** | Browser closed, tablet asleep, or DC unplugged | `POWER` LED off or `LOG` running headless | If powered, `edge_daemon` continues headless CAN/IMU logging via `GPIO5` button; if unplugged, **"OK without it"** invariant ensures therapy proceeds normally | Re-open `http://127.0.0.1:8080` or skip AM-1 for this session |

---

## 3. Four-Dimensional Ergonomic Design

1. **Physical Ergonomics:**
   - All operator ports (Pushbutton, 3 LEDs, USB-A cartridge, DB9 CAN, DC barrel) sit on a single forward-facing plane (`Z = 28.0 mm`).
   - Rear RJ45 Ethernet (`X = 88.5, Z = 19.0`) exits straight back toward the cart spine to prevent snagging.
   - Tablet UI controls use `>= 44 px` touch targets for gloved operation.
2. **Workflow Ergonomics:**
   - Target setup time: `<= 30 seconds` (Plug power + CAN -> Insert cartridge -> Pick pseudonymized ID `SUBJ001..` -> Start Block).
   - Zero manual prose charting; optional 0-10 Pain/Fatigue/Comfort taps take `< 5 seconds` at block end.
3. **Cognitive Ergonomics:**
   - Only 3 status LEDs (`POWER`, `LOG`, `CART`) with intuitive color semantics.
   - Plain-language feedback via the Therapy Arcade `Green Time` bar (`A_0.7,w >= 0.70` sun/emerald, `0.40..0.69` amber, `< 0.40` cloudy/red).
4. **Failure Ergonomics:**
   - Hardware `listen-only` CAN ensures AM-1 faults cannot propagate back to exoskeleton actuators.
   - `"OK without it"` rule eliminates operator anxiety during high-tempo sessions.

---

## 4. Two-Page Quick Start & Champions Rollout Plan

### 4.1 Laminated Cart Card (`FRONT_PANEL_AND_QUICK_START_CARD.html`)
Print `hardware/FRONT_PANEL_AND_QUICK_START_CARD.html` double-sided (`@media print` 2-page layout), laminate in `5 mil` pouch, and tether to the cart handle next to the AM-1 enclosure.

### 4.2 15-Minute Staff Training Script
1. **Minute 0-3 (Constitutional & Safety Anchor):** Emphasize `advisory_only=True`, `listen-only` passive tap, pseudonymized `SUBJ###` IDs only, and the **"OK without it"** rule.
2. **Minute 3-8 (3-Step Hands-On Drill):** Pair trainees on the cart with `exo_can_sim` or bench unit; practice inserting `AM1_CART`, starting a block, tapping 0-10 Pain/Fatigue, and viewing `Green Time`.
3. **Minute 8-12 (Failure-Mode Drill):** Deliberately unplug DB9 CAN (Mode A), pull USB cartridge (Mode C), and close tablet (Mode D); verify uninterrupted continuation.
4. **Minute 12-15 (Eject & Reset):** Wait for solid green `CART` LED, eject cartridge, and confirm clean summary export.

### 4.3 Champions Rollout Cadence (Weeks 1-4)
- **Week 1 (2 Champions):** Daily bench dry-runs + 2 pilot calibration sessions; log setup time (`<= 30 s` target) and cartridge swap friction.
- **Week 2 (Small Cohort, 3-5 Pseudonymized Subjects):** Champions shadow first 3 live cart sessions; collect 60-second post-session usability ratings (`1-5` friction score).
- **Week 3 (Refinement):** Tune enclosure strain relief, tablet screen layout, or LED brightness based on Week 2 logs; zero firmware scope creep during pilot.
- **Week 4 (Independent Staff Operation):** Staff run sessions independently with weekly champion check-ins and Black Box FDR review.
