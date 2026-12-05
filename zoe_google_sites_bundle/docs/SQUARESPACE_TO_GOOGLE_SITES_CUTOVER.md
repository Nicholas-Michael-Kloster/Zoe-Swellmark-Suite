# Zero-Downtime Squarespace DNS to Google Sites Cutover Guide

**Target Production Domain:** `https://www.nuclide-research.com` (with apex `https://nuclide-research.com` 301 redirect)
**Pinned Source Commit:** `0984e1990a22111381ce618987a1bdf50f09dd5c`
**DNS Registrar / Host:** Squarespace Domains
**Previous Static Host:** GitHub Pages (`nuclide-research.com` `CNAME`)
**Target Host:** Google Sites (`ghs.googlehosted.com`)

---

## Overview & Golden Rules

Follow these five steps strictly in order to transition `nuclide-research.com` from GitHub Pages to Google Sites with minimal propagation disruption and zero email downtime.

1. **Never delete or edit `MX`, `TXT` (SPF, DKIM, DMARC), or verification records** unrelated to web hosting. Domain email (`zoe@nuclide-research.com`, `ablation@nuclide-research.com`) depends on keeping all mail DNS records untouched.
2. **Complete Step 1 and Step 2 before changing any `A`, `CNAME`, or `URL Redirect` records.** Domain ownership verification in Google Search Console can run while the existing GitHub Pages site remains live.
3. **Remove the GitHub Pages Custom Domain (Step 3) only immediately before updating Squarespace DNS (Step 4)** so TLS certificate issuance on Google Sites is not blocked by stale GitHub Pages bindings.

---

## Step 1: Build & Verify All 21 Pages in the Draft Google Site

Before touching DNS or GitHub Pages:

1. Complete the theme, branding, announcement banner, constitutional footer, 7+14 navigation structure, and 21 Full Page Embeds using `docs/GOOGLE_SITES_THEME_AND_ASSEMBLY_GUIDE.md`.
2. Open Google Sites **Preview** and test all 21 routes at both Desktop (`1440px`) and Mobile (`390px`) widths:
   - `Home` (`/home` as homepage `/`)
   - `Zoe` (`/zoe`)
   - `Slides` (`/slides`)
   - `Autonomy Lab` (`/autonomy-lab`)
   - `Ablation + GEM` (`/ablation`)
   - `Buy & Download` (`/buy`)
   - `Values` (`/values`)
   - All 14 nested subpages: `/tomography-arena`, `/poetic-resonance`, `/gam1-biomechanics`, `/edge-stack`, `/am1-vessel`, `/autonomy64`, `/universal-kernel`, `/gem1986`, `/blueprint`, `/zoe-identity`, `/unified-architecture`, `/research-universe`, `/aza-studio-v3`, `/ablation-v3`
3. Confirm:
   - Zero console errors or blank embed frames.
   - Interactive controls (Decision Demo, Storyboard, Slide Deck, Package Configurator, `#themeToggle`) function properly inside the draft preview.
   - All 7 constitutional invariants are visible on every page.

---

## Step 2: Google Search Console Bare-Domain `TXT` Verification in Squarespace DNS

Google Sites requires verified domain ownership in Google Search Console under the same Google account that owns the draft Google Site.

1. Open [Google Search Console](https://search.google.com/search-console) (`Add property -> Domain`).
2. Enter the bare apex domain: `nuclide-research.com` (no `https://`, no `www.`).
3. Copy the provided `google-site-verification=...` `TXT` record string.
4. Open **Squarespace -> Domains -> `nuclide-research.com` -> DNS -> DNS Settings**.
5. Click **Add Record** and enter:
   - **Host:** `@`
   - **Type:** `TXT`
   - **Data:** `google-site-verification=<exact-token-from-search-console>`
   - **TTL:** Default (or `3600` / `1 hr`)
6. **Do not modify or delete any existing `MX`, SPF, DKIM, DMARC, or GitHub Pages records during this step.**
7. Wait 2 to 10 minutes, then click **Verify** in Google Search Console until ownership is confirmed.

---

## Step 3: Remove Custom Domain in GitHub Pages Settings (Cutover Moment Only)

Execute this step only when you are ready to switch live traffic to Google Sites.

1. Open the `nuclide-research.com` GitHub repository -> **Settings -> Pages**.
2. Under **Custom domain**, clear `nuclide-research.com` and click **Save** (or remove the `CNAME` entry from repository settings).
3. Confirm GitHub Pages stops enforcing TLS/domain ownership for `nuclide-research.com` (leaving the underlying repository intact as an archive or backup).

---

## Step 4: Update Squarespace DNS & SSL Apex Redirect

Open **Squarespace -> Domains -> `nuclide-research.com` -> DNS -> DNS Settings**.

### 4.1 Preserve All Email & Verification Records (Mandatory Check)

Before saving any change, inspect the DNS table and confirm these records remain **completely untouched**:

- All `MX` records (mail routing)
- All `TXT` records for `SPF` (`v=spf1 ...`), `DKIM` (`*._domainkey`), `DMARC` (`_dmarc`), and `google-site-verification=...`

### 4.2 Remove Legacy GitHub Pages Web Hosting Records

Delete only the legacy GitHub Pages web-routing records (if present):

- Legacy `A` records pointing `@` to `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
- Legacy `AAAA` records pointing `@` to `2606:50c0:8000::153` .. `2606:50c0:8003::153`
- Any old `www` `CNAME` pointing to `<owner>.github.io`

### 4.3 Add Google Sites `www` CNAME Record

Click **Add Record**:

- **Host:** `www`
- **Type:** `CNAME`
- **Data:** `ghs.googlehosted.com`
- **TTL:** `3600` (or `1 hr` / default)

### 4.4 Add Apex `@` 301 Redirect with SSL On

In Squarespace **Domains -> `nuclide-research.com` -> Website / Domain Forwarding Rules** (or **DNS -> Forwarding**):

- **Forward From:** `nuclide-research.com` (`@`)
- **Forward To:** `https://www.nuclide-research.com`
- **Redirect Type:** `Permanent (301)`
- **Forward Path:** `Preserve path` (if supported by Squarespace forwarding UI so `/buy` forwards to `https://www.nuclide-research.com/buy`)
- **SSL:** `On` (enabled)

Save all DNS and forwarding changes.

---

## Step 5: Publish Google Site, Bind Custom Domain & Verify Live Production

### 5.1 Assign Custom Domain & Publish

1. Return to your draft site in **Google Sites**.
2. Open **Settings (gear icon) -> Custom domains -> Start setup**.
3. Enter `www.nuclide-research.com` -> **Next** -> **Done** (validation succeeds automatically using the verified Search Console property from Step 2 and the `CNAME` from Step 4).
4. Click **Publish** in the top-right corner.
5. Under **Who can view my site**, click **Manage** -> set **Published site** visibility to **Public** -> **Done** -> **Publish**.

### 5.2 Live Verification Checklist

Allow 10 to 30 minutes for DNS propagation and Google managed TLS certificate provisioning, then run every verification check below:

1. **DNS Resolution Check:**
   ```bash
   dig +short www.nuclide-research.com CNAME
   # Expected: ghs.googlehosted.com.

   dig +short nuclide-research.com TXT
   # Expected: includes google-site-verification=... plus existing SPF/mail TXT records

   dig +short nuclide-research.com MX
   # Expected: original MX records unchanged
   ```
2. **HTTPS Status & Apex Redirect Check:**
   ```bash
   curl -I https://www.nuclide-research.com/
   # Expected: HTTP/2 200 and active valid TLS certificate

   curl -I https://nuclide-research.com/
   # Expected: HTTP 301 Location: https://www.nuclide-research.com/
   ```
3. **21-Route Availability Audit (Zero 404s):**
   Verify every canonical route returns HTTP `200` and renders cleanly in a private/incognito browser window:
   - [ ] `https://www.nuclide-research.com/`
   - [ ] `https://www.nuclide-research.com/zoe`
   - [ ] `https://www.nuclide-research.com/slides`
   - [ ] `https://www.nuclide-research.com/autonomy-lab`
   - [ ] `https://www.nuclide-research.com/ablation`
   - [ ] `https://www.nuclide-research.com/buy`
   - [ ] `https://www.nuclide-research.com/values`
   - [ ] `https://www.nuclide-research.com/tomography-arena`
   - [ ] `https://www.nuclide-research.com/poetic-resonance`
   - [ ] `https://www.nuclide-research.com/gam1-biomechanics`
   - [ ] `https://www.nuclide-research.com/edge-stack`
   - [ ] `https://www.nuclide-research.com/am1-vessel`
   - [ ] `https://www.nuclide-research.com/autonomy64`
   - [ ] `https://www.nuclide-research.com/universal-kernel`
   - [ ] `https://www.nuclide-research.com/gem1986`
   - [ ] `https://www.nuclide-research.com/blueprint`
   - [ ] `https://www.nuclide-research.com/zoe-identity`
   - [ ] `https://www.nuclide-research.com/unified-architecture`
   - [ ] `https://www.nuclide-research.com/research-universe`
   - [ ] `https://www.nuclide-research.com/aza-studio-v3`
   - [ ] `https://www.nuclide-research.com/ablation-v3`
4. **Cross-Page Navigation & Invariants Audit:**
   - Click internal links from `Home` and `Autonomy Lab` to confirm `target="_top"` transitions cleanly within `https://www.nuclide-research.com/<slug>`.
   - Confirm `#themeToggle` (`Nocturnal` / `Vellum`) works on live pages.
   - Confirm all 7 constitutional invariants remain visible on every live page.

---

## Emergency Rollback Procedure

If an unexpected DNS or TLS delay occurs during cutover:

1. In Squarespace DNS, delete the `www -> ghs.googlehosted.com` `CNAME` and the `@ -> https://www.nuclide-research.com` forwarding rule.
2. Restore the GitHub Pages `A` records (`185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`) and `www` `CNAME` pointing to the GitHub Pages host.
3. Re-add `nuclide-research.com` in GitHub repository **Settings -> Pages -> Custom domain** and enable **Enforce HTTPS**.
