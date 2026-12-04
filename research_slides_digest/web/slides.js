(function () {
  "use strict";

  var SVG_NS = "http://www.w3.org/2000/svg";
  var manifest = null;
  var activeDeckIndex = 0;
  var activeSlideIndex = 0;
  var revealedCount = 0;
  var bandpassFloor = 0.06;
  var bandpassCeiling = 0.22;
  var activeTrajectoryStep = 0;
  var userLockedAura = false;

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) {
      node.className = className;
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
        node.setAttribute(k, String(attrs[k]));
      }
    }
    if (text !== undefined && text !== null) {
      node.textContent = String(text);
    }
    return node;
  }

  function clearNode(node) {
    while (node && node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function applyTheme(theme) {
    var next = theme === "vellum" ? "vellum" : "nocturnal";
    document.body.setAttribute("data-theme", next);
    var btn = document.getElementById("themeToggleBtn");
    if (btn) {
      btn.textContent = next === "vellum" ? "Theme: Daylight Vellum" : "Theme: Nocturnal";
      btn.setAttribute("aria-pressed", next === "vellum" ? "true" : "false");
    }
  }

  function applyAura(aura) {
    var allowed = ["ruby", "aqua", "gold", "mint", "orchid", "rose"];
    var next = allowed.indexOf(aura) >= 0 ? aura : "ruby";
    document.body.setAttribute("data-aura", next);
    var buttons = document.querySelectorAll("[data-aura-pick]");
    for (var i = 0; i < buttons.length; i += 1) {
      var b = buttons[i];
      var match = b.getAttribute("data-aura-pick") === next;
      b.classList.toggle("is-active", match);
      b.setAttribute("aria-pressed", match ? "true" : "false");
    }
  }

  function bindThemeAndAura() {
    var themeBtn = document.getElementById("themeToggleBtn");
    if (themeBtn) {
      themeBtn.addEventListener("click", function () {
        var cur = document.body.getAttribute("data-theme") || "nocturnal";
        applyTheme(cur === "nocturnal" ? "vellum" : "nocturnal");
      });
    }
    var auraBtns = document.querySelectorAll("[data-aura-pick]");
    for (var i = 0; i < auraBtns.length; i += 1) {
      auraBtns[i].addEventListener("click", function () {
        userLockedAura = true;
        applyAura(this.getAttribute("data-aura-pick"));
      });
    }
  }

  function jumpToDeckSlug(slug) {
    if (!manifest || !manifest.decks) {
      return;
    }
    for (var i = 0; i < manifest.decks.length; i += 1) {
      if (manifest.decks[i].slug === slug || manifest.decks[i].area_id === slug) {
        selectDeck(i);
        return;
      }
    }
  }

  function renderBandpassDiagram(diag, controlsEl, svgHost, statusEl) {
    clearNode(controlsEl);
    clearNode(svgHost);

    var floorDown = el("button", "sd-btn sd-btn-quiet", "Floor -0.02");
    var floorUp = el("button", "sd-btn sd-btn-quiet", "Floor +0.02");
    var ceilDown = el("button", "sd-btn sd-btn-quiet", "Ceiling -0.02");
    var ceilUp = el("button", "sd-btn sd-btn-quiet", "Ceiling +0.02");
    var resetBtn = el("button", "sd-btn sd-btn-ghost", "Reset Window");

    floorDown.type = "button";
    floorUp.type = "button";
    ceilDown.type = "button";
    ceilUp.type = "button";
    resetBtn.type = "button";

    floorDown.addEventListener("click", function () {
      bandpassFloor = Math.max(0.02, Number((bandpassFloor - 0.02).toFixed(2)));
      if (bandpassFloor >= bandpassCeiling) {
        bandpassFloor = Number((bandpassCeiling - 0.02).toFixed(2));
      }
      renderBandpassDiagram(diag, controlsEl, svgHost, statusEl);
    });
    floorUp.addEventListener("click", function () {
      bandpassFloor = Math.min(Number((bandpassCeiling - 0.02).toFixed(2)), Number((bandpassFloor + 0.02).toFixed(2)));
      renderBandpassDiagram(diag, controlsEl, svgHost, statusEl);
    });
    ceilDown.addEventListener("click", function () {
      bandpassCeiling = Math.max(Number((bandpassFloor + 0.02).toFixed(2)), Number((bandpassCeiling - 0.02).toFixed(2)));
      renderBandpassDiagram(diag, controlsEl, svgHost, statusEl);
    });
    ceilUp.addEventListener("click", function () {
      bandpassCeiling = Math.min(0.24, Number((bandpassCeiling + 0.02).toFixed(2)));
      renderBandpassDiagram(diag, controlsEl, svgHost, statusEl);
    });
    resetBtn.addEventListener("click", function () {
      bandpassFloor = Number(diag.floor_default || 0.06);
      bandpassCeiling = Number(diag.ceiling_default || 0.22);
      renderBandpassDiagram(diag, controlsEl, svgHost, statusEl);
    });

    controlsEl.appendChild(floorDown);
    controlsEl.appendChild(floorUp);
    controlsEl.appendChild(ceilDown);
    controlsEl.appendChild(ceilUp);
    controlsEl.appendChild(resetBtn);

    var svg = svgEl("svg", {
      viewBox: "0 0 640 320",
      class: "sd-svg-root",
      role: "img",
      "aria-label": "Mesoscopic bandpass threshold chart"
    });
    svg.appendChild(svgEl("rect", { x: 4, y: 4, width: 632, height: 312, rx: 10, class: "sd-svg-bg" }));
    svg.appendChild(svgEl("text", { x: 20, y: 28, class: "sd-svg-accent-text" },
      "BANDPASS WINDOW | FLOOR " + bandpassFloor.toFixed(2) + " | CEILING " + bandpassCeiling.toFixed(2)));

    var chartX = 210;
    var chartW = 340;
    var maxScale = 0.25;
    var bars = diag.bars || [];
    var surviving = 0;
    var capped = 0;
    var kBand = 0;
    var tailLeak = 0;

    var floorX = chartX + (bandpassFloor / maxScale) * chartW;
    var ceilX = chartX + (bandpassCeiling / maxScale) * chartW;

    for (var i = 0; i < bars.length; i += 1) {
      var bar = bars[i];
      var y = 48 + i * 31;
      var w = Number(bar.weight || 0);
      var inWindow = w > bandpassFloor;
      var isCapped = w > bandpassCeiling;
      if (inWindow) {
        surviving += 1;
      } else {
        tailLeak += w;
      }
      if (isCapped) {
        capped += 1;
      }
      kBand += Math.max(0, Math.min(w, bandpassCeiling) - bandpassFloor);

      var labelShort = String(bar.short_label || bar.label || "");
      svg.appendChild(svgEl("text", { x: 20, y: y + 15, class: "sd-svg-text" }, labelShort));
      svg.appendChild(svgEl("rect", { x: chartX, y: y + 2, width: chartW, height: 18, rx: 4, class: "sd-svg-track" }));

      var barW = Math.max(4, Math.min(chartW, (w / maxScale) * chartW));
      var barCls = !inWindow ? "sd-svg-bar-muted" : (isCapped ? "sd-svg-bar-warn" : "sd-svg-bar-ok");
      var barNode = svgEl("rect", { x: chartX, y: y + 2, width: barW, height: 18, rx: 4, class: barCls });
      (function (targetId) {
        barNode.addEventListener("click", function () {
          jumpToDeckSlug(targetId);
        });
      }(bar.id));
      svg.appendChild(barNode);

      svg.appendChild(svgEl("text", { x: chartX + chartW + 10, y: y + 15, class: "sd-svg-subtext" }, w.toFixed(3)));
    }

    svg.appendChild(svgEl("line", { x1: floorX, y1: 42, x2: floorX, y2: 298, class: "sd-svg-line-floor" }));
    svg.appendChild(svgEl("text", { x: floorX - 18, y: 309, class: "sd-svg-subtext" }, "Floor"));
    svg.appendChild(svgEl("line", { x1: ceilX, y1: 42, x2: ceilX, y2: 298, class: "sd-svg-line-ceiling" }));
    svg.appendChild(svgEl("text", { x: ceilX - 22, y: 309, class: "sd-svg-subtext" }, "Ceiling"));

    svgHost.appendChild(svg);
    statusEl.textContent = "Surviving: " + surviving + "/" + bars.length +
      " | Capped: " + capped +
      " | Bandpass Mass: " + kBand.toFixed(4) +
      " | Tail Leak: " + (tailLeak * 100).toFixed(1) + "% (click any bar to open deck)";
  }

  function renderTrajectoryDiagram(diag, controlsEl, svgHost, statusEl) {
    clearNode(controlsEl);
    clearNode(svgHost);
    var steps = diag.steps || [];
    if (activeTrajectoryStep >= steps.length) {
      activeTrajectoryStep = 0;
    }

    for (var i = 0; i < steps.length; i += 1) {
      var st = steps[i];
      var btn = el("button", "sd-btn sd-btn-quiet", "Step " + st.step);
      btn.type = "button";
      if (i === activeTrajectoryStep) {
        btn.classList.add("is-active");
      }
      (function (idx) {
        btn.addEventListener("click", function () {
          activeTrajectoryStep = idx;
          renderTrajectoryDiagram(diag, controlsEl, svgHost, statusEl);
        });
      }(i));
      controlsEl.appendChild(btn);
    }

    var svg = svgEl("svg", {
      viewBox: "0 0 640 300",
      class: "sd-svg-root",
      role: "img",
      "aria-label": "Diverge to Crystallize closed-loop trajectory"
    });
    svg.appendChild(svgEl("rect", { x: 4, y: 4, width: 632, height: 292, rx: 10, class: "sd-svg-bg" }));
    svg.appendChild(svgEl("text", { x: 20, y: 28, class: "sd-svg-accent-text" },
      "CLOSED-LOOP TRAJECTORY | BRIDGE STEP " + diag.t_bridge + " | HORIZON " + diag.t_horizon));

    var n = Math.max(1, steps.length);
    var gap = 10;
    var cardW = Math.floor((600 - gap * (n - 1)) / n);
    var pts = [];

    for (var j = 0; j < steps.length; j += 1) {
      var item = steps[j];
      var x = 20 + j * (cardW + gap);
      var y = 48;
      var h = 156;
      var isSel = j === activeTrajectoryStep;
      var isCryst = item.stage === "crystallize";

      var card = svgEl("rect", {
        x: x,
        y: y,
        width: cardW,
        height: h,
        rx: 8,
        class: isSel ? "sd-svg-node is-active" : "sd-svg-node"
      });
      (function (idx) {
        card.addEventListener("click", function () {
          activeTrajectoryStep = idx;
          renderTrajectoryDiagram(diag, controlsEl, svgHost, statusEl);
        });
      }(j));
      svg.appendChild(card);

      svg.appendChild(svgEl("rect", {
        x: x + 4,
        y: y + 4,
        width: cardW - 8,
        height: 24,
        rx: 5,
        class: isCryst ? "sd-svg-pill-crystallize" : "sd-svg-pill-diverge"
      }));
      svg.appendChild(svgEl("text", { x: x + 10, y: y + 20, class: "sd-svg-pill-text" },
        "S" + item.step + " " + (isCryst ? "CRYST" : "DIV")));

      svg.appendChild(svgEl("text", { x: x + 10, y: y + 48, class: "sd-svg-text" },
        String(item.sub_stage || "").toUpperCase()));
      svg.appendChild(svgEl("text", { x: x + 10, y: y + 74, class: "sd-svg-subtext" },
        "Ceil " + Number(item.ceiling || 0).toFixed(2)));
      svg.appendChild(svgEl("text", { x: x + 10, y: y + 96, class: "sd-svg-subtext" },
        "Floor " + Number(item.floor || 0).toFixed(2)));
      svg.appendChild(svgEl("text", { x: x + 10, y: y + 118, class: "sd-svg-subtext" },
        "Surv " + Number(item.surviving || 0)));
      svg.appendChild(svgEl("text", { x: x + 10, y: y + 140, class: "sd-svg-subtext" },
        item.abstain ? "ABSTAIN" : "PROCEED"));

      var cx = x + cardW / 2;
      var cy = 276 - Math.min(1, Number(item.ceiling || 0)) * 52;
      pts.push(cx.toFixed(1) + "," + cy.toFixed(1));
    }

    svg.appendChild(svgEl("rect", { x: 20, y: 214, width: 600, height: 70, rx: 8, class: "sd-svg-track" }));
    svg.appendChild(svgEl("text", { x: 30, y: 232, class: "sd-svg-subtext" }, "Ceiling Schedule (0.25 -> 1.00)"));
    if (pts.length > 1) {
      svg.appendChild(svgEl("polyline", { points: pts.join(" "), class: "sd-svg-curve" }));
    }

    svgHost.appendChild(svg);
    var cur = steps[activeTrajectoryStep] || {};
    statusEl.textContent = "Step " + cur.step + " (" + cur.stage + " / " + cur.sub_stage +
      "): Ceiling=" + Number(cur.ceiling || 0).toFixed(3) +
      " | Floor=" + Number(cur.floor || 0).toFixed(3) +
      " | Surviving=" + cur.surviving +
      " | Gate=" + (cur.abstain ? "ABSTAIN_AND_WIDEN" : "PROCEED");
  }

  function hexPoints(cx, cy, r) {
    var pts = [];
    for (var i = 0; i < 6; i += 1) {
      var ang = (Math.PI / 180) * (60 * i);
      var px = cx + r * Math.cos(ang);
      var py = cy + r * Math.sin(ang);
      pts.push(px.toFixed(1) + "," + py.toFixed(1));
    }
    return pts.join(" ");
  }

  function renderHoneycombDiagram(diag, controlsEl, svgHost, statusEl) {
    clearNode(controlsEl);
    clearNode(svgHost);

    var svg = svgEl("svg", {
      viewBox: "0 0 640 340",
      class: "sd-svg-root",
      role: "img",
      "aria-label": "Nine-Sister hexagonal honeycomb council"
    });
    svg.appendChild(svgEl("rect", { x: 4, y: 4, width: 632, height: 332, rx: 10, class: "sd-svg-bg" }));
    svg.appendChild(svgEl("text", { x: 20, y: 28, class: "sd-svg-accent-text" },
      "9-SISTER HONEYCOMB COUNCIL | CLICK ANY HEX CELL TO OPEN DECK"));

    var nodes = diag.nodes || [];
    var originX = 320;
    var originY = 178;
    var hexR = 46;

    for (var i = 0; i < nodes.length; i += 1) {
      var nd = nodes[i];
      var q = Number(nd.q || 0);
      var r = Number(nd.r || 0);
      var cx = originX + hexR * 1.62 * q;
      var cy = originY + hexR * Math.sqrt(3) * (r + q / 2.0) * 0.96;

      var poly = svgEl("polygon", {
        points: hexPoints(cx, cy, hexR - 3),
        class: nd.id === "zoe" ? "sd-svg-node is-active" : "sd-svg-node"
      });
      (function (nodeObj) {
        poly.addEventListener("click", function () {
          jumpToDeckSlug(nodeObj.deck_slug);
        });
        poly.addEventListener("mouseenter", function () {
          statusEl.textContent = nodeObj.name + " (" + nodeObj.q + ", " + nodeObj.r + ") | " +
            nodeObj.role + " -> " + nodeObj.area_title;
        });
      }(nd));

      svg.appendChild(poly);
      svg.appendChild(svgEl("text", { x: cx, y: cy - 4, "text-anchor": "middle", class: "sd-svg-text" }, nd.name));
      svg.appendChild(svgEl("text", { x: cx, y: cy + 14, "text-anchor": "middle", class: "sd-svg-subtext" },
        String(nd.signet || "").toUpperCase()));
    }

    svgHost.appendChild(svg);
    statusEl.textContent = "Zoe (0, 0) sits at center; outer ring maps eight Sisters directly to their led decks.";
  }

  function renderAreaPipelineDiagram(diag, controlsEl, svgHost, statusEl) {
    clearNode(controlsEl);
    clearNode(svgHost);

    var stages = (diag.stages || []).slice(0, 4);
    var isFour = stages.length === 4;
    var vbHeight = isFour ? 344 : 300;
    var svg = svgEl("svg", {
      viewBox: "0 0 640 " + vbHeight,
      class: "sd-svg-root",
      role: "img",
      "aria-label": "Area verification pipeline and preserved negative controls"
    });
    svg.appendChild(svgEl("rect", { x: 4, y: 4, width: 632, height: vbHeight - 8, rx: 10, class: "sd-svg-bg" }));
    svg.appendChild(svgEl("text", { x: 20, y: 28, class: "sd-svg-accent-text" },
      "VERIFICATION PIPELINE | LEAD: " + String(diag.sister || "").toUpperCase()));

    if (isFour) {
      var colGap = 16;
      var rowGap = 12;
      var gridCardW = 292;
      var gridCardH = 92;
      for (var i4 = 0; i4 < stages.length; i4 += 1) {
        var st4 = stages[i4];
        var col = i4 % 2;
        var row = Math.floor(i4 / 2);
        var x4 = 20 + col * (gridCardW + colGap);
        var y4 = 44 + row * (gridCardH + rowGap);
        svg.appendChild(svgEl("rect", { x: x4, y: y4, width: gridCardW, height: gridCardH, rx: 8, class: "sd-svg-node" }));
        svg.appendChild(svgEl("rect", { x: x4 + 4, y: y4 + 4, width: gridCardW - 8, height: 20, rx: 4, class: "sd-svg-pill-diverge" }));
        svg.appendChild(svgEl("text", { x: x4 + 10, y: y4 + 18, class: "sd-svg-pill-text" }, "STAGE " + (i4 + 1)));
        svg.appendChild(svgEl("text", { x: x4 + 10, y: y4 + 42, class: "sd-svg-text" },
          String(st4.short_label || st4.label || "")));
        svg.appendChild(svgEl("text", { x: x4 + 10, y: y4 + 62, class: "sd-svg-accent-text" },
          String(st4.metric_value || "")));
        svg.appendChild(svgEl("text", { x: x4 + 10, y: y4 + 80, class: "sd-svg-subtext" },
          String(st4.metric_label || "").slice(0, 38)));
      }
      svg.appendChild(svgEl("rect", { x: 20, y: 252, width: 600, height: 76, rx: 8, class: "sd-svg-track" }));
      svg.appendChild(svgEl("text", { x: 32, y: 274, class: "sd-svg-accent-text" }, "PRESERVED NEGATIVE CONTROLS"));
      var ncs4 = diag.negative_controls || [];
      for (var j4 = 0; j4 < Math.min(2, ncs4.length); j4 += 1) {
        svg.appendChild(svgEl("text", { x: 32, y: 296 + j4 * 20, class: "sd-svg-subtext" },
          String(ncs4[j4] || "").slice(0, 82)));
      }
    } else {
      var n = Math.max(1, stages.length);
      var gap = 14;
      var cardW = Math.floor((600 - gap * (n - 1)) / n);

      for (var i = 0; i < stages.length; i += 1) {
        var st = stages[i];
        var x = 20 + i * (cardW + gap);
        var y = 46;
        svg.appendChild(svgEl("rect", { x: x, y: y, width: cardW, height: 138, rx: 8, class: "sd-svg-node" }));
        svg.appendChild(svgEl("rect", { x: x + 4, y: y + 4, width: cardW - 8, height: 22, rx: 4, class: "sd-svg-pill-diverge" }));
        svg.appendChild(svgEl("text", { x: x + 10, y: y + 19, class: "sd-svg-pill-text" }, "STAGE " + (i + 1)));
        svg.appendChild(svgEl("text", { x: x + 10, y: y + 50, class: "sd-svg-text" },
          String(st.short_label || st.label || "")));
        svg.appendChild(svgEl("text", { x: x + 10, y: y + 84, class: "sd-svg-accent-text" },
          String(st.metric_value || "")));
        svg.appendChild(svgEl("text", { x: x + 10, y: y + 114, class: "sd-svg-subtext" },
          String(st.metric_label || "").slice(0, 26)));
      }

      svg.appendChild(svgEl("rect", { x: 20, y: 202, width: 600, height: 78, rx: 8, class: "sd-svg-track" }));
      svg.appendChild(svgEl("text", { x: 32, y: 224, class: "sd-svg-accent-text" }, "PRESERVED NEGATIVE CONTROLS"));
      var ncs = diag.negative_controls || [];
      for (var j = 0; j < Math.min(2, ncs.length); j += 1) {
        svg.appendChild(svgEl("text", { x: 32, y: 246 + j * 20, class: "sd-svg-subtext" },
          String(ncs[j] || "").slice(0, 82)));
      }
    }

    svgHost.appendChild(svg);
    statusEl.textContent = "All pipeline stages trace to verified monorepo contracts with preserved negative controls.";
  }

  function renderRevealSteps(slide) {
    var listEl = document.getElementById("revealStepsList");
    var liveEl = document.getElementById("revealLiveRegion");
    if (!listEl) {
      return;
    }
    clearNode(listEl);
    var steps = slide.reveal_steps || [];
    for (var i = 0; i < steps.length; i += 1) {
      var unlocked = i < revealedCount;
      var li = el("li", unlocked ? "sd-reveal-item" : "sd-reveal-item is-locked");
      li.textContent = unlocked ? steps[i] : "Step " + (i + 1) + " locked (press Reveal Next or key R)";
      listEl.appendChild(li);
    }
    if (liveEl) {
      if (revealedCount > 0 && revealedCount <= steps.length) {
        liveEl.textContent = "Revealed step " + revealedCount + " of " + steps.length + ": " + steps[revealedCount - 1];
      } else if (revealedCount === 0) {
        liveEl.textContent = "Progressive reveal reset for " + slide.title;
      }
    }
  }

  function renderActiveSlide() {
    if (!manifest || !manifest.decks || !manifest.decks.length) {
      return;
    }
    var deck = manifest.decks[activeDeckIndex];
    var slides = deck.slides || [];
    if (activeSlideIndex < 0) {
      activeSlideIndex = 0;
    }
    if (activeSlideIndex >= slides.length) {
      activeSlideIndex = slides.length - 1;
    }
    var slide = slides[activeSlideIndex];

    var deckKicker = document.getElementById("activeDeckKicker");
    if (deckKicker) {
      deckKicker.textContent = String(deck.title || "").toUpperCase() + " | DECK " + String(deck.order).padStart(2, "0");
    }
    var dlBtn = document.getElementById("activeDeckDownload");
    if (dlBtn) {
      dlBtn.setAttribute("href", "./decks/" + deck.pptx_filename);
      dlBtn.textContent = "Download " + deck.pptx_filename;
    }

    document.getElementById("slideKicker").textContent = slide.kicker || "";
    document.getElementById("slideStageBadge").textContent =
      (slide.trajectory_stage === "crystallize" ? "Crystallize" : "Diverge") +
      " / " +
      String(slide.trajectory_sub_stage || "").toUpperCase();
    document.getElementById("slideCounter").textContent =
      String(slide.index).padStart(2, "0") + " / " + String(deck.slide_count).padStart(2, "0");
    document.getElementById("slideTitle").textContent = slide.title || "";
    document.getElementById("slideHeadline").textContent = slide.headline || "";
    document.getElementById("slideProse").textContent = slide.prose || "";

    var bulletsEl = document.getElementById("slideBullets");
    clearNode(bulletsEl);
    var bullets = slide.bullets || [];
    for (var i = 0; i < bullets.length; i += 1) {
      bulletsEl.appendChild(el("li", "", bullets[i]));
    }

    var metricsEl = document.getElementById("slideMetrics");
    clearNode(metricsEl);
    var metrics = slide.metrics || [];
    for (var j = 0; j < metrics.length; j += 1) {
      var met = metrics[j];
      var card = el("div", "sd-metric-card");
      card.appendChild(el("span", "sd-metric-label", met.label || ""));
      card.appendChild(el("strong", "sd-metric-value", met.value || ""));
      card.appendChild(el("span", "sd-metric-unit", met.unit || ""));
      metricsEl.appendChild(card);
    }

    var diagPanel = document.getElementById("diagramPanel");
    var diagControls = document.getElementById("diagramControls");
    var diagHost = document.getElementById("diagramSvgHost");
    var diagStatus = document.getElementById("diagramStatus");
    if (slide.diagram_type && slide.diagram_type !== "none") {
      diagPanel.removeAttribute("hidden");
      if (slide.diagram_type === "bandpass") {
        renderBandpassDiagram(slide.diagram_data || {}, diagControls, diagHost, diagStatus);
      } else if (slide.diagram_type === "trajectory") {
        renderTrajectoryDiagram(slide.diagram_data || {}, diagControls, diagHost, diagStatus);
      } else if (slide.diagram_type === "honeycomb") {
        renderHoneycombDiagram(slide.diagram_data || {}, diagControls, diagHost, diagStatus);
      } else if (slide.diagram_type === "area-pipeline") {
        renderAreaPipelineDiagram(slide.diagram_data || {}, diagControls, diagHost, diagStatus);
      }
    } else {
      diagPanel.setAttribute("hidden", "");
      clearNode(diagControls);
      clearNode(diagHost);
      diagStatus.textContent = "";
    }

    renderRevealSteps(slide);

    document.getElementById("slideNotes").textContent = slide.speaker_notes || "";

    var dotsEl = document.getElementById("slideDots");
    clearNode(dotsEl);
    for (var k = 0; k < slides.length; k += 1) {
      var dot = el("button", k === activeSlideIndex ? "sd-dot-btn is-active" : "sd-dot-btn", String(k + 1));
      dot.type = "button";
      dot.setAttribute("aria-label", "Go to slide " + (k + 1));
      dot.setAttribute("aria-current", k === activeSlideIndex ? "true" : "false");
      (function (idx) {
        dot.addEventListener("click", function () {
          activeSlideIndex = idx;
          revealedCount = 0;
          renderActiveSlide();
        });
      }(k));
      dotsEl.appendChild(dot);
    }

    var tabButtons = document.querySelectorAll("#deckTabList [role='tab']");
    for (var t = 0; t < tabButtons.length; t += 1) {
      var isCur = t === activeDeckIndex;
      tabButtons[t].classList.toggle("is-active", isCur);
      tabButtons[t].setAttribute("aria-selected", isCur ? "true" : "false");
    }
  }

  function selectDeck(index) {
    if (!manifest || !manifest.decks || !manifest.decks[index]) {
      return;
    }
    activeDeckIndex = index;
    activeSlideIndex = 0;
    revealedCount = 0;
    activeTrajectoryStep = 0;
    if (!userLockedAura) {
      applyAura(manifest.decks[index].accent_token || "ruby");
    }
    renderActiveSlide();
  }

  function renderDeckTabsAndDownloads() {
    var tabList = document.getElementById("deckTabList");
    var dlGrid = document.getElementById("downloadGrid");
    clearNode(tabList);
    clearNode(dlGrid);

    var decks = manifest.decks || [];
    for (var i = 0; i < decks.length; i += 1) {
      var deck = decks[i];
      var tab = el("button", i === 0 ? "sd-tab-btn is-active" : "sd-tab-btn",
        String(deck.order).padStart(2, "0") + " " + deck.title);
      tab.type = "button";
      tab.setAttribute("role", "tab");
      tab.setAttribute("aria-selected", i === 0 ? "true" : "false");
      (function (idx) {
        tab.addEventListener("click", function () {
          selectDeck(idx);
        });
      }(i));
      tabList.appendChild(tab);

      var card = el("article", "sd-download-card");
      card.appendChild(el("p", "sd-kicker",
        "DECK " + String(deck.order).padStart(2, "0") + " | " + deck.slide_count + " SLIDES"));
      card.appendChild(el("h3", "sd-download-title", deck.title));
      card.appendChild(el("p", "sd-download-meta",
        "Lead: " + String(deck.sister_lead && deck.sister_lead.name ? deck.sister_lead.name : "").toUpperCase() +
        " | Accent: " + String(deck.accent_token || "").toUpperCase()));
      var link = el("a", "sd-btn sd-btn-ghost", "Download " + deck.pptx_filename);
      link.setAttribute("href", "./decks/" + deck.pptx_filename);
      link.setAttribute("download", "");
      card.appendChild(link);
      dlGrid.appendChild(card);
    }
  }

  function bindNavigation() {
    document.getElementById("firstSlideBtn").addEventListener("click", function () {
      activeSlideIndex = 0;
      revealedCount = 0;
      renderActiveSlide();
    });
    document.getElementById("prevSlideBtn").addEventListener("click", function () {
      if (activeSlideIndex > 0) {
        activeSlideIndex -= 1;
        revealedCount = 0;
        renderActiveSlide();
      }
    });
    document.getElementById("nextSlideBtn").addEventListener("click", function () {
      var deck = manifest && manifest.decks ? manifest.decks[activeDeckIndex] : null;
      if (deck && activeSlideIndex < deck.slides.length - 1) {
        activeSlideIndex += 1;
        revealedCount = 0;
        renderActiveSlide();
      }
    });
    document.getElementById("lastSlideBtn").addEventListener("click", function () {
      var deck = manifest && manifest.decks ? manifest.decks[activeDeckIndex] : null;
      if (deck) {
        activeSlideIndex = deck.slides.length - 1;
        revealedCount = 0;
        renderActiveSlide();
      }
    });
    document.getElementById("revealNextBtn").addEventListener("click", function () {
      var deck = manifest && manifest.decks ? manifest.decks[activeDeckIndex] : null;
      var slide = deck ? deck.slides[activeSlideIndex] : null;
      if (slide && revealedCount < (slide.reveal_steps || []).length) {
        revealedCount += 1;
        renderRevealSteps(slide);
      }
    });
    document.getElementById("revealAllBtn").addEventListener("click", function () {
      var deck = manifest && manifest.decks ? manifest.decks[activeDeckIndex] : null;
      var slide = deck ? deck.slides[activeSlideIndex] : null;
      if (slide) {
        revealedCount = (slide.reveal_steps || []).length;
        renderRevealSteps(slide);
      }
    });
    document.getElementById("revealResetBtn").addEventListener("click", function () {
      var deck = manifest && manifest.decks ? manifest.decks[activeDeckIndex] : null;
      var slide = deck ? deck.slides[activeSlideIndex] : null;
      if (slide) {
        revealedCount = 0;
        renderRevealSteps(slide);
      }
    });

    document.addEventListener("keydown", function (ev) {
      var tag = ev.target && ev.target.tagName ? ev.target.tagName.toUpperCase() : "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") {
        return;
      }
      var deck = manifest && manifest.decks ? manifest.decks[activeDeckIndex] : null;
      if (!deck) {
        return;
      }
      if (ev.key === "ArrowRight") {
        ev.preventDefault();
        if (activeSlideIndex < deck.slides.length - 1) {
          activeSlideIndex += 1;
          revealedCount = 0;
          renderActiveSlide();
        }
      } else if (ev.key === "ArrowLeft") {
        ev.preventDefault();
        if (activeSlideIndex > 0) {
          activeSlideIndex -= 1;
          revealedCount = 0;
          renderActiveSlide();
        }
      } else if (ev.key === "Home") {
        ev.preventDefault();
        activeSlideIndex = 0;
        revealedCount = 0;
        renderActiveSlide();
      } else if (ev.key === "End") {
        ev.preventDefault();
        activeSlideIndex = deck.slides.length - 1;
        revealedCount = 0;
        renderActiveSlide();
      } else if (ev.key === " " && tag !== "BUTTON" && tag !== "A") {
        ev.preventDefault();
        if (activeSlideIndex < deck.slides.length - 1) {
          activeSlideIndex += 1;
          revealedCount = 0;
          renderActiveSlide();
        }
      } else if (ev.key === "r" || ev.key === "R") {
        var slide = deck.slides[activeSlideIndex];
        if (slide && revealedCount < (slide.reveal_steps || []).length) {
          revealedCount += 1;
          renderRevealSteps(slide);
        }
      } else if (ev.key === "Escape") {
        revealedCount = 0;
        renderRevealSteps(deck.slides[activeSlideIndex]);
      } else if (/^[1-9]$/.test(ev.key)) {
        var deckNum = parseInt(ev.key, 10) - 1;
        if (deckNum >= 0 && deckNum < manifest.decks.length) {
          selectDeck(deckNum);
        }
      }
    });
  }

  function hydrate(data) {
    manifest = data;
    renderDeckTabsAndDownloads();
    selectDeck(0);
  }

  function boot() {
    bindThemeAndAura();
    bindNavigation();
    if (window.location.protocol === "file:") {
      if (window.NUCLIDE_SLIDES_FALLBACK) {
        hydrate(window.NUCLIDE_SLIDES_FALLBACK);
      }
      return;
    }
    fetch("./slides-manifest.json")
      .then(function (resp) {
        if (!resp.ok) {
          throw new Error("HTTP " + resp.status);
        }
        return resp.json();
      })
      .then(function (data) {
        hydrate(data);
      })
      .catch(function () {
        if (window.NUCLIDE_SLIDES_FALLBACK) {
          hydrate(window.NUCLIDE_SLIDES_FALLBACK);
        }
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
}());
