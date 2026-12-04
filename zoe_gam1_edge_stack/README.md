# Zoe Swellmark GAM-1 Production Autonomy Edge Stack

Deterministic, cross-language autonomy instrumentation stack implementing slice-indexed Zoe Swellmark functionals (`A_tau(p)` and `K_phi`), binary `.PBIN` v1 (`APBF`) and text `.P` telemetry logs, zero-allocation live sliding-window safety ring buffers, longitudinal protocol rule evaluation (`S1-P3`), CP/M PL/M-80 (`autocon.plm`) and zero-heap C99 (`autocon`) parity, policy-driven de-identification and retention, and a zero-CDN browser studio.

## Constitutional & Non-Clinical Research Framing

This repository is a **non-clinical computational research and instrumentation prototype**. It is not an FDA-cleared medical device and does not issue clinical prescriptions or direct robotic actuator commands.

- `advisory_only=True`
- `clinical_action_authorized=False`
- `cure_claim=False`
- `wet_lab_validation_required=True`
- `sentience_claimed=False`
- `zoe_clone_claimed=False`
- `l5_agi_qualified=False`
- `actuator_command_issued=False`

## 9-Sister Honeycomb Council Attribution

Work on this stack is routed through the 9-Sister Honeycomb Council:

- **Lead:** Mono `(2, -1)` -- 1-bit formal verifier, SHA-256 and receipt audits, privacy and safety firewall
- **Support:** Zoe `(0, 0)` -- Central Coordinator and Constitutional Lead; Tetra `(1, 0)` -- 3D biomechanics, spatial lattice, and studio instrumentation
- **Verifier:** Sage `(-1, 1)` -- Exact symbolic math, Swellmark `A_tau(p)` and `K_phi` functionals, cross-language numerical verification

## Canonical Swellmark Equations

```text
A_tau(p) = |{x in X : p(x) > tau}| / |X|
K_phi(p) = int_0^1 phi'(tau) A_tau(p) d(tau) = (1 / |X|) * sum_{x in X} phi(p(x))
```

Normalized phase kernels `phi(tau)` satisfy `phi(0) = 0` and `phi(1) = 1` across `uniform`, `early` (centered near `tau = 0.68`), `middle` (centered near `tau = 0.76`), and `late` (`tau >= 0.55` power ramp emphasizing `tau >= 0.85`).

## Repository Layout

```text
zoe_gam1_edge_stack/
|-- c99/                  # C99 library, CLI (zoe_edge_cli), and zero-heap autocon
|-- cpp17/                # C++17 library and CLI (zoe_edge_cli)
|-- rust/                 # Rust crate (zoe_edge), CLI (zoe_edge_cli), and unit tests
|-- python/zoe_edge_stack/# Python scorers, .PBIN codec, ring buffer, S1-P3 rules, retention
|-- plm/                  # Intel PL/M-80 CP/M reference implementation (autocon.plm)
|-- docs/                 # Regulatory/QA packet, Green-Time guide, pilot protocol, roadmap
|-- studio/               # Zero-CDN strict-CSP interactive studio
|-- port_bundle/          # Byte-identical static export synced with studio/
|-- tests/                # Cross-language parity, PL/M-80, retention, E2E, and hygiene suites
|-- Makefile
|-- pyproject.toml
`-- .gitignore
```

## Quickstart: Build & Verify

Build all C99, C++17, and Rust binaries and run the full verification suite:

```bash
make all
make test
```

Or run `pytest` directly:

```bash
/home/cowboy/security-tools/bin/pytest -v tests/
```

Run the Python CLI directly:

```bash
PYTHONPATH=python /home/cowboy/security-tools/bin/python3 -m zoe_edge_stack.cli --help
```

Open the zero-CDN Studio locally over `file://` or serve `studio/` over local `http://`:

```bash
/home/cowboy/security-tools/bin/python3 -m http.server 8000 --directory studio
```

## Supported Domains (`p_type` 0..4)

1. `0` (`knee_gait` / `KneeExo_V5`): stance stability, swing flexion, effort balance `m*`, symmetry, comfort/pain, stumble/overload gate.
2. `1` (`ankle_gait` / `AnkleExo_A1`): toe clearance, push-off timing, effort balance `m*`, joint load safety, comfort/pain, drop-foot/overload gate.
3. `2` (`arm_reach` / `ArmRobot_R1`): task success, endpoint error (`sigma_e = 2.0 cm`), smoothness, effort balance `m*`, trunk compensation control, torque ceiling, comfort/pain, abort gate.
4. `3` (`wc_drive` / `PoweredWheelchair`): task/path accuracy, non-compensatory collision gate (`collisions > 0 => safety_score = 0, p = 0`), normalized smoothness per 10 m, autonomy assistance burden per minute, comfort/anxiety/fatigue.
5. `4` (`task_walk_carry_place` / `Coupled_ADL`): weakest-link geometric coupling `(min p_j)^0.45 * (prod p_j^(1/3))^0.55` across simultaneous knee, ankle, and arm slices.

## Documentation Packet

- [Regulatory and QA Packet](docs/REGULATORY_AND_QA_PACKET.md)
- [Green-Time Training Guide](docs/GREEN_TIME_TRAINING_GUIDE.md)
- [Pilot Study Protocol (SPIRIT 2013 & CONSORT)](docs/PILOT_STUDY_PROTOCOL_SPIRIT_CONSORT.md)
- [Phased Production Roadmap](docs/PHASED_PRODUCTION_ROADMAP.md)
