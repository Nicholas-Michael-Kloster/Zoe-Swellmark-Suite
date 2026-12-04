/* Zoe Swellmark Autonomy Console 64 - Interactive Browser Studio Controller
 * Zero external CDNs, zero inline styles, zero inline event handlers, zero module imports.
 * Non-clinical computational research, archival, and educational instrumentation only.
 */
(function () {
  'use strict';

  var Engine = window.ZoeC64Engine;
  var Presets = window.ZoeC64Presets;

  var state = {
    activePresetId: 'PTEST.P8',
    activeLabel: 'PTEST.P8',
    activeRawBytes: Presets.PTEST_P8_BYTES.slice(),
    compareEnabled: false,
    dockBuffer: [],
    bridgeIndex: 0,
    bridgeTimer: null,
    bridgeLogLines: []
  };

  function $(id) {
    return document.getElementById(id);
  }

  function setHidden(el, shouldHide) {
    if (!el) {
      return;
    }
    el.hidden = Boolean(shouldHide);
  }

  // ---- Theme Switcher ----
  function applyTheme(themeName) {
    var allowed = { c64: true, nocturnal: true, vellum: true };
    var theme = allowed[themeName] ? themeName : 'c64';
    document.documentElement.setAttribute('data-theme', theme);
    var btns = document.querySelectorAll('[data-theme-select]');
    for (var i = 0; i < btns.length; i++) {
      var btn = btns[i];
      var match = btn.getAttribute('data-theme-select') === theme;
      btn.setAttribute('aria-pressed', match ? 'true' : 'false');
    }
  }

  function initThemes() {
    var btns = document.querySelectorAll('[data-theme-select]');
    for (var i = 0; i < btns.length; i++) {
      btns[i].addEventListener('click', function (ev) {
        var t = ev.currentTarget.getAttribute('data-theme-select');
        applyTheme(t);
      });
    }
    applyTheme(document.documentElement.getAttribute('data-theme') || 'c64');
  }

  // ---- ARIA Tabs ----
  function activateTab(tabBtn) {
    var tabs = document.querySelectorAll('[role="tab"]');
    for (var i = 0; i < tabs.length; i++) {
      var t = tabs[i];
      var selected = t === tabBtn;
      t.setAttribute('aria-selected', selected ? 'true' : 'false');
      t.setAttribute('tabindex', selected ? '0' : '-1');
      var panelId = t.getAttribute('aria-controls');
      var panel = $(panelId);
      if (panel) {
        panel.hidden = !selected;
      }
    }
  }

  function initTabs() {
    var tabs = Array.prototype.slice.call(document.querySelectorAll('[role="tab"]'));
    for (var i = 0; i < tabs.length; i++) {
      (function (idx) {
        tabs[idx].addEventListener('click', function () {
          activateTab(tabs[idx]);
        });
        tabs[idx].addEventListener('keydown', function (ev) {
          var next = -1;
          if (ev.key === 'ArrowRight') {
            next = (idx + 1) % tabs.length;
          } else if (ev.key === 'ArrowLeft') {
            next = (idx - 1 + tabs.length) % tabs.length;
          }
          if (next >= 0) {
            ev.preventDefault();
            activateTab(tabs[next]);
            tabs[next].focus();
          }
        });
      })(i);
    }
  }

  // ---- Tab 1: Autonomy Console 64 (40x25 PETSCII CRT) ----
  function getCompareData() {
    if (!state.compareEnabled) {
      return null;
    }
    var baseId = $('compare-baseline').value;
    var preset = Presets.P8_PRESETS[baseId];
    if (!preset) {
      return null;
    }
    var decoded = Engine.decodeP8File(preset.bytes, 'auto');
    if (!decoded.ok) {
      return null;
    }
    return {
      label: baseId,
      metrics: Engine.computeMetricsFromBytes(decoded.pBytes)
    };
  }

  function renderConsoleTab() {
    var program = $('console-program').value;
    var valBanner = $('console-validation');
    var crtScreen = $('crt-screen');
    var statusLeft = $('crt-status-left');

    if (program === 'AUTOCON64') {
      setHidden(valBanner, true);
      valBanner.textContent = '';
      var seqBlocks = Engine.parseSeqBlocks(Presets.SUBJ07W3_SEQ_TEXT);
      var blockIdx = parseInt($('seq-block-select').value, 10) || 0;
      statusLeft.textContent = 'AUTOCON64.PRG | SUBJ07W3.SEQ';
      crtScreen.textContent = Engine.renderPetsciiAutocon64(seqBlocks, blockIdx);
      return;
    }

    var expectedMode = program === 'AUTO8FULL' ? 'auto8full' : 'autosmall';
    var decoded = Engine.decodeP8File(state.activeRawBytes, expectedMode);
    if (!decoded.ok) {
      valBanner.textContent = 'Validation Error: ' + decoded.error;
      setHidden(valBanner, false);
      statusLeft.textContent = program + '.PRG | VALIDATION HALT';
      crtScreen.textContent = [
        ' **** ZOE SWELLMARK ' + program.padEnd(9, ' ') + ' ERROR **** ',
        '                                        ',
        ' ?FORMAT / RAM VALIDATION ERROR         ',
        '                                        ',
        ' ' + decoded.error.slice(0, 38),
        ' ' + decoded.error.slice(38, 76),
        '                                        ',
        ' READY.'
      ].join('\n');
      return;
    }

    setHidden(valBanner, true);
    valBanner.textContent = '';
    var metrics = Engine.computeMetricsFromBytes(decoded.pBytes);
    var cmp = getCompareData();
    statusLeft.textContent = program + '.PRG | ' + state.activeLabel + ' (N=' + decoded.n + ')';

    if (program === 'AUTO8FULL') {
      crtScreen.textContent = Engine.renderPetsciiAuto8full(
        state.activeLabel,
        decoded,
        metrics,
        cmp ? cmp.metrics : null,
        cmp ? cmp.label : null
      );
    } else {
      crtScreen.textContent = Engine.renderPetsciiAutosmall(
        state.activeLabel,
        metrics,
        cmp ? cmp.metrics : null,
        cmp ? cmp.label : null
      );
    }
  }

  function loadPreset(presetId, syncProgram) {
    var preset = Presets.P8_PRESETS[presetId];
    if (!preset) {
      return;
    }
    state.activePresetId = presetId;
    state.activeLabel = presetId;
    state.activeRawBytes = preset.bytes.slice();
    $('console-preset').value = presetId;
    if (syncProgram) {
      $('console-program').value = preset.format === 'P8AF' ? 'AUTO8FULL' : 'AUTOSMALL';
    }
    renderConsoleTab();
    updateVmBufferLabel();
  }

  function initConsoleTab() {
    $('console-program').addEventListener('change', function () {
      renderConsoleTab();
    });

    $('console-preset').addEventListener('change', function (ev) {
      var val = ev.target.value;
      if (val !== 'CUSTOM') {
        loadPreset(val, true);
      } else {
        renderConsoleTab();
      }
    });

    $('seq-block-select').addEventListener('change', function () {
      $('console-program').value = 'AUTOCON64';
      renderConsoleTab();
    });

    $('compare-baseline').addEventListener('change', function () {
      renderConsoleTab();
    });

    $('compare-toggle-btn').addEventListener('click', function (ev) {
      state.compareEnabled = !state.compareEnabled;
      ev.currentTarget.setAttribute('aria-pressed', state.compareEnabled ? 'true' : 'false');
      ev.currentTarget.textContent = '2-Session Compare: ' + (state.compareEnabled ? 'ON' : 'OFF');
      renderConsoleTab();
    });

    $('reset-preset-btn').addEventListener('click', function () {
      loadPreset('PTEST.P8', true);
      run6502Vm();
    });

    $('p8-file-input').addEventListener('change', function (ev) {
      var files = ev.target.files;
      if (!files || !files.length) {
        return;
      }
      var file = files[0];
      var reader = new FileReader();
      reader.onload = function (loadEv) {
        var arr = new Uint8Array(loadEv.target.result);
        state.activePresetId = 'CUSTOM';
        state.activeLabel = file.name;
        state.activeRawBytes = arr;
        $('console-preset').value = 'CUSTOM';
        renderConsoleTab();
        updateVmBufferLabel();
        run6502Vm();
      };
      reader.readAsArrayBuffer(file);
    });
  }

  // ---- Tab 2: Live 6502 Machine-Code Execution Proof ----
  function updateVmBufferLabel() {
    var decoded = Engine.decodeP8File(state.activeRawBytes, 'auto');
    var label = decoded.ok
      ? state.activeLabel + ' (' + decoded.format + ', N=' + decoded.n + ')'
      : state.activeLabel + ' (INVALID BUFFER)';
    $('vm-buffer-label').value = label;
  }

  function hex2(v) {
    return '$' + (v & 0xFF).toString(16).toUpperCase().padStart(2, '0');
  }

  function hex4(v) {
    return '$' + (v & 0xFFFF).toString(16).toUpperCase().padStart(4, '0');
  }

  function run6502Vm() {
    var vmVal = $('vm-validation');
    var decoded = Engine.decodeP8File(state.activeRawBytes, 'auto');
    updateVmBufferLabel();

    if (!decoded.ok) {
      vmVal.textContent = '6502 Loader Validation Error: ' + decoded.error;
      setHidden(vmVal, false);
      $('vm-n').textContent = 'ERR';
      $('vm-count').textContent = 'ERR';
      $('vm-ksum').textContent = 'ERR';
      $('vm-kscaled').textContent = 'ERR';
      $('vm-kpct').textContent = 'ERR';
      $('vm-hexdump').textContent = Engine.formatHexDump(Engine.AUTO8_6502_BYTES, Engine.CODE_BASE_ADDR);
      return;
    }

    setHidden(vmVal, true);
    vmVal.textContent = '';

    var thresh = parseInt($('vm-thresh-select').value, 10);
    if (Number.isNaN(thresh)) {
      thresh = Engine.T_050;
    }

    var res;
    try {
      res = Engine.runAuto8Proof(decoded.pBytes, thresh);
    } catch (err) {
      res = { ok: false, error: err && err.message ? err.message : String(err) };
    }
    if (!res || !res.ok) {
      vmVal.textContent = '6502 Execution Error: ' + (res && res.error ? res.error : 'Unknown error');
      setHidden(vmVal, false);
      $('vm-n').textContent = 'ERR';
      $('vm-count').textContent = 'ERR';
      $('vm-ksum').textContent = 'ERR';
      $('vm-kscaled').textContent = 'ERR';
      $('vm-kpct').textContent = 'ERR';
      $('vm-hexdump').textContent = Engine.formatHexDump(Engine.AUTO8_6502_BYTES, Engine.CODE_BASE_ADDR);
      return;
    }

    $('reg-entry').textContent = '$C000 & $C003';
    $('reg-axy').textContent = hex2(res.regs.A) + ' / ' + hex2(res.regs.X) + ' / ' + hex2(res.regs.Y);
    $('reg-pcsp').textContent = hex4(res.regs.PC) + ' / ' + hex2(res.regs.SP);
    $('reg-p').textContent = Engine.formatFlagsP(res.regs.P);
    $('reg-cycles').textContent = res.totalCycles + ' (' + res.countCycles + ' + ' + res.kCycles + ')';
    $('vm-n').textContent = String(res.n);
    $('vm-count').textContent = String(res.countAbove);
    $('vm-ksum').textContent = String(res.kSum);
    $('vm-kscaled').textContent = String(res.kScaled);
    $('vm-kpct').textContent = String(res.kPct) + '%';

    var tbody = $('vm-ftable-body');
    tbody.innerHTML = '';
    for (var k = 0; k < 11; k++) {
      var tr = document.createElement('tr');
      var cells = [
        'F_' + k,
        Engine.TAU_GRID_11[k].toFixed(1),
        String(Engine.THRESH_11[k]),
        String(res.fTable[k])
      ];
      for (var c = 0; c < cells.length; c++) {
        var td = document.createElement('td');
        td.textContent = cells[c];
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }

    $('vm-hexdump').textContent = res.hexDump;
  }

  function init6502Tab() {
    $('run-6502-btn').addEventListener('click', function () {
      run6502Vm();
    });
    $('load-ptest-6502-btn').addEventListener('click', function () {
      loadPreset('PTEST.P8', true);
      run6502Vm();
    });
    $('vm-thresh-select').addEventListener('change', function () {
      run6502Vm();
    });
  }

  // ---- Tab 3: Universal Dock (p_sts, p_free_gait, 0/1/2 Bench & .D64) ----
  function getStsInputFromUi() {
    return {
      time_to_stand_s: parseFloat($('sts-time').value),
      t_ref_s: parseFloat($('sts-tref').value),
      peak_trunk_flexion_deg: parseFloat($('sts-flex').value),
      sway_rms: parseFloat($('sts-sway').value),
      arms_use_level: parseFloat($('sts-arms').value),
      comfort_rating: parseFloat($('sts-comfort').value),
      pain_rating: parseFloat($('sts-pain').value),
      stability_flag: parseInt($('sts-stab').value, 10),
      rehab_phase: $('sts-phase').value
    };
  }

  function getFreeGaitInputFromUi() {
    return {
      speed_m_s: parseFloat($('gait-speed').value),
      target_speed_m_s: parseFloat($('gait-target').value),
      step_len_paretic_m: parseFloat($('gait-paretic').value),
      step_len_nonparetic_m: parseFloat($('gait-nonparetic').value),
      imu_stability_score: parseFloat($('gait-imu').value),
      user_effort_proxy: parseFloat($('gait-effort').value),
      comfort_rating: parseFloat($('gait-comfort').value),
      pain_rating: parseFloat($('gait-pain').value),
      stability_flag: parseInt($('gait-stab').value, 10),
      rehab_phase: $('gait-phase').value
    };
  }

  function updateDockDownloadLinks() {
    var samples = state.dockBuffer.length ? state.dockBuffer : [0.5];
    var p8afBytes = Engine.encodeP8AF(samples, 5);
    var smallBytes = Engine.encodeP8Small(samples);

    $('download-p8af').setAttribute('href', 'data:application/octet-stream;base64,' + Engine.uint8ToBase64(p8afBytes));
    $('download-autosmall').setAttribute('href', 'data:application/octet-stream;base64,' + Engine.uint8ToBase64(smallBytes));

    var preview = samples.slice(-6).map(function (v) { return v.toFixed(3); }).join(', ');
    $('dock-buffer-status').textContent = 'Session buffer: ' + state.dockBuffer.length + ' samples [' + preview + ']';
  }

  function updateDockScores() {
    var stsIn = getStsInputFromUi();
    var gaitIn = getFreeGaitInputFromUi();

    $('sts-time-val').textContent = stsIn.time_to_stand_s.toFixed(2);
    $('sts-tref-val').textContent = stsIn.t_ref_s.toFixed(2);
    $('sts-flex-val').textContent = String(Math.round(stsIn.peak_trunk_flexion_deg));
    $('sts-sway-val').textContent = stsIn.sway_rms.toFixed(2);
    $('sts-arms-val').textContent = stsIn.arms_use_level.toFixed(2);
    $('sts-comfort-val').textContent = stsIn.comfort_rating.toFixed(2);
    $('sts-pain-val').textContent = stsIn.pain_rating.toFixed(2);

    $('gait-speed-val').textContent = gaitIn.speed_m_s.toFixed(2);
    $('gait-target-val').textContent = gaitIn.target_speed_m_s.toFixed(2);
    $('gait-paretic-val').textContent = gaitIn.step_len_paretic_m.toFixed(2);
    $('gait-nonparetic-val').textContent = gaitIn.step_len_nonparetic_m.toFixed(2);
    $('gait-imu-val').textContent = gaitIn.imu_stability_score.toFixed(2);
    $('gait-effort-val').textContent = gaitIn.user_effort_proxy.toFixed(2);
    $('gait-comfort-val').textContent = gaitIn.comfort_rating.toFixed(2);
    $('gait-pain-val').textContent = gaitIn.pain_rating.toFixed(2);

    var stsRes = Engine.pSts(stsIn);
    var gaitRes = Engine.pFreeGait(gaitIn);
    var assistedP = parseFloat($('exo-assisted-p').value);
    $('exo-assisted-val').textContent = assistedP.toFixed(3);

    var transfer = Engine.computeAutonomyTransfer(assistedP, gaitRes.p);

    $('sts-p-out').textContent = stsRes.p.toFixed(3);
    $('sts-byte-out').textContent = 'byte ' + stsRes.p8_byte + ' (0x' + stsRes.p8_byte.toString(16).toUpperCase().padStart(2, '0') + ')';
    $('sts-sub-out').textContent =
      'p_raw=' + stsRes.p_raw.toFixed(3) +
      ' | gate=' + stsRes.gate.toFixed(3) +
      ' | time=' + stsRes.perf_time_score.toFixed(3) +
      ' | trunk=' + stsRes.trunk_control_score.toFixed(3) +
      ' | stab=' + stsRes.stability_score.toFixed(3) +
      ' | arms=' + stsRes.arms_use_score.toFixed(3);

    $('gait-p-out').textContent = gaitRes.p.toFixed(3);
    $('gait-byte-out').textContent = 'byte ' + gaitRes.p8_byte + ' (0x' + gaitRes.p8_byte.toString(16).toUpperCase().padStart(2, '0') + ')';
    $('gait-sub-out').textContent =
      'p_raw=' + gaitRes.p_raw.toFixed(3) +
      ' | gate=' + gaitRes.gate.toFixed(3) +
      ' | speed=' + gaitRes.speed_score.toFixed(3) +
      ' | sym=' + gaitRes.symmetry_score.toFixed(3) +
      ' | effort=' + gaitRes.effort_score.toFixed(3);

    var sign = transfer.delta_transfer >= 0 ? '+' : '';
    $('transfer-summary').textContent =
      'Delta Transfer: ' + sign + transfer.delta_transfer.toFixed(3) +
      ' | Transfer Ratio: ' + transfer.transfer_ratio.toFixed(3) + 'x';

    return { sts: stsRes, gait: gaitRes };
  }

  function renderD64Manifest() {
    var m = Presets.D64_MANIFEST;
    $('d64-disk-meta').textContent =
      'Image: ' + m.imageName +
      ' | Label: ' + m.diskName +
      ' | ID: ' + m.diskId +
      ' | ' + m.totalBytes.toLocaleString('en-US') + ' bytes (' + m.tracks + ' tracks, ' + m.totalSectors + ' sectors)';

    var tbody = $('d64-manifest-body');
    tbody.innerHTML = '';
    for (var i = 0; i < m.files.length; i++) {
      var f = m.files[i];
      var tr = document.createElement('tr');
      var cols = [
        f.name,
        f.type_name,
        'T' + f.start_track + ' / S' + f.start_sector,
        String(f.sector_count),
        String(f.byte_size)
      ];
      for (var c = 0; c < cols.length; c++) {
        var td = document.createElement('td');
        td.textContent = cols[c];
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }
  }

  function initDockTab() {
    var dockInputs = [
      'sts-time', 'sts-tref', 'sts-flex', 'sts-sway', 'sts-arms', 'sts-comfort', 'sts-pain', 'sts-phase', 'sts-stab',
      'gait-speed', 'gait-target', 'gait-paretic', 'gait-nonparetic', 'gait-imu', 'gait-effort', 'gait-comfort', 'gait-pain', 'gait-phase', 'gait-stab',
      'exo-assisted-p'
    ];
    for (var i = 0; i < dockInputs.length; i++) {
      var el = $(dockInputs[i]);
      el.addEventListener('input', updateDockScores);
      el.addEventListener('change', updateDockScores);
    }

    var initial = updateDockScores();
    state.dockBuffer = [initial.sts.p, initial.gait.p];
    updateDockDownloadLinks();

    var microBtns = document.querySelectorAll('[data-micro-level]');
    for (var m = 0; m < microBtns.length; m++) {
      microBtns[m].addEventListener('click', function (ev) {
        var lvl = parseInt(ev.currentTarget.getAttribute('data-micro-level'), 10);
        var scored = Engine.scoreMicroLevel(lvl);
        state.dockBuffer.push(scored.p);
        updateDockDownloadLinks();
      });
    }

    $('dock-append-scores-btn').addEventListener('click', function () {
      var res = updateDockScores();
      state.dockBuffer.push(res.sts.p, res.gait.p);
      updateDockDownloadLinks();
    });

    $('dock-clear-btn').addEventListener('click', function () {
      state.dockBuffer = [];
      updateDockDownloadLinks();
    });

    $('dock-send-console-btn').addEventListener('click', function () {
      var samples = state.dockBuffer.length ? state.dockBuffer : [updateDockScores().sts.p];
      state.activePresetId = 'CUSTOM';
      state.activeLabel = 'DOCK_SESSION.P8';
      state.activeRawBytes = Engine.encodeP8Small(samples);
      $('console-preset').value = 'CUSTOM';
      $('console-program').value = 'AUTOSMALL';
      renderConsoleTab();
      updateVmBufferLabel();
      run6502Vm();
      activateTab($('tab-btn-console'));
    });

    renderD64Manifest();
  }

  // ---- Tab 4: Live Serial Bridge Therapy Arcade ----
  function processBridgeLine(lineText) {
    var valBanner = $('bridge-validation');
    try {
      var parsed = Engine.parseAm1Line(lineText);
      var frame = Engine.encodeC64Frame(parsed.tag, parsed.v1, parsed.v2, parsed.v3);
      setHidden(valBanner, true);
      valBanner.textContent = '';

      $('bridge-wire-frame').textContent = frame.display;

      var pct1 = Math.round((frame.b1 / 255) * 100);
      var pct2 = Math.round((frame.b2 / 255) * 100);
      var pct3 = Math.round((frame.b3 / 255) * 100);

      $('gauge-b1').value = frame.b1;
      $('gauge-b2').value = frame.b2;
      $('gauge-b3').value = frame.b3;
      $('gauge-b1-val').textContent = frame.b1 + ' / 255 (' + pct1 + '%)';
      $('gauge-b2-val').textContent = frame.b2 + ' / 255 (' + pct2 + '%)';
      $('gauge-b3-val').textContent = frame.b3 + ' / 255 (' + pct3 + '%)';

      $('bridge-crt-screen').textContent = Engine.renderPetsciiArcade(frame);

      state.bridgeLogLines.unshift('RX "' + lineText.trim() + '" -> TX "' + frame.display + '"');
      if (state.bridgeLogLines.length > 12) {
        state.bridgeLogLines.length = 12;
      }
      $('bridge-log').textContent = state.bridgeLogLines.join('\n');
    } catch (err) {
      valBanner.textContent = 'Bridge Frame Error: ' + err.message;
      setHidden(valBanner, false);
    }
  }

  function stepBridgeFrame() {
    var frames = Presets.SERIAL_STREAM_FRAMES;
    var line = frames[state.bridgeIndex % frames.length];
    state.bridgeIndex = (state.bridgeIndex + 1) % frames.length;
    $('bridge-custom-input').value = line;
    processBridgeLine(line);
  }

  function initBridgeTab() {
    stepBridgeFrame();

    $('bridge-step-btn').addEventListener('click', function () {
      stepBridgeFrame();
    });

    $('bridge-stream-btn').addEventListener('click', function (ev) {
      var btn = ev.currentTarget;
      if (state.bridgeTimer !== null) {
        window.clearInterval(state.bridgeTimer);
        state.bridgeTimer = null;
        btn.setAttribute('aria-pressed', 'false');
        btn.textContent = 'Start Stream';
      } else {
        btn.setAttribute('aria-pressed', 'true');
        btn.textContent = 'Pause Stream';
        state.bridgeTimer = window.setInterval(stepBridgeFrame, 900);
      }
    });

    $('bridge-send-btn').addEventListener('click', function () {
      processBridgeLine($('bridge-custom-input').value);
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    initThemes();
    initTabs();
    initConsoleTab();
    init6502Tab();
    initDockTab();
    initBridgeTab();

    loadPreset('PTEST.P8', true);
    run6502Vm();
  });
})();
