import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PROJECT_ROOT = path.resolve(__dirname, "..");

const SCAN_DIRS = ["port_bundle", "google_sites_embeds"];
const SCAN_FILES = ["site_integration_patch.json"];

const EXPECTED_DELIVERABLE_FILES = [
  "port_bundle/research-universe/index.html",
  "port_bundle/research-universe/universe.css",
  "port_bundle/research-universe/universe.js",
  "port_bundle/aza-studio-v3/index.html",
  "port_bundle/aza-studio-v3/aza_v3.css",
  "port_bundle/aza-studio-v3/aza_v3.js",
  "google_sites_embeds/19_research_universe.html",
  "google_sites_embeds/20_aza_studio_v3.html",
  "site_integration_patch.json"
];

const BINARY_EXTS = new Set([
  ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".avif", ".ico",
  ".woff", ".woff2", ".ttf", ".otf", ".eot",
  ".mp3", ".wav", ".ogg", ".mp4", ".webm", ".mov", ".m4v",
  ".pdf", ".zip", ".gz", ".tar", ".wasm", ".bin"
]);

const FORBIDDEN_FILE_EXTS = new Set([
  ".pptx", ".ppt", ".scad", ".stl", ".step", ".stp", ".dxf",
  ".d64", ".prg", ".p8", ".p", ".pbin",
  ".c", ".cpp", ".cc", ".cxx", ".rs", ".h", ".hpp",
  ".apk", ".iso", ".csv", ".keystore", ".jks"
]);

function walkFiles(dir, out = []) {
  if (!fs.existsSync(dir)) return out;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === ".git" || entry.name === "node_modules" || entry.name === "__pycache__") continue;
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      walkFiles(full, out);
    } else if (entry.isFile()) {
      out.push(full);
    }
  }
  return out;
}

function collectDeliverableFiles() {
  const files = [];
  for (const dirRel of SCAN_DIRS) {
    walkFiles(path.join(PROJECT_ROOT, dirRel), files);
  }
  for (const fileRel of SCAN_FILES) {
    const full = path.join(PROJECT_ROOT, fileRel);
    if (fs.existsSync(full) && fs.statSync(full).isFile()) {
      files.push(full);
    }
  }
  return files.sort();
}

function isLikelyText(full, buf) {
  const ext = path.extname(full).toLowerCase();
  if (BINARY_EXTS.has(ext) || FORBIDDEN_FILE_EXTS.has(ext)) {
    return false;
  }
  const sampleLen = Math.min(buf.length, 4096);
  for (let i = 0; i < sampleLen; i += 1) {
    if (buf[i] === 0) return false;
  }
  return true;
}

function buildForbiddenTokenChecks() {
  const tauWord = ["t", "a", "u"].join("");
  const phiWord = ["p", "h", "i"].join("");
  const lamWord = ["l", "a", "m", "b", "d", "a"].join("");
  const alpWord = ["a", "l", "p", "h", "a"].join("");
  const sigWord = ["s", "i", "g", "m", "a"].join("");
  const gamWord = ["g", "a", "m", "m", "a"].join("");
  const kktWord = ["k", "k", "t"].join("");
  const kktUpper = kktWord.toUpperCase();
  const tauUni = String.fromCharCode(0x03c4);
  const phiUni1 = String.fromCharCode(0x03c6);
  const phiUni2 = String.fromCharCode(0x03d5);
  const gammaUni = String.fromCharCode(0x03b3);
  const deltaUni = String.fromCharCode(0x0394);
  const capPhiUni = String.fromCharCode(0x03a6);
  const tsallisWord = ["t", "s", "a", "l", "l", "i", "s"].join("");
  const bandpassWord = ["B", "a", "n", "d", "p", "a", "s", "s"].join("");

  return [
    {
      label: "accessible volume symbol",
      re: new RegExp(`(?:\\bA_(?:${tauWord}|${tauUni}|\\{${tauUni}[^}]*\\})|A_\\\\${tauWord}|A_\\d+\\.\\d+\\(p\\))`)
    },
    {
      label: "weighted functional symbol",
      re: new RegExp(`(?:\\bK_(?:${phiWord}|${phiUni1}|${phiUni2})|K_\\\\${phiWord})`)
    },
    {
      label: "indicator function notation",
      re: new RegExp(["1\\[", "p\\(", "x\\)"].join(""))
    },
    {
      label: "kernel derivative notation",
      re: new RegExp(`(?:\\b${phiWord}|\\\\${phiWord}|${phiUni1}|${phiUni2})'\\s*\\(`)
    },
    {
      label: "capped-Tsallis solver identifier",
      re: new RegExp(`\\b${["solve", "capped", tsallisWord].join("_")}\\b`)
    },
    {
      label: "bandpass KKT solver identifier",
      re: new RegExp(`\\b(?:${["solve", bandpassWord, kktUpper].join("")}|${["solve", bandpassWord, kktUpper].join("_")})\\b`)
    },
    {
      label: "KKT residual or command token",
      re: new RegExp(`\\b(?:${kktWord}_max_residual|${kktWord}Residual|${kktWord}Check|solve-${kktWord})\\b`)
    },
    {
      label: "semantic entropy delta token",
      re: new RegExp(`(?:\\bDelta|${deltaUni})H_${["s", "e", "m"].join("")}\\b`)
    },
    {
      label: "voice coupling gain token",
      re: new RegExp(`(?:\\bPhi|${capPhiUni})_${["v", "o", "i", "c", "e"].join("")}\\b`)
    },
    {
      label: "Goldilocks surprisal constant",
      re: new RegExp(["(?:S\\*\\s*=\\s*6", "\\.8|6", "\\.8\\s*bits|\\bS\\*)"].join(""))
    },
    {
      label: "tolerance sigma parameter",
      re: new RegExp(`\\b${sigWord}_(?:v|M|e|${phiWord})\\b`)
    },
    {
      label: "scoring weight parameter",
      re: new RegExp(`\\bw_(?:${["perf", "sym", "effort", "task", "comfort", ["load", "safety"].join("_")].join("|")})\\b`)
    },
    {
      label: "weakest-link exponent composite formula",
      re: new RegExp(
        "(?:" +
          [
            "\\(\\s*min(?:_j)?\\s+p_j\\s*\\)\\^0\\.45",
            "Math\\.pow\\([^)]*,\\s*0\\.45\\)",
            "Math\\.pow\\([^)]*,\\s*0\\.55\\)",
            "\\bp_task\\b"
          ].join("|") +
          ")"
      )
    },
    {
      label: "exponential decay formula",
      re: new RegExp(`exp\\(\\s*-\\s*\\\\?${lamWord}`)
    },
    {
      label: "Math.exp scorer call",
      re: new RegExp(["M", "ath\\.e", "xp\\("].join(""))
    },
    {
      label: "KKT clip vector formula",
      re: new RegExp(["c", "lip\\(\\s*\\["].join(""))
    },
    {
      label: "Tsallis KKT bracket factor",
      re: new RegExp(`\\[\\(\\s*${alpWord}\\s*-\\s*1\\s*\\)`)
    },
    {
      label: "bandpass floor or ceiling threshold token",
      re: new RegExp(`\\b${tauWord}_(?:min|max|high|s)\\b|\\b${tauUni}_s\\b|\\b${gamWord}_s\\b|\\b${gammaUni}_s\\b`)
    },
    {
      label: "standalone tau symbol",
      re: new RegExp(`\\b${tauWord}\\b|${tauUni}`)
    },
    {
      label: "capped-Tsallis solver label",
      re: new RegExp(["c", "apped[-_]?ts", "allis"].join(""), "i")
    },
    {
      label: "bandpass functional symbol",
      re: new RegExp(`\\b${["K", "band"].join("_")}\\b`)
    },
    {
      label: "prosodic resonance volume symbol",
      re: new RegExp(`\\bR_(?:${tauWord}|${tauUni})\\b`)
    },
    {
      label: "prosodic meter entropy symbol",
      re: new RegExp(`\\bH_${["m", "e", "t", "e", "r"].join("")}\\b`)
    },
    {
      label: "proprietary probability distribution notation",
      re: new RegExp(`\\bp\\(x\\)|\\bp\\*\\(x\\)|p_i\\^?\\*`)
    },
    {
      label: "quantization 240 formula or Q_240 / Q-240 token",
      re: new RegExp(
        "(?:" +
          [
            `\\bQ[-_]${["24", "0"].join("")}\\b`,
            `\\*\\s*${["24", "0"].join("")}\\b`,
            `\\b${["24", "0"].join("")}\\s*\\*`
          ].join("|") +
          ")"
      )
    },
    {
      label: "proprietary moment/metric/theorem symbols",
      re: new RegExp(
        [
          "\\bM_4\\^\\{?1\\/4\\}?",
          "\\bM_[2k]\\(p\\)",
          "\\bQ_240\\(p\\)",
          "\\bd_FR\\(p",
          "\\bK_u\\b",
          "\\bTheorem\\s+15\\b",
          ["Prefix", "Pruning"].join("-")
        ].join("|")
      )
    },
    {
      label: "stripped proprietary JS helper identifier",
      re: new RegExp(
        [
          ["compute", "Accessible", "Volume"].join(""),
          ["compute", "Layer", "Cake", "Ruler"].join(""),
          ["mask", "Equation", "IfNda"].join(""),
          ["update", "Home", "Calculator"].join("")
        ].join("|")
      )
    }
  ];
}

test("all expected Track 23 IP-locked deliverables exist and are non-empty", () => {
  const missing = [];
  for (const rel of EXPECTED_DELIVERABLE_FILES) {
    const full = path.join(PROJECT_ROOT, rel);
    if (!fs.existsSync(full) || !fs.statSync(full).isFile() || fs.statSync(full).size === 0) {
      missing.push(rel);
    }
  }
  assert.equal(missing.length, 0, `Missing or empty deliverables:\n${missing.join("\n")}`);
});

test("zero proprietary binary/source/CAD/deck/solver files exist in deliverable bundles", () => {
  const files = collectDeliverableFiles();
  const violations = [];

  for (const full of files) {
    const rel = path.relative(PROJECT_ROOT, full).replace(/\\/g, "/");
    const ext = path.extname(full).toLowerCase();
    if (FORBIDDEN_FILE_EXTS.has(ext) || ext === ".py") {
      violations.push(`forbidden extension (${ext}): ${rel}`);
    }
  }

  assert.equal(violations.length, 0, `Proprietary files found in deliverable bundles:\n${violations.join("\n")}`);
});

test("zero proprietary formulas, equations, weights, solvers, or Math.exp scorers exist in deliverables", () => {
  const files = collectDeliverableFiles();
  assert.ok(files.length >= EXPECTED_DELIVERABLE_FILES.length, "Expected deliverable files to scan");

  const checks = buildForbiddenTokenChecks();
  const hits = [];

  for (const full of files) {
    const rel = path.relative(PROJECT_ROOT, full).replace(/\\/g, "/");
    const buf = fs.readFileSync(full);
    if (!isLikelyText(full, buf)) continue;

    const text = buf.toString("utf8");
    for (const chk of checks) {
      const m = text.match(chk.re);
      if (m) {
        hits.push(`${rel}: matched [${chk.label}] -> ${JSON.stringify(m[0])}`);
      }
    }
  }

  assert.equal(hits.length, 0, `Secret-sauce IP lock violations detected:\n${hits.join("\n")}`);
});
