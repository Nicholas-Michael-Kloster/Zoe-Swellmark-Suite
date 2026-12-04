# Zoe Swellmark AM-1 Autonomy Monitor - Launch Playbook & Sprint 1 Backlog

**9-Sister Honeycomb Council Routing:** `Lead: Tosi | Support: Zoe & Tetra | Verifier: Mono`
**Constitutional Framing:** Non-clinical computational research and instrumentation prototype (`advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`, `sentience_claimed=False`, `zoe_clone_claimed=False`, `l5_agi_qualified=False`).

---

## 1. Minimum Viable Product (MVP) Definition

The AM-1 Rev A MVP targets **`KneeExo_V5` level-ground `knee_gait`** instrumentation during supervised research cart sessions:

- **Inputs:**
  1. Exoskeleton `500 kbps` CAN 2.0A `listen-only` frames (`0x100..0x1FF`: joint angle, velocity, assist torque, gait phase, mode, fault heartbeat).
  2. Optional auxiliary streams: bilateral BLE foot IMU pods + heart-rate strap (or treadmill belt speed/cadence).
  3. Optional tablet end-of-block ratings (`pain_0_10`, `fatigue_0_10`, `comfort_0_10`) tagged strictly to pseudonymized IDs (`SUBJ001..SUBJ005`).
- **Outputs (Emitted per Session onto `AM1_CART` USB Cartridge & Local `127.0.0.1` UI):**
  - Cycle count `N`
  - Mean autonomy score `mean_p` (using normalized `KNEE_GAIT_WEIGHTS = {1/3, 2/9, 1/6, 1/6, 1/9}`)
  - Mesoscopic bandpass exceedance fractions `A_0.7` (`%>0.70`) and `A_0.85` (`%>0.85`)
  - Kernel-weighted integrals `K_phi` (`K_uniform`, `K_early_070`, `K_late_085`)
  - Windowed instability alerts (`kinematic_instability_flag`, `low_bandpass_a05`, `sharp_a07_drop`)
  - Multi-session longitudinal trend JSON (`/api/patient/<id>/autonomy_trend`) + 300 s Black Box FDR export (`*_BLACKBOX.json`).
- **Hard Operational Invariant ("OK without it"):** AM-1 never blocks, delays, or alters therapy or gait execution if unplugged, unmounted, or degraded.

---

## 2. Four Parallel Workstreams & Concrete Exit Criteria

| Workstream | Horizon | Scope | Concrete Exit Criteria |
| :--- | :--- | :--- | :--- |
| **1. Hardware Rev A** | `4-8 weeks` | Enclosure CAD/3D print, BOM procurement, Murata buck wiring, front-panel GPIO/LED/DB9/DC jack assembly | `cad/verify_cad.py` exits `0` (`open_edges=0`, `non_manifold=0`, all clearances verified); 2 Rev A enclosures printed and mechanically fit-checked; bench 19V->5V power smoke test (`< 8W`, ripple `< 50 mVpp`) and GPIO17/27/22/5 LED+button test passed |
| **2. Firmware / Edge** | `6-12 weeks` | C++17 `autonomy-monitor/` scoring, `A_tau`, segmentation, `edge_daemon`, `127.0.0.1` HTTP server, cartridge exporter, Black Box FDR | `cmake` + `ctest` 100% pass (`test_scoring` `< 1e-12` on `golden_10_knee_cycles.csv`, `test_a_tau`, `test_cli_and_sim`, `test_daemon_and_web`); `edge_daemon --demo-session --once` and `--replay-can` write valid `.p`, `SUMMARY.txt`, `SUMMARY.json`, `BLACKBOX.json`; `127.0.0.1` UI passes CSP/zero-console-error check |
| **3. Device CAN Integration** | `4-8 weeks` | Exoskeleton Y-tap harness (`CiA 303-1` DB9), `500 kbps` SocketCAN `listen-only on`, vendor frame mapping, bench soak | Zero bus error/ACK disturbances on live vendor bench (`ip -details link show can0` confirms `LISTEN-ONLY`); `exo_can_sim` and real 10-minute vendor bench log replay identically through `edge_daemon --replay-can` with `0` dropped frames |
| **4. UX & Training** | `2-4 weeks` | Laminated 2-sided Quick Start Card, Failure Modes A-D drills, 15-min staff training, champions pilot feedback loop | `FRONT_PANEL_AND_QUICK_START_CARD.html` passes CSP/print check and is laminated on pilot cart; `>= 2` site champions complete 15-min drill including Modes A-D and `"OK without it"` unplug test; setup time measured `<= 30 s` |

---

## 3. Rollout Pipeline & "Day 1" Outcome Checklist

### Stage 1: Lab Bench & Loopback Test (`2-4 weeks`)
- Assemble 2 Rev A enclosures (`AM1-UNIT-01`, `AM1-UNIT-02`).
- Run 24-hour continuous bench soak using `exo_can_sim` (`100 Hz`) + `arm_robot_sim.py` (`UDP 45000`) + `black_box_recorder.py` ring-buffer wrap test.
- Verify graceful degradation across Failure Modes A, B, C, and D.

### Stage 2: Single-Cart Pilot (`8-12 weeks`, `3-5` Pseudonymized Subjects: `SUBJ001..SUBJ005`)
- Mount `AM1-UNIT-01` to one dedicated research cart via the `20 x 6 mm` floor slots.
- Collect `10-20` supervised `KneeExo_V5` sessions across `3-5` pseudonymized subjects (`zero` PII/MRNs).
- Validate session-to-session `mean_p`, `A_0.7`, `K_phi`, and Universal Dock `sit_to_stand` / `unassisted_gait` transfer deltas against biomechanics ground-truth notes.
- Gate to Stage 3 requires: `>= 90%` complete capture rate, zero cart workflow slowdowns (`<= 30 s` setup), and zero exoskeleton CAN faults.

### Stage 3: Multi-Device Scale-Out (`Post-Pilot`)
- Enable `ankle_gait`, `arm_reach` (UDP `45000`), `wc_drive`, and `functional_task` profiles across additional carts.
- Freeze Rev A feedback into the **Rev B Custom CM4 Carrier PCB** (integrated `ISO1042` isolated CAN + eMMC + supercap hold-up).

### Concrete "Day 1" Outcome Checklist (Pre-First-Subject Gate)
- [ ] `cad/verify_cad.py` exits `0` and physical cart-mount straps lock enclosure securely without blocking DB9/USB/DC access.
- [ ] `ctest --test-dir autonomy-monitor/build --output-on-failure` exits `0` on target Raspberry Pi 4B.
- [ ] `ip -details link show can0` verifies `bitrate 500000` and `LISTEN-ONLY` mode before connecting to exoskeleton.
- [ ] `AM1_CART` USB drive mounts cleanly, receives `.p`, `SUMMARY.txt`, `SUMMARY.json`, and `BLACKBOX.json`, and cleanly unmounts on Safe Eject.
- [ ] Tablet browser at `http://127.0.0.1:8080` renders all tabs offline with zero console/CSP errors and `>= 44 px` touch targets.
- [ ] Laminated 2-sided Quick Start Card is tethered to the cart and both pilot operators have passed the 15-minute Modes A-D + `"OK without it"` drill.
- [ ] Constitutional banner verified visible (`advisory_only=True`, `clinical_action_authorized=False`), and subject ID list uses `SUBJ001..SUBJ005` only.

---

## 4. Issue-Tracker-Ready Week-1 & Week-2 Sprint Backlog

**Team Allocation:**
- **`ENG-HW`** (Hardware / Mechanical / Embedded Bring-Up Engineer)
- **`ENG-SW`** (C++17 / Edge Daemon / Web UI Engineer)
- **`BIO-COLLAB`** (Biomechanics / Rehab Workflow Collaborator)

### Sprint 1 - Week 1 (Bring-Up, Golden Parity & Bench Rig)

| Ticket ID | Owner | Title | Deliverable | Acceptance Check |
| :--- | :--- | :--- | :--- | :--- |
| **AM1-101** | `ENG-HW` | Print & Verify Rev A Enclosure Set | 2x PETG/ABS body + notched lid prints (`cad/am1_enclosure_*.stl`) | `verify_cad.py` exits `0`; M3 lid screws & RPi M2.5 standoffs fit without binding |
| **AM1-102** | `ENG-HW` | Procure & Bench-Test Power + GPIO Harness | Murata buck `19V->5V` rail + `GPIO17/27/22/5` 4-channel harness + `5.5x2.1` DC jack | `5.00 V +/- 0.15 V` under 2 A load; all 3 LEDs + `GPIO5` button verified via `gpioinfo`/test script |
| **AM1-103** | `ENG-SW` | Build & Verify `autonomy-monitor` on RPi 4B ARM64 | Native ARM64 `cmake --build` + CTest run | `ctest --output-on-failure` exits `0`; `test_scoring` matches `golden_10_knee_expected.json` within `1e-12` |
| **AM1-104** | `ENG-SW` | Enable `can0` `listen-only` & Run `exo_can_sim` Loopback | Systemd network unit + `edge_daemon --replay-can` smoke pipeline | `ip -details link show can0` shows `LISTEN-ONLY`; `edge_daemon` emits `.p`, `SUMMARY.*`, `BLACKBOX.json` |
| **AM1-105** | `BIO-COLLAB` | Validate `KneeExo_V5` Mapping & `SUBJ` Protocol | `knee_exo_v5.json` parameter audit + pseudonymized ID table `SUBJ001..SUBJ005` | Signed off against exoskeleton vendor CAN spec (`0x100..0x1FF`); zero PII fields in schema |

### Sprint 1 - Week 2 (Failure Modes, Quick Start Card & Lab Dry-Run)

| Ticket ID | Owner | Title | Deliverable | Acceptance Check |
| :--- | :--- | :--- | :--- | :--- |
| **AM1-201** | `ENG-HW` | Assemble `AM1-UNIT-01` & Build CiA 303-1 Y-Tap Cable | Fully wired enclosure + DB9 Y-tap with verified `60 Ohm` bus impedance | Powered-off multimeter check reads `~60 Ohm` (`CAN_H` to `CAN_L`); zero bus faults on live exo tap |
| **AM1-202** | `ENG-SW` | Verify Failure Modes A-D & Cartridge Hot-Flush | Automated test of CAN drop, IMU/HR drop, missing USB spool (`300 s`), headless button mode | All 4 modes preserve non-blocking execution and tag `completeness` accurately in `SUMMARY.json` |
| **AM1-203** | `ENG-SW` | Verify Loopback UI & Studio Parity over Chrome/Playwright | Headless browser verification on `127.0.0.1:8080` and `studio/` `file://` | Zero console, page, or CSP violations; Dark/Light WCAG contrast and `>= 44 px` targets verified |
| **AM1-204** | `BIO-COLLAB` | Print/Laminate Quick Start Card & Run 15-Min Staff Drill | 2-sided laminated `FRONT_PANEL_AND_QUICK_START_CARD.html` + 2 trained champions | Setup measured `<= 30 s`; champions successfully execute `"OK without it"` unplug drill |
| **AM1-205** | `ENG-HW` + `ENG-SW` + `BIO-COLLAB` | End-to-End Lab Dry-Run (Mock Pilot Session) | Complete 10-minute mock gait session exported to `AM1_CART` + Black Box FDR review | Day-1 Outcome Checklist 100% signed off; `advisory_only=True` verified in all outputs |
