# Multi-Platform Rollout Architecture - Zoe Swellmark Universal Autonomy Kernel

**Brand:** Zoe Swellmark (`Universal Autonomy Kernel`)  
**Scope:** "From iPhone to Commodore 64" Cross-Platform Non-Clinical Autonomy Instrumentation  
**9-Sister Honeycomb Council:**
- **Lead:** `Tosi (1, -1)` - Cross-platform kernel portability, bare-metal / C99 / 8-bit boundary discipline
- **Support:** `Zoe (0, 0)` (constitutional synthesis and 4-phase orchestration) and `Eliza (0, 1)` (ultra-light offline and 8-bit safe-mode discipline)
- **Verifier:** `Mono (2, -1)` - Bit-exact 6-runtime IEEE-754 parity, PII firewall, and zero-CDN / constitutional verification

---

## 1. Constitutional Invariants (Enforced Across Every Tier)

Every runtime, native client, C64 program, browser bundle, and fixture in this repository operates strictly as non-clinical computational research and instrumentation tooling:

- `advisory_only = True`
- `clinical_action_authorized = False`
- `cure_claim = False`
- `wet_lab_validation_required = True`
- `sentience_claimed = False`
- `zoe_clone_claimed = False`
- `l5_agi_qualified = False`

No component issues clinical decisions, diagnoses, or treatment directives, and all session identifiers are synthetic de-identified labels protected by a strict `.LOG` PII firewall.

---

## 2. Five Universal Design Rules

1. **Compute `p(x)` at the Edge; Emit Compact Scalar Probabilities:**  
   Sensor pipelines, biomechanics models, or local signal estimators produce normalized scalar confidence scores `p(x) in [0.0, 1.0]` (or quantized `uint8` `0..255`) directly at the edge. Downstream dashboards, mobile apps, and archival consoles consume only compact scalar series rather than raw sensor waveforms.

2. **Use Simple Threshold Counts/Fractions `A_tau(p)` and Uniform Integral `K_uniform`:**  
   All platforms evaluate the exact same threshold-exceedance operator (`1[p > tau]` with strict `>`):
   - Threshold counts and fractions `A_tau(p)` at fixed reference levels.
   - Uniform integral `K_uniform` across a standardized threshold grid (`GRID_11` for `.P8` bytes, `GRID_N = 21` for float vectors), yielding bounded, interpretable, order-independent summaries.

3. **Standardize on `.P8` Binary, `.LOG` ASCII Micro-Summary, and JSON Summary Formats:**  
   - **`.P8` Binary:** Compact 2-byte header (`[N_lo, N_hi]` + `N` uint8 bytes) for constrained 8-bit/embedded hardware, plus auto-detected `P8AF` 16-byte header for `N > 65535` or `N == 14416` `"AF"` collision safety.
   - **`.LOG` Micro-Summary:** Single-line 8-field ASCII record (`PAT=...;SES=...;TYPE=...;N=...;M=...;G=...;VG=...;K=...`) readable by serial ports, shell scripts, mobile clients, and Commodore 64 disk/tape channels alike.
   - **JSON Summary:** Standardized `zoe.swellmark.universal_kernel.v1` schema carrying explicit constitutional flags, `.P8` metrics, and roundtrip `.LOG` line.

4. **Assume Zero OS or Network Reliability:**  
   Every target runtime operates deterministically offline with local buffers and single-pass execution:
   - Zero heap allocation in the C99 core and Rust `#![no_std]` library.
   - Local cached summaries and AirDrop/Files import on iOS; local fallback cache on Android Cart Tablet.
   - Zero external CDNs and full `file://` parity in the static browser studio.
   - `ST` status register checks (zero `EOF()` bug) in Commodore 64 BASIC V2.

5. **Share Default Thresholds `[0.50, 0.70, 0.85]` (`[128, 179, 217]`) Across Every Generation:**  
   Every runtime defaults to `taus = [0.50, 0.70, 0.85]` in float mode and `T_DEFAULT = [128, 179, 217]` in `.P8` byte mode (`quantize_u8(0.50) = 128`, `quantize_u8(0.70) = 179`, `quantize_u8(0.85) = 217`), ensuring identical `Coverage (0.50)`, `Good (0.70)`, and `Very Good (0.85)` gauges from a 1982 6502 microcomputer to modern mobile and server hardware.

---

## 3. Four-Phase Multi-Platform Rollout

### Phase 1: Edge Core + Static Browser Studio
- **Runtimes:** C99 (zero-heap, streaming 4 KiB stack buffer), C++17 wrapper, Rust (`#![no_std]` `kernel_core` + `std` CLI), Java (Android-JVM compatible), JavaScript (zero-dependency UMD/IIFE), and Python 3 (stdlib reference oracle).
- **Studio (`studio/` and byte-synced `port_bundle/`):** Zero-CDN static HTML/CSS/JS running identically over `http://` and `file://` under strict Content Security Policy (`default-src 'self'`), displaying 4 synchronized device views, a 6-runtime parity proof matrix, `.P8` hex inspector, and `.LOG` validator.
- **Gate:** Bit-exact IEEE-754 parity (`0` ULP difference) across all 6 CLIs and full Playwright verification in headless Chrome.

### Phase 2: Android Cart Tablet (`clients/android/`)
- **Stack:** Kotlin + Jetpack Compose (`AutonomyKernel.kt`, `CartTabletScreen.kt`).
- **Role:** Cart-mounted bench/field instrumentation controller featuring glove-friendly (`>= 56.dp`) `Start Session`, `End Block`, `End Session`, and `Instability` triggers, live AM-1 quality status dot, deterministic phase state machine, and offline summary caching.
- **Contract Link:** Runs the identical `.P8` (`[128, 179, 217]`), 21-point float `autonomyKernel`, and `.LOG` validator locally on-device with zero cloud dependency.

### Phase 3: iOS / iPadOS Companion + `.P8` Import (`clients/ios/`)
- **Stack:** Swift + SwiftUI (`AutonomyKernel.swift`, `AutonomyDashboardView.swift`).
- **Role:** Portable research viewer supporting local Wi-Fi `http://am1.local/api/...` polling via `URLSession`, offline cached summaries via `FileManager`, and direct `.P8`/`.LOG` import via Files/AirDrop (`.fileImporter`).
- **Contract Link:** Computes exact Swift `UInt8` `.P8` metrics and 21-point float `autonomyKernel` trends locally, rendering the coverage donut, Good/Very Good gauges, and constitutional research banner.

### Phase 4: Commodore 64 Console (`clients/c64/`)
- **Stack:** Commodore 64 BASIC V2 (`clients/c64/micro_and_p8.bas`).
- **Role:** Minimal-footprint archival and independent 8-bit proof target verifying that the kernel's data contract and algorithm survive a 40-year hardware span with zero architectural redesign.
- **Hardware Adaptation:**
  - Reads sequential `.P8` binary bytes (`COMPACT2` and `P8AF` headers) and `.LOG` ASCII lines using `GET#` and `ST` status checks (`IF (ST AND 64) <> 0`), avoiding the C64 `EOF()` trap and handling `CHR$(0)` empty-string reads (`""`).
  - Uses unique 2-character variable prefixes and avoids BASIC V2 reserved keyword substrings (`ST`, `TO`, `IF`, `OR`, `ON`, `AND`, etc.) inside variable names.
  - Renders 40-column PETSCII bar charts on a `40x25` screen.
  - Achieves integer-exact parity on all `.P8` counts and sums, and `<= 1e-6` tolerance on 40-bit MBF BASIC floating-point fractions.

---

## 4. Verification and Parity Guarantees

| Tier | Arithmetic | `.P8` Parity | Float `autonomy_kernel` Parity | `.LOG` Grammar + PII Firewall |
|---|---|---|---|---|
| C99 / C++17 / Rust / Java / JS / Python | IEEE-754 binary64 | Exact (`0` ULP, exact integer counts) | Exact (`0` ULP, exact `grid_21_counts`) | Strict 8-key ASCII + PII rejection |
| Swift (iOS) & Kotlin (Android) | IEEE-754 binary64 (`Double`) | Exact (`[128, 179, 217]`, `GRID_11`) | Exact (`GRID_N = 21`) | Strict 8-key ASCII + PII rejection |
| Commodore 64 BASIC V2 | 40-bit MBF float + integer counts | Integer-exact counts & `sum_p` | `<= 1e-6` MBF tolerance | Parses `PAT=/SES=/TYPE=/N=/M=/G=/VG=/K=` |
