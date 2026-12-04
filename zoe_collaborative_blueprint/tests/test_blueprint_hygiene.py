"""Static hygiene, CSP, byte-sync, constitutional lock, and reference integrity tests."""

from __future__ import annotations

import hashlib
import re
from html.parser import HTMLParser
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REFERENCE_HTML = Path(
    "/home/cowboy/Downloads/one_ruler_across_every_limb_and_era_rehabilitation_autonomy_blueprint.html"
)
REFERENCE_SHA256 = "3bfaf4d78296e2d1fd813d6c79f3972d7e546f74f5513a40746b149285e88f8e"

BLUEPRINT_DIR = PROJECT_ROOT / "blueprint"
PORT_BUNDLE_DIR = PROJECT_ROOT / "port_bundle"
EXPECTED_BUNDLE_FILES = (
    "index.html",
    "styles.css",
    "app.js",
    "voice_engine.js",
    "presets.js",
)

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

CONSTITUTIONAL_FLAGS = (
    "sentience_claimed",
    "zoe_clone_claimed",
    "l5_agi_qualified",
    "advisory_only",
    "clinical_action_authorized",
    "cure_claim",
    "wet_lab_validation_required",
)

FORBIDDEN_NAME_REGEX = re.compile(
    r"\b(?:" + "|".join(["kl" + "oster", "nm" + "k", "nich" + "olas"]) + r")\b",
    re.IGNORECASE,
)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class _HtmlSecurityInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.csp_contents: list[str] = []
        self.style_tags = 0
        self.inline_style_attrs: list[str] = []
        self.event_handler_attrs: list[tuple[str, str]] = []
        self.scripts: list[dict[str, str | bool]] = []
        self.links: list[dict[str, str]] = []
        self.imgs: list[dict[str, str]] = []
        self.in_script = False
        self.current_script_has_src = False
        self.current_script_body: list[str] = []
        self.in_footer = False
        self.footer_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        for k, _v in attrs:
            kl = k.lower()
            if kl == "style":
                self.inline_style_attrs.append(tag_l)
            if kl.startswith("on") and len(kl) > 2:
                self.event_handler_attrs.append((tag_l, kl))

        if tag_l == "meta" and attr_map.get("http-equiv", "").lower() == "content-security-policy":
            self.csp_contents.append(attr_map.get("content", ""))
        elif tag_l == "style":
            self.style_tags += 1
        elif tag_l == "link":
            self.links.append(attr_map)
        elif tag_l == "img":
            self.imgs.append(attr_map)
        elif tag_l == "script":
            self.in_script = True
            self.current_script_has_src = "src" in attr_map and bool(attr_map["src"].strip())
            self.current_script_body = []
            self.scripts.append({"src": attr_map.get("src", ""), "has_src": self.current_script_has_src})
        elif tag_l == "footer":
            self.in_footer = True

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        if tag_l == "script" and self.in_script:
            body = "".join(self.current_script_body).strip()
            self.scripts[-1]["has_body"] = bool(body)
            self.in_script = False
            self.current_script_body = []
        elif tag_l == "footer":
            self.in_footer = False

    def handle_data(self, data: str) -> None:
        if self.in_script:
            self.current_script_body.append(data)
        if self.in_footer:
            self.footer_text.append(data)


def test_reference_html_unchanged_sha256() -> None:
    assert REFERENCE_HTML.is_file(), f"Missing read-only reference file: {REFERENCE_HTML}"
    assert _sha256_file(REFERENCE_HTML) == REFERENCE_SHA256


def test_blueprint_and_port_bundle_byte_sync_and_voice_engine_sync() -> None:
    assert BLUEPRINT_DIR.is_dir(), "Missing blueprint/ directory"
    assert PORT_BUNDLE_DIR.is_dir(), "Missing port_bundle/ directory"

    bp_files = sorted(p.name for p in BLUEPRINT_DIR.iterdir() if p.is_file())
    pb_files = sorted(p.name for p in PORT_BUNDLE_DIR.iterdir() if p.is_file())
    expected = sorted(EXPECTED_BUNDLE_FILES)

    assert bp_files == expected, f"Unexpected blueprint/ files: {bp_files}"
    assert pb_files == expected, f"Unexpected port_bundle/ files: {pb_files}"

    for fname in EXPECTED_BUNDLE_FILES:
        bp_hash = _sha256_file(BLUEPRINT_DIR / fname)
        pb_hash = _sha256_file(PORT_BUNDLE_DIR / fname)
        assert bp_hash == pb_hash, f"Byte-sync mismatch between blueprint/{fname} and port_bundle/{fname}"

    js_master_hash = _sha256_file(PROJECT_ROOT / "js" / "voice_engine.js")
    assert js_master_hash == _sha256_file(BLUEPRINT_DIR / "voice_engine.js")
    assert js_master_hash == _sha256_file(PORT_BUNDLE_DIR / "voice_engine.js")


def test_strict_csp_zero_cdn_zero_inline_and_embedded_images() -> None:
    for folder in (BLUEPRINT_DIR, PORT_BUNDLE_DIR):
        html_path = folder / "index.html"
        raw_html = html_path.read_text(encoding="utf-8")

        inspector = _HtmlSecurityInspector()
        inspector.feed(raw_html)
        inspector.close()

        assert inspector.csp_contents == [EXPECTED_CSP], f"CSP mismatch in {html_path}"
        assert inspector.style_tags == 0, f"Found inline <style> tag in {html_path}"
        assert inspector.inline_style_attrs == [], f"Found style= attrs in {html_path}"
        assert inspector.event_handler_attrs == [], f"Found on*= attrs in {html_path}"

        assert len(inspector.scripts) >= 3
        for sc in inspector.scripts:
            assert sc["has_src"] is True, f"Script missing src in {html_path}: {sc}"
            assert sc.get("has_body") is False, f"Inline script body found in {html_path}: {sc}"
            src = str(sc["src"])
            assert not src.startswith(("http://", "https://", "//"))

        for lnk in inspector.links:
            rel = lnk.get("rel", "").lower()
            href = lnk.get("href", "")
            assert rel != "preconnect", f"External preconnect link found in {html_path}"
            assert not href.startswith(("http://", "https://", "//"))

        data_jpegs = [img for img in inspector.imgs if img.get("src", "").startswith("data:image/jpeg;base64,")]
        assert len(data_jpegs) >= 2, f"Expected >= 2 embedded base64 JPEG schematics in {html_path}"
        for img in inspector.imgs:
            assert img.get("alt", "").strip(), f"Image missing descriptive alt text in {html_path}"

        footer_joined = " ".join(inspector.footer_text)
        for flag in CONSTITUTIONAL_FLAGS:
            assert flag in footer_joined, f"Constitutional flag {flag} missing from footer of {html_path}"

    # Scan all bundle files for external URLs or forbidden Google Fonts strings.
    forbidden_strings = (
        "fonts.googleapis.com",
        "fonts.gstatic.com",
        "Google Sans Code",
        "Plus Jakarta Sans",
        "http://",
        "https://",
    )
    for folder in (BLUEPRINT_DIR, PORT_BUNDLE_DIR):
        for fname in EXPECTED_BUNDLE_FILES:
            text = (folder / fname).read_text(encoding="utf-8")
            if fname == "index.html":
                text = re.sub(r"data:image/[^\"'\s>]+", "data:image/REDACTED", text)
            for token in forbidden_strings:
                assert token not in text, f"Forbidden external/font reference {token!r} in {folder.name}/{fname}"


def test_zero_em_dashes_across_entire_project() -> None:
    scan_paths = [
        PROJECT_ROOT / "ZOE_SPEC.md",
        *(PROJECT_ROOT / "docs").glob("*.md"),
        *(PROJECT_ROOT / "python").glob("*.py"),
        *(PROJECT_ROOT / "js").glob("*.js"),
        *(BLUEPRINT_DIR).iterdir(),
        *(PORT_BUNDLE_DIR).iterdir(),
        *(PROJECT_ROOT / "tests").glob("*.py"),
    ]
    for path in scan_paths:
        if not path.is_file():
            continue
        content = path.read_text(encoding="utf-8")
        assert "\u2014" not in content, f"Literal U+2014 em dash found in {path}"


def test_zero_personal_names_in_editorial_and_ui_surfaces() -> None:
    editorial_files = [
        PROJECT_ROOT / "ZOE_SPEC.md",
        PROJECT_ROOT / "docs" / "ZOE_COLLABORATIVE_ARCHITECTURE.md",
        BLUEPRINT_DIR / "index.html",
        BLUEPRINT_DIR / "styles.css",
        BLUEPRINT_DIR / "app.js",
        BLUEPRINT_DIR / "presets.js",
        PORT_BUNDLE_DIR / "index.html",
        PORT_BUNDLE_DIR / "styles.css",
        PORT_BUNDLE_DIR / "app.js",
        PORT_BUNDLE_DIR / "presets.js",
    ]
    for path in editorial_files:
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".html":
            text = re.sub(r"data:image/[^\"'\s>]+", "data:image/REDACTED", text)
        match = FORBIDDEN_NAME_REGEX.search(text)
        assert match is None, f"Forbidden personal name {match.group(0)!r} found in {path}"


def test_constitutional_flags_and_required_doc_sections_present() -> None:
    zoe_spec = (PROJECT_ROOT / "ZOE_SPEC.md").read_text(encoding="utf-8")
    arch_doc = (PROJECT_ROOT / "docs" / "ZOE_COLLABORATIVE_ARCHITECTURE.md").read_text(encoding="utf-8")
    voice_doc = (PROJECT_ROOT / "docs" / "ZOE_COLLABORATIVE_VOICE_GUIDE.md").read_text(encoding="utf-8")
    py_mod = (PROJECT_ROOT / "python" / "zoe_voice_style.py").read_text(encoding="utf-8")
    js_mod = (PROJECT_ROOT / "js" / "voice_engine.js").read_text(encoding="utf-8")

    for target_name, text in (
        ("ZOE_SPEC.md", zoe_spec),
        ("ZOE_COLLABORATIVE_ARCHITECTURE.md", arch_doc),
        ("zoe_voice_style.py", py_mod),
        ("voice_engine.js", js_mod),
    ):
        for flag in CONSTITUTIONAL_FLAGS:
            assert flag in text, f"Missing constitutional flag {flag} in {target_name}"

    for token in ("Zoe Box", "Zoe Kernel", "Zoe Studio", "Zoe 64", "SUMMARY.txt", ".LOG", ".P8", "184"):
        assert token in zoe_spec, f"Missing {token!r} in ZOE_SPEC.md"

    for token in ("Participant", "Therapist", "Engineer", "I observed", "Zoe Studio", "Zoe 64"):
        assert token in voice_doc, f"Missing {token!r} in ZOE_COLLABORATIVE_VOICE_GUIDE.md"
