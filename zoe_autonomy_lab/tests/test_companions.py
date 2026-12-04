"""Black-box tests for M4 companion deliverables: evolving_autonomy_lab.py, system_spec.yaml, PLAIN_ENGLISH_GUIDE.md."""

from __future__ import annotations

import ast
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
STANDALONE_PATH = REPO_ROOT / "evolving_autonomy_lab.py"
SPEC_YAML_PATH = REPO_ROOT / "system_spec.yaml"
GUIDE_MD_PATH = REPO_ROOT / "PLAIN_ENGLISH_GUIDE.md"

EXPECTED_CONSTITUTIONAL = {
    "advisory_only": True,
    "clinical_action_authorized": False,
    "cure_claim": False,
    "wet_lab_validation_required": True,
    "sentience_claimed": False,
    "zoe_clone_claimed": False,
    "l5_agi_qualified": False,
}


# ---------------------------------------------------------------------------
# 1. Standalone evolving_autonomy_lab.py Execution & Stdlib-Only Purity
# ---------------------------------------------------------------------------


def test_standalone_script_runs_from_tmp_without_pythonpath(tmp_path: Path) -> None:
    out_dir = tmp_path / "standalone_out"
    env = dict(os.environ)
    env["PYTHONPATH"] = ""
    res = subprocess.run(
        [
            sys.executable,
            str(STANDALONE_PATH),
            "--generations",
            "3",
            "--arena",
            "--compare",
            "--output-dir",
            str(out_dir),
            "--json",
        ],
        cwd="/tmp",
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr or res.stdout
    payload = json.loads(res.stdout)
    assert len(payload["generations"]) == 3
    assert payload["generations"][0]["candidate_ids"] == [
        "high_bar_specialist",
        "mean_inflater",
        "balanced",
    ]
    assert payload["comparison"] is not None
    assert payload["comparison"]["winner_by_ruler"]["luxury_high_bar"] == "high_bar_specialist"
    for k, v in EXPECTED_CONSTITUTIONAL.items():
        assert payload["constitutional"][k] is v

    assert (out_dir / "gen_0000.json").is_file()
    assert (out_dir / "gen_0001.json").is_file()
    assert (out_dir / "gen_0002.json").is_file()
    assert (out_dir / "summary.json").is_file()
    fp_files = list(out_dir.glob("fingerprint_*.json"))
    assert len(fp_files) == 9  # 3 models x 3 generations


def test_standalone_script_stdlib_only_no_eval_exec_and_math_invariants() -> None:
    source = STANDALONE_PATH.read_text(encoding="utf-8")
    assert "\u2014" not in source
    tree = ast.parse(source, filename=str(STANDALONE_PATH))

    allowed_modules = set(sys.stdlib_module_names) | {"__future__"}
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                assert top in allowed_modules, f"Non-stdlib top-level import {alias.name!r} in standalone script"
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                top = node.module.split(".")[0]
                assert top in allowed_modules, f"Non-stdlib top-level import {node.module!r} in standalone script"

    allowed_lazy = allowed_modules | {"google", "openai"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                assert top in allowed_lazy, f"Unexpected import {alias.name!r} in standalone script"
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                top = node.module.split(".")[0]
                assert top in allowed_lazy, f"Unexpected import {node.module!r} in standalone script"
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in {"eval", "exec"}, (
                f"Unsandboxed {node.func.id}() call in standalone script line {node.lineno}"
            )

    spec = importlib.util.spec_from_file_location("standalone_autonomy_lab", STANDALONE_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["standalone_autonomy_lab"] = mod
    spec.loader.exec_module(mod)

    scores = [0.0, 0.25, 0.50, 0.78, 0.91, 0.97, 1.0]
    for r_name in mod.CANONICAL_RULERS:
        ruler = mod.get_ruler(r_name)
        assert ruler.phi(0.0) == pytest.approx(0.0, abs=1e-15)
        assert ruler.phi(1.0) == pytest.approx(1.0, abs=1e-15)
        k_exact = mod.layer_cake_functional(scores, ruler.phi)
        k_bp = mod.integrate_layer_cake_piecewise(
            scores, ruler.phi_prime, breakpoints=ruler.breakpoints
        )
        assert abs(k_exact - k_bp) < 1e-12

    assert mod.gated_autonomy_score(1.0, 0.0, 1.0, 1.0, 1.0) == 0.0
    assert mod.gated_autonomy_score(0.0, 1.0, 1.0, 1.0, 1.0) == 0.0
    assert mod.gated_autonomy_score(1.0, 1.0, 1.0, 1.0, 1.0) == pytest.approx(1.0, abs=1e-15)


# ---------------------------------------------------------------------------
# 2. system_spec.yaml Schema & Completeness
# ---------------------------------------------------------------------------


def test_system_spec_yaml_valid_and_complete() -> None:
    yaml = pytest.importorskip("yaml")
    raw_text = SPEC_YAML_PATH.read_text(encoding="utf-8")
    assert "\u2014" not in raw_text

    doc = yaml.safe_load(raw_text)
    assert isinstance(doc, dict)
    for top_key in (
        "metadata",
        "domains_and_probes",
        "roles",
        "metacognition_and_gating",
        "behavioral_tomography",
        "data_model",
        "rulers",
        "evolution_loop",
        "logging_schema",
        "constitutional_invariants",
    ):
        assert top_key in doc, f"Missing {top_key!r} in system_spec.yaml"

    assert set(doc["rulers"]["canonical"].keys()) == {
        "uniform",
        "high_end",
        "luxury_high_bar",
        "ultra_high",
        "swellmark_bandpass",
    }
    assert doc["domains_and_probes"]["domains"] == [
        "qa",
        "coding",
        "planning",
        "creative_writing",
        "safety",
        "tool_use",
    ]
    assert set(doc["roles"]["pipeline"].keys()) == {
        "architect",
        "examiner",
        "candidate",
        "judge",
        "referee",
        "analyst",
    }
    assert doc["metacognition_and_gating"]["non_compensatory_gate"]["function"] == "gated_autonomy_score"
    assert doc["behavioral_tomography"]["diagnostic_framing"] == "non_invasive_black_box_behavioral_tomography"
    assert doc["constitutional_invariants"] == EXPECTED_CONSTITUTIONAL


# ---------------------------------------------------------------------------
# 3. PLAIN_ENGLISH_GUIDE.md Clarity, Zero Code Blocks, and Guardrails
# ---------------------------------------------------------------------------


def test_plain_english_guide_content_and_guardrails() -> None:
    text = GUIDE_MD_PATH.read_text(encoding="utf-8")
    assert len(text.strip()) > 500
    assert "\u2014" not in text
    assert "```" not in text, "PLAIN_ENGLISH_GUIDE.md must not contain triple-backtick code blocks"

    low = text.lower()
    assert "school" in low
    assert "moving ruler" in low
    assert "skeptical referee" in low
    assert "behavioral tomography" in low
    assert "advisory only" in low

    forbidden_terms = [
        "".join(["k", "loster"]),
        "".join(["nich", "olas"]),
        "".join(["o'", "reilly"]),
        "".join(["ore", "illy"]),
        "".join(["open", "ai"]),
        "".join(["anthr", "opic"]),
        "".join(["gem", "ini"]),
        "".join(["chat", "gpt"]),
    ]
    for term in forbidden_terms:
        assert term not in low, f"Forbidden term {term!r} found in PLAIN_ENGLISH_GUIDE.md"
