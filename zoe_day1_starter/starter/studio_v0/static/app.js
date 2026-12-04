(function () {
  "use strict";

  const SAMPLE_GAIT_P_VALUES = [
    0.497654, 0.589346, 0.664538, 0.733,
    0.788846, 0.847, 0.881923, 0.919154,
    0.942385, 0.810577, 0.517, 0.641308,
    0.770231, 0.868115, 0.930769, 0.708269
  ];

  const barWidths = {
    "bar-safe": 0,
    "bar-good": 0,
    "bar-very-good": 0
  };

  const barRafIds = {};

  let cachedDemoSummary = null;

  function byId(id) {
    return document.getElementById(id);
  }

  function formatHexSpaced(hexStr) {
    if (!hexStr) {
      return "--";
    }
    const clean = String(hexStr).replace(/\s+/g, "").toUpperCase();
    const pairs = clean.match(/.{1,2}/g);
    return pairs ? pairs.join(" ") : clean;
  }

  function setStatus(message, isError) {
    const banner = byId("analyzer-status");
    if (!banner) {
      return;
    }
    banner.textContent = message;
    if (isError) {
      banner.classList.add("status-error");
    } else {
      banner.classList.remove("status-error");
    }
  }

  function animateBar(rectId, targetPct) {
    const rect = byId(rectId);
    if (!rect) {
      return;
    }
    if (barRafIds[rectId]) {
      window.cancelAnimationFrame(barRafIds[rectId]);
    }
    const clampedTarget = Math.max(0, Math.min(100, Number(targetPct) || 0));
    const startVal = barWidths[rectId] || 0;
    const durationMs = 360;
    let startTime = null;

    function step(now) {
      if (startTime === null) {
        startTime = now;
      }
      const elapsed = Math.max(0, now - startTime);
      const t = Math.max(0, Math.min(1, elapsed / durationMs));
      const eased = 1 - Math.pow(1 - t, 3);
      const current = Math.max(0, Math.min(100, startVal + (clampedTarget - startVal) * eased));
      barWidths[rectId] = current;
      rect.setAttribute("width", current.toFixed(2));
      if (t < 1) {
        barRafIds[rectId] = window.requestAnimationFrame(step);
      } else {
        barWidths[rectId] = clampedTarget;
        rect.setAttribute("width", clampedTarget.toFixed(2));
        delete barRafIds[rectId];
      }
    }

    barRafIds[rectId] = window.requestAnimationFrame(step);
  }

  function makeCell(text) {
    const td = document.createElement("td");
    td.textContent = text;
    return td;
  }

  function appendParityRow(tbody, label, summary) {
    if (!summary) {
      return;
    }
    const tr = document.createElement("tr");
    tr.appendChild(makeCell(label));
    tr.appendChild(makeCell(summary.quantized ? "true (8-bit .P8)" : "false (64-bit float)"));
    tr.appendChild(makeCell(Number(summary.mean_p).toFixed(4)));
    tr.appendChild(makeCell(Number(summary.a_safe).toFixed(4) + " (" + Number(summary.safe_pct).toFixed(1) + "%)"));
    tr.appendChild(makeCell(Number(summary.a_good).toFixed(4) + " (" + Number(summary.good_pct).toFixed(1) + "%)"));
    tr.appendChild(makeCell(Number(summary.a_very_good).toFixed(4) + " (" + Number(summary.very_good_pct).toFixed(1) + "%)"));
    tr.appendChild(makeCell(Number(summary.k_uniform).toFixed(4)));
    tbody.appendChild(tr);
  }

  function renderSummary(payload) {
    if (!payload || typeof payload !== "object") {
      return;
    }

    byId("source-pill").textContent = "Source: " + (payload.source || "unknown");
    byId("mode-pill").textContent = payload.quantized ? "Mode: 8-bit .P8" : "Mode: 64-bit Float";

    byId("kpi-n").textContent = String(payload.n);
    byId("kpi-mean").textContent = Number(payload.mean_p).toFixed(4);
    byId("kpi-k").textContent = Number(payload.k_uniform).toFixed(4);
    byId("kpi-hex").textContent = formatHexSpaced(payload.p8_hex);

    const safePct = Number(payload.safe_pct);
    const goodPct = Number(payload.good_pct);
    const veryGoodPct = Number(payload.very_good_pct);

    byId("pct-safe").textContent = safePct.toFixed(1) + "%";
    byId("pct-good").textContent = goodPct.toFixed(1) + "%";
    byId("pct-very-good").textContent = veryGoodPct.toFixed(1) + "%";

    animateBar("bar-safe", safePct);
    animateBar("bar-good", goodPct);
    animateBar("bar-very-good", veryGoodPct);

    if (payload.narrative) {
      byId("narrative-observe").textContent = payload.narrative.observe || "";
      byId("narrative-interpret").textContent = payload.narrative.interpret || "";
      byId("narrative-invite").textContent = payload.narrative.invite || "";
    }

    const tbody = byId("parity-tbody");
    tbody.textContent = "";
    appendParityRow(tbody, "Active View (" + (payload.source || "kernel") + ")", payload);
    if (payload.canonical_float_summary) {
      appendParityRow(tbody, "Canonical 64-bit Float Reference", payload.canonical_float_summary);
    }
    if (payload.p8_quantized_summary) {
      appendParityRow(tbody, "8-Bit .P8 Roundtrip Readback", payload.p8_quantized_summary);
    }
    if (payload.gait_summary) {
      appendParityRow(tbody, "Sample Gait CSV (KneeGaitCycle)", payload.gait_summary);
    }

    if (payload.constitution) {
      const list = byId("constitution-flags");
      list.textContent = "";
      Object.keys(payload.constitution).forEach(function (key) {
        const li = document.createElement("li");
        const val = payload.constitution[key] ? "True" : "False";
        li.textContent = key + "=" + val;
        list.appendChild(li);
      });
    }
  }

  async function loadDemoSummary() {
    setStatus("Loading canonical summary from loopback server...", false);
    try {
      const resp = await window.fetch("/api/demo/summary", { method: "GET" });
      const data = await resp.json();
      if (!resp.ok) {
        setStatus(data.error || "Failed to load demo summary.", true);
        return;
      }
      cachedDemoSummary = data;
      renderSummary(data);
      setStatus("Loaded canonical summary (" + data.source + ").", false);
    } catch (err) {
      setStatus("Loopback request failed: " + String(err), true);
    }
  }

  async function analyzeJson(bodyObj, label) {
    setStatus("Analyzing " + label + "...", false);
    try {
      const resp = await window.fetch("/api/p8/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json; charset=utf-8" },
        body: JSON.stringify(bodyObj)
      });
      const data = await resp.json();
      if (!resp.ok) {
        setStatus("Validation error: " + (data.error || resp.statusText), true);
        return;
      }
      renderSummary(data);
      setStatus("Analyzed " + label + " successfully (N=" + data.n + ").", false);
    } catch (err) {
      setStatus("Request error: " + String(err), true);
    }
  }

  function parsePValuesText(rawText) {
    const trimmed = String(rawText || "").trim();
    if (!trimmed) {
      throw new Error("Enter at least one number in [0, 1].");
    }
    const tokens = trimmed.split(/[\s,]+/).filter(Boolean);
    if (tokens.length === 0) {
      throw new Error("Enter at least one number in [0, 1].");
    }
    const parsed = [];
    for (let i = 0; i < tokens.length; i += 1) {
      const num = Number(tokens[i]);
      if (!Number.isFinite(num)) {
        throw new Error("Non-finite token found: " + tokens[i]);
      }
      if (num < 0 || num > 1) {
        throw new Error("Value out of [0, 1] range: " + tokens[i]);
      }
      parsed.push(num);
    }
    return parsed;
  }

  async function analyzeUploadedFile() {
    const fileInput = byId("file-input");
    if (!fileInput || !fileInput.files || fileInput.files.length === 0) {
      setStatus("Choose a .P8 binary file first.", true);
      return;
    }
    const file = fileInput.files[0];
    setStatus("Uploading " + file.name + " to /api/p8/analyze...", false);
    try {
      const buf = await file.arrayBuffer();
      const resp = await window.fetch("/api/p8/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/octet-stream" },
        body: buf
      });
      const data = await resp.json();
      if (!resp.ok) {
        setStatus("File error: " + (data.error || resp.statusText), true);
        return;
      }
      renderSummary(data);
      setStatus("Analyzed uploaded file " + file.name + " (N=" + data.n + ").", false);
    } catch (err) {
      setStatus("Upload error: " + String(err), true);
    }
  }

  function initTheme() {
    const btn = byId("theme-toggle");
    if (!btn) {
      return;
    }
    let saved = "light";
    try {
      const stored = window.localStorage.getItem("zoe_studio_theme");
      if (stored === "dark" || stored === "light") {
        saved = stored;
      }
    } catch (e) {
      saved = "light";
    }

    function applyTheme(theme) {
      document.documentElement.setAttribute("data-theme", theme);
      const isDark = theme === "dark";
      btn.setAttribute("aria-pressed", isDark ? "true" : "false");
      btn.textContent = isDark ? "Sage Mist Theme" : "Dark Pine Theme";
      try {
        window.localStorage.setItem("zoe_studio_theme", theme);
      } catch (e) {
        // Ignore storage restrictions.
      }
    }

    applyTheme(saved);
    btn.addEventListener("click", function () {
      const current = document.documentElement.getAttribute("data-theme");
      applyTheme(current === "dark" ? "light" : "dark");
    });
  }

  function initEvents() {
    const form = byId("analyze-form");
    if (form) {
      form.addEventListener("submit", function (event) {
        event.preventDefault();
        const hexVal = (byId("hex-input").value || "").trim();
        if (!hexVal) {
          setStatus("Enter .P8 hex bytes before submitting.", true);
          return;
        }
        analyzeJson({ p8_hex: hexVal }, ".P8 hex");
      });
    }

    const pvalBtn = byId("btn-analyze-pvalues");
    if (pvalBtn) {
      pvalBtn.addEventListener("click", function () {
        try {
          const vals = parsePValuesText(byId("pvalues-input").value);
          analyzeJson({ p_values: vals }, "float p_values");
        } catch (err) {
          setStatus("Validation error: " + err.message, true);
        }
      });
    }

    const fileBtn = byId("btn-analyze-file");
    if (fileBtn) {
      fileBtn.addEventListener("click", analyzeUploadedFile);
    }

    const demoBtn = byId("btn-load-demo");
    if (demoBtn) {
      demoBtn.addEventListener("click", loadDemoSummary);
    }

    const gaitBtn = byId("btn-load-gait");
    if (gaitBtn) {
      gaitBtn.addEventListener("click", function () {
        if (cachedDemoSummary && cachedDemoSummary.gait_summary) {
          const gait = cachedDemoSummary.gait_summary;
          byId("pvalues-input").value = gait.p_values.map(function (v) {
            return Number(v).toFixed(6);
          }).join(", ");
          byId("hex-input").value = formatHexSpaced(gait.p8_hex);
          renderSummary(gait);
          setStatus("Loaded sample_gait.csv summary (N=" + gait.n + ").", false);
        } else {
          byId("pvalues-input").value = SAMPLE_GAIT_P_VALUES.join(", ");
          analyzeJson({ p_values: SAMPLE_GAIT_P_VALUES }, "sample gait scores");
        }
      });
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    initTheme();
    initEvents();
    loadDemoSummary();
  });
})();
