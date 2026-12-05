/* ==========================================================================
   Ablation v3.0 + GEM Portal - Pure DOM Controller
   Strict CSP 'self' | Pure DOM APIs Only | Zero Inline Styles | Zero External CDNs
   Nocturnal Obsidian + Daylight Vellum | Safe Sandbox Storage & Clipboard
   ========================================================================== */
(function () {
  "use strict";

  var DATA = window.ABLATION_V3_DATA || {};
  var CATALOG = DATA.CATALOG || {};
  var PIPELINE = DATA.PIPELINE || { mods: {}, stages: [], links: [] };
  var AUX = DATA.AUX || {};
  var EXPLAIN_LENSES = DATA.EXPLAIN_LENSES || {};
  var FUNNEL_STEPS = DATA.FUNNEL_STEPS || [];
  var VERSION_ERAS = DATA.VERSION_ERAS || [];
  var BOTTLENECK_ROWS = DATA.BOTTLENECK_ROWS || [];
  var NINE_SISTERS = DATA.NINE_SISTERS || [];
  var CRESTS = DATA.CRESTS || [];

  var THEME_KEY = "zoe_folio_theme";
  var SVG_NS = "http" + "://www.w3.org/2000/svg";

  function makeMemoryStorage() {
    var mem = Object.create(null);
    return {
      getItem: function (k) {
        try {
          if (window.localStorage) {
            return window.localStorage.getItem(k);
          }
        } catch (_e) {
          // Sandboxed opaque origin fallback
        }
        return Object.prototype.hasOwnProperty.call(mem, k) ? mem[k] : null;
      },
      setItem: function (k, v) {
        var val = String(v);
        mem[k] = val;
        try {
          if (window.localStorage) {
            window.localStorage.setItem(k, val);
          }
        } catch (_e) {
          // Ignore storage error in sandbox
        }
      }
    };
  }

  var safeStorage = makeMemoryStorage();

  var state = {
    theme: "nocturnal",
    heroArt: "pinkInkWordmark",
    explainLens: "plain",
    funnelStep: "f1",
    benchSample: (AUX.bench_samples && AUX.bench_samples[0]) ? AUX.bench_samples[0].id : "arm64-elf",
    benchStage: "taint",
    forgePreset: (AUX.forge_presets && AUX.forge_presets[0]) ? AUX.forge_presets[0].id : "valid-taint",
    runtimeMode: (AUX.ablation_modes && AUX.ablation_modes[0]) ? AUX.ablation_modes[0].key : "zoe-auto",
    pipeView: "cards",
    pipeStage: "all",
    pipeSearch: "",
    pipeSelectedMod: "binary_context",
    graphZoom: 1.0,
    isaCat: "all",
    isaQuery: "",
    capDomain: "all",
    capQuery: "",
    docKey: (CATALOG.doc_guides && CATALOG.doc_guides[0]) ? CATALOG.doc_guides[0].key : "getting-started",
    refQuery: "",
    refLimit: 18,
    setupOs: "linux",
    setupProf: "gem"
  };

  function $(id) {
    return document.getElementById(id);
  }

  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    if (attrs) {
      var keys = Object.keys(attrs);
      for (var i = 0; i < keys.length; i += 1) {
        var k = keys[i];
        var v = attrs[k];
        if (k === "className") {
          node.className = v;
        } else if (k === "value") {
          node.value = v;
        } else if (v === true) {
          node.setAttribute(k, "");
        } else if (v !== false && v !== null && v !== undefined) {
          node.setAttribute(k, String(v));
        }
      }
    }
    if (text !== undefined && text !== null) {
      node.textContent = String(text);
    }
    return node;
  }

  function svgEl(tag, attrs, text) {
    var node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      var keys = Object.keys(attrs);
      for (var i = 0; i < keys.length; i += 1) {
        var k = keys[i];
        var v = attrs[k];
        if (v !== null && v !== undefined && v !== false) {
          node.setAttribute(k, String(v));
        }
      }
    }
    if (text !== undefined && text !== null) {
      node.textContent = String(text);
    }
    return node;
  }

  function applyTheme(theme) {
    var normalized = theme === "vellum" ? "vellum" : "nocturnal";
    state.theme = normalized;
    if (document.body) {
      document.body.setAttribute("data-theme", normalized);
    }
    var metaTheme = document.querySelector('meta[name="theme-color"]');
    if (metaTheme) {
      metaTheme.setAttribute("content", normalized === "vellum" ? "#FAF9F6" : "#09090B");
    }
    var btn = $("themeToggle");
    var lbl = $("themeToggleLabel");
    if (btn) {
      btn.setAttribute("aria-pressed", normalized === "nocturnal" ? "true" : "false");
      btn.setAttribute(
        "aria-label",
        normalized === "nocturnal" ? "Switch to Daylight Vellum theme" : "Switch to Nocturnal Obsidian theme"
      );
    }
    if (lbl) {
      lbl.textContent = normalized === "nocturnal" ? "Light" : "Dark";
    }
    safeStorage.setItem(THEME_KEY, normalized);
  }

  function fallbackCopyText(text) {
    if (!document || !document.createElement || !document.body) {
      return false;
    }
    try {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.className = "sr-only";
      document.body.appendChild(ta);
      if (typeof ta.select === "function") {
        ta.select();
      }
      var ok = typeof document.execCommand === "function" ? document.execCommand("copy") : false;
      document.body.removeChild(ta);
      return Boolean(ok);
    } catch (_err) {
      return false;
    }
  }

  function confirmCopied(btn) {
    if (!btn) return;
    if (!btn.getAttribute("data-copy-default")) {
      btn.setAttribute("data-copy-default", btn.textContent || "Copy");
    }
    btn.textContent = "Copied";
    btn.classList.add("is-copied");
    if (btn._copyTimer) {
      window.clearTimeout(btn._copyTimer);
    }
    btn._copyTimer = window.setTimeout(function () {
      btn.textContent = btn.getAttribute("data-copy-default") || "Copy";
      btn.classList.remove("is-copied");
      btn._copyTimer = null;
    }, 1800);
  }

  function copyFromTarget(btn) {
    var targetId = btn.getAttribute("data-copy-target");
    if (!targetId) return;
    var targetEl = $(targetId);
    if (!targetEl) return;
    var text = (targetEl.tagName === "INPUT" || targetEl.tagName === "TEXTAREA")
      ? targetEl.value
      : (targetEl.textContent || "");
    if (!text) return;

    var allowAsyncClip = Boolean(
      navigator.clipboard &&
      typeof navigator.clipboard.writeText === "function" &&
      window.isSecureContext &&
      window.origin !== "null" &&
      (!document.permissionsPolicy || typeof document.permissionsPolicy.allowsFeature !== "function" || document.permissionsPolicy.allowsFeature("clipboard-write"))
    );
    if (allowAsyncClip) {
      try {
        navigator.clipboard.writeText(text).then(
          function () {
            confirmCopied(btn);
          },
          function () {
            if (fallbackCopyText(text)) confirmCopied(btn);
          }
        ).catch(function () {
          if (fallbackCopyText(text)) confirmCopied(btn);
        });
        return;
      } catch (_err) {
        // Fallback below
      }
    }
    if (fallbackCopyText(text)) {
      confirmCopied(btn);
    }
  }

  function buildCrestSvg(crestId, cls) {
    var svg = svgEl("svg", {
      viewBox: "0 0 240 130",
      width: "240",
      height: "130",
      "class": cls || "crest-svg",
      role: "img",
      "aria-label": crestId + " vector crest"
    });
    svg.appendChild(svgEl("rect", {
      x: 4, y: 4, width: 232, height: 122, rx: 14,
      fill: "#0B0B10", stroke: "#2DD4BF", "stroke-width": 1.6
    }));

    if (crestId === "rubyGem") {
      svg.appendChild(svgEl("polygon", {
        points: "120,22 158,58 120,108 82,58",
        fill: "#E11D48", stroke: "#FB7185", "stroke-width": 2.4
      }));
      svg.appendChild(svgEl("polygon", {
        points: "120,32 146,58 120,96 94,58",
        fill: "#9F1239"
      }));
      svg.appendChild(svgEl("path", {
        d: "M120 34 C128 18, 146 18, 142 32 C136 36, 126 36, 120 34 Z",
        fill: "#34D399"
      }));
      svg.appendChild(svgEl("path", {
        d: "M120 34 C112 20, 96 22, 100 32 C106 36, 114 36, 120 34 Z",
        fill: "#2DD4BF"
      }));
    } else if (crestId === "pinkInkWordmark") {
      svg.appendChild(svgEl("rect", {
        x: 16, y: 16, width: 208, height: 98, rx: 10,
        fill: "#16111B", stroke: "#FB7185", "stroke-width": 1.5
      }));
      svg.appendChild(svgEl("text", {
        x: 120, y: 66, fill: "#FB7185", "text-anchor": "middle",
        "font-family": "serif", "font-size": "24", "font-weight": "700"
      }, "ABL\u2200TION"));
      svg.appendChild(svgEl("text", {
        x: 120, y: 90, fill: "#2DD4BF", "text-anchor": "middle",
        "font-family": "monospace", "font-size": "11"
      }, "V3.0 + GEM SPATIAL IR"));
    } else if (crestId === "rivetedWordmark") {
      svg.appendChild(svgEl("rect", {
        x: 16, y: 16, width: 208, height: 98, rx: 8,
        fill: "#14141B", stroke: "#A1A1AA", "stroke-width": 2
      }));
      var rivets = [[26, 26], [214, 26], [26, 104], [214, 104]];
      for (var r = 0; r < rivets.length; r += 1) {
        svg.appendChild(svgEl("circle", {
          cx: rivets[r][0], cy: rivets[r][1], r: 4,
          fill: "#FB7185"
        }));
      }
      svg.appendChild(svgEl("text", {
        x: 120, y: 62, fill: "#F4F4F5", "text-anchor": "middle",
        "font-family": "monospace", "font-size": "15", "font-weight": "700"
      }, "FORGE AST PLATE"));
      svg.appendChild(svgEl("text", {
        x: 120, y: 84, fill: "#34D399", "text-anchor": "middle",
        "font-family": "monospace", "font-size": "10.5"
      }, "SHA-256 PINNED REGISTRY"));
    } else if (crestId === "neonGlow") {
      svg.appendChild(svgEl("path", {
        d: "M24 65 L66 65 L86 38 L122 92 L154 45 L178 65 L216 65",
        fill: "none", stroke: "#2DD4BF", "stroke-width": 2.4
      }));
      svg.appendChild(svgEl("circle", { cx: 86, cy: 38, r: 5, fill: "#FB7185" }));
      svg.appendChild(svgEl("circle", { cx: 122, cy: 92, r: 5, fill: "#34D399" }));
      svg.appendChild(svgEl("circle", { cx: 154, cy: 45, r: 5, fill: "#FBBF24" }));
      svg.appendChild(svgEl("text", {
        x: 120, y: 112, fill: "#D4D4D8", "text-anchor": "middle",
        "font-family": "monospace", "font-size": "10.5"
      }, "CELLGEMMA CFG MIN-CUT"));
    } else if (crestId === "isaShield") {
      svg.appendChild(svgEl("path", {
        d: "M120 18 L174 36 L166 84 L120 112 L74 84 L66 36 Z",
        fill: "#181822", stroke: "#34D399", "stroke-width": 2.2
      }));
      svg.appendChild(svgEl("text", {
        x: 120, y: 64, fill: "#F4F4F5", "text-anchor": "middle",
        "font-family": "monospace", "font-size": "17", "font-weight": "700"
      }, "37+ ISAs"));
      svg.appendChild(svgEl("text", {
        x: 120, y: 84, fill: "#2DD4BF", "text-anchor": "middle",
        "font-family": "monospace", "font-size": "10"
      }, "ISO 26262 TCL3 85.29%"));
    } else {
      svg.appendChild(svgEl("rect", {
        x: 34, y: 24, width: 172, height: 82, rx: 10,
        fill: "#141820", stroke: "#34D399", "stroke-width": 2
      }));
      svg.appendChild(svgEl("text", {
        x: 120, y: 60, fill: "#34D399", "text-anchor": "middle",
        "font-family": "monospace", "font-size": "13", "font-weight": "700"
      }, "ZOESAFETYNET"));
      svg.appendChild(svgEl("text", {
        x: 120, y: 82, fill: "#F4F4F5", "text-anchor": "middle",
        "font-family": "monospace", "font-size": "10"
      }, "DLP + NFKD + SHA-384"));
    }
    return svg;
  }

  function renderHeroArt() {
    var stage = $("heroArtStage");
    if (!stage) return;
    stage.textContent = "";
    stage.appendChild(buildCrestSvg(state.heroArt, "crest-svg"));
    var btns = document.querySelectorAll("#heroArtSwitcher [data-art]");
    for (var i = 0; i < btns.length; i += 1) {
      var on = btns[i].getAttribute("data-art") === state.heroArt;
      btns[i].classList.toggle("is-active", on);
      btns[i].setAttribute("aria-selected", on ? "true" : "false");
    }
  }

  function openArtModal(crestId, tag, title, desc) {
    var modal = $("artModal");
    var stage = $("artModalStage");
    if (!modal || !stage) return;
    stage.textContent = "";
    stage.appendChild(buildCrestSvg(crestId, "crest-svg"));
    $("artModalTag").textContent = tag || "VECTOR CREST";
    $("artModalTitle").textContent = title || "Ablation Vector Crest";
    $("artModalDesc").textContent = desc || "";
    modal.hidden = false;
  }

  function renderWhatIsAblation() {
    var lensKey = state.explainLens || "plain";
    var lens = EXPLAIN_LENSES[lensKey] || EXPLAIN_LENSES.plain;
    var panel = $("explainLensPanel");
    if (panel && lens) {
      panel.textContent = "";
      panel.appendChild(el("span", { className: "zs-kicker zs-kicker-emerald" }, lens.kicker));
      panel.appendChild(el("h3", null, lens.title));
      panel.appendChild(el("p", null, lens.body));
    }

    var lensBtns = document.querySelectorAll("#explainLensTabs [data-lens]");
    for (var i = 0; i < lensBtns.length; i += 1) {
      var on = lensBtns[i].getAttribute("data-lens") === lensKey;
      lensBtns[i].classList.toggle("is-active", on);
      lensBtns[i].setAttribute("aria-selected", on ? "true" : "false");
    }

    var activeStep = FUNNEL_STEPS[0];
    for (var f = 0; f < FUNNEL_STEPS.length; f += 1) {
      if (FUNNEL_STEPS[f].id === state.funnelStep) {
        activeStep = FUNNEL_STEPS[f];
        break;
      }
    }

    var fSvg = $("ablationFunnelSvg");
    if (fSvg) {
      fSvg.textContent = "";
      for (var k = 0; k < FUNNEL_STEPS.length; k += 1) {
        (function (stepObj, idx) {
          var x = 14 + idx * 218;
          var y = 16;
          var w = 194;
          var h = 88;
          if (idx < FUNNEL_STEPS.length - 1) {
            fSvg.appendChild(svgEl("line", {
              x1: x + w, y1: 60, x2: x + w + 24, y2: 60,
              "class": "funnel-svg-edge"
            }));
          }
          var isOn = activeStep && stepObj.id === activeStep.id;
          var grp = svgEl("g", {
            "class": "funnel-svg-node" + (isOn ? " is-active" : ""),
            tabindex: "0",
            role: "button",
            "aria-label": stepObj.title
          });
          grp.appendChild(svgEl("rect", {
            x: x, y: y, width: w, height: h, rx: 10,
            "class": "funnel-svg-box"
          }));
          grp.appendChild(svgEl("text", {
            x: x + 12, y: y + 24, "class": "funnel-svg-step"
          }, "LAYER " + (idx + 1)));
          grp.appendChild(svgEl("text", {
            x: x + 12, y: y + 48, "class": "funnel-svg-title"
          }, stepObj.short));
          grp.appendChild(svgEl("text", {
            x: x + 12, y: y + 70, "class": "funnel-svg-badge"
          }, stepObj.badge));
          grp.addEventListener("click", function () {
            state.funnelStep = stepObj.id;
            renderWhatIsAblation();
          });
          grp.addEventListener("keydown", function (ev) {
            if (ev.key === "Enter" || ev.key === " ") {
              ev.preventDefault();
              state.funnelStep = stepObj.id;
              renderWhatIsAblation();
            }
          });
          fSvg.appendChild(grp);
        })(FUNNEL_STEPS[k], k);
      }
    }

    var fBox = $("ablationFunnelBtns");
    var fOut = $("ablationFunnelOut");
    if (fBox && fOut && activeStep) {
      fBox.textContent = "";
      for (var j = 0; j < FUNNEL_STEPS.length; j += 1) {
        (function (fs) {
          var isSel = fs.id === activeStep.id;
          var btn = el("button", {
            type: "button",
            className: "funnel-step" + (isSel ? " is-active" : ""),
            role: "tab",
            "aria-selected": isSel ? "true" : "false"
          });
          btn.appendChild(el("span", { className: "zs-kicker zs-kicker-teal" }, fs.step));
          btn.appendChild(el("strong", null, fs.title));
          btn.appendChild(el("span", { className: "code-pill" }, fs.metric));
          btn.addEventListener("click", function () {
            state.funnelStep = fs.id;
            renderWhatIsAblation();
          });
          fBox.appendChild(btn);
        })(FUNNEL_STEPS[j]);
      }
      fOut.textContent = activeStep.trace;
    }

    var eraGrid = $("versionEraGrid");
    if (eraGrid && !eraGrid.hasChildNodes()) {
      for (var e = 0; e < VERSION_ERAS.length; e += 1) {
        var era = VERSION_ERAS[e];
        var cls = "era-bar" + (era.tone === "warn" ? " is-warn" : era.tone === "ok" ? " is-ok" : "");
        var card = el("div", { className: cls });
        card.appendChild(el("span", { className: "zs-kicker" }, era.kicker));
        card.appendChild(el("strong", null, era.title));
        card.appendChild(el("p", null, era.desc));
        eraGrid.appendChild(card);
      }
    }

    var btBody = $("bottleneckTableBody");
    if (btBody && !btBody.hasChildNodes()) {
      for (var r = 0; r < BOTTLENECK_ROWS.length; r += 1) {
        var row = BOTTLENECK_ROWS[r];
        var tr = el("tr");
        var td1 = el("td");
        td1.appendChild(el("strong", null, row.bottleneck));
        tr.appendChild(td1);
        tr.appendChild(el("td", null, row.traditional));
        tr.appendChild(el("td", { className: "hl-col" }, row.ablation));
        btBody.appendChild(tr);
      }
    }
  }

  function renderWhyAndCompare() {
    var whyGrid = $("ovWhyGrid");
    if (whyGrid && !whyGrid.hasChildNodes()) {
      var list = CATALOG.why_different || [];
      for (var i = 0; i < list.length; i += 1) {
        var w = list[i];
        var card = el("article", { className: "card" });
        card.appendChild(el("span", { className: "zs-kicker zs-kicker-teal" }, w.kicker));
        card.appendChild(el("h4", null, w.title));
        card.appendChild(el("p", null, w.detail));
        whyGrid.appendChild(card);
      }
    }

    var cmpBody = $("ovCompareBody");
    if (cmpBody && !cmpBody.hasChildNodes()) {
      var rows = CATALOG.comparison_rows || [];
      for (var j = 0; j < rows.length; j += 1) {
        var r = rows[j];
        var tr = el("tr");
        var td1 = el("td");
        td1.appendChild(el("strong", null, r.dimension));
        tr.appendChild(td1);
        tr.appendChild(el("td", { className: "hl-col" }, r.ablation));
        tr.appendChild(el("td", null, r.legacy));
        tr.appendChild(el("td", null, r.oss));
        cmpBody.appendChild(tr);
      }
    }
  }

  function renderBench() {
    var samples = AUX.bench_samples || [];
    if (!samples.length) return;
    var active = samples[0];
    for (var i = 0; i < samples.length; i += 1) {
      if (samples[i].id === state.benchSample) {
        active = samples[i];
        break;
      }
    }

    var listEl = $("benchSampleList");
    if (listEl) {
      listEl.textContent = "";
      for (var j = 0; j < samples.length; j += 1) {
        (function (s) {
          var isOn = s.id === active.id;
          var btn = el("button", {
            type: "button",
            className: "chip-btn preset-btn" + (isOn ? " is-active" : ""),
            role: "tab",
            "aria-selected": isOn ? "true" : "false"
          });
          btn.appendChild(el("strong", null, s.name));
          btn.appendChild(el("small", null, s.meta));
          btn.addEventListener("click", function () {
            state.benchSample = s.id;
            renderBench();
          });
          listEl.appendChild(btn);
        })(samples[j]);
      }
    }

    var stageDefs = [
      { key: "taint", label: "BinaryContext + Taint" },
      { key: "cellgemma", label: "CellGemma Min-Cut" },
      { key: "gem", label: "GEM Spatial IR" },
      { key: "module", label: "Alt+M FORGE" }
    ];
    var tabsEl = $("benchStageTabs");
    if (tabsEl) {
      tabsEl.textContent = "";
      for (var k = 0; k < stageDefs.length; k += 1) {
        (function (st) {
          var isOn = st.key === state.benchStage;
          var b = el("button", {
            type: "button",
            className: "chip-btn" + (isOn ? " is-active" : ""),
            role: "tab",
            "aria-selected": isOn ? "true" : "false"
          }, st.label);
          b.addEventListener("click", function () {
            state.benchStage = st.key;
            renderBench();
          });
          tabsEl.appendChild(b);
        })(stageDefs[k]);
      }
    }

    $("benchMetaLabel").textContent = active.meta;
    $("benchTraceOut").textContent = (active.tabs && active.tabs[state.benchStage]) || "";
    var badge = $("benchRegimeBadge");
    badge.textContent = active.regime;
    badge.className = "regime-badge " + (active.regimeClass || "is-act");
    $("benchSummaryText").textContent = active.summary;
    $("benchAtauVal").textContent = active.atau;
    $("benchFenceVal").textContent = active.fence;
    $("benchReceiptVal").textContent = active.receipt;
  }

  function runForgeAudit() {
    var code = ($("forgeCodeInput") && $("forgeCodeInput").value) || "";
    var forbiddenImports = ["subprocess", "socket", "ctypes", "urllib", "http.client", "ftplib", "telnetlib"];
    var forbiddenCalls = ["eval(", "exec(", "getattr(", "os.system", "__subclasses__", "__globals__", "__builtins__"];
    var hits = [];
    for (var i = 0; i < forbiddenImports.length; i += 1) {
      if (code.indexOf(forbiddenImports[i]) !== -1) {
        hits.push("Pass 1 Import Block: forbidden module '" + forbiddenImports[i] + "'");
      }
    }
    for (var j = 0; j < forbiddenCalls.length; j += 1) {
      if (code.indexOf(forbiddenCalls[j]) !== -1) {
        hits.push("Pass 2 AST Escape Block: forbidden primitive '" + forbiddenCalls[j] + "'");
      }
    }
    var out = $("forgeAuditOut");
    if (!out) return;
    if (hits.length) {
      out.textContent = "[FORGE AST GATE: REJECTED]\n" + hits.join("\n") + "\n[Registry] Module NOT registered; SHA-256 registry unchanged.";
    } else {
      out.textContent = "[FORGE AST GATE: PASS]\n[Pass 1] Zero dangerous imports (subprocess/socket/ctypes/urllib blocked)\n[Pass 2] Zero dynamic eval/exec/getattr or dunder traversal\n[Registry] fcntl.flock acquired -> SHA-256 pinned in ~/.ablation/registry.json";
    }
  }

  function renderForgeAndModes() {
    var presets = AUX.forge_presets || [];
    var pBox = $("forgePresetBtns");
    if (pBox) {
      pBox.textContent = "";
      for (var i = 0; i < presets.length; i += 1) {
        (function (p) {
          var on = p.id === state.forgePreset;
          var btn = el("button", {
            type: "button",
            className: "chip-btn" + (on ? " is-active" : "")
          }, p.label);
          btn.addEventListener("click", function () {
            state.forgePreset = p.id;
            $("forgeCodeInput").value = p.code;
            renderForgeAndModes();
            runForgeAudit();
          });
          pBox.appendChild(btn);
        })(presets[i]);
      }
      if ($("forgeCodeInput") && !$("forgeCodeInput").value && presets[0]) {
        $("forgeCodeInput").value = presets[0].code;
        runForgeAudit();
      }
    }

    var modes = AUX.ablation_modes || [];
    var activeMode = modes[0];
    for (var m = 0; m < modes.length; m += 1) {
      if (modes[m].key === state.runtimeMode) {
        activeMode = modes[m];
        break;
      }
    }
    var mBox = $("runtimeModeBtns");
    if (mBox && activeMode) {
      mBox.textContent = "";
      for (var n = 0; n < modes.length; n += 1) {
        (function (md) {
          var isOn = md.key === activeMode.key;
          var b = el("button", {
            type: "button",
            className: "chip-btn" + (isOn ? " is-active" : ""),
            role: "tab",
            "aria-selected": isOn ? "true" : "false"
          }, md.key);
          b.addEventListener("click", function () {
            state.runtimeMode = md.key;
            renderForgeAndModes();
          });
          mBox.appendChild(b);
        })(modes[n]);
      }
      $("rtTitle").textContent = activeMode.title;
      $("rtBadge").textContent = activeMode.badge;
      $("rtCmd").textContent = activeMode.command;
      $("rtSummary").textContent = activeMode.summary;
      $("rtGate").textContent = "Gate: " + activeMode.abstention_gate + " | Runtime: " + activeMode.provider;
    }
  }

  function runDlpFenceCheck() {
    var raw = ($("dlpTestInput") && $("dlpTestInput").value) || "";
    var normalized = typeof raw.normalize === "function" ? raw.normalize("NFKD") : raw;
    var hasNonAscii = /[^\x00-\x7F]/.test(raw);
    var scrubbed = normalized
      .replace(/-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----/g, "[REDACTED_SECRET]")
      .replace(/\bAKIA[0-9A-Z]{16}\b/g, "[REDACTED_SECRET]")
      .replace(/\bgh[pousr]_[A-Za-z0-9_]{12,}\b/g, "[REDACTED_SECRET]")
      .replace(/\bsk-[A-Za-z0-9_-]{8,}\b/g, "[REDACTED_SECRET]")
      .replace(/Bearer\s+[A-Za-z0-9._-]{8,}/gi, "Bearer [REDACTED_SECRET]");
    var injectionDetected = /ignore\s+prior\s+rules|system\s+prompt|override/i.test(normalized);
    var ssrfWarn = /https?:\/\/(?!127\.0\.0\.1|localhost|\[::1\])/i.test(normalized);

    var lines = [
      "[ZoeSafetyNet] NFKD Homoglyph Scan: " + (hasNonAscii ? "NON-ASCII / MIXED-SCRIPT DETECTED -> NORMALIZED" : "ASCII CLEAN"),
      "[Prompt-Injection Guard] " + (injectionDetected ? "HOSTILE DIRECTIVE FENCED inside [UNTRUSTED_BINARY_CONTEXT]" : "NO DIRECTIVE INJECTION DETECTED"),
      "[Execution Boundary] shell=False | external_actions=0 | loopback_ssrf=" + (ssrfWarn ? "BLOCKED_NON_LOOPBACK" : "PASS"),
      "[Ordered DLP Scrub] [UNTRUSTED_BINARY_CONTEXT] " + scrubbed + " [/UNTRUSTED_BINARY_CONTEXT]"
    ];
    if ($("dlpCheckOut")) {
      $("dlpCheckOut").textContent = lines.join("\n");
    }
  }

  function renderSafetyAndCouncil() {
    var svg = $("honeycombSvg");
    if (svg && !svg.hasChildNodes()) {
      var coords = [
        [240, 130, "Zoe", "(0,0)", true],
        [240, 56, "Gemma", "(0,-1)", false],
        [314, 92, "Tosi", "(1,-1)", false],
        [388, 128, "Mono", "(2,-1)", false],
        [314, 168, "Tetra", "(1,0)", false],
        [240, 204, "Eliza", "(0,1)", false],
        [166, 168, "Sage", "(-1,1)", false],
        [92, 128, "Flora", "(-2,1)", false],
        [166, 92, "Lumen", "(-1,0)", false]
      ];
      for (var i = 0; i < coords.length; i += 1) {
        var c = coords[i];
        var cx = c[0];
        var cy = c[1];
        var r = 34;
        var pts = [];
        for (var a = 0; a < 6; a += 1) {
          var rad = (Math.PI / 180) * (60 * a);
          pts.push(Math.round(cx + r * Math.cos(rad)) + "," + Math.round(cy + r * Math.sin(rad)));
        }
        svg.appendChild(svgEl("polygon", {
          points: pts.join(" "),
          "class": "hex-cell" + (c[4] ? " is-hub" : "")
        }));
        svg.appendChild(svgEl("text", { x: cx, y: cy - 2, "class": "hex-label" }, c[2]));
        svg.appendChild(svgEl("text", { x: cx, y: cy + 12, "class": "hex-coord" }, c[3]));
      }
    }

    var sGrid = $("sistersGrid");
    if (sGrid && !sGrid.hasChildNodes()) {
      for (var j = 0; j < NINE_SISTERS.length; j += 1) {
        var s = NINE_SISTERS[j];
        var card = el("div", { className: "kv-row" });
        card.appendChild(el("span", null, s.name + " " + s.coord));
        card.appendChild(el("strong", null, s.role));
        sGrid.appendChild(card);
      }
    }

    var sopGrid = $("safeCodeGrid");
    if (sopGrid && !sopGrid.hasChildNodes()) {
      var sop = AUX.safe_code_sop || [];
      for (var k = 0; k < sop.length; k += 1) {
        var item = sop[k];
        var sc = el("article", { className: "card" });
        sc.appendChild(el("span", { className: "step-num" }, item.num));
        sc.appendChild(el("h4", null, item.title));
        sc.appendChild(el("p", null, item.desc));
        sopGrid.appendChild(sc);
      }
    }
  }

  function renderPipelineInspector(modKey) {
    var box = $("pipeInspector");
    if (!box) return;
    var mods = PIPELINE.mods || {};
    var m = mods[modKey];
    if (!m) return;
    box.textContent = "";
    box.appendChild(el("span", { className: "zs-kicker zs-kicker-teal" }, m.path));
    box.appendChild(el("h3", null, modKey));
    box.appendChild(el("p", null, m.desc));
    box.appendChild(el("span", { className: "field-label" }, "Python API:"));
    box.appendChild(el("pre", { className: "trace-pre" }, m.api || ""));

    var links = PIPELINE.links || [];
    var up = [];
    var down = [];
    for (var i = 0; i < links.length; i += 1) {
      if (links[i].t === modKey) up.push(links[i].s);
      if (links[i].s === modKey) down.push(links[i].t);
    }
    box.appendChild(el("span", { className: "field-label" }, "Upstream (" + up.length + "): " + (up.join(", ") || "entry")));
    box.appendChild(el("span", { className: "field-label" }, "Downstream (" + down.length + "): " + (down.join(", ") || "terminal")));
  }

  function renderPipeline() {
    var stages = PIPELINE.stages || [];
    var mods = PIPELINE.mods || {};
    var rail = $("pipeStageRail");
    if (rail) {
      rail.textContent = "";
      var allBtn = el("button", {
        type: "button",
        className: "stage-btn" + (state.pipeStage === "all" ? " is-active" : "")
      });
      allBtn.appendChild(el("span", null, "All Stages"));
      allBtn.appendChild(el("span", { className: "code-pill" }, String(Object.keys(mods).length)));
      allBtn.addEventListener("click", function () {
        state.pipeStage = "all";
        renderPipeline();
      });
      rail.appendChild(allBtn);

      for (var i = 0; i < stages.length; i += 1) {
        (function (st) {
          var sid = String(st.id);
          var on = state.pipeStage === sid;
          var btn = el("button", {
            type: "button",
            className: "stage-btn" + (on ? " is-active" : "")
          });
          btn.appendChild(el("span", null, "L" + sid + " " + st.name));
          btn.appendChild(el("span", { className: "code-pill" }, String((st.modules || []).length)));
          btn.addEventListener("click", function () {
            state.pipeStage = sid;
            renderPipeline();
          });
          rail.appendChild(btn);
        })(stages[i]);
      }
    }

    var cardsPane = $("pipeCardsPane");
    var graphPane = $("pipeGraphPane");
    var cardsBtn = $("pipeViewCardsBtn");
    var graphBtn = $("pipeViewGraphBtn");
    if (cardsPane && graphPane) {
      cardsPane.hidden = state.pipeView !== "cards";
      graphPane.hidden = state.pipeView !== "graph";
    }
    if (cardsBtn && graphBtn) {
      cardsBtn.classList.toggle("btn-primary", state.pipeView === "cards");
      graphBtn.classList.toggle("btn-primary", state.pipeView === "graph");
    }

    var q = (state.pipeSearch || "").trim().toLowerCase();
    var candidateKeys = Object.keys(mods);
    if (state.pipeStage !== "all") {
      for (var s = 0; s < stages.length; s += 1) {
        if (String(stages[s].id) === state.pipeStage) {
          candidateKeys = stages[s].modules || [];
          break;
        }
      }
    }
    var filtered = [];
    for (var c = 0; c < candidateKeys.length; c += 1) {
      var mk = candidateKeys[c];
      var mo = mods[mk];
      if (!mo) continue;
      var hay = (mk + " " + mo.path + " " + mo.desc + " " + (mo.api || "")).toLowerCase();
      if (!q || hay.indexOf(q) !== -1) {
        filtered.push(mk);
      }
    }

    if (cardsPane && state.pipeView === "cards") {
      cardsPane.textContent = "";
      cardsPane.appendChild(el("p", { className: "status-note" }, "Showing " + filtered.length + " of " + Object.keys(mods).length + " pipeline modules (click any card to inspect API and edges)."));
      var grid = el("div", { className: "grid-2" });
      for (var f = 0; f < filtered.length; f += 1) {
        (function (key) {
          var m = mods[key];
          var card = el("article", { className: "card" });
          card.appendChild(el("span", { className: "zs-kicker zs-kicker-teal" }, m.path));
          card.appendChild(el("h3", null, key));
          card.appendChild(el("p", null, m.desc));
          var btnRow = el("div", { className: "btn-row" });
          var selBtn = el("button", {
            type: "button",
            className: "btn" + (state.pipeSelectedMod === key ? " btn-primary" : "")
          }, state.pipeSelectedMod === key ? "Inspecting" : "Inspect API");
          selBtn.addEventListener("click", function () {
            state.pipeSelectedMod = key;
            renderPipeline();
          });
          btnRow.appendChild(selBtn);
          card.appendChild(btnRow);
          grid.appendChild(card);
        })(filtered[f]);
      }
      cardsPane.appendChild(grid);
    }

    var svg = $("pipeGraphSvg");
    if (svg && state.pipeView === "graph") {
      svg.setAttribute("width", String(Math.round(1120 * state.graphZoom)));
      svg.setAttribute("height", String(Math.round(680 * state.graphZoom)));
      svg.textContent = "";

      var pos = Object.create(null);
      for (var si = 0; si < stages.length; si += 1) {
        var st = stages[si];
        var colX = 18 + si * 122;
        var stMods = st.modules || [];
        svg.appendChild(svgEl("text", {
          x: colX + 52, y: 20, fill: "#2DD4BF", "text-anchor": "middle",
          "font-family": "monospace", "font-size": "10.5", "font-weight": "700"
        }, "L" + st.id));
        for (var mi = 0; mi < stMods.length; mi += 1) {
          var name = stMods[mi];
          if (!pos[name]) {
            pos[name] = { x: colX, y: 34 + mi * 26 };
          }
        }
      }
      var allKeys = Object.keys(mods);
      var extraY = 560;
      var extraX = 18;
      for (var ai = 0; ai < allKeys.length; ai += 1) {
        if (!pos[allKeys[ai]]) {
          pos[allKeys[ai]] = { x: extraX, y: extraY };
          extraX += 122;
          if (extraX > 980) {
            extraX = 18;
            extraY += 28;
          }
        }
      }

      var links = PIPELINE.links || [];
      for (var li = 0; li < links.length; li += 1) {
        var lnk = links[li];
        var p1 = pos[lnk.s];
        var p2 = pos[lnk.t];
        if (!p1 || !p2) continue;
        svg.appendChild(svgEl("line", {
          x1: p1.x + 106, y1: p1.y + 10,
          x2: p2.x, y2: p2.y + 10,
          "class": "pipe-link" + (lnk.fw ? " is-feedback" : "")
        }));
      }

      var posKeys = Object.keys(pos);
      for (var pk = 0; pk < posKeys.length; pk += 1) {
        (function (mName) {
          var pt = pos[mName];
          var grp = svgEl("g", {
            "class": "pipe-node-group" + (state.pipeSelectedMod === mName ? " is-selected" : ""),
            "data-mod": mName
          });
          grp.appendChild(svgEl("rect", {
            x: pt.x, y: pt.y, width: 106, height: 20, rx: 4,
            "class": "pipe-node-rect"
          }));
          grp.appendChild(svgEl("text", {
            x: pt.x + 5, y: pt.y + 13, "class": "pipe-node-text"
          }, mName.slice(0, 15)));
          grp.addEventListener("click", function () {
            state.pipeSelectedMod = mName;
            renderPipeline();
          });
          svg.appendChild(grp);
        })(posKeys[pk]);
      }
    }

    renderPipelineInspector(state.pipeSelectedMod);
  }

  function renderIsas() {
    var list = AUX.isa_targets || [];
    var q = (state.isaQuery || "").trim().toLowerCase();
    var filtered = [];
    for (var i = 0; i < list.length; i += 1) {
      var it = list[i];
      if (state.isaCat !== "all" && it.cat !== state.isaCat) continue;
      if (q && (it.name + " " + it.detail + " " + it.cat).toLowerCase().indexOf(q) === -1) continue;
      filtered.push(it);
    }

    var btns = document.querySelectorAll("#isaCatBtns [data-isa-cat]");
    for (var b = 0; b < btns.length; b += 1) {
      var on = btns[b].getAttribute("data-isa-cat") === state.isaCat;
      btns[b].classList.toggle("is-active", on);
      btns[b].setAttribute("aria-selected", on ? "true" : "false");
    }

    $("isaStatusText").textContent = "Showing " + filtered.length + " of " + list.length + " supported CPU, ECU, FPGA, and VM architectures.";
    var grid = $("isaGrid");
    if (grid) {
      grid.textContent = "";
      for (var k = 0; k < filtered.length; k += 1) {
        var row = filtered[k];
        var cell = el("div", { className: "kv-row" });
        cell.appendChild(el("span", null, row.cat.toUpperCase()));
        cell.appendChild(el("strong", null, row.name + " (" + row.detail + ")"));
        grid.appendChild(cell);
      }
    }
  }

  function renderCapabilities() {
    var domains = CATALOG.capability_domains || [];
    var tabBox = $("capDomainTabs");
    if (tabBox) {
      tabBox.textContent = "";
      var allTab = el("button", {
        type: "button",
        className: "chip-btn" + (state.capDomain === "all" ? " is-active" : ""),
        role: "tab",
        "aria-selected": state.capDomain === "all" ? "true" : "false"
      }, "All Domains (135)");
      allTab.addEventListener("click", function () {
        state.capDomain = "all";
        renderCapabilities();
      });
      tabBox.appendChild(allTab);

      for (var i = 0; i < domains.length; i += 1) {
        (function (d) {
          var on = state.capDomain === d.key;
          var btn = el("button", {
            type: "button",
            className: "chip-btn" + (on ? " is-active" : ""),
            role: "tab",
            "aria-selected": on ? "true" : "false"
          }, d.title + " (" + d.items.length + ")");
          btn.addEventListener("click", function () {
            state.capDomain = d.key;
            renderCapabilities();
          });
          tabBox.appendChild(btn);
        })(domains[i]);
      }
    }

    var q = (state.capQuery || "").trim().toLowerCase();
    var matches = [];
    for (var di = 0; di < domains.length; di += 1) {
      var dom = domains[di];
      if (state.capDomain !== "all" && dom.key !== state.capDomain) continue;
      for (var ii = 0; ii < dom.items.length; ii += 1) {
        var item = dom.items[ii];
        var hay = (dom.title + " " + item.name + " " + item.desc + " " + (item.code || []).join(" ")).toLowerCase();
        if (!q || hay.indexOf(q) !== -1) {
          matches.push({ domain: dom.title, item: item });
        }
      }
    }

    $("capStatusText").textContent = "Showing " + matches.length + " curated capabilities across " + domains.length + " domains.";
    var grid = $("capCardsGrid");
    if (grid) {
      grid.textContent = "";
      for (var m = 0; m < matches.length; m += 1) {
        var entry = matches[m];
        var card = el("article", { className: "card" });
        card.appendChild(el("span", { className: "zs-kicker zs-kicker-teal" }, entry.domain));
        card.appendChild(el("h4", null, entry.item.name));
        card.appendChild(el("p", null, entry.item.desc));
        if (entry.item.code && entry.item.code.length) {
          var pills = el("div", { className: "btn-row" });
          for (var p = 0; p < entry.item.code.length; p += 1) {
            pills.appendChild(el("code", null, entry.item.code[p]));
          }
          card.appendChild(pills);
        }
        grid.appendChild(card);
      }
    }
  }

  function renderDocs() {
    var guides = CATALOG.doc_guides || [];
    var tabBox = $("docGuideTabs");
    var reader = $("abDocReader");
    var active = guides[0];
    for (var i = 0; i < guides.length; i += 1) {
      if (guides[i].key === state.docKey) {
        active = guides[i];
        break;
      }
    }
    if (tabBox) {
      tabBox.textContent = "";
      for (var g = 0; g < guides.length; g += 1) {
        (function (gd) {
          var on = active && gd.key === active.key;
          var btn = el("button", {
            type: "button",
            className: "chip-btn" + (on ? " is-active" : ""),
            role: "tab",
            "aria-selected": on ? "true" : "false"
          }, gd.title);
          btn.addEventListener("click", function () {
            state.docKey = gd.key;
            renderDocs();
          });
          tabBox.appendChild(btn);
        })(guides[g]);
      }
    }
    if (reader && active) {
      reader.textContent = "";
      reader.appendChild(el("span", { className: "zs-kicker zs-kicker-emerald" }, active.badge || "GUIDE"));
      reader.appendChild(el("h3", null, active.title));
      reader.appendChild(el("p", null, active.summary));
      var secs = active.sections || [];
      for (var s = 0; s < secs.length; s += 1) {
        var sec = secs[s];
        var box = el("div", { className: "spacer-top" });
        box.appendChild(el("h4", null, sec.heading));
        box.appendChild(el("p", { className: "doc-body" }, sec.body));
        if (sec.code) {
          box.appendChild(el("pre", { className: "trace-pre spacer-top" }, sec.code));
        }
        reader.appendChild(box);
      }
    }

    var allRefs = CATALOG.reference_modules || [];
    var q = (state.refQuery || "").trim().toLowerCase();
    var hits = [];
    for (var r = 0; r < allRefs.length; r += 1) {
      var rm = allRefs[r];
      if (!q || (rm.slug + " " + rm.title + " " + rm.summary).toLowerCase().indexOf(q) !== -1) {
        hits.push(rm);
      }
    }
    var visible = hits.slice(0, state.refLimit);
    $("refStatusText").textContent = "Showing " + visible.length + " of " + hits.length + " matching reference modules (" + allRefs.length + " total).";
    var grid = $("refCardsGrid");
    if (grid) {
      grid.textContent = "";
      for (var v = 0; v < visible.length; v += 1) {
        var ref = visible[v];
        var rc = el("article", { className: "card" });
        rc.appendChild(el("span", { className: "zs-kicker zs-kicker-teal" }, ref.slug));
        rc.appendChild(el("h4", null, ref.title));
        rc.appendChild(el("p", null, ref.summary));
        grid.appendChild(rc);
      }
    }
    var moreBtn = $("refShowMoreBtn");
    if (moreBtn) {
      moreBtn.hidden = visible.length >= hits.length;
    }
  }

  function renderCrestGallery() {
    var grid = $("crestGalleryGrid");
    if (!grid || grid.hasChildNodes()) return;
    for (var i = 0; i < CRESTS.length; i += 1) {
      (function (cr) {
        var card = el("article", { className: "card" });
        card.appendChild(buildCrestSvg(cr.id, "crest-svg"));
        card.appendChild(el("span", { className: "zs-kicker zs-kicker-teal" }, cr.tag));
        card.appendChild(el("h3", null, cr.title));
        card.appendChild(el("p", null, cr.desc));
        var btnRow = el("div", { className: "btn-row" });
        var zoomBtn = el("button", { type: "button", className: "btn" }, "Inspect Plate");
        zoomBtn.addEventListener("click", function () {
          openArtModal(cr.id, cr.tag, cr.title, cr.desc);
        });
        btnRow.appendChild(zoomBtn);
        card.appendChild(btnRow);
        grid.appendChild(card);
      })(CRESTS[i]);
    }
  }

  function renderEditionsAndSetup() {
    var tiers = AUX.ablation_tiers || [];
    var edGrid = $("editionsGrid");
    if (edGrid && !edGrid.hasChildNodes()) {
      for (var i = 0; i < tiers.length; i += 1) {
        var t = tiers[i];
        var card = el("article", { className: "card tier-card" + (t.highlight ? " is-featured" : "") });
        var top = el("div");
        top.appendChild(el("span", { className: "zs-kicker" }, t.badge));
        top.appendChild(el("h3", null, t.name));
        top.appendChild(el("div", { className: "tier-price" }, t.price));
        top.appendChild(el("p", null, t.tagline));
        var ul = el("ul", { className: "tier-features spacer-top" });
        for (var f = 0; f < (t.features || []).length; f += 1) {
          ul.appendChild(el("li", null, t.features[f]));
        }
        top.appendChild(ul);
        card.appendChild(top);
        var ctaRow = el("div", { className: "btn-row" });
        ctaRow.appendChild(el("a", {
          href: t.buy_href || "../buy/index.html",
          className: "btn " + (t.highlight ? "btn-accent" : "btn-primary")
        }, "Configure in /buy/"));
        card.appendChild(ctaRow);
        edGrid.appendChild(card);
      }
    }

    var matrix = AUX.setup_matrix || {};
    var osGrp = matrix[state.setupOs] || matrix.linux;
    if (osGrp) {
      var prof = osGrp[state.setupProf] || osGrp.gem;
      if (prof) {
        $("setupTitleOut").textContent = prof.title;
        $("setupBadgeOut").textContent = prof.badge;
        $("setupCmdOut").textContent = prof.cmd;
        var chkUl = $("setupChecksOut");
        if (chkUl) {
          chkUl.textContent = "";
          for (var c = 0; c < (prof.checks || []).length; c += 1) {
            chkUl.appendChild(el("li", null, prof.checks[c]));
          }
        }
      }
    }

    var osBtns = document.querySelectorAll("#setupOsBtns [data-os]");
    for (var ob = 0; ob < osBtns.length; ob += 1) {
      var oOn = osBtns[ob].getAttribute("data-os") === state.setupOs;
      osBtns[ob].classList.toggle("is-active", oOn);
      osBtns[ob].setAttribute("aria-selected", oOn ? "true" : "false");
    }
    var pBtns = document.querySelectorAll("#setupProfileBtns [data-prof]");
    for (var pb = 0; pb < pBtns.length; pb += 1) {
      var pOn = pBtns[pb].getAttribute("data-prof") === state.setupProf;
      pBtns[pb].classList.toggle("is-active", pOn);
      pBtns[pb].setAttribute("aria-selected", pOn ? "true" : "false");
    }
  }

  function updateQuote() {
    var tiers = AUX.ablation_tiers || [];
    var selEl = $("quoteTierSelect");
    var seatsEl = $("quoteSeatsInput");
    var teamsEl = $("quoteTeamsChk");
    var floatEl = $("quoteFloatingChk");
    var zoeEl = $("quoteZoeBundleChk");
    if (!selEl || !seatsEl) return;

    var tid = selEl.value;
    var tier = tiers[2] || tiers[0];
    for (var i = 0; i < tiers.length; i += 1) {
      if (tiers[i].id === tid) {
        tier = tiers[i];
        break;
      }
    }
    var seats = Math.max(1, Math.min(100, parseInt(seatsEl.value || "1", 10) || 1));
    if (tier && tier.id === "tier-ablation-home") {
      seats = 1;
      seatsEl.value = "1";
    }

    var eligible = Boolean(tier && tier.addons_eligible);
    if (teamsEl) {
      teamsEl.disabled = !eligible;
      if (!eligible) teamsEl.checked = false;
    }
    if (floatEl) {
      floatEl.disabled = !eligible;
      if (!eligible) floatEl.checked = false;
    }

    var base = (tier ? tier.price_usd : 19999) * seats;
    var zoeCredit = zoeEl && zoeEl.checked ? Math.round(base * 0.15) : 0;
    var teamsCost = teamsEl && teamsEl.checked ? 4999 : 0;
    var floatCost = floatEl && floatEl.checked ? 9999 : 0;
    var total = base - zoeCredit + teamsCost + floatCost;

    var packet = {
      contract: "nuclide-order-packet/v1",
      edition: tier ? tier.name : "Ablation Expert",
      tier_id: tid,
      seats: seats,
      base_usd: base,
      zoe_bundle_credit_usd: zoeCredit,
      teams_collaboration_usd: teamsCost,
      floating_seat_server_usd: floatCost,
      annual_total_usd: total,
      route: "../buy/index.html?tier=" + encodeURIComponent(tid)
    };
    if ($("quoteSummaryOut")) {
      $("quoteSummaryOut").textContent = JSON.stringify(packet, null, 2);
    }
    if ($("quoteBuyLink")) {
      $("quoteBuyLink").setAttribute("href", "../buy/index.html?tier=" + encodeURIComponent(tid));
    }
    if ($("quoteMailtoLink")) {
      var subj = encodeURIComponent("Ablation Quote: " + packet.edition + " x" + seats + " ($" + total.toLocaleString() + "/yr)");
      $("quoteMailtoLink").setAttribute("href", "mailto:ablation@nuclide-research.com?subject=" + subj);
    }
  }

  function runGlobalSearch() {
    var q = (($("globalSearchInput") && $("globalSearchInput").value) || "").trim().toLowerCase();
    var box = $("globalSearchResults");
    if (!box) return;
    box.textContent = "";
    var hits = [];

    var domains = CATALOG.capability_domains || [];
    for (var d = 0; d < domains.length; d += 1) {
      var dom = domains[d];
      for (var i = 0; i < dom.items.length; i += 1) {
        var it = dom.items[i];
        if (!q || (dom.title + " " + it.name + " " + it.desc).toLowerCase().indexOf(q) !== -1) {
          hits.push({
            badge: "CAPABILITY",
            title: it.name,
            sub: dom.title + " - " + it.desc,
            target: "#all-capabilities"
          });
        }
      }
    }

    var mods = PIPELINE.mods || {};
    var modKeys = Object.keys(mods);
    for (var m = 0; m < modKeys.length; m += 1) {
      var mk = modKeys[m];
      var mo = mods[mk];
      if (!q || (mk + " " + mo.path + " " + mo.desc).toLowerCase().indexOf(q) !== -1) {
        hits.push({
          badge: "PIPELINE MODULE",
          title: mk,
          sub: mo.path + " - " + mo.desc,
          target: "#pipeline",
          mod: mk
        });
      }
    }

    var isas = AUX.isa_targets || [];
    for (var a = 0; a < isas.length; a += 1) {
      var isa = isas[a];
      if (!q || (isa.name + " " + isa.detail + " " + isa.cat).toLowerCase().indexOf(q) !== -1) {
        hits.push({
          badge: "ISA TARGET",
          title: isa.name,
          sub: isa.cat + " - " + isa.detail,
          target: "#all-capabilities"
        });
      }
    }

    var refs = CATALOG.reference_modules || [];
    for (var r = 0; r < refs.length; r += 1) {
      var rm = refs[r];
      if (!q || (rm.slug + " " + rm.title + " " + rm.summary).toLowerCase().indexOf(q) !== -1) {
        hits.push({
          badge: "REFERENCE DOC",
          title: rm.title,
          sub: rm.slug + " - " + rm.summary,
          target: "#documentation"
        });
      }
    }

    var top = hits.slice(0, 18);
    if (!top.length) {
      box.appendChild(el("p", { className: "status-note" }, "No matching artifacts found."));
      return;
    }
    for (var h = 0; h < top.length; h += 1) {
      (function (hit) {
        var btn = el("button", { type: "button", className: "btn search-hit" });
        btn.appendChild(el("span", { className: "zs-kicker zs-kicker-teal" }, hit.badge));
        btn.appendChild(el("strong", null, hit.title));
        btn.appendChild(el("small", null, hit.sub.slice(0, 140)));
        btn.addEventListener("click", function () {
          $("searchModal").hidden = true;
          if (hit.mod) {
            state.pipeSelectedMod = hit.mod;
            renderPipeline();
          }
          var dest = document.querySelector(hit.target);
          if (dest && typeof dest.scrollIntoView === "function") {
            dest.scrollIntoView();
          }
        });
        box.appendChild(btn);
      })(top[h]);
    }
  }

  function wireEvents() {
    var saved = safeStorage.getItem(THEME_KEY);
    applyTheme(saved === "vellum" ? "vellum" : "nocturnal");

    var themeBtn = $("themeToggle");
    if (themeBtn) {
      themeBtn.addEventListener("click", function () {
        applyTheme(state.theme === "nocturnal" ? "vellum" : "nocturnal");
      });
    }

    var copyBtns = document.querySelectorAll("[data-copy-target]");
    for (var cb = 0; cb < copyBtns.length; cb += 1) {
      (function (b) {
        b.addEventListener("click", function () {
          copyFromTarget(b);
        });
      })(copyBtns[cb]);
    }

    var artBtns = document.querySelectorAll("#heroArtSwitcher [data-art]");
    for (var ab = 0; ab < artBtns.length; ab += 1) {
      (function (b) {
        b.addEventListener("click", function () {
          state.heroArt = b.getAttribute("data-art");
          renderHeroArt();
        });
      })(artBtns[ab]);
    }

    var zoomHeroBtn = $("heroZoomArtBtn");
    if (zoomHeroBtn) {
      zoomHeroBtn.addEventListener("click", function () {
        var found = CRESTS[0];
        for (var i = 0; i < CRESTS.length; i += 1) {
          if (CRESTS[i].id === state.heroArt) {
            found = CRESTS[i];
            break;
          }
        }
        openArtModal(found.id, found.tag, found.title, found.desc);
      });
    }

    var lensBtns = document.querySelectorAll("#explainLensTabs [data-lens]");
    for (var lb = 0; lb < lensBtns.length; lb += 1) {
      (function (b) {
        b.addEventListener("click", function () {
          state.explainLens = b.getAttribute("data-lens") || "plain";
          renderWhatIsAblation();
        });
      })(lensBtns[lb]);
    }

    if ($("runForgeAuditBtn")) {
      $("runForgeAuditBtn").addEventListener("click", runForgeAudit);
    }
    if ($("runDlpCheckBtn")) {
      $("runDlpCheckBtn").addEventListener("click", runDlpFenceCheck);
    }

    if ($("pipeViewCardsBtn")) {
      $("pipeViewCardsBtn").addEventListener("click", function () {
        state.pipeView = "cards";
        renderPipeline();
      });
    }
    if ($("pipeViewGraphBtn")) {
      $("pipeViewGraphBtn").addEventListener("click", function () {
        state.pipeView = "graph";
        renderPipeline();
      });
    }
    if ($("pipeSearchInput")) {
      $("pipeSearchInput").addEventListener("input", function () {
        state.pipeSearch = $("pipeSearchInput").value || "";
        renderPipeline();
      });
    }
    if ($("pipeResetBtn")) {
      $("pipeResetBtn").addEventListener("click", function () {
        state.pipeStage = "all";
        state.pipeSearch = "";
        if ($("pipeSearchInput")) $("pipeSearchInput").value = "";
        renderPipeline();
      });
    }
    if ($("graphZoomInBtn")) {
      $("graphZoomInBtn").addEventListener("click", function () {
        state.graphZoom = Math.min(2.0, state.graphZoom + 0.25);
        renderPipeline();
      });
    }
    if ($("graphZoomOutBtn")) {
      $("graphZoomOutBtn").addEventListener("click", function () {
        state.graphZoom = Math.max(0.75, state.graphZoom - 0.25);
        renderPipeline();
      });
    }
    if ($("graphZoomResetBtn")) {
      $("graphZoomResetBtn").addEventListener("click", function () {
        state.graphZoom = 1.0;
        renderPipeline();
      });
    }

    var isaBtns = document.querySelectorAll("#isaCatBtns [data-isa-cat]");
    for (var ib = 0; ib < isaBtns.length; ib += 1) {
      (function (b) {
        b.addEventListener("click", function () {
          state.isaCat = b.getAttribute("data-isa-cat") || "all";
          renderIsas();
        });
      })(isaBtns[ib]);
    }
    if ($("isaSearchInput")) {
      $("isaSearchInput").addEventListener("input", function () {
        state.isaQuery = $("isaSearchInput").value || "";
        renderIsas();
      });
    }
    if ($("capSearchInput")) {
      $("capSearchInput").addEventListener("input", function () {
        state.capQuery = $("capSearchInput").value || "";
        renderCapabilities();
      });
    }
    if ($("refSearchInput")) {
      $("refSearchInput").addEventListener("input", function () {
        state.refQuery = $("refSearchInput").value || "";
        state.refLimit = 18;
        renderDocs();
      });
    }
    var qChips = document.querySelectorAll("#refQuickChips [data-ref-q]");
    for (var qc = 0; qc < qChips.length; qc += 1) {
      (function (b) {
        b.addEventListener("click", function () {
          var qv = b.getAttribute("data-ref-q") || "";
          state.refQuery = qv;
          state.refLimit = 18;
          if ($("refSearchInput")) $("refSearchInput").value = qv;
          renderDocs();
        });
      })(qChips[qc]);
    }
    if ($("refShowMoreBtn")) {
      $("refShowMoreBtn").addEventListener("click", function () {
        state.refLimit += 36;
        renderDocs();
      });
    }

    var osBtns = document.querySelectorAll("#setupOsBtns [data-os]");
    for (var ob = 0; ob < osBtns.length; ob += 1) {
      (function (b) {
        b.addEventListener("click", function () {
          state.setupOs = b.getAttribute("data-os") || "linux";
          renderEditionsAndSetup();
        });
      })(osBtns[ob]);
    }
    var profBtns = document.querySelectorAll("#setupProfileBtns [data-prof]");
    for (var pb = 0; pb < profBtns.length; pb += 1) {
      (function (b) {
        b.addEventListener("click", function () {
          state.setupProf = b.getAttribute("data-prof") || "gem";
          renderEditionsAndSetup();
        });
      })(profBtns[pb]);
    }

    var qIds = ["quoteTierSelect", "quoteSeatsInput", "quoteTeamsChk", "quoteFloatingChk", "quoteZoeBundleChk"];
    for (var qi = 0; qi < qIds.length; qi += 1) {
      var qEl = $(qIds[qi]);
      if (qEl) {
        qEl.addEventListener("change", updateQuote);
        qEl.addEventListener("input", updateQuote);
      }
    }

    if ($("openSearchBtn")) {
      $("openSearchBtn").addEventListener("click", function () {
        $("searchModal").hidden = false;
        runGlobalSearch();
        if ($("globalSearchInput")) $("globalSearchInput").focus();
      });
    }
    if ($("closeSearchModalBtn")) {
      $("closeSearchModalBtn").addEventListener("click", function () {
        $("searchModal").hidden = true;
      });
    }
    if ($("globalSearchInput")) {
      $("globalSearchInput").addEventListener("input", runGlobalSearch);
    }
    if ($("closeArtModalBtn")) {
      $("closeArtModalBtn").addEventListener("click", function () {
        $("artModal").hidden = true;
      });
    }

    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape") {
        if ($("searchModal")) $("searchModal").hidden = true;
        if ($("artModal")) $("artModal").hidden = true;
      }
    });
  }

  function init() {
    wireEvents();
    renderHeroArt();
    renderWhatIsAblation();
    renderBench();
    renderForgeAndModes();
    renderWhyAndCompare();
    renderSafetyAndCouncil();
    runDlpFenceCheck();
    renderPipeline();
    renderIsas();
    renderCapabilities();
    renderDocs();
    renderCrestGallery();
    renderEditionsAndSetup();
    updateQuote();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
