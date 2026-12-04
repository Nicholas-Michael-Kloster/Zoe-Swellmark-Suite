"""Loopback-only local Python HTTP server with strict DoS and validation guards."""

from __future__ import annotations

from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
import socket
from typing import Any, Mapping
from urllib.parse import urlparse

from .backends import SUPPORTED_OFFLINE_PROFILES
from .draughts import run_draughts_arena, step_human_vs_agent
from .master_engine import evaluate_resonance_trajectory, solve_capped_tsallis
from .studio_builder import DEFAULT_STUDIO_PROFILES, build_studio_data
from .types import LENS_ORDER, constitutional_metadata
from .worlds import BIO_MODES, compare_profiles_across_worlds

ALLOWED_LOOPBACK_HOSTS: frozenset[str] = frozenset({"127.0.0.1", "localhost", "::1"})
MAX_BODY_BYTES: int = 65536


def _validate_loopback_host(host: str) -> str:
    clean = str(host).strip()
    if clean not in ALLOWED_LOOPBACK_HOSTS:
        raise ValueError(
            f"Server host must be strictly loopback ({sorted(ALLOWED_LOOPBACK_HOSTS)}), got {host!r}"
        )
    return clean


def _validate_int_range(
    value: Any,
    name: str,
    *,
    min_val: int,
    max_val: int,
) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer in [{min_val}, {max_val}], got {value!r}")
    if value < min_val or value > max_val:
        raise ValueError(f"{name} must be in [{min_val}, {max_val}], got {value!r}")
    return int(value)


def _validate_float_range(
    value: Any,
    name: str,
    *,
    min_val: float,
    max_val: float,
    min_exclusive: bool = False,
) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number, got {value!r}")
    fval = float(value)
    if not math.isfinite(fval):
        raise ValueError(f"{name} must be finite, got {value!r}")
    if min_exclusive:
        if fval <= min_val or fval > max_val:
            raise ValueError(f"{name} must lie in ({min_val}, {max_val}], got {fval!r}")
    else:
        if fval < min_val or fval > max_val:
            raise ValueError(f"{name} must lie in [{min_val}, {max_val}], got {fval!r}")
    return fval


class _BodyTooLargeError(Exception):
    pass


class _BadRequestError(Exception):
    pass


def _reject_json_constant(value: str) -> Any:
    raise ValueError(f"Non-standard JSON constant {value!r} is not allowed")


class ArenaHTTPServer(ThreadingHTTPServer):
    """Loopback-only ThreadingHTTPServer holding cached studio payload."""

    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        server_address: tuple[str, int],
        RequestHandlerClass: type[ArenaHTTPRequestHandler],
        *,
        studio_directory: Path,
        studio_data: Mapping[str, Any] | None = None,
    ) -> None:
        host = _validate_loopback_host(server_address[0])
        if ":" in host:
            self.address_family = socket.AF_INET6
        else:
            self.address_family = socket.AF_INET
        self.studio_directory = studio_directory
        self._cached_data: dict[str, Any] | None = (
            dict(studio_data) if studio_data is not None else None
        )
        super().__init__((host, int(server_address[1])), RequestHandlerClass)

    def get_studio_data(self) -> dict[str, Any]:
        if self._cached_data is not None:
            return self._cached_data
        data_file = self.studio_directory / "data.json"
        if data_file.is_file():
            try:
                loaded = json.loads(data_file.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    self._cached_data = loaded
                    return loaded
            except (OSError, json.JSONDecodeError):
                pass
        built = build_studio_data()
        self._cached_data = built
        return built


class ArenaHTTPRequestHandler(SimpleHTTPRequestHandler):
    """Static studio server + JSON API endpoints with adversarial input guards."""

    server: ArenaHTTPServer

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        directory = str(kwargs.pop("directory", "."))
        super().__init__(*args, directory=directory, **kwargs)

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_json(self, status: int, payload: Mapping[str, Any]) -> None:
        body = json.dumps(dict(payload), allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_dict(self) -> dict[str, Any]:
        raw_cl = self.headers.get("Content-Length")
        if raw_cl is None:
            self.close_connection = True
            raise _BadRequestError("Missing Content-Length header")
        try:
            content_len = int(raw_cl.strip())
        except ValueError as exc:
            self.close_connection = True
            raise _BadRequestError(f"Invalid Content-Length header: {raw_cl!r}") from exc
        if content_len < 0:
            self.close_connection = True
            raise _BadRequestError(f"Negative Content-Length header: {content_len}")
        if content_len > MAX_BODY_BYTES:
            self.close_connection = True
            raise _BodyTooLargeError(
                f"Content-Length {content_len} exceeds MAX_BODY_BYTES ({MAX_BODY_BYTES})"
            )
        raw_body = self.rfile.read(content_len) if content_len > 0 else b""
        if len(raw_body) > MAX_BODY_BYTES:
            self.close_connection = True
            raise _BodyTooLargeError(
                f"Request body exceeds MAX_BODY_BYTES ({MAX_BODY_BYTES})"
            )
        if len(raw_body) != content_len:
            raise _BadRequestError("Incomplete request body")
        try:
            text = raw_body.decode("utf-8")
            parsed = json.loads(text, parse_constant=_reject_json_constant)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            raise _BadRequestError(f"Malformed JSON request body: {exc}") from exc
        if not isinstance(parsed, dict):
            raise _BadRequestError("JSON request body must be a JSON object")
        return parsed

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/favicon.ico":
            self.send_response(HTTPStatus.NO_CONTENT)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if path == "/api/data":
            try:
                data = self.server.get_studio_data()
                self._send_json(HTTPStatus.OK, data)
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return
        if path.startswith("/api/"):
            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown API endpoint: {path}"})
            return
        super().do_GET()

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if not path.startswith("/api/"):
            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown POST path: {path}"})
            return

        try:
            body = self._read_json_dict()
            if path == "/api/run-worlds":
                result = self._handle_run_worlds(body)
            elif path == "/api/run-draughts":
                result = self._handle_run_draughts(body)
            elif path == "/api/eval-resonance":
                result = self._handle_eval_resonance(body)
            elif path == "/api/draughts-step":
                result = self._handle_draughts_step(body)
            else:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown API endpoint: {path}"})
                return
            self._send_json(HTTPStatus.OK, result)
        except _BodyTooLargeError as exc:
            self._send_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": str(exc)})
        except (_BadRequestError, ValueError, TypeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": f"Request failed: {exc}"})

    def _handle_run_worlds(self, body: dict[str, Any]) -> dict[str, Any]:
        seed = _validate_int_range(body.get("seed", 42), "seed", min_val=0, max_val=10_000_000)
        lens = str(body.get("lens", "luxury")).strip().lower()
        if lens not in LENS_ORDER:
            raise ValueError(f"lens must be one of {LENS_ORDER}, got {lens!r}")
        bio_mode = str(body.get("bio_mode", "gait")).strip().lower()
        if bio_mode not in BIO_MODES:
            raise ValueError(f"bio_mode must be one of {BIO_MODES}, got {bio_mode!r}")

        raw_profiles = body.get("profiles")
        if raw_profiles is None:
            profiles = list(DEFAULT_STUDIO_PROFILES)
        else:
            if not isinstance(raw_profiles, list) or not raw_profiles or len(raw_profiles) > 10:
                raise ValueError("profiles must be a non-empty list of 1..10 profile names")
            profiles = []
            for item in raw_profiles:
                p_name = str(item).strip().lower()
                if p_name not in SUPPORTED_OFFLINE_PROFILES:
                    raise ValueError(
                        f"Unknown profile {item!r}; expected one of {SUPPORTED_OFFLINE_PROFILES}"
                    )
                profiles.append(p_name)

        return compare_profiles_across_worlds(
            profiles=profiles,
            lens=lens,
            seed=seed,
            bio_mode=bio_mode,
            n_events=24,
        )

    def _handle_run_draughts(self, body: dict[str, Any]) -> dict[str, Any]:
        matches = _validate_int_range(body.get("matches", 4), "matches", min_val=1, max_val=12)
        max_plies = _validate_int_range(
            body.get("max_plies", 160), "max_plies", min_val=1, max_val=200
        )
        depth = _validate_int_range(body.get("depth", 3), "depth", min_val=1, max_val=4)
        seed = _validate_int_range(body.get("seed", 42), "seed", min_val=0, max_val=10_000_000)
        report = run_draughts_arena(
            matches=matches,
            depth=depth,
            max_plies=max_plies,
            seed=seed,
        )
        payload = report.to_dict()
        payload["constitutional"] = constitutional_metadata(
            domain_note="strategy_game_autonomy_evaluation_non_clinical"
        )
        return payload

    def _handle_eval_resonance(self, body: dict[str, Any]) -> dict[str, Any]:
        text = body.get("text")
        if not isinstance(text, str):
            raise ValueError("text must be a string")
        if len(text) < 1 or len(text) > 4096 or not text.strip():
            raise ValueError("text must be non-empty with length in [1, 4096]")

        alpha = _validate_float_range(
            body.get("alpha", 1.75), "alpha", min_val=1.0, max_val=10.0, min_exclusive=True
        )
        lam = _validate_float_range(
            body.get("lam", 0.35), "lam", min_val=0.0, max_val=100.0
        )
        seed = _validate_int_range(body.get("seed", 42), "seed", min_val=0, max_val=10_000_000)

        raw_q = body.get("Q")
        q_vec: list[float] | None = None
        if raw_q is not None:
            if not isinstance(raw_q, list) or len(raw_q) < 2 or len(raw_q) > 256:
                raise ValueError("Q must be a list of 2..256 finite numbers")
            q_vec = []
            for idx, val in enumerate(raw_q):
                if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(float(val)):
                    raise ValueError(f"Q[{idx}] must be a finite real number, got {val!r}")
                q_vec.append(float(val))
            min_tau_max = 1.0 / len(q_vec)
        else:
            min_tau_max = 1.0 / 16.0

        tau_max = _validate_float_range(
            body.get("tau_max", 0.35),
            "tau_max",
            min_val=min_tau_max - 1e-12,
            max_val=1.0,
        )
        if tau_max < min_tau_max - 1e-12:
            raise ValueError(f"tau_max must be >= 1/|Q| ({min_tau_max:.4f}), got {tau_max}")
        tau_max = max(min_tau_max, min(1.0, tau_max))

        report = evaluate_resonance_trajectory(
            text=text,
            q_init=q_vec,
            alpha=alpha,
            lam=lam,
            tau_max=tau_max,
            seed=seed,
        )
        payload = report.to_dict()
        if q_vec is not None:
            payload["policy_result"] = solve_capped_tsallis(
                q_vec,
                alpha=alpha,
                lam=lam,
                tau_max=tau_max,
            ).to_dict()
        return payload

    def _handle_draughts_step(self, body: dict[str, Any]) -> dict[str, Any]:
        move_notation = body.get("move_notation")
        if not isinstance(move_notation, str) or not move_notation.strip():
            raise ValueError("move_notation must be a non-empty string")
        agent = str(body.get("agent", "B"))
        if agent not in ("A", "B"):
            raise ValueError(f"agent must be 'A' or 'B', got {agent!r}")
        depth = _validate_int_range(body.get("depth", 3), "depth", min_val=1, max_val=4)
        max_plies = _validate_int_range(
            body.get("max_plies", 160), "max_plies", min_val=1, max_val=200
        )
        seed = _validate_int_range(body.get("seed", 42), "seed", min_val=0, max_val=10_000_000)
        board_state = body.get("board", body.get("board_state"))
        return step_human_vs_agent(
            board_state,
            move_notation.strip(),
            agent=agent,
            depth=depth,
            max_plies=max_plies,
            seed=seed,
        )


def create_server(
    directory: str | Path = "studio",
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    studio_data: Mapping[str, Any] | None = None,
) -> ArenaHTTPServer:
    """Create a loopback-only HTTP server serving static studio files and JSON API endpoints."""
    clean_host = _validate_loopback_host(host)
    if isinstance(port, bool) or not isinstance(port, int) or port < 0 or port > 65535:
        raise ValueError(f"port must lie in [0, 65535], got {port!r}")
    serve_path = Path(directory).resolve()
    if not serve_path.is_dir():
        raise FileNotFoundError(f"Studio directory does not exist: {serve_path}")

    def handler_factory(*args: Any, **kwargs: Any) -> ArenaHTTPRequestHandler:
        kwargs["directory"] = str(serve_path)
        return ArenaHTTPRequestHandler(*args, **kwargs)

    return ArenaHTTPServer(
        (clean_host, int(port)),
        handler_factory,  # type: ignore[arg-type]
        studio_directory=serve_path,
        studio_data=studio_data,
    )


def serve_studio(
    directory: str | Path = "studio",
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    studio_data: Mapping[str, Any] | None = None,
) -> None:
    """Run loopback HTTP server until interrupted."""
    server = create_server(directory, host=host, port=port, studio_data=studio_data)
    print(f"Serving {Path(directory).resolve()} at http://{host}:{server.server_port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
