"""Black-box acceptance tests for web/ bundle, editorial budgets, hygiene, and audit_digest CLI."""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.audit_digest import (  # noqa: E402
    ALLOWED_ACCENTS,
    CONSTITUTIONAL_FLAGS,
    CONSTITUTIONAL_STRINGS,
    EM_DASH_RE,
    HYPE_RE,
    JARGON_PATTERNS,
    LEGACY_PATTERNS,
    META_VENDOR_RE,
    MONOREPO_ROOT,
    PERSONAL_NAME_PATTERNS,
    REQUIRED_CSP_DIRECTIVES,
    VENDOR_RE,
    _extract_fallback_manifest,
    _extract_theme_vars,
    _parse_hex_or_rgb,
    _resolve_css_var,
    contrast_ratio,
    run_audit,
)


def _walk_strings(obj, out: list[str] | None = None) -> list[str]:
    if out is None:
        out = []
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, list):
        for item in obj:
            _walk_strings(item, out)
    elif isinstance(obj, dict):
        for v in obj.values():
            _walk_strings(v, out)
    return out


class TestWebAndHygiene(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.web_dir = PROJECT_ROOT / "web"
        cls.output_manifest_path = PROJECT_ROOT / "output" / "slides_manifest.json"
        cls.web_manifest_path = cls.web_dir / "slides-manifest.json"
        cls.web_data_path = cls.web_dir / "slides-data.js"
        cls.html_path = cls.web_dir / "index.html"
        cls.css_path = cls.web_dir / "slides.css"
        cls.js_path = cls.web_dir / "slides.js"

    def test_web_csp_no_inline_handlers_no_cdns_and_landmarks(self) -> None:
        html = self.html_path.read_text(encoding="utf-8")

        csp_match = re.search(
            r'<meta\b[^>]*http-equiv=["\']Content-Security-Policy["\'][^>]*content=(["\'])(.*?)\1',
            html,
            re.IGNORECASE | re.DOTALL,
        )
        self.assertIsNotNone(csp_match, "web/index.html missing Content-Security-Policy meta tag")
        csp_val = csp_match.group(2)
        for directive in REQUIRED_CSP_DIRECTIVES:
            self.assertIn(directive, csp_val, f"CSP missing {directive!r}")

        self.assertIsNone(re.search(r"<style\b", html, re.IGNORECASE))
        self.assertIsNone(re.search(r"\sstyle\s*=", html, re.IGNORECASE))
        self.assertIsNone(re.search(r"\son[a-z]+\s*=", html, re.IGNORECASE))
        self.assertIsNone(re.search(r"<iframe\b", html, re.IGNORECASE))
        self.assertIsNone(
            re.search(r'<(?:script|link|img|video|source)\b[^>]*(?:src|href)=["\']https?://', html, re.IGNORECASE)
        )

        self.assertIsNotNone(re.search(r'class=["\'][^"\']*\bskip-link\b', html, re.IGNORECASE))
        self.assertIsNotNone(re.search(r'<main\b[^>]*\bid=["\']main-content["\']', html, re.IGNORECASE))
        self.assertEqual(len(re.findall(r"<h1\b", html, re.IGNORECASE)), 1)

        prev_lvl = 0
        for hm in re.finditer(r"<h([1-6])\b", html, re.IGNORECASE):
            lvl = int(hm.group(1))
            if prev_lvl > 0:
                self.assertLessEqual(lvl, prev_lvl + 1, f"Skipped heading h{prev_lvl} -> h{lvl}")
            prev_lvl = lvl

        visible_outside_details = re.sub(
            r"<details(?![^>]*\bopen\b)[^>]*>[\s\S]*?</details>",
            "",
            html,
            flags=re.IGNORECASE,
        )
        for inv in CONSTITUTIONAL_STRINGS:
            self.assertIn(inv, visible_outside_details)

    def test_web_js_safe_dom_and_no_cdns(self) -> None:
        js = self.js_path.read_text(encoding="utf-8")
        self.assertNotRegex(js, r"\.innerHTML\b")
        self.assertNotRegex(js, r"\.outerHTML\b")
        self.assertNotRegex(js, r"\binsertAdjacentHTML\b")
        self.assertNotRegex(js, r"\bdocument\.write\b")
        self.assertNotRegex(js, r"\bsetAttribute\s*\(\s*[\"']style[\"']")
        self.assertNotRegex(js, r"<iframe\b")

        for url_m in re.finditer(r"https?://[^\s\"'`<>]+", js):
            url = url_m.group(0)
            self.assertTrue(
                url.startswith("http://www.w3.org/2000/svg") or url.startswith("https://nuclide-research.com"),
                f"Forbidden external URL in web/slides.js: {url}",
            )

    def test_web_css_palettes_contrast_touch_targets_measure_and_line_height(self) -> None:
        css = self.css_path.read_text(encoding="utf-8")
        self.assertIn('data-theme="vellum"', css)
        for aura in sorted(ALLOWED_ACCENTS):
            self.assertIn(f'data-aura="{aura}"', css)

        heights = [float(m.group(1)) for m in re.finditer(r"min-height\s*:\s*(\d+(?:\.\d+)?)px", css)]
        self.assertTrue(any(h >= 44.0 for h in heights), "Missing >= 44px touch target rule")

        ch_vals = [float(m.group(1)) for m in re.finditer(r"max-width\s*:\s*(\d+(?:\.\d+)?)ch", css)]
        self.assertTrue(any(45.0 <= ch <= 75.0 for ch in ch_vals), "Missing 45-75ch prose measure")

        lh_vals = [float(m.group(1)) for m in re.finditer(r"line-height\s*:\s*(\d+(?:\.\d+)?)\s*;", css)]
        self.assertTrue(any(1.5 <= lh <= 1.7 for lh in lh_vals), "Missing 1.5-1.7 line-height")

        root_vars = _extract_theme_vars(css, r":root")
        noct_vars = {**root_vars, **_extract_theme_vars(css, r"\[data-theme=[\"']nocturnal[\"']\]")}
        vell_vars = _extract_theme_vars(css, r"\[data-theme=[\"']vellum[\"']\]")

        for theme_name, tvars in (("nocturnal", noct_vars), ("vellum", vell_vars)):
            bg_candidates = [
                _resolve_css_var(tvars[k], tvars)
                for k in ("--bg", "--bg-canvas", "--canvas", "--slide-bg", "--surface", "--card-bg")
                if k in tvars
            ]
            fg_candidates = [
                _resolve_css_var(tvars[k], tvars)
                for k in ("--text", "--fg", "--fg-primary", "--ink", "--text-primary")
                if k in tvars
            ]
            muted_candidates = [
                _resolve_css_var(tvars[k], tvars)
                for k in ("--muted", "--text-muted", "--fg-muted", "--ink-muted")
                if k in tvars
            ]
            bg_rgb = next((_parse_hex_or_rgb(v) for v in bg_candidates if v and _parse_hex_or_rgb(v)), None)
            fg_rgb = next((_parse_hex_or_rgb(v) for v in fg_candidates if v and _parse_hex_or_rgb(v)), None)
            muted_rgb = next((_parse_hex_or_rgb(v) for v in muted_candidates if v and _parse_hex_or_rgb(v)), None)
            self.assertIsNotNone(bg_rgb, f"{theme_name} missing resolvable background variable")
            self.assertIsNotNone(fg_rgb, f"{theme_name} missing resolvable foreground variable")
            self.assertGreaterEqual(contrast_ratio(bg_rgb, fg_rgb), 4.5, f"{theme_name} fg/bg < 4.5:1")
            if muted_rgb is not None:
                self.assertGreaterEqual(contrast_ratio(bg_rgb, muted_rgb), 4.5, f"{theme_name} muted/bg < 4.5:1")

    def test_manifest_fallback_parity_and_word_budgets(self) -> None:
        out_manifest = json.loads(self.output_manifest_path.read_text(encoding="utf-8"))
        web_manifest = json.loads(self.web_manifest_path.read_text(encoding="utf-8"))
        fallback_manifest = _extract_fallback_manifest(self.web_data_path.read_text(encoding="utf-8"))

        self.assertEqual(web_manifest, out_manifest)
        self.assertEqual(fallback_manifest, web_manifest)

        self.assertEqual(out_manifest["deck_count"], 9)
        self.assertEqual(out_manifest["total_slides"], 60)
        for k, expected in CONSTITUTIONAL_FLAGS.items():
            self.assertIs(out_manifest["constitutional"][k], expected)
        self.assertEqual(out_manifest["constitutional"]["external_actions"], 0)
        self.assertEqual(out_manifest["constitutional"]["cloud_tokens_used"], 0)

        self.assertNotIn("source_path", self.output_manifest_path.read_text(encoding="utf-8"))
        self.assertNotIn("source_path", self.web_manifest_path.read_text(encoding="utf-8"))

        total_slides = 0
        for deck in out_manifest["decks"]:
            visual_count = 0
            for slide in deck["slides"]:
                total_slides += 1
                self.assertLessEqual(len(slide["title"]), 65)
                words = len(
                    (slide["headline"] + " " + slide["prose"] + " " + " ".join(slide["bullets"])).split()
                )
                mode = slide["layout_mode"]
                if mode == "visual-diagram":
                    visual_count += 1
                    self.assertTrue(15 <= words <= 35, f"{slide['slide_id']} visual-diagram words={words}")
                else:
                    self.assertIn(mode, ("editorial", "metrics-grid"))
                    self.assertTrue(25 <= words <= 60, f"{slide['slide_id']} {mode} words={words}")
            self.assertLessEqual(visual_count, 2, f"{deck['slug']} visual-diagram count={visual_count}")
        self.assertEqual(total_slides, 60)

    def test_public_hygiene_across_manifest_and_web_assets(self) -> None:
        out_manifest = json.loads(self.output_manifest_path.read_text(encoding="utf-8"))
        for s in _walk_strings(out_manifest):
            self.assertIsNone(EM_DASH_RE.search(s))
            for _, pat in PERSONAL_NAME_PATTERNS:
                self.assertIsNone(pat.search(s))
            self.assertIsNone(VENDOR_RE.search(s))
            self.assertIsNone(META_VENDOR_RE.search(s))
            for _, pat in LEGACY_PATTERNS:
                self.assertIsNone(pat.search(s))
            for _, pat in JARGON_PATTERNS:
                self.assertIsNone(pat.search(s))
            self.assertIsNone(HYPE_RE.search(s), f"Hype qualifier in manifest string: {s!r}")

        for p in (self.html_path, self.css_path, self.js_path, self.web_data_path, self.web_manifest_path):
            raw = p.read_text(encoding="utf-8")
            self.assertIsNone(EM_DASH_RE.search(raw), f"{p.name} contains U+2014 or &mdash;")
            for pat_name, pat in PERSONAL_NAME_PATTERNS:
                self.assertIsNone(pat.search(raw), f"{p.name} matched [{pat_name}]")
            self.assertIsNone(VENDOR_RE.search(raw), f"{p.name} matched VENDOR_RE")
            self.assertIsNone(META_VENDOR_RE.search(raw), f"{p.name} matched META_VENDOR_RE")
            for pat_name, pat in LEGACY_PATTERNS:
                self.assertIsNone(pat.search(raw), f"{p.name} matched legacy [{pat_name}]")

    def test_area_pipeline_stages_and_research_config_source_paths(self) -> None:
        cfg_path = PROJECT_ROOT / "config" / "research_config.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        out_manifest = json.loads(self.output_manifest_path.read_text(encoding="utf-8"))

        monorepo_resolved = MONOREPO_ROOT.resolve()
        area_item_counts: dict[str, int] = {}
        for area in cfg["areas"]:
            area_item_counts[area["id"]] = len(area["items"])
            for item in area["items"]:
                if "source_paths" in item and item["source_paths"] is not None:
                    self.assertIsInstance(item["source_paths"], list)
                    self.assertTrue(len(item["source_paths"]) > 0)
                    for sp in item["source_paths"]:
                        self.assertFalse(Path(sp).is_absolute(), f"Absolute source_paths entry: {sp!r}")
                        cand = (MONOREPO_ROOT / sp).resolve()
                        self.assertTrue(cand.is_relative_to(monorepo_resolved), f"Escaped monorepo: {sp!r}")
                        self.assertTrue(cand.is_file(), f"Missing source_paths target: {sp!r}")

        pipeline_slides_checked = 0
        for deck in out_manifest["decks"]:
            area_id = deck.get("area_id")
            for slide in deck["slides"]:
                if slide.get("diagram_type") != "area-pipeline":
                    continue
                pipeline_slides_checked += 1
                stages = slide["diagram_data"]["stages"]
                expected = min(4, area_item_counts[area_id])
                self.assertEqual(
                    len(stages),
                    expected,
                    f"{slide['slide_id']} stages={len(stages)} != expected {expected}",
                )
                for st in stages:
                    if "short_label" in st:
                        sl = str(st["short_label"]).strip()
                        self.assertTrue(1 <= len(sl) <= 22, f"{slide['slide_id']} short_label len={len(sl)}: {sl!r}")
                        self.assertFalse(sl.endswith("..."), f"{slide['slide_id']} truncated short_label: {sl!r}")
        self.assertEqual(pipeline_slides_checked, 8)

    def test_audit_digest_cli_exits_zero(self) -> None:
        report = run_audit(PROJECT_ROOT)
        self.assertTrue(report.passed, f"run_audit failed:\n" + "\n".join(report.failures))

        proc = subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "src" / "audit_digest.py")],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"audit_digest.py exited {proc.returncode}:\n{proc.stdout}\n{proc.stderr}",
        )


if __name__ == "__main__":
    unittest.main()
