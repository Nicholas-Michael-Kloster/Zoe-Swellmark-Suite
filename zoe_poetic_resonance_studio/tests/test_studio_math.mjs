import test from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";

import * as srcBandpass from "../src/bandpass_kkt.js";
import * as srcYin from "../src/yin_prosody.js";
import { PRESETS as srcPresets } from "../src/presets.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, "..");
const require = createRequire(import.meta.url);

const portBandpassPath = path.join(rootDir, "port_bundle", "bandpass_kkt.js");
const portYinPath = path.join(rootDir, "port_bundle", "yin_prosody.js");
const portPresetsPath = path.join(rootDir, "port_bundle", "presets.js");

function loadUmdModule(filePath, globalKey) {
  if (!existsSync(filePath)) return null;
  try {
    const reqMod = require(filePath);
    if (reqMod && Object.keys(reqMod).length > 0) return reqMod;
  } catch {
    // Fallback to globalThis / vm below
  }
  if (globalThis[globalKey] && Object.keys(globalThis[globalKey]).length > 0) {
    return globalThis[globalKey];
  }
  const sandbox = {
    console,
    Math,
    Number,
    Array,
    Object,
    Set,
    Map,
    Float64Array,
    Float32Array,
    Uint32Array,
    Uint8Array,
    Int32Array,
    String,
    Boolean,
    Error,
    TextEncoder,
  };
  sandbox.globalThis = sandbox;
  sandbox.self = sandbox;
  vm.runInNewContext(readFileSync(filePath, "utf8"), sandbox, { filename: filePath });
  return sandbox[globalKey] || null;
}

const portBandpass = loadUmdModule(portBandpassPath, "ZoeBandpassKKT");
const portYin = loadUmdModule(portYinPath, "ZoeYinProsody");
const portPresetsMod = loadUmdModule(portPresetsPath, "ZoePresets");
const portPresets = portPresetsMod ? (portPresetsMod.PRESETS ?? portPresetsMod) : null;

function pick(obj, ...keys) {
  for (const k of keys) {
    if (obj && Object.prototype.hasOwnProperty.call(obj, k) && obj[k] !== undefined) {
      return obj[k];
    }
  }
  return undefined;
}

function shannonCappedLimit(probs, tauMax) {
  let total = 0;
  for (const p of probs) {
    const u = Math.min(p, tauMax);
    if (u > 0) {
      total += -u * Math.log(u);
    }
  }
  return total;
}

const bandpassTargets = [{ name: "src/bandpass_kkt.js", mod: srcBandpass }];
if (portBandpass) bandpassTargets.push({ name: "port_bundle/bandpass_kkt.js", mod: portBandpass });

const yinTargets = [{ name: "src/yin_prosody.js", mod: srcYin }];
if (portYin) yinTargets.push({ name: "port_bundle/yin_prosody.js", mod: portYin });

test("port_bundle UMD modules exist for Node tests", () => {
  assert.ok(portBandpass, "port_bundle/bandpass_kkt.js must exist");
  assert.ok(portYin, "port_bundle/yin_prosody.js must exist");
  assert.ok(portPresets, "port_bundle/presets.js must exist");
});

test("presets match between src/presets.js and port_bundle/presets.js", () => {
  assert.ok(portPresets, "port_bundle/presets.js missing");
  const expectedKeys = ["coined", "lyric", "nocturne", "prose"];
  assert.deepEqual(Object.keys(srcPresets).sort(), expectedKeys.slice().sort());
  assert.deepEqual(Object.keys(portPresets).sort(), expectedKeys.slice().sort());
  for (const key of expectedKeys) {
    assert.equal(portPresets[key].title, srcPresets[key].title);
    assert.equal(portPresets[key].isMetered, srcPresets[key].isMetered);
    assert.equal(portPresets[key].text, srcPresets[key].text);
  }
});

for (const target of bandpassTargets) {
  test(`[${target.name}] accessibleVolume strict >, enclosedStaircaseArea, tailLeak, kBand`, () => {
    const m = target.mod;
    const p = [0.5, 0.25, 0.25, 0.0];
    assert.equal(m.accessibleVolume(p, 0.25), 1, "accessibleVolume must use strict >");
    assert.equal(m.accessibleVolume(p, 0.0), 3);
    assert.equal(m.accessibleVolume(p, 0.5), 0);
    assert.ok(Math.abs(m.enclosedStaircaseArea(p) - 1.0) < 1e-12);

    const leak = m.tailLeak([0.6, 0.2, 0.15, 0.05, 0.0], 0.15);
    assert.ok(Math.abs(leak - 0.05) < 1e-12, "tailLeak must use strict 0 < p < tauMin");

    const kb = m.kBand([0.4, 0.3, 0.2, 0.1], 0.15, 0.30);
    // (0.30-0.15) + (0.30-0.15) + (0.20-0.15) + 0 = 0.35
    assert.ok(Math.abs(kb - 0.35) < 1e-12);
  });

  test(`[${target.name}] softmaxFromLogits & aTauFromLogits edge cases`, () => {
    const m = target.mod;
    const logits = [1e8 + 3.0, 1e8 + 2.0, 1e8 + 1.0, 1e8 - 5.0];
    const sm = m.softmaxFromLogits(logits, 1.0);
    const sum = sm.reduce((a, b) => a + b, 0);
    assert.ok(Math.abs(sum - 1.0) < 1e-12);

    assert.equal(m.aTauFromLogits(logits, 0.0), 4);
    assert.equal(m.aTauFromLogits(logits, 1.0), 0);
    assert.equal(m.aTauFromLogits([5, 5, 5, 5], 0.24), 4);
    assert.equal(m.aTauFromLogits([5, 5, 5, 5], 0.25), 0);

    const taus = [0.0, 0.1, 0.25, 0.5, 1.0];
    const fromLogits = m.aTauFromLogits(logits, taus);
    const fromProbs = taus.map((t) => m.accessibleVolume(sm, t));
    assert.deepEqual(Array.from(fromLogits), fromProbs);
  });

  test(`[${target.name}] solveCappedTsallis edge cases: alpha->1+, lam=0, lam=1e-9, tauMax=1/N, n=1, ties`, () => {
    const m = target.mod;
    const zipf = Array.from({ length: 12 }, (_, k) => 4.5 - 1.15 * Math.log(k + 1));

    // alpha -> 1+
    for (const alpha of [1 + 1e-9, 1 + 1e-12, 1.001]) {
      const res = m.solveCappedTsallis(zipf, alpha, 0.35, 0.25);
      const sum = res.probs.reduce((a, b) => a + b, 0);
      assert.ok(Math.abs(sum - 1.0) < 1e-11, `alpha=${alpha} sum=${sum}`);
      for (const px of res.probs) {
        assert.ok(px >= 0 && px <= 0.25 + 1e-12, `alpha=${alpha} px=${px}`);
      }
      const kkt = pick(res, "kkt_max_residual", "kktMaxResidual");
      assert.ok(kkt < 1e-8, `alpha=${alpha} kkt_max_residual=${kkt}`);

      const ent = m.bandpassTsallisEntropy(res.probs, alpha, 0.25);
      const lim = shannonCappedLimit(res.probs, 0.25);
      assert.ok(Math.abs(ent - lim) < (alpha < 1.0001 ? 1e-7 : 2e-3), `ent=${ent} lim=${lim}`);
    }

    // lam = 0 water-fill with exact ties
    const tiedQ = [3.0, 3.0, 2.0, 2.0, 2.0, 1.0];
    const wf = m.solveCappedTsallis(tiedQ, 2.0, 0.0, 0.30);
    // Top 2 get 0.30 each (0.60), remaining 0.40 split equally among 3 tied at 2.0 => 0.40/3
    assert.ok(Math.abs(wf.probs[0] - 0.30) < 1e-12);
    assert.ok(Math.abs(wf.probs[1] - 0.30) < 1e-12);
    assert.ok(Math.abs(wf.probs[2] - 0.40 / 3) < 1e-12);
    assert.ok(Math.abs(wf.probs[3] - 0.40 / 3) < 1e-12);
    assert.ok(Math.abs(wf.probs[4] - 0.40 / 3) < 1e-12);
    assert.equal(wf.probs[5], 0);

    // tiny lam = 1e-9
    const tinyLam = m.solveCappedTsallis(zipf, 1.75, 1e-9, 0.25);
    assert.ok(Math.abs(tinyLam.probs.reduce((a, b) => a + b, 0) - 1.0) < 1e-11);
    assert.ok(pick(tinyLam, "kkt_max_residual", "kktMaxResidual") < 1e-8);

    // tauMax = 1 / N boundary -> uniform
    const unifCap = m.solveCappedTsallis([4, 3, 2, 1], 1.75, 0.5, 0.25);
    for (const px of unifCap.probs) {
      assert.ok(Math.abs(px - 0.25) < 1e-12);
    }

    // tauMax = 1.0 (uncapped)
    const uncapped = m.solveCappedTsallis([10, 1, 0, -5], 2.0, 0.2, 1.0);
    assert.ok(uncapped.probs[0] > 0.9);
    assert.ok(Math.abs(uncapped.probs.reduce((a, b) => a + b, 0) - 1.0) < 1e-12);

    // n = 1
    const single = m.solveCappedTsallis([4.2], 2.0, 0.5, 1.0);
    assert.equal(single.probs.length, 1);
    assert.ok(Math.abs(single.probs[0] - 1.0) < 1e-12);

    // huge negative logits
    const neg = m.solveCappedTsallis([-1e8, -1e8 - 1, -1e8 - 2, -1e8 - 3], 1.8, 0.4, 0.5);
    assert.ok(Math.abs(neg.probs.reduce((a, b) => a + b, 0) - 1.0) < 1e-12);
  });

  test(`[${target.name}] input validation rejects empty and non-finite inputs`, () => {
    const m = target.mod;
    assert.throws(() => m.solveCappedTsallis([], 1.75, 0.35, 0.25));
    assert.throws(() => m.solveCappedTsallis([1, NaN, 2], 1.75, 0.35, 0.25));
    assert.throws(() => m.solveCappedTsallis([1, Infinity, 2], 1.75, 0.35, 0.25));
    assert.throws(() => m.solveCappedTsallis([1, 2, 3], 1.0, 0.35, 0.5));
    assert.throws(() => m.solveCappedTsallis([1, 2, 3], 2.0, -0.1, 0.5));
    assert.throws(() => m.solveCappedTsallis([1, 2, 3, 4], 2.0, 0.3, 0.20));
    assert.throws(() => m.softmaxFromLogits([1, NaN], 1.0));
    assert.throws(() => m.aTauFromLogits([], 0.1));
    assert.throws(() => m.kBand([0.5, 0.5], 0.3, 0.2));
    assert.throws(() => m.bandpassTsallisEntropy([0.5, 0.5], 1.0, 0.5));

    // Legacy solveBandpassKKT remains non-throwing on empty input
    const emptySol = m.solveBandpassKKT([]);
    assert.equal(emptySol.pStar.length, 0);
    assert.equal(emptySol.a0Support, 0);
  });

  test(`[${target.name}] R(w), R_tau(w), n400Leap, fastMapCrossover, semanticRegime`, () => {
    const m = target.mod;
    const sStar = 6.8;
    const rPeak = m.computeTokenResonance(sStar, 0.0, 1.0, 0.0, sStar, 1.0, 0.45);
    const rLow = m.computeTokenResonance(3.0, 0.0, 1.0, 0.0, sStar, 1.0, 0.45);
    const rHigh = m.computeTokenResonance(12.0, 0.0, 1.0, 0.0, sStar, 1.0, 0.45);
    assert.ok(Math.abs(rPeak - sStar) < 1e-12, "Goldilocks peak at S* equals S*");
    assert.ok(rPeak > rLow && rPeak > rHigh);

    const r100 = m.resonance100(rPeak, sStar, 0.45);
    assert.ok(r100 > 68 && r100 < 70);
    assert.equal(m.isChillPeak(rPeak, 0.2, 0.8, sStar, sStar), true);
    assert.equal(m.isChillPeak(rPeak, 0.9, 0.8, sStar, sStar), false);

    // n400Leap regimes
    const probs = Array.from({ length: 60 }, (_, i) => (i < 10 ? 0.08 : 0.2 / 50));
    assert.equal(m.n400Leap(probs, 0).regime, "cliche");
    assert.equal(m.n400Leap(probs, 12).regime, "sweet_spot_poetic_turn");

    // Fast-Map Crossover: A_low contracts and A_high transitions 0 -> >=1
    const pPrev = new Array(20).fill(0.05); // A_{0.02}=20, A_{0.25}=0
    const pCurr = [0.60, 0.20, 0.10, 0.05, 0.05, ...new Array(15).fill(0)]; // A_{0.02}=5, A_{0.25}=1
    const cross = m.detectFastMapCrossover(pPrev, pCurr, 0.02, 0.25);
    assert.equal(cross.crystallized, true);
    assert.equal(cross.crossover, true);
    assert.equal(pick(cross, "delta_a_low", "deltaALow"), 15);

    // Semantic regime
    assert.equal(m.classifySemanticRegime(new Array(100).fill(0.01), 0.02).regime, "word_salad");
    assert.equal(m.classifySemanticRegime([0.5, 0.5], 0.02).regime, "focused_duality");

    // R_tau(w) step (probability mode): uses S * exp(-S / S*), NO +1 in exponent
    const stepOut = m.computeRTauStep(
      {
        word: "ember",
        probs_prev: pPrev,
        probs_curr: pCurr,
        chosen_index: 1,
        h_meter: 0.2,
        phi_voice: 0.5,
      },
      0.02,
      0.25,
      6.8,
      1.0,
      0.45
    );
    const expectedS = -Math.log2(0.20);
    const expectedKernel = expectedS * Math.exp(-expectedS / 6.8);
    const expectedRTau = Math.exp(-0.2) * expectedKernel * (15 + 1) * (1 + 0.45 * 0.5);
    assert.ok(Math.abs(pick(stepOut, "r_tau", "rTau") - expectedRTau) < 1e-12);
    assert.equal(pick(stepOut, "fast_map_crossover", "fastMapCrossover"), true);

    // R_tau sequence
    const seq = m.computeRTauSequence(
      [
        { word: "ember", probs_prev: pPrev, probs_curr: pCurr, chosen_index: 1, h_meter: 0.2, phi_voice: 0.5 },
      ],
      0.02,
      0.25,
      6.8,
      1.0,
      0.45
    );
    assert.ok(Math.abs(pick(seq, "r_tau_total", "rTauTotal") - expectedRTau) < 1e-12);
  });
}

for (const target of yinTargets) {
  test(`[${target.name}] detectPitchYinJs valid tones, silence, DC, NaN/Inf, bounds, short buffer`, () => {
    const fn = target.mod.detectPitchYinJs;
    const fs = 44100;

    // 220 Hz, 110 Hz, 440 Hz pure sines
    for (const hz of [110, 220, 440]) {
      const buf = new Float32Array(2048);
      for (let i = 0; i < buf.length; i++) {
        buf[i] = 0.5 * Math.sin((2 * Math.PI * hz * i) / fs);
      }
      const out = fn(buf, fs, 70, 520, 0.15);
      assert.ok(out.f0Hz !== null, `Expected F0 for ${hz}Hz`);
      assert.ok(Math.abs(out.f0Hz - hz) < 0.5, `Expected ~${hz}Hz, got ${out.f0Hz}`);
      assert.ok(out.clarity > 0.95);
    }

    // Silence
    const silence = new Float32Array(2048);
    assert.deepEqual(fn(silence, fs), { f0Hz: null, clarity: 0, rmsEnergy: 0 });

    // Constant DC
    const dc = new Float32Array(2048).fill(0.4);
    const dcOut = fn(dc, fs);
    assert.equal(dcOut.f0Hz, null);
    assert.equal(dcOut.clarity, 0);

    // NaN & Infinity
    const hasNan = new Float32Array(2048).fill(0.2);
    hasNan[100] = NaN;
    assert.deepEqual(fn(hasNan, fs), { f0Hz: null, clarity: 0, rmsEnergy: 0 });

    const hasInf = new Float32Array(2048).fill(0.2);
    hasInf[50] = Infinity;
    assert.deepEqual(fn(hasInf, fs), { f0Hz: null, clarity: 0, rmsEnergy: 0 });

    // Out-of-band below minFreq (45 Hz when range is [70, 520]) and above maxFreq without in-band subharmonics (700 Hz in [600, 650])
    const low = new Float32Array(2048);
    for (let i = 0; i < low.length; i++) low[i] = 0.5 * Math.sin((2 * Math.PI * 45 * i) / fs);
    const lowOut = fn(low, fs, 70, 520, 0.15);
    assert.equal(lowOut.f0Hz, null);

    const high = new Float32Array(2048);
    for (let i = 0; i < high.length; i++) high[i] = 0.5 * Math.sin((2 * Math.PI * 700 * i) / fs);
    const highOut = fn(high, fs, 600, 650, 0.15);
    assert.equal(highOut.f0Hz, null);

    // Short buffer / invalid params
    assert.deepEqual(fn(new Float32Array(32), fs), { f0Hz: null, clarity: 0, rmsEnergy: 0 });
    assert.deepEqual(fn(new Float32Array(2048).fill(0.2), -44100), { f0Hz: null, clarity: 0, rmsEnergy: 0 });
    assert.deepEqual(fn(new Float32Array(2048).fill(0.2), fs, 500, 100), { f0Hz: null, clarity: 0, rmsEnergy: 0 });
  });

  test(`[${target.name}] computeProsodicEntropyJs`, () => {
    const fn = target.mod.computeProsodicEntropyJs;
    assert.equal(typeof fn, "function", "computeProsodicEntropyJs must be exported");

    const tooFew = fn([500, 50, 5000, NaN], 0.55);
    const expectedLock = Math.min(0.99, Math.max(0.22, Math.exp(-0.55 * 0.22)));
    assert.ok(Math.abs(pick(tooFew, "prosodicEntropyBits", "hMeterBits") - 0.22) < 1e-12);
    assert.ok(Math.abs(tooFew.prosodicLock - expectedLock) < 1e-12);

    const steady = fn([500, 500, 500, 500], 0.55);
    assert.ok(Math.abs(pick(steady, "prosodicEntropyBits", "hMeterBits") - 0.0) < 1e-12);
    assert.ok(Math.abs(steady.prosodicLock - 0.99) < 1e-12);

    // Mean = 500; deviations: 500 (0%), 560 (12%), 650 (30%), 290 (42%) => 1 each in 4 bins => H = 2.0 bits
    const fourBins = fn([500, 560, 650, 290], 0.55);
    assert.ok(Math.abs(pick(fourBins, "prosodicEntropyBits", "hMeterBits") - 2.0) < 1e-12);
  });
}
