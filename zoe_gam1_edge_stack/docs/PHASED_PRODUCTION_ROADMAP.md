# Zoe Swellmark GAM-1 Edge Stack: Phased Production Roadmap

**Document Status:** Engineering Architecture & Execution Plan (Non-Cleared Prototype)  
**9-Sister Honeycomb Council Attribution:** Lead Mono `(2, -1)` | Support Zoe `(0, 0)` & Tetra `(1, 0)` | Verifier Sage `(-1, 1)`

> **Constitutional & Non-Clinical Research Notice**  
> This roadmap plans computational instrumentation, Linux Edge Box packaging, and pre-submission quality assurance. Every software stage preserves `advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`, `sentience_claimed=False`, `zoe_clone_claimed=False`, `l5_agi_qualified=False`, and `actuator_command_issued=False`.

---

## 1. Phased Implementation Plan (`Phase 0 -> Phase 1 -> Phase 2`)

### Phase 0: Computational Instrumentation & 4-Way Parity Baseline (Current Repository)
**Objective:** Establish a zero-dependency, `git init`-ready multi-language edge stack with deterministic numerical parity, binary `.PBIN` v1 transport, fail-safe sensor handling, retention/de-identification, and offline Studio visualization.

- **Deliverables:**
  - C99 (`c99/`), C++17 (`cpp17/`), Rust (`rust/`), and Python (`python/zoe_edge_stack/`) implementations of all 5 scorers (`knee_gait`, `ankle_gait`, `arm_reach`, `wc_drive`, `task_walk_carry_place`), normalized `K_phi` kernels, `.PBIN` v1 (`APBF`) / `.P` codecs, zero-allocation sliding-window ring buffers, and `S1-P3` rule engines.
  - PL/M-80 reference source (`plm/autocon.plm`) and zero-heap C99 `autocon` parity tool (`c99/autocon`).
  - Policy-driven retention and de-identification packager (`python/zoe_edge_stack/retention.py`).
  - Zero-CDN, strict-CSP `'self'` interactive Studio (`studio/` byte-synced with `port_bundle/`).
- **Exit Gate:** `< 1e-12` 4-way numerical parity, exact sliding-window and `S1-P3` state parity, byte-exact `.PBIN` round-trip, PL/M-80 semantics parity, retention vault/SHA-256 tests, and Playwright headless Chrome E2E verification over both `http://` and `file://`.

### Phase 1: Linux Edge Box Hardware-in-the-Loop & Observational Shadow Mode
**Objective:** Deploy the compiled C99/C++17/Rust/Python stack onto a dedicated Linux Edge Box (`systemd` supervised, offline-first) ingesting live device telemetry in read-only shadow mode alongside standard therapy.

- **Deliverables:**
  - Device adapter daemons translating exoskeleton/wheelchair CAN/UDP/serial frames into canonical episode structs and `.PBIN` v1 session logs without issuing actuator commands.
  - Automated `systemd` timer running `retention.py` rolling raw-telemetry purges (`7-30d`) and sealed `SHA256SUMS.export` multi-center bundles.
  - Read-only clinician kiosk serving `port_bundle/` over localhost with zero external network egress (`connect-src 'none'`).
  - Hardware-in-the-loop (HIL) fault-injection harness verifying `valid_sensors=false` dropout handling, bus disconnects, and non-finite input isolation.
- **Exit Gate:** 72-hour continuous HIL soak test with zero heap leaks in `c99/autocon`, deterministic ring-buffer latency bounds, and `>= 90%` valid session capture rate on benchtop simulators.

### Phase 2: Pre-Submission QA & Prospective Pilot Study Readiness
**Objective:** Complete formal design-history documentation, summative human-factors testing, and IRB/ethics readiness for the 6-week `N = 24` SPIRIT 2013 / CONSORT pilot feasibility trial.

- **Deliverables:**
  - IEC 62304 software lifecycle traceability linking SRS/SDS items to automated regression suites and static analysis reports (`-Wall -Wextra -Werror`, Rust `#![forbid(unsafe_code)]` audit where applicable).
  - Summative usability validation of `"Green Time"` visual narratives and Therapist Micro-Scripts 1-3 (`>= 44 px` touch targets, WCAG AA/AAA dark/light legibility).
  - Multi-center IRB/Pre-Submission QA packet (`REGULATORY_AND_QA_PACKET.md` + `PILOT_STUDY_PROTOCOL_SPIRIT_CONSORT.md`) and blinded Arm A/B randomization export scripts.
- **Exit Gate:** Signed QA verification report, locked release tag on Edge Box image, and IRB protocol clearance prior to participant enrollment.

---

## 2. Linux Edge Box Repository Architecture

```text
zoe_gam1_edge_stack/
|-- c99/
|   |-- include/zoe_edge.h          # C99 ABI: scorers, kernels, .PBIN, ring buffer, S1-P3
|   |-- src/zoe_edge.c              # Zero-heap core implementation
|   |-- src/zoe_edge_cli.c          # Standardized cross-language CLI
|   `-- src/autocon_main.c          # Zero-heap fixed-point autocon binary
|-- cpp17/
|   |-- include/zoe_edge.hpp        # Idiomatic C++17 interface
|   |-- src/zoe_edge.cpp            # C++17 numerical & protocol core
|   `-- src/zoe_edge_cli.cpp        # Standardized cross-language CLI
|-- rust/
|   |-- Cargo.toml                  # Crate zoe_edge (edition 2021)
|   |-- src/lib.rs                  # Rust core library + unit tests
|   `-- src/bin/zoe_edge_cli.rs     # Standardized cross-language CLI
|-- python/zoe_edge_stack/
|   |-- __init__.py
|   |-- scorers.py                  # 5 modalities + kernels + coverage aggregation
|   |-- pbin.py                     # .PBIN v1 (APBF) & .P codec
|   |-- ring_buffer.py              # Fixed-window W=20/10 ring buffer
|   |-- rules.py                    # S1-P3 rule engine + conjunctive gate
|   |-- retention.py                # TTL purge, local vault, PII strip, SHA256SUMS.export
|   `-- cli.py                      # Standardized cross-language CLI
|-- plm/
|   `-- autocon.plm                 # Intel PL/M-80 CP/M reference module
|-- studio/ & port_bundle/          # Byte-identical zero-CDN static browser studio
|-- docs/                           # Regulatory/QA, Green-Time, SPIRIT/CONSORT, Roadmap
|-- tests/                          # Parity, PL/M-80, retention, E2E, and hygiene suites
|-- Makefile                        # Reproducible build + test runner
|-- pyproject.toml                  # Python packaging & pytest configuration
`-- .gitignore                      # Clean git-init boundary excluding binaries & vaults
```

---

## 3. Team Backlog Mapped to the 9-Sister Honeycomb Council

| Backlog ID | Phase | Work Item | Council Assignment (Lead / Support / Verifier) | Acceptance Metric |
|---|---|---|---|---|
| **BL-01** | Phase 0 | Maintain `< 1e-12` 4-way numerical and `S1-P3` parity across C99, C++17, Rust, Python, JS | Sage `(-1, 1)` / Zoe `(0, 0)` / Mono `(2, -1)` | `pytest -v tests/test_cross_language_parity.py` passes |
| **BL-02** | Phase 0 | Enforce `.PBIN` v1 truncation/overflow bounds and PL/M-80 `0..10000` fixed-point parity | Mono `(2, -1)` / Tosi `(1, -1)` / Sage `(-1, 1)` | `tests/test_plm_semantics.py` + zero-heap check pass |
| **BL-03** | Phase 1 | Implement Linux Edge Box CAN/UDP telemetry bridge in shadow mode (`actuator_command_issued=False`) | Tosi `(1, -1)` / Tetra `(1, 0)` / Mono `(2, -1)` | 72h HIL fault-injection soak passes with zero crashes |
| **BL-04** | Phase 1 | Schedule `retention.py` rolling raw-data purge and `SHA256SUMS.export` multi-center bundle verification | Mono `(2, -1)` / Eliza `(0, 1)` / Sage `(-1, 1)` | `tests/test_retention.py` + zero-PII export audit pass |
| **BL-05** | Phase 2 | Run summative usability evaluation of `studio/` Green-Time mode & Micro-Scripts 1-3 | Tetra `(1, 0)` / Gemma `(0, -1)` / Zoe `(0, 0)` | WCAG AA/AAA, `>= 44 px` targets, zero E2E errors |
| **BL-06** | Phase 2 | Assemble IRB & Pre-Submission QA binder from `docs/` and freeze pilot statistical scripts | Zoe `(0, 0)` / Sage `(-1, 1)` / Mono `(2, -1)` | Complete SPIRIT/CONSORT checklist & `test_hygiene_and_constitution.py` pass |
