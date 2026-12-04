/**
 * Zoe Swellmark Poetic Resonance Studio -- Zero-CDN Static Module
 * Accessible Volume A_tau(p), Exact Capped-Tsallis KKT Variational Policy p*(x),
 * Poetic Resonance R(w) & R_tau(w), and Clean-Room Lexical Field Synthesis.
 *
 * Dual-export UMD/IIFE for identical execution over local file, HTTP, and Node.
 * Constitutional invariants: advisory_only=true, clinical_action_authorized=false,
 * cure_claim=false, wet_lab_validation_required=true, sentience_claimed=false,
 * zoe_clone_claimed=false, l5_agi_qualified=false.
 */
(function (root, factory) {
  "use strict";
  var api = factory();
  if (typeof module === "object" && module.exports) {
    module.exports = api;
  }
  root.ZoeBandpassKKT = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var S_STAR_DEFAULT = 6.8;
  var LAMBDA_METER_DEFAULT = 1.0;
  var GAMMA_VOICE_DEFAULT = 0.45;

  var CONSTITUTIONAL_INVARIANTS = Object.freeze({
    advisory_only: true,
    clinical_action_authorized: false,
    cure_claim: false,
    wet_lab_validation_required: true,
    sentience_claimed: false,
    zoe_clone_claimed: false,
    l5_agi_qualified: false,
    flight_control_authorized: false,
    external_actions: 0,
    tokens_used: 0,
    cloud_cost_usd: 0.0
  });

  var FUNCTION_WORDS = new Set([
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
    "have", "he", "her", "his", "in", "into", "is", "it", "its", "of", "on",
    "or", "our", "she", "that", "the", "their", "there", "these", "they",
    "this", "to", "was", "we", "were", "with", "you", "your"
  ]);

  var CLICHE_WORDS = new Set([
    "best", "better", "good", "great", "amazing", "awesome", "nice", "very",
    "really", "just", "thing", "things", "stuff", "solution", "solutions",
    "product", "service", "quality", "value", "fast", "easy", "simple"
  ]);

  var SONORANTS = new Set(["l", "m", "n", "r", "w", "y"]);
  var FRICATIVES = new Set(["f", "v", "s", "z", "h"]);
  var VOWELS = new Set(["a", "e", "i", "o", "u", "y"]);

  function fsum(values) {
    var partials = [];
    for (var idx = 0; idx < values.length; idx++) {
      var x = values[idx];
      if (!Number.isFinite(x)) {
        return x;
      }
      var i = 0;
      for (var k = 0; k < partials.length; k++) {
        var y = partials[k];
        if (Math.abs(x) < Math.abs(y)) {
          var tmp = x;
          x = y;
          y = tmp;
        }
        var hi = x + y;
        var lo = y - (hi - x);
        if (lo !== 0.0) {
          partials[i++] = lo;
        }
        x = hi;
      }
      partials.length = i;
      if (x !== 0.0) {
        partials.push(x);
      }
    }
    var n = partials.length;
    if (n === 0) return 0.0;
    var sum = 0.0;
    for (var j = n - 1; j >= 0; j--) {
      var prev = sum;
      var next = partials[j];
      sum = prev + next;
    }
    return sum;
  }

  function isNumericScalar(v) {
    return typeof v === "number" && Number.isFinite(v);
  }

  function validateFiniteVector(values, name) {
    if (name === undefined) name = "values";
    if (values === null || values === undefined || typeof values === "string" || typeof values.length !== "number") {
      throw new Error(name + " must be a non-empty sequence of finite numbers");
    }
    var n = values.length;
    if (n === 0) {
      throw new Error(name + " must be non-empty");
    }
    var vec = new Array(n);
    for (var i = 0; i < n; i++) {
      var v = values[i];
      if (typeof v === "boolean" || typeof v !== "number" || !Number.isFinite(v)) {
        throw new Error(name + "[" + i + "] must be finite number");
      }
      vec[i] = v;
    }
    return vec;
  }

  function normalizeProbs(values) {
    var vec = validateFiniteVector(values, "values");
    for (var i = 0; i < vec.length; i++) {
      if (vec[i] < 0.0) {
        throw new Error("values[" + i + "] must be non-negative");
      }
    }
    var total = fsum(vec);
    if (!Number.isFinite(total) || total <= 0.0) {
      throw new Error("Total weight must be strictly positive");
    }
    var out = new Array(vec.length);
    for (var j = 0; j < vec.length; j++) {
      out[j] = vec[j] / total;
    }
    return out;
  }

  function validateSimplex(probs, normalize) {
    if (normalize) {
      return normalizeProbs(probs);
    }
    var vec = validateFiniteVector(probs, "probs");
    for (var i = 0; i < vec.length; i++) {
      if (vec[i] < 0.0) {
        throw new Error("probs[" + i + "] must be non-negative");
      }
    }
    var total = fsum(vec);
    if (Math.abs(total - 1.0) > 1e-9) {
      throw new Error("probs must sum to 1.0 within 1e-9, got " + total);
    }
    return vec;
  }

  function softmaxFromLogits(logits, temperature) {
    if (temperature === undefined) temperature = 1.0;
    var vec = validateFiniteVector(logits, "logits");
    if (!isNumericScalar(temperature) || temperature <= 0.0) {
      throw new Error("temperature must be finite and > 0");
    }
    var m = vec[0];
    for (var i = 1; i < vec.length; i++) {
      if (vec[i] > m) m = vec[i];
    }
    var ex = new Array(vec.length);
    for (var j = 0; j < vec.length; j++) {
      ex[j] = Math.exp((vec[j] - m) / temperature);
    }
    var total = fsum(ex);
    var out = new Array(vec.length);
    for (var k = 0; k < vec.length; k++) {
      out[k] = ex[k] / total;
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

  function accessibleVolume(probs, tau, opts) {
    if (!isNumericScalar(tau) || tau < 0.0) {
      throw new Error("tau must be finite and >= 0.0");
    }
    var p = validateSimplex(probs, parseNormalizeFlag(opts));
    var count = 0;
    for (var i = 0; i < p.length; i++) {
      if (p[i] > tau) count++;
    }
    return count;
  }

  function enclosedStaircaseArea(probs) {
    var vec = validateFiniteVector(probs, "probs");
    var pos = [];
    for (var i = 0; i < vec.length; i++) {
      if (vec[i] < 0.0) throw new Error("probs must be non-negative");
      if (vec[i] > 0.0) pos.push(vec[i]);
    }
    return fsum(pos);
  }

  function bisectRight(sortedArr, x) {
    var lo = 0;
    var hi = sortedArr.length;
    while (lo < hi) {
      var mid = (lo + hi) >>> 1;
      if (x < sortedArr[mid]) hi = mid;
      else lo = mid + 1;
    }
    return lo;
  }

  function countFromSortedZ(zSorted, minZ, lnZ, posExp, tau) {
    var n = zSorted.length;
    if (tau === 0.0) return posExp;
    if (tau >= 1.0) return 0;
    if (minZ === 0.0) {
      return tau >= (1.0 / n) ? 0 : n;
    }
    var lnTau = Math.log(tau);
    var thresh = lnZ + lnTau;
    var count = n - bisectRight(zSorted, thresh);
    var markovCap = Math.ceil(1.0 / tau) - 1;
    return Math.min(markovCap, count);
  }

  function aTauFromLogits(logits, taus) {
    var vec = validateFiniteVector(logits, "logits");
    var n = vec.length;
    var m = vec[0];
    for (var i = 1; i < n; i++) {
      if (vec[i] > m) m = vec[i];
    }
    var z = new Array(n);
    var minZ = 0.0;
    var ex = new Array(n);
    var posExp = 0;
    for (var j = 0; j < n; j++) {
      var zx = vec[j] - m;
      z[j] = zx;
      if (j === 0 || zx < minZ) minZ = zx;
      var e = Math.exp(zx);
      ex[j] = e;
      if (e > 0.0) posExp++;
    }
    var lnZ = Math.log(fsum(ex));

    if (typeof taus === "number") {
      if (!Number.isFinite(taus) || taus < 0.0) {
        throw new Error("tau must be finite and >= 0.0");
      }
      if (taus === 0.0) return posExp;
      if (taus >= 1.0) return 0;
      if (minZ === 0.0) return taus >= (1.0 / n) ? 0 : n;
      var thresh = lnZ + Math.log(taus);
      var count = 0;
      for (var k = 0; k < n; k++) {
        if (z[k] > thresh) count++;
      }
      var markovCap = Math.ceil(1.0 / taus) - 1;
      return Math.min(markovCap, count);
    }

    if (taus === null || taus === undefined || typeof taus === "string" || typeof taus.length !== "number") {
      throw new Error("taus must be a number or sequence of numbers");
    }
    var tauList = new Array(taus.length);
    for (var t = 0; t < taus.length; t++) {
      var tv = taus[t];
      if (typeof tv !== "number" || !Number.isFinite(tv) || tv < 0.0) {
        throw new Error("taus[" + t + "] must be finite and >= 0.0");
      }
      tauList[t] = tv;
    }
    var zSorted = z.slice().sort(function (a, b) { return a - b; });
    var out = new Array(tauList.length);
    for (var u = 0; u < tauList.length; u++) {
      out[u] = countFromSortedZ(zSorted, minZ, lnZ, posExp, tauList[u]);
    }
    return out;
  }

  function layerCakeFunctional(probs, phi, normalize) {
    var phi0 = Number(phi(0.0));
    if (!Number.isFinite(phi0) || Math.abs(phi0) > 1e-15) {
      throw new Error("phi(0) must be 0 within 1e-15");
    }
    var p = validateSimplex(probs, Boolean(normalize));
    var tSorted = p.slice().sort(function (a, b) { return a - b; });
    var n = tSorted.length;
    var terms = [];
    var prevT = 0.0;
    var prevPhi = phi0;
    for (var i = 0; i < n; i++) {
      var currT = tSorted[i];
      if (currT > prevT) {
        var currPhi = Number(phi(currT));
        terms.push((n - i) * (currPhi - prevPhi));
        prevT = currT;
        prevPhi = currPhi;
      }
    }
    return fsum(terms);
  }

  function kBand(probs, tauMin, tauMax, opts) {
    if (!isNumericScalar(tauMin) || !isNumericScalar(tauMax) || !(0.0 < tauMin && tauMin < tauMax && tauMax <= 1.0)) {
      throw new Error("Require 0 < tau_min < tau_max <= 1.0");
    }
    var normalize = parseNormalizeFlag(opts);
    return layerCakeFunctional(probs, function (u) {
      var capped = u < tauMax ? u : tauMax;
      var diff = capped - tauMin;
      return diff > 0.0 ? diff : 0.0;
    }, normalize);
  }

  function bandpassTsallisEntropy(probs, alpha, tauMax, opts) {
    if (alpha === undefined) alpha = 1.75;
    if (tauMax === undefined) tauMax = 0.25;
    if (!isNumericScalar(alpha) || alpha <= 1.0) {
      throw new Error("alpha must be finite and > 1.0");
    }
    if (!isNumericScalar(tauMax) || !(0.0 < tauMax && tauMax <= 1.0)) {
      throw new Error("tau_max must be finite in (0, 1]");
    }
    var am1 = alpha - 1.0;
    var normalize = parseNormalizeFlag(opts);
    return layerCakeFunctional(probs, function (u) {
      var cu = u < tauMax ? u : tauMax;
      if (cu <= 0.0) return 0.0;
      return -cu * Math.expm1(am1 * Math.log(cu)) / am1;
    }, normalize);
  }

  function tailLeak(probs, tauMin, opts) {
    if (!isNumericScalar(tauMin) || tauMin < 0.0) {
      throw new Error("tau_min must be finite and >= 0.0");
    }
    var normalize = parseNormalizeFlag(opts);
    var p = validateSimplex(probs, normalize);
    var leaked = [];
    for (var i = 0; i < p.length; i++) {
      if (p[i] > 0.0 && p[i] < tauMin) leaked.push(p[i]);
    }
    return fsum(leaked);
  }

  function waterFill(Q, tauMax) {
    var n = Q.length;
    var probs = new Array(n);
    for (var z = 0; z < n; z++) probs[z] = 0.0;

    var idxSorted = new Array(n);
    for (var i = 0; i < n; i++) idxSorted[i] = i;
    idxSorted.sort(function (a, b) {
      if (Q[b] !== Q[a]) return Q[b] - Q[a];
      return a - b;
    });

    var groups = [];
    for (var k = 0; k < n; k++) {
      var idx = idxSorted[k];
      var val = Q[idx];
      if (groups.length === 0 || val < groups[groups.length - 1].val) {
        groups.push({ val: val, idxs: [idx] });
      } else {
        groups[groups.length - 1].idxs.push(idx);
      }
    }

    var remaining = 1.0;
    var waterLevel = Q[idxSorted[n - 1]];
    for (var g = 0; g < groups.length; g++) {
      if (remaining <= 0.0) break;
      var grp = groups[g];
      var idxs = grp.idxs;
      var cap = idxs.length * tauMax;
      var alloc;
      if (remaining >= cap - 1e-15) {
        alloc = Math.min(tauMax, remaining / idxs.length);
        for (var a = 0; a < idxs.length; a++) probs[idxs[a]] = alloc;
        remaining -= alloc * idxs.length;
        waterLevel = grp.val;
      } else {
        alloc = remaining / idxs.length;
        for (var b = 0; b < idxs.length; b++) probs[idxs[b]] = alloc;
        remaining = 0.0;
        waterLevel = grp.val;
        break;
      }
    }
    if (remaining > 0.0) {
      for (var g2 = 0; g2 < groups.length && remaining > 0.0; g2++) {
        var idxs2 = groups[g2].idxs;
        for (var c = 0; c < idxs2.length && remaining > 0.0; c++) {
          var id = idxs2[c];
          var headroom = tauMax - probs[id];
          if (headroom > 0.0) {
            var add = Math.min(headroom, remaining);
            probs[id] += add;
            remaining -= add;
          }
        }
      }
    }
    return { probs: probs, waterLevel: waterLevel };
  }

  function computeKktResidualShifted(qs, probs, nu, alpha, lam, tauMax) {
    var am1 = alpha - 1.0;
    var maxRes = 0.0;
    if (lam <= 0.0) {
      for (var i = 0; i < qs.length; i++) {
        var gx = qs[i] - nu;
        var pVal = probs[i];
        var res;
        if (pVal <= 0.0) {
          res = Math.max(0.0, gx);
        } else if (pVal >= tauMax - 1e-15 && tauMax < 1.0 + 1e-15) {
          res = Math.max(0.0, -gx);
        } else {
          res = Math.abs(gx);
        }
        if (res > maxRes) maxRes = res;
      }
      return maxRes;
    }

    var c = am1 / (alpha * lam);
    for (var j = 0; j < qs.length; j++) {
      var qS = qs[j];
      var pV = probs[j];
      var r;
      if (pV <= 0.0) {
        var arg = c * (qS - nu);
        if (arg > -1.0) {
          var gxPos = qS - (alpha * lam / am1) * arg - nu;
          r = Math.abs(gxPos);
        } else {
          var gxNeg = qS - nu + (alpha * lam) / am1;
          r = Math.max(0.0, gxNeg);
        }
      } else if (pV >= tauMax - 1e-15 && tauMax < 1.0 + 1e-15) {
        var scaleT = (alpha * lam) * (Math.expm1(am1 * Math.log(tauMax)) / am1);
        var gxCap = qS - scaleT - nu;
        r = Math.max(0.0, -gxCap);
      } else {
        var scaleP = (alpha * lam) * (Math.expm1(am1 * Math.log(pV)) / am1);
        var gxInt = qS - scaleP - nu;
        r = Math.abs(gxInt);
      }
      if (r > maxRes) maxRes = r;
    }
    return maxRes;
  }

  function solveCappedTsallis(Q, alpha, lam, tauMax) {
    if (alpha === undefined) alpha = 1.75;
    if (lam === undefined) lam = 0.35;
    if (tauMax === undefined) tauMax = 0.25;

    var qVec = validateFiniteVector(Q, "Q");
    var n = qVec.length;
    if (!isNumericScalar(alpha) || alpha <= 1.0) {
      throw new Error("alpha must be finite and > 1.0");
    }
    if (!isNumericScalar(lam) || lam < 0.0) {
      throw new Error("lam must be finite and >= 0.0");
    }
    if (!isNumericScalar(tauMax) || tauMax > 1.0 || tauMax * n < 1.0 - 1e-12) {
      throw new Error("tau_max must satisfy 1/|X| <= tau_max <= 1.0");
    }

    var qMax = qVec[0];
    for (var i = 1; i < n; i++) {
      if (qVec[i] > qMax) qMax = qVec[i];
    }
    var qs = new Array(n);
    for (var j = 0; j < n; j++) qs[j] = qVec[j] - qMax;

    var am1 = alpha - 1.0;

    function finishPolicy(probs, nu, mu) {
      var qTerms = new Array(n);
      var supportSize = 0;
      var cappedCount = 0;
      for (var k = 0; k < n; k++) {
        qTerms[k] = probs[k] * qVec[k];
        if (probs[k] > 0.0) supportSize++;
        if (probs[k] >= tauMax - 1e-12) cappedCount++;
      }
      var expQ = fsum(qTerms);
      var ent = bandpassTsallisEntropy(probs, alpha, tauMax);
      var obj = expQ + lam * ent;
      var kkt = computeKktResidualShifted(qs, probs, nu, alpha, lam, tauMax);
      var sumErr = Math.abs(fsum(probs) - 1.0);
      return {
        probs: probs,
        mu: mu,
        nu: nu,
        expected_q: expQ,
        objective_value: obj,
        kkt_max_residual: kkt,
        sum_error: sumErr,
        support_size: supportSize,
        cliche_capped_count: cappedCount
      };
    }

    if (tauMax * n <= 1.0 + 1e-12) {
      var uProbs = new Array(n);
      var uVal = 1.0 / n;
      var minQs = qs[0];
      for (var u = 0; u < n; u++) {
        uProbs[u] = uVal;
        if (qs[u] < minQs) minQs = qs[u];
      }
      var nuU = minQs;
      var muU = qMax + nuU - (lam > 0.0 ? alpha * lam / am1 : 0.0);
      return finishPolicy(uProbs, nuU, muU);
    }

    if (lam === 0.0) {
      var wf = waterFill(qVec, tauMax);
      return finishPolicy(wf.probs, wf.waterLevel - qMax, wf.waterLevel);
    }

    var c = am1 / (alpha * lam);
    var expm1Tmax = Math.expm1(am1 * Math.log(tauMax));
    var minQs2 = qs[0];
    var maxQs2 = qs[0];
    for (var m = 1; m < n; m++) {
      if (qs[m] < minQs2) minQs2 = qs[m];
      if (qs[m] > maxQs2) maxQs2 = qs[m];
    }
    var nuLo = minQs2 - expm1Tmax / c - 1.0;
    var nuHi = maxQs2 + 1.0 / c + 1.0;

    function evalShifted(qAnchor, sOffset) {
      var out = new Array(n);
      for (var idx = 0; idx < n; idx++) {
        var arg = c * ((qs[idx] - qAnchor) - sOffset);
        if (arg <= -1.0) {
          out[idx] = 0.0;
        } else if (arg >= expm1Tmax) {
          out[idx] = tauMax;
        } else {
          var v = Math.exp(Math.log1p(arg) / am1);
          out[idx] = v < tauMax ? v : tauMax;
        }
      }
      return out;
    }

    var nu = 0.5 * (nuLo + nuHi);
    var probs = null;
    var convergedExact = false;
    for (var iter = 0; iter < 128; iter++) {
      var mid = 0.5 * (nuLo + nuHi);
      var cand = evalShifted(0.0, mid);
      var sMid = fsum(cand);
      if (sMid === 1.0) {
        var allBoundary = true;
        for (var b = 0; b < n; b++) {
          if (cand[b] !== 0.0 && cand[b] !== tauMax) {
            allBoundary = false;
            break;
          }
        }
        if (allBoundary) {
          nu = mid;
          probs = cand;
          convergedExact = true;
          break;
        }
      }
      if (sMid > 1.0) nuLo = mid;
      else nuHi = mid;
    }
    if (!convergedExact) {
      nu = 0.5 * (nuLo + nuHi);
      probs = evalShifted(0.0, nu);
    }

    var err = fsum(probs) - 1.0;
    if (Math.abs(err) > 1e-13) {
      var interior = [];
      for (var ix = 0; ix < n; ix++) {
        if (probs[ix] > 0.0 && probs[ix] < tauMax) interior.push(ix);
      }
      if (interior.length > 0) {
        var qAnchor = qs[interior[0]];
        var sOffset = nu - qAnchor;
        var minIntQ = qs[interior[0]];
        var maxIntQ = qs[interior[0]];
        for (var iq = 1; iq < interior.length; iq++) {
          var qv = qs[interior[iq]];
          if (qv < minIntQ) minIntQ = qv;
          if (qv > maxIntQ) maxIntQ = qv;
        }
        if (maxIntQ === minIntQ) {
          var fixedTerms = [];
          var intSet = new Set(interior);
          for (var fx = 0; fx < n; fx++) {
            if (!intSet.has(fx)) fixedTerms.push(probs[fx]);
          }
          var sumFixed = fsum(fixedTerms);
          var pInt = Math.max(0.0, Math.min(tauMax, (1.0 - sumFixed) / interior.length));
          for (var ii = 0; ii < interior.length; ii++) probs[interior[ii]] = pInt;
          if (pInt > 0.0) {
            sOffset = -Math.expm1(am1 * Math.log(pInt)) / c;
            nu = qAnchor + sOffset;
          }
        } else {
          for (var nit = 0; nit < 20; nit++) {
            err = fsum(probs) - 1.0;
            if (Math.abs(err) <= 1e-15) break;
            var deriv = 0.0;
            for (var dv = 0; dv < n; dv++) {
              if (probs[dv] > 0.0 && probs[dv] < tauMax) {
                deriv -= (1.0 / (alpha * lam)) * Math.pow(probs[dv], 2.0 - alpha);
              }
            }
            if (deriv === 0.0) break;
            var step = -err / deriv;
            var candProbs = evalShifted(qAnchor, sOffset + step);
            var candErr = fsum(candProbs) - 1.0;
            var damp = 1.0;
            while (Math.abs(candErr) > Math.abs(err) && damp > 1e-6) {
              damp *= 0.5;
              candProbs = evalShifted(qAnchor, sOffset + damp * step);
              candErr = fsum(candProbs) - 1.0;
            }
            sOffset += damp * step;
            probs = candProbs;
          }
          nu = qAnchor + sOffset;
        }
      }
    }

    err = fsum(probs) - 1.0;
    if (Math.abs(err) > 1e-13) {
      var int2 = [];
      for (var ix2 = 0; ix2 < n; ix2++) {
        if (probs[ix2] > 0.0 && probs[ix2] < tauMax) int2.push(ix2);
      }
      if (int2.length > 0) {
        var rem = -err;
        var active = int2.slice();
        for (var pass = 0; pass < int2.length; pass++) {
          if (Math.abs(rem) <= 1e-15 || active.length === 0) break;
          var weights = new Array(active.length);
          for (var wi = 0; wi < active.length; wi++) {
            weights[wi] = Math.pow(probs[active[wi]], 2.0 - alpha);
          }
          var wSum = fsum(weights);
          if (!Number.isFinite(wSum) || wSum <= 0.0) {
            wSum = active.length;
            for (var wf2 = 0; wf2 < active.length; wf2++) weights[wf2] = 1.0;
          }
          var nextActive = [];
          for (var ai = 0; ai < active.length; ai++) {
            var aIdx = active[ai];
            var deltaI = rem * (weights[ai] / wSum);
            var candVal = probs[aIdx] + deltaI;
            if (candVal < 0.0) probs[aIdx] = 0.0;
            else if (candVal > tauMax) probs[aIdx] = tauMax;
            else {
              probs[aIdx] = candVal;
              nextActive.push(aIdx);
            }
          }
          rem = 1.0 - fsum(probs);
          active = nextActive;
        }
      } else {
        for (var tierStep = 0; tierStep < n; tierStep++) {
          err = fsum(probs) - 1.0;
          if (Math.abs(err) <= 1e-12) break;
          if (err < 0.0) {
            var freeCands = [];
            for (var fc = 0; fc < n; fc++) {
              if (probs[fc] < tauMax) freeCands.push(fc);
            }
            if (freeCands.length === 0) break;
            var bestQ = qs[freeCands[0]];
            for (var bq = 1; bq < freeCands.length; bq++) {
              if (qs[freeCands[bq]] > bestQ) bestQ = qs[freeCands[bq]];
            }
            var tierFree = [];
            var tierFreeSet = new Set();
            for (var tf = 0; tf < freeCands.length; tf++) {
              if (qs[freeCands[tf]] === bestQ) {
                tierFree.push(freeCands[tf]);
                tierFreeSet.add(freeCands[tf]);
              }
            }
            var otherFree = [];
            for (var ofi = 0; ofi < n; ofi++) {
              if (!tierFreeSet.has(ofi)) otherFree.push(probs[ofi]);
            }
            var pTierF = Math.max(0.0, Math.min(tauMax, (1.0 - fsum(otherFree)) / tierFree.length));
            for (var ptf = 0; ptf < tierFree.length; ptf++) probs[tierFree[ptf]] = pTierF;
            if (pTierF > 0.0 && pTierF < tauMax) {
              nu = bestQ - Math.expm1(am1 * Math.log(pTierF)) / c;
            }
          } else {
            var capCands = [];
            for (var cc = 0; cc < n; cc++) {
              if (probs[cc] > 0.0) capCands.push(cc);
            }
            if (capCands.length === 0) break;
            var worstQ = qs[capCands[0]];
            for (var wq = 1; wq < capCands.length; wq++) {
              if (qs[capCands[wq]] < worstQ) worstQ = qs[capCands[wq]];
            }
            var tierCap = [];
            var tierCapSet = new Set();
            for (var tc = 0; tc < capCands.length; tc++) {
              if (qs[capCands[tc]] === worstQ) {
                tierCap.push(capCands[tc]);
                tierCapSet.add(capCands[tc]);
              }
            }
            var otherCap = [];
            for (var oci = 0; oci < n; oci++) {
              if (!tierCapSet.has(oci)) otherCap.push(probs[oci]);
            }
            var pTierC = Math.max(0.0, Math.min(tauMax, (1.0 - fsum(otherCap)) / tierCap.length));
            for (var ptc = 0; ptc < tierCap.length; ptc++) probs[tierCap[ptc]] = pTierC;
            if (pTierC > 0.0 && pTierC < tauMax) {
              nu = worstQ - Math.expm1(am1 * Math.log(pTierC)) / c;
            }
          }
        }
      }
    }

    var mu = qMax + nu - alpha * lam / am1;
    return finishPolicy(probs, nu, mu);
  }

  function solveBandpassKKT(rawLogitsDesc, alpha, lambdaVal, tauMax, tauMinRho) {
    if (alpha === undefined) alpha = 2.0;
    if (lambdaVal === undefined) lambdaVal = 0.80;
    if (tauMax === undefined) tauMax = 0.25;
    if (tauMinRho === undefined) tauMinRho = 0.08;

    if (!rawLogitsDesc || rawLogitsDesc.length === 0) {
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
        kBandExact: 0,
        expectedEvidenceStar: 0
      };
    }

    var qVec = validateFiniteVector(rawLogitsDesc, "rawLogitsDesc");
    var n = qVec.length;
    var a = isNumericScalar(alpha) && alpha > 1.0 ? alpha : 1.000001;
    var lam = isNumericScalar(lambdaVal) && lambdaVal >= 0.0 ? lambdaVal : 0.0;
    var safeTauMax = isNumericScalar(tauMax)
      ? Math.min(1.0, Math.max(tauMax, 1.0 / n))
      : Math.min(1.0, Math.max(0.25, 1.0 / n));
    var rho = isNumericScalar(tauMinRho) && tauMinRho >= 0.0 ? tauMinRho : 0.08;

    var policy = solveCappedTsallis(qVec, a, lam, safeTauMax);
    var pSoftmaxArr = softmaxFromLogits(qVec, 1.0);
    var pStar = Float64Array.from(policy.probs);
    var pSoftmax = Float64Array.from(pSoftmaxArr);

    var pMaxStar = 0.0;
    for (var i = 0; i < n; i++) {
      if (pStar[i] > pMaxStar) pMaxStar = pStar[i];
    }
    var tauMin = Math.max(0.015, rho * pMaxStar);
    var a0Support = policy.support_size;
    var aTauMinStar = accessibleVolume(policy.probs, tauMin);
    var aTauMinSoftmax = accessibleVolume(pSoftmaxArr, tauMin);
    var aTauHighStar = accessibleVolume(policy.probs, 0.50);
    var softmaxTailLeak = tailLeak(pSoftmaxArr, tauMin);
    var kBandStar = bandpassTsallisEntropy(policy.probs, a, safeTauMax);
    var kBandExact = tauMin < safeTauMax ? kBand(policy.probs, tauMin, safeTauMax) : 0.0;

    return {
      pStar: pStar,
      pSoftmax: pSoftmax,
      muStar: policy.mu,
      safeTauMax: safeTauMax,
      tauMin: tauMin,
      a0Support: a0Support,
      aTauMinStar: aTauMinStar,
      aTauMinSoftmax: aTauMinSoftmax,
      aTauHighStar: aTauHighStar,
      softmaxTailLeak: softmaxTailLeak,
      kBandStar: kBandStar,
      kBandExact: kBandExact,
      expectedEvidenceStar: policy.expected_q
    };
  }

  function computeTokenResonance(surprisal, hMeter, deltaHSem, phiVoice, opts) {
    var sStar = S_STAR_DEFAULT;
    var lam = LAMBDA_METER_DEFAULT;
    var gamma = GAMMA_VOICE_DEFAULT;
    if (opts && typeof opts === "object") {
      if (opts.sStar !== undefined) sStar = opts.sStar;
      else if (opts.s_star !== undefined) sStar = opts.s_star;
      if (opts.lam !== undefined) lam = opts.lam;
      if (opts.gamma !== undefined) gamma = opts.gamma;
    } else {
      if (arguments.length >= 5 && arguments[4] !== undefined) sStar = arguments[4];
      if (arguments.length >= 6 && arguments[5] !== undefined) lam = arguments[5];
      if (arguments.length >= 7 && arguments[6] !== undefined) gamma = arguments[6];
    }

    var checks = [surprisal, hMeter, deltaHSem, phiVoice, sStar, lam, gamma];
    for (var i = 0; i < checks.length; i++) {
      if (!isNumericScalar(checks[i])) {
        throw new Error("All resonance arguments must be finite numbers");
      }
    }
    if (sStar <= 0.0) throw new Error("s_star must be > 0.0");
    if (lam < 0.0 || gamma < 0.0) throw new Error("lam and gamma must be >= 0.0");
    if (surprisal < 0.0 || hMeter < 0.0 || deltaHSem < 0.0 || phiVoice < 0.0) {
      throw new Error("surprisal, h_meter, delta_h_sem, phi_voice must be >= 0.0");
    }

    var meterFactor = Math.exp(-lam * hMeter);
    var goldilocks = surprisal * Math.exp(1.0 - surprisal / sStar);
    var voiceFactor = 1.0 + gamma * phiVoice;
    return meterFactor * goldilocks * deltaHSem * voiceFactor;
  }

  function resonance100(resonance, opts) {
    var sStar = S_STAR_DEFAULT;
    var gamma = GAMMA_VOICE_DEFAULT;
    if (opts && typeof opts === "object") {
      if (opts.sStar !== undefined) sStar = opts.sStar;
      else if (opts.s_star !== undefined) sStar = opts.s_star;
      if (opts.gamma !== undefined) gamma = opts.gamma;
    } else {
      if (arguments.length >= 2 && arguments[1] !== undefined) sStar = arguments[1];
      if (arguments.length >= 3 && arguments[2] !== undefined) gamma = arguments[2];
    }
    if (!isNumericScalar(resonance) || !isNumericScalar(sStar) || !isNumericScalar(gamma)) {
      throw new Error("resonance, s_star, gamma must be finite numbers");
    }
    if (sStar <= 0.0 || gamma < 0.0) {
      throw new Error("s_star must be > 0 and gamma >= 0");
    }
    var denom = sStar * (1.0 + gamma);
    return Math.max(0.0, Math.min(100.0, (100.0 * resonance) / denom));
  }

  function isChillPeak(resonance, hMeter, deltaHSem, surprisal, sStarOrOpts, resonanceThresholdArg, maxHMeterArg, minDeltaHArg) {
    var sStar = S_STAR_DEFAULT;
    var resonanceThreshold = 5.0;
    var maxHMeter = 0.45;
    var minDeltaH = 0.55;
    if (sStarOrOpts && typeof sStarOrOpts === "object") {
      if (sStarOrOpts.sStar !== undefined) sStar = sStarOrOpts.sStar;
      else if (sStarOrOpts.s_star !== undefined) sStar = sStarOrOpts.s_star;
      if (sStarOrOpts.resonanceThreshold !== undefined) resonanceThreshold = sStarOrOpts.resonanceThreshold;
      else if (sStarOrOpts.resonance_threshold !== undefined) resonanceThreshold = sStarOrOpts.resonance_threshold;
      if (sStarOrOpts.maxHMeter !== undefined) maxHMeter = sStarOrOpts.maxHMeter;
      else if (sStarOrOpts.max_h_meter !== undefined) maxHMeter = sStarOrOpts.max_h_meter;
      if (sStarOrOpts.minDeltaH !== undefined) minDeltaH = sStarOrOpts.minDeltaH;
      else if (sStarOrOpts.min_delta_h !== undefined) minDeltaH = sStarOrOpts.min_delta_h;
    } else {
      if (sStarOrOpts !== undefined) sStar = sStarOrOpts;
      if (resonanceThresholdArg !== undefined) resonanceThreshold = resonanceThresholdArg;
      if (maxHMeterArg !== undefined) maxHMeter = maxHMeterArg;
      if (minDeltaHArg !== undefined) minDeltaH = minDeltaHArg;
    }
    return (
      0.45 * sStar <= surprisal &&
      surprisal <= 1.65 * sStar &&
      hMeter <= maxHMeter &&
      deltaHSem >= minDeltaH &&
      resonance >= resonanceThreshold
    );
  }

  function n400Leap(probs, chosenIndexOrOpts, chosenProbArg) {
    var p = validateSimplex(probs, false);
    var chosenIndex = null;
    var chosenProb = null;
    if (chosenIndexOrOpts !== null && chosenIndexOrOpts !== undefined && typeof chosenIndexOrOpts === "object") {
      if (chosenIndexOrOpts.chosenIndex !== undefined && chosenIndexOrOpts.chosenIndex !== null) chosenIndex = chosenIndexOrOpts.chosenIndex;
      else if (chosenIndexOrOpts.chosen_index !== undefined && chosenIndexOrOpts.chosen_index !== null) chosenIndex = chosenIndexOrOpts.chosen_index;
      if (chosenIndexOrOpts.chosenProb !== undefined && chosenIndexOrOpts.chosenProb !== null) chosenProb = chosenIndexOrOpts.chosenProb;
      else if (chosenIndexOrOpts.chosen_prob !== undefined && chosenIndexOrOpts.chosen_prob !== null) chosenProb = chosenIndexOrOpts.chosen_prob;
    } else {
      if (chosenIndexOrOpts !== undefined) chosenIndex = chosenIndexOrOpts;
      if (chosenProbArg !== undefined) chosenProb = chosenProbArg;
    }
    if ((chosenIndex === null) === (chosenProb === null)) {
      throw new Error("Provide exactly one of chosen_index or chosen_prob");
    }
    var chosenP;
    if (chosenIndex !== null) {
      if (!Number.isInteger(chosenIndex) || chosenIndex < 0 || chosenIndex >= p.length) {
        throw new Error("chosen_index out of range");
      }
      chosenP = p[chosenIndex];
    } else {
      if (!isNumericScalar(chosenProb) || chosenProb < 0.0 || chosenProb > 1.0) {
        throw new Error("chosen_prob must be finite in [0, 1]");
      }
      chosenP = chosenProb;
    }
    var leap = accessibleVolume(p, chosenP);
    var regime;
    if (leap === 0) regime = "cliche";
    else if (leap < 5) regime = "conventional_pivot";
    else if (leap <= 50) regime = "sweet_spot_poetic_turn";
    else regime = "high_divergence";
    return {
      leap: leap,
      chosen_prob: chosenP,
      regime: regime,
      recoverable: leap <= 50
    };
  }

  function detectFastMapCrossover(pPrev, pCurr, opts) {
    var tauLow = 0.02;
    var tauHigh = 0.25;
    if (opts && typeof opts === "object") {
      if (opts.tauLow !== undefined) tauLow = opts.tauLow;
      else if (opts.tau_low !== undefined) tauLow = opts.tau_low;
      if (opts.tauHigh !== undefined) tauHigh = opts.tauHigh;
      else if (opts.tau_high !== undefined) tauHigh = opts.tau_high;
    } else {
      if (arguments.length >= 3 && arguments[2] !== undefined) tauLow = arguments[2];
      if (arguments.length >= 4 && arguments[3] !== undefined) tauHigh = arguments[3];
    }
    if (!isNumericScalar(tauLow) || !isNumericScalar(tauHigh) || !(0.0 <= tauLow && tauLow < tauHigh && tauHigh <= 1.0)) {
      throw new Error("Require 0 <= tau_low < tau_high <= 1");
    }
    var aLowPrev = accessibleVolume(pPrev, tauLow);
    var aLowCurr = accessibleVolume(pCurr, tauLow);
    var deltaALow = aLowPrev - aLowCurr;
    var aHighPrev = accessibleVolume(pPrev, tauHigh);
    var aHighCurr = accessibleVolume(pCurr, tauHigh);
    var crystallized = aHighPrev === 0 && aHighCurr >= 1;
    var crossover = deltaALow > 0 && crystallized;
    return {
      tau_low: tauLow,
      tau_high: tauHigh,
      a_low_prev: aLowPrev,
      a_low_curr: aLowCurr,
      delta_a_low: deltaALow,
      a_high_prev: aHighPrev,
      a_high_curr: aHighCurr,
      crystallized: crystallized,
      crossover: crossover
    };
  }

  function classifySemanticRegime(probs, tauOrOpts) {
    var tau = 0.02;
    if (typeof tauOrOpts === "number") tau = tauOrOpts;
    else if (tauOrOpts && typeof tauOrOpts === "object" && tauOrOpts.tau !== undefined) tau = tauOrOpts.tau;
    if (!isNumericScalar(tau) || !(0.0 < tau && tau <= 1.0)) {
      throw new Error("tau must be finite in (0, 1]");
    }
    var aTau = accessibleVolume(probs, tau);
    var markovCap = Math.ceil(1.0 / tau) - 1;
    if (aTau > markovCap) {
      throw new Error("Markov envelope violated");
    }
    var regime;
    if (aTau === 0) regime = "word_salad";
    else if (aTau === 1) regime = "cliche";
    else if (aTau === 2) regime = "focused_duality";
    else if (aTau <= 15) regime = "polysemy";
    else regime = "diffuse_field";
    return {
      tau: tau,
      a_tau: aTau,
      markov_cap: markovCap,
      regime: regime
    };
  }

  function evalCurrLogitsSinglePass(logits, taus, chosenIndex) {
    var vec = validateFiniteVector(logits, "logits");
    var n = vec.length;
    if (!Number.isInteger(chosenIndex) || chosenIndex < 0 || chosenIndex >= n) {
      throw new Error("chosen_index out of range");
    }
    var m = vec[0];
    for (var i = 1; i < n; i++) {
      if (vec[i] > m) m = vec[i];
    }
    var z = new Array(n);
    var minZ = 0.0;
    var ex = new Array(n);
    var posExp = 0;
    for (var j = 0; j < n; j++) {
      var zx = vec[j] - m;
      z[j] = zx;
      if (j === 0 || zx < minZ) minZ = zx;
      var e = Math.exp(zx);
      ex[j] = e;
      if (e > 0.0) posExp++;
    }
    var lnZ = Math.log(fsum(ex));
    var zChosen = z[chosenIndex];
    var surprisalBits = Math.max(0.0, (lnZ - zChosen) / Math.LN2);
    var leap = 0;
    for (var k = 0; k < n; k++) {
      if (z[k] > zChosen) leap++;
    }
    var zSorted = z.slice().sort(function (a, b) { return a - b; });
    var counts = new Array(taus.length);
    for (var t = 0; t < taus.length; t++) {
      counts[t] = countFromSortedZ(zSorted, minZ, lnZ, posExp, taus[t]);
    }
    return { counts: counts, surprisalBits: surprisalBits, leap: leap };
  }

  function computeRTauStep(state, tauOrOpts, tauHighArg, sStarArg, lamArg, gammaArg) {
    if (!state || typeof state !== "object") {
      throw new Error("state object is required");
    }
    var tau = 0.02;
    var tauHigh = 0.25;
    var sStar = S_STAR_DEFAULT;
    var lam = LAMBDA_METER_DEFAULT;
    var gamma = GAMMA_VOICE_DEFAULT;
    if (tauOrOpts && typeof tauOrOpts === "object") {
      if (tauOrOpts.tau !== undefined) tau = tauOrOpts.tau;
      if (tauOrOpts.tauHigh !== undefined) tauHigh = tauOrOpts.tauHigh;
      else if (tauOrOpts.tau_high !== undefined) tauHigh = tauOrOpts.tau_high;
      if (tauOrOpts.sStar !== undefined) sStar = tauOrOpts.sStar;
      else if (tauOrOpts.s_star !== undefined) sStar = tauOrOpts.s_star;
      if (tauOrOpts.lam !== undefined) lam = tauOrOpts.lam;
      if (tauOrOpts.gamma !== undefined) gamma = tauOrOpts.gamma;
    } else {
      if (tauOrOpts !== undefined) tau = tauOrOpts;
      if (tauHighArg !== undefined) tauHigh = tauHighArg;
      if (sStarArg !== undefined) sStar = sStarArg;
      if (lamArg !== undefined) lam = lamArg;
      if (gammaArg !== undefined) gamma = gammaArg;
    }

    if (!isNumericScalar(tau) || !isNumericScalar(tauHigh) || !(0.0 <= tau && tau < tauHigh && tauHigh <= 1.0)) {
      throw new Error("Require 0 <= tau < tau_high <= 1");
    }
    if (!isNumericScalar(sStar) || sStar <= 0.0) throw new Error("s_star must be finite and > 0");
    if (!isNumericScalar(lam) || lam < 0.0 || !isNumericScalar(gamma) || gamma < 0.0) {
      throw new Error("lam and gamma must be finite and >= 0");
    }

    var hMeter = state.h_meter !== undefined ? state.h_meter : (state.hMeter !== undefined ? state.hMeter : 0.25);
    var phiVoice = state.phi_voice !== undefined ? state.phi_voice : (state.phiVoice !== undefined ? state.phiVoice : 0.5);
    if (!isNumericScalar(hMeter) || hMeter < 0.0) throw new Error("h_meter must be finite and >= 0");
    if (!isNumericScalar(phiVoice) || phiVoice < 0.0) throw new Error("phi_voice must be finite and >= 0");

    var logitsPrev = state.logits_prev !== undefined ? state.logits_prev : state.logitsPrev;
    var logitsCurr = state.logits_curr !== undefined ? state.logits_curr : state.logitsCurr;
    var probsPrev = state.probs_prev !== undefined ? state.probs_prev : state.probsPrev;
    var probsCurr = state.probs_curr !== undefined ? state.probs_curr : state.probsCurr;
    var chosenIndex = state.chosen_index !== undefined ? state.chosen_index : state.chosenIndex;
    var chosenProb = state.chosen_prob !== undefined ? state.chosen_prob : state.chosenProb;

    var aLowPrev, aLowCurr, aHighPrev, aHighCurr, surprisal, leap, mode;
    if (logitsPrev != null && logitsCurr != null) {
      if (chosenIndex === undefined || chosenIndex === null) {
        throw new Error("chosen_index is required in logit mode");
      }
      var countsPrev = aTauFromLogits(logitsPrev, [tau, tauHigh]);
      aLowPrev = countsPrev[0];
      aHighPrev = countsPrev[1];
      var evalCurr = evalCurrLogitsSinglePass(logitsCurr, [tau, tauHigh], chosenIndex);
      aLowCurr = evalCurr.counts[0];
      aHighCurr = evalCurr.counts[1];
      surprisal = evalCurr.surprisalBits;
      leap = evalCurr.leap;
      mode = "logit";
    } else if (probsPrev != null && probsCurr != null) {
      aLowPrev = accessibleVolume(probsPrev, tau);
      aLowCurr = accessibleVolume(probsCurr, tau);
      aHighPrev = accessibleVolume(probsPrev, tauHigh);
      aHighCurr = accessibleVolume(probsCurr, tauHigh);
      var leapInfo = n400Leap(probsCurr, { chosenIndex: chosenIndex, chosenProb: chosenProb });
      var chosenP = leapInfo.chosen_prob;
      surprisal = -Math.log2(Math.max(chosenP, 1e-300));
      leap = leapInfo.leap;
      mode = "probability";
    } else {
      throw new Error("Provide either (logits_prev, logits_curr) or (probs_prev, probs_curr)");
    }

    var deltaALow = aLowPrev - aLowCurr;
    var crystallizeBonus = aHighCurr >= 1 ? 1 : 0;
    var crossoverGain = Math.max(0, deltaALow + crystallizeBonus);
    var crystallized = aHighPrev === 0 && aHighCurr >= 1;
    var fastMapCrossover = deltaALow > 0 && crystallized;
    var goldilocks = surprisal * Math.exp(-surprisal / sStar);
    var rTauVal = Math.exp(-lam * hMeter) * goldilocks * crossoverGain * (1.0 + gamma * phiVoice);

    return {
      word: state.word || "",
      mode: mode,
      surprisal: surprisal,
      goldilocks_kernel: goldilocks,
      h_meter: hMeter,
      phi_voice: phiVoice,
      a_low_prev: aLowPrev,
      a_low_curr: aLowCurr,
      delta_a_low: deltaALow,
      a_high_prev: aHighPrev,
      a_high_curr: aHighCurr,
      crossover_gain: crossoverGain,
      crystallized: crystallized,
      fast_map_crossover: fastMapCrossover,
      n400_leap: leap,
      r_tau: rTauVal
    };
  }

  function computeRTauSequence(steps, tauOrOpts, tauHighArg, sStarArg, lamArg, gammaArg) {
    if (!steps || typeof steps.length !== "number") {
      throw new Error("steps must be an array");
    }
    var tau = 0.02;
    var tauHigh = 0.25;
    var sStar = S_STAR_DEFAULT;
    var lam = LAMBDA_METER_DEFAULT;
    var gamma = GAMMA_VOICE_DEFAULT;
    if (tauOrOpts && typeof tauOrOpts === "object") {
      if (tauOrOpts.tau !== undefined) tau = tauOrOpts.tau;
      if (tauOrOpts.tauHigh !== undefined) tauHigh = tauOrOpts.tauHigh;
      else if (tauOrOpts.tau_high !== undefined) tauHigh = tauOrOpts.tau_high;
      if (tauOrOpts.sStar !== undefined) sStar = tauOrOpts.sStar;
      else if (tauOrOpts.s_star !== undefined) sStar = tauOrOpts.s_star;
      if (tauOrOpts.lam !== undefined) lam = tauOrOpts.lam;
      if (tauOrOpts.gamma !== undefined) gamma = tauOrOpts.gamma;
    } else {
      if (tauOrOpts !== undefined) tau = tauOrOpts;
      if (tauHighArg !== undefined) tauHigh = tauHighArg;
      if (sStarArg !== undefined) sStar = sStarArg;
      if (lamArg !== undefined) lam = lamArg;
      if (gammaArg !== undefined) gamma = gammaArg;
    }

    var reports = new Array(steps.length);
    var rVals = new Array(steps.length);
    var crossovers = [];
    for (var i = 0; i < steps.length; i++) {
      var rep = computeRTauStep(steps[i], { tau: tau, tauHigh: tauHigh, sStar: sStar, lam: lam, gamma: gamma });
      reports[i] = rep;
      rVals[i] = rep.r_tau;
      if (rep.fast_map_crossover) crossovers.push(i);
    }
    return {
      tau: tau,
      tau_high: tauHigh,
      s_star: sStar,
      lam: lam,
      gamma: gamma,
      step_count: reports.length,
      r_tau_total: fsum(rVals),
      fast_map_crossovers: crossovers,
      steps: reports,
      constitutional: CONSTITUTIONAL_INVARIANTS
    };
  }

  // -------------------------------------------------------------------------
  // Synchronous Pure-JS SHA-256 & Clean-Room Lexical Field Synthesis
  // -------------------------------------------------------------------------

  var SHA256_K = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
  ];

  function utf8Bytes(str) {
    var bytes = [];
    for (var i = 0; i < str.length; i++) {
      var code = str.charCodeAt(i);
      if (code < 0x80) {
        bytes.push(code);
      } else if (code < 0x800) {
        bytes.push(0xc0 | (code >> 6), 0x80 | (code & 0x3f));
      } else if (code >= 0xd800 && code <= 0xdbff && i + 1 < str.length) {
        var next = str.charCodeAt(++i);
        var cp = 0x10000 + (((code & 0x3ff) << 10) | (next & 0x3ff));
        bytes.push(
          0xf0 | (cp >> 18),
          0x80 | ((cp >> 12) & 0x3f),
          0x80 | ((cp >> 6) & 0x3f),
          0x80 | (cp & 0x3f)
        );
      } else {
        bytes.push(0xe0 | (code >> 12), 0x80 | ((code >> 6) & 0x3f), 0x80 | (code & 0x3f));
      }
    }
    return bytes;
  }

  function rotr(x, n) {
    return (x >>> n) | (x << (32 - n));
  }

  function sha256Bytes(str) {
    var msg = utf8Bytes(String(str));
    var bitLen = msg.length * 8;
    msg.push(0x80);
    while ((msg.length % 64) !== 56) msg.push(0);
    var hiLen = Math.floor(bitLen / 0x100000000);
    var loLen = bitLen >>> 0;
    msg.push((hiLen >>> 24) & 0xff, (hiLen >>> 16) & 0xff, (hiLen >>> 8) & 0xff, hiLen & 0xff);
    msg.push((loLen >>> 24) & 0xff, (loLen >>> 16) & 0xff, (loLen >>> 8) & 0xff, loLen & 0xff);

    var h = [
      0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
      0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
    ];
    var w = new Int32Array(64);

    for (var offset = 0; offset < msg.length; offset += 64) {
      for (var i = 0; i < 16; i++) {
        var idx = offset + i * 4;
        w[i] = (msg[idx] << 24) | (msg[idx + 1] << 16) | (msg[idx + 2] << 8) | msg[idx + 3];
      }
      for (var t = 16; t < 64; t++) {
        var s0 = rotr(w[t - 15], 7) ^ rotr(w[t - 15], 18) ^ (w[t - 15] >>> 3);
        var s1 = rotr(w[t - 2], 17) ^ rotr(w[t - 2], 19) ^ (w[t - 2] >>> 10);
        w[t] = (w[t - 16] + s0 + w[t - 7] + s1) | 0;
      }

      var a = h[0], b = h[1], c = h[2], d = h[3];
      var e = h[4], f = h[5], g = h[6], hh = h[7];

      for (var j = 0; j < 64; j++) {
        var S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
        var ch = (e & f) ^ (~e & g);
        var temp1 = (hh + S1 + ch + SHA256_K[j] + w[j]) | 0;
        var S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
        var maj = (a & b) ^ (a & c) ^ (b & c);
        var temp2 = (S0 + maj) | 0;

        hh = g;
        g = f;
        f = e;
        e = (d + temp1) | 0;
        d = c;
        c = b;
        b = a;
        a = (temp1 + temp2) | 0;
      }

      h[0] = (h[0] + a) | 0;
      h[1] = (h[1] + b) | 0;
      h[2] = (h[2] + c) | 0;
      h[3] = (h[3] + d) | 0;
      h[4] = (h[4] + e) | 0;
      h[5] = (h[5] + f) | 0;
      h[6] = (h[6] + g) | 0;
      h[7] = (h[7] + hh) | 0;
    }

    var out = new Uint8Array(32);
    for (var k = 0; k < 8; k++) {
      out[k * 4] = (h[k] >>> 24) & 0xff;
      out[k * 4 + 1] = (h[k] >>> 16) & 0xff;
      out[k * 4 + 2] = (h[k] >>> 8) & 0xff;
      out[k * 4 + 3] = h[k] & 0xff;
    }
    return out;
  }

  function estimateSyllables(word) {
    var clean = String(word).toLowerCase().replace(/[^a-z]/g, "");
    if (!clean || clean.length <= 3) return 1;
    var groups = clean.match(/[aeiouy]+/g);
    var count = groups ? groups.length : 0;
    if (clean.endsWith("e") && !clean.endsWith("le") && count > 1) {
      count -= 1;
    }
    return Math.max(1, count);
  }

  function phoneticTexture(word, prevWord, lineEndRhymeMatch) {
    var low = String(word).toLowerCase().replace(/[^a-z]/g, "");
    if (!low) return 0.0;
    var son = 0, fric = 0, vow = 0;
    for (var i = 0; i < low.length; i++) {
      var ch = low[i];
      if (SONORANTS.has(ch)) son++;
      if (FRICATIVES.has(ch)) fric++;
      if (VOWELS.has(ch)) vow++;
    }
    var n = low.length;
    var prevLow = prevWord ? String(prevWord).toLowerCase() : "";
    var allit = (prevLow && prevLow[0] === low[0] && n > 2) ? 0.22 : 0.0;
    var rhyme = lineEndRhymeMatch ? 0.25 : 0.0;
    var score = 0.65 * (son / n) + 0.35 * (fric / n) + 0.30 * (vow / n) + allit + rhyme;
    return Math.max(0.0, Math.min(1.0, score));
  }

  function rhymeTail(word) {
    var low = String(word).toLowerCase().replace(/[^a-z]/g, "");
    if (low.length < 2) return low;
    var m = low.match(/[aeiouy][a-z]*$/);
    return m ? m[0] : low.slice(-2);
  }

  function syntheticCandidateField(word, idx, totalWords, isLineEnd) {
    var vocabSize = 64;
    var low = String(word).toLowerCase();
    var digest = sha256Bytes(low + ":" + idx);
    var jitter = (digest[0] / 255.0) * 0.45;

    var chosenIdx, rawPrev, rawCurr, deltaHSem;
    rawPrev = new Array(vocabSize);
    rawCurr = new Array(vocabSize);

    if (FUNCTION_WORDS.has(low)) {
      chosenIdx = 0;
      rawCurr[0] = 4.0;
      rawPrev[0] = 2.2;
      for (var k1 = 1; k1 < vocabSize; k1++) {
        rawCurr[k1] = 1.0 / (k1 + 1.5);
        rawPrev[k1] = 1.0 / (k1 + 1.2);
      }
      deltaHSem = 0.18;
    } else if (CLICHE_WORDS.has(low)) {
      chosenIdx = 0;
      rawCurr[0] = 5.2;
      rawPrev[0] = 3.8;
      for (var k2 = 1; k2 < vocabSize; k2++) {
        rawCurr[k2] = 0.4 / (k2 + 1.0);
        rawPrev[k2] = 0.6 / (k2 + 1.0);
      }
      deltaHSem = 0.22;
    } else {
      var sylls = estimateSyllables(low);
      var richness = Math.min(1.0, (low.length + sylls) / 11.0 + 0.25 * jitter);
      if (isLineEnd || idx === totalWords - 1) {
        chosenIdx = 0;
        for (var k3 = 0; k3 < vocabSize; k3++) {
          rawPrev[k3] = k3 < 16 ? 0.06 : 0.001;
          rawCurr[k3] = k3 === 0 ? 4.8 : 0.65 / Math.pow(k3 + 1, 1.15);
        }
        deltaHSem = 0.72 + 0.22 * richness;
      } else {
        chosenIdx = 6 + (digest[1] % 7);
        for (var k4 = 0; k4 < vocabSize; k4++) {
          rawPrev[k4] = 1.0 / Math.pow(k4 + 1, 0.42);
          rawCurr[k4] = 1.0 / Math.pow(k4 + 1, 0.85);
        }
        var baseSum = fsum(rawCurr) - rawCurr[chosenIdx];
        var targetP = Math.pow(2.0, -(5.8 + 1.4 * richness));
        targetP = Math.max(0.004, Math.min(0.035, targetP));
        rawCurr[chosenIdx] = (targetP * baseSum) / (1.0 - targetP);
        deltaHSem = 0.58 + 0.30 * richness;
      }
    }

    return {
      pPrev: normalizeProbs(rawPrev),
      pCurr: normalizeProbs(rawCurr),
      chosenIdx: chosenIdx,
      deltaHSem: deltaHSem
    };
  }

  function scoreTextResonance(text, opts) {
    var tau = opts && opts.tau !== undefined ? opts.tau : 0.02;
    var tauHigh = opts && opts.tauHigh !== undefined ? opts.tauHigh : (opts && opts.tau_high !== undefined ? opts.tau_high : 0.25);
    var sStar = opts && opts.sStar !== undefined ? opts.sStar : (opts && opts.s_star !== undefined ? opts.s_star : S_STAR_DEFAULT);
    var lam = opts && opts.lam !== undefined ? opts.lam : LAMBDA_METER_DEFAULT;
    var gamma = opts && opts.gamma !== undefined ? opts.gamma : GAMMA_VOICE_DEFAULT;

    var rawLines = String(text || "").split(/\r?\n/).map(function (l) { return l.trim(); }).filter(Boolean);
    if (rawLines.length === 0 && String(text || "").trim()) {
      rawLines = [String(text).trim()];
    }

    var lexemesWithLine = [];
    for (var li = 0; li < rawLines.length; li++) {
      var matches = rawLines[li].match(/[A-Za-z0-9]+(?:'[A-Za-z0-9]+)?/g) || [];
      for (var pi = 0; pi < matches.length; pi++) {
        lexemesWithLine.push({
          word: matches[pi],
          lineIdx: li,
          isEnd: pi === matches.length - 1
        });
      }
    }

    if (lexemesWithLine.length === 0) {
      return {
        empty_input: true,
        word_count: 0,
        r_total: 0.0,
        r_mean: 0.0,
        r_mean_100: 0.0,
        r_tau_total: 0.0,
        chill_peaks: [],
        fast_map_crossovers: [],
        words: [],
        constitutional: CONSTITUTIONAL_INVARIANTS
      };
    }

    var lineEnds = {};
    for (var k = 0; k < lexemesWithLine.length; k++) {
      if (lexemesWithLine[k].isEnd) {
        lineEnds[lexemesWithLine[k].lineIdx] = rhymeTail(lexemesWithLine[k].word);
      }
    }
    var rhymeCounts = {};
    var lineKeys = Object.keys(lineEnds);
    for (var rk = 0; rk < lineKeys.length; rk++) {
      var t = lineEnds[lineKeys[rk]];
      if (t) rhymeCounts[t] = (rhymeCounts[t] || 0) + 1;
    }

    var sylls = lexemesWithLine.map(function (item) { return estimateSyllables(item.word); });
    var meanSyll = fsum(sylls) / sylls.length;

    var words = [];
    var chillPeaks = [];
    var crossovers = [];
    var rValues = [];
    var rTauValues = [];

    for (var idx = 0; idx < lexemesWithLine.length; idx++) {
      var item = lexemesWithLine[idx];
      var prevWord = idx > 0 ? lexemesWithLine[idx - 1].word : null;
      var hMeter;
      if (lexemesWithLine.length === 1) {
        hMeter = 0.25;
      } else {
        hMeter = Math.min(0.95, 0.12 + 0.14 * Math.abs(sylls[idx] - meanSyll));
        if (item.isEnd) hMeter = Math.max(0.08, hMeter - 0.05);
      }
      if (opts && isNumericScalar(opts.overrideHMeter)) {
        hMeter = Math.max(0.05, Math.min(0.95, 0.55 * hMeter + 0.45 * opts.overrideHMeter));
      }

      var tail = rhymeTail(item.word);
      var rhymeMatch = item.isEnd && tail !== "" && (rhymeCounts[tail] || 0) >= 2;
      var phiVoice = phoneticTexture(item.word, prevWord, rhymeMatch);
      if (opts && isNumericScalar(opts.overridePhiVoice)) {
        phiVoice = Math.max(0.0, Math.min(1.0, 0.65 * phiVoice + 0.35 * opts.overridePhiVoice));
      }

      var field = syntheticCandidateField(item.word, idx, lexemesWithLine.length, item.isEnd);
      var chosenP = field.pCurr[field.chosenIdx];
      var surprisal = -Math.log2(Math.max(chosenP, 1e-15));
      var rVal = computeTokenResonance(surprisal, hMeter, field.deltaHSem, phiVoice, { sStar: sStar, lam: lam, gamma: gamma });
      var r100 = resonance100(rVal, { sStar: sStar, gamma: gamma });
      var chill = isChillPeak(rVal, hMeter, field.deltaHSem, surprisal, { sStar: sStar });

      var rTauStep = computeRTauStep(
        {
          word: item.word,
          probs_prev: field.pPrev,
          probs_curr: field.pCurr,
          chosen_index: field.chosenIdx,
          h_meter: hMeter,
          phi_voice: phiVoice
        },
        { tau: tau, tauHigh: tauHigh, sStar: sStar, lam: lam, gamma: gamma }
      );
      var leapInfo = n400Leap(field.pCurr, field.chosenIdx);
      var regimeInfo = classifySemanticRegime(field.pCurr, tau);
      var isCrossover = lexemesWithLine.length === 1 ? false : rTauStep.fast_map_crossover;

      var entry = {
        index: idx,
        word: item.word,
        line_index: item.lineIdx,
        is_line_end: item.isEnd,
        rhyme_match: rhymeMatch,
        surprisal: surprisal,
        h_meter: hMeter,
        delta_h_sem: field.deltaHSem,
        phi_voice: phiVoice,
        r_w: rVal,
        r_w_100: r100,
        chill_peak: chill,
        r_tau: rTauStep.r_tau,
        crossover_gain: rTauStep.crossover_gain,
        n400_leap: leapInfo.leap,
        n400_regime: leapInfo.regime,
        fast_map_crossover: isCrossover,
        semantic_regime: regimeInfo.regime,
        p_prev: field.pPrev,
        p_curr: field.pCurr,
        chosen_idx: field.chosenIdx
      };
      words.push(entry);
      rValues.push(rVal);
      rTauValues.push(rTauStep.r_tau);
      if (chill) {
        chillPeaks.push({
          index: idx,
          word: item.word,
          r_w: rVal,
          r_w_100: r100,
          surprisal: surprisal
        });
      }
      if (isCrossover) crossovers.push(idx);
    }

    var rTotal = fsum(rValues);
    var rMean = rTotal / words.length;
    return {
      empty_input: false,
      word_count: words.length,
      r_total: rTotal,
      r_mean: rMean,
      r_mean_100: resonance100(rMean, { sStar: sStar, gamma: gamma }),
      r_tau_total: fsum(rTauValues),
      chill_peaks: chillPeaks,
      fast_map_crossovers: crossovers,
      words: words,
      constitutional: CONSTITUTIONAL_INVARIANTS
    };
  }

  return {
    S_STAR_DEFAULT: S_STAR_DEFAULT,
    LAMBDA_METER_DEFAULT: LAMBDA_METER_DEFAULT,
    GAMMA_VOICE_DEFAULT: GAMMA_VOICE_DEFAULT,
    CONSTITUTIONAL_INVARIANTS: CONSTITUTIONAL_INVARIANTS,
    fsum: fsum,
    normalizeProbs: normalizeProbs,
    softmaxFromLogits: softmaxFromLogits,
    accessibleVolume: accessibleVolume,
    enclosedStaircaseArea: enclosedStaircaseArea,
    aTauFromLogits: aTauFromLogits,
    kBand: kBand,
    bandpassTsallisEntropy: bandpassTsallisEntropy,
    tailLeak: tailLeak,
    solveCappedTsallis: solveCappedTsallis,
    solveBandpassKKT: solveBandpassKKT,
    computeTokenResonance: computeTokenResonance,
    resonance100: resonance100,
    isChillPeak: isChillPeak,
    n400Leap: n400Leap,
    detectFastMapCrossover: detectFastMapCrossover,
    classifySemanticRegime: classifySemanticRegime,
    computeRTauStep: computeRTauStep,
    computeRTauSequence: computeRTauSequence,
    sha256Bytes: sha256Bytes,
    estimateSyllables: estimateSyllables,
    phoneticTexture: phoneticTexture,
    rhymeTail: rhymeTail,
    syntheticCandidateField: syntheticCandidateField,
    scoreTextResonance: scoreTextResonance
  };
});
