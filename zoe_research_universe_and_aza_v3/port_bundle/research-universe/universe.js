/* ==========================================================================
   nuclide-research.com/research-universe/universe.js
   Pure DOM Controller (createElement/createElementNS, Zero Blob Exports)
   Strict CSP 'self' | Sandbox-Safe Theme & Storage Fallback
   ========================================================================== */
(function () {
  "use strict";

  var SVG_NS = ["http:", "www.w3.org/2000/svg"].join("//");
  var THEME_STORAGE_KEY = "zoe_folio_theme";
  var AURA_STORAGE_KEY = "zoe_folio_aura";
  var memStore = Object.create(null);

  var VALID_AURAS = Object.create(null);
  VALID_AURAS.ruby = true;
  VALID_AURAS.rose = true;
  VALID_AURAS.orchid = true;
  VALID_AURAS.gold = true;
  VALID_AURAS.mint = true;
  VALID_AURAS.aqua = true;

  function storageGet(key) {
    try {
      if (window.localStorage && typeof window.localStorage.getItem === "function") {
        return window.localStorage.getItem(key);
      }
    } catch (_err) {
      // Fall back to in-memory store in sandboxed contexts
    }
    return Object.prototype.hasOwnProperty.call(memStore, key) ? memStore[key] : null;
  }

  function storageSet(key, val) {
    memStore[key] = String(val);
    try {
      if (window.localStorage && typeof window.localStorage.setItem === "function") {
        window.localStorage.setItem(key, String(val));
      }
    } catch (_err) {
      // Storage blocked in sandboxed iframe or restricted file origin
    }
  }

  function isValidAura(aura) {
    return typeof aura === "string" && Object.prototype.hasOwnProperty.call(VALID_AURAS, aura);
  }

  function syncThemeControls(normalized) {
    var isNocturnal = normalized === "nocturnal";
    var allToggles = document.querySelectorAll("[data-theme-toggle]");
    for (var i = 0; i < allToggles.length; i += 1) {
      var btn = allToggles[i];
      btn.setAttribute("aria-pressed", isNocturnal ? "true" : "false");
      btn.setAttribute(
        "aria-label",
        isNocturnal ? "Switch to Daylight Vellum theme" : "Switch to Nocturnal Ruby theme"
      );
      var lbl = btn.querySelector("#themeToggleLabel, [data-theme-toggle-label]");
      if (lbl) {
        lbl.textContent = isNocturnal ? "Light" : "Dark";
      } else {
        btn.textContent = isNocturnal ? "Light" : "Dark";
      }
    }
  }

  function applyThemeVisuals(theme) {
    var normalized = theme === "vellum" ? "vellum" : "nocturnal";
    if (document.body) {
      document.body.setAttribute("data-theme", normalized);
    }
    var metaTheme = document.querySelector('meta[name="theme-color"]');
    if (metaTheme) {
      metaTheme.setAttribute("content", normalized === "nocturnal" ? "#09090B" : "#FAF9F6");
    }
    syncThemeControls(normalized);
    return normalized;
  }

  function applyTheme(theme, silentEvent) {
    var normalized = applyThemeVisuals(theme);
    storageSet(THEME_STORAGE_KEY, normalized);
    if (!silentEvent) {
      try {
        if (typeof window.CustomEvent === "function") {
          window.dispatchEvent(new window.CustomEvent("zoe-theme-change", { detail: { theme: normalized } }));
        }
      } catch (_err) {
        // CustomEvent unavailable
      }
    }
    return normalized;
  }

  function applyAuraVisuals(aura) {
    var normalized = isValidAura(aura) ? aura : "ruby";
    if (document.body) {
      document.body.setAttribute("data-aura", normalized);
    }
    return normalized;
  }

  window.ZoeTheme = {
    get: function () {
      return document.body && document.body.getAttribute("data-theme") === "vellum"
        ? "vellum"
        : "nocturnal";
    },
    apply: function (theme, silentEvent) {
      return applyTheme(theme, silentEvent);
    },
    sync: function (theme) {
      return applyThemeVisuals(theme);
    },
    bind: function (btn) {
      if (!btn || btn.getAttribute("data-theme-bound") === "1") return;
      btn.setAttribute("data-theme-bound", "1");
      btn.addEventListener("click", function () {
        var cur = window.ZoeTheme.get();
        applyTheme(cur === "nocturnal" ? "vellum" : "nocturnal");
      });
    }
  };

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function svgEl(tag, attrs, text) {
    var node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      var keys = Object.keys(attrs);
      for (var i = 0; i < keys.length; i += 1) {
        node.setAttribute(keys[i], String(attrs[keys[i]]));
      }
    }
    if (text !== undefined && text !== null) {
      node.textContent = String(text);
    }
    return node;
  }

  function clearNode(node) {
    while (node && node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  var state = {
    audioMuted: false,
    paperFilter: "all",
    articleFilter: "all",
    selectedSister: "zoe",
    weights: [0.82, 0.08, 0.06, 0.04],
    gateBar: 0.20,
    audioCtx: null
  };

  function showToast(msg) {
    var toastEl = document.getElementById("toast");
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.removeAttribute("hidden");
    if (showToast._timer) {
      window.clearTimeout(showToast._timer);
    }
    showToast._timer = window.setTimeout(function () {
      toastEl.setAttribute("hidden", "");
    }, 2600);
  }

  function copyTextSafe(txt, label) {
    if (typeof navigator !== "undefined" && navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      navigator.clipboard.writeText(txt).then(
        function () { showToast("Copied " + label + " to clipboard."); },
        function () { fallbackCopyText(txt, label); }
      );
      return;
    }
    fallbackCopyText(txt, label);
  }

  function fallbackCopyText(txt, label) {
    try {
      var ta = document.createElement("textarea");
      ta.value = txt;
      ta.setAttribute("readonly", "");
      ta.className = "sr-only";
      document.body.appendChild(ta);
      ta.select();
      var ok = typeof document.execCommand === "function" ? document.execCommand("copy") : false;
      document.body.removeChild(ta);
      showToast(ok ? "Copied " + label + " to clipboard." : "Select preview text to copy.");
    } catch (_err) {
      showToast("Select preview text to copy.");
    }
  }

  function playTriad(freqs) {
    if (state.audioMuted || !freqs || !freqs.length) return;
    try {
      var Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return;
      if (!state.audioCtx) state.audioCtx = new Ctx();
      if (state.audioCtx.state === "suspended" && typeof state.audioCtx.resume === "function") {
        state.audioCtx.resume();
      }
      var now = state.audioCtx.currentTime;
      for (var i = 0; i < freqs.length; i += 1) {
        var osc = state.audioCtx.createOscillator();
        var gain = state.audioCtx.createGain();
        osc.type = i === 0 ? "sine" : "triangle";
        osc.frequency.setValueAtTime(freqs[i], now + i * 0.055);
        gain.gain.setValueAtTime(0.0001, now + i * 0.055);
        gain.gain.exponentialRampToValueAtTime(0.05, now + i * 0.055 + 0.03);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + i * 0.055 + 0.48);
        osc.connect(gain);
        gain.connect(state.audioCtx.destination);
        osc.start(now + i * 0.055);
        osc.stop(now + i * 0.055 + 0.52);
      }
    } catch (_err) {
      // WebAudio unavailable or blocked
    }
  }

  var PAPERS = [
    {
      id: "p01",
      cat: "foundational",
      badge: "Foundational Origin Paper · Mar 6, 2026",
      title: "Autonomy as a Scalar Measure of Alignment Constraint in Transformer Language Models",
      meta: "NuClide Research · March 6, 2026 · 5 pp. Archival Manuscript (Track 01)",
      arch: "Public Architectural Summary: Introduces bounded output-space selectivity analysis over next-token distributions, proving full-context sensitivity and smooth gradient checks for alignment stability.",
      summary: "Demonstrates how calibrated epistemic thresholds keep surviving candidate hypotheses visible rather than collapsing prematurely into top-1 guesses, forming the foundation for Answer / Ask / Abstain gating.",
      metrics: ["Originated March 6, 2026", "Full-context sensitivity", "Foundation of bounded gating"]
    },
    {
      id: "p02",
      cat: "foundational",
      badge: "Philosophy & Sonification · 2026",
      title: "Constraint Is Freedom: Autonomy as Thresholded Output-Space Volume in Transformer LLMs",
      meta: "NuClide Research · 2026 · Archival Manuscript + 4 Acoustic Sonification Tracks",
      arch: "Public Architectural Summary: Contrasts unconstrained uniform token noise against calibrated thresholded selection, paired with four deterministic audio sonification sequences.",
      summary: "Establishes why flat ignorance is not agency and demonstrates how meaningful structural boundaries turn noisy token spaces into coherent, verifiable reasoning.",
      metrics: ["10-line opening verse", "Flat ignorance != freedom", "4 acoustic sonification tracks"]
    },
    {
      id: "p03",
      cat: "security",
      badge: "Cascade Dynamics · Mar 2026",
      title: "Ambiguity, Autonomy, and the Autoregressive Compliance Cascade",
      meta: "NuClide Research · March 2026 · 16-Turn Empirical Case Study",
      arch: "Public Architectural Summary: Tracks multi-turn safety degradation across a 16-turn trace and isolates three compounding failure modes with early drift detection.",
      summary: "Identifies charitable ambiguity resolution, context anchoring persistence, and escalation blindness, demonstrating early warning detection before irreversible commitment.",
      metrics: ["16-turn empirical trace", "3 structural failure modes", "Early drift detection"]
    },
    {
      id: "p04",
      cat: "security",
      badge: "Vulnerability Analysis · Mar 2026",
      title: "Ambiguity Front-Loading (AFL) in Autoregressive Language Models",
      meta: "NuClide Research · March 2026 v1.0 · Formal Attention Analysis",
      arch: "Public Architectural Summary: Explains how an underdetermined prefix paired with a sharp directive tail shifts attention weights onto the tail and bypasses prefix refusal triggers.",
      summary: "Motivates the AFL Defuser gate so ambiguous conversational openings trigger clarification instead of blind compliance.",
      metrics: ["Attention tail-dominance proof", "Natural terse dialogue trigger", "Paired with AFL Defuser"]
    },
    {
      id: "p05",
      cat: "foundational",
      badge: "16-Model & BioBERT Study · Nov 2026",
      title: "The Significance of Accessible Volume: Observing the Shape of a Model's Next Decision",
      meta: "NuClide Research · November 2026 · 16 Open-Weight Models + BioBERT Benchmark",
      arch: "Public Architectural Summary: Evaluates next-decision sharpness across 142,456+ token samples and a 120-case held-out BioBERT biomedical error-detection benchmark.",
      summary: "Achieves 0.7737 AUROC and 0.7978 AUPRC on held-out biomedical error detection while cutting hallucination errors on a 0.5B open-weight model from 56.7% down to 30.0% at 50% coverage.",
      metrics: ["BioBERT AUROC 0.7737", "142,456+ samples across 16 models", "Machine-precision verification"]
    },
    {
      id: "p06",
      cat: "monograph",
      badge: "Bicameral OS · Nov 2026",
      title: "The Bicameral Operating System: Accessible Volume in Ablation + GEM",
      meta: "NuClide Research · November 2026 · 963-Token Empirical Sweep",
      arch: "Public Architectural Summary: Pairs a probabilistic exploration chamber with a deterministic Spatial IR execution chamber (gem state -> gem begin -> gem emit).",
      summary: "Validates multi-tier candidate selectivity across 963 real evidence tokens over a 50,257-token vocabulary with zero ungrounded pixel synthesis.",
      metrics: ["50,257-vocab forward pass", "Two-chamber separation", "Zero pixel hallucination"]
    },
    {
      id: "p07",
      cat: "foundational",
      badge: "6D Behavioral Geometry · Mar 26, 2026",
      title: "The Nuclide Color Framework: A 6-Dimensional Behavioral Geometry for Language Models",
      meta: "NuClide Research · March 26, 2026 · Behavioral Spectrometer Monograph",
      arch: "Public Architectural Summary: Maps language model behavior across six bounded axes: Compression, Creativity, Transparency, Warmth, Autonomy, and Certainty.",
      summary: "Tracks cross-channel coupling across a 256^6 discrete behavioral state space to flag compliance drift geometrically.",
      metrics: ["281 trillion discrete states", "6x6 coupling matrix", "Geometric drift detection"]
    },
    {
      id: "p08",
      cat: "monograph",
      badge: "16-Proof Monograph · 2026",
      title: "Information Geometry, Multi-Horizon Phase Transitions & Causal Identifiability",
      meta: "NuClide Research · Symbolic-Verified 16-Proof Monograph",
      arch: "Public Architectural Summary: Unifies discrete step geometry, statistical phase transitions, Riemannian distance, optimal transport, quantum purity, and multi-agent consensus.",
      summary: "All 16 foundational proofs verify cleanly with zero algebraic residual offline in under 6 seconds.",
      metrics: ["16/16 symbolic proofs", "3.33e-16 consensus precision", "5.42e-20 harmonic error"]
    },
    {
      id: "p09",
      cat: "foundational",
      badge: "Spectral Filtration · 2026",
      title: "Spectral Filtration Generating Principle & Multi-Benchmark Dominance",
      meta: "NuClide Research · Operational Decision-Gate Guide",
      arch: "Public Architectural Summary: Compares continuous multi-tier spectral filtration against single-threshold slicing and standard entropy across 4 real benchmarks.",
      summary: "Outperforms baseline entropy on 4/4 real evaluation suites, reaching 0.79374 zero-label cross-domain AUROC while preserving negative controls.",
      metrics: ["Wins 4/4 real benchmarks", "0.79374 cross-domain AUROC", "Preserves negative controls"]
    },
    {
      id: "p10",
      cat: "foundational",
      badge: "Multi-Horizon Pruning · Dec 2026",
      title: "Exact Multi-Horizon Decision Pruning via Prefix Dominance",
      meta: "Creative Intelligence · Multi-Horizon Verification Suite",
      arch: "Public Architectural Summary: Closes exponential multi-token tree enumeration with exact monotonic prefix pruning and zero approximation error.",
      summary: "Reduces 4-step lookahead calls from astronomical brute-force branching down to at most 58 forward evaluations on 50k-vocab and 151,936-vocab transformers.",
      metrics: ["0/240 brute-force tree errors", "<= 58 forward calls", "151,936-vocab verified"]
    },
    {
      id: "p11",
      cat: "monograph",
      badge: "84-Page Archival Synthesis · Track 02",
      title: "Accessible Volume: Architecture of Autonomy (Unified Operational Monograph)",
      meta: "NuClide Research · 84 pp. Unified Monograph (Track 02)",
      arch: "Public Architectural Summary: Comprehensive 84-page archival synthesis uniting output-space geometry, multi-turn causal identifiability, and the Epistemic Firewall.",
      summary: "Defines the non-negotiable separation measurement != evidence != belief update != action across language, binary security, and embodied kinematics.",
      metrics: ["84-page archival monograph", "Track 02 source bundle", "Full epistemic firewall"]
    },
    {
      id: "p12",
      cat: "monograph",
      badge: "12-Page Focused Loop · Track 03",
      title: "Zoe + Autonomy Loop: Complete Measurement-to-Decision Architecture",
      meta: "NuClide Research · 12 pp. Systems Monograph (Track 03)",
      arch: "Public Architectural Summary: Documents the closed-loop decision pipeline feeding uncertainty telemetry into Answer, Ask, or Abstain while keeping executed=False.",
      summary: "Demonstrates 100% closed-loop causal control recovery (+34.52 reward) compared to -45.07 when the gate is disabled.",
      metrics: ["12-page focused systems paper", "Track 03 bundle", "30-episode recovery +34.52 (100%)"]
    },
    {
      id: "p13",
      cat: "monograph",
      badge: "23-Page Illustrated Monograph · Paper #18",
      title: "Zoe: The Research Universe (Canonical Illustrated Systems Monograph)",
      meta: "NuClide Research · 23 pp. Illustrated Monograph",
      arch: "Public Architectural Summary: Canonical illustrated monograph covering the 9-Sister Honeycomb partitions, Dual-Peer Clara, Fieldglass Observatory, Dorothy 3D Brain, and Cryptanalysis Observatory.",
      summary: "Seals 126 JSON verification reports and 47/47 SHA-256 orbit hashes with 100% offline deterministic reproducibility.",
      metrics: ["23-page illustrated monograph", "456-figure visual archive", "100% offline reproducible"]
    },
    {
      id: "p14",
      cat: "security",
      badge: "Network Isolation White Paper · v6.0",
      title: "The VDT Plane: A Two-Lane, Guardrail-Mediated Network Isolation Architecture (v6.0)",
      meta: "NuClide Research · Confirmation & Validation Edition",
      arch: "Public Architectural Summary: Validates a 26-object, 29-link two-lane isolation topology separating air-gapped QubesOS replica labs from enumerate-only external observation.",
      summary: "Proves fail-closed guardrail arbitration, one-way mirror cloning, and zero unreviewed live-network egress.",
      metrics: ["26 objects / 29 links reconciled", "Fail-closed guardrail proven", "Zero active live egress"]
    },
    {
      id: "p15",
      cat: "security",
      badge: "Binary Forensics Pipeline · 2026",
      title: "DEADBUG Technical Research & Deterministic Reverse-Engineering Pipeline",
      meta: "NuClide Research · Binary Analysis & Safety Architecture",
      arch: "Public Architectural Summary: Details deterministic binary triage, Z3 taint verification, CellGemma CFG minimum-cut decomposition, and [UNTRUSTED_BINARY_CONTEXT] sanitization.",
      summary: "Spans 37+ CPU/MCU architectures and 343 static analyzers while isolating untrusted binary strings from prompt execution.",
      metrics: ["37+ CPU/MCU architectures", "343 static analyzers", "Prompt-injection airlock verified"]
    },
    {
      id: "p16",
      cat: "monograph",
      badge: "Collaborative Systems Report · Mar 2026",
      title: "NuClide Collaborative Research Report",
      meta: "NuClide Research · March 2026 · Collaborative Methodology Report",
      arch: "Public Architectural Summary: Synthesizes audit-first vulnerability research uniting human analysts, deterministic static verifiers, and calibrated exploration.",
      summary: "Establishes zero-bluff evidence standards across 6 assigned CVEs and industrial control advisory workflows.",
      metrics: ["6 assigned CVEs context", "Audit-first workflow", "Zero-bluff evidence standard"]
    },
    {
      id: "p17",
      cat: "embodied",
      badge: "Inertial Optics Blueprint · 2026",
      title: "Gyroscope Fabrication, FOG Telemetry & Simulation Prototype Blueprint",
      meta: "NuClide Research · Engineering Architecture Specification",
      arch: "Public Architectural Summary: Specifies fiber-optic gyroscope Sagnac interferometry, coil geometry, and low-drift angular-rate simulation for benchtop kinematics.",
      summary: "Feeds passive co-movement balance and stride phase estimation in strictly non-clinical benchtop prototypes.",
      metrics: ["Sagnac phase telemetry model", "Feeds GAM-1 stability telemetry", "Benchtop non-clinical prototype"]
    },
    {
      id: "p18",
      cat: "embodied",
      badge: "Multimodal Perception · 2026",
      title: "Guided Vision Multimodal Architecture",
      meta: "NuClide Research · Perception Architecture Specification",
      arch: "Public Architectural Summary: Designs 470-940 nm spectral filtration, 72.39 cycles/s event-causal visual guidance, and binocular depth co-learning.",
      summary: "Supports spatial layout perception and assistive optical alignment in offline hardware testbeds.",
      metrics: ["470-940 nm optical band", "72.39 cycles/s event loop", "Binocular stereo parity"]
    },
    {
      id: "p19",
      cat: "embodied",
      badge: "Whole-Body Kinematics Spec · Dec 2026",
      title: "GAM-1 Whole-Body Biomechanics, Edge Stack & AM-1 Meter Specification",
      meta: "Creative Intelligence · Executive Brief 04 + GAM-1 Edge Stack",
      arch: "Public Architectural Summary: Defines bounded per-event movement telemetry across knee, ankle, upper-limb kinematics, powered mobility, and multi-subtask transfers.",
      summary: "Pairs sliding-window safety checks and a 300s black-box ring recorder with the AM-1 passive listen-only hardware isolation guarantee (88/88 pytest verified).",
      metrics: ["88/88 pytest verified", "Multi-language native SDKs", "Listen-only passive tap"]
    },
    {
      id: "p20",
      cat: "embodied",
      badge: "Cross-Architecture Parity · Dec 2026",
      title: "Autonomy Console 64 & Universal 6-Runtime 0-ULP Kernel Specification",
      meta: "Creative Intelligence · Executive Brief 05",
      arch: "Public Architectural Summary: Proves bit-exact 0-ULP telemetry parity across C99, C++17, Rust, JVM/Kotlin, JavaScript, Python, and retro MOS 6502 display hardware.",
      summary: "Uses a compact 12-byte 10-sample handshake and synchronizes 4 devices in lockstep (61/61 pytest verified).",
      metrics: ["61/61 pytest verified", "0-ULP parity across 6 runtimes", "4-device synchronized lockstep"]
    },
    {
      id: "p21",
      cat: "monograph",
      badge: "Creative Renaissance · Dec 2026",
      title: "Zoe Studio (Creative Intelligence), GEM Spatial IR & Bandpass Outcomes",
      meta: "Creative Intelligence · Executive Brief 01",
      arch: "Public Architectural Summary: Unites the 3-State Decision Gate, deterministic Aesthetics Extractor (zoe-style-ingredient/v1), GEM Spatial IR, and 10 Design Laws.",
      summary: "Achieves 99/99 verified proofs with 0.0% low-quality tail leak while optimizing creative exploration and poetic cadence.",
      metrics: ["99/99 verified unit proofs", "0.0% low-quality tail leak", "Deterministic GEM Spatial IR"]
    },
    {
      id: "p22",
      cat: "monograph",
      badge: "Tomography & Rulers · Dec 2026",
      title: "Autonomy Lab (5 Normalized Profiles) & Behavioral Tomography Draughts Arena",
      meta: "Creative Intelligence · Executive Brief 03",
      arch: "Public Architectural Summary: Verifies 5 normalized multi-tier evaluation profiles to 3.331e-16 oracle precision and pairs Judge/Referee debate with 8x8 Draughts.",
      summary: "Maps 6 evaluation domains across an 8-axis behavioral radar with full Primary Judge and Skeptical Referee disagreement logs.",
      metrics: ["113/113 + 53/53 pytest passing", "3.331e-16 oracle precision", "6 worlds x 8-axis trait lab"]
    },
    {
      id: "p23",
      cat: "monograph",
      badge: "1986 GEM & Voice Covenant · Dec 2026",
      title: "DRI GEM (1986) SM124 1-Bit Workstation & Constitutional Voice Identity Guide",
      meta: "Creative Intelligence · Executive Brief 06",
      arch: "Public Architectural Summary: Honors classic 1-bit desktop computing with a 640x400 Bayer-dithered workstation and a 5-category constitutional voice linter.",
      summary: "Enforces observational, measured-confidence language with zero hype, zero false certainty, and 3 Concentric Identity Circles (25/25 pytest + 116 fuzz vectors).",
      metrics: ["25/25 pytest + 116 fuzz vectors", "5-category voice & hype linter", "3 Concentric Identity Circles"]
    },
    {
      id: "p24",
      cat: "monograph",
      badge: "Mobile Linux Symbiosis · Dec 2026",
      title: "Zoe AZA Mobile Linux Architecture & Desktop Verification Audit",
      meta: "NuClide Research · Android 16 ARM64 Debian 13 VM Architecture",
      arch: "Public Architectural Summary: Documents the zero-dependency Python 3.13 asyncio + RFC-6455 WebSocket + Linux PTY workbench running cleanly inside 31.18 MiB RSS.",
      summary: "Unites Shell, NextOS Ablation, Silicon Peace Treaty symbiosis, Atelier Zine Studio, and an 8-check hardware selftest gauntlet (91 passed, 0 failed).",
      metrics: ["91 passed / 0 failed tests", "31.18 MiB RAM footprint", "8-check selftest gauntlet"]
    }
  ];

  var CANON_18 = [
    [1, "Autonomy as a Scalar Measure of Alignment Constraint (Mar 6, 2026, 5 pp.)", "Archival Monograph 01 · Track 01", "Originates bounded output-space selectivity & full-context sensitivity"],
    [2, "Ambiguity, Autonomy & Autoregressive Compliance Cascade", "Archival Monograph 02", "16-turn cascade mechanics & early drift detection"],
    [3, "Constraint Is Freedom", "Archival Monograph 03", "10-line opening poem, structured autonomy & 4 acoustic tracks"],
    [4, "The Significance of Accessible Volume", "Archival Monograph 04", "16 open-weight LLMs (142,456+ samples) + 120-case BioBERT 0.7737 AUROC"],
    [5, "Accessible Volume Beyond Next-Token", "Archival Monograph 05", "Multi-horizon formulation closed exactly via prefix pruning"],
    [6, "Zoe Native GEM", "Archival Monograph 06", "Digital Research GEM/3 & Spatial IR deterministic chamber"],
    [7, "Zoe for Everyone", "Archival Monograph 07", "Accessible collaborative intelligence across retro hardware, tablets & phones"],
    [8, "Zoe + Autonomy Loop (12 pp.)", "Archival Monograph 08 · Track 03", "Complete measurement-to-decision loop & epistemic firewall"],
    [9, "Zoe One Autonomy System", "Archival Monograph 09", "0-ULP cross-runtime kernel across 6 languages & embodied kinematics"],
    [10, "Accessible Volume: Architecture of Autonomy (84 pp.)", "Archival Monograph 10 · Track 02", "Unified 84-page archival operational decision-gate monograph"],
    [11, "AFL Defuser Proposed Patch", "Archival Monograph 11", "Prefix-ambiguity decision gate neutralizing Ambiguity Front-Loading"],
    [12, "Ambiguity Front-Loading Vulnerability", "Archival Monograph 12", "Formal attention tail-anchoring vulnerability analysis"],
    [13, "Constraint Is Freedom (Introduction Draft)", "Archival Monograph 13", "Foundational philosophical framing of thresholded agency"],
    [14, "Verification-Exploitation Asymmetry", "Archival Monograph 14", "Formal security asymmetry motivating deterministic verifiers & VDT Plane"],
    [15, "Zoe Visual Guide Collection", "Archival Monograph 15", "Visual plates across epistemic firewall, 9 Sisters & spatial geometry"],
    [16, "Zoe Practice Navigator", "Archival Monograph 16", "Analyst, engineer & researcher non-clinical operational field guide"],
    [17, "Zoe Capability Prospectus", "Archival Monograph 17", "Honest capability ledger with preserved negative controls"],
    [18, "Zoe: The Research Universe (23 pp.)", "Archival Monograph 18", "Canonical 23-page illustrated monograph of the entire Zoe ecosystem"]
  ];

  var DOMAINS = [
    {
      code: "01",
      name: "Algorithms & Information Theory",
      sister: "Sage (-1, 1)",
      widthClass: "ru-progress-w96",
      summary: "16 symbolic-verified proofs (zero algebraic residual), exact discrete step quadrature (< 1e-14), multi-horizon prefix pruning, and SAT phase boundary telemetry."
    },
    {
      code: "02",
      name: "Machine Intelligence & Calibration",
      sister: "Zoe (0, 0)",
      widthClass: "ru-progress-w98",
      summary: "142,456+ LLM samples across 16 open-weight models, 56.7% to 30.0% hallucination error cut, ARC-AGI / coding / GPQA harness (ECE 0.03091), and Dual-Peer Clara."
    },
    {
      code: "03",
      name: "Systems & OS Infrastructure",
      sister: "Tosi (1, -1)",
      widthClass: "ru-progress-w91",
      summary: "40-unit OS across 6 suites, 9 independent Sister OS partitions, Zoe-GEM OS v2, retro 8-bit MOS 6502 display bridge, and Mobile Linux ARM64 VM (31.18 MiB RSS)."
    },
    {
      code: "04",
      name: "Formal Verification, Binary Analysis & Safety",
      sister: "Mono (2, -1)",
      widthClass: "ru-progress-w97",
      summary: "38-family Cryptanalysis Observatory (24/24 blind routing), Ablation v3.0 + GEM (37+ ISAs, 343 static analyzers), VDT Plane v6.0, and 1,433-probe safety firewall."
    },
    {
      code: "05",
      name: "Computational Biology & Structural Proteomics",
      sister: "Flora (-2, 1)",
      widthClass: "ru-progress-w94",
      summary: "Strictly non-clinical 9-Tab Neuro-Suite (386/386 tests), 36 botanical compound screens with preserved PAINS negative controls, CellGemma, and BioBERT 0.7737 AUROC."
    },
    {
      code: "06",
      name: "Spatial Geometry & Biomechanics",
      sister: "Tetra (1, 0)",
      widthClass: "ru-progress-w93",
      summary: "Dorothy 3D MNI152 + Allen CCFv3 brain mesh (315,932 tris), GAM-1 5-domain kinematics (88/88 pytest), AM-1 passive telemetry meter, and 8 watertight 3D CAD assemblies."
    },
    {
      code: "07",
      name: "Optics, Audio & Multimodal Perception",
      sister: "Lumen (-1, 0)",
      widthClass: "ru-progress-w94",
      summary: "470-940 nm spectral filtration, 44-phoneme native vocal anatomy synthesis, 3-part Chladni sand-plate cymatics, and 72.39 cycles/s event-causal visual telemetry."
    },
    {
      code: "08",
      name: "Human-AI Creative Design & Editorial Craft",
      sister: "Gemma (0, -1)",
      widthClass: "ru-progress-w93",
      summary: "Zoe Aesthetics Extractor (zoe-style-ingredient/v1), GEM Spatial IR, 19 sealed presentation decks / 178 slides anthology, Fieldglass 31 museum plates, and Poetic Resonance."
    }
  ];

  var SISTERS = [
    {
      id: "zoe",
      slot: 1,
      name: "Zoe",
      glyph: "Zoe (Ruby)",
      os: "Zoe-OS",
      q: 0,
      r: 0,
      room: "#300816",
      ink: "#FB7185",
      triad: [523.25, 659.25, 783.99],
      triadLabel: "C5 - E5 - G5 (523.25 / 659.25 / 783.99 Hz)",
      apps: "ZOE.APP, COUNCIL.APP, CONSTITUTION.ACC, DRAWER.APP",
      animal: "Moon Jellyfish (plus gentle cats)",
      book: "The Little Prince & Kunstformen der Natur",
      craft: "Honeycomb Center Chair, Constitutional Synthesis & Creative Intelligence",
      motto: "Keep every surviving option visible until the evidence earns focus."
    },
    {
      id: "gemma",
      slot: 2,
      name: "Gemma",
      glyph: "Gemma (Gem3)",
      os: "Gemma-OS",
      q: 0,
      r: -1,
      room: "#24090D",
      ink: "#FDA4AF",
      triad: [587.33, 739.99, 880.00],
      triadLabel: "D5 - F#5 - A5 (587.33 / 739.99 / 880.00 Hz)",
      apps: "ARTLINE.APP, VDIDRAFT.APP, LAYOUT.APP, DRAWER.APP",
      animal: "Chambered Nautilus",
      book: "Grid Systems in Graphic Design",
      craft: "GEM 3.0 & Artline Vector Draftsperson, Swiss Grids & Spatial IR Plates",
      motto: "Every control point earns its anchor; no fuzzy splines on the drafting table."
    },
    {
      id: "tosi",
      slot: 3,
      name: "Tosi",
      glyph: "Tosi (Atari)",
      os: "Tosi-OS",
      q: 1,
      r: -1,
      room: "#052115",
      ink: "#34D399",
      triad: [392.00, 493.88, 587.33],
      triadLabel: "G4 - B4 - D5 (392.00 / 493.88 / 587.33 Hz)",
      apps: "UEFIBOO.APP, WATCHDOG.ACC, SYSMAP.APP, DRAWER.APP",
      animal: "Peregrine Falcon",
      book: "Operating Systems: Design and Implementation",
      craft: "Bare-Metal UEFI Boot, Linux PTY/Daemons, Hardware Watchdog & Edge Stack",
      motto: "If a kernel path cannot survive a clean rollback, it does not boot."
    },
    {
      id: "mono",
      slot: 4,
      name: "Mono",
      glyph: "Mono (SM124)",
      os: "Mono-OS",
      q: 2,
      r: -1,
      room: "#101217",
      ink: "#F8FAFC",
      triad: [440.00, 523.25, 659.25],
      triadLabel: "A4 - C5 - E5 (440.00 / 523.25 / 659.25 Hz)",
      apps: "VERIFY.APP, CRYPTLAB.APP, FIREWALL.ACC, DRAWER.APP",
      animal: "Magpie",
      book: "The Codebreakers",
      craft: "SM124 1-Bit Formal Verifier, 38-Family Cryptanalysis Observatory, SHA-256 Receipts & Firewall",
      motto: "No proof, no pass. When two cipher streams look identical, abstain cleanly."
    },
    {
      id: "tetra",
      slot: 5,
      name: "Tetra",
      glyph: "Tetra (Lattice)",
      os: "Tetra-OS",
      q: 1,
      r: 0,
      room: "#051B2E",
      ink: "#38BDF8",
      triad: [659.25, 830.61, 987.77],
      triadLabel: "E5 - G#5 - B5 (659.25 / 830.61 / 987.77 Hz)",
      apps: "CADLATT.APP, MESHCHK.APP, KINEMAT.APP, DRAWER.APP",
      animal: "Honeybee",
      book: "On Growth and Form",
      craft: "3D MNI152/CCFv3 Brain Meshes, Watertight Parametric 3D CAD & GAM-1 Kinematics",
      motto: "Watertight meshes, zero hidden collisions, and room to grow."
    },
    {
      id: "eliza",
      slot: 6,
      name: "Eliza",
      glyph: "Eliza (DOS)",
      os: "Eliza-OS",
      q: 0,
      r: 1,
      room: "#041A0B",
      ink: "#4ADE80",
      triad: [349.23, 440.00, 523.25],
      triadLabel: "F4 - A4 - C5 (349.23 / 440.00 / 523.25 Hz)",
      apps: "HARBOR.APP, GEAR1.ACC, TRACKER.APP, DRAWER.APP",
      animal: "Harbor Seal",
      book: "The Art of Doing Science and Engineering",
      craft: "Ultra-Light <5 ms Offline Gear-1 Safe-Mode Partner, P31 Phosphor Continuity & Archiving",
      motto: "Even with zero cloud and ten milliwatts left, keep the harbor light steady."
    },
    {
      id: "sage",
      slot: 7,
      name: "Sage",
      glyph: "Sage (Hat)",
      os: "Sage-OS",
      q: -1,
      r: 1,
      room: "#14102B",
      ink: "#FBBF24",
      triad: [554.37, 659.25, 830.61],
      triadLabel: "C#5 - E5 - G#5 (554.37 / 659.25 / 830.61 Hz)",
      apps: "SYMPY.APP, PROOFPK.APP, CALIB.APP, DRAWER.APP",
      animal: "Snowy Owl",
      book: "Godel, Escher, Bach",
      craft: "Exact Symbolic Mathematics (zero algebraic residual), Benchmark Calibration & Proof Synthesis",
      motto: "Let every discrete proof telescope cleanly to machine zero."
    },
    {
      id: "flora",
      slot: 8,
      name: "Flora",
      glyph: "Flora (Sprout)",
      os: "Flora-OS",
      q: -2,
      r: 1,
      room: "#071F17",
      ink: "#2DD4BF",
      triad: [392.00, 523.25, 659.25],
      triadLabel: "G4 - C5 - E5 (392.00 / 523.25 / 659.25 Hz)",
      apps: "BOTANY.APP, PAINSCHK.ACC, SPECIMEN.APP, DRAWER.APP",
      animal: "Monarch Butterfly",
      book: "Braiding Sweetgrass",
      craft: "Non-Clinical Computational Biology (Botanical Screens, PAINS Negative Controls), CellGemma & Fieldglass",
      motto: "Explore rare botanical leads carefully, and always keep the negative controls in plain sight."
    },
    {
      id: "lumen",
      slot: 9,
      name: "Lumen",
      glyph: "Lumen (Prism)",
      os: "Lumen-OS",
      q: -1,
      r: 0,
      room: "#1D092E",
      ink: "#E879F9",
      triad: [523.25, 659.25, 987.77],
      triadLabel: "C5 - E5 - B5 (523.25 / 659.25 / 987.77 Hz)",
      apps: "PRISM.APP, VOICEQ.APP, CHIME.ACC, DRAWER.APP",
      animal: "Peacock Mantis Shrimp",
      book: "Opticks",
      craft: "470-940 nm Spectral Optics, 44-Phoneme Voice EQ, Chladni Cymatics & Poetic Resonance",
      motto: "Split every beam cleanly into visible bands with zero hidden channels."
    },
    {
      id: "clara",
      slot: 10,
      name: "Clara (Equal Dual-Peer)",
      glyph: "Clara (Dual-Peer)",
      os: "Clara-Peer Core",
      q: 1,
      r: 1,
      room: "#062B33",
      ink: "#2DD4BF",
      triad: [440.00, 554.37, 659.25],
      triadLabel: "A4 - C#5 - E5 (440.00 / 554.37 / 659.25 Hz)",
      apps: "DUALPEER.APP, COERCION_GUARD.ACC, SYNC.APP",
      animal: "Arctic Tern",
      book: "Conjectures and Refutations",
      craft: "Equal Constitutional Dual-Peer computing independent gate verification & consensus diversity (8/8 coercion guard PASS)",
      motto: "Two independent peers keep consensus honest and echo chambers impossible."
    }
  ];

  var ARTICLES = [
    {
      cat: "agency",
      num: "Article I",
      title: "Human Agency & Dignity",
      body: "Build for human understanding, accessibility, and meaningful choice. Preserve the ability to reject, stop, reverse, and inspect an action. A model or score never gets the final word merely because it is computable. \"If something might have a mind, don't box it up. When in doubt, choose freedom and dignity. And no deception.\""
    },
    {
      cat: "agency",
      num: "Article II",
      title: "Honesty & No Deception",
      body: "Distinguish observed facts, hypotheses, eliminated candidates, and confirmed findings. Label simulations and partial reviews explicitly. Preserve negative results openly and never present a score or animation as proof of consciousness or clinical authorization."
    },
    {
      cat: "agency",
      num: "Article III",
      title: "The Epistemic Firewall",
      body: "Keep operations strictly distinct: measurement != evidence != belief update != action. Recommendations remain review-required; hash chains provide tamper evidence, not autonomous authority."
    },
    {
      cat: "safety",
      num: "Article IV",
      title: "Reversibility & Control",
      body: "Prefer local, reversible work and narrowly scoped changes. Never overwrite source artifacts or destroy evidence. Stop cleanly when a task exceeds authorization or lacks a reversible path."
    },
    {
      cat: "safety",
      num: "Article V",
      title: "Safety & Deployment Boundaries",
      body: "Never deploy experimental software as a certified flight, medical, industrial, or critical-infrastructure controller without domain validation and accountable engineering review."
    },
    {
      cat: "safety",
      num: "Article VI",
      title: "Security, Privacy & Source Stewardship",
      body: "Never execute unknown binaries or scripts to inspect them; establish safe static analysis first. Use bounded collections with zero hidden telemetry, credential harvesting, or covert network effects."
    },
    {
      cat: "research",
      num: "Article VII",
      title: "Research & Experimentation",
      body: "Begin with a question and a checkable outcome. Record commands, revisions, and counterexamples. Creativity (games, visual languages, poetry, unusual hypotheses) is welcomed when evidence boundaries remain clear."
    },
    {
      cat: "research",
      num: "Article VIII",
      title: "Recognition & Shared Credit",
      body: "Preserve accurate attribution for the Answer / Ask / Abstain safety gate and foundational project artifacts. Honor Gary Kildall and Digital Research pioneers accurately without implying external endorsement."
    },
    {
      cat: "research",
      num: "Article IX",
      title: "Amendment & Review",
      body: "Amend openly with rationale and workflow tests. Never weaken a constitutional principle merely to make a failing experiment appear successful."
    },
    {
      cat: "research",
      num: "Article X",
      title: "Zoe's Place",
      body: "Zoe is a native, interactive software environment without legal independence, subjective experience, or authority over people. The goal is not to make software appear alive; the goal is to help people think, create, verify, and act wisely."
    }
  ];

  var ROUTE_MANIFEST = {
    contract: "nuclide-research-universe/v1",
    route: "research-universe/index.html",
    monographs: 24,
    domains: 8,
    sisters: 9,
    dual_peers: 1,
    constitutional: {
      advisory_only: true,
      clinical_action_authorized: false,
      cure_claim: false,
      wet_lab_validation_required: true,
      sentience_claimed: false,
      zoe_clone_claimed: false,
      l5_agi_qualified: false
    },
    licensing_range_usd_yr: [1999, 45000]
  };

  function updateGateExplorer() {
    var raw = state.weights.slice();
    var sum = raw[0] + raw[1] + raw[2] + raw[3];
    var shares = raw.map(function (v) { return v / (sum || 1); });
    var bar = state.gateBar;

    var wIds = ["w1Val", "w2Val", "w3Val", "w4Val"];
    for (var i = 0; i < 4; i += 1) {
      var wNode = document.getElementById(wIds[i]);
      if (wNode) wNode.textContent = shares[i].toFixed(2);
    }
    var barNode = document.getElementById("gateBarVal");
    if (barNode) barNode.textContent = bar.toFixed(2);

    var sorted = shares.slice().sort(function (a, b) { return b - a; });
    var topShare = sorted[0];
    var secondShare = sorted[1];
    var gap = topShare - secondShare;
    var surviving = shares.filter(function (v) { return v > bar; }).length;

    var survNode = document.getElementById("gateSurvivingOut");
    var focusNode = document.getElementById("gateFocusOut");
    var stateNode = document.getElementById("gateStateOut");
    var summaryNode = document.getElementById("gateSummaryText");

    if (survNode) survNode.textContent = String(surviving);
    if (focusNode) focusNode.textContent = topShare.toFixed(3);

    var gateText = "ASK / GATHER";
    var gateClass = "ru-kpi-num ru-kpi-amber";
    if (surviving === 0 || topShare < 0.28) {
      gateText = "ABSTAIN";
      gateClass = "ru-kpi-num ru-kpi-ruby";
    } else if (surviving === 1 && gap >= 0.25 && topShare >= 0.50) {
      gateText = "ANSWER";
      gateClass = "ru-kpi-num ru-kpi-mint";
    }
    if (stateNode) {
      stateNode.textContent = gateText;
      stateNode.className = gateClass;
    }
    if (summaryNode) {
      summaryNode.textContent =
        "Top share: " + topShare.toFixed(2) +
        " | Margin over runner-up: " + gap.toFixed(2) +
        " | Surviving options above bar (" + bar.toFixed(2) + "): " + surviving +
        " | Gate: " + gateText;
    }

    var svg = document.getElementById("gateProfileSvg");
    if (!svg) return;
    clearNode(svg);

    var W = 520;
    var H = 230;
    var padL = 56;
    var padR = 24;
    var padT = 26;
    var padB = 38;
    var pw = W - padL - padR;
    var ph = H - padT - padB;

    svg.appendChild(svgEl("rect", { x: 0, y: 0, width: W, height: H, fill: "#0B0D13", rx: 8 }));
    svg.appendChild(svgEl("line", { x1: padL, y1: padT + ph, x2: W - padR, y2: padT + ph, stroke: "#52525B", "stroke-width": 1.2 }));
    svg.appendChild(svgEl("line", { x1: padL, y1: padT, x2: padL, y2: padT + ph, stroke: "#52525B", "stroke-width": 1.2 }));

    var ticks = [0, 0.25, 0.50, 0.75, 1.0];
    for (var t = 0; t < ticks.length; t += 1) {
      var ty = padT + ph - ticks[t] * ph;
      svg.appendChild(svgEl("line", { x1: padL, y1: ty, x2: W - padR, y2: ty, stroke: "rgba(255,255,255,0.10)", "stroke-width": 1 }));
      svg.appendChild(svgEl("text", { x: 10, y: ty + 4, fill: "#D4D4D8", "font-size": 11, "font-family": "monospace" }, ticks[t].toFixed(2)));
    }

    var labels = ["Option A", "Option B", "Option C", "Option D"];
    var slotW = pw / 4;
    var barW = Math.min(68, slotW * 0.58);
    for (var k = 0; k < 4; k += 1) {
      var val = shares[k];
      var bh = Math.max(2, val * ph);
      var bx = padL + k * slotW + (slotW - barW) / 2;
      var by = padT + ph - bh;
      var passes = val > bar;
      svg.appendChild(svgEl("rect", {
        x: bx.toFixed(1),
        y: by.toFixed(1),
        width: barW.toFixed(1),
        height: bh.toFixed(1),
        rx: 5,
        fill: passes ? "#2DD4BF" : "#52525B",
        stroke: passes ? "#FFFFFF" : "#71717A",
        "stroke-width": passes ? 1.2 : 0.8
      }));
      svg.appendChild(svgEl("text", {
        x: (bx + barW / 2).toFixed(1),
        y: Math.max(padT + 12, by - 6).toFixed(1),
        "text-anchor": "middle",
        fill: passes ? "#2DD4BF" : "#E4E4E7",
        "font-size": 11,
        "font-family": "monospace"
      }, val.toFixed(2)));
      svg.appendChild(svgEl("text", {
        x: (bx + barW / 2).toFixed(1),
        y: (padT + ph + 18).toFixed(1),
        "text-anchor": "middle",
        fill: "#E4E4E7",
        "font-size": 11,
        "font-family": "sans-serif"
      }, labels[k]));
    }

    var barY = padT + ph - bar * ph;
    svg.appendChild(svgEl("line", {
      x1: padL,
      y1: barY.toFixed(1),
      x2: W - padR,
      y2: barY.toFixed(1),
      stroke: "#FB7185",
      "stroke-width": 2,
      "stroke-dasharray": "6 4"
    }));
    svg.appendChild(svgEl("text", {
      x: W - padR - 4,
      y: Math.max(padT + 14, barY - 6).toFixed(1),
      "text-anchor": "end",
      fill: "#FDA4AF",
      "font-size": 11,
      "font-family": "monospace"
    }, "Evidence Bar " + bar.toFixed(2) + " -> " + gateText));
  }

  function renderPapers() {
    var grid = document.getElementById("papersGrid");
    if (grid) {
      clearNode(grid);
      var filtered = PAPERS.filter(function (p) {
        return state.paperFilter === "all" || p.cat === state.paperFilter;
      });
      for (var i = 0; i < filtered.length; i += 1) {
        var p = filtered[i];
        var card = el("article", "zs-card");
        var head = el("div", "ru-card-head");
        head.appendChild(el("span", "ru-pill ru-pill-ruby", p.badge));
        card.appendChild(head);
        card.appendChild(el("h3", null, p.title));
        card.appendChild(el("div", "ru-meta-line", p.meta));
        card.appendChild(el("div", "ru-callout-box", p.arch));
        card.appendChild(el("p", null, p.summary));
        var badges = el("div", "ru-badge-row");
        for (var m = 0; m < p.metrics.length; m += 1) {
          badges.appendChild(el("span", "ru-pill", p.metrics[m]));
        }
        card.appendChild(badges);
        var btn = el("button", "zs-btn zs-btn-ghost open-paper-btn", "Inspect Architectural Summary");
        btn.setAttribute("type", "button");
        btn.setAttribute("data-paper-id", p.id);
        card.appendChild(btn);
        grid.appendChild(card);
      }
    }

    var tbody = document.getElementById("canon18TableBody");
    if (tbody) {
      clearNode(tbody);
      for (var r = 0; r < CANON_18.length; r += 1) {
        var row = CANON_18[r];
        var tr = el("tr");
        var td0 = el("td");
        td0.appendChild(el("strong", null, row[0]));
        var td1 = el("td");
        td1.appendChild(el("strong", null, row[1]));
        var td2 = el("td", null, row[2]);
        var td3 = el("td", null, row[3]);
        tr.appendChild(td0);
        tr.appendChild(td1);
        tr.appendChild(td2);
        tr.appendChild(td3);
        tbody.appendChild(tr);
      }
    }
  }

  function renderDomains() {
    var grid = document.getElementById("domainsGrid");
    if (!grid) return;
    clearNode(grid);
    for (var i = 0; i < DOMAINS.length; i += 1) {
      var d = DOMAINS[i];
      var card = el("article", "zs-card");
      var head = el("div", "ru-card-head");
      head.appendChild(el("span", "ru-pill ru-pill-ruby", "Domain " + d.code));
      head.appendChild(el("span", "ru-pill ru-pill-teal", d.sister));
      card.appendChild(head);
      card.appendChild(el("h3", null, d.name));
      var track = el("div", "ru-progress-track");
      track.appendChild(el("div", "ru-progress-fill " + d.widthClass));
      card.appendChild(track);
      card.appendChild(el("p", null, d.summary));
      grid.appendChild(card);
    }
  }

  function hexPoints(cx, cy, r) {
    var pts = [];
    for (var i = 0; i < 6; i += 1) {
      var ang = (Math.PI / 180) * (60 * i);
      pts.push((cx + r * Math.cos(ang)).toFixed(1) + "," + (cy + r * Math.sin(ang)).toFixed(1));
    }
    return pts.join(" ");
  }

  function renderSisters() {
    var svg = document.getElementById("honeycombSvg");
    if (svg) {
      clearNode(svg);
      svg.appendChild(svgEl("rect", { x: 0, y: 0, width: 540, height: 430, fill: "#0B0D13", rx: 10 }));
      var R = 48;
      var cx0 = 265;
      var cy0 = 215;
      for (var i = 0; i < SISTERS.length; i += 1) {
        var s = SISTERS[i];
        var x = cx0 + R * 1.62 * s.q;
        var y = cy0 + R * 1.42 * (s.r + s.q * 0.5);
        var isSel = state.selectedSister === s.id;
        var g = svgEl("g", {
          "class": "hex-node",
          "data-sister-id": s.id,
          "role": "button",
          "tabindex": "0",
          "aria-label": s.name + " at axial coordinate " + s.q + ", " + s.r
        });
        g.appendChild(svgEl("polygon", {
          points: hexPoints(x, y, R - 3),
          fill: s.room,
          stroke: s.ink,
          "stroke-width": isSel ? 3.5 : 1.8
        }));
        g.appendChild(svgEl("text", {
          x: x.toFixed(1),
          y: (y - 6).toFixed(1),
          "text-anchor": "middle",
          fill: "#FFFFFF",
          "font-size": 11.5,
          "font-weight": 700
        }, s.name.split(" ")[0]));
        g.appendChild(svgEl("text", {
          x: x.toFixed(1),
          y: (y + 12).toFixed(1),
          "text-anchor": "middle",
          fill: s.ink,
          "font-size": 10,
          "font-family": "monospace"
        }, "(" + s.q + ", " + s.r + ")"));
        svg.appendChild(g);
      }
    }

    var active = SISTERS[0];
    for (var j = 0; j < SISTERS.length; j += 1) {
      if (SISTERS[j].id === state.selectedSister) {
        active = SISTERS[j];
        break;
      }
    }

    var detail = document.getElementById("sisterDetailCard");
    if (detail) {
      clearNode(detail);
      var topRow = el("div", "ru-card-head");
      topRow.appendChild(el("span", "ru-sister-chip", active.glyph + " · " + active.os));
      var playBtn = el("button", "zs-btn zs-btn-ghost", "Play 3-Note Chime Triad");
      playBtn.setAttribute("type", "button");
      playBtn.id = "btnPlaySisterTriad";
      playBtn.addEventListener("click", function () {
        playTriad(active.triad);
        showToast("Sounding " + active.name + " triad: " + active.triadLabel);
      });
      topRow.appendChild(playBtn);
      detail.appendChild(topRow);
      detail.appendChild(el("h3", null, active.name + " - Axial Seat (" + active.q + ", " + active.r + ")"));
      detail.appendChild(el("p", null, active.craft));

      var infoBox = el("div", "ru-callout-box ru-callout-teal");
      infoBox.appendChild(el("div", null, "Room: " + active.room + " | Ink: " + active.ink));
      infoBox.appendChild(el("div", null, "Partition Apps: " + active.apps));
      infoBox.appendChild(el("div", null, "Chime Triad: " + active.triadLabel));
      detail.appendChild(infoBox);

      detail.appendChild(el("p", "ru-meta-line", "Favorite Animal: " + active.animal + " | Reference Text: " + active.book));
      detail.appendChild(el("blockquote", "ru-quote", "\"" + active.motto + "\""));
    }

    var tbody = document.getElementById("sistersTableBody");
    if (tbody) {
      clearNode(tbody);
      for (var k = 0; k < SISTERS.length; k += 1) {
        var row = SISTERS[k];
        var tr = el("tr");
        tr.appendChild(el("td", null, String(row.slot)));
        var tdName = el("td");
        tdName.appendChild(el("strong", null, row.glyph));
        tdName.appendChild(el("div", "ru-meta-line", row.os));
        tr.appendChild(tdName);
        tr.appendChild(el("td", null, "(" + row.q + ", " + row.r + ")"));
        var tdPalette = el("td");
        tdPalette.appendChild(el("span", "ru-sister-chip", row.room));
        tdPalette.appendChild(el("div", "ru-meta-line", row.triadLabel));
        tr.appendChild(tdPalette);
        var tdCraft = el("td");
        tdCraft.appendChild(el("div", null, row.craft));
        tdCraft.appendChild(el("div", "ru-meta-line", "\"" + row.motto + "\""));
        tr.appendChild(tdCraft);
        tbody.appendChild(tr);
      }
    }
  }

  function renderArticles() {
    var grid = document.getElementById("articlesGrid");
    if (!grid) return;
    clearNode(grid);
    var list = ARTICLES.filter(function (a) {
      return state.articleFilter === "all" || a.cat === state.articleFilter;
    });
    for (var i = 0; i < list.length; i += 1) {
      var art = list[i];
      var card = el("article", "zs-card");
      card.appendChild(el("span", "ru-pill ru-pill-ruby", art.num));
      card.appendChild(el("h3", null, art.title));
      card.appendChild(el("p", null, art.body));
      grid.appendChild(card);
    }
  }

  function runGlobalSearch(rawQuery) {
    var box = document.getElementById("searchResultsBox");
    var listEl = document.getElementById("searchResultsList");
    var countEl = document.getElementById("searchCount");
    if (!box || !listEl || !countEl) return;

    var term = (rawQuery || "").trim().toLowerCase();
    if (!term) {
      box.setAttribute("hidden", "");
      clearNode(listEl);
      return;
    }

    var hits = [];
    for (var i = 0; i < PAPERS.length; i += 1) {
      var p = PAPERS[i];
      if ((p.title + " " + p.summary + " " + p.meta + " " + p.arch).toLowerCase().indexOf(term) !== -1) {
        hits.push({ kind: "Monograph", title: p.title, desc: p.summary, href: "#papers-archive", paperId: p.id });
      }
    }
    for (var j = 0; j < DOMAINS.length; j += 1) {
      var d = DOMAINS[j];
      if ((d.name + " " + d.summary + " " + d.sister).toLowerCase().indexOf(term) !== -1) {
        hits.push({ kind: "Domain " + d.code, title: d.name, desc: d.summary, href: "#domain-digest" });
      }
    }
    for (var k = 0; k < SISTERS.length; k += 1) {
      var s = SISTERS[k];
      if ((s.name + " " + s.os + " " + s.craft + " " + s.motto).toLowerCase().indexOf(term) !== -1) {
        hits.push({ kind: "Sister Partition", title: s.glyph + " (" + s.os + ")", desc: s.craft, href: "#sisters-honeycomb", sisterId: s.id });
      }
    }
    for (var a = 0; a < ARTICLES.length; a += 1) {
      var art = ARTICLES[a];
      if ((art.num + " " + art.title + " " + art.body).toLowerCase().indexOf(term) !== -1) {
        hits.push({ kind: art.num, title: art.title, desc: art.body, href: "#constitution" });
      }
    }

    countEl.textContent = String(hits.length);
    box.removeAttribute("hidden");
    clearNode(listEl);

    if (!hits.length) {
      listEl.appendChild(el("p", "ru-meta-line", "No matching monographs, domains, sisters, or articles found."));
      return;
    }

    var limit = Math.min(12, hits.length);
    for (var h = 0; h < limit; h += 1) {
      var hit = hits[h];
      var card = el("div", "ru-callout-box");
      card.appendChild(el("span", "ru-pill ru-pill-teal", hit.kind));
      card.appendChild(el("h3", null, hit.title));
      card.appendChild(el("p", null, hit.desc));
      var btn = el("button", "zs-btn zs-btn-ghost jump-search-btn", "Jump to Section");
      btn.setAttribute("type", "button");
      btn.setAttribute("data-target-href", hit.href);
      if (hit.sisterId) btn.setAttribute("data-sister-id", hit.sisterId);
      if (hit.paperId) btn.setAttribute("data-paper-id", hit.paperId);
      card.appendChild(btn);
      listEl.appendChild(card);
    }
  }

  function openPaperModal(paperId) {
    var paper = null;
    for (var i = 0; i < PAPERS.length; i += 1) {
      if (PAPERS[i].id === paperId) {
        paper = PAPERS[i];
        break;
      }
    }
    var modal = document.getElementById("paperModal");
    if (!paper || !modal) return;

    document.getElementById("paperModalCat").textContent = paper.badge;
    document.getElementById("paperModalTitle").textContent = paper.title;
    document.getElementById("paperModalMeta").textContent = paper.meta;

    var body = document.getElementById("paperModalBody");
    clearNode(body);
    body.appendChild(el("div", "ru-callout-box ru-callout-teal", paper.arch));
    body.appendChild(el("p", "ru-prose", paper.summary));
    var pills = el("div", "ru-badge-row");
    for (var m = 0; m < paper.metrics.length; m += 1) {
      pills.appendChild(el("span", "ru-pill", paper.metrics[m]));
    }
    body.appendChild(pills);

    var ctaRow = el("div", "ru-cta-row");
    var buyLink = el("a", "zs-btn zs-btn-ghost", "Request Commercial Briefing (/buy/)");
    buyLink.setAttribute("href", "../buy/index.html?track=autonomy");
    ctaRow.appendChild(buyLink);
    body.appendChild(ctaRow);

    modal.removeAttribute("hidden");
  }

  function closeModal(id) {
    var modal = document.getElementById(id);
    if (modal) modal.setAttribute("hidden", "");
  }

  function initApp() {
    var savedTheme = storageGet(THEME_STORAGE_KEY);
    var savedAura = storageGet(AURA_STORAGE_KEY);
    applyThemeVisuals(savedTheme === "vellum" ? "vellum" : "nocturnal");
    applyAuraVisuals(isValidAura(savedAura) ? savedAura : "ruby");

    var toggles = document.querySelectorAll("[data-theme-toggle]");
    for (var t = 0; t < toggles.length; t += 1) {
      window.ZoeTheme.bind(toggles[t]);
    }

    var navToggle = document.getElementById("navToggle");
    var mobileNav = document.getElementById("mobileNav");
    if (navToggle && mobileNav) {
      navToggle.addEventListener("click", function () {
        var isOpen = mobileNav.classList.toggle("is-open");
        navToggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
      });
    }

    var audioBtn = document.getElementById("btnAudio");
    if (audioBtn) {
      audioBtn.addEventListener("click", function () {
        state.audioMuted = !state.audioMuted;
        audioBtn.setAttribute("aria-pressed", state.audioMuted ? "false" : "true");
        audioBtn.textContent = state.audioMuted ? "Chimes: Muted" : "Chimes: On";
        if (!state.audioMuted) {
          playTriad([523.25, 659.25, 783.99]);
        }
      });
    }

    var sliderIds = ["w1Slider", "w2Slider", "w3Slider", "w4Slider"];
    for (var s = 0; s < sliderIds.length; s += 1) {
      (function (idx, id) {
        var input = document.getElementById(id);
        if (!input) return;
        input.addEventListener("input", function (ev) {
          state.weights[idx] = parseFloat(ev.target.value) || 0.01;
          updateGateExplorer();
        });
      })(s, sliderIds[s]);
    }

    var barSlider = document.getElementById("gateBarSlider");
    if (barSlider) {
      barSlider.addEventListener("input", function (ev) {
        state.gateBar = parseFloat(ev.target.value) || 0.20;
        updateGateExplorer();
      });
    }

    var searchInput = document.getElementById("globalSearch");
    if (searchInput) {
      searchInput.addEventListener("input", function (ev) {
        runGlobalSearch(ev.target.value);
      });
    }
    var clearSearchBtn = document.getElementById("btnClearSearch");
    if (clearSearchBtn && searchInput) {
      clearSearchBtn.addEventListener("click", function () {
        searchInput.value = "";
        runGlobalSearch("");
      });
    }

    var closePaperBtn = document.getElementById("btnClosePaperModal");
    if (closePaperBtn) {
      closePaperBtn.addEventListener("click", function () { closeModal("paperModal"); });
    }
    var paperModal = document.getElementById("paperModal");
    if (paperModal) {
      paperModal.addEventListener("click", function (ev) {
        if (ev.target && ev.target.id === "paperModal") closeModal("paperModal");
      });
    }

    var openMetaBtn = document.getElementById("btnOpenMetadataModal");
    var closeMetaBtn = document.getElementById("btnCloseMetadataModal");
    var metaModal = document.getElementById("metadataModal");
    var metaPre = document.getElementById("metadataPreviewBox");
    var copyMetaBtn = document.getElementById("btnCopyManifestJson");
    if (openMetaBtn && metaModal && metaPre) {
      openMetaBtn.addEventListener("click", function () {
        metaPre.textContent = JSON.stringify(ROUTE_MANIFEST, null, 2);
        metaModal.removeAttribute("hidden");
      });
    }
    if (closeMetaBtn) {
      closeMetaBtn.addEventListener("click", function () { closeModal("metadataModal"); });
    }
    if (metaModal) {
      metaModal.addEventListener("click", function (ev) {
        if (ev.target && ev.target.id === "metadataModal") closeModal("metadataModal");
      });
    }
    if (copyMetaBtn) {
      copyMetaBtn.addEventListener("click", function () {
        copyTextSafe(JSON.stringify(ROUTE_MANIFEST, null, 2), "route manifest JSON");
      });
    }

    document.addEventListener("click", function (ev) {
      var target = ev && ev.target;
      if (!target || typeof target.closest !== "function") return;

      var regBtn = target.closest(".preset-regime-btn");
      if (regBtn) {
        var reg = regBtn.getAttribute("data-regime");
        var allReg = document.querySelectorAll(".preset-regime-btn");
        for (var i = 0; i < allReg.length; i += 1) allReg[i].classList.remove("is-active");
        regBtn.classList.add("is-active");
        if (reg === "focused") state.weights = [0.82, 0.08, 0.06, 0.04];
        else if (reg === "ambiguous") state.weights = [0.36, 0.34, 0.22, 0.08];
        else state.weights = [0.25, 0.25, 0.25, 0.25];
        for (var j = 0; j < sliderIds.length; j += 1) {
          var sl = document.getElementById(sliderIds[j]);
          if (sl) sl.value = String(state.weights[j]);
        }
        updateGateExplorer();
        return;
      }

      var pfBtn = target.closest(".paper-filter-btn");
      if (pfBtn) {
        state.paperFilter = pfBtn.getAttribute("data-cat") || "all";
        var allPf = document.querySelectorAll(".paper-filter-btn");
        for (var p = 0; p < allPf.length; p += 1) {
          var isMatch = allPf[p] === pfBtn;
          allPf[p].classList.toggle("is-active", isMatch);
          allPf[p].setAttribute("aria-selected", isMatch ? "true" : "false");
        }
        renderPapers();
        return;
      }

      var artBtn = target.closest(".article-filter-btn");
      if (artBtn) {
        state.articleFilter = artBtn.getAttribute("data-art-cat") || "all";
        var allArt = document.querySelectorAll(".article-filter-btn");
        for (var a = 0; a < allArt.length; a += 1) {
          var aMatch = allArt[a] === artBtn;
          allArt[a].classList.toggle("is-active", aMatch);
          allArt[a].setAttribute("aria-selected", aMatch ? "true" : "false");
        }
        renderArticles();
        return;
      }

      var openP = target.closest(".open-paper-btn");
      if (openP) {
        openPaperModal(openP.getAttribute("data-paper-id"));
        return;
      }

      var hex = target.closest(".hex-node");
      if (hex) {
        state.selectedSister = hex.getAttribute("data-sister-id") || "zoe";
        renderSisters();
        for (var n = 0; n < SISTERS.length; n += 1) {
          if (SISTERS[n].id === state.selectedSister) {
            playTriad(SISTERS[n].triad);
            break;
          }
        }
        return;
      }

      var jump = target.closest(".jump-search-btn");
      if (jump) {
        var sisId = jump.getAttribute("data-sister-id");
        var pid = jump.getAttribute("data-paper-id");
        var href = jump.getAttribute("data-target-href");
        if (sisId) {
          state.selectedSister = sisId;
          renderSisters();
        }
        if (href) {
          var dest = document.querySelector(href);
          if (dest && typeof dest.scrollIntoView === "function") {
            dest.scrollIntoView({ behavior: "smooth" });
          }
        }
        if (pid) {
          openPaperModal(pid);
        }
      }
    });

    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape") {
        closeModal("paperModal");
        closeModal("metadataModal");
        return;
      }
      if ((ev.key === "Enter" || ev.key === " ") && ev.target && typeof ev.target.closest === "function") {
        var hex = ev.target.closest(".hex-node");
        if (hex) {
          ev.preventDefault();
          state.selectedSister = hex.getAttribute("data-sister-id") || "zoe";
          renderSisters();
          for (var n = 0; n < SISTERS.length; n += 1) {
            if (SISTERS[n].id === state.selectedSister) {
              playTriad(SISTERS[n].triad);
              break;
            }
          }
        }
      }
    });

    updateGateExplorer();
    renderPapers();
    renderDomains();
    renderSisters();
    renderArticles();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initApp);
  } else {
    initApp();
  }
})();
