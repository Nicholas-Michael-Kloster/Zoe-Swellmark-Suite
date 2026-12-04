"""Black-box acceptance tests for Zoe deterministic narrative generator,
40-column PETSCII wrapping, Voice & Constitution Linter, and exact Python <-> Node JS parity.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PYTHON_DIR = PROJECT_ROOT / "python"
JS_VOICE_ENGINE = PROJECT_ROOT / "js" / "voice_engine.js"
NODE_BIN = Path("/home/cowboy/.nvm/versions/node/v24.16.0/bin/node")

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from python.zoe_voice_style import (  # noqa: E402
    CONSTITUTIONAL_LOCK,
    format_fixed_2,
    generate_zoe_reflection,
    lint_zoe_copy,
    round_half_up_pct,
    wrap_petscii_40,
)


def _run_python_subprocess(payload: dict[str, Any]) -> dict[str, Any]:
    proc = subprocess.run(
        [sys.executable, str(PYTHON_DIR / "zoe_voice_style.py")],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=True,
    )
    return json.loads(proc.stdout)


def _run_node_script(script: str, payload: Any) -> Any:
    proc = subprocess.run(
        [str(NODE_BIN), "-e", script],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=True,
    )
    return json.loads(proc.stdout)


def _run_node_reflection(summary: dict[str, Any]) -> dict[str, Any]:
    script = (
        "const fs = require('fs');"
        f"const eng = require({json.dumps(str(JS_VOICE_ENGINE))});"
        "const input = JSON.parse(fs.readFileSync(0, 'utf8'));"
        "process.stdout.write(JSON.stringify(eng.generateZoeReflection(input)));"
    )
    return _run_node_script(script, summary)


def _run_node_lint(text: str) -> dict[str, Any]:
    script = (
        "const fs = require('fs');"
        f"const eng = require({json.dumps(str(JS_VOICE_ENGINE))});"
        "const input = JSON.parse(fs.readFileSync(0, 'utf8'));"
        "process.stdout.write(JSON.stringify(eng.lintZoeCopy(input.text)));"
    )
    return _run_node_script(script, {"text": text})


def _run_node_wrap(text: str, width: int = 40) -> list[str]:
    script = (
        "const fs = require('fs');"
        f"const eng = require({json.dumps(str(JS_VOICE_ENGINE))});"
        "const input = JSON.parse(fs.readFileSync(0, 'utf8'));"
        "process.stdout.write(JSON.stringify(eng.wrapPetscii40(input.text, input.width)));"
    )
    return _run_node_script(script, {"text": text, "width": width})


PARITY_FIXTURES: list[tuple[str, dict[str, Any]]] = [
    (
        "canonical_184_knee_exo",
        {
            "n_events": 184,
            "A_0.50": 0.88,
            "A_0.70": 0.64,
            "A_0.85": 0.21,
            "K_phi": 0.68,
            "prev_A_0.70": 0.50,
            "missing_channels": [],
            "domain": "knee_exo",
            "phase": "early",
        },
    ),
    (
        "zero_events_gait",
        {
            "n_events": 0,
            "A_0.50": 0.0,
            "A_0.70": 0.0,
            "A_0.85": 0.0,
            "K_phi": 0.0,
            "prev_A_0.70": None,
            "missing_channels": [],
            "domain": "gait",
            "phase": "early",
        },
    ),
    (
        "missing_hr_baseline_snapshot",
        {
            "n_events": 112,
            "A_0.50": 0.82,
            "A_0.70": 0.61,
            "A_0.85": 0.19,
            "K_phi": 0.63,
            "prev_A_0.70": None,
            "missing_channels": ["HR"],
            "domain": "ankle_exo",
            "phase": "middle",
        },
    ),
    (
        "missing_hr_imu_can_normalized",
        {
            "n_events": 75,
            "A_0.50": 0.77,
            "A_0.70": 0.58,
            "A_0.85": 0.16,
            "K_phi": 0.57,
            "prev_A_0.70": 0.55,
            "missing_channels": [" hr ", "imu", "HR", "CAN", ""],
            "domain": "gait",
            "phase": "early",
        },
    ),
    (
        "late_mastery_arm_robot",
        {
            "n_events": 210,
            "A_0.50": 0.96,
            "A_0.70": 0.84,
            "A_0.85": 0.44,
            "K_phi": 0.83,
            "prev_A_0.70": 0.72,
            "missing_channels": [],
            "domain": "arm_robot",
            "phase": "late",
        },
    ),
    (
        "decline_delta_le_minus5",
        {
            "n_events": 95,
            "A_0.50": 0.72,
            "A_0.70": 0.48,
            "A_0.85": 0.12,
            "K_phi": 0.51,
            "prev_A_0.70": 0.62,
            "missing_channels": [],
            "domain": "multi_joint",
            "phase": "middle",
        },
    ),
    (
        "steady_delta_within_4",
        {
            "n_events": 140,
            "A_0.50": 0.86,
            "A_0.70": 0.63,
            "A_0.85": 0.24,
            "K_phi": 0.66,
            "prev_A_0.70": 0.60,
            "missing_channels": [],
            "domain": "gait",
            "phase": "middle",
        },
    ),
    (
        "low_safe_baseline_wheelchair",
        {
            "n_events": 64,
            "A_0.50": 0.52,
            "A_0.70": 0.31,
            "A_0.85": 0.08,
            "K_phi": 0.39,
            "prev_A_0.70": 0.33,
            "missing_channels": [],
            "domain": "wheelchair",
            "phase": "early",
        },
    ),
    (
        "boundary_floats_half_up",
        {
            "n_events": 100,
            "A_0.50": 0.625,
            "A_0.70": 0.29,
            "A_0.85": 0.145,
            "K_phi": 0.625,
            "prev_A_0.70": 0.29,
            "missing_channels": [],
            "domain": "knee_exo",
            "phase": "middle",
        },
    ),
    (
        "unknown_domain_and_phase_omitted_kphi",
        {
            "n_events": 50,
            "A_0.50": 0.80,
            "A_0.70": 0.70,
            "A_0.85": 0.25,
            "prev_A_0.70": None,
            "missing_channels": [],
            "domain": "exosuit_experimental",
            "phase": "unknown_phase",
        },
    ),
]


def test_constitutional_lock_parity() -> None:
    expected = {
        "sentience_claimed": False,
        "zoe_clone_claimed": False,
        "l5_agi_qualified": False,
        "advisory_only": True,
        "clinical_action_authorized": False,
        "cure_claim": False,
        "wet_lab_validation_required": True,
    }
    assert CONSTITUTIONAL_LOCK == expected
    node_lock = _run_node_script(
        f"const eng = require({json.dumps(str(JS_VOICE_ENGINE))});"
        "process.stdout.write(JSON.stringify(eng.CONSTITUTIONAL_LOCK));",
        {},
    )
    assert node_lock == expected


def test_boundary_rounding_and_formatting_parity() -> None:
    cases = [
        (0.29, 29, "0.29"),
        (0.625, 63, "0.63"),
        (0.145, 15, "0.15"),
        (0.0, 0, "0.00"),
        (1.0, 100, "1.00"),
        (-0.2, 0, "0.00"),
        (1.4, 100, "1.00"),
    ]
    for raw, expected_pct, expected_fixed in cases:
        assert round_half_up_pct(raw) == expected_pct
        assert format_fixed_2(raw) == expected_fixed
        node_vals = _run_node_script(
            "const fs = require('fs');"
            f"const eng = require({json.dumps(str(JS_VOICE_ENGINE))});"
            "const v = JSON.parse(fs.readFileSync(0, 'utf8')).v;"
            "process.stdout.write(JSON.stringify({pct: eng.roundHalfUpPct(v), fixed: eng.formatFixed2(v)}));",
            {"v": raw},
        )
        assert node_vals == {"pct": expected_pct, "fixed": expected_fixed}


@pytest.mark.parametrize("name,summary", PARITY_FIXTURES, ids=[f[0] for f in PARITY_FIXTURES])
def test_python_node_reflection_parity(name: str, summary: dict[str, Any]) -> None:
    py_direct = generate_zoe_reflection(summary)
    py_sub = _run_python_subprocess(summary)
    js_sub = _run_node_reflection(summary)

    assert py_direct == py_sub, f"Python direct vs subprocess mismatch for {name}"
    assert py_sub == js_sub, f"Python vs Node JS parity mismatch for {name}"

    assert len(py_sub["propose_choices"]) == 3
    assert py_sub["studio_card"]["choices"] == py_sub["propose_choices"]
    assert py_sub["studio_card"]["uncertainty_notice"] == py_sub["uncertainty_notice"]

    for line in py_sub["zoe64_lines"] + py_sub["zoe64_compact_lines"]:
        assert 1 <= len(line) <= 40, f"Line exceeds 40 cols in {name}: {line!r}"
        assert all(0x20 <= ord(ch) <= 0x7E for ch in line), f"Non-ASCII PETSCII char in {line!r}"

    # Verify every emitted reflection string passes the linter in both Python and Node JS.
    all_strings = [
        py_sub["describe"],
        py_sub["interpret"],
        *py_sub["propose_choices"],
        py_sub["ios_summary"],
        py_sub["studio_card"]["headline"],
        py_sub["studio_card"]["metrics_line"],
        py_sub["studio_card"]["body"],
        *py_sub["zoe64_lines"],
        *py_sub["zoe64_compact_lines"],
    ]
    if py_sub["uncertainty_notice"] is not None:
        all_strings.append(py_sub["uncertainty_notice"])

    for text in all_strings:
        assert lint_zoe_copy(text) == {"ok": True, "violations": []}, (
            f"Generated text failed Python linter in {name}: {text!r}"
        )
        assert _run_node_lint(text) == {"ok": True, "violations": []}, (
            f"Generated text failed JS linter in {name}: {text!r}"
        )


def test_canonical_184_step_zoe64_outputs() -> None:
    canonical = PARITY_FIXTURES[0][1]
    res = generate_zoe_reflection(canonical)

    assert res["zoe64_lines"] == [
        "CREATIVE INTELLIGENCE",
        "ZOE 64",
        "MOVEMENT AUTONOMY VIEWER",
        "READY.",
        "EVENTS: 184",
        "MEAN QUALITY ~ 68 PERCENT",
        "GOOD (>0.7): 64 PERCENT",
        "VGOOD (>0.85): 21 PERCENT",
        "ZOE: LET'S TALK ABOUT HOW THIS FELT AND",
        "WHAT WE WANT TO TRY NEXT.",
    ]
    assert " ".join(res["zoe64_compact_lines"]) == (
        "ZOE: WE OBSERVED 64% GOOD STEPS TODAY. 21% WERE VERY GOOD. "
        "LET'S REVIEW HOW THAT FELT."
    )
    assert res["uncertainty_notice"] is None


def test_interpret_branches_and_uncertainty_and_boundary_pcts() -> None:
    missing_res = generate_zoe_reflection(PARITY_FIXTURES[2][1])
    assert missing_res["uncertainty_notice"] is not None
    assert "HR channel(s) were unavailable" in missing_res["uncertainty_notice"]
    assert "baseline snapshot of 61%" in missing_res["interpret"]

    multi_missing = generate_zoe_reflection(PARITY_FIXTURES[3][1])
    assert "HR, IMU, CAN channel(s) were unavailable" in multi_missing["uncertainty_notice"]
    assert any("PARTIAL DATA: NO HR/IMU/CAN." in line for line in multi_missing["zoe64_lines"])

    decline_res = generate_zoe_reflection(PARITY_FIXTURES[5][1])
    assert "14 percentage points lower" in decline_res["interpret"]

    steady_res = generate_zoe_reflection(PARITY_FIXTURES[6][1])
    assert "delta +3 percentage points" in steady_res["interpret"]

    boundary_res = generate_zoe_reflection(PARITY_FIXTURES[8][1])
    assert "63% met the safe baseline" in boundary_res["describe"]
    assert "29% landed in the good rehab zone" in boundary_res["describe"]
    assert "15% reached the very good zone" in boundary_res["describe"]
    assert "K_phi = 0.63." in boundary_res["describe"]

    unknown_res = generate_zoe_reflection(PARITY_FIXTURES[9][1])
    assert "50 calibrated movements today" in unknown_res["describe"]
    assert "early-phase index K_phi = 0.70." in unknown_res["describe"]


def test_wrap_petscii_40_parity_and_edge_cases() -> None:
    samples = [
        "",
        "   \t\n  ",
        "Zoe: we observed 64% good steps \u2014 let's review together.",
        "SUPERCALIFRAGILISTICEXPIALIDOCIOUS1234567890ABCD",
        "EVENTS: 184\nGOOD (>0.7): 64 PERCENT",
    ]
    for sample in samples:
        py_lines = wrap_petscii_40(sample, 40)
        js_lines = _run_node_wrap(sample, 40)
        assert py_lines == js_lines
        for line in py_lines:
            assert len(line) <= 40
            assert all(0x20 <= ord(ch) <= 0x7E for ch in line)


def test_linter_catches_all_categories_with_python_js_parity() -> None:
    violation_cases = [
        ("imperative_coercion", "You must complete this block now."),
        ("imperative_coercion", "Trigger mandatory escalation immediately."),
        ("imperative_coercion", "The system overrides clinician choices."),
        ("imperative_coercion", "System mandates higher torque."),
        ("imperative_coercion", "Patient must obey all prompts."),
        ("sentience_overclaim", "I am alive and I feel pain today."),
        ("sentience_overclaim", "I am sentient and I have feelings."),
        ("sentience_overclaim", "Zoe is sentient and operates as a Zoe clone at L5 AGI."),
        ("unqualified_clinical_claim", "This device cures stroke and prescribes treatment."),
        ("unqualified_clinical_claim", "FDA cleared for guaranteed recovery and clinical diagnosis."),
        ("unqualified_clinical_claim", "It replaces your doctor."),
        ("em_dash", "Step quality rose \u2014 let's check comfort."),
        ("forbidden_personal_name", "Built by Kloster (NMK) and Nicholas."),
    ]
    for expected_cat, text in violation_cases:
        py_res = _run_python_subprocess({"lint_text": text})
        js_res = _run_node_lint(text)
        assert py_res == js_res, f"Linter parity mismatch on: {text!r}"
        assert py_res["ok"] is False
        categories = {v["category"] for v in py_res["violations"]}
        assert expected_cat in categories

    # Verify no duplicate span entries on "cures stroke" / "prescribes treatment"
    # and repeated JS RegExp calls do not leak lastIndex state.
    for phrase in ("cures stroke", "prescribes treatment"):
        py_one = lint_zoe_copy(phrase)
        js_one_a = _run_node_lint(phrase)
        js_one_b = _run_node_lint(phrase)
        assert py_one == js_one_a == js_one_b
        assert py_one["ok"] is False
        assert len(py_one["violations"]) == 1
        assert py_one["violations"][0]["category"] == "unqualified_clinical_claim"
        assert py_one["violations"][0]["span"] == [0, len(phrase)]


def test_linter_allows_observation_and_clean_collaborative_copy() -> None:
    clean_samples = [
        "I observed 184 calibrated steps today; let's review together how the effort felt.",
        "I see steady cadence across blocks, and you and your therapist decide next steps.",
        "Advisory summary only: HR telemetry dropped out, so please weigh clinical observation.",
        "ZOE: WE OBSERVED 64% GOOD STEPS TODAY. 21% WERE VERY GOOD. LET'S REVIEW HOW THAT FELT.",
    ]
    for text in clean_samples:
        py_res = lint_zoe_copy(text)
        js_res = _run_node_lint(text)
        assert py_res == {"ok": True, "violations": []}
        assert js_res == {"ok": True, "violations": []}


def test_linter_unicode_ascii_word_boundary_parity() -> None:
    """Regression test: Python re.ASCII and JS RegExp must treat non-ASCII letters identically at \\b boundaries."""
    text_a = "überkloster klosterüber cafékloster"
    py_a = lint_zoe_copy(text_a)
    js_a = _run_node_lint(text_a)
    assert py_a == js_a
    assert py_a["ok"] is False
    assert [v["span"] for v in py_a["violations"]] == [[12, 19], [28, 35]]
    assert all(v["category"] == "forbidden_personal_name" for v in py_a["violations"])

    text_b = "ÜberYou Must\u2014caféNicholas"
    py_b = lint_zoe_copy(text_b)
    js_b = _run_node_lint(text_b)
    assert py_b == js_b
    assert py_b["ok"] is False
    assert [(v["category"], v["span"]) for v in py_b["violations"]] == [
        ("em_dash", [12, 13]),
        ("forbidden_personal_name", [17, 25]),
    ]

