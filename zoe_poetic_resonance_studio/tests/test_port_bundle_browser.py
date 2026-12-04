#!/usr/bin/env python3
"""
Playwright + Google Chrome browser verification for `port_bundle/`.

Tests BOTH `http://127.0.0.1:<port>/index.html` and `file:///.../port_bundle/index.html`:
- Zero console errors, page errors, CSP violations, or failed network requests.
- Preset switching, word-chip selection, Beat-Tap (button + Space), Start/Pause Pacer,
  slider updates, custom poem analysis, Append p* Word, Dark/Light theme toggle.
- >= 44px interactive hit targets and computed WCAG AA/AAA text & UI contrast
  across both Dark Nocturnal and Light Daylight Vellum themes.
"""

from __future__ import annotations

import functools
import http.server
from pathlib import Path
import socketserver
import threading

from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent
PORT_DIR = REPO_ROOT / "port_bundle"
CHROME_PATH = "/usr/bin/google-chrome"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        pass


class ThreadingTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True


def start_static_server(directory: Path):
    handler = functools.partial(QuietHandler, directory=str(directory))
    httpd = ThreadingTCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


AUDIT_CONTRAST_AND_TARGETS_JS = r"""
() => {
  function parseColor(str) {
    if (!str || str === "transparent") return { r: 0, g: 0, b: 0, a: 0 };
    const m = str.match(/rgba?\(([^)]+)\)/i);
    if (!m) return null;
    const parts = m[1].split(/[\s,/]+/).filter(Boolean).map(Number);
    return {
      r: parts[0],
      g: parts[1],
      b: parts[2],
      a: parts.length >= 4 && !Number.isNaN(parts[3]) ? parts[3] : 1
    };
  }

  function blend(fg, bg) {
    const a = fg.a;
    return {
      r: fg.r * a + bg.r * (1 - a),
      g: fg.g * a + bg.g * (1 - a),
      b: fg.b * a + bg.b * (1 - a),
      a: 1
    };
  }

  function effectiveBg(el) {
    const chain = [];
    let cur = el;
    while (cur && cur.nodeType === 1) {
      const bg = parseColor(getComputedStyle(cur).backgroundColor);
      if (bg && bg.a > 0) chain.push(bg);
      cur = cur.parentElement;
    }
    let acc = { r: 255, g: 255, b: 255, a: 1 };
    for (let i = chain.length - 1; i >= 0; i--) {
      acc = blend(chain[i], acc);
    }
    return acc;
  }

  function relLum(c) {
    const ch = [c.r, c.g, c.b].map(v => {
      const s = v / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
  }

  function contrast(c1, c2) {
    const l1 = relLum(c1);
    const l2 = relLum(c2);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  }

  // 1. Check >= 44px hit targets on all visible interactive controls
  const targetFailures = [];
  const interactive = document.querySelectorAll("button, select, input[type='range'], a[href], [role='button']");
  for (const el of interactive) {
    const rect = el.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === "hidden" || cs.display === "none") continue;
    if (rect.width < 43.9 || rect.height < 43.9) {
      targetFailures.push({
        tag: el.tagName,
        id: el.id,
        cls: el.className,
        text: (el.textContent || "").trim().slice(0, 30),
        width: +rect.width.toFixed(2),
        height: +rect.height.toFixed(2)
      });
    }
  }

  // 2. Check WCAG text contrast on visible elements with direct text
  const textFailures = [];
  const candidates = document.querySelectorAll("h1, h2, h3, p, label, button, select, strong, span, div, footer, a, textarea");
  for (const el of candidates) {
    const rect = el.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === "hidden" || cs.display === "none") continue;
    const hasDirectText = Array.from(el.childNodes).some(
      n => n.nodeType === 3 && n.textContent && n.textContent.trim().length > 0
    );
    if (!hasDirectText) continue;

    const fgRaw = parseColor(cs.color);
    if (!fgRaw) continue;
    const bg = effectiveBg(el);
    const fg = fgRaw.a < 1 ? blend(fgRaw, bg) : fgRaw;
    const ratio = contrast(fg, bg);
    const fontSize = parseFloat(cs.fontSize) || 14;
    const weight = parseInt(cs.fontWeight, 10) || 400;
    const isLarge = fontSize >= 24 || (fontSize >= 18.66 && weight >= 700);
    const minReq = isLarge ? 3.0 : 4.5;
    if (ratio + 1e-3 < minReq) {
      textFailures.push({
        tag: el.tagName,
        id: el.id,
        cls: el.className,
        text: el.textContent.trim().slice(0, 40),
        ratio: +ratio.toFixed(2),
        minReq,
        fg: cs.color,
        bg: `rgb(${Math.round(bg.r)},${Math.round(bg.g)},${Math.round(bg.b)})`
      });
    }
  }

  // 3. Check UI component non-text contrast (>= 3.0) on visible bordered controls
  const uiFailures = [];
  const uiControls = document.querySelectorAll("button, select, textarea, .word-chip");
  for (const el of uiControls) {
    const rect = el.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === "hidden" || cs.display === "none") continue;
    const parentBg = el.parentElement ? effectiveBg(el.parentElement) : { r: 255, g: 255, b: 255, a: 1 };
    const ownBgRaw = parseColor(cs.backgroundColor);
    const ownBg = ownBgRaw && ownBgRaw.a > 0 ? blend(ownBgRaw, parentBg) : parentBg;
    const bgContrast = contrast(ownBg, parentBg);

    const bw = parseFloat(cs.borderTopWidth) || 0;
    const bcRaw = parseColor(cs.borderTopColor);
    let borderContrast = 0;
    if (bw >= 1 && bcRaw && bcRaw.a > 0) {
      const bc = bcRaw.a < 1 ? blend(bcRaw, parentBg) : bcRaw;
      borderContrast = contrast(bc, parentBg);
    }
    if (Math.max(bgContrast, borderContrast) + 1e-3 < 3.0) {
      uiFailures.push({
        tag: el.tagName,
        id: el.id,
        cls: el.className,
        bgContrast: +bgContrast.toFixed(2),
        borderContrast: +borderContrast.toFixed(2)
      });
    }
  }

  return { targetFailures, textFailures, uiFailures };
}
"""


def find_theme_toggle(page):
    for sel in ("#themeToggle", "#btnTheme", "[data-action='toggle-theme']", "button[aria-label*='theme' i]", "button:has-text('Theme')", "button:has-text('Daylight')", "button:has-text('Nocturnal')"):
        loc = page.locator(sel)
        if loc.count() > 0:
            return loc.first
    raise AssertionError("Could not locate Dark/Light theme toggle button")


def run_browser_suite(url: str, mode_label: str) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_PATH, headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 960})
        page = context.new_page()

        console_errors: list[str] = []
        page_errors: list[str] = []
        failed_requests: list[str] = []

        page.add_init_script("""
            window.__cspViolations = [];
            document.addEventListener("securitypolicyviolation", (e) => {
                window.__cspViolations.push({
                    violatedDirective: e.violatedDirective,
                    blockedURI: e.blockedURI,
                    sourceFile: e.sourceFile
                });
            });
        """)

        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on("requestfailed", lambda req: failed_requests.append(f"{req.url}: {req.failure}"))
        page.on("response", lambda resp: failed_requests.append(f"{resp.url}: HTTP {resp.status}") if resp.status >= 400 else None)

        page.goto(url, wait_until="networkidle")
        page.wait_for_selector(".word-chip")

        # Verify initial render: word chips, SVG staircase, Canvas trace
        chip_count = page.locator(".word-chip").count()
        assert chip_count >= 15, f"[{mode_label}] Expected >= 15 word chips on initial preset, got {chip_count}"
        svg_bars = page.locator("#barsGroup rect").count()
        assert svg_bars >= 4, f"[{mode_label}] Expected >= 4 SVG bars in #barsGroup, got {svg_bars}"
        stair_d = page.locator("#stairStar").get_attribute("d") or ""
        assert len(stair_d) > 10, f"[{mode_label}] Expected non-empty #stairStar path"
        canvas_loc = page.locator("#traceCanvas") if page.locator("#traceCanvas").count() > 0 else page.locator("#traceChart")
        canvas_box = canvas_loc.bounding_box()
        assert canvas_box and canvas_box["width"] > 100 and canvas_box["height"] > 60, (
            f"[{mode_label}] Expected visible trace canvas, got {canvas_box}"
        )

        # Verify Dark Nocturnal theme audit
        initial_theme = page.evaluate("document.documentElement.dataset.theme || 'dark'")
        assert initial_theme == "dark", f"[{mode_label}] Expected default theme 'dark', got {initial_theme!r}"
        dark_audit = page.evaluate(AUDIT_CONTRAST_AND_TARGETS_JS)
        assert not dark_audit["targetFailures"], f"[{mode_label} dark] <44px targets: {dark_audit['targetFailures']}"
        assert not dark_audit["textFailures"], f"[{mode_label} dark] WCAG text contrast failures: {dark_audit['textFailures']}"
        assert not dark_audit["uiFailures"], f"[{mode_label} dark] WCAG UI contrast failures: {dark_audit['uiFailures']}"

        # Toggle to Light Daylight Vellum and re-audit (wait 250ms for 0.15s CSS transition)
        theme_btn = find_theme_toggle(page)
        theme_btn.click()
        page.wait_for_timeout(250)
        light_theme = page.evaluate("document.documentElement.dataset.theme")
        assert light_theme == "light", f"[{mode_label}] Theme toggle failed to set data-theme='light', got {light_theme!r}"
        light_audit = page.evaluate(AUDIT_CONTRAST_AND_TARGETS_JS)
        assert not light_audit["targetFailures"], f"[{mode_label} light] <44px targets: {light_audit['targetFailures']}"
        assert not light_audit["textFailures"], f"[{mode_label} light] WCAG text contrast failures: {light_audit['textFailures']}"
        assert not light_audit["uiFailures"], f"[{mode_label} light] WCAG UI contrast failures: {light_audit['uiFailures']}"

        # Toggle back to dark
        theme_btn.click()
        page.wait_for_timeout(250)
        assert page.evaluate("document.documentElement.dataset.theme") == "dark"

        # Preset switching
        page.select_option("#presetSelect", "lyric")
        assert "Lyric" in page.locator("#poemHeaderTitle").inner_text()
        page.select_option("#presetSelect", "prose")
        assert "Prose" in page.locator("#poemHeaderTitle").inner_text()
        page.select_option("#presetSelect", "coined")
        assert "Coined" in page.locator("#poemHeaderTitle").inner_text()

        # Word-chip click
        chips = page.locator(".word-chip")
        fourth_text = chips.nth(3).inner_text().strip()
        chips.nth(3).click()
        assert page.locator("#activeWordLabel").inner_text().strip() == fourth_text
        assert page.locator("#wordCounter").inner_text().startswith("Word 4 /")

        # Beat-Tap button & Spacebar
        page.locator("#btnTap").click()
        assert page.locator("#wordCounter").inner_text().startswith("Word 5 /")
        page.keyboard.press("Space")
        assert page.locator("#wordCounter").inner_text().startswith("Word 6 /")

        # Start / Pause Pacer
        page.locator("#btnPlay").click()
        assert "Pause" in page.locator("#btnPlay").inner_text()
        page.wait_for_timeout(650)
        counter_after_play = page.locator("#wordCounter").inner_text()
        assert not counter_after_play.startswith("Word 6 /"), f"[{mode_label}] Pacer did not advance"
        page.locator("#btnPlay").click()
        assert "Start" in page.locator("#btnPlay").inner_text()

        # Slider updates
        page.locator("#rngTauMax").evaluate('el => { el.value = "0.40"; el.dispatchEvent(new Event("input", { bubbles: true })); }')
        assert page.locator("#lblTauMax").inner_text().strip() == "0.40"

        page.locator("#rngAlpha").evaluate('el => { el.value = "1.50"; el.dispatchEvent(new Event("input", { bubbles: true })); }')
        assert page.locator("#lblAlpha").inner_text().strip() == "1.50"

        # Custom poem analysis (9 words)
        page.locator("#customPoemInput").fill("Silver lanterns drift above\nSilent rivers carved in stone")
        page.locator("#btnLoadCustom").click()
        assert page.locator("#wordCounter").inner_text().strip() == "Word 1 / 9"

        # Append p* Word
        page.locator("#btnSampleNext").click()
        assert page.locator("#wordCounter").inner_text().strip() == "Word 10 / 10"

        csp_violations = page.evaluate("window.__cspViolations")
        browser.close()

        assert not console_errors, f"[{mode_label}] Console errors: {console_errors}"
        assert not page_errors, f"[{mode_label}] Page errors: {page_errors}"
        assert not csp_violations, f"[{mode_label}] CSP violations: {csp_violations}"
        assert not failed_requests, f"[{mode_label}] Failed requests: {failed_requests}"


def main() -> int:
    assert (PORT_DIR / "index.html").is_file(), f"Missing {PORT_DIR / 'index.html'}"

    # 1. Serve over http://127.0.0.1:<port>/index.html
    httpd, port = start_static_server(PORT_DIR)
    try:
        http_url = f"http://127.0.0.1:{port}/index.html"
        run_browser_suite(http_url, "http://")
        print(f"[PASS] port_bundle browser suite passed over {http_url}")
    finally:
        httpd.shutdown()
        httpd.server_close()

    # 2. Load directly over file://
    file_url = (PORT_DIR / "index.html").resolve().as_uri()
    run_browser_suite(file_url, "file://")
    print(f"[PASS] port_bundle browser suite passed over {file_url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
