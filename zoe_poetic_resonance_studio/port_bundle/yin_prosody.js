/**
 * Zoe Swellmark Poetic Resonance Studio -- Zero-CDN Static Module
 * Pure JavaScript YIN Fundamental Frequency (F0) Estimator (de Cheveigne & Kawahara, 2002)
 * and Inter-Onset Prosodic Entropy H_meter(t) Calculator.
 *
 * Hardened against NaN/Infinity samples, invalid parameters, silence, constant DC,
 * non-convex parabolic lag triples, and out-of-band F0 estimates.
 * Dual-export UMD/IIFE for local file, HTTP, and Node.
 */
(function (root, factory) {
  "use strict";
  var api = factory();
  if (typeof module === "object" && module.exports) {
    module.exports = api;
  }
  root.ZoeYinProsody = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  function clamp(val, lo, hi) {
    if (val < lo) return lo;
    if (val > hi) return hi;
    return val;
  }

  function detectPitchYinJs(samples, sampleRate, minFreq, maxFreq, threshold) {
    if (sampleRate === undefined) sampleRate = 44100;
    if (minFreq === undefined) minFreq = 70;
    if (maxFreq === undefined) maxFreq = 520;
    if (threshold === undefined) threshold = 0.15;

    if (!samples || typeof samples.length !== "number") {
      return { f0Hz: null, clarity: 0, rmsEnergy: 0 };
    }
    var n = samples.length;
    if (
      n < 64 ||
      !Number.isFinite(sampleRate) || sampleRate <= 0.0 ||
      !Number.isFinite(minFreq) || !Number.isFinite(maxFreq) ||
      minFreq <= 0.0 || minFreq >= maxFreq ||
      !Number.isFinite(threshold) || threshold <= 0.0 || threshold >= 1.0
    ) {
      return { f0Hz: null, clarity: 0, rmsEnergy: 0 };
    }

    var sumSq = 0.0;
    for (var i = 0; i < n; i++) {
      var s = samples[i];
      if (!Number.isFinite(s)) {
        return { f0Hz: null, clarity: 0, rmsEnergy: 0 };
      }
      sumSq += s * s;
    }
    var rms = Math.sqrt(sumSq / n);
    if (!Number.isFinite(rms) || rms < 0.008) {
      return { f0Hz: null, clarity: 0, rmsEnergy: Number.isFinite(rms) ? rms : 0 };
    }

    var tauMin = Math.max(2, Math.floor(sampleRate / maxFreq));
    var tauMax = Math.min(Math.floor(n / 2), Math.ceil(sampleRate / minFreq));
    if (tauMin >= tauMax) {
      return { f0Hz: null, clarity: 0, rmsEnergy: rms };
    }

    var diff = new Float64Array(tauMax + 1);
    var win = n - tauMax;
    for (var tau = 1; tau <= tauMax; tau++) {
      var acc = 0.0;
      for (var j = 0; j < win; j++) {
        var d = samples[j] - samples[j + tau];
        acc += d * d;
      }
      diff[tau] = acc;
    }

    var cmndf = new Float64Array(tauMax + 1);
    cmndf[0] = 1.0;
    var running = 0.0;
    for (var t = 1; t <= tauMax; t++) {
      running += diff[t];
      cmndf[t] = running > 1e-15 ? (diff[t] * t) / running : 1.0;
    }

    var chosenTau = -1;
    for (var k = tauMin; k < tauMax; k++) {
      if (cmndf[k] < threshold) {
        while (k + 1 < tauMax && cmndf[k + 1] < cmndf[k]) {
          k++;
        }
        chosenTau = k;
        break;
      }
    }

    if (chosenTau === -1) {
      var minIdx = tauMin;
      for (var m = tauMin + 1; m <= tauMax; m++) {
        if (cmndf[m] < cmndf[minIdx]) minIdx = m;
      }
      if (cmndf[minIdx] < 0.38) {
        chosenTau = minIdx;
      } else {
        return {
          f0Hz: null,
          clarity: clamp(1.0 - cmndf[minIdx], 0.0, 1.0),
          rmsEnergy: rms
        };
      }
    }

    var refinedTau = chosenTau;
    if (chosenTau > 1 && chosenTau < tauMax) {
      var s0 = cmndf[chosenTau - 1];
      var s1 = cmndf[chosenTau];
      var s2 = cmndf[chosenTau + 1];
      var curvature = s0 + s2 - 2.0 * s1;
      if (curvature > 1e-12) {
        var delta = clamp((s0 - s2) / (2.0 * curvature), -0.5, 0.5);
        refinedTau = Math.max(1.0, chosenTau + delta);
      }
    }

    var clarity = clamp(1.0 - cmndf[chosenTau], 0.0, 1.0);
    var freq = sampleRate / refinedTau;
    if (!Number.isFinite(freq) || freq < minFreq * 0.98 || freq > maxFreq * 1.02) {
      return { f0Hz: null, clarity: clarity, rmsEnergy: rms };
    }

    return {
      f0Hz: freq,
      clarity: clarity,
      rmsEnergy: rms
    };
  }

  function computeProsodicEntropyJs(intervalsMs, lambdaMeter) {
    if (lambdaMeter === undefined) lambdaMeter = 0.55;
    var lam = Number.isFinite(lambdaMeter) ? Math.max(0.0, lambdaMeter) : 0.0;
    var valid = [];
    if (intervalsMs && typeof intervalsMs.length === "number") {
      for (var i = 0; i < intervalsMs.length; i++) {
        var dt = intervalsMs[i];
        if (typeof dt === "number" && Number.isFinite(dt) && dt >= 120.0 && dt <= 2600.0) {
          valid.push(dt);
        }
      }
    }

    if (valid.length < 2) {
      var defH = 0.22;
      var defLock = clamp(Math.exp(-lam * defH), 0.22, 0.99);
      return { prosodicEntropyBits: defH, hMeterBits: defH, prosodicLock: defLock };
    }

    var sum = 0.0;
    for (var j = 0; j < valid.length; j++) sum += valid[j];
    var mean = sum / valid.length;
    var denom = Math.max(1.0, mean);

    var bins = [0, 0, 0, 0];
    for (var k = 0; k < valid.length; k++) {
      var relDev = Math.abs(valid[k] - mean) / denom;
      if (relDev < 0.10) bins[0]++;
      else if (relDev < 0.22) bins[1]++;
      else if (relDev < 0.38) bins[2]++;
      else bins[3]++;
    }

    var total = valid.length;
    var hBits = 0.0;
    for (var b = 0; b < 4; b++) {
      if (bins[b] > 0) {
        var p = bins[b] / total;
        hBits -= p * Math.log2(p);
      }
    }
    var lock = clamp(Math.exp(-lam * hBits), 0.22, 0.99);
    return { prosodicEntropyBits: hBits, hMeterBits: hBits, prosodicLock: lock };
  }

  return {
    detectPitchYinJs: detectPitchYinJs,
    computeProsodicEntropyJs: computeProsodicEntropyJs
  };
});
