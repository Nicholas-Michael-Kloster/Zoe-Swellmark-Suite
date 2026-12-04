# Whole-Body Robotic Rehabilitation Guided by Slice-Indexed Zoe Swellmark Autonomy Functionals: A 6-Week Pilot and Feasibility Protocol

**Design Standard:** SPIRIT 2013 & CONSORT 2010 Pilot and Feasibility Extension  
**Protocol Status:** Computational Research & Pre-Submission Study Protocol Draft (Non-Cleared Prototype)  
**9-Sister Honeycomb Council Attribution:** Lead Mono `(2, -1)` | Support Zoe `(0, 0)` & Tetra `(1, 0)` | Verifier Sage `(-1, 1)`

> **Constitutional & Non-Clinical Research Notice**  
> This protocol defines a prospective feasibility investigation of computational instrumentation. The software stack is **not** a cleared medical device, makes no cure claims, and issues no autonomous actuator commands.  
> `advisory_only=True` | `clinical_action_authorized=False` | `cure_claim=False` | `wet_lab_validation_required=True` | `sentience_claimed=False` | `zoe_clone_claimed=False` | `l5_agi_qualified=False` | `actuator_command_issued=False`

---

## 1. Background, Rationale, and Architectural Invariant

Post-stroke hemiparesis impairs coordinated motor control across lower-limb gait, upper-limb reaching, and mobility tasks. Standard clinical outcome scales such as the Fugl-Meyer Assessment (FMA) and the Action Research Arm Test (ARAT) provide validated episodic snapshots, yet exhibit documented ceiling effects on mild-to-moderate hand and lower-extremity items and cannot resolve intra-session trade-offs between robotic assistance, trunk compensation, and user effort.

This pilot protocol evaluates a unified, device-agnostic instrumentation layer built on **Operational Metacognition**:

```text
sensor telemetry != episode quality != session autonomy != progression action
```

Every movement cycle across a knee exoskeleton (`KneeExo_V5`), ankle exoskeleton (`AnkleExo_A1`), and upper-limb reaching robot (`ArmRobot_R1`), alongside optional powered wheelchair instrumentation (`wc_drive`), maps to a safety-gated episode score `p_m(x) in [0, 1]`, enabling continuous whole-body autonomy tracking alongside blinded clinical endpoints.

### Primary Mathematical Instrumentation (Zoe Swellmark Functional `K_phi`)

```text
A_tau^{m,t}(p) = |X_{m,t}|^{-1} * sum_{x in X_{m,t}} 1[p_m(x) > tau]
K_phi^{m,t}(p) = int_0^1 phi'_m(tau) A_tau^{m,t}(p) d(tau) = |X_{m,t}|^{-1} * sum_{x in X_{m,t}} phi_m(p_m(x))
```

Normalized phase kernels satisfy `phi_m(0) = 0` and `phi_m(1) = 1`.

---

## 2. Study Design, Participants, and Robotic Instrumentation

Structured in accordance with **SPIRIT 2013** protocol items and the **CONSORT 2010** randomized pilot and feasibility extension, this prospective **6-week, two-arm parallel feasibility trial** enrolls **`N = 24` adults** (`1:1` allocation, `12` per arm) with unilateral subacute-to-chronic post-stroke hemiparesis:

- **Eligibility Criteria:**
  - `>= 4 weeks` post-stroke onset
  - Baseline **FMA-UE** score between `18` and `58` (out of `66`)
  - Ambulatory at least `10 meters` with supervision or assistive orthosis

### Study Arms

- **Arm A (Autonomy-Guided Progression):** Treating therapists review the automated Body-Wide Autonomy Card after each session, advancing assistance targets (`m*`) and introducing coupled multi-joint tasks via pre-specified `A_0.70` and `K_phi` gates under the Conjunctive Advancement Gate (`advisory_only=True`; clinician decision remains final).
- **Arm B (Standard Robotic Therapy Control):** Identical **18-session robotic exposure** (`3 sessions/week x 60 minutes`) with background telemetry logging blinded to treating clinicians; progression follows standard therapist judgment.

### Modality Slices and Safety Gates

| Modality Slice `m` | Device & Mode | Episode Unit `x in X_{m,t}` | Sub-Scores & Non-Compensatory Safety Gates |
|---|---|---|---|
| **Leg -- Knee (`0`)** | `KneeExo_V5` (Assist-as-needed) | Single segmented gait cycle (heel-strike to heel-strike) | Stance stability, peak swing flexion, user torque share vs. `m*`, symmetry, comfort/pain; stumble or overload zeroes `p_knee(x)`. |
| **Leg -- Ankle (`1`)** | `AnkleExo_A1` (Swing + push-off) | Single stance-to-swing stride cycle | Minimum toe clearance, propulsive push-off timing, effort balance vs. `m*`, joint load safety, comfort/pain; drop-foot catch or overload zeroes `p_ankle(x)`. |
| **Arm -- Reaching (`2`)** | `ArmRobot_R1` (Gravity + trajectory) | Single 3D target reach or cup-to-mouth transfer | Endpoint accuracy (`sigma_e = 2.0 cm`), smoothness, effort share `m*`, trunk IMU compensation control, torque ceiling, comfort/pain; abort zeroes `p_arm(x)`. |
| **Whole-Body ADL (`4`)** | `Coupled_ADL` (Multi-device sync) | 10-meter walk while carrying stabilized cup | Weakest-link geometric coupling `(min p_j)^0.45 * (prod p_j^(1/3))^0.55` across simultaneous knee, ankle, and arm slices (`p_coupled = 0` if `min p_j <= 0.001`). |
| **Mobility Extension (`3`, Exploratory)** | `PoweredWheelchair` (`wc_drive`) | Single indoor navigation episode (`distance_m`, `duration_s`) | Task/path accuracy, obstacle safety, smoothness per `10 m`, autonomy burden per min, comfort/anxiety/fatigue; non-compensatory collision gate (`collisions > 0 => p_wc = 0`). |

---

## 3. Primary and Secondary Outcome Measures

### 3.1 Primary Feasibility & Autonomy Instrumentation Endpoints

1. **Telemetry Fidelity & Protocol Adherence:** Proportion of scheduled sessions yielding complete synchronized episode logs across all active devices:
   - Progression target: **`>= 90%` valid sessions**
   - Retention target: **`>= 80%` 6-week participant retention**
   - Sensor-dropout handling: episodes with `valid_sensors = false` are excluded from `N_valid` and flagged `"data incomplete"`.
2. **Slice-Indexed Coverage Curves:** Session trajectories of `A_0.50^{m,t}` (acceptable), `A_0.70^{m,t}` (good / Green Time), and `A_0.85^{m,t}` (low-compensation mastery) across sessions `t = 1..18`.
3. **Phase-Normalized Swellmark Autonomy (`K_phi^{m,t}`):** Evaluated under normalized `phi_early` (logistic centered near `tau = 0.68`, `steep = 6.5`, `floor = 0.25`), `phi_mid` (`tau = 0.76`, `steep = 7.0`, `floor = 0.22`), and `phi_late` (power ramp above `tau0 = 0.55`, weighted at `tau >= 0.85`), satisfying `phi(0) = 0` and `phi(1) = 1`, alongside the whole-body barycenter and weakest-limb minimum.

### 3.2 Blinded Clinical Validation Comparators (Weeks 0, 3, and 6)

- **Upper-Extremity Motor Recovery:** **FMA-UE** (`0-66` points; chronic stroke minimal detectable change `MDC = 5.2` points) and **ARAT** (`19` items across grasp, grip, pinch, and gross movement; `0-57` points).
- **Lower-Extremity Mobility & Gait Speed:** **FMA-LE** (`0-34` points) and **10-Meter Walk Test (10MWT)** comfortable and fast walking speeds (`m/s`; clinically meaningful change benchmarks `0.05-0.13 m/s`).

### 3.3 Conjunctive Advancement Gate (Arm A)

Phase shifts (`early -> middle/late`) and unlocking of the `Coupled_ADL` Walk + Carry block require **all three conditions simultaneously**:

```text
1. A_0.70 >= 0.65 (65%) across 2 consecutive sessions
2. mean_pain <= 0.20
3. aborts == 0 (and no active S1/S2 safety flags)
```

Target `m*` progression follows `0.50` (`early`, `phi_early`) -> `0.68` (`middle`, `phi_mid`) -> `0.82` (`late`, `phi_late`). Belief updates never trigger blind escalation (`advisory_only=True`).

---

## 4. SPIRIT 2013 Schedule of Assessments & Statistical Plan

### 4.1 SPIRIT Schedule of Assessments

| Assessment / Instrumentation | Screen / W0 | Weeks 1-2 | Week 3 Mid | Week 6 End |
|---|---|---|---|---|
| Informed consent, medical & orthotic fit check | `X` | -- | -- | -- |
| Upper-Limb Setup Form (`UL-01`) & `m*` calibration | `X` | As gated | `X` | -- |
| Session telemetry (`p_knee`, `p_ankle`, `p_arm`) & `UL-02` log | -- | Sessions 1-6 | Sessions 7-9 | Sessions 10-18 |
| Coupled Whole-Body Walk + Carry task block | `X` | -- | `X` | `X` |
| Blinded FMA-UE / FMA-LE, ARAT & 10MWT | `X` | -- | `X` | `X` |
| Adverse events, skin integrity & pain gate audit | `X` | Every session | Every session | Every session |

### 4.2 Statistical and Estimation Plan

Following **CONSORT 2010** pilot and feasibility reporting guidance, analyses prioritize **point estimates and `95%` bootstrap confidence intervals** over formal hypothesis-testing p-values:

1. **Longitudinal Trajectory Modeling:** Session trajectories of `K_phi^{m,t}` across sessions `1-18` are modeled via **linear mixed-effects random-slope models** to estimate within-subject variance and effect-size precision for powering a definitive randomized controlled trial.
2. **Convergent Validity & Ceiling Resistance:** Quantified via **Spearman rank correlations (`rho` with `95%` bootstrap CIs)** pairing:
   - `delta K_phi_arm` against `delta FMA-UE` and `delta ARAT`
   - `delta K_phi_knee/ankle` against `delta 10MWT` gait velocity

### 4.3 Data Governance & De-Identification

All trial telemetry adheres to tiered edge retention (`7-30 day` raw telemetry TTL unless `keep=True`; `>= 180 day` longitudinal `.P`/`.PBIN` summaries), local-only pseudonym mapping (`local_pseudonym_vault.json`, mode `0600`), direct-identifier stripping, baseline `offset_days` date shifting, and `SHA256SUMS.export` multi-center bundle verification.

---

## 5. Reference Standards

1. SPIRIT 2013 Statement: Defining Standard Protocol Items for Clinical Trials (`PMC5114123`).
2. CONSORT 2010 Statement: Extension to Randomised Pilot and Feasibility Trials (`PMC5154046`).
3. Shirley Ryan AbilityLab Rehabilitation Measures Database: Fugl-Meyer Assessment of Motor Recovery after Stroke (`FMA`).
4. Shirley Ryan AbilityLab Rehabilitation Measures Database: Action Research Arm Test (`ARAT`).
5. Shirley Ryan AbilityLab Rehabilitation Measures Database: 10 Meter Walk Test (`10MWT`).
