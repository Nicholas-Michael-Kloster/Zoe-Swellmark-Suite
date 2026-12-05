# Ablation v3.0 + GEM Forensic Audit & Ground-Truth Reconciliation Report (`AUDIT_REPORT.md`)

**9-Sister Council Governance:**
- **Lead:** `Mono (2,-1)` (1-bit formal verifier, Secret-Sauce IP lock, CSP/DLP firewall, SHA-256/SHA-384 integrity)
- **Support:** `Gemma (0,-1)` (GEM Spatial IR layout, Nocturnal Obsidian / Daylight Vellum parity, vector crests)
- **Verifier:** `Sage (-1,1)` (ground-truth ZIP inventory reconciliation, pricing & metric verification)
- **Central Hub:** `Zoe (0,0)` (Creative Intelligence synthesis, Answer / Ask / Abstain framing, 7 constitutional invariants)

**Constitutional Invariants (Always Enforced):**
`advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`, `sentience_claimed=False`, `zoe_clone_claimed=False`, `l5_agi_qualified=False`.

---

## 1. Executive Scope, Read-Only Methodology & Safe Audit Notation

This audit covers a strictly read-only forensic inspection of three source artifacts in `/home/cowboy/Downloads/`:
1. **Canonical Primary Source 1 (v2):** `/home/cowboy/Downloads/abl_tion_v3_0_gem_complete_master_portal_re_workbench_nuclide_research (1).html` (`508,571` UTF-8 bytes, `508,137` characters, `2,649` lines).
2. **Baseline v1 Source 1:** `/home/cowboy/Downloads/abl_tion_v3_0_gem_complete_master_portal_re_workbench_nuclide_research.html` (`491,247` UTF-8 bytes, `490,867` characters, `2,422` lines).
3. **Source 2 Codebase Archive:** `/home/cowboy/Downloads/ablation-main.zip` (`294,669,460` bytes / `281.02` MiB), inspected **strictly in-memory** via Python `zipfile` without extracting the archive or staging raw source/binary files inside `/home/cowboy/teamwork_projects/zoe_ablation_v3_gem_portal/`.

**Safe Audit Notation Rule (`SPEC.md` §3.2):** Because Gate 1 scans all non-binary workspace text files, this report and `ZIP_GROUND_TRUTH_INVENTORY.json` never echo verbatim Secret-Sauce symbols/equations/constants, raw private `drive`/`sites` URLs, malformed `https` triple-slash strings, legacy personal GitHub URLs, literal `U+2014` em-dash characters or their HTML entity, or raw creator personal names/handles. Every finding is documented with exact counts, line/file locations, and redacted token-class labels (e.g., `[REDACTED_ACCESSIBLE_VOLUME_SYMBOL]`, `[REDACTED_DRIVE_URL]`, `[REDACTED_SITES_URL]`, `[REDACTED_PERSONAL_SURNAME]`).

---

## 2. Source 1 v1-vs-v2 Delta (`baseline .html` -> `canonical (1).html`)

| Metric / Feature | Baseline v1 (`.html`) | Canonical v2 (`(1).html`) | Exact Delta (`v1 -> v2`) | Audit Action for M2 / M3 |
|---|---:|---:|---:|---|
| UTF-8 file size (bytes) | `491,247` | `508,571` | `+17,324` bytes | Rebuild clean modular bundle + embed |
| Character count | `490,867` | `508,137` | `+17,270` chars | Strip bloat & inline styles |
| Lines / Newlines | `2,422` / `2,421` | `2,649` / `2,648` | `+227` lines | Modularize CSS/JS/data for M2 |
| Headings (`H1` / `H2` / `H3` / `H4`) | `1 / 14 / 26 / 1` (`42`) | `1 / 15 / 28 / 1` (`45`) | `+1` H2, `+2` H3 (`+3` total) | Preserve clean semantic hierarchy |
| Inline `<script>` payload chars | `427,303` | `435,567` | `+8,264` chars | Externalize in M2; SHA-256 pin in M3 |
| Static HTML `style=` attributes | `75` | `93` | `+18` | Eliminate all (`0` allowed) |
| Dynamic JS `style:` props in `el()` | `52` | `55` | `+3` | Replace with CSS classes / `[hidden]` |
| `U+2014` em-dash codepoints | `18` | `28` | `+10` | Strip all (`0` allowed) |
| `[REDACTED_ACCESSIBLE_VOLUME_SYMBOL]` | `10` | `12` | `+2` | Strip all (`0` allowed) |
| `"Bicameral"` (case-insensitive) | `27` | `33` | `+6` | Replace with `ZoeSafetyNet` + Left/Right Chamber framing |
| `[REDACTED_DRIVE_URL]` | `29` | `29` | `0` | Strip all (`0` allowed) |
| `[REDACTED_SITES_URL]` | `3` | `3` | `0` | Strip all (`0` allowed) |
| `[REDACTED_CLOUD_DRIVE_PHRASE]` | `8` | `9` | `+1` | Strip all (`0` allowed) |
| `[REDACTED_AI_VENDOR_DOC]` (`EXPLAIN_LENSES.origin`) | `0` | `1` | `+1` | Strip third-party AI vendor reference |
| `[REDACTED_MALFORMED_HTTPS_TRIPLE_SLASH]` | `1` | `1` | `0` | Replace with `"wildcard HTTPS origin"` |
| `127.0.0.1` loopback CLI mentions | `2` | `2` | `0` | Keep strictly as `<pre><code>` text (never fetched) |
| `.apk` mentions (`mobile_bridge.apk`, parser copy) | `3` | `3` | `0` | Replace `mobile_bridge.apk` with `android_bridge_dex` |
| `download` substrings / whole-word | `18` / `7` | `18` / `7` | `0` | Remove `createObjectURL` + client-side HTML export buttons |
| `free` substrings / whole-word (`$0`/free tier) | `18` / `15` (`0`) | `18` / `15` (`0`) | `0` | Technical compounds only (`use-after-free`, `GUI-free`); zero `$0` tiers |
| Personal names (`[REDACTED_PERSONAL_SURNAME]`, `[REDACTED_GIVEN_NAME]`, `[REDACTED_FULL_NAME_ALT]`) | `0` | `0` | `0` | Maintain `0` across all deliverables |

### New UX Additions & Regressions in Canonical `(1).html`
1. **Plain-English Lead Hero (`#ovHeroHeading` + `.hero-lead`):** Replaces the generic v1 heading (`"Ablation v3.0 + GEM."`) with a plain-English problem statement describing how `ABL∀TION` reads stripped software and firmware to answer (a) whether vulnerable logic is present via rapid CPU sweeping, and (b) when a patch boundary occurred across releases, compilers, and architectures.
2. **Walkthrough Box (`#what-is-ablation`, `.what-is-box`):** Adds `+1` `<h2>` (`"Why is it called ABL∀TION and what problem does it solve?"`) and `+2` `<h3>` headings (one for the 4-Layer Noise-Ablation Funnel and one for the `attr_list_add_impl` cross-version walkthrough), along with:
   - `#explainLensTabs` (`4` tabs: `plain`, `re`, `bicameral`, `origin`) + `#explainLensPanel` driven by `EXPLAIN_LENSES` (lines `1368-1389`).
   - `#ablationFunnelBtns` + `#ablationFunnelOut` (`4`-stage funnel) driven by `FUNNEL_STEPS` (`f1`..`f4`, lines `1391-1420`).
   - `.era-timeline` (`4` `.era-bar` cards) + a `4`-row bottleneck comparison table.
   - New CSS rules (`.what-is-box`, `.lens-panel`, `.funnel-grid`, `.funnel-step`, `.era-timeline`, `.era-bar`) and `renderWhatIsAblation()`.
3. **New Leaks Introduced by v2 Walkthrough Copy:**
   - `EXPLAIN_LENSES.bicameral` (line `1382`) and the 4th row of the bottleneck comparison table (line `572`) introduce `+2` occurrences of `[REDACTED_ACCESSIBLE_VOLUME_SYMBOL]` (`10 -> 12`) and `+6` case-insensitive `"Bicameral"` tokens (`27 -> 33`).
   - `EXPLAIN_LENSES.origin` (lines `1386-1387`) introduces a new `[REDACTED_CLOUD_DRIVE_PHRASE]` occurrence and a third-party AI vendor document leak (`[REDACTED_AI_VENDOR_DOC]`).
   - Unverified empirical figures appear in `EXPLAIN_LENSES.plain`, `FUNNEL_STEPS.f3`, the funnel `<h3>`, and `.era-timeline` (detailed and reconciled in Section 6).
4. **Archive Filter Chip Mismatch (`#page-archives`):** v2 updates two chip labels from `"All Drive Assets (11)"` -> `"All Drive Assets (15)"` and `"Papers & S.O.P.s (3)"` -> `"Papers & Origin Docs (7)"`, even though `AUX.drive_archives` (line `1219`) still contains `11` entries. Both `#page-archives` and `AUX.drive_archives` are stripped entirely in M2/M3.

---

## 3. Forensic Leak, IP-Lock, CSP & Hygiene Audit of Canonical Source 1 (`(1).html`)

### 3.1 Secret-Sauce IP Lock Findings
- **`[REDACTED_ACCESSIBLE_VOLUME_SYMBOL]` (`12` occurrences across `11` lines):**
  - Line `572` (bottleneck table row 4), Line `885` (`#page-bicameral` header), Lines `904`, `905`, `906`, `939`, `944`, `946`, `964` (`#page-bicameral` content & SVG/diagram tables), Line `1219` (`AUX.bicameral_paper`), Line `1382` (`EXPLAIN_LENSES.bicameral`).
  - *Action:* Strip `#page-bicameral`, `AUX.bicameral_paper`, and all `[REDACTED_ACCESSIBLE_VOLUME_SYMBOL]` notation. Replace with a black-box `ZoeSafetyNet` Stability, `Answer / Ask / Abstain` Gate, and DLP Sandbox panel plus Secret-Sauce-free Left/Right Chamber copy in `Why + GEM & Zoe`.
- **Other Secret-Sauce Symbols (`0` in HTML, `11` regex false-hits / `1` benign compound):**
  - `[REDACTED_WEIGHTED_FUNCTIONAL]`: `0` occurrences.
  - `[REDACTED_SURPRISAL_CONSTANT]`: `0` occurrences (`10` regex pattern lines in `FORGE` / JS logic contain wildcard quantifier syntax, not the surprisal constant).
  - `"formula"`: `1` occurrence on line `1217` inside `CATALOG` (`"Homebrew-formula"`).
  - `"Bicameral"`: `33` case-insensitive occurrences (`21` capitalized) across lines `7`, `398`, `499`, `572`, `884`, `892`, `1127`, `1219`, `1382`, `1387`, `2015`, `2095`, `2132`, `2539`, `2543`, `2631`, plus lowercase/compound occurrences. *Action:* Remove/replace all `"Bicameral"` framing with deterministic Left Chamber (`Ablation + GEM`) + bounded Right Chamber (`ZoeSafetyNet`) terminology.

### 3.2 Private URLs, Dead Links, & Option A Commercial IP-Lock Findings
- **Private `[REDACTED_DRIVE_URL]` (`29` occurrences):** Line `796` (`1` file link), Line `806` (`1` file link), Line `885` (`2` file links), Line `1219` (`AUX.drive_archives`: `18` file links + `7` folder links). *Action:* Strip all `29` URLs and replace vector crests with pure inline `<svg>` assets.
- **Private `[REDACTED_SITES_URL]` (`3` occurrences):** Line `1129` (`2` URLs: `new` and `edit` draft), Line `1219` (`1` `edit` draft URL). *Action:* Strip all `3` URLs.
- **Malformed `[REDACTED_MALFORMED_HTTPS_TRIPLE_SLASH]` (`1` occurrence):** Line `1217` inside `CATALOG` (`FPAM-EXT-1` description). *Action:* Replace with safe non-URL prose `"wildcard HTTPS origin"`.
- **Loopback `127.0.0.1` (`2` occurrences):** Line `1219` inside `AUX.ablation_modes` (`ablation zoe --mode zoe-local --base-url http://127.0.0.1:8080`). *Action:* Retain strictly as non-fetched CLI reference text inside `<code>`/`<pre>` blocks.
- **Legacy `[REDACTED_LEGACY_GITHUB_URL]`:** `0` occurrences.
- **`.apk` & Option A Export/Download Leaks:**
  - `3` `.apk` mentions on lines `1217` (`CATALOG` Android DEX parser copy) and `1219` (`AUX.bench_samples` id `android-apk` / `mobile_bridge.apk`). *Action:* Rename `mobile_bridge.apk` specimen to `android_bridge_dex` (`Android DEX + JNI ARM64`) and keep zero `.apk` download links or filename artifacts.
  - `18` `download` substring matches (`7` whole-word) across lines `1135`, `1205`, `1217`, `1219`, `1294`, `1299`, `1304`, `2583`, `2601`, including `downloadSiteHtmlBtn`, `modalDownloadHtmlBtn`, and `URL.createObjectURL` (line `1296`). *Action:* Remove all `createObjectURL`, `.download =`, `download=` attributes, and client-side HTML/binary export triggers; route commercial CTAs to `../buy/index.html` (or `https://nuclide-research.com/buy/` in embed slot `#21`) and `"Copy Configuration Packet"`.

### 3.3 CSP, DOM & Typography Hygiene Violations in `(1).html`
- **CSP Meta Tag:** `0` (`<meta http-equiv="Content-Security-Policy">` missing).
- **Inline Style & Script:** `1` large inline `<style>` block; `1` `435,567`-char inline `<script>` block; `93` static HTML `style=` attributes; `55` dynamic JS `style:` props in `el()` calls (plus line `2292` `img` inline `style`). `0` `on*=` attributes; `0` `innerHTML` assignments.
- **`U+2014` Em Dashes:** `28` occurrences across `15` lines (`435`, `494`, `509`, `518`, `804`, `1218`, `1219`, `1337`, `1372`, `1377`, `1382`, `1595`, `1736`, `2373`, `2415`, etc.); `0` HTML named entities for `U+2014`. *Action:* Replace all `28` em dashes with ASCII punctuation (`--`, `:`, `,`, or parentheses).
- **Third-Party Vendor Phrases:** `9` `[REDACTED_CLOUD_DRIVE_PHRASE]` occurrences (lines `7`, `796`, `1034`, `1035`, `1219`, `1386`, `2278`, `2395`) and `1` `[REDACTED_AI_VENDOR_DOC]` occurrence (line `1387`). *Action:* Strip all third-party vendor names (`VENDOR_RE` / `META_VENDOR_RE`).
- **Branding Normalization:** Legacy `CRI` / `Creative Renaissance Intelligence` labels were normalized to `Creative Intelligence` across public portal surfaces.

### 3.4 Embedded Data Objects Verified in `(1).html`
- `CATALOG` (`287,169` JSON chars, `contract="nuclide-ablation-catalog/v1"`): `11` stats keys (`domains: 10`, `capabilities: 135`, `analyzers: 343`, `domain_modules: 102`, `sweeps: 14`, `reference_docs: 620`, `known_anomalies: 21`, `workflows: 9`, `standards_frameworks: 8`, `standards_met: 32`, `isas: 37`), `6` `why_different`, `8` `comparison_rows`, `10` `capability_domains` summing to `135` (`9+24+18+8+20+17+13+7+6+13`), `10` `doc_guides`, `620` `reference_modules`.
- `PIPELINE` (`34,692` JSON chars): `69` `mods`, `9` `stages` (`L0`-`L7` + `L3.5`), `69` `links`.
- `AUX` (`46,698` JSON chars): `6` base64 `svgs`, `37` `isa_targets`, `4` `bench_samples`, `5` `ablation_modes`, `4` `ablation_tiers`, `3` `setup_matrix` OSes (`linux`, `windows`, `macos`), `bicameral_paper` (`8` keys, strip/replace), `4` `forge_presets`, `10` `safe_code_sop` sections (`01`-`10`), `11` `drive_archives` (strip).

---

## 4. Source 2 (`ablation-main.zip`) Ground-Truth Inventory

Inspected strictly in-memory via Python `zipfile`:
- **Archive Size & Counts:** `294,669,460` bytes (`281.02` MiB), `2,846` total entries (`2,625` files, `221` directory entries).
- **Exact File Extensions (`2,625` files):** `.py`: `1,042`; `.md`: `827`; `.png`: `192`; `.npz`: `141`; `.svg`: `107`; `.json`: `80`; `.txt`: `32`; `.c`: `27`; `<no_ext>`: `26`; `.h`: `20`; `.gem`: `16`; `.sh`: `15`; `.jpg`: `12`; `.yml`: `11`; `.html`: `9`; `.toml`: `8`; `.gif`: `6`; `.ps1`: `6`; `.ico`: `5`; `.in`: `5`; `.pdf`: `5`; `.tex`: `5`; `.icns`: `4`; `.gz`: `4`; `.csv`: `3`; `.js`: `3`; `.css`: `3`; `.yaml`: `2`; `.jpeg`: `2`; `.o`: `2`; `.webmanifest`: `1`; `.a`: `1`; `.ini`: `1`; `.ansi`: `1`; `.pkl`: `1`.
- **Exact Test `.py` Reconciliation:**
  - `ablation-main/tests/*.py`: `160` (`159` `test_*.py` + `ablation-main/tests/integration/__init__.py`)
  - `ablation-main/gem-lab/tests/*.py`: `2` (`test_accessibility.py`, `test_autonomy.py`)
  - `ablation-main/zoe/` test-related `.py`: `19` (`cerotto`: `7`, `graphics-environment-manager`: `7`, `kevlar`: `4`, `brain-gem`: `1`)
  - **Total unique test-related `.py`:** `181` (`178` matching `test_*.py`; `179` excluding `__init__.py` and `conftest.py`).
- **Exact Module & Directory Breakdown:**
  - `ablation/` (`447` files): `ablation/analyzers/` (`343` `.py`, `340` non-`__init__`), `core/` (`29`), `ibm_zos/` (`16`), `ibm_timi/` (`9`), `zoe_stem/` (`9`: `__init__.py`, `agent_provider.py`, `amazon_models.py`, `cellgemma_re.py`, `eliza_gear1.py`, `metacognition.py`, `router.py`, `safety_net.py`, `zoe_os_runtime.py`), `parsers/` (`8`), `data/` (`6`), `hpux/` (`6`), `export/` (`3`), `m88k/` (`3`), `docs/` (`2`), `profiles/` (`2`), `sunos/` (`2`), `integrations/` (`1`), root (`8`: `cli.py`, `headless.py`, `module_builder.py`, `a11y_cli.py`, `emblem.py`, `pixel_bridge.py`, `tiers.py`, `__init__.py`).
  - `modules/`: `103` `.py` (`102` non-`__init__` domain modules).
  - `sweeps/`: `15` `.py` (`14` non-`__init__` sweeps).
  - `gem-lab/`: `109` files.
  - `docs/` (`760` files): `reference-modules/` (`620` `.md`), `capability-audit/` (`41`), `i18n/` (`32`), `reference-anomalies/` (`21`), `workflows/` (`9`), `updates/` (`3`), `integrations/` (`2`), `company-index/` (`1`), `forge/` (`1`), `prompts/` (`1`), `sbom/` (`1`), root (`28`).
  - `docs/capability-audit/SUMMARY.md` baseline (at `v2.86.0`, `2026-10-24`): `407` non-test non-`__init__` code files, `402` granular capability records across `10` groups (`36+39+38+17+100+19+88+30+18+17`).
  - `zoe/` (`893` files): `zoe/components.lock.json` (`schema_version: 1`, `identity: "ZOE is allgems"`, `zoe_baseline: "f30c981"`) pins `9` components (`ablation` plus `8` subtree directories: `next-token-predictability` [`283`], `graphics-environment-manager` [`220`], `cerotto` [`89`], `brain-gem` [`29`], `kevlar` [`20`], `gem-helen` [`15`], `pdf-signature-toolkit` [`9`], `Chalkboard` [`3`]). `zoe/guiai-lab/` contains `158` files (`guiai/` `61`, `docs/` `48`, `metrix/` `13`, `stress/` `12`, `packaging/` `10`, `licenses/` `4`, root `10` including `GEM.md`, `GEM-VISION.md`, `HARDENING.md`, `INSTALL.md`, `README.md`).
- **Exact 37 ISAs (`21 + 6 + 2 + 8 = 37`):**
  - *Native CPUs (21):* `x86-32`, `x86-64`, `ARM32`, `ARM64`, `Thumb-2`, `MIPS32`, `MIPS64`, `nanoMIPS`, `PPC32`, `PPC64`, `PPC476`, `RISC-V RV32`, `RISC-V RV64`, `Alpha AXP`, `Synopsys ARC`, `LoongArch64`, `PA-RISC`, `SunOS SPARC`, `z/OS S/390`, `Motorola M88K`, `MCS-51 / 8051`.
  - *Automotive ECUs (6):* `TriCore`, `C166 / C167`, `V850 / RH850`, `M68K / CPU32`, `Renesas SH-2A`, `TI TMS320C28x`.
  - *FPGA & Silicon (2):* `MicroBlaze`, `Versal & ZynqMP`.
  - *VMs & Runtimes (8):* `Android DEX+JNI`, `Java JVM`, `HarmonyOS ArkTS`, `Erlang BEAM`, `MicroPython`, `Python Bytecode`, `IBM TIMi/SAVF`, `TclPro (.tbc)`.
- **Verified `ZoeSafetyNet` & Security Capabilities:**
  1. NFKD/NFKC Unicode homoglyph normalization (`ablation/zoe_stem/metacognition.py`).
  2. `[UNTRUSTED_BINARY_CONTEXT]` untrusted artifact fencing (`fence_untrusted_context`, `safety_net.py`).
  3. `shell=False` execution boundary (`resolve_execution_boundary`, `max_external_actions=0`, `user_agent_own_risk=True`).
  4. Loopback-only SSRF validation (`ALLOWED_LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}`, `router.py`).
  5. Ordered outbound DLP secret redaction (`PRIVATE_KEY_PEM`, `AWS_ACCESS_KEY`, `GITHUB_TOKEN`, `API_KEY_PREFIX`, `BEARER_TOKEN` -> `[REDACTED_SECRET]`, `amazon_models.py` & `safety_net.py`).
  6. CNSA 2.0 96-hex-char SHA-384 Merkle receipt chain (`MerkleReceiptChain`, `zoe_os_runtime.py`).
  7. Headless CI/CD SARIF 2.1.0 & batch JSON engine (`HeadlessEngine`, `headless.py`).
  8. `CellGemmaResidualAnalyzer` (`cellgemma_re.py`: `20`-primitive Stage-0 `DEFAULT_RUNTIME_BASELINE` mean-shift subtraction, Cooper-Harvey-Kennedy dominators, Edmonds-Karp CFG min-cut in `CFGMinCutDominatorEngine`).
  9. 38-Family Cryptanalysis Observatory (`zoe_os_runtime.py`, `tiers.py`, `modules/crypto_audit.py`, `ablation/analyzers/crypto_pattern_detector.py`).
  10. 9-Sister Honeycomb Council (`NINE_SISTERS`: `Zoe (0,0)`, `Gemma (0,-1)`, `Tosi (1,-1)`, `Mono (2,-1)`, `Tetra (1,0)`, `Eliza (0,1)`, `Sage (-1,1)`, `Flora (-2,1)`, `Lumen (-1,0)`).
  11. Live `Alt+M` `module_builder.py` (`scanner`, `parser`, `taint`, `analyzer` templates; two-pass AST validation; `fcntl.flock` locking; SHA-256 registry pinning).
  12. Accessibility (`a11y_cli.py`, `emblem.py`: `--accessible`, `--no-color`, `NO_COLOR`, `CLICOLOR=0`, `TERM=dumb`, `ABLATION_ACCESSIBLE=1`, `[PASS]`/`[WARN]`/`[FAIL]`/`[INFO]`).
- **`CHECKSUMS.txt` Hashes:**
  - `ablation-2.94.0.tar.gz`: `ab57c94d05449f646dfe8150e8b697622b96670a614779649279120150d0734f`
  - `ablation-2.95.0.tar.gz`: `7c4dc4253ac78f19be096a03184cf1c8281605381aa689b62b568ec947571dea`
- **Personal Name Exclusion Counts in Source 2:** `56` text files in `ablation-main.zip` contain `[REDACTED_PERSONAL_SURNAME]` and `67` contain `[REDACTED_GIVEN_NAME]` (e.g., `ablation/headless.py` docstring, `ablation/zoe_stem/safety_net.py`, docs/headers). All personal names remain strictly excluded from M2/M3/M4 deliverables.

---

## 5. Commercial Pricing Reconciliation

| Source | Contract / Model | Tiers & Price | Free / `$0` Tier | Public Portal Policy |
|---|---|---|---|---|
| `ablation-main/README.md` + `ablation/tiers.py` | `ablation-tiers/v2` (`flat_one_time_500`) | **Ablation Perpetual**: `$500` one-time (Teams & updates included) | `False` (`0` free tiers) | Documented in M1 audit/inventory only; **stripped** from M2/M3 public portals |
| `nuclide-research.com/buy/` + Source 1 portal | Enterprise Workstation Annual Editions | **Home** `$2,499/yr`, **Essential** `$6,999/yr`, **Expert** `$19,999/yr`, **Ultimate** `$39,999/yr`; **Teams** `+$4,999/yr`, **Floating** `+$9,999/yr` (Expert/Ultimate), optional 15% Zoe bundle credit in `/buy/` | `False` (`0` free tiers) | **Exclusive** pricing shipped in `port_bundle/ablation-v3/`, `21_ablation_v3_portal.html`, and `site_integration_patch.json` |

---

## 6. Provenance Verification of `(1).html` Story & Walkthrough Claims

| Claim in `(1).html` | Verification Status | Exact Grounded Source / Action |
|---|---|---|
| `885` functions narrowed in `~35s` to `5 to 10` confirmed taint paths | **VERIFIED** | `docs/workflows/fortinet-firmware.md` (lines `84`, `92`) + `docs/CHANGELOG.md` (line `1707`) |
| `SemanticSearcher` builds BERT behavioral embeddings in `~35s` for `19,000` functions on CPU | **VERIFIED** | `docs/getting-started.md` (line `90`); distinguish cleanly from the 885-function Fortinet sweep |
| `37+` supported ISAs (`21 + 6 + 2 + 8 = 37`) | **VERIFIED** | `README.md`, `ablation/tiers.py`, `ablation/headless.py`, `ablation/zoe_stem/zoe_os_runtime.py`, `docs/COMMERCIAL-AND-MONETIZATION.md` |
| `11` BinFuse behavioral opcode categories (`0..11` incl. `OTHER_OP`) | **VERIFIED** | `ablation/analyzers/semantic_search.py` (line `7`) + `ablation/analyzers/opseq.py` (lines `8-20`, `47`) |
| `16+` ISA static taint tracking + Z3 `PathSolver` branch feasibility | **VERIFIED (FRAMED)** | `33` taint files (`25` `taint_tracker*.py` + `tainted_string_tracker.py` + `7` specialized) in `ablation/analyzers/`; `docs/reference-modules/binary-lifting.md` (line `42`: `16 ISAs` structural backends); `modules/path_solver.py` + `docs/reference-modules/finding-validation.md` (line `47`: bounded Z3 `BitVec` on x86-64). Frame accurately as `"16+ ISA static taint tracking + Z3 PathSolver feasibility"`. |
| `RODATA_CONST` pruning + `20`-primitive Stage-0 subtraction + Cooper-Harvey-Kennedy dominators + Edmonds-Karp CFG min-cut | **VERIFIED** | `ablation/analyzers/sink_arg_classifier.py` + `ablation/zoe_stem/cellgemma_re.py` (`DEFAULT_RUNTIME_BASELINE`, `CFGMinCutDominatorEngine`) |
| `attr_list_add_impl` cross-version corpus + `VersionTracker` 3-stage pipeline + Cisco PSIRT CVE track record | **VERIFIED (CORPUS=28)** | `ablation/analyzers/version_delta.py` (lines `66-176`, `847-875`: **28 binary versions** `9.2.4` to `9.22.x`, variants `v1`/`v2a`/`v2b_short`/`v2b_long`/`v2c`; explicitly notes `impl_variant` classifies implementation variants rather than patched/unpatched state directly) + `README.md` (lines `387-397`: Cisco PSIRT & `CVE-2026-76420`, `76412`, `76413`, `76447`, `20241`) |
| `"60%+"` boilerplate reduction | **UNVERIFIED (`0` matches)** | **Exclude** from public surfaces; describe verified `RODATA_CONST` pruning + `20`-primitive Stage-0 subtraction + Edmonds-Karp min-cut instead |
| `"118 -> 42 blocks (-64%)"` | **UNVERIFIED (`0` matches)** | **Exclude** from public surfaces |
| `"33 versions"` (`attr_list_add_impl`) | **UNVERIFIED (`0` matches)** | **Replace** with verified **28-binary-version** corpus (`9.2.4` to `9.22.x`) |
| `"50-94 MB"` binary / `"under 2 minutes"` | **UNVERIFIED (`0` matches)** | **Exclude**; cite verified `885` functions in `~35s` and `19,000` functions in `~35s` |
| `"Jaccard ~0.11-0.19 / ~0.96-0.97 / ~0.21"` | **UNVERIFIED (`0` matches)** | **Exclude** unverified Jaccard intervals |
| `"ARM64 FTD 10.0 / 1200 Homolog 0.82 (5.9x)"` | **UNVERIFIED (`0` matches)** | **Exclude** unverified homolog score/multiplier |
| `"580 firmware updates"` | **UNVERIFIED (`0` matches)** | **Exclude** from public surfaces |

---

## 7. Downstream Remediation Checklist for M2, M3 & M4

1. **M2 (`port_bundle/ablation-v3/` + `site_integration_patch.json`):** Externalize CSS/JS (`portal.css`, `portal_data.js`, `portal.js`) under strict `default-src 'self'` CSP with `0` `style=`/`on*=`/`innerHTML`/`el.style.*` mutations; implement the Plain-English Lead Hero, 4 Explanation Lenses (`Why + GEM & Zoe` IP-locked, `Origin` vendor-sanitized), 4-Layer Noise-Ablation Funnel (pure SVG/CSS/JS), black-box `ZoeSafetyNet` + 7 constitutional invariants, `makeMemoryStorage()` sandbox fallback, `android_bridge_dex` specimen cleanup, `$2,499`-`$39,999/yr` pricing routed to `../buy/index.html`, and zero-conflict `site_integration_patch.json` (avoiding `"Google Sites"` space-separated vendor phrase).
2. **M3 (`google_sites_embeds/21_ablation_v3_portal.html`):** Single-file self-contained embed matching M2 UX parity under `default-src 'none'; connect-src 'none'; img-src data:; font-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none';` with exact `style-src 'sha256-...'` and `script-src 'sha256-...'` hashes, outbound sibling links targeting `https://nuclide-research.com/{buy,ablation,zoe,values}/` (`target="_blank" rel="noopener noreferrer"`), and `makeMemoryStorage()` + clipboard fallback.
3. **M4 (`tests/` + `screenshots/` + `SHA256SUMS.track25`):** Enforce partitioned Gate 1 (`secret-sauce-ip-lock.test.mjs`, `hygiene-csp-constitution.test.mjs` with dynamically built regexes), run Playwright Gate 2 across `http://127.0.0.1`, `file://`, `<iframe sandbox src>`, and `<iframe sandbox srcdoc>` on Desktop (`1440x900`) and Mobile (`390x844`) in Nocturnal Obsidian & Daylight Vellum, capture all 6 PNGs, and seal with `SHA256SUMS.track25`.
