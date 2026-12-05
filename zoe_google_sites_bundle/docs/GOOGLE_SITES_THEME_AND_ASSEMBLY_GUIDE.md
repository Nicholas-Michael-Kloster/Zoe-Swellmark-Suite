# Google Sites Custom Theme & 21-Page Assembly Guide

**Target Site:** `https://www.nuclide-research.com` (`NuClide Research` | `Zoe (Creative Intelligence) & Ablation + GEM`)
**Bundle Contract:** `nuclide-google-sites-bundle/v1` (21 self-contained embed routes)
**Pinned Source Commit:** `a4b2f9c3bd4d1c38bac472b78ffa64185ddc3908`
**Reference Palette Modes:** Nocturnal Obsidian (primary dark) and Daylight Vellum (light parity)

---

## 1. Prerequisites & Bundle Files

Before opening Google Sites (`https://sites.google.com`), confirm that the compiled bundle exists inside `/home/cowboy/teamwork_projects/zoe_google_sites_bundle/`:

- `embeds/01_home.html` through `embeds/21_ablation_v3_portal.html` (21 self-contained single-file embeds)
- `manifest/google_sites_manifest.json` (21-page hierarchy, `custom_url_path` values, byte sizes, SHA-256 hashes, and live-URL fallbacks)
- `assets/zoe-gem-logo.png` (512x512 transparent PNG for Google Sites **Logo**)
- `assets/favicon.png` (64x64 transparent PNG for Google Sites **Favicon**)
- `paste_deck/` + `scripts/serve_paste_deck.py` (local 1-click browser paste deck on `127.0.0.1`)
- `scripts/copy_embed.py` (terminal clipboard helper for routes `1..21`)

> Note: Google Sites Brand Images uploads require raster `.png`, `.jpg`, or `.gif` files rather than `.svg`. Use `assets/zoe-gem-logo.png` and `assets/favicon.png` when uploading to Google Sites.

---

## 2. Click-by-Click Custom Theme Configuration

Open your draft Google Site, select the **Themes** tab in the right sidebar, and click **Create theme** (`+`).

### 2.1 Theme Identity & Brand Images

1. Enter theme name: `NuClide Nocturnal Obsidian` (or `NuClide Daylight Vellum` if building a light-first shell).
2. Under **Logo**, click **Upload** and select `assets/zoe-gem-logo.png`.
   - Alternative text: `NuClide Research Zoe and Ablation GEM Emblem`
3. Under **Favicon**, click **Upload** and select `assets/favicon.png`.
4. Click **Next** to enter the color palette configuration.

### 2.2 Color Palettes

Select **Custom colors** so the native Google Sites header, top navigation, announcement banner, and global footer match the compiled embed pages.

#### Option A: Nocturnal Obsidian (Recommended Default Shell)

| Google Sites Color Role | Hex Value | Design Token | Usage |
|---|---|---|---|
| **Background / Canvas** | `#09090B` | `--zs-bg` | Main page frame and header background |
| **Surface / Card** | `#14141B` | `--zs-surface` | Navigation drawer, cards, and footer surface |
| **Body & Heading Text** | `#F4F4F5` | `--zs-ink` | Primary high-contrast typography |
| **Primary Accent (Ruby)** | `#E11D48` | `--zs-accent` | Active links, primary buttons, and announcement banner |
| **Secondary Accent (Teal)** | `#14B8A6` | `--zs-teal` | Technical kickers, section markers, and secondary highlights |

#### Option B: Daylight Vellum (Light Parity Shell)

| Google Sites Color Role | Hex Value | Design Token | Usage |
|---|---|---|---|
| **Background / Canvas** | `#FAF9F6` | `--zs-bg` | Warm archival paper canvas |
| **Surface / Card** | `#FFFFFF` | `--zs-surface` | Elevated panels, header bar, and footer surface |
| **Body & Heading Text** | `#09090B` | `--zs-ink` | Primary dark ink typography |
| **Primary Accent (Ruby)** | `#BE123C` | `--zs-accent` | Active links, primary buttons, and announcement banner |
| **Secondary Accent (Teal)** | `#0F766E` | `--zs-teal` | Technical kickers and secondary UI markers |

> Note: Inside every embedded page, users can still switch between `Dark Nocturnal` and `Light Daylight Vellum` using the `#themeToggle` button in the embed footer (or header bar on slot 21). Keep the outer Google Sites shell on **Nocturnal Obsidian** so it aligns with the default initial theme across all 21 embeds.

### 2.3 Native Google Fonts Equivalents

If you add native Google Sites text blocks (such as headers, banner copy, or the global footer), configure the Custom Theme **Text** styles with these exact Google Fonts equivalents:

| Role | Google Font Family | Recommended Weight / Size | Usage |
|---|---|---|---|
| **Titles & Headings** | `Newsreader` | `600` (SemiBold), Title `36px` / Heading `24px` | Editorial page titles and section headings |
| **Body & UI Navigation** | `Inter` | `400` (Regular) / `500` (Medium), Body `16px`, Small `13px` | Navigation links, body copy, buttons, and footer labels |
| **Code & Invariant Pills** | `JetBrains Mono` | `400` (Regular) / `500` (Medium), `12px` to `13px` | Constitutional invariant flags and route paths |

### 2.4 Header & Top Navigation Chrome

1. Open **Settings (gear icon) -> Navigation**:
   - **Mode:** `Top`
   - **Color:** `Black` (or custom `#09090B` matching Nocturnal Obsidian)
2. On every Full Page Embed route, Google Sites renders only its top navigation bar above the full-height embed frame. Keep the Google Sites site title concise: `NuClide Research`.
3. Note that the compiled `google-sites` embeds automatically strip the original `#nuclideSplitBar` navigation bar so users do not see two stacked top navbars.

---

## 3. Announcement Banner & Global Constitutional Footer

### 3.1 Announcement Banner Setup

1. Open **Settings (gear icon) -> Announcement banner**.
2. Toggle **Show banner** ON.
3. Configure the exact fields:
   - **Banner color:** `#E11D48` (Nocturnal Obsidian primary ruby accent) with white text (`#FFFFFF`)
   - **Message:**
     `Commercial Evaluation Sandbox & Static Licensing Packet Configurator (No telemetry, no card capture).`
   - **Button label:**
     `Open Buy & Download`
   - **Link:**
     Select page `Buy & Download` (or enter `https://www.nuclide-research.com/buy`)
   - **Open in a new tab:** Unchecked (keep within site navigation)
   - **Visibility:** `All pages`

### 3.2 Global Constitutional Footer Setup

Each compiled embed includes its own full footer, and adding a slim global Google Sites footer provides persistent constitutional visibility even if a visitor is viewing a native Google Sites wrapper or fallback state.

1. Scroll to the bottom of any page in the Google Sites editor and click **Add Footer** (if not yet enabled).
2. Add a single **Text box** using `Inter` (`12px`) and `JetBrains Mono` (`11px` for flags) with the exact copy below:

```text
NuClide Research | Zoe (Creative Intelligence) & Ablation + GEM | Non-Clinical Computational Research Notice

All software, simulations, and outputs on this site are strictly for non-clinical computational research and binary analysis evaluation. Human review is mandatory before any engineering or operational decision.

Canonical Constitutional Invariants:
advisory_only=True | clinical_action_authorized=False | cure_claim=False | wet_lab_validation_required=True | sentience_claimed=False | zoe_clone_claimed=False | l5_agi_qualified=False

Direct Contacts: zoe@nuclide-research.com | ablation@nuclide-research.com
```

3. Set the footer section background to `#14141B` (Nocturnal Obsidian surface) so it blends cleanly beneath every embed.

---

## 4. Exact 21-Page Navigation Tree & Custom URL Paths

Create pages in the **Pages** sidebar in the exact order below. Google Sites requires a clean top navigation bar with **7 top-level items** and **14 nested subpages** (13 under `Autonomy Lab` and 1 under `Ablation + GEM`).

### 4.1 Top-Level Navigation (7 Pages)

| # | Google Sites Page Title | Custom URL Path (`custom_url_path`) | Resulting Route | Embed File |
|---|---|---|---|---|
| 01 | `Home` | `home` (set as **Make homepage**) | `https://www.nuclide-research.com/` | `embeds/01_home.html` |
| 02 | `Zoe` | `zoe` | `https://www.nuclide-research.com/zoe` | `embeds/02_zoe.html` |
| 03 | `Slides` | `slides` | `https://www.nuclide-research.com/slides` | `embeds/03_slides.html` |
| 04 | `Autonomy Lab` | `autonomy-lab` | `https://www.nuclide-research.com/autonomy-lab` | `embeds/04_autonomy_lab.html` |
| 05 | `Ablation + GEM` | `ablation` | `https://www.nuclide-research.com/ablation` | `embeds/05_ablation.html` |
| 06 | `Buy & Download` | `buy` | `https://www.nuclide-research.com/buy` | `embeds/06_buy.html` |
| 07 | `Values` | `values` | `https://www.nuclide-research.com/values` | `embeds/07_values.html` |

### 4.2 Nested Subpages Under `Autonomy Lab` (13 Pages) & `Ablation + GEM` (1 Page)

Create each of the 13 Autonomy Lab pages via **Autonomy Lab -> three-dots menu -> Add subpage**, and create `Ablation v3.0 + GEM Portal` via **Ablation + GEM -> three-dots menu -> Add subpage**.

**Critical Google Sites URL Path Rule:**
By default, nesting a subpage under `Autonomy Lab` or `Ablation + GEM` creates `/autonomy-lab/<subpage>` or `/ablation/<subpage>`. However, cross-page links inside the 21 embeds and `manifest/google_sites_manifest.json` route directly to top-level `/<slug>` paths (for example, `https://www.nuclide-research.com/tomography-arena` and `https://www.nuclide-research.com/ablation-v3`). To make every `/<slug>` route resolve cleanly while keeping the top navigation bar strictly at 7 items:

1. Create all 14 nested pages at the **root** level (or edit each page's **Properties -> Advanced -> Custom path** to the exact `custom_url_path` shown below, then verify whether your Workspace/Google Sites version allows root-level custom paths on nested subpages).
2. If your Google Sites editor enforces `/autonomy-lab/...` or `/ablation/...` on nested pages, place the 14 pages at the **root** level with exact `custom_url_path` values (`tomography-arena`, `poetic-resonance`, ..., `aza-studio-v3`, `ablation-v3`) and click **three-dots menu -> Hide from navigation** on each of the 14 subpages.
   - All 14 routes remain directly reachable at `https://www.nuclide-research.com/<slug>` from links inside `Home`, `Zoe`, `Autonomy Lab`, and `Ablation + GEM`.
   - The top navigation bar remains uncluttered with strictly the 7 primary items (`Home`, `Zoe`, `Slides`, `Autonomy Lab`, `Ablation + GEM`, `Buy & Download`, `Values`).
   - If you prefer them visible in the dropdown menus *and* reachable at `/<slug>`, nest the 14 subpages under their parent pages and add explicit redirects or keep links pointing to the configured paths. Using **root placement + Custom path + Hide from navigation** (or custom path override when permitted) guarantees exact 1:1 URL parity with `https://www.nuclide-research.com/<slug>` and `manifest/google_sites_manifest.json`.

| # | Page Title | Parent / Nav Placement | Exact `custom_url_path` | Resulting Route | Embed File |
|---|---|---|---|---|---|
| 08 | `Tomography Arena` | Under `Autonomy Lab` (or hidden root alias) | `tomography-arena` | `https://www.nuclide-research.com/tomography-arena` | `embeds/08_tomography_arena.html` |
| 09 | `Poetic Resonance` | Under `Autonomy Lab` (or hidden root alias) | `poetic-resonance` | `https://www.nuclide-research.com/poetic-resonance` | `embeds/09_poetic_resonance.html` |
| 10 | `GAM-1 Biomechanics` | Under `Autonomy Lab` (or hidden root alias) | `gam1-biomechanics` | `https://www.nuclide-research.com/gam1-biomechanics` | `embeds/10_gam1_biomechanics.html` |
| 11 | `Edge Stack` | Under `Autonomy Lab` (or hidden root alias) | `edge-stack` | `https://www.nuclide-research.com/edge-stack` | `embeds/11_edge_stack.html` |
| 12 | `AM-1 Vessel` | Under `Autonomy Lab` (or hidden root alias) | `am1-vessel` | `https://www.nuclide-research.com/am1-vessel` | `embeds/12_am1_vessel.html` |
| 13 | `Autonomy Console 64` | Under `Autonomy Lab` (or hidden root alias) | `autonomy64` | `https://www.nuclide-research.com/autonomy64` | `embeds/13_autonomy64.html` |
| 14 | `Universal Kernel` | Under `Autonomy Lab` (or hidden root alias) | `universal-kernel` | `https://www.nuclide-research.com/universal-kernel` | `embeds/14_universal_kernel.html` |
| 15 | `GEM (1986)` | Under `Autonomy Lab` (or hidden root alias) | `gem1986` | `https://www.nuclide-research.com/gem1986` | `embeds/15_gem1986.html` |
| 16 | `Blueprint` | Under `Autonomy Lab` (or hidden root alias) | `blueprint` | `https://www.nuclide-research.com/blueprint` | `embeds/16_blueprint.html` |
| 17 | `Zoe Identity` | Under `Autonomy Lab` (or hidden root alias) | `zoe-identity` | `https://www.nuclide-research.com/zoe-identity` | `embeds/17_zoe_identity.html` |
| 18 | `Unified Architecture` | Under `Autonomy Lab` (or hidden root alias) | `unified-architecture` | `https://www.nuclide-research.com/unified-architecture` | `embeds/18_unified_architecture.html` |
| 19 | `Research Universe` | Under `Autonomy Lab` (or hidden root alias) | `research-universe` | `https://www.nuclide-research.com/research-universe` | `embeds/19_research_universe.html` |
| 20 | `AZA Studio v3.0` | Under `Autonomy Lab` (or hidden root alias) | `aza-studio-v3` | `https://www.nuclide-research.com/aza-studio-v3` | `embeds/20_aza_studio_v3.html` |
| 21 | `Ablation v3.0 + GEM Portal` | Under `Ablation + GEM` (or hidden root alias) | `ablation-v3` | `https://www.nuclide-research.com/ablation-v3` | `embeds/21_ablation_v3_portal.html` |

To configure a page's `custom_url_path` in Google Sites:
1. Hover over the page in the **Pages** sidebar -> click the **three-dots** (`...`) icon -> **Properties**.
2. Click **Advanced** -> **Custom path**.
3. Enter the exact slug from the table above (lowercase, no leading or trailing slash) -> **Done**.
4. For page `01` (`Home`), open the three-dots menu and select **Make homepage**.

---

## 5. Step-by-Step Full Page Embed Assembly Workflow

Every one of the 21 pages uses Google Sites **Full page embed** mode so the compiled self-contained HTML fills the viewport cleanly without column gutters.

### 5.1 Option A: 1-Click Local Paste Deck (`paste_deck`)

1. Start the local Paste Deck server bound to `127.0.0.1`:
   ```bash
   cd /home/cowboy/teamwork_projects/zoe_google_sites_bundle
   /home/cowboy/security-tools/bin/python3 scripts/serve_paste_deck.py --port 8765
   ```
2. Open `http://127.0.0.1:8765/` in your browser.
3. Select a page (`01` through `21`) from the ordered list, inspect the live sandboxed preview in both Desktop (`1440px`) and Mobile (`390px`) modes, and click **Copy Embed HTML**.
4. Switch to your Google Sites editor tab on the matching page:
   - Click the `+` button at the bottom of the **Pages** panel -> **New full page embed** (or convert an existing page by clicking **Insert -> Embed -> Embed code** and stretching full-width).
   - Select the **Embed code** tab.
   - Paste the copied HTML (`Ctrl+V`) -> click **Next** -> click **Insert**.

### 5.2 Option B: Terminal Clipboard CLI (`scripts/copy_embed.py`)

If you prefer copying directly from the terminal as you step through pages `1` to `21`:

```bash
cd /home/cowboy/teamwork_projects/zoe_google_sites_bundle
/home/cowboy/security-tools/bin/python3 scripts/copy_embed.py 1
```

Replace `1` with `2` .. `21` (or a slug such as `tomography-arena`, `research-universe`, `aza-studio-v3`, or `ablation-v3`) for each page, then paste into Google Sites **Full page embed -> Embed code**. Use `--stdout` to print raw HTML to stdout or `--url` to copy the live fallback URL instead.

### 5.3 Live-URL Embed Fallback for Oversized Routes

Google Sites imposes an internal size limit on inline **Embed code** payloads in some Workspace/consumer tiers. Routes `08_tomography_arena` (~1.08 MB source) and `10_gam1_biomechanics` (~2.05 MB source) are substantially larger than the other 19 routes.

If Google Sites rejects or truncates the pasted inline **Embed code** for any large route:

1. In the **Full page embed** dialog, switch from **Embed code** to **By URL**.
2. Copy the route's `live_url_embed_fallback` URL (via **Copy Live Full-Page Embed URL** in `paste_deck` or `copy_embed.py --url <index>`):
   - Route `01_home`: `https://nuclide-research.com/`
   - Routes `02..21`: `https://nuclide-research.com/<route_slug>/` (for example, `https://nuclide-research.com/tomography-arena/`, `https://nuclide-research.com/gam1-biomechanics/`, and `https://nuclide-research.com/ablation-v3/`)
3. Select **Whole page** preview and click **Insert**.
4. Note: Before performing the final DNS cutover in `docs/SQUARESPACE_TO_GOOGLE_SITES_CUTOVER.md`, confirm whether your fallback URL target remains hosted on a separate origin (such as the apex `nuclide-research.com` GitHub Pages host or a dedicated static asset mirror) if `www.nuclide-research.com` is pointed to Google Sites, so the **By URL** embed never creates a self-embedding loop.

---

## 6. Pre-Cutover Draft Verification Checklist

Before starting DNS cutover, verify every item in Google Sites **Preview** (`Ctrl+Shift+P` / eye icon):

- [ ] Top navigation displays strictly the 7 primary items in order: `Home`, `Zoe`, `Slides`, `Autonomy Lab`, `Ablation + GEM`, `Buy & Download`, `Values`.
- [ ] All 21 routes open cleanly with zero blank screens, zero double scrollbars, and zero horizontal overflow at both Desktop (`1440px`) and Mobile (`390px`) preview widths.
- [ ] Branding logo (`assets/zoe-gem-logo.png`) and favicon (`assets/favicon.png`) appear in the header and browser tab.
- [ ] Announcement banner links cleanly to `Buy & Download` (`https://www.nuclide-research.com/buy`).
- [ ] Theme toggle (`#themeToggle`) switches cleanly between `Nocturnal` and `Vellum` inside every embedded page.
- [ ] Global Constitutional Footer and in-page invariant bars visibly display all 7 canonical flags (`advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`, `sentience_claimed=False`, `zoe_clone_claimed=False`, `l5_agi_qualified=False`).
