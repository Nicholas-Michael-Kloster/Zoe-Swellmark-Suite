# Handoff Instructions for Antigravity CLI (`agy`): Google Tasks & Google Sites Integration

## Operator Quick-Start (How to Hand This to `agy`)

1. **Save or copy this file** into your project root (on Desktop or inside `/home/droid/aza-terminal` on your Pixel 7 Android 16 Debian 13 `aarch64` VM per [HANDOFF_TO_DESKTOP_AGY.md](https://drive.google.com/file/d/1VeewDCY_dq1q2wzpBwV59JfBfoYMrRyv/view?usp=drivesdk)) as `AGY_GOOGLE_SITES_AND_TASKS_HANDOFF.md`.
2. **Prepare your Google OAuth Client credentials once** via [Google Workspace MCP in Antigravity Codelab](https://codelabs.developers.google.com/google-workspace-mcp-antigravity):
   - **Fastest path (Personal Mode):** Run **Quick setup for personal use** in the Google Cloud Console to provision a project, enable the GA Workspace MCP services, and generate an AI-agent OAuth client on one screen with no Cloud Billing account required.
   - **Manual path:** In Google Cloud Console under **Google Auth Platform -> Clients -> Create Client**, choose **Web application**, name it `Antigravity`, add `https://antigravity.google/oauth-callback` under **Authorized redirect URIs**, check **Use this client for an AI-powered agent**, and copy your `Client ID` and `Client Secret`.
3. **Hand off to `agy`:** Run `agy` in your workspace and enter:
   `Read and execute AGY_GOOGLE_SITES_AND_TASKS_HANDOFF.md step by step, pausing only when you need my OAuth Client ID/Secret or my interactive /mcp authentication code.`

## Direct Execution Specification for Antigravity CLI (`agy`)

You are configuring this environment so `agy` has native **Google Tasks** read/write capabilities, **Google Drive & Google Docs** Workspace access, and end-to-end **Google Sites** portal generation, live synchronization, and publishing workflows across both Desktop and the Android 16 Debian 13 (`aarch64`) Linux Terminal VM (`/home/droid`).

### 1. Architectural Ground Truth & Non-Negotiable Guardrails

1. **Google Tasks & Workspace MCP Native Endpoints:** Configure Google's official Streamable HTTP MCP endpoints (`tasksmcp.googleapis.com`, `drivemcp.googleapis.com`, `docsmcp.googleapis.com`, and `calendarmcp.googleapis.com`) rather than unverified third-party wrappers ([Google Workspace MCP in Antigravity Codelab](https://codelabs.developers.google.com/google-workspace-mcp-antigravity), [Antigravity MCP Documentation](https://antigravity.google/docs/mcp/)). Note that `tasksmcp.googleapis.com` does not require enabling a separate standard Google Tasks product API.
2. **New Google Sites Architectural Reality:** Google's deprecated GData Sites Data API applies only to Classic Sites; New Google Sites exposes no public REST page-mutation API or hosted Sites MCP endpoint ([Google Sites Classic API Overview](https://developers.google.com/workspace/sites/docs/developers_guide), [Google Sites API Directory Profile](https://apis.io/providers/google-sites/)). New Google Sites files live in Google Drive as `application/vnd.google-apps.site` items ([Google Workspace Admin Community Thread on New Sites API](https://support.google.com/a/thread/309089920/need-an-api-for-new-sites?hl=en)). Implement Google Sites support through three coordinated layers:
   - **Layer A — Drive Metadata & Asset Sync (`gws-drive`):** Discover existing Google Sites items, manage Drive sharing permissions, and upload/read source documents via `https://drivemcp.googleapis.com/mcp/v1`.
   - **Layer B — Zero-CDN Single-File HTML Portals & Firebase Live Embeds (`google-sites-portal` skill):** Build self-contained HTML portals for Google Sites **Embed Code** blocks, or deploy static/Astro builds to [Google Firebase Hosting](https://www.google.com/search?q=https%3A%2F%2Fwww.google.com%2Furl%3Fsa%3DE%26source%3Dgmail%26q%3Dhttps%3A%2F%2Ffirebase.google.com%2Fdocs%2Fhosting%2Fquickstart) with `Content-Security-Policy: frame-ancestors 'self' https://sites.google.com https://*.google.com;` so any Google Sites **Full-page embed** updates automatically on every CLI deploy ([Antigravity Google Migration Prompt.md](https://drive.google.com/file/d/1ot-LnAoxTJQHqBPo9ztZC56-w5IxQ210/view?usp=drivesdk), [Google Sites Embed Help](https://support.google.com/sites/answer/90569?hl=en)).
   - **Layer C — Direct `sites.google.com` UI Automation (`/browser` on Desktop):** When running on Desktop with Chrome available, delegate visual `sites.google.com` actions (inserting embeds, creating pages, clicking **Publish**) to `agy`'s `/browser` subagent ([Antigravity CLI Reference](https://antigravity.google/docs/cli/reference/), [Antigravity Browser Docs](https://www.google.com/search?q=https%3A%2F%2Fwww.google.com%2Furl%3Fsa%3DE%26source%3Dgmail%26q%3Dhttps%3A%2F%2Fantigravity.google%2Fdocs%2Fide%2Fbrowser%2F)).
3. **Non-Destructive Config Edits:** Never overwrite existing `mcpServers` entries in `~/.gemini/config/mcp_config.json` or `.agents/mcp_config.json`. Parse existing JSON first, back it up to `mcp_config.json.bak`, and merge new server keys cleanly.
4. **MCP Tool Naming Regex:** If adding any custom local `stdio` MCP script, ensure every tool name matches `^[a-zA-Z0-9_-]{1,64}$` (use hyphens or underscores, never dots like `sites.deploy`) ([Integrating Google Antigravity Workspace Extension Guide](https://medium.com/google-cloud/integrating-google-antigravity-unlocking-the-google-workspace-extension-for-gemini-cli-fd646d5db2a3)).
5. **Pixel 7 Debian `aarch64` VM Safety (`/home/droid`):** When running inside `/home/droid` ([HANDOFF_TO_DESKTOP_AGY.md](https://drive.google.com/file/d/1VeewDCY_dq1q2wzpBwV59JfBfoYMrRyv/view?usp=drivesdk)):
   - Never invoke `su -s /bin/bash droid` (which leaks PAM `sleep 1d` processes); use `/usr/bin/setpriv --reuid=droid --regid=users --init-groups` if privilege changes are ever needed.
   - Keep zero external CDN `<script>` or `<link>` dependencies at page load in generated Google Sites HTML artifacts so portals work offline and inside sandboxed iframes.
   - Do not install heavy global daemons; keep `VmRSS <= 45 MiB` and `/var/cache/apt <= 5 MiB`.

### Phase 1 — Environment Inspection & Cloud Service Enablement

1. Detect the current host environment and installed tooling:

```bash
uname -a
pwd
which agy gcloud npx gwscli firebase || true
```

2. Check whether `AGY_GWS_CLIENT_ID` and `AGY_GWS_CLIENT_SECRET` are already set in the environment or already present inside `~/.gemini/config/mcp_config.json`. If missing, ask the user once for:
   - `CLIENT_ID` and `CLIENT_SECRET` (from Google Cloud Console -> Google Auth Platform -> Clients, configured with redirect URI `https://antigravity.google/oauth-callback`), and
   - Optional `GCP_PROJECT_ID` if they did not use Personal Mode quick setup and want `gcloud` to enable the APIs automatically.
3. If `gcloud` is installed, authenticated, and a `GCP_PROJECT_ID` was provided, enable the required Workspace APIs and MCP endpoints ([Google Workspace MCP in Antigravity Codelab](https://codelabs.developers.google.com/google-workspace-mcp-antigravity), [Google Workspace CLI Guide](https://developers.google.com/workspace/guides/workspace-cli)):

```bash
gcloud services enable --project="${GCP_PROJECT_ID}" \
  tasksmcp.googleapis.com \
  drive.googleapis.com \
  drivemcp.googleapis.com \
  documents.googleapis.com \
  docsmcp.googleapis.com \
  calendar-json.googleapis.com \
  calendarmcp.googleapis.com
```

### Phase 2 — Non-Destructive `mcp_config.json` Registration & OAuth Gate

1. Ensure `~/.gemini/config` exists (`mkdir -p ~/.gemini/config`) and run a safe Python 3 stdlib merge so existing MCP servers are preserved while adding `gws-tasks`, `gws-drive`, `gws-docs`, and `gws-calendar` ([Antigravity MCP Documentation](https://antigravity.google/docs/mcp/), [Google Workspace MCP in Antigravity Codelab](https://codelabs.developers.google.com/google-workspace-mcp-antigravity)):

```bash
python3 - << 'EOF'
import json, os, shutil
from pathlib import Path

cfg_path = Path.home() / ".gemini" / "config" / "mcp_config.json"
cfg_path.parent.mkdir(parents=True, exist_ok=True)

if cfg_path.exists():
    shutil.copy2(cfg_path, cfg_path.with_suffix(".json.bak"))
    data = json.loads(cfg_path.read_text(encoding="utf-8") or "{}")
else:
    data = {}

client_id = os.environ.get("AGY_GWS_CLIENT_ID", "<YOUR_CLIENT_ID>")
client_secret = os.environ.get("AGY_GWS_CLIENT_SECRET", "<YOUR_CLIENT_SECRET>")

servers = data.setdefault("mcpServers", {})
endpoints = {
    "gws-tasks": "https://tasksmcp.googleapis.com/mcp/v1",
    "gws-drive": "https://drivemcp.googleapis.com/mcp/v1",
    "gws-docs": "https://docsmcp.googleapis.com/mcp/v1",
    "gws-calendar": "https://calendarmcp.googleapis.com/mcp/v1",
}

for name, url in endpoints.items():
    existing_oauth = servers.get(name, {}).get("oauth", {})
    cid = existing_oauth.get("clientId") if existing_oauth.get("clientId") not in (None, "", "<YOUR_CLIENT_ID>") else client_id
    csec = existing_oauth.get("clientSecret") if existing_oauth.get("clientSecret") not in (None, "", "<YOUR_CLIENT_SECRET>") else client_secret
    servers[name] = {
        "serverUrl": url,
        "oauth": {
            "clientId": cid,
            "clientSecret": csec,
        },
    }

cfg_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
print(f"Updated {cfg_path} with keys: {', '.join(endpoints.keys())}")
EOF
```

2. Verify CLI visibility from the shell ([Antigravity MCP Documentation](https://antigravity.google/docs/mcp/)):

```bash
agy mcp list
```

3. **Pause for Interactive OAuth Sign-In (`/mcp`):** Prompt the user to complete the one-time OAuth token exchange inside `agy` (tokens are stored per surface across CLI, IDE, and Antigravity 2.0) ([Google Workspace MCP in Antigravity Codelab](https://codelabs.developers.google.com/google-workspace-mcp-antigravity)):
   - Type `/mcp` and press `Enter`.
   - Use `Up`/`Down` arrows to select `gws-tasks`, press `Enter`, use `Left`/`Right` arrows to select **Authenticate**, and press `Enter`.
   - Open the displayed authorization URL in any browser (works remotely for `/home/droid` PTY sessions), sign in, click **Copy to Clipboard**, paste the authorization code back into `agy`, and press `Enter` until the badge reads `Authed`.
   - Repeat for `gws-drive` (and `gws-docs` / `gws-calendar` if desired), then press `Esc` to exit `/mcp`.
4. **Optional Shell-Level Companion (`gwscli`):** If `gwscli` is installed on Linux (`x86_64` or `ARM64` / `aarch64`) and the user wants bash-level Workspace execution alongside MCP, run `gwscli auth login tasks drive` ([Google Workspace CLI Guide](https://developers.google.com/workspace/guides/workspace-cli)).

### Phase 3 — Scaffold Workspace Agent Skills (`.agents/skills/`)

Create two workspace skills following Antigravity's `.agents/skills/<skill-name>/SKILL.md` progressive disclosure format so `agy` automatically loads them whenever Google Sites or Google Tasks work is requested ([Spec-Driven Development with Antigravity CLI](https://codelabs.developers.google.com/sdd-agy-cli?hl=en), [Antigravity Plugin Marketplace](https://antigravity.google/blog/plugin-marketplace-in-antigravity/)).

1. Create `.agents/skills/google-sites-portal/SKILL.md`:

````markdown
---
name: google-sites-portal
description: Build, validate, sync, and publish Google Sites portals from Antigravity CLI using zero-CDN single-file HTML embeds, Google Drive MCP (gws-drive), Firebase Hosting frame-ancestors live sync, and /browser actuation.
---
# Google Sites Portal Workflow (`agy`)

New Google Sites has no public REST write API for page blocks. Follow these rules whenever asked to create, update, or publish a Google Site (such as NuClide Research, Creative Intelligence / Zoe, or Ablation):

## 1. Gather Context via `gws-drive` & `gws-docs`
- Search Google Drive via `gws-drive` for source docs, specs, and existing Google Sites items (`mimeType = 'application/vnd.google-apps.site'`).
- Read full source documents before drafting portal sections so every metric, equation, and citation is grounded.

## 2. Build Self-Contained Embed-Ready HTML (Zero External CDNs)
- Produce a single, valid `<!DOCTYPE html>` file with inline `<style>`, inline `<script>`, and inline `<svg>` diagrams.
- Include zero external CDN `<script>` or `<link>` tags at page load so the page renders cleanly inside Google Sites sandboxed `Embed -> Embed code` iframes and offline on `Zoe · AZA`.
- Verify responsive layout at both mobile (`390x844`) and desktop (`1440x900`) viewports with zero horizontal overflow and zero uncaught JS console errors.

## 3. Publish via the Best Available Route
- **Route A — Live Auto-Sync via Firebase Hosting (Preferred for Continuous CLI Updates):**
  Ensure `firebase.json` serves HTML routes with:
  `Content-Security-Policy: frame-ancestors 'self' https://sites.google.com https://*.google.com;`
  Deploy via `npx firebase-tools deploy --only hosting` (preview channel first via `hosting:channel:deploy preview` for major changes). Any Google Sites **Full page embed** pointing to that route updates immediately without touching the browser.
- **Route B — Drive Asset & Backup Sync (`gws-drive`):**
  Upload or update the generated `.html` artifact and companion docs in Google Drive via `gws-drive` so they remain accessible across Desktop and Pixel 7 `/home/droid`.
- **Route C — Direct `sites.google.com` Editor Automation (Desktop Only):**
  When running on Desktop with Chrome browser actuation enabled and the user asks to place or publish the embed directly on `sites.google.com`, delegate to `/browser`: open the target Google Site editor, choose `Insert -> Embed -> Embed code` (or `Pages -> + -> Full page embed`), paste the verified HTML or Firebase URL, preview desktop/mobile widths, and click **Publish**.
````

2. Create `.agents/skills/gws-task-sync/SKILL.md`:

````markdown
---
name: gws-task-sync
description: Synchronize Antigravity CLI engineering plans, /agents background subagent milestones, and project roadmaps directly with Google Tasks via the gws-tasks MCP server.
---
# Google Tasks Synchronization Workflow (`agy`)

Use the `gws-tasks` MCP server (`https://tasksmcp.googleapis.com/mcp/v1`) whenever the user asks to check to-dos, track project milestones, turn a spec or audit into tasks, or close completed work:

1. **Deduplicate Before Creating:** Always list existing task lists and active tasks in the target Google Tasks list first so you update existing items instead of creating duplicates.
2. **Project List Organization:** Group tasks cleanly under dedicated project lists when requested (for example, `Zoe · AZA`, `NuClide Research`, or `Ablation`) with concise action titles and concrete verification commands or Drive links in the task notes field.
3. **Milestone Sync:** When completing a verified engineering milestone (tests passing, APK signed, or Firebase/Google Sites deploy verified), mark the corresponding Google Task complete via `gws-tasks` only after verification succeeds.
````

### Phase 4 — Configure Firebase `frame-ancestors` Helper for Live Google Sites Embeds

1. If the current workspace contains a `firebase.json` file (as in the `nuclide-research.com` setup from [Antigravity Google Migration Prompt.md](https://drive.google.com/file/d/1ot-LnAoxTJQHqBPo9ztZC56-w5IxQ210/view?usp=drivesdk)), inspect `hosting.headers` and ensure HTML routes allow framing by Google Sites (`frame-ancestors 'self' https://sites.google.com https://*.google.com;`) without breaking existing `cleanUrls` or `trailingSlash` settings.
2. If no `firebase.json` exists yet and the workspace holds standalone Google Sites HTML portals, write a reference `firebase.google-sites.sample.json` in `.agents/` so future `npx firebase-tools deploy --only hosting` pushes are pre-configured for Google Sites Full-Page Embeds ([Firebase Hosting Quickstart](https://www.google.com/search?q=https%3A%2F%2Fwww.google.com%2Furl%3Fsa%3DE%26source%3Dgmail%26q%3Dhttps%3A%2F%2Ffirebase.google.com%2Fdocs%2Fhosting%2Fquickstart), [Google Sites Embed Help](https://support.google.com/sites/answer/90569?hl=en)):

```json
{
  "hosting": {
    "public": "dist",
    "cleanUrls": true,
    "headers": [
      {
        "source": "**",
        "headers": [
          {
            "key": "Content-Security-Policy",
            "value": "frame-ancestors 'self' https://sites.google.com https://*.google.com;"
          }
        ]
      }
    ]
  }
}
```

### Phase 5 — End-to-End Verification & Sign-Off Report

Run these non-destructive verification checks and print a compact status table before finishing:

1. **MCP Config & CLI Check:** Confirm `~/.gemini/config/mcp_config.json` parses as valid JSON and `agy mcp list` shows `gws-tasks`, `gws-drive`, `gws-docs`, and `gws-calendar`.
2. **Google Tasks Read/Write Check (`gws-tasks`):** List the user's Google Task lists and create (or offer to create) one test task titled `Verify agy Google Tasks + Sites pipeline` so live OAuth scopes (`tasks` and `tasks.readonly`) are confirmed.
3. **Google Drive & Sites Metadata Check (`gws-drive`):** Query Drive for `mimeType = 'application/vnd.google-apps.site'` or recent project docs to confirm `drive.readonly` / `drive.file` access.
4. **Skills Discovery Check:** Confirm `.agents/skills/google-sites-portal/SKILL.md` and `.agents/skills/gws-task-sync/SKILL.md` exist with valid YAML frontmatter (`name` and `description`).

## Reference Matrix: Official Workspace MCP Endpoints & OAuth Scopes

All endpoints below come from the [Google Workspace MCP in Antigravity Codelab](https://codelabs.developers.google.com/google-workspace-mcp-antigravity) and use OAuth Redirect URI `https://antigravity.google/oauth-callback`:

| Server Key | Official `serverUrl` | Required OAuth 2.0 Scopes | Primary Role in `agy` |
| :--- | :--- | :--- | :--- |
| `gws-tasks` | `https://tasksmcp.googleapis.com/mcp/v1` | `https://www.googleapis.com/auth/tasks.readonly`, `https://www.googleapis.com/auth/tasks` | Read, create, organize, and complete Google Tasks from `agy` |
| `gws-drive` | `https://drivemcp.googleapis.com/mcp/v1` | `https://www.googleapis.com/auth/drive.readonly`, `https://www.googleapis.com/auth/drive.file` | Discover Google Sites files (`application/vnd.google-apps.site`), read research docs, upload HTML portals |
| `gws-docs` | `https://docsmcp.googleapis.com/mcp/v1` | `https://www.googleapis.com/auth/documents.readonly`, `https://www.googleapis.com/auth/documents` (plus Drive scopes) | Read and edit structured Google Docs specifications |
| `gws-calendar` | `https://calendarmcp.googleapis.com/mcp/v1` | `https://www.googleapis.com/auth/calendar.calendarlist.readonly`, `https://www.googleapis.com/auth/calendar.events.freebusy`, `https://www.googleapis.com/auth/calendar.events.readonly` | Check schedule windows alongside Google Tasks deadlines |
| `gws-sheets` | `https://sheetsmcp.googleapis.com/mcp/v1` | `https://www.googleapis.com/auth/spreadsheets.readonly`, `https://www.googleapis.com/auth/spreadsheets` (plus Drive scopes) | Optional tabular telemetry and inventory sync |
| `gws-gmail` | `https://gmailmcp.googleapis.com/mcp/v1` | `https://www.googleapis.com/auth/gmail.readonly`, `https://www.googleapis.com/auth/gmail.compose` | Optional email search and draft creation |
