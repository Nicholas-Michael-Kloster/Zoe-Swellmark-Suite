(function () {
  "use strict";

  const subjectSelect = document.getElementById("subject-select");
  const sessionSelect = document.getElementById("session-select");
  const demoSubjectInput = document.getElementById("demo-subject");
  const demoSessionInput = document.getElementById("demo-session");
  const btnRunDemo = document.getElementById("btn-run-demo");
  const btnRefresh = document.getElementById("btn-refresh");
  const statusPill = document.getElementById("connection-status");

  const kpiMeanP = document.getElementById("kpi-mean-p");
  const kpiCycles = document.getElementById("kpi-cycles");
  const kpiABand = document.getElementById("kpi-a-band");
  const kpiA085 = document.getElementById("kpi-a085");
  const kpiKUniform = document.getElementById("kpi-k-uniform");
  const kpiKKernels = document.getElementById("kpi-k-kernels");
  const kpiAlerts = document.getElementById("kpi-alerts");
  const kpiModality = document.getElementById("kpi-modality");

  const fdrCanvas = document.getElementById("fdr-canvas");
  const fdrMeta = document.getElementById("fdr-meta");
  const markerList = document.getElementById("marker-list");
  const trendTbody = document.getElementById("trend-tbody");
  const trendMeta = document.getElementById("trend-meta");
  const cyclesTbody = document.getElementById("cycles-tbody");
  const cyclesMeta = document.getElementById("cycles-meta");

  function setStatus(msg) {
    statusPill.textContent = msg;
  }

  function fmt(num, digits) {
    if (typeof num !== "number" || !Number.isFinite(num)) {
      return "--";
    }
    return num.toFixed(digits);
  }

  async function fetchJson(url, options) {
    const res = await fetch(url, options);
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || ("HTTP " + res.status));
    }
    return data;
  }

  function drawBlackbox(fdr) {
    const ctx = fdrCanvas.getContext("2d");
    const w = fdrCanvas.width;
    const h = fdrCanvas.height;
    ctx.clearRect(0, 0, w, h);

    ctx.fillStyle = "#1b2533";
    ctx.fillRect(0, 0, w, h);

    const samples = Array.isArray(fdr.samples) ? fdr.samples : [];
    const markers = Array.isArray(fdr.markers) ? fdr.markers : [];
    fdrMeta.textContent = samples.length + " samples | span " + fmt(fdr.span_s, 2) + " s | " + markers.length + " markers";

    // Draw threshold guides at tau=0.5 and tau=0.7
    const padL = 42;
    const padR = 16;
    const padT = 16;
    const padB = 26;
    const plotW = w - padL - padR;
    const plotH = h - padT - padB;

    const y05 = padT + plotH * (1 - 0.5);
    const y07 = padT + plotH * (1 - 0.7);
    ctx.strokeStyle = "#334155";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(padL, y05);
    ctx.lineTo(w - padR, y05);
    ctx.moveTo(padL, y07);
    ctx.lineTo(w - padR, y07);
    ctx.stroke();

    ctx.fillStyle = "#9fb0c7";
    ctx.font = "11px sans-serif";
    ctx.fillText("0.70", 8, y07 + 4);
    ctx.fillText("0.50", 8, y05 + 4);

    if (samples.length === 0) {
      ctx.fillText("No samples in FDR buffer", padL + 12, padT + 30);
      return;
    }

    const tMin = samples[0].t_s;
    const tSpan = Math.max(1e-6, samples[samples.length - 1].t_s - tMin);

    function xForT(t) {
      return padL + ((t - tMin) / tSpan) * plotW;
    }
    function yForV(v) {
      return padT + (1 - Math.max(0, Math.min(1, v))) * plotH;
    }

    // p(x) curve
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    samples.forEach(function (s, idx) {
      const x = xForT(s.t_s);
      const y = yForV(s.p_value);
      if (idx === 0) {
        ctx.moveTo(x, y);
      } else {
        ctx.lineTo(x, y);
      }
    });
    ctx.stroke();

    // Rolling A_0.7,w curve
    ctx.strokeStyle = "#34d399";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    samples.forEach(function (s, idx) {
      const x = xForT(s.t_s);
      const y = yForV(s.a_07_w);
      if (idx === 0) {
        ctx.moveTo(x, y);
      } else {
        ctx.lineTo(x, y);
      }
    });
    ctx.stroke();

    // Instability markers
    markerList.innerHTML = "";
    markers.forEach(function (m) {
      const x = xForT(m.t_s);
      const y = yForV(m.p_value);
      ctx.fillStyle = "#f87171";
      ctx.beginPath();
      ctx.arc(x, y, 5, 0, Math.PI * 2);
      ctx.fill();

      const badge = document.createElement("span");
      badge.className = "marker-badge";
      badge.textContent = "Cycle " + m.cycle_idx + " (" + fmt(m.t_s, 2) + "s): " + m.reason + " (p=" + fmt(m.p_value, 3) + ")";
      markerList.appendChild(badge);
    });
  }

  function renderSummary(summary) {
    const m = summary.metrics || {};
    kpiMeanP.textContent = fmt(m.mean_p, 4);
    kpiCycles.textContent = (summary.n_cycles || 0) + " cycles";
    kpiABand.textContent = fmt(m.a_05_session, 2) + " / " + fmt(m.a_07_session, 2);
    kpiA085.textContent = "A_0.85: " + fmt(m.a_085_session, 2);
    kpiKUniform.textContent = fmt(m.k_uniform, 4);
    kpiKKernels.textContent = "Early: " + fmt(m.k_early_070, 4) + " | Late: " + fmt(m.k_late_085, 4);
    kpiAlerts.textContent = String(m.instability_alerts !== undefined ? m.instability_alerts : 0);
    kpiModality.textContent = "Modality: " + (summary.modality || "KNEE_GAIT");

    const cycles = Array.isArray(summary.cycles) ? summary.cycles : [];
    cyclesMeta.textContent = cycles.length + " rows";
    cyclesTbody.innerHTML = "";
    cycles.forEach(function (c) {
      const tr = document.createElement("tr");
      const statusText = c.instability_alert ? ("ALERT: " + (c.alert_reason || "flagged")) : "OK";
      const statusClass = c.instability_alert ? "badge-alert" : "badge-ok";

      const cells = [
        String(c.cycle_idx),
        fmt(c.t_start_s, 2) + " - " + fmt(c.t_end_s, 2),
        fmt(c.p_value, 4),
        fmt(c.a_05_w, 3),
        fmt(c.a_07_w, 3),
        statusText
      ];
      cells.forEach(function (text, idx) {
        const td = document.createElement("td");
        td.textContent = text;
        if (idx === 5) {
          td.className = statusClass;
        }
        tr.appendChild(td);
      });
      cyclesTbody.appendChild(tr);
    });
  }

  function renderTrend(trendData) {
    const rows = Array.isArray(trendData.trend) ? trendData.trend : [];
    trendMeta.textContent = rows.length + " sessions";
    trendTbody.innerHTML = "";
    rows.forEach(function (r) {
      const tr = document.createElement("tr");
      const cells = [
        r.session,
        String(r.n_cycles),
        fmt(r.mean_p, 4),
        fmt(r.a_05_session, 2),
        fmt(r.a_07_session, 2),
        fmt(r.a_085_session, 2),
        fmt(r.k_uniform, 4),
        String(r.instability_alerts)
      ];
      cells.forEach(function (text) {
        const td = document.createElement("td");
        td.textContent = text;
        tr.appendChild(td);
      });
      trendTbody.appendChild(tr);
    });
  }

  async function loadSessionDetails(subject, session) {
    if (!subject || !session) {
      return;
    }
    const summary = await fetchJson(
      "/api/patient/" + encodeURIComponent(subject) + "/session/" + encodeURIComponent(session) + "/summary"
    );
    renderSummary(summary);
    try {
      const fdr = await fetchJson(
        "/api/blackbox/" + encodeURIComponent(subject) + "/" + encodeURIComponent(session)
      );
      drawBlackbox(fdr);
    } catch (_err) {
      drawBlackbox({ samples: [], markers: [], span_s: 0 });
    }
  }

  async function loadSubjectSessions(subject, preferredSession) {
    sessionSelect.innerHTML = "";
    if (!subject) {
      return;
    }
    const [sessData, trendData] = await Promise.all([
      fetchJson("/api/patient/" + encodeURIComponent(subject) + "/sessions"),
      fetchJson("/api/patient/" + encodeURIComponent(subject) + "/autonomy_trend")
    ]);
    renderTrend(trendData);

    const sessions = Array.isArray(sessData.sessions) ? sessData.sessions : [];
    sessions.forEach(function (s) {
      const opt = document.createElement("option");
      opt.value = s.session;
      opt.textContent = s.session + " (" + s.n_cycles + " cycles)";
      sessionSelect.appendChild(opt);
    });

    if (sessions.length > 0) {
      const chosen = preferredSession && sessions.some(function (x) { return x.session === preferredSession; })
        ? preferredSession
        : sessions[sessions.length - 1].session;
      sessionSelect.value = chosen;
      await loadSessionDetails(subject, chosen);
    }
  }

  async function loadPatients(preferredSubject, preferredSession) {
    const data = await fetchJson("/api/patients");
    const patients = Array.isArray(data.patients) ? data.patients : [];
    subjectSelect.innerHTML = "";

    patients.forEach(function (p) {
      const opt = document.createElement("option");
      opt.value = p.subject;
      opt.textContent = p.subject + " (" + p.n_sessions + " sessions)";
      subjectSelect.appendChild(opt);
    });

    if (patients.length > 0) {
      const chosen = preferredSubject && patients.some(function (p) { return p.subject === preferredSubject; })
        ? preferredSubject
        : patients[0].subject;
      subjectSelect.value = chosen;
      await loadSubjectSessions(chosen, preferredSession);
      setStatus("Connected (127.0.0.1 | advisory_only=True)");
    } else {
      setStatus("Ready - run Demo Session to populate cartridge");
    }
  }

  subjectSelect.addEventListener("change", function () {
    loadSubjectSessions(subjectSelect.value).catch(function (err) {
      setStatus("Error: " + err.message);
    });
  });

  sessionSelect.addEventListener("change", function () {
    loadSessionDetails(subjectSelect.value, sessionSelect.value).catch(function (err) {
      setStatus("Error: " + err.message);
    });
  });

  btnRefresh.addEventListener("click", function () {
    loadPatients(subjectSelect.value, sessionSelect.value).catch(function (err) {
      setStatus("Error: " + err.message);
    });
  });

  btnRunDemo.addEventListener("click", function () {
    const subj = (demoSubjectInput.value || "SUBJ001").trim();
    const sess = (demoSessionInput.value || "S_DEMO").trim();
    setStatus("Running demo session...");
    fetchJson("/api/demo/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ subject: subj, session: sess })
    })
      .then(function () {
        return loadPatients(subj, sess);
      })
      .catch(function (err) {
        setStatus("Error: " + err.message);
      });
  });

  loadPatients().catch(function (err) {
    setStatus("Error: " + err.message);
  });
})();
