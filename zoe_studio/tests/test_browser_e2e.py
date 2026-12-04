"""Headless Playwright E2E test for Zoe Creative Renaissance Studio."""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any
from urllib.request import urlopen

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
import pytest

from zoe_studio.engine import StudioEngine
from zoe_studio.renderer_adapter import (
    RenderArtifact,
    RendererAdapter,
    SequenceArtifact,
    ValidationResult,
)
from zoe_studio.server import create_studio_server


class CustomBrowserByoAdapter(RendererAdapter):
    adapter_id = "byo-browser-folio"
    display_name = "BYO Browser E2E Folio"
    supported_formats = ("txt",)

    def validate_scene(self, scene_bundle: dict[str, Any]) -> ValidationResult:
        return ValidationResult(valid=True, adapter_id=self.adapter_id)

    def render_shot(
        self,
        shot: dict[str, Any],
        style_card: dict[str, Any],
        spatial_ir: dict[str, Any],
    ) -> RenderArtifact:
        text = f"{shot['shot_id']}: {shot['title']} [{shot['framing_preset']}]"
        return RenderArtifact(
            shot_id=shot["shot_id"],
            format="txt",
            mime_type="text/plain",
            filename=f"{shot['shot_id']}_byo.txt",
            data=text.encode("utf-8"),
        )

    def render_sequence(self, scene_bundle: dict[str, Any]) -> SequenceArtifact:
        seq = scene_bundle["sequence"]
        cards = scene_bundle["style_cards"]
        primary = scene_bundle["primary_style_card"]
        shot_arts = [
            self.render_shot(s, cards.get(s["style_card_id"], primary), s["gem_spatial_ir"])
            for s in seq["shots"]
        ]
        body = "\n".join(a.data.decode("utf-8") for a in shot_arts)
        return SequenceArtifact(
            adapter_id=self.adapter_id,
            sequence_id=seq["sequence_id"],
            primary_format="txt",
            mime_type="text/plain",
            filename=f"{seq['sequence_id']}_byo.txt",
            data=body.encode("utf-8"),
            shot_artifacts=shot_arts,
        )


def test_studio_browser_e2e_full_workflow(isolated_engine: StudioEngine, tmp_path: Path) -> None:
    isolated_engine.register_adapter(CustomBrowserByoAdapter())
    srv = create_studio_server(host="127.0.0.1", port=0, engine=isolated_engine)
    host, port = srv.server_address[:2]
    base_url = f"http://{host}:{port}"
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()

    # Create synthetic PNG for local upload test
    upload_png = tmp_path / "synthetic_upload.png"
    img = Image.new("RGB", (240, 160), (246, 240, 226))
    draw = ImageDraw.Draw(img)
    draw.rectangle([16, 16, 224, 144], outline=(24, 92, 118), width=4)
    draw.ellipse([84, 44, 156, 116], fill=(184, 46, 74))
    img.save(upload_png, format="PNG")

    console_errors: list[str] = []
    page_errors: list[str] = []

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path="/usr/bin/google-chrome",
                headless=True,
                args=["--no-sandbox"],
            )
            context = browser.new_context(viewport={"width": 1280, "height": 900})
            page = context.new_page()

            page.on(
                "console",
                lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
            )
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            # Capture any CSP violation events inside the document
            page.add_init_script(
                """
                window.__cspViolations = [];
                document.addEventListener('securitypolicyviolation', (e) => {
                  window.__cspViolations.push({
                    violatedDirective: e.violatedDirective,
                    blockedURI: e.blockedURI || 'inline'
                  });
                });
                """
            )

            page.goto(f"{base_url}/", wait_until="networkidle")
            page.wait_for_function(
                "() => document.getElementById('studioStatusPill').textContent.includes('Loopback Ready')"
            )

            # 1. Verify zero inline style= attributes, Rule-of-One primary CTA per section, >= 44px targets, <= 75ch measure
            audit = page.evaluate(
                """
                () => {
                  const inlineStyles = document.querySelectorAll('[style]').length;
                  const sections = Array.from(document.querySelectorAll('main > section'));
                  const primaryCounts = sections.map((sec) => sec.querySelectorAll('.zs-btn-primary').length);
                  const primaryHeights = Array.from(document.querySelectorAll('.zs-btn-primary')).map(
                    (b) => b.getBoundingClientRect().height
                  );
                  const proseWidthsOk = Array.from(document.querySelectorAll('.zs-prose, .zs-lead')).every((p) => {
                    const cs = window.getComputedStyle(p);
                    const fs = parseFloat(cs.fontSize) || 16;
                    const maxW = parseFloat(cs.maxWidth);
                    return Number.isFinite(maxW) && maxW <= fs * 75;
                  });
                  const h1Count = document.querySelectorAll('h1').length;
                  return { inlineStyles, primaryCounts, primaryHeights, proseWidthsOk, h1Count };
                }
                """
            )
            assert audit["inlineStyles"] == 0
            assert audit["h1Count"] == 1
            assert all(c <= 1 for c in audit["primaryCounts"])
            assert all(h >= 44.0 for h in audit["primaryHeights"])
            assert audit["proseWidthsOk"] is True

            # 2. Extract built-in plate
            page.select_option("#plateSelect", "daylight-botanical-vellum")
            page.click("#extractPlateBtn")
            page.wait_for_function(
                "() => document.getElementById('extractedCardMeta').textContent.includes('Daylight Botanical Vellum')"
            )
            assert page.locator("#swatchRow .zs-swatch-canvas").count() == 5

            # 3. Upload synthetic PNG & lock Style Card into Vault
            page.fill("#imageTitleInput", "Synthetic E2E Plate")
            page.set_input_files("#imageUploadInput", str(upload_png))
            page.wait_for_function(
                "() => document.getElementById('extractedCardMeta').textContent.includes('Synthetic E2E Plate')"
            )
            page.click("#lockVaultBtn")
            page.wait_for_function(
                "() => document.getElementById('vaultSaveStatus').textContent.includes('Locked')"
            )
            assert page.locator("#vaultCardList .zs-vault-item").count() == 5

            # 4. Edit 3-shot timeline & camera/folio framing
            shot_tabs = page.locator("#shotTabs button")
            assert shot_tabs.count() == 3
            shot_tabs.nth(1).click()
            page.fill("#shotTitleInput", "02. Updated Spatial Vector")
            page.fill("#shotCaptionInput", "Cinema 16:9 verification shot.")
            page.select_option("#shotFramingSelect", "16:9")
            page.click("#saveSequenceBtn")
            page.wait_for_function(
                "() => document.getElementById('sequenceStatusText').textContent.includes('updated')"
            )
            assert "PASS" in page.inner_text("#continuityBadge")
            assert page.locator("#gemIrContainer svg").count() == 1

            # 5. Run 4-Part Creative Director Review (10 Design Laws + 3 Density Dials)
            page.fill("#directorGoalInput", "E2E 4-part polish review")
            page.select_option("#directorStageSelect", "polish")
            page.select_option("#directorDensitySelect", "editorial")
            page.select_option("#directorSectionSelect", "hero")
            page.click("#runDirectorBtn")
            page.wait_for_function(
                "() => document.getElementById('directorCopyBudgetReadout').textContent.includes('Editorial')"
            )
            assert page.locator("#lawsStructureList li").count() == 5
            assert page.locator("#lawsExecutionList li").count() == 5
            assert page.locator("#triageMatrixBody tr").count() == 3
            assert "designer_autonomy=True" in page.inner_text("#designerAutonomyNotice")
            assert "# Zoe Creative Director Critique Master Report" in page.inner_text("#directorMarkdownPre")

            # Verify Luxury hype-word linter flags filler in browser UI and Utility dial switches cleanly
            page.select_option("#directorDensitySelect", "luxury")
            page.fill("#directorCopySampleInput", "This is a very revolutionary and super awesome showcase.")
            page.click("#runDirectorBtn")
            page.wait_for_function(
                "() => document.getElementById('directorCopyBudgetReadout').textContent.includes('REFINE')"
            )
            assert "revolutionary" in page.inner_text("#directorCopyBudgetReadout")

            page.select_option("#directorDensitySelect", "utility")
            page.fill("#directorCopySampleInput", "")
            page.click("#runDirectorBtn")
            page.wait_for_function(
                "() => document.getElementById('directorCopyBudgetReadout').textContent.includes('Utility')"
            )

            # 6. Render with svg-folio, json-ir-bundle, and BYO adapter
            for adapter_id in ("svg-folio", "json-ir-bundle", "byo-browser-folio"):
                page.select_option("#adapterSelect", adapter_id)
                page.click("#renderAdapterBtn")
                page.wait_for_function(
                    f"() => document.getElementById('renderOutputPre').textContent.includes({json.dumps(adapter_id)})"
                )
                out_json = json.loads(page.inner_text("#renderOutputPre"))
                assert out_json["ok"] is True
                assert len(out_json["sha256"]) == 64

            # 7. Render & fetch WAV cue
            page.click("#renderAudioBtn")
            page.wait_for_function(
                "() => document.getElementById('audioPlayer').getAttribute('src')?.includes('/api/audio/')"
            )
            audio_src = page.get_attribute("#audioPlayer", "src")
            assert audio_src and audio_src.endswith(".wav")
            with urlopen(f"{base_url}{audio_src}", timeout=10) as wav_resp:
                assert wav_resp.status == 200
                assert wav_resp.read(4) == b"RIFF"

            # 8. Light/Dark theme toggle
            assert page.get_attribute("html", "data-theme") == "dark"
            page.click("#themeToggleBtn")
            page.wait_for_function(
                "() => document.documentElement.getAttribute('data-theme') === 'light'"
            )
            page.click("#themeToggleBtn")
            page.wait_for_function(
                "() => document.documentElement.getAttribute('data-theme') === 'dark'"
            )

            csp_violations = page.evaluate("() => window.__cspViolations || []")
            assert csp_violations == []
            assert console_errors == []
            assert page_errors == []

            browser.close()
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=3)
