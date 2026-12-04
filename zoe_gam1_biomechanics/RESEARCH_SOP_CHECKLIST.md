# GAM-1 Research Standard Operating Procedure (SOP) & Checklist

> **NON-CLINICAL RESEARCH INSTRUMENTATION NOTICE**
> Computational biomechanics and assistive-robotics research instrumentation only (not a cleared medical device, clinical diagnosis, or patient treatment recommendation).
>
> Constitutional Flags:
> `advisory_only=True` | `clinical_action_authorized=False` | `cure_claim=False` | `wet_lab_validation_required=True` | `sentience_claimed=False` | `zoe_clone_claimed=False` | `l5_agi_qualified=False`

---

## 1. Pre-Session Research Lab Setup Form

Complete and verify all fields prior to powering any actuator stage. Use anonymized research participant codes ONLY (`subj01`, `subj02`, ...; never record personal names or third-party identifiers).

| Field | Entry / Measured Value | Verification Rule |
| :--- | :--- | :--- |
| Anonymized Participant Code | `____________________` (e.g., `subj01`) | Zero personal names or PII |
| Session Identifier & Week | `____________________` (e.g., `wk1_ctrl_v4`) | Matches protocol schedule |
| Device Profile ID | `[ ] knee_exo_v5  [ ] ankle_exo_a1  [ ] hip_exo_h1  [ ] arm_rehab_r1` | Matches `devices/*.json` |
| Controller Version | `[ ] ctrl_v4  [ ] ctrl_v5` | Verified on CAN `0x102` |
| Participant Mass (`mass_kg`) | `________ kg` (must be `> 0.0`) | Calibrated scale reading |
| Participant Height (`height_m`) | `________ m` (must be `> 0.0`) | Stadiometer measurement |
| Computed `BW*H` Denominator | `________ Nm` (`mass_kg * 9.80665 * height_m`) | Reference: `1265.0578 Nm` at `75 kg, 1.72 m` |
| Device Torque Limit (`M_safe_max_nm`) | `________ Nm` (`BW*H * moment_scale_fraction_bwh`) | Knee 45, Ankle 55, Hip 60, Arm 30 (at ref) |
| Mechanical End-Stops Verified | `[ ] PASS  [ ] FAIL (HOLD)` | Physical ROM stops locked |
| Hardware E-Stop Loop Tested | `[ ] PASS  [ ] FAIL (HOLD)` | Pressing E-stop drops torque to 0 Nm |
| CAN `0x102` Heartbeat (`100 Hz`) | `[ ] PASS  [ ] FAIL (HOLD)` | Zero bus-off / framing errors |
| Foot / Endpoint IMU Zeroing | `[ ] PASS  [ ] FAIL (HOLD)` | Static gravity vector & zero-clearance ref |
| EMG / PPG Isolation & Signal Check | `[ ] PASS  [ ] OPTIONAL_OMITTED` | Missing-sensor fallback allowed if omitted |

---

## 2. Daily Research Block Checklist

### 2.1 Pre-Block Readiness (Before Data Capture)
- [ ] Confirm offline workspace isolation: no external network or cloud upload enabled for raw participant streams.
- [ ] Load exact device calibration profile (`devices/<device_id>.json`) and verify `constitutional` flags (`advisory_only=True`, `clinical_action_authorized=False`).
- [ ] Verify sync clock offset between IMU stream, EMG/HR stream, and CAN `0x100-0x103` is within `sync_tolerance_ms <= 10.0 ms`.
- [ ] Run a 5-second dry sensor check (zero actuator assist) and confirm non-zero, finite telemetry across active channels.
- [ ] Confirm emergency spotter / overhead harness or tabletop mechanical clearance per rig protocol.

### 2.2 During-Block Safety-Gate Stop Criteria
Immediately trigger hardware E-stop and halt the research block if ANY of the following occur:
- [ ] `joint_safety_violation == True` on CAN `0x102` or mechanical limit contact.
- [ ] `stability_intervention == True` (participant stumble, loss of balance, or operator physical catch).
- [ ] Repeated `torque_saturated == True` across `>= 3` consecutive cycles (`torque_nm >= torque_saturation_nm`).
- [ ] Participant reports `pain_rating > 0.60` (pain gate threshold) or requests pause/stop.
- [ ] Ankle Exo `MTC <= 0.0 m` (toe drag / zero clearance) on `>= 2` consecutive gait cycles.
- [ ] Telemetry sync dropout exceeds `5%` of expected 100 Hz frames (`sync_drop_rate > 0.05`).

### 2.3 Post-Block Data Sealing & Verification
- [ ] Collect anonymized session survey (`comfort_rating in [0, 1]`, `pain_rating in [0, 1]`).
- [ ] Run `PYTHONPATH=. /home/cowboy/security-tools/bin/python3 -m zoe_gam1.cli verify-all` to verify lens normalization, layer-cake identity, and safety-gate invariants.
- [ ] Export updated offline bundle (`PYTHONPATH=. /home/cowboy/security-tools/bin/python3 -m zoe_gam1.cli export-bundle`) and archive one-page Markdown/HTML report card.
- [ ] Generate and verify SHA-256 checksums (`sha256sum`) for raw telemetry archive and exported report artifacts.
- [ ] Power down actuator rail, sanitize contact pads/straps, and log rig inspection sign-off (anonymized operator role code only).

---

## 3. One-Page Research Report Template

```markdown
# Zoe Swellmark GAM-1 One-Page Research Report

> **NON-CLINICAL DISCLAIMER:** Computational biomechanics and assistive-robotics research instrumentation only (not a cleared medical device, clinical diagnosis, or patient treatment recommendation).
> Constitutional Flags: advisory_only=True | clinical_action_authorized=False | cure_claim=False | wet_lab_validation_required=True | sentience_claimed=False | zoe_clone_claimed=False | l5_agi_qualified=False

## Session / Cohort Identification
- Scope: <Cohort ctrl_v4 vs ctrl_v5 OR Subject/Session ID>
- Modalities: Knee (`knee_exo_v5`), Ankle (`ankle_exo_a1`), Hip (`hip_exo_h1`), Upper-Limb (`arm_rehab_r1`)
- Cycle Count / Sync QC: <n_cycles>, sync_drop_rate=<rate>, can_frames=<count>

## Body-Wide Autonomy Vector R = (K_phi^knee, K_phi^ankle, K_phi^hip, K_phi^arm)
- Lens `late` (mu=0.85): R_v4 = (...), R_v5 = (...), Delta(v5 - v4) = (...)
- Bottleneck Device: <min_device> (min_k_phi=<value>, mean_k_phi=<value>, L2=<value>)

## Threshold Coverage A_tilde_tau(p) & Layer-Cake Check
| Device | Mean p | A~_0.50 | A~_0.70 | A~_0.85 | K_phi(early) | K_phi(late) | K_phi(luxury) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| knee | ... | ... | ... | ... | ... | ... | ... |
| ankle | ... | ... | ... | ... | ... | ... | ... |
| hip | ... | ... | ... | ... | ... | ... | ... |
| arm | ... | ... | ... | ... | ... | ... | ... |

## Safety & Verification Notes
- Safety violations observed: <count>
- Torque-saturated cycles observed: <count>
- Layer-cake integral check |int_0^1 A~_tau d_tau - mean(p)| < 1e-12: PASS
```
