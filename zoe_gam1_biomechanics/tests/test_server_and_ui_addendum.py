"""Black-box acceptance tests for loopback server.py, byte-for-byte UI sync, and Addendum UI."""

from __future__ import annotations

from http.client import HTTPConnection
import json
from pathlib import Path
import threading
import pytest

from server import CSP_HEADER, create_server
from zoe_gam1.cartridge import build_autonomy_event, export_cartridge_session
from zoe_gam1.constitution import CONSTITUTIONAL_FRAMING, assert_constitutional_invariants

sync_playwright = pytest.importorskip("playwright.sync_api").sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[1]
CHROME_PATH = "/usr/bin/google-chrome"


def _seed_tmp_server_root(tmp_path: Path) -> Path:
    (tmp_path / "dashboard").symlink_to(REPO_ROOT / "dashboard")
    ev1 = [
        build_autonomy_event(
            event_id="s1_knee_01",
            subject_id="subj01",
            session_id="wk1_ctrl_v4",
            controller_version="ctrl_v4",
            week_of_rehab=1,
            event_group="knee",
            device_id="knee_exo_v5",
            t_start_ms=0,
            t_end_ms=1000,
            p_score=0.61,
            safety_gate=1.0,
        ),
        build_autonomy_event(
            event_id="s1_wcp_01",
            subject_id="subj01",
            session_id="wk1_ctrl_v4",
            controller_version="ctrl_v4",
            week_of_rehab=1,
            event_group="walk_carry_place",
            device_id="multi_joint_task",
            t_start_ms=1000,
            t_end_ms=14000,
            p_score=0.57,
            safety_gate=1.0,
        ),
    ]
    ev2 = [
        build_autonomy_event(
            event_id="s2_knee_01",
            subject_id="subj01",
            session_id="wk6_ctrl_v5",
            controller_version="ctrl_v5",
            week_of_rehab=6,
            event_group="knee",
            device_id="knee_exo_v5",
            t_start_ms=0,
            t_end_ms=1000,
            p_score=0.89,
            safety_gate=1.0,
        ),
        build_autonomy_event(
            event_id="s2_ankle_01",
            subject_id="subj01",
            session_id="wk6_ctrl_v5",
            controller_version="ctrl_v5",
            week_of_rehab=6,
            event_group="ankle",
            device_id="ankle_exo_a1",
            t_start_ms=1000,
            t_end_ms=2000,
            p_score=0.85,
            safety_gate=1.0,
        ),
        build_autonomy_event(
            event_id="s2_arm_01",
            subject_id="subj01",
            session_id="wk6_ctrl_v5",
            controller_version="ctrl_v5",
            week_of_rehab=6,
            event_group="arm",
            device_id="arm_rehab_r1",
            t_start_ms=2000,
            t_end_ms=3000,
            p_score=0.91,
            safety_gate=1.0,
        ),
        build_autonomy_event(
            event_id="s2_wcp_01",
            subject_id="subj01",
            session_id="wk6_ctrl_v5",
            controller_version="ctrl_v5",
            week_of_rehab=6,
            event_group="walk_carry_place",
            device_id="multi_joint_task",
            t_start_ms=3000,
            t_end_ms=14000,
            p_score=0.88,
            safety_gate=1.0,
        ),
    ]
    export_cartridge_session(
        tmp_path,
        subject_id="subj01",
        session_id="wk1_ctrl_v4",
        controller_version="ctrl_v4",
        week_of_rehab=1,
        events=ev1,
        created_utc="2026-12-04T20:00:00Z",
    )
    export_cartridge_session(
        tmp_path,
        subject_id="subj01",
        session_id="wk6_ctrl_v5",
        controller_version="ctrl_v5",
        week_of_rehab=6,
        events=ev2,
        created_utc="2026-12-04T20:05:00Z",
    )
    return tmp_path


def _http_get(port: int, path: str) -> tuple[int, dict[str, str], bytes]:
    conn = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", path)
        resp = conn.getresponse()
        body = resp.read()
        headers = {k.lower(): v for k, v in resp.getheaders()}
        return resp.status, headers, body
    finally:
        conn.close()


def test_dashboard_and_port_bundle_byte_for_byte_synced():
    for filename in ("index.html", "styles.css", "app.js", "data.js"):
        dash_bytes = (REPO_ROOT / "dashboard" / filename).read_bytes()
        port_bytes = (REPO_ROOT / "port_bundle" / filename).read_bytes()
        assert dash_bytes == port_bytes, f"Mismatch between dashboard/{filename} and port_bundle/{filename}"


def test_server_rejects_non_loopback_hosts():
    for bad_host in ("0.0.0.0", "192.168.1.10", "::", "example.com"):
        with pytest.raises(ValueError):
            create_server(host=bad_host, port=0, root_dir=REPO_ROOT)


def test_server_endpoints_headers_traversal_and_cartridge_api(tmp_path: Path):
    root = _seed_tmp_server_root(tmp_path)
    srv = create_server(host="127.0.0.1", port=0, root_dir=root)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        # 1. Static root / with CSP & nosniff headers
        status, headers, body = _http_get(port, "/")
        assert status == 200
        assert headers.get("content-security-policy") == CSP_HEADER
        assert headers.get("x-content-type-options") == "nosniff"
        assert headers.get("cache-control") == "no-store"
        assert b"Zoe Swellmark GAM-1" in body

        # 2. /api/health
        status, headers, body = _http_get(port, "/api/health")
        assert status == 200
        assert headers.get("content-security-policy") == CSP_HEADER
        health = json.loads(body.decode("utf-8"))
        assert health["status"] == "ok"
        assert health["loopback_only"] is True
        assert_constitutional_invariants(health["constitutional"])

        # 3. /api/bundle
        status, _h, body = _http_get(port, "/api/bundle")
        assert status == 200
        bundle = json.loads(body.decode("utf-8"))
        assert_constitutional_invariants(bundle["constitutional"])
        assert "functional_task" in bundle
        assert "cartridge_sessions" in bundle

        # 4. /api/cartridge/sessions
        status, _h, body = _http_get(port, "/api/cartridge/sessions")
        assert status == 200
        sess_payload = json.loads(body.decode("utf-8"))
        assert_constitutional_invariants(sess_payload["constitutional"])
        assert sess_payload["n_sessions"] == 2
        assert all(item["sha256_verified"] is True for item in sess_payload["sessions"])

        # 5. /api/cartridge/session/<subj>/<sess>
        status, _h, body = _http_get(port, "/api/cartridge/session/subj01/wk6_ctrl_v5")
        assert status == 200
        detail = json.loads(body.decode("utf-8"))
        assert_constitutional_invariants(detail["constitutional"])
        assert detail["sha256_verified"] is True
        assert detail["summary"]["schema_type"] == "session_summary"
        assert len(detail["events"]) == 4

        # 6. /api/cartridge/subject/<subj>
        status, _h, body = _http_get(port, "/api/cartridge/subject/subj01")
        assert status == 200
        prof = json.loads(body.decode("utf-8"))
        assert_constitutional_invariants(prof["constitutional"])
        assert prof["schema_type"] == "subject_profile"
        assert prof["longitudinal_delta"]["n_sessions"] == 2

        # 7. Path traversal & invalid identifier blocking
        for bad_path in (
            "/../README.md",
            "/%2e%2e/README.md",
            "/api/cartridge/session/..%2fetc/passwd",
            "/api/cartridge/subject/..%2fetc",
            "/api/cartridge/session/subj01/bad$id",
        ):
            bad_status, _h, _b = _http_get(port, bad_path)
            assert bad_status in (400, 403), f"Expected 400/403 for {bad_path}, got {bad_status}"

        # 8. Missing resources return 404
        s404, _h, _b = _http_get(port, "/api/cartridge/session/subj99/missing")
        assert s404 == 404
        s404_subj, _h, _b = _http_get(port, "/api/cartridge/subject/subj99")
        assert s404_subj == 404

        # 9. Tampered session fails verification with 422
        tamper_path = root / "autonomy_data" / "subjects" / "subj01" / "sessions" / "wk1_ctrl_v4" / "summary.json"
        tampered = json.loads(tamper_path.read_text(encoding="utf-8"))
        tampered["overall"]["mean_p"] = 0.9999
        tamper_path.write_text(json.dumps(tampered, indent=2) + "\n", encoding="utf-8")
        s422, _h, body_422 = _http_get(port, "/api/cartridge/session/subj01/wk1_ctrl_v4")
        assert s422 == 422
        err_payload = json.loads(body_422.decode("utf-8"))
        assert err_payload["sha256_verified"] is False
    finally:
        srv.shutdown()
        srv.server_close()


def _verify_addendum_sections_on_page(page, expected_prefix: str) -> None:
    # Section 4b: walk_carry_place card + SVG + table
    ft_sec = page.locator("#functionalTaskSection")
    assert ft_sec.count() == 1
    assert "walk_carry_place" in ft_sec.inner_text()

    ft_svg_shapes = page.locator("#functionalTaskSvg rect, #functionalTaskSvg line").count()
    assert ft_svg_shapes >= 16, f"Expected populated functionalTaskSvg bars, got {ft_svg_shapes}"

    ft_rows = page.locator("#functionalTaskTableBody tr")
    assert ft_rows.count() == 2
    ft_table_text = page.locator("#functionalTaskTableBody").inner_text()
    assert "ctrl_v4" in ft_table_text and "ctrl_v5" in ft_table_text

    # Section 4c: Offline Autonomy Cartridge Browser
    cart_sec = page.locator("#cartridgeBrowserSection")
    assert cart_sec.count() == 1
    sel = page.locator("#cartridgeSessionSelect")
    opts = sel.locator("option")
    assert opts.count() >= 2

    badge_text = page.locator("#cartridgeVerifyBadge").inner_text()
    assert "VERIFIED" in badge_text

    group_rows = page.locator("#cartridgeGroupTableBody tr")
    assert group_rows.count() >= 2
    assert "walk_carry_place" in page.locator("#cartridgeGroupTableBody").inner_text()

    # Switching cartridge session updates callout
    before_callout = page.locator("#cartridgeStatusCallout").inner_text()
    second_val = opts.nth(1).get_attribute("value")
    assert second_val is not None
    sel.select_option(second_val)
    page.wait_for_timeout(150)
    after_callout = page.locator("#cartridgeStatusCallout").inner_text()
    assert after_callout != before_callout


def test_ui_addendum_file_uri_and_loopback_http_parity(tmp_path: Path):
    # 1. Verify file:// mode for dashboard/index.html and port_bundle/index.html
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu"],
        )
        for rel_entry in ("dashboard/index.html", "port_bundle/index.html"):
            url = (REPO_ROOT / rel_entry).as_uri()
            console_errors: list[str] = []
            page_errors: list[str] = []
            external_requests: list[str] = []

            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.on(
                "request",
                lambda req: external_requests.append(req.url)
                if not (req.url.startswith("file://") or req.url.startswith("data:"))
                else None,
            )
            page.goto(url, wait_until="load")
            page.wait_for_timeout(250)

            assert not console_errors, f"Console errors on {rel_entry}: {console_errors}"
            assert not page_errors, f"Page errors on {rel_entry}: {page_errors}"
            assert not external_requests, f"External requests on {rel_entry}: {external_requests}"
            _verify_addendum_sections_on_page(page, "file://")
            page.close()

        # 2. Verify http://127.0.0.1:<port>/index.html served by server.py + FileReader upload
        root = _seed_tmp_server_root(tmp_path)
        srv = create_server(host="127.0.0.1", port=0, root_dir=root)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            http_origin = f"http://127.0.0.1:{port}/"
            console_errors = []
            page_errors = []
            external_requests = []

            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.on(
                "request",
                lambda req: external_requests.append(req.url)
                if not (req.url.startswith(http_origin) or req.url.startswith("data:"))
                else None,
            )
            page.goto(f"{http_origin}index.html", wait_until="load")
            page.wait_for_timeout(350)

            assert not console_errors, f"Console errors on loopback HTTP: {console_errors}"
            assert not page_errors, f"Page errors on loopback HTTP: {page_errors}"
            assert not external_requests, f"External requests on loopback HTTP: {external_requests}"
            _verify_addendum_sections_on_page(page, http_origin)
            assert "Loopback API" in page.locator("#cartridgeStatusCallout").inner_text()

            # Test offline FileReader upload of a local summary.json
            local_summary = {
                "schema_type": "session_summary",
                "schema_version": "1.0.0",
                "constitutional": CONSTITUTIONAL_FRAMING.to_dict(),
                "subject_id": "subj_local_test",
                "session_id": "wk8_local_upload",
                "controller_version": "ctrl_v5",
                "week_of_rehab": 8,
                "overall": {
                    "n_events": 10,
                    "mean_p": 0.91,
                    "k_phi": {"uniform": 0.91, "early": 0.93, "late": 0.72, "luxury": 0.65},
                },
                "per_event_group": {
                    "walk_carry_place": {
                        "n_events": 10,
                        "mean_p": 0.91,
                        "a_tilde_050": 1.0,
                        "a_tilde_070": 1.0,
                        "a_tilde_085": 0.8,
                        "k_phi": {"uniform": 0.91, "early": 0.93, "late": 0.72, "luxury": 0.65},
                        "safety_violation_count": 0,
                        "torque_saturated_count": 0,
                    }
                },
            }
            local_json_path = tmp_path / "local_summary.json"
            local_json_path.write_text(json.dumps(local_summary), encoding="utf-8")
            page.locator("#cartridgeFileInput").set_input_files(str(local_json_path))
            page.wait_for_timeout(200)

            assert "CONSTITUTIONAL OK" in page.locator("#cartridgeVerifyBadge").inner_text()
            assert "subj_local_test" in page.locator("#cartridgeStatusCallout").inner_text()
            page.close()
        finally:
            srv.shutdown()
            srv.server_close()

        browser.close()
