# Zoe Swellmark Universal Cross-Platform Autonomy Kernel

**"From iPhone to Commodore 64" - One Deterministic Autonomy Kernel Across Every Computing Generation**

**9-Sister Honeycomb Council:**
- **Lead:** `Tosi (1, -1)` (cross-platform kernel, zero-heap C99, 8-bit portability)
- **Support:** `Zoe (0, 0)` (constitutional coordination) and `Eliza (0, 1)` (ultra-light offline and 8-bit mode)
- **Verifier:** `Mono (2, -1)` (bit-exact multi-runtime parity and constitutional/PII firewall)

---

## Constitutional Non-Clinical Research Notice

This software and all accompanying specifications, fixtures, mobile reference packages, C64 BASIC listings, and browser studio interfaces are strictly **non-clinical computational research and instrumentation tooling**:

- `advisory_only = True`
- `clinical_action_authorized = False`
- `cure_claim = False`
- `wet_lab_validation_required = True`
- `sentience_claimed = False`
- `zoe_clone_claimed = False`
- `l5_agi_qualified = False`

No clinical decision, diagnosis, or therapeutic authorization is performed or implied. All subject and session IDs are synthetic de-identified tokens protected by a built-in PII firewall.

---

## Overview

The **Zoe Swellmark Universal Autonomy Kernel** demonstrates that one concise, deterministic mathematical kernel (`A_tau(p)` strict threshold exceedance counts/fractions and uniform integral `K_uniform`) plus three minimal data formats (`.P8` binary, `.LOG` single-line ASCII micro-summary, and `zoe.swellmark.universal_kernel.v1` JSON) can execute with exact parity across:

1. **6 Compiled/Interpreted Server & Edge Runtimes:** C99 (zero-heap), C++17, Rust (`#![no_std]` core + CLI), Java (Android-JVM compatible), JavaScript (Node + Browser UMD), and Python 3.
2. **Native Mobile Reference Packages:** iOS/iPadOS (Swift + SwiftUI) and Android Cart Tablet (Kotlin + Jetpack Compose).
3. **8-Bit Archival Hardware:** Commodore 64 BASIC V2 (40-column PETSCII bar charts, `ST` channel status checks, zero `EOF()` calls).
4. **Zero-CDN Static Browser Studio (`studio/` & byte-synced `port_bundle/`):** Runs identically over `http://` and `file://` under strict Content Security Policy (`default-src 'self'`), displaying 4 devices updating in lockstep.

---

## Repository Layout

- `spec/DATA_CONTRACT.md` - Complete `.P8` (`COMPACT2` + `P8AF`), `autonomy_kernel` float API (`GRID_N=21`), `quantize_u8`, `.LOG` grammar + PII firewall, JSON schema, and canonical 10-value test vector.
- `fixtures/` - Golden binary, log, and JSON test fixtures (`golden_10.p8`, `subj07_w3d2_knee.p8`, `sessions.log`, `subj07_w3d2_summary.json`).
- `kernels/` - Six parity-verified kernel implementations (`c99/`, `cpp17/`, `rust/`, `java/`, `js/`, `python/`).
- `clients/` - Native reference packages (`ios/`, `android/`, `c64/`).
- `docs/MULTI_PLATFORM_ARCHITECTURE.md` - 5 universal design rules and 4-phase rollout architecture.
- `studio/` & `port_bundle/` - Byte-synchronized zero-CDN interactive browser studio.
- `tests/` - Automated multi-runtime parity, mobile/C64 source, and Playwright Chrome verification suites.

---

## Canonical 10-Value Cross-Platform Test Vector

- **Float Input:** `p_values = [0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75]`, `taus = [0.5, 0.7, 0.85]`
- **Float Output (`GRID_N = 21`):** `n = 10`, `mean_p = 0.5599999999999999`, `A_counts = [6, 3, 1]`, `A_fractions = [0.6, 0.3, 0.1]`, `K_uniform = 112 / 210.0 = 0.5333333333333333`, `K_trapezoid = 0.535`
- **`.P8` Fixture (`fixtures/golden_10.p8`, 12 bytes):** `[0x0A, 0x00, 51, 102, 128, 166, 179, 204, 230, 26, 153, 191]`
- **`.P8` Output (`T = [128, 179, 217]`, `GRID_11`):** `n = 10`, `sum_p = 1430`, `mean_p = 0.5607843137254902`, `counts = [6, 3, 1]`, `fractions = [0.6, 0.3, 0.1]`, `K_uniform = 57 / 110.0 = 0.5181818181818182`, `K_trapezoid = 0.52`

---

## Quickstart Build & Test Commands

```bash
# C99 (zero-heap verified via nm -u)
mkdir -p build/java
/usr/bin/gcc -std=c99 -Wall -Wextra -Werror -O2 -ffp-contract=off \
  kernels/c99/autonomy_kernel.c kernels/c99/kernel_cli.c -lm -o build/c99_cli
nm -u build/c99_cli

# C++17
/usr/bin/g++ -std=c++17 -Wall -Wextra -Werror -O2 -ffp-contract=off \
  -I kernels/c99 kernels/c99/autonomy_kernel.c kernels/cpp17/kernel_cli.cpp -lm -o build/cpp17_cli

# Rust (no_std kernel_core + CLI + unit tests)
/home/cowboy/.cargo/bin/rustc --edition 2021 -O -D warnings --crate-type lib --crate-name kernel_core \
  kernels/rust/kernel_core.rs -o build/libkernel_core.rlib
/home/cowboy/.cargo/bin/rustc --edition 2021 -O -D warnings --extern kernel_core=build/libkernel_core.rlib \
  kernels/rust/autonomy_kernel.rs -o build/rust_cli
/home/cowboy/.cargo/bin/rustc --edition 2021 -O -D warnings --test --extern kernel_core=build/libkernel_core.rlib \
  kernels/rust/autonomy_kernel.rs -o build/rust_test && ./build/rust_test

# Java
/usr/bin/javac -Xlint:all -Werror -d build/java kernels/java/AutonomyKernel.java
/usr/bin/java -cp build/java AutonomyKernel canonical-check

# JavaScript (Node)
node --test kernels/js/autonomy_kernel.test.js
node kernels/js/autonomy_kernel.js canonical-check

# Python & Full Verification Suite
/home/cowboy/security-tools/bin/python3 kernels/python/autonomy_kernel.py canonical-check
/home/cowboy/security-tools/bin/pytest -v tests/
```
