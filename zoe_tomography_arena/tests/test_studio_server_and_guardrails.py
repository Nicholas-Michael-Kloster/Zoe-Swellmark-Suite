"""Black-box acceptance tests for CLI, loopback server, studio/port_bundle/exports, Playwright file://, and guardrails."""

from __future__ import annotations

import csv
import http.client
import json
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import threading
from typing import Any

from playwright.sync_api import sync_playwright
import pytest

from zoe_tomography_arena.cli import main as cli_main
from zoe_tomography_arena.server import MAX_BODY_BYTES, create_server
from zoe_tomography_arena.studio_builder import (
    CROSS_DOMAIN_CSV_HEADER,
    build_cross_domain_synthesis_exports,
    write_studio_and_port_bundle,
)
from zoe_tomography_arena.types import (
    CONSTITUTIONAL_INVARIANTS,
    CROSS_DOMAIN_SYNTHESIS_STAGES,
    LENS_ORDER,
    WORLD_ORDER,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def _run_cli_json(argv: list[str]) -> Any:
    proc = subprocess.run(
        [sys.executable, "-m", "zoe_tomography_arena.cli", *argv],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"CLI {argv} failed:\nSTDOUT:{proc.stdout}\nSTDERR:{proc.stderr}"
    return json.loads(proc.stdout)


# ---------------------------------------------------------------------------
# 1. All 9 CLI Subcommands & Fail-Closed Serve Host Check
# ---------------------------------------------------------------------------


def test_all_cli_subcommands_and_fail_closed_host(tmp_path: Path) -> None:
    worlds_out = _run_cli_json(["run-worlds", "--profiles", "high_bar_specialist,balanced", "--lens", "luxury", "--seed", "42", "--json"])
    assert tuple(worlds_out["world_order"]) == WORLD_ORDER
    assert set(worlds_out["results"].keys()) == {"high_bar_specialist", "balanced"}

    thm_out = _run_cli_json(["verify-theorems", "--seed", "42", "--json"])
    assert thm_out["passed"] is True

    dec_out = _run_cli_json(["run-decision", "--seed", "42", "--json"])
    assert dec_out["router_decision"]["selected_model"] is not None

    trait_out = _run_cli_json(["run-trait-lab", "--profiles", "high_bar_specialist,balanced", "--seed", "42", "--json"])
    assert len(trait_out["boss_fights"]) == 4
    assert len(trait_out["olympics"]) == 5

    dr_out = _run_cli_json(["run-draughts", "--matches", "1", "--depth", "2", "--max-plies", "24", "--seed", "42", "--json"])
    assert len(dr_out["matches"]) == 1

    res_out = _run_cli_json(["eval-resonance", "--text", "Quiet lanterns steady over water", "--json"])
    assert res_out["r_total"] > 0.0

    council_out = _run_cli_json(["council", "--json"])
    assert council_out["council"]["role_assignments"]["lead"]["name"] == "zoe"
    for k, v in CONSTITUTIONAL_INVARIANTS.items():
        assert council_out["constitutional"][k] is v

    # build-studio into tmp_path (copy static shell files first so app.js/index.html/styles.css sync)
    tmp_studio = tmp_path / "studio"
    tmp_studio.mkdir()
    for fname in ("index.html", "styles.css", "app.js"):
        shutil.copy2(REPO_ROOT / "studio" / fname, tmp_studio / fname)

    build_out = _run_cli_json(
        ["build-studio", "--root-dir", str(tmp_path), "--seed", "42", "--matches", "1", "--json"]
    )
    assert build_out["status"] == "ok"
    assert build_out["theorems_passed"] is True
    assert (tmp_path / "port_bundle" / "data.json").is_file()
    assert (tmp_path / "exports" / "cross_domain_synthesis.csv").is_file()

    # serve --host 0.0.0.0 must fail closed
    with pytest.raises(ValueError):
        cli_main(["serve", "--host", "0.0.0.0", "--root-dir", str(REPO_ROOT)])


# ---------------------------------------------------------------------------
# 2. Loopback Server (127.0.0.1) & Adversarial DoS / Validation Guards
# ---------------------------------------------------------------------------


def _raw_http_post(host: str, port: int, path: str, headers_text: str, body: bytes) -> tuple[int, dict[str, Any]]:
    req = (
        f"POST {path} HTTP/1.1\r\n"
        f"Host: {host}:{port}\r\n"
        f"Connection: close\r\n"
        f"{headers_text}"
        f"\r\n"
    ).encode("ascii") + body
    with socket.create_connection((host, port), timeout=5.0) as sock:
        sock.sendall(req)
        chunks: list[bytes] = []
        while True:
            part = sock.recv(4096)
            if not part:
                break
            chunks.append(part)
    raw_resp = b"".join(chunks)
    head, _, resp_body = raw_resp.partition(b"\r\n\r\n")
    status_line = head.split(b"\r\n", 1)[0].decode("ascii")
    status_code = int(status_line.split()[1])
    parsed = json.loads(resp_body.decode("utf-8")) if resp_body.strip() else {}
    return status_code, parsed


def test_loopback_server_endpoints_and_adversarial_guards() -> None:
    with pytest.raises(ValueError):
        create_server(REPO_ROOT / "studio", host="0.0.0.0", port=0)

    srv = create_server(REPO_ROOT / "studio", host="127.0.0.1", port=0)
    port = srv.server_port
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10.0)

        # Static index + GET /api/data + unknown GET API
        conn.request("GET", "/index.html")
        r_idx = conn.getresponse()
        assert r_idx.status == 200
        r_idx.read()

        conn.request("GET", "/api/data")
        r_data = conn.getresponse()
        assert r_data.status == 200
        data_payload = json.loads(r_data.read().decode("utf-8"))
        assert tuple(data_payload["world_order"]) == WORLD_ORDER
        for k, v in CONSTITUTIONAL_INVARIANTS.items():
            assert data_payload["constitutional"][k] is v

        conn.request("GET", "/api/nonexistent")
        r_404 = conn.getresponse()
        assert r_404.status == 404
        r_404.read()

        # Valid POST endpoints
        def post_json(path: str, payload: Any) -> tuple[int, dict[str, Any]]:
            body = json.dumps(payload).encode("utf-8")
            conn.request("POST", path, body=body, headers={"Content-Type": "application/json", "Content-Length": str(len(body))})
            resp = conn.getresponse()
            return resp.status, json.loads(resp.read().decode("utf-8"))

        st, out = post_json("/api/run-worlds", {"seed": 42, "lens": "luxury", "bio_mode": "gait", "profiles": ["balanced"]})
        assert st == 200 and "results" in out

        st, out = post_json("/api/run-draughts", {"matches": 1, "depth": 1, "max_plies": 16, "seed": 42})
        assert st == 200 and len(out["matches"]) == 1

        st, out = post_json("/api/eval-resonance", {"text": "Quiet craft", "alpha": 1.75, "lam": 0.35, "tau_max": 0.35, "Q": [2.0, 1.5, 1.0, 0.5]})
        assert st == 200 and "policy_result" in out

        st, out = post_json("/api/draughts-step", {"move_notation": "b6-a5", "agent": "B", "depth": 2, "seed": 42})
        assert st == 200 and out["human_move"]["notation"] == "b6-a5"

        # Invalid parameter bounds -> 400 Bad Request (zero 500s)
        bad_requests = [
            ("/api/run-worlds", {"seed": -1}),
            ("/api/run-worlds", {"lens": "bad_lens"}),
            ("/api/run-worlds", {"bio_mode": "clinical"}),
            ("/api/run-worlds", {"profiles": []}),
            ("/api/run-draughts", {"matches": 99}),
            ("/api/run-draughts", {"depth": 9}),
            ("/api/run-draughts", {"max_plies": 500}),
            ("/api/eval-resonance", {"text": "   "}),
            ("/api/eval-resonance", {"text": "ok", "alpha": 0.5}),
            ("/api/eval-resonance", {"text": "ok", "lam": -1.0}),
            ("/api/eval-resonance", {"text": "ok", "tau_max": 0.01}),
            ("/api/eval-resonance", {"text": "ok", "Q": [1.0]}),
            ("/api/draughts-step", {"move_notation": "a1-b2", "agent": "B"}),
            ("/api/draughts-step", {"move_notation": "b6-a5", "agent": "C"}),
            ("/api/draughts-step", {"move_notation": "b6-a5", "depth": 8}),
            ("/api/unknown-post", {"x": 1}),
        ]
        for ep, payload in bad_requests:
            st, err = post_json(ep, payload)
            assert st in (400, 404), (ep, payload, st, err)
            assert "error" in err

        # Raw HTTP framing / DoS guards: missing/bad/negative Content-Length, malformed JSON, non-dict JSON, >65536 body
        st, err = _raw_http_post("127.0.0.1", port, "/api/run-worlds", "", b"")
        assert st == 400 and "error" in err

        st, err = _raw_http_post("127.0.0.1", port, "/api/run-worlds", "Content-Length: abc\r\n", b"")
        assert st == 400 and "error" in err

        st, err = _raw_http_post("127.0.0.1", port, "/api/run-worlds", "Content-Length: -5\r\n", b"")
        assert st == 400 and "error" in err

        st, err = _raw_http_post("127.0.0.1", port, "/api/run-worlds", "Content-Length: 4\r\n", b"{bad")
        assert st == 400 and "error" in err

        st, err = _raw_http_post("127.0.0.1", port, "/api/run-worlds", "Content-Length: 7\r\n", b"[1,2,3]")
        assert st == 400 and "error" in err

        oversize = MAX_BODY_BYTES + 1
        st, err = _raw_http_post("127.0.0.1", port, "/api/run-worlds", f"Content-Length: {oversize}\r\n", b"")
        assert st == 413 and "error" in err

        # Non-standard NaN / Infinity JSON tokens must be rejected with 400 Bad Request
        nan_body = b'{"text":"hello","extra":NaN}'
        st, err = _raw_http_post(
            "127.0.0.1",
            port,
            "/api/eval-resonance",
            f"Content-Length: {len(nan_body)}\r\n",
            nan_body,
        )
        assert st == 400 and "error" in err

        inf_body = b'{"text":"hello","extra":Infinity}'
        st, err = _raw_http_post(
            "127.0.0.1",
            port,
            "/api/eval-resonance",
            f"Content-Length: {len(inf_body)}\r\n",
            inf_body,
        )
        assert st == 400 and "error" in err

        conn.close()
    finally:
        srv.shutdown()
        srv.server_close()


# ---------------------------------------------------------------------------
# 3. Studio / Port Bundle / Exports / FALLBACK_DATA Parity & JS Syntax
# ---------------------------------------------------------------------------


def test_studio_port_bundle_exports_and_js_syntax() -> None:
    studio_dir = REPO_ROOT / "studio"
    port_dir = REPO_ROOT / "port_bundle"

    for fname in ("index.html", "styles.css", "app.js", "data.json"):
        assert (studio_dir / fname).is_file(), fname
        assert (port_dir / fname).is_file(), fname
        assert (studio_dir / fname).read_bytes() == (port_dir / fname).read_bytes(), f"Mismatch in {fname}"

    assert (port_dir / "README.md").is_file()
    assert "advisory_only=True" in (port_dir / "README.md").read_text(encoding="utf-8")

    # FALLBACK_DATA == data.json
    data_obj = json.loads((studio_dir / "data.json").read_text(encoding="utf-8"))
    app_js = (studio_dir / "app.js").read_text(encoding="utf-8")
    m = re.search(
        r"/\* __FALLBACK_DATA_START__ \*/\s*const FALLBACK_DATA = (.*?);\s*/\* __FALLBACK_DATA_END__ \*/",
        app_js,
        re.DOTALL,
    )
    assert m is not None
    fallback_obj = json.loads(m.group(1))
    assert fallback_obj == data_obj

    # exports/cross_domain_synthesis.{csv,json}
    csv_path = REPO_ROOT / "exports" / "cross_domain_synthesis.csv"
    json_path = REPO_ROOT / "exports" / "cross_domain_synthesis.json"
    assert csv_path.is_file() and json_path.is_file()

    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        assert tuple(reader.fieldnames or ()) == CROSS_DOMAIN_CSV_HEADER
        rows = list(reader)
        assert len(rows) == 5
        assert [int(r["stage_id"]) for r in rows] == [1, 2, 3, 4, 5]
        for row, expected in zip(rows, CROSS_DOMAIN_SYNTHESIS_STAGES):
            assert row["stage_name"] == expected["stage_name"]
            assert row["mathematical_operator"] == expected["mathematical_operator"]

    exp_json = json.loads(json_path.read_text(encoding="utf-8"))
    assert set(exp_json.keys()) == {"stages", "constitutional", "council"}
    assert len(exp_json["stages"]) == 5

    # node --check
    node_bin = shutil.which("node")
    if node_bin:
        for js_file in (studio_dir / "app.js", port_dir / "app.js"):
            proc = subprocess.run([node_bin, "--check", str(js_file)], capture_output=True, text=True, check=False)
            assert proc.returncode == 0, proc.stderr


# ---------------------------------------------------------------------------
# 4. CSP, Visual Craft, Zoe's 10 Design Laws & Playwright file:// Verification
# ---------------------------------------------------------------------------


def test_csp_static_craft_and_playwright_file_parity() -> None:
    html_text = (REPO_ROOT / "studio" / "index.html").read_text(encoding="utf-8")
    css_text = (REPO_ROOT / "studio" / "styles.css").read_text(encoding="utf-8")
    js_text = (REPO_ROOT / "studio" / "app.js").read_text(encoding="utf-8")

    # Strict CSP & zero external URLs / inline code / .style.*
    assert (
        'content="default-src \'none\'; style-src \'self\'; script-src \'self\'; '
        'img-src \'self\' data:; connect-src \'self\';"'
    ) in html_text
    assert "<style" not in html_text.lower()
    assert not re.search(r"<script(?![^>]*\bsrc=)", html_text, re.IGNORECASE)
    assert not re.search(r"\bstyle\s*=", html_text, re.IGNORECASE)
    assert not re.search(r"\bon[a-z]+\s*=", html_text, re.IGNORECASE)

    # Zero external http(s) URLs anywhere in studio HTML/CSS/JS (other than SVG namespace)
    for label, blob in (("index.html", html_text), ("styles.css", css_text), ("app.js", js_text)):
        urls = re.findall(r"https?://[^\s\"'<>)]+", blob)
        non_svg_urls = [u for u in urls if u != "http://www.w3.org/2000/svg"]
        assert non_svg_urls == [], (label, non_svg_urls)

    # Zero .style.* or setAttribute("style" in non-data JS
    js_code_only = re.sub(
        r"/\* __FALLBACK_DATA_START__ \*/.*?/\* __FALLBACK_DATA_END__ \*/",
        "/* FALLBACK_OMITTED */",
        js_text,
        flags=re.DOTALL,
    )
    assert ".style." not in js_code_only
    assert 'setAttribute("style"' not in js_code_only
    assert "setAttribute('style'" not in js_code_only

    with sync_playwright() as p:
        launch_kwargs: dict[str, Any] = {"headless": True}
        if not Path(p.chromium.executable_path).exists():
            sys_chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
            assert sys_chrome is not None, "No Chromium/Chrome executable found for Playwright"
            launch_kwargs["executable_path"] = sys_chrome
        browser = p.chromium.launch(**launch_kwargs)
        try:
            for bundle_name in ("studio", "port_bundle"):
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                console_errors: list[str] = []
                page_errors: list[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                target_uri = (REPO_ROOT / bundle_name / "index.html").as_uri()
                page.goto(target_uri, wait_until="load")
                page.wait_for_selector("#a-master-kpis .kpi-card")

                # 10 Design Laws: 6 sections, h1/body >= 1.5, >= 44px controls, prose measure & line-height
                metrics = page.evaluate(
                    """() => {
                        const sections = document.querySelectorAll("main > section").length;
                        const h1 = document.querySelector("h1");
                        const bodyStyle = getComputedStyle(document.body);
                        const h1Style = getComputedStyle(h1);
                        const h1Px = parseFloat(h1Style.fontSize);
                        const bodyPx = parseFloat(bodyStyle.fontSize);
                        const prose = document.querySelector(".prose-lead");
                        const proseStyle = getComputedStyle(prose);
                        const lhRatio = parseFloat(proseStyle.lineHeight) / parseFloat(proseStyle.fontSize);
                        const primaryCtas = document.querySelectorAll(".primary-cta").length;
                        const btnIds = ["theme-toggle", "btn-refresh-worlds", "btn-draughts-reset", "btn-eval-resonance"];
                        const btnBoxes = btnIds.map(id => {
                            const r = document.getElementById(id).getBoundingClientRect();
                            return { id, w: r.width, h: r.height };
                        });
                        const svgIds = [
                            "worlds-coverage-svg", "bio-scorers-svg", "bio-pair-svg",
                            "bio-boxplot-svg", "bio-trajectory-svg", "trait-radar-svg",
                            "draughts-board-svg", "draughts-constellation-svg",
                            "resonance-trajectory-svg", "honeycomb-svg"
                        ];
                        const svgCounts = svgIds.map(id => ({
                            id,
                            hasSvg: Boolean(document.querySelector(`#${id} svg`)),
                        }));
                        const flagsText = document.getElementById("constitutional-flags-grid").innerText;
                        return {
                            sections, h1Ratio: h1Px / bodyPx, lhRatio, primaryCtas,
                            btnBoxes, svgCounts, flagsText
                        };
                    }"""
                )
                assert 4 <= metrics["sections"] <= 7
                assert metrics["sections"] == 6
                assert metrics["h1Ratio"] >= 1.5
                assert 1.5 <= metrics["lhRatio"] <= 1.75
                assert metrics["primaryCtas"] <= 2
                for box in metrics["btnBoxes"]:
                    assert box["w"] >= 44.0 and box["h"] >= 44.0, box
                for s in metrics["svgCounts"]:
                    assert s["hasSvg"] is True, s
                for flag_name in CONSTITUTIONAL_INVARIANTS:
                    assert flag_name in metrics["flagsText"]

                # Interactive flows on studio
                if bundle_name == "studio":
                    # Theme toggle
                    assert page.get_attribute("html", "data-theme") == "dark"
                    page.click("#theme-toggle")
                    assert page.get_attribute("html", "data-theme") == "light"
                    page.click("#theme-toggle")
                    assert page.get_attribute("html", "data-theme") == "dark"

                    # Lens selector
                    page.click("#lens-selector button:has-text('Ultra-Premium')")
                    assert "Ultra-Premium" in page.inner_text("#active-lens-caption")

                    # X_bio modes, slices, and pairs
                    for mode in ("exoskeleton", "ergo", "gait"):
                        page.click(f"#bio-mode-selector button[data-bio-mode='{mode}']")
                    for sl in ("stairs", "early", "late", "ctrl_v4", "ctrl_v5", "level_walk"):
                        page.click(f"#bio-slice-selector button[data-bio-slice='{sl}']")
                    for pr in ("ctrl_v4_vs_ctrl_v5", "with_exo_vs_without_exo", "early_vs_late"):
                        page.click(f"#bio-pair-selector button[data-bio-pair='{pr}']")
                    assert len(page.inner_text("#bio-pair-caption")) > 10

                    # Playable & replayable Draughts board
                    first_move_btn = page.locator("#draughts-legal-moves button").first
                    first_move_btn.click()
                    status_after_play = page.inner_text("#draughts-move-status")
                    assert "You played" in status_after_play
                    assert "Ply 2" in page.inner_text("#draughts-turn-badge")

                    page.click("#btn-draughts-mode-replay")
                    page.click("#btn-replay-next")
                    assert "Ply 1/" in page.inner_text("#draughts-turn-badge")

                    # Resonance evaluate button
                    page.fill("#resonance-text-input", "Measured daylight keeps clear geometry")
                    page.click("#btn-eval-resonance")
                    assert "R_total" in page.inner_text("#resonance-kpi-badges")

                assert console_errors == [], (bundle_name, console_errors)
                assert page_errors == [], (bundle_name, page_errors)
                page.close()

            # Mobile 390x844 viewport check on port_bundle/index.html (Dark & Light themes, zero overflow)
            mob = browser.new_page(viewport={"width": 390, "height": 844})
            mob_errors: list[str] = []
            mob.on("pageerror", lambda err: mob_errors.append(str(err)))
            mob.goto((REPO_ROOT / "port_bundle" / "index.html").as_uri(), wait_until="load")
            mob.wait_for_selector("#a-master-kpis .kpi-card")
            for theme in ("dark", "light"):
                if mob.get_attribute("html", "data-theme") != theme:
                    mob.click("#theme-toggle")
                assert mob.get_attribute("html", "data-theme") == theme
                overflow = mob.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth")
                assert overflow is True, f"Horizontal overflow on 390x844 in {theme} theme"
            assert mob_errors == []
            mob.close()
        finally:
            browser.close()


# ---------------------------------------------------------------------------
# 5. Repo-Wide Hygiene & Constitutional Guardrail Scan
# ---------------------------------------------------------------------------


def test_repo_wide_hygiene_and_guardrails() -> None:
    # Encoded banned tokens so literal strings never appear in tests/
    banned_tokens = [
        bytes.fromhex("6b6c6f73746572").decode("ascii"),
        bytes.fromhex("6f277265696c6c79").decode("ascii"),
        bytes.fromhex("6f7265696c6c79").decode("ascii"),
        bytes.fromhex("74696b746f6b").decode("ascii"),
        bytes.fromhex("616e7468726f706963").decode("ascii"),
        bytes.fromhex("6f70656e6169").decode("ascii"),
        bytes.fromhex("646565706d696e64").decode("ascii"),
    ]
    checked_count = 0
    for path in sorted(REPO_ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(REPO_ROOT).as_posix()
        if any(
            skip in rel
            for skip in ("__pycache__", ".pytest_cache", ".egg-info", ".git/")
        ):
            continue
        if path.suffix not in {".py", ".toml", ".md", ".html", ".css", ".js", ".json", ".csv"}:
            continue
        text = path.read_text(encoding="utf-8")
        assert "\u2014" not in text, f"Found U+2014 em dash in {rel}"
        lowered = text.lower()
        for tok in banned_tokens:
            assert tok not in lowered, f"Found banned token {tok!r} in {rel}"
        checked_count += 1
    assert checked_count >= 18
