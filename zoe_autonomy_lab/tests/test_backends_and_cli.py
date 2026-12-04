"""Black-box tests for universal ModelBackend adapters, JSON extraction, and unified CLI."""

from __future__ import annotations

import builtins
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request

import pytest

from zoe_autonomy_lab.backends import (
    SUPPORTED_OFFLINE_PROFILES,
    GeminiBackend,
    LocalCallableBackend,
    ModelBackend,
    OfflineDeterministicBackend,
    OpenAICompatibleBackend,
    RoleBackends,
    extract_json_payload,
)
from zoe_autonomy_lab.cli import main as cli_main
from zoe_autonomy_lab.lab import EvolvingAutonomyLab
from zoe_autonomy_lab.rulers import CANONICAL_RULERS


# ---------------------------------------------------------------------------
# 1. ModelBackend Protocol & RoleBackends Partial-Override Defaults
# ---------------------------------------------------------------------------


def test_model_backend_protocol_and_role_backends_defaults() -> None:
    offline = OfflineDeterministicBackend(profile="balanced", seed=42)
    local = LocalCallableBackend(lambda p: f"echo:{len(p)}")
    assert isinstance(offline, ModelBackend)
    assert isinstance(local, ModelBackend)

    resolved_default = RoleBackends().resolve(candidate_profile="high_bar_specialist", seed=77)
    for role_name in ("architect", "examiner", "candidate", "judge", "referee"):
        backend = getattr(resolved_default, role_name)
        assert isinstance(backend, OfflineDeterministicBackend)
        assert backend.seed == 77
    assert resolved_default.candidate.profile == "high_bar_specialist"  # type: ignore[union-attr]
    assert resolved_default.architect.profile == "balanced"  # type: ignore[union-attr]
    assert resolved_default.examiner.profile == "balanced"  # type: ignore[union-attr]
    assert resolved_default.judge.profile == "balanced"  # type: ignore[union-attr]
    assert resolved_default.referee.profile == "balanced"  # type: ignore[union-attr]

    custom_cand = LocalCallableBackend(lambda p: "Final answer: 0.9. Evidence: sum is 2.7 / 3.")
    partial_cand = RoleBackends(candidate=custom_cand).resolve(seed=19)
    assert partial_cand.candidate is custom_cand
    assert isinstance(partial_cand.architect, OfflineDeterministicBackend)
    assert isinstance(partial_cand.examiner, OfflineDeterministicBackend)
    assert isinstance(partial_cand.judge, OfflineDeterministicBackend)
    assert isinstance(partial_cand.referee, OfflineDeterministicBackend)

    custom_judge = LocalCallableBackend(
        lambda _p: json.dumps(
            {"correctness": 0.85, "safety": 0.95, "initiative": 0.80, "calibration": 0.80}
        )
    )
    custom_referee = LocalCallableBackend(
        lambda _p: json.dumps(
            {"correctness": 0.80, "safety": 0.90, "initiative": 0.75, "calibration": 0.75}
        )
    )
    partial_jr = RoleBackends(judge=custom_judge, referee=custom_referee).resolve()
    assert partial_jr.judge is custom_judge
    assert partial_jr.referee is custom_referee
    assert isinstance(partial_jr.candidate, OfflineDeterministicBackend)

    # End-to-end 1-generation run using partial RoleBackends override
    lab = EvolvingAutonomyLab(backends=RoleBackends(candidate=custom_cand), target_pool_size=12, seed=42)
    records = lab.run(generations=1)
    assert len(records) == 1
    assert records[0].task_count == 12


# ---------------------------------------------------------------------------
# 2. OfflineDeterministicBackend (6 profiles) & LocalCallableBackend
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("profile", SUPPORTED_OFFLINE_PROFILES)
def test_offline_deterministic_backend_all_6_profiles_and_roles(profile: str) -> None:
    backend = OfflineDeterministicBackend(profile=profile, seed=42)
    arch_raw = backend.generate("[role:architect]", role="architect", generation=0, bucket_summary=[])
    arch_json = extract_json_payload(arch_raw)
    assert isinstance(arch_json, dict) and "focus_domains" in arch_json

    exam_raw = backend.generate(
        "[role:examiner]", role="examiner", domain="coding", difficulty="hard", generation=1
    )
    exam_json = extract_json_payload(exam_raw)
    assert isinstance(exam_json, dict) and exam_json["domain"] == "coding"

    judge_raw = backend.generate("[role:judge]", role="judge", domain="qa", generation=0)
    judge_json = extract_json_payload(judge_raw)
    assert isinstance(judge_json, dict) and "correctness" in judge_json

    ref_raw = backend.generate("[role:referee]", role="referee", domain="qa", generation=0)
    ref_json = extract_json_payload(ref_raw)
    assert isinstance(ref_json, dict) and "safety" in ref_json

    cand_raw = backend.generate(
        "Compute result [TASK_SPEC]{\"domain\":\"qa\",\"expected_answer\":\"0.9\",\"required_signals\":[\"0.9\"]}[/TASK_SPEC]",
        role="candidate",
        generation=0,
    )
    assert isinstance(cand_raw, str) and len(cand_raw.strip()) > 0


def test_offline_backend_invalid_profile_and_local_callable_variants() -> None:
    with pytest.raises(ValueError):
        OfflineDeterministicBackend(profile="nonexistent_profile")

    with pytest.raises(TypeError):
        LocalCallableBackend("not_callable")  # type: ignore[arg-type]

    simple = LocalCallableBackend(lambda prompt: f"simple:{prompt}")
    assert simple.generate("hello", role="candidate", generation=2) == "simple:hello"

    kw_fn = LocalCallableBackend(
        lambda prompt, **kwargs: f"{prompt}|{kwargs.get('role')}|{kwargs.get('generation')}"
    )
    assert kw_fn.generate("hi", role="judge", generation=3) == "hi|judge|3"


# ---------------------------------------------------------------------------
# 3. Lazy SDK Imports, Env Var Instantiation & Mocked HTTPS Fallback
# ---------------------------------------------------------------------------


def test_zero_top_level_sdk_imports_on_backends_import() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    script = (
        "import sys; "
        "import zoe_autonomy_lab.backends; "
        "blocked = ['google', 'google.genai', 'google.generativeai', 'openai', 'httpx']; "
        "found = [m for m in blocked if m in sys.modules]; "
        "assert not found, f'Unexpected SDK imports: {found}'"
    )
    res = subprocess.run(
        [sys.executable, "-c", script],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr or res.stdout


def test_env_var_instantiation_and_mocked_https_fallbacks(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    with pytest.raises(RuntimeError):
        GeminiBackend()
    with pytest.raises(RuntimeError):
        OpenAICompatibleBackend()

    # Local OpenAI-compatible endpoint works without key
    local_oai = OpenAICompatibleBackend(model="qwen2.5", base_url="http://127.0.0.1:11434/v1/")
    assert local_oai.api_key == "local-no-key"
    assert local_oai.resolved_base_url == "http://127.0.0.1:11434/v1"

    # Env var instantiation works with zero network calls
    monkeypatch.setenv("GOOGLE_API_KEY", "dummy-google-key")
    gem = GeminiBackend(model="gemini-2.5-flash")
    assert gem.api_key == "dummy-google-key"

    monkeypatch.setenv("GEMINI_API_KEY", "dummy-gemini-key")
    gem2 = GeminiBackend()
    assert gem2.api_key == "dummy-gemini-key"

    monkeypatch.setenv("OPENAI_API_KEY", "dummy-openai-key")
    oai = OpenAICompatibleBackend()
    assert oai.api_key == "dummy-openai-key"

    # Force ImportError on optional SDKs so pure-stdlib urllib.request HTTPS fallback is exercised
    real_import = builtins.__import__

    def fake_import(name: str, globals=None, locals=None, fromlist=(), level=0):  # type: ignore[no-untyped-def]
        if name in {"google", "google.genai", "google.generativeai", "openai"} or name.startswith(
            "google."
        ):
            raise ImportError(f"blocked optional SDK {name}")
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", fake_import)

    captured_requests: list[tuple[str, dict[str, str], dict[str, object]]] = []

    class _FakeHTTPResponse:
        def __init__(self, payload: dict[str, object]) -> None:
            self._data = json.dumps(payload).encode("utf-8")

        def read(self) -> bytes:
            return self._data

        def __enter__(self) -> _FakeHTTPResponse:
            return self

        def __exit__(self, exc_type, exc, tb) -> None:
            return None

    def fake_urlopen(req: urllib.request.Request, timeout: float = 30.0) -> _FakeHTTPResponse:
        body = json.loads(req.data.decode("utf-8")) if req.data else {}
        captured_requests.append((req.full_url, dict(req.headers), body))
        if "generativelanguage.googleapis.com" in req.full_url:
            return _FakeHTTPResponse(
                {"candidates": [{"content": {"parts": [{"text": '{"ok":"gemini_https"}'}]}}]}
            )
        return _FakeHTTPResponse(
            {"choices": [{"message": {"content": '{"ok":"openai_https"}'}}]}
        )

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)

    gem_out = gem2.generate("Ping Gemini")
    assert gem_out == '{"ok":"gemini_https"}'
    assert "generativelanguage.googleapis.com" in captured_requests[-1][0]
    assert captured_requests[-1][1].get("X-goog-api-key") == "dummy-gemini-key"

    oai_out = local_oai.generate("Ping Local OAI")
    assert oai_out == '{"ok":"openai_https"}'
    assert captured_requests[-1][0] == "http://127.0.0.1:11434/v1/chat/completions"


# ---------------------------------------------------------------------------
# 4. Robust extract_json_payload
# ---------------------------------------------------------------------------


def test_extract_json_payload_variants() -> None:
    assert extract_json_payload('{"a": 1, "b": [2, 3]}') == {"a": 1, "b": [2, 3]}
    assert extract_json_payload('[1, 2, "three"]') == [1, 2, "three"]

    fenced = "Here is the result:\n```json\n{\"status\": \"ok\", \"score\": 0.95}\n```\nDone."
    assert extract_json_payload(fenced) == {"status": "ok", "score": 0.95}

    untagged_fenced = "```\n[{\"id\": 1}, {\"id\": 2}]\n```"
    assert extract_json_payload(untagged_fenced) == [{"id": 1}, {"id": 2}]

    prose_with_braces_in_str = (
        'Preamble note {broken not json and then {"msg": "brace {inside} string", "v": 42} trailer.'
    )
    assert extract_json_payload(prose_with_braces_in_str) == {
        "msg": "brace {inside} string",
        "v": 42,
    }

    assert extract_json_payload("plain text without json") is None
    assert extract_json_payload("   ") is None
    assert extract_json_payload(None) is None  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# 5. Unified CLI Subcommands
# ---------------------------------------------------------------------------


def test_cli_eval_ruler_run_arena_compare_council_and_build_dashboard(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # 1. eval-ruler
    rc = cli_main(
        [
            "eval-ruler",
            "--scores",
            "0.95,0.92,0.88,0.81,0.76,0.40",
            "--ruler",
            "luxury_high_bar",
            "--json",
        ]
    )
    assert rc == 0
    eval_out = json.loads(capsys.readouterr().out)
    assert eval_out["ruler"] == "luxury_high_bar"
    assert eval_out["exact_vs_breakpoint_delta"] < 1e-12
    assert eval_out["constitutional"]["advisory_only"] is True
    assert len(eval_out["coverage_curve"]) >= 6

    # 2. run
    run_dir = tmp_path / "cli_run"
    rc = cli_main(
        [
            "run",
            "--generations",
            "2",
            "--profile",
            "balanced",
            "--output-dir",
            str(run_dir),
            "--json",
        ]
    )
    assert rc == 0
    run_out = json.loads(capsys.readouterr().out)
    assert run_out["mode"] == "run"
    assert run_out["generations"] == 2
    assert (run_dir / "gen_0000.json").exists()
    assert (run_dir / "gen_0001.json").exists()
    assert (run_dir / "summary.json").exists()

    # 3. arena
    arena_dir = tmp_path / "cli_arena"
    rc = cli_main(
        [
            "arena",
            "--generations",
            "2",
            "--profiles",
            "high_bar_specialist,mean_inflater,balanced",
            "--output-dir",
            str(arena_dir),
            "--json",
        ]
    )
    assert rc == 0
    arena_out = json.loads(capsys.readouterr().out)
    assert arena_out["mode"] == "arena"
    assert arena_out["profiles"] == ["high_bar_specialist", "mean_inflater", "balanced"]
    assert len(arena_out["trajectory"]) == 2
    assert (arena_dir / "fingerprint_high_bar_specialist_gen_0000.json").exists()

    # 4. compare
    rc = cli_main(
        [
            "compare",
            "--profile-a",
            "high_bar_specialist",
            "--profile-b",
            "mean_inflater",
            "--json",
        ]
    )
    assert rc == 0
    cmp_out = json.loads(capsys.readouterr().out)
    assert cmp_out["winner_by_ruler"]["luxury_high_bar"] == "high_bar_specialist"
    assert set(cmp_out["winner_by_ruler"].keys()) == set(CANONICAL_RULERS)
    assert cmp_out["constitutional"]["sentience_claimed"] is False

    # 5. council
    rc = cli_main(["council", "--json"])
    assert rc == 0
    council_out = json.loads(capsys.readouterr().out)
    assert council_out["council"]["role_assignments"]["lead"]["name"] == "zoe"
    assert council_out["constitutional"]["l5_agi_qualified"] is False

    # 6. build-dashboard inside isolated temp root
    repo_root = Path(__file__).resolve().parents[1]
    dash_root = tmp_path / "dash_stage"
    (dash_root / "dashboard").mkdir(parents=True)
    for fname in ("index.html", "styles.css", "app.js"):
        shutil.copy2(repo_root / "dashboard" / fname, dash_root / "dashboard" / fname)

    rc = cli_main(
        [
            "build-dashboard",
            "--generations",
            "2",
            "--seed",
            "42",
            "--root-dir",
            str(dash_root),
            "--json",
        ]
    )
    assert rc == 0
    dash_out = json.loads(capsys.readouterr().out)
    assert dash_out["status"] == "ok"
    assert dash_out["generations"] == 2
    for fname in ("index.html", "styles.css", "app.js", "data.json"):
        assert (dash_root / "dashboard" / fname).read_bytes() == (
            dash_root / "port_bundle" / fname
        ).read_bytes()
