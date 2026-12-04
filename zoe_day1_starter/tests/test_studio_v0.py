"""Black-box acceptance tests for Milestone 2: Zero-Dependency Studio v0."""

from __future__ import annotations

import base64
import json
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterator

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
STUDIO_DIR = ROOT / "starter" / "studio_v0"
SERVER_PY = STUDIO_DIR / "server.py"
STATIC_DIR = STUDIO_DIR / "static"
CHROME_BIN = "/usr/bin/google-chrome"

CANONICAL_HEX = "0A00336680A6B3CCE61A99BF"
CANONICAL_BYTES = bytes.fromhex(CANONICAL_HEX)
CANONICAL_FLOATS = [0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75]
GAIT_HEX = "10007F96A9BBC9D8E1EAF0CF84A4C4DDEDB5"


class _HtmlHygieneParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.style_tags: list[dict] = []
        self.inline_scripts: list[dict] = []
        self.inline_style_attrs: list[tuple[str, str]] = []
        self.on_event_attrs: list[tuple[str, str]] = []
        self.external_urls: list[str] = []
        self._in_script_without_src = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        attr_dict = {k.lower(): (v or "") for k, v in attrs}
        if tag_l == "style":
            self.style_tags.append(attr_dict)
        if tag_l == "script":
            if "src" not in attr_dict or not attr_dict["src"].strip():
                self.inline_scripts.append(attr_dict)
                self._in_script_without_src = True
            else:
                src = attr_dict["src"].strip()
                if src.startswith(("http://", "https://", "//")):
                    self.external_urls.append(src)
        for k, v in attrs:
            kl = k.lower()
            val = v or ""
            if kl == "style":
                self.inline_style_attrs.append((tag_l, val))
            if kl.startswith("on"):
                self.on_event_attrs.append((tag_l, kl))
            if kl in ("href", "src") and val.strip().startswith(("http://", "https://", "//")):
                self.external_urls.append(val.strip())

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "script":
            self._in_script_without_src = False


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _http_request(
    url: str,
    method: str = "GET",
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            hdrs = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, hdrs, resp.read()
    except urllib.error.HTTPError as err:
        hdrs = {k.lower(): v for k, v in err.headers.items()}
        return err.code, hdrs, err.read()


@contextmanager
def _running_studio_server() -> Iterator[str]:
    port = _free_port()
    proc = subprocess.Popen(
        [sys.executable, str(SERVER_PY), "--host", "127.0.0.1", "--port", str(port)],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    base_url = f"http://127.0.0.1:{port}"
    deadline = time.monotonic() + 10.0
    last_err: Exception | None = None
    try:
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                out, err = proc.communicate(timeout=2)
                raise RuntimeError(f"studio_v0 exited early ({proc.returncode}):\n{out}\n{err}")
            try:
                status, _, _ = _http_request(f"{base_url}/api/demo/summary")
                if status == 200:
                    break
            except Exception as exc:  # pragma: no cover - startup poll
                last_err = exc
                time.sleep(0.1)
        else:
            raise RuntimeError(f"studio_v0 did not become ready: {last_err}")
        yield base_url
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=2)


def test_studio_static_hygiene_no_flask_and_loopback_enforcement() -> None:
    assert SERVER_PY.is_file()
    server_src = SERVER_PY.read_text(encoding="utf-8")
    assert "\u2014" not in server_src
    assert not re.search(r"\bflask\b", server_src, re.IGNORECASE), "Flask is forbidden"

    for asset_name in ("index.html", "styles.css", "app.js"):
        asset = STATIC_DIR / asset_name
        assert asset.is_file(), f"Missing {asset}"
        content = asset.read_text(encoding="utf-8")
        assert "\u2014" not in content
        assert "http://" not in content and "https://" not in content

    html_text = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    parser = _HtmlHygieneParser()
    parser.feed(html_text)
    assert not parser.style_tags
    assert not parser.inline_scripts
    assert not parser.inline_style_attrs
    assert not parser.on_event_attrs
    assert not parser.external_urls

    # Non-loopback host must be rejected with non-zero exit code
    for bad_host in ("0.0.0.0", "8.8.8.8"):
        res = subprocess.run(
            [sys.executable, str(SERVER_PY), "--host", bad_host, "--port", "0"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode != 0, f"Expected non-loopback host {bad_host} to be rejected"


def test_studio_v0_http_api_and_csp() -> None:
    with _running_studio_server() as base_url:
        # GET /
        status, headers, body = _http_request(f"{base_url}/")
        assert status == 200
        assert "text/html" in headers.get("content-type", "")
        csp = headers.get("content-security-policy", "")
        assert "script-src 'self'" in csp
        assert "style-src 'self'" in csp
        assert "default-src 'none'" in csp
        assert headers.get("x-content-type-options", "").lower() == "nosniff"
        assert headers.get("referrer-policy", "").lower() == "no-referrer"

        html_parser = _HtmlHygieneParser()
        html_parser.feed(body.decode("utf-8"))
        assert not html_parser.style_tags
        assert not html_parser.inline_scripts
        assert not html_parser.inline_style_attrs
        assert not html_parser.on_event_attrs

        # GET /favicon.ico -> 204
        fav_status, _, _ = _http_request(f"{base_url}/favicon.ico")
        assert fav_status == 204

        # GET /api/demo/summary
        sum_status, sum_hdrs, sum_body = _http_request(f"{base_url}/api/demo/summary")
        assert sum_status == 200
        assert "no-store" in sum_hdrs.get("cache-control", "").lower()
        summary = json.loads(sum_body.decode("utf-8"))

        assert summary["quantized"] is True
        assert summary["n"] == 10
        assert summary["p8_hex"].replace(" ", "").upper() == CANONICAL_HEX
        assert summary["mean_p"] == pytest.approx(1430 / 2550, abs=1e-6)
        assert summary["a_safe"] == pytest.approx(0.7, abs=1e-9)
        assert summary["a_good"] == pytest.approx(0.4, abs=1e-9)
        assert summary["a_very_good"] == pytest.approx(0.1, abs=1e-9)
        assert summary["k_uniform"] == pytest.approx(0.56, abs=1e-9)

        cfs = summary["canonical_float_summary"]
        assert cfs["quantized"] is False
        assert cfs["n"] == 10
        assert cfs["mean_p"] == pytest.approx(0.56, abs=1e-9)
        assert cfs["a_safe"] == pytest.approx(0.6, abs=1e-9)
        assert cfs["a_good"] == pytest.approx(0.3, abs=1e-9)
        assert cfs["a_very_good"] == pytest.approx(0.1, abs=1e-9)
        assert cfs["k_uniform"] == pytest.approx(0.535, abs=1e-9)

        gait = summary["gait_summary"]
        assert gait is not None
        assert gait["n"] == 16
        assert gait["p8_hex"].replace(" ", "").upper() == GAIT_HEX
        assert gait["mean_p"] == pytest.approx(0.7568822115384615, abs=1e-5)
        assert gait["a_safe"] == pytest.approx(0.9375, abs=1e-6)
        assert gait["a_good"] == pytest.approx(0.6875, abs=1e-6)
        assert gait["a_very_good"] == pytest.approx(0.3125, abs=1e-6)
        assert gait["k_uniform"] == pytest.approx(0.753125, abs=1e-6)

        assert all(k in summary["narrative"] and summary["narrative"][k] for k in ("observe", "interpret", "invite"))
        const = summary["constitution"]
        assert const["advisory_only"] is True
        assert const["clinical_action_authorized"] is False
        assert const["cure_claim"] is False
        assert const["wet_lab_validation_required"] is True
        assert const["sentience_claimed"] is False
        assert const["zoe_clone_claimed"] is False
        assert const["l5_agi_qualified"] is False

        # POST /api/p8/analyze with raw binary .p8
        bin_status, _, bin_body = _http_request(
            f"{base_url}/api/p8/analyze",
            method="POST",
            body=CANONICAL_BYTES,
            headers={"Content-Type": "application/octet-stream"},
        )
        assert bin_status == 200
        bin_res = json.loads(bin_body.decode("utf-8"))
        assert bin_res["quantized"] is True
        assert bin_res["n"] == 10
        assert bin_res["a_safe"] == pytest.approx(0.7, abs=1e-9)
        assert bin_res["a_good"] == pytest.approx(0.4, abs=1e-9)
        assert bin_res["a_very_good"] == pytest.approx(0.1, abs=1e-9)
        assert bin_res["k_uniform"] == pytest.approx(0.56, abs=1e-9)

        # POST /api/p8/analyze with p8_hex
        hex_status, _, hex_body = _http_request(
            f"{base_url}/api/p8/analyze",
            method="POST",
            body=json.dumps({"p8_hex": "0A 00 33 66 80 A6 B3 CC E6 1A 99 BF"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        assert hex_status == 200
        hex_res = json.loads(hex_body.decode("utf-8"))
        assert hex_res["quantized"] is True
        assert hex_res["a_safe"] == pytest.approx(0.7, abs=1e-9)
        assert hex_res["a_good"] == pytest.approx(0.4, abs=1e-9)

        # POST /api/p8/analyze with p8_base64
        b64_payload = base64.b64encode(CANONICAL_BYTES).decode("ascii")
        b64_status, _, b64_body = _http_request(
            f"{base_url}/api/p8/analyze",
            method="POST",
            body=json.dumps({"p8_base64": b64_payload}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        assert b64_status == 200
        assert json.loads(b64_body.decode("utf-8"))["a_good"] == pytest.approx(0.4, abs=1e-9)

        # POST /api/p8/analyze with p_values and charset parameter in Content-Type
        flt_status, _, flt_body = _http_request(
            f"{base_url}/api/p8/analyze",
            method="POST",
            body=json.dumps({"p_values": CANONICAL_FLOATS}).encode("utf-8"),
            headers={"Content-Type": "application/json; charset=utf-8"},
        )
        assert flt_status == 200
        flt_res = json.loads(flt_body.decode("utf-8"))
        assert flt_res["quantized"] is False
        assert flt_res["n"] == 10
        assert flt_res["mean_p"] == pytest.approx(0.56, abs=1e-9)
        assert flt_res["a_safe"] == pytest.approx(0.6, abs=1e-9)
        assert flt_res["a_good"] == pytest.approx(0.3, abs=1e-9)
        assert flt_res["a_very_good"] == pytest.approx(0.1, abs=1e-9)
        assert flt_res["k_uniform"] == pytest.approx(0.535, abs=1e-9)
        assert flt_res["p8_hex"].replace(" ", "").upper() == CANONICAL_HEX

        q_sub = flt_res["p8_quantized_summary"]
        assert q_sub["quantized"] is True
        assert q_sub["a_safe"] == pytest.approx(0.7, abs=1e-9)
        assert q_sub["a_good"] == pytest.approx(0.4, abs=1e-9)
        assert q_sub["a_very_good"] == pytest.approx(0.1, abs=1e-9)
        assert q_sub["k_uniform"] == pytest.approx(0.56, abs=1e-9)

        # Error 400 cases
        bad_requests: list[tuple[bytes, str]] = [
            (b"\x00\x00", "application/octet-stream"),
            (b"\x0A\x00\x33", "application/octet-stream"),
            (b"{malformed", "application/json"),
            (b'{"p8_hex": "0000"}', "application/json"),
            (b'{"p8_hex": "ZZZZ"}', "application/json"),
            (b'{"p_values": []}', "application/json"),
            (b'{"p_values": [1.5]}', "application/json"),
            (b'{"p_values": [-0.1]}', "application/json"),
            (b'{"p_values": [true, 0.5]}', "application/json"),
            (b'{"p_values": [NaN]}', "application/json"),
        ]
        for payload, ctype in bad_requests:
            err_status, _, err_body = _http_request(
                f"{base_url}/api/p8/analyze",
                method="POST",
                body=payload,
                headers={"Content-Type": ctype},
            )
            assert err_status == 400, f"Expected 400 for {payload!r}, got {err_status}"
            assert "error" in json.loads(err_body.decode("utf-8"))


def test_studio_v0_playwright_browser() -> None:
    with _running_studio_server() as base_url:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=CHROME_BIN,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
            context = browser.new_context(viewport={"width": 1280, "height": 800})
            page = context.new_page()
            page.add_init_script(
                "window.__cspViolations = [];"
                "document.addEventListener('securitypolicyviolation', e => {"
                "  window.__cspViolations.push(e.violatedDirective + ':' + e.blockedURI);"
                "});"
            )
            console_errors: list[str] = []
            page_errors: list[str] = []
            failed_requests: list[str] = []
            bad_responses: list[str] = []

            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on("requestfailed", lambda req: failed_requests.append(req.url))
            page.on(
                "response",
                lambda resp: bad_responses.append(f"{resp.status} {resp.url}") if resp.status >= 400 else None,
            )

            page.goto(base_url, wait_until="networkidle")
            page.wait_for_timeout(300)

            assert not console_errors, f"Console errors: {console_errors}"
            assert not page_errors, f"Page errors: {page_errors}"
            assert not failed_requests, f"Failed requests: {failed_requests}"
            assert not bad_responses, f"HTTP >= 400 responses: {bad_responses}"
            assert page.evaluate("window.__cspViolations") == []

            body_text = page.inner_text("body")
            assert "advisory_only" in body_text.lower() or "advisory" in body_text.lower()
            assert "Good" in body_text
            assert "Very Good" in body_text or "Very good" in body_text

            # Verify progress bars / meters rendered with non-zero box
            bar_count = page.evaluate(
                "() => document.querySelectorAll('[role=\"progressbar\"], progress, .bar-fill, .progress-fill, [data-bar]').length"
            )
            assert bar_count >= 2, "Expected rendered progress bars for Safe/Good/Very-Good zones"

            # Interactive analysis: submit Sample Gait .P8 hex in the browser UI
            hex_inputs = page.locator("input[type='text'], textarea")
            assert hex_inputs.count() >= 1
            target_input = None
            for i in range(hex_inputs.count()):
                el = hex_inputs.nth(i)
                if el.is_visible():
                    target_input = el
                    break
            assert target_input is not None
            target_input.fill(GAIT_HEX)

            submit_btn = page.locator(
                "button[type='submit'], button:has-text('Analyze'), button:has-text('Submit')"
            ).first
            with page.expect_response(lambda r: "/api/p8/analyze" in r.url and r.status == 200):
                submit_btn.click()

            page.wait_for_timeout(200)
            updated_text = page.inner_text("body")
            assert "16" in updated_text
            assert not console_errors
            assert not page_errors
            browser.close()
