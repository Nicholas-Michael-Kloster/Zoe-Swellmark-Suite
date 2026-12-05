import test from "node:test";
import assert from "node:assert/strict";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PROJECT_ROOT = path.resolve(__dirname, "..");

const PORT_BUNDLE_HTML = [
  "port_bundle/research-universe/index.html",
  "port_bundle/aza-studio-v3/index.html"
];

const EMBED_HTML = [
  "google_sites_embeds/19_research_universe.html",
  "google_sites_embeds/20_aza_studio_v3.html"
];

const ALL_HTML = [...PORT_BUNDLE_HTML, ...EMBED_HTML];

const CONSTITUTIONAL_INVARIANTS = [
  "advisory_only=True",
  "clinical_action_authorized=False",
  "cure_claim=False",
  "wet_lab_validation_required=True",
  "sentience_claimed=False",
  "zoe_clone_claimed=False",
  "l5_agi_qualified=False"
];

const CONSTITUTIONAL_JSON_EXPECTED = {
  advisory_only: true,
  clinical_action_authorized: false,
  cure_claim: false,
  wet_lab_validation_required: true,
  sentience_claimed: false,
  zoe_clone_claimed: false,
  l5_agi_qualified: false
};

const VALID_PORT_DROPIN_PREFIXES = [
  "../index.html",
  "../zoe/index.html",
  "../slides/index.html",
  "../autonomy-lab/index.html",
  "../ablation/index.html",
  "../buy/index.html",
  "../values/index.html",
  "../tomography-arena/index.html",
  "../poetic-resonance/index.html",
  "../gam1-biomechanics/index.html",
  "../edge-stack/index.html",
  "../am1-vessel/index.html",
  "../autonomy64/index.html",
  "../universal-kernel/index.html",
  "../gem1986/index.html",
  "../blueprint/index.html",
  "../zoe-identity/index.html",
  "../unified-architecture/index.html",
  "../research-universe/index.html",
  "../aza-studio-v3/index.html"
];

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
  const files = [
    ...walkFiles(path.join(PROJECT_ROOT, "port_bundle")),
    ...walkFiles(path.join(PROJECT_ROOT, "google_sites_embeds"))
  ];
  const patchPath = path.join(PROJECT_ROOT, "site_integration_patch.json");
  if (fs.existsSync(patchPath)) files.push(patchPath);
  return files.sort();
}

function buildPersonalNamePatterns() {
  const n1 = ["nich", "olas"].join("");
  const m1 = ["mich", "ael"].join("");
  const k1 = ["klo", "ster"].join("");
  const z1 = [["z", "oe"].join(""), "\\s+ruth\\s+", k1].join("");
  const zk = ["zell", "kernel"].join("");
  const nk2 = [n1, k1, "2"].join("");
  const np = [n1, "plus"].join("");
  const dom = ["nuclide", "research", "com"].join("\\.");
  const ghUser = [n1, m1, k1].join("-");
  const ghSub = [n1, m1, k1].join("-");

  return [
    { name: "full personal name", re: new RegExp(z1, "i") },
    { name: "given name", re: new RegExp(`\\b${n1}\\b`, "i") },
    { name: "family name", re: new RegExp(`\\b${k1}\\b`, "i") },
    { name: "nickname room reference", re: new RegExp(`\\b${["ni", "ck"].join("")}(?:'s|\\s+room)\\b`, "i") },
    { name: "handle 1", re: new RegExp(nk2, "i") },
    { name: "handle 2", re: new RegExp(zk, "i") },
    { name: "personal email", re: new RegExp(`${n1}@${dom}`, "i") },
    { name: "personal github", re: new RegExp(`github\\.com\\/${ghUser}`, "i") },
    { name: "personal github pages", re: new RegExp(`${ghSub}\\.github\\.io`, "i") },
    { name: "personal social handle", re: new RegExp(`x\\.com\\/${np}`, "i") },
    { name: "private docx reference", re: new RegExp(`${k1}-Cubed\\.docx`, "i") },
    { name: "private archive path", re: new RegExp(`\\/home\\/cowboy\\/${["poetry", "archive"].join("-")}`, "i") }
  ];
}

function buildVendorRegexes() {
  const ggl = ["Goo", "gle"].join("");
  const vendors = [
    ["Clau", "de"].join(""),
    ["Chat", "GPT"].join(""),
    ["G", "PT"].join(""),
    ["Open", "AI"].join(""),
    ["Anthro", "pic"].join(""),
    ["Gem", "ini"].join(""),
    ggl,
    ["Lla", "ma"].join(""),
    ["Qw", "en"].join(""),
    ["Deep", "Seek"].join(""),
    ["Mis", "tral"].join(""),
    ["Coh", "ere"].join(""),
    ["x", "AI"].join(""),
    ["Gr", "ok"].join(""),
    ["Ama", "zon"].join(""),
    ["Bed", "rock"].join(""),
    ["Er", "go"].join(""),
    ["No", "va"].join(""),
    ["Ti", "tan"].join("")
  ];
  return {
    vendorRe: new RegExp(`\\b(?:${vendors.join("|")})\\b`, "i"),
    metaVendorRe: new RegExp(`\\b${["Me", "ta"].join("")}\\b`),
    googleSubstrRe: new RegExp(`${ggl.toLowerCase()}(?:-sites)?`, "i")
  };
}

function buildLegacyPatterns() {
  const emDashEntity = ["&m", "dash;"].join("");
  const compWord = ["comp", "anions?"].join("");
  const mcpWord = ["m", "cp"].join("");
  const plugWord = ["plug", "ins?"].join("");
  const ihAssign = ["inner", "HTML\\s*="].join("");
  const ohProp = ["\\.outer", "HTML\\b"].join("");
  const coUrl = ["createObject", "URL\\s*\\("].join("");
  const dlProp = ["\\.down", "load\\s*="].join("");

  return [
    { name: "U+2014 em dash", re: new RegExp(`\\u2014|${emDashEntity}`, "i") },
    { name: "banned framing term 1", re: new RegExp(`\\b${compWord}\\b`, "i") },
    { name: "banned tooling term", re: new RegExp(`\\b${mcpWord}\\b|\\b${plugWord}\\b`, "i") },
    { name: "legacy pricing copy", re: /Ablation Perpetual|\$500\s+one-time/i },
    { name: "legacy orders email", re: /orders@/i },
    { name: "legacy payment processor", re: /\bStripe\b|Lemon Squeezy/i },
    { name: "legacy harbor framing", re: /offline-first\s+harbor|safe\s+harbor/i },
    { name: "legacy wing framing", re: /left\s+wing\s+primary\s+interface/i },
    { name: "banned token claim", re: /\b0\s+cloud\s+tokens?\b/i },
    { name: "legacy unit count", re: /55\/55\s+units|0\s+orphans/i },
    { name: "coordinator framing", re: /\b(?:Honeycomb|Central|Core|Lead|Constitutional)\s+coordinator\b|\bcoordinated\s+(?:by|under)\s+Zoe\b/i },
    { name: "legacy $0 / Classroom / Core tier", re: /\$0(?:\b|[^0-9.])|\btier-zoe-core\b|\bZoe Core\b|\bClassroom Academic\b|\bbuyAddonClassroom\b/i },
    { name: "IP-locked download pattern", re: /data:application\/octet-stream|\bExport\s+\.P(?:BIN)?\b|slides\/decks\/[^"'\s]+\.pptx\b/i },
    { name: "unbacked /api/ call", re: /\/api\/[a-z0-9_-]+/i },
    { name: "internal SDK/form leak", re: /edge_core\/c\/autocon\.c|gem_autonomy\.c|am1_enclosure\.scad|REV_A_BOM\.csv|forms\/form_ul0[12]|README_PORTABLE|report_sample\.(?:html|md)/i },
    { name: "out-of-scope C++20 reference", re: /C\+\+20\b/i },
    { name: "L5 Phase 7/8 or L5-qualified claim", re: /\bL5\s+Phase\s+[78]\b|\bL5[- ]qualified\b|\bqualified\s+(?:for|at)\s+L5\b/i },
    { name: "inaccurate tomography framing", re: /\bjudge-versus-referee\b|\bbehavioral\s+heatmaps\b/i },
    { name: "clinical vital sign copy", re: /Weekly\s+Vital\s+Sign/i },
    { name: "unsafe innerHTML assignment", re: new RegExp(ihAssign) },
    { name: "unsafe outerHTML access", re: new RegExp(ohProp) },
    { name: "sandbox-blocked createObjectURL", re: new RegExp(coUrl) },
    { name: "sandbox-blocked .download assignment", re: new RegExp(dlProp) }
  ];
}

function buildPrivateDrivePatterns() {
  const ggl = ["goo", "gle"].join("");
  return [
    { name: "Drive URL", re: new RegExp(`drive\\.${ggl}\\.com`, "i") },
    { name: "Docs URL", re: new RegExp(`docs\\.${ggl}\\.com`, "i") },
    { name: "Sites URL", re: new RegExp(`sites\\.${ggl}\\.com`, "i") },
    { name: "Drive /file/d/ URL", re: /\/file\/d\//i },
    { name: "Docs /document/d/ URL", re: /\/document\/d\//i },
    { name: "Drive /drive/folders/ URL", re: /\/drive\/folders\//i },
    { name: "Private /edit URL", re: /https?:\/\/[^\s"'<>]*\/edit\b/i }
  ];
}

function stripPatchHeaderGoogleAllowance(rawJsonText) {
  const parsed = JSON.parse(rawJsonText);
  const clone = structuredClone(parsed);
  if (Array.isArray(clone.firebase_headers)) {
    for (const rule of clone.firebase_headers) {
      if (Array.isArray(rule.headers)) {
        for (const h of rule.headers) {
          if (h && typeof h.value === "string") {
            h.value = h.value.replace(/frame-ancestors[^;]*;/gi, "frame-ancestors 'self';");
          }
        }
      }
    }
  }
  return JSON.stringify(clone);
}

function stripClosedDetailsAndScriptsStyles(rawHtml) {
  return rawHtml
    .replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, " ")
    .replace(/<style\b[^>]*>[\s\S]*?<\/style>/gi, " ")
    .replace(/<details(?![^>]*\bopen\b)[^>]*>[\s\S]*?<\/details>/gi, " ");
}

function parseAttributes(tagText) {
  const attrs = {};
  const attrRe = /([a-zA-Z0-9_:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+))/g;
  let m;
  while ((m = attrRe.exec(tagText)) !== null) {
    attrs[m[1].toLowerCase()] = m[2] ?? m[3] ?? m[4] ?? "";
  }
  return attrs;
}

test("deliverables contain zero personal names, Drive/Docs/Sites links, U+2014 em dashes, vendor names, legacy patterns, or raw CAD/source links", () => {
  const files = collectDeliverableFiles();
  assert.ok(files.length >= 9, `Expected >= 9 deliverable files, found ${files.length}`);

  const personalPats = buildPersonalNamePatterns();
  const { vendorRe, metaVendorRe, googleSubstrRe } = buildVendorRegexes();
  const legacyPats = buildLegacyPatterns();
  const drivePats = buildPrivateDrivePatterns();
  const rawExtRe = /(?:[A-Za-z0-9_-]+|(?<![A-Za-z0-9_]))\.(?:scad|stl|step|stp|dxf|d64|prg|p8|c|cpp|cc|cxx|rs|h|hpp|pptx|ppt|apk|iso|csv)\b/i;

  const hits = [];

  for (const full of files) {
    const rel = path.relative(PROJECT_ROOT, full).replace(/\\/g, "/");
    const raw = fs.readFileSync(full, "utf8");
    const textForVendorAndDrive =
      rel === "site_integration_patch.json" ? stripPatchHeaderGoogleAllowance(raw) : raw;

    for (const pat of personalPats) {
      const m = raw.match(pat.re);
      if (m) hits.push(`${rel}: personal [${pat.name}] -> ${JSON.stringify(m[0])}`);
    }

    for (const pat of drivePats) {
      const m = textForVendorAndDrive.match(pat.re);
      if (m) hits.push(`${rel}: private link [${pat.name}] -> ${JSON.stringify(m[0])}`);
    }

    const vm = textForVendorAndDrive.match(vendorRe);
    if (vm) hits.push(`${rel}: vendor/model term -> ${JSON.stringify(vm[0])}`);

    const mm = textForVendorAndDrive.match(metaVendorRe);
    if (mm) hits.push(`${rel}: vendor company -> ${JSON.stringify(mm[0])}`);

    if (rel.startsWith("google_sites_embeds/")) {
      const gm = raw.match(googleSubstrRe);
      if (gm) hits.push(`${rel}: forbidden embed substring -> ${JSON.stringify(gm[0])}`);
    }

    for (const pat of legacyPats) {
      const m = raw.match(pat.re);
      if (m) hits.push(`${rel}: legacy/unsafe [${pat.name}] -> ${JSON.stringify(m[0])}`);
    }

    const extMatch = raw.match(rawExtRe);
    if (extMatch) {
      hits.push(`${rel}: raw CAD/STL/source extension reference -> ${JSON.stringify(extMatch[0])}`);
    }

    if (/\bdownload\s*=/i.test(raw)) {
      hits.push(`${rel}: forbidden download= attribute`);
    }
  }

  assert.equal(hits.length, 0, `Hygiene / IP-lock violations:\n${hits.join("\n")}`);
});

test("deliverables contain zero positive cure or clinical-action claims", () => {
  const files = collectDeliverableFiles();
  const safeExemptRe =
    /cure_claim\s*=\s*False|"cure_claim"\s*:\s*false|\b(?:no|not\s+a|zero|never\s+a)\s+cure\b|clinical_action_authorized\s*=\s*False|"clinical_action_authorized"\s*:\s*false|\b(?:non-clinical|no\s+clinical|not\s+clinical|non-diagnostic|no\s+diagnostic)\b/gi;

  const positiveClinicalPatterns = [
    { name: "cure claim", re: /\b(?:100%\s+)?cur(?:e|es|ed|ing)\b/i },
    { name: "clinical certification claim", re: /\bclinically\s+(?:certified|approved|proven|validated|indicated)\b/i },
    { name: "diagnostic/prescription claim", re: /\b(?:diagnos(?:e|es|ing)|prescrib(?:e|es|ing))\b/i },
    { name: "clinical rehab/clinician framing", re: /\b(?:pediatric\s+rehab|rehab\s+robot|whole-body\s+rehab|clinician)\b/i }
  ];

  const hits = [];
  for (const full of files) {
    const rel = path.relative(PROJECT_ROOT, full).replace(/\\/g, "/");
    const raw = fs.readFileSync(full, "utf8");
    const scrubbed = raw.replace(safeExemptRe, " ");
    for (const pat of positiveClinicalPatterns) {
      const m = scrubbed.match(pat.re);
      if (m) hits.push(`${rel}: positive clinical/cure pattern [${pat.name}] -> ${JSON.stringify(m[0])}`);
    }
  }

  assert.equal(hits.length, 0, `Clinical/cure claim violations:\n${hits.join("\n")}`);
});

test("port_bundle/ and google_sites_embeds/ have zero external CDN or unauthorized HTTP(S) URLs", () => {
  const files = [
    ...walkFiles(path.join(PROJECT_ROOT, "port_bundle")),
    ...walkFiles(path.join(PROJECT_ROOT, "google_sites_embeds"))
  ];
  const urlRe = /https?:\/\/[^\s"'<>`\\)]+/gi;
  const svgNs = ["http:", "www.w3.org/2000/svg"].join("//");
  const allowedAnchorPrefix = /^https:\/\/(?:www\.)?nuclide-research\.com(?:\/|\?|#|$)/i;

  const violations = [];
  for (const full of files) {
    const rel = path.relative(PROJECT_ROOT, full).replace(/\\/g, "/");
    const raw = fs.readFileSync(full, "utf8");

    if (/<(?:script|img|video|source|iframe)\b[^>]*\bsrc=["']https?:\/\//i.test(raw)) {
      violations.push(`${rel}: external HTTP(S) src tag forbidden`);
    }
    if (/<link\b[^>]*\brel=["']stylesheet["'][^>]*\bhref=["']https?:\/\//i.test(raw)) {
      violations.push(`${rel}: external HTTP(S) stylesheet forbidden`);
    }
    if (/@import\s+(?:url\()?["']?https?:\/\//i.test(raw) || /url\(\s*["']?https?:\/\//i.test(raw)) {
      violations.push(`${rel}: external HTTP(S) CSS fetch forbidden`);
    }
    if (/\bfetch\s*\(/i.test(raw)) {
      violations.push(`${rel}: network fetch() call forbidden`);
    }

    const matches = raw.match(urlRe) || [];
    for (const u of matches) {
      if (u === svgNs) continue;
      if (allowedAnchorPrefix.test(u)) continue;
      violations.push(`${rel}: unauthorized HTTP(S) URL -> ${u}`);
    }
  }

  assert.equal(violations.length, 0, `External CDN/HTTP URL violations:\n${violations.join("\n")}`);
});

test("port_bundle/ routes enforce strict CSP 'self', valid drop-in ../ links, zero inline styles/scripts/handlers, and semantic landmarks", () => {
  for (const rel of PORT_BUNDLE_HTML) {
    const full = path.join(PROJECT_ROOT, rel);
    const html = fs.readFileSync(full, "utf8");

    const cspTagMatch = html.match(/<meta\b[^>]*http-equiv=["']Content-Security-Policy["'][^>]*>/i);
    assert.ok(cspTagMatch, `${rel}: missing Content-Security-Policy <meta>`);
    const csp = parseAttributes(cspTagMatch[0]).content || "";
    assert.ok(csp.includes("default-src 'self'"), `${rel}: CSP missing default-src 'self'`);
    assert.ok(csp.includes("script-src 'self'"), `${rel}: CSP missing script-src 'self'`);
    assert.ok(csp.includes("style-src 'self'"), `${rel}: CSP missing style-src 'self'`);
    assert.ok(csp.includes("object-src 'none'"), `${rel}: CSP missing object-src 'none'`);

    assert.ok(
      /<link\b[^>]*rel=["'][^"']*\bicon\b[^"']*["'][^>]*href=["']data:/i.test(html) ||
        /<link\b[^>]*href=["']data:[^"']*["'][^>]*rel=["'][^"']*\bicon\b/i.test(html),
      `${rel}: missing inline data: favicon <link rel="icon">`
    );

    assert.equal(/<style\b/i.test(html), false, `${rel}: <style> block forbidden under strict CSP`);
    assert.equal(/\sstyle\s*=/i.test(html), false, `${rel}: inline style= attribute forbidden under strict CSP`);
    assert.equal(/\son[a-z]+\s*=/i.test(html), false, `${rel}: inline on*= event handler forbidden under strict CSP`);

    const scriptTags = html.match(/<script\b[^>]*>/gi) || [];
    assert.ok(scriptTags.length >= 1, `${rel}: expected external <script src="...">`);
    for (const st of scriptTags) {
      const attrs = parseAttributes(st);
      assert.ok(attrs.src && attrs.src.startsWith("./"), `${rel}: <script> must load local ./ asset, found: ${st}`);
      const resolved = path.resolve(path.dirname(full), attrs.src.split("?")[0]);
      assert.ok(fs.existsSync(resolved), `${rel}: missing local script ${attrs.src}`);
    }

    const linkTags = html.match(/<link\b[^>]*>/gi) || [];
    for (const lt of linkTags) {
      const attrs = parseAttributes(lt);
      if ((attrs.rel || "").toLowerCase().includes("stylesheet")) {
        assert.ok(attrs.href && attrs.href.startsWith("./"), `${rel}: stylesheet must load local ./ asset, found: ${lt}`);
        const resolved = path.resolve(path.dirname(full), attrs.href.split("?")[0]);
        assert.ok(fs.existsSync(resolved), `${rel}: missing local stylesheet ${attrs.href}`);
      }
      assert.equal((attrs.href || "").startsWith("../"), false, `${rel}: <link> must not load ../ asset: ${lt}`);
    }

    const imgTags = html.match(/<img\b[^>]*>/gi) || [];
    for (const im of imgTags) {
      const attrs = parseAttributes(im);
      assert.equal((attrs.src || "").startsWith("../"), false, `${rel}: <img> must not reference ../ asset: ${im}`);
    }

    const anchorTags = html.match(/<a\b[^>]*>/gi) || [];
    for (const at of anchorTags) {
      const attrs = parseAttributes(at);
      const href = (attrs.href || "").trim();
      if (href.startsWith("../")) {
        const baseTarget = href.split("#")[0];
        const validDropin = VALID_PORT_DROPIN_PREFIXES.some(
          (prefix) => baseTarget === prefix || baseTarget.startsWith(`${prefix}?`)
        );
        assert.ok(validDropin, `${rel}: unexpected ../ drop-in <a href="${href}">`);
      }
    }

    assert.ok(html.includes('id="themeToggle"') || html.includes("id='themeToggle'"), `${rel}: missing #themeToggle`);
    assert.equal((html.match(/<h1\b/gi) || []).length, 1, `${rel}: must contain strictly 1 <h1>`);
    assert.ok((html.match(/<h2\b/gi) || []).length >= 1, `${rel}: must contain >= 1 <h2>`);

    let prevLevel = 0;
    for (const hm of html.matchAll(/<h([1-6])\b/gi)) {
      const lvl = Number(hm[1]);
      if (prevLevel > 0) {
        assert.ok(lvl <= prevLevel + 1, `${rel}: heading level skip h${prevLevel} -> h${lvl}`);
      }
      prevLevel = lvl;
    }
  }
});

test("google_sites_embeds/ enforce self-contained CSP, zero relative ./ or ../ paths, and canonical top-level links", () => {
  for (const rel of EMBED_HTML) {
    const html = fs.readFileSync(path.join(PROJECT_ROOT, rel), "utf8");

    const cspTagMatch = html.match(/<meta\b[^>]*http-equiv=["']Content-Security-Policy["'][^>]*>/i);
    assert.ok(cspTagMatch, `${rel}: missing Content-Security-Policy <meta>`);
    const csp = parseAttributes(cspTagMatch[0]).content || "";
    assert.ok(csp.includes("default-src 'none'"), `${rel}: embed CSP missing default-src 'none'`);
    assert.ok(csp.includes("script-src 'unsafe-inline'"), `${rel}: embed CSP missing script-src 'unsafe-inline'`);
    assert.ok(csp.includes("style-src 'unsafe-inline'"), `${rel}: embed CSP missing style-src 'unsafe-inline'`);
    assert.ok(csp.includes("connect-src 'none'"), `${rel}: embed CSP missing connect-src 'none'`);

    assert.ok(
      /<link\b[^>]*rel=["'][^"']*\bicon\b[^"']*["'][^>]*href=["']data:/i.test(html) ||
        /<link\b[^>]*href=["']data:[^"']*["'][^>]*rel=["'][^"']*\bicon\b/i.test(html),
      `${rel}: missing inline data: favicon <link rel="icon">`
    );

    assert.equal(/<script\b[^>]*\bsrc=/i.test(html), false, `${rel}: external/relative <script src=> forbidden in single-file embed`);
    assert.equal(/<link\b[^>]*\brel=["']stylesheet["']/i.test(html), false, `${rel}: external/relative stylesheet <link> forbidden in single-file embed`);
    assert.equal(/\b(?:src|href)\s*=\s*["']\s*\.\.?\//i.test(html), false, `${rel}: relative ./ or ../ src/href attribute forbidden in embed`);

    const anchors = html.match(/<a\b[^>]*>/gi) || [];
    for (const tag of anchors) {
      const attrs = parseAttributes(tag);
      const href = (attrs.href || "").trim();
      if (!href || href.startsWith("#") || href.startsWith("mailto:")) continue;
      assert.ok(
        href.startsWith("https://www.nuclide-research.com/"),
        `${rel}: cross-page embed link must use canonical https://www.nuclide-research.com/... (found ${href})`
      );
      assert.equal(
        href.split("?")[0].split("#")[0].includes("index.html"),
        false,
        `${rel}: embed link must strip index.html (${href})`
      );
      assert.equal(attrs.target, "_top", `${rel}: embed cross-page link must use target="_top" (${href})`);
      const relSet = new Set((attrs.rel || "").split(/\s+/).filter(Boolean));
      assert.ok(relSet.has("noopener") && relSet.has("noreferrer"), `${rel}: embed link missing rel="noopener noreferrer" (${href})`);
    }

    assert.ok(html.includes('id="themeToggle"') || html.includes("id='themeToggle'"), `${rel}: missing #themeToggle`);
    assert.equal((html.match(/<h1\b/gi) || []).length, 1, `${rel}: must contain strictly 1 <h1>`);
    assert.ok((html.match(/<h2\b/gi) || []).length >= 1, `${rel}: must contain >= 1 <h2>`);

    let prevLevel = 0;
    for (const hm of html.matchAll(/<h([1-6])\b/gi)) {
      const lvl = Number(hm[1]);
      if (prevLevel > 0) {
        assert.ok(lvl <= prevLevel + 1, `${rel}: heading level skip h${prevLevel} -> h${lvl}`);
      }
      prevLevel = lvl;
    }
  }
});

test("all 4 HTML deliverables and site_integration_patch.json enforce all 7 constitutional invariants", () => {
  for (const rel of ALL_HTML) {
    const html = fs.readFileSync(path.join(PROJECT_ROOT, rel), "utf8");
    const metaMatch = html.match(/<meta\b[^>]*name=["']zoe-constitutional["'][^>]*content=["']([^"']+)["']/i);
    assert.ok(metaMatch, `${rel}: missing <meta name="zoe-constitutional">`);
    const visible = stripClosedDetailsAndScriptsStyles(html);
    for (const inv of CONSTITUTIONAL_INVARIANTS) {
      assert.ok(metaMatch[1].includes(inv), `${rel}: <meta name="zoe-constitutional"> missing ${inv}`);
      assert.ok(visible.includes(inv), `${rel}: must visibly render ${inv} outside closed <details>`);
    }
  }

  const patch = JSON.parse(fs.readFileSync(path.join(PROJECT_ROOT, "site_integration_patch.json"), "utf8"));
  assert.deepEqual(patch.constitutional, CONSTITUTIONAL_JSON_EXPECTED, "site_integration_patch.json constitutional invariants mismatch");
});

test("site_integration_patch.json schema, search_index_entries, firebase_headers, and embed byte/sha256 parity pass", () => {
  const patchRaw = fs.readFileSync(path.join(PROJECT_ROOT, "site_integration_patch.json"), "utf8");
  const patch = JSON.parse(patchRaw);

  assert.equal(patch.contract, "nuclide-track23-site-integration-patch/v1");
  assert.ok(patch.sisters_data_patch && patch.sisters_data_patch.research_universe, "missing sisters_data_patch.research_universe");
  assert.ok(patch.sisters_data_patch && patch.sisters_data_patch.aza_studio_v3, "missing sisters_data_patch.aza_studio_v3");
  assert.equal(patch.sisters_data_patch.research_universe.route, "research-universe/index.html");
  assert.equal(patch.sisters_data_patch.aza_studio_v3.route, "aza-studio-v3/index.html");

  assert.ok(Array.isArray(patch.search_index_entries) && patch.search_index_entries.length >= 2, "search_index_entries must have >= 2 entries");
  const hrefs = new Set(patch.search_index_entries.map((e) => e.href));
  assert.ok(hrefs.has("research-universe/index.html"), "search_index_entries missing research-universe/index.html");
  assert.ok(hrefs.has("aza-studio-v3/index.html"), "search_index_entries missing aza-studio-v3/index.html");
  for (const entry of patch.search_index_entries) {
    for (const val of Object.values(entry)) {
      if (typeof val === "string") {
        assert.equal(/\.\.\.\s*$/.test(val.trim()), false, `search_index_entries field must not end with '...': ${val}`);
        assert.equal(val.includes("\u2014"), false, `search_index_entries must not contain U+2014: ${val}`);
      }
    }
  }

  assert.ok(Array.isArray(patch.sitemap_urls) && patch.sitemap_urls.length >= 2, "sitemap_urls missing");
  const locs = new Set(patch.sitemap_urls.map((u) => u.loc));
  assert.ok(locs.has("https://nuclide-research.com/research-universe/"), "sitemap_urls missing /research-universe/");
  assert.ok(locs.has("https://nuclide-research.com/aza-studio-v3/"), "sitemap_urls missing /aza-studio-v3/");

  assert.ok(Array.isArray(patch.firebase_headers) && patch.firebase_headers.length >= 2, "firebase_headers missing");
  const fbMap = new Map(patch.firebase_headers.map((h) => [h.source, h.headers || []]));
  for (const src of ["/research-universe/**", "/aza-studio-v3/**"]) {
    const hdrs = fbMap.get(src) || [];
    const cspHdr = hdrs.find((x) => x.key === "Content-Security-Policy");
    assert.ok(cspHdr && cspHdr.value.includes("default-src 'self'"), `firebase_headers ${src} missing default-src 'self'`);
    assert.ok(cspHdr.value.includes("frame-ancestors 'self'"), `firebase_headers ${src} missing frame-ancestors`);
  }

  const manifestEntries = patch.google_sites_manifest_entries;
  assert.ok(Array.isArray(manifestEntries) && manifestEntries.length === 2, "google_sites_manifest_entries must have 2 entries (19 & 20)");

  const expectedEmbedMap = new Map([
    [19, "google_sites_embeds/19_research_universe.html"],
    [20, "google_sites_embeds/20_aza_studio_v3.html"]
  ]);

  for (const entry of manifestEntries) {
    const embedRel = expectedEmbedMap.get(entry.index);
    assert.ok(embedRel, `Unexpected google_sites_manifest_entries index: ${entry.index}`);
    const rawBytes = fs.readFileSync(path.join(PROJECT_ROOT, embedRel));
    const expectedSha = crypto.createHash("sha256").update(rawBytes).digest("hex");
    assert.equal(entry.bytes, rawBytes.length, `${embedRel}: site_integration_patch.json bytes mismatch (${entry.bytes} vs ${rawBytes.length})`);
    assert.equal(entry.sha256, expectedSha, `${embedRel}: site_integration_patch.json sha256 mismatch`);
    assert.equal(entry.secret_sauce_clean, true, `${embedRel}: secret_sauce_clean must be true`);
    assert.equal(entry.iframe_verified, true, `${embedRel}: iframe_verified must be true`);
  }
});

test("AUDIT_REPORT.md exists and documents both source HTML files, stripped items, and non-clinical corrections", () => {
  const auditPath = path.join(PROJECT_ROOT, "AUDIT_REPORT.md");
  assert.ok(fs.existsSync(auditPath), "AUDIT_REPORT.md missing");
  const md = fs.readFileSync(auditPath, "utf8");
  assert.ok(md.length > 1500, "AUDIT_REPORT.md appears incomplete");

  assert.ok(
    md.includes("zoe_research_universe_complete_papers_archive_creative_intelligence_nuclide_research_google_sites_edition.html"),
    "AUDIT_REPORT.md missing Source 1 filename"
  );
  assert.ok(
    md.includes("zoe_aza_unified_studio_v3_0_creative_embodied_intelligence_workbench.html"),
    "AUDIT_REPORT.md missing Source 2 filename"
  );
  assert.ok(/line/i.test(md), "AUDIT_REPORT.md must include line-indexed findings");
  assert.ok(/drive\.|docs\.|sites\./i.test(md), "AUDIT_REPORT.md must document private Drive/Docs/Sites links");
  assert.ok(/U\+2014|em dash/i.test(md), "AUDIT_REPORT.md must document U+2014 em dashes");
  assert.ok(/<h1>|heading/i.test(md), "AUDIT_REPORT.md must document semantic heading audit");
  assert.ok(/non-clinical|cure_claim=False/i.test(md), "AUDIT_REPORT.md must document non-clinical/no-cure corrections");
});
