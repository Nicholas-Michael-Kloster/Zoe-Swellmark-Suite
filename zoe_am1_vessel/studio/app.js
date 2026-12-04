/* Zoe Swellmark AM-1 Autonomy Monitor Studio - Main Interactive Application
 * Zero-CDN, zero inline style/handler, offline file-URL and loopback HTTP compatible.
 * Non-clinical computational research prototype (advisory_only=True, clinical_action_authorized=False).
 */
(function () {
  "use strict";

  var Engine = window.AM1Engine;
  var Presets = window.AM1Presets;

  var state = {
    theme: "dark",
    activeTab: 1,
    powerOn: true,
    sessionActive: false,
    blockActive: false,
    failureMode: "normal",
    comfort: 8,
    pain: 2,
    fatigue: 2,
    demoSeed: 107,
    datasetMode: "demo",
    activeDataset: null,
    scrubSec: 0,
    playingRewind: false,
    rewindTimer: null,
    selectedPinIndex: -1,
    eventLog: []
  };

  function $(id) {
    return document.getElementById(id);
  }

  function formatNum(v, digits) {
    if (typeof v !== "number" || !Number.isFinite(v)) {
      return "--";
    }
    return v.toFixed(typeof digits === "number" ? digits : 3);
  }

  function getThemeColors() {
    var cs = getComputedStyle(document.documentElement);
    return {
      bg: cs.getPropertyValue("--bezel").trim() || "#0d1422",
      surface: cs.getPropertyValue("--surface").trim() || "#121a2b",
      border: cs.getPropertyValue("--border").trim() || "#2a3956",
      text: cs.getPropertyValue("--text").trim() || "#eef3fb",
      muted: cs.getPropertyValue("--text-muted").trim() || "#a6b7d1",
      accent: cs.getPropertyValue("--accent").trim() || "#38bdf8",
      green: cs.getPropertyValue("--green").trim() || "#22c55e",
      amber: cs.getPropertyValue("--amber").trim() || "#f59e0b",
      red: cs.getPropertyValue("--red").trim() || "#ef4444"
    };
  }

  function addEventLog(eventLabel, pVal, a07Val, details) {
    var tLabel = state.datasetMode === "golden10"
      ? "C" + state.eventLog.length
      : "t=" + state.scrubSec + "s";
    state.eventLog.unshift({
      time: tLabel,
      event: eventLabel,
      p_value: pVal,
      a_07_w: a07Val,
      details: details
    });
    if (state.eventLog.length > 24) {
      state.eventLog.length = 24;
    }
    renderEventLog();
  }

  function renderEventLog() {
    var tbody = $("event-log-body");
    while (tbody.firstChild) {
      tbody.removeChild(tbody.firstChild);
    }
    $("event-count-badge").textContent = state.eventLog.length + " events";
    for (var i = 0; i < state.eventLog.length; i++) {
      var item = state.eventLog[i];
      var tr = document.createElement("tr");
      var cells = [
        item.time,
        item.event,
        typeof item.p_value === "number" ? formatNum(item.p_value, 4) : "--",
        typeof item.a_07_w === "number" ? (item.a_07_w * 100).toFixed(1) + "%" : "--",
        item.details
      ];
      for (var c = 0; c < cells.length; c++) {
        var td = document.createElement("td");
        td.textContent = cells[c];
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }
  }

  function setLedState(ledId, textId, mode) {
    var el = $(ledId);
    var txt = $(textId);
    el.className = "led led--" + mode;
    txt.textContent = mode.toUpperCase();
  }

  function updateFrontPanelLeds() {
    var usbChip = $("conn-usb");
    var db9Chip = $("conn-db9");
    var failBox = $("failure-status-text");
    var badge = $("panel-state-badge");

    if (!state.powerOn) {
      setLedState("led-power", "led-power-text", "off");
      setLedState("led-log", "led-log-text", "off");
      setLedState("led-cart", "led-cart-text", "off");
      badge.textContent = "POWER OFF (OK WITHOUT IT)";
      badge.className = "badge";
      usbChip.textContent = "USB-A Cartridge: IDLE";
      usbChip.className = "conn-chip";
      db9Chip.textContent = "DB9 CAN 500kbps: PASSIVE";
      db9Chip.className = "conn-chip";
      failBox.textContent = "Power off. Standard therapy continues unobstructed (\"OK without it\").";
      return;
    }

    setLedState("led-power", "led-power-text", "green");

    if (state.failureMode === "mode_c") {
      setLedState("led-cart", "led-cart-text", "red");
      usbChip.textContent = "USB-A Cartridge: MISSING";
      usbChip.className = "conn-chip conn-chip--err";
    } else {
      setLedState("led-cart", "led-cart-text", state.sessionActive ? "blink-green" : "green");
      usbChip.textContent = "USB-A Cartridge: MOUNTED";
      usbChip.className = "conn-chip";
    }

    if (state.failureMode === "mode_a") {
      setLedState("led-log", "led-log-text", "amber");
      db9Chip.textContent = "DB9 CAN 500kbps: DROPOUT";
      db9Chip.className = "conn-chip conn-chip--err";
      badge.textContent = "DEGRADED (CAN DROPOUT)";
      badge.className = "badge badge--amber";
      failBox.textContent = "Mode A (Exo CAN Dropout): Fallback IMU/HR cadence logging active; zero bus faults; \"OK without it\" preserved.";
    } else if (state.failureMode === "mode_b") {
      setLedState("led-log", "led-log-text", "amber");
      db9Chip.textContent = "DB9 CAN 500kbps: LISTEN-ONLY";
      db9Chip.className = "conn-chip conn-chip--warn";
      badge.textContent = "DEGRADED (IMU/HR DROPOUT)";
      badge.className = "badge badge--amber";
      failBox.textContent = "Mode B (IMU/HR Dropout): CAN-only kinematic scoring active with reduced effort completeness.";
    } else if (state.failureMode === "mode_c") {
      setLedState("led-log", "led-log-text", "amber");
      db9Chip.textContent = "DB9 CAN 500kbps: LISTEN-ONLY";
      db9Chip.className = "conn-chip";
      badge.textContent = "NO CARTRIDGE (RAM BUFFER)";
      badge.className = "badge badge--red";
      failBox.textContent = "Mode C (Missing Cartridge): 5-minute circular FDR RAM buffer active; insert USB-A cartridge to flush Phase 0 files.";
    } else {
      db9Chip.textContent = "DB9 CAN 500kbps: LISTEN-ONLY";
      db9Chip.className = "conn-chip";
      if (state.blockActive) {
        setLedState("led-log", "led-log-text", "blink-green");
        badge.textContent = "BLOCK RECORDING";
        badge.className = "badge badge--green";
      } else if (state.sessionActive) {
        setLedState("led-log", "led-log-text", "green");
        badge.textContent = "SESSION READY";
        badge.className = "badge badge--green";
      } else {
        setLedState("led-log", "led-log-text", "off");
        badge.textContent = "STANDBY";
        badge.className = "badge";
      }
      failBox.textContent = "Normal operation (100% stream completeness). Receive-only CAN + USB cartridge ready.";
    }
  }

  function buildTapScales() {
    var configs = [
      { id: "scale-comfort", key: "comfort", valId: "val-comfort" },
      { id: "scale-pain", key: "pain", valId: "val-pain" },
      { id: "scale-fatigue", key: "fatigue", valId: "val-fatigue" }
    ];
    configs.forEach(function (cfg) {
      var container = $(cfg.id);
      while (container.firstChild) {
        container.removeChild(container.firstChild);
      }
      for (var n = 0; n <= 10; n++) {
        (function (score) {
          var btn = document.createElement("button");
          btn.type = "button";
          btn.className = "tap-btn" + (state[cfg.key] === score ? " is-selected" : "");
          btn.textContent = String(score);
          btn.setAttribute("aria-label", cfg.key + " " + score + " out of 10");
          btn.addEventListener("click", function () {
            state[cfg.key] = score;
            $(cfg.valId).textContent = score + " / 10";
            var siblings = container.querySelectorAll(".tap-btn");
            for (var s = 0; s < siblings.length; s++) {
              siblings[s].classList.toggle("is-selected", s === score);
            }
            $("ratings-summary-badge").textContent =
              "Comfort " + state.comfort + " | Pain " + state.pain + " | Fatigue " + state.fatigue;
            if (state.datasetMode === "demo") {
              loadDemoDataset(false);
            }
            addEventLog("RATING_" + cfg.key.toUpperCase(), null, null, cfg.key + " set to " + score + "/10");
          });
          container.appendChild(btn);
        })(n);
      }
    });
  }

  function loadDemoDataset(resetScrub) {
    state.datasetMode = "demo";
    state.activeDataset = Presets.generateDemoSession({
      seed: state.demoSeed,
      subject: "SUBJ001",
      session: "S_DEMO_" + state.demoSeed,
      pain_0_10: state.pain,
      fatigue_0_10: state.fatigue,
      comfort_0_10: state.comfort,
      failure_mode: state.failureMode
    });
    $("subject-pill").textContent = state.activeDataset.subject + " / " + state.activeDataset.session;
    $("kpi-dataset-mode").textContent = "Demo 300s";
    var scrubber = $("fdr-scrubber");
    scrubber.min = "0";
    scrubber.max = "298";
    scrubber.step = "2";
    if (resetScrub) {
      state.scrubSec = 0;
      scrubber.value = "0";
    }
    refreshAllMetricsAndViews();
  }

  function loadGolden10Dataset() {
    state.datasetMode = "golden10";
    var g = Presets.GOLDEN_10_DATASET;
    var pArr = [];
    var flagArr = [];
    var timeline = [];
    for (var i = 0; i < g.cycles.length; i++) {
      var c = g.cycles[i];
      var scored = Engine.scoreKneeGait(c);
      pArr.push(scored.value);
      flagArr.push(Boolean(c.instability_flag));
      timeline.push({
        index: i,
        t_s: i * 30,
        speed_mps: 0.72 + (scored.value * 0.2),
        torque_nm: c.assist_torque_nm,
        rom_deg: c.rom_deg,
        gait_phase: c.stance_fraction,
        stance_fraction: c.stance_fraction,
        hr_bpm: c.hr_bpm,
        p_value: scored.value,
        components: scored.components.slice(0, 5),
        instability_flag: Boolean(c.instability_flag),
        root_cause: c.instability_flag ? "Golden Cycle 8: stability_flag=1, ROM=32 deg, jerk=0.50" : c.label
      });
    }
    var sliding = Engine.computeSlidingATau(pArr, flagArr, 10);
    var pins = [];
    for (var j = 0; j < timeline.length; j++) {
      timeline[j].a_05_w = sliding[j].a_05_w;
      timeline[j].a_07_w = sliding[j].a_07_w;
      timeline[j].instability_alert = sliding[j].instability_alert;
      timeline[j].alert_reason = sliding[j].alert_reason;
      if (timeline[j].instability_flag) {
        pins.push({
          t_s: timeline[j].t_s,
          index: j,
          p_value: timeline[j].p_value,
          a_07_w: sliding[j].a_07_w,
          reason: timeline[j].root_cause
        });
      }
    }

    state.activeDataset = {
      subject: g.subject,
      session: g.session,
      failure_mode: state.failureMode,
      duration_s: 270,
      timeline: timeline,
      p_values: pArr,
      pins: pins,
      summary: {
        n_samples: timeline.length,
        mean_p: pArr.reduce(function (a, b) { return a + b; }, 0.0) / pArr.length,
        a_05: Engine.aTauFraction(pArr, 0.50),
        a_07: Engine.aTauFraction(pArr, 0.70),
        a_085: Engine.aTauFraction(pArr, 0.85),
        k_uniform: Engine.computeKPhi(pArr, Engine.KernelKind.Uniform, 1000),
        k_early: Engine.computeKPhi(pArr, Engine.KernelKind.Early, 1000),
        k_late: Engine.computeKPhi(pArr, Engine.KernelKind.Late, 1000)
      }
    };
    $("subject-pill").textContent = g.subject + " / " + g.session;
    $("kpi-dataset-mode").textContent = "Golden 10";
    var scrubber = $("fdr-scrubber");
    scrubber.min = "0";
    scrubber.max = "270";
    scrubber.step = "30";
    state.scrubSec = 0;
    scrubber.value = "0";
    refreshAllMetricsAndViews();
    addEventLog("LOAD_GOLDEN_10", state.activeDataset.summary.mean_p, state.activeDataset.summary.a_07, "Exact Section 4.10 Golden 10-Cycle target loaded");
  }

  function getSampleAtTime(sec) {
    var tl = state.activeDataset.timeline;
    var bestIdx = 0;
    var bestDist = Infinity;
    for (var i = 0; i < tl.length; i++) {
      var d = Math.abs(tl[i].t_s - sec);
      if (d < bestDist) {
        bestDist = d;
        bestIdx = i;
      }
    }
    return { sample: tl[bestIdx], index: bestIdx };
  }

  function refreshTab1Kpis() {
    var sum = state.activeDataset.summary;
    $("kpi-mean-p").textContent = formatNum(sum.mean_p, 4);
    $("kpi-a05").textContent = (sum.a_05 * 100).toFixed(1) + "%";
    $("kpi-a07").textContent = (sum.a_07 * 100).toFixed(1) + "%";
    $("kpi-a085").textContent = (sum.a_085 * 100).toFixed(1) + "%";
    $("kpi-k-uni").textContent = formatNum(sum.k_uniform, 6);
    $("kpi-k-early").textContent = formatNum(sum.k_early, 6);
    $("kpi-k-late").textContent = formatNum(sum.k_late, 6);
  }

  function drawFdrChart() {
    var canvas = $("fdr-canvas");
    if (!canvas || !canvas.getContext) {
      return;
    }
    var ctx = canvas.getContext("2d");
    var c = getThemeColors();
    var w = canvas.width;
    var h = canvas.height;
    var padL = 48;
    var padR = 20;
    var padT = 22;
    var padB = 34;
    var plotW = w - padL - padR;
    var plotH = h - padT - padB;

    ctx.fillStyle = c.bg;
    ctx.fillRect(0, 0, w, h);

    // Gridlines
    ctx.strokeStyle = c.border;
    ctx.lineWidth = 1;
    ctx.font = "12px monospace";
    ctx.fillStyle = c.muted;
    var yTicks = [0.0, 0.25, 0.50, 0.70, 1.0];
    for (var y = 0; y < yTicks.length; y++) {
      var val = yTicks[y];
      var py = padT + (1.0 - val) * plotH;
      ctx.beginPath();
      ctx.moveTo(padL, py);
      ctx.lineTo(w - padR, py);
      if (val === 0.70) {
        ctx.strokeStyle = c.green;
      } else if (val === 0.50) {
        ctx.strokeStyle = c.amber;
      } else {
        ctx.strokeStyle = c.border;
      }
      ctx.stroke();
      ctx.fillText(val.toFixed(2), 6, py + 4);
    }

    var tl = state.activeDataset.timeline;
    var maxT = Math.max(1, state.activeDataset.duration_s);

    function xForT(t) {
      return padL + (t / maxT) * plotW;
    }
    function yForV(v) {
      return padT + (1.0 - Engine.clamp01(v)) * plotH;
    }

    // Plot A_0.5,w (amber dashed)
    ctx.strokeStyle = c.amber;
    ctx.lineWidth = 1.6;
    ctx.setLineDash([5, 4]);
    ctx.beginPath();
    for (var i = 0; i < tl.length; i++) {
      var x = xForT(tl[i].t_s);
      var yy = yForV(tl[i].a_05_w);
      if (i === 0) ctx.moveTo(x, yy);
      else ctx.lineTo(x, yy);
    }
    ctx.stroke();

    // Plot A_0.7,w (green solid thin)
    ctx.strokeStyle = c.green;
    ctx.lineWidth = 2.0;
    ctx.setLineDash([]);
    ctx.beginPath();
    for (i = 0; i < tl.length; i++) {
      x = xForT(tl[i].t_s);
      yy = yForV(tl[i].a_07_w);
      if (i === 0) ctx.moveTo(x, yy);
      else ctx.lineTo(x, yy);
    }
    ctx.stroke();

    // Plot p(x) (accent bold)
    ctx.strokeStyle = c.accent;
    ctx.lineWidth = 2.8;
    ctx.beginPath();
    for (i = 0; i < tl.length; i++) {
      x = xForT(tl[i].t_s);
      yy = yForV(tl[i].p_value);
      if (i === 0) ctx.moveTo(x, yy);
      else ctx.lineTo(x, yy);
    }
    ctx.stroke();

    // Instability pins
    var pins = state.activeDataset.pins;
    for (i = 0; i < pins.length; i++) {
      var px = xForT(pins[i].t_s);
      var ppy = yForV(pins[i].p_value);
      ctx.fillStyle = c.red;
      ctx.beginPath();
      ctx.arc(px, ppy, 6, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = c.text;
      ctx.fillText("!", px - 3, ppy - 10);
    }

    // Playhead cursor
    var curX = xForT(state.scrubSec);
    ctx.strokeStyle = c.text;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(curX, padT);
    ctx.lineTo(curX, h - padB);
    ctx.stroke();

    // Legend
    ctx.fillStyle = c.accent;
    ctx.fillText("p(x)", padL + 8, 15);
    ctx.fillStyle = c.green;
    ctx.fillText("A_0.7,w", padL + 60, 15);
    ctx.fillStyle = c.amber;
    ctx.fillText("A_0.5,w", padL + 135, 15);
    ctx.fillStyle = c.red;
    ctx.fillText("Instability Pin", padL + 215, 15);
  }

  function refreshTab2Fdr() {
    var found = getSampleAtTime(state.scrubSec);
    var s = found.sample;
    $("fdr-time-badge").textContent = "t = " + s.t_s + " s / " + state.activeDataset.duration_s + " s";
    $("fdr-p").textContent = formatNum(s.p_value, 4);
    $("fdr-a05").textContent = (s.a_05_w * 100).toFixed(1) + "%";
    $("fdr-a07").textContent = (s.a_07_w * 100).toFixed(1) + "%";
    $("fdr-speed").textContent = s.speed_mps.toFixed(2) + " m/s";
    $("fdr-torque").textContent = s.torque_nm.toFixed(1) + " Nm";
    $("fdr-rom").textContent = s.rom_deg.toFixed(1) + " deg";
    $("fdr-phase").textContent = s.gait_phase.toFixed(2);
    $("fdr-hr").textContent = s.hr_bpm.toFixed(0) + " bpm";

    var pinsList = $("fdr-pins-list");
    while (pinsList.firstChild) {
      pinsList.removeChild(pinsList.firstChild);
    }
    var pins = state.activeDataset.pins;
    $("fdr-pins-count").textContent = pins.length + " pins";
    if (pins.length === 0) {
      var noneSpan = document.createElement("span");
      noneSpan.className = "helper-text";
      noneSpan.textContent = "No instability pins triggered in this dataset.";
      pinsList.appendChild(noneSpan);
    } else {
      for (var i = 0; i < pins.length; i++) {
        (function (pin, idx) {
          var btn = document.createElement("button");
          btn.type = "button";
          btn.className = "pin-btn" + (state.selectedPinIndex === idx ? " is-active" : "");
          btn.textContent = "Pin @" + pin.t_s + "s (p=" + pin.p_value.toFixed(3) + ")";
          btn.addEventListener("click", function () {
            state.selectedPinIndex = idx;
            state.scrubSec = pin.t_s;
            $("fdr-scrubber").value = String(pin.t_s);
            $("fdr-root-cause-text").textContent = "@" + pin.t_s + "s: " + pin.reason;
            refreshTab2Fdr();
          });
          pinsList.appendChild(btn);
        })(pins[i], i);
      }
    }
    if (s.root_cause) {
      $("fdr-root-cause-text").textContent = "@" + s.t_s + "s: " + s.root_cause;
    }
    drawFdrChart();
  }

  function refreshTab3Arcade() {
    var sum = state.activeDataset.summary;
    var a07 = sum.a_07;
    var pct = (a07 * 100).toFixed(1) + "%";
    $("arcade-a07-pct").textContent = pct;
    $("arcade-session-badge").textContent = state.activeDataset.session;

    var weatherEl = $("arcade-weather-icon");
    var zoneBadge = $("arcade-zone-badge");
    var zoneLabel = $("arcade-zone-label");

    if (a07 >= 0.70) {
      weatherEl.textContent = "SUN";
      weatherEl.className = "weather-glyph weather-glyph--green";
      zoneBadge.textContent = "GREEN TIME (>= 70%)";
      zoneBadge.className = "badge badge--green";
      zoneLabel.textContent = "Strong high-autonomy band (>= 0.70 threshold).";
    } else if (a07 >= 0.40) {
      weatherEl.textContent = "PARTLY";
      weatherEl.className = "weather-glyph weather-glyph--amber";
      zoneBadge.textContent = "TRANSITION (40-69%)";
      zoneBadge.className = "badge badge--amber";
      zoneLabel.textContent = "Moderate autonomy; building consistency toward 0.70 Green Time.";
    } else {
      weatherEl.textContent = "CLOUDY";
      weatherEl.className = "weather-glyph weather-glyph--red";
      zoneBadge.textContent = "ASSIST HEAVY (< 40%)";
      zoneBadge.className = "badge badge--red";
      zoneLabel.textContent = "High assistance or instability events detected (< 0.40).";
    }

    var alertsCount = state.activeDataset.timeline.filter(function (item) {
      return item.instability_alert;
    }).length;

    $("arcade-k-uni").textContent = formatNum(sum.k_uniform, 4);
    $("arcade-k-early").textContent = formatNum(sum.k_early, 4);
    $("arcade-k-late").textContent = formatNum(sum.k_late, 4);
    $("arcade-alerts").textContent = String(alertsCount);

    $("arcade-plain-summary").textContent =
      "Across " + sum.n_samples + " recorded samples in " + state.activeDataset.session +
      ", " + pct + " of strides cleared the A_0.70 Green-Time autonomy bar with mean p(x)=" +
      sum.mean_p.toFixed(3) + ". Bandpass mass K_early@0.70=" + sum.k_early.toFixed(3) +
      " and K_late@0.85=" + sum.k_late.toFixed(3) +
      ". This summary is strictly advisory (non-clinical instrumentation).";

    // Gauge Canvas
    var canvas = $("arcade-gauge-canvas");
    if (canvas && canvas.getContext) {
      var ctx = canvas.getContext("2d");
      var c = getThemeColors();
      var w = canvas.width;
      var h = canvas.height;
      ctx.fillStyle = c.bg;
      ctx.fillRect(0, 0, w, h);

      var barX = 24;
      var barY = 30;
      var barW = w - 48;
      var barH = 38;

      ctx.fillStyle = c.surface;
      ctx.fillRect(barX, barY, barW, barH);
      ctx.strokeStyle = c.border;
      ctx.lineWidth = 2;
      ctx.strokeRect(barX, barY, barW, barH);

      var fillColor = a07 >= 0.70 ? c.green : (a07 >= 0.40 ? c.amber : c.red);
      ctx.fillStyle = fillColor;
      ctx.fillRect(barX + 2, barY + 2, Math.max(4, (barW - 4) * Engine.clamp01(a07)), barH - 4);

      // Threshold ticks 0.40 and 0.70
      var marks = [{ v: 0.40, label: "0.40" }, { v: 0.70, label: "0.70" }];
      ctx.font = "12px monospace";
      for (var m = 0; m < marks.length; m++) {
        var mx = barX + marks[m].v * barW;
        ctx.strokeStyle = c.text;
        ctx.beginPath();
        ctx.moveTo(mx, barY - 6);
        ctx.lineTo(mx, barY + barH + 6);
        ctx.stroke();
        ctx.fillStyle = c.text;
        ctx.fillText(marks[m].label, mx - 14, barY + barH + 22);
      }
    }

    // Personal-best badges
    var longestStreak = 0;
    var curStreak = 0;
    var tl = state.activeDataset.timeline;
    for (var i = 0; i < tl.length; i++) {
      if (tl[i].p_value > 0.70) {
        curStreak += 1;
        if (curStreak > longestStreak) longestStreak = curStreak;
      } else {
        curStreak = 0;
      }
    }
    var badges = [
      { title: "Green-Time Crown", earned: a07 >= 0.70, detail: "A_0.70 = " + pct + " (target >= 70%)" },
      { title: "Smooth Stride Streak", earned: longestStreak >= 5, detail: "Longest p > 0.70 streak: " + longestStreak + " samples" },
      { title: "High-Bar Finisher", earned: sum.a_085 >= 0.35, detail: "A_0.85 = " + (sum.a_085 * 100).toFixed(1) + "%" },
      { title: "Clean Stability Block", earned: state.activeDataset.pins.length <= 2, detail: state.activeDataset.pins.length + " instability markers logged" }
    ];
    var grid = $("arcade-badges-grid");
    while (grid.firstChild) {
      grid.removeChild(grid.firstChild);
    }
    for (var b = 0; b < badges.length; b++) {
      var card = document.createElement("div");
      card.className = "arcade-badge-card" + (badges[b].earned ? " is-earned" : "");
      var title = document.createElement("strong");
      title.textContent = (badges[b].earned ? "[EARNED] " : "[IN PROGRESS] ") + badges[b].title;
      var desc = document.createElement("span");
      desc.className = "helper-text";
      desc.textContent = badges[b].detail;
      card.appendChild(title);
      card.appendChild(desc);
      grid.appendChild(card);
    }
  }

  function renderComponentProgress(containerId, labels, values, weights) {
    var box = $(containerId);
    while (box.firstChild) {
      box.removeChild(box.firstChild);
    }
    for (var i = 0; i < labels.length; i++) {
      var row = document.createElement("div");
      row.className = "comp-row";
      var lbl = document.createElement("span");
      lbl.textContent = labels[i] + " (w=" + weights[i].toFixed(2) + ")";
      var prog = document.createElement("progress");
      prog.className = "comp-progress";
      prog.max = 100;
      prog.value = Math.round(values[i] * 100);
      var num = document.createElement("strong");
      num.textContent = values[i].toFixed(3);
      row.appendChild(lbl);
      row.appendChild(prog);
      row.appendChild(num);
      box.appendChild(row);
    }
  }

  function refreshTab4UniversalDock() {
    var stsInput = {
      symmetry: parseFloat($("sts-symmetry").value),
      smoothness: parseFloat($("sts-smoothness").value),
      rom_deg: parseFloat($("sts-rom").value),
      stability: parseFloat($("sts-stability").value),
      pain_0_10: parseFloat($("sts-pain").value),
      fatigue_0_10: parseFloat($("sts-fatigue").value)
    };
    var ugInput = {
      symmetry: parseFloat($("ug-symmetry").value),
      smoothness: parseFloat($("ug-smoothness").value),
      rom_deg: parseFloat($("ug-rom").value),
      effort_stability: parseFloat($("ug-effort").value),
      pain_0_10: parseFloat($("ug-pain").value),
      fatigue_0_10: parseFloat($("ug-fatigue").value)
    };

    var stsScore = Engine.scoreSitToStand(stsInput);
    var ugScore = Engine.scoreUnassistedGait(ugInput);
    $("sts-score-badge").textContent = "p = " + stsScore.value.toFixed(4);
    $("ug-score-badge").textContent = "p = " + ugScore.value.toFixed(4);

    renderComponentProgress(
      "sts-components",
      ["Symmetry", "Smoothness", "ROM (/90)", "Stability", "Comfort"],
      stsScore.components,
      Engine.SIT_TO_STAND_WEIGHTS
    );
    renderComponentProgress(
      "ug-components",
      ["Symmetry", "Smoothness", "ROM (/60)", "Effort Stab", "Comfort"],
      ugScore.components,
      Engine.UNASSISTED_GAIT_WEIGHTS
    );

    var assistedMean = state.activeDataset ? state.activeDataset.summary.mean_p : 0.80;
    var transfer = Engine.computeTransferComparison({ value: assistedMean }, ugScore);
    $("dock-assisted-score").textContent = transfer.assisted_score.toFixed(4);
    $("dock-unassisted-score").textContent = transfer.unassisted_score.toFixed(4);
    $("dock-transfer-delta").textContent = (transfer.transfer_delta >= 0 ? "+" : "") + transfer.transfer_delta.toFixed(4);
    $("dock-retention-ratio").textContent = (transfer.retention_ratio * 100).toFixed(1) + "%";
    $("transfer-retention-badge").textContent = "Retention " + (transfer.retention_ratio * 100).toFixed(1) + "%";

    // Trajectory Canvas
    var canvas = $("dock-trajectory-canvas");
    if (canvas && canvas.getContext) {
      var ctx = canvas.getContext("2d");
      var c = getThemeColors();
      var w = canvas.width;
      var h = canvas.height;
      var padL = 52;
      var padR = 24;
      var padT = 26;
      var padB = 34;
      var plotW = w - padL - padR;
      var plotH = h - padT - padB;

      ctx.fillStyle = c.bg;
      ctx.fillRect(0, 0, w, h);

      var sessions = Presets.UNIVERSAL_DOCK_PRESETS.trajectory_sessions.slice();
      sessions.push({
        session: "LIVE",
        assisted: transfer.assisted_score,
        unassisted: transfer.unassisted_score
      });

      ctx.font = "12px monospace";
      for (var y = 0; y <= 4; y++) {
        var val = y * 0.25;
        var py = padT + (1 - val) * plotH;
        ctx.strokeStyle = c.border;
        ctx.beginPath();
        ctx.moveTo(padL, py);
        ctx.lineTo(w - padR, py);
        ctx.stroke();
        ctx.fillStyle = c.muted;
        ctx.fillText(val.toFixed(2), 8, py + 4);
      }

      var stepX = plotW / Math.max(1, sessions.length - 1);
      // Assisted line
      ctx.strokeStyle = c.accent;
      ctx.lineWidth = 3;
      ctx.beginPath();
      for (var i = 0; i < sessions.length; i++) {
        var sx = padL + i * stepX;
        var sy = padT + (1 - sessions[i].assisted) * plotH;
        if (i === 0) ctx.moveTo(sx, sy);
        else ctx.lineTo(sx, sy);
      }
      ctx.stroke();

      // Unassisted line
      ctx.strokeStyle = c.green;
      ctx.lineWidth = 3;
      ctx.beginPath();
      for (i = 0; i < sessions.length; i++) {
        sx = padL + i * stepX;
        sy = padT + (1 - sessions[i].unassisted) * plotH;
        if (i === 0) ctx.moveTo(sx, sy);
        else ctx.lineTo(sx, sy);
      }
      ctx.stroke();

      for (i = 0; i < sessions.length; i++) {
        sx = padL + i * stepX;
        ctx.fillStyle = c.accent;
        ctx.beginPath();
        ctx.arc(sx, padT + (1 - sessions[i].assisted) * plotH, 5, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = c.green;
        ctx.beginPath();
        ctx.arc(sx, padT + (1 - sessions[i].unassisted) * plotH, 5, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = c.text;
        ctx.fillText(sessions[i].session, sx - 14, h - 10);
      }

      ctx.fillStyle = c.accent;
      ctx.fillText("Assisted p(x)", padL + 8, 16);
      ctx.fillStyle = c.green;
      ctx.fillText("Unassisted p(x)", padL + 130, 16);
    }
  }

  function parseCsvLine(line) {
    var out = [];
    var cur = "";
    var inQuotes = false;
    for (var i = 0; i < line.length; i++) {
      var ch = line.charAt(i);
      if (ch === "\"") {
        inQuotes = !inQuotes;
      } else if (ch === "," && !inQuotes) {
        out.push(cur);
        cur = "";
      } else {
        cur += ch;
      }
    }
    out.push(cur);
    return out;
  }

  function populateBomTable() {
    var lines = Presets.REV_A_BOM_CSV.split("\n");
    var tbody = $("bom-table-body");
    while (tbody.firstChild) {
      tbody.removeChild(tbody.firstChild);
    }
    var count = 0;
    for (var i = 1; i < lines.length; i++) {
      if (!lines[i].trim()) continue;
      var cols = parseCsvLine(lines[i]);
      if (cols.length < 8) continue;
      count += 1;
      var tr = document.createElement("tr");
      var pick = [cols[0], cols[1], cols[2], cols[4], "$" + cols[6], cols[7]];
      for (var c = 0; c < pick.length; c++) {
        var td = document.createElement("td");
        td.textContent = pick[c];
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }
    $("bom-total-badge").textContent = count + " Line Items";
  }

  function downloadBlob(filename, content, mimeType) {
    var blob = new Blob([content], { type: mimeType });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () {
      URL.revokeObjectURL(url);
    }, 500);
  }

  function refreshAllMetricsAndViews() {
    updateFrontPanelLeds();
    refreshTab1Kpis();
    refreshTab2Fdr();
    refreshTab3Arcade();
    refreshTab4UniversalDock();
  }

  function switchTab(tabNum) {
    state.activeTab = tabNum;
    var btns = document.querySelectorAll(".tab-btn");
    var panels = document.querySelectorAll(".tab-panel");
    for (var i = 0; i < btns.length; i++) {
      var active = Number(btns[i].getAttribute("data-tab")) === tabNum;
      btns[i].classList.toggle("is-active", active);
      btns[i].setAttribute("aria-selected", active ? "true" : "false");
    }
    for (var p = 0; p < panels.length; p++) {
      var pActive = panels[p].id === "tab-panel-" + tabNum;
      panels[p].classList.toggle("is-active", pActive);
      panels[p].hidden = !pActive;
    }
    refreshAllMetricsAndViews();
  }

  function bindEvents() {
    var tabBtns = document.querySelectorAll(".tab-btn");
    for (var i = 0; i < tabBtns.length; i++) {
      (function (btn) {
        btn.addEventListener("click", function () {
          switchTab(Number(btn.getAttribute("data-tab")));
        });
      })(tabBtns[i]);
    }

    $("theme-toggle").addEventListener("click", function () {
      state.theme = state.theme === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", state.theme);
      $("theme-toggle").textContent = state.theme === "dark" ? "Light Daylight Vellum" : "Dark Nocturnal";
      $("theme-toggle").setAttribute("aria-pressed", state.theme === "light" ? "true" : "false");
      refreshAllMetricsAndViews();
    });

    $("hw-power-btn").addEventListener("click", function () {
      state.powerOn = !state.powerOn;
      if (!state.powerOn) {
        state.sessionActive = false;
        state.blockActive = false;
      }
      updateFrontPanelLeds();
      addEventLog(state.powerOn ? "POWER_ON" : "POWER_OFF", null, null, "Hardware pushbutton toggled");
    });

    $("btn-start-session").addEventListener("click", function () {
      state.powerOn = true;
      state.sessionActive = true;
      state.blockActive = false;
      updateFrontPanelLeds();
      addEventLog("START_SESSION", state.activeDataset.summary.mean_p, state.activeDataset.summary.a_07, "Session initialized (listen-only)");
    });

    $("btn-start-block").addEventListener("click", function () {
      state.powerOn = true;
      state.sessionActive = true;
      state.blockActive = true;
      updateFrontPanelLeds();
      addEventLog("START_BLOCK", state.activeDataset.summary.mean_p, state.activeDataset.summary.a_07, "Block capture started (LOG blinking green)");
    });

    $("btn-end-block").addEventListener("click", function () {
      state.blockActive = false;
      updateFrontPanelLeds();
      addEventLog("END_BLOCK", state.activeDataset.summary.mean_p, state.activeDataset.summary.a_07, "Block flushed to cartridge summary");
    });

    $("btn-instability").addEventListener("click", function () {
      var found = getSampleAtTime(state.scrubSec);
      found.sample.instability_flag = true;
      found.sample.root_cause = "Manual staff instability pin @" + found.sample.t_s + "s";
      state.activeDataset.pins.push({
        t_s: found.sample.t_s,
        index: found.index,
        p_value: found.sample.p_value,
        a_07_w: found.sample.a_07_w,
        reason: found.sample.root_cause
      });
      refreshAllMetricsAndViews();
      addEventLog("MANUAL_INSTABILITY", found.sample.p_value, found.sample.a_07_w, found.sample.root_cause);
    });

    $("btn-demo-session").addEventListener("click", function () {
      state.demoSeed += 17;
      state.powerOn = true;
      state.sessionActive = true;
      loadDemoDataset(true);
      addEventLog("TRY_DEMO_SESSION", state.activeDataset.summary.mean_p, state.activeDataset.summary.a_07, "Generated synthetic 300s scenario seed=" + state.demoSeed);
    });

    $("btn-golden-10").addEventListener("click", function () {
      state.powerOn = true;
      state.sessionActive = true;
      loadGolden10Dataset();
    });

    $("failure-mode-select").addEventListener("change", function (ev) {
      state.failureMode = ev.target.value;
      if (state.datasetMode === "demo") {
        loadDemoDataset(false);
      } else {
        updateFrontPanelLeds();
      }
      addEventLog("FAILURE_SIM_" + state.failureMode.toUpperCase(), null, null, "Simulated mode: " + state.failureMode);
    });

    $("fdr-scrubber").addEventListener("input", function (ev) {
      state.scrubSec = Number(ev.target.value);
      refreshTab2Fdr();
    });

    $("fdr-reset-btn").addEventListener("click", function () {
      if (state.playingRewind) {
        clearInterval(state.rewindTimer);
        state.playingRewind = false;
        $("fdr-play-btn").textContent = "Play Rewind";
      }
      state.scrubSec = 0;
      $("fdr-scrubber").value = "0";
      refreshTab2Fdr();
    });

    $("fdr-play-btn").addEventListener("click", function () {
      if (state.playingRewind) {
        clearInterval(state.rewindTimer);
        state.playingRewind = false;
        $("fdr-play-btn").textContent = "Play Rewind";
      } else {
        state.playingRewind = true;
        $("fdr-play-btn").textContent = "Pause Rewind";
        state.rewindTimer = setInterval(function () {
          var step = Number($("fdr-scrubber").step) || 2;
          var maxVal = Number($("fdr-scrubber").max) || 298;
          state.scrubSec += step;
          if (state.scrubSec > maxVal) {
            state.scrubSec = 0;
          }
          $("fdr-scrubber").value = String(state.scrubSec);
          refreshTab2Fdr();
        }, 250);
      }
    });

    var dockInputs = document.querySelectorAll("#sts-form input, #ug-form input");
    for (var d = 0; d < dockInputs.length; d++) {
      dockInputs[d].addEventListener("input", refreshTab4UniversalDock);
    }

    $("btn-download-scad").addEventListener("click", function () {
      downloadBlob("am1_enclosure.scad", Presets.REV_A_SCAD_SOURCE, "text/plain;charset=utf-8");
    });

    $("btn-download-bom").addEventListener("click", function () {
      downloadBlob("REV_A_BOM.csv", Presets.REV_A_BOM_CSV, "text/csv;charset=utf-8");
    });

    var canSamples = document.querySelectorAll("[data-can-sample]");
    for (var cs = 0; cs < canSamples.length; cs++) {
      (function (btn) {
        btn.addEventListener("click", function () {
          var key = btn.getAttribute("data-can-sample");
          $("can-hex-input").value = Presets.CAN_UDP_SAMPLES[key];
          var res = Engine.decodeCanPacket($("can-hex-input").value);
          $("can-decode-output").textContent = JSON.stringify(res, null, 2);
        });
      })(canSamples[cs]);
    }

    $("btn-decode-can").addEventListener("click", function () {
      var res = Engine.decodeCanPacket($("can-hex-input").value);
      $("can-decode-output").textContent = JSON.stringify(res, null, 2);
    });

    var udpSamples = document.querySelectorAll("[data-udp-sample]");
    for (var us = 0; us < udpSamples.length; us++) {
      (function (btn) {
        btn.addEventListener("click", function () {
          var key = btn.getAttribute("data-udp-sample");
          $("udp-hex-input").value = Presets.CAN_UDP_SAMPLES[key];
          var res = Engine.decodeUdpPacket($("udp-hex-input").value);
          $("udp-decode-output").textContent = JSON.stringify(res, null, 2);
        });
      })(udpSamples[us]);
    }

    $("btn-decode-udp").addEventListener("click", function () {
      var res = Engine.decodeUdpPacket($("udp-hex-input").value);
      $("udp-decode-output").textContent = JSON.stringify(res, null, 2);
    });
  }

  function init() {
    buildTapScales();
    populateBomTable();
    bindEvents();
    loadDemoDataset(true);
    $("can-hex-input").value = Presets.CAN_UDP_SAMPLES.can_16b_0x100;
    $("can-decode-output").textContent = JSON.stringify(Engine.decodeCanPacket($("can-hex-input").value), null, 2);
    $("udp-hex-input").value = Presets.CAN_UDP_SAMPLES.udp_32b_event;
    $("udp-decode-output").textContent = JSON.stringify(Engine.decodeUdpPacket($("udp-hex-input").value), null, 2);
    addEventLog("BOOT_COMPLETE", state.activeDataset.summary.mean_p, state.activeDataset.summary.a_07, "Offline zero-CDN studio initialized");
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
}());
