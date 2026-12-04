"""Loopback-only ThreadingHTTPServer, strict CSP 'self' headers, and JSON API for zoe_studio."""
from __future__ import annotations

import base64
import binascii
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import socket
from typing import Any
from urllib.parse import unquote, urlparse

from .constants import ALLOWED_BIND_HOSTS, CONSTITUTIONAL_INVARIANTS
from .creative_director import review_studio_state
from .engine import StudioEngine

MAX_BODY_BYTES = 10 * 1024 * 1024  # 10 MiB bounded payload limit for local base64 images
STATIC_DIR = Path(__file__).resolve().parent / "static"

CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data: blob:; "
    "media-src 'self' blob:; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)


def _assert_loopback_host(host: str) -> str:
    """Enforce strictly loopback-only bind addresses."""
    normalized = str(host or "").strip()
    if normalized not in ALLOWED_BIND_HOSTS:
        raise ValueError(
            f"Refusing non-loopback bind host {host!r}; allowed hosts: {sorted(ALLOWED_BIND_HOSTS)}"
        )
    return normalized


def _reject_json_constant(token: str) -> Any:
    raise ValueError(f"Non-standard JSON numeric constant {token!r} is forbidden")


def _strict_json_loads(raw_bytes: bytes) -> Any:
    text = raw_bytes.decode("utf-8")
    if not text.strip():
        return {}
    return json.loads(text, parse_constant=_reject_json_constant)


def _strict_json_dumps(payload: Any) -> bytes:
    return json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")


def _decode_base64_image(raw_value: str) -> bytes:
    val = str(raw_value or "").strip()
    if not val:
        raise ValueError("Empty base64 image payload")
    if val.startswith("data:"):
        if ";base64," not in val:
            raise ValueError("Data URL must be base64-encoded")
        _, val = val.split(";base64,", 1)
    try:
        decoded = base64.b64decode(val, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError(f"Invalid base64 image payload: {exc}") from exc
    if not decoded:
        raise ValueError("Decoded image payload is empty")
    return decoded


class StudioHTTPServer(ThreadingHTTPServer):
    """Loopback ThreadingHTTPServer holding a shared StudioEngine reference."""

    allow_reuse_address = True
    daemon_threads = True

    def __init__(
        self,
        server_address: tuple[str, int],
        RequestHandlerClass: type[BaseHTTPRequestHandler],
        engine: StudioEngine,
        owns_engine: bool = False,
    ) -> None:
        host = _assert_loopback_host(server_address[0])
        if host == "::1":
            self.address_family = socket.AF_INET6
        else:
            self.address_family = socket.AF_INET
        self.engine = engine
        self._owns_engine = owns_engine
        super().__init__((host, int(server_address[1])), RequestHandlerClass)

    def server_close(self) -> None:
        try:
            super().server_close()
        finally:
            if self._owns_engine:
                self.engine.close()


class StudioRequestHandler(BaseHTTPRequestHandler):
    """HTTP handler for Zoe Studio static SPA and local JSON/artifact API."""

    protocol_version = "HTTP/1.1"
    server: StudioHTTPServer

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A003
        # Silence noisy default stderr logging during automated tests
        return

    def _send_security_headers(self, is_api: bool = False) -> None:
        self.send_header("Content-Security-Policy", CSP_POLICY)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        if is_api:
            self.send_header("Cache-Control", "no-store")
        else:
            self.send_header("Cache-Control", "no-cache")

    def _send_bytes(
        self,
        status: int,
        content_type: str,
        data: bytes,
        is_api: bool = False,
        close_connection: bool = False,
    ) -> None:
        self.send_response(status)
        self._send_security_headers(is_api=is_api)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        if close_connection:
            self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, status: int, payload: Any, close_connection: bool = False) -> None:
        body = _strict_json_dumps(payload)
        self._send_bytes(
            status,
            "application/json; charset=utf-8",
            body,
            is_api=True,
            close_connection=close_connection,
        )

    def _send_error_json(self, status: int, message: str, close_connection: bool = False) -> None:
        self._send_json(
            status,
            {
                "ok": False,
                "error": str(message),
                "constitutional": dict(CONSTITUTIONAL_INVARIANTS),
            },
            close_connection=close_connection,
        )

    def _read_json_body(self) -> dict[str, Any]:
        raw_len = self.headers.get("Content-Length")
        if raw_len is not None:
            try:
                content_len = int(raw_len)
            except ValueError as exc:
                raise ValueError("Invalid Content-Length header") from exc
            if content_len < 0:
                raise ValueError("Negative Content-Length header")
            if content_len > MAX_BODY_BYTES:
                raise OverflowError(f"Request body exceeds MAX_BODY_BYTES ({MAX_BODY_BYTES})")
            raw = self.rfile.read(content_len)
        else:
            raw = b""
        if len(raw) > MAX_BODY_BYTES:
            raise OverflowError(f"Request body exceeds MAX_BODY_BYTES ({MAX_BODY_BYTES})")
        parsed = _strict_json_loads(raw)
        if not isinstance(parsed, dict):
            raise ValueError("JSON request body must be an object")
        return parsed

    def _serve_static_file(self, filename: str, content_type: str) -> None:
        target = (STATIC_DIR / filename).resolve()
        if target.parent != STATIC_DIR.resolve() or not target.is_file():
            self._send_error_json(HTTPStatus.NOT_FOUND, f"Static asset not found: {filename}")
            return
        self._send_bytes(HTTPStatus.OK, content_type, target.read_bytes(), is_api=False)

    def _serve_stored_artifact(self, kind: str, raw_id: str) -> None:
        aid = unquote(raw_id).split(".", 1)[0].strip()
        if not aid:
            self._send_error_json(HTTPStatus.BAD_REQUEST, "Missing artifact id")
            return
        rec = self.server.engine.get_artifact_record(kind, aid)
        if rec is None:
            self._send_error_json(HTTPStatus.NOT_FOUND, f"Artifact not found: {kind}/{aid}")
            return
        mime = str(rec.get("mime_type", "application/octet-stream"))
        if mime.startswith("text/") or mime in ("application/json", "image/svg+xml"):
            if "charset=" not in mime:
                mime = f"{mime}; charset=utf-8"
        self._send_bytes(HTTPStatus.OK, mime, rec["data"], is_api=True)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html"):
            self._serve_static_file("index.html", "text/html; charset=utf-8")
            return
        if path == "/studio.css":
            self._serve_static_file("studio.css", "text/css; charset=utf-8")
            return
        if path == "/studio.js":
            self._serve_static_file("studio.js", "application/javascript; charset=utf-8")
            return
        if path == "/favicon.ico":
            self.send_response(HTTPStatus.NO_CONTENT)
            self._send_security_headers(is_api=False)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        if path == "/api/status":
            self._send_json(HTTPStatus.OK, self.server.engine.get_status())
            return

        if path == "/api/vault":
            self._send_json(
                HTTPStatus.OK,
                {
                    "ok": True,
                    "cards": self.server.engine.list_vault(),
                    "constitutional": dict(CONSTITUTIONAL_INVARIANTS),
                },
            )
            return

        if path == "/api/sequence":
            try:
                seq = self.server.engine.get_sequence()
            except KeyError as exc:
                self._send_error_json(HTTPStatus.NOT_FOUND, str(exc))
                return
            self._send_json(HTTPStatus.OK, {"ok": True, "sequence": seq})
            return

        if path.startswith("/api/plates/") and path.endswith(".png"):
            plate_id = unquote(path[len("/api/plates/") : -len(".png")]).strip()
            try:
                png_bytes = self.server.engine.get_sample_plate_png(plate_id)
            except KeyError as exc:
                self._send_error_json(HTTPStatus.NOT_FOUND, str(exc))
                return
            self._send_bytes(HTTPStatus.OK, "image/png", png_bytes, is_api=True)
            return

        if path.startswith("/api/audio/") and path.endswith(".wav"):
            aid = path[len("/api/audio/") : -len(".wav")]
            self._serve_stored_artifact("audio", aid)
            return

        if path.startswith("/api/render/"):
            aid = path[len("/api/render/") :]
            self._serve_stored_artifact("render", aid)
            return

        if path.startswith("/api/artifacts/"):
            rest = path[len("/api/artifacts/") :]
            parts = rest.split("/", 1)
            if len(parts) != 2 or not parts[0] or not parts[1]:
                self._send_error_json(HTTPStatus.BAD_REQUEST, "Invalid artifact path")
                return
            self._serve_stored_artifact(parts[0], parts[1])
            return

        self._send_error_json(HTTPStatus.NOT_FOUND, f"Unknown route: {path}")

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()
        except OverflowError as exc:
            self.close_connection = True
            self._send_error_json(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                str(exc),
                close_connection=True,
            )
            return
        except (ValueError, UnicodeDecodeError) as exc:
            self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
            return

        if path == "/api/vault/save":
            card = body.get("card") if "card" in body else body
            locked = body.get("locked_invariants")
            try:
                saved = self.server.engine.save_style_card(card, locked_invariants=locked)
            except (ValueError, TypeError, KeyError) as exc:
                self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
                return
            self._send_json(HTTPStatus.OK, {"ok": True, "card": saved})
            return

        if path == "/api/extract":
            plate_id = body.get("plate_id")
            b64 = body.get("image_base64") or body.get("data_url") or body.get("image_data_url")
            title = body.get("title")
            save_to_vault = bool(body.get("save_to_vault", True))
            try:
                image_source = _decode_base64_image(str(b64)) if b64 else None
                card = self.server.engine.extract_aesthetics(
                    image_source=image_source,
                    plate_id=str(plate_id) if (plate_id and image_source is None) else None,
                    title=str(title) if title else None,
                    save_to_vault=save_to_vault,
                )
            except (ValueError, KeyError, TypeError, OSError) as exc:
                self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
                return
            self._send_json(HTTPStatus.OK, {"ok": True, "card": card})
            return

        if path == "/api/sequence/update":
            updates = body.get("updates") if isinstance(body.get("updates"), dict) else body
            seq_id = body.get("sequence_id")
            try:
                seq = self.server.engine.update_sequence(updates, sequence_id=seq_id)
            except (ValueError, KeyError, TypeError) as exc:
                self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
                return
            self._send_json(HTTPStatus.OK, {"ok": True, "sequence": seq})
            return

        if path == "/api/director/review":
            try:
                eng = self.server.engine
                seq_id = body.get("sequence_id")
                seq = body.get("sequence")
                if seq is None:
                    seq = eng.get_sequence(seq_id)

                card = body.get("style_card")
                if card is None:
                    cid = body.get("style_card_id") or (seq or {}).get("primary_style_card_id")
                    with eng.lock:
                        card = eng.vault.get_card(str(cid))

                shot = body.get("shot")
                if shot is None and isinstance(seq, dict):
                    shots = seq.get("shots") or []
                    sid = body.get("shot_id")
                    if sid:
                        shot = next((s for s in shots if s.get("shot_id") == sid), None)
                    if shot is None and shots:
                        shot = shots[0]

                ui_metrics = body.get("ui_metrics") if isinstance(body.get("ui_metrics"), dict) else None
                brief = body.get("brief") if isinstance(body.get("brief"), dict) else None
                goal = str(body.get("goal") or "")
                stage = str(body.get("stage") or "polish")
                density_mode = str(body.get("density_mode") or "luxury")
                section_type = str(body.get("section_type") or "screen")
                copy_payload = body.get("copy_payload") if isinstance(body.get("copy_payload"), dict) else None
                review = review_studio_state(
                    style_card=card,
                    shot=shot,
                    sequence=seq,
                    ui_metrics=ui_metrics,
                    goal=goal,
                    stage=stage,
                    brief=brief,
                    density_mode=density_mode,
                    section_type=section_type,
                    copy_payload=copy_payload,
                )
            except (ValueError, KeyError, TypeError) as exc:
                self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
                return
            self._send_json(HTTPStatus.OK, {"ok": True, "review": review})
            return

        if path == "/api/render":
            adapter_id = str(body.get("adapter_id") or "svg-folio").strip()
            seq_id = body.get("sequence_id")
            try:
                result = self.server.engine.run_adapter(adapter_id=adapter_id, sequence_id=seq_id)
            except KeyError as exc:
                self._send_error_json(HTTPStatus.NOT_FOUND, str(exc))
                return
            except (ValueError, TypeError) as exc:
                self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
                return
            status = HTTPStatus.OK if result.get("ok") else HTTPStatus.BAD_REQUEST
            self._send_json(status, result)
            return

        if path == "/api/audio/render":
            try:
                seq_id = body.get("sequence_id")
                mood = body.get("mood")
                stereo = bool(body.get("stereo", False))
                raw_sr = body.get("sample_rate", 22050)
                if isinstance(raw_sr, bool) or not isinstance(raw_sr, int):
                    raise ValueError(f"sample_rate must be an integer, got {raw_sr!r}")
                sample_rate = int(raw_sr)
                manifest = self.server.engine.render_audio(
                    sequence_id=seq_id,
                    mood=str(mood) if mood else None,
                    stereo=stereo,
                    sample_rate=sample_rate,
                )
            except (ValueError, KeyError, TypeError) as exc:
                self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
                return
            self._send_json(HTTPStatus.OK, {"ok": True, "audio": manifest, **manifest})
            return

        self._send_error_json(HTTPStatus.NOT_FOUND, f"Unknown API endpoint: {path}")


def create_studio_server(
    host: str = "127.0.0.1",
    port: int = 8780,
    state_dir: str | Path | None = None,
    engine: StudioEngine | None = None,
) -> StudioHTTPServer:
    """Create a loopback-enforced StudioHTTPServer instance without starting its loop."""
    safe_host = _assert_loopback_host(host)
    owns_engine = engine is None
    eff_engine = engine if engine is not None else StudioEngine(state_dir=state_dir)
    return StudioHTTPServer(
        (safe_host, int(port)),
        StudioRequestHandler,
        engine=eff_engine,
        owns_engine=owns_engine,
    )


def serve_studio(
    host: str = "127.0.0.1",
    port: int = 8780,
    state_dir: str | Path | None = None,
    engine: StudioEngine | None = None,
) -> None:
    """Start the blocking loopback HTTP server for Zoe Creative Renaissance Studio."""
    srv = create_studio_server(host=host, port=port, state_dir=state_dir, engine=engine)
    bound_host, bound_port = srv.server_address[:2]
    print(f"Zoe Creative Renaissance Studio listening on http://{bound_host}:{bound_port}/")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
