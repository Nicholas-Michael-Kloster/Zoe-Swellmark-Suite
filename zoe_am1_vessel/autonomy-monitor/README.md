# `autonomy-monitor` - Zoe Swellmark AM-1 C++17 Core

Zero-external-dependency C++17 monorepo implementing AM-1 autonomy scoring across 7 modalities, `A_tau(p)` / `K_phi(p)` functionals, heel-strike gait cycle feature segmentation, Phase 0 `.p` / `SUMMARY.txt` / `SUMMARY.json` IO, `knee_autonomy` CLI, receive-only sensor interfaces, `edge_daemon`, and a loopback (`127.0.0.1`) POSIX HTTP API and UI.

## Non-Clinical Framing

All outputs carry explicit non-clinical constitutional invariants:
- `advisory_only = true`
- `clinical_action_authorized = false`
- `cure_claim = false`
- `wet_lab_validation_required = true`
- `sentience_claimed = false`
- `zoe_clone_claimed = false`
- `l5_agi_qualified = false`

## 7 Scoring Modalities (Strict `1.000000` Weight Normalization)

1. `knee_gait`: `{1/3, 2/9, 1/6, 1/6, 1/9}` (normalized by `10/9` from early `0.90`-sum draft `{0.30, 0.20, 0.15, 0.15, 0.10}`)
2. `ankle_gait`: `{0.30, 0.25, 0.20, 0.15, 0.10}`
3. `arm_reach`: `{0.30, 0.25, 0.20, 0.15, 0.10}`
4. `wc_drive`: `{0.35, 0.25, 0.15, 0.15, 0.10}`
5. `functional_task`: `{0.35, 0.25, 0.15, 0.15, 0.10}`
6. `sit_to_stand` (Universal Dock non-exo): `{0.25, 0.20, 0.20, 0.20, 0.15}`
7. `unassisted_gait` (Universal Dock non-exo): `{0.25, 0.20, 0.25, 0.15, 0.15}`

## Build & Test

```bash
cmake -S . -B build
cmake --build build
ctest --test-dir build --output-on-failure
```
