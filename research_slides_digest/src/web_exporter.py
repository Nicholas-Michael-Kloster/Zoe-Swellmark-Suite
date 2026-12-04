"""Zero-CDN fine-press interactive web bundle exporter for NuClide Research Slides Digest.

Generates ``web/`` containing:
- ``index.html``: Standalone CSP-'self' slide deck viewer with Nocturnal Obsidian
  default + Daylight Vellum theme, 6 Sister auras, 7 constitutional invariants,
  keyboard/touch navigation, progressive reveal, and .pptx downloads.
- ``slides.css``: WCAG AA/AAA Nocturnal + Vellum styles, >= 44px touch targets,
  45-75ch prose measure, 1.5-1.7 line-height, zero horizontal overflow, and
  CSS-driven SVG presentation styling (zero inline style attributes).
- ``slides.js``: Pure DOM + createElementNS SVG controller (zero innerHTML, zero
  style=, zero on*=, zero CDNs) with http(s) fetch + file:// fallback parity and
  all 4 interactive SVG diagrams (Bandpass Explorer, Diverge->Crystallize
  Trajectory, 9-Sister Honeycomb Map, and Area Verification Pipeline).
- ``slides-data.js``: ``window.NUCLIDE_SLIDES_FALLBACK = ...;`` matching manifest.
- ``slides-manifest.json``: Exact copy of ``output/slides_manifest.json``.
- ``decks/*.pptx``: Exact byte-identical copies of ``decks/*.pptx``.
"""

from __future__ import annotations

import json
from pathlib import Path
import shutil
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST_PATH = PROJECT_ROOT / "output" / "slides_manifest.json"
DEFAULT_DECKS_DIR = PROJECT_ROOT / "decks"
DEFAULT_WEB_DIR = PROJECT_ROOT / "web"

INDEX_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self';">
  <meta name="theme-color" content="#09090B">
  <title>Research Slides Digest | NuClide Research</title>
  <meta name="description" content="Interactive fine-press slide digest across eight verified research domains with downloadable OpenXML (.pptx) presentations, Nocturnal and Daylight Vellum themes, and strict constitutional boundaries.">
  <link rel="icon" href="data:,">
  <link rel="stylesheet" href="./slides.css">
  <script src="./slides-data.js" defer></script>
  <script src="./slides.js" defer></script>
</head>
<body class="sd-body" data-theme="nocturnal" data-aura="ruby">
  <a class="skip-link" href="#main-content">Skip to main content</a>

  <header class="sd-topbar" aria-label="Site controls and theme switcher">
    <div class="sd-shell sd-topbar-inner">
      <div class="sd-brand">
        <span class="sd-brand-mark" aria-hidden="true">NR</span>
        <span class="sd-brand-title">NuClide Research</span>
        <span class="sd-brand-tag">Slides Digest</span>
      </div>

      <div class="sd-controls-group" role="group" aria-label="Theme and aura controls">
        <button type="button" id="themeToggleBtn" class="sd-btn sd-btn-quiet" aria-pressed="false">
          Theme: Nocturnal
        </button>
        <div class="sd-aura-group" id="auraSelector" role="group" aria-label="Sister accent aura">
          <button type="button" class="sd-aura-btn is-active" data-aura-pick="ruby" aria-pressed="true">Ruby</button>
          <button type="button" class="sd-aura-btn" data-aura-pick="aqua" aria-pressed="false">Aqua</button>
          <button type="button" class="sd-aura-btn" data-aura-pick="gold" aria-pressed="false">Gold</button>
          <button type="button" class="sd-aura-btn" data-aura-pick="mint" aria-pressed="false">Mint</button>
          <button type="button" class="sd-aura-btn" data-aura-pick="orchid" aria-pressed="false">Orchid</button>
          <button type="button" class="sd-aura-btn" data-aura-pick="rose" aria-pressed="false">Rose</button>
        </div>
      </div>
    </div>
  </header>

  <main id="main-content">
    <section class="sd-hero" aria-labelledby="digestHeroTitle">
      <div class="sd-shell sd-hero-grid">
        <div class="sd-hero-copy">
          <p class="sd-kicker">BANDPASS DIGEST &middot; 9 DECKS &middot; 60 VERIFIED SLIDES</p>
          <h1 id="digestHeroTitle">Eight Verified Research Domains in One Fine-Press Digest</h1>
          <p class="sd-lead">
            Organized by mesoscopic bandpass selection between a 0.06 floor and 0.22 ceiling, pairing formal proofs and reproducible metrics with preserved negative controls.
          </p>
          <div class="sd-hero-actions">
            <a class="sd-btn zs-btn-primary" href="#slideStage">Enter Interactive Stage</a>
            <a class="sd-btn sd-btn-ghost" href="#deckDownloads">Download All 9 .pptx Decks</a>
          </div>
        </div>

        <aside class="sd-summary-panel" aria-label="Digest selection summary">
          <p class="sd-kicker">SELECTION TELEMETRY</p>
          <div class="sd-summary-metrics">
            <div class="sd-mini-stat">
              <span class="sd-mini-label">Granularity</span>
              <strong class="sd-mini-value">8 Areas</strong>
            </div>
            <div class="sd-mini-stat">
              <span class="sd-mini-label">Bandpass Mass</span>
              <strong class="sd-mini-value">0.5200</strong>
            </div>
            <div class="sd-mini-stat">
              <span class="sd-mini-label">Tail Leak</span>
              <strong class="sd-mini-value">0.0%</strong>
            </div>
            <div class="sd-mini-stat">
              <span class="sd-mini-label">Cloud Tokens</span>
              <strong class="sd-mini-value">Zero</strong>
            </div>
          </div>
          <p class="sd-summary-note">
            Navigate decks with keys 1 to 9, step through slides with Left and Right arrows, press R for progressive reveal, or Escape to reset.
          </p>
        </aside>
      </div>
    </section>

    <section id="slideStage" class="sd-section sd-section-alt" aria-labelledby="stageHeading">
      <div class="sd-shell">
        <div class="sd-stage-header">
          <div>
            <p class="sd-kicker" id="activeDeckKicker">MASTER OVERVIEW &middot; DECK 00</p>
            <h2 id="stageHeading">Interactive Slide Stage</h2>
          </div>
          <div class="sd-stage-downloads">
            <a id="activeDeckDownload" class="sd-btn sd-btn-ghost" href="./decks/00-master-overview.pptx" download>
              Download Active .pptx
            </a>
          </div>
        </div>

        <div id="deckTabList" class="sd-deck-tabs" role="tablist" aria-label="Select research deck"></div>

        <article class="sd-slide-card" aria-live="polite" aria-label="Active presentation slide">
          <div class="sd-slide-meta-bar">
            <span id="slideKicker" class="sd-kicker">01 / EPISTEMIC ARCHITECTURE</span>
            <div class="sd-slide-badges">
              <span id="slideStageBadge" class="sd-pill sd-pill-stage">Diverge / Concept</span>
              <span id="slideCounter" class="sd-pill">01 / 12</span>
            </div>
          </div>

          <h3 id="slideTitle" class="sd-slide-title">Loading slide deck...</h3>

          <div class="sd-slide-body-grid">
            <div class="sd-slide-narrative">
              <p id="slideHeadline" class="sd-headline"></p>
              <p id="slideProse" class="sd-prose"></p>
              <ul id="slideBullets" class="sd-bullets"></ul>

              <div class="sd-reveal-box" aria-label="Progressive reveal beats">
                <div class="sd-reveal-head">
                  <span class="sd-kicker">PROGRESSIVE REVEAL</span>
                  <div class="sd-reveal-controls">
                    <button type="button" id="revealNextBtn" class="sd-btn sd-btn-ghost">Reveal Next</button>
                    <button type="button" id="revealAllBtn" class="sd-btn sd-btn-quiet">Show All</button>
                    <button type="button" id="revealResetBtn" class="sd-btn sd-btn-quiet">Reset</button>
                  </div>
                </div>
                <ol id="revealStepsList" class="sd-reveal-list"></ol>
                <p id="revealLiveRegion" class="sr-only" aria-live="polite"></p>
              </div>
            </div>

            <div class="sd-slide-visual-col">
              <div id="diagramPanel" class="sd-diagram-panel" hidden>
                <div id="diagramControls" class="sd-diagram-controls"></div>
                <div id="diagramSvgHost" class="sd-diagram-svg-host"></div>
                <p id="diagramStatus" class="sd-diagram-status"></p>
              </div>
              <div id="slideMetrics" class="sd-metrics-col"></div>
            </div>
          </div>

          <div class="sd-slide-nav-bar">
            <div class="sd-nav-buttons">
              <button type="button" id="firstSlideBtn" class="sd-btn sd-btn-quiet" aria-label="First slide">First</button>
              <button type="button" id="prevSlideBtn" class="sd-btn sd-btn-ghost" aria-label="Previous slide">Previous</button>
              <button type="button" id="nextSlideBtn" class="sd-btn zs-btn-primary" aria-label="Next slide">Next Slide</button>
              <button type="button" id="lastSlideBtn" class="sd-btn sd-btn-quiet" aria-label="Last slide">Last</button>
            </div>
            <div id="slideDots" class="sd-slide-dots" role="group" aria-label="Slide scrubber"></div>
          </div>

          <details class="sd-notes-drawer">
            <summary class="sd-notes-summary">Speaker Notes, Provenance Contracts &amp; Negative Controls</summary>
            <p id="slideNotes" class="sd-note-text"></p>
          </details>
        </article>
      </div>
    </section>

    <section id="deckDownloads" class="sd-section" aria-labelledby="downloadsHeading">
      <div class="sd-shell">
        <div class="sd-section-head">
          <p class="sd-kicker">OPENXML PRESENTATION ARCHIVE</p>
          <h2 id="downloadsHeading">Downloadable 16:9 Widescreen Decks</h2>
          <p class="sd-lead">
            Every deck is generated deterministically in standard OpenXML (.pptx) format with speaker notes, provenance contracts, and constitutional footers.
          </p>
        </div>
        <div id="downloadGrid" class="sd-download-grid"></div>
      </div>
    </section>

    <section id="constitutionalBoundaries" class="sd-section sd-section-alt" aria-labelledby="constitutionHeading">
      <div class="sd-shell">
        <div class="sd-section-head">
          <p class="sd-kicker">EPISTEMIC FIREWALL &amp; CONSTITUTION</p>
          <h2 id="constitutionHeading">Constitutional Invariants</h2>
          <p class="sd-lead">
            Every deck, slide, and interactive diagram enforces strict computational research boundaries: measurement != evidence != belief update != action.
          </p>
        </div>
        <div class="sd-invariants-grid" aria-label="Seven canonical constitutional invariants">
          <span class="sd-inv-pill">advisory_only=True</span>
          <span class="sd-inv-pill">clinical_action_authorized=False</span>
          <span class="sd-inv-pill">cure_claim=False</span>
          <span class="sd-inv-pill">wet_lab_validation_required=True</span>
          <span class="sd-inv-pill">sentience_claimed=False</span>
          <span class="sd-inv-pill">zoe_clone_claimed=False</span>
          <span class="sd-inv-pill">l5_agi_qualified=False</span>
          <span class="sd-inv-pill">external_actions=0</span>
          <span class="sd-inv-pill">cloud_tokens_used=0</span>
        </div>
      </div>
    </section>
  </main>

  <footer class="sd-footer">
    <div class="sd-shell sd-footer-inner">
      <p>NuClide Research &middot; Swellmark-Guided Research Slides Digest &middot; Offline &amp; Zero-CDN Deterministic Bundle</p>
    </div>
  </footer>
</body>
</html>
"""

SLIDES_CSS = """/* ==========================================================================
   NuClide Research Slides Digest - Zero-CDN Fine-Press Stylesheet
   Nocturnal Obsidian (default) + Daylight Vellum + 6 Sister Auras
   WCAG AA/AAA Contrast | >= 44px Touch Targets | 45-75ch Measure | 1.6 Line Height
   ========================================================================== */

:root {
  --bg: #09090B;
  --bg-canvas: #09090B;
  --bg-elev: #0F0F14;
  --surface: #14141B;
  --surface-2: #1B1B24;
  --ink: #F4F4F5;
  --text: #F4F4F5;
  --ink-soft: #D4D4D8;
  --ink-muted: #A1A1AA;
  --muted: #A1A1AA;
  --rule: rgba(255, 255, 255, 0.10);
  --rule-strong: rgba(255, 255, 255, 0.20);
  --accent: #E11D48;
  --accent-fill: #9F1239;
  --accent-text: #FB7185;
  --accent-tint: rgba(225, 29, 72, 0.16);
  --teal-text: #2DD4BF;
  --teal-fill: #0F766E;
  --amber-text: #FBBF24;
  --font-sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
  --font-serif: "Newsreader", Georgia, "Times New Roman", serif;
  --font-mono: "JetBrains Mono", "SFMono-Regular", ui-monospace, Menlo, Consolas, monospace;
}

[data-theme="nocturnal"] {
  --bg: #09090B;
  --bg-canvas: #09090B;
  --bg-elev: #0F0F14;
  --surface: #14141B;
  --surface-2: #1B1B24;
  --ink: #F4F4F5;
  --text: #F4F4F5;
  --ink-soft: #D4D4D8;
  --ink-muted: #A1A1AA;
  --muted: #A1A1AA;
  --rule: rgba(255, 255, 255, 0.10);
  --rule-strong: rgba(255, 255, 255, 0.20);
}

[data-theme="vellum"] {
  --bg: #FAF7F2;
  --bg-canvas: #FAF7F2;
  --bg-elev: #F2EDE4;
  --surface: #FFFFFF;
  --surface-2: #F4EFE6;
  --ink: #09090B;
  --text: #09090B;
  --ink-soft: #27272A;
  --ink-muted: #52525B;
  --muted: #52525B;
  --rule: rgba(9, 9, 11, 0.12);
  --rule-strong: rgba(9, 9, 11, 0.24);
  --accent: #BE123C;
  --accent-fill: #9F1239;
  --accent-text: #9F1239;
  --accent-tint: rgba(190, 18, 60, 0.10);
  --teal-text: #0F766E;
  --teal-fill: #0F766E;
  --amber-text: #92400E;
}

/* 6 Sister Auras */
[data-aura="ruby"] {
  --accent: #E11D48;
  --accent-fill: #9F1239;
  --accent-text: #FB7185;
  --accent-tint: rgba(225, 29, 72, 0.16);
}
[data-aura="aqua"] {
  --accent: #14B8A6;
  --accent-fill: #0F766E;
  --accent-text: #2DD4BF;
  --accent-tint: rgba(20, 184, 166, 0.16);
}
[data-aura="gold"] {
  --accent: #D97706;
  --accent-fill: #92400E;
  --accent-text: #FBBF24;
  --accent-tint: rgba(217, 119, 6, 0.16);
}
[data-aura="mint"] {
  --accent: #10B981;
  --accent-fill: #047857;
  --accent-text: #34D399;
  --accent-tint: rgba(16, 185, 129, 0.16);
}
[data-aura="orchid"] {
  --accent: #9333EA;
  --accent-fill: #6B21A8;
  --accent-text: #C084FC;
  --accent-tint: rgba(147, 51, 234, 0.16);
}
[data-aura="rose"] {
  --accent: #FB7185;
  --accent-fill: #9F1239;
  --accent-text: #FDA4AF;
  --accent-tint: rgba(251, 113, 133, 0.16);
}

[data-theme="vellum"][data-aura="ruby"] { --accent: #BE123C; --accent-text: #9F1239; }
[data-theme="vellum"][data-aura="aqua"] { --accent: #0F766E; --accent-text: #0F766E; }
[data-theme="vellum"][data-aura="gold"] { --accent: #92400E; --accent-text: #92400E; }
[data-theme="vellum"][data-aura="mint"] { --accent: #047857; --accent-text: #047857; }
[data-theme="vellum"][data-aura="orchid"] { --accent: #7E22CE; --accent-text: #6B21A8; }
[data-theme="vellum"][data-aura="rose"] { --accent: #BE123C; --accent-text: #9F1239; }

*, *::before, *::after {
  box-sizing: border-box;
}

html {
  scroll-behavior: smooth;
  overflow-x: clip;
}

body.sd-body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 1rem;
  line-height: 1.6;
  overflow-x: clip;
  -webkit-font-smoothing: antialiased;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

.skip-link {
  position: fixed;
  left: 16px;
  top: -120px;
  z-index: 400;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 44px;
  min-width: 44px;
  padding: 8px 16px;
  border-radius: 8px;
  background: #9F1239;
  color: #FFFFFF;
  font-weight: 600;
  text-decoration: none;
}

.skip-link:focus,
.skip-link:focus-visible {
  top: 12px;
  outline: 2px solid #FBBF24;
  outline-offset: 2px;
}

:focus-visible {
  outline: 2px solid var(--accent-text);
  outline-offset: 2px;
}

.sd-shell {
  width: 100%;
  max-width: 1240px;
  margin: 0 auto;
  padding: 0 24px;
}

.sd-topbar {
  position: sticky;
  top: 0;
  z-index: 200;
  background: var(--bg-elev);
  border-bottom: 1px solid var(--rule);
}

.sd-topbar-inner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-top: 10px;
  padding-bottom: 10px;
}

.sd-brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}

.sd-brand-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: var(--accent-fill);
  color: #FFFFFF;
  font-family: var(--font-mono);
  font-size: 0.78rem;
  font-weight: 700;
}

.sd-brand-title {
  font-family: var(--font-serif);
  font-weight: 700;
  font-size: 1.05rem;
  color: var(--ink);
}

.sd-brand-tag {
  font-family: var(--font-mono);
  font-size: 0.76rem;
  color: var(--ink-muted);
}

.sd-controls-group {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.sd-aura-group {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.sd-btn,
.sd-aura-btn,
.sd-tab-btn,
.sd-dot-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 44px;
  min-width: 44px;
  padding: 8px 14px;
  border-radius: 8px;
  border: 1px solid var(--rule-strong);
  background: var(--surface);
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 0.88rem;
  font-weight: 560;
  text-decoration: none;
  cursor: pointer;
  transition: background 0.15s ease, border-color 0.15s ease, transform 0.12s ease;
}

.sd-btn:hover,
.sd-aura-btn:hover,
.sd-tab-btn:hover,
.sd-dot-btn:hover {
  border-color: var(--accent);
  transform: translateY(-1px);
}

.zs-btn-primary {
  background: #F4F4F5;
  border-color: #F4F4F5;
  color: #09090B;
  font-weight: 650;
}

[data-theme="vellum"] .zs-btn-primary {
  background: #09090B;
  border-color: #09090B;
  color: #FAF7F2;
}

.sd-btn-ghost {
  background: var(--surface-2);
  color: var(--ink);
}

.sd-btn-quiet {
  background: transparent;
  border-color: var(--rule);
  color: var(--ink-soft);
}

.sd-aura-btn.is-active,
.sd-tab-btn.is-active,
.sd-dot-btn.is-active {
  background: var(--accent-fill);
  border-color: var(--accent);
  color: #FFFFFF;
}

.sd-hero {
  padding: 56px 0 64px;
  background: var(--bg);
}

.sd-hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr);
  gap: 28px;
  align-items: start;
}

.sd-kicker {
  margin: 0 0 8px;
  font-family: var(--font-mono);
  font-size: 0.76rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--accent-text);
}

h1, h2 {
  margin: 0 0 14px;
  font-family: var(--font-serif);
  font-weight: 680;
  line-height: 1.14;
  letter-spacing: -0.02em;
  color: var(--ink);
}

h1 {
  font-size: clamp(2rem, 3.6vw, 2.85rem);
}

h2 {
  font-size: clamp(1.55rem, 2.6vw, 2.15rem);
}

h3 {
  margin: 0 0 14px;
  font-family: var(--font-serif);
  font-size: clamp(1.35rem, 2.2vw, 1.75rem);
  font-weight: 660;
  line-height: 1.2;
  color: var(--ink);
}

.sd-lead,
.sd-prose,
.sd-headline,
.sd-note-text {
  margin: 0 0 14px;
  max-width: 64ch;
  line-height: 1.6;
  color: var(--ink-soft);
}

.sd-headline {
  font-size: 1.06rem;
  font-weight: 600;
  color: var(--accent-text);
}

.sd-hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 22px;
}

.sd-summary-panel {
  padding: 24px;
  border-radius: 14px;
  border: 1px solid var(--rule-strong);
  background: var(--surface);
}

.sd-summary-metrics {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin: 12px 0 16px;
}

.sd-mini-stat {
  padding: 12px 14px;
  border-radius: 10px;
  border: 1px solid var(--rule);
  background: var(--surface-2);
}

.sd-mini-label {
  display: block;
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--ink-muted);
}

.sd-mini-value {
  display: block;
  margin-top: 4px;
  font-family: var(--font-serif);
  font-size: 1.25rem;
  color: var(--ink);
}

.sd-summary-note {
  margin: 0;
  font-size: 0.88rem;
  line-height: 1.6;
  color: var(--ink-muted);
  max-width: 60ch;
}

.sd-section {
  padding: 64px 0;
  border-top: 1px solid var(--rule);
  background: var(--bg);
}

.sd-section-alt {
  background: var(--bg-elev);
}

.sd-section-head {
  margin-bottom: 28px;
}

.sd-stage-header {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 20px;
}

.sd-deck-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 22px;
}

.sd-slide-card {
  padding: 28px;
  border-radius: 16px;
  border: 1px solid var(--rule-strong);
  border-top: 4px solid var(--accent);
  background: var(--surface);
}

.sd-slide-meta-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.sd-slide-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.sd-pill {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border-radius: 6px;
  border: 1px solid var(--rule-strong);
  background: var(--surface-2);
  color: var(--ink);
  font-family: var(--font-mono);
  font-size: 0.76rem;
  font-weight: 600;
}

.sd-pill-stage {
  background: var(--accent-tint);
  border-color: var(--accent);
  color: var(--ink);
}

.sd-slide-body-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
  gap: 24px;
  align-items: start;
}

.sd-slide-narrative,
.sd-slide-visual-col {
  min-width: 0;
}

.sd-bullets {
  margin: 0 0 20px;
  padding: 16px 20px 16px 34px;
  border-radius: 12px;
  border: 1px solid var(--rule);
  background: var(--surface-2);
  color: var(--ink);
}

.sd-bullets li {
  max-width: 60ch;
  line-height: 1.6;
  margin-bottom: 8px;
}

.sd-bullets li:last-child {
  margin-bottom: 0;
}

.sd-reveal-box {
  padding: 18px;
  border-radius: 12px;
  border: 1px solid var(--rule);
  background: var(--bg-elev);
}

.sd-reveal-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 12px;
}

.sd-reveal-controls {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.sd-reveal-list {
  margin: 0;
  padding-left: 20px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.sd-reveal-item {
  padding: 8px 12px;
  border-radius: 8px;
  border: 1px solid var(--rule);
  background: var(--surface);
  color: var(--ink);
  line-height: 1.6;
}

.sd-reveal-item.is-locked {
  color: var(--ink-muted);
  border-style: dashed;
}

.sd-metrics-col {
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
}

.sd-metric-card {
  padding: 16px 18px;
  border-radius: 12px;
  border: 1px solid var(--rule);
  border-left: 4px solid var(--accent);
  background: var(--surface-2);
}

.sd-metric-label {
  display: block;
  font-family: var(--font-mono);
  font-size: 0.76rem;
  text-transform: uppercase;
  color: var(--ink-muted);
}

.sd-metric-value {
  display: block;
  margin: 4px 0;
  font-family: var(--font-serif);
  font-size: 1.6rem;
  font-weight: 700;
  color: var(--ink);
}

.sd-metric-unit {
  display: block;
  font-size: 0.86rem;
  color: var(--accent-text);
}

.sd-diagram-panel {
  margin-bottom: 14px;
  padding: 16px;
  border-radius: 12px;
  border: 1px solid var(--rule-strong);
  background: var(--surface-2);
}

.sd-diagram-controls {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  margin-bottom: 12px;
}

.sd-diagram-svg-host {
  width: 100%;
  overflow: hidden;
}

.sd-diagram-status {
  margin: 10px 0 0;
  font-family: var(--font-mono);
  font-size: 0.82rem;
  line-height: 1.5;
  color: var(--ink-muted);
}

/* Pure CSS-class-driven SVG palette (no inline style attributes) */
.sd-svg-root {
  width: 100%;
  height: auto;
  display: block;
}

.sd-svg-bg {
  fill: var(--surface);
  stroke: var(--rule);
  stroke-width: 1;
}

.sd-svg-track {
  fill: var(--bg-elev);
  stroke: var(--rule);
  stroke-width: 1;
}

.sd-svg-node {
  fill: var(--surface);
  stroke: var(--rule-strong);
  stroke-width: 1.5;
  cursor: pointer;
}

.sd-svg-node:hover,
.sd-svg-node.is-active {
  stroke: var(--accent);
  stroke-width: 2.5;
}

.sd-svg-bar-ok {
  fill: var(--accent-fill);
}

.sd-svg-bar-muted {
  fill: var(--ink-muted);
}

.sd-svg-bar-warn {
  fill: var(--teal-fill);
}

.sd-svg-pill-diverge {
  fill: var(--accent-fill);
}

.sd-svg-pill-crystallize {
  fill: var(--teal-fill);
}

.sd-svg-pill-text {
  fill: #FFFFFF;
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 700;
}

.sd-svg-line-floor {
  stroke: var(--amber-text);
  stroke-width: 2;
  stroke-dasharray: 4 3;
}

.sd-svg-line-ceiling {
  stroke: var(--teal-text);
  stroke-width: 2;
  stroke-dasharray: 4 3;
}

.sd-svg-curve {
  fill: none;
  stroke: var(--accent-text);
  stroke-width: 2.5;
}

.sd-svg-text {
  fill: var(--ink);
  font-family: var(--font-sans);
  font-size: 12px;
  font-weight: 600;
}

.sd-svg-subtext {
  fill: var(--ink-muted);
  font-family: var(--font-mono);
  font-size: 11px;
}

.sd-svg-accent-text {
  fill: var(--accent-text);
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 700;
}

.sd-slide-nav-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  margin-top: 22px;
  padding-top: 18px;
  border-top: 1px solid var(--rule);
}

.sd-nav-buttons,
.sd-slide-dots {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.sd-dot-btn {
  padding: 6px 10px;
  font-family: var(--font-mono);
  font-size: 0.78rem;
}

.sd-notes-drawer {
  margin-top: 18px;
  padding: 12px 16px;
  border-radius: 10px;
  border: 1px solid var(--rule);
  background: var(--bg-elev);
}

.sd-notes-summary {
  cursor: pointer;
  font-family: var(--font-mono);
  font-size: 0.84rem;
  font-weight: 600;
  color: var(--ink);
  min-height: 44px;
  display: flex;
  align-items: center;
}

.sd-download-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}

.sd-download-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 12px;
  padding: 20px;
  border-radius: 12px;
  border: 1px solid var(--rule-strong);
  background: var(--surface);
}

.sd-download-title {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 1.15rem;
  color: var(--ink);
}

.sd-download-meta {
  margin: 0;
  font-family: var(--font-mono);
  font-size: 0.78rem;
  color: var(--ink-muted);
}

.sd-invariants-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.sd-inv-pill {
  display: inline-flex;
  align-items: center;
  padding: 8px 12px;
  border-radius: 8px;
  border: 1px solid var(--rule-strong);
  background: var(--surface);
  color: var(--ink);
  font-family: var(--font-mono);
  font-size: 0.8rem;
}

.sd-footer {
  padding: 28px 0;
  border-top: 1px solid var(--rule);
  background: var(--bg);
}

.sd-footer-inner p {
  margin: 0;
  font-family: var(--font-mono);
  font-size: 0.8rem;
  color: var(--ink-muted);
}

@media (max-width: 960px) {
  .sd-hero-grid,
  .sd-slide-body-grid {
    grid-template-columns: 1fr;
  }
  .sd-download-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .sd-shell {
    padding: 0 16px;
  }
  .sd-slide-card {
    padding: 18px;
  }
  .sd-download-grid {
    grid-template-columns: 1fr;
  }
}
"""

SLIDES_JS = """(function () {
  "use strict";

  var SVG_NS = "http://www.w3.org/2000/svg";
  var manifest = null;
  var activeDeckIndex = 0;
  var activeSlideIndex = 0;
  var revealedCount = 0;
  var bandpassFloor = 0.06;
  var bandpassCeiling = 0.22;
  var activeTrajectoryStep = 0;
  var userLockedAura = false;

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (text !== undefined && text !== null) {
      node.textContent = String(text);
    }
    return node;
  }

  function svgEl(tag, attrs, text) {
    var node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      var keys = Object.keys(attrs);
      for (var i = 0; i < keys.length; i += 1) {
        var k = keys[i];
        node.setAttribute(k, String(attrs[k]));
      }
    }
    if (text !== undefined && text !== null) {
      node.textContent = String(text);
    }
    return node;
  }

  function clearNode(node) {
    while (node && node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function applyTheme(theme) {
    var next = theme === "vellum" ? "vellum" : "nocturnal";
    document.body.setAttribute("data-theme", next);
    var btn = document.getElementById("themeToggleBtn");
    if (btn) {
      btn.textContent = next === "vellum" ? "Theme: Daylight Vellum" : "Theme: Nocturnal";
      btn.setAttribute("aria-pressed", next === "vellum" ? "true" : "false");
    }
  }

  function applyAura(aura) {
    var allowed = ["ruby", "aqua", "gold", "mint", "orchid", "rose"];
    var next = allowed.indexOf(aura) >= 0 ? aura : "ruby";
    document.body.setAttribute("data-aura", next);
    var buttons = document.querySelectorAll("[data-aura-pick]");
    for (var i = 0; i < buttons.length; i += 1) {
      var b = buttons[i];
      var match = b.getAttribute("data-aura-pick") === next;
      b.classList.toggle("is-active", match);
      b.setAttribute("aria-pressed", match ? "true" : "false");
    }
  }

  function bindThemeAndAura() {
    var themeBtn = document.getElementById("themeToggleBtn");
    if (themeBtn) {
      themeBtn.addEventListener("click", function () {
        var cur = document.body.getAttribute("data-theme") || "nocturnal";
        applyTheme(cur === "nocturnal" ? "vellum" : "nocturnal");
      });
    }
    var auraBtns = document.querySelectorAll("[data-aura-pick]");
    for (var i = 0; i < auraBtns.length; i += 1) {
      auraBtns[i].addEventListener("click", function () {
        userLockedAura = true;
        applyAura(this.getAttribute("data-aura-pick"));
      });
    }
  }

  function jumpToDeckSlug(slug) {
    if (!manifest || !manifest.decks) {
      return;
    }
    for (var i = 0; i < manifest.decks.length; i += 1) {
      if (manifest.decks[i].slug === slug || manifest.decks[i].area_id === slug) {
        selectDeck(i);
        return;
      }
    }
  }

  function renderBandpassDiagram(diag, controlsEl, svgHost, statusEl) {
    clearNode(controlsEl);
    clearNode(svgHost);

    var floorDown = el("button", "sd-btn sd-btn-quiet", "Floor -0.02");
    var floorUp = el("button", "sd-btn sd-btn-quiet", "Floor +0.02");
    var ceilDown = el("button", "sd-btn sd-btn-quiet", "Ceiling -0.02");
    var ceilUp = el("button", "sd-btn sd-btn-quiet", "Ceiling +0.02");
    var resetBtn = el("button", "sd-btn sd-btn-ghost", "Reset Window");

    floorDown.type = "button";
    floorUp.type = "button";
    ceilDown.type = "button";
    ceilUp.type = "button";
    resetBtn.type = "button";

    floorDown.addEventListener("click", function () {
      bandpassFloor = Math.max(0.02, Number((bandpassFloor - 0.02).toFixed(2)));
      if (bandpassFloor >= bandpassCeiling) {
        bandpassFloor = Number((bandpassCeiling - 0.02).toFixed(2));
      }
      renderBandpassDiagram(diag, controlsEl, svgHost, statusEl);
    });
    floorUp.addEventListener("click", function () {
      bandpassFloor = Math.min(Number((bandpassCeiling - 0.02).toFixed(2)), Number((bandpassFloor + 0.02).toFixed(2)));
      renderBandpassDiagram(diag, controlsEl, svgHost, statusEl);
    });
    ceilDown.addEventListener("click", function () {
      bandpassCeiling = Math.max(Number((bandpassFloor + 0.02).toFixed(2)), Number((bandpassCeiling - 0.02).toFixed(2)));
      renderBandpassDiagram(diag, controlsEl, svgHost, statusEl);
    });
    ceilUp.addEventListener("click", function () {
      bandpassCeiling = Math.min(0.24, Number((bandpassCeiling + 0.02).toFixed(2)));
      renderBandpassDiagram(diag, controlsEl, svgHost, statusEl);
    });
    resetBtn.addEventListener("click", function () {
      bandpassFloor = Number(diag.floor_default || 0.06);
      bandpassCeiling = Number(diag.ceiling_default || 0.22);
      renderBandpassDiagram(diag, controlsEl, svgHost, statusEl);
    });

    controlsEl.appendChild(floorDown);
    controlsEl.appendChild(floorUp);
    controlsEl.appendChild(ceilDown);
    controlsEl.appendChild(ceilUp);
    controlsEl.appendChild(resetBtn);

    var svg = svgEl("svg", {
      viewBox: "0 0 640 320",
      class: "sd-svg-root",
      role: "img",
      "aria-label": "Mesoscopic bandpass threshold chart"
    });
    svg.appendChild(svgEl("rect", { x: 4, y: 4, width: 632, height: 312, rx: 10, class: "sd-svg-bg" }));
    svg.appendChild(svgEl("text", { x: 20, y: 28, class: "sd-svg-accent-text" },
      "BANDPASS WINDOW | FLOOR " + bandpassFloor.toFixed(2) + " | CEILING " + bandpassCeiling.toFixed(2)));

    var chartX = 210;
    var chartW = 340;
    var maxScale = 0.25;
    var bars = diag.bars || [];
    var surviving = 0;
    var capped = 0;
    var kBand = 0;
    var tailLeak = 0;

    var floorX = chartX + (bandpassFloor / maxScale) * chartW;
    var ceilX = chartX + (bandpassCeiling / maxScale) * chartW;

    for (var i = 0; i < bars.length; i += 1) {
      var bar = bars[i];
      var y = 48 + i * 31;
      var w = Number(bar.weight || 0);
      var inWindow = w > bandpassFloor;
      var isCapped = w > bandpassCeiling;
      if (inWindow) {
        surviving += 1;
      } else {
        tailLeak += w;
      }
      if (isCapped) {
        capped += 1;
      }
      kBand += Math.max(0, Math.min(w, bandpassCeiling) - bandpassFloor);

      var labelShort = String(bar.short_label || bar.label || "");
      svg.appendChild(svgEl("text", { x: 20, y: y + 15, class: "sd-svg-text" }, labelShort));
      svg.appendChild(svgEl("rect", { x: chartX, y: y + 2, width: chartW, height: 18, rx: 4, class: "sd-svg-track" }));

      var barW = Math.max(4, Math.min(chartW, (w / maxScale) * chartW));
      var barCls = !inWindow ? "sd-svg-bar-muted" : (isCapped ? "sd-svg-bar-warn" : "sd-svg-bar-ok");
      var barNode = svgEl("rect", { x: chartX, y: y + 2, width: barW, height: 18, rx: 4, class: barCls });
      (function (targetId) {
        barNode.addEventListener("click", function () {
          jumpToDeckSlug(targetId);
        });
      }(bar.id));
      svg.appendChild(barNode);

      svg.appendChild(svgEl("text", { x: chartX + chartW + 10, y: y + 15, class: "sd-svg-subtext" }, w.toFixed(3)));
    }

    svg.appendChild(svgEl("line", { x1: floorX, y1: 42, x2: floorX, y2: 298, class: "sd-svg-line-floor" }));
    svg.appendChild(svgEl("text", { x: floorX - 18, y: 309, class: "sd-svg-subtext" }, "Floor"));
    svg.appendChild(svgEl("line", { x1: ceilX, y1: 42, x2: ceilX, y2: 298, class: "sd-svg-line-ceiling" }));
    svg.appendChild(svgEl("text", { x: ceilX - 22, y: 309, class: "sd-svg-subtext" }, "Ceiling"));

    svgHost.appendChild(svg);
    statusEl.textContent = "Surviving: " + surviving + "/" + bars.length +
      " | Capped: " + capped +
      " | Bandpass Mass: " + kBand.toFixed(4) +
      " | Tail Leak: " + (tailLeak * 100).toFixed(1) + "% (click any bar to open deck)";
  }

  function renderTrajectoryDiagram(diag, controlsEl, svgHost, statusEl) {
    clearNode(controlsEl);
    clearNode(svgHost);
    var steps = diag.steps || [];
    if (activeTrajectoryStep >= steps.length) {
      activeTrajectoryStep = 0;
    }

    for (var i = 0; i < steps.length; i += 1) {
      var st = steps[i];
      var btn = el("button", "sd-btn sd-btn-quiet", "Step " + st.step);
      btn.type = "button";
      if (i === activeTrajectoryStep) {
        btn.classList.add("is-active");
      }
      (function (idx) {
        btn.addEventListener("click", function () {
          activeTrajectoryStep = idx;
          renderTrajectoryDiagram(diag, controlsEl, svgHost, statusEl);
        });
      }(i));
      controlsEl.appendChild(btn);
    }

    var svg = svgEl("svg", {
      viewBox: "0 0 640 300",
      class: "sd-svg-root",
      role: "img",
      "aria-label": "Diverge to Crystallize closed-loop trajectory"
    });
    svg.appendChild(svgEl("rect", { x: 4, y: 4, width: 632, height: 292, rx: 10, class: "sd-svg-bg" }));
    svg.appendChild(svgEl("text", { x: 20, y: 28, class: "sd-svg-accent-text" },
      "CLOSED-LOOP TRAJECTORY | BRIDGE STEP " + diag.t_bridge + " | HORIZON " + diag.t_horizon));

    var n = Math.max(1, steps.length);
    var gap = 10;
    var cardW = Math.floor((600 - gap * (n - 1)) / n);
    var pts = [];

    for (var j = 0; j < steps.length; j += 1) {
      var item = steps[j];
      var x = 20 + j * (cardW + gap);
      var y = 48;
      var h = 156;
      var isSel = j === activeTrajectoryStep;
      var isCryst = item.stage === "crystallize";

      var card = svgEl("rect", {
        x: x,
        y: y,
        width: cardW,
        height: h,
        rx: 8,
        class: isSel ? "sd-svg-node is-active" : "sd-svg-node"
      });
      (function (idx) {
        card.addEventListener("click", function () {
          activeTrajectoryStep = idx;
          renderTrajectoryDiagram(diag, controlsEl, svgHost, statusEl);
        });
      }(j));
      svg.appendChild(card);

      svg.appendChild(svgEl("rect", {
        x: x + 4,
        y: y + 4,
        width: cardW - 8,
        height: 24,
        rx: 5,
        class: isCryst ? "sd-svg-pill-crystallize" : "sd-svg-pill-diverge"
      }));
      svg.appendChild(svgEl("text", { x: x + 10, y: y + 20, class: "sd-svg-pill-text" },
        "S" + item.step + " " + (isCryst ? "CRYST" : "DIV")));

      svg.appendChild(svgEl("text", { x: x + 10, y: y + 48, class: "sd-svg-text" },
        String(item.sub_stage || "").toUpperCase()));
      svg.appendChild(svgEl("text", { x: x + 10, y: y + 74, class: "sd-svg-subtext" },
        "Ceil " + Number(item.ceiling || 0).toFixed(2)));
      svg.appendChild(svgEl("text", { x: x + 10, y: y + 96, class: "sd-svg-subtext" },
        "Floor " + Number(item.floor || 0).toFixed(2)));
      svg.appendChild(svgEl("text", { x: x + 10, y: y + 118, class: "sd-svg-subtext" },
        "Surv " + Number(item.surviving || 0)));
      svg.appendChild(svgEl("text", { x: x + 10, y: y + 140, class: "sd-svg-subtext" },
        item.abstain ? "ABSTAIN" : "PROCEED"));

      var cx = x + cardW / 2;
      var cy = 276 - Math.min(1, Number(item.ceiling || 0)) * 52;
      pts.push(cx.toFixed(1) + "," + cy.toFixed(1));
    }

    svg.appendChild(svgEl("rect", { x: 20, y: 214, width: 600, height: 70, rx: 8, class: "sd-svg-track" }));
    svg.appendChild(svgEl("text", { x: 30, y: 232, class: "sd-svg-subtext" }, "Ceiling Schedule (0.25 -> 1.00)"));
    if (pts.length > 1) {
      svg.appendChild(svgEl("polyline", { points: pts.join(" "), class: "sd-svg-curve" }));
    }

    svgHost.appendChild(svg);
    var cur = steps[activeTrajectoryStep] || {};
    statusEl.textContent = "Step " + cur.step + " (" + cur.stage + " / " + cur.sub_stage +
      "): Ceiling=" + Number(cur.ceiling || 0).toFixed(3) +
      " | Floor=" + Number(cur.floor || 0).toFixed(3) +
      " | Surviving=" + cur.surviving +
      " | Gate=" + (cur.abstain ? "ABSTAIN_AND_WIDEN" : "PROCEED");
  }

  function hexPoints(cx, cy, r) {
    var pts = [];
    for (var i = 0; i < 6; i += 1) {
      var ang = (Math.PI / 180) * (60 * i);
      var px = cx + r * Math.cos(ang);
      var py = cy + r * Math.sin(ang);
      pts.push(px.toFixed(1) + "," + py.toFixed(1));
    }
    return pts.join(" ");
  }

  function renderHoneycombDiagram(diag, controlsEl, svgHost, statusEl) {
    clearNode(controlsEl);
    clearNode(svgHost);

    var svg = svgEl("svg", {
      viewBox: "0 0 640 340",
      class: "sd-svg-root",
      role: "img",
      "aria-label": "Nine-Sister hexagonal honeycomb council"
    });
    svg.appendChild(svgEl("rect", { x: 4, y: 4, width: 632, height: 332, rx: 10, class: "sd-svg-bg" }));
    svg.appendChild(svgEl("text", { x: 20, y: 28, class: "sd-svg-accent-text" },
      "9-SISTER HONEYCOMB COUNCIL | CLICK ANY HEX CELL TO OPEN DECK"));

    var nodes = diag.nodes || [];
    var originX = 320;
    var originY = 178;
    var hexR = 46;

    for (var i = 0; i < nodes.length; i += 1) {
      var nd = nodes[i];
      var q = Number(nd.q || 0);
      var r = Number(nd.r || 0);
      var cx = originX + hexR * 1.62 * q;
      var cy = originY + hexR * Math.sqrt(3) * (r + q / 2.0) * 0.96;

      var poly = svgEl("polygon", {
        points: hexPoints(cx, cy, hexR - 3),
        class: nd.id === "zoe" ? "sd-svg-node is-active" : "sd-svg-node"
      });
      (function (nodeObj) {
        poly.addEventListener("click", function () {
          jumpToDeckSlug(nodeObj.deck_slug);
        });
        poly.addEventListener("mouseenter", function () {
          statusEl.textContent = nodeObj.name + " (" + nodeObj.q + ", " + nodeObj.r + ") | " +
            nodeObj.role + " -> " + nodeObj.area_title;
        });
      }(nd));

      svg.appendChild(poly);
      svg.appendChild(svgEl("text", { x: cx, y: cy - 4, "text-anchor": "middle", class: "sd-svg-text" }, nd.name));
      svg.appendChild(svgEl("text", { x: cx, y: cy + 14, "text-anchor": "middle", class: "sd-svg-subtext" },
        String(nd.signet || "").toUpperCase()));
    }

    svgHost.appendChild(svg);
    statusEl.textContent = "Zoe (0, 0) sits at center; outer ring maps eight Sisters directly to their led decks.";
  }

  function renderAreaPipelineDiagram(diag, controlsEl, svgHost, statusEl) {
    clearNode(controlsEl);
    clearNode(svgHost);

    var stages = (diag.stages || []).slice(0, 4);
    var isFour = stages.length === 4;
    var vbHeight = isFour ? 344 : 300;
    var svg = svgEl("svg", {
      viewBox: "0 0 640 " + vbHeight,
      class: "sd-svg-root",
      role: "img",
      "aria-label": "Area verification pipeline and preserved negative controls"
    });
    svg.appendChild(svgEl("rect", { x: 4, y: 4, width: 632, height: vbHeight - 8, rx: 10, class: "sd-svg-bg" }));
    svg.appendChild(svgEl("text", { x: 20, y: 28, class: "sd-svg-accent-text" },
      "VERIFICATION PIPELINE | LEAD: " + String(diag.sister || "").toUpperCase()));

    if (isFour) {
      var colGap = 16;
      var rowGap = 12;
      var gridCardW = 292;
      var gridCardH = 92;
      for (var i4 = 0; i4 < stages.length; i4 += 1) {
        var st4 = stages[i4];
        var col = i4 % 2;
        var row = Math.floor(i4 / 2);
        var x4 = 20 + col * (gridCardW + colGap);
        var y4 = 44 + row * (gridCardH + rowGap);
        svg.appendChild(svgEl("rect", { x: x4, y: y4, width: gridCardW, height: gridCardH, rx: 8, class: "sd-svg-node" }));
        svg.appendChild(svgEl("rect", { x: x4 + 4, y: y4 + 4, width: gridCardW - 8, height: 20, rx: 4, class: "sd-svg-pill-diverge" }));
        svg.appendChild(svgEl("text", { x: x4 + 10, y: y4 + 18, class: "sd-svg-pill-text" }, "STAGE " + (i4 + 1)));
        svg.appendChild(svgEl("text", { x: x4 + 10, y: y4 + 42, class: "sd-svg-text" },
          String(st4.short_label || st4.label || "")));
        svg.appendChild(svgEl("text", { x: x4 + 10, y: y4 + 62, class: "sd-svg-accent-text" },
          String(st4.metric_value || "")));
        svg.appendChild(svgEl("text", { x: x4 + 10, y: y4 + 80, class: "sd-svg-subtext" },
          String(st4.metric_label || "").slice(0, 38)));
      }
      svg.appendChild(svgEl("rect", { x: 20, y: 252, width: 600, height: 76, rx: 8, class: "sd-svg-track" }));
      svg.appendChild(svgEl("text", { x: 32, y: 274, class: "sd-svg-accent-text" }, "PRESERVED NEGATIVE CONTROLS"));
      var ncs4 = diag.negative_controls || [];
      for (var j4 = 0; j4 < Math.min(2, ncs4.length); j4 += 1) {
        svg.appendChild(svgEl("text", { x: 32, y: 296 + j4 * 20, class: "sd-svg-subtext" },
          String(ncs4[j4] || "").slice(0, 82)));
      }
    } else {
      var n = Math.max(1, stages.length);
      var gap = 14;
      var cardW = Math.floor((600 - gap * (n - 1)) / n);

      for (var i = 0; i < stages.length; i += 1) {
        var st = stages[i];
        var x = 20 + i * (cardW + gap);
        var y = 46;
        svg.appendChild(svgEl("rect", { x: x, y: y, width: cardW, height: 138, rx: 8, class: "sd-svg-node" }));
        svg.appendChild(svgEl("rect", { x: x + 4, y: y + 4, width: cardW - 8, height: 22, rx: 4, class: "sd-svg-pill-diverge" }));
        svg.appendChild(svgEl("text", { x: x + 10, y: y + 19, class: "sd-svg-pill-text" }, "STAGE " + (i + 1)));
        svg.appendChild(svgEl("text", { x: x + 10, y: y + 50, class: "sd-svg-text" },
          String(st.short_label || st.label || "")));
        svg.appendChild(svgEl("text", { x: x + 10, y: y + 84, class: "sd-svg-accent-text" },
          String(st.metric_value || "")));
        svg.appendChild(svgEl("text", { x: x + 10, y: y + 114, class: "sd-svg-subtext" },
          String(st.metric_label || "").slice(0, 26)));
      }

      svg.appendChild(svgEl("rect", { x: 20, y: 202, width: 600, height: 78, rx: 8, class: "sd-svg-track" }));
      svg.appendChild(svgEl("text", { x: 32, y: 224, class: "sd-svg-accent-text" }, "PRESERVED NEGATIVE CONTROLS"));
      var ncs = diag.negative_controls || [];
      for (var j = 0; j < Math.min(2, ncs.length); j += 1) {
        svg.appendChild(svgEl("text", { x: 32, y: 246 + j * 20, class: "sd-svg-subtext" },
          String(ncs[j] || "").slice(0, 82)));
      }
    }

    svgHost.appendChild(svg);
    statusEl.textContent = "All pipeline stages trace to verified monorepo contracts with preserved negative controls.";
  }

  function renderRevealSteps(slide) {
    var listEl = document.getElementById("revealStepsList");
    var liveEl = document.getElementById("revealLiveRegion");
    if (!listEl) {
      return;
    }
    clearNode(listEl);
    var steps = slide.reveal_steps || [];
    for (var i = 0; i < steps.length; i += 1) {
      var unlocked = i < revealedCount;
      var li = el("li", unlocked ? "sd-reveal-item" : "sd-reveal-item is-locked");
      li.textContent = unlocked ? steps[i] : "Step " + (i + 1) + " locked (press Reveal Next or key R)";
      listEl.appendChild(li);
    }
    if (liveEl) {
      if (revealedCount > 0 && revealedCount <= steps.length) {
        liveEl.textContent = "Revealed step " + revealedCount + " of " + steps.length + ": " + steps[revealedCount - 1];
      } else if (revealedCount === 0) {
        liveEl.textContent = "Progressive reveal reset for " + slide.title;
      }
    }
  }

  function renderActiveSlide() {
    if (!manifest || !manifest.decks || !manifest.decks.length) {
      return;
    }
    var deck = manifest.decks[activeDeckIndex];
    var slides = deck.slides || [];
    if (activeSlideIndex < 0) {
      activeSlideIndex = 0;
    }
    if (activeSlideIndex >= slides.length) {
      activeSlideIndex = slides.length - 1;
    }
    var slide = slides[activeSlideIndex];

    var deckKicker = document.getElementById("activeDeckKicker");
    if (deckKicker) {
      deckKicker.textContent = String(deck.title || "").toUpperCase() + " | DECK " + String(deck.order).padStart(2, "0");
    }
    var dlBtn = document.getElementById("activeDeckDownload");
    if (dlBtn) {
      dlBtn.setAttribute("href", "./decks/" + deck.pptx_filename);
      dlBtn.textContent = "Download " + deck.pptx_filename;
    }

    document.getElementById("slideKicker").textContent = slide.kicker || "";
    document.getElementById("slideStageBadge").textContent =
      (slide.trajectory_stage === "crystallize" ? "Crystallize" : "Diverge") +
      " / " +
      String(slide.trajectory_sub_stage || "").toUpperCase();
    document.getElementById("slideCounter").textContent =
      String(slide.index).padStart(2, "0") + " / " + String(deck.slide_count).padStart(2, "0");
    document.getElementById("slideTitle").textContent = slide.title || "";
    document.getElementById("slideHeadline").textContent = slide.headline || "";
    document.getElementById("slideProse").textContent = slide.prose || "";

    var bulletsEl = document.getElementById("slideBullets");
    clearNode(bulletsEl);
    var bullets = slide.bullets || [];
    for (var i = 0; i < bullets.length; i += 1) {
      bulletsEl.appendChild(el("li", "", bullets[i]));
    }

    var metricsEl = document.getElementById("slideMetrics");
    clearNode(metricsEl);
    var metrics = slide.metrics || [];
    for (var j = 0; j < metrics.length; j += 1) {
      var met = metrics[j];
      var card = el("div", "sd-metric-card");
      card.appendChild(el("span", "sd-metric-label", met.label || ""));
      card.appendChild(el("strong", "sd-metric-value", met.value || ""));
      card.appendChild(el("span", "sd-metric-unit", met.unit || ""));
      metricsEl.appendChild(card);
    }

    var diagPanel = document.getElementById("diagramPanel");
    var diagControls = document.getElementById("diagramControls");
    var diagHost = document.getElementById("diagramSvgHost");
    var diagStatus = document.getElementById("diagramStatus");
    if (slide.diagram_type && slide.diagram_type !== "none") {
      diagPanel.removeAttribute("hidden");
      if (slide.diagram_type === "bandpass") {
        renderBandpassDiagram(slide.diagram_data || {}, diagControls, diagHost, diagStatus);
      } else if (slide.diagram_type === "trajectory") {
        renderTrajectoryDiagram(slide.diagram_data || {}, diagControls, diagHost, diagStatus);
      } else if (slide.diagram_type === "honeycomb") {
        renderHoneycombDiagram(slide.diagram_data || {}, diagControls, diagHost, diagStatus);
      } else if (slide.diagram_type === "area-pipeline") {
        renderAreaPipelineDiagram(slide.diagram_data || {}, diagControls, diagHost, diagStatus);
      }
    } else {
      diagPanel.setAttribute("hidden", "");
      clearNode(diagControls);
      clearNode(diagHost);
      diagStatus.textContent = "";
    }

    renderRevealSteps(slide);

    document.getElementById("slideNotes").textContent = slide.speaker_notes || "";

    var dotsEl = document.getElementById("slideDots");
    clearNode(dotsEl);
    for (var k = 0; k < slides.length; k += 1) {
      var dot = el("button", k === activeSlideIndex ? "sd-dot-btn is-active" : "sd-dot-btn", String(k + 1));
      dot.type = "button";
      dot.setAttribute("aria-label", "Go to slide " + (k + 1));
      dot.setAttribute("aria-current", k === activeSlideIndex ? "true" : "false");
      (function (idx) {
        dot.addEventListener("click", function () {
          activeSlideIndex = idx;
          revealedCount = 0;
          renderActiveSlide();
        });
      }(k));
      dotsEl.appendChild(dot);
    }

    var tabButtons = document.querySelectorAll("#deckTabList [role='tab']");
    for (var t = 0; t < tabButtons.length; t += 1) {
      var isCur = t === activeDeckIndex;
      tabButtons[t].classList.toggle("is-active", isCur);
      tabButtons[t].setAttribute("aria-selected", isCur ? "true" : "false");
    }
  }

  function selectDeck(index) {
    if (!manifest || !manifest.decks || !manifest.decks[index]) {
      return;
    }
    activeDeckIndex = index;
    activeSlideIndex = 0;
    revealedCount = 0;
    activeTrajectoryStep = 0;
    if (!userLockedAura) {
      applyAura(manifest.decks[index].accent_token || "ruby");
    }
    renderActiveSlide();
  }

  function renderDeckTabsAndDownloads() {
    var tabList = document.getElementById("deckTabList");
    var dlGrid = document.getElementById("downloadGrid");
    clearNode(tabList);
    clearNode(dlGrid);

    var decks = manifest.decks || [];
    for (var i = 0; i < decks.length; i += 1) {
      var deck = decks[i];
      var tab = el("button", i === 0 ? "sd-tab-btn is-active" : "sd-tab-btn",
        String(deck.order).padStart(2, "0") + " " + deck.title);
      tab.type = "button";
      tab.setAttribute("role", "tab");
      tab.setAttribute("aria-selected", i === 0 ? "true" : "false");
      (function (idx) {
        tab.addEventListener("click", function () {
          selectDeck(idx);
        });
      }(i));
      tabList.appendChild(tab);

      var card = el("article", "sd-download-card");
      card.appendChild(el("p", "sd-kicker",
        "DECK " + String(deck.order).padStart(2, "0") + " | " + deck.slide_count + " SLIDES"));
      card.appendChild(el("h3", "sd-download-title", deck.title));
      card.appendChild(el("p", "sd-download-meta",
        "Lead: " + String(deck.sister_lead && deck.sister_lead.name ? deck.sister_lead.name : "").toUpperCase() +
        " | Accent: " + String(deck.accent_token || "").toUpperCase()));
      var link = el("a", "sd-btn sd-btn-ghost", "Download " + deck.pptx_filename);
      link.setAttribute("href", "./decks/" + deck.pptx_filename);
      link.setAttribute("download", "");
      card.appendChild(link);
      dlGrid.appendChild(card);
    }
  }

  function bindNavigation() {
    document.getElementById("firstSlideBtn").addEventListener("click", function () {
      activeSlideIndex = 0;
      revealedCount = 0;
      renderActiveSlide();
    });
    document.getElementById("prevSlideBtn").addEventListener("click", function () {
      if (activeSlideIndex > 0) {
        activeSlideIndex -= 1;
        revealedCount = 0;
        renderActiveSlide();
      }
    });
    document.getElementById("nextSlideBtn").addEventListener("click", function () {
      var deck = manifest && manifest.decks ? manifest.decks[activeDeckIndex] : null;
      if (deck && activeSlideIndex < deck.slides.length - 1) {
        activeSlideIndex += 1;
        revealedCount = 0;
        renderActiveSlide();
      }
    });
    document.getElementById("lastSlideBtn").addEventListener("click", function () {
      var deck = manifest && manifest.decks ? manifest.decks[activeDeckIndex] : null;
      if (deck) {
        activeSlideIndex = deck.slides.length - 1;
        revealedCount = 0;
        renderActiveSlide();
      }
    });
    document.getElementById("revealNextBtn").addEventListener("click", function () {
      var deck = manifest && manifest.decks ? manifest.decks[activeDeckIndex] : null;
      var slide = deck ? deck.slides[activeSlideIndex] : null;
      if (slide && revealedCount < (slide.reveal_steps || []).length) {
        revealedCount += 1;
        renderRevealSteps(slide);
      }
    });
    document.getElementById("revealAllBtn").addEventListener("click", function () {
      var deck = manifest && manifest.decks ? manifest.decks[activeDeckIndex] : null;
      var slide = deck ? deck.slides[activeSlideIndex] : null;
      if (slide) {
        revealedCount = (slide.reveal_steps || []).length;
        renderRevealSteps(slide);
      }
    });
    document.getElementById("revealResetBtn").addEventListener("click", function () {
      var deck = manifest && manifest.decks ? manifest.decks[activeDeckIndex] : null;
      var slide = deck ? deck.slides[activeSlideIndex] : null;
      if (slide) {
        revealedCount = 0;
        renderRevealSteps(slide);
      }
    });

    document.addEventListener("keydown", function (ev) {
      var tag = ev.target && ev.target.tagName ? ev.target.tagName.toUpperCase() : "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") {
        return;
      }
      var deck = manifest && manifest.decks ? manifest.decks[activeDeckIndex] : null;
      if (!deck) {
        return;
      }
      if (ev.key === "ArrowRight") {
        ev.preventDefault();
        if (activeSlideIndex < deck.slides.length - 1) {
          activeSlideIndex += 1;
          revealedCount = 0;
          renderActiveSlide();
        }
      } else if (ev.key === "ArrowLeft") {
        ev.preventDefault();
        if (activeSlideIndex > 0) {
          activeSlideIndex -= 1;
          revealedCount = 0;
          renderActiveSlide();
        }
      } else if (ev.key === "Home") {
        ev.preventDefault();
        activeSlideIndex = 0;
        revealedCount = 0;
        renderActiveSlide();
      } else if (ev.key === "End") {
        ev.preventDefault();
        activeSlideIndex = deck.slides.length - 1;
        revealedCount = 0;
        renderActiveSlide();
      } else if (ev.key === " " && tag !== "BUTTON" && tag !== "A") {
        ev.preventDefault();
        if (activeSlideIndex < deck.slides.length - 1) {
          activeSlideIndex += 1;
          revealedCount = 0;
          renderActiveSlide();
        }
      } else if (ev.key === "r" || ev.key === "R") {
        var slide = deck.slides[activeSlideIndex];
        if (slide && revealedCount < (slide.reveal_steps || []).length) {
          revealedCount += 1;
          renderRevealSteps(slide);
        }
      } else if (ev.key === "Escape") {
        revealedCount = 0;
        renderRevealSteps(deck.slides[activeSlideIndex]);
      } else if (/^[1-9]$/.test(ev.key)) {
        var deckNum = parseInt(ev.key, 10) - 1;
        if (deckNum >= 0 && deckNum < manifest.decks.length) {
          selectDeck(deckNum);
        }
      }
    });
  }

  function hydrate(data) {
    manifest = data;
    renderDeckTabsAndDownloads();
    selectDeck(0);
  }

  function boot() {
    bindThemeAndAura();
    bindNavigation();
    if (window.location.protocol === "file:") {
      if (window.NUCLIDE_SLIDES_FALLBACK) {
        hydrate(window.NUCLIDE_SLIDES_FALLBACK);
      }
      return;
    }
    fetch("./slides-manifest.json")
      .then(function (resp) {
        if (!resp.ok) {
          throw new Error("HTTP " + resp.status);
        }
        return resp.json();
      })
      .then(function (data) {
        hydrate(data);
      })
      .catch(function () {
        if (window.NUCLIDE_SLIDES_FALLBACK) {
          hydrate(window.NUCLIDE_SLIDES_FALLBACK);
        }
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
}());
"""


def export_web_bundle(
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    decks_dir: Path = DEFAULT_DECKS_DIR,
    web_dir: Path = DEFAULT_WEB_DIR,
) -> dict[str, Any]:
    manifest_raw = manifest_path.read_text(encoding="utf-8")
    manifest = json.loads(manifest_raw)

    web_dir.mkdir(parents=True, exist_ok=True)
    web_decks_dir = web_dir / "decks"
    web_decks_dir.mkdir(parents=True, exist_ok=True)

    # 1. Exact copy of slides_manifest.json
    web_manifest_path = web_dir / "slides-manifest.json"
    web_manifest_path.write_text(manifest_raw, encoding="utf-8")

    # 2. Embedded file:// fallback matching slides-manifest.json 100%
    web_data_path = web_dir / "slides-data.js"
    web_data_path.write_text(
        "window.NUCLIDE_SLIDES_FALLBACK = "
        + json.dumps(manifest, indent=2, ensure_ascii=False)
        + ";\n",
        encoding="utf-8",
    )

    # 3. Copy all 9 .pptx decks into web/decks/
    copied_decks: list[Path] = []
    for deck in manifest.get("decks", []):
        fname = str(deck["pptx_filename"])
        src_deck = decks_dir / fname
        if not src_deck.is_file():
            raise FileNotFoundError(f"Missing generated deck {src_deck}")
        dst_deck = web_decks_dir / fname
        shutil.copyfile(src_deck, dst_deck)
        copied_decks.append(dst_deck)

    # 4. Write standalone index.html, slides.css, slides.js
    index_path = web_dir / "index.html"
    css_path = web_dir / "slides.css"
    js_path = web_dir / "slides.js"

    index_path.write_text(INDEX_HTML, encoding="utf-8")
    css_path.write_text(SLIDES_CSS, encoding="utf-8")
    js_path.write_text(SLIDES_JS, encoding="utf-8")

    return {
        "index": index_path,
        "css": css_path,
        "js": js_path,
        "data_js": web_data_path,
        "manifest": web_manifest_path,
        "decks": copied_decks,
    }


if __name__ == "__main__":
    res = export_web_bundle()
    print(f"Exported web bundle to {DEFAULT_WEB_DIR} ({len(res['decks'])} decks)")
