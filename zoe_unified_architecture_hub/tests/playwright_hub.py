#!/usr/bin/env python3
"""Playwright E2E, CSP, Theme, Overflow, Hit-Target & Studio Verification for Unified Architecture Hub."""

from __future__ import annotations

import argparse
import functools
import http.server
import os
import socketserver
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

HUB_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SCRATCH_BASE = Path(
    "/home/cowboy/.gemini/antigravity-cli/scratch/teamwork_tmp/80a33503-ae66-488a-a923-ac79312189ae/hub_screenshots"
)

REQUIRED_INVARIANTS = [
    "advisory_only=True",
    "clinical_action_authorized=False",
    "cure_claim=False",
    "wet_lab_validation_required=True",
    "sentience_claimed=False",
    "zoe_clone_claimed=False",
    "l5_agi_qualified=False",
    "measurement != evidence != belief update != action",
]


def resolve_screenshots_dir(cli_dir: str | None = None) -> Path:
    if cli_dir:
        target = Path(cli_dir).expanduser().resolve()
    elif os.environ.get("HUB_SCREENSHOTS_DIR"):
        target = Path(os.environ["HUB_SCREENSHOTS_DIR"]).expanduser().resolve()
    elif DEFAULT_SCRATCH_BASE.parent.exists():
        target = DEFAULT_SCRATCH_BASE.resolve()
    else:
        target = (Path(tempfile.gettempdir()) / "zoe_hub_screenshots").resolve()

    hub_resolved = HUB_ROOT.resolve()
    if target == hub_resolved or hub_resolved in target.parents:
        raise ValueError(f"Refusing to write screenshots inside repository: {target}")

    target.mkdir(parents=True, exist_ok=True)
    return target


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return


def start_static_server() -> tuple[socketserver.TCPServer, str]:
    handler = functools.partial(QuietHandler, directory=str(HUB_ROOT))
    server = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{port}/index.html"


def assert_page_health(page, label: str) -> None:
    metrics = page.evaluate(
        """() => {
          const docEl = document.documentElement;
          const overflow = docEl.scrollWidth > docEl.clientWidth;
          const bodyText = document.body.innerText || "";
          const sections = Array.from(document.querySelectorAll("main > section"));
          const ctaViolations = sections
            .map((s, idx) => ({ idx, count: s.querySelectorAll(".zs-btn-primary").length }))
            .filter((x) => x.count > 1);

          const targets = Array.from(
            document.querySelectorAll("button, a.zs-btn, a.hub-nav-link, input:not([type='checkbox']), select, .hub-check-label")
          );
          const smallTargets = targets
            .filter((el) => el.offsetParent !== null)
            .map((el) => {
              const r = el.getBoundingClientRect();
              return { text: (el.innerText || el.id || el.tagName).slice(0, 30), w: Math.round(r.width), h: Math.round(r.height) };
            })
            .filter((r) => r.h < 44 || r.w < 44);

          const badCheckboxes = Array.from(document.querySelectorAll("input[type='checkbox']"))
            .filter((cb) => {
              const lbl = cb.closest(".hub-check-label");
              if (!lbl) return true;
              const r = lbl.getBoundingClientRect();
              return r.h < 44 || r.w < 44;
            });

          function parseRgb(str) {
            const m = (str || "").match(/rgba?\\(\\s*([\\d.]+)[,\\s]+([\\d.]+)[,\\s]+([\\d.]+)(?:[,/\\s]+([\\d.]+))?\\s*\\)/i);
            if (!m) return null;
            return [parseFloat(m[1]), parseFloat(m[2]), parseFloat(m[3]), m[4] !== undefined ? parseFloat(m[4]) : 1];
          }
          function relLum([r, g, b]) {
            const c = [r, g, b].map((v) => {
              const s = v / 255;
              return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
            });
            return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
          }
          function effectiveBg(el) {
            let cur = el;
            while (cur) {
              const c = parseRgb(getComputedStyle(cur).backgroundColor);
              if (c && c[3] > 0.85) return c;
              cur = cur.parentElement;
            }
            return parseRgb(getComputedStyle(document.body).backgroundColor) || [9, 9, 11, 1];
          }
          const contrastFailures = [];
          for (const el of document.querySelectorAll("h1, h2, h3, p.hub-prose, a.zs-btn-primary, button.hub-pill.is-active, .hub-c64-pre")) {
            if (el.offsetParent === null) continue;
            const fg = parseRgb(getComputedStyle(el).color);
            const bg = effectiveBg(el);
            if (fg && bg) {
              const l1 = relLum(fg), l2 = relLum(bg);
              const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
              const fs = parseFloat(getComputedStyle(el).fontSize);
              const minReq = fs >= 24 ? 3.0 : 4.5;
              if (ratio < minReq) {
                contrastFailures.push({ tag: el.tagName, ratio: Number(ratio.toFixed(2)), minReq });
              }
            }
          }

          const bodyStyle = getComputedStyle(document.body);
          const proseEl = document.querySelector(".hub-prose");
          const proseStyle = proseEl ? getComputedStyle(proseEl) : null;
          const lineHeightPx = proseStyle ? parseFloat(proseStyle.lineHeight) : 0;
          const fontSizePx = proseStyle ? parseFloat(proseStyle.fontSize) : 16;
          const lhRatio = fontSizePx > 0 ? lineHeightPx / fontSizePx : 0;

          return {
            overflow,
            scrollWidth: docEl.scrollWidth,
            clientWidth: docEl.clientWidth,
            bodyText,
            ctaViolations,
            smallTargets,
            badCheckboxesCount: badCheckboxes.length,
            contrastFailures,
            bgColor: bodyStyle.backgroundColor,
            lhRatio,
            theme: document.body.getAttribute("data-theme")
          };
        }"""
    )

    assert not metrics["overflow"], f"[{label}] horizontal overflow: {metrics['scrollWidth']} > {metrics['clientWidth']}"
    assert len(metrics["ctaViolations"]) == 0, f"[{label}] Rule-of-One CTA violations: {metrics['ctaViolations']}"
    assert len(metrics["smallTargets"]) == 0, f"[{label}] Hit targets < 44px: {metrics['smallTargets']}"
    assert metrics["badCheckboxesCount"] == 0, f"[{label}] Checkboxes missing >=44px label"
    assert len(metrics["contrastFailures"]) == 0, f"[{label}] WCAG contrast failures: {metrics['contrastFailures']}"
    assert 1.5 <= metrics["lhRatio"] <= 1.75, f"[{label}] Unexpected prose line-height ratio: {metrics['lhRatio']}"
    for inv in REQUIRED_INVARIANTS:
        assert inv in metrics["bodyText"], f"[{label}] Missing visible invariant: {inv}"


def run_interactive_checks(page) -> None:
    # 1. Front doors
    assert page.locator("#frontDoorsGrid article").count() == 3

    # 2. Route explorer filters & search
    assert page.locator("#routeTableBody tr").count() == 21
    page.locator('button[data-route-group="Orphaned"]').click()
    assert page.locator("#routeTableBody tr").count() == 8
    page.locator('button[data-route-group="all"]').click()
    assert page.locator("#routeTableBody tr").count() == 21
    page.locator("#routeSearch").fill("DEADBUG")
    assert page.locator("#routeTableBody tr").count() == 1
    page.locator("#routeSearch").fill("")
    assert page.locator("#routeTableBody tr").count() == 21

    # 3. Zoe Capability Studio interactions & black-box qualitative checks
    page.locator('button[data-embodiment="zoe-64"]').click()
    assert "40-Column PETSCII CRT Console" in page.locator("#embodimentDetailCard").inner_text()
    page.locator("#domainSelect").select_option("arm")
    page.locator("#qualitySlider").fill("4")
    page.locator("#qualitySlider").dispatch_event("input")
    assert page.locator("#qualityValueLabel").inner_text() == "High Mastery"
    page.locator('button[data-phase-lens="late"]').click()
    page.locator("#btnAddSteps").click()
    page.locator("#btnFlagInstability").click()
    assert "Flag Instability (2)" in page.locator("#btnFlagInstability").inner_text()
    page.locator("#btnToggleImuDrift").click()
    assert "thermal Allan Variance drift" in page.locator("#dialogueGrid").inner_text()

    before_c64 = page.locator("#c64ConsolePre").inner_text()
    page.locator("#btnCycleCartridge").click()
    after_c64 = page.locator("#c64ConsolePre").inner_text()
    assert before_c64 != after_c64
    assert "SESS15" in after_c64

    svg_rects = page.locator("#zoeCoverageSvg rect").count()
    assert svg_rects >= 8, f"Expected >= 8 SVG rects, got {svg_rects}"
    canvas_has_ink = page.evaluate(
        """() => {
          const c = document.getElementById("zoeTrajectoryCanvas");
          const ctx = c.getContext("2d");
          const data = ctx.getImageData(0, 0, c.width, c.height).data;
          const firstR = data[0], firstG = data[1], firstB = data[2];
          for (let i = 4; i < data.length; i += 4) {
            if (data[i] !== firstR || data[i+1] !== firstG || data[i+2] !== firstB) return true;
          }
          return false;
        }"""
    )
    assert canvas_has_ink, "Canvas trajectory chart must render non-uniform pixels"

    # 4. Option A Hardware Index & Upgrades
    assert page.locator("#hardwareTableBody tr").count() == 6
    assert page.locator("#nuclideUpgradesGrid article").count() == 5
    assert ("$" + "0") not in page.locator("#hardware-index").inner_text()

    # 5. Dual-Host table & Checklist localStorage persistence
    assert page.locator("#dualHostTableBody tr").count() == 4
    first_cb = page.locator('input[data-check-id="mc-1"]')
    first_cb.check()
    assert "1 / 6 Complete" in page.locator("#checklistBadge").inner_text()
    page.reload(wait_until="load")
    assert "1 / 6 Complete" in page.locator("#checklistBadge").inner_text()
    page.locator("#resetChecklistBtn").click()
    assert "0 / 6 Complete" in page.locator("#checklistBadge").inner_text()


def run_suite(screenshots_dir: Path) -> list[str]:
    saved_screenshots: list[str] = []
    server, http_url = start_static_server()
    file_url = (HUB_ROOT / "index.html").resolve().as_uri()

    try:
        with sync_playwright() as p:
            chrome_path = "/usr/bin/google-chrome"
            launch_kwargs = {"executable_path": chrome_path} if Path(chrome_path).exists() else {}
            browser = p.chromium.launch(**launch_kwargs)

            # Desktop + Mobile across both HTTP and file://
            for proto_name, target_url in [("http", http_url), ("file", file_url)]:
                for vp_name, viewport in [("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844})]:
                    context = browser.new_context(viewport=viewport)
                    page = context.new_page()

                    console_errors: list[str] = []
                    page_errors: list[str] = []
                    external_requests: list[str] = []

                    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                    page.on("pageerror", lambda err: page_errors.append(str(err)))
                    page.on(
                        "request",
                        lambda req: external_requests.append(req.url)
                        if req.url.startswith("http") and not req.url.startswith("http://127.0.0.1") and not req.url.startswith("http://localhost")
                        else None,
                    )

                    page.goto(target_url, wait_until="networkidle")
                    assert page.evaluate('() => document.body.getAttribute("data-theme")') == "nocturnal"
                    assert_page_health(page, f"{proto_name}-{vp_name}-nocturnal")

                    if proto_name == "http" and vp_name == "desktop":
                        run_interactive_checks(page)

                    if proto_name == "http":
                        page.evaluate("window.scrollTo(0, 0)")
                        out_dark = screenshots_dir / f"{vp_name}_nocturnal.png"
                        page.screenshot(path=str(out_dark), full_page=True)
                        saved_screenshots.append(str(out_dark))

                    # Switch to Daylight Vellum
                    page.locator("#themeToggle").click()
                    assert page.evaluate('() => document.body.getAttribute("data-theme")') == "vellum"
                    assert_page_health(page, f"{proto_name}-{vp_name}-vellum")

                    if proto_name == "http":
                        page.evaluate("window.scrollTo(0, 0)")
                        out_light = screenshots_dir / f"{vp_name}_vellum.png"
                        page.screenshot(path=str(out_light), full_page=True)
                        saved_screenshots.append(str(out_light))

                    assert not console_errors, f"[{proto_name}-{vp_name}] Console errors: {console_errors}"
                    assert not page_errors, f"[{proto_name}-{vp_name}] Page errors: {page_errors}"
                    assert not external_requests, f"[{proto_name}-{vp_name}] External HTTP requests: {external_requests}"

                    context.close()

            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    return saved_screenshots


def test_unified_architecture_hub_playwright() -> None:
    sdir = resolve_screenshots_dir()
    shots = run_suite(sdir)
    assert len(shots) == 4
    for shot in shots:
        assert Path(shot).exists(), f"Missing screenshot: {shot}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Playwright audit for zoe_unified_architecture_hub")
    parser.add_argument("--screenshots-dir", required=True, help="External directory for saving screenshots")
    args = parser.parse_args(argv)

    sdir = resolve_screenshots_dir(args.screenshots_dir)
    shots = run_suite(sdir)
    print(f"PLAYWRIGHT_PASS screenshots={len(shots)}")
    for s in shots:
        print(f"SCREENSHOT: {s}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
