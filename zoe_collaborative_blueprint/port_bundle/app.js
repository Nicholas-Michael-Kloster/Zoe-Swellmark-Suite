(function () {
  "use strict";

  var THEME_STORAGE_KEY = "zoe_blueprint_theme";

  function getSavedTheme() {
    try {
      var saved = window.localStorage.getItem(THEME_STORAGE_KEY);
      if (saved === "light" || saved === "dark") {
        return saved;
      }
    } catch (_err) {
      return null;
    }
    return null;
  }

  function saveTheme(theme) {
    try {
      window.localStorage.setItem(THEME_STORAGE_KEY, theme);
    } catch (_err) {
      /* Ignore storage restrictions on file:// origins */
    }
  }

  function applyTheme(theme, toggleBtn) {
    var active = theme === "dark" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", active);
    if (toggleBtn) {
      toggleBtn.setAttribute("aria-pressed", active === "dark" ? "true" : "false");
      toggleBtn.textContent =
        active === "dark" ? "Theme: Dark Nocturnal" : "Theme: Daylight Vellum";
    }
  }

  function initTheme() {
    var toggleBtn = document.getElementById("theme-toggle");
    var initial = getSavedTheme() || "light";
    applyTheme(initial, toggleBtn);
    if (toggleBtn) {
      toggleBtn.addEventListener("click", function () {
        var current = document.documentElement.getAttribute("data-theme");
        var next = current === "dark" ? "light" : "dark";
        applyTheme(next, toggleBtn);
        saveTheme(next);
      });
    }
  }

  function initAudienceSwitcher(presetsApi) {
    var tabButtons = [
      { id: "aud-participant", key: "participant" },
      { id: "aud-therapist", key: "therapist" },
      { id: "aud-engineer", key: "engineer" }
    ];
    var panel = document.getElementById("audience-intro-panel");
    if (!panel || !presetsApi || !presetsApi.AUDIENCE_INTROS) {
      return;
    }

    function selectAudience(key) {
      var intro = presetsApi.AUDIENCE_INTROS[key] || presetsApi.AUDIENCE_INTROS.participant;
      for (var i = 0; i < tabButtons.length; i++) {
        var btn = document.getElementById(tabButtons[i].id);
        if (btn) {
          var isSelected = tabButtons[i].key === intro.id;
          btn.setAttribute("aria-selected", isSelected ? "true" : "false");
        }
      }

      panel.textContent = "";

      var roleEl = document.createElement("div");
      roleEl.className = "audience-role";
      roleEl.textContent = intro.roleLabel;

      var titleEl = document.createElement("h3");
      titleEl.textContent = intro.headline;

      var bodyEl = document.createElement("p");
      bodyEl.className = "measure";
      bodyEl.textContent = intro.body;

      var boundEl = document.createElement("p");
      boundEl.className = "audience-boundary";
      boundEl.textContent = intro.boundary;

      panel.appendChild(roleEl);
      panel.appendChild(titleEl);
      panel.appendChild(bodyEl);
      panel.appendChild(boundEl);
    }

    for (var i = 0; i < tabButtons.length; i++) {
      (function (item) {
        var btn = document.getElementById(item.id);
        if (btn) {
          btn.addEventListener("click", function () {
            selectAudience(item.key);
          });
        }
      })(tabButtons[i]);
    }

    selectAudience("participant");
  }

  function initVoiceLab(voiceEngine, presetsApi) {
    if (!voiceEngine || !presetsApi) {
      return;
    }

    var presetContainer = document.getElementById("preset-buttons");
    var domainEl = document.getElementById("lab-domain");
    var phaseEl = document.getElementById("lab-phase");
    var nEventsEl = document.getElementById("lab-n-events");
    var a50El = document.getElementById("lab-a50");
    var a70El = document.getElementById("lab-a70");
    var a85El = document.getElementById("lab-a85");
    var kphiEl = document.getElementById("lab-kphi");
    var hasPrevBtn = document.getElementById("lab-has-prev");
    var prevA70El = document.getElementById("lab-prev-a70");

    var valA50 = document.getElementById("val-a50");
    var valA70 = document.getElementById("val-a70");
    var valA85 = document.getElementById("val-a85");
    var valKphi = document.getElementById("val-kphi");
    var valPrevA70 = document.getElementById("val-prev-a70");

    var sensorButtons = [
      document.getElementById("sensor-hr"),
      document.getElementById("sensor-imu"),
      document.getElementById("sensor-can")
    ];

    var modeButtons = [
      { id: "mode-studio", mode: "studio" },
      { id: "mode-ios", mode: "ios" },
      { id: "mode-zoe64", mode: "zoe64" }
    ];

    var outputEl = document.getElementById("lab-output");
    var activeMode = "studio";
    var activePresetId = presetsApi.SESSION_PRESETS[0].id;
    var presetButtonEls = [];

    function updateValueLabels() {
      if (valA50 && a50El) {
        valA50.textContent = a50El.value + "%";
      }
      if (valA70 && a70El) {
        valA70.textContent = a70El.value + "%";
      }
      if (valA85 && a85El) {
        valA85.textContent = a85El.value + "%";
      }
      if (valKphi && kphiEl) {
        valKphi.textContent = Number(kphiEl.value).toFixed(2);
      }
      var hasPrev = hasPrevBtn && hasPrevBtn.getAttribute("aria-checked") === "true";
      if (prevA70El) {
        prevA70El.disabled = !hasPrev;
      }
      if (valPrevA70 && prevA70El) {
        valPrevA70.textContent = hasPrev ? prevA70El.value + "%" : "Baseline (none)";
      }
    }

    function readSummaryFromControls() {
      var nRaw = nEventsEl ? parseInt(nEventsEl.value, 10) : 0;
      if (!Number.isFinite(nRaw) || nRaw < 0) {
        nRaw = 0;
      }

      var hasPrev = hasPrevBtn && hasPrevBtn.getAttribute("aria-checked") === "true";
      var missing = [];
      for (var i = 0; i < sensorButtons.length; i++) {
        var btn = sensorButtons[i];
        if (btn && btn.getAttribute("aria-checked") === "true") {
          var ch = btn.getAttribute("data-channel");
          if (ch) {
            missing.push(ch);
          }
        }
      }

      return {
        domain: domainEl ? domainEl.value : "knee_exo",
        phase: phaseEl ? phaseEl.value : "early",
        n_events: nRaw,
        "A_0.50": a50El ? Number(a50El.value) / 100 : 0,
        "A_0.70": a70El ? Number(a70El.value) / 100 : 0,
        "A_0.85": a85El ? Number(a85El.value) / 100 : 0,
        K_phi: kphiEl ? Number(kphiEl.value) : 0,
        "prev_A_0.70": hasPrev && prevA70El ? Number(prevA70El.value) / 100 : null,
        missing_channels: missing
      };
    }

    function buildUncertaintyBanner(noticeText) {
      var banner = document.createElement("div");
      banner.className = "uncertainty-banner";
      banner.setAttribute("role", "status");
      if (!noticeText) {
        banner.hidden = true;
      } else {
        banner.hidden = false;
        banner.textContent = noticeText;
      }
      return banner;
    }

    function renderReflection() {
      updateValueLabels();
      if (!outputEl) {
        return;
      }
      var summary = readSummaryFromControls();

      var reflection = voiceEngine.generateZoeReflection(summary);
      outputEl.textContent = "";

      if (activeMode === "studio") {
        var card = document.createElement("div");
        card.className = "studio-card";

        var head = document.createElement("h3");
        head.textContent = reflection.studio_card.headline;

        var metrics = document.createElement("div");
        metrics.className = "studio-metrics";
        metrics.textContent = reflection.studio_card.metrics_line;

        var body = document.createElement("p");
        body.className = "measure";
        body.textContent = reflection.studio_card.body;

        var choicesTitle = document.createElement("h4");
        choicesTitle.textContent = "Collaborative Open Choices";

        var list = document.createElement("ol");
        list.className = "studio-choices";
        for (var c = 0; c < reflection.studio_card.choices.length; c++) {
          var li = document.createElement("li");
          li.textContent = reflection.studio_card.choices[c];
          list.appendChild(li);
        }

        card.appendChild(head);
        card.appendChild(metrics);
        card.appendChild(body);
        card.appendChild(choicesTitle);
        card.appendChild(list);
        card.appendChild(buildUncertaintyBanner(reflection.uncertainty_notice));
        outputEl.appendChild(card);
      } else if (activeMode === "ios") {
        var iosBox = document.createElement("div");
        iosBox.className = "ios-frame";

        var iosHead = document.createElement("div");
        iosHead.className = "ios-header";
        iosHead.textContent = "Zoe iPhone / Bedside Check-In";

        var iosText = document.createElement("p");
        iosText.textContent = reflection.ios_summary;

        var iosConst = document.createElement("p");
        iosConst.className = "audience-boundary";
        iosConst.textContent =
          "advisory_only=" +
          reflection.constitutional.advisory_only +
          " | clinical_action_authorized=" +
          reflection.constitutional.clinical_action_authorized;

        iosBox.appendChild(iosHead);
        iosBox.appendChild(iosText);
        iosBox.appendChild(iosConst);
        iosBox.appendChild(buildUncertaintyBanner(reflection.uncertainty_notice));
        outputEl.appendChild(iosBox);
      } else {
        var bezel = document.createElement("div");
        bezel.className = "c64-bezel";

        var screen = document.createElement("pre");
        screen.className = "c64-screen";
        screen.textContent = reflection.zoe64_lines.join("\n");

        var subHead = document.createElement("div");
        subHead.className = "c64-subhead";
        subHead.textContent = "Compact 40-Column Readout";

        var compactScreen = document.createElement("pre");
        compactScreen.className = "c64-screen";
        compactScreen.textContent = reflection.zoe64_compact_lines.join("\n");

        bezel.appendChild(screen);
        bezel.appendChild(subHead);
        bezel.appendChild(compactScreen);
        bezel.appendChild(buildUncertaintyBanner(reflection.uncertainty_notice));
        outputEl.appendChild(bezel);
      }
    }

    function setActiveMode(nextMode) {
      activeMode = nextMode;
      for (var i = 0; i < modeButtons.length; i++) {
        var btn = document.getElementById(modeButtons[i].id);
        if (btn) {
          btn.setAttribute("aria-selected", modeButtons[i].mode === activeMode ? "true" : "false");
        }
      }
      renderReflection();
    }

    function applyPreset(preset) {
      activePresetId = preset.id;
      for (var i = 0; i < presetButtonEls.length; i++) {
        var item = presetButtonEls[i];
        item.btn.setAttribute("aria-pressed", item.id === activePresetId ? "true" : "false");
      }

      var s = preset.summary;
      if (domainEl) domainEl.value = s.domain;
      if (phaseEl) phaseEl.value = s.phase;
      if (nEventsEl) nEventsEl.value = String(s.n_events);
      if (a50El) a50El.value = String(voiceEngine.roundHalfUpPct(s["A_0.50"]));
      if (a70El) a70El.value = String(voiceEngine.roundHalfUpPct(s["A_0.70"]));
      if (a85El) a85El.value = String(voiceEngine.roundHalfUpPct(s["A_0.85"]));
      if (kphiEl) kphiEl.value = voiceEngine.formatFixed2(s.K_phi);

      var hasPrev = s["prev_A_0.70"] !== null && s["prev_A_0.70"] !== undefined;
      if (hasPrevBtn) {
        hasPrevBtn.setAttribute("aria-checked", hasPrev ? "true" : "false");
      }
      if (prevA70El) {
        prevA70El.value = hasPrev ? String(voiceEngine.roundHalfUpPct(s["prev_A_0.70"])) : "50";
      }

      var missingSet = Object.create(null);
      for (var m = 0; m < s.missing_channels.length; m++) {
        missingSet[s.missing_channels[m]] = true;
      }
      for (var k = 0; k < sensorButtons.length; k++) {
        var sb = sensorButtons[k];
        if (sb) {
          var ch = sb.getAttribute("data-channel");
          sb.setAttribute("aria-checked", missingSet[ch] ? "true" : "false");
        }
      }

      renderReflection();
    }

    if (presetContainer) {
      for (var p = 0; p < presetsApi.SESSION_PRESETS.length; p++) {
        (function (preset) {
          var btn = document.createElement("button");
          btn.type = "button";
          btn.id = preset.id;
          btn.className = "btn";
          btn.textContent = preset.label;
          btn.setAttribute("aria-pressed", preset.id === activePresetId ? "true" : "false");
          btn.addEventListener("click", function () {
            applyPreset(preset);
          });
          presetContainer.appendChild(btn);
          presetButtonEls.push({ id: preset.id, btn: btn });
        })(presetsApi.SESSION_PRESETS[p]);
      }
    }

    function clearPresetHighlightAndRender() {
      for (var i = 0; i < presetButtonEls.length; i++) {
        presetButtonEls[i].btn.setAttribute("aria-pressed", "false");
      }
      renderReflection();
    }

    var inputEls = [domainEl, phaseEl, nEventsEl, a50El, a70El, a85El, kphiEl, prevA70El];
    for (var idx = 0; idx < inputEls.length; idx++) {
      if (inputEls[idx]) {
        inputEls[idx].addEventListener("input", clearPresetHighlightAndRender);
        inputEls[idx].addEventListener("change", clearPresetHighlightAndRender);
      }
    }

    if (hasPrevBtn) {
      hasPrevBtn.addEventListener("click", function () {
        var checked = hasPrevBtn.getAttribute("aria-checked") === "true";
        hasPrevBtn.setAttribute("aria-checked", checked ? "false" : "true");
        clearPresetHighlightAndRender();
      });
    }

    for (var sIdx = 0; sIdx < sensorButtons.length; sIdx++) {
      (function (btn) {
        if (!btn) return;
        btn.addEventListener("click", function () {
          var checked = btn.getAttribute("aria-checked") === "true";
          btn.setAttribute("aria-checked", checked ? "false" : "true");
          clearPresetHighlightAndRender();
        });
      })(sensorButtons[sIdx]);
    }

    for (var mIdx = 0; mIdx < modeButtons.length; mIdx++) {
      (function (item) {
        var btn = document.getElementById(item.id);
        if (btn) {
          btn.addEventListener("click", function () {
            setActiveMode(item.mode);
          });
        }
      })(modeButtons[mIdx]);
    }

    applyPreset(presetsApi.SESSION_PRESETS[0]);
  }

  function initLinter(voiceEngine, presetsApi) {
    var inputEl = document.getElementById("linter-input");
    var resultsEl = document.getElementById("linter-results");
    var sampleViolationBtn = document.getElementById("linter-sample-violation");
    var sampleCleanBtn = document.getElementById("linter-sample-clean");
    if (!inputEl || !resultsEl || !voiceEngine) {
      return;
    }

    function runLint() {
      var res = voiceEngine.lintZoeCopy(inputEl.value);
      resultsEl.textContent = "";

      var badge = document.createElement("div");
      badge.className = res.ok ? "linter-badge" : "linter-badge is-flagged";
      badge.textContent = res.ok
        ? "PASS: 0 violations"
        : "FLAGGED: " + res.violations.length + " violation(s)";
      resultsEl.appendChild(badge);

      if (!res.ok) {
        var list = document.createElement("ul");
        list.className = "linter-list";
        for (var i = 0; i < res.violations.length; i++) {
          var v = res.violations[i];
          var item = document.createElement("li");
          item.className = "linter-item";

          var cat = document.createElement("div");
          cat.className = "linter-cat";
          cat.textContent =
            v.category + " | match: \"" + v.match + "\" | span [" + v.span[0] + ", " + v.span[1] + "]";

          var msg = document.createElement("div");
          msg.textContent = v.message;

          item.appendChild(cat);
          item.appendChild(msg);
          list.appendChild(item);
        }
        resultsEl.appendChild(list);
      }
    }

    if (presetsApi && presetsApi.LINTER_SAMPLES) {
      inputEl.value = presetsApi.LINTER_SAMPLES.clean;
      if (sampleViolationBtn) {
        sampleViolationBtn.addEventListener("click", function () {
          inputEl.value = presetsApi.LINTER_SAMPLES.violation;
          runLint();
        });
      }
      if (sampleCleanBtn) {
        sampleCleanBtn.addEventListener("click", function () {
          inputEl.value = presetsApi.LINTER_SAMPLES.clean;
          runLint();
        });
      }
    }

    inputEl.addEventListener("input", runLint);
    runLint();
  }

  document.addEventListener("DOMContentLoaded", function () {
    initTheme();
    initAudienceSwitcher(window.ZoeBlueprintPresets);
    initVoiceLab(window.ZoeVoiceEngine, window.ZoeBlueprintPresets);
    initLinter(window.ZoeVoiceEngine, window.ZoeBlueprintPresets);
  });
})();
