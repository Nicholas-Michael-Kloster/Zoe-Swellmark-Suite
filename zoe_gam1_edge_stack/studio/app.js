(function () {
  "use strict";

  const E = window.ZoeEngine;
  const P = window.ZoePresets;

  const state = Object.assign({}, P.PRESETS.subj07, {
    safetyGateEnabled: true,
    probeTau: 0.70,
    viewMode: "workbench",
    theme: "dark",
    importedSeries: null
  });

  const ringBuffer = new E.SlidingRingBuffer(E.normalizePType(state.activeDomain));

  function getPalette() {
    const cs = getComputedStyle(document.documentElement);
    const val = (name, fallback) => {
      const v = cs.getPropertyValue(name);
      return v ? v.trim() : fallback;
    };
    return {
      bg: val("--canvas-bg", "#0d1422"),
      grid: val("--canvas-grid", "#1e293b"),
      axisText: val("--canvas-axis-text", "#cbd5e1"),
      barLine: val("--canvas-bar-line", "#64748b"),
      barText: val("--canvas-bar-text", "#cbd5e1"),
      probe: val("--canvas-probe", "#f8fafc"),
      probeStroke: val("--canvas-probe-stroke", "#090e17"),
      kernelFill: val("--canvas-kernel-fill", "rgba(52, 211, 153, 0.14)"),
      trackBg: val("--canvas-track-bg", "#1e293b"),
      valueText: val("--canvas-value-text", "#f8fafc"),
      knee: val("--color-knee", "#38bdf8"),
      ankle: val("--color-ankle", "#fbbf24"),
      arm: val("--color-arm", "#34d399"),
      wc: val("--color-wc", "#f472b6"),
      coupled: val("--color-coupled", "#a78bfa"),
      green: val("--status-green-text", "#6ee7b7"),
      yellow: val("--status-yellow-text", "#fde047"),
      red: val("--status-red-text", "#fda4af")
    };
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function buildActiveEpisodes() {
    const phaseCode = E.normalizePhase(state.phase);

    const kneeEp = {
      stance_stability: state.kneeStance,
      swing_flexion_score: state.kneeFlexion,
      user_torque_share: state.kneeShare,
      m_star: state.mStar,
      symmetry: state.kneeSymmetry,
      comfort: state.comfort,
      max_assist_torque: state.kneeTorque,
      pain: state.pain,
      stumble_event: Boolean(state.kneeStumble),
      overload_event: false,
      valid_sensors: true,
      rehab_phase: phaseCode
    };

    const ankleEp = {
      toe_clearance_score: state.ankleClearance,
      pushoff_timing_score: state.anklePushoff,
      user_torque_share: state.ankleShare,
      m_star: state.mStar,
      joint_load_norm: state.ankleLoad,
      comfort: state.comfort,
      pain: state.pain,
      drop_foot_catch: Boolean(state.ankleDropFoot),
      overload_event: false,
      valid_sensors: true,
      rehab_phase: phaseCode
    };

    const armEp = {
      task_success: Boolean(state.taskSuccess),
      endpoint_error_cm: state.errorCm,
      smoothness: state.smoothness,
      user_force_share: state.userShare,
      m_star: state.mStar,
      compensation: state.compensation,
      max_assist_torque: state.torque,
      comfort: state.comfort,
      pain: state.pain,
      safety_gate_enabled: Boolean(state.safetyGateEnabled),
      abort_event: Boolean(state.abortEvent),
      valid_sensors: true,
      rehab_phase: phaseCode
    };

    const wcEp = {
      distance_m: state.wcDistanceM,
      duration_s: state.wcDurationS,
      n_stops: Math.round(state.wcStops),
      n_jerky_events: Math.round(state.wcJerks),
      collisions: Math.round(state.wcCollisions),
      near_collisions: Math.round(state.wcNearCollisions),
      therapist_interventions: Math.round(state.wcInterventions),
      avoidance_triggers: Math.round(state.wcAvoidance),
      task_success: Boolean(state.wcTaskSuccess),
      path_deviation_m: state.wcPathDevM,
      comfort: state.wcComfort,
      anxiety: state.wcAnxiety,
      fatigue: state.wcFatigue,
      valid_sensors: true,
      rehab_phase: phaseCode
    };

    const kneeEval = E.scoreKnee(kneeEp);
    const ankleEval = E.scoreAnkle(ankleEp);
    const armEval = E.scoreArm(armEp);
    const wcEval = E.scoreWheelchair(wcEp);
    const coupledEval = E.scoreCoupled(
      kneeEval.p,
      kneeEval.valid,
      ankleEval.p,
      ankleEval.valid,
      armEval.p,
      armEval.valid,
      state.lambda,
      true
    );

    return {
      phaseCode,
      kneeEp,
      ankleEp,
      armEp,
      wcEp,
      evals: {
        knee_gait: kneeEval,
        ankle_gait: ankleEval,
        arm_reach: armEval,
        wc_drive: wcEval,
        task_walk_carry_place: coupledEval
      }
    };
  }

  function synthesizeAllSeries(epBundle) {
    const N = 24;
    const kneeItems = [];
    const ankleItems = [];
    const armItems = [];
    const wcItems = [];
    const coupledItems = [];

    for (let i = 1; i <= N; i++) {
      const zk = E.invNormal(E.halton(i, 2));
      const za = E.invNormal(E.halton(i, 3));
      const zr = E.invNormal(E.halton(i, 5));
      const zw = E.invNormal(E.halton(i + 15, 7));

      const kEval =
        i === 1
          ? epBundle.evals.knee_gait
          : E.scoreKnee({
              ...epBundle.kneeEp,
              stance_stability: E.clampRange(state.kneeStance + 0.08 * zk, 0.05, 0.99),
              swing_flexion_score: E.clampRange(state.kneeFlexion + 0.09 * zk, 0.05, 0.99),
              user_torque_share: E.clampRange(state.kneeShare + 0.07 * za, 0.01, 0.99),
              symmetry: E.clampRange(state.kneeSymmetry + 0.08 * zk, 0.05, 0.99)
            });

      const aEval =
        i === 1
          ? epBundle.evals.ankle_gait
          : E.scoreAnkle({
              ...epBundle.ankleEp,
              toe_clearance_score: E.clampRange(state.ankleClearance + 0.10 * za, 0.05, 0.99),
              pushoff_timing_score: E.clampRange(state.anklePushoff + 0.09 * za, 0.05, 0.99),
              user_torque_share: E.clampRange(state.ankleShare + 0.08 * zk, 0.01, 0.99)
            });

      const rEval =
        i === 1
          ? epBundle.evals.arm_reach
          : E.scoreArm({
              ...epBundle.armEp,
              endpoint_error_cm: Math.max(0.1, state.errorCm + 0.85 * zr),
              smoothness: E.clampRange(state.smoothness - 0.08 * zr, 0.10, 0.99),
              user_force_share: E.clampRange(state.userShare + 0.09 * zw, 0.02, 0.99),
              compensation: E.clampRange(state.compensation + 0.09 * zr, 0.0, 0.98)
            });

      const wEval =
        i === 1
          ? epBundle.evals.wc_drive
          : E.scoreWheelchair({
              ...epBundle.wcEp,
              path_deviation_m: Math.max(0.02, state.wcPathDevM + 0.10 * zw),
              comfort: E.clampRange(state.wcComfort - 0.06 * zw, 0.10, 0.99),
              anxiety: E.clampRange(state.wcAnxiety + 0.06 * zw, 0.0, 0.95)
            });

      const cEval = E.scoreCoupled(
        kEval.p,
        kEval.valid,
        aEval.p,
        aEval.valid,
        rEval.p,
        rEval.valid,
        state.lambda,
        true
      );

      kneeItems.push(kEval);
      ankleItems.push(aEval);
      armItems.push(rEval);
      wcItems.push(wEval);
      coupledItems.push(cEval);
    }

    const out = {
      knee_gait: kneeItems,
      ankle_gait: ankleItems,
      arm_reach: armItems,
      wc_drive: wcItems,
      task_walk_carry_place: coupledItems
    };
    if (
      state.importedSeries &&
      state.importedSeries.domainKey &&
      Array.isArray(state.importedSeries.values) &&
      out[state.importedSeries.domainKey]
    ) {
      out[state.importedSeries.domainKey] = state.importedSeries.values.map((v) => ({
        valid: typeof v === "number" && Number.isFinite(v) && v >= 0.0 && v <= 1.0,
        p: typeof v === "number" && Number.isFinite(v) ? E.clamp01(v) : 0.0
      }));
    }
    return out;
  }

  function setupCanvas(canvas) {
    const rect = canvas.parentElement.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    const w = Math.max(220, Math.floor(rect.width));
    const h = Math.max(160, Math.floor(rect.height));
    if (canvas.width !== Math.floor(w * dpr) || canvas.height !== Math.floor(h * dpr)) {
      canvas.width = Math.floor(w * dpr);
      canvas.height = Math.floor(h * dpr);
    }
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx, w, h };
  }

  function drawBodyCurves(seriesList, activeKernel, pal) {
    const canvas = document.getElementById("canvasBodyCurves");
    const { ctx, w, h } = setupCanvas(canvas);
    ctx.fillStyle = pal.bg;
    ctx.fillRect(0, 0, w, h);

    const pad = { left: 44, right: 16, top: 16, bottom: 34 };
    const pw = w - pad.left - pad.right;
    const ph = h - pad.top - pad.bottom;
    const xOf = (t) => pad.left + t * pw;
    const yOf = (v) => pad.top + (1.0 - v) * ph;

    ctx.strokeStyle = pal.grid;
    ctx.lineWidth = 1;
    ctx.font = "11px ui-monospace, monospace";
    ctx.fillStyle = pal.axisText;
    for (let g = 0; g <= 5; g++) {
      const v = g / 5;
      ctx.beginPath();
      ctx.moveTo(pad.left, yOf(v));
      ctx.lineTo(pad.left + pw, yOf(v));
      ctx.stroke();
      ctx.textAlign = "right";
      ctx.textBaseline = "middle";
      ctx.fillText(v.toFixed(1), pad.left - 6, yOf(v));

      ctx.beginPath();
      ctx.moveTo(xOf(v), pad.top);
      ctx.lineTo(xOf(v), pad.top + ph);
      ctx.stroke();
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      ctx.fillText(v.toFixed(1), xOf(v), pad.top + ph + 7);
    }

    // Kernel density phi'(tau)
    let maxP = 0.001;
    const pts = [];
    for (let i = 0; i <= 160; i++) {
      const t = i / 160;
      const d = activeKernel.phiPrime(t);
      pts.push({ t, d });
      if (d > maxP) maxP = d;
    }
    ctx.beginPath();
    ctx.moveTo(xOf(0), yOf(0));
    for (let i = 0; i < pts.length; i++) {
      ctx.lineTo(xOf(pts[i].t), yOf((pts[i].d / maxP) * 0.88));
    }
    ctx.lineTo(xOf(1), yOf(0));
    ctx.closePath();
    ctx.fillStyle = pal.kernelFill;
    ctx.fill();

    // Threshold markers 0.50, 0.70, 0.85
    const bars = [
      { t: 0.50, lbl: "0.50 OK" },
      { t: 0.70, lbl: "0.70 Good" },
      { t: 0.85, lbl: "0.85 High" }
    ];
    for (let i = 0; i < bars.length; i++) {
      const bar = bars[i];
      ctx.strokeStyle = pal.barLine;
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(xOf(bar.t), pad.top);
      ctx.lineTo(xOf(bar.t), pad.top + ph);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = pal.barText;
      ctx.textAlign = "right";
      ctx.textBaseline = "bottom";
      ctx.fillText(bar.lbl, xOf(bar.t) - 4, pad.top + ph - 5);
    }

    // Step curves A_tau(p)
    for (let sIdx = 0; sIdx < seriesList.length; sIdx++) {
      const s = seriesList[sIdx];
      const sorted = s.ps.slice().sort((a, b) => a - b);
      const n = sorted.length;
      if (n === 0) continue;
      ctx.strokeStyle = s.color;
      ctx.lineWidth = s.width || 2.3;
      ctx.beginPath();
      let idx = 0;
      while (idx < n && sorted[idx] <= 0) idx++;
      let frac = (n - idx) / n;
      ctx.moveTo(xOf(0), yOf(frac));
      let prev = 0;
      while (idx < n) {
        const nxt = sorted[idx];
        ctx.lineTo(xOf(nxt), yOf(frac));
        while (idx < n && sorted[idx] <= nxt) idx++;
        frac = (n - idx) / n;
        ctx.lineTo(xOf(nxt), yOf(frac));
        prev = nxt;
      }
      if (prev < 1) ctx.lineTo(xOf(1), yOf(0));
      ctx.stroke();
    }

    // Probe line tau*
    const px = xOf(state.probeTau);
    ctx.strokeStyle = pal.probe;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([4, 3]);
    ctx.beginPath();
    ctx.moveTo(px, pad.top);
    ctx.lineTo(px, pad.top + ph);
    ctx.stroke();
    ctx.setLineDash([]);

    for (let sIdx = 0; sIdx < seriesList.length; sIdx++) {
      const s = seriesList[sIdx];
      if (s.ps.length === 0) continue;
      const f = s.ps.filter((v) => v > state.probeTau).length / s.ps.length;
      ctx.beginPath();
      ctx.arc(px, yOf(f), 4.5, 0, Math.PI * 2);
      ctx.fillStyle = s.color;
      ctx.fill();
      ctx.strokeStyle = pal.probeStroke;
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }
  }

  function drawDomainComponents(components, pal) {
    const canvas = document.getElementById("canvasDomainComponents");
    const { ctx, w, h } = setupCanvas(canvas);
    ctx.fillStyle = pal.bg;
    ctx.fillRect(0, 0, w, h);

    if (!components || components.length === 0) return;

    const pad = { left: 132, right: 44, top: 10, bottom: 14 };
    const pw = Math.max(40, w - pad.left - pad.right);
    const rowH = (h - pad.top - pad.bottom) / components.length;

    ctx.font = "11px ui-monospace, monospace";
    for (let idx = 0; idx < components.length; idx++) {
      const c = components[idx];
      const cy = pad.top + (idx + 0.5) * rowH;
      const barW = Math.max(2, E.clamp01(c.val) * pw);

      ctx.fillStyle = pal.trackBg;
      ctx.fillRect(pad.left, cy - 8, pw, 16);

      ctx.fillStyle = c.val >= 0.70 ? pal.green : c.val >= 0.45 ? pal.yellow : pal.red;
      ctx.fillRect(pad.left, cy - 8, barW, 16);

      ctx.fillStyle = pal.axisText;
      ctx.textAlign = "right";
      ctx.textBaseline = "middle";
      ctx.fillText(c.label, pad.left - 8, cy);

      ctx.fillStyle = pal.valueText;
      ctx.textAlign = "left";
      ctx.fillText(c.val.toFixed(2), pad.left + pw + 6, cy);
    }
  }

  function drawDeviceSpectrum(cards, pal) {
    const canvas = document.getElementById("canvasDeviceBars");
    const { ctx, w, h } = setupCanvas(canvas);
    ctx.fillStyle = pal.bg;
    ctx.fillRect(0, 0, w, h);

    const pad = { left: 36, right: 12, top: 18, bottom: 32 };
    const pw = w - pad.left - pad.right;
    const ph = h - pad.top - pad.bottom;
    const yOf = (v) => pad.top + (1.0 - v) * ph;

    ctx.strokeStyle = pal.grid;
    ctx.font = "10.5px ui-monospace, monospace";
    ctx.fillStyle = pal.axisText;
    for (let g = 0; g <= 4; g++) {
      const v = g / 4;
      ctx.beginPath();
      ctx.moveTo(pad.left, yOf(v));
      ctx.lineTo(pad.left + pw, yOf(v));
      ctx.stroke();
      ctx.textAlign = "right";
      ctx.textBaseline = "middle";
      ctx.fillText(v.toFixed(2), pad.left - 5, yOf(v));
    }

    const gw = pw / cards.length;
    const bw = Math.min(14, gw * 0.22);

    for (let idx = 0; idx < cards.length; idx++) {
      const c = cards[idx];
      const cx = pad.left + (idx + 0.5) * gw;
      const series = [
        { val: c.a70, col: pal.knee },
        { val: c.a85, col: pal.coupled },
        { val: c.k_phi, col: pal.arm }
      ];
      for (let j = 0; j < series.length; j++) {
        const s = series[j];
        const bh = Math.max(1, s.val * ph);
        const x = cx + (j - 1.5) * (bw + 2);
        ctx.fillStyle = s.col;
        ctx.fillRect(x, pad.top + ph - bh, bw, bh);
      }

      ctx.fillStyle = pal.axisText;
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      ctx.fillText(c.shortName, cx, pad.top + ph + 8);
    }
  }

  function drawGreenDial(greenPct, pal) {
    const canvas = document.getElementById("canvasGreenDial");
    const { ctx, w, h } = setupCanvas(canvas);
    ctx.fillStyle = pal.bg;
    ctx.fillRect(0, 0, w, h);

    const cx = w / 2;
    const cy = h * 0.58;
    const radius = Math.min(w, h) * 0.36;
    const startAngle = Math.PI * 0.8;
    const totalSweep = Math.PI * 1.4;
    const endAngle = startAngle + totalSweep;

    ctx.lineCap = "round";
    ctx.lineWidth = 18;
    ctx.strokeStyle = pal.trackBg;
    ctx.beginPath();
    ctx.arc(cx, cy, radius, startAngle, endAngle);
    ctx.stroke();

    const frac = E.clamp01(greenPct / 100.0);
    const activeColor = greenPct >= 65 ? pal.green : greenPct >= 40 ? pal.yellow : pal.red;
    if (frac > 0.005) {
      ctx.strokeStyle = activeColor;
      ctx.beginPath();
      ctx.arc(cx, cy, radius, startAngle, startAngle + totalSweep * frac);
      ctx.stroke();
    }

    ctx.fillStyle = pal.valueText;
    ctx.font = "bold 28px ui-monospace, monospace";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(Math.round(greenPct) + "%", cx, cy - 6);

    ctx.fillStyle = pal.axisText;
    ctx.font = "12px ui-sans-serif, system-ui, sans-serif";
    ctx.fillText("More Green Over Time (A_0.70)", cx, cy + 22);
  }

  function setLevelClass(el, level) {
    el.classList.remove("level-green", "level-yellow", "level-red");
    if (level === E.AdvisoryLevel.RED) {
      el.classList.add("level-red");
    } else if (level === E.AdvisoryLevel.YELLOW) {
      el.classList.add("level-yellow");
    } else {
      el.classList.add("level-green");
    }
  }

  function setRuleBadge(elId, label, active, styleClass, activeText) {
    const el = document.getElementById(elId);
    el.classList.remove("rule-alert", "rule-warn", "rule-pass");
    const stateText = active ? activeText : "OFF";
    if (active && styleClass) {
      el.classList.add(styleClass);
    }
    el.innerHTML = "<span>" + escapeHtml(label) + "</span><span>" + escapeHtml(stateText) + "</span>";
  }

  function computeFullModel() {
    const epBundle = buildActiveEpisodes();
    const series = synthesizeAllSeries(epBundle);
    const phaseCode = epBundle.phaseCode;

    const stats = {
      knee_gait: E.summarizeSlice(series.knee_gait, phaseCode, false),
      ankle_gait: E.summarizeSlice(series.ankle_gait, phaseCode, false),
      arm_reach: E.summarizeSlice(series.arm_reach, phaseCode, false),
      wc_drive: E.summarizeSlice(series.wc_drive, phaseCode, false),
      task_walk_carry_place: E.summarizeSlice(series.task_walk_carry_place, phaseCode, false)
    };

    const activeStat = stats[state.activeDomain] || stats.arm_reach;
    const activeEval = epBundle.evals[state.activeDomain] || epBundle.evals.arm_reach;

    const currentInstabilityCount =
      state.activeDomain === "knee_gait" && state.kneeStumble
        ? 2
        : state.activeDomain === "ankle_gait" && state.ankleDropFoot
        ? 2
        : state.activeDomain === "wc_drive" && state.wcCollisions > 0
        ? 2
        : state.activeDomain === "arm_reach" && state.abortEvent
        ? 1
        : 0;

    const currentAborts =
      (state.activeDomain === "arm_reach" && state.abortEvent) ||
      (state.activeDomain === "wc_drive" && state.wcCollisions > 0)
        ? 1
        : 0;

    const currentSessionSummary = {
      rehab_phase: phaseCode,
      n_valid: activeStat.n_valid,
      a50: activeStat.a50,
      a70: activeStat.a70,
      a85: activeStat.a85,
      mean_pain: state.pain,
      aborts: currentAborts,
      instability_count: currentInstabilityCount
    };

    const sessions = (state.priorSessions || []).concat([currentSessionSummary]);
    const activePType = E.normalizePType(state.activeDomain);
    const rules = E.evaluateRules(activePType, state.daysWithoutInstability, sessions);

    return {
      epBundle,
      series,
      stats,
      activeStat,
      activeEval,
      activePType,
      phaseCode,
      sessions,
      rules
    };
  }

  function renderAll() {
    const pal = getPalette();
    const model = computeFullModel();
    const activeKernel = E.buildKernel(model.phaseCode, false);

    // Top KPIs
    const domainMeta = P.DOMAIN_TABS.find((d) => d.key === state.activeDomain) || P.DOMAIN_TABS[2];
    document.getElementById("kpiEpisodeDomain").textContent = "Active Episode " + domainMeta.badge + "(x)";
    document.getElementById("kpiEpisodeP").textContent = model.activeEval.p.toFixed(3);
    const linearVal =
      typeof model.activeEval.linear_p === "number"
        ? model.activeEval.linear_p
        : model.activeEval.p;
    document.getElementById("kpiLinearHint").textContent = "pre-gate: " + linearVal.toFixed(3);

    const gateVal = typeof model.activeEval.gate === "number" ? model.activeEval.gate : 1.0;
    const gatePill = document.getElementById("gateStatusPill");
    gatePill.textContent = "GATE " + gateVal.toFixed(2);
    setLevelClass(
      gatePill,
      gateVal >= 0.95 ? E.AdvisoryLevel.GREEN : gateVal > 0.0 ? E.AdvisoryLevel.YELLOW : E.AdvisoryLevel.RED
    );

    document.getElementById("kpiMStar").textContent = state.mStar.toFixed(2);
    const effortIdx = model.activeEval.components.findIndex((c) => c.label.indexOf("Effort") >= 0);
    const matchVal =
      effortIdx >= 0
        ? model.activeEval.components[effortIdx].val
        : model.activeEval.components.length > 0
        ? model.activeEval.components[0].val
        : 1.0;
    document.getElementById("kpiEffortMatch").textContent = Math.round(matchVal * 100) + "%";

    document.getElementById("kpiActiveSessionTitle").textContent = domainMeta.shortLabel + " Session";
    document.getElementById("armKernelBadge").textContent = activeKernel.label;
    document.getElementById("kpiActiveKphi").textContent = model.activeStat.k_phi.toFixed(3);
    document.getElementById("kpiActiveA70").textContent = Math.round(model.activeStat.a70 * 100) + "%";
    document.getElementById("kpiActiveA85").textContent = Math.round(model.activeStat.a85 * 100) + "%";

    const coupledStat = model.stats.task_walk_carry_place;
    document.getElementById("coupledLambdaBadge").textContent = "\u03bb = " + state.lambda.toFixed(2);
    document.getElementById("kpiCoupledKphi").textContent = coupledStat.k_phi.toFixed(3);
    document.getElementById("kpiCoupledA70").textContent = Math.round(coupledStat.a70 * 100) + "%";

    const limbMeans = [
      { name: "Knee", v: model.stats.knee_gait.mean_p },
      { name: "Ankle", v: model.stats.ankle_gait.mean_p },
      { name: "Arm", v: model.stats.arm_reach.mean_p }
    ].sort((a, b) => a.v - b.v);
    document.getElementById("kpiWeakestLimb").textContent = limbMeans[0].name;

    // Conjunctive Gate KPI + Panel
    const latestTwo = model.sessions.slice(-2);
    const twoA70Met = latestTwo.length >= 2 && latestTwo.every((s) => s.a70 >= 0.65);
    const twoPainMet = latestTwo.length >= 2 && latestTwo.every((s) => s.mean_pain <= 0.20);
    const twoAbortsMet =
      !model.rules.S1 &&
      !model.rules.S2 &&
      latestTwo.length >= 2 &&
      latestTwo.every((s) => s.aborts === 0);

    const decBadge = document.getElementById("clinicalDecisionBadge");
    const decShort = document.getElementById("clinicalGateShort");
    const gateVerdict = document.getElementById("conjunctiveGateVerdict");

    if (model.rules.S1 || model.rules.S2) {
      decBadge.textContent = "SAFETY HOLD";
      gateVerdict.textContent = "SAFETY HOLD";
      setLevelClass(decBadge, E.AdvisoryLevel.RED);
      setLevelClass(gateVerdict, E.AdvisoryLevel.RED);
      decShort.textContent =
        "Safety advisory triggered (S1/S2); suspend phase advancement and review comfort/instability.";
    } else if (model.rules.conjunctive_gate_passed) {
      decBadge.textContent = "GATE PASSED";
      gateVerdict.textContent = "ADVANCE ADVISORY";
      setLevelClass(decBadge, E.AdvisoryLevel.GREEN);
      setLevelClass(gateVerdict, E.AdvisoryLevel.GREEN);
      decShort.textContent =
        "Conjunctive Gate met: A_0.70 >= 65% (2+ sessions), mean_pain <= 0.20, 0 aborts (advisory only).";
    } else {
      decBadge.textContent = "HOLD PHASE";
      gateVerdict.textContent = "HOLD PHASE";
      setLevelClass(decBadge, E.AdvisoryLevel.YELLOW);
      setLevelClass(gateVerdict, E.AdvisoryLevel.YELLOW);
      decShort.textContent =
        "Consolidate current phase until A_0.70 >= 65% across 2 sessions with pain <= 0.20 and 0 aborts.";
    }

    const chkA70 = document.getElementById("gateCheckA70");
    chkA70.classList.toggle("is-met", twoA70Met);
    chkA70.classList.toggle("is-unmet", !twoA70Met);
    document.getElementById("gateValA70").textContent =
      "Latest A_0.70=" + Math.round(model.activeStat.a70 * 100) + "% (req >= 65% x2)";

    const chkPain = document.getElementById("gateCheckPain");
    chkPain.classList.toggle("is-met", twoPainMet);
    chkPain.classList.toggle("is-unmet", !twoPainMet);
    document.getElementById("gateValPain").textContent =
      "mean_pain=" + state.pain.toFixed(2) + " (req <= 0.20)";

    const chkAborts = document.getElementById("gateCheckAborts");
    chkAborts.classList.toggle("is-met", twoAbortsMet);
    chkAborts.classList.toggle("is-unmet", !twoAbortsMet);
    document.getElementById("gateValAborts").textContent =
      twoAbortsMet ? "0 aborts & !S1/!S2" : "Abort or S1/S2 active";

    // Sync slider labels
    document.getElementById("activePresetLabel").textContent = state.label;
    document.getElementById("valErrorCm").textContent = state.errorCm.toFixed(1) + " cm";
    document.getElementById("valSmooth").textContent = state.smoothness.toFixed(2);
    document.getElementById("valUserShare").textContent = state.userShare.toFixed(2);
    document.getElementById("valMStar").textContent = state.mStar.toFixed(2);
    document.getElementById("valComp").textContent = state.compensation.toFixed(2);
    document.getElementById("valTorque").textContent = state.torque.toFixed(2);
    document.getElementById("valComfort").textContent = state.comfort.toFixed(2);
    document.getElementById("valPain").textContent = state.pain.toFixed(2);

    document.getElementById("valKneeStance").textContent = state.kneeStance.toFixed(2);
    document.getElementById("valKneeFlexion").textContent = state.kneeFlexion.toFixed(2);
    document.getElementById("valKneeShare").textContent = state.kneeShare.toFixed(2);
    document.getElementById("valKneeSymmetry").textContent = state.kneeSymmetry.toFixed(2);
    document.getElementById("valKneeTorque").textContent = state.kneeTorque.toFixed(2);

    document.getElementById("valAnkleClearance").textContent = state.ankleClearance.toFixed(2);
    document.getElementById("valAnklePushoff").textContent = state.anklePushoff.toFixed(2);
    document.getElementById("valAnkleShare").textContent = state.ankleShare.toFixed(2);
    document.getElementById("valAnkleLoad").textContent = state.ankleLoad.toFixed(2);

    document.getElementById("valWcDistance").textContent = state.wcDistanceM.toFixed(1) + " m";
    document.getElementById("valWcDuration").textContent = Math.round(state.wcDurationS) + " s";
    document.getElementById("valWcPathDev").textContent = state.wcPathDevM.toFixed(2) + " m";
    document.getElementById("valWcCollisions").textContent = String(Math.round(state.wcCollisions));
    document.getElementById("valWcStops").textContent = String(Math.round(state.wcStops));
    document.getElementById("valWcJerks").textContent = String(Math.round(state.wcJerks));
    document.getElementById("valWcNear").textContent = String(Math.round(state.wcNearCollisions));
    document.getElementById("valWcInterventions").textContent = String(Math.round(state.wcInterventions));
    document.getElementById("valWcAvoidance").textContent = String(Math.round(state.wcAvoidance));
    document.getElementById("valWcComfort").textContent = state.wcComfort.toFixed(2);
    document.getElementById("valWcAnxiety").textContent = state.wcAnxiety.toFixed(2);
    document.getElementById("valWcFatigue").textContent = state.wcFatigue.toFixed(2);

    document.getElementById("valDaysNoInstab").textContent = Math.round(state.daysWithoutInstability) + " days";
    document.getElementById("valCouplingLambda").textContent = state.lambda.toFixed(2);
    document.getElementById("valProbeTau").textContent = state.probeTau.toFixed(2);
    document.getElementById("slProbeTau").value = String(state.probeTau);

    // Cards for 5 domains
    const cards = [
      {
        key: "knee_gait",
        shortName: "Knee",
        fullName: "KneeExo_V5 (p_knee)",
        textClass: "domain-text-knee",
        color: pal.knee,
        ...model.stats.knee_gait
      },
      {
        key: "ankle_gait",
        shortName: "Ankle",
        fullName: "AnkleExo_A1 (p_ankle)",
        textClass: "domain-text-ankle",
        color: pal.ankle,
        ...model.stats.ankle_gait
      },
      {
        key: "arm_reach",
        shortName: "Arm",
        fullName: "ArmRobot_R1 (p_arm)",
        textClass: "domain-text-arm",
        color: pal.arm,
        ...model.stats.arm_reach
      },
      {
        key: "wc_drive",
        shortName: "Wheelchair",
        fullName: "Powered Wheelchair (wc_drive)",
        textClass: "domain-text-wc",
        color: pal.wc,
        ...model.stats.wc_drive
      },
      {
        key: "task_walk_carry_place",
        shortName: "Walk+Carry",
        fullName: "Coupled Walk+Carry (ADL)",
        textClass: "domain-text-coupled",
        color: pal.coupled,
        ...model.stats.task_walk_carry_place
      }
    ];

    // Probe Bar (zero inline styles)
    document.getElementById("probeReadoutBar").innerHTML = cards
      .map((c) => {
        const pct = c.ps.length
          ? Math.round((c.ps.filter((v) => v > state.probeTau).length / c.ps.length) * 100)
          : 0;
        return (
          '<div class="probe-cell">' +
          '<span class="' +
          c.textClass +
          '">' +
          escapeHtml(c.shortName) +
          " &gt; " +
          state.probeTau.toFixed(2) +
          "</span>" +
          "<strong>" +
          pct +
          "%</strong>" +
          "</div>"
        );
      })
      .join("");

    // Summary Table (zero inline styles)
    const bodyMeanK = cards.reduce((s, c) => s + c.k_phi, 0) / cards.length;
    document.getElementById("wholeBodyBarycenterReadout").textContent =
      "Body Mean K_phi: " + bodyMeanK.toFixed(3);
    document.getElementById("summaryCardTableBody").innerHTML = cards
      .map(
        (c) =>
          "<tr>" +
          '<td class="' +
          c.textClass +
          '"><strong>' +
          escapeHtml(c.fullName) +
          "</strong></td>" +
          "<td>" +
          escapeHtml(c.phase) +
          "</td>" +
          '<td class="num">' +
          c.mean_p.toFixed(3) +
          "</td>" +
          '<td class="num">' +
          Math.round(c.a50 * 100) +
          "%</td>" +
          '<td class="num"><strong>' +
          Math.round(c.a70 * 100) +
          "%</strong></td>" +
          '<td class="num">' +
          Math.round(c.a85 * 100) +
          "%</td>" +
          '<td class="num"><strong>' +
          c.k_phi.toFixed(3) +
          "</strong></td>" +
          "</tr>"
      )
      .join("");

    // Advisory notes
    const notes = [];
    if (state.wcCollisions > 0) {
      notes.push(
        "Wheelchair collision gate triggered (collisions=" +
          Math.round(state.wcCollisions) +
          "): safety_score=0.00 and wc_drive p=0.00 (non-compensatory)."
      );
    }
    const lagging = cards.slice(0, 4).filter((c) => c.a70 < 0.65);
    if (lagging.length > 0) {
      notes.push(
        lagging.map((l) => l.shortName).join(", ") +
          " below 65% A_0.70 bar (" +
          lagging.map((l) => Math.round(l.a70 * 100) + "%").join(", ") +
          ") -- prioritize weakest-link quality before advancing coupled ADL."
      );
    } else {
      notes.push(
        "All single-modality domains exceed 65% A_0.70 good-episode coverage (advisory only)."
      );
    }
    if (Math.abs(state.userShare - state.mStar) > 0.22) {
      notes.push(
        state.userShare < state.mStar
          ? "Arm user force share (" +
              state.userShare.toFixed(2) +
              ") is below target m* (" +
              state.mStar.toFixed(2) +
              "); consider lowering passive assist."
          : "Arm user force share (" +
              state.userShare.toFixed(2) +
              ") exceeds target m* (" +
              state.mStar.toFixed(2) +
              "); monitor for fatigue or compensation."
      );
    }
    document.getElementById("clinicalNotesBox").innerHTML = notes
      .map((n) => "<div>&bull; " + escapeHtml(n) + "</div>")
      .join("");

    // Sliding-Window Ring Buffer UI
    const ring = ringBuffer.state();
    document.getElementById("ringWarmupPill").textContent =
      ring.n_valid + " / " + ring.W + (ring.warmed_up ? " (Warmed)" : " (Warm-up)");

    const bSafety = document.getElementById("bannerSafety");
    setLevelClass(bSafety, ring.safety);
    document.getElementById("stateSafety").textContent = ring.safety_label;
    document.getElementById("detailSafety").textContent =
      ring.n_valid === 0
        ? "Awaiting valid cycle"
        : "Instab(10)=" + ring.instability_last_10 + ", A_0.5,w=" + Math.round(ring.a50_w * 100) + "%";

    const bQuality = document.getElementById("bannerQuality");
    setLevelClass(bQuality, ring.quality);
    document.getElementById("stateQuality").textContent = ring.quality_label;
    document.getElementById("detailQuality").textContent = ring.warmed_up
      ? "A_0.7,w=" + Math.round(ring.a70_w * 100) + "%"
      : "Suppressed until n >= " + Math.floor(ring.W / 2);

    const bProg = document.getElementById("bannerProgression");
    setLevelClass(bProg, ring.progression);
    document.getElementById("stateProgression").textContent = ring.progression_label;
    document.getElementById("detailProgression").textContent = ring.warmed_up
      ? "A_0.85,w=" + Math.round(ring.a85_w * 100) + "%"
      : "Suppressed until n >= " + Math.floor(ring.W / 2);

    document.getElementById("ringA50").textContent = Math.round(ring.a50_w * 100) + "%";
    document.getElementById("ringA70").textContent = Math.round(ring.a70_w * 100) + "%";
    document.getElementById("ringA85").textContent = Math.round(ring.a85_w * 100) + "%";
    document.getElementById("ringInst10").textContent = String(ring.instability_last_10);
    document.getElementById("ringIncomplete").textContent = String(ring.incomplete_count);

    // S1-P3 Badges
    setRuleBadge("badgeS1", "S1 Acute Drop", model.rules.S1, "rule-alert", "ACTIVE");
    setRuleBadge("badgeS2", "S2 Low Safety", model.rules.S2, "rule-alert", "ACTIVE");
    setRuleBadge("badgeQ1", "Q1 Early Low", model.rules.Q1, "rule-warn", "ACTIVE");
    setRuleBadge("badgeQ2", "Q2 Late Plateau", model.rules.Q2, "rule-warn", "ACTIVE");
    setRuleBadge("badgeP1", "P1 Device Prog", model.rules.P1, "rule-pass", "READY");
    setRuleBadge("badgeP2", "P2 Phase Shift", model.rules.P2, "rule-pass", "READY");
    setRuleBadge("badgeP3", "P3 Walk+Carry", model.rules.P3, "rule-pass", "READY");
    setRuleBadge(
      "badgeGate",
      "Conj Gate",
      model.rules.conjunctive_gate_passed,
      "rule-pass",
      "PASS"
    );

    // Subchart title & canvases
    document.getElementById("subchartDomainTitle").textContent =
      domainMeta.shortLabel + " Component Breakdown";

    drawBodyCurves(
      cards.map((c) => ({
        ps: c.ps,
        color: c.color,
        width: c.key === state.activeDomain ? 3.0 : 2.0
      })),
      activeKernel,
      pal
    );
    drawDomainComponents(model.activeEval.components, pal);
    drawDeviceSpectrum(cards, pal);

    // Green-Time Patient Mode
    const greenPct = Math.round(model.activeStat.a70 * 100);
    const gtBadge = document.getElementById("greenTimeBadge");
    gtBadge.textContent = "GREEN TIME " + greenPct + "%";
    setLevelClass(
      gtBadge,
      greenPct >= 65
        ? E.AdvisoryLevel.GREEN
        : greenPct >= 40
        ? E.AdvisoryLevel.YELLOW
        : E.AdvisoryLevel.RED
    );
    document.getElementById("greenDialDomainLabel").textContent = domainMeta.shortLabel;
    document.getElementById("rehabVitalSignSummary").innerHTML =
      "<div><strong>Weekly Rehab Vital Sign (" +
      escapeHtml(state.patientId) +
      " / " +
      escapeHtml(state.sessionId) +
      "):</strong></div>" +
      "<div>&bull; Good cycles (&gt; 0.70): <strong>" +
      greenPct +
      "%</strong> (Goal: 65%+ for two sessions)</div>" +
      "<div>&bull; High-mastery cycles (&gt; 0.85): <strong>" +
      Math.round(model.activeStat.a85 * 100) +
      "%</strong> | K_phi = <strong>" +
      model.activeStat.k_phi.toFixed(3) +
      "</strong></div>" +
      "<div>&bull; Advisory framing: non-clinical instrumentation only (advisory_only=True, clinical_action_authorized=False).</div>";

    drawGreenDial(greenPct, pal);
  }

  function renderMicroScripts() {
    const container = document.getElementById("microScriptsContainer");
    container.innerHTML = P.MICRO_SCRIPTS.map(
      (s) =>
        '<div class="script-card">' +
        '<div class="script-header">' +
        '<h4 class="script-title">' +
        escapeHtml(s.title) +
        "</h4>" +
        '<span class="pill level-green">' +
        escapeHtml(s.badge) +
        "</span>" +
        "</div>" +
        '<p class="script-body">' +
        escapeHtml(s.text) +
        "</p>" +
        "</div>"
    ).join("");
  }

  function syncUiControlsFromState() {
    document.getElementById("slErrorCm").value = String(state.errorCm);
    document.getElementById("slSmooth").value = String(state.smoothness);
    document.getElementById("slUserShare").value = String(state.userShare);
    document.getElementById("slMStar").value = String(state.mStar);
    document.getElementById("slComp").value = String(state.compensation);
    document.getElementById("slTorque").value = String(state.torque);
    document.getElementById("slComfort").value = String(state.comfort);
    document.getElementById("slPain").value = String(state.pain);

    document.getElementById("slKneeStance").value = String(state.kneeStance);
    document.getElementById("slKneeFlexion").value = String(state.kneeFlexion);
    document.getElementById("slKneeShare").value = String(state.kneeShare);
    document.getElementById("slKneeSymmetry").value = String(state.kneeSymmetry);
    document.getElementById("slKneeTorque").value = String(state.kneeTorque);

    document.getElementById("slAnkleClearance").value = String(state.ankleClearance);
    document.getElementById("slAnklePushoff").value = String(state.anklePushoff);
    document.getElementById("slAnkleShare").value = String(state.ankleShare);
    document.getElementById("slAnkleLoad").value = String(state.ankleLoad);

    document.getElementById("slWcDistance").value = String(state.wcDistanceM);
    document.getElementById("slWcDuration").value = String(state.wcDurationS);
    document.getElementById("slWcPathDev").value = String(state.wcPathDevM);
    document.getElementById("slWcCollisions").value = String(state.wcCollisions);
    document.getElementById("slWcStops").value = String(state.wcStops);
    document.getElementById("slWcJerks").value = String(state.wcJerks);
    document.getElementById("slWcNear").value = String(state.wcNearCollisions);
    document.getElementById("slWcInterventions").value = String(state.wcInterventions);
    document.getElementById("slWcAvoidance").value = String(state.wcAvoidance);
    document.getElementById("slWcComfort").value = String(state.wcComfort);
    document.getElementById("slWcAnxiety").value = String(state.wcAnxiety);
    document.getElementById("slWcFatigue").value = String(state.wcFatigue);

    document.getElementById("slDaysNoInstab").value = String(state.daysWithoutInstability);
    document.getElementById("slCouplingLambda").value = String(state.lambda);
    document.getElementById("slProbeTau").value = String(state.probeTau);

    // Phase buttons
    document.querySelectorAll(".phase-btn").forEach((b) => {
      const active = b.getAttribute("data-phase") === state.phase;
      b.classList.toggle("is-active", active);
      b.setAttribute("aria-pressed", String(active));
    });

    // Domain tabs & panels
    document.querySelectorAll(".domain-tab").forEach((tab) => {
      const dom = tab.getAttribute("data-domain");
      const active = dom === state.activeDomain;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", String(active));
    });
    P.DOMAIN_TABS.forEach((d) => {
      const panel = document.getElementById("panel_" + d.key);
      if (panel) {
        panel.classList.toggle("is-hidden", d.key !== state.activeDomain);
      }
    });

    // Preset buttons
    document.querySelectorAll(".preset-btn").forEach((b) => {
      b.classList.toggle("is-active", b.getAttribute("data-preset") === state.key);
    });

    // Toggle buttons
    const tBtn = document.getElementById("btnTaskSuccess");
    tBtn.textContent = state.taskSuccess ? "Target Hit" : "Target Missed";
    tBtn.classList.toggle("btn-good", Boolean(state.taskSuccess));
    tBtn.classList.toggle("btn-danger", !state.taskSuccess);

    const aBtn = document.getElementById("btnArmAbort");
    aBtn.textContent = state.abortEvent ? "Abort: ON" : "Abort: Off";
    aBtn.classList.toggle("btn-danger", Boolean(state.abortEvent));

    const gateBtn = document.getElementById("btnSafetyGate");
    gateBtn.setAttribute("aria-checked", String(state.safetyGateEnabled));
    gateBtn.textContent = state.safetyGateEnabled ? "Gate ON" : "Gate OFF";
    gateBtn.classList.toggle("is-on", Boolean(state.safetyGateEnabled));
    gateBtn.classList.toggle("is-alert", !state.safetyGateEnabled);

    const kStumbleBtn = document.getElementById("btnKneeStumble");
    kStumbleBtn.textContent = state.kneeStumble ? "Stumble: ON" : "Stumble: Off";
    kStumbleBtn.classList.toggle("btn-danger", Boolean(state.kneeStumble));

    const aDropBtn = document.getElementById("btnAnkleDropFoot");
    aDropBtn.textContent = state.ankleDropFoot ? "Drop-Foot: ON" : "Drop-Foot: Off";
    aDropBtn.classList.toggle("btn-danger", Boolean(state.ankleDropFoot));

    const wcBtn = document.getElementById("btnWcSuccess");
    wcBtn.textContent = state.wcTaskSuccess ? "Route Done" : "Route Incomplete";
    wcBtn.classList.toggle("btn-good", Boolean(state.wcTaskSuccess));
    wcBtn.classList.toggle("btn-danger", !state.wcTaskSuccess);
  }

  function showToast(msg) {
    const el = document.getElementById("toastBanner");
    el.textContent = msg;
    el.classList.add("is-visible");
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(() => el.classList.remove("is-visible"), 2600);
  }

  function triggerDownload(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  function copySafe(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).catch(() => fallbackCopy(text));
    } else {
      fallbackCopy(text);
    }
  }

  function fallbackCopy(text) {
    const ta = document.createElement("textarea");
    ta.className = "sr-copy-buffer";
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand("copy");
    } catch (_err) {
      // Clipboard blocked in restricted context
    }
    document.body.removeChild(ta);
  }

  function bindEvents() {
    // Theme toggle
    document.getElementById("btnThemeToggle").addEventListener("click", () => {
      const nextLight = state.theme !== "light";
      state.theme = nextLight ? "light" : "dark";
      if (nextLight) {
        document.documentElement.setAttribute("data-theme", "light");
      } else {
        document.documentElement.removeAttribute("data-theme");
      }
      const btn = document.getElementById("btnThemeToggle");
      btn.setAttribute("aria-pressed", String(nextLight));
      btn.textContent = nextLight ? "Dark Nocturnal" : "Light Vellum";
      renderAll();
    });

    // View mode toggle
    const setViewMode = (mode) => {
      state.viewMode = mode;
      const isGreen = mode === "greentime";
      document.getElementById("workbenchView").classList.toggle("is-hidden", isGreen);
      document.getElementById("greenTimeView").classList.toggle("is-hidden", !isGreen);
      const wbBtn = document.getElementById("btnModeWorkbench");
      const gtBtn = document.getElementById("btnModeGreenTime");
      wbBtn.classList.toggle("is-active", !isGreen);
      wbBtn.setAttribute("aria-pressed", String(!isGreen));
      gtBtn.classList.toggle("is-active", isGreen);
      gtBtn.setAttribute("aria-pressed", String(isGreen));
      renderAll();
    };
    document.getElementById("btnModeWorkbench").addEventListener("click", () => setViewMode("workbench"));
    document.getElementById("btnModeGreenTime").addEventListener("click", () => setViewMode("greentime"));

    // Phase selector (0..3)
    document.querySelectorAll(".phase-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const ph = btn.getAttribute("data-phase");
        state.phase = ph;
        state.mStar = P.PHASE_DEFAULT_MSTAR[ph] || 0.50;
        syncUiControlsFromState();
        renderAll();
      });
    });

    // Domain tabs (0..4)
    document.querySelectorAll(".domain-tab").forEach((tab) => {
      tab.addEventListener("click", () => {
        const dom = tab.getAttribute("data-domain");
        state.activeDomain = dom;
        ringBuffer.reset(E.normalizePType(dom));
        syncUiControlsFromState();
        renderAll();
      });
    });

    // Presets
    document.querySelectorAll(".preset-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const pKey = btn.getAttribute("data-preset");
        const preset = P.PRESETS[pKey];
        if (!preset) return;
        Object.assign(state, preset);
        state.importedSeries = null;
        ringBuffer.reset(E.normalizePType(state.activeDomain));
        syncUiControlsFromState();
        renderAll();
        showToast("Loaded preset: " + preset.label);
      });
    });

    // Sliders
    [
      ["slErrorCm", "errorCm"],
      ["slSmooth", "smoothness"],
      ["slUserShare", "userShare"],
      ["slMStar", "mStar"],
      ["slComp", "compensation"],
      ["slTorque", "torque"],
      ["slComfort", "comfort"],
      ["slPain", "pain"],
      ["slKneeStance", "kneeStance"],
      ["slKneeFlexion", "kneeFlexion"],
      ["slKneeShare", "kneeShare"],
      ["slKneeSymmetry", "kneeSymmetry"],
      ["slKneeTorque", "kneeTorque"],
      ["slAnkleClearance", "ankleClearance"],
      ["slAnklePushoff", "anklePushoff"],
      ["slAnkleShare", "ankleShare"],
      ["slAnkleLoad", "ankleLoad"],
      ["slWcDistance", "wcDistanceM"],
      ["slWcDuration", "wcDurationS"],
      ["slWcPathDev", "wcPathDevM"],
      ["slWcCollisions", "wcCollisions"],
      ["slWcStops", "wcStops"],
      ["slWcJerks", "wcJerks"],
      ["slWcNear", "wcNearCollisions"],
      ["slWcInterventions", "wcInterventions"],
      ["slWcAvoidance", "wcAvoidance"],
      ["slWcComfort", "wcComfort"],
      ["slWcAnxiety", "wcAnxiety"],
      ["slWcFatigue", "wcFatigue"],
      ["slDaysNoInstab", "daysWithoutInstability"],
      ["slCouplingLambda", "lambda"],
      ["slProbeTau", "probeTau"]
    ].forEach(([id, prop]) => {
      document.getElementById(id).addEventListener("input", (e) => {
        state[prop] = parseFloat(e.target.value);
        if (prop !== "probeTau") {
          state.importedSeries = null;
        }
        renderAll();
      });
    });

    // Boolean toggle buttons
    document.getElementById("btnTaskSuccess").addEventListener("click", () => {
      state.taskSuccess = !state.taskSuccess;
      syncUiControlsFromState();
      renderAll();
    });
    document.getElementById("btnArmAbort").addEventListener("click", () => {
      state.abortEvent = !state.abortEvent;
      syncUiControlsFromState();
      renderAll();
    });
    document.getElementById("btnSafetyGate").addEventListener("click", () => {
      state.safetyGateEnabled = !state.safetyGateEnabled;
      syncUiControlsFromState();
      renderAll();
    });
    document.getElementById("btnKneeStumble").addEventListener("click", () => {
      state.kneeStumble = !state.kneeStumble;
      syncUiControlsFromState();
      renderAll();
    });
    document.getElementById("btnAnkleDropFoot").addEventListener("click", () => {
      state.ankleDropFoot = !state.ankleDropFoot;
      syncUiControlsFromState();
      renderAll();
    });
    document.getElementById("btnWcSuccess").addEventListener("click", () => {
      state.wcTaskSuccess = !state.wcTaskSuccess;
      syncUiControlsFromState();
      renderAll();
    });

    // Sliding-Window Simulator buttons
    document.getElementById("btnPushGood").addEventListener("click", () => {
      ringBuffer.push(0.86, false, true);
      renderAll();
    });
    document.getElementById("btnPushComp").addEventListener("click", () => {
      ringBuffer.push(0.56, false, true);
      renderAll();
    });
    document.getElementById("btnPushInstab").addEventListener("click", () => {
      ringBuffer.push(0.0, true, true);
      renderAll();
    });
    document.getElementById("btnPushIncomplete").addEventListener("click", () => {
      ringBuffer.push(NaN, false, false);
      renderAll();
    });
    document.getElementById("btnResetRing").addEventListener("click", () => {
      ringBuffer.reset(E.normalizePType(state.activeDomain));
      renderAll();
    });

    // Canvas drag probe
    const mainC = document.getElementById("canvasBodyCurves");
    let dragging = false;
    function setProbeFromX(clientX) {
      const rect = mainC.getBoundingClientRect();
      const t = (clientX - rect.left - 44) / Math.max(1, rect.width - 60);
      state.probeTau = E.clampRange(Math.round(t * 100) / 100, 0.10, 0.98);
      renderAll();
    }
    mainC.addEventListener("pointerdown", (e) => {
      dragging = true;
      setProbeFromX(e.clientX);
    });
    window.addEventListener("pointermove", (e) => {
      if (dragging) setProbeFromX(e.clientX);
    });
    window.addEventListener("pointerup", () => {
      dragging = false;
    });

    // Modal Import JSON
    const modal = document.getElementById("importModal");
    document.getElementById("btnOpenModal").addEventListener("click", () => {
      const sample = {
        episode_id: "SUBJ_0007_reach_012",
        signals: {
          movement_smoothness: state.smoothness,
          max_assist_torque: state.torque,
          user_force_share: state.userShare
        },
        outcome: {
          task_success: state.taskSuccess,
          endpoint_error_cm: state.errorCm,
          compensation_score: state.compensation,
          pain_rating: state.pain,
          comfort_rating: state.comfort
        },
        meta: { phase: state.phase }
      };
      document.getElementById("textareaImportJson").value = JSON.stringify(sample, null, 2);
      document.getElementById("modalError").classList.add("is-hidden");
      modal.classList.add("is-open");
    });

    document.getElementById("btnCloseModal").addEventListener("click", () => {
      modal.classList.remove("is-open");
    });

    document.getElementById("btnApplyJson").addEventListener("click", () => {
      try {
        const obj = JSON.parse(document.getElementById("textareaImportJson").value);
        if (obj && (obj.schema === "zoe_swellmark_gam1_session_v1" || Array.isArray(obj.p_values))) {
          if (!Array.isArray(obj.p_values) || obj.p_values.length === 0) {
            throw new Error("Session JSON must include a non-empty p_values array.");
          }
          const pTypeCode = obj.p_type !== undefined ? E.normalizePType(obj.p_type) : E.normalizePType(state.activeDomain);
          const domainKey = E.PTYPE_NAMES[pTypeCode];
          const phaseCode = obj.rehab_phase !== undefined ? E.normalizePhase(obj.rehab_phase) : E.normalizePhase(state.phase);
          const phaseName = E.PHASE_NAMES[phaseCode];

          state.activeDomain = domainKey;
          state.phase = phaseName;
          state.mStar = P.PHASE_DEFAULT_MSTAR[phaseName] !== undefined ? P.PHASE_DEFAULT_MSTAR[phaseName] : 0.50;
          if (typeof obj.patient_id === "string" && obj.patient_id.trim()) {
            state.patientId = obj.patient_id.trim().slice(0, 32);
          }
          if (typeof obj.session_id === "string" && obj.session_id.trim()) {
            state.sessionId = obj.session_id.trim().slice(0, 32);
          }
          const pidEl = document.getElementById("patientIdInput");
          if (pidEl) pidEl.value = state.patientId;
          const sidEl = document.getElementById("sessionIdInput");
          if (sidEl) sidEl.value = state.sessionId;

          const cleanedValues = [];
          ringBuffer.reset(pTypeCode);
          for (let i = 0; i < obj.p_values.length; i++) {
            const v = obj.p_values[i];
            if (typeof v === "number" && Number.isFinite(v) && v >= 0.0 && v <= 1.0) {
              cleanedValues.push(v);
              ringBuffer.push(v, false, true);
            } else {
              ringBuffer.push(NaN, false, false);
            }
          }
          if (cleanedValues.length === 0) {
            throw new Error("Session JSON contains no valid finite p_values in [0, 1].");
          }
          state.importedSeries = { domainKey, values: cleanedValues };
          state.label = state.patientId + " - " + state.sessionId + " (Imported)";
        } else if (obj && obj.schema === "zoe_swellmark_autonomy_card_v1") {
          const pTypeCode =
            obj.p_type !== undefined
              ? E.normalizePType(obj.p_type)
              : obj.active_domain !== undefined
              ? E.normalizePType(obj.active_domain)
              : E.normalizePType(state.activeDomain);
          const domainKey = E.PTYPE_NAMES[pTypeCode];
          const phaseCode =
            obj.rehab_phase !== undefined
              ? E.normalizePhase(obj.rehab_phase)
              : obj.phase !== undefined
              ? E.normalizePhase(obj.phase)
              : E.normalizePhase(state.phase);
          const phaseName = E.PHASE_NAMES[phaseCode];

          state.activeDomain = domainKey;
          state.phase = phaseName;
          state.mStar = P.PHASE_DEFAULT_MSTAR[phaseName] !== undefined ? P.PHASE_DEFAULT_MSTAR[phaseName] : 0.50;
          if (typeof obj.patient_id === "string" && obj.patient_id.trim()) {
            state.patientId = obj.patient_id.trim().slice(0, 32);
          }
          if (typeof obj.session_id === "string" && obj.session_id.trim()) {
            state.sessionId = obj.session_id.trim().slice(0, 32);
          }
          const pidEl = document.getElementById("patientIdInput");
          if (pidEl) pidEl.value = state.patientId;
          const sidEl = document.getElementById("sessionIdInput");
          if (sidEl) sidEl.value = state.sessionId;

          const domObj = obj.domains && obj.domains[domainKey];
          if (domObj && Array.isArray(domObj.ps) && domObj.ps.length > 0) {
            ringBuffer.reset(pTypeCode);
            const cleaned = [];
            for (let i = 0; i < domObj.ps.length; i++) {
              const v = domObj.ps[i];
              if (typeof v === "number" && Number.isFinite(v) && v >= 0.0 && v <= 1.0) {
                cleaned.push(v);
                ringBuffer.push(v, false, true);
              }
            }
            state.importedSeries = cleaned.length > 0 ? { domainKey, values: cleaned } : null;
          } else {
            state.importedSeries = null;
          }
          state.label = obj.label || state.patientId + " - " + state.sessionId + " (Card)";
        } else if (obj && (obj.signals || obj.outcome)) {
          const sig = obj.signals || {};
          const out = obj.outcome || {};
          const meta = obj.meta || {};
          if (typeof sig.movement_smoothness === "number") state.smoothness = sig.movement_smoothness;
          if (typeof sig.max_assist_torque === "number") state.torque = sig.max_assist_torque;
          if (typeof sig.user_force_share === "number") state.userShare = sig.user_force_share;
          if (typeof out.task_success === "boolean") state.taskSuccess = out.task_success;
          if (typeof out.endpoint_error_cm === "number") state.errorCm = out.endpoint_error_cm;
          if (typeof out.compensation_score === "number") state.compensation = out.compensation_score;
          if (typeof out.pain_rating === "number") state.pain = out.pain_rating;
          if (typeof out.comfort_rating === "number") state.comfort = out.comfort_rating;
          if (meta.phase && P.PHASE_DEFAULT_MSTAR[meta.phase] !== undefined) {
            state.phase = meta.phase;
            state.mStar = P.PHASE_DEFAULT_MSTAR[meta.phase];
          }
          state.importedSeries = null;
          state.label = obj.episode_id || "Imported Episode";
        } else if (obj && typeof obj.distance_m === "number" && typeof obj.duration_s === "number") {
          state.activeDomain = "wc_drive";
          state.wcDistanceM = obj.distance_m;
          state.wcDurationS = obj.duration_s;
          if (typeof obj.path_deviation_m === "number") state.wcPathDevM = obj.path_deviation_m;
          if (typeof obj.collisions === "number") state.wcCollisions = obj.collisions;
          if (typeof obj.comfort === "number") state.wcComfort = obj.comfort;
          state.importedSeries = null;
          state.label = obj.episode_id || "Imported Wheelchair";
        } else if (obj && obj.autonomy_card && Array.isArray(obj.autonomy_card.devices)) {
          const devs = obj.autonomy_card.devices;
          const kDev = devs.find((d) => String(d.device_id).indexOf("Knee") >= 0);
          const aDev = devs.find((d) => String(d.device_id).indexOf("Ankle") >= 0);
          if (kDev && typeof kDev.mean_p === "number") state.kneeStance = kDev.mean_p;
          if (aDev && typeof aDev.mean_p === "number") state.ankleClearance = aDev.mean_p;
          state.importedSeries = null;
          state.label =
            (obj.autonomy_card.patient_id || "SUBJ_0000") +
            " - " +
            (obj.autonomy_card.timepoint || "Imported");
        } else {
          throw new Error("Expected zoe_swellmark_gam1_session_v1, Autonomy Card, ArmEpisode, or WheelchairEpisode JSON.");
        }
        syncUiControlsFromState();
        renderAll();
        modal.classList.remove("is-open");
        showToast("Loaded JSON telemetry into studio");
      } catch (err) {
        const errEl = document.getElementById("modalError");
        errEl.textContent = err.message || "Invalid JSON.";
        errEl.classList.remove("is-hidden");
      }
    });

    // Copy Chart Note
    document.getElementById("btnCopyNote").addEventListener("click", () => {
      const m = computeFullModel();
      const note = [
        "Zoe Swellmark Autonomy Summary -- " + state.label + " [Phase: " + state.phase.toUpperCase() + "]",
        "Flags: advisory_only=True, clinical_action_authorized=False, cure_claim=False",
        "- KneeExo_V5:  mean=" + m.stats.knee_gait.mean_p.toFixed(2) + ", A_0.70=" + Math.round(m.stats.knee_gait.a70 * 100) + "%, K_phi=" + m.stats.knee_gait.k_phi.toFixed(2),
        "- AnkleExo_A1: mean=" + m.stats.ankle_gait.mean_p.toFixed(2) + ", A_0.70=" + Math.round(m.stats.ankle_gait.a70 * 100) + "%, K_phi=" + m.stats.ankle_gait.k_phi.toFixed(2),
        "- ArmRobot_R1: mean=" + m.stats.arm_reach.mean_p.toFixed(2) + ", A_0.70=" + Math.round(m.stats.arm_reach.a70 * 100) + "%, K_phi=" + m.stats.arm_reach.k_phi.toFixed(2),
        "- wc_drive:    mean=" + m.stats.wc_drive.mean_p.toFixed(2) + ", A_0.70=" + Math.round(m.stats.wc_drive.a70 * 100) + "%, K_phi=" + m.stats.wc_drive.k_phi.toFixed(2),
        "- Coupled_ADL: mean=" + m.stats.task_walk_carry_place.mean_p.toFixed(2) + ", A_0.70=" + Math.round(m.stats.task_walk_carry_place.a70 * 100) + "%, K_phi=" + m.stats.task_walk_carry_place.k_phi.toFixed(2)
      ].join("\n");
      copySafe(note);
      showToast("Copied advisory chart note");
    });

    // Export .P Text
    document.getElementById("btnExportP").addEventListener("click", () => {
      const m = computeFullModel();
      const text = E.formatPText({
        p_type: m.activePType,
        rehab_phase: m.phaseCode,
        patient_id: state.patientId,
        session_id: state.sessionId,
        p_values: m.activeStat.ps
      });
      const filename = state.patientId + "_" + state.activeDomain + "_" + state.phase + ".p";
      triggerDownload(new Blob([text], { type: "text/plain;charset=utf-8" }), filename);
      window.ZoeStudioLastExport = { format: "p", filename, p_type: m.activePType, rehab_phase: m.phaseCode, count: m.activeStat.ps.length };
      showToast("Exported " + filename);
    });

    // Export .PBIN (APBF v1 DataView)
    document.getElementById("btnExportPbin").addEventListener("click", () => {
      const m = computeFullModel();
      const bytes = E.encodePbin({
        p_type: m.activePType,
        rehab_phase: m.phaseCode,
        patient_id: state.patientId,
        session_id: state.sessionId,
        p_values: m.activeStat.ps
      });
      const filename = state.patientId + "_" + state.activeDomain + "_" + state.phase + ".pbin";
      triggerDownload(new Blob([bytes], { type: "application/octet-stream" }), filename);
      window.ZoeStudioLastExport = {
        format: "pbin",
        filename,
        p_type: m.activePType,
        rehab_phase: m.phaseCode,
        byteLength: bytes.byteLength,
        decoded: E.decodePbin(bytes)
      };
      showToast("Exported APBF v1 .PBIN (" + bytes.byteLength + " B)");
    });

    // Export Autonomy Card JSON
    document.getElementById("btnExportCard").addEventListener("click", () => {
      const m = computeFullModel();
      const payload = {
        schema: "zoe_swellmark_autonomy_card_v1",
        label: state.label,
        patient_id: state.patientId,
        session_id: state.sessionId,
        active_domain: state.activeDomain,
        p_type: m.activePType,
        phase: state.phase,
        rehab_phase: m.phaseCode,
        ...E.CONSTITUTIONAL_FLAGS,
        active_episode: m.activeEval,
        domains: m.stats,
        rules: m.rules,
        ring_buffer: ringBuffer.state()
      };
      triggerDownload(
        new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" }),
        "zoe_swellmark_autonomy_card.json"
      );
      showToast("Exported zoe_swellmark_autonomy_card.json");
    });

    window.addEventListener("resize", renderAll);
    window.addEventListener("load", renderAll);
  }

  window.ZoeStudioApi = {
    getState: () => Object.assign({}, state),
    getRingState: () => ringBuffer.state(),
    computeFullModel
  };

  renderMicroScripts();
  bindEvents();
  syncUiControlsFromState();
  renderAll();
})();
