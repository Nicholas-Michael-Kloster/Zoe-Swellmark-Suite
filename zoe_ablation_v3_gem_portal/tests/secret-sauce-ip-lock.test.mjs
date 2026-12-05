import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..");

const SKIP_DIRS = new Set([".git", "node_modules", "__pycache__"]);
const SKIP_TEXT_SCAN_REL = new Set([
  "SHA256SUMS.track25",
  "tests/secret-sauce-ip-lock.test.mjs",
  "tests/hygiene-csp-constitution.test.mjs"
]);

const BINARY_EXTS = new Set([
  ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".avif", ".ico",
  ".woff", ".woff2", ".ttf", ".otf", ".eot",
  ".mp3", ".wav", ".ogg", ".mp4", ".webm", ".mov", ".m4v",
  ".pdf", ".zip", ".gz", ".tar", ".wasm", ".bin"
]);

const FORBIDDEN_FILE_EXTS = new Set([
  ".zip", ".pptx", ".ppt", ".scad", ".stl", ".step", ".stp",
  ".d64", ".prg", ".p8", ".p", ".pbin",
  ".c", ".cpp", ".cc", ".cxx", ".rs", ".h", ".hpp",
  ".npz", ".apk", ".iso", ".csv", ".keystore", ".jks"
]);

function walkAllFiles(dir, out = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (SKIP_DIRS.has(entry.name)) continue;
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      walkAllFiles(full, out);
    } else if (entry.isFile()) {
      out.push(full);
    }
  }
  return out;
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
  const tauUni = String.fromCharCode(0x03c4);
  const phiUni1 = String.fromCharCode(0x03c6);
  const phiUni2 = String.fromCharCode(0x03d5);
  const deltaUni = String.fromCharCode(0x0394);
  const capPhiUni = String.fromCharCode(0x03a6);

  return [
    {
      label: "accessible volume symbol",
      re: new RegExp(`(?:\\bA_(?:${tauWord}|${tauUni})|A_\\\\${tauWord})`)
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
      label: "capped-entropic solver identifier",
      re: new RegExp(`\\b${["solve", "capped", "tsallis"].join("_")}\\b`)
    },
    {
      label: "bandpass KKT solver identifier",
      re: new RegExp(`\\b${["solve", "Bandpass", "KKT"].join("")}\\b`)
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
      label: "surprisal constant",
      re: new RegExp(["S\\*\\s*=\\s*6", "\\.8"].join(""))
    },
    {
      label: "tolerance sigma parameter",
      re: new RegExp(`\\b${sigWord}_(?:v|M|e|${phiWord})\\b`)
    },
    {
      label: "scoring weight parameter",
      re: new RegExp(`\\bw_(?:${["perf", "sym", "effort", "task", "comfort", ["load", "safety"].join("_")].join("|")})`)
    },
    {
      label: "coupling min-power formula",
      re: new RegExp(["\\(\\s*min\\s+", "p_j\\s*\\)\\^", "0\\.45"].join(""))
    },
    {
      label: "exponential decay formula",
      re: new RegExp(`exp\\(\\s*-\\s*\\\\?${lamWord}`)
    },
    {
      label: "KKT clip vector formula",
      re: new RegExp(["c", "lip\\(\\s*\\["].join(""))
    },
    {
      label: "entropic KKT bracket factor",
      re: new RegExp(`\\[\\(\\s*${alpWord}\\s*-\\s*1\\s*\\)`)
    },
    {
      label: "bandpass floor threshold token",
      re: new RegExp(`\\b${tauWord}_min\\b`)
    },
    {
      label: "bandpass ceiling threshold token",
      re: new RegExp(`\\b${tauWord}_max\\b`)
    },
    {
      label: "capped-entropic solver label",
      re: new RegExp(["c", "apped[-_]?ts", "allis"].join(""), "i")
    },
    {
      label: "bandpass functional symbol",
      re: new RegExp(`\\b${["K", "band"].join("_")}\\b`)
    },
    {
      label: "prosodic resonance volume symbol",
      re: new RegExp(`\\bR_${tauWord}\\b`)
    },
    {
      label: "prosodic meter entropy symbol",
      re: new RegExp(`\\bH_${["m", "e", "t", "e", "r"].join("")}\\b`)
    }
  ];
}

test("zero forbidden source, archive, CAD, binary, or unauthorized Python files remain in workspace", () => {
  const allFiles = walkAllFiles(REPO_ROOT);
  const violations = [];

  for (const full of allFiles) {
    const rel = path.relative(REPO_ROOT, full).replace(/\\/g, "/");
    const ext = path.extname(full).toLowerCase();
    if (FORBIDDEN_FILE_EXTS.has(ext)) {
      violations.push(`forbidden extension (${ext}): ${rel}`);
    }
    if (ext === ".py" && rel !== "tests/playwright_e2e.py") {
      violations.push(`forbidden Python file outside tests/playwright_e2e.py: ${rel}`);
    }
  }

  assert.equal(violations.length, 0, `Forbidden files found in workspace:\n${violations.join("\n")}`);
});

test("zero Secret-Sauce tokens, formulas, equations, or Math.exp solvers exist in non-binary files", () => {
  const allFiles = walkAllFiles(REPO_ROOT);
  const checks = buildForbiddenTokenChecks();
  const mathExpRe = new RegExp(["M", "ath\\.e", "xp\\("].join(""));
  const hits = [];

  for (const full of allFiles) {
    const rel = path.relative(REPO_ROOT, full).replace(/\\/g, "/");
    if (SKIP_TEXT_SCAN_REL.has(rel)) continue;

    const buf = fs.readFileSync(full);
    if (!isLikelyText(full, buf)) continue;

    const text = buf.toString("utf8");
    for (const chk of checks) {
      const m = text.match(chk.re);
      if (m) {
        hits.push(`${rel}: matched [${chk.label}] -> ${JSON.stringify(m[0])}`);
      }
    }

    if (
      (rel.startsWith("port_bundle/") || rel.startsWith("google_sites_embeds/")) &&
      (rel.endsWith(".js") || rel.endsWith(".html"))
    ) {
      const m = text.match(mathExpRe);
      if (m) {
        hits.push(`${rel}: matched [forbidden exponential solver call] -> ${JSON.stringify(m[0])}`);
      }
    }
  }

  assert.equal(hits.length, 0, `Secret-sauce IP lock violations detected:\n${hits.join("\n")}`);
});
