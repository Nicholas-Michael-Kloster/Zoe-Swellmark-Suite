"""Local loopback-only HTTP server for Zoe Swellmark GAM-1 Biomechanics Autonomy Monitor.

Computational biomechanics and assistive-robotics research instrumentation only
(not a cleared medical device, clinical diagnosis, or patient treatment recommendation).

Strictly binds to loopback addresses (127.0.0.1, localhost, ::1) with zero external
dependencies (Python stdlib only), strict CSP 'self' headers, path-traversal protection,
and local offline Autonomy Cartridge JSON endpoints.
"""

from __future__ import annotations

import argparse
from functools import partial
import hashlib
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import re
import socket
import sys
from typing import Any
from urllib.parse import parse_qs, unquote, urlsplit

from zoe_gam1.constitution import (
    CONSTITUTIONAL_FRAMING,
    assert_constitutional_invariants,
)
from zoe_gam1.gemz_desk import build_gemz_desk_plate, render_gemz_desk_svg
from zoe_gam1.safety_alerts import (
    evaluate_session_safety_drift,
    evaluate_subject_alerts,
)

LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")
CSP_HEADER = (
    "default-src 'self'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data:; object-src 'none'; base-uri 'self'"
)

_EXTRA_MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".md": "text/markdown; charset=utf-8",
}


class LoopbackHTTPServer(ThreadingHTTPServer):
    """ThreadingHTTPServer configured for local loopback operation."""

    allow_reuse_address = True
    daemon_threads = True

    def __init__(
        self,
        server_address: tuple[str, int],
        RequestHandlerClass: type[BaseHTTPRequestHandler],
        *,
        root_dir: Path,
        host_label: str,
    ) -> None:
        self.root_dir = root_dir.resolve()
        self.dashboard_dir = (self.root_dir / "dashboard").resolve()
        self.autonomy_dir = (self.root_dir / "autonomy_data").resolve()
        self.host_label = host_label
        if ":" in server_address[0]:
            self.address_family = socket.AF_INET6
        else:
            self.address_family = socket.AF_INET
        super().__init__(server_address, RequestHandlerClass)


def validate_loopback_host(host: str) -> str:
    """Validate that the bind host is strictly a local loopback address."""
    if not isinstance(host, str):
        raise ValueError(f"Host must be a string, got {type(host).__name__}")
    normalized = host.strip()
    if normalized not in LOOPBACK_HOSTS:
        raise ValueError(
            f"Non-loopback host {host!r} is forbidden. "
            f"Only loopback hosts {sorted(LOOPBACK_HOSTS)} are permitted."
        )
    return normalized


def _validate_identifier(value: str, label: str) -> str:
    if not value or not SAFE_ID_RE.fullmatch(value) or ".." in value:
        raise ValueError(f"Invalid {label} identifier: {value!r}")
    return value


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _verify_session_dir_fallback(session_dir: Path) -> tuple[bool, list[str]]:
    """Verify SHA256SUMS.cartridge and constitutional flags without external dependencies."""
    errors: list[str] = []
    manifest_path = session_dir / "SHA256SUMS.cartridge"
    if not manifest_path.is_file():
        return False, ["Missing SHA256SUMS.cartridge"]

    try:
        lines = manifest_path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        return False, [f"Failed to read manifest: {exc}"]

    seen_files: set[str] = set()
    resolved_session = session_dir.resolve()
    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2:
            errors.append(f"Malformed manifest line: {raw_line!r}")
            continue
        expected_hex, rel_path = parts
        if (
            not re.fullmatch(r"[0-9a-f]{64}", expected_hex)
            or rel_path.startswith("/")
            or ".." in Path(rel_path).parts
        ):
            errors.append(f"Unsafe manifest entry: {rel_path!r}")
            continue
        target = (resolved_session / rel_path).resolve()
        if not target.is_relative_to(resolved_session) or not target.is_file():
            errors.append(f"Missing manifest target: {rel_path}")
            continue
        actual_hex = _sha256_file(target)
        if actual_hex != expected_hex:
            errors.append(f"SHA-256 mismatch for {rel_path}")
        seen_files.add(rel_path)

    if "summary.json" not in seen_files:
        errors.append("summary.json not covered by SHA256SUMS.cartridge")

    summary_path = session_dir / "summary.json"
    if summary_path.is_file():
        try:
            summary_obj = json.loads(summary_path.read_text(encoding="utf-8"))
            assert_constitutional_invariants(summary_obj)
        except Exception as exc:
            errors.append(f"summary.json validation failed: {exc}")
    else:
        errors.append("Missing summary.json")

    return len(errors) == 0, errors


def _verify_and_load_session(session_dir: Path) -> tuple[bool, dict[str, Any] | None, list[dict[str, Any]], list[str]]:
    """Load session summary + events using zoe_gam1.cartridge when available, else fallback."""
    try:
        from zoe_gam1.cartridge import import_cartridge_session, verify_cartridge_session

        v_res = verify_cartridge_session(session_dir)
        if not v_res.verified:
            return False, None, [], list(getattr(v_res, "errors", ["Verification failed"]))
        imported = import_cartridge_session(session_dir, verify=True)
        return True, imported.summary, list(imported.events), []
    except ImportError:
        pass
    except Exception as exc:
        return False, None, [], [str(exc)]

    ok, errors = _verify_session_dir_fallback(session_dir)
    if not ok:
        return False, None, [], errors
    summary_obj = json.loads((session_dir / "summary.json").read_text(encoding="utf-8"))
    events_list: list[dict[str, Any]] = []
    events_dir = session_dir / "events"
    if events_dir.is_dir():
        for ev_path in sorted(events_dir.glob("*.json")):
            ev_obj = json.loads(ev_path.read_text(encoding="utf-8"))
            assert_constitutional_invariants(ev_obj)
            events_list.append(ev_obj)
    return True, summary_obj, events_list, []


def _list_cartridge_sessions_safe(root_dir: Path) -> list[dict[str, Any]]:
    """Enumerate offline Autonomy Cartridge sessions under <root_dir>/autonomy_data."""
    try:
        from zoe_gam1.cartridge import list_cartridge_sessions

        return list(list_cartridge_sessions(root_dir))
    except ImportError:
        pass

    subjects_dir = root_dir / "autonomy_data" / "subjects"
    if not subjects_dir.is_dir():
        return []

    items: list[dict[str, Any]] = []
    for subj_dir in sorted(p for p in subjects_dir.iterdir() if p.is_dir()):
        if not SAFE_ID_RE.fullmatch(subj_dir.name):
            continue
        sessions_dir = subj_dir / "sessions"
        if not sessions_dir.is_dir():
            continue
        for sess_dir in sorted(p for p in sessions_dir.iterdir() if p.is_dir()):
            if not SAFE_ID_RE.fullmatch(sess_dir.name):
                continue
            summary_path = sess_dir / "summary.json"
            if not summary_path.is_file():
                continue
            ok, _errors = _verify_session_dir_fallback(sess_dir)
            try:
                summary = json.loads(summary_path.read_text(encoding="utf-8"))
            except Exception:
                continue
            items.append(
                {
                    "subject_id": summary.get("subject_id", subj_dir.name),
                    "session_id": summary.get("session_id", sess_dir.name),
                    "controller_version": summary.get("controller_version", ""),
                    "week_of_rehab": summary.get("week_of_rehab", 0),
                    "sha256_verified": ok,
                    "overall": summary.get("overall", {}),
                    "per_event_group": summary.get("per_event_group", {}),
                }
            )
    return items


def _load_bundle_json(root_dir: Path) -> dict[str, Any]:
    """Load the current dashboard bundle from dashboard/data.js or live generator."""
    data_js_path = root_dir / "dashboard" / "data.js"
    if data_js_path.is_file():
        raw = data_js_path.read_text(encoding="utf-8")
        brace_idx = raw.find("{")
        if brace_idx != -1:
            json_part = raw[brace_idx:].strip()
            if json_part.endswith(";"):
                json_part = json_part[:-1].strip()
            bundle = json.loads(json_part)
            bundle["constitutional"] = CONSTITUTIONAL_FRAMING.to_dict()
            return bundle

    from zoe_gam1.telemetry_hub import run_full_benchmark_bundle

    bundle = run_full_benchmark_bundle()
    bundle["constitutional"] = CONSTITUTIONAL_FRAMING.to_dict()
    return bundle


_PTYPE_ALIASES: dict[str, str] = {
    "all": "all",
    "overall": "overall",
    "knee": "knee",
    "knee_gait": "knee",
    "ankle": "ankle",
    "ankle_gait": "ankle",
    "hip": "hip",
    "hip_gait": "hip",
    "arm": "arm",
    "arm_reach": "arm",
    "walk_carry_place": "walk_carry_place",
}


def _anonymous_display_label(subject_id: str) -> str:
    m = re.search(r"(\d+)$", subject_id)
    if m:
        return f"Anonymous {int(m.group(1)):02d}"
    return f"Anonymous ({subject_id})"


def _collect_patients_list(srv: LoopbackHTTPServer) -> list[dict[str, Any]]:
    cartridge_sessions = _list_cartridge_sessions_safe(srv.root_dir)
    cart_counts: dict[str, int] = {}
    for item in cartridge_sessions:
        sid = str(item.get("subject_id", ""))
        if sid:
            cart_counts[sid] = cart_counts.get(sid, 0) + 1

    subjects_dir = srv.autonomy_dir / "subjects"
    if subjects_dir.is_dir():
        for p in sorted(subjects_dir.iterdir()):
            if p.is_dir() and SAFE_ID_RE.fullmatch(p.name):
                cart_counts.setdefault(p.name, 0)

    bundle = _load_bundle_json(srv.root_dir)
    bundle_counts: dict[str, int] = {}
    for row in bundle.get("cartridge_sessions", []):
        sid = str(row.get("subject_id", ""))
        if sid:
            bundle_counts[sid] = bundle_counts.get(sid, 0) + 1
    for sid in bundle.get("subjects", []):
        bundle_counts.setdefault(str(sid), len(bundle.get("sessions_order", [])))

    all_ids = sorted(set(cart_counts.keys()) | set(bundle_counts.keys()))
    patients: list[dict[str, Any]] = []
    for sid in all_ids:
        in_cart = sid in cart_counts and cart_counts[sid] > 0
        patients.append(
            {
                "subject_id": sid,
                "display_label": _anonymous_display_label(sid),
                "n_sessions": cart_counts[sid] if in_cart else bundle_counts.get(sid, 0),
                "source": "cartridge" if in_cart else "bundle",
            }
        )
    return patients


def _get_subject_sessions(srv: LoopbackHTTPServer, subject_id: str) -> list[dict[str, Any]]:
    """Return ordered verified cartridge sessions for subject_id, falling back to bundle."""
    subj_sessions_dir = (srv.autonomy_dir / "subjects" / subject_id / "sessions").resolve()
    sessions: list[dict[str, Any]] = []
    if subj_sessions_dir.is_relative_to(srv.autonomy_dir) and subj_sessions_dir.is_dir():
        for sess_dir in sorted(p for p in subj_sessions_dir.iterdir() if p.is_dir()):
            if not SAFE_ID_RE.fullmatch(sess_dir.name):
                continue
            ok, summary, events, errors = _verify_and_load_session(sess_dir)
            if ok and summary is not None:
                sessions.append(
                    {
                        "subject_id": subject_id,
                        "session_id": str(summary.get("session_id", sess_dir.name)),
                        "controller_version": str(summary.get("controller_version", "")),
                        "week_of_rehab": int(summary.get("week_of_rehab", 0)),
                        "sha256_verified": True,
                        "source": "cartridge",
                        "overall": summary.get("overall", {}),
                        "per_event_group": summary.get("per_event_group", {}),
                        "body_wide_vector": summary.get("body_wide_vector", {}),
                        "events": events,
                    }
                )
            else:
                sessions.append(
                    {
                        "subject_id": subject_id,
                        "session_id": sess_dir.name,
                        "controller_version": "",
                        "week_of_rehab": 0,
                        "sha256_verified": False,
                        "source": "cartridge",
                        "errors": errors,
                        "overall": {},
                        "per_event_group": {},
                        "body_wide_vector": {},
                        "events": [],
                    }
                )

    if sessions:
        sessions.sort(key=lambda s: (int(s.get("week_of_rehab", 0)), str(s.get("session_id", ""))))
        return sessions

    bundle = _load_bundle_json(srv.root_dir)
    for row in bundle.get("cartridge_sessions", []):
        if str(row.get("subject_id", "")) == subject_id:
            sessions.append(
                {
                    "subject_id": subject_id,
                    "session_id": str(row.get("session_id", "")),
                    "controller_version": str(row.get("controller_version", "")),
                    "week_of_rehab": int(row.get("week_of_rehab", 0)),
                    "sha256_verified": bool(row.get("sha256_verified", True)),
                    "source": "bundle",
                    "overall": row.get("overall", {}),
                    "per_event_group": row.get("per_event_group", {}),
                    "body_wide_vector": row.get("body_wide_vector", {}),
                    "events": [],
                }
            )
    sessions.sort(key=lambda s: (int(s.get("week_of_rehab", 0)), str(s.get("session_id", ""))))
    return sessions


def _build_device_metrics_from_groups(per_group: dict[str, Any]) -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    for key in ("knee", "ankle", "hip", "arm", "walk_carry_place"):
        grp = per_group.get(key)
        if not isinstance(grp, dict):
            continue
        kp = grp.get("k_phi", {})
        out[key] = {
            "mean_p": float(grp.get("mean_p", 0.0)),
            "k_phi": float(kp.get("late", 0.0)),
            "a_tilde_085": float(grp.get("a_tilde_085", 0.0)),
        }
    return out


def _extract_drift_inputs(session_item: dict[str, Any]) -> tuple[list[float], list[dict[str, bool]] | None]:
    events = session_item.get("events", [])
    if events:
        scores = [float(ev.get("p_score", 0.0)) for ev in events]
        flags = [dict(ev.get("safety_flags", {})) for ev in events]
        return scores, flags
    overall = session_item.get("overall", {})
    scores = [float(v) for v in overall.get("scores", ())]
    return scores, None


class Gam1RequestHandler(BaseHTTPRequestHandler):
    """HTTP handler serving static dashboard assets and local cartridge JSON endpoints."""

    server_version = "ZoeGAM1Loopback/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        # Suppress noisy stderr logging during unit tests unless debugging.
        return

    def _send_security_headers(self, content_type: str, content_length: int) -> None:
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(content_length))
        self.send_header("Content-Security-Policy", CSP_HEADER)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")

    def _send_json(self, status: HTTPStatus | int, payload: dict[str, Any]) -> None:
        enriched = dict(payload)
        enriched["constitutional"] = CONSTITUTIONAL_FRAMING.to_dict()
        body = json.dumps(enriched, indent=2).encode("utf-8")
        self.send_response(int(status))
        self._send_security_headers("application/json; charset=utf-8", len(body))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _send_bytes(self, status: HTTPStatus | int, content_type: str, body: bytes) -> None:
        self.send_response(int(status))
        self._send_security_headers(content_type, len(body))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _handle_api(self, raw_path: str, query_string: str = "") -> None:
        srv: LoopbackHTTPServer = self.server  # type: ignore[assignment]
        if raw_path == "/api/health":
            host, port = srv.server_address[0], srv.server_address[1]
            self._send_json(
                HTTPStatus.OK,
                {
                    "status": "ok",
                    "host": host,
                    "port": port,
                    "loopback_only": True,
                },
            )
            return

        if raw_path == "/api/bundle":
            try:
                bundle = _load_bundle_json(srv.root_dir)
            except Exception as exc:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
                return
            self._send_json(HTTPStatus.OK, bundle)
            return

        if raw_path in ("/api/patients", "/api/subjects"):
            patients = _collect_patients_list(srv)
            self._send_json(
                HTTPStatus.OK,
                {
                    "n_patients": len(patients),
                    "patients": patients,
                    "subjects": patients,
                },
            )
            return

        if raw_path.startswith("/api/patient/"):
            rest = raw_path[len("/api/patient/") :]
            parts = rest.split("/")
            if len(parts) < 2:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "Expected /api/patient/<subject_id>/(sessions|autonomy_trend|session/<session_id>/summary)"},
                )
                return
            try:
                subject_id = _validate_identifier(unquote(parts[0]), "subject_id")
            except ValueError as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return

            if len(parts) == 2 and parts[1] == "sessions":
                sessions = _get_subject_sessions(srv, subject_id)
                if not sessions:
                    self._send_json(
                        HTTPStatus.NOT_FOUND,
                        {"error": f"Participant not found: {subject_id}"},
                    )
                    return
                compact = [
                    {k: v for k, v in item.items() if k != "events"}
                    for item in sessions
                ]
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "subject_id": subject_id,
                        "display_label": _anonymous_display_label(subject_id),
                        "n_sessions": len(compact),
                        "sessions": compact,
                    },
                )
                return

            if len(parts) == 4 and parts[1] == "session" and parts[3] == "summary":
                try:
                    session_id = _validate_identifier(unquote(parts[2]), "session_id")
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return

                session_dir = (srv.autonomy_dir / "subjects" / subject_id / "sessions" / session_id).resolve()
                if session_dir.is_relative_to(srv.autonomy_dir) and session_dir.is_dir():
                    ok, summary_doc, events, errors = _verify_and_load_session(session_dir)
                    if not ok or summary_doc is None:
                        self._send_json(
                            HTTPStatus.UNPROCESSABLE_ENTITY,
                            {
                                "error": "Cartridge verification failed",
                                "sha256_verified": False,
                                "details": errors,
                            },
                        )
                        return
                    session_item = {
                        "subject_id": subject_id,
                        "session_id": session_id,
                        "controller_version": str(summary_doc.get("controller_version", "ctrl_v5")),
                        "week_of_rehab": int(summary_doc.get("week_of_rehab", 1)),
                        "sha256_verified": True,
                        "overall": summary_doc.get("overall", {}),
                        "per_event_group": summary_doc.get("per_event_group", {}),
                        "body_wide_vector": summary_doc.get("body_wide_vector", {}),
                        "events": events,
                    }
                else:
                    all_sess = _get_subject_sessions(srv, subject_id)
                    matched = [s for s in all_sess if s.get("session_id") == session_id]
                    if not matched:
                        self._send_json(
                            HTTPStatus.NOT_FOUND,
                            {"error": f"Session not found: {subject_id}/{session_id}"},
                        )
                        return
                    session_item = matched[0]
                    summary_doc = {
                        "schema_type": "session_summary",
                        "schema_version": "1.0.0",
                        "constitutional": CONSTITUTIONAL_FRAMING.to_dict(),
                        "subject_id": subject_id,
                        "session_id": session_id,
                        "controller_version": session_item["controller_version"],
                        "week_of_rehab": session_item["week_of_rehab"],
                        "overall": session_item["overall"],
                        "per_event_group": session_item["per_event_group"],
                        "body_wide_vector": session_item["body_wide_vector"],
                    }

                scores, sflags = _extract_drift_inputs(session_item)
                drift = evaluate_session_safety_drift(
                    scores,
                    subject_id=subject_id,
                    session_id=session_id,
                    device="overall",
                    controller_version=str(session_item.get("controller_version", "ctrl_v5")),
                    safety_flags=sflags,
                )
                dev_metrics = _build_device_metrics_from_groups(session_item.get("per_event_group", {}))
                plate = build_gemz_desk_plate(
                    subject_id=subject_id,
                    session_id=session_id,
                    controller_version=str(session_item.get("controller_version", "ctrl_v5")),
                    lens="late",
                    theme="gem_classic",
                    scores=scores,
                    device_metrics=dev_metrics or None,
                    safety_report=drift,
                    p_type="OVERALL",
                )
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "subject_id": subject_id,
                        "session_id": session_id,
                        "controller_version": session_item["controller_version"],
                        "week_of_rehab": session_item["week_of_rehab"],
                        "sha256_verified": bool(session_item.get("sha256_verified", True)),
                        "summary": summary_doc,
                        "gemz_desk": plate.to_dict(),
                        "gemz_desk_svg": render_gemz_desk_svg(plate),
                        "safety_alerts": drift.to_dict(),
                    },
                )
                return

            if len(parts) == 2 and parts[1] == "autonomy_trend":
                qs = parse_qs(query_string)
                raw_ptype = (qs.get("p_type", ["overall"])[0] or "overall").strip().lower()
                if raw_ptype not in _PTYPE_ALIASES:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {
                            "error": (
                                f"Invalid p_type {raw_ptype!r}; expected one of "
                                "all, overall, knee, ankle, hip, arm, walk_carry_place"
                            )
                        },
                    )
                    return
                p_type = _PTYPE_ALIASES[raw_ptype]

                sessions = _get_subject_sessions(srv, subject_id)
                if not sessions:
                    self._send_json(
                        HTTPStatus.NOT_FOUND,
                        {"error": f"Participant not found: {subject_id}"},
                    )
                    return

                trend_points: list[dict[str, Any]] = []
                for sess in sessions:
                    if not sess.get("sha256_verified", True):
                        continue
                    overall = sess.get("overall", {})
                    per_group = sess.get("per_event_group", {})
                    if p_type in ("overall", "all"):
                        agg = overall
                    else:
                        agg = per_group.get(p_type)
                        if not isinstance(agg, dict):
                            continue
                    kp = agg.get("k_phi", {})
                    point: dict[str, Any] = {
                        "session_id": sess["session_id"],
                        "controller_version": sess["controller_version"],
                        "week_of_rehab": sess["week_of_rehab"],
                        "p_type": p_type,
                        "n_events": int(agg.get("n_events", 0)),
                        "mean_p": float(agg.get("mean_p", 0.0)),
                        "median_p": float(agg.get("median_p", 0.0)),
                        "a_tilde_050": float(agg.get("a_tilde_050", 0.0)),
                        "a_tilde_070": float(agg.get("a_tilde_070", 0.0)),
                        "a_tilde_085": float(agg.get("a_tilde_085", 0.0)),
                        "k_phi": {
                            "uniform": float(kp.get("uniform", 0.0)),
                            "early": float(kp.get("early", 0.0)),
                            "late": float(kp.get("late", 0.0)),
                            "luxury": float(kp.get("luxury", 0.0)),
                        },
                    }
                    if p_type == "all":
                        point["per_event_group"] = {
                            g_name: {
                                "n_events": int(g_val.get("n_events", 0)),
                                "mean_p": float(g_val.get("mean_p", 0.0)),
                                "a_tilde_085": float(g_val.get("a_tilde_085", 0.0)),
                                "k_phi_late": float(g_val.get("k_phi", {}).get("late", 0.0)),
                            }
                            for g_name, g_val in sorted(per_group.items())
                            if isinstance(g_val, dict)
                        }
                    trend_points.append(point)

                if len(trend_points) >= 2:
                    first_pt = trend_points[0]
                    last_pt = trend_points[-1]
                    deltas = {
                        "latest_minus_earliest_mean_p": round(last_pt["mean_p"] - first_pt["mean_p"], 6),
                        "latest_minus_earliest_a_tilde_085": round(
                            last_pt["a_tilde_085"] - first_pt["a_tilde_085"], 6
                        ),
                        "latest_minus_earliest_k_phi_late": round(
                            last_pt["k_phi"]["late"] - first_pt["k_phi"]["late"], 6
                        ),
                    }
                else:
                    deltas = {
                        "latest_minus_earliest_mean_p": 0.0,
                        "latest_minus_earliest_a_tilde_085": 0.0,
                        "latest_minus_earliest_k_phi_late": 0.0,
                    }

                self._send_json(
                    HTTPStatus.OK,
                    {
                        "subject_id": subject_id,
                        "display_label": _anonymous_display_label(subject_id),
                        "p_type": p_type,
                        "n_points": len(trend_points),
                        "trend": trend_points,
                        "deltas": deltas,
                    },
                )
                return

            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": f"Unsupported /api/patient route: {raw_path}"},
            )
            return

        if raw_path.startswith("/api/alerts/"):
            subj_raw = raw_path[len("/api/alerts/") :]
            if "/" in subj_raw or not subj_raw:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "Expected /api/alerts/<subject_id>"},
                )
                return
            try:
                subject_id = _validate_identifier(unquote(subj_raw), "subject_id")
            except ValueError as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return

            target_subj = None if subject_id == "all" else subject_id
            if target_subj is not None:
                sess_list = _get_subject_sessions(srv, target_subj)
                if not sess_list:
                    self._send_json(
                        HTTPStatus.NOT_FOUND,
                        {"error": f"Participant not found: {target_subj}"},
                    )
                    return
                if sess_list[0].get("source") == "cartridge":
                    eval_records = []
                    for s_item in sess_list:
                        if not s_item.get("sha256_verified", True):
                            continue
                        scores, sflags = _extract_drift_inputs(s_item)
                        eval_records.append(
                            {
                                "subject": target_subj,
                                "session": s_item["session_id"],
                                "device": "overall",
                                "controller_version": s_item["controller_version"],
                                "scores": scores,
                                "safety_flags": sflags,
                            }
                        )
                    payload = evaluate_subject_alerts(eval_records, subject_id=target_subj)
                    self._send_json(HTTPStatus.OK, payload)
                    return

            bundle = _load_bundle_json(srv.root_dir)
            bundle_alerts = bundle.get("safety_alerts", {})
            bundle_sessions = list(bundle_alerts.get("sessions", ()))
            if target_subj is not None:
                filtered = [s for s in bundle_sessions if s.get("subject_id") == target_subj]
                alert_sess = sum(1 for s in filtered if s.get("has_alerts"))
                total_al = sum(int(s.get("alert_count", 0)) for s in filtered)
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "schema_type": "subject_safety_alerts",
                        "schema_version": "1.0.0",
                        "subject_id": target_subj,
                        "n_sessions": len(filtered),
                        "alert_session_count": alert_sess,
                        "total_alert_count": total_al,
                        "status": "ADVISORY_PAUSE_REVIEW" if alert_sess > 0 else "NOMINAL",
                        "sessions": filtered,
                    },
                )
                return

            self._send_json(
                HTTPStatus.OK,
                {
                    "schema_type": "subject_safety_alerts",
                    "schema_version": "1.0.0",
                    "subject_id": "all",
                    "n_sessions": int(bundle_alerts.get("n_sessions", len(bundle_sessions))),
                    "alert_session_count": int(bundle_alerts.get("alert_session_count", 0)),
                    "total_alert_count": int(bundle_alerts.get("total_alert_count", 0)),
                    "status": str(bundle_alerts.get("status", "NOMINAL")),
                    "sessions": bundle_sessions,
                },
            )
            return

        if raw_path == "/api/cartridge/sessions":
            sessions = _list_cartridge_sessions_safe(srv.root_dir)
            self._send_json(
                HTTPStatus.OK,
                {
                    "autonomy_data_dir": str(srv.autonomy_dir),
                    "n_sessions": len(sessions),
                    "sessions": sessions,
                },
            )
            return

        if raw_path.startswith("/api/cartridge/session/"):
            rest = raw_path[len("/api/cartridge/session/") :]
            parts = rest.split("/")
            if len(parts) != 2:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "Expected /api/cartridge/session/<subject_id>/<session_id>"},
                )
                return
            try:
                subject_id = _validate_identifier(unquote(parts[0]), "subject_id")
                session_id = _validate_identifier(unquote(parts[1]), "session_id")
            except ValueError as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return

            session_dir = (srv.autonomy_dir / "subjects" / subject_id / "sessions" / session_id).resolve()
            if not session_dir.is_relative_to(srv.autonomy_dir) or not session_dir.is_dir():
                self._send_json(
                    HTTPStatus.NOT_FOUND,
                    {"error": f"Cartridge session not found: {subject_id}/{session_id}"},
                )
                return

            ok, summary, events, errors = _verify_and_load_session(session_dir)
            if not ok or summary is None:
                self._send_json(
                    HTTPStatus.UNPROCESSABLE_ENTITY,
                    {
                        "error": "Cartridge verification failed",
                        "sha256_verified": False,
                        "details": errors,
                    },
                )
                return

            self._send_json(
                HTTPStatus.OK,
                {
                    "subject_id": subject_id,
                    "session_id": session_id,
                    "sha256_verified": True,
                    "summary": summary,
                    "events": events,
                },
            )
            return

        if raw_path.startswith("/api/cartridge/subject/"):
            subject_raw = raw_path[len("/api/cartridge/subject/") :]
            if "/" in subject_raw:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "Expected /api/cartridge/subject/<subject_id>"},
                )
                return
            try:
                subject_id = _validate_identifier(unquote(subject_raw), "subject_id")
            except ValueError as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return

            profile_path = (srv.autonomy_dir / "subjects" / subject_id / "subject_profile.json").resolve()
            if not profile_path.is_relative_to(srv.autonomy_dir) or not profile_path.is_file():
                self._send_json(
                    HTTPStatus.NOT_FOUND,
                    {"error": f"Subject profile not found: {subject_id}"},
                )
                return

            try:
                profile = json.loads(profile_path.read_text(encoding="utf-8"))
                assert_constitutional_invariants(profile)
            except Exception as exc:
                self._send_json(HTTPStatus.UNPROCESSABLE_ENTITY, {"error": str(exc)})
                return

            self._send_json(HTTPStatus.OK, profile)
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown API endpoint: {raw_path}"})

    def _handle_static(self, raw_path: str) -> None:
        srv: LoopbackHTTPServer = self.server  # type: ignore[assignment]
        decoded = unquote(raw_path)
        if "\x00" in decoded or "\\" in decoded:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid path characters"})
            return

        rel_str = decoded.lstrip("/")
        if rel_str == "":
            rel_str = "index.html"

        rel_parts = Path(rel_str).parts
        if ".." in rel_parts:
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Path traversal rejected"})
            return

        if rel_str.startswith("forms/"):
            form_rel = rel_str[len("forms/") :]
            forms_root = (srv.root_dir / "forms").resolve()
            target = (forms_root / form_rel).resolve()
            if not target.is_relative_to(forms_root):
                self._send_json(HTTPStatus.FORBIDDEN, {"error": "Path outside forms root rejected"})
                return
            if not target.is_file():
                dash_forms_root = (srv.dashboard_dir / "forms").resolve()
                alt_target = (dash_forms_root / form_rel).resolve()
                if alt_target.is_relative_to(dash_forms_root) and alt_target.is_file():
                    target = alt_target
                else:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Form not found: {raw_path}"})
                    return
            ext = target.suffix.lower()
            mime = _EXTRA_MIME_TYPES.get(ext) or mimetypes.guess_type(str(target))[0] or "application/octet-stream"
            self._send_bytes(HTTPStatus.OK, mime, target.read_bytes())
            return

        target = (srv.dashboard_dir / rel_str).resolve()
        if not target.is_relative_to(srv.dashboard_dir):
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Path outside dashboard root rejected"})
            return

        if not target.is_file():
            if rel_str == "favicon.ico":
                self.send_response(int(HTTPStatus.NO_CONTENT))
                self.send_header("Content-Security-Policy", CSP_HEADER)
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Not found: {raw_path}"})
            return

        ext = target.suffix.lower()
        mime = _EXTRA_MIME_TYPES.get(ext) or mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        data = target.read_bytes()
        self._send_bytes(HTTPStatus.OK, mime, data)

    def do_GET(self) -> None:
        parsed = urlsplit(self.path)
        raw_path = parsed.path
        decoded = unquote(raw_path)
        if ".." in raw_path or ".." in decoded:
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Path traversal rejected"})
            return
        if raw_path.startswith("/api/"):
            self._handle_api(raw_path, parsed.query)
        else:
            self._handle_static(raw_path)

    def do_HEAD(self) -> None:
        self.do_GET()


def create_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    root_dir: Path | str | None = None,
) -> LoopbackHTTPServer:
    """Create a loopback-only HTTP server serving dashboard/ and local cartridge APIs."""
    validated_host = validate_loopback_host(host)
    if port < 0 or port > 65535:
        raise ValueError(f"Port must be in [0, 65535], got {port}")
    resolved_root = Path(root_dir).resolve() if root_dir is not None else Path(__file__).resolve().parent
    return LoopbackHTTPServer(
        (validated_host, port),
        Gam1RequestHandler,
        root_dir=resolved_root,
        host_label=validated_host,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="server.py",
        description=(
            "Zoe Swellmark GAM-1 Loopback Web Server "
            "(computational research instrumentation only; 127.0.0.1 only)."
        ),
    )
    parser.add_argument("--host", default="127.0.0.1", help="Loopback bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Bind port (default: 8765, 0 for ephemeral)")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent,
        help="Repository root directory containing dashboard/ and autonomy_data/",
    )
    args = parser.parse_args(argv)
    srv = create_server(host=args.host, port=args.port, root_dir=args.root)
    bound_host, bound_port = srv.server_address[0], srv.server_address[1]
    print(f"[GAM-1] Serving loopback dashboard on http://{bound_host}:{bound_port}/")
    print(f"[GAM-1] {CONSTITUTIONAL_FRAMING.disclaimer}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n[GAM-1] Shutting down loopback server.")
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
