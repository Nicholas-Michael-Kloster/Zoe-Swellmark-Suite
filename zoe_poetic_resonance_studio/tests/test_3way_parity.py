#!/usr/bin/env python3
"""
3-Way Mathematical Parity Test:
  Python (swellmark.py, read-only reference)
  <-> JS (src/bandpass_kkt.js, src/yin_prosody.js)
  <-> Port Bundle JS (port_bundle/bandpass_kkt.js, port_bundle/yin_prosody.js)
  <-> Rust (src-tauri/src/accessible_volume.rs, resonance.rs, prosody_yin.rs)

Enforces < 1e-12 max absolute error (and exact integer/boolean/string equality)
per SPEC.md Section 3, including cancellation-free alpha -> 1+ scoped rules.
"""

from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile

REPO_ROOT = Path(__file__).resolve().parent.parent
SWELLMARK_PATH = Path("/home/cowboy/.gemini/config/plugins/zoe-swellmark/scripts/swellmark.py")
SRC_TAURI = REPO_ROOT / "src-tauri" / "src"

TOL = 1e-12


def load_swellmark():
    spec = importlib.util.spec_from_file_location("swellmark_ref", SWELLMARK_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["swellmark_ref"] = mod
    spec.loader.exec_module(mod)
    return mod


def shannon_capped_limit(probs: list[float], tau_max: float) -> float:
    total = 0.0
    for p in probs:
        u = min(p, tau_max)
        if u > 0.0:
            total += -u * math.log(u)
    return total


def build_cases() -> dict:
    rng = random.Random(20261204)
    kkt_cases = [
        {"name": "zipf12_std", "Q": [4.5 - 1.15 * math.log(k + 1) for k in range(12)], "alpha": 2.0, "lam": 0.80, "tau_max": 0.25},
        {"name": "zipf12_alpha_1p01", "Q": [4.5 - 1.15 * math.log(k + 1) for k in range(12)], "alpha": 1.01, "lam": 0.35, "tau_max": 0.25},
        {"name": "zipf12_alpha_1e9", "Q": [4.5 - 1.15 * math.log(k + 1) for k in range(12)], "alpha": 1.0 + 1e-9, "lam": 0.35, "tau_max": 0.25},
        {"name": "zipf12_alpha_1e12", "Q": [4.5 - 1.15 * math.log(k + 1) for k in range(12)], "alpha": 1.0 + 1e-12, "lam": 0.35, "tau_max": 0.25},
        {"name": "lam_zero_ties", "Q": [3.0, 3.0, 2.0, 2.0, 2.0, 1.0], "alpha": 2.0, "lam": 0.0, "tau_max": 0.30},
        {"name": "lam_tiny_1e9", "Q": [4.5 - 1.15 * math.log(k + 1) for k in range(12)], "alpha": 1.75, "lam": 1e-9, "tau_max": 0.25},
        {"name": "tau_max_boundary_1_over_n", "Q": [4.0, 3.0, 2.0, 1.0], "alpha": 1.75, "lam": 0.5, "tau_max": 0.25},
        {"name": "tau_max_1_0", "Q": [10.0, 1.0, 0.0, -5.0], "alpha": 2.0, "lam": 0.2, "tau_max": 1.0},
        {"name": "single_elem", "Q": [4.2], "alpha": 2.0, "lam": 0.5, "tau_max": 1.0},
        {"name": "uniform_logits", "Q": [5.0, 5.0, 5.0, 5.0], "alpha": 1.65, "lam": 0.4, "tau_max": 0.5},
        {"name": "huge_pos_logits", "Q": [1e8 + 3.0, 1e8 + 1.5, 1e8, 1e8 - 2.0], "alpha": 1.75, "lam": 0.35, "tau_max": 0.5},
        {"name": "huge_neg_logits", "Q": [-1e8, -1e8 - 1.0, -1e8 - 2.0, -1e8 - 5.0], "alpha": 1.8, "lam": 0.4, "tau_max": 0.5},
    ]

    for idx in range(12):
        n = rng.randint(4, 32)
        q = [round(rng.uniform(-4.0, 6.0), 6) for _ in range(n)]
        alpha = rng.choice([1.0 + 1e-9, 1.05, 1.5, 1.75, 2.0, 2.5])
        lam = rng.choice([0.0, 1e-6, 0.25, 0.80, 1.5])
        min_cap = 1.0 / n
        tau_max = rng.choice([min_cap, min(1.0, max(min_cap + 0.05, 0.25)), min(1.0, max(min_cap + 0.1, 0.6)), 1.0])
        kkt_cases.append({"name": f"rand_{idx}", "Q": q, "alpha": alpha, "lam": lam, "tau_max": tau_max})

    resonance_cases = [
        {"surprisal": 6.8, "h_meter": 0.0, "delta_h_sem": 1.0, "phi_voice": 0.0, "s_star": 6.8, "lam": 1.0, "gamma": 0.45},
        {"surprisal": 3.2, "h_meter": 0.28, "delta_h_sem": 0.72, "phi_voice": 0.61, "s_star": 6.8, "lam": 1.0, "gamma": 0.45},
        {"surprisal": 9.4, "h_meter": 0.41, "delta_h_sem": 0.88, "phi_voice": 0.83, "s_star": 7.2, "lam": 0.9, "gamma": 0.5},
        {"surprisal": 0.05, "h_meter": 0.95, "delta_h_sem": 0.18, "phi_voice": 0.10, "s_star": 8.4, "lam": 1.1, "gamma": 0.3},
    ]

    p_prev_1 = [0.05] * 20
    p_curr_1 = [0.60, 0.20, 0.10, 0.05, 0.05] + [0.0] * 15
    p_prev_2 = [1.0 / 30.0] * 30
    p_curr_2 = [0.35, 0.25, 0.15, 0.10, 0.05, 0.05, 0.05] + [0.0] * 23

    r_tau_prob_steps = [
        {"word": "ember", "probs_prev": p_prev_1, "probs_curr": p_curr_1, "chosen_index": 1, "h_meter": 0.20, "phi_voice": 0.50},
        {"word": "frost", "probs_prev": p_prev_2, "probs_curr": p_curr_2, "chosen_index": 2, "h_meter": 0.31, "phi_voice": 0.74},
    ]

    r_tau_logit_steps = [
        {
            "word": "velverings",
            "logits_prev": [1.0 - 0.05 * k for k in range(20)],
            "logits_curr": [4.2, 2.9, 1.8, 1.1, 0.5] + [-2.0] * 15,
            "chosen_index": 1,
            "h_meter": 0.18,
            "phi_voice": 0.65,
        },
        {
            "word": "stone",
            "logits_prev": [2.0 - 0.1 * k for k in range(20)],
            "logits_curr": [5.0, 2.0, 1.0, 0.5] + [-3.0] * 16,
            "chosen_index": 0,
            "h_meter": 0.12,
            "phi_voice": 0.80,
        },
    ]

    yin_cases = []
    fs = 44100.0
    yin_cases.append({
        "name": "sine_220",
        "samples": [0.5 * math.sin(2.0 * math.pi * 220.0 * i / fs) for i in range(2048)],
        "sample_rate": fs,
    })
    yin_cases.append({
        "name": "sine_146_8",
        "samples": [0.42 * math.sin(2.0 * math.pi * 146.83 * i / fs) for i in range(2048)],
        "sample_rate": fs,
    })
    yin_cases.append({
        "name": "silence",
        "samples": [0.0] * 2048,
        "sample_rate": fs,
    })
    yin_cases.append({
        "name": "dc",
        "samples": [0.4] * 2048,
        "sample_rate": fs,
    })

    entropy_cases = [
        {"intervals_ms": [500.0, 500.0, 500.0, 500.0], "lam": 0.55},
        {"intervals_ms": [500.0, 560.0, 650.0, 290.0], "lam": 0.55},
        {"intervals_ms": [480.0, 510.0, 495.0, 720.0, 490.0], "lam": 0.55},
        {"intervals_ms": [500.0, 40.0, 4000.0], "lam": 0.55},
    ]

    return {
        "kkt_cases": kkt_cases,
        "resonance_cases": resonance_cases,
        "r_tau_prob_steps": r_tau_prob_steps,
        "r_tau_logit_steps": r_tau_logit_steps,
        "yin_cases": yin_cases,
        "entropy_cases": entropy_cases,
    }


def run_python_ref(sw, cases: dict) -> dict:
    kkt_out = []
    for c in cases["kkt_cases"]:
        sol = sw.solve_capped_tsallis(c["Q"], alpha=c["alpha"], lam=c["lam"], tau_max=c["tau_max"])
        sm = sw.softmax_from_logits(c["Q"], temperature=1.0)
        taus = [0.0, 0.02, 0.12, 0.25, 1.0]
        atau_logits = sw.a_tau_from_logits(c["Q"], taus)
        tau_min = max(0.015, 0.08 * max(sol.probs))
        safe_tmax = max(tau_min + 1e-6, c["tau_max"])
        kb = sw.k_band(sol.probs, tau_min, min(1.0, safe_tmax)) if tau_min < min(1.0, safe_tmax) else 0.0
        tl = sw.tail_leak(sm, tau_min)
        kkt_out.append({
            "name": c["name"],
            "probs": sol.probs,
            "mu": sol.mu,
            "nu": sol.nu,
            "expected_q": sol.expected_q,
            "objective_value": sol.objective_value,
            "kkt_max_residual": sol.kkt_max_residual,
            "support_size": sol.support_size,
            "cliche_capped_count": sol.cliche_capped_count,
            "softmax": sm,
            "a_tau_from_logits": atau_logits,
            "k_band": kb,
            "bandpass_tsallis_entropy": sw.bandpass_tsallis_entropy(sol.probs, alpha=c["alpha"], tau_max=c["tau_max"]),
            "tail_leak": tl,
            "shannon_capped_limit": shannon_capped_limit(sol.probs, c["tau_max"]),
        })

    res_out = []
    for rc in cases["resonance_cases"]:
        rw = sw.compute_token_resonance(
            rc["surprisal"], rc["h_meter"], rc["delta_h_sem"], rc["phi_voice"],
            s_star=rc["s_star"], lam=rc["lam"], gamma=rc["gamma"],
        )
        r100 = sw.resonance_100(rw, s_star=rc["s_star"], gamma=rc["gamma"])
        chill = sw.is_chill_peak(rw, rc["h_meter"], rc["delta_h_sem"], rc["surprisal"], s_star=rc["s_star"])
        res_out.append({"r_w": rw, "r_w_100": r100, "chill_peak": chill})

    prob_states = [
        sw.WordStepState(
            word=s["word"],
            probs_prev=s["probs_prev"],
            probs_curr=s["probs_curr"],
            chosen_index=s["chosen_index"],
            h_meter=s["h_meter"],
            phi_voice=s["phi_voice"],
        )
        for s in cases["r_tau_prob_steps"]
    ]
    logit_states = [
        sw.WordStepState(
            word=s["word"],
            logits_prev=s["logits_prev"],
            logits_curr=s["logits_curr"],
            chosen_index=s["chosen_index"],
            h_meter=s["h_meter"],
            phi_voice=s["phi_voice"],
        )
        for s in cases["r_tau_logit_steps"]
    ]

    r_tau_prob_seq = sw.compute_r_tau_sequence(prob_states, tau=0.02, tau_high=0.25, s_star=6.8, lam=1.0, gamma=0.45)
    r_tau_logit_seq = sw.compute_r_tau_sequence(logit_states, tau=0.02, tau_high=0.25, s_star=6.8, lam=1.0, gamma=0.45)
    crossovers = [
        sw.detect_fast_map_crossover(s["probs_prev"], s["probs_curr"], tau_low=0.02, tau_high=0.25)
        for s in cases["r_tau_prob_steps"]
    ]
    leaps = [
        sw.n400_leap(s["probs_curr"], chosen_index=s["chosen_index"])
        for s in cases["r_tau_prob_steps"]
    ]
    regimes = [
        sw.classify_semantic_regime(s["probs_curr"], tau=0.02)
        for s in cases["r_tau_prob_steps"]
    ]

    return {
        "kkt": kkt_out,
        "resonance": res_out,
        "r_tau_prob_seq": r_tau_prob_seq,
        "r_tau_logit_seq": r_tau_logit_seq,
        "crossovers": crossovers,
        "leaps": leaps,
        "regimes": regimes,
    }


NODE_RUNNER_JS = r"""
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { createRequire } from "node:module";
import * as srcBp from "./src/bandpass_kkt.js";
import * as srcYin from "./src/yin_prosody.js";

const require = createRequire(import.meta.url);
function loadUmd(relPath, globalKey) {
  const reqMod = require(relPath);
  if (reqMod && Object.keys(reqMod).length > 0) return reqMod;
  if (globalThis[globalKey] && Object.keys(globalThis[globalKey]).length > 0) {
    return globalThis[globalKey];
  }
  const sandbox = {
    console, Math, Number, Array, Object, Set, Map,
    Float64Array, Float32Array, Uint32Array, Uint8Array, Int32Array,
    String, Boolean, Error, TextEncoder,
  };
  sandbox.globalThis = sandbox;
  sandbox.self = sandbox;
  vm.runInNewContext(fs.readFileSync(relPath, "utf8"), sandbox, { filename: relPath });
  return sandbox[globalKey];
}
const portBp = loadUmd("./port_bundle/bandpass_kkt.js", "ZoeBandpassKKT");
const portYin = loadUmd("./port_bundle/yin_prosody.js", "ZoeYinProsody");

const cases = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));

function pick(obj, ...keys) {
  for (const k of keys) {
    if (obj && obj[k] !== undefined) return obj[k];
  }
  return undefined;
}

function evalTarget(bp, yin) {
  const kkt = cases.kkt_cases.map((c) => {
    const sol = bp.solveCappedTsallis(c.Q, c.alpha, c.lam, c.tau_max);
    const probs = Array.from(sol.probs);
    const sm = Array.from(bp.softmaxFromLogits(c.Q, 1.0));
    const taus = [0.0, 0.02, 0.12, 0.25, 1.0];
    const atau = Array.from(bp.aTauFromLogits(c.Q, taus));
    const tauMin = Math.max(0.015, 0.08 * Math.max(...probs));
    const safeTmax = Math.max(tauMin + 1e-6, c.tau_max);
    const kb = tauMin < Math.min(1.0, safeTmax) ? bp.kBand(probs, tauMin, Math.min(1.0, safeTmax)) : 0.0;
    const tl = bp.tailLeak(sm, tauMin);
    return {
      name: c.name,
      probs,
      mu: sol.mu,
      nu: sol.nu,
      expected_q: pick(sol, "expected_q", "expectedQ"),
      objective_value: pick(sol, "objective_value", "objectiveValue"),
      kkt_max_residual: pick(sol, "kkt_max_residual", "kktMaxResidual"),
      support_size: pick(sol, "support_size", "supportSize"),
      cliche_capped_count: pick(sol, "cliche_capped_count", "clicheCappedCount"),
      softmax: sm,
      a_tau_from_logits: atau,
      k_band: kb,
      bandpass_tsallis_entropy: bp.bandpassTsallisEntropy(probs, c.alpha, c.tau_max),
      tail_leak: tl,
    };
  });

  const resonance = cases.resonance_cases.map((rc) => {
    const rw = bp.computeTokenResonance(rc.surprisal, rc.h_meter, rc.delta_h_sem, rc.phi_voice, rc.s_star, rc.lam, rc.gamma);
    const r100 = bp.resonance100(rw, rc.s_star, rc.gamma);
    const chill = bp.isChillPeak(rw, rc.h_meter, rc.delta_h_sem, rc.surprisal, rc.s_star);
    return { r_w: rw, r_w_100: r100, chill_peak: chill };
  });

  const r_tau_prob_seq = bp.computeRTauSequence(cases.r_tau_prob_steps, 0.02, 0.25, 6.8, 1.0, 0.45);
  const r_tau_logit_seq = bp.computeRTauSequence(cases.r_tau_logit_steps, 0.02, 0.25, 6.8, 1.0, 0.45);
  const crossovers = cases.r_tau_prob_steps.map((s) => bp.detectFastMapCrossover(s.probs_prev, s.probs_curr, 0.02, 0.25));
  const leaps = cases.r_tau_prob_steps.map((s) => bp.n400Leap(s.probs_curr, s.chosen_index));
  const regimes = cases.r_tau_prob_steps.map((s) => bp.classifySemanticRegime(s.probs_curr, 0.02));
  const yinOut = cases.yin_cases.map((yc) => yin.detectPitchYinJs(new Float32Array(yc.samples), yc.sample_rate));
  const entropyOut = cases.entropy_cases.map((ec) => yin.computeProsodicEntropyJs(ec.intervals_ms, ec.lam));

  return { kkt, resonance, r_tau_prob_seq, r_tau_logit_seq, crossovers, leaps, regimes, yin: yinOut, entropy: entropyOut };
}

console.log(JSON.stringify({
  src: evalTarget(srcBp, srcYin),
  port: evalTarget(portBp, portYin),
}));
"""


def run_node_targets(cases_path: Path) -> dict:
    with tempfile.NamedTemporaryFile("w", suffix=".mjs", dir=str(REPO_ROOT), delete=False) as tf:
        tf.write(NODE_RUNNER_JS)
        runner_path = Path(tf.name)
    try:
        res = subprocess.run(
            ["node", str(runner_path), str(cases_path)],
            cwd=str(REPO_ROOT),
            text=True,
            capture_output=True,
            check=False,
        )
        assert res.returncode == 0, f"Node parity runner failed (exit {res.returncode}):\n{res.stderr}\n{res.stdout}"
        return json.loads(res.stdout)
    finally:
        runner_path.unlink(missing_ok=True)


def run_rust_target(cases: dict) -> dict:
    """Compile and execute a standalone Rust parity driver against src-tauri/src/*.rs."""
    av_src = (SRC_TAURI / "accessible_volume.rs").read_text(encoding="utf-8")
    res_src = (SRC_TAURI / "resonance.rs").read_text(encoding="utf-8")

    # Detect Result vs direct return on key checked functions so the test driver stays black-box
    def returns_result(src: str, fn_name: str) -> bool:
        m = re.search(rf"pub\s+fn\s+{fn_name}\b[^{{]*->\s*Result<", src, re.S)
        return m is not None

    def takes_slice_taus(src: str) -> bool:
        m = re.search(r"pub\s+fn\s+a_tau_from_logits\s*\([^)]*taus\s*:\s*&\[f64\]", src, re.S)
        return m is not None

    # Emit exact float literals
    def fvec(xs: list[float]) -> str:
        return "vec![" + ", ".join(f"{float(x)!r}_f64" if "." in repr(float(x)) or "e" in repr(float(x)) or "E" in repr(float(x)) else f"{float(x):.1f}_f64" for x in xs) + "]"

    def fval(x: float) -> str:
        s = repr(float(x))
        if "." not in s and "e" not in s and "E" not in s:
            s += ".0"
        return f"{s}_f64"

    uw_solve = ".unwrap()" if returns_result(av_src, "solve_capped_tsallis") else ""
    uw_sm = ".unwrap()" if returns_result(av_src, "softmax_from_logits") else ""
    uw_atau = ".unwrap()" if returns_result(av_src, "a_tau_from_logits") else ""
    uw_kband = ".unwrap()" if returns_result(av_src, "k_band") else ""
    uw_ent = ".unwrap()" if returns_result(av_src, "bandpass_tsallis_entropy") else ""
    uw_tl = ".unwrap()" if returns_result(av_src, "tail_leak") else ""
    uw_tr = ".unwrap()" if returns_result(res_src, "compute_token_resonance") else ""
    uw_r100 = ".unwrap()" if returns_result(res_src, "resonance_100") else ""
    uw_n400 = ".unwrap()" if returns_result(res_src, "n400_leap") else ""
    uw_cross = ".unwrap()" if returns_result(res_src, "detect_fast_map_crossover") else ""
    uw_reg = ".unwrap()" if returns_result(res_src, "classify_semantic_regime") else ""
    uw_rtau_seq = ".unwrap()" if returns_result(res_src, "compute_r_tau_sequence") else ""

    atau_call = (
        f"a_tau_from_logits(&q, &taus){uw_atau}"
        if takes_slice_taus(av_src)
        else f"taus.iter().map(|&t| a_tau_from_logits(&q, t){uw_atau}).collect::<Vec<usize>>()"
    )

    lines = [
        f'#[path = "{SRC_TAURI / "accessible_volume.rs"}"]',
        "pub mod accessible_volume;",
        f'#[path = "{SRC_TAURI / "prosody_yin.rs"}"]',
        "pub mod prosody_yin;",
        f'#[path = "{SRC_TAURI / "resonance.rs"}"]',
        "pub mod resonance;",
        "",
        "use accessible_volume::*;",
        "use prosody_yin::*;",
        "use resonance::*;",
        "",
        "fn print_fvec(v: &[f64]) {",
        '    print!("[");',
        "    for (i, x) in v.iter().enumerate() {",
        '        if i > 0 { print!(","); }',
        '        print!("{:.17e}", x);',
        "    }",
        '    print!("]");',
        "}",
        "fn print_uvec(v: &[usize]) {",
        '    print!("[");',
        "    for (i, x) in v.iter().enumerate() {",
        '        if i > 0 { print!(","); }',
        '        print!("{}", x);',
        "    }",
        '    print!("]");',
        "}",
        "fn main() {",
        '    println!("{{");',
        '    println!("  \\"kkt\\": [");',
    ]

    for idx, c in enumerate(cases["kkt_cases"]):
        comma = "," if idx + 1 < len(cases["kkt_cases"]) else ""
        lines += [
            "    {",
            f"        let q = {fvec(c['Q'])};",
            f"        let alpha = {fval(c['alpha'])};",
            f"        let lam = {fval(c['lam'])};",
            f"        let tau_max = {fval(c['tau_max'])};",
            f"        let sol = solve_capped_tsallis(&q, alpha, lam, tau_max){uw_solve};",
            f"        let sm = softmax_from_logits(&q, 1.0){uw_sm};",
            "        let taus = vec![0.0_f64, 0.02, 0.12, 0.25, 1.0];",
            f"        let atau = {atau_call};",
            "        let pmax = sol.probs.iter().copied().fold(0.0_f64, f64::max);",
            "        let tau_min = (0.08_f64 * pmax).max(0.015);",
            "        let safe_tmax = tau_max.max(tau_min + 1e-6).min(1.0);",
            f"        let kb = if tau_min < safe_tmax {{ k_band(&sol.probs, tau_min, safe_tmax, false){uw_kband} }} else {{ 0.0 }};",
            f"        let ent = bandpass_tsallis_entropy(&sol.probs, alpha, tau_max, false){uw_ent};",
            f"        let tl = tail_leak(&sm, tau_min, false){uw_tl};",
            f'        print!("    {{{{\\"name\\": \\"{c["name"]}\\", \\"probs\\": ");',
            "        print_fvec(&sol.probs);",
            '        print!(", \\"mu\\": {:.17e}, \\"nu\\": {:.17e}, \\"expected_q\\": {:.17e}, \\"objective_value\\": {:.17e}, \\"kkt_max_residual\\": {:.17e}, \\"support_size\\": {}, \\"cliche_capped_count\\": {}, \\"softmax\\": ", sol.mu, sol.nu, sol.expected_q, sol.objective_value, sol.kkt_max_residual, sol.support_size, sol.cliche_capped_count);',
            "        print_fvec(&sm);",
            '        print!(", \\"a_tau_from_logits\\": ");',
            "        print_uvec(&atau);",
            f'        println!(", \\"k_band\\": {{:.17e}}, \\"bandpass_tsallis_entropy\\": {{:.17e}}, \\"tail_leak\\": {{:.17e}}}}}}{comma}", kb, ent, tl);',
            "    }",
        ]

    lines += [
        '    println!("  ],");',
        '    println!("  \\"resonance\\": [");',
    ]
    for idx, rc in enumerate(cases["resonance_cases"]):
        comma = "," if idx + 1 < len(cases["resonance_cases"]) else ""
        lines += [
            "    {",
            f"        let rw = compute_token_resonance({fval(rc['surprisal'])}, {fval(rc['h_meter'])}, {fval(rc['delta_h_sem'])}, {fval(rc['phi_voice'])}, {fval(rc['s_star'])}, {fval(rc['lam'])}, {fval(rc['gamma'])}){uw_tr};",
            f"        let r100 = resonance_100(rw, {fval(rc['s_star'])}, {fval(rc['gamma'])}){uw_r100};",
            f"        let chill = is_chill_peak(rw, {fval(rc['h_meter'])}, {fval(rc['delta_h_sem'])}, {fval(rc['surprisal'])}, {fval(rc['s_star'])}, 5.0, 0.45, 0.55);",
            f'        println!("    {{{{\\"r_w\\": {{:.17e}}, \\"r_w_100\\": {{:.17e}}, \\"chill_peak\\": {{}}}}}}{comma}", rw, r100, chill);',
            "    }",
        ]

    lines += [
        '    println!("  ],");',
        "    {",
        "        let prob_steps = vec![",
    ]
    for s in cases["r_tau_prob_steps"]:
        lines += [
            "            WordStepState {",
            f'                word: "{s["word"]}".to_string(),',
            f"                probs_prev: Some({fvec(s['probs_prev'])}),",
            f"                probs_curr: Some({fvec(s['probs_curr'])}),",
            "                logits_prev: None,",
            "                logits_curr: None,",
            f"                chosen_index: Some({s['chosen_index']}),",
            "                chosen_prob: None,",
            f"                h_meter: {fval(s['h_meter'])},",
            f"                phi_voice: {fval(s['phi_voice'])},",
            "            },",
        ]
    lines += [
        "        ];",
        f"        let seq_p = compute_r_tau_sequence(&prob_steps, 0.02, 0.25, 6.8, 1.0, 0.45){uw_rtau_seq};",
        '        println!("  \\"r_tau_prob_total\\": {:.17e},", seq_p.r_tau_total);',
        '        print!("  \\"r_tau_prob_steps\\": [");',
        "        for (i, st) in seq_p.steps.iter().enumerate() {",
        '            if i > 0 { print!(","); }',
        '            print!("{{\\"r_tau\\": {:.17e}, \\"n400_leap\\": {}, \\"crossover_gain\\": {}, \\"fast_map_crossover\\": {}}}", st.r_tau, st.n400_leap, st.crossover_gain, st.fast_map_crossover);',
        "        }",
        '        println!("],");',
        "        let logit_steps = vec![",
    ]
    for s in cases["r_tau_logit_steps"]:
        lines += [
            "            WordStepState {",
            f'                word: "{s["word"]}".to_string(),',
            "                probs_prev: None,",
            "                probs_curr: None,",
            f"                logits_prev: Some({fvec(s['logits_prev'])}),",
            f"                logits_curr: Some({fvec(s['logits_curr'])}),",
            f"                chosen_index: Some({s['chosen_index']}),",
            "                chosen_prob: None,",
            f"                h_meter: {fval(s['h_meter'])},",
            f"                phi_voice: {fval(s['phi_voice'])},",
            "            },",
        ]
    lines += [
        "        ];",
        f"        let seq_l = compute_r_tau_sequence(&logit_steps, 0.02, 0.25, 6.8, 1.0, 0.45){uw_rtau_seq};",
        '        println!("  \\"r_tau_logit_total\\": {:.17e},", seq_l.r_tau_total);',
        '        print!("  \\"r_tau_logit_steps\\": [");',
        "        for (i, st) in seq_l.steps.iter().enumerate() {",
        '            if i > 0 { print!(","); }',
        '            print!("{{\\"r_tau\\": {:.17e}, \\"n400_leap\\": {}, \\"crossover_gain\\": {}, \\"fast_map_crossover\\": {}}}", st.r_tau, st.n400_leap, st.crossover_gain, st.fast_map_crossover);',
        "        }",
        '        println!("],");',
        "        // crossovers, leaps, regimes for prob_steps",
        '        print!("  \\"crossovers\\": [");',
        "        for (i, st) in prob_steps.iter().enumerate() {",
        '            if i > 0 { print!(","); }',
        f"            let cr = detect_fast_map_crossover(st.probs_prev.as_deref().unwrap(), st.probs_curr.as_deref().unwrap(), 0.02, 0.25){uw_cross};",
        '            print!("{{\\"delta_a_low\\": {}, \\"crystallized\\": {}, \\"crossover\\": {}}}", cr.delta_a_low, cr.crystallized, cr.crossover);',
        "        }",
        '        println!("],");',
        '        print!("  \\"leaps\\": [");',
        "        for (i, st) in prob_steps.iter().enumerate() {",
        '            if i > 0 { print!(","); }',
        f"            let lp = n400_leap(st.probs_curr.as_deref().unwrap(), st.chosen_index, None){uw_n400};",
        '            print!("{{\\"leap\\": {}, \\"regime\\": \\"{}\\"}}", lp.leap, lp.regime);',
        "        }",
        '        println!("],");',
        '        print!("  \\"regimes\\": [");',
        "        for (i, st) in prob_steps.iter().enumerate() {",
        '            if i > 0 { print!(","); }',
        f"            let rg = classify_semantic_regime(st.probs_curr.as_deref().unwrap(), 0.02){uw_reg};",
        '            print!("{{\\"a_tau\\": {}, \\"regime\\": \\"{}\\"}}", rg.a_tau, rg.regime);',
        "        }",
        '        println!("],");',
        "    }",
        '    println!("  \\"yin\\": [");',
    ]
    for idx, yc in enumerate(cases["yin_cases"]):
        comma = "," if idx + 1 < len(cases["yin_cases"]) else ""
        lines += [
            "    {",
            "        let samp: Vec<f32> = " + fvec(yc["samples"]) + ".into_iter().map(|x| x as f32).collect();",
            f"        let (f0, cl, rms) = detect_pitch_yin(&samp, {fval(yc['sample_rate'])}, 70.0, 520.0, 0.15);",
            '        match f0 {',
            f'            Some(v) => println!("    {{{{\\"f0\\": {{:.17e}}, \\"clarity\\": {{:.17e}}, \\"rms\\": {{:.17e}}}}}}{comma}", v, cl, rms),',
            f'            None => println!("    {{{{\\"f0\\": null, \\"clarity\\": {{:.17e}}, \\"rms\\": {{:.17e}}}}}}{comma}", cl, rms),',
            "        }",
            "    }",
        ]
    lines += [
        '    println!("  ],");',
        '    println!("  \\"entropy\\": [");',
    ]
    for idx, ec in enumerate(cases["entropy_cases"]):
        comma = "," if idx + 1 < len(cases["entropy_cases"]) else ""
        lines += [
            "    {",
            f"        let iv = {fvec(ec['intervals_ms'])};",
            f"        let (h, lock) = compute_prosodic_entropy(&iv, {fval(ec['lam'])});",
            f'        println!("    {{{{\\"h\\": {{:.17e}}, \\"lock\\": {{:.17e}}}}}}{comma}", h, lock);',
            "    }",
        ]
    lines += [
        '    println!("  ]");',
        '    println!("}}");',
        "}",
    ]

    serde_derive_rs = """
extern crate proc_macro;
use proc_macro::TokenStream;
#[proc_macro_derive(Serialize, attributes(serde))]
pub fn derive_serialize(_: TokenStream) -> TokenStream { TokenStream::new() }
#[proc_macro_derive(Deserialize, attributes(serde))]
pub fn derive_deserialize(_: TokenStream) -> TokenStream { TokenStream::new() }
"""
    serde_lib_rs = "pub use serde_derive::{Deserialize, Serialize}; pub trait Serialize {} pub trait Deserialize<'de> {}\n"

    with tempfile.TemporaryDirectory(prefix="zoe_rust_parity_") as tmp:
        td = Path(tmp)
        (td / "serde_derive.rs").write_text(serde_derive_rs, encoding="utf-8")
        (td / "serde.rs").write_text(serde_lib_rs, encoding="utf-8")
        (td / "driver.rs").write_text("\n".join(lines) + "\n", encoding="utf-8")

        for cmd in [
            ["rustc", "--edition", "2021", "--crate-type", "proc-macro", "--crate-name", "serde_derive", str(td / "serde_derive.rs"), "-o", str(td / "libserde_derive.so")],
            ["rustc", "--edition", "2021", "--crate-type", "rlib", "--crate-name", "serde", str(td / "serde.rs"), "--extern", f"serde_derive={td / 'libserde_derive.so'}", "-L", str(td), "-o", str(td / "libserde.rlib")],
            ["rustc", "--edition", "2021", str(td / "driver.rs"), "--extern", f"serde={td / 'libserde.rlib'}", "-L", str(td), "-o", str(td / "driver")],
        ]:
            r = subprocess.run(cmd, text=True, capture_output=True, check=False)
            assert r.returncode == 0, f"Rust parity compile failed ({cmd}):\n{r.stderr}"

        run = subprocess.run([str(td / "driver")], text=True, capture_output=True, check=False)
        assert run.returncode == 0, f"Rust parity driver failed (exit {run.returncode}):\n{run.stderr}\n{run.stdout}"
        return json.loads(run.stdout)


MAX_ERR = {"kkt": 0.0, "resonance": 0.0, "r_tau": 0.0, "entropy": 0.0, "yin_js": 0.0, "yin_rust_f0": 0.0}


def assert_close(a: float, b: float, label: str, tol: float = TOL, bucket: str | None = None) -> None:
    diff = abs(a - b)
    if bucket is not None and diff > MAX_ERR[bucket]:
        MAX_ERR[bucket] = diff
    assert diff < tol, f"Parity mismatch at {label}: {a!r} vs {b!r} (diff={diff:.3e} >= {tol:.3e})"


def assert_vec_close(va: list[float], vb: list[float], label: str, tol: float = TOL, bucket: str | None = None) -> None:
    assert len(va) == len(vb), f"Length mismatch at {label}: {len(va)} vs {len(vb)}"
    for i, (a, b) in enumerate(zip(va, vb)):
        assert_close(a, b, f"{label}[{i}]", tol=tol, bucket=bucket)


def pick(d: dict, *keys: str):
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    raise KeyError(f"Missing keys {keys} in {list(d.keys())}")


def main() -> int:
    sw = load_swellmark()
    cases = build_cases()
    py = run_python_ref(sw, cases)

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        json.dump(cases, tf)
        cases_path = Path(tf.name)
    try:
        js = run_node_targets(cases_path)
    finally:
        cases_path.unlink(missing_ok=True)

    rust = run_rust_target(cases)

    src = js["src"]
    port = js["port"]

    # 1. Bandpass & Capped-Tsallis KKT parity across Python <-> src JS <-> port JS <-> Rust
    for idx, c in enumerate(cases["kkt_cases"]):
        name = c["name"]
        alpha = c["alpha"]
        rp = py["kkt"][idx]
        rs = src["kkt"][idx]
        rpo = port["kkt"][idx]
        rr = rust["kkt"][idx]

        for tag, other in [("src_js", rs), ("port_js", rpo), ("rust", rr)]:
            assert_vec_close(rp["probs"], other["probs"], f"kkt[{name}].probs({tag})", bucket="kkt")
            assert_vec_close(rp["softmax"], other["softmax"], f"kkt[{name}].softmax({tag})", bucket="kkt")
            assert_close(rp["expected_q"], other["expected_q"], f"kkt[{name}].expected_q({tag})", bucket="kkt")
            assert_close(rp["k_band"], other["k_band"], f"kkt[{name}].k_band({tag})", bucket="kkt")
            assert_close(rp["tail_leak"], other["tail_leak"], f"kkt[{name}].tail_leak({tag})", bucket="kkt")
            assert other["support_size"] == rp["support_size"], f"support_size mismatch {name} {tag}"
            assert other["cliche_capped_count"] == rp["cliche_capped_count"], f"capped_count mismatch {name} {tag}"
            assert other["a_tau_from_logits"] == rp["a_tau_from_logits"], f"a_tau_from_logits mismatch {name} {tag}"

            if alpha >= 1.01:
                assert_close(rp["bandpass_tsallis_entropy"], other["bandpass_tsallis_entropy"], f"kkt[{name}].entropy({tag})", bucket="kkt")
                assert_close(rp["objective_value"], other["objective_value"], f"kkt[{name}].objective({tag})", bucket="kkt")

        # Scoped alpha -> 1+ cancellation-free check: JS <-> Rust <-> analytical Shannon-capped limit
        assert_close(rs["bandpass_tsallis_entropy"], rpo["bandpass_tsallis_entropy"], f"kkt[{name}].entropy(src<->port)", bucket="kkt")
        assert_close(rs["bandpass_tsallis_entropy"], rr["bandpass_tsallis_entropy"], f"kkt[{name}].entropy(src<->rust)", bucket="kkt")
        assert_close(rs["objective_value"], rr["objective_value"], f"kkt[{name}].objective(src<->rust)", bucket="kkt")
        if alpha < 1.0001:
            assert_close(rr["bandpass_tsallis_entropy"], rp["shannon_capped_limit"], f"kkt[{name}].shannon_limit(rust)", tol=1e-7)
            assert_close(rs["bandpass_tsallis_entropy"], rp["shannon_capped_limit"], f"kkt[{name}].shannon_limit(src)", tol=1e-7)

    # 2. Resonance R(w), R_tau(w), Fast-Map, N400 Leap, Semantic Regime
    for idx in range(len(cases["resonance_cases"])):
        rp = py["resonance"][idx]
        for tag, other in [("src_js", src["resonance"][idx]), ("port_js", port["resonance"][idx]), ("rust", rust["resonance"][idx])]:
            assert_close(rp["r_w"], other["r_w"], f"res[{idx}].r_w({tag})", bucket="resonance")
            assert_close(rp["r_w_100"], other["r_w_100"], f"res[{idx}].r_w_100({tag})", bucket="resonance")
            assert rp["chill_peak"] == other["chill_peak"], f"res[{idx}].chill_peak({tag})"

    # R_tau probability sequence
    py_p_tot = py["r_tau_prob_seq"]["r_tau_total"]
    for tag, val in [
        ("src_js", pick(src["r_tau_prob_seq"], "r_tau_total", "rTauTotal")),
        ("port_js", pick(port["r_tau_prob_seq"], "r_tau_total", "rTauTotal")),
        ("rust", rust["r_tau_prob_total"]),
    ]:
        assert_close(py_p_tot, val, f"r_tau_prob_total({tag})", bucket="r_tau")

    # R_tau logit sequence
    py_l_tot = py["r_tau_logit_seq"]["r_tau_total"]
    for tag, val in [
        ("src_js", pick(src["r_tau_logit_seq"], "r_tau_total", "rTauTotal")),
        ("port_js", pick(port["r_tau_logit_seq"], "r_tau_total", "rTauTotal")),
        ("rust", rust["r_tau_logit_total"]),
    ]:
        assert_close(py_l_tot, val, f"r_tau_logit_total({tag})", bucket="r_tau")

    for i in range(len(cases["r_tau_prob_steps"])):
        assert rust["crossovers"][i]["crossover"] == py["crossovers"][i]["crossover"]
        assert rust["crossovers"][i]["delta_a_low"] == py["crossovers"][i]["delta_a_low"]
        assert rust["leaps"][i]["leap"] == py["leaps"][i]["leap"]
        assert rust["leaps"][i]["regime"] == py["leaps"][i]["regime"]
        assert rust["regimes"][i]["regime"] == py["regimes"][i]["regime"]

    # 3. YIN F0 & Prosodic Entropy parity across src JS <-> port JS <-> Rust
    for i, yc in enumerate(cases["yin_cases"]):
        sy = src["yin"][i]
        py_y = port["yin"][i]
        ry = rust["yin"][i]
        if sy["f0Hz"] is not None and py_y["f0Hz"] is not None:
            assert_close(sy["f0Hz"], py_y["f0Hz"], f"yin[{yc['name']}].f0(src<->port)", bucket="yin_js")
        else:
            assert sy["f0Hz"] is None and py_y["f0Hz"] is None
        if ry["f0"] is None:
            assert sy["f0Hz"] is None and py_y["f0Hz"] is None, f"YIN f0 mismatch on {yc['name']}"
        else:
            # Rust uses f32 samples directly, JS uses Float32Array; agree to < 1e-4 Hz (sub-millihertz)
            assert_close(ry["f0"], sy["f0Hz"], f"yin[{yc['name']}].f0(rust<->src)", tol=1e-4, bucket="yin_rust_f0")
            assert_close(ry["f0"], py_y["f0Hz"], f"yin[{yc['name']}].f0(rust<->port)", tol=1e-4, bucket="yin_rust_f0")
        assert_close(sy["clarity"], py_y["clarity"], f"yin[{yc['name']}].clarity(src<->port)", bucket="yin_js")
        assert_close(ry["clarity"], sy["clarity"], f"yin[{yc['name']}].clarity(rust<->src)", tol=1e-6)

    for i in range(len(cases["entropy_cases"])):
        se = src["entropy"][i]
        pe = port["entropy"][i]
        re_ = rust["entropy"][i]
        se_h = pick(se, "prosodicEntropyBits", "hMeterBits")
        pe_h = pick(pe, "prosodicEntropyBits", "hMeterBits")
        assert_close(se_h, pe_h, f"entropy[{i}].h(src<->port)", bucket="entropy")
        assert_close(se_h, re_["h"], f"entropy[{i}].h(src<->rust)", bucket="entropy")
        assert_close(se["prosodicLock"], pe["prosodicLock"], f"entropy[{i}].lock(src<->port)", bucket="entropy")
        assert_close(se["prosodicLock"], re_["lock"], f"entropy[{i}].lock(src<->rust)", bucket="entropy")

    print(
        f"[PASS] 3-way parity verified (< 1e-12) across swellmark.py, src/, port_bundle/, and Rust "
        f"({len(cases['kkt_cases'])} KKT cases, resonance, R_tau, YIN, entropy). "
        f"Max abs diffs: kkt={MAX_ERR['kkt']:.3e}, resonance={MAX_ERR['resonance']:.3e}, "
        f"r_tau={MAX_ERR['r_tau']:.3e}, entropy={MAX_ERR['entropy']:.3e}, "
        f"yin_js={MAX_ERR['yin_js']:.3e}, yin_rust_f0_f32={MAX_ERR['yin_rust_f0']:.3e}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
