# EDGE_CORE_SPEC.md: Zero-Dependency C99 & Rust Edge Scoring Core (`edge_core/`)

> **Constitutional & Non-Clinical Instrumentation Notice:**
> Computational biomechanics and assistive-robotics research instrumentation only (not a cleared medical device, clinical diagnosis, or patient treatment recommendation).
> `advisory_only = True` | `clinical_action_authorized = False` | `cure_claim = False` | `wet_lab_validation_required = True` | `sentience_claimed = False` | `zoe_clone_claimed = False` | `l5_agi_qualified = False`

**9-Sister Honeycomb Council Routing (Milestones M5 & M7)**
- **Lead:** Tosi `(1, -1)` (`atari`) - Bare-metal C99 & Rust edge core compilation, zero-heap `AUTOCON` CLI, and deterministic binary execution
- **Support:** Sage `(-1, 1)` (`hat`) - IEEE-754 `f64` / `double` numerical parity (`< 1e-12`), Cody rational Chebyshev `erf(x)`, 16-pt Gauss-Legendre `compute_K_phi`, and 3-phase `p_arm` weights
- **Verifier:** Mono `(2, -1)` (`sm124`) - `NaN`/`Inf` rejection, zero-heap/zero-external-dependency audit, SHA-256 cartridge verification, constitutional framing, and hygiene compliance
- **Coordinator:** Zoe `(0, 0)` (`ruby`) - Multi-device, functional-task, and CP/M-spirit format alignment

---

## 1. Overview & Mathematical Parity Guarantees

The `edge_core/` subsystem provides standalone, zero-external-dependency **C99** (`edge_core/c/`) and **Rust edition 2021** (`edge_core/rust/`) implementations of the Zoe Swellmark GAM-1 Biomechanics Autonomy Monitor scoring equations. Both implementations use IEEE-754 64-bit floating-point arithmetic (`double` / `f64`) and match the reference Python engine (`zoe_gam1/`) to `< 1e-12` (typically `< 1e-15`):

1. **Universal Ruler (`A_tau`, `A_tilde_tau`, `phi`, `phi_prime`, `K_phi`, `exact_stieltjes_k_phi`, `exact_staircase_integral`):**
   - Lenses: `uniform`, `early` (Gaussian CDF antiderivative, `mu = 0.70, sigma = 0.10`), `late` (Gaussian CDF antiderivative, `mu = 0.85, sigma = 0.10`), `luxury` (hinged convex exponent `2.75` above `0.50`), and `bandpass` (smoothstep ramp on `[0.55, 0.85]`).
   - Rust implements `erf_f64(x)` in pure `f64` using W. J. Cody's 3-regime rational Chebyshev approximation (`< 1e-15` accuracy, zero external crates).
2. **Knee Exo (`p_knee_gait`):**
   - Weekly curriculum (`week <= 2` early, `3 <= week <= 5` mid/standard, `week >= 6` late), 6 channels (`perf_score`, `assist_timing_score`, `load_safety_score`, `effort_score`, `symmetry_score`, `comfort_pain_score`), missing-channel weight renormalization, and non-compensatory `safety_gated` / `pure_linear` modes.
3. **Ankle Exo (`p_ankle`):**
   - Weekly curriculum (`week <= 3` early, `week >= 4` late), 7 channels (`0.20 + 0.15 + 0.15 + 0.10 + 0.15 + 0.10 + 0.15 = 1.00` early; `0.18 + 0.20 + 0.12 + 0.08 + 0.18 + 0.14 + 0.10 = 1.00` late), and the hard `MTC <= 0 => 0` rule (`mtc_score = 0.0` always; `safety_gate = 0.0` in `safety_gated` mode).
4. **Upper-Limb Assistive Robot (`p_arm`):**
   - Weekly curriculum (`week <= 3` early, `week >= 4` late), 6 channels (`0.25 + 0.15 + 0.15 + 0.15 + 0.10 + 0.20 = 1.00` early, `target_effort = 0.42`; `0.30 + 0.15 + 0.20 + 0.15 + 0.10 + 0.10 = 1.00` late, `target_effort = 0.58`), `endpoint_error_cm` / `endpoint_error_m`, `user_force_share` / `active_effort_ratio`, and legacy `task_success` absent fallback (`exp(-err_cm / sigma_err_cm)` when `task_success` is absent vs `0.5 * succ + 0.5 * exp(-err_cm / sigma_err_cm)` when present).
5. **Multi-Joint Functional Task (`p_task`, `walk_carry_place`):**
   - Weights `0.60 seg_quality + 0.25 task_result + 0.15 comfort_fatigue_task = 1.00`, curriculum `t_ref_s` (`14.0` early `week <= 3`, `11.0` late `week >= 4`, `12.0` default), and `major_instability` / `joint_safety_violation` `* 0.30` gate.
6. **Strict `NaN`/`Inf` & Weight Validation:**
   - Missing optional inputs use explicit presence tags (`gam1_opt_t { int present; double value; }` in C99, `Option<f64>` in Rust).
   - Non-finite `NaN` / `+Inf` / `-Inf` values on any required input, present optional input, or config parameter are rejected cleanly (`valid = 0` / return `0` in C99; `Err(Gam1Error)` in Rust).

---

## 2. Build & Verification Commands (Temporary Build Directory)

Keep `edge_core/` source-clean (compile binaries into `/tmp/gam1_edge_build/` or another temporary scratch directory):

```bash
mkdir -p /tmp/gam1_edge_build

# C99: compile with strict zero-warning flags and run C unit tests
gcc -std=c99 -Wall -Wextra -Werror -O2 \
  edge_core/c/gam1_scorer.c edge_core/c/test_gam1_c.c \
  -lm -o /tmp/gam1_edge_build/gam1_c_test
/tmp/gam1_edge_build/gam1_c_test

# Rust (std-only, edition 2021): compile & run Rust unit tests
/home/cowboy/.cargo/bin/rustc --edition 2021 -O --test \
  edge_core/rust/gam1_scorer.rs -o /tmp/gam1_edge_build/gam1_rust_test
/tmp/gam1_edge_build/gam1_rust_test

# Rust parity binary
/home/cowboy/.cargo/bin/rustc --edition 2021 -O \
  edge_core/rust/gam1_scorer.rs -o /tmp/gam1_edge_build/gam1_rust_parity

# Zero-heap C99 AUTOCON CLI (compiled binary at edge_core/c/autocon)
gcc -std=c99 -Wall -Wextra -Werror -O2 \
  edge_core/c/autocon.c -lm -o edge_core/c/autocon
```

---

## 3. C99 API Reference (`edge_core/c/gam1_scorer.h`)

### Core Types
- `typedef struct { int present; double value; } gam1_opt_t;`
  - Constructors: `gam1_opt_none(void)`, `gam1_opt_some(double value)`
- `typedef enum { GAM1_SAFETY_GATED = 0, GAM1_SAFETY_PURE_LINEAR = 1 } gam1_safety_mode_t;`
- `typedef enum { GAM1_LENS_UNIFORM = 0, GAM1_LENS_EARLY = 1, GAM1_LENS_LATE = 2, GAM1_LENS_LUXURY = 3, GAM1_LENS_BANDPASS = 4 } gam1_lens_t;`

### Accessible Volume & `K_phi` Functions
All functions return `1` on success and `0` on invalid input (`NULL` pointer, invalid enum, or `NaN`/`Inf`):
- `int gam1_clamp01(double value, double *out);`
- `int gam1_accessible_volume(const double *scores, size_t n, double tau, size_t *out_count);` (`A_tau`)
- `int gam1_normalized_accessible_volume(const double *scores, size_t n, double tau, double *out_ratio);` (`A_tilde_tau`)
- `int gam1_phi(gam1_lens_t lens, double tau, double *out_phi);`
- `int gam1_phi_prime(gam1_lens_t lens, double tau, double *out_phi_prime);`
- `int gam1_compute_k_phi(const double *scores, size_t n, gam1_lens_t lens, double *out_k_phi);`
- `int gam1_exact_stieltjes_k_phi(const double *scores, size_t n, gam1_lens_t lens, double *out_k_phi);`
- `int gam1_exact_staircase_integral(const double *scores, size_t n, double *out_area);`

### Device & Functional Task Structs and Functions
- **Knee (`p_knee_gait`):**
  - Structs: `gam1_knee_episode_t`, `gam1_knee_config_t`, `gam1_knee_breakdown_t { int valid; double p_exo_gait; double p_control; double p_rehab; double safety_gate; }`
  - Helpers: `gam1_knee_episode_default(double speed_m_s)`, `gam1_knee_config_standard(gam1_safety_mode_t)`, `gam1_knee_config_for_week(int week_of_rehab, gam1_safety_mode_t)`
  - Scorer: `gam1_knee_breakdown_t gam1_score_knee_gait(const gam1_knee_episode_t *episode, const gam1_knee_config_t *config);`
- **Ankle (`p_ankle`):**
  - Structs: `gam1_ankle_episode_t`, `gam1_ankle_config_t`, `gam1_ankle_breakdown_t { int valid; double p_ankle; double safety_gate; double mtc_score; }`
  - Helpers: `gam1_ankle_episode_default(double mtc_m)`, `gam1_ankle_config_early(gam1_safety_mode_t)`, `gam1_ankle_config_late(gam1_safety_mode_t)`, `gam1_ankle_config_for_week(int week_of_rehab, gam1_safety_mode_t)`
  - Scorer: `gam1_ankle_breakdown_t gam1_score_ankle(const gam1_ankle_episode_t *episode, const gam1_ankle_config_t *config);`
- **Upper-Limb (`p_arm`):**
  - Structs: `gam1_arm_episode_t`, `gam1_arm_config_t`, `gam1_arm_breakdown_t { int valid; double p_arm; double safety_gate; }` (`sigma_err_cm = 2.5` corresponds to `sigma_endpoint_m = 0.025`)
  - Helpers: `gam1_arm_episode_default(double endpoint_error_m)`, `gam1_arm_config_early(gam1_safety_mode_t)`, `gam1_arm_config_late(gam1_safety_mode_t)`, `gam1_arm_config_for_week(int week_of_rehab, gam1_safety_mode_t)`
  - Scorer: `gam1_arm_breakdown_t gam1_score_arm(const gam1_arm_episode_t *episode, const gam1_arm_config_t *config);`
- **Functional Task (`p_task`):**
  - Structs: `gam1_task_episode_t`, `gam1_task_config_t`, `gam1_task_breakdown_t { int valid; double p_task; double safety_gate; }`
  - Helpers: `gam1_task_episode_default(void)`, `gam1_task_config_default(gam1_safety_mode_t)`, `gam1_task_config_early(gam1_safety_mode_t)`, `gam1_task_config_late(gam1_safety_mode_t)`, `gam1_task_config_for_week(int week_of_rehab, gam1_safety_mode_t)`
  - Scorer: `gam1_task_breakdown_t gam1_score_task(const gam1_task_episode_t *episode, const gam1_task_config_t *config);`

---

## 4. Rust API Reference (`edge_core/rust/gam1_scorer.rs`)

### Core Types & Functions (`std` only)
- `pub enum SafetyMode { SafetyGated, PureLinear }`
- `pub enum PhiLensKind { Uniform, Early, Late, Luxury, Bandpass }`
- `pub struct Gam1Error(pub &'static str);`
- `pub fn erf_f64(x: f64) -> f64`
- `pub fn clamp01(value: f64) -> Result<f64, Gam1Error>`
- `pub fn accessible_volume(scores: &[f64], tau: f64) -> Result<usize, Gam1Error>`
- `pub fn normalized_accessible_volume(scores: &[f64], tau: f64) -> Result<f64, Gam1Error>`
- `pub fn phi(lens: PhiLensKind, tau: f64) -> Result<f64, Gam1Error>`
- `pub fn phi_prime(lens: PhiLensKind, tau: f64) -> Result<f64, Gam1Error>`
- `pub fn compute_k_phi(scores: &[f64], lens: PhiLensKind) -> Result<f64, Gam1Error>`
- `pub fn exact_stieltjes_k_phi(scores: &[f64], lens: PhiLensKind) -> Result<f64, Gam1Error>`
- `pub fn exact_staircase_integral(scores: &[f64]) -> Result<f64, Gam1Error>`
- Device & Functional Task structs and scorers:
  - `GaitCycleEpisode`, `RehabScoringConfig`, `CycleScoreBreakdown`, `score_knee_gait`
  - `AnkleCycleEpisode`, `AnkleScoringConfig`, `AnkleScoreBreakdown`, `score_ankle_cycle`
  - `ArmTrialEpisode`, `ArmScoringConfig`, `ArmScoreBreakdown`, `score_arm_cycle`
  - `FunctionalTaskEpisode`, `FunctionalTaskConfig`, `FunctionalTaskBreakdown`, `score_functional_task`

---

## 5. `--parity` Line-Based `stdin` / `stdout` Protocol

Both `/tmp/gam1_edge_build/gam1_c_test --parity` and `/tmp/gam1_edge_build/gam1_rust_parity --parity` read whitespace-separated records from `stdin` (blank lines and `#` comment lines are skipped) and write one response line per record to `stdout`.

### Token Conventions
- `safety_mode`: `safety_gated` | `pure_linear`
- `lens_name`: `uniform` | `early` | `late` | `luxury` | `bandpass`
- Booleans: `0` | `1`
- Optional floats: `none` when absent, otherwise IEEE decimal/scientific literal (`nan`, `inf`, `-inf` are accepted by the parser and rejected by the validator with `ERR ...`)
- Output floats: `%.17g` in C99 and `{:.17}` in Rust (full IEEE-754 64-bit precision)

### Commands & Output Formats

1. **`KNEE` (16 tokens total):**
   ```text
   KNEE <week> <safety_mode> <speed_m_s> <target_speed_m_s> <step_len_paretic_m> <step_len_nonparetic_m> <symmetry_index_override> <peak_knee_moment_norm> <joint_safety_violation> <user_effort_proxy> <phase_error_norm> <torque_saturated> <comfort_rating> <pain_rating> <stability_intervention>
   ```
   Uses `curriculum_for_week(week, safety_mode)`.
   Output: `OK <p_exo_gait> <p_control> <p_rehab> <safety_gate>` or `ERR <reason>`

2. **`ANKLE` (17 tokens total):**
   ```text
   ANKLE <week> <safety_mode> <mtc_m> <push_off_power_ratio> <dorsi_phase_error_norm> <plantar_phase_error_norm> <peak_ankle_moment_norm> <joint_safety_violation> <step_len_paretic_m> <step_len_nonparetic_m> <symmetry_index_override> <user_effort_proxy> <torque_saturated> <comfort_rating> <pain_rating> <stability_intervention>
   ```
   Uses `curriculum_for_week(week, safety_mode)`.
   Output: `OK <p_ankle> <safety_gate>` or `ERR <reason>`

3. **`ARM` (16 tokens total):**
   ```text
   ARM <week> <safety_mode> <endpoint_error_m> <endpoint_error_cm> <task_success> <jerk_norm> <active_effort_ratio> <user_force_share> <compensation_score> <peak_shoulder_moment_norm> <joint_safety_violation> <torque_saturated> <comfort_rating> <pain_rating> <stability_intervention>
   ```
   Uses `curriculum_for_week(week, safety_mode)`.
   Output: `OK <p_arm> <safety_gate>` or `ERR <reason>`

4. **`TASK` (16 tokens total):**
   ```text
   TASK <week> <safety_mode> <p_knee> <p_ankle> <p_hip> <p_arm> <task_success> <duration_s> <reference_duration_s> <comfort_rating> <fatigue_rating> <pain_rating> <major_instability> <joint_safety_violation> <torque_saturated>
   ```
   Uses `curriculum_for_week(week, safety_mode)` (`t_ref_s = 14.0` for `week <= 3`, `11.0` for `week >= 4`, overridden if `reference_duration_s` is present).
   Output: `OK <p_task> <safety_gate>` or `ERR <reason>`

5. **`LENS` (3 tokens total):**
   ```text
   LENS <lens_name> <tau>
   ```
   Output: `OK <phi> <phi_prime>` or `ERR <reason>`

6. **`VOLUME` (`4 + n` tokens total, `n >= 0`):**
   ```text
   VOLUME <lens_name> <tau> <n> <s_0> <s_1> ... <s_{n-1}>
   ```
   Output: `OK <A_tau> <A_tilde_tau> <K_phi> <exact_stieltjes_k_phi> <exact_staircase_integral>` or `ERR <reason>`

7. **`ARM_PHASE` (16 tokens total, Addendum #2 3-phase `score_arm_reach`):**
   ```text
   ARM_PHASE <phase> <safety_mode> <endpoint_error_m> <endpoint_error_cm> <task_success> <jerk_norm> <active_effort_ratio> <user_force_share> <compensation_score> <peak_shoulder_moment_norm> <joint_safety_violation> <torque_saturated> <comfort_rating> <pain_rating> <stability_intervention>
   ```
   `phase`: `0`/`early`, `1`/`middle`/`mid`, `2`/`late`.
   Output: `OK <value> <comp0> <comp1> <comp2> <comp3> <comp4> <comp5>` or `ERR <reason>`

8. **`KPHI_CALLBACK` (`3 + n` tokens total, Addendum #2 `compute_K_phi` + `compute_A_tau`):**
   ```text
   KPHI_CALLBACK <lens_name> <n> <s_0> ... <s_{n-1}>
   ```
   Output: `OK <compute_K_phi> <A_tilde_0.50> <A_tilde_0.70> <A_tilde_0.85>` or `ERR <reason>`

---

## 6. Addendum #2 Embedded API (`C99` & `Rust` `embedded` Module)

Preserves 100% backward compatibility with M5's `gam1_*` C99 API and Rust root structs while exposing the exact Addendum #2 embedded types and functions:

### Core Score & NaN-Safe Clamp
- `AutonomyScore { double value; double components[8]; int n_components; }` (Rust: `AutonomyScore { pub value: f64, pub components: [f64; 8], pub n_components: usize }`)
- `double clamp01(double x)` (C99) / `embedded::clamp01(x: f64) -> f64` (`clamp01_nan_safe` at Rust root): returns `0.0` on `NaN` or `<= 0.0`, `1.0` on `>= 1.0`, else `x`.

### NAN-Safe Episode Structs & Scorers
- `KneeGaitCycle` + `score_knee_gait_cycle` (`n_components = 6`)
- `AnkleGaitCycle` + `score_ankle_gait_cycle` (`n_components = 7`, hard `mtc_m <= 0 => 0.0`)
- `ArmReachEpisode` + `score_arm_reach` (`n_components = 6`, 3 phases: `0=early` `[0.25, 0.15, 0.15, 0.15, 0.10, 0.20]` `m*=0.42`, `1=middle` `[0.28, 0.17, 0.18, 0.15, 0.10, 0.12]` `m*=0.67`, `2=late` `[0.30, 0.15, 0.20, 0.15, 0.10, 0.10]` `m*=0.58`)
- `FunctionalTaskEpisode` (in `embedded::FunctionalTaskEpisode` / `FunctionalTaskCycle` alias in Rust) + `score_functional_task` (`n_components = 3`, `NAN`-safe segment & comfort/fatigue means, `major_instability * 0.30`)
- Per-component scorers:
  - `score_knee_speed`, `score_knee_timing`, `score_knee_load_safety`, `score_knee_effort`, `score_knee_symmetry`, `score_comfort_pain`
  - `score_ankle_mtc`, `score_ankle_push_off`, `score_ankle_timing`, `score_ankle_load_safety`
  - `score_arm_task`, `score_arm_smoothness`, `score_arm_effort_balance`, `score_arm_compensation`, `score_arm_load_safety`
  - `score_task_seg_quality`, `score_task_result`, `score_task_comfort_fatigue`

### Universal `A_tau(p)` & `K_phi(p)` Callback API
- `ATauEntry { tau, count, fraction }`
- `PhiPrimeFn` + `phi_prime_uniform`, `phi_prime_early`, `phi_prime_late`, `phi_prime_luxury`, `phi_prime_bandpass`
- `compute_A_tau` (and Rust zero-alloc `compute_A_tau_into`)
- `compute_K_phi`: splits `[0, 1]` at sorted score jumps, `{0.50, 0.55, 0.85}`, and geometric sub-grading `[0.50, 0.50+1e-6, 0.50+1e-4, 0.50+1e-2, 0.55]`, integrating each subinterval with 16-point Gauss-Legendre quadrature (`< 1e-12` parity across all 5 lenses including `luxury`).

---

## 7. Zero-Heap C99 `AUTOCON` CLI (`edge_core/c/autocon.c` -> `edge_core/c/autocon`)

Strictly `stdio` + POSIX `<dirent.h>` + static arrays (`AUTOCON_MAX_SCORES = 8192`, `AUTOCON_MAX_SESSIONS = 512`) with zero dynamic heap allocation (`malloc`/`calloc`/`realloc`/`free` absent):
- `autocon summary <file.p|.pbin>`: prints non-clinical advisory header, metadata, `N`, `mean`, `median`, `p25`, `p75`, `A_0.50`, `A_0.70`, `A_0.85`, and `K_uniform`.
- `autocon hist <file.p|.pbin>`: prints 10-bin ASCII bar histogram `[0.0-0.1)` .. `[0.9-1.0]`.
- `autocon trend <subject_id> <dir> [p_type]`: scans `<dir>` for `*_SUMMARY.txt` (`# AUTONOMY_SESSION_SUMMARY v1`), sorts by `(week_of_rehab, session_id)`, and prints CP/M trend table + ASCII sparkline.
