"""Addendum #2 verification tests: 3-phase p_arm, UL-01/UL-02 forms, GEMZ desk, safety alerts, and PDF checksum."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import pytest

from zoe_gam1.arm_robot import ArmScoringConfig, ArmTrialEpisode, score_arm_cycle
from zoe_gam1.constitution import assert_constitutional_invariants
from zoe_gam1.gemz_desk import (
    GEMZ_MENU_ITEMS,
    VALID_GEMZ_THEMES,
    build_gemz_desk_plate,
    render_autocon_ascii_pane,
    render_gemz_desk_svg,
)
from zoe_gam1.safety_alerts import (
    ALERT_CODE_ADVISORY_PAUSE_REVIEW,
    evaluate_session_safety_drift,
    evaluate_subject_alerts,
)

sync_playwright = pytest.importorskip("playwright.sync_api").sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[1]
CHROME_PATH = "/usr/bin/google-chrome"
REF_PDF_PATH = Path("/home/cowboy/Downloads/upperlimbrehabforms.pdf")
REF_PDF_SHA256 = "6cb2d901c56e8006e2b237562dee17fdaa48806b0b807b1e9b349ba0f6be24c2"

EXPECTED_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data:; object-src 'none'; base-uri 'self'"
)
FORBIDDEN_NAME_TOKEN_SHA256 = {
    "4da7f1a0c85da550df11f32ee21e48126a15f4f9ca03cc7987eef38e83ce851e",
    "a6b70a8a5074fc12ed70d61d05fffa30a5bec120ed140cf009b8a6302328360b",
    "34550715062af006ac4fab288de67ecb44793c3a05c475227241535f6ef7a81b",
}
FORBIDDEN_CDN_HOSTS = (
    "fonts.googleapis.com",
    "fonts.gstatic.com",
    "unpkg.com",
    "cdn.jsdelivr.net",
    "cdnjs.cloudflare.com",
    "stackpath.bootstrapcdn.com",
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _assert_clean_text(text: str, label: str) -> None:
    assert "\u2014" not in text, f"Forbidden U+2014 em dash in {label}"
    for token in re.findall(r"[a-zA-Z]+", text):
        digest = hashlib.sha256(token.lower().encode("utf-8")).hexdigest()
        assert digest not in FORBIDDEN_NAME_TOKEN_SHA256, (
            f"Forbidden personal name token in {label}"
        )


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


_FORM_DOM_CHECK_JS = """
() => {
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

  const proseMetrics = Array.from(document.querySelectorAll("p, .measure"))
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
      return { lhRatio: lh / fs, measureCh: mw / chPx };
    });

  const controls = Array.from(
    document.querySelectorAll("a.nav-pill, label.check-option, input.text-input, input.score-input, textarea.textarea-input")
  )
    .filter(el => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0;
    })
    .map(el => {
      const r = el.getBoundingClientRect();
      return { tag: el.tagName, cls: el.className, width: r.width, height: r.height };
    });

  return { fg: fg ? [fg.r, fg.g, fg.b] : null, bg, proseMetrics, controls };
}
"""


def test_three_phase_arm_weights_curriculum_and_device_schema():
    early = ArmScoringConfig.early_phase()
    middle = ArmScoringConfig.middle_phase()
    late = ArmScoringConfig.late_phase()

    assert abs(early.validate_weights() - 1.0) < 1e-12
    assert abs(middle.validate_weights() - 1.0) < 1e-12
    assert abs(late.validate_weights() - 1.0) < 1e-12

    assert early.target_effort == pytest.approx(0.42, abs=1e-12)
    assert middle.target_effort == pytest.approx(0.67, abs=1e-12)
    assert late.target_effort == pytest.approx(0.58, abs=1e-12)
    assert (
        middle.w_task,
        middle.w_smoothness,
        middle.w_effort_balance,
        middle.w_compensation_control,
        middle.w_load_safety,
        middle.w_comfort_pain,
    ) == (0.28, 0.17, 0.18, 0.15, 0.10, 0.12)

    assert ArmScoringConfig.from_phase(0) == early
    assert ArmScoringConfig.from_phase("early") == early
    assert ArmScoringConfig.from_phase(1) == middle
    assert ArmScoringConfig.from_phase("middle") == middle
    assert ArmScoringConfig.from_phase("mid") == middle
    assert ArmScoringConfig.from_phase(2) == late
    assert ArmScoringConfig.from_phase("late") == late

    for bad_phase in (3, -1, "unknown", True):
        with pytest.raises(ValueError):
            ArmScoringConfig.from_phase(bad_phase)  # type: ignore[arg-type]

    # Legacy 2-phase default (three_phase=False) vs 3-phase (three_phase=True)
    assert ArmScoringConfig.curriculum_for_week(3, three_phase=False) == early
    assert ArmScoringConfig.curriculum_for_week(4, three_phase=False) == late

    assert ArmScoringConfig.curriculum_for_week(2, three_phase=True) == early
    assert ArmScoringConfig.curriculum_for_week(3, three_phase=True) == middle
    assert ArmScoringConfig.curriculum_for_week(4, three_phase=True) == middle
    assert ArmScoringConfig.curriculum_for_week(5, three_phase=True) == late

    # Episode.phase drives middle_phase when config is omitted
    ep_mid = ArmTrialEpisode(
        episode_id="arm_m",
        subject="subj07",
        session="wk3",
        controller_version="ctrl_v5",
        endpoint_error_m=0.008,
        task_success=1.0,
        jerk_norm=1.0,
        user_force_share=0.67,
        compensation_score=0.08,
        peak_shoulder_moment_norm=0.80,
        comfort_rating=0.90,
        pain_rating=0.05,
        phase="middle",
    )
    bd_mid = score_arm_cycle(ep_mid)
    assert bd_mid.components["effort_balance_score"] == pytest.approx(1.0, abs=1e-12)
    bd_early = score_arm_cycle(ep_mid, ArmScoringConfig.early_phase())
    assert bd_mid.components["effort_balance_score"] > bd_early.components["effort_balance_score"]

    # Validate devices/arm_rehab_r1.json 3-phase schema
    arm_json = json.loads((REPO_ROOT / "devices" / "arm_rehab_r1.json").read_text(encoding="utf-8"))
    assert_constitutional_invariants(arm_json["constitutional"])
    profiles = arm_json["scoring_profiles"]
    assert set(("early", "middle", "late")).issubset(profiles.keys())
    expected_targets = {"early": 0.42, "middle": 0.67, "late": 0.58}
    for name, expected_m in expected_targets.items():
        weights = profiles[name]["weights"]
        assert abs(sum(weights.values()) - 1.0) < 1e-12
        assert profiles[name]["tolerances"]["target_effort"] == pytest.approx(expected_m, abs=1e-12)


def test_forms_static_csp_hygiene_constitutional_and_playwright_render():
    forms_dir = REPO_ROOT / "forms"
    css_path = forms_dir / "forms.css"
    ul01_path = forms_dir / "form_ul01_setup.html"
    ul02_path = forms_dir / "form_ul02_daily_log.html"
    assert css_path.is_file() and ul01_path.is_file() and ul02_path.is_file()

    css_text = css_path.read_text(encoding="utf-8")
    _assert_clean_text(css_text, "forms/forms.css")
    assert "@media print" in css_text
    assert "http://" not in css_text.lower() and "https://" not in css_text.lower()
    for host in FORBIDDEN_CDN_HOSTS:
        assert host not in css_text.lower()

    for html_path, form_code in ((ul01_path, "FORM UL-01"), (ul02_path, "FORM UL-02")):
        html = html_path.read_text(encoding="utf-8")
        _assert_clean_text(html, str(html_path))
        assert EXPECTED_CSP in html
        assert '<link rel="stylesheet" href="forms.css"' in html
        assert "<style" not in html.lower()
        assert not re.search(r"\sstyle\s*=", html, flags=re.IGNORECASE)
        assert not re.search(r"\son[a-z]+\s*=", html, flags=re.IGNORECASE)
        assert "http://" not in html.lower() and "https://" not in html.lower()
        for host in FORBIDDEN_CDN_HOSTS:
            assert host not in html.lower()

        assert form_code in html
        assert "advisory_only=True" in html
        assert "clinical_action_authorized=False" in html
        assert "not a cleared medical device" in html.lower()
        assert "Treating Clinician" not in html
        assert "Patient ID" not in html

    # Headless Chrome Playwright file:// check
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu"],
        )
        for html_path in (ul01_path, ul02_path):
            console_errors: list[str] = []
            page_errors: list[str] = []
            external_reqs: list[str] = []

            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.on(
                "console",
                lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
            )
            page.on("pageerror", lambda exc: page_errors.append(str(exc)))
            page.on(
                "request",
                lambda req: external_reqs.append(req.url)
                if not (req.url.startswith("file://") or req.url.startswith("data:"))
                else None,
            )

            page.goto(html_path.as_uri(), wait_until="load")
            page.wait_for_timeout(150)

            assert not console_errors, f"Console errors on {html_path.name}: {console_errors}"
            assert not page_errors, f"Page errors on {html_path.name}: {page_errors}"
            assert not external_reqs, f"External requests on {html_path.name}: {external_reqs}"

            metrics = page.evaluate(_FORM_DOM_CHECK_JS)
            assert metrics["fg"] is not None
            assert _contrast_ratio(metrics["fg"], metrics["bg"]) >= 4.5
            assert len(metrics["proseMetrics"]) >= 1
            for pm in metrics["proseMetrics"]:
                assert 1.5 <= pm["lhRatio"] <= 1.72, f"Out-of-band line-height on {html_path.name}: {pm}"
                assert pm["measureCh"] <= 75.5, f"Out-of-band measure on {html_path.name}: {pm}"

            assert len(metrics["controls"]) >= 5
            for ctrl in metrics["controls"]:
                assert ctrl["height"] >= 43.9, f"Tap target < 44px height in {html_path.name}: {ctrl}"
                assert ctrl["width"] >= 43.9, f"Tap target < 44px width in {html_path.name}: {ctrl}"

            # Exercise radio/input interaction
            first_radio = page.locator("input[type='radio']").first
            if first_radio.count() == 1:
                first_radio.check()
                assert first_radio.is_checked()
            assert not console_errors
            assert not page_errors
            page.close()

        browser.close()


def test_gemz_desk_plates_svg_xml_menu_and_themes():
    scores = [0.64, 0.72, 0.79, 0.85, 0.88, 0.91, 0.94, 0.96]
    autocon_text = render_autocon_ascii_pane(
        scores,
        subject_id="subj07",
        session_id="wk6_ctrl_v5",
        p_type="ARM_REACH",
        lens="late",
    )
    assert "# AUTOCON v1 (RESEARCH ONLY)" in autocon_text
    assert "# advisory_only=true clinical_action_authorized=false" in autocon_text
    assert "[0.0-0.1)" in autocon_text and "[0.9-1.0]" in autocon_text

    assert set(VALID_GEMZ_THEMES) == {"gem_classic", "viewmax_sm124"}
    with pytest.raises(ValueError):
        build_gemz_desk_plate(theme="unknown_theme")

    for theme in VALID_GEMZ_THEMES:
        plate = build_gemz_desk_plate(
            subject_id="subj07",
            session_id="wk6_ctrl_v5",
            controller_version="ctrl_v5",
            lens="late",
            theme=theme,
            scores=scores,
            p_type="OVERALL",
        )
        assert plate.width == 960 and plate.height == 640
        assert plate.menu_items == ("Desk", "File", "Lenses", "Cartridge", "Autocon")
        assert plate.advisory_only is True
        assert plate.clinical_action_authorized is False
        assert len(plate.windows) == 4

        plate_dict = plate.to_dict()
        assert_constitutional_invariants(plate_dict["constitutional"])
        _assert_clean_text(json.dumps(plate_dict), f"gemz_desk_plate[{theme}]")

        svg = render_gemz_desk_svg(plate)
        _assert_clean_text(svg, f"gemz_desk_svg[{theme}]")
        root = ET.fromstring(svg)
        assert root.tag.endswith("svg")
        assert root.attrib["width"] == "960"
        assert root.attrib["height"] == "640"
        assert root.attrib["viewBox"] == "0 0 960 640"

        for menu_item in GEMZ_MENU_ITEMS:
            assert menu_item in svg
        assert "AUTOCON" in svg
        assert "[0.0-0.1)" in svg and "[0.9-1.0]" in svg
        assert "<polyline" in svg
        assert "advisory_only=True" in svg
        assert "clinical_action_authorized=False" in svg


def test_safety_alerts_nominal_drop_floor_and_flag_triggers():
    # 1. Nominal session
    nominal_scores = [0.76, 0.80, 0.82, 0.84, 0.86, 0.88, 0.90, 0.91]
    nom = evaluate_session_safety_drift(
        nominal_scores,
        subject_id="subj07",
        session_id="wk6_ctrl_v5",
        device="arm",
    )
    assert nom.status == "NOMINAL"
    assert nom.has_alerts is False
    assert nom.alerts == ()
    assert nom.advisory_only is True
    assert nom.clinical_action_authorized is False
    assert_constitutional_invariants(nom.to_dict()["constitutional"])

    # 2. Rolling A_0.50 drop >= 0.15 (while staying >= 0.60 so drop rule is isolated)
    # Baseline window [0..4] has A_0.50 = 1.00; window [2..6] has 1 score <= 0.50 -> A_0.50 = 0.80 (drop 0.20 >= 0.15)
    drop_scores = [0.85, 0.86, 0.82, 0.84, 0.88, 0.42, 0.80, 0.83]
    rep_drop = evaluate_session_safety_drift(
        drop_scores,
        subject_id="subj07",
        session_id="drop_sess",
        device="knee",
        window_size=5,
    )
    assert rep_drop.status == ALERT_CODE_ADVISORY_PAUSE_REVIEW
    assert rep_drop.has_alerts is True
    assert rep_drop.max_a_050_drop >= 0.15
    assert any("rolling_a050_drop>=0.15" in a.reasons for a in rep_drop.alerts)
    for alert in rep_drop.alerts:
        assert alert.alert_code == ALERT_CODE_ADVISORY_PAUSE_REVIEW
        assert alert.advisory_only is True
        assert alert.clinical_action_authorized is False

    # 3. Rolling A_0.50 < 0.60
    floor_scores = [0.40, 0.42, 0.45, 0.48, 0.49, 0.44]
    rep_floor = evaluate_session_safety_drift(floor_scores, window_size=5)
    assert rep_floor.status == ALERT_CODE_ADVISORY_PAUSE_REVIEW
    assert rep_floor.min_rolling_a_050 < 0.60
    assert any("rolling_a050<0.60" in a.reasons for a in rep_floor.alerts)

    # 4. >= 2 repeated safety/stability flags in rolling window
    high_scores = [0.85, 0.86, 0.87, 0.88, 0.89, 0.90]
    safety_flags = [
        {"joint_safety_violation": False},
        {"stability_intervention": True},
        {"joint_safety_violation": False},
        {"major_instability": True},
        {"joint_safety_violation": False},
        {"joint_safety_violation": False},
    ]
    rep_flags = evaluate_session_safety_drift(
        high_scores,
        safety_flags=safety_flags,
        window_size=5,
    )
    assert rep_flags.status == ALERT_CODE_ADVISORY_PAUSE_REVIEW
    assert any("repeated_safety_flags>=2" in a.reasons for a in rep_flags.alerts)

    # 5. >= 2 pain-gate flags (> 0.60)
    pain_ratings = [0.10, 0.65, 0.20, 0.72, 0.10, 0.15]
    rep_pain = evaluate_session_safety_drift(
        high_scores,
        pain_ratings=pain_ratings,
        window_size=5,
    )
    assert rep_pain.status == ALERT_CODE_ADVISORY_PAUSE_REVIEW
    assert any("repeated_pain_gate_flags>=2" in a.reasons for a in rep_pain.alerts)

    # 6. Subject aggregation and validation errors
    subj_agg = evaluate_subject_alerts(
        [
            {"subject_id": "subj07", "session_id": "s1", "device": "knee", "scores": nominal_scores},
            {"subject_id": "subj07", "session_id": "s2", "device": "knee", "scores": drop_scores},
            {"subject_id": "subj08", "session_id": "s1", "device": "arm", "scores": nominal_scores},
        ],
        subject_id="subj07",
    )
    assert subj_agg["n_sessions"] == 2
    assert subj_agg["alert_session_count"] == 1
    assert subj_agg["status"] == ALERT_CODE_ADVISORY_PAUSE_REVIEW
    assert subj_agg["advisory_only"] is True
    assert subj_agg["clinical_action_authorized"] is False

    with pytest.raises(ValueError):
        evaluate_session_safety_drift([0.8, 0.9], window_size=0)
    with pytest.raises(ValueError):
        evaluate_session_safety_drift([0.8, 0.9], safety_flags=[False])


def test_upperlimbrehabforms_pdf_checksum_unchanged():
    assert REF_PDF_PATH.is_file(), f"Missing read-only reference PDF: {REF_PDF_PATH}"
    assert _sha256_file(REF_PDF_PATH) == REF_PDF_SHA256
