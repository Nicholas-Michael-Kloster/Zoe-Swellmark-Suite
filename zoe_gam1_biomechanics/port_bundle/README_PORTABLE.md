# Zoe Swellmark GAM-1 Portable Offline Bundle (`port_bundle/`)

**Non-Clinical Disclaimer:** Computational biomechanics and assistive-robotics research instrumentation only (not a cleared medical device, clinical diagnosis, or patient treatment recommendation).

**Constitutional Flags:**
`advisory_only=True` | `clinical_action_authorized=False` | `cure_claim=False` | `wet_lab_validation_required=True` | `sentience_claimed=False` | `zoe_clone_claimed=False` | `l5_agi_qualified=False`

---

## 1. Self-Contained Bundle Contents

This directory is fully portable and operates offline with zero external CDNs, zero Google Fonts requests, strict Content Security Policy (`default-src 'self'`), and zero inline styles or inline event handlers:

- `index.html` : Interactive Three-Face Switcher (`Fine-Press Web Dashboard` + `GEMZ VDI/AES Tiled Desk` + `CP/M AUTOCON Console`), 4-device biomechanics (`Knee`, `Ankle`, `Hip`, `Upper-Limb`), Multi-Joint `walk_carry_place` Functional Task card, `A_tau(p)` Safety Drift Advisories, Upper-Limb `FORM UL-01 / UL-02` phase calibration readout, and Offline Autonomy Cartridge Browser
- `styles.css` : Dual-theme stylesheet (`Light Daylight Vellum` and `Dark Nocturnal`), GEM Classic / ViewMAX SM124 tiled desk styling, CP/M terminal styling, and `@media print` one-page report layout
- `data.js` : Frozen telemetry bundle (`window.ZOE_GAM1_BUNDLE`) loaded directly via `<script src="data.js"></script>` for `file://` parity
- `app.js` : Pure vanilla ES2022 + SVG Three-Face Switcher controller with `FileReader` local `summary.json` cartridge inspection
- `forms/` : Self-contained printable static HTML checklists (`forms.css`, `form_ul01_setup.html`, `form_ul02_daily_log.html`)
- `report_sample.md` : Standalone one-page Markdown research summary
- `report_sample.html` : Standalone printable one-page HTML report card (CSP `'self'`, linked `styles.css`)

## 2. How to Open Anywhere (`file://` or Local Loopback HTTP)

1. Copy the entire `port_bundle/` folder to any workstation or offline USB drive.
2. Open `index.html` or `report_sample.html` directly in any modern browser (`file:///path/to/port_bundle/index.html`) without running a web server.
3. Optional local loopback HTTP preview:
   - From inside `port_bundle/`: `python3 -m http.server 8765 --bind 127.0.0.1`
   - From the main repository root: `python3 server.py --host 127.0.0.1 --port 8765`
   Then visit `http://127.0.0.1:8765/index.html`.

## 3. Refreshing Data from the Main Instrumentation Package

From the repository root (`zoe_gam1_biomechanics/`), regenerate `data.js`, `report_sample.md`, and `report_sample.html` deterministically:

```bash
python3 -m zoe_gam1.cli export-bundle
```

## 4. Security, Privacy & Hygiene Guarantees

- Strict CSP `'self'` in `index.html` and `report_sample.html`.
- Zero inline `style` attributes, zero `<style>` tags, zero `element.style.*` DOM mutations, and zero `on*=` inline handlers.
- Zero external network calls (`fetch` is never used; `file://` parity operates 100% locally).
- Zero third-party vendor endorsements, zero personal names, and zero `U+2014` em dashes.
