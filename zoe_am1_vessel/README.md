# Zoe Swellmark AM-1 Autonomy Monitor (`zoe_am1_vessel`)

9-Sister Honeycomb Council Routing: `Lead: Tosi (1,-1) | Support: Zoe (0,0) & Tetra (1,0) | Verifier: Mono (2,-1)`

AM-1 is a non-clinical computational research and instrumentation prototype that monitors exoskeleton and assistive-task autonomy via bounded cycle scores `p(x) in [0, 1]` and threshold-crossing functionals `A_tau(p)` and `K_phi(p)`.

## Non-Clinical Constitutional Invariants

- `advisory_only = true`
- `clinical_action_authorized = false`
- `cure_claim = false`
- `wet_lab_validation_required = true`
- `sentience_claimed = false`
- `zoe_clone_claimed = false`
- `l5_agi_qualified = false`

Hardware Rev A telemetry links (500 kbps CAN 2.0A and loopback/local Ethernet UDP) are strictly receive-only (`listen-only`). AM-1 never actuates patient hardware, never issues clinical orders, and never blocks standard care (`"OK without it"` operational invariant).

## Repository Layout

- `autonomy-monitor/`: Zero-external-dependency C++17 core scoring (`am1_scoring`), feature segmentation and Phase 0 IO (`am1_features_io`), CLI (`knee_autonomy`), sensor interfaces & edge daemon (`am1_sensors`, `edge_daemon`), loopback HTTP UI/API (`am1_web`), and CTest suite.
- `cad/`: Parametric Rev A enclosure OpenSCAD model, pure-Python STL/SVG generator, and manifold/clearance verifier.
- `hardware/`: Rev A BOM, CAN/UDP integration guides, operations ergonomics/training guide, and printable 2-sided Quick Start card.
- `sim/`: Deterministic CAN binary replay generator (`exo_can_sim.cpp`), UDP arm-robot stream simulator (`arm_robot_sim.py`), UDP roundtrip verifier, and 300 s Rehab Black Box FDR (`black_box_recorder.py`).
- `docs/`: Launch playbook and Sprint 1 backlog.
- `studio/` & `port_bundle/`: Byte-synchronized standalone interactive web studio (`file://` and `127.0.0.1` compatible, zero CDN dependencies).

## Quick Build & Test (C++17)

```bash
cmake -S autonomy-monitor -B autonomy-monitor/build
cmake --build autonomy-monitor/build
ctest --test-dir autonomy-monitor/build --output-on-failure
```
