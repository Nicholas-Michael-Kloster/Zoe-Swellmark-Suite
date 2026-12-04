from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent

C99_CLI = ROOT / "c99" / "zoe_edge_cli"
CPP17_CLI = ROOT / "cpp17" / "zoe_edge_cli"
RUST_CLI = ROOT / "rust" / "zoe_edge_cli"
PYTHON_DIR = ROOT / "python"


def _python_env() -> Dict[str, str]:
    env = os.environ.copy()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{PYTHON_DIR}{os.pathsep}{existing}" if existing else str(PYTHON_DIR)
    return env


def _backends() -> List[Tuple[str, List[str], Dict[str, str]]]:
    py_env = _python_env()
    base_env = os.environ.copy()
    return [
        ("c99", [str(C99_CLI)], base_env),
        ("cpp17", [str(CPP17_CLI)], base_env),
        ("rust", [str(RUST_CLI)], base_env),
        ("python", [sys.executable, "-m", "zoe_edge_stack.cli"], py_env),
    ]


def _run_cli(cmd: List[str], args: List[str], env: Dict[str, str], stdin_data: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd + args,
        input=stdin_data,
        capture_output=True,
        text=True,
        env=env,
        timeout=15,
    )


def test_cli_rejects_int32_and_uint32_overflow_in_score_wc_and_rules() -> None:
    """Out-of-range int32/uint32 counts must be rejected, never silently truncated to 0."""
    cmd_wc_ovf = (
        "score_wc dist=10 dur=60 stops=0 jerks=0 coll=4294967296 near=0 "
        "interv=0 avoid=0 succ=1 path=0 comfort=1 anx=0 fat=0 valid=1 phase=1\n"
    )
    cmd_rules_u32_ovf = (
        "rules modality=0 days_no_instab=0 "
        "sessions=1:20:0.80:0.70:0.35:0.10:4294967296:0\n"
    )
    for name, cmd, env in _backends():
        if name == "python":
            # Python arbitrary-precision int preserves 4294967296 > 0 (collision gate triggers).
            res_wc = _run_cli(cmd, ["eval"], env, stdin_data=cmd_wc_ovf)
            assert res_wc.returncode != 0 or "instability=1" in res_wc.stdout, (
                f"{name} bypassed collision gate on coll=4294967296: {res_wc.stdout}"
            )
            continue
        res_wc = _run_cli(cmd, ["eval"], env, stdin_data=cmd_wc_ovf)
        assert res_wc.returncode != 0, (
            f"{name} silently accepted/truncated coll=4294967296: {res_wc.stdout}"
        )
        res_rules = _run_cli(cmd, ["eval"], env, stdin_data=cmd_rules_u32_ovf)
        assert res_rules.returncode != 0, (
            f"{name} silently accepted/truncated aborts=4294967296: {res_rules.stdout}"
        )


def test_rules_out_of_range_rehab_phase_defaults_to_early_parity() -> None:
    """SPEC.md section 3.1: out-of-range rehab_phase (> 3) defaults to early (1) across all backends."""
    cmd_p2 = (
        "rules modality=0 days_no_instab=0 "
        "sessions=99:20:0.80:0.70:0.20:0.15:0:0;99:20:0.80:0.65:0.20:0.20:0:0\n"
    )
    cmd_q1 = (
        "rules modality=0 days_no_instab=0 "
        "sessions=99:20:0.50:0.20:0.05:0.10:0:0;99:20:0.50:0.24:0.05:0.10:0:0\n"
    )
    for name, cmd, env in _backends():
        r_p2 = _run_cli(cmd, ["eval"], env, stdin_data=cmd_p2)
        assert r_p2.returncode == 0, f"{name} rejected phase=99 in rules: {r_p2.stderr}"
        assert "P2=1" in r_p2.stdout, f"{name} failed to normalize phase=99 -> early for P2: {r_p2.stdout}"

        r_q1 = _run_cli(cmd, ["eval"], env, stdin_data=cmd_q1)
        assert r_q1.returncode == 0, f"{name} rejected phase=99 in rules: {r_q1.stderr}"
        assert "Q1=1" in r_q1.stdout, f"{name} failed to normalize phase=99 -> early for Q1: {r_q1.stdout}"


def test_kernel_nonfinite_tau_returns_zero_parity() -> None:
    """Non-finite tau (NaN, +Inf, -Inf) must return phi=0 phi_prime=0 across all 4 backends."""
    cases = [
        "kernel phase=1 uniform=0 tau=nan\n",
        "kernel phase=1 uniform=1 tau=nan\n",
        "kernel phase=1 uniform=0 tau=inf\n",
        "kernel phase=1 uniform=1 tau=inf\n",
        "kernel phase=3 uniform=0 tau=nan\n",
    ]
    for expr in cases:
        for name, cmd, env in _backends():
            res = _run_cli(cmd, ["eval"], env, stdin_data=expr)
            assert res.returncode == 0, f"{name} failed on {expr.strip()}: {res.stderr}"
            assert res.stdout.strip() == "phi=0 phi_prime=0", (
                f"{name} diverged on {expr.strip()}: got {res.stdout.strip()!r}, expected 'phi=0 phi_prime=0'"
            )


def test_p_text_metadata_whitespace_trimming_and_magic_line_boundary(tmp_path: Path) -> None:
    """All backends must trim .P metadata values and reject malformed magic line suffixes."""
    ws_p = tmp_path / "ws_meta.p"
    ws_p.write_text(
        "# AUTONOMY_P_LOG v1\n"
        "# p_type=arm_reach\n"
        "# rehab_phase=early\n"
        "# patient_id= SUBJ_WS \n"
        "# session_id= S01 \n"
        "# count=1\n"
        "0.75000000\n",
        encoding="ascii",
    )
    for name, cmd, env in _backends():
        out_pbin = tmp_path / f"{name}_ws.pbin"
        conv = _run_cli(cmd, ["p-to-pbin", str(ws_p), str(out_pbin)], env)
        assert conv.returncode == 0, f"{name} p-to-pbin failed: {conv.stderr}"
        rd = _run_cli(cmd, ["read-pbin", str(out_pbin)], env)
        assert rd.returncode == 0, f"{name} read-pbin failed: {rd.stderr}"
        assert "patient_id=SUBJ_WS session_id=S01" in rd.stdout, (
            f"{name} failed to trim metadata whitespace: {rd.stdout.strip()!r}"
        )

    evil_p = tmp_path / "bad_magic_suffix.p"
    evil_p.write_text("# AUTONOMY_P_LOG v1_evil\n0.50\n", encoding="ascii")
    for name, cmd, env in _backends():
        out_pbin = tmp_path / f"{name}_evil.pbin"
        conv = _run_cli(cmd, ["p-to-pbin", str(evil_p), str(out_pbin)], env)
        assert conv.returncode != 0, (
            f"{name} accepted malformed .P magic header '# AUTONOMY_P_LOG v1_evil'"
        )
