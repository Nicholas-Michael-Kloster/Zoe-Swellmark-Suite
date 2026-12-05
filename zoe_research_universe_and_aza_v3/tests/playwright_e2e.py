#!/usr/bin/env python3
"""Black-box Playwright E2E, Sandboxed Iframe, WCAG AA Contrast & Visual Audit for Track 23.

Tests all 4 HTML entrypoints:
  - port_bundle/research-universe/index.html
  - port_bundle/aza-studio-v3/index.html
  - google_sites_embeds/19_research_universe.html
  - google_sites_embeds/20_aza_studio_v3.html

Across:
  - http://127.0.0.1:<port>/...
  - file:///.../
  - <iframe sandbox="allow-scripts allow-forms allow-popups"> (src for port_bundle, srcdoc for R4 embeds)

Viewports: Desktop (1440x900) & Mobile (390x844)
Themes: Dark Nocturnal (nocturnal) & Light Vellum (vellum)
"""

from __future__ import annotations

import functools
import html
import http.server
import re
import socketserver
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCREENSHOTS_DIR = PROJECT_ROOT / "screenshots"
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

VIEWPORTS = (
    ("desktop", 1440, 900),
    ("mobile", 390, 844),
)


@dataclass(frozen=True)
class EntrypointSpec:
    slug: str
    rel_path: str
    kind: str  # "r2" or "r3"
    is_embed: bool


ENTRYPOINTS = (
    EntrypointSpec("research_universe", "port_bundle/research-universe/index.html", "r2", False),
    EntrypointSpec("aza_studio_v3", "port_bundle/aza-studio-v3/index.html", "r3", False),
    EntrypointSpec("embed_19_research_universe", "google_sites_embeds/19_research_universe.html", "r2", True),
    EntrypointSpec("embed_20_aza_studio_v3", "google_sites_embeds/20_aza_studio_v3.html", "r3", True),
)

WCAG_CONTRAST_JS = """(rootSelector) => {
    const rootEl = rootSelector ? document.querySelector(rootSelector) : document.body;
    if (!rootEl) return { error: "missing root: " + rootSelector, failures: [] };

    const theme = (document.body && document.body.getAttribute("data-theme")) || "nocturnal";
    const defaultRootRgb = theme === "vellum" ? [243, 242, 238] : [9, 9, 11];

    function clamp01(v) {
        return v < 0 ? 0 : (v > 1 ? 1 : v);
    }

    function parseColor(str) {
        if (!str || str === "none" || str === "transparent") return null;
        let m = str.match(/rgba?\\(\\s*([\\d.]+)[,\\s]+([\\d.]+)[,\\s]+([\\d.]+)(?:[,/\\s]+([\\d.]+%?))?\\s*\\)/i);
        if (m) {
            let a = 1;
            if (m[4] !== undefined) {
                a = m[4].endsWith("%") ? parseFloat(m[4]) / 100 : parseFloat(m[4]);
            }
            return [parseFloat(m[1]), parseFloat(m[2]), parseFloat(m[3]), clamp01(a)];
        }
        m = str.match(/color\\(\\s*srgb\\s+([\\d.]+)\\s+([\\d.]+)\\s+([\\d.]+)(?:\\s*\\/\\s*([\\d.]+%?))?\\s*\\)/i);
        if (m) {
            let a = 1;
            if (m[4] !== undefined) {
                a = m[4].endsWith("%") ? parseFloat(m[4]) / 100 : parseFloat(m[4]);
            }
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
            c: [
                top.c[0] + top.m * bottom.c[0],
                top.c[1] + top.m * bottom.c[1],
                top.c[2] + top.m * bottom.c[2]
            ],
            m: top.m * bottom.m
        };
    }

    function applyOpacity(layer, op) {
        const p = clamp01(op);
        return {
            c: [p * layer.c[0], p * layer.c[1], p * layer.c[2]],
            m: 1 - p * (1 - layer.m)
        };
    }

    function resolve(layer, baseRgb) {
        return [
            layer.c[0] + layer.m * baseRgb[0],
            layer.c[1] + layer.m * baseRgb[1],
            layer.c[2] + layer.m * baseRgb[2]
        ];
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
        const hi = Math.max(l1, l2);
        const lo = Math.min(l1, l2);
        return (hi + 0.05) / (lo + 0.05);
    }

    function rgbStr(rgb) {
        return "rgb(" + rgb.map((v) => Math.round(v)).join(",") + ")";
    }

    function getRootCanvasRgb() {
        const bodyBg = parseColor(getComputedStyle(document.body).backgroundColor);
        const htmlBg = parseColor(getComputedStyle(document.documentElement).backgroundColor);
        let layer = makeLayer(bodyBg);
        layer = compose(layer, makeLayer(htmlBg));
        return resolve(layer, defaultRootRgb);
    }

    const rootRgb = getRootCanvasRgb();

    function isHiddenOrSrOnly(el) {
        let cur = el;
        while (cur && cur.nodeType === 1) {
            if (cur.hasAttribute("hidden")) return true;
            if (cur.getAttribute("aria-hidden") === "true") return true;
            const st = getComputedStyle(cur);
            if (st.display === "none" || st.visibility === "hidden" || st.visibility === "collapse") return true;
            if (parseFloat(st.opacity) === 0) return true;
            if (st.clip === "rect(0px, 0px, 0px, 0px)" || st.clipPath === "inset(50%)") return true;
            if (cur.classList && cur.classList.contains("sr-only")) return true;
            cur = cur.parentElement;
        }
        const rect = el.getBoundingClientRect();
        if (rect.width <= 0.5 || rect.height <= 0.5) return true;
        const ownSt = getComputedStyle(el);
        if (rect.width <= 1 && rect.height <= 1 && ownSt.overflow === "hidden") return true;
        return false;
    }

    function isLargeText(st) {
        const size = parseFloat(st.fontSize) || 16;
        const rawWeight = st.fontWeight;
        const weight = rawWeight === "bold" ? 700 : (rawWeight === "normal" ? 400 : (parseInt(rawWeight, 10) || 400));
        return size >= 24 || (size >= 18.66 && weight >= 700);
    }

    function computeHtmlColors(el, fgRgba, pseudoOpacity) {
        let fgLayer = makeLayer(fgRgba);
        if (pseudoOpacity !== undefined && pseudoOpacity !== null && pseudoOpacity < 1) {
            fgLayer = applyOpacity(fgLayer, pseudoOpacity);
        }
        const elSt = getComputedStyle(el);
        const elBgLayer = makeLayer(parseColor(elSt.backgroundColor));
        const elOp = parseFloat(elSt.opacity);

        let bgLayer = applyOpacity(elBgLayer, isNaN(elOp) ? 1 : elOp);
        fgLayer = applyOpacity(compose(fgLayer, elBgLayer), isNaN(elOp) ? 1 : elOp);

        let cur = el.parentElement;
        while (cur && cur.nodeType === 1) {
            const st = getComputedStyle(cur);
            const ancBg = makeLayer(parseColor(st.backgroundColor));
            const ancOp = parseFloat(st.opacity);
            const op = isNaN(ancOp) ? 1 : ancOp;
            bgLayer = applyOpacity(compose(bgLayer, ancBg), op);
            fgLayer = applyOpacity(compose(fgLayer, ancBg), op);
            cur = cur.parentElement;
        }

        return {
            fgRgb: resolve(fgLayer, rootRgb),
            bgRgb: resolve(bgLayer, rootRgb)
        };
    }

    function computeElementBgLayer(el) {
        let bgLayer = { c: [0, 0, 0], m: 1 };
        let cur = el;
        while (cur && cur.nodeType === 1) {
            const st = getComputedStyle(cur);
            const ancBg = makeLayer(parseColor(st.backgroundColor));
            const ancOp = parseFloat(st.opacity);
            const op = isNaN(ancOp) ? 1 : ancOp;
            bgLayer = applyOpacity(compose(bgLayer, ancBg), op);
            cur = cur.parentElement;
        }
        return bgLayer;
    }

    const failures = [];
    const SKIP_TAGS = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE", "OPTION", "TITLE", "SVG"]);
    const candidates = rootSelector ? [rootEl, ...rootEl.querySelectorAll("*")] : [...rootEl.querySelectorAll("*")];

    for (const el of candidates) {
        if (SKIP_TAGS.has(el.tagName)) continue;
        if (el.closest && el.closest("svg")) continue;
        if (isHiddenOrSrOnly(el)) continue;

        if (el.tagName === "INPUT" || el.tagName === "TEXTAREA") {
            const ph = el.getAttribute("placeholder");
            if (ph && ph.trim().length > 0 && !el.value) {
                const elSt = getComputedStyle(el);
                const phSt = getComputedStyle(el, "::placeholder");
                const phRgba = parseColor(phSt.color);
                if (phRgba) {
                    const phOp = parseFloat(phSt.opacity);
                    const { fgRgb, bgRgb } = computeHtmlColors(el, phRgba, isNaN(phOp) ? 1 : phOp);
                    const ratio = contrastRatio(fgRgb, bgRgb);
                    const minRatio = isLargeText(elSt) ? 3.0 : 4.5;
                    if (ratio < minRatio) {
                        failures.push({
                            kind: "placeholder",
                            tag: el.tagName.toLowerCase(),
                            id: el.id || "",
                            cls: String(el.className || "").slice(0, 48),
                            text: ph.trim().slice(0, 40),
                            ratio: Number(ratio.toFixed(2)),
                            min: minRatio,
                            fg: rgbStr(fgRgb),
                            bg: rgbStr(bgRgb)
                        });
                    }
                }
            }
            continue;
        }

        let directText = "";
        for (const node of el.childNodes) {
            if (node.nodeType === 3) {
                directText += node.nodeValue || "";
            }
        }
        directText = directText.trim();
        if (!directText) continue;

        const st = getComputedStyle(el);
        const fgRgba = parseColor(st.color);
        if (!fgRgba || fgRgba[3] === 0) continue;

        const { fgRgb, bgRgb } = computeHtmlColors(el, fgRgba, 1);
        const ratio = contrastRatio(fgRgb, bgRgb);
        const minRatio = isLargeText(st) ? 3.0 : 4.5;
        if (ratio < minRatio) {
            failures.push({
                kind: "text",
                tag: el.tagName.toLowerCase(),
                id: el.id || "",
                cls: String(el.className || "").slice(0, 48),
                text: directText.slice(0, 40),
                ratio: Number(ratio.toFixed(2)),
                min: minRatio,
                fg: rgbStr(fgRgb),
                bg: rgbStr(bgRgb)
            });
        }
    }

    const svgs = rootEl.tagName === "SVG" ? [rootEl] : [...rootEl.querySelectorAll("svg")];
    for (const svg of svgs) {
        if (isHiddenOrSrOnly(svg)) continue;
        const outerBgRgb = svg.parentElement ? resolve(computeElementBgLayer(svg.parentElement), rootRgb) : rootRgb;
        const svgSt = getComputedStyle(svg);
        const svgOp = isNaN(parseFloat(svgSt.opacity)) ? 1 : parseFloat(svgSt.opacity);
        const svgSelfBg = makeLayer(parseColor(svgSt.backgroundColor));
        const shapes = [...svg.querySelectorAll("rect, circle, ellipse, polygon")];
        const texts = [...svg.querySelectorAll("text")];

        for (const txt of texts) {
            if (isHiddenOrSrOnly(txt)) continue;
            const label = (txt.textContent || "").trim();
            if (!label) continue;
            const txtSt = getComputedStyle(txt);
            const fillRgba = parseColor(txtSt.fill);
            if (!fillRgba || fillRgba[3] === 0) continue;

            const fillOp = isNaN(parseFloat(txtSt.fillOpacity)) ? 1 : parseFloat(txtSt.fillOpacity);
            let txtOp = isNaN(parseFloat(txtSt.opacity)) ? 1 : parseFloat(txtSt.opacity);
            let gCur = txt.parentElement;
            while (gCur && gCur !== svg) {
                const gSt = getComputedStyle(gCur);
                const gOp = parseFloat(gSt.opacity);
                if (!isNaN(gOp)) txtOp *= gOp;
                gCur = gCur.parentElement;
            }
            const effectiveFill = [fillRgba[0], fillRgba[1], fillRgba[2], clamp01(fillRgba[3] * fillOp * txtOp)];
            const txtRect = txt.getBoundingClientRect();
            const cx = txtRect.left + txtRect.width / 2;
            const cy = txtRect.top + txtRect.height / 2;

            let bgInsideSvg = svgSelfBg;
            for (const sh of shapes) {
                const pos = sh.compareDocumentPosition(txt);
                if (!(pos & Node.DOCUMENT_POSITION_FOLLOWING)) continue;
                const shSt = getComputedStyle(sh);
                if (shSt.display === "none" || shSt.visibility === "hidden") continue;
                const shFill = parseColor(shSt.fill);
                if (!shFill || shFill[3] === 0) continue;
                const shRect = sh.getBoundingClientRect();
                if (shRect.width <= 0 || shRect.height <= 0) continue;
                if (cx >= shRect.left - 1 && cx <= shRect.right + 1 && cy >= shRect.top - 1 && cy <= shRect.bottom + 1) {
                    const shFillOp = isNaN(parseFloat(shSt.fillOpacity)) ? 1 : parseFloat(shSt.fillOpacity);
                    const shOp = isNaN(parseFloat(shSt.opacity)) ? 1 : parseFloat(shSt.opacity);
                    const shLayer = makeLayer([shFill[0], shFill[1], shFill[2], clamp01(shFill[3] * shFillOp * shOp)]);
                    bgInsideSvg = compose(shLayer, bgInsideSvg);
                }
            }

            const fgInsideSvg = compose(makeLayer(effectiveFill), bgInsideSvg);
            const finalBgRgb = resolve(applyOpacity(bgInsideSvg, svgOp), outerBgRgb);
            const finalFgRgb = resolve(applyOpacity(fgInsideSvg, svgOp), outerBgRgb);
            const ratio = contrastRatio(finalFgRgb, finalBgRgb);
            const minRatio = isLargeText(txtSt) ? 3.0 : 4.5;
            if (ratio < minRatio) {
                failures.push({
                    kind: "svg-text",
                    tag: "svg text",
                    id: svg.id || txt.id || "",
                    cls: String(txt.getAttribute("class") || "").slice(0, 48),
                    text: label.slice(0, 40),
                    ratio: Number(ratio.toFixed(2)),
                    min: minRatio,
                    fg: rgbStr(finalFgRgb),
                    bg: rgbStr(finalBgRgb)
                });
            }
        }
    }

    return { error: null, failures };
}"""


class Track23Handler(http.server.SimpleHTTPRequestHandler):
    """Serves workspace files plus synthetic sandboxed-iframe host pages."""

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/__sandbox_src__/"):
            slug = parsed.path[len("/__sandbox_src__/") :]
            entry = next((e for e in ENTRYPOINTS if e.slug == slug), None)
            if entry is not None:
                body = (
                    "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
                    "<link rel='icon' href='data:,'>"
                    "<title>Sandbox Src Host</title>"
                    "<style>html,body{margin:0;padding:0;width:100%;height:100%;}"
                    "iframe{width:100%;height:100vh;border:0;display:block;}</style>"
                    "</head><body>"
                    f"<iframe id='sandboxFrame' sandbox='allow-scripts allow-forms allow-popups' src='/{entry.rel_path}'></iframe>"
                    "</body></html>"
                ).encode("utf-8")
                self._send_html(body)
                return

        if parsed.path.startswith("/__sandbox_srcdoc__/"):
            slug = parsed.path[len("/__sandbox_srcdoc__/") :]
            entry = next((e for e in ENTRYPOINTS if e.slug == slug), None)
            if entry is not None:
                embed_html = (PROJECT_ROOT / entry.rel_path).read_text(encoding="utf-8")
                escaped = html.escape(embed_html, quote=True)
                body = (
                    "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
                    "<link rel='icon' href='data:,'>"
                    "<title>Sandbox Srcdoc Host</title>"
                    "<style>html,body{margin:0;padding:0;width:100%;height:100%;}"
                    "iframe{width:100%;height:100vh;border:0;display:block;}</style>"
                    "</head><body>"
                    f"<iframe id='sandboxFrame' sandbox='allow-scripts allow-forms allow-popups' srcdoc=\"{escaped}\"></iframe>"
                    "</body></html>"
                ).encode("utf-8")
                self._send_html(body)
                return

        super().do_GET()

    def _send_html(self, body: bytes) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def start_server() -> tuple[ThreadingHTTPServer, threading.Thread, str]:
    handler = functools.partial(Track23Handler, directory=str(PROJECT_ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, f"http://127.0.0.1:{port}"


def settle_transitions(target: Any) -> None:
    target.evaluate(
        """() => {
            const finite = document.getAnimations ? document.getAnimations().filter((a) => {
                try {
                    const t = a.effect && a.effect.getComputedTiming ? a.effect.getComputedTiming() : null;
                    return !t || Number.isFinite(t.iterations);
                } catch (_e) {
                    return true;
                }
            }) : [];
            return Promise.race([
                Promise.all(finite.map((a) => a.finished.catch(() => {}))),
                new Promise((r) => setTimeout(r, 400))
            ]).then(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
        }"""
    )


def apply_theme(target: Any, theme: str, label: str, failures: list[str]) -> None:
    current = target.evaluate("() => (document.body && document.body.getAttribute('data-theme')) || ''")
    if current == theme:
        settle_transitions(target)
        return
    btn = target.locator("#themeToggle").first
    if btn.count() > 0 and btn.is_visible():
        btn.click()
        settle_transitions(target)
        after = target.evaluate("() => (document.body && document.body.getAttribute('data-theme')) || ''")
        if after == theme:
            return
    ok = target.evaluate(
        """(t) => {
            if (window.ZoeTheme && typeof window.ZoeTheme.apply === 'function') {
                window.ZoeTheme.apply(t);
                return true;
            }
            if (document.body) {
                document.body.setAttribute('data-theme', t);
                return true;
            }
            return false;
        }""",
        theme,
    )
    settle_transitions(target)
    after = target.evaluate("() => (document.body && document.body.getAttribute('data-theme')) || ''")
    if not ok or after != theme:
        failures.append(f"{label}: failed to switch theme to {theme!r} (got {after!r})")


def check_wcag_contrast(target: Any, label: str, theme: str, failures: list[str], root_selector: str | None = None) -> None:
    settle_transitions(target)
    res = target.evaluate(WCAG_CONTRAST_JS, root_selector)
    if res.get("error"):
        failures.append(f"{label} ({theme}): contrast error: {res['error']}")
        return
    bad = res.get("failures") or []
    if bad:
        preview = "; ".join(
            f"{item['kind']} <{item['tag']}#{item['id']}> '{item['text']}' {item['ratio']}:1 (<{item['min']}:1) fg={item['fg']} bg={item['bg']}"
            for item in bad[:5]
        )
        failures.append(f"{label} ({theme}): {len(bad)} WCAG AA contrast failure(s): {preview}")


def check_dom_invariants(target: Any, entry: EntrypointSpec, label: str, failures: list[str]) -> None:
    diag = target.evaluate(
        """(isR2) => {
            const docEl = document.documentElement;
            const body = document.body;
            const docOverflow = docEl.scrollWidth > window.innerWidth + 1;
            const bodyOverflow = body ? (body.scrollWidth > window.innerWidth + 1) : false;

            const h1Count = document.querySelectorAll('h1').length;
            const h2Count = document.querySelectorAll('h2').length;

            const themeAttr = body ? body.getAttribute('data-theme') : null;
            const toggle = document.getElementById('themeToggle');
            const togglePressed = toggle ? toggle.getAttribute('aria-pressed') : null;
            const hasZoeTheme = Boolean(
                window.ZoeTheme &&
                typeof window.ZoeTheme.get === 'function' &&
                typeof window.ZoeTheme.apply === 'function' &&
                typeof window.ZoeTheme.sync === 'function'
            );

            const badTargets = [];
            for (const el of document.querySelectorAll('.zs-btn-primary, #themeToggle, [role="tab"]')) {
                const st = getComputedStyle(el);
                if (st.display === 'none' || st.visibility === 'hidden' || el.closest('[hidden]')) continue;
                const rect = el.getBoundingClientRect();
                if (rect.width <= 0 || rect.height <= 0) continue;
                if (rect.height < 43.5) {
                    badTargets.push({
                        id: el.id || '',
                        cls: String(el.className || '').slice(0, 32),
                        text: (el.innerText || '').trim().slice(0, 28),
                        h: Number(rect.height.toFixed(1))
                    });
                }
            }

            const ruleOfOneViolations = [];
            if (isR2) {
                for (const sec of document.querySelectorAll('main > section, main > header')) {
                    const visPrimaries = [...sec.querySelectorAll('.zs-btn-primary')].filter((b) => {
                        const st = getComputedStyle(b);
                        return st.display !== 'none' && st.visibility !== 'hidden' && !b.closest('[hidden]');
                    });
                    if (visPrimaries.length > 1) {
                        ruleOfOneViolations.push(`${sec.id || sec.tagName}:${visPrimaries.length}`);
                    }
                }
            }

            const measureCanvas = document.createElement('canvas');
            const measureCtx = measureCanvas.getContext('2d');
            const measureChPx = (st, fontSize) => {
                if (measureCtx) {
                    measureCtx.font = st.font || `${st.fontWeight} ${fontSize}px ${st.fontFamily}`;
                    const w = measureCtx.measureText('0').width;
                    if (w > 0) return w;
                }
                return fontSize * 0.56;
            };

            const badLineHeight = [];
            const wideProse = [];
            const proseCandidates = new Set([
                ...document.querySelectorAll('.zs-lead, .zs-hero-sub, .prose-lead, .prose-body, .zs-prose, main p')
            ]);
            for (const el of proseCandidates) {
                const st = getComputedStyle(el);
                if (st.display === 'none' || st.visibility === 'hidden' || el.closest('[hidden]')) continue;
                const txt = (el.textContent || '').trim();
                const isExplicitProse = el.classList && (
                    el.classList.contains('zs-lead') ||
                    el.classList.contains('zs-hero-sub') ||
                    el.classList.contains('prose-lead') ||
                    el.classList.contains('prose-body') ||
                    el.classList.contains('zs-prose')
                );
                if (!isExplicitProse && txt.length < 80) continue;
                const rect = el.getBoundingClientRect();
                if (rect.width <= 0 || rect.height <= 0) continue;
                const fontSize = parseFloat(st.fontSize) || 16;
                const lineH = parseFloat(st.lineHeight);
                if (!isNaN(lineH) && fontSize > 0) {
                    const ratio = lineH / fontSize;
                    if (ratio < 1.48 || ratio > 1.75) {
                        badLineHeight.push({ cls: String(el.className || el.tagName).slice(0, 32), ratio: Number(ratio.toFixed(2)) });
                    }
                }
                const chPx = measureChPx(st, fontSize);
                const limitPx = 75 * chPx + 2.0;
                if (rect.width > limitPx) {
                    wideProse.push({
                        cls: String(el.className || el.tagName).slice(0, 32),
                        w: Math.round(rect.width),
                        limit: Math.round(limitPx)
                    });
                }
            }

            const bodyText = body ? body.innerText : '';
            const relAttrs = [];
            const offBundleLinks = [];
            for (const el of document.querySelectorAll('[src], [href]')) {
                for (const attr of ['src', 'href']) {
                    const val = el.getAttribute(attr);
                    if (!val) continue;
                    if (val.startsWith('./') || val.startsWith('../')) {
                        relAttrs.push({ tag: el.tagName.toLowerCase(), attr, val });
                    }
                    if (el.tagName === 'A' && attr === 'href' && val.startsWith('../')) {
                        offBundleLinks.push(val);
                    }
                }
            }

            const brokenImgs = [];
            for (const img of document.querySelectorAll('img')) {
                const st = getComputedStyle(img);
                if (st.display === 'none' || st.visibility === 'hidden') continue;
                if (!img.complete || img.naturalWidth <= 0) {
                    brokenImgs.push(img.getAttribute('src') || '<no-src>');
                }
            }

            return {
                docScrollWidth: docEl.scrollWidth,
                bodyScrollWidth: body ? body.scrollWidth : 0,
                innerWidth: window.innerWidth,
                docOverflow,
                bodyOverflow,
                h1Count,
                h2Count,
                themeAttr,
                toggleExists: Boolean(toggle),
                togglePressed,
                hasZoeTheme,
                badTargets,
                ruleOfOneViolations,
                badLineHeight,
                wideProse,
                bodyText,
                relAttrs,
                offBundleLinks,
                brokenImgs
            };
        }""",
        entry.kind == "r2",
    )

    if diag["docOverflow"] or diag["bodyOverflow"]:
        failures.append(
            f"{label}: horizontal overflow (doc={diag['docScrollWidth']}, body={diag['bodyScrollWidth']}, vw={diag['innerWidth']})"
        )
    if diag["h1Count"] != 1:
        failures.append(f"{label}: expected strictly 1 <h1>, found {diag['h1Count']}")
    if diag["h2Count"] < 1:
        failures.append(f"{label}: expected >= 1 <h2>, found {diag['h2Count']}")
    if diag["themeAttr"] not in ("nocturnal", "vellum"):
        failures.append(f"{label}: invalid body[data-theme]={diag['themeAttr']!r}")
    if not diag["toggleExists"] or diag["togglePressed"] not in ("true", "false"):
        failures.append(f"{label}: #themeToggle missing or invalid aria-pressed={diag['togglePressed']!r}")
    if not diag["hasZoeTheme"]:
        failures.append(f"{label}: window.ZoeTheme (get/apply/sync) missing")
    if diag["badTargets"]:
        failures.append(f"{label}: interactive hit target height < 44px: {diag['badTargets'][:5]}")
    if diag["ruleOfOneViolations"]:
        failures.append(f"{label}: Rule-of-One .zs-btn-primary violation: {diag['ruleOfOneViolations']}")
    if diag["badLineHeight"]:
        failures.append(f"{label}: prose line-height outside 1.5-1.7: {diag['badLineHeight'][:4]}")
    if diag["wideProse"]:
        failures.append(f"{label}: prose measure > 75ch: {diag['wideProse'][:4]}")
    if diag["brokenImgs"]:
        failures.append(f"{label}: broken images: {diag['brokenImgs']}")

    for inv in CONSTITUTIONAL_INVARIANTS:
        if inv not in diag["bodyText"]:
            failures.append(f"{label}: missing visible constitutional invariant {inv}")

    if entry.is_embed:
        if diag["relAttrs"]:
            failures.append(f"{label}: R4 embed contains relative ./ or ../ attrs: {diag['relAttrs'][:5]}")
    else:
        for href in diag["offBundleLinks"]:
            if not re.match(r"^\.\./(?:[a-z0-9-]+/)?index\.html(?:[?#].*)?$", href, re.IGNORECASE):
                failures.append(f"{label}: unexpected ../ off-bundle <a href>: {href!r}")


def verify_theme_toggle_click(target: Any, label: str, failures: list[str]) -> None:
    btn = target.locator("#themeToggle").first
    if btn.count() < 1 or not btn.is_visible():
        failures.append(f"{label}: #themeToggle not visible for click test")
        return
    init_theme = target.evaluate("() => document.body.getAttribute('data-theme')")
    expected_next = "vellum" if init_theme == "nocturnal" else "nocturnal"
    btn.click()
    settle_transitions(target)
    toggled = target.evaluate("() => document.body.getAttribute('data-theme')")
    if toggled != expected_next:
        failures.append(f"{label}: #themeToggle click did not switch {init_theme}->{expected_next} (got {toggled})")
    btn.click()
    settle_transitions(target)
    restored = target.evaluate("() => document.body.getAttribute('data-theme')")
    if restored != init_theme:
        failures.append(f"{label}: second #themeToggle click did not restore {init_theme} (got {restored})")


def audit_r2_interactions(target: Any, label: str, failures: list[str]) -> None:
    # 1. Answer / Ask / Abstain Explorer
    for kw in ("Ask", "Abstain", "Answer"):
        btn = target.locator("button", has_text=re.compile(rf"\b{kw}\b", re.IGNORECASE)).first
        if btn.count() > 0 and btn.is_visible():
            btn.click()
            target.wait_for_timeout(60)

    # 2. Papers Archive: search, category filter, and modal open/close
    search_inp = target.locator("input[type='search'], input[placeholder*='Search' i]").first
    if search_inp.count() < 1:
        failures.append(f"{label}: missing Research Universe papers search input")
    else:
        search_inp.fill("Swellmark")
        target.wait_for_timeout(80)
        search_inp.fill("")
        target.wait_for_timeout(60)

    filter_btns = target.locator("button", has_text=re.compile(r"Binary Security|Foundational Theory", re.IGNORECASE))
    if filter_btns.count() < 1:
        failures.append(f"{label}: missing Research Universe category filter button")
    else:
        filter_btns.first.click()
        target.wait_for_timeout(60)
        all_btn = target.locator("button", has_text=re.compile(r"^All\b", re.IGNORECASE)).first
        if all_btn.count() > 0:
            all_btn.click()
            target.wait_for_timeout(60)

    # Open paper detail modal (#paperModal) if trigger exists
    paper_trigger = target.locator("button[data-paper-id], button:has-text('Inspect'), button:has-text('View Summary')").first
    modal = target.locator("#paperModal, [role='dialog']").first
    if paper_trigger.count() > 0 and paper_trigger.is_visible():
        paper_trigger.click()
        target.wait_for_timeout(100)
        if modal.count() > 0 and not modal.is_visible():
            failures.append(f"{label}: clicking paper card did not open #paperModal")
        close_btn = modal.locator("button:has-text('Close'), button[aria-label*='Close' i], .modal-close").first
        if close_btn.count() > 0 and close_btn.is_visible():
            close_btn.click()
            target.wait_for_timeout(80)

    # 3. 9 Sisters Honeycomb SVG interactive node (never match nav logo <a href="../index.html"> polygons)
    sister_nodes = target.locator("#honeycombSvg [data-sister-id], #honeycombSvg [role='button'], svg [data-sister], svg [data-sister-id]")
    if sister_nodes.count() < 9:
        failures.append(f"{label}: expected >= 9 interactive sister nodes in Honeycomb SVG, got {sister_nodes.count()}")
    else:
        for i in range(min(sister_nodes.count(), 3)):
            node = sister_nodes.nth(i)
            if node.is_visible():
                node.click()
                target.wait_for_timeout(60)
                break


def audit_r3_interactions(target: Any, label: str, failures: list[str]) -> None:
    tabs = target.locator("[role='tab']")
    tab_count = tabs.count()
    if tab_count != 7:
        failures.append(f"{label}: expected 7 workbench [role='tab'] buttons, got {tab_count}")
        return

    wcag_tab_indices = {0, 2, 4, 6}

    for idx in range(tab_count):
        tab = tabs.nth(idx)
        tab.click()
        target.wait_for_timeout(80)
        selected = tab.get_attribute("aria-selected")
        if selected != "true":
            failures.append(f"{label}: tab[{idx}] did not set aria-selected='true' on click (got {selected!r})")

        panel_id = tab.get_attribute("aria-controls") or ""
        if not panel_id:
            failures.append(f"{label}: tab[{idx}] missing aria-controls attribute")
        else:
            panel = target.locator(f"#{panel_id}")
            if panel.count() != 1 or not panel.is_visible():
                failures.append(f"{label}: target tabpanel #{panel_id} not visible after clicking tab[{idx}]")

        overflow = target.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 1")
        if overflow:
            failures.append(f"{label}: horizontal overflow after switching to tab[{idx}]")

        # Tab 1 (index 0): Preset deliberation, #btnSendZoe, and Voice & Hype Linter
        if idx == 0:
            presets = target.locator(".zoe-preset-btn")
            chat_log = target.locator("#zoeChatLog")
            send_btn = target.locator("#btnSendZoe")
            prompt_inp = target.locator("#zoePromptInput")
            if presets.count() < 1 or chat_log.count() != 1 or send_btn.count() != 1 or prompt_inp.count() != 1:
                failures.append(f"{label}: Tab 1 missing .zoe-preset-btn, #zoeChatLog, #zoePromptInput, or #btnSendZoe")
            else:
                before_chat = chat_log.inner_text()
                presets.nth(min(2, presets.count() - 1)).click()
                target.wait_for_timeout(80)
                after_preset_chat = chat_log.inner_text()
                if after_preset_chat == before_chat:
                    failures.append(f"{label}: clicking .zoe-preset-btn did not update #zoeChatLog")
                prompt_inp.fill("Explore qualitative cadence balance in the Atelier.")
                send_btn.click()
                target.wait_for_timeout(80)
                after_send_chat = chat_log.inner_text()
                if after_send_chat == after_preset_chat:
                    failures.append(f"{label}: clicking #btnSendZoe did not update #zoeChatLog")

            linter_btn = target.locator("#btnRunLinter")
            linter_out = target.locator("#linterOutput")
            linter_badge = target.locator("#linterStatusBadge")
            if linter_btn.count() != 1 or linter_out.count() != 1 or linter_badge.count() != 1:
                failures.append(f"{label}: Tab 1 missing #btnRunLinter, #linterOutput, or #linterStatusBadge")
            else:
                linter_btn.click()
                target.wait_for_timeout(80)
                if not (linter_out.inner_text() or "").strip() or not (linter_badge.inner_text() or "").strip():
                    failures.append(f"{label}: #btnRunLinter did not populate #linterOutput / #linterStatusBadge")

        # Tab 3 (index 2): Playable #view-autonomy #draughtsCanvas move & #judgeRefereeLog
        if idx == 2:
            reset_btn = target.locator("#btnDraughtsReset")
            if reset_btn.count() == 1 and reset_btn.is_visible():
                reset_btn.click()
                target.wait_for_timeout(60)
            canvas = target.locator("#view-autonomy #draughtsCanvas")
            judge_log = target.locator("#judgeRefereeLog")
            if canvas.count() != 1 or not canvas.is_visible() or judge_log.count() != 1:
                failures.append(f"{label}: Tab 3 missing visible #view-autonomy #draughtsCanvas or #judgeRefereeLog")
            else:
                box = canvas.bounding_box()
                if not box or box["width"] <= 0 or box["height"] <= 0:
                    failures.append(f"{label}: #view-autonomy #draughtsCanvas has invalid bounding box")
                else:
                    before_judge = judge_log.inner_text()
                    sq_w = box["width"] / 8.0
                    sq_h = box["height"] / 8.0
                    # Select Teal piece at (row=5, col=2) and move to legal empty dark square (row=4, col=3)
                    canvas.click(position={"x": 2.5 * sq_w, "y": 5.5 * sq_h})
                    target.wait_for_timeout(60)
                    canvas.click(position={"x": 3.5 * sq_w, "y": 4.5 * sq_h})
                    target.wait_for_timeout(360)
                    after_judge = judge_log.inner_text()
                    if after_judge == before_judge or "(5,2) -> (4,3)" not in after_judge:
                        failures.append(f"{label}: Draughts move (5,2)->(4,3) did not update #judgeRefereeLog (got {after_judge!r})")

        # Tab 5 (index 4): #btnToggleSm124 on #main-content, #btnCompileGemIr, and #btnStateVault modal
        if idx == 4:
            sm_btn = target.locator("#btnToggleSm124")
            main_el = target.locator("#main-content")
            if sm_btn.count() != 1 or not sm_btn.is_visible() or main_el.count() != 1:
                failures.append(f"{label}: Tab 5 missing #btnToggleSm124 or #main-content")
            else:
                sm_btn.click()
                target.wait_for_timeout(60)
                cls_on = main_el.get_attribute("class") or ""
                if "sm124-filter" not in cls_on:
                    failures.append(f"{label}: #btnToggleSm124 did not add sm124-filter to #main-content (class={cls_on!r})")
                sm_btn.click()
                target.wait_for_timeout(60)
                cls_off = main_el.get_attribute("class") or ""
                if "sm124-filter" in cls_off:
                    failures.append(f"{label}: second #btnToggleSm124 click did not remove sm124-filter from #main-content")

            gem_btn = target.locator("#btnCompileGemIr")
            gem_svg = target.locator("#gemIrSvg")
            if gem_btn.count() != 1 or not gem_btn.is_visible() or gem_svg.count() != 1:
                failures.append(f"{label}: Tab 5 missing #btnCompileGemIr or #gemIrSvg")
            else:
                gem_btn.click()
                target.wait_for_timeout(80)
                svg_kids = target.evaluate("() => { const s = document.getElementById('gemIrSvg'); return s ? s.children.length : 0; }")
                if svg_kids < 1:
                    failures.append(f"{label}: #btnCompileGemIr produced empty #gemIrSvg")

            vault_btn = target.locator("#btnStateVault")
            studio_modal = target.locator("#studioModal")
            close_modal = target.locator("#btnCloseStudioModal")
            if vault_btn.count() != 1 or not vault_btn.is_visible() or studio_modal.count() != 1 or close_modal.count() != 1:
                failures.append(f"{label}: missing #btnStateVault, #studioModal, or #btnCloseStudioModal")
            else:
                vault_btn.click()
                target.wait_for_timeout(80)
                if not studio_modal.is_visible():
                    failures.append(f"{label}: #btnStateVault did not open #studioModal")
                else:
                    close_modal.click()
                    target.wait_for_timeout(60)
                    if studio_modal.is_visible():
                        failures.append(f"{label}: #btnCloseStudioModal did not close #studioModal")

        # Tab 6 (index 5): AZA Shell proof-packet in #ptyInput / #ptyCmdInput -> #ptyOutput contains [PROOF PACKET]
        if idx == 5:
            term_input = target.locator("#ptyInput, #ptyCmdInput").first
            pty_out = target.locator("#ptyOutput")
            if term_input.count() < 1 or not term_input.is_visible() or pty_out.count() != 1:
                failures.append(f"{label}: Tab 6 missing visible #ptyInput/#ptyCmdInput or #ptyOutput")
            else:
                term_input.fill("proof-packet")
                term_input.press("Enter")
                target.wait_for_timeout(100)
                out_txt = pty_out.inner_text() or ""
                if "[PROOF PACKET]" not in out_txt:
                    failures.append(f"{label}: proof-packet command did not produce [PROOF PACKET] in #ptyOutput")

        # Tab 7 (index 6): 8-check selftest gauntlet via #btnRunSelftest (never silently skip)
        if idx == 6:
            gauntlet_btn = target.locator("#btnRunSelftest")
            if gauntlet_btn.count() != 1 or not gauntlet_btn.is_visible():
                failures.append(f"{label}: Tab 7 missing visible #btnRunSelftest")
            else:
                gauntlet_btn.click()
                target.wait_for_timeout(100)
                st_out = target.locator("#selftestOutput, #selftestTableBody")
                if st_out.count() < 1:
                    failures.append(f"{label}: Tab 7 missing #selftestOutput / #selftestTableBody")
                else:
                    rows = target.locator("#selftestTableBody tr")
                    if rows.count() != 8:
                        failures.append(f"{label}: #btnRunSelftest expected 8 rows in #selftestTableBody, got {rows.count()}")
                    else:
                        pass_count = target.locator("#selftestTableBody tr", has_text="PASS").count()
                        if pass_count != 8:
                            failures.append(f"{label}: #btnRunSelftest expected 8 PASS checks, got {pass_count}")

        if idx in wcag_tab_indices and panel_id:
            for theme in ("nocturnal", "vellum"):
                apply_theme(target, theme, f"{label}:tab{idx+1}", failures)
                check_wcag_contrast(target, f"{label}:tab{idx+1}", theme, failures, root_selector=f"#{panel_id}")
            apply_theme(target, "nocturnal", f"{label}:tab{idx+1}", failures)

    # Return cleanly to Tab 1
    tabs.nth(0).click()
    target.wait_for_timeout(60)


def attach_listeners(page: Any, base_url: str | None) -> dict[str, list[str]]:
    logs: dict[str, list[str]] = {
        "console_errors": [],
        "page_errors": [],
        "http_errors": [],
        "failed_requests": [],
        "external_requests": [],
    }

    def on_console(msg: Any) -> None:
        txt = msg.text or ""
        if msg.type == "error" or "Content Security Policy" in txt or "securitypolicyviolation" in txt.lower():
            logs["console_errors"].append(f"[{msg.type}] {txt}")

    def on_request(req: Any) -> None:
        u = req.url
        if u.startswith(("about:", "data:", "blob:", "file://")):
            return
        if base_url and u.startswith(base_url):
            return
        logs["external_requests"].append(u)

    page.on("console", on_console)
    page.on("pageerror", lambda err: logs["page_errors"].append(str(err)))
    page.on("response", lambda resp: logs["http_errors"].append(f"{resp.status} {resp.url}") if resp.status >= 400 else None)
    page.on("requestfailed", lambda req: logs["failed_requests"].append(f"{req.url}: {req.failure}"))
    page.on("request", on_request)
    return logs


def make_context(browser: Any, vp_w: int, vp_h: int) -> Any:
    ctx = browser.new_context(viewport={"width": vp_w, "height": vp_h})
    ctx.add_init_script(
        """() => {
            window.__cspViolations = [];
            document.addEventListener('securitypolicyviolation', (ev) => {
                window.__cspViolations.push({
                    violatedDirective: ev.violatedDirective,
                    blockedURI: ev.blockedURI
                });
            });
        }"""
    )
    return ctx


def run_single_audit(
    browser: Any,
    entry: EntrypointSpec,
    mode: str,
    url: str,
    base_url: str | None,
    vp_name: str,
    vp_w: int,
    vp_h: int,
    capture_screenshots: bool,
) -> list[str]:
    failures: list[str] = []
    label = f"[{mode} {vp_name}] {entry.rel_path}"
    ctx = make_context(browser, vp_w, vp_h)
    page = ctx.new_page()
    logs = attach_listeners(page, base_url)

    try:
        page.goto(url, wait_until="load", timeout=30000)
        page.wait_for_timeout(150)

        if mode.startswith("sandbox"):
            handle = page.locator("#sandboxFrame").element_handle()
            if handle is None:
                return [f"{label}: missing #sandboxFrame"]
            target = handle.content_frame()
            if target is None:
                return [f"{label}: unable to attach to sandboxed iframe content_frame"]
        else:
            target = page

        check_dom_invariants(target, entry, label, failures)

        for theme in ("nocturnal", "vellum"):
            apply_theme(target, theme, label, failures)
            check_wcag_contrast(target, label, theme, failures)
            if capture_screenshots and not mode.startswith("sandbox"):
                page.evaluate("() => window.scrollTo({ top: 0, behavior: 'instant' })")
                page.wait_for_timeout(120)
                shot_path = SCREENSHOTS_DIR / f"{vp_name}_{entry.slug}_{theme}.png"
                page.screenshot(path=str(shot_path), full_page=True)

        apply_theme(target, "nocturnal", label, failures)

        if vp_name == "desktop":
            verify_theme_toggle_click(target, label, failures)
            if entry.kind == "r2":
                audit_r2_interactions(target, label, failures)
            else:
                audit_r3_interactions(target, label, failures)

        csp_violations = target.evaluate("() => window.__cspViolations || []")
        if csp_violations:
            failures.append(f"{label}: securitypolicyviolation events: {csp_violations}")
        if logs["console_errors"]:
            failures.append(f"{label}: console errors: {logs['console_errors']}")
        if logs["page_errors"]:
            failures.append(f"{label}: page errors: {logs['page_errors']}")
        if logs["http_errors"]:
            failures.append(f"{label}: HTTP >=400 errors: {logs['http_errors']}")
        if logs["failed_requests"]:
            failures.append(f"{label}: failed requests: {logs['failed_requests']}")
        if logs["external_requests"]:
            failures.append(f"{label}: external network requests: {logs['external_requests']}")
    finally:
        ctx.close()

    return failures


def main() -> int:
    if not Path(CHROME_PATH).exists():
        print(f"ERROR: Chrome executable not found at {CHROME_PATH}", file=sys.stderr)
        return 2

    missing = [e.rel_path for e in ENTRYPOINTS if not (PROJECT_ROOT / e.rel_path).is_file()]
    if missing:
        print(f"ERROR: Missing HTML entrypoints: {missing}", file=sys.stderr)
        return 1

    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    server, _thread, base_url = start_server()
    all_failures: list[str] = []
    total_runs = 0

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=CHROME_PATH,
                headless=True,
                args=CHROME_ARGS,
            )
            try:
                for entry in ENTRYPOINTS:
                    http_url = f"{base_url}/{entry.rel_path}"
                    file_url = (PROJECT_ROOT / entry.rel_path).resolve().as_uri()
                    sandbox_mode = "sandbox-srcdoc" if entry.is_embed else "sandbox-src"
                    sandbox_url = (
                        f"{base_url}/__sandbox_srcdoc__/{entry.slug}"
                        if entry.is_embed
                        else f"{base_url}/__sandbox_src__/{entry.slug}"
                    )

                    runs = (
                        ("http", http_url, True),
                        ("file://", file_url, False),
                        (sandbox_mode, sandbox_url, False),
                    )
                    for mode, target_url, do_shots in runs:
                        for vp_name, vp_w, vp_h in VIEWPORTS:
                            total_runs += 1
                            run_failures = run_single_audit(
                                browser=browser,
                                entry=entry,
                                mode=mode,
                                url=target_url,
                                base_url=base_url,
                                vp_name=vp_name,
                                vp_w=vp_w,
                                vp_h=vp_h,
                                capture_screenshots=do_shots,
                            )
                            status = "FAIL" if run_failures else "PASS"
                            print(f"[{status}] {mode:14s} {vp_name:7s} ({vp_w}x{vp_h}) {entry.rel_path}")
                            all_failures.extend(run_failures)
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()

    if all_failures:
        print("\nFAILURES:")
        for item in all_failures:
            print(f" - {item}")
        return 1

    print(f"\nALL {total_runs} PLAYWRIGHT E2E & SANDBOXED IFRAME AUDITS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
