"""Black-box tests for dashboard/port_bundle parity, CSP, Zoe's 10 Design Laws, Playwright, and guardrails."""

from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
DASHBOARD_DIR = REPO_ROOT / "dashboard"
PORT_BUNDLE_DIR = REPO_ROOT / "port_bundle"

EXPECTED_CONSTITUTIONAL = {
    "advisory_only": True,
    "clinical_action_authorized": False,
    "cure_claim": False,
    "wet_lab_validation_required": True,
    "sentience_claimed": False,
    "zoe_clone_claimed": False,
    "l5_agi_qualified": False,
}

EXPECTED_CSP = (
    "default-src 'none'; style-src 'self'; script-src 'self'; "
    "img-src 'self' data:; connect-src 'self';"
)


def _extract_fallback_json(js_text: str) -> dict[str, object]:
    m = re.search(
        r"/\* __FALLBACK_DATA_START__ \*/\s*const FALLBACK_DATA = (.*?);\s*/\* __FALLBACK_DATA_END__ \*/",
        js_text,
        re.DOTALL,
    )
    assert m is not None, "Missing FALLBACK_DATA markers in app.js"
    return json.loads(m.group(1))


# ---------------------------------------------------------------------------
# 1. Dashboard & port_bundle Parity + FALLBACK_DATA Sync + Node Syntax
# ---------------------------------------------------------------------------


def test_dashboard_and_port_bundle_parity_and_fallback_sync() -> None:
    assert (PORT_BUNDLE_DIR / "README.md").is_file()
    readme_text = (PORT_BUNDLE_DIR / "README.md").read_text(encoding="utf-8")
    assert "Universal pluggable ModelBackend protocol" in readme_text

    for fname in ("index.html", "styles.css", "app.js", "data.json"):
        d_path = DASHBOARD_DIR / fname
        p_path = PORT_BUNDLE_DIR / fname
        assert d_path.is_file(), f"Missing {d_path}"
        assert p_path.is_file(), f"Missing {p_path}"
        assert d_path.read_bytes() == p_path.read_bytes(), f"Parity mismatch on {fname}"

    data_json = json.loads((DASHBOARD_DIR / "data.json").read_text(encoding="utf-8"))
    js_text = (DASHBOARD_DIR / "app.js").read_text(encoding="utf-8")
    fallback_json = _extract_fallback_json(js_text)
    assert fallback_json == data_json

    assert data_json["ruler_order"] == [
        "uniform",
        "high_end",
        "luxury_high_bar",
        "ultra_high",
        "swellmark_bandpass",
    ]
    for k, v in EXPECTED_CONSTITUTIONAL.items():
        assert data_json["constitutional"][k] is v

    node_bin = shutil.which("node")
    if node_bin is not None:
        res = subprocess.run(
            [node_bin, "--check", str(DASHBOARD_DIR / "app.js")],
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, res.stderr or res.stdout


# ---------------------------------------------------------------------------
# 2. Strict CSP, Zero External CDNs, Zero Inline Style/Script, Zero .style.*
# ---------------------------------------------------------------------------


def test_strict_csp_zero_cdn_and_zero_inline_styles_or_scripts() -> None:
    html_text = (DASHBOARD_DIR / "index.html").read_text(encoding="utf-8")
    css_text = (DASHBOARD_DIR / "styles.css").read_text(encoding="utf-8")
    js_text = (DASHBOARD_DIR / "app.js").read_text(encoding="utf-8")

    assert EXPECTED_CSP in html_text
    assert "<style" not in html_text.lower()
    assert not re.search(r"<script(?![^>]*\bsrc=)", html_text, re.IGNORECASE)
    assert not re.search(r"\bstyle\s*=", html_text, re.IGNORECASE)
    assert not re.search(r"\bon[a-z]+\s*=", html_text, re.IGNORECASE)

    # Zero external http:// or https:// CDN references (allow W3C SVG XML namespace URI)
    js_code_only = re.sub(
        r"/\* __FALLBACK_DATA_START__ \*/.*?/\* __FALLBACK_DATA_END__ \*/",
        "",
        js_text,
        flags=re.DOTALL,
    )
    js_without_svg_ns = js_code_only.replace("http://www.w3.org/2000/svg", "")
    for label, text in (("index.html", html_text), ("styles.css", css_text), ("app.js", js_without_svg_ns)):
        assert "http://" not in text and "https://" not in text, f"External URL found in {label}"

    # Zero .style.* or setAttribute("style", ...) in app.js
    assert ".style." not in js_code_only
    assert not re.search(r"""setAttribute\(\s*['"]style['"]""", js_code_only)


# ---------------------------------------------------------------------------
# 3. Zoe's 10 Design Laws CSS & Structural Compliance
# ---------------------------------------------------------------------------


def test_design_laws_css_and_7_chunk_layout() -> None:
    html_text = (DASHBOARD_DIR / "index.html").read_text(encoding="utf-8")
    css_text = (DASHBOARD_DIR / "styles.css").read_text(encoding="utf-8")

    assert 'html[data-theme="dark"]' in css_text
    assert 'html[data-theme="light"]' in css_text
    assert "--bg-canvas: #0D1017;" in css_text
    assert "--bg-surface: #151A24;" in css_text
    assert "--bg-canvas: #F6F2E9;" in css_text
    assert "--bg-surface: #FFFDF8;" in css_text
    assert "min-height: 44px;" in css_text
    assert "min-width: 44px;" in css_text
    assert "max-width: 65ch;" in css_text
    assert "line-height: 1.6;" in css_text
    assert "font-size: 2.25rem;" in css_text
    assert "gap: 32px;" in css_text

    sections = re.findall(r"<section\b", html_text)
    assert 4 <= len(sections) <= 7, f"Expected 4..7 sections (Miller's Law), got {len(sections)}"

    # All 7 constitutional flag keys referenced in app.js renderer
    js_text = (DASHBOARD_DIR / "app.js").read_text(encoding="utf-8")
    for flag in EXPECTED_CONSTITUTIONAL:
        assert flag in js_text


# ---------------------------------------------------------------------------
# 4. Playwright Offline file:// Rendering Verification
# ---------------------------------------------------------------------------


def test_playwright_offline_file_rendering() -> None:
    sync_api = pytest.importorskip("playwright.sync_api")

    console_errors: list[str] = []
    page_errors: list[str] = []

    with sync_api.sync_playwright() as p:
        chrome_path = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
        try:
            if chrome_path:
                browser = p.chromium.launch(executable_path=chrome_path, headless=True)
            else:
                browser = p.chromium.launch(headless=True)
        except Exception as exc:
            pytest.skip(f"Playwright browser executable unavailable: {exc}")
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.on(
            "console",
            lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
        )
        page.on("pageerror", lambda exc: page_errors.append(str(exc)))

        page.goto((DASHBOARD_DIR / "index.html").as_uri(), wait_until="domcontentloaded")
        page.wait_for_selector("#kphi-timeseries-chart svg")

        assert page.locator("#data-source-badge").inner_text() == "Offline file:// Parity"

        # Verify all 5 SVG charts rendered non-empty bounding boxes
        for chart_id in (
            "#kphi-timeseries-chart svg",
            "#slice-trajectory-chart svg",
            "#coverage-staircase-chart svg",
            "#tomography-heatmap-svg svg",
            "#behavioral-radar-svg svg",
        ):
            box = page.locator(chart_id).bounding_box()
            assert box is not None and box["width"] > 100 and box["height"] > 80

        # Theme toggle Dark -> Light -> Dark
        assert page.locator("html").get_attribute("data-theme") == "dark"
        page.click("#theme-toggle")
        assert page.locator("html").get_attribute("data-theme") == "light"
        assert page.locator("#theme-toggle").get_attribute("aria-pressed") == "true"
        page.click("#theme-toggle")
        assert page.locator("html").get_attribute("data-theme") == "dark"

        # Ruler selector button interaction
        ultra_btn = page.locator('button[data-ruler="ultra_high"]')
        ultra_btn.click()
        assert ultra_btn.get_attribute("aria-pressed") == "true"
        assert "Ultra-High Frontier" in page.locator("#active-ruler-caption").inner_text()

        # Heatmap mode toggle (Model A -> Difference Map Delta K)
        page.click('button[data-hm-mode="model_a"]')
        assert "Domain x Difficulty Heatmap:" in page.locator("#heatmap-heading").inner_text()
        page.click('button[data-hm-mode="diff"]')
        assert "Difference Map Delta K" in page.locator("#heatmap-heading").inner_text()

        # All 7 constitutional flags rendered visibly in footer
        flags_text = page.locator("#constitutional-flags-grid").inner_text()
        for flag in EXPECTED_CONSTITUTIONAL:
            assert flag in flags_text

        browser.close()

    assert console_errors == [], f"Console errors during file:// render: {console_errors}"
    assert page_errors == [], f"Uncaught page errors during file:// render: {page_errors}"


# ---------------------------------------------------------------------------
# 5. Repo-Wide Hygiene: Zero Em Dashes, Zero Personal Names, Neutral UI Copy
# ---------------------------------------------------------------------------


def test_repo_wide_hygiene_and_neutral_ui_copy() -> None:
    forbidden_names = [
        "".join(["k", "loster"]),
        "".join(["nich", "olas"]),
    ]
    forbidden_ui_brands = [
        "".join(["o'", "reilly"]),
        "".join(["ore", "illy"]),
        "".join(["open", "ai"]),
        "".join(["anthr", "opic"]),
        "".join(["gem", "ini"]),
        "".join(["chat", "gpt"]),
        "".join(["cla", "ude"]),
    ]

    for path in sorted(REPO_ROOT.rglob("*")):
        if not path.is_file():
            continue
        if any(part in {"__pycache__", ".pytest_cache", ".git", ".egg-info"} for part in path.parts):
            continue
        if path.suffix in {".pyc"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        assert "\u2014" not in text, f"Found U+2014 em dash in {path.relative_to(REPO_ROOT)}"
        low = text.lower()
        for name in forbidden_names:
            assert name not in low, f"Found forbidden personal name in {path.relative_to(REPO_ROOT)}"

    for bundle_dir in (DASHBOARD_DIR, PORT_BUNDLE_DIR):
        for path in sorted(bundle_dir.iterdir()):
            if not path.is_file():
                continue
            low = path.read_text(encoding="utf-8").lower()
            for brand in forbidden_ui_brands:
                assert brand not in low, f"Found third-party brand {brand!r} in {path}"
