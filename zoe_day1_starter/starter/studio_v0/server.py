#!/usr/bin/env python3
"""Zero-dependency Python stdlib server for Zoe Studio v0.

9-Sister Council routing: Lead Tosi (1, -1) + Support Lumen (-1, 0).
Enforces strict loopback binding, strict CSP 'self'/'none' headers,
path containment under static/, and exact parity with the C++17 zoe_kernel.
"""

from __future__ import annotations

import argparse
import base64
import csv
import ipaddress
import json
import math
import socket
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Iterable, Sequence
from urllib.parse import unquote, urlparse

STUDIO_DIR = Path(__file__).resolve().parent
STATIC_DIR = (STUDIO_DIR / "static").resolve()
STARTER_DIR = STUDIO_DIR.parent
DEFAULT_PTEST_PATH = STARTER_DIR / "out" / "ptest.p8"
DEFAULT_GAIT_CSV_PATH = STARTER_DIR / "data" / "sample_gait.csv"

MAX_BODY_BYTES = 1048576  # 1 MiB
MAX_P8_ITEMS = 65535

CANONICAL_P_VALUES: tuple[float, ...] = (
    0.2,
    0.4,
    0.5,
    0.65,
    0.7,
    0.8,
    0.9,
    0.1,
    0.6,
    0.75,
)

CSP_POLICY = (
    "default-src 'none'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data:; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "base-uri 'none'; "
    "form-action 'none'"
)

CONSTITUTION_FLAGS: dict[str, bool] = {
    "advisory_only": True,
    "clinical_action_authorized": False,
    "cure_claim": False,
    "wet_lab_validation_required": True,
    "sentience_claimed": False,
    "zoe_clone_claimed": False,
    "l5_agi_qualified": False,
}


def default_taus() -> list[float]:
    """Return the exact 21-point threshold grid i / 20.0 for i = 0..20."""
    return [i / 20.0 for i in range(21)]


def _validate_finite_float(value: Any, *, require_unit_range: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("All p_values must be finite numbers (booleans rejected).")
    fval = float(value)
    if not math.isfinite(fval):
        raise ValueError("All p_values must be finite numbers (NaN/Inf rejected).")
    if require_unit_range and (fval < 0.0 or fval > 1.0):
        raise ValueError("All p_values must lie within [0.0, 1.0].")
    return fval


def zoe_autonomy_kernel(
    p_values: Sequence[float],
    taus: Sequence[float] | None = None,
) -> dict[str, Any]:
    """Compute exact A_tau(p), K_uniform, and named zone coverages."""
    if p_values is None:
        raise ValueError("p_values must be non-empty.")
    raw_list = list(p_values)
    if not raw_list:
        raise ValueError("p_values must contain at least one value.")

    clamped_p: list[float] = []
    for item in raw_list:
        fval = _validate_finite_float(item, require_unit_range=False)
        clamped_p.append(min(1.0, max(0.0, fval)))

    if taus is None:
        tau_grid = default_taus()
    else:
        tau_grid = [_validate_finite_float(t, require_unit_range=False) for t in taus]
        if not tau_grid:
            raise ValueError("taus must not be empty.")
        for idx in range(1, len(tau_grid)):
            if tau_grid[idx] < tau_grid[idx - 1]:
                raise ValueError("taus must be in ascending order.")

    n = len(clamped_p)
    mean_p = sum(clamped_p) / n

    a_tau: list[float] = []
    for tau in tau_grid:
        count = sum(1 for p in clamped_p if p > tau)
        a_tau.append(count / n)

    if len(tau_grid) < 2:
        k_uniform = a_tau[0] if len(tau_grid) == 1 else 0.0
    else:
        k_uniform = 0.0
        for j in range(len(tau_grid) - 1):
            width = tau_grid[j + 1] - tau_grid[j]
            k_uniform += 0.5 * (a_tau[j] + a_tau[j + 1]) * width

    a_safe = sum(1 for p in clamped_p if p > 0.50) / n
    a_good = sum(1 for p in clamped_p if p > 0.70) / n
    a_very_good = sum(1 for p in clamped_p if p > 0.85) / n

    return {
        "n": n,
        "mean_p": round(mean_p, 14),
        "k_uniform": round(k_uniform, 14),
        "taus": tau_grid,
        "a_tau": a_tau,
        "a_safe": a_safe,
        "a_good": a_good,
        "a_very_good": a_very_good,
        "safe_pct": round(a_safe * 100.0, 2),
        "good_pct": round(a_good * 100.0, 2),
        "very_good_pct": round(a_very_good * 100.0, 2),
        "p_values": clamped_p,
    }


def encode_p8(p_values: Sequence[float]) -> bytes:
    """Encode p_values into .P8 binary using round-half-away-from-zero."""
    raw_list = list(p_values)
    n = len(raw_list)
    if n == 0:
        raise ValueError("Cannot encode empty p_values into .P8.")
    if n > MAX_P8_ITEMS:
        raise ValueError(f"Cannot encode more than {MAX_P8_ITEMS} values into .P8.")

    payload = bytearray(2 + n)
    payload[0] = n & 0xFF
    payload[1] = (n >> 8) & 0xFF

    for idx, item in enumerate(raw_list):
        fval = _validate_finite_float(item, require_unit_range=False)
        clamped = min(1.0, max(0.0, fval))
        # Round-half-away-from-zero (matches C++ std::lround and JS Math.round)
        q = int(math.floor(clamped * 255.0 + 0.5))
        if q < 0:
            q = 0
        elif q > 255:
            q = 255
        payload[2 + idx] = q

    return bytes(payload)


def decode_p8(raw_bytes: bytes) -> list[float]:
    """Decode .P8 binary bytes into unit-interval floats."""
    if not isinstance(raw_bytes, (bytes, bytearray)):
        raise ValueError(".P8 payload must be raw bytes.")
    data = bytes(raw_bytes)
    if len(data) < 2:
        raise ValueError("Truncated .P8 buffer: fewer than 2 header bytes.")
    n = data[0] | (data[1] << 8)
    if n == 0:
        raise ValueError("Invalid .P8 header: N must be at least 1.")
    expected_len = 2 + n
    if len(data) != expected_len:
        raise ValueError(
            f"Malformed .P8 length: header declares N={n} ({expected_len} bytes), got {len(data)}."
        )
    return [b / 255.0 for b in data[2:]]


def build_narrative(summary: dict[str, Any], *, quantized: bool) -> dict[str, str]:
    """Compose Zoe's 3-beat collaborative narrative (Observe / Interpret / Invite)."""
    n = int(summary["n"])
    mean_p = float(summary["mean_p"])
    safe_pct = float(summary["safe_pct"])
    good_pct = float(summary["good_pct"])
    very_good_pct = float(summary["very_good_pct"])
    k_uniform = float(summary["k_uniform"])
    mode_label = "8-bit .P8 readback" if quantized else "64-bit float view"

    observe = (
        f"Across {n} recorded movement episodes ({mode_label}), we see "
        f"{safe_pct:.1f}% above the safe 0.50 floor, {good_pct:.1f}% in the good "
        f"zone above 0.70, and {very_good_pct:.1f}% reaching very good above 0.85."
    )
    interpret = (
        f"Together our mean score sits at {mean_p:.3f} with a uniform autonomy "
        f"integral K_uniform = {k_uniform:.3f}, showing where steady control holds "
        f"and where quantization or fatigue nudges borderline steps."
    )
    invite = (
        "Let us look at the borderline episodes side by side and ask how that "
        "felt before we decide what small next step to test together."
    )
    return {
        "observe": observe,
        "interpret": interpret,
        "invite": invite,
    }


def analyze_p8_bytes(
    raw_bytes: bytes,
    *,
    source: str = "p8_bytes",
) -> dict[str, Any]:
    """Decode raw .P8 bytes and return the full kernel + constitution payload."""
    decoded = decode_p8(raw_bytes)
    kernel = zoe_autonomy_kernel(decoded)
    p8_hex = bytes(raw_bytes).hex().upper()
    result: dict[str, Any] = {
        "source": source,
        "quantized": True,
        **kernel,
        "p8_hex": p8_hex,
        "narrative": build_narrative(kernel, quantized=True),
        "constitution": dict(CONSTITUTION_FLAGS),
    }
    return result


def analyze_p_values(
    p_values: Sequence[float],
    *,
    source: str = "p_values",
) -> dict[str, Any]:
    """Validate unit-range floats, run float kernel, and include .P8 roundtrip."""
    raw_list = list(p_values)
    if not raw_list:
        raise ValueError("p_values must contain at least one number.")
    if len(raw_list) > MAX_P8_ITEMS:
        raise ValueError(f"p_values cannot exceed {MAX_P8_ITEMS} entries.")
    validated = [_validate_finite_float(v, require_unit_range=True) for v in raw_list]

    float_kernel = zoe_autonomy_kernel(validated)
    p8_bytes = encode_p8(validated)
    p8_decoded = decode_p8(p8_bytes)
    p8_kernel = zoe_autonomy_kernel(p8_decoded)

    p8_summary: dict[str, Any] = {
        "source": f"{source}_p8_roundtrip",
        "quantized": True,
        **p8_kernel,
        "p8_hex": p8_bytes.hex().upper(),
    }

    return {
        "source": source,
        "quantized": False,
        **float_kernel,
        "p8_hex": p8_bytes.hex().upper(),
        "p8_quantized_summary": p8_summary,
        "narrative": build_narrative(float_kernel, quantized=False),
        "constitution": dict(CONSTITUTION_FLAGS),
    }


def parse_gait_csv(csv_path: Path) -> dict[str, Any] | None:
    """Parse sample_gait.csv using the canonical KneeGaitCycle normalization formula."""
    if not csv_path.is_file():
        return None

    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        rows = [
            [cell.strip() for cell in row]
            for row in reader
            if any(cell.strip() for cell in row)
        ]

    if len(rows) < 2:
        raise ValueError("Gait CSV must include a header and at least one data row.")

    headers = [h.lower() for h in rows[0]]
    header_idx = {name: idx for idx, name in enumerate(headers)}
    required = ("knee_flex_deg", "symmetry", "comfort", "smoothness")

    p_scores: list[float] = []
    if all(col in header_idx for col in required):
        for row in rows[1:]:
            flex = _validate_finite_float(float(row[header_idx["knee_flex_deg"]]))
            sym = _validate_finite_float(float(row[header_idx["symmetry"]]))
            comf = _validate_finite_float(float(row[header_idx["comfort"]]))
            smth = _validate_finite_float(float(row[header_idx["smoothness"]]))

            rom_norm = min(1.0, max(0.0, flex / 65.0))
            sym_norm = min(1.0, max(0.0, sym))
            comf_norm = min(1.0, max(0.0, comf))
            smth_norm = min(1.0, max(0.0, smth))
            p_cycle = min(
                1.0,
                max(
                    0.0,
                    0.30 * rom_norm
                    + 0.30 * sym_norm
                    + 0.25 * comf_norm
                    + 0.15 * smth_norm,
                ),
            )
            p_scores.append(p_cycle)
    else:
        raise ValueError("Gait CSV missing required KneeGaitCycle columns.")

    return analyze_p_values(p_scores, source=csv_path.name)


def build_demo_summary(
    ptest_path: Path = DEFAULT_PTEST_PATH,
    gait_csv_path: Path = DEFAULT_GAIT_CSV_PATH,
) -> dict[str, Any]:
    """Build the full /api/demo/summary payload."""
    if ptest_path.is_file():
        p8_bytes = ptest_path.read_bytes()
        source_label = "starter/out/ptest.p8"
    else:
        p8_bytes = encode_p8(CANONICAL_P_VALUES)
        source_label = "canonical_p8_memory"

    primary = analyze_p8_bytes(p8_bytes, source=source_label)
    canonical_float = zoe_autonomy_kernel(CANONICAL_P_VALUES)
    canonical_float_summary: dict[str, Any] = {
        "source": "canonical_float",
        "quantized": False,
        **canonical_float,
        "p8_hex": encode_p8(CANONICAL_P_VALUES).hex().upper(),
    }

    gait_summary: dict[str, Any] | None = None
    if gait_csv_path.is_file():
        gait_summary = parse_gait_csv(gait_csv_path)

    primary["canonical_float_summary"] = canonical_float_summary
    primary["gait_summary"] = gait_summary
    return primary


def validate_loopback_host(host: str) -> tuple[str, int]:
    """Validate that host is strictly loopback; return (normalized_host, socket_family)."""
    if not isinstance(host, str) or not host.strip():
        raise ValueError("Host must be a non-empty loopback address.")
    cleaned = host.strip()
    if cleaned.lower() == "localhost":
        return "127.0.0.1", socket.AF_INET

    if cleaned.startswith("[") and cleaned.endswith("]"):
        cleaned = cleaned[1:-1]

    try:
        addr = ipaddress.ip_address(cleaned)
    except ValueError as exc:
        raise ValueError(
            f"Refusing non-loopback host {host!r}: only 127.0.0.1, localhost, or ::1 allowed."
        ) from exc

    if not addr.is_loopback:
        raise ValueError(
            f"Refusing non-loopback host {host!r}: only loopback addresses are permitted."
        )

    family = socket.AF_INET6 if addr.version == 6 else socket.AF_INET
    return str(addr), family


def _safe_static_path(rel_path: str) -> Path | None:
    decoded = unquote(rel_path).lstrip("/")
    if not decoded or decoded.endswith("/"):
        return None
    candidate = (STATIC_DIR / decoded).resolve()
    try:
        candidate.relative_to(STATIC_DIR)
    except ValueError:
        return None
    if not candidate.is_file():
        return None
    return candidate


def _guess_mime(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".html":
        return "text/html; charset=utf-8"
    if suffix == ".css":
        return "text/css; charset=utf-8"
    if suffix == ".js":
        return "application/javascript; charset=utf-8"
    if suffix == ".json":
        return "application/json; charset=utf-8"
    if suffix == ".svg":
        return "image/svg+xml"
    if suffix == ".png":
        return "image/png"
    return "application/octet-stream"


class ZoeStudioHandler(BaseHTTPRequestHandler):
    """Strict CSP, loopback-only HTTP handler for Zoe Studio v0."""

    server_version = "ZoeStudioV0/1.0"
    sys_version = ""

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        # Quiet clean logging without emitting sensitive payloads.
        return

    def _send_security_headers(self, *, is_api: bool = False) -> None:
        self.send_header("Content-Security-Policy", CSP_POLICY)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        if is_api:
            self.send_header("Cache-Control", "no-store")

    def _send_bytes(
        self,
        status: int,
        content_type: str,
        body: bytes,
        *,
        is_api: bool = False,
    ) -> None:
        self.send_response(status)
        self._send_security_headers(is_api=is_api)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        encoded = json.dumps(payload, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        self._send_bytes(status, "application/json; charset=utf-8", encoded, is_api=True)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        route = parsed.path

        if route == "/favicon.ico":
            self.send_response(HTTPStatus.NO_CONTENT)
            self._send_security_headers(is_api=False)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        if route == "/":
            target = _safe_static_path("index.html")
            if target is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Static index.html missing."})
                return
            self._send_bytes(HTTPStatus.OK, _guess_mime(target), target.read_bytes())
            return

        if route in ("/styles.css", "/app.js"):
            target = _safe_static_path(route.lstrip("/"))
            if target is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Static asset not found."})
                return
            self._send_bytes(HTTPStatus.OK, _guess_mime(target), target.read_bytes())
            return

        if route.startswith("/static/"):
            sub = route[len("/static/") :]
            target = _safe_static_path(sub)
            if target is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Static asset not found."})
                return
            self._send_bytes(HTTPStatus.OK, _guess_mime(target), target.read_bytes())
            return

        if route == "/api/demo/summary":
            try:
                summary = build_demo_summary()
            except Exception as exc:  # pragma: no cover - defensive runtime guard
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
                return
            self._send_json(HTTPStatus.OK, summary)
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/api/p8/analyze":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})
            return

        raw_cl = self.headers.get("Content-Length")
        if raw_cl is None:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Missing Content-Length header."})
            return
        try:
            content_length = int(raw_cl.strip())
        except ValueError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid Content-Length header."})
            return
        if content_length < 0:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Negative Content-Length header."})
            return
        if content_length > MAX_BODY_BYTES:
            self.close_connection = True
            self._send_json(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                {"error": f"Request body exceeds {MAX_BODY_BYTES} bytes limit."},
            )
            return

        raw_body = self.rfile.read(content_length)
        if len(raw_body) != content_length:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Incomplete request body."})
            return

        ctype_header = self.headers.get("Content-Type", "")
        media_type = ctype_header.split(";")[0].strip().lower()

        if media_type == "application/octet-stream":
            try:
                result = analyze_p8_bytes(raw_body, source="uploaded_p8")
            except ValueError as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return
            self._send_json(HTTPStatus.OK, result)
            return

        if media_type == "application/json":
            try:
                payload = json.loads(raw_body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Malformed JSON payload."})
                return

            if not isinstance(payload, dict):
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "JSON payload must be an object."},
                )
                return

            if "p8_hex" in payload:
                hex_val = payload["p8_hex"]
                if not isinstance(hex_val, str) or not hex_val.strip():
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "p8_hex must be a non-empty hex string."},
                    )
                    return
                try:
                    raw_p8 = bytes.fromhex(hex_val)
                    result = analyze_p8_bytes(raw_p8, source="p8_hex")
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                self._send_json(HTTPStatus.OK, result)
                return

            if "p8_base64" in payload:
                b64_val = payload["p8_base64"]
                if not isinstance(b64_val, str) or not b64_val.strip():
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "p8_base64 must be a non-empty base64 string."},
                    )
                    return
                try:
                    raw_p8 = base64.b64decode(b64_val.strip(), validate=True)
                    result = analyze_p8_bytes(raw_p8, source="p8_base64")
                except Exception as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": f"Invalid p8_base64: {exc}"})
                    return
                self._send_json(HTTPStatus.OK, result)
                return

            if "p_values" in payload:
                p_vals = payload["p_values"]
                if not isinstance(p_vals, list):
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "p_values must be a JSON array of numbers in [0, 1]."},
                    )
                    return
                try:
                    result = analyze_p_values(p_vals, source="p_values")
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                self._send_json(HTTPStatus.OK, result)
                return

            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": "JSON object must contain 'p8_hex', 'p8_base64', or 'p_values'."},
            )
            return

        self._send_json(
            HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
            {"error": "Content-Type must be application/json or application/octet-stream."},
        )


class _LoopbackIPv4Server(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class _LoopbackIPv6Server(ThreadingHTTPServer):
    address_family = socket.AF_INET6
    allow_reuse_address = True
    daemon_threads = True


def create_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    """Create a loopback-only Zoe Studio v0 HTTP server."""
    norm_host, family = validate_loopback_host(host)
    server_cls = _LoopbackIPv6Server if family == socket.AF_INET6 else _LoopbackIPv4Server
    return server_cls((norm_host, int(port)), ZoeStudioHandler)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Zoe Studio v0: zero-dependency loopback HTTP analyzer."
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Loopback address only (127.0.0.1, localhost, or ::1). Default: 127.0.0.1",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8765,
        help="Listening port (0 for ephemeral). Default: 8765",
    )
    args = parser.parse_args(argv)

    try:
        server = create_server(args.host, args.port)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"Failed to bind server: {exc}", file=sys.stderr)
        return 1

    bound_host, bound_port = server.server_address[0], server.server_address[1]
    url_host = f"[{bound_host}]" if ":" in bound_host else bound_host
    print(f"Zoe Studio v0 listening on http://{url_host}:{bound_port}/ (loopback only)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
