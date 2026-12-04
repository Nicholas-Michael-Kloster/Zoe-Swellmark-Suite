(function (root) {
  "use strict";

  const CANONICAL_VECTOR_10 = Object.freeze([
    0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75
  ]);

  const CONSTITUTION = Object.freeze({
    advisory_only: true,
    clinical_action_authorized: false,
    cure_claim: false,
    wet_lab_validation_required: true,
    sentience_claimed: false,
    zoe_clone_claimed: false,
    l5_agi_qualified: false
  });

  function clamp01(x) {
    if (typeof x !== "number" || !Number.isFinite(x)) {
      return 0;
    }
    if (x < 0) return 0;
    if (x > 1) return 1;
    return x;
  }

  function quantizeP8(v) {
    return Math.round(clamp01(v) * 255);
  }

  function computeATau(pVals, tau) {
    if (!Array.isArray(pVals) || pVals.length === 0) {
      return { count: 0, fraction: 0 };
    }
    const t = typeof tau === "number" && Number.isFinite(tau) ? tau : 0;
    let cnt = 0;
    for (let i = 0; i < pVals.length; i++) {
      if (pVals[i] > t) {
        cnt++;
      }
    }
    return { count: cnt, fraction: cnt / pVals.length };
  }

  function computeMeanP(pVals) {
    if (!Array.isArray(pVals) || pVals.length === 0) {
      return 0;
    }
    let sum = 0;
    for (let i = 0; i < pVals.length; i++) {
      sum += clamp01(pVals[i]);
    }
    return sum / pVals.length;
  }

  function phiUniform(u) {
    return clamp01(u);
  }

  function phiEarly(u) {
    const c = clamp01(u);
    return 1 - Math.pow(1 - c, 2.0);
  }

  function phiLate(u) {
    const c = clamp01(u);
    return Math.pow(c, 2.5);
  }

  function computeKPhi(pVals, phiFn) {
    if (!Array.isArray(pVals) || pVals.length === 0) {
      return 0;
    }
    const fn = typeof phiFn === "function" ? phiFn : phiUniform;
    const s = pVals.map(clamp01).sort(function (a, b) {
      return a - b;
    });
    const n = s.length;
    let prev = 0;
    let acc = 0;
    for (let i = 0; i < n; i++) {
      if (s[i] > prev) {
        const fracGt = (n - i) / n;
        acc += (s[i] - prev) * fn(fracGt);
        prev = s[i];
      }
    }
    return acc;
  }

  function computeKUniform21pt(pVals) {
    if (!Array.isArray(pVals) || pVals.length === 0) {
      return 0;
    }
    let acc = 0;
    for (let k = 0; k < 20; k++) {
      const tau = 0.05 * k;
      acc += computeATau(pVals, tau).fraction;
    }
    return 0.05 * acc;
  }

  function computeKUniform21ptGrid(pVals) {
    const rows = [];
    for (let k = 0; k <= 20; k++) {
      const tau = Number((0.05 * k).toFixed(2));
      const at = computeATau(pVals, 0.05 * k);
      rows.push({
        k: k,
        tau: tau,
        count: at.count,
        fraction: at.fraction,
        weight: k < 20 ? 0.05 : 0.0,
        contribution: k < 20 ? 0.05 * at.fraction : 0.0
      });
    }
    return rows;
  }

  function computeStats(pVals) {
    if (!Array.isArray(pVals) || pVals.length === 0) {
      return { mean: 0, median: 0, p25: 0, p75: 0 };
    }
    const s = pVals.map(clamp01).sort(function (a, b) {
      return a - b;
    });
    const n = s.length;
    function pct(q) {
      const pos = q * (n - 1);
      const lo = Math.floor(pos);
      const hi = Math.ceil(pos);
      if (lo === hi) return s[lo];
      return s[lo] + (pos - lo) * (s[hi] - s[lo]);
    }
    return {
      mean: computeMeanP(s),
      median: pct(0.5),
      p25: pct(0.25),
      p75: pct(0.75)
    };
  }

  function evaluateVector10() {
    const vec = CANONICAL_VECTOR_10.slice();
    const a50 = computeATau(vec, 0.5);
    const a70 = computeATau(vec, 0.7);
    const a85 = computeATau(vec, 0.85);
    return {
      vector: vec,
      n: vec.length,
      meanP: computeMeanP(vec),
      A_tau: {
        "0.50": a50,
        "0.70": a70,
        "0.85": a85
      },
      A050: a50.fraction,
      A070: a70.fraction,
      A085: a85.fraction,
      K_uniform: computeKPhi(vec, phiUniform),
      K_early: computeKPhi(vec, phiEarly),
      K_late: computeKPhi(vec, phiLate),
      K_uniform_21pt: computeKUniform21pt(vec),
      p8: vec.map(quantizeP8),
      grid21: computeKUniform21ptGrid(vec),
      constitution: Object.assign({}, CONSTITUTION)
    };
  }

  function parsePFile(text) {
    const src = typeof text === "string" ? text : "";
    const lines = src.split(/\r?\n/);
    const meta = {
      patient: "subj07",
      session: "custom",
      p_type: "knee_gait",
      phase: "early",
      n: 0
    };
    const vals = [];
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i].trim();
      if (!line) continue;
      if (line.startsWith("#")) {
        const mPat = line.match(/^#\s*Patient:\s*(\S+)/i);
        const mSes = line.match(/^#\s*Session:\s*(\S+)/i);
        const mTyp = line.match(/^#\s*p_type:\s*(\S+)/i);
        const mPh = line.match(/^#\s*phase:\s*(\S+)/i);
        if (mPat) meta.patient = mPat[1];
        if (mSes) meta.session = mSes[1];
        if (mTyp) meta.p_type = mTyp[1];
        if (mPh) meta.phase = mPh[1].toLowerCase();
        continue;
      }
      const v = Number(line);
      if (Number.isFinite(v)) {
        vals.push(clamp01(v));
      }
    }
    meta.n = vals.length;
    return { meta: meta, vals: vals };
  }

  function serializePFile(meta, pVals) {
    const m = meta || {};
    const vals = Array.isArray(pVals) ? pVals : [];
    const lines = [
      "# Patient: " + (m.patient || "subj07"),
      "# Session: " + (m.session || "custom"),
      "# p_type: " + (m.p_type || "knee_gait"),
      "# phase: " + (m.phase || "early"),
      "# N: " + vals.length
    ];
    for (let i = 0; i < vals.length; i++) {
      lines.push(clamp01(vals[i]).toFixed(4));
    }
    return lines.join("\n") + "\n";
  }

  const GEMEngine = {
    CANONICAL_VECTOR_10: CANONICAL_VECTOR_10,
    CONSTITUTION: CONSTITUTION,
    clamp01: clamp01,
    quantizeP8: quantizeP8,
    computeATau: computeATau,
    computeMeanP: computeMeanP,
    phiUniform: phiUniform,
    phiEarly: phiEarly,
    phiLate: phiLate,
    computeKPhi: computeKPhi,
    computeKPhiExact: computeKPhi,
    computeKUniform21pt: computeKUniform21pt,
    computeKUniform21ptGrid: computeKUniform21ptGrid,
    computeStats: computeStats,
    evaluateVector10: evaluateVector10,
    parsePFile: parsePFile,
    serializePFile: serializePFile
  };

  root.GEMEngine = GEMEngine;
  if (typeof module !== "undefined" && module.exports) {
    module.exports = GEMEngine;
  }
})(typeof globalThis !== "undefined" ? globalThis : this);
