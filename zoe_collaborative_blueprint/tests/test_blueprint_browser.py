"""Playwright + Google Chrome acceptance tests over both http://127.0.0.1 and file://.

Verifies zero console/page/network errors, WCAG contrast in Light Daylight Vellum
and Dark Nocturnal themes, >= 44x44px hit targets, 45-75ch desktop reading measure,
embedded schematic images, 3-Audience Switcher, Reflection Lab, Zoe 64 40-col screen,
and Live Voice Linter.
"""

from __future__ import annotations

import functools
import http.server
import socketserver
import threading
from pathlib import Path
from typing import Iterator

import pytest
from playwright.sync_api import Page, sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PORT_BUNDLE_DIR = PROJECT_ROOT / "port_bundle"
CHROME_BIN = "/usr/bin/google-chrome"


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


class _ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


@pytest.fixture(scope="module")
def bundle_http_url() -> Iterator[str]:
    handler = functools.partial(_QuietHandler, directory=str(PORT_BUNDLE_DIR))
    server = _ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}/index.html"
    finally:
        server.shutdown()
        server.server_close()


_AUDIT_JS = r"""
() => {
  function parseColor(str) {
    if (!str || str === 'none' || str === 'transparent') return null;
    const m = str.match(/rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[,/\s]+([\d.]+))?\s*\)/i);
    if (!m) return null;
    return {
      r: Number(m[1]),
      g: Number(m[2]),
      b: Number(m[3]),
      a: m[4] === undefined ? 1.0 : Number(m[4])
    };
  }

  function blendOver(fg, bg) {
    const a = fg.a;
    return {
      r: fg.r * a + bg.r * (1 - a),
      g: fg.g * a + bg.g * (1 - a),
      b: fg.b * a + bg.b * (1 - a),
      a: 1.0
    };
  }

  function relLuminance(c) {
    function chan(v) {
      const s = v / 255.0;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    }
    return 0.2126 * chan(c.r) + 0.7152 * chan(c.g) + 0.0722 * chan(c.b);
  }

  function contrastRatio(c1, c2) {
    const l1 = relLuminance(c1);
    const l2 = relLuminance(c2);
    const hi = Math.max(l1, l2);
    const lo = Math.min(l1, l2);
    return (hi + 0.05) / (lo + 0.05);
  }

  function isVisible(el) {
    if (!el) return false;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || Number(cs.opacity) === 0) return false;
    const rect = el.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  }

  function effectiveBg(el) {
    const layers = [];
    let cur = el;
    while (cur && cur.nodeType === 1) {
      const bg = parseColor(getComputedStyle(cur).backgroundColor);
      if (bg && bg.a > 0) layers.push(bg);
      cur = cur.parentElement;
    }
    const htmlBg = parseColor(getComputedStyle(document.documentElement).backgroundColor);
    let base = (htmlBg && htmlBg.a > 0.99) ? htmlBg : { r: 255, g: 255, b: 255, a: 1 };
    for (let i = layers.length - 1; i >= 0; i--) {
      base = blendOver(layers[i], base);
    }
    return base;
  }

  const contrastFailures = [];

  function checkTextSelector(selector, minRatioNormal, label) {
    document.querySelectorAll(selector).forEach((el, idx) => {
      if (!isVisible(el)) return;
      const txt = (el.textContent || '').trim();
      if (!txt) return;
      const cs = getComputedStyle(el);
      const fg = parseColor(cs.color);
      if (!fg) return;
      const bg = effectiveBg(el);
      const blendedFg = fg.a < 1 ? blendOver(fg, bg) : fg;
      const ratio = contrastRatio(blendedFg, bg);
      const fontSize = parseFloat(cs.fontSize) || 16;
      const fontWeight = parseInt(cs.fontWeight, 10) || 400;
      const isLarge = fontSize >= 24 || (fontSize >= 18.66 && fontWeight >= 700);
      const required = isLarge ? Math.min(minRatioNormal, 3.0) : minRatioNormal;
      if (ratio < required) {
        contrastFailures.push({
          label,
          idx,
          tag: el.tagName,
          id: el.id || '',
          cls: el.className ? String(el.className).slice(0, 40) : '',
          ratio: Number(ratio.toFixed(2)),
          required,
          sample: txt.slice(0, 40)
        });
      }
    });
  }

  // Primary prose must meet WCAG AAA (>= 7.0:1).
  checkTextSelector('main p', 7.0, 'main_p_aaa');
  // Headings, muted captions, full-bleed band, controls, and footer must meet >= 4.5:1 (or 3.0:1 if large).
  checkTextSelector('h1, h2, h3, .mute, .caption, .kicker, figcaption', 4.5, 'headings_and_muted');
  checkTextSelector('.band-full, .band-full *', 4.5, 'band_full');
  checkTextSelector('button, a.nav-pill, [role="switch"], [role="tab"], label', 4.5, 'controls');
  checkTextSelector('footer, footer *', 4.5, 'footer');

  // SVG contrast checks
  document.querySelectorAll('svg').forEach((svg, sIdx) => {
    if (!isVisible(svg)) return;
    const bg = effectiveBg(svg);
    svg.querySelectorAll('text').forEach((t, tIdx) => {
      if (!isVisible(t)) return;
      const cs = getComputedStyle(t);
      const fg = parseColor(cs.fill);
      if (!fg || fg.a === 0) return;
      const ratio = contrastRatio(fg.a < 1 ? blendOver(fg, bg) : fg, bg);
      if (ratio < 4.5) {
        contrastFailures.push({
          label: 'svg_text',
          svg: sIdx,
          idx: tIdx,
          ratio: Number(ratio.toFixed(2)),
          required: 4.5,
          sample: (t.textContent || '').trim()
        });
      }
    });
    svg.querySelectorAll('rect, path, line').forEach((g, gIdx) => {
      if (!isVisible(g)) return;
      const cs = getComputedStyle(g);
      const fill = parseColor(cs.fill);
      const stroke = parseColor(cs.stroke);
      if (fill && fill.a > 0) {
        const ratio = contrastRatio(fill.a < 1 ? blendOver(fill, bg) : fill, bg);
        if (ratio < 3.0) {
          contrastFailures.push({
            label: 'svg_fill',
            svg: sIdx,
            idx: gIdx,
            tag: g.tagName,
            cls: g.getAttribute('class') || '',
            ratio: Number(ratio.toFixed(2)),
            required: 3.0
          });
        }
      }
      if (stroke && stroke.a > 0) {
        const ratio = contrastRatio(stroke.a < 1 ? blendOver(stroke, bg) : stroke, bg);
        if (ratio < 3.0) {
          contrastFailures.push({
            label: 'svg_stroke',
            svg: sIdx,
            idx: gIdx,
            tag: g.tagName,
            cls: g.getAttribute('class') || '',
            ratio: Number(ratio.toFixed(2)),
            required: 3.0
          });
        }
      }
    });
  });

  // Interactive hit targets >= 44x44px
  const smallTargets = [];
  document.querySelectorAll('button, input, select, textarea, a.nav-pill, [role="switch"], [role="tab"]').forEach((el) => {
    if (!isVisible(el)) return;
    const r = el.getBoundingClientRect();
    if (r.width < 43.9 || r.height < 43.9) {
      smallTargets.push({
        tag: el.tagName,
        id: el.id || '',
        cls: String(el.className || ''),
        width: Number(r.width.toFixed(1)),
        height: Number(r.height.toFixed(1))
      });
    }
  });

  // Reading measure 45-75ch for desktop prose containers using canvas zero-char measurement (no inline style).
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');
  const measureIssues = [];
  document.querySelectorAll('.measure, .deck, .cols-2 p, .cols-3 p, .split-left p, .split-right p').forEach((el) => {
    if (!isVisible(el)) return;
    const text = (el.textContent || '').trim();
    if (text.length < 80) return;
    const cs = getComputedStyle(el);
    ctx.font = cs.fontStyle + ' ' + cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
    const chPx = ctx.measureText('0').width;
    if (!chPx) return;
    const padL = parseFloat(cs.paddingLeft) || 0;
    const padR = parseFloat(cs.paddingRight) || 0;
    const innerWidth = el.getBoundingClientRect().width - padL - padR;
    const measureCh = innerWidth / chPx;
    if (measureCh < 45.0 || measureCh > 75.0) {
      measureIssues.push({
        cls: String(el.className || ''),
        measureCh: Number(measureCh.toFixed(2)),
        sample: text.slice(0, 40)
      });
    }
  });

  // Embedded images loaded cleanly
  const imageIssues = [];
  document.querySelectorAll('img').forEach((img, idx) => {
    if (!img.complete || img.naturalWidth <= 0 || !(img.getAttribute('alt') || '').trim()) {
      imageIssues.push({ idx, complete: img.complete, naturalWidth: img.naturalWidth, alt: img.getAttribute('alt') || '' });
    }
  });

  return {
    theme: document.documentElement.getAttribute('data-theme') || 'light',
    contrastFailures,
    smallTargets,
    measureIssues,
    imageIssues
  };
}
"""


def _exercise_page(page: Page, url: str) -> None:
    console_errors: list[str] = []
    page_errors: list[str] = []
    failed_requests: list[str] = []
    external_requests: list[str] = []

    def on_console(msg: object) -> None:
        if getattr(msg, "type", "") == "error":
            console_errors.append(getattr(msg, "text", str(msg)))

    def on_pageerror(err: object) -> None:
        page_errors.append(str(err))

    def on_requestfailed(req: object) -> None:
        failed_requests.append(f"{getattr(req, 'url', '')}: {getattr(req, 'failure', '')}")

    def on_request(req: object) -> None:
        req_url = str(getattr(req, "url", ""))
        if req_url.startswith(("http://", "https://")) and not req_url.startswith("http://127.0.0.1"):
            external_requests.append(req_url)

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)
    page.on("requestfailed", on_requestfailed)
    page.on("request", on_request)

    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(url, wait_until="load")

    # 1. Light Daylight Vellum audit
    light_audit = page.evaluate(_AUDIT_JS)
    assert light_audit["imageIssues"] == [], f"Image load issues on {url}: {light_audit['imageIssues']}"
    assert light_audit["contrastFailures"] == [], f"Light theme contrast failures: {light_audit['contrastFailures']}"
    assert light_audit["smallTargets"] == [], f"Hit targets < 44x44px: {light_audit['smallTargets']}"
    assert light_audit["measureIssues"] == [], f"Reading measure outside 45-75ch: {light_audit['measureIssues']}"

    # 2. Dark Nocturnal audit
    page.click("#theme-toggle")
    assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
    dark_audit = page.evaluate(_AUDIT_JS)
    assert dark_audit["contrastFailures"] == [], f"Dark theme contrast failures: {dark_audit['contrastFailures']}"
    assert dark_audit["smallTargets"] == [], f"Dark hit targets < 44x44px: {dark_audit['smallTargets']}"

    # Toggle back to Light theme
    page.click("#theme-toggle")
    assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"

    # 3. Interactive 3-Audience Switcher
    panels: dict[str, str] = {}
    for btn_id in ("#aud-participant", "#aud-therapist", "#aud-engineer"):
        page.click(btn_id)
        assert page.get_attribute(btn_id, "aria-selected") == "true"
        panels[btn_id] = (page.text_content("#audience-intro-panel") or "").strip()
        assert len(panels[btn_id]) >= 40
    assert len(set(panels.values())) == 3, "Audience switcher must render 3 distinct introductions"

    # 4. Interactive Reflection Lab (Zoe Studio -> Zoe iPhone -> Zoe 64 -> Sensors -> Sliders)
    studio_text = (page.text_content("#lab-output") or "").strip()
    assert "64%" in studio_text and "184" in studio_text

    page.click("#mode-zoe64")
    assert page.get_attribute("#mode-zoe64", "aria-selected") == "true"
    zoe64_text = page.text_content("#lab-output") or ""
    for expected_line in (
        "CREATIVE INTELLIGENCE",
        "ZOE 64",
        "MOVEMENT AUTONOMY VIEWER",
        "READY.",
        "EVENTS: 184",
        "MEAN QUALITY ~ 68 PERCENT",
        "GOOD (>0.7): 64 PERCENT",
        "VGOOD (>0.85): 21 PERCENT",
        "ZOE: LET'S TALK ABOUT HOW THIS FELT AND",
        "WHAT WE WANT TO TRY NEXT.",
    ):
        assert expected_line in zoe64_text

    c64_screens = page.evaluate(
        "() => Array.from(document.querySelectorAll('#lab-output .c64-screen')).map(el => el.textContent || '')"
    )
    assert len(c64_screens) >= 2, f"Expected full and compact .c64-screen blocks, got {len(c64_screens)}"
    for screen_text in c64_screens:
        screen_lines = screen_text.splitlines()
        assert len(screen_lines) >= 1
        for line in screen_lines:
            assert 1 <= len(line) <= 40, f"Zoe 64 line exceeded 40 chars: {line!r}"

    page.click("#mode-ios")
    ios_text = page.text_content("#lab-output") or ""
    assert "I observed 64% good steps" in ios_text

    page.click("#mode-studio")
    # Toggle missing HR & IMU sensors -> uncertainty_notice appears
    page.click("#sensor-hr")
    page.click("#sensor-imu")
    assert page.get_attribute("#sensor-hr", "aria-checked") == "true"
    assert page.get_attribute("#sensor-imu", "aria-checked") == "true"
    partial_text = page.text_content("#lab-output") or ""
    assert "HR, IMU" in partial_text
    assert "Partial sensor telemetry" in partial_text

    # Toggle off prior-session comparison -> #lab-prev-a70 disabled and baseline snapshot text shown
    page.click("#lab-has-prev")
    assert page.get_attribute("#lab-has-prev", "aria-checked") == "false"
    assert page.is_disabled("#lab-prev-a70") is True
    baseline_text = page.text_content("#lab-output") or ""
    assert "baseline snapshot" in baseline_text

    # Adjust A_0.70 and A_0.85 sliders
    page.locator("#lab-a70").evaluate(
        "(el) => { el.value = '78'; el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); }"
    )
    page.locator("#lab-a85").evaluate(
        "(el) => { el.value = '38'; el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); }"
    )
    updated_text = page.text_content("#lab-output") or ""
    assert "78%" in updated_text and "38%" in updated_text

    # 5. Live Voice Linter
    page.fill(
        "#linter-input",
        "I observed 120 calibrated steps today; let's review together how the effort felt.",
    )
    clean_res = (page.text_content("#linter-results") or "").lower()
    assert "0 violation" in clean_res or "pass" in clean_res

    page.fill(
        "#linter-input",
        "You must obey the system because I am sentient and this cures stroke.",
    )
    dirty_res = (page.text_content("#linter-results") or "").lower()
    assert "imperative_coercion" in dirty_res
    assert "sentience_overclaim" in dirty_res
    assert "unqualified_clinical_claim" in dirty_res

    assert console_errors == [], f"Console errors on {url}: {console_errors}"
    assert page_errors == [], f"Page errors on {url}: {page_errors}"
    assert failed_requests == [], f"Failed requests on {url}: {failed_requests}"
    assert external_requests == [], f"External network requests on {url}: {external_requests}"


def _exercise_mobile_overflow(page: Page, url: str) -> None:
    console_errors: list[str] = []
    page_errors: list[str] = []
    failed_requests: list[str] = []
    external_requests: list[str] = []

    def on_console(msg: object) -> None:
        if getattr(msg, "type", "") == "error":
            console_errors.append(getattr(msg, "text", str(msg)))

    def on_pageerror(err: object) -> None:
        page_errors.append(str(err))

    def on_requestfailed(req: object) -> None:
        failed_requests.append(f"{getattr(req, 'url', '')}: {getattr(req, 'failure', '')}")

    def on_request(req: object) -> None:
        req_url = str(getattr(req, "url", ""))
        if req_url.startswith(("http://", "https://")) and not req_url.startswith("http://127.0.0.1"):
            external_requests.append(req_url)

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)
    page.on("requestfailed", on_requestfailed)
    page.on("request", on_request)

    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(url, wait_until="load")

    for theme in ("light", "dark"):
        if theme == "dark":
            page.click("#theme-toggle")
        assert page.evaluate("() => document.documentElement.getAttribute('data-theme') || 'light'") == theme

        # Check initial load at 390x844
        page.click("#mode-studio")
        dims_initial = page.evaluate(
            "() => ({ scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth })"
        )
        assert dims_initial["innerWidth"] == 390
        assert dims_initial["scrollWidth"] <= dims_initial["innerWidth"], (
            f"Mobile horizontal overflow on initial {theme} load ({url}): {dims_initial}"
        )

        # Check after activating Zoe 64 mode at 390x844
        page.click("#mode-zoe64")
        dims_zoe64 = page.evaluate(
            "() => ({ scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth })"
        )
        assert dims_zoe64["scrollWidth"] <= dims_zoe64["innerWidth"], (
            f"Mobile horizontal overflow in Zoe 64 {theme} mode ({url}): {dims_zoe64}"
        )

    assert console_errors == [], f"Mobile console errors on {url}: {console_errors}"
    assert page_errors == [], f"Mobile page errors on {url}: {page_errors}"
    assert failed_requests == [], f"Mobile failed requests on {url}: {failed_requests}"
    assert external_requests == [], f"Mobile external requests on {url}: {external_requests}"


def test_blueprint_over_http_and_file_protocols(bundle_http_url: str) -> None:
    file_url = (PORT_BUNDLE_DIR / "index.html").resolve().as_uri()
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_BIN,
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        try:
            for target_url in (bundle_http_url, file_url):
                context = browser.new_context()
                page = context.new_page()
                _exercise_page(page, target_url)
                context.close()
        finally:
            browser.close()


def test_mobile_390x844_zero_horizontal_overflow_both_themes(bundle_http_url: str) -> None:
    file_url = (PORT_BUNDLE_DIR / "index.html").resolve().as_uri()
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_BIN,
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        try:
            for target_url in (bundle_http_url, file_url):
                context = browser.new_context()
                page = context.new_page()
                _exercise_mobile_overflow(page, target_url)
                context.close()
        finally:
            browser.close()
