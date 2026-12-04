(function () {
  "use strict";

  const Engine = globalThis.GEMEngine;
  const Presets = globalThis.GEMPresets;
  const CARTRIDGE = Presets.CARTRIDGE;

  const THEMES = ["gem-color", "sm124-mono", "dark-nocturnal"];
  const THEME_LABELS = {
    "gem-color": "THEME: GEM COLOR",
    "sm124-mono": "THEME: SM124 1-BIT MONO",
    "dark-nocturnal": "THEME: DARK NOCTURNAL"
  };

  const AppState = {
    theme: "gem-color",
    aesLayout: "single",
    activeWindow: "vdi",
    compactWin: false,
    showClipOverlay: false,
    sessionId: "week3_day2",
    domain: "knee_gait",
    lens: "early",
    docView: "summary",
    selectedPFile: "S07W3D2K.P",
    customSliceOverride: null,
    hoverTau: null,
    streamTimer: null,
    ringCapacity: 20,
    ringBuffer: [],
    draggedWindowId: null,
    alertLog: [
      "[BOOT] Mounted Autonomy Cartridge v1 (subj07, 4 sessions, 14 *.P files).",
      "[CAL] Early knee weight sum verified = 1.00 (w_load = 0.20).",
      "[PARITY] Strict A_tau (p > tau) and 21-pt K_uniform_21pt enabled."
    ]
  };

  function getCanvasPalette() {
    if (AppState.theme === "sm124-mono") {
      return {
        bg: "#ffffff",
        ink: "#000000",
        grid: "#000000",
        col50: "#000000",
        col70: "#000000",
        col85: "#000000",
        stop: "#000000",
        warn: "#000000",
        activeDot: "#000000",
        inactiveDot: "#ffffff"
      };
    }
    if (AppState.theme === "dark-nocturnal") {
      return {
        bg: "#121820",
        ink: "#eef4f8",
        grid: "#7a8fa0",
        col50: "#5edbd0",
        col70: "#66ccf2",
        col85: "#e09be0",
        stop: "#ff7a7a",
        warn: "#ffb84d",
        activeDot: "#ff7a7a",
        inactiveDot: "#121820"
      };
    }
    return {
      bg: "#ffffff",
      ink: "#10161a",
      grid: "#6b7d87",
      col50: "#155f64",
      col70: "#0b5d7a",
      col85: "#6b2d5c",
      stop: "#9e1919",
      warn: "#8c3d00",
      activeDot: "#9e1919",
      inactiveDot: "#ffffff"
    };
  }

  function isWindowVisible(winName) {
    return AppState.aesLayout === "tiled" || AppState.activeWindow === winName;
  }

  function pFileKeyFor(sessionId, domain) {
    const scode = {
      week2_day1: "W2D1",
      week2_day3: "W2D3",
      week3_day2: "W3D2",
      week4_day1: "W4D1"
    }[sessionId] || "W3D2";
    const dcode = {
      knee_gait: "K",
      ankle_gait: "A",
      arm_reach: "R",
      task_walk_carry_place: "T"
    }[domain] || "K";
    const candidate = "S07" + scode + dcode + ".P";
    if (CARTRIDGE.p_files[candidate]) return candidate;
    return "S07" + scode + "K.P";
  }

  function getActivePData() {
    if (AppState.customSliceOverride) {
      return AppState.customSliceOverride;
    }
    const fname = pFileKeyFor(AppState.sessionId, AppState.domain);
    AppState.selectedPFile = fname;
    const raw = CARTRIDGE.p_files[fname] || "";
    const parsed = Engine.parsePFile(raw);
    return {
      filename: fname,
      rawText: raw,
      patient: parsed.meta.patient,
      session: parsed.meta.session,
      p_type: parsed.meta.p_type,
      phase: parsed.meta.phase,
      vals: parsed.vals
    };
  }

  function createVdiPattern(ctx, kind, inkColor, bgColor) {
    const pCan = document.createElement("canvas");
    pCan.width = 8;
    pCan.height = 8;
    const pCtx = pCan.getContext("2d");
    pCtx.fillStyle = bgColor;
    pCtx.fillRect(0, 0, 8, 8);
    pCtx.fillStyle = inkColor;

    if (kind === "dots") {
      for (let y = 0; y < 8; y += 2) {
        for (let x = y % 4 === 0 ? 0 : 1; x < 8; x += 2) {
          pCtx.fillRect(x, y, 1, 1);
        }
      }
    } else if (kind === "diag") {
      for (let i = -8; i < 16; i += 4) {
        pCtx.beginPath();
        pCtx.moveTo(i, 8);
        pCtx.lineTo(i + 8, 0);
        pCtx.lineWidth = 1.4;
        pCtx.strokeStyle = inkColor;
        pCtx.stroke();
      }
    } else if (kind === "cross") {
      pCtx.strokeStyle = inkColor;
      pCtx.lineWidth = 1;
      pCtx.beginPath();
      pCtx.moveTo(0, 0);
      pCtx.lineTo(8, 8);
      pCtx.moveTo(8, 0);
      pCtx.lineTo(0, 8);
      pCtx.stroke();
    } else {
      pCtx.fillRect(0, 0, 8, 8);
    }
    return ctx.createPattern(pCan, "repeat");
  }

  function renderVdiMainCanvas(data) {
    const canvas = document.getElementById("vdiMainCanvas");
    if (!canvas || !canvas.parentElement) return;
    const rect = canvas.parentElement.getBoundingClientRect();
    if (rect.width < 20 || rect.height < 20) return;

    const dpr = window.devicePixelRatio || 1;
    const W = Math.max(300, Math.floor(rect.width));
    const H = Math.max(220, Math.floor(rect.height));
    canvas.width = W * dpr;
    canvas.height = H * dpr;
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const pal = getCanvasPalette();
    ctx.fillStyle = pal.bg;
    ctx.fillRect(0, 0, W, H);

    const vals = data.vals;
    const a50 = Engine.computeATau(vals, 0.50);
    const a70 = Engine.computeATau(vals, 0.70);
    const a85 = Engine.computeATau(vals, 0.85);

    const splitX = Math.floor(W * 0.42);
    const topY = 30;
    const baseY = H - 42;
    const chartH = Math.max(80, baseY - topY);

    ctx.fillStyle = pal.ink;
    ctx.font = "bold 11px monospace";
    ctx.fillText("v_bar() A_tau COVERAGE", 12, 17);

    const bars = [
      { label: "t=0.50", sub: "Safety", frac: a50.fraction, pat: "dots", color: pal.col50 },
      { label: "t=0.70", sub: "Target", frac: a70.fraction, pat: "diag", color: pal.col70 },
      { label: "t=0.85", sub: "Mastery", frac: a85.fraction, pat: "cross", color: pal.col85 }
    ];

    const availLeftW = splitX - 24;
    const barGap = Math.max(10, Math.floor(availLeftW * 0.08));
    const barW = Math.max(24, Math.floor((availLeftW - barGap * 2) / 3));

    bars.forEach(function (b, idx) {
      const bx = 12 + idx * (barW + barGap);
      const bh = Math.round(b.frac * chartH);
      const by = baseY - bh;

      ctx.strokeStyle = pal.ink;
      ctx.lineWidth = 1.5;
      ctx.strokeRect(bx, topY, barW, chartH);

      if (bh > 0) {
        ctx.fillStyle = createVdiPattern(ctx, b.pat, b.color, pal.bg);
        ctx.fillRect(bx, by, barW, bh);
        ctx.strokeStyle = b.color;
        ctx.lineWidth = 2;
        ctx.strokeRect(bx, by, barW, bh);
      }

      const pctStr = Math.round(b.frac * 100) + "%";
      const pctY = Math.max(topY + 14, by - 5);
      ctx.font = "bold 11px monospace";
      const tw = ctx.measureText(pctStr).width + 6;
      ctx.fillStyle = pal.bg;
      ctx.fillRect(bx + barW / 2 - tw / 2, pctY - 10, tw, 13);
      ctx.fillStyle = pal.ink;
      ctx.textAlign = "center";
      ctx.fillText(pctStr, bx + barW / 2, pctY);
      ctx.font = "11px monospace";
      ctx.fillText(b.label, bx + barW / 2, baseY + 15);
      ctx.font = "10px monospace";
      ctx.fillText(b.sub, bx + barW / 2, baseY + 28);
    });
    ctx.textAlign = "left";

    const px0 = splitX + 18;
    const pw = Math.max(100, W - px0 - 16);

    ctx.fillStyle = pal.ink;
    ctx.font = "bold 11px monospace";
    ctx.fillText("v_pline() SURVIVAL CURVE A_tau(p)", px0, 17);

    ctx.strokeStyle = pal.ink;
    ctx.lineWidth = 1.5;
    ctx.strokeRect(px0, topY, pw, chartH);

    ctx.save();
    ctx.setLineDash([2, 4]);
    ctx.strokeStyle = pal.grid;
    ctx.lineWidth = 1;
    [0.25, 0.50, 0.75].forEach(function (g) {
      const gy = baseY - g * chartH;
      ctx.beginPath();
      ctx.moveTo(px0, gy);
      ctx.lineTo(px0 + pw, gy);
      ctx.stroke();
    });

    [0.50, 0.70, 0.85].forEach(function (t) {
      const tx = px0 + t * pw;
      ctx.beginPath();
      ctx.moveTo(tx, topY);
      ctx.lineTo(tx, baseY);
      ctx.stroke();
      ctx.fillStyle = pal.ink;
      ctx.font = "10px monospace";
      ctx.fillText(t.toFixed(2), tx - 12, baseY + 14);
    });
    ctx.restore();

    ctx.beginPath();
    for (let k = 0; k <= 40; k++) {
      const tau = k / 40;
      const frac = Engine.computeATau(vals, tau).fraction;
      const cx = px0 + tau * pw;
      const cy = baseY - frac * chartH;
      if (k === 0) ctx.moveTo(cx, cy);
      else ctx.lineTo(cx, cy);
    }
    ctx.strokeStyle = AppState.lens === "late" ? pal.col85 : pal.col70;
    ctx.lineWidth = 2.6;
    ctx.stroke();

    if (AppState.hoverTau !== null) {
      const ht = Engine.clamp01(AppState.hoverTau);
      const hFrac = Engine.computeATau(vals, ht).fraction;
      const hx = px0 + ht * pw;
      const hy = baseY - hFrac * chartH;
      ctx.save();
      ctx.setLineDash([3, 3]);
      ctx.strokeStyle = pal.stop;
      ctx.beginPath();
      ctx.moveTo(hx, topY);
      ctx.lineTo(hx, baseY);
      ctx.moveTo(px0, hy);
      ctx.lineTo(px0 + pw, hy);
      ctx.stroke();
      ctx.restore();
      ctx.fillStyle = pal.stop;
      ctx.beginPath();
      ctx.arc(hx, hy, 4, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.fillStyle = pal.ink;
    ctx.font = "10px monospace";
    ctx.fillText("0.0", px0 - 2, baseY + 14);
    ctx.fillText("1.0", px0 + pw - 14, baseY + 14);
    ctx.fillText("Threshold tau ->", px0 + pw / 2 - 42, baseY + 29);

    if (AppState.showClipOverlay) {
      ctx.save();
      ctx.strokeStyle = pal.stop;
      ctx.lineWidth = 2;
      ctx.setLineDash([6, 4]);
      ctx.strokeRect(6, 6, Math.floor(W * 0.66), H - 12);
      ctx.strokeRect(Math.floor(W * 0.66) + 4, 58, Math.floor(W * 0.32), H - 64);
      ctx.fillStyle = pal.bg;
      ctx.fillRect(Math.floor(W * 0.66) + 6, 8, Math.floor(W * 0.32) - 4, 46);
      ctx.strokeRect(Math.floor(W * 0.66) + 6, 8, Math.floor(W * 0.32) - 4, 46);
      ctx.fillStyle = pal.stop;
      ctx.font = "bold 10px monospace";
      ctx.fillText("ACC MASKED", Math.floor(W * 0.66) + 12, 24);
      ctx.fillText("WF_FIRST/NEXTXYWH", Math.floor(W * 0.66) + 12, 40);
      ctx.restore();
    }

    canvas._plotBounds = { px0: px0, pw: pw, topY: topY, baseY: baseY };
  }

  function renderTrendCanvas() {
    const canvas = document.getElementById("vdiTrendCanvas");
    if (!canvas || !canvas.parentElement) return;
    const rect = canvas.parentElement.getBoundingClientRect();
    if (rect.width < 20 || rect.height < 20) return;

    const dpr = window.devicePixelRatio || 1;
    const W = Math.max(260, Math.floor(rect.width));
    const H = Math.max(220, Math.floor(rect.height));
    canvas.width = W * dpr;
    canvas.height = H * dpr;
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const pal = getCanvasPalette();
    ctx.fillStyle = pal.bg;
    ctx.fillRect(0, 0, W, H);

    const sessions = CARTRIDGE.profile.sessions;
    const dom = AppState.domain;
    document.getElementById("trendDomainTag").textContent = dom;

    const points = sessions.map(function (s, idx) {
      const grp = s.summary.per_event_group.find(function (g) {
        return g.p_type === dom;
      }) || s.summary.per_event_group[0];
      return {
        sid: s.session_id,
        short: s.session_id.replace("week", "W").replace("_day", "D"),
        a70: grp.A_tau["0.70"],
        kEarly: grp.K_phi.early,
        kLate: grp.K_phi.late,
        active: !AppState.customSliceOverride && s.session_id === AppState.sessionId,
        idx: idx
      };
    });

    const padL = 38;
    const padR = 34;
    const topY = 28;
    const baseY = H - 40;
    const pw = Math.max(100, W - padL - padR);
    const ph = Math.max(80, baseY - topY);

    ctx.strokeStyle = pal.ink;
    ctx.lineWidth = 1.5;
    ctx.strokeRect(padL, topY, pw, ph);

    [0.30, 0.60, 0.80].forEach(function (yVal) {
      const gy = baseY - yVal * ph;
      ctx.save();
      ctx.setLineDash([2, 4]);
      ctx.strokeStyle = pal.grid;
      ctx.beginPath();
      ctx.moveTo(padL, gy);
      ctx.lineTo(padL + pw, gy);
      ctx.stroke();
      ctx.restore();
      ctx.fillStyle = pal.ink;
      ctx.font = "10px monospace";
      ctx.fillText(Math.round(yVal * 100) + "%", 4, gy + 3);
    });

    function xAt(i) {
      return padL + (points.length === 1 ? pw / 2 : (i / (points.length - 1)) * pw);
    }

    ctx.beginPath();
    points.forEach(function (pt, i) {
      const cx = xAt(i);
      const cy = baseY - pt.a70 * ph;
      if (i === 0) ctx.moveTo(cx, cy);
      else ctx.lineTo(cx, cy);
    });
    ctx.strokeStyle = pal.col70;
    ctx.lineWidth = 2.6;
    ctx.stroke();

    ctx.save();
    ctx.setLineDash([6, 4]);
    ctx.beginPath();
    points.forEach(function (pt, i) {
      const kv = AppState.lens === "late" ? pt.kLate : pt.kEarly;
      const cx = xAt(i);
      const cy = baseY - kv * ph;
      if (i === 0) ctx.moveTo(cx, cy);
      else ctx.lineTo(cx, cy);
    });
    ctx.strokeStyle = pal.col85;
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.restore();

    points.forEach(function (pt, i) {
      const cx = xAt(i);
      const cyA = baseY - pt.a70 * ph;
      const kv = AppState.lens === "late" ? pt.kLate : pt.kEarly;
      const cyK = baseY - kv * ph;

      ctx.fillStyle = pt.active ? pal.activeDot : pal.inactiveDot;
      ctx.strokeStyle = pal.ink;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(cx, cyA, pt.active ? 5.5 : 4, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = pal.ink;
      ctx.fillRect(cx - 3, cyK - 3, 6, 6);

      ctx.font = pt.active ? "bold 11px monospace" : "10px monospace";
      ctx.textAlign = "center";
      ctx.fillText(pt.short, cx, baseY + 16);
      ctx.font = "9px monospace";
      ctx.fillText("A70:" + Math.round(pt.a70 * 100) + "%", cx, baseY + 29);
    });
    ctx.textAlign = "left";

    ctx.font = "10px monospace";
    ctx.fillStyle = pal.col70;
    ctx.fillText("* Solid: A_0.70(p)", padL + 6, 17);
    ctx.fillStyle = pal.col85;
    ctx.fillText("# Dashed: K_phi(" + AppState.lens + ")", padL + 135, 17);
  }

  function renderProtocolRules(data) {
    const vals = data.vals;
    const a50 = Engine.computeATau(vals, 0.50).fraction;
    const a70 = Engine.computeATau(vals, 0.70).fraction;
    const a85 = Engine.computeATau(vals, 0.85).fraction;
    const instabCount = vals.filter(function (v) {
      return v <= 0.0001;
    }).length;
    const isArm = data.p_type === "arm_reach";
    const isTask = data.p_type === "task_walk_carry_place";

    const rules = [
      {
        id: "S1",
        name: "Acute Safety Drop",
        sev: "stop",
        fired: instabCount >= 2 || a50 < 0.40,
        detail: "Instabilities=" + instabCount + ", A_0.50=" + (a50 * 100).toFixed(0) + "%. Pause simulation if A_0.50,w < 40% or instability."
      },
      {
        id: "S2",
        name: "Session Safety Floor",
        sev: "stop",
        fired: vals.length >= 15 && a50 < (isArm ? 0.50 : 0.60),
        detail: "Floor " + (isArm ? 50 : 60) + "% required; current " + (a50 * 100).toFixed(0) + "%. Regress difficulty if breached."
      },
      {
        id: "Q1",
        name: "Early Mid-Bar Coverage",
        sev: "wait",
        fired: AppState.lens === "early" && a70 < 0.30,
        detail: "Early lens A_0.70=" + (a70 * 100).toFixed(0) + "% (<30% triggers +assist or slower target speed)."
      },
      {
        id: "Q2",
        name: "Late Mid-Quality Plateau",
        sev: "wait",
        fired: AppState.lens === "late" && a70 >= 0.50 && a70 <= 0.70 && a85 < 0.20,
        detail: "Checks A_0.70 in [50%,70%] with A_0.85 < 20% (cue symmetry / refine assist timing)."
      },
      {
        id: "P1",
        name: "Difficulty Progression",
        sev: "note",
        fired: a70 > 0.70 && a85 > 0.30 && instabCount === 0,
        detail: "A_0.70=" + (a70 * 100).toFixed(0) + "% (>70%) & A_0.85=" + (a85 * 100).toFixed(0) + "% (>30%). Ready for +speed / -assist."
      },
      {
        id: "P2/P3",
        name: isTask ? "ADL Task Progression (P3)" : "Phase Lens Shift (P2)",
        sev: "note",
        fired: isTask
          ? a70 > 0.60 && instabCount === 0
          : AppState.lens === "early" && a70 > 0.60 && instabCount === 0,
        detail: isTask
          ? "Walk-carry-place A_0.70=" + (a70 * 100).toFixed(0) + "% (>60%): ready for dual-task or shelf height."
          : "Early lens A_0.70=" + (a70 * 100).toFixed(0) + "% (>60% clean): eligible to shift to phi_late."
      }
    ];

    const container = document.getElementById("rulesMatrixContainer");
    const activeIds = [];
    const nodes = rules.map(function (r) {
      if (r.fired) activeIds.push(r.id);

      const card = document.createElement("div");
      card.className = "rule-card" + (r.fired ? " fired-" + r.sev : "");

      const head = document.createElement("div");
      head.className = "rule-head";

      const titleSpan = document.createElement("span");
      titleSpan.textContent = "[" + r.id + "] " + r.name;

      const badgeSpan = document.createElement("span");
      badgeSpan.className = "rule-badge" + (r.fired ? " active" : "");
      badgeSpan.textContent = r.fired ? "TRIGGERED" : "CLEAR";

      head.appendChild(titleSpan);
      head.appendChild(badgeSpan);

      const detailDiv = document.createElement("div");
      detailDiv.className = "rule-detail";
      detailDiv.textContent = r.detail;

      card.appendChild(head);
      card.appendChild(detailDiv);
      return card;
    });

    container.replaceChildren.apply(container, nodes);

    document.getElementById("activeRulesSummary").textContent =
      activeIds.length > 0
        ? "Advisory Protocol Flags: " + activeIds.join(", ")
        : "All Advisory Safety & Plateau Flags Clear";
  }

  function formatCpmReport(data) {
    const vals = data.vals;
    const n = vals.length;
    const a50 = Engine.computeATau(vals, 0.50);
    const a70 = Engine.computeATau(vals, 0.70);
    const a85 = Engine.computeATau(vals, 0.85);
    const ku = Engine.computeKPhi(vals, Engine.phiUniform);
    const ke = Engine.computeKPhi(vals, Engine.phiEarly);
    const kl = Engine.computeKPhi(vals, Engine.phiLate);
    const k21 = Engine.computeKUniform21pt(vals);

    const bins = [0, 0, 0, 0, 0];
    const labels = ["0.00-0.40", "0.40-0.55", "0.55-0.70", "0.70-0.85", "0.85-1.00"];
    vals.forEach(function (v) {
      const b = v < 0.40 ? 0 : v < 0.55 ? 1 : v < 0.70 ? 2 : v < 0.85 ? 3 : 4;
      bins[b]++;
    });

    let out = "A>AUTONOMY " + data.filename + "\n";
    out += "============================================================\n";
    out += "AUTONOMY.COM CONSOLE  |  Subject: " + data.patient.padEnd(8) + "  Session: " + data.session + "\n";
    out += "Slice: " + data.p_type.padEnd(22) + "  Lens: " + AppState.lens.toUpperCase().padEnd(6) + "  Events: " + n + "\n";
    out += "Notice: Advisory only. Not a cleared medical device.\n";
    out += "------------------------------------------------------------\n";
    out += "  tau = 0.50 : A_tau = " + String(a50.count).padStart(4) + " / " + String(n).padEnd(4) + "  (" + (a50.fraction * 100).toFixed(1) + "%)\n";
    out += "  tau = 0.70 : A_tau = " + String(a70.count).padStart(4) + " / " + String(n).padEnd(4) + "  (" + (a70.fraction * 100).toFixed(1) + "%)\n";
    out += "  tau = 0.85 : A_tau = " + String(a85.count).padStart(4) + " / " + String(n).padEnd(4) + "  (" + (a85.fraction * 100).toFixed(1) + "%)\n";
    out += "  K_uniform = " + ku.toFixed(4) + " | K_21pt = " + k21.toFixed(4) + " | K_early = " + ke.toFixed(4) + " | K_late = " + kl.toFixed(4) + "\n";
    out += "------------------------------------------------------------\n";
    out += "p(x) Distribution Histogram:\n";
    for (let i = 0; i < 5; i++) {
      const stars = n > 0 ? Math.round((bins[i] * 28) / n) : 0;
      out += "  " + labels[i] + " [" + String(bins[i]).padStart(3) + "]: " + "*".repeat(stars) + "\n";
    }
    out += "============================================================\n";
    return out;
  }

  function drawGemAlertIcon(iconCode) {
    const can = document.getElementById("gemAlertIconCanvas");
    if (!can) return;
    const ctx = can.getContext("2d");
    const pal = getCanvasPalette();

    ctx.clearRect(0, 0, 40, 40);
    ctx.fillStyle = pal.bg;
    ctx.fillRect(0, 0, 40, 40);

    if (iconCode === 3) {
      ctx.fillStyle = pal.stop;
      ctx.beginPath();
      ctx.moveTo(12, 2);
      ctx.lineTo(28, 2);
      ctx.lineTo(38, 12);
      ctx.lineTo(38, 28);
      ctx.lineTo(28, 38);
      ctx.lineTo(12, 38);
      ctx.lineTo(2, 28);
      ctx.lineTo(2, 12);
      ctx.closePath();
      ctx.fill();
      ctx.fillStyle = pal.bg;
      ctx.font = "bold 11px monospace";
      ctx.textAlign = "center";
      ctx.fillText("STOP", 20, 24);
    } else if (iconCode === 2) {
      ctx.fillStyle = pal.warn;
      ctx.strokeStyle = pal.ink;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(20, 2);
      ctx.lineTo(38, 20);
      ctx.lineTo(20, 38);
      ctx.lineTo(2, 20);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = pal.bg;
      ctx.font = "bold 20px monospace";
      ctx.textAlign = "center";
      ctx.fillText("?", 20, 27);
    } else {
      ctx.strokeStyle = pal.ink;
      ctx.fillStyle = pal.col70;
      ctx.lineWidth = 2;
      ctx.fillRect(4, 4, 32, 32);
      ctx.fillStyle = pal.bg;
      ctx.font = "bold 22px monospace";
      ctx.textAlign = "center";
      ctx.fillText("!", 20, 28);
    }
    ctx.textAlign = "left";
  }

  function showGemFormAlert(gemString, onButtonSelect) {
    const m = gemString.match(/^\[(\d)\]\[([^\]]*)\]\[([^\]]*)\]$/);
    const icon = m ? parseInt(m[1], 10) : 1;
    const lines = m ? m[2].split("|") : [gemString];
    const buttons = m ? m[3].split("|") : [" OK "];

    drawGemAlertIcon(icon);
    const linesEl = document.getElementById("gemAlertLines");
    const lineNodes = lines.map(function (ln) {
      const div = document.createElement("div");
      div.textContent = ln;
      return div;
    });
    linesEl.replaceChildren.apply(linesEl, lineNodes);

    document.getElementById("gemRawStringPreview").textContent = "form_alert(1, ADDR(\"" + gemString + "\"));";

    const btnsEl = document.getElementById("gemAlertButtons");
    const btnNodes = buttons.map(function (bLabel, idx) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "gem-alert-btn" + (idx === 0 ? " default-btn" : "");
      btn.textContent = bLabel.trim();
      btn.addEventListener("click", function () {
        document.getElementById("gemAlertBackdrop").classList.remove("open");
        if (onButtonSelect) onButtonSelect(idx + 1, bLabel.trim());
      });
      return btn;
    });
    btnsEl.replaceChildren.apply(btnsEl, btnNodes);

    document.getElementById("gemAlertBackdrop").classList.add("open");
  }

  function computeSliderEpisodeScore() {
    const v1 = parseFloat(document.getElementById("rngParam1").value);
    const mShare = parseFloat(document.getElementById("rngParam2").value);
    const asymComp = parseFloat(document.getElementById("rngParam3").value);
    const phaseErr = parseFloat(document.getElementById("rngParam4").value);
    const comfort = parseFloat(document.getElementById("rngParam5").value);
    const discomfort = Engine.clamp01(1.0 - comfort) * 0.45;
    const isEarly = AppState.lens === "early";

    const mStar = AppState.domain === "arm_reach" ? (isEarly ? 0.50 : 0.70) : (isEarly ? 0.45 : 0.65);
    document.getElementById("valParam1").textContent =
      AppState.domain === "arm_reach" ? "Err " + (v1 * 3.0).toFixed(2) + " cm" : v1.toFixed(2) + " m/s";
    document.getElementById("valParam2").textContent = mShare.toFixed(2) + " (m*=" + mStar.toFixed(2) + ")";
    document.getElementById("valParam3").textContent = asymComp.toFixed(2);
    document.getElementById("valParam4").textContent = phaseErr.toFixed(2);
    document.getElementById("valParam5").textContent = "Comfort " + comfort.toFixed(2) + " / Discomfort " + discomfort.toFixed(2);

    const perf = AppState.domain === "arm_reach"
      ? 0.5 + 0.5 * Math.exp(-(v1 * 3.0) / 2.0)
      : Math.exp(-Math.abs(v1 / 0.60 - 1.0) / 0.25);
    const effort = Math.exp(-Math.abs(mShare - mStar) / 0.24);
    const sym = AppState.domain === "arm_reach" ? Engine.clamp01(1.0 - asymComp) : Math.exp(-asymComp / 0.20);
    const timing = Math.exp(-phaseErr / 0.10);
    const load = 0.96;
    const cp = 0.5 * comfort + 0.5 * (1.0 - discomfort);

    let pVal = 0;
    if (isEarly) {
      pVal = 0.15 * perf + 0.10 * timing + 0.20 * load + 0.10 * effort + 0.20 * sym + 0.25 * cp;
    } else {
      pVal = 0.20 * perf + 0.10 * timing + 0.10 * load + 0.20 * effort + 0.15 * sym + 0.25 * cp;
    }
    pVal = Engine.clamp01(pVal);
    document.getElementById("livePreviewScore").textContent = "p(x) = " + pVal.toFixed(4);
    return pVal;
  }

  function pushRingEpisode(pVal, instab, silentModal) {
    const cap = AppState.domain === "arm_reach" ? 10 : 20;
    AppState.ringCapacity = cap;
    AppState.ringBuffer.push({ p: instab ? 0.0 : Engine.clamp01(pVal), instab: !!instab });
    while (AppState.ringBuffer.length > cap) {
      AppState.ringBuffer.shift();
    }

    const n = AppState.ringBuffer.length;
    const pArr = AppState.ringBuffer.map(function (e) {
      return e.p;
    });
    const instabCnt = AppState.ringBuffer.filter(function (e) {
      return e.instab;
    }).length;
    const a50 = Engine.computeATau(pArr, 0.50).fraction;
    const a70 = Engine.computeATau(pArr, 0.70).fraction;
    const a85 = Engine.computeATau(pArr, 0.85).fraction;

    let gemAlert = null;
    if (instab || (n >= Math.min(5, cap) && a50 < 0.40) || instabCnt >= 2) {
      gemAlert = "[3][S1 ACUTE SAFETY DROP|Window A_0.50 = " + Math.round(a50 * 100) + "% (Instab: " + instabCnt + ")|Pause simulation & check brace/comfort.][ PAUSE | +ASSIST ]";
    } else if (n >= cap && AppState.lens === "early" && a70 < 0.30) {
      gemAlert = "[2][Q1 QUALITY OPTIMIZATION|Window A_0.70 = " + Math.round(a70 * 100) + "% (<30%)|Increase assist or lower speed.][ +ASSIST | HOLD ]";
    } else if (n >= cap && AppState.lens === "late" && a70 > 0.80 && a85 > 0.50) {
      gemAlert = "[1][P1 MASTERY PROGRESSION|A_0.70 = " + Math.round(a70 * 100) + "%  A_0.85 = " + Math.round(a85 * 100) + "%|Ready to trial -assist or +speed.][ ADVANCE | KEEP ]";
    }

    if (gemAlert) {
      AppState.alertLog.unshift("[ALERT] " + gemAlert);
      if (!silentModal) {
        if (AppState.streamTimer) toggleAutoStream(false);
        showGemFormAlert(gemAlert, function (btnIdx, label) {
          AppState.alertLog.unshift("[ADVISORY] Selected [" + label + "] on modal response (#" + btnIdx + ").");
          if (label === "+ASSIST") {
            AppState.lens = "early";
            document.getElementById("rngParam3").value = "0.05";
          } else if (label === "ADVANCE") {
            AppState.lens = "late";
          }
          renderAll();
        });
      }
    }
    renderLiveRingUI();
  }

  function renderLiveRingUI() {
    const cap = AppState.domain === "arm_reach" ? 10 : 20;
    document.getElementById("ringHeaderTitle").textContent =
      "SLIDING WINDOW MONITOR (W=" + cap + " " + (AppState.domain === "arm_reach" ? "REACHES" : "CYCLES") + ")";

    const n = AppState.ringBuffer.length;
    const pArr = AppState.ringBuffer.map(function (e) {
      return e.p;
    });
    const instabCnt = AppState.ringBuffer.filter(function (e) {
      return e.instab;
    }).length;
    document.getElementById("ringWindowStats").textContent = "Count: " + n + "/" + cap + " | Instab: " + instabCnt;
    document.getElementById("ringLensTag").textContent = AppState.lens.toUpperCase() + " LENS";

    document.getElementById("winA50").textContent = n ? (Engine.computeATau(pArr, 0.50).fraction * 100).toFixed(0) + "%" : "--";
    document.getElementById("winA70").textContent = n ? (Engine.computeATau(pArr, 0.70).fraction * 100).toFixed(0) + "%" : "--";
    document.getElementById("winA85").textContent = n ? (Engine.computeATau(pArr, 0.85).fraction * 100).toFixed(0) + "%" : "--";

    const grid = document.getElementById("ringCellsGrid");
    const cellNodes = [];
    for (let i = 0; i < cap; i++) {
      const cell = document.createElement("div");
      if (i < n) {
        const item = AppState.ringBuffer[i];
        cell.className = "ring-cell" + (item.instab ? " instab" : item.p >= 0.70 ? " high" : "");
        cell.textContent = item.instab ? "FAULT" : item.p.toFixed(2);
      } else {
        cell.className = "ring-cell ring-cell--empty";
        cell.textContent = "--";
      }
      cellNodes.push(cell);
    }
    grid.replaceChildren.apply(grid, cellNodes);

    if (isWindowVisible("live")) {
      const can = document.getElementById("liveSparkCanvas");
      if (can && can.parentElement) {
        const r = can.parentElement.getBoundingClientRect();
        if (r.width >= 20 && r.height >= 20) {
          const dpr = window.devicePixelRatio || 1;
          const W = Math.max(240, Math.floor(r.width));
          const H = Math.max(95, Math.floor(r.height));
          can.width = W * dpr;
          can.height = H * dpr;
          const ctx = can.getContext("2d");
          const pal = getCanvasPalette();
          ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
          ctx.fillStyle = pal.bg;
          ctx.fillRect(0, 0, W, H);
          ctx.strokeStyle = pal.ink;
          ctx.strokeRect(1, 1, W - 2, H - 2);

          [0.50, 0.70, 0.85].forEach(function (t) {
            const ty = H - 14 - t * (H - 24);
            ctx.save();
            ctx.setLineDash([2, 3]);
            ctx.strokeStyle = pal.grid;
            ctx.beginPath();
            ctx.moveTo(8, ty);
            ctx.lineTo(W - 8, ty);
            ctx.stroke();
            ctx.restore();
          });

          if (n > 0) {
            ctx.beginPath();
            pArr.forEach(function (v, idx) {
              const cx = 16 + (cap <= 1 ? 0 : (idx / (cap - 1)) * (W - 32));
              const cy = H - 14 - v * (H - 24);
              if (idx === 0) ctx.moveTo(cx, cy);
              else ctx.lineTo(cx, cy);
            });
            ctx.strokeStyle = pal.col70;
            ctx.lineWidth = 2;
            ctx.stroke();
          }
        }
      }
    }

    const logEl = document.getElementById("liveAlertLog");
    const logNodes = AppState.alertLog.slice(0, 18).map(function (entry) {
      const d = document.createElement("div");
      d.className = "log-entry";
      d.textContent = entry;
      return d;
    });
    logEl.replaceChildren.apply(logEl, logNodes);
  }

  function toggleAutoStream(forceState) {
    const next = typeof forceState === "boolean" ? forceState : !AppState.streamTimer;
    if (!next && AppState.streamTimer) {
      clearInterval(AppState.streamTimer);
      AppState.streamTimer = null;
    } else if (next && !AppState.streamTimer) {
      AppState.streamTimer = setInterval(function () {
        const base = computeSliderEpisodeScore();
        const jitter = (Math.random() - 0.5) * 0.06;
        pushRingEpisode(Engine.clamp01(base + jitter), false, false);
      }, 800);
    }
    document.getElementById("btnToggleStream").textContent = "Auto-Stream: " + (AppState.streamTimer ? "ON" : "OFF");
    document.getElementById("btnToggleStream").classList.toggle("selected", !!AppState.streamTimer);
  }

  function getActiveJsonPayload() {
    const sessObj = CARTRIDGE.profile.sessions.find(function (s) {
      return s.session_id === AppState.sessionId;
    }) || CARTRIDGE.profile.sessions[2];

    if (AppState.docView === "summary") {
      return JSON.stringify(sessObj.summary, null, 2);
    }
    if (AppState.docView === "event") {
      const ev = CARTRIDGE.sample_events[AppState.domain] || CARTRIDGE.sample_events.knee_gait;
      return JSON.stringify(ev, null, 2);
    }
    if (AppState.docView === "profile") {
      return JSON.stringify(CARTRIDGE.profile, null, 2);
    }
    if (AppState.docView === "schema") {
      return JSON.stringify(Presets.AUTONOMY_SCHEMA_SUMMARY, null, 2);
    }
    if (AppState.docView === "vector10") {
      return JSON.stringify(Engine.evaluateVector10(), null, 2);
    }
    return Presets.GEM_C_ARCH_NOTES;
  }

  function renderInspectorPanel() {
    const ev = Engine.evaluateVector10();

    const chipsEl = document.getElementById("vec10InputChips");
    const chipNodes = ev.vector.map(function (val, idx) {
      const span = document.createElement("span");
      span.className = "vector-chip";
      span.textContent = "p[" + idx + "]=" + val.toFixed(2) + " (.P8:" + ev.p8[idx] + ")";
      return span;
    });
    chipsEl.replaceChildren.apply(chipsEl, chipNodes);

    document.getElementById("vec10Mean").textContent = ev.meanP.toFixed(6);
    document.getElementById("vec10Count").textContent = "n = " + ev.n;
    document.getElementById("vec10ATau").textContent =
      ev.A050.toFixed(1) + " / " + ev.A070.toFixed(1) + " / " + ev.A085.toFixed(1);
    document.getElementById("vec10KUniform").textContent = ev.K_uniform.toFixed(6);
    document.getElementById("vec10K21").textContent = ev.K_uniform_21pt.toFixed(6);
    document.getElementById("vec10P8Count").textContent = ev.p8.length + " bytes";
    document.getElementById("vec10P8Array").textContent = "[" + ev.p8.join(", ") + "]";

    const tbody = document.getElementById("vec10KernelTableBody");
    const rows = ev.grid21.map(function (row) {
      const tr = document.createElement("tr");
      const cells = [
        String(row.k),
        row.tau.toFixed(2),
        row.count + " / " + ev.n,
        row.fraction.toFixed(4),
        row.weight.toFixed(2),
        row.contribution.toFixed(4)
      ];
      cells.forEach(function (txt) {
        const td = document.createElement("td");
        td.textContent = txt;
        tr.appendChild(td);
      });
      return tr;
    });
    tbody.replaceChildren.apply(tbody, rows);

    const constEl = document.getElementById("constitutionGrid");
    const constNodes = Object.keys(Engine.CONSTITUTION).map(function (k) {
      const div = document.createElement("div");
      div.className = "const-flag";
      const kSpan = document.createElement("span");
      kSpan.textContent = k;
      const vSpan = document.createElement("strong");
      vSpan.textContent = String(Engine.CONSTITUTION[k]);
      div.appendChild(kSpan);
      div.appendChild(vSpan);
      return div;
    });
    constEl.replaceChildren.apply(constEl, constNodes);

    document.getElementById("sdkCodeViewer").textContent = getActiveJsonPayload();
  }

  function setTheme(themeName) {
    if (THEMES.indexOf(themeName) === -1) return;
    AppState.theme = themeName;
    document.body.dataset.theme = themeName;
    renderAll();
  }

  function setAesLayout(layoutName) {
    AppState.aesLayout = layoutName === "tiled" ? "tiled" : "single";
    const desk = document.getElementById("gemDesktop");
    desk.dataset.aesLayout = AppState.aesLayout;
    renderAll();
  }

  function setActiveWindow(winName) {
    if (["vdi", "live", "cpm", "inspector"].indexOf(winName) === -1) return;
    AppState.activeWindow = winName;
    document.querySelectorAll(".gem-window[data-aes-window]").forEach(function (w) {
      w.dataset.active = w.dataset.aesWindow === winName ? "true" : "false";
    });
    document.querySelectorAll(".gem-tab[role='tab']").forEach(function (t) {
      const isAct = t.dataset.tab === winName;
      t.dataset.active = isAct ? "true" : "false";
      t.classList.toggle("active", isAct);
      t.setAttribute("aria-selected", isAct ? "true" : "false");
    });
    renderAll();
  }

  function loadVector10Preset() {
    const vp = Presets.CANONICAL_VECTOR_10_PRESET;
    AppState.customSliceOverride = {
      filename: vp.filename,
      rawText: vp.rawText,
      patient: vp.patient,
      session: vp.session,
      p_type: vp.p_type,
      phase: vp.phase,
      vals: vp.vals.slice()
    };
    AppState.lens = "early";
    setActiveWindow("vdi");
  }

  function renderAll() {
    document.body.dataset.theme = AppState.theme;
    const desk = document.getElementById("gemDesktop");
    desk.dataset.aesLayout = AppState.aesLayout;

    document.getElementById("btnCycleTheme").textContent = THEME_LABELS[AppState.theme] || "THEME: GEM COLOR";
    document.getElementById("btnCycleTheme").classList.toggle("active", AppState.theme !== "gem-color");
    document.getElementById("btnLayoutToggle").textContent =
      AppState.aesLayout === "tiled" ? "LAYOUT: TILED 2x2" : "LAYOUT: SINGLE";
    document.getElementById("btnLayoutToggle").classList.toggle("active", AppState.aesLayout === "tiled");

    document.querySelectorAll("[data-layout-btn]").forEach(function (b) {
      b.classList.toggle("selected", b.dataset.layoutBtn === AppState.aesLayout);
    });
    document.querySelectorAll("[data-theme-btn]").forEach(function (b) {
      b.classList.toggle("selected", b.dataset.themeBtn === AppState.theme);
    });
    document.querySelectorAll(".gem-window[data-aes-window]").forEach(function (w) {
      w.dataset.active = w.dataset.aesWindow === AppState.activeWindow ? "true" : "false";
      w.classList.toggle("is-compact", AppState.compactWin);
    });
    document.querySelectorAll(".gem-tab[role='tab']").forEach(function (t) {
      const isAct = t.dataset.tab === AppState.activeWindow;
      t.dataset.active = isAct ? "true" : "false";
      t.classList.toggle("active", isAct);
      t.setAttribute("aria-selected", isAct ? "true" : "false");
    });

    const data = getActivePData();
    const vals = data.vals;
    const a50 = Engine.computeATau(vals, 0.50);
    const a70 = Engine.computeATau(vals, 0.70);
    const a85 = Engine.computeATau(vals, 0.85);
    const ku = Engine.computeKPhi(vals, Engine.phiUniform);
    const k21 = Engine.computeKUniform21pt(vals);
    const ke = Engine.computeKPhi(vals, Engine.phiEarly);
    const kl = Engine.computeKPhi(vals, Engine.phiLate);
    const kActive = AppState.lens === "late" ? kl : ke;
    const st = Engine.computeStats(vals);

    document.getElementById("winTitleText").textContent =
      "AUTONOMY.APP | " + data.patient + " | " + data.session + " (" + data.p_type + ") [" + data.filename + "]";
    document.getElementById("winInfoLeft").textContent =
      "N=" + vals.length +
      " | Lens=" + AppState.lens.toUpperCase() +
      " | A.50=" + (a50.fraction * 100).toFixed(1) + "%" +
      " | A.70=" + (a70.fraction * 100).toFixed(1) + "%" +
      " | A.85=" + (a85.fraction * 100).toFixed(1) + "%" +
      " | K_phi=" + kActive.toFixed(4);

    document.querySelectorAll("[data-session]").forEach(function (b) {
      b.classList.toggle("selected", !AppState.customSliceOverride && b.dataset.session === AppState.sessionId);
    });
    document.querySelectorAll("[data-domain]").forEach(function (b) {
      b.classList.toggle("selected", b.dataset.domain === AppState.domain);
    });
    document.querySelectorAll("[data-lens]").forEach(function (b) {
      b.classList.toggle("selected", b.dataset.lens === AppState.lens);
    });
    document.querySelectorAll("[data-docview]").forEach(function (b) {
      b.classList.toggle("selected", b.dataset.docview === AppState.docView);
    });

    document.getElementById("kpiA50").textContent = (a50.fraction * 100).toFixed(1) + "%";
    document.getElementById("kpiA50Sub").textContent = a50.count + " / " + vals.length + " safe (p > 0.50)";
    document.getElementById("kpiA70").textContent = (a70.fraction * 100).toFixed(1) + "%";
    document.getElementById("kpiA70Sub").textContent = a70.count + " / " + vals.length + " target (p > 0.70)";
    document.getElementById("kpiA85").textContent = (a85.fraction * 100).toFixed(1) + "%";
    document.getElementById("kpiA85Sub").textContent = a85.count + " / " + vals.length + " mastery (p > 0.85)";
    document.getElementById("kpiKphi").textContent = kActive.toFixed(4);
    document.getElementById("kpiKphiSub").textContent =
      "U:" + ku.toFixed(3) + " | 21pt:" + k21.toFixed(3) + " | E:" + ke.toFixed(3) + " | L:" + kl.toFixed(3);
    document.getElementById("kpiMedian").textContent = st.median.toFixed(3);
    document.getElementById("kpiIqrSub").textContent = "IQR [" + st.p25.toFixed(3) + ", " + st.p75.toFixed(3) + "]";

    if (isWindowVisible("vdi")) {
      renderVdiMainCanvas(data);
      renderTrendCanvas();
    }
    renderProtocolRules(data);

    computeSliderEpisodeScore();
    renderLiveRingUI();

    document.getElementById("cpmTtyOutput").textContent = formatCpmReport(data);
    const ta = document.getElementById("rawPTextarea");
    if (document.activeElement !== ta) {
      ta.value = data.rawText;
    }

    renderInspectorPanel();
  }

  function downloadTextFile(filename, content, mimeType) {
    const blob = new Blob([content], { type: mimeType || "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () {
      URL.revokeObjectURL(url);
    }, 500);
  }

  function copyTextSafe(text, statusMsg) {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).catch(function () {});
      } else {
        const ta = document.createElement("textarea");
        ta.value = text;
        document.body.appendChild(ta);
        ta.select();
        document.execCommand("copy");
        document.body.removeChild(ta);
      }
    } catch (e) {
      /* restricted context fallback */
    }
    document.getElementById("statusLeft").textContent = statusMsg || "Copied to clipboard.";
  }

  function openFselDialog() {
    const listEl = document.getElementById("fselFileList");
    const items = [];

    function appendFselOption(fname, rawText) {
      const parsed = Engine.parsePFile(rawText);
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "fsel-item" + (fname === AppState.selectedPFile ? " selected" : "");

      const leftSpan = document.createElement("span");
      leftSpan.textContent = fname;
      const rightSpan = document.createElement("span");
      rightSpan.textContent = parsed.meta.session + " | " + parsed.meta.p_type + " (N=" + parsed.vals.length + ")";

      btn.appendChild(leftSpan);
      btn.appendChild(rightSpan);
      btn.addEventListener("click", function () {
        document.getElementById("fselSelInput").value = fname;
        listEl.querySelectorAll(".fsel-item").forEach(function (el) {
          el.classList.remove("selected");
        });
        btn.classList.add("selected");
      });
      items.push(btn);
    }

    appendFselOption(Presets.CANONICAL_VECTOR_10_PRESET.filename, Presets.CANONICAL_VECTOR_10_PRESET.rawText);
    Object.keys(CARTRIDGE.p_files).forEach(function (fname) {
      appendFselOption(fname, CARTRIDGE.p_files[fname]);
    });

    listEl.replaceChildren.apply(listEl, items);
    document.getElementById("fselSelInput").value = AppState.selectedPFile;
    document.getElementById("gemFselBackdrop").classList.add("open");
  }

  function wireDragAndSnap() {
    const windows = Array.from(document.querySelectorAll(".gem-window[data-aes-window]"));

    windows.forEach(function (win) {
      const titlebar = win.querySelector(".gem-titlebar[draggable='true']");
      if (titlebar) {
        titlebar.addEventListener("dragstart", function (e) {
          AppState.draggedWindowId = win.dataset.aesWindow;
          if (e.dataTransfer) {
            e.dataTransfer.effectAllowed = "move";
            e.dataTransfer.setData("text/plain", AppState.draggedWindowId);
          }
        });

        titlebar.addEventListener("dragend", function () {
          AppState.draggedWindowId = null;
          windows.forEach(function (w) {
            w.classList.remove("drag-over");
          });
        });
      }

      win.addEventListener("dragenter", function (e) {
        if (!AppState.draggedWindowId || AppState.draggedWindowId === win.dataset.aesWindow) return;
        e.preventDefault();
      });

      win.addEventListener("dragover", function (e) {
        if (!AppState.draggedWindowId || AppState.draggedWindowId === win.dataset.aesWindow) return;
        e.preventDefault();
        if (e.dataTransfer) {
          e.dataTransfer.dropEffect = "move";
        }
        win.classList.add("drag-over");
      });

      win.addEventListener("dragleave", function () {
        win.classList.remove("drag-over");
      });

      win.addEventListener("drop", function (e) {
        e.preventDefault();
        win.classList.remove("drag-over");
        const srcId = AppState.draggedWindowId || (e.dataTransfer ? e.dataTransfer.getData("text/plain") : "");
        const dstId = win.dataset.aesWindow;
        if (!srcId || !dstId || srcId === dstId) return;

        const srcWin = document.querySelector(".gem-window[data-aes-window='" + srcId + "']");
        if (!srcWin) return;

        const tmpSlot = srcWin.dataset.aesSlot;
        srcWin.dataset.aesSlot = win.dataset.aesSlot;
        win.dataset.aesSlot = tmpSlot;
        AppState.draggedWindowId = null;

        document.getElementById("statusLeft").textContent =
          "AES Slot Snap: swapped [" + srcId + "] <-> [" + dstId + "]";
        setActiveWindow(srcId);
      });

      win.addEventListener("pointerdown", function () {
        if (AppState.activeWindow !== win.dataset.aesWindow) {
          setActiveWindow(win.dataset.aesWindow);
        }
      });
    });
  }

  function closeAllMenus() {
    document.querySelectorAll(".gem-menu-group").forEach(function (g) {
      g.classList.remove("open");
      const btn = g.querySelector(".gem-menu-title");
      if (btn) btn.setAttribute("aria-expanded", "false");
    });
  }

  function initWorkstation() {
    const initSlice = getActivePData();
    initSlice.vals.slice(0, 14).forEach(function (v) {
      AppState.ringBuffer.push({ p: v, instab: v <= 0.0001 });
    });

    document.querySelectorAll(".gem-menu-group").forEach(function (grp) {
      const btn = grp.querySelector(".gem-menu-title");
      btn.addEventListener("click", function (e) {
        e.stopPropagation();
        const wasOpen = grp.classList.contains("open");
        closeAllMenus();
        if (!wasOpen) {
          grp.classList.add("open");
          btn.setAttribute("aria-expanded", "true");
        }
      });
    });
    document.addEventListener("click", closeAllMenus);

    document.getElementById("menuAbout").addEventListener("click", function () {
      closeAllMenus();
      showGemFormAlert("[1][Zoe Swellmark AUTONOMY.APP|Computational Biomechanics Prototype|Advisory only. Not a medical device.][ OK ]");
    });

    document.getElementById("menuOverlapDemo").addEventListener("click", function () {
      closeAllMenus();
      AppState.showClipOverlay = !AppState.showClipOverlay;
      document.getElementById("statusLeft").textContent = AppState.showClipOverlay
        ? "Showing WF_FIRSTXYWH / WF_NEXTXYWH dirty-rectangle clip split"
        : "VDI Handle #101 (RC=2) | Clip Rectangles: Clean";
      setActiveWindow("vdi");
    });

    document.getElementById("menuResetDefault").addEventListener("click", function () {
      closeAllMenus();
      AppState.customSliceOverride = null;
      AppState.sessionId = "week3_day2";
      AppState.domain = "knee_gait";
      AppState.lens = "early";
      AppState.showClipOverlay = false;
      renderAll();
    });

    document.getElementById("menuMountP").addEventListener("click", function () {
      closeAllMenus();
      openFselDialog();
    });
    document.getElementById("btnOpenFsel").addEventListener("click", openFselDialog);

    document.getElementById("menuLoadVector10").addEventListener("click", function () {
      closeAllMenus();
      loadVector10Preset();
    });
    document.getElementById("btnLoadVector10Preset").addEventListener("click", loadVector10Preset);
    document.getElementById("btnPlotVector10").addEventListener("click", loadVector10Preset);

    document.getElementById("menuExportP").addEventListener("click", function () {
      closeAllMenus();
      const d = getActivePData();
      downloadTextFile(d.filename, d.rawText, "text/plain");
    });
    document.getElementById("menuExportJson").addEventListener("click", function () {
      closeAllMenus();
      const sessObj = CARTRIDGE.profile.sessions.find(function (s) {
        return s.session_id === AppState.sessionId;
      }) || CARTRIDGE.profile.sessions[2];
      downloadTextFile("subj07_" + AppState.sessionId + "_summary.json", JSON.stringify(sessObj.summary, null, 2), "application/json");
    });

    document.querySelectorAll("[data-set-domain]").forEach(function (el) {
      el.addEventListener("click", function () {
        closeAllMenus();
        AppState.customSliceOverride = null;
        AppState.domain = el.dataset.setDomain;
        renderAll();
      });
    });

    document.querySelectorAll("[data-set-phase]").forEach(function (el) {
      el.addEventListener("click", function () {
        closeAllMenus();
        AppState.lens = el.dataset.setPhase;
        renderAll();
      });
    });

    document.querySelectorAll("[data-set-session]").forEach(function (el) {
      el.addEventListener("click", function () {
        closeAllMenus();
        AppState.customSliceOverride = null;
        AppState.sessionId = el.dataset.setSession;
        if (AppState.sessionId === "week4_day1") AppState.lens = "late";
        renderAll();
      });
    });

    document.querySelectorAll("[data-set-theme]").forEach(function (el) {
      el.addEventListener("click", function () {
        closeAllMenus();
        setTheme(el.dataset.setTheme);
      });
    });

    document.querySelectorAll("[data-set-layout]").forEach(function (el) {
      el.addEventListener("click", function () {
        closeAllMenus();
        setAesLayout(el.dataset.setLayout);
      });
    });

    document.getElementById("btnCycleTheme").addEventListener("click", function () {
      const idx = THEMES.indexOf(AppState.theme);
      setTheme(THEMES[(idx + 1) % THEMES.length]);
    });

    document.getElementById("btnLayoutToggle").addEventListener("click", function () {
      setAesLayout(AppState.aesLayout === "single" ? "tiled" : "single");
    });

    document.querySelectorAll("[data-layout-btn]").forEach(function (b) {
      b.addEventListener("click", function () {
        setAesLayout(b.dataset.layoutBtn);
      });
    });

    document.querySelectorAll("[data-theme-btn]").forEach(function (b) {
      b.addEventListener("click", function () {
        setTheme(b.dataset.themeBtn);
      });
    });

    document.getElementById("menuFireS1").addEventListener("click", function () {
      closeAllMenus();
      showGemFormAlert("[3][S1 ACUTE SAFETY DROP|Window A_0.50 = 35% (Instab: 2)|Pause simulation & inspect brace.][ PAUSE | +ASSIST ]");
    });
    document.getElementById("menuFireQ1").addEventListener("click", function () {
      closeAllMenus();
      showGemFormAlert("[2][Q1 EARLY LOW COVERAGE|Session A_0.70 = 22% (<30%)|Increase assist or lower speed.][ +ASSIST | HOLD ]");
    });
    document.getElementById("menuFireQ2").addEventListener("click", function () {
      closeAllMenus();
      showGemFormAlert("[2][Q2 LATE PHASE PLATEAU|A_0.70=62% for 4 wks, A_0.85=12%|Cue symmetry & tune timing.][ CUEING | OK ]");
    });
    document.getElementById("menuFireP1").addEventListener("click", function () {
      closeAllMenus();
      showGemFormAlert("[1][P1/P2 PROGRESSION READY|A_0.70 = 84%  A_0.85 = 52%|Advance speed +0.05 m/s or Late][ ADVANCE | KEEP ]");
    });

    document.getElementById("btnWinCloserVdi").addEventListener("click", function () {
      AppState.customSliceOverride = null;
      AppState.sessionId = "week3_day2";
      AppState.domain = "knee_gait";
      AppState.lens = "early";
      AppState.showClipOverlay = false;
      renderAll();
    });

    document.getElementById("btnWinCloserLive").addEventListener("click", function () {
      toggleAutoStream(false);
      AppState.ringBuffer = [];
      renderLiveRingUI();
    });

    document.getElementById("btnWinCloserCpm").addEventListener("click", function () {
      AppState.customSliceOverride = null;
      renderAll();
    });

    document.getElementById("btnWinCloserInspector").addEventListener("click", function () {
      AppState.docView = "summary";
      renderAll();
    });

    ["btnWinFullerVdi", "btnWinFullerLive", "btnWinFullerCpm", "btnWinFullerInspector"].forEach(function (id) {
      document.getElementById(id).addEventListener("click", function () {
        setAesLayout(AppState.aesLayout === "single" ? "tiled" : "single");
      });
    });

    document.querySelectorAll(".gem-tab").forEach(function (t) {
      t.addEventListener("click", function () {
        setActiveWindow(t.dataset.tab);
      });
    });

    document.querySelectorAll("[data-session]").forEach(function (b) {
      b.addEventListener("click", function () {
        AppState.customSliceOverride = null;
        AppState.sessionId = b.dataset.session;
        if (AppState.sessionId === "week4_day1") AppState.lens = "late";
        renderAll();
      });
    });

    document.querySelectorAll("[data-domain]").forEach(function (b) {
      b.addEventListener("click", function () {
        AppState.customSliceOverride = null;
        AppState.domain = b.dataset.domain;
        renderAll();
      });
    });

    document.querySelectorAll("[data-lens]").forEach(function (b) {
      b.addEventListener("click", function () {
        AppState.lens = b.dataset.lens;
        renderAll();
      });
    });

    const vdiCan = document.getElementById("vdiMainCanvas");
    vdiCan.addEventListener("mousemove", function (ev) {
      const b = vdiCan._plotBounds;
      if (!b) return;
      const r = vdiCan.getBoundingClientRect();
      const mx = ev.clientX - r.left;
      if (mx >= b.px0 && mx <= b.px0 + b.pw) {
        const tau = Engine.clamp01((mx - b.px0) / b.pw);
        AppState.hoverTau = tau;
        const d = getActivePData();
        const at = Engine.computeATau(d.vals, tau);
        document.getElementById("vdiHoverReadout").textContent =
          "tau=" + tau.toFixed(2) + " -> A_tau=" + (at.fraction * 100).toFixed(1) + "% (" + at.count + "/" + d.vals.length + ")";
        renderVdiMainCanvas(d);
      } else if (AppState.hoverTau !== null) {
        AppState.hoverTau = null;
        document.getElementById("vdiHoverReadout").textContent = "Hover curve for exact (tau, A_tau)";
        renderVdiMainCanvas(getActivePData());
      }
    });
    vdiCan.addEventListener("mouseleave", function () {
      AppState.hoverTau = null;
      document.getElementById("vdiHoverReadout").textContent = "Hover curve for exact (tau, A_tau)";
      if (isWindowVisible("vdi")) renderVdiMainCanvas(getActivePData());
    });

    ["rngParam1", "rngParam2", "rngParam3", "rngParam4", "rngParam5"].forEach(function (id) {
      document.getElementById(id).addEventListener("input", computeSliderEpisodeScore);
    });
    document.getElementById("btnPushOne").addEventListener("click", function () {
      pushRingEpisode(computeSliderEpisodeScore(), false, false);
    });
    document.getElementById("btnPushMastery").addEventListener("click", function () {
      AppState.lens = "late";
      for (let i = 0; i < 4; i++) pushRingEpisode(0.91, false, true);
      pushRingEpisode(0.93, false, false);
      renderAll();
    });
    document.getElementById("btnPushStruggle").addEventListener("click", function () {
      AppState.lens = "early";
      for (let i = 0; i < 4; i++) pushRingEpisode(0.54, false, true);
      pushRingEpisode(0.52, false, false);
      renderAll();
    });
    document.getElementById("btnPushInstab").addEventListener("click", function () {
      pushRingEpisode(0.0, true, false);
    });
    document.getElementById("btnToggleStream").addEventListener("click", function () {
      toggleAutoStream();
    });
    document.getElementById("btnResetWindow").addEventListener("click", function () {
      toggleAutoStream(false);
      AppState.ringBuffer = [];
      AppState.alertLog.unshift("[RESET] Cleared sliding window monitor.");
      renderLiveRingUI();
    });

    document.getElementById("btnCopyTty").addEventListener("click", function () {
      copyTextSafe(document.getElementById("cpmTtyOutput").textContent, "Copied CP/M ASCII report.");
    });
    document.getElementById("btnApplyCustomP").addEventListener("click", function () {
      const raw = document.getElementById("rawPTextarea").value;
      const parsed = Engine.parsePFile(raw);
      if (parsed.vals.length === 0) {
        showGemFormAlert("[3][PARSE ERROR:|No numeric p(x) lines found|in *.P text buffer.][ OK ]");
        return;
      }
      AppState.customSliceOverride = {
        filename: "CUSTOM.P",
        rawText: raw,
        patient: parsed.meta.patient,
        session: parsed.meta.session,
        p_type: parsed.meta.p_type,
        phase: parsed.meta.phase,
        vals: parsed.vals
      };
      AppState.domain = parsed.meta.p_type;
      AppState.lens = parsed.meta.phase === "late" ? "late" : "early";
      setActiveWindow("vdi");
    });
    document.getElementById("btnDownloadP").addEventListener("click", function () {
      const d = getActivePData();
      downloadTextFile(d.filename, document.getElementById("rawPTextarea").value || d.rawText, "text/plain");
    });

    document.querySelectorAll("[data-docview]").forEach(function (b) {
      b.addEventListener("click", function () {
        AppState.docView = b.dataset.docview;
        renderAll();
      });
    });
    document.getElementById("btnCopyDoc").addEventListener("click", function () {
      copyTextSafe(document.getElementById("sdkCodeViewer").textContent, "Copied SDK view to clipboard.");
    });
    document.getElementById("btnDownloadJson").addEventListener("click", function () {
      const ext = AppState.docView === "gemc" ? "c" : "json";
      downloadTextFile("autonomy_" + AppState.docView + "." + ext, getActiveJsonPayload(), "application/json");
    });

    document.getElementById("btnFselCancel").addEventListener("click", function () {
      document.getElementById("gemFselBackdrop").classList.remove("open");
    });
    document.getElementById("btnFselOk").addEventListener("click", function () {
      const fname = document.getElementById("fselSelInput").value;
      if (fname === Presets.CANONICAL_VECTOR_10_PRESET.filename) {
        document.getElementById("gemFselBackdrop").classList.remove("open");
        loadVector10Preset();
        return;
      }
      const raw = CARTRIDGE.p_files[fname];
      if (raw) {
        const parsed = Engine.parsePFile(raw);
        AppState.customSliceOverride = null;
        AppState.sessionId = parsed.meta.session;
        AppState.domain = parsed.meta.p_type;
        AppState.lens = parsed.meta.phase === "late" ? "late" : "early";
        AppState.selectedPFile = fname;
      }
      document.getElementById("gemFselBackdrop").classList.remove("open");
      renderAll();
    });

    document.getElementById("localFileUpload").addEventListener("change", function (ev) {
      const f = ev.target.files && ev.target.files[0];
      if (!f) return;
      const reader = new FileReader();
      reader.onload = function () {
        const text = String(reader.result || "");
        if (f.name.toLowerCase().endsWith(".json")) {
          try {
            const obj = JSON.parse(text);
            if (obj.per_event_group && obj.per_event_group.length > 0) {
              showGemFormAlert("[1][JSON SUMMARY IMPORTED|Subject: " + (obj.patient_id || "subj") + "|Session: " + (obj.session_id || "imported") + "][ OK ]");
            }
          } catch (err) {
            showGemFormAlert("[3][JSON PARSE ERROR|Uploaded file is not valid|Autonomy Cartridge JSON.][ OK ]");
          }
        } else {
          const parsed = Engine.parsePFile(text);
          if (parsed.vals.length > 0) {
            AppState.customSliceOverride = {
              filename: f.name.toUpperCase(),
              rawText: text,
              patient: parsed.meta.patient,
              session: parsed.meta.session,
              p_type: parsed.meta.p_type,
              phase: parsed.meta.phase,
              vals: parsed.vals
            };
            document.getElementById("gemFselBackdrop").classList.remove("open");
            renderAll();
          }
        }
      };
      reader.readAsText(f);
    });

    wireDragAndSnap();
    window.addEventListener("resize", renderAll);
    renderAll();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initWorkstation);
  } else {
    initWorkstation();
  }
})();
