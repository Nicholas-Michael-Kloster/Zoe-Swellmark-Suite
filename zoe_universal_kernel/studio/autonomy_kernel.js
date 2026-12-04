/* Zoe Swellmark Universal Autonomy Kernel - JavaScript UMD/CJS & CLI
 *
 * Constitutional Guardrails:
 *   advisory_only = true
 *   clinical_action_authorized = false
 *   cure_claim = false
 *   wet_lab_validation_required = true
 *   sentience_claimed = false
 *   zoe_clone_claimed = false
 *   l5_agi_qualified = false
 */
(function (root, factory) {
  "use strict";
  var exported = factory();
  if (typeof module !== "undefined" && module.exports) {
    module.exports = exported;
  }
  if (typeof globalThis !== "undefined") {
    globalThis.ZoeAutonomyKernel = exported;
  }
  if (root && typeof root === "object") {
    root.ZoeAutonomyKernel = exported;
  }
})(typeof window !== "undefined" ? window : this, function () {
  "use strict";

  var CONSTITUTIONAL_FLAGS = Object.freeze({
    advisory_only: true,
    clinical_action_authorized: false,
    cure_claim: false,
    wet_lab_validation_required: true,
    sentience_claimed: false,
    zoe_clone_claimed: false,
    l5_agi_qualified: false
  });

  var T_DEFAULT = Object.freeze([128, 179, 217]);
  var GRID_11 = Object.freeze([0, 26, 51, 77, 102, 128, 153, 179, 204, 230, 255]);
  var DEFAULT_TAUS = Object.freeze([0.5, 0.7, 0.85]);
  var GRID_21 = Object.freeze(
    Array.from({ length: 21 }, function (_, i) {
      return i / 20.0;
    })
  );

  var MAX_P8_N = 1048576;
  var MAX_COMPACT_N = 65535;
  var P8AF_COLLISION_N = 14416;

  var FORBIDDEN_PII_KEYS = new Set([
    "NAME",
    "FIRST_NAME",
    "LAST_NAME",
    "FULL_NAME",
    "MRN",
    "DOB",
    "SSN",
    "EMAIL",
    "PHONE",
    "ADDRESS",
    "PATIENT_NAME"
  ]);

  var LOG_KEYS = ["PAT", "SES", "TYPE", "N", "M", "G", "VG", "K"];
  var ID_RE = /^[A-Za-z0-9_.-]{1,64}$/;
  var SSN_LIKE_RE = /[0-9]{3}-[0-9]{2}-[0-9]{4}/;
  var MRN_PREFIX_RE = /^mrn/i;
  var UINT_RE = /^(0|[1-9][0-9]*)$/;
  var FRAC_RE = /^(0(\.[0-9]{1,6})?|1(\.0{1,6})?)$/;
  var FLOAT_TOKEN_RE = /^[+-]?([0-9]+(\.[0-9]+)?|\.[0-9]+)$/;

  function validateUnitFloat(val, label) {
    if (typeof val !== "number" || !Number.isFinite(val) || val < 0.0 || val > 1.0) {
      throw new Error(label + " must be a finite number within [0.0, 1.0]");
    }
    return val === 0 ? 0.0 : val;
  }

  function validateU8(val, label) {
    if (typeof val !== "number" || !Number.isInteger(val) || val < 0 || val > 255) {
      throw new Error(label + " must be an integer in [0, 255]");
    }
    return val;
  }

  function toUint8Array(buf, label) {
    if (buf instanceof Uint8Array) {
      return buf;
    }
    if (buf instanceof ArrayBuffer) {
      return new Uint8Array(buf);
    }
    if (Array.isArray(buf)) {
      var out = new Uint8Array(buf.length);
      for (var i = 0; i < buf.length; i += 1) {
        out[i] = validateU8(buf[i], label + "[" + i + "]");
      }
      return out;
    }
    throw new Error(label + " must be a Uint8Array, ArrayBuffer, or byte array");
  }

  function quantize_u8(p) {
    var fval = validateUnitFloat(p, "p");
    var q = Math.floor(fval * 255.0 + 0.5);
    if (q < 0) {
      return 0;
    }
    if (q > 255) {
      return 255;
    }
    return q;
  }

  function encode_p8_af(payload) {
    var raw = toUint8Array(payload, "payload");
    var n = raw.length;
    if (n > MAX_P8_N) {
      throw new Error("payload length " + n + " exceeds max " + MAX_P8_N);
    }
    var out = new Uint8Array(16 + n);
    out[0] = 0x50;
    out[1] = 0x38;
    out[2] = 0x41;
    out[3] = 0x46;
    // version = 1 (uint16 LE)
    out[4] = 1;
    out[5] = 0;
    // flags = 0 (uint16 LE)
    out[6] = 0;
    out[7] = 0;
    // N (uint32 LE)
    out[8] = n & 0xff;
    out[9] = (n >>> 8) & 0xff;
    out[10] = (n >>> 16) & 0xff;
    out[11] = (n >>> 24) & 0xff;
    // reserved = 0 (uint32 LE)
    out[12] = 0;
    out[13] = 0;
    out[14] = 0;
    out[15] = 0;
    out.set(raw, 16);
    return out;
  }

  function encode_p8_compact(payload) {
    var raw = toUint8Array(payload, "payload");
    var n = raw.length;
    if (n > MAX_P8_N) {
      throw new Error("payload length " + n + " exceeds max " + MAX_P8_N);
    }
    if (n > MAX_COMPACT_N || (n === P8AF_COLLISION_N && n >= 2 && raw[0] === 65 && raw[1] === 70)) {
      return encode_p8_af(raw);
    }
    var out = new Uint8Array(2 + n);
    out[0] = n & 0xff;
    out[1] = (n >>> 8) & 0xff;
    out.set(raw, 2);
    return out;
  }

  function decode_p8(buf) {
    var bytes = toUint8Array(buf, "buf");
    var totalLen = bytes.length;
    if (
      totalLen >= 16 &&
      bytes[0] === 0x50 &&
      bytes[1] === 0x38 &&
      bytes[2] === 0x41 &&
      bytes[3] === 0x46
    ) {
      var version = bytes[4] | (bytes[5] << 8);
      var flags = bytes[6] | (bytes[7] << 8);
      var n = (bytes[8] | (bytes[9] << 8) | (bytes[10] << 16) | (bytes[11] << 24)) >>> 0;
      var reserved = (bytes[12] | (bytes[13] << 8) | (bytes[14] << 16) | (bytes[15] << 24)) >>> 0;
      if (version !== 1) {
        throw new Error("Unsupported P8AF version: " + version);
      }
      if (flags !== 0) {
        throw new Error("Unsupported P8AF flags: " + flags);
      }
      if (reserved !== 0) {
        throw new Error("Non-zero P8AF reserved field: " + reserved);
      }
      if (n > MAX_P8_N) {
        throw new Error("P8AF payload length " + n + " exceeds max " + MAX_P8_N);
      }
      if (totalLen !== 16 + n) {
        throw new Error("P8AF length mismatch: expected " + (16 + n) + ", got " + totalLen);
      }
      return {
        header_type: "P8AF",
        payload: bytes.subarray(16)
      };
    }

    if (totalLen < 2) {
      throw new Error("Buffer too short for COMPACT2 header");
    }
    var compactN = bytes[0] | (bytes[1] << 8);
    if (totalLen !== 2 + compactN) {
      throw new Error("COMPACT2 length mismatch: expected " + (2 + compactN) + ", got " + totalLen);
    }
    return {
      header_type: "COMPACT2",
      payload: bytes.subarray(2)
    };
  }

  function eval_p8(buf, thresholds) {
    var threshInput = thresholds === undefined || thresholds === null ? T_DEFAULT : thresholds;
    if (!Array.isArray(threshInput) && !(threshInput instanceof Uint8Array)) {
      throw new Error("thresholds must be an array of uint8 values");
    }
    if (threshInput.length === 0) {
      throw new Error("thresholds cannot be empty");
    }
    var threshList = [];
    for (var i = 0; i < threshInput.length; i += 1) {
      threshList.push(validateU8(threshInput[i], "thresholds[" + i + "]"));
    }

    var decoded = decode_p8(buf);
    var headerType = decoded.header_type;
    var payload = decoded.payload;
    var n = payload.length;

    if (n === 0) {
      return {
        format: "P8",
        header_type: headerType,
        n: 0,
        sum_p: 0,
        mean_p: 0.0,
        thresholds: threshList,
        counts: new Array(threshList.length).fill(0),
        fractions: new Array(threshList.length).fill(0.0),
        grid_11_counts: new Array(11).fill(0),
        K_uniform: 0.0,
        K_trapezoid: 0.0
      };
    }

    var hist = new Int32Array(256);
    var sumP = 0;
    for (var j = 0; j < n; j += 1) {
      var b = payload[j];
      hist[b] += 1;
      sumP += b;
    }

    var above = new Int32Array(256);
    var running = 0;
    for (var val = 255; val >= 0; val -= 1) {
      above[val] = running;
      running += hist[val];
    }

    var meanP = sumP / (255.0 * n);
    var counts = new Array(threshList.length);
    var fractions = new Array(threshList.length);
    for (var m = 0; m < threshList.length; m += 1) {
      var c = above[threshList[m]];
      counts[m] = c;
      fractions[m] = c / n;
    }

    var grid11Counts = new Array(11);
    var gridSum = 0;
    for (var k = 0; k < 11; k += 1) {
      var gc = above[GRID_11[k]];
      grid11Counts[k] = gc;
      gridSum += gc;
    }

    var kUniform = gridSum / (11.0 * n);
    var midSum = 0;
    for (var km = 1; km <= 9; km += 1) {
      midSum += grid11Counts[km];
    }
    var kTrapezoid = (grid11Counts[0] * 0.5 + midSum + grid11Counts[10] * 0.5) / (10.0 * n);

    return {
      format: "P8",
      header_type: headerType,
      n: n,
      sum_p: sumP,
      mean_p: meanP,
      thresholds: threshList,
      counts: counts,
      fractions: fractions,
      grid_11_counts: grid11Counts,
      K_uniform: kUniform,
      K_trapezoid: kTrapezoid
    };
  }

  function autonomy_kernel(pValues, taus) {
    if (!Array.isArray(pValues) && !(pValues instanceof Float64Array)) {
      throw new Error("pValues must be an array of finite numbers in [0.0, 1.0]");
    }
    var tauInput = taus === undefined || taus === null ? DEFAULT_TAUS : taus;
    if (!Array.isArray(tauInput) && !(tauInput instanceof Float64Array)) {
      throw new Error("taus must be an array of finite numbers in [0.0, 1.0]");
    }
    if (tauInput.length === 0) {
      throw new Error("taus cannot be empty");
    }

    var pList = new Array(pValues.length);
    for (var j = 0; j < pValues.length; j += 1) {
      pList[j] = validateUnitFloat(pValues[j], "pValues[" + j + "]");
    }
    var tauList = new Array(tauInput.length);
    for (var m = 0; m < tauInput.length; m += 1) {
      tauList[m] = validateUnitFloat(tauInput[m], "taus[" + m + "]");
    }

    var n = pList.length;
    if (n === 0) {
      return {
        format: "FLOAT",
        n: 0,
        mean_p: 0.0,
        taus: tauList,
        A_counts: new Array(tauList.length).fill(0),
        A_fractions: new Array(tauList.length).fill(0.0),
        grid_21_counts: new Array(21).fill(0),
        K_uniform: 0.0,
        K_trapezoid: 0.0
      };
    }

    var sumP = 0.0;
    for (var idx = 0; idx < n; idx += 1) {
      sumP += pList[idx];
    }
    var meanP = sumP / n;

    var aCounts = new Array(tauList.length);
    var aFractions = new Array(tauList.length);
    for (var tIdx = 0; tIdx < tauList.length; tIdx += 1) {
      var tau = tauList[tIdx];
      var cnt = 0;
      for (var pj = 0; pj < n; pj += 1) {
        if (pList[pj] > tau) {
          cnt += 1;
        }
      }
      aCounts[tIdx] = cnt;
      aFractions[tIdx] = cnt / n;
    }

    var grid21Counts = new Array(21);
    var grid21Sum = 0;
    for (var gIdx = 0; gIdx < 21; gIdx += 1) {
      var gTau = gIdx / 20.0;
      var gCnt = 0;
      for (var gj = 0; gj < n; gj += 1) {
        if (pList[gj] > gTau) {
          gCnt += 1;
        }
      }
      grid21Counts[gIdx] = gCnt;
      grid21Sum += gCnt;
    }

    var kUniform = grid21Sum / (21.0 * n);
    var midSum = 0;
    for (var gm = 1; gm <= 19; gm += 1) {
      midSum += grid21Counts[gm];
    }
    var kTrapezoid = (grid21Counts[0] * 0.5 + midSum + grid21Counts[20] * 0.5) / (20.0 * n);

    return {
      format: "FLOAT",
      n: n,
      mean_p: meanP,
      taus: tauList,
      A_counts: aCounts,
      A_fractions: aFractions,
      grid_21_counts: grid21Counts,
      K_uniform: kUniform,
      K_trapezoid: kTrapezoid
    };
  }

  function validate_log_id(value, label) {
    var name = label || "ID";
    if (typeof value !== "string") {
      throw new Error(name + " must be a string");
    }
    if (!ID_RE.test(value)) {
      throw new Error("Invalid " + name + " format");
    }
    if (value === "." || value === "..") {
      throw new Error(name + " cannot be '.' or '..'");
    }
    if (SSN_LIKE_RE.test(value)) {
      throw new Error(name + " rejected by PII firewall (SSN-like pattern)");
    }
    if (MRN_PREFIX_RE.test(value)) {
      throw new Error(name + " rejected by PII firewall (MRN prefix)");
    }
    return value;
  }

  function parse_log_line(line) {
    if (typeof line !== "string" || line.length === 0) {
      throw new Error("Empty or non-string .LOG line");
    }
    for (var i = 0; i < line.length; i += 1) {
      var code = line.charCodeAt(i);
      if (code < 32 || code > 126) {
        throw new Error("Control or non-ASCII character in .LOG line");
      }
    }
    if (line.trim() !== line) {
      throw new Error("Leading or trailing whitespace in .LOG line");
    }

    var parts = line.split(";");
    if (parts.length !== 8) {
      throw new Error("Expected 8 fields, got " + parts.length);
    }

    var parsed = {};
    for (var idx = 0; idx < 8; idx += 1) {
      var part = parts[idx];
      var eq = part.indexOf("=");
      if (eq === -1) {
        throw new Error("Missing '=' in field: " + part);
      }
      var key = part.slice(0, eq);
      var val = part.slice(eq + 1);
      if (FORBIDDEN_PII_KEYS.has(key.toUpperCase())) {
        throw new Error("Forbidden PII field key: " + key);
      }
      var expectedKey = LOG_KEYS[idx];
      if (key !== expectedKey) {
        throw new Error("Expected key " + expectedKey + ", got " + key);
      }
      if (key === "PAT" || key === "SES" || key === "TYPE") {
        parsed[key] = validate_log_id(val, key);
      } else if (key === "N") {
        if (!UINT_RE.test(val)) {
          throw new Error("Invalid N integer: " + val);
        }
        var nVal = Number(val);
        if (!Number.isSafeInteger(nVal) || nVal < 0 || nVal > MAX_P8_N) {
          throw new Error("N out of range: " + val);
        }
        parsed.N = nVal;
      } else {
        if (!FRAC_RE.test(val)) {
          throw new Error("Invalid fraction for " + key + ": " + val);
        }
        var fVal = Number(val);
        if (!Number.isFinite(fVal) || fVal < 0.0 || fVal > 1.0) {
          throw new Error("Fraction out of range for " + key + ": " + val);
        }
        parsed[key] = fVal === 0 ? 0.0 : fVal;
      }
    }

    if (parsed.N === 0) {
      if (parsed.M !== 0.0 || parsed.G !== 0.0 || parsed.VG !== 0.0 || parsed.K !== 0.0) {
        throw new Error("When N == 0, M, G, VG, and K must all equal 0.0");
      }
    }

    return parsed;
  }

  function format2dp(val, label) {
    var fval = validateUnitFloat(val, label);
    var pct = Math.floor(fval * 100.0 + 0.5);
    if (pct < 0) {
      pct = 0;
    } else if (pct > 100) {
      pct = 100;
    }
    var whole = Math.floor(pct / 100);
    var rem = pct % 100;
    return whole + "." + (rem < 10 ? "0" + rem : String(rem));
  }

  function format_log_line(pat, ses, sessionType, p8Result) {
    var vPat = validate_log_id(pat, "PAT");
    var vSes = validate_log_id(ses, "SES");
    var vType = validate_log_id(sessionType, "TYPE");
    if (!p8Result || typeof p8Result !== "object") {
      throw new Error("p8Result must be an object");
    }
    var n = p8Result.n;
    if (typeof n !== "number" || !Number.isInteger(n) || n < 0 || n > MAX_P8_N) {
      throw new Error("Invalid n in p8Result");
    }
    if (!Array.isArray(p8Result.fractions) || p8Result.fractions.length < 3) {
      throw new Error("p8Result.fractions must have at least 3 elements");
    }
    var mStr = format2dp(p8Result.mean_p, "mean_p");
    var gStr = format2dp(p8Result.fractions[1], "fractions[1]");
    var vgStr = format2dp(p8Result.fractions[2], "fractions[2]");
    var kStr = format2dp(p8Result.K_uniform, "K_uniform");
    return (
      "PAT=" +
      vPat +
      ";SES=" +
      vSes +
      ";TYPE=" +
      vType +
      ";N=" +
      n +
      ";M=" +
      mStr +
      ";G=" +
      gStr +
      ";VG=" +
      vgStr +
      ";K=" +
      kStr
    );
  }

  function parseFloatCsv(csvText, allowEmpty) {
    if (csvText === "") {
      if (allowEmpty) {
        return [];
      }
      throw new Error("Empty CSV is not allowed here");
    }
    var tokens = csvText.split(",");
    var out = new Array(tokens.length);
    for (var i = 0; i < tokens.length; i += 1) {
      var tok = tokens[i];
      if (!FLOAT_TOKEN_RE.test(tok)) {
        throw new Error("Invalid ASCII decimal float token: " + tok);
      }
      var val = Number(tok);
      if (!Number.isFinite(val) || val < 0.0 || val > 1.0) {
        throw new Error("Float token out of [0.0, 1.0]: " + tok);
      }
      out[i] = val === 0 ? 0.0 : val;
    }
    return out;
  }

  function arraysEqual(a, b) {
    if (a.length !== b.length) {
      return false;
    }
    for (var i = 0; i < a.length; i += 1) {
      if (a[i] !== b[i]) {
        return false;
      }
    }
    return true;
  }

  function canonical_check() {
    var canonP = [0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75];
    var canonTaus = [0.5, 0.7, 0.85];
    var floatRes = autonomy_kernel(canonP, canonTaus);

    var quantized = canonP.map(quantize_u8);
    var expectedQ = [51, 102, 128, 166, 179, 204, 230, 26, 153, 191];
    if (!arraysEqual(quantized, expectedQ)) {
      throw new Error("Quantization mismatch");
    }
    var p8Bytes = encode_p8_compact(quantized);
    var p8Res = eval_p8(p8Bytes);

    var ok =
      floatRes.n === 10 &&
      Math.abs(floatRes.mean_p - 0.56) < 1e-12 &&
      arraysEqual(floatRes.A_counts, [6, 3, 1]) &&
      arraysEqual(floatRes.A_fractions, [0.6, 0.3, 0.1]) &&
      arraysEqual(
        floatRes.grid_21_counts,
        [10, 10, 9, 9, 8, 8, 8, 8, 7, 7, 6, 6, 5, 4, 3, 2, 1, 1, 0, 0, 0]
      ) &&
      floatRes.K_uniform === 112.0 / 210.0 &&
      floatRes.K_trapezoid === 0.535 &&
      p8Res.n === 10 &&
      p8Res.sum_p === 1430 &&
      p8Res.mean_p === 1430.0 / 2550.0 &&
      arraysEqual(p8Res.counts, [6, 3, 1]) &&
      arraysEqual(p8Res.fractions, [0.6, 0.3, 0.1]) &&
      arraysEqual(p8Res.grid_11_counts, [10, 9, 8, 8, 7, 6, 5, 3, 1, 0, 0]) &&
      p8Res.K_uniform === 57.0 / 110.0 &&
      p8Res.K_trapezoid === 0.52;

    if (!ok) {
      throw new Error("Canonical check verification failed");
    }
    return {
      float_result: floatRes,
      p8_result: p8Res,
      ok: true
    };
  }

  var api = {
    CONSTITUTIONAL_FLAGS: CONSTITUTIONAL_FLAGS,
    T_DEFAULT: T_DEFAULT,
    GRID_11: GRID_11,
    DEFAULT_TAUS: DEFAULT_TAUS,
    GRID_21: GRID_21,
    autonomy_kernel: autonomy_kernel,
    eval_p8: eval_p8,
    parse_log_line: parse_log_line,
    format_log_line: format_log_line,
    quantize_u8: quantize_u8,
    encode_p8_compact: encode_p8_compact,
    encode_p8_af: encode_p8_af,
    decode_p8: decode_p8,
    validate_log_id: validate_log_id,
    canonical_check: canonical_check,
    _parseFloatCsv: parseFloatCsv
  };

  if (typeof require === "function" && typeof module !== "undefined" && require.main === module) {
    var fs = require("fs");
    var args = process.argv.slice(2);
    if (args.length === 0) {
      process.stderr.write(
        "Usage: autonomy_kernel.js <eval-p8|eval-float|parse-log|to-log|canonical-check> ...\n"
      );
      process.exit(1);
    }
    var cmd = args[0];
    try {
      if (cmd === "eval-p8") {
        if (args.length !== 2) {
          throw new Error("eval-p8 requires <path>");
        }
        var p8Data = fs.readFileSync(args[1]);
        process.stdout.write(JSON.stringify(eval_p8(p8Data)) + "\n");
      } else if (cmd === "eval-float") {
        if (args.length !== 2 && args.length !== 3) {
          throw new Error("eval-float requires <p_csv> [taus_csv]");
        }
        var pVals = parseFloatCsv(args[1], true);
        var taus = args.length === 3 ? parseFloatCsv(args[2], false) : DEFAULT_TAUS.slice();
        process.stdout.write(JSON.stringify(autonomy_kernel(pVals, taus)) + "\n");
      } else if (cmd === "parse-log") {
        if (args.length !== 2) {
          throw new Error("parse-log requires <line>");
        }
        process.stdout.write(JSON.stringify(parse_log_line(args[1])) + "\n");
      } else if (cmd === "to-log") {
        if (args.length !== 5) {
          throw new Error("to-log requires <pat> <ses> <type> <path.p8>");
        }
        validate_log_id(args[1], "PAT");
        validate_log_id(args[2], "SES");
        validate_log_id(args[3], "TYPE");
        var raw = fs.readFileSync(args[4]);
        var res = eval_p8(raw);
        process.stdout.write(format_log_line(args[1], args[2], args[3], res) + "\n");
      } else if (cmd === "canonical-check") {
        if (args.length !== 1) {
          throw new Error("canonical-check takes no extra arguments");
        }
        process.stdout.write(JSON.stringify(canonical_check()) + "\n");
      } else {
        throw new Error("Unknown subcommand: " + cmd);
      }
    } catch (err) {
      process.stderr.write("Error: " + (err && err.message ? err.message : String(err)) + "\n");
      process.exit(1);
    }
  }

  return api;
});
