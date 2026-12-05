#!/usr/bin/env python3
"""Gate 2 Playwright E2E, CSP, WCAG AA Contrast, Sandbox, and Screenshot Suite."""

from __future__ import annotations

import functools
import html as html_lib
import http.server
import re
import socketserver
import sys
import threading
from pathlib import Path
from typing import Any

from playwright.sync_api import Frame, Page, sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent
PORT_BUNDLE_REL = "port_bundle/ablation-v3/index.html"
EMBED_REL = "google_sites_embeds/21_ablation_v3_portal.html"
SCREENSHOTS_DIR = REPO_ROOT / "screenshots"
CHROME_PATH = "/usr/bin/google-chrome"

CONSTITUTIONAL_INVARIANTS = [
    "advisory_only=True",
    "clinical_action_authorized=False",
    "cure_claim=False",
    "wet_lab_validation_required=True",
    "sentience_claimed=False",
    "zoe_clone_claimed=False",
    "l5_agi_qualified=False",
]


def build_forbidden_dom_regexes() -> list[tuple[str, re.Pattern[str]]]:
    tau_word = "t" + "au"
    phi_word = "p" + "hi"
    em_dash = chr(0x2014)
    return [
        ("accessible volume symbol", re.compile(rf"\bA_(?:{tau_word}|{chr(0x03c4)})")),
        ("weighted functional symbol", re.compile(rf"\bK_(?:{phi_word}|{chr(0x03c6)}|{chr(0x03d5)})")),
        ("surprisal constant", re.compile(r"S\*\s*=\s*6" + r"\.8")),
        ("U+2014 em dash", re.compile(em_dash)),
        ("private Drive URL", re.compile(r"d" + r"rive\.goo" + r"gle\.com", re.I)),
        ("private Sites URL", re.compile(r"s" + r"ites\.goo" + r"gle\.com", re.I)),
        ("vendor AI leakage", re.compile(r"\b(?:Cl" + r"aude|Open" + r"AI|Anth" + r"ropic|Chat" + r"GPT)\b", re.I)),
    ]


FORBIDDEN_DOM_REGEXES = build_forbidden_dom_regexes()


class QuietHarnessHandler(http.server.SimpleHTTPRequestHandler):
    """Serves workspace files plus in-memory sandboxed iframe harnesses."""

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/__harness__/iframe_src.html":
            body = (
                "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
                "<link rel=\"icon\" href=\"data:,\">"
                "<title>Iframe Src Harness</title>"
                "<style>html,body{margin:0;padding:0;height:100%}iframe{width:100%;height:100vh;border:0;display:block}</style>"
                "</head><body>"
                "<iframe id=\"portalFrame\" title=\"Ablation Portal Sandbox Frame\" "
                "sandbox=\"allow-scripts allow-forms allow-popups\" "
                "src=\"/port_bundle/ablation-v3/index.html\"></iframe>"
                "</body></html>"
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/__harness__/iframe_srcdoc.html":
            embed_html = (REPO_ROOT / EMBED_REL).read_text("utf-8")
            escaped = html_lib.escape(embed_html, quote=True)
            body = (
                "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
                "<link rel=\"icon\" href=\"data:,\">"
                "<title>Iframe Srcdoc Harness</title>"
                "<style>html,body{margin:0;padding:0;height:100%}iframe{width:100%;height:100vh;border:0;display:block}</style>"
                "</head><body>"
                "<iframe id=\"portalFrame\" title=\"Ablation Embed Sandbox Frame\" "
                "sandbox=\"allow-scripts allow-forms allow-popups\" "
                f"srcdoc=\"{escaped}\"></iframe>"
                "</body></html>"
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        super().do_GET()


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def start_local_server() -> tuple[ThreadingHTTPServer, int]:
    handler = functools.partial(QuietHarnessHandler, directory=str(REPO_ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


WCAG_CONTRAST_JS = """() => {
    const theme = (document.body && document.body.getAttribute("data-theme")) || "nocturnal";
    const defaultRootRgb = theme === "vellum" ? [250, 249, 246] : [9, 9, 11];

    function clamp01(v) { return v < 0 ? 0 : (v > 1 ? 1 : v); }

    function parseColor(str) {
        if (!str || str === "none" || str === "transparent") return null;
        let m = str.match(/rgba?\\(\\s*([\\d.]+)[,\\s]+([\\d.]+)[,\\s]+([\\d.]+)(?:[,/\\s]+([\\d.]+%?))?\\s*\\)/i);
        if (m) {
            let a = 1;
            if (m[4] !== undefined) a = m[4].endsWith("%") ? parseFloat(m[4]) / 100 : parseFloat(m[4]);
            return [parseFloat(m[1]), parseFloat(m[2]), parseFloat(m[3]), clamp01(a)];
        }
        m = str.match(/color\\(\\s*srgb\\s+([\\d.]+)\\s+([\\d.]+)\\s+([\\d.]+)(?:\\s*\\/\\s*([\\d.]+%?))?\\s*\\)/i);
        if (m) {
            let a = 1;
            if (m[4] !== undefined) a = m[4].endsWith("%") ? parseFloat(m[4]) / 100 : parseFloat(m[4]);
            return [parseFloat(m[1]) * 255, parseFloat(m[2]) * 255, parseFloat(m[3]) * 255, clamp01(a)];
        }
        return null;
    }

    function makeLayer(rgba) {
        if (!rgba) return { c: [0, 0, 0], m: 1 };
        const a = clamp01(rgba[3]);
        return { c: [rgba[0] * a, rgba[1] * a, rgba[2] * a], m: 1 - a };
    }

    function compose(top, bottom) {
        return {
            c: [top.c[0] + top.m * bottom.c[0], top.c[1] + top.m * bottom.c[1], top.c[2] + top.m * bottom.c[2]],
            m: top.m * bottom.m
        };
    }

    function applyOpacity(layer, op) {
        const p = clamp01(op);
        return { c: [p * layer.c[0], p * layer.c[1], p * layer.c[2]], m: 1 - p * (1 - layer.m) };
    }

    function resolve(layer, baseRgb) {
        return [layer.c[0] + layer.m * baseRgb[0], layer.c[1] + layer.m * baseRgb[1], layer.c[2] + layer.m * baseRgb[2]];
    }

    function relLum(rgb) {
        const lin = rgb.map((v) => {
            const s = Math.max(0, Math.min(255, v)) / 255;
            return s <= 0.04045 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
        });
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
    }

    function contrastRatio(rgb1, rgb2) {
        const l1 = relLum(rgb1);
        const l2 = relLum(rgb2);
        return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    }

    function getRootCanvasRgb() {
        const bodyBg = parseColor(getComputedStyle(document.body).backgroundColor);
        const htmlBg = parseColor(getComputedStyle(document.documentElement).backgroundColor);
        let layer = compose(makeLayer(bodyBg), makeLayer(htmlBg));
        return resolve(layer, defaultRootRgb);
    }

    const rootRgb = getRootCanvasRgb();

    function isHidden(el) {
        let cur = el;
        while (cur && cur.nodeType === 1) {
            if (cur.hasAttribute("hidden")) return true;
            if (cur.getAttribute("aria-hidden") === "true") return true;
            const st = getComputedStyle(cur);
            if (st.display === "none" || st.visibility === "hidden" || st.visibility === "collapse") return true;
            if (parseFloat(st.opacity) === 0) return true;
            if (cur.classList && cur.classList.contains("sr-only")) return true;
            if (cur.classList && cur.classList.contains("skip-link")) return true;
            cur = cur.parentElement;
        }
        const rect = el.getBoundingClientRect();
        return rect.width <= 0.5 || rect.height <= 0.5;
    }

    function isLargeText(st) {
        const size = parseFloat(st.fontSize) || 16;
        const rawWeight = st.fontWeight;
        const weight = rawWeight === "bold" ? 700 : (rawWeight === "normal" ? 400 : (parseInt(rawWeight, 10) || 400));
        return size >= 24 || (size >= 18.66 && weight >= 700);
    }

    function computeColors(el, fgRgba) {
        let fgLayer = makeLayer(fgRgba);
        const elSt = getComputedStyle(el);
        const elBgLayer = makeLayer(parseColor(elSt.backgroundColor));
        const elOp = isNaN(parseFloat(elSt.opacity)) ? 1 : parseFloat(elSt.opacity);
        let bgLayer = applyOpacity(elBgLayer, elOp);
        fgLayer = applyOpacity(compose(fgLayer, elBgLayer), elOp);

        let cur = el.parentElement;
        while (cur && cur.nodeType === 1) {
            const st = getComputedStyle(cur);
            const ancBg = makeLayer(parseColor(st.backgroundColor));
            const op = isNaN(parseFloat(st.opacity)) ? 1 : parseFloat(st.opacity);
            bgLayer = applyOpacity(compose(bgLayer, ancBg), op);
            fgLayer = applyOpacity(compose(fgLayer, ancBg), op);
            cur = cur.parentElement;
        }
        return { fgRgb: resolve(fgLayer, rootRgb), bgRgb: resolve(bgLayer, rootRgb) };
    }

    const failures = [];
    const SKIP_TAGS = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE", "OPTION", "TITLE", "SVG"]);
    for (const el of document.body.querySelectorAll("*")) {
        if (SKIP_TAGS.has(el.tagName)) continue;
        if (el.closest && el.closest("svg")) continue;
        if (isHidden(el)) continue;

        let directText = "";
        for (const node of el.childNodes) {
            if (node.nodeType === 3) directText += node.nodeValue || "";
        }
        if (!directText.trim()) continue;

        const st = getComputedStyle(el);
        const fgRgba = parseColor(st.color);
        if (!fgRgba || fgRgba[3] === 0) continue;

        const { fgRgb, bgRgb } = computeColors(el, fgRgba);
        const ratio = contrastRatio(fgRgb, bgRgb);
        const minRatio = isLargeText(st) ? 3.0 : 4.5;
        if (ratio < minRatio) {
            failures.push({
                tag: el.tagName.toLowerCase(),
                id: el.id || "",
                text: directText.trim().slice(0, 48),
                ratio: Number(ratio.toFixed(2)),
                min: minRatio
            });
        }
    }
    return { theme, failures };
}"""


TOUCH_TARGET_JS = """() => {
    const failures = [];
    const selector = "button, [role='tab'], input:not([type='checkbox']):not([type='radio']):not([type='hidden']), select, .nav-tab, .icon-pill, .btn, a.cta-btn";
    for (const el of document.querySelectorAll(selector)) {
        let cur = el;
        let hidden = false;
        while (cur && cur.nodeType === 1) {
            if (cur.hasAttribute("hidden") || cur.getAttribute("aria-hidden") === "true") { hidden = true; break; }
            const st = getComputedStyle(cur);
            if (st.display === "none" || st.visibility === "hidden") { hidden = true; break; }
            cur = cur.parentElement;
        }
        if (hidden) continue;
        const rect = el.getBoundingClientRect();
        if (rect.width <= 0 || rect.height <= 0) continue;
        if (rect.height < 43.5) {
            failures.push({
                tag: el.tagName.toLowerCase(),
                id: el.id || "",
                cls: String(el.className || "").slice(0, 40),
                text: (el.textContent || "").trim().slice(0, 30),
                w: Math.round(rect.width),
                h: Number(rect.height.toFixed(1))
            });
        }
    }
    return failures;
}"""


def setup_telemetry(page: Page) -> dict[str, list[str]]:
    telemetry: dict[str, list[str]] = {
        "console_errors": [],
        "page_errors": [],
        "failed_requests": [],
        "bad_responses": [],
        "external_requests": [],
    }

    def on_console(msg: Any) -> None:
        if msg.type == "error":
            telemetry["console_errors"].append(msg.text)

    def on_pageerror(err: Any) -> None:
        telemetry["page_errors"].append(str(err))

    def on_request(req: Any) -> None:
        url = req.url
        if not (
            url.startswith("http://127.0.0.1:")
            or url.startswith("file://")
            or url.startswith("about:")
            or url.startswith("data:")
        ):
            telemetry["external_requests"].append(url)

    def on_response(resp: Any) -> None:
        if resp.status >= 400:
            telemetry["bad_responses"].append(f"{resp.status} {resp.url}")

    def on_requestfailed(req: Any) -> None:
        telemetry["failed_requests"].append(f"{req.url}: {req.failure}")

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)
    page.on("request", on_request)
    page.on("response", on_response)
    page.on("requestfailed", on_requestfailed)
    return telemetry


def assert_clean_telemetry(label: str, frame: Frame, telemetry: dict[str, list[str]]) -> None:
    csp_violations = frame.evaluate("() => window.__cspViolations || []")
    assert not telemetry["console_errors"], f"[{label}] Console errors: {telemetry['console_errors']}"
    assert not telemetry["page_errors"], f"[{label}] Page errors: {telemetry['page_errors']}"
    assert not telemetry["failed_requests"], f"[{label}] Failed requests: {telemetry['failed_requests']}"
    assert not telemetry["bad_responses"], f"[{label}] HTTP >= 400 responses: {telemetry['bad_responses']}"
    assert not telemetry["external_requests"], f"[{label}] External network requests: {telemetry['external_requests']}"
    assert not csp_violations, f"[{label}] CSP violations: {csp_violations}"


def assert_no_overflow(label: str, frame: Frame) -> None:
    overflow = frame.evaluate(
        "() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })"
    )
    assert overflow["sw"] <= overflow["iw"], (
        f"[{label}] Horizontal overflow: scrollWidth={overflow['sw']} > innerWidth={overflow['iw']}"
    )


def ensure_section_visible(frame: Frame, target_selector: str, nav_keys: list[str]) -> None:
    loc = frame.locator(target_selector).first
    if loc.count() > 0 and loc.is_visible():
        loc.scroll_into_view_if_needed()
        return
    for key in nav_keys:
        nav_btn = frame.locator(f"#primaryNav [data-page='{key}'], [data-page='{key}']").first
        if nav_btn.count() > 0:
            if not nav_btn.is_visible():
                mobile_btn = frame.locator("#mobileMenuBtn").first
                if mobile_btn.count() > 0 and mobile_btn.is_visible():
                    mobile_btn.click()
            if nav_btn.is_visible():
                nav_btn.click()
                break
    if loc.count() > 0:
        loc.scroll_into_view_if_needed()


def verify_constitutions_and_text_hygiene(label: str, frame: Frame) -> None:
    text = frame.evaluate("() => document.body ? document.body.innerText : ''")
    for inv in CONSTITUTIONAL_INVARIANTS:
        assert inv in text, f"[{label}] Missing visible constitutional invariant: {inv}"
    for name, rx in FORBIDDEN_DOM_REGEXES:
        m = rx.search(text)
        assert not m, f"[{label}] Forbidden token rendered ({name}): {m.group(0)!r}"


def verify_theme_and_a11y(label: str, frame: Frame, expected_theme: str, expected_color: str) -> None:
    actual_theme = frame.evaluate("() => document.body.getAttribute('data-theme')")
    meta_color = frame.evaluate(
        "() => { const m = document.querySelector(\"meta[name='theme-color']\"); return m ? m.getAttribute('content') : null; }"
    )
    assert actual_theme == expected_theme, f"[{label}] Expected data-theme={expected_theme}, got {actual_theme}"
    assert meta_color and meta_color.upper() == expected_color.upper(), (
        f"[{label}] Expected theme-color={expected_color}, got {meta_color}"
    )

    contrast = frame.evaluate(WCAG_CONTRAST_JS)
    assert not contrast["failures"], f"[{label}] WCAG AA contrast failures ({expected_theme}): {contrast['failures'][:8]}"

    touch_failures = frame.evaluate(TOUCH_TARGET_JS)
    assert not touch_failures, f"[{label}] Touch target < 44px failures: {touch_failures[:8]}"


def toggle_theme(frame: Frame) -> str:
    btn = frame.locator("#themeToggleBtn, [data-theme-toggle]").first
    assert btn.count() > 0, "Missing theme toggle button (#themeToggleBtn)"
    btn.scroll_into_view_if_needed()
    btn.click()
    return frame.evaluate("() => document.body.getAttribute('data-theme')")


def exercise_interactive_controls(label: str, frame: Frame, is_embed: bool) -> None:
    # 1. Plain-English Hero + 4 Explanation Lenses
    ensure_section_visible(frame, "#what-is-ablation", ["overview"])
    lens_tabs = frame.locator("#explainLensTabs [role='tab'], #explainLensTabs button")
    lens_count = lens_tabs.count()
    assert lens_count == 4, f"[{label}] Expected 4 Explanation Lens tabs, got {lens_count}"
    lens_texts: list[str] = []
    for idx in range(lens_count):
        tab = lens_tabs.nth(idx)
        tab.scroll_into_view_if_needed()
        tab.click()
        aria_sel = tab.get_attribute("aria-selected")
        assert aria_sel == "true", f"[{label}] Lens tab {idx} missing aria-selected='true' after click"
        panel_text = frame.locator("#explainLensPanel").inner_text().strip()
        assert len(panel_text) > 40, f"[{label}] Lens panel {idx} text too short"
        for name, rx in FORBIDDEN_DOM_REGEXES:
            m = rx.search(panel_text)
            assert not m, f"[{label}] Forbidden token in Lens {idx} ({name}): {m.group(0)!r}"
        lens_texts.append(panel_text)
    assert len(set(lens_texts)) == 4, f"[{label}] All 4 Explanation Lenses must render distinct content"

    # 2. 4-Layer Noise-Ablation Funnel + pure inline SVG
    funnel_btns = frame.locator("#ablationFunnelBtns button")
    funnel_count = funnel_btns.count()
    assert funnel_count == 4, f"[{label}] Expected 4 Noise-Ablation Funnel buttons, got {funnel_count}"
    funnel_outs: list[str] = []
    for idx in range(funnel_count):
        btn = funnel_btns.nth(idx)
        btn.scroll_into_view_if_needed()
        btn.click()
        out_text = frame.locator("#ablationFunnelOut").inner_text().strip()
        assert len(out_text) > 20, f"[{label}] Funnel output {idx} empty"
        funnel_outs.append(out_text)
    assert len(set(funnel_outs)) == 4, f"[{label}] All 4 Funnel steps must render distinct outputs"
    assert frame.locator("#what-is-ablation svg").count() >= 1, f"[{label}] Missing pure inline <svg> in walkthrough/funnel"

    # 3. Bench Sample Tabs + Clipboard Copy
    ensure_section_visible(frame, "#page-bench", ["bench"])
    sample_btns = frame.locator("#benchSampleList button")
    assert sample_btns.count() >= 4, f"[{label}] Expected >= 4 bench sample buttons"
    sample_traces: list[str] = []
    for idx in range(min(4, sample_btns.count())):
        sample_btns.nth(idx).scroll_into_view_if_needed()
        sample_btns.nth(idx).click()
        sample_traces.append(frame.locator("#benchTraceOut").inner_text().strip())
    assert len(set(sample_traces)) >= 3, f"[{label}] Bench samples did not update #benchTraceOut"

    copy_btn = frame.locator("[data-copy-target], #copyBenchTraceBtn").first
    if copy_btn.count() > 0:
        copy_btn.scroll_into_view_if_needed()
        copy_btn.click()

    # 4. DLP Fence Tester
    dlp_input = frame.locator("#dlpTestInput")
    dlp_btn = frame.locator("#runDlpCheckBtn")
    if dlp_input.count() > 0 and dlp_btn.count() > 0:
        dlp_input.scroll_into_view_if_needed()
        sample_token = "ghp_" + "ExampleSandboxDlpTestToken1234567890"
        dlp_input.fill(f"Authorization: Bearer {sample_token}")
        dlp_btn.click()
        dlp_out = frame.locator("#dlpCheckOut").inner_text()
        assert "REDACTED" in dlp_out.upper() or "FENCED" in dlp_out.upper() or sample_token not in dlp_out, (
            f"[{label}] DLP check did not redact/fence test token: {dlp_out}"
        )

    # 5. SAFE CODE 10 sections
    safe_cards = frame.locator("#safeCodeGrid > *")
    assert safe_cards.count() >= 10, f"[{label}] Expected 10 SAFE CODE cards, got {safe_cards.count()}"

    # 6. Pipeline Cards / SVG Graph Switch + Node Click
    ensure_section_visible(frame, "#page-pipeline", ["pipeline"])
    graph_btn = frame.locator("#pipeViewGraphBtn")
    graph_btn.scroll_into_view_if_needed()
    graph_btn.click()
    svg_nodes = frame.locator("#pipeGraphSvg g[data-mod], #pipeGraphSvg [data-node], #pipeGraphSvg .pipe-node")
    assert svg_nodes.count() >= 1, f"[{label}] Expected interactive nodes in #pipeGraphSvg"
    svg_nodes.first.click()
    inspector_text = frame.locator("#pipeInspector").inner_text().strip()
    assert len(inspector_text) > 10, f"[{label}] #pipeInspector did not update after SVG node click"
    frame.locator("#pipeViewCardsBtn").click()

    # 7. 37-ISA Filter (21 + 6 + 2 + 8 = 37) + Capabilities Domain Filter + Search
    ensure_section_visible(frame, "#page-capabilities", ["capabilities"])
    isa_btns = frame.locator("#isaCatBtns button")
    assert isa_btns.count() >= 4, f"[{label}] Expected ISA category filter buttons"
    all_isa_cards = frame.locator("#isaGrid > *").count()
    assert all_isa_cards == 37, f"[{label}] Expected 37 ISAs rendered initially, got {all_isa_cards}"
    isa_btns.nth(1).click()
    filtered_isa_cards = frame.locator("#isaGrid > *").count()
    assert 0 < filtered_isa_cards < 37, f"[{label}] ISA filter did not narrow 37 ISAs ({filtered_isa_cards})"
    isa_btns.first.click()

    cap_tabs = frame.locator("#capDomainTabs button")
    assert cap_tabs.count() >= 4, f"[{label}] Expected capability domain tabs"
    cap_tabs.nth(1).click()
    cap_search = frame.locator("#capSearchInput")
    cap_search.fill("taint")
    cap_status = frame.locator("#capStatusText").inner_text().strip()
    assert len(cap_status) > 0, f"[{label}] #capStatusText empty after capability search"

    # 8. 620-Doc Reference Search
    ensure_section_visible(frame, "#page-docs", ["docs"])
    ref_search = frame.locator("#refSearchInput")
    ref_search.scroll_into_view_if_needed()
    ref_search.fill("sarif")
    ref_status = frame.locator("#refStatusText").inner_text().strip()
    assert len(ref_status) > 0, f"[{label}] #refStatusText empty after 620-doc search"

    # 9. OS Setup Switcher + Quote Calculator + Outbound Links
    ensure_section_visible(frame, "#page-editions", ["editions"])
    os_btns = frame.locator("#setupOsBtns button")
    assert os_btns.count() >= 3, f"[{label}] Expected 3 OS setup buttons (linux/windows/macos)"
    cmds: list[str] = []
    for idx in range(3):
        os_btns.nth(idx).scroll_into_view_if_needed()
        os_btns.nth(idx).click()
        cmds.append(frame.locator("#setupCmdOut").inner_text().strip())
    assert len(set(cmds)) >= 2, f"[{label}] OS setup switcher did not update #setupCmdOut"

    quote_sel = frame.locator("#quoteTierSelect")
    quote_sel.scroll_into_view_if_needed()
    before_quote = frame.locator("#quoteSummaryOut").inner_text()
    opt_values = quote_sel.locator("option").evaluate_all("els => els.map(e => e.value)")
    if len(opt_values) >= 2:
        quote_sel.select_option(opt_values[-1])
    seats_input = frame.locator("#quoteSeatsInput")
    seats_input.fill("3")
    after_quote = frame.locator("#quoteSummaryOut").inner_text()
    assert before_quote != after_quote, f"[{label}] Quote calculator did not update #quoteSummaryOut"
    assert "$0" not in after_quote, f"[{label}] Quote calculator showed $0"

    if is_embed:
        buy_links = frame.locator("a[href='https://nuclide-research.com/buy/']")
        assert buy_links.count() >= 1, f"[{label}] Embed missing https://nuclide-research.com/buy/ link"
        for idx in range(buy_links.count()):
            lnk = buy_links.nth(idx)
            assert lnk.get_attribute("target") == "_blank", f"[{label}] Outbound link missing target=_blank"
            rel_val = (lnk.get_attribute("rel") or "").lower()
            assert "noopener" in rel_val and "noreferrer" in rel_val, (
                f"[{label}] Outbound link missing rel='noopener noreferrer': {rel_val}"
            )

    # Return to Overview for clean end state / screenshots
    ensure_section_visible(frame, "#what-is-ablation", ["overview"])


def run_context_matrix(browser: Any, base_url: str) -> None:
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    file_bundle_url = (REPO_ROOT / PORT_BUNDLE_REL).as_uri()
    file_embed_url = (REPO_ROOT / EMBED_REL).as_uri()

    contexts = [
        ("http_bundle", f"{base_url}/{PORT_BUNDLE_REL}", False, False),
        ("file_bundle", file_bundle_url, False, False),
        ("iframe_src_bundle", f"{base_url}/__harness__/iframe_src.html", True, False),
        ("iframe_srcdoc_embed", f"{base_url}/__harness__/iframe_srcdoc.html", True, True),
        ("file_embed", file_embed_url, False, True),
    ]

    viewports = [
        ("desktop", 1440, 900),
        ("mobile", 390, 844),
    ]

    for ctx_name, url, in_iframe, is_embed in contexts:
        for vp_name, width, height in viewports:
            label = f"{ctx_name}:{vp_name}"
            context = browser.new_context(viewport={"width": width, "height": height})
            context.add_init_script(
                "window.__cspViolations = []; window.addEventListener('securitypolicyviolation', (e) => { window.__cspViolations.push(e.violatedDirective + ':' + e.blockedURI); });"
            )
            page = context.new_page()
            telemetry = setup_telemetry(page)

            page.goto(url, wait_until="load")
            if in_iframe:
                iframe_el = page.locator("#portalFrame").element_handle()
                assert iframe_el is not None, f"[{label}] Missing #portalFrame"
                frame = iframe_el.content_frame()
                assert frame is not None, f"[{label}] Missing content_frame()"
                frame.wait_for_selector("#what-is-ablation", timeout=10000)
            else:
                frame = page.main_frame
                frame.wait_for_selector("#what-is-ablation", timeout=10000)

            # Nocturnal dark check
            assert_no_overflow(f"{label}:nocturnal", frame)
            verify_constitutions_and_text_hygiene(f"{label}:nocturnal", frame)
            verify_theme_and_a11y(f"{label}:nocturnal", frame, "nocturnal", "#09090B")

            # Capture dark screenshots
            if ctx_name == "http_bundle" and vp_name == "desktop":
                page.screenshot(path=str(SCREENSHOTS_DIR / "desktop-dark.png"))
            elif ctx_name == "http_bundle" and vp_name == "mobile":
                page.screenshot(path=str(SCREENSHOTS_DIR / "mobile-dark.png"))
            elif ctx_name == "iframe_srcdoc_embed" and vp_name == "desktop":
                page.screenshot(path=str(SCREENSHOTS_DIR / "embed-desktop-dark.png"))

            # Toggle to Vellum light and verify
            new_theme = toggle_theme(frame)
            assert new_theme == "vellum", f"[{label}] Theme toggle failed -> {new_theme}"
            assert_no_overflow(f"{label}:vellum", frame)
            verify_constitutions_and_text_hygiene(f"{label}:vellum", frame)
            verify_theme_and_a11y(f"{label}:vellum", frame, "vellum", "#FAF9F6")

            # Capture light screenshots
            if ctx_name == "http_bundle" and vp_name == "desktop":
                page.screenshot(path=str(SCREENSHOTS_DIR / "desktop-light.png"))
            elif ctx_name == "http_bundle" and vp_name == "mobile":
                page.screenshot(path=str(SCREENSHOTS_DIR / "mobile-light.png"))
            elif ctx_name == "iframe_srcdoc_embed" and vp_name == "desktop":
                page.screenshot(path=str(SCREENSHOTS_DIR / "embed-desktop-light.png"))

            # Exercise full interactive suite on desktop for every context
            if vp_name == "desktop":
                exercise_interactive_controls(label, frame, is_embed=is_embed)
                assert_no_overflow(f"{label}:post-interact", frame)

            assert_clean_telemetry(label, frame, telemetry)
            context.close()
            print(f"[PASS] {label}")


def main() -> int:
    for req_rel in (PORT_BUNDLE_REL, EMBED_REL):
        if not (REPO_ROOT / req_rel).exists():
            print(f"[FAIL] Missing required deliverable: {req_rel}", file=sys.stderr)
            return 2

    server, port = start_local_server()
    base_url = f"http://127.0.0.1:{port}"
    try:
        with sync_playwright() as p:
            launch_kwargs: dict[str, Any] = {"headless": True}
            if Path(CHROME_PATH).exists():
                launch_kwargs["executable_path"] = CHROME_PATH
            browser = p.chromium.launch(**launch_kwargs)
            try:
                run_context_matrix(browser, base_url)
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()

    expected_shots = [
        "desktop-dark.png",
        "desktop-light.png",
        "mobile-dark.png",
        "mobile-light.png",
        "embed-desktop-dark.png",
        "embed-desktop-light.png",
    ]
    for shot in expected_shots:
        shot_path = SCREENSHOTS_DIR / shot
        assert shot_path.exists() and shot_path.stat().st_size > 1000, f"Missing or empty screenshot: {shot}"

    print("[PASS] All Gate 2 Playwright contexts, viewports, themes, controls, contrast, and 6 screenshots verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
