/* Zoe Swellmark AM-1 Autonomy Monitor - Deterministic Scoring, A_tau, and Binary Decoder Engine
 * Non-clinical computational research prototype (advisory_only=True, clinical_action_authorized=False).
 */
(function (root, factory) {
  "use strict";
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.AM1Engine = factory();
  }
}(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var CONSTITUTIONAL_INVARIANTS = Object.freeze({
    advisory_only: true,
    clinical_action_authorized: false,
    cure_claim: false,
    wet_lab_validation_required: true,
    sentience_claimed: false,
    zoe_clone_claimed: false,
    l5_agi_qualified: false,
    ok_without_it: true
  });

  var KNEE_GAIT_WEIGHTS = Object.freeze([1.0 / 3.0, 2.0 / 9.0, 1.0 / 6.0, 1.0 / 6.0, 1.0 / 9.0]);
  var ANKLE_GAIT_WEIGHTS = Object.freeze([0.30, 0.25, 0.20, 0.15, 0.10]);
  var ARM_REACH_WEIGHTS = Object.freeze([0.30, 0.25, 0.20, 0.15, 0.10]);
  var WC_DRIVE_WEIGHTS = Object.freeze([0.35, 0.25, 0.15, 0.15, 0.10]);
  var FUNCTIONAL_TASK_WEIGHTS = Object.freeze([0.35, 0.25, 0.15, 0.15, 0.10]);
  var SIT_TO_STAND_WEIGHTS = Object.freeze([0.25, 0.20, 0.20, 0.20, 0.15]);
  var UNASSISTED_GAIT_WEIGHTS = Object.freeze([0.25, 0.20, 0.25, 0.15, 0.15]);

  var KernelKind = Object.freeze({
    Uniform: "Uniform",
    Early: "Early",
    Late: "Late"
  });

  function clamp01(x) {
    if (typeof x !== "number" || !Number.isFinite(x)) {
      return 0.0;
    }
    if (x < 0.0) {
      return 0.0;
    }
    if (x > 1.0) {
      return 1.0;
    }
    return x;
  }

  function numOr(val, fallback) {
    if (val === undefined || val === null) {
      return fallback;
    }
    return typeof val === "number" ? val : fallback;
  }

  function makeWeightedScore(rawComponents, weights) {
    if (!Array.isArray(rawComponents) || !Array.isArray(weights)) {
      throw new Error("rawComponents and weights must be arrays");
    }
    if (rawComponents.length !== weights.length || rawComponents.length < 1 || rawComponents.length > 8) {
      throw new Error("component and weight vectors must have identical length in [1, 8]");
    }
    var weightSum = 0.0;
    var i;
    for (i = 0; i < weights.length; i++) {
      if (typeof weights[i] !== "number" || !Number.isFinite(weights[i]) || weights[i] < 0.0) {
        throw new Error("weights must be finite and non-negative");
      }
      weightSum += weights[i];
    }
    if (Math.abs(weightSum - 1.0) > 1e-9) {
      throw new Error("weights must sum to 1.0 within 1e-9");
    }
    var components = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0];
    var total = 0.0;
    for (i = 0; i < rawComponents.length; i++) {
      var c = clamp01(rawComponents[i]);
      components[i] = c;
      total += c * weights[i];
    }
    return {
      value: clamp01(total),
      components: components,
      n_components: rawComponents.length
    };
  }

  function computeTransferComparison(assisted, unassisted) {
    var assistedScore = assisted && typeof assisted.value === "number" ? clamp01(assisted.value) : 0.0;
    var unassistedScore = unassisted && typeof unassisted.value === "number" ? clamp01(unassisted.value) : 0.0;
    var transferDelta = assistedScore - unassistedScore;
    var retentionRatio = assistedScore > 1e-9 ? clamp01(unassistedScore / assistedScore) : 0.0;
    return {
      assisted_score: assistedScore,
      unassisted_score: unassistedScore,
      transfer_delta: transferDelta,
      retention_ratio: retentionRatio
    };
  }

  function scoreKneeGait(input) {
    var inp = input || {};
    var romDeg = numOr(inp.rom_deg, 0.0);
    var assistTorqueNm = numOr(inp.assist_torque_nm, 0.0);
    var stanceFraction = numOr(inp.stance_fraction, 0.60);
    var jerkNorm = numOr(inp.jerk_norm, 0.0);
    var pain = numOr(inp.pain_0_10, 0.0);
    var fatigue = numOr(inp.fatigue_0_10, 0.0);
    var hrBpm = numOr(inp.hr_bpm, 75.0);
    var hrRestBpm = numOr(inp.hr_rest_bpm, 70.0);
    var instabilityFlag = Boolean(inp.instability_flag);

    var c0 = 1.0 - clamp01(Math.abs(assistTorqueNm) / 40.0);
    var c1 = clamp01(romDeg / 60.0);
    var c2 = clamp01(1.0 - Math.abs(stanceFraction - 0.60) / 0.40);
    var smoothBase = clamp01(1.0 - jerkNorm);
    var c3 = instabilityFlag ? 0.25 * smoothBase : smoothBase;
    var c4 = 0.4 * clamp01(1.0 - pain / 10.0) +
             0.3 * clamp01(1.0 - fatigue / 10.0) +
             0.3 * (1.0 - clamp01((hrBpm - hrRestBpm) / 80.0));

    return makeWeightedScore([c0, c1, c2, c3, c4], KNEE_GAIT_WEIGHTS);
  }

  function scoreAnkleGait(input) {
    var inp = input || {};
    var dorsiflexion = numOr(inp.dorsiflexion_rom_deg, 0.0);
    var pushoff = numOr(inp.plantarflexion_pushoff_nm, 0.0);
    var assistTorque = numOr(inp.assist_torque_nm, 0.0);
    var clearance = numOr(inp.foot_clearance_cm, 0.0);
    var symmetry = numOr(inp.symmetry_ratio, 1.0);
    var smoothness = numOr(inp.smoothness, 1.0);
    var instabilityFlag = Boolean(inp.instability_flag);

    var c0 = 1.0 - clamp01(Math.abs(assistTorque) / 25.0);
    var c1 = clamp01(dorsiflexion / 25.0);
    var c2 = 0.5 * clamp01(pushoff / 35.0) + 0.5 * clamp01(clearance / 3.5);
    var c3 = clamp01(symmetry);
    var c4 = instabilityFlag ? 0.25 * clamp01(smoothness) : clamp01(smoothness);
    return makeWeightedScore([c0, c1, c2, c3, c4], ANKLE_GAIT_WEIGHTS);
  }

  function scoreArmReach(episode) {
    var ep = episode || {};
    var targetReached = Boolean(ep.target_reached);
    var pathLengthRatio = numOr(ep.path_length_ratio, 1.0);
    var assistFraction = numOr(ep.assist_fraction, 0.0);
    var accuracyErrCm = numOr(ep.accuracy_err_cm, 0.0);
    var jerkNorm = numOr(ep.jerk_norm, 0.0);

    var c0 = 1.0 - clamp01(assistFraction);
    var c1 = targetReached ? 1.0 : 0.25;
    var c2 = pathLengthRatio <= 1.0 ? 1.0 : clamp01(1.0 / pathLengthRatio);
    var c3 = clamp01(1.0 - accuracyErrCm / 15.0);
    var c4 = clamp01(1.0 - jerkNorm);
    return makeWeightedScore([c0, c1, c2, c3, c4], ARM_REACH_WEIGHTS);
  }

  function scoreWcDrive(input) {
    var inp = input || {};
    var indepDist = numOr(inp.independent_distance_m, 0.0);
    var totalDist = numOr(inp.total_distance_m, 0.0);
    var interventions = numOr(inp.intervention_count, 0);
    var nearMisses = numOr(inp.collision_near_misses, 0);
    var pathSmooth = numOr(inp.path_smoothness, 1.0);
    var balance = numOr(inp.steering_effort_balance, 1.0);
    var comfort = numOr(inp.comfort_score, 1.0);

    var c0 = totalDist > 1e-6 ? clamp01(indepDist / totalDist) : 0.0;
    var c1 = clamp01(1.0 - interventions / 5.0);
    var c2 = clamp01(1.0 - nearMisses / 4.0);
    var c3 = clamp01(pathSmooth);
    var c4 = clamp01(0.5 * balance + 0.5 * comfort);
    return makeWeightedScore([c0, c1, c2, c3, c4], WC_DRIVE_WEIGHTS);
  }

  function scoreFunctionalTask(input) {
    var inp = input || {};
    var completion = numOr(inp.completion_fraction, 0.0);
    var cues = numOr(inp.cue_assistance_level, 0);
    var dur = numOr(inp.duration_s, 1.0);
    var targetDur = numOr(inp.target_duration_s, 1.0);
    var flags = numOr(inp.safety_flags, 0);
    var pain = numOr(inp.pain_0_10, 0.0);

    var c0 = clamp01(1.0 - cues / 5.0);
    var c1 = clamp01(completion);
    var c2 = (targetDur > 0.0 && dur <= targetDur) ? 1.0 : (dur > 0.0 ? clamp01(targetDur / dur) : 0.0);
    var c3 = clamp01(1.0 - flags / 3.0);
    var c4 = clamp01(1.0 - pain / 10.0);
    return makeWeightedScore([c0, c1, c2, c3, c4], FUNCTIONAL_TASK_WEIGHTS);
  }

  function scoreSitToStand(input) {
    var inp = input || {};
    var symmetry = numOr(inp.symmetry, 1.0);
    var smoothness = numOr(inp.smoothness, 1.0);
    var romDeg = numOr(inp.rom_deg, 90.0);
    var stability = numOr(inp.stability, 1.0);
    var pain = numOr(inp.pain_0_10, 0.0);
    var fatigue = numOr(inp.fatigue_0_10, 0.0);

    var c0 = clamp01(symmetry);
    var c1 = clamp01(smoothness);
    var c2 = clamp01(romDeg / 90.0);
    var c3 = clamp01(stability);
    var c4 = 0.5 * clamp01(1.0 - pain / 10.0) + 0.5 * clamp01(1.0 - fatigue / 10.0);
    return makeWeightedScore([c0, c1, c2, c3, c4], SIT_TO_STAND_WEIGHTS);
  }

  function scoreUnassistedGait(input) {
    var inp = input || {};
    var symmetry = numOr(inp.symmetry, 1.0);
    var smoothness = numOr(inp.smoothness, 1.0);
    var romDeg = numOr(inp.rom_deg, 60.0);
    var effortStability = numOr(inp.effort_stability, 1.0);
    var pain = numOr(inp.pain_0_10, 0.0);
    var fatigue = numOr(inp.fatigue_0_10, 0.0);

    var c0 = clamp01(symmetry);
    var c1 = clamp01(smoothness);
    var c2 = clamp01(romDeg / 60.0);
    var c3 = clamp01(effortStability);
    var c4 = 0.5 * clamp01(1.0 - pain / 10.0) + 0.5 * clamp01(1.0 - fatigue / 10.0);
    return makeWeightedScore([c0, c1, c2, c3, c4], UNASSISTED_GAIT_WEIGHTS);
  }

  function aTauCount(p, tau) {
    if (!Array.isArray(p) || p.length === 0 || typeof tau !== "number" || !Number.isFinite(tau)) {
      return 0;
    }
    var count = 0;
    for (var i = 0; i < p.length; i++) {
      if (p[i] > tau) {
        count += 1;
      }
    }
    return count;
  }

  function aTauFraction(p, tau) {
    if (!Array.isArray(p) || p.length === 0) {
      return 0.0;
    }
    return aTauCount(p, tau) / p.length;
  }

  function rawGaussian(tau, mu, sigma) {
    var z = (tau - mu) / sigma;
    return Math.exp(-0.5 * z * z);
  }

  var KERNEL_CACHE = {};

  function getKernelNorm(kind) {
    if (KERNEL_CACHE[kind]) {
      return KERNEL_CACHE[kind];
    }
    var N = 1000;
    var mu = kind === KernelKind.Early ? 0.70 : 0.85;
    var sigma = 0.12;
    var sum = 0.0;
    var k;
    for (k = 0; k < N; k++) {
      var tau = (k + 0.5) / N;
      sum += rawGaussian(tau, mu, sigma);
    }
    var norm = sum / N;
    KERNEL_CACHE[kind] = { mu: mu, sigma: sigma, norm: norm };
    return KERNEL_CACHE[kind];
  }

  function kernelPhiPrime(kind, tau) {
    if (tau < 0.0 || tau > 1.0) {
      return 0.0;
    }
    if (kind === KernelKind.Uniform) {
      return 1.0;
    }
    var info = getKernelNorm(kind);
    return rawGaussian(tau, info.mu, info.sigma) / info.norm;
  }

  function kernelPhi(kind, tau) {
    if (tau <= 0.0) {
      return 0.0;
    }
    if (tau >= 1.0) {
      return 1.0;
    }
    if (kind === KernelKind.Uniform) {
      return clamp01(tau);
    }
    var info = getKernelNorm(kind);
    var N = 1000;
    var totalSum = 0.0;
    var partialSum = 0.0;
    for (var k = 0; k < N; k++) {
      var t = (k + 0.5) / N;
      var val = rawGaussian(t, info.mu, info.sigma);
      totalSum += val;
      if (t <= tau) {
        partialSum += val;
      }
    }
    return totalSum > 0.0 ? clamp01(partialSum / totalSum) : 0.0;
  }

  function computeKPhi(p, kind, gridSteps) {
    var steps = typeof gridSteps === "number" && gridSteps > 0 ? Math.floor(gridSteps) : 1000;
    if (!Array.isArray(p) || p.length === 0) {
      return 0.0;
    }
    var weights = new Array(steps);
    var weightSum = 0.0;
    var k;
    for (k = 0; k < steps; k++) {
      var tauK = (k + 0.5) / steps;
      var w = kernelPhiPrime(kind, tauK);
      weights[k] = w;
      weightSum += w;
    }
    if (weightSum <= 0.0) {
      return 0.0;
    }
    var integral = 0.0;
    for (k = 0; k < steps; k++) {
      var tau = (k + 0.5) / steps;
      integral += (weights[k] / weightSum) * aTauFraction(p, tau);
    }
    return clamp01(integral);
  }

  function computeSlidingATau(p, instabilityFlags, windowSize) {
    var wSize = typeof windowSize === "number" && windowSize >= 1 ? Math.floor(windowSize) : 10;
    if (!Array.isArray(p) || p.length === 0) {
      return [];
    }
    var flags = Array.isArray(instabilityFlags) ? instabilityFlags : [];
    var out = [];
    for (var i = 0; i < p.length; i++) {
      var start = Math.max(0, i + 1 - wSize);
      var sliceP = p.slice(start, i + 1);
      var hasFlag = false;
      for (var j = start; j <= i; j++) {
        if (flags[j]) {
          hasFlag = true;
          break;
        }
      }
      var a05 = aTauFraction(sliceP, 0.50);
      var a07 = aTauFraction(sliceP, 0.70);
      var kUni = computeKPhi(sliceP, KernelKind.Uniform, 200);
      var kEarly = computeKPhi(sliceP, KernelKind.Early, 200);
      var kLate = computeKPhi(sliceP, KernelKind.Late, 200);

      var alert = false;
      var reason = "";
      if (hasFlag) {
        alert = true;
        reason = "kinematic_instability_flag";
      } else if (sliceP.length >= Math.min(wSize, 4) && a05 < 0.40) {
        alert = true;
        reason = "low_bandpass_a05";
      } else if (i >= 3 && (out[i - 1].a_07_w - a07) >= 0.30) {
        alert = true;
        reason = "sharp_a07_drop";
      }

      out.push({
        end_index: i,
        a_05_w: a05,
        a_07_w: a07,
        k_uniform: kUni,
        k_early: kEarly,
        k_late: kLate,
        instability_alert: alert,
        alert_reason: reason
      });
    }
    return out;
  }

  function parseHexBytes(hexInput) {
    if (typeof hexInput !== "string") {
      return { ok: false, error: "Input must be a hex string" };
    }
    var cleaned = hexInput.replace(/0x/gi, " ").replace(/[^0-9a-fA-F]/g, "");
    if (cleaned.length === 0 || (cleaned.length % 2) !== 0) {
      return { ok: false, error: "Hex payload must have an even non-zero number of hex characters" };
    }
    var bytes = new Uint8Array(cleaned.length / 2);
    for (var i = 0; i < bytes.length; i++) {
      bytes[i] = parseInt(cleaned.substr(i * 2, 2), 16);
    }
    return { ok: true, bytes: bytes };
  }

  function decodeCanPayload(canId, dlc, dataBytes) {
    var dv = new DataView(dataBytes.buffer, dataBytes.byteOffset, dataBytes.byteLength);
    var fields = {};
    var summary = "";
    if (canId === 0x100) {
      if (dataBytes.length < 4) {
        return { ok: false, error: "0x100 requires at least 4 data bytes" };
      }
      var angleDeg = dv.getInt16(0, true) / 100.0;
      var velDps = dv.getInt16(2, true) / 100.0;
      fields = {
        frame_name: "KNEE_KINEMATICS",
        angle_deg: angleDeg,
        vel_dps: velDps
      };
      summary = "Knee angle " + angleDeg.toFixed(2) + " deg, angular velocity " + velDps.toFixed(2) + " deg/s";
    } else if (canId === 0x101) {
      if (dataBytes.length < 4) {
        return { ok: false, error: "0x101 requires at least 4 data bytes" };
      }
      var torqueNm = dv.getInt16(0, true) / 100.0;
      var currentMa = dv.getInt16(2, true);
      fields = {
        frame_name: "MOTOR_TORQUE_CURRENT",
        torque_nm: torqueNm,
        current_ma: currentMa
      };
      summary = "Assist torque " + torqueNm.toFixed(2) + " Nm, motor current " + currentMa + " mA";
    } else if (canId === 0x102) {
      if (dataBytes.length < 3) {
        return { ok: false, error: "0x102 requires at least 3 data bytes" };
      }
      var phase = dv.getUint16(0, true) / 10000.0;
      var footContact = dataBytes[2];
      fields = {
        frame_name: "GAIT_PHASE_CONTACT",
        gait_phase_0_1: phase,
        foot_contact: footContact
      };
      summary = "Gait phase " + phase.toFixed(4) + ", foot contact=" + footContact;
    } else if (canId === 0x103) {
      if (dataBytes.length < 3) {
        return { ok: false, error: "0x103 requires at least 3 data bytes" };
      }
      fields = {
        frame_name: "ASSIST_MODE_GAIN",
        assist_mode: dataBytes[0],
        pattern_id: dataBytes[1],
        gain_pct: dataBytes[2]
      };
      summary = "Assist mode=" + dataBytes[0] + ", pattern=" + dataBytes[1] + ", gain=" + dataBytes[2] + "%";
    } else if (canId === 0x10F) {
      if (dataBytes.length < 4) {
        return { ok: false, error: "0x10F requires at least 4 data bytes" };
      }
      var exoClockMs = dv.getUint32(0, true);
      fields = {
        frame_name: "EXO_CLOCK_SYNC",
        exo_clock_ms: exoClockMs
      };
      summary = "Exoskeleton clock " + exoClockMs + " ms";
    } else if (canId === 0x1FF) {
      if (dataBytes.length < 3) {
        return { ok: false, error: "0x1FF requires at least 3 data bytes" };
      }
      var statusFlags = dataBytes[0];
      var seq = dv.getUint16(1, true);
      var statusOk = (statusFlags & 0x01) !== 0 && (statusFlags & 0x02) === 0;
      fields = {
        frame_name: "STATUS_HEARTBEAT",
        status_flags: statusFlags,
        status_ok: statusOk,
        instability_fault: (statusFlags & 0x02) !== 0,
        seq: seq
      };
      summary = "Status=0x" + statusFlags.toString(16).padStart(2, "0") + " (" + (statusOk ? "OK" : "FAULT/INSTABILITY") + "), seq=" + seq;
    } else {
      return { ok: false, error: "Unsupported CAN ID 0x" + canId.toString(16).toUpperCase() + " (expected 0x100..0x1FF)" };
    }
    return {
      ok: true,
      can_id_hex: "0x" + canId.toString(16).toUpperCase().padStart(3, "0"),
      dlc: dlc,
      fields: fields,
      summary: summary
    };
  }

  function decodeCanPacket(rawText) {
    if (typeof rawText !== "string" || !rawText.trim()) {
      return { ok: false, error: "Enter a 16-byte Am1CanFrameRecord hex string or '<CAN_ID> <8B hex>'" };
    }
    var trimmed = rawText.trim();
    var idPrefixMatch = trimmed.match(/^(?:0x)?(1[0-9a-fA-F]{2})\s*[:,\s]\s*(.+)$/);
    if (idPrefixMatch) {
      var parsedId = parseInt(idPrefixMatch[1], 16);
      var parsedPayload = parseHexBytes(idPrefixMatch[2]);
      if (!parsedPayload.ok) {
        return parsedPayload;
      }
      var payloadBytes = new Uint8Array(8);
      var copyLen = Math.min(8, parsedPayload.bytes.length);
      payloadBytes.set(parsedPayload.bytes.subarray(0, copyLen));
      var decodedShort = decodeCanPayload(parsedId, copyLen, payloadBytes);
      if (!decodedShort.ok) {
        return decodedShort;
      }
      decodedShort.format = "CAN ID + Data Bytes";
      return decodedShort;
    }

    var parsedRecord = parseHexBytes(trimmed);
    if (!parsedRecord.ok) {
      return parsedRecord;
    }
    var bytes = parsedRecord.bytes;
    if (bytes.length === 16) {
      var dv = new DataView(bytes.buffer, bytes.byteOffset, 16);
      var timestampMs = dv.getUint32(0, true);
      var canId = dv.getUint16(4, true);
      var dlc = bytes[6];
      var flags = bytes[7];
      var dataSlice = bytes.subarray(8, 16);
      var decodedRec = decodeCanPayload(canId, dlc, dataSlice);
      if (!decodedRec.ok) {
        return decodedRec;
      }
      decodedRec.format = "16B Am1CanFrameRecord";
      decodedRec.timestamp_ms = timestampMs;
      decodedRec.flags = flags;
      decodedRec.fault_flag = (flags & 0x01) !== 0;
      return decodedRec;
    }
    return {
      ok: false,
      error: "Expected 16 bytes (32 hex chars) for Am1CanFrameRecord or '0x100 <hex bytes>', got " + bytes.length + " bytes"
    };
  }

  function decodeUdpPacket(rawText) {
    var parsed = parseHexBytes(rawText);
    if (!parsed.ok) {
      return parsed;
    }
    var bytes = parsed.bytes;
    if (bytes.length !== 48 && bytes.length !== 32) {
      return {
        ok: false,
        error: "Expected 48B RobotStreamPacket or 32B RobotEventPacket, got " + bytes.length + " bytes"
      };
    }
    var dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.length);
    var version = bytes[0];
    var packetType = bytes[1];
    var seq = dv.getUint16(2, true);
    var timestampMs = dv.getUint32(4, true);

    if (bytes.length === 48 && packetType === 0) {
      var streamFields = {
        version: version,
        packet_type: packetType,
        seq: seq,
        timestamp_ms: timestampMs,
        ee_x_m: dv.getFloat32(8, true),
        ee_y_m: dv.getFloat32(12, true),
        ee_z_m: dv.getFloat32(16, true),
        vx_mps: dv.getFloat32(20, true),
        vy_mps: dv.getFloat32(24, true),
        vz_mps: dv.getFloat32(28, true),
        assist_fraction: dv.getFloat32(32, true),
        force_n: dv.getFloat32(36, true),
        target_dist_m: dv.getFloat32(40, true),
        jerk_metric: dv.getFloat32(44, true)
      };
      return {
        ok: true,
        format: "48B RobotStreamPacket (type=0)",
        fields: streamFields,
        summary: "v" + version + " seq=" + seq + " t=" + timestampMs + "ms EE=(" +
          streamFields.ee_x_m.toFixed(3) + ", " + streamFields.ee_y_m.toFixed(3) + ", " + streamFields.ee_z_m.toFixed(3) + ")m assist=" +
          (streamFields.assist_fraction * 100).toFixed(1) + "%"
      };
    }

    if (bytes.length === 32 && packetType === 1) {
      var episodeId = dv.getUint32(8, true);
      var eventCode = bytes[12];
      var targetReached = bytes[13] !== 0;
      var flags = dv.getUint16(14, true);
      var durationS = dv.getFloat32(16, true);
      var pathLengthRatio = dv.getFloat32(20, true);
      var assistFrac = dv.getFloat32(24, true);
      var accuracyErrCm = dv.getFloat32(28, true);
      var armScore = scoreArmReach({
        episode_id: episodeId,
        duration_s: durationS,
        target_reached: targetReached,
        path_length_ratio: pathLengthRatio,
        assist_fraction: assistFrac,
        accuracy_err_cm: accuracyErrCm,
        jerk_norm: Math.min(1.0, (flags & 0xFF) / 100.0)
      });
      return {
        ok: true,
        format: "32B RobotEventPacket (type=1)",
        fields: {
          version: version,
          packet_type: packetType,
          seq: seq,
          timestamp_ms: timestampMs,
          episode_id: episodeId,
          event_code: eventCode,
          target_reached: targetReached,
          flags: flags,
          duration_s: durationS,
          path_length_ratio: pathLengthRatio,
          assist_fraction: assistFrac,
          accuracy_err_cm: accuracyErrCm,
          arm_reach_p: armScore.value
        },
        summary: "Episode #" + episodeId + " reached=" + targetReached + " dur=" + durationS.toFixed(2) +
          "s err=" + accuracyErrCm.toFixed(2) + "cm -> ArmReach p=" + armScore.value.toFixed(4)
      };
    }

    return {
      ok: false,
      error: "Byte length (" + bytes.length + ") and packet_type (" + packetType + ") mismatch (48B requires type=0, 32B requires type=1)"
    };
  }

  return {
    CONSTITUTIONAL_INVARIANTS: CONSTITUTIONAL_INVARIANTS,
    KNEE_GAIT_WEIGHTS: KNEE_GAIT_WEIGHTS,
    ANKLE_GAIT_WEIGHTS: ANKLE_GAIT_WEIGHTS,
    ARM_REACH_WEIGHTS: ARM_REACH_WEIGHTS,
    WC_DRIVE_WEIGHTS: WC_DRIVE_WEIGHTS,
    FUNCTIONAL_TASK_WEIGHTS: FUNCTIONAL_TASK_WEIGHTS,
    SIT_TO_STAND_WEIGHTS: SIT_TO_STAND_WEIGHTS,
    UNASSISTED_GAIT_WEIGHTS: UNASSISTED_GAIT_WEIGHTS,
    KernelKind: KernelKind,
    clamp01: clamp01,
    makeWeightedScore: makeWeightedScore,
    computeTransferComparison: computeTransferComparison,
    scoreKneeGait: scoreKneeGait,
    scoreAnkleGait: scoreAnkleGait,
    scoreArmReach: scoreArmReach,
    scoreWcDrive: scoreWcDrive,
    scoreFunctionalTask: scoreFunctionalTask,
    scoreSitToStand: scoreSitToStand,
    scoreUnassistedGait: scoreUnassistedGait,
    aTauCount: aTauCount,
    aTauFraction: aTauFraction,
    kernelPhiPrime: kernelPhiPrime,
    kernelPhi: kernelPhi,
    computeKPhi: computeKPhi,
    computeSlidingATau: computeSlidingATau,
    decodeCanPacket: decodeCanPacket,
    decodeUdpPacket: decodeUdpPacket
  };
}));
