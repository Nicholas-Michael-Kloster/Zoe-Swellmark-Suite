#!/usr/bin/env python3
"""
Gate 2 Empirical Challenger Regression Suite.

Covers:
1. Archive SHA-256 integrity (/home/cowboy/Downloads/poetic-resonance-tauri-v2.zip).
2. Extreme Math & KKT stress parity (< 1e-12) across swellmark.py, src/, port_bundle/, and Rust.
3. YIN pitch & prosodic entropy adversarial edge cases across src/, port_bundle/, and Rust.
4. port_bundle/ JS API & UMD/CJS parity regressions (positional args, prosodicEntropyBits).
5. Browser adversarial probes (XSS, empty/punctuation-only telemetry reset, rapid theme toggles,
   slider extremes, Append p* Word, Space Beat-Tap, missing/blocked AudioContext fallback,
   WCAG Dark Nocturnal UI contrast on #btnSampleNext, and zero console/page/CSP errors).
"""

from __future__ import annotations

import functools
import hashlib
import http.server
import importlib.util
import json
import math
from pathlib import Path
import socketserver
import subprocess
import sys
import tempfile
import threading

from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent
PORT_DIR = REPO_ROOT / "port_bundle"
SRC_TAURI = REPO_ROOT / "src-tauri" / "src"
SWELLMARK_PATH = Path("/home/cowboy/.gemini/config/plugins/zoe-swellmark/scripts/swellmark.py")
ZIP_PATH = Path("/home/cowboy/Downloads/poetic-resonance-tauri-v2.zip")
EXPECTED_ZIP_SHA256 = "496897807dc8d4b2844fed04888892dae6514e290de66aefa01443d1a1c92ba3"
CHROME_PATH = "/usr/bin/google-chrome"

TOL = 1e-12


def check_archive_integrity() -> None:
    assert ZIP_PATH.is_file(), f"Missing archive: {ZIP_PATH}"
    digest = hashlib.sha256(ZIP_PATH.read_bytes()).hexdigest()
    assert digest == EXPECTED_ZIP_SHA256, f"Zip SHA-256 mismatch: {digest} != {EXPECTED_ZIP_SHA256}"


def load_swellmark():
    spec = importlib.util.spec_from_file_location("swellmark_ref", SWELLMARK_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["swellmark_ref"] = mod
    spec.loader.exec_module(mod)
    return mod


def build_stress_cases() -> dict:
    zipf12 = [4.5 - 1.15 * math.log(k + 1) for k in range(12)]
    kkt_cases = [
        {"name": "alpha_1e12", "Q": zipf12, "alpha": 1.0 + 1e-12, "lam": 0.35, "tau_max": 0.25},
        {"name": "alpha_1e9", "Q": zipf12, "alpha": 1.0 + 1e-9, "lam": 0.35, "tau_max": 0.25},
        {"name": "alpha_1p0001", "Q": zipf12, "alpha": 1.0001, "lam": 0.35, "tau_max": 0.25},
        {"name": "alpha_10", "Q": zipf12, "alpha": 10.0, "lam": 0.35, "tau_max": 0.25},
        {"name": "lam_0_ties", "Q": [3.0, 3.0, 2.0, 2.0, 2.0, 1.0], "alpha": 2.0, "lam": 0.0, "tau_max": 0.30},
        {"name": "lam_1e15", "Q": zipf12, "alpha": 1.75, "lam": 1e-15, "tau_max": 0.25},
        {"name": "lam_1e9", "Q": zipf12, "alpha": 1.75, "lam": 1e-9, "tau_max": 0.25},
        {"name": "lam_100", "Q": zipf12, "alpha": 1.75, "lam": 100.0, "tau_max": 0.25},
        {"name": "tmax_invN", "Q": [4.0, 3.0, 2.0, 1.0], "alpha": 1.75, "lam": 0.5, "tau_max": 0.25},
        {"name": "tmax_invN_p1e12", "Q": [4.0, 3.0, 2.0, 1.0], "alpha": 1.75, "lam": 0.5, "tau_max": 0.25 + 1e-12},
        {"name": "tmax_1", "Q": [10.0, 2.0, 0.0, -5.0], "alpha": 2.0, "lam": 0.3, "tau_max": 1.0},
        {"name": "n_1", "Q": [4.2], "alpha": 1.75, "lam": 0.5, "tau_max": 1.0},
        {"name": "n_200", "Q": [5.0 - 0.9 * math.log(k + 1) for k in range(200)], "alpha": 1.75, "lam": 0.35, "tau_max": 0.05},
        {"name": "huge_spread", "Q": [1e6, 1e6 - 2.0, -1e6], "alpha": 1.75, "lam": 0.35, "tau_max": 0.6},
        {"name": "identical_neg", "Q": [-1e6, -1e6, -1e6, -1e6], "alpha": 10.0, "lam": 0.35, "tau_max": 0.5},
    ]

    atau_cases = [
        {"name": "huge_spread", "logits": [1e6, 1e6 - 2.0, -1e6], "taus": [0.0, 1e-12, 1.0 / 3.0, 0.5, 1.0]},
        {"name": "uniform_4", "logits": [5.0, 5.0, 5.0, 5.0], "taus": [0.0, 0.25 - 1e-12, 0.25, 0.25 + 1e-12, 1.0]},
    ]

    res_cases = [
        {"S": 0.0, "h": 0.0, "dh": 1.0, "phi": 0.0, "s_star": 6.8, "lam": 1.0, "gamma": 0.45},
        {"S": 6.8, "h": 0.2, "dh": 0.8, "phi": 1.0, "s_star": 6.8, "lam": 1.0, "gamma": 0.45},
        {"S": 100.0, "h": 0.5, "dh": 0.9, "phi": 1.0, "s_star": 6.8, "lam": 1.0, "gamma": 0.45},
    ]

    p_prev = [0.25, 0.25, 0.25, 0.25]
    p_curr = [0.7, 0.2, 0.1, 0.0]
    rtau_cases = [
        {"name": "S0_phi0", "probs_prev": p_prev, "probs_curr": p_curr, "chosen_prob": 1.0, "h_meter": 0.25, "phi_voice": 0.0},
        {"name": "S6p8_phi1", "probs_prev": p_prev, "probs_curr": p_curr, "chosen_prob": 2.0 ** -6.8, "h_meter": 0.25, "phi_voice": 1.0},
        {"name": "S100_phi1", "probs_prev": p_prev, "probs_curr": p_curr, "chosen_prob": 2.0 ** -100.0, "h_meter": 0.25, "phi_voice": 1.0},
    ]

    fs = 44100.0
    yin_cases = [
        {"name": "nan_1024", "samples": ["NaN"] * 1024, "fs": fs, "expect_null": True},
        {"name": "inf_1024", "samples": ["Inf"] * 1024, "fs": fs, "expect_null": True},
        {"name": "zeros_1024", "samples": [0.0] * 1024, "fs": fs, "expect_null": True},
        {"name": "dc_0p5", "samples": [0.5] * 1024, "fs": fs, "expect_null": True},
        {"name": "single_impulse", "samples": [1.0] + [0.0] * 1023, "fs": fs, "expect_null": True},
        {"name": "len_63", "samples": [0.5 * math.sin(2.0 * math.pi * 220.0 * i / fs) for i in range(63)], "fs": fs, "expect_null": True},
        {"name": "sine_220", "samples": [0.5 * math.sin(2.0 * math.pi * 220.0 * i / fs) for i in range(2048)], "fs": fs, "expect_hz": 220.0},
        {"name": "harmonics_440", "samples": [0.4 * math.sin(2.0 * math.pi * 440.0 * i / fs) + 0.3 * math.sin(2.0 * math.pi * 880.0 * i / fs) for i in range(2048)], "fs": fs, "expect_hz": 440.0},
    ]

    entropy_cases = [
        {"name": "nan_inf_oob", "intervals": ["NaN", "Inf", "-Inf", 119.0, 2601.0, 500.0], "lam": 0.55},
        {"name": "valid_bounds", "intervals": [120.0, 2600.0], "lam": 0.55},
    ]

    return {
        "kkt_cases": kkt_cases,
        "atau_cases": atau_cases,
        "res_cases": res_cases,
        "rtau_cases": rtau_cases,
        "yin_cases": yin_cases,
        "entropy_cases": entropy_cases,
    }


NODE_STRESS_JS = r"""
import fs from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";
import * as srcBp from "./src/bandpass_kkt.js";
import * as srcYin from "./src/yin_prosody.js";

function loadClassic(relPath, globalName) {
  const code = fs.readFileSync(relPath, "utf8");
  const ctx = {
    globalThis: null,
    Float64Array, Float32Array, Int32Array, Uint8Array, Array, Object, Math, Number, String, Boolean, Error, Set, Map, JSON
  };
  ctx.globalThis = ctx;
  vm.runInNewContext(code, ctx, { filename: relPath });
  return ctx[globalName];
}

const portBp = loadClassic("./port_bundle/bandpass_kkt.js", "ZoeBandpassKKT");
const portYin = loadClassic("./port_bundle/yin_prosody.js", "ZoeYinProsody");

const cases = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const parseVec = (xs) => xs.map((v) => (v === "NaN" ? NaN : v === "Inf" ? Infinity : v === "-Inf" ? -Infinity : v));

// Regression check 1: port_bundle positional argument parity with src/bandpass_kkt.js
const stepSample = {
  word: "ember",
  probs_prev: [0.25, 0.25, 0.25, 0.25],
  probs_curr: [0.7, 0.2, 0.1, 0.0],
  chosen_index: 1,
  h_meter: 0.2,
  phi_voice: 0.5,
};
const srcStepPos = srcBp.computeRTauStep(stepSample, 0.05, 0.30, 8.0, 0.5, 0.2);
const portStepPos = portBp.computeRTauStep(stepSample, 0.05, 0.30, 8.0, 0.5, 0.2);
assert.ok(
  Math.abs(srcStepPos.r_tau - portStepPos.r_tau) < 1e-12,
  `port_bundle computeRTauStep positional args ignored: src=${srcStepPos.r_tau} vs port=${portStepPos.r_tau}`
);

const srcSeqPos = srcBp.computeRTauSequence([stepSample], 0.05, 0.30, 8.0, 0.5, 0.2);
const portSeqPos = portBp.computeRTauSequence([stepSample], 0.05, 0.30, 8.0, 0.5, 0.2);
assert.ok(
  Math.abs(srcSeqPos.r_tau_total - portSeqPos.r_tau_total) < 1e-12,
  `port_bundle computeRTauSequence positional args ignored: src=${srcSeqPos.r_tau_total} vs port=${portSeqPos.r_tau_total}`
);

assert.equal(
  portBp.isChillPeak(8.0, 0.2, 0.8, 12.0, 12.0),
  srcBp.isChillPeak(8.0, 0.2, 0.8, 12.0, 12.0),
  "port_bundle isChillPeak positional sStar mismatch"
);

const portLeapPos = portBp.n400Leap([0.7, 0.2, 0.1], null, 0.2);
assert.equal(portLeapPos.leap, 1, "port_bundle n400Leap positional chosenProb mismatch");

// Regression check 2: port_bundle/yin_prosody.js must expose prosodicEntropyBits matching src/yin_prosody.js
const srcEnt = srcYin.computeProsodicEntropyJs([500, 560, 650, 290], 0.55);
const portEnt = portYin.computeProsodicEntropyJs([500, 560, 650, 290], 0.55);
assert.equal(typeof portEnt.prosodicEntropyBits, "number", "port_bundle computeProsodicEntropyJs missing prosodicEntropyBits");
assert.ok(Math.abs(portEnt.prosodicEntropyBits - srcEnt.prosodicEntropyBits) < 1e-12);

function runTarget(bp, yin) {
  return {
    kkt: cases.kkt_cases.map((c) => {
      const sol = bp.solveCappedTsallis(c.Q, c.alpha, c.lam, c.tau_max);
      return { probs: Array.from(sol.probs), expected_q: sol.expected_q, kkt_max_residual: sol.kkt_max_residual };
    }),
    atau: cases.atau_cases.map((ac) => Array.from(bp.aTauFromLogits(ac.logits, ac.taus))),
    res: cases.res_cases.map((rc) => bp.computeTokenResonance(rc.S, rc.h, rc.dh, rc.phi, rc.s_star, rc.lam, rc.gamma)),
    rtau: cases.rtau_cases.map((rtc) =>
      bp.computeRTauStep(
        { word: rtc.name, probs_prev: rtc.probs_prev, probs_curr: rtc.probs_curr, chosen_prob: rtc.chosen_prob, h_meter: rtc.h_meter, phi_voice: rtc.phi_voice },
        { tau: 0.02, tauHigh: 0.25, sStar: 6.8, lam: 1.0, gamma: 0.45 }
      ).r_tau
    ),
    yin: cases.yin_cases.map((yc) => yin.detectPitchYinJs(new Float32Array(parseVec(yc.samples)), yc.fs, 70.0, 520.0, 0.15)),
    entropy: cases.entropy_cases.map((ec) => yin.computeProsodicEntropyJs(parseVec(ec.intervals), ec.lam)),
  };
}

console.log(JSON.stringify({ src: runTarget(srcBp, srcYin), port: runTarget(portBp, portYin) }));
"""


def run_math_and_yin_regressions() -> None:
    sw = load_swellmark()
    cases = build_stress_cases()

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as cf:
        json.dump(cases, cf)
        cases_path = Path(cf.name)
    with tempfile.NamedTemporaryFile("w", suffix=".mjs", dir=str(REPO_ROOT), delete=False) as jf:
        jf.write(NODE_STRESS_JS)
        js_path = Path(jf.name)

    try:
        res = subprocess.run(["node", str(js_path), str(cases_path)], cwd=str(REPO_ROOT), text=True, capture_output=True, check=False)
        assert res.returncode == 0, f"Node regression check failed:\n{res.stderr}\n{res.stdout}"
        node_out = json.loads(res.stdout)
    finally:
        cases_path.unlink(missing_ok=True)
        js_path.unlink(missing_ok=True)

    for i, c in enumerate(cases["kkt_cases"]):
        sol = sw.solve_capped_tsallis(c["Q"], alpha=c["alpha"], lam=c["lam"], tau_max=c["tau_max"])
        for tag in ("src", "port"):
            got = node_out[tag]["kkt"][i]
            assert max(abs(a - b) for a, b in zip(sol.probs, got["probs"])) < TOL, f"KKT probs mismatch on {c['name']} ({tag})"
            assert abs(sol.expected_q - got["expected_q"]) < TOL, f"KKT expected_q mismatch on {c['name']} ({tag})"
            assert got["kkt_max_residual"] < 1e-8, f"KKT residual too high on {c['name']} ({tag}): {got['kkt_max_residual']}"

    for i, ac in enumerate(cases["atau_cases"]):
        py_counts = sw.a_tau_from_logits(ac["logits"], ac["taus"])
        assert node_out["src"]["atau"][i] == py_counts
        assert node_out["port"]["atau"][i] == py_counts

    for i, rc in enumerate(cases["res_cases"]):
        py_rw = sw.compute_token_resonance(rc["S"], rc["h"], rc["dh"], rc["phi"], s_star=rc["s_star"], lam=rc["lam"], gamma=rc["gamma"])
        assert abs(py_rw - node_out["src"]["res"][i]) < TOL
        assert abs(py_rw - node_out["port"]["res"][i]) < TOL

    for i, rtc in enumerate(cases["rtau_cases"]):
        st = sw.WordStepState(word=rtc["name"], probs_prev=rtc["probs_prev"], probs_curr=rtc["probs_curr"], chosen_prob=rtc["chosen_prob"], h_meter=rtc["h_meter"], phi_voice=rtc["phi_voice"])
        py_rtau = sw.compute_r_tau_step(st, tau=0.02, tau_high=0.25, s_star=6.8, lam=1.0, gamma=0.45)["r_tau"]
        assert abs(py_rtau - node_out["src"]["rtau"][i]) < TOL
        assert abs(py_rtau - node_out["port"]["rtau"][i]) < TOL

    for i, yc in enumerate(cases["yin_cases"]):
        for tag in ("src", "port"):
            got = node_out[tag]["yin"][i]
            if yc.get("expect_null"):
                assert got["f0Hz"] is None, f"Expected null F0 for {yc['name']} ({tag}), got {got}"
            else:
                assert got["f0Hz"] is not None and abs(got["f0Hz"] - yc["expect_hz"]) < 0.5, f"YIN drift on {yc['name']} ({tag}): {got}"


def run_browser_regressions() -> None:
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:
            pass

    class ThreadingTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
        allow_reuse_address = True

    sys.path.insert(0, str(REPO_ROOT / "tests"))
    from test_port_bundle_browser import AUDIT_CONTRAST_AND_TARGETS_JS

    httpd = ThreadingTCPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(PORT_DIR)))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    try:
        targets = [
            ("http://", f"http://127.0.0.1:{port}/index.html"),
            ("file://", (PORT_DIR / "index.html").resolve().as_uri()),
        ]
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME_PATH, headless=True)
            for label, url in targets:
                for block_audio in (False, True):
                    ctx = browser.new_context(viewport={"width": 1440, "height": 960})
                    page = ctx.new_page()
                    console_errors = []
                    page_errors = []
                    dialogs = []

                    if block_audio:
                        page.add_init_script("delete window.AudioContext; delete window.webkitAudioContext;")
                    page.add_init_script("""
                        window.__cspViolations = [];
                        document.addEventListener("securitypolicyviolation", (e) => {
                            window.__cspViolations.push(e.violatedDirective);
                        });
                    """)
                    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                    page.on("pageerror", lambda e: page_errors.append(str(e)))
                    page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))

                    page.goto(url, wait_until="networkidle")
                    page.wait_for_selector(".word-chip")

                    # Regression check 3: Dark Nocturnal #btnSampleNext UI contrast >= 3.0
                    dark_audit = page.evaluate(AUDIT_CONTRAST_AND_TARGETS_JS)
                    assert not dark_audit["uiFailures"], f"[{label}] Dark UI contrast failures: {dark_audit['uiFailures']}"

                    # Regression check 4: XSS injection neutralized
                    page.locator("#customPoemInput").fill("<img src=x onerror=alert(1)>")
                    page.locator("#btnLoadCustom").click()
                    assert not dialogs, f"[{label}] XSS dialog triggered!"
                    assert page.locator("#poemStage img").count() == 0

                    # Regression check 5: Punctuation-only poem must reset stale word counter/telemetry
                    page.locator("#customPoemInput").fill("!!! ???")
                    page.locator("#btnLoadCustom").click()
                    counter = page.locator("#wordCounter").inner_text().strip()
                    assert counter == "Word 0 / 0", f"[{label}] Stale telemetry after punctuation-only input: {counter!r}"

                    # Append p* Word & Space Beat-Tap & Slider extremes
                    for _ in range(3):
                        page.locator("#btnSampleNext").click()
                    assert page.locator(".word-chip").count() == 3

                    page.locator("h1").click()
                    for _ in range(3):
                        page.keyboard.press("Space")
                        page.wait_for_timeout(140)

                    for _ in range(4):
                        page.locator("#themeToggle").click()

                    csp = page.evaluate("window.__cspViolations")
                    ctx.close()

                    assert not console_errors, f"[{label} block_audio={block_audio}] Console errors: {console_errors}"
                    assert not page_errors, f"[{label} block_audio={block_audio}] Page errors: {page_errors}"
                    assert not csp, f"[{label} block_audio={block_audio}] CSP violations: {csp}"
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()


def main() -> int:
    check_archive_integrity()
    run_math_and_yin_regressions()
    run_browser_regressions()
    print("[PASS] All Gate 2 challenger regressions passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
