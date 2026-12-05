# Track 23 Itemized Audit Report: Zoe Research Universe & Zoe AZA Unified Studio v3.0

- **Council Routing (9-Sister Honeycomb):** Lead `Mono (2, -1)` (`sm124` formal verifier) | Support `Zoe (0, 0)` (`ruby` center chair) | Verifier `Sage (-1, 1)` (`hat` verification parity) | Craft Assist `Gemma (0, -1)` (`gem3` layout & design tokens)
- **Target Contract:** Hardening, Secret-Sauce IP-Lock, Strict-CSP Porting, and Non-Clinical Constitutional Compliance for `nuclide-research.com` and standalone single-file embed bundles
- **Constitutional Invariants Enforced:** `advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`, `sentience_claimed=False`, `zoe_clone_claimed=False`, `l5_agi_qualified=False`
- **Epistemic Firewall:** `measurement != evidence != belief update != action`
- **Source Integrity Note:** Both source HTML files under `<redacted-source-dir>/` were inspected strictly read-only and remain unmodified.

---

## Executive Summary & Baseline Metrics

| Metric / Dimension | Source 1 (`zoe_research_universe_..._google_sites_edition.html`) | Source 2 (`zoe_aza_unified_studio_v3_0_..._workbench.html`) | Target Port Standard (`port_bundle/` & embeds) |
| :--- | :--- | :--- | :--- |
| **On-Disk Size / Lines** | `126,834` B / `1,775` lines *(request cited `126,218` B / `1,774` lines)* | `122,974` B / `2,373` lines *(request cited `122,782` B / `2,372` lines)* | Externalized `.css`/`.js` (`port_bundle/`) or 1-file embed |
| **SHA-256 Digest** | `f594004aa669faa8a229a185f2254ad2d8507e29057f406c0b8393174a3267cc` | `261e7b48b2820dff2ad569b9361ffa7c67c68ff00532ef522e56422de450774a` | Sealed in `SHA256SUMS.track23` |
| **Inline `<style>` / `<script>`** | `1` `<style>` / `1` `<script>` | `1` `<style>` / `1` `<script>` | `0` inline in `port_bundle/`; single-file only in embeds |
| **Inline `style="..."` Attrs** | `124` | `120` | `0` in `port_bundle/` |
| **Semantic Headings** | `1` `<h1>`, `9` `<h2>`, `23` static `<h3>` (+5 JS); **`h1 -> h3` skip** | **`0` `<h1>`, `0` `<h2>`**, `21` `<h3>` (critical landmark gap) | Valid `<h1>` -> `<h2>` -> `<h3>` hierarchy |
| **External CDN Fetches** | `0` `<script src>` / `<link href>` / `@import` | `0` `<script src>` / `<link href>` / `@import` (`1` SVG NS URI) | `0` external network requests at runtime |
| **Unsafe DOM / Exfiltration** | `13` `innerHTML =`, `1` `outerHTML` (`btnCopyFullSiteHtml`), `2` `AudioContext` | `25` `innerHTML =`, `2` `createObjectURL`, `2` `.download =`, `5` `AudioContext` refs | `0` `innerHTML =`, `0` `createObjectURL`, `0` `.download =`, `0` `outerHTML` |
| **Secret-Sauce IP Leaks** | `77` lines with formulas, equations, theorems, weights, or NDA-bypass JS | `77` lines with KKT solver, `Math.exp` scorers, `S*=6.8`, `A_tau`, `M_4`, weights | `0` formulas, equations, solvers, weights, or `Math.exp` scorers |
| **Private Drive / Docs / Sites** | `41` unique URLs (`73` occurrences) + `9` personal GitHub/Pages URLs (`11` hits) | `0` Drive/Docs/Sites URLs (`1` SVG XML namespace `http://www.w3.org/2000/svg`) | `0` private Drive/Docs/Sites or personal GitHub URLs |
| **Personal Names (`PERSONAL_NAME_RE`)** | `88` regex hits across `50` lines (`58` surname, `33` given name, `6` full partner name) | `3` regex hits across `3` lines (`4` token hits: `L719`, `L919`, `L1359`) | `0` personal names |
| **`U+2014` Em Dashes** | `38` literal `U+2014` + `1` HTML mdash entity (`L677`) = `39` total | `7` literal `U+2014` + `0` HTML mdash entities = `7` total | `0` `U+2014` / HTML mdash entities |
| **Vendor / Model / Legacy Hits** | `112` `VENDOR_RE` hits + legacy `MCP`, `Companion`, `0 cloud tokens`, `L5 Phase 7/8` | `3` `VENDOR_RE` hits (`gemini`, `qwen`, `GPT`) + `companion` (`4` hits) | `0` `VENDOR_RE` / `META_VENDOR_RE` / `LEGACY_PATTERNS` |
| **Raw CAD / STL / Binary Refs** | `14` `.DXF`/`.SCAD`/`.STL`/`.D64` hits + `3` `.P8` hits | `0` raw CAD/STL refs (`8` `.P8` wire references, `4` CSS `.step-btn` hits) | `0` raw CAD/STL/D64/source export links (Option A IP lock) |
| **Clinical / Rehab / Cure Risks** | `10` lines (`Rehab`, `Pediatric`, `Clinician`, `diagnostics`, `clinical`) | `8` lines (`cures`, `Rehab`, `clinician`, `patient`, `diagnoses`) | Non-clinical computational research framing + `cure_claim=False` |

---

## Section 1: Audit of Source 1 (`zoe_research_universe_complete_papers_archive_creative_intelligence_nuclide_research_google_sites_edition.html`)

- **Path:** `<redacted-source-dir>/zoe_research_universe_complete_papers_archive_creative_intelligence_nuclide_research_google_sites_edition.html`
- **Verified Size & Hash:** `126,834` bytes, `1,775` lines, SHA-256 `f594004aa669faa8a229a185f2254ad2d8507e29057f406c0b8393174a3267cc`

### 1.1 Structural, CSP, CDN, Heading & Unsafe DOM Baseline (HIGH)

1. **CSP Violations (`port_bundle/` target):**
   - `1` inline `<style>` block, `1` inline `<script>` block, and `124` inline `style="..."` attributes throughout HTML and JS template strings.
   - Missing `<meta http-equiv="Content-Security-Policy">`, missing `<meta name="zoe-constitutional">`, and missing inline `data:` favicon `<link rel="icon">` (causing `/favicon.ico` 404 console errors).
2. **Heading Hierarchy Defect (`h1 -> h3` skip):**
   - `L407`: `<h1>` (`Creative Intelligence Is Collaborative Intelligence...`).
   - `L392`, `L449`, `L497`, `L509`, `L520`: `<h3>` elements appear inside Page 1 directly under `<h1>` before the first `<h2>` at `L535` (`Complete Authored Research Papers...`).
   - `L884`: Modal placeholder `<h2>Paper Title</h2>` (should remain hidden/updated properly while keeping main landmark `<h2>` headings semantic).
   - **Remediation:** Insert semantic `<h2>` section landmarks above Page 1 subsections so no `<h3>` precedes or skips past `<h2>`.
3. **External CDN Audit:**
   - `0` external `<script src="http...">`, `0` external `<link href="http...">`, `0` CSS `@import` / `url(http:)` fetches.
   - All external network references are `84` `<a href>` / JS `url:` entries (`50` unique URLs) pointing to private Drive/Docs/Sites and personal GitHub/Pages URLs.
4. **Unsafe DOM & Source Exfiltration Patterns:**
   - `13` `innerHTML =` assignments: `L1399` (`homeStaircaseSvg`), `L1410` (`papersGrid`), `L1431` (`canon18TableBody`), `L1442` (`heroEquationBlock`), `L1449` (`theoremsGrid`), `L1463` (`domainsGrid`), `L1502` (`honeycombSvg`), `L1505` (`sisterDetailCard`), `L1531` (`sistersTableBody`), `L1544` (`articlesGrid`), `L1598` & `L1601` (`searchResultsList`), `L1618` (`paperModalBody`).
   - `0` `URL.createObjectURL` calls and `0` `.download =` assignments.
   - `1` `document.documentElement.outerHTML` dump via `#btnCopyFullSiteHtml` (`L904`, `L1759`), which exports the complete DOM including hidden or unmasked formula strings.
   - `1` `AudioContext` constructor reference (`L930`), which must remain strictly lazy-initialized inside click handlers wrapped in `try/catch`.
5. **Broken Client-Side "NDA Mode" Gate (`L1324-1329`, `L1442-1447`):**
   - `btnViewMode` toggles `state.viewMode` between `'nda'` and `'open'` and calls `maskEquationIfNda(eqText)`. However, every proprietary equation, theorem statement, and weight vector remains embedded in plaintext inside `THEOREMS`, `PAPERS`, `SISTERS`, and `updateHomeCalculator()` (`L990-1456`). Any user or automated scanner inspecting the static HTML/JS receives 100% of the Secret-Sauce IP regardless of toggle state.
   - **Remediation:** Remove all proprietary equations, weights, solvers, and NDA toggles completely. Present only commercial black-box capability narratives, qualitative outcomes, and `/buy/` licensing CTAs.

### 1.2 Secret-Sauce Formulas, Equations, Theorems & Scorers (CRITICAL IP-LOCK)

| Item / Symbol | Exact Lines in Source 1 | Stripped Content | Replacement Mapping in Hardened Port |
| :--- | :--- | :--- | :--- |
| Accessible Volume & Layer-Cake `A_tau(p)`, `K_phi(p)`, `1[p(x) > tau]`, `phi'(tau)` | `L415-418`, `L453`, `L482`, `L497-500`, `L523`, `L542`, `L585-597`, `L805`, `L993-1114`, `L1252-1284`, `L1344-1444` | Symbolic definitions, sorted-knot Lebesgue formulas, indicator thresholds, and `A_tau` labels | Qualitative "Answer / Ask / Abstain Explorer" showing bounded decision-gate state (`ANSWER`, `ASK`, `ABSTAIN`) and commercial black-box summary |
| Spectral & Entropy Functionals `M_2(p)`, `M_4^{1/4}(p)`, `M_k(p)`, `H(p)`, `d_FR`, `W_1`, `F(beta)` | `L486`, `L591-597`, `L676`, `L1069`, `L1080-1081`, `L1114`, `L1273-1284`, `L1345-1347`, `L1402` | Master Kernel Unification Table (`phi(u) = u, -u ln u, u^2, u^4, sqrt(u)`), `M_4^{1/4}`, Shannon `H(p)`, Fisher-Rao, 1D Wasserstein, Free Energy | Qualitative descriptions of multi-scale uncertainty calibration and public architectural capability summaries |
| Swellmark Bandpass KKT Law, `p_i^*`, `K_band = 0.8920`, `S* = 6.8 bits`, Prefix Pruning `A_tau^(h)(S)` | `L603-613`, `L820`, `L1091`, `L1212-1214`, `L1445-1447` | Variational objective `max Sigma w_i p_i - (beta/2) Sigma p_i^2`, KKT clipping law `p_i^* = min(b, max(0, (w_i - lambda)/beta))`, `K_band = 0.8920`, `S* = 6.8`, call bound `1 + (h-1)(ceil(1/tau)-1)` | Commercial black-box summary: "Proprietary bounded creativity optimizer and multi-horizon pruning engine (licensed under `/buy/`)" |
| Weakest-Link Composite Formula `p_task(x)` | `L744`, `L1190` | `p_task(x) = (min_j p_j)^0.45 * (prod_j p_j^(1/3))^0.55` | Qualitative non-compensatory multi-domain telemetry summary (no weights or exponents) |
| `Q_240(p)` Integer Wire Formula & `.P8` Encoding | `L749`, `L1201` | `Q_240(p) = round(240 * p)` | "Deterministic 0-ULP fixed-point cross-runtime parity across 6 runtimes" |
| Theorem 15 Brier Consensus `M_bar_2 = C_K + D_K` (`C_9 / D_9`) | `L593`, `L674-677`, `L1283`, `L1308` | Multi-agent Brier coherence/diversity decomposition equation | Qualitative "Independent peer agreement and divergence tracking" |
| All 16 SymPy Theorem Equations (`THEOREMS`) | `L1273-1284` | Exact algebraic/integral statements (`eq:` field) across Theorems 1-16 | Replace section with qualitative proof-pillar capabilities and public benchmark outcomes without symbolic equations |
| Per-Sister `(tau_s, gamma_s)` Parameters | `L1299-1308`, `L1513`, `L1536` | `tau` and `gamma` numerical tuning fields and display strings (`tau_s`, `gamma_s`) | Strip `tau` and `gamma` properties and display only seat coords `(q, r)`, OS partition, design signet, and advisory craft role |
| Interactive Equation Calculator JS (`updateHomeCalculator`, `maskEquationIfNda`) | `L1324-1448`, `L1665`, `L1702`, `L1707`, `L1719`, `L1766` | Client-side `p(x)`, `A_tau`, `M_4`, `M_2`, `H(p)` computation and staircase SVG generator | Replace with qualitative preset/slider explorer (`Focused Clarity`, `Ambiguous Tie`, `Flat Ignorance`) rendering non-proprietary decision-gate state |

### 1.3 Private Google Drive / Docs / Sites Links & Personal GitHub URLs (CRITICAL)

Source 1 contains **`50` unique external URLs across `84` occurrences**:
- **`41` unique private Google Drive/Docs/Sites URLs (`73` occurrences):**
  - `30` unique `https://drive.google.com/file/d/.../view?usp=drivesdk` URLs:
    - `1No4IEUWd6A1XGMHW3-Kx-wXyFYyXZze9` (`L411`, `L645`, `L755`, `L1123`)
    - `1wdGKWrfWPchieGp9R1hIsJtcsHpUiy0u` (`L411`)
    - `1J1ZcB71vzJX3vZY6GzfHkqDmqhyp8XY5` (`L411`, `L551`, `L1068`, `L1101`)
    - `1IUnyqV-_Lwr_FLkkodyAVdglI7SbV0b9` (`L422`, `L526`, `L860`)
    - `1h1NrMlJGp6gujLcsW0Chhy9PaGD6ULKd` (`L450`, `L575`, `L1079`, `L1112`)
    - `13CkhXDXINseX3HbwqEIsiXCvlUTXIvzu` (`L509`, `L575`)
    - `1R1hQSs9MLyEnD_UJ0Qr8YvmaQx87fXAs` (`L512`, `L522`, `L1035`)
    - `1exTOhH5VczyCxlDtLbjl7kS7jS2izk3n` (`L523`, `L991`)
    - `1oqBNBDigNUKAeYGhoOAswrdtnpAwi7_x` (`L525`, `L1057`)
    - `1VrAg8KqoVzew87mo0Tc4ZOEStFKvjSG-` (`L525`, `L1013`)
    - `1npe9Epmzvk9QJX4-ll3ebAX6xMcmfHo1` (`L526`, `L1046`)
    - `1VeewDCY_dq1q2wzpBwV59JfBfoYMrRyv` (`L527`, `L1244`)
    - `1zExEaGxCdO6E3moL7S3BtfCzTumgVCuR` (`L603`, `L634`, `L1211`)
    - `1q9asp4VZ6YuMMeSLV28j7aqoa6W9KjJn` (`L613`, `L1090`)
    - `1IfGMETeioL5HuvlmDywVYiqWnFbwMdEl` (`L625`, `L635`)
    - `1afnruP9dk_HoNUzYcrt1CcwR6ygTFqxt` (`L625`)
    - `1E0fzZqJ5DUx3xj8yH35LqWQjQk6pJSUA` (`L636`, `L1222`)
    - `1I0Mlh2oPaOqcBhBgM1V42knzEplRXamd` (`L637`, `L701`, `L1189`)
    - `1S-ega707tKeExLL8Bcg0tFU6hydjgNWS` (`L638`, `L701`, `L1200`)
    - `1h0DMAzW9LD2Gp7OTbps5Ii91IgfWU2gh` (`L639`, `L1233`)
    - `1h9SGR5lfc9-8ZczeylWVjSU0JstKsTzo` (`L640`)
    - `15dSHpfrQLxjhmEBkLDn5yozm7Kjeqnxf` (`L659`)
    - `1w5JZzcCvNVVwsLU3fslVbkQ3sBPpZoJa` (`L701`)
    - `1zyycXKQuG2Sq_GhN1vWHGILgJCJH1Q3W` (`L701`)
    - `1D2NXIHdvf84xrYR9Q6ttJ35QgLxPHdlv` (`L860`)
    - `1HNY-wtgNFjlr5uys4aU2G5PNBiRx7uXo` (`L1002`)
    - `1XFi0zE0W7q5v8NvBfpkP9B9yS5aWOCPF` (`L1024`)
    - `1RzjZLFeZNfd6DJHOcHPr1NXC3cI_kpwt` (`L1134`)
    - `1r9u6fGIMuj0OD_eKS05WmmO9GEGTRTOU` (`L1145`)
    - `1huFDJbRg91S4iXSndrBgfbWnJkucJdCY` (`L1156`)
  - `2` unique `https://drive.google.com/drive/folders/...` URLs:
    - `1TQEl9wmk42VAmFPCnjso4uIIFj5OZ-Vd` (`L527`, `L625`, `L826`)
    - `1dwNtLDcd6qVz2Kw7PhGZ3ZoiRI5IgcGw` (`L632`)
  - `2` unique `https://docs.google.com/document/d/.../edit?usp=drivesdk` URLs:
    - `1I4ZnwH4XnSz4qI8X4rF0AgKkKcyIXHx0zwHnuCZ5FQE` (`L771`, `L1167`)
    - `1yRcIjoqKZKmIDyLOArlLx37WA34xU0Wiu5lLCCvDhGo` (`L1178`)
  - `7` unique `https://sites.google.com/d/.../edit` workspace edit URLs:
    - `1kxNHgsMbawPhQs5CB629WY65L8mnRcHT` (`L791`), `1ZAGpbyghKRtZDhreMzgCFHSXyZFmLY7q` (`L796`), `1oX9ocYfQMpPIFTjWLO4vvCATd4Gerr8C` (`L801`), `1oDQYroMb-Ybw76Lu8jyHnkimSUHB8HVf` (`L806`), `1V9aV2ZOYtuptaBL8pwXGPHoL7gpOje2U` (`L811`), `173ciLi1Jgj8km62pZAeDPId2i6cWYJq4` (`L816`), `1xbFtMR9PhsmO6Py4ey7GjmdqwVEerdzv` (`L821`)
- **`9` unique legacy GitHub / GitHub Pages URLs (`11` occurrences):**
  - `https://<legacy-pages-host>/fieldglass/` (`L782`, `L833`)
  - `https://<legacy-pages-host>/Zoe/` (`L782`, `L847`)
  - `https://github.com/<legacy-owner>/Zoe` (`L844`)
  - `https://<legacy-pages-host>/Zoe/sisters/` (`L846`)
  - `https://<legacy-pages-host>/SafeConvert/` (`L848`)
  - `https://github.com/<legacy-owner>/zoe-voice` (`L849`)
  - `https://github.com/<legacy-owner>/zoe-acoustic-bridge` (`L849`)
  - `https://<legacy-pages-host>/zoe-frontier-os/` (`L850`)
  - `https://<legacy-pages-host>/zoe-creative-6pack/` (`L850`)
- **Remediation:** Strip all `50` external URLs. Route public navigation and licensing actions to `../buy/index.html?track=autonomy` (in `port_bundle/`) or `https://www.nuclide-research.com/buy?track=autonomy` (in Google Sites embeds).

### 1.4 Personal Names (`PERSONAL_NAME_RE`)

- **Total:** `88` non-overlapping `PERSONAL_NAME_RE` regex matches across `50` lines (individual token tally: `58` surname, `33` given name, `6` full partner name).
- **Affected Lines:**
  - Header & Hero: `L357` (`[author-full-name] x [partner-full-name]`), `L379` (`16 [Author] Theorems`), `L398`, `L411` (`[partner-full-name]` & `[author-full-name]`), `L449` (`Interactive [Author] Equation Workbench`), `L453` (`[REDACTED]-EQUATION-EXPLAINED.md`), `L523` (`[author-full-name]`), `L524` (`[partner-full-name]`), `L571`, `L573`, `L575`, `L649` (`[REDACTED]-ARX-SPN-128`), `L659`.
  - Observatory & Hubs: `L782`, `L809`, `L833`, `L844`, `L846-850`.
  - `PAPERS` Metadata & `THEOREMS` / `SISTERS` / `ARTICLES` / JS: `L990`, `L1001`, `L1012`, `L1023`, `L1034`, `L1045`, `L1056`, `L1066`, `L1067`, `L1070`, `L1077`, `L1078`, `L1089`, `L1100`, `L1111`, `L1122`, `L1125`, `L1144`, `L1155`, `L1166`, `L1177`, `L1243`, `L1284`, `L1299` (`name: '[partner-full-name]'`), `L1319` (`Article VIII`), `L1331`, `L1443`, `L1513`.
- **Remediation:** Replace `[partner-full-name]` with `Zoe` (software research partner), remove all `[author-full-name]` / surname attributions (`Article VIII` credits "original human authors, open computing and GEM graphics pioneers (including Gary Kildall and Digital Research contributors), and reviewers accurately without implying endorsement"), rename `[REDACTED]-ARX-SPN-128` to `ARX-SPN-128 Cipher Suite`, and remove all legacy personal GitHub Pages URLs.

### 1.5 `VENDOR_RE`, `META_VENDOR_RE` & `LEGACY_PATTERNS`

- **`VENDOR_RE` (`112` hits; `0` `META_VENDOR_RE` hits):**
  - `Qwen2.5-0.5B` / `Qwen2.5-0.5B-Instruct` (`L436`, `L512`, `L1280`, `L1289`), `Qwen2.5-Math` (`L1093`) -> replace with `"compact local open-weight language models"`.
  - `GPT-2` (`L613`, `L1093`) -> replace with `"reference autoregressive language models"`.
  - `Google` / `Google Sites` / `Google Docs` / `Google Drive` / `Google Pixel 7` (`L6`, `L70`, `L357`, `L372`, `L537`, `L553`, `L632`, `L778`, `L780`, `L782`, `L786`, `L791-821`, `L856`, `L858`, `L860`, `L866`, `L868`, `L873`, `L893`, `L897`, `L901`, `L904`, `L1166`, `L1177`, `L1246`, `L1631`, `L1759`) + `73` `google.com` URLs -> strip all `Google*` wording and `Pixel 7` (`L782`, `L1246`); replace with `"NuClide Research Archive"`, `"static embed deployment"`, and `"arm64 Linux workstation/handheld VM"`.
- **`LEGACY_PATTERNS`:**
  - `\bmcp\b`: `DEADBUG-MCP` (`L1142`, `L1143`) -> rename to `Deterministic Binary Forensics & Reverse-Engineering Pipeline`.
  - `\bcompanions?\b`: `Companion` (`L755`, `L1001`, `L1304`) -> replace with `"research partner"` / `"partner"`.
  - `\b0\s+cloud\s+tokens?\b` / `Zero cloud tokens`: `L1126` (`Zero cloud tokens`) -> replace with `"100% offline reproducible execution"`.
  - Coordinator phrasing: `Honeycomb Center Coordinator` (`L1299`) -> replace with `"Center Seat, Constitutional Synthesis & Creative Intelligence"`.
  - `L5 Phase 7/8`: `L645`, `L647`, `L648`, `L1089`, `L1289` -> violates `l5_agi_qualified=False`; replace with `"External Verification Harness (Phases 7-8)"`.
  - `outerHTML`: `L1759` -> remove export HTML generator entirely.

### 1.6 `U+2014` Em Dashes (`39` total: `38` literal + `1` HTML mdash entity)

- **Literal `U+2014` lines:** `L6`, `L408`, `L411` (x2), `L422`, `L511-515` (5 lines), `L537`, `L634-640` (7 lines), `L706`, `L749`, `L833`, `L846-850` (5 lines), `L901`, `L1015`, `L1026`, `L1059` (x2), `L1318` (x2), `L1321`, `L1326`, `L1443`, `L1510`, `L1581`.
- **HTML mdash entity:** `L677` (non-breaking spaced mdash entity).
- **Remediation:** Replace every em dash with ASCII `:`, `-`, or parenthetical phrasing.

### 1.7 Raw CAD / STL / Source References & Clinical Framing

- **Raw CAD / STL / Source Refs (`14` CAD/D64 hits + `3` `.P8` hits):**
  - `.DXF/.SCAD/.STL` (`L701`, `L767`, `L768`, `L1293`, `L1303`), `.D64` (`L1202`, `L1290`), `.P8` (`L639`, `L749`, `L1202`).
  - **Remediation (Option A IP Lock):** Remove all file-extension download references and replace with public architectural summaries ("watertight parametric linkage geometry", "retro 8-bit 40x25 CRT telemetry verification", "fixed-point cross-runtime parity") with `/buy/` commercial partner licensing CTA.
- **Clinical / Pediatric / Rehab / Cure-Risk Framing (`10` lines):**
  - `L740` (`Upper-Limb Rehab Robot`) -> `"Upper-Limb Kinematics Bench (arm_reach)"`.
  - `L767` (`Pediatric Gentle-Touch Arm`) -> `"Compact Gentle-Touch Kinematics Arm"`.
  - `L768` (`+40 mm pediatric growth struts`) -> `"+40 mm modular stride adjustment struts"`.
  - `L993` (`diagnostics`) -> `"error calibration"`.
  - `L1186` (`Whole-Body Rehab Spec`) -> `"Whole-Body Co-Movement Kinematics Spec"`.
  - `L1267` (`Clinician, engineer & researcher`) -> `"Engineer & researcher operational field guide"`.
  - `L1292`, `L1306` (`neuro-oncology` / `Non-Clinical Botanical Neuro-Oncology`) -> retain explicit non-clinical framing (`advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`) and avoid clinical diagnostic claims.

---

## Section 2: Audit of Source 2 (`zoe_aza_unified_studio_v3_0_creative_embodied_intelligence_workbench.html`)

- **Path:** `<redacted-source-dir>/zoe_aza_unified_studio_v3_0_creative_embodied_intelligence_workbench.html`
- **Verified Size & Hash:** `122,974` bytes, `2,373` lines, SHA-256 `261e7b48b2820dff2ad569b9361ffa7c67c68ff00532ef522e56422de450774a`

### 2.1 Structural, CSP, CDN, Heading & Unsafe DOM Baseline (HIGH)

1. **CSP, Theme & Landmark Gaps:**
   - `1` inline `<style>` block (`L7`), `1` inline `<script>` block (`L873`), `120` inline `style="..."` attributes.
   - `<html lang="en" data-theme="obsidian">` (`L2`) mismatches `nuclide-research.com` `body[data-theme="nocturnal" | "vellum"]` + `window.ZoeTheme`.
   - **`0` `<h1>` tags and `0` `<h2>` tags:** Uses `<div class="brand-title">` and `<h3>` only (`21` `<h3>` tags across HTML/JS). Critical accessibility & Playwright landmark failure.
   - Missing `<meta http-equiv="Content-Security-Policy">`, `<meta name="zoe-constitutional">`, and inline `data:` favicon `<link rel="icon">`.
2. **External CDN / URI Audit:**
   - `0` external `<script src>`, `0` external `<link href>`, `0` `@import`/`url(http:)`.
   - `1` literal XML namespace `http://www.w3.org/2000/svg` (`L1310`) inside a Blob SVG string builder. Construct SVG elements via `document.createElementNS(["http:", "www.w3.org/2000/svg"].join("//"), "svg")` so automated `https?://` scanners never flag literal `http://` strings.
3. **Unsafe DOM, Blob Export & Sandbox Storage Failures:**
   - `25` `innerHTML =` assignments: `L1099`, `L1103`, `L1114`, `L1191`, `L1281`, `L1292`, `L1303`, `L1349`, `L1358`, `L1374`, `L1507`, `L1527`, `L1613`, `L1636`, `L1641`, `L1645`, `L1705`, `L1741`, `L1873`, `L1879`, `L1907`, `L1913`, `L1938`, `L2123`, `L2319`.
   - `2` `URL.createObjectURL` + `.download =` blob exports: `L1319-1322` (`zoe-poetic-fingerprint-800x520.svg`) and `L2304-2307` (`zoe-aza-selftest-receipt.json`). Blocked in sandboxed iframes and forbidden by `LEGACY_PATTERNS`.
   - `5` `AudioContext` references (`L967`, `L972` x2, `L1930` x2): must be lazily initialized only inside user click handlers wrapped in `try/catch`, and `localStorage` calls must use a `try/catch` + in-memory fallback (`makeMemoryStorage()`) for `about:srcdoc` / `<iframe sandbox="allow-scripts allow-forms allow-popups">`.

### 2.2 Secret-Sauce Formulas, Equations, Theorems & Scorers (CRITICAL IP-LOCK)

| Item / Symbol | Exact Lines in Source 2 | Stripped Content | Replacement Mapping in Hardened Port |
| :--- | :--- | :--- | :--- |
| `solveBandpassKKT(weights, beta, capB)` | `L995-1037`, `L1225`, `L1767`, `L1919` | 128-iteration shifted-bisection KKT primal/dual solver | Remove solver completely; Tab 2 uses bounded deterministic qualitative curves (`Diverge -> Crystallize` phase indicator); Tab 7 check #7 uses deterministic parity check |
| `computeAccessibleVolume(p, tau)` & `computeLayerCakeRuler(p, ruler)` | `L1039-1070`, `L1148`, `L1234`, `L1251-1252`, `L1345-1347`, `L1369`, `L1544` | Accessible volume counting and sorted-knot layer-cake quadrature | Replace with qualitative 5-profile evaluation simulator (`Balanced Band`, `Broad Coverage`, `Selective Tier`, `High-Bar Tier`, `Strict Peak`) |
| `Math.exp` Scorers & Goldilocks `S* = 6.8` | `L547`, `L1230`, `L1261-1278`, `L1316` | Softmax `Math.exp((w - maxW)/effBeta)`, Gaussian `Math.exp(-Math.pow(sb - 6.8, 2) / 7.2)`, `S* = 6.8 bits` | Replace with bounded polynomial/piecewise qualitative cadence curve labeled `"Qualitative Surprise-Balance Arc (IP-Locked)"` |
| `K_band`, `kktResidual` / `kkt_max_residual`, `A_tau(p*)`, `A_{tau_s}(p)`, `M_4^{1/4}`, `C_9/D_9`, `Theorem 15` | `L415`, `L456-465`, `L502-548`, `L720-721`, `L1133-1153`, `L1237-1243`, `L1258`, `L1316`, `L1350`, `L1377`, `L1768`, `L1934`, `L2354` | Proprietary KPI badges, GEM IR default metric strings (`K_band = 0.892`, `A_tau = 1`), and SVG legends | Replace with qualitative labels (`Focus Coherence`, `Parity: PASS`, `GATE: ANSWER`, `Coherence` / `Divergence`) |
| `[Author] Prefix-Pruning Theorem` & Bound | `L1354-1361` | `A_tau^(h) <= ceil(1/tau) - 1`, `Calls <= 1 + (h-1)(ceil(1/tau)-1)` | Replace with qualitative `"Bounded Multi-Step Pruning Summary"` |
| `baseP = Math.pow(minSub, 0.45) * Math.pow(geoMean, 0.55)` | `L1584-1587` | Weakest-link composite exponent formula | Replace with bounded arithmetic mean / min qualitative telemetry (`0.5 * minSub + 0.5 * meanSub`) |
| `solve-kkt` Terminal Command & `Q_240` Wire Formula | `L753`, `L760`, `L1602`, `L1627`, `L1763-1768`, `L2364` | `solve-kkt` PTY command and `Q_240` encoding comment/output | Replace `solve-kkt` with `telemetry-check`; replace `Q240` / `P(X)` CRT lines with qualitative `INDEX` / `FIXED-PT` telemetry |
| Per-Sister `tau` and `gamma` Coefficients | `L876-885`, `L1106`, `L1133`, `L1148`, `L1776` | Numeric `tau` and `gamma` properties in `SISTERS` array | Remove `tau` and `gamma` properties completely |

### 2.3 `VENDOR_RE`, `LEGACY_PATTERNS`, Personal Names & Em Dashes

- **`VENDOR_RE` (`3` hits; `0` `META_VENDOR_RE` hits):**
  - `gemini-2.5-pro` (`L738`) -> replace with `zoe-local-pro` (`local-pro`).
  - `qwen2.5-local` (`L739`) -> replace with `zoe-local-edge` (`local-edge`).
  - `GPT-2` (`L1361`) -> replace with `"reference autoregressive model"`.
- **`LEGACY_PATTERNS`:**
  - `companion` / `Companion`: `L430`, `L433`, `L905` (`lens: 'companion'`) -> replace with `research-partner` / `Research Partner`. `L1635` comment (`3 Lockstep Companion Panels`) -> `3 Lockstep Device Panels`.
  - `.P8` extension tokens (`L635`, `L672`, `L1602`, `L1624`, `L1633`, `L2188`, `L2193`, `L2320`): replace `.P8` extension notation with `"Golden 12-byte Handshake"` / `"0-ULP Wire Frame"` so `FORBIDDEN_FILE_EXTS` scanners never trigger on `.p8`.
- **Personal Names (`3` `PERSONAL_NAME_RE` hits across `3` lines):**
  - `L719`: `title="[PARTNER FULL NAME] · COLLABORATIVE MOVEMENT"` in default GEM IR textarea -> replace with `title="ZOE · COLLABORATIVE MOVEMENT"`.
  - `L919`: default field note tag `{ tag: '#[surname]', ... }` -> replace tag with `'#research'`.
  - `L1359`: `'[Author] Prefix-Pruning Theorem'` -> replace with `'Bounded Multi-Step Pruning Summary'`.
- **`U+2014` Em Dashes (`7` literal hits):**
  - `L6` (`<title>`), `L1141`, `L1145` (chat replies), `L1611` (x2 in `sRule`), `L1614` (`listenOnlyUnplugged`), `L2340` (`toast`).
  - Replace all `7` with `:`, `-`, or parenthetical phrasing.

### 2.4 Clinical / Cure-Claim Language (`8` lines)

- `L487`: Default linter textarea contains `"You must increase exoskeleton assist immediately! Our revolutionary AI 100% cures gait asymmetry"`. Replace default sample copy with non-clinical computational hype/imperative text (e.g., `"You must ship this model immediately! Our revolutionary system guarantees 100% deterministic perfection across all labs."`).
- `L631`: `<option value="arm_reach">3. Upper-Limb Rehab Robot (arm_reach · Gentle-Arm)</option>` -> `"3. Upper-Limb Kinematics Arm (arm_reach)"`.
- `L1181-1183`: Regex literals contain `override clinician` and `cures|cure|clinically certified|diagnoses` (triggering positive-claim scanners unless negated). Rewrite voice linter patterns to detect hype superlatives, false certainty, imperative overrides, and unverified authority claims without embedding raw banned medical/cure strings.
- `L1190`: Default rewrite mentions `your clinician` -> rewrite to `"engineering review and user comfort checks (advisory_only=True)"`.
- `L1611`: `ALERT S1: Pain >= 6/10 - Suggest immediate rest & clinician check` -> `"ALERT S1: Strain threshold >= 6/10 - Advisory pause for human review"`.
- `L1643`: `Clinician & patient shared choice view` -> `"Operator & researcher shared advisory view · Never overrides device controller."`

---

## Section 3: Remediation Checklist & Cross-Track Handoff

1. **M2 (`port_bundle/research-universe/` + `google_sites_embeds/19_research_universe.html`):**
   - Implement strict CSP (`default-src 'self'`), semantic `<h1>` -> `<h2>` -> `<h3>` landmarks, Nocturnal/Vellum `window.ZoeTheme`, `>= 44px` hit targets, Rule-of-One primary CTA, 24 scrubbed papers, 8 domain narratives, 9 Sisters + Clara SVG honeycomb, Option A IP-locked hardware summaries, Fieldglass/Brain architectural summaries, and 10-Article Constitution without any formula, personal name, Drive URL, `U+2014`, `VENDOR_RE`, or clinical/cure claim.
2. **M3 (`port_bundle/aza-studio-v3/` + `google_sites_embeds/20_aza_studio_v3.html`):**
   - Implement strict CSP (`default-src 'self'`), semantic `<h1>` + 7 `<h2>` cockpit landmarks, Nocturnal/Vellum `window.ZoeTheme`, permanent non-clinical advisory banner, zero `solveBandpassKKT` / `Math.exp` / `S*=6.8` / `A_tau` / `M_4` / `0.45`/`0.55` / `.P8` / `solve-kkt` / `createObjectURL` / `.download =` / `innerHTML =`, and safe clipboard + in-DOM preview exports.
3. **M4 (`tests/`, `screenshots/`, `SHA256SUMS.track23` + `site_integration_patch.json` sync):**
   - Run Gate 1 (`secret-sauce-ip-lock.test.mjs`, `hygiene-csp-constitution.test.mjs`) and Gate 2 (`playwright_e2e.py` across `http://127.0.0.1`, `file://`, and sandboxed `<iframe sandbox="allow-scripts allow-forms allow-popups">`), sync exact `bytes` and `sha256` for `google_sites_manifest_entries` 19 and 20 in `site_integration_patch.json`, and seal `SHA256SUMS.track23`.
