# Zoe Swellmark Universal Autonomy Kernel - iOS / iPadOS Reference Client

## Overview
This directory provides the native Swift / SwiftUI reference client for the **Zoe Swellmark Universal Autonomy Kernel** on iOS and iPadOS. It implements exact IEEE-754 binary64 float evaluation, exact integer `.P8` evaluation, `.LOG` micro-summary validation with a PII firewall, local Wi-Fi synchronization with `http://am1.local/api/...`, offline `FileManager` caching, and Files / AirDrop `.P8` and `.LOG` import.

## Files
- `AutonomyKernel.swift`:
  - `AutonomyKernel.evalP8(data:thresholds:)`: auto-detects `COMPACT2` (2-byte LE header) and `P8AF` (16-byte LE extended header), enforces strict `>` comparisons against `thresholds = [128, 179, 217]` and `grid11 = [0, 26, 51, 77, 102, 128, 153, 179, 204, 230, 255]`, computes exact `UInt64` `sumP`, `meanP`, `K_uniform`, and `K_trapezoid`.
  - `AutonomyKernel.autonomyKernel(pValues:taus:)`: validates finite IEEE-754 inputs in `[0.0, 1.0]`, sums left-to-right, and evaluates `taus = [0.5, 0.7, 0.85]` plus the 21-point grid (`Double(i) / 20.0`, `i = 0..20`) with strict `>`.
  - `AutonomyKernel.parseLogLine(_:)` & `AutonomyKernel.formatLogLine(pat:ses:type:p8:)`: strict 8-field parser (`PAT`, `SES`, `TYPE`, `N`, `M`, `G`, `VG`, `K`) rejecting forbidden PII keys (`NAME`, `MRN`, `DOB`, `SSN`, `EMAIL`, `PHONE`, `ADDRESS`, `PATIENT_NAME`), `MRN`-prefixed IDs, and SSN-like IDs.
  - `AM1LocalClient`: async `URLSession` client targeting `http://am1.local/api/summary/latest`, `/api/logs/sessions`, and `/api/p8/<sessionId>`.
  - `OfflineSummaryStore`: `FileManager` + `JSONEncoder`/`JSONDecoder` cache in Application Support for zero-network resilience.
  - `P8DocumentImporter`: security-scoped Files / AirDrop importer for `.p8` and `.log` artifacts.
- `AutonomyDashboardView.swift`:
  - SwiftUI dashboard rendering the `K_uniform` coverage donut, Good (`G`) and Very Good (`VG`) gauges, session trend chart, `.fileImporter` trigger, `am1.local` sync action, and mandatory non-clinical research banner.

## Integration Notes
1. Add `AutonomyKernel.swift` and `AutonomyDashboardView.swift` to an iOS 16+ / iPadOS 16+ SwiftUI app target.
2. Because `AM1LocalClient` uses local-network HTTP (`http://am1.local/api/...`) on an isolated lab subnet, configure `NSAppTransportSecurity` (`NSAllowsLocalNetworking = true`) and `NSLocalNetworkUsageDescription` in `Info.plist`.
3. Call `AutonomyKernel.canonicalCheck()` at startup or in XCTest to verify Addendum #1 canonical 10-value float and `.P8` parity.

## Constitutional & Non-Clinical Research Notice
This client is strictly computational research instrumentation:
- `advisory_only = true`
- `clinical_action_authorized = false`
- `cure_claim = false`
- `wet_lab_validation_required = true`
- `sentience_claimed = false`
- `zoe_clone_claimed = false`
- `l5_agi_qualified = false`
