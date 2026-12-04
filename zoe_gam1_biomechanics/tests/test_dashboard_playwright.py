"""Playwright headless Chrome verification for dashboard/ and port_bundle/ over file://."""

from __future__ import annotations

from pathlib import Path
import pytest

sync_playwright = pytest.importorskip("playwright.sync_api").sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[1]
CHROME_PATH = "/usr/bin/google-chrome"


def _contrast_ratio(rgb_fg: list[int], rgb_bg: list[int]) -> float:
    def _rel_lum(rgb: list[int]) -> float:
        channels = []
        for c in rgb[:3]:
            s = c / 255.0
            channels.append(s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4)
        return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]

    l1 = _rel_lum(rgb_fg)
    l2 = _rel_lum(rgb_bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


_MEASURE_CONTRAST_JS = """
() => {
  function parseRgb(str) {
    const m = str.match(/rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)(?:,\\s*([\\d.]+))?\\)/);
    if (!m) return null;
    const a = m[4] === undefined ? 1.0 : parseFloat(m[4]);
    return { r: parseInt(m[1], 10), g: parseInt(m[2], 10), b: parseInt(m[3], 10), a };
  }
  function effectiveBg(el) {
    let cur = el;
    while (cur) {
      const bg = parseRgb(getComputedStyle(cur).backgroundColor);
      if (bg && bg.a > 0.9) return [bg.r, bg.g, bg.b];
      cur = cur.parentElement;
    }
    const rootBg = parseRgb(getComputedStyle(document.documentElement).backgroundColor);
    return rootBg ? [rootBg.r, rootBg.g, rootBg.b] : [255, 255, 255];
  }
  const bodyCs = getComputedStyle(document.body);
  const fg = parseRgb(bodyCs.color);
  const bg = effectiveBg(document.body);

  const proseEls = Array.from(document.querySelectorAll("p, .prose, .editorial-copy"));
  const proseMetrics = proseEls
    .filter(el => el.getBoundingClientRect().height > 0 && (el.textContent || "").trim().length > 40)
    .slice(0, 6)
    .map(el => {
      const cs = getComputedStyle(el);
      const fs = parseFloat(cs.fontSize);
      const lh = parseFloat(cs.lineHeight);
      const canvas = document.createElement("canvas");
      const ctx = canvas.getContext("2d");
      ctx.font = cs.font || `${cs.fontSize} ${cs.fontFamily}`;
      const chPx = ctx.measureText("0").width || (fs * 0.55);
      const mw = cs.maxWidth && cs.maxWidth !== "none" ? parseFloat(cs.maxWidth) : el.getBoundingClientRect().width;
      return {
        fontSize: fs,
        lineHeight: lh,
        lhRatio: lh / fs,
        measureCh: mw / chPx,
      };
    });

  const controls = Array.from(document.querySelectorAll("button, select, a.btn, [role='button']"))
    .filter(el => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0;
    })
    .map(el => {
      const r = el.getBoundingClientRect();
      return {
        tag: el.tagName,
        id: el.id || el.textContent.trim().slice(0, 24),
        width: r.width,
        height: r.height,
      };
    });

  const svgs = Array.from(document.querySelectorAll("svg")).map(svg => {
    const r = svg.getBoundingClientRect();
    const shapes = svg.querySelectorAll("path, rect, circle, line, polygon, polyline").length;
    return { width: r.width, height: r.height, shapes };
  });

  return {
    theme: document.documentElement.getAttribute("data-theme") || "default",
    fg: fg ? [fg.r, fg.g, fg.b] : null,
    bg,
    proseMetrics,
    controls,
    svgs,
  };
}
"""


@pytest.mark.parametrize("rel_entry", ["dashboard/index.html", "port_bundle/index.html"])
def test_dashboard_file_uri_render_themes_filters_accessibility_and_svg(rel_entry: str):
    target_path = REPO_ROOT / rel_entry
    assert target_path.is_file(), f"Missing UI entrypoint: {target_path}"
    url = target_path.as_uri()

    console_errors: list[str] = []
    page_errors: list[str] = []
    external_requests: list[str] = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu"],
        )
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        page.on(
            "console",
            lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
        )
        page.on("pageerror", lambda exc: page_errors.append(str(exc)))
        page.on(
            "request",
            lambda req: external_requests.append(req.url)
            if not (req.url.startswith("file://") or req.url.startswith("data:"))
            else None,
        )

        page.goto(url, wait_until="load")
        page.wait_for_timeout(300)

        assert not console_errors, f"Console errors on {rel_entry}: {console_errors}"
        assert not page_errors, f"Page errors on {rel_entry}: {page_errors}"
        assert not external_requests, f"External network requests on {rel_entry}: {external_requests}"

        # Non-clinical disclaimer visible
        body_text = page.locator("body").inner_text().lower()
        assert "not a cleared medical device" in body_text

        # Evaluate initial theme metrics
        initial = page.evaluate(_MEASURE_CONTRAST_JS)
        assert initial["fg"] is not None
        assert _contrast_ratio(initial["fg"], initial["bg"]) >= 4.5

        # Interactive control target sizing >= 44x44px
        assert len(initial["controls"]) >= 3
        for ctrl in initial["controls"]:
            assert ctrl["width"] >= 43.9, f"Control too narrow: {ctrl}"
            assert ctrl["height"] >= 43.9, f"Control too short: {ctrl}"

        # Typography line-height (1.5-1.7) and prose measure (45-75ch)
        assert len(initial["proseMetrics"]) >= 1
        for pm in initial["proseMetrics"]:
            assert 1.5 <= pm["lhRatio"] <= 1.72, f"Out-of-band line-height: {pm}"
            assert 45.0 <= pm["measureCh"] <= 75.5, f"Out-of-band measure: {pm}"

        # Visual deliverables: non-empty SVGs + printable report section + tables
        non_empty_svgs = [s for s in initial["svgs"] if s["width"] >= 100 and s["height"] >= 60 and s["shapes"] >= 4]
        assert len(non_empty_svgs) >= 4, f"Expected >= 4 populated SVG charts, got {initial['svgs']}"
        assert page.locator(".print-report").count() >= 1
        assert page.locator("table").count() >= 1

        # Toggle theme and verify opposite theme also passes WCAG AA >= 4.5:1 and changes bg
        theme_btn = page.locator("#theme-toggle, [data-action='toggle-theme'], button:has-text('Theme'), button:has-text('Vellum'), button:has-text('Nocturnal')").first
        assert theme_btn.count() == 1
        theme_btn.click()
        page.wait_for_timeout(150)

        toggled = page.evaluate(_MEASURE_CONTRAST_JS)
        assert toggled["theme"] != initial["theme"] or toggled["bg"] != initial["bg"]
        assert _contrast_ratio(toggled["fg"], toggled["bg"]) >= 4.5

        # Interactive filters (device, subject, lens) update DOM/SVG cleanly
        selects = page.locator("select")
        assert selects.count() >= 3
        before_html = page.locator("main").inner_html()
        for idx in range(selects.count()):
            sel = selects.nth(idx)
            opts = sel.locator("option")
            if opts.count() >= 2:
                val = opts.nth(1).get_attribute("value")
                if val is not None:
                    sel.select_option(val)
                    page.wait_for_timeout(100)
        after_html = page.locator("main").inner_html()
        assert after_html != before_html

        assert not console_errors, f"Console errors after interactions on {rel_entry}: {console_errors}"
        assert not page_errors, f"Page errors after interactions on {rel_entry}: {page_errors}"
        assert not external_requests, f"External requests after interactions on {rel_entry}: {external_requests}"

        browser.close()


def test_port_bundle_sample_report_html_renders_cleanly():
    report_path = REPO_ROOT / "port_bundle" / "report_sample.html"
    assert report_path.is_file()

    console_errors: list[str] = []
    page_errors: list[str] = []
    external_requests: list[str] = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu"],
        )
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda exc: page_errors.append(str(exc)))
        page.on(
            "request",
            lambda req: external_requests.append(req.url)
            if not (req.url.startswith("file://") or req.url.startswith("data:"))
            else None,
        )

        page.goto(report_path.as_uri(), wait_until="load")
        page.wait_for_timeout(150)

        assert not console_errors
        assert not page_errors
        assert not external_requests
        text = page.locator("body").inner_text().lower()
        assert "not a cleared medical device" in text
        assert "ctrl_v4" in text and "ctrl_v5" in text

        browser.close()
