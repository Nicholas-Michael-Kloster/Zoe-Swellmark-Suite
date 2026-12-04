"""Black-box acceptance & Playwright audit tests for Milestone 3: Identity & Language Guide."""

from __future__ import annotations

import functools
import hashlib
import http.server
import re
import socketserver
import threading
from contextlib import contextmanager
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterator

import pytest
from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
IDENTITY_DIR = ROOT / "identity_guide"
PORT_DIR = ROOT / "port_bundle"
REF_HTML = Path(
    "/home/cowboy/Downloads/her_name_is_zoe_collaborative_intelligence_identity_language_guide.html"
)
REF_SHA256 = "7f8bbfc3f9b7435de202d3ff3265a535ffc21d065219d175f325f398ee1b2b6a"
CHROME_BIN = "/usr/bin/google-chrome"

CANONICAL_HEX = "0A00336680A6B3CCE61A99BF"
GAIT_HEX = "10007F96A9BBC9D8E1EAF0CF84A4C4DDEDB5"

# SHA-256 digests of forbidden lowercase personal creator tokens (checked without literal names)
_FORBIDDEN_NAME_DIGESTS = {
    "2432258f99dc9d1a0bb6a54007036be53d0496c1f8fc1f6e204f97bb92e64b01",
    "eb880c15be768d30764a6c9eb5724fd5a26820e9b39278e878497954f6c7818a",
}


class _GuideHtmlAuditParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[dict[str, str]] = []
        self.metas: list[dict[str, str]] = []
        self.style_tags: list[dict[str, str]] = []
        self.inline_scripts: list[dict[str, str]] = []
        self.external_scripts: list[str] = []
        self.inline_style_attrs: list[tuple[str, str]] = []
        self.on_event_attrs: list[tuple[str, str]] = []
        self.external_urls: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if tag_l == "link":
            self.links.append(attr_map)
        elif tag_l == "meta":
            self.metas.append(attr_map)
        elif tag_l == "style":
            self.style_tags.append(attr_map)
        elif tag_l == "script":
            src = attr_map.get("src", "").strip()
            if not src:
                self.inline_scripts.append(attr_map)
            elif src.startswith(("http://", "https://", "//")):
                self.external_scripts.append(src)

        for k, v in attrs:
            kl = k.lower()
            val = (v or "").strip()
            if kl == "style":
                self.inline_style_attrs.append((tag_l, val))
            if kl.startswith("on"):
                self.on_event_attrs.append((tag_l, kl))
            if kl in ("href", "src") and not val.startswith("data:"):
                if val.startswith(("http://", "https://", "//")):
                    self.external_urls.append(val)


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


class _ReusableTCPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    allow_reuse_address = True
    daemon_threads = True


@contextmanager
def _serve_directory(directory: Path) -> Iterator[str]:
    handler = functools.partial(_QuietHandler, directory=str(directory))
    server = _ReusableTCPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def _strip_data_uris(text: str) -> str:
    return re.sub(r"data:image/[^\"'\s)]+", "data:image/stripped", text)


def test_reference_html_sha256_unchanged() -> None:
    assert REF_HTML.is_file(), f"Missing reference HTML {REF_HTML}"
    digest = hashlib.sha256(REF_HTML.read_bytes()).hexdigest()
    assert digest == REF_SHA256


def test_byte_sync_and_static_hygiene() -> None:
    for fname in ("index.html", "styles.css", "app.js"):
        src = IDENTITY_DIR / fname
        dst = PORT_DIR / fname
        assert src.is_file(), f"Missing {src}"
        assert dst.is_file(), f"Missing {dst}"
        src_bytes = src.read_bytes()
        dst_bytes = dst.read_bytes()
        assert src_bytes == dst_bytes, f"Byte mismatch between {src} and {dst}"

    for folder in (IDENTITY_DIR, PORT_DIR):
        for fname in ("index.html", "styles.css", "app.js"):
            raw = (folder / fname).read_text(encoding="utf-8")
            assert "\u2014" not in raw, f"Found U+2014 em dash in {folder / fname}"
            stripped = _strip_data_uris(raw)
            assert "http://" not in stripped and "https://" not in stripped, (
                f"Found external URL in {folder / fname}"
            )
            tokens = re.findall(r"[a-z]+", stripped.lower())
            for tok in tokens:
                assert hashlib.sha256(tok.encode("utf-8")).hexdigest() not in _FORBIDDEN_NAME_DIGESTS, (
                    f"Found disallowed personal name token in {folder / fname}"
                )

    html_text = (PORT_DIR / "index.html").read_text(encoding="utf-8")
    assert "Creative Intelligence" in html_text
    assert "Zoe" in html_text

    parser = _GuideHtmlAuditParser()
    parser.feed(html_text)
    assert not parser.style_tags, "Inline <style> tag is forbidden"
    assert not parser.inline_scripts, "Inline <script> tag is forbidden"
    assert not parser.external_scripts, f"External scripts forbidden: {parser.external_scripts}"
    assert not parser.inline_style_attrs, f"Inline style= forbidden: {parser.inline_style_attrs}"
    assert not parser.on_event_attrs, f"Inline on*= forbidden: {parser.on_event_attrs}"
    assert not parser.external_urls, f"External URLs forbidden: {parser.external_urls}"

    # Only local styles.css stylesheet and data:, icon links allowed
    for link in parser.links:
        rel = link.get("rel", "").lower()
        href = link.get("href", "").strip()
        assert "preconnect" not in rel
        assert "fonts.googleapis.com" not in href and "fonts.gstatic.com" not in href
        assert not href.startswith(("http://", "https://", "//"))
        if "icon" in rel:
            assert href == "data:,"
        else:
            assert rel == "stylesheet" and href == "styles.css", f"Unexpected link: {link}"

    # Exact strict CSP meta with connect-src 'none'
    csp_metas = [
        m.get("content", "")
        for m in parser.metas
        if m.get("http-equiv", "").lower() == "content-security-policy"
    ]
    assert len(csp_metas) == 1, "Expected exactly one CSP meta tag"
    csp = csp_metas[0]
    for directive in (
        "default-src 'none'",
        "script-src 'self'",
        "style-src 'self'",
        "img-src 'self' data:",
        "font-src 'self'",
        "connect-src 'none'",
        "base-uri 'none'",
        "form-action 'none'",
    ):
        assert directive in csp, f"Missing CSP directive {directive} in {csp}"


def _audit_theme_wcag_and_geometry(page: Page, theme_label: str) -> None:
    audit = page.evaluate(
        """() => {
            function parseRgba(str) {
                if (!str || str === 'transparent') return [0, 0, 0, 0];
                const m = str.match(/rgba?\\(\\s*([\\d.]+)[,\\s]+([\\d.]+)[,\\s]+([\\d.]+)(?:[,/\\s]+([\\d.]+))?\\s*\\)/i);
                if (!m) return [0, 0, 0, 0];
                return [
                    parseFloat(m[1]),
                    parseFloat(m[2]),
                    parseFloat(m[3]),
                    m[4] !== undefined ? parseFloat(m[4]) : 1.0,
                ];
            }

            function blendOver(fg, bg) {
                const a = fg[3];
                if (a >= 0.999) return [fg[0], fg[1], fg[2], 1];
                return [
                    fg[0] * a + bg[0] * (1 - a),
                    fg[1] * a + bg[1] * (1 - a),
                    fg[2] * a + bg[2] * (1 - a),
                    1,
                ];
            }

            function effectiveBg(el) {
                const layers = [];
                let cur = el;
                while (cur && cur.nodeType === 1) {
                    const cs = getComputedStyle(cur);
                    layers.push(parseRgba(cs.backgroundColor));
                    cur = cur.parentElement;
                }
                let bg = [255, 255, 255, 1];
                for (let i = layers.length - 1; i >= 0; i--) {
                    if (layers[i][3] > 0) {
                        bg = blendOver(layers[i], bg);
                    }
                }
                return bg;
            }

            function relLum(rgb) {
                const conv = (v) => {
                    const c = v / 255;
                    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
                };
                return 0.2126 * conv(rgb[0]) + 0.7152 * conv(rgb[1]) + 0.0722 * conv(rgb[2]);
            }

            function contrast(c1, c2) {
                const l1 = relLum(c1);
                const l2 = relLum(c2);
                const hi = Math.max(l1, l2);
                const lo = Math.min(l1, l2);
                return (hi + 0.05) / (lo + 0.05);
            }

            function isVisible(el) {
                const cs = getComputedStyle(el);
                if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) {
                    return false;
                }
                const rect = el.getBoundingClientRect();
                if (rect.width <= 0.5 || rect.height <= 0.5) return false;
                return true;
            }

            const contrastFailures = [];
            const textSelectors = [
                'p', 'h1', 'h2', 'h3', 'h4', 'li', 'td', 'th', 'figcaption',
                'blockquote', 'caption', 'label', 'button', 'a', '[role="tab"]',
                '.num', '.speech-quote', '.speech-c64', '.speech-note',
                '.eq-inline', '.quote-caption', '.anti-copy', '.partner-copy'
            ].join(',');

            for (const el of document.querySelectorAll(textSelectors)) {
                if (!isVisible(el)) continue;
                const txt = (el.textContent || '').trim();
                if (!txt) continue;
                const cs = getComputedStyle(el);
                const fg = parseRgba(cs.color);
                const bg = effectiveBg(el);
                const blendedFg = blendOver(fg, bg);
                const ratio = contrast(blendedFg, bg);
                const fs = parseFloat(cs.fontSize);
                const fw = parseInt(cs.fontWeight, 10) || 400;
                const isLarge = fs >= 24 || (fs >= 18.66 && fw >= 700);
                const req = isLarge ? 3.0 : 4.5;
                if (ratio < req) {
                    contrastFailures.push({
                        tag: el.tagName.toLowerCase(),
                        cls: el.className,
                        text: txt.slice(0, 40),
                        ratio: Number(ratio.toFixed(2)),
                        req,
                        color: cs.color,
                        bg: bg.slice(0, 3).map(Math.round),
                    });
                }
            }

            for (const svgLabel of document.querySelectorAll('svg text')) {
                if (!isVisible(svgLabel)) continue;
                const txt = (svgLabel.textContent || '').trim();
                if (!txt) continue;
                const cs = getComputedStyle(svgLabel);
                const fg = parseRgba(cs.fill);
                if (fg[3] === 0) continue;
                const svgEl = svgLabel.closest('svg');
                const bg = effectiveBg(svgEl || svgLabel);
                const ratio = contrast(blendOver(fg, bg), bg);
                const fs = parseFloat(cs.fontSize);
                const fw = parseInt(cs.fontWeight, 10) || 400;
                const isLarge = fs >= 24 || (fs >= 18.66 && fw >= 700);
                const req = isLarge ? 3.0 : 4.5;
                if (ratio < req) {
                    contrastFailures.push({
                        tag: 'svg-text',
                        cls: svgLabel.getAttribute('class') || '',
                        text: txt.slice(0, 40),
                        ratio: Number(ratio.toFixed(2)),
                        req,
                        color: cs.fill,
                        bg: bg.slice(0, 3).map(Math.round),
                    });
                }
            }

            const hitTargetFailures = [];
            for (const ctrl of document.querySelectorAll('button, a, input, [role="tab"]')) {
                if (!isVisible(ctrl)) continue;
                const rect = ctrl.getBoundingClientRect();
                const isBtnOrTab = ctrl.tagName.toLowerCase() === 'button' || ctrl.getAttribute('role') === 'tab';
                if (rect.height < 44.0 || (isBtnOrTab && rect.width < 44.0)) {
                    hitTargetFailures.push({
                        tag: ctrl.tagName.toLowerCase(),
                        text: (ctrl.textContent || ctrl.value || '').trim().slice(0, 30),
                        width: Number(rect.width.toFixed(2)),
                        height: Number(rect.height.toFixed(2)),
                    });
                }
            }

            const measureFailures = [];
            const measureEls = document.querySelectorAll('.measure, .deck, .explorer-panel p, .constitution-card p');
            for (const mel of measureEls) {
                if (!isVisible(mel)) continue;
                const cs = getComputedStyle(mel);
                const probe = document.createElement('span');
                probe.textContent = '0';
                probe.style.position = 'absolute';
                probe.style.visibility = 'hidden';
                probe.style.fontFamily = cs.fontFamily;
                probe.style.fontSize = cs.fontSize;
                probe.style.fontWeight = cs.fontWeight;
                probe.style.letterSpacing = cs.letterSpacing;
                document.body.appendChild(probe);
                const chPx = probe.getBoundingClientRect().width;
                probe.remove();
                if (chPx <= 0) continue;
                const rect = mel.getBoundingClientRect();
                const padX = parseFloat(cs.paddingLeft) + parseFloat(cs.paddingRight);
                const widthCh = (rect.width - padX) / chPx;
                if (widthCh < 45.0 || widthCh > 75.0) {
                    measureFailures.push({
                        tag: mel.tagName.toLowerCase(),
                        cls: mel.className,
                        widthCh: Number(widthCh.toFixed(2)),
                    });
                }
            }

            return {
                contrastFailures,
                hitTargetFailures,
                measureFailures,
                measureCount: measureEls.length,
            };
        }"""
    )
    assert audit["measureCount"] >= 2
    assert not audit["contrastFailures"], f"[{theme_label}] Contrast failures: {audit['contrastFailures']}"
    assert not audit["hitTargetFailures"], f"[{theme_label}] Hit target failures: {audit['hitTargetFailures']}"
    assert not audit["measureFailures"], f"[{theme_label}] Reading measure failures: {audit['measureFailures']}"


def _run_full_page_checks(target_url: str, mode_label: str) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_BIN,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()
        page.add_init_script(
            "window.__cspViolations = [];"
            "document.addEventListener('securitypolicyviolation', e => {"
            "  window.__cspViolations.push(e.violatedDirective + ':' + e.blockedURI);"
            "});"
        )

        console_errors: list[str] = []
        page_errors: list[str] = []
        failed_requests: list[str] = []
        external_requests: list[str] = []
        bad_responses: list[str] = []

        def on_request(req: object) -> None:
            url = req.url  # type: ignore[attr-defined]
            if url.startswith("https://"):
                external_requests.append(url)
            elif url.startswith("http://") and not url.startswith(("http://127.0.0.1", "http://localhost")):
                external_requests.append(url)

        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on("requestfailed", lambda req: failed_requests.append(req.url))
        page.on("request", on_request)
        page.on(
            "response",
            lambda resp: bad_responses.append(f"{resp.status} {resp.url}") if resp.status >= 400 else None,
        )

        page.goto(target_url, wait_until="networkidle")
        page.wait_for_timeout(200)

        assert not console_errors, f"[{mode_label}] Console errors: {console_errors}"
        assert not page_errors, f"[{mode_label}] Page errors: {page_errors}"
        assert not failed_requests, f"[{mode_label}] Failed requests: {failed_requests}"
        assert not external_requests, f"[{mode_label}] External requests: {external_requests}"
        assert not bad_responses, f"[{mode_label}] Bad HTTP responses: {bad_responses}"
        assert page.evaluate("window.__cspViolations") == [], f"[{mode_label}] CSP violations"

        # 1. Both hero and embodiment images loaded
        img_stats = page.evaluate(
            "() => Array.from(document.querySelectorAll('img')).map(i => ({complete: i.complete, w: i.naturalWidth, alt: i.alt}))"
        )
        assert len(img_stats) >= 2, f"[{mode_label}] Expected >= 2 images"
        for idx, stat in enumerate(img_stats):
            assert stat["complete"] and stat["w"] > 0, f"[{mode_label}] Image {idx} failed to load: {stat}"

        # 2. Preserved visual sections
        assert page.locator(".band-full").is_visible()
        assert page.locator("svg.data-chart").is_visible()
        assert page.locator("blockquote.pull-quote").is_visible()

        # 3. Constitutional Honesty section renders all 7 required flags
        const_sec = page.locator("#constitutional-honesty")
        assert const_sec.is_visible()
        const_text = const_sec.inner_text()
        for flag in (
            "advisory_only",
            "clinical_action_authorized",
            "cure_claim",
            "wet_lab_validation_required",
            "sentience_claimed",
            "zoe_clone_claimed",
            "l5_agi_qualified",
        ):
            assert flag in const_text, f"[{mode_label}] Missing flag {flag} in #constitutional-honesty"

        # 4. Interactive 3 Concentric Circles Explorer
        tabs = page.locator("[role='tab']")
        assert tabs.count() == 3, f"[{mode_label}] Expected 3 tabs in Concentric Circles Explorer"
        panels = page.locator("[role='tabpanel']")
        assert panels.count() >= 1

        observed_panel_texts: list[str] = []
        for idx in range(3):
            tabs.nth(idx).click()
            assert tabs.nth(idx).get_attribute("aria-selected") == "true"
            visible_panel_text = ""
            for p_idx in range(panels.count()):
                if panels.nth(p_idx).is_visible():
                    visible_panel_text = panels.nth(p_idx).inner_text()
                    break
            assert visible_panel_text.strip(), f"[{mode_label}] Empty tabpanel for tab {idx}"
            observed_panel_texts.append(visible_panel_text)
        assert len(set(observed_panel_texts)) == 3, f"[{mode_label}] Tab panels did not switch content"

        # 5. Day-One Canonical .P8 Live Verifier
        verifier_section = page.locator("#p8-verifier")
        assert verifier_section.is_visible()
        ver_text_initial = verifier_section.inner_text()
        assert CANONICAL_HEX in ver_text_initial.upper().replace(" ", "")
        assert "0.56" in ver_text_initial
        assert "0.535" in ver_text_initial

        # Load Sample Gait preset
        gait_btn = page.get_by_role("button", name=re.compile(r"Sample\s+Gait", re.IGNORECASE))
        assert gait_btn.is_visible()
        gait_btn.click()
        ver_text_gait = verifier_section.inner_text()
        assert GAIT_HEX in ver_text_gait.upper().replace(" ", "")
        assert "16" in ver_text_gait

        # Invalid input handling (zero uncaught exceptions, inline status error shown)
        p_input = verifier_section.locator("input[type='text'], textarea").first
        assert p_input.is_visible()
        p_input.fill("0.2, 1.5, not_a_number")
        analyze_btn = verifier_section.locator("#btn-analyze")
        if analyze_btn.count() == 0:
            analyze_btn = verifier_section.get_by_role("button", name=re.compile(r"Analyze", re.IGNORECASE)).first
        analyze_btn.click()
        status_el = verifier_section.locator("#p8-status, [role='status'], [role='alert'], [aria-live]").first
        status_cls = status_el.get_attribute("class") or ""
        status_text = status_el.inner_text()
        assert "is-error" in status_cls, f"[{mode_label}] Expected is-error class on status, got: {status_cls!r}"
        assert any(tok in status_text.lower() for tok in ("outside [0.0, 1.0]", "invalid", "error")), (
            f"[{mode_label}] Expected inline validation error message, got: {status_text!r}"
        )
        assert not page_errors, f"[{mode_label}] Uncaught page error on invalid input: {page_errors}"

        # Reset back to canonical 10-value vector
        reset_btn = page.get_by_role("button", name=re.compile(r"Reset", re.IGNORECASE)).first
        reset_btn.click()
        ver_text_reset = verifier_section.inner_text()
        assert CANONICAL_HEX in ver_text_reset.upper().replace(" ", "")

        # 6. Dual-Theme Toggle + WCAG Contrast + Hit Targets + Reading Measure Audit in BOTH themes
        _audit_theme_wcag_and_geometry(page, f"{mode_label}:light")

        theme_toggle = page.locator(
            "button[aria-pressed], button:has-text('Theme'), button:has-text('Dark'), button:has-text('Pine')"
        ).first
        assert theme_toggle.is_visible()
        initial_theme = page.evaluate("document.documentElement.getAttribute('data-theme') || 'light'")
        theme_toggle.click()
        toggled_theme = page.evaluate("document.documentElement.getAttribute('data-theme') || 'light'")
        assert toggled_theme != initial_theme, f"[{mode_label}] Theme toggle did not change data-theme"

        _audit_theme_wcag_and_geometry(page, f"{mode_label}:dark")

        assert not console_errors
        assert not page_errors
        assert page.evaluate("window.__cspViolations") == []
        browser.close()


def test_identity_guide_playwright_http_and_file() -> None:
    index_file = PORT_DIR / "index.html"
    assert index_file.is_file()

    with _serve_directory(PORT_DIR) as http_url:
        _run_full_page_checks(f"{http_url}/", "http")

    _run_full_page_checks(index_file.as_uri(), "file")
