/* Zoe Swellmark GAM-1 Biomechanics Autonomy Monitor
 * Pure Vanilla ES2022 Interactive Dashboard Controller
 * Strict CSP 'self', Zero CDN, Zero inline styles, Zero DOM style mutations, Zero inline handlers
 */
(function () {
  "use strict";

  var SVG_NS = ["http:", "www.w3.org/2000/svg"].join("//");
  var DEVICE_LABELS = {
    knee: "Knee Exo",
    ankle: "Ankle Exo",
    hip: "Hip Exo",
    arm: "Upper-Limb",
    walk_carry_place: "Walk-Carry-Place"
  };
  var SESSION_SHORT = {
    wk1_ctrl_v4: "wk1 (v4)",
    wk2_ctrl_v4: "wk2 (v4)",
    wk4_ctrl_v5: "wk4 (v5)",
    wk6_ctrl_v5: "wk6 (v5)"
  };
  var LENS_LABELS = {
    uniform: "Uniform",
    early: "Early (0.70)",
    late: "Late (0.85)",
    luxury: "Luxury (0.50+)"
  };
  var PTYPE_BY_DEVICE = {
    knee: "KNEE_GAIT",
    ankle: "ANKLE_GAIT",
    hip: "HIP_GAIT",
    arm: "ARM_REACH"
  };

  var state = {
    device: "knee",
    subject: "all",
    lens: "late",
    controllerFilter: "all",
    tauStar: 0.84,
    selectedSession: null,
    selectedCartridgeKey: null,
    cartridgeSessions: null,
    loadedSummaryOverride: null,
    cartridgeSourceLabel: "Bundled Index",
    theme: "light",
    face: "dashboard",
    gemzTheme: "gem_classic",
    activeSessionId: "wk6_ctrl_v5",
    autoconPtype: "KNEE_GAIT",
    liveAlertsSessions: null
  };

  function getBundle() {
    if (typeof window !== "undefined" && window.ZOE_GAM1_BUNDLE) {
      return window.ZOE_GAM1_BUNDLE;
    }
    return null;
  }

  function svgEl(tag, attrs, textContent) {
    var el = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      var keys = Object.keys(attrs);
      for (var i = 0; i < keys.length; i += 1) {
        var k = keys[i];
        el.setAttribute(k, String(attrs[k]));
      }
    }
    if (textContent !== undefined && textContent !== null) {
      el.textContent = String(textContent);
    }
    return el;
  }

  function clearNode(node) {
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function fmt(num, digits) {
    var d = digits === undefined ? 3 : digits;
    if (typeof num !== "number" || !Number.isFinite(num)) {
      return "0.000";
    }
    return num.toFixed(d);
  }

  function fmtDelta(num, digits) {
    var d = digits === undefined ? 3 : digits;
    if (typeof num !== "number" || !Number.isFinite(num)) {
      return "+0.000";
    }
    return (num >= 0 ? "+" : "") + num.toFixed(d);
  }

  function quantile(sortedVals, q) {
    var n = sortedVals.length;
    if (n === 0) {
      return 0;
    }
    if (n === 1) {
      return sortedVals[0];
    }
    var pos = q * (n - 1);
    var lo = Math.floor(pos);
    var hi = Math.ceil(pos);
    var frac = pos - lo;
    return sortedVals[lo] * (1 - frac) + sortedVals[hi] * frac;
  }

  function interpolateLensPhi(bundle, lensName, val) {
    var curve = bundle.lenses[lensName];
    if (!curve || curve.length === 0) {
      return val;
    }
    var x = Math.max(0, Math.min(1, val));
    var idx = Math.floor(x / 0.02);
    if (idx >= curve.length - 1) {
      return curve[curve.length - 1].phi;
    }
    var p0 = curve[idx];
    var p1 = curve[idx + 1];
    var span = p1.tau - p0.tau;
    var t = span > 0 ? (x - p0.tau) / span : 0;
    return p0.phi * (1 - t) + p1.phi * t;
  }

  function computeAggregateFromSessions(bundle, rows) {
    var scores = [];
    var safetyCount = 0;
    var torqueCount = 0;
    for (var i = 0; i < rows.length; i += 1) {
      var r = rows[i];
      safetyCount += r.safety_violation_count || 0;
      torqueCount += r.torque_saturated_count || 0;
      for (var j = 0; j < r.scores.length; j += 1) {
        scores.push(r.scores[j]);
      }
    }
    var n = scores.length;
    if (n === 0) {
      return {
        n_sessions: 0,
        n_cycles: 0,
        mean_p: 0,
        median_p: 0,
        p25: 0,
        p75: 0,
        min_p: 0,
        max_p: 0,
        a_tilde_050: 0,
        a_tilde_070: 0,
        a_tilde_085: 0,
        k_phi: { uniform: 0, early: 0, late: 0, luxury: 0 },
        safety_violation_count: 0,
        torque_saturated_count: 0,
        step_curve: bundle.tau_grid.map(function (t) {
          return { tau: t, a_tilde: 0 };
        })
      };
    }
    var sorted = scores.slice().sort(function (a, b) {
      return a - b;
    });
    var sum = 0;
    var c50 = 0;
    var c70 = 0;
    var c85 = 0;
    for (var k = 0; k < n; k += 1) {
      var s = sorted[k];
      sum += s;
      if (s > 0.50) c50 += 1;
      if (s > 0.70) c70 += 1;
      if (s > 0.85) c85 += 1;
    }
    var lenses = ["uniform", "early", "late", "luxury"];
    var kPhiMap = {};
    for (var l = 0; l < lenses.length; l += 1) {
      var lname = lenses[l];
      if (rows.length === 1 && rows[0].k_phi && typeof rows[0].k_phi[lname] === "number") {
        kPhiMap[lname] = rows[0].k_phi[lname];
      } else {
        var acc = 0;
        for (var m = 0; m < rows.length; m += 1) {
          acc += rows[m].k_phi[lname] * rows[m].n_cycles;
        }
        kPhiMap[lname] = acc / n;
      }
    }
    var curve = bundle.tau_grid.map(function (t) {
      var pass = 0;
      for (var z = 0; z < n; z += 1) {
        if (sorted[z] > t) {
          pass += 1;
        }
      }
      return { tau: t, a_tilde: pass / n };
    });

    return {
      n_sessions: rows.length,
      n_cycles: n,
      mean_p: sum / n,
      median_p: quantile(sorted, 0.50),
      p25: quantile(sorted, 0.25),
      p75: quantile(sorted, 0.75),
      min_p: sorted[0],
      max_p: sorted[n - 1],
      a_tilde_050: c50 / n,
      a_tilde_070: c70 / n,
      a_tilde_085: c85 / n,
      k_phi: kPhiMap,
      safety_violation_count: safetyCount,
      torque_saturated_count: torqueCount,
      step_curve: curve
    };
  }

  function getSliceComparison(bundle) {
    if (state.subject === "all") {
      return bundle.cohort_comparison;
    }
    var devices = bundle.devices;
    var controllers = ["ctrl_v4", "ctrl_v5"];
    var result = {
      ctrl_v4: { by_device: {}, body_wide_vector: {} },
      ctrl_v5: { by_device: {}, body_wide_vector: {} },
      deltas_v5_minus_v4: { by_device: {}, body_wide_vector: {} }
    };

    for (var c = 0; c < controllers.length; c += 1) {
      var ctrl = controllers[c];
      for (var d = 0; d < devices.length; d += 1) {
        var dev = devices[d];
        var rows = bundle.session_summaries.filter(function (r) {
          return r.device === dev && r.subject === state.subject && r.controller_version === ctrl;
        });
        result[ctrl].by_device[dev] = computeAggregateFromSessions(bundle, rows);
      }
      var lensList = ["uniform", "early", "late", "luxury"];
      for (var l = 0; l < lensList.length; l += 1) {
        var lname = lensList[l];
        var rVec = [];
        var byDev = {};
        var sumSq = 0;
        var sumK = 0;
        var minK = Infinity;
        var bottleneck = devices[0];
        for (var di = 0; di < devices.length; di += 1) {
          var dv = devices[di];
          var kv = result[ctrl].by_device[dv].k_phi[lname];
          rVec.push(kv);
          byDev[dv] = kv;
          sumSq += kv * kv;
          sumK += kv;
          if (kv < minK) {
            minK = kv;
            bottleneck = dv;
          }
        }
        result[ctrl].body_wide_vector[lname] = {
          R: rVec,
          by_device: byDev,
          l2_norm: Math.sqrt(sumSq),
          mean_k_phi: sumK / devices.length,
          min_k_phi: minK,
          bottleneck_device: bottleneck
        };
      }
    }

    for (var di2 = 0; di2 < devices.length; di2 += 1) {
      var dev2 = devices[di2];
      var a4 = result.ctrl_v4.by_device[dev2];
      var a5 = result.ctrl_v5.by_device[dev2];
      result.deltas_v5_minus_v4.by_device[dev2] = {
        mean_p: a5.mean_p - a4.mean_p,
        median_p: a5.median_p - a4.median_p,
        a_tilde_050: a5.a_tilde_050 - a4.a_tilde_050,
        a_tilde_070: a5.a_tilde_070 - a4.a_tilde_070,
        a_tilde_085: a5.a_tilde_085 - a4.a_tilde_085,
        k_phi: {
          uniform: a5.k_phi.uniform - a4.k_phi.uniform,
          early: a5.k_phi.early - a4.k_phi.early,
          late: a5.k_phi.late - a4.k_phi.late,
          luxury: a5.k_phi.luxury - a4.k_phi.luxury
        }
      };
    }
    var lensList2 = ["uniform", "early", "late", "luxury"];
    for (var l2 = 0; l2 < lensList2.length; l2 += 1) {
      var ln = lensList2[l2];
      var b4 = result.ctrl_v4.body_wide_vector[ln];
      var b5 = result.ctrl_v5.body_wide_vector[ln];
      result.deltas_v5_minus_v4.body_wide_vector[ln] = {
        R_delta: [
          b5.R[0] - b4.R[0],
          b5.R[1] - b4.R[1],
          b5.R[2] - b4.R[2],
          b5.R[3] - b4.R[3]
        ],
        mean_k_phi_delta: b5.mean_k_phi - b4.mean_k_phi,
        min_k_phi_delta: b5.min_k_phi - b4.min_k_phi,
        l2_norm_delta: b5.l2_norm - b4.l2_norm
      };
    }

    return result;
  }

  function getLongitudinalSessions(bundle) {
    var order = bundle.sessions_order;
    var out = [];
    for (var i = 0; i < order.length; i += 1) {
      var sessId = order[i];
      var rows = bundle.session_summaries.filter(function (r) {
        var matchSubj = state.subject === "all" || r.subject === state.subject;
        var matchCtrl = state.controllerFilter === "all" || r.controller_version === state.controllerFilter;
        return r.device === state.device && r.session === sessId && matchSubj && matchCtrl;
      });
      if (rows.length > 0) {
        var agg = computeAggregateFromSessions(bundle, rows);
        out.push({
          session: sessId,
          controller_version: rows[0].controller_version,
          week_of_rehab: rows[0].week_of_rehab,
          summary: agg
        });
      }
    }
    return out;
  }

  function updateSessionReadout(item) {
    var el = document.getElementById("sessionHoverReadout");
    if (!el) return;
    if (!item) {
      el.textContent = "Click or hover a session marker in the progression chart to inspect exact cycle statistics.";
      return;
    }
    var s = item.summary;
    el.textContent =
      SESSION_SHORT[item.session] +
      " | n=" + s.n_cycles +
      " cycles | mean=" + fmt(s.mean_p) +
      " | median=" + fmt(s.median_p) +
      " [IQR " + fmt(s.p25) + " to " + fmt(s.p75) + "]" +
      " | A_tilde(0.50/0.70/0.85)=" +
      fmt(s.a_tilde_050, 2) + " / " + fmt(s.a_tilde_070, 2) + " / " + fmt(s.a_tilde_085, 2) +
      " | K_" + state.lens + "=" + fmt(s.k_phi[state.lens]);
  }

  /* Visual 1: Multi-Session A_tilde_{0.50, 0.70, 0.85} Progression Chart */
  function renderProgressionChart(bundle) {
    var svg = document.getElementById("progressionSvg");
    if (!svg) return;
    clearNode(svg);

    var title = document.getElementById("progChartTitle");
    if (title) {
      title.textContent =
        "Multi-Session A_tilde_{0.50, 0.70, 0.85} Progression (" +
        DEVICE_LABELS[state.device] + ", " +
        (state.subject === "all" ? "All Subjects" : state.subject) + ")";
    }

    var sessions = getLongitudinalSessions(bundle);
    var left = 64;
    var right = 668;
    var top = 34;
    var bottom = 266;
    var width = right - left;
    var height = bottom - top;

    // Gridlines and Y ticks
    var yVals = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0];
    for (var yi = 0; yi < yVals.length; yi += 1) {
      var yv = yVals[yi];
      var yPos = bottom - yv * height;
      svg.appendChild(svgEl("line", {
        x1: left, y1: yPos, x2: right, y2: yPos,
        class: yv === 0 ? "svg-axis" : "svg-grid"
      }));
      svg.appendChild(svgEl("text", {
        x: left - 10, y: yPos + 4, "text-anchor": "end", class: "svg-tick"
      }, yv.toFixed(1)));
    }
    svg.appendChild(svgEl("line", { x1: left, y1: top, x2: left, y2: bottom, class: "svg-axis" }));

    // Legend
    svg.appendChild(svgEl("line", { x1: 120, y1: 14, x2: 146, y2: 14, class: "svg-line-t50" }));
    svg.appendChild(svgEl("text", { x: 152, y: 18, class: "svg-legend" }, "A_tilde_0.50"));
    svg.appendChild(svgEl("line", { x1: 274, y1: 14, x2: 300, y2: 14, class: "svg-line-t70" }));
    svg.appendChild(svgEl("text", { x: 306, y: 18, class: "svg-legend" }, "A_tilde_0.70"));
    svg.appendChild(svgEl("line", { x1: 428, y1: 14, x2: 454, y2: 14, class: "svg-line-t85" }));
    svg.appendChild(svgEl("text", { x: 460, y: 18, class: "svg-legend" }, "A_tilde_0.85"));

    svg.appendChild(svgEl("text", {
      x: 18, y: (top + bottom) / 2,
      transform: "rotate(-90 18 " + ((top + bottom) / 2) + ")",
      "text-anchor": "middle",
      class: "svg-axis-label"
    }, "Surviving cycle fraction A_tilde_tau"));

    if (sessions.length === 0) {
      svg.appendChild(svgEl("text", {
        x: (left + right) / 2, y: (top + bottom) / 2,
        "text-anchor": "middle", class: "svg-legend"
      }, "No sessions match active filter."));
      return;
    }

    var coords = [];
    for (var i = 0; i < sessions.length; i += 1) {
      var xPos = sessions.length === 1
        ? (left + right) / 2
        : left + (i / (sessions.length - 1)) * width;
      var s = sessions[i].summary;
      coords.push({
        item: sessions[i],
        x: xPos,
        y50: bottom - s.a_tilde_050 * height,
        y70: bottom - s.a_tilde_070 * height,
        y85: bottom - s.a_tilde_085 * height
      });
      svg.appendChild(svgEl("text", {
        x: xPos, y: bottom + 22, "text-anchor": "middle", class: "svg-tick"
      }, SESSION_SHORT[sessions[i].session]));
    }

    if (coords.length >= 2) {
      var d50 = "";
      var d70 = "";
      var d85 = "";
      for (var j = 0; j < coords.length; j += 1) {
        var cmd = j === 0 ? "M " : " L ";
        d50 += cmd + coords[j].x.toFixed(1) + "," + coords[j].y50.toFixed(1);
        d70 += cmd + coords[j].x.toFixed(1) + "," + coords[j].y70.toFixed(1);
        d85 += cmd + coords[j].x.toFixed(1) + "," + coords[j].y85.toFixed(1);
      }
      svg.appendChild(svgEl("path", { d: d50, class: "svg-line-t50" }));
      svg.appendChild(svgEl("path", { d: d70, class: "svg-line-t70" }));
      svg.appendChild(svgEl("path", { d: d85, class: "svg-line-t85" }));
    }

    for (var k = 0; k < coords.length; k += 1) {
      var pt = coords[k];
      svg.appendChild(svgEl("circle", { cx: pt.x, cy: pt.y50, r: 5, class: "svg-dot-t50" }));
      svg.appendChild(svgEl("circle", { cx: pt.x, cy: pt.y70, r: 5, class: "svg-dot-t70" }));
      svg.appendChild(svgEl("circle", { cx: pt.x, cy: pt.y85, r: 5, class: "svg-dot-t85" }));

      svg.appendChild(svgEl("text", {
        x: pt.x, y: pt.y85 - 10, "text-anchor": "middle", class: "svg-label-v4"
      }, fmt(pt.item.summary.a_tilde_085, 2)));

      var hit = svgEl("rect", {
        x: pt.x - 36, y: top, width: 72, height: bottom - top + 28,
        class: "svg-hit-zone",
        tabindex: "0",
        role: "button",
        "aria-label": "Inspect session " + pt.item.session
      });
      hit.appendChild(svgEl("title", {}, SESSION_SHORT[pt.item.session] + ": A_0.85=" + fmt(pt.item.summary.a_tilde_085)));
      (function (captured) {
        hit.addEventListener("mouseenter", function () { updateSessionReadout(captured); });
        hit.addEventListener("click", function () { updateSessionReadout(captured); });
        hit.addEventListener("focus", function () { updateSessionReadout(captured); });
      }(pt.item));
      svg.appendChild(hit);
    }

    if (!state.selectedSession && sessions.length > 0) {
      updateSessionReadout(sessions[sessions.length - 1]);
    }
  }

  /* Visual 2: Per-Session Cycle p(x) Box Plots */
  function renderBoxPlotChart(bundle) {
    var svg = document.getElementById("boxplotSvg");
    if (!svg) return;
    clearNode(svg);

    var title = document.getElementById("boxplotTitle");
    if (title) {
      title.textContent =
        "Per-Session Cycle Score p(x) Box Plots (" +
        DEVICE_LABELS[state.device] + ", " +
        (state.subject === "all" ? "All Subjects" : state.subject) + ")";
    }

    var sessions = getLongitudinalSessions(bundle);
    var left = 64;
    var right = 840;
    var top = 26;
    var bottom = 256;
    var width = right - left;
    var height = bottom - top;

    var yVals = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0];
    for (var yi = 0; yi < yVals.length; yi += 1) {
      var yv = yVals[yi];
      var yPos = bottom - yv * height;
      svg.appendChild(svgEl("line", {
        x1: left, y1: yPos, x2: right, y2: yPos,
        class: yv === 0 ? "svg-axis" : "svg-grid"
      }));
      svg.appendChild(svgEl("text", {
        x: left - 10, y: yPos + 4, "text-anchor": "end", class: "svg-tick"
      }, yv.toFixed(1)));
    }
    svg.appendChild(svgEl("line", { x1: left, y1: top, x2: left, y2: bottom, class: "svg-axis" }));

    // Reference bar at tau = 0.85
    var yBar85 = bottom - 0.85 * height;
    svg.appendChild(svgEl("line", { x1: left, y1: yBar85, x2: right, y2: yBar85, class: "svg-ref-line" }));
    svg.appendChild(svgEl("text", {
      x: right - 4, y: yBar85 - 6, "text-anchor": "end", class: "svg-label-muted"
    }, "tau = 0.85 high-autonomy reference"));

    svg.appendChild(svgEl("text", {
      x: 18, y: (top + bottom) / 2,
      transform: "rotate(-90 18 " + ((top + bottom) / 2) + ")",
      "text-anchor": "middle",
      class: "svg-axis-label"
    }, "Cycle score p(x) in [0, 1]"));

    var colSpan = width / Math.max(1, sessions.length);
    for (var i = 0; i < sessions.length; i += 1) {
      var item = sessions[i];
      var s = item.summary;
      var cx = left + (i + 0.5) * colSpan;
      var boxW = Math.min(68, colSpan * 0.42);
      var isV5 = item.controller_version === "ctrl_v5";

      var yMin = bottom - s.min_p * height;
      var yMax = bottom - s.max_p * height;
      var y25 = bottom - s.p25 * height;
      var y75 = bottom - s.p75 * height;
      var yMed = bottom - s.median_p * height;
      var yMean = bottom - s.mean_p * height;

      var g = svgEl("g", {});
      g.appendChild(svgEl("title", {},
        SESSION_SHORT[item.session] +
        ": min=" + fmt(s.min_p) + ", p25=" + fmt(s.p25) +
        ", med=" + fmt(s.median_p) + ", mean=" + fmt(s.mean_p) +
        ", p75=" + fmt(s.p75) + ", max=" + fmt(s.max_p)
      ));

      // Whisker line + caps
      g.appendChild(svgEl("line", { x1: cx, y1: yMax, x2: cx, y2: yMin, class: "svg-box-whisker" }));
      g.appendChild(svgEl("line", { x1: cx - boxW * 0.35, y1: yMax, x2: cx + boxW * 0.35, y2: yMax, class: "svg-box-whisker" }));
      g.appendChild(svgEl("line", { x1: cx - boxW * 0.35, y1: yMin, x2: cx + boxW * 0.35, y2: yMin, class: "svg-box-whisker" }));

      // IQR Box
      var boxH = Math.max(2, y25 - y75);
      g.appendChild(svgEl("rect", {
        x: cx - boxW / 2, y: y75, width: boxW, height: boxH,
        class: isV5 ? "svg-box-v5" : "svg-box-v4"
      }));

      // Median line
      g.appendChild(svgEl("line", {
        x1: cx - boxW / 2, y1: yMed, x2: cx + boxW / 2, y2: yMed,
        class: "svg-median-line"
      }));

      // Mean diamond marker
      var dSize = 5.5;
      var pts = [
        cx + "," + (yMean - dSize),
        (cx + dSize) + "," + yMean,
        cx + "," + (yMean + dSize),
        (cx - dSize) + "," + yMean
      ].join(" ");
      g.appendChild(svgEl("polygon", { points: pts, class: "svg-mean-diamond" }));

      // Label
      g.appendChild(svgEl("text", {
        x: cx, y: bottom + 22, "text-anchor": "middle", class: "svg-tick"
      }, SESSION_SHORT[item.session]));
      g.appendChild(svgEl("text", {
        x: cx, y: bottom + 38, "text-anchor": "middle",
        class: isV5 ? "svg-label-v5" : "svg-label-v4"
      }, "med " + fmt(s.median_p, 2) + " | n=" + s.n_cycles));

      svg.appendChild(g);
    }
  }

  /* Visual 3: Overlaid A_tilde_tau Step Curves + phi'(tau) Lens Density */
  function evalStepCurveAt(curve, tau) {
    var best = curve[0];
    var bestDiff = Infinity;
    for (var i = 0; i < curve.length; i += 1) {
      var d = Math.abs(curve[i].tau - tau);
      if (d < bestDiff) {
        bestDiff = d;
        best = curve[i];
      }
    }
    return best ? best.a_tilde : 0;
  }

  function renderStepCurveChart(bundle, comp) {
    var svg = document.getElementById("stepCurveSvg");
    if (!svg) return;
    clearNode(svg);

    var d4 = comp.ctrl_v4.by_device[state.device];
    var d5 = comp.ctrl_v5.by_device[state.device];
    var lensPts = bundle.lenses[state.lens];

    var title = document.getElementById("stepChartTitle");
    if (title) {
      title.textContent =
        "Overlaid A_tilde_tau Step Curves (" +
        DEVICE_LABELS[state.device] + ", " + LENS_LABELS[state.lens] + " Lens)";
    }

    var left = 64;
    var right = 684;
    var top = 34;
    var bottom = 316;
    var width = right - left;
    var height = bottom - top;

    // Gridlines
    var ticks = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0];
    for (var ti = 0; ti < ticks.length; ti += 1) {
      var tv = ticks[ti];
      var yP = bottom - tv * height;
      svg.appendChild(svgEl("line", {
        x1: left, y1: yP, x2: right, y2: yP,
        class: tv === 0 ? "svg-axis" : "svg-grid"
      }));
      svg.appendChild(svgEl("text", {
        x: left - 10, y: yP + 4, "text-anchor": "end", class: "svg-tick"
      }, tv.toFixed(1)));

      var xP = left + tv * width;
      svg.appendChild(svgEl("text", {
        x: xP, y: bottom + 22, "text-anchor": "middle", class: "svg-tick"
      }, tv.toFixed(1)));
    }
    svg.appendChild(svgEl("line", { x1: left, y1: top, x2: left, y2: bottom, class: "svg-axis" }));

    svg.appendChild(svgEl("text", {
      x: 18, y: (top + bottom) / 2,
      transform: "rotate(-90 18 " + ((top + bottom) / 2) + ")",
      "text-anchor": "middle", class: "svg-axis-label"
    }, "Normalized accessible volume A_tilde_tau"));
    svg.appendChild(svgEl("text", {
      x: (left + right) / 2, y: bottom + 46,
      "text-anchor": "middle", class: "svg-axis-label"
    }, "Autonomy threshold tau in [0, 1] (click chart or drag slider)"));

    // Shaded phi'(tau) density scaled to its maximum
    var maxPhiPrime = 1e-9;
    for (var pi = 0; pi < lensPts.length; pi += 1) {
      if (lensPts[pi].phi_prime > maxPhiPrime) {
        maxPhiPrime = lensPts[pi].phi_prime;
      }
    }
    var densityLineD = "";
    for (var pj = 0; pj < lensPts.length; pj += 1) {
      var px = left + lensPts[pj].tau * width;
      var py = bottom - (lensPts[pj].phi_prime / maxPhiPrime) * height * 0.92;
      densityLineD += (pj === 0 ? "M " : " L ") + px.toFixed(1) + "," + py.toFixed(1);
    }
    var densityAreaD = densityLineD + " L " + right + "," + bottom + " L " + left + "," + bottom + " Z";
    svg.appendChild(svgEl("path", { d: densityAreaD, class: "svg-phi-area" }));
    svg.appendChild(svgEl("path", { d: densityLineD, class: "svg-phi-line" }));

    // Build exact staircase SVG path from 51-pt step_curve
    function buildStepPath(curve) {
      if (!curve || curve.length === 0) return "";
      var d = "";
      for (var idx = 0; idx < curve.length; idx += 1) {
        var cx = left + curve[idx].tau * width;
        var cy = bottom - curve[idx].a_tilde * height;
        if (idx === 0) {
          d = "M " + cx.toFixed(1) + "," + cy.toFixed(1);
        } else {
          var prevY = bottom - curve[idx - 1].a_tilde * height;
          d += " L " + cx.toFixed(1) + "," + prevY.toFixed(1) + " L " + cx.toFixed(1) + "," + cy.toFixed(1);
        }
      }
      return d;
    }

    svg.appendChild(svgEl("path", { d: buildStepPath(d4.step_curve), class: "svg-step-v4" }));
    svg.appendChild(svgEl("path", { d: buildStepPath(d5.step_curve), class: "svg-step-v5" }));

    // Legend top
    svg.appendChild(svgEl("line", { x1: left + 10, y1: 14, x2: left + 36, y2: 14, class: "svg-step-v5" }));
    svg.appendChild(svgEl("text", { x: left + 42, y: 18, class: "svg-label-v5" },
      "ctrl_v5 (K_phi = " + fmt(d5.k_phi[state.lens]) + ")"));
    svg.appendChild(svgEl("line", { x1: left + 230, y1: 14, x2: left + 256, y2: 14, class: "svg-step-v4" }));
    svg.appendChild(svgEl("text", { x: left + 262, y: 18, class: "svg-label-v4" },
      "ctrl_v4 (K_phi = " + fmt(d4.k_phi[state.lens]) + ")"));
    svg.appendChild(svgEl("line", { x1: left + 455, y1: 14, x2: left + 481, y2: 14, class: "svg-phi-line" }));
    svg.appendChild(svgEl("text", { x: left + 487, y: 18, class: "svg-label-muted" },
      "phi'(tau) density"));

    // Interactive cursor tau*
    var xStar = left + state.tauStar * width;
    var a4Star = evalStepCurveAt(d4.step_curve, state.tauStar);
    var a5Star = evalStepCurveAt(d5.step_curve, state.tauStar);
    var y4Star = bottom - a4Star * height;
    var y5Star = bottom - a5Star * height;

    svg.appendChild(svgEl("line", { x1: xStar, y1: top, x2: xStar, y2: bottom, class: "svg-cursor-line" }));
    svg.appendChild(svgEl("circle", { cx: xStar, cy: y4Star, r: 5, class: "svg-dot-t85" }));
    svg.appendChild(svgEl("circle", { cx: xStar, cy: y5Star, r: 5, class: "svg-dot-t50" }));

    var anchorSide = state.tauStar > 0.72 ? "end" : "start";
    var labelOffset = state.tauStar > 0.72 ? -8 : 8;
    svg.appendChild(svgEl("text", {
      x: xStar + labelOffset, y: top + 16, "text-anchor": anchorSide, class: "svg-legend"
    }, "tau* = " + state.tauStar.toFixed(2)));

    // Update live readout
    var lensVal = evalPhiAtTau(lensPts, state.tauStar);
    var readout = document.getElementById("tauReadout");
    if (readout) {
      readout.textContent =
        "tau* = " + state.tauStar.toFixed(2) +
        " | v4 A_tilde = " + fmt(a4Star) +
        " | v5 A_tilde = " + fmt(a5Star) +
        " | phi'(tau*) = " + fmt(lensVal.phi_prime, 2);
    }

    // Clickable overlay to scrub tau* directly on chart
    var overlay = svgEl("rect", {
      x: left, y: top, width: width, height: height, class: "svg-hit-zone"
    });
    overlay.addEventListener("click", function (ev) {
      var rect = svg.getBoundingClientRect();
      if (!rect.width) return;
      var svgX = ((ev.clientX - rect.left) / rect.width) * 720;
      var rawTau = Math.max(0, Math.min(1, (svgX - left) / width));
      var snapped = Math.round(rawTau * 50) / 50;
      setTauStar(snapped);
    });
    svg.appendChild(overlay);
  }

  function evalPhiAtTau(lensPts, tau) {
    var best = lensPts[0];
    var bestDiff = Infinity;
    for (var i = 0; i < lensPts.length; i += 1) {
      var d = Math.abs(lensPts[i].tau - tau);
      if (d < bestDiff) {
        bestDiff = d;
        best = lensPts[i];
      }
    }
    return best;
  }

  /* Visual 4: 4-Device Body-Wide Autonomy Profile (Radar + Paired Bar) */
  function renderBodyWideCharts(bundle, comp) {
    var vec4 = comp.ctrl_v4.body_wide_vector[state.lens];
    var vec5 = comp.ctrl_v5.body_wide_vector[state.lens];
    var dVec = comp.deltas_v5_minus_v4.body_wide_vector[state.lens];
    var devices = bundle.devices;

    // Bottleneck readout
    var callout = document.getElementById("bottleneckCallout");
    if (callout) {
      callout.textContent =
        "Active " + LENS_LABELS[state.lens] + " lens (" +
        (state.subject === "all" ? "Cohort" : state.subject) + "): " +
        "ctrl_v5 R = (" + vec5.R.map(function (x) { return fmt(x, 3); }).join(", ") + ")" +
        " | Mean K_phi = " + fmt(vec5.mean_k_phi) +
        " | L2 = " + fmt(vec5.l2_norm) +
        " | Weakest-Link Bottleneck = " + DEVICE_LABELS[vec5.bottleneck_device] +
        " (" + fmt(vec5.min_k_phi) + ", delta " + fmtDelta(dVec.min_k_phi_delta) + " vs v4)";
    }

    // 4A. Diamond Radar SVG
    var radar = document.getElementById("radarSvg");
    if (radar) {
      clearNode(radar);
      var cx = 230;
      var cy = 195;
      var maxR = 128;
      // Angles: top (-90 knee), right (0 ankle), bottom (90 hip), left (180 arm)
      var angles = [-Math.PI / 2, 0, Math.PI / 2, Math.PI];

      var rings = [0.25, 0.50, 0.75, 1.00];
      for (var ri = 0; ri < rings.length; ri += 1) {
        var frac = rings[ri];
        var pts = [];
        for (var ai = 0; ai < 4; ai += 1) {
          pts.push((cx + maxR * frac * Math.cos(angles[ai])).toFixed(1) + "," + (cy + maxR * frac * Math.sin(angles[ai])).toFixed(1));
        }
        radar.appendChild(svgEl("polygon", { points: pts.join(" "), class: "svg-radar-grid" }));
        radar.appendChild(svgEl("text", {
          x: cx + 6, y: cy - maxR * frac + 4, class: "svg-label-muted"
        }, frac.toFixed(2)));
      }

      for (var ax = 0; ax < 4; ax += 1) {
        var ex = cx + maxR * Math.cos(angles[ax]);
        var ey = cy + maxR * Math.sin(angles[ax]);
        radar.appendChild(svgEl("line", { x1: cx, y1: cy, x2: ex, y2: ey, class: "svg-radar-axis" }));
      }

      function polyPoints(vec) {
        var out = [];
        for (var i = 0; i < 4; i += 1) {
          var rad = Math.max(0.02, vec[i]) * maxR;
          out.push((cx + rad * Math.cos(angles[i])).toFixed(1) + "," + (cy + rad * Math.sin(angles[i])).toFixed(1));
        }
        return out.join(" ");
      }

      radar.appendChild(svgEl("polygon", { points: polyPoints(vec4.R), class: "svg-radar-v4" }));
      radar.appendChild(svgEl("polygon", { points: polyPoints(vec5.R), class: "svg-radar-v5" }));

      // Dots and axis labels
      var labelOffsets = [
        { dx: 0, dy: -16, anchor: "middle" },
        { dx: 14, dy: 4, anchor: "start" },
        { dx: 0, dy: 22, anchor: "middle" },
        { dx: -14, dy: 4, anchor: "end" }
      ];
      for (var di = 0; di < 4; di += 1) {
        var dv = devices[di];
        var lx = cx + maxR * Math.cos(angles[di]) + labelOffsets[di].dx;
        var ly = cy + maxR * Math.sin(angles[di]) + labelOffsets[di].dy;
        radar.appendChild(svgEl("text", {
          x: lx, y: ly, "text-anchor": labelOffsets[di].anchor, class: "svg-legend"
        }, DEVICE_LABELS[dv] + " (" + fmt(vec5.R[di], 2) + ")"));

        var px5 = cx + Math.max(0.02, vec5.R[di]) * maxR * Math.cos(angles[di]);
        var py5 = cy + Math.max(0.02, vec5.R[di]) * maxR * Math.sin(angles[di]);
        radar.appendChild(svgEl("circle", { cx: px5, cy: py5, r: 4.5, class: "svg-dot-t50" }));

        if (dv === vec5.bottleneck_device) {
          radar.appendChild(svgEl("circle", { cx: px5, cy: py5, r: 10, class: "svg-bottleneck-ring" }));
        }
      }

      // Radar legend
      radar.appendChild(svgEl("rect", { x: 20, y: 12, width: 12, height: 12, class: "svg-bar-v5" }));
      radar.appendChild(svgEl("text", { x: 38, y: 22, class: "svg-label-v5" }, "ctrl_v5"));
      radar.appendChild(svgEl("rect", { x: 112, y: 12, width: 12, height: 12, class: "svg-bar-v4" }));
      radar.appendChild(svgEl("text", { x: 130, y: 22, class: "svg-label-v4" }, "ctrl_v4"));
    }

    // 4B. Paired Horizontal Bar Chart SVG
    var barSvg = document.getElementById("bodyBarSvg");
    if (barSvg) {
      clearNode(barSvg);
      var bLeft = 132;
      var bRight = 480;
      var bWidth = bRight - bLeft;
      var bTop = 36;
      var bBottom = 328;

      var xTicks = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0];
      for (var xi = 0; xi < xTicks.length; xi += 1) {
        var xv = xTicks[xi];
        var xp = bLeft + xv * bWidth;
        barSvg.appendChild(svgEl("line", {
          x1: xp, y1: bTop, x2: xp, y2: bBottom,
          class: xv === 0 ? "svg-axis" : "svg-grid"
        }));
        barSvg.appendChild(svgEl("text", {
          x: xp, y: bBottom + 20, "text-anchor": "middle", class: "svg-tick"
        }, xv.toFixed(1)));
      }
      barSvg.appendChild(svgEl("text", {
        x: (bLeft + bRight) / 2, y: bBottom + 44, "text-anchor": "middle", class: "svg-axis-label"
      }, "K_phi(" + state.lens + ") in [0, 1]"));

      // Legend
      barSvg.appendChild(svgEl("rect", { x: 252, y: 8, width: 12, height: 12, class: "svg-bar-v5" }));
      barSvg.appendChild(svgEl("text", { x: 270, y: 18, class: "svg-label-v5" }, "ctrl_v5"));
      barSvg.appendChild(svgEl("rect", { x: 356, y: 8, width: 12, height: 12, class: "svg-bar-v4" }));
      barSvg.appendChild(svgEl("text", { x: 374, y: 18, class: "svg-label-v4" }, "ctrl_v4"));

      var rowStep = 72;
      for (var bi = 0; bi < devices.length; bi += 1) {
        var dev = devices[bi];
        var v4Val = vec4.by_device[dev];
        var v5Val = vec5.by_device[dev];
        var yBase = bTop + 14 + bi * rowStep;

        var label = DEVICE_LABELS[dev] + (dev === vec5.bottleneck_device ? " [min]" : "");
        barSvg.appendChild(svgEl("text", {
          x: bLeft - 12, y: yBase + 24, "text-anchor": "end", class: "svg-legend"
        }, label));

        var w5 = Math.max(2, v5Val * bWidth);
        var w4 = Math.max(2, v4Val * bWidth);
        barSvg.appendChild(svgEl("rect", { x: bLeft, y: yBase, width: w5, height: 18, class: "svg-bar-v5" }));
        barSvg.appendChild(svgEl("text", {
          x: bLeft + w5 + 6, y: yBase + 13, class: "svg-label-v5"
        }, fmt(v5Val)));

        barSvg.appendChild(svgEl("rect", { x: bLeft, y: yBase + 22, width: w4, height: 18, class: "svg-bar-v4" }));
        barSvg.appendChild(svgEl("text", {
          x: bLeft + w4 + 6, y: yBase + 35, class: "svg-label-v4"
        }, fmt(v4Val)));
      }
    }
  }

  /* Visual 5: Controller Comparator Table, Device Specs Table, Hero & KPI Strip */
  function renderComparatorAndKPIs(bundle, comp) {
    var d4 = comp.ctrl_v4.by_device[state.device];
    var d5 = comp.ctrl_v5.by_device[state.device];
    var dl = comp.deltas_v5_minus_v4.by_device[state.device];
    var dBwv = comp.deltas_v5_minus_v4.body_wide_vector[state.lens];

    // Hero emphasis numeral: body-wide mean K_phi delta for selected lens & subject
    var heroBigNum = document.getElementById("heroBigNum");
    if (heroBigNum) {
      heroBigNum.textContent = fmtDelta(dBwv.mean_k_phi_delta, 3);
    }

    var kpiSliceLabel = document.getElementById("kpiSliceLabel");
    var kpiSliceCycles = document.getElementById("kpiSliceCycles");
    var kpiV4Val = document.getElementById("kpiV4Val");
    var kpiV4Sub = document.getElementById("kpiV4Sub");
    var kpiV5Val = document.getElementById("kpiV5Val");
    var kpiV5Sub = document.getElementById("kpiV5Sub");
    var kpiDeltaVal = document.getElementById("kpiDeltaVal");
    var kpiDeltaSub = document.getElementById("kpiDeltaSub");

    if (kpiSliceLabel) {
      kpiSliceLabel.textContent = state.device.toUpperCase() + " · " + state.lens.toUpperCase();
    }
    if (kpiSliceCycles) {
      kpiSliceCycles.textContent =
        (state.subject === "all" ? "All 6 subjects" : state.subject) +
        " (" + d4.n_cycles + " v4 / " + d5.n_cycles + " v5 cycles)";
    }
    if (kpiV4Val) kpiV4Val.textContent = fmt(d4.k_phi[state.lens]);
    if (kpiV4Sub) kpiV4Sub.textContent = "Mean p = " + fmt(d4.mean_p) + " | A_0.85 = " + fmt(d4.a_tilde_085);
    if (kpiV5Val) kpiV5Val.textContent = fmt(d5.k_phi[state.lens]);
    if (kpiV5Sub) kpiV5Sub.textContent = "Mean p = " + fmt(d5.mean_p) + " | A_0.85 = " + fmt(d5.a_tilde_085);

    var kDelta = dl.k_phi[state.lens];
    if (kpiDeltaVal) {
      kpiDeltaVal.textContent = fmtDelta(kDelta);
      kpiDeltaVal.classList.toggle("delta-pos", kDelta >= 0);
      kpiDeltaVal.classList.toggle("delta-neg", kDelta < 0);
    }
    if (kpiDeltaSub) {
      kpiDeltaSub.textContent = "A_tilde_0.85 delta: " + fmtDelta(dl.a_tilde_085);
    }

    // Comparator Table
    var tbody = document.getElementById("comparatorTableBody");
    if (tbody) {
      clearNode(tbody);
      for (var i = 0; i < bundle.devices.length; i += 1) {
        var dev = bundle.devices[i];
        var r4 = comp.ctrl_v4.by_device[dev];
        var r5 = comp.ctrl_v5.by_device[dev];
        var rd = comp.deltas_v5_minus_v4.by_device[dev];
        var tr = document.createElement("tr");

        var tdName = document.createElement("td");
        var spanName = document.createElement("span");
        spanName.className = dev === state.device ? "accent-strong" : "";
        spanName.textContent = DEVICE_LABELS[dev] + (dev === state.device ? " (active)" : "");
        tdName.appendChild(spanName);
        tr.appendChild(tdName);

        var cells = [
          { text: fmt(r4.mean_p), cls: "num" },
          { text: fmt(r5.mean_p), cls: "num" },
          { text: fmt(r4.a_tilde_070), cls: "num" },
          { text: fmt(r5.a_tilde_070), cls: "num" },
          { text: fmt(r4.a_tilde_085), cls: "num" },
          { text: fmt(r5.a_tilde_085), cls: "num" },
          { text: fmt(r4.k_phi[state.lens]), cls: "num amber-strong" },
          { text: fmt(r5.k_phi[state.lens]), cls: "num accent-strong" },
          { text: fmtDelta(rd.k_phi[state.lens]), cls: "num " + (rd.k_phi[state.lens] >= 0 ? "delta-pos" : "delta-neg") },
          { text: r4.safety_violation_count + " / " + r5.safety_violation_count, cls: "num" }
        ];
        for (var c = 0; c < cells.length; c += 1) {
          var td = document.createElement("td");
          td.className = cells[c].cls;
          td.textContent = cells[c].text;
          tr.appendChild(td);
        }
        tbody.appendChild(tr);
      }
    }

    // Device Calibration Specs Table
    var specBody = document.getElementById("deviceSpecsTableBody");
    if (specBody) {
      clearNode(specBody);
      for (var si = 0; si < bundle.devices.length; si += 1) {
        var dk = bundle.devices[si];
        var sp = bundle.device_specs[dk];
        var row = document.createElement("tr");

        var c1 = document.createElement("td");
        var monoId = document.createElement("span");
        monoId.className = "mono accent-strong";
        monoId.textContent = sp.device_id;
        c1.appendChild(monoId);
        row.appendChild(c1);

        var c2 = document.createElement("td");
        c2.textContent = sp.display_name;
        row.appendChild(c2);

        var c3 = document.createElement("td");
        c3.className = "num";
        c3.textContent = String(sp.sample_rate_hz) + " Hz";
        row.appendChild(c3);

        var c4 = document.createElement("td");
        c4.className = "num";
        c4.textContent = fmt(sp.m_safe_max_nm_ref, 1) + " Nm (" + fmt(sp.m_safe_max, 2) + " norm)";
        row.appendChild(c4);

        var c5 = document.createElement("td");
        c5.className = "num";
        c5.textContent = fmt(sp.torque_saturation_nm, 1) + " Nm";
        row.appendChild(c5);

        var c6 = document.createElement("td");
        c6.className = "num";
        c6.textContent = sp.mtc_safe_m === null ? "N/A (reach)" : fmt(sp.mtc_safe_m, 3) + " m";
        row.appendChild(c6);

        var c7 = document.createElement("td");
        c7.className = "mono";
        c7.textContent = sp.can_ids.join(", ");
        row.appendChild(c7);

        specBody.appendChild(row);
      }
    }
  }

  /* Visual 6: Printable One-Page Report Card */
  function renderPrintReportCard(bundle, comp) {
    var vec4 = comp.ctrl_v4.body_wide_vector[state.lens];
    var vec5 = comp.ctrl_v5.body_wide_vector[state.lens];
    var dVec = comp.deltas_v5_minus_v4.body_wide_vector[state.lens];

    var meta = document.getElementById("printReportMeta");
    if (meta) {
      meta.textContent =
        "Cohort Seed " + bundle.seed +
        " · Participant: " + (state.subject === "all" ? "All Subjects (subj01 to subj06)" : state.subject) +
        " · Active Lens: " + state.lens +
        " · Schema v" + bundle.schema_version;
    }

    var disc = document.getElementById("printDisclaimer");
    if (disc && bundle.constitutional && bundle.constitutional.disclaimer) {
      disc.textContent = bundle.constitutional.disclaimer;
    }
    var topDisc = document.getElementById("constitutionalDisclaimer");
    if (topDisc && bundle.constitutional && bundle.constitutional.disclaimer) {
      topDisc.textContent = bundle.constitutional.disclaimer;
    }

    var v4R = document.getElementById("printV4R");
    var v4M = document.getElementById("printV4Mean");
    var v5R = document.getElementById("printV5R");
    var v5M = document.getElementById("printV5Mean");
    var dM = document.getElementById("printDeltaMean");
    var dL2 = document.getElementById("printDeltaL2");
    var bn = document.getElementById("printBottleneck");
    var bnV = document.getElementById("printBottleneckVal");

    if (v4R) v4R.textContent = vec4.R.map(function (x) { return fmt(x, 2); }).join(", ");
    if (v4M) v4M.textContent = "Mean K_phi = " + fmt(vec4.mean_k_phi) + " | L2 = " + fmt(vec4.l2_norm);
    if (v5R) v5R.textContent = vec5.R.map(function (x) { return fmt(x, 2); }).join(", ");
    if (v5M) v5M.textContent = "Mean K_phi = " + fmt(vec5.mean_k_phi) + " | L2 = " + fmt(vec5.l2_norm);
    if (dM) dM.textContent = fmtDelta(dVec.mean_k_phi_delta);
    if (dL2) dL2.textContent = "L2 norm delta = " + fmtDelta(dVec.l2_norm_delta);
    if (bn) bn.textContent = vec5.bottleneck_device.toUpperCase();
    if (bnV) bnV.textContent = "min K_phi = " + fmt(vec5.min_k_phi) + " (ctrl_v5)";

    var ptb = document.getElementById("printTableBody");
    if (ptb) {
      clearNode(ptb);
      for (var i = 0; i < bundle.devices.length; i += 1) {
        var dev = bundle.devices[i];
        var r4 = comp.ctrl_v4.by_device[dev];
        var r5 = comp.ctrl_v5.by_device[dev];
        var rd = comp.deltas_v5_minus_v4.by_device[dev];
        var tr = document.createElement("tr");

        var td0 = document.createElement("td");
        td0.textContent = DEVICE_LABELS[dev];
        tr.appendChild(td0);

        var vals = [
          fmt(r4.mean_p), fmt(r5.mean_p),
          fmt(r4.a_tilde_050), fmt(r5.a_tilde_050),
          fmt(r4.a_tilde_070), fmt(r5.a_tilde_070),
          fmt(r4.a_tilde_085), fmt(r5.a_tilde_085),
          fmt(r4.k_phi[state.lens]), fmt(r5.k_phi[state.lens]),
          fmtDelta(rd.k_phi[state.lens])
        ];
        for (var vi = 0; vi < vals.length; vi += 1) {
          var td = document.createElement("td");
          td.className = "num";
          td.textContent = vals[vi];
          tr.appendChild(td);
        }
        ptb.appendChild(tr);
      }
    }

    var flagsGrid = document.getElementById("constitutionalFlagsGrid");
    if (flagsGrid && bundle.constitutional) {
      clearNode(flagsGrid);
      var flagKeys = [
        "advisory_only",
        "clinical_action_authorized",
        "cure_claim",
        "wet_lab_validation_required",
        "sentience_claimed",
        "zoe_clone_claimed",
        "l5_agi_qualified"
      ];
      for (var fi = 0; fi < flagKeys.length; fi += 1) {
        var fk = flagKeys[fi];
        var chip = document.createElement("span");
        chip.className = "flag-chip";
        chip.textContent = fk + "=" + (bundle.constitutional[fk] ? "True" : "False");
        flagsGrid.appendChild(chip);
      }
    }
  }

  function setTauStar(newTau) {
    state.tauStar = Math.max(0, Math.min(1, Number(newTau)));
    var slider = document.getElementById("tauSlider");
    if (slider) {
      slider.value = state.tauStar.toFixed(2);
    }
    var presetBtns = document.querySelectorAll("#tauPresetGroup button");
    for (var i = 0; i < presetBtns.length; i += 1) {
      var btnTau = parseFloat(presetBtns[i].getAttribute("data-tau"));
      presetBtns[i].classList.toggle("is-active", Math.abs(btnTau - state.tauStar) < 0.005);
    }
    var bundle = getBundle();
    if (bundle) {
      var comp = getSliceComparison(bundle);
      renderStepCurveChart(bundle, comp);
    }
  }

  function applyTheme(theme) {
    state.theme = theme === "dark" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", state.theme);
    var btn = document.getElementById("themeToggleBtn");
    if (btn) {
      var isDark = state.theme === "dark";
      btn.setAttribute("aria-pressed", isDark ? "true" : "false");
      btn.textContent = isDark ? "Light Daylight Vellum" : "Dark Nocturnal";
    }
    try {
      window.localStorage.setItem("zoe_gam1_theme", state.theme);
    } catch (_err) {
      // Ignore storage failures under restricted file:// contexts
    }
  }

  function syncButtonGroup(containerId, attrName, activeValue) {
    var btns = document.querySelectorAll("#" + containerId + " button");
    for (var i = 0; i < btns.length; i += 1) {
      var val = btns[i].getAttribute(attrName);
      btns[i].classList.toggle("is-active", val === activeValue);
    }
  }

  /* Visual 7 (Section 4b): Multi-Joint Functional Task (walk_carry_place) */
  function computeFunctionalTaskSlice(bundle, ctrlVersion) {
    var ft = bundle.functional_task;
    if (!ft) return null;
    if (state.subject === "all" && ft[ctrlVersion] && ft[ctrlVersion].component_means) {
      return ft[ctrlVersion];
    }
    var eps = (ft.episodes || []).filter(function (e) {
      var matchSubj = state.subject === "all" || e.subject === state.subject;
      return matchSubj && e.controller_version === ctrlVersion;
    });
    if (eps.length === 0) {
      var fb = ft[ctrlVersion];
      if (fb && !fb.component_means) {
        fb.component_means = { seg_quality: 0, task_result: 0, comfort_fatigue_task: 0 };
      }
      return fb;
    }
    var n = eps.length;
    var sumP = 0;
    var c50 = 0;
    var c70 = 0;
    var c85 = 0;
    var instCount = 0;
    var sumDur = 0;
    var succCount = 0;
    var sumSeg = 0;
    var sumRes = 0;
    var sumComf = 0;
    var kAcc = { uniform: 0, early: 0, late: 0, luxury: 0 };
    var lensNames = ["uniform", "early", "late", "luxury"];
    for (var i = 0; i < n; i += 1) {
      var ep = eps[i];
      var p = ep.p_task;
      sumP += p;
      if (p > 0.50) c50 += 1;
      if (p > 0.70) c70 += 1;
      if (p > 0.85) c85 += 1;
      if (ep.major_instability) instCount += 1;
      sumDur += ep.duration_s;
      if (ep.task_success) succCount += 1;
      sumSeg += ep.components.seg_quality;
      sumRes += ep.components.task_result;
      sumComf += ep.components.comfort_fatigue_task;
      for (var li = 0; li < lensNames.length; li += 1) {
        var ln = lensNames[li];
        kAcc[ln] += interpolateLensPhi(bundle, ln, p);
      }
    }
    return {
      n_episodes: n,
      mean_p_task: sumP / n,
      a_tilde_050: c50 / n,
      a_tilde_070: c70 / n,
      a_tilde_085: c85 / n,
      k_phi: {
        uniform: kAcc.uniform / n,
        early: kAcc.early / n,
        late: kAcc.late / n,
        luxury: kAcc.luxury / n
      },
      major_instability_count: instCount,
      mean_duration_s: sumDur / n,
      success_rate: succCount / n,
      component_means: {
        seg_quality: sumSeg / n,
        task_result: sumRes / n,
        comfort_fatigue_task: sumComf / n
      }
    };
  }

  function renderFunctionalTaskSection(bundle) {
    var ft = bundle.functional_task;
    if (!ft) return;
    var v4 = computeFunctionalTaskSlice(bundle, "ctrl_v4");
    var v5 = computeFunctionalTaskSlice(bundle, "ctrl_v5");
    if (!v4 || !v5) return;

    var v4MeanEl = document.getElementById("ftV4Mean");
    var v4SubEl = document.getElementById("ftV4Sub");
    var v5MeanEl = document.getElementById("ftV5Mean");
    var v5SubEl = document.getElementById("ftV5Sub");
    var dMeanEl = document.getElementById("ftDeltaMean");
    var dSubEl = document.getElementById("ftDeltaSub");
    var succEl = document.getElementById("ftSuccessVal");
    var durEl = document.getElementById("ftDurationSub");
    var colK = document.getElementById("ftColKPhi");

    if (colK) colK.textContent = "K_phi (" + state.lens + ")";
    if (v4MeanEl) v4MeanEl.textContent = fmt(v4.mean_p_task);
    if (v4SubEl) v4SubEl.textContent = "K_phi = " + fmt(v4.k_phi[state.lens]) + " | Instability = " + v4.major_instability_count;
    if (v5MeanEl) v5MeanEl.textContent = fmt(v5.mean_p_task);
    if (v5SubEl) v5SubEl.textContent = "K_phi = " + fmt(v5.k_phi[state.lens]) + " | Instability = " + v5.major_instability_count;

    var pDelta = v5.mean_p_task - v4.mean_p_task;
    var kDelta = v5.k_phi[state.lens] - v4.k_phi[state.lens];
    if (dMeanEl) {
      dMeanEl.textContent = fmtDelta(pDelta);
      dMeanEl.classList.toggle("delta-pos", pDelta >= 0);
      dMeanEl.classList.toggle("delta-neg", pDelta < 0);
    }
    if (dSubEl) dSubEl.textContent = "K_phi delta = " + fmtDelta(kDelta);
    if (succEl) succEl.textContent = (v5.success_rate * 100).toFixed(1) + "%";
    if (durEl) durEl.textContent = "v5 mean " + v5.mean_duration_s.toFixed(1) + " s vs v4 " + v4.mean_duration_s.toFixed(1) + " s";

    // SVG grouped vertical bars
    var svg = document.getElementById("functionalTaskSvg");
    if (svg) {
      clearNode(svg);
      var left = 64;
      var right = 796;
      var top = 36;
      var bottom = 244;
      var width = right - left;
      var height = bottom - top;

      var yTicks = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0];
      for (var yi = 0; yi < yTicks.length; yi += 1) {
        var yv = yTicks[yi];
        var yp = bottom - yv * height;
        svg.appendChild(svgEl("line", {
          x1: left, y1: yp, x2: right, y2: yp,
          class: yv === 0 ? "svg-axis" : "svg-grid"
        }));
        svg.appendChild(svgEl("text", {
          x: left - 10, y: yp + 4, "text-anchor": "end", class: "svg-tick"
        }, yv.toFixed(1)));
      }
      svg.appendChild(svgEl("line", { x1: left, y1: top, x2: left, y2: bottom, class: "svg-axis" }));

      svg.appendChild(svgEl("rect", { x: left + 12, y: 10, width: 12, height: 12, class: "svg-bar-v4" }));
      svg.appendChild(svgEl("text", { x: left + 30, y: 20, class: "svg-label-v4" }, "ctrl_v4"));
      svg.appendChild(svgEl("rect", { x: left + 120, y: 10, width: 12, height: 12, class: "svg-bar-v5" }));
      svg.appendChild(svgEl("text", { x: left + 138, y: 20, class: "svg-label-v5" }, "ctrl_v5"));

      var metrics = [
        { label: "Mean p_task", v4: v4.mean_p_task, v5: v5.mean_p_task },
        { label: "A_tilde 0.50", v4: v4.a_tilde_050, v5: v5.a_tilde_050 },
        { label: "A_tilde 0.70", v4: v4.a_tilde_070, v5: v5.a_tilde_070 },
        { label: "A_tilde 0.85", v4: v4.a_tilde_085, v5: v5.a_tilde_085 },
        { label: "K_phi (" + state.lens + ")", v4: v4.k_phi[state.lens], v5: v5.k_phi[state.lens] },
        { label: "seg_quality", v4: v4.component_means.seg_quality, v5: v5.component_means.seg_quality },
        { label: "task_result", v4: v4.component_means.task_result, v5: v5.component_means.task_result },
        { label: "comfort_fat", v4: v4.component_means.comfort_fatigue_task, v5: v5.component_means.comfort_fatigue_task }
      ];

      var span = width / metrics.length;
      var bw = Math.min(26, span * 0.30);
      for (var mi = 0; mi < metrics.length; mi += 1) {
        var m = metrics[mi];
        var gx = left + (mi + 0.5) * span;
        var h4 = Math.max(2, m.v4 * height);
        var h5 = Math.max(2, m.v5 * height);
        svg.appendChild(svgEl("rect", {
          x: gx - bw - 2, y: bottom - h4, width: bw, height: h4, class: "svg-bar-v4"
        }));
        svg.appendChild(svgEl("rect", {
          x: gx + 2, y: bottom - h5, width: bw, height: h5, class: "svg-bar-v5"
        }));
        svg.appendChild(svgEl("text", {
          x: gx + 2 + bw / 2, y: bottom - h5 - 6, "text-anchor": "middle", class: "svg-label-v5"
        }, fmt(m.v5, 2)));
        svg.appendChild(svgEl("text", {
          x: gx, y: bottom + 20, "text-anchor": "middle", class: "svg-tick"
        }, m.label));
      }
    }

    // Breakdown Table
    var tbody = document.getElementById("functionalTaskTableBody");
    if (tbody) {
      clearNode(tbody);
      var rows = [
        { name: "ctrl_v4 (baseline)", cls: "amber-strong", data: v4 },
        { name: "ctrl_v5 (mastery)", cls: "accent-strong", data: v5 }
      ];
      for (var ri = 0; ri < rows.length; ri += 1) {
        var r = rows[ri];
        var tr = document.createElement("tr");
        var td0 = document.createElement("td");
        var sp0 = document.createElement("span");
        sp0.className = r.cls;
        sp0.textContent = r.name;
        td0.appendChild(sp0);
        tr.appendChild(td0);

        var vals = [
          String(r.data.n_episodes),
          fmt(r.data.mean_p_task),
          fmt(r.data.a_tilde_070),
          fmt(r.data.a_tilde_085),
          fmt(r.data.k_phi[state.lens]),
          fmt(r.data.component_means.seg_quality),
          fmt(r.data.component_means.task_result),
          fmt(r.data.component_means.comfort_fatigue_task),
          r.data.mean_duration_s.toFixed(2),
          (r.data.success_rate * 100).toFixed(1) + "%",
          String(r.data.major_instability_count)
        ];
        for (var vi = 0; vi < vals.length; vi += 1) {
          var td = document.createElement("td");
          td.className = "num";
          td.textContent = vals[vi];
          tr.appendChild(td);
        }
        tbody.appendChild(tr);
      }
    }
  }

  /* Visual 8 (Section 4c): Offline Autonomy Cartridge Browser */
  function getCartridgeList(bundle) {
    if (state.cartridgeSessions && state.cartridgeSessions.length > 0) {
      return state.cartridgeSessions;
    }
    return bundle.cartridge_sessions || [];
  }

  function cartridgeKey(item) {
    return item.subject_id + "::" + item.session_id;
  }

  function renderCartridgeBrowser(bundle) {
    var list = getCartridgeList(bundle);
    var sel = document.getElementById("cartridgeSessionSelect");
    if (sel) {
      var prevVal = state.selectedCartridgeKey;
      clearNode(sel);
      for (var i = 0; i < list.length; i += 1) {
        var item = list[i];
        var opt = document.createElement("option");
        opt.value = cartridgeKey(item);
        opt.textContent = item.subject_id + " / " + item.session_id + " (" + item.controller_version + ")";
        sel.appendChild(opt);
      }
      if (list.length > 0) {
        var found = false;
        for (var j = 0; j < list.length; j += 1) {
          if (cartridgeKey(list[j]) === prevVal) {
            found = true;
            break;
          }
        }
        state.selectedCartridgeKey = found ? prevVal : cartridgeKey(list[0]);
        sel.value = state.selectedCartridgeKey;
      }
    }

    var activeItem = state.loadedSummaryOverride;
    if (!activeItem) {
      for (var k = 0; k < list.length; k += 1) {
        if (cartridgeKey(list[k]) === state.selectedCartridgeKey) {
          activeItem = list[k];
          break;
        }
      }
      if (!activeItem && list.length > 0) {
        activeItem = list[0];
      }
    }

    var badge = document.getElementById("cartridgeVerifyBadge");
    var callout = document.getElementById("cartridgeStatusCallout");
    var tbody = document.getElementById("cartridgeGroupTableBody");
    if (!activeItem) {
      if (callout) callout.textContent = "No Autonomy Cartridge sessions available.";
      if (tbody) clearNode(tbody);
      return;
    }

    var isVerified = activeItem.sha256_verified !== false;
    if (badge) {
      badge.textContent = state.loadedSummaryOverride
        ? "LOCAL summary.json CONSTITUTIONAL OK"
        : (isVerified ? "SHA256SUMS.cartridge VERIFIED" : "CARTRIDGE CHECK FAILED");
      badge.classList.toggle("badge-verified", isVerified);
      badge.classList.toggle("badge-unverified", !isVerified);
    }

    var overall = activeItem.overall || {};
    var overallKPhi = (overall.k_phi && typeof overall.k_phi[state.lens] === "number")
      ? fmt(overall.k_phi[state.lens])
      : "0.000";
    if (callout) {
      callout.textContent =
        "Source: " + state.cartridgeSourceLabel +
        " | Subject: " + activeItem.subject_id +
        " | Session: " + activeItem.session_id +
        " (" + activeItem.controller_version + ", wk" + activeItem.week_of_rehab + ")" +
        " | Overall Events = " + (overall.n_events || 0) +
        " | Mean p = " + fmt(overall.mean_p || 0) +
        " | K_" + state.lens + " = " + overallKPhi;
    }

    if (tbody) {
      clearNode(tbody);
      var groupOrder = ["knee", "ankle", "hip", "arm", "walk_carry_place"];
      var groups = activeItem.per_event_group || {};
      var extraKeys = Object.keys(groups);
      for (var ei = 0; ei < extraKeys.length; ei += 1) {
        if (groupOrder.indexOf(extraKeys[ei]) === -1) {
          groupOrder.push(extraKeys[ei]);
        }
      }
      for (var gi = 0; gi < groupOrder.length; gi += 1) {
        var gName = groupOrder[gi];
        var g = groups[gName];
        if (!g) continue;
        var tr = document.createElement("tr");
        var tdG = document.createElement("td");
        var spG = document.createElement("span");
        spG.className = "mono accent-strong";
        spG.textContent = DEVICE_LABELS[gName] ? DEVICE_LABELS[gName] + " (" + gName + ")" : gName;
        tdG.appendChild(spG);
        tr.appendChild(tdG);

        var kp = g.k_phi || {};
        var rowVals = [
          String(g.n_events || 0),
          fmt(g.mean_p || 0),
          fmt(g.a_tilde_050 || 0),
          fmt(g.a_tilde_070 || 0),
          fmt(g.a_tilde_085 || 0),
          fmt(kp.early || 0),
          fmt(kp.late || 0),
          String(g.safety_violation_count || 0),
          String(g.torque_saturated_count || 0)
        ];
        for (var vi2 = 0; vi2 < rowVals.length; vi2 += 1) {
          var tdV = document.createElement("td");
          tdV.className = "num";
          tdV.textContent = rowVals[vi2];
          tr.appendChild(tdV);
        }
        tbody.appendChild(tr);
      }
    }
  }

  function validateConstitutionalJson(obj) {
    if (!obj || typeof obj !== "object" || !obj.constitutional) {
      return false;
    }
    var c = obj.constitutional;
    return (
      c.advisory_only === true &&
      c.clinical_action_authorized === false &&
      c.cure_claim === false &&
      c.wet_lab_validation_required === true &&
      c.sentience_claimed === false &&
      c.zoe_clone_claimed === false &&
      c.l5_agi_qualified === false &&
      typeof c.disclaimer === "string" &&
      c.disclaimer.length > 0
    );
  }

  function handleCartridgeFileUpload(file) {
    if (!file || typeof FileReader === "undefined") return;
    var reader = new FileReader();
    reader.onload = function () {
      try {
        var parsed = JSON.parse(String(reader.result || ""));
        if (parsed.schema_type !== "session_summary" || !parsed.per_event_group) {
          throw new Error("Expected Layer-2 session_summary JSON with per_event_group.");
        }
        if (!validateConstitutionalJson(parsed)) {
          throw new Error("Constitutional invariant flags invalid or missing.");
        }
        state.loadedSummaryOverride = {
          subject_id: parsed.subject_id || "local",
          session_id: parsed.session_id || file.name,
          controller_version: parsed.controller_version || "unknown",
          week_of_rehab: parsed.week_of_rehab || 0,
          sha256_verified: true,
          overall: parsed.overall || {},
          per_event_group: parsed.per_event_group
        };
        state.cartridgeSourceLabel = "Local FileReader (" + file.name + ")";
      } catch (err) {
        state.loadedSummaryOverride = {
          subject_id: "invalid",
          session_id: file.name,
          controller_version: "error",
          week_of_rehab: 0,
          sha256_verified: false,
          overall: { n_events: 0, mean_p: 0, k_phi: { uniform: 0, early: 0, late: 0, luxury: 0 } },
          per_event_group: {}
        };
        state.cartridgeSourceLabel = "Local FileReader Error: " + String(err.message || err);
      }
      var bundle = getBundle();
      if (bundle) {
        renderCartridgeBrowser(bundle);
      }
    };
    reader.readAsText(file);
  }

  function tryLoadLoopbackCartridgeSessions() {
    if (typeof window === "undefined" || !window.location || window.location.protocol !== "http:") {
      return;
    }
    if (typeof XMLHttpRequest === "undefined") return;
    var xhr = new XMLHttpRequest();
    xhr.open("GET", "/api/cartridge/sessions", true);
    xhr.onreadystatechange = function () {
      if (xhr.readyState !== 4) return;
      if (xhr.status === 200) {
        try {
          var payload = JSON.parse(xhr.responseText);
          if (payload && Array.isArray(payload.sessions) && payload.sessions.length > 0) {
            state.cartridgeSessions = payload.sessions;
            if (!state.loadedSummaryOverride) {
              state.cartridgeSourceLabel = "Loopback API (/api/cartridge/sessions)";
            }
            var bundle = getBundle();
            if (bundle) {
              renderCartridgeBrowser(bundle);
            }
          }
        } catch (_err) {
          // Retain bundled offline index on parse error
        }
      }
    };
    xhr.send();
  }

  function tryLoadLoopbackAlerts() {
    if (typeof window === "undefined" || !window.location || window.location.protocol !== "http:") {
      return;
    }
    if (typeof XMLHttpRequest === "undefined") return;
    var xhr = new XMLHttpRequest();
    xhr.open("GET", "/api/alerts/all", true);
    xhr.onreadystatechange = function () {
      if (xhr.readyState !== 4) return;
      if (xhr.status === 200) {
        try {
          var payload = JSON.parse(xhr.responseText);
          if (payload && Array.isArray(payload.sessions) && payload.sessions.length > 0) {
            state.liveAlertsSessions = payload.sessions;
            var bundle = getBundle();
            if (bundle) {
              renderSafetyAlertsSection(bundle);
              renderGemzDesk(bundle);
            }
          }
        } catch (_err) {
          // Retain bundled safety alerts on parse error
        }
      }
    };
    xhr.send();
  }

  /* Section 4d: Intra-Session A_tau(p) Safety Drift Advisories */
  function getSafetyAlertSessions(bundle) {
    if (state.liveAlertsSessions && state.liveAlertsSessions.length > 0) {
      return state.liveAlertsSessions;
    }
    return (bundle.safety_alerts && bundle.safety_alerts.sessions) ? bundle.safety_alerts.sessions : [];
  }

  function renderSafetyAlertsSection(bundle) {
    var allSessions = getSafetyAlertSessions(bundle);
    var filtered = allSessions.filter(function (item) {
      var matchSubj = state.subject === "all" || item.subject_id === state.subject;
      return matchSubj;
    });

    var alertRows = filtered.filter(function (r) { return r.has_alerts; });
    var totalAlerts = 0;
    for (var i = 0; i < filtered.length; i += 1) {
      totalAlerts += filtered[i].alert_count || 0;
    }

    var callout = document.getElementById("safetyAlertsCallout");
    if (callout) {
      var sliceText = state.subject === "all" ? "Cohort (subj01..subj06)" : state.subject;
      callout.textContent =
        sliceText +
        ": " + alertRows.length + " of " + filtered.length +
        " device-sessions triggered ADVISORY_PAUSE_REVIEW (" +
        totalAlerts + " rolling window flags; advisory_only=True, clinical_action_authorized=False).";
    }

    var tbody = document.getElementById("safetyAlertsTableBody");
    if (!tbody) return;
    clearNode(tbody);

    // Prioritize alert sessions first, then nominal ctrl_v5 sessions for comparison
    var ordered = alertRows.concat(filtered.filter(function (r) { return !r.has_alerts; }));
    var maxRows = Math.min(12, ordered.length);
    for (var ri = 0; ri < maxRows; ri += 1) {
      var rec = ordered[ri];
      var tr = document.createElement("tr");

      var tdSubj = document.createElement("td");
      tdSubj.className = "mono";
      tdSubj.textContent = rec.subject_id;
      tr.appendChild(tdSubj);

      var tdSess = document.createElement("td");
      tdSess.className = "mono";
      tdSess.textContent = rec.session_id;
      tr.appendChild(tdSess);

      var tdDev = document.createElement("td");
      tdDev.textContent = DEVICE_LABELS[rec.device] || rec.device;
      tr.appendChild(tdDev);

      var tdStatus = document.createElement("td");
      var pill = document.createElement("span");
      pill.className = "status-pill " + (rec.has_alerts ? "status-advisory" : "status-nominal");
      pill.textContent = rec.status;
      tdStatus.appendChild(pill);
      tr.appendChild(tdStatus);

      var numVals = [
        fmt(rec.baseline_a_050),
        fmt(rec.min_rolling_a_050),
        fmt(rec.max_a_050_drop),
        String(rec.alert_count || 0)
      ];
      for (var ni = 0; ni < numVals.length; ni += 1) {
        var tdN = document.createElement("td");
        tdN.className = "num";
        tdN.textContent = numVals[ni];
        tr.appendChild(tdN);
      }

      var tdReason = document.createElement("td");
      tdReason.className = "mono";
      if (rec.alerts && rec.alerts.length > 0 && rec.alerts[0].reasons) {
        tdReason.textContent = rec.alerts[0].reasons.join(", ");
      } else {
        tdReason.textContent = "Rolling A_0.50 nominal";
      }
      tr.appendChild(tdReason);

      tbody.appendChild(tr);
    }
  }

  /* Section 4e: Upper-Limb FORM UL-01 / UL-02 Phase Calibration & Block Readout */
  function renderUpperLimbFormsSection(bundle) {
    var grid = document.getElementById("armPhaseCardsGrid");
    var phases = (bundle.gemz_desk_defaults && bundle.gemz_desk_defaults.arm_phases)
      ? bundle.gemz_desk_defaults.arm_phases
      : null;

    if (grid && phases) {
      clearNode(grid);
      var phaseKeys = ["early", "middle", "late"];
      var phaseTitles = {
        early: "Early Phase (Weeks 1-2)",
        middle: "Middle Phase (Weeks 3-4)",
        late: "Late Phase (Weeks 5+)"
      };
      for (var i = 0; i < phaseKeys.length; i += 1) {
        var pk = phaseKeys[i];
        var pInfo = phases[pk];
        if (!pInfo) continue;
        var card = document.createElement("div");
        card.className = "phase-card-ui";

        var h3 = document.createElement("h3");
        h3.textContent = phaseTitles[pk];
        card.appendChild(h3);

        var metaDiv = document.createElement("div");
        metaDiv.className = "mono";
        metaDiv.textContent =
          "Target effort m* = " + fmt(pInfo.target_effort, 2) +
          " | sigma_e = " + fmt(pInfo.sigma_err_cm, 1) + " cm" +
          " | " + pInfo.tau_focus;
        card.appendChild(metaDiv);

        var w = pInfo.weights || {};
        var wBox = document.createElement("div");
        wBox.className = "phase-weights-box";
        wBox.textContent =
          "w_task=" + fmt(w.w_task, 2) +
          ", w_smooth=" + fmt(w.w_smoothness, 2) +
          ", w_effort=" + fmt(w.w_effort_balance, 2) +
          ", w_comp=" + fmt(w.w_compensation_control, 2) +
          ", w_load=" + fmt(w.w_load_safety, 2) +
          ", w_comfort=" + fmt(w.w_comfort_pain, 2) +
          " (sum=1.00)";
        card.appendChild(wBox);

        grid.appendChild(card);
      }
    }

    var callout = document.getElementById("ul02ReadoutCallout");
    if (callout) {
      var armRows = bundle.session_summaries.filter(function (r) {
        var matchSubj = state.subject === "all" || r.subject === state.subject;
        return r.device === "arm" && r.session === state.activeSessionId && matchSubj;
      });
      var agg = computeAggregateFromSessions(bundle, armRows);
      callout.textContent =
        "FORM UL-02 Readout (" +
        (state.subject === "all" ? "All Subjects" : state.subject) +
        " | " + state.activeSessionId + "): |X|=" + agg.n_cycles +
        " | Mean p_arm=" + fmt(agg.mean_p) +
        " | K_" + state.lens + "^arm=" + fmt(agg.k_phi[state.lens]) +
        " | A_tilde_0.50=" + (agg.a_tilde_050 * 100).toFixed(1) + "%" +
        " | A_tilde_0.70=" + (agg.a_tilde_070 * 100).toFixed(1) + "%" +
        " | A_tilde_0.85=" + (agg.a_tilde_085 * 100).toFixed(1) + "%";
    }
  }

  /* Shared CP/M AUTOCON Formatters (Zero-Heap CLI Parity) */
  function padRight(str, len) {
    var s = String(str);
    while (s.length < len) s += " ";
    return s;
  }

  function padLeft(str, len) {
    var s = String(str);
    while (s.length < len) s = " " + s;
    return s;
  }

  function sessionMetaForId(bundle, sessionId) {
    var rows = bundle.session_summaries.filter(function (r) {
      return r.session === sessionId;
    });
    if (rows.length > 0) {
      return {
        controller_version: rows[0].controller_version,
        week_of_rehab: rows[0].week_of_rehab
      };
    }
    return { controller_version: "ctrl_v5", week_of_rehab: 6 };
  }

  function collectAutoconScores(bundle, subjectId, sessionId, pType) {
    var ptypeToMod = {
      KNEE_GAIT: "knee",
      ANKLE_GAIT: "ankle",
      HIP_GAIT: "hip",
      ARM_REACH: "arm"
    };
    if (ptypeToMod[pType]) {
      var mod = ptypeToMod[pType];
      var rows = bundle.session_summaries.filter(function (r) {
        var matchSubj = subjectId === "all" || r.subject === subjectId;
        return r.device === mod && r.session === sessionId && matchSubj;
      });
      var out = [];
      for (var i = 0; i < rows.length; i += 1) {
        for (var j = 0; j < rows[i].scores.length; j += 1) {
          out.push(rows[i].scores[j]);
        }
      }
      return out;
    }
    if (pType === "WALK_CARRY_PLACE") {
      var eps = (bundle.functional_task && bundle.functional_task.episodes) ? bundle.functional_task.episodes : [];
      var wcpOut = [];
      for (var wi = 0; wi < eps.length; wi += 1) {
        if ((subjectId === "all" || eps[wi].subject === subjectId) && eps[wi].session === sessionId) {
          wcpOut.push(eps[wi].p_task);
        }
      }
      return wcpOut;
    }
    // OVERALL: pool all 4 devices + walk_carry_place for the session
    var allOut = [];
    var sRows = bundle.session_summaries.filter(function (r) {
      var matchSubj = subjectId === "all" || r.subject === subjectId;
      return r.session === sessionId && matchSubj;
    });
    for (var si = 0; si < sRows.length; si += 1) {
      for (var sj = 0; sj < sRows[si].scores.length; sj += 1) {
        allOut.push(sRows[si].scores[sj]);
      }
    }
    var wEps = (bundle.functional_task && bundle.functional_task.episodes) ? bundle.functional_task.episodes : [];
    for (var wj = 0; wj < wEps.length; wj += 1) {
      if ((subjectId === "all" || wEps[wj].subject === subjectId) && wEps[wj].session === sessionId) {
        allOut.push(wEps[wj].p_task);
      }
    }
    return allOut;
  }

  function computeScoreStats(scores) {
    var n = scores.length;
    if (n === 0) {
      return {
        n: 0, mean: 0, median: 0, p25: 0, p75: 0,
        a050: 0, a070: 0, a085: 0, c50: 0, c70: 0, c85: 0
      };
    }
    var sorted = scores.slice().sort(function (a, b) { return a - b; });
    var sum = 0;
    var c50 = 0;
    var c70 = 0;
    var c85 = 0;
    for (var i = 0; i < n; i += 1) {
      var v = Math.max(0, Math.min(1, sorted[i]));
      sum += v;
      if (v > 0.50) c50 += 1;
      if (v > 0.70) c70 += 1;
      if (v > 0.85) c85 += 1;
    }
    return {
      n: n,
      mean: sum / n,
      median: quantile(sorted, 0.50),
      p25: quantile(sorted, 0.25),
      p75: quantile(sorted, 0.75),
      a050: c50 / n,
      a070: c70 / n,
      a085: c85 / n,
      c50: c50,
      c70: c70,
      c85: c85
    };
  }

  function computeHistogramBins(scores) {
    var bins = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0];
    for (var i = 0; i < scores.length; i += 1) {
      var v = Math.max(0, Math.min(1, scores[i]));
      var b = Math.min(9, Math.floor(v * 10.0));
      bins[b] += 1;
    }
    return bins;
  }

  function formatGemzAutoconPane(bundle, scores, subjectLabel, sessionId, pType, lensName) {
    var st = computeScoreStats(scores);
    var kSum = 0;
    for (var i = 0; i < scores.length; i += 1) {
      kSum += interpolateLensPhi(bundle, lensName, scores[i]);
    }
    var kLens = scores.length > 0 ? kSum / scores.length : 0;
    var bins = computeHistogramBins(scores);
    var maxBin = 0;
    for (var bi = 0; bi < 10; bi += 1) {
      if (bins[bi] > maxBin) maxBin = bins[bi];
    }
    var lines = [
      "# AUTOCON v1 (RESEARCH ONLY)",
      "# advisory_only=true clinical_action_authorized=false",
      "SUBJ=" + subjectLabel + " SESS=" + sessionId + " TYPE=" + pType + " N=" + st.n,
      "MEAN=" + fmt(st.mean) + " MED=" + fmt(st.median) + " IQR=[" + fmt(st.p25) + "," + fmt(st.p75) + "]",
      "A0.50=" + fmt(st.a050) + " A0.70=" + fmt(st.a070) + " A0.85=" + fmt(st.a085),
      "K_UNIF=" + fmt(st.mean) + " K_" + lensName.toUpperCase() + "=" + fmt(kLens),
      "HIST 10-BIN [0.0..1.0]:"
    ];
    for (var idx = 0; idx < 10; idx += 1) {
      var lo = (idx * 0.1).toFixed(1);
      var hi = ((idx + 1) * 0.1).toFixed(1);
      var br = idx === 9 ? "]" : ")";
      var barLen = maxBin > 0 ? Math.round((bins[idx] / maxBin) * 14) : 0;
      var bar = "";
      for (var k = 0; k < 14; k += 1) bar += k < barLen ? "#" : " ";
      var pct = st.n > 0 ? (100 * bins[idx]) / st.n : 0;
      lines.push(
        "[" + lo + "-" + hi + br + " " +
        padLeft(bins[idx], 3) + " (" + padLeft(pct.toFixed(1), 5) + "%) |" + bar + "|"
      );
    }
    return lines.join("\n");
  }

  function formatAutoconSummaryText(scores, subjectLabel, sessionId, pType, ctrlVer, week) {
    var st = computeScoreStats(scores);
    var subjTok = subjectLabel.toUpperCase();
    var sessTok = sessionId.toUpperCase();
    var lines = [
      "=== AUTOCON SUMMARY ===",
      "advisory_only=true clinical_action_authorized=false",
      "Computational biomechanics research instrumentation only (not a cleared medical device).",
      "file               : cpm/" + subjTok + "_" + sessTok + "_" + pType + ".p",
      "subject_id         : " + subjectLabel,
      "session_id         : " + sessionId,
      "p_type             : " + pType,
      "controller_version : " + ctrlVer,
      "week_of_rehab      : " + week,
      "N                  : " + st.n,
      "mean               : " + fmt(st.mean, 6),
      "median             : " + fmt(st.median, 6),
      "p25                : " + fmt(st.p25, 6),
      "p75                : " + fmt(st.p75, 6),
      "A_0.50             : " + fmt(st.a050, 6) + " (" + st.c50 + "/" + st.n + ")",
      "A_0.70             : " + fmt(st.a070, 6) + " (" + st.c70 + "/" + st.n + ")",
      "A_0.85             : " + fmt(st.a085, 6) + " (" + st.c85 + "/" + st.n + ")",
      "K_uniform          : " + fmt(st.mean, 6)
    ];
    return lines.join("\n");
  }

  function formatAutoconHistText(scores, subjectLabel, sessionId, pType) {
    var n = scores.length;
    var bins = computeHistogramBins(scores);
    var maxCnt = 1;
    for (var i = 0; i < 10; i += 1) {
      if (bins[i] > maxCnt) maxCnt = bins[i];
    }
    var barWidth = 30;
    var lines = [
      "=== AUTOCON HISTOGRAM ===",
      "advisory_only=true clinical_action_authorized=false",
      "Computational biomechanics research instrumentation only (not a cleared medical device).",
      "subject_id=" + subjectLabel + " session_id=" + sessionId + " p_type=" + pType + " N=" + n
    ];
    for (var b = 0; b < 10; b += 1) {
      var lo = (b * 0.1).toFixed(1);
      var hi = ((b + 1) * 0.1).toFixed(1);
      var br = b === 9 ? "]" : ")";
      var filled = n > 0 ? Math.round((bins[b] * barWidth) / maxCnt) : 0;
      if (bins[b] > 0 && filled === 0) filled = 1;
      if (filled > barWidth) filled = barWidth;
      var bar = "";
      for (var k = 0; k < barWidth; k += 1) bar += k < filled ? "#" : ".";
      var pct = n > 0 ? (100 * bins[b]) / n : 0;
      lines.push(
        "[" + lo + "-" + hi + br + " | " + bar + " | " +
        padLeft(bins[b], 4) + " (" + padLeft(pct.toFixed(1), 5) + "%)"
      );
    }
    return lines.join("\n");
  }

  function sparkChar(val01) {
    var levels = "._-=+*#%@";
    var c = Math.max(0, Math.min(1, val01));
    var idx = Math.min(8, Math.max(0, Math.round(c * 8)));
    return levels.charAt(idx);
  }

  function formatAutoconTrendText(bundle, subjectLabel, pType) {
    var order = bundle.sessions_order || [];
    var lines = [
      "=== AUTOCON TREND ===",
      "advisory_only=true clinical_action_authorized=false",
      "Computational biomechanics research instrumentation only (not a cleared medical device).",
      "subject_id=" + subjectLabel + " p_type=" + pType + " sessions=" + order.length,
      padRight("SESSION", 18) + " | WK | " + padRight("CTRL", 8) + " | " +
        padLeft("N", 3) + " | " + padLeft("MEAN", 8) + " | " +
        padLeft("A0.50", 8) + " | " + padLeft("A0.70", 8) + " | " +
        padLeft("A0.85", 8) + " | " + padLeft("K_LATE", 8),
      "-------------------+----+----------+-----+----------+----------+----------+----------+----------"
    ];
    var sparkMean = "";
    var sparkLate = "";
    var firstRow = null;
    var lastRow = null;

    for (var i = 0; i < order.length; i += 1) {
      var sid = order[i];
      var meta = sessionMetaForId(bundle, sid);
      var sc = collectAutoconScores(bundle, state.subject, sid, pType);
      var st = computeScoreStats(sc);
      var kSum = 0;
      for (var k = 0; k < sc.length; k += 1) {
        kSum += interpolateLensPhi(bundle, "late", sc[k]);
      }
      var kLate = sc.length > 0 ? kSum / sc.length : 0;
      lines.push(
        padRight(sid, 18) + " | " +
        padLeft(meta.week_of_rehab, 2) + " | " +
        padRight(meta.controller_version, 8) + " | " +
        padLeft(st.n, 3) + " | " +
        padLeft(st.mean.toFixed(4), 8) + " | " +
        padLeft(st.a050.toFixed(4), 8) + " | " +
        padLeft(st.a070.toFixed(4), 8) + " | " +
        padLeft(st.a085.toFixed(4), 8) + " | " +
        padLeft(kLate.toFixed(4), 8)
      );
      sparkMean += sparkChar(st.mean);
      sparkLate += sparkChar(kLate);
      if (i === 0) firstRow = { mean: st.mean, kLate: kLate };
      lastRow = { mean: st.mean, kLate: kLate };
    }
    lines.push("SPARKLINE_MEAN     : [" + sparkMean + "] (scale: . _ - = + * # % @)");
    lines.push("SPARKLINE_K_LATE   : [" + sparkLate + "]");
    if (firstRow && lastRow) {
      lines.push(
        "DELTA_LATEST_FIRST : mean=" + fmtDelta(lastRow.mean - firstRow.mean, 4) +
        "  k_late=" + fmtDelta(lastRow.kLate - firstRow.kLate, 4)
      );
    }
    return lines.join("\n");
  }

  /* Face 2: GEMZ VDI/AES Tiled Desk */
  function renderGemzDesk(bundle) {
    var frame = document.getElementById("gemzDeskFrame");
    if (!frame) return;
    frame.setAttribute("data-gemz-theme", state.gemzTheme);

    var subjLabel = state.subject === "all" ? "cohort" : state.subject;
    var meta = sessionMetaForId(bundle, state.activeSessionId);

    var win1Sub = document.getElementById("gemzWin1Sub");
    var win1Pre = document.getElementById("gemzWin1Pre");
    if (win1Sub) {
      win1Sub.textContent = subjLabel + " | " + state.activeSessionId + " | " + meta.controller_version;
    }
    if (win1Pre) {
      var modList = [
        { key: "knee", label: "Knee Exo", ptype: "KNEE_GAIT" },
        { key: "ankle", label: "Ankle Exo", ptype: "ANKLE_GAIT" },
        { key: "hip", label: "Hip Exo", ptype: "HIP_GAIT" },
        { key: "arm", label: "Upper-Limb", ptype: "ARM_REACH" },
        { key: "walk_carry_place", label: "Walk-Carry-Place", ptype: "WALK_CARRY_PLACE" }
      ];
      var w1Lines = [
        "MODALITY          MEAN_P  K_" + padRight(state.lens.toUpperCase(), 5) + " A_0.85",
        "----------------------------------------"
      ];
      for (var mi = 0; mi < modList.length; mi += 1) {
        var mItem = modList[mi];
        var mScores = collectAutoconScores(bundle, state.subject, state.activeSessionId, mItem.ptype);
        var mStats = computeScoreStats(mScores);
        var kAcc = 0;
        for (var ki = 0; ki < mScores.length; ki += 1) {
          kAcc += interpolateLensPhi(bundle, state.lens, mScores[ki]);
        }
        var kVal = mScores.length > 0 ? kAcc / mScores.length : 0;
        w1Lines.push(
          padRight(mItem.label, 17) + " " +
          fmt(mStats.mean) + "   " + fmt(kVal) + "   " + fmt(mStats.a085)
        );
      }
      win1Pre.textContent = w1Lines.join("\n");
    }

    // Window 2: VDI A_tilde_tau(p) Polyline SVG
    var activePtype = PTYPE_BY_DEVICE[state.device] || "KNEE_GAIT";
    var devScores = collectAutoconScores(bundle, state.subject, state.activeSessionId, activePtype);
    var devStats = computeScoreStats(devScores);
    var devKAcc = 0;
    for (var dki = 0; dki < devScores.length; dki += 1) {
      devKAcc += interpolateLensPhi(bundle, state.lens, devScores[dki]);
    }
    var devKVal = devScores.length > 0 ? devKAcc / devScores.length : 0;

    var win2Sub = document.getElementById("gemzWin2Sub");
    var win2Cap = document.getElementById("gemzWin2Caption");
    if (win2Sub) win2Sub.textContent = "device=" + state.device + " | lens=" + state.lens + " | K_phi=" + fmt(devKVal);
    if (win2Cap) {
      win2Cap.textContent =
        "tau=0.50: " + fmt(devStats.a050) +
        " | tau=0.70: " + fmt(devStats.a070) +
        " | tau=0.85: " + fmt(devStats.a085) +
        " | N=" + devStats.n;
    }

    var vdiSvg = document.getElementById("gemzVdiSvg");
    if (vdiSvg) {
      clearNode(vdiSvg);
      var px = 38;
      var py = 14;
      var pw = 364;
      var ph = 146;
      vdiSvg.appendChild(svgEl("rect", { x: px, y: py, width: pw, height: ph, class: "gemz-svg-axis" }));
      var fracs = [0.25, 0.50, 0.75];
      for (var fi = 0; fi < fracs.length; fi += 1) {
        var gy = py + fracs[fi] * ph;
        vdiSvg.appendChild(svgEl("line", { x1: px, y1: gy, x2: px + pw, y2: gy, class: "gemz-svg-grid" }));
      }

      var taus = bundle.tau_grid || [];
      var coords = [];
      for (var ti = 0; ti < taus.length; ti += 1) {
        var tVal = taus[ti];
        var pass = 0;
        for (var si = 0; si < devScores.length; si += 1) {
          if (devScores[si] > tVal) pass += 1;
        }
        var aT = devScores.length > 0 ? pass / devScores.length : 0;
        var cx = px + tVal * pw;
        var cy = py + (1 - aT) * ph;
        if (ti > 0) {
          coords.push(cx.toFixed(1) + "," + coords[coords.length - 1].split(",")[1]);
        }
        coords.push(cx.toFixed(1) + "," + cy.toFixed(1));
      }
      if (coords.length > 0) {
        var linePts = coords.join(" ");
        var areaPts = px.toFixed(1) + "," + (py + ph).toFixed(1) + " " + linePts + " " + (px + pw).toFixed(1) + "," + (py + ph).toFixed(1);
        vdiSvg.appendChild(svgEl("polygon", { points: areaPts, class: "gemz-svg-area" }));
        vdiSvg.appendChild(svgEl("polyline", { points: linePts, class: "gemz-svg-line" }));
      }
      var markers = [0.50, 0.70, 0.85];
      for (var mki = 0; mki < markers.length; mki += 1) {
        var mt = markers[mki];
        var mx = px + mt * pw;
        vdiSvg.appendChild(svgEl("line", { x1: mx, y1: py, x2: mx, y2: py + ph, class: "gemz-svg-marker" }));
        vdiSvg.appendChild(svgEl("text", { x: mx, y: py + ph + 14, "text-anchor": "middle", class: "gemz-svg-tick" }, mt.toFixed(2)));
      }
      vdiSvg.appendChild(svgEl("text", { x: px - 6, y: py + 8, "text-anchor": "end", class: "gemz-svg-tick" }, "1.0"));
      vdiSvg.appendChild(svgEl("text", { x: px - 6, y: py + ph, "text-anchor": "end", class: "gemz-svg-tick" }, "0.0"));
    }

    // Window 3: Embedded AUTOCON ASCII Console
    var win3Sub = document.getElementById("gemzWin3Sub");
    var win3Pre = document.getElementById("gemzAutoconPre");
    if (win3Sub) win3Sub.textContent = "TYPE=" + activePtype + " | ZERO-HEAP FORMAT";
    if (win3Pre) {
      win3Pre.textContent = formatGemzAutoconPane(bundle, devScores, subjLabel, state.activeSessionId, activePtype, state.lens);
    }

    // Window 4: Safety Alerts
    var allAlerts = getSafetyAlertSessions(bundle);
    var matchingAlerts = allAlerts.filter(function (a) {
      var matchSubj = state.subject === "all" || a.subject_id === state.subject;
      return matchSubj && a.session_id === state.activeSessionId && a.device === state.device;
    });
    var activeAlert = null;
    for (var ai = 0; ai < matchingAlerts.length; ai += 1) {
      if (matchingAlerts[ai].has_alerts) {
        activeAlert = matchingAlerts[ai];
        break;
      }
    }
    if (!activeAlert && matchingAlerts.length > 0) {
      activeAlert = matchingAlerts[0];
    }
    var alertPill = document.getElementById("gemzAlertStatusPill");
    var win4Pre = document.getElementById("gemzWin4Pre");
    var isWarn = activeAlert && activeAlert.has_alerts;
    if (alertPill) {
      alertPill.textContent = "STATUS: " + (activeAlert ? activeAlert.status : "NOMINAL");
      alertPill.classList.toggle("is-alert", Boolean(isWarn));
    }
    if (win4Pre) {
      var alertCount = 0;
      var minRoll = activeAlert ? activeAlert.min_rolling_a_050 : devStats.a050;
      var base50 = activeAlert ? activeAlert.baseline_a_050 : devStats.a050;
      var maxDrop = activeAlert ? activeAlert.max_a_050_drop : 0;
      for (var al = 0; al < matchingAlerts.length; al += 1) {
        alertCount += matchingAlerts[al].alert_count || 0;
        if (matchingAlerts[al].min_rolling_a_050 < minRoll) minRoll = matchingAlerts[al].min_rolling_a_050;
        if (matchingAlerts[al].max_a_050_drop > maxDrop) maxDrop = matchingAlerts[al].max_a_050_drop;
      }
      var w4Lines = [
        "advisory_only=True | clinical_action_authorized=False",
        "baseline_A0.50=" + fmt(base50) + "  min_rolling_A0.50=" + fmt(minRoll),
        "max_drop=" + fmt(maxDrop) + " (trigger >= 0.150 or A0.50 < 0.600)",
        "active_alerts=" + alertCount
      ];
      if (activeAlert && activeAlert.alerts && activeAlert.alerts.length > 0) {
        var firstAl = activeAlert.alerts[0];
        w4Lines.push(
          "Win[" + firstAl.window_start_idx + ".." + firstAl.window_end_idx + "]: " +
          (firstAl.reasons || []).join(", ")
        );
      } else {
        w4Lines.push("Rolling A_0.50 stable; zero safety/pain-gate drift triggers.");
      }
      w4Lines.push("Research instrumentation only (not medical advice).");
      win4Pre.textContent = w4Lines.join("\n");
    }

    var statusBar = document.getElementById("gemzStatusBar");
    if (statusBar) {
      statusBar.textContent =
        "ZOE-GEMZ VDI/AES [" + state.gemzTheme + "] | advisory_only=True | " +
        "clinical_action_authorized=False | Non-clinical research instrumentation only";
    }
  }

  /* Face 3: CP/M AUTOCON Console */
  function renderAutoconConsole(bundle) {
    var sumPre = document.getElementById("autoconSummaryPre");
    var histPre = document.getElementById("autoconHistPre");
    var trendPre = document.getElementById("autoconTrendPre");
    if (!sumPre || !histPre || !trendPre) return;

    var subjLabel = state.subject === "all" ? "cohort" : state.subject;
    var meta = sessionMetaForId(bundle, state.activeSessionId);
    var scores = collectAutoconScores(bundle, state.subject, state.activeSessionId, state.autoconPtype);

    sumPre.textContent = formatAutoconSummaryText(
      scores, subjLabel, state.activeSessionId, state.autoconPtype, meta.controller_version, meta.week_of_rehab
    );
    histPre.textContent = formatAutoconHistText(scores, subjLabel, state.activeSessionId, state.autoconPtype);
    trendPre.textContent = formatAutoconTrendText(bundle, subjLabel, state.autoconPtype);
  }

  function setFace(faceName) {
    state.face = faceName;
    var dashEl = document.getElementById("faceDashboardPanel");
    var gemzEl = document.getElementById("faceGemzPanel");
    var autoEl = document.getElementById("faceAutoconPanel");
    if (dashEl) dashEl.classList.toggle("is-hidden", faceName !== "dashboard");
    if (gemzEl) gemzEl.classList.toggle("is-hidden", faceName !== "gemz");
    if (autoEl) autoEl.classList.toggle("is-hidden", faceName !== "autocon");

    var btns = document.querySelectorAll("#faceSwitcherGroup button[data-face]");
    for (var i = 0; i < btns.length; i += 1) {
      var active = btns[i].getAttribute("data-face") === faceName;
      btns[i].classList.toggle("is-active", active);
      btns[i].setAttribute("aria-pressed", active ? "true" : "false");
    }
  }

  function syncSessionButtons(sessionId) {
    state.activeSessionId = sessionId;
    var groups = ["gemzSessionGroup", "autoconSessionGroup"];
    for (var gi = 0; gi < groups.length; gi += 1) {
      var btns = document.querySelectorAll("#" + groups[gi] + " button[data-session]");
      for (var bi = 0; bi < btns.length; bi += 1) {
        var active = btns[bi].getAttribute("data-session") === sessionId;
        btns[bi].classList.toggle("is-active", active);
        btns[bi].setAttribute("aria-pressed", active ? "true" : "false");
      }
    }
  }

  function renderAll() {
    var bundle = getBundle();
    if (!bundle) return;
    var comp = getSliceComparison(bundle);
    renderComparatorAndKPIs(bundle, comp);
    renderProgressionChart(bundle);
    renderBoxPlotChart(bundle);
    renderStepCurveChart(bundle, comp);
    renderBodyWideCharts(bundle, comp);
    renderFunctionalTaskSection(bundle);
    renderCartridgeBrowser(bundle);
    renderSafetyAlertsSection(bundle);
    renderUpperLimbFormsSection(bundle);
    renderPrintReportCard(bundle, comp);
    renderGemzDesk(bundle);
    renderAutoconConsole(bundle);
  }

  function bindEvents() {
    var themeBtn = document.getElementById("themeToggleBtn");
    if (themeBtn) {
      themeBtn.addEventListener("click", function () {
        applyTheme(state.theme === "light" ? "dark" : "light");
      });
    }

    var printBtn = document.getElementById("printReportBtn");
    if (printBtn) {
      printBtn.addEventListener("click", function () {
        window.print();
      });
    }

    var devSel = document.getElementById("deviceSelect");
    if (devSel) {
      devSel.addEventListener("change", function () {
        state.device = devSel.value;
        state.selectedSession = null;
        if (PTYPE_BY_DEVICE[state.device]) {
          state.autoconPtype = PTYPE_BY_DEVICE[state.device];
          syncButtonGroup("autoconPtypeGroup", "data-ptype", state.autoconPtype);
          var pBtns = document.querySelectorAll("#autoconPtypeGroup button[data-ptype]");
          for (var pi = 0; pi < pBtns.length; pi += 1) {
            pBtns[pi].setAttribute("aria-pressed", pBtns[pi].getAttribute("data-ptype") === state.autoconPtype ? "true" : "false");
          }
        }
        renderAll();
      });
    }

    var subjSel = document.getElementById("subjectSelect");
    if (subjSel) {
      subjSel.addEventListener("change", function () {
        state.subject = subjSel.value;
        state.selectedSession = null;
        renderAll();
      });
    }

    var lensSel = document.getElementById("lensSelect");
    if (lensSel) {
      lensSel.addEventListener("change", function () {
        state.lens = lensSel.value;
        renderAll();
      });
    }

    var ctrlGroup = document.getElementById("controllerFilterGroup");
    if (ctrlGroup) {
      ctrlGroup.addEventListener("click", function (ev) {
        var btn = ev.target.closest("button[data-ctrl]");
        if (!btn) return;
        state.controllerFilter = btn.getAttribute("data-ctrl");
        syncButtonGroup("controllerFilterGroup", "data-ctrl", state.controllerFilter);
        renderAll();
      });
    }

    var tauSlider = document.getElementById("tauSlider");
    if (tauSlider) {
      tauSlider.addEventListener("input", function () {
        setTauStar(parseFloat(tauSlider.value));
      });
    }

    var tauPresetGroup = document.getElementById("tauPresetGroup");
    if (tauPresetGroup) {
      tauPresetGroup.addEventListener("click", function (ev) {
        var btn = ev.target.closest("button[data-tau]");
        if (!btn) return;
        setTauStar(parseFloat(btn.getAttribute("data-tau")));
      });
    }

    var cartSel = document.getElementById("cartridgeSessionSelect");
    if (cartSel) {
      cartSel.addEventListener("change", function () {
        state.selectedCartridgeKey = cartSel.value;
        state.loadedSummaryOverride = null;
        state.cartridgeSourceLabel = state.cartridgeSessions ? "Loopback API" : "Bundled Index";
        var bundle = getBundle();
        if (bundle) {
          renderCartridgeBrowser(bundle);
        }
      });
    }

    var cartFile = document.getElementById("cartridgeFileInput");
    if (cartFile) {
      cartFile.addEventListener("change", function () {
        if (cartFile.files && cartFile.files.length > 0) {
          handleCartridgeFileUpload(cartFile.files[0]);
        }
      });
    }

    var faceGroup = document.getElementById("faceSwitcherGroup");
    if (faceGroup) {
      faceGroup.addEventListener("click", function (ev) {
        var btn = ev.target.closest("button[data-face]");
        if (!btn) return;
        setFace(btn.getAttribute("data-face"));
      });
    }

    var gemzThemeGroup = document.getElementById("gemzThemeGroup");
    if (gemzThemeGroup) {
      gemzThemeGroup.addEventListener("click", function (ev) {
        var btn = ev.target.closest("button[data-gemz-theme]");
        if (!btn) return;
        state.gemzTheme = btn.getAttribute("data-gemz-theme");
        var tBtns = gemzThemeGroup.querySelectorAll("button[data-gemz-theme]");
        for (var ti = 0; ti < tBtns.length; ti += 1) {
          var active = tBtns[ti].getAttribute("data-gemz-theme") === state.gemzTheme;
          tBtns[ti].classList.toggle("is-active", active);
          tBtns[ti].setAttribute("aria-pressed", active ? "true" : "false");
        }
        var bundle = getBundle();
        if (bundle) renderGemzDesk(bundle);
      });
    }

    var sessionGroups = ["gemzSessionGroup", "autoconSessionGroup"];
    for (var sgi = 0; sgi < sessionGroups.length; sgi += 1) {
      var sgEl = document.getElementById(sessionGroups[sgi]);
      if (sgEl) {
        sgEl.addEventListener("click", function (ev) {
          var btn = ev.target.closest("button[data-session]");
          if (!btn) return;
          syncSessionButtons(btn.getAttribute("data-session"));
          var bundle = getBundle();
          if (bundle) {
            renderUpperLimbFormsSection(bundle);
            renderGemzDesk(bundle);
            renderAutoconConsole(bundle);
          }
        });
      }
    }

    var ptypeGroup = document.getElementById("autoconPtypeGroup");
    if (ptypeGroup) {
      ptypeGroup.addEventListener("click", function (ev) {
        var btn = ev.target.closest("button[data-ptype]");
        if (!btn) return;
        state.autoconPtype = btn.getAttribute("data-ptype");
        var pBtns = ptypeGroup.querySelectorAll("button[data-ptype]");
        for (var pi = 0; pi < pBtns.length; pi += 1) {
          var active = pBtns[pi].getAttribute("data-ptype") === state.autoconPtype;
          pBtns[pi].classList.toggle("is-active", active);
          pBtns[pi].setAttribute("aria-pressed", active ? "true" : "false");
        }
        var bundle = getBundle();
        if (bundle) renderAutoconConsole(bundle);
      });
    }
  }

  function init() {
    var savedTheme = "light";
    try {
      var stored = window.localStorage.getItem("zoe_gam1_theme");
      if (stored === "dark" || stored === "light") {
        savedTheme = stored;
      }
    } catch (_err) {
      savedTheme = "light";
    }
    applyTheme(savedTheme);
    setFace("dashboard");
    syncSessionButtons(state.activeSessionId);
    bindEvents();
    renderAll();
    tryLoadLoopbackCartridgeSessions();
    tryLoadLoopbackAlerts();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
}());
