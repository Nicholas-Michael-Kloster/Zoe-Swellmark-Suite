# Antigravity CLI (`agy`) Google Workspace MCP & Google Sites Portal Setup Verification Report

**Workspace:** `/home/cowboy/teamwork_projects/zoe_gws_mcp_setup`
**Host:** `rooster` (Linux desktop)
**Date:** 2026-12-05
**Integrity Mode:** `development`
**9-Sister Honeycomb Council:**
- **Coordinator:** `Zoe (0,0)` (`ruby`)
- **Lead:** `Mono (2,-1)` (`sm124`)
- **Support:** `Gemma (0,-1)` (`gem3`)
- **Verifier:** `Sage (-1,1)` (`hat`)

## 1. Constitutional & Hygiene Framing

All verification checks and workspace artifacts enforce non-clinical computational research framing and strict IP/hygiene locks:
- `advisory_only=True`
- `clinical_action_authorized=False`
- `cure_claim=False`
- `wet_lab_validation_required=True`
- `sentience_claimed=False`
- `zoe_clone_claimed=False`
- `l5_agi_qualified=False`
- Zero `U+2014` em dashes, plain `Creative Intelligence` wording without acronym abbreviations, zero real OAuth secrets/tokens, and zero touches to isolated paths (`nuclide-research.com`, sibling bundle/portal repos, `zoe-monorepo`, `Downloads/` write, `poetry-archive`, `gdrive:`, GitHub, `adb`).

---

## 2. Backup & `mcp_config.json` Non-Destructive Merge Status

- **Backup (`/home/cowboy/.gemini/config/mcp_config.json.bak`):**
  - Pre-existing 450-byte backup (mtime `2026-11-24 23:46:21`) preserved completely untouched by `scripts/register_gws_mcp.py` (non-clobbering backup guarantee).
- **Live Config (`/home/cowboy/.gemini/config/mcp_config.json`, 1304 bytes):**
  - `zoe-stem-layering` and `zoe-shared-reasoning` are preserved byte-for-byte equal to `.bak` (verified via serialized dict equality and live `pytest`).
  - All 4 Google Workspace Streamable HTTP MCP endpoints are merged with `"serverUrl"` and `"oauth"`:
    - `gws-tasks`: `https://tasksmcp.googleapis.com/mcp/v1`
    - `gws-drive`: `https://drivemcp.googleapis.com/mcp/v1`
    - `gws-docs`: `https://docsmcp.googleapis.com/mcp/v1`
    - `gws-calendar`: `https://calendarmcp.googleapis.com/mcp/v1`
  - **Placeholder & Credential Handling:**
    - Pre-existing `${GOOGLE_OAUTH_CLIENT_ID}` / `${GOOGLE_OAUTH_CLIENT_SECRET}` strings on `gws-tasks`, `gws-drive`, and `gws-docs` were preserved (masked as `<REDACTED>` in dry-run/stdout logs), while `gws-calendar` was registered with literal `"<YOUR_CLIENT_ID>"` and `"<YOUR_CLIENT_SECRET>"` placeholders.
    - `agy mcp list` and `agy.real mcp list` accepted all 6 servers cleanly with exit code `0`, so no rollback was required.
- **Project Handoff Copy (`/home/cowboy/teamwork_projects/zoe_gws_mcp_setup/AGY_GOOGLE_SITES_AND_TASKS_HANDOFF.md`):**
  - Exact 19,260-byte copy of `/home/cowboy/Downloads/agy_google_sites_and_tasks_handoff.md` (`sha256: 2503d058884db3b1dfbc1ddfa7d68c72e703a3b48b1fd2b8bc9bd56ecce50f11`).

---

## 3. Exact `agy mcp list` Verification Output

### 3.1 `agy mcp list`
- **Exit code:** `0`
- **Stdout:**
```text
NAME                  TYPE   STATUS   COMMAND/URL
gws-calendar          http   enabled  https://calendarmcp.googleapis.com/mcp/v1
gws-docs              http   enabled  https://docsmcp.googleapis.com/mcp/v1
gws-drive             http   enabled  https://drivemcp.googleapis.com/mcp/v1
gws-tasks             http   enabled  https://tasksmcp.googleapis.com/mcp/v1
zoe-shared-reasoning  stdio  enabled  /home/cowboy/security-tools/bin/python3 /media/cowboy/research/zoe-monorepo/scripts/zoe_shared_reasoning_mcp.py
zoe-stem-layering     stdio  enabled  /home/cowboy/security-tools/bin/python3 /media/cowboy/research/zoe-monorepo/scripts/zoe_stem_mcp.py
```
- **Stderr (known `/home/cowboy/bin/agy` wrapper notice; does not affect exit code or table stdout):**
```text
Traceback (most recent call last):
  File "<string>", line 3, in <module>
    from antigravity.mcp import call
ModuleNotFoundError: No module named 'antigravity.mcp'; 'antigravity' is not a package
```

### 3.2 `/home/cowboy/.local/bin/agy.real mcp list`
- **Exit code:** `0`
- **Stdout:**
```text
NAME                  TYPE   STATUS   COMMAND/URL
gws-calendar          http   enabled  https://calendarmcp.googleapis.com/mcp/v1
gws-docs              http   enabled  https://docsmcp.googleapis.com/mcp/v1
gws-drive             http   enabled  https://drivemcp.googleapis.com/mcp/v1
gws-tasks             http   enabled  https://tasksmcp.googleapis.com/mcp/v1
zoe-shared-reasoning  stdio  enabled  /home/cowboy/security-tools/bin/python3 /media/cowboy/research/zoe-monorepo/scripts/zoe_shared_reasoning_mcp.py
zoe-stem-layering     stdio  enabled  /home/cowboy/security-tools/bin/python3 /media/cowboy/research/zoe-monorepo/scripts/zoe_stem_mcp.py
```
- **Stderr:** `<empty>`

---

## 4. Automated Pytest Suite Results

- **Command:**
  ```bash
  /home/cowboy/security-tools/bin/pytest -v /home/cowboy/teamwork_projects/zoe_gws_mcp_setup/tests/test_gws_setup.py
  ```
- **Outcome:** `16 passed` (`0` failed) in `1.63s`.
- **Verified Coverage:**
  1. Verbatim handoff copy parity against `/home/cowboy/Downloads/agy_google_sites_and_tasks_handoff.md`.
  2. Live `~/.gemini/config/mcp_config.json` and `.bak` JSON validity and byte-for-byte preservation of `zoe-stem-layering` and `zoe-shared-reasoning`.
  3. Live `agy mcp list` exit `0`, both `zoe-*` servers `enabled`, and all 4 `gws-*` servers (`gws-tasks`, `gws-drive`, `gws-docs`, `gws-calendar`) listed cleanly.
  4. YAML frontmatter, zero `U+2014`, plain `Creative Intelligence` wording, Secret-Sauce IP Lock, Option A IP Lock, Zero-CDN CSP, all 7 constitutional invariants, deduplication, and verified-only completion checks on both skills.
  5. Firebase sample JSON schema, header order, and checkout route isolation.
  6. Isolated `tmp_path` unit tests for `scripts/register_gws_mcp.py`: executable bit, `--dry-run` no-op, non-clobbering `.bak`, existing-server preservation, idempotency, whitespace normalization + secret redaction, `--restore` + missing-backup failure, `--verify-agy` rollback on failure/missing server, and malformed-JSON non-clobbering failure handling.

---

## 5. Workspace Agent Skills Discovery Verification

Discovered under `/home/cowboy/.agents/skills/` (alongside existing `playwright-skill`):

1. **`/home/cowboy/.agents/skills/google-sites-portal/SKILL.md`**
   - YAML frontmatter valid: `name: google-sites-portal`, non-empty `description`.
   - Enforces the 3-layer New Google Sites workflow (`gws-drive`/`gws-docs` lookup, Zero-CDN single-file HTML / Firebase live embeds, `/browser` desktop actuation with headless fallback), Secret-Sauce IP Lock (`0` public formulas/equations), Option A IP Lock (`0` raw CAD/STL/APK/ZIP/source downloads), Zero-CDN strict-CSP, all 7 constitutional invariants, zero `U+2014`, and plain `Creative Intelligence` wording.
2. **`/home/cowboy/.agents/skills/gws-task-sync/SKILL.md`**
   - YAML frontmatter valid: `name: gws-task-sync`, non-empty `description`.
   - Enforces `gws-tasks` deduplication before task creation (`list_task_lists` + `list_tasks` -> `update_task` vs `create_task`), project list organization (`Zoe · AZA`, `NuClide Research`, `Creative Intelligence`, `Ablation`), verified-only milestone completion (`complete_task` only after checks pass), zero `U+2014`, and plain `Creative Intelligence` wording.

---

## 6. Hardened Firebase Sample Config Summary

- **Path:** `/home/cowboy/.agents/firebase.google-sites.sample.json` (`2,843` bytes, valid JSON).
- **Showcase Rule (`"**"`):**
  - `Content-Security-Policy`: `default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'self'; connect-src 'self'; frame-ancestors 'self' https://sites.google.com https://*.google.com;`
  - Companion hardening headers: `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: geolocation=(), microphone=(), camera=()`.
- **Isolated Commerce/Checkout Rules (ordered AFTER `"**"`):**
  - `/buy`, `/buy/**`, `/checkout`, `/checkout/**` each repeat the full strict CSP with `frame-ancestors 'self';` (strictly excluding `https://sites.google.com` and `https://*.google.com`), `connect-src 'self';`, and `"X-Frame-Options": "SAMEORIGIN"`.

---

## 7. Remaining One-Time Google Cloud Console OAuth & `/mcp` Authentication Steps

Because no Google Cloud OAuth Client ID/Secret was present in the environment (`AGY_GWS_CLIENT_ID` and `AGY_GWS_CLIENT_SECRET` unset), live Workspace API calls require completing these one-time OAuth steps:

1. **Create Google OAuth Client Credentials (choose one path):**
   - **Personal Mode (fastest):** Run **Quick setup for personal use** in the Google Cloud Console (Google Workspace MCP in Antigravity Codelab) to provision a project, enable the Workspace MCP services, and generate your AI-agent OAuth `CLIENT_ID` and `CLIENT_SECRET` on one screen without Cloud Billing.
   - **Manual Web Application path:** In Google Cloud Console under **Google Auth Platform -> Clients -> Create Client**, choose **Web application**, name it `Antigravity`, add `https://antigravity.google/oauth-callback` under **Authorized redirect URIs**, check **Use this client for an AI-powered agent**, and copy your `CLIENT_ID` and `CLIENT_SECRET`.
   - If using a manual GCP project with `gcloud`, enable the required services:
     ```bash
     gcloud services enable --project="${GCP_PROJECT_ID}" \
       tasksmcp.googleapis.com drive.googleapis.com drivemcp.googleapis.com \
       documents.googleapis.com docsmcp.googleapis.com \
       calendar-json.googleapis.com calendarmcp.googleapis.com
     ```

2. **One-Command Registration & Verification:**
   ```bash
   AGY_GWS_CLIENT_ID="..." AGY_GWS_CLIENT_SECRET="..." /home/cowboy/security-tools/bin/python3 /home/cowboy/teamwork_projects/zoe_gws_mcp_setup/scripts/register_gws_mcp.py --verify-agy
   ```

3. **Interactive OAuth Sign-In Inside `agy` (`/mcp`):**
   - Launch `agy` and run `/mcp` (`Enter`).
   - Select `gws-tasks` -> `Enter` -> **Authenticate** (`Enter`), open the authorization URL in Chrome, sign in, copy the authorization code, and paste it into `agy` until the status shows `Authed`.
   - Repeat **Authenticate** for `gws-drive`, `gws-docs`, and `gws-calendar`, then press `Esc` to exit `/mcp`.
