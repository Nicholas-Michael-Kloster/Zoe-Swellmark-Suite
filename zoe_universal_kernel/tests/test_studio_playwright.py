"""Playwright and byte-sync verification tests for studio/ and port_bundle/."""

from __future__ import annotations

import functools
import http.server
import re
import socketserver
import threading
from pathlib import Path
from typing import Iterator

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
STUDIO_DIR = ROOT / "studio"
PORT_BUNDLE_DIR = ROOT / "port_bundle"
KERNELS_JS = ROOT / "kernels" / "js" / "autonomy_kernel.js"

BUNDLE_FILES = (
    "index.html",
    "styles.css",
    "app.js",
    "autonomy_kernel.js",
    "presets.js",
)

CHROME_PATH = "/usr/bin/google-chrome"


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


@pytest.fixture(scope="module")
def http_bundle_url() -> Iterator[str]:
    handler = functools.partial(_QuietHandler, directory=str(PORT_BUNDLE_DIR))
    with socketserver.TCPServer(("127.0.0.1", 0), handler) as httpd:
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{port}/index.html"
        finally:
            httpd.shutdown()
            thread.join(timeout=5)


def test_studio_and_port_bundle_byte_sync_and_static_csp() -> None:
    kernel_bytes = KERNELS_JS.read_bytes()
    for fname in BUNDLE_FILES:
        studio_file = STUDIO_DIR / fname
        bundle_file = PORT_BUNDLE_DIR / fname
        assert studio_file.is_file(), f"Missing studio/{fname}"
        assert bundle_file.is_file(), f"Missing port_bundle/{fname}"
        assert studio_file.read_bytes() == bundle_file.read_bytes(), (
            f"Byte mismatch between studio/{fname} and port_bundle/{fname}"
        )

    assert (PORT_BUNDLE_DIR / "autonomy_kernel.js").read_bytes() == kernel_bytes, (
        "port_bundle/autonomy_kernel.js must be byte-identical to kernels/js/autonomy_kernel.js"
    )

    html = (PORT_BUNDLE_DIR / "index.html").read_text(encoding="utf-8")
    assert 'http-equiv="Content-Security-Policy"' in html
    assert "default-src 'self'" in html
    assert "script-src 'self'" in html
    assert "style-src 'self'" in html
    assert "object-src 'none'" in html
    assert not re.search(r'\sstyle\s*=', html, re.IGNORECASE), (
        "Inline style= attribute found in index.html"
    )
    assert not re.search(r'\son[a-z]+\s*=', html, re.IGNORECASE), (
        "Inline on*= handler found in index.html"
    )

    for js_name in ("app.js", "presets.js", "autonomy_kernel.js"):
        js_text = (PORT_BUNDLE_DIR / js_name).read_text(encoding="utf-8")
        assert ".style." not in js_text, f"Direct .style. mutation found in {js_name}"
        assert "eval(" not in js_text, f"eval( found in {js_name}"
        assert "new Function(" not in js_text, f"new Function( found in {js_name}"


def _assert_wcag_contrast(page: object, theme_label: str) -> None:
    failures = page.evaluate(
        """() => {
            function parseColor(str) {
                if (!str || str === 'transparent') return [0, 0, 0, 0];
                const m = str.match(/rgba?\\(\\s*([\\d.]+)\\s*,\\s*([\\d.]+)\\s*,\\s*([\\d.]+)(?:\\s*,\\s*([\\d.]+))?\\s*\\)/i);
                if (!m) return null;
                return [
                    parseFloat(m[1]),
                    parseFloat(m[2]),
                    parseFloat(m[3]),
                    m[4] !== undefined ? parseFloat(m[4]) : 1.0
                ];
            }
            function blendOver(fg, bg) {
                const a = fg[3];
                return [
                    fg[0] * a + bg[0] * (1 - a),
                    fg[1] * a + bg[1] * (1 - a),
                    fg[2] * a + bg[2] * (1 - a),
                    1.0
                ];
            }
            function relLum(rgb) {
                const lin = rgb.slice(0, 3).map(v => {
                    const c = v / 255.0;
                    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
                });
                return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
            }
            function effectiveBg(el) {
                const chain = [];
                let cur = el;
                while (cur && cur.nodeType === 1) {
                    chain.push(cur);
                    cur = cur.parentElement;
                }
                const theme = document.documentElement.getAttribute('data-theme')
                    || (document.body && document.body.getAttribute('data-theme'))
                    || 'dark';
                let bg = theme === 'light' ? [247, 244, 236, 1.0] : [11, 15, 23, 1.0];
                for (let i = chain.length - 1; i >= 0; i--) {
                    const cs = getComputedStyle(chain[i]);
                    const c = parseColor(cs.backgroundColor);
                    if (c && c[3] > 0) {
                        bg = blendOver(c, bg);
                    }
                }
                return bg;
            }
            const bad = [];
            const all = document.querySelectorAll('body *');
            for (const el of all) {
                const cs = getComputedStyle(el);
                if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) {
                    continue;
                }
                const rect = el.getBoundingClientRect();
                if (rect.width <= 1 || rect.height <= 1) continue;
                const hasDirectText = Array.from(el.childNodes).some(
                    n => n.nodeType === 3 && n.textContent.trim().length > 0
                );
                const isFormText = (el.tagName === 'INPUT' || el.tagName === 'SELECT' || el.tagName === 'TEXTAREA')
                    && el.type !== 'file';
                if (!hasDirectText && !isFormText) continue;

                const bg = effectiveBg(el);
                const fgRaw = parseColor(cs.color);
                if (!fgRaw) continue;
                const fg = blendOver(fgRaw, bg);
                const l1 = relLum(fg);
                const l2 = relLum(bg);
                const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
                const fs = parseFloat(cs.fontSize);
                const fw = parseInt(cs.fontWeight, 10) || 400;
                const isLarge = fs >= 24.0 || (fs >= 18.66 && fw >= 700);
                const minRatio = isLarge ? 3.0 : 4.5;
                if (ratio < minRatio) {
                    bad.push({
                        tag: el.tagName,
                        id: el.id || '',
                        cls: String(el.className || ''),
                        text: (el.textContent || el.value || '').trim().slice(0, 40),
                        ratio: Number(ratio.toFixed(2)),
                        minRatio,
                        fg: fg.slice(0, 3).map(Math.round),
                        bg: bg.slice(0, 3).map(Math.round)
                    });
                }
            }
            return bad;
        }"""
    )
    assert not failures, f"WCAG contrast failures in {theme_label} theme: {failures[:10]}"


def _assert_hit_targets_and_dom_hygiene(page: object) -> None:
    bad_targets = page.evaluate(
        """() => {
            const bad = [];
            const els = document.querySelectorAll('button, input, select, label');
            for (const el of els) {
                const cs = getComputedStyle(el);
                if (cs.display === 'none' || cs.visibility === 'hidden') continue;
                const rect = el.getBoundingClientRect();
                if (rect.width === 0 && rect.height === 0) continue;
                if (rect.width < 43.9 || rect.height < 43.9) {
                    bad.push({
                        tag: el.tagName,
                        id: el.id || '',
                        cls: String(el.className || ''),
                        text: (el.textContent || el.value || '').trim().slice(0, 40),
                        width: Number(rect.width.toFixed(2)),
                        height: Number(rect.height.toFixed(2))
                    });
                }
            }
            return bad;
        }"""
    )
    assert not bad_targets, f"Interactive elements smaller than 44x44px: {bad_targets}"

    inline_violations = page.evaluate(
        """() => {
            const bad = [];
            for (const el of document.querySelectorAll('*')) {
                if (el.hasAttribute('style')) {
                    bad.push({tag: el.tagName, attr: 'style', id: el.id || ''});
                }
                for (const attr of el.getAttributeNames()) {
                    if (/^on/i.test(attr)) {
                        bad.push({tag: el.tagName, attr, id: el.id || ''});
                    }
                }
            }
            return bad;
        }"""
    )
    assert not inline_violations, f"DOM inline style/handler violations: {inline_violations}"


@pytest.mark.parametrize("origin_mode", ["http", "file"])
def test_studio_dual_origin_playwright(origin_mode: str, http_bundle_url: str) -> None:
    target_url = (
        http_bundle_url
        if origin_mode == "http"
        else (PORT_BUNDLE_DIR / "index.html").resolve().as_uri()
    )

    console_errors: list[str] = []
    page_errors: list[str] = []
    external_requests: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        def _on_request(req: object) -> None:
            url = req.url
            if not (
                url.startswith("http://127.0.0.1:")
                or url.startswith("http://localhost:")
                or url.startswith("file://")
                or url.startswith("data:")
                or url.startswith("blob:")
            ):
                external_requests.append(url)

        page.on("request", _on_request)
        page.on(
            "console",
            lambda msg: console_errors.append(msg.text)
            if msg.type == "error"
            else None,
        )
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        page.goto(target_url, wait_until="load")
        page.wait_for_timeout(150)

        # Strict CSP meta tag present in live DOM
        csp_count = page.locator('meta[http-equiv="Content-Security-Policy"]').count()
        assert csp_count >= 1

        body_text = page.locator("body").inner_text()

        # Constitutional notice visible
        assert "advisory_only" in body_text or "non-clinical" in body_text.lower()
        for flag in (
            "clinical_action_authorized",
            "wet_lab_validation_required",
            "sentience_claimed",
        ):
            assert flag in body_text, f"Constitutional flag {flag} not visible in UI"

        # 6-runtime parity badge & Addendum #1 Canonical 10-Value Vector visible
        for rt_label in ("C99", "C++17", "Rust", "JVM", "JS", "Python"):
            assert rt_label in body_text, f"Parity Proof Matrix missing {rt_label}"
        assert "0.56" in body_text or "0.5599" in body_text
        assert "112" in body_text or "0.5333" in body_text

        # C64 40x25 PETSCII console & .P8 hex inspector visible
        assert "C64" in body_text or "PETSCII" in body_text
        assert re.search(r"b8\s*00|0a\s*00|COMPACT2|P8AF", body_text, re.I), (
            ".P8 hex inspector / header decode not visible in studio"
        )

        # Preset lockstep switching (subj07_w3d2 <-> golden_10)
        preset_select = None
        selects = page.locator("select")
        for idx in range(selects.count()):
            opt_text = selects.nth(idx).inner_text().lower()
            if "subj07" in opt_text and "golden" in opt_text:
                preset_select = selects.nth(idx)
                break
        if preset_select is not None:
            options = preset_select.locator("option")
            golden_val = None
            subj07_val = None
            for idx in range(options.count()):
                val = options.nth(idx).get_attribute("value") or ""
                txt = options.nth(idx).inner_text().lower()
                if "golden" in val.lower() or "golden" in txt:
                    golden_val = val
                if "subj07" in val.lower() or "subj07" in txt:
                    subj07_val = val
            assert golden_val and subj07_val
            preset_select.select_option(golden_val)
            page.wait_for_timeout(100)
            after_golden = page.locator("body").inner_text()
            assert "golden10" in after_golden or "60%" in after_golden or "0.56" in after_golden

            preset_select.select_option(subj07_val)
            page.wait_for_timeout(100)
            after_subj07 = page.locator("body").inner_text()
            assert "subj07" in after_subj07 and "184" in after_subj07
        else:
            golden_btn = page.get_by_role("button", name=re.compile(r"golden", re.I)).first
            subj_btn = page.get_by_role("button", name=re.compile(r"subj07", re.I)).first
            golden_btn.click()
            page.wait_for_timeout(100)
            assert "golden" in page.locator("body").inner_text().lower()
            subj_btn.click()
            page.wait_for_timeout(100)
            assert "184" in page.locator("body").inner_text()

        # Android Cart Tablet button state transitions
        page.get_by_role("button", name=re.compile(r"Start Session", re.I)).click()
        txt = page.locator("body").inner_text()
        assert "ACTIVE_SESSION" in txt and "GOOD" in txt

        page.get_by_role("button", name=re.compile(r"End Block", re.I)).click()
        txt = page.locator("body").inner_text()
        assert "BLOCK_COMPLETE" in txt

        page.get_by_role("button", name=re.compile(r"Instability", re.I)).click()
        txt = page.locator("body").inner_text()
        assert "INSTABILITY_FLAGGED" in txt and ("WARN" in txt or "DEGRADED" in txt)

        page.get_by_role("button", name=re.compile(r"End Session", re.I)).click()
        txt = page.locator("body").inner_text()
        assert "SESSION_ENDED" in txt

        # .LOG micro-summary validator (valid + malformed)
        log_candidates = page.locator(
            'input[placeholder*="PAT="], input[value*="PAT="], textarea[placeholder*="PAT="], '
            'input[id*="log" i], textarea[id*="log" i], input[aria-label*="log" i], textarea[aria-label*="log" i]'
        )
        assert log_candidates.count() >= 1, "Could not locate .LOG micro-summary input control"
        log_loc = log_candidates.first
        validate_btn = page.get_by_role(
            "button", name=re.compile(r"(validate|apply|parse).*log|apply.*summary", re.I)
        )

        valid_log = "PAT=golden10;SES=vector_v1;TYPE=canonical_check;N=10;M=0.56;G=0.30;VG=0.10;K=0.52"
        log_loc.fill(valid_log)
        log_loc.dispatch_event("change")
        if validate_btn.count() > 0:
            validate_btn.first.click()
        page.wait_for_timeout(100)
        body_valid = page.locator("body").inner_text()
        assert "golden10" in body_valid and "vector_v1" in body_valid

        bad_log = "MRN=12345;SES=bad;TYPE=t;N=10;M=0.50;G=0.30;VG=0.10;K=0.50"
        log_loc.fill(bad_log)
        log_loc.dispatch_event("change")
        if validate_btn.count() > 0:
            validate_btn.first.click()
        page.wait_for_timeout(100)
        body_invalid = page.locator("body").inner_text()
        assert re.search(r"invalid|reject|error|pii|forbidden|malformed", body_invalid, re.I), (
            "Malformed PII .LOG line did not surface an explicit validation error"
        )

        # Hit targets, DOM hygiene, and WCAG contrast in Dark Nocturnal theme
        _assert_hit_targets_and_dom_hygiene(page)
        _assert_wcag_contrast(page, "dark")

        # Toggle to Light Daylight Vellum theme and re-verify contrast + hygiene
        theme_btn = page.get_by_role(
            "button", name=re.compile(r"theme|light|dark|vellum|nocturnal", re.I)
        ).first
        before_theme = page.evaluate(
            "() => document.documentElement.getAttribute('data-theme') || document.body.getAttribute('data-theme') || 'dark'"
        )
        theme_btn.click()
        page.wait_for_timeout(100)
        after_theme = page.evaluate(
            "() => document.documentElement.getAttribute('data-theme') || document.body.getAttribute('data-theme') || ''"
        )
        assert after_theme != before_theme, "Theme toggle did not update data-theme"
        assert after_theme == "light"
        _assert_hit_targets_and_dom_hygiene(page)
        _assert_wcag_contrast(page, "light")

        # Toggle back to dark
        theme_btn.click()
        page.wait_for_timeout(50)
        reverted_theme = page.evaluate(
            "() => document.documentElement.getAttribute('data-theme') || document.body.getAttribute('data-theme') || ''"
        )
        assert reverted_theme == before_theme

        browser.close()

    assert not external_requests, f"Forbidden external network requests: {external_requests}"
    assert not console_errors, f"Browser console.error messages: {console_errors}"
    assert not page_errors, f"Browser pageerror exceptions: {page_errors}"
