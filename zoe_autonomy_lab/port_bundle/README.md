# Zoe Swellmark Autonomy Lab - Port Bundle

This directory contains the self-contained static web bundle (`index.html`, `styles.css`, `app.js`, `data.json`) for the **Zoe Swellmark Autonomy Lab** interactive Autonomy Ruler and non-invasive Behavioral Tomography Scanner dashboard.

## Highlights

- **Zero external CDNs:** pure HTML5, CSS3, vanilla JavaScript, and DOM-constructed SVG charts.
- **Strict Content Security Policy:** `default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self';` with zero inline styles, zero inline scripts, and zero `.style.*` DOM mutations.
- **Offline `file://` parity:** `app.js` embeds `FALLBACK_DATA` matching `data.json` exactly so opening `index.html` directly from disk renders identically to hosted serving.
- **Themes & Accessibility:** Dark Nocturnal (`[data-theme="dark"]` default) and Light Daylight Vellum (`[data-theme="light"]`), `>= 44px` interactive controls, `65ch` prose measure, and `1.6` line-height.
- **Universal pluggable ModelBackend protocol:** works offline by default or with any local/cloud model adapter.

## One-Step Copy Into `nuclide-research.com`

1. Refresh the bundle from the repository root if needed:
   ```bash
   PYTHONPATH=. python3 -m zoe_autonomy_lab.cli build-dashboard --json
   ```
2. Copy `port_bundle/` into a dedicated static subpath (for example `autonomy-lab/`):
   ```bash
   mkdir -p /path/to/nuclide-research.com/autonomy-lab
   cp port_bundle/index.html port_bundle/styles.css port_bundle/app.js port_bundle/data.json /path/to/nuclide-research.com/autonomy-lab/
   ```
3. Verify offline `file://` rendering, JSON/JS syntax, zero `U+2014` em dashes, and all 7 constitutional flags (`advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`, `sentience_claimed=False`, `zoe_clone_claimed=False`, `l5_agi_qualified=False`).
