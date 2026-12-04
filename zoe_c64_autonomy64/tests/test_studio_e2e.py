"""Playwright + /usr/bin/google-chrome E2E verification of port_bundle/ over http:// and file://."""

from __future__ import annotations

import base64
import functools
import http.server
import re
import socketserver
import threading
from pathlib import Path

import pytest
from playwright.sync_api import Page, sync_playwright

from bridge.am1_c64_sender import encode_c64_frame
from zoe_c64.constants import GOLDEN_AUTOSMALL_HEX, T_050
from zoe_c64.non_exo import FreeGaitInput, StsInput, p_free_gait, p_sts
from zoe_c64.p8_format import (
    compute_k_uniform_bytes,
    count_above_bytes,
    decode_p8_small,
    decode_p8af,
)

ROOT = Path(__file__).resolve().parent.parent
PORT_BUNDLE = ROOT / "port_bundle"
BIN_6502 = ROOT / "c64" / "build" / "auto8_6502.bin"
KNEE_P8 = ROOT / "c64" / "build" / "KNEEW3D2.P8"
ENGINE_JS = PORT_BUNDLE / "c64_engine.js"

CHROME_PATH = "/usr/bin/google-chrome"
CHROME_ARGS = ["--no-sandbox", "--disable-dev-shm-usage"]

INLINE_ATTR_SELECTOR = (
    "[style], [onclick], [onchange], [oninput], [onload], [onsubmit], [onkeydown], [onkeyup]"
)


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return


def _start_http_server(directory: Path) -> tuple[socketserver.TCPServer, str]:
    handler = functools.partial(_QuietHandler, directory=str(directory))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, f"http://127.0.0.1:{port}/index.html"


def _assert_no_inline_attrs(page: Page, context_label: str) -> None:
    count = page.locator(INLINE_ATTR_SELECTOR).count()
    assert count == 0, f"found {count} forbidden inline style/event attributes ({context_label})"


def _assert_wcag_contrast_and_targets(page: Page, theme: str) -> None:
    """Verify interactive hit targets >= 44px and WCAG contrast >= 4.5:1 text / >= 3.0:1 UI."""
    metrics = page.evaluate(
        """() => {
            function parseRgb(str) {
                const m = str.match(/rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)(?:,\\s*([\\d.]+))?\\)/);
                if (!m) return null;
                return [Number(m[1]), Number(m[2]), Number(m[3]), m[4] === undefined ? 1 : Number(m[4])];
            }
            function relLum(rgb) {
                const s = rgb.slice(0, 3).map(v => {
                    const c = v / 255;
                    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
                });
                return 0.2126 * s[0] + 0.7152 * s[1] + 0.0722 * s[2];
            }
            function effectiveBg(el) {
                let cur = el;
                while (cur) {
                    const bg = parseRgb(getComputedStyle(cur).backgroundColor);
                    if (bg && bg[3] > 0.1) return bg;
                    cur = cur.parentElement;
                }
                return [0, 0, 0, 1];
            }
            function ratio(fg, bg) {
                const l1 = relLum(fg), l2 = relLum(bg);
                return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
            }

            const smallTargets = [];
            for (const el of document.querySelectorAll('button, [role="tab"], select, input[type="range"], input[type="file"], a[href]')) {
                const r = el.getBoundingClientRect();
                if (r.width === 0 && r.height === 0) continue;
                if (r.height < 43.5) {
                    smallTargets.push({tag: el.tagName, id: el.id, text: (el.textContent || '').trim().slice(0, 30), h: r.height, w: r.width});
                }
            }

            const lowContrast = [];
            for (const el of document.querySelectorAll('body, h1, h2, h3, p, label, button, [role="tab"], pre')) {
                const r = el.getBoundingClientRect();
                if (r.width === 0 && r.height === 0) continue;
                const cs = getComputedStyle(el);
                const fg = parseRgb(cs.color);
                const bg = effectiveBg(el);
                if (!fg || !bg) continue;
                const cr = ratio(fg, bg);
                const fontSize = parseFloat(cs.fontSize) || 16;
                const isLarge = fontSize >= 24 || (fontSize >= 18.66 && Number(cs.fontWeight) >= 700);
                const minReq = isLarge ? 3.0 : 4.5;
                if (cr < minReq) {
                    lowContrast.push({tag: el.tagName, id: el.id, cr: Number(cr.toFixed(2)), minReq});
                }
            }
            return {smallTargets, lowContrast};
        }"""
    )
    assert not metrics["smallTargets"], f"theme={theme} targets < 44px: {metrics['smallTargets']}"
    assert not metrics["lowContrast"], f"theme={theme} WCAG contrast failures: {metrics['lowContrast']}"


def test_embedded_6502_bytecode_matches_assembled_bin() -> None:
    """port_bundle/c64_engine.js embeds the exact assembled $C000 bytecode from auto8_6502.bin."""
    assert BIN_6502.is_file(), f"missing {BIN_6502}"
    assert ENGINE_JS.is_file(), f"missing {ENGINE_JS}"
    js_src = ENGINE_JS.read_text(encoding="utf-8")
    m = re.search(r"new\s+Uint8Array\(\s*\[([^\]]+)\]\s*\)", js_src, re.DOTALL)
    assert m is not None, "could not find embedded Uint8Array([...]) in c64_engine.js"
    embedded = bytes(int(tok.strip(), 0) for tok in m.group(1).split(",") if tok.strip())
    assert embedded == BIN_6502.read_bytes(), "embedded $C000 bytecode does not match auto8_6502.bin"


@pytest.mark.parametrize("mode", ["http", "file"])
def test_studio_e2e_all_tabs_themes_and_parity(mode: str, tmp_path: Path) -> None:
    """Verify zero errors, zero external requests, zero inline styles, 3 themes, 4 tabs, and VM parity."""
    assert (PORT_BUNDLE / "index.html").is_file()
    httpd = None
    if mode == "http":
        httpd, target_url = _start_http_server(PORT_BUNDLE)
    else:
        target_url = (PORT_BUNDLE / "index.html").resolve().as_uri()

    console_errors: list[str] = []
    page_errors: list[str] = []
    external_requests: list[str] = []

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=CHROME_PATH, args=CHROME_ARGS)
            context = browser.new_context(viewport={"width": 1280, "height": 900})
            page = context.new_page()

            page.on(
                "console",
                lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
            )
            page.on("pageerror", lambda exc: page_errors.append(str(exc)))

            def _track_req(req) -> None:
                url = req.url
                if not (
                    url.startswith("http://127.0.0.1:")
                    or url.startswith("file://")
                    or url.startswith("data:")
                    or url.startswith("blob:")
                ):
                    external_requests.append(url)

            page.on("request", _track_req)
            page.goto(target_url, wait_until="load")

            # Verify 3 themes: WCAG contrast, hit targets, no inline attrs
            for theme in ("c64", "nocturnal", "vellum"):
                theme_btn = page.locator(f'[data-theme-select="{theme}"]')
                assert theme_btn.count() == 1
                theme_btn.click()
                active_theme = page.evaluate(
                    "() => document.documentElement.getAttribute('data-theme')"
                )
                assert active_theme == theme
                _assert_wcag_contrast_and_targets(page, theme)
                _assert_no_inline_attrs(page, f"{mode}/{theme}")

            tabs = page.locator('[role="tab"]')
            assert tabs.count() == 4, f"expected 4 ARIA tabs, got {tabs.count()}"

            # Tab 1: Autonomy Console 64 CRT (AUTOSMALL, AUTO8FULL, AUTOCON64, 2-session compare, guards)
            tabs.nth(0).click()
            crt_screen = page.locator("#crt-screen")
            assert len(crt_screen.inner_text().strip()) > 40

            page.select_option("#console-program", "AUTOCON64")
            assert "SUBJ07" in crt_screen.inner_text()

            page.select_option("#console-preset", "KNEEW3D2.P8")
            assert "KNEE" in crt_screen.inner_text().upper()

            page.locator("#compare-toggle-btn").click()
            assert page.locator("#compare-toggle-btn").get_attribute("aria-pressed") == "true"

            # Upload corrupt .P8 -> must report validation error cleanly without crashing
            bad_p8 = tmp_path / "corrupt.p8"
            bad_p8.write_bytes(b"BAD!" + b"\x00" * 10)
            page.locator("#p8-file-input").set_input_files(str(bad_p8))
            val_banner = page.locator("#console-validation")
            assert val_banner.is_visible()
            assert any(w in val_banner.inner_text().lower() for w in ("error", "malformed", "mismatch"))

            # Upload RAM-overflow .P8 (N=50000 > 48128) in AUTOSMALL mode -> must guard $0400..$BFFF RAM capacity
            page.select_option("#console-program", "AUTOSMALL")
            overflow_p8 = tmp_path / "overflow.p8"
            overflow_p8.write_bytes(bytes([50000 & 0xFF, (50000 >> 8) & 0xFF]) + b"\x80" * 4)
            page.locator("#p8-file-input").set_input_files(str(overflow_p8))
            assert "overflow" in val_banner.inner_text().lower() or "48128" in val_banner.inner_text()

            # Reset to golden PTEST.P8
            page.locator("#reset-preset-btn").click()
            assert val_banner.is_hidden()
            _assert_no_inline_attrs(page, f"{mode}/tab1")

            # Tab 2: Live 6502 Machine-Code Execution Proof & exact JS VM parity on N=10 and N=184
            tabs.nth(1).click()
            page.locator("#run-6502-btn").click()
            golden_bytes = bytes.fromhex(GOLDEN_AUTOSMALL_HEX)[2:]
            golden_ku = compute_k_uniform_bytes(golden_bytes)
            assert page.locator("#vm-n").inner_text() == "10"
            assert page.locator("#vm-count").inner_text() == str(count_above_bytes(golden_bytes, T_050))
            assert page.locator("#vm-ksum").inner_text() == str(golden_ku["k_sum"])
            assert page.locator("#vm-kscaled").inner_text() == str(golden_ku["k_scaled"])
            assert page.locator("#vm-kpct").inner_text() == f"{golden_ku['k_pct']}%"
            cycles_txt = page.locator("#reg-cycles").inner_text()
            assert int(cycles_txt.split()[0]) > 0
            assert "$C000" in page.locator("#vm-hexdump").inner_text()

            # Verify all 11 F_TABLE rows match Python
            rows_golden = page.locator("#vm-ftable-body tr")
            assert rows_golden.count() == 11
            for k in range(11):
                f_val = rows_golden.nth(k).locator("td").nth(3).inner_text()
                assert int(f_val) == golden_ku["f_table"][k]

            # Switch preset to KNEEW3D2.P8 (N=184) and verify Tab 2 JS 6502 VM parity
            tabs.nth(0).click()
            page.select_option("#console-preset", "KNEEW3D2.P8")
            tabs.nth(1).click()
            page.locator("#run-6502-btn").click()
            knee_bytes = decode_p8af(KNEE_P8.read_bytes())["bytes"]
            knee_ku = compute_k_uniform_bytes(knee_bytes)
            assert page.locator("#vm-n").inner_text() == str(knee_ku["n"])
            assert page.locator("#vm-ksum").inner_text() == str(knee_ku["k_sum"])
            assert page.locator("#vm-kscaled").inner_text() == str(knee_ku["k_scaled"])
            assert page.locator("#vm-kpct").inner_text() == f"{knee_ku['k_pct']}%"

            # Regression test: max RAM capacity N=48128 all-255 AUTOSMALL .P8 (48,130 bytes)
            tabs.nth(0).click()
            page.select_option("#console-program", "AUTOSMALL")
            max_p8 = tmp_path / "max_48128.p8"
            max_p8.write_bytes(bytes([48128 & 0xFF, (48128 >> 8) & 0xFF]) + (b"\xff" * 48128))
            page.locator("#p8-file-input").set_input_files(str(max_p8))
            assert val_banner.is_hidden()
            tabs.nth(1).click()
            page.locator("#run-6502-btn").click()
            assert page.locator("#vm-validation").is_hidden()
            assert page.locator("#vm-n").inner_text() == "48128"
            assert page.locator("#vm-ksum").inner_text() == "2550"
            assert page.locator("#vm-kpct").inner_text() == "90%"
            _assert_no_inline_attrs(page, f"{mode}/tab2")

            # Tab 3: Universal Dock (p_sts, p_free_gait, 0/1/2, .P8 download, .D64 manifest)
            tabs.nth(2).click()
            sts_early = p_sts(StsInput(rehab_phase="early"))
            gait_early = p_free_gait(FreeGaitInput(rehab_phase="early"))
            assert page.locator("#sts-p-out").inner_text() == f"{sts_early['p']:.3f}"
            assert page.locator("#gait-p-out").inner_text() == f"{gait_early['p']:.3f}"

            page.select_option("#sts-phase", "late")
            sts_late = p_sts(StsInput(rehab_phase="late"))
            assert page.locator("#sts-p-out").inner_text() == f"{sts_late['p']:.3f}"

            # Tap 0/1/2 micro-scorer buttons & verify data: URI .P8 downloads decode cleanly
            page.locator('[data-micro-level="2"]').click()
            dl_p8af = page.locator("#download-p8af").get_attribute("href")
            dl_small = page.locator("#download-autosmall").get_attribute("href")
            assert dl_p8af and dl_p8af.startswith("data:application/octet-stream;base64,")
            assert dl_small and dl_small.startswith("data:application/octet-stream;base64,")
            raw_p8af = base64.b64decode(dl_p8af.split(";base64,", 1)[1])
            raw_small = base64.b64decode(dl_small.split(";base64,", 1)[1])
            assert decode_p8af(raw_p8af)["n"] >= 3
            assert decode_p8_small(raw_small)[0] >= 3

            # Verify .D64 manifest lists all 8 files
            d64_rows = page.locator("#d64-manifest-body tr")
            assert d64_rows.count() == 8
            _assert_no_inline_attrs(page, f"{mode}/tab3")

            # Tab 4: Live Serial Bridge "Therapy Arcade"
            tabs.nth(3).click()
            page.locator("#bridge-custom-input").fill("KNEE 0.64 0.21 0.61")
            page.locator("#bridge-send-btn").click()
            expected_wire = encode_c64_frame("KNEE", 0.64, 0.21, 0.61).decode("ascii").rstrip("\r")
            assert page.locator("#bridge-wire-frame").inner_text() == expected_wire
            assert page.locator("#gauge-b1").get_attribute("value") == "163"
            assert "THERAPY ARCADE" in page.locator("#bridge-crt-screen").inner_text().upper()
            page.locator("#bridge-step-btn").click()
            _assert_no_inline_attrs(page, f"{mode}/tab4")

            browser.close()
    finally:
        if httpd is not None:
            httpd.shutdown()
            httpd.server_close()

    assert not external_requests, f"forbidden external requests in {mode}: {external_requests}"
    assert not console_errors, f"console errors in {mode}: {console_errors}"
    assert not page_errors, f"page errors in {mode}: {page_errors}"
