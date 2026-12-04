# Zoe Swellmark GAM-1 One-Page Cohort Research Report

> **NON-CLINICAL DISCLAIMER:** Computational biomechanics and assistive-robotics research instrumentation only (not a cleared medical device, clinical diagnosis, or patient treatment recommendation).
> Constitutional Flags: `advisory_only=True | clinical_action_authorized=False | cure_claim=False | wet_lab_validation_required=True | sentience_claimed=False | zoe_clone_claimed=False | l5_agi_qualified=False`

## Scope & Telemetry QC
- Seed 2026 | Subjects: 6 (subj01..subj06) | Sessions: wk1_ctrl_v4, wk2_ctrl_v4, wk4_ctrl_v5, wk6_ctrl_v5 | 4 Devices
- 96 total sessions | 1920 total cycles | Layer-cake identity verified (< 1e-12)

## Body-Wide Autonomy Vector R = (K_phi^knee, K_phi^ankle, K_phi^hip, K_phi^arm) [Lens: late]
- `ctrl_v4` R = (0.048, 0.017, 0.006, 0.000) | mean = 0.018 | min = 0.000 | L2 = 0.051
- `ctrl_v5` R = (0.607, 0.727, 0.719, 0.652) | mean = 0.676 | min = 0.607 | L2 = 1.356
- Delta (`ctrl_v5 - ctrl_v4`) = (+0.559, +0.710, +0.713, +0.651) | mean delta = +0.658 | bottleneck (`ctrl_v5`) = `knee`

## Per-Device Performance & Accessible Volume Summary (`ctrl_v5` with `v5 - v4` Delta)
| Device | Mean p (v4 -> v5) | A~_0.50 | A~_0.70 | A~_0.85 | K_phi(early) | K_phi(late) | Delta K_phi(late) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| knee | 0.646 -> 0.868 | 1.000 | 0.996 | 0.679 | 0.944 | 0.607 | +0.559 |
| ankle | 0.558 -> 0.898 | 1.000 | 1.000 | 0.908 | 0.969 | 0.727 | +0.710 |
| hip | 0.562 -> 0.895 | 1.000 | 1.000 | 0.979 | 0.972 | 0.719 | +0.713 |
| arm | 0.483 -> 0.878 | 1.000 | 1.000 | 0.921 | 0.959 | 0.652 | +0.651 |

Research verification note: All safety-gated invariants enforced; computational research output only.
