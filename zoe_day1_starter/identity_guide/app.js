/* Creative Intelligence - Her Name Is Zoe
 * Hardened Zero-CDN Client-Side Logic (IIFE, zero fetch, zero inline style mutation)
 * Works identically over local loopback HTTP and file://
 */

(() => {
  "use strict";

  const CANONICAL_VECTOR = [0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75];
  const CANONICAL_TEXT = "0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75";
  const CANONICAL_HEX = "0A 00 33 66 80 A6 B3 CC E6 1A 99 BF";

  // Exact 16-row KneeGaitCycle dataset matching starter/data/sample_gait.csv
  const SAMPLE_GAIT_TEXT =
    "0.497654, 0.589346, 0.664538, 0.733, 0.788846, 0.847, 0.881923, 0.919154, " +
    "0.942385, 0.810577, 0.517, 0.641308, 0.770231, 0.868115, 0.930769, 0.708269";

  const THEME_STORAGE_KEY = "zoe-identity-guide-theme";

  function defaultTaus() {
    const taus = [];
    for (let i = 0; i <= 20; i += 1) {
      taus.push(i / 20.0);
    }
    return taus;
  }

  function clamp01(v) {
    if (v < 0.0) return 0.0;
    if (v > 1.0) return 1.0;
    return v;
  }

  function zoeAutonomyKernel(pValues, taus) {
    if (!Array.isArray(pValues) || pValues.length === 0) {
      throw new Error("Please enter at least one finite score between 0.0 and 1.0.");
    }
    const grid = Array.isArray(taus) && taus.length > 0 ? taus : defaultTaus();
    const clamped = pValues.map((v) => {
      if (typeof v !== "number" || !Number.isFinite(v)) {
        throw new Error("All scores must be finite decimal numbers.");
      }
      return clamp01(v);
    });

    const n = clamped.length;
    let sum = 0.0;
    let safeCount = 0;
    let goodCount = 0;
    let veryGoodCount = 0;

    for (let i = 0; i < n; i += 1) {
      const val = clamped[i];
      sum += val;
      if (val > 0.5) safeCount += 1;
      if (val > 0.7) goodCount += 1;
      if (val > 0.85) veryGoodCount += 1;
    }

    const aTau = grid.map((tau) => {
      let c = 0;
      for (let i = 0; i < n; i += 1) {
        if (clamped[i] > tau) c += 1;
      }
      return c / n;
    });

    let kUniform = 0.0;
    if (grid.length === 1) {
      kUniform = aTau[0];
    } else {
      for (let j = 0; j < grid.length - 1; j += 1) {
        kUniform += 0.5 * (aTau[j] + aTau[j + 1]) * (grid[j + 1] - grid[j]);
      }
    }

    return {
      n,
      meanP: sum / n,
      kUniform,
      aSafe: safeCount / n,
      aGood: goodCount / n,
      aVeryGood: veryGoodCount / n,
      taus: grid,
      aTau,
      pValues: clamped
    };
  }

  function encodeP8(pValues) {
    if (!Array.isArray(pValues) || pValues.length === 0 || pValues.length > 65535) {
      throw new Error("P8 requires between 1 and 65535 score values.");
    }
    const n = pValues.length;
    const bytes = new Uint8Array(2 + n);
    bytes[0] = n & 0xff;
    bytes[1] = (n >> 8) & 0xff;
    for (let i = 0; i < n; i += 1) {
      const val = pValues[i];
      if (typeof val !== "number" || !Number.isFinite(val)) {
        throw new Error("P8 encoding requires finite numeric values.");
      }
      bytes[2 + i] = Math.round(clamp01(val) * 255.0);
    }
    return bytes;
  }

  function decodeP8(bytes) {
    if (!(bytes instanceof Uint8Array) || bytes.length < 2) {
      throw new Error("P8 buffer must include a 2-byte header.");
    }
    const n = bytes[0] | (bytes[1] << 8);
    if (n === 0 || bytes.length !== 2 + n) {
      throw new Error("P8 header length does not match payload bytes.");
    }
    const out = [];
    for (let i = 0; i < n; i += 1) {
      out.push(bytes[2 + i] / 255.0);
    }
    return out;
  }

  function bytesToHex(bytes) {
    const parts = [];
    for (let i = 0; i < bytes.length; i += 1) {
      parts.push(bytes[i].toString(16).toUpperCase().padStart(2, "0"));
    }
    return parts.join(" ");
  }

  function formatMetric(value, minDec, maxDec) {
    const fixed = value.toFixed(maxDec);
    const parts = fixed.split(".");
    if (parts.length < 2) return fixed;
    let frac = parts[1];
    while (frac.length > minDec && frac.endsWith("0")) {
      frac = frac.slice(0, -1);
    }
    return parts[0] + "." + frac;
  }

  function parseScoreInput(rawText) {
    const trimmed = (rawText || "").trim();
    if (!trimmed) {
      return {
        error: "Input is empty. Enter comma-separated scores in [0.0, 1.0], or click Verify Canonical Vector."
      };
    }
    const tokens = trimmed.split(/[\s,;]+/).filter((t) => t.length > 0);
    if (tokens.length === 0) {
      return {
        error: "No numeric scores found. Enter decimal values between 0.0 and 1.0."
      };
    }
    const values = [];
    for (let i = 0; i < tokens.length; i += 1) {
      const tok = tokens[i];
      if (!/^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(tok)) {
        return {
          error: "Invalid entry \"" + tok + "\". Use finite decimal numbers between 0.0 and 1.0."
        };
      }
      const num = Number(tok);
      if (!Number.isFinite(num)) {
        return {
          error: "Value \"" + tok + "\" is not finite. Use numbers between 0.0 and 1.0."
        };
      }
      if (num < 0.0 || num > 1.0) {
        return {
          error: "Score " + tok + " is outside [0.0, 1.0]. All co-movement scores must stay in [0.0, 1.0]."
        };
      }
      values.push(num);
    }
    return { values };
  }

  function initThemeToggle() {
    const btn = document.getElementById("theme-toggle");
    if (!btn) return;
    const root = document.documentElement;

    function applyTheme(theme) {
      const next = theme === "dark" ? "dark" : "light";
      root.setAttribute("data-theme", next);
      btn.setAttribute("aria-pressed", next === "dark" ? "true" : "false");
      btn.textContent =
        next === "dark" ? "Light Theme: Sage Mist" : "Dark Theme: Deep Pine";
      try {
        window.localStorage.setItem(THEME_STORAGE_KEY, next);
      } catch (_err) {
        // Ignore storage errors in restricted environments
      }
    }

    let saved = "light";
    try {
      const stored = window.localStorage.getItem(THEME_STORAGE_KEY);
      if (stored === "dark" || stored === "light") {
        saved = stored;
      }
    } catch (_err) {
      saved = "light";
    }
    applyTheme(saved);

    btn.addEventListener("click", () => {
      const current = root.getAttribute("data-theme");
      applyTheme(current === "dark" ? "light" : "dark");
    });
  }

  function initCirclesExplorer() {
    const tabs = Array.from(document.querySelectorAll('[role="tab"][data-circle]'));
    const panels = Array.from(document.querySelectorAll('[role="tabpanel"][data-circle-panel]'));
    const rings = Array.from(document.querySelectorAll(".ring-shape[data-ring]"));
    if (tabs.length === 0 || panels.length === 0) return;

    function activateTab(targetKey, moveFocus) {
      tabs.forEach((tab) => {
        const isActive = tab.getAttribute("data-circle") === targetKey;
        tab.setAttribute("aria-selected", isActive ? "true" : "false");
        tab.setAttribute("tabindex", isActive ? "0" : "-1");
        if (isActive && moveFocus) {
          tab.focus();
        }
      });

      panels.forEach((panel) => {
        const isActive = panel.getAttribute("data-circle-panel") === targetKey;
        if (isActive) {
          panel.classList.remove("is-hidden");
        } else {
          panel.classList.add("is-hidden");
        }
      });

      rings.forEach((ring) => {
        const isActive = ring.getAttribute("data-ring") === targetKey;
        if (isActive) {
          ring.classList.add("is-active");
        } else {
          ring.classList.remove("is-active");
        }
      });
    }

    tabs.forEach((tab, idx) => {
      tab.addEventListener("click", () => {
        activateTab(tab.getAttribute("data-circle"), false);
      });

      tab.addEventListener("keydown", (ev) => {
        let nextIdx = -1;
        if (ev.key === "ArrowRight" || ev.key === "ArrowDown") {
          nextIdx = (idx + 1) % tabs.length;
        } else if (ev.key === "ArrowLeft" || ev.key === "ArrowUp") {
          nextIdx = (idx - 1 + tabs.length) % tabs.length;
        } else if (ev.key === "Home") {
          nextIdx = 0;
        } else if (ev.key === "End") {
          nextIdx = tabs.length - 1;
        }
        if (nextIdx >= 0) {
          ev.preventDefault();
          activateTab(tabs[nextIdx].getAttribute("data-circle"), true);
        }
      });
    });

    activateTab("mind", false);
  }

  function initP8Verifier() {
    const form = document.getElementById("p8-form");
    const input = document.getElementById("p8-input");
    const status = document.getElementById("p8-status");
    const btnCanonical = document.getElementById("btn-canonical");
    const btnGait = document.getElementById("btn-gait");
    const btnReset = document.getElementById("btn-reset");

    const outN = document.getElementById("out-n");
    const outMean = document.getElementById("out-mean");
    const outK = document.getElementById("out-k");
    const outSafe = document.getElementById("out-safe");
    const outGood = document.getElementById("out-good");
    const outVeryGood = document.getElementById("out-very-good");

    const pctSafe = document.getElementById("pct-safe");
    const pctGood = document.getElementById("pct-good");
    const pctVeryGood = document.getElementById("pct-very-good");
    const barSafe = document.getElementById("bar-safe");
    const barGood = document.getElementById("bar-good");
    const barVeryGood = document.getElementById("bar-very-good");

    const outP8Hex = document.getElementById("out-p8-hex");
    const outGoldenBadge = document.getElementById("out-golden-badge");
    const outQuantMetrics = document.getElementById("out-quant-metrics");
    const beatObserve = document.getElementById("beat-observe");
    const beatInterpret = document.getElementById("beat-interpret");
    const beatInvite = document.getElementById("beat-invite");

    if (!form || !input || !status) return;

    function setError(message) {
      status.textContent = message;
      status.classList.remove("is-ok");
      status.classList.add("is-error");
    }

    function setSuccess(message) {
      status.textContent = message;
      status.classList.remove("is-error");
      status.classList.add("is-ok");
    }

    function renderAnalysis(rawText, label) {
      const parsed = parseScoreInput(rawText);
      if (parsed.error) {
        setError(parsed.error);
        return;
      }

      let floatRes;
      let p8Bytes;
      let quantRes;
      try {
        floatRes = zoeAutonomyKernel(parsed.values);
        p8Bytes = encodeP8(parsed.values);
        const decoded = decodeP8(p8Bytes);
        quantRes = zoeAutonomyKernel(decoded);
      } catch (err) {
        setError(err && err.message ? err.message : "Verification error.");
        return;
      }

      const hexStr = bytesToHex(p8Bytes);
      const isCanonical = hexStr === CANONICAL_HEX && floatRes.n === CANONICAL_VECTOR.length;

      outN.textContent = String(floatRes.n);
      outMean.textContent = formatMetric(floatRes.meanP, 2, 4);
      outK.textContent = formatMetric(floatRes.kUniform, 3, 4);
      outSafe.textContent = formatMetric(floatRes.aSafe, 2, 4);
      outGood.textContent = formatMetric(floatRes.aGood, 2, 4);
      outVeryGood.textContent = formatMetric(floatRes.aVeryGood, 2, 4);

      const safePctNum = Math.round(floatRes.aSafe * 1000) / 10;
      const goodPctNum = Math.round(floatRes.aGood * 1000) / 10;
      const veryGoodPctNum = Math.round(floatRes.aVeryGood * 1000) / 10;

      pctSafe.textContent = safePctNum.toFixed(0) + "%";
      pctGood.textContent = goodPctNum.toFixed(0) + "%";
      pctVeryGood.textContent = veryGoodPctNum.toFixed(0) + "%";

      barSafe.value = safePctNum;
      barGood.value = goodPctNum;
      barVeryGood.value = veryGoodPctNum;

      outP8Hex.textContent = hexStr;
      if (isCanonical) {
        outGoldenBadge.classList.remove("is-hidden");
      } else {
        outGoldenBadge.classList.add("is-hidden");
      }

      outQuantMetrics.textContent =
        "8-bit .P8 decoded readback (quantized=true): N=" +
        quantRes.n +
        ", mean_p=" +
        formatMetric(quantRes.meanP, 2, 4) +
        ", A[0.50]=" +
        formatMetric(quantRes.aSafe, 2, 4) +
        ", A[0.70]=" +
        formatMetric(quantRes.aGood, 2, 4) +
        ", A[0.85]=" +
        formatMetric(quantRes.aVeryGood, 2, 4) +
        ", K_uniform=" +
        formatMetric(quantRes.kUniform, 3, 4) +
        ".";

      beatObserve.textContent =
        "Across " +
        floatRes.n +
        " co-movement scores (" +
        label +
        "), " +
        safePctNum.toFixed(0) +
        "% cleared the safe floor (p > 0.50), " +
        goodPctNum.toFixed(0) +
        "% landed in the good zone (p > 0.70), and " +
        veryGoodPctNum.toFixed(0) +
        "% reached the very good zone (p > 0.85), with mean_p=" +
        formatMetric(floatRes.meanP, 2, 4) +
        " and K=" +
        formatMetric(floatRes.kUniform, 3, 4) +
        ".";

      if (floatRes.aGood >= 0.6) {
        beatInterpret.textContent =
          "Most of our block stayed steady and comfortable together, with clear headroom above the 0.70 threshold.";
      } else if (floatRes.aSafe >= 0.6) {
        beatInterpret.textContent =
          "We held a reliable safe foundation across most steps while finding smaller pockets in the 0.70 to 0.85 band.";
      } else {
        beatInterpret.textContent =
          "Several moments dipped below our comfort floor, signaling a block where fatigue or assistance balance deserves a closer look.";
      }

      beatInvite.textContent =
        "How did that block feel on your side: would we like to keep this pace, add a short rest, or compare against another gait sample together?";

      setSuccess(
        "Verified " +
          floatRes.n +
          " scores (" +
          p8Bytes.length +
          " .P8 bytes). Exact float K=" +
          formatMetric(floatRes.kUniform, 3, 4) +
          "."
      );
    }

    form.addEventListener("submit", (ev) => {
      ev.preventDefault();
      renderAnalysis(input.value, "custom vector");
    });

    input.addEventListener("input", () => {
      renderAnalysis(input.value, "live input");
    });

    if (btnCanonical) {
      btnCanonical.addEventListener("click", () => {
        input.value = CANONICAL_TEXT;
        renderAnalysis(CANONICAL_TEXT, "canonical 10-value vector");
      });
    }

    if (btnGait) {
      btnGait.addEventListener("click", () => {
        input.value = SAMPLE_GAIT_TEXT;
        renderAnalysis(SAMPLE_GAIT_TEXT, "16-cycle KneeGaitCycle sample");
      });
    }

    if (btnReset) {
      btnReset.addEventListener("click", () => {
        input.value = CANONICAL_TEXT;
        renderAnalysis(CANONICAL_TEXT, "canonical 10-value vector");
      });
    }

    input.value = CANONICAL_TEXT;
    renderAnalysis(CANONICAL_TEXT, "canonical 10-value vector");
  }

  document.addEventListener("DOMContentLoaded", () => {
    initThemeToggle();
    initCirclesExplorer();
    initP8Verifier();
  });
})();
