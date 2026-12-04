/**
 * Zoe Swellmark Poetic Resonance Studio -- Zero-CDN Static Browser Controller
 * Classic defer script compatible with both local file and HTTP under strict CSP.
 * Zero inline styles, zero direct CSSOM style mutations, zero external requests.
 */
(function () {
  "use strict";

  var KKT = globalThis.ZoeBandpassKKT;
  var YIN = globalThis.ZoeYinProsody;
  var PRESET_STORE = globalThis.ZoePresets;
  var PRESETS = PRESET_STORE ? PRESET_STORE.PRESETS : {};

  var SVG_NS = "http://www.w3.org/2000/svg";
  var THEME_STORAGE_KEY = "zoe_swellmark_theme";

  var LEXICON_BANK = [
    "velvet", "lantern", "cinder", "gloaming", "spindle", "aurora",
    "glimmer", "threshold", "ember", "silver", "hollow", "echoes",
    "hushbound", "shuttered", "duskbell", "midnight", "quartz", "harbor",
    "willow", "cairn", "solstice", "ripple", "lumen", "cadence"
  ];

  var state = {
    theme: "dark",
    chimeEnabled: true,
    presetKey: "coined",
    title: PRESETS.coined ? PRESETS.coined.title : "Coined-Word Ballad",
    subtitle: PRESETS.coined ? PRESETS.coined.subtitle : "",
    rawText: PRESETS.coined ? PRESETS.coined.text : "",
    isMetered: true,
    tokens: [],
    analysis: null,
    currentIndex: 0,
    alpha: 1.75,
    lambda: 0.35,
    tauMax: 0.25,
    sweetSpot: 6.8,
    gamma: 0.45,
    isPlaying: false,
    playTimer: null,
    tapTimes: [],
    intervalsMs: [],
    liveHMeter: null,
    liveProsodicLock: 0.80,
    liveVoicePhi: null,
    liveF0Hz: null,
    micActive: false,
    audioCtx: null,
    analyser: null,
    mediaStream: null,
    rafId: null
  };

  function getEl(id) {
    return document.getElementById(id);
  }

  function safeReadTheme() {
    try {
      var saved = globalThis.localStorage ? globalThis.localStorage.getItem(THEME_STORAGE_KEY) : null;
      if (saved === "light" || saved === "dark") return saved;
    } catch (_err) {
      /* Safe in-memory fallback */
    }
    return "dark";
  }

  function safeWriteTheme(theme) {
    try {
      if (globalThis.localStorage) {
        globalThis.localStorage.setItem(THEME_STORAGE_KEY, theme);
      }
    } catch (_err) {
      /* Safe in-memory fallback */
    }
  }

  function applyTheme(theme) {
    state.theme = theme === "light" ? "light" : "dark";
    document.documentElement.dataset.theme = state.theme;
    safeWriteTheme(state.theme);
    var btn = getEl("themeToggle");
    if (btn) {
      btn.textContent = state.theme === "light" ? "Theme: Daylight Vellum" : "Theme: Dark Nocturnal";
      btn.setAttribute("aria-pressed", state.theme === "light" ? "true" : "false");
    }
    renderTraceCanvas();
    drawWaveFrame();
  }

  function getCssToken(name, fallback) {
    try {
      var val = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
      return val || fallback;
    } catch (_err) {
      return fallback;
    }
  }

  function ensureAudioContext() {
    if (state.audioCtx) return state.audioCtx;
    try {
      var Ctor = globalThis.AudioContext || globalThis.webkitAudioContext;
      if (!Ctor) return null;
      state.audioCtx = new Ctor();
      return state.audioCtx;
    } catch (_err) {
      return null;
    }
  }

  function playChime(isChill) {
    if (!state.chimeEnabled) return;
    try {
      var ctx = ensureAudioContext();
      if (!ctx) return;
      if (ctx.state === "suspended" && typeof ctx.resume === "function") {
        ctx.resume().catch(function () {});
      }
      var now = ctx.currentTime;
      var osc1 = ctx.createOscillator();
      var gain = ctx.createGain();
      osc1.type = "sine";
      osc1.frequency.setValueAtTime(isChill ? 528.0 : 293.66, now);
      gain.gain.setValueAtTime(0.0001, now);
      gain.gain.exponentialRampToValueAtTime(isChill ? 0.055 : 0.025, now + 0.015);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + (isChill ? 0.42 : 0.14));
      osc1.connect(gain);
      gain.connect(ctx.destination);
      osc1.start(now);
      osc1.stop(now + (isChill ? 0.45 : 0.16));

      if (isChill) {
        var osc2 = ctx.createOscillator();
        var gain2 = ctx.createGain();
        osc2.type = "triangle";
        osc2.frequency.setValueAtTime(792.0, now);
        gain2.gain.setValueAtTime(0.0001, now);
        gain2.gain.exponentialRampToValueAtTime(0.028, now + 0.02);
        gain2.gain.exponentialRampToValueAtTime(0.0001, now + 0.48);
        osc2.connect(gain2);
        gain2.connect(ctx.destination);
        osc2.start(now);
        osc2.stop(now + 0.50);
      }
    } catch (_err) {
      /* Headless or restricted audio environment: safe no-op */
    }
  }

  function evaluateStanza() {
    var opts = {
      tau: 0.02,
      tauHigh: 0.25,
      sStar: state.sweetSpot,
      lam: 1.0,
      gamma: state.gamma
    };
    if (state.liveHMeter !== null) {
      opts.overrideHMeter = state.isMetered ? state.liveHMeter : Math.min(0.85, state.liveHMeter + 0.22);
    } else if (!state.isMetered) {
      opts.overrideHMeter = 0.68;
    }
    if (state.liveVoicePhi !== null) {
      opts.overridePhiVoice = state.liveVoicePhi;
    }

    var report = KKT.scoreTextResonance(state.rawText, opts);
    state.analysis = report;

    var total = report.words.length;
    for (var i = 0; i < total; i++) {
      var w = report.words[i];
      var qLogits = new Array(w.p_curr.length);
      for (var j = 0; j < w.p_curr.length; j++) {
        qLogits[j] = Math.log(Math.max(w.p_curr[j], 1e-12));
      }
      var isCrystallize = Boolean(w.fast_map_crossover || (w.is_line_end && i + 2 >= total));
      var effTauMax = isCrystallize ? Math.max(state.tauMax, 0.50) : state.tauMax;
      var effLambda = isCrystallize ? Math.max(0.0, state.lambda * 0.5) : state.lambda;
      var bp = KKT.solveBandpassKKT(qLogits, state.alpha, effLambda, effTauMax, 0.08);
      w.phaseMode = isCrystallize ? "crystallize" : "diverge";
      w.bandpass = bp;
    }

    state.tokens = report.words;
    if (state.currentIndex >= state.tokens.length) {
      state.currentIndex = Math.max(0, state.tokens.length - 1);
    }
  }

  function clearStaircaseSvg() {
    getEl("valA0").textContent = "0";
    getEl("valATau").textContent = "0 (SM 0)";
    getEl("valKBand").textContent = "0.000";
    getEl("valLeak").textContent = "0.0%";

    var barsGroup = getEl("barsGroup");
    while (barsGroup.firstChild) {
      barsGroup.removeChild(barsGroup.firstChild);
    }
    var capLine = getEl("tauMaxLine");
    capLine.setAttribute("y1", "122");
    capLine.setAttribute("y2", "122");
    getEl("stairStar").setAttribute("d", "M 232 122 L 404 122");
    getEl("stairArea").setAttribute("d", "");
    getEl("stairSm").setAttribute("d", "M 232 122 L 404 122");
  }

  function renderStaircaseSvg(bp) {
    if (!bp) {
      clearStaircaseSvg();
      return;
    }
    getEl("valA0").textContent = String(bp.a0Support);
    getEl("valATau").textContent = bp.aTauMinStar + " (SM " + bp.aTauMinSoftmax + ")";
    getEl("valKBand").textContent = bp.kBandExact.toFixed(3);
    getEl("valLeak").textContent = "0.0% (SM " + (bp.softmaxTailLeak * 100).toFixed(1) + "%)";

    var barsGroup = getEl("barsGroup");
    while (barsGroup.firstChild) {
      barsGroup.removeChild(barsGroup.firstChild);
    }

    var yBase = 122;
    var plotH = 98;
    var maxP = Math.max(0.32, bp.safeTauMax * 1.15, bp.pSoftmax[0] || 0.3, bp.pStar[0] || 0.3);
    var pStarSorted = Array.from(bp.pStar).sort(function (a, b) { return b - a; });
    var pSmSorted = Array.from(bp.pSoftmax).sort(function (a, b) { return b - a; });
    var barCount = Math.min(10, pStarSorted.length);

    for (var i = 0; i < barCount; i++) {
      var bx = 34 + i * 16;
      var hSm = Math.min(plotH, (pSmSorted[i] / maxP) * plotH);
      var hSt = Math.min(plotH, (pStarSorted[i] / maxP) * plotH);

      var rectSm = document.createElementNS(SVG_NS, "rect");
      rectSm.setAttribute("x", String(bx));
      rectSm.setAttribute("y", (yBase - hSm).toFixed(1));
      rectSm.setAttribute("width", "5");
      rectSm.setAttribute("height", Math.max(1, hSm).toFixed(1));
      rectSm.setAttribute("rx", "1.5");
      rectSm.setAttribute("class", "svg-bar-softmax");
      barsGroup.appendChild(rectSm);

      var rectSt = document.createElementNS(SVG_NS, "rect");
      rectSt.setAttribute("x", String(bx + 5.5));
      rectSt.setAttribute("y", (yBase - hSt).toFixed(1));
      rectSt.setAttribute("width", "6.5");
      rectSt.setAttribute("height", Math.max(1, hSt).toFixed(1));
      rectSt.setAttribute("rx", "1.5");
      rectSt.setAttribute("class", pStarSorted[i] > bp.tauMin ? "svg-bar-star" : "svg-bar-star-sub");
      barsGroup.appendChild(rectSt);
    }

    var yCap = yBase - Math.min(plotH, (bp.safeTauMax / maxP) * plotH);
    var capLine = getEl("tauMaxLine");
    capLine.setAttribute("y1", yCap.toFixed(1));
    capLine.setAttribute("y2", yCap.toFixed(1));

    var sx0 = 232;
    var sxMax = 404;
    var maxCount = Math.max(6, bp.a0Support + 2);

    function buildStairPath(arr) {
      var nz = [];
      for (var j = 0; j < arr.length; j++) {
        if (arr[j] > 1e-4) nz.push(arr[j]);
      }
      nz.sort(function (a, b) { return a - b; });
      if (nz.length === 0) {
        return { line: "M " + sx0 + " " + yBase + " L " + sxMax + " " + yBase, area: "" };
      }
      var cnt = Math.min(maxCount, nz.length);
      var cy = yBase - (cnt / maxCount) * plotH;
      var d = "M " + sx0 + " " + cy.toFixed(1);
      for (var k = 0; k < nz.length; k++) {
        var tx = Math.min(sxMax, sx0 + (nz[k] / maxP) * (sxMax - sx0));
        d += " L " + tx.toFixed(1) + " " + cy.toFixed(1);
        cnt = Math.min(maxCount, nz.length - 1 - k);
        cy = yBase - (cnt / maxCount) * plotH;
        d += " L " + tx.toFixed(1) + " " + cy.toFixed(1);
      }
      d += " L " + sxMax + " " + yBase;
      return { line: d, area: "M " + sx0 + " " + yBase + " " + d.slice(2) + " Z" };
    }

    var pSt = buildStairPath(pStarSorted);
    var pSm = buildStairPath(pSmSorted);
    getEl("stairStar").setAttribute("d", pSt.line);
    getEl("stairArea").setAttribute("d", pSt.area);
    getEl("stairSm").setAttribute("d", pSm.line);
  }

  function renderTraceCanvas() {
    var canvas = getEl("traceCanvas");
    if (!canvas) return;
    var ctx = canvas.getContext("2d");
    if (!ctx) return;

    var w = canvas.clientWidth || 560;
    var h = canvas.clientHeight || 210;
    if (canvas.width !== w) canvas.width = w;
    if (canvas.height !== h) canvas.height = h;

    var bg = getCssToken("--bg-elevated", "#162033");
    var gridColor = getCssToken("--border-default", "#64748b");
    var textColor = getCssToken("--text-secondary", "#cbd5e1");
    var blue = getCssToken("--accent-blue", "#38bdf8");
    var purple = getCssToken("--accent-purple", "#c084fc");
    var amber = getCssToken("--accent-amber", "#fbbf24");

    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);

    var padL = 40;
    var padR = 16;
    var padT = 24;
    var padB = 28;
    var plotW = Math.max(40, w - padL - padR);
    var plotH = Math.max(40, h - padT - padB);

    ctx.strokeStyle = gridColor;
    ctx.globalAlpha = 0.35;
    ctx.lineWidth = 1;
    for (var g = 0; g <= 4; g++) {
      var gy = padT + (g / 4) * plotH;
      ctx.beginPath();
      ctx.moveTo(padL, gy);
      ctx.lineTo(padL + plotW, gy);
      ctx.stroke();
    }
    ctx.globalAlpha = 1.0;

    ctx.fillStyle = textColor;
    ctx.font = "11px ui-monospace, monospace";
    ctx.fillText("100", 6, padT + 4);
    ctx.fillText("50", 12, padT + plotH * 0.5 + 4);
    ctx.fillText("0", 18, padT + plotH + 4);

    // Legend
    ctx.fillStyle = blue;
    ctx.fillRect(padL, 8, 12, 3);
    ctx.fillStyle = textColor;
    ctx.fillText("R(w) 0-100", padL + 16, 13);

    ctx.fillStyle = purple;
    ctx.fillRect(padL + 106, 8, 12, 3);
    ctx.fillStyle = textColor;
    ctx.fillText("S_t (bits x8)", padL + 122, 13);

    ctx.fillStyle = amber;
    ctx.fillRect(padL + 228, 8, 12, 3);
    ctx.fillStyle = textColor;
    ctx.fillText("R_tau(w) scaled", padL + 244, 13);

    var tokens = state.tokens;
    var n = tokens.length;
    if (n === 0) {
      ctx.fillStyle = textColor;
      ctx.font = "12px ui-sans-serif, system-ui, sans-serif";
      ctx.fillText("No scorable tokens to plot.", padL + 12, padT + plotH * 0.5);
      return;
    }

    function xFor(idx) {
      if (n === 1) return padL + plotW * 0.5;
      return padL + (idx / (n - 1)) * plotW;
    }

    function yFor(val) {
      var clamped = Math.max(0, Math.min(100, val));
      return padT + plotH - (clamped / 100) * plotH;
    }

    var rTauMax = 1.0;
    for (var m = 0; m < n; m++) {
      if (tokens[m].r_tau > rTauMax) rTauMax = tokens[m].r_tau;
    }

    // Active index guide
    var actX = xFor(state.currentIndex);
    ctx.strokeStyle = amber;
    ctx.globalAlpha = 0.45;
    ctx.beginPath();
    ctx.moveTo(actX, padT);
    ctx.lineTo(actX, padT + plotH);
    ctx.stroke();
    ctx.globalAlpha = 1.0;

    // S_t dashed line
    ctx.strokeStyle = purple;
    ctx.lineWidth = 1.8;
    ctx.setLineDash([4, 3]);
    ctx.beginPath();
    for (var i = 0; i < n; i++) {
      var px = xFor(i);
      var py = yFor(tokens[i].surprisal * 8.0);
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.stroke();
    ctx.setLineDash([]);

    // R_tau(w) line
    ctx.strokeStyle = amber;
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    for (var j = 0; j < n; j++) {
      var rx = xFor(j);
      var ry = yFor((tokens[j].r_tau / rTauMax) * 90.0);
      if (j === 0) ctx.moveTo(rx, ry);
      else ctx.lineTo(rx, ry);
    }
    ctx.stroke();

    // R(w) 0-100 primary line
    ctx.strokeStyle = blue;
    ctx.lineWidth = 2.4;
    ctx.beginPath();
    for (var k = 0; k < n; k++) {
      var kx = xFor(k);
      var ky = yFor(tokens[k].r_w_100);
      if (k === 0) ctx.moveTo(kx, ky);
      else ctx.lineTo(kx, ky);
    }
    ctx.stroke();

    // Chill peak + active dots
    for (var c = 0; c < n; c++) {
      var cx = xFor(c);
      var cy = yFor(tokens[c].r_w_100);
      if (tokens[c].chill_peak || c === state.currentIndex) {
        ctx.fillStyle = tokens[c].chill_peak ? amber : blue;
        ctx.beginPath();
        ctx.arc(cx, cy, c === state.currentIndex ? 5 : 3.5, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

  function renderAll() {
    var stage = getEl("poemStage");
    getEl("poemHeaderTitle").textContent = state.title;
    getEl("presetSubtitle").textContent = state.subtitle || "Clean-room deterministic candidate field";

    while (stage.firstChild) {
      stage.removeChild(stage.firstChild);
    }

    var linesMap = new Map();
    for (var i = 0; i < state.tokens.length; i++) {
      var tok = state.tokens[i];
      if (!linesMap.has(tok.line_index)) linesMap.set(tok.line_index, []);
      linesMap.get(tok.line_index).push({ tok: tok, idx: i });
    }

    linesMap.forEach(function (items) {
      var row = document.createElement("div");
      row.className = "verse-line";
      for (var j = 0; j < items.length; j++) {
        (function (entry) {
          var t = entry.tok;
          var idx = entry.idx;
          var btn = document.createElement("button");
          btn.type = "button";
          var cls = "word-chip";
          if (idx <= state.currentIndex) {
            if (t.chill_peak) cls += " read-chill";
            else if (t.n400_regime === "sweet_spot_poetic_turn") cls += " read-novel";
            else if (t.r_w_100 >= 48) cls += " read-sweet";
            else cls += " read-normal";
          }
          if (idx === state.currentIndex) cls += " is-active";
          btn.className = cls;
          btn.textContent = t.word;
          btn.addEventListener("click", function () {
            state.currentIndex = idx;
            playChime(t.chill_peak);
            renderAll();
          });
          row.appendChild(btn);
        })(items[j]);
      }
      stage.appendChild(row);
    });

    var cur = state.tokens[state.currentIndex];
    if (!cur) {
      var emptyMsg = document.createElement("p");
      emptyMsg.className = "muted-note editorial-note";
      emptyMsg.textContent = "No scorable lexical tokens found. Enter words of verse to compute R(w), R_tau(w), and A_tau(p*).";
      stage.appendChild(emptyMsg);

      getEl("wordCounter").textContent = "Word 0 / 0";
      getEl("activeWordLabel").textContent = "-";
      getEl("chillBadge").hidden = true;
      getEl("phasePill").textContent = "Empty | No tokens";
      getEl("valSurprisal").textContent = "0.00b";
      getEl("valMeter").textContent = "0.00b";
      getEl("valResonance").textContent = "0.00";
      getEl("valRTau").textContent = "0.00";
      getEl("valLeap").textContent = "0";
      getEl("valCrossover").textContent = "Steady";
      getEl("valRegime").textContent = "none";
      getEl("chillSummary").textContent = "Chills: 0 | Crossovers: 0";
      getEl("anthologySummary").textContent = "Mean R(w): 0.00 | Mean R_100: 0.0 | Total R_tau(w): 0.00 (empty input)";
      clearStaircaseSvg();
      renderTraceCanvas();
      return;
    }

    getEl("wordCounter").textContent = "Word " + (state.currentIndex + 1) + " / " + state.tokens.length;
    getEl("activeWordLabel").textContent = cur.word;
    getEl("chillBadge").hidden = !cur.chill_peak;

    var bp = cur.bandpass;
    getEl("phasePill").textContent =
      (cur.phaseMode === "crystallize" ? "Crystallize" : "Diverge") +
      " | tau_max=" + bp.safeTauMax.toFixed(2);

    getEl("valSurprisal").textContent = cur.surprisal.toFixed(2) + "b";
    getEl("valMeter").textContent = cur.h_meter.toFixed(2) + "b";
    getEl("valResonance").textContent = cur.r_w.toFixed(2) + " (" + cur.r_w_100.toFixed(0) + ")";
    getEl("valRTau").textContent = cur.r_tau.toFixed(2);
    getEl("valLeap").textContent = cur.n400_leap + " (" + cur.n400_regime.replace(/_/g, " ") + ")";
    getEl("valCrossover").textContent = cur.fast_map_crossover
      ? "Crossover (+" + cur.crossover_gain + ")"
      : "Gain " + cur.crossover_gain;
    getEl("valRegime").textContent = cur.semantic_regime.replace(/_/g, " ");

    var chillsCount = 0;
    var crossCount = 0;
    for (var k = 0; k <= state.currentIndex; k++) {
      if (state.tokens[k].chill_peak) chillsCount++;
      if (state.tokens[k].fast_map_crossover) crossCount++;
    }
    getEl("chillSummary").textContent = "Chills: " + chillsCount + " | Crossovers: " + crossCount;

    if (state.analysis) {
      getEl("anthologySummary").textContent =
        "Mean R(w): " + state.analysis.r_mean.toFixed(2) +
        " | Mean R_100: " + state.analysis.r_mean_100.toFixed(1) +
        " | Total R_tau(w): " + state.analysis.r_tau_total.toFixed(2);
    }

    renderStaircaseSvg(bp);
    renderTraceCanvas();
  }

  function drawWaveFrame() {
    var canvas = getEl("waveCanvas");
    if (!canvas) return;
    var ctx = canvas.getContext("2d");
    if (!ctx) return;

    var w = canvas.clientWidth || 560;
    var h = canvas.clientHeight || 84;
    if (canvas.width !== w) canvas.width = w;
    if (canvas.height !== h) canvas.height = h;

    var bg = getCssToken("--bg-elevated", "#162033");
    var blue = getCssToken("--accent-blue", "#38bdf8");
    var emerald = getCssToken("--accent-emerald", "#6ee7b7");

    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);

    if (state.micActive && state.analyser && state.audioCtx) {
      var buf = new Float32Array(state.analyser.fftSize);
      state.analyser.getFloatTimeDomainData(buf);
      ctx.strokeStyle = emerald;
      ctx.lineWidth = 2;
      ctx.beginPath();
      for (var i = 0; i < buf.length; i += 4) {
        var x = (i / buf.length) * w;
        var y = h * 0.5 + buf[i] * h * 0.42;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();

      var yin = YIN.detectPitchYinJs(buf, state.audioCtx.sampleRate);
      state.liveF0Hz = yin.f0Hz;
      state.liveVoicePhi = Math.min(1.0, 0.25 + yin.rmsEnergy * 3.0);
      var hStr = state.liveHMeter !== null ? state.liveHMeter.toFixed(2) : "0.22";
      getEl("yinReadout").textContent =
        "F0: " + (yin.f0Hz !== null ? yin.f0Hz.toFixed(1) : "--") +
        " Hz | Clarity: " + Math.round(yin.clarity * 100) + "% | H_meter: " + hStr + "b";
    } else {
      var t = (typeof performance !== "undefined" ? performance.now() : Date.now()) * 0.004;
      ctx.strokeStyle = blue;
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      var amp = state.isPlaying ? 18 : 7;
      for (var k = 0; k <= 100; k++) {
        var u = k / 100;
        var yy = h * 0.5 + Math.sin(u * 18 - t * 2.0) * Math.sin(u * Math.PI) * amp;
        if (k === 0) ctx.moveTo(0, yy);
        else ctx.lineTo(u * w, yy);
      }
      ctx.stroke();
    }
  }

  function startWaveLoop() {
    function step() {
      drawWaveFrame();
      if (typeof globalThis.requestAnimationFrame === "function") {
        state.rafId = globalThis.requestAnimationFrame(step);
      }
    }
    if (typeof globalThis.requestAnimationFrame === "function") {
      state.rafId = globalThis.requestAnimationFrame(step);
    } else {
      drawWaveFrame();
    }
  }

  function doBeatTap() {
    var now = typeof performance !== "undefined" ? performance.now() : Date.now();
    state.tapTimes.push(now);
    if (state.tapTimes.length > 8) state.tapTimes.shift();
    if (state.tapTimes.length >= 2) {
      var intervals = [];
      for (var i = 1; i < state.tapTimes.length; i++) {
        intervals.push(state.tapTimes[i] - state.tapTimes[i - 1]);
      }
      state.intervalsMs = intervals;
      var ent = YIN.computeProsodicEntropyJs(intervals, 1.0);
      state.liveHMeter = ent.hMeterBits;
      state.liveProsodicLock = ent.prosodicLock;
      getEl("yinReadout").textContent =
        "F0: " + (state.liveF0Hz !== null ? state.liveF0Hz.toFixed(1) : "--") +
        " Hz | H_meter: " + ent.hMeterBits.toFixed(2) +
        "b | Lock: " + ent.prosodicLock.toFixed(2);
    }
    if (state.tokens.length > 0) {
      state.currentIndex = (state.currentIndex + 1) % state.tokens.length;
    }
    evaluateStanza();
    var cur = state.tokens[state.currentIndex];
    playChime(Boolean(cur && cur.chill_peak));
    renderAll();
  }

  function togglePacer() {
    var btn = getEl("btnPlay");
    if (state.isPlaying) {
      state.isPlaying = false;
      clearTimeout(state.playTimer);
      btn.textContent = "Start Pacer";
      return;
    }
    state.isPlaying = true;
    btn.textContent = "Pause Pacer";
    if (state.currentIndex >= state.tokens.length - 1) {
      state.currentIndex = 0;
    }
    function advance() {
      if (!state.isPlaying) return;
      var cur = state.tokens[state.currentIndex];
      playChime(Boolean(cur && cur.chill_peak));
      renderAll();
      if (state.currentIndex < state.tokens.length - 1) {
        state.currentIndex++;
        state.playTimer = setTimeout(advance, 520);
      } else {
        state.isPlaying = false;
        btn.textContent = "Start Pacer";
      }
    }
    advance();
  }

  function toggleMic() {
    var btn = getEl("btnMic");
    var note = getEl("micStatusNote");
    if (state.micActive) {
      state.micActive = false;
      if (state.mediaStream && typeof state.mediaStream.getTracks === "function") {
        state.mediaStream.getTracks().forEach(function (track) { track.stop(); });
      }
      btn.textContent = "Live Mic + YIN Pitch";
      note.textContent = "Mic stopped. Spacebar beat-tap remains active offline.";
      return;
    }

    if (!navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== "function") {
      note.textContent = "Microphone API unavailable here; using deterministic Spacebar beat-tap.";
      getEl("yinReadout").textContent = "Mic unavailable | H_meter: " +
        (state.liveHMeter !== null ? state.liveHMeter.toFixed(2) : "0.22") + "b";
      return;
    }

    navigator.mediaDevices.getUserMedia({ audio: true }).then(function (stream) {
      state.mediaStream = stream;
      var ctx = ensureAudioContext();
      if (!ctx) {
        note.textContent = "WebAudio unavailable; using Spacebar beat-tap.";
        return;
      }
      var src = ctx.createMediaStreamSource(stream);
      var analyser = ctx.createAnalyser();
      analyser.fftSize = 2048;
      src.connect(analyser);
      state.analyser = analyser;
      state.micActive = true;
      btn.textContent = "Stop Live Mic";
      note.textContent = "Live YIN F0 estimator active.";
    }).catch(function () {
      note.textContent = "Mic permission declined; using Spacebar beat-tap.";
      getEl("yinReadout").textContent = "Mic fallback | H_meter: " +
        (state.liveHMeter !== null ? state.liveHMeter.toFixed(2) : "0.22") + "b";
    });
  }

  function appendBandpassWord() {
    var last = state.tokens[state.tokens.length - 1];
    var lastTail = last ? KKT.rhymeTail(last.word) : "";
    var qVec = new Array(LEXICON_BANK.length);
    for (var i = 0; i < LEXICON_BANK.length; i++) {
      var cand = LEXICON_BANK[i];
      var digest = KKT.sha256Bytes(cand + ":" + state.tokens.length);
      var rhymeBonus = lastTail && KKT.rhymeTail(cand) === lastTail ? 1.15 : 0.0;
      qVec[i] = 2.6 + (digest[0] / 255.0) * 1.8 + rhymeBonus - i * 0.04;
    }
    var safeCap = Math.max(state.tauMax, 1.0 / LEXICON_BANK.length);
    var policy = KKT.solveCappedTsallis(qVec, state.alpha, state.lambda, safeCap);
    var supportIdxs = [];
    for (var k = 0; k < policy.probs.length; k++) {
      if (policy.probs[k] > 0.0) supportIdxs.push(k);
    }
    var pickIdx = supportIdxs.length > 0
      ? supportIdxs[state.tokens.length % supportIdxs.length]
      : 0;
    var chosenWord = LEXICON_BANK[pickIdx];
    state.rawText = state.rawText.trim() + " " + chosenWord;
    evaluateStanza();
    state.currentIndex = Math.max(0, state.tokens.length - 1);
    var cur = state.tokens[state.currentIndex];
    playChime(Boolean(cur && cur.chill_peak));
    renderAll();
  }

  function bindControls() {
    getEl("themeToggle").addEventListener("click", function () {
      applyTheme(state.theme === "dark" ? "light" : "dark");
    });

    getEl("btnChimeToggle").addEventListener("click", function () {
      state.chimeEnabled = !state.chimeEnabled;
      var btn = getEl("btnChimeToggle");
      btn.textContent = state.chimeEnabled ? "Chimes: On" : "Chimes: Off";
      btn.setAttribute("aria-pressed", state.chimeEnabled ? "true" : "false");
      if (state.chimeEnabled) playChime(false);
    });

    getEl("presetSelect").addEventListener("change", function (e) {
      var preset = PRESETS[e.target.value];
      if (!preset) return;
      state.presetKey = e.target.value;
      state.title = preset.title;
      state.subtitle = preset.subtitle;
      state.rawText = preset.text;
      state.isMetered = preset.isMetered;
      state.currentIndex = 0;
      evaluateStanza();
      renderAll();
    });

    getEl("btnPlay").addEventListener("click", togglePacer);
    getEl("btnTap").addEventListener("click", doBeatTap);
    getEl("btnMic").addEventListener("click", toggleMic);
    getEl("btnReset").addEventListener("click", function () {
      state.isPlaying = false;
      clearTimeout(state.playTimer);
      getEl("btnPlay").textContent = "Start Pacer";
      state.currentIndex = 0;
      state.tapTimes = [];
      state.intervalsMs = [];
      state.liveHMeter = null;
      getEl("yinReadout").textContent = "F0: -- Hz | H_meter: 0.22b | Lock: 0.80";
      evaluateStanza();
      renderAll();
    });

    getEl("btnLoadCustom").addEventListener("click", function () {
      var txt = getEl("customPoemInput").value.trim();
      if (!txt) return;
      state.title = "Custom Stanza Analysis";
      state.subtitle = "User stanza evaluated with clean-room R(w) and R_tau(w)";
      state.rawText = txt;
      state.isMetered = true;
      state.currentIndex = 0;
      evaluateStanza();
      renderAll();
    });

    getEl("btnSampleNext").addEventListener("click", appendBandpassWord);

    function bindSlider(inputId, labelId, stateKey, decimals, suffix) {
      var input = getEl(inputId);
      var lbl = getEl(labelId);
      input.addEventListener("input", function (e) {
        state[stateKey] = Number(e.target.value);
        lbl.textContent = state[stateKey].toFixed(decimals) + suffix;
        evaluateStanza();
        renderAll();
      });
    }

    bindSlider("rngAlpha", "lblAlpha", "alpha", 2, "");
    bindSlider("rngLambda", "lblLambda", "lambda", 2, "");
    bindSlider("rngTauMax", "lblTauMax", "tauMax", 2, "");
    bindSlider("rngSweet", "lblSweet", "sweetSpot", 1, "b");
    bindSlider("rngGamma", "lblGamma", "gamma", 2, "");

    globalThis.addEventListener("keydown", function (e) {
      var tag = e.target && e.target.tagName ? e.target.tagName.toLowerCase() : "";
      if (tag === "textarea" || tag === "input" || tag === "select") return;
      if (e.code === "Space") {
        e.preventDefault();
        doBeatTap();
      }
    });

    globalThis.addEventListener("resize", function () {
      renderTraceCanvas();
      drawWaveFrame();
    });
  }

  function init() {
    applyTheme(safeReadTheme());
    bindControls();
    evaluateStanza();
    renderAll();
    startWaveLoop();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
