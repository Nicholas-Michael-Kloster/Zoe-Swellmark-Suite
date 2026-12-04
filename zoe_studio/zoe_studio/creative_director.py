"""Deterministic Zoe Creative Director Review engine (10 CRI Laws + 4-Part Master Critique Template).

Clean-room original evaluator inspecting a Style Ingredient Card, active shot or
storyboard sequence, and UI layout metrics across:
  - Part 1 (`brief`): goals_and_metrics, audience_and_friction, constraints_and_scope, stage
  - Part 2 (`what_why_how`): 10 Zoe CRI Design Laws (5 Structure & Perception + 5 Execution & Craft)
  - Part 3 (`triage_matrix`): 3-Column Triage Matrix (Directional, Solvable, Thought-Provoking)
  - Part 4 (`action_log`, `designer_autonomy`, `markdown_report`): Prioritized Action Log,
    exportable JSON & Markdown Critique Template, and Final Sign-Off & Designer Autonomy.
"""
from __future__ import annotations

import json
import math
import re
from typing import Any

from .aesthetics_extractor import contrast_ratio
from .constants import CONSTITUTIONAL_INVARIANTS, HONEST_NOTICE

CREATIVE_DIRECTOR_CONTRACT = "zoe-creative-director-review/v5"

VALID_STAGES: frozenset[str] = frozenset({"concept", "draft", "polish"})
VALID_DENSITY_MODES: frozenset[str] = frozenset({"luxury", "editorial", "utility"})
VALID_SECTION_TYPES: frozenset[str] = frozenset({"hero", "story", "features", "pricing", "screen"})

HYPE_QUALIFIERS: tuple[str, ...] = (
    "very",
    "really",
    "extremely",
    "super",
    "insane",
    "revolutionary",
)
_HYPE_PATTERN = re.compile(r"\b(" + "|".join(HYPE_QUALIFIERS) + r")\b", re.IGNORECASE)

DENSITY_DIALS: dict[str, dict[str, Any]] = {
    "luxury": {
        "label": "Luxury / Sovereign",
        "per_screen_words": (30, 100),
        "hero_words": (25, 60),
        "headline_words": (3, 7),
        "subhead_words": (12, 25),
        "cta_words": (2, 4),
        "minimal_screen_words": (21, 40),
        "short_homepage_words": (180, 350),
        "editorial_page_words": (300, 600),
        "max_paragraphs_per_screen": 2,
        "max_paragraph_words": 50,
        "max_section_words": 140,
        "line_height_range": (1.5, 1.7),
        "measure_ch_range": (45, 75),
        "hooks_per_100_words": 1.0,
    },
    "editorial": {
        "label": "Editorial / Atelier",
        "per_screen_words": (60, 140),
        "hero_words": (30, 70),
        "headline_words": (3, 8),
        "subhead_words": (12, 28),
        "cta_words": (2, 5),
        "per_page_words": (250, 500),
        "paragraph_words": (20, 70),
        "max_paragraphs_per_screen": 3,
        "max_paragraph_words": 70,
        "max_section_words": 140,
        "line_height_range": (1.5, 1.7),
        "measure_ch_range": (45, 75),
        "hooks_per_100_words": 1.0,
    },
    "utility": {
        "label": "Utility / Spec",
        "per_screen_words": (80, 180),
        "hero_words": (30, 70),
        "headline_words": (3, 8),
        "subhead_words": (12, 30),
        "cta_words": (2, 5),
        "per_page_words": (500, 900),
        "max_paragraphs_per_screen": 4,
        "max_paragraph_words": 85,
        "max_section_words": 180,
        "line_height_range": (1.5, 1.7),
        "measure_ch_range": (45, 75),
        "hooks_per_100_words": 1.0,
    },
}

TRIAGE_COLUMNS: tuple[dict[str, str], ...] = (
    {
        "category": "Directional",
        "focus": "Core Strategy",
        "action_required": "Immediate Refinement",
        "default_owner": "Design Lead (Zoe)",
    },
    {
        "category": "Solvable",
        "focus": "UI / UX Polish",
        "action_required": "Direct Implementation",
        "default_owner": "Product Designer (Gemma / Tetra / Lumen)",
    },
    {
        "category": "Thought-Provoking",
        "focus": "Exploratory Ideas",
        "action_required": "Future Iterations",
        "default_owner": "UX Researcher (Sage / Flora)",
    },
)

TRIAGE_BY_CATEGORY: dict[str, dict[str, str]] = {
    row["category"]: row for row in TRIAGE_COLUMNS
}

DEFAULT_UI_METRICS: dict[str, Any] = {
    "primary_cta_count": 1,
    "prose_measure_ch": 64.0,
    "line_height_ratio": 1.6,
    "min_target_height_px": 44.0,
    "type_scale_ratio": 1.65,
    "chunk_group_counts": [4, 5, 4],
    "decision_steps": 2,
    "theme_mode": "dark",
}

STAGE_PROFILES: dict[str, dict[str, Any]] = {
    "concept": {
        "label": "Concept",
        "focus": "Rule of One, focal clarity, simplicity, and initial mood direction.",
        "primary_laws": ("rule_of_one", "simplicity", "working_memory", "form_follows_emotion"),
        "weights": {
            "rule_of_one": 0.22,
            "visual_hierarchy": 0.08,
            "simplicity": 0.18,
            "proximity_grouping": 0.08,
            "working_memory": 0.14,
            "contrast_engagement": 0.06,
            "typography_breathing": 0.04,
            "consistency_trust": 0.05,
            "low_friction_targets": 0.03,
            "form_follows_emotion": 0.12,
        },
    },
    "draft": {
        "label": "Draft",
        "focus": "Visual hierarchy, symmetry/margins, working-memory chunking, and token consistency.",
        "primary_laws": ("visual_hierarchy", "proximity_grouping", "working_memory", "consistency_trust"),
        "weights": {
            "rule_of_one": 0.12,
            "visual_hierarchy": 0.15,
            "simplicity": 0.10,
            "proximity_grouping": 0.15,
            "working_memory": 0.14,
            "contrast_engagement": 0.10,
            "typography_breathing": 0.07,
            "consistency_trust": 0.10,
            "low_friction_targets": 0.04,
            "form_follows_emotion": 0.03,
        },
    },
    "polish": {
        "label": "Polish",
        "focus": "Strict WCAG AA/AAA contrast, 50-75ch prose measure, >= 44px targets, and full craft parity.",
        "primary_laws": (
            "contrast_engagement",
            "typography_breathing",
            "low_friction_targets",
            "consistency_trust",
        ),
        "weights": {
            "rule_of_one": 0.10,
            "visual_hierarchy": 0.10,
            "simplicity": 0.10,
            "proximity_grouping": 0.10,
            "working_memory": 0.10,
            "contrast_engagement": 0.12,
            "typography_breathing": 0.12,
            "consistency_trust": 0.10,
            "low_friction_targets": 0.09,
            "form_follows_emotion": 0.07,
        },
    },
}


def _safe_float(val: Any, default: float) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return default
    f = float(val)
    return f if math.isfinite(f) else default


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(val)))


def _normalize_stage(stage: str | None) -> str:
    s = str(stage or "polish").strip().lower()
    if s not in VALID_STAGES:
        raise ValueError(f"Unsupported review stage {stage!r}; expected one of {sorted(VALID_STAGES)}")
    return s


def _normalize_density_mode(density_mode: str | None) -> str:
    d = str(density_mode or "luxury").strip().lower()
    if d not in VALID_DENSITY_MODES:
        raise ValueError(
            f"Unsupported density_mode {density_mode!r}; expected one of {sorted(VALID_DENSITY_MODES)}"
        )
    return d


def _normalize_section_type(section_type: str | None) -> str:
    st = str(section_type or "screen").strip().lower()
    if st not in VALID_SECTION_TYPES:
        raise ValueError(
            f"Unsupported section_type {section_type!r}; expected one of {sorted(VALID_SECTION_TYPES)}"
        )
    return st


def _count_words(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*", str(text or "")))


def _make_copy_flag(
    flag_id: str,
    law_number: int,
    label: str,
    category: str,
    what: str,
    why: str,
    how: str,
) -> dict[str, Any]:
    triage = TRIAGE_BY_CATEGORY[category]
    return {
        "law_id": flag_id,
        "law_number": law_number,
        "law_label": label,
        "group": "execution_craft",
        "status": "refine",
        "passed": False,
        "score": 60,
        "what": what,
        "why": why,
        "how": how,
        "category": category,
        "focus": triage["focus"],
        "action_required": triage["action_required"],
        "owner": triage["default_owner"],
        "mono_verified": False,
    }


def evaluate_copy_budget(
    copy_payload: dict[str, Any] | None = None,
    density_mode: str = "luxury",
    section_type: str = "screen",
    ui_metrics: dict[str, Any] | None = None,
    shot: dict[str, Any] | None = None,
    style_card: dict[str, Any] | None = None,
    stage: str = "polish",
) -> dict[str, Any]:
    """Evaluate copy word budgets, skimmability, and measured-confidence tone."""
    mode = _normalize_density_mode(density_mode)
    sec = _normalize_section_type(section_type)
    dial = DENSITY_DIALS[mode]
    ui = dict(DEFAULT_UI_METRICS)
    if isinstance(ui_metrics, dict):
        ui.update(ui_metrics)

    payload = dict(copy_payload) if isinstance(copy_payload, dict) else {}
    has_explicit_copy = any(
        bool(payload.get(k))
        for k in ("text", "headline", "subhead", "cta", "paragraphs", "bullets", "tier_name", "benefit")
    )

    headline = str(payload.get("headline") or "").strip()
    subhead = str(payload.get("subhead") or "").strip()
    cta = str(payload.get("cta") or "").strip()
    raw_paragraphs = payload.get("paragraphs")
    paragraphs: list[str] = (
        [str(p).strip() for p in raw_paragraphs if str(p).strip()]
        if isinstance(raw_paragraphs, list)
        else []
    )
    raw_bullets = payload.get("bullets")
    bullets: list[str] = (
        [str(b).strip() for b in raw_bullets if str(b).strip()]
        if isinstance(raw_bullets, list)
        else []
    )
    free_text = str(payload.get("text") or "").strip()
    tier_name = str(payload.get("tier_name") or "").strip()
    benefit = str(payload.get("benefit") or "").strip()

    if not has_explicit_copy:
        # Derive clean baseline copy from active shot + style card
        shot_title = str((shot or {}).get("title") or (style_card or {}).get("title") or "Zoe Studio Folio")
        shot_cap = str((shot or {}).get("caption") or "Advisory computational storyboard with deterministic GEM Spatial IR.")
        headline = shot_title
        subhead = shot_cap
        paragraphs = [shot_cap]

    parts = [headline, subhead, cta, tier_name, benefit, *paragraphs, *bullets]
    if free_text:
        parts.append(free_text)
        if not paragraphs:
            paragraphs = [p.strip() for p in re.split(r"\n\s*\n", free_text) if p.strip()]

    combined_text = "\n".join(p for p in parts if p)
    total_words = _count_words(combined_text)
    para_word_counts = [_count_words(p) for p in paragraphs]
    max_para_words = max(para_word_counts) if para_word_counts else 0
    para_count = len(paragraphs)

    # Hype qualifier check
    hype_matches = sorted({m.group(1).lower() for m in _HYPE_PATTERN.finditer(combined_text)})

    # Visual hooks check (subhead, bullets, or explicit hooks_count)
    explicit_hooks = payload.get("hooks_count")
    if explicit_hooks is not None and not isinstance(explicit_hooks, bool):
        hooks_count = max(0, int(_safe_float(explicit_hooks, 0.0)))
    else:
        hooks_count = (1 if headline or subhead else 0) + (1 if bullets else 0) + (1 if cta else 0)
    hooks_per_100 = (
        round((hooks_count * 100.0) / max(1, total_words), 2)
        if total_words > 0
        else float(hooks_count)
    )

    measure_ch = _safe_float(ui.get("prose_measure_ch"), 64.0)
    line_height = _safe_float(ui.get("line_height_ratio"), 1.6)

    flagged: list[dict[str, Any]] = []

    if hype_matches:
        flagged.append(_make_copy_flag(
            "copy_tone_hype",
            11,
            "Measured Confidence Tone",
            "Solvable",
            f"Detected hype qualifiers {hype_matches} in copy.",
            "Hype adverbs erode luxury editorial authority and reader trust.",
            "Replace hype qualifiers with sensory, measured concrete claims; cut 30-50% filler for luxury density.",
        ))

    if has_explicit_copy:
        if sec == "hero":
            lo, hi = dial["hero_words"]
            if total_words < lo or total_words > hi:
                flagged.append(_make_copy_flag(
                    "copy_hero_budget",
                    12,
                    "Hero Word Budget",
                    "Directional",
                    f"Hero copy is {total_words} words vs {mode} target {lo}-{hi}w.",
                    "Oversized or starved hero copy obscures the single focal promise.",
                    f"Tighten hero copy to {lo}-{hi} words (headline {dial['headline_words'][0]}-{dial['headline_words'][1]}w, CTA {dial['cta_words'][0]}-{dial['cta_words'][1]}w). Cut 30-50% filler for luxury density."
                    if mode == "luxury"
                    else f"Adjust hero copy to {lo}-{hi} words.",
                ))
            if headline:
                hw = _count_words(headline)
                h_lo, h_hi = dial["headline_words"]
                if hw < h_lo or hw > h_hi:
                    flagged.append(_make_copy_flag(
                        "copy_headline_budget",
                        12,
                        "Headline Word Budget",
                        "Solvable",
                        f"Headline is {hw}w vs {mode} target {h_lo}-{h_hi}w.",
                        "Long headlines dilute scannable hero hierarchy.",
                        f"Edit headline to {h_lo}-{h_hi} crisp words.",
                    ))
            if subhead:
                sw = _count_words(subhead)
                s_lo, s_hi = dial["subhead_words"]
                if sw < s_lo or sw > s_hi:
                    flagged.append(_make_copy_flag(
                        "copy_subhead_budget",
                        12,
                        "Subhead Word Budget",
                        "Solvable",
                        f"Subhead is {sw}w vs {mode} target {s_lo}-{s_hi}w.",
                        "Subheads outside target range weaken hero scannability.",
                        f"Refine hero subhead to {s_lo}-{s_hi} words.",
                    ))
            if cta:
                cw = _count_words(cta)
                c_lo, c_hi = dial["cta_words"]
                if cw < c_lo or cw > c_hi:
                    flagged.append(_make_copy_flag(
                        "copy_cta_budget",
                        12,
                        "CTA Word Budget",
                        "Solvable",
                        f"CTA label is {cw}w vs {mode} target {c_lo}-{c_hi}w.",
                        "Wordy CTA buttons add decision friction.",
                        f"Trim CTA label to {c_lo}-{c_hi} decisive action words.",
                    ))
        elif sec == "pricing":
            if tier_name:
                tw = _count_words(tier_name)
                if tw < 1 or tw > 3:
                    flagged.append(_make_copy_flag(
                        "copy_pricing_name",
                        12,
                        "Pricing Card Name Budget",
                        "Solvable",
                        f"Pricing tier name is {tw}w (target 1-3w).",
                        "Long tier names break comparison card scan.",
                        "Shorten pricing tier name to 1-3 words.",
                    ))
            if benefit:
                bw = _count_words(benefit)
                if bw < 6 or bw > 15:
                    flagged.append(_make_copy_flag(
                        "copy_pricing_benefit",
                        12,
                        "Pricing Card Benefit Budget",
                        "Solvable",
                        f"Pricing benefit line is {bw}w (target 6-15w).",
                        "Benefit copy outside 6-15w obscures tier differentiation.",
                        "Refine tier benefit sentence to 6-15 concrete words.",
                    ))
            if bullets:
                bad_bullets = [b for b in bullets if not (3 <= _count_words(b) <= 10)]
                if not (4 <= len(bullets) <= 8) or bad_bullets:
                    flagged.append(_make_copy_flag(
                        "copy_pricing_bullets",
                        12,
                        "Pricing Bullet Budget",
                        "Solvable",
                        f"Pricing card has {len(bullets)} bullets ({len(bad_bullets)} outside 3-10w each).",
                        "Pricing cards require 4-8 concise bullets of 3-10 words for instant scan.",
                        "Structure pricing bullets as 4-8 crisp lines of 3-10 words each.",
                    ))
        else:
            scope = str(payload.get("scope") or "").strip().lower()
            if scope == "minimal_screen" and "minimal_screen_words" in dial:
                lo, hi = dial["minimal_screen_words"]
            elif scope in ("page", "per_page") and "per_page_words" in dial:
                lo, hi = dial["per_page_words"]
            elif scope == "short_homepage" and "short_homepage_words" in dial:
                lo, hi = dial["short_homepage_words"]
            elif scope == "editorial_page" and "editorial_page_words" in dial:
                lo, hi = dial["editorial_page_words"]
            else:
                lo, hi = dial["per_screen_words"]

            is_page_scope = scope in ("page", "per_page", "short_homepage", "editorial_page")
            if (not is_page_scope) and total_words > dial["max_section_words"]:
                flagged.append(_make_copy_flag(
                    "copy_section_cap",
                    12,
                    "Section Word Ceiling",
                    "Directional",
                    f"Section has {total_words} words, exceeding {dial['max_section_words']}w section guard.",
                    "Dense sections turn screens into walls of text and break luxury pacing.",
                    "Cut 30-50% filler for luxury density or move deep specs into progressive disclosure."
                    if mode == "luxury"
                    else "Split section with subheads or move deep specifications into accordions.",
                ))
            elif total_words < lo or total_words > hi:
                flagged.append(_make_copy_flag(
                    "copy_screen_budget",
                    12,
                    "Screen Copy Density Budget",
                    "Directional",
                    f"Screen copy is {total_words}w vs {mode} target {lo}-{hi}w.",
                    "Copy volume drifts from the chosen density dial.",
                    "Cut 30-50% filler for luxury density."
                    if total_words > hi and mode == "luxury"
                    else f"Target {lo}-{hi} words for {mode} density.",
                ))

    if max_para_words > dial["max_paragraph_words"]:
        flagged.append(_make_copy_flag(
            "copy_paragraph_guard",
            13,
            "Paragraph Length Guard",
            "Solvable",
            f"Longest paragraph is {max_para_words}w (limit <= {dial['max_paragraph_words']}w in {mode} mode).",
            "Long paragraphs overwhelm working memory on first scan.",
            f"Split or trim paragraphs to <= {dial['max_paragraph_words']} words; cut 30-50% filler for luxury density.",
        ))

    if mode == "luxury" and para_count > dial["max_paragraphs_per_screen"]:
        flagged.append(_make_copy_flag(
            "copy_luxury_paragraph_count",
            13,
            "Luxury Screen Paragraph Limit",
            "Directional",
            f"Visible screen shows {para_count} paragraphs (luxury max is {dial['max_paragraphs_per_screen']}).",
            "More than 2 paragraphs per luxury screen crowds negative space.",
            "Keep <= 2 short paragraphs per visible screen and elevate key points to callouts.",
        ))

    if total_words >= 100 and hooks_per_100 < dial["hooks_per_100_words"]:
        flagged.append(_make_copy_flag(
            "copy_skimmability_hooks",
            14,
            "Skimmability Visual Hooks",
            "Thought-Provoking",
            f"Detected {hooks_per_100:.2f} visual hooks per 100 body words (minimum 1.0 required).",
            "Unbroken body copy lacks visual anchors for rapid scanning.",
            "Add >= 1 visual hook (3-8w subhead, 3-7 item bullet list, or callout) per 100 body words.",
        ))

    clean_stage = _normalize_stage(stage)
    measure_ok = (45.0 <= measure_ch <= 82.0) and (line_height >= 1.35) if clean_stage == "concept" else (
        (45.0 <= measure_ch <= 75.0) and (1.5 <= line_height <= 1.75)
    )
    if not measure_ok:
        flagged.append(_make_copy_flag(
            "copy_measure_lineheight",
            14,
            "Copy Measure & Line-Height",
            "Solvable",
            f"Measure is {measure_ch:.1f}ch (45-75ch) and line-height is {line_height:.2f}x (1.5-1.7x).",
            "Measure outside 45-75ch or tight line-height reduces reading comfort.",
            "Clamp prose container to 45-75ch (58-68ch ideal) and line-height 1.5-1.7x.",
        ))

    target_range = list(dial["hero_words"] if sec == "hero" else dial["per_screen_words"])
    return {
        "density_mode": mode,
        "density_label": dial["label"],
        "section_type": sec,
        "dial_spec": {
            "per_screen_words": list(dial["per_screen_words"]),
            "hero_words": list(dial["hero_words"]),
            "max_paragraphs_per_screen": dial["max_paragraphs_per_screen"],
            "max_paragraph_words": dial["max_paragraph_words"],
            "max_section_words": dial["max_section_words"],
            "line_height_range": list(dial["line_height_range"]),
            "measure_ch_range": list(dial["measure_ch_range"]),
            "hooks_per_100_words": dial["hooks_per_100_words"],
        },
        "word_count": total_words,
        "target_word_range": target_range,
        "paragraph_count": para_count,
        "max_paragraph_words": max_para_words,
        "hype_words_found": hype_matches,
        "hooks_count": hooks_count,
        "hooks_per_100_words": hooks_per_100,
        "measure_ch": round(measure_ch, 1),
        "line_height_ratio": round(line_height, 2),
        "passed": len(flagged) == 0,
        "flagged_count": len(flagged),
        "flagged_items": flagged,
    }


def _law_result(
    law_id: str,
    number: int,
    group: str,
    label: str,
    score: float,
    passed: bool,
    metrics: dict[str, Any],
    what: str,
    why: str,
    how: str,
    category: str,
    mono_audit: bool = False,
) -> dict[str, Any]:
    if category not in TRIAGE_BY_CATEGORY:
        raise ValueError(f"Invalid triage category: {category!r}")
    triage = TRIAGE_BY_CATEGORY[category]
    score_int = int(round(_clamp(score, 0.0, 100.0)))
    return {
        "id": law_id,
        "number": number,
        "group": group,
        "label": label,
        "score": score_int,
        "passed": bool(passed),
        "status": "pass" if passed else "refine",
        "metrics": metrics,
        "what": what,
        "why": why,
        "how": how,
        "category": category,
        "focus": triage["focus"],
        "action_required": triage["action_required"],
        "owner": triage["default_owner"],
        "mono_verified": mono_audit,
        "feedback": f"{what} {why} {how}".strip(),
    }


def _eval_rule_of_one(
    card: dict[str, Any],
    shot: dict[str, Any] | None,
    ui: dict[str, Any],
) -> dict[str, Any]:
    cta_count = max(0, int(_safe_float(ui.get("primary_cta_count"), 1.0)))
    anchor = (
        (shot or {}).get("focal_anchor")
        or card.get("composition", {}).get("primary_anchor")
        or {"x": 0.5, "y": 0.45}
    )
    ax = _safe_float(anchor.get("x"), 0.5)
    ay = _safe_float(anchor.get("y"), 0.45)

    ir = (shot or {}).get("gem_spatial_ir") or card.get("gem_spatial_ir") or {}
    focal_objs = [o for o in ir.get("objects", []) if o.get("role") == "focal"]
    focal_count = len(focal_objs) if focal_objs else 1

    score = 100.0
    issues: list[str] = []
    fixes: list[str] = []

    if cta_count == 0:
        score -= 28.0
        issues.append("0 primary CTAs detected in the active view.")
        fixes.append("Promote one clear primary action button (.zs-btn-primary) per section.")
    elif cta_count > 1:
        score -= min(50.0, 18.0 * (cta_count - 1))
        issues.append(f"{cta_count} competing primary CTAs detected.")
        fixes.append("Keep 1 focal .zs-btn-primary action and demote secondary controls to .zs-btn-quiet.")

    if not (0.12 <= ax <= 0.88 and 0.12 <= ay <= 0.88):
        score -= 18.0
        issues.append(f"Focal anchor ({ax:.2f}, {ay:.2f}) approaches frame edge.")
        fixes.append("Pull focal anchor inside [0.15, 0.85] safe stage coordinates.")

    if focal_count != 1:
        score -= 16.0
        issues.append(f"Spatial IR reports {focal_count} focal crests instead of 1.")
        fixes.append("Consolidate shot motif into a single dominant focal crest.")

    passed = cta_count == 1 and focal_count == 1 and score >= 75.0
    what = (
        f"Measured {cta_count} primary CTA, {focal_count} IR focal crest, and anchor ({ax:.2f}, {ay:.2f})."
        if not issues
        else " ".join(issues)
    )
    why = "Law 1 (Rule of One): competing focal actions split viewer attention and dilute intent."
    how = (
        "Maintain one primary CTA per section and a single focal anchor inside safe margins."
        if not fixes
        else " ".join(fixes)
    )
    return _law_result(
        "rule_of_one",
        1,
        "structure_perception",
        "Rule of One",
        score,
        passed,
        {
            "primary_cta_count": cta_count,
            "focal_anchor": {"x": round(ax, 4), "y": round(ay, 4)},
            "ir_focal_nodes": focal_count,
        },
        what,
        why,
        how,
        "Directional",
    )


def _eval_visual_hierarchy(
    card: dict[str, Any],
    shot: dict[str, Any] | None,
    ui: dict[str, Any],
    stage: str,
) -> dict[str, Any]:
    scale_ratio = _safe_float(ui.get("type_scale_ratio"), 1.65)
    ir = (shot or {}).get("gem_spatial_ir") or card.get("gem_spatial_ir") or {}
    roles = sorted({o.get("role", "") for o in ir.get("objects", []) if o.get("role")})
    has_layered_roles = len(set(roles) & {"ground", "frame", "focal", "title"}) >= 3

    min_scale = 1.2 if stage == "concept" else 1.35
    score = 100.0
    if scale_ratio < min_scale:
        score -= 32.0
    elif scale_ratio < 1.45:
        score -= 8.0
    if not has_layered_roles and ir.get("objects"):
        score -= 15.0

    passed = scale_ratio >= min_scale and score >= 75.0
    what = f"Typographic display-to-body ratio is {scale_ratio:.2f}x with IR strata {roles or ['stage']}."
    why = "Law 2 (Visual Hierarchy): clear scale and spatial rank guide the eye from thesis to detail."
    how = (
        "Preserve >= 1.45x heading scale over body text and distinct ground/frame/focal layers."
        if passed
        else f"Increase display/body scale ratio above {min_scale:.2f}x and separate frame vs focal roles."
    )
    return _law_result(
        "visual_hierarchy",
        2,
        "structure_perception",
        "Visual Hierarchy",
        score,
        passed,
        {"type_scale_ratio": round(scale_ratio, 2), "ir_roles": roles},
        what,
        why,
        how,
        "Directional",
    )


def _eval_simplicity(
    card: dict[str, Any],
    shot: dict[str, Any] | None,
    ui: dict[str, Any],
) -> dict[str, Any]:
    ws = _safe_float(
        ui.get("whitespace_density", card.get("proportions", {}).get("whitespace_density", 0.45)),
        0.45,
    )
    ir = (shot or {}).get("gem_spatial_ir") or card.get("gem_spatial_ir") or {}
    obj_count = len(ir.get("objects", []))

    score = 100.0
    if 0.22 <= ws <= 0.78:
        if ws < 0.28 or ws > 0.72:
            score -= 6.0
    elif ws < 0.22:
        score -= min(48.0, (0.22 - ws) * 180.0 + 12.0)
    else:
        score -= min(40.0, (ws - 0.78) * 150.0 + 10.0)

    if obj_count > 14:
        score -= min(28.0, (obj_count - 14) * 3.5)

    passed = (0.22 <= ws <= 0.78) and obj_count <= 14 and score >= 70.0
    what = f"Whitespace density is {ws:.2f} (target 0.22 to 0.78) with {obj_count} IR primitives."
    why = "Law 3 (Simplicity): excess visual clutter elevates cognitive noise and obscures focal geometry."
    if ws < 0.22:
        how = "Increase outer margins and trim secondary chrome to lift whitespace >= 0.28."
    elif ws > 0.78:
        how = "Add structured folio framing or explore denser motif balance for negative space."
    elif obj_count > 14:
        how = "Prune redundant IR objects so each shot stays at or below 14 architectural primitives."
    else:
        how = "Keep the stage lean and test spacious editorial breathing room in future cuts."
    return _law_result(
        "simplicity",
        3,
        "structure_perception",
        "Simplicity",
        score,
        passed,
        {"whitespace_density": round(ws, 4), "target_range": [0.22, 0.78], "stage_object_count": obj_count},
        what,
        why,
        how,
        "Thought-Provoking",
    )


def _eval_proximity_grouping(
    card: dict[str, Any],
    shot: dict[str, Any] | None,
    stage: str,
) -> dict[str, Any]:
    sym_data = card.get("symmetry") or {}
    bilateral = _safe_float(sym_data.get("bilateral_symmetry"), 0.78)
    balance_x = _safe_float(sym_data.get("balance_offset_x"), 0.0)

    margins = (shot or {}).get("margins") or card.get("proportions", {}).get("margins") or {}
    top_m = _safe_float(margins.get("top"), 0.10)
    bot_m = _safe_float(margins.get("bottom"), 0.12)
    inner_m = _safe_float(margins.get("inner"), 0.08)
    outer_m = _safe_float(margins.get("outer"), 0.08)

    col_rhythm = card.get("proportions", {}).get("column_rhythm") or {}
    regularity = _safe_float(col_rhythm.get("regularity"), 0.78)
    columns = int(col_rhythm.get("columns", 2) or 1)

    score = 100.0
    sym_floor = 0.45 if stage == "concept" else 0.55
    if bilateral < sym_floor:
        score -= min(30.0, (sym_floor - bilateral) * 75.0)
    if abs(balance_x) > 0.35:
        score -= min(18.0, (abs(balance_x) - 0.35) * 40.0)

    horiz_margin = inner_m + outer_m
    vert_margin = top_m + bot_m
    if horiz_margin < 0.035 or horiz_margin > 0.65:
        score -= 22.0
    if vert_margin < 0.035 or vert_margin > 0.65:
        score -= 22.0
    if regularity < 0.55 and stage != "concept":
        if bilateral >= 0.85 and abs(balance_x) <= 0.15:
            score -= 5.0
        else:
            score -= min(18.0, (0.55 - regularity) * 40.0)

    passed = score >= 70.0 and (0.035 <= horiz_margin <= 0.65) and (0.035 <= vert_margin <= 0.65)
    what = (
        f"Bilateral symmetry {bilateral:.2f}, balance {balance_x:+.2f}, "
        f"margins ({top_m:.2f}/{bot_m:.2f}/{inner_m:.2f}/{outer_m:.2f}), {columns} columns."
    )
    why = "Law 4 (Proximity & Grouping): proportional margins and paired columns clarify spatial kinship."
    how = (
        "Preserve current folio margins and gutter alignment."
        if passed
        else "Rebalance inner/outer margins and align paired columns around the central folio axis."
    )
    return _law_result(
        "proximity_grouping",
        4,
        "structure_perception",
        "Proximity & Grouping",
        score,
        passed,
        {
            "bilateral_symmetry": round(bilateral, 4),
            "balance_offset_x": round(balance_x, 4),
            "margins": {
                "top": round(top_m, 4),
                "bottom": round(bot_m, 4),
                "inner": round(inner_m, 4),
                "outer": round(outer_m, 4),
            },
            "columns": columns,
            "column_regularity": round(regularity, 4),
        },
        what,
        why,
        how,
        "Directional",
    )


def _eval_working_memory(
    sequence: dict[str, Any] | None,
    ui: dict[str, Any],
) -> dict[str, Any]:
    raw_groups = ui.get("chunk_group_counts")
    if isinstance(raw_groups, list) and raw_groups:
        group_counts = [max(0, int(_safe_float(g, 0.0))) for g in raw_groups]
    else:
        shot_count = len((sequence or {}).get("shots", [])) or 3
        group_counts = [shot_count, 5]

    max_chunk = max(group_counts) if group_counts else 0
    score = 100.0
    if max_chunk > 7:
        score -= min(48.0, (max_chunk - 7) * 8.0 + 14.0)

    passed = max_chunk <= 7 and score >= 70.0
    what = f"Grouped item counts are {group_counts} (max {max_chunk} items per group, budget <= 7)."
    why = "Law 5 (Respect Working Memory): lists above 7 items overwhelm immediate scan recall."
    how = (
        "Keep navigation, swatch chips, and law groups chunked in 4 to 7 items."
        if passed
        else f"Split the {max_chunk}-item group into sub-clusters of 4 to 7 items."
    )
    return _law_result(
        "working_memory",
        5,
        "structure_perception",
        "Respect Working Memory",
        score,
        passed,
        {"chunk_group_counts": group_counts, "max_chunk_items": max_chunk, "chunk_budget": 7},
        what,
        why,
        how,
        "Solvable",
    )


def _eval_contrast_engagement(
    card: dict[str, Any],
    shot: dict[str, Any] | None,
    stage: str,
) -> dict[str, Any]:
    themes = card.get("themes") or {}
    wcag_audit = card.get("wcag_audit") or {}

    def _measure_mode(mode_name: str) -> tuple[bool, dict[str, float]]:
        pal = themes.get(mode_name) or {}
        if not pal and mode_name == "dark":
            pal = (shot or {}).get("resolved_palette") or {}
        try:
            ratios = {
                "ink_on_ground": round(contrast_ratio(pal["ink"], pal["ground"]), 2),
                "ink_on_surface": round(contrast_ratio(pal["ink"], pal["surface"]), 2),
                "ink_soft_on_surface": round(contrast_ratio(pal["ink_soft"], pal["surface"]), 2),
                "accent_primary_on_surface": round(contrast_ratio(pal["accent_primary"], pal["surface"]), 2),
                "accent_ink_on_accent_primary": round(contrast_ratio(pal["accent_ink"], pal["accent_primary"]), 2),
            }
        except Exception:
            ratios = {
                "ink_on_ground": 1.0,
                "ink_on_surface": 1.0,
                "ink_soft_on_surface": 1.0,
                "accent_primary_on_surface": 1.0,
                "accent_ink_on_accent_primary": 1.0,
            }
        ok = (
            ratios["ink_on_ground"] >= 7.0
            and ratios["ink_on_surface"] >= 7.0
            and ratios["ink_soft_on_surface"] >= 4.5
            and ratios["accent_primary_on_surface"] >= 4.5
            and ratios["accent_ink_on_accent_primary"] >= 4.5
        )
        return ok, ratios

    dark_ok, dark_ratios = _measure_mode("dark")
    light_ok, light_ratios = _measure_mode("light")

    score = 100.0
    penalty_scale = 0.45 if stage == "concept" else (0.75 if stage == "draft" else 1.0)
    for _, ok, ratios in (("dark", dark_ok, dark_ratios), ("light", light_ok, light_ratios)):
        if not ok:
            if ratios["ink_on_ground"] < 7.0:
                score -= min(20.0, (7.0 - ratios["ink_on_ground"]) * 5.0) * penalty_scale
            if ratios["ink_on_surface"] < 7.0:
                score -= min(18.0, (7.0 - ratios["ink_on_surface"]) * 5.0) * penalty_scale
            if ratios["accent_primary_on_surface"] < 4.5:
                score -= min(18.0, (4.5 - ratios["accent_primary_on_surface"]) * 7.0) * penalty_scale
            if ratios["accent_ink_on_accent_primary"] < 4.5:
                score -= min(18.0, (4.5 - ratios["accent_ink_on_accent_primary"]) * 7.0) * penalty_scale
            if ratios["ink_soft_on_surface"] < 4.5:
                score -= min(12.0, (4.5 - ratios["ink_soft_on_surface"]) * 6.0) * penalty_scale

    all_ok = dark_ok and light_ok and bool(wcag_audit.get("all_pass", True))
    passed = all_ok if stage == "polish" else (all_ok or (dark_ratios["ink_on_ground"] >= 4.5 and light_ratios["ink_on_ground"] >= 4.5))
    what = (
        f"Dark ink/ground {dark_ratios['ink_on_ground']}:1, accent {dark_ratios['accent_primary_on_surface']}:1; "
        f"Light ink/ground {light_ratios['ink_on_ground']}:1, accent {light_ratios['accent_primary_on_surface']}:1."
    )
    why = "Law 6 (Contrast Sparks Engagement): decisive foreground/accent separation drives immediate legibility."
    how = (
        "WCAG AAA text (>= 7.0:1) and AA accents (>= 4.5:1) pass in both Dark and Light themes."
        if all_ok
        else "Run Aesthetics Extractor contrast solver to lift ink >= 7.0:1 and accents >= 4.5:1 across both modes."
    )
    return _law_result(
        "contrast_engagement",
        6,
        "execution_craft",
        "Contrast Sparks Engagement",
        score,
        passed,
        {"dark": dark_ratios, "light": light_ratios, "dark_pass": dark_ok, "light_pass": light_ok},
        what,
        why,
        how,
        "Solvable",
        mono_audit=True,
    )


def _eval_typography_breathing(
    shot: dict[str, Any] | None,
    ui: dict[str, Any],
    stage: str,
) -> dict[str, Any]:
    measure_ch = _safe_float(ui.get("prose_measure_ch"), 64.0)
    line_height = _safe_float(ui.get("line_height_ratio"), 1.6)
    caption_len = len(str((shot or {}).get("caption", "")))

    score = 100.0
    mult = 0.45 if stage == "concept" else (0.75 if stage == "draft" else 1.0)
    if 58.0 <= measure_ch <= 68.0:
        pass
    elif 50.0 <= measure_ch <= 75.0:
        score -= 4.0 * mult
    elif measure_ch < 50.0:
        score -= min(30.0, (50.0 - measure_ch) * 1.4 + 8.0) * mult
    else:
        score -= min(42.0, (measure_ch - 75.0) * 1.5 + 14.0) * mult

    if line_height < 1.5:
        score -= min(32.0, (1.5 - line_height) * 80.0 + 10.0) * mult

    if caption_len > 180:
        score -= 10.0 * mult

    strict_ok = (50.0 <= measure_ch <= 75.0) and line_height >= 1.5 and score >= 70.0
    passed = strict_ok if stage == "polish" else (45.0 <= measure_ch <= 82.0 and line_height >= 1.35)
    what = f"Prose measure is {measure_ch:.1f}ch (50-75ch guardrail, 58-68ch target) at {line_height:.2f} line-height."
    why = "Law 7 (Typography Must Breathe): controlled line length and airy leading prevent horizontal scan fatigue."
    how = (
        "Maintain max-width: 64ch and line-height >= 1.5 across leads and cards."
        if strict_ok
        else "Clamp prose blocks to max-width: 64ch (58-68ch) and raise line-height to >= 1.55."
    )
    return _law_result(
        "typography_breathing",
        7,
        "execution_craft",
        "Typography Must Breathe",
        score,
        passed,
        {
            "prose_measure_ch": round(measure_ch, 1),
            "target_measure_ch": [58, 68],
            "allowed_measure_ch": [50, 75],
            "line_height_ratio": round(line_height, 2),
            "caption_chars": caption_len,
        },
        what,
        why,
        how,
        "Solvable",
    )


def _eval_consistency_trust(
    card: dict[str, Any],
    shot: dict[str, Any] | None,
    sequence: dict[str, Any] | None,
) -> dict[str, Any]:
    score = 100.0
    continuity_ok = True
    if isinstance(sequence, dict):
        cont = sequence.get("continuity") or {}
        continuity_ok = bool(cont.get("passed", True))
        if not continuity_ok:
            score -= 35.0

    ir_ok = True
    if isinstance(shot, dict) and isinstance(shot.get("ir_verification"), dict):
        ir_ok = bool(shot["ir_verification"].get("passed", True))
        if not ir_ok:
            score -= 30.0

    locked_inv = card.get("locked_invariants") or {}
    palette_locked = bool(locked_inv.get("lock_palette", True))
    margins_locked = bool(locked_inv.get("lock_margins", True))
    if not palette_locked:
        score -= 12.0
    if not margins_locked:
        score -= 10.0

    passed = continuity_ok and ir_ok and score >= 75.0
    what = (
        f"Continuity={continuity_ok}, GEM IR={ir_ok}, "
        f"lock_palette={palette_locked}, lock_margins={margins_locked}."
    )
    why = "Law 8 (Consistency Builds Trust): uniform palette tokens and verified spatial geometry unify multi-shot stories."
    how = (
        "Keep Style Ingredient invariants locked across all timeline shots."
        if passed
        else "Enable lock_palette/lock_margins and recompile sequence to resolve continuity or IR drift."
    )
    return _law_result(
        "consistency_trust",
        8,
        "execution_craft",
        "Consistency Builds Trust",
        score,
        passed,
        {
            "continuity_passed": continuity_ok,
            "ir_passed": ir_ok,
            "lock_palette": palette_locked,
            "lock_margins": margins_locked,
        },
        what,
        why,
        how,
        "Solvable",
        mono_audit=True,
    )


def _eval_low_friction_targets(ui: dict[str, Any], stage: str) -> dict[str, Any]:
    min_target_px = _safe_float(ui.get("min_target_height_px"), 44.0)
    decision_steps = max(1, int(_safe_float(ui.get("decision_steps"), 2.0)))

    score = 100.0
    mult = 0.4 if stage == "concept" else (0.75 if stage == "draft" else 1.0)
    if min_target_px < 44.0:
        score -= min(45.0, (44.0 - min_target_px) * 3.0 + 12.0) * mult
    if decision_steps > 3:
        score -= min(25.0, (decision_steps - 3) * 8.0) * mult

    strict_ok = min_target_px >= 44.0 and score >= 75.0
    passed = strict_ok if stage == "polish" else (min_target_px >= 36.0)
    what = f"Smallest primary target height is {min_target_px:.0f}px (>= 44px required) with {decision_steps}-step flow."
    why = "Law 9 (Friction Is the Enemy of Conversion): undersized click targets and extra steps stall momentum."
    how = (
        "All primary buttons and controls meet >= 44px hit height."
        if strict_ok
        else "Set min-height: 44px on primary buttons, inputs, and selects and trim steps <= 3."
    )
    return _law_result(
        "low_friction_targets",
        9,
        "execution_craft",
        "Friction Is the Enemy of Conversion",
        score,
        passed,
        {"min_target_height_px": round(min_target_px, 1), "required_min_px": 44, "decision_steps": decision_steps},
        what,
        why,
        how,
        "Solvable",
    )


def _eval_form_follows_emotion(
    card: dict[str, Any],
    shot: dict[str, Any] | None,
) -> dict[str, Any]:
    comp = card.get("composition") or {}
    sym = card.get("symmetry") or {}
    bilateral = _safe_float(sym.get("bilateral_symmetry"), 0.75)
    thirds = _safe_float(comp.get("thirds_alignment"), 0.55)
    stroke_sig = str(comp.get("stroke_weight_signature") or "medium")
    has_frame = bool(comp.get("has_border_frame", True))
    mood = str((shot or {}).get("audio_mood") or card.get("mood") or "ruby")

    score = 86.0
    if bilateral >= 0.72 or thirds >= 0.60:
        score += 8.0
    if has_frame:
        score += 4.0
    if stroke_sig in {"fine", "medium", "hairline"}:
        score += 2.0
    if bilateral < 0.45 and thirds < 0.40:
        score -= 22.0

    passed = score >= 75.0
    what = (
        f"Mood '{mood}' pairs {stroke_sig} stroke weight, border_frame={has_frame}, "
        f"symmetry={bilateral:.2f}, thirds={thirds:.2f}."
    )
    why = "Law 10 (Form Follows Emotion): fine-press proportions and harmonic cadence align craft with intent."
    how = (
        "Explore contrasting framing presets (folio-spread vs 16:9) if emotional pacing shifts in future studies."
        if passed
        else "Anchor the subject on a rule-of-thirds intersection or refine bilateral framing."
    )
    return _law_result(
        "form_follows_emotion",
        10,
        "execution_craft",
        "Form Follows Emotion",
        score,
        passed,
        {
            "mood": mood,
            "stroke_weight_signature": stroke_sig,
            "has_border_frame": has_frame,
            "bilateral_symmetry": round(bilateral, 4),
            "thirds_alignment": round(thirds, 4),
        },
        what,
        why,
        how,
        "Thought-Provoking",
    )


def _score_to_grade(score: int) -> str:
    if score >= 90:
        return "Exemplary"
    if score >= 78:
        return "Strong"
    if score >= 62:
        return "Refine"
    return "Needs Rework"


def _build_triage_matrix(what_why_how: list[dict[str, Any]]) -> dict[str, Any]:
    columns: list[dict[str, Any]] = []
    for col_meta in TRIAGE_COLUMNS:
        cat = col_meta["category"]
        col_items = [item for item in what_why_how if item["category"] == cat]
        columns.append({
            "category": cat,
            "focus": col_meta["focus"],
            "action_required": col_meta["action_required"],
            "default_owner": col_meta["default_owner"],
            "item_count": len(col_items),
            "failing_count": sum(1 for it in col_items if not it["passed"]),
            "items": col_items,
        })
    return {
        "columns": columns,
        "verifier_audit": "Mono (2, -1) [sm124] audits formal verification, WCAG contrast, and safety invariants.",
    }


def _build_action_log(what_why_how: list[dict[str, Any]], stage: str, card_title: str) -> list[dict[str, Any]]:
    priority_rank = {"Directional": ("P1", 1), "Solvable": ("P2", 2), "Thought-Provoking": ("P3", 3)}
    failing = [item for item in what_why_how if not item["passed"]]
    entries: list[dict[str, Any]] = []
    if failing:
        failing.sort(key=lambda it: (priority_rank[it["category"]][1], it["law_number"]))
        for item in failing:
            prio, _ = priority_rank[item["category"]]
            entries.append({
                "priority": prio,
                "owner": item["owner"],
                "category": item["category"],
                "law_id": item["law_id"],
                "status": item["status"],
                "next_step": f"[{item['law_number']}. {item['law_label']}] {item['how']}",
            })
    else:
        entries.append({
            "priority": "P0",
            "owner": "Design Lead (Zoe)",
            "category": "Directional",
            "law_id": "all_10_laws",
            "status": "pass",
            "next_step": f"All 10 Zoe CRI Design Laws pass for '{card_title}' ({stage} stage); export verified artifacts.",
        })
    return entries


def _render_markdown_report(
    brief: dict[str, Any],
    overall_score: int,
    grade: str,
    what_why_how: list[dict[str, Any]],
    triage_matrix: dict[str, Any],
    action_log: list[dict[str, Any]],
    final_signoff: str,
    copy_budget: dict[str, Any] | None = None,
) -> str:
    lines: list[str] = [
        "# Zoe Creative Director Critique Master Report",
        "",
        f"**Overall Score:** {overall_score}/100 ({grade}) | **Stage:** {brief['stage_label']}",
        "",
        "## Part 1: Creative Brief",
        f"- **Goals & Metrics:** {brief['goals_and_metrics']}",
        f"- **Audience & Friction:** {brief['audience_and_friction']}",
        f"- **Constraints & Scope:** {brief['constraints_and_scope']}",
        f"- **Stage Focus:** {brief['focus']}",
    ]
    if copy_budget:
        lines.extend([
            f"- **Density Mode:** {copy_budget['density_label']} (`{copy_budget['density_mode']}`, section `{copy_budget['section_type']}`)",
            f"- **Copy Word Budget:** {copy_budget['word_count']}w (target {copy_budget['target_word_range'][0]}-{copy_budget['target_word_range'][1]}w) | Hype words: {copy_budget['hype_words_found'] or 'none'}",
        ])
    lines.extend([
        "",
        "## Part 2: What / Why / How (10 Zoe CRI Design Laws & Copy Budgets)",
    ])
    for item in what_why_how:
        lines.extend([
            f"### {item['law_number']}. {item['law_label']} [{item['status'].upper()} | {item['score']}/100 | {item['category']}]",
            f"- **What:** {item['what']}",
            f"- **Why:** {item['why']}",
            f"- **How:** {item['how']}",
            f"- **Owner:** {item['owner']} ({item['action_required']})",
            "",
        ])

    lines.extend([
        "## Part 3: 3-Column Triage Matrix",
        "| Category | Focus | Action Required | Default Owner | Items (Failing) |",
        "|---|---|---|---|---|",
    ])
    for col in triage_matrix["columns"]:
        lines.append(
            f"| {col['category']} | {col['focus']} | {col['action_required']} | "
            f"{col['default_owner']} | {col['item_count']} ({col['failing_count']}) |"
        )
    lines.extend([
        "",
        f"*{triage_matrix['verifier_audit']}*",
        "",
        "## Part 4: Prioritized Action Log & Designer Autonomy",
    ])
    for entry in action_log:
        lines.append(
            f"- **[{entry['priority']}] ({entry['category']}) {entry['owner']}:** {entry['next_step']}"
        )
    lines.extend([
        "",
        "### Final Sign-Off & Designer Autonomy",
        final_signoff,
    ])
    return "\n".join(lines)


def review_studio_state(
    style_card: dict[str, Any],
    shot: dict[str, Any] | None = None,
    sequence: dict[str, Any] | None = None,
    ui_metrics: dict[str, Any] | None = None,
    goal: str = "",
    stage: str = "polish",
    brief: dict[str, Any] | None = None,
    density_mode: str = "luxury",
    section_type: str = "screen",
    copy_payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Evaluate Style Card + Storyboard + UI + Copy Density across the 4-Part Critique Schema."""
    if not isinstance(style_card, dict):
        raise ValueError("style_card must be a dict")

    brief_in = dict(brief) if isinstance(brief, dict) else {}
    raw_stage = brief_in.get("stage", stage)
    clean_stage = _normalize_stage(str(raw_stage))
    profile = STAGE_PROFILES[clean_stage]

    goals_and_metrics = str(
        brief_in.get("goals_and_metrics")
        or goal
        or "Deliver high-contrast, scannable storyboard craft with verified GEM Spatial IR."
    ).strip()[:280]
    audience_and_friction = str(
        brief_in.get("audience_and_friction")
        or "Creative directors and researchers inspecting local plates with <= 3 click steps."
    ).strip()[:280]
    constraints_and_scope = str(
        brief_in.get("constraints_and_scope")
        or "Local-first loopback studio, strict CSP 'self', WCAG AA/AAA, zero cloud uploads."
    ).strip()[:280]

    part1_brief = {
        "goals_and_metrics": goals_and_metrics,
        "audience_and_friction": audience_and_friction,
        "constraints_and_scope": constraints_and_scope,
        "stage": clean_stage,
        "stage_label": profile["label"],
        "focus": profile["focus"],
    }

    merged_ui = dict(DEFAULT_UI_METRICS)
    if isinstance(sequence, dict) and "theme_mode" in sequence:
        merged_ui["theme_mode"] = sequence["theme_mode"]
    if isinstance(ui_metrics, dict):
        merged_ui.update(ui_metrics)

    active_shot = shot
    if active_shot is None and isinstance(sequence, dict):
        shots = sequence.get("shots") or []
        if shots:
            active_shot = shots[0]

    laws = [
        _eval_rule_of_one(style_card, active_shot, merged_ui),
        _eval_visual_hierarchy(style_card, active_shot, merged_ui, clean_stage),
        _eval_simplicity(style_card, active_shot, merged_ui),
        _eval_proximity_grouping(style_card, active_shot, clean_stage),
        _eval_working_memory(sequence, merged_ui),
        _eval_contrast_engagement(style_card, active_shot, clean_stage),
        _eval_typography_breathing(active_shot, merged_ui, clean_stage),
        _eval_consistency_trust(style_card, active_shot, sequence),
        _eval_low_friction_targets(merged_ui, clean_stage),
        _eval_form_follows_emotion(style_card, active_shot),
    ]

    eff_density = str(brief_in.get("density_mode") or density_mode or "luxury")
    eff_section = str(brief_in.get("section_type") or section_type or "screen")
    copy_budget = evaluate_copy_budget(
        copy_payload=copy_payload,
        density_mode=eff_density,
        section_type=eff_section,
        ui_metrics=merged_ui,
        shot=active_shot,
        style_card=style_card,
        stage=clean_stage,
    )

    if copy_budget["flagged_items"]:
        # Fold copy-budget and hype-word violations into typography_breathing & overall review verdict
        tb_law = next((l for l in laws if l["id"] == "typography_breathing"), None)
        penalty = min(40, 10 * len(copy_budget["flagged_items"]))
        if tb_law is not None:
            tb_law["score"] = max(0, int(tb_law["score"]) - penalty)
            tb_law["passed"] = False
            tb_law["status"] = "refine"
            tb_law["what"] = (
                f"{tb_law['what']} Copy budget flagged {copy_budget['flagged_count']} item(s)."
            )
            tb_law["how"] = copy_budget["flagged_items"][0]["how"]
            tb_law["feedback"] = f"{tb_law['what']} {tb_law['why']} {tb_law['how']}".strip()

    weights = profile["weights"]
    weighted_sum = sum(l["score"] * weights[l["id"]] for l in laws)
    if copy_budget["flagged_items"]:
        weighted_sum -= min(32.0, 7.0 * len(copy_budget["flagged_items"]))
    overall = int(round(_clamp(weighted_sum, 0.0, 100.0)))
    passed_count = sum(1 for l in laws if l["passed"])
    all_passed = (passed_count == len(laws)) and bool(copy_budget["passed"])
    grade = _score_to_grade(overall)

    what_why_how = [
        {
            "law_id": l["id"],
            "law_number": l["number"],
            "law_label": l["label"],
            "group": l["group"],
            "status": l["status"],
            "passed": l["passed"],
            "score": l["score"],
            "what": l["what"],
            "why": l["why"],
            "how": l["how"],
            "category": l["category"],
            "focus": l["focus"],
            "action_required": l["action_required"],
            "owner": l["owner"],
            "mono_verified": l["mono_verified"],
        }
        for l in laws
    ]

    if copy_budget["flagged_items"]:
        what_why_how.extend(copy_budget["flagged_items"])

    triage_matrix = _build_triage_matrix(what_why_how)
    card_title = str(style_card.get("title") or "Untitled Card")
    action_log = _build_action_log(what_why_how, clean_stage, card_title)

    final_signoff = (
        "Final Sign-Off & Designer Autonomy: designer_autonomy=True, advisory_only=True. "
        "This critique is strictly advisory; the human designer retains full authority to accept, "
        "adapt, or override every recommendation."
    )

    markdown_report = _render_markdown_report(
        brief=part1_brief,
        overall_score=overall,
        grade=grade,
        what_why_how=what_why_how,
        triage_matrix=triage_matrix,
        action_log=action_log,
        final_signoff=final_signoff,
        copy_budget=copy_budget,
    )

    actions = [entry["next_step"] for entry in action_log]

    exportable_json = {
        "contract": CREATIVE_DIRECTOR_CONTRACT,
        "brief": part1_brief,
        "copy_budget": copy_budget,
        "overall_score": overall,
        "grade": grade,
        "what_why_how": what_why_how,
        "triage_matrix": triage_matrix,
        "action_log": action_log,
        "designer_autonomy": True,
        "advisory_only": True,
        "final_signoff": final_signoff,
    }

    return {
        "contract": CREATIVE_DIRECTOR_CONTRACT,
        "brief": part1_brief,
        "copy_budget": copy_budget,
        "stage_context": {
            "stage": clean_stage,
            "stage_label": profile["label"],
            "focus": profile["focus"],
            "goal": goals_and_metrics,
            "primary_laws": list(profile["primary_laws"]),
        },
        "style_card_id": style_card.get("id", ""),
        "style_card_title": card_title,
        "shot_id": (active_shot or {}).get("shot_id", ""),
        "sequence_id": (sequence or {}).get("sequence_id", ""),
        "overall_score": overall,
        "grade": grade,
        "passed": all_passed,
        "passed_laws": passed_count,
        "total_laws": len(laws),
        "groups": {
            "structure_perception": [l for l in laws if l["group"] == "structure_perception"],
            "execution_craft": [l for l in laws if l["group"] == "execution_craft"],
        },
        "laws": laws,
        "laws_by_id": {law["id"]: law for law in laws},
        "what_why_how": what_why_how,
        "triage_matrix": triage_matrix,
        "action_log": action_log,
        "action_items": actions,
        "decision_log": {
            "stage": clean_stage,
            "goal": goals_and_metrics,
            "next_steps": actions,
            "designer_autonomy": True,
            "creator_final_authority": True,
            "advisory_only": True,
            "markdown_summary": markdown_report,
            "json_summary": json.dumps(exportable_json, indent=2, ensure_ascii=False),
        },
        "markdown_report": markdown_report,
        "json_report": json.dumps(exportable_json, indent=2, ensure_ascii=False),
        "designer_autonomy": True,
        "creator_final_authority": True,
        "advisory_only": True,
        "final_signoff": final_signoff,
        "council_signoff": {
            "lead": "Zoe (0, 0) [ruby]",
            "support": "Sage (-1, 1) [hat]",
            "verifier": "Mono (2, -1) [sm124]",
        },
        "honest_notice": HONEST_NOTICE,
        "constitutional": dict(CONSTITUTIONAL_INVARIANTS),
    }
