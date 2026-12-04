# Google Firebase Hosting and Hybrid Google Sites Operator Runbook

**Document Scope:** Zero-downtime migration path from GitHub Pages to Google Firebase Hosting for `nuclide-research.com`, paired with a hybrid Google Sites Workspace portal at `portal.nuclide-research.com`.  
**Council Attribution (9-Sister Honeycomb Grid):**
- **Lead:** `Mono (2, -1)` (security, Content Security Policy, Option A IP firewall)
- **Support:** `Zoe (0, 0)` (architecture and UX continuity)
- **Verifier:** `Sage (-1, 1)` (dry-run verification and test proofs)

**Related Kit Files:**
- `scripts/prepare_google_hosting.sh`
- `templates/firebase.json`
- `templates/firebaserc.json`
- `templates/google-firebase-deploy.yml`
- `templates/GOOGLE_SITES_EMBED_MANIFEST.json`
- `tests/test_google_hosting_kit.py`

---

## 1. Architecture Comparison Table

| Dimension | GitHub Pages Live Now | Firebase Hosting CDN | Recommended Hybrid: Main Site on GitHub/Firebase + portal.nuclide-research.com on Google Sites for Docs/Slides/Drive |
|---|---|---|---|
| **Routing and DNS** | Serves `nuclide-research.com` via `CNAME` (`nuclide-research.com`) and `.nojekyll` at repository root. | Global CDN serving `nuclide-research.com` / `www.nuclide-research.com` with explicit `cleanUrls: false` and `trailingSlash: true`. | Main site stays on GitHub Pages during `--dual-host` preview and transitions to Firebase Hosting CDN when DNS is verified; `portal.nuclide-research.com` maps to Google Sites via `CNAME` (`portal` -> `ghs.googlehosted.com`). |
| **CSP and HTTP Security Headers** | GitHub Pages does not allow custom HTTP response headers (`Content-Security-Policy`, `Strict-Transport-Security`, `Permissions-Policy`). | Full `hosting.headers` control: HSTS (`max-age=63072000; includeSubDomains; preload`), `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Permissions-Policy`, and strict CSP (`frame-ancestors 'self';` on `**`). | Firebase enforces strict CSP on `nuclide-research.com` (`**` and `/buy/**` locked to `frame-ancestors 'self';`) and, only with `--allow-sites-embed`, permits `sites.google.com` framing exclusively on the 7 designated interactive showcase routes. |
| **Static Build Behavior** | Serves root HTML/CSS/JS/JSON directly via `.nojekyll`. | `prepare_google_hosting.sh` inspects `package.json` with strict JSON parsing; root `index.html` resolves `"public": "."` even when a test-only `package.json` exists, and ignores `tests/**`, `*.py`, `.github/**`, `.git/**`, `SHA256SUMS.site`, and `reseal.py`. | Antigravity, Git, CLI, and Playwright QA build and verify the static root once; Google Sites embeds showcase URLs via one-time `Full page embed` frames that pick up subsequent CLI deploys automatically. |
| **Option A IP Boundary Isolation** | Relies on repository separation; no per-header anti-clickjacking control. | Removes wildcard CAD/SDK/firmware CORS (`Access-Control-Allow-Origin: *`) and keeps raw `.stl`, `.dxf`, `.scad`, `.glb`, `.gltf`, `.zip`, `.p`, `.pbin`, `.p8` deliverables private behind `/buy/`. | Strict separation: commercial `/buy/**` remains unframed (`frame-ancestors 'self';`), private repositories (`zoe-monorepo`) are never linked, and Google Sites Drive/Slides embeds are curated to public advisory materials only. |
| **Workspace Docs, Slides, and Drive Integration** | Manual static links only. | Static asset hosting only; no native Google Workspace document lifecycle. | Native Workspace Docs, Slides, and curated Drive folder presentation on `portal.nuclide-research.com` alongside live embedded interactive labs from `nuclide-research.com`. |
| **Rollback Speed** | Instant `git revert` on `main`. | Instant release clone via `npx firebase-tools hosting:clone` or Firebase Console release history. | Dual-host default keeps `CNAME` and `.nojekyll` intact; DNS/GitHub Pages rollback restores `CNAME`/`.nojekyll` from `.migration_backup/<timestamp>/`, and Firebase rollback clones the prior live version in seconds. |

---

## 2. Antigravity vs. Google Sites vs. Firebase Rationale and Full-Page Embed Strategy

### 2.1 Architectural Rationale
`nuclide-research.com` hosts static zero-dependency interactive laboratories, deterministic JSON registries, and Playwright-verified routes (`/autonomy-lab/`, `/tomography-arena/`, `/poetic-resonance/`, `/gam1-biomechanics/`, `/edge-stack/`, `/slides/`, `/zoe/`, `/values/`, `/buy/`). Rebuilding those interactive modules inside the Google Sites editor would strip version control, break Playwright QA, and remove HTTP security header control.

Instead, the hybrid model assigns each layer to its appropriate boundary:
1. **Antigravity + Git + CLI + Playwright QA:** Owns source code, static root verification, strict CSP emission, and automated test verification on GitHub Pages / Firebase Hosting (`nuclide-research.com`).
2. **Firebase Hosting CDN:** Serves the canonical static site (`"public": "."`) with enforced transport, content-type, and per-route `Content-Security-Policy` headers while excluding internal tests, Python scripts, and `.git` metadata.
3. **Google Sites Workspace Portal (`portal.nuclide-research.com`):** Serves curated Workspace Docs, Slides, and public Drive folders, and mounts designated interactive labs once via **Full page embed**. Because the embed references live showcase URLs on `https://nuclide-research.com/...`, every subsequent Firebase CLI or GitHub Actions deploy refreshes the embedded labs automatically without manual Google Sites re-edits.

### 2.2 Machine-Readable Manifest and Scoped Per-Route Framing
The canonical embed contract is defined in `templates/GOOGLE_SITES_EMBED_MANIFEST.json`.

- **Default Mode (`prepare_google_hosting.sh` without `--allow-sites-embed`):**
  - `"source": "**"` (and explicit `"source": "/buy/**"`) emits:
    `default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'self';`
  - Zero `https://sites.google.com` or `https://*.google.com` framing origins appear anywhere in `firebase.json`.
- **Hybrid Portal Mode (`prepare_google_hosting.sh --allow-sites-embed`):**
  - `"source": "**"` keeps `frame-ancestors 'self';` (protecting `/`, `/values/**`, `/ablation/**`, and all non-showcase routes).
  - Scoped overrides allow `frame-ancestors 'self' https://sites.google.com https://*.google.com;` **only** on the 7 designated interactive showcase routes listed in `templates/GOOGLE_SITES_EMBED_MANIFEST.json`:
    1. `/autonomy-lab/**` (`https://nuclide-research.com/autonomy-lab/`)
    2. `/tomography-arena/**` (`https://nuclide-research.com/tomography-arena/`)
    3. `/poetic-resonance/**` (`https://nuclide-research.com/poetic-resonance/`)
    4. `/gam1-biomechanics/**` (`https://nuclide-research.com/gam1-biomechanics/`)
    5. `/edge-stack/**` (`https://nuclide-research.com/edge-stack/`)
    6. `/slides/**` (`https://nuclide-research.com/slides/`)
    7. `/zoe/**` (`https://nuclide-research.com/zoe/`)
  - An explicit trailing rule for `"/buy/**"` is placed **after** the 7 showcase rules and enforces `frame-ancestors 'self';` so commercial licensing pages are never frameable even when `--allow-sites-embed` is active.

### 2.3 One-Time Google Sites Full-Page Embed Setup
1. Open Google Sites in the authorized Workspace account and create or open the portal site mapped to `portal.nuclide-research.com`.
2. For each of the 7 showcase routes in `templates/GOOGLE_SITES_EMBED_MANIFEST.json`, create a dedicated Google Sites page (`Insert` -> `Pages` -> `Full page embed`, or add a full-width page and insert `Embed` -> `By URL`).
3. Paste the exact canonical HTTPS URL (for example `https://nuclide-research.com/autonomy-lab/`) and choose `Full page embed`.
4. For commercial licensing (`/buy/`), **do not** use an embed frame; add a standard outbound link or button pointing to `https://nuclide-research.com/buy/` (`target="_blank"` / `rel="noopener noreferrer"`).

### 2.4 Workspace Drive, Docs, and Slides Pairing Checklist
- [ ] Confirm every embedded Google Doc, Slide deck, or Drive folder in `portal.nuclide-research.com` uses curated public advisory permissions only (`Viewer` for public advisory items; never grant edit access or expose internal Workspace folders).
- [ ] Confirm zero links point to private repositories (`zoe-monorepo`, internal firmware, or internal CAD repositories).
- [ ] Confirm zero raw CAD, SDK, or firmware artifacts (`.stl`, `.dxf`, `.scad`, `.glb`, `.gltf`, `.zip`, `.p`, `.pbin`, `.p8`) are exposed in Drive embeds or CDN directories.
- [ ] Confirm `/buy/` is linked only as a direct navigation target (`frame-ancestors 'self';` verified).
- [ ] Verify HTTP response headers on both showcase routes and `/buy/` via `curl -I` before publishing `portal.nuclide-research.com`.

---

## 3. Zero-Downtime Squarespace DNS, Google Search Console, and Hybrid Sites Steps

Perform DNS updates incrementally while `--dual-host` keeps GitHub Pages live. Never delete `MX`, `SPF`, `DKIM`, or `DMARC` records.

### 3.1 Preserve Email Routing First (`MX`, `SPF`, `DKIM`, `DMARC`)
Before editing any web routing records in Squarespace Domains (`DNS Settings`):
1. Inventory and screenshot/export all existing `MX` records (such as Google Workspace mail exchangers) and email authentication `TXT` records (`v=spf1 ...`, `*_domainkey` DKIM `TXT`/`CNAME`, and `_dmarc` `TXT`).
2. Leave all `MX` and email `TXT`/`CNAME` records completely untouched throughout migration and cutover.

### 3.2 Google Search Console Domain Verification (`TXT`)
1. Open Google Search Console, add a **Domain** property for `nuclide-research.com`, and copy the `google-site-verification=...` `TXT` token.
2. In Squarespace DNS, add a new record:
   - **Host:** `@`
   - **Type:** `TXT`
   - **Data:** `google-site-verification=<token>`
   - **TTL:** default (`3600` or `Automatic`)
3. Keep any existing `SPF` `TXT` record separate (never overwrite an existing `TXT` record; add a new `TXT` entry).
4. Click **Verify** in Google Search Console once propagation completes.

### 3.3 Hybrid Google Sites Subdomain (`portal.nuclide-research.com`)
1. In Google Sites `Settings` -> `Custom domains`, enter `portal.nuclide-research.com` (requires Search Console domain verification from Section 3.2).
2. In Squarespace DNS, add the subdomain `CNAME`:
   - **Host:** `portal`
   - **Type:** `CNAME`
   - **Data:** `ghs.googlehosted.com`
   - **TTL:** default
3. Wait for Google Sites TLS certificate provisioning (`Active` status) before announcing `https://portal.nuclide-research.com/`.

### 3.4 Apex Forwarding (`301` `@ -> www`), Firebase Custom Domain, and Cutover Table
During initial Firebase validation, keep Squarespace apex/GitHub Pages records pointing to GitHub Pages (`185.199.108.153` - `185.199.111.153` and existing `www` `CNAME` if configured) and test Firebase on the preview channel and `.web.app` / `.firebaseapp.com` origin.

When ready for production DNS cutover to Firebase Hosting:
1. In Firebase Console -> `Build` -> `Hosting` -> `Add custom domain`, add `nuclide-research.com` (and `www.nuclide-research.com`) and record the exact Firebase verification `TXT` record (`hosting-site=<project-id>`) and the two Google Anycast `A` IP addresses shown in Firebase Console.
2. Execute the cutover steps in the table below in order, keeping all `MX` and email `SPF`/`DKIM`/`DMARC` `TXT` records untouched:

| Where | Action / Record Type | Host / Name | Value / Target | Notes |
|---|---|---|---|---|
| **GitHub Repo** | Remove Custom Domain | `Settings -> Pages -> Custom domain -> Remove` | Click **Remove** (paired with `--cutover-remove-gh-pages --confirm-dns-verified`) | Releases `nuclide-research.com` from GitHub Pages and archives `CNAME` / `.nojekyll` into `.migration_backup/<timestamp>/`. |
| **Squarespace DNS** | Delete old web records | `@` and `www` | Old GitHub `185.199.108.*` `A` records and `*.github.io` `CNAME` | **Keep** all `MX` records and email `SPF` / `DKIM` / `DMARC` `TXT` records intact. |
| **Squarespace DNS** | Add `TXT` | `@` | `hosting-site=<project-id>` (exact value from Firebase Console) | Keep permanently so Google renews TLS/SSL automatically. |
| **Squarespace DNS** | Add two `A` records | `@` | Exact Google Anycast IPs shown in Firebase Console (e.g., `199.36.158.100` or `151.101.1.195` / `151.101.65.195`) | Serves the root apex domain over Firebase Hosting CDN with automatic SSL. |
| **Squarespace DNS** | Add `CNAME` | `www` | `<project-id>.web.app` (with `301` apex redirect enabled in Firebase Console) | Automatically `301`-redirects `www` to the apex domain (or configure Squarespace `301` `@ -> www` if `www` is chosen as canonical, keeping `canonical` tags aligned). |
| **Squarespace DNS** | Add `CNAME` + Search Console `TXT` | `portal` (and `@` `TXT`) | `portal` -> `ghs.googlehosted.com` plus `google-site-verification=<token>` `TXT` on `@` | Routes `portal.nuclide-research.com` to Google Sites Workspace portal without affecting apex or email routing. |

### 3.5 Read-Only DNS and Header Verification Commands
Run these read-only checks from a workstation after DNS changes propagate:

```bash
# 1. Confirm email MX and SPF/DMARC TXT records were preserved
dig +short MX nuclide-research.com
dig +short TXT nuclide-research.com
dig +short TXT _dmarc.nuclide-research.com

# 2. Confirm hybrid Google Sites subdomain CNAME resolves
dig +short CNAME portal.nuclide-research.com

# 3. Confirm web A/CNAME records and 301 redirect behavior
dig +short A nuclide-research.com
dig +short CNAME www.nuclide-research.com
curl -I -sS https://nuclide-research.com/ | head -n 20
curl -I -sS https://portal.nuclide-research.com/ | head -n 20

# 4. Verify scoped CSP headers on Firebase Hosting
curl -I -sS https://nuclide-research.com/autonomy-lab/ | grep -iE 'content-security-policy|strict-transport-security|x-content-type-options'
curl -I -sS https://nuclide-research.com/buy/ | grep -iE 'content-security-policy|access-control-allow-origin'
```

---

## 4. Firebase CLI Lifecycle, CI/CD Activation, Cutover, and Instant Rollback Plan

### 4.1 Clean Branch Safety (`feat/google-firebase-hosting`)
Do not mutate `main` directly during setup or preview testing:
1. Create and switch to a clean integration branch before running preparation commands:
   ```bash
   git checkout -b feat/google-firebase-hosting
   ```
2. Preserve all existing GitHub workflows (such as scheduled audit or GitHub Pages deployment workflows) intact until Firebase preview verification and DNS cutover pass completely.

### 4.2 One-Time CLI Authentication and Project Creation
Ensure Node.js 22 and `npx` are available, check existing login status, and authenticate or create the Firebase project once:

```bash
npx --yes firebase-tools login:list
npx --yes firebase-tools login
npx --yes firebase-tools projects:create nuclide-research-web --display-name "NuClide Research Web"
npx --yes firebase-tools use nuclide-research-web
```

### 4.3 Safe Dry-Run and Dual-Host Preparation
Always test against an isolated target or `--dry-run` before writing configuration files:

```bash
cd /path/to/nuclide-research.com

# 1. Zero-write inspection and plan check
/path/to/zoe_google_hosting_kit/scripts/prepare_google_hosting.sh \
  --target-dir . \
  --project nuclide-research-web \
  --domain nuclide-research.com \
  --dry-run

# 2a. Default dual-host prepare (strict frame-ancestors 'self' everywhere; CNAME and .nojekyll untouched)
/path/to/zoe_google_hosting_kit/scripts/prepare_google_hosting.sh \
  --target-dir . \
  --project nuclide-research-web \
  --domain nuclide-research.com \
  --dual-host

# 2b. Hybrid portal prepare (adds scoped sites.google.com framing ONLY to the 7 showcase routes; /buy/** stays 'self')
/path/to/zoe_google_hosting_kit/scripts/prepare_google_hosting.sh \
  --target-dir . \
  --project nuclide-research-web \
  --domain nuclide-research.com \
  --dual-host \
  --allow-sites-embed
```

### 4.4 Preview Channel Deployment and `/browser` Verification Workflow
Deploy a temporary Firebase Hosting preview channel (`https://<project-id>--preview-*.web.app`) without affecting live GitHub Pages traffic:

```bash
/path/to/zoe_google_hosting_kit/scripts/prepare_google_hosting.sh \
  --target-dir . \
  --project nuclide-research-web \
  --domain nuclide-research.com \
  --allow-sites-embed \
  --preview
```

Equivalent direct CLI command executed by `--preview`:

```bash
npx --yes firebase-tools hosting:channel:deploy preview --project nuclide-research-web
```

Capture the returned `https://<project-id>--preview-*.web.app` URL and run `/browser` visual + DevTools Console & Network verification across routes at both **desktop (`1440x900`)** and **mobile (`390x844`)** viewports before promoting to live:
- [ ] **Console and Network Check:** Zero unexpected `404`/`403` asset failures, zero broken CSS/font/script loads, and zero uncaught JavaScript errors in DevTools Console/Network. (Note: under default `connect-src 'none'`, expected `fetch()` blocks on JSON manifests are governed by Section 5; switch to `connect-src 'self'` only with explicit operator opt-in if full `playwright_audit.py` fetch parity is required.)
- [ ] **Desktop (`1440x900`) and Mobile (`390x844`) Viewport Check:** Clean typography, working top navigation, interactive lab drawers/canvases, zero horizontal overflow, and clean trailing-slash navigation without redirect loops.
- [ ] **Header Verification (`curl -I`):**
  - `curl -I <preview-url>/` returns `200 OK` with `Content-Security-Policy` containing `frame-ancestors 'self';`.
  - `curl -I <preview-url>/autonomy-lab/` (and the other 6 showcase routes) returns `frame-ancestors 'self' https://sites.google.com https://*.google.com;` when `--allow-sites-embed` was passed.
  - `curl -I <preview-url>/buy/` returns `frame-ancestors 'self';` (no `sites.google.com`) and zero `Access-Control-Allow-Origin: *` headers.
  - `curl -I <preview-url>/values/` returns `frame-ancestors 'self';`.
  - Internal paths (`<preview-url>/tests/`, `<preview-url>/reseal.py`, `<preview-url>/.git/HEAD`, `<preview-url>/SHA256SUMS.site`) return `404`.

**Hardened Option A Security Overrides vs. Raw Antigravity Handoff Prompt:**
When following generic Antigravity browser QA prompts (such as the raw `antigravity_google_migration_prompt.md` handoff), this kit intentionally enforces stricter Option A overrides:
- **Zero wildcard CORS:** We NEVER emit `Access-Control-Allow-Origin: *` on `.stl`, `.scad`, `.dxf`, `.glb`, `.gltf`, `.zip`, `.p`, `.pbin`, or `.p8`.
- **Unframed commercial route:** `/buy/**` (and `**` / `/values/**`) ALWAYS stays locked to `frame-ancestors 'self';`.
- **Scoped showcase allowlist:** ONLY the 7 interactive showcase routes (`/autonomy-lab/**`, `/tomography-arena/**`, `/poetic-resonance/**`, `/gam1-biomechanics/**`, `/edge-stack/**`, `/slides/**`, `/zoe/**`) allow `https://sites.google.com https://*.google.com` framing when `--allow-sites-embed` is passed.

### 4.5 Production Deploy, Live `*.web.app` Spot-Check, and GitHub Actions Activation
Once the preview channel passes `/browser` and `curl -I` checks, run the production deploy to Firebase Hosting:

```bash
/path/to/zoe_google_hosting_kit/scripts/prepare_google_hosting.sh \
  --target-dir . \
  --project nuclide-research-web \
  --domain nuclide-research.com \
  --allow-sites-embed \
  --deploy
```

Equivalent direct CLI command executed by `--deploy`:

```bash
npx --yes firebase-tools deploy --only hosting --project nuclide-research-web
```

Run a final `/browser` spot-check on `https://<project-id>.web.app/` (including `/`, `/buy/`, and representative showcase routes at `1440x900` and `390x844`) to confirm the live edge release matches the verified preview channel.

To activate `.github/workflows/google-firebase-deploy.yml` (copied from `templates/google-firebase-deploy.yml`):
1. Generate a Firebase Hosting CI service account JSON via `npx --yes firebase-tools init hosting:github` or Google Cloud IAM (`Firebase Hosting Admin` role).
2. In the GitHub repository -> `Settings` -> `Secrets and variables` -> `Actions`:
   - Add repository **Secret** `FIREBASE_SERVICE_ACCOUNT` containing the service account JSON.
   - Add repository **Variable** `ENABLE_FIREBASE_DEPLOY` set to `true` only when ready for automated deploys on push to `main`.
3. Leave `ENABLE_FIREBASE_DEPLOY` unset (`false`) until `FIREBASE_SERVICE_ACCOUNT` is configured; the workflow `if:` guard prevents failed Actions runs on normal pushes while still allowing manual `workflow_dispatch`.

### 4.6 Dual-Gate GitHub Pages Cutover (Only After DNS Verification)
Only after Squarespace DNS (`dig` / `curl -I`), Firebase TLS provisioning, and preview/live checks are verified, archive and remove `CNAME` and `.nojekyll` using **both** required safety flags (and remove the custom domain under GitHub `Settings -> Pages -> Custom domain -> Remove`):

```bash
/path/to/zoe_google_hosting_kit/scripts/prepare_google_hosting.sh \
  --target-dir . \
  --project nuclide-research-web \
  --domain nuclide-research.com \
  --cutover-remove-gh-pages \
  --confirm-dns-verified
```

Passing `--cutover-remove-gh-pages` alone or `--confirm-dns-verified` alone exits with code `2` and leaves `CNAME` and `.nojekyll` untouched.

### 4.7 Instant Rollback Plan
1. **Firebase Hosting Content Rollback (Seconds):**
   - List recent releases in Firebase Console (`Hosting` -> `Release history`) or via CLI:
     ```bash
     npx --yes firebase-tools hosting:releases:list --project nuclide-research-web
     ```
   - Clone the last known good release back to `live`:
     ```bash
     npx --yes firebase-tools hosting:clone nuclide-research-web:live@<previous-version-id> nuclide-research-web:live
     ```
2. **GitHub Pages Dual-Host / Cutover Rollback:**
   - If `CNAME` or `.nojekyll` were archived during cutover, restore them immediately from `.migration_backup/<timestamp>/`:
     ```bash
     ls -la .migration_backup/
     cp -p .migration_backup/<timestamp>/CNAME ./CNAME
     cp -p .migration_backup/<timestamp>/.nojekyll ./.nojekyll
     git add CNAME .nojekyll && git commit -m "Restore GitHub Pages CNAME and .nojekyll" && git push origin main
     ```
   - Revert the Squarespace DNS `A` / `CNAME` records to GitHub Pages (`185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`) while keeping `MX`, `SPF`, `DKIM`, `DMARC`, and `portal` `CNAME` (`ghs.googlehosted.com`) untouched.

---

## 5. CSP (`connect-src 'none'`) and `SHA256SUMS.site` Operational Trade-off Note

By contract, `templates/firebase.json` and `scripts/prepare_google_hosting.sh` enforce:
- `default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'self';` (with `frame-ancestors 'self' https://sites.google.com https://*.google.com;` only on the 7 showcase routes when `--allow-sites-embed` is passed), and
- `"SHA256SUMS.site"` inside `"hosting.ignore"`.

**Measured Operational Trade-off on `nuclide-research.com`:**
- Keeping `connect-src 'none'` and ignoring `SHA256SUMS.site` eliminates browser-initiated network connections (`fetch`, `XHR`, `WebSocket`, beacons) and prevents exposing internal manifest checksum listings on the public CDN.
- Because `connect-src 'none'` blocks same-origin `fetch()` calls and `SHA256SUMS.site` is ignored (returning `404`), client-side runtime fetches on `nuclide-research.com` are intentionally blocked for:
  - `/buy/` fetching `../integrity.json` and `../SHA256SUMS.site`,
  - global search fetching `search-index.json`,
  - root data hydration fetching `sisters-data.json` / `../sisters-data.json` (which falls back cleanly to embedded `FALLBACK_DATA` in `app.js`),
  - `/slides/` fetching `./slides-manifest.json`, and
  - sub-route labs fetching `./data.json`.

**Explicit Operator Opt-In for Full `playwright_audit.py` Fetch Parity:**
If full client-side `fetch()` parity for `playwright_audit.py` (live `integrity.json`, `search-index.json`, `sisters-data.json`, `slides-manifest.json`, `data.json`, and `SHA256SUMS.site` verification) is explicitly approved by the operator:
1. Update `connect-src 'none'` to `connect-src 'self'` in the deployed `firebase.json` CSP strings (keeping all other directives, `frame-ancestors`, and `/buy/**` protections unchanged).
2. Remove `"SHA256SUMS.site"` from `"hosting.ignore"` in `firebase.json` if browser verification requires fetching `SHA256SUMS.site` directly.

Do not weaken `connect-src 'none'` or expose `SHA256SUMS.site` without explicit operator approval.

---

## 6. Option A Commercial IP Boundary Reminders

- **Never link private repositories publicly:** Never add links or references to `zoe-monorepo`, internal hardware/CAD repositories, or internal firmware repositories from `nuclide-research.com`, `portal.nuclide-research.com`, or Firebase templates.
- **Keep commercial CAD, SDK, and firmware artifacts private behind `/buy/`:** Never re-introduce wildcard file-extension blocks (`.stl`, `.dxf`, `.scad`, `.glb`, `.gltf`, `.zip`, `.p`, `.pbin`, `.p8`) or `Access-Control-Allow-Origin: *` in `firebase.json`.
- **Keep `/buy/` unframed:** `/buy/**` must always enforce `frame-ancestors 'self';` even when `--allow-sites-embed` is active for the 7 showcase routes.
- **Keep Google Drive and Slides embeds explicitly curated:** Every document or deck embedded on `portal.nuclide-research.com` must be reviewed for public advisory scope before linking.

---

## 7. Constitutional Invariants and Release Hygiene

All deployments, documentation, and portal embeds under this runbook operate strictly as non-clinical computational research surfaces and preserve these exact invariants:

- `advisory_only=True`
- `clinical_action_authorized=False`
- `cure_claim=False`
- `wet_lab_validation_required=True`
- `sentience_claimed=False`
- `zoe_clone_claimed=False`
- `l5_agi_qualified=False`
