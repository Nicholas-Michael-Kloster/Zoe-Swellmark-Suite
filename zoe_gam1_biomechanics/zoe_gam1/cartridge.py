"""Offline-first 3-layer Autonomy JSON Schema and Removable Autonomy Cartridge.

Computational biomechanics and assistive-robotics research instrumentation only
(not a cleared medical device, clinical diagnosis, or patient treatment recommendation).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import tempfile
from typing import Any, Mapping, Optional, Sequence

from zoe_gam1.accessible_volume import (
    DEFAULT_TAU_GRID,
    clamp01,
    compute_k_phi,
    ensure_finite,
    exact_staircase_integral,
    normalized_accessible_volume,
    survival_curve_points,
)
from zoe_gam1.cohort import CANONICAL_DEVICES, CANONICAL_LENSES, compute_body_wide_vector
from zoe_gam1.constitution import CONSTITUTIONAL_FRAMING, assert_constitutional_invariants


SCHEMA_VERSION = "1.0.0"
VALID_EVENT_GROUPS: tuple[str, ...] = ("knee", "ankle", "hip", "arm", "walk_carry_place")
CPM_PTYPE_BY_GROUP: dict[str, str] = {
    "knee": "KNEE_GAIT",
    "ankle": "ANKLE_GAIT",
    "hip": "HIP_GAIT",
    "arm": "ARM_REACH",
    "walk_carry_place": "WALK_CARRY_PLACE",
}
_IDENTIFIER_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_SHA256_LINE_RE = re.compile(r"^([0-9a-f]{64})  (.+)$")


@dataclass(frozen=True)
class CartridgeVerificationResult:
    """Verification outcome for one offline Autonomy Cartridge session directory."""

    verified: bool
    session_dir: Path
    subject_id: str
    session_id: str
    checked_files: int
    errors: tuple[str, ...] = ()


@dataclass(frozen=True)
class ImportedCartridgeSession:
    """Verified offline session loaded from an Autonomy Cartridge directory."""

    session_dir: Path
    summary: dict[str, Any]
    events: list[dict[str, Any]]
    subject_profile: Optional[dict[str, Any]]
    verification: CartridgeVerificationResult


def _validate_identifier(value: str, name: str) -> str:
    if not isinstance(value, str) or not _IDENTIFIER_RE.fullmatch(value):
        raise ValueError(
            f"Invalid {name} {value!r}; must match ^[A-Za-z0-9_-]+$"
        )
    return value


def _resolve_autonomy_data_dir(cartridge_root: Path) -> Path:
    root = Path(cartridge_root)
    if root.name == "autonomy_data":
        return root
    return root / "autonomy_data"


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    """Atomically write binary bytes via sibling temp file + flush + os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=str(path.parent),
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise


def _atomic_write_text(path: Path, content: str) -> None:
    """Atomically write UTF-8 text via sibling temp file + flush + os.replace."""
    _atomic_write_bytes(path, content.encode("utf-8"))


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _linear_quantile(sorted_vals: Sequence[float], q: float) -> float:
    n = len(sorted_vals)
    if n == 0:
        return 0.0
    if n == 1:
        return float(sorted_vals[0])
    pos = q * (n - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return float(sorted_vals[lo])
    frac = pos - lo
    return float(sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac)


def _aggregate_event_scores(events: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    scores = [clamp01(float(ev["p_score"])) for ev in events]
    n = len(scores)
    ordered = sorted(scores)
    safety_violations = 0
    torque_sats = 0
    for ev in events:
        flags = ev.get("safety_flags", {})
        if (
            bool(flags.get("joint_safety_violation", False))
            or bool(flags.get("stability_intervention", False))
            or bool(flags.get("major_instability", False))
        ):
            safety_violations += 1
        if bool(flags.get("torque_saturated", False)):
            torque_sats += 1

    mean_p = (sum(scores) / float(n)) if n else 0.0
    step_curve = [
        {"tau": round(float(tau), 2), "a_tilde": round(float(a_tilde), 6)}
        for tau, a_tilde in survival_curve_points(scores, DEFAULT_TAU_GRID)
    ]
    return {
        "n_events": n,
        "mean_p": mean_p,
        "median_p": _linear_quantile(ordered, 0.50),
        "p25": _linear_quantile(ordered, 0.25),
        "p75": _linear_quantile(ordered, 0.75),
        "min_p": ordered[0] if n else 0.0,
        "max_p": ordered[-1] if n else 0.0,
        "a_tilde_050": normalized_accessible_volume(scores, 0.50),
        "a_tilde_070": normalized_accessible_volume(scores, 0.70),
        "a_tilde_085": normalized_accessible_volume(scores, 0.85),
        "k_phi": {
            lens: compute_k_phi(scores, lens)
            for lens in CANONICAL_LENSES
        },
        "layer_cake_integral_check": exact_staircase_integral(scores),
        "safety_violation_count": safety_violations,
        "torque_saturated_count": torque_sats,
        "scores": scores,
        "step_curve": step_curve,
    }


def build_autonomy_event(
    *,
    event_id: str,
    subject_id: str,
    session_id: str,
    controller_version: str,
    week_of_rehab: int,
    event_group: str,
    device_id: str,
    t_start_ms: int,
    t_end_ms: int,
    p_score: float,
    safety_gate: float,
    safety_flags: Mapping[str, bool] | None = None,
    components: Mapping[str, float] | None = None,
    metrics: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build and validate a Layer 1 `autonomy_event` JSON document."""
    _validate_identifier(event_id, "event_id")
    _validate_identifier(subject_id, "subject_id")
    _validate_identifier(session_id, "session_id")
    if event_group not in VALID_EVENT_GROUPS:
        raise ValueError(
            f"Invalid event_group {event_group!r}; expected one of {VALID_EVENT_GROUPS}"
        )

    flags_in = safety_flags or {}
    normalized_flags = {
        "joint_safety_violation": bool(flags_in.get("joint_safety_violation", False)),
        "stability_intervention": bool(flags_in.get("stability_intervention", False)),
        "torque_saturated": bool(flags_in.get("torque_saturated", False)),
        "major_instability": bool(flags_in.get("major_instability", False)),
    }

    doc = {
        "schema_type": "autonomy_event",
        "schema_version": SCHEMA_VERSION,
        "constitutional": CONSTITUTIONAL_FRAMING.to_dict(),
        "event_id": event_id,
        "subject_id": subject_id,
        "session_id": session_id,
        "controller_version": str(controller_version),
        "week_of_rehab": int(week_of_rehab),
        "event_group": event_group,
        "device_id": str(device_id),
        "t_start_ms": int(t_start_ms),
        "t_end_ms": int(t_end_ms),
        "p_score": clamp01(ensure_finite(float(p_score), name="p_score")),
        "safety_gate": clamp01(ensure_finite(float(safety_gate), name="safety_gate")),
        "safety_flags": normalized_flags,
        "components": {str(k): float(v) for k, v in (components or {}).items()},
        "metrics": dict(metrics or {}),
    }
    assert_constitutional_invariants(doc)
    return doc


def _normalize_event_record(
    raw_event: Mapping[str, Any],
    *,
    subject_id: str,
    session_id: str,
    controller_version: str,
    week_of_rehab: int,
) -> dict[str, Any]:
    if "constitutional" in raw_event:
        assert_constitutional_invariants(raw_event)
    return build_autonomy_event(
        event_id=str(raw_event["event_id"]),
        subject_id=str(raw_event.get("subject_id", subject_id)),
        session_id=str(raw_event.get("session_id", session_id)),
        controller_version=str(raw_event.get("controller_version", controller_version)),
        week_of_rehab=int(raw_event.get("week_of_rehab", week_of_rehab)),
        event_group=str(raw_event["event_group"]),
        device_id=str(raw_event.get("device_id", raw_event["event_group"])),
        t_start_ms=int(raw_event.get("t_start_ms", 0)),
        t_end_ms=int(raw_event.get("t_end_ms", 0)),
        p_score=float(raw_event["p_score"]),
        safety_gate=float(raw_event.get("safety_gate", 1.0)),
        safety_flags=raw_event.get("safety_flags", {}),
        components=raw_event.get("components", {}),
        metrics=raw_event.get("metrics", {}),
    )


def build_session_summary_payload(
    *,
    subject_id: str,
    session_id: str,
    controller_version: str,
    week_of_rehab: int,
    events: Sequence[Mapping[str, Any]],
    created_utc: Optional[str] = None,
) -> dict[str, Any]:
    """Build a Layer 2 `session_summary` JSON document from normalized events."""
    _validate_identifier(subject_id, "subject_id")
    _validate_identifier(session_id, "session_id")
    normalized = [
        _normalize_event_record(
            ev,
            subject_id=subject_id,
            session_id=session_id,
            controller_version=controller_version,
            week_of_rehab=week_of_rehab,
        )
        for ev in events
    ]
    for ev in normalized:
        if ev["subject_id"] != subject_id or ev["session_id"] != session_id:
            raise ValueError(
                f"Event {ev['event_id']} belongs to {ev['subject_id']}/{ev['session_id']}, "
                f"expected {subject_id}/{session_id}"
            )

    grouped: dict[str, list[dict[str, Any]]] = {}
    for ev in normalized:
        grouped.setdefault(ev["event_group"], []).append(ev)

    per_event_group: dict[str, Any] = {}
    for group_name in sorted(grouped.keys()):
        per_event_group[group_name] = _aggregate_event_scores(grouped[group_name])

    device_scores_map: dict[str, list[float]] = {
        dev: [float(ev["p_score"]) for ev in grouped[dev]]
        for dev in CANONICAL_DEVICES
        if dev in grouped
    }
    body_wide_vector: dict[str, Any] = {
        lens: compute_body_wide_vector(device_scores_map, lens=lens).to_dict()
        for lens in CANONICAL_LENSES
    }

    timestamp = created_utc or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "schema_type": "session_summary",
        "schema_version": SCHEMA_VERSION,
        "constitutional": CONSTITUTIONAL_FRAMING.to_dict(),
        "subject_id": subject_id,
        "session_id": session_id,
        "controller_version": str(controller_version),
        "week_of_rehab": int(week_of_rehab),
        "created_utc": str(timestamp),
        "overall": _aggregate_event_scores(normalized),
        "per_event_group": per_event_group,
        "body_wide_vector": body_wide_vector,
    }


def _build_subject_profile_payload(
    *,
    subject_id: str,
    mass_kg: float,
    height_m: float,
    session_entries: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    ordered = sorted(
        session_entries,
        key=lambda item: (int(item["week_of_rehab"]), str(item["session_id"])),
    )
    n_sessions = len(ordered)
    if n_sessions >= 2:
        delta_mean = float(ordered[-1]["overall_mean_p"]) - float(ordered[0]["overall_mean_p"])
        delta_k_late = float(ordered[-1]["overall_k_phi_late"]) - float(ordered[0]["overall_k_phi_late"])
    else:
        delta_mean = 0.0
        delta_k_late = 0.0

    return {
        "schema_type": "subject_profile",
        "schema_version": SCHEMA_VERSION,
        "constitutional": CONSTITUTIONAL_FRAMING.to_dict(),
        "subject_id": subject_id,
        "mass_kg": float(mass_kg),
        "height_m": float(height_m),
        "sessions": list(ordered),
        "longitudinal_delta": {
            "n_sessions": n_sessions,
            "latest_minus_earliest_mean_p": delta_mean,
            "latest_minus_earliest_k_phi_late": delta_k_late,
        },
    }


def _pack_fixed_ascii16(value: str) -> bytes:
    encoded = str(value).encode("ascii", errors="replace")[:16]
    return encoded.ljust(16, b"\x00")


def _format_cpm_p_log(
    *,
    subject_id: str,
    session_id: str,
    p_type: str,
    controller_version: str,
    week_of_rehab: int,
    scores: Sequence[float],
) -> str:
    lines = [
        "# AUTONOMY_P_LOG v1",
        "# advisory_only=true clinical_action_authorized=false",
        f"# subject_id={subject_id}",
        f"# session_id={session_id}",
        f"# p_type={p_type}",
        f"# controller_version={controller_version}",
        f"# week_of_rehab={int(week_of_rehab)}",
        f"# count={len(scores)}",
    ]
    for val in scores:
        lines.append(f"{clamp01(ensure_finite(float(val), name='p_score')):.16f}")
    return "\n".join(lines) + "\n"


def _format_cpm_pbin(
    *,
    subject_id: str,
    session_id: str,
    p_type: str,
    scores: Sequence[float],
) -> bytes:
    clean = [clamp01(ensure_finite(float(val), name="p_score")) for val in scores]
    n = len(clean)
    header = struct.pack(
        "<16s16s16sI",
        _pack_fixed_ascii16(subject_id),
        _pack_fixed_ascii16(session_id),
        _pack_fixed_ascii16(p_type),
        n,
    )
    if n == 0:
        return header
    return header + struct.pack(f"<{n}d", *clean)


def _format_cpm_summary_line(p_type: str, agg: Mapping[str, Any]) -> str:
    k_phi = agg.get("k_phi", {})
    return (
        f"p_type: {p_type} | "
        f"n={int(agg.get('n_events', 0))} | "
        f"mean={float(agg.get('mean_p', 0.0)):.6f} | "
        f"median={float(agg.get('median_p', 0.0)):.6f} | "
        f"p25={float(agg.get('p25', 0.0)):.6f} | "
        f"p75={float(agg.get('p75', 0.0)):.6f} | "
        f"a050={float(agg.get('a_tilde_050', 0.0)):.6f} | "
        f"a070={float(agg.get('a_tilde_070', 0.0)):.6f} | "
        f"a085={float(agg.get('a_tilde_085', 0.0)):.6f} | "
        f"k_uniform={float(k_phi.get('uniform', 0.0)):.6f} | "
        f"k_early={float(k_phi.get('early', 0.0)):.6f} | "
        f"k_late={float(k_phi.get('late', 0.0)):.6f}"
    )


def export_cpm_formats(
    session_dir: Path,
    summary_doc: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
) -> list[Path]:
    """Emit CP/M-spirit `.p`, `.pbin` (52 + 8*N bytes LE), and `_SUMMARY.txt` under `<session_dir>/cpm/`."""
    s_dir = Path(session_dir)
    cpm_dir = s_dir / "cpm"
    cpm_dir.mkdir(parents=True, exist_ok=True)

    subject_id = _validate_identifier(str(summary_doc["subject_id"]), "subject_id")
    session_id = _validate_identifier(str(summary_doc["session_id"]), "session_id")
    controller_version = str(summary_doc.get("controller_version", "ctrl_v5"))
    week_of_rehab = int(summary_doc.get("week_of_rehab", 1))

    per_group = dict(summary_doc.get("per_event_group", {}))
    overall = dict(summary_doc.get("overall", {}))

    if not per_group and events:
        grouped: dict[str, list[Mapping[str, Any]]] = {}
        for ev in events:
            grouped.setdefault(str(ev["event_group"]), []).append(ev)
        for g_name in sorted(grouped.keys()):
            per_group[g_name] = _aggregate_event_scores(grouped[g_name])
        overall = _aggregate_event_scores(events)
    elif not overall:
        overall = _aggregate_event_scores(events)

    subj_tok = subject_id.upper()
    sess_tok = session_id.upper()

    written: list[Path] = []
    summary_lines = [
        "# AUTONOMY_SESSION_SUMMARY v1",
        "# advisory_only=true clinical_action_authorized=false",
        f"subject_id: {subject_id}",
        f"session_id: {session_id}",
        f"controller_version: {controller_version}",
        f"week_of_rehab: {week_of_rehab}",
    ]

    groups_ordered: list[tuple[str, Mapping[str, Any]]] = []
    for g_name in sorted(per_group.keys()):
        p_type = CPM_PTYPE_BY_GROUP.get(g_name, g_name.upper())
        groups_ordered.append((p_type, per_group[g_name]))
    groups_ordered.append(("OVERALL", overall))

    for p_type, agg in groups_ordered:
        scores = [float(s) for s in agg.get("scores", [])]
        stem = f"{subj_tok}_{sess_tok}_{p_type}"
        p_path = cpm_dir / f"{stem}.p"
        pbin_path = cpm_dir / f"{stem}.pbin"

        p_text = _format_cpm_p_log(
            subject_id=subject_id,
            session_id=session_id,
            p_type=p_type,
            controller_version=controller_version,
            week_of_rehab=week_of_rehab,
            scores=scores,
        )
        pbin_bytes = _format_cpm_pbin(
            subject_id=subject_id,
            session_id=session_id,
            p_type=p_type,
            scores=scores,
        )
        _atomic_write_text(p_path, p_text)
        _atomic_write_bytes(pbin_path, pbin_bytes)
        written.append(p_path)
        written.append(pbin_path)
        summary_lines.append(_format_cpm_summary_line(p_type, agg))

    summary_txt_path = cpm_dir / f"{subj_tok}_{sess_tok}_SUMMARY.txt"
    _atomic_write_text(summary_txt_path, "\n".join(summary_lines) + "\n")
    written.append(summary_txt_path)

    written_names = {p.name for p in written}
    for existing in cpm_dir.iterdir():
        if existing.is_file() and existing.name not in written_names:
            existing.unlink()

    return sorted(written)


def export_cartridge_session(
    cartridge_root: Path,
    subject_id: str,
    session_id: str,
    controller_version: str,
    week_of_rehab: int,
    events: Sequence[Mapping[str, Any]],
    mass_kg: float = 75.0,
    height_m: float = 1.72,
    created_utc: Optional[str] = None,
) -> Path:
    """Atomically export a complete 3-layer Autonomy Cartridge session with SHA256SUMS."""
    _validate_identifier(subject_id, "subject_id")
    _validate_identifier(session_id, "session_id")
    mass_val = ensure_finite(float(mass_kg), name="mass_kg")
    height_val = ensure_finite(float(height_m), name="height_m")
    if mass_val <= 0.0 or height_val <= 0.0:
        raise ValueError("mass_kg and height_m must be > 0.0")

    normalized_events = [
        _normalize_event_record(
            ev,
            subject_id=subject_id,
            session_id=session_id,
            controller_version=controller_version,
            week_of_rehab=week_of_rehab,
        )
        for ev in events
    ]
    seen_ids: set[str] = set()
    for ev in normalized_events:
        eid = ev["event_id"]
        if eid in seen_ids:
            raise ValueError(f"Duplicate event_id {eid!r} in session {session_id!r}")
        seen_ids.add(eid)

    summary_doc = build_session_summary_payload(
        subject_id=subject_id,
        session_id=session_id,
        controller_version=controller_version,
        week_of_rehab=week_of_rehab,
        events=normalized_events,
        created_utc=created_utc,
    )

    data_root = _resolve_autonomy_data_dir(Path(cartridge_root))
    subject_dir = data_root / "subjects" / subject_id
    session_dir = subject_dir / "sessions" / session_id
    events_dir = session_dir / "events"
    events_dir.mkdir(parents=True, exist_ok=True)

    # Remove stale event files if overwriting an existing session_id cleanly
    target_event_names = {f"{ev['event_id']}.json" for ev in normalized_events}
    for existing in events_dir.glob("*.json"):
        if existing.name not in target_event_names:
            existing.unlink()

    checksum_entries: list[tuple[str, str]] = []
    for ev in normalized_events:
        rel_path = f"events/{ev['event_id']}.json"
        ev_text = json.dumps(ev, indent=2) + "\n"
        _atomic_write_text(session_dir / rel_path, ev_text)
        checksum_entries.append((rel_path, _sha256_bytes(ev_text.encode("utf-8"))))

    summary_text = json.dumps(summary_doc, indent=2) + "\n"
    _atomic_write_text(session_dir / "summary.json", summary_text)
    checksum_entries.append(("summary.json", _sha256_bytes(summary_text.encode("utf-8"))))

    cpm_paths = export_cpm_formats(session_dir, summary_doc, normalized_events)
    for cpm_path in cpm_paths:
        rel_cpm = f"cpm/{cpm_path.name}"
        checksum_entries.append((rel_cpm, _sha256_file(cpm_path)))

    checksum_entries.sort(key=lambda item: item[0])
    manifest_lines = [f"{digest}  {rel_path}" for rel_path, digest in checksum_entries]
    _atomic_write_text(
        session_dir / "SHA256SUMS.cartridge",
        "\n".join(manifest_lines) + "\n",
    )

    # Update longitudinal subject_profile.json
    profile_path = subject_dir / "subject_profile.json"
    existing_sessions_map: dict[str, dict[str, Any]] = {}
    if profile_path.is_file():
        old_prof = json.loads(profile_path.read_text(encoding="utf-8"))
        assert_constitutional_invariants(old_prof)
        for item in old_prof.get("sessions", []):
            existing_sessions_map[str(item["session_id"])] = dict(item)

    existing_sessions_map[session_id] = {
        "session_id": session_id,
        "controller_version": str(controller_version),
        "week_of_rehab": int(week_of_rehab),
        "summary_relpath": f"sessions/{session_id}/summary.json",
        "overall_mean_p": float(summary_doc["overall"]["mean_p"]),
        "overall_k_phi_late": float(summary_doc["overall"]["k_phi"]["late"]),
        "event_groups": sorted(summary_doc["per_event_group"].keys()),
    }

    profile_doc = _build_subject_profile_payload(
        subject_id=subject_id,
        mass_kg=mass_val,
        height_m=height_val,
        session_entries=list(existing_sessions_map.values()),
    )
    _atomic_write_text(profile_path, json.dumps(profile_doc, indent=2) + "\n")

    return session_dir


def _is_safe_relative_manifest_path(rel_path: str, session_root: Path) -> tuple[bool, Optional[Path], str]:
    if not rel_path or rel_path.startswith("/") or rel_path.startswith("\\") or "\\" in rel_path:
        return False, None, f"Unsafe absolute or backslash path in SHA256SUMS.cartridge: {rel_path!r}"
    p = Path(rel_path)
    if p.is_absolute() or ".." in p.parts:
        return False, None, f"Unsafe path traversal in SHA256SUMS.cartridge: {rel_path!r}"
    try:
        resolved_root = session_root.resolve(strict=True)
        candidate = (session_root / p).resolve(strict=False)
        candidate.relative_to(resolved_root)
    except (OSError, ValueError) as exc:
        return False, None, f"Path escapes session directory ({rel_path!r}): {exc}"
    return True, candidate, ""


def verify_cartridge_session(session_dir: Path) -> CartridgeVerificationResult:
    """Verify SHA256SUMS.cartridge, path safety, schema, and constitutional invariants."""
    s_dir = Path(session_dir)
    session_id = s_dir.name
    subject_id = s_dir.parent.parent.name if s_dir.parent.name == "sessions" else ""
    errors: list[str] = []

    if not s_dir.is_dir():
        return CartridgeVerificationResult(
            verified=False,
            session_dir=s_dir,
            subject_id=subject_id,
            session_id=session_id,
            checked_files=0,
            errors=(f"Session directory not found: {s_dir}",),
        )

    manifest_path = s_dir / "SHA256SUMS.cartridge"
    if not manifest_path.is_file():
        return CartridgeVerificationResult(
            verified=False,
            session_dir=s_dir,
            subject_id=subject_id,
            session_id=session_id,
            checked_files=0,
            errors=(f"Missing SHA256SUMS.cartridge in {s_dir}",),
        )

    lines = [ln for ln in manifest_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines:
        return CartridgeVerificationResult(
            verified=False,
            session_dir=s_dir,
            subject_id=subject_id,
            session_id=session_id,
            checked_files=0,
            errors=("Empty SHA256SUMS.cartridge manifest",),
        )

    checked_files = 0
    manifest_paths: set[str] = set()
    verified_paths: list[tuple[str, Path]] = []

    for line_no, line in enumerate(lines, start=1):
        match = _SHA256_LINE_RE.fullmatch(line)
        if not match:
            errors.append(f"Malformed SHA256SUMS.cartridge line {line_no}: {line!r}")
            continue
        expected_hex, rel_path = match.group(1), match.group(2)
        if rel_path in manifest_paths:
            errors.append(f"Duplicate manifest entry: {rel_path!r}")
            continue
        manifest_paths.add(rel_path)

        ok, target, err_msg = _is_safe_relative_manifest_path(rel_path, s_dir)
        if not ok or target is None:
            errors.append(err_msg)
            continue
        if not target.is_file():
            errors.append(f"Missing manifest target file: {rel_path}")
            continue

        actual_hex = _sha256_file(target)
        checked_files += 1
        if actual_hex != expected_hex:
            errors.append(
                f"SHA-256 mismatch for {rel_path}: expected {expected_hex}, got {actual_hex}"
            )
            continue
        verified_paths.append((rel_path, target))

    if "summary.json" not in manifest_paths:
        errors.append("Manifest missing required summary.json entry")

    events_dir = s_dir / "events"
    if events_dir.is_dir():
        for ev_file in sorted(events_dir.glob("*.json")):
            rel_ev = f"events/{ev_file.name}"
            if rel_ev not in manifest_paths:
                errors.append(f"Unverified event JSON not listed in SHA256SUMS.cartridge: {rel_ev}")

    cpm_dir = s_dir / "cpm"
    if cpm_dir.is_dir():
        for cpm_file in sorted(cpm_dir.iterdir()):
            if cpm_file.is_file():
                rel_cpm = f"cpm/{cpm_file.name}"
                if rel_cpm not in manifest_paths:
                    errors.append(f"Unverified CP/M file not listed in SHA256SUMS.cartridge: {rel_cpm}")

    # Schema, CP/M format, & constitutional checks
    for rel_path, target in verified_paths:
        if rel_path.endswith(".json"):
            try:
                doc = json.loads(target.read_text(encoding="utf-8"))
                if not isinstance(doc, dict):
                    errors.append(f"{rel_path} must be a JSON object")
                    continue
                if doc.get("schema_version") != SCHEMA_VERSION:
                    errors.append(
                        f"{rel_path} invalid schema_version {doc.get('schema_version')!r}"
                    )
                assert_constitutional_invariants(doc)
                if rel_path == "summary.json":
                    if doc.get("schema_type") != "session_summary":
                        errors.append(f"summary.json invalid schema_type {doc.get('schema_type')!r}")
                    subject_id = str(doc.get("subject_id", subject_id))
                    session_id = str(doc.get("session_id", session_id))
                elif rel_path.startswith("events/"):
                    if doc.get("schema_type") != "autonomy_event":
                        errors.append(f"{rel_path} invalid schema_type {doc.get('schema_type')!r}")
                    if doc.get("event_group") not in VALID_EVENT_GROUPS:
                        errors.append(f"{rel_path} invalid event_group {doc.get('event_group')!r}")
            except Exception as exc:
                errors.append(f"{rel_path} schema/constitutional validation error: {exc}")
        elif rel_path.endswith(".p"):
            try:
                text_lines = target.read_text(encoding="utf-8").splitlines()
                if not text_lines or text_lines[0].strip() != "# AUTONOMY_P_LOG v1":
                    errors.append(f"{rel_path} missing # AUTONOMY_P_LOG v1 header")
                if "# advisory_only=true clinical_action_authorized=false" not in text_lines:
                    errors.append(f"{rel_path} missing non-clinical advisory header")
                declared_count: Optional[int] = None
                parsed_scores = 0
                for ln in text_lines:
                    s = ln.strip()
                    if not s:
                        continue
                    if s.startswith("# count="):
                        declared_count = int(s.split("=", 1)[1])
                    elif not s.startswith("#"):
                        val = float(s)
                        if not math.isfinite(val) or val < 0.0 or val > 1.0:
                            errors.append(f"{rel_path} out-of-range score {s!r}")
                            break
                        parsed_scores += 1
                if declared_count is not None and parsed_scores != declared_count:
                    errors.append(
                        f"{rel_path} count mismatch: header {declared_count}, parsed {parsed_scores}"
                    )
            except Exception as exc:
                errors.append(f"{rel_path} .p validation error: {exc}")
        elif rel_path.endswith("_SUMMARY.txt"):
            try:
                text_lines = target.read_text(encoding="utf-8").splitlines()
                if not text_lines or text_lines[0].strip() != "# AUTONOMY_SESSION_SUMMARY v1":
                    errors.append(f"{rel_path} missing # AUTONOMY_SESSION_SUMMARY v1 header")
                if "# advisory_only=true clinical_action_authorized=false" not in text_lines:
                    errors.append(f"{rel_path} missing non-clinical advisory header")
            except Exception as exc:
                errors.append(f"{rel_path} summary text validation error: {exc}")
        elif rel_path.endswith(".pbin"):
            try:
                raw = target.read_bytes()
                if len(raw) < 52:
                    errors.append(f"{rel_path} .pbin shorter than 52-byte header ({len(raw)} bytes)")
                    continue
                _, _, _, n_vals = struct.unpack("<16s16s16sI", raw[:52])
                expected_len = 52 + 8 * n_vals
                if len(raw) != expected_len:
                    errors.append(
                        f"{rel_path} .pbin size mismatch: expected {expected_len} bytes, got {len(raw)}"
                    )
                    continue
                if n_vals > 0:
                    vals = struct.unpack(f"<{n_vals}d", raw[52:])
                    for idx_v, val in enumerate(vals):
                        if not math.isfinite(val) or val < 0.0 or val > 1.0:
                            errors.append(f"{rel_path} .pbin invalid score at index {idx_v}: {val!r}")
                            break
            except Exception as exc:
                errors.append(f"{rel_path} .pbin validation error: {exc}")

    return CartridgeVerificationResult(
        verified=(len(errors) == 0),
        session_dir=s_dir,
        subject_id=subject_id,
        session_id=session_id,
        checked_files=checked_files,
        errors=tuple(errors),
    )


def import_cartridge_session(
    session_dir: Path,
    verify: bool = True,
) -> ImportedCartridgeSession:
    """Load and optionally verify an offline Autonomy Cartridge session with zero network calls."""
    s_dir = Path(session_dir)
    verification = verify_cartridge_session(s_dir)
    if verify and not verification.verified:
        raise ValueError(
            f"Cartridge verification failed for {s_dir}: {'; '.join(verification.errors)}"
        )

    summary_path = s_dir / "summary.json"
    if not summary_path.is_file():
        raise ValueError(f"Missing summary.json in {s_dir}")
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    if summary.get("schema_type") != "session_summary" or summary.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("Invalid session_summary schema metadata")
    assert_constitutional_invariants(summary)

    events_dir = s_dir / "events"
    events: list[dict[str, Any]] = []
    if events_dir.is_dir():
        for ev_file in sorted(events_dir.glob("*.json")):
            ev = json.loads(ev_file.read_text(encoding="utf-8"))
            if ev.get("schema_type") != "autonomy_event" or ev.get("schema_version") != SCHEMA_VERSION:
                raise ValueError(f"Invalid autonomy_event schema metadata in {ev_file.name}")
            assert_constitutional_invariants(ev)
            events.append(ev)

    subject_profile: Optional[dict[str, Any]] = None
    if s_dir.parent.name == "sessions":
        prof_path = s_dir.parent.parent / "subject_profile.json"
        if prof_path.is_file():
            prof_doc = json.loads(prof_path.read_text(encoding="utf-8"))
            if prof_doc.get("schema_type") != "subject_profile" or prof_doc.get("schema_version") != SCHEMA_VERSION:
                raise ValueError("Invalid subject_profile schema metadata")
            assert_constitutional_invariants(prof_doc)
            subject_profile = prof_doc

    return ImportedCartridgeSession(
        session_dir=s_dir,
        summary=summary,
        events=events,
        subject_profile=subject_profile,
        verification=verification,
    )


def list_cartridge_sessions(cartridge_root: Path) -> list[dict[str, Any]]:
    """Enumerate all subjects/sessions under `<cartridge_root>/autonomy_data/subjects/`."""
    data_root = _resolve_autonomy_data_dir(Path(cartridge_root))
    subjects_dir = data_root / "subjects"
    if not subjects_dir.is_dir():
        return []

    items: list[dict[str, Any]] = []
    for subj_dir in sorted(subjects_dir.iterdir()):
        if not subj_dir.is_dir():
            continue
        sessions_dir = subj_dir / "sessions"
        if not sessions_dir.is_dir():
            continue
        for sess_dir in sorted(sessions_dir.iterdir()):
            if not sess_dir.is_dir():
                continue
            ver = verify_cartridge_session(sess_dir)
            summary_path = sess_dir / "summary.json"
            summary_meta: dict[str, Any] = {}
            if summary_path.is_file():
                try:
                    summary_meta = json.loads(summary_path.read_text(encoding="utf-8"))
                except Exception:
                    summary_meta = {}
            items.append(
                {
                    "subject_id": ver.subject_id or subj_dir.name,
                    "session_id": ver.session_id or sess_dir.name,
                    "controller_version": summary_meta.get("controller_version", ""),
                    "week_of_rehab": summary_meta.get("week_of_rehab", 0),
                    "session_dir": str(sess_dir),
                    "sha256_verified": ver.verified,
                    "checked_files": ver.checked_files,
                    "errors": list(ver.errors),
                    "overall": summary_meta.get("overall", {}),
                    "per_event_group": summary_meta.get("per_event_group", {}),
                }
            )
    return items
