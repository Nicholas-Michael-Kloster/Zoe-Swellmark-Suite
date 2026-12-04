# Zoe Swellmark Green-Time Training Guide

**Document Status:** Non-Clinical Research & Instrumentation Usability Guide  
**9-Sister Honeycomb Council Attribution:** Lead Mono `(2, -1)` | Support Zoe `(0, 0)` & Tetra `(1, 0)` | Verifier Sage `(-1, 1)`

> **Constitutional & Non-Clinical Research Notice**  
> All scores, Green-Time bands, and `S1-P3` advisory flags described in this guide are **computational research indicators only**. Treating clinicians retain full clinical judgment and responsibility.  
> `advisory_only=True` | `clinical_action_authorized=False` | `cure_claim=False` | `wet_lab_validation_required=True` | `sentience_claimed=False` | `zoe_clone_claimed=False` | `l5_agi_qualified=False` | `actuator_command_issued=False`

---

## 1. Purpose of "Green Time"

Clinicians and study participants rarely benefit from staring at raw equations during a 60-minute therapy session. **Green Time** turns the Zoe Swellmark slice metrics (`A_0.50`, `A_0.70`, `A_0.85`, `K_phi`) and sliding-window states into plain-language coaching cues:

- **Green (`p > 0.70`, zero instability):** Smooth, accurate, well-balanced movement where the participant contributes active effort without excessive compensation or pain.
- **Yellow (`0.50 < p <= 0.70`, or single caution):** Workable practice zone where accuracy, smoothness, or effort balance needs coaching attention.
- **Red (`p <= 0.50`, pain > 0.60, stumble/drop-foot/abort, or wheelchair collision):** Immediate safety or quality stop-and-check signal. Pause, check comfort and hardware fit, and reset before continuing.

---

## 2. Therapist Micro-Scripts (1-3)

### Micro-Script 1: Opening & Post-Session "More Green Over Time" Debrief (60-90 seconds)

> **When to use:** After reviewing the Session Autonomy Card at the end of a session.
>
> **Script:**  
> "Today we tracked how many of your movement cycles landed in the **Green zone** -- meaning steady control, safe alignment, and comfortable effort. Out of `[N_valid]` valid cycles, `[A_0.70 %]` cleared the Green bar and `[A_0.85 %]` hit top-form control. Compared with last session, your overall Autonomy Score moved from `[prev K_phi]` to `[curr K_phi]`. Notice where the Yellow dips happened near `[fatigue / end of block / turns]` -- next time we will pace those transitions so you keep more Green Time from start to finish."

**Coaching checklist:**
- Verify `valid_coverage` (`incomplete_count == 0`); if sensors dropped out, say: *"Some sensor frames were incomplete today, so we are looking only at the clean `[N_valid]` cycles."*
- Point to the visual `"More Green Over Time"` dial rather than quoting kernel formulas.

---

### Micro-Script 2: Yellow / Red Safety & Compensation Reset (30-45 seconds, In-Session)

> **When to use:** When the Live Sliding-Window Alert Simulator shows `SAFETY = YELLOW/RED` or triggers `S1`, `S2`, `Q1`, or `Q2` (e.g., stumble, drop-foot catch, wheelchair collision, trunk lean compensation, or pain spike).
>
> **Script:**  
> "Let us pause for a quick safety check. The monitor flagged a `[Red safety check / Yellow compensation cue]` on that last set (`[stumble / drop-foot / collision / high trunk lean / pain > 0.60]`). How is your comfort right now on a 0-to-10 scale? Let us check strap alignment and posture, take three slow breaths, and dial the target back to clean form for the next five reps. Remember, this indicator is just an engineering gauge -- your comfort and safety set the pace."

**Action rules for study staff:**
- On any `RED` safety banner (`instability_event`, `A_0.50,w < 0.40`, `collisions > 0`, or `mean_pain > 0.60`), stop the active movement block immediately, assess skin/orthosis/pain, and log any adverse event per protocol.
- Never force progression during active `S1` or `S2` advisories.

---

### Micro-Script 3: Phase Advancement & Coupled ADL Preview (`P1` / `P2` / `P3`)

> **When to use:** When the **Conjunctive Advancement Gate** turns green (`A_0.70 >= 65%` across 2 consecutive sessions, `mean_pain <= 0.20`, and `0 aborts`) or when `P1`/`P3` advisories appear.
>
> **Script:**  
> "You met all three stability checks across two sessions in a row: more than two-thirds of your cycles stayed in the Green zone, pain stayed low (`<= 0.20`), and there were zero safety aborts. The system now flags an **advisory option** (`P2`) to step up your active effort target `m*` (giving you more ownership of the movement) and preview the combined Walk-and-Carry task (`Coupled_ADL`). Are you comfortable trying a slightly lower assist level on the next block?"

**Important reminder:** `P1`, `P2`, and `P3` are **advisory prompts only** (`advisory_only=True`, `clinical_action_authorized=False`). The therapist decides whether to adjust `m*` or unlock coupled multi-joint blocks.

---

## 3. Patient-Facing Visual Narrative: "More Green Over Time"

Share this brief explanation during Session 1 onboarding:

- **What the colors mean:** Think of each movement repetition like crossing a street with a smart crosswalk signal. **Green** means you moved smoothly, safely, and mostly under your own power. **Yellow** means the device helped carry part of the load or your posture drifted slightly. **Red** means the system noticed a stumble, bump, or discomfort and asked us to pause and check in.
- **Why we track percentages (`A_0.50`, `A_0.70`, `A_0.85`):** Nobody hits Green on every single repetition, especially when learning a new task. Instead of chasing perfection on day one, we look for **More Green Over Time** across the 6-week block.
- **Weakest-link teamwork:** When walking and carrying a cup together (`Coupled_ADL`), your legs and arm act like teammates on a relay. If one teammate gets tired, we slow down and support that link so the whole movement stays steady.

---

## 4. "Rehab Vital Sign" Weekly Summary Template

Use this standardized summary template for weekly research case-report review (with pseudonyms only; zero direct PII or MRNs):

```text
========================================================================
ZOE SWELLMARK REHAB VITAL SIGN -- WEEKLY SUMMARY TEMPLATE
========================================================================
Subject Pseudonym : SUBJ________        Study Week   : W__ (Sessions __-__)
Primary Domain    : [knee_gait | ankle_gait | arm_reach | wc_drive | coupled_adl]
Rehab Phase       : [early | middle | late]   Target m* : ____
Valid Coverage    : ____ / ____ episodes (incomplete_count = ____)

SLICE COVERAGE & FUNCTIONAL SUMMARY (Mean across week's valid episodes)
  Acceptable Bar  (A_0.50) : ____%   (Target: >= 60% gait / >= 50% arm,wc)
  Green-Time Bar  (A_0.70) : ____%   (Gate threshold: >= 65% x 2 sessions)
  Mastery Bar     (A_0.85) : ____%   (Late-phase quality indicator)
  Swellmark Score (K_phi)  : ____    (Delta vs. prior week: ____)
  Mean Pain (0-1)          : ____    (Gate ceiling: <= 0.20)
  Instabilities / Aborts   : ____ / ____   (WC Collisions, if any: ____)
  Weakest Link (if Coupled): [knee | ankle | arm | N/A]

ACTIVE ADVISORY FLAGS (S1-P3) & CONJUNCTIVE GATE
  Safety Flags      : [S1: ON/OFF]  [S2: ON/OFF]
  Quality Flags     : [Q1: ON/OFF]  [Q2: ON/OFF]
  Progression Flags : [P1: ON/OFF]  [P2: ON/OFF]  [P3: ON/OFF]
  Conjunctive Gate  : [PASSED | HOLD] (A_0.70>=0.65 x2 + Pain<=0.20 + 0 Aborts)

CLINICIAN REVIEW & NEXT-WEEK PLAN (Human Authority Only)
  Observations      : __________________________________________________
  Next-Week Plan    : [Maintain m* | Step m* | Address compensation | Hold for safety]
  Reviewer Sign-off : __________________________   Date Offset: Day ____

CONSTITUTIONAL METADATA
  advisory_only=True | clinical_action_authorized=False | cure_claim=False
  wet_lab_validation_required=True | actuator_command_issued=False
========================================================================
```
