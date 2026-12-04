# GAM-1 Hardware & Software Instrumentation Blueprint

> **NON-CLINICAL RESEARCH INSTRUMENTATION NOTICE**
> Computational biomechanics and assistive-robotics research instrumentation only (not a cleared medical device, clinical diagnosis, or patient treatment recommendation).
>
> Constitutional Flags:
> `advisory_only=True` | `clinical_action_authorized=False` | `cure_claim=False` | `wet_lab_validation_required=True` | `sentience_claimed=False` | `zoe_clone_claimed=False` | `l5_agi_qualified=False`

---

## 1. System Overview & Architectural Scope

The **Zoe Swellmark GAM-1 Multi-Device Biomechanics Autonomy Monitor** unifies four assistive-robotics research modalities under a single deterministic measurement and scoring architecture:

1. **Unilateral Powered Knee Exoskeleton (`knee_exo_v5`)**: gait speed tracking, phase timing, knee moment safety, paretic step-length symmetry, user effort, and comfort/pain tolerance (`p_knee_gait`).
2. **Unilateral Powered Ankle-Foot Exoskeleton (`ankle_exo_a1`)**: Minimum Toe Clearance (`MTC`), push-off power ratio, dorsiflexion/plantarflexion phase timing, ankle moment safety, step symmetry, effort, and comfort/pain (`p_ankle`).
3. **Bilateral Hip Flexion-Extension Exoskeleton (`hip_exo_h1`)**: hip flexion angle and step-height tracking, hip moment safety, pelvic symmetry/obliquity, effort, and comfort/pain (`p_hip`).
4. **Upper-Limb Planar-Spatial Assistive Robot (`arm_rehab_r1`)**: 3D reach endpoint accuracy, trajectory smoothness (jerk proxy), active-effort balance, shoulder moment safety, and comfort/pain (`p_arm`).

All four modalities project cycle-level telemetry onto the universal normalized quality domain `p(x) in [0, 1]`, evaluated across thresholds `tau in [0, 1]` via the superlevel accessible volume `A_tau(p)` and strictly normalized layer-cake functional `K_phi(p) = int_0^1 phi'(tau) A_tilde_tau(p) d_tau`.

---

## 2. Subsystem Signal Paths

```text
+---------------------------+     100 Hz SPI/I2C      +----------------------------------+
| Foot / Endpoint 6-Axis IMU| ----------------------> |                                  |
| (acc_z, gyro_y, clearance)|                         |                                  |
+---------------------------+                         |   GAM-1 Sync & Fusion Gateway    |
                                                      |   - Hardware PPS / 1 ms epoch    |
+---------------------------+     100 Hz Isolated ADC |   - Sync tolerance <= 10.0 ms    |
| Surface EMG + PPG HR      | ----------------------> |   - Refractory peak detector     |
| (emg_envelope_norm, hr)   |                         |     (>= 450 ms lower-limb HS)    |
+---------------------------+                         |                                  |
                                                      +----------------+-----------------+
+---------------------------+   1000 kbps CAN 2.0B                     |
| Exo / Robot Controller    | ---------------------->                  v
| CAN Frames 0x100 - 0x103  |                         +----------------------------------+
+---------------------------+                         | Segmented Cycle Feature Extractor|
                                                      | - BW*H moment normalization      |
+---------------------------+   Operator Tablet / CLI | - Non-compensatory safety gates  |
| Session Survey Input      | ----------------------> | - p(x) -> A_tau(p) -> K_phi(p)   |
| (comfort_rating, pain)    |                         +----------------+-----------------+
+---------------------------+                                          |
                                                                       v
                                                      +----------------------------------+
                                                      | Offline Outputs (Zero-CDN)       |
                                                      | - data.js (window.ZOE_GAM1_BUNDLE|
                                                      | - One-page MD/HTML report cards  |
                                                      +----------------------------------+
```

### 2.1 CAN 2.0B Frame Allocation (`1000 kbps`, `100 Hz`)

| CAN ID | Rate | Payload Signals | Purpose |
| :--- | :--- | :--- | :--- |
| `0x100` | 100 Hz | Joint angle (`deg`), joint angular velocity (`deg/s`), normalized gait/reach phase (`0..1`) | Primary kinematic tracking & phase-error computation |
| `0x101` | 100 Hz | Actuator torque (`Nm`), normalized moment (`M / (M_safe_max_ref * scale)`), `torque_saturated_flag` | Torque envelope monitoring and saturation penalty gating |
| `0x102` | 100 Hz | `controller_version_id`, `assist_mode`, `joint_safety_violation`, `stability_intervention` | Controller state attribution and non-compensatory safety gating |
| `0x103` | 100 Hz | Modality clearance/endpoint (`mtc_m`, `step_height_m`, `endpoint_error_m`), EMG envelope, HR | Peripheral kinematics + physiological effort fusion |

### 2.2 Synchronization & Cycle Segmentation Contract

1. **Stream Alignment**: All IMU, EMG/HR, and CAN `0x100-0x103` samples are timestamped to a shared monotonic millisecond clock. Samples falling outside `sync_tolerance_ms = 10.0 ms` are logged in `sync_drop_rate` and excluded from contaminated cycle peaks.
2. **Lower-Limb Segmentation (`knee`, `ankle`, `hip`)**: Deterministic heel-strike detection identifies vertical acceleration impulse peaks (`acc_z_m_s2 >= 16.0 m/s^2`) separated by a mandatory refractory window `>= 450 ms`. `N + 1` heel-strike boundary markers produce exactly `N` complete heel-strike-to-heel-strike gait cycles.
3. **Upper-Limb Segmentation (`arm`)**: Deterministic reach-window segmentation pairs trial onset and target-dwell endpoint boundaries separated by `>= 600 ms`, producing `N` reach trial episodes.
4. **BW*H Normalization**: Raw actuator torque (`Nm`) is normalized by participant body weight times height:
   - `BW*H = mass_kg * 9.80665 * height_m`
   - Reference `75.0 kg`, `1.72 m` yields `BW*H_ref = 1265.0578 Nm`
   - `normalized_moment = peak_torque_nm / (BW*H * moment_scale_fraction_bwh)` so `1.00` corresponds directly to `M_safe_max` (`45.0 Nm` knee, `55.0 Nm` ankle, `60.0 Nm` hip, `30.0 Nm` shoulder at reference anthropometry).

---

## 3. Vendor-Neutral Bill of Materials (BOM)

All entries below specify generic, vendor-neutral engineering equivalents. No commercial brands or endorsements are implied.

| Subsystem | Qty | Generic Component Specification | Interface & Timing | Isolation / Safety Notes |
| :--- | :--- | :--- | :--- | :--- |
| Compute Gateway | 1 | Embedded Linux System-on-Module (quad-core ARM64, >= 2 GB RAM, local NVMe/eMMC) | Ethernet / USB-C local host; offline zero-cloud | Local-only storage; SHA-256 session manifest sealing |
| Real-Time Sync MCU | 1 | 32-bit real-time microcontroller (>= 200 MHz, hardware FPU, CAN-FD/2.0B MAC) | SPI / UART to SoM; 1 ms hardware timer sync | Deterministic 100 Hz frame polling and watchdog |
| Isolated CAN Transceiver | 1 | Galvanically isolated 1000 kbps CAN 2.0B transceiver module (>= 2.5 kVrms) | Differential CAN_H / CAN_L with 120 ohm termination | Prevents ground loops between actuator power bus and host |
| Foot / Endpoint IMUs | 2 | Miniature 6-axis MEMS IMU (+-16 g accel, +-2000 deg/s gyro, IP54 enclosure) | 100 Hz SPI or wired CAN bridge | Secure hook-and-loop dorsal foot or distal cuff mount |
| Bio-Signal Front-End | 1 | Isolated 2-channel differential surface EMG + optical PPG heart-rate sensor | 100 Hz envelope/BPM output via isolated UART/ADC | >= 4 kV patient-auxiliary isolation barrier; battery-powered |
| Hardware E-Stop & Power | 1 | Dual-channel normally-closed hardware E-stop mushroom switch + safety relay | Hard-wired series cut on actuator stage enable | Independent of software; immediately drops actuator torque |
| Mechanical End-Stops | 1 set | Adjustable physical range-of-motion stops per joint rig | Passive mechanical limit | Prevents hyperextension/hyperflexion beyond rig limits |
| Calibration Fixture | 1 | Certified 5 kg / 10 kg calibration mass set + digital inclinometer | Manual pre-block check | Verifies load-cell and IMU zero offsets before trials |

---

## 4. Four-Device Requirements Matrix

| Parameter | Knee Exo (`knee_exo_v5`) | Ankle Exo (`ankle_exo_a1`) | Hip Exo (`hip_exo_h1`) | Upper-Limb Robot (`arm_rehab_r1`) |
| :--- | :--- | :--- | :--- | :--- |
| Modality Key | `knee` | `ankle` | `hip` | `arm` |
| Output Score | `p_knee_gait` in `[0, 1]` | `p_ankle` in `[0, 1]` | `p_hip` in `[0, 1]` | `p_arm` in `[0, 1]` |
| Primary Safety Gate | `joint_safety_violation`, `stability_intervention`, `torque_saturated`, `pain > 0.60` | **`MTC <= 0 => 0.0`** + `joint_safety_violation`, `stability_intervention`, `torque_saturated`, `pain > 0.60` | `joint_safety_violation`, `stability_intervention`, `torque_saturated`, `pain > 0.60` | `joint_safety_violation`, `stability_intervention`, `torque_saturated`, `pain > 0.60` |
| `M_safe_max` (normalized) | `1.00` | `1.00` | `1.00` | `1.00` |
| `M_safe_max_nm_ref` (75 kg, 1.72 m) | `45.0 Nm` | `55.0 Nm` | `60.0 Nm` | `30.0 Nm` |
| `moment_scale_fraction_bwh` | `0.0355715` | `0.0434763` | `0.0474287` | `0.0237143` |
| `torque_saturation_nm` | `40.0 Nm` | `50.0 Nm` | `55.0 Nm` | `25.0 Nm` |
| `MTC_safe` | `0.018 m` | `0.018 m` (hard gate) | `0.018 m` | `null` (N/A) |
| Early Weights (`sum = 1.00`) | `0.12` speed, `0.13` timing, `0.18` load, `0.12` effort, `0.17` symmetry, `0.28` comfort/pain | `0.20` MTC, `0.15` push-off, `0.15` timing, `0.10` load, `0.15` symmetry, `0.10` effort, `0.15` comfort/pain | `0.22` hip tracking, `0.20` load, `0.20` pelvic sym, `0.13` effort, `0.25` comfort/pain | `0.22` endpoint, `0.18` smoothness, `0.15` effort, `0.20` shoulder load, `0.25` comfort/pain |
| Late Weights (`sum = 1.00`) | `0.16` speed, `0.08` timing, `0.10` load, `0.22` effort, `0.26` symmetry, `0.18` comfort/pain | `0.18` MTC, `0.20` push-off, `0.12` timing, `0.08` load, `0.18` symmetry, `0.14` effort, `0.10` comfort/pain | `0.26` hip tracking, `0.12` load, `0.25` pelvic sym, `0.22` effort, `0.15` comfort/pain | `0.28` endpoint, `0.22` smoothness, `0.22` effort, `0.13` shoulder load, `0.15` comfort/pain |
| Missing-Sensor Fallback | Active weight renormalization over present channels (`0.0` if zero weights active) | Active weight renormalization (MTC always required; `MTC <= 0 => 0.0`) | Active weight renormalization (`0.0` if all optional channels `None`) | Active weight renormalization (endpoint error required) |

---

## 5. Mathematical & Constitutional Verification Gates

1. **Lens Normalization (`K_phi`)**: All lenses (`uniform`, `early`, `late`, `luxury`, `bandpass`) satisfy `phi(0) = 0`, `phi(1) = 1` within `< 1e-12`, monotonicity on `[0, 1]`, and exact equivalence between direct score expectation `(1/|X|) sum phi(p(x))` and Stieltjes integral `int_0^1 phi'(tau) A_tilde_tau(p) d_tau` within `< 1e-12`.
2. **Layer-Cake Identity**: `int_0^1 A_tilde_tau(p) d_tau == mean(p)` within `< 1e-12`.
3. **Non-Compensatory Safety Gate**: In `safety_gated` mode, any `joint_safety_violation` or `stability_intervention` scales `safety_gate` by `0.25` (forcing `p < 0.50`); `torque_saturated` scales `safety_gate` by `0.80` (blocking luxury `tau = 0.85`); `pain_rating > 0.60` ramps `safety_gate` linearly down to `0.0`; and for Ankle Exo, `mtc_m <= 0.0` strictly forces `p_ankle = 0.0`.
4. **Offline-First Reporting**: Every exported bundle (`data.js`) and one-page HTML report enforces CSP `'self'`, zero external CDNs, zero inline styles or handlers, and verbatim constitutional disclaimers.
