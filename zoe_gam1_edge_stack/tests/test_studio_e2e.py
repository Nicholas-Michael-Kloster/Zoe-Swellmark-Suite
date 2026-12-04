from __future__ import annotations

import functools
import http.server
import json
import math
import re
import socketserver
import struct
import threading
from pathlib import Path
from typing import Generator, List, Tuple

import pytest
from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
STUDIO_DIR = ROOT / "studio"
PORT_BUNDLE_DIR = ROOT / "port_bundle"
FIXTURES = ROOT / "tests" / "fixtures"
CHROME_PATH = "/usr/bin/google-chrome"

STUDIO_FILES = ["index.html", "styles.css", "engine.js", "presets.js", "app.js"]


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass


def _serve_dir(directory: Path) -> Tuple[socketserver.TCPServer, int]:
    handler = functools.partial(_QuietHandler, directory=str(directory))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def _verify_pbin_bytes(data: bytes, expected_ptype: int | None = None, expected_phase: int | None = None) -> None:
    assert len(data) >= 14, f".PBIN too short: {len(data)}"
    magic, ver, p_type, phase, res, n, pid_len, sid_len = struct.unpack("<4sBBBBI B B", data[:14])
    assert magic == b"APBF", f"Bad APBF magic: {magic!r}"
    assert ver == 1, f"Bad version: {ver}"
    assert p_type <= 4, f"Bad p_type: {p_type}"
    assert phase <= 3, f"Bad phase: {phase}"
    assert res == 0, f"Bad reserved byte: {res}"
    assert pid_len <= 32 and sid_len <= 32
    expected_len = 14 + pid_len + sid_len + 4 * n
    assert len(data) == expected_len, f"Length mismatch: {len(data)} != {expected_len}"
    if expected_ptype is not None:
        assert p_type == expected_ptype, f"Expected p_type={expected_ptype}, got {p_type}"
    if expected_phase is not None:
        assert phase == expected_phase, f"Expected phase={expected_phase}, got {phase}"
    if n > 0:
        vals = struct.unpack("<" + "f" * n, data[14 + pid_len + sid_len :])
        for v in vals:
            assert math.isfinite(v) and 0.0 <= v <= 1.0, f"Invalid .PBIN value: {v}"


def _parse_rgb_luminance(rgb_str: str) -> float:
    m = re.match(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", rgb_str)
    if not m:
        return -1.0
    r, g, b = (int(m.group(1)) / 255.0, int(m.group(2)) / 255.0, int(m.group(3)) / 255.0)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def test_studio_and_port_bundle_byte_synced() -> None:
    for fname in STUDIO_FILES:
        f_studio = STUDIO_DIR / fname
        f_port = PORT_BUNDLE_DIR / fname
        assert f_studio.exists(), f"Missing {f_studio}"
        assert f_port.exists(), f"Missing {f_port}"
        assert f_studio.read_bytes() == f_port.read_bytes(), f"{fname} differs between studio/ and port_bundle/"


def test_studio_static_csp_and_no_inline() -> None:
    html = (STUDIO_DIR / "index.html").read_text(encoding="utf-8")
    assert 'http-equiv="Content-Security-Policy"' in html
    assert "default-src 'self'" in html
    assert "connect-src 'none'" in html
    assert "type=\"module\"" not in html
    assert "<style" not in html.lower()
    assert not re.search(r'\sstyle\s*=', html, re.I)
    assert not re.search(r'\son[a-z]+\s*=', html, re.I)
    # Check no inline script body
    for m in re.finditer(r"<script\b([^>]*)>(.*?)</script>", html, re.I | re.S):
        attrs, body = m.group(1), m.group(2)
        assert "src=" in attrs.lower(), "Inline <script> without src= found"
        assert body.strip() == "", f"Inline <script> body not empty: {body!r}"
    # Check JS files do not mutate .style.*
    for js_name in ("engine.js", "presets.js", "app.js"):
        js_txt = (STUDIO_DIR / js_name).read_text(encoding="utf-8")
        assert ".style." not in js_txt, f"Direct .style. mutation found in {js_name}"


@pytest.mark.parametrize(
    "bundle_dir,protocol",
    [
        (STUDIO_DIR, "http"),
        (STUDIO_DIR, "file"),
        (PORT_BUNDLE_DIR, "http"),
        (PORT_BUNDLE_DIR, "file"),
    ],
)
def test_studio_e2e_http_and_file(bundle_dir: Path, protocol: str, tmp_path: Path) -> None:
    httpd = None
    if protocol == "http":
        httpd, port = _serve_dir(bundle_dir)
        url = f"http://127.0.0.1:{port}/index.html"
    else:
        url = (bundle_dir / "index.html").as_uri()

    console_errors: List[str] = []
    page_errors: List[str] = []
    external_requests: List[str] = []

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path=CHROME_PATH,
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
            context = browser.new_context(viewport={"width": 1366, "height": 900}, accept_downloads=True)
            if protocol == "http":
                context.grant_permissions(["clipboard-read", "clipboard-write"])
            page: Page = context.new_page()

            def on_console(msg):
                if msg.type == "error":
                    console_errors.append(msg.text)

            def on_pageerror(err):
                page_errors.append(str(err))

            def on_request(req):
                req_url = req.url
                if req_url.startswith(("file://", "data:", "blob:")):
                    return
                if req_url.startswith("http://127.0.0.1:"):
                    return
                external_requests.append(req_url)

            page.on("console", on_console)
            page.on("pageerror", on_pageerror)
            page.on("request", on_request)

            page.goto(url, wait_until="load")
            page.wait_for_timeout(300)

            body_text = page.inner_text("body")
            assert "Swellmark" in body_text
            assert "advisory_only" in body_text.lower() or "advisory only" in body_text.lower()
            assert "clinical_action_authorized" in body_text.lower() or "not a cleared medical device" in body_text.lower()

            # 1. Verify all 5 domains exist and are selectable
            domain_patterns = [
                (re.compile(r"KneeExo_V5|Knee", re.I), 0),
                (re.compile(r"AnkleExo_A1|Ankle", re.I), 1),
                (re.compile(r"ArmRobot_R1|Arm", re.I), 2),
                (re.compile(r"wc_drive|Wheelchair", re.I), 3),
                (re.compile(r"Walk\s*\+\s*Carry|Coupled", re.I), 4),
            ]
            for pat, _ in domain_patterns:
                loc = page.locator("button, [role='tab'], [role='button']").filter(has_text=pat)
                assert loc.count() >= 1, f"Domain selector not found for pattern {pat.pattern}"

            # Select Powered Wheelchair (wc_drive -> p_type=3) and Late Phase (phase=3), then export .P & .PBIN
            wc_btn = page.locator("button, [role='tab'], [role='button']").filter(
                has_text=re.compile(r"wc_drive|Powered\s+Wheelchair", re.I)
            ).first
            wc_btn.click()

            late_btn = page.locator("button, [role='button']").filter(has_text=re.compile(r"\bLate\b", re.I)).first
            late_btn.click()
            page.wait_for_timeout(150)

            # Export .PBIN and verify APBF binary header encodes p_type=3, phase=3
            pbin_btn = page.locator("button").filter(has_text=re.compile(r"\.PBIN|PBIN", re.I)).first
            with page.expect_download() as dl_info:
                pbin_btn.click()
            pbin_dl = dl_info.value
            pbin_path = tmp_path / f"{bundle_dir.name}_{protocol}_wc.pbin"
            pbin_dl.save_as(str(pbin_path))
            _verify_pbin_bytes(pbin_path.read_bytes(), expected_ptype=3, expected_phase=3)

            # Export .P and verify canonical header
            p_btn = page.locator("button").filter(has_text=re.compile(r"Export\s*\.P\b|Download\s*\.P\b|^\s*\.P\s*$", re.I)).first
            with page.expect_download() as dl_p_info:
                p_btn.click()
            p_dl = dl_p_info.value
            p_path = tmp_path / f"{bundle_dir.name}_{protocol}_wc.p"
            p_dl.save_as(str(p_path))
            p_txt = p_path.read_text(encoding="utf-8")
            assert p_txt.startswith("# AUTONOMY_P_LOG v1")
            assert "# p_type=wc_drive" in p_txt
            assert "# rehab_phase=late" in p_txt
            assert "# advisory_only=true" in p_txt
            assert "# clinical_action_authorized=false" in p_txt

            # Switch to ArmRobot_R1 (p_type=2) and Early Phase (phase=1) and check .PBIN encoding
            arm_btn = page.locator("button, [role='tab'], [role='button']").filter(
                has_text=re.compile(r"ArmRobot_R1", re.I)
            ).first
            arm_btn.click()
            early_btn = page.locator("button, [role='button']").filter(has_text=re.compile(r"\bEarly\b", re.I)).first
            early_btn.click()
            page.wait_for_timeout(100)
            with page.expect_download() as dl_arm_info:
                pbin_btn.click()
            arm_pbin_path = tmp_path / f"{bundle_dir.name}_{protocol}_arm.pbin"
            dl_arm_info.value.save_as(str(arm_pbin_path))
            _verify_pbin_bytes(arm_pbin_path.read_bytes(), expected_ptype=2, expected_phase=1)

            # 2. Live Sliding-Window Alert Simulator: push instability/collision -> SAFETY RED
            instab_btn = page.locator("button").filter(
                has_text=re.compile(r"Instability|Collision", re.I)
            ).first
            instab_btn.click()
            page.wait_for_timeout(100)
            sim_text = page.inner_text("body")
            assert re.search(r"\bRED\b", sim_text), "Expected RED safety alert after pushing instability/collision"
            assert re.search(r"\bS1\b", sim_text) and re.search(r"\bP3\b", sim_text), "Expected S1-P3 badges visible"

            # Push incomplete sensor cycle and reset
            inc_btn = page.locator("button").filter(has_text=re.compile(r"Incomplete", re.I)).first
            inc_btn.click()
            reset_btn = page.locator("button").filter(has_text=re.compile(r"Reset", re.I)).first
            reset_btn.click()
            page.wait_for_timeout(100)

            # 2b. Conjunctive Advancement Gate visibility (in Clinical Workbench view)
            wb_text = page.inner_text("body")
            assert re.search(r"Conjunctive.*Gate|Advancement\s+Gate", wb_text, re.I)
            assert "65%" in wb_text and "0.20" in wb_text

            # 3. Green-Time Patient Mode toggle
            gt_btn = page.locator("button").filter(has_text=re.compile(r"Green.?Time|Patient\s+Mode", re.I)).first
            gt_btn.click()
            page.wait_for_timeout(120)
            gt_text = page.inner_text("body")
            assert "More Green Over Time" in gt_text
            assert re.search(r"Script\s*1|Micro-?Script", gt_text, re.I)

            # Switch back to Clinical Workbench for canvas / card / JSON checks
            wb_btn = page.locator("button").filter(has_text=re.compile(r"Workbench", re.I)).first
            wb_btn.click()
            page.wait_for_timeout(120)

            # 5. Export Autonomy Card JSON
            card_btn = page.locator("button").filter(has_text=re.compile(r"Export\s+(?:Autonomy\s+)?Card", re.I)).first
            with page.expect_download() as dl_card_info:
                card_btn.click()
            card_path = tmp_path / f"{bundle_dir.name}_{protocol}_card.json"
            dl_card_info.value.save_as(str(card_path))
            card_data = json.loads(card_path.read_text(encoding="utf-8"))
            assert card_data.get("advisory_only") is True
            assert card_data.get("clinical_action_authorized") is False

            # 6. Copy Chart Note (no errors)
            copy_btn = page.locator("button").filter(has_text=re.compile(r"Copy\s+Chart\s+Note", re.I)).first
            copy_btn.click()
            page.wait_for_timeout(80)

            # 7. Import Session JSON modal
            imp_btn = page.locator("button").filter(has_text=re.compile(r"Import\s+(?:Session\s+)?JSON", re.I)).first
            imp_btn.click()
            page.wait_for_timeout(100)
            ta = page.locator("textarea").first
            if ta.count() > 0 and ta.is_visible():
                ep_payload = {
                    "episode_id": "SUBJ_IMPORTED_E2E",
                    "signals": {"movement_smoothness": 0.85, "max_assist_torque": 0.40, "user_force_share": 0.55},
                    "outcome": {
                        "task_success": True,
                        "endpoint_error_cm": 1.1,
                        "compensation_score": 0.12,
                        "pain_rating": 0.10,
                        "comfort_rating": 0.90,
                    },
                    "meta": {"phase": "middle"},
                }
                ta.fill(json.dumps(ep_payload))
                apply_btn = page.locator("button").filter(has_text=re.compile(r"Apply|Load|Import|Submit", re.I)).last
                apply_btn.click()
                page.wait_for_timeout(100)
                assert "SUBJ_IMPORTED_E2E" in page.inner_text("body")
            else:
                close_btn = page.locator("button").filter(has_text=re.compile(r"Close|Cancel", re.I)).first
                if close_btn.count() > 0 and close_btn.is_visible():
                    close_btn.click()

            # 8. Canvas rendering & Dark -> Light theme toggle
            canvas_stats_dark = page.evaluate(
                """() => {
                    const canvases = Array.from(document.querySelectorAll('canvas'));
                    return canvases.map(c => {
                        const rect = c.getBoundingClientRect();
                        if (rect.width === 0 || rect.height === 0) return {w: rect.width, h: rect.height, nonZero: 0};
                        const ctx = c.getContext('2d');
                        const data = ctx.getImageData(0, 0, Math.min(c.width, 120), Math.min(c.height, 120)).data;
                        const colors = new Set();
                        for (let i = 0; i < data.length; i += 16) {
                            colors.add(`${data[i]},${data[i+1]},${data[i+2]},${data[i+3]}`);
                        }
                        return {w: rect.width, h: rect.height, distinct: colors.size};
                    });
                }"""
            )
            assert len(canvas_stats_dark) >= 1, "Expected at least 1 <canvas> in Studio"
            for idx, st in enumerate(canvas_stats_dark):
                if st["w"] > 0 and st["h"] > 0:
                    assert st["distinct"] > 1, f"Canvas {idx} appears blank in Dark mode: {st}"

            bg_dark = _parse_rgb_luminance(
                page.evaluate("() => getComputedStyle(document.body).backgroundColor")
            )
            theme_btn = page.locator("button").filter(
                has_text=re.compile(r"Theme|Light|Daylight|Nocturnal", re.I)
            ).first
            theme_btn.click()
            page.wait_for_timeout(150)

            theme_attr = page.evaluate(
                "() => document.documentElement.getAttribute('data-theme') || document.body.getAttribute('data-theme')"
            )
            assert theme_attr == "light", f"Expected data-theme='light', got {theme_attr!r}"
            bg_light = _parse_rgb_luminance(
                page.evaluate("() => getComputedStyle(document.body).backgroundColor")
            )
            assert bg_light > bg_dark and bg_light > 0.5, (
                f"Expected light background luminance > 0.5 and > dark ({bg_dark:.3f}), got {bg_light:.3f}"
            )

            # 9. Verify >= 44px hit targets on visible buttons & range slider wrappers
            small_targets = page.evaluate(
                """() => {
                    const bad = [];
                    for (const btn of document.querySelectorAll('button, [role="button"], [role="tab"]')) {
                        const r = btn.getBoundingClientRect();
                        if (r.width === 0 && r.height === 0) continue;
                        if (r.height < 43.5) {
                            bad.push({tag: btn.tagName, text: btn.innerText.trim().slice(0, 40), h: r.height});
                        }
                    }
                    for (const rng of document.querySelectorAll('input[type="range"]')) {
                        const r = rng.getBoundingClientRect();
                        if (r.width === 0 && r.height === 0) continue;
                        const pr = rng.parentElement ? rng.parentElement.getBoundingClientRect() : r;
                        if (Math.max(r.height, pr.height) < 43.5) {
                            bad.push({tag: 'input[range]', id: rng.id, h: r.height, parentH: pr.height});
                        }
                    }
                    return bad;
                }"""
            )
            assert not small_targets, f"Controls below 44px hit target height: {small_targets}"

            # 10. Zero runtime inline style="" mutations
            inline_styled = page.evaluate("() => document.querySelectorAll('[style]').length")
            assert inline_styled == 0, f"Found {inline_styled} elements with inline style attribute at runtime"

            browser.close()
    finally:
        if httpd is not None:
            httpd.shutdown()
            httpd.server_close()

    assert not console_errors, f"Console errors on {bundle_dir.name} ({protocol}): {console_errors}"
    assert not page_errors, f"Uncaught page errors on {bundle_dir.name} ({protocol}): {page_errors}"
    assert not external_requests, f"External network requests blocked/detected: {external_requests}"
