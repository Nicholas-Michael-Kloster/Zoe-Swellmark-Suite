/* Zoe Swellmark Universal Autonomy Kernel - Offline Studio Presets
 *
 * Self-contained inline fixtures so file:// works identically to http://
 * with zero fetch() calls and zero external dependencies.
 */
(function (root, factory) {
  "use strict";
  var exported = factory();
  if (typeof module !== "undefined" && module.exports) {
    module.exports = exported;
  }
  if (typeof globalThis !== "undefined") {
    globalThis.ZOE_PRESETS = exported;
  }
  if (root && typeof root === "object") {
    root.ZOE_PRESETS = exported;
  }
})(typeof window !== "undefined" ? window : this, function () {
  "use strict";

  var PATTERN_14 = [102, 102, 204, 204, 230, 230, 230, 204, 204, 204, 204, 102, 102, 102];

  function buildSubj07Payload() {
    var payload = new Array(184);
    payload[0] = 51;
    payload[1] = 51;
    for (var i = 2; i <= 182; i += 1) {
      payload[i] = PATTERN_14[(i - 2) % 14];
    }
    payload[183] = 204;
    return payload;
  }

  function withCompactHeader(payload) {
    var n = payload.length;
    var out = new Array(2 + n);
    out[0] = n & 0xff;
    out[1] = (n >>> 8) & 0xff;
    for (var i = 0; i < n; i += 1) {
      out[2 + i] = payload[i];
    }
    return out;
  }

  var subj07Payload = buildSubj07Payload();
  var subj07P8Bytes = withCompactHeader(subj07Payload);

  var golden10Payload = [51, 102, 128, 166, 179, 204, 230, 26, 153, 191];
  var golden10Float = [0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75];
  var golden10P8Bytes = withCompactHeader(golden10Payload);

  var sessionsLog = [
    "PAT=subj07;SES=week1_day1;TYPE=knee_gait;N=160;M=0.52;G=0.45;VG=0.12;K=0.47",
    "PAT=subj07;SES=week2_day1;TYPE=knee_gait;N=172;M=0.60;G=0.55;VG=0.17;K=0.54",
    "PAT=subj07;SES=week3_day2;TYPE=knee_gait;N=184;M=0.68;G=0.64;VG=0.21;K=0.61",
    "PAT=golden10;SES=vector_v1;TYPE=canonical_check;N=10;M=0.56;G=0.30;VG=0.10;K=0.52"
  ];

  var presets = {
    subj07_w3d2: {
      id: "subj07_w3d2",
      label: "subj07_w3d2 (N=184, knee_gait)",
      session: {
        PAT: "subj07",
        SES: "week3_day2",
        TYPE: "knee_gait"
      },
      header_bytes: [0xb8, 0x00],
      payload: subj07Payload,
      p8_bytes: subj07P8Bytes,
      float_values: subj07Payload.map(function (b) {
        return Number((b / 255.0).toFixed(4));
      }),
      micro_log: sessionsLog[2]
    },
    golden_10: {
      id: "golden_10",
      label: "golden_10 (N=10, Canonical Addendum #1)",
      session: {
        PAT: "golden10",
        SES: "vector_v1",
        TYPE: "canonical_check"
      },
      header_bytes: [0x0a, 0x00],
      payload: golden10Payload,
      p8_bytes: golden10P8Bytes,
      float_values: golden10Float,
      micro_log: sessionsLog[3]
    }
  };

  return {
    SCHEMA_VERSION: "zoe.swellmark.universal_kernel.v1",
    BRAND: "Zoe Swellmark Universal Autonomy Kernel",
    CONSTITUTIONAL: {
      advisory_only: true,
      clinical_action_authorized: false,
      cure_claim: false,
      wet_lab_validation_required: true,
      sentience_claimed: false,
      zoe_clone_claimed: false,
      l5_agi_qualified: false
    },
    PARITY_RUNTIMES: ["C99", "C++17", "Rust", "JVM", "JS", "Python"],
    SESSIONS_LOG: sessionsLog,
    PRESETS: presets
  };
});
