"""Regression tests for reproducible Gate 2 Challenger findings in zoe_studio."""
from __future__ import annotations

import http.client
import json
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import numpy as np
from PIL import Image
import pytest

from zoe_studio.aesthetics_extractor import contrast_ratio, extract_style_ingredient
from zoe_studio.creative_director import review_studio_state
from zoe_studio.engine import StudioEngine
from zoe_studio.server import MAX_BODY_BYTES, create_studio_server


def test_wcag_dark_surface_luminance_ceiling_on_noise_and_saturated_surface() -> None:
    """Dark theme must guarantee ink_on_surface >= 7.0 even when raw surface luminance is 0.10-0.12."""
    rng = np.random.default_rng(42)
    noise_arr = rng.integers(0, 256, size=(160, 160, 3), dtype=np.uint8)
    card = extract_style_ingredient(Image.fromarray(noise_arr, mode="RGB"), title="RGB Noise")

    assert card["wcag_audit"]["all_pass"] is True
    assert card["wcag_audit"]["dark"]["passes"] is True
    dark = card["themes"]["dark"]
    assert contrast_ratio(dark["ink"], dark["surface"]) >= 7.0
    assert contrast_ratio(dark["ink"], dark["ground"]) >= 7.0


def test_creative_director_copy_budget_failures_affect_passed_and_score(isolated_engine: StudioEngine) -> None:
    """Severe copy budget & hype-word violations must prevent passed=True / Exemplary 99/100."""
    status = isolated_engine.get_status()
    card = next(c for c in status["vault"] if c["id"] == "preset_daylight_botanical_vellum")
    seq = isolated_engine.update_sequence({"primary_style_card_id": card["id"], "theme_mode": "light"})
    shot = seq["shots"][0]

    review = review_studio_state(
        style_card=card,
        shot=shot,
        sequence=seq,
        density_mode="luxury",
        section_type="hero",
        copy_payload={
            "headline": "Very Extremely Revolutionary Insane Super Long Headline Exceeding Seven Words",
            "cta": "Click Here Right Now For Free",
            "paragraphs": [" ".join(["really"] * 80)],
            "hooks_count": 0,
        },
    )
    assert review["copy_budget"]["passed"] is False
    assert review["passed"] is False
    assert review["grade"] != "Exemplary"


def test_server_audio_invalid_sample_rate_returns_400_json(isolated_engine: StudioEngine) -> None:
    """Non-integer or null sample_rate on /api/audio/render must return HTTP 400 JSON, not drop socket."""
    srv = create_studio_server(host="127.0.0.1", port=0, engine=isolated_engine)
    host, port = srv.server_address[:2]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        for bad_sr in ("bad", None):
            req = Request(
                f"http://{host}:{port}/api/audio/render",
                data=json.dumps({"sample_rate": bad_sr}).encode("utf-8"),
                method="POST",
                headers={"Content-Type": "application/json"},
            )
            with pytest.raises(HTTPError) as exc:
                urlopen(req, timeout=10)
            assert exc.value.code == 400
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=3)


def test_sequence_update_rejects_malformed_and_nan_focal_anchor(isolated_engine: StudioEngine) -> None:
    """Malformed or non-finite focal_anchor must raise ValueError / HTTP 400 instead of AttributeError or silent NaN coercion."""
    srv = create_studio_server(host="127.0.0.1", port=0, engine=isolated_engine)
    host, port = srv.server_address[:2]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        for bad_anchor in ("bad", {"x": "nan", "y": 0.5}):
            req = Request(
                f"http://{host}:{port}/api/sequence/update",
                data=json.dumps({"updates": {"shots": [{"focal_anchor": bad_anchor}]}}).encode("utf-8"),
                method="POST",
                headers={"Content-Type": "application/json"},
            )
            with pytest.raises(HTTPError) as exc:
                urlopen(req, timeout=10)
            assert exc.value.code == 400
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=3)


def test_server_oversized_real_body_returns_413_cleanly(isolated_engine: StudioEngine) -> None:
    """HTTP/1.1 413 on unread oversized body must set Connection: close so keep-alive connections aren't desynced."""
    srv = create_studio_server(host="127.0.0.1", port=0, engine=isolated_engine)
    host, port = srv.server_address[:2]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        conn = http.client.HTTPConnection(host, port, timeout=5)
        conn.request(
            "POST",
            "/api/extract",
            body=b"{}",
            headers={
                "Content-Type": "application/json",
                "Content-Length": str(MAX_BODY_BYTES + 128),
            },
        )
        r1 = conn.getresponse()
        r1.read()
        assert r1.status == 413
        assert (r1.getheader("Connection") or "").lower() == "close"

        # Follow-up request via http.client must succeed (200) rather than 501 stream desync
        conn.request("GET", "/api/status")
        r2 = conn.getresponse()
        r2.read()
        assert r2.status == 200
        conn.close()
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=3)
