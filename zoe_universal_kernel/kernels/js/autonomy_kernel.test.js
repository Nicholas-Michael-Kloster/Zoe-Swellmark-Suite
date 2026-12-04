"use strict";

var test = require("node:test");
var assert = require("node:assert/strict");
var fs = require("node:fs");
var os = require("node:os");
var path = require("node:path");
var childProcess = require("node:child_process");

var kernel = require("./autonomy_kernel.js");

test("constants and constitutional flags match specification", function () {
  assert.deepEqual(Array.from(kernel.T_DEFAULT), [128, 179, 217]);
  assert.deepEqual(Array.from(kernel.GRID_11), [0, 26, 51, 77, 102, 128, 153, 179, 204, 230, 255]);
  assert.equal(kernel.GRID_21.length, 21);
  assert.equal(kernel.GRID_21[0], 0.0);
  assert.equal(kernel.GRID_21[10], 0.5);
  assert.equal(kernel.GRID_21[20], 1.0);
  assert.deepEqual(kernel.CONSTITUTIONAL_FLAGS, {
    advisory_only: true,
    clinical_action_authorized: false,
    cure_claim: false,
    wet_lab_validation_required: true,
    sentience_claimed: false,
    zoe_clone_claimed: false,
    l5_agi_qualified: false
  });
});

test("canonical 10-value float and .P8 vectors match Addendum #1 bit-for-bit", function () {
  var check = kernel.canonical_check();
  assert.equal(check.ok, true);
  assert.equal(check.float_result.n, 10);
  assert.equal(check.float_result.mean_p, 0.5599999999999999);
  assert.deepEqual(check.float_result.A_counts, [6, 3, 1]);
  assert.deepEqual(check.float_result.A_fractions, [0.6, 0.3, 0.1]);
  assert.deepEqual(
    check.float_result.grid_21_counts,
    [10, 10, 9, 9, 8, 8, 8, 8, 7, 7, 6, 6, 5, 4, 3, 2, 1, 1, 0, 0, 0]
  );
  assert.equal(check.float_result.K_uniform, 112.0 / 210.0);
  assert.equal(check.float_result.K_trapezoid, 0.535);

  assert.equal(check.p8_result.header_type, "COMPACT2");
  assert.equal(check.p8_result.n, 10);
  assert.equal(check.p8_result.sum_p, 1430);
  assert.equal(check.p8_result.mean_p, 1430.0 / 2550.0);
  assert.deepEqual(check.p8_result.counts, [6, 3, 1]);
  assert.deepEqual(check.p8_result.fractions, [0.6, 0.3, 0.1]);
  assert.deepEqual(check.p8_result.grid_11_counts, [10, 9, 8, 8, 7, 6, 5, 3, 1, 0, 0]);
  assert.equal(check.p8_result.K_uniform, 57.0 / 110.0);
  assert.equal(check.p8_result.K_trapezoid, 0.52);
});

test("quantize_u8 matches GRID_11 and canonical values", function () {
  var gridInputs = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0];
  assert.deepEqual(gridInputs.map(kernel.quantize_u8), Array.from(kernel.GRID_11));
  assert.deepEqual([0.5, 0.7, 0.85].map(kernel.quantize_u8), [128, 179, 217]);
  assert.throws(function () {
    kernel.quantize_u8(Number.NaN);
  });
  assert.throws(function () {
    kernel.quantize_u8(-0.001);
  });
  assert.throws(function () {
    kernel.quantize_u8(1.001);
  });
});

test("eval_p8 handles N=0, N=1, boundaries, all-0, all-255, and subj07_w3d2", function () {
  var emptyCompact = kernel.encode_p8_compact([]);
  assert.equal(emptyCompact.length, 2);
  var resEmpty = kernel.eval_p8(emptyCompact);
  assert.equal(resEmpty.header_type, "COMPACT2");
  assert.equal(resEmpty.n, 0);
  assert.equal(resEmpty.sum_p, 0);
  assert.equal(resEmpty.mean_p, 0.0);
  assert.deepEqual(resEmpty.counts, [0, 0, 0]);
  assert.deepEqual(resEmpty.grid_11_counts, new Array(11).fill(0));
  assert.equal(resEmpty.K_uniform, 0.0);
  assert.equal(resEmpty.K_trapezoid, 0.0);

  var boundary = kernel.encode_p8_compact([127, 128, 129, 178, 179, 180, 216, 217, 218]);
  var resBound = kernel.eval_p8(boundary);
  assert.deepEqual(resBound.counts, [7, 4, 1]);

  var allZero = kernel.eval_p8(kernel.encode_p8_compact(new Uint8Array(32)));
  assert.equal(allZero.sum_p, 0);
  assert.deepEqual(allZero.grid_11_counts, new Array(11).fill(0));

  var all255 = kernel.eval_p8(kernel.encode_p8_compact(new Uint8Array(32).fill(255)));
  assert.equal(all255.sum_p, 32 * 255);
  assert.equal(all255.mean_p, 1.0);
  assert.deepEqual(all255.grid_11_counts, [32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 0]);

  var pattern14 = [102, 102, 204, 204, 230, 230, 230, 204, 204, 204, 204, 102, 102, 102];
  var subjPayload = new Uint8Array(184);
  subjPayload[0] = 51;
  subjPayload[1] = 51;
  for (var i = 2; i <= 182; i += 1) {
    subjPayload[i] = pattern14[(i - 2) % 14];
  }
  subjPayload[183] = 204;
  var subjRes = kernel.eval_p8(kernel.encode_p8_compact(subjPayload));
  assert.equal(subjRes.n, 184);
  assert.equal(subjRes.sum_p, 31716);
  assert.equal(subjRes.mean_p, 0.6759590792838874);
  assert.deepEqual(subjRes.counts, [118, 118, 39]);
  assert.deepEqual(subjRes.grid_11_counts, [184, 184, 182, 182, 118, 118, 118, 118, 39, 0, 0]);
  assert.equal(subjRes.K_uniform, 0.6141304347826086);
  assert.equal(subjRes.K_trapezoid, 0.6255434782608695);
  assert.equal(
    kernel.format_log_line("subj07", "week3_day2", "knee_gait", subjRes),
    "PAT=subj07;SES=week3_day2;TYPE=knee_gait;N=184;M=0.68;G=0.64;VG=0.21;K=0.61"
  );
});

test("P8AF N=14416 'AF' collision, large N=70000, and malformed headers", function () {
  var collisionPayload = new Uint8Array(14416).fill(200);
  collisionPayload[0] = 65; // 'A'
  collisionPayload[1] = 70; // 'F'
  var encodedCollision = kernel.encode_p8_compact(collisionPayload);
  assert.equal(encodedCollision.length, 16 + 14416);
  var decodedCollision = kernel.eval_p8(encodedCollision);
  assert.equal(decodedCollision.header_type, "P8AF");
  assert.equal(decodedCollision.n, 14416);

  var largePayload = new Uint8Array(70000).fill(180);
  var encodedLarge = kernel.encode_p8_compact(largePayload);
  assert.equal(encodedLarge.length, 16 + 70000);
  var resLarge = kernel.eval_p8(encodedLarge);
  assert.equal(resLarge.header_type, "P8AF");
  assert.equal(resLarge.n, 70000);
  assert.deepEqual(resLarge.counts, [70000, 70000, 0]);

  // Truncated P8AF headers of length 4..15 must fail
  for (var len = 0; len < 16; len += 1) {
    if (len === 2) {
      continue;
    }
    var bad = new Uint8Array(len);
    if (len >= 4) {
      bad[0] = 0x50;
      bad[1] = 0x38;
      bad[2] = 0x41;
      bad[3] = 0x46;
    }
    assert.throws(function () {
      kernel.eval_p8(bad);
    });
  }

  // Bad P8AF version/flags/reserved
  var badVer = kernel.encode_p8_af([1, 2, 3]);
  badVer[4] = 2;
  assert.throws(function () {
    kernel.eval_p8(badVer);
  });

  var badFlags = kernel.encode_p8_af([1, 2, 3]);
  badFlags[6] = 1;
  assert.throws(function () {
    kernel.eval_p8(badFlags);
  });

  var badRes = kernel.encode_p8_af([1, 2, 3]);
  badRes[12] = 1;
  assert.throws(function () {
    kernel.eval_p8(badRes);
  });
});

test("autonomy_kernel float boundary and invalid value validation", function () {
  var empty = kernel.autonomy_kernel([]);
  assert.equal(empty.n, 0);
  assert.equal(empty.mean_p, 0.0);
  assert.deepEqual(empty.A_counts, [0, 0, 0]);

  var boundary = kernel.autonomy_kernel([0.5, 0.7, 0.85]);
  assert.deepEqual(boundary.A_counts, [2, 1, 0]);

  assert.throws(function () {
    kernel.autonomy_kernel([Number.NaN]);
  });
  assert.throws(function () {
    kernel.autonomy_kernel([Number.POSITIVE_INFINITY]);
  });
  assert.throws(function () {
    kernel.autonomy_kernel([-0.1]);
  });
  assert.throws(function () {
    kernel.autonomy_kernel([1.01]);
  });
  assert.throws(function () {
    kernel.autonomy_kernel([0.5], []);
  });
  assert.throws(function () {
    kernel.autonomy_kernel([], []);
  });
  assert.throws(function () {
    kernel.eval_p8(kernel.encode_p8_compact([128]), []);
  });
  assert.throws(function () {
    kernel.eval_p8(kernel.encode_p8_compact([]), []);
  });
});

test(".LOG parser, formatter, and PII firewall rules", function () {
  var valid = kernel.parse_log_line(
    "PAT=subj07;SES=week1_day1;TYPE=knee_gait;N=160;M=0.52;G=0.45;VG=0.12;K=0.47"
  );
  assert.deepEqual(valid, {
    PAT: "subj07",
    SES: "week1_day1",
    TYPE: "knee_gait",
    N: 160,
    M: 0.52,
    G: 0.45,
    VG: 0.12,
    K: 0.47
  });

  var zeroValid = kernel.parse_log_line(
    "PAT=golden10;SES=empty;TYPE=check;N=0;M=0.0;G=0.00;VG=0;K=0.000"
  );
  assert.equal(zeroValid.N, 0);
  assert.equal(zeroValid.M, 0.0);

  var invalidLines = [
    "",
    " PAT=subj07;SES=s1;TYPE=t1;N=1;M=0.50;G=0.00;VG=0.00;K=0.50",
    "PAT=subj07;SES=s1;TYPE=t1;N=1;M=0.50;G=0.00;VG=0.00;K=0.50\n",
    "PAT=subj07;SES=s1;TYPE=t1;N=1;M=0.50;G=0.00;VG=0.00;K=0.50;",
    "SES=s1;PAT=subj07;TYPE=t1;N=1;M=0.50;G=0.00;VG=0.00;K=0.50",
    "PAT=subj07;SES=s1;TYPE=t1;N=1;M=0.50;G=0.00;VG=0.00",
    "MRN=12345;SES=s1;TYPE=t1;N=1;M=0.50;G=0.00;VG=0.00;K=0.50",
    "PAT=mrn999;SES=s1;TYPE=t1;N=1;M=0.50;G=0.00;VG=0.00;K=0.50",
    "PAT=123-45-6789;SES=s1;TYPE=t1;N=1;M=0.50;G=0.00;VG=0.00;K=0.50",
    "PAT=.;SES=s1;TYPE=t1;N=1;M=0.50;G=0.00;VG=0.00;K=0.50",
    "PAT=..;SES=s1;TYPE=t1;N=1;M=0.50;G=0.00;VG=0.00;K=0.50",
    "PAT=a@b.com;SES=s1;TYPE=t1;N=1;M=0.50;G=0.00;VG=0.00;K=0.50",
    "PAT=subj07;SES=s1;TYPE=t1;N=-1;M=0.50;G=0.00;VG=0.00;K=0.50",
    "PAT=subj07;SES=s1;TYPE=t1;N=1;M=NaN;G=0.00;VG=0.00;K=0.50",
    "PAT=subj07;SES=s1;TYPE=t1;N=1;M=0.50;G=1.05;VG=0.00;K=0.50",
    "PAT=subj07;SES=s1;TYPE=t1;N=1;M=0.50;G=0.00;VG=-0.1;K=0.50",
    "PAT=subj07;SES=s1;TYPE=t1;N=0;M=0.10;G=0.00;VG=0.00;K=0.00"
  ];
  for (var i = 0; i < invalidLines.length; i += 1) {
    assert.throws(function () {
      kernel.parse_log_line(invalidLines[i]);
    }, "Expected rejection for: " + invalidLines[i]);
  }
});

test("CLI executes all 5 subcommands and enforces strict decimal CSV validation", function () {
  var scriptPath = path.join(__dirname, "autonomy_kernel.js");
  var tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "zuk_js_test_"));
  try {
    var p8Path = path.join(tmpDir, "golden_10.p8");
    fs.writeFileSync(
      p8Path,
      Buffer.from([0x0a, 0x00, 51, 102, 128, 166, 179, 204, 230, 26, 153, 191])
    );

    var outP8 = JSON.parse(
      childProcess.execFileSync(process.execPath, [scriptPath, "eval-p8", p8Path], {
        encoding: "utf8"
      })
    );
    assert.equal(outP8.format, "P8");
    assert.equal(outP8.sum_p, 1430);

    var outFloat = JSON.parse(
      childProcess.execFileSync(
        process.execPath,
        [scriptPath, "eval-float", "0.2,0.4,0.5,0.65,0.7,0.8,0.9,0.1,0.6,0.75"],
        { encoding: "utf8" }
      )
    );
    assert.equal(outFloat.format, "FLOAT");
    assert.equal(outFloat.n, 10);
    assert.equal(outFloat.mean_p, 0.5599999999999999);

    var outLog = childProcess
      .execFileSync(
        process.execPath,
        [scriptPath, "to-log", "golden10", "vector_v1", "canonical_check", p8Path],
        { encoding: "utf8" }
      )
      .trim();
    assert.equal(
      outLog,
      "PAT=golden10;SES=vector_v1;TYPE=canonical_check;N=10;M=0.56;G=0.30;VG=0.10;K=0.52"
    );

    var parsedLog = JSON.parse(
      childProcess.execFileSync(process.execPath, [scriptPath, "parse-log", outLog], {
        encoding: "utf8"
      })
    );
    assert.equal(parsedLog.PAT, "golden10");
    assert.equal(parsedLog.N, 10);

    var canonOut = JSON.parse(
      childProcess.execFileSync(process.execPath, [scriptPath, "canonical-check"], {
        encoding: "utf8"
      })
    );
    assert.equal(canonOut.ok, true);

    var badFloatArgs = [
      ["eval-float", "0x1.0p-1"],
      ["eval-float", "0.5_0"],
      ["eval-float", "NaN"],
      ["eval-float", "0.1,,0.2"],
      ["eval-float", "0.1,0.2", ""]
    ];
    for (var j = 0; j < badFloatArgs.length; j += 1) {
      assert.throws(function () {
        childProcess.execFileSync(process.execPath, [scriptPath].concat(badFloatArgs[j]), {
          stdio: "pipe"
        });
      });
    }
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});
