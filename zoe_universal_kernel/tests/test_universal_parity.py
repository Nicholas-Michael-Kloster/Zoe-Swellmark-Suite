"""Black-box cross-platform parity tests for Zoe Swellmark Universal Autonomy Kernel."""

from __future__ import annotations

import json
import math
import re
import shutil
import struct
import subprocess
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIXTURES_DIR = ROOT / "fixtures"
KERNELS_DIR = ROOT / "kernels"

GCC = "/usr/bin/gcc"
GPP = "/usr/bin/g++"
RUSTC = "/home/cowboy/.cargo/bin/rustc"
JAVAC = "/usr/bin/javac"
JAVA = "/usr/bin/java"
NODE = shutil.which("node") or "node"
PYTHON = "/home/cowboy/security-tools/bin/python3"
NM = shutil.which("nm") or "/usr/bin/nm"

DEFAULT_P8_THRESHOLDS = [128, 179, 217]
GRID_11_BYTES = [0, 26, 51, 77, 102, 128, 153, 179, 204, 230, 255]
DEFAULT_FLOAT_TAUS = [0.5, 0.7, 0.85]
CANONICAL_10_FLOATS = [0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75]
CANONICAL_10_BYTES = [51, 102, 128, 166, 179, 204, 230, 26, 153, 191]

RUNTIMES = ("c99", "cpp17", "rust", "java", "js", "python")


def f64_bits(val: float) -> bytes:
    return struct.pack(">d", float(val))


def assert_f64_bit_exact(actual: float, expected: float, label: str = "") -> None:
    actual_b = f64_bits(actual)
    expected_b = f64_bits(expected)
    assert actual_b == expected_b, (
        f"IEEE-754 bit mismatch{f' ({label})' if label else ''}: "
        f"actual={actual!r} ({actual_b.hex()}) != expected={expected!r} ({expected_b.hex()})"
    )


def encode_compact2(payload: bytes) -> bytes:
    assert len(payload) <= 65535
    return struct.pack("<H", len(payload)) + payload


def encode_p8af(
    payload: bytes,
    version: int = 1,
    flags: int = 0,
    reserved: int = 0,
    n_override: int | None = None,
) -> bytes:
    n_val = len(payload) if n_override is None else n_override
    return b"P8AF" + struct.pack("<HHII", version, flags, n_val, reserved) + payload


def oracle_eval_p8(payload: bytes, header_type: str) -> dict[str, Any]:
    n = len(payload)
    if n == 0:
        return {
            "format": "P8",
            "header_type": header_type,
            "n": 0,
            "sum_p": 0,
            "mean_p": 0.0,
            "thresholds": list(DEFAULT_P8_THRESHOLDS),
            "counts": [0, 0, 0],
            "fractions": [0.0, 0.0, 0.0],
            "grid_11_counts": [0] * 11,
            "K_uniform": 0.0,
            "K_trapezoid": 0.0,
        }
    sum_p = sum(payload)
    mean_p = float(sum_p) / (255.0 * float(n))
    counts = [sum(1 for b in payload if b > t) for t in DEFAULT_P8_THRESHOLDS]
    fractions = [float(c) / float(n) for c in counts]
    grid_11_counts = [sum(1 for b in payload if b > g) for g in GRID_11_BYTES]
    grid_sum = sum(grid_11_counts)
    k_uniform = float(grid_sum) / (11.0 * float(n))
    interior_sum = sum(grid_11_counts[1:10])
    k_trapezoid = (
        float(grid_11_counts[0]) * 0.5
        + float(interior_sum)
        + float(grid_11_counts[10]) * 0.5
    ) / (10.0 * float(n))
    return {
        "format": "P8",
        "header_type": header_type,
        "n": n,
        "sum_p": sum_p,
        "mean_p": mean_p,
        "thresholds": list(DEFAULT_P8_THRESHOLDS),
        "counts": counts,
        "fractions": fractions,
        "grid_11_counts": grid_11_counts,
        "K_uniform": k_uniform,
        "K_trapezoid": k_trapezoid,
    }


def oracle_eval_float(
    p_values: list[float], taus: list[float] | None = None
) -> dict[str, Any]:
    if taus is None:
        taus = list(DEFAULT_FLOAT_TAUS)
    n = len(p_values)
    if n == 0:
        return {
            "format": "FLOAT",
            "n": 0,
            "mean_p": 0.0,
            "taus": list(taus),
            "A_counts": [0] * len(taus),
            "A_fractions": [0.0] * len(taus),
            "grid_21_counts": [0] * 21,
            "K_uniform": 0.0,
            "K_trapezoid": 0.0,
        }
    sum_p = 0.0
    for val in p_values:
        sum_p += val
    mean_p = sum_p / float(n)
    a_counts = [sum(1 for v in p_values if v > t) for t in taus]
    a_fractions = [float(c) / float(n) for c in a_counts]
    grid_21_counts = [
        sum(1 for v in p_values if v > (float(i) / 20.0)) for i in range(21)
    ]
    grid21_sum = sum(grid_21_counts)
    k_uniform = float(grid21_sum) / (21.0 * float(n))
    interior_sum = sum(grid_21_counts[1:20])
    k_trapezoid = (
        float(grid_21_counts[0]) * 0.5
        + float(interior_sum)
        + float(grid_21_counts[20]) * 0.5
    ) / (20.0 * float(n))
    return {
        "format": "FLOAT",
        "n": n,
        "mean_p": mean_p,
        "taus": list(taus),
        "A_counts": a_counts,
        "A_fractions": a_fractions,
        "grid_21_counts": grid_21_counts,
        "K_uniform": k_uniform,
        "K_trapezoid": k_trapezoid,
    }


def _run_cmd(cmd: list[str], cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def _check_nm_no_heap(binary_path: Path) -> None:
    res = _run_cmd([NM, "-u", str(binary_path)])
    assert res.returncode == 0, f"nm -u failed on {binary_path}: {res.stderr}"
    forbidden = {"malloc", "calloc", "realloc", "free"}
    found: set[str] = set()
    for line in res.stdout.splitlines():
        parts = line.strip().split()
        if not parts:
            continue
        sym = parts[-1].split("@")[0].lstrip("_")
        if sym in forbidden:
            found.add(sym)
    assert not found, f"Forbidden heap symbols in {binary_path}: {sorted(found)}"


@pytest.fixture(scope="session")
def compiled_runners(tmp_path_factory: pytest.TempPathFactory) -> dict[str, list[str]]:
    build_dir = tmp_path_factory.mktemp("zuk_build")
    java_dir = build_dir / "java"
    java_dir.mkdir(parents=True, exist_ok=True)

    # C99 object + binary
    c_obj = build_dir / "autonomy_kernel.o"
    c_cli = build_dir / "c99_cli"
    res = _run_cmd(
        [
            GCC,
            "-std=c99",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-O2",
            "-ffp-contract=off",
            "-c",
            str(KERNELS_DIR / "c99" / "autonomy_kernel.c"),
            "-o",
            str(c_obj),
        ]
    )
    assert res.returncode == 0, f"C99 object compile failed:\n{res.stderr}"
    _check_nm_no_heap(c_obj)

    res = _run_cmd(
        [
            GCC,
            "-std=c99",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-O2",
            "-ffp-contract=off",
            str(KERNELS_DIR / "c99" / "autonomy_kernel.c"),
            str(KERNELS_DIR / "c99" / "kernel_cli.c"),
            "-lm",
            "-o",
            str(c_cli),
        ]
    )
    assert res.returncode == 0, f"C99 CLI compile failed:\n{res.stderr}"
    _check_nm_no_heap(c_cli)

    # C++17 binary
    cpp_cli = build_dir / "cpp17_cli"
    res = _run_cmd(
        [
            GPP,
            "-std=c++17",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-O2",
            "-ffp-contract=off",
            "-I",
            str(KERNELS_DIR / "c99"),
            str(KERNELS_DIR / "c99" / "autonomy_kernel.c"),
            str(KERNELS_DIR / "cpp17" / "kernel_cli.cpp"),
            "-lm",
            "-o",
            str(cpp_cli),
        ]
    )
    assert res.returncode == 0, f"C++17 CLI compile failed:\n{res.stderr}"

    # Rust no_std core + CLI + unit test binary
    rust_rlib = build_dir / "libkernel_core.rlib"
    rust_cli = build_dir / "rust_cli"
    rust_test = build_dir / "rust_test"
    kernel_core_rs = KERNELS_DIR / "rust" / "kernel_core.rs"
    assert "#![no_std]" in kernel_core_rs.read_text(encoding="utf-8"), (
        "kernels/rust/kernel_core.rs must declare #![no_std]"
    )

    res = _run_cmd(
        [
            RUSTC,
            "--edition",
            "2021",
            "-O",
            "-D",
            "warnings",
            "--crate-type",
            "lib",
            "--crate-name",
            "kernel_core",
            str(kernel_core_rs),
            "-o",
            str(rust_rlib),
        ]
    )
    assert res.returncode == 0, f"Rust kernel_core compile failed:\n{res.stderr}"

    res = _run_cmd(
        [
            RUSTC,
            "--edition",
            "2021",
            "-O",
            "-D",
            "warnings",
            "--extern",
            f"kernel_core={rust_rlib}",
            str(KERNELS_DIR / "rust" / "autonomy_kernel.rs"),
            "-o",
            str(rust_cli),
        ]
    )
    assert res.returncode == 0, f"Rust CLI compile failed:\n{res.stderr}"

    res = _run_cmd(
        [
            RUSTC,
            "--edition",
            "2021",
            "-O",
            "-D",
            "warnings",
            "--test",
            "--extern",
            f"kernel_core={rust_rlib}",
            str(KERNELS_DIR / "rust" / "autonomy_kernel.rs"),
            "-o",
            str(rust_test),
        ]
    )
    assert res.returncode == 0, f"Rust test compile failed:\n{res.stderr}"
    res = _run_cmd([str(rust_test)])
    assert res.returncode == 0, f"Rust unit tests failed:\n{res.stdout}\n{res.stderr}"

    # Java compilation
    res = _run_cmd(
        [
            JAVAC,
            "-Xlint:all",
            "-Werror",
            "-d",
            str(java_dir),
            str(KERNELS_DIR / "java" / "AutonomyKernel.java"),
        ]
    )
    assert res.returncode == 0, f"Java compile failed:\n{res.stderr}"

    return {
        "c99": [str(c_cli)],
        "cpp17": [str(cpp_cli)],
        "rust": [str(rust_cli)],
        "java": [JAVA, "-cp", str(java_dir), "AutonomyKernel"],
        "js": [NODE, str(KERNELS_DIR / "js" / "autonomy_kernel.js")],
        "python": [PYTHON, str(KERNELS_DIR / "python" / "autonomy_kernel.py")],
    }


def run_cli_json(
    runners: dict[str, list[str]], runtime: str, args: list[str]
) -> dict[str, Any]:
    res = _run_cmd(runners[runtime] + args)
    assert res.returncode == 0, (
        f"{runtime} CLI failed on {args}: rc={res.returncode}\n"
        f"stdout={res.stdout}\nstderr={res.stderr}"
    )
    try:
        return json.loads(res.stdout)
    except json.JSONDecodeError as exc:
        pytest.fail(f"{runtime} CLI produced invalid JSON for {args}: {exc}\n{res.stdout}")


def assert_p8_results_parity(
    actual: dict[str, Any], expected: dict[str, Any], label: str
) -> None:
    assert actual["format"] == "P8", f"{label}: format={actual.get('format')}"
    assert actual["header_type"] == expected["header_type"], label
    assert actual["n"] == expected["n"], label
    assert actual["sum_p"] == expected["sum_p"], label
    assert actual["thresholds"] == expected["thresholds"], label
    assert actual["counts"] == expected["counts"], label
    assert actual["grid_11_counts"] == expected["grid_11_counts"], label
    assert_f64_bit_exact(actual["mean_p"], expected["mean_p"], f"{label}.mean_p")
    assert len(actual["fractions"]) == len(expected["fractions"]), label
    for idx, (a_f, e_f) in enumerate(zip(actual["fractions"], expected["fractions"])):
        assert_f64_bit_exact(a_f, e_f, f"{label}.fractions[{idx}]")
    assert_f64_bit_exact(actual["K_uniform"], expected["K_uniform"], f"{label}.K_uniform")
    assert_f64_bit_exact(
        actual["K_trapezoid"], expected["K_trapezoid"], f"{label}.K_trapezoid"
    )


def assert_float_results_parity(
    actual: dict[str, Any], expected: dict[str, Any], label: str
) -> None:
    assert actual["format"] == "FLOAT", f"{label}: format={actual.get('format')}"
    assert actual["n"] == expected["n"], label
    assert len(actual["taus"]) == len(expected["taus"]), label
    for idx, (a_t, e_t) in enumerate(zip(actual["taus"], expected["taus"])):
        assert_f64_bit_exact(a_t, e_t, f"{label}.taus[{idx}]")
    assert actual["A_counts"] == expected["A_counts"], label
    assert actual["grid_21_counts"] == expected["grid_21_counts"], label
    assert_f64_bit_exact(actual["mean_p"], expected["mean_p"], f"{label}.mean_p")
    assert len(actual["A_fractions"]) == len(expected["A_fractions"]), label
    for idx, (a_f, e_f) in enumerate(
        zip(actual["A_fractions"], expected["A_fractions"])
    ):
        assert_f64_bit_exact(a_f, e_f, f"{label}.A_fractions[{idx}]")
    assert_f64_bit_exact(actual["K_uniform"], expected["K_uniform"], f"{label}.K_uniform")
    assert_f64_bit_exact(
        actual["K_trapezoid"], expected["K_trapezoid"], f"{label}.K_trapezoid"
    )


def test_toolchains_and_unit_suites(compiled_runners: dict[str, list[str]]) -> None:
    for rt in RUNTIMES:
        assert rt in compiled_runners
    res = _run_cmd([NODE, "--test", str(KERNELS_DIR / "js" / "autonomy_kernel.test.js")])
    assert res.returncode == 0, f"Node unit tests failed:\n{res.stdout}\n{res.stderr}"


def test_golden_fixtures_exact_bytes_and_schema() -> None:
    golden_10 = (FIXTURES_DIR / "golden_10.p8").read_bytes()
    assert len(golden_10) == 12
    assert golden_10 == bytes([0x0A, 0x00] + CANONICAL_10_BYTES)

    subj07 = (FIXTURES_DIR / "subj07_w3d2_knee.p8").read_bytes()
    assert len(subj07) == 186
    pattern_14 = [102, 102, 204, 204, 230, 230, 230, 204, 204, 204, 204, 102, 102, 102]
    expected_payload = [51, 51] + [pattern_14[(i - 2) % 14] for i in range(2, 183)] + [204]
    assert subj07 == bytes([0xB8, 0x00] + expected_payload)

    sessions_raw = (FIXTURES_DIR / "sessions.log").read_text(encoding="utf-8")
    assert sessions_raw.endswith("\n")
    lines = sessions_raw.splitlines()
    assert lines == [
        "PAT=subj07;SES=week1_day1;TYPE=knee_gait;N=160;M=0.52;G=0.45;VG=0.12;K=0.47",
        "PAT=subj07;SES=week2_day1;TYPE=knee_gait;N=172;M=0.60;G=0.55;VG=0.17;K=0.54",
        "PAT=subj07;SES=week3_day2;TYPE=knee_gait;N=184;M=0.68;G=0.64;VG=0.21;K=0.61",
        "PAT=golden10;SES=vector_v1;TYPE=canonical_check;N=10;M=0.56;G=0.30;VG=0.10;K=0.52",
    ]

    summary = json.loads((FIXTURES_DIR / "subj07_w3d2_summary.json").read_text(encoding="utf-8"))
    assert summary["schema_version"] == "zoe.swellmark.universal_kernel.v1"
    assert summary["brand"] == "Zoe Swellmark Universal Autonomy Kernel"
    assert summary["constitutional"] == {
        "advisory_only": True,
        "clinical_action_authorized": False,
        "cure_claim": False,
        "wet_lab_validation_required": True,
        "sentience_claimed": False,
        "zoe_clone_claimed": False,
        "l5_agi_qualified": False,
    }
    assert summary["session"] == {
        "PAT": "subj07",
        "SES": "week3_day2",
        "TYPE": "knee_gait",
    }
    expected_p8 = oracle_eval_p8(bytes(expected_payload), "COMPACT2")
    p8_json = summary["p8"]
    assert p8_json["header_type"] == "COMPACT2"
    assert p8_json["n"] == 184
    assert p8_json["sum_p"] == 31716
    assert p8_json["thresholds"] == [128, 179, 217]
    assert p8_json["counts"] == [118, 118, 39]
    assert p8_json["grid_11_counts"] == [184, 184, 182, 182, 118, 118, 118, 118, 39, 0, 0]
    assert_f64_bit_exact(p8_json["mean_p"], expected_p8["mean_p"], "summary.mean_p")
    for idx in range(3):
        assert_f64_bit_exact(
            p8_json["fractions"][idx], expected_p8["fractions"][idx], f"summary.frac[{idx}]"
        )
    assert_f64_bit_exact(p8_json["K_uniform"], expected_p8["K_uniform"], "summary.K_uniform")
    assert_f64_bit_exact(
        p8_json["K_trapezoid"], expected_p8["K_trapezoid"], "summary.K_trapezoid"
    )
    assert (
        summary["micro_log"]
        == "PAT=subj07;SES=week3_day2;TYPE=knee_gait;N=184;M=0.68;G=0.64;VG=0.21;K=0.61"
    )


def test_p8_cross_runtime_bit_exact_parity(
    compiled_runners: dict[str, list[str]], tmp_path: Path
) -> None:
    boundary_bytes = bytes([127, 128, 129, 178, 179, 180, 216, 217, 218])
    n300_bytes = bytes((i * 37 + 13) % 256 for i in range(300))
    af_collision_payload = b"AF" + bytes((i % 251) for i in range(14416 - 2))
    assert len(af_collision_payload) == 14416
    n70000_payload = bytes((i * 19 + 7) % 256 for i in range(70000))

    cases: list[tuple[str, bytes, bytes, str]] = [
        ("n0_compact2", encode_compact2(b""), b"", "COMPACT2"),
        ("n0_p8af", encode_p8af(b""), b"", "P8AF"),
        ("n1_zero_compact2", encode_compact2(bytes([0])), bytes([0]), "COMPACT2"),
        ("n1_max_p8af", encode_p8af(bytes([255])), bytes([255]), "P8AF"),
        (
            "golden_10_fixture",
            (FIXTURES_DIR / "golden_10.p8").read_bytes(),
            bytes(CANONICAL_10_BYTES),
            "COMPACT2",
        ),
        (
            "golden_10_p8af",
            encode_p8af(bytes(CANONICAL_10_BYTES)),
            bytes(CANONICAL_10_BYTES),
            "P8AF",
        ),
        (
            "subj07_fixture",
            (FIXTURES_DIR / "subj07_w3d2_knee.p8").read_bytes(),
            (FIXTURES_DIR / "subj07_w3d2_knee.p8").read_bytes()[2:],
            "COMPACT2",
        ),
        ("n300_compact2", encode_compact2(n300_bytes), n300_bytes, "COMPACT2"),
        ("n300_p8af", encode_p8af(n300_bytes), n300_bytes, "P8AF"),
        ("boundary_strict_gt", encode_compact2(boundary_bytes), boundary_bytes, "COMPACT2"),
        ("all_zeros_32", encode_compact2(bytes([0] * 32)), bytes([0] * 32), "COMPACT2"),
        ("all_255_32", encode_compact2(bytes([255] * 32)), bytes([255] * 32), "COMPACT2"),
        (
            "n14416_af_collision_p8af",
            encode_p8af(af_collision_payload),
            af_collision_payload,
            "P8AF",
        ),
        ("n70000_streaming_p8af", encode_p8af(n70000_payload), n70000_payload, "P8AF"),
    ]

    for name, raw_bytes, payload, hdr in cases:
        p8_file = tmp_path / f"{name}.p8"
        p8_file.write_bytes(raw_bytes)
        expected = oracle_eval_p8(payload, hdr)
        results = {rt: run_cli_json(compiled_runners, rt, ["eval-p8", str(p8_file)]) for rt in RUNTIMES}
        for rt in RUNTIMES:
            assert_p8_results_parity(results[rt], expected, f"{name}:{rt}")

        if name == "boundary_strict_gt":
            assert results["python"]["counts"] == [7, 4, 1]
        if name == "all_255_32":
            assert results["python"]["grid_11_counts"][10] == 0


def test_p8_corrupted_and_truncated_headers_rejected(
    compiled_runners: dict[str, list[str]], tmp_path: Path
) -> None:
    af_collision_compact2_forged = encode_compact2(
        b"AF" + bytes([1, 0, 0, 0, 10, 0, 0, 0, 0, 0, 0, 0]) + bytes(14416 - 14)
    )
    bad_cases: dict[str, bytes] = {
        "empty": b"",
        "one_byte": b"\x01",
        "compact2_truncated": b"\x0a\x00\x01\x02\x03",
        "compact2_trailing": b"\x02\x00\x01\x02\x03",
        "p8af_truncated_8": b"P8AF\x01\x00\x00\x00",
        "p8af_truncated_15": b"P8AF\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00",
        "p8af_bad_version": encode_p8af(b"\x10\x20", version=2),
        "p8af_bad_flags": encode_p8af(b"\x10\x20", flags=1),
        "p8af_bad_reserved": encode_p8af(b"\x10\x20", reserved=1),
        "p8af_short_payload": encode_p8af(b"\x10\x20", n_override=3),
        "p8af_long_payload": encode_p8af(b"\x10\x20\x30", n_override=2),
        "p8af_over_max_n": encode_p8af(b"", n_override=1048577),
        "compact2_af_collision_precedence": af_collision_compact2_forged,
    }
    for name, raw in bad_cases.items():
        bad_file = tmp_path / f"bad_{name}.p8"
        bad_file.write_bytes(raw)
        for rt in RUNTIMES:
            res = _run_cmd(compiled_runners[rt] + ["eval-p8", str(bad_file)])
            assert res.returncode != 0, (
                f"{rt} unexpectedly succeeded on corrupted P8 '{name}': {res.stdout}"
            )


def test_float_autonomy_kernel_and_canonical_10_parity(
    compiled_runners: dict[str, list[str]],
) -> None:
    canon_csv = ",".join(str(v) for v in CANONICAL_10_FLOATS)
    expected_canon = oracle_eval_float(CANONICAL_10_FLOATS, DEFAULT_FLOAT_TAUS)
    assert expected_canon["n"] == 10
    assert abs(expected_canon["mean_p"] - 0.56) < 1e-15
    assert expected_canon["A_counts"] == [6, 3, 1]
    assert expected_canon["A_fractions"] == [0.6, 0.3, 0.1]
    assert sum(expected_canon["grid_21_counts"]) == 112
    assert_f64_bit_exact(expected_canon["K_uniform"], 112.0 / 210.0, "oracle.canon.K")

    for args in (
        ["eval-float", canon_csv],
        ["eval-float", canon_csv, "0.5,0.7,0.85"],
    ):
        for rt in RUNTIMES:
            actual = run_cli_json(compiled_runners, rt, args)
            assert_float_results_parity(actual, expected_canon, f"canon:{rt}:{args}")

    # N=0 float case
    expected_empty = oracle_eval_float([], DEFAULT_FLOAT_TAUS)
    for rt in RUNTIMES:
        actual = run_cli_json(compiled_runners, rt, ["eval-float", ""])
        assert_float_results_parity(actual, expected_empty, f"float_empty:{rt}")

    # Boundary strict > floats
    boundary_floats = [0.0, 0.5, 0.7, 0.85, 1.0]
    expected_boundary = oracle_eval_float(boundary_floats, DEFAULT_FLOAT_TAUS)
    assert expected_boundary["A_counts"] == [3, 2, 1]
    assert expected_boundary["grid_21_counts"][20] == 0
    for rt in RUNTIMES:
        actual = run_cli_json(
            compiled_runners, rt, ["eval-float", "0.0,0.5,0.7,0.85,1.0"]
        )
        assert_float_results_parity(actual, expected_boundary, f"float_boundary:{rt}")

    # canonical-check command across all 6 runtimes
    expected_p8_canon = oracle_eval_p8(bytes(CANONICAL_10_BYTES), "COMPACT2")
    for rt in RUNTIMES:
        cc = run_cli_json(compiled_runners, rt, ["canonical-check"])
        assert cc.get("ok") is True, f"{rt} canonical-check ok != True: {cc}"
        assert_float_results_parity(
            cc["float_result"], expected_canon, f"canonical_check.float:{rt}"
        )
        assert_p8_results_parity(
            cc["p8_result"], expected_p8_canon, f"canonical_check.p8:{rt}"
        )


def test_float_invalid_inputs_rejected(compiled_runners: dict[str, list[str]]) -> None:
    invalid_calls = [
        ["eval-float", "NaN"],
        ["eval-float", "0.2,nan,0.4"],
        ["eval-float", "Inf"],
        ["eval-float", "-Inf"],
        ["eval-float", "0.2,1.01"],
        ["eval-float", "-0.01,0.2"],
        ["eval-float", "0x1.0p-1"],
        ["eval-float", "0.5_0"],
        ["eval-float", "0.2,0.4", ""],
        ["eval-float", "0.1,,0.2"],
        ["eval-float", "0.1, ,0.2"],
        ["eval-float", "0.2,0.4", "0.5,1.05"],
        ["eval-float", "0.2,0.4", "-0.01"],
        ["eval-float", "0.2,0.4", "NaN"],
    ]
    for args in invalid_calls:
        for rt in RUNTIMES:
            res = _run_cmd(compiled_runners[rt] + args)
            assert res.returncode != 0, (
                f"{rt} unexpectedly succeeded on invalid float args {args}: {res.stdout}"
            )


def test_log_parsing_and_to_log_roundtrip_parity(
    compiled_runners: dict[str, list[str]],
) -> None:
    lines = (FIXTURES_DIR / "sessions.log").read_text(encoding="utf-8").splitlines()
    for line in lines:
        parsed_by_rt = {
            rt: run_cli_json(compiled_runners, rt, ["parse-log", line]) for rt in RUNTIMES
        }
        ref = parsed_by_rt["python"]
        for rt in RUNTIMES:
            cur = parsed_by_rt[rt]
            assert cur["PAT"] == ref["PAT"], f"{rt} PAT"
            assert cur["SES"] == ref["SES"], f"{rt} SES"
            assert cur["TYPE"] == ref["TYPE"], f"{rt} TYPE"
            assert cur["N"] == ref["N"] and isinstance(cur["N"], int), f"{rt} N"
            for key in ("M", "G", "VG", "K"):
                assert_f64_bit_exact(cur[key], ref[key], f"{rt}.{key}")

    # Valid N=0 with various zero representations + valid id punctuation
    valid_edge_lines = [
        "PAT=a_1.b-2;SES=s0;TYPE=t0;N=0;M=0;G=0.0;VG=0.00;K=0.000000",
        "PAT=s1;SES=s2;TYPE=t3;N=100;M=1;G=1.0;VG=0.000001;K=0.999999",
    ]
    for line in valid_edge_lines:
        parsed_by_rt = {
            rt: run_cli_json(compiled_runners, rt, ["parse-log", line]) for rt in RUNTIMES
        }
        ref = parsed_by_rt["python"]
        for rt in RUNTIMES:
            assert parsed_by_rt[rt]["N"] == ref["N"]
            for key in ("M", "G", "VG", "K"):
                assert_f64_bit_exact(parsed_by_rt[rt][key], ref[key], f"edge:{rt}.{key}")

    # to-log parity and roundtrip on both fixtures
    roundtrip_specs = [
        (
            "subj07",
            "week3_day2",
            "knee_gait",
            FIXTURES_DIR / "subj07_w3d2_knee.p8",
            "PAT=subj07;SES=week3_day2;TYPE=knee_gait;N=184;M=0.68;G=0.64;VG=0.21;K=0.61",
        ),
        (
            "golden10",
            "vector_v1",
            "canonical_check",
            FIXTURES_DIR / "golden_10.p8",
            "PAT=golden10;SES=vector_v1;TYPE=canonical_check;N=10;M=0.56;G=0.30;VG=0.10;K=0.52",
        ),
    ]
    for pat, ses, typ, p8_path, expected_line in roundtrip_specs:
        for rt in RUNTIMES:
            res = _run_cmd(
                compiled_runners[rt] + ["to-log", pat, ses, typ, str(p8_path)]
            )
            assert res.returncode == 0, f"{rt} to-log failed: {res.stderr}"
            emitted = res.stdout.rstrip("\r\n")
            assert emitted == expected_line, f"{rt} to-log emitted {emitted!r}"
            parsed = run_cli_json(compiled_runners, rt, ["parse-log", emitted])
            assert parsed["PAT"] == pat
            assert parsed["SES"] == ses
            assert parsed["TYPE"] == typ


def test_log_malformed_and_pii_rejected(
    compiled_runners: dict[str, list[str]],
) -> None:
    malformed_lines = [
        # Missing key
        "PAT=subj07;SES=w1;TYPE=knee_gait;N=10;M=0.50;G=0.30;VG=0.10",
        # Swapped order
        "SES=w1;PAT=subj07;TYPE=knee_gait;N=10;M=0.50;G=0.30;VG=0.10;K=0.50",
        # Extra key
        "PAT=subj07;SES=w1;TYPE=knee_gait;N=10;M=0.50;G=0.30;VG=0.10;K=0.50;X=1",
        # PII keys
        "MRN=12345;SES=w1;TYPE=knee_gait;N=10;M=0.50;G=0.30;VG=0.10;K=0.50",
        "NAME=anon;SES=w1;TYPE=knee_gait;N=10;M=0.50;G=0.30;VG=0.10;K=0.50",
        "PAT=subj07;SES=w1;TYPE=knee_gait;N=10;M=0.50;G=0.30;VG=0.10;K=0.50;MRN=999",
        # PII-like values
        "PAT=MRN1234;SES=w1;TYPE=knee_gait;N=10;M=0.50;G=0.30;VG=0.10;K=0.50",
        "PAT=123-45-6789;SES=w1;TYPE=knee_gait;N=10;M=0.50;G=0.30;VG=0.10;K=0.50",
        # Dot path segments
        "PAT=.;SES=w1;TYPE=knee_gait;N=10;M=0.50;G=0.30;VG=0.10;K=0.50",
        "PAT=..;SES=w1;TYPE=knee_gait;N=10;M=0.50;G=0.30;VG=0.10;K=0.50",
        # Leading / trailing whitespace
        " PAT=subj07;SES=w1;TYPE=knee_gait;N=10;M=0.50;G=0.30;VG=0.10;K=0.50",
        "PAT=subj07;SES=w1;TYPE=knee_gait;N=10;M=0.50;G=0.30;VG=0.10;K=0.50 ",
        # Invalid N and numeric values
        "PAT=subj07;SES=w1;TYPE=knee_gait;N=-1;M=0.50;G=0.30;VG=0.10;K=0.50",
        "PAT=subj07;SES=w1;TYPE=knee_gait;N=10;M=NaN;G=0.30;VG=0.10;K=0.50",
        "PAT=subj07;SES=w1;TYPE=knee_gait;N=10;M=0.50;G=1.05;VG=0.10;K=0.50",
        "PAT=subj07;SES=w1;TYPE=knee_gait;N=10;M=0.50;G=0.30;VG=-0.1;K=0.50",
        # Delimiter injection & trailing semicolon
        "PAT=a;b;SES=w1;TYPE=knee_gait;N=10;M=0.50;G=0.30;VG=0.10;K=0.50",
        "PAT=subj07;SES=w1;TYPE=knee_gait;N=10;M=0.50;G=0.30;VG=0.10;K=0.50;",
        # N=0 with non-zero M
        "PAT=subj07;SES=w1;TYPE=knee_gait;N=0;M=0.10;G=0.00;VG=0.00;K=0.00",
        # Scientific notation / malformed decimals
        "PAT=subj07;SES=w1;TYPE=knee_gait;N=10;M=5e-1;G=0.30;VG=0.10;K=0.50",
        "PAT=subj07;SES=w1;TYPE=knee_gait;N=10;M=.5;G=0.30;VG=0.10;K=0.50",
        "PAT=subj07;SES=w1;TYPE=knee_gait;N=10;M=1.;G=0.30;VG=0.10;K=0.50",
    ]
    for bad_line in malformed_lines:
        for rt in RUNTIMES:
            res = _run_cmd(compiled_runners[rt] + ["parse-log", bad_line])
            assert res.returncode != 0, (
                f"{rt} unexpectedly parsed malformed LOG {bad_line!r}: {res.stdout}"
            )

    # Reject invalid IDs on to-log too
    for bad_id in (".", "..", "bad;id", "MRN123", ""):
        for rt in RUNTIMES:
            res = _run_cmd(
                compiled_runners[rt]
                + ["to-log", bad_id, "ses1", "knee_gait", str(FIXTURES_DIR / "golden_10.p8")]
            )
            assert res.returncode != 0, (
                f"{rt} to-log unexpectedly accepted bad PAT {bad_id!r}"
            )


def test_negative_zero_canonicalization_parity(
    compiled_runners: dict[str, list[str]],
) -> None:
    pos_zero_bits = f64_bits(0.0)
    assert pos_zero_bits != f64_bits(-0.0)

    cli_cases = (
        (["eval-float", "-0.0,0.0", "-0.0"], [0.0]),
        (["eval-float", "-0.0"], DEFAULT_FLOAT_TAUS),
    )
    for args, expected_taus in cli_cases:
        for rt in RUNTIMES:
            res = _run_cmd(compiled_runners[rt] + args)
            assert res.returncode == 0, (
                f"{rt} failed on {args}: rc={res.returncode}\n{res.stderr}"
            )
            assert "-0" not in res.stdout, (
                f"{rt} emitted negative zero in stdout for {args}: {res.stdout}"
            )
            data = json.loads(res.stdout)
            assert f64_bits(data["mean_p"]) == pos_zero_bits, (
                f"{rt} mean_p not +0.0 bit-exact for {args}"
            )
            assert len(data["taus"]) == len(expected_taus)
            for idx, (tau_val, exp_tau) in enumerate(zip(data["taus"], expected_taus)):
                assert f64_bits(tau_val) == f64_bits(exp_tau), (
                    f"{rt} taus[{idx}] mismatch for {args}: {tau_val!r} != {exp_tau!r}"
                )


def test_library_empty_taus_and_thresholds_rejected(
    compiled_runners: dict[str, list[str]], tmp_path: Path
) -> None:
    # 1. Python library API
    py_script = (
        "import sys; sys.path.insert(0, r'" + str(KERNELS_DIR / "python") + "'); "
        "import autonomy_kernel as ak; "
        "p8 = bytes([1, 0, 51]); "
        "\nfor fn in ("
        "lambda: ak.autonomy_kernel([0.2, 0.4], taus=[]), "
        "lambda: ak.eval_p8(p8, thresholds=[])"
        "):\n"
        "    raised = False\n"
        "    try:\n"
        "        fn()\n"
        "    except Exception:\n"
        "        raised = True\n"
        "    assert raised, 'Python library failed to reject empty list'\n"
    )
    res_py = _run_cmd([PYTHON, "-c", py_script])
    assert res_py.returncode == 0, f"Python library empty list check failed:\n{res_py.stderr}"

    # 2. JS library API
    js_path_lit = json.dumps(str(KERNELS_DIR / "js" / "autonomy_kernel.js"))
    js_script = (
        f"const ak = require({js_path_lit}); "
        "let threw1 = false; "
        "try { ak.autonomy_kernel([0.2, 0.4], []); } catch (e) { threw1 = true; } "
        "let threw2 = false; "
        "try { ak.eval_p8(Buffer.from([1, 0, 51]), []); } catch (e) { threw2 = true; } "
        "if (!threw1 || !threw2) { console.error({threw1, threw2}); process.exit(1); }"
    )
    res_js = _run_cmd([NODE, "-e", js_script])
    assert res_js.returncode == 0, f"JS library empty list check failed:\n{res_js.stderr}"

    # 3. Java library API
    java_cp = compiled_runners["java"][2]
    java_harness = tmp_path / "EmptyArgsCheck.java"
    java_harness.write_text(
        """public class EmptyArgsCheck {
    public static void main(String[] args) {
        boolean threw1 = false;
        try {
            AutonomyKernel.autonomyKernel(new double[] {0.2, 0.4}, new double[0]);
        } catch (IllegalArgumentException e) {
            threw1 = true;
        }
        boolean threw2 = false;
        try {
            AutonomyKernel.evalP8(new byte[] {1, 0, 51}, new int[0]);
        } catch (IllegalArgumentException e) {
            threw2 = true;
        }
        if (!threw1 || !threw2) {
            System.err.println("threw1=" + threw1 + " threw2=" + threw2);
            System.exit(1);
        }
    }
}
""",
        encoding="utf-8",
    )
    res_javac = _run_cmd(
        [JAVAC, "-Xlint:all", "-Werror", "-cp", java_cp, "-d", str(tmp_path), str(java_harness)]
    )
    assert res_javac.returncode == 0, f"Java harness compile failed:\n{res_javac.stderr}"
    res_java = _run_cmd([JAVA, "-cp", f"{java_cp}:{tmp_path}", "EmptyArgsCheck"])
    assert res_java.returncode == 0, f"Java library empty list check failed:\n{res_java.stderr}"

