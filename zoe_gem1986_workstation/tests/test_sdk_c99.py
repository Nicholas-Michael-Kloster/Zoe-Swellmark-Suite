"""Black-box C99 compilation, ASan/UBSan, CLI, and API tests for sdk/."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest

WORKSPACE = Path("/home/cowboy/teamwork_projects/zoe_gem1986_workstation")
SDK_DIR = WORKSPACE / "sdk"
GCC = "/usr/bin/gcc"
CFLAGS_BASE = ["-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic", "-O2"]
CFLAGS_ASAN = CFLAGS_BASE + ["-fsanitize=address,undefined"]

CANONICAL_P10 = [0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75]
CANONICAL_P8 = [51, 102, 128, 166, 179, 204, 230, 26, 153, 191]


def _compile_c99(
    sources: list[Path],
    out_bin: Path,
    defines: list[str] | None = None,
    asan: bool = False,
) -> None:
    cmd = [GCC]
    cmd.extend(CFLAGS_ASAN if asan else CFLAGS_BASE)
    if defines:
        cmd.extend(defines)
    cmd.extend(str(s) for s in sources)
    cmd.extend(["-I", str(SDK_DIR), "-lm", "-o", str(out_bin)])
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    assert res.returncode == 0, f"gcc failed:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
    assert res.stderr.strip() == "", f"unexpected compiler output:\n{res.stderr}"


def _assert_clean_sanitizers(stderr_text: str) -> None:
    for marker in (
        "AddressSanitizer",
        "UndefinedBehaviorSanitizer",
        "LeakSanitizer",
        "runtime error:",
        "ERROR: ",
    ):
        assert marker not in stderr_text, f"Sanitizer/runtime error detected:\n{stderr_text}"


def _lookup(mapping: dict[str, Any], *aliases: str) -> Any:
    lower_map = {k.lower(): v for k, v in mapping.items()}
    for alias in aliases:
        if alias in mapping:
            return mapping[alias]
        if alias.lower() in lower_map:
            return lower_map[alias.lower()]
    raise KeyError(f"None of {aliases} found in keys {sorted(mapping.keys())}")


def _extract_json_payload(stdout_text: str) -> dict[str, Any]:
    text = stdout_text.strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    end = text.rfind("}")
    assert start != -1 and end > start, f"Expected JSON object in stdout:\n{stdout_text}"
    parsed = json.loads(text[start : end + 1])
    assert isinstance(parsed, dict)
    return parsed


def test_sdk_contains_no_compiled_elf_binaries() -> None:
    elf_files = []
    for path in SDK_DIR.rglob("*"):
        if path.is_file():
            with path.open("rb") as fh:
                magic = fh.read(4)
            if magic == b"\x7fELF":
                elf_files.append(str(path.relative_to(WORKSPACE)))
    assert elf_files == [], f"sdk/ must not contain compiled ELF binaries: {elf_files}"


@pytest.mark.parametrize("asan", [False, True], ids=["O2", "ASan+UBSan"])
def test_autonomy_console_selftest_portable_tmpdir(tmp_path: Path, asan: bool) -> None:
    bin_path = tmp_path / ("autonomy_console_asan" if asan else "autonomy_console")
    _compile_c99(
        [SDK_DIR / "autonomy_core.c"],
        bin_path,
        defines=["-DAUTONOMY_CLI_MAIN"],
        asan=asan,
    )

    isolated_tmp = tmp_path / "tmp_io"
    isolated_tmp.mkdir()
    env = os.environ.copy()
    env["TMPDIR"] = str(isolated_tmp)

    res = subprocess.run(
        [str(bin_path), "--selftest"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"--selftest failed ({res.returncode}):\n{res.stderr}\n{res.stdout}"
    _assert_clean_sanitizers(res.stderr)
    assert "AUTONOMY.COM CONSOLE" in res.stdout
    assert "Verified GEM Alert String" in res.stdout
    assert not (tmp_path / "artifacts").exists(), "--selftest must not rely on relative artifacts/ path"
    leftovers = list(isolated_tmp.iterdir())
    assert leftovers == [], f"--selftest left temp files behind: {leftovers}"


@pytest.mark.parametrize("asan", [False, True], ids=["O2", "ASan+UBSan"])
def test_autonomy_console_vector10_parity_and_constitution(tmp_path: Path, asan: bool) -> None:
    bin_path = tmp_path / ("autonomy_console_v10_asan" if asan else "autonomy_console_v10")
    _compile_c99(
        [SDK_DIR / "autonomy_core.c"],
        bin_path,
        defines=["-DAUTONOMY_CLI_MAIN"],
        asan=asan,
    )

    res = subprocess.run(
        [str(bin_path), "--vector10"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"--vector10 failed ({res.returncode}):\n{res.stderr}\n{res.stdout}"
    _assert_clean_sanitizers(res.stderr)

    data = _extract_json_payload(res.stdout)
    assert _lookup(data, "n", "n_events") == 10
    assert abs(_lookup(data, "meanP", "mean_p", "mean") - 0.56) < 1e-12
    assert abs(_lookup(data, "K_uniform", "k_uniform") - 0.56) < 1e-12
    assert abs(_lookup(data, "K_uniform_21pt", "k_uniform_21pt") - 0.56) < 1e-12

    a_tau = data["A_tau"]
    assert isinstance(a_tau, dict)
    assert abs(_lookup(a_tau, "0.50", "0.5") - 0.6) < 1e-12
    assert abs(_lookup(a_tau, "0.70", "0.7") - 0.3) < 1e-12
    assert abs(_lookup(a_tau, "0.85") - 0.1) < 1e-12

    p8 = _lookup(data, "P8", "p8", "p8_quantized")
    assert p8 == CANONICAL_P8

    const_obj = data.get("constitution")
    assert isinstance(const_obj, dict), f"Missing constitution object in --vector10 JSON: {data}"
    assert const_obj["advisory_only"] is True
    assert const_obj["clinical_action_authorized"] is False
    assert const_obj["cure_claim"] is False
    assert const_obj["wet_lab_validation_required"] is True
    assert const_obj["sentience_claimed"] is False
    assert const_obj["zoe_clone_claimed"] is False
    assert const_obj["l5_agi_qualified"] is False


@pytest.mark.parametrize("asan", [False, True], ids=["O2", "ASan+UBSan"])
def test_autonomy_console_reads_subj07_p_file(tmp_path: Path, asan: bool) -> None:
    bin_path = tmp_path / ("autonomy_console_p_asan" if asan else "autonomy_console_p")
    _compile_c99(
        [SDK_DIR / "autonomy_core.c"],
        bin_path,
        defines=["-DAUTONOMY_CLI_MAIN"],
        asan=asan,
    )

    p_file = SDK_DIR / "autonomy_data" / "cpm_gem_p_files" / "S07W4D1K.P"
    res = subprocess.run(
        [str(bin_path), str(p_file)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"reading {p_file} failed:\n{res.stderr}\n{res.stdout}"
    _assert_clean_sanitizers(res.stderr)
    assert "subj07" in res.stdout
    assert "week4_day1" in res.stdout
    assert "knee_gait" in res.stdout
    assert "LATE" in res.stdout
    assert "Events: 60" in res.stdout
    assert "K_uniform" in res.stdout


@pytest.mark.parametrize("asan", [False, True], ids=["O2", "ASan+UBSan"])
def test_gem_autonomy_host_selftest_cwd_and_env_independent(tmp_path: Path, asan: bool) -> None:
    bin_path = tmp_path / ("gem_autonomy_asan" if asan else "gem_autonomy_test")
    _compile_c99(
        [SDK_DIR / "gem_autonomy.c", SDK_DIR / "autonomy_core.c"],
        bin_path,
        defines=["-DGEM_HOST_SELFTEST"],
        asan=asan,
    )

    # 1. Run from sdk/ directly
    res_sdk = subprocess.run(
        [str(bin_path)],
        cwd=SDK_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_sdk.returncode == 0, f"gem_autonomy_test (cwd=sdk) failed:\n{res_sdk.stderr}\n{res_sdk.stdout}"
    _assert_clean_sanitizers(res_sdk.stderr)
    assert "ALL DRI GEM VDI/AES SELFTEST ASSERTIONS PASSED." in res_sdk.stdout

    # 2. Run from workspace root (auto-probe sdk/autonomy_data/cpm_gem_p_files)
    res_ws = subprocess.run(
        [str(bin_path)],
        cwd=WORKSPACE,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_ws.returncode == 0, f"gem_autonomy_test (cwd=workspace) failed:\n{res_ws.stderr}\n{res_ws.stdout}"
    _assert_clean_sanitizers(res_ws.stderr)
    assert "ALL DRI GEM VDI/AES SELFTEST ASSERTIONS PASSED." in res_ws.stdout

    # 3. Run from tmp_path with AUTONOMY_DATA_DIR set
    env = os.environ.copy()
    env["AUTONOMY_DATA_DIR"] = str(SDK_DIR / "autonomy_data")
    res_env = subprocess.run(
        [str(bin_path)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_env.returncode == 0, f"gem_autonomy_test (AUTONOMY_DATA_DIR) failed:\n{res_env.stderr}\n{res_env.stdout}"
    _assert_clean_sanitizers(res_env.stderr)
    assert "ALL DRI GEM VDI/AES SELFTEST ASSERTIONS PASSED." in res_env.stdout


def test_c99_core_edge_cases_weights_kernels_and_constitution(tmp_path: Path) -> None:
    harness = tmp_path / "c99_api_probe.c"
    harness.write_text(
        """
#include "autonomy_core.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    /* 1. clamp01 NaN/bounds/-0.0 guards */
    double nan_val = strtod("NAN", NULL);
    if (clamp01(nan_val) != 0.0) return 10;
    if (clamp01(-1.0) != 0.0) return 11;
    if (clamp01(2.5) != 1.0) return 12;
    if (signbit(clamp01(-0.0))) return 13;

    /* 2. NULL / n<=0 guards */
    ATauEntry entries[3];
    const double taus[3] = {0.50, 0.70, 0.85};
    compute_A_tau(NULL, 0, taus, 3, entries);
    if (entries[0].count != 0 || entries[0].fraction != 0.0) return 20;
    if (compute_K_phi_exact(NULL, 0, phi_uniform) != 0.0) return 21;
    if (compute_K_uniform_21pt(NULL, 0) != 0.0) return 22;

    /* 3. phi(0)=0, phi(1)=1 boundary normalization */
    if (fabs(phi_uniform(0.0)) > 1e-12 || fabs(phi_uniform(1.0) - 1.0) > 1e-12) return 30;
    if (fabs(phi_rehab_early(0.0)) > 1e-12 || fabs(phi_rehab_early(1.0) - 1.0) > 1e-12) return 31;
    if (fabs(phi_rehab_late(0.0)) > 1e-12 || fabs(phi_rehab_late(1.0) - 1.0) > 1e-12) return 32;

    /* 4. Normalized phase weights sum to 1.00 across all phases */
    RehabPhase phases[3] = {REHAB_PHASE_EARLY, REHAB_PHASE_MIDDLE, REHAB_PHASE_LATE};
    for (int i = 0; i < 3; ++i) {
        double e_k = (phases[i] == REHAB_PHASE_LATE) ? 0.72 : 0.50;
        KneeGaitCycle k = {0.60, 0.60, 0.55, 0.55, 0.80, e_k, 0.0, 1.0, 0.0, false, false, phases[i]};
        if (fabs(score_knee_gait_cycle(&k).value - 1.0) > 1e-12) return 40 + i;

        double e_a = (phases[i] == REHAB_PHASE_LATE) ? 0.70 : 0.48;
        AnkleGaitCycle a = {2.5, 0.55, 0.55, 0.80, e_a, 0.0, 0.0, 1.0, 0.0, false, false, phases[i]};
        if (fabs(score_ankle_gait_cycle(&a).value - 1.0) > 1e-12) return 50 + i;

        double e_r = (phases[i] == REHAB_PHASE_LATE) ? 0.80 : ((phases[i] == REHAB_PHASE_MIDDLE) ? 0.65 : 0.50);
        ArmReachEpisode r = {true, 0.0, 2.0, 1.0, e_r, 0.0, 0.2, 1.0, 0.0, 0.0, false, false, phases[i]};
        if (fabs(score_arm_reach(&r).value - 1.0) > 1e-12) return 60 + i;
    }
    FunctionalTaskEpisode t = {1.0, 1.0, 1.0, true, 12.0, 1.0, 0.0, 0.0, false, false};
    if (fabs(score_functional_task(&t).value - 1.0) > 1e-12) return 70;

    /* 5. Canonical 10-value vector & quantize_p8 */
    const double p10[10] = {0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75};
    const int expected_p8[10] = {51, 102, 128, 166, 179, 204, 230, 26, 153, 191};
    for (int i = 0; i < 10; ++i) {
        if ((int)quantize_p8(p10[i]) != expected_p8[i]) return 80 + i;
    }
    if (fabs(compute_K_phi_exact(p10, 10, phi_uniform) - 0.56) > 1e-12) return 90;
    if (fabs(compute_K_uniform_21pt(p10, 10) - 0.56) > 1e-12) return 91;

    /* 6. read_cartridge_p_file safety on invalid args & overlong line draining */
    if (read_cartridge_p_file("nonexistent_file_xyz.P", NULL, NULL, NULL, NULL, NULL, 0) >= 0) return 95;

    {
        FILE *fp1 = fopen("overlong_comment.P", "w");
        if (!fp1) return 96;
        fputs("# ", fp1);
        for (int i = 0; i < 160; ++i) fputc('A', fp1);
        fputs(" 0.9123\\n0.4000\\n", fp1);
        fclose(fp1);

        double out1[8];
        int n1 = read_cartridge_p_file("overlong_comment.P", NULL, NULL, NULL, NULL, out1, 8);
        if (n1 != 1 || fabs(out1[0] - 0.4000) > 1e-12) return 97;
    }

    {
        FILE *fp2 = fopen("overlong_num.P", "w");
        if (!fp2) return 98;
        fputs("0.", fp2);
        for (int i = 0; i < 200; ++i) fputc('5', fp2);
        fputs("\\n0.4000\\n", fp2);
        fclose(fp2);

        double out2[8];
        int n2 = read_cartridge_p_file("overlong_num.P", NULL, NULL, NULL, NULL, out2, 8);
        if (n2 != 2 || fabs(out2[0] - (5.0 / 9.0)) > 1e-6 || fabs(out2[1] - 0.4000) > 1e-12) return 99;
    }

    /* 7. Constitutional invariants */
    AutonomyConstitution c = autonomy_get_constitution();
    if (!c.advisory_only) return 100;
    if (c.clinical_action_authorized) return 101;
    if (c.cure_claim) return 102;
    if (!c.wet_lab_validation_required) return 103;
    if (c.sentience_claimed) return 104;
    if (c.zoe_clone_claimed) return 105;
    if (c.l5_agi_qualified) return 106;

    printf("C99_API_PROBE_OK\\n");
    return 0;
}
""",
        encoding="utf-8",
    )

    bin_path = tmp_path / "c99_api_probe"
    _compile_c99([harness, SDK_DIR / "autonomy_core.c"], bin_path, asan=True)

    res = subprocess.run([str(bin_path)], cwd=tmp_path, capture_output=True, text=True, check=False)
    assert res.returncode == 0, f"c99_api_probe failed ({res.returncode}):\n{res.stderr}\n{res.stdout}"
    _assert_clean_sanitizers(res.stderr)
    assert "C99_API_PROBE_OK" in res.stdout
