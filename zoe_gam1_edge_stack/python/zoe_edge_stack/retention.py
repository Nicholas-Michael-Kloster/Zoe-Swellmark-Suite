"""Zoe Swellmark GAM-1 Edge Stack: Data retention, pseudonym vault, and de-identified export.

Non-clinical computational research and instrumentation prototype only.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
from typing import Any

from .pbin import (
    PBinDocument,
    decode_pbin,
    parse_p_text,
    read_p_text,
    read_pbin,
    write_p_text,
    write_pbin,
)
from .scorers import CONSTITUTIONAL_FLAGS

FORBIDDEN_PII_KEYS: frozenset[str] = frozenset(
    {
        "mrn",
        "patient_name",
        "full_name",
        "name",
        "dob",
        "birth_date",
        "ssn",
        "email",
        "phone",
        "address",
        "clinician_name",
        "device_serial",
        "baseline_iso",
        "subject_key",
        "source_subject_key",
    }
)

TIMESTAMP_KEYS: frozenset[str] = frozenset(
    {
        "timestamp_iso",
        "timestamp",
        "recorded_at",
        "created_at",
        "session_date",
        "date",
    }
)

CANONICAL_P_COMMENT_PREFIXES: tuple[str, ...] = (
    "# AUTONOMY_P_LOG v1",
    "# p_type=",
    "# rehab_phase=",
    "# patient_id=",
    "# session_id=",
    "# count=",
    "# advisory_only=",
    "# clinical_action_authorized=",
)


def _parse_iso_utc(ts: str) -> datetime:
    cleaned = ts.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    dt = datetime.fromisoformat(cleaned)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


@dataclass(frozen=True)
class RetentionPolicy:
    raw_ttl_days: int = 14
    summary_ttl_days: int = 365

    def __post_init__(self) -> None:
        if self.raw_ttl_days < 7 or self.raw_ttl_days > 30:
            raise ValueError(
                f"raw_ttl_days must be in [7, 30], got {self.raw_ttl_days}"
            )
        if self.summary_ttl_days < 180:
            raise ValueError(
                f"summary_ttl_days must be >= 180, got {self.summary_ttl_days}"
            )


class RetentionEngine:
    """Policy-driven local retention engine with isolated 0600 pseudonym vault."""

    def __init__(
        self,
        storage_dir: str | Path,
        vault_dir: str | Path | None = None,
        policy: RetentionPolicy | None = None,
    ) -> None:
        self.storage_dir = Path(storage_dir)
        self.raw_dir = self.storage_dir / "raw"
        self.summaries_dir = self.storage_dir / "summaries"
        self.index_path = self.storage_dir / "retention_index.json"

        self.vault_dir = (
            Path(vault_dir) if vault_dir is not None else (self.storage_dir / "vault")
        )
        self.vault_path = self.vault_dir / "local_pseudonym_vault.json"
        self.policy = policy if policy is not None else RetentionPolicy()

        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.summaries_dir.mkdir(parents=True, exist_ok=True)
        self.vault_dir.mkdir(parents=True, exist_ok=True)
        os.chmod(self.vault_dir, 0o700)

        if not self.vault_path.exists():
            self._save_vault({})
        else:
            os.chmod(self.vault_path, 0o600)

        if not self.index_path.exists():
            self._save_index({"raw": {}, "summaries": {}})

    def _load_vault(self) -> dict[str, dict[str, str]]:
        if not self.vault_path.exists():
            return {}
        return json.loads(self.vault_path.read_text(encoding="utf-8"))

    def _save_vault(self, vault: dict[str, dict[str, str]]) -> None:
        tmp_path = self.vault_dir / ".local_pseudonym_vault.json.tmp"
        fd = os.open(tmp_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(vault, fh, indent=2, sort_keys=True)
                fh.write("\n")
        except Exception:
            if tmp_path.exists():
                tmp_path.unlink()
            raise
        os.replace(tmp_path, self.vault_path)
        os.chmod(self.vault_path, 0o600)

    def _load_index(self) -> dict[str, dict[str, dict[str, Any]]]:
        if not self.index_path.exists():
            return {"raw": {}, "summaries": {}}
        return json.loads(self.index_path.read_text(encoding="utf-8"))

    def _save_index(self, index: dict[str, dict[str, dict[str, Any]]]) -> None:
        self.index_path.write_text(
            json.dumps(index, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

    def get_or_create_subject(
        self, subject_key: str, baseline_iso: str | None = None
    ) -> dict[str, str]:
        if not subject_key or not isinstance(subject_key, str):
            raise ValueError("subject_key must be a non-empty string")

        vault = self._load_vault()
        if subject_key in vault:
            return dict(vault[subject_key])

        used = {entry["pseudonym"] for entry in vault.values()}
        while True:
            candidate = f"SUBJ_{secrets.token_hex(4).upper()}"
            if candidate not in used:
                break

        if baseline_iso is not None:
            base_date = _parse_iso_utc(baseline_iso).date().isoformat()
        else:
            base_date = datetime.now(timezone.utc).date().isoformat()

        entry = {"pseudonym": candidate, "baseline_iso": base_date}
        vault[subject_key] = entry
        self._save_vault(vault)
        return dict(entry)

    def get_pseudonym(self, subject_key: str) -> str | None:
        vault = self._load_vault()
        entry = vault.get(subject_key)
        return entry["pseudonym"] if entry is not None else None

    def register_raw_telemetry(
        self,
        record_id: str,
        subject_key: str,
        timestamp_iso: str,
        payload: dict[str, Any],
        keep: bool = False,
    ) -> dict[str, Any]:
        if not record_id or "/" in record_id or ".." in record_id:
            raise ValueError(f"invalid record_id: {record_id!r}")
        _parse_iso_utc(timestamp_iso)
        self.get_or_create_subject(subject_key, baseline_iso=timestamp_iso)

        raw_path = self.raw_dir / f"{record_id}.json"
        raw_path.write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

        record = {
            "record_id": record_id,
            "subject_key": subject_key,
            "timestamp_iso": timestamp_iso,
            "file_path": str(raw_path),
            "keep": bool(keep),
        }
        index = self._load_index()
        index["raw"][record_id] = record
        self._save_index(index)
        return dict(record)

    def register_summary(
        self,
        record_id: str,
        subject_key: str,
        timestamp_iso: str,
        file_path: str | Path,
    ) -> dict[str, Any]:
        if not record_id or "/" in record_id or ".." in record_id:
            raise ValueError(f"invalid record_id: {record_id!r}")
        _parse_iso_utc(timestamp_iso)
        src = Path(file_path)
        if not src.is_file():
            raise FileNotFoundError(f"summary file does not exist: {src}")

        self.get_or_create_subject(subject_key, baseline_iso=timestamp_iso)

        ext = src.suffix.lower()
        if ext not in (".p", ".pbin", ".json"):
            raise ValueError(f"unsupported summary file extension: {ext!r}")

        dest = self.summaries_dir / f"{record_id}{ext}"
        if src.resolve() != dest.resolve():
            shutil.copy2(src, dest)

        record = {
            "record_id": record_id,
            "subject_key": subject_key,
            "timestamp_iso": timestamp_iso,
            "file_path": str(dest),
            "extension": ext,
        }
        index = self._load_index()
        index["summaries"][record_id] = record
        self._save_index(index)
        return dict(record)

    def list_raw_records(self) -> list[dict[str, Any]]:
        index = self._load_index()
        return [dict(v) for v in index["raw"].values()]

    def list_summaries(self) -> list[dict[str, Any]]:
        index = self._load_index()
        return [dict(v) for v in index["summaries"].values()]

    def purge_expired(self, now_iso: str) -> dict[str, Any]:
        now_dt = _parse_iso_utc(now_iso)
        index = self._load_index()

        purged_raw: list[str] = []
        retained_raw: list[str] = []
        for rec_id, rec in list(index["raw"].items()):
            rec_dt = _parse_iso_utc(rec["timestamp_iso"])
            age_days = (now_dt - rec_dt).total_seconds() / 86400.0
            if age_days > float(self.policy.raw_ttl_days) and not rec.get("keep", False):
                fpath = Path(rec["file_path"])
                if fpath.exists():
                    fpath.unlink()
                del index["raw"][rec_id]
                purged_raw.append(rec_id)
            else:
                retained_raw.append(rec_id)

        purged_summaries: list[str] = []
        retained_summaries: list[str] = []
        for rec_id, rec in list(index["summaries"].items()):
            rec_dt = _parse_iso_utc(rec["timestamp_iso"])
            age_days = (now_dt - rec_dt).total_seconds() / 86400.0
            if age_days > float(self.policy.summary_ttl_days):
                fpath = Path(rec["file_path"])
                if fpath.exists():
                    fpath.unlink()
                del index["summaries"][rec_id]
                purged_summaries.append(rec_id)
            else:
                retained_summaries.append(rec_id)

        self._save_index(index)
        return {
            "purged_raw": sorted(purged_raw),
            "retained_raw": sorted(retained_raw),
            "purged_summaries": sorted(purged_summaries),
            "retained_summaries": sorted(retained_summaries),
            **CONSTITUTIONAL_FLAGS,
        }

    def _sanitize_json_obj(
        self,
        obj: Any,
        pseudonym: str,
        baseline_date: datetime,
        default_offset_days: int,
    ) -> Any:
        if isinstance(obj, dict):
            cleaned: dict[str, Any] = {}
            saw_offset = False
            for k, v in obj.items():
                k_low = str(k).lower()
                if k_low in FORBIDDEN_PII_KEYS:
                    continue
                if k_low in ("patient_id", "subject_id"):
                    cleaned[k] = pseudonym
                    continue
                if k_low in TIMESTAMP_KEYS:
                    if isinstance(v, str):
                        try:
                            ts_dt = _parse_iso_utc(v)
                            cleaned["offset_days"] = (
                                ts_dt.date() - baseline_date.date()
                            ).days
                        except ValueError:
                            cleaned["offset_days"] = default_offset_days
                    else:
                        cleaned["offset_days"] = default_offset_days
                    saw_offset = True
                    continue
                if k_low == "offset_days":
                    saw_offset = True
                cleaned[k] = self._sanitize_json_obj(
                    v, pseudonym, baseline_date, default_offset_days
                )
            if "offset_days" in obj and not saw_offset:
                cleaned["offset_days"] = default_offset_days
            return cleaned
        if isinstance(obj, list):
            return [
                self._sanitize_json_obj(
                    item, pseudonym, baseline_date, default_offset_days
                )
                for item in obj
            ]
        return obj

    def export_research_bundle(
        self,
        export_dir: str | Path,
        include_raw: bool = False,
    ) -> Path:
        bundle_dir = Path(export_dir)
        bundle_dir.mkdir(parents=True, exist_ok=True)
        summaries_out = bundle_dir / "summaries"
        summaries_out.mkdir(parents=True, exist_ok=True)

        vault = self._load_vault()
        index = self._load_index()

        manifest_files: list[dict[str, Any]] = []
        exported_subjects: set[str] = set()

        for rec_id in sorted(index["summaries"].keys()):
            rec = index["summaries"][rec_id]
            subj_key = rec["subject_key"]
            if subj_key not in vault:
                raise KeyError(f"subject missing from local vault: {subj_key!r}")
            vault_entry = vault[subj_key]
            pseudonym = vault_entry["pseudonym"]
            baseline_dt = _parse_iso_utc(vault_entry["baseline_iso"])
            rec_dt = _parse_iso_utc(rec["timestamp_iso"])
            offset_days = (rec_dt.date() - baseline_dt.date()).days

            src_path = Path(rec["file_path"])
            ext = src_path.suffix.lower()
            out_rel = f"summaries/{rec_id}{ext}"
            out_path = bundle_dir / out_rel

            if ext == ".pbin":
                doc = read_pbin(src_path)
                sanitized_doc = PBinDocument(
                    p_type=doc.p_type,
                    rehab_phase=doc.rehab_phase,
                    patient_id=pseudonym,
                    session_id=doc.session_id,
                    p_values=doc.p_values,
                )
                write_pbin(out_path, sanitized_doc)
            elif ext == ".p":
                doc = read_p_text(src_path)
                sanitized_doc = PBinDocument(
                    p_type=doc.p_type,
                    rehab_phase=doc.rehab_phase,
                    patient_id=pseudonym,
                    session_id=doc.session_id,
                    p_values=doc.p_values,
                )
                write_p_text(out_path, sanitized_doc)
            elif ext == ".json":
                raw_obj = json.loads(src_path.read_text(encoding="utf-8"))
                sanitized_obj = self._sanitize_json_obj(
                    raw_obj, pseudonym, baseline_dt, offset_days
                )
                if isinstance(sanitized_obj, dict):
                    sanitized_obj.setdefault("patient_id", pseudonym)
                    sanitized_obj["offset_days"] = offset_days
                    sanitized_obj.update(CONSTITUTIONAL_FLAGS)
                out_path.write_text(
                    json.dumps(sanitized_obj, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8",
                )
            else:
                raise ValueError(f"unsupported summary extension: {ext!r}")

            exported_subjects.add(pseudonym)
            manifest_files.append(
                {
                    "record_id": rec_id,
                    "path": out_rel,
                    "format": ext.lstrip("."),
                    "patient_id": pseudonym,
                    "offset_days": offset_days,
                    "sha256": _sha256_file(out_path),
                }
            )

        if include_raw and index["raw"]:
            raw_out = bundle_dir / "raw"
            raw_out.mkdir(parents=True, exist_ok=True)
            for rec_id in sorted(index["raw"].keys()):
                rec = index["raw"][rec_id]
                subj_key = rec["subject_key"]
                vault_entry = vault[subj_key]
                pseudonym = vault_entry["pseudonym"]
                baseline_dt = _parse_iso_utc(vault_entry["baseline_iso"])
                rec_dt = _parse_iso_utc(rec["timestamp_iso"])
                offset_days = (rec_dt.date() - baseline_dt.date()).days

                raw_obj = json.loads(Path(rec["file_path"]).read_text(encoding="utf-8"))
                sanitized_obj = self._sanitize_json_obj(
                    raw_obj, pseudonym, baseline_dt, offset_days
                )
                if isinstance(sanitized_obj, dict):
                    sanitized_obj.setdefault("patient_id", pseudonym)
                    sanitized_obj["offset_days"] = offset_days
                    sanitized_obj.update(CONSTITUTIONAL_FLAGS)

                out_rel = f"raw/{rec_id}.json"
                out_path = bundle_dir / out_rel
                out_path.write_text(
                    json.dumps(sanitized_obj, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8",
                )
                exported_subjects.add(pseudonym)
                manifest_files.append(
                    {
                        "record_id": rec_id,
                        "path": out_rel,
                        "format": "json",
                        "patient_id": pseudonym,
                        "offset_days": offset_days,
                        "sha256": _sha256_file(out_path),
                    }
                )

        manifest = {
            "schema_version": "1.0",
            "brand": "Zoe Swellmark",
            "deidentified": True,
            "subjects": sorted(exported_subjects),
            "record_count": len(manifest_files),
            "files": manifest_files,
            **CONSTITUTIONAL_FLAGS,
        }
        manifest_path = bundle_dir / "manifest.json"
        manifest_path.write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

        checksum_lines: list[str] = []
        all_files = sorted(
            p
            for p in bundle_dir.rglob("*")
            if p.is_file() and p.name != "SHA256SUMS.export"
        )
        for p in all_files:
            rel = p.relative_to(bundle_dir).as_posix()
            checksum_lines.append(f"{_sha256_file(p)}  {rel}")

        sums_path = bundle_dir / "SHA256SUMS.export"
        sums_path.write_text(
            ("\n".join(sorted(checksum_lines)) + "\n") if checksum_lines else "",
            encoding="utf-8",
        )
        return bundle_dir


def _scan_json_for_pii(obj: Any, path_prefix: str, errors: list[str]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            k_low = str(k).lower()
            if k_low in FORBIDDEN_PII_KEYS or k_low in TIMESTAMP_KEYS:
                errors.append(f"{path_prefix}: forbidden key '{k}' present")
            if k_low in ("patient_id", "subject_id") and isinstance(v, str) and v:
                if not v.startswith("SUBJ_"):
                    errors.append(
                        f"{path_prefix}: non-pseudonymized {k}={v!r}"
                    )
            _scan_json_for_pii(v, path_prefix, errors)
    elif isinstance(obj, list):
        for item in obj:
            _scan_json_for_pii(item, path_prefix, errors)


def verify_export_bundle(bundle_dir: str | Path) -> dict[str, Any]:
    bundle_path = Path(bundle_dir)
    errors: list[str] = []

    if not bundle_path.is_dir():
        return {
            "valid": False,
            "verified_files": 0,
            "errors": [f"bundle directory not found: {bundle_path}"],
            **CONSTITUTIONAL_FLAGS,
        }

    for p in bundle_path.rglob("*"):
        if p.name == "local_pseudonym_vault.json":
            errors.append(f"vault file leaked into export bundle: {p}")

    manifest_path = bundle_path / "manifest.json"
    sums_path = bundle_path / "SHA256SUMS.export"

    if not manifest_path.is_file():
        errors.append("missing manifest.json")
    else:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"invalid manifest.json: {exc}")
            manifest = {}
        if manifest.get("deidentified") is not True:
            errors.append("manifest.json missing deidentified=True")
        if manifest.get("advisory_only") is not True:
            errors.append("manifest.json missing advisory_only=True")
        if manifest.get("clinical_action_authorized") is not False:
            errors.append("manifest.json missing clinical_action_authorized=False")
        _scan_json_for_pii(manifest, "manifest.json", errors)

    listed_files: set[str] = set()
    verified_files = 0
    if not sums_path.is_file():
        errors.append("missing SHA256SUMS.export")
    else:
        for lineno, line in enumerate(
            sums_path.read_text(encoding="utf-8").splitlines(), start=1
        ):
            if not line.strip():
                continue
            if "  " not in line:
                errors.append(f"SHA256SUMS.export line {lineno}: malformed entry")
                continue
            expected_hash, relpath = line.split("  ", 1)
            target = (bundle_path / relpath).resolve()
            try:
                target.relative_to(bundle_path.resolve())
            except ValueError:
                errors.append(f"SHA256SUMS.export path traversal: {relpath}")
                continue
            if not target.is_file():
                errors.append(f"SHA256SUMS.export missing file: {relpath}")
                continue
            actual_hash = _sha256_file(target)
            if actual_hash != expected_hash:
                errors.append(
                    f"SHA-256 mismatch for {relpath}: expected {expected_hash}, got {actual_hash}"
                )
            else:
                verified_files += 1
            listed_files.add(relpath)

    actual_files = {
        p.relative_to(bundle_path).as_posix()
        for p in bundle_path.rglob("*")
        if p.is_file() and p.name != "SHA256SUMS.export"
    }
    unlisted = sorted(actual_files - listed_files)
    for rel in unlisted:
        errors.append(f"unhashed file in bundle: {rel}")

    for rel in sorted(actual_files):
        fpath = bundle_path / rel
        ext = fpath.suffix.lower()
        if ext == ".json" and rel != "manifest.json":
            try:
                obj = json.loads(fpath.read_text(encoding="utf-8"))
                _scan_json_for_pii(obj, rel, errors)
            except Exception as exc:
                errors.append(f"{rel}: invalid JSON ({exc})")
        elif ext == ".p":
            try:
                text = fpath.read_text(encoding="utf-8")
                doc = parse_p_text(text)
                if doc.patient_id and not doc.patient_id.startswith("SUBJ_"):
                    errors.append(f"{rel}: non-pseudonymized patient_id={doc.patient_id!r}")
                for line in text.splitlines():
                    s = line.strip()
                    if s.startswith("#") and not any(
                        s.startswith(prefix) for prefix in CANONICAL_P_COMMENT_PREFIXES
                    ):
                        errors.append(f"{rel}: non-canonical comment line {s!r}")
            except Exception as exc:
                errors.append(f"{rel}: invalid .P file ({exc})")
        elif ext == ".pbin":
            try:
                doc = decode_pbin(fpath.read_bytes())
                if doc.patient_id and not doc.patient_id.startswith("SUBJ_"):
                    errors.append(f"{rel}: non-pseudonymized patient_id={doc.patient_id!r}")
            except Exception as exc:
                errors.append(f"{rel}: invalid .PBIN file ({exc})")

    return {
        "valid": len(errors) == 0,
        "verified_files": verified_files,
        "errors": errors,
        **CONSTITUTIONAL_FLAGS,
    }
