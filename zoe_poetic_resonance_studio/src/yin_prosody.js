/**
 * Pure JavaScript YIN Fundamental Frequency (F0) Estimator (de Cheveigne & Kawahara, 2002)
 * and Prosodic Entropy H_meter calculator (companion fallback to Tauri's Rust DSP command).
 */

export function detectPitchYinJs(
  samples,
  sampleRate = 44100,
  minFreq = 70,
  maxFreq = 520,
  threshold = 0.15
) {
  if (!samples || typeof samples.length !== "number") {
    return { f0Hz: null, clarity: 0, rmsEnergy: 0 };
  }
  const n = samples.length;
  if (
    n < 64 ||
    typeof sampleRate !== "number" ||
    !Number.isFinite(sampleRate) ||
    sampleRate <= 0 ||
    typeof minFreq !== "number" ||
    !Number.isFinite(minFreq) ||
    typeof maxFreq !== "number" ||
    !Number.isFinite(maxFreq) ||
    minFreq <= 0 ||
    minFreq >= maxFreq ||
    typeof threshold !== "number" ||
    !Number.isFinite(threshold) ||
    threshold <= 0 ||
    threshold >= 1
  ) {
    return { f0Hz: null, clarity: 0, rmsEnergy: 0 };
  }

  let sumSq = 0;
  for (let i = 0; i < n; i++) {
    const s = samples[i];
    if (typeof s !== "number" || !Number.isFinite(s)) {
      return { f0Hz: null, clarity: 0, rmsEnergy: 0 };
    }
    sumSq += s * s;
  }
  const rms = Math.sqrt(sumSq / n);
  if (!Number.isFinite(rms) || rms < 0.008) {
    return { f0Hz: null, clarity: 0, rmsEnergy: Number.isFinite(rms) ? rms : 0 };
  }

  const tauMin = Math.max(2, Math.floor(sampleRate / maxFreq));
  const tauMax = Math.min(Math.floor(n / 2), Math.ceil(sampleRate / minFreq));
  if (tauMin >= tauMax) return { f0Hz: null, clarity: 0, rmsEnergy: rms };

  const diff = new Float64Array(tauMax + 1);
  const win = n - tauMax;
  for (let tau = 1; tau <= tauMax; tau++) {
    let acc = 0;
    for (let j = 0; j < win; j++) {
      const d = samples[j] - samples[j + tau];
      acc += d * d;
    }
    diff[tau] = acc;
  }

  const cmndf = new Float64Array(tauMax + 1);
  cmndf[0] = 1.0;
  let running = 0;
  for (let tau = 1; tau <= tauMax; tau++) {
    running += diff[tau];
    cmndf[tau] = running > 1e-15 ? (diff[tau] * tau) / running : 1.0;
  }

  let chosenTau = -1;
  for (let tau = tauMin; tau < tauMax; tau++) {
    if (cmndf[tau] < threshold) {
      while (tau + 1 < tauMax && cmndf[tau + 1] < cmndf[tau]) tau++;
      chosenTau = tau;
      break;
    }
  }

  if (chosenTau === -1) {
    let minIdx = tauMin;
    for (let tau = tauMin + 1; tau <= tauMax; tau++) {
      if (cmndf[tau] < cmndf[minIdx]) minIdx = tau;
    }
    if (cmndf[minIdx] < 0.38) chosenTau = minIdx;
    else {
      return {
        f0Hz: null,
        clarity: Math.max(0, Math.min(1, 1 - cmndf[minIdx])),
        rmsEnergy: rms
      };
    }
  }

  let refinedTau = chosenTau;
  if (chosenTau > 1 && chosenTau < tauMax) {
    const s0 = cmndf[chosenTau - 1];
    const s1 = cmndf[chosenTau];
    const s2 = cmndf[chosenTau + 1];
    const curvature = s0 + s2 - 2 * s1;
    if (curvature > 1e-12) {
      const delta = Math.max(-0.5, Math.min(0.5, (s0 - s2) / (2 * curvature)));
      refinedTau = Math.max(1.0, chosenTau + delta);
    }
  }

  const clarity = Math.max(0, Math.min(1, 1 - cmndf[chosenTau]));
  const freq = sampleRate / refinedTau;
  if (!Number.isFinite(freq) || freq < minFreq * 0.98 || freq > maxFreq * 1.02) {
    return { f0Hz: null, clarity, rmsEnergy: rms };
  }

  return {
    f0Hz: freq,
    clarity,
    rmsEnergy: rms
  };
}

export function computeProsodicEntropyJs(intervalsMs, lambdaMeter = 0.55) {
  const lam = Number.isFinite(lambdaMeter) ? Math.max(0.0, lambdaMeter) : 0.0;
  const valid = [];
  if (intervalsMs && typeof intervalsMs.length === "number") {
    for (let i = 0; i < intervalsMs.length; i++) {
      const dt = intervalsMs[i];
      if (typeof dt === "number" && Number.isFinite(dt) && dt >= 120.0 && dt <= 2600.0) {
        valid.push(dt);
      }
    }
  }
  if (valid.length < 2) {
    const hDefault = 0.22;
    const lockDefault = Math.max(0.22, Math.min(0.99, Math.exp(-lam * hDefault)));
    return { prosodicEntropyBits: hDefault, prosodicLock: lockDefault };
  }

  let sum = 0;
  for (let i = 0; i < valid.length; i++) sum += valid[i];
  const mean = sum / valid.length;
  const denom = Math.max(mean, 1.0);
  const bins = [0, 0, 0, 0];
  for (let i = 0; i < valid.length; i++) {
    const relDev = Math.abs(valid[i] - mean) / denom;
    if (relDev < 0.10) bins[0]++;
    else if (relDev < 0.22) bins[1]++;
    else if (relDev < 0.38) bins[2]++;
    else bins[3]++;
  }

  const total = valid.length;
  let hBits = 0.0;
  for (let i = 0; i < 4; i++) {
    if (bins[i] > 0) {
      const p = bins[i] / total;
      hBits -= p * Math.log2(p);
    }
  }
  const lock = Math.max(0.22, Math.min(0.99, Math.exp(-lam * hBits)));
  return { prosodicEntropyBits: hBits, prosodicLock: lock };
}
