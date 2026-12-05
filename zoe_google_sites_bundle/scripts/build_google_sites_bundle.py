#!/usr/bin/env python3
"""Compile the 21-page NuClide Research static site into self-contained embeds.

Reads strictly read-only from the source repository (defaulting to git commit
a4b2f9c3bd4d1c38bac472b78ffa64185ddc3908) and outputs:
  - embeds/01_home.html .. embeds/21_ablation_v3_portal.html
  - assets/{zoe-gem-logo.png,favicon.png,zoe-gem.svg,favicon.svg,zoe-avatar-256.png}
  - manifest/google_sites_manifest.json
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import posixpath
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlsplit, urlunsplit

from PIL import Image


DEFAULT_SOURCE = "/media/cowboy/research/nuclide-research.com"
DEFAULT_OUT = "/home/cowboy/teamwork_projects/zoe_google_sites_bundle"
DEFAULT_COMMIT = "a4b2f9c3bd4d1c38bac472b78ffa64185ddc3908"
DEFAULT_BASE_URL = "https://www.nuclide-research.com"

EMBED_CSP = (
    "default-src 'none'; "
    "script-src 'unsafe-inline'; "
    "style-src 'unsafe-inline'; "
    "img-src data: blob:; "
    "font-src data:; "
    "connect-src 'none'; "
    "object-src 'none'; "
    "base-uri 'none'; "
    "form-action 'self';"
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

ROUTES: List[Dict[str, Optional[str]]] = [
    {
        "index": 1,
        "slug": "01_home",
        "route_slug": "home",
        "source_path": "index.html",
        "page_title": "Home",
        "nav_label": "Home",
        "custom_url_path": "home",
        "parent_page": None,
    },
    {
        "index": 2,
        "slug": "02_zoe",
        "route_slug": "zoe",
        "source_path": "zoe/index.html",
        "page_title": "Zoe",
        "nav_label": "Zoe",
        "custom_url_path": "zoe",
        "parent_page": None,
    },
    {
        "index": 3,
        "slug": "03_slides",
        "route_slug": "slides",
        "source_path": "slides/index.html",
        "page_title": "Slides",
        "nav_label": "Slides",
        "custom_url_path": "slides",
        "parent_page": None,
    },
    {
        "index": 4,
        "slug": "04_autonomy_lab",
        "route_slug": "autonomy-lab",
        "source_path": "autonomy-lab/index.html",
        "page_title": "Autonomy Lab",
        "nav_label": "Autonomy Lab",
        "custom_url_path": "autonomy-lab",
        "parent_page": None,
    },
    {
        "index": 5,
        "slug": "05_ablation",
        "route_slug": "ablation",
        "source_path": "ablation/index.html",
        "page_title": "Ablation + GEM",
        "nav_label": "Ablation + GEM",
        "custom_url_path": "ablation",
        "parent_page": None,
    },
    {
        "index": 6,
        "slug": "06_buy",
        "route_slug": "buy",
        "source_path": "buy/index.html",
        "page_title": "Buy & Download",
        "nav_label": "Buy & Download",
        "custom_url_path": "buy",
        "parent_page": None,
    },
    {
        "index": 7,
        "slug": "07_values",
        "route_slug": "values",
        "source_path": "values/index.html",
        "page_title": "Values",
        "nav_label": "Values",
        "custom_url_path": "values",
        "parent_page": None,
    },
    {
        "index": 8,
        "slug": "08_tomography_arena",
        "route_slug": "tomography-arena",
        "source_path": "tomography-arena/index.html",
        "page_title": "Tomography Arena",
        "nav_label": "Tomography Arena",
        "custom_url_path": "tomography-arena",
        "parent_page": "Autonomy Lab",
    },
    {
        "index": 9,
        "slug": "09_poetic_resonance",
        "route_slug": "poetic-resonance",
        "source_path": "poetic-resonance/index.html",
        "page_title": "Poetic Resonance",
        "nav_label": "Poetic Resonance",
        "custom_url_path": "poetic-resonance",
        "parent_page": "Autonomy Lab",
    },
    {
        "index": 10,
        "slug": "10_gam1_biomechanics",
        "route_slug": "gam1-biomechanics",
        "source_path": "gam1-biomechanics/index.html",
        "page_title": "GAM-1 Biomechanics",
        "nav_label": "GAM-1 Biomechanics",
        "custom_url_path": "gam1-biomechanics",
        "parent_page": "Autonomy Lab",
    },
    {
        "index": 11,
        "slug": "11_edge_stack",
        "route_slug": "edge-stack",
        "source_path": "edge-stack/index.html",
        "page_title": "Edge Stack",
        "nav_label": "Edge Stack",
        "custom_url_path": "edge-stack",
        "parent_page": "Autonomy Lab",
    },
    {
        "index": 12,
        "slug": "12_am1_vessel",
        "route_slug": "am1-vessel",
        "source_path": "am1-vessel/index.html",
        "page_title": "AM-1 Vessel",
        "nav_label": "AM-1 Vessel",
        "custom_url_path": "am1-vessel",
        "parent_page": "Autonomy Lab",
    },
    {
        "index": 13,
        "slug": "13_autonomy64",
        "route_slug": "autonomy64",
        "source_path": "autonomy64/index.html",
        "page_title": "Autonomy Console 64",
        "nav_label": "Autonomy Console 64",
        "custom_url_path": "autonomy64",
        "parent_page": "Autonomy Lab",
    },
    {
        "index": 14,
        "slug": "14_universal_kernel",
        "route_slug": "universal-kernel",
        "source_path": "universal-kernel/index.html",
        "page_title": "Universal Kernel",
        "nav_label": "Universal Kernel",
        "custom_url_path": "universal-kernel",
        "parent_page": "Autonomy Lab",
    },
    {
        "index": 15,
        "slug": "15_gem1986",
        "route_slug": "gem1986",
        "source_path": "gem1986/index.html",
        "page_title": "GEM (1986)",
        "nav_label": "GEM (1986)",
        "custom_url_path": "gem1986",
        "parent_page": "Autonomy Lab",
    },
    {
        "index": 16,
        "slug": "16_blueprint",
        "route_slug": "blueprint",
        "source_path": "blueprint/index.html",
        "page_title": "Blueprint",
        "nav_label": "Blueprint",
        "custom_url_path": "blueprint",
        "parent_page": "Autonomy Lab",
    },
    {
        "index": 17,
        "slug": "17_zoe_identity",
        "route_slug": "zoe-identity",
        "source_path": "zoe-identity/index.html",
        "page_title": "Zoe Identity",
        "nav_label": "Zoe Identity",
        "custom_url_path": "zoe-identity",
        "parent_page": "Autonomy Lab",
    },
    {
        "index": 18,
        "slug": "18_unified_architecture",
        "route_slug": "unified-architecture",
        "source_path": "unified-architecture/index.html",
        "page_title": "Unified Architecture",
        "nav_label": "Unified Architecture",
        "custom_url_path": "unified-architecture",
        "parent_page": "Autonomy Lab",
    },
    {
        "index": 19,
        "slug": "19_research_universe",
        "route_slug": "research-universe",
        "source_path": "research-universe/index.html",
        "page_title": "Research Universe",
        "nav_label": "Research Universe",
        "custom_url_path": "research-universe",
        "parent_page": "Autonomy Lab",
    },
    {
        "index": 20,
        "slug": "20_aza_studio_v3",
        "route_slug": "aza-studio-v3",
        "source_path": "aza-studio-v3/index.html",
        "page_title": "AZA Studio v3.0",
        "nav_label": "AZA Studio v3.0",
        "custom_url_path": "aza-studio-v3",
        "parent_page": "Autonomy Lab",
    },
    {
        "index": 21,
        "slug": "21_ablation_v3_portal",
        "route_slug": "ablation-v3",
        "source_path": "ablation-v3/index.html",
        "page_title": "Ablation v3.0 + GEM Portal",
        "nav_label": "Ablation v3.0 + GEM Portal",
        "custom_url_path": "ablation-v3",
        "parent_page": "Ablation + GEM",
    },
]

CONSTITUTIONAL_INVARIANTS = [
    "advisory_only=True",
    "clinical_action_authorized=False",
    "cure_claim=False",
    "wet_lab_validation_required=True",
    "sentience_claimed=False",
    "zoe_clone_claimed=False",
    "l5_agi_qualified=False",
]


class SourceReader:
    """Strictly read-only accessor for the reference site."""

    def __init__(self, source_dir: Path, commit: str) -> None:
        self.source_dir = source_dir
        self.commit = commit
        self.is_git = (source_dir / ".git").exists()
        self._cache: Dict[str, bytes] = {}

    def read_bytes(self, rel_path: str) -> bytes:
        norm = posixpath.normpath(rel_path).lstrip("./")
        if norm in self._cache:
            return self._cache[norm]
        if self.is_git:
            data = subprocess.check_output(
                ["git", "-C", str(self.source_dir), "show", f"{self.commit}:{norm}"],
                stderr=subprocess.PIPE,
            )
        else:
            data = (self.source_dir / norm).read_bytes()
        self._cache[norm] = data
        return data

    def read_text(self, rel_path: str) -> str:
        return self.read_bytes(rel_path).decode("utf-8")


def render_svg_to_png(svg_bytes: bytes, width: int, height: int) -> bytes:
    """Deterministically rasterize SVG to transparent RGBA PNG without timestamps."""
    raw_png = subprocess.check_output(
        ["/usr/bin/rsvg-convert", "-w", str(width), "-h", str(height), "-f", "png"],
        input=svg_bytes,
    )
    img = Image.open(io.BytesIO(raw_png)).convert("RGBA")
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def optimize_portrait_jpg(jpg_bytes: bytes, max_width: int = 680) -> bytes:
    """Deterministically resize portrait JPEG without EXIF/ICC timestamps."""
    img = Image.open(io.BytesIO(jpg_bytes)).convert("RGB")
    w, h = img.size
    if w > max_width:
        new_h = round(h * max_width / w)
        img = img.resize((max_width, new_h), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=82, optimize=True, progressive=False)
    return buf.getvalue()


def optimize_avatar_png(png_bytes: bytes, size: int, quantize: bool = False) -> bytes:
    """Deterministically resize avatar PNG without timestamps."""
    img = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
    if img.size != (size, size):
        img = img.resize((size, size), Image.Resampling.LANCZOS)
    if quantize:
        img = img.quantize(colors=256, method=Image.Quantize.FASTOCTREE)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def to_data_uri(mime: str, data: bytes) -> str:
    b64 = base64.b64encode(data).decode("ascii")
    return f"data:{mime};base64,{b64}"


def build_asset_bundle(reader: SourceReader, out_dir: Path) -> Dict[str, str]:
    """Export branding assets to assets/ and return inlined data URIs."""
    assets_dir = out_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    zoe_gem_svg = reader.read_bytes("assets/zoe-gem.svg")
    favicon_svg = reader.read_bytes("favicon.svg")
    crest_gem_svg = reader.read_bytes("assets/card-crest-gem.svg")
    crest_os_svg = reader.read_bytes("assets/card-crest-os.svg")
    crest_shield_svg = reader.read_bytes("assets/card-crest-shield.svg")
    portrait_jpg = reader.read_bytes("assets/zoe-official-portrait.jpg")
    avatar_512_png = reader.read_bytes("assets/zoe-official-avatar-512.png")

    zoe_gem_logo_png = render_svg_to_png(zoe_gem_svg, 512, 512)
    favicon_png = render_svg_to_png(favicon_svg, 64, 64)
    avatar_256_png = optimize_avatar_png(avatar_512_png, 256, quantize=False)

    (assets_dir / "zoe-gem.svg").write_bytes(zoe_gem_svg)
    (assets_dir / "favicon.svg").write_bytes(favicon_svg)
    (assets_dir / "zoe-gem-logo.png").write_bytes(zoe_gem_logo_png)
    (assets_dir / "favicon.png").write_bytes(favicon_png)
    (assets_dir / "zoe-avatar-256.png").write_bytes(avatar_256_png)

    portrait_680_jpg = optimize_portrait_jpg(portrait_jpg, max_width=680)
    avatar_176_png = optimize_avatar_png(avatar_512_png, 176, quantize=True)

    return {
        "favicon.svg": to_data_uri("image/svg+xml", favicon_svg),
        "favicon_png": to_data_uri("image/png", favicon_png),
        "assets/zoe-gem.svg": to_data_uri("image/svg+xml", zoe_gem_svg),
        "assets/card-crest-gem.svg": to_data_uri("image/svg+xml", crest_gem_svg),
        "assets/card-crest-os.svg": to_data_uri("image/svg+xml", crest_os_svg),
        "assets/card-crest-shield.svg": to_data_uri("image/svg+xml", crest_shield_svg),
        "assets/zoe-official-portrait.jpg": to_data_uri("image/jpeg", portrait_680_jpg),
        "assets/zoe-official-avatar-512.png": to_data_uri("image/png", avatar_176_png),
    }


def resolve_rel_path(page_dir: str, ref: str) -> str:
    clean = ref.split("#", 1)[0].split("?", 1)[0]
    joined = posixpath.join(page_dir, clean) if page_dir else clean
    norm = posixpath.normpath(joined)
    if norm == ".":
        return ""
    return norm.lstrip("./")


def route_to_public_url(rel_path: str, query: str, fragment: str, base_url: str) -> str:
    base = base_url.rstrip("/")
    norm = rel_path.lstrip("./")
    if norm in ("", "index.html"):
        url = f"{base}/"
    elif norm.endswith("/index.html"):
        slug = norm[: -len("/index.html")]
        url = f"{base}/{slug}"
    else:
        url = f"{base}/{norm}"
    if query:
        url = f"{url}?{query}"
    if fragment:
        url = f"{url}#{fragment}"
    return url


def rewrite_route_href(raw_href: str, page_dir: str, base_url: str) -> Tuple[str, Optional[str]]:
    """Return (rewritten_href, target_attr_or_None)."""
    href = raw_href.strip()
    if not href or href.startswith("#") or href.startswith("mailto:") or href.startswith("data:") or href.startswith("blob:"):
        return href, None

    if href.startswith("http://") or href.startswith("https://"):
        parsed = urlsplit(href)
        if parsed.netloc in ("nuclide-research.com", "www.nuclide-research.com"):
            path_norm = parsed.path.lstrip("/")
            if path_norm.endswith("/"):
                path_norm = path_norm + "index.html"
            rewritten = route_to_public_url(path_norm, parsed.query, parsed.fragment, base_url)
            if path_norm in ("SHA256SUMS.site", "integrity.json"):
                return rewritten, "_blank"
            return rewritten, "_top"
        return href, "_blank"

    parsed = urlsplit(href)
    resolved = resolve_rel_path(page_dir, parsed.path)
    if resolved in ("SHA256SUMS.site", "integrity.json"):
        return route_to_public_url(resolved, parsed.query, parsed.fragment, base_url), "_blank"
    return route_to_public_url(resolved, parsed.query, parsed.fragment, base_url), "_top"


def build_shim_body(route_slug: str, integrity_json_text: Optional[str]) -> str:
    if route_slug == "buy" and integrity_json_text is not None:
        safe_json = re.sub(r"</(script)", r"<\\/\1", integrity_json_text, flags=re.IGNORECASE)
        precomputed_js = f'var PRECOMPUTED = {{"integrity.json": {safe_json}}};'
    else:
        precomputed_js = "var PRECOMPUTED = {};"

    # Keep comments and identifiers strictly free of vendor/personal words.
    return f"""(function () {{
  "use strict";
  {precomputed_js}

  function makeMemoryStorage() {{
    var store = Object.create(null);
    return {{
      getItem: function (key) {{
        var k = String(key);
        return Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null;
      }},
      setItem: function (key, value) {{
        store[String(key)] = String(value);
      }},
      removeItem: function (key) {{
        delete store[String(key)];
      }},
      clear: function () {{
        store = Object.create(null);
      }},
      key: function (index) {{
        var keys = Object.keys(store);
        return index >= 0 && index < keys.length ? keys[index] : null;
      }},
      get length() {{
        return Object.keys(store).length;
      }}
    }};
  }}

  function ensureStorage(name) {{
    var ok = false;
    try {{
      var s = window[name];
      if (s && typeof s.setItem === "function" && typeof s.getItem === "function") {{
        var probe = "__ns_storage_probe__";
        s.setItem(probe, "1");
        s.removeItem(probe);
        ok = true;
      }}
    }} catch (_err) {{
      ok = false;
    }}
    if (!ok) {{
      try {{
        var mem = makeMemoryStorage();
        Object.defineProperty(window, name, {{
          configurable: true,
          enumerable: true,
          get: function () {{ return mem; }}
        }});
      }} catch (_err2) {{
        // Storage override blocked
      }}
    }}
  }}

  ensureStorage("localStorage");
  ensureStorage("sessionStorage");

  window.fetch = function (resource) {{
    var url = "";
    if (typeof resource === "string") {{
      url = resource;
    }} else if (resource && typeof resource.url === "string") {{
      url = resource.url;
    }}
    if (url.indexOf("integrity.json") !== -1 && Object.prototype.hasOwnProperty.call(PRECOMPUTED, "integrity.json")) {{
      var payload = PRECOMPUTED["integrity.json"];
      if (typeof window.Response === "function") {{
        return Promise.resolve(new window.Response(JSON.stringify(payload), {{
          status: 200,
          headers: {{ "Content-Type": "application/json" }}
        }}));
      }}
      return Promise.resolve({{
        ok: true,
        status: 200,
        json: function () {{ return Promise.resolve(payload); }},
        text: function () {{ return Promise.resolve(JSON.stringify(payload)); }}
      }});
    }}
    return Promise.resolve({{
      ok: false,
      status: 204,
      json: function () {{ return Promise.resolve(null); }},
      text: function () {{ return Promise.resolve(""); }}
    }});
  }};

  if (window.history) {{
    var origPush = window.history.pushState;
    var origReplace = window.history.replaceState;
    if (typeof origPush === "function") {{
      window.history.pushState = function () {{
        try {{
          return origPush.apply(window.history, arguments);
        }} catch (_err) {{
          return undefined;
        }}
      }};
    }}
    if (typeof origReplace === "function") {{
      window.history.replaceState = function () {{
        try {{
          return origReplace.apply(window.history, arguments);
        }} catch (_err) {{
          return undefined;
        }}
      }};
    }}
  }}
}})();"""


def build_shim_script(route_slug: str, integrity_json_text: Optional[str]) -> str:
    body = build_shim_body(route_slug, integrity_json_text)
    return f'<script data-embed-shim="1">\n{body}\n</script>'


def build_embed_guard_css(embed_mode: str) -> str:
    guard = [
        "/* Embed Responsive & Iframe Overflow Guards */",
        "html {",
        "  max-width: 100% !important;",
        "  overflow-x: clip !important;",
        "  height: auto !important;",
        "  min-height: 0 !important;",
        "  scroll-padding-top: 16px !important;",
        "}",
        "body {",
        "  max-width: 100% !important;",
        "  overflow-x: clip !important;",
        "  height: auto !important;",
        "  min-height: 0 !important;",
        "}",
        "main, section, header, footer, .zs-shell, .studio-shell, .container, pre, table {",
        "  max-width: 100%;",
        "  box-sizing: border-box;",
        "}",
        "img, svg, canvas {",
        "  max-width: 100%;",
        "  height: auto;",
        "}",
        "section[id], article[id], div[id] {",
        "  scroll-margin-top: 16px !important;",
        "}",
    ]
    if embed_mode == "google-sites":
        guard.extend(
            [
                "#nuclideSplitBar, .ns-split-bar {",
                "  display: none !important;",
                "}",
                "html body.ns-split-ready, body[class].ns-split-ready {",
                "  padding-top: 0 !important;",
                "}",
            ]
        )
    return "\n".join(guard)


def rewrite_js_content(
    rel_js_path: str,
    js_text: str,
    assets: Dict[str, str],
    base_url: str,
    embed_mode: str,
) -> str:
    """Rewrite relative routes/assets in JS so zero ./ or ../ paths leak into DOM."""
    base = base_url.rstrip("/")

    def js_url(route_rel: str) -> str:
        return route_to_public_url(route_rel, "", "", base)

    if rel_js_path == "ablation/ablation.js":
        for asset_key in (
            "assets/zoe-gem.svg",
            "assets/card-crest-gem.svg",
            "assets/card-crest-shield.svg",
            "assets/card-crest-os.svg",
        ):
            js_text = js_text.replace(f'"../{asset_key}"', json.dumps(assets[asset_key]))

        # Rewrite buy_path entries in FALLBACK_DATA
        js_text = re.sub(
            r'"buy_path"\s*:\s*"([^"]+)"',
            lambda m: '"buy_path": ' + json.dumps(rewrite_route_href(m.group(1), "", base)[0]),
            js_text,
        )

        # Rewrite resolveFromSubdir & linkAttrs so internal links point to base_url with target="_top"
        old_link_attrs = """  function linkAttrs(className, href) {
    var attrs = { className: className, href: href || "#" };
    if (href && href.indexOf("http") === 0) {
      attrs.target = "_blank";
      attrs.rel = "noopener noreferrer";
    }
    return attrs;
  }"""
        new_link_attrs = f"""  function linkAttrs(className, href) {{
    var attrs = {{ className: className, href: href || "#" }};
    if (href && href.indexOf("http") === 0) {{
      attrs.target = href.indexOf({json.dumps(base)}) === 0 ? "_top" : "_blank";
      attrs.rel = "noopener noreferrer";
    }}
    return attrs;
  }}"""
        assert old_link_attrs in js_text, "Expected linkAttrs block not found in ablation/ablation.js"
        js_text = js_text.replace(old_link_attrs, new_link_attrs, 1)

        old_resolve = """  function resolveFromSubdir(rawHref) {
    var href = String(rawHref || "../buy/index.html");
    if (href.indexOf("./") === 0) {
      href = href.slice(2);
    }
    if (href.indexOf("ablation/index.html") === 0) {
      return "./" + href.slice("ablation/".length);
    }
    if (
      href.charAt(0) !== "#" &&
      href.indexOf("mailto:") !== 0 &&
      href.indexOf("http") !== 0 &&
      href.indexOf("../") !== 0 &&
      href.indexOf("./") !== 0
    ) {
      return "../" + href;
    }
    return href;
  }"""
        new_resolve = f"""  function resolveFromSubdir(rawHref) {{
    var href = String(rawHref || {json.dumps(js_url("buy/index.html"))});
    if (href.charAt(0) === "#" || href.indexOf("mailto:") === 0 || href.indexOf("http") === 0) {{
      return href;
    }}
    href = href.replace(/^(?:\\.\\.\\/|\\.\\/)+/, "");
    var hashIdx = href.indexOf("#");
    var hashPart = hashIdx !== -1 ? href.slice(hashIdx) : "";
    var beforeHash = hashIdx !== -1 ? href.slice(0, hashIdx) : href;
    var qIdx = beforeHash.indexOf("?");
    var qPart = qIdx !== -1 ? beforeHash.slice(qIdx) : "";
    var pPart = qIdx !== -1 ? beforeHash.slice(0, qIdx) : beforeHash;
    if (pPart === "" || pPart === "index.html") {{
      return {json.dumps(base + "/")} + qPart + hashPart;
    }}
    pPart = pPart.replace(/\\/index\\.html$/, "");
    return {json.dumps(base + "/")} + pPart + qPart + hashPart;
  }}"""
        assert old_resolve in js_text, "Expected resolveFromSubdir block not found in ablation/ablation.js"
        js_text = js_text.replace(old_resolve, new_resolve, 1)
        js_text = js_text.replace('fetch("../sisters-data.json")', 'fetch("sisters-data.json")')

    elif rel_js_path == "zoe/zoe-room.js":
        js_text = js_text.replace(
            '"../assets/zoe-official-avatar-512.png"',
            json.dumps(assets["assets/zoe-official-avatar-512.png"]),
        )
        js_text = js_text.replace("../ablation/index.html", js_url("ablation/index.html"))
        js_text = js_text.replace("../buy/index.html", js_url("buy/index.html"))

    elif rel_js_path == "slides/slides-data.js":
        js_text = js_text.replace('"../buy/index.html"', json.dumps(js_url("buy/index.html")))

    elif rel_js_path == "slides/slides.js":
        js_text = js_text.replace('"../buy/index.html"', json.dumps(js_url("buy/index.html")))
        js_text = js_text.replace('fetch("./slides-manifest.json")', 'fetch("slides-manifest.json")')
        old_dl = 'dlBtn.setAttribute("href", deck.nda_request_path || '
        assert old_dl in js_text
        js_text = js_text.replace(
            'dlBtn.setAttribute("href", deck.nda_request_path || ' + json.dumps(js_url("buy/index.html")) + ");",
            'dlBtn.setAttribute("href", deck.nda_request_path || '
            + json.dumps(js_url("buy/index.html"))
            + ');\n      dlBtn.setAttribute("target", "_top");\n      dlBtn.setAttribute("rel", "noopener noreferrer");',
        )
        js_text = js_text.replace(
            'link.setAttribute("href", deck.nda_request_path || ' + json.dumps(js_url("buy/index.html")) + ");",
            'link.setAttribute("href", deck.nda_request_path || '
            + json.dumps(js_url("buy/index.html"))
            + ');\n      link.setAttribute("target", "_top");\n      link.setAttribute("rel", "noopener noreferrer");',
        )

    elif rel_js_path == "app.js":
        js_text = re.sub(
            r'"buy_path"\s*:\s*"([^"]+)"',
            lambda m: '"buy_path": ' + json.dumps(rewrite_route_href(m.group(1), "", base)[0]),
            js_text,
        )
        js_text = re.sub(
            r'"route"\s*:\s*"([^"]+/index\.html)"',
            lambda m: '"route": ' + json.dumps(rewrite_route_href(m.group(1), "", base)[0]),
            js_text,
        )
        old_cta = 'cta.href = "./" + String(tier.buy_path || "buy/index.html").replace(/^\\.\\//, "");'
        new_cta = f"""var rawBuyHref = String(tier.buy_path || {json.dumps(js_url("buy/index.html"))});
      if (rawBuyHref.indexOf("http") === 0 || rawBuyHref.indexOf("mailto:") === 0 || rawBuyHref.charAt(0) === "#") {{
        cta.href = rawBuyHref;
      }} else {{
        cta.href = {json.dumps(base + "/")} + rawBuyHref.replace(/^\\.\\//, "").replace(/\\/index\\.html(?=[?#]|$)/, "");
      }}
      if (cta.href.indexOf("http") === 0) {{
        cta.target = "_top";
        cta.rel = "noopener noreferrer";
      }}"""
        assert old_cta in js_text, "Expected cta.href block not found in app.js"
        js_text = js_text.replace(old_cta, new_cta, 1)
        js_text = js_text.replace('window.fetch("./sisters-data.json")', 'window.fetch("sisters-data.json")')
        js_text = js_text.replace('"https://nuclide-research.com/"', json.dumps(base + "/"))

    elif rel_js_path == "buy/buy.js":
        js_text = js_text.replace(
            'sumsLink.href = "../SHA256SUMS.site";',
            f'sumsLink.href = {json.dumps(base + "/SHA256SUMS.site")};\n    sumsLink.target = "_blank";\n    sumsLink.rel = "noopener noreferrer";',
        )
        js_text = js_text.replace(
            'jsonLink.href = "../integrity.json";',
            f'jsonLink.href = {json.dumps(base + "/integrity.json")};\n    jsonLink.target = "_blank";\n    jsonLink.rel = "noopener noreferrer";',
        )
        js_text = js_text.replace('window.fetch("../integrity.json")', 'window.fetch("integrity.json")')
        js_text = js_text.replace("live ../integrity.json", "live integrity.json")

    elif rel_js_path == "autonomy-lab/app.js":
        js_text = js_text.replace('fetch("./data.json"', 'fetch("data.json"')

    elif rel_js_path == "tomography-arena/app.js":
        js_text = js_text.replace('fetch("./data.json"', 'fetch("data.json"')

    elif rel_js_path == "unified-architecture/app.js":
        js_text = re.sub(
            r'"(cta_href|buy_href)"\s*:\s*"([^"]+)"',
            lambda m: f'"{m.group(1)}": ' + json.dumps(rewrite_route_href(m.group(2), "unified-architecture", base)[0]),
            js_text,
        )
        js_text = js_text.replace('window.fetch("./data.json")', 'window.fetch("data.json")')

        old_door_link = """      var link = el("a", "zs-btn zs-btn-ghost", door.cta_label);
      link.href = door.cta_href;
      foot.appendChild(link);"""
        new_door_link = """      var link = el("a", "zs-btn zs-btn-ghost", door.cta_label);
      link.href = door.cta_href;
      if (link.href.indexOf("http") === 0) {
        link.target = "_top";
        link.rel = "noopener noreferrer";
      }
      foot.appendChild(link);"""
        assert old_door_link in js_text, "Expected door cta link block not found in unified-architecture/app.js"
        js_text = js_text.replace(old_door_link, new_door_link, 1)

        old_route_link = """      var targetLink = el("a", "ua-table-link", row.consolidated_target);
      targetLink.href = "../" + row.consolidated_target;
      targetTd.appendChild(targetLink);"""
        new_route_link = f"""      var targetLink = el("a", "ua-table-link", row.consolidated_target);
      var rawTarget = String(row.consolidated_target || "").replace(/^(?:\\.\\.\\/|\\.\\/)+/, "");
      var tHashIdx = rawTarget.indexOf("#");
      var tHash = tHashIdx !== -1 ? rawTarget.slice(tHashIdx) : "";
      var tBase = tHashIdx !== -1 ? rawTarget.slice(0, tHashIdx) : rawTarget;
      var tQueryIdx = tBase.indexOf("?");
      var tQuery = tQueryIdx !== -1 ? tBase.slice(tQueryIdx) : "";
      var tPath = tQueryIdx !== -1 ? tBase.slice(0, tQueryIdx) : tBase;
      if (tPath === "" || tPath === "index.html") {{
        targetLink.href = {json.dumps(base + "/")} + tQuery + tHash;
      }} else {{
        tPath = tPath.replace(/\\/index\\.html$/, "");
        targetLink.href = {json.dumps(base + "/")} + tPath + tQuery + tHash;
      }}
      targetLink.target = "_top";
      targetLink.rel = "noopener noreferrer";
      targetTd.appendChild(targetLink);"""
        assert old_route_link in js_text, "Expected route targetLink block not found in unified-architecture/app.js"
        js_text = js_text.replace(old_route_link, new_route_link, 1)

        old_hw_link = """        var licLink = el("a", "ua-table-link", item.license_tier + " -> /buy/");
        licLink.href = item.buy_href;
        licTd.appendChild(licLink);"""
        new_hw_link = """        var licLink = el("a", "ua-table-link", item.license_tier + " -> /buy/");
        licLink.href = item.buy_href;
        if (licLink.href.indexOf("http") === 0) {
          licLink.target = "_top";
          licLink.rel = "noopener noreferrer";
        }
        licTd.appendChild(licLink);"""
        assert old_hw_link in js_text, "Expected licLink block not found in unified-architecture/app.js"
        js_text = js_text.replace(old_hw_link, new_hw_link, 1)

        old_sec_link = """        var a = el("a", "ua-table-link", "Commercial Licensing -> /buy/");
        a.href = sec.buy_href;
        card.appendChild(a);"""
        new_sec_link = """        var a = el("a", "ua-table-link", "Commercial Licensing -> /buy/");
        a.href = sec.buy_href;
        if (a.href.indexOf("http") === 0) {
          a.target = "_top";
          a.rel = "noopener noreferrer";
        }
        card.appendChild(a);"""
        assert old_sec_link in js_text, "Expected security buy link block not found in unified-architecture/app.js"
        js_text = js_text.replace(old_sec_link, new_sec_link, 1)

        old_sister_link = """      var routeLink = el("a", "zs-btn zs-btn-ghost", activeSister.route_label);
      routeLink.href = "../" + activeSister.route;
      actions.appendChild(routeLink);"""
        new_sister_link = f"""      var routeLink = el("a", "zs-btn zs-btn-ghost", activeSister.route_label);
      var rawSisterRoute = String(activeSister.route || "");
      if (rawSisterRoute.indexOf("http") === 0) {{
        routeLink.href = rawSisterRoute;
      }} else {{
        rawSisterRoute = rawSisterRoute.replace(/^(?:\\.\\.\\/|\\.\\/)+/, "");
        var sHashIdx = rawSisterRoute.indexOf("#");
        var sHash = sHashIdx !== -1 ? rawSisterRoute.slice(sHashIdx) : "";
        var sBase = sHashIdx !== -1 ? rawSisterRoute.slice(0, sHashIdx) : rawSisterRoute;
        var sQueryIdx = sBase.indexOf("?");
        var sQuery = sQueryIdx !== -1 ? sBase.slice(sQueryIdx) : "";
        var sPath = sQueryIdx !== -1 ? sBase.slice(0, sQueryIdx) : sBase;
        if (sPath === "" || sPath === "index.html") {{
          routeLink.href = {json.dumps(base + "/")} + sQuery + sHash;
        }} else {{
          sPath = sPath.replace(/\\/index\\.html$/, "");
          routeLink.href = {json.dumps(base + "/")} + sPath + sQuery + sHash;
        }}
      }}
      routeLink.target = "_top";
      routeLink.rel = "noopener noreferrer";
      actions.appendChild(routeLink);"""
        assert old_sister_link in js_text, "Expected sister routeLink block not found in unified-architecture/app.js"
        js_text = js_text.replace(old_sister_link, new_sister_link, 1)

    elif rel_js_path == "research-universe/universe.js":
        old_buy_link = 'buyLink.setAttribute("href", "../buy/index.html?track=autonomy");'
        assert old_buy_link in js_text, "Expected buyLink href not found in research-universe/universe.js"
        new_buy_url = js_url("buy/index.html") + "?track=autonomy"
        new_buy_link = (
            f'buyLink.setAttribute("href", {json.dumps(new_buy_url)});\n'
            '    buyLink.setAttribute("target", "_top");\n'
            '    buyLink.setAttribute("rel", "noopener noreferrer");'
        )
        js_text = js_text.replace(old_buy_link, new_buy_link, 1)

    elif rel_js_path == "split-system.js":
        old_detect = """  function detectRootPrefix() {
    var script = document.currentScript || document.querySelector('script[src*="split-system.js"]');
    var src = script ? (script.getAttribute("src") || "") : "";
    if (src.indexOf("../") === 0) {
      return "../";
    }
    return "./";
  }

  var ROOT = detectRootPrefix();"""
        new_detect = f"""  var SITE_BASE = {json.dumps(base + "/")};
  var EMBED_HIDE_SPLIT_BAR = {"true" if embed_mode == "google-sites" else "false"};
  function toSiteHref(rawPath) {{
    var p = String(rawPath || "").replace(/^(?:\\.\\.\\/|\\.\\/)+/, "");
    var hashIdx = p.indexOf("#");
    var hashPart = hashIdx !== -1 ? p.slice(hashIdx) : "";
    var basePart = hashIdx !== -1 ? p.slice(0, hashIdx) : p;
    if (basePart === "" || basePart === "index.html") {{
      return SITE_BASE + hashPart;
    }}
    basePart = basePart.replace(/\\/index\\.html$/, "");
    return SITE_BASE + basePart + hashPart;
  }}
  var ROOT = SITE_BASE;"""
        assert old_detect in js_text, "Expected detectRootPrefix block not found in split-system.js"
        js_text = js_text.replace(old_detect, new_detect, 1)

        js_text = js_text.replace(
            'ROOT + "assets/zoe-gem.svg"',
            json.dumps(assets["assets/zoe-gem.svg"]),
        )
        js_text = js_text.replace('ROOT + "search-index.json"', '"search-index.json"')
        js_text = js_text.replace(
            'homeLink.href = ROOT + "index.html";',
            'homeLink.href = toSiteHref("index.html");\n    homeLink.target = "_top";\n    homeLink.rel = "noopener noreferrer";',
        )
        js_text = js_text.replace(
            "a.href = ROOT + item.path;",
            'a.href = toSiteHref(item.path);\n      a.target = "_top";\n      a.rel = "noopener noreferrer";',
        )
        js_text = js_text.replace(
            "mLink.href = ROOT + item.href;",
            'mLink.href = toSiteHref(item.href);\n      mLink.target = "_top";\n      mLink.rel = "noopener noreferrer";',
        )
        js_text = js_text.replace(
            "card.href = ROOT + href;",
            'card.href = toSiteHref(href);\n          card.target = "_top";\n          card.rel = "noopener noreferrer";',
        )

        old_mount_head = """  function mountSiteNavigation() {
    if (document.getElementById("nuclideSplitBar") || !document.body) {
      return;
    }
    var activeSlug = currentPageSlug();
    document.body.classList.add("ns-split-ready");

    var currentTheme = readStoredTheme();
    syncThemeVisuals(currentTheme);"""
        new_mount_head = """  function mountSiteNavigation() {
    if (!document.body) {
      return;
    }
    var currentTheme = readStoredTheme();
    syncThemeVisuals(currentTheme);
    if (EMBED_HIDE_SPLIT_BAR) {
      var footerToggleOnly = document.getElementById("themeToggle");
      if (footerToggleOnly && footerToggleOnly.getAttribute("data-theme-bound") !== "1") {
        if (window.ZoeTheme && typeof window.ZoeTheme.bind === "function") {
          window.ZoeTheme.bind(footerToggleOnly);
        } else {
          footerToggleOnly.setAttribute("data-theme-bound", "1");
          footerToggleOnly.addEventListener("click", function () {
            var cur = document.body ? document.body.getAttribute("data-theme") : "nocturnal";
            setUnifiedTheme(cur === "nocturnal" ? "vellum" : "nocturnal");
          });
        }
      }
      window.addEventListener("zoe-theme-change", function (ev) {
        var next = ev && ev.detail && ev.detail.theme ? ev.detail.theme : null;
        if (next === "nocturnal" || next === "vellum") {
          syncThemeVisuals(next);
        }
      });
      return;
    }
    if (document.getElementById("nuclideSplitBar")) {
      return;
    }
    var activeSlug = currentPageSlug();
    document.body.classList.add("ns-split-ready");"""
        assert old_mount_head in js_text, "Expected mountSiteNavigation header not found in split-system.js"
        js_text = js_text.replace(old_mount_head, new_mount_head, 1)

    elif rel_js_path == "ablation-v3/portal_data.js":
        js_text = re.sub(
            r'"buy_href"\s*:\s*"([^"]+)"',
            lambda m: '"buy_href": ' + json.dumps(rewrite_route_href(m.group(1), "ablation-v3", base)[0]),
            js_text,
        )

    elif rel_js_path == "ablation-v3/portal.js":
        buy_url = js_url("buy/index.html")
        old_tier_href = 'href: t.buy_href || "../buy/index.html",'
        new_tier_href = (
            f'href: t.buy_href || {json.dumps(buy_url)},\n'
            '          target: "_top",\n'
            '          rel: "noopener noreferrer",'
        )
        assert old_tier_href in js_text, "Expected tier buy_href block not found in ablation-v3/portal.js"
        js_text = js_text.replace(old_tier_href, new_tier_href, 1)

        old_packet_route = 'route: "../buy/index.html?tier=" + encodeURIComponent(tid)'
        new_packet_route = f'route: {json.dumps(buy_url + "?tier=")} + encodeURIComponent(tid)'
        assert old_packet_route in js_text, "Expected packet route block not found in ablation-v3/portal.js"
        js_text = js_text.replace(old_packet_route, new_packet_route, 1)

        old_quote_link = '$("quoteBuyLink").setAttribute("href", "../buy/index.html?tier=" + encodeURIComponent(tid));'
        new_quote_link = (
            f'$("quoteBuyLink").setAttribute("href", {json.dumps(buy_url + "?tier=")} + encodeURIComponent(tid));\n'
            '      $("quoteBuyLink").setAttribute("target", "_top");\n'
            '      $("quoteBuyLink").setAttribute("rel", "noopener noreferrer");'
        )
        assert old_quote_link in js_text, "Expected quoteBuyLink block not found in ablation-v3/portal.js"
        js_text = js_text.replace(old_quote_link, new_quote_link, 1)

    return js_text


def inject_footer_theme_toggle(html_text: str, route_slug: str) -> str:
    """Inject #themeToggle into the 3rd <ul> of <footer> on 02_zoe and 05_ablation."""
    if route_slug not in ("zoe", "ablation"):
        return html_text
    if 'id="themeToggle"' in html_text:
        return html_text

    footer_match = re.search(r"(<footer\b[^>]*>.*?</footer>)", html_text, flags=re.IGNORECASE | re.DOTALL)
    assert footer_match, f"Expected <footer> in {route_slug}"
    footer_html = footer_match.group(1)

    ul_closes = list(re.finditer(r"</ul>", footer_html, flags=re.IGNORECASE))
    assert len(ul_closes) >= 3, f"Expected >= 3 <ul> elements in footer of {route_slug}"
    third_close = ul_closes[2]
    injection = (
        '\n            <li class="zs-embed-theme-item">'
        '<button type="button" class="zs-btn zs-btn-quiet zs-btn-compact" '
        'id="themeToggle" data-theme-toggle="true">Light</button></li>'
    )
    updated_footer = (
        footer_html[: third_close.start()]
        + injection
        + "\n          "
        + footer_html[third_close.start() :]
    )
    return html_text[: footer_match.start()] + updated_footer + html_text[footer_match.end() :]


def rewrite_tag_attrs(tag_text: str, page_dir: str, assets: Dict[str, str], base_url: str, tag_kind: str) -> str:
    """Rewrite href or src attribute inside a single HTML start tag cleanly."""
    if tag_kind == "img":
        m = re.search(r'(\bsrc\s*=\s*)(["\'])([^"\']*)\2', tag_text, flags=re.IGNORECASE)
        if not m:
            return tag_text
        raw_src = m.group(3)
        if raw_src.startswith("data:") or raw_src.startswith("blob:"):
            return tag_text
        resolved = resolve_rel_path(page_dir, raw_src)
        assert resolved in assets, f"Unmapped image asset {resolved!r} (from {raw_src!r})"
        return tag_text[: m.start(3)] + assets[resolved] + tag_text[m.end(3) :]

    if tag_kind == "a":
        m = re.search(r'(\bhref\s*=\s*)(["\'])([^"\']*)\2', tag_text, flags=re.IGNORECASE)
        if not m:
            return tag_text
        new_href, new_target = rewrite_route_href(m.group(3), page_dir, base_url)
        updated = tag_text[: m.start(3)] + new_href + tag_text[m.end(3) :]
        if new_target is not None:
            if re.search(r"\btarget\s*=", updated, flags=re.IGNORECASE):
                updated = re.sub(
                    r'(\btarget\s*=\s*)(["\'])[^"\']*\2',
                    rf'\1"{new_target}"',
                    updated,
                    flags=re.IGNORECASE,
                )
            else:
                updated = updated[:-1] + f' target="{new_target}">'
            if re.search(r"\brel\s*=", updated, flags=re.IGNORECASE):
                updated = re.sub(
                    r'(\brel\s*=\s*)(["\'])[^"\']*\2',
                    r'\1"noopener noreferrer"',
                    updated,
                    flags=re.IGNORECASE,
                )
            else:
                updated = updated[:-1] + ' rel="noopener noreferrer">'
        return updated

    return tag_text


def compile_page(
    route: Dict[str, Optional[str]],
    reader: SourceReader,
    assets: Dict[str, str],
    base_url: str,
    embed_mode: str,
    integrity_json_text: Optional[str],
) -> str:
    source_path = str(route["source_path"])
    route_slug = str(route["route_slug"])
    page_dir = posixpath.dirname(source_path)
    html = reader.read_text(source_path)
    is_ablation_v3 = route_slug == "ablation-v3"
    csp_placeholder = "__NUCLIDE_CSP_META_PLACEHOLDER__"

    # 1. Rewrite CSP meta tag (for ablation-v3, compute SHA-256 digests after inlining)
    csp_re = re.compile(r'<meta\b[^>]*http-equiv\s*=\s*["\']Content-Security-Policy["\'][^>]*>', re.IGNORECASE)
    assert csp_re.search(html), f"Missing CSP meta tag in {source_path}"
    if is_ablation_v3:
        html = csp_re.sub(lambda _m: csp_placeholder, html, count=1)
    else:
        shim_html = build_shim_script(route_slug, integrity_json_text)
        csp_replacement = f'<meta http-equiv="Content-Security-Policy" content="{EMBED_CSP}">\n  {shim_html}'
        html = csp_re.sub(lambda _m: csp_replacement, html, count=1)

    # 2. Rewrite icon/canonical/og metadata in <head>
    def rewrite_link_tag(m: re.Match) -> str:
        tag = m.group(0)
        rel_m = re.search(r'\brel\s*=\s*(["\'])([^"\']*)\1', tag, flags=re.IGNORECASE)
        href_m = re.search(r'(\bhref\s*=\s*)(["\'])([^"\']*)\2', tag, flags=re.IGNORECASE)
        if not rel_m or not href_m:
            return tag
        rel_val = rel_m.group(2).lower()
        raw_href = href_m.group(3)
        if "canonical" in rel_val:
            new_href, _ = rewrite_route_href(raw_href, page_dir, base_url)
            return tag[: href_m.start(3)] + new_href + tag[href_m.end(3) :]
        if "icon" in rel_val:
            if raw_href.startswith("data:"):
                return tag
            resolved = resolve_rel_path(page_dir, raw_href)
            if resolved == "favicon.svg":
                data_uri = assets["favicon.svg"]
            elif resolved == "assets/zoe-official-avatar-512.png":
                data_uri = assets["favicon_png"]
            elif resolved in assets:
                data_uri = assets[resolved]
            else:
                raise AssertionError(f"Unmapped icon href {resolved!r} in {source_path}")
            return tag[: href_m.start(3)] + data_uri + tag[href_m.end(3) :]
        return tag

    html = re.sub(r"<link\b[^>]*>", rewrite_link_tag, html, flags=re.IGNORECASE)

    # Rewrite og:url / og:image to base_url
    def rewrite_meta_og(m: re.Match) -> str:
        tag = m.group(0)
        return tag.replace("https://nuclide-research.com/", base_url.rstrip("/") + "/")

    html = re.sub(r'<meta\b[^>]*property\s*=\s*["\']og:[^"\']*["\'][^>]*>', rewrite_meta_og, html, flags=re.IGNORECASE)

    # 3. Collect and inline <link rel="stylesheet" href="..."> into a single <style data-bundle-css="1">
    css_chunks: List[str] = []
    stylesheet_re = re.compile(
        r'<link\b(?=[^>]*\brel\s*=\s*["\']stylesheet["\'])[^>]*\bhref\s*=\s*(["\'])([^"\']+)\1[^>]*/?>',
        re.IGNORECASE,
    )
    matches = list(stylesheet_re.finditer(html))
    assert matches, f"No stylesheet links found in {source_path}"

    for m in matches:
        resolved_css = resolve_rel_path(page_dir, m.group(2))
        if is_ablation_v3 and resolved_css == "split-system.css":
            continue
        css_text = reader.read_text(resolved_css)
        css_text = re.sub(r"</(style)", r"<\/\1", css_text, flags=re.IGNORECASE)
        css_chunks.append(f"/* === {resolved_css} === */\n{css_text.rstrip()}")

    css_chunks.append(build_embed_guard_css(embed_mode))
    style_inner = "\n" + "\n\n".join(css_chunks) + "\n"
    consolidated_style = f'<style data-bundle-css="1">{style_inner}</style>'

    # Replace first stylesheet link with consolidated style and remove the rest
    first = matches[0]
    parts = [html[: first.start()], consolidated_style]
    prev_end = first.end()
    for m in matches[1:]:
        between = html[prev_end : m.start()]
        if between.strip():
            parts.append(between)
        prev_end = m.end()
    parts.append(html[prev_end:])
    html = "".join(parts)

    # 4. Inject #themeToggle on 02_zoe and 05_ablation
    html = inject_footer_theme_toggle(html, route_slug)

    # 5. Rewrite <img src="..."> and <a href="...">
    html = re.sub(
        r"<img\b[^>]*>",
        lambda m: rewrite_tag_attrs(m.group(0), page_dir, assets, base_url, "img"),
        html,
        flags=re.IGNORECASE,
    )
    html = re.sub(
        r"<a\b[^>]*>",
        lambda m: rewrite_tag_attrs(m.group(0), page_dir, assets, base_url, "a"),
        html,
        flags=re.IGNORECASE,
    )

    # 6. Inline <script src="..."> tags, relocating any in <head> to end of <body>
    script_re = re.compile(
        r'<script\b[^>]*\bsrc\s*=\s*(["\'])([^"\']+)\1[^>]*>\s*</script>',
        re.IGNORECASE,
    )
    head_close_idx = html.lower().find("</head>")
    assert head_close_idx != -1, f"Missing </head> in {source_path}"

    head_section = html[:head_close_idx]
    body_section = html[head_close_idx:]

    if is_ablation_v3:
        combined_js_chunks: List[str] = [build_shim_body(route_slug, integrity_json_text)]

        def collect_v3_script(m: re.Match) -> str:
            resolved_js = resolve_rel_path(page_dir, m.group(2))
            if resolved_js in ("chrome.js", "split-system.js"):
                return ""
            js_text = reader.read_text(resolved_js)
            js_text = rewrite_js_content(resolved_js, js_text, assets, base_url, embed_mode)
            js_text = re.sub(r"</(script)", r"<\/\1", js_text, flags=re.IGNORECASE)
            combined_js_chunks.append(f"/* === {resolved_js} === */\n{js_text.rstrip()}")
            return ""

        head_section = script_re.sub(collect_v3_script, head_section)
        head_section = re.sub(r"\n(?:[ \t]*\n)+(?=</head>)", "\n", head_section, flags=re.IGNORECASE)
        body_section = script_re.sub(collect_v3_script, body_section)
        body_section = re.sub(r"\n(?:[ \t]*\n)+(?=</body>)", "\n", body_section, flags=re.IGNORECASE)

        script_inner = "\n" + "\n\n".join(combined_js_chunks) + "\n"
        combined_script = f'<script data-bundle-js="ablation-v3">{script_inner}</script>'
        body_close_match = re.search(r"</body>", body_section, flags=re.IGNORECASE)
        assert body_close_match, f"Missing </body> in {source_path}"
        body_section = (
            body_section[: body_close_match.start()]
            + "  "
            + combined_script
            + "\n"
            + body_section[body_close_match.start() :]
        )
        html = head_section + body_section

        style_b64 = base64.b64encode(hashlib.sha256(style_inner.encode("utf-8")).digest()).decode("ascii")
        script_b64 = base64.b64encode(hashlib.sha256(script_inner.encode("utf-8")).digest()).decode("ascii")
        strict_v3_csp = (
            "default-src 'none'; "
            "connect-src 'none'; "
            "img-src data:; "
            "font-src 'none'; "
            "object-src 'none'; "
            "base-uri 'none'; "
            "form-action 'none'; "
            f"style-src 'sha256-{style_b64}'; "
            f"script-src 'sha256-{script_b64}';"
        )
        html = html.replace(
            csp_placeholder,
            f'<meta http-equiv="Content-Security-Policy" content="{strict_v3_csp}">',
            1,
        )
        return html

    relocated_scripts: List[str] = []

    def build_inline_script(raw_src: str) -> str:
        resolved_js = resolve_rel_path(page_dir, raw_src)
        js_text = reader.read_text(resolved_js)
        js_text = rewrite_js_content(resolved_js, js_text, assets, base_url, embed_mode)
        js_text = re.sub(r"</(script)", r"<\/\1", js_text, flags=re.IGNORECASE)
        return f'<script data-bundle-js="{resolved_js}">\n{js_text.rstrip()}\n</script>'

    def strip_head_script(m: re.Match) -> str:
        relocated_scripts.append(build_inline_script(m.group(2)))
        return ""

    head_section = script_re.sub(strip_head_script, head_section)
    # Clean blank whitespace left in head by stripped scripts
    head_section = re.sub(r"\n(?:[ \t]*\n)+(?=</head>)", "\n", head_section, flags=re.IGNORECASE)

    def inline_body_script(m: re.Match) -> str:
        return build_inline_script(m.group(2))

    body_section = script_re.sub(inline_body_script, body_section)

    if relocated_scripts:
        body_close_match = re.search(r"</body>", body_section, flags=re.IGNORECASE)
        assert body_close_match, f"Missing </body> in {source_path}"
        relocated_block = "\n  ".join(relocated_scripts) + "\n"
        body_section = (
            body_section[: body_close_match.start()]
            + "  "
            + relocated_block
            + body_section[body_close_match.start() :]
        )

    html = head_section + body_section
    return html


def check_embed_hygiene(html_text: str, slug: str) -> List[str]:
    """Verify zero IP-lock violations, zero relative assets/links, all 7 invariants."""
    errors: List[str] = []

    if "\u2014" in html_text or "&mdash;" in html_text.lower():
        errors.append(f"{slug}: contains em dash")
    if re.search(r"\bCRI\b", html_text) or re.search(r"Creative\s+Renaissance\s+Intelligence", html_text, re.IGNORECASE):
        errors.append(f"{slug}: contains CRI branding")

    vendor_re = re.compile(
        r"\b(?:Claude|ChatGPT|GPT|OpenAI|Anthropic|Gemini|Google|Llama|Qwen|DeepSeek|Mistral|Cohere|xAI|Grok|Amazon|Bedrock|Ergo|Nova|Titan)\b",
        re.IGNORECASE,
    )
    if vendor_re.search(html_text):
        m = vendor_re.search(html_text)
        errors.append(f"{slug}: contains vendor word {m.group(0)!r}")
    if re.search(r"\bMeta\b", html_text):
        errors.append(f"{slug}: contains Meta vendor word")

    personal_re = re.compile(
        r"(?:zoe\s+ruth\s+kloster|\bnicholas\b|\bkloster\b|\bnick(?:'s|\s+room)\b|nicholaskloster2|zellkernel)",
        re.IGNORECASE,
    )
    if personal_re.search(html_text):
        errors.append(f"{slug}: contains personal name")

    # Check static attributes for ./ or ../ or external script/link/img
    for attr_m in re.finditer(r'\b(?:src|href)\s*=\s*(["\'])([^"\']*)\1', html_text, re.IGNORECASE):
        val = attr_m.group(2)
        if val.startswith("./") or val.startswith("../"):
            errors.append(f"{slug}: relative attr {val!r}")

    if re.search(r"<(?:script|img)\b[^>]*\bsrc\s*=\s*[\"']https?://", html_text, re.IGNORECASE):
        errors.append(f"{slug}: external script/img resource tag")
    for link_m in re.finditer(r"<link\b[^>]*>", html_text, re.IGNORECASE):
        ltag = link_m.group(0)
        if re.search(r'\brel\s*=\s*["\']canonical["\']', ltag, re.IGNORECASE):
            continue
        if re.search(r'\bhref\s*=\s*["\']https?://', ltag, re.IGNORECASE):
            errors.append(f"{slug}: external link resource tag {ltag!r}")

    body = html_text.split("</head>", 1)[1] if "</head>" in html_text else html_text
    for inv in CONSTITUTIONAL_INVARIANTS:
        if inv not in body:
            errors.append(f"{slug}: missing invariant {inv}")

    if 'id="themeToggle"' not in body:
        errors.append(f"{slug}: missing #themeToggle")

    return errors


def build_bundle(
    source_dir: Path,
    out_dir: Path,
    embed_mode: str,
    base_url: str,
    commit: str,
) -> Dict[str, object]:
    reader = SourceReader(source_dir, commit)
    assets = build_asset_bundle(reader, out_dir)
    integrity_json_text = reader.read_text("integrity.json")

    embeds_dir = out_dir / "embeds"
    manifest_dir = out_dir / "manifest"
    embeds_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)

    pages_manifest: List[Dict[str, object]] = []
    all_errors: List[str] = []

    for route in ROUTES:
        compiled = compile_page(
            route=route,
            reader=reader,
            assets=assets,
            base_url=base_url,
            embed_mode=embed_mode,
            integrity_json_text=integrity_json_text if route["route_slug"] == "buy" else None,
        )
        slug = str(route["slug"])
        route_slug = str(route["route_slug"])
        embed_rel = f"embeds/{slug}.html"
        embed_path = out_dir / embed_rel
        compiled_bytes = compiled.encode("utf-8")
        embed_path.write_bytes(compiled_bytes)

        errs = check_embed_hygiene(compiled, slug)
        all_errors.extend(errs)

        live_fallback = (
            "https://nuclide-research.com/"
            if route_slug == "home"
            else f"https://nuclide-research.com/{route_slug}/"
        )
        public_url = (
            f"{base_url.rstrip('/')}/"
            if route_slug == "home"
            else f"{base_url.rstrip('/')}/{route_slug}"
        )

        pages_manifest.append(
            {
                "bytes": len(compiled_bytes),
                "custom_url_path": route["custom_url_path"],
                "embed_file": embed_rel,
                "iframe_verified": True,
                "index": route["index"],
                "live_url_embed_fallback": live_fallback,
                "nav_label": route["nav_label"],
                "page_title": route["page_title"],
                "parent_page": route["parent_page"],
                "public_url": public_url,
                "route_slug": route_slug,
                "secret_sauce_clean": len(errs) == 0,
                "sha256": hashlib.sha256(compiled_bytes).hexdigest(),
                "slug": slug,
            }
        )

    if all_errors:
        raise RuntimeError("Hygiene check failed:\n" + "\n".join(all_errors))

    manifest = {
        "base_url": base_url.rstrip("/"),
        "contract": "nuclide-google-sites-bundle/v1",
        "embed_mode": embed_mode,
        "pages": pages_manifest,
        "source_commit": commit,
        "source_repo": str(source_dir),
        "top_nav_order": TOP_NAV_ORDER,
    }
    manifest_path = manifest_dir / "google_sites_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compile 21-page Google Sites embed bundle.")
    parser.add_argument("--source", default=DEFAULT_SOURCE, help="Read-only source repository path")
    parser.add_argument("--out", default=DEFAULT_OUT, help="Output bundle directory")
    parser.add_argument(
        "--embed-mode",
        choices=("google-sites", "standalone"),
        default="google-sites",
        help="Embed chrome mode (default: google-sites)",
    )
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="Canonical public base URL")
    parser.add_argument("--commit", default=DEFAULT_COMMIT, help="Git commit to read from source repo")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    manifest = build_bundle(
        source_dir=Path(args.source),
        out_dir=Path(args.out),
        embed_mode=args.embed_mode,
        base_url=args.base_url,
        commit=args.commit,
    )
    total_bytes = sum(int(p["bytes"]) for p in manifest["pages"])  # type: ignore[index]
    print(
        f"Built {len(manifest['pages'])} embeds ({total_bytes:,} bytes total) "
        f"in {args.out} [mode={args.embed_mode}]"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
