from __future__ import annotations

import inspect
import json
import os
import re
import shutil
import stat
import struct
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
PYTHON_DIR = ROOT / "python"
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))


def _import_retention():
    import zoe_edge_stack.retention as retention_mod
    return retention_mod


def _find_engine_class(retention_mod: Any):
    required = {"register_raw_telemetry", "register_summary", "purge_expired", "export_research_bundle"}
    for _, cls in inspect.getmembers(retention_mod, inspect.isclass):
        if required.issubset(set(dir(cls))):
            return cls
    raise AssertionError("Could not find retention engine class with required methods in zoe_edge_stack.retention")


def _instantiate_engine(cls: Any, vault_dir: Path, policy: Any):
    sig = inspect.signature(cls.__init__)
    params = [p for name, p in sig.parameters.items() if name != "self"]
    kwargs = {}
    pos_args = []
    for p in params:
        if p.name in ("policy", "retention_policy"):
            kwargs[p.name] = policy
        elif p.name in ("vault_dir", "storage_dir", "root_dir", "base_dir", "state_dir", "data_dir", "dir_path", "path"):
            kwargs[p.name] = vault_dir
        elif p.default is inspect.Parameter.empty:
            if not pos_args:
                pos_args.append(vault_dir)
            else:
                pos_args.append(policy)
    return cls(*pos_args, **kwargs)


def _find_verifier(retention_mod: Any, engine: Any):
    fn = getattr(retention_mod, "verify_export_bundle", None)
    if callable(fn):
        return fn
    fn = getattr(engine, "verify_export_bundle", None)
    if callable(fn):
        return fn
    raise AssertionError("Missing verify_export_bundle in zoe_edge_stack.retention")


def _export_bundle(engine: Any, bundle_dir: Path) -> Any:
    sig = inspect.signature(engine.export_research_bundle)
    params = [p for name, p in sig.parameters.items() if name != "self"]
    for p in params:
        if p.name in ("bundle_dir", "output_dir", "out_dir", "dest_dir", "target_dir", "export_dir", "path"):
            return engine.export_research_bundle(**{p.name: bundle_dir})
    return engine.export_research_bundle(bundle_dir)


def _assert_verify_fails(verifier: Any, bundle_dir: Path) -> None:
    try:
        res = verifier(bundle_dir)
    except Exception:
        return
    if isinstance(res, bool):
        assert res is False, "verify_export_bundle should fail on tampered/leaking bundle"
    elif isinstance(res, dict) and "ok" in res:
        assert not res["ok"], "verify_export_bundle reported ok=True on tampered/leaking bundle"
    elif isinstance(res, dict) and "valid" in res:
        assert not res["valid"], "verify_export_bundle reported valid=True on tampered/leaking bundle"
    else:
        raise AssertionError(f"Expected verify_export_bundle to reject tampered bundle, got {res!r}")


def _assert_verify_passes(verifier: Any, bundle_dir: Path) -> None:
    res = verifier(bundle_dir)
    if isinstance(res, bool):
        assert res is True
    elif isinstance(res, dict):
        if "ok" in res:
            assert res["ok"] is True, res
        if "valid" in res:
            assert res["valid"] is True, res


def test_retention_policy_validation() -> None:
    ret = _import_retention()
    RetentionPolicy = ret.RetentionPolicy

    default_pol = RetentionPolicy()
    assert 7 <= default_pol.raw_ttl_days <= 30
    assert default_pol.summary_ttl_days >= 180

    p_min = RetentionPolicy(raw_ttl_days=7, summary_ttl_days=180)
    assert p_min.raw_ttl_days == 7
    p_max = RetentionPolicy(raw_ttl_days=30, summary_ttl_days=730)
    assert p_max.raw_ttl_days == 30

    for bad_raw in (0, 6, 31, -5):
        with pytest.raises((ValueError, AssertionError)):
            RetentionPolicy(raw_ttl_days=bad_raw, summary_ttl_days=365)
    for bad_sum in (0, 30, 179):
        with pytest.raises((ValueError, AssertionError)):
            RetentionPolicy(raw_ttl_days=14, summary_ttl_days=bad_sum)


def test_rolling_purge_and_vault_permissions(tmp_path: Path) -> None:
    ret = _import_retention()
    cls = _find_engine_class(ret)
    vault_dir = tmp_path / "vault"
    policy = ret.RetentionPolicy(raw_ttl_days=14, summary_ttl_days=180)
    engine = _instantiate_engine(cls, vault_dir, policy)

    # Raw telemetry: old drop, old keep=True, fresh keep=False
    engine.register_raw_telemetry(
        "raw_old_drop", "PATIENT_LOCAL_ALPHA", "2026-01-01T10:00:00Z",
        {"marker": "MARKER_RAW_OLD_DROP", "mrn": "MRN-0001"}, keep=False,
    )
    engine.register_raw_telemetry(
        "raw_old_keep", "PATIENT_LOCAL_ALPHA", "2026-01-01T10:05:00Z",
        {"marker": "MARKER_RAW_OLD_KEEP", "mrn": "MRN-0001"}, keep=True,
    )
    engine.register_raw_telemetry(
        "raw_fresh", "PATIENT_LOCAL_ALPHA", "2026-01-20T10:00:00Z",
        {"marker": "MARKER_RAW_FRESH"}, keep=False,
    )

    # Summaries: one > 180d (pruned), one <= 180d (retained)
    src_dir = tmp_path / "inputs"
    src_dir.mkdir()
    old_sum = src_dir / "sum_old.p"
    old_sum.write_text("# AUTONOMY_P_LOG v1\n# p_type=arm_reach\n# rehab_phase=early\n0.75000000\n", encoding="utf-8")
    keep_sum = src_dir / "sum_keep.p"
    keep_sum.write_text("# AUTONOMY_P_LOG v1\n# p_type=arm_reach\n# rehab_phase=early\n0.82000000\n", encoding="utf-8")

    engine.register_summary("sum_old", "PATIENT_LOCAL_ALPHA", "2025-06-01T12:00:00Z", old_sum)
    engine.register_summary("sum_keep", "PATIENT_LOCAL_ALPHA", "2026-01-10T12:00:00Z", keep_sum)

    # Purge at 2026-01-25: raw age for 2026-01-01 is 24d (>14d); fresh is 5d (<=14d);
    # sum_old age is ~238d (>180d); sum_keep age is 15d (<=180d)
    engine.purge_expired("2026-01-25T12:00:00Z")

    # Verify vault permissions (0600) and pseudonym mapping
    vault_file = vault_dir / "local_pseudonym_vault.json"
    assert vault_file.exists(), f"Missing {vault_file}"
    mode = stat.S_IMODE(vault_file.stat().st_mode)
    assert mode == 0o600, f"Expected 0600 permissions on {vault_file}, got {oct(mode)}"
    vault_data = json.dumps(json.loads(vault_file.read_text(encoding="utf-8")))
    assert "PATIENT_LOCAL_ALPHA" in vault_data
    assert re.search(r"SUBJ_[0-9A-Fa-f]{8}", vault_data), f"Expected SUBJ_<8hex> pseudonym in {vault_data}"

    # Inspect stored files in vault_dir to verify purged markers are gone and kept markers remain
    vault_blob = "\n".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for p in vault_dir.rglob("*")
        if p.is_file() and p.name != "local_pseudonym_vault.json"
    )
    assert "MARKER_RAW_OLD_DROP" not in vault_blob
    assert "MARKER_RAW_OLD_KEEP" in vault_blob
    assert "MARKER_RAW_FRESH" in vault_blob

    # Export after purge: sum_old must NOT appear, sum_keep MUST appear
    bundle_dir = tmp_path / "bundle_after_purge"
    _export_bundle(engine, bundle_dir)
    bundle_text = "\n".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for p in bundle_dir.rglob("*")
        if p.is_file()
    )
    assert "0.82000000" in bundle_text
    assert "0.75000000" not in bundle_text


def test_deidentified_export_and_verify_bundle(tmp_path: Path) -> None:
    ret = _import_retention()
    cls = _find_engine_class(ret)
    vault_dir = tmp_path / "vault2"
    policy = ret.RetentionPolicy(raw_ttl_days=14, summary_ttl_days=365)
    engine = _instantiate_engine(cls, vault_dir, policy)
    verifier = _find_verifier(ret, engine)

    raw_subject = "RAW_SUBJ_998877"
    src_dir = tmp_path / "src_summaries"
    src_dir.mkdir()

    # .P file with PII/custom comments that MUST be sanitized on export
    p_in = src_dir / "subj_session.p"
    p_in.write_text(
        "# AUTONOMY_P_LOG v1\n"
        "# p_type=wc_drive\n"
        "# rehab_phase=middle\n"
        f"# patient_id={raw_subject}\n"
        "# session_id=S05\n"
        "# operator_note=Alice Example MRN-99887766\n"
        "# count=3\n"
        "0.71000000\n"
        "0.83000000\n"
        "0.90000000\n",
        encoding="utf-8",
    )

    # .PBIN file with raw subject ID that MUST be rewritten to pseudonym
    pbin_in = src_dir / "subj_session.pbin"
    pid_bytes = raw_subject.encode("ascii")
    sid_bytes = b"S05"
    pbin_hdr = struct.pack("<4sBBBBI B B", b"APBF", 1, 3, 2, 0, 2, len(pid_bytes), len(sid_bytes))
    pbin_in.write_bytes(pbin_hdr + pid_bytes + sid_bytes + struct.pack("<2f", 0.72, 0.88))

    # JSON summary file with rich PII fields that MUST be stripped
    json_in = src_dir / "subj_meta.json"
    json_in.write_text(
        json.dumps(
            {
                "patient_id": raw_subject,
                "mrn": "MRN-99887766",
                "patient_name": "Alice Example",
                "full_name": "Alice Example",
                "dob": "1970-05-12",
                "birth_date": "1970-05-12",
                "ssn": "000-00-0000",
                "email": "alice@example.org",
                "phone": "555-0199",
                "address": "123 Example Lane",
                "clinician_name": "Clinician Example",
                "device_serial": "DEV-SERIAL-77",
                "baseline_iso": "2026-02-01",
                "timestamp_iso": "2026-02-15T09:30:00Z",
                "k_phi": 0.78,
                "a70": 0.67,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    engine.register_summary("s_p", raw_subject, "2026-02-01T09:00:00Z", p_in)
    engine.register_summary("s_pbin", raw_subject, "2026-02-08T09:00:00Z", pbin_in)
    engine.register_summary("s_json", raw_subject, "2026-02-15T09:00:00Z", json_in)

    bundle_dir = tmp_path / "export_bundle"
    _export_bundle(engine, bundle_dir)

    # Vault must never be copied into bundle
    assert not list(bundle_dir.rglob("local_pseudonym_vault.json"))

    # Manifest checks
    manifest_path = bundle_dir / "manifest.json"
    assert manifest_path.exists(), "Missing manifest.json in exported bundle"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest.get("advisory_only") is True
    assert manifest.get("clinical_action_authorized") is False
    assert manifest.get("deidentified") is True

    # SHA256SUMS.export checks
    sums_path = bundle_dir / "SHA256SUMS.export"
    assert sums_path.exists(), "Missing SHA256SUMS.export in exported bundle"
    proc = subprocess.run(
        ["/usr/bin/sha256sum", "-c", "SHA256SUMS.export"],
        cwd=str(bundle_dir),
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert proc.returncode == 0, f"SHA256SUMS.export verification failed:\n{proc.stdout}\n{proc.stderr}"

    # Verify zero PII leakage across ALL exported files (text + binary)
    forbidden_strings = [
        raw_subject,
        "MRN-99887766",
        "Alice Example",
        "1970-05-12",
        "000-00-0000",
        "alice@example.org",
        "555-0199",
        "123 Example Lane",
        "Clinician Example",
        "DEV-SERIAL-77",
        "baseline_iso",
        "2026-02-01",
    ]
    exported_files = [p for p in bundle_dir.rglob("*") if p.is_file()]
    for ep in exported_files:
        raw_bytes = ep.read_bytes()
        for fstr in forbidden_strings:
            assert fstr.encode("utf-8") not in raw_bytes, f"PII leak {fstr!r} found in {ep}"

    # Check sanitized .P comments & .PBIN pseudonym header
    exported_p = list(bundle_dir.rglob("*.p"))
    assert exported_p, "Expected exported .p file"
    allowed_p_prefixes = (
        "# AUTONOMY_P_LOG v1",
        "# p_type=",
        "# rehab_phase=",
        "# patient_id=SUBJ_",
        "# session_id=",
        "# count=",
        "# advisory_only=true",
        "# clinical_action_authorized=false",
    )
    for pf in exported_p:
        for ln in pf.read_text(encoding="utf-8").splitlines():
            if ln.strip().startswith("#"):
                assert any(ln.strip().startswith(pref) for pref in allowed_p_prefixes), (
                    f"Non-canonical comment leaked into exported .P file {pf}: {ln!r}"
                )

    exported_pbin = list(bundle_dir.rglob("*.pbin"))
    assert exported_pbin, "Expected exported .pbin file"
    for bf in exported_pbin:
        b = bf.read_bytes()
        assert b[:4] == b"APBF"
        pid_len = b[12]
        pid_val = b[14 : 14 + pid_len].decode("ascii")
        assert pid_val.startswith("SUBJ_") and raw_subject not in pid_val

    # Check offset_days exists in exported records/manifest
    all_json_text = "\n".join(p.read_text(encoding="utf-8") for p in bundle_dir.rglob("*.json"))
    assert "offset_days" in all_json_text

    # verify_export_bundle must pass on clean bundle
    _assert_verify_passes(verifier, bundle_dir)

    # Tamper detection 1: modify manifest.json without updating SHA256SUMS.export
    tamper_dir = tmp_path / "tampered_sha"
    shutil.copytree(bundle_dir, tamper_dir)
    (tamper_dir / "manifest.json").write_text(json.dumps({"tampered": True}), encoding="utf-8")
    _assert_verify_fails(verifier, tamper_dir)

    # Tamper detection 2: inject PII / mrn leak and recompute SHA256SUMS.export -> verifier must STILL catch PII!
    pii_dir = tmp_path / "tampered_pii"
    shutil.copytree(bundle_dir, pii_dir)
    leak_file = pii_dir / "leak.json"
    leak_file.write_text(json.dumps({"mrn": "MRN-LEAK-123"}), encoding="utf-8")
    # Also append to SHA256SUMS.export to test semantic PII scanner independent of hash check
    sha_out = subprocess.check_output(["/usr/bin/sha256sum", "leak.json"], cwd=str(pii_dir), text=True)
    with open(pii_dir / "SHA256SUMS.export", "a", encoding="utf-8") as f:
        f.write(sha_out)
    _assert_verify_fails(verifier, pii_dir)
