import assert from "node:assert/strict";
import { accessibleVolume, enclosedStaircaseArea, solveBandpassKKT } from "../src/bandpass_kkt.js";
import { detectPitchYinJs } from "../src/yin_prosody.js";

// 1. Verify Bandpass KKT Variational Root Solver p*(x) & Accessible Volume invariants
const zipfQ = Array.from({ length: 12 }, (_, k) => 4.5 - 1.15 * Math.log(k + 1));
const sol = solveBandpassKKT(zipfQ, 2.0, 0.80, 0.25, 0.05);

const area = enclosedStaircaseArea(sol.pStar);
assert(Math.abs(area - 1.0) < 1e-10, `Expected unit enclosed area, got ${area}`);

for (const p of sol.pStar) {
  assert(p <= 0.25 + 1e-7, `Expected anti-cliche cap <= 0.25, got ${p}`);
}
assert(sol.a0Support === 5, `Expected exact sparse support A_0(p*) = 5 on 12-state Zipf, got ${sol.a0Support}`);

// Verify sharp Markov bound A_tau(p) <= ceil(1/tau) - 1
for (const tau of [0.05, 0.12, 0.20, 0.30]) {
  const aTau = accessibleVolume(sol.pStar, tau);
  const bound = Math.ceil(1.0 / tau) - 1;
  assert(aTau <= bound, `Markov bound violated at tau=${tau}: ${aTau} > ${bound}`);
}

// 2. Verify YIN Fundamental Frequency (F0) Pitch Estimator on pure 220 Hz sine wave
const fs = 44100;
const targetHz = 220.0;
const pcm = new Float32Array(2048);
for (let i = 0; i < pcm.length; i++) {
  pcm[i] = 0.5 * Math.sin((2 * Math.PI * targetHz * i) / fs);
}
const yinOut = detectPitchYinJs(pcm, fs);
assert(yinOut.f0Hz !== null, "YIN failed to detectvoiced 220 Hz tone");
assert(Math.abs(yinOut.f0Hz - targetHz) < 0.25, `YIN F0 drift: expected 220.0 Hz, got ${yinOut.f0Hz}`);
assert(yinOut.clarity > 0.95, `Expected high YIN clarity > 0.95, got ${yinOut.clarity}`);

console.log("[PASS] All Accessible-Volume KKT, Layer-Cake, Markov, and YIN F0 DSP checks verified.");
