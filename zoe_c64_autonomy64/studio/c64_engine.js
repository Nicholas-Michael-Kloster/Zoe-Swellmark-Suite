/* Zoe Swellmark Autonomy Console 64 - Browser Engine & 6502 VM
 * Non-clinical computational research, archival, and educational instrumentation only.
 * advisory_only=True, clinical_action_authorized=False, cure_claim=False,
 * wet_lab_validation_required=True, sentience_claimed=False,
 * zoe_clone_claimed=False, l5_agi_qualified=False.
 */
(function (global) {
  'use strict';

  var CONSTITUTIONAL_FLAGS = Object.freeze({
    advisory_only: true,
    clinical_action_authorized: false,
    cure_claim: false,
    wet_lab_validation_required: true,
    sentience_claimed: false,
    zoe_clone_claimed: false,
    l5_agi_qualified: false
  });

  // Exact 502-byte assembled MOS 6502 machine code from c64/build/auto8_6502.bin ($C000..$C1F5)
  var AUTO8_6502_BYTES = new Uint8Array([
    76, 64, 192, 76, 152, 192, 65, 67, 54, 52, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 26, 51, 77, 102, 128, 153, 179, 204, 230, 255, 0, 0, 0, 0, 0,
    216, 169, 0, 141, 21, 192, 141, 22, 192, 173, 16, 192, 133, 251, 173, 17,
    192, 133, 252, 173, 18, 192, 133, 253, 173, 19, 192, 133, 254, 166, 254, 240,
    27, 160, 0, 177, 251, 205, 20, 192, 144, 10, 240, 8, 238, 21, 192, 208,
    3, 238, 22, 192, 200, 208, 236, 230, 252, 202, 208, 229, 166, 253, 240, 23,
    160, 0, 177, 251, 205, 20, 192, 144, 10, 240, 8, 238, 21, 192, 208, 3,
    238, 22, 192, 200, 202, 208, 235, 96, 216, 169, 0, 141, 23, 192, 141, 24,
    192, 141, 25, 192, 141, 26, 192, 162, 0, 157, 27, 192, 232, 224, 11, 208,
    248, 173, 18, 192, 13, 19, 192, 208, 1, 96, 169, 0, 141, 43, 192, 174,
    43, 192, 189, 48, 192, 141, 20, 192, 32, 64, 192, 56, 169, 0, 237, 21,
    192, 141, 38, 192, 173, 21, 192, 237, 22, 192, 141, 39, 192, 173, 22, 192,
    233, 0, 141, 40, 192, 169, 0, 141, 41, 192, 141, 42, 192, 169, 24, 141,
    44, 192, 14, 38, 192, 46, 39, 192, 46, 40, 192, 46, 41, 192, 46, 42,
    192, 176, 18, 173, 42, 192, 205, 19, 192, 144, 32, 208, 8, 173, 41, 192,
    205, 18, 192, 144, 22, 56, 173, 41, 192, 237, 18, 192, 141, 41, 192, 173,
    42, 192, 237, 19, 192, 141, 42, 192, 238, 38, 192, 206, 44, 192, 208, 194,
    173, 38, 192, 174, 43, 192, 157, 27, 192, 24, 109, 23, 192, 141, 23, 192,
    144, 3, 238, 24, 192, 238, 43, 192, 173, 43, 192, 201, 11, 240, 3, 76,
    191, 192, 173, 23, 192, 141, 38, 192, 173, 24, 192, 141, 39, 192, 169, 0,
    141, 41, 192, 169, 16, 141, 44, 192, 14, 38, 192, 46, 39, 192, 46, 41,
    192, 176, 7, 173, 41, 192, 201, 11, 144, 12, 56, 173, 41, 192, 233, 11,
    141, 41, 192, 238, 38, 192, 206, 44, 192, 208, 221, 173, 38, 192, 141, 25,
    192, 169, 0, 141, 46, 192, 141, 47, 192, 169, 100, 141, 45, 192, 169, 8,
    141, 44, 192, 14, 46, 192, 46, 47, 192, 14, 45, 192, 144, 15, 24, 173,
    46, 192, 109, 25, 192, 141, 46, 192, 144, 3, 238, 47, 192, 206, 44, 192,
    208, 225, 169, 0, 141, 41, 192, 169, 16, 141, 44, 192, 14, 46, 192, 46,
    47, 192, 46, 41, 192, 176, 7, 173, 41, 192, 201, 255, 144, 12, 56, 173,
    41, 192, 233, 255, 141, 41, 192, 238, 46, 192, 206, 44, 192, 208, 221, 173,
    46, 192, 141, 26, 192, 96
  ]);

  var TAU_GRID_11 = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0];
  var THRESH_11 = [0, 26, 51, 77, 102, 128, 153, 179, 204, 230, 255];
  var T_050 = 128;
  var T_070 = 179;
  var T_085 = 217;

  var PTYPE_NAMES = [
    'knee_gait',
    'ankle_gait',
    'arm_reach',
    'task',
    'wc',
    'sts',
    'free_gait'
  ];

  var PTYPE_SEQ_LABELS = [
    'KNEE_GAIT',
    'ANKLE_GAIT',
    'ARM_REACH',
    'TASK',
    'WC',
    'STS',
    'FREE_GAIT'
  ];

  var MAX_P8_RAM_BYTES = 48128; // $C000 - $0400 = 49152 - 1024
  var DATA_PTR_ADDR = 0x0400;
  var CODE_BASE_ADDR = 0xC000;

  function clamp01(x) {
    if (!Number.isFinite(x)) {
      return 0.0;
    }
    return Math.min(1.0, Math.max(0.0, x));
  }

  function quantizeP(p) {
    return Math.floor(clamp01(p) * 255.0 + 0.5) & 0xFF;
  }

  function dequantizeP(b) {
    return (b & 0xFF) / 255.0;
  }

  function computeSafetyPainGate(stabilityFlag, painRating) {
    var stabGate = stabilityFlag ? 1.0 : 0.0;
    var painClamped = clamp01(painRating);
    var painGate;
    if (painClamped <= 0.40) {
      painGate = 1.0;
    } else if (painClamped < 0.70) {
      painGate = clamp01(1.0 - (painClamped - 0.40) / 0.30);
    } else {
      painGate = 0.0;
    }
    return stabGate * painGate;
  }

  function pSts(input) {
    var x = input || {};
    var timeToStandS = x.time_to_stand_s !== undefined ? Number(x.time_to_stand_s) : 2.0;
    var tRefS = x.t_ref_s !== undefined ? Number(x.t_ref_s) : 2.0;
    var peakTrunkFlexionDeg = x.peak_trunk_flexion_deg !== undefined ? Number(x.peak_trunk_flexion_deg) : 30.0;
    var swayRms = x.sway_rms !== undefined ? Number(x.sway_rms) : 0.15;
    var armsUseLevel = x.arms_use_level !== undefined ? Number(x.arms_use_level) : 0.0;
    var comfortRating = x.comfort_rating !== undefined ? Number(x.comfort_rating) : 0.85;
    var painRating = x.pain_rating !== undefined ? Number(x.pain_rating) : 0.0;
    var stabilityFlag = x.stability_flag !== undefined ? (Number(x.stability_flag) ? 1 : 0) : 1;
    var phase = String(x.rehab_phase !== undefined ? x.rehab_phase : 'early').toLowerCase();

    if (phase !== 'early' && phase !== 'late') {
      throw new Error('Invalid rehab_phase: ' + phase);
    }

    var ratio = Math.max(0.0, timeToStandS) / Math.max(1e-6, tRefS);
    var perfTimeScore = clamp01(1.0 - Math.max(0.0, ratio - 1.0) / 1.5);
    var trunkControlScore = clamp01(1.0 - Math.max(0.0, peakTrunkFlexionDeg - 35.0) / 40.0);
    var stabilityScore = stabilityFlag === 0 ? 0.0 : clamp01(1.0 - Math.max(0.0, swayRms) / 0.60);
    var armsUseScore = phase === 'early'
      ? clamp01(1.0 - 0.30 * clamp01(armsUseLevel))
      : clamp01(1.0 - 0.90 * clamp01(armsUseLevel));
    var comfortPain = clamp01(0.5 * clamp01(comfortRating) + 0.5 * (1.0 - clamp01(painRating)));

    var wTime = phase === 'early' ? 0.15 : 0.30;
    var wTrunk = phase === 'early' ? 0.15 : 0.20;
    var wStab = phase === 'early' ? 0.30 : 0.15;
    var wArms = phase === 'early' ? 0.15 : 0.25;
    var wComf = phase === 'early' ? 0.25 : 0.10;

    var gate = computeSafetyPainGate(stabilityFlag, painRating);
    var pRaw = wTime * perfTimeScore +
      wTrunk * trunkControlScore +
      wStab * stabilityScore +
      wArms * armsUseScore +
      wComf * comfortPain;
    var p = clamp01(pRaw * gate);

    return {
      p: p,
      p_raw: pRaw,
      gate: gate,
      perf_time_score: perfTimeScore,
      trunk_control_score: trunkControlScore,
      stability_score: stabilityScore,
      arms_use_score: armsUseScore,
      comfort_pain: comfortPain,
      p8_byte: quantizeP(p)
    };
  }

  function pFreeGait(input) {
    var x = input || {};
    var speedMS = x.speed_m_s !== undefined ? Number(x.speed_m_s) : 0.85;
    var targetSpeedMS = x.target_speed_m_s !== undefined ? Number(x.target_speed_m_s) : 1.0;
    var stepLenPareticM = x.step_len_paretic_m !== undefined ? Number(x.step_len_paretic_m) : 0.52;
    var stepLenNonpareticM = x.step_len_nonparetic_m !== undefined ? Number(x.step_len_nonparetic_m) : 0.56;
    var imuStabilityScore = x.imu_stability_score !== undefined ? Number(x.imu_stability_score) : 0.85;
    var userEffortProxy = x.user_effort_proxy !== undefined ? Number(x.user_effort_proxy) : 0.25;
    var comfortRating = x.comfort_rating !== undefined ? Number(x.comfort_rating) : 0.85;
    var painRating = x.pain_rating !== undefined ? Number(x.pain_rating) : 0.0;
    var stabilityFlag = x.stability_flag !== undefined ? (Number(x.stability_flag) ? 1 : 0) : 1;
    var phase = String(x.rehab_phase !== undefined ? x.rehab_phase : 'early').toLowerCase();

    if (phase !== 'early' && phase !== 'late') {
      throw new Error('Invalid rehab_phase: ' + phase);
    }

    var speedScore = clamp01(Math.max(0.0, speedMS) / Math.max(1e-6, targetSpeedMS));
    var sP = Math.max(0.0, stepLenPareticM);
    var sNp = Math.max(0.0, stepLenNonpareticM);
    var sMax = Math.max(sP, sNp);
    var symmetryScore = sMax <= 0.0 ? 0.0 : clamp01(Math.min(sP, sNp) / sMax);
    var imuStability = stabilityFlag === 0 ? 0.0 : clamp01(imuStabilityScore);
    var effortScore = clamp01(1.0 - clamp01(userEffortProxy));
    var comfortPain = clamp01(0.5 * clamp01(comfortRating) + 0.5 * (1.0 - clamp01(painRating)));

    var wSpeed = phase === 'early' ? 0.15 : 0.30;
    var wSym = 0.25;
    var wStab = phase === 'early' ? 0.30 : 0.20;
    var wEffort = phase === 'early' ? 0.10 : 0.15;
    var wComf = phase === 'early' ? 0.20 : 0.10;

    var gate = computeSafetyPainGate(stabilityFlag, painRating);
    var pRaw = wSpeed * speedScore +
      wSym * symmetryScore +
      wStab * imuStability +
      wEffort * effortScore +
      wComf * comfortPain;
    var p = clamp01(pRaw * gate);

    return {
      p: p,
      p_raw: pRaw,
      gate: gate,
      speed_score: speedScore,
      symmetry_score: symmetryScore,
      imu_stability: imuStability,
      effort_score: effortScore,
      comfort_pain: comfortPain,
      p8_byte: quantizeP(p)
    };
  }

  function computeAutonomyTransfer(pAssisted, pFree) {
    var pa = Number(pAssisted);
    var pf = Number(pFree);
    return {
      p_assisted: pa,
      p_free: pf,
      delta_transfer: pf - pa,
      transfer_ratio: pa > 1e-9 ? pf / pa : 0.0
    };
  }

  function scoreMicroLevel(level) {
    if (level === 0) {
      return { level: 0, label: 'Needs Adjustment', p: 0.25, p8_byte: quantizeP(0.25) };
    }
    if (level === 1) {
      return { level: 1, label: 'Acceptable', p: 0.65, p8_byte: quantizeP(0.65) };
    }
    if (level === 2) {
      return { level: 2, label: 'Very Good', p: 0.92, p8_byte: quantizeP(0.92) };
    }
    throw new Error('Micro level must be 0, 1, or 2');
  }

  function byteToMicroLevel(b) {
    var v = b & 0xFF;
    if (v < 115) {
      return 0;
    }
    if (v < 201) {
      return 1;
    }
    return 2;
  }

  function encodeP8Small(pValues) {
    var n = pValues.length;
    if (n > 65535) {
      throw new Error('N exceeds uint16 limit');
    }
    var out = new Uint8Array(2 + n);
    out[0] = n & 0xFF;
    out[1] = (n >> 8) & 0xFF;
    for (var i = 0; i < n; i++) {
      out[2 + i] = quantizeP(pValues[i]);
    }
    return out;
  }

  function encodeP8AF(pValues, ptype) {
    var pt = ptype === undefined ? 0 : (ptype | 0);
    if (pt < 0 || pt >= PTYPE_NAMES.length) {
      throw new Error('Invalid ptype: ' + pt);
    }
    var n = pValues.length;
    if (n > 65535) {
      throw new Error('N exceeds uint16 limit');
    }
    var out = new Uint8Array(16 + n);
    out[0] = 0x50; // 'P'
    out[1] = 0x38; // '8'
    out[2] = 0x41; // 'A'
    out[3] = 0x46; // 'F'
    out[4] = 1;    // version
    out[5] = pt & 0xFF;
    out[6] = n & 0xFF;
    out[7] = (n >> 8) & 0xFF;
    for (var i = 0; i < n; i++) {
      out[16 + i] = quantizeP(pValues[i]);
    }
    return out;
  }

  function decodeP8File(rawBytes, expectedMode) {
    var mode = expectedMode || 'auto';
    var bytes = rawBytes instanceof Uint8Array ? rawBytes : new Uint8Array(rawBytes || []);
    if (bytes.length < 2) {
      return {
        ok: false,
        error: 'Malformed .P8 buffer: file shorter than 2-byte header (' + bytes.length + ' bytes).'
      };
    }

    var hasP8afMagic = bytes.length >= 4 &&
      bytes[0] === 0x50 && bytes[1] === 0x38 && bytes[2] === 0x41 && bytes[3] === 0x46;

    // Detect ASCII magic prefix like "BAD!" or truncated "P8AF"
    if (mode === 'auto8full' && !hasP8afMagic) {
      var headHex = [];
      for (var h = 0; h < Math.min(4, bytes.length); h++) {
        headHex.push(bytes[h].toString(16).toUpperCase().padStart(2, '0'));
      }
      return {
        ok: false,
        error: 'Malformed P8AF header: AUTO8FULL requires 16-byte "P8AF" header (got bytes: ' + headHex.join(' ') + ').'
      };
    }

    if (hasP8afMagic) {
      if (bytes.length < 16) {
        return {
          ok: false,
          error: 'Truncated P8AF header: expected 16 bytes, got ' + bytes.length + ' bytes.'
        };
      }
      var version = bytes[4];
      var ptype = bytes[5];
      var nFull = bytes[6] | (bytes[7] << 8);
      if (version !== 1) {
        return {
          ok: false,
          error: 'Unsupported P8AF version ' + version + ' (expected version 1).'
        };
      }
      if (ptype >= PTYPE_NAMES.length) {
        return {
          ok: false,
          error: 'Invalid P8AF ptype code ' + ptype + ' (expected 0..6).'
        };
      }
      if (nFull > MAX_P8_RAM_BYTES) {
        return {
          ok: false,
          error: 'RAM capacity overflow: N=' + nFull + ' exceeds max ' + MAX_P8_RAM_BYTES + ' bytes ($0400..$BFFF below $C000).'
        };
      }
      if (bytes.length !== 16 + nFull) {
        return {
          ok: false,
          error: 'P8AF length mismatch: header declares N=' + nFull + ' (' + (16 + nFull) + ' bytes), actual file is ' + bytes.length + ' bytes.'
        };
      }
      if (mode === 'autosmall') {
        return {
          ok: false,
          error: 'Format mismatch: AUTOSMALL expects 2-byte N header, but loaded file has 16-byte P8AF header.'
        };
      }
      var pBytesFull = bytes.slice(16);
      var floatsFull = new Array(nFull);
      for (var i = 0; i < nFull; i++) {
        floatsFull[i] = dequantizeP(pBytesFull[i]);
      }
      return {
        ok: true,
        format: 'P8AF',
        version: version,
        ptype: ptype,
        ptypeName: PTYPE_NAMES[ptype],
        n: nFull,
        pBytes: pBytesFull,
        floats: floatsFull,
        error: null
      };
    }

    // Check if an ASCII header (like "BAD!...") was mistakenly passed into auto/autosmall
    var nSmall = bytes[0] | (bytes[1] << 8);
    if (nSmall > MAX_P8_RAM_BYTES) {
      return {
        ok: false,
        error: 'RAM capacity overflow: declared N=' + nSmall + ' exceeds max ' + MAX_P8_RAM_BYTES + ' bytes ($0400..$BFFF below $C000).'
      };
    }
    if (bytes.length !== 2 + nSmall) {
      return {
        ok: false,
        error: 'Malformed .P8 header/length: 2-byte header declares N=' + nSmall + ' (' + (2 + nSmall) + ' bytes), actual file is ' + bytes.length + ' bytes.'
      };
    }
    var pBytesSmall = bytes.slice(2);
    var floatsSmall = new Array(nSmall);
    for (var j = 0; j < nSmall; j++) {
      floatsSmall[j] = dequantizeP(pBytesSmall[j]);
    }
    return {
      ok: true,
      format: 'AUTOSMALL',
      version: 0,
      ptype: 0,
      ptypeName: 'autosmall',
      n: nSmall,
      pBytes: pBytesSmall,
      floats: floatsSmall,
      error: null
    };
  }

  function computeMetricsFromBytes(pBytes) {
    var n = pBytes.length;
    var counts = new Array(11);
    var fTable = new Array(11);
    var kSum = 0;

    for (var k = 0; k < 11; k++) {
      var th = THRESH_11[k];
      var cnt = 0;
      for (var i = 0; i < n; i++) {
        if (pBytes[i] > th) {
          cnt++;
        }
      }
      counts[k] = cnt;
      var fk = n > 0 ? Math.floor((cnt * 255) / n) : 0;
      fTable[k] = fk;
      kSum += fk;
    }

    var kScaled = n > 0 ? Math.floor(kSum / 11) : 0;
    var kPct = n > 0 ? Math.floor((kScaled * 100) / 255) : 0;

    var sumBytes = 0;
    var c050 = 0;
    var c070 = 0;
    var c085 = 0;
    for (var j = 0; j < n; j++) {
      var b = pBytes[j];
      sumBytes += b;
      if (b > T_050) {
        c050++;
      }
      if (b > T_070) {
        c070++;
      }
      if (b > T_085) {
        c085++;
      }
    }

    var meanPct = n > 0 ? Math.floor((sumBytes * 100) / (n * 255)) : 0;
    var pct050 = n > 0 ? Math.floor((c050 * 100) / n) : 0;
    var pct070 = n > 0 ? Math.floor((c070 * 100) / n) : 0;
    var pct085 = n > 0 ? Math.floor((c085 * 100) / n) : 0;

    return {
      n: n,
      counts: counts,
      fTable: fTable,
      kSum: kSum,
      kScaled: kScaled,
      kPct: kPct,
      meanPct: meanPct,
      pct050: pct050,
      pct070: pct070,
      pct085: pct085,
      meanFloat: n > 0 ? sumBytes / (n * 255.0) : 0.0
    };
  }

  // Authentic client-side MOS 6502 CPU Emulator
  function JSCPU6502() {
    this.ram = new Uint8Array(65536);
    this.A = 0;
    this.X = 0;
    this.Y = 0;
    this.SP = 0xFF;
    this.PC = 0x0000;
    this.P = 0x24; // N V - B D I Z C
    this.cycles = 0;
  }

  JSCPU6502.prototype.reset = function () {
    this.ram.fill(0);
    this.A = 0;
    this.X = 0;
    this.Y = 0;
    this.SP = 0xFF;
    this.PC = 0x0000;
    this.P = 0x24;
    this.cycles = 0;
  };

  JSCPU6502.prototype.load = function (addr, bytes) {
    for (var i = 0; i < bytes.length; i++) {
      this.ram[(addr + i) & 0xFFFF] = bytes[i] & 0xFF;
    }
  };

  JSCPU6502.prototype.read16 = function (addr) {
    var lo = this.ram[addr & 0xFFFF];
    var hi = this.ram[(addr + 1) & 0xFFFF];
    return lo | (hi << 8);
  };

  JSCPU6502.prototype.write16 = function (addr, val) {
    this.ram[addr & 0xFFFF] = val & 0xFF;
    this.ram[(addr + 1) & 0xFFFF] = (val >> 8) & 0xFF;
  };

  JSCPU6502.prototype.push = function (val) {
    this.ram[0x0100 + this.SP] = val & 0xFF;
    this.SP = (this.SP - 1) & 0xFF;
  };

  JSCPU6502.prototype.pop = function () {
    this.SP = (this.SP + 1) & 0xFF;
    return this.ram[0x0100 + this.SP];
  };

  JSCPU6502.prototype.setZN = function (val) {
    var v = val & 0xFF;
    if (v === 0) {
      this.P |= 0x02;
    } else {
      this.P &= ~0x02;
    }
    if (v & 0x80) {
      this.P |= 0x80;
    } else {
      this.P &= ~0x80;
    }
    return v;
  };

  JSCPU6502.prototype.setFlag = function (mask, cond) {
    if (cond) {
      this.P |= mask;
    } else {
      this.P &= ~mask;
    }
  };

  JSCPU6502.prototype.adc = function (val) {
    var carry = this.P & 0x01;
    var v = val & 0xFF;
    if (this.P & 0x08) {
      var lo = (this.A & 0x0F) + (v & 0x0F) + carry;
      if (lo > 9) {
        lo += 6;
      }
      var hi = (this.A >> 4) + (v >> 4) + (lo > 15 ? 1 : 0);
      this.setFlag(0x02, ((this.A + v + carry) & 0xFF) === 0);
      this.setFlag(0x80, (hi & 0x08) !== 0);
      this.setFlag(0x40, (~(this.A ^ v) & (this.A ^ (hi << 4)) & 0x80) !== 0);
      if (hi > 9) {
        hi += 6;
      }
      this.setFlag(0x01, hi > 15);
      this.A = ((hi << 4) | (lo & 0x0F)) & 0xFF;
    } else {
      var sum = this.A + v + carry;
      this.setFlag(0x01, sum > 0xFF);
      var res = sum & 0xFF;
      this.setFlag(0x40, (~(this.A ^ v) & (this.A ^ res) & 0x80) !== 0);
      this.A = this.setZN(res);
    }
  };

  JSCPU6502.prototype.sbc = function (val) {
    var borrow = 1 - (this.P & 0x01);
    var v = val & 0xFF;
    if (this.P & 0x08) {
      var diff = this.A - v - borrow;
      var lo = (this.A & 0x0F) - (v & 0x0F) - borrow;
      if (lo < 0) {
        lo = ((lo - 6) & 0x0F) - 0x10;
      }
      var hi = (this.A >> 4) - (v >> 4) - (lo < 0 ? 1 : 0);
      if (hi < 0) {
        hi -= 6;
      }
      this.setFlag(0x01, diff >= 0);
      this.setFlag(0x40, ((this.A ^ v) & (this.A ^ (diff & 0xFF)) & 0x80) !== 0);
      this.setZN(diff & 0xFF);
      this.A = ((hi << 4) | (lo & 0x0F)) & 0xFF;
    } else {
      var d = this.A - v - borrow;
      var res = d & 0xFF;
      this.setFlag(0x01, d >= 0);
      this.setFlag(0x40, ((this.A ^ v) & (this.A ^ res) & 0x80) !== 0);
      this.A = this.setZN(res);
    }
  };

  JSCPU6502.prototype.cmp = function (reg, val) {
    var diff = (reg & 0xFF) - (val & 0xFF);
    this.setFlag(0x01, (reg & 0xFF) >= (val & 0xFF));
    this.setZN(diff & 0xFF);
  };

  JSCPU6502.prototype.branch = function (cond) {
    var offset = this.ram[this.PC];
    this.PC = (this.PC + 1) & 0xFFFF;
    if (cond) {
      var rel = offset < 0x80 ? offset : offset - 256;
      var nextPc = (this.PC + rel) & 0xFFFF;
      this.cycles += ((nextPc & 0xFF00) !== (this.PC & 0xFF00)) ? 2 : 1;
      this.PC = nextPc;
    }
  };

  JSCPU6502.prototype.step = function () {
    var op = this.ram[this.PC];
    this.PC = (this.PC + 1) & 0xFFFF;
    var addr, zp, lo, hi, val, res, c, oldC;

    switch (op) {
      case 0x00: // BRK
        this.cycles += 7;
        return false;
      case 0x09: // ORA #imm
        this.A = this.setZN(this.A | this.ram[this.PC]);
        this.PC = (this.PC + 1) & 0xFFFF;
        this.cycles += 2;
        return true;
      case 0x0A: // ASL A
        this.setFlag(0x01, (this.A & 0x80) !== 0);
        this.A = this.setZN((this.A << 1) & 0xFF);
        this.cycles += 2;
        return true;
      case 0x0D: // ORA abs
        addr = this.read16(this.PC);
        this.PC = (this.PC + 2) & 0xFFFF;
        this.A = this.setZN(this.A | this.ram[addr]);
        this.cycles += 4;
        return true;
      case 0x0E: // ASL abs
        addr = this.read16(this.PC);
        this.PC = (this.PC + 2) & 0xFFFF;
        val = this.ram[addr];
        this.setFlag(0x01, (val & 0x80) !== 0);
        this.ram[addr] = this.setZN((val << 1) & 0xFF);
        this.cycles += 6;
        return true;
      case 0x10: // BPL
        this.cycles += 2;
        this.branch((this.P & 0x80) === 0);
        return true;
      case 0x18: // CLC
        this.P &= ~0x01;
        this.cycles += 2;
        return true;
      case 0x20: // JSR abs
        addr = this.read16(this.PC);
        var ret = (this.PC + 1) & 0xFFFF;
        this.push((ret >> 8) & 0xFF);
        this.push(ret & 0xFF);
        this.PC = addr;
        this.cycles += 6;
        return true;
      case 0x29: // AND #imm
        this.A = this.setZN(this.A & this.ram[this.PC]);
        this.PC = (this.PC + 1) & 0xFFFF;
        this.cycles += 2;
        return true;
      case 0x2A: // ROL A
        oldC = this.P & 0x01;
        this.setFlag(0x01, (this.A & 0x80) !== 0);
        this.A = this.setZN(((this.A << 1) | oldC) & 0xFF);
        this.cycles += 2;
        return true;
      case 0x2E: // ROL abs
        addr = this.read16(this.PC);
        this.PC = (this.PC + 2) & 0xFFFF;
        val = this.ram[addr];
        oldC = this.P & 0x01;
        this.setFlag(0x01, (val & 0x80) !== 0);
        this.ram[addr] = this.setZN(((val << 1) | oldC) & 0xFF);
        this.cycles += 6;
        return true;
      case 0x30: // BMI
        this.cycles += 2;
        this.branch((this.P & 0x80) !== 0);
        return true;
      case 0x38: // SEC
        this.P |= 0x01;
        this.cycles += 2;
        return true;
      case 0x4A: // LSR A
        this.setFlag(0x01, (this.A & 0x01) !== 0);
        this.A = this.setZN(this.A >> 1);
        this.cycles += 2;
        return true;
      case 0x4C: // JMP abs
        this.PC = this.read16(this.PC);
        this.cycles += 3;
        return true;
      case 0x60: // RTS
        lo = this.pop();
        hi = this.pop();
        this.PC = (((hi << 8) | lo) + 1) & 0xFFFF;
        this.cycles += 6;
        return true;
      case 0x65: // ADC zp
        zp = this.ram[this.PC];
        this.PC = (this.PC + 1) & 0xFFFF;
        this.adc(this.ram[zp]);
        this.cycles += 3;
        return true;
      case 0x69: // ADC #imm
        this.adc(this.ram[this.PC]);
        this.PC = (this.PC + 1) & 0xFFFF;
        this.cycles += 2;
        return true;
      case 0x6D: // ADC abs
        addr = this.read16(this.PC);
        this.PC = (this.PC + 2) & 0xFFFF;
        this.adc(this.ram[addr]);
        this.cycles += 4;
        return true;
      case 0x6E: // ROR abs
        addr = this.read16(this.PC);
        this.PC = (this.PC + 2) & 0xFFFF;
        val = this.ram[addr];
        oldC = (this.P & 0x01) << 7;
        this.setFlag(0x01, (val & 0x01) !== 0);
        this.ram[addr] = this.setZN((val >> 1) | oldC);
        this.cycles += 6;
        return true;
      case 0x84: // STY zp
        zp = this.ram[this.PC];
        this.PC = (this.PC + 1) & 0xFFFF;
        this.ram[zp] = this.Y;
        this.cycles += 3;
        return true;
      case 0x85: // STA zp
        zp = this.ram[this.PC];
        this.PC = (this.PC + 1) & 0xFFFF;
        this.ram[zp] = this.A;
        this.cycles += 3;
        return true;
      case 0x86: // STX zp
        zp = this.ram[this.PC];
        this.PC = (this.PC + 1) & 0xFFFF;
        this.ram[zp] = this.X;
        this.cycles += 3;
        return true;
      case 0x88: // DEY
        this.Y = this.setZN((this.Y - 1) & 0xFF);
        this.cycles += 2;
        return true;
      case 0x8A: // TXA
        this.A = this.setZN(this.X);
        this.cycles += 2;
        return true;
      case 0x8C: // STY abs
        addr = this.read16(this.PC);
        this.PC = (this.PC + 2) & 0xFFFF;
        this.ram[addr] = this.Y;
        this.cycles += 4;
        return true;
      case 0x8D: // STA abs
        addr = this.read16(this.PC);
        this.PC = (this.PC + 2) & 0xFFFF;
        this.ram[addr] = this.A;
        this.cycles += 4;
        return true;
      case 0x8E: // STX abs
        addr = this.read16(this.PC);
        this.PC = (this.PC + 2) & 0xFFFF;
        this.ram[addr] = this.X;
        this.cycles += 4;
        return true;
      case 0x90: // BCC
        this.cycles += 2;
        this.branch((this.P & 0x01) === 0);
        return true;
      case 0x98: // TYA
        this.A = this.setZN(this.Y);
        this.cycles += 2;
        return true;
      case 0x99: // STA abs,Y
        addr = (this.read16(this.PC) + this.Y) & 0xFFFF;
        this.PC = (this.PC + 2) & 0xFFFF;
        this.ram[addr] = this.A;
        this.cycles += 5;
        return true;
      case 0x9D: // STA abs,X
        addr = (this.read16(this.PC) + this.X) & 0xFFFF;
        this.PC = (this.PC + 2) & 0xFFFF;
        this.ram[addr] = this.A;
        this.cycles += 5;
        return true;
      case 0xA0: // LDY #imm
        this.Y = this.setZN(this.ram[this.PC]);
        this.PC = (this.PC + 1) & 0xFFFF;
        this.cycles += 2;
        return true;
      case 0xA2: // LDX #imm
        this.X = this.setZN(this.ram[this.PC]);
        this.PC = (this.PC + 1) & 0xFFFF;
        this.cycles += 2;
        return true;
      case 0xA5: // LDA zp
        zp = this.ram[this.PC];
        this.PC = (this.PC + 1) & 0xFFFF;
        this.A = this.setZN(this.ram[zp]);
        this.cycles += 3;
        return true;
      case 0xA6: // LDX zp
        zp = this.ram[this.PC];
        this.PC = (this.PC + 1) & 0xFFFF;
        this.X = this.setZN(this.ram[zp]);
        this.cycles += 3;
        return true;
      case 0xA8: // TAY
        this.Y = this.setZN(this.A);
        this.cycles += 2;
        return true;
      case 0xA9: // LDA #imm
        this.A = this.setZN(this.ram[this.PC]);
        this.PC = (this.PC + 1) & 0xFFFF;
        this.cycles += 2;
        return true;
      case 0xAA: // TAX
        this.X = this.setZN(this.A);
        this.cycles += 2;
        return true;
      case 0xAD: // LDA abs
        addr = this.read16(this.PC);
        this.PC = (this.PC + 2) & 0xFFFF;
        this.A = this.setZN(this.ram[addr]);
        this.cycles += 4;
        return true;
      case 0xAE: // LDX abs
        addr = this.read16(this.PC);
        this.PC = (this.PC + 2) & 0xFFFF;
        this.X = this.setZN(this.ram[addr]);
        this.cycles += 4;
        return true;
      case 0xB0: // BCS
        this.cycles += 2;
        this.branch((this.P & 0x01) !== 0);
        return true;
      case 0xB1: // LDA (zp),Y
        zp = this.ram[this.PC];
        this.PC = (this.PC + 1) & 0xFFFF;
        lo = this.ram[zp];
        hi = this.ram[(zp + 1) & 0xFF];
        var base = (hi << 8) | lo;
        addr = (base + this.Y) & 0xFFFF;
        this.A = this.setZN(this.ram[addr]);
        this.cycles += ((base & 0xFF00) !== (addr & 0xFF00)) ? 6 : 5;
        return true;
      case 0xBD: // LDA abs,X
        var baseX = this.read16(this.PC);
        this.PC = (this.PC + 2) & 0xFFFF;
        addr = (baseX + this.X) & 0xFFFF;
        this.A = this.setZN(this.ram[addr]);
        this.cycles += ((baseX & 0xFF00) !== (addr & 0xFF00)) ? 5 : 4;
        return true;
      case 0xC8: // INY
        this.Y = this.setZN((this.Y + 1) & 0xFF);
        this.cycles += 2;
        return true;
      case 0xC9: // CMP #imm
        this.cmp(this.A, this.ram[this.PC]);
        this.PC = (this.PC + 1) & 0xFFFF;
        this.cycles += 2;
        return true;
      case 0xCA: // DEX
        this.X = this.setZN((this.X - 1) & 0xFF);
        this.cycles += 2;
        return true;
      case 0xCD: // CMP abs
        addr = this.read16(this.PC);
        this.PC = (this.PC + 2) & 0xFFFF;
        this.cmp(this.A, this.ram[addr]);
        this.cycles += 4;
        return true;
      case 0xCE: // DEC abs
        addr = this.read16(this.PC);
        this.PC = (this.PC + 2) & 0xFFFF;
        res = this.setZN((this.ram[addr] - 1) & 0xFF);
        this.ram[addr] = res;
        this.cycles += 6;
        return true;
      case 0xD0: // BNE
        this.cycles += 2;
        this.branch((this.P & 0x02) === 0);
        return true;
      case 0xD8: // CLD
        this.P &= ~0x08;
        this.cycles += 2;
        return true;
      case 0xE0: // CPX #imm
        this.cmp(this.X, this.ram[this.PC]);
        this.PC = (this.PC + 1) & 0xFFFF;
        this.cycles += 2;
        return true;
      case 0xE6: // INC zp
        zp = this.ram[this.PC];
        this.PC = (this.PC + 1) & 0xFFFF;
        this.ram[zp] = this.setZN((this.ram[zp] + 1) & 0xFF);
        this.cycles += 5;
        return true;
      case 0xE8: // INX
        this.X = this.setZN((this.X + 1) & 0xFF);
        this.cycles += 2;
        return true;
      case 0xE9: // SBC #imm
        this.sbc(this.ram[this.PC]);
        this.PC = (this.PC + 1) & 0xFFFF;
        this.cycles += 2;
        return true;
      case 0xEA: // NOP
        this.cycles += 2;
        return true;
      case 0xED: // SBC abs
        addr = this.read16(this.PC);
        this.PC = (this.PC + 2) & 0xFFFF;
        this.sbc(this.ram[addr]);
        this.cycles += 4;
        return true;
      case 0xEE: // INC abs
        addr = this.read16(this.PC);
        this.PC = (this.PC + 2) & 0xFFFF;
        this.ram[addr] = this.setZN((this.ram[addr] + 1) & 0xFF);
        this.cycles += 6;
        return true;
      case 0xF0: // BEQ
        this.cycles += 2;
        this.branch((this.P & 0x02) !== 0);
        return true;
      case 0xF8: // SED
        this.P |= 0x08;
        this.cycles += 2;
        return true;
      default:
        throw new Error('Unsupported 6502 opcode 0x' + op.toString(16).toUpperCase().padStart(2, '0') + ' at $' + ((this.PC - 1) & 0xFFFF).toString(16).toUpperCase().padStart(4, '0'));
    }
  };

  JSCPU6502.prototype.call = function (addr, maxCycles) {
    var limit = maxCycles === undefined ? 25000000 : maxCycles;
    var startCycles = this.cycles;
    this.push(0xFF);
    this.push(0xFE);
    this.PC = addr & 0xFFFF;
    while (this.PC !== 0xFFFF) {
      if ((this.cycles - startCycles) > limit) {
        throw new Error('6502 execution exceeded maxCycles=' + limit);
      }
      var cont = this.step();
      if (!cont) {
        break;
      }
    }
    return this.cycles - startCycles;
  };

  function runAuto8Proof(pBytes, thresh) {
    var bytes = pBytes instanceof Uint8Array ? pBytes : new Uint8Array(pBytes || []);
    var n = bytes.length;
    if (n > MAX_P8_RAM_BYTES) {
      return {
        ok: false,
        error: 'RAM overflow: N=' + n + ' exceeds ' + MAX_P8_RAM_BYTES + ' bytes below $C000.'
      };
    }

    var threshold = thresh === undefined ? T_050 : (thresh & 0xFF);
    var cpu = new JSCPU6502();
    cpu.reset();
    cpu.load(CODE_BASE_ADDR, AUTO8_6502_BYTES);
    if (n > 0) {
      cpu.load(DATA_PTR_ADDR, bytes);
    }
    cpu.write16(0xC010, DATA_PTR_ADDR);
    cpu.write16(0xC012, n);
    cpu.ram[0xC014] = threshold;

    var countCycles;
    var countAbove;
    var countRegs;
    var kCycles;
    var kRegs;
    try {
      countCycles = cpu.call(0xC000, 25000000);
      countAbove = cpu.read16(0xC015);
      countRegs = {
        A: cpu.A,
        X: cpu.X,
        Y: cpu.Y,
        PC: cpu.PC,
        SP: cpu.SP,
        P: cpu.P
      };

      kCycles = cpu.call(0xC003, 25000000);
      kRegs = {
        A: cpu.A,
        X: cpu.X,
        Y: cpu.Y,
        PC: cpu.PC,
        SP: cpu.SP,
        P: cpu.P
      };
    } catch (err) {
      return {
        ok: false,
        error: err && err.message ? err.message : String(err)
      };
    }

    var fTable = new Array(11);
    for (var k = 0; k < 11; k++) {
      fTable[k] = cpu.ram[0xC01B + k];
    }

    var kSum = cpu.read16(0xC017);
    var kScaled = cpu.ram[0xC019];
    var kPct = cpu.ram[0xC01A];

    return {
      ok: true,
      n: n,
      thresh: threshold,
      dataPtr: DATA_PTR_ADDR,
      codeBase: CODE_BASE_ADDR,
      codeLength: AUTO8_6502_BYTES.length,
      countAbove: countAbove,
      countCycles: countCycles,
      countRegs: countRegs,
      kCycles: kCycles,
      totalCycles: countCycles + kCycles,
      regs: kRegs,
      fTable: fTable,
      kSum: kSum,
      kScaled: kScaled,
      kPct: kPct,
      hexDump: formatHexDump(AUTO8_6502_BYTES, CODE_BASE_ADDR)
    };
  }

  function formatHexDump(bytes, baseAddr) {
    var base = baseAddr === undefined ? 0xC000 : baseAddr;
    var lines = [];
    for (var i = 0; i < bytes.length; i += 16) {
      var addrStr = '$' + (base + i).toString(16).toUpperCase().padStart(4, '0');
      var hexParts = [];
      var asciiParts = [];
      for (var j = 0; j < 16; j++) {
        if (i + j < bytes.length) {
          var b = bytes[i + j];
          hexParts.push(b.toString(16).toUpperCase().padStart(2, '0'));
          asciiParts.push(b >= 32 && b < 127 ? String.fromCharCode(b) : '.');
        } else {
          hexParts.push('  ');
          asciiParts.push(' ');
        }
      }
      lines.push(addrStr + ': ' + hexParts.join(' ') + '  |' + asciiParts.join('') + '|');
    }
    return lines.join('\n');
  }

  function formatFlagsP(p) {
    var bits = [
      (p & 0x80) ? 'N' : 'n',
      (p & 0x40) ? 'V' : 'v',
      '-',
      (p & 0x10) ? 'B' : 'b',
      (p & 0x08) ? 'D' : 'd',
      (p & 0x04) ? 'I' : 'i',
      (p & 0x02) ? 'Z' : 'z',
      (p & 0x01) ? 'C' : 'c'
    ];
    return '$' + (p & 0xFF).toString(16).toUpperCase().padStart(2, '0') + ' (' + bits.join('') + ')';
  }

  function encodeC64Frame(tag, v1, v2, v3) {
    var cleanTag = String(tag || '').trim().toUpperCase();
    if (!/^[A-Z0-9]{1,4}$/.test(cleanTag)) {
      throw new Error('Tag must be 1..4 uppercase ASCII alphanumeric chars');
    }
    var vals = [Number(v1), Number(v2), Number(v3)];
    for (var i = 0; i < 3; i++) {
      if (!Number.isFinite(vals[i])) {
        throw new Error('Serial bridge values must be finite numbers');
      }
    }
    var tag4 = cleanTag.padEnd(4, ' ');
    var b1 = quantizeP(vals[0]);
    var b2 = quantizeP(vals[1]);
    var b3 = quantizeP(vals[2]);
    var payload = tag4 + ',' + b1 + ',' + b2 + ',' + b3;
    var chk = 0;
    for (var c = 0; c < payload.length; c++) {
      chk ^= payload.charCodeAt(c) & 0xFF;
    }
    var chkHex = chk.toString(16).toUpperCase().padStart(2, '0');
    return {
      wire: '$' + payload + '*' + chkHex + '\r',
      display: '$' + payload + '*' + chkHex,
      tag: cleanTag,
      raw_tag: tag4,
      b1: b1,
      b2: b2,
      b3: b3,
      checksum: chkHex
    };
  }

  function parseAm1Line(line) {
    var parts = String(line || '').trim().split(/\s+/);
    if (parts.length !== 4) {
      throw new Error('Expected "<TAG> <F1> <F2> <F3>"');
    }
    var v1 = Number(parts[1]);
    var v2 = Number(parts[2]);
    var v3 = Number(parts[3]);
    if (!Number.isFinite(v1) || !Number.isFinite(v2) || !Number.isFinite(v3)) {
      throw new Error('Non-finite float in AM-1 line');
    }
    return { tag: parts[0], v1: v1, v2: v2, v3: v3 };
  }

  function parseSeqBlocks(seqText) {
    var lines = String(seqText || '').split(/\r\n|\r|\n/);
    var blocks = [];
    var current = null;
    for (var i = 0; i < lines.length; i++) {
      var line = lines[i].trim();
      if (!line) {
        continue;
      }
      if (line === 'END') {
        if (current) {
          blocks.push(current);
          current = null;
        }
        continue;
      }
      var idx = line.indexOf(':');
      if (idx > 0) {
        if (!current) {
          current = {};
        }
        var key = line.slice(0, idx).trim();
        var val = line.slice(idx + 1).trim();
        current[key] = val;
      }
    }
    if (current) {
      blocks.push(current);
    }
    return blocks;
  }

  function petsciiBar(pct, width) {
    var w = width || 20;
    var clamped = Math.max(0, Math.min(100, pct));
    var filled = Math.round((clamped / 100) * w);
    var out = '';
    for (var i = 0; i < w; i++) {
      out += i < filled ? '\u2588' : '\u2591';
    }
    return out;
  }

  function pad40(line) {
    var s = String(line || '');
    if (s.length > 40) {
      return s.slice(0, 40);
    }
    return s.padEnd(40, ' ');
  }

  function buildCrtScreen(lines) {
    var rows = [];
    for (var i = 0; i < 25; i++) {
      rows.push(pad40(i < lines.length ? lines[i] : ''));
    }
    return rows.join('\n');
  }

  function renderPetsciiAutocon64(seqBlocks, selectedIdx) {
    var blocks = seqBlocks || [];
    if (!blocks.length) {
      return buildCrtScreen([
        ' **** ZOE SWELLMARK AUTOCON64 V1.0 **** ',
        '                                        ',
        ' NO .SEQ BLOCKS FOUND IN BUFFER.        ',
        ' LOAD "SUBJ07W3.SEQ",8                  '
      ]);
    }
    var idx = Math.max(0, Math.min(blocks.length - 1, selectedIdx | 0));
    var b = blocks[idx];
    var a50 = Math.round(Number(b['A_0.50'] || 0) * 100);
    var a70 = Math.round(Number(b['A_0.70'] || 0) * 100);
    var a85 = Math.round(Number(b['A_0.85'] || 0) * 100);
    var kphi = Math.round(Number(b.KPHI || 0) * 100);

    var lines = [
      ' **** ZOE SWELLMARK AUTOCON64 V1.0 **** ',
      ' NON-CLINICAL RESEARCH / ARCHIVAL ONLY  ',
      '----------------------------------------',
      ' SUBJ: ' + (b.PATIENT || 'UNKNOWN').padEnd(10, ' ') + ' SESS: ' + (b.SESSION || '---'),
      ' TYPE: ' + (b.P_TYPE || '---').padEnd(12, ' ') + ' N: ' + (b.N || '0'),
      ' BLOCK ' + (idx + 1) + '/' + blocks.length + ' FROM SUBJ07W3.SEQ',
      '----------------------------------------',
      ' MEAN  : ' + (b.MEAN || '0.000') + '   MEDIAN: ' + (b.MEDIAN || '0.000'),
      ' P25   : ' + (b.P25 || '0.000') + '   P75   : ' + (b.P75 || '0.000'),
      '----------------------------------------',
      ' A(0.50) ' + petsciiBar(a50, 20) + ' ' + String(a50).padStart(3, ' ') + '%',
      ' A(0.70) ' + petsciiBar(a70, 20) + ' ' + String(a70).padStart(3, ' ') + '%',
      ' A(0.85) ' + petsciiBar(a85, 20) + ' ' + String(a85).padStart(3, ' ') + '%',
      ' K_PHI   ' + petsciiBar(kphi, 20) + ' ' + String(kphi).padStart(3, ' ') + '%',
      '----------------------------------------',
      ' GOOD (>0.70):  ' + petsciiBar(a70, 16) + ' ' + String(a70).padStart(3, ' ') + '%',
      ' VGOOD (>0.85): ' + petsciiBar(a85, 16) + ' ' + String(a85).padStart(3, ' ') + '%',
      '----------------------------------------',
      ' ADVISORY ONLY / NO CLINICAL ACTION     ',
      ' READY.'
    ];
    return buildCrtScreen(lines);
  }

  function renderPetsciiAutosmall(label, metrics, compareMetrics, compareLabel) {
    var lines = [
      ' **** ZOE SWELLMARK AUTOSMALL V1.0 **** ',
      ' FILE: ' + String(label || 'PTEST.P8').slice(0, 32),
      ' SAMPLES N=' + metrics.n + '   MEAN=' + String(metrics.meanPct).padStart(3, ' ') + '%',
      '----------------------------------------',
      ' >0.50 (128): ' + String(metrics.pct050).padStart(3, ' ') + '%',
      ' >0.70 (179): ' + String(metrics.pct070).padStart(3, ' ') + '%',
      ' >0.85 (217): ' + String(metrics.pct085).padStart(3, ' ') + '%',
      '----------------------------------------',
      ' GOOD  ' + petsciiBar(metrics.pct070, 22) + ' ' + String(metrics.pct070).padStart(3, ' ') + '%',
      ' VGOOD ' + petsciiBar(metrics.pct085, 22) + ' ' + String(metrics.pct085).padStart(3, ' ') + '%',
      '----------------------------------------'
    ];

    if (compareMetrics) {
      var dMean = metrics.meanPct - compareMetrics.meanPct;
      var dGood = metrics.pct070 - compareMetrics.pct070;
      var dVgood = metrics.pct085 - compareMetrics.pct085;
      var fmtDelta = function (d) { return (d >= 0 ? '+' : '') + d + '%'; };
      lines.push(' 2-SESSION COMPARE VS ' + String(compareLabel || 'BASE').slice(0, 18));
      lines.push(' BASE N=' + compareMetrics.n + ' MEAN=' + compareMetrics.meanPct + '% GOOD=' + compareMetrics.pct070 + '%');
      lines.push(' DELTA MEAN : ' + fmtDelta(dMean) + '  GOOD : ' + fmtDelta(dGood));
      lines.push(' DELTA VGOOD: ' + fmtDelta(dVgood));
      lines.push(' BASE  ' + petsciiBar(compareMetrics.pct070, 22) + ' ' + String(compareMetrics.pct070).padStart(3, ' ') + '%');
    } else {
      lines.push(' K_UNIFORM: ' + metrics.kPct + '% (K_SUM=' + metrics.kSum + ')');
      lines.push(' TOGGLE 2-SESSION COMPARE ABOVE');
    }
    lines.push('----------------------------------------');
    lines.push(' NON-CLINICAL RESEARCH ARCHIVE ONLY');
    lines.push(' READY.');
    return buildCrtScreen(lines);
  }

  function renderPetsciiAuto8full(label, decoded, metrics, compareMetrics, compareLabel) {
    var lines = [
      ' **** ZOE SWELLMARK AUTO8FULL V1.0 **** ',
      ' FILE: ' + String(label || 'P8AF').slice(0, 20) + ' TYPE:' + decoded.ptypeName.toUpperCase(),
      ' P8AF VER=' + decoded.version + '  N=' + decoded.n + '  MEAN=' + metrics.meanPct + '%',
      '----------------------------------------',
      ' A(0.50) ' + petsciiBar(metrics.pct050, 20) + ' ' + String(metrics.pct050).padStart(3, ' ') + '%',
      ' A(0.70) ' + petsciiBar(metrics.pct070, 20) + ' ' + String(metrics.pct070).padStart(3, ' ') + '%',
      ' A(0.85) ' + petsciiBar(metrics.pct085, 20) + ' ' + String(metrics.pct085).padStart(3, ' ') + '%',
      '----------------------------------------',
      ' 11-PT K_UNIFORM = ' + String(metrics.kPct).padStart(3, ' ') + '% (SUM=' + metrics.kSum + ')',
      ' K_BAR   ' + petsciiBar(metrics.kPct, 20) + ' ' + String(metrics.kPct).padStart(3, ' ') + '%',
      ' GOOD    ' + petsciiBar(metrics.pct070, 20) + ' ' + String(metrics.pct070).padStart(3, ' ') + '%',
      ' VGOOD   ' + petsciiBar(metrics.pct085, 20) + ' ' + String(metrics.pct085).padStart(3, ' ') + '%'
    ];

    if (compareMetrics) {
      var dK = metrics.kPct - compareMetrics.kPct;
      var dGood = metrics.pct070 - compareMetrics.pct070;
      lines.push('----------------------------------------');
      lines.push(' COMPARE VS ' + String(compareLabel || 'BASE').slice(0, 26));
      lines.push(' DELTA K_PCT=' + (dK >= 0 ? '+' : '') + dK + '%  GOOD=' + (dGood >= 0 ? '+' : '') + dGood + '%');
    } else {
      var fRow1 = [];
      var fRow2 = [];
      for (var i = 0; i < 6; i++) {
        fRow1.push(String(metrics.fTable[i]).padStart(3, ' '));
      }
      for (var j = 6; j < 11; j++) {
        fRow2.push(String(metrics.fTable[j]).padStart(3, ' '));
      }
      lines.push('----------------------------------------');
      lines.push(' F0..5 : ' + fRow1.join(' '));
      lines.push(' F6..10: ' + fRow2.join(' '));
    }
    lines.push('----------------------------------------');
    lines.push(' READY.');
    return buildCrtScreen(lines);
  }

  function renderPetsciiArcade(frame) {
    var pct1 = Math.round((frame.b1 / 255) * 100);
    var pct2 = Math.round((frame.b2 / 255) * 100);
    var pct3 = Math.round((frame.b3 / 255) * 100);
    var lines = [
      ' *** C64 USER-PORT THERAPY ARCADE ***   ',
      ' AM-1 -> ARDUINO NANO -> C64 1200 BAUD  ',
      '----------------------------------------',
      ' WIRE: ' + frame.display.slice(0, 33),
      ' TAG : ' + frame.tag.padEnd(6, ' ') + ' CHK: $' + frame.checksum + ' (VALID)',
      '----------------------------------------',
      ' CH1 AUTONOMY P  (B1=' + String(frame.b1).padStart(3, ' ') + ' / ' + String(pct1).padStart(3, ' ') + '%)',
      ' ' + petsciiBar(pct1, 34) + ' ' + String(pct1).padStart(3, ' ') + '%',
      '                                        ',
      ' CH2 EFFORT/LOAD (B2=' + String(frame.b2).padStart(3, ' ') + ' / ' + String(pct2).padStart(3, ' ') + '%)',
      ' ' + petsciiBar(pct2, 34) + ' ' + String(pct2).padStart(3, ' ') + '%',
      '                                        ',
      ' CH3 STABILITY   (B3=' + String(frame.b3).padStart(3, ' ') + ' / ' + String(pct3).padStart(3, ' ') + '%)',
      ' ' + petsciiBar(pct3, 34) + ' ' + String(pct3).padStart(3, ' ') + '%',
      '----------------------------------------',
      ' STATUS: ' + (frame.b1 >= 179 ? 'VGOOD / TARGET BAND REACHED' : (frame.b1 >= 128 ? 'GOOD / BUILDING AUTONOMY' : 'TRACKING / ADJUST ASSIST')),
      ' NON-CLINICAL RESEARCH INSTRUMENTATION',
      ' READY.'
    ];
    return buildCrtScreen(lines);
  }

  function uint8ToBase64(bytes) {
    var bin = '';
    for (var i = 0; i < bytes.length; i++) {
      bin += String.fromCharCode(bytes[i]);
    }
    return global.btoa(bin);
  }

  global.ZoeC64Engine = {
    CONSTITUTIONAL_FLAGS: CONSTITUTIONAL_FLAGS,
    AUTO8_6502_BYTES: AUTO8_6502_BYTES,
    TAU_GRID_11: TAU_GRID_11,
    THRESH_11: THRESH_11,
    T_050: T_050,
    T_070: T_070,
    T_085: T_085,
    PTYPE_NAMES: PTYPE_NAMES,
    PTYPE_SEQ_LABELS: PTYPE_SEQ_LABELS,
    MAX_P8_RAM_BYTES: MAX_P8_RAM_BYTES,
    DATA_PTR_ADDR: DATA_PTR_ADDR,
    CODE_BASE_ADDR: CODE_BASE_ADDR,
    clamp01: clamp01,
    quantizeP: quantizeP,
    dequantizeP: dequantizeP,
    pSts: pSts,
    pFreeGait: pFreeGait,
    computeAutonomyTransfer: computeAutonomyTransfer,
    scoreMicroLevel: scoreMicroLevel,
    byteToMicroLevel: byteToMicroLevel,
    encodeP8Small: encodeP8Small,
    encodeP8AF: encodeP8AF,
    decodeP8File: decodeP8File,
    computeMetricsFromBytes: computeMetricsFromBytes,
    JSCPU6502: JSCPU6502,
    runAuto8Proof: runAuto8Proof,
    formatHexDump: formatHexDump,
    formatFlagsP: formatFlagsP,
    encodeC64Frame: encodeC64Frame,
    parseAm1Line: parseAm1Line,
    parseSeqBlocks: parseSeqBlocks,
    renderPetsciiAutocon64: renderPetsciiAutocon64,
    renderPetsciiAutosmall: renderPetsciiAutosmall,
    renderPetsciiAuto8full: renderPetsciiAuto8full,
    renderPetsciiArcade: renderPetsciiArcade,
    uint8ToBase64: uint8ToBase64
  };
})(window);
