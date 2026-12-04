"""Playwright Chrome E2E tests for workstation/ and port_bundle/ over http:// and file://."""

from __future__ import annotations

import functools
import http.server
import threading
from pathlib import Path
from typing import Iterator

import pytest
from playwright.sync_api import Page, sync_playwright

WORKSPACE = Path("/home/cowboy/teamwork_projects/zoe_gem1986_workstation")
WORKSTATION_DIR = WORKSPACE / "workstation"
PORT_BUNDLE_DIR = WORKSPACE / "port_bundle"
CHROME_PATH = "/usr/bin/google-chrome"
CHROME_ARGS = ["--no-sandbox", "--disable-dev-shm-usage"]

THEMES = ["gem-color", "sm124-mono", "dark-nocturnal"]
AES_WINDOWS = ["#win-vdi", "#win-live", "#win-cpm", "#win-inspector"]
SESSIONS = ["week2_day1", "week2_day3", "week3_day2", "week4_day1"]


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


def _serve_directory(directory: Path) -> tuple[http.server.ThreadingHTTPServer, int]:
    handler = functools.partial(_QuietHandler, directory=str(directory))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


def _target_url(bundle_name: str, mode: str) -> tuple[str, http.server.ThreadingHTTPServer | None]:
    bundle_dir = WORKSTATION_DIR if bundle_name == "workstation" else PORT_BUNDLE_DIR
    if mode == "http":
        server, port = _serve_directory(bundle_dir)
        return f"http://127.0.0.1:{port}/index.html", server
    return (bundle_dir / "index.html").resolve().as_uri(), None


def _attach_error_collectors(page: Page) -> dict[str, list[str]]:
    errors: dict[str, list[str]] = {
        "console_errors": [],
        "page_errors": [],
        "request_failed": [],
        "http_errors": [],
    }

    def on_console(msg: object) -> None:
        if getattr(msg, "type", None) == "error":
            errors["console_errors"].append(str(getattr(msg, "text", msg)))

    page.on("console", on_console)
    page.on("pageerror", lambda err: errors["page_errors"].append(str(err)))
    page.on(
        "requestfailed",
        lambda req: errors["request_failed"].append(f"{req.url}: {req.failure}"),
    )
    page.on(
        "response",
        lambda res: errors["http_errors"].append(f"{res.status} {res.url}")
        if res.status >= 400
        else None,
    )
    return errors


def _install_csp_listener(page: Page) -> None:
    page.evaluate(
        """() => {
            window.__cspViolations = [];
            document.addEventListener("securitypolicyviolation", (ev) => {
                window.__cspViolations.push({
                    violatedDirective: ev.violatedDirective,
                    blockedURI: ev.blockedURI,
                    sourceFile: ev.sourceFile,
                    lineNumber: ev.lineNumber
                });
            });
        }"""
    )


def _assert_zero_errors_and_zero_style_attrs(page: Page, errors: dict[str, list[str]]) -> None:
    csp_violations = page.evaluate("() => window.__cspViolations || []")
    assert errors["console_errors"] == [], f"Console errors: {errors['console_errors']}"
    assert errors["page_errors"] == [], f"Page errors: {errors['page_errors']}"
    assert errors["request_failed"] == [], f"Failed requests: {errors['request_failed']}"
    assert errors["http_errors"] == [], f"HTTP >=400 errors: {errors['http_errors']}"
    assert csp_violations == [], f"CSP violations: {csp_violations}"

    style_count = page.evaluate("() => document.querySelectorAll('[style]').length")
    assert style_count == 0, f"Expected zero [style] attributes, found {style_count}"


def _assert_canvas_non_blank(page: Page, selector: str) -> None:
    result = page.evaluate(
        """(sel) => {
            const c = document.querySelector(sel);
            if (!c) return { ok: false, reason: 'missing' };
            const rect = c.getBoundingClientRect();
            if (rect.width <= 0 || rect.height <= 0) return { ok: false, reason: 'hidden' };
            if (c.width <= 0 || c.height <= 0) return { ok: false, reason: 'zero-buffer' };
            const ctx = c.getContext('2d');
            if (!ctx) return { ok: false, reason: 'no-2d-context' };
            const data = ctx.getImageData(0, 0, c.width, c.height).data;
            const seen = new Set();
            const step = Math.max(4, Math.floor(data.length / 4000) * 4);
            for (let i = 0; i < data.length; i += step) {
                seen.add(`${data[i]},${data[i+1]},${data[i+2]},${data[i+3]}`);
                if (seen.size >= 2) return { ok: true, distinct: seen.size };
            }
            return { ok: false, reason: 'uniform-canvas', distinct: seen.size };
        }""",
        selector,
    )
    assert result["ok"], f"Canvas {selector} is blank/invalid: {result}"


def _check_theme_wcag_contrast(page: Page) -> list[dict[str, object]]:
    return page.evaluate(
        """() => {
            function parseRgba(str) {
                if (!str || str === 'transparent') return [0, 0, 0, 0];
                const m = str.match(/rgba?\\(\\s*(\\d+(?:\\.\\d+)?)[,\\s]+(\\d+(?:\\.\\d+)?)[,\\s]+(\\d+(?:\\.\\d+)?)(?:[,/\\s]+(\\d+(?:\\.\\d+)?))?\\s*\\)/i);
                if (!m) return null;
                return [
                    parseFloat(m[1]),
                    parseFloat(m[2]),
                    parseFloat(m[3]),
                    m[4] !== undefined ? parseFloat(m[4]) : 1.0
                ];
            }
            function compositeOver(fg, bg) {
                const a = fg[3];
                return [
                    fg[0] * a + bg[0] * (1 - a),
                    fg[1] * a + bg[1] * (1 - a),
                    fg[2] * a + bg[2] * (1 - a),
                    1.0
                ];
            }
            function resolveBackground(el) {
                const chain = [];
                let cur = el;
                while (cur && cur.nodeType === 1) {
                    const bg = parseRgba(getComputedStyle(cur).backgroundColor);
                    if (bg && bg[3] > 0) chain.push(bg);
                    cur = cur.parentElement;
                }
                let acc = [255, 255, 255, 1.0];
                for (let i = chain.length - 1; i >= 0; i--) {
                    acc = compositeOver(chain[i], acc);
                }
                return acc;
            }
            function relLum(rgb) {
                const chans = [rgb[0], rgb[1], rgb[2]].map((c) => {
                    const s = c / 255.0;
                    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
                });
                return 0.2126 * chans[0] + 0.7152 * chans[1] + 0.0722 * chans[2];
            }
            function contrastRatio(c1, c2) {
                const l1 = relLum(c1);
                const l2 = relLum(c2);
                const hi = Math.max(l1, l2);
                const lo = Math.min(l1, l2);
                return (hi + 0.05) / (lo + 0.05);
            }

            const failures = [];
            const selectors = [
                '.gem-menubar', '.gem-menu-title', '.gem-pill-btn',
                '.gem-title-text', '.gem-infobar', '.gem-tab', '.gem-btn',
                '.kpi-title', '.kpi-val', '.kpi-sub',
                '.vdi-frame-header', '.rules-strip > *',
                '.cpm-screen', '.code-viewer', '.gem-status-footer',
                '.research-notice', '.gem-desktop-footer', '.research-title',
                '.council-tag', '.const-flag', '.kernel-table th', '.kernel-table td',
                '.muted-note', '.slider-top', '.log-entry',
                '[data-accent="warn"]', '.warn', '.badge-warn', '.status-warn'
            ];
            const checked = new Set();
            for (const sel of selectors) {
                for (const el of document.querySelectorAll(sel)) {
                    if (checked.has(el)) continue;
                    checked.add(el);
                    const cs = getComputedStyle(el);
                    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width <= 1 || rect.height <= 1) continue;
                    if (el.hasAttribute('disabled') || el.getAttribute('aria-disabled') === 'true') continue;
                    const txt = (el.textContent || '').trim();
                    if (!txt) continue;
                    const fgRaw = parseRgba(cs.color);
                    if (!fgRaw) continue;
                    const bg = resolveBackground(el);
                    const fg = fgRaw[3] < 1.0 ? compositeOver(fgRaw, bg) : fgRaw;
                    const ratio = contrastRatio(fg, bg);
                    if (ratio < 4.5) {
                        failures.push({
                            selector: sel,
                            tag: el.tagName,
                            id: el.id || '',
                            cls: el.className || '',
                            text: txt.slice(0, 40),
                            color: cs.color,
                            bg: `rgb(${Math.round(bg[0])},${Math.round(bg[1])},${Math.round(bg[2])})`,
                            ratio: Number(ratio.toFixed(2))
                        });
                    }
                }
            }
            return failures;
        }"""
    )


def _check_visible_hit_targets(page: Page) -> list[dict[str, object]]:
    return page.evaluate(
        """() => {
            const failures = [];
            const selectors = [
                'button',
                'input[type="range"]',
                '.gem-gadget',
                '.gem-tab',
                '.gem-menu-title',
                '.gem-menu-item',
                '.gem-pill-btn',
                '.gem-btn',
                '.gem-alert-btn',
                '.fsel-item',
                '.file-upload-label'
            ];
            const seen = new Set();
            for (const sel of selectors) {
                for (const el of document.querySelectorAll(sel)) {
                    if (seen.has(el)) continue;
                    seen.add(el);
                    const cs = getComputedStyle(el);
                    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
                    if (el.classList.contains('visually-hidden')) continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 && rect.height === 0) continue;
                    const needWidth44 = (
                        el.classList.contains('gem-gadget') ||
                        el.matches('input[type="range"]') ||
                        el.classList.contains('gem-menu-item') ||
                        el.classList.contains('gem-tab') ||
                        el.classList.contains('file-upload-label')
                    );
                    if (rect.height < 43.9 || (needWidth44 && rect.width < 43.9)) {
                        failures.push({
                            selector: sel,
                            id: el.id || '',
                            cls: String(el.className || ''),
                            width: Number(rect.width.toFixed(1)),
                            height: Number(rect.height.toFixed(1))
                        });
                    }
                }
            }
            return failures;
        }"""
    )


def _open_view_menu_and_click(page: Page, item_pattern: str) -> None:
    view_btn = page.locator(".gem-menu-title", has_text="View").first
    view_btn.click()
    # Verify open dropdown menu items meet >= 44px height
    failures = _check_visible_hit_targets(page)
    assert failures == [], f"Menu item hit target failures with View open: {failures}"
    item = page.locator(".gem-menu-item:visible").filter(has_text=item_pattern).first
    item.click()


@pytest.fixture(scope="module")
def chrome_browser() -> Iterator[object]:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=CHROME_ARGS,
        )
        yield browser
        browser.close()


@pytest.mark.parametrize("bundle_name", ["workstation", "port_bundle"])
@pytest.mark.parametrize("mode", ["http", "file"])
def test_workstation_e2e_themes_layout_dnd_modals_and_inspector(
    chrome_browser: object,
    bundle_name: str,
    mode: str,
) -> None:
    url, server = _target_url(bundle_name, mode)
    context = chrome_browser.new_context(viewport={"width": 1366, "height": 900})
    page = context.new_page()
    errors = _attach_error_collectors(page)

    try:
        page.goto(url, wait_until="load")
        _install_csp_listener(page)
        page.wait_for_timeout(150)

        # 1. Menu bar structure (Desk | File | Lenses | Cartridge | View)
        menu_titles = [
            t.strip() for t in page.locator(".gem-menu-title").all_inner_texts()
        ]
        for expected_menu in ("Desk", "File", "Lenses", "Cartridge", "View"):
            assert expected_menu in menu_titles, f"Missing menu '{expected_menu}' in {menu_titles}"

        # 2. Initial zero [style], zero errors, non-blank VDI canvases, hit targets
        _assert_zero_errors_and_zero_style_attrs(page, errors)
        _assert_canvas_non_blank(page, "#vdiMainCanvas")
        _assert_canvas_non_blank(page, "#vdiTrendCanvas")
        hit_failures = _check_visible_hit_targets(page)
        assert hit_failures == [], f"Initial hit target failures: {hit_failures}"

        # 3. Verify all 3 themes (gem-color, sm124-mono, dark-nocturnal) and WCAG >= 4.5:1
        theme_menu_labels = {
            "gem-color": "GEM Color",
            "sm124-mono": "SM124",
            "dark-nocturnal": "Dark Nocturnal",
        }
        for theme_id in THEMES:
            _open_view_menu_and_click(page, theme_menu_labels[theme_id])
            page.wait_for_timeout(80)
            active_theme = page.evaluate(
                "() => document.body.getAttribute('data-theme') || document.documentElement.getAttribute('data-theme')"
            )
            assert active_theme == theme_id, f"Expected theme {theme_id}, got {active_theme}"
            contrast_failures = _check_theme_wcag_contrast(page)
            assert contrast_failures == [], (
                f"WCAG contrast < 4.5:1 in theme {theme_id}: {contrast_failures}"
            )
            _assert_canvas_non_blank(page, "#vdiMainCanvas")

        # Return to gem-color
        _open_view_menu_and_click(page, "GEM Color")

        # 4. Single | Tiled AES layout toggle & zero-.style. drag-and-snap across 4 AES windows
        _open_view_menu_and_click(page, "Tiled")
        page.wait_for_timeout(100)
        layout = page.locator(".gem-desktop").get_attribute("data-aes-layout")
        assert layout == "tiled", f"Expected tiled layout, got {layout}"

        for win_sel in AES_WINDOWS:
            assert page.locator(win_sel).is_visible(), f"{win_sel} must be visible in tiled mode"
        _assert_canvas_non_blank(page, "#liveSparkCanvas")

        # Check hit targets across all 4 visible windows (including input[type="range"] and .gem-gadget)
        tiled_hit_failures = _check_visible_hit_targets(page)
        assert tiled_hit_failures == [], f"Tiled mode hit target failures: {tiled_hit_failures}"

        slot_vdi_before = page.locator("#win-vdi").get_attribute("data-aes-slot")
        slot_insp_before = page.locator("#win-inspector").get_attribute("data-aes-slot")
        assert slot_vdi_before != slot_insp_before

        page.locator("#win-vdi .gem-titlebar").drag_to(page.locator("#win-inspector .gem-titlebar"))
        page.wait_for_timeout(100)

        slot_vdi_after = page.locator("#win-vdi").get_attribute("data-aes-slot")
        slot_insp_after = page.locator("#win-inspector").get_attribute("data-aes-slot")
        assert slot_vdi_after == slot_insp_before, "Drag-and-snap did not swap source slot"
        assert slot_insp_after == slot_vdi_before, "Drag-and-snap did not swap target slot"
        _assert_zero_errors_and_zero_style_attrs(page, errors)

        # 5. Canonical 10-Value Test Vector & 21-Point Kernel inside #win-inspector
        insp_text = page.locator("#win-inspector").inner_text()
        assert "0.56" in insp_text
        for p8_val in ("51", "102", "128", "166", "179", "204", "230", "26", "153", "191"):
            assert p8_val in insp_text, f"Missing canonical P8 value {p8_val} in #win-inspector"

        # 6. Switch back to Single mode and verify only 1 active window visible
        _open_view_menu_and_click(page, "Single")
        page.wait_for_timeout(80)
        assert page.locator(".gem-desktop").get_attribute("data-aes-layout") == "single"
        visible_wins = [sel for sel in AES_WINDOWS if page.locator(sel).is_visible()]
        assert len(visible_wins) == 1, f"Expected 1 visible window in single mode, got {visible_wins}"

        # Activate VDI window via tab
        page.locator(".gem-tab[data-tab='vdi'], .gem-tab[data-window='vdi']").first.click()
        assert page.locator("#win-vdi").is_visible()

        # 7. Switch across all 4 subj07 sessions and verify KPI readouts update
        seen_kpis = set()
        for sid in SESSIONS:
            page.locator(f"button[data-session='{sid}']").click()
            page.wait_for_timeout(50)
            a70 = page.locator("#kpiA70").inner_text().strip()
            kphi = page.locator("#kpiKphi").inner_text().strip()
            assert a70 not in ("", "--")
            assert kphi not in ("", "--")
            seen_kpis.add((a70, kphi))
        assert len(seen_kpis) >= 3, f"Expected session switching to update KPIs, got {seen_kpis}"

        # 8. Open & close fsel_input() modal + check file-upload label hit target
        page.locator("#btnOpenFsel").click()
        page.wait_for_timeout(80)
        assert page.locator("#gemFselBackdrop").is_visible()
        fsel_failures = _check_visible_hit_targets(page)
        assert fsel_failures == [], f"fsel modal hit target failures: {fsel_failures}"
        page.locator("#btnFselCancel").click()
        page.wait_for_timeout(60)
        assert not page.locator("#gemFselBackdrop").is_visible()

        # 9. Trigger & dismiss form_alert() modal via Desk -> About
        page.locator(".gem-menu-title", has_text="Desk").first.click()
        page.locator("#menuAbout").click()
        page.wait_for_timeout(80)
        assert page.locator("#gemAlertBackdrop").is_visible()
        alert_failures = _check_visible_hit_targets(page)
        assert alert_failures == [], f"form_alert modal hit target failures: {alert_failures}"
        _assert_canvas_non_blank(page, "#gemAlertIconCanvas")
        alert_btn = page.locator("#gemAlertButtons button").first
        alert_btn.click()
        page.wait_for_timeout(60)
        assert not page.locator("#gemAlertBackdrop").is_visible()

        _assert_zero_errors_and_zero_style_attrs(page, errors)
    finally:
        context.close()
        if server is not None:
            server.shutdown()
            server.server_close()
