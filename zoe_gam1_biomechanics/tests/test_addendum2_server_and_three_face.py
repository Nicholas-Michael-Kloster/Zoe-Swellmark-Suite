"""Black-box acceptance tests for Addendum #2 server.py REST APIs, forms serving, byte sync, and Three-Face UI."""

from __future__ import annotations

from http.client import HTTPConnection
import json
from pathlib import Path
import threading
import xml.etree.ElementTree as ET

import pytest

from server import CSP_HEADER, create_server
from zoe_gam1.cartridge import build_autonomy_event, export_cartridge_session
from zoe_gam1.constitution import assert_constitutional_invariants
from zoe_gam1.safety_alerts import ALERT_CODE_ADVISORY_PAUSE_REVIEW

sync_playwright = pytest.importorskip("playwright.sync_api").sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[1]
CHROME_PATH = "/usr/bin/google-chrome"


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


def _seed_addendum2_server_root(tmp_path: Path) -> Path:
    """Create an isolated server root with symlinked dashboard/forms and deterministic cartridge sessions."""
    (tmp_path / "dashboard").symlink_to(REPO_ROOT / "dashboard")
    (tmp_path / "forms").symlink_to(REPO_ROOT / "forms")

    # Session 1 (wk1_ctrl_v4): triggers rolling A_0.50 safety drift advisory
    ev_wk1 = [
        build_autonomy_event(
            event_id=f"s1_knee_{idx:02d}",
            subject_id="subj07",
            session_id="wk1_ctrl_v4",
            controller_version="ctrl_v4",
            week_of_rehab=1,
            event_group="knee",
            device_id="knee_exo_v5",
            t_start_ms=idx * 1000,
            t_end_ms=(idx + 1) * 1000,
            p_score=score,
            safety_gate=1.0 if score >= 0.50 else 0.25,
            safety_flags={"joint_safety_violation": (score < 0.50)},
        )
        for idx, score in enumerate([0.82, 0.80, 0.78, 0.76, 0.74, 0.42, 0.39, 0.41])
    ]
    ev_wk1.extend(
        [
            build_autonomy_event(
                event_id="s1_ankle_00",
                subject_id="subj07",
                session_id="wk1_ctrl_v4",
                controller_version="ctrl_v4",
                week_of_rehab=1,
                event_group="ankle",
                device_id="ankle_exo_a1",
                t_start_ms=9000,
                t_end_ms=10000,
                p_score=0.58,
                safety_gate=1.0,
            ),
            build_autonomy_event(
                event_id="s1_hip_00",
                subject_id="subj07",
                session_id="wk1_ctrl_v4",
                controller_version="ctrl_v4",
                week_of_rehab=1,
                event_group="hip",
                device_id="hip_exo_h1",
                t_start_ms=10000,
                t_end_ms=11000,
                p_score=0.61,
                safety_gate=1.0,
            ),
            build_autonomy_event(
                event_id="s1_arm_00",
                subject_id="subj07",
                session_id="wk1_ctrl_v4",
                controller_version="ctrl_v4",
                week_of_rehab=1,
                event_group="arm",
                device_id="arm_rehab_r1",
                t_start_ms=11000,
                t_end_ms=12200,
                p_score=0.64,
                safety_gate=1.0,
            ),
            build_autonomy_event(
                event_id="s1_wcp_00",
                subject_id="subj07",
                session_id="wk1_ctrl_v4",
                controller_version="ctrl_v4",
                week_of_rehab=1,
                event_group="walk_carry_place",
                device_id="multi_joint_task",
                t_start_ms=12200,
                t_end_ms=27200,
                p_score=0.59,
                safety_gate=1.0,
            ),
        ]
    )

    # Session 2 (wk6_ctrl_v5): nominal high-autonomy across all 5 event groups
    ev_wk6 = [
        build_autonomy_event(
            event_id="s2_knee_00",
            subject_id="subj07",
            session_id="wk6_ctrl_v5",
            controller_version="ctrl_v5",
            week_of_rehab=6,
            event_group="knee",
            device_id="knee_exo_v5",
            t_start_ms=0,
            t_end_ms=1000,
            p_score=0.91,
            safety_gate=1.0,
        ),
        build_autonomy_event(
            event_id="s2_ankle_00",
            subject_id="subj07",
            session_id="wk6_ctrl_v5",
            controller_version="ctrl_v5",
            week_of_rehab=6,
            event_group="ankle",
            device_id="ankle_exo_a1",
            t_start_ms=1000,
            t_end_ms=2000,
            p_score=0.86,
            safety_gate=1.0,
        ),
        build_autonomy_event(
            event_id="s2_hip_00",
            subject_id="subj07",
            session_id="wk6_ctrl_v5",
            controller_version="ctrl_v5",
            week_of_rehab=6,
            event_group="hip",
            device_id="hip_exo_h1",
            t_start_ms=2000,
            t_end_ms=3000,
            p_score=0.89,
            safety_gate=1.0,
        ),
        build_autonomy_event(
            event_id="s2_arm_00",
            subject_id="subj07",
            session_id="wk6_ctrl_v5",
            controller_version="ctrl_v5",
            week_of_rehab=6,
            event_group="arm",
            device_id="arm_rehab_r1",
            t_start_ms=3000,
            t_end_ms=4200,
            p_score=0.93,
            safety_gate=1.0,
        ),
        build_autonomy_event(
            event_id="s2_wcp_00",
            subject_id="subj07",
            session_id="wk6_ctrl_v5",
            controller_version="ctrl_v5",
            week_of_rehab=6,
            event_group="walk_carry_place",
            device_id="multi_joint_task",
            t_start_ms=4200,
            t_end_ms=15200,
            p_score=0.90,
            safety_gate=1.0,
        ),
    ]

    export_cartridge_session(
        tmp_path,
        subject_id="subj07",
        session_id="wk1_ctrl_v4",
        controller_version="ctrl_v4",
        week_of_rehab=1,
        events=ev_wk1,
        created_utc="2026-12-04T20:10:00Z",
    )
    export_cartridge_session(
        tmp_path,
        subject_id="subj07",
        session_id="wk6_ctrl_v5",
        controller_version="ctrl_v5",
        week_of_rehab=6,
        events=ev_wk6,
        created_utc="2026-12-04T20:20:00Z",
    )
    return tmp_path


def _contrast_ratio(rgb_fg: list[int], rgb_bg: list[int]) -> float:
    def _rel_lum(rgb: list[int]) -> float:
        channels = []
        for c in rgb[:3]:
            s = c / 255.0
            channels.append(s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4)
        return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]

    l1 = _rel_lum(rgb_fg)
    l2 = _rel_lum(rgb_bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


_THREE_FACE_METRICS_JS = """
(panelSelector) => {
  function parseRgb(str) {
    const m = str.match(/rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)(?:,\\s*([\\d.]+))?\\)/);
    if (!m) return null;
    const a = m[4] === undefined ? 1.0 : parseFloat(m[4]);
    return { r: parseInt(m[1], 10), g: parseInt(m[2], 10), b: parseInt(m[3], 10), a };
  }
  function effectiveBg(el) {
    let cur = el;
    while (cur) {
      const bg = parseRgb(getComputedStyle(cur).backgroundColor);
      if (bg && bg.a > 0.9) return [bg.r, bg.g, bg.b];
      cur = cur.parentElement;
    }
    const rootBg = parseRgb(getComputedStyle(document.documentElement).backgroundColor);
    return rootBg ? [rootBg.r, rootBg.g, rootBg.b] : [255, 255, 255];
  }
  const bodyCs = getComputedStyle(document.body);
  const fg = parseRgb(bodyCs.color);
  const bg = effectiveBg(document.body);

  const scope = panelSelector ? document.querySelector(panelSelector) : document;
  const proseEls = Array.from(scope.querySelectorAll("p, .measure"));
  const proseMetrics = proseEls
    .filter(el => el.getBoundingClientRect().height > 0 && (el.textContent || "").trim().length > 20)
    .map(el => {
      const cs = getComputedStyle(el);
      const fs = parseFloat(cs.fontSize);
      const lh = parseFloat(cs.lineHeight);
      const canvas = document.createElement("canvas");
      const ctx = canvas.getContext("2d");
      ctx.font = cs.font || `${cs.fontSize} ${cs.fontFamily}`;
      const chPx = ctx.measureText("0").width || (fs * 0.55);
      const mw = cs.maxWidth && cs.maxWidth !== "none" ? parseFloat(cs.maxWidth) : el.getBoundingClientRect().width;
      return {
        text: (el.textContent || "").trim().slice(0, 32),
        lhRatio: lh / fs,
        measureCh: mw / chPx,
      };
    });

  const controls = Array.from(document.querySelectorAll("button, select, a.btn, [role='button']"))
    .filter(el => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0;
    })
    .map(el => {
      const r = el.getBoundingClientRect();
      return {
        tag: el.tagName,
        id: el.id || el.textContent.trim().slice(0, 28),
        width: r.width,
        height: r.height,
      };
    });

  return {
    theme: document.documentElement.getAttribute("data-theme") || "default",
    fg: fg ? [fg.r, fg.g, fg.b] : null,
    bg,
    proseMetrics,
    controls,
  };
}
"""


def test_dashboard_and_port_bundle_full_sync_including_forms():
    for filename in ("index.html", "styles.css", "app.js", "data.js"):
        dash_bytes = (REPO_ROOT / "dashboard" / filename).read_bytes()
        port_bytes = (REPO_ROOT / "port_bundle" / filename).read_bytes()
        assert dash_bytes == port_bytes, f"Root asset out of sync: {filename}"

    forms_src = REPO_ROOT / "forms"
    dash_forms = REPO_ROOT / "dashboard" / "forms"
    port_forms = REPO_ROOT / "port_bundle" / "forms"
    assert forms_src.is_dir() and dash_forms.is_dir() and port_forms.is_dir()

    expected_form_files = ("forms.css", "form_ul01_setup.html", "form_ul02_daily_log.html")
    assert set(p.name for p in dash_forms.iterdir() if p.is_file()) == set(expected_form_files)
    assert set(p.name for p in port_forms.iterdir() if p.is_file()) == set(expected_form_files)

    for fname in expected_form_files:
        src_bytes = (forms_src / fname).read_bytes()
        assert (dash_forms / fname).read_bytes() == src_bytes, f"dashboard/forms/{fname} mismatch"
        assert (port_forms / fname).read_bytes() == src_bytes, f"port_bundle/forms/{fname} mismatch"


def test_addendum2_rest_endpoints_and_forms_serving(tmp_path: Path):
    root = _seed_addendum2_server_root(tmp_path)
    srv = create_server(host="127.0.0.1", port=0, root_dir=root)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        # 1. /api/patients & /api/subjects
        for ep in ("/api/patients", "/api/subjects"):
            status, headers, body = _http_get(port, ep)
            assert status == 200
            assert headers.get("content-security-policy") == CSP_HEADER
            payload = json.loads(body.decode("utf-8"))
            assert_constitutional_invariants(payload["constitutional"])
            assert payload["n_patients"] >= 1
            ids = {row["subject_id"]: row for row in payload["patients"]}
            assert "subj07" in ids
            assert ids["subj07"]["display_label"] == "Anonymous 07"
            assert ids["subj07"]["n_sessions"] == 2
            assert payload["subjects"] == payload["patients"]

        # 2. /api/patient/<id>/sessions (+ 400 / 404)
        status, _h, body = _http_get(port, "/api/patient/subj07/sessions")
        assert status == 200
        sess_res = json.loads(body.decode("utf-8"))
        assert_constitutional_invariants(sess_res["constitutional"])
        assert sess_res["subject_id"] == "subj07"
        assert sess_res["display_label"] == "Anonymous 07"
        assert sess_res["n_sessions"] == 2
        assert [s["session_id"] for s in sess_res["sessions"]] == ["wk1_ctrl_v4", "wk6_ctrl_v5"]

        s400, _h, _b = _http_get(port, "/api/patient/bad$id/sessions")
        assert s400 == 400
        s404, _h, _b = _http_get(port, "/api/patient/subj999/sessions")
        assert s404 == 404

        # 3. /api/patient/<id>/session/<session_id>/summary (gemz_desk + svg + safety_alerts)
        status, _h, body = _http_get(port, "/api/patient/subj07/session/wk1_ctrl_v4/summary")
        assert status == 200
        sum_res = json.loads(body.decode("utf-8"))
        assert_constitutional_invariants(sum_res["constitutional"])
        assert sum_res["sha256_verified"] is True
        assert sum_res["summary"]["schema_type"] == "session_summary"
        assert sum_res["gemz_desk"]["schema_type"] == "gemz_desk_plate"
        assert_constitutional_invariants(sum_res["gemz_desk"]["constitutional"])
        assert len(sum_res["gemz_desk"]["windows"]) == 4

        svg_root = ET.fromstring(sum_res["gemz_desk_svg"])
        assert svg_root.tag.endswith("svg")
        assert "AUTOCON" in sum_res["gemz_desk_svg"]

        assert sum_res["safety_alerts"]["schema_type"] == "safety_drift_report"
        assert sum_res["safety_alerts"]["status"] == ALERT_CODE_ADVISORY_PAUSE_REVIEW
        assert sum_res["safety_alerts"]["advisory_only"] is True
        assert sum_res["safety_alerts"]["clinical_action_authorized"] is False

        s_bad_sess, _h, _b = _http_get(port, "/api/patient/subj07/session/bad$sess/summary")
        assert s_bad_sess == 400
        s_miss_sess, _h, _b = _http_get(port, "/api/patient/subj07/session/wk99_missing/summary")
        assert s_miss_sess == 404

        # 4. /api/patient/<id>/autonomy_trend?p_type=...
        for p_type in ("all", "overall", "knee", "ankle", "hip", "arm", "walk_carry_place"):
            status, _h, body = _http_get(port, f"/api/patient/subj07/autonomy_trend?p_type={p_type}")
            assert status == 200, f"Failed autonomy_trend for p_type={p_type}"
            tr = json.loads(body.decode("utf-8"))
            assert_constitutional_invariants(tr["constitutional"])
            assert tr["p_type"] == p_type
            assert tr["n_points"] == 2
            assert tr["deltas"]["latest_minus_earliest_mean_p"] > 0.0
            if p_type == "all":
                assert "per_event_group" in tr["trend"][0]

        s_bad_pt, _h, _b = _http_get(port, "/api/patient/subj07/autonomy_trend?p_type=invalid_modality")
        assert s_bad_pt == 400
        s_miss_pt, _h, _b = _http_get(port, "/api/patient/subj999/autonomy_trend?p_type=knee")
        assert s_miss_pt == 404

        # 5. /api/alerts/<id>
        status, _h, body = _http_get(port, "/api/alerts/subj07")
        assert status == 200
        al = json.loads(body.decode("utf-8"))
        assert_constitutional_invariants(al["constitutional"])
        assert al["subject_id"] == "subj07"
        assert al["status"] == ALERT_CODE_ADVISORY_PAUSE_REVIEW
        assert al["alert_session_count"] >= 1
        assert al["advisory_only"] is True
        assert al["clinical_action_authorized"] is False

        status_all, _h, body_all = _http_get(port, "/api/alerts/all")
        assert status_all == 200
        al_all = json.loads(body_all.decode("utf-8"))
        assert_constitutional_invariants(al_all["constitutional"])
        assert al_all["subject_id"] == "all"

        s_al_400, _h, _b = _http_get(port, "/api/alerts/bad$id")
        assert s_al_400 == 400
        s_al_404, _h, _b = _http_get(port, "/api/alerts/subj999")
        assert s_al_404 == 404

        # 6. /forms/ static serving with strict CSP and path-traversal protection
        for form_path, expected_mime, marker in (
            ("/forms/form_ul01_setup.html", "text/html", b"FORM UL-01"),
            ("/forms/form_ul02_daily_log.html", "text/html", b"FORM UL-02"),
            ("/forms/forms.css", "text/css", b"@media print"),
        ):
            st, hdrs, raw = _http_get(port, form_path)
            assert st == 200, f"Expected 200 for {form_path}, got {st}"
            assert hdrs.get("content-security-policy") == CSP_HEADER
            assert hdrs.get("x-content-type-options") == "nosniff"
            assert expected_mime in hdrs.get("content-type", "")
            assert marker in raw

        for bad_form in (
            "/forms/../README.md",
            "/forms/%2e%2e/README.md",
            "/forms/../../etc/passwd",
        ):
            st_bad, _h, _b = _http_get(port, bad_form)
            assert st_bad in (400, 403), f"Expected 400/403 for {bad_form}, got {st_bad}"
    finally:
        srv.shutdown()
        srv.server_close()


def _exercise_three_faces_on_page(page, *, is_http: bool) -> None:
    # 1. Fine-Press Web Dashboard: verify Section 4d (Safety Drift) and Section 4e (Forms UL-01/UL-02)
    sec_4d = page.locator("#safetyAlertsSection")
    assert sec_4d.count() == 1
    assert sec_4d.is_visible()
    assert "ADVISORY_PAUSE_REVIEW" in page.locator("#safetyAlertsCallout").inner_text()
    assert page.locator("#safetyAlertsTableBody tr").count() >= 2

    sec_4e = page.locator("#upperLimbFormsSection")
    assert sec_4e.count() == 1
    assert sec_4e.is_visible()
    assert page.locator("#armPhaseCardsGrid .phase-card-ui").count() == 3
    assert "FORM UL-02 Readout" in page.locator("#ul02ReadoutCallout").inner_text()

    ul01_link = sec_4e.locator("a[href='./forms/form_ul01_setup.html']")
    ul02_link = sec_4e.locator("a[href='./forms/form_ul02_daily_log.html']")
    assert ul01_link.count() == 1 and ul02_link.count() == 1

    # Verify both Light Daylight Vellum and Dark Nocturnal themes on Face 1
    for theme_step in range(2):
        metrics = page.evaluate(_THREE_FACE_METRICS_JS, "#faceDashboardPanel")
        assert metrics["fg"] is not None
        assert _contrast_ratio(metrics["fg"], metrics["bg"]) >= 4.5
        for ctrl in metrics["controls"]:
            assert ctrl["width"] >= 43.9, f"Face 1 control width < 44px: {ctrl}"
            assert ctrl["height"] >= 43.9, f"Face 1 control height < 44px: {ctrl}"
        assert len(metrics["proseMetrics"]) >= 3
        for pm in metrics["proseMetrics"]:
            assert 1.5 <= pm["lhRatio"] <= 1.72, f"Face 1 line-height out of range: {pm}"
            assert 45.0 <= pm["measureCh"] <= 75.5, f"Face 1 measure out of range: {pm}"
        if theme_step == 0:
            page.locator("#themeToggleBtn").click()
            page.wait_for_timeout(120)

    # Toggle back to initial light theme before inspecting Face 2 / Face 3
    page.locator("#themeToggleBtn").click()
    page.wait_for_timeout(120)

    # 2. Switch to Face 2: GEMZ VDI/AES Tiled Desk
    page.locator("#faceBtnGemz").click()
    page.wait_for_timeout(150)

    assert page.locator("#faceGemzPanel").is_visible()
    assert not page.locator("#faceDashboardPanel").is_visible()
    assert page.locator("#faceBtnGemz").get_attribute("aria-pressed") == "true"

    menubar_text = page.locator("#faceGemzPanel .gemz-menubar").inner_text()
    for menu_word in ("Desk", "File", "Lenses", "Cartridge", "Autocon", "RESEARCH ONLY"):
        assert menu_word in menubar_text

    assert "Knee Exo" in page.locator("#gemzWin1Pre").inner_text()
    assert "Walk-Carry-Place" in page.locator("#gemzWin1Pre").inner_text()
    assert page.locator("#gemzVdiSvg polyline").count() >= 1
    assert "# AUTOCON v1 (RESEARCH ONLY)" in page.locator("#gemzAutoconPre").inner_text()
    assert "[0.0-0.1)" in page.locator("#gemzAutoconPre").inner_text()
    assert "advisory_only=True" in page.locator("#gemzWin4Pre").inner_text()

    # Toggle GEM Classic <-> ViewMAX SM124 Monochrome
    assert page.locator("#gemzDeskFrame").get_attribute("data-gemz-theme") == "gem_classic"
    page.locator("#gemzThemeGroup button[data-gemz-theme='viewmax_sm124']").click()
    page.wait_for_timeout(120)
    assert page.locator("#gemzDeskFrame").get_attribute("data-gemz-theme") == "viewmax_sm124"
    assert "viewmax_sm124" in page.locator("#gemzStatusBar").inner_text()
    page.locator("#gemzThemeGroup button[data-gemz-theme='gem_classic']").click()
    page.wait_for_timeout(100)

    # Check Face 2 control sizes, measure, line-height, and contrast in both Light and Dark themes
    for theme_step in range(2):
        m2 = page.evaluate(_THREE_FACE_METRICS_JS, "#faceGemzPanel")
        assert _contrast_ratio(m2["fg"], m2["bg"]) >= 4.5
        for ctrl in m2["controls"]:
            assert ctrl["width"] >= 43.9, f"Face 2 control width < 44px: {ctrl}"
            assert ctrl["height"] >= 43.9, f"Face 2 control height < 44px: {ctrl}"
        for pm in m2["proseMetrics"]:
            assert 1.5 <= pm["lhRatio"] <= 1.72, f"Face 2 line-height out of range: {pm}"
            assert 45.0 <= pm["measureCh"] <= 75.5, f"Face 2 measure out of range: {pm}"
        if theme_step == 0:
            page.locator("#themeToggleBtn").click()
            page.wait_for_timeout(120)
    page.locator("#themeToggleBtn").click()
    page.wait_for_timeout(100)

    # 3. Switch to Face 3: CP/M AUTOCON Console
    page.locator("#faceBtnAutocon").click()
    page.wait_for_timeout(150)

    assert page.locator("#faceAutoconPanel").is_visible()
    assert not page.locator("#faceGemzPanel").is_visible()
    assert page.locator("#faceBtnAutocon").get_attribute("aria-pressed") == "true"

    sum_txt = page.locator("#autoconSummaryPre").inner_text()
    hist_txt = page.locator("#autoconHistPre").inner_text()
    trend_txt = page.locator("#autoconTrendPre").inner_text()
    assert "=== AUTOCON SUMMARY ===" in sum_txt
    assert "K_uniform" in sum_txt
    assert "=== AUTOCON HISTOGRAM ===" in hist_txt
    assert "[0.0-0.1)" in hist_txt and "[0.9-1.0]" in hist_txt
    assert "=== AUTOCON TREND ===" in trend_txt
    assert "SPARKLINE_MEAN" in trend_txt
    assert "SPARKLINE_K_LATE" in trend_txt

    # Exercise AUTOCON p_type token switching
    page.locator("#autoconPtypeGroup button[data-ptype='WALK_CARRY_PLACE']").click()
    page.wait_for_timeout(120)
    assert "p_type             : WALK_CARRY_PLACE" in page.locator("#autoconSummaryPre").inner_text()

    # Check Face 3 control sizes, measure, line-height, and contrast in both themes
    for theme_step in range(2):
        m3 = page.evaluate(_THREE_FACE_METRICS_JS, "#faceAutoconPanel")
        assert _contrast_ratio(m3["fg"], m3["bg"]) >= 4.5
        for ctrl in m3["controls"]:
            assert ctrl["width"] >= 43.9, f"Face 3 control width < 44px: {ctrl}"
            assert ctrl["height"] >= 43.9, f"Face 3 control height < 44px: {ctrl}"
        for pm in m3["proseMetrics"]:
            assert 1.5 <= pm["lhRatio"] <= 1.72, f"Face 3 line-height out of range: {pm}"
            assert 45.0 <= pm["measureCh"] <= 75.5, f"Face 3 measure out of range: {pm}"
        if theme_step == 0:
            page.locator("#themeToggleBtn").click()
            page.wait_for_timeout(120)

    # Switch back to Face 1 cleanly
    page.locator("#faceBtnDashboard").click()
    page.wait_for_timeout(100)
    assert page.locator("#faceDashboardPanel").is_visible()
    if is_http:
        assert "Loopback API" in page.locator("#cartridgeStatusCallout").inner_text()


def test_playwright_three_face_and_forms_over_file_uri_and_http(tmp_path: Path):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu"],
        )

        # A. file:// checks for both dashboard/index.html and port_bundle/index.html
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

            _exercise_three_faces_on_page(page, is_http=False)
            assert not console_errors, f"Console errors on {rel_entry}: {console_errors}"
            assert not page_errors, f"Page errors on {rel_entry}: {page_errors}"
            assert not external_requests, f"External requests on {rel_entry}: {external_requests}"
            page.close()

        # B. http://127.0.0.1:<port>/index.html + /forms/*.html over server.py
        root = _seed_addendum2_server_root(tmp_path)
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

            _exercise_three_faces_on_page(page, is_http=True)

            # Verify linked FORM UL-01 and FORM UL-02 render cleanly over loopback HTTP
            for form_rel, title_token in (
                ("forms/form_ul01_setup.html", "FORM UL-01"),
                ("forms/form_ul02_daily_log.html", "FORM UL-02"),
            ):
                page.goto(f"{http_origin}{form_rel}", wait_until="load")
                page.wait_for_timeout(150)
                assert title_token in page.locator("body").inner_text()

            assert not console_errors, f"Console errors over HTTP: {console_errors}"
            assert not page_errors, f"Page errors over HTTP: {page_errors}"
            assert not external_requests, f"External requests over HTTP: {external_requests}"
            page.close()
        finally:
            srv.shutdown()
            srv.server_close()

        browser.close()
