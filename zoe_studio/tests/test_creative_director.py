"""Tests for the Zoe Creative Director Review engine (10 CRI Laws + 4-Part Critique Template)."""
from __future__ import annotations

import copy
import json

import pytest

from zoe_studio.constants import CONSTITUTIONAL_INVARIANTS
from zoe_studio.creative_director import (
    CREATIVE_DIRECTOR_CONTRACT,
    review_studio_state,
)
from zoe_studio.engine import StudioEngine


def test_four_part_template_and_all_ten_laws_pass_on_clean_studio(isolated_engine: StudioEngine) -> None:
    status = isolated_engine.get_status()
    card = next(c for c in status["vault"] if c["id"] == "preset_daylight_botanical_vellum")
    seq = isolated_engine.update_sequence({"primary_style_card_id": card["id"], "theme_mode": "light"})
    shot = seq["shots"][0]

    review = review_studio_state(
        style_card=card,
        shot=shot,
        sequence=seq,
        brief={
            "goals_and_metrics": "Confirm high-contrast editorial folio readiness.",
            "audience_and_friction": "Creative directors reviewing plates in <= 3 steps.",
            "constraints_and_scope": "Loopback only, strict CSP self, WCAG AA/AAA.",
            "stage": "polish",
        },
        ui_metrics={
            "primary_cta_count": 1,
            "prose_measure_ch": 64.0,
            "line_height_ratio": 1.6,
            "min_target_height_px": 44.0,
            "type_scale_ratio": 1.65,
            "chunk_group_counts": [3, 5, 5],
            "decision_steps": 2,
            "theme_mode": "light",
        },
    )

    assert review["contract"] == CREATIVE_DIRECTOR_CONTRACT
    assert review["constitutional"] == CONSTITUTIONAL_INVARIANTS
    assert review["designer_autonomy"] is True
    assert review["creator_final_authority"] is True
    assert review["advisory_only"] is True
    assert review["total_laws"] == 10
    assert review["passed_laws"] == 10
    assert review["passed"] is True
    assert review["overall_score"] >= 90
    assert review["grade"] == "Exemplary"

    # Part 1: Brief
    assert review["brief"]["stage"] == "polish"
    assert "goals_and_metrics" in review["brief"]
    assert "audience_and_friction" in review["brief"]
    assert "constraints_and_scope" in review["brief"]

    # Part 2: 10 laws grouped 5 + 5 with what/why/how + triage metadata
    assert len(review["groups"]["structure_perception"]) == 5
    assert len(review["groups"]["execution_craft"]) == 5
    assert len(review["what_why_how"]) == 10
    for item in review["what_why_how"]:
        assert item["what"]
        assert item["why"]
        assert item["how"]
        assert item["category"] in {"Directional", "Solvable", "Thought-Provoking"}
        assert item["focus"] in {"Core Strategy", "UI / UX Polish", "Exploratory Ideas"}
        assert item["action_required"] in {"Immediate Refinement", "Direct Implementation", "Future Iterations"}
        assert item["owner"]

    # Part 3: 3-Column Triage Matrix
    cols = {c["category"]: c for c in review["triage_matrix"]["columns"]}
    assert set(cols.keys()) == {"Directional", "Solvable", "Thought-Provoking"}
    assert cols["Directional"]["focus"] == "Core Strategy"
    assert cols["Directional"]["action_required"] == "Immediate Refinement"
    assert "Zoe" in cols["Directional"]["default_owner"]
    assert cols["Solvable"]["focus"] == "UI / UX Polish"
    assert cols["Solvable"]["action_required"] == "Direct Implementation"
    assert "Gemma" in cols["Solvable"]["default_owner"]
    assert cols["Thought-Provoking"]["focus"] == "Exploratory Ideas"
    assert cols["Thought-Provoking"]["action_required"] == "Future Iterations"
    assert "Sage" in cols["Thought-Provoking"]["default_owner"]
    assert "Mono" in review["triage_matrix"]["verifier_audit"]

    # Part 4: Action log + Markdown + JSON exports
    assert len(review["action_log"]) >= 1
    assert "Final Sign-Off & Designer Autonomy" in review["final_signoff"]
    assert "# Zoe Creative Director Critique Master Report" in review["markdown_report"]
    assert "## Part 1: Creative Brief" in review["markdown_report"]
    assert "## Part 2: What / Why / How" in review["markdown_report"]
    assert "## Part 3: 3-Column Triage Matrix" in review["markdown_report"]
    assert "## Part 4: Prioritized Action Log" in review["markdown_report"]
    assert "\u2014" not in review["markdown_report"]

    parsed_json = json.loads(review["json_report"])
    assert parsed_json["designer_autonomy"] is True
    assert parsed_json["advisory_only"] is True


def test_stage_calibration_and_law_violations(isolated_engine: StudioEngine) -> None:
    status = isolated_engine.get_status()
    card = copy.deepcopy(status["vault"][0])
    seq = copy.deepcopy(status["sequence"])
    shot = seq["shots"][0]

    # Introduce polish & structural violations
    bad_card = copy.deepcopy(card)
    bad_card["themes"]["dark"]["ink"] = "#242632"
    bad_card["themes"]["dark"]["ground"] = "#1b1d26"
    bad_card["proportions"]["whitespace_density"] = 0.10
    bad_card["symmetry"]["bilateral_symmetry"] = 0.30
    bad_card["composition"]["thirds_alignment"] = 0.20

    bad_seq = copy.deepcopy(seq)
    bad_seq["continuity"]["passed"] = False

    bad_ui = {
        "primary_cta_count": 4,
        "prose_measure_ch": 96.0,
        "line_height_ratio": 1.15,
        "min_target_height_px": 28.0,
        "type_scale_ratio": 1.05,
        "chunk_group_counts": [12, 9],
        "decision_steps": 5,
        "theme_mode": "dark",
    }

    polish_review = review_studio_state(
        style_card=bad_card,
        shot=shot,
        sequence=bad_seq,
        ui_metrics=bad_ui,
        stage="polish",
    )
    assert polish_review["passed"] is False
    assert polish_review["passed_laws"] <= 2
    assert polish_review["laws_by_id"]["rule_of_one"]["passed"] is False
    assert polish_review["laws_by_id"]["visual_hierarchy"]["passed"] is False
    assert polish_review["laws_by_id"]["simplicity"]["passed"] is False
    assert polish_review["laws_by_id"]["proximity_grouping"]["passed"] is False
    assert polish_review["laws_by_id"]["working_memory"]["passed"] is False
    assert polish_review["laws_by_id"]["contrast_engagement"]["passed"] is False
    assert polish_review["laws_by_id"]["typography_breathing"]["passed"] is False
    assert polish_review["laws_by_id"]["consistency_trust"]["passed"] is False
    assert polish_review["laws_by_id"]["low_friction_targets"]["passed"] is False
    assert polish_review["laws_by_id"]["form_follows_emotion"]["passed"] is False

    # Action log prioritizes P1 Directional before P2 Solvable before P3 Thought-Provoking
    prios = [entry["priority"] for entry in polish_review["action_log"]]
    assert prios == sorted(prios)

    # Concept stage relaxes polish-specific penalties while keeping Rule of One strict
    concept_review = review_studio_state(
        style_card=card,
        shot=shot,
        sequence=seq,
        ui_metrics={
            "primary_cta_count": 1,
            "prose_measure_ch": 78.0,
            "line_height_ratio": 1.4,
            "min_target_height_px": 38.0,
            "chunk_group_counts": [4, 5],
        },
        stage="concept",
    )
    assert concept_review["brief"]["stage"] == "concept"
    assert concept_review["laws_by_id"]["typography_breathing"]["passed"] is True
    assert concept_review["laws_by_id"]["low_friction_targets"]["passed"] is True


def test_invalid_stage_rejected(isolated_engine: StudioEngine) -> None:
    card = isolated_engine.list_vault()[0]
    with pytest.raises(ValueError, match="Unsupported review stage"):
        review_studio_state(card, stage="unknown-stage")
    with pytest.raises(ValueError, match="Unsupported density_mode"):
        review_studio_state(card, density_mode="maximalist")


def test_luxury_editorial_utility_copy_budgets_and_hype_linter(isolated_engine: StudioEngine) -> None:
    status = isolated_engine.get_status()
    card = next(c for c in status["vault"] if c["id"] == "preset_daylight_botanical_vellum")
    seq = isolated_engine.update_sequence({"primary_style_card_id": card["id"], "theme_mode": "light"})
    shot = seq["shots"][0]

    # 1. Clean Luxury Hero (25-60w, headline 3-7w, CTA 2-4w, zero hype words)
    clean_hero = review_studio_state(
        style_card=card,
        shot=shot,
        sequence=seq,
        density_mode="luxury",
        section_type="hero",
        copy_payload={
            "headline": "Sovereign Deterministic Visual Studio",
            "subhead": "Inspect palettes, book margins, and spatial geometry locally with zero cloud telemetry or external dependencies.",
            "cta": "Explore Zoe Studio",
            "paragraphs": [
                "Crafted for quiet focus across nocturnal obsidian and daylight vellum folios."
            ],
        },
    )
    assert clean_hero["copy_budget"]["density_mode"] == "luxury"
    assert clean_hero["copy_budget"]["passed"] is True
    assert clean_hero["copy_budget"]["hype_words_found"] == []
    assert len(clean_hero["what_why_how"]) == 10

    # 2. Hype-word & bloated luxury paragraph (>50w) + >140w section feeds into 4-Part Critique Template
    bloated_para = " ".join(["very", "really", "revolutionary"] + ["craft"] * 66)
    flagged_luxury = review_studio_state(
        style_card=card,
        shot=shot,
        sequence=seq,
        density_mode="luxury",
        section_type="story",
        copy_payload={
            "headline": "Extremely Insane Super Title",
            "paragraphs": [bloated_para, bloated_para, "Third paragraph breaks luxury 2-para limit."],
            "hooks_count": 0,
        },
    )
    cb = flagged_luxury["copy_budget"]
    assert cb["passed"] is False
    assert set(cb["hype_words_found"]) >= {"extremely", "insane", "really", "revolutionary", "super", "very"}
    flagged_ids = {item["law_id"] for item in cb["flagged_items"]}
    assert "copy_tone_hype" in flagged_ids
    assert "copy_paragraph_guard" in flagged_ids
    assert "copy_section_cap" in flagged_ids
    assert "copy_luxury_paragraph_count" in flagged_ids
    assert "copy_skimmability_hooks" in flagged_ids
    assert any("Cut 30-50% filler for luxury density" in it["how"] for it in cb["flagged_items"])
    # Flagged copy items are merged into what_why_how and action_log
    assert len(flagged_luxury["what_why_how"]) > 10
    assert any(e["law_id"] == "copy_tone_hype" for e in flagged_luxury["action_log"])

    # 3. Editorial & Utility dials + Pricing card validation
    pricing_ok = review_studio_state(
        style_card=card,
        shot=shot,
        sequence=seq,
        density_mode="editorial",
        section_type="pricing",
        copy_payload={
            "tier_name": "Zoe Atelier",
            "benefit": "Private deterministic visual workstation for a single creator seat.",
            "bullets": [
                "Offline loopback aesthetics extractor",
                "WCAG dark and light tokens",
                "GEM spatial layout verification",
                "Local PCM16 WAV cue track",
            ],
        },
    )
    assert pricing_ok["copy_budget"]["density_mode"] == "editorial"
    assert pricing_ok["copy_budget"]["passed"] is True

    utility_ok = review_studio_state(
        style_card=card,
        shot=shot,
        sequence=seq,
        density_mode="utility",
        section_type="screen",
        copy_payload={
            "headline": "Technical Specification Overview",
            "paragraphs": [" ".join(["specification"] * 45), " ".join(["architecture"] * 45)],
            "bullets": ["Deterministic median-cut quantization", "Strict loopback CSP firewall"],
            "hooks_count": 3,
        },
    )
    assert utility_ok["copy_budget"]["density_mode"] == "utility"
    assert utility_ok["copy_budget"]["passed"] is True

    # 4. Hero subhead_words violation (< 12w) and page/minimal_screen scope
    short_subhead = review_studio_state(
        style_card=card,
        shot=shot,
        sequence=seq,
        density_mode="luxury",
        section_type="hero",
        copy_payload={
            "headline": "Sovereign Visual Studio",
            "subhead": "Too short subhead.",
            "cta": "Open Studio",
            "paragraphs": ["Clean opening sentence adding enough words to hit twenty five words cleanly now."],
        },
    )
    assert short_subhead["copy_budget"]["passed"] is False
    assert short_subhead["passed"] is False
    assert any(it["law_id"] == "copy_subhead_budget" for it in short_subhead["copy_budget"]["flagged_items"])

    minimal_ok = review_studio_state(
        style_card=card,
        shot=shot,
        sequence=seq,
        density_mode="luxury",
        section_type="screen",
        copy_payload={
            "scope": "minimal_screen",
            "headline": "Quiet Folio Atelier",
            "paragraphs": ["Focused luxury screen containing twenty four carefully chosen words across headline and body copy for clean minimal editorial density."],
        },
    )
    assert minimal_ok["copy_budget"]["passed"] is True

