/* Zoe Swellmark AM-1 Autonomy Monitor - Deterministic Presets, Scenarios, CAD & BOM Data
 * Non-clinical computational research prototype (advisory_only=True, clinical_action_authorized=False).
 */
(function (root, factory) {
  "use strict";
  if (typeof module === "object" && module.exports) {
    module.exports = factory(require("./am1_engine.js"));
  } else {
    root.AM1Presets = factory(root.AM1Engine);
  }
}(typeof globalThis !== "undefined" ? globalThis : this, function (Engine) {
  "use strict";

  var GOLDEN_10_DATASET = {
    subject: "GOLDEN10",
    session: "TARGET_V1",
    hr_rest_bpm: 70.0,
    cycles: [
      { cycle_idx: 0, t_start_s: 0.0, t_end_s: 1.0, label: "Near-ideal stride", rom_deg: 59.0, peak_flexion_deg: 61.0, assist_torque_nm: 2.0, stance_fraction: 0.60, jerk_norm: 0.05, pain_0_10: 0.5, fatigue_0_10: 1.0, hr_bpm: 82.0, hr_rest_bpm: 70.0, instability_flag: false },
      { cycle_idx: 1, t_start_s: 1.0, t_end_s: 2.0, label: "Mild ROM deviation", rom_deg: 54.0, peak_flexion_deg: 56.0, assist_torque_nm: 6.0, stance_fraction: 0.62, jerk_norm: 0.12, pain_0_10: 1.0, fatigue_0_10: 1.5, hr_bpm: 88.0, hr_rest_bpm: 70.0, instability_flag: false },
      { cycle_idx: 2, t_start_s: 2.0, t_end_s: 3.0, label: "Stance asymmetry", rom_deg: 56.0, peak_flexion_deg: 58.0, assist_torque_nm: 6.0, stance_fraction: 0.74, jerk_norm: 0.12, pain_0_10: 1.0, fatigue_0_10: 2.0, hr_bpm: 90.0, hr_rest_bpm: 70.0, instability_flag: false },
      { cycle_idx: 3, t_start_s: 3.0, t_end_s: 4.0, label: "Elevated knee moment", rom_deg: 52.0, peak_flexion_deg: 54.0, assist_torque_nm: 24.0, stance_fraction: 0.61, jerk_norm: 0.14, pain_0_10: 1.5, fatigue_0_10: 2.5, hr_bpm: 94.0, hr_rest_bpm: 70.0, instability_flag: false },
      { cycle_idx: 4, t_start_s: 4.0, t_end_s: 5.0, label: "Assist timing phase error", rom_deg: 53.0, peak_flexion_deg: 55.0, assist_torque_nm: 8.0, stance_fraction: 0.46, jerk_norm: 0.25, pain_0_10: 1.5, fatigue_0_10: 2.5, hr_bpm: 92.0, hr_rest_bpm: 70.0, instability_flag: false },
      { cycle_idx: 5, t_start_s: 5.0, t_end_s: 6.0, label: "Low passive effort", rom_deg: 58.0, peak_flexion_deg: 60.0, assist_torque_nm: 2.5, stance_fraction: 0.60, jerk_norm: 0.06, pain_0_10: 0.5, fatigue_0_10: 1.0, hr_bpm: 76.0, hr_rest_bpm: 70.0, instability_flag: false },
      { cycle_idx: 6, t_start_s: 6.0, t_end_s: 7.0, label: "High strain effort", rom_deg: 46.0, peak_flexion_deg: 48.0, assist_torque_nm: 16.0, stance_fraction: 0.65, jerk_norm: 0.28, pain_0_10: 3.5, fatigue_0_10: 8.0, hr_bpm: 146.0, hr_rest_bpm: 70.0, instability_flag: false },
      { cycle_idx: 7, t_start_s: 7.0, t_end_s: 8.0, label: "Elevated discomfort/pain", rom_deg: 48.0, peak_flexion_deg: 50.0, assist_torque_nm: 14.0, stance_fraction: 0.63, jerk_norm: 0.24, pain_0_10: 7.5, fatigue_0_10: 6.0, hr_bpm: 118.0, hr_rest_bpm: 70.0, instability_flag: false },
      { cycle_idx: 8, t_start_s: 8.0, t_end_s: 9.0, label: "Stability flag trip", rom_deg: 32.0, peak_flexion_deg: 34.0, assist_torque_nm: 22.0, stance_fraction: 0.72, jerk_norm: 0.50, pain_0_10: 3.0, fatigue_0_10: 5.0, hr_bpm: 110.0, hr_rest_bpm: 70.0, instability_flag: true },
      { cycle_idx: 9, t_start_s: 9.0, t_end_s: 10.0, label: "Late-phase high-bar stride", rom_deg: 60.0, peak_flexion_deg: 62.0, assist_torque_nm: 1.0, stance_fraction: 0.60, jerk_norm: 0.02, pain_0_10: 0.5, fatigue_0_10: 1.0, hr_bpm: 82.0, hr_rest_bpm: 70.0, instability_flag: false }
    ],
    expected: {
      a_05: 0.9,
      a_07: 0.8,
      a_085: 0.4,
      k_uniform: 0.796900000000000,
      k_early: 0.710725166243864,
      k_late: 0.466264868013346
    }
  };

  function makePrng(seed) {
    var s = (seed >>> 0) || 42;
    return function () {
      s = (s * 1664525 + 1013904223) >>> 0;
      return s / 4294967296.0;
    };
  }

  function generateDemoSession(opts) {
    var options = opts || {};
    var seed = typeof options.seed === "number" ? options.seed : 107;
    var subject = options.subject || "SUBJ001";
    var session = options.session || "S_DEMO";
    var pain = typeof options.pain_0_10 === "number" ? options.pain_0_10 : 1.5;
    var fatigue = typeof options.fatigue_0_10 === "number" ? options.fatigue_0_10 : 2.0;
    var comfort = typeof options.comfort_0_10 === "number" ? options.comfort_0_10 : 8.5;
    var failureMode = options.failure_mode || "normal";

    var rng = makePrng(seed);
    var totalSeconds = 300;
    var stepSec = 2;
    var nSamples = Math.floor(totalSeconds / stepSec);
    var timeline = [];
    var pArray = [];
    var flagArray = [];

    for (var i = 0; i < nSamples; i++) {
      var t = i * stepSec;
      var progress = t / totalSeconds;
      var jitter = (rng() - 0.5) * 0.08;

      var romDeg = 55.5 + 3.0 * Math.sin(progress * Math.PI * 2.0) + jitter * 18.0;
      var torqueNm = 7.5 - 3.5 * progress + Math.abs(jitter) * 16.0;
      var stance = 0.60 + 0.025 * Math.cos(progress * 9.0) + jitter * 0.15;
      var jerk = 0.08 + 0.04 * (1.0 - progress) + Math.abs(jitter) * 0.25;
      var speedMps = 0.78 + 0.18 * progress + jitter * 0.3;
      var phase = (t % 2 === 0) ? 0.58 : 0.84;
      var hrBpm = 88.0 + 12.0 * Math.sin(progress * Math.PI) + jitter * 20.0;
      var instab = false;
      var rootCause = "";

      if (t >= 94 && t <= 98) {
        torqueNm = 26.4;
        jerk = 0.58;
        romDeg = 36.0;
        stance = 0.74;
        speedMps = 0.42;
        instab = (t === 96);
        rootCause = "Swing-phase assist torque spike + phase lag (torque=26.4 Nm, jerk=0.58, stance=0.74)";
      } else if (t >= 212 && t <= 216) {
        torqueNm = 23.0;
        jerk = 0.52;
        romDeg = 31.0;
        stance = 0.72;
        speedMps = 0.39;
        instab = (t === 214);
        rootCause = "Heel-strike IMU shock + ROM dip (accel=3.1g, ROM=31.0 deg, CAN status=FAULT)";
      }

      if (failureMode === "mode_a") {
        torqueNm = 0.0;
        romDeg = 49.0 + jitter * 12.0;
        rootCause = instab ? "Mode A active: Exo CAN dropout (IMU/HR fallback active, non-blocking)" : "";
      } else if (failureMode === "mode_b") {
        hrBpm = 70.0;
        jerk = 0.14;
      }

      var cycleInput = {
        rom_deg: Math.max(15.0, Math.min(68.0, romDeg)),
        peak_flexion_deg: Math.max(18.0, Math.min(72.0, romDeg + 2.0)),
        assist_torque_nm: Math.max(0.5, torqueNm),
        stance_fraction: Math.max(0.35, Math.min(0.85, stance)),
        jerk_norm: Math.max(0.01, Math.min(0.95, jerk)),
        pain_0_10: pain,
        fatigue_0_10: fatigue,
        hr_bpm: hrBpm,
        hr_rest_bpm: 70.0,
        instability_flag: instab
      };

      var scored = Engine.scoreKneeGait(cycleInput);
      pArray.push(scored.value);
      flagArray.push(instab);

      timeline.push({
        index: i,
        t_s: t,
        speed_mps: Number(speedMps.toFixed(3)),
        torque_nm: Number(cycleInput.assist_torque_nm.toFixed(2)),
        rom_deg: Number(cycleInput.rom_deg.toFixed(1)),
        gait_phase: Number(phase.toFixed(2)),
        stance_fraction: Number(cycleInput.stance_fraction.toFixed(3)),
        hr_bpm: Number(cycleInput.hr_bpm.toFixed(1)),
        p_value: scored.value,
        components: scored.components.slice(0, 5),
        instability_flag: instab,
        root_cause: rootCause,
        comfort_0_10: comfort
      });
    }

    var sliding = Engine.computeSlidingATau(pArray, flagArray, 10);
    var pins = [];
    for (var j = 0; j < timeline.length; j++) {
      timeline[j].a_05_w = sliding[j].a_05_w;
      timeline[j].a_07_w = sliding[j].a_07_w;
      timeline[j].instability_alert = sliding[j].instability_alert;
      timeline[j].alert_reason = sliding[j].alert_reason;
      if (timeline[j].instability_flag || (sliding[j].instability_alert && (pins.length === 0 || (timeline[j].t_s - pins[pins.length - 1].t_s) >= 16))) {
        pins.push({
          t_s: timeline[j].t_s,
          index: j,
          p_value: timeline[j].p_value,
          a_07_w: sliding[j].a_07_w,
          reason: timeline[j].root_cause || ("Window alert: " + sliding[j].alert_reason)
        });
      }
    }

    return {
      subject: subject,
      session: session,
      failure_mode: failureMode,
      duration_s: totalSeconds,
      timeline: timeline,
      p_values: pArray,
      pins: pins,
      summary: {
        n_samples: timeline.length,
        mean_p: pArray.reduce(function (a, b) { return a + b; }, 0.0) / pArray.length,
        a_05: Engine.aTauFraction(pArray, 0.50),
        a_07: Engine.aTauFraction(pArray, 0.70),
        a_085: Engine.aTauFraction(pArray, 0.85),
        k_uniform: Engine.computeKPhi(pArray, Engine.KernelKind.Uniform, 500),
        k_early: Engine.computeKPhi(pArray, Engine.KernelKind.Early, 500),
        k_late: Engine.computeKPhi(pArray, Engine.KernelKind.Late, 500)
      }
    };
  }

  var UNIVERSAL_DOCK_PRESETS = {
    sit_to_stand_default: {
      symmetry: 0.84,
      smoothness: 0.80,
      rom_deg: 78.0,
      stability: 0.86,
      pain_0_10: 1.5,
      fatigue_0_10: 2.0
    },
    unassisted_gait_default: {
      symmetry: 0.82,
      smoothness: 0.79,
      rom_deg: 51.0,
      effort_stability: 0.84,
      pain_0_10: 1.5,
      fatigue_0_10: 2.5
    },
    trajectory_sessions: [
      { session: "S01", assisted: 0.62, unassisted: 0.44 },
      { session: "S02", assisted: 0.69, unassisted: 0.51 },
      { session: "S03", assisted: 0.75, unassisted: 0.59 },
      { session: "S04", assisted: 0.80, unassisted: 0.66 },
      { session: "S05", assisted: 0.84, unassisted: 0.73 },
      { session: "S06", assisted: 0.88, unassisted: 0.79 }
    ]
  };

  function encodeFloat32LeHex(val) {
    var buf = new ArrayBuffer(4);
    new DataView(buf).setFloat32(0, val, true);
    var u8 = new Uint8Array(buf);
    var s = "";
    for (var i = 0; i < 4; i++) {
      s += u8[i].toString(16).padStart(2, "0").toUpperCase();
    }
    return s;
  }

  function encodeUint32LeHex(val) {
    var buf = new ArrayBuffer(4);
    new DataView(buf).setUint32(0, val >>> 0, true);
    var u8 = new Uint8Array(buf);
    var s = "";
    for (var i = 0; i < 4; i++) {
      s += u8[i].toString(16).padStart(2, "0").toUpperCase();
    }
    return s;
  }

  function encodeUint16LeHex(val) {
    var buf = new ArrayBuffer(2);
    new DataView(buf).setUint16(0, val & 0xFFFF, true);
    var u8 = new Uint8Array(buf);
    return u8[0].toString(16).padStart(2, "0").toUpperCase() + u8[1].toString(16).padStart(2, "0").toUpperCase();
  }

  function encodeInt16LeHex(val) {
    var buf = new ArrayBuffer(2);
    new DataView(buf).setInt16(0, val, true);
    var u8 = new Uint8Array(buf);
    return u8[0].toString(16).padStart(2, "0").toUpperCase() + u8[1].toString(16).padStart(2, "0").toUpperCase();
  }

  function buildSampleUdpStreamHex() {
    // <BBHI10f : version=1, type=0, seq=19, ts=12500ms, ee=(0.32,-0.14,0.45), v=(0.12,0.04,0.01), assist=0.28, force=6.4, dist=0.08, jerk=0.07
    return "0100" + encodeUint16LeHex(19) + encodeUint32LeHex(12500) +
      encodeFloat32LeHex(0.32) + encodeFloat32LeHex(-0.14) + encodeFloat32LeHex(0.45) +
      encodeFloat32LeHex(0.12) + encodeFloat32LeHex(0.04) + encodeFloat32LeHex(0.01) +
      encodeFloat32LeHex(0.28) + encodeFloat32LeHex(6.4) + encodeFloat32LeHex(0.08) + encodeFloat32LeHex(0.07);
  }

  function buildSampleUdpEventHex() {
    // <BBHIIBBH4f : version=1, type=1, seq=20, ts=14900ms, ep=7, event=2, reached=1, flags=6, dur=2.4, path=1.08, assist=0.22, err=1.8
    return "0101" + encodeUint16LeHex(20) + encodeUint32LeHex(14900) + encodeUint32LeHex(7) +
      "0201" + encodeUint16LeHex(6) +
      encodeFloat32LeHex(2.40) + encodeFloat32LeHex(1.08) + encodeFloat32LeHex(0.22) + encodeFloat32LeHex(1.80);
  }

  var CAN_UDP_SAMPLES = {
    can_16b_0x100: encodeUint32LeHex(1250) + encodeUint16LeHex(0x100) + "04" + "00" +
      encodeInt16LeHex(4825) + encodeInt16LeHex(11250) + "00000000",
    can_16b_0x101: encodeUint32LeHex(1255) + encodeUint16LeHex(0x101) + "04" + "00" +
      encodeInt16LeHex(1240) + encodeInt16LeHex(2150) + "00000000",
    can_id_0x102: "0x102 " + encodeUint16LeHex(6250) + "010000000000",
    can_id_0x1ff_fault: "0x1FF 02" + encodeUint16LeHex(88) + "0000000000",
    udp_48b_stream: buildSampleUdpStreamHex(),
    udp_32b_event: buildSampleUdpEventHex()
  };

  var REV_A_SCAD_SOURCE = [
    "// ============================================================================",
    "// Zoe Swellmark AM-1 Autonomy Monitor - Rev A Parametric Enclosure",
    "// ============================================================================",
    "// Non-clinical computational research and instrumentation prototype.",
    "// advisory_only = true | clinical_action_authorized = false | cure_claim = false",
    "// wet_lab_validation_required = true | sentience_claimed = false",
    "// zoe_clone_claimed = false | l5_agi_qualified = false",
    "//",
    "// Outer Envelope: 200.0 x 150.0 x 60.0 mm (Wall = 3.0 mm)",
    "// Body: Z in [0, 57], Lid Top Plate: Z in [57, 60], Lip: Z in [54, 57]",
    "// ============================================================================",
    "",
    "$fn = 48;",
    "",
    "// -- Part selector: \"assembled\", \"body\", \"lid\", \"exploded\" --",
    "PART = \"assembled\";",
    "",
    "// -- Enclosure Outer & Wall Dimensions (mm) --",
    "OUTER_X = 200.0;",
    "OUTER_Y = 150.0;",
    "OUTER_Z = 60.0;",
    "WALL = 3.0;",
    "FLOOR_Z = 3.0;",
    "BODY_Z = 57.0;",
    "LID_Z_MIN = 57.0;",
    "LID_THICK = 3.0;",
    "LIP_Z_MIN = 54.0;",
    "LIP_WALL = 2.0;",
    "LIP_CLEAR = 0.4;",
    "",
    "// -- Corner M3 Screw Bosses --",
    "BOSS_OFFSET = 9.0;",
    "BOSS_R_OUTER = 4.5;",
    "BOSS_R_BORE = 1.6;",
    "BOSS_COORDS = [",
    "    [BOSS_OFFSET, BOSS_OFFSET],",
    "    [OUTER_X - BOSS_OFFSET, BOSS_OFFSET],",
    "    [BOSS_OFFSET, OUTER_Y - BOSS_OFFSET],",
    "    [OUTER_X - BOSS_OFFSET, OUTER_Y - BOSS_OFFSET]",
    "];",
    "LIP_NOTCH_CLEAR_R = 5.5; // >= 5.0 mm radial clearance around boss centers",
    "",
    "// -- RPi 4B (Rotated 90 deg: 56 mm X by 85 mm Y, short port edge at +Y) --",
    "RPI_X0 = 43.0;",
    "RPI_Y0 = 59.0;",
    "RPI_W = 56.0;",
    "RPI_L = 85.0;",
    "STANDOFF_H = 6.0;",
    "STANDOFF_R_OUTER = 3.0;",
    "STANDOFF_R_BORE = 1.35; // M2.5 tap/insert",
    "RPI_STANDOFFS = [",
    "    [46.5, 62.5],",
    "    [95.5, 62.5],",
    "    [46.5, 120.5],",
    "    [95.5, 120.5]",
    "];",
    "",
    "// -- Front Panel Cutouts (Y = 0..3 mm, center Z = 28.0 mm) --",
    "FRONT_Z = 28.0;",
    "PWR_BTN_X = 28.0;",
    "PWR_BTN_DIA = 16.2;",
    "",
    "LED_XS = [52.0, 64.0, 76.0]; // POWER, LOG, CART",
    "LED_DIA = 5.2;",
    "",
    "USBA_X = 104.0;",
    "USBA_W = 15.5;",
    "USBA_H = 8.0;",
    "",
    "DB9_X = 140.0;",
    "DB9_W = 31.0;",
    "DB9_H = 12.5;",
    "",
    "DC_JACK_X = 174.0;",
    "DC_JACK_DIA = 12.2;",
    "",
    "// -- Rear Panel RJ45 Cutout (Y = 147..150 mm) --",
    "RJ45_X = 88.5;",
    "RJ45_Z = 19.0;",
    "RJ45_W = 17.0;",
    "RJ45_H = 14.5;",
    "",
    "// -- Bottom Cart-Mount Bracket Slots (Z = 0..3 mm) --",
    "SLOT_W = 20.0;",
    "SLOT_H = 6.0;",
    "SLOT_CENTERS = [",
    "    [45.0, 45.0],",
    "    [155.0, 45.0]",
    "];",
    "",
    "module front_rect_cutout(cx, cz, w, h) {",
    "    translate([cx - w / 2, -0.5, cz - h / 2])",
    "        cube([w, WALL + 1.0, h]);",
    "}",
    "",
    "module front_circ_cutout(cx, cz, dia) {",
    "    translate([cx, -0.5, cz])",
    "        rotate([-90, 0, 0])",
    "            cylinder(d = dia, h = WALL + 1.0);",
    "}",
    "",
    "module am1_body() {",
    "    difference() {",
    "        union() {",
    "            // Outer shell minus interior cavity",
    "            difference() {",
    "                cube([OUTER_X, OUTER_Y, BODY_Z]);",
    "                translate([WALL, WALL, FLOOR_Z])",
    "                    cube([OUTER_X - 2 * WALL, OUTER_Y - 2 * WALL, BODY_Z - FLOOR_Z + 0.5]);",
    "            }",
    "            // 4 Corner M3 bosses (Z = 3..57)",
    "            for (pt = BOSS_COORDS) {",
    "                translate([pt[0], pt[1], FLOOR_Z])",
    "                    cylinder(r = BOSS_R_OUTER, h = BODY_Z - FLOOR_Z);",
    "            }",
    "            // 4 RPi 4B M2.5 standoffs (Z = 3..9)",
    "            for (pt = RPI_STANDOFFS) {",
    "                translate([pt[0], pt[1], FLOOR_Z])",
    "                    cylinder(r = STANDOFF_R_OUTER, h = STANDOFF_H);",
    "            }",
    "        }",
    "",
    "        // Corner M3 bores",
    "        for (pt = BOSS_COORDS) {",
    "            translate([pt[0], pt[1], FLOOR_Z])",
    "                cylinder(r = BOSS_R_BORE, h = BODY_Z - FLOOR_Z + 0.5);",
    "        }",
    "",
    "        // RPi standoff M2.5 bores",
    "        for (pt = RPI_STANDOFFS) {",
    "            translate([pt[0], pt[1], FLOOR_Z])",
    "                cylinder(r = STANDOFF_R_BORE, h = STANDOFF_H + 0.5);",
    "        }",
    "",
    "        // Front panel cutouts (Y = 0..3, Z = 28)",
    "        front_circ_cutout(PWR_BTN_X, FRONT_Z, PWR_BTN_DIA);",
    "        for (lx = LED_XS) {",
    "            front_circ_cutout(lx, FRONT_Z, LED_DIA);",
    "        }",
    "        front_rect_cutout(USBA_X, FRONT_Z, USBA_W, USBA_H);",
    "        front_rect_cutout(DB9_X, FRONT_Z, DB9_W, DB9_H);",
    "        front_circ_cutout(DC_JACK_X, FRONT_Z, DC_JACK_DIA);",
    "",
    "        // Rear panel RJ45 cutout (Y = 147..150)",
    "        translate([RJ45_X - RJ45_W / 2, OUTER_Y - WALL - 0.5, RJ45_Z - RJ45_H / 2])",
    "            cube([RJ45_W, WALL + 1.0, RJ45_H]);",
    "",
    "        // Bottom cart-mount bracket slots (Z = 0..3)",
    "        for (sc = SLOT_CENTERS) {",
    "            translate([sc[0] - SLOT_W / 2, sc[1] - SLOT_H / 2, -0.5])",
    "                cube([SLOT_W, SLOT_H, FLOOR_Z + 1.0]);",
    "        }",
    "    }",
    "}",
    "",
    "module am1_lid() {",
    "    lip_x0 = WALL + LIP_CLEAR;",
    "    lip_y0 = WALL + LIP_CLEAR;",
    "    lip_w = OUTER_X - 2 * lip_x0;",
    "    lip_l = OUTER_Y - 2 * lip_y0;",
    "",
    "    difference() {",
    "        union() {",
    "            // Top lid plate (Z = 57..60)",
    "            translate([0, 0, LID_Z_MIN])",
    "                cube([OUTER_X, OUTER_Y, LID_THICK]);",
    "",
    "            // Notched inward lip (Z = 54..57)",
    "            difference() {",
    "                translate([lip_x0, lip_y0, LIP_Z_MIN])",
    "                    cube([lip_w, lip_l, LID_Z_MIN - LIP_Z_MIN]);",
    "                translate([lip_x0 + LIP_WALL, lip_y0 + LIP_WALL, LIP_Z_MIN - 0.5])",
    "                    cube([lip_w - 2 * LIP_WALL, lip_l - 2 * LIP_WALL, (LID_Z_MIN - LIP_Z_MIN) + 1.0]);",
    "                // Corner notches clearing corner M3 bosses by >= 5.0 mm",
    "                for (pt = BOSS_COORDS) {",
    "                    translate([pt[0], pt[1], LIP_Z_MIN - 0.5])",
    "                        cylinder(r = LIP_NOTCH_CLEAR_R, h = (LID_Z_MIN - LIP_Z_MIN) + 1.0);",
    "                }",
    "            }",
    "        }",
    "",
    "        // 4 Corner M3 lid screw holes + countersink recess",
    "        for (pt = BOSS_COORDS) {",
    "            translate([pt[0], pt[1], LID_Z_MIN - 0.5])",
    "                cylinder(r = BOSS_R_BORE + 0.1, h = LID_THICK + 1.0);",
    "            translate([pt[0], pt[1], OUTER_Z - 1.2])",
    "                cylinder(r1 = BOSS_R_BORE + 0.1, r2 = 3.2, h = 1.3);",
    "        }",
    "    }",
    "}",
    "",
    "// Reference component keep-out ghosts (preview only)",
    "module internal_keepouts_ghost() {",
    "    // RPi 4B PCB: X in [43, 99], Y in [59, 144], Z in [9, 11]",
    "    %translate([RPI_X0, RPI_Y0, FLOOR_Z + STANDOFF_H])",
    "        cube([RPI_W, RPI_L, 2.0]);",
    "    // Waveshare RS485 CAN HAT: X in [43, 99], Y in [59, 124], Z in [21, 39]",
    "    %translate([RPI_X0, RPI_Y0, 21.0])",
    "        cube([56.0, 65.0, 18.0]);",
    "    // Murata OKI-78SR-5/3.0 carrier: X in [125, 160], Y in [85, 107], Z in [3, 24]",
    "    %translate([125.0, 85.0, 3.0])",
    "        cube([35.0, 22.0, 21.0]);",
    "}",
    "",
    "if (PART == \"body\") {",
    "    am1_body();",
    "} else if (PART == \"lid\") {",
    "    am1_lid();",
    "} else if (PART == \"exploded\") {",
    "    am1_body();",
    "    translate([0, 0, 20.0]) am1_lid();",
    "    internal_keepouts_ghost();",
    "} else {",
    "    am1_body();",
    "    am1_lid();",
    "    internal_keepouts_ghost();",
    "}"
  ].join("\n");

  var REV_A_BOM_CSV = [
    "item_id,subsystem,part_name,manufacturer_or_spec,qty,unit_usd,ext_usd,interface_or_pinout,notes",
    "AM1-01,Compute,Raspberry Pi 4 Model B 4GB,Raspberry Pi Foundation (BCM2711 4GB RAM),1,55.00,55.00,40-pin GPIO + GbE RJ45 + USB 3.0,\"Rotated 90 deg on 6 mm M2.5 standoffs; short port edge faces +Y rear RJ45 cutout\"",
    "AM1-02,Compute,Industrial microSD Card 32GB (OS/Root),Swissbit / SanDisk Industrial UHS-I A1,1,14.00,14.00,microSD Slot,\"Read-mostly rootfs with local /var/lib/am1 spool\"",
    "AM1-03,CAN Interface,Waveshare RS485 CAN HAT,Waveshare (MCP2515 SPI CAN + TJA1050/SN65HVD230),1,16.50,16.50,\"SPI0 (CE0/GPIO8, INT GPIO25); 120 Ohm jumper\",\"Configured strictly listen-only at 500 kbps CAN 2.0A\"",
    "AM1-04,Power,DC/DC Buck Converter 5V 3A,Murata OKI-78SR-5/3.0-W36-C (7-36V in to 5V 3A out),1,8.50,8.50,\"Vin 12-24V DC -> +5V/GND to RPi 5V pin\",\"Mounted X in [125,160], Y in [85,107], Z in [3,24]\"",
    "AM1-05,Power,Medical-Grade AC/DC PSU 19V 60W (Option),Mean Well GSM60A19-P1J (IEC 60601-1 2xMOPP),1,34.00,34.00,5.5 x 2.1 mm DC Barrel Plug (center positive),\"Recommended for clinical cart lab/pilot evaluation\"",
    "AM1-06,Power,Panel-Mount DC Barrel Jack Receptacle,Switchcraft / Kycon 5.5 x 2.1 mm Threaded Metal,1,3.20,3.20,\"Center +V (12-24V DC), Sleeve GND\",\"Fits 12.2 mm front-panel cutout at X=174.0, Z=28.0\"",
    "AM1-07,Storage,Panel-Mount USB-A Pigtail Cable (0.3 m),USB 3.0 Type-A Female Panel Mount to Male A,1,6.50,6.50,RPi USB 3.0 Blue Port -> Front Panel,\"Fits 15.5 x 8.0 mm front-panel cutout at X=104.0, Z=28.0\"",
    "AM1-08,Storage,Autonomy Cartridge USB 3.0 Drive 32GB,Kingston / Transcend Industrial 32GB USB 3.0,2,12.00,24.00,USB-A Front Receptacle (Volume label AM1_CART),\"One active cartridge + one spare swap unit\"",
    "AM1-09,CAN Interface,Panel-Mount DB9 Female CAN Receptacle,Amphenol / NorComp 9-Pin D-Sub Female + Strain Relief,1,4.80,4.80,\"CiA 303-1: Pin 2 CAN_L, Pin 3 GND, Pin 7 CAN_H\",\"Fits 31.0 x 12.5 mm front-panel cutout at X=140.0, Z=28.0\"",
    "AM1-10,CAN Interface,120 Ohm CAN Termination Resistor Pack,1/4W 1% Metal Film (120 Ohm) + Jumper Shunt,2,0.40,0.80,CAN_H <-> CAN_L bus end,\"Use only when AM-1 sits at physical bus end\"",
    "AM1-11,Front Panel UI,16 mm IP67 Momentary Pushbutton,Stainless 16 mm Momentary Ring/Dot Switch,1,6.90,6.90,GPIO5 (active-low to GND with internal pull-up),\"Fits 16.2 mm front-panel cutout at X=28.0, Z=28.0\"",
    "AM1-12,Front Panel UI,5 mm Status LEDs (Green/Blue/Amber),Kingbright 5 mm T-1 3/4 Diffused LEDs + Bezels,3,0.90,2.70,\"GPIO17 POWER (Grn), GPIO27 LOG (Blu), GPIO22 CART (Amb)\",\"Fits 3x 5.2 mm cutouts at X=52.0, 64.0, 76.0, Z=28.0\"",
    "AM1-13,Front Panel UI,Current-Limiting Resistors (330-1k Ohm),Yageo 1/4W 1% Axial Resistors (470 Ohm nominal),5,0.10,0.50,Series between GPIO17/27/22 and LED anodes,\"Limits GPIO current to ~3-5 mA at 3.3V\"",
    "AM1-14,Front Panel UI,GPIO17/27/22/GPIO5 Ribbon Harness,22 AWG 6-Conductor JST-XH / Female 0.1 in Header,1,3.50,3.50,\"Pin11=GPIO17, Pin13=GPIO27, Pin15=GPIO22, Pin29=GPIO5, GND\",\"Keyed harness from RPi GPIO header to front panel\"",
    "AM1-15,Network,Rear Panel RJ45 Cat6 Strain-Relief Coupler,Panel / Short Cat6 Patch (0.15 m),1,4.20,4.20,\"RPi GbE RJ45 -> Rear Cutout (X=88.5, Z=19.0)\",\"Used for local loopback/VLAN arm-robot UDP port 45000\"",
    "AM1-16,Aux Sensors,Bilateral Foot IMU Pods (Pair),BLE 5.0 6-DOF Wearable IMU (100 Hz stream),1,110.00,110.00,BLE GATT -> RPi Bluetooth 5.0,\"Optional gait phase / impact redundancy\"",
    "AM1-17,Aux Sensors,Optical/Chest Heart-Rate Strap,Polar H10 or Verity Sense (BLE HR 0x180D),1,89.00,89.00,BLE HR Profile 0x180D -> RPi Bluetooth,\"Optional effort/comfort telemetry; fallback HR=70 bpm\"",
    "AM1-18,Enclosure,AM-1 Rev A 3D-Printed Enclosure (Body + Lid),\"PETG-CF or ABS (200 x 150 x 60 mm, 3 mm wall)\",1,18.00,18.00,\"Body Z=[0,57], Lid Z=[57,60], Lip Z=[54,57]\",\"Generated from cad/am1_enclosure_body.stl and lid STL\"",
    "AM1-19,Mechanical,Fastener & Cart-Mount Hardware Kit,4x M3x12 CSK + 4x M2.5x6 + 2x M5 Cart Bolts/Straps,1,6.50,6.50,\"Corner M3 bosses + RPi M2.5 standoffs + 20x6 mm floor slots\",\"Slots at (45,45) and (155,45) clear RPi by 11.0 mm\""
  ].join("\n");

  return {
    GOLDEN_10_DATASET: GOLDEN_10_DATASET,
    UNIVERSAL_DOCK_PRESETS: UNIVERSAL_DOCK_PRESETS,
    CAN_UDP_SAMPLES: CAN_UDP_SAMPLES,
    REV_A_SCAD_SOURCE: REV_A_SCAD_SOURCE,
    REV_A_BOM_CSV: REV_A_BOM_CSV,
    generateDemoSession: generateDemoSession
  };
}));
