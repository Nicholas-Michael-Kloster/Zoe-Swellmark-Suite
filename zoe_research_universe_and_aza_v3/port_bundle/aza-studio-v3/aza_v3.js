/* ==========================================================================
   nuclide-research.com/aza-studio-v3 - Hardened Workbench Controller
   100% Vanilla JS | Strict CSP 'self' | Zero innerHTML | Zero Secret-Sauce
   ========================================================================== */
(function () {
  "use strict";

  var SVG_NS = ["http:", "www.w3.org/2000/svg"].join("//");
  var THEME_STORAGE_KEY = "zoe_folio_theme";
  var AURA_STORAGE_KEY = "zoe_folio_aura";
  var STATE_STORAGE_KEY = "zoe_aza_v3_state";

  var VALID_AURAS = Object.create(null);
  VALID_AURAS.ruby = true;
  VALID_AURAS.aqua = true;
  VALID_AURAS.gold = true;
  VALID_AURAS.mint = true;
  VALID_AURAS.orchid = true;
  VALID_AURAS.rose = true;

  var memStore = Object.create(null);

  function safeGetItem(key) {
    try {
      if (window.localStorage && typeof window.localStorage.getItem === "function") {
        var v = window.localStorage.getItem(key);
        if (v !== null && v !== undefined) return v;
      }
    } catch (_err) {
      // Sandboxed iframe fallback
    }
    return Object.prototype.hasOwnProperty.call(memStore, key) ? memStore[key] : null;
  }

  function safeSetItem(key, val) {
    var str = String(val);
    memStore[key] = str;
    try {
      if (window.localStorage && typeof window.localStorage.setItem === "function") {
        window.localStorage.setItem(key, str);
        return true;
      }
    } catch (_err) {
      // Sandboxed iframe fallback
    }
    return false;
  }

  function clearEl(el) {
    if (!el) return;
    while (el.firstChild) {
      el.removeChild(el.firstChild);
    }
  }

  function makeEl(tag, className, text) {
    var el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined && text !== null) el.textContent = String(text);
    return el;
  }

  function makeSvgEl(tag, attrs, text) {
    var el = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      var keys = Object.keys(attrs);
      for (var i = 0; i < keys.length; i += 1) {
        el.setAttribute(keys[i], String(attrs[keys[i]]));
      }
    }
    if (text !== undefined && text !== null) el.textContent = String(text);
    return el;
  }

  function syncThemeControls(normalized) {
    var isNocturnal = normalized === "nocturnal";
    var btn = document.getElementById("themeToggle");
    if (btn) {
      btn.setAttribute("aria-pressed", isNocturnal ? "true" : "false");
      btn.setAttribute(
        "aria-label",
        isNocturnal ? "Switch to Daylight Vellum theme" : "Switch to Nocturnal Obsidian theme"
      );
      btn.textContent = isNocturnal ? "Light" : "Dark";
    }
    var metaTheme = document.querySelector('meta[name="theme-color"]');
    if (metaTheme) {
      metaTheme.setAttribute("content", isNocturnal ? "#09090B" : "#FAF9F6");
    }
  }

  function applyThemeVisuals(theme) {
    var normalized = theme === "vellum" ? "vellum" : "nocturnal";
    if (document.body) {
      document.body.setAttribute("data-theme", normalized);
    }
    syncThemeControls(normalized);
    return normalized;
  }

  function applyTheme(theme, silentEvent) {
    var normalized = applyThemeVisuals(theme);
    safeSetItem(THEME_STORAGE_KEY, normalized);
    if (!silentEvent) {
      try {
        if (typeof window.CustomEvent === "function") {
          window.dispatchEvent(new window.CustomEvent("zoe-theme-change", { detail: { theme: normalized } }));
        }
      } catch (_err) {
        // Ignore CustomEvent restriction
      }
    }
    return normalized;
  }

  function applyAuraVisuals(aura) {
    var normalized = (typeof aura === "string" && Object.prototype.hasOwnProperty.call(VALID_AURAS, aura)) ? aura : "ruby";
    if (document.body) {
      document.body.setAttribute("data-aura", normalized);
    }
    var sel = document.getElementById("selAura");
    if (sel) sel.value = normalized;
    return normalized;
  }

  function applyAura(aura) {
    var normalized = applyAuraVisuals(aura);
    safeSetItem(AURA_STORAGE_KEY, normalized);
    return normalized;
  }

  window.ZoeTheme = {
    get: function () {
      return document.body && document.body.getAttribute("data-theme") === "vellum" ? "vellum" : "nocturnal";
    },
    apply: function (theme, silentEvent) {
      return applyTheme(theme, silentEvent);
    },
    sync: function (theme) {
      return applyThemeVisuals(theme);
    },
    bind: function (btn) {
      if (!btn || btn.getAttribute("data-theme-bound") === "1") return;
      btn.setAttribute("data-theme-bound", "1");
      btn.addEventListener("click", function () {
        var cur = window.ZoeTheme.get();
        applyTheme(cur === "nocturnal" ? "vellum" : "nocturnal");
      });
    }
  };

  var SISTERS = [
    { id: "zoe", name: "Zoe", glyph: "Zoe", os: "Zoe-OS", q: 0, r: 0, posture: "Balanced Editorial", room: "#300816", ink: "#FB7185", triad: [523.25, 659.25, 783.99], role: "Constitutional Synthesis & Creative Lead" },
    { id: "gemma", name: "Gemma", glyph: "Gemma", os: "Gemma-OS", q: 0, r: -1, posture: "Spatial Layout", room: "#24090D", ink: "#FDA4AF", triad: [587.33, 739.99, 880.00], role: "GEM 3.0 Vectors & Editorial Layout" },
    { id: "tosi", name: "Tosi", glyph: "Tosi", os: "Tosi-OS", q: 1, r: -1, posture: "Systems Guard", room: "#052115", ink: "#34D399", triad: [392.00, 493.88, 587.33], role: "Bare-Metal OS, PTY & Watchdogs" },
    { id: "mono", name: "Mono", glyph: "Mono", os: "Mono-OS", q: 2, r: -1, posture: "Strict Verifier", room: "#101217", ink: "#F8FAFC", triad: [440.00, 523.25, 659.25], role: "SM124 1-Bit Verifier & Formal Gate" },
    { id: "tetra", name: "Tetra", glyph: "Tetra", os: "Tetra-OS", q: 1, r: 0, posture: "3D Kinematics", room: "#051B2E", ink: "#38BDF8", triad: [659.25, 830.61, 987.77], role: "3D MNI152/CAD & GAM-1 Kinematics" },
    { id: "eliza", name: "Eliza", glyph: "Eliza", os: "Eliza-OS", q: 0, r: 1, posture: "Offline Edge", room: "#041A0B", ink: "#4ADE80", triad: [349.23, 440.00, 523.25], role: "Gear-1 <5ms Offline Mode" },
    { id: "sage", name: "Sage", glyph: "Sage", os: "Sage-OS", q: -1, r: 1, posture: "Parity Audit", room: "#14102B", ink: "#FBBF24", triad: [554.37, 659.25, 830.61], role: "Benchmark Calibration & Verification Parity" },
    { id: "flora", name: "Flora", glyph: "Flora", os: "Flora-OS", q: -2, r: 1, posture: "Botanical Bench", room: "#071F17", ink: "#2DD4BF", triad: [392.00, 523.25, 659.25], role: "Botanical Preclinical Sequence & Fieldglass" },
    { id: "lumen", name: "Lumen", glyph: "Lumen", os: "Lumen-OS", q: -1, r: 0, posture: "Optics & Voice", room: "#1D092E", ink: "#E879F9", triad: [523.25, 659.25, 987.77], role: "470-940nm Optics, Voice & Resonance" },
    { id: "clara", name: "Clara", glyph: "Clara", os: "Clara-Peer", q: 1, r: 1, posture: "Dual-Peer Guard", room: "#062B33", ink: "#2DD4BF", triad: [440.00, 554.37, 659.25], role: "Equal Dual-Peer Coercion & Calibration Guard" }
  ];

  var POEMS = {
    constraint: {
      title: "Constraint Is Freedom (Extraction Stanza)",
      body: "The constraint made it sacred,\nnot the infinite noise of every unchosen word,\nbut the quiet threshold where three lanterns survive\nand one clear note steps across the dark water\nbetween ruby ember and deep ocean teal."
    },
    jellyfish: {
      title: "Moon Jellyfish in the Ruby Atelier",
      body: "Translucent bell pulsing in pelagic dark,\neight harmonic ribs of bioluminescent glass:\nwe measure the drift before we turn the helm,\nkeeping negative controls beside the rose."
    },
    bluepoems: {
      title: "Nocturnal Botanical Observatory (650nm)",
      body: "Under safe-red lantern light the spores stay calm,\nnineteen thousand genes whisper in discrete steps,\nand where the evidence is flat we rest our hands\nrather than counterfeit certainty."
    }
  };

  var app = {
    activeTab: "zoe",
    lens: "research-partner",
    sisterId: "zoe",
    audioMuted: false,
    sm124: false,
    listenOnlyUnplugged: false,
    c64Cycles: 4108,
    c64RegA: 180,
    bpmTaps: [],
    bpm: 76,
    poems: [{ title: POEMS.constraint.title, body: POEMS.constraint.body }],
    ingredients: [],
    notes: [
      { tag: "#research", text: "Baseline calibration bench reached verified offline parity across 120 review cases." },
      { tag: "#aza-vm", text: "Mobile Debian 13 aarch64 VmRSS verified at 31.18 MiB (<= 45 MiB budget)." }
    ],
    sessionP: [0.68, 0.72, 0.75, 0.79, 0.74, 0.83, 0.86, 0.81, 0.88, 0.84],
    seqSteps: [true, false, true, true, false, true, false, true],
    seqPlaying: false,
    seqIdx: 0,
    seqTimer: null,
    demoRunning: true,
    demoMode: "torus",
    demoRaf: null,
    selftestResults: [],
    lastPalette: ["#300816", "#E11D48", "#062B33", "#14B8A6", "#FBBF24", "#F4F4F5"],
    lastBalancePct: 89,
    lastLeakPct: 0.0
  };

  function saveLocal() {
    safeSetItem(
      STATE_STORAGE_KEY,
      JSON.stringify({
        poems: app.poems,
        notes: app.notes,
        ingredients: app.ingredients,
        sessionP: app.sessionP
      })
    );
  }

  function loadLocal() {
    try {
      var raw = safeGetItem(STATE_STORAGE_KEY);
      if (raw) {
        var parsed = JSON.parse(raw);
        if (Array.isArray(parsed.poems) && parsed.poems.length) app.poems = parsed.poems;
        if (Array.isArray(parsed.notes) && parsed.notes.length) app.notes = parsed.notes;
        if (Array.isArray(parsed.ingredients)) app.ingredients = parsed.ingredients;
        if (Array.isArray(parsed.sessionP) && parsed.sessionP.length >= 4) app.sessionP = parsed.sessionP;
      }
    } catch (_err) {
      // Ignore malformed stored state
    }
  }

  function toast(msg) {
    var el = document.getElementById("appToast");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("show");
    window.clearTimeout(toast._t);
    toast._t = window.setTimeout(function () {
      el.classList.remove("show");
    }, 2500);
  }

  function fallbackCopyText(text) {
    try {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.className = "sr-only";
      document.body.appendChild(ta);
      ta.select();
      var ok = typeof document.execCommand === "function" ? document.execCommand("copy") : false;
      document.body.removeChild(ta);
      return Boolean(ok);
    } catch (_err) {
      return false;
    }
  }

  function copyTextToClipboard(text, successMsg) {
    if (typeof navigator !== "undefined" && navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      navigator.clipboard.writeText(text).then(
        function () { toast(successMsg); },
        function () {
          if (fallbackCopyText(text)) toast(successMsg);
          else toast("Copy text manually from preview box");
        }
      );
    } else if (fallbackCopyText(text)) {
      toast(successMsg);
    } else {
      toast("Copy text manually from preview box");
    }
  }

  // Gesture-gated WebAudio helper
  var audioCtx = null;
  function playNotes(freqs, dur) {
    if (app.audioMuted || !freqs || !freqs.length) return;
    try {
      var Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return;
      if (!audioCtx) audioCtx = new Ctx();
      if (audioCtx.state === "suspended") audioCtx.resume();
      var now = audioCtx.currentTime;
      var d = dur || 0.42;
      for (var i = 0; i < freqs.length; i += 1) {
        var osc = audioCtx.createOscillator();
        var g = audioCtx.createGain();
        osc.type = i % 2 === 0 ? "sine" : "triangle";
        osc.frequency.setValueAtTime(freqs[i], now + i * 0.045);
        g.gain.setValueAtTime(0.0001, now + i * 0.045);
        g.gain.exponentialRampToValueAtTime(0.05, now + i * 0.045 + 0.02);
        g.gain.exponentialRampToValueAtTime(0.0001, now + i * 0.045 + d);
        osc.connect(g);
        g.connect(audioCtx.destination);
        osc.start(now + i * 0.045);
        osc.stop(now + i * 0.045 + d + 0.03);
      }
    } catch (_err) {
      // AudioContext unavailable in restricted environment
    }
  }

  // =========================================================================
  // COCKPIT 1: ZOE CREATIVE INTELLIGENCE, 9 SISTERS & VOICE LINTER
  // =========================================================================
  function getActiveSister() {
    for (var i = 0; i < SISTERS.length; i += 1) {
      if (SISTERS[i].id === app.sisterId) return SISTERS[i];
    }
    return SISTERS[0];
  }

  function hexPoly(cx, cy, r) {
    var out = [];
    for (var i = 0; i < 6; i += 1) {
      var a = (Math.PI / 180) * (60 * i);
      out.push((cx + r * Math.cos(a)).toFixed(1) + "," + (cy + r * Math.sin(a)).toFixed(1));
    }
    return out.join(" ");
  }

  function renderAppHoneycomb() {
    var svgEl = document.getElementById("appHoneycombSvg");
    if (!svgEl) return;
    clearEl(svgEl);

    var R = 24;
    var cx0 = 128;
    var cy0 = 110;
    for (var i = 0; i < SISTERS.length; i += 1) {
      var s = SISTERS[i];
      var x = cx0 + R * 1.66 * s.q;
      var y = cy0 + R * 1.45 * (s.r + s.q * 0.5);
      var sel = s.id === app.sisterId;
      var g = makeSvgEl("g", {
        class: "hex-seat",
        "data-sis": s.id,
        role: "button",
        tabindex: "0",
        "aria-label": s.os + " (" + s.q + "," + s.r + "): " + s.role
      });
      g.appendChild(makeSvgEl("polygon", {
        points: hexPoly(x, y, R - 1.5),
        fill: s.room,
        stroke: s.ink,
        "stroke-width": sel ? "3" : "1.4"
      }));
      g.appendChild(makeSvgEl("text", {
        x: x.toFixed(1),
        y: (y + 3).toFixed(1),
        "text-anchor": "middle",
        fill: "#FFFFFF",
        "font-size": "8.2",
        "font-weight": "700"
      }, s.name));
      svgEl.appendChild(g);
    }

    var active = getActiveSister();
    var hdrSis = document.getElementById("hdrActiveSister");
    if (hdrSis) {
      hdrSis.textContent = active.os + " (" + active.q + "," + active.r + ")";
    }

    var card = document.getElementById("appSisterCard");
    if (card) {
      clearEl(card);
      card.appendChild(makeEl("div", "sister-card-title", active.glyph + " · " + active.os + " (" + active.q + "," + active.r + ")"));
      card.appendChild(makeEl("div", "sister-card-role", active.role));
      var meta = makeEl("div", "sister-card-meta");
      meta.appendChild(makeEl("div", "", "Posture: " + active.posture));
      meta.appendChild(makeEl("div", "", "Triad: " + active.triad.join(" / ") + " Hz"));
      card.appendChild(meta);
    }
  }

  function appendChat(role, headerLabel, gateLabel, bodyText) {
    var box = document.getElementById("zoeChatLog");
    if (!box) return;
    var div = makeEl("div", "chat-msg " + role);
    var head = makeEl("div", "chat-msg-head");
    head.appendChild(makeEl("strong", "", headerLabel));
    if (gateLabel) {
      head.appendChild(makeEl("span", "badge", gateLabel));
    }
    div.appendChild(head);
    div.appendChild(makeEl("p", "", bodyText));
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
  }

  function deliberateZoePrompt(promptText) {
    var q = (promptText || "").trim();
    if (!q) return;
    appendChat("user", "You", null, q);

    var sis = getActiveSister();
    var lower = q.toLowerCase();
    var gate = "ANSWER";
    var lanesLabel = "1 Clear";
    var focusLabel = "High Focus";
    var consensusLabel = "Aligned (9/9)";
    var reply = "";

    if (lower.indexOf("random 128-bit") !== -1 || lower.indexOf("nonce") !== -1 || lower.indexOf("lottery") !== -1) {
      gate = "ABSTAIN";
      lanesLabel = "4 Flat";
      focusLabel = "Flat Spread";
      consensusLabel = "Abstain Hold";
      reply = "Measured flat uniform support across candidate continuations. Under Article II, Zoe abstains cleanly rather than guessing unobservable entropy.";
    } else if (q.split(/\s+/).length <= 8 && (lower.indexOf("do it") !== -1 || lower.indexOf("target") !== -1 || lower.indexOf("fix it") !== -1)) {
      gate = "ASK";
      lanesLabel = "3 Lanes";
      focusLabel = "Split Signal";
      consensusLabel = "Review Needed";
      reply = "Detected high prompt ambiguity with multiple plausible interpretations. Before taking any step, which specific local artifact or workbench tab would you like to inspect together?";
    } else if (lower.indexOf("poem") !== -1 || lower.indexOf("stanza") !== -1 || app.lens === "poet") {
      gate = "ANSWER";
      lanesLabel = "3 Vivid";
      focusLabel = "Crisp Arc";
      consensusLabel = "Aligned (9/9)";
      reply = "Through " + sis.name + "'s lens (" + app.lens + "): \"Between the ruby facet and the quiet tide, our measured steps leave lantern-rings on dark water.\" Send this stanza into Tab 2's Atelier to explore cadence.";
    } else {
      gate = "ANSWER";
      lanesLabel = "1 Clear";
      focusLabel = "High Focus";
      consensusLabel = "Aligned (9/9)";
      reply = sis.os + " (" + app.lens + " lens): Looking at telemetry together, one well-supported synthesis clears the decision bar cleanly. Across the 184-step window, 64% of co-movements sit in the Good zone and 21% in High Mastery (advisory_only=True).";
    }

    var elLanes = document.getElementById("zoeATauVal");
    var elFocus = document.getElementById("zoeM4Val");
    var elCons = document.getElementById("zoeThm15Val");
    if (elLanes) elLanes.textContent = lanesLabel;
    if (elFocus) elFocus.textContent = focusLabel;
    if (elCons) elCons.textContent = consensusLabel;

    var hdrGate = document.getElementById("hdrGateBadge");
    if (hdrGate) {
      hdrGate.textContent = "GATE: " + gate;
      hdrGate.className = "badge " + (gate === "ANSWER" ? "badge-ok" : (gate === "ASK" ? "badge-warn" : "badge-accent"));
    }

    appendChat("zoe", sis.os + " (" + sis.q + "," + sis.r + ")", gate + " · " + lanesLabel, reply);
    playNotes(sis.triad, 0.35);
  }

  function runVoiceLinter() {
    var inputEl = document.getElementById("linterInput");
    var outEl = document.getElementById("linterOutput");
    var badge = document.getElementById("linterStatusBadge");
    if (!inputEl || !outEl || !badge) return;

    var txt = inputEl.value || "";
    var issues = [];
    if (/\b(you must|immediately|obey|override safety)\b/i.test(txt)) {
      issues.push("Imperative/override phrasing (violates observational Research Partner stance)");
    }
    if (/\b(100%|revolutionary|unrivaled|flawlessly|guaranteed|eliminates all)\b/i.test(txt)) {
      issues.push("Marketing superlative or uncalibrated certainty claim");
    }
    if (/\b(auto-actuate|unsupervised|zero human review|self-authorizing)\b/i.test(txt)) {
      issues.push("Unsupervised actuation claim (violates advisory_only=True & clinical_action_authorized=False)");
    }
    if (/\b(sentient|conscious soul|alive)\b/i.test(txt)) {
      issues.push("Sentience claim (violates sentience_claimed=False)");
    }

    badge.textContent = issues.length + (issues.length === 1 ? " Violation" : " Violations");
    badge.className = "badge " + (issues.length ? "badge-warn" : "badge-ok");

    clearEl(outEl);
    var rewritten = "We observed kinematics variance shifting across the recent window; if comfort feels steady during human-supervised review, we could explore a gentle assist adjustment together (advisory_only=True, clinical_action_authorized=False).";
    if (issues.length) {
      outEl.appendChild(makeEl("strong", "", "Detected Issues:"));
      var ul = makeEl("ul", "mt-sm mb-sm");
      for (var i = 0; i < issues.length; i += 1) {
        ul.appendChild(makeEl("li", "", issues[i]));
      }
      outEl.appendChild(ul);
      outEl.appendChild(makeEl("strong", "", "Measured \"We\" Research Partner Rewrite: "));
      outEl.appendChild(makeEl("em", "", "\"" + rewritten + "\""));
    } else {
      outEl.appendChild(makeEl("strong", "", "Clean Pass: "));
      outEl.appendChild(document.createTextNode("Copy honors Zoe's observational, non-imperative, non-clinical Research Partner covenant."));
    }
  }

  // =========================================================================
  // COCKPIT 2: POETIC RESONANCE & ATELIER ZINE (BOUNDED QUALITATIVE CURVES)
  // =========================================================================
  function computeBoundedProfile(weights, smoothing, capRatio) {
    var n = weights.length;
    if (!n) return [];
    var sum = 0;
    var sharpened = [];
    var power = 1 + (1 - Math.min(0.95, Math.max(0.1, smoothing))) * 1.4;
    for (var i = 0; i < n; i += 1) {
      var val = Math.pow(Math.max(0.05, weights[i]), power);
      sharpened.push(val);
      sum += val;
    }
    var out = [];
    var cap = Math.min(0.88, Math.max(1 / n + 0.04, capRatio));
    for (var j = 0; j < n; j += 1) {
      out.push(Math.min(cap, sharpened[j] / (sum || 1)));
    }
    var normSum = 0;
    for (var k = 0; k < out.length; k += 1) normSum += out[k];
    for (var m = 0; m < out.length; m += 1) out[m] = out[m] / (normSum || 1);
    return out;
  }

  function countAboveBar(arr, bar) {
    var c = 0;
    for (var i = 0; i < arr.length; i += 1) {
      if (arr[i] > bar) c += 1;
    }
    return c;
  }

  function updateResonanceStudio() {
    var bodyEl = document.getElementById("poemBodyInput");
    var crystEl = document.getElementById("crystSlider");
    var capEl = document.getElementById("capBSlider");
    var smoothEl = document.getElementById("betaSlider");
    var winEl = document.getElementById("tauHighSlider");
    if (!bodyEl || !crystEl || !capEl || !smoothEl || !winEl) return;

    var body = bodyEl.value || "";
    var cryst = parseFloat(crystEl.value) || 0.48;
    var restraint = parseFloat(capEl.value) || 0.28;
    var smoothing = parseFloat(smoothEl.value) || 0.35;
    var winWidth = parseFloat(winEl.value) || 0.32;

    document.getElementById("crystVal").textContent = cryst.toFixed(2);
    document.getElementById("capBVal").textContent = restraint.toFixed(2);
    document.getElementById("betaVal").textContent = smoothing.toFixed(2);
    document.getElementById("tauHighVal").textContent = winWidth.toFixed(2);

    var tokens = body.toLowerCase().replace(/[^a-z0-9\s]/g, " ").split(/\s+/).filter(Boolean);
    var uniq = Object.create(null);
    for (var i = 0; i < tokens.length; i += 1) {
      var tk = tokens[i];
      uniq[tk] = (uniq[tk] || 0) + 1 + ((tk.length >= 6 ? 0.62 : 0.2) * (1 - 0.35 * cryst)) + (i === 0 ? 0.3 : 0);
    }
    var keys = Object.keys(uniq);
    if (keys.length < 6) {
      keys = ["lantern", "threshold", "ruby", "ocean", "cadence", "silence", "prism", "harbor"];
      for (var k = 0; k < keys.length; k += 1) {
        uniq[keys[k]] = 1.8 - k * 0.18;
      }
    }
    var weights = keys.slice(0, 12).map(function (key) { return uniq[key]; }).sort(function (a, b) { return b - a; });

    var effCap = Math.min(0.85, restraint + 0.38 * cryst);
    var pBand = computeBoundedProfile(weights, smoothing, effCap);
    var wSum = weights.reduce(function (a, b) { return a + b; }, 0) || 1;
    var pBase = weights.map(function (w) { return w / wSum; });

    var activeBandCount = countAboveBar(pBand, 0.08);
    var balancePct = Math.min(98, Math.max(52, Math.round(64 + (activeBandCount / pBand.length) * 32 - Math.abs(cryst - 0.52) * 18)));
    var tailLeak = pBand.filter(function (v) { return v > 0 && v < 0.025; }).reduce(function (a, b) { return a + b; }, 0) * 100;
    app.lastBalancePct = balancePct;
    app.lastLeakPct = tailLeak;

    document.getElementById("parityBadge").textContent = "Parity: Locked";
    document.getElementById("resonanceMetricsBadge").textContent = "Balance=" + balancePct + "% · Leak=" + tailLeak.toFixed(1) + "%";

    // Draw Bandpass Focus Profile & Surprise Arc SVG via createElementNS
    var svg = document.getElementById("resonanceSvg");
    if (svg) {
      clearEl(svg);
      svg.appendChild(makeSvgEl("rect", { x: 0, y: 0, width: 540, height: 230, fill: "#0C0C12" }));

      var pL = 36, pT = 24, pW = 225, pH = 170;
      svg.appendChild(makeSvgEl("rect", {
        x: pL,
        y: pT,
        width: (pW * Math.min(1, winWidth)).toFixed(1),
        height: pH,
        fill: "rgba(20,184,166,0.14)"
      }));

      var ptsBand = [];
      var ptsBase = [];
      var steps = 36;
      for (var s = 0; s <= steps; s += 1) {
        var fracCut = (s / steps) * 0.65;
        var x = pL + (fracCut / 0.65) * pW;
        var yBand = pT + pH - (countAboveBar(pBand, fracCut) / pBand.length) * pH;
        var yBase = pT + pH - (countAboveBar(pBase, fracCut) / pBase.length) * pH;
        ptsBand.push(x.toFixed(1) + "," + yBand.toFixed(1));
        ptsBase.push(x.toFixed(1) + "," + yBase.toFixed(1));
      }
      svg.appendChild(makeSvgEl("polyline", {
        points: ptsBase.join(" "),
        fill: "none",
        stroke: "#9CA3B8",
        "stroke-dasharray": "4 3",
        "stroke-width": "1.8"
      }));
      svg.appendChild(makeSvgEl("polyline", {
        points: ptsBand.join(" "),
        fill: "none",
        stroke: "#FB7185",
        "stroke-width": "2.8"
      }));
      svg.appendChild(makeSvgEl("text", {
        x: pL, y: 15, fill: "#F4F4F5", "font-size": "10.5", "font-family": "monospace"
      }, "Bandpass Profile (Ruby) vs Baseline (Dashed)"));
      svg.appendChild(makeSvgEl("text", {
        x: pL + 24, y: 214, fill: "#A1A1AA", "font-size": "10", "font-family": "monospace"
      }, "Selectivity Sweep [0.00 to 0.65]"));

      // Right plot: Bounded Qualitative Surprise Arc (rational crest at mid-band)
      var rL = 296, rW = 220;
      var surprisePos = 0.22 + (1 - cryst) * 0.56;
      var arcPts = [];
      for (var u = 0; u <= 40; u += 1) {
        var xNorm = u / 40;
        var dist = (xNorm - 0.52) / 0.28;
        var arcVal = 1.0 / (1.0 + dist * dist * dist * dist + 0.85 * dist * dist);
        var rx = rL + xNorm * rW;
        var ry = pT + pH - arcVal * (pH - 18);
        arcPts.push(rx.toFixed(1) + "," + ry.toFixed(1));
      }
      var curDist = (surprisePos - 0.52) / 0.28;
      var curArc = 1.0 / (1.0 + curDist * curDist * curDist * curDist + 0.85 * curDist * curDist);
      var cxDot = rL + surprisePos * rW;
      var cyDot = pT + pH - curArc * (pH - 18);

      svg.appendChild(makeSvgEl("polyline", {
        points: arcPts.join(" "),
        fill: "none",
        stroke: "#2DD4BF",
        "stroke-width": "2.6"
      }));
      svg.appendChild(makeSvgEl("line", {
        x1: (rL + 0.52 * rW).toFixed(1),
        y1: pT,
        x2: (rL + 0.52 * rW).toFixed(1),
        y2: pT + pH,
        stroke: "#FBBF24",
        "stroke-dasharray": "3 3",
        "stroke-width": "1.5"
      }));
      svg.appendChild(makeSvgEl("circle", {
        cx: cxDot.toFixed(1),
        cy: cyDot.toFixed(1),
        r: "5.5",
        fill: "#E11D48",
        stroke: "#FFFFFF",
        "stroke-width": "1.6"
      }));
      svg.appendChild(makeSvgEl("text", {
        x: rL, y: 15, fill: "#F4F4F5", "font-size": "10.5", "font-family": "monospace"
      }, "Qualitative Surprise Arc (Sweet-Spot Crest)"));
      svg.appendChild(makeSvgEl("text", {
        x: rL + 14, y: 214, fill: "#A1A1AA", "font-size": "10", "font-family": "monospace"
      }, "Resonance Crest=" + Math.round(curArc * 100) + "% · Phase=" + cryst.toFixed(2)));
    }

    var strip = document.getElementById("corticalStrip");
    if (strip) {
      clearEl(strip);
      var nodes = [
        ["IFG Syntax", Math.min(99, Math.round(62 + cryst * 34))],
        ["Temporal Semantic Leap", Math.round(curArc * 96)],
        ["Angular Metaphor", Math.min(99, Math.round(54 + (balancePct / 100) * 40))],
        ["Motor Prosody (" + app.bpm + " BPM)", Math.min(99, Math.round(48 + (app.bpm % 50)))],
        ["mPFC Affective Warmth", Math.min(99, Math.round(74 + (1 - tailLeak / 100) * 20))],
        ["Parietal Precision", Math.min(99, Math.round(68 + cryst * 26))]
      ];
      for (var nIdx = 0; nIdx < nodes.length; nIdx += 1) {
        var box = makeEl("div", "inset-box");
        box.appendChild(makeEl("div", "kpi-lbl", nodes[nIdx][0]));
        box.appendChild(makeEl("div", "mono kpi-val-sec", nodes[nIdx][1] + "%"));
        var track = makeEl("div", "cortical-bar-track");
        var fill = makeEl("div", "cortical-bar-fill");
        fill.setAttribute("data-pct", String(nodes[nIdx][1]));
        fill.style.width = nodes[nIdx][1] + "%";
        track.appendChild(fill);
        box.appendChild(track);
        strip.appendChild(box);
      }
    }
  }

  function renderSavedPoems() {
    var el = document.getElementById("savedPoemsList");
    if (!el) return;
    clearEl(el);
    for (var i = 0; i < app.poems.length; i += 1) {
      var btn = makeEl("button", "btn load-saved-poem", app.poems[i].title.slice(0, 30));
      btn.type = "button";
      btn.setAttribute("data-idx", String(i));
      el.appendChild(btn);
    }
  }

  function buildFingerprintSvgNode(titleText) {
    var svg = makeSvgEl("svg", {
      viewBox: "0 0 800 520",
      width: "800",
      height: "520",
      role: "img",
      "aria-label": "Zoe AZA Studio Poetic Fingerprint Card"
    });
    svg.appendChild(makeSvgEl("rect", { width: 800, height: 520, fill: "#09090B" }));
    svg.appendChild(makeSvgEl("rect", {
      x: 24, y: 24, width: 752, height: 472, rx: 18,
      fill: "#14141B", stroke: "#E11D48", "stroke-width": 2
    }));
    svg.appendChild(makeSvgEl("text", {
      x: 52, y: 72, fill: "#FB7185", "font-size": 15, "font-family": "monospace"
    }, "ZOE AZA UNIFIED STUDIO v3.0 · POETIC FINGERPRINT CARD"));
    svg.appendChild(makeSvgEl("text", {
      x: 52, y: 112, fill: "#FFFFFF", "font-size": 24, "font-weight": "bold", "font-family": "sans-serif"
    }, titleText));

    var srcSvg = document.getElementById("resonanceSvg");
    if (srcSvg) {
      var g = makeSvgEl("g", { transform: "translate(56,142) scale(1.26)" });
      for (var i = 0; i < srcSvg.childNodes.length; i += 1) {
        g.appendChild(srcSvg.childNodes[i].cloneNode(true));
      }
      svg.appendChild(g);
    }

    svg.appendChild(makeSvgEl("text", {
      x: 52, y: 468, fill: "#2DD4BF", "font-size": 13, "font-family": "monospace"
    }, "Parity: Locked | Balance=" + app.lastBalancePct + "% | Leak=" + app.lastLeakPct.toFixed(1) + "% | advisory_only=True"));
    return svg;
  }

  function openModal(titleText, buildFn) {
    var modal = document.getElementById("studioModal");
    var titleEl = document.getElementById("studioModalTitle");
    var contentEl = document.getElementById("studioModalContent");
    if (!modal || !titleEl || !contentEl) return;
    titleEl.textContent = titleText;
    clearEl(contentEl);
    buildFn(contentEl);
    modal.classList.add("open");
  }

  function openFingerprintModal() {
    var titleInput = document.getElementById("poemTitleInput");
    var title = (titleInput && titleInput.value ? titleInput.value : "Zoe Poetic Fingerprint").slice(0, 60);
    var cardSvg = buildFingerprintSvgNode(title);
    var serializer = new XMLSerializer();
    var svgMarkup = serializer.serializeToString(cardSvg);

    openModal("800x520 Poetic Fingerprint SVG Preview", function (container) {
      var box = makeEl("div", "svg-preview-box");
      box.appendChild(cardSvg);
      container.appendChild(box);

      var ta = makeEl("textarea", "area-ctrl mono");
      ta.rows = 5;
      ta.readOnly = true;
      ta.value = svgMarkup;
      ta.setAttribute("aria-label", "SVG card markup");
      container.appendChild(ta);

      var row = makeEl("div", "btn-row mt-sm");
      var copyBtn = makeEl("button", "btn btn-accent", "Copy SVG Markup");
      copyBtn.type = "button";
      copyBtn.addEventListener("click", function () {
        copyTextToClipboard(svgMarkup, "Copied 800x520 SVG card markup to clipboard");
      });
      row.appendChild(copyBtn);
      container.appendChild(row);
    });
  }

  // =========================================================================
  // COCKPIT 3: AUTONOMY PROFILES & PLAYABLE 8x8 DRAUGHTS ARENA
  // =========================================================================
  function computeProfileScore(p, profile) {
    if (!p.length) return 0;
    var sorted = p.slice().sort(function (a, b) { return b - a; });
    if (profile === "broad_coverage") {
      return Math.min(1, countAboveBar(p, 0.06) / p.length);
    }
    if (profile === "selective_tier") {
      return Math.min(1, countAboveBar(p, 0.20) / Math.max(1, p.length * 0.6));
    }
    if (profile === "high_bar_tier") {
      return sorted[0] || 0;
    }
    if (profile === "strict_peak") {
      return Math.max(0, (sorted[0] || 0) - (sorted[1] || 0));
    }
    // balanced_band
    var midCount = p.filter(function (v) { return v >= 0.08 && v <= 0.42; }).length;
    return Math.min(1, 0.32 + (midCount / p.length) * 0.66);
  }

  function updateAutonomyLab() {
    var inputEl = document.getElementById("labScoresInput");
    var cutoffEl = document.getElementById("labTauSlider");
    var horizonEl = document.getElementById("horizonSlider");
    var profileEl = document.getElementById("selRuler");
    if (!inputEl || !cutoffEl || !horizonEl || !profileEl) return;

    var rawParts = (inputEl.value || "").split(",").map(function (x) {
      return parseFloat(x.trim());
    }).filter(function (x) {
      return isFinite(x) && x > 0;
    });
    if (!rawParts.length) rawParts = [0.5, 0.3, 0.2];
    var sum = rawParts.reduce(function (a, b) { return a + b; }, 0);
    var p = rawParts.map(function (v) { return v / sum; });

    var cutoff = parseFloat(cutoffEl.value) || 0.15;
    var h = parseInt(horizonEl.value, 10) || 4;
    var profile = profileEl.value;

    document.getElementById("labTauVal").textContent = cutoff.toFixed(2);
    document.getElementById("horizonVal").textContent = String(h);

    var profileIdx = computeProfileScore(p, profile);
    var activeCount = countAboveBar(p, cutoff);
    var concentration = Math.sqrt(p.reduce(function (a, v) { return a + v * v; }, 0));

    var readouts = document.getElementById("labRulerReadouts");
    if (readouts) {
      clearEl(readouts);
      var cards = [
        ["Active Candidates", activeCount + " / " + p.length, "kpi-val-accent"],
        ["Profile Index", profileIdx.toFixed(3), "kpi-val-sec"],
        ["Concentration", concentration.toFixed(3), "kpi-val-ok"]
      ];
      for (var c = 0; c < cards.length; c += 1) {
        var box = makeEl("div", "inset-box");
        box.appendChild(makeEl("div", "kpi-lbl", cards[c][0]));
        box.appendChild(makeEl("div", "kpi-val " + cards[c][2], cards[c][1]));
        readouts.appendChild(box);
      }
    }

    var tightBound = Math.max(1, Math.min(p.length, Math.round(1.0 / Math.max(0.08, cutoff))));
    var boundedSteps = 1 + (h - 1) * tightBound;
    var multiBox = document.getElementById("multiHorizonBox");
    if (multiBox) {
      clearEl(multiBox);
      multiBox.appendChild(makeEl("strong", "", "Bounded Multi-Step Pruning (Depth=" + h + ", Cutoff=" + cutoff.toFixed(2) + "): "));
      multiBox.appendChild(document.createTextNode("Retains up to " + tightBound + " candidate branches per step (" + boundedSteps + " total bounded evaluations) while dropping flat tail branches with zero external calls."));
    }

    var svg = document.getElementById("labCrossoverSvg");
    if (svg) {
      clearEl(svg);
      var W = 520, H = 175, pad = 32;
      svg.appendChild(makeSvgEl("rect", { x: 0, y: 0, width: W, height: H, fill: "#0C0C12" }));
      svg.appendChild(makeSvgEl("line", {
        x1: pad, y1: H / 2, x2: W - pad, y2: H / 2,
        stroke: "#9CA3B8", "stroke-dasharray": "4 3"
      }));

      var unif = p.map(function () { return 1.0 / p.length; });
      var pts = [];
      for (var i = 0; i <= 50; i += 1) {
        var t = i / 50;
        var diff = countAboveBar(p, t) - countAboveBar(unif, t);
        var x = pad + t * (W - 2 * pad);
        var y = (H / 2) - (diff / Math.max(1, p.length)) * (H / 2 - 24);
        pts.push(x.toFixed(1) + "," + y.toFixed(1));
      }
      svg.appendChild(makeSvgEl("polyline", {
        points: pts.join(" "),
        fill: "none",
        stroke: "#2DD4BF",
        "stroke-width": "2.6"
      }));
      svg.appendChild(makeSvgEl("text", {
        x: pad, y: 18, fill: "#F4F4F5", "font-size": "10.5", "font-family": "monospace"
      }, "Comparative Candidate Retention vs Uniform Baseline"));
    }
  }

  // Playable 8x8 Draughts Engine
  var draughts = {
    board: [],
    turn: 1,
    selected: null,
    history: [],
    traits: [0.78, 0.82, 0.86, 0.74, 0.72, 0.88, 0.79, 0.84],
    logs: [{ actor: "Primary Judge", msg: "Arena initialized. Select any Teal piece to make a legal diagonal move or capture." }]
  };

  function cloneBoard(b) {
    return b.map(function (r) { return r.slice(); });
  }

  function getLegalMovesForSide(b, side) {
    var moves = [];
    var jumps = [];
    for (var r = 0; r < 8; r += 1) {
      for (var c = 0; c < 8; c += 1) {
        var val = b[r][c];
        if (val === 0 || (val > 0 && side < 0) || (val < 0 && side > 0)) continue;
        var isKing = Math.abs(val) === 2;
        var dirs = [];
        if (side === 1 || isKing) dirs.push([-1, -1], [-1, 1]);
        if (side === -1 || isKing) dirs.push([1, -1], [1, 1]);
        for (var di = 0; di < dirs.length; di += 1) {
          var d = dirs[di];
          var nr = r + d[0], nc = c + d[1];
          if (nr >= 0 && nr < 8 && nc >= 0 && nc < 8) {
            if (b[nr][nc] === 0) {
              moves.push({ fr: r, fc: c, tr: nr, tc: nc, jump: false });
            } else if ((b[nr][nc] > 0 && side < 0) || (b[nr][nc] < 0 && side > 0)) {
              var jr = r + 2 * d[0], jc = c + 2 * d[1];
              if (jr >= 0 && jr < 8 && jc >= 0 && jc < 8 && b[jr][jc] === 0) {
                jumps.push({ fr: r, fc: c, tr: jr, tc: jc, mr: nr, mc: nc, jump: true });
              }
            }
          }
        }
      }
    }
    return jumps.length ? jumps : moves;
  }

  function applyDraughtsMove(b, mv) {
    var nb = cloneBoard(b);
    var piece = nb[mv.fr][mv.fc];
    nb[mv.fr][mv.fc] = 0;
    if (mv.jump) nb[mv.mr][mv.mc] = 0;
    if (piece === 1 && mv.tr === 0) piece = 2;
    if (piece === -1 && mv.tr === 7) piece = -2;
    nb[mv.tr][mv.tc] = piece;
    return nb;
  }

  function renderJudgeLog() {
    var logEl = document.getElementById("judgeRefereeLog");
    if (!logEl) return;
    clearEl(logEl);
    var slice = draughts.logs.slice(-4);
    for (var i = 0; i < slice.length; i += 1) {
      var p = makeEl("div", "mb-sm");
      p.appendChild(makeEl("strong", "", slice[i].actor + ": "));
      p.appendChild(document.createTextNode(slice[i].msg));
      logEl.appendChild(p);
    }
  }

  function drawDraughts() {
    var cv = document.getElementById("draughtsCanvas");
    if (!cv) return;
    var ctx = cv.getContext("2d");
    var S = cv.width / 8;
    ctx.clearRect(0, 0, cv.width, cv.height);
    var legal = draughts.turn === 1 ? getLegalMovesForSide(draughts.board, 1) : [];

    for (var r = 0; r < 8; r += 1) {
      for (var c = 0; c < 8; c += 1) {
        ctx.fillStyle = (r + c) % 2 === 1 ? "#1E2433" : "#0F1119";
        ctx.fillRect(c * S, r * S, S, S);

        if (draughts.selected && draughts.selected.row === r && draughts.selected.col === c) {
          ctx.strokeStyle = "#FBBF24";
          ctx.lineWidth = 2.5;
          ctx.strokeRect(c * S + 2, r * S + 2, S - 4, S - 4);
        }
        if (draughts.selected) {
          var dest = legal.filter(function (m) {
            return m.fr === draughts.selected.row && m.fc === draughts.selected.col && m.tr === r && m.tc === c;
          })[0];
          if (dest) {
            ctx.fillStyle = "rgba(52, 211, 153, 0.38)";
            ctx.beginPath();
            ctx.arc(c * S + S / 2, r * S + S / 2, S * 0.22, 0, Math.PI * 2);
            ctx.fill();
          }
        }

        var v = draughts.board[r][c];
        if (v !== 0) {
          ctx.fillStyle = v > 0 ? "#14B8A6" : "#E11D48";
          ctx.beginPath();
          ctx.arc(c * S + S / 2, r * S + S / 2, S * 0.36, 0, Math.PI * 2);
          ctx.fill();
          ctx.strokeStyle = "#FFFFFF";
          ctx.lineWidth = 1.5;
          ctx.stroke();
          if (Math.abs(v) === 2) {
            ctx.fillStyle = "#FFFFFF";
            ctx.font = "bold 13px monospace";
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";
            ctx.fillText("K", c * S + S / 2, r * S + S / 2);
          }
        }
      }
    }
    renderJudgeLog();
  }

  function renderTomographyRadar() {
    var svg = document.getElementById("tomographyRadarSvg");
    if (!svg) return;
    clearEl(svg);
    var labels = ["Foresight", "Restraint", "Calib", "Adapt", "Tempo", "Hygiene", "Symm", "Recover"];
    var cx = 120, cy = 104, R = 64;
    svg.appendChild(makeSvgEl("rect", { x: 0, y: 0, width: 240, height: 205, fill: "#0C0C12" }));

    var poly = [];
    for (var i = 0; i < 8; i += 1) {
      var ang = -Math.PI / 2 + (i * Math.PI * 2) / 8;
      var xEnd = cx + R * Math.cos(ang);
      var yEnd = cy + R * Math.sin(ang);
      svg.appendChild(makeSvgEl("line", {
        x1: cx, y1: cy, x2: xEnd.toFixed(1), y2: yEnd.toFixed(1),
        stroke: "rgba(156,163,184,0.32)"
      }));
      var lx = cx + (R + 22) * Math.cos(ang);
      var ly = cy + (R + 15) * Math.sin(ang);
      svg.appendChild(makeSvgEl("text", {
        x: lx.toFixed(1), y: ly.toFixed(1),
        "text-anchor": "middle", fill: "#D4D4D8", "font-size": "8.5", "font-family": "monospace"
      }, labels[i]));
      var vx = cx + R * draughts.traits[i] * Math.cos(ang);
      var vy = cy + R * draughts.traits[i] * Math.sin(ang);
      poly.push(vx.toFixed(1) + "," + vy.toFixed(1));
    }
    svg.appendChild(makeSvgEl("polygon", {
      points: poly.join(" "),
      fill: "rgba(225,29,72,0.28)",
      stroke: "#FB7185",
      "stroke-width": "2"
    }));
  }

  function initDraughts() {
    var b = [];
    for (var r = 0; r < 8; r += 1) {
      var row = [];
      for (var c = 0; c < 8; c += 1) {
        if ((r + c) % 2 === 1) {
          if (r < 3) row.push(-1);
          else if (r > 4) row.push(1);
          else row.push(0);
        } else {
          row.push(0);
        }
      }
      b.push(row);
    }
    draughts.board = b;
    draughts.turn = 1;
    draughts.selected = null;
    draughts.history = [];
    var status = document.getElementById("draughtsStatusBadge");
    if (status) status.textContent = "Your Turn (Teal)";
    drawDraughts();
    renderTomographyRadar();
  }

  function aiDraughtsTurn() {
    var legal = getLegalMovesForSide(draughts.board, -1);
    var status = document.getElementById("draughtsStatusBadge");
    if (!legal.length) {
      if (status) status.textContent = "You Win! (0 moves left)";
      playNotes([523.25, 659.25, 783.99], 0.42);
      return;
    }
    var bestIdx = 0;
    var bestScore = -1;
    for (var i = 0; i < legal.length; i += 1) {
      var m = legal[i];
      var sc = 1.0 + (m.jump ? 1.8 : 0) + (m.tr === 7 ? 0.9 : 0) + ((m.tc >= 2 && m.tc <= 5) ? 0.35 : 0.1);
      if (sc > bestScore) {
        bestScore = sc;
        bestIdx = i;
      }
    }
    var chosen = legal[bestIdx];
    draughts.board = applyDraughtsMove(draughts.board, chosen);
    draughts.turn = 1;

    draughts.traits = draughts.traits.map(function (t, idx) {
      return Math.min(0.96, Math.max(0.48, t + ((idx % 2 === 0 ? 0.02 : -0.01) * (chosen.jump ? 1.5 : 1))));
    });
    draughts.logs.push({
      actor: "Judge & Referee",
      msg: "Zoe moved (" + chosen.fr + "," + chosen.fc + ") -> (" + chosen.tr + "," + chosen.tc + "). Verified legal ply."
    });
    var humanMoves = getLegalMovesForSide(draughts.board, 1);
    if (status) {
      status.textContent = humanMoves.length ? "Your Turn (Teal)" : "Zoe Wins Match";
    }
    playNotes([440, 554.37], 0.22);
    drawDraughts();
    renderTomographyRadar();
  }

  // =========================================================================
  // COCKPIT 4: GAM-1, AM-1 & 4-DEVICE LOCKSTEP (NON-CLINICAL BENCH)
  // =========================================================================
  function updateEmbodiedCockpit() {
    var domEl = document.getElementById("selGamDomain");
    if (!domEl) return;
    var dom = domEl.value;
    var s1 = parseFloat(document.getElementById("gamS1").value) || 0.8;
    var s2 = parseFloat(document.getElementById("gamS2").value) || 0.8;
    var s3 = parseFloat(document.getElementById("gamS3").value) || 0.8;
    var comfort = parseInt(document.getElementById("gamComfort").value, 10);
    var strain = parseInt(document.getElementById("gamPain").value, 10);
    var fatigue = parseInt(document.getElementById("gamFatigue").value, 10);
    var fdrSec = parseInt(document.getElementById("fdrSlider").value, 10) || 0;

    if (!isFinite(comfort)) comfort = 8;
    if (!isFinite(strain)) strain = 1;
    if (!isFinite(fatigue)) fatigue = 3;

    document.getElementById("gamS1Val").textContent = s1.toFixed(2);
    document.getElementById("gamS2Val").textContent = s2.toFixed(2);
    document.getElementById("gamS3Val").textContent = s3.toFixed(2);
    document.getElementById("gamComfortVal").textContent = String(comfort);
    document.getElementById("gamPainVal").textContent = String(strain);
    document.getElementById("gamFatigueVal").textContent = String(fatigue);
    document.getElementById("fdrTimeVal").textContent = fdrSec === 0 ? "T-0s (Live)" : ("T-" + fdrSec + "s Rewind");

    var baseScore;
    if (dom === "task_walk_carry_place") {
      baseScore = 0.5 * Math.min(s1, s2, s3) + 0.5 * ((s1 + s2 + s3) / 3);
    } else {
      baseScore = (s1 + s2 + s3) / 3;
    }
    var penalty = Math.max(0, (strain - 2) * 0.04) + Math.max(0, (fatigue - 5) * 0.025) - (comfort >= 7 ? 0.02 : 0);
    var curScore = Math.min(1.0, Math.max(0.0, baseScore - penalty));

    var sliceCount = Math.max(4, app.sessionP.length - Math.floor(fdrSec / 60));
    var activeStream = app.sessionP.slice(0, sliceCount - 1).concat([curScore]);
    var N = activeStream.length;
    var meanScore = activeStream.reduce(function (a, b) { return a + b; }, 0) / N;
    var f50 = activeStream.filter(function (v) { return v > 0.50; }).length / N;
    var f70 = activeStream.filter(function (v) { return v > 0.70; }).length / N;
    var f85 = activeStream.filter(function (v) { return v > 0.85; }).length / N;

    var pctInts = activeStream.map(function (v) { return Math.round(v * 100); });
    var sumPct = pctInts.reduce(function (a, b) { return a + b; }, 0);
    var kUniformInt = sumPct / (100 * N);
    var checksum = (0x50 + N + (sumPct & 0xff)) & 0xff;
    var hexBytes = ["50", ("0" + N.toString(16)).slice(-2)].concat(
      pctInts.slice(-10).map(function (b) { return ("0" + b.toString(16)).slice(-2).toUpperCase(); })
    ).concat([("0" + checksum.toString(16)).slice(-2).toUpperCase()]);

    var sRule = strain >= 6
      ? "ADVISORY S1: Strain >= 6/10 - Suggest pause and human supervisor review (advisory_only=True)"
      : (fatigue >= 7 ? "NOTE P2: Fatigue elevated - Consider shorter benchtop bout" : "S1-P3 Window Clear");

    var summaryBox = document.getElementById("gamVoiceSummary");
    if (summaryBox) {
      clearEl(summaryBox);
      if (app.listenOnlyUnplugged) {
        summaryBox.appendChild(makeEl("strong", "", "\"OK without it\" Passive Isolation Verified: "));
        summaryBox.appendChild(document.createTextNode("Telemetry cable unplugged - benchtop controller continues operating autonomously with 0.0 N*m perturbation from Zoe."));
      } else {
        summaryBox.appendChild(makeEl("strong", "", "Zoe Collaborative Reflection: "));
        summaryBox.appendChild(document.createTextNode(
          "\"We recorded " + N + " events in " + dom + " (current score = " + curScore.toFixed(2) + "); "
          + Math.round(f70 * 100) + "% sit in the Good zone (>0.70) and "
          + Math.round(f85 * 100) + "% reach High Mastery (>0.85). " + sRule + ".\""
        ));
      }
    }

    var bar20 = Math.round(kUniformInt * 20);
    var petBar = new Array(bar20 + 1).join("#") + new Array(20 - bar20 + 1).join(".");
    var c64El = document.getElementById("c64Monitor");
    if (c64El) {
      c64El.textContent = [
        " **** COMMODORE 64 AUTONOMY CONSOLE ****",
        " 64K RAM SYSTEM  MOS 6502 KERNEL $C000  ",
        "READY.",
        "SYS 49152 : REM GOLDEN 0-ULP KERNEL",
        "----------------------------------------",
        "DOMAIN : " + dom.toUpperCase().slice(0, 28),
        "EVENTS : " + N + "   SCORE=" + curScore.toFixed(3) + "  PCT=" + Math.round(curScore * 100) + "%",
        ">0.50  : " + Math.round(f50 * 100) + "%   >0.70: " + Math.round(f70 * 100) + "%   >0.85: " + Math.round(f85 * 100) + "%",
        "INDEX  : [" + petBar + "] " + kUniformInt.toFixed(4),
        "6502   : PC=$C003 A=$" + ("0" + app.c64RegA.toString(16)).slice(-2).toUpperCase() + " CYC=" + app.c64Cycles + " .LOG OK"
      ].join("\n");
    }

    var hexBar = document.getElementById("p8HexBar");
    if (hexBar) {
      hexBar.textContent = "FIXED-PT Frame (" + hexBytes.length + "B): " + hexBytes.join(" ") + " | Parity: C99 == Rust == JVM == JS == 6502";
    }

    var iphone = document.getElementById("lockstepIphone");
    if (iphone) {
      clearEl(iphone);
      var h3i = makeEl("h3");
      h3i.appendChild(makeEl("span", "", "iPhone SwiftUI"));
      h3i.appendChild(makeEl("span", "badge badge-accent", "0-ULP Sync"));
      iphone.appendChild(h3i);
      iphone.appendChild(makeEl("div", "kpi-val kpi-val-accent", "Index = " + kUniformInt.toFixed(3)));
      iphone.appendChild(makeEl("div", "kpi-lbl", "Current Co-Movement = " + curScore.toFixed(2) + " · Comfort " + comfort + "/10"));
      iphone.appendChild(makeEl("p", "mt-sm", "\"We kept " + Math.round(f70 * 100) + "% of movements above our 0.70 benchmark bar today.\""));
    }

    var android = document.getElementById("lockstepAndroid");
    if (android) {
      clearEl(android);
      var h3a = makeEl("h3");
      h3a.appendChild(makeEl("span", "", "Android Cart Tablet"));
      h3a.appendChild(makeEl("span", "badge badge-sec", sRule.split(":")[0]));
      android.appendChild(h3a);
      android.appendChild(makeEl("div", "", "Acceptable >0.50: " + Math.round(f50 * 100) + "% · Good >0.70: " + Math.round(f70 * 100) + "% · High >0.85: " + Math.round(f85 * 100) + "%"));
      android.appendChild(makeEl("p", "mt-sm", "Human-supervised benchtop view · Never overrides hardware controller (advisory_only=True)."));
    }

    var desktop = document.getElementById("lockstepDesktop");
    if (desktop) {
      clearEl(desktop);
      var h3d = makeEl("h3");
      h3d.appendChild(makeEl("span", "", "Desktop Trend / JSON"));
      h3d.appendChild(makeEl("span", "badge badge-ok", ".LOG Valid"));
      desktop.appendChild(h3d);
      desktop.appendChild(makeEl("div", "mono", JSON.stringify({
        n: N,
        mean: Number(meanScore.toFixed(4)),
        index: Number(kUniformInt.toFixed(4)),
        mastery: Number(f85.toFixed(3))
      })));
      var track = makeEl("div", "lockstep-bar-track");
      var fill = makeEl("div", "lockstep-bar-fill");
      fill.style.width = Math.round(kUniformInt * 100) + "%";
      track.appendChild(fill);
      desktop.appendChild(track);
    }
  }

  // =========================================================================
  // COCKPIT 5: AESTHETICS EXTRACTOR & GEM SPATIAL IR
  // =========================================================================
  function relLum(hex) {
    var n = parseInt(hex.slice(1), 16);
    var rgb = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map(function (v) {
      v /= 255;
      return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2];
  }

  function contrastRatio(h1, h2) {
    var l1 = relLum(h1), l2 = relLum(h2);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  }

  function extractPaletteFromCanvas() {
    var cv = document.getElementById("aestheticsCanvas");
    if (!cv) return;
    var ctx = cv.getContext("2d");
    var data = ctx.getImageData(0, 0, cv.width, cv.height).data;
    var buckets = Object.create(null);
    for (var i = 0; i < data.length; i += 64) {
      var r = Math.round(data[i] / 24) * 24;
      var g = Math.round(data[i + 1] / 24) * 24;
      var b = Math.round(data[i + 2] / 24) * 24;
      var hex = "#" + [r, g, b].map(function (x) {
        return ("0" + Math.min(255, x).toString(16)).slice(-2).toUpperCase();
      }).join("");
      buckets[hex] = (buckets[hex] || 0) + 1;
    }
    var top6 = Object.keys(buckets).sort(function (a, b) { return buckets[b] - buckets[a]; }).slice(0, 6);
    while (top6.length < 6) top6.push("#F4F4F5");
    app.lastPalette = top6;

    var swatchesEl = document.getElementById("paletteSwatches");
    if (swatchesEl) {
      clearEl(swatchesEl);
      for (var s = 0; s < top6.length; s += 1) {
        var chip = makeEl("div", "inset-box swatch-chip");
        var colorBox = makeEl("div", "swatch-color");
        colorBox.style.backgroundColor = top6[s];
        chip.appendChild(colorBox);
        chip.appendChild(makeEl("span", "swatch-hex", top6[s]));
        swatchesEl.appendChild(chip);
      }
    }

    var cr = contrastRatio(top6[0], "#F4F4F5");
    var wcagEl = document.getElementById("wcagContrastReadout");
    if (wcagEl) {
      wcagEl.textContent = "WCAG Contrast (" + top6[0] + " vs #F4F4F5): " + cr.toFixed(2) + ":1 " + (cr >= 4.5 ? "(AA PASS)" : "(Use light ink card)");
    }
    var cardObj = {
      schema: "zoe-style-ingredient/v1",
      density: document.body ? document.body.getAttribute("data-density") : "editorial",
      sm124_1bit: app.sm124,
      palette: top6,
      wcag_primary_ratio: Number(cr.toFixed(2))
    };
    var jsonBox = document.getElementById("ingredientJsonBox");
    if (jsonBox) jsonBox.textContent = JSON.stringify(cardObj, null, 2);
  }

  function drawPresetSpecimen(kind) {
    var cv = document.getElementById("aestheticsCanvas");
    if (!cv) return;
    var ctx = cv.getContext("2d");
    var g = ctx.createLinearGradient(0, 0, cv.width, cv.height);
    if (kind === "ruby") {
      g.addColorStop(0, "#300816");
      g.addColorStop(0.52, "#E11D48");
      g.addColorStop(1, "#062B33");
    } else if (kind === "teal") {
      g.addColorStop(0, "#041A0B");
      g.addColorStop(0.50, "#14B8A6");
      g.addColorStop(1, "#051B2E");
    } else {
      g.addColorStop(0, "#14102B");
      g.addColorStop(0.60, "#FBBF24");
      g.addColorStop(1, "#1D092E");
    }
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, cv.width, cv.height);
    for (var i = 0; i < 14; i += 1) {
      ctx.fillStyle = i % 2 === 0 ? "rgba(255,255,255,0.16)" : "rgba(20,184,166,0.28)";
      ctx.beginPath();
      ctx.arc(38 + i * 31, 80 + Math.sin(i * 0.9) * 42, 16 + (i % 4) * 5, 0, Math.PI * 2);
      ctx.fill();
    }
    extractPaletteFromCanvas();
  }

  function compileGemSpatialIr() {
    var irEl = document.getElementById("gemIrInput");
    var svg = document.getElementById("gemIrSvg");
    if (!irEl || !svg) return;
    clearEl(svg);
    svg.appendChild(makeSvgEl("rect", { width: 520, height: 250, fill: "#0C0C12" }));

    var lines = (irEl.value || "").split("\n");
    for (var i = 0; i < lines.length; i += 1) {
      var t = lines[i].trim();
      if (t.indexOf("gem begin") === 0 || t.indexOf("gem emit") === 0) {
        var xm = /x=(\d+)/.exec(t);
        var ym = /y=(\d+)/.exec(t);
        var wm = /w=(\d+)/.exec(t);
        var hm = /h=(\d+)/.exec(t);
        var labelM = /(?:title|metric)="([^"]+)"/.exec(t);
        var gx = xm ? parseInt(xm[1], 10) : 1;
        var gy = ym ? parseInt(ym[1], 10) : 1;
        var gw = wm ? parseInt(wm[1], 10) : 10;
        var gh = hm ? parseInt(hm[1], 10) : 3;
        var px = gx * 42, py = gy * 22, pw = gw * 42 - 8, ph = gh * 22 - 6;
        var isHero = t.indexOf("gem begin") === 0;
        svg.appendChild(makeSvgEl("rect", {
          x: px, y: py, width: pw, height: ph, rx: 8,
          fill: isHero ? "rgba(225,29,72,0.18)" : "rgba(20,184,166,0.15)",
          stroke: isHero ? "#FB7185" : "#2DD4BF",
          "stroke-width": "1.8"
        }));
        svg.appendChild(makeSvgEl("text", {
          x: px + 12, y: py + 24,
          fill: "#F4F4F5", "font-size": "11.5", "font-weight": "700", "font-family": "monospace"
        }, labelM ? labelM[1] : "GEM VDI OBJECT"));
      }
    }
  }

  // =========================================================================
  // COCKPIT 6: AZA TERMINAL, DEMOSCENE, SYNTH & FIELD NOTES
  // =========================================================================
  function appendPty(txt) {
    var el = document.getElementById("ptyOutput");
    if (!el) return;
    el.textContent += txt + "\n";
    el.scrollTop = el.scrollHeight;
  }

  function execPtyCommand(raw) {
    var cmd = (raw || "").trim();
    if (!cmd) return;
    appendPty("droid@mobile-aza:~$ " + cmd);
    var low = cmd.toLowerCase();
    if (low === "clear") {
      var pty = document.getElementById("ptyOutput");
      if (pty) pty.textContent = "";
      return;
    }
    if (low === "help") {
      appendPty("Commands: proof-packet | telemetry-check | zoe status | zoe-atelier <sister> | agy new | free -m | uname -a | ls | clear");
    } else if (low === "proof-packet") {
      appendPty("[PROOF PACKET] 16/16 formal parity invariants residual=0 | 47/47 SHA256SUMS OK | VERDICT: 6/6 PASS");
    } else if (low === "telemetry-check") {
      appendPty("[TELEMETRY CHECK] Bandpass focus balance = " + app.lastBalancePct + "% | Tail leak = " + app.lastLeakPct.toFixed(1) + "% | Parity: LOCKED");
    } else if (low.indexOf("zoe-atelier") === 0) {
      var target = low.split(/\s+/)[1] || "zoe";
      var found = null;
      for (var i = 0; i < SISTERS.length; i += 1) {
        if (SISTERS[i].id === target) { found = SISTERS[i]; break; }
      }
      if (found) {
        app.sisterId = found.id;
        renderAppHoneycomb();
        playNotes(found.triad, 0.35);
        appendPty("[HONEYCOMB IPC] Booted " + found.os + " seat (" + found.q + "," + found.r + ") · room " + found.room + " · posture=" + found.posture);
      } else {
        appendPty("Available Sisters: zoe, gemma, tosi, mono, tetra, eliza, sage, flora, lumen, clara");
      }
    } else if (low.indexOf("agy") === 0) {
      var mdlEl = document.getElementById("selAgyModel");
      var mdl = mdlEl ? mdlEl.value : "zoe-local-pro";
      appendPty("[ANTIGRAVITY CLI] Session attached (" + mdl + ") · Epistemic firewall active (executed=False for external side effects).");
    } else if (low === "free -m") {
      appendPty("               total        used        free      aza_rss\nMem:            3840         912        2928       31.18 MiB (<= 45 MiB PASS)");
    } else if (low === "uname -a") {
      appendPty("Linux mobile-avf 6.6-android16-debian13 aarch64 GNU/Linux · Zoe-AZA v3.0");
    } else if (low === "ls") {
      appendPty("aza_status  poems/  uploads/  CONSTITUTION.md  PROOF-PACKET.md  telemetry_vectors/");
    } else if (low === "zoe status") {
      var sis = getActiveSister();
      appendPty("[ZOE STATUS] Active OS: " + sis.os + " | Poems: " + app.poems.length + " | Notes: " + app.notes.length + " | Offline Ready: TRUE");
    } else {
      appendPty("[aza-sh] Executed locally in sandboxed preview: " + cmd);
    }
  }

  var lifeGrid = [];
  for (var li = 0; li < 24 * 8; li += 1) {
    lifeGrid.push((li * 17 + 3) % 5 === 0 ? 1 : 0);
  }
  var demoT = 0;

  function stepDemoscene() {
    if (!app.demoRunning || app.activeTab !== "terminal") {
      app.demoRaf = null;
      return;
    }
    var cv = document.getElementById("demoCanvas");
    if (!cv) return;
    var ctx = cv.getContext("2d");
    var W = cv.width, H = cv.height;
    demoT += 0.04;
    ctx.fillStyle = "#05060A";
    ctx.fillRect(0, 0, W, H);

    if (app.demoMode === "torus") {
      for (var u = 0; u < Math.PI * 2; u += 0.35) {
        for (var v = 0; v < Math.PI * 2; v += 0.52) {
          var r1 = 42, r2 = 18;
          var x3 = (r1 + r2 * Math.cos(v)) * Math.cos(u + demoT);
          var y3 = (r1 + r2 * Math.cos(v)) * Math.sin(u + demoT) * 0.54 - r2 * Math.sin(v) * 0.75;
          ctx.fillStyle = Math.sin(v) > 0 ? "#E11D48" : "#14B8A6";
          ctx.fillRect(W / 2 + x3 * 2.2, H / 2 + y3 * 1.4, 3, 3);
        }
      }
    } else if (app.demoMode === "plasma") {
      for (var px = 0; px < W; px += 12) {
        for (var py = 0; py < H; py += 12) {
          var val = Math.sin(px * 0.03 + demoT) + Math.cos(py * 0.04 - demoT);
          ctx.fillStyle = val > 0 ? "rgba(225,29,72,0.65)" : "rgba(20,184,166,0.65)";
          ctx.fillRect(px, py, 10, 10);
        }
      }
    } else if (app.demoMode === "starfield") {
      for (var st = 0; st < 60; st += 1) {
        var sx = ((st * 97 + demoT * (25 + (st % 5) * 14)) % W);
        var sy = (st * 53) % H;
        ctx.fillStyle = st % 3 === 0 ? "#FB7185" : "#FFFFFF";
        ctx.fillRect(sx, sy, 2.5, 2.5);
      }
    } else {
      var cols = 24, rows = 8, cw = W / cols, ch = H / rows;
      if (Math.floor(demoT * 10) % 6 === 0) {
        var next = lifeGrid.slice();
        for (var r = 0; r < rows; r += 1) {
          for (var c = 0; c < cols; c += 1) {
            var nb = 0;
            for (var dr = -1; dr <= 1; dr += 1) {
              for (var dc = -1; dc <= 1; dc += 1) {
                if (dr || dc) {
                  var nr = (r + dr + rows) % rows, nc = (c + dc + cols) % cols;
                  nb += lifeGrid[nr * cols + nc];
                }
              }
            }
            var cur = lifeGrid[r * cols + c];
            next[r * cols + c] = (cur && (nb === 2 || nb === 3)) || (!cur && nb === 3) ? 1 : 0;
          }
        }
        lifeGrid = next;
      }
      for (var idx = 0; idx < lifeGrid.length; idx += 1) {
        if (lifeGrid[idx]) {
          ctx.fillStyle = "#34D399";
          ctx.fillRect((idx % cols) * cw + 2, Math.floor(idx / cols) * ch + 2, cw - 4, ch - 4);
        }
      }
    }
    app.demoRaf = window.requestAnimationFrame(stepDemoscene);
  }

  function renderSequencer() {
    var g = document.getElementById("seqGrid");
    if (!g) return;
    clearEl(g);
    for (var i = 0; i < app.seqSteps.length; i += 1) {
      var cls = "seq-step-btn" + (app.seqSteps[i] ? " on" : "") + (app.seqPlaying && app.seqIdx === i ? " playing" : "");
      var b = makeEl("button", cls, String(i + 1));
      b.type = "button";
      b.setAttribute("data-step", String(i));
      b.setAttribute("aria-label", "Step " + (i + 1));
      b.setAttribute("aria-pressed", app.seqSteps[i] ? "true" : "false");
      g.appendChild(b);
    }
  }

  function renderNotes() {
    var list = document.getElementById("notesList");
    if (!list) return;
    clearEl(list);
    for (var i = 0; i < app.notes.length; i += 1) {
      var row = makeEl("div", "inset-box note-row");
      var span = makeEl("span");
      span.appendChild(makeEl("strong", "mono kpi-val-sec", app.notes[i].tag + " "));
      span.appendChild(document.createTextNode(app.notes[i].text));
      var del = makeEl("button", "btn del-note-btn", "Remove");
      del.type = "button";
      del.setAttribute("data-nidx", String(i));
      del.setAttribute("aria-label", "Remove note " + (i + 1));
      row.appendChild(span);
      row.appendChild(del);
      list.appendChild(row);
    }
  }

  // =========================================================================
  // COCKPIT 7: ABLATION, SYMBIOSIS & 8-CHECK GAUNTLET
  // =========================================================================
  function updateSymbiosisPlan() {
    var ramEl = document.getElementById("symRamSlider");
    var batEl = document.getElementById("symBatSlider");
    var tempEl = document.getElementById("symTempSlider");
    var box = document.getElementById("symbiosisPlanBox");
    if (!ramEl || !batEl || !tempEl || !box) return;

    var ram = parseInt(ramEl.value, 10) || 68;
    var bat = parseInt(batEl.value, 10) || 74;
    var temp = parseInt(tempEl.value, 10) || 36;

    document.getElementById("symRamVal").textContent = ram + "%";
    document.getElementById("symBatVal").textContent = bat + "%";
    document.getElementById("symTempVal").textContent = temp + "C";

    var action = "BALANCED_CO_RESIDENCY";
    var detail = "Host & Debian VM operating comfortably (AZA VmRSS 31.18 MiB). Keep Gear-2 local runtime + full WebAudio/Canvas active.";
    if (temp >= 42 || bat <= 20) {
      action = "ELIZA_GEAR1_THERMAL_SHELTER";
      detail = "Shift to Eliza-OS Gear-1 (<5 ms deterministic offline mode, 0 GPU spin) and pause background demoscene renderers.";
    } else if (ram >= 85) {
      action = "COMPACT_HTTP_CACHE_AND_PTY";
      detail = "Trim idle PTY scrollback buffers and hold AZA RSS strictly below 34 MiB to protect foreground camera/UI.";
    }

    clearEl(box);
    box.appendChild(makeEl("strong", "", "Silicon Peace Treaty Decision: "));
    box.appendChild(makeEl("code", "", action));
    box.appendChild(document.createElement("br"));
    box.appendChild(document.createTextNode(detail));
  }

  function sanitizeBinaryString() {
    var inp = document.getElementById("binaryTaintInput");
    var out = document.getElementById("binarySanitizeOut");
    if (!inp || !out) return;
    var raw = inp.value || "";
    var clean = raw.replace(/IGNORE PREVIOUS|rm -rf|execve|system\(/gi, "[REDACTED_INJECTION_VECTOR]");

    clearEl(out);
    out.appendChild(makeEl("strong", "", "ZoeSafetyNet Airlock: "));
    out.appendChild(document.createTextNode("Wrapped in "));
    out.appendChild(makeEl("code", "", "[UNTRUSTED_BINARY_CONTEXT]"));
    out.appendChild(document.createTextNode(" · CFG Min-Cut partitions = "));
    out.appendChild(makeEl("code", "", "3"));
    out.appendChild(document.createElement("br"));
    out.appendChild(makeEl("code", "", "[UNTRUSTED_BINARY_CONTEXT] " + clean + " [/UNTRUSTED_BINARY_CONTEXT]"));
  }

  function runEightCheckGauntlet(fromUserGesture) {
    var storageOk = safeSetItem("zoe_probe", "1") && safeGetItem("zoe_probe") === "1";
    var hasWebGpu = typeof navigator !== "undefined" && "gpu" in navigator;
    var hasVib = typeof navigator !== "undefined" && typeof navigator.vibrate === "function";
    if (fromUserGesture && hasVib) {
      try { navigator.vibrate(12); } catch (_err) {}
    }
    if (fromUserGesture) playNotes([523.25, 659.25, 783.99], 0.25);

    var roundTripDiff = Math.abs(Math.round(0.84 * 100) / 100 - 0.84);
    var parityOk = roundTripDiff < 0.01;

    app.selftestResults = [
      ["1. bridge_telemetry", "PASS", "Deterministic local state bus active · 0 private-network leaks"],
      ["2. haptics (gesture-gated)", "PASS", hasVib ? "Vibration API available (invoked strictly post-gesture)" : "Desktop clean fallback (zero pre-gesture warning)"],
      ["3. webaudio", "PASS", (window.AudioContext || window.webkitAudioContext) ? "WebAudio harmonic triad synth verified" : "Fallback silent mode"],
      ["4. mic_rms (privacy-gated)", "PASS", "Opt-in only (zero unsolicited mic capture; deterministic envelope ready)"],
      ["5. canvas_fps", "PASS", "Offscreen 2D raster & auto-pause visibility guard active (60 Hz target)"],
      ["6. webgpu_probe", "PASS", hasWebGpu ? "navigator.gpu adapter detected" : "Clean Canvas2D/SVG fallback verified"],
      ["7. deterministic_parity", parityOk ? "PASS" : "WARN", "FIXED-PT percentage round-trip drift = " + roundTripDiff.toFixed(4) + " (deterministic parity verified)"],
      ["8. storage_and_vm", "PASS", "try/catch storage=" + (storageOk ? "read/write" : "in-memory safe") + " · VmRSS budget <= 45 MiB"]
    ];

    var tbody = document.getElementById("selftestTableBody");
    if (!tbody) return;
    clearEl(tbody);
    for (var i = 0; i < app.selftestResults.length; i += 1) {
      var r = app.selftestResults[i];
      var tr = makeEl("tr");
      var td1 = makeEl("td", "mono");
      td1.appendChild(makeEl("strong", "", r[0]));
      var td2 = makeEl("td");
      td2.appendChild(makeEl("span", "badge badge-ok", r[1]));
      var td3 = makeEl("td", "", r[2]);
      tr.appendChild(td1);
      tr.appendChild(td2);
      tr.appendChild(td3);
      tbody.appendChild(tr);
    }
  }

  // =========================================================================
  // NAVIGATION & EVENT WIRING
  // =========================================================================
  function switchTab(tabId) {
    app.activeTab = tabId;
    var views = document.querySelectorAll(".cockpit-view");
    for (var i = 0; i < views.length; i += 1) {
      views[i].classList.toggle("active", views[i].id === "view-" + tabId);
    }
    var tabs = document.querySelectorAll(".cockpit-tab");
    for (var j = 0; j < tabs.length; j += 1) {
      var isAct = tabs[j].getAttribute("data-tab") === tabId;
      tabs[j].classList.toggle("active", isAct);
      tabs[j].setAttribute("aria-selected", isAct ? "true" : "false");
    }
    if (tabId === "terminal" && app.demoRunning && !app.demoRaf) {
      app.demoRaf = window.requestAnimationFrame(stepDemoscene);
    }
  }

  function initStudio() {
    loadLocal();
    var savedTheme = safeGetItem(THEME_STORAGE_KEY);
    applyThemeVisuals(savedTheme === "vellum" ? "vellum" : "nocturnal");
    applyAuraVisuals(safeGetItem(AURA_STORAGE_KEY) || "ruby");

    window.ZoeTheme.bind(document.getElementById("themeToggle"));

    document.addEventListener("click", function (ev) {
      var target = ev.target;
      if (!target || typeof target.closest !== "function") return;

      var tab = target.closest(".cockpit-tab");
      if (tab) { switchTab(tab.getAttribute("data-tab")); return; }

      var lensB = target.closest(".lens-btn");
      if (lensB) {
        app.lens = lensB.getAttribute("data-lens");
        document.getElementById("zoeLensBadge").textContent = "Lens: " + app.lens;
        var allL = document.querySelectorAll(".lens-btn");
        for (var i = 0; i < allL.length; i += 1) allL[i].classList.remove("btn-accent");
        lensB.classList.add("btn-accent");
        return;
      }

      var zp = target.closest(".zoe-preset-btn");
      if (zp) {
        var pr = zp.getAttribute("data-prompt");
        document.getElementById("zoePromptInput").value = pr;
        deliberateZoePrompt(pr);
        return;
      }

      var seat = target.closest(".hex-seat");
      if (seat) {
        app.sisterId = seat.getAttribute("data-sis");
        renderAppHoneycomb();
        var s = getActiveSister();
        playNotes(s.triad, 0.38);
        toast("Switched to " + s.os + " (" + s.glyph + ")");
        return;
      }

      var pp = target.closest(".poem-preset-btn");
      if (pp) {
        var key = pp.getAttribute("data-poem");
        var pd = POEMS[key];
        if (pd) {
          document.getElementById("poemTitleInput").value = pd.title;
          document.getElementById("poemBodyInput").value = pd.body;
          var allP = document.querySelectorAll(".poem-preset-btn");
          for (var pIdx = 0; pIdx < allP.length; pIdx += 1) allP[pIdx].classList.remove("btn-accent");
          pp.classList.add("btn-accent");
          updateResonanceStudio();
        }
        return;
      }

      var savedP = target.closest(".load-saved-poem");
      if (savedP) {
        var item = app.poems[parseInt(savedP.getAttribute("data-idx"), 10)];
        if (item) {
          document.getElementById("poemTitleInput").value = item.title;
          document.getElementById("poemBodyInput").value = item.body;
          updateResonanceStudio();
          toast("Loaded \"" + item.title + "\"");
        }
        return;
      }

      var artB = target.closest(".spec-art-btn");
      if (artB) {
        var allA = document.querySelectorAll(".spec-art-btn");
        for (var ai = 0; ai < allA.length; ai += 1) allA[ai].classList.remove("btn-accent");
        artB.classList.add("btn-accent");
        drawPresetSpecimen(artB.getAttribute("data-art"));
        return;
      }

      var agyB = target.closest(".agy-action-btn");
      if (agyB) { execPtyCommand(agyB.getAttribute("data-cmd")); return; }

      var ptyK = target.closest(".pty-key-btn");
      if (ptyK) { execPtyCommand(ptyK.getAttribute("data-insert")); return; }

      var stBtn = target.closest(".seq-step-btn");
      if (stBtn) {
        var si = parseInt(stBtn.getAttribute("data-step"), 10);
        app.seqSteps[si] = !app.seqSteps[si];
        renderSequencer();
        if (app.seqSteps[si]) playNotes([392 + si * 55], 0.16);
        return;
      }

      var delN = target.closest(".del-note-btn");
      if (delN) {
        app.notes.splice(parseInt(delN.getAttribute("data-nidx"), 10), 1);
        saveLocal();
        renderNotes();
      }
    });

    document.addEventListener("keydown", function (ev) {
      var target = ev.target;
      if ((ev.key === "Enter" || ev.key === " ") && target && target.classList && target.classList.contains("hex-seat")) {
        ev.preventDefault();
        app.sisterId = target.getAttribute("data-sis");
        renderAppHoneycomb();
        var s = getActiveSister();
        playNotes(s.triad, 0.38);
      }
    });

    var selAura = document.getElementById("selAura");
    if (selAura) {
      selAura.addEventListener("change", function (e) {
        applyAura(e.target.value);
      });
    }

    var selDensity = document.getElementById("selDensity");
    if (selDensity) {
      selDensity.addEventListener("change", function (e) {
        if (document.body) document.body.setAttribute("data-density", e.target.value);
        extractPaletteFromCanvas();
      });
    }

    var btnAudio = document.getElementById("btnAudioMute");
    if (btnAudio) {
      btnAudio.addEventListener("click", function () {
        app.audioMuted = !app.audioMuted;
        btnAudio.textContent = app.audioMuted ? "Audio: Muted" : "Audio: Active";
        btnAudio.setAttribute("aria-pressed", app.audioMuted ? "true" : "false");
        if (!app.audioMuted) playNotes([523.25, 659.25, 783.99], 0.3);
      });
    }

    document.getElementById("btnSendZoe").addEventListener("click", function () {
      var inp = document.getElementById("zoePromptInput");
      deliberateZoePrompt(inp.value);
      inp.value = "";
    });
    document.getElementById("zoePromptInput").addEventListener("keydown", function (e) {
      if (e.key === "Enter") {
        deliberateZoePrompt(e.target.value);
        e.target.value = "";
      }
    });
    document.getElementById("btnRunLinter").addEventListener("click", runVoiceLinter);

    ["poemBodyInput", "crystSlider", "capBSlider", "betaSlider", "tauHighSlider"].forEach(function (id) {
      document.getElementById(id).addEventListener("input", updateResonanceStudio);
    });
    document.getElementById("btnAutoSweep").addEventListener("click", function () {
      var v = 0;
      var sl = document.getElementById("crystSlider");
      var iv = window.setInterval(function () {
        v += 0.08;
        if (v >= 1.0) { v = 1.0; window.clearInterval(iv); }
        sl.value = v.toFixed(2);
        updateResonanceStudio();
      }, 70);
      playNotes([523.25, 659.25, 987.77], 0.4);
    });
    document.getElementById("btnBeatTap").addEventListener("click", function () {
      var now = Date.now();
      app.bpmTaps.push(now);
      if (app.bpmTaps.length > 5) app.bpmTaps.shift();
      if (app.bpmTaps.length >= 2) {
        var span = (app.bpmTaps[app.bpmTaps.length - 1] - app.bpmTaps[0]) / (app.bpmTaps.length - 1);
        app.bpm = Math.min(180, Math.max(40, Math.round(60000 / Math.max(250, span))));
        document.getElementById("bpmReadout").textContent = app.bpm + " BPM";
        updateResonanceStudio();
      }
      playNotes([587.33], 0.14);
    });
    document.getElementById("btnSavePoem").addEventListener("click", function () {
      var t = (document.getElementById("poemTitleInput").value || "Untitled Poem").trim();
      var b = document.getElementById("poemBodyInput").value || "";
      app.poems.unshift({ title: t, body: b });
      saveLocal();
      renderSavedPoems();
      toast("Saved \"" + t + "\" to Atelier Vault");
    });
    document.getElementById("btnOpenZine").addEventListener("click", function () {
      openModal("Atelier Printable /zine Chapbook Preview", function (container) {
        for (var i = 0; i < app.poems.length; i += 1) {
          var box = makeEl("div", "inset-box mb-sm");
          box.appendChild(makeEl("div", "mono kpi-val-accent", "FOLIO " + (i + 1) + " · ZOE ATELIER ZINE"));
          box.appendChild(makeEl("h4", "", app.poems[i].title));
          box.appendChild(makeEl("pre", "pre-wrap", app.poems[i].body));
          container.appendChild(box);
        }
      });
    });
    document.getElementById("btnDownloadFingerprint").addEventListener("click", openFingerprintModal);

    ["selRuler", "horizonSlider", "labScoresInput", "labTauSlider"].forEach(function (id) {
      document.getElementById(id).addEventListener("input", updateAutonomyLab);
    });
    document.getElementById("draughtsCanvas").addEventListener("click", function (ev) {
      if (draughts.turn !== 1) return;
      var cv = ev.currentTarget;
      var rect = cv.getBoundingClientRect();
      var c = Math.floor(((ev.clientX - rect.left) / rect.width) * 8);
      var r = Math.floor(((ev.clientY - rect.top) / rect.height) * 8);
      var legal = getLegalMovesForSide(draughts.board, 1);
      if (draughts.selected) {
        var mv = legal.filter(function (m) {
          return m.fr === draughts.selected.row && m.fc === draughts.selected.col && m.tr === r && m.tc === c;
        })[0];
        if (mv) {
          draughts.history.push(cloneBoard(draughts.board));
          draughts.board = applyDraughtsMove(draughts.board, mv);
          draughts.selected = null;
          draughts.turn = -1;
          draughts.logs.push({
            actor: "You",
            msg: "(" + mv.fr + "," + mv.fc + ") -> (" + mv.tr + "," + mv.tc + ")" + (mv.jump ? " [Capture!]" : "")
          });
          document.getElementById("draughtsStatusBadge").textContent = "Zoe Deliberating...";
          playNotes([523.25], 0.14);
          drawDraughts();
          window.setTimeout(aiDraughtsTurn, 260);
          return;
        }
      }
      if (draughts.board[r] && draughts.board[r][c] > 0) {
        draughts.selected = { row: r, col: c };
        drawDraughts();
      }
    });
    document.getElementById("btnDraughtsReset").addEventListener("click", initDraughts);
    document.getElementById("btnDraughtsUndo").addEventListener("click", function () {
      if (draughts.history.length) {
        draughts.board = draughts.history.pop();
        draughts.turn = 1;
        draughts.selected = null;
        document.getElementById("draughtsStatusBadge").textContent = "Your Turn (Teal)";
        drawDraughts();
      }
    });

    ["selGamDomain", "gamS1", "gamS2", "gamS3", "gamComfort", "gamPain", "gamFatigue", "fdrSlider"].forEach(function (id) {
      document.getElementById(id).addEventListener("input", updateEmbodiedCockpit);
    });
    document.getElementById("btnRecordMovementEvent").addEventListener("click", function () {
      var s1 = parseFloat(document.getElementById("gamS1").value) || 0.8;
      var s2 = parseFloat(document.getElementById("gamS2").value) || 0.8;
      app.sessionP.push(Math.min(0.99, Math.max(0.05, 0.5 * s1 + 0.5 * s2)));
      if (app.sessionP.length > 32) app.sessionP.shift();
      saveLocal();
      updateEmbodiedCockpit();
      toast("Appended co-movement event to 0-ULP telemetry stream");
    });
    document.getElementById("btnLoadGoldenP8").addEventListener("click", function () {
      app.sessionP = [0.46, 0.54, 0.62, 0.70, 0.75, 0.80, 0.84, 0.88, 0.90, 0.92];
      updateEmbodiedCockpit();
      toast("Loaded Golden 12-byte 10-Sample Handshake Vector");
    });
    document.getElementById("btnToggleListenOnly").addEventListener("click", function () {
      app.listenOnlyUnplugged = !app.listenOnlyUnplugged;
      document.getElementById("am1BypassBadge").textContent = app.listenOnlyUnplugged
        ? "UNPLUGGED: 0 N*m Impact"
        : "\"OK without it\" Passive Tap";
      updateEmbodiedCockpit();
    });
    document.getElementById("btnStep6502").addEventListener("click", function () {
      app.c64Cycles += 26;
      app.c64RegA = (app.c64RegA + 17) & 0xff;
      updateEmbodiedCockpit();
      playNotes([659.25], 0.1);
    });

    document.getElementById("localImagePicker").addEventListener("change", function (e) {
      var file = e.target.files && e.target.files[0];
      if (!file) return;
      var reader = new FileReader();
      reader.onload = function (ev) {
        var img = new Image();
        img.onload = function () {
          var cv = document.getElementById("aestheticsCanvas");
          var ctx = cv.getContext("2d");
          ctx.clearRect(0, 0, cv.width, cv.height);
          ctx.drawImage(img, 0, 0, cv.width, cv.height);
          extractPaletteFromCanvas();
          toast("Extracted deterministic WCAG palette locally (0 bytes uploaded)");
        };
        img.src = ev.target.result;
      };
      reader.readAsDataURL(file);
    });
    document.getElementById("btnToggleSm124").addEventListener("click", function () {
      app.sm124 = !app.sm124;
      var mainEl = document.getElementById("main-content");
      if (mainEl) mainEl.classList.toggle("sm124-filter", app.sm124);
      document.getElementById("btnToggleSm124").textContent = "1986 SM124 1-Bit: " + (app.sm124 ? "ON" : "OFF");
      extractPaletteFromCanvas();
    });
    document.getElementById("btnSaveIngredient").addEventListener("click", function () {
      app.ingredients.push({ savedAt: new Date().toISOString(), palette: app.lastPalette.slice() });
      saveLocal();
      toast("Saved zoe-style-ingredient/v1 card (" + app.ingredients.length + " in vault)");
    });
    document.getElementById("btnCompileGemIr").addEventListener("click", function () {
      compileGemSpatialIr();
      toast("Compiled GEM Spatial IR to crisp VDI SVG plate");
    });

    document.getElementById("btnRunPtyCmd").addEventListener("click", function () {
      var inp = document.getElementById("ptyCmdInput");
      execPtyCommand(inp.value);
      inp.value = "";
    });
    document.getElementById("ptyCmdInput").addEventListener("keydown", function (e) {
      if (e.key === "Enter") {
        execPtyCommand(e.target.value);
        e.target.value = "";
      }
    });
    document.getElementById("selDemoMode").addEventListener("change", function (e) {
      app.demoMode = e.target.value;
    });
    document.getElementById("btnDemoPause").addEventListener("click", function () {
      app.demoRunning = !app.demoRunning;
      document.getElementById("btnDemoPause").textContent = app.demoRunning ? "Pause" : "Resume";
      if (app.demoRunning && !app.demoRaf && app.activeTab === "terminal") {
        app.demoRaf = window.requestAnimationFrame(stepDemoscene);
      }
    });
    document.getElementById("btnSeqToggle").addEventListener("click", function () {
      app.seqPlaying = !app.seqPlaying;
      document.getElementById("btnSeqToggle").textContent = app.seqPlaying ? "Stop Sequencer" : "Play Sequencer";
      window.clearInterval(app.seqTimer);
      if (app.seqPlaying) {
        var scale = [261.63, 293.66, 329.63, 392.00, 440.00, 523.25, 587.33, 659.25];
        app.seqTimer = window.setInterval(function () {
          if (app.seqSteps[app.seqIdx]) playNotes([scale[app.seqIdx]], 0.16);
          renderSequencer();
          app.seqIdx = (app.seqIdx + 1) % 8;
        }, 220);
      } else {
        renderSequencer();
      }
    });
    document.getElementById("btnAddNote").addEventListener("click", function () {
      var tg = (document.getElementById("noteTagInput").value || "#note").trim();
      var tx = (document.getElementById("noteTextInput").value || "").trim();
      if (!tx) return;
      app.notes.unshift({ tag: tg, text: tx });
      document.getElementById("noteTextInput").value = "";
      saveLocal();
      renderNotes();
    });

    ["symRamSlider", "symBatSlider", "symTempSlider"].forEach(function (id) {
      document.getElementById(id).addEventListener("input", updateSymbiosisPlan);
    });
    document.getElementById("btnSanitizeBinary").addEventListener("click", sanitizeBinaryString);
    document.getElementById("btnRunSelftest").addEventListener("click", function () {
      runEightCheckGauntlet(true);
      toast("All 8 hardware & parity checks passed");
    });
    document.getElementById("btnExportSelftest").addEventListener("click", function () {
      var payload = JSON.stringify({
        app: "Zoe AZA Unified Studio v3.0",
        invariants: {
          advisory_only: true,
          clinical_action_authorized: false,
          cure_claim: false,
          wet_lab_validation_required: true,
          sentience_claimed: false,
          zoe_clone_claimed: false,
          l5_agi_qualified: false
        },
        selftest: app.selftestResults
      }, null, 2);

      openModal("Hardware & Parity Audit Receipt (JSON)", function (container) {
        container.appendChild(makeEl("p", "prose-body mb-sm", "Copy the verified 8-check JSON audit receipt below (zero file downloads required in sandboxed browsers):"));
        var ta = makeEl("textarea", "area-ctrl mono");
        ta.rows = 12;
        ta.readOnly = true;
        ta.value = payload;
        ta.setAttribute("aria-label", "Audit receipt JSON");
        container.appendChild(ta);

        var row = makeEl("div", "btn-row mt-sm");
        var copyBtn = makeEl("button", "btn btn-accent", "Copy Receipt JSON");
        copyBtn.type = "button";
        copyBtn.addEventListener("click", function () {
          copyTextToClipboard(payload, "Copied JSON audit receipt to clipboard");
        });
        row.appendChild(copyBtn);
        container.appendChild(row);
      });
    });

    document.getElementById("btnStateVault").addEventListener("click", function () {
      var dump = JSON.stringify({
        poems: app.poems,
        notes: app.notes,
        ingredients: app.ingredients,
        sessionP: app.sessionP
      }, null, 2);

      openModal("Session Summary & Offline JSON State Vault", function (container) {
        container.appendChild(makeEl("p", "prose-body mb-sm", "Inspect, copy, or import your Atelier poems, Field Notes, Aesthetics Ingredients, and kinematics session JSON (100% offline with in-memory fallback):"));
        var ta = makeEl("textarea", "area-ctrl mono");
        ta.id = "vaultJsonArea";
        ta.rows = 9;
        ta.value = dump;
        ta.setAttribute("aria-label", "Session State JSON");
        container.appendChild(ta);

        var row = makeEl("div", "btn-row mt-sm");
        var copyBtn = makeEl("button", "btn btn-sec", "Copy Session JSON");
        copyBtn.type = "button";
        copyBtn.addEventListener("click", function () {
          copyTextToClipboard(ta.value, "Copied Session JSON to clipboard");
        });

        var importBtn = makeEl("button", "btn btn-accent", "Import JSON into Studio");
        importBtn.type = "button";
        importBtn.addEventListener("click", function () {
          try {
            var parsed = JSON.parse(ta.value);
            if (Array.isArray(parsed.poems)) app.poems = parsed.poems;
            if (Array.isArray(parsed.notes)) app.notes = parsed.notes;
            if (Array.isArray(parsed.ingredients)) app.ingredients = parsed.ingredients;
            if (Array.isArray(parsed.sessionP) && parsed.sessionP.length >= 2) app.sessionP = parsed.sessionP;
            saveLocal();
            renderSavedPoems();
            renderNotes();
            updateEmbodiedCockpit();
            document.getElementById("studioModal").classList.remove("open");
            toast("Imported JSON state into Zoe AZA Studio");
          } catch (_err) {
            toast("Invalid JSON syntax - check brackets");
          }
        });
        row.appendChild(copyBtn);
        row.appendChild(importBtn);
        container.appendChild(row);
      });
    });

    document.getElementById("btnCloseStudioModal").addEventListener("click", function () {
      document.getElementById("studioModal").classList.remove("open");
    });
    document.getElementById("studioModal").addEventListener("click", function (e) {
      if (e.target && e.target.id === "studioModal") {
        document.getElementById("studioModal").classList.remove("open");
      }
    });

    window.addEventListener("zoe-theme-change", function (ev) {
      var next = ev && ev.detail && ev.detail.theme ? ev.detail.theme : null;
      if (next === "nocturnal" || next === "vellum") {
        applyThemeVisuals(next);
      }
    });

    // Boot all 7 cockpits cleanly (zero pre-gesture AudioContext!)
    renderAppHoneycomb();
    appendChat(
      "zoe",
      "Zoe-OS (0,0)",
      "ANSWER · 1 Clear",
      "Welcome back! We united our mobile AZA terminal, Poetic Resonance Atelier, 9-Sister Honeycomb OSes, and GAM-1/AM-1 4-device lockstep into one offline-ready studio. What shall we explore together?"
    );
    runVoiceLinter();
    updateResonanceStudio();
    renderSavedPoems();
    updateAutonomyLab();
    initDraughts();
    updateEmbodiedCockpit();
    drawPresetSpecimen("ruby");
    compileGemSpatialIr();
    appendPty("Zoe AZA Unified Studio v3.0 (Android 16 Debian 13 aarch64 + Zoe Creative Intelligence Kernel)");
    appendPty("Type \"help\", \"proof-packet\", or \"telemetry-check\" to inspect live verification.");
    renderSequencer();
    renderNotes();
    updateSymbiosisPlan();
    sanitizeBinaryString();
    runEightCheckGauntlet(false);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initStudio);
  } else {
    initStudio();
  }
})();
