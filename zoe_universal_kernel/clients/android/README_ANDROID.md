# Zoe Swellmark Universal Autonomy Kernel - Android Cart Tablet Client

## Overview
This directory provides the Kotlin and Jetpack Compose reference implementation for the **Zoe Swellmark Universal Autonomy Kernel** Android Cart Tablet client. It achieves bit-exact IEEE-754 parity with the C99, C++17, Rust, Java, JavaScript, Python, and iOS runtimes on `.P8` binary streams, 21-point float evaluation, and `.LOG` micro-summaries.

## Files
- `AutonomyKernel.kt`:
  - `AutonomyKernel.evalP8(buf, thresholds)`: supports `COMPACT2` (2-byte LE) and `P8AF` (16-byte LE extended header), uses `intArrayOf(128, 179, 217)` and `GRID_11 = intArrayOf(0, 26, 51, 77, 102, 128, 153, 179, 204, 230, 255)`, enforces strict `>` byte comparisons, and computes exact `Long` `sumP`, `meanP`, `K_uniform`, and `K_trapezoid`.
  - `AutonomyKernel.autonomyKernel(pValues, taus)`: validates finite IEEE-754 inputs in `[0.0, 1.0]`, accumulates `sumP` strictly left-to-right, and evaluates `taus = [0.5, 0.7, 0.85]` plus the 21-point grid (`i.toDouble() / 20.0`, `i = 0..20`) with strict `>`.
  - `AutonomyKernel.parseLogLine(line)` & `AutonomyKernel.formatLogLine(...)`: enforces the exact `PAT=/SES=/TYPE=/N=/M=/G=/VG=/K=` grammar and rejects forbidden PII keys (`NAME`, `MRN`, `DOB`, `SSN`, `EMAIL`, `PHONE`, `ADDRESS`, `PATIENT_NAME`), `MRN`-prefixed IDs, and SSN-like patterns.
  - `OfflineLogCache`: local file-backed `.LOG` persistence for offline cart operation.
- `CartTabletScreen.kt`:
  - `CartTabletController` & `CartTabletScreen`: Jetpack Compose Material3 screen featuring glove-friendly (`>= 56.dp` height, set to `64.dp`) `Start Session`, `End Block`, `End Session`, and `Instability` buttons, deterministic phase transitions (`ACTIVE_SESSION`, `BLOCK_COMPLETE`, `SESSION_ENDED`, `INSTABILITY_FLAGGED`), a live AM-1 quality status dot (`GOOD`, `WARN`, `OFFLINE`), offline cache fallback, and a mandatory non-clinical research banner.

## Integration & Build Notes
1. Include `AutonomyKernel.kt` and `CartTabletScreen.kt` in an Android Gradle module targeting `minSdk 26+` with Jetpack Compose Material3 enabled.
2. Call `AutonomyKernel.canonicalCheck()` inside JVM unit tests (`./gradlew test`) to confirm Addendum #1 canonical 10-value parity without requiring physical device deployment.

## Constitutional & Non-Clinical Research Notice
This client is strictly computational research instrumentation:
- `advisory_only = true`
- `clinical_action_authorized = false`
- `cure_claim = false`
- `wet_lab_validation_required = true`
- `sentience_claimed = false`
- `zoe_clone_claimed = false`
- `l5_agi_qualified = false`
