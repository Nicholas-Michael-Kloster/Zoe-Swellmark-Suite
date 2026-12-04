# Zoe Swellmark Universal Autonomy Kernel - Binary, Text, and JSON Data Contract

**Brand:** Zoe Swellmark (`Universal Autonomy Kernel`)  
**9-Sister Honeycomb Council:** Lead `Tosi (1, -1)` | Support `Zoe (0, 0)` & `Eliza (0, 1)` | Verifier `Mono (2, -1)`  
**Framing:** Strictly non-clinical computational research and instrumentation tooling (`advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`, `sentience_claimed=False`, `zoe_clone_claimed=False`, `l5_agi_qualified=False`).

---

## 1. Cross-Platform Determinism and Numeric Precision

Every IEEE-754 runtime (C99, C++17, Rust, Java, JavaScript, Python, Swift, and Kotlin) MUST achieve **bit-exact IEEE-754 binary64 parity** (0 ULP difference on every numeric output and exact integer equality on all counts and sums).

- **C99 / C++17 Compiler Requirement:** Compile with `-ffp-contract=off` so fused multiply-add (FMA) contraction cannot alter binary64 rounding. Serialize floats via `snprintf("%.17g", val)` for lossless IEEE-754 binary64 roundtrip.
- **Commodore 64 BASIC V2 Note:** The 6502 BASIC V2 interpreter stores floating-point numbers in 40-bit Microsoft Binary Format (MBF). C64 parity is **integer-exact** on all `.P8` byte sums and counts, and within `<= 1e-6` MBF tolerance on BASIC floating-point fractions.

---

## 2. Strict Inequality Rule (`>`)

All threshold and grid evaluations MUST use **strict greater-than** (`>`), matching the canonical Swellmark definition `A_tau(p) = sum_j 1[p(x_j) > tau]`:

- **Float mode:** `1[p > tau]` - boundary equality `p == tau` is **NOT** counted.
- **`.P8` uint8 byte mode:** `1[p_byte > thresh_byte]` - boundary equality `p_byte == thresh_byte` is **NOT** counted.

---

## 3. Binary `.P8` Universal Format v1

The `.P8` format encodes `N` quantized scalar probabilities `p_byte in 0..255` as a compact binary stream supporting both an ultra-minimal 2-byte header (suitable for 8-bit microcomputers and embedded buffers) and an explicit 16-byte typed header (`P8AF`) for large or colliding payloads.

### 3.1 Header Variants

#### Variant A: Compact 2-Byte Header (`COMPACT2`)
- **Offset `0..1` (2 bytes):** `[N_lo, N_hi]` (`uint16 LE`, `N = buf[0] | (buf[1] << 8)`, `0 <= N <= 65535`).
- **Offset `2 .. 2 + N - 1` (`N` bytes):** `N` payload bytes (`uint8`, each in `0..255`).
- **Total file size:** `2 + N` bytes.

#### Variant B: Extended 16-Byte Typed Header (`P8AF`)
- **Offset `0..3` (4 bytes):** ASCII magic `P8AF` (`[0x50, 0x38, 0x41, 0x46]`).
- **Offset `4..5` (2 bytes):** `version` (`uint16 LE`, MUST equal `1`).
- **Offset `6..7` (2 bytes):** `flags` (`uint16 LE`, MUST equal `0` in v1).
- **Offset `8..11` (4 bytes):** `N` (`uint32 LE`, `0 <= N <= 1048576`).
- **Offset `12..15` (4 bytes):** `reserved` (`uint32 LE`, MUST equal `0`).
- **Offset `16 .. 16 + N - 1` (`N` bytes):** `N` payload bytes (`uint8`, each in `0..255`).
- **Total file size:** `16 + N` bytes.

### 3.2 Auto-Detection, Validation, and `N = 14416` `"AF"` Collision Rule

Every decoder MUST run the following deterministic auto-detection algorithm:

1. **Step 1 (`P8AF` check):** If `len(buf) >= 16` AND `buf[0..4] == [0x50, 0x38, 0x41, 0x46]`:
   - Parse `version` (`u16 LE`), `flags` (`u16 LE`), `N` (`u32 LE`), `reserved` (`u32 LE`).
   - Reject if `version != 1`, `flags != 0`, `reserved != 0`, `N > 1048576`, or `len(buf) != 16 + N`.
   - Set `header_type = "P8AF"`, `payload = buf[16 .. 16 + N]`.
2. **Step 2 (`COMPACT2` fallback):** Otherwise:
   - Reject if `len(buf) < 2`.
   - `N = buf[0] | (buf[1] << 8)`.
   - Reject if `len(buf) != 2 + N`.
   - Set `header_type = "COMPACT2"`, `payload = buf[2 .. 2 + N]`.

**Truncated `P8AF` Protection:** A truncated `P8AF` buffer of length `4..15` starts with `[0x50, 0x38, 0x41, 0x46]`, so Step 2 interprets `N = 0x3850 = 14416`, which fails `len(buf) != 2 + 14416`.

**Collision Precedence and Mandatory Encoder Rule:**
In `COMPACT2`, a payload of length `N = 14416` (`0x3850`, little-endian bytes `[0x50, 0x38]` = `"P8"`) whose first two payload bytes are `[65, 70]` (`"AF"`) would produce `[0x50, 0x38, 0x41, 0x46, ...]` = `"P8AF..."`, colliding with the `P8AF` magic.
- On **decode**, `P8AF` magic ALWAYS takes precedence when `len(buf) >= 16`.
- On **encode**, every encoder MUST emit `P8AF` (never `COMPACT2`) whenever:
  `N > 65535` **OR** `(N == 14416 && len(payload) >= 2 && payload[0] == 65 && payload[1] == 70)`.

### 3.3 Exact `.P8` Byte Computation (`eval_p8`)

- **Default Threshold Bytes (`T_DEFAULT`):** `T = [128, 179, 217]` (representing `tau = [0.50, 0.70, 0.85]`).
- **Canonical 11-Point `.P8` Grid (`GRID_11`):**
  `GRID_11 = [0, 26, 51, 77, 102, 128, 153, 179, 204, 230, 255]`
  (corresponding to `quantize_u8(k / 10.0)` for `k = 0..10`).

**Case `N == 0` (Empty Input):**
- `n = 0`, `sum_p = 0`, `mean_p = 0.0`
- `counts = [0; len(T)]`, `fractions = [0.0; len(T)]`
- `grid_11_counts = [0; 11]`
- `K_uniform = 0.0`, `K_trapezoid = 0.0`

**Case `N > 0`:**
1. `sum_p` (`uint64`): exact integer sum `sum_{j=0}^{N-1} (uint64)payload[j]`.
2. `mean_p` (`float64`): `(double)sum_p / (255.0 * (double)N)` (single IEEE-754 division; zero loop float drift).
3. For each `i` in `0 .. len(T) - 1`:
   - `counts[i]` (`uint64`): count of `j` where `payload[j] > T[i]`.
   - `fractions[i]` (`float64`): `(double)counts[i] / (double)N`.
4. For each `k` in `0 .. 10`:
   - `grid_11_counts[k]` (`uint64`): count of `j` where `payload[j] > GRID_11[k]`.
5. `grid_sum` (`uint64`): `sum_{k=0}^{10} grid_11_counts[k]`.
6. `K_uniform` (`float64`): `(double)grid_sum / (11.0 * (double)N)` (exact mean of the 11 threshold fractions `sum(frac_k) / 11.0`, computed with one IEEE-754 division).
7. `K_trapezoid` (`float64`, diagnostic quadrature note):
   `((double)grid_11_counts[0] * 0.5 + (double)(sum_{k=1}^{9} grid_11_counts[k]) + (double)grid_11_counts[10] * 0.5) / (10.0 * (double)N)`.

---

## 4. Canonical Float API (`autonomy_kernel(p_values, taus)`)

### 4.1 Inputs and Validation
- `p_values`: sequence of finite IEEE-754 `float64` values in `[0.0, 1.0]`. Reject `NaN`, `+Inf`, `-Inf`, `< 0.0`, or `> 1.0`.
- `taus`: sequence of finite IEEE-754 `float64` thresholds in `[0.0, 1.0]` (default `[0.5, 0.7, 0.85]`). Reject `NaN`, `+Inf`, `-Inf`, `< 0.0`, or `> 1.0`, or empty `taus` when explicitly provided.
- **Canonical 21-Point Grid (`GRID_N = 21`):**
  `tau_grid[i] = (double)i / 20.0` for `i = 0 .. 20` (`0.00, 0.05, 0.10, ..., 1.00`).

### 4.2 Exact Computation

**Case `N == 0` (Empty Input):**
- `n = 0`, `mean_p = 0.0`
- `A_counts = [0; len(taus)]`, `A_fractions = [0.0; len(taus)]`
- `grid_21_counts = [0; 21]`
- `K_uniform = 0.0`, `K_trapezoid = 0.0`

**Case `N > 0`:**
1. `sum_p` (`float64`): strict left-to-right accumulation:
   ```text
   sum_p = 0.0
   for j = 0 .. N - 1:
       sum_p = sum_p + p_values[j]
   ```
2. `mean_p` (`float64`): `sum_p / (double)N`.
3. For each `m` in `0 .. len(taus) - 1`:
   - `A_counts[m]` (`uint64`): count of `j` where `p_values[j] > taus[m]`.
   - `A_fractions[m]` (`float64`): `(double)A_counts[m] / (double)N`.
4. For each `i` in `0 .. 20`:
   - `grid_21_counts[i]` (`uint64`): count of `j` where `p_values[j] > ((double)i / 20.0)`.
5. `grid21_sum` (`uint64`): `sum_{i=0}^{20} grid_21_counts[i]`.
6. `K_uniform` (`float64`): `(double)grid21_sum / (21.0 * (double)N)` (equivalent to `sum_{i=0}^{20} frac_i / 21.0`, single division).
7. `K_trapezoid` (`float64`, diagnostic quadrature note):
   `((double)grid_21_counts[0] * 0.5 + (double)(sum_{i=1}^{19} grid_21_counts[i]) + (double)grid_21_counts[20] * 0.5) / (20.0 * (double)N)`.
   - **Analytical Integral Identity:** Since `int_0^1 1[p > tau] dtau = p` for any `p in [0, 1]`, the exact continuous uniform integral `int_0^1 (A_tau(p) / N) dtau` equals `mean_p`. `K_uniform` (21-point Riemann/grid average) and `K_trapezoid` (20-interval trapezoidal quadrature) serve as deterministic discrete approximations.

### 4.3 Float-to-`.P8` Quantization (`quantize_u8`)

Given a finite `float64` value `p` in `[0.0, 1.0]`:
- Reject `NaN`, `+/-Inf`, `p < 0.0`, or `p > 1.0`.
- Compute `q = floor(p * 255.0 + 0.5)` and clamp to integer `[0, 255]` as `uint8`.

Verification against canonical constants:
- `GRID_11`: `0.0->0`, `0.1->26`, `0.2->51`, `0.3->77`, `0.4->102`, `0.5->128`, `0.6->153`, `0.7->179`, `0.8->204`, `0.9->230`, `1.0->255`.
- `T_DEFAULT`: `0.50->128`, `0.70->179`, `0.85->217`.

---

## 5. Canonical 10-Value Cross-Platform Test Vector

- **Float Input:**
  `p_values = [0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75]`  
  `taus = [0.5, 0.7, 0.85]`

- **Exact Float API Outputs (`autonomy_kernel`):**
  - `n = 10`
  - `mean_p = 0.5599999999999999` (left-to-right IEEE-754 sum `5.6 / 10.0`, within `1e-15` of `0.56`)
  - `A_counts = [6, 3, 1]`
  - `A_fractions = [0.6, 0.3, 0.1]`
  - `grid_21_counts = [10, 10, 9, 9, 8, 8, 8, 8, 7, 7, 6, 6, 5, 4, 3, 2, 1, 1, 0, 0, 0]` (`sum = 112`)
  - `K_uniform = 0.5333333333333333` (`112 / 210.0`)
  - `K_trapezoid = 0.535` (`(10*0.5 + 102 + 0*0.5) / 200.0 = 107 / 200.0`)

- **Quantized `.P8` Encoding (`fixtures/golden_10.p8`, 12 bytes):**
  `[0x0A, 0x00, 51, 102, 128, 166, 179, 204, 230, 26, 153, 191]`
  - `header_type = "COMPACT2"`
  - `n = 10`
  - `sum_p = 1430`
  - `mean_p = 0.5607843137254902` (`1430 / 2550.0`)
  - `thresholds = [128, 179, 217]`
  - `counts = [6, 3, 1]` (exact agreement with float mode)
  - `fractions = [0.6, 0.3, 0.1]` (exact agreement with float mode)
  - `grid_11_counts = [10, 9, 8, 8, 7, 6, 5, 3, 1, 0, 0]` (`sum = 57`)
  - `K_uniform = 0.5181818181818182` (`57 / 110.0`)
  - `K_trapezoid = 0.52` (`(10*0.5 + 47 + 0*0.5) / 100.0 = 52 / 100.0`)

---

## 6. Micro-Summary `.LOG` Grammar, PII Firewall, and Formatter

### 6.1 Single-Line ASCII Grammar
Exact key order, zero spaces, no trailing semicolon:
```text
PAT=<id>;SES=<id>;TYPE=<id>;N=<uint>;M=<frac>;G=<frac>;VG=<frac>;K=<frac>
```
Example:
```text
PAT=subj07;SES=week3_day2;TYPE=knee_gait;N=184;M=0.68;G=0.64;VG=0.21;K=0.61
```

### 6.2 Strict Validation Rules
1. **Line Handling:** Multi-line `.LOG` readers strip a single trailing `\n` or `\r\n` per line. Single-line `parse-log <line>` validators MUST reject leading/trailing whitespace, embedded newlines, or `\r`.
2. **Exact Field Structure:** Exactly 8 `;`-separated fields in the exact key order `PAT, SES, TYPE, N, M, G, VG, K`. Reject missing keys, duplicate keys, reordered keys, unknown keys, extra keys, or trailing `;`.
3. **Identifier `<id>` (`PAT`, `SES`, `TYPE`):** Length `1..64`, matching `^[A-Za-z0-9_.-]+$`, and MUST NOT equal `"."` or `".."`. Reject `;`, `=`, spaces, tabs, newlines, `\r`, `\0`, `@`, control characters, or non-ASCII bytes.
4. **PII Firewall:** Reject any forbidden key (`NAME`, `FIRST_NAME`, `LAST_NAME`, `FULL_NAME`, `MRN`, `DOB`, `SSN`, `EMAIL`, `PHONE`, `ADDRESS`, `PATIENT_NAME`) and reject any `<id>` matching SSN-like `\d{3}-\d{2}-\d{4}` or starting with `MRN` (case-insensitive `(?i)^mrn`).
5. **Count `<uint>` (`N`):** Base-10 non-negative integer matching `^(0|[1-9][0-9]*)$`, `0 <= N <= 1048576`. Reject negative integers, leading `+`, leading zeros on multi-digit integers, decimals, `NaN`, or whitespace.
6. **Fraction `<frac>` (`M`, `G`, `VG`, `K`):** Finite ASCII decimal matching `^(0(\.[0-9]{1,6})?|1(\.0{1,6})?)$` with numeric value in `[0.0, 1.0]`. Reject `NaN`, `Inf`, negative values, `> 1.0`, scientific notation (`1e-1`), leading `.` (`.5`), or trailing `.` (`1.`).
7. **Zero-Count Consistency:** If `N == 0`, parse `M`, `G`, `VG`, `K` as floats and require `M == 0.0 && G == 0.0 && VG == 0.0 && K == 0.0` (both `"0.0"` and `"0.00"` are valid when `N == 0`, while `"0.01"` MUST be rejected).

### 6.3 Canonical `.LOG` Formatter (`to-log`)
Given validated `<id>` strings (`PAT`, `SES`, `TYPE`) and an evaluated `.P8` result:
- `N` = `n`
- `M` = `round_2dp(mean_p)`
- `G` = `round_2dp(fractions[1])` (threshold `179`, `tau = 0.70`)
- `VG` = `round_2dp(fractions[2])` (threshold `217`, `tau = 0.85`)
- `K` = `round_2dp(K_uniform)` (`11`-point `.P8` uniform integral)

**Deterministic 2-Decimal Formatter (`round_2dp`):**
```text
pct = clamp(floor(val * 100.0 + 0.5), 0, 100)
output = format("{d}.{02d}", pct / 100, pct % 100)
```
This integer-cent formulation avoids `printf` banker's rounding (`round-to-even`) discrepancies across C, Rust, Java, JS, Python, Swift, and Kotlin.

---

## 7. Standardized JSON Summary Schema (`zoe.swellmark.universal_kernel.v1`)

Every JSON session summary file (e.g., `fixtures/subj07_w3d2_summary.json`) MUST conform to:

```json
{
  "schema_version": "zoe.swellmark.universal_kernel.v1",
  "brand": "Zoe Swellmark Universal Autonomy Kernel",
  "constitutional": {
    "advisory_only": true,
    "clinical_action_authorized": false,
    "cure_claim": false,
    "wet_lab_validation_required": true,
    "sentience_claimed": false,
    "zoe_clone_claimed": false,
    "l5_agi_qualified": false
  },
  "session": {
    "PAT": "subj07",
    "SES": "week3_day2",
    "TYPE": "knee_gait"
  },
  "p8": {
    "header_type": "COMPACT2",
    "n": 184,
    "sum_p": 31716,
    "mean_p": 0.6759590792838874,
    "thresholds": [128, 179, 217],
    "counts": [118, 118, 39],
    "fractions": [0.6413043478260869, 0.6413043478260869, 0.21195652173913043],
    "grid_11_counts": [184, 184, 182, 182, 118, 118, 118, 118, 39, 0, 0],
    "K_uniform": 0.6141304347826086,
    "K_trapezoid": 0.6255434782608695
  },
  "micro_log": "PAT=subj07;SES=week3_day2;TYPE=knee_gait;N=184;M=0.68;G=0.64;VG=0.21;K=0.61"
}
```

---

## 8. Golden Fixtures Reference

| Fixture File | Size | Description |
|---|---|---|
| `fixtures/golden_10.p8` | 12 bytes | `[0x0A, 0x00, 51, 102, 128, 166, 179, 204, 230, 26, 153, 191]` (`N=10`, `sum_p=1430`, `counts=[6, 3, 1]`) |
| `fixtures/subj07_w3d2_knee.p8` | 186 bytes | `[0xB8, 0x00]` + 184-byte synthetic knee gait pattern (`sum_p=31716`, `counts=[118, 118, 39]`, `K_uniform=1243/2024`) |
| `fixtures/sessions.log` | 4 LF lines | Synthetic longitudinal trajectory (`week1_day1`, `week2_day1`, `week3_day2`, `golden10`) |
| `fixtures/subj07_w3d2_summary.json` | JSON object | Canonical summary matching `subj07_w3d2_knee.p8` and line 3 of `sessions.log` |
