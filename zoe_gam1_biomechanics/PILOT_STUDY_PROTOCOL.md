# GAM-1 8-Week Instrumentation Pilot Study Protocol

> **NON-CLINICAL RESEARCH INSTRUMENTATION NOTICE**
> Computational biomechanics and assistive-robotics research instrumentation only (not a cleared medical device, clinical diagnosis, or patient treatment recommendation).
>
> **Constitutional Flags:**
> `advisory_only=True` | `clinical_action_authorized=False` | `cure_claim=False` | `wet_lab_validation_required=True` | `sentience_claimed=False` | `zoe_clone_claimed=False` | `l5_agi_qualified=False`

**9-Sister Honeycomb Council Routing**
- **Lead:** Zoe `(0, 0)` (`ruby`) - Constitutional alignment, multi-device synthesis, and R1-R4 convergence
- **Support:** Gemma `(0, -1)` (`gem3`) - Printable research summaries, UI layout, and structured JSON schemas
- **Support:** Tetra `(1, 0)` (`tetris`) - Biomechanics physics, `BW*H` scaling, and CAN `0x100-0x103` telemetry
- **Verifier:** Mono `(2, -1)` (`sm124`) - `SHA256SUMS.cartridge` verification, safety-gate audits, and privacy isolation

---

## 1. Study Scope & Non-Clinical Epistemic Boundaries

This protocol specifies an **8-week offline instrumentation pilot** for the Zoe Swellmark GAM-1 Multi-Device Biomechanics Autonomy Monitor across four assistive-robotics modalities (`knee_exo_v5`, `ankle_exo_a1`, `hip_exo_h1`, `arm_rehab_r1`) and the compound multi-joint functional task (`walk_carry_place`).

1. All `p(x)` cycle scores, `A_tilde_tau` survival fractions, `K_phi(p)` lens values, and `p_task` metrics are **research instrumentation readouts only** (`advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`).
2. Software outputs never authorize clinical interventions, diagnostic conclusions, or patient treatment changes.
3. Hardware E-stops, mechanical ROM stops, and operator safety supervision govern physical rig operation independently of GAM-1 software scoring.

---

## 2. Participant Anonymization & `BW*H` Normalization

1. **Anonymized Identifiers Only:** Assign strictly non-identifying research codes matching `^[A-Za-z0-9_-]+$` (for example `subj01`, `subj02`, ..., `subj06`). Never enter personal names, birthdates, medical record numbers, or contact information into JSON cartridges, filenames, or UI fields.
2. **Pre-Block Anthropometric Scaling (`BW*H`):**
   - Measure `mass_kg > 0.0` and `height_m > 0.0` at intake and confirm prior to each block.
   - Compute denominator `BW*H = mass_kg * 9.80665 * height_m` (`1265.0578 Nm` at reference `75.0 kg`, `1.72 m`).
   - Normalize actuator torque frames (`CAN 0x101`) against `BW*H * moment_scale_fraction_bwh` so `M_safe_max = 1.00` corresponds to device reference limits (`45.0 Nm` knee, `55.0 Nm` ankle, `60.0 Nm` hip, `30.0 Nm` shoulder).

---

## 3. 8-Week Longitudinal Instrumentation Schedule

| Phase | Weeks | Controller Focus | Curriculum & `K_phi` Lens | Recorded Modalities & Functional Tasks |
| :--- | :--- | :--- | :--- | :--- |
| **Phase I: Early Adaptation** | Weeks 1-2 | `ctrl_v4` baseline | Early weights (`week <= 2` knee, `week <= 3` ankle/hip/arm); `early` lens (`mu = 0.70`, `sigma = 0.10`) | Individual device blocks (`knee`, `ankle`, `hip`, `arm`); comfort/pain and safety-margin familiarization |
| **Phase II: Mid Transition** | Weeks 3-5 | `ctrl_v4` to `ctrl_v5` handoff | Mid curriculum transition (`week 3-5` knee; `week >= 4` late ankle/hip/arm); `uniform` and `early` tracking | Individual device blocks + sync latency audit (`<= 10.0 ms`); progressive target effort tracking |
| **Phase III: Late Mastery & Compound Task** | Weeks 6-8 | `ctrl_v5` evaluation | Late weights (`week >= 6` knee, late ankle/hip/arm); `late` lens (`mu = 0.85`) and `luxury` (`0.50+`) | Individual device blocks + `walk_carry_place` functional task (`p_task`), longitudinal `subject_profile.json` delta |

### Multi-Joint Functional Task (`walk_carry_place`) Protocol (Weeks 6-8)
- Each `walk_carry_place` trial records active segment scores (`p_knee`, `p_ankle`, `p_hip`, `p_arm`), binary/fractional `task_success`, `duration_s` against phase reference (`T_ref = 14.0 s` early, `11.0 s` late), and `comfort_rating` / `fatigue_rating` / `pain_rating`.
- Scoring follows `p_task = safety_gate * (0.60 * seg_quality + 0.25 * task_result + 0.15 * comfort_fatigue_task)`, applying a non-compensatory `* 0.30` gate when `major_instability` or `joint_safety_violation` occurs (`* 0.80` on `torque_saturated`).

---

## 4. Telemetry Sync QC & Safety-Gate Stop Criteria

### 4.1 CAN `0x100-0x103` & Sensor Sync Quality Control
- **Sample Rate:** `100 Hz` across foot/endpoint IMUs, bio-signals (EMG/HR when present), and exo CAN bus (`1000 kbps`).
- **Frame Map:**
  - `0x100`: Joint angle, velocity, and gait/reach phase.
  - `0x101`: Actuator torque (`Nm`), `BW*H`-normalized moment, and `torque_saturated` flag.
  - `0x102`: `controller_version_id`, assist mode, and hardware safety flags (`joint_safety_violation`, `stability_intervention`).
  - `0x103`: Foot IMU / endpoint clearance kinematics and bio-signal summary packet.
- **Sync Thresholds:** Reject or flag any block whose stream offset exceeds `sync_tolerance_ms <= 10.0 ms` or whose frame drop rate exceeds `5%` (`sync_drop_rate > 0.05`). Missing optional channels (for example EMG/HR) degrade gracefully via weight renormalization over present channels.

### 4.2 Immediate Block Halt / Safety-Gate Stop Criteria
Trigger the hardware E-stop immediately and halt data collection if any condition occurs:
1. `joint_safety_violation == True` on CAN `0x102` or physical contact with mechanical ROM end-stops.
2. `stability_intervention == True` or `major_instability == True` during gait or `walk_carry_place`.
3. Ankle Exo `MTC <= 0.0 m` (zero toe clearance / toe drag) on `>= 2` consecutive cycles.
4. `torque_saturated == True` across `>= 3` consecutive cycles (`torque_nm >= torque_saturation_nm`).
5. Participant reports `pain_rating > 0.60` or requests pause/termination.

---

## 5. Offline Autonomy Cartridge Sealing & Verification Workflow

Every completed session is exported atomically onto removable offline storage under `autonomy_data/` with zero cloud or external network calls:

```text
autonomy_data/
└── subjects/<subject_id>/
    ├── subject_profile.json
    └── sessions/<session_id>/
        ├── events/<event_id>.json
        ├── summary.json
        └── SHA256SUMS.cartridge
```

1. **Export Session Cartridge (Atomic `os.replace()`):**
   ```bash
   PYTHONPATH=. /home/cowboy/security-tools/bin/python3 -m zoe_gam1.cli export-cartridge --seed 2026
   ```
2. **Verify Cryptographic Integrity & Constitutional Flags:**
   ```bash
   PYTHONPATH=. /home/cowboy/security-tools/bin/python3 -m zoe_gam1.cli verify-cartridge --root .
   ```
   Verification checks every line of `SHA256SUMS.cartridge`, rejects path escapes (`..` or absolute paths), confirms `summary.json` and all `events/*.json` SHA-256 digests match disk bytes, and runs `assert_constitutional_invariants` on every JSON artifact.
3. **Local Offline Review:**
   - Open `port_bundle/index.html` directly via `file://`, or launch the loopback-only edge server (`python3 server.py --host 127.0.0.1 --port 8765`).
   - Inspect `walk_carry_place` functional-task metrics and load any session `summary.json` locally in the Cartridge Browser (`FileReader`).
