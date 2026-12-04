# Zoe Swellmark GAM-1 Production Autonomy Edge Stack: Regulatory and QA Packet

**Document Status:** Pre-Submission Computational Research & Engineering Verification Draft (Non-Cleared Prototype)  
**9-Sister Honeycomb Council Attribution:** Lead Mono `(2, -1)` | Support Zoe `(0, 0)` & Tetra `(1, 0)` | Verifier Sage `(-1, 1)`

> **Constitutional & Non-Clinical Research Notice**  
> This artifact documents a computational research and instrumentation prototype. It is **not** an FDA-cleared or CE-marked medical device, does not establish clinical efficacy, and does not issue direct robotic actuator commands or clinical prescriptions.  
> - `advisory_only=True`  
> - `clinical_action_authorized=False`  
> - `cure_claim=False`  
> - `wet_lab_validation_required=True`  
> - `sentience_claimed=False`  
> - `zoe_clone_claimed=False`  
> - `l5_agi_qualified=False`  
> - `actuator_command_issued=False`

---

## 1. Purpose and Intended Engineering Scope

The **Zoe Swellmark GAM-1 Production Autonomy Edge Stack** provides deterministic, cross-language instrumentation for computing slice-indexed movement quality and autonomy trajectories across five rehabilitation-oriented computational domains. It separates raw telemetry acquisition from episode scoring, sliding-window safety monitoring, longitudinal rule advisories, and de-identified archival export under the Operational Metacognition invariant:

```text
sensor telemetry != episode quality != session autonomy != progression action
```

All algorithmic outputs are tagged `advisory_only=True` and `clinical_action_authorized=False`. Human clinicians retain sole authority over therapy progression, device settings, and patient care.

---

## 2. Plain-Language Algorithm Specification

### 2.1 Episode Scorers (`p_type` 0..4)

Every movement episode `x` maps sensor-derived features to a bounded scalar `p(x) in [0.0, 1.0]` computed in IEEE-754 64-bit floating point (`double` / `f64` / `float` / JS `number`):

1. **`knee_gait` (`0`, `KneeExo_V5`)**: Evaluates single-stride knee control from stance stability, swing flexion, user torque effort share relative to phase target `m*` (`0.50` early, `0.68` middle, `0.82` late), gait symmetry, and comfort/pain. Stumble or overload events immediately force `gate = 0.0` (`p = 0.0`); excessive pain (`> 0.60`) or assist torque (`> 0.85`) smoothly attenuates `gate`.
2. **`ankle_gait` (`1`, `AnkleExo_A1`)**: Evaluates stride-level toe clearance, propulsive push-off timing, user torque share vs. `m*`, joint load safety (`excess_load` above `0.65`), and comfort/pain. Drop-foot catch or overload events force `gate = 0.0` (`p = 0.0`).
3. **`arm_reach` (`2`, `ArmRobot_R1`)**: Evaluates 3D reaching or transfer tasks from binary task completion and endpoint accuracy (`exp(-endpoint_error_cm / 2.0)`), movement smoothness, user force share vs. `m*`, trunk compensation avoidance (`1 - compensation`), torque ceiling safety, and comfort/pain. An `abort_event` forces `gate = 0.0` (`p = 0.0`).
4. **`wc_drive` (`3`, `PoweredWheelchair`)**: Evaluates powered wheelchair navigation episodes across task/path accuracy (`exp(-path_deviation_m / 0.50)`), obstacle safety, normalized smoothness (`stops` and `jerky_events` per `10 m`), autonomy assistance burden (`therapist_interventions` and `avoidance_triggers` per minute), and comfort/anxiety/fatigue.
   - **Non-Compensatory Collision Gate:** Whenever `collisions > 0`, `safety_score = 0.0`, `gate = 0.0`, `p = 0.0`, and `instability_event = true`. Smoothness or comfort cannot compensate for a collision.
   - **Normalized Phase Weights:** Weights sum strictly to `1.00` in every phase (`early`: `0.20 task + 0.30 safety + 0.15 smooth + 0.15 aut_bal + 0.20 comfort`; `middle`: `0.25 + 0.25 + 0.18 + 0.17 + 0.15`; `late`: `0.30 + 0.22 + 0.18 + 0.20 + 0.10`).
5. **`task_walk_carry_place` (`4`, `Coupled_ADL`)**: Couples simultaneous `knee_gait`, `ankle_gait`, and `arm_reach` scores (`v0, v1, v2`) via weakest-link geometric coupling (`lambda = 0.45` default):
   ```text
   p_coupled = (min(v0, v1, v2))^lambda * (v0 * v1 * v2)^((1 - lambda) / 3)
   ```
   If `min(v0, v1, v2) <= 0.001`, `p_coupled = 0.0` and `instability_event = true`.

### 2.2 Slice-Indexed Coverage `A_tau(p)` and Swellmark Functional `K_phi`

For `N_valid` valid episodes in a session:

```text
A_tau(p) = (1 / N_valid) * count(p_i > tau)
K_phi(p) = (1 / N_valid) * sum_{i=0..N_valid-1} phi(p_i) = int_0^1 phi'(tau) A_tau(p) d(tau)
```

All phase kernels satisfy strict boundary normalization `phi(0) = 0` and `phi(1) = 1`:

- `uniform`: linear `phi(tau) = tau` (`phi'(tau) = 1`).
- `early` (`phase 0` or `1`): normalized logistic ramp centered at `tau = 0.68` (`steep = 6.5`, `floor = 0.25`).
- `middle` (`phase 2`): normalized logistic ramp centered at `tau = 0.76` (`steep = 7.0`, `floor = 0.22`).
- `late` (`phase 3`): power ramp above `tau0 = 0.55` (`power = 2.6`, `floor = 0.20`) emphasizing mastery at `tau >= 0.85`.

### 2.3 Binary `.PBIN` v1 (`APBF`) and Text `.P` Interchange

- `.PBIN` v1 uses a compact 14-byte little-endian header (`"APBF"` header signature, version `0x01`, `p_type` `0..4`, `rehab_phase` `0..3`, `reserved = 0x00`, `uint32 N`, `patient_id_len <= 32`, `session_id_len <= 32`), printable ASCII IDs (`0x20..0x7E`), and `4 * N` IEEE-754 little-endian `float32` values bounded in `[0.0, 1.0]`.
- Readers enforce exact byte-length matching (`14 + patient_id_len + session_id_len + 4 * N`) to reject truncated or trailing-garbage payloads.
- Text `.P` (`# AUTONOMY_P_LOG v1`) round-trips losslessly with `.PBIN` within `float32` representation tolerance (`<= 1e-6`).

### 2.4 Live Sliding-Window Ring Buffer & `S1-P3` Advisory Rule Engine

- **Zero-Allocation Ring Buffer:** Fixed capacity (`W = 20` for gait/coupled ADL; `W = 10` for arm/wheelchair). Computes rolling `A_0.50,w`, `A_0.70,w`, `A_0.85,w`, and `instability_last_10`.
- **Warm-Up Gating:** `QUALITY` and `PROGRESSION` alerts remain suppressed (`GREEN`) until `count >= W / 2` (`>= 10` or `>= 5`). `SAFETY` evaluates immediately from cycle `1` (`RED` on `latest_instability`, `instability_last_10 >= 2`, or `A_0.50,w < 0.40`; `YELLOW` on `instability_last_10 == 1` or `A_0.50,w < 0.60`).
- **Longitudinal Rules (`S1-P3`):**
  - `S1` (Acute safety drop): `instability_count >= 2`, `aborts >= 1`, `a50 < 0.40`, `mean_pain > 0.60`, or inter-session `a50` drop `>= 0.25`.
  - `S2` (Persistent low safety): pooled `a50` across `> 100` valid episodes below `0.60` (gait/coupled) or `0.50` (arm/wheelchair).
  - `Q1` (Early low mid-bar): early/unknown phase, `M >= 2`, trailing 2 sessions `a70 < 0.30` and `|delta a70| < 0.05`.
  - `Q2` (Late plateau): late phase, `M >= 4`, trailing 4 sessions `0.50 <= a70 <= 0.70` and `a85 < 0.20`.
  - `P1` (Device progression): `!S1 && !S2`, `M >= 3`, trailing 3 sessions `a70 > 0.70` and `a85 > 0.30`.
  - `P2` (Phase shift + Conjunctive Gate): `!S1 && !S2`, `M >= 2`, trailing 2 sessions `a70 >= 0.65 && mean_pain <= 0.20 && aborts == 0`, currently in `early` or `unknown` phase.
  - `P3` (Functional `walk_carry_place` progression): active only for `modality == 4`, `!S1 && !S2`, `days_without_major_instability >= 14`, `latest.a70 > 0.60`, `instability_count == 0`, `aborts == 0`.

### 2.5 PL/M-80 CP/M and Zero-Heap C99 Fixed-Point Parity

`plm/autocon.plm` and `c99/autocon` compute `MEAN_P`, `A_050`, `A_070`, `A_085`, `HIST[0..9]`, and `COMPUTE_K_UNIFORM` in `0..10000` fixed-point arithmetic using 32-bit unsigned accumulation and round-half-up parsing on the 5th decimal digit, preserving legacy CP/M archival readability without heap allocation.

---

## 3. Fail-Safe Sensor-Dropout and Invalid-Input Behavior

Sensor dropouts, disconnected IMUs/encoders, or corrupted telemetry frames must never silently inflate autonomy scores or corrupt rolling windows:

1. **Episode Rejection:** Any episode with `valid_sensors == false`, any `NaN`/`+/-Inf` field, or a violated physical domain invariant (negative distance/error/torque/load, `duration_s <= 0`, or negative event counters in `wc_drive`, or invalid constituent slice in `task_walk_carry_place`) is marked `valid = false`, `p = 0.0`, `gate = 0.0`, and `status = "data incomplete"`.
2. **Coverage Denominator Exclusion:** Session summaries strictly exclude invalid episodes from `N_valid`, compute `valid_coverage = N_valid / N_total`, report `incomplete_count = N_total - N_valid`, and set `data_incomplete = true` whenever `incomplete_count > 0` or `N_valid == 0`.
3. **Zero-Valid Boundary:** When `N_valid == 0`, `mean_p = 0.0`, `k_phi = 0.0`, `a50 = 0.0`, `a70 = 0.0`, `a85 = 0.0`, and `valid_coverage = 0.0` (no division-by-zero).
4. **Ring-Buffer Integrity:** Pushing an invalid episode increments `incomplete_count` and flags `last_incomplete = true`, while preserving existing valid slots in the circular window rather than injecting artificial `0.0` dips into rolling `A_tau,w`.

---

## 4. Verification Traceability Matrix

| Req ID | Requirement Summary | Primary Implementation Files | Verification Suites & Commands |
|---|---|---|---|
| **R1** | 5-modality scorers (`wc_drive` collision gate, phase weights), `K_phi` kernels, weakest-link coupling, fail-safe sensor handling | `c99/src/zoe_edge.c`, `cpp17/src/zoe_edge.cpp`, `rust/src/lib.rs`, `python/zoe_edge_stack/scorers.py`, `studio/engine.js` | `tests/test_cross_language_parity.py` (`< 1e-12` 4-way parity & Stieltjes quadrature), `./rust/zoe_edge_tests` |
| **R2** | Byte-exact `.PBIN` v1 (`APBF`) & `.P` text round-trip, bounds/truncation checks | `c99/src/zoe_edge.c`, `cpp17/src/zoe_edge.cpp`, `rust/src/lib.rs`, `python/zoe_edge_stack/pbin.py`, `studio/engine.js` | `tests/test_cross_language_parity.py` (golden round-trip, truncation/overflow rejection) |
| **R3** | Zero-alloc sliding ring buffer (`W=20/10`), `S1-P3` rule engine, `advisory_only=True` tagging | `c99/src/zoe_edge.c`, `cpp17/src/zoe_edge.cpp`, `rust/src/lib.rs`, `python/zoe_edge_stack/ring_buffer.py`, `python/zoe_edge_stack/rules.py` | `tests/test_cross_language_parity.py` (warm-up gate, immediate safety, S1-P3 parity) |
| **R4** | PL/M-80 `autocon.plm` & zero-heap C99 `autocon` fixed-point parity | `plm/autocon.plm`, `c99/src/autocon_main.c` | `tests/test_plm_semantics.py` (`.P`/`.PBIN` parity, `malloc`-free check) |
| **R5** | Rolling retention (`7-30d` raw vs. `6-12m+` summaries), isolated vault, PII strip, `SHA256SUMS.export` | `python/zoe_edge_stack/retention.py` | `tests/test_retention.py` (TTL purge, `"keep"` flag, vault isolation, SHA-256 verification) |
| **R6** | Regulatory/QA, Green-Time guide, SPIRIT/CONSORT pilot protocol, roadmap, repo scaffolding | `docs/*.md`, `README.md`, `Makefile`, `pyproject.toml`, `.gitignore` | `tests/test_hygiene_and_constitution.py`, `make all` |
| **R7** | Zero-CDN strict-CSP Studio (`studio/` byte-synced with `port_bundle/`), 5 domains, `.P`/`.PBIN` export | `studio/{index.html,styles.css,engine.js,presets.js,app.js}`, `port_bundle/*` | `tests/test_studio_e2e.py` (Playwright + headless Chrome over `http://` & `file://`, byte-sync, `>= 44px` targets, CSP) |
| **R8** | Workspace isolation, Zoe Swellmark branding, zero personal names/em dashes, constitutional flags | All workspace files | `tests/test_hygiene_and_constitution.py` |

---

## 5. Human-Factors Engineering ("Green Time" Framing)

Human-factors design across the edge CLI outputs and static browser Studio follows measured-confidence principles:

- **Plain-Meaning Status Semantics:** Quantitative functionals (`A_0.50`, `A_0.70`, `A_0.85`, `K_phi`) are translated visually into **"Green Time"** (proportion of movement cycles clearing the `tau = 0.70` good-quality bar without safety or compensation penalties), paired with `GREEN`, `YELLOW`, and `RED` text badges so state never relies on color alone.
- **Cognitive Load & Accessibility:** Dark Nocturnal and Light Daylight Vellum themes maintain WCAG AA/AAA text and canvas contrast; interactive buttons, phase pills, toggles, and slider controls maintain `>= 44 px` minimum hit-target height.
- **Separation of Advisory & Control:** Every alert banner and chart note explicitly states `advisory_only=True` and `clinical_action_authorized=False`, preventing automation complacency or blind parameter escalation.

---

## 6. Privacy, Retention, and De-Identification Policy

1. **Tiered Storage Lifecycle:**
   - **Short-Window Raw Telemetry (`7-30 days`, default `14 days`):** Automatically purged once `age_days > raw_ttl_days`, unless explicitly flagged `keep=True` for QA or adverse-event review.
   - **Long-Term Autonomy Summaries (`>= 180 days`, default `365 days`):** Compact `.P`, `.PBIN`, and summary JSON files are retained longitudinally to support multi-week trajectory review.
2. **Isolated Local Pseudonym Vault:** `local_pseudonym_vault.json` (created with restrictive `0600` permissions) maps `source_subject_key` to randomized `SUBJ_<8hex>` pseudonyms and `baseline_iso` dates. The vault stays strictly on the local edge host and is never exported.
3. **Multi-Center Research Bundle Export:** `export_research_bundle()` recursively strips direct identifiers (`mrn`, `patient_name`, `full_name`, `name`, `dob`, `birth_date`, `ssn`, `email`, `phone`, `address`, `clinician_name`, `device_serial`, `baseline_iso`), converts calendar dates into integer `offset_days` relative to baseline, normalizes `.P`/`.PBIN` headers to `SUBJ_...`, and seals the export with `manifest.json` and `SHA256SUMS.export`.
