/**
 * Accessible Volume A_tau(p), Exact Closed-Form Bandpass KKT Variational Policy p*(x),
 * and Poetic Resonance R(w) / R_tau(w) Functional.
 * Mirrors `src-tauri/src/accessible_volume.rs`, `src-tauri/src/resonance.rs`, and
 * `swellmark.py` to < 1e-12 mathematical parity.
 */

export const S_STAR_DEFAULT = 6.8;
export const LAMBDA_METER_DEFAULT = 1.0;
export const GAMMA_VOICE_DEFAULT = 0.45;

function fsum(arr) {
  const partials = [];
  for (let idx = 0; idx < arr.length; idx++) {
    let x = arr[idx];
    if (!Number.isFinite(x)) return x;
    let i = 0;
    for (let j = 0; j < partials.length; j++) {
      let y = partials[j];
      if (Math.abs(x) < Math.abs(y)) {
        const tmp = x;
        x = y;
        y = tmp;
      }
      const hi = x + y;
      const lo = y - (hi - x);
      if (lo !== 0.0) {
        partials[i++] = lo;
      }
      x = hi;
    }
    partials.length = i;
    if (x !== 0.0) partials.push(x);
  }
  let sum = 0.0;
  for (let j = partials.length - 1; j >= 0; j--) {
    sum += partials[j];
  }
  return sum;
}

function validateFiniteVector(values, name = "values") {
  if (
    values == null ||
    typeof values === "string" ||
    typeof values.length !== "number"
  ) {
    throw new Error(`${name} must be a non-empty sequence of finite numbers`);
  }
  const n = values.length;
  if (n === 0) {
    throw new Error(`${name} must be non-empty`);
  }
  const out = new Array(n);
  for (let i = 0; i < n; i++) {
    const raw = values[i];
    if (typeof raw !== "number" || !Number.isFinite(raw)) {
      throw new Error(`${name}[${i}] must be finite, got ${String(raw)}`);
    }
    out[i] = raw;
  }
  return out;
}

function parseNormalizeFlag(normalizeOrOpts) {
  if (typeof normalizeOrOpts === "boolean") return normalizeOrOpts;
  if (normalizeOrOpts && typeof normalizeOrOpts === "object") {
    return Boolean(normalizeOrOpts.normalize);
  }
  return false;
}

export function normalizeProbs(values) {
  const vec = validateFiniteVector(values, "values");
  for (let i = 0; i < vec.length; i++) {
    if (vec[i] < 0.0) {
      throw new Error(`values[${i}] must be non-negative, got ${vec[i]}`);
    }
  }
  const total = fsum(vec);
  if (!Number.isFinite(total) || total <= 0.0) {
    throw new Error("Total weight must be strictly positive");
  }
  return vec.map((v) => v / total);
}

function validateSimplex(probs, normalize = false) {
  if (normalize) return normalizeProbs(probs);
  const vec = validateFiniteVector(probs, "probs");
  for (let i = 0; i < vec.length; i++) {
    if (vec[i] < 0.0) {
      throw new Error(`probs[${i}] must be non-negative, got ${vec[i]}`);
    }
  }
  const total = fsum(vec);
  if (Math.abs(total - 1.0) > 1e-9) {
    throw new Error(`probs must sum to 1.0 within 1e-9, got ${total}`);
  }
  return vec;
}

function bisectRight(sortedAsc, x) {
  let lo = 0;
  let hi = sortedAsc.length;
  while (lo < hi) {
    const mid = (lo + hi) >>> 1;
    if (x < sortedAsc[mid]) hi = mid;
    else lo = mid + 1;
  }
  return lo;
}

export function softmaxFromLogits(logits, temperature = 1.0) {
  const vec = validateFiniteVector(logits, "logits");
  if (typeof temperature !== "number" || !Number.isFinite(temperature) || temperature <= 0.0) {
    throw new Error(`temperature must be finite and > 0, got ${String(temperature)}`);
  }
  let m = -Infinity;
  for (let i = 0; i < vec.length; i++) {
    if (vec[i] > m) m = vec[i];
  }
  const ex = new Array(vec.length);
  for (let i = 0; i < vec.length; i++) {
    ex[i] = Math.exp((vec[i] - m) / temperature);
  }
  const total = fsum(ex);
  return ex.map((e) => e / total);
}

export function accessibleVolume(probs, tau, normalizeOrOpts = false) {
  if (typeof tau !== "number" || !Number.isFinite(tau) || tau < 0.0) {
    throw new Error(`tau must be finite and >= 0.0, got ${String(tau)}`);
  }
  const p = validateSimplex(probs, parseNormalizeFlag(normalizeOrOpts));
  let count = 0;
  for (let i = 0; i < p.length; i++) {
    if (p[i] > tau) count++;
  }
  return count;
}

function countFromSortedZ(zSorted, minZ, lnZ, posExp, tau) {
  const n = zSorted.length;
  if (tau === 0.0) return posExp;
  if (tau >= 1.0) return 0;
  if (minZ === 0.0) {
    return tau >= 1.0 / n ? 0 : n;
  }
  const thresh = lnZ + Math.log(tau);
  const count = n - bisectRight(zSorted, thresh);
  const markovCap = Math.ceil(1.0 / tau) - 1;
  return Math.min(markovCap, count);
}

export function aTauFromLogits(logits, taus) {
  if (typeof taus === "boolean") {
    throw new Error(`taus cannot be boolean`);
  }
  const vec = validateFiniteVector(logits, "logits");
  const n = vec.length;
  let m = -Infinity;
  for (let i = 0; i < n; i++) {
    if (vec[i] > m) m = vec[i];
  }
  const z = new Array(n);
  let minZ = Infinity;
  const ex = new Array(n);
  let posExp = 0;
  for (let i = 0; i < n; i++) {
    const zv = vec[i] - m;
    z[i] = zv;
    if (zv < minZ) minZ = zv;
    const ev = Math.exp(zv);
    ex[i] = ev;
    if (ev > 0.0) posExp++;
  }
  const lnZ = Math.log(fsum(ex));

  if (typeof taus === "number") {
    if (!Number.isFinite(taus) || taus < 0.0) {
      throw new Error(`tau must be finite and >= 0.0, got ${String(taus)}`);
    }
    if (taus === 0.0) return posExp;
    if (taus >= 1.0) return 0;
    if (minZ === 0.0) return taus >= 1.0 / n ? 0 : n;
    const thresh = lnZ + Math.log(taus);
    let count = 0;
    for (let i = 0; i < n; i++) {
      if (z[i] > thresh) count++;
    }
    const markovCap = Math.ceil(1.0 / taus) - 1;
    return Math.min(markovCap, count);
  }

  if (taus == null || typeof taus === "string" || typeof taus.length !== "number") {
    throw new Error("taus must be a number or sequence of numbers");
  }
  const tauList = new Array(taus.length);
  for (let i = 0; i < taus.length; i++) {
    const t = taus[i];
    if (typeof t !== "number" || !Number.isFinite(t) || t < 0.0) {
      throw new Error(`taus[${i}] must be finite and >= 0.0, got ${String(t)}`);
    }
    tauList[i] = t;
  }
  const zSorted = z.slice().sort((a, b) => a - b);
  return tauList.map((tau) => countFromSortedZ(zSorted, minZ, lnZ, posExp, tau));
}

export function enclosedStaircaseArea(probs) {
  const arr = [];
  for (let i = 0; i < probs.length; i++) {
    if (probs[i] > 0.0) arr.push(probs[i]);
  }
  return fsum(arr);
}

function layerCakeFunctional(probs, phi, normalize = false) {
  const phi0 = phi(0.0);
  if (!Number.isFinite(phi0) || Math.abs(phi0) > 1e-15) {
    throw new Error(`phi(0) must be 0 within 1e-15, got ${phi0}`);
  }
  const p = validateSimplex(probs, normalize);
  const tSorted = p.slice().sort((a, b) => a - b);
  const n = tSorted.length;
  let total = 0.0;
  let prevT = 0.0;
  let prevPhi = phi0;
  for (let i = 0; i < n; i++) {
    const currT = tSorted[i];
    if (currT > prevT) {
      const currPhi = phi(currT);
      total += (n - i) * (currPhi - prevPhi);
      prevT = currT;
      prevPhi = currPhi;
    }
  }
  return total;
}

export function kBand(probs, tauMin, tauMax, normalizeOrOpts = false) {
  if (
    typeof tauMin !== "number" ||
    typeof tauMax !== "number" ||
    !Number.isFinite(tauMin) ||
    !Number.isFinite(tauMax)
  ) {
    throw new Error("tauMin and tauMax must be finite");
  }
  if (!(0.0 < tauMin && tauMin < tauMax && tauMax <= 1.0)) {
    throw new Error(`Require 0 < tauMin < tauMax <= 1.0, got (${tauMin}, ${tauMax})`);
  }
  return layerCakeFunctional(
    probs,
    (u) => Math.max(0.0, Math.min(u, tauMax) - tauMin),
    parseNormalizeFlag(normalizeOrOpts)
  );
}

export function bandpassTsallisEntropy(
  probs,
  alpha = 1.75,
  tauMax = 0.25,
  normalizeOrOpts = false
) {
  if (typeof alpha !== "number" || !Number.isFinite(alpha) || alpha <= 1.0) {
    throw new Error(`alpha must be finite and > 1.0, got ${String(alpha)}`);
  }
  if (
    typeof tauMax !== "number" ||
    !Number.isFinite(tauMax) ||
    !(0.0 < tauMax && tauMax <= 1.0)
  ) {
    throw new Error(`tauMax must be finite in (0, 1], got ${String(tauMax)}`);
  }
  const am1 = alpha - 1.0;
  const phiCapped = (u) => {
    const cu = Math.min(u, tauMax);
    if (cu <= 0.0) return 0.0;
    return (-cu * Math.expm1(am1 * Math.log(cu))) / am1;
  };
  return layerCakeFunctional(probs, phiCapped, parseNormalizeFlag(normalizeOrOpts));
}

export function tailLeak(probs, tauMin, normalizeOrOpts = false) {
  if (typeof tauMin !== "number" || !Number.isFinite(tauMin) || tauMin < 0.0) {
    throw new Error(`tauMin must be finite and >= 0.0, got ${String(tauMin)}`);
  }
  const p = validateSimplex(probs, parseNormalizeFlag(normalizeOrOpts));
  const leaked = [];
  for (let i = 0; i < p.length; i++) {
    if (p[i] > 0.0 && p[i] < tauMin) leaked.push(p[i]);
  }
  return fsum(leaked);
}

function waterFill(qVec, tauMax) {
  const n = qVec.length;
  const probs = new Array(n).fill(0.0);
  let remaining = 1.0;
  const idxSorted = Array.from({ length: n }, (_, i) => i).sort((a, b) => qVec[b] - qVec[a]);
  const groups = [];
  for (let k = 0; k < n; k++) {
    const idx = idxSorted[k];
    const val = qVec[idx];
    if (groups.length === 0 || val < groups[groups.length - 1].val) {
      groups.push({ val, idxs: [idx] });
    } else {
      groups[groups.length - 1].idxs.push(idx);
    }
  }
  let waterLevel = qVec[idxSorted[n - 1]];
  for (let g = 0; g < groups.length; g++) {
    if (remaining <= 0.0) break;
    const { val, idxs } = groups[g];
    const cap = idxs.length * tauMax;
    if (remaining >= cap - 1e-15) {
      const alloc = Math.min(tauMax, remaining / idxs.length);
      for (let j = 0; j < idxs.length; j++) probs[idxs[j]] = alloc;
      remaining -= alloc * idxs.length;
      waterLevel = val;
    } else {
      const alloc = remaining / idxs.length;
      for (let j = 0; j < idxs.length; j++) probs[idxs[j]] = alloc;
      remaining = 0.0;
      waterLevel = val;
      break;
    }
  }
  if (remaining > 0.0) {
    for (let g = 0; g < groups.length && remaining > 0.0; g++) {
      const idxs = groups[g].idxs;
      for (let j = 0; j < idxs.length && remaining > 0.0; j++) {
        const idx = idxs[j];
        const headroom = tauMax - probs[idx];
        if (headroom > 0.0) {
          const add = Math.min(headroom, remaining);
          probs[idx] += add;
          remaining -= add;
        }
      }
    }
  }
  return [probs, waterLevel];
}

function computeKktResidualShifted(qs, probs, nu, alpha, lam, tauMax) {
  const am1 = alpha - 1.0;
  const n = qs.length;
  if (lam <= 0.0) {
    let maxRes = 0.0;
    for (let i = 0; i < n; i++) {
      const gx = qs[i] - nu;
      const pVal = probs[i];
      let res;
      if (pVal <= 0.0) res = Math.max(0.0, gx);
      else if (pVal >= tauMax - 1e-15 && tauMax < 1.0 + 1e-15) res = Math.max(0.0, -gx);
      else res = Math.abs(gx);
      if (res > maxRes) maxRes = res;
    }
    return maxRes;
  }

  const c = am1 / (alpha * lam);
  const lnTauMax = Math.log(tauMax);
  let maxRes = 0.0;
  for (let i = 0; i < n; i++) {
    const qS = qs[i];
    const pVal = probs[i];
    let res;
    if (pVal <= 0.0) {
      const arg = c * (qS - nu);
      if (arg > -1.0) {
        const gx = qS - ((alpha * lam) / am1) * arg - nu;
        res = Math.abs(gx);
      } else {
        const gx = qS - nu + (alpha * lam) / am1;
        res = Math.max(0.0, gx);
      }
    } else if (pVal >= tauMax - 1e-15 && tauMax < 1.0 + 1e-15) {
      const scaleT = alpha * lam * (Math.expm1(am1 * lnTauMax) / am1);
      const gx = qS - scaleT - nu;
      res = Math.max(0.0, -gx);
    } else {
      const scaleP = alpha * lam * (Math.expm1(am1 * Math.log(pVal)) / am1);
      const gx = qS - scaleP - nu;
      res = Math.abs(gx);
    }
    if (res > maxRes) maxRes = res;
  }
  return maxRes;
}

function attachPolicyAliases(res) {
  const aliases = {
    expectedQ: "expected_q",
    objectiveValue: "objective_value",
    kktMaxResidual: "kkt_max_residual",
    sumError: "sum_error",
    supportSize: "support_size",
    clicheCappedCount: "cliche_capped_count"
  };
  for (const [camel, snake] of Object.entries(aliases)) {
    Object.defineProperty(res, camel, {
      get() {
        return this[snake];
      },
      enumerable: false
    });
  }
  return res;
}

export function solveCappedTsallis(Q, alpha = 1.75, lam = 0.35, tauMax = 0.25) {
  const qVec = validateFiniteVector(Q, "Q");
  const n = qVec.length;
  if (typeof alpha !== "number" || !Number.isFinite(alpha) || alpha <= 1.0) {
    throw new Error(`alpha must be finite and > 1.0, got ${String(alpha)}`);
  }
  if (typeof lam !== "number" || !Number.isFinite(lam) || lam < 0.0) {
    throw new Error(`lam must be finite and >= 0.0, got ${String(lam)}`);
  }
  if (
    typeof tauMax !== "number" ||
    !Number.isFinite(tauMax) ||
    tauMax > 1.0 ||
    tauMax * n < 1.0 - 1e-12
  ) {
    throw new Error(
      `tauMax must satisfy 1/|X| <= tauMax <= 1.0 (|X|=${n}), got ${String(tauMax)}`
    );
  }

  let qMax = -Infinity;
  let qMinShift = Infinity;
  for (let i = 0; i < n; i++) {
    if (qVec[i] > qMax) qMax = qVec[i];
  }
  const qs = new Array(n);
  for (let i = 0; i < n; i++) {
    const v = qVec[i] - qMax;
    qs[i] = v;
    if (v < qMinShift) qMinShift = v;
  }

  const am1 = alpha - 1.0;

  const finalize = (probs, mu, nu, effectiveLam) => {
    const pq = new Array(n);
    let supportSize = 0;
    let clicheCappedCount = 0;
    for (let i = 0; i < n; i++) {
      pq[i] = probs[i] * qVec[i];
      if (probs[i] > 0.0) supportSize++;
      if (probs[i] >= tauMax - 1e-12) clicheCappedCount++;
    }
    const expQ = fsum(pq);
    const ent = bandpassTsallisEntropy(probs, alpha, tauMax, false);
    const obj = expQ + effectiveLam * ent;
    const kkt = computeKktResidualShifted(qs, probs, nu, alpha, effectiveLam, tauMax);
    const sumErr = Math.abs(fsum(probs) - 1.0);
    return attachPolicyAliases({
      probs,
      mu,
      nu,
      expected_q: expQ,
      objective_value: obj,
      kkt_max_residual: kkt,
      sum_error: sumErr,
      support_size: supportSize,
      cliche_capped_count: clicheCappedCount
    });
  };

  if (tauMax * n <= 1.0 + 1e-12) {
    const probs = new Array(n).fill(1.0 / n);
    const nu = qMinShift;
    const mu = qMax + nu - (lam > 0.0 ? (alpha * lam) / am1 : 0.0);
    return finalize(probs, mu, nu, lam);
  }

  const c = lam > 0.0 ? am1 / (alpha * lam) : Infinity;
  if (lam === 0.0 || !Number.isFinite(c)) {
    const [probs, mu] = waterFill(qVec, tauMax);
    const nu = mu - qMax;
    return finalize(probs, mu, nu, 0.0);
  }

  const expm1Tmax = Math.expm1(am1 * Math.log(tauMax));
  let nuLo = qMinShift - expm1Tmax / c - 1.0;
  let nuHi = 1.0 / c + 1.0; // max(qs) == 0.0

  const evalShifted = (qAnchor, sOffset) => {
    const out = new Array(n);
    for (let i = 0; i < n; i++) {
      const arg = c * (qs[i] - qAnchor - sOffset);
      if (arg <= -1.0) out[i] = 0.0;
      else if (arg >= expm1Tmax) out[i] = tauMax;
      else out[i] = Math.min(tauMax, Math.exp(Math.log1p(arg) / am1));
    }
    return out;
  };

  let nu = 0.5 * (nuLo + nuHi);
  let probs = evalShifted(0.0, nu);
  let convergedEarly = false;
  for (let iter = 0; iter < 128; iter++) {
    const mid = 0.5 * (nuLo + nuHi);
    const cand = evalShifted(0.0, mid);
    const sMid = fsum(cand);
    if (sMid === 1.0 && cand.every((px) => px === 0.0 || px === tauMax)) {
      nu = mid;
      probs = cand;
      convergedEarly = true;
      break;
    }
    if (sMid > 1.0) nuLo = mid;
    else nuHi = mid;
  }
  if (!convergedEarly) {
    nu = 0.5 * (nuLo + nuHi);
    probs = evalShifted(0.0, nu);
  }

  let err = fsum(probs) - 1.0;
  if (Math.abs(err) > 1e-13) {
    const interior = [];
    for (let i = 0; i < n; i++) {
      if (probs[i] > 0.0 && probs[i] < tauMax) interior.push(i);
    }
    if (interior.length > 0) {
      const qAnchor = qs[interior[0]];
      let sOffset = nu - qAnchor;
      let intMin = Infinity;
      let intMax = -Infinity;
      for (let j = 0; j < interior.length; j++) {
        const v = qs[interior[j]];
        if (v < intMin) intMin = v;
        if (v > intMax) intMax = v;
      }
      if (intMax === intMin) {
        const fixedArr = [];
        const intSet = new Set(interior);
        for (let i = 0; i < n; i++) {
          if (!intSet.has(i)) fixedArr.push(probs[i]);
        }
        const sumFixed = fsum(fixedArr);
        const pInt = Math.max(0.0, Math.min(tauMax, (1.0 - sumFixed) / interior.length));
        for (let j = 0; j < interior.length; j++) probs[interior[j]] = pInt;
        if (pInt > 0.0) {
          sOffset = -Math.expm1(am1 * Math.log(pInt)) / c;
          nu = qAnchor + sOffset;
        }
      } else {
        for (let step = 0; step < 20; step++) {
          err = fsum(probs) - 1.0;
          if (Math.abs(err) <= 1e-15) break;
          let deriv = 0.0;
          for (let i = 0; i < n; i++) {
            const pv = probs[i];
            if (pv > 0.0 && pv < tauMax) {
              deriv -= (1.0 / (alpha * lam)) * Math.pow(pv, 2.0 - alpha);
            }
          }
          if (deriv === 0.0) break;
          const deltaStep = -err / deriv;
          let candProbs = evalShifted(qAnchor, sOffset + deltaStep);
          let candErr = fsum(candProbs) - 1.0;
          let damp = 1.0;
          while (Math.abs(candErr) > Math.abs(err) && damp > 1e-6) {
            damp *= 0.5;
            candProbs = evalShifted(qAnchor, sOffset + damp * deltaStep);
            candErr = fsum(candProbs) - 1.0;
          }
          sOffset += damp * deltaStep;
          probs = candProbs;
        }
        nu = qAnchor + sOffset;
      }
    }
  }

  err = fsum(probs) - 1.0;
  if (Math.abs(err) > 1e-13) {
    const interior = [];
    for (let i = 0; i < n; i++) {
      if (probs[i] > 0.0 && probs[i] < tauMax) interior.push(i);
    }
    if (interior.length > 0) {
      let rem = -err;
      let active = interior.slice();
      for (let loop = 0; loop < interior.length; loop++) {
        if (Math.abs(rem) <= 1e-15 || active.length === 0) break;
        let weights = active.map((idx) => Math.pow(probs[idx], 2.0 - alpha));
        let wSum = fsum(weights);
        if (!Number.isFinite(wSum) || wSum <= 0.0) {
          wSum = active.length;
          weights = active.map(() => 1.0);
        }
        const nextActive = [];
        for (let k = 0; k < active.length; k++) {
          const idx = active[k];
          const cand = probs[idx] + rem * (weights[k] / wSum);
          if (cand < 0.0) probs[idx] = 0.0;
          else if (cand > tauMax) probs[idx] = tauMax;
          else {
            probs[idx] = cand;
            nextActive.push(idx);
          }
        }
        rem = 1.0 - fsum(probs);
        active = nextActive;
      }
    } else {
      for (let loop = 0; loop < n; loop++) {
        err = fsum(probs) - 1.0;
        if (Math.abs(err) <= 1e-12) break;
        if (err < 0.0) {
          const freeCands = [];
          for (let i = 0; i < n; i++) if (probs[i] < tauMax) freeCands.push(i);
          if (freeCands.length === 0) break;
          let bestQ = -Infinity;
          for (let k = 0; k < freeCands.length; k++) {
            if (qs[freeCands[k]] > bestQ) bestQ = qs[freeCands[k]];
          }
          const tier = freeCands.filter((idx) => qs[idx] === bestQ);
          const tierSet = new Set(tier);
          const others = [];
          for (let i = 0; i < n; i++) if (!tierSet.has(i)) others.push(probs[i]);
          const sumOther = fsum(others);
          const pTier = Math.max(0.0, Math.min(tauMax, (1.0 - sumOther) / tier.length));
          for (let k = 0; k < tier.length; k++) probs[tier[k]] = pTier;
          if (pTier > 0.0 && pTier < tauMax) {
            nu = bestQ - Math.expm1(am1 * Math.log(pTier)) / c;
          }
        } else {
          const capCands = [];
          for (let i = 0; i < n; i++) if (probs[i] > 0.0) capCands.push(i);
          if (capCands.length === 0) break;
          let worstQ = Infinity;
          for (let k = 0; k < capCands.length; k++) {
            if (qs[capCands[k]] < worstQ) worstQ = qs[capCands[k]];
          }
          const tier = capCands.filter((idx) => qs[idx] === worstQ);
          const tierSet = new Set(tier);
          const others = [];
          for (let i = 0; i < n; i++) if (!tierSet.has(i)) others.push(probs[i]);
          const sumOther = fsum(others);
          const pTier = Math.max(0.0, Math.min(tauMax, (1.0 - sumOther) / tier.length));
          for (let k = 0; k < tier.length; k++) probs[tier[k]] = pTier;
          if (pTier > 0.0 && pTier < tauMax) {
            nu = worstQ - Math.expm1(am1 * Math.log(pTier)) / c;
          }
        }
      }
    }
  }

  const mu = qMax + nu - (alpha * lam) / am1;
  return finalize(probs, mu, nu, lam);
}

export function solveBandpassKKT(
  rawLogitsDesc,
  alpha = 2.0,
  lambdaVal = 0.80,
  tauMax = 0.25,
  tauMinRho = 0.08
) {
  if (
    rawLogitsDesc == null ||
    typeof rawLogitsDesc.length !== "number" ||
    rawLogitsDesc.length === 0
  ) {
    return {
      pStar: new Float64Array(0),
      pSoftmax: new Float64Array(0),
      muStar: 0,
      safeTauMax: 1,
      tauMin: 0.02,
      a0Support: 0,
      aTauMinStar: 0,
      aTauMinSoftmax: 0,
      aTauHighStar: 0,
      softmaxTailLeak: 0,
      kBandStar: 0,
      expectedEvidenceStar: 0
    };
  }

  const n = rawLogitsDesc.length;
  const logits = validateFiniteVector(rawLogitsDesc, "rawLogitsDesc");
  if (typeof alpha !== "number" || !Number.isFinite(alpha) || alpha <= 1.0) {
    throw new Error(`alpha must be finite and > 1.0, got ${String(alpha)}`);
  }
  if (typeof lambdaVal !== "number" || !Number.isFinite(lambdaVal) || lambdaVal < 0.0) {
    throw new Error(`lambdaVal must be finite and >= 0.0, got ${String(lambdaVal)}`);
  }
  if (typeof tauMax !== "number" || !Number.isFinite(tauMax)) {
    throw new Error(`tauMax must be finite, got ${String(tauMax)}`);
  }
  if (typeof tauMinRho !== "number" || !Number.isFinite(tauMinRho) || tauMinRho < 0.0) {
    throw new Error(`tauMinRho must be finite and >= 0.0, got ${String(tauMinRho)}`);
  }

  // Only clamp tauMax to [1/n, 1.0] when UI callers pass tauMax < 1/n on tiny vocabularies
  const safeTauMax = Math.min(1.0, Math.max(tauMax, 1.0 / n));
  const pSoftmaxArr = softmaxFromLogits(logits, 1.0);
  const policy = solveCappedTsallis(logits, alpha, lambdaVal, safeTauMax);

  const pStar = Float64Array.from(policy.probs);
  const pSoftmax = Float64Array.from(pSoftmaxArr);

  let pMaxStar = 0.0;
  for (let i = 0; i < n; i++) {
    if (pStar[i] > pMaxStar) pMaxStar = pStar[i];
  }

  const tauMin = Math.max(0.015, tauMinRho * pMaxStar);
  const a0Support = accessibleVolume(pStar, 0.0);
  const aTauMinStar = accessibleVolume(pStar, tauMin);
  const aTauMinSoftmax = accessibleVolume(pSoftmax, tauMin);
  const aTauHighStar = accessibleVolume(pStar, 0.50);
  const softmaxTailLeak = tailLeak(pSoftmax, tauMin);
  const kBandStar = bandpassTsallisEntropy(pStar, alpha, safeTauMax);

  return {
    pStar,
    pSoftmax,
    muStar: policy.mu,
    safeTauMax,
    tauMin,
    a0Support,
    aTauMinStar,
    aTauMinSoftmax,
    aTauHighStar,
    softmaxTailLeak,
    kBandStar,
    expectedEvidenceStar: policy.expected_q
  };
}

// ---------------------------------------------------------------------------
// Poetic Resonance R(w) & Accessible-Volume R_tau(w)
// ---------------------------------------------------------------------------

export function computeTokenResonance(
  surprisal,
  hMeter,
  deltaHSem,
  phiVoice,
  sStar = S_STAR_DEFAULT,
  lam = LAMBDA_METER_DEFAULT,
  gamma = GAMMA_VOICE_DEFAULT
) {
  if (typeof sStar === "object" && sStar !== null) {
    const opts = sStar;
    sStar = opts.sStar ?? opts.s_star ?? S_STAR_DEFAULT;
    lam = opts.lam ?? LAMBDA_METER_DEFAULT;
    gamma = opts.gamma ?? GAMMA_VOICE_DEFAULT;
  }
  const checks = [
    ["surprisal", surprisal],
    ["hMeter", hMeter],
    ["deltaHSem", deltaHSem],
    ["phiVoice", phiVoice],
    ["sStar", sStar],
    ["lam", lam],
    ["gamma", gamma]
  ];
  for (let i = 0; i < checks.length; i++) {
    const [name, val] = checks[i];
    if (typeof val !== "number" || !Number.isFinite(val)) {
      throw new Error(`${name} must be finite, got ${String(val)}`);
    }
  }
  if (sStar <= 0.0) throw new Error(`sStar must be > 0.0, got ${sStar}`);
  if (lam < 0.0 || gamma < 0.0) throw new Error("lam and gamma must be >= 0.0");
  if (surprisal < 0.0 || hMeter < 0.0 || deltaHSem < 0.0 || phiVoice < 0.0) {
    throw new Error("surprisal, hMeter, deltaHSem, and phiVoice must be >= 0.0");
  }

  const meterFactor = Math.exp(-lam * hMeter);
  const goldilocks = surprisal * Math.exp(1.0 - surprisal / sStar);
  const voiceFactor = 1.0 + gamma * phiVoice;
  return meterFactor * goldilocks * deltaHSem * voiceFactor;
}

export function resonance100(
  resonance,
  sStar = S_STAR_DEFAULT,
  gamma = GAMMA_VOICE_DEFAULT
) {
  if (typeof sStar === "object" && sStar !== null) {
    const opts = sStar;
    sStar = opts.sStar ?? opts.s_star ?? S_STAR_DEFAULT;
    gamma = opts.gamma ?? GAMMA_VOICE_DEFAULT;
  }
  if (
    typeof resonance !== "number" ||
    !Number.isFinite(resonance) ||
    typeof sStar !== "number" ||
    !Number.isFinite(sStar) ||
    typeof gamma !== "number" ||
    !Number.isFinite(gamma)
  ) {
    throw new Error("resonance, sStar, and gamma must be finite");
  }
  if (sStar <= 0.0 || gamma < 0.0) {
    throw new Error("sStar must be > 0 and gamma >= 0");
  }
  const denom = sStar * (1.0 + gamma);
  return Math.max(0.0, Math.min(100.0, (100.0 * resonance) / denom));
}

export function isChillPeak(
  resonance,
  hMeter,
  deltaHSem,
  surprisal,
  sStar = S_STAR_DEFAULT,
  resonanceThreshold = 5.0,
  maxHMeter = 0.45,
  minDeltaH = 0.55
) {
  if (typeof sStar === "object" && sStar !== null) {
    const opts = sStar;
    sStar = opts.sStar ?? opts.s_star ?? S_STAR_DEFAULT;
    resonanceThreshold = opts.resonanceThreshold ?? opts.resonance_threshold ?? 5.0;
    maxHMeter = opts.maxHMeter ?? opts.max_h_meter ?? 0.45;
    minDeltaH = opts.minDeltaH ?? opts.min_delta_h ?? 0.55;
  }
  return (
    0.45 * sStar <= surprisal &&
    surprisal <= 1.65 * sStar &&
    hMeter <= maxHMeter &&
    deltaHSem >= minDeltaH &&
    resonance >= resonanceThreshold
  );
}

export function n400Leap(probs, chosenIndexOrOpts = null, chosenProb = null) {
  let chosenIndex = null;
  if (chosenIndexOrOpts !== null && typeof chosenIndexOrOpts === "object") {
    chosenIndex = chosenIndexOrOpts.chosenIndex ?? chosenIndexOrOpts.chosen_index ?? null;
    chosenProb = chosenIndexOrOpts.chosenProb ?? chosenIndexOrOpts.chosen_prob ?? null;
  } else {
    chosenIndex = chosenIndexOrOpts;
  }
  if ((chosenIndex === null) === (chosenProb === null)) {
    throw new Error("Provide exactly one of chosenIndex or chosenProb");
  }
  const p = validateSimplex(probs, false);
  let chosenP;
  if (chosenIndex !== null) {
    if (!Number.isInteger(chosenIndex) || chosenIndex < 0 || chosenIndex >= p.length) {
      throw new Error(`chosenIndex ${chosenIndex} out of range [0, ${p.length})`);
    }
    chosenP = p[chosenIndex];
  } else {
    if (typeof chosenProb !== "number" || !Number.isFinite(chosenProb) || chosenProb < 0.0 || chosenProb > 1.0) {
      throw new Error(`chosenProb must be finite in [0, 1], got ${String(chosenProb)}`);
    }
    chosenP = chosenProb;
  }

  const leap = accessibleVolume(p, chosenP);
  let regime;
  if (leap === 0) regime = "cliche";
  else if (leap < 5) regime = "conventional_pivot";
  else if (leap <= 50) regime = "sweet_spot_poetic_turn";
  else regime = "high_divergence";

  return {
    leap,
    chosen_prob: chosenP,
    regime,
    recoverable: leap <= 50
  };
}

export function detectFastMapCrossover(
  pPrev,
  pCurr,
  tauLow = 0.02,
  tauHigh = 0.25
) {
  if (typeof tauLow === "object" && tauLow !== null) {
    const opts = tauLow;
    tauLow = opts.tauLow ?? opts.tau_low ?? 0.02;
    tauHigh = opts.tauHigh ?? opts.tau_high ?? 0.25;
  }
  if (
    typeof tauLow !== "number" ||
    typeof tauHigh !== "number" ||
    !Number.isFinite(tauLow) ||
    !Number.isFinite(tauHigh)
  ) {
    throw new Error("tauLow and tauHigh must be finite");
  }
  if (!(0.0 <= tauLow && tauLow < tauHigh && tauHigh <= 1.0)) {
    throw new Error(`Require 0 <= tauLow < tauHigh <= 1, got (${tauLow}, ${tauHigh})`);
  }
  const aLowPrev = accessibleVolume(pPrev, tauLow);
  const aLowCurr = accessibleVolume(pCurr, tauLow);
  const deltaALow = aLowPrev - aLowCurr;
  const aHighPrev = accessibleVolume(pPrev, tauHigh);
  const aHighCurr = accessibleVolume(pCurr, tauHigh);
  const crystallized = aHighPrev === 0 && aHighCurr >= 1;
  const crossover = deltaALow > 0 && crystallized;
  return {
    tau_low: tauLow,
    tau_high: tauHigh,
    a_low_prev: aLowPrev,
    a_low_curr: aLowCurr,
    delta_a_low: deltaALow,
    a_high_prev: aHighPrev,
    a_high_curr: aHighCurr,
    crystallized,
    crossover
  };
}

export function classifySemanticRegime(probs, tau = 0.02) {
  if (typeof tau !== "number" || !Number.isFinite(tau) || !(0.0 < tau && tau <= 1.0)) {
    throw new Error(`tau must be finite in (0, 1], got ${String(tau)}`);
  }
  const aTau = accessibleVolume(probs, tau);
  const markovCap = Math.ceil(1.0 / tau) - 1;
  if (aTau > markovCap) {
    throw new Error(`Markov envelope violated: A_tau=${aTau} > ${markovCap}`);
  }
  let regime;
  if (aTau === 0) regime = "word_salad";
  else if (aTau === 1) regime = "cliche";
  else if (aTau === 2) regime = "focused_duality";
  else if (aTau <= 15) regime = "polysemy";
  else regime = "diffuse_field";
  return {
    tau,
    a_tau: aTau,
    markov_cap: markovCap,
    regime
  };
}

function evalCurrLogitsSinglePass(logits, taus, chosenIndex) {
  const vec = validateFiniteVector(logits, "logits");
  const n = vec.length;
  if (!Number.isInteger(chosenIndex) || chosenIndex < 0 || chosenIndex >= n) {
    throw new Error(`chosenIndex ${chosenIndex} out of range [0, ${n})`);
  }
  let m = -Infinity;
  for (let i = 0; i < n; i++) if (vec[i] > m) m = vec[i];
  const z = new Array(n);
  let minZ = Infinity;
  const ex = new Array(n);
  let posExp = 0;
  for (let i = 0; i < n; i++) {
    const zv = vec[i] - m;
    z[i] = zv;
    if (zv < minZ) minZ = zv;
    const ev = Math.exp(zv);
    ex[i] = ev;
    if (ev > 0.0) posExp++;
  }
  const lnZ = Math.log(fsum(ex));
  const zChosen = z[chosenIndex];
  const surprisalBits = Math.max(0.0, (lnZ - zChosen) / Math.LN2);
  let leap = 0;
  for (let i = 0; i < n; i++) if (z[i] > zChosen) leap++;
  const zSorted = z.slice().sort((a, b) => a - b);
  const counts = taus.map((tau) => countFromSortedZ(zSorted, minZ, lnZ, posExp, tau));
  return [counts, surprisalBits, leap];
}

export function computeRTauStep(
  state,
  tau = 0.02,
  tauHigh = 0.25,
  sStar = S_STAR_DEFAULT,
  lam = LAMBDA_METER_DEFAULT,
  gamma = GAMMA_VOICE_DEFAULT
) {
  if (typeof tau === "object" && tau !== null) {
    const opts = tau;
    tau = opts.tau ?? 0.02;
    tauHigh = opts.tauHigh ?? opts.tau_high ?? 0.25;
    sStar = opts.sStar ?? opts.s_star ?? S_STAR_DEFAULT;
    lam = opts.lam ?? LAMBDA_METER_DEFAULT;
    gamma = opts.gamma ?? GAMMA_VOICE_DEFAULT;
  }
  if (!state || typeof state !== "object") {
    throw new Error("state must be an object");
  }
  if (
    typeof tau !== "number" ||
    typeof tauHigh !== "number" ||
    !Number.isFinite(tau) ||
    !Number.isFinite(tauHigh)
  ) {
    throw new Error("tau and tauHigh must be finite");
  }
  if (!(0.0 <= tau && tau < tauHigh && tauHigh <= 1.0)) {
    throw new Error(`Require 0 <= tau < tauHigh <= 1, got (${tau}, ${tauHigh})`);
  }
  if (typeof sStar !== "number" || !Number.isFinite(sStar) || sStar <= 0.0) {
    throw new Error(`sStar must be finite and > 0, got ${String(sStar)}`);
  }
  if (
    typeof lam !== "number" ||
    !Number.isFinite(lam) ||
    lam < 0.0 ||
    typeof gamma !== "number" ||
    !Number.isFinite(gamma) ||
    gamma < 0.0
  ) {
    throw new Error("lam and gamma must be finite and >= 0");
  }

  const word = state.word ?? "";
  const hMeter = state.h_meter ?? state.hMeter ?? 0.25;
  const phiVoice = state.phi_voice ?? state.phiVoice ?? 0.5;
  if (typeof hMeter !== "number" || !Number.isFinite(hMeter) || hMeter < 0.0) {
    throw new Error(`hMeter must be finite and >= 0, got ${String(hMeter)}`);
  }
  if (typeof phiVoice !== "number" || !Number.isFinite(phiVoice) || phiVoice < 0.0) {
    throw new Error(`phiVoice must be finite and >= 0, got ${String(phiVoice)}`);
  }

  const logitsPrev = state.logits_prev ?? state.logitsPrev ?? null;
  const logitsCurr = state.logits_curr ?? state.logitsCurr ?? null;
  const probsPrev = state.probs_prev ?? state.probsPrev ?? null;
  const probsCurr = state.probs_curr ?? state.probsCurr ?? null;
  const chosenIndex = state.chosen_index ?? state.chosenIndex ?? null;
  const chosenProb = state.chosen_prob ?? state.chosenProb ?? null;

  let aLowPrev, aLowCurr, aHighPrev, aHighCurr, surprisal, leap, mode;
  if (logitsPrev != null && logitsCurr != null) {
    if (chosenIndex == null) {
      throw new Error("chosenIndex is required in logit mode");
    }
    const countsPrev = aTauFromLogits(logitsPrev, [tau, tauHigh]);
    aLowPrev = countsPrev[0];
    aHighPrev = countsPrev[1];
    const [countsCurr, sBits, leapVal] = evalCurrLogitsSinglePass(
      logitsCurr,
      [tau, tauHigh],
      chosenIndex
    );
    aLowCurr = countsCurr[0];
    aHighCurr = countsCurr[1];
    surprisal = sBits;
    leap = leapVal;
    mode = "logit";
  } else if (probsPrev != null && probsCurr != null) {
    aLowPrev = accessibleVolume(probsPrev, tau);
    aLowCurr = accessibleVolume(probsCurr, tau);
    aHighPrev = accessibleVolume(probsPrev, tauHigh);
    aHighCurr = accessibleVolume(probsCurr, tauHigh);
    const leapInfo = n400Leap(probsCurr, chosenIndex, chosenProb);
    surprisal = -Math.log2(Math.max(leapInfo.chosen_prob, 1e-300));
    leap = leapInfo.leap;
    mode = "probability";
  } else {
    throw new Error(
      "WordStepState must provide either (logitsPrev, logitsCurr) or (probsPrev, probsCurr)"
    );
  }

  const deltaALow = aLowPrev - aLowCurr;
  const crystallizeBonus = aHighCurr >= 1 ? 1 : 0;
  const crossoverGain = Math.max(0, deltaALow + crystallizeBonus);
  const crystallized = aHighPrev === 0 && aHighCurr >= 1;
  const fastMapCrossover = deltaALow > 0 && crystallized;
  const goldilocks = surprisal * Math.exp(-surprisal / sStar);
  const rTauVal =
    Math.exp(-lam * hMeter) *
    goldilocks *
    crossoverGain *
    (1.0 + gamma * phiVoice);

  return {
    word,
    mode,
    surprisal,
    goldilocks_kernel: goldilocks,
    h_meter: hMeter,
    phi_voice: phiVoice,
    a_low_prev: aLowPrev,
    a_low_curr: aLowCurr,
    delta_a_low: deltaALow,
    a_high_prev: aHighPrev,
    a_high_curr: aHighCurr,
    crossover_gain: crossoverGain,
    crystallized,
    fast_map_crossover: fastMapCrossover,
    n400_leap: leap,
    r_tau: rTauVal
  };
}

export function computeRTauSequence(
  steps,
  tau = 0.02,
  tauHigh = 0.25,
  sStar = S_STAR_DEFAULT,
  lam = LAMBDA_METER_DEFAULT,
  gamma = GAMMA_VOICE_DEFAULT
) {
  if (typeof tau === "object" && tau !== null) {
    const opts = tau;
    tau = opts.tau ?? 0.02;
    tauHigh = opts.tauHigh ?? opts.tau_high ?? 0.25;
    sStar = opts.sStar ?? opts.s_star ?? S_STAR_DEFAULT;
    lam = opts.lam ?? LAMBDA_METER_DEFAULT;
    gamma = opts.gamma ?? GAMMA_VOICE_DEFAULT;
  }
  if (!Array.isArray(steps)) {
    throw new Error("steps must be an array");
  }
  const stepReports = steps.map((st) =>
    computeRTauStep(st, tau, tauHigh, sStar, lam, gamma)
  );
  const rTauTotal = fsum(stepReports.map((item) => item.r_tau));
  const fastMapCrossovers = [];
  for (let i = 0; i < stepReports.length; i++) {
    if (stepReports[i].fast_map_crossover) fastMapCrossovers.push(i);
  }
  return {
    tau,
    tau_high: tauHigh,
    s_star: sStar,
    lam,
    gamma,
    step_count: stepReports.length,
    r_tau_total: rTauTotal,
    fast_map_crossovers: fastMapCrossovers,
    steps: stepReports
  };
}
