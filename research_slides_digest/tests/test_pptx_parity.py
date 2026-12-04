"""Black-box acceptance tests for .pptx OpenXML decks and manifest parity."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET
import zipfile

from pptx import Presentation

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.audit_digest import (  # noqa: E402
    CONSTITUTIONAL_STRINGS,
    EM_DASH_RE,
    HYPE_RE,
    JARGON_PATTERNS,
    LEGACY_PATTERNS,
    META_VENDOR_RE,
    PERSONAL_NAME_PATTERNS,
    VENDOR_RE,
    check_pptx_slide_wcag_contrast,
)


class TestPptxParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest_path = PROJECT_ROOT / "output" / "slides_manifest.json"
        cls.decks_dir = PROJECT_ROOT / "decks"
        cls.web_decks_dir = PROJECT_ROOT / "web" / "decks"
        if not cls.manifest_path.is_file():
            raise AssertionError(f"Missing manifest: {cls.manifest_path}")
        cls.manifest = json.loads(cls.manifest_path.read_text(encoding="utf-8"))

    def test_nine_pptx_decks_exist_and_match_web_copies(self) -> None:
        decks = self.manifest["decks"]
        self.assertEqual(len(decks), 9)
        expected_names = sorted(d["pptx_filename"] for d in decks)
        actual_decks = sorted(p.name for p in self.decks_dir.glob("*.pptx"))
        actual_web_decks = sorted(p.name for p in self.web_decks_dir.glob("*.pptx"))
        self.assertEqual(actual_decks, expected_names)
        self.assertEqual(actual_web_decks, expected_names)

        for fname in expected_names:
            p1 = self.decks_dir / fname
            p2 = self.web_decks_dir / fname
            self.assertLess(p1.stat().st_size, 1_048_576, f"{fname} exceeds 1 MB")
            self.assertEqual(p1.read_bytes(), p2.read_bytes(), f"web/decks/{fname} != decks/{fname}")

    def test_pptx_16_9_dimensions_title_parity_notes_and_footer(self) -> None:
        total_slides_checked = 0
        for deck in self.manifest["decks"]:
            fname = deck["pptx_filename"]
            pptx_path = self.decks_dir / fname
            prs = Presentation(str(pptx_path))

            self.assertAlmostEqual(prs.slide_width.inches, 13.333, delta=0.01, msg=f"{fname} width != 13.333in")
            self.assertAlmostEqual(prs.slide_height.inches, 7.5, delta=0.01, msg=f"{fname} height != 7.5in")
            self.assertEqual(len(prs.slides), deck["slide_count"], f"{fname} slide count mismatch")

            for idx, (slide, m_slide) in enumerate(zip(prs.slides, deck["slides"]), start=1):
                total_slides_checked += 1
                shape_texts = []
                for shape in slide.shapes:
                    if shape.has_text_frame:
                        txt = shape.text_frame.text.strip()
                        if txt:
                            shape_texts.append(txt)
                    elif shape.has_table:
                        for row in shape.table.rows:
                            for cell in row.cells:
                                ct = cell.text.strip()
                                if ct:
                                    shape_texts.append(ct)
                joined = "\n".join(shape_texts)
                self.assertTrue(joined.strip(), f"{fname} slide {idx} has empty text")

                expected_title = m_slide["title"].strip()
                has_title = (
                    slide.shapes.title is not None and slide.shapes.title.text.strip() == expected_title
                ) or any(expected_title in t for t in shape_texts)
                self.assertTrue(has_title, f"{fname} slide {idx} missing exact title {expected_title!r}")

                for inv in CONSTITUTIONAL_STRINGS:
                    self.assertIn(inv, joined, f"{fname} slide {idx} footer missing {inv}")

                self.assertTrue(slide.has_notes_slide, f"{fname} slide {idx} missing notes_slide")
                notes = slide.notes_slide.notes_text_frame.text.strip()
                self.assertTrue(notes, f"{fname} slide {idx} has empty speaker notes")
                for inv in CONSTITUTIONAL_STRINGS:
                    self.assertIn(inv, notes, f"{fname} slide {idx} notes missing {inv}")
                for sid in m_slide["source_ids"]:
                    self.assertIn(sid, notes, f"{fname} slide {idx} notes missing source_id {sid!r}")
                for sc in m_slide["source_contracts"]:
                    self.assertIn(sc, notes, f"{fname} slide {idx} notes missing source_contract {sc!r}")

        self.assertEqual(total_slides_checked, 60)

    def test_pptx_shape_text_fill_wcag_contrast_and_area_pipeline_stages(self) -> None:
        contrast_failures: list[str] = []
        for deck in self.manifest["decks"]:
            fname = deck["pptx_filename"]
            prs = Presentation(str(self.decks_dir / fname))
            for idx, (slide, m_slide) in enumerate(zip(prs.slides, deck["slides"]), start=1):
                contrast_failures.extend(check_pptx_slide_wcag_contrast(slide, f"{fname}#slide{idx}"))
                if m_slide.get("diagram_type") == "area-pipeline":
                    stages = m_slide.get("diagram_data", {}).get("stages", [])
                    slide_text = "\n".join(
                        sh.text_frame.text.strip()
                        for sh in slide.shapes
                        if sh.has_text_frame and sh.text_frame.text.strip()
                    )
                    for st_idx, st in enumerate(stages):
                        metric_val = str(st.get("metric_value", "")).strip()
                        short_lbl = str(st.get("short_label", "")).strip()
                        if metric_val:
                            self.assertIn(
                                metric_val,
                                slide_text,
                                f"{fname} slide {idx} dropped area-pipeline stage {st_idx + 1} metric {metric_val!r}",
                            )
                        elif short_lbl:
                            self.assertIn(
                                short_lbl,
                                slide_text,
                                f"{fname} slide {idx} dropped area-pipeline stage {st_idx + 1} label {short_lbl!r}",
                            )
        self.assertEqual(
            contrast_failures,
            [],
            "WCAG contrast failures in .pptx shapes:\n" + "\n".join(contrast_failures),
        )

    def test_pptx_zip_xml_zero_em_dash_names_vendors_legacy_jargon_and_hype(self) -> None:
        for deck in self.manifest["decks"]:
            fname = deck["pptx_filename"]
            pptx_path = self.decks_dir / fname
            with zipfile.ZipFile(pptx_path, "r") as zf:
                for entry in zf.namelist():
                    if not (entry.endswith(".xml") or entry.endswith(".rels")):
                        continue
                    xml_bytes = zf.read(entry)
                    xml_text = xml_bytes.decode("utf-8", errors="replace")
                    self.assertIsNone(
                        EM_DASH_RE.search(xml_text),
                        f"{fname}!{entry} contains U+2014 or &mdash;",
                    )
                    for pat_name, pat in PERSONAL_NAME_PATTERNS:
                        self.assertIsNone(
                            pat.search(xml_text),
                            f"{fname}!{entry} matched personal name [{pat_name}]",
                        )
                    self.assertIsNone(
                        VENDOR_RE.search(xml_text),
                        f"{fname}!{entry} matched VENDOR_RE",
                    )
                    self.assertIsNone(
                        META_VENDOR_RE.search(xml_text),
                        f"{fname}!{entry} matched META_VENDOR_RE",
                    )
                    for pat_name, pat in LEGACY_PATTERNS:
                        self.assertIsNone(
                            pat.search(xml_text),
                            f"{fname}!{entry} matched legacy pattern [{pat_name}]",
                        )

                    if entry.startswith("ppt/slides/slide") or entry.startswith("ppt/notesSlides/notesSlide"):
                        root_el = ET.fromstring(xml_bytes)
                        extracted = " ".join(t.strip() for t in root_el.itertext() if t and t.strip())
                        for jname, jpat in JARGON_PATTERNS:
                            self.assertIsNone(
                                jpat.search(extracted),
                                f"{fname}!{entry} matched jargon [{jname}] in {extracted!r}",
                            )
                        self.assertIsNone(
                            HYPE_RE.search(extracted),
                            f"{fname}!{entry} matched hype qualifier in {extracted!r}",
                        )


if __name__ == "__main__":
    unittest.main()
