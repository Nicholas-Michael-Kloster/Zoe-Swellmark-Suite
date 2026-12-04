#!/usr/bin/env python3
"""
Offline Rust unit-test runner for src-tauri/src/{accessible_volume,prosody_yin,resonance}.rs.

1. Attempts `cargo test --offline` in `src-tauri/`.
2. When `tauri` is unavailable in offline cache, compiles and runs ALL `#[cfg(test)]`
   unit tests across `accessible_volume.rs`, `prosody_yin.rs`, and `resonance.rs`
   using `rustc --edition 2021 --test` in a temporary directory with a minimal
   local `serde` derive shim (never touching Cargo.toml, Cargo.lock, or target/).
"""

from __future__ import annotations

from pathlib import Path
import re
import subprocess
import sys
import tempfile

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_TAURI = REPO_ROOT / "src-tauri"
RS_MODULES = [
    SRC_TAURI / "src" / "accessible_volume.rs",
    SRC_TAURI / "src" / "prosody_yin.rs",
    SRC_TAURI / "src" / "resonance.rs",
]

SERDE_DERIVE_RS = """
extern crate proc_macro;
use proc_macro::TokenStream;

#[proc_macro_derive(Serialize, attributes(serde))]
pub fn derive_serialize(_input: TokenStream) -> TokenStream {
    TokenStream::new()
}

#[proc_macro_derive(Deserialize, attributes(serde))]
pub fn derive_deserialize(_input: TokenStream) -> TokenStream {
    TokenStream::new()
}
"""

SERDE_LIB_RS = """
pub use serde_derive::{Deserialize, Serialize};

pub trait Serialize {}
pub trait Deserialize<'de> {}
"""


def run_cmd(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        text=True,
        capture_output=True,
        check=False,
    )


def verify_test_output(stdout: str) -> None:
    lines = stdout.splitlines()
    passed_tests = [ln for ln in lines if ln.startswith("test ") and ln.endswith("... ok")]
    failed_tests = [ln for ln in lines if ln.startswith("test ") and ln.endswith("... FAILED")]
    assert not failed_tests, f"Rust unit tests failed:\n" + "\n".join(failed_tests)
    assert "test result: ok." in stdout, f"Missing 'test result: ok.' in output:\n{stdout}"

    # Verify each of the 3 pure Rust modules actually executed unit tests.
    for mod_name in ("accessible_volume", "prosody_yin", "resonance"):
        hits = [ln for ln in passed_tests if f"{mod_name}::" in ln]
        assert hits, f"Expected at least 1 #[cfg(test)] test in module {mod_name}, got:\n{stdout}"

    m = re.search(r"test result: ok\.\s+(\d+)\s+passed;\s+(\d+)\s+failed", stdout)
    assert m, f"Could not parse test summary from:\n{stdout}"
    total_passed = int(m.group(1))
    total_failed = int(m.group(2))
    assert total_failed == 0 and total_passed >= 3, f"Unexpected counts: passed={total_passed}, failed={total_failed}"
    print(f"[PASS] Rust offline unit tests: {total_passed} passed across accessible_volume, prosody_yin, resonance.")


def main() -> int:
    for mod_path in RS_MODULES:
        assert mod_path.is_file(), f"Missing Rust module: {mod_path}"

    # Try cargo test --offline first (works if tauri is ever vendored/cached)
    cargo_res = run_cmd(["cargo", "test", "--offline"], cwd=SRC_TAURI)
    if cargo_res.returncode == 0:
        print("[INFO] cargo test --offline succeeded natively.")
        verify_test_output(cargo_res.stdout)
        return 0

    print("[INFO] cargo test --offline unavailable without tauri cache; using temp rustc + serde shim harness.")
    with tempfile.TemporaryDirectory(prefix="zoe_rust_test_") as tmp:
        tmp_dir = Path(tmp)
        derive_src = tmp_dir / "serde_derive.rs"
        serde_src = tmp_dir / "serde.rs"
        lib_src = tmp_dir / "lib.rs"

        derive_src.write_text(SERDE_DERIVE_RS, encoding="utf-8")
        serde_src.write_text(SERDE_LIB_RS, encoding="utf-8")

        derive_so = tmp_dir / "libserde_derive.so"
        serde_rlib = tmp_dir / "libserde.rlib"
        test_bin = tmp_dir / "rust_unit_tests"

        r1 = run_cmd([
            "rustc", "--edition", "2021", "--crate-type", "proc-macro",
            "--crate-name", "serde_derive", str(derive_src), "-o", str(derive_so),
        ])
        assert r1.returncode == 0, f"Failed to build serde_derive shim:\n{r1.stderr}"

        r2 = run_cmd([
            "rustc", "--edition", "2021", "--crate-type", "rlib",
            "--crate-name", "serde", str(serde_src),
            "--extern", f"serde_derive={derive_so}",
            "-L", str(tmp_dir),
            "-o", str(serde_rlib),
        ])
        assert r2.returncode == 0, f"Failed to build serde shim:\n{r2.stderr}"

        lib_src.write_text(
            "\n".join([
                f'#[path = "{SRC_TAURI / "src" / "accessible_volume.rs"}"]',
                "pub mod accessible_volume;",
                f'#[path = "{SRC_TAURI / "src" / "prosody_yin.rs"}"]',
                "pub mod prosody_yin;",
                f'#[path = "{SRC_TAURI / "src" / "resonance.rs"}"]',
                "pub mod resonance;",
            ]) + "\n",
            encoding="utf-8",
        )

        r3 = run_cmd([
            "rustc", "--edition", "2021", "--test", str(lib_src),
            "--extern", f"serde={serde_rlib}",
            "-L", str(tmp_dir),
            "-o", str(test_bin),
        ])
        assert r3.returncode == 0, f"Failed to compile Rust #[cfg(test)] modules:\n{r3.stderr}"

        r4 = run_cmd([str(test_bin), "--nocapture"])
        print(r4.stdout)
        if r4.stderr:
            print(r4.stderr, file=sys.stderr)
        assert r4.returncode == 0, f"Rust unit test binary exited with {r4.returncode}"
        verify_test_output(r4.stdout)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
