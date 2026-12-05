import test from "node:test";
import assert from "node:assert/strict";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..");

const SKIP_DIRS = new Set([".git", "node_modules", "__pycache__"]);
const SKIP_WORKSPACE_TEXT_REL = new Set([
  "SHA256SUMS.track25",
  "tests/secret-sauce-ip-lock.test.mjs",
  "tests/hygiene-csp-constitution.test.mjs"
]);

const BINARY_EXTS = new Set([
  ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".avif", ".ico",
  ".woff", ".woff2", ".ttf", ".otf", ".eot",
  ".mp3", ".wav", ".ogg", ".mp4", ".webm", ".mov", ".m4v",
  ".pdf", ".zip", ".gz", ".tar", ".wasm", ".bin", ".npz", ".apk", ".iso"
]);

const PORT_BUNDLE_DIR = "port_bundle/ablation-v3";
const PORT_BUNDLE_FILES = [
  `${PORT_BUNDLE_DIR}/index.html`,
  `${PORT_BUNDLE_DIR}/portal.css`,
  `${PORT_BUNDLE_DIR}/portal_data.js`,
  `${PORT_BUNDLE_DIR}/portal.js`
];
const EMBED_HTML_REL = "google_sites_embeds/21_ablation_v3_portal.html";
const PATCH_JSON_REL = "site_integration_patch.json";
const INVENTORY_JSON_REL = "ZIP_GROUND_TRUTH_INVENTORY.json";

const WAVE5_SIBLING_ALLOWLIST = new Set([
  "../buy/index.html",
  "../ablation/index.html",
  "../zoe/index.html",
  "../values/index.html"
]);

const EMBED_OUTBOUND_ALLOWLIST = new Set([
  "https://nuclide-research.com/buy/",
  "https://nuclide-research.com/ablation/",
  "https://nuclide-research.com/zoe/",
  "https://nuclide-research.com/values/"
]);

const CONSTITUTIONAL_INVARIANTS = [
  "advisory_only=True",
  "clinical_action_authorized=False",
  "cure_claim=False",
  "wet_lab_validation_required=True",
  "sentience_claimed=False",
  "zoe_clone_claimed=False",
  "l5_agi_qualified=False"
];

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
  if (BINARY_EXTS.has(ext)) return false;
  const sampleLen = Math.min(buf.length, 4096);
  for (let i = 0; i < sampleLen; i += 1) {
    if (buf[i] === 0) return false;
  }
  return true;
}

function buildWorkspaceHygieneChecks() {
  const gHost = ["d", "rive\\.goo", "gle\\.com"].join("");
  const sHost = ["s", "ites\\.goo", "gle\\.com"].join("");
  const docsHost = ["d", "ocs\\.goo", "gle\\.com"].join("");
  const emChar = String.fromCharCode(0x2014);
  const emEntity = ["&", "md", "ash;"].join("");
  const sur = ["k", "loster"].join("");
  const giv = ["n", "icholas"].join("");
  const zr = ["zoe\\s+r", "uth"].join("");
  const nickPat = ["\\b", "n", "ick(?:'s|\\s+room)\\b"].join("");
  const handle1 = ["z", "ell", "kernel"].join("");
  const handle2 = ["n", "icholaskloster", "2"].join("");
  const legacyRepo = ["N", "icholas-", "Kloster"].join("");
  const legacyPages = ["n", "icholas-michael-kloster\\.github\\.io"].join("");

  return [
    { label: "private Drive URL", re: new RegExp(gHost, "i") },
    { label: "private Sites URL", re: new RegExp(sHost, "i") },
    { label: "private Docs URL", re: new RegExp(docsHost, "i") },
    { label: "malformed https:/// URL", re: new RegExp(["https", ":///"].join(""), "i") },
    { label: "legacy repository URL", re: new RegExp(legacyRepo, "i") },
    { label: "legacy github.io URL", re: new RegExp(legacyPages, "i") },
    { label: "U+2014 em dash", re: new RegExp(emChar) },
    { label: "HTML em-dash entity", re: new RegExp(emEntity, "i") },
    { label: "personal surname", re: new RegExp(`\\b${sur}\\b`, "i") },
    { label: "personal given name", re: new RegExp(`\\b${giv}\\b`, "i") },
    { label: "personal middle-name pair", re: new RegExp(zr, "i") },
    { label: "personal nickname", re: new RegExp(nickPat, "i") },
    { label: "personal handle 1", re: new RegExp(handle1, "i") },
    { label: "personal handle 2", re: new RegExp(handle2, "i") },
    { label: "confidential doc reference", re: new RegExp(["K", "loster-Cubed\\.docx"].join(""), "i") },
    { label: "private archive path", re: new RegExp(["/home/cowboy/", "poetry-archive"].join(""), "i") }
  ];
}

function buildPublicVendorChecks() {
  const listA = [
    ["Cl", "aude"].join(""),
    ["Chat", "GPT"].join(""),
    ["G", "PT"].join(""),
    ["Open", "AI"].join(""),
    ["Anth", "ropic"].join(""),
    ["Gem", "ini"].join(""),
    ["Goo", "gle"].join(""),
    ["Lla", "ma"].join(""),
    ["Qw", "en"].join(""),
    ["Deep", "Seek"].join(""),
    ["Mis", "tral"].join(""),
    ["Co", "here"].join(""),
    ["x", "AI"].join(""),
    ["Gr", "ok"].join(""),
    ["Ama", "zon"].join(""),
    ["Bed", "rock"].join(""),
    ["Er", "go"].join(""),
    ["No", "va"].join(""),
    ["Ti", "tan"].join("")
  ];
  return {
    vendorRe: new RegExp(`\\b(?:${listA.join("|")})\\b`, "i"),
    metaVendorRe: new RegExp(`\\b${["Me", "ta"].join("")}\\b`)
  };
}

function buildPublicLegacyChecks() {
  return [
    { label: "$500 tier leak", re: new RegExp(["\\$5", "00(?:\\b|[^0-9])"].join("")) },
    { label: "Ablation Perpetual tier leak", re: new RegExp(["Ablation\\s+Per", "petual"].join(""), "i") },
    { label: "$0 tier leak", re: new RegExp(["\\$0", "(?:\\b|[^0-9.])"].join("")) },
    { label: "free tier phrase", re: new RegExp(["\\bfree\\s+ti", "er\\b"].join(""), "i") },
    { label: ".apk specimen leak", re: new RegExp(["\\.a", "pk\\b"].join(""), "i") },
    { label: "download= attribute", re: new RegExp(["\\bdown", "load\\s*="].join(""), "i") },
    { label: ".download= assignment", re: new RegExp(["\\.down", "load\\s*="].join(""), "i") },
    { label: "createObjectURL blob trigger", re: new RegExp(["create", "ObjectURL"].join("")) },
    { label: "octet-stream data URI", re: new RegExp(["data:application/", "octet-stream"].join(""), "i") },
    { label: "innerHTML assignment", re: new RegExp(["\\.inner", "HTML\\s*[+=]?="].join("")) },
    { label: "0 cloud tokens wording", re: new RegExp(["\\b0\\s+cloud\\s+tok", "ens?\\b"].join(""), "i") },
    { label: "companion wording", re: new RegExp(["\\bcompa", "nions?\\b"].join(""), "i") },
    { label: "MCP wording", re: new RegExp(["\\bmc", "p\\b"].join(""), "i") },
    { label: "plugin wording", re: new RegExp(["\\bplug", "ins?\\b"].join(""), "i") },
    { label: "C++20 wording", re: new RegExp(["C\\+\\+", "20\\b"].join("")) },
    { label: "Operational Metacognition jargon", re: new RegExp(["Operational\\s+Meta", "cognition"].join(""), "i") },
    { label: "Bicameral OS title leak", re: new RegExp(["The\\s+Bicameral\\s+Operating\\s+", "System"].join(""), "i") },
    { label: "bicameral_paper identifier", re: new RegExp(["bicameral", "_paper"].join("")) },
    { label: "standalone CRI acronym leak", re: new RegExp(["\\bC", "RI\\b"].join(""), "i") },
    { label: "Creative Renaissance Intelligence phrase leak", re: new RegExp(["Creative\\s+Renais", "sance\\s+Intelli", "gence"].join(""), "i") },
    { label: "bicameral residual identifier/wording", re: new RegExp(["\\bbicam", "eral\\b"].join(""), "i") }
  ];
}

function collectPublicSurfaceFiles() {
  const files = [...PORT_BUNDLE_FILES, EMBED_HTML_REL, PATCH_JSON_REL];
  for (const rel of files) {
    assert.ok(fs.existsSync(path.join(REPO_ROOT, rel)), `Missing required deliverable: ${rel}`);
  }
  const bundleDir = path.join(REPO_ROOT, PORT_BUNDLE_DIR);
  for (const entry of fs.readdirSync(bundleDir, { withFileTypes: true })) {
    if (entry.isFile()) {
      const rel = `${PORT_BUNDLE_DIR}/${entry.name}`;
      if (!files.includes(rel)) files.push(rel);
    }
  }
  return files;
}

function extractAttr(tag, attrName) {
  const re = new RegExp(`\\b${attrName}\\s*=\\s*(?:"([^"]*)"|'([^']*)')`, "i");
  const m = tag.match(re);
  return m ? (m[1] !== undefined ? m[1] : m[2]) : null;
}

function extractCspContent(html) {
  const metaTags = html.match(/<meta\b[^>]*>/gi) || [];
  for (const tag of metaTags) {
    const httpEquiv = extractAttr(tag, "http-equiv");
    if (httpEquiv && httpEquiv.toLowerCase() === "content-security-policy") {
      return extractAttr(tag, "content");
    }
  }
  return null;
}

test("workspace-wide hygiene: zero private Drive/Sites URLs, malformed URLs, legacy repo links, U+2014, or personal names", () => {
  const allFiles = walkAllFiles(REPO_ROOT);
  const checks = buildWorkspaceHygieneChecks();
  const hits = [];

  for (const full of allFiles) {
    const rel = path.relative(REPO_ROOT, full).replace(/\\/g, "/");
    if (SKIP_WORKSPACE_TEXT_REL.has(rel)) continue;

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

  assert.equal(hits.length, 0, `Workspace-wide hygiene violations:\n${hits.join("\n")}`);
});

test("public surfaces: zero $500/free/$0 tiers, third-party vendors, external CDNs, .apk specimens, download/innerHTML/inline-style mutations, or banned phrasing", () => {
  const publicFiles = collectPublicSurfaceFiles();
  const { vendorRe, metaVendorRe } = buildPublicVendorChecks();
  const legacyChecks = buildPublicLegacyChecks();
  const urlRe = /https?:\/\/[^\s"'<>`)]+/gi;
  const inlineStyleAttrRe = /\sstyle\s*=/i;
  const inlineOnAttrRe = /\son[a-z]+\s*=/i;
  const jsSetAttrStyleRe = /\.setAttribute\s*\(\s*["']style["']/i;
  const jsDotStyleRe = /\b[a-zA-Z_$][a-zA-Z0-9_$]*\.style\.[a-zA-Z]+/;
  const externalTagSrcRe = /<(?:script|link|img|video|source|iframe)\b[^>]*(?:src|href)\s*=\s*["']https?:\/\//i;
  const fetchExternalRe = /\bfetch\s*\(\s*["']https?:\/\//i;

  const hits = [];

  for (const rel of publicFiles) {
    const text = fs.readFileSync(path.join(REPO_ROOT, rel), "utf8");

    const vm1 = text.match(vendorRe);
    if (vm1) {
      hits.push(`${rel}: matched third-party vendor -> ${JSON.stringify(vm1[0])}`);
    }
    const vm2 = text.match(metaVendorRe);
    if (vm2) {
      hits.push(`${rel}: matched third-party vendor -> "Meta"`);
    }

    for (const chk of legacyChecks) {
      const m = text.match(chk.re);
      if (m) {
        hits.push(`${rel}: matched [${chk.label}] -> ${JSON.stringify(m[0])}`);
      }
    }

    if (externalTagSrcRe.test(text)) {
      hits.push(`${rel}: external http(s) asset src/href forbidden`);
    }
    if (fetchExternalRe.test(text)) {
      hits.push(`${rel}: external http(s) fetch() call forbidden`);
    }

    for (const um of text.matchAll(urlRe)) {
      const rawUrl = um[0].replace(/[.,;]+$/, "");
      if (/^http:\/\/127\.0\.0\.1(?::\d+)?(?:\/.*)?$/.test(rawUrl)) {
        continue;
      }
      if (rel === EMBED_HTML_REL && EMBED_OUTBOUND_ALLOWLIST.has(rawUrl)) {
        continue;
      }
      if (rel === PATCH_JSON_REL && rawUrl === "https://nuclide-research.com/ablation-v3/") {
        continue;
      }
      hits.push(`${rel}: forbidden external URL -> ${rawUrl}`);
    }

    if (rel.endsWith(".html")) {
      if (inlineStyleAttrRe.test(text)) {
        hits.push(`${rel}: forbidden inline style= attribute`);
      }
      if (inlineOnAttrRe.test(text)) {
        hits.push(`${rel}: forbidden inline on*= event attribute`);
      }
    }

    if (rel.endsWith(".js")) {
      if (jsSetAttrStyleRe.test(text)) {
        hits.push(`${rel}: forbidden setAttribute("style", ...) mutation`);
      }
      if (jsDotStyleRe.test(text)) {
        hits.push(`${rel}: forbidden .style.* mutation`);
      }
    }

    if (rel === EMBED_HTML_REL) {
      const scriptMatch = text.match(/<script\b[^>]*>([\s\S]*?)<\/script>/i);
      if (scriptMatch) {
        const scriptBody = scriptMatch[1];
        if (jsSetAttrStyleRe.test(scriptBody)) {
          hits.push(`${rel}: forbidden setAttribute("style", ...) mutation in inline <script>`);
        }
        if (jsDotStyleRe.test(scriptBody)) {
          hits.push(`${rel}: forbidden .style.* mutation in inline <script>`);
        }
      }
    }
  }

  assert.equal(hits.length, 0, `Public-surface hygiene/IP-lock violations:\n${hits.join("\n")}`);
});

test("port_bundle/ablation-v3/ enforces strict 'self' CSP, theme-color, zero inline style/script, valid ./ assets, #fragments, and Wave-5 link allowlist", () => {
  const htmlRel = `${PORT_BUNDLE_DIR}/index.html`;
  const htmlPath = path.join(REPO_ROOT, htmlRel);
  const html = fs.readFileSync(htmlPath, "utf8");

  const csp = extractCspContent(html);
  assert.ok(csp, `${htmlRel} missing <meta http-equiv="Content-Security-Policy">`);
  assert.ok(csp.includes("default-src 'self'"), `${htmlRel} CSP missing default-src 'self'`);
  assert.ok(csp.includes("script-src 'self'"), `${htmlRel} CSP missing script-src 'self'`);
  assert.ok(csp.includes("style-src 'self'"), `${htmlRel} CSP missing style-src 'self'`);
  assert.ok(!csp.includes("'unsafe-inline'"), `${htmlRel} CSP must not allow 'unsafe-inline'`);

  assert.ok(
    /<meta\b[^>]*name=["']theme-color["'][^>]*content=["']#09090B["']/i.test(html),
    `${htmlRel} must declare <meta name="theme-color" content="#09090B">`
  );

  assert.equal(/<style\b/i.test(html), false, `${htmlRel} must contain 0 <style> blocks`);

  const scriptTags = [...html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)];
  assert.ok(scriptTags.length >= 2, `${htmlRel} must load ./portal_data.js and ./portal.js`);
  for (const sm of scriptTags) {
    const attrs = sm[1];
    const body = sm[2].trim();
    assert.ok(/\bsrc\s*=/i.test(attrs), `${htmlRel} contains inline <script> without src=`);
    assert.equal(body.length, 0, `${htmlRel} <script src=...> must have empty body`);
  }

  for (const reqAsset of ["./portal.css", "./portal_data.js", "./portal.js"]) {
    assert.ok(html.includes(reqAsset), `${htmlRel} must reference ${reqAsset}`);
    const resolved = path.resolve(path.dirname(htmlPath), reqAsset);
    assert.ok(fs.existsSync(resolved), `${htmlRel} missing local asset on disk: ${reqAsset}`);
  }

  const ids = new Set();
  for (const im of html.matchAll(/\bid=["']([^"']+)["']/gi)) {
    ids.add(im[1]);
  }
  for (const fm of html.matchAll(/\bhref=["']#([A-Za-z0-9_-]+)["']/gi)) {
    assert.ok(ids.has(fm[1]), `${htmlRel} has broken internal anchor href="#${fm[1]}"`);
  }

  for (const lm of html.matchAll(/\b(?:href|src)=["']([^"']+)["']/gi)) {
    const raw = lm[1];
    if (raw.startsWith("#") || raw.startsWith("data:") || raw.startsWith("mailto:")) continue;
    assert.equal(/^https?:\/\//i.test(raw), false, `${htmlRel} unexpected external URL: ${raw}`);

    const cleanRel = raw.split("#")[0].split("?")[0];
    if (!cleanRel) continue;
    if (WAVE5_SIBLING_ALLOWLIST.has(cleanRel)) {
      continue;
    }
    const resolved = path.resolve(path.dirname(htmlPath), cleanRel);
    assert.ok(fs.existsSync(resolved), `${htmlRel} broken local asset/link: ${raw}`);
  }
});

test("google_sites_embeds/21_ablation_v3_portal.html enforces strict 'none' + exact SHA-256 CSP, theme-color, and safe outbound links", () => {
  const htmlPath = path.join(REPO_ROOT, EMBED_HTML_REL);
  const html = fs.readFileSync(htmlPath, "utf8");

  const csp = extractCspContent(html);
  assert.ok(csp, `${EMBED_HTML_REL} missing <meta http-equiv="Content-Security-Policy">`);
  assert.ok(csp.includes("default-src 'none'"), `${EMBED_HTML_REL} CSP missing default-src 'none'`);
  assert.ok(csp.includes("connect-src 'none'"), `${EMBED_HTML_REL} CSP missing connect-src 'none'`);
  assert.ok(!csp.includes("'unsafe-inline'"), `${EMBED_HTML_REL} CSP must not allow 'unsafe-inline'`);

  assert.ok(
    /<meta\b[^>]*name=["']theme-color["'][^>]*content=["']#09090B["']/i.test(html),
    `${EMBED_HTML_REL} must declare <meta name="theme-color" content="#09090B">`
  );

  const styleMatches = [...html.matchAll(/<style\b([^>]*)>([\s\S]*?)<\/style>/gi)];
  assert.equal(styleMatches.length, 1, `${EMBED_HTML_REL} must contain strictly 1 <style> block`);
  const scriptMatches = [...html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)];
  assert.equal(scriptMatches.length, 1, `${EMBED_HTML_REL} must contain strictly 1 <script> block`);
  assert.equal(/\bsrc\s*=/i.test(scriptMatches[0][1]), false, `${EMBED_HTML_REL} single <script> must be inline`);

  const cssDigest = crypto.createHash("sha256").update(styleMatches[0][2], "utf8").digest("base64");
  const jsDigest = crypto.createHash("sha256").update(scriptMatches[0][2], "utf8").digest("base64");

  const styleSrcMatch = csp.match(/style-src\s+([^;]+)/i);
  const scriptSrcMatch = csp.match(/script-src\s+([^;]+)/i);
  assert.ok(styleSrcMatch, `${EMBED_HTML_REL} CSP missing style-src`);
  assert.ok(scriptSrcMatch, `${EMBED_HTML_REL} CSP missing script-src`);
  assert.ok(
    styleSrcMatch[1].includes(`'sha256-${cssDigest}'`),
    `${EMBED_HTML_REL} style-src SHA-256 mismatch: expected 'sha256-${cssDigest}', got ${styleSrcMatch[1]}`
  );
  assert.ok(
    scriptSrcMatch[1].includes(`'sha256-${jsDigest}'`),
    `${EMBED_HTML_REL} script-src SHA-256 mismatch: expected 'sha256-${jsDigest}', got ${scriptSrcMatch[1]}`
  );

  const ids = new Set();
  for (const im of html.matchAll(/\bid=["']([^"']+)["']/gi)) {
    ids.add(im[1]);
  }
  for (const fm of html.matchAll(/\bhref=["']#([A-Za-z0-9_-]+)["']/gi)) {
    assert.ok(ids.has(fm[1]), `${EMBED_HTML_REL} has broken internal anchor href="#${fm[1]}"`);
  }

  let buyLinkCount = 0;
  for (const am of html.matchAll(/<a\b[^>]*>/gi)) {
    const tag = am[0];
    const href = extractAttr(tag, "href");
    if (!href) continue;
    if (href.startsWith("https://nuclide-research.com/")) {
      assert.ok(
        EMBED_OUTBOUND_ALLOWLIST.has(href),
        `${EMBED_HTML_REL} outbound link not in allowlist: ${href}`
      );
      const target = extractAttr(tag, "target");
      const rel = extractAttr(tag, "rel") || "";
      assert.equal(target, "_blank", `${EMBED_HTML_REL} outbound link ${href} must have target="_blank"`);
      const relTokens = new Set(rel.toLowerCase().split(/\s+/).filter(Boolean));
      assert.ok(
        relTokens.has("noopener") && relTokens.has("noreferrer"),
        `${EMBED_HTML_REL} outbound link ${href} must have rel="noopener noreferrer"`
      );
      if (href === "https://nuclide-research.com/buy/") buyLinkCount += 1;
    }
  }
  assert.ok(buyLinkCount >= 1, `${EMBED_HTML_REL} must include at least one outbound https://nuclide-research.com/buy/ link`);
});

test("both HTML deliverables render all 7 constitutional invariants visibly, satisfy WCAG structure & walkthrough landmarks, and CSS supports a11y", () => {
  for (const rel of [`${PORT_BUNDLE_DIR}/index.html`, EMBED_HTML_REL]) {
    const html = fs.readFileSync(path.join(REPO_ROOT, rel), "utf8");

    assert.ok(
      /<a\b[^>]*class=["'][^"']*\bskip-link\b[^"']*["'][^>]*href=["']#main-content["']/i.test(html) ||
        /<a\b[^>]*href=["']#main-content["'][^>]*class=["'][^"']*\bskip-link\b/i.test(html),
      `${rel} missing .skip-link[href="#main-content"]`
    );
    assert.ok(/<main\b[^>]*\bid=["']main-content["']/i.test(html), `${rel} missing <main id="main-content">`);

    const h1Count = (html.match(/<h1\b/gi) || []).length;
    assert.equal(h1Count, 1, `${rel} must contain exactly 1 <h1>, found ${h1Count}`);

    let prevLevel = 0;
    for (const hm of html.matchAll(/<h([1-6])\b/gi)) {
      const level = Number(hm[1]);
      if (prevLevel > 0) {
        assert.ok(level <= prevLevel + 1, `${rel} skips heading level: h${prevLevel} -> h${level}`);
      }
      prevLevel = level;
    }

    const visibleOutsideClosedDetails = html.replace(/<details(?![^>]*\bopen\b)[^>]*>[\s\S]*?<\/details>/gi, "");
    for (const inv of CONSTITUTIONAL_INVARIANTS) {
      assert.ok(
        visibleOutsideClosedDetails.includes(inv),
        `${rel} must visibly render ${inv} outside closed <details>`
      );
    }

    for (const reqId of [
      'id="what-is-ablation"',
      'id="explainLensTabs"',
      'id="explainLensPanel"',
      'id="ablationFunnelBtns"',
      'id="ablationFunnelOut"'
    ]) {
      assert.ok(html.includes(reqId), `${rel} missing required walkthrough landmark ${reqId}`);
    }
  }

  const portalCss = fs.readFileSync(path.join(REPO_ROOT, `${PORT_BUNDLE_DIR}/portal.css`), "utf8");
  assert.ok(portalCss.includes(":focus-visible"), "portal.css must define :focus-visible outline styles");
  assert.ok(portalCss.includes("prefers-reduced-motion"), "portal.css must define prefers-reduced-motion support");
});

test("ZIP_GROUND_TRUTH_INVENTORY.json and site_integration_patch.json parse cleanly with required keys", () => {
  const invPath = path.join(REPO_ROOT, INVENTORY_JSON_REL);
  assert.ok(fs.existsSync(invPath), `Missing ${INVENTORY_JSON_REL}`);
  const inv = JSON.parse(fs.readFileSync(invPath, "utf8"));
  assert.equal(typeof inv, "object", `${INVENTORY_JSON_REL} must be a JSON object`);
  assert.ok(inv !== null && !Array.isArray(inv), `${INVENTORY_JSON_REL} must not be null or array`);
  assert.ok(Object.keys(inv).length >= 3, `${INVENTORY_JSON_REL} must contain structured audit inventory sections`);
  const invStr = JSON.stringify(inv);
  assert.ok(invStr.includes("2846") || invStr.includes("2,846"), `${INVENTORY_JSON_REL} must ground 2846 archive entries`);
  assert.ok(invStr.includes("37"), `${INVENTORY_JSON_REL} must ground 37 ISAs`);
  assert.ok(invStr.includes("620"), `${INVENTORY_JSON_REL} must ground 620 reference docs`);

  const patchPath = path.join(REPO_ROOT, PATCH_JSON_REL);
  assert.ok(fs.existsSync(patchPath), `Missing ${PATCH_JSON_REL}`);
  const patch = JSON.parse(fs.readFileSync(patchPath, "utf8"));
  assert.equal(patch.contract, "nuclide-ablation-v3-wave5-patch/v1");
  for (const key of [
    "sisters_data_patch",
    "search_index_entry",
    "sitemap_url",
    "firebase_header",
    "google_sites_manifest_entry",
    "cross_link_note"
  ]) {
    assert.ok(Object.prototype.hasOwnProperty.call(patch, key), `${PATCH_JSON_REL} missing required key: ${key}`);
  }
  assert.equal(patch.sitemap_url.loc, "https://nuclide-research.com/ablation-v3/");
  assert.equal(patch.google_sites_manifest_entry.slot, 21);
  assert.equal(patch.google_sites_manifest_entry.file, EMBED_HTML_REL);
});
