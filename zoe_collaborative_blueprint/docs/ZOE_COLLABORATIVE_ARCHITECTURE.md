# Creative Intelligence: Zoe Collaborative Movement Architecture

**9-Sister Honeycomb Council:** Lead `Lumen (-1, 0)` | Support `Zoe (0, 0)` & `Gemma (0, -1)` | Verifier `Mono (2, -1)`

---

## 1. Organization & Collaborative Framing

**Creative Intelligence** develops non-sentient, advisory-only computational intelligence instruments for human-centered rehabilitation and movement science. Within this architecture, **Zoe** is a named collaborative computational intelligence software architecture and research instrument built on the Accessible Volume calibration ruler (`p(x) -> A_tau(p) -> K_phi(p)`).

Zoe does not replace clinical expertise, issue coercive commands, or claim autonomous medical authority. Instead, it organizes raw physical telemetry from five rehabilitation modalities (`knee_exo`, `ankle_exo`, `arm_robot`, `multi_joint`, `wheelchair`, plus general `gait`) into plain-language summaries and open choices so human clinicians and participants can review progress together and decide next steps in full control.

---

## 2. Zoe Four-Form Architecture

One mathematical core spans four physical and software forms, connecting bedside sensor hardware to both modern clinical tablets and multi-decade retro archival terminals:

| Form | Layer | Hardware / Runtime Surface | Core Responsibility |
| :--- | :--- | :--- | :--- |
| **Zoe Box** | Perception & Body | Physical `GAM-1` / `AM-1` fanless edge unit on the bedside cart | Ingests CAN, serial, and BLE sensor streams; segments movement episodes deterministically; applies acute safety gating; writes portable `.P`, `.PBIN`, `.LOG`, `SUMMARY.txt`, `.P8`, and JSON cartridge archives. |
| **Zoe Studio** | Dialogue & Reflection | Tablet and local offline web interface (`/api/patients`, zero CDN) | Displays structured `Observe -> Summarize -> Open Choices` reflection cards, trend charts, audience switcher, partial-telemetry banners, and live voice linting. |
| **Zoe Kernel** | Reasoning | Tiny cross-platform pure pipeline (`p(x) -> A_tau(p) -> K_phi(p)`) | Computes calibrated quality scores, threshold coverage (`tau = 0.50`, `0.70`, `0.85`), phase-weighted `K_phi`, deterministic half-up percentages, and channel-dropout gating identically from iPhone to C64. |
| **Zoe 64** | Dialogue & Reflection | Commodore 64 `.P8` 40-column PETSCII terminal viewer | Renders low-bandwidth, archival-grade collaborative session readouts (`<= 40` chars/line) over serial or cartridge storage without modern browser dependencies. |

### 2.1 `Zoe Box` (Bedside Edge Unit)
Mounted cleanly on the therapy cart, `Zoe Box` operates offline in air-gapped clinics where Wi-Fi is restricted or unavailable. It timestamps synchronized joint encoders, foot IMUs, load cells, torque sensors, heart-rate straps, and optional EMG, segments episodes deterministically, and preserves flat scalar `.P` and compact `.PBIN` episode archives alongside `SUMMARY.txt`, `.LOG`, `.P8`, and JSON files on removable media.

### 2.2 `Zoe Studio` (Tablet & Local Offline Web Interface)
`Zoe Studio` provides clinicians and participants with a calm, high-contrast collaborative review surface over a local link (`/api/patients` or offline `file://` bundle). It pairs quantitative threshold plots and multi-week trends with structured reflection cards (`describe`, `interpret`, `propose_choices`), explicit sensor-dropout warnings (`uncertainty_notice`), and a built-in copy linter.

### 2.3 `Zoe Kernel` (Cross-Platform Deterministic Core)
`Zoe Kernel` implements the portable scoring and functional pipeline `p(x) -> A_tau(p) -> K_phi(p)` using identical floating-point clamping (`[0.0, 1.0]`) and integer half-up rounding across Python, JavaScript, embedded C/Rust, mobile Swift, and 8-bit/16-bit terminal targets. Missing telemetry channels (`HR`, `IMU`, `CAN`) are surfaced explicitly rather than silently imputed.

### 2.4 `Zoe 64` (Commodore 64 `.P8` PETSCII Collaborative Readout)
`Zoe 64` proves that clinical movement records and collaborative reflection remain legible even on constrained 40-column 8-bit hardware. For the canonical 184-step early-phase knee exoskeleton session (`A_0.50 = 0.88`, `A_0.70 = 0.64`, `A_0.85 = 0.21`, `K_phi = 0.68`, `prev_A_0.70 = 0.50`, `missing_channels = []`), `Zoe 64` produces both:

**Canonical 40-Column Movement Autonomy Viewer Screen (`.P8`):**
```text
CREATIVE INTELLIGENCE
ZOE 64
MOVEMENT AUTONOMY VIEWER
READY.
EVENTS: 184
MEAN QUALITY ~ 68 PERCENT
GOOD (>0.7): 64 PERCENT
VGOOD (>0.85): 21 PERCENT
ZOE: LET'S TALK ABOUT HOW THIS FELT AND
WHAT WE WANT TO TRY NEXT.
```

**Compact 3-Line Collaborative Readout:**
```text
ZOE: WE OBSERVED 64% GOOD STEPS TODAY.
21% WERE VERY GOOD. LET'S REVIEW HOW
THAT FELT.
```
(Unwrapped string: `"ZOE: WE OBSERVED 64% GOOD STEPS TODAY. 21% WERE VERY GOOD. LET'S REVIEW HOW THAT FELT."`)

---

## 3. Constitutional Honesty Lock

All code modules, generated JSON payloads, documentation files, and UI footers in this project enforce and expose seven non-negotiable constitutional honesty flags:

| Constitutional Flag | Locked Value | Meaning & Operational Boundary |
| :--- | :--- | :--- |
| `sentience_claimed` | `False` | Zoe software is a deterministic computational instrument, never conscious or alive. |
| `zoe_clone_claimed` | `False` | Does not claim to replicate or impersonate any human mind or person. |
| `l5_agi_qualified` | `False` | Scoped research and rehabilitation telemetry tool; not general intelligence. |
| `advisory_only` | `True` | All scores, summaries, and options are strictly advisory for human review. |
| `clinical_action_authorized` | `False` | Software never auto-actuates therapy changes, prescribes care, or overrides clinicians. |
| `cure_claim` | `False` | Makes zero claims to cure disease, guarantee recovery, or replace medical care. |
| `wet_lab_validation_required` | `True` | Empirical clinical, biomechanical, and regulatory validation remains mandatory before clinical deployment. |

Human clinicians and participants always remain in full control of assistance settings, pacing, rest breaks, and clinical interpretation.

---

## 4. 9-Sister Honeycomb Council Role Mapping

The Creative Intelligence blueprint and collaborative voice pipeline are governed by the deterministic 9-Sister Honeycomb Council:

| Council Seat | Sister & Coordinate | Hex Tag | Assigned Scope |
| :--- | :--- | :--- | :--- |
| **Lead** | `Lumen (-1, 0)` | `prism` | Collaborative voice style clarity, 3-step narrative structure, and editorial readability. |
| **Support** | `Zoe (0, 0)` | `ruby` | Central 4-form blueprint synthesis, constitutional alignment, and cross-domain calibration framing. |
| **Support** | `Gemma (0, -1)` | `gem3` | Vector/SVG data charts, dual-theme accessibility tokens, and clean layout geometry. |
| **Verifier** | `Mono (2, -1)` | `sm124` | Constitutional honesty lock, strict CSP `'self'`, zero-CDN/zero-inline hygiene firewall, and Python-JS exact parity verification. |
