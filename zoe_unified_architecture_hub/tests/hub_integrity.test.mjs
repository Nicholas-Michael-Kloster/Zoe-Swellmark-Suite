import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const HUB_ROOT = path.resolve(__dirname, "..");

const SKIP_DIRS = new Set([".git", "node_modules", "__pycache__"]);
const SKIP_SELF_REL = new Set(["tests/hub_integrity.test.mjs"]);

const FORBIDDEN_FILE_EXTS = new Set([
  ".pptx", ".ppt", ".scad", ".stl", ".step", ".stp",
  ".d64", ".prg", ".p8", ".p", ".pbin",
  ".c", ".cpp", ".cc", ".cxx", ".rs", ".h", ".hpp",
  ".apk", ".iso", ".csv", ".keystore", ".jks"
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

function buildSecretSauceChecks() {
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
    { label: "accessible volume symbol", re: new RegExp(`(?:\\bA_(?:${tauWord}|${tauUni})|A_\\\\${tauWord})`) },
    { label: "weighted functional symbol", re: new RegExp(`(?:\\bK_(?:${phiWord}|${phiUni1}|${phiUni2})|K_\\\\${phiWord})`) },
    { label: "indicator function notation", re: new RegExp(["1\\[", "p\\(", "x\\)"].join("")) },
    { label: "kernel derivative notation", re: new RegExp(`(?:\\b${phiWord}|\\\\${phiWord}|${phiUni1}|${phiUni2})'\\s*\\(`) },
    { label: "capped-Tsallis solver identifier", re: new RegExp(`\\b${["solve", "capped", "tsallis"].join("_")}\\b`) },
    { label: "bandpass KKT solver identifier", re: new RegExp(`\\b${["solve", "Bandpass", "KKT"].join("")}\\b`) },
    { label: "semantic entropy delta token", re: new RegExp(`(?:\\bDelta|${deltaUni})H_${["s", "e", "m"].join("")}\\b`) },
    { label: "voice coupling gain token", re: new RegExp(`(?:\\bPhi|${capPhiUni})_${["v", "o", "i", "c", "e"].join("")}\\b`) },
    { label: "Goldilocks surprisal constant", re: new RegExp(["S\\*\\s*=\\s*6", "\\.8"].join("")) },
    { label: "tolerance sigma parameter", re: new RegExp(`\\b${sigWord}_(?:v|M|e|${phiWord})\\b`) },
    { label: "scoring weight parameter", re: new RegExp(`\\bw_(?:${["perf", "sym", "effort", "task", "comfort", ["load", "safety"].join("_")].join("|")})`) },
    { label: "coupling min-power formula", re: new RegExp(["\\(\\s*min\\s+", "p_j\\s*\\)\\^", "0\\.45"].join("")) },
    { label: "exponential decay formula", re: new RegExp(`exp\\(\\s*-\\s*\\\\?${lamWord}`) },
    { label: "KKT clip vector formula", re: new RegExp(["c", "lip\\(\\s*\\["].join("")) },
    { label: "Tsallis KKT bracket factor", re: new RegExp(`\\[\\(\\s*${alpWord}\\s*-\\s*1\\s*\\)`) },
    { label: "bandpass floor threshold token", re: new RegExp(`\\b${tauWord}_min\\b`) },
    { label: "bandpass ceiling threshold token", re: new RegExp(`\\b${tauWord}_max\\b`) },
    { label: "capped-Tsallis solver label", re: new RegExp(["c", "apped[-_]?ts", "allis"].join(""), "i") },
    { label: "bandpass functional symbol", re: new RegExp(`\\b${["K", "band"].join("_")}\\b`) },
    { label: "prosodic resonance volume symbol", re: new RegExp(`\\bR_${tauWord}\\b`) },
    { label: "prosodic meter entropy symbol", re: new RegExp(`\\bH_${["m", "e", "t", "e", "r"].join("")}\\b`) },
    { label: "compute kernel symbol", re: new RegExp(["compute_", "zoe_", "kernel|compute", "ZoeKernel"].join("")) },
    { label: "event score notation", re: new RegExp(["p_task\\(x\\)|p\\*\\(x\\)|\\bp\\(x\\)"].join("")) },
    { label: "quantized threshold constants", re: new RegExp(["TG\\s*=\\s*179|TV\\s*=\\s*217"].join("")) },
    { label: "standalone tau token", re: new RegExp(`\\b${tauWord}\\b`, "i") },
    { label: "legacy kernel brand name", re: new RegExp(["Zoe ", "Core"].join("")) }
  ];
}

test("audit report JSON and Markdown document exact redacted counts", () => {
  const mdPath = path.join(HUB_ROOT, "AUDIT_REPORT.md");
  const jsonPath = path.join(HUB_ROOT, "AUDIT_REPORT.json");
  assert.equal(fs.existsSync(mdPath), true, "AUDIT_REPORT.md must exist");
  assert.equal(fs.existsSync(jsonPath), true, "AUDIT_REPORT.json must exist");

  const report = JSON.parse(fs.readFileSync(jsonPath, "utf8"));
  assert.equal(report.source_artifact.modified, false);
  assert.equal(report.summary_counts.external_cdns, 3);
  assert.equal(report.summary_counts.inline_style_violations, 3);
  assert.equal(report.summary_counts.secret_sauce_leaks_total, 93);
  assert.equal(report.summary_counts.secret_sauce_symbolic_leaks, 55);
  assert.equal(report.summary_counts.secret_sauce_solver_code_leaks, 38);
  assert.equal(report.summary_counts.personal_names_and_legacy_urls, 6);
  assert.equal(report.summary_counts.private_google_links_total, 26);
  assert.equal(report.summary_counts.private_google_unique_ids, 16);
  assert.equal(report.summary_counts.private_sites_unique_ids, 7);
  assert.equal(report.summary_counts.private_docs_unique_ids, 2);
  assert.equal(report.summary_counts.private_drive_unique_ids, 7);
  assert.equal(report.summary_counts.u2014_em_dashes, 42);
  assert.equal(report.summary_counts.raw_download_and_extension_mentions, 31);
  assert.equal(report.summary_counts.ia_routes_audited, 21);

  const mdText = fs.readFileSync(mdPath, "utf8");
  assert.ok(mdText.includes("1ZAG...LY7q"), "AUDIT_REPORT.md must contain masked Sites ID");
  assert.ok(mdText.includes("N*** M*** K***"), "AUDIT_REPORT.md must contain masked name");
});

test("zero forbidden file extensions, Secret-Sauce leaks, U+2014, personal names, $0 tiers, or private Drive /edit IDs exist in hub", () => {
  const files = walkAllFiles(HUB_ROOT);
  const ssChecks = buildSecretSauceChecks();
  const personalNameRe = new RegExp(["Nicho", "las|Klos", "ter|Zoe ", "Ruth|nicholas", "@|nicholas", "kloster2|zell", "kernel"].join(""), "i");
  const privateLinkRe = new RegExp([
    "sites\\.google\\.com/d/[^/]+/edit",
    "docs\\.google\\.com/document/d/[^/]+/edit",
    "drive\\.google\\.com/(?:file/d/|drive/folders/)[A-Za-z0-9_-]{12,}"
  ].join("|"), "i");
  const dollarZeroRe = new RegExp(["\\$0", "(?:\\b|\\s|\\/)"].join(""));
  const emDashRe = new RegExp(["\\u2014|&md", "ash;"].join(""));
  const rawExtMentionRe = /\.(?:dxf|scad|stl|d64|prg|p8|pbin|apk|keystore)\b/i;

  const hits = [];
  for (const full of files) {
    const rel = path.relative(HUB_ROOT, full).replace(/\\/g, "/");
    if (SKIP_SELF_REL.has(rel)) continue;

    const ext = path.extname(full).toLowerCase();
    if (FORBIDDEN_FILE_EXTS.has(ext)) {
      hits.push(`${rel}: forbidden file extension ${ext}`);
      continue;
    }
    if (rel.endsWith(".png") || rel.endsWith(".jpg") || rel.endsWith(".webp")) continue;

    const text = fs.readFileSync(full, "utf8");
    for (const chk of ssChecks) {
      const m = text.match(chk.re);
      if (m) hits.push(`${rel}: Secret-Sauce [${chk.label}] -> ${JSON.stringify(m[0])}`);
    }
    if (personalNameRe.test(text)) hits.push(`${rel}: personal name or legacy handle detected`);
    if (privateLinkRe.test(text)) hits.push(`${rel}: unmasked private Google Sites/Docs/Drive link detected`);
    if (dollarZeroRe.test(text)) hits.push(`${rel}: $0 free tier token detected`);
    if (emDashRe.test(text)) hits.push(`${rel}: U+2014 or &mdash; detected`);
    if (rawExtMentionRe.test(text)) hits.push(`${rel}: raw CAD/cartridge/binary extension mention detected`);
  }

  assert.equal(hits.length, 0, `Integrity violations found:\n${hits.join("\n")}`);
});

test("index.html and app.js enforce strict CSP, zero CDNs, zero inline styles/scripts, and zero unsafe DOM calls", () => {
  const html = fs.readFileSync(path.join(HUB_ROOT, "index.html"), "utf8");
  const js = fs.readFileSync(path.join(HUB_ROOT, "app.js"), "utf8");
  const css = fs.readFileSync(path.join(HUB_ROOT, "styles.css"), "utf8");

  const expectedCsp = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self';";
  assert.ok(html.includes(expectedCsp), "index.html must include strict CSP meta");

  assert.equal(/<style\b/i.test(html), false, "index.html must not contain <style>");
  assert.equal(/\sstyle\s*=/i.test(html), false, "index.html must not contain style=");
  assert.equal(/\son[a-z]+\s*=/i.test(html), false, "index.html must not contain inline on*= handlers");
  assert.equal(/<(?:script|link|img)[^>]*(?:https?:\/\/|cdn\.|unpkg\.com)/i.test(html), false, "index.html must have zero external CDN asset tags");
  assert.equal(/<details\b/i.test(html), false, "constitutional invariants must not be hidden inside <details>");

  const requiredInvariants = [
    "advisory_only=True",
    "clinical_action_authorized=False",
    "cure_claim=False",
    "wet_lab_validation_required=True",
    "sentience_claimed=False",
    "zoe_clone_claimed=False",
    "l5_agi_qualified=False",
    "measurement != evidence != belief update != action"
  ];
  for (const inv of requiredInvariants) {
    assert.ok(html.includes(inv), `index.html missing required invariant: ${inv}`);
  }

  assert.equal(/innerHTML\s*=/.test(js), false, "app.js must not use innerHTML");
  assert.equal(/\beval\s*\(/.test(js), false, "app.js must not use eval");
  assert.equal(new RegExp(["M", "ath\\.e", "xp\\("].join("")).test(js), false, "app.js must not use Math.exp");
  assert.equal(/downloadBlob|createObjectURL/.test(js), false, "app.js must not export blobs");
  assert.equal(/\.style\./.test(js), false, "app.js must not assign inline .style properties");
  assert.equal(/@import\s+url\(https?:\/\//i.test(css), false, "styles.css must not import external fonts/CDNs");
});

test("data.json and app.js FALLBACK_DATA maintain exact 1:1 parity", () => {
  const dataJson = JSON.parse(fs.readFileSync(path.join(HUB_ROOT, "data.json"), "utf8"));
  const jsText = fs.readFileSync(path.join(HUB_ROOT, "app.js"), "utf8");

  const match = jsText.match(/const FALLBACK_DATA = (\{[\s\S]*?\n  \});/);
  assert.ok(match, "FALLBACK_DATA object literal must exist in app.js");
  const fallbackObj = JSON.parse(JSON.stringify(vm.runInNewContext(`(${match[1]})`)));

  assert.deepStrictEqual(fallbackObj, dataJson);
  assert.equal(dataJson.routes.length, 21);
  assert.equal(dataJson.frontDoors.length, 3);
  assert.equal(dataJson.zoeStudio.embodiments.length, 5);
  assert.equal(dataJson.zoeStudio.domains.length, 5);
  assert.equal(dataJson.hardwareIndex.length, 6);
  assert.equal(dataJson.nuclideUpgrades.length, 5);
  assert.equal(dataJson.dualHostArchitecture.length, 4);
  assert.equal(dataJson.checklist.length, 6);
});
