"""Black-box acceptance & regression suite for Zoe & NuClide Research Google Sites Bundle.

Verifier: Mono (2, -1) - Secret-Sauce IP lock, CSP & sandboxed iframe QA firewall.
Validates deliverables strictly against ORIGINAL_REQUEST.md and SPEC.md.
"""

from __future__ import annotations

import base64
import hashlib
import html
import http.server
import json
import os
import re
import subprocess
import sys
import threading
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import pytest
from playwright.sync_api import Browser, sync_playwright

BUNDLE_ROOT = Path(__file__).resolve().parent.parent
SOURCE_REPO = Path("/media/cowboy/research/nuclide-research.com")
SOURCE_COMMIT = "0984e1990a22111381ce618987a1bdf50f09dd5c"
BASE_URL = "https://www.nuclide-research.com"
CHROME_PATH = "/usr/bin/google-chrome"
CHROME_ARGS = ["--no-sandbox", "--disable-dev-shm-usage"]

CONSTITUTIONAL_INVARIANTS = (
    "advisory_only=True",
    "clinical_action_authorized=False",
    "cure_claim=False",
    "wet_lab_validation_required=True",
    "sentience_claimed=False",
    "zoe_clone_claimed=False",
    "l5_agi_qualified=False",
)


@dataclass(frozen=True)
class ExpectedRoute:
    index: int
    slug: str
    route_slug: str
    page_title: str
    custom_url_path: str
    public_url: str
    parent_page: str | None
    embed_file: str
    live_url_embed_fallback: str


EXPECTED_ROUTES: tuple[ExpectedRoute, ...] = (
    ExpectedRoute(
        1, "01_home", "home", "Home", "home",
        f"{BASE_URL}/", None, "embeds/01_home.html",
        "https://nuclide-research.com/",
    ),
    ExpectedRoute(
        2, "02_zoe", "zoe", "Zoe", "zoe",
        f"{BASE_URL}/zoe", None, "embeds/02_zoe.html",
        "https://nuclide-research.com/zoe/",
    ),
    ExpectedRoute(
        3, "03_slides", "slides", "Slides", "slides",
        f"{BASE_URL}/slides", None, "embeds/03_slides.html",
        "https://nuclide-research.com/slides/",
    ),
    ExpectedRoute(
        4, "04_autonomy_lab", "autonomy-lab", "Autonomy Lab", "autonomy-lab",
        f"{BASE_URL}/autonomy-lab", None, "embeds/04_autonomy_lab.html",
        "https://nuclide-research.com/autonomy-lab/",
    ),
    ExpectedRoute(
        5, "05_ablation", "ablation", "Ablation + GEM", "ablation",
        f"{BASE_URL}/ablation", None, "embeds/05_ablation.html",
        "https://nuclide-research.com/ablation/",
    ),
    ExpectedRoute(
        6, "06_buy", "buy", "Buy & Download", "buy",
        f"{BASE_URL}/buy", None, "embeds/06_buy.html",
        "https://nuclide-research.com/buy/",
    ),
    ExpectedRoute(
        7, "07_values", "values", "Values", "values",
        f"{BASE_URL}/values", None, "embeds/07_values.html",
        "https://nuclide-research.com/values/",
    ),
    ExpectedRoute(
        8, "08_tomography_arena", "tomography-arena", "Tomography Arena", "tomography-arena",
        f"{BASE_URL}/tomography-arena", "Autonomy Lab", "embeds/08_tomography_arena.html",
        "https://nuclide-research.com/tomography-arena/",
    ),
    ExpectedRoute(
        9, "09_poetic_resonance", "poetic-resonance", "Poetic Resonance", "poetic-resonance",
        f"{BASE_URL}/poetic-resonance", "Autonomy Lab", "embeds/09_poetic_resonance.html",
        "https://nuclide-research.com/poetic-resonance/",
    ),
    ExpectedRoute(
        10, "10_gam1_biomechanics", "gam1-biomechanics", "GAM-1 Biomechanics", "gam1-biomechanics",
        f"{BASE_URL}/gam1-biomechanics", "Autonomy Lab", "embeds/10_gam1_biomechanics.html",
        "https://nuclide-research.com/gam1-biomechanics/",
    ),
    ExpectedRoute(
        11, "11_edge_stack", "edge-stack", "Edge Stack", "edge-stack",
        f"{BASE_URL}/edge-stack", "Autonomy Lab", "embeds/11_edge_stack.html",
        "https://nuclide-research.com/edge-stack/",
    ),
    ExpectedRoute(
        12, "12_am1_vessel", "am1-vessel", "AM-1 Vessel", "am1-vessel",
        f"{BASE_URL}/am1-vessel", "Autonomy Lab", "embeds/12_am1_vessel.html",
        "https://nuclide-research.com/am1-vessel/",
    ),
    ExpectedRoute(
        13, "13_autonomy64", "autonomy64", "Autonomy Console 64", "autonomy64",
        f"{BASE_URL}/autonomy64", "Autonomy Lab", "embeds/13_autonomy64.html",
        "https://nuclide-research.com/autonomy64/",
    ),
    ExpectedRoute(
        14, "14_universal_kernel", "universal-kernel", "Universal Kernel", "universal-kernel",
        f"{BASE_URL}/universal-kernel", "Autonomy Lab", "embeds/14_universal_kernel.html",
        "https://nuclide-research.com/universal-kernel/",
    ),
    ExpectedRoute(
        15, "15_gem1986", "gem1986", "GEM (1986)", "gem1986",
        f"{BASE_URL}/gem1986", "Autonomy Lab", "embeds/15_gem1986.html",
        "https://nuclide-research.com/gem1986/",
    ),
    ExpectedRoute(
        16, "16_blueprint", "blueprint", "Blueprint", "blueprint",
        f"{BASE_URL}/blueprint", "Autonomy Lab", "embeds/16_blueprint.html",
        "https://nuclide-research.com/blueprint/",
    ),
    ExpectedRoute(
        17, "17_zoe_identity", "zoe-identity", "Zoe Identity", "zoe-identity",
        f"{BASE_URL}/zoe-identity", "Autonomy Lab", "embeds/17_zoe_identity.html",
        "https://nuclide-research.com/zoe-identity/",
    ),
    ExpectedRoute(
        18, "18_unified_architecture", "unified-architecture", "Unified Architecture", "unified-architecture",
        f"{BASE_URL}/unified-architecture", "Autonomy Lab", "embeds/18_unified_architecture.html",
        "https://nuclide-research.com/unified-architecture/",
    ),
    ExpectedRoute(
        19, "19_research_universe", "research-universe", "Research Universe", "research-universe",
        f"{BASE_URL}/research-universe", "Autonomy Lab", "embeds/19_research_universe.html",
        "https://nuclide-research.com/research-universe/",
    ),
    ExpectedRoute(
        20, "20_aza_studio_v3", "aza-studio-v3", "AZA Studio v3.0", "aza-studio-v3",
        f"{BASE_URL}/aza-studio-v3", "Autonomy Lab", "embeds/20_aza_studio_v3.html",
        "https://nuclide-research.com/aza-studio-v3/",
    ),
    ExpectedRoute(
        21, "21_ablation_v3_portal", "ablation-v3", "Ablation v3.0 + GEM Portal", "ablation-v3",
        f"{BASE_URL}/ablation-v3", "Ablation + GEM", "embeds/21_ablation_v3_portal.html",
        "https://nuclide-research.com/ablation-v3/",
    ),
)

TOP_NAV_ORDER = [
    "Home",
    "Zoe",
    "Slides",
    "Autonomy Lab",
    "Ablation + GEM",
    "Buy & Download",
    "Values",
]

REQUIRED_ASSETS = (
    "assets/zoe-gem-logo.png",
    "assets/favicon.png",
    "assets/zoe-gem.svg",
    "assets/favicon.svg",
    "assets/zoe-avatar-256.png",
)

REQUIRED_DOCS = (
    "docs/GOOGLE_SITES_THEME_AND_ASSEMBLY_GUIDE.md",
    "docs/SQUARESPACE_TO_GOOGLE_SITES_CUTOVER.md",
)

REQUIRED_PASTE_DECK = (
    "paste_deck/index.html",
    "paste_deck/styles.css",
    "paste_deck/app.js",
)

REQUIRED_SCRIPTS = (
    "scripts/build_google_sites_bundle.py",
    "scripts/serve_paste_deck.py",
    "scripts/copy_embed.py",
)

SHOWCASE_SLUGS = {
    "04_autonomy_lab",
    "08_tomography_arena",
    "09_poetic_resonance",
    "10_gam1_biomechanics",
    "11_edge_stack",
    "12_am1_vessel",
    "13_autonomy64",
    "14_universal_kernel",
    "15_gem1986",
    "16_blueprint",
    "17_zoe_identity",
    "18_unified_architecture",
    "19_research_universe",
    "20_aza_studio_v3",
}

WAVE2_3_SLUGS = {
    "08_tomography_arena",
    "09_poetic_resonance",
    "10_gam1_biomechanics",
    "11_edge_stack",
    "12_am1_vessel",
    "13_autonomy64",
    "14_universal_kernel",
    "15_gem1986",
    "16_blueprint",
    "17_zoe_identity",
    "18_unified_architecture",
    "19_research_universe",
    "20_aza_studio_v3",
}


def _build_secret_sauce_patterns() -> list[tuple[str, re.Pattern[str]]]:
    tau = "t" + "au"
    phi = "p" + "hi"
    lam = "lam" + "bda"
    alp = "al" + "pha"
    sig = "sig" + "ma"
    tau_u = "\u03c4"
    phi_u1 = "\u03c6"
    phi_u2 = "\u03d5"
    delta_u = "\u0394"
    cap_phi_u = "\u03a6"
    return [
        ("accessible volume symbol", re.compile(rf"(?:\bA_(?:{tau}|{tau_u})|A_\\{tau})")),
        ("weighted functional symbol", re.compile(rf"(?:\bK_(?:{phi}|{phi_u1}|{phi_u2})|K_\\{phi})")),
        ("indicator function notation", re.compile(r"1\[" + r"p\(" + r"x\)")),
        ("kernel derivative notation", re.compile(rf"(?:\b{phi}|\\{phi}|{phi_u1}|{phi_u2})'\s*\(")),
        ("capped-Tsallis solver identifier", re.compile(r"\b" + "_".join(["solve", "capped", "tsallis"]) + r"\b")),
        ("bandpass KKT solver identifier", re.compile(r"\b" + "".join(["solve", "Bandpass", "KKT"]) + r"\b")),
        ("semantic entropy delta token", re.compile(rf"(?:\bDelta|{delta_u})H_" + "sem" + r"\b")),
        ("voice coupling gain token", re.compile(rf"(?:\bPhi|{cap_phi_u})_" + "voice" + r"\b")),
        ("Goldilocks surprisal constant", re.compile(r"S\*\s*=\s*6" + r"\.8")),
        ("tolerance sigma parameter", re.compile(rf"\b{sig}_(?:v|M|e|{phi})\b")),
        ("scoring weight parameter", re.compile(r"\bw_(?:" + "|".join(["perf", "sym", "effort", "task", "comfort", "load_safety"]) + r")")),
        ("coupling min-power formula", re.compile(r"\(\s*min\s+" + r"p_j\s*\)\^" + r"0\.45")),
        ("exponential decay formula", re.compile(rf"exp\(\s*-\s*\\?{lam}")),
        ("KKT clip vector formula", re.compile(r"c" + r"lip\(\s*\[")),
        ("Tsallis KKT bracket factor", re.compile(rf"\[\(\s*{alp}\s*-\s*1\s*\)")),
        ("bandpass floor threshold token", re.compile(rf"\b{tau}_min\b")),
        ("bandpass ceiling threshold token", re.compile(rf"\b{tau}_max\b")),
        ("capped-Tsallis solver label", re.compile("c" + r"apped[-_]?ts" + "allis", re.IGNORECASE)),
        ("bandpass functional symbol", re.compile(r"\b" + "_".join(["K", "band"]) + r"\b")),
        ("prosodic resonance volume symbol", re.compile(rf"\bR_{tau}\b")),
        ("prosodic meter entropy symbol", re.compile(rf"\bH_" + "meter" + r"\b")),
        ("Math.exp solver call", re.compile(r"M" + r"ath\.e" + r"xp\(")),
    ]


SECRET_SAUCE_PATTERNS = _build_secret_sauce_patterns()

PERSONAL_NAME_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Zoe Ruth Kloster", re.compile(r"zoe\s+ruth\s+kloster", re.IGNORECASE)),
    ("Nicholas", re.compile(r"\bnicholas\b", re.IGNORECASE)),
    ("Kloster", re.compile(r"\bkloster\b", re.IGNORECASE)),
    ("Nick's Room / Nick", re.compile(r"\bnick(?:'s|\s+room)\b", re.IGNORECASE)),
    ("$nicholaskloster2", re.compile(r"nicholaskloster2", re.IGNORECASE)),
    ("@zellkernel", re.compile(r"zellkernel", re.IGNORECASE)),
    ("nicholas@nuclide-research.com", re.compile(r"nicholas@nuclide-research\.com", re.IGNORECASE)),
    ("github.com/Nicholas-Michael-Kloster", re.compile(r"github\.com/Nicholas-Michael-Kloster", re.IGNORECASE)),
    ("nicholas-michael-kloster.github.io", re.compile(r"nicholas-michael-kloster\.github\.io", re.IGNORECASE)),
    ("x.com/nicholasplus", re.compile(r"x\.com/nicholasplus", re.IGNORECASE)),
    ("Kloster-Cubed.docx", re.compile(r"Kloster-Cubed\.docx", re.IGNORECASE)),
    ("poetry-archive path", re.compile(r"/home/cowboy/poetry-archive", re.IGNORECASE)),
)

VENDOR_RE = re.compile(
    r"\b(?:Claude|ChatGPT|GPT|OpenAI|Anthropic|Gemini|Google|Llama|Qwen|DeepSeek|Mistral|Cohere|xAI|Grok|Amazon|Bedrock|Ergo|Nova|Titan)\b",
    re.IGNORECASE,
)
META_VENDOR_RE = re.compile(r"\bMeta\b")
GOOGLE_SUBSTR_RE = re.compile(r"google(?:-sites)?", re.IGNORECASE)

LEGACY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("U+2014 em dash", re.compile(r"\u2014|&mdash;", re.IGNORECASE)),
    ("companion wording", re.compile(r"\bcompanions?\b", re.IGNORECASE)),
    ("MCP/plugin term", re.compile(r"\bmcp\b|\bplugins?\b", re.IGNORECASE)),
    ("Ablation Perpetual / $500", re.compile(r"Ablation Perpetual|\$500\s+one-time", re.IGNORECASE)),
    ("orders@", re.compile(r"orders@", re.IGNORECASE)),
    ("Stripe / Lemon Squeezy", re.compile(r"\bStripe\b|Lemon Squeezy", re.IGNORECASE)),
    ("Offline-First Harbor / Safe Harbor", re.compile(r"offline-first\s+harbor|safe\s+harbor", re.IGNORECASE)),
    ("Left Wing Primary Interface", re.compile(r"left\s+wing\s+primary\s+interface", re.IGNORECASE)),
    ("0 Cloud Tokens", re.compile(r"\b0\s+cloud\s+tokens?\b", re.IGNORECASE)),
    ("55/55 Units / 0 Orphans", re.compile(r"55/55\s+units|0\s+orphans", re.IGNORECASE)),
    ("Zoe coordinator framing", re.compile(r"\b(?:Honeycomb|Central|Core|Lead|Constitutional)\s+coordinator\b|\bcoordinated\s+(?:by|under)\s+Zoe\b", re.IGNORECASE)),
    ("Legacy $0 / Classroom / Zoe Core tier", re.compile(r"\$0(?:\b|[^0-9.])|\btier-zoe-core\b|\bZoe Core\b|\bClassroom Academic\b|\bbuyAddonClassroom\b", re.IGNORECASE)),
    ("IP-locked file download", re.compile(r"\.download\s*=\s*[\"'][^\"']*\.(?:pbin|p|p8|d64|prg|scad|stl|csv|pptx|c|cpp|h|rs|apk|iso)[\"']|\bExport\s+\.P(?:BIN)?\b|\bDownload\s+(?:\.P\b|am1_enclosure\.scad|REV_A_BOM\.csv)|slides/decks/[^\"'\s]+\.pptx\b|data:application/octet-stream", re.IGNORECASE)),
    ("Forbidden unbacked /api/ call", re.compile(r"/api/[a-z0-9_-]+", re.IGNORECASE)),
    ("Internal SDK/form/report leak", re.compile(r"edge_core/c/autocon\.c|gem_autonomy\.c|am1_enclosure\.scad|REV_A_BOM\.csv|forms/form_ul0[12]|README_PORTABLE|report_sample\.(?:html|md)", re.IGNORECASE)),
    ("Out-of-scope C++20 reference", re.compile(r"C\+\+20\b", re.IGNORECASE)),
    ("Inaccurate tomography-arena framing", re.compile(r"\bjudge-versus-referee\b|\bbehavioral\s+heatmaps\b", re.IGNORECASE)),
)


class _TagCollector(HTMLParser):
    """Collects tags & attributes from HTML without executing scripts."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.anchors: list[dict[str, str]] = []
        self.external_tags: list[tuple[str, str]] = []
        self.relative_attr_tags: list[tuple[str, str, str]] = []
        self.csp_metas: list[str] = []
        self.has_theme_toggle = False
        self.forbidden_media: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if attr_map.get("id") == "themeToggle":
            self.has_theme_toggle = True

        if tag_l in ("video", "source"):
            self.forbidden_media.append(tag_l)

        if tag_l == "meta" and attr_map.get("http-equiv", "").lower() == "content-security-policy":
            self.csp_metas.append(attr_map.get("content", ""))

        if tag_l == "a":
            self.anchors.append(attr_map)

        for attr_name in ("src", "href"):
            if attr_name in attr_map:
                val = attr_map[attr_name].strip()
                if val.startswith("./") or val.startswith("../"):
                    self.relative_attr_tags.append((tag_l, attr_name, val))

        if tag_l in ("script", "img") and "src" in attr_map:
            src = attr_map["src"].strip()
            if re.match(r"^https?://", src, re.IGNORECASE):
                self.external_tags.append((tag_l, src))

        if tag_l == "link":
            rel_val = attr_map.get("rel", "").lower()
            href = attr_map.get("href", "").strip()
            if "stylesheet" in rel_val and re.match(r"^https?://", href, re.IGNORECASE):
                self.external_tags.append((tag_l, href))


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _visible_html_outside_closed_details(raw_html: str) -> str:
    no_scripts = re.sub(r"<script\b[^>]*>[\s\S]*?</script>", "", raw_html, flags=re.IGNORECASE)
    no_styles = re.sub(r"<style\b[^>]*>[\s\S]*?</style>", "", no_scripts, flags=re.IGNORECASE)
    return re.sub(r"<details(?![^>]*\bopen\b)[^>]*>[\s\S]*?</details>", "", no_styles, flags=re.IGNORECASE)


# ---------------------------------------------------------------------------
# 1. Static Artifact & Manifest Integrity
# ---------------------------------------------------------------------------


def test_required_deliverables_exist() -> None:
    missing: list[str] = []
    for route in EXPECTED_ROUTES:
        p = BUNDLE_ROOT / route.embed_file
        if not p.is_file() or p.stat().st_size == 0:
            missing.append(route.embed_file)

    for rel in (
        "manifest/google_sites_manifest.json",
        *REQUIRED_ASSETS,
        *REQUIRED_DOCS,
        *REQUIRED_PASTE_DECK,
        *REQUIRED_SCRIPTS,
    ):
        p = BUNDLE_ROOT / rel
        if not p.is_file() or p.stat().st_size == 0:
            missing.append(rel)

    assert not missing, f"Missing or empty deliverables: {missing}"

    for png_rel in ("assets/zoe-gem-logo.png", "assets/favicon.png", "assets/zoe-avatar-256.png"):
        assert (BUNDLE_ROOT / png_rel).read_bytes().startswith(b"\x89PNG\r\n\x1a\n"), f"{png_rel} invalid PNG header"

    for svg_rel in ("assets/zoe-gem.svg", "assets/favicon.svg"):
        assert "<svg" in (BUNDLE_ROOT / svg_rel).read_text(encoding="utf-8").lower(), f"{svg_rel} invalid SVG"


def test_manifest_schema_hierarchy_and_hashes() -> None:
    manifest_path = BUNDLE_ROOT / "manifest" / "google_sites_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    assert manifest["contract"] == "nuclide-google-sites-bundle/v1"
    assert manifest["source_repo"] == str(SOURCE_REPO)
    assert manifest["source_commit"] == SOURCE_COMMIT
    assert manifest["embed_mode"] == "google-sites"
    assert manifest["base_url"] == BASE_URL
    assert manifest["top_nav_order"] == TOP_NAV_ORDER

    pages = manifest["pages"]
    assert isinstance(pages, list) and len(pages) == 21

    top_level = [p for p in pages if p["parent_page"] is None]
    autonomy_nested = [p for p in pages if p["parent_page"] == "Autonomy Lab"]
    ablation_nested = [p for p in pages if p["parent_page"] == "Ablation + GEM"]
    nested = [p for p in pages if p["parent_page"] is not None]
    assert len(top_level) == 7, f"Expected 7 top-level pages, got {len(top_level)}"
    assert len(autonomy_nested) == 13, f"Expected 13 nested Autonomy Lab pages, got {len(autonomy_nested)}"
    assert len(ablation_nested) == 1, f"Expected 1 nested Ablation + GEM page, got {len(ablation_nested)}"
    assert len(nested) == 14, f"Expected 14 nested subpages, got {len(nested)}"

    for exp, actual in zip(EXPECTED_ROUTES, pages):
        assert actual["index"] == exp.index
        assert actual["slug"] == exp.slug
        assert actual["route_slug"] == exp.route_slug
        assert actual["page_title"] == exp.page_title
        assert actual["custom_url_path"] == exp.custom_url_path
        assert actual["public_url"] == exp.public_url
        assert actual["parent_page"] == exp.parent_page
        assert actual["embed_file"] == exp.embed_file
        assert actual["live_url_embed_fallback"] == exp.live_url_embed_fallback
        assert actual["secret_sauce_clean"] is True
        assert actual["iframe_verified"] is True

        raw = (BUNDLE_ROOT / exp.embed_file).read_bytes()
        assert actual["bytes"] == len(raw), f"{exp.embed_file} byte mismatch"
        assert actual["sha256"] == _sha256_bytes(raw), f"{exp.embed_file} sha256 mismatch"


def test_compiler_determinism(tmp_path: Path) -> None:
    builder = BUNDLE_ROOT / "scripts" / "build_google_sites_bundle.py"
    proc = subprocess.run(
        [
            sys.executable,
            str(builder),
            "--source",
            str(SOURCE_REPO),
            "--out",
            str(tmp_path),
            "--commit",
            SOURCE_COMMIT,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"Builder failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"

    for route in EXPECTED_ROUTES:
        orig = (BUNDLE_ROOT / route.embed_file).read_bytes()
        rebuilt = (tmp_path / route.embed_file).read_bytes()
        assert _sha256_bytes(rebuilt) == _sha256_bytes(orig), f"Non-deterministic embed output: {route.embed_file}"

    orig_manifest = (BUNDLE_ROOT / "manifest" / "google_sites_manifest.json").read_bytes()
    rebuilt_manifest = (tmp_path / "manifest" / "google_sites_manifest.json").read_bytes()
    assert _sha256_bytes(rebuilt_manifest) == _sha256_bytes(orig_manifest), "Non-deterministic manifest output"

    for asset_rel in REQUIRED_ASSETS:
        assert _sha256_bytes((tmp_path / asset_rel).read_bytes()) == _sha256_bytes(
            (BUNDLE_ROOT / asset_rel).read_bytes()
        ), f"Non-deterministic asset output: {asset_rel}"


def test_copy_embed_cli_smoke() -> None:
    script = BUNDLE_ROOT / "scripts" / "copy_embed.py"

    p_html = subprocess.run(
        [sys.executable, str(script), "1", "--stdout"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p_html.returncode == 0, p_html.stderr
    expected_home = (BUNDLE_ROOT / "embeds" / "01_home.html").read_text(encoding="utf-8")
    assert p_html.stdout == expected_home

    p_url = subprocess.run(
        [sys.executable, str(script), "buy", "--url", "--stdout"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p_url.returncode == 0, p_url.stderr
    assert p_url.stdout.strip() == "https://nuclide-research.com/buy/"

    p_ua = subprocess.run(
        [sys.executable, str(script), "18", "--stdout"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p_ua.returncode == 0, p_ua.stderr
    expected_ua = (BUNDLE_ROOT / "embeds" / "18_unified_architecture.html").read_text(encoding="utf-8")
    assert p_ua.stdout == expected_ua

    p_ua_url = subprocess.run(
        [sys.executable, str(script), "unified-architecture", "--url", "--stdout"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p_ua_url.returncode == 0, p_ua_url.stderr
    assert p_ua_url.stdout.strip() == "https://nuclide-research.com/unified-architecture/"

    p_ru = subprocess.run(
        [sys.executable, str(script), "19", "--stdout"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p_ru.returncode == 0, p_ru.stderr
    expected_ru = (BUNDLE_ROOT / "embeds" / "19_research_universe.html").read_text(encoding="utf-8")
    assert p_ru.stdout == expected_ru

    p_ru_url = subprocess.run(
        [sys.executable, str(script), "research-universe", "--url", "--stdout"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p_ru_url.returncode == 0, p_ru_url.stderr
    assert p_ru_url.stdout.strip() == "https://nuclide-research.com/research-universe/"

    p_aza = subprocess.run(
        [sys.executable, str(script), "20", "--stdout"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p_aza.returncode == 0, p_aza.stderr
    expected_aza = (BUNDLE_ROOT / "embeds" / "20_aza_studio_v3.html").read_text(encoding="utf-8")
    assert p_aza.stdout == expected_aza

    p_aza_url = subprocess.run(
        [sys.executable, str(script), "aza-studio-v3", "--url", "--stdout"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p_aza_url.returncode == 0, p_aza_url.stderr
    assert p_aza_url.stdout.strip() == "https://nuclide-research.com/aza-studio-v3/"

    p_v3 = subprocess.run(
        [sys.executable, str(script), "21", "--stdout"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p_v3.returncode == 0, p_v3.stderr
    expected_v3 = (BUNDLE_ROOT / "embeds" / "21_ablation_v3_portal.html").read_text(encoding="utf-8")
    assert p_v3.stdout == expected_v3

    p_v3_url = subprocess.run(
        [sys.executable, str(script), "ablation-v3", "--url", "--stdout"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p_v3_url.returncode == 0, p_v3_url.stderr
    assert p_v3_url.stdout.strip() == "https://nuclide-research.com/ablation-v3/"

    p_bad = subprocess.run(
        [sys.executable, str(script), "999", "--stdout"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p_bad.returncode != 0


# ---------------------------------------------------------------------------
# 2. Static Secret-Sauce IP Lock, Constitutional & Hygiene Checks
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("route", EXPECTED_ROUTES, ids=[r.slug for r in EXPECTED_ROUTES])
def test_embed_secret_sauce_ip_lock_and_hygiene(route: ExpectedRoute) -> None:
    text = (BUNDLE_ROOT / route.embed_file).read_text(encoding="utf-8")

    # Zero U+2014 / &mdash;
    assert "\u2014" not in text, f"{route.embed_file} contains U+2014 em dash"
    assert not re.search(r"&mdash;", text, re.IGNORECASE), f"{route.embed_file} contains &mdash;"

    # Zero standalone CRI or Creative Renaissance Intelligence branding
    assert re.search(r"\bCRI\b", text) is None, f"{route.embed_file} contains standalone 'CRI'"
    assert re.search(r"Creative\s+Renaissance\s+Intelligence", text, re.IGNORECASE) is None, (
        f"{route.embed_file} contains 'Creative Renaissance Intelligence'"
    )

    # Zero personal names
    for label, pat in PERSONAL_NAME_PATTERNS:
        m = pat.search(text)
        assert m is None, f"{route.embed_file} leaked personal name [{label}]: {m.group(0)!r}"

    # Zero third-party AI vendor/model names and zero "google" / "google-sites" anywhere
    vm = VENDOR_RE.search(text)
    assert vm is None, f"{route.embed_file} contains third-party AI vendor/model name: {vm.group(0)!r}"
    mm = META_VENDOR_RE.search(text)
    assert mm is None, f"{route.embed_file} contains third-party company 'Meta'"
    gm = GOOGLE_SUBSTR_RE.search(text)
    assert gm is None, f"{route.embed_file} contains forbidden 'google' substring: {gm.group(0)!r}"

    # Zero secret-sauce formulas / equations / weights / solvers
    for label, pat in SECRET_SAUCE_PATTERNS:
        m = pat.search(text)
        assert m is None, f"{route.embed_file} leaked secret-sauce pattern [{label}]: {m.group(0)!r}"

    # Zero legacy clutter
    for label, pat in LEGACY_PATTERNS:
        m = pat.search(text)
        assert m is None, f"{route.embed_file} contains legacy pattern [{label}]: {m.group(0)!r}"

    # Zero relative ./ or ../ in static HTML src=/href=
    rel_attr = re.search(r"""\b(?:src|href)\s*=\s*["']\s*\.\.?/""", text, re.IGNORECASE)
    assert rel_attr is None, f"{route.embed_file} has relative asset/link attribute: {rel_attr.group(0)!r}"

    # Parse HTML structure cleanly
    parser = _TagCollector()
    parser.feed(text)

    assert not parser.forbidden_media, f"{route.embed_file} has forbidden media tags: {parser.forbidden_media}"
    assert not parser.external_tags, f"{route.embed_file} has external CDN tags: {parser.external_tags}"
    assert not parser.relative_attr_tags, f"{route.embed_file} has relative src/href: {parser.relative_attr_tags}"
    assert parser.has_theme_toggle, f"{route.embed_file} missing #themeToggle"

    # CSP meta must permit inlined style/script and forbid network fetch
    assert parser.csp_metas, f"{route.embed_file} missing CSP meta tag"
    csp = parser.csp_metas[0]
    assert "default-src 'none'" in csp
    assert "connect-src 'none'" in csp
    if route.slug == "21_ablation_v3_portal":
        assert "'unsafe-inline'" not in csp, f"{route.embed_file} must not allow unsafe-inline"
        style_blocks = re.findall(r"<style\b[^>]*>([\s\S]*?)</style>", text, flags=re.IGNORECASE)
        script_blocks = re.findall(r"<script\b[^>]*>([\s\S]*?)</script>", text, flags=re.IGNORECASE)
        assert len(style_blocks) == 1, f"{route.embed_file} expected 1 <style> block, got {len(style_blocks)}"
        assert len(script_blocks) == 1, f"{route.embed_file} expected 1 <script> block, got {len(script_blocks)}"
        style_b64 = base64.b64encode(hashlib.sha256(style_blocks[0].encode("utf-8")).digest()).decode("ascii")
        script_b64 = base64.b64encode(hashlib.sha256(script_blocks[0].encode("utf-8")).digest()).decode("ascii")
        assert f"style-src 'sha256-{style_b64}'" in csp, f"{route.embed_file} style-src SHA-256 mismatch"
        assert f"script-src 'sha256-{script_b64}'" in csp, f"{route.embed_file} script-src SHA-256 mismatch"
    else:
        assert "script-src 'unsafe-inline'" in csp
        assert "style-src 'unsafe-inline'" in csp

    # Cross-page links rewritten cleanly
    for a in parser.anchors:
        href = a.get("href", "").strip()
        if not href or href.startswith("#") or href.startswith("mailto:"):
            continue
        assert href.startswith(f"{BASE_URL}/"), f"{route.embed_file} has non-canonical <a href={href!r}>"
        assert "index.html" not in href.split("?")[0].split("#")[0], (
            f"{route.embed_file} did not strip index.html from {href!r}"
        )
        target = a.get("target", "")
        rel_tokens = set(a.get("rel", "").split())
        if href.endswith("SHA256SUMS.site") or href.endswith("integrity.json"):
            assert target == "_blank", f"{route.embed_file} artifact link {href!r} must use target=_blank"
        else:
            assert target == "_top", f"{route.embed_file} cross-page link {href!r} must use target=_top"
        assert {"noopener", "noreferrer"}.issubset(rel_tokens), (
            f"{route.embed_file} external-target link {href!r} missing noopener noreferrer"
        )

    # All 7 constitutional invariants visible outside closed <details>
    visible = _visible_html_outside_closed_details(text)
    for inv in CONSTITUTIONAL_INVARIANTS:
        assert inv in visible, f"{route.embed_file} missing visible invariant {inv}"

    # Commercial Evaluation -> /buy CTA
    if route.slug in WAVE2_3_SLUGS:
        assert 'class="zs-licensing-band"' in text, f"{route.embed_file} missing .zs-licensing-band"
        assert f"{BASE_URL}/buy?track=autonomy" in text, f"{route.embed_file} missing /buy?track=autonomy CTA"
    elif route.slug in SHOWCASE_SLUGS or route.slug in {
        "01_home",
        "02_zoe",
        "03_slides",
        "05_ablation",
        "07_values",
        "21_ablation_v3_portal",
    }:
        assert f"{BASE_URL}/buy" in text, f"{route.embed_file} missing /buy CTA"


def test_docs_and_paste_deck_hygiene() -> None:
    docs_and_deck_paths = sorted(
        {
            *(BUNDLE_ROOT / rel for rel in (*REQUIRED_DOCS, *REQUIRED_PASTE_DECK)),
            *(p for p in (BUNDLE_ROOT / "docs").rglob("*") if p.is_file()),
            *(p for p in (BUNDLE_ROOT / "paste_deck").rglob("*") if p.is_file()),
        }
    )
    for path_obj in docs_and_deck_paths:
        rel = path_obj.relative_to(BUNDLE_ROOT).as_posix()
        text = path_obj.read_text(encoding="utf-8")
        assert "\u2014" not in text, f"{rel} contains U+2014 em dash"
        assert not re.search(r"&mdash;", text, re.IGNORECASE), f"{rel} contains &mdash;"
        assert re.search(r"\bCRI\b", text) is None, f"{rel} contains standalone 'CRI'"
        assert re.search(r"Creative\s+Renaissance\s+Intelligence", text, re.IGNORECASE) is None, (
            f"{rel} contains 'Creative Renaissance Intelligence'"
        )

        for label, pat in PERSONAL_NAME_PATTERNS:
            m = pat.search(text)
            assert m is None, f"{rel} leaked personal name [{label}]: {m.group(0)!r}"

        for label, pat in SECRET_SAUCE_PATTERNS:
            m = pat.search(text)
            assert m is None, f"{rel} leaked secret-sauce pattern [{label}]: {m.group(0)!r}"

    # Paste deck strict CSP 'self' & zero inline handlers/styles/scripts
    pd_html = (BUNDLE_ROOT / "paste_deck" / "index.html").read_text(encoding="utf-8")
    assert "default-src 'self'" in pd_html
    assert "script-src 'self'" in pd_html
    assert "style-src 'self'" in pd_html
    assert not re.search(r"<style\b", pd_html, re.IGNORECASE)
    assert not re.search(r"\sstyle\s*=", pd_html, re.IGNORECASE)
    assert not re.search(r"\son[a-z]+\s*=", pd_html, re.IGNORECASE)
    assert not re.search(
        r"""<(?:script|link|img)\b[^>]*\b(?:src|href)\s*=\s*["']https?://""",
        pd_html,
        re.IGNORECASE,
    )


# ---------------------------------------------------------------------------
# 3. Playwright Sandboxed Iframe QA (All 21 Embeds x 2 Viewports = 42 checks)
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def sandbox_host_server():
    embed_cache = {
        route.slug: (BUNDLE_ROOT / route.embed_file).read_text(encoding="utf-8")
        for route in EXPECTED_ROUTES
    }

    class _Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return
            if parsed.path.startswith("/host/"):
                slug = parsed.path[len("/host/") :]
                if slug in embed_cache:
                    escaped = html.escape(embed_cache[slug], quote=True)
                    body = (
                        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
                        "<link rel='icon' href='data:,'>"
                        "<title>Sandbox Host</title>"
                        "<style>html,body{margin:0;padding:0;width:100%;height:100%;}"
                        "iframe{width:100%;height:100vh;border:0;display:block;}</style>"
                        "</head><body>"
                        f"<iframe id='gsFrame' sandbox='allow-scripts allow-forms allow-popups' srcdoc=\"{escaped}\"></iframe>"
                        "</body></html>"
                    ).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
            self.send_response(404)
            self.end_headers()

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture(scope="module")
def chrome_browser():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=CHROME_ARGS,
        )
        try:
            yield browser
        finally:
            browser.close()


@pytest.mark.parametrize(
    "viewport_name,width,height",
    [("desktop", 1440, 900), ("mobile", 390, 844)],
)
@pytest.mark.parametrize("route", EXPECTED_ROUTES, ids=[r.slug for r in EXPECTED_ROUTES])
def test_sandboxed_iframe_runtime(
    sandbox_host_server: str,
    chrome_browser: Browser,
    route: ExpectedRoute,
    viewport_name: str,
    width: int,
    height: int,
) -> None:
    host_url = f"{sandbox_host_server}/host/{route.slug}"
    context = chrome_browser.new_context(viewport={"width": width, "height": height})
    page = context.new_page()

    page_errors: list[str] = []
    console_errors: list[str] = []
    http_errors: list[str] = []
    failed_requests: list[str] = []
    external_requests: list[str] = []

    page.on("pageerror", lambda err: page_errors.append(str(err)))
    page.on(
        "console",
        lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
    )
    page.on(
        "response",
        lambda resp: http_errors.append(f"{resp.status} {resp.url}") if resp.status >= 400 else None,
    )
    page.on(
        "requestfailed",
        lambda req: failed_requests.append(f"{req.url}: {req.failure}"),
    )

    def _on_request(req: Any) -> None:
        u = req.url
        if u.startswith(("about:", "data:", "blob:")):
            return
        if not u.startswith(sandbox_host_server):
            external_requests.append(u)

    page.on("request", _on_request)

    try:
        page.goto(host_url, wait_until="load", timeout=30000)
        page.wait_for_timeout(150)

        frame_handle = page.locator("#gsFrame").element_handle()
        assert frame_handle is not None, "Missing #gsFrame"
        frame = frame_handle.content_frame()
        assert frame is not None, "Unable to attach to sandboxed iframe content_frame"

        diag = frame.evaluate(
            """() => {
                const text = document.body ? document.body.innerText.trim() : "";
                const docOverflow = document.documentElement.scrollWidth > window.innerWidth;
                const bodyOverflow = document.body ? (document.body.scrollWidth > window.innerWidth) : false;

                const brokenImgs = [];
                for (const img of document.querySelectorAll("img")) {
                    const cs = getComputedStyle(img);
                    if (cs.display === "none" || cs.visibility === "hidden") continue;
                    if (!img.complete || img.naturalWidth <= 0) {
                        brokenImgs.push(img.getAttribute("src") || "<no-src>");
                    }
                }

                const relAttrs = [];
                for (const el of document.querySelectorAll("[src], [href]")) {
                    for (const attr of ["src", "href"]) {
                        const val = el.getAttribute(attr);
                        if (val && (val.startsWith("./") || val.startsWith("../"))) {
                            relAttrs.push(attr + "=" + val);
                        }
                    }
                }

                const splitBar = document.getElementById("nuclideSplitBar");
                const splitBarDisplay = splitBar ? getComputedStyle(splitBar).display : "absent";

                return {
                    textLen: text.length,
                    bodyText: text,
                    docScrollWidth: document.documentElement.scrollWidth,
                    bodyScrollWidth: document.body ? document.body.scrollWidth : 0,
                    innerWidth: window.innerWidth,
                    docOverflow,
                    bodyOverflow,
                    brokenImgs,
                    relAttrs,
                    splitBarDisplay,
                    initialTheme: document.body ? document.body.getAttribute("data-theme") : null,
                };
            }"""
        )

        assert not page_errors, f"[{route.slug} {viewport_name}] pageerror: {page_errors}"
        assert not console_errors, f"[{route.slug} {viewport_name}] console.error: {console_errors}"
        assert not http_errors, f"[{route.slug} {viewport_name}] HTTP >=400: {http_errors}"
        assert not failed_requests, f"[{route.slug} {viewport_name}] requestfailed: {failed_requests}"
        assert not external_requests, f"[{route.slug} {viewport_name}] external requests: {external_requests}"

        assert diag["textLen"] > 100, f"[{route.slug} {viewport_name}] rendered text too short ({diag['textLen']})"
        assert not diag["docOverflow"], (
            f"[{route.slug} {viewport_name}] documentElement overflow: "
            f"{diag['docScrollWidth']} > {diag['innerWidth']}"
        )
        assert not diag["bodyOverflow"], (
            f"[{route.slug} {viewport_name}] body overflow: "
            f"{diag['bodyScrollWidth']} > {diag['innerWidth']}"
        )
        assert not diag["brokenImgs"], f"[{route.slug} {viewport_name}] broken images: {diag['brokenImgs']}"
        assert not diag["relAttrs"], f"[{route.slug} {viewport_name}] relative DOM attrs: {diag['relAttrs']}"
        assert diag["splitBarDisplay"] in ("none", "absent"), (
            f"[{route.slug} {viewport_name}] #nuclideSplitBar still visible: {diag['splitBarDisplay']}"
        )

        for inv in CONSTITUTIONAL_INVARIANTS:
            assert inv in diag["bodyText"], f"[{route.slug} {viewport_name}] missing visible {inv} in rendered DOM"

        if viewport_name == "desktop":
            toggle = frame.locator("#themeToggle")
            toggle.scroll_into_view_if_needed()
            initial_theme = diag["initialTheme"] or "nocturnal"
            expected_next = "vellum" if initial_theme == "nocturnal" else "nocturnal"
            toggle.click()
            after_first = frame.evaluate("document.body.getAttribute('data-theme')")
            assert after_first == expected_next, (
                f"[{route.slug}] #themeToggle did not switch theme from {initial_theme} to {expected_next} (got {after_first})"
            )
            toggle.click()
            after_second = frame.evaluate("document.body.getAttribute('data-theme')")
            assert after_second == initial_theme, (
                f"[{route.slug}] #themeToggle did not switch back to {initial_theme} (got {after_second})"
            )
    finally:
        context.close()


# ---------------------------------------------------------------------------
# 4. Paste Deck Live Integration Check
# ---------------------------------------------------------------------------


def test_paste_deck_live_integration(chrome_browser: Browser) -> None:
    server_script = BUNDLE_ROOT / "scripts" / "serve_paste_deck.py"
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    proc = subprocess.Popen(
        [sys.executable, str(server_script), "--port", "0"],
        cwd=str(BUNDLE_ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env=env,
    )

    base_url = ""
    try:
        assert proc.stdout is not None
        for _ in range(50):
            line = proc.stdout.readline()
            if not line:
                break
            m = re.search(r"http://127\.0\.0\.1:(\d+)", line)
            if m:
                base_url = f"http://127.0.0.1:{m.group(1)}"
                break
        assert base_url, "serve_paste_deck.py did not report listening 127.0.0.1:<port> URL"

        context = chrome_browser.new_context(
            viewport={"width": 1440, "height": 900},
            permissions=["clipboard-read", "clipboard-write"],
        )
        page = context.new_page()

        page_errors: list[str] = []
        console_errors: list[str] = []
        http_errors: list[str] = []
        failed_requests: list[str] = []
        external_requests: list[str] = []

        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on(
            "console",
            lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
        )
        page.on(
            "response",
            lambda resp: http_errors.append(f"{resp.status} {resp.url}") if resp.status >= 400 else None,
        )
        page.on(
            "requestfailed",
            lambda req: failed_requests.append(f"{req.url}: {req.failure}"),
        )

        def _on_req(req: Any) -> None:
            u = req.url
            if u.startswith(("about:", "data:", "blob:")):
                return
            if not u.startswith(base_url):
                external_requests.append(u)

        page.on("request", _on_req)

        try:
            page.goto(f"{base_url}/paste_deck/index.html", wait_until="load", timeout=20000)
            page.locator("#previewFrame").wait_for(state="visible", timeout=10000)
            page.wait_for_timeout(200)

            body_text = page.locator("body").inner_text()
            assert "21-Page" in body_text, "Paste Deck missing 21-Page header/counter"
            assert "/ 21" in body_text, "Paste Deck missing '/ 21' counter"
            assert "7 Top + 14 Subpages" in body_text, "Paste Deck missing '7 Top + 14 Subpages' breakdown"
            assert "Ablation + GEM Subpage" in body_text, "Paste Deck missing 'Ablation + GEM Subpage' badge"
            for route in EXPECTED_ROUTES:
                assert route.page_title in body_text, f"Paste Deck missing route title: {route.page_title}"

            sandbox_attr = page.locator("#previewFrame").get_attribute("sandbox") or ""
            for tok in ("allow-scripts", "allow-forms", "allow-popups"):
                assert tok in sandbox_attr, f"#previewFrame missing sandbox token {tok}"

            # Select 01_home and verify previewFrame renders
            home_btn = page.get_by_role("button", name=re.compile(r"\bHome\b", re.IGNORECASE)).first
            home_btn.click()
            page.wait_for_timeout(250)
            assert "01_home.html" in (page.locator("#previewFrame").get_attribute("src") or "")

            # Select 06_buy and verify previewFrame loads ../embeds/06_buy.html cleanly
            buy_btn = page.get_by_role("button", name=re.compile(r"Buy\s*&\s*Download", re.IGNORECASE)).first
            buy_btn.click()
            page.wait_for_timeout(250)
            buy_src = page.locator("#previewFrame").get_attribute("src") or ""
            assert "06_buy.html" in buy_src, f"Expected #previewFrame src for 06_buy.html, got {buy_src!r}"

            preview_handle = page.locator("#previewFrame").element_handle()
            assert preview_handle is not None
            preview_frame = preview_handle.content_frame()
            assert preview_frame is not None
            preview_len = preview_frame.evaluate("document.body ? document.body.innerText.trim().length : 0")
            assert preview_len > 100, f"#previewFrame rendered insufficient text ({preview_len})"

            # Test 1-click Copy buttons
            copy_html_btn = page.get_by_role("button", name=re.compile(r"Copy\s+Embed\s+HTML", re.IGNORECASE))
            copy_html_btn.click()
            page.wait_for_timeout(200)
            copied_html = page.evaluate("navigator.clipboard.readText()")
            expected_buy_html = (BUNDLE_ROOT / "embeds" / "06_buy.html").read_text(encoding="utf-8")
            assert copied_html == expected_buy_html, "Copy Embed HTML did not copy exact 06_buy.html contents"

            copy_url_btn = page.get_by_role(
                "button", name=re.compile(r"Copy\s+Live\s+Full-Page\s+Embed\s+URL", re.IGNORECASE)
            )
            copy_url_btn.click()
            page.wait_for_timeout(150)
            copied_url = page.evaluate("navigator.clipboard.readText()")
            assert copied_url.strip() == "https://nuclide-research.com/buy/", (
                f"Copy Live URL copied unexpected value: {copied_url!r}"
            )

            assert not page_errors, f"Paste Deck pageerror: {page_errors}"
            assert not console_errors, f"Paste Deck console.error: {console_errors}"
            assert not http_errors, f"Paste Deck HTTP >=400: {http_errors}"
            assert not failed_requests, f"Paste Deck requestfailed: {failed_requests}"
            assert not external_requests, f"Paste Deck external requests: {external_requests}"
        finally:
            context.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)


# ---------------------------------------------------------------------------
# 5. Read-Only Source Isolation Verification
# ---------------------------------------------------------------------------


def test_source_repo_read_only_isolation() -> None:
    status = subprocess.run(
        ["git", "-C", str(SOURCE_REPO), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert status.stdout.strip() == "", f"Source repo modified:\n{status.stdout}"

    rev = subprocess.run(
        ["git", "-C", str(SOURCE_REPO), "rev-parse", "main"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert rev.stdout.strip() == SOURCE_COMMIT
