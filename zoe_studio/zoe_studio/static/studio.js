(function () {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";

  const state = {
    status: null,
    vault: [],
    sequence: null,
    activeShotIndex: 0,
    activeCard: null,
    extractedCard: null,
    lastReview: null,
    showGrid: true,
    themeMode: "dark",
  };

  function el(id) {
    return document.getElementById(id);
  }

  function clearChildren(node) {
    if (!node) return;
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  async function apiGet(path) {
    const res = await fetch(path, { headers: { Accept: "application/json" } });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || "Request failed: " + res.status);
    }
    return data;
  }

  async function apiPost(path, payload) {
    const res = await fetch(path, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify(payload || {}),
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || "Request failed: " + res.status);
    }
    return data;
  }

  function applyThemeAndMood(themeMode, mood) {
    const mode = themeMode === "light" ? "light" : "dark";
    state.themeMode = mode;
    document.documentElement.setAttribute("data-theme", mode);
    if (mood) {
      document.documentElement.setAttribute("data-studio-mood", String(mood));
    }
    const btn = el("themeToggleBtn");
    if (btn) {
      btn.setAttribute("aria-pressed", mode === "light" ? "true" : "false");
      btn.textContent =
        mode === "light" ? "Switch to Nocturnal Obsidian" : "Switch to Daylight Vellum";
    }
  }

  function drawPlatePreviewFromSrc(srcUrl) {
    const canvas = el("plateCanvasPreview");
    const imgEl = el("platePreviewImg");
    if (imgEl && srcUrl) {
      imgEl.src = srcUrl;
    }
    if (!canvas || !srcUrl) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const img = new Image();
    img.onload = function () {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
    };
    img.src = srcUrl;
  }

  function renderCouncilAndFlags(status) {
    const councilList = el("councilList");
    if (councilList) {
      clearChildren(councilList);
      const council = (status.council || []).slice(0, 7);
      council.forEach(function (member) {
        const li = document.createElement("li");
        li.textContent = member.name + " [" + member.badge + "]";
        li.title = member.role || "";
        councilList.appendChild(li);
      });
    }

    const notice = el("honestNoticeText");
    if (notice) {
      notice.textContent = status.honest_notice || "";
    }

    const flagList = el("constitutionalFlags");
    if (flagList && status.constitutional) {
      clearChildren(flagList);
      Object.keys(status.constitutional).forEach(function (key) {
        const li = document.createElement("li");
        li.textContent = key + "=" + String(status.constitutional[key]);
        flagList.appendChild(li);
      });
    }
  }

  function renderSwatches(card) {
    const row = el("swatchRow");
    if (!row || !card) return;
    clearChildren(row);
    const palette = (card.themes && card.themes[state.themeMode]) || card.palette_raw || {};
    const keys = [
      ["ground", "Ground"],
      ["surface", "Surface"],
      ["ink", "Ink"],
      ["accent_primary", "Primary"],
      ["accent_secondary", "Secondary"],
    ];
    keys.forEach(function (entry) {
      const k = entry[0];
      const label = entry[1];
      const hex = palette[k] || "#222222";

      const chip = document.createElement("div");
      chip.className = "zs-swatch-card";

      const cvs = document.createElement("canvas");
      cvs.className = "zs-swatch-canvas";
      cvs.width = 44;
      cvs.height = 28;
      const ctx = cvs.getContext("2d");
      if (ctx) {
        ctx.fillStyle = hex;
        ctx.fillRect(0, 0, cvs.width, cvs.height);
      }

      const nameEl = document.createElement("strong");
      nameEl.textContent = label;
      const hexEl = document.createElement("span");
      hexEl.className = "zs-mono";
      hexEl.textContent = hex;

      chip.appendChild(cvs);
      chip.appendChild(nameEl);
      chip.appendChild(hexEl);
      row.appendChild(chip);
    });
  }

  function renderExtractedCard(card) {
    if (!card) return;
    state.activeCard = card;
    renderSwatches(card);

    const meta = el("extractedCardMeta");
    if (meta) {
      meta.textContent =
        card.title +
        " (" +
        card.id +
        ") | Framing: " +
        ((card.composition && card.composition.recommended_framing) || "folio-spread");
    }

    const dl = el("extractorMetricsGrid");
    if (dl) {
      clearChildren(dl);
      const modeAudit = (card.wcag_audit && card.wcag_audit[state.themeMode]) || {};
      const sym = card.symmetry || {};
      const props = card.proportions || {};
      const margins = props.margins || {};
      const rows = [
        ["Ink / Ground Contrast", String(modeAudit.ink_on_ground || "7.0") + ":1"],
        ["Accent / Surface Contrast", String(modeAudit.accent_primary_on_surface || "4.5") + ":1"],
        ["Bilateral Symmetry", String(sym.bilateral_symmetry || 0)],
        ["Whitespace Density", String(props.whitespace_density || 0)],
        [
          "Margins (T/B/I/O)",
          [margins.top, margins.bottom, margins.inner, margins.outer].join(" / "),
        ],
        [
          "WCAG All Pass",
          card.wcag_audit && card.wcag_audit.all_pass ? "PASS (AA + AAA)" : "REFINE",
        ],
      ];
      rows.forEach(function (pair) {
        const dt = document.createElement("dt");
        dt.textContent = pair[0];
        const dd = document.createElement("dd");
        dd.textContent = pair[1];
        dl.appendChild(dt);
        dl.appendChild(dd);
      });
    }

    const braille = el("braillePreview");
    if (braille) {
      braille.textContent =
        (card.telemetry && card.telemetry.braille_preview) ||
        "Braille specimen ready after extraction.";
    }
  }

  function renderVaultCards() {
    const grid = el("vaultCardList");
    if (!grid) return;
    clearChildren(grid);
    const primaryId = state.sequence ? state.sequence.primary_style_card_id : "";

    state.vault.forEach(function (card) {
      const box = document.createElement("div");
      box.className = "zs-vault-item";

      const title = document.createElement("strong");
      title.textContent = card.title;
      const sub = document.createElement("span");
      sub.className = "zs-muted zs-mono";
      sub.textContent = card.id + (card.id === primaryId ? " (active)" : "");

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className =
        card.id === primaryId ? "zs-btn zs-btn-active" : "zs-btn zs-btn-quiet";
      btn.textContent =
        card.id === primaryId ? "Active on Storyboard" : "Apply to Storyboard";
      btn.addEventListener("click", async function () {
        try {
          const resp = await apiPost("/api/sequence/update", {
            updates: { primary_style_card_id: card.id },
          });
          state.sequence = resp.sequence;
          state.activeCard = card;
          applyThemeAndMood(state.sequence.theme_mode, card.mood || "ruby");
          renderExtractedCard(card);
          renderVaultCards();
          renderTimelineAndStage();
        } catch (err) {
          el("sequenceStatusText").textContent = err.message;
        }
      });

      box.appendChild(title);
      box.appendChild(sub);
      box.appendChild(btn);
      grid.appendChild(box);
    });
  }

  function drawStoryboardCanvas(shot) {
    const canvas = el("storyboardCanvas");
    if (!canvas || !shot) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const w = canvas.width;
    const h = canvas.height;
    const pal = shot.resolved_palette || {
      ground: "#12131a",
      surface: "#1c1f2b",
      ink: "#f5efe4",
      ink_soft: "#c7c0b4",
      accent_primary: "#d94b68",
      accent_secondary: "#dfb056",
      accent_ink: "#ffffff",
    };
    const m = shot.margins || { top: 0.1, bottom: 0.12, inner: 0.08, outer: 0.08 };

    // Ground backdrop
    ctx.fillStyle = pal.ground;
    ctx.fillRect(0, 0, w, h);

    // Compute framing box inside canvas
    const framing = shot.framing_preset || "folio-spread";
    let aspect = 25 / 16;
    if (framing === "16:9" || framing === "panoramic-16x9") aspect = 16 / 9;
    else if (framing === "4:3") aspect = 4 / 3;
    else if (framing === "1:1") aspect = 1;
    else if (framing === "centered-portrait") aspect = 4 / 5;
    else if (framing === "rule-of-thirds") aspect = 3 / 2;

    const maxW = w * 0.88;
    const maxH = h * 0.82;
    let frameW = maxW;
    let frameH = frameW / aspect;
    if (frameH > maxH) {
      frameH = maxH;
      frameW = frameH * aspect;
    }
    const fx = (w - frameW) * 0.5;
    const fy = (h - frameH) * 0.5 - 8;

    // Outer frame surface
    ctx.fillStyle = pal.surface;
    ctx.fillRect(fx, fy, frameW, frameH);
    ctx.strokeStyle = pal.accent_secondary;
    ctx.lineWidth = 2;
    ctx.strokeRect(fx, fy, frameW, frameH);

    // Safe margin stage
    const sx = fx + frameW * m.inner;
    const sy = fy + frameH * m.top;
    const sw = Math.max(40, frameW * (1 - m.inner - m.outer));
    const sh = Math.max(40, frameH * (1 - m.top - m.bottom));

    if (framing === "folio-spread") {
      const gutter = Math.max(10, sw * 0.04);
      const pw = (sw - gutter) * 0.5;
      ctx.fillStyle = pal.ground;
      ctx.strokeStyle = pal.accent_primary;
      ctx.lineWidth = 1.5;
      ctx.fillRect(sx, sy, pw, sh);
      ctx.strokeRect(sx, sy, pw, sh);
      ctx.fillRect(sx + pw + gutter, sy, pw, sh);
      ctx.strokeRect(sx + pw + gutter, sy, pw, sh);
      // Central spine line
      ctx.strokeStyle = pal.accent_secondary;
      ctx.beginPath();
      ctx.moveTo(sx + pw + gutter * 0.5, sy);
      ctx.lineTo(sx + pw + gutter * 0.5, sy + sh);
      ctx.stroke();
    } else {
      ctx.fillStyle = pal.ground;
      ctx.strokeStyle = pal.accent_primary;
      ctx.lineWidth = 1.5;
      ctx.fillRect(sx, sy, sw, sh);
      ctx.strokeRect(sx, sy, sw, sh);
    }

    // Focal crest
    const anchor = shot.focal_anchor || { x: 0.5, y: 0.45 };
    const cx = sx + sw * anchor.x;
    const cy = sy + sh * anchor.y;
    const rad = Math.min(sw, sh) * 0.14;
    ctx.fillStyle = pal.accent_primary;
    ctx.strokeStyle = pal.ink;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(cx, cy, rad, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // GEM rule-of-thirds overlay
    if (state.showGrid) {
      ctx.save();
      ctx.strokeStyle = pal.accent_secondary;
      ctx.globalAlpha = 0.38;
      ctx.setLineDash([6, 6]);
      [1 / 3, 2 / 3].forEach(function (frac) {
        ctx.beginPath();
        ctx.moveTo(fx + frameW * frac, fy);
        ctx.lineTo(fx + frameW * frac, fy + frameH);
        ctx.stroke();

        ctx.beginPath();
        ctx.moveTo(fx, fy + frameH * frac);
        ctx.lineTo(fx + frameW, fy + frameH * frac);
        ctx.stroke();
      });
      ctx.restore();
    }

    // Caption & constitutional stamp
    ctx.fillStyle = pal.ink;
    ctx.font = "bold 16px Georgia, serif";
    ctx.fillText(shot.title || "Shot", fx + 14, fy + 26);

    ctx.fillStyle = pal.ink_soft || pal.ink;
    ctx.font = "13px sans-serif";
    const cap = String(shot.caption || "").slice(0, 74);
    ctx.fillText(cap, fx + 14, fy + frameH + 22);

    ctx.fillStyle = pal.accent_secondary;
    ctx.font = "11px monospace";
    ctx.fillText(
      "advisory_only=True | " + framing + " | " + (shot.motif || "Folio"),
      fx + 14,
      fy + frameH - 10
    );
  }

  function renderGemIrSvg(shot) {
    const container = el("gemIrContainer");
    const readout = el("gemTransactionReadout");
    if (!container || !shot || !shot.gem_spatial_ir) return;
    clearChildren(container);

    const ir = shot.gem_spatial_ir;
    const cw = ir.canvas.width;
    const ch = ir.canvas.height;
    const svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("viewBox", "0 0 " + cw + " " + ch);
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "GEM Spatial IR diagram for " + shot.shot_id);

    (ir.objects || []).forEach(function (obj) {
      let node = null;
      if (obj.type === "rectangle") {
        const b = obj.bounds;
        node = document.createElementNS(SVG_NS, "rect");
        node.setAttribute("x", String(b[0]));
        node.setAttribute("y", String(b[1]));
        node.setAttribute("width", String(b[2] - b[0]));
        node.setAttribute("height", String(b[3] - b[1]));
        node.setAttribute("fill", obj.fill || "none");
        node.setAttribute("stroke", obj.stroke || "none");
        node.setAttribute("stroke-width", String(obj.width || 10));
      } else if (obj.type === "ellipse") {
        const b = obj.bounds;
        node = document.createElementNS(SVG_NS, "ellipse");
        node.setAttribute("cx", String((b[0] + b[2]) * 0.5));
        node.setAttribute("cy", String((b[1] + b[3]) * 0.5));
        node.setAttribute("rx", String((b[2] - b[0]) * 0.5));
        node.setAttribute("ry", String((b[3] - b[1]) * 0.5));
        node.setAttribute("fill", obj.fill || "none");
        node.setAttribute("stroke", obj.stroke || "none");
        node.setAttribute("stroke-width", String(obj.width || 10));
      } else if (obj.type === "line") {
        const pts = obj.points;
        node = document.createElementNS(SVG_NS, "line");
        node.setAttribute("x1", String(pts[0][0]));
        node.setAttribute("y1", String(pts[0][1]));
        node.setAttribute("x2", String(pts[1][0]));
        node.setAttribute("y2", String(pts[1][1]));
        node.setAttribute("stroke", obj.stroke || "#dfb056");
        node.setAttribute("stroke-width", String(obj.width || 10));
      } else if (obj.type === "text") {
        node = document.createElementNS(SVG_NS, "text");
        node.setAttribute("x", String(obj.x));
        node.setAttribute("y", String(obj.y));
        node.setAttribute("font-size", String(obj.size || 200));
        node.setAttribute("fill", obj.fill || "#f5efe4");
        node.textContent = obj.text || "";
      }
      if (node) svg.appendChild(node);
    });

    container.appendChild(svg);

    if (readout && shot.ir_verification) {
      const steps = ((shot.gem_transaction && shot.gem_transaction.steps) || [])
        .map(function (s) {
          return s.phase;
        })
        .join(" -> ");
      readout.textContent =
        steps +
        " | Verified " +
        shot.ir_verification.checked_count +
        " assertions (passed=" +
        String(shot.ir_verification.passed) +
        ")";
    }
  }

  function syncShotForm(shot) {
    if (!shot) return;
    el("shotTitleInput").value = shot.title || "";
    el("shotCaptionInput").value = shot.caption || "";
    el("shotFramingSelect").value = shot.framing_preset || "folio-spread";
    el("shotMotifSelect").value = shot.motif || "Folio Spread";
    el("shotDurationInput").value = String(shot.duration_sec || 2.4);
    el("shotMoodSelect").value = shot.audio_mood || "ruby";
    el("lockPaletteCheckbox").checked = Boolean(
      state.sequence ? state.sequence.lock_palette : true
    );
  }

  function renderTimelineAndStage() {
    const seq = state.sequence;
    if (!seq || !seq.shots || !seq.shots.length) return;
    if (state.activeShotIndex >= seq.shots.length) {
      state.activeShotIndex = 0;
    }

    const tabs = el("shotTabs");
    clearChildren(tabs);
    seq.shots.forEach(function (shot, idx) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.setAttribute("role", "tab");
      btn.setAttribute("aria-selected", idx === state.activeShotIndex ? "true" : "false");
      btn.className =
        idx === state.activeShotIndex ? "zs-btn zs-btn-active" : "zs-btn zs-btn-quiet";
      btn.textContent = shot.title + " (" + shot.duration_sec + "s)";
      btn.addEventListener("click", function () {
        state.activeShotIndex = idx;
        renderTimelineAndStage();
      });
      tabs.appendChild(btn);
    });

    const badge = el("continuityBadge");
    if (badge && seq.continuity) {
      const ok = Boolean(seq.continuity.passed);
      badge.textContent = ok
        ? "Continuity: PASS (" + seq.shots.length + " shots, " + seq.total_duration_sec + "s)"
        : "Continuity: REFINE";
      badge.className = ok ? "zs-badge zs-badge-pass" : "zs-badge zs-badge-refine";
    }

    const activeShot = seq.shots[state.activeShotIndex];
    syncShotForm(activeShot);
    drawStoryboardCanvas(activeShot);
    renderGemIrSvg(activeShot);
  }

  function collectLiveUiMetrics() {
    const sections = Array.from(document.querySelectorAll("main > section"));
    const primaryPerSection = sections.map(function (sec) {
      return sec.querySelectorAll(".zs-btn-primary").length;
    });
    const maxPrimaryCta = primaryPerSection.length
      ? Math.max.apply(null, primaryPerSection)
      : 1;

    const proseEl = document.querySelector(".zs-lead") || document.querySelector(".zs-prose");
    let proseCh = 64.0;
    let lineHeightRatio = 1.6;
    let bodyFontSize = 16.0;
    if (proseEl) {
      const cs = window.getComputedStyle(proseEl);
      bodyFontSize = parseFloat(cs.fontSize) || 16.0;
      const lineHeight = parseFloat(cs.lineHeight) || bodyFontSize * 1.6;
      lineHeightRatio = Number((lineHeight / bodyFontSize).toFixed(2));

      const maxW = parseFloat(cs.maxWidth);
      const rect = proseEl.getBoundingClientRect();
      const targetPx = Number.isFinite(maxW) && maxW > 0 ? Math.min(maxW, rect.width || maxW) : rect.width;

      // Measure exact '0' glyph advance width via offscreen canvas (zero DOM style mutations)
      let chWidth = bodyFontSize * 0.52;
      const measureCanvas = document.createElement("canvas");
      const mctx = measureCanvas.getContext("2d");
      if (mctx) {
        mctx.font = cs.font || String(bodyFontSize) + "px sans-serif";
        const measured = mctx.measureText("0").width;
        if (measured > 0) chWidth = measured;
      }
      if (targetPx > 0 && chWidth > 0) {
        proseCh = Number((targetPx / chWidth).toFixed(1));
      }
    }

    const primaryBtns = Array.from(document.querySelectorAll(".zs-btn-primary"));
    const heights = primaryBtns
      .map(function (b) {
        return b.getBoundingClientRect().height;
      })
      .filter(function (h) {
        return h > 0;
      });
    const minTargetPx = heights.length ? Math.min.apply(null, heights) : 44.0;

    const headingEl = document.querySelector("h1") || document.querySelector("h2");
    let typeScaleRatio = 1.65;
    if (headingEl && bodyFontSize > 0) {
      const hFont = parseFloat(window.getComputedStyle(headingEl).fontSize) || bodyFontSize * 1.65;
      typeScaleRatio = Number((hFont / bodyFontSize).toFixed(2));
    }

    const shotTabsCount = document.querySelectorAll("#shotTabs button").length;
    const councilCount = document.querySelectorAll("#councilList li").length;
    const swatchCount = document.querySelectorAll("#swatchRow .zs-swatch-card").length;
    const chunkCounts = [shotTabsCount, councilCount, swatchCount].filter(function (n) {
      return n > 0;
    });

    const workflowSteps = Math.max(
      1,
      Math.min(3, document.querySelectorAll("#extractorSection, #storyboardSection, #exportSection").length)
    );

    return {
      primary_cta_count: maxPrimaryCta,
      prose_measure_ch: proseCh,
      line_height_ratio: lineHeightRatio,
      min_target_height_px: Number(minTargetPx.toFixed(1)),
      type_scale_ratio: typeScaleRatio,
      chunk_group_counts: chunkCounts.length ? chunkCounts : [3],
      decision_steps: workflowSteps,
      theme_mode: state.themeMode,
    };
  }

  function renderLawList(targetId, laws) {
    const ul = el(targetId);
    if (!ul) return;
    clearChildren(ul);
    (laws || []).forEach(function (law) {
      const li = document.createElement("li");
      li.className = "zs-law-item";

      const head = document.createElement("div");
      head.className = "zs-law-head";

      const title = document.createElement("span");
      title.textContent = String(law.number) + ". " + law.label + " [" + law.category + "]";

      const status = document.createElement("span");
      status.className = law.passed ? "zs-badge zs-badge-pass" : "zs-badge zs-badge-refine";
      status.textContent = String(law.score) + "/100 " + (law.passed ? "PASS" : "REFINE");

      head.appendChild(title);
      head.appendChild(status);

      const whatEl = document.createElement("p");
      whatEl.className = "zs-law-feedback";
      whatEl.textContent = "What: " + (law.what || "");

      const whyEl = document.createElement("p");
      whyEl.className = "zs-law-feedback";
      whyEl.textContent = "Why: " + (law.why || "");

      const howEl = document.createElement("p");
      howEl.className = "zs-law-feedback";
      howEl.textContent =
        "How: " + (law.how || "") + " (Owner: " + (law.owner || "Design Lead (Zoe)") + ")";

      li.appendChild(head);
      li.appendChild(whatEl);
      li.appendChild(whyEl);
      li.appendChild(howEl);
      ul.appendChild(li);
    });
  }

  function renderDirectorReview(review) {
    if (!review) return;
    state.lastReview = review;
    const badge = el("directorScoreBadge");
    if (badge) {
      badge.textContent =
        String(review.overall_score) +
        "/100 (" +
        review.grade +
        " | " +
        review.passed_laws +
        "/" +
        review.total_laws +
        " Laws)";
      badge.className = review.passed ? "zs-badge zs-badge-pass" : "zs-badge zs-badge-refine";
    }

    const gradeSum = el("directorGradeSummary");
    if (gradeSum) {
      const stageLabel = (review.brief && review.brief.stage_label) || "Polish";
      gradeSum.textContent =
        "Stage: " +
        stageLabel +
        " | Card: " +
        review.style_card_title +
        " | " +
        review.honest_notice;
    }

    const groups = review.groups || {};
    renderLawList("lawsStructureList", groups.structure_perception || []);
    renderLawList("lawsExecutionList", groups.execution_craft || []);

    const tbody = el("triageMatrixBody");
    if (tbody) {
      clearChildren(tbody);
      const cols = (review.triage_matrix && review.triage_matrix.columns) || [];
      cols.forEach(function (col) {
        const tr = document.createElement("tr");
        [
          col.category,
          col.focus,
          col.action_required,
          col.default_owner,
          String(col.item_count) + " (" + String(col.failing_count) + " failing)",
        ].forEach(function (cellText) {
          const td = document.createElement("td");
          td.textContent = cellText;
          tr.appendChild(td);
        });
        tbody.appendChild(tr);
      });
    }

    const verifierNote = el("triageVerifierNote");
    if (verifierNote && review.triage_matrix) {
      verifierNote.textContent = review.triage_matrix.verifier_audit || "";
    }

    const actList = el("directorActionsList");
    if (actList) {
      clearChildren(actList);
      (review.action_log || []).forEach(function (entry) {
        const li = document.createElement("li");
        li.textContent =
          "[" +
          entry.priority +
          " | " +
          entry.category +
          " | " +
          entry.owner +
          "] " +
          entry.next_step;
        actList.appendChild(li);
      });
    }

    const autonomyBox = el("designerAutonomyNotice");
    if (autonomyBox) {
      autonomyBox.textContent = review.final_signoff || "";
    }

    const mdPre = el("directorMarkdownPre");
    if (mdPre) {
      mdPre.textContent = review.markdown_report || "";
    }

    const cbReadout = el("directorCopyBudgetReadout");
    if (cbReadout && review.copy_budget) {
      const cb = review.copy_budget;
      cbReadout.textContent =
        "Copy Budget [" +
        cb.density_label +
        " | " +
        cb.section_type +
        "]: " +
        cb.word_count +
        "w (target " +
        cb.target_word_range[0] +
        "-" +
        cb.target_word_range[1] +
        "w) | Hype qualifiers: " +
        (cb.hype_words_found.length ? cb.hype_words_found.join(", ") : "none") +
        " | Status: " +
        (cb.passed ? "PASS" : "REFINE (" + cb.flagged_count + " flagged)");
    }
  }

  function downloadLocalText(filename, content, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  async function runDirectorReview() {
    const seq = state.sequence;
    const shot = seq && seq.shots ? seq.shots[state.activeShotIndex] : null;
    const card = state.activeCard || state.vault[0] || null;
    const densityMode = el("directorDensitySelect") ? el("directorDensitySelect").value : "luxury";
    const sectionType = el("directorSectionSelect") ? el("directorSectionSelect").value : "screen";
    const sampleText = el("directorCopySampleInput")
      ? el("directorCopySampleInput").value.trim()
      : "";
    const brief = {
      goals_and_metrics: el("directorGoalInput") ? el("directorGoalInput").value : "",
      audience_and_friction: el("directorAudienceInput") ? el("directorAudienceInput").value : "",
      constraints_and_scope: el("directorConstraintsInput")
        ? el("directorConstraintsInput").value
        : "",
      stage: el("directorStageSelect") ? el("directorStageSelect").value : "polish",
      density_mode: densityMode,
      section_type: sectionType,
    };
    const resp = await apiPost("/api/director/review", {
      style_card: card,
      shot: shot,
      sequence: seq,
      brief: brief,
      goal: brief.goals_and_metrics,
      stage: brief.stage,
      density_mode: densityMode,
      section_type: sectionType,
      copy_payload: sampleText ? { text: sampleText } : null,
      ui_metrics: collectLiveUiMetrics(),
    });
    renderDirectorReview(resp.review);
  }

  function populateSelectors(status) {
    const plateSel = el("plateSelect");
    if (plateSel) {
      clearChildren(plateSel);
      (status.sample_plates || []).forEach(function (p) {
        const opt = document.createElement("option");
        opt.value = p.plate_id;
        opt.textContent = p.title + " (" + p.framing + ")";
        plateSel.appendChild(opt);
      });
    }

    const adapterSel = el("adapterSelect");
    if (adapterSel) {
      clearChildren(adapterSel);
      (status.adapters || []).forEach(function (ad) {
        const opt = document.createElement("option");
        opt.value = ad.adapter_id;
        opt.textContent = ad.display_name + " [" + ad.adapter_id + "]";
        adapterSel.appendChild(opt);
      });
    }
  }

  function bindEvents() {
    el("themeToggleBtn").addEventListener("click", async function () {
      const nextTheme = state.themeMode === "dark" ? "light" : "dark";
      const mood = (state.activeCard && state.activeCard.mood) || "ruby";
      applyThemeAndMood(nextTheme, mood);
      try {
        const resp = await apiPost("/api/sequence/update", {
          updates: { theme_mode: nextTheme },
        });
        state.sequence = resp.sequence;
        if (state.activeCard) renderExtractedCard(state.activeCard);
        renderTimelineAndStage();
      } catch (err) {
        el("sequenceStatusText").textContent = err.message;
      }
    });

    el("plateSelect").addEventListener("change", function () {
      const pid = el("plateSelect").value;
      drawPlatePreviewFromSrc("/api/plates/" + encodeURIComponent(pid) + ".png");
    });

    el("extractPlateBtn").addEventListener("click", async function () {
      const pid = el("plateSelect").value;
      drawPlatePreviewFromSrc("/api/plates/" + encodeURIComponent(pid) + ".png");
      try {
        const resp = await apiPost("/api/extract", {
          plate_id: pid,
          save_to_vault: false,
        });
        state.extractedCard = resp.card;
        renderExtractedCard(resp.card);
        el("vaultSaveStatus").textContent = "Extracted built-in plate; ready to lock in Vault.";
      } catch (err) {
        el("vaultSaveStatus").textContent = err.message;
      }
    });

    el("imageUploadInput").addEventListener("change", function (evt) {
      const file = evt.target.files && evt.target.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = async function () {
        const dataUrl = String(reader.result || "");
        drawPlatePreviewFromSrc(dataUrl);
        try {
          const title = (el("imageTitleInput").value || file.name || "Uploaded Study").trim();
          const resp = await apiPost("/api/extract", {
            data_url: dataUrl,
            title: title,
            save_to_vault: false,
          });
          state.extractedCard = resp.card;
          renderExtractedCard(resp.card);
          el("vaultSaveStatus").textContent =
            "Extracted local upload (" + file.name + "); click Lock Style Card in Vault.";
        } catch (err) {
          el("vaultSaveStatus").textContent = err.message;
        }
      };
      reader.readAsDataURL(file);
    });

    el("lockVaultBtn").addEventListener("click", async function () {
      const card = state.extractedCard || state.activeCard;
      if (!card) return;
      try {
        const saved = await apiPost("/api/vault/save", { card: card });
        const vaultResp = await apiGet("/api/vault");
        state.vault = vaultResp.cards || [];
        const seqResp = await apiPost("/api/sequence/update", {
          updates: { primary_style_card_id: saved.card.id },
        });
        state.sequence = seqResp.sequence;
        state.activeCard = saved.card;
        applyThemeAndMood(state.sequence.theme_mode, saved.card.mood || "ruby");
        renderExtractedCard(saved.card);
        renderVaultCards();
        renderTimelineAndStage();
        el("vaultSaveStatus").textContent = "Locked " + saved.card.id + " into Vault & Storyboard.";
      } catch (err) {
        el("vaultSaveStatus").textContent = err.message;
      }
    });

    el("toggleGridBtn").addEventListener("click", function () {
      state.showGrid = !state.showGrid;
      const btn = el("toggleGridBtn");
      btn.setAttribute("aria-pressed", state.showGrid ? "true" : "false");
      btn.textContent = state.showGrid ? "GEM Grid: On" : "GEM Grid: Off";
      if (state.sequence && state.sequence.shots) {
        drawStoryboardCanvas(state.sequence.shots[state.activeShotIndex]);
      }
    });

    el("addShotBtn").addEventListener("click", async function () {
      try {
        const count = state.sequence ? state.sequence.shots.length + 1 : 4;
        const resp = await apiPost("/api/sequence/update", {
          updates: {
            add_shot: {
              title: "0" + count + ". Added Sequence Beat",
              caption: "Custom storyboard beat inherited from active Style Card.",
              motif: "Folio Spread",
              framing_preset: "folio-spread",
              duration_sec: 2.2,
              audio_mood: "teal",
            },
          },
        });
        state.sequence = resp.sequence;
        state.activeShotIndex = state.sequence.shots.length - 1;
        renderTimelineAndStage();
        el("sequenceStatusText").textContent = "Added shot " + count + ".";
      } catch (err) {
        el("sequenceStatusText").textContent = err.message;
      }
    });

    el("shotEditorForm").addEventListener("submit", async function (evt) {
      evt.preventDefault();
      if (!state.sequence || !state.sequence.shots) return;
      const shotsCopy = JSON.parse(JSON.stringify(state.sequence.shots));
      const target = shotsCopy[state.activeShotIndex];
      target.title = el("shotTitleInput").value.trim() || target.title;
      target.caption = el("shotCaptionInput").value.trim();
      target.framing_preset = el("shotFramingSelect").value;
      target.motif = el("shotMotifSelect").value;
      target.duration_sec = parseFloat(el("shotDurationInput").value) || 2.4;
      target.audio_mood = el("shotMoodSelect").value;

      try {
        const resp = await apiPost("/api/sequence/update", {
          updates: {
            lock_palette: el("lockPaletteCheckbox").checked,
            shots: shotsCopy,
          },
        });
        state.sequence = resp.sequence;
        renderTimelineAndStage();
        el("sequenceStatusText").textContent = "Timeline & GEM Spatial IR updated.";
      } catch (err) {
        el("sequenceStatusText").textContent = err.message;
      }
    });

    el("runDirectorBtn").addEventListener("click", async function () {
      try {
        await runDirectorReview();
      } catch (err) {
        el("directorGradeSummary").textContent = err.message;
      }
    });

    el("downloadCritiqueMdBtn").addEventListener("click", function () {
      if (!state.lastReview || !state.lastReview.markdown_report) return;
      downloadLocalText("zoe_critique_report.md", state.lastReview.markdown_report, "text/markdown");
    });

    el("downloadCritiqueJsonBtn").addEventListener("click", function () {
      if (!state.lastReview || !state.lastReview.json_report) return;
      downloadLocalText("zoe_critique_report.json", state.lastReview.json_report, "application/json");
    });

    el("renderAdapterBtn").addEventListener("click", async function () {
      const adapterId = el("adapterSelect").value;
      try {
        const result = await apiPost("/api/render", { adapter_id: adapterId });
        el("renderOutputPre").textContent = JSON.stringify(result, null, 2);
        const link = el("renderArtifactLink");
        if (link && result.artifact_url) {
          link.href = result.artifact_url;
          link.classList.remove("is-hidden");
        }
      } catch (err) {
        el("renderOutputPre").textContent = "Render error: " + err.message;
      }
    });

    el("renderAudioBtn").addEventListener("click", async function () {
      try {
        const manifest = await apiPost("/api/audio/render", { stereo: false });
        const player = el("audioPlayer");
        if (player && manifest.audio_url) {
          player.src = manifest.audio_url;
        }
        el("audioManifestPre").textContent = JSON.stringify(
          {
            sample_rate: manifest.sample_rate,
            channels: manifest.channels,
            duration_sec: manifest.duration_sec,
            sha256: manifest.sha256,
            audio_url: manifest.audio_url,
            honest_identity: manifest.honest_identity,
            honest_notice: manifest.honest_notice,
          },
          null,
          2
        );
      } catch (err) {
        el("audioManifestPre").textContent = "Audio error: " + err.message;
      }
    });
  }

  async function init() {
    bindEvents();
    try {
      const status = await apiGet("/api/status");
      state.status = status;
      state.vault = status.vault || [];
      state.sequence = status.sequence;
      populateSelectors(status);
      renderCouncilAndFlags(status);

      const activeId = state.sequence ? state.sequence.primary_style_card_id : "";
      const activeCard =
        state.vault.find(function (c) {
          return c.id === activeId;
        }) || state.vault[0];
      if (activeCard) {
        state.activeCard = activeCard;
        state.extractedCard = activeCard;
        applyThemeAndMood(
          state.sequence ? state.sequence.theme_mode : "dark",
          activeCard.mood || "ruby"
        );
        renderExtractedCard(activeCard);
      }

      if (status.sample_plates && status.sample_plates.length) {
        const firstPid = status.sample_plates[0].plate_id;
        el("plateSelect").value = firstPid;
        drawPlatePreviewFromSrc("/api/plates/" + encodeURIComponent(firstPid) + ".png");
      }

      renderVaultCards();
      renderTimelineAndStage();
      await runDirectorReview();

      const pill = el("studioStatusPill");
      if (pill) {
        pill.textContent = "Loopback Ready | " + state.vault.length + " Vault Cards";
        pill.className = "zs-pill zs-badge-pass";
      }
    } catch (err) {
      const pill = el("studioStatusPill");
      if (pill) {
        pill.textContent = "Init Error: " + err.message;
        pill.className = "zs-pill zs-badge-refine";
      }
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
