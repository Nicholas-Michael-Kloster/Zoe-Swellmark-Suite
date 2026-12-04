"""Tests for voice_cues WAV synthesis and loopback server security, CSP, and API routes."""
from __future__ import annotations

import base64
import io
import json
import threading
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import wave

from PIL import Image, ImageDraw
import pytest

from zoe_studio.constants import CONSTITUTIONAL_INVARIANTS
from zoe_studio.engine import StudioEngine
from zoe_studio.renderer_adapter import RenderArtifact, RendererAdapter, SequenceArtifact, ValidationResult
from zoe_studio.server import MAX_BODY_BYTES, _assert_loopback_host, create_studio_server
from zoe_studio.voice_cues import build_audio_manifest, synthesize_mood_chime


class CustomE2ETestAdapter(RendererAdapter):
    adapter_id = "byo-json-summary"
    display_name = "BYO JSON Summary Adapter"
    supported_formats = ("json",)

    def validate_scene(self, scene_bundle: dict[str, Any]) -> ValidationResult:
        return ValidationResult(valid=True, adapter_id=self.adapter_id)

    def render_shot(self, shot: dict[str, Any], style_card: dict[str, Any], spatial_ir: dict[str, Any]) -> RenderArtifact:
        data = json.dumps({"shot_id": shot["shot_id"], "title": shot["title"]}).encode("utf-8")
        return RenderArtifact(
            shot_id=shot["shot_id"],
            format="json",
            mime_type="application/json",
            filename=f"{shot['shot_id']}_byo.json",
            data=data,
        )

    def render_sequence(self, scene_bundle: dict[str, Any]) -> SequenceArtifact:
        seq = scene_bundle["sequence"]
        cards = scene_bundle["style_cards"]
        primary = scene_bundle["primary_style_card"]
        shot_arts = [
            self.render_shot(s, cards.get(s["style_card_id"], primary), s["gem_spatial_ir"])
            for s in seq["shots"]
        ]
        summary = {"adapter": self.adapter_id, "shot_count": len(shot_arts)}
        return SequenceArtifact(
            adapter_id=self.adapter_id,
            sequence_id=seq["sequence_id"],
            primary_format="json",
            mime_type="application/json",
            filename=f"{seq['sequence_id']}_byo.json",
            data=json.dumps(summary).encode("utf-8"),
            shot_artifacts=shot_arts,
        )


def _http_get(url: str) -> tuple[int, dict[str, str], bytes]:
    with urlopen(url, timeout=10) as resp:
        return resp.status, dict(resp.headers.items()), resp.read()


def _http_post_json(url: str, payload: Any) -> tuple[int, dict[str, str], dict[str, Any]]:
    raw = json.dumps(payload).encode("utf-8")
    req = Request(url, data=raw, method="POST", headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=10) as resp:
        return resp.status, dict(resp.headers.items()), json.loads(resp.read().decode("utf-8"))


@pytest.fixture
def live_server(isolated_engine: StudioEngine):
    isolated_engine.register_adapter(CustomE2ETestAdapter())
    srv = create_studio_server(host="127.0.0.1", port=0, engine=isolated_engine)
    host, port = srv.server_address[:2]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://{host}:{port}", isolated_engine
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=3)


def test_voice_cues_wav_synthesis() -> None:
    chime = synthesize_mood_chime("teal", duration_sec=0.4, sample_rate=44100, stereo=True)
    assert chime.ndim == 2 and chime.shape[1] == 2

    shots = [
        {"shot_id": "s1", "title": "Opening", "duration_sec": 1.2, "audio_mood": "ruby"},
        {"shot_id": "s2", "title": "Closing", "duration_sec": 1.6, "audio_mood": "vellum"},
    ]
    wav_bytes, manifest = build_audio_manifest(shots, sample_rate=22050, stereo=False)
    assert manifest["constitutional"] == CONSTITUTIONAL_INVARIANTS
    assert manifest["honest_identity"]["sentience_claimed"] is False
    assert manifest["honest_identity"]["zoe_clone_claimed"] is False
    assert len(manifest["markers"]) == 2
    assert wav_bytes[:4] == b"RIFF"

    with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2
        assert wf.getframerate() == 22050
        assert wf.getnframes() > 22050


def test_loopback_host_enforcement() -> None:
    assert _assert_loopback_host("127.0.0.1") == "127.0.0.1"
    assert _assert_loopback_host("localhost") == "localhost"
    assert _assert_loopback_host("::1") == "::1"

    for bad in ("0.0.0.0", "192.168.1.50", "8.8.8.8", ""):
        with pytest.raises(ValueError, match="Refusing non-loopback"):
            _assert_loopback_host(bad)
        with pytest.raises(ValueError, match="Refusing non-loopback"):
            create_studio_server(host=bad, port=0)


def test_static_assets_csp_and_api_roundtrip(live_server) -> None:
    base_url, _ = live_server

    # Static SPA & CSP checks
    status, headers, html_bytes = _http_get(f"{base_url}/")
    assert status == 200
    csp = headers.get("Content-Security-Policy", "")
    assert "default-src 'self'" in csp
    assert "script-src 'self'" in csp
    assert "style-src 'self'" in csp
    assert "object-src 'none'" in csp

    html_txt = html_bytes.decode("utf-8")
    assert "<style" not in html_txt.lower()
    assert "style=" not in html_txt.lower()
    assert "\u2014" not in html_txt

    _, _, css_bytes = _http_get(f"{base_url}/studio.css")
    _, _, js_bytes = _http_get(f"{base_url}/studio.js")
    css_txt = css_bytes.decode("utf-8")
    js_txt = js_bytes.decode("utf-8")
    assert "\u2014" not in css_txt
    assert "\u2014" not in js_txt
    assert "innerHTML" not in js_txt
    assert ".style." not in js_txt

    # GET /api/status, /api/vault, /api/sequence, /api/plates/...
    _, _, st_raw = _http_get(f"{base_url}/api/status")
    st_json = json.loads(st_raw.decode("utf-8"))
    assert st_json["constitutional"] == CONSTITUTIONAL_INVARIANTS
    assert len(st_json["vault"]) == 4

    _, _, plate_bytes = _http_get(f"{base_url}/api/plates/nocturnal-ruby-folio.png")
    assert plate_bytes[:8] == b"\x89PNG\r\n\x1a\n"

    # POST /api/extract with synthetic PNG data URL + POST /api/vault/save
    img = Image.new("RGB", (180, 120), (242, 236, 224))
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, 160, 100], outline=(180, 44, 72), width=4)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    data_url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

    st_code, _, ext_resp = _http_post_json(
        f"{base_url}/api/extract",
        {"data_url": data_url, "title": "Synthetic Server Test", "save_to_vault": False},
    )
    assert st_code == 200
    card = ext_resp["card"]
    assert card["wcag_audit"]["all_pass"] is True

    _, _, save_resp = _http_post_json(f"{base_url}/api/vault/save", {"card": card})
    assert save_resp["ok"] is True

    # POST /api/sequence/update + POST /api/director/review
    _, _, seq_resp = _http_post_json(
        f"{base_url}/api/sequence/update",
        {"updates": {"primary_style_card_id": card["id"], "theme_mode": "light"}},
    )
    assert seq_resp["sequence"]["continuity"]["passed"] is True

    _, _, dir_resp = _http_post_json(
        f"{base_url}/api/director/review",
        {"stage": "polish", "goal": "Server API check"},
    )
    review = dir_resp["review"]
    assert review["total_laws"] == 10
    assert review["designer_autonomy"] is True
    assert review["advisory_only"] is True
    assert len(review["triage_matrix"]["columns"]) == 3

    # POST /api/render (built-in + BYO) and GET /api/artifacts/render/<id>
    for adapter_id in ("svg-folio", "json-ir-bundle", "byo-json-summary"):
        _, _, ren_resp = _http_post_json(f"{base_url}/api/render", {"adapter_id": adapter_id})
        assert ren_resp["ok"] is True
        aid = ren_resp["artifact_url"].rsplit("/", 1)[-1].split(".", 1)[0]
        art_status, _, art_bytes = _http_get(f"{base_url}/api/artifacts/render/{aid}")
        assert art_status == 200
        assert len(art_bytes) > 10

    # POST /api/audio/render & GET /api/audio/<id>.wav
    _, _, aud_resp = _http_post_json(f"{base_url}/api/audio/render", {"stereo": False})
    assert aud_resp["ok"] is True
    wav_status, _, wav_data = _http_get(f"{base_url}{aud_resp['audio_url']}")
    assert wav_status == 200
    assert wav_data[:4] == b"RIFF"


def test_server_rejects_nan_and_oversized_body(live_server) -> None:
    base_url, _ = live_server

    req_nan = Request(
        f"{base_url}/api/director/review",
        data=b'{"ui_metrics": {"prose_measure_ch": NaN}}',
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    with pytest.raises(HTTPError) as exc_nan:
        urlopen(req_nan, timeout=10)
    assert exc_nan.value.code == 400

    req_big = Request(
        f"{base_url}/api/extract",
        data=b"{}",
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Content-Length": str(MAX_BODY_BYTES + 1024),
        },
    )
    with pytest.raises(HTTPError) as exc_big:
        urlopen(req_big, timeout=10)
    assert exc_big.value.code == 413
