# ZOE_SPEC: Creative Intelligence Collaborative Movement Specification

**9-Sister Honeycomb Council:** Lead `Lumen (-1, 0)` | Support `Zoe (0, 0)` & `Gemma (0, -1)` | Verifier `Mono (2, -1)`

---

## 1. Collaborative Movement Intelligence Definition

Zoe is Creative Intelligence's non-sentient, advisory-only collaborative movement intelligence architecture and research instrument designed to translate raw rehabilitation robotics and movement telemetry into a single, human-readable quality language. Built around the Accessible Volume functional ruler (`p(x) -> A_tau(p) -> K_phi(p)`), Zoe summarizes what sensors observed across gait, ankle, upper-limb, multi-joint, and wheelchair episodes without pretending to know how a participant feels or issuing automated clinical commands. Every observation is framed to support shared reflection between the participant and clinician, ensuring human clinicians and participants always remain in full control.

---

## 2. Three-Layer Runtime Architecture

Zoe separates physical sensing, deterministic mathematical scoring, and collaborative dialogue into three cleanly isolated runtime layers:

```text
[ Layer 1: Perception & Body ]     [ Layer 2: Reasoning ]            [ Layer 3: Dialogue & Reflection ]
          Zoe Box              -->       Zoe Kernel          -->       Zoe Studio / Zoe iPhone / Zoe 64
  (GAM-1 / AM-1 Edge Unit)         (p(x) -> A_tau -> K_phi)         (Observe -> Summarize -> Open Choices)
  CAN / Serial / BLE Streams       Phase-Tuned Weighting            Tablet/Web Cards, iOS, 40-Col PETSCII
  .P / .PBIN / .LOG / JSON         Missing-Channel Gating           5-Category Constitutional Voice Linter
```

### Layer 1: Perception & Body (`Zoe Box`)
- **Hardware Role:** Physical `GAM-1` / `AM-1` fanless edge compute unit mounted on the bedside therapy cart, engineered to operate in air-gapped clinics without Wi-Fi or cloud connectivity.
- **Ingestion & Segmentation:** Reads synchronized CAN bus, serial, and BLE streams (joint encoders, foot IMUs, load cells, torque sensors, heart-rate straps, and optional EMG), segments continuous telemetry into discrete movement episodes (`x`), and applies acute biomechanical instability or safety gating.
- **Durable Local Persistence:** Writes portable flat files and structured archives directly to local cartridge/flash media: plain scalar episode logs (`.P`), compact binary episode records (`.PBIN`), append-only session audit lines (`.LOG`), human-readable flat summaries (`SUMMARY.txt`), 40-column PETSCII terminal screens (`.P8`), and session summary JSON.

### Layer 2: Reasoning (`Zoe Kernel`)
- **Unified Quality Ruler:** Maps each segmented episode `x` in any supported rehabilitation domain onto a calibrated quality score `p(x) in [0, 1]` using domain-specific component weights across task execution, biomechanical safety/symmetry, effort share, and comfort/pain ratings.
- **Threshold Coverage & Kernel Integration:** Evaluates empirical threshold coverage `A_tau(p)` at three clinical benchmarks:
  - `tau = 0.50`: Acceptable and safe baseline (cleared safety, load, and pain limits).
  - `tau = 0.70`: Good rehabilitation zone (clean kinematics, balanced effort, low compensation).
  - `tau = 0.85`: Very good mastery zone (high-autonomy execution ready for progression review).
  Integrates coverage with a phase-tuned weighting density `phi'(tau)` (`early` centered near `0.70`, `middle` transitional, `late` centered near `0.85`) to produce `K_phi(p) in [0, 1]`.
- **Cross-Platform Determinism:** Uses pure deterministic integer half-up percentage rounding (`floor(clamp01(v) * 100 + 0.5 + 1e-9)`) and independent channel-dropout gating so identical inputs yield byte-identical decisions from iPhone/iPad and edge SBCs down to 8-bit and 16-bit retro terminals.

### Layer 3: Dialogue & Reflection (`Zoe Studio / Zoe 64`)
- **Three-Step Collaborative Pattern:** Translates `Zoe Kernel` outputs into structured, non-coercive reflections following `Observe -> Summarize -> Open Choices`, reserving `"I"` strictly for software observation (`"I observed..."`) and `"we"` / `"let's"` for shared human review.
- **Multi-Era Surfaces:**
  - `Zoe Studio`: Offline tablet and local web workbench displaying structured reflection cards, trend comparisons, uncertainty notices, and an interactive voice linter.
  - `Zoe iPhone / iPadOS`: Compact 1-2 sentence mobile summary for quick bedside check-ins.
  - `Zoe 64`: 40-column PETSCII `.P8` collaborative viewer suitable for Commodore 64 and vintage serial terminals.
- **Constitutional Linter Firewall:** Runs every generated or custom UI string through `lint_zoe_copy(text)` to block imperative coercion, sentience overclaims, unqualified clinical claims, `U+2014` em dashes, and personal names.

---

## 3. Minimal Input / Output Contract

### 3.1 Input Schema: `session_summary` JSON

All optional keys default deterministically; numeric fractions are independently clamped to `[0.0, 1.0]`:

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `domain` | `string` | `"gait"` | Canonical key: `"gait"`, `"knee_exo"`, `"ankle_exo"` (`steps`); `"arm_robot"` (`reaches`); `"multi_joint"` (`tasks`); `"wheelchair"` (`maneuvers`); fallback (`movements`). |
| `phase` | `string` | `"early"` | Rehabilitation phase weighting: `"early"`, `"middle"`, or `"late"`. |
| `n_events` | `integer` | `0` | Count of calibrated movement episodes (`>= 0`). |
| `A_0.50` | `float` | `0.0` | Fraction of episodes scoring `p(x) > 0.50`. |
| `A_0.70` | `float` | `0.0` | Fraction of episodes scoring `p(x) > 0.70`. |
| `A_0.85` | `float` | `0.0` | Fraction of episodes scoring `p(x) > 0.85`. |
| `K_phi` | `float` | `A_0.70` | Phase-weighted Accessible Volume index `K_phi(p) in [0.0, 1.0]`. |
| `prev_A_0.70` | `float \| null` | `null` | Prior session `A_0.70` fraction for delta comparison, or `null` for baseline snapshot. |
| `missing_channels` | `list[string]` | `[]` | Unavailable telemetry streams (e.g., `["HR", "IMU"]`); trimmed, uppercased, deduplicated in order. |

### 3.2 Output Schema: `reflection` JSON

```json
{
  "describe": "Facts-only software observation ('I observed ...').",
  "interpret": "Neutral summary comparing trend and inviting human comfort check-in ('we' / 'let's').",
  "propose_choices": [
    "Non-coercive choice 1.",
    "Non-coercive choice 2.",
    "Non-coercive choice 3."
  ],
  "uncertainty_notice": null,
  "zoe64_lines": ["CREATIVE INTELLIGENCE", "ZOE 64", "..."],
  "zoe64_compact_lines": ["ZOE: WE OBSERVED ...", "..."],
  "ios_summary": "Compact 1-2 sentence mobile readout.",
  "studio_card": {
    "headline": "Session Reflection: ...",
    "metrics_line": "n=... | Safe(0.50)=... | Good(0.70)=... | Mastery(0.85)=... | K_phi=...",
    "body": "...",
    "choices": ["...", "...", "..."],
    "uncertainty_notice": null
  },
  "constitutional": {
    "sentience_claimed": false,
    "zoe_clone_claimed": false,
    "l5_agi_qualified": false,
    "advisory_only": true,
    "clinical_action_authorized": false,
    "cure_claim": false,
    "wet_lab_validation_required": true
  }
}
```

### 3.3 Flat Cartridge Artifacts (`SUMMARY.txt`, `.LOG`, `.P8`)

- **`SUMMARY.txt`:** Human-readable plain-text session report stored beside `.P` and `.PBIN` episode arrays so any text editor or archival tool can inspect session totals, threshold coverages, phase index, missing-channel flags, and collaborative reflection notes without proprietary software.
- **Micro-Summary `.LOG`:** Append-only single-line audit record (`ISO_DATE | DOMAIN | PHASE | N | A50 | A70 | A85 | KPHI | PREV70 | MISSING | ADVISORY_ONLY`) enabling rapid multi-week diffing and verifiable local audit trails.
- **`.P8` (40-Column PETSCII):** Strict uppercase printable-ASCII readout wrapped to `<= 40` characters per line for Commodore 64 and retro serial display terminals.

---

## 4. Concrete End-to-End 184-Step Knee Exo Session Walkthrough

Consider a post-stroke early-phase gait block using a powered knee exoskeleton with all paired sensors healthy (`HR`, `IMU`, `CAN` active).

### Step 1: `Zoe Box` Perception & Episode Segmentation
1. Synchronized CAN joint encoder, torque, and foot IMU streams record 184 discrete walking strides (`domain="knee_exo"`, `phase="early"`).
2. Each stride `x` is evaluated by `p_knee(x) in [0, 1]` using early knee exoskeleton component weights (25% speed/timing, 40% load safety and symmetry, 10% patient effort share, 25% comfort/pain rating prior to acute instability gating).
3. `Zoe Box` appends the 184 scalar episode scores to `.P` / `.PBIN` and emits the `session_summary` JSON:

```json
{
  "domain": "knee_exo",
  "phase": "early",
  "n_events": 184,
  "A_0.50": 0.88,
  "A_0.70": 0.64,
  "A_0.85": 0.21,
  "K_phi": 0.68,
  "prev_A_0.70": 0.50,
  "missing_channels": []
}
```

### Step 2: `Zoe Kernel` Deterministic Scoring
1. Domain lookup resolves `"knee_exo"` to movement noun `"steps"`.
2. Half-up percentage rounding yields `pct_50 = 88`, `pct_70 = 64`, `pct_85 = 21`, `k_pct = 68` (`k_str = "0.68"`).
3. Prior-session comparison computes `delta = 64 - 50 = +14` percentage points (`delta >= 5`), signaling a positive shift in good-zone coverage relative to the prior `50%` session.
4. `missing_channels` is empty (`[]`), so `uncertainty_notice` remains `null`.

### Step 3: `Zoe Studio`, `Zoe iPhone`, Cartridge Files & `Zoe 64` Outputs

#### Generated `reflection` JSON (Key Narrative Fields)
- **`describe`:** `"I observed 184 calibrated steps today: 88% met the safe baseline (tau 0.50), 64% landed in the good rehab zone (tau 0.70), and 21% reached the very good zone (tau 0.85), with early-phase index K_phi = 0.68."`
- **`interpret`:** `"Good-zone steps rose by 14 percentage points compared with the prior 50% session; let's review together whether the session felt steady and comfortable."`
- **`propose_choices`:**
  1. `"We can stay at the current support setting for another block to build steady repeatability."`
  2. `"Let's adjust pacing or rest intervals together based on perceived effort and comfort."`
  3. `"We can compare today's early-phase trend with recent sessions before planning the next visit."`
- **`uncertainty_notice`:** `null`
- **`ios_summary`:** `"I observed 64% good steps (21% very good) across 184 steps. Advisory summary only; let's review how that felt."`
- **`studio_card.headline`:** `"Session Reflection: 64% Good Steps"`
- **`studio_card.metrics_line`:** `"n=184 | Safe(0.50)=88% | Good(0.70)=64% | Mastery(0.85)=21% | K_phi=0.68"`

#### `SUMMARY.txt` Cartridge Output
```text
CREATIVE INTELLIGENCE - ZOE COLLABORATIVE SESSION SUMMARY
DOMAIN: knee_exo (steps) | PHASE: early | EVENTS: 184
COVERAGE: A_0.50=88% | A_0.70=64% | A_0.85=21% | K_phi=0.68 | PREV_A_0.70=50%
MISSING_CHANNELS: NONE
OBSERVE: I observed 184 calibrated steps today: 88% met the safe baseline (tau 0.50), 64% landed in the good rehab zone (tau 0.70), and 21% reached the very good zone (tau 0.85), with early-phase index K_phi = 0.68.
SUMMARIZE: Good-zone steps rose by 14 percentage points compared with the prior 50% session; let's review together whether the session felt steady and comfortable.
CHOICES:
  1. We can stay at the current support setting for another block to build steady repeatability.
  2. Let's adjust pacing or rest intervals together based on perceived effort and comfort.
  3. We can compare today's early-phase trend with recent sessions before planning the next visit.
CONSTITUTIONAL_LOCK: advisory_only=True | clinical_action_authorized=False | sentience_claimed=False
```

#### Micro-Summary `.LOG` Line
```text
DOMAIN=knee_exo PHASE=early N=184 A50=0.88 A70=0.64 A85=0.21 KPHI=0.68 PREV70=0.50 MISSING=NONE ADVISORY_ONLY=1
```

#### `Zoe 64` `.P8` Canonical 40-Column PETSCII Screen (`zoe64_lines`)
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

#### `Zoe 64` Compact 3-Line Readout (`zoe64_compact_lines`)
```text
ZOE: WE OBSERVED 64% GOOD STEPS TODAY.
21% WERE VERY GOOD. LET'S REVIEW HOW
THAT FELT.
```

---

## 5. Constitutional Honesty Lock

Every module, JSON payload, documentation artifact, and user interface footer in this workspace enforces and exposes the following seven invariant flags:

- `sentience_claimed=False`
- `zoe_clone_claimed=False`
- `l5_agi_qualified=False`
- `advisory_only=True`
- `clinical_action_authorized=False`
- `cure_claim=False`
- `wet_lab_validation_required=True`

Zoe is a named collaborative computational intelligence software architecture and research instrument. It does not claim consciousness, sentience, medical clearance, cure efficacy, or autonomous clinical authority; human clinicians and participants remain in full control at every step.
