#!/usr/bin/env python3
"""
Static security, CSP, zero-CDN, zero-inline, hygiene, and constitutional audit
for `port_bundle/` (plus raw U+2014 em-dash check on `src/main.js`).
"""

from __future__ import annotations

from pathlib import Path
import re

REPO_ROOT = Path(__file__).resolve().parent.parent
PORT_DIR = REPO_ROOT / "port_bundle"

EXPECTED_FILES = {
    "index.html",
    "styles.css",
    "app.js",
    "bandpass_kkt.js",
    "yin_prosody.js",
    "presets.js",
}

EXPECTED_CSP = (
    "default-src 'none'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data:; "
    "font-src 'self'; "
    "connect-src 'none'; "
    "base-uri 'none'; "
    "form-action 'none'"
)

FORBIDDEN_VENDOR_TERMS = (
    "huggingface",
    "smollm",
    "gpt-2",
    "gpt2",
    "whisper",
    "chart.js",
    "chartjs",
    "xenova",
    "onnx-community",
    "pixel",
    "transformers.js",
)

FORBIDDEN_PERSONAL_NAMES = (
    "nicholas",
    "kloster",
)

CONSTITUTIONAL_KEYS = (
    "advisory_only",
    "clinical_action_authorized",
    "cure_claim",
    "wet_lab_validation_required",
    "sentience_claimed",
    "zoe_clone_claimed",
    "l5_agi_qualified",
)


def main() -> int:
    assert PORT_DIR.is_dir(), f"Missing port_bundle directory: {PORT_DIR}"

    actual_files = {p.name for p in PORT_DIR.iterdir()}
    assert actual_files == EXPECTED_FILES, (
        f"port_bundle must contain exact 6 files {sorted(EXPECTED_FILES)}, got {sorted(actual_files)}"
    )
    for fname in EXPECTED_FILES:
        assert (PORT_DIR / fname).is_file(), f"{fname} must be a regular file"

    contents: dict[str, str] = {
        fname: (PORT_DIR / fname).read_text(encoding="utf-8")
        for fname in sorted(EXPECTED_FILES)
    }

    html = contents["index.html"]

    # 1. Exact CSP meta tag (match double-quoted or single-quoted content cleanly)
    csp_match = re.search(
        r'<meta\s+http-equiv=["\']Content-Security-Policy["\']\s+content=(?:"([^"]+)"|\'([^\']+)\')',
        html,
        re.IGNORECASE,
    )
    assert csp_match, "Missing Content-Security-Policy meta tag in port_bundle/index.html"
    raw_csp = csp_match.group(1) if csp_match.group(1) is not None else csp_match.group(2)
    actual_csp = " ".join(raw_csp.split())
    assert actual_csp == EXPECTED_CSP, f"CSP mismatch:\n  got:      {actual_csp}\n  expected: {EXPECTED_CSP}"

    # 2. Classic defer script tags only (NO type="module" for file:// CORS compatibility)
    assert not re.search(r'<script[^>]+type=["\']module["\']', html, re.IGNORECASE), (
        "port_bundle/index.html must not use type='module' (breaks file://)"
    )
    for js_file in ("bandpass_kkt.js", "yin_prosody.js", "presets.js", "app.js"):
        assert re.search(
            rf'<script\s+[^>]*defer[^>]*src=["\']\./{re.escape(js_file)}["\']|<script\s+[^>]*src=["\']\./{re.escape(js_file)}["\'][^>]*defer',
            html,
            re.IGNORECASE,
        ), f"Expected classic <script defer src='./{js_file}'> in port_bundle/index.html"

    # 3. No ES module import/export syntax in port_bundle/*.js
    for js_file in ("app.js", "bandpass_kkt.js", "yin_prosody.js", "presets.js"):
        src = contents[js_file]
        assert not re.search(r"^\s*(import|export)\s+", src, re.MULTILINE), (
            f"{js_file} must not use ES module import/export syntax (breaks file:// classic scripts)"
        )

    # 4. Zero external URLs / CDNs / network / worker calls (SVG XML namespace URI excluded)
    for fname, text in contents.items():
        urls = [u for u in re.findall(r"https?://[^\s\"'<>]+", text, re.IGNORECASE) if u != "http://www.w3.org/2000/svg"]
        assert not urls, f"External URL(s) {urls} found in port_bundle/{fname}"
        assert not re.search(r"@import\b", text, re.IGNORECASE), f"@import found in port_bundle/{fname}"
        assert not re.search(r"\bfetch\s*\(", text), f"fetch() found in port_bundle/{fname}"
        assert not re.search(r"\bnew\s+Worker\s*\(", text), f"new Worker() found in port_bundle/{fname}"
        assert not re.search(r"\bXMLHttpRequest\b", text), f"XMLHttpRequest found in port_bundle/{fname}"

    # 5. Zero <style>, zero style=, zero on*=, zero .style.
    assert not re.search(r"<style\b", html, re.IGNORECASE), "<style> tag forbidden in port_bundle/index.html"
    for fname, text in contents.items():
        if fname.endswith((".html", ".js")):
            assert not re.search(r"\sstyle\s*=", text, re.IGNORECASE), f"Inline style= attribute found in port_bundle/{fname}"
            assert not re.search(r"\son[a-z]+\s*=", text, re.IGNORECASE), f"Inline on*= event handler found in port_bundle/{fname}"
        if fname.endswith(".js"):
            assert ".style." not in text, f".style. property mutation found in port_bundle/{fname}"

    # 6. Zero raw U+2014 em dashes, zero personal names, zero vendor endorsements
    for fname, text in contents.items():
        assert "\u2014" not in text, f"Raw U+2014 em dash found in port_bundle/{fname}"
        low = text.lower()
        for person in FORBIDDEN_PERSONAL_NAMES:
            assert not re.search(rf"\b{re.escape(person)}\b", low), (
                f"Forbidden personal name {person!r} found in port_bundle/{fname}"
            )
        for vendor in FORBIDDEN_VENDOR_TERMS:
            assert vendor not in low, f"Forbidden vendor endorsement {vendor!r} found in port_bundle/{fname}"

    # Also verify src/main.js has zero raw U+2014 em dashes per SPEC.md M1
    main_js = (REPO_ROOT / "src" / "main.js").read_text(encoding="utf-8")
    assert "\u2014" not in main_js, "Raw U+2014 em dash found in src/main.js"

    # 7. Branding & Constitutional invariants present in port_bundle/
    combined = "\n".join(contents.values())
    assert "Zoe Swellmark Poetic Resonance Studio" in html, "Missing studio title/branding in port_bundle/index.html"
    for key in CONSTITUTIONAL_KEYS:
        assert key in combined, f"Missing constitutional invariant key {key!r} in port_bundle/"

    print("[PASS] port_bundle static security, CSP, zero-CDN, zero-inline, hygiene, and constitutional audit passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
