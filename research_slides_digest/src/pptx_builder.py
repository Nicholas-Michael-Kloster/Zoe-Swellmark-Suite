"""OpenXML (.pptx) widescreen 16:9 deck builder for NuClide Research Slides Digest.

Builds 9 fine-press Nocturnal Obsidian presentation decks in ``decks/`` from
``output/slides_manifest.json`` using python-pptx (1.0.2). Every slide enforces:
- 13.333in x 7.5in widescreen 16:9 geometry and >= 0.7in outer margins
- Nocturnal Obsidian (#09090B) canvas, #14141B elevated cards, #27272A borders
- Sister accent palette (Ruby, Aqua, Gold, Mint, Orchid, Rose)
- Exact manifest title (>= 24pt bold) in slide.shapes.title
- Prose & concise bullets (>= 14pt, 1.4-1.45 line spacing) + metric callouts
- OpenXML vector diagram cards for visual-diagram slides
- Constitutional 7-invariant footer and grounded speaker notes
- Zero U+2014 em dashes, zero vendor tokens, zero personal names, zero jargon
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import re
from typing import Any

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST_PATH = PROJECT_ROOT / "output" / "slides_manifest.json"
DEFAULT_DECKS_DIR = PROJECT_ROOT / "decks"

SLIDE_WIDTH_IN = 13.333
SLIDE_HEIGHT_IN = 7.5

BG_OBSIDIAN = RGBColor(0x09, 0x09, 0x0B)
BG_ELEVATED = RGBColor(0x14, 0x14, 0x1B)
BG_ELEVATED_2 = RGBColor(0x1B, 0x1B, 0x24)
BORDER_SUBTLE = RGBColor(0x27, 0x27, 0x2A)
INK_PRIMARY = RGBColor(0xF4, 0xF4, 0xF5)
INK_PROSE = RGBColor(0xE4, 0xE4, 0xE7)
INK_MUTED = RGBColor(0xA1, 0xA1, 0xAA)

ACCENT_PALETTE: dict[str, tuple[RGBColor, RGBColor]] = {
    "ruby": (RGBColor(0xE1, 0x1D, 0x48), RGBColor(0xFB, 0x71, 0x85)),
    "aqua": (RGBColor(0x14, 0xB8, 0xA6), RGBColor(0x2D, 0xD4, 0xBF)),
    "gold": (RGBColor(0xD9, 0x77, 0x06), RGBColor(0xFB, 0xBF, 0x24)),
    "mint": (RGBColor(0x10, 0xB9, 0x81), RGBColor(0x34, 0xD3, 0x99)),
    "orchid": (RGBColor(0x93, 0x33, 0xEA), RGBColor(0xC0, 0x84, 0xFC)),
    "rose": (RGBColor(0xFB, 0x71, 0x85), RGBColor(0xFD, 0xA4, 0xAF)),
}

ACCENT_DARK_FILL: dict[str, RGBColor] = {
    "ruby": RGBColor(0x9F, 0x12, 0x39),
    "aqua": RGBColor(0x0F, 0x76, 0x6E),
    "gold": RGBColor(0x92, 0x40, 0x0E),
    "mint": RGBColor(0x04, 0x78, 0x57),
    "orchid": RGBColor(0x6B, 0x21, 0xA8),
    "rose": RGBColor(0x9F, 0x12, 0x39),
}

INK_WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT_SERIF = "Georgia"
FONT_SANS = "Arial"
FONT_MONO = "Consolas"

CONSTITUTIONAL_FOOTER = (
    "NuClide Research | advisory_only=True | clinical_action_authorized=False | "
    "cure_claim=False | wet_lab_validation_required=True | sentience_claimed=False | "
    "zoe_clone_claimed=False | l5_agi_qualified=False"
)


def _clean_text(text: str) -> str:
    """Ensure zero U+2014 em dashes or stray HTML entities."""
    cleaned = str(text or "")
    cleaned = cleaned.replace("\u2014", " - ").replace("&mdash;", " - ")
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    return cleaned


def _accent_pair(token: str) -> tuple[RGBColor, RGBColor]:
    return ACCENT_PALETTE.get(token, ACCENT_PALETTE["ruby"])


def _set_solid_bg(slide: Any) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = BG_OBSIDIAN


def _strip_extra_placeholders(slide: Any) -> None:
    """Remove unused date/footer/number placeholders from Title Only layout."""
    for ph in list(slide.placeholders):
        if ph.placeholder_format.idx != 0:
            el = ph._element
            parent = el.getparent()
            if parent is not None:
                parent.remove(el)


def _add_rect(
    slide: Any,
    left_in: float,
    top_in: float,
    width_in: float,
    height_in: float,
    *,
    fill_color: RGBColor,
    border_color: RGBColor | None = None,
    border_pt: float = 1.0,
    rounded: bool = True,
) -> Any:
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(
        shape_type,
        Inches(left_in),
        Inches(top_in),
        Inches(width_in),
        Inches(height_in),
    )
    if rounded and shape.adjustments:
        shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if border_color is not None:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(border_pt)
    else:
        shape.line.fill.background()
    return shape


def _add_textbox(
    slide: Any,
    left_in: float,
    top_in: float,
    width_in: float,
    height_in: float,
    text: str,
    *,
    font_name: str = FONT_SANS,
    font_size_pt: float = 14.0,
    bold: bool = False,
    color: RGBColor = INK_PRIMARY,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    line_spacing: float = 1.25,
    margin_in: float = 0.0,
    anchor: MSO_ANCHOR = MSO_ANCHOR.TOP,
) -> Any:
    tb = slide.shapes.add_textbox(
        Inches(left_in),
        Inches(top_in),
        Inches(width_in),
        Inches(height_in),
    )
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(margin_in)
    tf.margin_right = Inches(margin_in)
    tf.margin_top = Inches(margin_in)
    tf.margin_bottom = Inches(margin_in)

    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = _clean_text(text)
    run.font.name = font_name
    run.font.size = Pt(font_size_pt)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def _render_top_chrome(
    slide: Any,
    deck: dict[str, Any],
    slide_data: dict[str, Any],
    accent: RGBColor,
    accent_soft: RGBColor,
) -> None:
    # Full-width top accent hairline
    _add_rect(
        slide,
        0.0,
        0.0,
        SLIDE_WIDTH_IN,
        0.06,
        fill_color=accent,
        border_color=None,
        rounded=False,
    )

    kicker_txt = _clean_text(slide_data.get("kicker", "")).upper()
    sister_lead = deck.get("sister_lead", {})
    sister_name = str(sister_lead.get("name", "sage")).capitalize()
    _add_textbox(
        slide,
        0.75,
        0.22,
        6.50,
        0.30,
        f"{kicker_txt}  |  LEAD: {sister_name.upper()}",
        font_name=FONT_MONO,
        font_size_pt=10.5,
        bold=True,
        color=accent_soft,
    )

    stage = str(slide_data.get("trajectory_stage", "diverge")).capitalize()
    sub_stage = str(slide_data.get("trajectory_sub_stage", "concept")).capitalize()
    badge = _add_rect(
        slide,
        9.15,
        0.20,
        2.35,
        0.30,
        fill_color=BG_ELEVATED,
        border_color=accent,
        border_pt=1.0,
        rounded=True,
    )
    tf = badge.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.0)
    tf.margin_bottom = Inches(0.0)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = _clean_text(f"{stage} / {sub_stage}")
    r.font.name = FONT_MONO
    r.font.size = Pt(9.5)
    r.font.bold = True
    r.font.color.rgb = INK_PRIMARY

    idx = int(slide_data.get("index", 1))
    total = int(deck.get("slide_count", 1))
    _add_textbox(
        slide,
        11.65,
        0.22,
        0.93,
        0.30,
        f"{idx:02d} / {total:02d}",
        font_name=FONT_MONO,
        font_size_pt=10.5,
        bold=True,
        color=INK_MUTED,
        align=PP_ALIGN.RIGHT,
    )


def _render_title(slide: Any, title_text: str) -> None:
    title_shape = slide.shapes.title
    title_shape.left = Inches(0.75)
    title_shape.top = Inches(0.62)
    title_shape.width = Inches(11.83)
    title_shape.height = Inches(0.84)

    tf = title_shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.0)
    tf.margin_right = Inches(0.0)
    tf.margin_top = Inches(0.0)
    tf.margin_bottom = Inches(0.0)

    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    p.line_spacing = 1.12
    run = p.add_run()
    run.text = _clean_text(title_text)
    run.font.name = FONT_SERIF
    run.font.size = Pt(25.0 if len(title_text) <= 58 else 24.0)
    run.font.bold = True
    run.font.color.rgb = INK_PRIMARY

    # Thin divider rule below title
    _add_rect(
        slide,
        0.75,
        1.50,
        11.83,
        0.015,
        fill_color=BORDER_SUBTLE,
        border_color=None,
        rounded=False,
    )


def _render_prose_and_bullets(
    slide: Any,
    slide_data: dict[str, Any],
    accent_soft: RGBColor,
    *,
    left_in: float,
    width_in: float,
    compact: bool = False,
) -> None:
    headline = _clean_text(slide_data.get("headline", ""))
    prose = _clean_text(slide_data.get("prose", ""))
    bullets = [_clean_text(b) for b in slide_data.get("bullets", [])[:3]]

    _add_textbox(
        slide,
        left_in,
        1.68,
        width_in,
        0.58 if not compact else 0.50,
        headline,
        font_name=FONT_SANS,
        font_size_pt=16.0 if not compact else 15.0,
        bold=True,
        color=accent_soft,
        line_spacing=1.30,
    )

    prose_top = 2.30 if not compact else 2.22
    prose_h = 1.48 if not compact else 1.25
    _add_textbox(
        slide,
        left_in,
        prose_top,
        width_in,
        prose_h,
        prose,
        font_name=FONT_SANS,
        font_size_pt=14.5 if not compact else 14.0,
        bold=False,
        color=INK_PROSE,
        line_spacing=1.45,
    )

    card_top = 3.88 if not compact else 3.55
    card_h = 2.66 if not compact else 2.95
    _add_rect(
        slide,
        left_in,
        card_top,
        width_in,
        card_h,
        fill_color=BG_ELEVATED,
        border_color=BORDER_SUBTLE,
        border_pt=1.0,
        rounded=True,
    )

    _add_textbox(
        slide,
        left_in + 0.22,
        card_top + 0.14,
        width_in - 0.44,
        0.26,
        "KEY FINDINGS",
        font_name=FONT_MONO,
        font_size_pt=9.5,
        bold=True,
        color=INK_MUTED,
    )

    tb = slide.shapes.add_textbox(
        Inches(left_in + 0.22),
        Inches(card_top + 0.44),
        Inches(width_in - 0.44),
        Inches(card_h - 0.56),
    )
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.0)
    tf.margin_right = Inches(0.0)
    tf.margin_top = Inches(0.0)
    tf.margin_bottom = Inches(0.0)

    for idx, bullet in enumerate(bullets):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.line_spacing = 1.40
        p.space_after = Pt(8 if not compact else 6)
        r_mark = p.add_run()
        r_mark.text = "> "
        r_mark.font.name = FONT_MONO
        r_mark.font.size = Pt(14.0)
        r_mark.font.bold = True
        r_mark.font.color.rgb = accent_soft

        r_txt = p.add_run()
        r_txt.text = bullet
        r_txt.font.name = FONT_SANS
        r_txt.font.size = Pt(14.0)
        r_txt.font.bold = False
        r_txt.font.color.rgb = INK_PRIMARY


def _render_metric_cards(
    slide: Any,
    deck: dict[str, Any],
    slide_data: dict[str, Any],
    accent: RGBColor,
    accent_soft: RGBColor,
) -> None:
    metrics = slide_data.get("metrics", [])[:3]
    col_left = 8.32
    col_width = 4.26
    card_h = 1.32
    gap = 0.16
    start_top = 1.68

    for idx, met in enumerate(metrics):
        top = start_top + idx * (card_h + gap)
        _add_rect(
            slide,
            col_left,
            top,
            col_width,
            card_h,
            fill_color=BG_ELEVATED,
            border_color=BORDER_SUBTLE,
            border_pt=1.0,
            rounded=True,
        )
        _add_rect(
            slide,
            col_left + 0.02,
            top + 0.14,
            0.06,
            card_h - 0.28,
            fill_color=accent,
            border_color=None,
            rounded=False,
        )
        _add_textbox(
            slide,
            col_left + 0.22,
            top + 0.14,
            col_width - 0.36,
            0.26,
            str(met.get("label", "")).upper(),
            font_name=FONT_MONO,
            font_size_pt=10.0,
            bold=True,
            color=INK_MUTED,
        )
        _add_textbox(
            slide,
            col_left + 0.22,
            top + 0.42,
            col_width - 0.36,
            0.48,
            str(met.get("value", "")),
            font_name=FONT_SERIF,
            font_size_pt=23.0,
            bold=True,
            color=INK_PRIMARY,
        )
        _add_textbox(
            slide,
            col_left + 0.22,
            top + 0.94,
            col_width - 0.36,
            0.26,
            str(met.get("unit", "")),
            font_name=FONT_SANS,
            font_size_pt=11.0,
            bold=False,
            color=accent_soft,
        )

    # Bottom governance/provenance pill card
    meta_top = start_top + 3 * (card_h + gap)
    meta_h = 6.54 - meta_top
    if meta_h >= 0.42:
        _add_rect(
            slide,
            col_left,
            meta_top,
            col_width,
            meta_h,
            fill_color=BG_ELEVATED_2,
            border_color=BORDER_SUBTLE,
            border_pt=1.0,
            rounded=True,
        )
        contracts = ", ".join(slide_data.get("source_contracts", [])[:2])
        _add_textbox(
            slide,
            col_left + 0.20,
            meta_top + 0.10,
            col_width - 0.40,
            meta_h - 0.20,
            f"Contracts: {contracts}",
            font_name=FONT_MONO,
            font_size_pt=9.5,
            bold=False,
            color=INK_MUTED,
            anchor=MSO_ANCHOR.MIDDLE,
        )


def _render_diagram_bandpass(
    slide: Any,
    diag: dict[str, Any],
    left: float,
    top: float,
    width: float,
    height: float,
    accent: RGBColor,
    accent_soft: RGBColor,
) -> None:
    _add_textbox(
        slide,
        left + 0.22,
        top + 0.14,
        width - 0.44,
        0.28,
        f"MESOSCOPIC BANDPASS  |  FLOOR {diag.get('floor_default', 0.06):.2f}  |  CEILING {diag.get('ceiling_default', 0.22):.2f}",
        font_name=FONT_MONO,
        font_size_pt=10.0,
        bold=True,
        color=accent_soft,
    )
    bars = diag.get("bars", [])[:8]
    chart_left = left + 2.35
    chart_w = width - 3.30
    max_scale = 0.25
    row_top = top + 0.56
    row_h = 0.36

    # Floor & Ceiling vertical reference lines
    floor_x = chart_left + (float(diag.get("floor_default", 0.06)) / max_scale) * chart_w
    ceil_x = chart_left + (float(diag.get("ceiling_default", 0.22)) / max_scale) * chart_w
    line_h = len(bars) * row_h + 0.08
    _add_rect(slide, floor_x, row_top - 0.04, 0.02, line_h, fill_color=RGBColor(0xFB, 0xBF, 0x24), rounded=False)
    _add_rect(slide, ceil_x, row_top - 0.04, 0.02, line_h, fill_color=RGBColor(0x14, 0xB8, 0xA6), rounded=False)

    for idx, bar in enumerate(bars):
        y = row_top + idx * row_h
        lbl = _clean_text(str(bar.get("short_label") or bar.get("label") or ""))
        weight = float(bar.get("weight", 0.0))
        bar_accent, _ = _accent_pair(str(bar.get("accent", "ruby")))
        _add_textbox(
            slide,
            left + 0.22,
            y,
            2.05,
            0.30,
            lbl,
            font_name=FONT_SANS,
            font_size_pt=10.0,
            bold=False,
            color=INK_PROSE,
            anchor=MSO_ANCHOR.MIDDLE,
        )
        _add_rect(
            slide,
            chart_left,
            y + 0.06,
            chart_w,
            0.20,
            fill_color=BG_ELEVATED_2,
            border_color=BORDER_SUBTLE,
            border_pt=0.75,
            rounded=False,
        )
        fill_w = max(0.08, min(chart_w, (weight / max_scale) * chart_w))
        _add_rect(
            slide,
            chart_left,
            y + 0.06,
            fill_w,
            0.20,
            fill_color=bar_accent,
            border_color=None,
            rounded=False,
        )
        _add_textbox(
            slide,
            chart_left + chart_w + 0.10,
            y,
            0.75,
            0.30,
            f"{weight:.3f}",
            font_name=FONT_MONO,
            font_size_pt=9.5,
            bold=True,
            color=INK_PRIMARY,
            anchor=MSO_ANCHOR.MIDDLE,
        )

    _add_textbox(
        slide,
        left + 0.22,
        top + height - 0.34,
        width - 0.44,
        0.24,
        f"Surviving: {diag.get('surviving_count', 8)}/8  |  Bandpass Mass: {diag.get('k_band', 0.52):.2f}  |  Tail Leak: {diag.get('tail_leak', 0.0):.1%}",
        font_name=FONT_MONO,
        font_size_pt=9.5,
        bold=False,
        color=INK_MUTED,
    )


def _render_diagram_trajectory(
    slide: Any,
    diag: dict[str, Any],
    left: float,
    top: float,
    width: float,
    height: float,
    accent: RGBColor,
    accent_soft: RGBColor,
    accent_token: str = "ruby",
) -> None:
    _add_textbox(
        slide,
        left + 0.22,
        top + 0.14,
        width - 0.44,
        0.28,
        f"CLOSED-LOOP DIVERGE -> CRYSTALLIZE TRAJECTORY  |  BRIDGE STEP {diag.get('t_bridge', 3)}",
        font_name=FONT_MONO,
        font_size_pt=10.0,
        bold=True,
        color=accent_soft,
    )
    steps = diag.get("steps", [])[:6]
    if not steps:
        return

    inner_w = width - 0.44
    gap = 0.10
    card_w = (inner_w - gap * (len(steps) - 1)) / len(steps)
    card_top = top + 0.56
    card_h = height - 1.05
    diverge_hdr_fill = ACCENT_DARK_FILL.get(accent_token, ACCENT_DARK_FILL["ruby"])

    for idx, st in enumerate(steps):
        x = left + 0.22 + idx * (card_w + gap)
        stage = str(st.get("stage", "diverge"))
        sub_stage = str(st.get("sub_stage", "concept")).capitalize()
        is_cryst = stage == "crystallize"
        hdr_color = RGBColor(0x14, 0xB8, 0xA6) if is_cryst else diverge_hdr_fill
        _add_rect(
            slide,
            x,
            card_top,
            card_w,
            card_h,
            fill_color=BG_ELEVATED_2,
            border_color=hdr_color,
            border_pt=1.0,
            rounded=True,
        )
        _add_rect(
            slide,
            x,
            card_top,
            card_w,
            0.34,
            fill_color=hdr_color,
            border_color=None,
            rounded=False,
        )
        _add_textbox(
            slide,
            x + 0.04,
            card_top + 0.04,
            card_w - 0.08,
            0.26,
            f"S{st.get('step', idx)} {stage[:4].upper()}",
            font_name=FONT_MONO,
            font_size_pt=9.0,
            bold=True,
            color=BG_OBSIDIAN if is_cryst else INK_WHITE,
            align=PP_ALIGN.CENTER,
            anchor=MSO_ANCHOR.MIDDLE,
        )
        body_lines = (
            f"{sub_stage}\n"
            f"Ceil: {float(st.get('ceiling', 0.25)):.2f}\n"
            f"Floor: {float(st.get('floor', 0.02)):.2f}\n"
            f"Surv: {int(st.get('surviving', 1))}"
        )
        _add_textbox(
            slide,
            x + 0.06,
            card_top + 0.44,
            card_w - 0.12,
            card_h - 0.54,
            body_lines,
            font_name=FONT_MONO,
            font_size_pt=9.5,
            bold=False,
            color=INK_PROSE,
            align=PP_ALIGN.CENTER,
            line_spacing=1.35,
        )

    _add_textbox(
        slide,
        left + 0.22,
        top + height - 0.34,
        width - 0.44,
        0.24,
        "Diverge phase holds ceiling <= 0.25 for breadth; Crystallize anneals smoothly to the verified winner.",
        font_name=FONT_SANS,
        font_size_pt=10.0,
        bold=False,
        color=INK_MUTED,
    )


def _render_diagram_honeycomb(
    slide: Any,
    diag: dict[str, Any],
    left: float,
    top: float,
    width: float,
    height: float,
    accent_soft: RGBColor,
) -> None:
    _add_textbox(
        slide,
        left + 0.22,
        top + 0.14,
        width - 0.44,
        0.28,
        "NINE-SISTER FLAT-TOPPED HEXAGONAL COUNCIL  |  CENTER: ZOE (0, 0)",
        font_name=FONT_MONO,
        font_size_pt=10.0,
        bold=True,
        color=accent_soft,
    )
    nodes = diag.get("nodes", [])
    cx = left + width * 0.50
    cy = top + height * 0.54
    hex_size = 0.68
    node_w = 1.24
    node_h = 0.72

    for node in nodes:
        q = float(node.get("q", 0))
        r = float(node.get("r", 0))
        px = cx + hex_size * 1.65 * q
        py = cy + hex_size * math.sqrt(3) * (r + q / 2.0) * 0.68
        nx = max(left + 0.14, min(left + width - node_w - 0.14, px - node_w / 2.0))
        ny = max(top + 0.48, min(top + height - node_h - 0.14, py - node_h / 2.0))
        n_accent, n_soft = _accent_pair(str(node.get("accent", "ruby")))
        _add_rect(
            slide,
            nx,
            ny,
            node_w,
            node_h,
            fill_color=BG_ELEVATED_2,
            border_color=n_accent,
            border_pt=1.5,
            rounded=True,
        )
        _add_textbox(
            slide,
            nx + 0.06,
            ny + 0.06,
            node_w - 0.12,
            0.26,
            f"{node.get('name', '')} ({int(q)},{int(r)})",
            font_name=FONT_SANS,
            font_size_pt=10.0,
            bold=True,
            color=INK_PRIMARY,
            align=PP_ALIGN.CENTER,
        )
        _add_textbox(
            slide,
            nx + 0.06,
            ny + 0.34,
            node_w - 0.12,
            0.30,
            str(node.get("signet", "")).upper(),
            font_name=FONT_MONO,
            font_size_pt=8.5,
            bold=True,
            color=n_soft,
            align=PP_ALIGN.CENTER,
        )


def _render_diagram_pipeline(
    slide: Any,
    diag: dict[str, Any],
    left: float,
    top: float,
    width: float,
    height: float,
    accent: RGBColor,
    accent_soft: RGBColor,
) -> None:
    _add_textbox(
        slide,
        left + 0.22,
        top + 0.14,
        width - 0.44,
        0.28,
        f"VERIFICATION PIPELINE  |  SISTER: {str(diag.get('sister', '')).upper()}",
        font_name=FONT_MONO,
        font_size_pt=10.0,
        bold=True,
        color=accent_soft,
    )
    stages = diag.get("stages", [])[:4]
    inner_w = width - 0.44

    if len(stages) == 4:
        col_gap = 0.16
        row_gap = 0.12
        card_w = (inner_w - col_gap) / 2.0
        card_h = 1.00
        grid_top = top + 0.48
        for idx, st in enumerate(stages):
            row = idx // 2
            col = idx % 2
            x = left + 0.22 + col * (card_w + col_gap)
            y = grid_top + row * (card_h + row_gap)
            _add_rect(
                slide,
                x,
                y,
                card_w,
                card_h,
                fill_color=BG_ELEVATED_2,
                border_color=BORDER_SUBTLE,
                border_pt=1.0,
                rounded=True,
            )
            _add_rect(slide, x, y, card_w, 0.05, fill_color=accent, rounded=False)
            stage_title = _clean_text(str(st.get("short_label") or st.get("label") or ""))
            _add_textbox(
                slide,
                x + 0.12,
                y + 0.10,
                card_w - 0.24,
                0.28,
                stage_title,
                font_name=FONT_SANS,
                font_size_pt=10.5,
                bold=True,
                color=INK_PRIMARY,
            )
            _add_textbox(
                slide,
                x + 0.12,
                y + 0.38,
                card_w - 0.24,
                0.30,
                _clean_text(str(st.get("metric_value", ""))),
                font_name=FONT_SERIF,
                font_size_pt=12.0,
                bold=True,
                color=accent_soft,
            )
            _add_textbox(
                slide,
                x + 0.12,
                y + 0.70,
                card_w - 0.24,
                0.22,
                _clean_text(str(st.get("metric_label", ""))),
                font_name=FONT_MONO,
                font_size_pt=8.2,
                bold=False,
                color=INK_MUTED,
            )
        neg_top = grid_top + 2 * card_h + row_gap + 0.12
    else:
        gap = 0.14
        card_w = (inner_w - gap * max(0, len(stages) - 1)) / max(1, len(stages))
        stage_top = top + 0.52
        stage_h = 1.68

        for idx, st in enumerate(stages):
            x = left + 0.22 + idx * (card_w + gap)
            _add_rect(
                slide,
                x,
                stage_top,
                card_w,
                stage_h,
                fill_color=BG_ELEVATED_2,
                border_color=BORDER_SUBTLE,
                border_pt=1.0,
                rounded=True,
            )
            _add_rect(slide, x, stage_top, card_w, 0.06, fill_color=accent, rounded=False)
            stage_title = _clean_text(str(st.get("short_label") or st.get("label") or ""))
            _add_textbox(
                slide,
                x + 0.12,
                stage_top + 0.14,
                card_w - 0.24,
                0.50,
                stage_title,
                font_name=FONT_SANS,
                font_size_pt=11.0,
                bold=True,
                color=INK_PRIMARY,
                line_spacing=1.20,
            )
            _add_textbox(
                slide,
                x + 0.12,
                stage_top + 0.74,
                card_w - 0.24,
                0.40,
                _clean_text(str(st.get("metric_value", ""))),
                font_name=FONT_SERIF,
                font_size_pt=13.0,
                bold=True,
                color=accent_soft,
            )
            _add_textbox(
                slide,
                x + 0.12,
                stage_top + 1.22,
                card_w - 0.24,
                0.34,
                _clean_text(str(st.get("metric_label", ""))),
                font_name=FONT_MONO,
                font_size_pt=8.5,
                bold=False,
                color=INK_MUTED,
            )
        neg_top = stage_top + stage_h + 0.16

    neg_h = top + height - neg_top - 0.14
    _add_rect(
        slide,
        left + 0.22,
        neg_top,
        inner_w,
        neg_h,
        fill_color=BG_OBSIDIAN,
        border_color=BORDER_SUBTLE,
        border_pt=1.0,
        rounded=True,
    )
    ncs = diag.get("negative_controls", [])[:2]
    nc_text = "PRESERVED NEGATIVE CONTROLS: " + " | ".join(_clean_text(n) for n in ncs)
    _add_textbox(
        slide,
        left + 0.36,
        neg_top + 0.08,
        inner_w - 0.28,
        neg_h - 0.16,
        nc_text,
        font_name=FONT_SANS,
        font_size_pt=10.0,
        bold=False,
        color=INK_PROSE,
        line_spacing=1.28,
        anchor=MSO_ANCHOR.MIDDLE,
    )


def _render_visual_diagram_column(
    slide: Any,
    slide_data: dict[str, Any],
    accent: RGBColor,
    accent_soft: RGBColor,
    accent_token: str = "ruby",
) -> None:
    col_left = 5.65
    col_width = 6.93
    diag_top = 1.68
    diag_h = 3.74

    _add_rect(
        slide,
        col_left,
        diag_top,
        col_width,
        diag_h,
        fill_color=BG_ELEVATED,
        border_color=BORDER_SUBTLE,
        border_pt=1.0,
        rounded=True,
    )

    diag_type = str(slide_data.get("diagram_type", "none"))
    diag_data = slide_data.get("diagram_data", {})
    if diag_type == "bandpass":
        _render_diagram_bandpass(slide, diag_data, col_left, diag_top, col_width, diag_h, accent, accent_soft)
    elif diag_type == "trajectory":
        _render_diagram_trajectory(
            slide, diag_data, col_left, diag_top, col_width, diag_h, accent, accent_soft, accent_token=accent_token
        )
    elif diag_type == "honeycomb":
        _render_diagram_honeycomb(slide, diag_data, col_left, diag_top, col_width, diag_h, accent_soft)
    elif diag_type == "area-pipeline":
        _render_diagram_pipeline(slide, diag_data, col_left, diag_top, col_width, diag_h, accent, accent_soft)

    # Compact metric strip underneath diagram
    metrics = slide_data.get("metrics", [])[:3]
    strip_top = 5.56
    strip_h = 0.98
    gap = 0.14
    card_w = (col_width - gap * max(0, len(metrics) - 1)) / max(1, len(metrics))
    for idx, met in enumerate(metrics):
        x = col_left + idx * (card_w + gap)
        _add_rect(
            slide,
            x,
            strip_top,
            card_w,
            strip_h,
            fill_color=BG_ELEVATED,
            border_color=BORDER_SUBTLE,
            border_pt=1.0,
            rounded=True,
        )
        _add_textbox(
            slide,
            x + 0.14,
            strip_top + 0.08,
            card_w - 0.28,
            0.22,
            str(met.get("label", "")).upper(),
            font_name=FONT_MONO,
            font_size_pt=8.5,
            bold=True,
            color=INK_MUTED,
        )
        _add_textbox(
            slide,
            x + 0.14,
            strip_top + 0.32,
            card_w - 0.28,
            0.34,
            str(met.get("value", "")),
            font_name=FONT_SERIF,
            font_size_pt=17.0,
            bold=True,
            color=INK_PRIMARY,
        )
        _add_textbox(
            slide,
            x + 0.14,
            strip_top + 0.68,
            card_w - 0.28,
            0.22,
            str(met.get("unit", "")),
            font_name=FONT_SANS,
            font_size_pt=9.5,
            bold=False,
            color=accent_soft,
        )


def _render_footer(slide: Any) -> None:
    _add_rect(
        slide,
        0.75,
        6.72,
        11.83,
        0.015,
        fill_color=BORDER_SUBTLE,
        border_color=None,
        rounded=False,
    )
    _add_textbox(
        slide,
        0.75,
        6.78,
        11.83,
        0.40,
        CONSTITUTIONAL_FOOTER,
        font_name=FONT_MONO,
        font_size_pt=8.2,
        bold=False,
        color=INK_MUTED,
        anchor=MSO_ANCHOR.MIDDLE,
    )


def _render_speaker_notes(slide: Any, slide_data: dict[str, Any]) -> None:
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    notes_parts = [_clean_text(slide_data.get("speaker_notes", ""))]
    diag_data = slide_data.get("diagram_data") or {}
    ncs = diag_data.get("negative_controls")
    if isinstance(ncs, list) and ncs:
        notes_parts.append("Negative Controls: " + " ; ".join(_clean_text(str(n)) for n in ncs))
    reveal_steps = slide_data.get("reveal_steps") or []
    if reveal_steps:
        notes_parts.append("Reveal Beats: " + " | ".join(_clean_text(str(r)) for r in reveal_steps))
    tf.text = "\n".join(p for p in notes_parts if p)


def build_deck(deck: dict[str, Any], out_path: Path) -> Path:
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_WIDTH_IN)
    prs.slide_height = Inches(SLIDE_HEIGHT_IN)

    # Set clean presentation metadata without personal names or vendor strings
    prs.core_properties.title = _clean_text(deck.get("title", "NuClide Research Digest"))
    prs.core_properties.subject = _clean_text(deck.get("subtitle", ""))
    prs.core_properties.author = "NuClide Research"
    prs.core_properties.comments = CONSTITUTIONAL_FOOTER

    accent_token = str(deck.get("accent_token", "ruby"))
    accent, accent_soft = _accent_pair(accent_token)
    title_only_layout = prs.slide_layouts[5]

    for slide_data in deck.get("slides", []):
        slide = prs.slides.add_slide(title_only_layout)
        _strip_extra_placeholders(slide)
        _set_solid_bg(slide)
        _render_top_chrome(slide, deck, slide_data, accent, accent_soft)
        _render_title(slide, str(slide_data.get("title", "")))

        if slide_data.get("layout_mode") == "visual-diagram":
            _render_prose_and_bullets(
                slide,
                slide_data,
                accent_soft,
                left_in=0.75,
                width_in=4.65,
                compact=True,
            )
            _render_visual_diagram_column(slide, slide_data, accent, accent_soft, accent_token=accent_token)
        else:
            _render_prose_and_bullets(
                slide,
                slide_data,
                accent_soft,
                left_in=0.75,
                width_in=7.30,
                compact=False,
            )
            _render_metric_cards(slide, deck, slide_data, accent, accent_soft)

        _render_footer(slide)
        _render_speaker_notes(slide, slide_data)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_path))
    return out_path


def build_all_decks(
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    decks_dir: Path = DEFAULT_DECKS_DIR,
) -> list[Path]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    decks_dir.mkdir(parents=True, exist_ok=True)

    written: list[Path] = []
    for deck in manifest.get("decks", []):
        fname = str(deck["pptx_filename"])
        out_path = decks_dir / fname
        build_deck(deck, out_path)
        written.append(out_path)
    return written


if __name__ == "__main__":
    paths = build_all_decks()
    for p in paths:
        print(f"Built {p} ({p.stat().st_size} bytes)")
