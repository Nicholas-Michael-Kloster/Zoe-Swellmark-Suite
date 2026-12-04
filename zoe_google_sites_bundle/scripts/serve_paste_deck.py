#!/usr/bin/env python3
"""Local loopback HTTP server for the NuClide Google Sites 17-page Paste Deck.

Binds strictly to 127.0.0.1, serves the bundle root with nosniff/no-store
headers, applies strict 'self' HTTP CSP on /paste_deck/* and /manifest/*,
and omits conflicting script/style HTTP CSP on /embeds/* so each compiled
embed HTML relies on its own <meta> CSP inside the sandboxed iframe.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import posixpath
import sys
import urllib.parse
from pathlib import Path

STRICT_SELF_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data:; "
    "frame-src 'self'; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'none'"
)


class ReuseThreadingHTTPServer(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class PasteDeckHandler(http.server.SimpleHTTPRequestHandler):
    """Serves bundle files with route-aware CSP and strict loopback hygiene."""

    def __init__(self, *args, directory: str, quiet: bool = False, **kwargs):
        self._bundle_root = Path(directory).resolve()
        self._quiet = quiet
        super().__init__(*args, directory=str(self._bundle_root), **kwargs)

    def log_message(self, format: str, *args) -> None:
        if not self._quiet:
            super().log_message(format, *args)

    def _normalized_url_path(self) -> str:
        raw_path = urllib.parse.urlsplit(self.path).path
        decoded = urllib.parse.unquote(raw_path)
        norm = posixpath.normpath(decoded)
        if decoded.endswith("/") and not norm.endswith("/"):
            norm += "/"
        if not norm.startswith("/"):
            norm = "/" + norm
        return norm

    def _should_apply_strict_csp(self, url_path: str) -> bool:
        if url_path.startswith("/embeds/") or url_path == "/embeds":
            return False
        if (
            url_path.startswith("/paste_deck/")
            or url_path == "/paste_deck"
            or url_path.startswith("/manifest/")
            or url_path == "/manifest"
        ):
            return True
        return False

    def end_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        url_path = self._normalized_url_path()
        if self._should_apply_strict_csp(url_path):
            self.send_header("Content-Security-Policy", STRICT_SELF_CSP)
        super().end_headers()

    def translate_path(self, path: str) -> str:
        clean = urllib.parse.urlsplit(path).path
        clean = posixpath.normpath(urllib.parse.unquote(clean))
        rel_parts = [p for p in clean.split("/") if p and p not in (".", "..")]
        target = (self._bundle_root.joinpath(*rel_parts)).resolve()
        try:
            target.relative_to(self._bundle_root)
        except ValueError:
            return str(self._bundle_root / "__forbidden__")
        return str(target)

    def do_GET(self) -> None:
        url_path = urllib.parse.urlsplit(self.path).path
        if url_path in ("", "/", "/paste_deck"):
            self.send_response(302)
            self.send_header("Location", "/paste_deck/index.html")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        resolved = Path(self.translate_path(self.path))
        if not resolved.exists() and "__forbidden__" in resolved.name:
            self.send_error(403, "Forbidden")
            return

        super().do_GET()

    def do_HEAD(self) -> None:
        url_path = urllib.parse.urlsplit(self.path).path
        if url_path in ("", "/", "/paste_deck"):
            self.send_response(302)
            self.send_header("Location", "/paste_deck/index.html")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        super().do_HEAD()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    default_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        description="Serve the NuClide Google Sites 17-page Paste Deck strictly on 127.0.0.1."
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8765,
        help="TCP port on 127.0.0.1 (default: 8765; pass 0 for an ephemeral port).",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=default_root,
        help="Bundle root directory (default: repository root).",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress per-request access logs.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    bundle_root = args.root.resolve()
    if not bundle_root.is_dir():
        print(f"Error: bundle root does not exist: {bundle_root}", file=sys.stderr)
        return 1

    handler = functools.partial(
        PasteDeckHandler,
        directory=str(bundle_root),
        quiet=args.quiet,
    )
    server = ReuseThreadingHTTPServer(("127.0.0.1", args.port), handler)
    bound_port = server.server_address[1]
    print(f"PORT={bound_port}", flush=True)
    print(
        f"Paste Deck serving {bundle_root} at http://127.0.0.1:{bound_port}/paste_deck/index.html",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
