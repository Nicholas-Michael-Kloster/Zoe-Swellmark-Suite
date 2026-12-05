/* Ablation v3.0 + GEM  -  Sanitized Ground-Truth Portal Data (Zero External CDNs, Strict CSP) */
(function (global) {
  "use strict";
  global.ABLATION_V3_DATA = {
  "EXPLAIN_LENSES": {
    "plain": {
      "kicker": "PLAIN-ENGLISH DEFINITION · ZERO JARGON",
      "title": "Ablation is an X-ray machine for compiled software when no source code exists.",
      "body": "When routers, automotive ECUs, industrial controllers, phones, or enterprise servers ship, compilers strip away variable names, function names, and comments, leaving tens of megabytes of raw machine bytes. Passive disassemblers turn those bytes back into millions of lines of assembly and wait for human experts to read them manually. Ablation instead translates every unnamed function into a behavioral fingerprint across 11 BinFuse semantic categories, strips constant calls (.rodata) and standard library/compiler boilerplate (CellGemma Stage-0 subtraction + CFG min-cut), and lets one investigator ask: \"Show me where untrusted input flows into an unchecked memory copy\" (narrowing an 885-function firmware image down to 5-10 confirmed taint paths in ~35s) or \"Track attr_list_add_impl across 28 releases to pinpoint which builds carry which implementation variant.\""
    },
    "re": {
      "kicker": "UNDER THE HOOD · STAGE 2.5 SEMANTIC IR + TAINT-BEFORE-LIFT",
      "title": "An active reverse-engineering orchestration engine, not a passive disassembler.",
      "body": "Legacy suites parse an entire binary upfront into slow proprietary databases (.idb / .gpr) and decompile everything into brittle text. Ablation introduces two structural breakthroughs: (1) Stage 2.5 Behavioral Encoding -- after fast decoding across 37+ ISAs, it normalizes instructions into 11 BinFuse semantic opcode categories (so x86 mov, ARM64 ldr, and MIPS lw all become DATA_TRANSFER_OP) plus Markov transitions, with SemanticSearcher scaling to 19,000 functions in ~35s on CPU; and (2) Taint-Before-Lift -- SinkArgClassifier prunes provably constant RODATA_CONST sink calls, CellGemmaResidualAnalyzer subtracts 20-primitive Stage-0 CRT/libc/RTOS boilerplate with Cooper-Harvey-Kennedy dominators and Edmonds-Karp CFG min-cut, and 16+ ISA static taint tracking + Z3 PathSolver feasibility proves reachability BEFORE lifting only confirmed paths to pseudo-C."
    },
    "two-chamber": {
      "kicker": "TWO-CHAMBER DETERMINISTIC + BOUNDED ARCHITECTURE · ABLATION + GEM + ZOE",
      "title": "Deterministic machine proof in the Left Chamber, bounded honest AI in the Right Chamber.",
      "body": "Giving an AI agent raw binary access alone is unsafe: language models hallucinate pseudo-C on encrypted or stripped bytes and can be hijacked by hostile prompt-injection strings hidden inside firmware. Ablation v3.0 separates duties across two strict chambers: the Left Chamber (Ablation + GEM Graphics Environment Manager) is 100% deterministic, preserving SHA-256 BinaryContext state (<200 ms reload), Z3 PathSolver proofs, two-pass AST-validated custom Python modules (Alt+M FORGE), and inspectable 300-DPI Spatial IR (gem state -> gem begin -> gem emit). The Right Chamber (ZoeSafetyNet + BYO runtime) operates behind [UNTRUSTED_BINARY_CONTEXT] fencing, NFKD homoglyph normalization, ordered outbound DLP redaction, shell=False execution (external_actions=0), and the Answer / Ask / Abstain gate (abstaining cleanly when .text is encrypted rather than guessing)."
    },
    "origin": {
      "kicker": "ENGINEERING LINEAGE · FROM HEX ADAPTER DAGS TO V3.0",
      "title": "Four engineering eras from positional Adapter DAGs to Ablation v3.0 + GEM.",
      "body": "1) Adapter-DAG Spark: Started from building an explicit Directed Acyclic Graph (DAG) adapter language mapping positional hex and bitfield encodings onto machine-independent semantic operations. 2) Semantic Homology & Version Tracking: Built BinFuse 11-category behavioral embeddings + 3-stage VersionTracker (CFG structural filter, mnemonic 4-gram Jaccard, and 384-dim SemanticSearcher tiebreaker) validated across the 28-version attr_list_add_impl corpus (9.2.4 to 9.22.x) and Cisco PSIRT advisory tracking (CVE-2026-76420, 76412, 76413, 76447). 3) 69-Module L0-L7 Workbench: Expanded into a 9-stage feedback pipeline where verified Z3 and dynamic findings feed back into static corpus memory (func_id_db). 4) Ablation v3.0 + GEM & Safety Qualification: Scaled to 37+ ISAs, 343 static analyzers, ISO 26262 TCL3 (85.29% coverage gate, 21 Known-Anomaly catalogs), 32/32 MET standards controls, and fail-closed ZoeSafetyNet."
    }
  },
  "FUNNEL_STEPS": [
    {
      "id": "f1",
      "step": "LAYER 1 · .RODATA PRUNING",
      "title": "Layer 1: .rodata Constant Pruning",
      "metric": "885 funcs -> constant calls pruned",
      "short": ".rodata Pruning",
      "badge": "BinaryContext",
      "trace": "[Input] Stripped firmware ELF/PE/HEX (e.g., 885-function Fortinet firmware target)\n[BinaryContext] Parsed once -> SHA-256 cached in ~/.ablation/cache/ (<200 ms reload)\n[EntropyMapper] Flags packed/encrypted slices (H > 7.5) before disassembly\n[SinkArgClassifier] Eliminates provably constant RODATA_CONST sink call sites immediately"
    },
    {
      "id": "f2",
      "step": "LAYER 2 · CELLGEMMA MIN-CUT",
      "title": "Layer 2: CellGemma Boilerplate Graph Min-Cut",
      "metric": "20-primitive Stage-0 + min-cut",
      "short": "CellGemma Min-Cut",
      "badge": "CHK + Edmonds-Karp",
      "trace": "[CellGemmaResidualAnalyzer] Applies 20-primitive Stage-0 CRT/libc/RTOS mean-shift subtraction\n[Dominators] Builds Cooper-Harvey-Kennedy CFG dominator tree over remaining blocks\n[CFGMinCutDominatorEngine] Edmonds-Karp max-flow / min-cut isolates choke-point guard edges\n[BinFuse 11-Cat] Encodes behavioral vectors (SemanticSearcher: 19,000 functions in ~35s on CPU)"
    },
    {
      "id": "f3",
      "step": "LAYER 3 · 16+ ISA TAINT & Z3",
      "title": "Layer 3: 16+ ISA Taint & Z3 Reachability",
      "metric": "885 -> 5-10 paths (~35s)",
      "short": "16+ ISA Taint + Z3",
      "badge": "25 Taint Modules",
      "trace": "[TaintTracker] 25 interprocedural taint modules span 16+ ISAs (x86, ARM64, MIPS, TriCore, RH850, RISC-V...)\n[Source -> Sink] Traces recv()@0x401410 -> interprocedural hops -> unchecked memcpy()@0x4018a4\n[Z3 PathSolver] Bounded BitVec CFG branch feasibility proving unguarded reachability (SAT)\n[Sweep Result] 885-function firmware narrowed to 5-10 confirmed taint paths in ~35s"
    },
    {
      "id": "f4",
      "step": "LAYER 4 · LIFTING & PROOF",
      "title": "Layer 4: Targeted Code Lifting & Verified Proof",
      "metric": "SARIF 2.1.0 + SHA-384 Merkle",
      "short": "Lift + Proof",
      "badge": "Answer / Ask / Abstain",
      "trace": "[Targeted Lifting] Lifts ONLY confirmed candidate paths to typed pseudo-C (no wasted whole-binary lifting)\n[ZoeSafetyNet] Answer (verified path) / Ask (tied paths) / Abstain (encrypted/unpacked needed)\n[GEM Spatial IR] gem state -> gem begin -> gem emit synchronizes CFG & taint overlays\n[Verified Output] SARIF 2.1.0 + YARA rule + CycloneDX SBOM + 96-hex SHA-384 Merkle receipt"
    }
  ],
  "VERSION_ERAS": [
    {
      "kicker": "CORPUS SCOPE · 28-VERSION CORPUS",
      "title": "ASA 9.2.4 -> 9.22.x",
      "tone": "base",
      "desc": "ERA_DISCRIMINATOR_ANCHORS tracks attr_list_add_impl implementation variants (v1, v2a, v2b_short, v2b_long, v2c) across 28 stripped binary versions."
    },
    {
      "kicker": "STAGE 1+2 · STRUCTURAL + 4-GRAM",
      "title": "CFG + Mnemonic Jaccard",
      "tone": "warn",
      "desc": "VersionTracker pre-filters by CFG structure and mnemonic 4-gram Jaccard across compiler optimization changes and address shifts."
    },
    {
      "kicker": "STAGE 3 · 384-DIM EMBEDDING",
      "title": "SemanticSearcher Tiebreaker",
      "tone": "ok",
      "desc": "384-dim BinFuse semantic tiebreaker separates renamed and recompiled implementation variants without relying on debug symbols."
    },
    {
      "kicker": "FIELD RECORD · CISCO PSIRT",
      "title": "CVE-2026-76420 / 76412 / 76413 / 76447",
      "tone": "ok",
      "desc": "Verified Cisco PSIRT advisory track record paired with 37+ ISA coverage and deterministic SHA-384 audit receipts."
    }
  ],
  "BOTTLENECK_ROWS": [
    {
      "bottleneck": "Opaque Stripped Firmware",
      "traditional": "Hours waiting on monolithic .idb/.gpr databases; manual scrolling through thousands of unnamed sub_* functions.",
      "ablation": "Stage 2.5 Behavioral Sweep: SemanticSearcher scales to 19,000 functions in ~35s on CPU; Fortinet 885-function workflow narrows to 5-10 confirmed taint paths in ~35s."
    },
    {
      "bottleneck": "Quiet Vendor Patch & Variant Drift",
      "traditional": "Relying on version strings or byte hashes misses implementation changes across sibling builds and recompiled firmware.",
      "ablation": "3-Stage VersionTracker: Combines CFG structural pre-filtering, mnemonic 4-gram Jaccard, and 384-dim SemanticSearcher across the 28-version attr_list_add_impl corpus (9.2.4 to 9.22.x)."
    },
    {
      "bottleneck": "Compiler & CPU Variance",
      "traditional": "Switching optimization flags or moving between x86-64, ARM64, MIPS, and TriCore breaks byte signatures and shifts addresses.",
      "ablation": "Hex-to-Semantic Adapter IR: Normalizes 37+ ISAs into 11 BinFuse semantic categories, typed SSA, and CellGemma 20-primitive Stage-0 boilerplate subtraction + CFG min-cut."
    },
    {
      "bottleneck": "AI Hallucination & Prompt Injection",
      "traditional": "Dumping raw assembly into an unfenced model guesses on encrypted bytes and exposes secrets or hostile binary strings.",
      "ablation": "Two-Chamber ZoeSafetyNet: Deterministic static + Z3 PathSolver truth in Left Chamber; [UNTRUSTED_BINARY_CONTEXT] fencing, NFKD homoglyph check, ordered DLP, shell=False, and Answer / Ask / Abstain in Right Chamber."
    }
  ],
  "NINE_SISTERS": [
    {
      "id": "zoe",
      "name": "Zoe",
      "coord": "(0, 0)",
      "role": "Central Hub · Creative Intelligence & Constitutional Synthesis",
      "focus": "Answer / Ask / Abstain decision gate & 7 constitutional invariants"
    },
    {
      "id": "gemma",
      "name": "Gemma",
      "coord": "(0, -1)",
      "role": "GEM 3.0 Spatial IR & Printable Layout",
      "focus": "300-DPI VDI geometry, gem state/begin/emit, vector crests"
    },
    {
      "id": "tosi",
      "name": "Tosi",
      "coord": "(1, -1)",
      "role": "Systems & Bare-Metal Runtime",
      "focus": "Linux GTK3/Cairo, Windows Tcl/Tk, macOS GEM.app, forall.py"
    },
    {
      "id": "mono",
      "name": "Mono",
      "coord": "(2, -1)",
      "role": "1-Bit Verifier & DLP Firewall",
      "focus": "NFKD homoglyph guard, ordered DLP redaction, SHA-384 Merkle"
    },
    {
      "id": "tetra",
      "name": "Tetra",
      "coord": "(1, 0)",
      "role": "Spatial Lattice & Geometry",
      "focus": "CFG dominator trees, Edmonds-Karp min-cut topology, VDI coords"
    },
    {
      "id": "eliza",
      "name": "Eliza",
      "coord": "(0, 1)",
      "role": "Gear-1 Offline Safe-Mode",
      "focus": "<5 ms deterministic stdlib REPL with zero external network calls"
    },
    {
      "id": "sage",
      "name": "Sage",
      "coord": "(-1, 1)",
      "role": "Symbolic Proofs & Grounding",
      "focus": "Z3 PathSolver feasibility, ISO 26262 TCL3 85.29% coverage gate"
    },
    {
      "id": "flora",
      "name": "Flora",
      "coord": "(-2, 1)",
      "role": "Domain Corpus & Botanical Parity",
      "focus": "135 curated / 402 audited capabilities & 21 Known-Anomaly catalogs"
    },
    {
      "id": "lumen",
      "name": "Lumen",
      "coord": "(-1, 0)",
      "role": "Accessibility & Spectral Contrast",
      "focus": "WCAG AA/AAA Nocturnal/Vellum palettes, --accessible, NO_COLOR"
    }
  ],
  "CONSTITUTIONAL_INVARIANTS": [
    "advisory_only=True",
    "clinical_action_authorized=False",
    "cure_claim=False",
    "wet_lab_validation_required=True",
    "sentience_claimed=False",
    "zoe_clone_claimed=False",
    "l5_agi_qualified=False"
  ],
  "CRESTS": [
    {
      "id": "rubyGem",
      "tag": "GEM 3.0 · CORE",
      "title": "Ruby-Sprout GEM Crest",
      "desc": "Official Ablation + GEM ruby diamond and emerald sprout emblem rendered in pure inline vector SVG."
    },
    {
      "id": "pinkInkWordmark",
      "tag": "1A · EDITORIAL",
      "title": "Ablation Pink Ink Wordmark",
      "desc": "High-contrast universal quantifier crest pairing ABL∀TION typography with ruby ink geometry."
    },
    {
      "id": "rivetedWordmark",
      "tag": "1B · FORGE PLATE",
      "title": "Riveted Hardware Plate",
      "desc": "Corner-riveted instrumentation badge representing deterministic BinaryContext and SHA-384 sealing."
    },
    {
      "id": "neonGlow",
      "tag": "1C · NOCTURNAL",
      "title": "Neon Circuit Crest",
      "desc": "Precision trace grid symbolizing 69-module L0-L7 feedback links and CellGemma CFG min-cut."
    },
    {
      "id": "isaShield",
      "tag": "37+ ISAS · TCL3",
      "title": "37-ISA Verification Shield",
      "desc": "21 CPUs + 6 Automotive ECUs + 2 FPGAs + 8 VMs/Runtimes unified under ISO 26262 TCL3."
    },
    {
      "id": "safetySeal",
      "tag": "ZOE SAFETY NET",
      "title": "Fail-Closed DLP & Merkle Seal",
      "desc": "NFKD homoglyph guard, [UNTRUSTED_BINARY_CONTEXT] fencing, shell=False, and 96-hex SHA-384 Merkle receipts."
    }
  ],
  "CATALOG": {
    "contract": "nuclide-ablation-catalog/v1",
    "stats": {
      "domains": 10,
      "capabilities": 135,
      "analyzers": 343,
      "domain_modules": 102,
      "sweeps": 14,
      "reference_docs": 620,
      "known_anomalies": 21,
      "workflows": 9,
      "standards_frameworks": 8,
      "standards_met": 32,
      "isas": 37
    },
    "why_different": [
      {
        "kicker": "01 · ACTIVE DISCOVERY VS. PASSIVE VIEWING",
        "title": "Finds Vulnerability Paths Before You Scroll",
        "detail": "Legacy tools dump thousands of unnamed sub_4012A0 functions and wait for manual browsing. Ablation builds a SHA-256 BinaryContext once (<200 ms reload), runs plain-English SemanticSearcher queries, automatically discovers vendor sink wrappers, eliminates safe RODATA_CONST calls, traces interprocedural taint across 16 ISAs, and confirms path feasibility with Z3."
      },
      {
        "kicker": "02 · BUILD YOUR OWN MODULES LIVE",
        "title": "Extend Mid-Engagement Without Untrusted Add-Ons",
        "detail": "Zero untrusted extension marketplaces and zero third-party bridge attack surfaces. While reverse engineering a target, scaffold, two-pass AST-validate, SHA-256 pin, and run your own custom scanners, parsers, and taint trackers immediately via ablation module create or Alt+M, audited under the 10-section FORGE security gate (blake2b(digest_size=8) result cache)."
      },
      {
        "kicker": "03 · SAFETY-CRITICAL QUALIFICATION & HONESTY",
        "title": "ISO 26262 TCL3 Safety Manual & 21 Known Anomalies",
        "detail": "Black-box commercial RE suites hide false negatives. Ablation ships a standalone ISO 26262 Part 8 Clause 11 Safety Manual, 21 per-ISA Known-Anomaly catalogs with workarounds, an 85%+ statement-coverage gate (85.29% achieved), and 32/32 control rows MET across 8 frameworks (ISO 26262, NIST SP 800-218 SSDF, NIST SP 800-160, CISA Secure by Design, NSA/CISA ESF & SBOM, MIL-HDBK-115C, AUTOSAR/ACT, and DoWI 8430.01)."
      },
      {
        "kicker": "04 · CROSS-VERSION & CROSS-VENDOR HOMOLOGY",
        "title": "Survives Recompilation, Stripping & Patch Shifts",
        "detail": "Vendors ship silent firmware patches that scramble every virtual address. Ablation pairs warp-invariant DTWMatcher, O(n log n) STOMP MatrixProfileDiff, 3-stage VersionDelta, 5-signal StructuralSim, and CellGemma CRT/libc boilerplate subtraction to port function names and locate newly inserted bounds checks across builds and vendors automatically."
      },
      {
        "kicker": "05 · BRING ANY LLM + ZOE CONSTITUTIONAL SAFETY NET",
        "title": "Zero Model Lock-In. Measurable Security Bounds.",
        "detail": "Run local offline Zoe triage by default, or attach any Local Offline Runtime, Loopback Workstation Server, or Custom External Endpoint / CLI at your own risk (--model, --base-url) alongside the embedded Zoe allgems hub (zoe/guiai-lab/). Every turn passes through ZoeSafetyNet: NFKD homoglyph firewall, ordered outbound DLP secret redaction, untrusted binary data fencing, Answer / Ask / Abstain decision gate telemetry, and SHA-384 Merkle receipts."
      },
      {
        "kicker": "06 · TRANSPARENT WORKSTATION & ENTERPRISE LICENSING",
        "title": "Zero Architecture Taxes. Clear Sovereign Tiers.",
        "detail": "Ablation aligns cleanly with enterprise reverse-engineering procurement across four annual editions: Home ($2,499/yr individual non-commercial), Essential ($6,999/yr commercial, 2 arch packs), Expert ($19,999/yr air-gapped, 6 local CPU/ECU packs + CellGemma), and Ultimate ($39,999/yr all 37+ local ISAs + Headless SARIF CI/CD), plus Teams (+$4,999/yr) and Floating (+$9,999/yr)."
      }
    ],
    "comparison_rows": [
      {
        "dimension": "Access & Ownership",
        "ablation": "Home ($2,499/yr), Essential ($6,999/yr), Expert ($19,999/yr), Ultimate ($39,999/yr) + Teams & Floating",
        "legacy": "Annual subscriptions, per-architecture decompiler add-ons, floating-seat & team surcharges",
        "oss": "Open-source installer, heavy JVM runtime, no unified safety net or TCL3 qualification manual"
      },
      {
        "dimension": "37+ CPUs, ECUs, Mainframe & VMs",
        "ablation": "All 37+ targets included out of the box (x86, ARM64, RISC-V, TriCore, RH850, PA-RISC, S/390, DEX, BEAM, ArkTS)",
        "legacy": "Each decompiler architecture sold or tiered separately",
        "oss": "Uneven community processor modules; no native ECU/mainframe taint qualification"
      },
      {
        "dimension": "Active Taint + Semantic Search + Z3",
        "ablation": "Built-in BinaryContext (<200 ms cache), semantic sweep, 16-ISA interprocedural taint, and Z3 PathSolver",
        "legacy": "Passive disassembly/decompilation; vulnerability hunting requires separate scripts",
        "oss": "Manual script writing; unstable text decompiler output for automation"
      },
      {
        "dimension": "Custom Module Authoring",
        "ablation": "Live AST-validated, SHA-256-pinned module builder + 10-section FORGE security gate (zero untrusted bridges)",
        "legacy": "Unverified third-party extension ecosystems with full host execution privileges",
        "oss": "Java/Python scripts without built-in static security gate or SHA-256 pinning"
      },
      {
        "dimension": "AI / LLM Integration & Safety",
        "ablation": "Bring any LLM or external CLI agent at your own risk behind ZoeSafetyNet (DLP, NFKD firewall, Answer / Ask / Abstain gate, SHA-384 Merkle) + Zoe allgems hub",
        "legacy": "Vendor-locked cloud assistants or unfenced external scripts",
        "oss": "Ad-hoc community wrappers with no DLP, data fencing, or Merkle receipts"
      },
      {
        "dimension": "Safety Standards & Transparency",
        "ablation": "ISO 26262 TCL3 Safety Manual, 21 Known-Anomaly catalogs, 8 frameworks (32/32 MET control rows), 85.29% coverage gate",
        "legacy": "Closed black box; no published false-negative anomaly catalog or TCL3 manual",
        "oss": "No formal ISO 26262 TCL3 qualification manual or coverage gate"
      },
      {
        "dimension": "Cross-Version Firmware Diffing",
        "ablation": "DTWMatcher + STOMP MatrixProfileDiff + 3-stage VersionDelta + StructuralSim + CellGemma residual subtraction",
        "legacy": "Requires separate binary diffing tools or manual port workflows",
        "oss": "Basic address/version tracking; no STOMP matrix profile or DTW homology"
      },
      {
        "dimension": "Accessibility for Disabilities",
        "ablation": "Native WCAG AA/AAA + colorblind palettes, 85%-200% zoom, Atk labels, --accessible, NO_COLOR, --json & terminal emblem",
        "legacy": "Desktop-centric UI with minimal screen-reader or CLI accessibility controls",
        "oss": "Java Swing UI with limited high-contrast or assistive CLI parity"
      }
    ],
    "capability_domains": [
      {
        "key": "gem",
        "title": "GEM Native Workbench",
        "items": [
          {
            "name": "a11y Optimization",
            "desc": "Auto-detects OS accessibility preferences and persists WCAG AA/AAA palettes, text scaling, line spacing, focus ring, and reduced motion",
            "code": [
              "gem-lab/gem/accessibility.py",
              "gem-lab/gem/app.py",
              "gem-lab/gem/gtk_app.py"
            ]
          },
          {
            "name": "Answer / Ask / Abstain Gate",
            "desc": "Scores candidate explanations against a local evidence bar to choose Answer, Ask, or Abstain",
            "code": [
              "gem-lab/gem/accessible_volume.py",
              "gem-lab/gem/cli.py"
            ]
          },
          {
            "name": "Agent Bridge",
            "desc": "Embeds your BYO LLM or external agent inside GEM Lab behind Zoe's safety boundary at your own risk",
            "code": [
              "gem-lab/gem/environment.py",
              "gem-lab/metrix/desktop.py",
              "ablation/emblem.py"
            ]
          },
          {
            "name": "Debug Diagnostics",
            "desc": "Shows dependency and terminal diagnostics before requesting troubleshooting permission",
            "code": [
              "gem-lab/gem/app.py",
              "gem-lab/gem/gtk_app.py"
            ]
          },
          {
            "name": "Evidence Integrity",
            "desc": "Tracks reviews and validates evidence targets",
            "code": [
              "gem-lab/gem/events.py",
              "gem-lab/gem/cli.py",
              "gem-lab/gem/app.py"
            ]
          },
          {
            "name": "GEM Verification",
            "desc": "Verifies and replays spatial investigation evidence",
            "code": [
              "gem-lab/gem/model.py",
              "gem-lab/gem/geometry.py",
              "gem-lab/gem/runner.py"
            ]
          },
          {
            "name": "Lab Navigation",
            "desc": "Searches and visualizes discoveries while restoring sessions, agents, and preferences",
            "code": [
              "gem-lab/gem/events.py",
              "gem-lab/gem/map_view.py",
              "gem-lab/metrix/cli.py"
            ]
          },
          {
            "name": "OS Optimization",
            "desc": "Recognizes the operating system in use and adapts GEM to that environment",
            "code": [
              "gem-lab/gem/app.py",
              "gem-lab/gem/gtk_app.py"
            ]
          },
          {
            "name": "OS Support",
            "desc": "Supports Linux, Windows, macOS, adaptive presentation, and safe installation",
            "code": [
              "gem-lab/gem/launcher.py",
              "gem-lab/packaging/forall.py",
              "gem-lab/packaging/install_linux.sh"
            ]
          }
        ]
      },
      {
        "key": "isas",
        "title": "Decompilers, Disassemblers & 37+ ISAs",
        "items": [
          {
            "name": "Alpha AXP",
            "desc": "Native CPUs: Alpha 21064 · 21164 · 21264 · ECOFF · ELF",
            "code": []
          },
          {
            "name": "ARC",
            "desc": "Native CPUs: ARC EM · ARC HS",
            "code": []
          },
          {
            "name": "ARM",
            "desc": "Native CPUs: ARM-32 · ARM-64 · Thumb",
            "code": []
          },
          {
            "name": "Intel MCS",
            "desc": "Native CPUs: 8051 / MCS-51 · CC254x",
            "code": []
          },
          {
            "name": "LoongArch",
            "desc": "Native CPUs: LoongArch64 · KASAN/KCOV V2",
            "code": []
          },
          {
            "name": "MIPS",
            "desc": "Native CPUs: MIPS-32 · nanoMIPS · MIPS-64",
            "code": []
          },
          {
            "name": "PowerPC",
            "desc": "Native CPUs: PPC-32 · PPC-64 · VLE · PPC476 Book E · XCOFF32 / AIX",
            "code": []
          },
          {
            "name": "PA-RISC",
            "desc": "Native CPUs: PA-RISC 1.0 · 1.1 · HP-UX SOM · DLT/PLT · Unwind",
            "code": []
          },
          {
            "name": "RISC-V",
            "desc": "Native CPUs: RV32 · RV64 · HiSilicon ext",
            "code": []
          },
          {
            "name": "S/390",
            "desc": "Native CPUs: Big-endian S/390 · z/Arch subset · LE/C++ PPA · XPLINK · BFP · Pseudo-C",
            "code": []
          },
          {
            "name": "x86",
            "desc": "Native CPUs: x86-32 · x86-64",
            "code": []
          },
          {
            "name": "Xilinx",
            "desc": "Native CPUs: MicroBlaze · Versal PDI/CDO · ZynqMP BOOT.BIN",
            "code": []
          },
          {
            "name": "Infineon",
            "desc": "Automotive ECUs: TriCore TC1.6x",
            "code": []
          },
          {
            "name": "Infineon C166",
            "desc": "Automotive ECUs: C166 · C167",
            "code": []
          },
          {
            "name": "Motorola",
            "desc": "Automotive ECUs: M68K / CPU32 · MC88100",
            "code": []
          },
          {
            "name": "Renesas SH",
            "desc": "Automotive ECUs: SH-2A",
            "code": []
          },
          {
            "name": "TI DSP",
            "desc": "Automotive ECUs: TMS320C28x",
            "code": []
          },
          {
            "name": "V850/RH850",
            "desc": "Automotive ECUs: V850-32 · RH850",
            "code": []
          },
          {
            "name": "ARK",
            "desc": "VMs & Runtimes: ArkTS",
            "code": []
          },
          {
            "name": "BEAM",
            "desc": "VMs & Runtimes: Erlang BEAM bytecode",
            "code": []
          },
          {
            "name": "DEX",
            "desc": "VMs & Runtimes: Dalvik · ART · Java-like pseudocode · JNI",
            "code": []
          },
          {
            "name": "Java",
            "desc": "VMs & Runtimes: .class · JAR",
            "code": []
          },
          {
            "name": "MicroPython",
            "desc": "VMs & Runtimes: .mpy v6",
            "code": []
          },
          {
            "name": "Python",
            "desc": "VMs & Runtimes: .pyc (3.8-3.12)",
            "code": []
          }
        ]
      },
      {
        "key": "core",
        "title": "Core Static & IR Engine",
        "items": [
          {
            "name": "ABI Models",
            "desc": "Normalizes x86 instructions and models register aliases, calling conventions",
            "code": [
              "ablation/analyzers/insn_x86.py",
              "ablation/analyzers/isa_x86.py"
            ]
          },
          {
            "name": "Analysis Caching",
            "desc": "Reuses analysis results and session state across runs",
            "code": [
              "ablation/analyzers/binary_context.py",
              "ablation/analyzers/xref_graph.py"
            ]
          },
          {
            "name": "Architecture DSL",
            "desc": "Describes ISA encodings and semantics as reusable graphs",
            "code": [
              "ablation/analyzers/encoding_dag.py"
            ]
          },
          {
            "name": "Argument Tracking",
            "desc": "Tracks registers and sink arguments across calls",
            "code": [
              "ablation/analyzers/reg_annotator.py",
              "ablation/analyzers/arm32_reg_annotator.py"
            ]
          },
          {
            "name": "ARM Disassembly",
            "desc": "Provides targeted disassembly and dataflow analysis",
            "code": [
              "ablation/core/disasm_engine.py",
              "ablation/analyzers/window_analyzer.py"
            ]
          },
          {
            "name": "ARM64 Slicing",
            "desc": "Traces ARM64 store addresses backward",
            "code": [
              "modules/sse_slicer.py",
              "modules/arm64_global_tracker.py"
            ]
          },
          {
            "name": "Binary Parsing",
            "desc": "Parses ELF, PE, and Mach-O metadata and inspects ELF hardening",
            "code": [
              "ablation/core/binary_parser.py",
              "ablation/core/elf_parser.py"
            ]
          },
          {
            "name": "Cryptographic Analysis",
            "desc": "Detects cipher implementations, recovers XOR and affine keys",
            "code": [
              "modules/crypto_audit.py",
              "ablation/analyzers/xor_solver.py"
            ]
          },
          {
            "name": "Data-Flow Analysis",
            "desc": "Builds control-flow graphs, propagates dataflow facts",
            "code": [
              "ablation/analyzers/dataflow_engine.py",
              "ablation/analyzers/structurizer.py"
            ]
          },
          {
            "name": "Entropy Mapping",
            "desc": "Locates compressed and encrypted regions using entropy",
            "code": [
              "ablation/analyzers/entropy_mapper.py"
            ]
          },
          {
            "name": "Expression Analysis",
            "desc": "Converts instructions into typed expressions and merges computations",
            "code": [
              "ablation/analyzers/expr_lifter.py"
            ]
          },
          {
            "name": "Function Discovery",
            "desc": "Recovers function entries from stripped binaries and ROMs",
            "code": [
              "ablation/analyzers/arm32_function_scanner.py",
              "ablation/analyzers/static_elf32_func_start_scanner.py"
            ]
          },
          {
            "name": "Function Emulation",
            "desc": "Emulates ARM64 and x86-64 leaf functions",
            "code": [
              "ablation/analyzers/dynamic_sandbox.py"
            ]
          },
          {
            "name": "Function Prioritization",
            "desc": "Profiles calls and filters findings in functions",
            "code": [
              "ablation/analyzers/func_profiler.py",
              "ablation/analyzers/func_reachability.py"
            ]
          },
          {
            "name": "Intermediate Representation",
            "desc": "Lifts machine code into shared intermediate representations",
            "code": [
              "ablation/analyzers/binary_lifter.py"
            ]
          },
          {
            "name": "Knowledge Graph",
            "desc": "Combines knowledge graphs with agent-driven retrieval",
            "code": [
              "ablation/analyzers/knowledge_graph.py",
              "sweeps/build_ablation_graph.py"
            ]
          },
          {
            "name": "SSA Modeling",
            "desc": "Models register definitions using static single assignment",
            "code": [
              "ablation/analyzers/ssa.py",
              "ablation/analyzers/ir.py"
            ]
          },
          {
            "name": "Symbol Recovery",
            "desc": "Recovers ELF function addresses and names from unwind metadata, DWARF",
            "code": [
              "ablation/analyzers/i386_absolute_xref_scanner.py",
              "ablation/analyzers/dwarf_loongarch64.py"
            ]
          }
        ]
      },
      {
        "key": "react",
        "title": "ReAct (Reasoning + Acting)",
        "items": [
          {
            "name": "AI-Guided Analysis",
            "desc": "Pre-fetches function context for LLM analysis",
            "code": [
              "ablation/analyzers/llm_analyst/agent_loop.py",
              "ablation/analyzers/llm_analyst/rag_retriever.py"
            ]
          },
          {
            "name": "Approximate Matching",
            "desc": "Indexes opcode sequences for approximate matching",
            "code": [
              "ablation/analyzers/sax_index.py",
              "ablation/analyzers/subsequence_searcher.py"
            ]
          },
          {
            "name": "Cross-Target Learning",
            "desc": "Reuses findings and vendor sink patterns",
            "code": [
              "ablation/analyzers/pattern_library.py",
              "ablation/analyzers/finding_registry.py"
            ]
          },
          {
            "name": "Evidence Validation",
            "desc": "Ranks probes by expected information gain and executes approved adapters",
            "code": [
              "ablation/analyzers/probe_ranker.py",
              "ablation/analyzers/probe_adapters.py"
            ]
          },
          {
            "name": "Function Identification",
            "desc": "Names known functions and preserves analyst names",
            "code": [
              "ablation/analyzers/corpus_builder.py",
              "ablation/analyzers/func_id_db.py"
            ]
          },
          {
            "name": "Hypothesis Tracking",
            "desc": "Ranks and preserves vulnerability hypotheses",
            "code": [
              "ablation/analyzers/hypothesis_engine.py"
            ]
          },
          {
            "name": "Pattern Mining",
            "desc": "Mines CWE patterns and scans binaries",
            "code": [
              "sweeps/corpus_miner.py",
              "modules/cve_byte_patterns.py"
            ]
          },
          {
            "name": "Semantic Search",
            "desc": "Ranks functions using natural-language embeddings",
            "code": [
              "ablation/analyzers/semantic_search.py"
            ]
          }
        ]
      },
      {
        "key": "security",
        "title": "Security & Vulnerability Research",
        "items": [
          {
            "name": "Attack-Surface Detection",
            "desc": "Prioritizes network-reachable propagated-argument sinks",
            "code": [
              "ablation/analyzers/network_sink_finder.py"
            ]
          },
          {
            "name": "Bounds Checking",
            "desc": "Detects underflows and validates chunk bounds",
            "code": [
              "ablation/analyzers/length_underflow.py",
              "modules/chunk_walker_validator.py"
            ]
          },
          {
            "name": "Call Classification",
            "desc": "Classifies sink arguments and filters constant-format calls",
            "code": [
              "ablation/analyzers/sink_arg_classifier.py",
              "ablation/analyzers/sink_arg_classifier_arm32.py",
              "ablation/analyzers/sink_arg_classifier_loongarch64.py"
            ]
          },
          {
            "name": "Call Wrappers",
            "desc": "Discovers sink wrappers and profiles sanitization coverage",
            "code": [
              "ablation/analyzers/sink_propagator.py",
              "ablation/analyzers/sanitizer_detector.py"
            ]
          },
          {
            "name": "Compiler Hardening",
            "desc": "Detects miscompilations and inconsistent binary hardening",
            "code": [
              "ablation/analyzers/loongarch64_max_not_min_scanner.py",
              "ablation/analyzers/compiler_security_gate.py"
            ]
          },
          {
            "name": "Driver Vulnerabilities",
            "desc": "Ranks BYOVD primitives and identifies unsafe IOCTL handlers",
            "code": [
              "ablation/analyzers/kernel_driver_analyzer.py",
              "ablation/analyzers/byovd_detector.py"
            ]
          },
          {
            "name": "Engine Analysis",
            "desc": "Identifies game engines and RCE surfaces",
            "code": [
              "ablation/analyzers/engine_pattern_library.py"
            ]
          },
          {
            "name": "Exploit Scoring",
            "desc": "Builds shellcode and computes cyclic offsets",
            "code": [
              "ablation/core/shellcode_utils.py",
              "modules/bare_adapter.py"
            ]
          },
          {
            "name": "Extension Security",
            "desc": "Detects insecure externally connectable browser extensions",
            "code": [
              "ablation/analyzers/browser_extension_auditor.py"
            ]
          },
          {
            "name": "Format-String Vulnerabilities",
            "desc": "Finds non-constant format arguments with provenance",
            "code": [
              "ablation/analyzers/format_string_scanner.py"
            ]
          },
          {
            "name": "Appliance Surfaces",
            "desc": "Reconstructs Apache handlers and Appliance execution sinks",
            "code": [
              "ablation/analyzers/apache_module_analyzer.py",
              "ablation/analyzers/cmdb_surface_mapper.py"
            ]
          },
          {
            "name": "Function Checks",
            "desc": "Classifies risky calls and deprecated functions",
            "code": [
              "ablation/analyzers/sscanf_sink_classifier.py",
              "ablation/analyzers/deprecated_func_scanner.py"
            ]
          },
          {
            "name": "Heap Vulnerabilities",
            "desc": "Detects allocation overflows, use-after-free, double-free",
            "code": [
              "ablation/analyzers/heap_vuln_scanner.py",
              "modules/heap_uaf_scanner.py"
            ]
          },
          {
            "name": "Injection Analysis",
            "desc": "Classifies SQL and Lua injection provenance",
            "code": [
              "ablation/analyzers/sql_sink_scanner.py",
              "ablation/analyzers/lua_injection_analyzer.py"
            ]
          },
          {
            "name": "KASAN Validation",
            "desc": "Verifies KASAN candidates in stripped binaries",
            "code": [
              "ablation/analyzers/loongarch_decoder_v2.py"
            ]
          },
          {
            "name": "Path Validation",
            "desc": "Checks path feasibility and stores reviewed findings",
            "code": [
              "modules/path_solver.py",
              "ablation/analyzers/finding_registry.py"
            ]
          },
          {
            "name": "Source Analysis",
            "desc": "Profiles sources and traces dangerous sinks",
            "code": [
              "ablation/analyzers/source_audit_compressor.py",
              "ablation/analyzers/source_taint_tracker.py"
            ]
          },
          {
            "name": "Taint Analysis",
            "desc": "Traces attacker-controlled data across architectures",
            "code": [
              "ablation/analyzers/taint_tracker.py",
              "ablation/analyzers/taint_tracker_arm64.py",
              "ablation/analyzers/cross_layer_taint.py"
            ]
          },
          {
            "name": "Unauthenticated Exposure",
            "desc": "Maps unauthenticated routes and reachable sinks",
            "code": [
              "ablation/analyzers/preauth_route_auditor.py"
            ]
          },
          {
            "name": "Vulnerability Sweeps",
            "desc": "Runs resumable pre-filtering, sink classification, and taint analysis",
            "code": [
              "sweeps/base_sweep.py",
              "sweeps/appliance_sweep.py"
            ]
          }
        ]
      },
      {
        "key": "firmware",
        "title": "Firmware & Embedded Systems",
        "items": [
          {
            "name": "Architecture Detection",
            "desc": "Identifies ROM architectures and classifies regions",
            "code": [
              "ablation/analyzers/ecu_arch_detector.py",
              "ablation/analyzers/ecu_rom_layout_analyzer.py"
            ]
          },
          {
            "name": "bFLT Loader",
            "desc": "Loads bFLT executables and applies ARM32 relocations",
            "code": [
              "ablation/parsers/bflt.py",
              "ablation/analyzers/bflt_arm32.py",
              "ablation/analyzers/bflt_context.py"
            ]
          },
          {
            "name": "C166 Toolkit",
            "desc": "Analyzes C166 control flow and CAN updates",
            "code": [
              "ablation/analyzers/c166_cfg.py",
              "ablation/analyzers/c166_execution.py"
            ]
          },
          {
            "name": "CAEN Containers",
            "desc": "Decodes CAEN firmware and verifies additive checksums",
            "code": [
              "ablation/parsers/caen_hex.py"
            ]
          },
          {
            "name": "ECU Calibration",
            "desc": "Parses ECU calibration and scaling metadata",
            "code": [
              "ablation/analyzers/ecu_xdf_parser.py",
              "ablation/analyzers/ecu_a2l_parser.py"
            ]
          },
          {
            "name": "ECU Security",
            "desc": "Detects predictable seeds and traces diagnostic writes",
            "code": [
              "ablation/analyzers/ecu_security_access_scanner.py",
              "ablation/analyzers/taint_tracker_tricore.py"
            ]
          },
          {
            "name": "Embedded Decoding",
            "desc": "Decodes C166 and C28x instructions",
            "code": [
              "ablation/analyzers/ecu_c166_decoder.py",
              "ablation/analyzers/ecu_c28x_decoder.py"
            ]
          },
          {
            "name": "Firmware Steganography",
            "desc": "Extracts cryptographic material from firmware images",
            "code": [
              "ablation/analyzers/lsb_stego_extractor.py"
            ]
          },
          {
            "name": "Firmware Triage",
            "desc": "Scans firmware and extracts vendor partitions",
            "code": [
              "ablation/core/firmware_analyzer.py",
              "ablation/analyzers/firmware_container.py"
            ]
          },
          {
            "name": "Appliance",
            "desc": "Recovers Appliance OS keys and firmware containers",
            "code": [
              "ablation/analyzers/appliance_firmware_extractor.py",
              "ablation/analyzers/firmware_container_key_extractor.py"
            ]
          },
          {
            "name": "HP-UX SOM",
            "desc": "Recovers SOM dynamic linkage, unwind ranges, and PA-RISC calls",
            "code": [
              "ablation/hpux/som.py",
              "ablation/hpux/pa_risc.py",
              "ablation/hpux/cli.py"
            ]
          },
          {
            "name": "JFFS2 Recovery",
            "desc": "Reconstructs little-endian JFFS2 files with CRC and extent validation",
            "code": [
              "ablation/parsers/jffs2.py"
            ]
          },
          {
            "name": "Juniper",
            "desc": "Verifies Junos packages and analyzes MIPS functions",
            "code": [
              "ablation/core/junos_package.py",
              "ablation/core/junos_signature.py",
              "ablation/analyzers/junos_function_diff.py"
            ]
          },
          {
            "name": "Legacy Formats",
            "desc": "Parses M88K COFF, DG/UX ELF, and Guardian PAK archives",
            "code": [
              "ablation/core/coff_m88k_parser.py",
              "ablation/core/elf_m88k_parser.py",
              "ablation/core/guardian_pak_extractor.py"
            ]
          },
          {
            "name": "Texas Instruments",
            "desc": "Parses TI COFF2 symbols and embedded models",
            "code": [
              "ablation/analyzers/ti_coff_loader.py",
              "ablation/analyzers/ti_nnc_scanner.py"
            ]
          },
          {
            "name": "TIMI Saves",
            "desc": "Verifies QSYS SAVF records and extracts objects",
            "code": [
              "ablation/ibm_timi/savf.py",
              "ablation/ibm_timi/catalogue.py",
              "ablation/ibm_timi/program.py"
            ]
          },
          {
            "name": "WDB Reader",
            "desc": "Streams Xilinx waveform events with bounded memory",
            "code": [
              "ablation/analyzers/xilinx_wdb.py"
            ]
          }
        ]
      },
      {
        "key": "platforms",
        "title": "Platform & Runtime Analysis",
        "items": [
          {
            "name": "Android Cross-Layer",
            "desc": "Analyzes Android packages, JNI bindings, and native sinks",
            "code": [
              "ablation/core/android_package.py",
              "ablation/analyzers/dex_decompiler.py",
              "ablation/analyzers/elf_disassembler.py"
            ]
          },
          {
            "name": "C++ Calls",
            "desc": "Reconstructs C++ hierarchies and virtual call graphs",
            "code": [
              "modules/cpp_vtable_reconstructor.py",
              "ablation/analyzers/vtable_resolver.py"
            ]
          },
          {
            "name": "Erlang/MicroPython",
            "desc": "Lifts BEAM bytecode and flags dynamic operations",
            "code": [
              "ablation/analyzers/beam_context.py",
              "modules/mpy_lifter.py"
            ]
          },
          {
            "name": "Go Binaries",
            "desc": "Recovers Go names, handlers, and message framing",
            "code": [
              "ablation/analyzers/go_pclntab.py",
              "modules/go_binary_re.py"
            ]
          },
          {
            "name": "HarmonyOS Apps",
            "desc": "Reconstructs ArkTS pseudocode and embedded endpoints",
            "code": [
              "ablation/analyzers/abc_parser.py",
              "ablation/analyzers/abc_disasm.py",
              "ablation/analyzers/abc_decompiler.py"
            ]
          },
          {
            "name": "IBM AIX",
            "desc": "Parses XCOFF sections and BFF archives",
            "code": [
              "ablation/core/xcoff_parser.py",
              "ablation/core/bff_extractor.py"
            ]
          },
          {
            "name": "IBM z/OS",
            "desc": "Decode z/OS binaries and compare builds",
            "code": [
              "ablation/ibm_zos/netdata.py",
              "ablation/ibm_zos/loadmodule.py",
              "ablation/ibm_zos/relocation.py"
            ]
          },
          {
            "name": "Java/Spring",
            "desc": "Parses Java artifacts and detects deserialization gadgets",
            "code": [
              "modules/java_re.py",
              "modules/java_decompiler.py"
            ]
          },
          {
            "name": "LoongArch/nanoMIPS",
            "desc": "Decodes and analyzes LoongArch and nanoMIPS",
            "code": [
              "ablation/analyzers/loongarch_decoder.py",
              "ablation/analyzers/nanomips_decoder.py",
              "ablation/analyzers/sink_arg_classifier_loongarch64.py"
            ]
          },
          {
            "name": "PowerPC Calls",
            "desc": "Resolves PowerPC indirect calls and trampolines",
            "code": [
              "modules/ppc32_got2_resolver.py",
              "ablation/analyzers/ppc32_plt_tracer.py",
              "ablation/analyzers/ppc64_vmx_density.py"
            ]
          },
          {
            "name": "Runtime Security",
            "desc": "Audits Python, Perl, and Electron code",
            "code": [
              "ablation/analyzers/pyc_bytecode_scanner.py",
              "ablation/analyzers/perl_taint_scanner.py",
              "ablation/analyzers/electron_security_scanner.py"
            ]
          },
          {
            "name": "VPI Bridge",
            "desc": "Links VHDL and Verilog simulators",
            "code": [
              "docs/reference-modules/mixed-hdl-vpi-bridge.md",
              "docs/reference-anomalies/mixed-hdl-vpi-bridge.md"
            ]
          },
          {
            "name": "Windows Binaries",
            "desc": "Detects Windows CFG bypasses and COM hijacks",
            "code": [
              "sweeps/pe_sweep.py",
              "ablation/analyzers/cfg_bypass_detector.py",
              "ablation/analyzers/seh_chain_analyzer.py"
            ]
          }
        ]
      },
      {
        "key": "protocols",
        "title": "Protocol & Transport Analysis",
        "items": [
          {
            "name": "Agent Security",
            "desc": "Audits AI endpoints and trust chains",
            "code": [
              "modules/llm_enum.py",
              "ablation/analyzers/agent_tool_taint_scanner.py"
            ]
          },
          {
            "name": "API Security",
            "desc": "Discovers APIs and tests transport weaknesses",
            "code": [
              "modules/api_re.py"
            ]
          },
          {
            "name": "CAN Decoding",
            "desc": "Maps CAN frames using DBC metadata",
            "code": [
              "modules/can_dbc_parser.py"
            ]
          },
          {
            "name": "Nginx Security",
            "desc": "Fingerprints Nginx and probes exposed endpoints",
            "code": [
              "modules/nginx_enum.py"
            ]
          },
          {
            "name": "SPECS Verifier",
            "desc": "Verifies all 256 SPECS read counts",
            "code": [
              "ablation/analyzers/specs_protocol.py",
              "tests/test_specs_protocol.py"
            ]
          },
          {
            "name": "State Machines",
            "desc": "Reconstructs ARM64 protocol state machines",
            "code": [
              "modules/proto_fsm.py"
            ]
          },
          {
            "name": "TLS Analysis",
            "desc": "Audits TLS certificates and downgrade paths",
            "code": [
              "ablation/core/tls_analyzer.py",
              "modules/tls_enum.py"
            ]
          }
        ]
      },
      {
        "key": "ecosystems",
        "title": "Live Ecosystem Assessment",
        "items": [
          {
            "name": "Network Appliance Assessment",
            "desc": "Audits Network Appliance configurations and trust paths",
            "code": [
              "modules/ios_enum.py",
              "modules/nxos_enum.py"
            ]
          },
          {
            "name": "Industrial Protocols",
            "desc": "Discovers protocols, credentials, and lateral movement",
            "code": [
              "modules/network_analyze.py",
              "modules/net_sniffer.py"
            ]
          },
          {
            "name": "Kubernetes Security",
            "desc": "Assesses container privilege and metadata risks",
            "code": [
              "modules/docker_enum.py",
              "modules/k8s_enum.py"
            ]
          },
          {
            "name": "Malware Forensics",
            "desc": "Collects forensic artifacts and recovers memory binaries",
            "code": [
              "modules/forensics_enum.py",
              "modules/physmem_elf_vfs.py"
            ]
          },
          {
            "name": "Privilege Assessment",
            "desc": "Inventories hosts and privilege-escalation misconfigurations",
            "code": [
              "modules/process_enum.py",
              "modules/privesc_enum.py"
            ]
          },
          {
            "name": "VoIP Security",
            "desc": "Enumerates VoIP services and security weaknesses",
            "code": [
              "modules/sip_enum.py"
            ]
          }
        ]
      },
      {
        "key": "docin",
        "title": "DocIN (Exports, Diffing & Integrity)",
        "items": [
          {
            "name": "Finding Export",
            "desc": "Exports findings as YARA, SARIF, and JSON",
            "code": [
              "ablation/core/yara_generator.py",
              "ablation/export/json_export.py",
              "ablation/export/sarif.py"
            ]
          },
          {
            "name": "FORGE Gate",
            "desc": "Blocks commits with high-risk audit findings",
            "code": [
              "ablation/analyzers/forge.py"
            ]
          },
          {
            "name": "Patch Tracking",
            "desc": "Matches functions and reports patch changes",
            "code": [
              "ablation/analyzers/version_delta.py"
            ]
          },
          {
            "name": "Sequence Matching",
            "desc": "Matches functions and localizes patched windows",
            "code": [
              "ablation/analyzers/dtw_matcher.py",
              "ablation/analyzers/matrix_profile_diff.py"
            ]
          },
          {
            "name": "Structural Matching",
            "desc": "Matches functions using control-flow topology",
            "code": [
              "modules/structural_sim.py"
            ]
          },
          {
            "name": "Supply Chain",
            "desc": "Extracts library provenance into SBOM records",
            "code": [
              "modules/sbom_extractor.py",
              "modules/third_party_library_identifier.py"
            ]
          },
          {
            "name": "Threat Classification",
            "desc": "Labels findings with MITRE ATT&CK IDs",
            "code": [
              "ablation/core/attck_tagger.py"
            ]
          },
          {
            "name": "ZOE Orbital Hub & Knowledge Graph",
            "desc": "Unified ZOE allgems shell (zoe/guiai-lab/) locking 9 components in zoe/components.lock.json (graphics-environment-manager, gem-helen, brain-gem, cerotto, next-token-predictability, kevlar tool-proxy firewall & content disarm, pdf-signature-toolkit, Chalkboard, ablation) plus zoe-for-everyone.pdf.",
            "code": [
              "zoe/guiai-lab/",
              "zoe/components.lock.json",
              "zoe/paper/zoe-for-everyone.pdf"
            ]
          },
          {
            "name": "Live Custom Module Builder",
            "desc": "Scaffold, two-pass AST security validate, SHA-256 register, and run custom scanners, parsers, and taint analyzers directly during reverse engineering.",
            "code": [
              "ablation/module_builder.py"
            ]
          },
          {
            "name": "Zoe Stability & Security Safety Net",
            "desc": "NFKD homoglyph prompt firewall, ordered outbound DLP secret redaction, untrusted binary data fencing, Answer / Ask / Abstain decision gate telemetry, and SHA-384 Merkle receipts.",
            "code": [
              "ablation/zoe_stem/safety_net.py"
            ]
          },
          {
            "name": "CellGemma Bio-Binary Engine",
            "desc": "CRT/libc boilerplate mean-shift subtraction, iterative Cooper-Harvey-Kennedy CFG dominators, Edmonds-Karp min-cut, and behavioral shift indexing.",
            "code": [
              "ablation/zoe_stem/cellgemma_re.py"
            ]
          },
          {
            "name": "Headless CI/CD Automation Engine",
            "desc": "GUI-free batch CLI and HeadlessEngine Python API emitting JSON, SARIF 2.1.0, and SHA-384 Merkle receipts across 37+ architectures.",
            "code": [
              "ablation/headless.py",
              "ablation/tiers.py"
            ]
          },
          {
            "name": "Full UI & CLI Accessibility Engine",
            "desc": "WCAG AA/AAA palettes, colorblind themes, 85%-200% scaling, reduced motion, Atk screen-reader metadata, --accessible, --no-color, NO_COLOR, --json, and accessible terminal ruby-sprout emblem rendering.",
            "code": [
              "ablation/a11y_cli.py",
              "ablation/emblem.py",
              "gem-lab/gem/accessibility.py"
            ]
          }
        ]
      }
    ],
    "doc_guides": [
      {
        "key": "getting-started",
        "badge": "15-MIN GUIDE",
        "title": "Getting Started",
        "summary": "Go from installation to your first triaged vulnerability candidate on a stripped binary in 15 minutes.",
        "sections": [
          {
            "heading": "1. Install & Verify",
            "body": "Requires Python 3.10+ (Linux, macOS, or Windows). Verify your installation, Zoe safety net, accessible terminal emblem (ablation/emblem.py), and BinaryContext locally offline.",
            "code": "ablation doctor && ablation safety --json && ablation tiers"
          },
          {
            "heading": "2. Build Reusable BinaryContext (<200 ms Reload)",
            "body": "BinaryContext parses format headers, PLT/IAT tables, strings, function starts, and call edges once and caches by SHA-256 under ~/.ablation/cache/. Subsequent loads complete in under 200 ms and rebuild automatically if the binary bytes change.",
            "code": "from ablation.analyzers.binary_context import BinaryContext\nctx = BinaryContext.load_or_build('/path/to/target.so')\nprint(ctx.summary())"
          },
          {
            "heading": "3. Semantic Sweep, Triage & Flywheel Persistence",
            "body": "Query stripped binaries by vulnerability behavior in plain English, confirm callees/strings/callers, persist confirmed function names in ~/.ablation/function_names.json, and record confirmed patterns so PatternLibrary replays them across future firmware builds automatically.",
            "code": "from ablation.analyzers.corpus_builder import CorpusBuilder\nfrom ablation.analyzers.semantic_search import SemanticSearcher\ncb = CorpusBuilder()\ncb.build('/path/to/target.so', product='my-target', version='1.0')\nsearcher = SemanticSearcher('~/.ablation/func_id.db')\nsearcher.build_corpus()\nfor r in searcher.query('TLV parser without minimum length check', top_k=10):\n print(hex(r.va), r.name, f'{r.score:.3f}')"
          }
        ]
      },
      {
        "key": "architecture",
        "badge": "CORE DESIGN",
        "title": "Architecture & Why No Ghidra",
        "summary": "How BinaryContext, NativeVal typed register machines, Taint-Before-Lift, and the FORGE security gate fit together.",
        "sections": [
          {
            "heading": "End-to-End Static Pipeline",
            "body": "Binary (ELF, PE, Mach-O, XCOFF, flat ECU ROM, DEX, BEAM, SAVF) -> BinaryContext (parsed once, SHA-256 cached) -> SemanticSearcher & PatternLibrary -> SinkPropagator & SinkArgClassifier -> Interprocedural TaintTracker -> Z3 PathSolver -> BinaryLifter -> Zoe Safety Net / BYO LLM -> SARIF 2.1.0 & SHA-384 Merkle Receipts.",
            "code": "Binary -> BinaryContext -> SemanticSearcher -> SinkArgClassifier -> TaintTracker -> PathSolver -> BinaryLifter -> SARIF + SHA-384"
          },
          {
            "heading": "Why Ablation Does Not Depend on External JVM Decompilers",
            "body": "Legacy JVM-based decompilers emit text that shifts across versions and require a heavyweight JVM runtime that breaks CI pipelines. Ablation operates directly on structured, typed IR (NativeVal register slots tracking ctype, expr, is_ptr, tainted, and uses) so taint analysis runs interprocedurally across the full CFG BEFORE lifting only the functions worth reviewing.",
            "code": ""
          },
          {
            "heading": "Repository Architecture & FORGE Gate",
            "body": "ablation/core/ holds format parsers and Capstone/decoder dispatch; ablation/analyzers/ (343 .py files), modules/ (102 domain modules), and sweeps/ (14 sweeps) deliver the public RE engine (402 granular audited records across 10 audit groups in docs/capability-audit/SUMMARY.md); ablation/zoe_stem/ hosts ZoeSafetyNet, CellGemmaResidualAnalyzer, and BYO-LLM routing; ablation/zoe/ embeds the 9-component ZOE allgems orbital hub; ablation/module_builder.py enables live analyst module authoring. Every analyzer is audited under the 10-section FORGE gate with blake2b(digest_size=8) result caching.",
            "code": ""
          }
        ]
      },
      {
        "key": "cli-guide",
        "badge": "CLI & PYTHON",
        "title": "User Guide & CLI Reference",
        "summary": "Everyday commands for desktop GEM Lab, headless CI/CD fleets, custom module authoring, accessibility, and Python scripting.",
        "sections": [
          {
            "heading": "Primary CLI Entrypoints",
            "body": "Every command supports --json for machine-readable pipelines and --accessible --no-color (plus NO_COLOR / CLICOLOR=0 / ABLATION_ACCESSIBLE=1) for assistive technology.",
            "code": "ablation gui firmware.bin # Left: Ablation Lab | Right: Zoe Safety Net\nablation zoe --repl # Interactive REPL (/module /safety /tiers /sisters /os /autonomy)\nablation module create my_scan --binary fw.bin --register\nablation safety --prompt \"Inspect VA 0x401200\" --json\nablation super-re firmware.bin --json # CellGemma residual subtraction + CFG min-cut\nablation headless *.elf --sarif results.sarif # GUI-free CI/CD batch sweep + SHA-384 receipts\nablation tiers # Inspect open-access manifest & guarantees\nablation --accessible --no-color tiers # Screen-reader / NO_COLOR clean text output"
          },
          {
            "heading": "Recommended Analysis Ordering",
            "body": "Start with BinaryContext -> SemanticSearcher (locate candidates by behavior) -> FuncProfiler (annotate call-site argument registers and flag sinks) -> SinkArgClassifier (discard provably safe RODATA_CONST sites) -> TaintTracker (interprocedural depth=4) -> PathSolver (Z3 branch satisfiability) -> BinaryLifter.with_taint() -> SARIF 2.1.0 export.",
            "code": "from ablation.analyzers.taint_tracker_arm64 import ARM64TaintTracker\nfrom ablation.analyzers.binary_lifter import BinaryLifter\nfindings = ARM64TaintTracker.from_path_full('/path/to/fw').run_interprocedural()\nprint(BinaryLifter.from_context(ctx).with_taint(findings).lift_function(findings[0].sink_va))"
          },
          {
            "heading": "Cross-Version Firmware Patch Diffing",
            "body": "Match stripped functions across builds and vendors even when addresses shift or bounds checks are inserted, using DTWMatcher, STOMP MatrixProfileDiff, and 3-stage VersionDelta.",
            "code": "from ablation.analyzers.structural import VersionDelta\ndelta = VersionDelta.from_paths('/path/to/v1.elf', '/path/to/v2.elf')\ndelta.report()"
          }
        ]
      },
      {
        "key": "decompiler-concepts",
        "badge": "3-STAGE STACK",
        "title": "Decompiler vs. IR Lifter & ISA Tiers",
        "summary": "Clear boundary between machine disassembly, architecture-neutral IR lifting, and structured decompilation across 37+ targets.",
        "sections": [
          {
            "heading": "The Three-Stage Pipeline",
            "body": "Stage 1 decodes raw bytes into instructions and basic blocks. Stage 2 (IR Lifter) translates architecture-specific semantics into explicit register, memory, flag, and control-flow operations. Stage 3 (Decompiler / Structurizer) applies SSA, dominator-based loop structuring (if/while/for), and typed expressions to emit readable pseudo-C.",
            "code": "Machine Bytes -> [1. Disassembler] -> Assembly -> [2. IR Lifter] -> Typed IR CFG -> [3. Structurizer / SSA] -> Pseudo-C"
          },
          {
            "heading": "ISA Backend Coverage Tiers",
            "body": "Full CFG + NativeVal + Taint: ARM64, x86-64. Structural CFG + Calling-Convention Seeds: ARM32, Thumb-2, MIPS32/64, nanoMIPS, PPC32/64/VLE/476, RISC-V 32/64, x86-32, LoongArch64, Alpha AXP, PA-RISC, S/390. Structural + Dominator Structurizer: SH-2A, TriCore, C166/C167, M68K/CPU32, C28x, M88K, V850/RH850. Runtime/Bytecode Lifters: Android DEX+JNI, Java .class/JAR, HarmonyOS ArkTS ABC, Erlang BEAM, MicroPython .mpy, Python .pyc, IBM TIMi SAVF, TclPro.",
            "code": ""
          }
        ]
      },
      {
        "key": "module-builder",
        "badge": "LIVE AUTHORING",
        "title": "Live Custom Module Builder & FORGE",
        "summary": "Build, AST-verify, SHA-256 register, and execute your own reverse-engineering modules mid-session with zero untrusted extensions.",
        "sections": [
          {
            "heading": "Scaffold & Register While Analyzing",
            "body": "Instead of fetching unverified third-party code, Ablation lets analysts generate typed scanner, parser, taint, or analyzer templates pre-bound to the active binary via CLI (ablation module), interactive REPL (/module), or GEM Lab (Alt+M).",
            "code": "ablation module create custom_tlv --template scanner --binary firmware.bin --register\nablation module validate ~/.ablation/modules/custom_tlv.py --json\nablation module list --json"
          },
          {
            "heading": "Two-Pass AST Security Validator & Fail-Closed Registry",
            "body": "Every analyst module is statically validated before registration: blocks forbidden imports and aliases (subprocess, socket, ctypes, os.system), star imports, dynamic eval/exec/getattr, and dunder traversal (__dict__, __class__, __subclasses__, __globals__). Approved modules are pinned by SHA-256 inside an fcntl-locked atomic registry.json.",
            "code": ""
          }
        ]
      },
      {
        "key": "safety-manual",
        "badge": "ISO 26262 TCL3",
        "title": "Zoe Safety Manual & TCL3 Qualification",
        "summary": "Standalone ISO 26262 Part 8 Clause 11 Safety Manual covering 16 TCL3-qualified taint engines plus ZoeSafetyNet's documented safety background.",
        "sections": [
          {
            "heading": "Zoe Stability & Security Safety Net (5 Pillars)",
            "body": "1) Refusal boundary separating safe guidance from unsafe compliance; 2) Answer / Ask / Abstain decision gate preventing premature guesses when evidence ties or is missing; 3) Multi-check abstention arbitration; 4) Constitutional & Prompt-Injection Firewall (NFKD homoglyph normalization, untrusted binary data fencing, shell=False, loopback SSRF checks, ordered outbound DLP secret redaction); 5) Thread-safe CNSA 2.0 SHA-384 Merkle Receipt Chain.",
            "code": "ablation safety --prompt \"Audit strcpy at 0x401200\" --binary target.elf --json"
          },
          {
            "heading": "ISO 26262 TCL3 Scope (16 Engines + 85% Coverage Gate)",
            "body": "Covers ARM32, ARM64, MIPS32, MIPS64, PPC32, PPC64, RH850, TriCore, V850, x86-64, x86-32, RISC-V 32, RISC-V 64, LoongArch64, LA64MaxNotMinScanner, and WindowsPoolTaintTracker with an enforced fail_under=85% statement coverage gate (93/93 TCL3 checks PASS) and mandatory byte-verification before reporting any confirmed finding.",
            "code": ""
          },
          {
            "heading": "BYO LLM / External Agent Risk Boundary & 7 Constitutional Flags",
            "body": "External LLMs or CLI agents execute under user-supplied credentials and policy at the user's own risk (agent_execution_mode=byo_user_agent, user_agent_own_risk=True) while Ablation supplies the reverse-engineering utility and Zoe's safety net. Globally enforced invariants: advisory_only=True, clinical_action_authorized=False, cure_claim=False, wet_lab_validation_required=True, sentience_claimed=False, zoe_clone_claimed=False, l5_agi_qualified=False, external_actions=0.",
            "code": ""
          },
          {
            "heading": "Embedded ZOE allgems Hub & 9 Locked Components (ablation/zoe/)",
            "body": "zoe/guiai-lab/ integrates the Cognitive Field, Bayesian notebook, and replayable SHA-256 knowledge graph while pointing ZOE_ABLATION_ROOT to host ablation/ and gem-lab/. zoe/components.lock.json locks 9 upstream components: graphics-environment-manager, gem-helen, brain-gem, cerotto, next-token-predictability, kevlar (tool-proxy firewall and content disarm), pdf-signature-toolkit, Chalkboard, and ablation, documented in zoe/paper/zoe.pdf and zoe/paper/zoe-for-everyone.pdf.",
            "code": "PYTHONPATH=zoe/guiai-lab python3 -m guiai.gem zoe --module unified"
          }
        ]
      },
      {
        "key": "standards",
        "badge": "32/32 MET (8 FRAMEWORKS)",
        "title": "8 Standards Compliance Matrix",
        "summary": "Mapped across 8 external frameworks (ISO 26262, NIST SP 800-218 SSDF, NIST SP 800-160, CISA Secure by Design, NSA/CISA ESF & SBOM, MIL-HDBK-115C, AUTOSAR/ACT, and DoWI 8430.01): all 32 control rows in docs/standards-ablation.md Section 10 are MET (31 MET plus 1 MET ELF scope; source document retains an earlier 29-item baseline summary), with 0 gaps.",
        "standards_rows": [
          {
            "id": "ISO-TCL3-TEST",
            "requirement": "Exhaustive test suite",
            "source": "ISO 26262 Part 8",
            "practice": "tests/: 408+ tests; 85.29% TCL3-scope coverage; fail_under=85 gate active",
            "status": "MET"
          },
          {
            "id": "ISO-TCL3-REG",
            "requirement": "Regression test suite",
            "source": "ISO 26262 Part 8",
            "practice": "All tests run on every commit",
            "status": "MET"
          },
          {
            "id": "ISO-TCL3-KA",
            "requirement": "Known anomalies list",
            "source": "ISO 26262 Part 8",
            "practice": "docs/reference-anomalies/: 21 catalog files (16 per-ISA taint trackers + 5 specialized catalogs); conformance tests cover documented anomalies.",
            "status": "MET"
          },
          {
            "id": "ISO-TCL3-SM",
            "requirement": "Safety manual",
            "source": "ISO 26262 Part 8",
            "practice": "docs/safety-manual.md v1.0.0 committed; Section 2.5 of this document",
            "status": "MET"
          },
          {
            "id": "ISO-TCL3-PLAN",
            "requirement": "Qualification plan",
            "source": "ISO 26262 Part 8",
            "practice": "This document",
            "status": "MET"
          },
          {
            "id": "ISO-COV-STMT",
            "requirement": "85% statement coverage (taint)",
            "source": "ISO 26262 Part 6",
            "practice": "[tool.coverage] fail_under=85 in pyproject.toml; 85.29% achieved (tests/test_taint_labeled_coverage.py)",
            "status": "MET"
          },
          {
            "id": "SSDF-PO1",
            "requirement": "Secure dev infrastructure",
            "source": "NIST SP 800-218 PO.1",
            "practice": "Documented in workspace engineering guide",
            "status": "MET"
          },
          {
            "id": "SSDF-PO3",
            "requirement": "Secure toolchain",
            "source": "NIST SP 800-218 PO.3",
            "practice": "gh CLI only; FORGE gate",
            "status": "MET"
          },
          {
            "id": "SSDF-PS1",
            "requirement": "Source integrity",
            "source": "NIST SP 800-218 PS.1",
            "practice": "Single-account GitHub",
            "status": "MET"
          },
          {
            "id": "SSDF-PW1",
            "requirement": "Secure design",
            "source": "NIST SP 800-218 PW.1",
            "practice": "SAFE CODE audit",
            "status": "MET"
          },
          {
            "id": "SSDF-PW5",
            "requirement": "Secure coding",
            "source": "NIST SP 800-218 PW.5",
            "practice": "Type annotations, no bare except",
            "status": "MET"
          },
          {
            "id": "SSDF-PW7",
            "requirement": "Code review",
            "source": "NIST SP 800-218 PW.7",
            "practice": "FORGE + SAFE CODE",
            "status": "MET"
          },
          {
            "id": "SSDF-PW8",
            "requirement": "Security testing",
            "source": "NIST SP 800-218 PW.8",
            "practice": "43 ABI conformance tests in tests/conformance/ (RH850 + TriCore)",
            "status": "MET"
          },
          {
            "id": "SSDF-RV1",
            "requirement": "Ongoing vuln ID",
            "source": "NIST SP 800-218 RV.1",
            "practice": "scripts/monitor-supply-chain.sh (pip-audit weekly; JSON report to docs/supply-chain-reports/)",
            "status": "MET"
          },
          {
            "id": "SP160-AE",
            "requirement": "Assurance evidence",
            "source": "NIST SP 800-160",
            "practice": "Byte-verify + PathSolver + tests",
            "status": "MET"
          },
          {
            "id": "SP160-TB",
            "requirement": "Trust boundaries",
            "source": "NIST SP 800-160",
            "practice": "Binary load boundary; findings manual-verified",
            "status": "MET"
          },
          {
            "id": "CISA-SBD1",
            "requirement": "Own security outcomes",
            "source": "CISA Secure by Design",
            "practice": "False negatives = CRITICAL defects",
            "status": "MET"
          },
          {
            "id": "CISA-SBD2",
            "requirement": "Transparency",
            "source": "CISA Secure by Design",
            "practice": "FORGE cache + docs/ai-provenance-log.md committed; version log in CHANGELOG",
            "status": "MET"
          },
          {
            "id": "CISA-SBD3",
            "requirement": "Leadership",
            "source": "CISA Secure by Design",
            "practice": "SAFE CODE is mandatory, not advisory",
            "status": "MET"
          },
          {
            "id": "ESF-DEV-SRC",
            "requirement": "Source integrity",
            "source": "NSA/CISA ESF",
            "practice": "Single-account; local-only findings",
            "status": "MET"
          },
          {
            "id": "ESF-DEV-DEP",
            "requirement": "Dependency verification",
            "source": "NSA/CISA ESF",
            "practice": "requirements/hashed.txt committed pip-compile --generate-hashes; scripts/generate-lockfile.sh for refresh",
            "status": "MET"
          },
          {
            "id": "ESF-SBOM",
            "requirement": "Software bill of materials",
            "source": "NSA/CISA SBOM",
            "practice": "docs/sbom/ablation-sbom.json committed; scripts/generate-sbom.sh for refresh",
            "status": "MET"
          },
          {
            "id": "MHB-PLAN",
            "requirement": "RE planning",
            "source": "MIL-HDBK-115C Sec 4",
            "practice": "Structured session files (SESSION.md and per-target SESSION_[target].md) enforce MIL-HDBK-115C Section 4 planning.",
            "status": "MET"
          },
          {
            "id": "MHB-STATIC",
            "requirement": "Static analysis ordering",
            "source": "MIL-HDBK-115C Sec 5",
            "practice": "SemanticSearcher first rule",
            "status": "MET"
          },
          {
            "id": "MHB-DYNAMIC",
            "requirement": "Dynamic confirmation",
            "source": "MIL-HDBK-115C Sec 6",
            "practice": "DynamicSandbox ELF only; PE support deferred",
            "status": "MET ELF scope"
          },
          {
            "id": "MHB-DOC",
            "requirement": "RE documentation",
            "source": "MIL-HDBK-115C Sec 7",
            "practice": "Session files + retrospective",
            "status": "MET"
          },
          {
            "id": "MHB-ANOMALY",
            "requirement": "Anomaly documentation",
            "source": "MIL-HDBK-115C Sec 7",
            "practice": "docs/reference-anomalies/: 21 catalog files (16 per-ISA taint trackers + 5 specialized catalogs) with workarounds.",
            "status": "MET"
          },
          {
            "id": "ACT-001",
            "requirement": "ABI conformance tests",
            "source": "ISO 26262 / ACT",
            "practice": "43 tests in tests/conformance/ (RH850 and TriCore ABIs verified)",
            "status": "MET"
          },
          {
            "id": "DPR-001",
            "requirement": "Dependency hashing",
            "source": "NSA/CISA SBOM",
            "practice": "requirements/hashed.txt committed; scripts/generate-lockfile.sh for refresh",
            "status": "MET"
          },
          {
            "id": "DPR-003",
            "requirement": "Account verification",
            "source": "NIST SSDF PS.1",
            "practice": "scripts/verify-account.sh (checks active gh account = Ablation-Tool before push)",
            "status": "MET"
          },
          {
            "id": "DOWI-AI-SEC",
            "requirement": "Security validation of AI-generated code",
            "source": "DoWI 8430.01",
            "practice": "FORGE gate validates AI-written modules; docs/ai-provenance-log.md committed",
            "status": "MET"
          },
          {
            "id": "DOWI-SUPPLY",
            "requirement": "Supply chain monitoring and disclosure",
            "source": "DoWI 8430.01",
            "practice": "scripts/monitor-supply-chain.sh (pip-audit; weekly cron; JSON report to docs/supply-chain-reports/)",
            "status": "MET"
          }
        ],
        "sections": []
      },
      {
        "key": "transparency-anomalies",
        "badge": "21 ANOMALIES",
        "title": "Audit Transparency & 21 Known Anomalies",
        "summary": "21 published Known-Anomaly catalogs across 16 per-ISA taint trackers plus C166 CFG, C166 execution, cross-layer DEX/JNI taint, mixed HDL VPI bridge, and Xilinx WDB waveform recovery.",
        "anomalies_rows": [
          {
            "slug": "arc-taint-tracker",
            "title": "ARCTaintTracker",
            "ids": [
              "ARC-KA-001",
              "ARC-KA-002",
              "ARC-KA-003",
              "ARC-KA-004"
            ],
            "summary": "Documents 4 known analytical conditions and mitigations for ARCTaintTracker: Partial ARCDecoder coverage; has_full_decode flag must be checked; 16-bit compact instruction handling limited; Indirect JL/JLR calls not followed interprocedurally (plus 1 more)."
          },
          {
            "slug": "arm32-taint-tracker",
            "title": "ARM32TaintTracker",
            "ids": [
              "ARM32-KA-001",
              "ARM32-KA-002",
              "ARM32-KA-003",
              "ARM32-KA-004",
              "ARM32-KA-005",
              "RH850-KA-004",
              "TRICORE-KA-002",
              "V850-KA-005"
            ],
            "summary": "Documents 8 known analytical conditions and mitigations for ARM32TaintTracker: Thumb/ARM interworking false negatives when thumb_funcs is incomplete; IT block condition codes not modelled; conditional sink calls not suppressed; Indirect BLX register calls not followed interprocedurally (plus 2 more)."
          },
          {
            "slug": "arm64-taint-tracker",
            "title": "ARM64TaintTracker",
            "ids": [
              "ARM64-KA-001",
              "ARM64-KA-002",
              "ARM64-KA-003",
              "ARM64-KA-004",
              "ARM64-KA-005",
              "RH850-KA-004",
              "TRICORE-KA-002"
            ],
            "summary": "Documents 7 known analytical conditions and mitigations for ARM64TaintTracker: from_path misses functions in stripped binaries; Indirect BLR calls not followed interprocedurally; SVE / NEON vector registers not tracked (plus 2 more)."
          },
          {
            "slug": "c166-cfg",
            "title": "C166 CFG and Direct Xrefs",
            "ids": [],
            "summary": "False negative: unseeded entry points. Interrupt vectors, callbacks reached only through computed tables, and code entered by another runtime are absent unless supplied as entries. Use IVT evidence, direct-call targets, and target-specific tables as additional seeds. False positive: shared tails."
          },
          {
            "slug": "c166-execution",
            "title": "Bounded C166 Execution and CAN",
            "ids": [],
            "summary": "The interpreter covers a focused instruction subset. Unsupported opcodes fail; they do not execute as NOPs. JMPI requires a validated target model and otherwise fails."
          },
          {
            "slug": "cross-layer-taint",
            "title": "CrossLayerTaintAnalyzer",
            "ids": [
              "CLT-KA-001",
              "CLT-KA-002",
              "CLT-KA-003",
              "CLT-KA-004",
              "CLT-KA-005",
              "CLT-KA-006"
            ],
            "summary": "Documents 6 known analytical conditions and mitigations for CrossLayerTaintAnalyzer: Shard-local method indices; Obfuscated or indirect DEX dispatch; Register-only native argument propagation (plus 3 more)."
          },
          {
            "slug": "loongarch64-taint-tracker",
            "title": "LoongArch64TaintTracker",
            "ids": [
              "LA64-KA-001",
              "LA64-KA-002",
              "LA64-KA-003",
              "LA64-KA-004",
              "LA64-KA-005"
            ],
            "summary": "Documents 5 known analytical conditions and mitigations for LoongArch64TaintTracker: from_path misses functions in stripped binaries without eh_frame; KASAN/KCOV instrumentation produces false edges without stripping; LSX/LASX vector instructions decoded as.word; taint through vectors lost (plus 2 more)."
          },
          {
            "slug": "mips32-taint-tracker",
            "title": "MIPS32TaintTracker",
            "ids": [
              "ARM64-KA-004",
              "MIPS32-KA-001",
              "MIPS32-KA-002",
              "MIPS32-KA-003",
              "MIPS32-KA-004",
              "MIPS32-KA-005",
              "RH850-KA-004",
              "TRICORE-KA-002"
            ],
            "summary": "Documents 8 known analytical conditions and mitigations for MIPS32TaintTracker: O32 mandatory argument homing produces false negatives when stack taint is not tracked; Branch delay slots handled but only for the direct path; Indirect JR/JALR calls not followed interprocedurally (plus 2 more)."
          },
          {
            "slug": "mips64-taint-tracker",
            "title": "MIPS64TaintTracker",
            "ids": [
              "MIPS32-KA-005",
              "MIPS64-KA-001",
              "MIPS64-KA-002",
              "MIPS64-KA-003",
              "MIPS64-KA-004",
              "MIPS64-KA-005"
            ],
            "summary": "Documents 6 known analytical conditions and mitigations for MIPS64TaintTracker: N64 extended argument registers alias to Capstone t-register names; Stack taint not tracked; buffer-passing flows produce false negatives; Indirect JALR calls not followed interprocedurally (plus 2 more)."
          },
          {
            "slug": "mixed-hdl-vpi-bridge",
            "title": "Mixed HDL VPI Bridge",
            "ids": [],
            "summary": "The bridge requires matching timestamp events in both simulations. Without them, exact peer files cannot be produced and a timeout is expected. cbNextSimTime can run before a timestep's new values settle. The implementation therefore advances with it but exchanges in cbReadWriteSynch."
          },
          {
            "slug": "nanomips-taint-tracker",
            "title": "NanoMIPSTaintTracker",
            "ids": [
              "NANOMIPS-KA-001",
              "NANOMIPS-KA-002",
              "NANOMIPS-KA-003",
              "NANOMIPS-KA-004"
            ],
            "summary": "Documents 4 known analytical conditions and mitigations for NanoMIPSTaintTracker: Conservative fallback path marks all $a0-$a3 tainted; produces false positives; P48 (48-bit) instruction encoding not fully modelled; Indirect JALRC calls not followed interprocedurally (plus 1 more)."
          },
          {
            "slug": "ppc32-taint-tracker",
            "title": "PPC32TaintTracker",
            "ids": [
              "PPC32-KA-001",
              "PPC32-KA-002",
              "PPC32-KA-003",
              "PPC32-KA-004",
              "PPC32-KA-005"
            ],
            "summary": "Documents 5 known analytical conditions and mitigations for PPC32TaintTracker: Stack buffer taint not tracked; buffer-passing flows produce false negatives; Unresolved GOT2 internal function pointers treated as clobbering calls; LIEF relocation bug silently drops PLT entries on Huawei-specific binaries (plus 2 more)."
          },
          {
            "slug": "ppc64-taint-tracker",
            "title": "PPC64TaintTracker",
            "ids": [
              "PPC64-KA-001",
              "PPC64-KA-002",
              "PPC64-KA-003",
              "PPC64-KA-004",
              "PPC64-KA-005"
            ],
            "summary": "Documents 5 known analytical conditions and mitigations for PPC64TaintTracker: ELFv1 function descriptors (.opd) require symbol-table resolution; TOC pointer (r2) not emulated; GOT-relative sink resolution limited; Stack taint not tracked; buffer-passing flows produce false negatives (plus 2 more)."
          },
          {
            "slug": "rh850-taint-tracker",
            "title": "RH850TaintTracker",
            "ids": [
              "RH850-KA-001",
              "RH850-KA-002",
              "RH850-KA-003",
              "RH850-KA-004",
              "RH850-KA-005"
            ],
            "summary": "Documents 5 known analytical conditions and mitigations for RH850TaintTracker: Custom decoder opcode gaps produce false negatives; CALLT / interrupt / trap entry points break taint chains; Vtable dispatch indirect call through vtable pointer not tracked (plus 2 more)."
          },
          {
            "slug": "riscv32-taint-tracker",
            "title": "RISCV32TaintTracker",
            "ids": [
              "RISCV32-KA-001",
              "RISCV32-KA-002",
              "RISCV32-KA-003",
              "RISCV32-KA-004",
              "RISCV32-KA-005"
            ],
            "summary": "Documents 5 known analytical conditions and mitigations for RISCV32TaintTracker: Capstone 5.x required; silent decode failure on older versions; HiSilicon custom opcodes require ext_decoder; missed without it; RVC compressed instructions supported but ldmia/stmia multi-reg not tracked through memory (plus 2 more)."
          },
          {
            "slug": "riscv64-taint-tracker",
            "title": "RISCV64TaintTracker",
            "ids": [
              "RISCV32-KA-001",
              "RISCV64-KA-001",
              "RISCV64-KA-002",
              "RISCV64-KA-003",
              "RISCV64-KA-004",
              "RISCV64-KA-005"
            ],
            "summary": "Documents 6 known analytical conditions and mitigations for RISCV64TaintTracker: Capstone 5.x required; silent decode failure on older versions; RVC compressed instruction coverage is best-effort for RV64C variants; Indirect JALR calls not followed interprocedurally (plus 2 more)."
          },
          {
            "slug": "tricore-taint-tracker",
            "title": "TriCoreTaintTracker",
            "ids": [
              "TRICORE-KA-001",
              "TRICORE-KA-002",
              "TRICORE-KA-003",
              "TRICORE-KA-004",
              "TRICORE-KA-005"
            ],
            "summary": "Documents 5 known analytical conditions and mitigations for TriCoreTaintTracker: Return-value aliasing across call chains not modelled; No loop fixpoint; second-iteration taint not propagated; ELF mode requires symbols; flat ROM interprocedural uses caller-supplied boundaries (plus 2 more)."
          },
          {
            "slug": "v850-taint-tracker",
            "title": "V850TaintTracker",
            "ids": [
              "RH850-KA-001",
              "RH850-KA-004",
              "TRICORE-KA-002",
              "V850-KA-001",
              "V850-KA-002",
              "V850-KA-003",
              "V850-KA-004",
              "V850-KA-005"
            ],
            "summary": "Documents 8 known analytical conditions and mitigations for V850TaintTracker: GCC double=64-bit ABI mismatches GHS/IAR firmware false positives; GHS symbol mangling not normalised; sources and sinks not matched; No flat ROM support; raises on bare binary input (plus 2 more)."
          },
          {
            "slug": "windows-pool-taint-tracker",
            "title": "WindowsPoolTaintTracker",
            "ids": [
              "WINPOOL-KA-001",
              "WINPOOL-KA-002",
              "WINPOOL-KA-003",
              "WINPOOL-KA-004"
            ],
            "summary": "Documents 4 known analytical conditions and mitigations for WindowsPoolTaintTracker: Register-identity heuristic produces false positives when size register is reused; 200-instruction forward window may miss allocation-to-copy pairs in large functions; Dynamic-resolve drivers with zero IAT produce no findings (plus 1 more)."
          },
          {
            "slug": "x86-32-taint-tracker",
            "title": "X86_32TaintTracker",
            "ids": [
              "X8632-KA-001",
              "X8632-KA-002",
              "X8632-KA-003",
              "X8632-KA-004",
              "X8632-KA-005"
            ],
            "summary": "Documents 5 known analytical conditions and mitigations for X86_32TaintTracker: Intraprocedural only; interprocedural taint not followed into callees; FPO functions not found by prologue scan; use from_context; GOT-base ebx in PIC binaries not emulated (plus 2 more)."
          },
          {
            "slug": "xilinx-wdb",
            "title": "Streaming Xilinx WDB",
            "ids": [],
            "summary": "The legacy two-section layout has no embedded Xilinx ISim DBG 006 database. Root indices and storage IDs are therefore not signal names and must not be presented as such. The newer three-section path is event-only. It does not reproduce the full modern DBG/RTTI name/type mapping; use the pinned full reader for that profile."
          }
        ],
        "sections": [
          {
            "heading": "Five Shared Static-Analysis Boundaries",
            "body": "1) Loop fixpoint widening after bounded passes; 2) Register-indirect calls require VtableResolver or manual callee confirmation; 3) Stack-buffered taint (supplement with SinkArgClassifier); 4) Vector/SIMD register transfers (NEON, LSX/LASX, VFP); 5) Unrecognized opcodes fall back conservatively. Never cite zero taint findings as sole proof of safety without checking the target's anomaly guide.",
            "code": ""
          }
        ]
      },
      {
        "key": "workflows",
        "badge": "9 PLAYBOOKS",
        "title": "End-to-End Reverse Engineering Workflows",
        "summary": "9 reproducible playbooks spanning stripped firmware, appliance firmware encryption recovery, Android DEX+JNI, CERN C166/SPECS verification, Go binaries, cross-version diffs, cryptography, source audits, and KASAN validation.",
        "workflows_rows": [
          {
            "slug": "android-reverse-engineering",
            "title": "Android Cross-Layer Analysis Tutorial",
            "summary": "This tutorial walks through an authorized static review of an Android APK or XAPK, from initial inventory to JNI mapping, cross-layer taint analysis, and manual confirmation. It is intended for a first end-to-end analysis."
          },
          {
            "slug": "cern-reverse-engineering-toolchain",
            "title": "CERN Reverse-Engineering and Verification Toolchain",
            "summary": "This workflow combines five capabilities built during the CERN analysis: exhaustive SPECS RTL verification, C166 control-flow/xref recovery, bounded C166/CAN execution, mixed VHDL/SystemVerilog simulation, and streaming Xilinx WDB event recovery."
          },
          {
            "slug": "cross-version",
            "title": "Binary Diffing & Patch Tracking",
            "summary": "Find the corresponding function across binary releases, inspect normalized instruction changes, and carry reviewed names forward only when the match is credible."
          },
          {
            "slug": "crypto",
            "title": "Crypto Analysis Workflow",
            "summary": "Three use cases: encrypted firmware extraction, key material detection in binaries, and cryptographic posture auditing of live or post-compromise systems."
          },
          {
            "slug": "appliance-firmware",
            "title": "Appliance Firmware Audit Workflow",
            "summary": "Two-layer encrypted appliance firmware workflow: recovers 64-byte repeating XOR keys from erased NAND bias using Index of Coincidence spikes, decrypts inner RC4 partitions via recovered PKCS#1 keys, and checks extracted certificates against known key fingerprints."
          },
          {
            "slug": "go-binaries",
            "title": "Go Binary Analysis",
            "summary": "Recover function names and addresses from Go's runtime metadata, enrich semantic descriptions, and reconstruct command dispatch and message framing in supported Go binaries."
          },
          {
            "slug": "kasan-oracle",
            "title": "KASAN Finding Validation",
            "summary": "Use a KASAN-instrumented debug kernel build to generate candidates, then independently verify each candidate in the corresponding stripped production build."
          },
          {
            "slug": "source-code-audit",
            "title": "Source Code Audit Workflow",
            "summary": "How to use Ablation's source analyzers to go from a git repository to confirmed, disclosure-ready findings with minimal wasted reads."
          },
          {
            "slug": "vuln-hunting",
            "title": "Vulnerability Hunting Workflow",
            "summary": "Ablation's core workflow starts from a stripped binary with no symbols and ends with a confirmed, disclosure-ready finding. Follow it after completing Getting Started."
          }
        ],
        "sections": []
      },
      {
        "key": "faq",
        "badge": "FAQ & ANNUAL LICENSE",
        "title": "FAQ, Supported Formats & Annual License",
        "summary": "Answers on static analysis, supported binary/container formats, Windows PE, encrypted firmware, Zoe's BYO-agent safety boundary, GEM shared workspace, and the Ablation Home, Essential, Expert & Ultimate licenses ($2,499 to $39,999 / yr).",
        "sections": [
          {
            "heading": "Supported Input Formats & Containers",
            "body": "ELF (32/64-bit across all supported ISAs), Windows PE (.exe, .dll, .sys with 7 dedicated analyzers for CFG, SafeSEH, ETW, RPC, COM, kernel pool, BYOVD), Mach-O, IBM AIX XCOFF32/64 & BFF, IBM z/OS NETDATA, IBM TIMi QSYS SAVF, HP-UX SOM, flat ECU ROMs, Android APK/DEX, Java .class/JAR, HarmonyOS ArkTS .abc, Erlang BEAM, MicroPython .mpy, Python .pyc, Mac PEF, Xilinx Versal PDI/ZynqMP BOOT.BIN, JFFS2, bFLT, CAEN ASCII-Hex, SquashFS, CramFS, and PAK archives.",
            "code": ""
          },
          {
            "heading": "How Is Ablation Licensed?",
            "body": "Ablation ships across four annual workstation editions: Ablation Home ($2,499/yr non-commercial), Ablation Essential ($6,999/yr commercial x86-64/ARM64), Ablation Expert ($19,999/yr air-gapped 6-pack + CellGemma), and Ablation Ultimate ($39,999/yr all 37+ local ISAs + Headless SARIF CI/CD), plus Teams Collaboration (+$4,999/yr) and Floating Seat Servers (+$9,999/yr). One unified Ablation + GEM installer (CLI Only also supported) includes 135 curated capabilities (402 audited records), 343 analyzers, 620 module reference documents, GEM Lab (gem launch --no-agent, gem state -> gem begin -> gem emit), CellGemma CFG min-cut, live Alt+M AST module builder, and ZoeSafetyNet. For licensing or engineering inquiries, email ablation@nuclide-research.com or zoe@nuclide-research.com."
          },
          {
            "heading": "Can Ablation Analyze Encrypted Firmware?",
            "body": "Yes: EntropyMapper locates high-entropy encrypted or compressed regions (H > 7.5), XorKeyRecoverer performs known-plaintext recovery against ELF/gzip headers, CryptoAuditor detects weak ciphers and ECB/zero-IV misuse, and HashAlgoDiscriminator identifies SHA/crypto constant tables in .rodata.",
            "code": ""
          }
        ]
      }
    ],
    "reference_modules": [
      {
        "slug": "8051-isa-modeling",
        "title": "8051 ISA Modeling",
        "summary": "Model Intel MCS-51 / Enhanced 8051 (CC254x) instruction semantics, memory spaces, SFR layout, computed-call idiom, bank-aware address resolution, and AES co-processor access patterns: enabling static analysis of TI BLE-stack firmware without a symbol table."
      },
      {
        "slug": "TEMPLATE",
        "title": "Module Reference Template",
        "summary": "Standard reference-module documentation template defining module purpose, capabilities, API usage, and verification notes."
      },
      {
        "slug": "accessible-volume",
        "title": "Answer / Ask / Abstain Decision Gate",
        "summary": "A selected token or generated response records an outcome, not the shape of the forecast that produced it. Lab selections and evidence need a reproducible breadth measurement that can be compared across time without claiming correctness or safety."
      },
      {
        "slug": "additional-api-protocols",
        "title": "Additional API Protocols",
        "summary": "Enumerate and attack GraphQL, gRPC, SOAP/WSDL, JSON-RPC, and WebSocket interfaces: running introspection queries, server reflection, WSDL retrieval, method listing, and WebSocket upgrade detection against non-REST API surfaces that standard HTTP scanning tools do not cover."
      },
      {
        "slug": "additional-industrial-debug-probes",
        "title": "Additional Industrial and Debug Probes",
        "summary": "Probe BACnet building automation controllers, EtherNet/IP industrial PLCs, and exposed debugger interfaces: sending unauthenticated I-Am/ListIdentity/handshake requests to confirm whether industrial control systems or runtime debuggers are reachable from untrusted network segments."
      },
      {
        "slug": "affine-mapping-analysis",
        "title": "Affine Mapping Analysis",
        "summary": "Recover XOR encryption keys from firmware blobs using three attack modes: Known Plaintext Attack against a firmware magic-byte dictionary, Index of Coincidence spike detection for sparse flash images, and frequency analysis against an x86-64 opcode distribution: then verify the recovered cipher's linear structure using a white-box affine map reconstruction over GF(2)."
      },
      {
        "slug": "agent-authority-audit",
        "title": "AgentAuthorityAudit",
        "summary": "Map agent capability scope and flag authority surplus. An agent binary that calls an LLM API but also imports system(), execve(), or WriteProcessMemory has more authority than its task requires. No prior Ablation module compared the agent's inferred role against its imported capability set."
      },
      {
        "slug": "agent-observability-audit",
        "title": "AgentObservabilityAudit",
        "summary": "Detect LLM agent runtimes that lack the logging, human-in-the-loop checkpoints, and kernel audit trail needed to reconstruct what actions the agent took."
      },
      {
        "slug": "agent-protocol-exposure",
        "title": "Agent Protocol Exposure",
        "summary": "Enumerate unauthenticated agentic API surfaces on exposed LLM inference endpoints: detecting /v1/assistants, /v1/agents, /v1/threads, /v1/runs, and /v1/tools endpoints accessible without authorization, identifying dangerous tool types computer_use, bash, file_search, code_interpreter loaded into active assistants, probing tool-calling acceptance at the inference layer, and confirming whether the assistants API requires authentication before exposing tool capability definitions."
      },
      {
        "slug": "agent-tool-grammar-fuzzer",
        "title": "Agent Tool Grammar Fuzzer",
        "summary": "Atheris-based grammar fuzzer targeting prompt injection via poisoned Tool Protocol tool schemas. Attack surface: description fields rendered verbatim into LLM context, name fields used in routing, inputSchema property descriptions injected into tool-call reasoning, and cross-server exfiltration Server A description reads Server B output."
      },
      {
        "slug": "agent-tool-surface-enumerator",
        "title": "AgentToolSurfaceEnumerator",
        "summary": "Extract and classify the tool definitions that an LLM agent registers, directly from the binary's rodata. AgentAuthorityAudit checks for capability categories by import table."
      },
      {
        "slug": "agent-tool-taint-scanner",
        "title": "Agent Tool Taint Scanner",
        "summary": "Appliance Fleet Manager v8.0.0 ships an AI/Tool Protocol stack (ai/agent/agent_framework/). Two confirmed findings required manual source analysis because no automated scanner existed: FMG-AI-1 CWE-214, MEDIUM, tool-protocol.py serializes request.COOKIES to JSON and passes it as --cookies CLI argument to /usr/bin/web-agent-server."
      },
      {
        "slug": "ai-control-indicators",
        "title": "AIControlIndicators",
        "summary": "Binaries containing AI-generated code show elevated vulnerability rates compared to human-written code. Flagging these binaries early prioritizes reviewer effort."
      },
      {
        "slug": "aix-bff-extractor",
        "title": "AixBffExtractor / XCOFF32Info",
        "summary": "Extract XCOFF binaries from AIX installp BFF archives by magic-scan, and enumerate dangerous imports directly from the XCOFF32 loader section: without needing AIX or a working pax(1)."
      },
      {
        "slug": "aix-big-ar-extractor",
        "title": "AixBigArExtractor",
        "summary": "Extract XCOFF members from AIX big archives. GNU ar reports \"file format not recognized\" for files. AIX ships all system libraries libc.a, libm.a, libpthreads.a, and libbsd.a as big archives. Without extraction, the XCOFF32/XCOFF64 object files inside are inaccessible to BinaryContext or xcoff_parser."
      },
      {
        "slug": "aix-big-archive-extraction",
        "title": "AIX Big Archive Extraction",
        "summary": "Detect and handle compressed AIX BFF archives LZW type 0x0E, IBM Huffman type 0x0C: routing plain archives to bff_extractor.iter_entries(), calling the system uncompress command for LZW archives, and raising BFFCompressedError with specific guidance when decompression requires an AIX restore(8) environment."
      },
      {
        "slug": "aix-installp-decompressor",
        "title": "AixInstallpDecompressor",
        "summary": "Decompress IBM AIX installp BFF archive entries whose magic bytes indicate IBM proprietary compression types 0x0e, 0x0f, 0x10, and 0x11: entries that zlib, bzip2, lzma, and binwalk all fail to handle."
      },
      {
        "slug": "aix-installp-step4-multilevel",
        "title": "AixInstallpStep4Multilevel",
        "summary": "Multi-level escape decoder for IBM AIX installp BFF step 4: handling rare bytes whose sorted-rank index exceeds the K-1 limit of the single-level decoder in AixInstallpDecompressor."
      },
      {
        "slug": "aix-plain-bff-extraction",
        "title": "AIX Plain BFF Extraction",
        "summary": "Parse AIX backup-by-name (BFF) archives produced by AIX 4.x and 5.x backup(8): iterating the little-endian volume header and per-entry blocks to yield file name, data bytes, mode, uid, gid, and mtime for each member, and extracting XCOFF kernel extensions, shared objects, and loadable modules that are otherwise inaccessible to standard Linux archive tools."
      },
      {
        "slug": "aix-type0f-stream-splitter",
        "title": "AixType0fStreamSplitter",
        "summary": "Decode and split IBM AIX installp BFF type 0x0f entries, which contain two Huffman-compressed streams in one payload: recovering both the primary XCOFF32 text and the secondary block that was previously silently discarded."
      },
      {
        "slug": "aix-xcoff32-64-analysis",
        "title": "IBM AIX Binary Analysis",
        "summary": "Parse IBM AIX PowerPC executables in XCOFF32 magic 0x01DF, PPC32 or XCOFF64 magic 0x01F7/0x01EF, PPC64 format: extracting all sections, importing the .loader section's complete import/export symbol table with library attribution, resolving function-descriptor VAs to code VAs, and recovering internal function names from the symbol table when the loader section is absent or incomplete."
      },
      {
        "slug": "alpha-cfg",
        "title": "AlphaCFGBuilder",
        "summary": "AlphaEcoffScanner.trace_arg() stops with BSR_RETVAL when the target register. was set by a prior call's return value. Resolving that requires entering the callee and tracing its r0 return path - which requires knowing the callee's basic block structure so the backward scan stays within a single basic block."
      },
      {
        "slug": "ami-cramfs-extractor",
        "title": "AmiCramFSExtractor",
        "summary": "Extract files from AMI BMC firmware. Standard CramFS tools cramfsck, unsquashfs, and binwalk's cramfs handler all fail on AMI-modified CramFS because the directory inode structure changed. Before this module, analyzing the Redfish REST service (spx_restservice) inside an AMI SPX BMC image required guessing file offsets manually."
      },
      {
        "slug": "ami-modified-cramfs",
        "title": "AMI Modified CramFS",
        "summary": "Parse and extract AMI-modified CramFS filesystem images from BMC firmware: handling the vendor-specific 16-byte inode extension that replaces the standard 12-byte layout, recovering namelen from bit-field position [8:13] of the third inode word, locating file data via the new fourth word (data_off in 4-byte units), decompressing zlib block streams with a CMF-scan fallback for GOT-prefixed blocks, and enforcing path-traversal safety on symlink extraction."
      },
      {
        "slug": "analysis-engine",
        "title": "CFG Analysis Engine analysis_arc, analysis_x86, analysis_ppc",
        "summary": "Path-insensitive, flow-sensitive dataflow analysis over architecture-specific CFGs. Three modules: analysis_arc.py, analysis_x86.py, analysis_ppc.py. Entry point is analyze_cfginsns, mode, initial in each."
      },
      {
        "slug": "analyst-naming-registry",
        "title": "Analyst Naming Registry",
        "summary": "Persist analyst-assigned function names across RE sessions so that confirmed function identities survive binary reloads, context clears, and session restarts, and take precedence over all automated inference exports, PLT stubs, or string-derived names."
      },
      {
        "slug": "analyze-all-jni",
        "title": "Analyze All JNI",
        "summary": "Run ARM32 symbolic execution across all 10 JNI functions in libhijoyptt.so: the HiJoy PTT Android shared library: to produce a complete JNI surface map: per-function argument-to-field write lists, protocol buffer read offsets, direct call counts, vtable dispatch counts, and function type classifications."
      },
      {
        "slug": "analyzer-probe-adapters",
        "title": "Analyzer Probe Adapters",
        "summary": "Bridge between the Hypothesis Engine's typed ProbeRecord requests and the concrete Ablation analyzers: dispatching disassembly, cfg, xref, lifter, semantic, version, taint, and manual probe kinds to their respective tools Capstone, CFGBuilder, XRefGraph, BinaryLifter, SemanticSearcher, DTWMatcher, arch-appropriate TaintTracker and returning EvidenceRecord objects that the engine feeds back into its hypothesis scoring loop."
      },
      {
        "slug": "android",
        "title": "Android / APK Analysis",
        "summary": "Zero-dependency analysis for Android APK files. No androguard, no apktool, no jadx. Pure Python stdlib only. Works on Android DEX/package archives and APKPure .xapk containers."
      },
      {
        "slug": "android-apk-analysis",
        "title": "Android App Analysis",
        "summary": "Parse APK containers, decode Android binary XML manifests (AXML), iterate DEX class/method tables, enumerate ACC_NATIVE methods and bundled native libraries, then scan all DEX string pools and method reference tables for hardcoded secrets, dangerous API usage, weak cryptography, cleartext traffic, and unprotected exported components: with no external dependencies."
      },
      {
        "slug": "android-binder-surface",
        "title": "Android Binder Surface",
        "summary": "Disassemble DEX bytecode to annotated smali and lift it to readable pseudo-Java IR: resolving all method, field, type, and string references from the DEX flat tables: to identify exported Binder service classes, map onTransact() transaction code dispatch, and analyze the IPC call surface for authorization gaps, unsanitized parameter passing, and missing checkCallingPermission() guards."
      },
      {
        "slug": "android-cross-layer",
        "title": "Android Cross-Layer Analysis",
        "summary": "Analyze Android applications end to end: inventory APK/XAPK splits, decode binary Android XML, inspect DEX classes and Java-like pseudocode, disassemble bundled ELF libraries, recover exact JNI bindings, and trace selected network, camera, biometric, and IPC inputs through DEX into native sinks."
      },
      {
        "slug": "android-cross-layer-forge-audit",
        "title": "Android Cross-Layer FORGE Audit",
        "summary": "ablation/core/android_package.py. ablation/core/apk_parser.py."
      },
      {
        "slug": "anti-analysis-string-detector",
        "title": "AntiAnalysisStringDetector",
        "summary": "Detect analyst/sandbox detection checklists embedded in binary rodata. Malware families like Qakbot embed lists of security tool names to detect whether they are running inside a sandbox or under monitoring. No prior Ablation module scanned for these tool-name string arrays."
      },
      {
        "slug": "apache-module-analysis",
        "title": "Web & Network Appliance Attack Surfaces",
        "summary": "Analyze Apache 2.x C module binaries (.so) for authentication bypass surfaces: reconstructing the ap_hook_handler call graph, tracing APR table access patterns Cookie/Authorization header reads, identifying session skip flag accessors, and emitting AUTH_BYPASS_SURFACE when a single handler function reads an auth header, decrypts a session, and checks a skip flag."
      },
      {
        "slug": "apache-module-analyzer",
        "title": "Apache Module Analyzer",
        "summary": "Appliance Log Analyzer v7.6.3 ships a custom Apache module mod_extension.so that bypasses MFA via a session skip flag FAZ-CVE22572 / CVE-2026-22572. Manual disassembly was required because no ablation tool could: Reconstruct the ap_hook_handler call graph register_hooks → handler function."
      },
      {
        "slug": "api-authentication-and-token-checks",
        "title": "API Authentication and Token Checks",
        "summary": "Scan live API responses for JWT tokens, test alg=none bypass and weak HMAC secrets, probe OAuth2/OIDC authorization server metadata, attempt redirect_uri manipulation and default client credentials, enumerate exposed JWKS endpoints, and verify PKCE and rate-limiting enforcement: as part of the broader api_re.py assessment workflow."
      },
      {
        "slug": "api-authorization-checks",
        "title": "API Authorization Checks",
        "summary": "Probe object-level, function-level, and property-level authorization failures: executing BOLA/IDOR ID substitution, BFLA admin path probing, mass assignment with 21 privileged field names, and excessive data exposure scanning against discovered API endpoints."
      },
      {
        "slug": "api-injection-and-validation-checks",
        "title": "API Injection and Validation Checks",
        "summary": "Probe parameter-level injection and input-handling failures: running SQL injection, SSTI, SSRF, path traversal, XXE, prototype pollution, and format string payloads against discovered API parameters; testing verb tampering 12 HTTP methods + 4 override headers; switching content types to bypass validators; duplicating parameters for pollution; and probing webhook endpoints for SSRF to cloud metadata."
      },
      {
        "slug": "api-re",
        "title": "API Reverse Engineering",
        "summary": "HTTP API discovery was session-scripted. Path fuzzing, OpenAPI harvesting, parameter inference, and injection probing each required separate tools. api_re.py wraps all 30 phases into one run_re() call with structured findings output."
      },
      {
        "slug": "apple-bv41-decompression",
        "title": "Apple bv41 Decompression",
        "summary": "Decode Apple Compression.framework's proprietary chunked LZ4 container format: parsing bv41 / bv4- / bv4$ chunk headers, decompressing raw LZ4 blocks per chunk, and streaming output to disk for large APFS snapshot layer files that exceed available RAM."
      },
      {
        "slug": "appledouble-extractor",
        "title": "appledouble-extractor",
        "summary": "Tool_Chest compiled Mac Classic binaries were unreadable. unar -forks visible extracts .rsrc files in AppleDouble format: the 26-byte AppleDouble header is prepended to the resource fork data. Every attempt to parse these .rsrc files as raw resource forks produced garbage."
      },
      {
        "slug": "appledouble-resource-forks",
        "title": "AppleDouble Resource Forks",
        "summary": "Parse AppleDouble container files produced by unar and Stuffit Expander on Linux: stripping the 26-byte big-endian fixed header and 12-byte entry descriptors to extract raw resource fork bytes, Finder info, and real filename from Mac Classic .rsrc files."
      },
      {
        "slug": "appliance-build-track-classification",
        "title": "Appliance Build Track Classification",
        "summary": "Parse Network Appliance firmware filenames to determine build track M for Managed/maintenance, F for Feature, expected PKI certificate key set, product family, and firmware version: without any disk I/O: enabling batch scan anomaly detection when actual extracted key counts differ from expected counts."
      },
      {
        "slug": "appliance-cert-key-scanner",
        "title": "Appliance Certificate & Key Scanner",
        "summary": "No batch key fingerprinting for Appliance Gateway firmware. Extracting cert keys from an Appliance Gateway OVF package required five manual steps: unzip the outer archive, unzip the inner OVF archive, convert the VMDK to a raw image, extract the P1 partition, and read the tar archive. Running that manually across 20+ versions took over an hour."
      },
      {
        "slug": "appliance-configuration-secret-helpers",
        "title": "Appliance Configuration Secret Helpers",
        "summary": "Decode Network Appliance IOS Type-7 XOR passwords, enumerate running-config and CDP neighbor data via raw BER-encoded SNMP GET requests, probe TFTP for unauthenticated running-config export, and grab Telnet banners: all from pure Python with no external dependencies."
      },
      {
        "slug": "appliance-multi-phase-directory-sweeps",
        "title": "Appliance Multi-Phase Directory Sweeps",
        "summary": "Track a specific function across binary versions using a three-stage homolog matching pipeline: structural pre-filter, mnemonic 4-gram Jaccard similarity, and semantic tiebreaker: then localize exactly which instructions changed using difflib.SequenceMatcher on normalized instruction lines."
      },
      {
        "slug": "ar-archive-scanner",
        "title": "ArArchiveScanner",
        "summary": "Scan Unix ar (.a) static library archives for exec-class sinks by dispatching SinkArgClassifier on each ELF object member."
      },
      {
        "slug": "architectural-risk-detection",
        "title": "Architectural Risk Detection Source RE",
        "summary": "Build an authentication surface map of a source code repository in under five seconds: classifying every HTTP route handler by its authentication level so the analyst knows exactly which endpoints accept unauthenticated requests before reading a single line of handler code."
      },
      {
        "slug": "archive-context",
        "title": "ArchiveContext",
        "summary": "Cross-object query engine for Unix ar (.a) static archives: find which functions call both symbol_A and symbol_B, find all callers of a symbol, find symbol definitions."
      },
      {
        "slug": "arm-disasm",
        "title": "ARM Disassembler",
        "summary": "Pure-Python ARM32 disassembler. Decodes the fixed 4-byte ARM instruction set data processing, load/store, branch, multiply, coprocessor with no external library dependency."
      },
      {
        "slug": "arm-symbolic",
        "title": "ARM Symbolic Execution",
        "summary": "Light symbolic execution for ARM32/ARM64 binaries to determine register values at specific call sites. Used for confirming that a vulnerable sink receives attacker-controlled input before investing in full exploit development."
      },
      {
        "slug": "arm32-allocation-arithmetic-overflow",
        "title": "ARM32 Allocation Arithmetic Overflow",
        "summary": "Detect integer overflow in allocation size arithmetic on ARM32/Thumb2: finding patterns where a user-controlled multiplication or addition overflows a 32-bit register before being passed as the size argument to malloc/calloc/kmalloc, enabling heap-based size confusion vulnerabilities."
      },
      {
        "slug": "arm64-call-argument-annotation",
        "title": "ARM64 Call Argument Annotation",
        "summary": "ARM64RegAnnotator resolves arguments passed to BL and BLR calls in stripped AArch64 ELF binaries. It supplies the native backend used by FuncProfiler for ARM64 targets instead of the x86-64 annotator."
      },
      {
        "slug": "arm64-global-tracker",
        "title": "ARM64GlobalTracker",
        "summary": "Tracks ARM64 global variable access patterns ADRP+LDR/STR sequences to map BSS/data section usage in stripped binaries. Enables identification of state variables and persistent buffers without symbols."
      },
      {
        "slug": "arm64-symbolic-slicing",
        "title": "ARM64 Data-Flow Slicing",
        "summary": "Trace ARM64 store addresses backward through structured symbolic expressions (SSE) to find writes to a selected global address, global object, or structure field."
      },
      {
        "slug": "arm64-virtual-call-resolution",
        "title": "ARM64 Virtual Call Resolution",
        "summary": "Reconstruct virtual dispatch tables in stripped ARM64 binaries and resolve BLR branch-to-register indirect call sites to target function sets: using iResolveX-style candidate vtable extraction, constructor vptr detection, and slot-based BLR resolution."
      },
      {
        "slug": "artifact-inventory",
        "title": "Artifact inventory and RE coverage",
        "summary": "Large firmware collections need an explicit inventory before anyone can claim complete review. scan_artifacts() records every file, detects duplicates and incomplete transfers, and compares literal artifact names with an RE evidence corpus."
      },
      {
        "slug": "assisted-function-naming",
        "title": "Assisted Function Naming",
        "summary": "Propose and apply function names for stripped binaries using the LLM analyst loop with RAG-retrieved prior RE findings: combining string cross-references, callee PLT names, and existing func_id.db evidence to suggest names with confidence annotations that can be batch-committed to BinaryContext."
      },
      {
        "slug": "assisted-structure-reconstruction",
        "title": "Structured CFG Reconstruction",
        "summary": "Convert a basic-block CFG into a tree of structured nodes: SequenceNode, IfNode, WhileNode, BreakNode, ContinueNode: using dominator-tree and natural-loop analysis, producing output equivalent to the source-level control flow of the original C code without the goto statements a naive lifter produces."
      },
      {
        "slug": "assisted-vulnerability-hypotheses",
        "title": "Assisted Vulnerability Hypotheses",
        "summary": "Generate candidate CVE explanations for suspicious function behavior using the LLM analyst loop: producing structured hypotheses with CWE classification, attack vector description, and confidence annotations, for later validation by PathSolver and manual PoC development."
      },
      {
        "slug": "attack-labeler",
        "title": "ATTACKLabeler",
        "summary": "SKILLS reports required manual ATT&CK T-ID lookup for every finding, which introduced inconsistency and delay. CWE classes and scanner names provide a deterministic mapping to ATT&CK technique IDs that can be automated."
      },
      {
        "slug": "attandck-labeling",
        "title": "Threat Classification",
        "summary": "Automatically annotate Ablation findings with MITRE ATT&CK technique IDs and tactic labels by matching the finding's type and description text against a curated keyword-to-technique map ordered by the ATT&CK kill chain."
      },
      {
        "slug": "bare-adapter",
        "title": "BARE Adapter",
        "summary": "Converts Ablation vulnerability findings to findings.json and pipes them through the BARE binary to get ranked Metasploit module matches. BARE encodes 3,904 Metasploit modules at compile time. AI/ML-specific findings HPKE, STRAP, RADIUS typically trigger no_high_confidence_match; classic overflow/memcpy primitives surface usable MSF modules."
      },
      {
        "slug": "bare-integration",
        "title": "Source Code Analysis Pipeline",
        "summary": "Build a SourceContext index over a local or remote git repository: the source-code analog of BinaryContext: then run inter-procedural taint path tracing from dangerous sinks back to HTTP route handler trust boundaries, and compress large codebases into profiled audit buckets for systematic coverage."
      },
      {
        "slug": "beam",
        "title": "Erlang BEAM Analysis & Lifting",
        "summary": "Inspect Erlang/Elixir .beam modules with BeamContext, sweep OTP releases for dangerous imports, summarize a module through BinaryLifter, or decode the Code chunk into partial pseudo-IR with BEAMLifter."
      },
      {
        "slug": "behavioral-subsequence-search",
        "title": "Behavioral Subsequence Search",
        "summary": "Find all functions in a binary that contain a specified behavioral operation-category subsequence: using exact pattern matching with wildcards, DTW approximate matching, or \"find all functions that look like this one\": without requiring symbols or source."
      },
      {
        "slug": "bff-decompressor",
        "title": "BFFDecompressor",
        "summary": "Detect compressed BFF archives before trying to parse them. bff_extractor.iter_entries fails with a corrupt-data error on Huffman and LZW BFF archives. Without detection, the failure looked the same as a malformed archive."
      },
      {
        "slug": "bff-extractor",
        "title": "BffExtractor",
        "summary": "Extract files from AIX backup-by-name (BFF) archives. GNU tar, ar, file, and binwalk all fail on BFF: tar does not recognise the format, ar errors on the magic bytes, and binwalk extracts raw byte-offset slices that are not the actual archived files. Before this module, every AIX OS package was opaque to the analysis chain."
      },
      {
        "slug": "bflt",
        "title": "bFLT (Binary Flat Format)",
        "summary": "BfltImage, BfltArm32, and BfltBinaryContext provide one bounded workflow for binary Flat (bFLT) executables: validate the container, recover text/data/BSS and link-time references, apply supported Linux RAM relocations, and build an analysis context with functions, calls, strings, and literal references."
      },
      {
        "slug": "binary-context",
        "title": "Binary Context",
        "summary": "Pre-compute and cache the complete working context for a stripped binary: PLT symbol map, export table, .rodata strings, function entry-point list, and full call graph: then expose it as a persistent, session-start-ready object that every downstream Ablation tool consumes."
      },
      {
        "slug": "binary-context-additions",
        "title": "BinaryContext: New Analysis Helpers",
        "summary": "No packing pre-screen existed. Running full analysis on a packed binary wastes analysis time and produces false results."
      },
      {
        "slug": "binary-format-and-platform-identification",
        "title": "Binary Parsing & Hardening",
        "summary": "Identify a binary's format ELF, PE, Mach-O, architecture 32/64-bit, endianness, and entry point from raw magic bytes and header fields: without external dependencies: before any analysis begins."
      },
      {
        "slug": "binary-lifter",
        "title": "ARM & ARC Binary Lifting",
        "summary": "BinaryLifter provides one interface for native pseudo-C lifting. ARM64 and x86-64 have the richest register-tracking backends; ARM32, Thumb, ARC, and the other native backends produce structural pseudocode that preserves calls, branches, returns, and unmodeled instructions as comments."
      },
      {
        "slug": "binary-lifter-sh2a",
        "title": "Renesas SH-2A Flat-ROM Lifting",
        "summary": "The SH-2A backend of BinaryLifter lifts Renesas SuperH functions to annotated structural pseudo-C. It supports headerless flat ROM images where virtual addresses equal file offsets and models common calls, branches, delay slots, loads, stores, and returns."
      },
      {
        "slug": "binary-lifting",
        "title": "Intermediate Representation",
        "summary": "Binary lifting translates raw machine instructions from a native ISA into a higher-level intermediate representation (IR) that captures the program's semantics without the encoding details specific to each architecture."
      },
      {
        "slug": "browser-extension-auditing",
        "title": "Browser Extension Security",
        "summary": "Chrome/Edge/Firefox extension security auditor: scanning manifest.json and JavaScript sources for externally-reachable message handlers, overly-broad externally_connectable grants, native messaging without allowlists, and confused-deputy attack surfaces."
      },
      {
        "slug": "browser-extension-auditor",
        "title": "BrowserExtensionAuditor",
        "summary": "Gap closed: TG-FPAM-1, no ablation module for browser extension security analysis. Endpoint Appliance Client EMS ships the FPAM browser extension Chrome/Edge. Manual analysis of its manifest.json and background service worker confirmed FPAM-EXT-1: externally_connectable with wildcard HTTPS origin exposes the Chrome messaging API to any HTTPS page."
      },
      {
        "slug": "build-integrity-analyzer",
        "title": "BuildIntegrityAnalyzer",
        "summary": "Report build hardening as structured findings with severity. BinaryContext exposes raw ELF metadata. No prior module translated ELF segment flags and dynamic entries into a scored hardening report."
      },
      {
        "slug": "build-provenance-extractor",
        "title": "BuildProvenanceExtractor",
        "summary": "Extract compiler, linker, and libc provenance from stripped binaries. Firmware images often have no version strings, but the compiler always writes provenance into the binary even in release builds. SBOMExtractor sweeps for library version strings."
      },
      {
        "slug": "bundled-finding-signature-seeds",
        "title": "Bundled Finding Signature Seeds",
        "summary": "Pre-bundled behavioral signature library for stripped function identification: matching unknown functions against a curated set of known-dangerous and known-safe function profiles using SigLibrary, auto-naming BERT-inferred functions in the corpus with likely: prefixes."
      },
      {
        "slug": "business-logic-and-version-exposure",
        "title": "Business Logic and Version Exposure",
        "summary": "Run the parallel phase batch phases 17-30 of the API RE pipeline against a mapped API: covering CORS misconfiguration, JWT algorithm confusion RS256→HS256, NoSQL injection, Broken Function Level Authorization (BFLA), excessive data exposure and PII scanning, host header injection, timing-oracle user enumeration, second-order injection, null byte/WAF."
      },
      {
        "slug": "bwt-eulerian-reconstructor",
        "title": "BwtEulerianReconstructor",
        "summary": "Recover the full BWT text for IBM AIX installp entries where the standard LF-map traversal from bwt_index is incomplete due to multiple disjoint BWT cycles K < 256 entries."
      },
      {
        "slug": "byovd-capability-detection",
        "title": "BYOVD Capability Detection",
        "summary": "Detect Bring Your Own Vulnerable Driver (BYOVD) capabilities in Windows kernel drivers: identifying dangerous physical memory R/W, process/token manipulation, and MSR access import patterns that can be used to bypass EDR controls and escalate from userland to kernel-mode execution."
      },
      {
        "slug": "c166-c167-decoding",
        "title": "Infineon C166 / C167 ROM Decoding",
        "summary": "EcuC166Decoder decodes C166-family firmware in pure Python. It recovers variable-width instructions, interrupt vectors, direct call targets, and selected data references without Capstone."
      },
      {
        "slug": "c166-cfg",
        "title": "C166 Recursive Control Flow and Direct Data Xrefs",
        "summary": "c166_cfg.py recovers reachable C166 functions and basic blocks from raw firmware, then indexes direct RAM, SFR, and peripheral references. It is designed for command dispatchers, flag producers, update handlers, and other paths that are easy to misread in a long linear disassembly."
      },
      {
        "slug": "c166-execution",
        "title": "Bounded C166 Execution and CAN Message Objects",
        "summary": "c166_execution.py is a fail-closed interpreter for focused C166 firmware paths and a model of the 16-byte CAN message objects used by the A1396 handler. It runs supported instructions against sparse 24-bit memory; it is not a cycle-accurate processor or full-chip simulation."
      },
      {
        "slug": "c2-exfiltration-indicators",
        "title": "Defensive C2 & Exfiltration Telemetry Indicators",
        "summary": "Audit static captures and authorized defensive telemetry for known command-and-control beacon fingerprints, anomalous HTTP staging headers, non-standard listener port profiles, and exposed remote-management precursors using pure-stdlib parsers with zero external tool dependencies."
      },
      {
        "slug": "caen-ascii-hex",
        "title": "CAEN ASCII-Hex Firmware Containers",
        "summary": "CaenHexFirmware unwraps CAEN #NuovoFirmware.# update files, extracts the board identifier and payload, and checks the additive trailer. It turns an opaque vendor encoding into bytes that an executable loader can inspect."
      },
      {
        "slug": "calibration-parsers",
        "title": "Calibration & CAN Analysis",
        "summary": "Parse ECU calibration definition files: ASAM/ASAP2 A2L industry standard for Bosch EDC16/EDC17, Continental, Delphi and open_damos.json fingerprint-relocated format for PSA/Bosch ECU variant families: producing CalibrationTable objects and label maps for injection into BinaryContext, enabling calibration variable names to appear in disassembly alongside security-relevant code."
      },
      {
        "slug": "calibration-table-interpretation",
        "title": "Calibration Table Interpretation",
        "summary": "CalibrationTable and CalibrationAxis dataclasses: the shared data model for ECU calibration objects, providing raw→physical value decoding, label-map generation for BinaryContext injection, and ROM data extraction for map visualization."
      },
      {
        "slug": "calibration-variant-relocation-support",
        "title": "Calibration Variant Relocation Support",
        "summary": "Locate open_damos.json calibration tables in any firmware variant of a Bosch ECU family: using fingerprint relocation matching expected physical breakpoint axis values to find tables even when their absolute addresses differ across software generations: via ablation/analyzers/ecu_open_damos_parser.py."
      },
      {
        "slug": "call-and-string-cross-references",
        "title": "Call and String Cross-References",
        "summary": "Navigate the binary's call graph and string reference index: find every caller of a function, every callee of a function, every string referenced by a function, and every function that references a particular string: all in sub-millisecond query time from a pre-built index."
      },
      {
        "slug": "call-argument-annotation",
        "title": "Register & Argument Tracking",
        "summary": "Symbolic register analysis replaces each concrete register value with a symbolic label that describes where the value came from: a function argument passed at entry, a string constant loaded from .rodata, the return value of a previous call, or a constant propagated from an immediate operand."
      },
      {
        "slug": "call-site-backward-slicing",
        "title": "Interprocedural Register Annotation",
        "summary": "Extend RegAnnotator's single-function forward symbolic pass to follow call chains across function boundaries: seeding each callee's entry registers with the actual RegVal objects from the caller's register state at the call site, enabling argument provenance to trace back to the root function's entry arguments across N hops."
      },
      {
        "slug": "caller-arg-resolver",
        "title": "CallerArgResolver",
        "summary": "Trace one hop up the call chain from a SinkArgClassifier ARG_PROPAGATED finding to classify what each caller actually passes for the propagated argument: determining whether the propagated argument is attacker-controlled or internally fixed."
      },
      {
        "slug": "calling-convention-and-syscall-models",
        "title": "ARM32 Register Annotation",
        "summary": "Annotate ARM32/Thumb function call sites with AAPCS argument register values: tracking r0-r3 through LDR [PC, #off] literal pool loads, immediate constants, and register copies: producing the same CallSite/AnnotationResult types as RegAnnotator so FuncProfiler can use ARM32 and x86-64 binaries transparently."
      },
      {
        "slug": "callsite-tracer",
        "title": "CallsiteTracer",
        "summary": "Backward-slices argument registers (x0-x7) at ARM64 BL call sites to confirm that a target function receives a specific value. Primary use: verifying GOT-based struct pointer aliasing in stripped ARM64 shared objects for example WeChat libwechatnetwork.so."
      },
      {
        "slug": "can-dbc-parser",
        "title": "CanDbcParser",
        "summary": "1. No CAN DBC database parsing. CANdb++, SavvyCAN, Wireshark, BUSMASTER, and cantools all use the Vector DBC format as their CAN signal database file. A DBC file defines every message ID, signal bit layout, scale factor, and offset for a CAN network. Without a DBC parser, ECU analysis had table addresses from XDF and A2L parsers but no signal layout."
      },
      {
        "slug": "cfg-builder-additions",
        "title": "CFGBuilder: Access Control Analysis Functions",
        "summary": "No Ablation function identified reachable blocks that bypass all access-control check points. Complete mediation failure is one of the most impactful auth findings, and dominator-tree analysis is the correct tool."
      },
      {
        "slug": "cfg-bypass-detector",
        "title": "CFGBypassDetector",
        "summary": "No CFG table inspection. Before this module, Ablation had no way to read IMAGE_LOAD_CONFIG.GuardFlags or the CFG protected function table from a Windows PE."
      },
      {
        "slug": "cfg-fixpoint-dataflow",
        "title": "CFG Fixpoint Dataflow",
        "summary": "Generic Monotone Framework worklist algorithm (DataflowEngine) plus pre-built analysis instances: constant propagation, reaching definitions, and sparse conditional constant propagation (SCCP): for ARM32/ARM64 RE and switch-table recovery in stripped firmware."
      },
      {
        "slug": "cfg-sh2a",
        "title": "cfg_sh2a: SH-2A Control-Flow Graph Builder",
        "summary": "1. No CFG for SH-2A firmware. Every other ISA with a lifter backend also had a CFG module. Without a CFG, the Structurizer and DomTree cannot run on SH-2A (Bosch EDC, Denso, Siemens) ECU firmware. The SH-2A lifter could only produce a linear goto-chain."
      },
      {
        "slug": "cgi-surface-mapper",
        "title": "CGISurfaceMapper",
        "summary": "Walk CGI directories in a firmware rootfs, classify every handler as shell or ELF, run ShellSinkClassifier on all shell scripts in one batch, and return a prioritized attack-surface table sorted by worst-case exec-sink verdict."
      },
      {
        "slug": "chunk-walker-validator",
        "title": "ChunkWalkerValidator",
        "summary": "Detects TLV/chunk parsers in stripped x86-64 binaries that advance the chunk pointer by raw user-supplied length without rounding up to the next 4-byte boundary."
      },
      {
        "slug": "ci-and-release-automation",
        "title": "CI and Release Automation",
        "summary": "Three GitHub Actions workflows that enforce import smoke tests, run the pytest suite, publish release builds to PyPI via OIDC trusted publishing, and automatically update Homebrew recipe checksums on every version tag."
      },
      {
        "slug": "ci-cd-and-artifact-services",
        "title": "CI/CD and Post-Linker Security Gate",
        "summary": "Run Ablation's vulnerability detector suite on a freshly compiled binary before it ships: catching post-optimization vulnerabilities that sanitizers miss because they run before compiler optimization passes complete, with multi-architecture support and structured GateFinding output."
      },
      {
        "slug": "classic-mac-abi-clobber-scanning",
        "title": "Classic Mac ABI Clobber Scanning",
        "summary": "Detect PPC32 PEF ABI register clobber bugs in classic Mac OS / OpenTransport binaries: finding call sites where an argument register is clobbered by an intermediate bl instruction between the time it was last written and the time it is read by a sink call."
      },
      {
        "slug": "cluster-management-exposure",
        "title": "Cluster Management Exposure",
        "summary": "Enumerate the combined Docker and Kubernetes cluster management API surface: identifying unauthenticated Docker daemon TCP exposure, Kubernetes API server accessibility, etcd direct access, and cluster-admin credential paths: from a foothold within the cluster network, via modules/docker_enum.py and modules/k8s_enum.py."
      },
      {
        "slug": "cmdb-surface-mapper",
        "title": "CMDB Surface Mapper",
        "summary": "Forward-direction CMDB attack surface mapper for x86-64 Web Appliance and Appliance OS binaries. Phase 0.5 of the Network Appliance RE methodology."
      },
      {
        "slug": "cmdb-to-sink-mapping",
        "title": "CMDB-to-Sink Mapping",
        "summary": "Phase 0.5 Appliance OS/Web Appliance triage tool: enumerate every cmf_query_create() call site, identify the CMDB table being accessed, then flag functions where the same function both reads a CMDB field and calls an exec-class sink in the same function body."
      },
      {
        "slug": "com-attack-surface-mapper",
        "title": "COMAttackSurfaceMapper",
        "summary": "No COM server detection. A DLL that exports DllGetClassObject is a COM server; any registered CLSID it provides is an activation target. If that CLSID is registered under HKCU\\Software\\Classes\\CLSID user-writable rather than HKLM, any process running as the same user can hijack it by writing their own in-process server path."
      },
      {
        "slug": "com-attack-surface-mapping",
        "title": "COM Attack Surface Mapping",
        "summary": "Enumerate the Windows COM attack surface in PE binaries: detecting self-registering COM servers, CoCreateInstance call sites with hijackable CLSIDs, IDispatch-based DCOM lateral movement patterns, and all GUID strings referenced at rest."
      },
      {
        "slug": "command-table-scanner",
        "title": "CommandTableScanner",
        "summary": "Finds (name_ptr, fn_ptr, .) dispatch-table structures in ELF data segments - the Q-shell command table pattern used by IBM Storage Defender Sentinel and similar server firmware."
      },
      {
        "slug": "compiler-defects",
        "title": "Compiler Defects & Hardening",
        "summary": "Finds security vulnerabilities the compiler introduced through miscompilation. The primary target is GCC 12.3.1.7 for LoongArch64, which miscompiles std::max() and std::min() comparisons in a way that selects the wrong operand and produces heap overflow conditions."
      },
      {
        "slug": "compiler_security_gate",
        "title": "compiler_security_gate",
        "summary": "Post-linker binary security gate. Runs Ablation's full vulnerability detector suite on a freshly compiled binary (the output of ld) before it ships."
      },
      {
        "slug": "compressed-bff-detection-and-lzw-attempt",
        "title": "Entropy Mapping",
        "summary": "Map Shannon entropy across a binary file using a sliding window: classifying byte regions as encrypted/compressed (H≈8.0), code H≈4.0-6.0, or low-entropy data/padding H≈0.0-4.0, and identifying region boundaries and transitions to locate encrypted partitions, compressed filesystems, and embedded compressed payloads."
      },
      {
        "slug": "configurable-taint-reporting",
        "title": "Cross-Binary Taint Tracking",
        "summary": "Follow tainted arguments across shared library boundaries: extending TaintTracker.run_interprocedural() beyond PLT call sites by resolving import names to exporting binaries via LibGraph, then continuing the taint BFS from the exported function's entry point: producing typed TaintChain evidence chains with per-hop binary attribution."
      },
      {
        "slug": "constant-propagation-and-reaching-definitions",
        "title": "Constant Propagation and Reaching Definitions",
        "summary": "Track which instruction definitions reach each program point, and propagate constant values to eliminate symbolic unknowns: implemented as the ReachingDefsAnalysis and ConstPropAnalysis/SCCPAnalysis analyses in the MFP worklist framework; used to resolve indirect branch targets, identify buffer sizes, and eliminate unreachable paths before taint analysis."
      },
      {
        "slug": "container-isolation-escape-surface",
        "title": "Tenant Isolation Checking",
        "summary": "Detect missing tenant-scope predicates in database queries: finding findUnique, findFirst, findMany, update, delete, and upsert calls Prisma, Mongoose, SQLAlchemy, raw SQL where the where clause does not include an orgId, projectId, or tenantId field: the highest-yield pattern class in multi-tenant SaaS audits."
      },
      {
        "slug": "control-flow-graph-construction",
        "title": "Control & Data-Flow Analysis",
        "summary": "A control-flow graph (CFG) is a directed graph in which each node represents a basic block: a maximal sequence of instructions with no branches into the middle and no branches out except at the last instruction."
      },
      {
        "slug": "control-flow-guard-review",
        "title": "Control Flow Guard Review",
        "summary": "Analyze Windows PE binaries for Control Flow Guard (CFG) bypass opportunities: detecting whether CFG is absent, whether export suppression is missing expanding the valid-target bitmap to the entire export table, and which specific exports are reachable as CFG bypass targets when export suppression is enabled but incomplete."
      },
      {
        "slug": "core",
        "title": "Core Analyzers",
        "summary": "Every workflow starts here. Build once, reload in 110ms. BinaryContext is the single object that represents everything Ablation knows about a stripped ELF binary: PLT symbols, exports, strings, function starts, call graph, and a NumPy-built RIP-relative xref index."
      },
      {
        "slug": "corpus-mining-cve-patterns",
        "title": "Vulnerability Pattern Mining",
        "summary": "A corpus, in the context of vulnerability research, is the full collection of confirmed findings accumulated across every target an analyst has examined. For Ablation, this corpus lives in re//_re.py files: Python modules where each confirmed finding is a dict entry in a FINDINGS constant, tagged with severity, CWE classification, and title."
      },
      {
        "slug": "coverage-gate",
        "title": "Coverage Gate",
        "summary": "TCL3-qualified coverage measurement for Ablation's labeled-taint engine modules: enforcing 85% statement coverage on the safety-critical subset of taint tracker code via pytest-cov and pyproject.toml coverage configuration."
      },
      {
        "slug": "cpp-struct-field-tracker",
        "title": "CppStructFieldTracker",
        "summary": "Traces std::string field propagation between C++ structs in x86-64 stripped PIE ELF binaries via c_str() / assign() call pairs."
      },
      {
        "slug": "cpp-vtable-reconstructor",
        "title": "C++ Call Recovery",
        "summary": "Standalone three-layer pipeline for reconstructing C++ virtual dispatch from any ELF binary. No IDA license. No relocation requirement. Runs at sweep scale."
      },
      {
        "slug": "crash-offset-and-rop-helpers",
        "title": "Crash Offset and ROP Helpers",
        "summary": "Generate de Bruijn cyclic patterns for crash offset identification, detect common ROP gadgets in x86-64 and ARM64 code, and construct minimal x86-64 ROP chains: supporting exploit feasibility work on confirmed stack-overflow and format-string findings: via ablation/core/shellcode_utils.py."
      },
      {
        "slug": "credential-testing-helpers",
        "title": "Credential Testing Helpers",
        "summary": "Test SSH and FTP service authentication with credential lists using parallel threads, probe SMB for null session access (via LateralMovementEnumerator), detect SSH legacy protocol versions and vulnerable implementations, and identify SSH weak authentication surface keyboard-interactive, password auth acceptance: via modules/lateral_movement.py."
      },
      {
        "slug": "credential-token-key-discovery",
        "title": "Credential/Token/Key Discovery",
        "summary": "Enumerate SSH private keys and known_hosts entries from all user home directories, detect API token patterns in environment variables and configuration files, probe AWS/GCP/Azure/OCI instance metadata services for temporary credentials, and detect SSH key reuse across multiple targets: providing the complete credential surface from a compromised host position: via modules/lateral_movement.py."
      },
      {
        "slug": "cross-binary-export-detector",
        "title": "CrossBinaryExportDetector",
        "summary": "In multi-binary firmware suites, RE stops at the binary boundary. A function with zero CALL rel32 callers in binary A might genuinely be dead code - or it might be the primary entry point from binary B. Treating these the same: Inflates the apparent attack surface (dead stubs look like entry points)."
      },
      {
        "slug": "cross-library-analysis",
        "title": "Cross-Library Analysis",
        "summary": "Extend interprocedural taint tracking across shared library boundaries: following taint from a PLT call site in one binary through the exporting library's entry point, across multiple hops, using LibGraph's import/export resolution to build complete cross-binary taint chains."
      },
      {
        "slug": "cross-target-learning",
        "title": "Cross-Target Learning",
        "summary": "Every confirmed finding becomes a semantic search pattern. The tool gets sharper with each engagement without any manual pattern management."
      },
      {
        "slug": "crypto",
        "title": "Crypto Modules",
        "summary": "Six independent tools: encrypted region detection, XOR key recovery, cryptographic posture auditing, BMP LSB steganography and Lagrange secret-sharing key extraction, hash algorithm identification from K-table constants, and hand-rolled AES-CBC detection in ARM32 Thumb2 binaries."
      },
      {
        "slug": "crypto-audit",
        "title": "crypto_audit",
        "summary": "No Ablation tool detected JWT weaknesses on a live host. JWT analysis requires HMAC verification against a candidate secret list, which binary analysis cannot perform."
      },
      {
        "slug": "crypto-c2-encoding-indicators",
        "title": "PPC64 Dynamic Data Structure Classification",
        "summary": "Classify stripped PPC64/Cell PPU functions as instances of dynamic data structure traversal or manipulation patterns: identifying BST traversal, block linked list iteration, C-tree traversal, B-tree mutation, and coroutine iterators from pure structural instruction patterns without requiring string cross-references, symbol names, or debug information."
      },
      {
        "slug": "cryptographic-analysis",
        "title": "Cryptographic Analysis",
        "summary": "Stripped firmware rarely documents its own cryptography. A binary may implement MD5 for authentication tokens, AES-128-CBC for VPN payloads, or a custom XOR cipher for configuration blob obfuscation, with no symbol names or comments identifying which is which."
      },
      {
        "slug": "cve-byte-patterns",
        "title": "CVEBytePatterns / CVEScanner",
        "summary": "Reuse confirmed CVE byte signatures across targets without re-deriving them. The ISII-XML-002 analysis CVE-2011-3919 required manually identifying the unpatched libxml2 2.7.8 byte signature by comparing patched (2.8.0) and unpatched function bodies."
      },
      {
        "slug": "cve-byte-signature-checks",
        "title": "Python Bytecode Scanning",
        "summary": "Scan Python .pyc bytecode files for dangerous patterns: detecting exec(), eval(), subprocess.call(), OS command sinks, and unsafe deserialization without requiring full decompilation: by parsing code objects directly via xdis and inspecting LOAD_GLOBAL/CALL_FUNCTION opcode sequences."
      },
      {
        "slug": "data-structure-pattern-classification",
        "title": "Deprecated Function Detection",
        "summary": "Detect inherently unsafe deprecated functions: gets(), mktemp(), tmpnam(), and getwd(): whose mere presence in the PLT is a confirmed finding regardless of call context, with buffer overflow offset calculation for gets() call sites where the destination buffer address is extractable from a preceding LEA instruction."
      },
      {
        "slug": "database-storage-exposure",
        "title": "SQL Injection Detection",
        "summary": "Detect raw SQL injection in C/C++ ELF binaries that call the MySQL C API or SQLite3 directly: by chaining: find SQL sink mysql_query, sqlite3_exec → trace the SQL string argument → find the snprintf/sprintf format string builder → inspect the format string for %s injection specifiers: catching SQL injection that FormatStringScanner misses because it does not understand that snprintf safe-by-itself is unsafe when passed to a SQL sink."
      },
      {
        "slug": "dead-security-check-scanner",
        "title": "DeadSecurityCheckScanner",
        "summary": "Detect unconditional branches that bypass security check chains. CVE-2014-1266, the Apple GotoFail bug, was a single misplaced goto fail; that inserted an unconditional branch mid-sequence in a chain of TLS verification checks. All subsequent checks became unreachable dead code. The binary appeared to have security checks, but they never executed."
      },
      {
        "slug": "debug-metadata-recovery",
        "title": "Debug Metadata & Symbol Recovery",
        "summary": "Recover function addresses and names from .eh_frame unwind records, DWARF .debug_info, and Linux BTF .BTF/.BTF.ext sections in ELF binaries. The i386 scanner additionally recovers absolute string cross-references that RIP-relative x86-64 analysis does not encounter."
      },
      {
        "slug": "deep-jni-analysis",
        "title": "DeepJNIAnalysis",
        "summary": "Deep disassembly analysis of JNI functions: vtable dispatch patterns, structure field accesses, and internal state management. Goes beyond surface-level JNI registration to trace how native methods interact with Java objects via JNIEnv."
      },
      {
        "slug": "dependency-and-supply-chain-tooling",
        "title": "Software Composition & Supply Chain",
        "summary": "Extract a software bill of materials from a stripped firmware binary. Identifies embedded open-source library versions, build toolchain strings, and dynamic linker dependencies without source code or debug symbols."
      },
      {
        "slug": "dependency-confusion-scanner",
        "title": "DependencyConfusionScanner",
        "summary": "Extract dependency confusion attack surface from compiled binaries. Build systems embed registry URLs, package cache paths, and internal package names as strings in the final binary. These strings reveal which internal package names could be registered on public package managers to mount a dependency confusion attack."
      },
      {
        "slug": "deprecated-crypto-scanner",
        "title": "DeprecatedCryptoScanner",
        "summary": "Identify deprecated cryptographic algorithms in stripped firmware without taint analysis. SemanticSearcher can query for crypto-related strings and TaintTracker can trace how values flow through the binary."
      },
      {
        "slug": "deprecated-func-scanner",
        "title": "DeprecatedFuncScanner",
        "summary": "Detect CWE-242 without taint analysis. gets(), mktemp(), tmpnam(), and getwd() have no safe use. Their presence in PLT is a confirmed finding regardless of call context, no path analysis or data-flow tracing needed. Before this module, these functions would only surface if a TaintTracker happened to sweep the same binary."
      },
      {
        "slug": "deprecated-unsafe-function-scanning",
        "title": "Deprecated and Unsafe Function Scanning",
        "summary": "Detect CWE-242/CWE-377 in stripped binaries without taint analysis: identifying unconditionally dangerous functions gets, mktemp, tmpnam, getwd directly from PLT entries, computing the overflow offset at each gets call site from the preceding LEA instruction, and reporting the reachability chain per call site."
      },
      {
        "slug": "dex",
        "title": "Android DEX Disassembly, Lifting & Scanning",
        "summary": "Analyze Dalvik Executable (DEX) bytecode at three levels: smali-style disassembly with DEXDisasm, pseudo-Java with DEXLifter, and APK-wide security screening with DexAnalyzer. These tools read .dex inside APKs; they do not decompile ART's compiled .oat or .vdex artifacts."
      },
      {
        "slug": "dex-disassembly-and-lifting",
        "title": "DEX Disassembly & Pseudo-Java Lifting",
        "summary": "DEXDisasm decodes DEX code items into smali-style text with resolved references. DEXLifter translates those instructions into readable pseudo-Java, preserving annotated pseudo-smali where higher-level recovery is incomplete."
      },
      {
        "slug": "disasm-helper",
        "title": "_disasm_helper: Shared Disassembly Utility",
        "summary": "Ten modules in modules/ assumed a ctx.disasm_func() method that does not exist on BinaryContext. Each called it and silently returned nothing."
      },
      {
        "slug": "disk-image-extractor",
        "title": "DiskImageExtractor",
        "summary": "Analyzing embedded Linux disk images required knowing the Sleuth Kit CLI (fls/icat), computing partition sector offsets from fdisk output, and running per-file commands manually. No ablation API existed for structured, path-navigable filesystem access."
      },
      {
        "slug": "dns-service-posture",
        "title": "DNS Service Posture",
        "summary": "Probe DNS nameservers for AXFR/IXFR zone transfer acceptance, UDP ANY amplification reflector status, open recursive resolver status, EDNS0 COOKIE support source-port predictability indicator, BIND version disclosure via CHAOS class query, and DNS-over-TLS DoT, TCP/853 and DNS-over-HTTPS (DoH) encrypted resolver exposure: via modules/streaming_enum.py probe_dns_zone_transfer(), probe_dns_recursion(), and probe_dns_dot_doh()."
      },
      {
        "slug": "docker-enum",
        "title": "Docker / Container Enumeration",
        "summary": "Docker API and container attack surface enumeration: exposed Docker sockets, container escape opportunities, privileged containers, mounted host paths, and credential material in environment variables."
      },
      {
        "slug": "docker-inventory-and-posture",
        "title": "Container & Kubernetes Security",
        "summary": "Enumerate running Docker containers, images, volumes, and network configurations, and assess container isolation posture socket exposure, privileged flags, capability grants, image security: from a compromised host with Docker socket access, via modules/docker_enum.py."
      },
      {
        "slug": "documentation-prose-checks",
        "title": "Workflow Document",
        "summary": "Provide schema-validated stage output and deterministic routing for the Ablation analysis workflow: ensuring that finding_confirmation stages include required byte_proof, that stage transitions follow the defined pipeline order, and that uncommitted session state is detected before context compaction."
      },
      {
        "slug": "documentation-wiki",
        "title": "Documentation Wiki Publishing",
        "summary": "The Documentation Wiki turns Ablation's existing docs/ library into a navigable GitHub Wiki. It gives readers a Home page, a persistent sidebar, and smaller topic indexes without creating a second set of documentation to maintain."
      },
      {
        "slug": "docx-re-extractor",
        "title": "DocxReExtractor",
        "summary": "ASIC specifications live in Word documents. The HCC Specification V1.3.1 is a .docx file with 198 paragraphs and 13 tables. Register maps, bit-field definitions, and protocol constants are in tables with columns like Bit#, Default, Function. These can't be grepped or fed to VerilogSemantic."
      },
      {
        "slug": "dominators-and-loop-analysis",
        "title": "Dominators and Loop Analysis",
        "summary": "Build dominator tree, post-dominator tree, and identify natural loops from a CFG: providing the structural information required for structured control-flow recovery (Structurizer), join-block detection at if/else merge points, and loop back-edge identification for fixpoint iteration termination."
      },
      {
        "slug": "dtw-function-homolog-matching",
        "title": "DTW Function Homolog Matching",
        "summary": "Find cross-version function homologs using Dynamic Time Warping on opcode category sequences: tolerating basic-block insertions and deletions that 4-gram Jaccard similarity penalizes unfairly, enabling accurate identification of where a function moved or was split between firmware versions."
      },
      {
        "slug": "dtw-matrix-profile-similarity",
        "title": "Sequence-Based Function Matching",
        "summary": "DTWMatcher scores similarity between opcode category sequences across two firmware versions to determine whether two functions are homologs. MatrixProfileDiff then localizes exactly which instruction window changed within a confirmed homolog pair. Running both in sequence answers two questions: is this the same function, and what specifically was patched."
      },
      {
        "slug": "dynamic-sandbox",
        "title": "Dynamic Function Emulation",
        "summary": "Executes leaf functions in a Unicorn emulator with controlled register inputs and captures behavioral evidence that static analysis cannot produce."
      },
      {
        "slug": "ecu-a2l-parser",
        "title": "EcuA2LParser",
        "summary": "1. No A2L format support. ASAM/ASAP2 A2L is the industry-standard ECU calibration description format. Every major OEM and supplier uses it: Bosch EDC16, EDC17, MED17, Continental, Delphi, Siemens, Denso, ZF, and most others. A single EDC16U34 A2L file covers 11,427 calibration objects; an EDC17CP46 covers 26,016."
      },
      {
        "slug": "ecu-arch-detector",
        "title": "EcuArchDetector",
        "summary": "1. No ISA identification for unknown flat ECU ROMs. When a ROM image arrives without any container format no ELF, no IHEX, no SREC wrapper, there is no reliable way to know what instruction set it contains before Ablation selects a decoder. Choosing the wrong decoder silently misaligns on every instruction, making all downstream RE work garbage."
      },
      {
        "slug": "ecu-architecture-detector",
        "title": "ECU Architecture Detection",
        "summary": "Fingerprint the ISA of flat ECU ROM images: scoring ARM Cortex-M, Infineon TriCore AURIX, M68K/CPU32, PowerPC 32-bit Book E, PowerPC VLE, Renesas SH-2A, M32R, and Infineon/Siemens C166/C167 candidates using reset vectors, opcode density statistics, and pointer address-range analysis without requiring an ELF header."
      },
      {
        "slug": "ecu-c28x-decoder",
        "title": "TI TMS320C28x Decoding",
        "summary": "EcuC28xDecoder decodes a control-flow-focused subset of TI TMS320C28x instructions from raw code bytes. It handles common 16- and 32-bit branches, calls, returns, loops, and direct-call function discovery. It is not a full C28x disassembler or pseudo-C decompiler."
      },
      {
        "slug": "ecu-cal-parsers",
        "title": "ECU Calibration Definition Parsers",
        "summary": "ablation/analyzers/ecu_cal_def.py: shared dataclasses CalibrationTable and CalibrationAxis. ablation/analyzers/ecu_xdf_parser.py: TunerPro XDF (XML) parser."
      },
      {
        "slug": "ecu-conescan-parser",
        "title": "EcuConescanParser",
        "summary": "1. No conescan format support. The ConnorRigby conescan project carries ECU definitions for Mazda Renesis and L8 engines on SH705x and SH7055 MCUs."
      },
      {
        "slug": "ecu-m68k-decoder",
        "title": "Motorola M68K / CPU32 Decoding",
        "summary": "EcuM68kDecoder disassembles Motorola 68000-family code with Capstone and discovers likely function entries in flat CPU32 ROMs. It wraps instructions in a common typed model for downstream ECU analysis. It does not emit pseudo-C."
      },
      {
        "slug": "ecu-nissan-parser",
        "title": "EcuNissanParser",
        "summary": "1. No Pytrex Nissan format support. Pytrex NissanDefinitions is the primary open-source calibration definition set for Nissan SH705x ECUs, covering the 350Z, G35, Altima, Maxima, Sentra, Stagea, Skyline, Murano, and 11 other models across 188 ECU variants."
      },
      {
        "slug": "ecu-rom-layout-analyzer",
        "title": "EcuROMLayoutAnalyzer",
        "summary": "1. No region map for ECU ROMs. Before this module, applying any ECU scanner to a firmware dump required knowing which address range held code and which held calibration data. For a 2 MB GM E38 PCM image, the first 1.6 MB is PPC32 application code; a 208 KB erased gap separates it from 256 KB of calibration tables at the end."
      },
      {
        "slug": "ecu-romraider-parser",
        "title": "EcuRomRaiderParser",
        "summary": "1. No RomRaider XML support. The Auto-ECU-RE corpus contains 6 community definition files in RomRaider XML format covering BMW Siemens MS43, MS45, MS48, and Subaru Denso SH705x. No Ablation parser existed for this format."
      },
      {
        "slug": "ecu-security-access-scanner",
        "title": "ECU Security Analysis",
        "summary": "1. No SecurityAccess static-seed fingerprinter for M68K/CPU32 ECUs. The GM P-series PCM family P01, P04, P05, P08, P10, P11, P59 runs on Motorola CPU32, which is a M68K derivative. Before this module, there was no way to detect the static-seed requestSeed flaw in M68K ROM images."
      },
      {
        "slug": "ecu-sh2a-decoder",
        "title": "EcuSH2aDecoder",
        "summary": "1. No SH-2A instruction decoding. Capstone 5.0.7 does not support the Renesas SH-2A ISA SH7058/SH7059, used in Honda and Subaru ECUs."
      },
      {
        "slug": "ecu-vle-decoder",
        "title": "PowerPC VLE Decoding",
        "summary": "EcuVLEDecoder decodes NXP PowerPC Variable Length Encoding (VLE) instructions from raw automotive ROM images. It handles a defined set of 16-bit SE and 32-bit VLE encodings, classifies control flow, and proposes function starts from common prologues. It is a decoder and function-discovery aid, not a pseudo-C decompiler."
      },
      {
        "slug": "electron-application-auditing",
        "title": "Electron Application Auditing",
        "summary": "Scan Electron application JavaScript source for security misconfigurations: detecting nodeIntegration enabled in renderer processes, missing IPC sender validation, contextIsolation disabled, TLS bypass flags, DevTools enabled in production builds, and missing contextBridge isolation patterns across extracted .asar archives."
      },
      {
        "slug": "electron-security-scanner",
        "title": "Electron Security Scanner",
        "summary": "Desk VoIP Client Desktop v8.0 build 67 is an Electron/Chromium SIP phone client. Manual source review of the extracted app.asar produced seven confirmed findings that required reading the Electron security model from scratch each engagement, no automated scanner existed."
      },
      {
        "slug": "elf-anomaly-scanner",
        "title": "ELFAnomalyScanner",
        "summary": "Detect ELF structural anomalies that indicate packing, manual construction, or shellcode injection. BuildIntegrityAnalyzer checks hardening flags. EntropyAnalyzer checks section entropy. Neither checks whether the ELF structure itself is internally consistent."
      },
      {
        "slug": "elf-internals-and-hardening",
        "title": "ELF Internals and Hardening",
        "summary": "Parse ELF32 and ELF64 binaries without external dependencies: extracting section headers, symbol tables, entry points, and architecture metadata, and surface the hardening indicators that determine whether mitigations like NX, PIE, RELRO, and stack canaries are present."
      },
      {
        "slug": "elf-recovery-from-physical-memory-dumps",
        "title": "PS3 SELF Decryption",
        "summary": "Decrypt PS3 SELF Signed ELF files programmatically inside a Python pipeline: auto-detecting the correct keyset from the SCE header key_rev field, applying AES-128-CBC decryption with the correct ERK/RIV pair, and producing a standard ELF that BinaryContext.load_or_build() can parse."
      },
      {
        "slug": "elf-vtable-reconstructor",
        "title": "ELF VTable Reconstructor",
        "summary": "Reconstructs C++ virtual dispatch tables from x86-64 ET_DYN ELF shared libraries without executing the binary. Walks .rela.dyn for R_X86_64_RELATIVE type 8, in-library functions and R_X86_64_64 type 1, exported symbol references relocation entries to build a slot-index → function-VA map."
      },
      {
        "slug": "embedded-elf",
        "title": "Embedded ELF discovery",
        "summary": "Firmware containers can include ELF payloads at arbitrary offsets. The four-byte \\x7fELF signature alone is not enough: bitstreams and compressed data can contain the same bytes. find_embedded_elf() accepts only structurally valid images and returns their exact payloads."
      },
      {
        "slug": "embedded-rootfs-scanner",
        "title": "EmbeddedRootfsScanner",
        "summary": "Every embedded Linux firmware image (PetaLinux, OpenWRT, Yocto, Buildroot) requires the same manual security checks: empty/weak credentials, inetd dangerous services, systemd autostart units, SSH config, SUID binaries. These were repeated manually on every new image."
      },
      {
        "slug": "embedding-fine-tuning",
        "title": "Function Signature Library",
        "summary": "Match unknown stripped functions against a behavioral signature library: using the same BAAI/bge-small-en-v1.5 model loaded for SemanticSearcher: to rename functions from fn_0x1d700 to likely:memcpy when similarity exceeds a confidence threshold, without requiring symbol recovery or decompilation."
      },
      {
        "slug": "encoding-dag",
        "title": "Architecture Definition Language",
        "summary": "A DAG (Directed Acyclic Graph) adapter language defines instruction set architecture semantics as a graph. Each instruction maps to a node in the graph. Edges between nodes represent dataflow: the output of one instruction becomes the input of another. The DAG structure makes instruction semantics composable and traversable without ad-hoc parsing."
      },
      {
        "slug": "engine-pattern-library",
        "title": "Game Engine Analysis",
        "summary": "Engine code labeling for PC game reverse engineering. Labels functions in a stripped game binary as known engine code: UE4/UE5, id Tech 6/7, Unity il2cpp, Source 2, and CryEngine. The labeling uses three passes of increasing cost and decreasing precision."
      },
      {
        "slug": "entropy-analyzer",
        "title": "EntropyAnalyzer",
        "summary": "Warn before running taint analysis on packed firmware. SemanticSearcher and TaintTracker produce poor results on packed or encrypted ELF sections because the code visible to the disassembler is compressed data, not instructions. Without a pre-analysis entropy check, an analyst can spend time on a target that returns no findings."
      },
      {
        "slug": "entropy-mapper",
        "title": "Packed & Encrypted Region Detection",
        "summary": "Maps a firmware binary by Shannon entropy before any analysis begins, classifying every region as encrypted, executable, sparse, or padding. Sections approaching H=8.0 bits/byte hold encrypted or compressed data; analysis effort concentrates on decrypted plaintext regions first."
      },
      {
        "slug": "epilogue-share-scanner",
        "title": "EpilogueShareScanner",
        "summary": "1. Phantom interprocedural taint paths on compiler-optimized automotive ECU firmware. When a compiler merges the epilogue of several functions into one shared block and uses an unconditional jump to reach it, run_interprocedural() sees the shared block's address in ctx.func_starts and treats it as an independent function."
      },
      {
        "slug": "etw-provider-extraction",
        "title": "ETW Provider Extraction",
        "summary": "Enumerate Event Tracing for Windows (ETW) provider registrations and event write sites in a Windows PE binary: identifying security-relevant operations that produce no ETW telemetry detection gaps and reporting known security-relevant provider GUIDs."
      },
      {
        "slug": "etw-provider-extractor",
        "title": "ETWProviderExtractor",
        "summary": "No ETW provider inventory. ETW Event Tracing for Windows is the primary telemetry layer that EDR products and Windows security features depend on. A binary that imports EventRegister but whose provider GUID you don't know is invisible to any GUID-based filtering or suppression tool."
      },
      {
        "slug": "evidence-scoring-and-probe-ranking",
        "title": "Evidence Scoring & Validation",
        "summary": "Rank candidate analysis probes by expected value against a set of surviving vulnerability hypotheses: computing predicted_disagreement × observability × analyzer_reliability / estimated_cost to select the probe most likely to resolve hypothesis uncertainty and eliminate false positives with minimum analyst effort."
      },
      {
        "slug": "exploitability-context-checks",
        "title": "Allowlist Sanitizer Detection",
        "summary": "Detect allowlist-style byte-validator functions in x86-64 ELF binaries: determining whether they enforce a character set that structurally blocks shell metacharacter injection, and cross-reference these validators against TaintTracker sink findings to downgrade exploitability ratings for arguments that cannot contain metacharacters."
      },
      {
        "slug": "export",
        "title": "YARA, JSON & SARIF Export",
        "summary": "Ablation sweep results and confirmed findings export to SARIF 2.1.0, flat JSON, or YARA detection rules. All three formats are generated from the same PatternLibrary.sweep() or FindingRegistry.list_findings() output so no re-analysis is required to produce any format."
      },
      {
        "slug": "expr-lifter",
        "title": "Expression Analysis",
        "summary": "Arch-neutral expression simplification, value numbering, and rule-based IR lifting."
      },
      {
        "slug": "felix-firmware",
        "title": "FELIX",
        "summary": "Reusable code: ablation/analyzers/xilinx_npi.py, ablation/analyzers/versal_pdi.py, and ablation/analyzers/microblaze_decoder.py."
      },
      {
        "slug": "file-versus-socket-input-discrimination",
        "title": "File vs. Socket Input Discrimination",
        "summary": "Classify fgets-sourced TaintFindingARM64 results by whether the FILE* argument originated from a file handle (fopen/fopen64/freopen/tmpfile) or a socket (fdopen(accept(.))/fdopen(socket(.))): reducing false positives where fgets is used only for local config-file reads, not network input."
      },
      {
        "slug": "finding-corpus-mining",
        "title": "CMDB Attack Surface Mapping",
        "summary": "Enumerate the Appliance OS/Web Appliance CMDB attack surface: finding every cmf_query_create() call site, identifying the CMDB table being accessed, and determining which tables have callers that also call exec-class sinks in the same function: enabling targeted TaintTracker runs on only the CMDB-to-sink callers instead of the full binary."
      },
      {
        "slug": "finding-registry",
        "title": "Finding Registry",
        "summary": "Persist every confirmed vulnerability finding from every RE engagement to a local SQLite database and retrieve embeddings of past findings as seeds for semantic search on new binaries, so each confirmed finding automatically increases detection coverage for all future targets."
      },
      {
        "slug": "finding-registry-additions",
        "title": "FindingRegistry: STRIDE and DREAD Additions",
        "summary": "SKILLS reports required manual STRIDE categorization for every finding. The mapping from CWE class to STRIDE letter is deterministic and should be automated."
      },
      {
        "slug": "finding-validation",
        "title": "Exploit Path Validation",
        "summary": "Symbolic path solving answers the question taint analysis cannot: not \"does attacker-controlled data reach this sink?\" but \"is there a concrete input that causes execution to actually reach this sink?\" The distinction matters because taint analysis is sound-over-approximate."
      },
      {
        "slug": "firmware-analysis",
        "title": "Firmware Analysis",
        "summary": "Decrypts and extracts proprietary firmware through a three-stage key recovery chain. Huawei VRP squashfs with ARM64 BCJ filter is also supported. Both tools target formats where standard extraction tools silently fail."
      },
      {
        "slug": "firmware-auth-bypass-detector",
        "title": "FirmwareAuthBypassDetector",
        "summary": "Detect unsigned firmware flashers in a single function call. Before this module, identifying CWE-347 in a PE firmware programmer required manually checking the IAT for WinVerifyTrust and correlating it against HID/USB/serial imports."
      },
      {
        "slug": "firmware-container-key-extractor",
        "title": "FirmwareContainerKeyExtractor",
        "summary": "Hardware Appliance Gateway cert keys were inaccessible. ApplianceHardwareExtractor removes the outer XOR layer from Appliance OS hardware .out files and recovers key confidence above 0.80. The inner gzip partitions remain encrypted because they carry a second layer: a stream cipher whose key is embedded in the firmware container's RSA signature block."
      },
      {
        "slug": "firmware-containers",
        "title": "Firmware Container Modules",
        "summary": "Parsers for binary firmware container formats and video container forensics. Parses partitioned firmware images that use a plaintext header and a fixed-record partition table. No encryption or compression at the container level; individual partitions may be gzip, ext2/3/4, xz, ELF, cpio, or other formats detected automatically."
      },
      {
        "slug": "firmware-extraction",
        "title": "Network Appliance Firmware Analysis",
        "summary": "Extract Appliance OS hardware firmware images using a two-stage pipeline: outer 64-byte XOR key recovery via IC + frequency analysis, followed by inner partition encryption key recovery via RC4 known-plaintext attack and PKCS#1 v1.5 block scanning: making inner ELF and filesystem partitions available for static analysis."
      },
      {
        "slug": "firmware-flasher-trust-checks",
        "title": "Firmware Flasher Trust Checks",
        "summary": "Detect PE-format firmware update executables that lack Authenticode signature verification: the trust anchor for the entire firmware update chain: by checking the IMAGE_DIRECTORY_ENTRY_SECURITY data directory entry and analyzing update dispatch code for WinVerifyTrust / CryptVerifyMessageSignature import presence versus absence: via ablation/analyzers/kernel_driver_analyzer.py KernelDriverAnalyzer."
      },
      {
        "slug": "firmware-key-corpus",
        "title": "Firmware Key Corpus",
        "summary": "Classifies recovered firmware keys against a cross-image family table and flags any unrecognized key variant as a potential finding. An anomalous key count, a version shipping more key files than its family table entry predicts: it surfaces before decryption begins."
      },
      {
        "slug": "firmware-parsing",
        "title": "Firmware Parsing: From Artifacts to Analysis",
        "summary": "A firmware package is not always a program. It may be a text representation of a program, a filesystem containing many programs, or an executable format that a general ELF loader does not understand. Parsing turns those outer representations into precise inputs for reverse engineering."
      },
      {
        "slug": "firmware-pki-checker",
        "title": "FirmwarePKIChecker",
        "summary": "Detect firmware images that lack cryptographic signature structures for secure boot enforcement. The existing BuildIntegrityAnalyzer checks hardening flags on compiled binaries."
      },
      {
        "slug": "firmware-signature-and-secret-triage",
        "title": "Firmware Extraction & Triage",
        "summary": "Scan raw firmware for embedded filesystems, compression formats, security-relevant strings, and entropy transitions, then extract partitions from supported fixed-record firmware containers."
      },
      {
        "slug": "flat-binary-func-start-scanner",
        "title": "FlatBinaryFuncStartScanner",
        "summary": "1. No function-start discovery for flat ROM images without a known ISA. Every per-ISA decoder EcuSH2aDecoder, EcuVLEDecoder, and EcuM68kDecoder exposes its own function_starts() method, but all of them require you to already know the ISA before you call them."
      },
      {
        "slug": "flat-rom-function-discovery",
        "title": "Flat ROM Function Discovery",
        "summary": "Fingerprint the instruction set architecture of a flat ECU ROM image from raw bytes: identifying the ISA from reset vector patterns, instruction density signatures, and byte-level statistical features: then discover function start addresses using ISA-specific prologue patterns on the identified architecture."
      },
      {
        "slug": "flywheel",
        "title": "Cross-Target Learning",
        "summary": "Every confirmed finding becomes a search pattern. Every new engagement runs all prior confirmed findings automatically. 1. Confirmed findings died at the end of an engagement. After a long engagement with 30 confirmed findings, none of that work carried forward. The next binary started from zero."
      },
      {
        "slug": "forensics-enum",
        "title": "Forensics Enumeration",
        "summary": "Detect Windows rootkit indicators SEH chain access, SSDT hooks, DPC/timer abuse, live Linux memory artifacts anonymous RWX mappings, /dev/shm execution, and interpreter injection, forensic artifact presence $MFT, LNK files, Prefetch, EVTX, and binary obfuscation patterns: from raw binary data or live procfs: via modules/forensics_enum.py."
      },
      {
        "slug": "forge",
        "title": "Module Security Quality Gate",
        "summary": "FORGE is the production gate for every Python module in Ablation. Before any new or changed .py file gets a git add, FORGE checks a cache for a prior SAFE CODE audit result. On a cache miss it raises ForgeAuditRequired, which tells you to read the file and do the 10-section review inline in your frontier LLM Code session."
      },
      {
        "slug": "fork-exec-classification",
        "title": "Fork-Exec Classification",
        "summary": "Classify fork() callers in x86-64 ELF binaries as WORKER, EXEC_AFTER_FORK, or EXIT_IN_CHILD: enabling elimination of fork callers that never load a new process image from injection-vector analysis, reducing false-positive command injection findings from SinkArgClassifier and TaintTracker on execve/system sinks in worker-process callers."
      },
      {
        "slug": "format-string-scanner",
        "title": "Format-String Vulnerabilities",
        "summary": "A format string vulnerability (CWE-134) occurs when an attacker-controlled string reaches a printf-family function as the format argument rather than as a value argument. The format argument controls the number and types of values read from or written to memory."
      },
      {
        "slug": "format-string-scanner-la64",
        "title": "FormatStringScannerLA64",
        "summary": "FormatStringScanner (x86-64) cannot run on LoongArch64 binaries: it requires Capstone's x86 backend, which does not exist for LA64. Its .rodata detection method - recognising a RIP-relative LEA instruction - has no equivalent on LA64."
      },
      {
        "slug": "format-string-scanning",
        "title": "Format String Scanning",
        "summary": "Detect format string vulnerabilities in x86-64 ELF binaries by identifying call sites where the format argument of printf/fprintf/syslog and similar functions is not a .rodata string literal: covering the full printf family, syslog, err/warn, and user-supplied callable tables per TAOSSA Chapter 8."
      },
      {
        "slug": "fortibuild-track-classifier",
        "title": "ApplianceBuildTrackClassifier",
        "summary": "No way to predict a firmware image's key set without running the full extraction pipeline. VMDK conversion and debugfs extraction take 30-90 seconds per image. The M/F build track appears in the filename and deterministically predicts whether the image ships one or three cert keys."
      },
      {
        "slug": "fortimail-vm-key-extraction",
        "title": "Mail Appliance VM Key Extraction",
        "summary": "Extract PKI private key material fgt_512.key, fgt_2048.key from Mail Appliance VM firmware distributed as VMware OVF/VMDK packages: using a root-free pipeline of OVF zip extraction, VMDK-to-raw conversion via qemu-img, MBR partition table parsing, and debugfs ext4 access to recover keys from datafs.tar.gz on the P2 partition."
      },
      {
        "slug": "fortimail-vmdk-extractor",
        "title": "MailApplianceVmdkExtractor",
        "summary": "ablation/analyzers/appliance_vmdk_extractor.py. Mail Appliance VM firmware ships as an OVF/VMDK package rather than a .out file. Its PKI keys fgt_512.key and fgt_2048.key live in datafs.tar.gz on the P2 ext4 partition of the virtual disk, a layout that ApplianceHardwareExtractor and FirmwareContainerKeyExtractor do not handle."
      },
      {
        "slug": "frame-pointer-and-memory-range-state",
        "title": "COM Attack Surface Mapping",
        "summary": "Enumerate the COM attack surface of a Windows PE binary: detecting self-registering COM servers (via DllRegisterServer/DllGetClassObject exports), all CLSIDs referenced in the binary's string table and .rdata, and CoCreateInstance/CoCreateInstanceEx call sites: providing a complete map of what COM objects a binary exposes and activates."
      },
      {
        "slug": "func-reachability",
        "title": "FuncReachabilityAnalyzer",
        "summary": "Determine whether a function is reachable at runtime: filtering dead code from SinkArgClassifier findings before taint tracing begins."
      },
      {
        "slug": "function-corpus-builder",
        "title": "Function Corpus Builder",
        "summary": "Populate func_id.db with ANGR_INFERRED function records for binaries with no prior RE coverage: enabling SemanticSearcher.build_corpus() to index new firmware libraries and include them in semantic queries without requiring manual RE work on each function."
      },
      {
        "slug": "function-identity-database",
        "title": "Function Identification & Naming",
        "summary": "Persistent SQLite store of confirmed and inferred function records, prior RE findings, and semantic embeddings: the central shared state for SemanticSearcher, CorpusBuilder, SigLibrary, RAGRetriever, and FindingRegistry across all targets and engagements."
      },
      {
        "slug": "function-profiler",
        "title": "Function Profiler",
        "summary": "Generate a complete behavioral profile of a single function in one call: the strings it references, every call site with argument values inferred by register tracing, and flags on any call that reaches a dangerous sink: replacing the four-call manual sequence of callees, dump, annotate, and string lookup."
      },
      {
        "slug": "game-re",
        "title": "Game and Legacy RE",
        "summary": "Labels stripped game binaries as known engine code so the analyst works only on game-specific logic. Also covers PS3 Cell SPU decoding and Mac OS 8/9 PEF binaries."
      },
      {
        "slug": "gem-agent-bridge",
        "title": "AI Agent Bridge",
        "summary": "The AI Agent bridge puts the user's real interactive agent CLI inside the GEM workbench. GEM does not supply a model, simulate an agent, or run a second chatbot. The user chooses the executable and retains control of authentication, permissions, provider policy, and tool behavior."
      },
      {
        "slug": "gem-directory-inventory",
        "title": "Directory Inventory",
        "summary": "Directory inventory turns a material directory into a small, honest starting point for an investigation. GEM records the real top-level entries and lets the agent and user decide what deserves deeper analysis. It does not claim that a directory tree has been recursively analyzed."
      },
      {
        "slug": "gem-independent-workspaces",
        "title": "Independent Workspaces",
        "summary": "Independent workspaces let a researcher investigate multiple targets or terminal directories without mixing their discoveries, selections, or CLI working state. Each GTK Lab pairs an investigation tree with a real agent terminal. The workspace, not the user's memory, tracks which work belongs to which Lab."
      },
      {
        "slug": "gem-investigation-lab",
        "title": "Lab & Navigation",
        "summary": "The Investigation Lab is the navigable record of an agent-guided reverse-engineering session. It organizes artifacts, functions, evidence, observations, hypotheses, findings, and notes into a tree rather than forcing the user to reconstruct the investigation from a long terminal conversation."
      },
      {
        "slug": "gem-layout-preferences",
        "title": "Layout Preferences",
        "summary": "Layout preferences let the user arrange the Lab and the embedded AI Agent without changing the investigation's content. Four visual choices support different screens, reading habits, and working styles while preserving the same tree, chart, terminal, selection, and session history."
      },
      {
        "slug": "gem-operating-system-support",
        "title": "Operating System Support",
        "summary": "GEM provides native workbenches for Windows, MacOS, and Linux while preserving the same authoritative session model: real agent terminals, independent investigation history, visual navigation, review controls, and saved preferences."
      },
      {
        "slug": "gem-performance",
        "title": "GEM Performance and Investigation Memory",
        "summary": "GEM primarily solves investigation memory and coordination, not raw analysis speed. Ablation and the real agent CLI still perform the actual reverse engineering."
      },
      {
        "slug": "gem-project-memory",
        "title": "Persistence & Isolation",
        "summary": "Project memory makes an investigation resumable without treating an AI Agent's chat history as a database. GEM records the target, discoveries, selections, bookmarks, terminal directories, and preferences in the project directory. The human can return to the same Lab and direct new work from the recorded state."
      },
      {
        "slug": "gem-review-workflow",
        "title": "Review & Evidence Integrity",
        "summary": "The review workflow records what has been inspected, what remains unresolved, and what a human has actually reviewed. It separates agent output from human judgment instead of turning every discovered node into a confirmed vulnerability."
      },
      {
        "slug": "gem-terminal",
        "title": "Terminal",
        "summary": "The GEM terminal embeds the user's actual interactive CLI beside the investigation Lab. It is a real terminal, not a chatbot transcript or a model built into the application. The user can inspect output, answer agent prompts, approve commands, and continue analysis without moving between windows."
      },
      {
        "slug": "gem-token-allocation",
        "title": "Token Allocation",
        "summary": "Token Allocation is a working strategy for spending an AI Agent's limited context on the current investigation instead of repeatedly rediscovering it. GEM's visual workspace provides external memory: the human and agent can inspect a selected node, its evidence, and its status rather than replaying an entire session."
      },
      {
        "slug": "gem-visual-navigation",
        "title": "Visual Navigation",
        "summary": "Visual navigation lets the investigator see the shape of a reverse-engineering session instead of reconstructing it from a long terminal history. GEM provides a tree, breadcrumbs, Rings, and Treemap over the same authoritative event graph."
      },
      {
        "slug": "generic-dataflow-worklist",
        "title": "XOR Key Recovery",
        "summary": "Recover repeating multi-byte XOR keys from firmware images using three attack modes: magic-byte known-plaintext attack (KPA), index-of-coincidence (IC) key-length estimation, and frequency-analysis key byte recovery: automating what was previously a manual Vigenère-style attack on each new firmware target."
      },
      {
        "slug": "generic-vulnerability-profile-sweeps",
        "title": "Generic Vulnerability Profile Sweeps",
        "summary": "Sweep all registered PatternLibrary query strings against a new binary using SemanticSearcher: automatically replaying confirmed patterns from prior engagements on new targets using BAAI/bge-small-en-v1.5 cross-architecture semantic similarity, step 5 of the RE workflow."
      },
      {
        "slug": "global-symbol-and-bss-tracking",
        "title": "Global Symbol and BSS Tracking",
        "summary": "Locate functions that walk a [start, end) range from adjacent pointer-sized BSS globals: tracing forward taint propagation from BSS symbol pairs to detect decrypt loops and memory processing routines that consume initrd_start/initrd_end pairs in stripped kernel binaries."
      },
      {
        "slug": "go-binary-re",
        "title": "Go Binary RE",
        "summary": "Go binary reverse engineering for Mach-O and ELF targets Go 1.16+: pclntab function table parsing, command dispatch map reconstruction, message frame format inference from bufio.Reader call chains, and RIP-relative pointer resolution."
      },
      {
        "slug": "go-dangerous-call-graph",
        "title": "Go Dangerous Call Graph",
        "summary": "Map every os/exec call site in a stripped Go binary: resolving the static command string argument using pclntab function boundaries and GoStringResolver LEA/MOV tracking, so every relative-path and bare-name subprocess invocation surfaces as a named finding before any manual disassembly."
      },
      {
        "slug": "go-dangerous-callers",
        "title": "GoDangerousCallers",
        "summary": "Pre-built callgraph scanner for Go binaries: identifies dangerous call sites unsafe.Pointer casts, reflect.NewAt, os.exec, and net/http.Get with rodata-first string extraction and Go itab resolution. Single text scan builds the full callgraph; subsequent lookups are O(1)."
      },
      {
        "slug": "go-garble-re",
        "title": "Go Garble RE",
        "summary": "Reverse engineering of garble-obfuscated Go binaries: deobfuscates symbol names using hash correlation against known Go stdlib and common import paths, reconstructs pclntab when name hashes have been overwritten, and identifies garbled type assertion patterns."
      },
      {
        "slug": "go-string-recovery",
        "title": "Go String Recovery",
        "summary": "Resolve Go 1.17+ AMD64 non-NUL-terminated strings in stripped binaries: detecting the lea rax, [rip+disp] / mov ebx, N call-site pattern and reading the exact string bytes from .rodata, eliminating the truncation errors caused by NUL-scan string recovery on Go binaries."
      },
      {
        "slug": "go-subprocess-surface",
        "title": "Go Subprocess Surface",
        "summary": "Enumerate os/exec.Command and exec.Cmd.Start/Run call sites in stripped Go binaries: classifying each site by command path type relative, path, absolute, dynamic to identify PATH injection and CWD injection attack surfaces."
      },
      {
        "slug": "go-x86-strip-scanner",
        "title": "GoX86StripScanner",
        "summary": "ablation/analyzers/go_x86_strip_scanner.py. BinaryContext yields only 3 func_starts. Go's -ldflags=\"-s -w\" strips DWARF."
      },
      {
        "slug": "guardian-pak-extractor",
        "title": "Guardian PAK Extraction",
        "summary": "GuardianPakExtractor functionality in ablation.core.guardian_pak_extractor recovers files from Tandem NonStop Guardian PAK archives. It provides in-memory iteration and optional disk extraction without a NonStop system or a ZIP-compatible tool."
      },
      {
        "slug": "hardcoded-credential-scanner",
        "title": "HardcodedCredentialScanner",
        "summary": "Find credential material in firmware without taint analysis. TaintTracker and SinkArgClassifier trace how attacker-controlled data reaches exec sinks. Neither detects a static secret already embedded in the binary. An AWS access key, a private key PEM block, or a password literal in rodata does not flow anywhere; it just sits there."
      },
      {
        "slug": "hardware-root-discovery",
        "title": "Hardware Root Discovery",
        "summary": "Parse firmware container images with a plaintext partition table, identify partition payload types ELF, ext2/3/4, gzip, xz, SquashFS, JFFS2, extract component version strings and vendor metadata, and perform entropy-based section classification to locate keys, certificates, and compressed code regions: providing the hardware root of trust analysis baseline for firmware security assessment: via ablation/core/firmware_analyzer.py and ablation/analyzers/firmware_container.py."
      },
      {
        "slug": "hardware-root-finder",
        "title": "HardwareRootFinder",
        "summary": "Identifies hardware-assisted security feature usage in stripped firmware: ARM TrustZone SMC calls, x86 SGX instructions, IOMMU/SMMU bypass patterns, secure boot chain verification stubs, and TPM command sequences. Used for determining whether a firmware image has any meaningful hardware security integration or is relying purely on software controls."
      },
      {
        "slug": "harmonyos",
        "title": "HarmonyOS Ark Bytecode Decompilation",
        "summary": "Parse Ark Bytecode (ABC), disassemble ARK instructions, and decompile methods to JavaScript-like pseudocode. The stack is ABCParser for the container, ARKDisasm for instructions, and ABCDecompiler for method- and class-level output."
      },
      {
        "slug": "hash-aes-implementation-recognition",
        "title": "Hash and AES Implementation Recognition",
        "summary": "Identify hash algorithm implementations MD5, SHA-1, SHA-256, SHA-512, CRC32 and hand-rolled AES-128-CBC in ARM32/Thumb2 disassembly: using K-table constant fingerprinting for hash identification and behavioral pattern matching for CBC mode detection."
      },
      {
        "slug": "hdl-html-extractor",
        "title": "HdlHtmlExtractor",
        "summary": "HDL Designer exports VHDL/Verilog as HTML, not as source files. The ATLAS ITk strip detector design environment used Mentor HDL Designer for schematic-driven VHDL entry. Exports produced frameset HTML files rather than raw .vhd files. VerilogSemantic.from_directory() only reads .v/.vhd/.vhdl - it cannot process .htm exports directly."
      },
      {
        "slug": "hdl-version-diff",
        "title": "HDLVersionDiff",
        "summary": "Compare two versions of an HDL source tree and report what changed at the constant, signal, port, and FSM level. VerilogSemantic scans one directory. It has no memory of any other version. When a component ships 8 VHDL generations (BCC v0.2-v0.9), VerilogSemantic can tell you what is in each one but cannot tell you what changed between them."
      },
      {
        "slug": "heap-uaf-scanner",
        "title": "HeapUAFScanner",
        "summary": "Detects use-after-free and double-free patterns in stripped binaries via taint-tracking of heap allocation return values malloc/jemalloc/tcmalloc. Tracks object lifetimes across function boundaries to identify sites where a freed pointer is used after its free, the primary primitive class for modern heap exploitation."
      },
      {
        "slug": "heap-vulnerability-scanner",
        "title": "Heap Memory Vulnerabilities",
        "summary": "Heap memory corruption vulnerabilities arise when a program writes beyond the bounds of a dynamically allocated buffer, frees a pointer twice, uses memory after it has been freed, or miscalculates buffer sizes in a way that causes the allocator to return a buffer smaller than the caller expects."
      },
      {
        "slug": "hisi-rv32-ext",
        "title": "HiSilicon RV32 Extension Decoding",
        "summary": "HiSiliconRV32ExtDecoder wraps Capstone for HiSilicon riscv31/HCC RV32 firmware and intercepts vendor instructions whose lengths or semantics stock Capstone does not model. Its primary purpose is to keep subsequent instruction boundaries correct and expose conservative register-taint metadata."
      },
      {
        "slug": "hisilicon-risc-v-extensions",
        "title": "LoongArch64 KASAN/KCOV-Aware Decoding",
        "summary": "Extend LoongArch64 decoding with a two-pass semantic layer that identifies and strips KASAN shadow-address preamble sequences and KCOV trace instrumentation ghost calls: producing clean instruction frames for taint analysis of CONFIG_KASAN=y / CONFIG_KCOV=y debug kernels where instrumentation noise otherwise obscures real control flow."
      },
      {
        "slug": "host-platform-inventory",
        "title": "Host & Privilege Assessment",
        "summary": "Detect OS family, kernel version, CPU architecture, libc variant, and security capability settings ASLR, NX bit, SELinux/AppArmor status, seccomp on a live host: providing the platform baseline needed to select the correct exploit primitives: via ablation/core/platform_detect.py PlatformDetector."
      },
      {
        "slug": "host-service-discovery",
        "title": "Host/Service Discovery",
        "summary": "Discover live hosts via ICMP echo requests, grab TCP service banners, enumerate mDNS and SSDP service announcements, and fingerprint OS from TTL/response characteristics: building an internal host map from a compromised network position: via modules/net_sniffer.py."
      },
      {
        "slug": "hpux-som",
        "title": "HP-UX SOM and PA-RISC Analysis",
        "summary": "ablation.hpux parses 32-bit big-endian HP-UX System Object Model (SOM) executables and decodes PA-RISC 1.0/1.1 instructions using only the Python standard library. It recovers subspaces, dynamic imports and exports, DLT/PLT linkage, dynamic relocations, and 16-byte unwind records."
      },
      {
        "slug": "http-method-enum-recovery",
        "title": "Apache Module Analysis",
        "summary": "Analyze Apache C module binaries (.so files built against APR/APRUTIL) for security vulnerabilities: finding authentication bypass patterns in ap_hook_check_access handlers, session skip flag logic, and direct DECLINED returns in authentication hooks: as demonstrated by the Appliance Log Analyzer mod_extension.so MFA bypass CVE-2026-22572 / FAZ-CVE22572."
      },
      {
        "slug": "huawei-modified-squashfs",
        "title": "ARC ISA Decoding",
        "summary": "Decode Synopsys DesignWare ARC 700 / ARC HS variable-length firmware: discriminating 16-bit \"compact\" instructions from 32-bit instructions via the 5-bit op5 field (bits[15:11] ≥ 24 → 16-bit; otherwise 32-bit): with function start heuristics via push_s blink prologue scan and graceful upgrade to full Capstone CS_ARCH_ARC disassembly when available."
      },
      {
        "slug": "huawei-squashfs-extractor",
        "title": "HuaweiSquashfsExtractor",
        "summary": "Pure-Python squashfs v4 reader for Huawei VRP firmware. Handles the ARM64 BCJ filter that causes standard tools to fail on V600R024+ images, and fixes two squashfs header field misreadings that cause silent truncation when parsing directory tables."
      },
      {
        "slug": "hyperflex-enum",
        "title": "HyperFlex Enumeration",
        "summary": "Network Appliance HyperFlex attack surface enumeration: HX Connect REST API, iSCSI/NFS exposure, UCSM, APIC, stCtlVM cluster services. Checks for default credentials, unauthenticated API endpoints, and cluster node discovery."
      },
      {
        "slug": "hyperflex-ucs-intersight",
        "title": "HyperFlex/UCS/Intersight Enumeration",
        "summary": "Probe Network Appliance HyperFlex Connect REST APIs, iSCSI/NFS storage interfaces, UCS Manager API, and Intersight management endpoints: extracting version information, cluster health, storage volume credentials, and replication configuration: via modules/hyperflex_enum.py."
      },
      {
        "slug": "hypothesis-engine",
        "title": "Hypothesis Engine",
        "summary": "Structured competing-hypothesis orchestration for binary reverse engineering. Seeds candidate explanations, scores evidence from every analyzer family, ranks probes by expected information gain, and transitions hypotheses to CONFIRMED or REJECTED via deterministic rules."
      },
      {
        "slug": "hypothesis-engine-2",
        "title": "Vulnerability Hypothesis Tracking",
        "summary": "Coordinate the analysis session lifecycle for a single binary: accepting typed hypotheses about call targets, taint flows, or vulnerability classes; recording evidence from Ablation analyzers with EvidenceRelation weights; ranking probes by expected information gain; updating confidence scores after each evidence addition; and persisting the full session to JSON for reproducibility."
      },
      {
        "slug": "i386-absolute-cross-references",
        "title": "i386 Stripped Static Binary Function Discovery",
        "summary": "Discover function starts in stripped statically-linked i386 ELF binaries: where neither .symtab nor .dynsym are populated: using primary push ebp; mov ebp, esp prologue pattern scan and a call-target fallback for -fomit-frame-pointer compiled functions."
      },
      {
        "slug": "i386-call-chain-resolver",
        "title": "I386CallChainResolver",
        "summary": "Multi-level call chain resolver for i386 ELF binaries. Extends CallerArgResolver with automatic multi-level ascent and struct pointer origin tracing."
      },
      {
        "slug": "ibm-timi",
        "title": "IBM i TIMI & Save-File Analysis",
        "summary": "ablation.ibm_timi parses IBM i / OS/400 QSYS save files, verifies record checksums, recovers bounded saved-object items, decodes a verified legacy catalogue, and maps two non-CL plus two OPM CL *PGM layouts. For the OPM objects, it extracts bounded MI instruction, ODV, and OES components and decodes individual CPYNV and CPYBLA instructions."
      },
      {
        "slug": "ibm-w-code-parsing",
        "title": "IBM W-Code Parsing",
        "summary": "Parse IBM XLC compiler W-Code internal IR binary records embedded in XLC-compiled POWER object files: extracting builtin descriptor tables from xlCentry to identify POWER-specific intrinsics, vector operations, MASS math library calls, and IBM-internal control flow nodes that appear as opaque call sites in stripped POWER binaries."
      },
      {
        "slug": "ibm-zos",
        "title": "IBM z/OS Artifact Analysis",
        "summary": "Extract and analyze IBM NETDATA transfers, IEBCOPY PDS/PDSE members, traditional PDS load modules, IEWPLMH program objects, and FB80 Binder definition side-decks with ablation.ibm_zos."
      },
      {
        "slug": "industrial-iot-probes",
        "title": "Industrial/IoT Probes",
        "summary": "Probe Modbus TCP for unauthenticated coil/register read access, test MQTT brokers for anonymous connection acceptance and topic wildcard subscription, probe CoAP servers for resource enumeration without DTLS, and test SNMP for default community strings public, private, community: providing ICS/OT and IoT device exposure assessment: via modules/net_sniffer.py."
      },
      {
        "slug": "inference-endpoint-enumeration",
        "title": "AI & Agent Security",
        "summary": "Enumerate unauthenticated local and external inference platform surfaces: loopback model servers, local runtime daemons, REST /v1/chat/completions APIs, inference management servers, model registries, and vector store administrative interfaces."
      },
      {
        "slug": "injection-and-persistence-indicators",
        "title": "Format String Vulnerability Detection",
        "summary": "Detect format string vulnerabilities in x86-64 ELF binaries: finding printf/fprintf/syslog and family call sites where the format argument is not a string literal in .rodata but instead a function argument, stack variable, or register sourced from recv/read/network input: following the detection algorithm from TAOSSA Chapter 8."
      },
      {
        "slug": "insn-models",
        "title": "Instruction Models insn_arc, insn_x86",
        "summary": "Instruction representation, operand parsing, and disassembler backends for ARC EM/HS (insn_arc.py) and x86/x86-64 (insn_x86.py). These modules define the Insn dataclass that every taint tracker, CFG builder, and analysis engine operates on."
      },
      {
        "slug": "insn_alpha",
        "title": "AlphaEcoffScanner",
        "summary": "Scans DEC Alpha AXP ECOFF (OSF/1) binaries for exec-class sink calls in stripped executables where BinaryContext returns arch=x86_64, func_starts=0."
      },
      {
        "slug": "installer-binary-analyzer",
        "title": "InstallerBinaryAnalyzer",
        "summary": "Enumerate PE binaries embedded in self-extracting installers. BitRock/Bitnami, NSIS, and Inno Setup installers compress their payload into a single EXE stub. Before this module, finding the actual flasher DLLs and drivers inside an installer required extracting it externally with 7z or innounp and guessing which output files mattered."
      },
      {
        "slug": "installer-payload-analysis",
        "title": "Installer Payload Analysis",
        "summary": "Detect self-extracting installer format BitRock LZMA-4.0, NSIS, Inno Setup, decompress the embedded payload, carve all valid PE binaries from the decompressed data, and extract them to a directory for downstream binary analysis: with UPX pre-unpacking when the BitRock stub is UPX-packed."
      },
      {
        "slug": "instruction-stream-import-and-normalization",
        "title": "Binary Lifting to Pseudocode",
        "summary": "Lift native binary functions to annotated C pseudocode across 18 ISA variants: providing full register-tracking state machines for ARM64 and x86-64, and structural pseudocode call/return/branch resolved, arithmetic as comments for all other supported architectures: enabling human-readable function analysis without a decompiler."
      },
      {
        "slug": "instrumentation-noise-removal",
        "title": "Post-Linker Compiler Security Gate",
        "summary": "Run Ablation's vulnerability detector suite on a freshly compiled binary before it ships: catching post-optimization vulnerabilities that sanitizers ASan, UBSan miss because they run before optimization passes complete: documenting each taint finding as a SemanticBlock in the DAG Adapter's producer-consumer model for machine-readable dataflow evidence at build time."
      },
      {
        "slug": "intel-hex",
        "title": "Strict Intel HEX Parser",
        "summary": "IntelHexImage validates Intel HEX records and exposes sparse and dense firmware images. It preserves addresses, gaps, spans, record counts, and optional entry points without third-party dependencies."
      },
      {
        "slug": "internal-network-reconnaissance",
        "title": "Internal Network Reconnaissance",
        "summary": "Parse ARP tables and routing tables, discover adjacent subnets, harvest credentials from the local filesystem, probe cloud metadata services AWS/GCP/Azure/OCI, enumerate SSH keys and known_hosts, and detect API tokens in environment variables and configuration files: providing lateral movement material from a compromised Linux/macOS host: via modules/lateral_movement.py."
      },
      {
        "slug": "interproc-field-writer",
        "title": "InterprocFieldWriter",
        "summary": "Demand-driven inter-procedural field-writer finder for stripped ARM64 binaries. Given a struct field offset, traces all functions that write to that field across call boundaries, used to identify all code paths that can corrupt a security-sensitive struct member."
      },
      {
        "slug": "interprocedural-argument-provenance",
        "title": "Interprocedural Argument Provenance",
        "summary": "Trace argument values forward through function boundaries: annotating every call site in a function with the actual values passed to each argument register, then optionally following call chains N hops deep so that attacker-controlled data entering at a root function can be tracked to a distant sink."
      },
      {
        "slug": "interprocedural-field-writer-discovery",
        "title": "Interprocedural Field Writer Discovery",
        "summary": "N-hop forward symbolic register pass across function call chains: extending RegAnnotator to follow call edges across function boundaries, seeding each callee's entry registers with actual RegVal objects from the caller's state, so argument provenance traces back to the root function's entry arguments through multi-hop call chains."
      },
      {
        "slug": "ioc-candidate-extraction",
        "title": "Perl Shell Injection Detection",
        "summary": "Detect shell injection vulnerabilities in Perl source code: finding qx//, system(), and exec() call sites where variables are interpolated without sanitization, recognizing Perl-specific sanitization idioms: quotemeta(), single-quote wrapping, and s/'/ /g, and resolving cross-file caller chains for function-parameter taint sources: covering the .pm/.pl layers that wrap root-privileged setuid ELFs in RSCT, IBM HMC, and embedded Linux targets."
      },
      {
        "slug": "ioctl-attack-surface",
        "title": "IOCTL Attack Surface",
        "summary": "Maps the complete IOCTL dispatch surface of a Windows kernel driver and flags METHOD_NEITHER codes before manual review begins. An integer-overflow path from a user-supplied length to a kernel allocation is a HIGH finding. Unprobed METHOD_NEITHER dereferences are CRITICAL."
      },
      {
        "slug": "ios-enum",
        "title": "IOS / IOS-XE Enumeration",
        "summary": "Network Appliance IOS and IOS-XE attack surface enumeration: SNMP community string brute-force, IOS HTTP server exposure, console/aux port detection, enable password strength assessment, telnet fallback detection, and Smart Install protocol probing."
      },
      {
        "slug": "ios-ios-xe-appliance-enumeration",
        "title": "Network Appliance Infrastructure Assessment",
        "summary": "Enumerate Network Appliance IOS and IOS-XE appliances via HTTP/RESTCONF API, SNMP CDP neighbor table, running-config OID, Telnet banner, TFTP configuration pull, and Type 7 password decoding: detecting AAA configuration, enabled services, and management interface exposure: via modules/ios_enum.py."
      },
      {
        "slug": "iot-firmware-unpacker",
        "title": "IoTFirmwareUnpacker",
        "summary": "Generic IoT firmware format detector and extraction pipeline: identifies the container format by magic bytes, strips wrapper headers, decompresses, extracts the inner filesystem, and walks the result to build a file inventory."
      },
      {
        "slug": "ipbus-addr-parser",
        "title": "IPBusAddrParser",
        "summary": "IPBus firmware (facility ATLAS GEP, EMP framework, TriDAS FELIX) ships register maps as XML address tables. Without parsing these, register addresses captured from live IPBus TCP traffic are opaque 32-bit word offsets."
      },
      {
        "slug": "ir",
        "title": "IR node hierarchy, IRLifters, PseudoCEmitter",
        "summary": "binary_lifter.py builds strings via NativeVal objects - it cannot be post-processed for type recovery, constant folding, or struct-field annotation because there is no node tree to traverse."
      },
      {
        "slug": "isa-8051",
        "title": "Intel MCS-51 / CC254x Decoding",
        "summary": "modules.isa_8051 is an implemented pure-Python MCS-51 decoder and Intel HEX loader, with CC254x bank-address helpers and AES/bank-switch classification. It supports enhanced 8051 firmware analysis without Capstone. It does not provide pseudo-C decompilation or the previously proposed Mcs51TaintTracker."
      },
      {
        "slug": "isa-models",
        "title": "Architecture & ABI Models",
        "summary": "Normalize x86 instruction listings and provide shared x86/x86-64 register, calling-convention, and Linux syscall models for analysis tools."
      },
      {
        "slug": "java-class-jar-parsing",
        "title": "Java Class / JAR Security Analysis",
        "summary": "Parse JVM .class files and JAR archives to recover class metadata, constants, method references, dependencies, and security-relevant patterns. Despite the legacy filename modules/java_decompiler.py, these modules do not reconstruct Java source or provide a full bytecode-to-source decompiler."
      },
      {
        "slug": "java-decompiler",
        "title": "Java Bytecode Analysis",
        "summary": "Java bytecode analysis for.class and.jar files: decompiles bytecode to readable form, identifies dangerous API calls Runtime.exec, ProcessBuilder, URLClassLoader, and reflection-based deserialization, and maps injection points in servlet and REST endpoint handlers."
      },
      {
        "slug": "java-jar-scanner",
        "title": "JavaJarScanner",
        "summary": "ablation/analyzers/java_jar_scanner.py. BinaryContext silently fails on Java .class files. BinaryContext.load_or_build() returns arch=x86_64 fallback with func_starts=0 for .class inputs. SinkArgClassifier produces 0 results. Java components inside BFF archives or ZIP distributions were treated as analyzed when they were not."
      },
      {
        "slug": "java-re",
        "title": "JavaREAnalyzer",
        "summary": "Java.class/.jar reverse engineering: constant pool analysis, method signature extraction, field access mapping, and cross-reference building. Provides the Java-tier analysis complement to native ARM64/x86 RE for mixed Java+JNI targets."
      },
      {
        "slug": "java-security-pattern-scans",
        "title": "Lua Code Injection Detection",
        "summary": "Detect Python-to-Lua code injection vulnerabilities: finding str.format(), f-string, and %-formatting operations that embed unsanitized user-supplied strings into Lua source code before execution via lupa.LuaRuntime.execute() or subprocess Lua interpreter calls: closing the gap that allowed FAZ-SIEM-001 to go undetected."
      },
      {
        "slug": "jffs2",
        "title": "JFFS2 Filesystem Reader",
        "summary": "Jffs2Image reconstructs paths and file contents from little-endian JFFS2 images. It validates format checksums, applies versioned updates, and returns files in memory without mounting the image, requiring kernel support, or creating device nodes."
      },
      {
        "slug": "jni-bridge-reconstruction",
        "title": "JNI Bridge Reconstruction",
        "summary": "Recover the Java-to-native method mapping in an Android APK by scanning the DEX layer for ACC_NATIVE method declarations, System.loadLibrary call sites, and opaque peer pointer fields: then cross-referencing the ELF .so dynsym tables for JNI_OnLoad and canonical Java_* exports, so every native bridge entry point in the application is classified before any native binary is opened."
      },
      {
        "slug": "json-and-sarif-export",
        "title": "JSON and SARIF Export",
        "summary": "Export Ablation sweep results and confirmed findings to structured JSON or SARIF 2.1.0: enabling consumption by GitHub Code Scanning, VS Code, IDE integrations, and any OASIS-compliant SAST platform: via ablation/export/sarif.py and ablation/export/json_export.py."
      },
      {
        "slug": "junos",
        "title": "Junos firmware workflows",
        "summary": "ablation junos provides safe Junos package extraction, detached-signature verification, filesystem inventories, and cross-version diffs. Targeted workflows compare bounded MIPS functions, validate and serialize VRF gencfg messages, analyze pointer ownership, and map gencfg provenance and authorization."
      },
      {
        "slug": "jvm-spring-exposure-inspection",
        "title": "Tool Protocol Server Security Scanning",
        "summary": "Scan AI/Tool Protocol server source code Python, JavaScript, TypeScript for security vulnerabilities: detecting session token exposure via CLI arguments, prompt injection into LLM trust contexts, tool call input validation gaps, secret leakage through tool output, and SSRF-prone external URL construction: closing the gap that allowed Appliance Fleet Manager v8.0.0 AI stack findings to require manual source review."
      },
      {
        "slug": "jwt-analysis-and-weak-secret-testing",
        "title": "JWT Analysis and Weak Secret Testing",
        "summary": "Decode and verify JSON Web Tokens, detect alg: none acceptance, brute-force weak HS256 secrets against a wordlist, forge replacement tokens, and scan process environments for secrets embedded in JWT payloads or signing keys: via modules/crypto_audit.py CryptoAudit and forge_jwt()."
      },
      {
        "slug": "k8s-enum",
        "title": "Kubernetes Enumeration",
        "summary": "Kubernetes attack surface enumeration: exposed API server endpoints, RBAC misconfigurations, privileged pod detection, hostPath volume mounts, service account token exposure, and kubelet read-only port (10255) checks."
      },
      {
        "slug": "kernel-drivers",
        "title": "Windows Driver Vulnerabilities",
        "summary": "Two cooperating modules for Windows kernel driver RE: KernelDriverAnalyzer for attack surface mapping and ByovdDetector for identifying drivers with exploitable capabilities. Run KernelDriverAnalyzer first. ByovdDetector consumes its output."
      },
      {
        "slug": "kernel-module-subsystem-classifier",
        "title": "KernelModuleSubsystemClassifier",
        "summary": "Every kernel module finding required manual attack surface annotation. When LA64MaxNotMinScanner ran across 1096 .ko files and found 35 modules with findings, the output gave only pattern_va and sink_name. Nothing indicated whether mac80211.ko is PROXIMITY (any nearby WiFi AP) or LOCAL."
      },
      {
        "slug": "kernel-pool-flow-checks",
        "title": "Windows Kernel Pool Overflow Detection",
        "summary": "Detect Windows kernel pool buffer overflow candidates in driver PE binaries: tracing ExAllocatePool* / ExAllocatePoolWithTag* size arguments back to IoStackLocation->Parameters.DeviceIoControl.InputBufferLength or METHOD_NEITHER transfer buffers, identifying cases where user-controlled input reaches the allocation size without bounds checking."
      },
      {
        "slug": "knowledge-graph",
        "title": "AI Knowledge-Graph Analysis",
        "summary": "GraphRAG (Graph Retrieval-Augmented Generation) combines a knowledge graph with a retrieval-augmented generation pipeline. A conventional RAG pipeline stores text chunks as dense vectors and retrieves the chunks most similar to a query by cosine distance."
      },
      {
        "slug": "kubernetes-identity-and-rbac",
        "title": "Kubernetes Identity and RBAC",
        "summary": "Determine whether a process runs inside a Kubernetes pod, extract the service account JWT and cluster CA certificate from the default mount, enumerate RBAC cluster-admin bindings, identify privileged pods and host-escape primitives, and detect secret and ConfigMap credential exposure: all via direct Kubernetes API calls using the pod's own service account token, with no kubectl dependency."
      },
      {
        "slug": "kubernetes-inventory",
        "title": "Kubernetes Inventory",
        "summary": "Enumerate Kubernetes pods, services, secrets, RBAC bindings, service accounts, and ConfigMap credential candidates: using the in-cluster service account token directly (no kubectl dependency): via modules/k8s_enum.py."
      },
      {
        "slug": "kubernetes-policy-posture",
        "title": "Kubernetes Policy Posture",
        "summary": "Enumerate Kubernetes RBAC wildcard bindings, cluster-admin grants, privileged pod specifications, missing network policies, Pod Security Admission configuration gaps, admission webhook bypass conditions, and etcd encryption status: via modules/k8s_enum.py K8sEnumerator.check_rbac() and related policy checks."
      },
      {
        "slug": "lateral-movement",
        "title": "Lateral Movement",
        "summary": "Post-exploitation lateral movement: TCP connect scan, SSH credential spray, SMB/RDP pivot, credential harvesting from /proc/pid/environ and cmdline, and parallel host coverage. Synthesized from Violent Python, Black Hat Python 2e, and Penetration Testing (Weidman)."
      },
      {
        "slug": "latex-re-extractor",
        "title": "LatexReExtractor",
        "summary": "ATLAS ITk TDR documents are LaTeX. The Strip Detector Technical Design Report is distributed as .tar.gz archives containing .tex source. Architecture parameters - link speeds, buffer depths, ASIC counts - are embedded in prose paragraphs, not in a register table or header file. grep finds them, but without context or structure."
      },
      {
        "slug": "legacy-voice-protocols",
        "title": "Legacy Voice Protocols",
        "summary": "Probe H.323 Q.931/RAS, SCCP/Skinny, and MGCP telephony infrastructure for unauthenticated call-signaling response, gatekeeper registration without authentication, phone registration without CAPF, and unauthenticated call creation or endpoint audit on media gateways: via modules/sip_enum.py."
      },
      {
        "slug": "length-underflow",
        "title": "Parser Length & Bounds Checks",
        "summary": "Protocol parsers compute the payload length by subtracting a fixed header size from a total length field received from the network: payload_len = total_len - sizeof(header). When total_len is user-controlled and smaller than sizeof(header), the subtraction produces a large positive number after unsigned integer truncation."
      },
      {
        "slug": "lethal-trifecta-scanner",
        "title": "LethalTrifectaScanner",
        "summary": "Flag binaries that combine the three conditions required for data exfiltration: access to sensitive data, untrusted input ingestion, and outbound communications. Individual signals are common and not findings on their own. It is the combination that matters."
      },
      {
        "slug": "libfunc-db",
        "title": "LibFuncDB: PLT Slot Classifier",
        "summary": "Classifies PLT slots in stripped ARM64 binaries without symbol names. Profiles each PLT stub via ABI-visible call-site behavior argument kinds, return usage and scores against a LibFuncSummary database to identify common libc/libstdc++ functions."
      },
      {
        "slug": "lightweight-arm32-symbolic-execution",
        "title": "ARM32 Sink Argument Classification",
        "summary": "Classify exec-class sink argument provenance in ARM32 ELF binaries: producing the four-verdict model RODATA_CONST, SNPRINTF_RODATA, ARG_PROPAGATED, UNKNOWN for r0-r3 AAPCS argument registers: filling the gap left by SinkArgClassifier which hardcodes x86-64 registers."
      },
      {
        "slug": "linux-privilege-escalation-triage",
        "title": "Linux Privilege Escalation Triage",
        "summary": "Enumerate SUID/SGID binaries, sudo rules, Linux capabilities cap_net_raw, cap_setuid, world-writable cron jobs, Docker/LXD group membership, accessible Docker sockets, kernel module exposure, and namespace escape surfaces: providing a ranked set of privilege escalation candidates from a low-privilege shell: via modules/privesc_enum.py PrivescEnumerator."
      },
      {
        "slug": "live-virtual-dispatch-slots",
        "title": "Android Binder IPC Attack Surface Scanning",
        "summary": "Enumerate exported Binder service interfaces from Android APK DEX class definitions and the Android manifest: identifying Service/IntentService subclasses that export a Binder interface, resolving their AIDL transaction codes, and mapping the full IPC attack surface for privilege escalation and authentication bypass analysis."
      },
      {
        "slug": "llm",
        "title": "LLM Analyst",
        "summary": "Integrates a provider-agnostic model runtime as a first-class RE participant in a ReAct tool-calling loop behind ZoeSafetyNet fencing (optional ablation[llm] extras)."
      },
      {
        "slug": "llm-analyst",
        "title": "LLM Analyst llm_analyst",
        "summary": "ReAct agent loop for LLM-assisted binary analysis. Seven modules under ablation/analyzers/llm_analyst/: agent_loop.py, context_builder.py, rag_retriever.py, tool_registry.py, and three task modules in tasks/: vuln_hypothesis.py, function_namer.py, struct_reconstructor.py."
      },
      {
        "slug": "llm-analyst-loop",
        "title": "AI-Guided Analysis",
        "summary": "Use an LLM to propose a function name and role, reconstruct behavior, or compare two function versions from pre-fetched binary evidence and relevant prior results."
      },
      {
        "slug": "llm-behavior-security-probes",
        "title": "LLMBehaviorSecurityProbes",
        "summary": "Agent deployments with stated Human-in-the-Loop policies needed a systematic test suite to verify the policy is enforced at the tool-call level, not just claimed in documentation."
      },
      {
        "slug": "llm-enum",
        "title": "LLM Enumeration",
        "summary": "Probe exposed inference endpoints (loopback model servers, local runtime daemons, and REST /v1/chat/completions APIs) for unauthenticated model enumeration, unauthenticated inference access, system prompt disclosure, and agentic surface exposure OWASP LLM01-LLM10, without authentication: via modules/llm_enum.py LLMEnumerator."
      },
      {
        "slug": "local-network-inventory",
        "title": "Network & Industrial Protocols",
        "summary": "Enumerate network interfaces, active connections, listening ports, firewall rules, routing tables, and ARP observations on a compromised host: providing the complete local network topology needed to plan lateral movement: via modules/network_analyze.py NetworkAnalyzer."
      },
      {
        "slug": "loongarch",
        "title": "LoongArch64 Decompilation & Taint Analysis",
        "summary": "Decode LoongArch64 instructions, lift functions to structural pseudo-C, and trace taint with the LP64 ABI. Additional support covers Linux syscall labels, DWARF unwind metadata, and KASAN/KCOV instrumentation filtering."
      },
      {
        "slug": "loongarch-syscall-labeling",
        "title": "LoongArch64 Syscall Labeling",
        "summary": "Map LoongArch64 Linux syscall numbers to names and argument signatures using the asm-generic/unistd.h table. Labels syscall instructions in disassembly with the system call name, argument registers ($a0-$a5), and expected return in $a0, for security analysis of LoongArch64 firmware and kernel modules."
      },
      {
        "slug": "loongarch64",
        "title": "LoongArch64TaintTracker",
        "summary": "Pure-Python LoongArch64 (LA64) decoder, CFG builder, and interprocedural taint tracker. Capstone 5.x has no LoongArch support, so the entire decode path is Python. Instruction table source: binutils 2.41 opcodes/loongarch-opc.c."
      },
      {
        "slug": "loongarch64-2",
        "title": "LoongArch & nanoMIPS Analysis",
        "summary": "Decode LoongArch64 and variable-width nanoMIPS instructions, then classify dangerous-call arguments with LoongArch64-specific calling conventions."
      },
      {
        "slug": "loongarch64-v2",
        "title": "LoongArch64 KASAN/KCOV Filtering",
        "summary": "LoongArchDecoderV2 extends the native LoongArch decoder with instrumentation tagging for KASAN- and KCOV-instrumented kernels. It identifies known sanitizer calls and recognized KASAN shadow-check preambles, then can yield a cleaned instruction stream for downstream analysis."
      },
      {
        "slug": "lpgbt-decoder",
        "title": "LpgbtDecoder",
        "summary": "Three distinct serial encodings run on ATLAS ITk lpGBT e-links. The lpGBT chip (Low Power Gigabit Transceiver) is the hub for all front-end communication in the ITk Strip detector. Each lpGBT sits at the End-of-Stave (EoS) and aggregates up to 14 HCC ASIC uplinks and one downlink broadcast."
      },
      {
        "slug": "lsb-stego-extractor",
        "title": "BMP LSB Key Extractor",
        "summary": "Recovers cryptographic key material hidden in BMP pixel LSBs using a Shamir-style Lagrange polynomial secret-sharing scheme. Firmware and APK packages that conceal keys in image assets are handled without prior knowledge of the encoding."
      },
      {
        "slug": "lua-injection-analyzer",
        "title": "LuaInjectionAnalyzer",
        "summary": "Detecting Python→Lua injection, before this module, no scanner could find unsanitized format() calls feeding into LuaRuntime.execute(). FAZ-SIEM-001 CRITICAL RCE required full manual reading of compiler.py and rule.py to trace the path."
      },
      {
        "slug": "m68k-cpu32-decoding",
        "title": "EcuM68kDecoder",
        "summary": "Decode Motorola M68K/CPU32 ECU firmware via Capstone with GM P-series PCM P01, P04, P05, P08, P10, P11, P59 function boundary recovery: using LINK.W A6, #-N and MOVEM.L regs, -(SP) prologue patterns to identify function starts in flat ROM images with no symbols."
      },
      {
        "slug": "m88k-decoder",
        "title": "Motorola MC88100 COFF and ELF Analysis",
        "summary": "ablation.m88k parses Motorola 88000 BCS COFF and big-endian DG/UX ELF executables and decodes MC88100 instructions using only the Python standard library. The implementation uses ordered opcode masks and typed operand fields rather than filename patterns or partial mnemonic guesses."
      },
      {
        "slug": "mach-o-internals",
        "title": "Mach-O Internals",
        "summary": "Parse Apple Mach-O binaries: including universal fat binaries, dylibs, and macOS/iOS executables: extracting architecture metadata, bitness, endianness, and entry point from the Mach-O header and LC_MAIN load command."
      },
      {
        "slug": "macho-analyzer",
        "title": "MachoAnalyzer",
        "summary": "Deep static analysis of macOS Mach-O binaries: load commands, segments, dynamic libraries, code signing, and malware indicators."
      },
      {
        "slug": "malware-behavior-indicators",
        "title": "Opcode Category Sequence Encoding",
        "summary": "Convert a function's disassembly to a sequence of opcode category integers: mapping each instruction to one of 12 BinFuse categories ARITHMETIC_OP, DATA_TRANSFER_OP, COMPARISON_OP, etc.: producing the normalized time-series representation consumed by MatrixProfileDiff, DTWMatcher, SAXIndex, and SubsequenceSearcher for structural function similarity analysis."
      },
      {
        "slug": "markdown-research-reports",
        "title": "Markdown Research Reports",
        "summary": "Render sweep results as a structured markdown research report: ranked candidates per vulnerability class, prior-finding registry correlations similar confirmed findings from earlier engagements, and a manual verification checklist: via sweeps/report_generator.py."
      },
      {
        "slug": "matrix-profile-patch-diff",
        "title": "Matrix Profile Patch Diff",
        "summary": "Localize instruction-level changes between two versions of the same function using Matrix Profile AB-join distance: encoding both versions as opcode category sequences and identifying the subsequences where the distance is highest (changed) versus lowest unchanged."
      },
      {
        "slug": "media-and-signaling-posture",
        "title": "Media and Signaling Posture",
        "summary": "Enumerate SIP server exposure across five attack surfaces: version fingerprint via OPTIONS, extension existence via REGISTER differential, unauthenticated registration bypass, Asterisk AMI default credential access, and RTP/SRTP encryption posture via INVITE: plus H.323 gatekeeper and SCCP/Skinny exposure probes for unified communications targets."
      },
      {
        "slug": "messaging-streaming-enumeration",
        "title": "Messaging/Streaming Enumeration",
        "summary": "Enumerate Kafka topics and consumer groups without credentials, probe Flink REST API for job topology and JAR submission endpoints, enumerate NiFi processor configurations, probe RabbitMQ management API for vhosts and queues, test NATS server for unauthenticated connection, and enumerate Confluent Schema Registry subjects: providing the complete messaging and streaming infrastructure attack surface: via modules/streaming_enum.py."
      },
      {
        "slug": "metachar-filter-bypass-scanner",
        "title": "MetacharFilterBypassScanner",
        "summary": "Detect input sanitizers that check metacharacter bytes individually without validating multi-byte encoding sequences. A sanitizer that checks for the literal byte 0x2F rejects a plain / but misses 0xE0 0x80 0xAF, which is an overlong UTF-8 sequence that many parsers decode as /."
      },
      {
        "slug": "metakit-parser",
        "title": "MetaKitParser",
        "summary": "MK4-GAP-001 - TclKit binary locator missing. Ablation had no way to find MetaKit VFS databases appended to TclKit installer binaries. BitRock InstallBuilder (Network Appliance, Juniper, enterprise appliance vendors) embed all installer Tcl scripts and runtime libraries in a MetaKit VFS appended directly to the ELF/PE stub."
      },
      {
        "slug": "metrix-support",
        "title": "METRIX Support",
        "summary": "METRIX is the inventory and navigation support package bundled with GEM. It helps turn a material directory into searchable artifact records and corpus summaries. It is not identical to the GEM investigation workbench: GEM adds the agent-driven Lab, project memory, visual investigation tree, and embedded real CLI."
      },
      {
        "slug": "microblaze-decoder",
        "title": "MicroBlaze Decoder, CFG Recovery & Structural Lifter",
        "summary": "Capstone does not support Xilinx MicroBlaze. Versal PLM firmware recovered from CDO DmaWrite commands cannot be decoded by Ablation's normal Capstone path. MicroBlazeDecoder provides a dependency-free instruction decoder for these raw load segments."
      },
      {
        "slug": "micropython",
        "title": "MicroPython .mpy v6 Lifting",
        "summary": "MpyLifter parses MicroPython .mpy version 6 files, lifts bytecode code objects to pseudo-Python, extracts imports, and flags security-relevant names and attributes. It runs without a MicroPython runtime and does not execute the module."
      },
      {
        "slug": "micropython-mpy-lifter",
        "title": "MicroPython .mpy Lifter",
        "summary": "Parse MicroPython .mpy v6 compiled modules: decoding the global qstr table, constant object table, and recursive code-object tree, and lift bytecode to pseudo-Python source while flagging dangerous imports os, machine, uctypes, dangerous calls exec, eval, compile, and direct hardware memory access machine.mem32, machine.mem16, machine.mem8."
      },
      {
        "slug": "mips",
        "title": "MIPS Decompilation & Taint Analysis",
        "summary": "Lift MIPS32 and MIPS64 functions to structural pseudo-C with BinaryLifter, or trace network- and file-derived values to dangerous calls with the architecture-specific taint trackers. Big- and little-endian ELF inputs are supported by separate arch= tokens and tracker options."
      },
      {
        "slug": "mips-analyzer",
        "title": "MIPS Analyzer",
        "summary": "MIPS32/MIPS64 binary analysis: function boundary detection using MIPS prologue patterns addiu sp/sw ra, delay slot handling, GP-relative addressing $gp + offset, and MIPS calling convention a0-a3 argument registers. Used for embedded firmware targets that are MIPS-based routers, cable modems, DSL equipment."
      },
      {
        "slug": "mixed-hdl-vpi-bridge",
        "title": "Mixed VHDL/SystemVerilog VPI Bridge",
        "summary": "analysis/mixed-hdl/ contains a real two-way VHDL/SystemVerilog co-simulation bridge, a local GHDL/Icarus toolchain, and a reproducible integration runner. It exchanges scalar signals between independent simulator processes through the Verilog Procedural Interface (VPI)."
      },
      {
        "slug": "model-data-pipeline-exposure",
        "title": "Model Data Pipeline Exposure",
        "summary": "Enumerate unauthenticated attack surfaces across the full AI data pipeline: covering model inversion and membership inference embedding endpoints, logprobs, fine-tune listing, supply chain artifact exposure including config.json, tokenizer_config.json, LoRA adapter_config.json, and suspicious model names; training data poisoning fine-tune submission."
      },
      {
        "slug": "motorola-88000-bcs-coff",
        "title": "Legacy Binary Formats",
        "summary": "This page joins two unrelated legacy ingestion paths: Motorola MC88100 BCS COFF executables and Tandem Guardian PAK archives. They serve different platforms and should not be treated as one file format or one analysis pipeline."
      },
      {
        "slug": "mpy-lifter",
        "title": "MicroPython.mpy Bytecode Lifter",
        "summary": "Zero-dependency lifter for compiled MicroPython .mpy v6 files. Decodes bytecode to readable pseudo-Python and scans for dangerous call patterns. Supports MicroPython 1.19-1.23+ and CircuitPython both use the same v6 format."
      },
      {
        "slug": "ms-dos-mz",
        "title": "x86-32 Sink Argument Classification",
        "summary": "Classify exec-class sink argument provenance in x86-32 ELF and PE binaries: producing the four-verdict model RODATA_CONST, SNPRINTF_RODATA, ARG_PROPAGATED, UNKNOWN for x86-32 cdecl stack arguments: filling the gap documented as RMC-GAP-002 / COMMSVR-GAP-004 / HACMP-GAP-001."
      },
      {
        "slug": "multi-phase-vulnerability-sweeps",
        "title": "Automated Vulnerability Sweeps",
        "summary": "Run all registered vulnerability profiles across a binary or directory using a four-phase pipeline that combines pre-filtering, semantic search, multi-architecture taint analysis, and sink argument classification. The Network Appliance-specific driver (appliance_sweep.py) covers eight vulnerability profiles across x86-64, ARM32, ARM64, PPC, and MIPS targets."
      },
      {
        "slug": "named-taint-sources-and-bounds",
        "title": "Named Taint Sources and Bounds",
        "summary": "Forward labeled-taint tracking for x86/x86-64 instruction streams with full sub-register aliasing, symbolic frame slots, attacker-controllable byte-range tracking, and bound propagation: the richer taint model used when provenance labels and size bounds are needed alongside reachability."
      },
      {
        "slug": "nanomips",
        "title": "nanoMIPS Decoding & Taint Analysis",
        "summary": "Decode variable-width nanoMIPS instructions, lift functions to structural pseudo-C, and trace source-to-sink data flows. NanoMIPSTaintTracker uses Capstone's nanoMIPS mode when available and otherwise falls back to Ablation's pure-Python frame decoder with more conservative analysis."
      },
      {
        "slug": "native-library-inventory",
        "title": "Native Library Inventory",
        "summary": "Batch-triage all native ELF shared libraries in a directory: producing a per-library summary table of size, architecture, export count, JNI interface count, and security score: replacing the repeated per-engagement ad-hoc enumeration of native .so files in Android IoT targets that ship 20-80 native libraries per APK."
      },
      {
        "slug": "ne-format-parser",
        "title": "NEFormatParser",
        "summary": "Parse NE/LE/LX New Executable format OS/2 and Windows 3.x binaries and check for exec-class API imports. Gap IBM-OS2-001: IBM-RE contains OS/2-era software CM2, NFS-OS2, NOV, IBM4690, OS2-CM2, and ImagePlus whose NE/LX format binaries were classified \"no Linux ELFs\" without exec-class verification."
      },
      {
        "slug": "nested-archive-scanner",
        "title": "NestedArchiveScanner: recursive archive extraction for ELF analysis",
        "summary": "IBM product analysis hit multi-level archive chains three separate times in session 9. HACMP packages contain RPMs inside tar.gz. Tau contains a tgz nested inside a plain tar. DOORS contains a tar nested inside a zip. Each time, the session wrote its own ad-hoc subprocess script to extract ELFs. This module replaces all three."
      },
      {
        "slug": "net-sniffer",
        "title": "NetSniffer",
        "summary": "Raw network capture and credential extraction for post-compromise enumeration. Captures clear-text credentials from HTTP Basic, FTP, SMTP AUTH, MQTT CONNECT, and SIP REGISTER frames in a promiscuous-mode socket capture session."
      },
      {
        "slug": "network-analyze",
        "title": "Network Analysis",
        "summary": "Network traffic analysis and active enumeration: PCAP parsing for credential extraction and protocol identification, TCP/UDP port scanning with service fingerprinting, ICMP host discovery, and HTTP directory brute-force: via modules/network_analyze.py."
      },
      {
        "slug": "network-sink-finder",
        "title": "Network Attack-Surface Detection",
        "summary": "Finds every network-reachable dangerous exec sink in a binary by cross-referencing BFS callgraph reachability with SinkArgClassifier results."
      },
      {
        "slug": "nexus-dashboard",
        "title": "Nexus Dashboard Enumeration",
        "summary": "Enumerate Network Appliance Nexus Dashboard (ND), NDI Network Data & Infrastructure, NDFC Nexus Dashboard Fabric Controller, and NDO Nexus Dashboard Orchestrator management surfaces: including unauthenticated telemetry export, Kafka anomaly streaming, guestshell access, and POAP Power-On Auto Provisioning: via modules/nexus_dashboard_enum.py."
      },
      {
        "slug": "nexus-dashboard-enum",
        "title": "Nexus Dashboard Enumeration",
        "summary": "Network Appliance Nexus Dashboard, NDI, NDFC, NDO, and Data Broker enumeration. Single-SSO architecture means one credential set reaches APIC + NDFC + NDO + Data Broker. Kafka anomaly export is unauthenticated by default, this module checks for that exposure."
      },
      {
        "slug": "nginx-configuration-probes",
        "title": "Nginx Configuration Probes",
        "summary": "Probe nginx and co-hosted web server configuration for security misconfigurations: covering security response headers HSTS, CSP, X-Frame-Options, TLS posture self-signed certificates, OCSP stapling, SNI enforcement, session ticket reuse, local file inclusion and path traversal, CGI/diagnostic endpoint exposure, Kubernetes ingress controller attack surface."
      },
      {
        "slug": "nginx-enum",
        "title": "Nginx Enumeration",
        "summary": "Probe Nginx web server instances for version disclosure, CVE-exploitable configurations CVE-2017-7529, CVE-2021-23017, alias traversal misconfigurations, stub_status exposure, TLS weaknesses, LFI/SSRF surfaces, ingress-nginx controller exposure, and rate-limit bypass vectors: via modules/nginx_enum.py NginxEnumerator."
      },
      {
        "slug": "nginx-fingerprinting-and-exposure",
        "title": "Nginx Security Testing",
        "summary": "Fingerprint nginx version from the Server response header and error-page body; probe all six stub_status paths for unprotected metrics; assess CVEs for the detected version CVE-2013-4547, CVE-2014-0133, CVE-2014-3556, CVE-2019-20372, CVE-2021-23017; and enumerate Network Appliance NX-API endpoints, alias path traversal, SSRF via proxy_pass, Host header virtual host confusion, TE.CL HTTP request smuggling, and autoindex-enabled directory listing."
      },
      {
        "slug": "non-constant-time-comparator-scanner",
        "title": "NonConstantTimeComparatorScanner",
        "summary": "Detect timing-unsafe comparisons in security-critical contexts. strcmp() and memcmp() return on the first differing byte. Against a timing oracle, this lets an attacker recover a secret one byte at a time. No prior Ablation module checked whether comparison functions near security-sensitive rodata strings or in security-named functions are timing-safe."
      },
      {
        "slug": "nx-os-aci-apic-fabric-enumeration",
        "title": "NX-OS/ACI/APIC Fabric Enumeration",
        "summary": "Enumerate Network Appliance ACI fabric via the APIC REST API: extracting tenants, contracts, L3Out networks, VMM domains, fabric nodes, service graphs, and the full audit log, and probing NX-OS NX-API CLI, with credential brute-force on the default APIC admin account, via modules/nxos_enum.py."
      },
      {
        "slug": "nxos-enum",
        "title": "NX-OS / ACI / VXLAN Enumeration",
        "summary": "Network Appliance NX-OS, ACI/APIC, DCNM, and VXLAN enumeration. Covers: TLS cert OU discriminator dcnxos vs dcapic, APIC unauthenticated domain listing, APIC REST credential spray, full APIC MIT enumeration tenants, EPGs, contracts, L3Out networks, VMM domains, audit log, firmware versions, endpoint tracker, out-of-band management, NX-API port 443/8080, DCNM REST probing, NX-OS SSH banner grab and CLI command execution, VXLAN VTEP discovery, and Cobra SDK package disclosure."
      },
      {
        "slug": "obfuscated-string-decoder",
        "title": "ObfuscatedStringDecoder",
        "summary": "Firmware droppers commonly use multi-layer encoding chains such as Base64 to deflate to XOR. The existing IOC extractor handled single-layer cases but not chained decoding."
      },
      {
        "slug": "observability-exposure",
        "title": "Observability Exposure",
        "summary": "Probe OpenTelemetry Collector gRPC/HTTP endpoints for unauthenticated metric and trace ingestion, enumerate Vector aggregator HTTP API pipeline configuration, and detect Redis exposure often deployed as a Prometheus/Grafana data source backend without credentials: providing the observability infrastructure attack surface: via modules/network_analyze.py."
      },
      {
        "slug": "office-pdf-triage",
        "title": "Office/PDF Triage",
        "summary": "Detect VBA macro indicators auto-execution entry points, Shell/WScript invocations, obfuscated string concatenation, PDF exploit patterns: JavaScript eval(), embedded EXE launch, and heap spray byte sequences, and PE resource section anomalies: providing a rapid first-pass triage verdict for Office and PDF document samples: via modules/forensics_enum.py."
      },
      {
        "slug": "on-demand-analysis",
        "title": "Analysis Context & Caching",
        "summary": "BinaryContext is Ablation's session cache and binary index. It parses a binary once, builds a function-start list, call graph, import table, and string cross-reference index, then serializes the result keyed on the binary's SHA-256 hash. Every subsequent session deserializes that index in about 130 milliseconds rather than repeating the full parse."
      },
      {
        "slug": "one-hot-fsm-extractor",
        "title": "OneHotFSMExtractor",
        "summary": "Extract state transition tables from Verilog one-hot FSMs encoded as combinational assign statements. VerilogSemantic.state_encodings() finds state names but not transitions. It matches ALL-CAPS parameter declarations (e.g. parameter ST_IDLE = 11'b00000000001) to identify one-hot state names."
      },
      {
        "slug": "optional-angr-backed-analysis",
        "title": "Dynamic Sandbox Unicorn-Backed Probing",
        "summary": "Execute leaf functions with controlled register inputs using Unicorn: capturing output register state as behavioral evidence for hypothesis validation, with safety constraints preventing access to external calls, PLT stubs, and system calls."
      },
      {
        "slug": "orchestration-management-exposure",
        "title": "Orchestration/Management Exposure",
        "summary": "Probe vCenter/vSphere management APIs, Rancher cluster management, Kong Gateway admin port, Traefik dashboard, Linkerd control plane, Consul service mesh, and CNI network configuration endpoints: detecting unauthenticated management access in orchestration infrastructure: via modules/network_analyze.py."
      },
      {
        "slug": "packing-and-anti-analysis-indicators",
        "title": "Packing and Anti-Analysis Indicators",
        "summary": "Detect packed section entropy, PEB/debugger detection patterns, opaque predicate and junk-code insertion, anti-disassembly overlapping instructions, data-in-code, sandbox environment fingerprinting, and binary obfuscation patterns: providing rapid classification of whether a binary requires unpacking before analysis: via modules/forensics_enum.py."
      },
      {
        "slug": "partition-table-extraction",
        "title": "Partition-Table Extraction",
        "summary": "Parse a fixed-record firmware container image: reading the 84-byte header, walking the 296-byte-per-entry partition table, identifying partition payload types from magic bytes, and extracting individual or all partitions to disk for downstream analysis."
      },
      {
        "slug": "path-solver",
        "title": "PathSolver",
        "summary": "Bounded symbolic execution with Z3 path constraint solving for x86-64. Pipeline position: cfg_builder → taint_tracker finds sink VA → path_solver finds input."
      },
      {
        "slug": "path-solver-additions",
        "title": "PathSolver: chain_depth_weight",
        "summary": "Finding lists returned by a sweep produced a flat severity ordering. Two co-located MEDIUM findings on the same function were not distinguished from two MEDIUM findings in unrelated functions, even though the co-located case is a stronger exploitation signal."
      },
      {
        "slug": "pattern-library",
        "title": "Pattern Library",
        "summary": "Accumulate and replay semantic search queries that have produced confirmed RE findings, so each successful query string runs automatically on every new binary, turning past confirmed findings into permanent detection coverage."
      },
      {
        "slug": "pattern-library-additions",
        "title": "PatternLibrary: fuzzy_similarity",
        "summary": "PatternLibrary.sweep() uses semantic embedding similarity, which requires a built corpus. When comparing two function byte sequences directly without a corpus, no similarity method existed."
      },
      {
        "slug": "payload-formatting",
        "title": "Payload Formatting",
        "summary": "Detect bad bytes in shellcode, apply XOR rolling or ADD byte encoding to produce null-free and metacharacter-free payloads, generate architecture-appropriate NOP sleds, and assemble complete exploit buffers padding + NOP sled + shellcode + return address: the toolchain for producing a deliverable payload from verified shellcode: via ablation/core/shellcode_utils.py."
      },
      {
        "slug": "pcap-inspection",
        "title": "PCAP Inspection",
        "summary": "Extract DNS queries with NXDOMAIN/domain-flux detection, cleartext credentials FTP USER/PASS, Telnet login prompts, HTTP Basic Auth, and HTTP request lines from PCAP files: without Scapy, dpkt, or libpcap: using a pure-Python libpcap global header parser that handles Ethernet/IP/TCP/UDP frame reassembly, via modules/network_analyze.py PCAPAnalyzer."
      },
      {
        "slug": "pdb-integration",
        "title": "PDB Symbol Integration",
        "summary": "Parse Windows PDB Program Database symbol files and integrate function names, type information, and source line data into BinaryContext via NameRegistry: enabling symbol-aware analysis of MSVC-compiled PE binaries without requiring Microsoft's dbghelp.dll or a Windows analysis environment."
      },
      {
        "slug": "pdb-symbol-integrator",
        "title": "PDBSymbolIntegrator",
        "summary": "No PDB fetch or parse path. Windows system binaries ntdll, kernel32, lsass components ship with matching PDB files on Microsoft's public symbol server. The GUID identifying the correct PDB is embedded in the PE's CodeView debug directory (RSDS record)."
      },
      {
        "slug": "pe-internals-and-indicators",
        "title": "PE Internals and Indicators",
        "summary": "Parse Windows Portable Executable binaries: including .exe, .dll, .sys, and driver files: extracting the COFF header, optional header, import/export tables, sections, resources, and embedded strings, while flagging security-relevant patterns including anti-debug tricks, IOC candidates, and compiler hardening state."
      },
      {
        "slug": "pe-parser",
        "title": "PEParser (core)",
        "summary": "Low-level Windows PE file parser in ablation/core/pe_parser.py. Foundation layer consumed by pe_analyzer.py and kernel_driver_analyzer.py. Takes data: bytes directly: callers load the file."
      },
      {
        "slug": "pe-sink-classifier",
        "title": "pe-sink-classifier",
        "summary": "ablation/analyzers/pe_sink_classifier.py scans Windows PE binaries for exec-class IAT imports. It fills the gap where SinkArgClassifier crashes on PE binaries because it looks up an ELF-only attribute on a PE object."
      },
      {
        "slug": "pe-sweep",
        "title": "PE Sweep",
        "summary": "Semantic vulnerability sweep for Windows PE i386 and AMD64 binaries. Adapted from appliance_sweep.py for targets where the binary format is PE rather than ELF. Covers .exe, .dll, .ocx, and .ax files compiled for x86-32 or x86-64."
      },
      {
        "slug": "pef-abi-clobber-scanner",
        "title": "PEF ABI Clobber Scanner",
        "summary": "Detects ABI register clobber violations in PPC32 PEF code sections: call sites where an argument register is clobbered by an intermediate bl instruction between the last write and the sink call."
      },
      {
        "slug": "pef-binary-analyzer",
        "title": "pef-binary-analyzer",
        "summary": "PPC32TaintTracker cannot load PEF files. It requires ELF. All PEF CFM PPC32 Mac Classic binaries PGPuam, PGPuam Server, Tool_Chest networking utilities required manual analysis because there was no PEF-aware loader in ablation."
      },
      {
        "slug": "perl-shell-injection-scanning",
        "title": "Perl Shell-Injection Scanning",
        "summary": "Statically trace user-controlled input from Perl CLI argument sources @ARGV, Getopt, STDIN through all interpolated shell sink patterns backtick, qx//, system, open PIPE: classifying each finding by its taint source, sanitization status, and cross-file caller resolution depth."
      },
      {
        "slug": "perl-taint-scanner",
        "title": "PerlTaintScanner",
        "summary": "Taint tracing Perl script layers that sit above setuid ELFs, every prior engagement analysis ended at the ELF boundary. RSCT IBM HMC V11, Appliance OS diagnostic scripts, and dozens of embedded Linux targets ship thick Perl layers that call privileged binaries. TaintTracker and SinkArgClassifier are ELF-only; they never see .pm/.pl."
      },
      {
        "slug": "persistent-analysis-context",
        "title": "Persistent Analysis Context",
        "summary": "Pre-computed, serialized binary context cache that captures ELF parsing results once and reloads in under 100ms on subsequent sessions: storing PLT stub mappings, export symbols, .rodata strings, function start VAs, and the flat call graph in ~/.ablation/cache/, eliminating the 2-5 second per-session ELF parsing overhead."
      },
      {
        "slug": "physmem-elf-vfs",
        "title": "PhysmemElfVfs: Physical Memory ELF Extractor",
        "summary": "Reconstructs ELF binaries from physical memory dumps QEMU ELF core format without page table walking. Scans the dump for ELF64 x86_64 EXEC/DYN headers, builds a VFS index by content proximity, and extracts each binary by checking PT_LOAD window coverage. Also provides VM RE helpers for /proc/maps parsing and call-argument analysis."
      },
      {
        "slug": "policy-engine-absence-detector",
        "title": "PolicyEngineAbsenceDetector",
        "summary": "Detect AI/LLM API calls without policy enforcement in firmware. Traditional Ablation modules track system() without auth checks or strcpy() without bounds checks."
      },
      {
        "slug": "powerpc-pef-cfm",
        "title": "PowerPC PEF/CFM Binary Analysis",
        "summary": "Parse PowerPC PEF Preferred Executable Format binaries used by Mac Classic CFM Code Fragment Manager: resolving CFM import stubs, mapping symbol names to code VAs, and providing a BinaryContext-compatible surface for taint analysis against PGPuam, PGPuam Server, and Mac Classic networking utilities."
      },
      {
        "slug": "powerpc-vle-decoding",
        "title": "PowerPC VLE Decoding",
        "summary": "Decode PowerPC VLE Variable Length Encoding firmware for NXP e200z4/z6/z7 ECU cores: distinguishing 16-bit SE Short Encoding and 32-bit instructions by first-byte analysis, providing function_starts() for seeding taint-tracking pipelines against flat ROM images without ELF headers or VLE section flags."
      },
      {
        "slug": "ppc32-func-discovery",
        "title": "PPC32 Function Discovery",
        "summary": "Discovers function entry points in stripped PowerPC 32-bit ELF binaries: ELF entry point, direct branch targets (bl/bla), and standard PPC32 prologue patterns mflr r0; stw r0; stwu r1. Used before ppc32-got2-resolver and ppc32-taint-tracker to build the function map."
      },
      {
        "slug": "ppc32-got2-resolver",
        "title": "PowerPC Call Recovery",
        "summary": "Resolve PowerPC indirect calls and PLT references, and identify vector-heavy functions through AltiVec/VMX instruction density."
      },
      {
        "slug": "ppc32-heap-slot-overflow",
        "title": "PEF ABI Clobber Detection",
        "summary": "Detect argument register clobber in PPC32 PEF/CFM binaries: finding call sites where an argument register (r3-r10) is written for an outer call but then overwritten by an intermediate bl instruction before the outer call reads it, producing a silent argument corruption that is structurally invisible to naive call-site inspection."
      },
      {
        "slug": "ppc32-heap-slot-scanner",
        "title": "PPC32HeapSlotScanner",
        "summary": "Detect the heap slot overflow class systematically on PPC32 XCOFF binaries. The VIOS ioscli IZ22147 analysis VIOS-VTD-001 found a heap overflow in getBackingDevices() where mulli r3,r3,0x44 computes a 68-byte slot size, then bl.strcpy copies a 2048-byte fgets buffer into each slot with no bounds check."
      },
      {
        "slug": "ppc32-plt-tracer",
        "title": "PPC32PLTTracer",
        "summary": "Verified import caller finder for PPC32 BE position-independent .so files. Finds every BL instruction in a binary that definitively calls a named imported symbol such as system, popen, and execl and eliminates the false-positive class caused by multiple compilation units sharing a thunk VA."
      },
      {
        "slug": "ppc32-ppc476-dedicated-lifting",
        "title": "PPC32/PPC476 Dedicated Lifting",
        "summary": "Python-native PPC32 BE function pseudo-code lifter (Ppc32Lifter) and IBM PPC476 C-like decompiler (Ppc476Decompiler): filling the gap left by BinaryLifter's structural-only PPC32 backend, with named stack locals, typed load widths, condition expression decoding, and PLT call resolution."
      },
      {
        "slug": "ppc32-taint-tracker",
        "title": "PowerPC Decompilation & Taint Analysis",
        "summary": "Analyze 32- and 64-bit PowerPC ELF functions with structural pseudo-C lifting and architecture-specific taint trackers. Specialized backends cover IBM PPC476, NXP PowerPC VLE, and AIX XCOFF32; those formats should not be treated as interchangeable with generic PowerPC ELF."
      },
      {
        "slug": "ppc476-lifter",
        "title": "IBM PPC476 Pseudo-C Lifting",
        "summary": "Ppc32Lifter lifts 32-bit big-endian PowerPC functions to linear, register-tracked pseudo-C. It is intended for IBM PPC476-style ELF firmware and resolves imported calls through BinaryContext, annotating call arguments with recovered register expressions."
      },
      {
        "slug": "ppc64-be-call-scanner",
        "title": "PPC64BECallScanner: brute-force BL call-site scanner for stripped PPC64 BE ELFv1",
        "summary": "Stripped PPC64 BE ELFv1 binaries have no symbol table. callers_of() returns an empty list because the call graph requires symbol-based function starts to build CFG edges. It also cannot resolve ELFv1 function descriptor indirection through the .opd section. The ROCm libLLVMOffload.so analysis in IBM-RE session 6 required a one-off brute-force BL word sweep."
      },
      {
        "slug": "ppc64-be-sink-classification",
        "title": "PPC64 BE Sink Classification",
        "summary": "Classify PPC64 big-endian ELFv1 bl branch-link call sites to dangerous sinks: providing RODATA_CONST, SNPRINTF_RODATA, ARG_PROPAGATED, and UNKNOWN verdicts using r3/r4/r5 argument register analysis, filling the gap left by SinkArgClassifier which only processes x86 call instructions."
      },
      {
        "slug": "ppc64-be-sink-classifier",
        "title": "Ppc64BeSinkClassifier",
        "summary": "SinkArgClassifier is x86-only. SinkArgClassifier.classify_all() scans for. insn.mnemonic.lower() == 'call' to find call sites. On PPC64, the branch-with-link instruction is bl, not call. For any IBM POWER Linux binary the result is zero classifications, every strcpyx/sprintf/memcpy call site is invisibly missed."
      },
      {
        "slug": "ppc64-elfv1-resolution",
        "title": "PPC64 ELFv1 PLT and OPD Resolution",
        "summary": "Resolve PPC64 big-endian ELFv1 OPD Official Procedure Descriptor entries and patch BinaryContext.plt: enabling correct PLT name resolution for BinaryContext, FuncProfiler, and all downstream analysis tools on IBM POWER binaries that use the ELFv1 ABI where function pointers are indirect descriptors, not code addresses."
      },
      {
        "slug": "ppc64-elfv1-resolver",
        "title": "Ppc64ElfV1Resolver",
        "summary": "BinaryContext.plt is empty for PPC64 BE binaries. BinaryContext._extract_plt checks for ELFDATA2LSB and calls the ELFv2 path; big-endian PPC64 falls through to a generic JUMP_SLOT loop that maps GOT slot VAs, not stub VAs. SinkArgClassifier needs stub VA → symbol_name; the generic path produces the wrong keys."
      },
      {
        "slug": "ppc64-le-sink-classifier",
        "title": "SinkArgClassifierPPC64",
        "summary": "SinkArgClassifier is x86-64-only. SinkArgClassifier.classify_all() scans for. x86-64 call instructions and traces rdi. On PPC64, the calling convention uses bl for calls and r3-r10 for argument registers. For any ppc64le binary the result is zero classifications: every exec-class call site is invisibly missed."
      },
      {
        "slug": "ppc64-power10-plt-stubs",
        "title": "Power10PPC64PLTStubScanner",
        "summary": "Scan executable non-.text ELF sections for the two Power10 ppc64le ELFv2 PLT stub forms that the classic addis+ld scanner misses: closing ELFv2-PLD-GAP-001."
      },
      {
        "slug": "ppc64-taint-analysis",
        "title": "PPC64 Taint Analysis",
        "summary": "Track data flow through PPC64 big-endian and little-endian ELF binaries: supporting ELFv1 AIX, older Linux PPC64 and ELFv2 modern OpenPOWER Linux and POWER8+ ABIs with eight integer argument registers (r3-r10) and propagating taint from recv/read/recvfrom sources through to exec-class sinks: via ablation/analyzers/taint_tracker_ppc64.py PPC64TaintTracker."
      },
      {
        "slug": "preauth-exposure",
        "title": "Unauthenticated Attack Surface",
        "summary": "Traverses the control flow graph from the network entry point and identifies every code path that reaches a security-sensitive operation before an authentication gate. Produces a reachability map so manual review starts at the authentication boundary, not before it."
      },
      {
        "slug": "prior-finding-retrieval",
        "title": "Prior Finding Retrieval",
        "summary": "Retrieve relevant prior RE findings from func_id.db to inject into the LLM analyst loop as context: using four ranked retrieval strategies exact VA match, callee-set overlap, role-based match, name fuzzy match entirely in SQLite without requiring a vector database."
      },
      {
        "slug": "privesc-enum",
        "title": "Privilege Escalation Enumeration",
        "summary": "Enumerate SUID/SGID binaries with GTFOBins cross-reference, sudo NOPASSWD policies, writable cron jobs and PATH directories, Linux capability misconfigurations, container namespace escape surfaces, kernel module rootkit indicators, and heap injection paths: providing a complete local privilege escalation picture from an unprivileged shell: via modules/privesc_enum.py PrivescEnumerator."
      },
      {
        "slug": "process-and-memory-map-inventory",
        "title": "Process and Memory Map Inventory",
        "summary": "Enumerate running processes, loaded shared libraries, executable/RWX memory regions, open file descriptors, and environment variables: providing the live process surface map needed to identify injection targets, privilege escalation conditions, and DLL hijacking candidates: via modules/process_enum.py."
      },
      {
        "slug": "process-enum",
        "title": "Process Enumeration",
        "summary": "Full Linux process analysis and binary threat detection toolkit. Covers: Process enumeration via /proc name, cmdline, environ, maps, status, fds."
      },
      {
        "slug": "process-injection-combo-scanner",
        "title": "ProcessInjectionComboScanner",
        "summary": "Flag the complete process injection toolkit at import level. SinkArgClassifier classifies individual VirtualAllocEx or WriteProcessMemory call sites. No prior module checked for the combination. The full API triad together enables code injection into a foreign process: allocate memory in the target, write shellcode, then trigger execution."
      },
      {
        "slug": "prompt-injection-sink-classifier",
        "title": "PromptInjectionSinkClassifier",
        "summary": "Identify binary code paths where untrusted external input reaches an LLM API call site that also embeds a system prompt. No prior Ablation module recognized LLM API endpoints or system-prompt injection patterns."
      },
      {
        "slug": "prose",
        "title": "prose",
        "summary": "ablation/core/prose.py checks documentation and README text for white-bronco violations before they ship. It catches em dashes, parenthetical feature lists, filler words, and AI copy patterns. Run it on any markdown file or string before committing docs."
      },
      {
        "slug": "proto-fsm",
        "title": "Protocol & Steganography Analysis",
        "summary": "Extracts the handshake state machine from network protocols in stripped ARM64 binaries using static loop and BSS state-variable analysis. Authentication state transitions become explicit without a running server or traffic capture."
      },
      {
        "slug": "protocol-length-underflow-detection",
        "title": "Protocol Length Underflow Detection",
        "summary": "Detect C12-class integer underflow bugs in protocol parsers across any x86-64 binary: finding the narrow_load → subtract_header → uint16_truncate → call pattern that wraps small user-controlled length values to 65523-65535, enabling out-of-bounds reads in DNS, GRE, PPTP, SCTP, Diameter, and similar protocol parsers."
      },
      {
        "slug": "ps3-opd-virtual-tables",
        "title": "PS3 OPD Virtual Tables",
        "summary": "Reconstruct C++ vtables in PS3 Cell PPU (PPC64) binaries: finding all virtual dispatch tables that use PPC64 ELFv1 OPD Official Procedure Descriptor indirect pointers rather than direct .text code addresses, enabling identification of processPacket, handleMessage, and other virtual dispatch entry points in stripped PS3 game binaries with inline-linked C++ libraries."
      },
      {
        "slug": "ps3-opd-vtable-scanner",
        "title": "PS3 OPD Vtable Scanner",
        "summary": "C++ vtable discovery for PS3 Cell PPU (PPC64) binaries. Resolves the two-level OPD indirection and injects confirmed function names into BinaryContext."
      },
      {
        "slug": "ps3-self-decryptor",
        "title": "PS3 SELF Decryptor",
        "summary": "Decrypt a PS3 SELF Signed ELF into a plain ELF that BinaryContext and Capstone can load. 1. Decrypting PS3 SELF files inside a Python analysis pipeline."
      },
      {
        "slug": "pthread-once-detector",
        "title": "PthreadOnceDetector",
        "summary": "Identifies pthread_once(3) lazy-init wrappers in stripped x86-64 ELFs that are structurally indistinguishable from authentication checks."
      },
      {
        "slug": "pyc-bytecode-scanner",
        "title": "PycBytecodeScanner",
        "summary": "Managed Switch v7 management plane ships only .pyc bytecode, no .py source files. Three gaps existed before this module: Python's marshal.loads() is version-locked. It cannot unmarshal a .pyc compiled by Python 3.10 when the host runs Python 3.8. Decompilation tools like uncompyle6 have the same limitation for older bytecode formats."
      },
      {
        "slug": "python-pyc-scanning",
        "title": "CPython .pyc Security Scanning",
        "summary": "PycBytecodeScanner uses xdis to parse CPython bytecode across interpreter versions and reports security-relevant names, constants, imports, and path metadata. It scans .pyc code objects; it does not decompile them to Python source and does not analyze Perl or Electron."
      },
      {
        "slug": "raw-packet-capture",
        "title": "Raw Packet Capture",
        "summary": "Capture live network traffic with a raw socket (AF_PACKET / AF_INET + SOCK_RAW), parse IPv4/TCP/UDP headers, and detect credential patterns, ARP spoofing, and mDNS/SSDP service announcements: without libpcap, tcpdump, or Scapy: via modules/net_sniffer.py."
      },
      {
        "slug": "registry",
        "title": "Registry Modules",
        "summary": "Persistent cross-session storage for function names and confirmed findings. Every confirmed function name registers here and auto-loads in future sessions. Names appear automatically in all BinaryContext output: callee lists, caller lists, string xref output, and the summary table."
      },
      {
        "slug": "rel-dyn-pc32-scanner",
        "title": "RelDynPc32Scanner",
        "summary": "Scan the .rel.dyn section of i386 ELF shared objects for R_386_PC32 relocations targeting exec-class or network-class sinks: covering the import mechanism that BinaryContext and SinkArgClassifier miss entirely on PIC i386 shared objects."
      },
      {
        "slug": "relo-object-context",
        "title": "ReloObjectContext",
        "summary": "Parse ELF32 relocatable object files (.o): extract functions, call graph (via RELA), imports, and annotated disassembly."
      },
      {
        "slug": "relo-sink-arg-classifier",
        "title": "ReloSinkArgClassifier",
        "summary": "Classify exec-class sink argument provenance in ELF32 relocatable object files using RELA-based call-site detection. SinkArgClassifierPPC32BE requires a linked ELF. It uses PLT virtual addresses (bl ) to find call sites and LIEF section ranges to detect .rodata references. Neither exists in a .o file."
      },
      {
        "slug": "remote-management-and-identity-probes",
        "title": "Remote Management and Identity Probes",
        "summary": "Probe SMB for null sessions and NTLM challenge-response exposure, test WinRM authentication surfaces, detect RDP service presence, enumerate WMI unauthenticated access, probe Active Directory LDAP for anonymous bind acceptance, and extract NTLM challenge tokens for offline cracking: via modules/lateral_movement.py."
      },
      {
        "slug": "render",
        "title": "render",
        "summary": "ablation/core/render.py provides colored terminal output for every Ablation command. It detects what the terminal supports at import time and picks the best color mode automatically. Anyone running an Ablation command on a color terminal gets colored output. Output piped to a file or redirected to CI logs falls back to plain text without breaking anything."
      },
      {
        "slug": "renesas-sh-2a-decoding",
        "title": "Renesas SH-2A Decoding",
        "summary": "Decode Renesas SH-2A firmware for SH7058/SH7059 MCUs: distinguishing 16-bit fixed-width SH-2 base instructions from 32-bit SH-2A extended instructions by first-halfword pattern analysis, providing function_starts() for seeding taint analysis pipelines against Honda, Subaru, and Japanese OEM ECU firmware."
      },
      {
        "slug": "repeating-xor-key-recovery",
        "title": "Repeating XOR Key Recovery",
        "summary": "Automated recovery of static repeating XOR encryption keys from obfuscated firmware images: using three attack modes in priority order: magic-byte known-plaintext attack (KPA), Hamming-distance key-length guessing, and frequency analysis over x86-64/ARM opcode distributions."
      },
      {
        "slug": "repository-ingestion-and-search",
        "title": "Repository Ingestion and Search",
        "summary": "Build a lightweight SourceContext index over a local or remote git repository: categorizing source files by language, identifying route files, and enabling fast text/pattern search: as the source-code analog of BinaryContext consumed by all downstream source analyzers, via ablation/analyzers/source_ingestion.py."
      },
      {
        "slug": "rh850-taint-analysis",
        "title": "RH850 Taint Analysis",
        "summary": "Tracks user-controlled data from source registers R6-R9 through GHS CC-RH / IAR RH850 ABI binaries to dangerous sinks system, execve, and popen across interprocedural BFS chains. Includes flat-ROM support for ECU firmware dumps and GHS old-style symbol normalisation for ct/dt constructor/destructor call sites."
      },
      {
        "slug": "rh850-taint-tracker",
        "title": "RH850TaintTracker",
        "summary": "Renesas RH850 is the dominant MCU family in automotive ECUs from Denso, Continental, and Bosch suppliers. Firmware ships as both flat ROM dumps and ELF binaries. GHS MULTI compiles most production RH850 firmware with a different ABI than GCC's V850 ABI: double is 32 bits by default and every C symbol carries a leading underscore prefix."
      },
      {
        "slug": "risc-v",
        "title": "RISC-V Decompilation & Taint Analysis",
        "summary": "Lift RV32 and RV64 functions to structural pseudo-C, decode compressed instructions, and run either binary-oriented or labeled CFG dataflow analysis. HiSilicon's vendor-extended RV32 firmware uses a separate decoder adapter."
      },
      {
        "slug": "rootkit-bootkit-indicators",
        "title": "Rootkit/Bootkit Indicators",
        "summary": "Detect kernel hook installation patterns SSDT, KiFastCallEntry, notify callbacks, DPC/timer abuse for persistent kernel execution, bootloader tampering signatures MBR/VBR overwrite, UEFI module injection, and memory-only malware indicators: all through static binary analysis without running the sample: via modules/forensics_enum.py."
      },
      {
        "slug": "route-authentication-classification",
        "title": "Pre-Authentication Route Auditing",
        "summary": "Automate the four-step process of identifying pre-authentication attack surface in firmware web frameworks: scanning the route initialization function for WorkflowLockWithoutSessionPermit-only routes, extracting handler class names, cross-referencing handler factories to resolve GET/POST handler VAs, and running FuncProfiler on each handler to surface exec-class sinks."
      },
      {
        "slug": "rpc-server-analysis",
        "title": "Windows RPC Server Analysis",
        "summary": "Enumerate Windows RPC server interfaces registered in a PE binary: extracting interface UUIDs, authentication levels, and transport endpoint strings, and report unauthenticated RPC interfaces (those registered with RPC_C_AUTHN_LEVEL_NONE) as HIGH findings."
      },
      {
        "slug": "rpc-server-analyzer",
        "title": "RPC Server Analyzer",
        "summary": "Enumerates Windows RPC server interfaces and flags those registered with RPC_C_AUTHN_LEVEL_NONE so any network caller reaches the interface without credentials. Pairs with Windows PE Security Analysis for complete RPC attack surface coverage."
      },
      {
        "slug": "rsa-ecdsa-and-randomness-checks",
        "title": "RSA/ECDSA and Randomness Checks",
        "summary": "Identify hash algorithm implementations in compiled ARM32/Thumb2 code from K-table constants, detect hand-rolled AES-CBC in embedded firmware, check for weak RNG seeding patterns (srand(time(NULL))) and rand() calls without seeding, test ECDSA/RSA key material for small subgroup, low-entropy, or repeated-nonce weaknesses, and detect birthday collision risk in hash function selection: via ablation/analyzers/crypto_pattern_detector.py and modules/crypto_audit.py."
      },
      {
        "slug": "s390",
        "title": "S/390 Disassembly, Decompilation & Variants",
        "summary": "Decode big-endian S/390 and selected z/Architecture instructions from IBM z/OS load images, recover LE/C++ PPA and linkage-variant functions, resolve evidence-backed calls, build bounded control-flow graphs, and emit source-linked pseudo-C without an external disassembler, decompiler, or RE framework."
      },
      {
        "slug": "sac-arch-dispatch",
        "title": "sac_for_path(): Architecture-aware SAC factory",
        "summary": "SinkArgClassifier.from_path() hardcodes x86-64 because it initialises Capstone with CS_ARCH_X86 and CS_MODE_64. Calling it on an i386, ppc32 BE, or s390x ELF produces SAC=0 for every call site. The binary is not necessarily safe; the classifier cannot read the correct registers."
      },
      {
        "slug": "sac-arm64",
        "title": "SinkArgClassifierARM64",
        "summary": "SinkArgClassifier (x86-64) uses x86-64 register IDs (rdi=7, rsi=6, rdx=4). AArch64 binaries never produce those IDs - every call site returned UNKNOWN."
      },
      {
        "slug": "sac-i386",
        "title": "SinkArgClassifierX86_32: i386 cdecl exec-sink classifier",
        "summary": "i386 cdecl passes all arguments on the stack, pushed right-to-left. The main SinkArgClassifier tracks x86-64 registers rdi, rsi, and rdx. It returns SAC=0 for every i386 binary because no argument register write is visible in the i386 instruction stream."
      },
      {
        "slug": "sac-ppc32-be",
        "title": "SinkArgClassifierPPC32: ppc32 BE exec-sink classifier",
        "summary": "PPC32 big-endian uses r3 as the first argument register. The main SinkArgClassifier tracks x86-64 registers so it returns SAC=0 for every ppc32 binary. The ppc64 register tracker is close but decodes 64-bit instructions. This module adds the 32-bit instruction decode path for ppc32."
      },
      {
        "slug": "saml-and-key-material-review",
        "title": "SAML and Key Material Review",
        "summary": "Detect SAML assertion wrapping vulnerability surfaces, extract PEM-encoded RSA/EC key material from binaries and configuration files, detect hardcoded private keys and certificates, and assess key management weaknesses in application configuration: via modules/crypto_audit.py CryptoAudit and KeyCryptoAnalyzer."
      },
      {
        "slug": "sanitizer-detector",
        "title": "sanitizer_detector: Shell Sanitization Auditor",
        "summary": "Gap: SanitizerDetector was x86-64 only. The existing auto-detection relied on. movzx-in-loop + inline cmp patterns: valid for Network Appliance-style pure byte-validator functions but completely missed IBM LoadLeveler's pattern: a 280-instruction class method that calls string::find(0x20) via li r3, 0x20; bl string_func on PPC64."
      },
      {
        "slug": "sanitizer-gated-sink-filtering",
        "title": "Sanitizer-Gated Sink Filtering",
        "summary": "Post-process ARG_PROPAGATED SinkArgClassifier results to detect sanitizer-validated exec sinks: automatically reclassifying sites where a shell-safe allowlist validator is called on the argument before the exec sink with a conditional branch on the return value, reducing the manual triage burden from 30-60 minutes per ARG_PROPAGATED site to a single automated pass."
      },
      {
        "slug": "sanitizer-recognition",
        "title": "Sanitizer Recognition",
        "summary": "Detect allowlist-style byte-validator functions in x86-64 ELF binaries without symbol names: identifying functions that enforce character allowlists for example [A-Za-z0-9._-] on user input before it reaches exec-class sinks, and determining whether the enforced charset blocks shell metacharacters."
      },
      {
        "slug": "sax-approximate-indexing",
        "title": "Approximate Function Matching",
        "summary": "Fast approximate nearest-neighbor function lookup using SAX (Symbolic Aggregate approXimation) encoding of operation-category sequences: a pre-filter for SemanticSearcher that narrows candidates in microseconds without running embedding inference on every function."
      },
      {
        "slug": "sbom-extractor",
        "title": "SBOMExtractor",
        "summary": "Generate a software bill of materials from a stripped binary. Source-level SBOM tools parse package.json, go.sum, or requirements.txt. Firmware shipped without source has none of these. ThirdPartyLibraryIdentifier detects library presence via byte signatures."
      },
      {
        "slug": "scan-result-version-cache",
        "title": "ScanResultVersionCache",
        "summary": "Stale scanner results were undetectable. When LA64MaxNotMinScanner gained the sltui variant and OR commutativity fix across sessions S28-S32, previously cached JSON sweep results became silently wrong. Nothing in the result said which scanner version produced it."
      },
      {
        "slug": "scanf-family-overflow-candidates",
        "title": "Unsafe Input & Function Checks",
        "summary": "scanf(\"%s\", buf) reads until whitespace with no length limit. When buf is a fixed-size stack or heap allocation, any input longer than the allocation overflows the buffer. The C standard itself deprecated gets() for this reason: there is no safe way to call it."
      },
      {
        "slug": "sd-wan-meraki-management-probes",
        "title": "SD-WAN/Meraki Management Probes",
        "summary": "Probe Network Appliance SD-WAN vManage controller for unauthenticated REST API access and portal fingerprint, test Meraki local status page for SSID/VLAN disclosure without authentication, and detect Meraki dashboard API key exposure in device configuration: providing SD-WAN and cloud-managed network attack surface assessment: via modules/network_analyze.py."
      },
      {
        "slug": "secrets-access-infrastructure",
        "title": "Secrets/Access Infrastructure",
        "summary": "Probe Consul KV store for unsealed secret material, enumerate GraphQL API schema via introspection to map authentication and data access endpoints, test gRPC server reflection for service definitions, and probe Redis for cached credentials and session tokens: identifying secrets infrastructure exposure in a target environment: via modules/network_analyze.py."
      },
      {
        "slug": "seh-and-safeseh-review",
        "title": "SEH and SafeSEH Review",
        "summary": "Analyze x86 (32-bit) Windows PE binaries for Structured Exception Handler (SEH) chain vulnerabilities: detecting whether SafeSEH is absent every SEH overwrite redirects execution, enumerating SafeSEH handler tables, and finding SEH frame setup patterns in the binary's code."
      },
      {
        "slug": "seh-chain-analyzer",
        "title": "SEHChainAnalyzer",
        "summary": "No SafeSEH table inspection. Ablation had no module that read IMAGE_LOAD_CONFIG.SEHandlerTable and SEHandlerCount from an x86 PE. pe_sweep.py detected /GS cookie presence via the security_cookie import, but SafeSEH is a separate mechanism; a binary can have security_cookie and still lack SafeSEH entirely."
      },
      {
        "slug": "semantic-code-search",
        "title": "Semantic Code Search",
        "summary": "Semantic code search finds functions in a stripped binary by matching a natural-language description of behavior to function embeddings computed from disassembly."
      },
      {
        "slug": "semantic-search",
        "title": "Semantic Search",
        "summary": "Each function gets a behavioral fingerprint. You search by describing what the function does, not by guessing its name. 1. Triage without symbols. On a stripped 19,000-function binary, there are no names to grep, no type information, and no call-graph labels."
      },
      {
        "slug": "semantic-search-additions",
        "title": "SemanticSearcher: KNOWN_QUERIES and KNOWN_PLT_PATTERNS",
        "summary": "Each analyst who started a new engagement had to write semantic query strings from scratch for common vuln classes. Inconsistent query phrasing reduced recall across sessions."
      },
      {
        "slug": "setuid-auth-oracle-scanner",
        "title": "SetuidAuthOracleScanner",
        "summary": "Detect CWE-307 no rate limiting in setuid validators without taint analysis. A setuid binary that calls getspnam/crypt/strcmp and returns the result via exit code is a brute-force oracle. This module flags the pattern from PLT imports alone, no taint run required. Before this module, the pattern had to be found by manual PLT inspection on each new binary."
      },
      {
        "slug": "shared-epilogue-detection",
        "title": "Shared Epilogue Detection",
        "summary": "Detect functions that share a tail block epilogue via unconditional jump: marking the shared block's address so the interprocedural taint loop skips it as a phantom function entry point, eliminating false-positive taint paths in corpus-wide analysis."
      },
      {
        "slug": "shell-sink-classifier",
        "title": "ShellSinkClassifier",
        "summary": "Two-pass shell script exec-sink classifier: maps every exec-class call site to a verdict (RODATA_CONST / ARG_PROPAGATED / UNKNOWN / EVAL_SINK) by tracking variable provenance from source to sink."
      },
      {
        "slug": "shellcode-templates",
        "title": "Exploit Development & Scoring",
        "summary": "Generate position-independent shellcode for x86, x86-64, and ARM64 targets: reverse TCP shell, bind TCP shell, staged loader, x86 execve with JMP/CALL/POP string embedding: plus ROP gadget scanner, minimal execve ROP chain constructor, bad byte detector, and XOR rolling encoder for delivery constraint compliance."
      },
      {
        "slug": "sig-library",
        "title": "SigLibrary -- Function Signature Matching",
        "summary": "Identifies standard library functions in stripped binaries by comparing behavioral descriptions against a library of 40 known-function signatures using the same BERT model already loaded for semantic search."
      },
      {
        "slug": "signal-handler-race-scanner",
        "title": "SignalHandlerRaceScanner",
        "summary": "Detect async-signal-safety violations in signal handlers. POSIX defines a fixed set of async-signal-safe functions (POSIX.1-2017 §2.4.3). Calling any other function from a signal handler is undefined behavior: if the signal fires while the main thread is inside malloc(), a recursive malloc() call from the handler corrupts the allocator's internal state."
      },
      {
        "slug": "signature-based-auto-naming",
        "title": "Signature-Based Auto-Naming",
        "summary": "Identify unknown functions in stripped binaries by matching their byte patterns, call graph neighborhoods, struct field access offsets, and referenced strings against a database of confirmed function identities accumulated across prior RE engagements, so repeated encounters with the same function across firmware versions require only one human identification."
      },
      {
        "slug": "signed-length-arg-scanner",
        "title": "SignedLengthArgScanner",
        "summary": "Detect signed-to-unsigned type confusion at length arguments. TaintTracker follows attacker-controlled data to exec sinks. SinkArgClassifier classifies argument provenance. Neither checks the arithmetic type of the length argument."
      },
      {
        "slug": "single-function-profiling",
        "title": "Function Prioritization",
        "summary": "Produce a complete analysis report for one function in a single call: combining string cross-references, callee annotation, sink detection, and register argument values from BinaryContext, RegAnnotator, and the sink catalog: replacing the four-call manual sequence callees_of() + dump_text() + annotate_calls() + string lookup."
      },
      {
        "slug": "single-multi-binary-corpus-building",
        "title": "Cross-Binary Import/Export Graph",
        "summary": "Build a unified import/export graph for all ELF binaries in a firmware directory: providing callers_of(symbol) lookups that identify every binary and function VA that imports and calls a named symbol, enabling cross-library attack surface analysis without loading each binary individually."
      },
      {
        "slug": "sink-arg-classifier",
        "title": "Dangerous Call Classification",
        "summary": "An exec-class sink is any function that causes the OS to execute a command: system(), popen(), execve(), execl(), and vendor-specific wrappers around them. Every call to such a function in a firmware binary is a candidate for command injection. A 100,000-instruction binary may have hundreds of such call sites."
      },
      {
        "slug": "sink-arg-classifier-i386",
        "title": "SinkArgClassifierI386",
        "summary": "Forward register-state exec-sink classifier for i386 ELF binaries. Gap RMC-GAP-002 / COMMSVR-GAP-004 / HACMP-GAP-001: The main SinkArgClassifier hardcodes x86-64 registers rdi, rsi, and rdx. i386 cdecl passes all arguments on the stack (push or sub esp; mov [esp+N]). This module is the canonical i386-aware variant."
      },
      {
        "slug": "sink-arg-classifier-la64",
        "title": "SinkArgClassifierLA64",
        "summary": "Classify exec-class sink call-site argument provenance on stripped LoongArch64 ELF binaries. Runs before TaintTracker to eliminate hardcoded-literal sinks from the triage queue and to identify call sites where user-controlled data reaches an exec-class function."
      },
      {
        "slug": "sink-arg-classifier-mips",
        "title": "SinkArgClassifierMIPS",
        "summary": "Classifies what argument is passed to exec-class sinks (system, popen, execve, execl, execvp) on MIPS32 O32 ABI firmware and assigns a provenance verdict: the argument is either a hardcoded .rodata literal, an snprintf output built from a .rodata format string, a propagated function argument, or an unresolved unknown."
      },
      {
        "slug": "sink-arg-classifier-ppc64-elfv1",
        "title": "SinkArgClassifierPPC64ELFv1",
        "summary": "Classify exec-class sink argument provenance on PPC64 BE ELFv1 ELFs: the POWER Linux calling convention used by IBM LoadLeveler, iAccess for Linux, and POWER PE bundle binaries."
      },
      {
        "slug": "sink-arg-classifier-ppc64-elfv2",
        "title": "SinkArgClassifierPPC64ELFv2",
        "summary": "Classify exec-class sink argument provenance on PPC64 LE ELFv2 ELFs: the little-endian POWER ABI used by RHEL/RHCOS ppc64le, IBM HMC management binaries, and PowerSC."
      },
      {
        "slug": "sink-arg-classifier-s390x",
        "title": "SinkArgClassifierS390X",
        "summary": "Classify exec-class sink argument provenance on s390 (31-bit) and s390x (64-bit) big-endian ELFs: bypassing BinaryContext's broken s390x PLT detection to recover exec-class imports on IBM mainframe Linux binaries."
      },
      {
        "slug": "sink-argument-classifier",
        "title": "Sink Argument Classifier",
        "summary": "Classify the provenance of command-string arguments at arbitrary exec-class sink call sites in x86-64 ELF binaries: determining whether a shell-invoking sink receives a hardcoded literal, a stack-formatted string from a fixed template, a caller-propagated argument, or an unresolved source: to eliminate RODATA_CONST sinks from taint analysis before they waste analyst time."
      },
      {
        "slug": "sink-propagator",
        "title": "SinkPropagator",
        "summary": "Find injection paths hidden behind custom string-passing wrappers. TaintTracker. searches for calls to known PLT sinks system, popen, and similar. When a binary wraps system() behind doSystem(string) and systemLog(char*), three levels deep; TaintTracker finds zero injection sites while the vulnerability is reachable."
      },
      {
        "slug": "sink-sanitizer-filter",
        "title": "SinkSanitizerFilter",
        "summary": "SinkArgClassifier and SanitizerDetector produced independent, unconnected. output. SinkArgClassifier identified exec-sink call sites where the argument comes from a caller-supplied register ARG_PROPAGATED. SanitizerDetector identified functions that enforce shell-safe allowlists. Neither knew about the other."
      },
      {
        "slug": "sip-attack-surface-detection",
        "title": "SIP Attack Surface Detection",
        "summary": "Detect telephony denial-of-service surfaces, eavesdropping vectors, call-interception primitives, authentication bypass conditions, signaling manipulation surfaces, and header injection attack paths across SIP deployments: using twelve standalone probe functions from sip_enum.py."
      },
      {
        "slug": "sip-enum",
        "title": "SIP Enumeration",
        "summary": "SIP infrastructure had no full-coverage attack surface enumeration. VoIP-specific probes, authentication bypass, extension enumeration, header injection, registration hijacking, DTMF exfiltration, covert channels: all required manual scripting and were not part of the Ablation pipeline."
      },
      {
        "slug": "sip-service-and-extension-discovery",
        "title": "VoIP Security Assessment",
        "summary": "Fingerprint SIP servers, enumerate valid extensions, probe unauthenticated registration surfaces, and detect weak media-security posture: using the SIPEnumerator class and its assistant standalone probe functions."
      },
      {
        "slug": "sizeof-ptr-detector",
        "title": "SizeofPtrDetector",
        "summary": "Detect sizeof(pointer) literal constants feeding copy and fill sinks. sizeof(ptr) compiles to the integer literal 4 or 8. When this literal feeds memcpy() or memset(), the result is a partial copy or partial clear of the actual buffer."
      },
      {
        "slug": "snprintf-variable-filter",
        "title": "SnprintfVariableFilter",
        "summary": "SinkArgClassifier (SAC) verdicts SNPRINTF_RODATA when the format string passed to snprintf/snprintf_chk is in .rodata. That verdict is correct - the format string literal is hardcoded. But it is insufficient to rule out injection."
      },
      {
        "slug": "source-audit",
        "title": "Source Code Auditor",
        "summary": "Audit any large source codebase for security vulnerabilities without reading every file. The toolchain indexes files, profiles their risk signals, and directs your reads to the files that actually matter."
      },
      {
        "slug": "source-code-auditing",
        "title": "Source Code Security Analysis",
        "summary": "Inspect JavaScript, TypeScript, and Python repositories for dangerous operations, nearby guard conditions, and syntactic source-to-sink paths. The tools prioritize human review; they do not turn a pattern match into proof of exploitability."
      },
      {
        "slug": "source-dangerous-sink-detection",
        "title": "Source/Dangerous Sink Detection",
        "summary": "Scan source code repositories for dangerous sink patterns: code evaluation, subprocess execution, SSRF, path traversal, and unguarded internal endpoints: with guard-condition detection that narrows findings from HIGH to MEDIUM when a sink is gated behind an environment variable or conditional check."
      },
      {
        "slug": "specs-protocol",
        "title": "SPECS Protocol Codec and Vector Parser",
        "summary": "specs_protocol encodes and validates SPECS serial frames and recovers headers from archived simulation transaction text. It makes the long-frame boundary and reported-count behavior explicit."
      },
      {
        "slug": "spice-analyzer",
        "title": "SpiceAnalyzer",
        "summary": "Extract transistor counts, supply rails, and topology classifications from SPICE netlists without running a simulation. BCC is a custom TSMC 0.25µm IC with 11,434 transistors and a 600ms SPICE simulation deck. Reading the SPICE file directly recovers the power supply voltages, the differential I/O pairs, and the bias network topology in under one second."
      },
      {
        "slug": "spu-disassembler",
        "title": "SPU Disassembler",
        "summary": "Cell BE Synergistic Processing Unit (SPU) instruction decoder. Handles all confirmed SPU ISA instruction formats from a 32-bit big-endian instruction stream."
      },
      {
        "slug": "sql-injection-scanner",
        "title": "SQL & Lua Injection Analysis",
        "summary": "Detect raw SQL injection in x86-64 ELF binaries that call the MySQL C API mysql_query, mysql_real_query or SQLite3 sqlite3_exec, sqlite3_prepare_v2, sqlite3_prepare directly: tracing the SQL string argument backward from each call site to classify its provenance as INJECTABLE, INJECTABLE_LITERAL, RODATA_CONST, SAFE_NUMERIC, ARG_PROPAGATED, or UNKNOWN."
      },
      {
        "slug": "ssa",
        "title": "Static Single Assignment",
        "summary": "Static Single Assignment (SSA) form is a property of an intermediate representation in which every variable is defined exactly once."
      },
      {
        "slug": "sscanf_sink_classifier",
        "title": "SscanfSinkClassifier",
        "summary": "ablation/analyzers/sscanf_sink_classifier.py. SinkArgClassifier does not analyze sscanf-family sinks. It classifies the command string argument at exec-class sinks system/popen/execve. It does not classify the format string at sscanf/scanf/fscanf, the vuln class where sscanf(input, \"%s\", buf) overflows buf when input is attacker-controlled."
      },
      {
        "slug": "sse-slicer",
        "title": "SSE Slicer",
        "summary": "STR/STP writers to BSS targets required manual identification. In stripped ARM64 binaries, finding every instruction that writes a specific BSS address such as a global struct field like gILinkKey required manual disassembly browsing. No automated backward-slice tool existed in the Ablation pipeline."
      },
      {
        "slug": "stage-commitment",
        "title": "StageCommitment",
        "summary": "FORGE is a point-in-time gate. It does not persist a hash of what passed. When a finding is revised after confirmation there is no record of the original committed content, which session produced it, or whether the revision was reviewed by anyone."
      },
      {
        "slug": "standalone-xcoff-symbol-resolution",
        "title": "Standalone XCOFF Symbol Resolution",
        "summary": "Parse IBM AIX XCOFF32 and XCOFF64 executables: extracting import and export symbol names with virtual addresses from the .loader section which survives stripping: without requiring a full BinaryContext session, via ablation/core/xcoff_parser.py."
      },
      {
        "slug": "static-elf32-func-start-scanner",
        "title": "StaticELF32FuncStartScanner",
        "summary": "ablation/analyzers/static_elf32_func_start_scanner.py. BinaryContext cannot find function starts in stripped static ELF32 binaries. BinaryContext._extract_func_starts() relies on .symtab / .dynsym no entries in stripped binaries and .eh_frame (absent in non-exception-aware or --strip-all builds)."
      },
      {
        "slug": "static-link-sink-scanner",
        "title": "StaticLinkSinkScanner",
        "summary": "Locate exec-class sink implementations in statically linked ELFs and classify all their call sites: filling the gap where SinkArgClassifier returns 0 results because there is no PLT to scan."
      },
      {
        "slug": "streaming-and-windowed-disassembly",
        "title": "Disassembly & Code Profiling",
        "summary": "Dump a configurable-size disassembly window centered on any target VA: annotating PLT call targets and .rodata string references inline: for LLM-native bulk disassembly analysis that avoids the round-trip overhead of per-instruction calls."
      },
      {
        "slug": "streaming-enum",
        "title": "Streaming Pipeline & Observability Enumeration",
        "summary": "Streaming infrastructure Kafka, Flink, NiFi, NATS, RabbitMQ, and Pulsar was not enumerated. These components expose significant attack surface, unauthenticated topic listing, binary wire protocol probing, management APIs. None were covered by any prior Ablation network module."
      },
      {
        "slug": "streaming-operational-helpers",
        "title": "Streaming Operational Helpers",
        "summary": "Consume a sample of messages from a Kafka topic, submit a JAR file to a Flink cluster for remote code execution, probe NATS connection and subscription surface, and enumerate Confluent Schema Registry schemas: the active operational layer that follows passive streaming enumeration: via modules/streaming_enum.py."
      },
      {
        "slug": "stripped-function-discovery",
        "title": "Function Discovery",
        "summary": "Recover function entry points in stripped ARM32 ELF binaries: where .eh_frame, symbol tables, and debug information are absent: by scanning the .text section for architecture-specific PUSH prologue patterns in ARM32, Thumb-2, and Thumb-1 instruction encodings."
      },
      {
        "slug": "stripped-go-x86-64-boundaries",
        "title": "Stripped Go x86-64 Boundaries",
        "summary": "Recover function entry points and accurate string contents from stripped Go 1.17+ AMD64 binaries by reading the pclntab (Go's plan-9-derived source location table) and resolving non-NUL-terminated string literals using the lea rax / mov ebx load-pattern from the Go AMD64 register ABI."
      },
      {
        "slug": "struct-layout",
        "title": "StructLayoutAnalyzer",
        "summary": "PseudoCEmitter without struct recovery emits raw pointer dereferences: *(r1 + 0x18). When the same base register appears at multiple offsets across a function, naming the struct and fields makes the output readable."
      },
      {
        "slug": "structural",
        "title": "Structural Function Matching",
        "summary": "Compare functions with weighted structural fingerprints, identify functions without a close match in another build, and calibrate match thresholds against a corpus."
      },
      {
        "slug": "structural-sim",
        "title": "Structural Similarity",
        "summary": "PLT-call Jaccard, the original cross-version matching signal. It only works on functions with two or more external PLT calls. That covers roughly 12% of functions in typical stripped firmware. The other 88% had no automated matching mechanism."
      },
      {
        "slug": "structured-control-flow-recovery",
        "title": "Structured Control-Flow Recovery",
        "summary": "Convert a flat basic-block CFG into a tree of structured control-flow nodes Sequence, If, While using dominator-driven Relooper reconstruction: producing source-level equivalent control flow from compiled MCU/ECU firmware without goto statements."
      },
      {
        "slug": "structurizer",
        "title": "Structurizer: Dominator-Based Structured Control Flow",
        "summary": "1. No structured output for any ISA. Every CFG-backed lifter in Ablation produced goto-based IR: if (T) goto loc_1a20;. The structurizer converts that to if/while/for pseudo-C, making function logic readable without manually tracing goto chains across the decompiler output."
      },
      {
        "slug": "sunos-aout",
        "title": "SunOS SPARC a.out Analysis",
        "summary": "ablation.sunos parses big-endian SunOS SPARC OMAGIC a.out images and recovers symbols, relocation records, direct calls, and conservative constant call-argument provenance using only the Python standard library. It is intended for bounded static analysis of legacy drivers and objects, not execution or general a.out linking."
      },
      {
        "slug": "swift-symbol-demangling",
        "title": "Swift Symbol Demangling",
        "summary": "Decode Swift 5+ ($s prefix) and legacy Swift 3/4 (_T prefix) mangled symbol names to human-readable form: using a pure-Python best-effort demangler based on SE-0235 and Swift internals, with an automatic fallback to the swift-demangle binary when available: via ablation/core/swift_demangle.py."
      },
      {
        "slug": "syscall-trace",
        "title": "SyscallTracer / System Exploitation Surface Detection",
        "summary": "No unified syscall tracing surface. Tracing syscalls via strace/dtruss required manual subprocess wrangling per session. SyscallTracer wraps strace (Linux) and dtruss (macOS) with timeouts, error handling, and structured output in one call."
      },
      {
        "slug": "system-call-tracing",
        "title": "System-Call Tracing",
        "summary": "Attach to a running process via strace (Linux) or dtruss (macOS) and summarize its filesystem, network, and process-creation system call behavior: producing a frequency table of every syscall observed during the trace window with per-call timing and error counts."
      },
      {
        "slug": "taint-analysis",
        "title": "Data-Flow Taint Analysis",
        "summary": "Taint analysis is a form of information flow tracking that marks data as \"tainted\" when it originates from an untrusted source such as network input, user-supplied arguments, or file reads. It propagates that mark forward through computations that depend on the data."
      },
      {
        "slug": "taint-analysis-2",
        "title": "LoongArch64 Taint Analysis",
        "summary": "Track data flow through LoongArch64 binaries using a labeled taint model: propagating taint through the LP64 ABI's eight argument registers ($a0-$a7), bounding taint ranges via andi upper-bit zeroing, and tracking addi.d $sp frame-offset rebases: with sources at recv/recvfrom/recvmsg/read/fgets/gets/fread return values."
      },
      {
        "slug": "taint-tracker-alpha",
        "title": "Alpha AXP Decompilation & Taint Analysis",
        "summary": "Recover Alpha ECOFF function logic with CFG/IR-backed pseudo-C, scan direct exec-class calls, and propagate taint across basic blocks. The implemented parser is specifically for Tru64/OSF1-style Alpha ECOFF; generic Alpha ELF support is not provided by this path."
      },
      {
        "slug": "tainted-string-tracker",
        "title": "TaintedStringTracker",
        "summary": "Upgrade SNPRINTF_RODATA verdicts from SinkArgClassifier to ARG_PROPAGATED when the snprintf format arguments, not the format string: carry attacker-controlled input."
      },
      {
        "slug": "tandem-guardian-pak",
        "title": "Tandem Guardian PAK Extraction",
        "summary": "Extract and enumerate files from Tandem NonStop Guardian PAK archives: the proprietary zlib-compressed BACKUP tape format used to distribute corrective service fixes for Guardian/NSK systems: enabling RE of MIPS32 big-endian Guardian-native binaries, via ablation/core/guardian_pak_extractor.py."
      },
      {
        "slug": "tclpro-decoder",
        "title": "TclProDecoder",
        "summary": "TCLPRO-GAP-001 - Installer and appliance logic locked in bytecodes. BitRock installers, network appliance management interfaces (Network Appliance, Juniper, Huawei), and some IoT firmware distribute Tcl logic as TclPro 1.x compiled bytecodes (.tbc / in-memory blobs named TclPro ByteCode)."
      },
      {
        "slug": "tenant-isolation-checks",
        "title": "Tenant Isolation Checks",
        "summary": "Scan source code for ORM queries Prisma, Mongoose, SQLAlchemy, raw SQL that fetch or mutate multi-tenant data without scoping to the authenticated tenant's orgId, projectId, or userId: detecting IDOR and cross-tenant data leak patterns before code reaches production: via ablation/analyzers/source_isolation_checker.py SourceIsolationChecker."
      },
      {
        "slug": "terminal-presentation",
        "title": "Terminal Presentation",
        "summary": "Render colored terminal output, section headers, and structured boxes for Ablation scan reports: automatically detecting truecolor, ANSI-256, ANSI-16, or plain-text terminal capability at import time: via ablation/core/render.py."
      },
      {
        "slug": "texas-instruments-firmware",
        "title": "Texas Instruments & ML Firmware",
        "summary": "Texas Instruments MCU toolchains produce a binary format called COFF2: not ELF. Standard tools such as lief and BinaryContext cannot read it, so TI firmware has historically been a blind spot."
      },
      {
        "slug": "third-party-library-identifier",
        "title": "ThirdPartyLibraryIdentifier",
        "summary": "Identify embedded third-party libraries without symbol tables. Stripped firmware compiles third-party libraries statically, removing all symbol names. Without library identification, every analysis must treat the entire binary as unknown code."
      },
      {
        "slug": "ti-c28x-decoding",
        "title": "EcuC28xDecoder",
        "summary": "Decode Texas Instruments TMS320C28x firmware: implementing the 16-bit word-addressed ISA from SPRU430F in pure Python Capstone has no C28x support: distinguishing 16-bit single-word from 32-bit dual-word instructions for F28x-series MCUs F28P55x, F28335, F2837x, F2838x used in EV/HEV traction inverter control units and motor-drive ECUs."
      },
      {
        "slug": "ti-coff-archive-loading",
        "title": "TI COFF Archive Loading",
        "summary": "Parse Texas Instruments COFF2 object files (.obj) and AR archives (.a) produced by TI Code Generation Tools cl2000, c29clang, tiarmclang: extracting symbol tables, section bindings, and storage class information for TI embedded targets where the binary format is COFF2, not ELF."
      },
      {
        "slug": "ti-coff-loader",
        "title": "ti-coff-loader",
        "summary": "No parser could read TI COFF2 object files or AR archives. The TI Code Generation. Tools cl2000, c29clang produce COFF, not ELF. All existing Ablation binary loaders rely on lief, which does not support TI COFF. The C28x DSP target: used in F28P55x MCUs and compiled by the TI NNC for EdgeAI Studio deployments: was entirely opaque."
      },
      {
        "slug": "ti-neural-network-artifacts",
        "title": "TI Neural Network Artifact Detection",
        "summary": "Detect TVM-generated tvmgen_* inference symbols in TI MCU firmware compiled by the TI Neural Network Compiler NNC, built on Apache TVM: identifying embedded ML inference modules, their operator types, and tensor shapes: across both ELF targets Cortex-M0+/M33/M4/R5, C29x and TI COFF2 targets (C28x F28P55x via TiCoffLoader)."
      },
      {
        "slug": "ti-nnc-scanner",
        "title": "ti-nnc-scanner",
        "summary": "No scanner could identify TI NNC inference artifacts in compiled firmware. TVM's tvmgen_* naming convention: tvmgen_default_run, tvmgen_default_inputs, tvmgen_default_outputs: had no detection path. Ablation would see these as unnamed functions with two pointer arguments and no useful pattern match."
      },
      {
        "slug": "ti-sdk-package-sweeping",
        "title": "TI SDK Package and Embedded MCU Sweeping",
        "summary": "Decode TI CC254x Enhanced 8051 firmware (BLE 4.0 SoC) using the MCS-51 ISA model and HiSilicon WS63/Hi3863 NearLink SoC firmware using the proprietary riscv31 ISA extensions: dispatching COFF, ARM, ARM64, and flat-ROM artifacts across SDK package directories: via modules/isa_8051.py and ablation/analyzers/hisi_rv32_ext.py."
      },
      {
        "slug": "ti-sweep",
        "title": "ti-sweep",
        "summary": "No sweep path for TI COFF2/AR archives. All prior sweeps assumed ELF input to BinaryContext. C28x .lib and .a files cl2000/tiarmclang output are COFF2 or AR-of-COFF2; lief.parse() returns None and capstone has no C28x support. The sweep routes these through TiCoffLoader + EcuC28xDecoder directly, bypassing the ELF path entirely."
      },
      {
        "slug": "timestamp-log-anomaly-checks",
        "title": "Timestamp/Log Anomaly Checks",
        "summary": "Detect Windows timestomping Modified timestamp predating Created timestamp in $MFT, identify emptied or deleted log files zero-byte EVTX files, missing Prefetch entries, detect Linux syslog and auth.log truncation, and identify forensic artifact manipulation patterns: via modules/forensics_enum.py detect_windows_forensic_artifacts()."
      },
      {
        "slug": "tls-certificate-and-protocol-probing",
        "title": "TLS Security Analysis",
        "summary": "Inspect TLS certificate chains, key strength, legacy protocol version support TLS 1.0/1.1, SSLv3, weak cipher suites RC4, 3DES, NULL, EXPORT, anonymous DH, and DH parameter properties: by directly establishing TLS connections and exchanging raw ClientHello records: via ablation/core/tls_analyzer.py and modules/tls_enum.py."
      },
      {
        "slug": "tls-enum",
        "title": "TLS Enumeration",
        "summary": "Manual TLS weakness identification per target. Checking TLS version support, weak ciphers, HSTS, HPKP, and certificate pinning required separate nmap/openssl invocations per check. This module consolidates all TLS/PKI probes into structured findings lists."
      },
      {
        "slug": "tls-policy-checks",
        "title": "TLS Policy Checks",
        "summary": "Probe TLS policy enforcement: HSTS header presence and max-age, HTTP→HTTPS redirect behavior, mTLS enforcement, HPKP/certificate pinning bypass surfaces, Certificate Transparency SCT presence, ACME challenge endpoint exposure, and zero-trust proxy SSL inspection bypass: via modules/tls_enum.py."
      },
      {
        "slug": "tls-session-downgrade-surfaces",
        "title": "TLS Session Downgrade Surfaces",
        "summary": "Detect TLS protocol downgrade weaknesses: absence of TLS_FALLBACK_SCSV protection RFC 7507, legacy version acceptance TLS 1.0/1.1, session ticket reuse enabling retroactive decryption, and TLS 1.3 0-RTT replay surfaces: by sending raw ClientHello records and probing session resumption behavior via modules/tls_enum.py."
      },
      {
        "slug": "tlv-chunk-alignment-checks",
        "title": "TLV/Chunk Alignment Checks",
        "summary": "Detect TLV/chunk parser implementations that advance the chunk pointer by the raw user-supplied length field without rounding up to the next 4-byte boundary: a parsing desynchronization vulnerability class that causes subsequent chunks to be parsed with padding bytes as their type/length fields: via modules/chunk_walker_validator.py."
      },
      {
        "slug": "toctou-scanner",
        "title": "TOCTOUScanner",
        "summary": "Detect access()-before-open() race conditions statically. The Linux access(2) manpage states: \"do not use access() in security-critical code.\" When access() and open() are called on the same path in the same function, there is a window between them where an attacker can replace the file with a symlink."
      },
      {
        "slug": "transitive-sink-wrapper-discovery",
        "title": "Input Validation & Call Wrappers",
        "summary": "Compute the transitive closure of passthrough wrappers around known exec sinks: finding all wrapper functions at any depth that propagate their argument to system/popen/execve, so that TaintTracker can use the expanded sink list to find injection paths hidden behind multi-level custom wrappers."
      },
      {
        "slug": "tricore-taint-tracker",
        "title": "Infineon TriCore Taint Analysis",
        "summary": "TriCoreTaintTracker analyzes Infineon TriCore TC1.6x functions with Capstone, EABI-aware register state, and explicit handling for calls, returns, loads, stores, arithmetic, and indirect targets. It is a taint-analysis capability; there is no TriCore BinaryLifter pseudo-C backend."
      },
      {
        "slug": "truncation-at-sink-scanner",
        "title": "TruncationAtSinkScanner",
        "summary": "Detect wide-to-narrow length truncation before allocation and I/O sinks. SignedLengthArgScanner catches signed/unsigned confusion. LengthUnderflow catches arithmetic underflow."
      },
      {
        "slug": "undocumented-ppc-opcodes",
        "title": "undocumented_ppc_opcodes - POWER ISA simulator opcode gap scanner",
        "summary": "IBM ships functional simulators (sim_ppc, systemsim) with text decode.map files that list. every opcode the hardware implements, including management-only instructions not documented in public IBM POWER ISA books."
      },
      {
        "slug": "unified-memory-architecture",
        "title": "Unified Memory Architecture",
        "summary": "GEM's Unified Memory Architecture (UMA) is a project-specific way of organizing reverse-engineering work. It unifies the GEM workspace, the real CLI/AI Agent, and the human investigator around one authoritative investigation state."
      },
      {
        "slug": "uninitialized-var-path-scanner",
        "title": "UninitializedVarPathScanner",
        "summary": "No Ablation tool detected uninitialized stack variables on error paths. The pattern is common in stripped firmware where cleanup epilogues are shared by multiple predecessors, some of which jump past the initialization. This is distinct from DeadSecurityCheckScanner (unreachable checks) and TruncationAtSinkScanner (narrowing at assignment)."
      },
      {
        "slug": "unknown-http-api-mapping",
        "title": "API Security Testing",
        "summary": "Autonomously reverse-engineer an unknown HTTP API from a base URL: detecting framework, harvesting OpenAPI specs, fuzzing paths and methods, probing injection surfaces path traversal, SQLi, SSTI, SSRF, XXE, prototype pollution, JWT attack surface alg=none, weak secret, kid injection, jku SSRF, BOLA/IDOR, GraphQL introspection, OAuth2/OIDC metadata, gRPC."
      },
      {
        "slug": "unnamed-arm64-library-call-classification",
        "title": "ARM32 Integer Overflow Detection",
        "summary": "Detect integer overflow vulnerabilities in ARM32 ELF binaries: finding MUL/UMULL/SMULL instructions whose operands are wire-controlled (traced to recv/read sources) and whose result flows into an allocation (malloc/calloc/realloc) without an intervening CMP-based upper-bound check: directly targeting heap size calculation overflows."
      },
      {
        "slug": "v850-rh850",
        "title": "Renesas V850 / RH850 Lifting & Taint Analysis",
        "summary": "Decode V850/RH850 instructions, produce structural pseudo-C through BinaryLifter, and trace taint using the V850 EABI. The implementation supports common V850 and RH850 instruction families rather than claiming complete coverage of every core extension."
      },
      {
        "slug": "vendor-sink-profiles",
        "title": "Vendor Sink Profiles",
        "summary": "Load vendor-specific sink registrations and known-safe exec patterns from YAML profiles in ablation/profiles/: extending SinkArgClassifier with firmware-specific wrapper functions for example Network Appliance's fadcsystem, Network Appliance's cpexec and known-safe patterns for example popen calls that always use a fixed unsetenv prefix without modifying the core classifier."
      },
      {
        "slug": "verified-ppc32-import-callers",
        "title": "PPC32 PLT Import Caller Tracing",
        "summary": "Find every call site that calls a named imported symbol in a PPC32 BE position-independent .so: using the PLT-thunk calling model LWZ rx,d(r30 + MTCTR + BCTR) and verifying each caller's active r30 against the expected implied_r30 for the target symbol, eliminating false positives where multiple compilation units share a thunk VA but route to different PLT slots depending on their r30."
      },
      {
        "slug": "verilog-semantic",
        "title": "VerilogSemantic",
        "summary": "Extract protocol constants, FSM state encodings, and signal names from Verilog and VHDL source trees without a full grammar parser."
      },
      {
        "slug": "versal-pdi",
        "title": "VersalPdi",
        "summary": "Versal PDI is the primary firmware delivery format for Xilinx Versal ACAP. Versal devices such as VC1902 and VCK5000 package programmable images as PDIs, including the PL bitstream, PLM bootloader, AI Engine CDO, and NoC configuration."
      },
      {
        "slug": "version-aware-scan-caching",
        "title": "Version-Aware Scan Caching",
        "summary": "Persist scanner results as JSON-serializable dicts with automatic invalidation when the scanner source code or the target binary changes: returning cached results in under 1ms on repeated runs while detecting stale cache entries from code updates or binary replacements."
      },
      {
        "slug": "version-delta-finetune",
        "title": "Version Delta Fine-Tune",
        "summary": "Self-supervised fine-tuning of the MiniLM-L6-v2 embedding model using structural Jaccard similarity to generate ground-truth homolog pairs across firmware versions. Fixes the model collapse problem where opcode n-gram descriptions cluster identically regardless of function size changes."
      },
      {
        "slug": "version-linked-web-checks",
        "title": "Version-Linked Web Checks",
        "summary": "Identify applicable CVEs based on the detected nginx server version: extracting the version from Server headers, error pages, and stub_status endpoints, then mapping it to known historical vulnerabilities."
      },
      {
        "slug": "video-container",
        "title": "VideoContainerAnalyzer",
        "summary": "Video files as dropper delivery vectors were not analyzed. Polyglot files embedding ELF, PE, Mach-O, or archive payloads inside MP4/MKV/AVI containers bypass naive file-type checks. No automated detector existed in the Ablation pipeline."
      },
      {
        "slug": "video-container-forensics",
        "title": "Video Container Forensics",
        "summary": "Detect appended payloads, embedded binary content in metadata atoms, malformed box structures, DRM-encrypted tracks, and entropy anomalies in MP4/MOV (ISOBMFF), MKV/WebM (EBML), and AVI (RIFF) video containers: without full video decoding: via modules/video_container.py."
      },
      {
        "slug": "vmx-altivec-density-ranking",
        "title": "VMX/AltiVec Density Ranking",
        "summary": "Identify PowerPC64/PPC32 functions with high concentrations of VMX (AltiVec) vector instructions: labeling them as vector_math without requiring string cross-references, by counting primary-opcode-4 instructions (byte[0] ∈ {0x10-0x13}) in word-aligned big-endian code."
      },
      {
        "slug": "voice-abuse-indicators",
        "title": "Voice Abuse Indicators",
        "summary": "Detect telephony denial-of-service susceptibility, call eavesdropping surfaces, SIP authentication bypass conditions, and SRTP/RTCP cleartext exposure: each via a dedicated probe function that targets a specific VoIP abuse class: via modules/sip_enum.py."
      },
      {
        "slug": "voip-protocol-and-covert-channels",
        "title": "VoIP Protocol Inspection and Covert Channels",
        "summary": "Probe DTMF extraction surfaces, detect RTP and SIP covert channels, assess H.323/SCCP/MGCP legacy telephony protocol exposure, enumerate WebRTC infrastructure attack surface, and bypass Network Appliance ASA SIP Application Layer Gateway (ALG) fixup inspection: covering nine standalone probe functions from sip_enum.py."
      },
      {
        "slug": "volatile-and-linux-artifact-triage",
        "title": "Volatile and Linux Artifact Triage",
        "summary": "Capture volatile host state running processes, network connections, kernel modules, open file descriptors before it changes, enumerate Linux filesystem persistence artifacts cron jobs, systemd unit overrides, LD_PRELOAD entries, SSH authorized_keys, and detect ELF runtime injection techniques: providing a complete pre-analysis snapshot for Linux incident response: via modules/forensics_enum.py and modules/process_enum.py."
      },
      {
        "slug": "vtable-dispatch-mapper",
        "title": "VtableDispatchMapper",
        "summary": "In stripped C++ firmware, BinaryContext.call_edges only captures static CALL rel32 edges. Virtual method calls compile to call *[reg+offset] - no static target. A function like CheckHip can have zero entries in call_edges even though it is the hot path for every HIP check, because the real callers dispatch through a vtable pointer at runtime."
      },
      {
        "slug": "vtable-x86-64",
        "title": "x86-64 Vtable Analysis",
        "summary": "Static C++ vtable reconstruction and dispatch reachability analysis for x86-64 shared libraries ET_DYN ELF. Solves the \"all vtable entries are zero in the file\" problem that makes vtable analysis impossible with naive file-level inspection."
      },
      {
        "slug": "vuln-scanners",
        "title": "Vulnerability Scanners",
        "summary": "Targeted scanners for specific vulnerability classes in x86-64 ELF binaries. Both scanners accept either a binary path or an existing BinaryContext. Reuse the context when running multiple scanners on the same binary."
      },
      {
        "slug": "vxlan-dcnm-exposure",
        "title": "VXLAN/DCNM Exposure",
        "summary": "Probe Network Appliance DCNM Data Center Network Manager and VXLAN VTEP infrastructure: identifying unauthenticated version disclosure at DCNM REST endpoints, VTEP neighbor discovery via BGP EVPN, and firmware/license detail extraction: via modules/nxos_enum.py probe_dcnm() and probe_vxlan_vteps()."
      },
      {
        "slug": "vxworks-archive-scanner",
        "title": "VxWorksArchiveScanner",
        "summary": "Scan VxWorks static archives for frame-overflow patterns without extracting object files manually. VxWorks network stack components such as libwmNet.a and libNetBuf.a are distributed as GNU ar archives."
      },
      {
        "slug": "wcode-parser",
        "title": "WCodeParser",
        "summary": "Three numbered gaps in the IBM XLC RE workflow motivated this module: No W-Code record decoder. WcB_Lookup_Bif in xlCentry 16.1.1.3 parses W-Code binary records using lwbrx/lhbrx byte-reversed loads, confirming on-disk big-endian encoding. No Ablation tool handled this format."
      },
      {
        "slug": "weak-prng-at-security-sink-scanner",
        "title": "WeakPRNGAtSecuritySinkScanner",
        "summary": "Detect weak PRNG use in security-sensitive call paths. TaintTracker follows user input to exec sinks. No prior module checked whether random number output from a weak PRNG feeds session ID generation, token creation, or cryptographic nonce derivation."
      },
      {
        "slug": "web-path-enumeration",
        "title": "Flatui HTTP Method Decoding",
        "summary": "Decode flatui framework HTTP method integer IDs to HTTP verb sets: scanning route registration areas for known-operation routes, probing RouterHandler vtable method-string comparison code, and falling back to a built-in calibration table derived from Appliance Fleet Manager 8.0.0 analysis: enabling PreAuthRouteAuditor to correctly identify GET-only vs write-capable pre-auth routes."
      },
      {
        "slug": "win16-le-vxd-sweep",
        "title": "win16-le-vxd-sweep",
        "summary": "sweeps/win16_le_vxd_sweep.py. No LE binary could be loaded. The LE Linear Executable format, used by every Windows 3.x VxD, was invisible to Ablation. LIEF rejects it wrong magic. pe_sweep.py reads MZ then checks for PE\\x00\\x00; LE files have LE instead and are silently skipped."
      },
      {
        "slug": "win16-mz-dos-sweep",
        "title": "win16-mz-dos-sweep",
        "summary": "sweeps/win16_mz_dos_sweep.py. No 16-bit real-mode MS-DOS executable could be loaded. MZ Mark Zbikowski is the original DOS executable format used by all real-mode DOS programs. Before this module, any binary with a two-byte MZ magic was opaque to Ablation: no header parser, no function-start recovery, no disassembly pipeline."
      },
      {
        "slug": "win16-ne-sweep",
        "title": "win16-ne-sweep",
        "summary": "sweeps/win16_ne_sweep.py. No Win16 NE binary could be loaded. LIEF does not support the NE New Executable format used by Windows 3.x.EXE and.DLL files. Without a loader, the 16-bit TCP/IP stack, FTP clients, Winsock layer, and all WfW 3.11 networking binaries were invisible to every sweep."
      },
      {
        "slug": "window-analyzer",
        "title": "WindowAnalyzer",
        "summary": "Disassembles a configurable byte window centered on any virtual address and annotates each instruction with its PLT call target and .rodata string reference. One call returns a formatted text block that an LLM can pattern-match in a single pass."
      },
      {
        "slug": "window-analyzer-alignment",
        "title": "WindowAnalyzer alignment methods",
        "summary": "Backward scanning from an arbitrary call site VA produces misaligned instruction decode in stripped binaries. The dump() method starts disassembly from whatever VA the caller provides. If that VA does not land on an instruction boundary, capstone decodes garbage for the first several instructions and the context before the CALL is unreadable."
      },
      {
        "slug": "windows-16-bit-ne",
        "title": "Windows 16-bit NE Analysis",
        "summary": "Parse Windows 16-bit New Executable (NE) binaries: resolving per-segment relocation records to import names from KERNEL, USER, GDI, and SHELL ordinal tables, and sweep CODE segments with Capstone CS_MODE_16 and the full semantic model, via sweeps/win16_ne_sweep.py."
      },
      {
        "slug": "windows-artifact-discovery",
        "title": "Forensics & Malware Analysis",
        "summary": "Scan the Windows filesystem for $MFT timeline anomalies, LNK file targets recent documents, persistence shortcuts, Prefetch execution records, EVTX log gaps, mutex name artifacts from known malware families, and clipboard monitor patterns: providing a host-activity timeline from a mounted Windows volume: via modules/forensics_enum.py."
      },
      {
        "slug": "windows-enum",
        "title": "WindowsEnumerator",
        "summary": "Live Windows enumeration was session-scripted. COM hijack candidates, RPC endpoints, ETW sessions, named pipes, and UAC/Credential Guard status each required separate reg.exe queries or PowerShell one-liners per session. WindowsEnumerator wraps all nine sections into one enumerate_all() call with structured output."
      },
      {
        "slug": "windows-escalation-indicators",
        "title": "SEH Chain Analysis",
        "summary": "Analyze Structured Exception Handler (SEH) chains in x86 (32-bit) Windows PE binaries: detecting missing SafeSEH protection, unregistered exception handler VAs, and EXCEPTION_CONTINUE_EXECUTION returns that enable SEH-based stack control-flow hijacking."
      },
      {
        "slug": "windows-le-vxd",
        "title": "Windows LE/VxD Analysis",
        "summary": "Parse Windows 3.x Linear Executable (LE) Virtual Device Driver binaries: resolving VMM service calls via INT 0x20 + DWORD service ID, identifying entry-point functions from the Device Descriptor Block (DDB), and sweeping ring-0 code with a specialized vulnerability query set ring-0 overflow, ring-0 format string: via sweeps/win16_le_vxd_sweep.py."
      },
      {
        "slug": "windows-live-enumeration",
        "title": "Windows Live Enumeration",
        "summary": "Enumerate COM hijacking candidates HKCU vs. HKLM CLSID delta, active RPC endpoints, ETW session consumers, named pipe surfaces, service DLL hijacking paths, autoruns, token privileges, and system security feature status CFG, DEP, ASLR policies: providing a complete Windows live-system attack surface map: via modules/windows_enum.py WindowsEnumerator."
      },
      {
        "slug": "windows-pe",
        "title": "Windows Binary Analysis",
        "summary": "Seven security analyzers in one pass over a Windows PE binary. Covers CFG, SafeSEH, ETW, RPC, COM, kernel pool overflows, and BYOVD capabilities."
      },
      {
        "slug": "windows-pool-taint-tracker",
        "title": "WindowsPoolTaintTracker",
        "summary": "No kernel pool allocation tracking. ExAllocatePool* is the Windows kernel heap. A driver that allocates a pool buffer and then copies user-supplied data into it using RtlCopyMemory is the template for a kernel pool overflow. Before this module, Ablation's HeapVulnScanner tracked malloc/calloc on userland ELF binaries."
      },
      {
        "slug": "workflow-document",
        "title": "WorkflowDocument",
        "summary": "SESSION.md is human-maintained flat markdown with no schema validation on stage. outputs. A finding_confirmation missing byte_proof is not caught until FORGE runs on the RE module, at which point the finding may already be registered."
      },
      {
        "slug": "x86",
        "title": "x86 Decompilation & Taint Analysis",
        "summary": "Analyze x86-64 functions with two complementary paths: BinaryLifter produces pseudo-C, while TaintTracker traces attacker-influenced registers to security-sensitive calls. x86-32 structural lifting is also available; the taint tracker documented here is x86-64-only."
      },
      {
        "slug": "x86-32-taint-tracker",
        "title": "X86_32TaintTracker",
        "summary": "Intraprocedural taint analysis for stripped i386 ELF binaries 32-bit x86, SysV ABI, and CDECL32 calling convention. Traces network-sourced data from read/recv/fgets/getenv sources to command-execution sinks system, popen, execv, execvp and memory-corruption sinks strcpy, sprintf, snprintf, memcpy."
      },
      {
        "slug": "x86-64-relocation-based-vtables",
        "title": "x86-64 Virtual Dispatch Slot Analysis",
        "summary": "Find every CALL [reg+disp] indirect dispatch site in x86-64 ELF .text: determining which virtual function slots are actually dispatched (live) versus never called (dead) in the binary: covering all standard x86-64 indirect call encodings including REX.B-extended registers (r8-r15) and disp8/disp32 forms."
      },
      {
        "slug": "xcoff-executable-analyzer",
        "title": "XCOFFExecutableAnalyzer",
        "summary": "Provide a consistent analyzer interface for XCOFF32/64 binaries. xcoff_parser.parse() returns an XcoffBinary dataclass. Session scripts repeatedly extracted exports, imports, and function starts from the raw dataclass, duplicating the same boilerplate in every AIX analysis script."
      },
      {
        "slug": "xcoff-loader-symbols",
        "title": "xcoff_loader_symbols",
        "summary": "Parse XCOFF loader symbols without a full xcoff_parser.parse() call. xcoff_parser.parse() loads the entire binary, resolves function descriptors from .data, and merges the main symtab. For a quick \"what VA does this export map to\" check during a session, the overhead is unnecessary."
      },
      {
        "slug": "xcoff-parser",
        "title": "XcoffParser",
        "summary": "Parse XCOFF32/XCOFF64 binaries. LIEF returns None for XCOFF inputs. Calling BinaryContext.load_or_build() on any AIX binary produced a default x86_64 context with no sections, no symbols, and no function starts. Every AIX analysis session was silently broken before this module."
      },
      {
        "slug": "xcoff-symtab-parser",
        "title": "XcoffSymtabParser",
        "summary": "Parse the XCOFF32 or XCOFF64 .symtab section and populate BinaryContext with function names: bridging the gap where BinaryContext relies on .loader but many AIX firmware binaries have none."
      },
      {
        "slug": "xcoff32-call-scanner",
        "title": "XCOFF32CallScanner: stride BL call-site scanner for XCOFF32 PPC32 BE",
        "summary": "Capstone linear scan failure: Capstone cs.disasm() stops at any embedded trap instruction or NULL-word function table in .text. For yppasswd (AIX 4.3.3 ML11, 15226 bytes), Capstone returned 43 of 2658 instructions; the embedded tweq r1,r1 + NULL-word function table at 0x100001ac was the root cause. All callers-of() results from that session were wrong."
      },
      {
        "slug": "xcoff32-decompiler",
        "title": "AIX XCOFF32 Decompilation",
        "summary": "Xcoff32Decompiler converts AIX PPC32 big-endian XCOFF functions to C-like pseudocode. It understands function descriptors, TOC-relative data references, imports, glue call sequences, and names recovered from an XCOFF-aware BinaryContext."
      },
      {
        "slug": "xilinx-bitfile",
        "title": "XilinxBitfile",
        "summary": "Parse a Xilinx .bit file header and optionally extract embedded strings or the silicon IDCODE from an uncompressed bitstream, without loading a BinaryContext."
      },
      {
        "slug": "xilinx-frame-decoder",
        "title": "XilinxFrameDecoder",
        "summary": "Decode Xilinx Type1/Type2 configuration packets from uncompressed bitstreams. Compare configuration frame data across firmware versions."
      },
      {
        "slug": "xilinx-npi-hex",
        "title": "XilinxNpiHex",
        "summary": "A Vivado XSA hardware handoff can contain the same configuration in two forms: a packaged binary PDI and text-based RNPI or RCDO build inputs. The text files look like hexadecimal dumps, but they are not Intel HEX and have no addresses or per-record checksums. They contain seven metadata lines followed by one 32-bit hexadecimal word per line."
      },
      {
        "slug": "xilinx-wdb",
        "title": "Streaming Xilinx WDB Event Recovery",
        "summary": "xilinx_wdb.py decodes Xilinx WDB 01 waveform containers through a bounded memory map and streaming event iterator. It supports the older two-section RTTI/WDB.Event layout found in the 2017 Endeavour archive and event-only decoding of the newer three-section layout."
      },
      {
        "slug": "yara-generator",
        "title": "YARA Rule Generation",
        "summary": "Generate deployment-ready YARA detection rules from Ablation scan findings. Inputs are PE scan findings dicts, raw IOC string lists, or one of eight built-in malware-category templates. All paths produce a YARARule object with calibrated condition logic and ATT&CK technique metadata."
      },
      {
        "slug": "yara-json-sarif-export",
        "title": "Finding Export & Reporting",
        "summary": "Ablation produces three output formats from the same confirmed findings or sweep results. YARARule generates pattern-matching detection rules that replay against new firmware. SARIF 2.1.0 exports results directly to GitHub Code Scanning and VS Code. Flat JSON covers programmatic consumption and dashboards."
      },
      {
        "slug": "zynqmp-boot-image",
        "title": "ZynqMpBootImage",
        "summary": "Strict, dependency-free parsing and raw partition extraction for Xilinx Zynq UltraScale+ MPSoC BOOT.BIN containers. ZynqMP boot images often contain PMU firmware, an FSBL, a PL bitstream, ARM Trusted Firmware, a device tree, and U-Boot. These are stored as raw load sections rather than necessarily retaining their original ELF wrappers."
      }
    ]
  },
  "PIPELINE": {
    "mods": {
      "binary_context": {
        "path": "ablation/analyzers/binary_context.py",
        "levels": [
          0,
          1,
          2
        ],
        "desc": "Central binary analysis context. Arch detection from byte frequency, ELF section layout, string extraction (all printable ASCII ≥ 8 chars with VAs), rodata boundary detection, MMIO clustering via LUI opcode scan. Entry point for all analysis passes. Results cached at ~/.ablation/cache/.",
        "api": "ctx = BinaryContext.load_or_build(path)\nctx.summary() · ctx.names_table()\nctx.callers_of(va) · ctx.strings_in_func(va)"
      },
      "firmware_container": {
        "path": "ablation/analyzers/firmware_container.py",
        "levels": [
          0
        ],
        "desc": "Partitioned firmware image parser. Reads container magic, version, vendor/product strings, and a variable-length partition table. Each partition: name, offset, size, flash_addr, payload_type (gzip/xz/ext2/elf/cpio/unknown). Handles arbitrary vendor container layouts.",
        "api": "fc = FirmwareContainer.from_path(fw)\nfc.dump_partitions()\nfc.extract(\"partition-name\", out_path)"
      },
      "entropy_mapper": {
        "path": "ablation/analyzers/entropy_mapper.py",
        "levels": [
          0,
          2
        ],
        "desc": "Shannon entropy mapper. Slides a window over the binary and computes per-region entropy. ~7.9 bits/byte = encrypted or compressed  -  decompress first. Low entropy = candidate code/data. Used at L0 for unknown format detection and at L2 to separate code from compressed blobs.",
        "api": "EntropyMapper.scan().high_entropy"
      },
      "fortios_firmware_extractor": {
        "path": "ablation/analyzers/fortios_firmware_extractor.py",
        "levels": [
          0
        ],
        "desc": "FortiOS hardware appliance firmware extractor. Decrypts using a 64-byte XOR key with NAND 0xFF assumption (FortiWiFi/FortiGate). For x86-64 sparse images pass plaintext_assumption=0x00.",
        "api": "FortiOSHardwareExtractor.from_path(fw).extract_to(outdir)"
      },
      "func_profiler": {
        "path": "ablation/analyzers/func_profiler.py",
        "levels": [
          3
        ],
        "desc": "Function profiler. Runs the prologue scanner across the code VA range: RISC-V addi sp,sp,-N; ARM push {fp,lr}; x86 push rbp. Classifies each hit as frame (stack-allocating) or leaf (no sp adjustment). Call frequency from JAL/BL target scan. Reports estimated function size.",
        "api": "FuncProfiler.from_context(ctx).profile(va).fmt()\nprofile.sink_calls · profile.frame · profile.call_count"
      },
      "func_id_db": {
        "path": "ablation/analyzers/func_id_db.py",
        "levels": [
          3,
          3.5
        ],
        "desc": "SQLite-backed function identity database (~/.ablation/function_names.json). Stores confirmed function records: byte-pattern signatures (exact or fuzzy with wildcard bytes), call-graph neighborhoods, struct field offsets, string xrefs. Four match strategies: sig, call-graph, struct offset, string xref.",
        "api": "# Populated by corpus_builder; queried by SemanticSearcher\nctx.set_name(va, \"func_name\", source=\"confirmed\")"
      },
      "corpus_builder": {
        "path": "ablation/analyzers/corpus_builder.py",
        "levels": [
          3,
          3.5
        ],
        "desc": "Bootstraps func_id.db for cold targets. Discovers functions via eh_frame FDE entries, infers roles from callee PLT names, extracts string xrefs from RIP-relative LEA. Writes ANGR_INFERRED rows. Bare-metal stripped ELFs with no PLT/eh_frame cannot be bootstrapped  -  cold target skips L3.5.",
        "api": "CorpusBuilder.build(ctx)\n# or: build_fortios_corpus(ctx)"
      },
      "semantic_search": {
        "path": "ablation/analyzers/semantic_search.py",
        "levels": [
          3.5
        ],
        "sem": true,
        "desc": "Encodes function assembly using all-mpnet-base-v2. BinFuse normalization maps all architectures to 11 semantic categories (DATA_TRANSFER_OP, ARITHMETIC_OP, BRANCH_OP, etc.) so x86 mov and ARM64 ldr embed identically. Markov transitions over categories capture behavioral structure. BinDeep operand normalization adds MEM[REG], MEM[REG+IMM] patterns. Query top-K similar functions from confirmed corpus.",
        "api": "ss = SemanticSearcher(xg=XRefGraph.from_path(path).build())\nss.build_corpus() # ~35s, 19k functions\nss.query(\"buffer overflow in packet parser\", top_k=10)"
      },
      "rag_retriever": {
        "path": "ablation/analyzers/llm_analyst/rag_retriever.py",
        "levels": [
          3.5,
          5
        ],
        "sem": true,
        "desc": "RAG retriever for the LLM analyst pipeline. Augments SQL callee-overlap queries from func_id_db with vector similarity scores from SemanticSearcher. Provides ranked function candidates to function_namer and vuln_hypothesis tasks.",
        "api": "# Used internally by LlmAnalyst pipeline"
      },
      "version_delta": {
        "path": "ablation/analyzers/version_delta.py",
        "levels": [
          3.5
        ],
        "sem": true,
        "desc": "Cross-version function matching. Uses semantic embeddings to identify which functions changed between firmware versions, which were added, and which are identical. Drives patch-diff analysis: confirm which CVE fixes landed in which builds.",
        "api": "VersionTracker.find_homolog(va_v1, ctx_v2)"
      },
      "sax_index": {
        "path": "ablation/analyzers/sax_index.py",
        "levels": [
          3.5
        ],
        "sem": true,
        "desc": "Approximate nearest-neighbor over function opcode sequences using Symbolic Aggregate approXimation. Faster than full embedding for large corpora (100k+ functions). Used as pre-filter before all-mpnet-base-v2 scoring.",
        "api": "SAXIndex  -  used internally by SemanticSearcher"
      },
      "llm_analyst": {
        "path": "ablation/analyzers/llm_analyst/",
        "levels": [
          3.5,
          5
        ],
        "sem": true,
        "desc": "LLM-powered analysis sub-package. FunctionNamer: ReAct loop to auto-name stripped functions. VulnHypothesis: generates vulnerability hypotheses from call graph + taint context. Backed by rag_retriever for semantic context.",
        "api": "LlmAnalyst.FunctionNamer(ctx).run(va)"
      },
      "cfg_builder": {
        "path": "ablation/analyzers/cfg_builder.py",
        "levels": [
          4
        ],
        "desc": "Arch-agnostic control flow graph builder. Dispatches to arch-specific builders. Builds basic block graphs and call graphs from decoded instruction streams. Handles split functions, tail calls, indirect branches with best-effort resolution.",
        "api": "# Dispatches to cfg_riscv, cfg_arm64, etc."
      },
      "cfg_riscv": {
        "path": "ablation/analyzers/cfg_riscv.py",
        "levels": [
          4
        ],
        "desc": "RISC-V CFG builder. Decodes JAL/C.JAL direct calls and JALR indirect calls. For JALR via register (vendor dispatch pattern), records the site as an unresolved indirect edge. Handles compressed instruction mixed streams.",
        "api": "# Called by cfg_builder for RISC-V targets"
      },
      "xref_graph": {
        "path": "ablation/analyzers/xref_graph.py",
        "levels": [
          4
        ],
        "desc": "Cross-reference graph. Tracks function-to-function call edges, string xrefs (which function emits a given log string), and MMIO address references. The string xref graph powers Level 1 anchor discovery  -  bridging a known string VA directly to its containing function.",
        "api": "XRefGraph.from_path(path).build()\nxg.callers_of(va) · xg.funcs_referencing_string(string_va)"
      },
      "callsite_tracer": {
        "path": "ablation/analyzers/callsite_tracer.py",
        "levels": [
          4,
          5
        ],
        "desc": "Traces call sites back from a target function to find all paths that reach it and the argument values at each call site. Identifies which code paths pass attacker-controlled data to a vulnerable function.",
        "api": "# Used by TaintTracker and manual analysis"
      },
      "lib_graph": {
        "path": "ablation/analyzers/lib_graph.py",
        "levels": [
          4
        ],
        "desc": "Cross-library call graph across an entire rootfs. callers_of(sym) finds all callers across .so boundaries. defined_in(sym) locates which library exports a symbol. call_chain(binary, sym) traces the full chain.",
        "api": "LibGraph.from_dir(\"/path/rootfs/lib/\")\nlg.callers_of(\"strcpy\") · lg.defined_in(\"SSL_connect\")"
      },
      "ipreg_annotator": {
        "path": "ablation/analyzers/ipreg_annotator.py",
        "levels": [
          4,
          5
        ],
        "desc": "Interprocedural register annotator. Traces an argument value across multiple library hops (up to max_hops=3). Used when TaintTracker hits a PLT boundary and argument tracking must continue into the called library.",
        "api": "IPRegAnnotator.annotate_chain(entry_va, max_hops=3)\nchain.sink_report(SINKS)"
      },
      "dtw_matcher": {
        "path": "ablation/analyzers/dtw_matcher.py",
        "levels": [
          3.5,
          4
        ],
        "desc": "Dynamic time warping function matcher. Compares instruction sequences across versions. Verdicts: same_era (≥0.85 similarity), patched (0.45–0.85), rewritten (0.20–0.45). Answers \"is this the same function as in v7.4?\"",
        "api": "DTWMatcher.score_functions(va_a, va_b)\n# .score >= 0.85 → same_era"
      },
      "matrix_profile_diff": {
        "path": "ablation/analyzers/matrix_profile_diff.py",
        "levels": [
          4
        ],
        "desc": "Matrix profile-based function diff. Finds the exact instruction subsequences that changed between two versions of the same function. Use discord_threshold=0.5 for categorical sequences.",
        "api": "MatrixProfileDiff.diff_functions(va_v1, va_v2)"
      },
      "disasm_engine": {
        "path": "ablation/analyzers/disasm_engine.py",
        "levels": [
          5
        ],
        "desc": "Arch-agnostic disassembly engine entry point. Supports: mips32, mips64, ppc32, ppc64, arc, riscv32, riscv64, v850. Arch decoders: NanoMIPSDecoder, ARCDecoder, V850Decoder follow decode_frames(data, base_addr).",
        "api": "DisasmEngine(arch=\"riscv32\").decode_frames(data, base_va)"
      },
      "window_analyzer": {
        "path": "ablation/analyzers/window_analyzer.py",
        "levels": [
          5
        ],
        "desc": "Manual disassembly window. Use ONLY when TaintTracker has no configured sink for the target function  -  last resort. dump_text() disassembles a window around a VA. calls_in_window() extracts call targets.",
        "api": "WindowAnalyzer.dump_text(va, window=1536)\nWindowAnalyzer.calls_in_window(va, window=512)"
      },
      "hisi_rv32_ext": {
        "path": "ablation/analyzers/hisi_rv32_ext.py",
        "levels": [
          5
        ],
        "risc": true,
        "desc": "Example of ablation's vendor ISA extension pattern. A vendor RISC-V SoC uses opcode 0x7b (RISC-V custom-3 encoding space); standard Capstone emits misaligned 2-byte pairs, cascading all subsequent instruction decoding. This decoder sizes custom-3 as 4 bytes using R-type field layout. Pass as ext_decoder= kwarg to any RISC-V analysis module. Template for adding support for any new vendor ISA extension.",
        "api": "RISCV32TaintTracker.from_path(elf,\n ext_decoder=HiSiliconRV32ExtDecoder)"
      },
      "analysis_riscv": {
        "path": "ablation/analyzers/analysis_riscv.py",
        "levels": [
          4,
          5,
          6
        ],
        "desc": "RISC-V analysis orchestrator. Coordinates: prologue scanning, string anchoring, call graph construction, branch trace, taint setup. Handles rv32 and rv64, with and without compressed instruction extension.",
        "api": "# Called internally for RISC-V targets"
      },
      "insn_riscv": {
        "path": "ablation/analyzers/insn_riscv.py",
        "levels": [
          5
        ],
        "desc": "RISC-V instruction-level helpers. Compressed instruction detection and sizing, branch/jump offset decoding (JAL 21-bit, BRANCH 13-bit, C.JAL 11-bit), register name normalization, prologue pattern matching.",
        "api": "# Used internally by RISC-V analysis passes"
      },
      "binary_lifter": {
        "path": "ablation/analyzers/binary_lifter.py",
        "levels": [
          5
        ],
        "desc": "Lifts ARM64 functions to pseudo-C IR with NativeVal register state tracking. .with_taint(findings) annotates tainted registers inline in the output. from_context(ctx) inherits confirmed PLT names. The decompiler for stripped native code.",
        "api": "BinaryLifter.from_path(elf).lift_function(va)\nBinaryLifter.from_context(ctx).lift_function(va).with_taint(findings)"
      },
      "dex_disasm": {
        "path": "ablation/analyzers/dex_disasm.py",
        "levels": [
          5
        ],
        "desc": "Android DEX bytecode disassembler to smali. Covers all 17 DEX instruction formats. Resolves method/field/type/string refs from DEX flat tables. Full class: disasm_class().",
        "api": "DEXDisasm(dex).disasm_method(\"Lcom/foo/Bar;\", \"methodName\")\nDEXDisasm(dex).disasm_class(\"Lcom/foo/Bar;\")"
      },
      "dex_lifter": {
        "path": "ablation/analyzers/dex_lifter.py",
        "levels": [
          5
        ],
        "desc": "Lifts Android DEX bytecode to readable pseudo-Java. Handles field access (dot notation), invoke-* as typed method calls, const-string inline, new-instance, if-*/if-*z as labelled conditionals, goto/back-edges, arithmetic, array access. Type inference propagates through move-result, iget/sget, check-cast.",
        "api": "DEXLifter(dex).lift_method(\"Lcom/foo/Bar;\", \"methodName\")\nDEXLifter(dex).lift_class(\"Lcom/foo/Bar;\")"
      },
      "vtable_resolver": {
        "path": "ablation/analyzers/vtable_resolver.py",
        "levels": [
          5
        ],
        "desc": "C++ vtable resolver for ARM64 and x86-64. ARM64: extract_vtable_regions() + resolve_blr_sites(). x86-64: ELFVtableReconstructor.from_path(elf).reconstruct_class(\"ClassName\") via type-8+type-1 reloc scan. VtableDispatchScanner.scan() finds dead vtable methods.",
        "api": "extract_vtable_regions(elf)\nresolve_blr_sites(elf, vtable_regions)"
      },
      "go_binary_re": {
        "path": "ablation/analyzers/go_binary_re.py",
        "levels": [
          5
        ],
        "desc": "Go binary RE support. parse_pclntab() enumerates all functions from the Go runtime's PC-line table (works on stripped binaries). GoSubprocessScanner.scan() finds subprocess/exec injection sites.",
        "api": "GoBinaryRE.parse_pclntab()\nGoSubprocessScanner.scan()"
      },
      "kernel_driver_analyzer": {
        "path": "ablation/analyzers/kernel_driver_analyzer.py",
        "levels": [
          5
        ],
        "desc": "Windows kernel .sys driver analyzer. Reports: IOCTL codes (decoded via CTL_CODE), dangerous patterns, signing status. decode_ioctl_code(val).is_neither() = raw user pointer, no kernel buffer copy  -  trace InputBufferLength via TaintTracker.",
        "api": "KernelDriverAnalyzer.from_path(path).analyze()\ndecode_ioctl_code(0x00220004)"
      },
      "engine_pattern_library": {
        "path": "ablation/analyzers/engine_pattern_library.py",
        "levels": [
          5
        ],
        "desc": "Labels stripped game binary functions as engine code: UE4, id Tech, Unity, Source2, CryEngine. 3-pass: string_marker → string_pattern → semantic. Reports % of binary that is engine vs. custom. The unlabeled remainder is the human RE target. Flywheel: ingest_from_findings() turns confirmed hits into new EngineSignatures.",
        "api": "EnginePatternLibrary.default().label_binary(ctx, xg)\n.strip_report(labels, total_funcs)"
      },
      "vmx_density_scanner": {
        "path": "ablation/analyzers/ppc64_vmx_density.py",
        "levels": [
          5
        ],
        "desc": "PPC64 Cell PPU function labeler by VMX instruction density. Identifies math/physics/renderer functions. Labels: vector_heavy(≥30%), vector_math(≥15%), vector_light(≥5%), vector_trace(any). O(N log F) numpy path.",
        "api": "VMXDensityScanner.from_context(ctx).scan(threshold=5)"
      },
      "ppc64_dynds_classifier": {
        "path": "ablation/analyzers/ppc64_dynds_classifier.py",
        "levels": [
          5
        ],
        "desc": "PPC64 dynamic data structure classifier. Patterns: bst_traversal, ctree_traversal, bll_traversal, coroutine_iter, bll_append. Use after EnginePatternLibrary to label AI/physics/entity-list traversal functions that lack string xrefs.",
        "api": "DynDSClassifier.from_context(ctx).classify()"
      },
      "spu_disassembler": {
        "path": "ablation/analyzers/spu_disassembler.py",
        "levels": [
          5
        ],
        "desc": "Cell SPU ELF disassembler for PS3 co-processor analysis. dump_spu_elf() disassembles the SPU text section. frequency_report() gives opcode frequency for gap analysis.",
        "api": "SPUDisassembler.dump_spu_elf(path, start_va, limit)\nSPUDisassembler.frequency_report(text, base)"
      },
      "taint_tracker_x86": {
        "path": "ablation/analyzers/taint_tracker_x86.py",
        "levels": [
          6
        ],
        "desc": "x86-64 taint tracker. Propagates taint through x86-64 instruction semantics. Custom sinks via custom_sinks={\"sink_name\": [arg_indices]}. Three modes: run_on_function(va), run_interprocedural(), run_on_function_seeded(va, seed_arg_indices=[1]).",
        "api": "TaintTracker(path, xref=xg,\n custom_sinks={\"vuln_func\": [0]})\n.run_interprocedural()"
      },
      "taint_tracker_arm32": {
        "path": "ablation/analyzers/taint_tracker_arm32.py",
        "levels": [
          6
        ],
        "desc": "ARM32 taint tracker. Thumb binary support: ARM32TaintTracker(path, thumb=True). Standard ARM: ARM32TaintTracker.from_path(elf). Handles APCS calling convention.",
        "api": "ARM32TaintTracker.from_path(elf).run_interprocedural()\n# Thumb: ARM32TaintTracker(path, thumb=True)"
      },
      "taint_tracker_arm64": {
        "path": "ablation/analyzers/taint_tracker_arm64.py",
        "levels": [
          6
        ],
        "desc": "ARM64 taint tracker. from_path_full(elf) for stripped binaries  -  injects eh_frame function starts + PLT stub VAs before analysis. from_path(elf) only when binary has symbols. from_context(ctx) inherits confirmed names. Primary tracker for stripped ARM64 embedded Linux and bare-metal targets.",
        "api": "ARM64TaintTracker.from_path_full(elf).run_interprocedural()\n# with symbols: ARM64TaintTracker.from_path(elf)"
      },
      "taint_tracker_mips32": {
        "path": "ablation/analyzers/taint_tracker_mips32.py",
        "levels": [
          6
        ],
        "desc": "MIPS32 taint tracker. endian parameter: big for RouterOS/Cisco, little for embedded CPE devices. O32 ABI calling convention.",
        "api": "MIPS32TaintTracker.from_path(elf, endian='big').run_interprocedural()"
      },
      "taint_tracker_mips64": {
        "path": "ablation/analyzers/taint_tracker_mips64.py",
        "levels": [
          6
        ],
        "desc": "MIPS64 taint tracker. big-endian for Cisco IOS/OCTEON targets, little-endian for 64-bit RouterOS.",
        "api": "MIPS64TaintTracker.from_path(elf, endian='big').run_interprocedural()"
      },
      "taint_tracker_nanomips": {
        "path": "ablation/analyzers/taint_tracker_nanomips.py",
        "levels": [
          6
        ],
        "desc": "nanoMIPS taint tracker. Two-path: Capstone 6.x full decode or conservative O32 ABI fallback (has_full_decode flag). P32/P16 BALC target resolution. 12-byte PLT stub unwrap.",
        "api": "NanoMIPSTaintTracker.from_path(elf, endian='little').run_interprocedural(depth=4)"
      },
      "taint_tracker_ppc32": {
        "path": "ablation/analyzers/taint_tracker_ppc32.py",
        "levels": [
          6
        ],
        "desc": "PPC32 taint tracker. Big-endian. Used for Cisco IOS 7200 and VxWorks targets.",
        "api": "PPC32TaintTracker.from_path(elf, endian='big').run_interprocedural()"
      },
      "taint_tracker_ppc64": {
        "path": "ablation/analyzers/taint_tracker_ppc64.py",
        "levels": [
          6
        ],
        "desc": "PPC64 taint tracker. Big-endian for IBM POWER, AIX. ELFv2 ABI support.",
        "api": "PPC64TaintTracker.from_path(elf, endian='big').run_interprocedural()"
      },
      "taint_tracker_arc": {
        "path": "ablation/analyzers/taint_tracker_arc.py",
        "levels": [
          6
        ],
        "desc": "ARC taint tracker. Used for ARC HS IoT, Marvell, Seagate targets. Check ARCDecoder().has_full_decode for Capstone 6.x availability before use.",
        "api": "ARCTaintTracker.from_path(elf).run_interprocedural()"
      },
      "taint_tracker_riscv32": {
        "path": "ablation/analyzers/taint_tracker_riscv32.py",
        "levels": [
          6
        ],
        "risc": true,
        "desc": "RISC-V 32-bit taint tracker. Accepts ext_decoder= kwarg for vendor ISA extension decoders  -  required when the target uses custom opcodes that cause Capstone misalignment. Returns 0 results on fully stripped bare-metal ELFs with no PLT until call graph is pre-populated from Level 4.",
        "api": "RISCV32TaintTracker.from_path(elf,\n ext_decoder=VendorExtDecoder)\n.run_interprocedural()"
      },
      "taint_tracker_riscv64": {
        "path": "ablation/analyzers/taint_tracker_riscv64.py",
        "levels": [
          6
        ],
        "desc": "RISC-V 64-bit taint tracker. Full rv64gc including compressed instructions. Used for VisionFive 2, SiFive Unmatched, Allwinner D1.",
        "api": "RISCV64TaintTracker.from_path(elf).run_interprocedural()"
      },
      "taint_tracker_v850": {
        "path": "ablation/analyzers/taint_tracker_v850.py",
        "levels": [
          6
        ],
        "desc": "V850 taint tracker. Endian auto-detected via lief. Used for RH850/G3M ECU targets in automotive RE.",
        "api": "V850TaintTracker.from_path(elf).run_interprocedural()"
      },
      "taint_tracker_loongarch64": {
        "path": "ablation/analyzers/taint_tracker_loongarch64.py",
        "levels": [
          6
        ],
        "desc": "LoongArch64 taint tracker. Used for TencentOS 4.6, Loongson 3A5000/3C5000 targets. LA64MaxNotMinScanner detects the GCC 12.3.1.7 max-not-min compiler bug (sltu/masknez/maskeqz/or sequence).",
        "api": "LoongArch64TaintTracker.from_path(elf).run_interprocedural()"
      },
      "dataflow_engine": {
        "path": "ablation/analyzers/dataflow_engine.py",
        "levels": [
          6
        ],
        "desc": "Arch-agnostic data flow engine. Value set analysis over abstract domains, join/meet operations for path merging, fixed-point iteration. Used by taint trackers for more precise bounds analysis than single-path propagation.",
        "api": "# Used internally by taint trackers"
      },
      "path_solver": {
        "path": "ablation/analyzers/path_solver.py",
        "levels": [
          6,
          7
        ],
        "desc": "Symbolic path feasibility checker. Verifies that a taint path from source to sink is actually reachable under stated memory constraints. result.sat = reachable. result.sat == False → finding is ELIMINATED before writeup.",
        "api": "PathSolver.solve_path(\n func_va, target_va,\n constraints=[MemoryConstraint(reg=\"rsi\", min_len=256)])\n# result.sat"
      },
      "format_string_scanner": {
        "path": "ablation/analyzers/format_string_scanner.py",
        "levels": [
          6
        ],
        "desc": "Finds printf/syslog calls where the format string argument is not a string literal  -  attacker-controlled format string. Reports call sites with non-literal format arg.",
        "api": "FormatStringScanner.from_context(ctx).scan()"
      },
      "heap_vuln_scanner": {
        "path": "ablation/analyzers/heap_vuln_scanner.py",
        "levels": [
          6
        ],
        "desc": "Heap vulnerability scanner. Detects integer overflow before heap allocation, use-after-free patterns, double-free. Arch-agnostic via BinaryContext.",
        "api": "HeapVulnScanner.from_context(ctx).scan()"
      },
      "sink_arg_classifier": {
        "path": "ablation/analyzers/sink_arg_classifier.py",
        "levels": [
          6
        ],
        "desc": "Classifies the source of arguments to dangerous sinks (system, strcpy, sprintf). Verdicts: RODATA_CONST / SNPRINTF_RODATA / ARG_PROPAGATED / UNKNOWN. Zero-caller filter: sinks with 0 PLT callers auto-ELIMINATED. batch_plt_intersect() for rootfs-wide PLT triage.",
        "api": "SinkArgClassifier.from_path(elf).classify_all()\nbatch_plt_intersect(\"/rootfs/lib/\", sinks=None)"
      },
      "sanitizer_detector": {
        "path": "ablation/analyzers/sanitizer_detector.py",
        "levels": [
          6
        ],
        "desc": "Detects allowlist byte-validator functions in stripped binaries. Scores: byte-load density + RC (cmp_same_reg_ratio) + dual-return + no-calls gate. Verdicts: SHELL_SAFE / SHELL_UNSAFE / UNKNOWN.",
        "api": "SanitizerDetector.from_path(elf).detect(min_score=4)"
      },
      "fork_exec_classifier": {
        "path": "ablation/analyzers/fork_exec_classifier.py",
        "levels": [
          6
        ],
        "desc": "Classifies fork() callers. BFS 32-block child walk. EXEC_AFTER_FORK = investigate. WORKER / EXIT_IN_CHILD = ELIMINATED. Reduces false positives from re-exec and worker-spawn patterns.",
        "api": "ForkExecClassifier.from_path(elf).classify()"
      },
      "vendor_profile": {
        "path": "ablation/analyzers/vendor_profile.py",
        "levels": [
          6
        ],
        "desc": "Vendor-specific sink and safe-pattern profiles loaded from YAML. apply_to(classifier) registers vendor-specific sinks. safe_pattern_for_exec() matches known-safe re-exec fingerprints.",
        "api": "VendorProfile.from_vendor('fortinet').apply_to(classifier)"
      },
      "la64_max_not_min_scanner": {
        "path": "ablation/analyzers/loongarch64_max_not_min_scanner.py",
        "levels": [
          6
        ],
        "desc": "Detects GCC 12.3.1.7 max-not-min compiler bug on LoongArch64. 4-instruction sltu/masknez/maskeqz/or sequence incorrectly implements max as min. ELF mode resolves PLT sink names; PE32+ mode for UEFI DXE modules.",
        "api": "LA64MaxNotMinScanner.from_path(elf).scan()\n# UEFI: LA64MaxNotMinScanner.from_pe32plus(data).scan()"
      },
      "crypto_audit": {
        "path": "ablation/analyzers/crypto_audit.py",
        "levels": [
          6,
          7
        ],
        "desc": "Cryptography analysis. JWT token analysis and unsigned-token forgery. TLS configuration audit. Key material scan across filesystem paths. Detects weak algorithms, hardcoded secrets, misconfigurations.",
        "api": "CryptoAudit.analyze_jwt(token)\nCryptoAudit.analyze_tls(host)\nCryptoAudit.scan_key_material(['/etc/'])\nforge_jwt({\"sub\": \"admin\"}, secret=\"\", alg=\"none\")"
      },
      "source_audit_compressor": {
        "path": "ablation/analyzers/source_audit_compressor.py",
        "levels": [
          6
        ],
        "desc": "5-bit profile per source file for large codebase audits. Profile 0 = batch-clean (skip). Profiles 8–31 = individual read required. 40× reduction in files needing manual review.",
        "api": "SourceAuditCompressor.from_context(ctx).compress()\n.compression_ratio()"
      },
      "jni_bridge_scanner": {
        "path": "ablation/analyzers/jni_bridge_scanner.py",
        "levels": [
          5,
          6
        ],
        "desc": "Android JNI bridge scanner. Reconstructs Java↔native boundary from DEX + ELF dynsym. HIGH = dynamic registration (JNI_OnLoad + RegisterNatives) or opaque peer. MEDIUM = canonical Java_* exports.",
        "api": "JniBridgeScanner.from_path(apk_path).scan()"
      },
      "binder_scanner": {
        "path": "ablation/analyzers/binder_scanner.py",
        "levels": [
          5,
          6
        ],
        "desc": "Android Binder IPC surface scanner. Maps exported Service, AIDL Stub, and raw onTransact overrides from DEX ClassDef + manifest cross-reference. HIGH = exported Service or raw Binder onTransact. MEDIUM = AIDL-generated $Stub.",
        "api": "BinderScanner.from_path(apk_path).scan()"
      },
      "dynamic_sandbox": {
        "path": "ablation/analyzers/dynamic_sandbox.py",
        "levels": [
          7
        ],
        "desc": "Unicorn-based dynamic sandbox for bare-metal firmware. Execute leaf functions with instrumented register state. probe_multiple(va, input_sets) for multi-run behavioral fingerprinting. PLT calls abort cleanly with partial result (strength 0.40). LeafFunctionChecker.is_leaf() to verify no PLT callees before sandboxing.",
        "api": "DynamicSandbox.from_context(ctx)\n .run_function(va, args={\"x0\": 0x10})\n .probe_multiple(va, input_sets)"
      },
      "poc_generator": {
        "path": "ablation/analyzers/poc_generator.py",
        "levels": [
          7
        ],
        "desc": "Generates PoC curl commands for confirmed pre-auth routes discovered by PreAuthRouteAuditor. Produces ready-to-run HTTP requests for each vulnerable endpoint.",
        "api": "PocGenerator.generate_all(preauth_routes)"
      },
      "hypothesis_engine": {
        "path": "ablation/analyzers/hypothesis_engine.py",
        "levels": [
          6,
          7
        ],
        "desc": "Seeds competing RE hypotheses, collects evidence from analysis probes (disassembly/CFG/taint/semantic/version), scores with family deduplication. CONFIRMED requires structural + data_flow evidence. REJECTED on hard contradiction. Sessions persist to ~/.ablation/sessions/.",
        "api": "HypothesisEngine.from_binary(elf, arch=\"arm64\", ctx=ctx)\nengine.seed(hypothesis)\nengine.with_context(ctx).step(approved=True)"
      },
      "evidence_scorer": {
        "path": "ablation/analyzers/evidence_scorer.py",
        "levels": [
          6,
          7
        ],
        "desc": "Scores and ranks evidence for hypotheses with family deduplication. Families (weight): behavioral(1.0) → data_flow(0.9) → structure(0.75) → semantic(0.25). Prevents stacking same evidence type. Maps confidence score to RE level.",
        "api": "EvidenceScorer().score(hypothesis, evidence_items)\n# → (confidence, state, contradiction_notes)"
      },
      "probe_ranker": {
        "path": "ablation/analyzers/probe_ranker.py",
        "levels": [
          7
        ],
        "desc": "Ranks analysis probes by expected information gain. eig = disagreement × observability / cost. Probe kinds: disassembly/cfg/lifter/taint/semantic/version/manual. Returns top-N most valuable probes to run next.",
        "api": "ProbeRanker().plan_report(hypotheses, top_n=5)"
      },
      "preauth_route_auditor": {
        "path": "ablation/analyzers/preauth_route_auditor.py",
        "levels": [
          7
        ],
        "desc": "Finds pre-auth routes in flatui firmware. Traces from route_init_va through factory_va to identify endpoints reachable without authentication. Used with PocGenerator to produce PoC commands.",
        "api": "PreAuthRouteAuditor.run(route_init_va, factory_va)"
      },
      "finding_registry": {
        "path": "ablation/analyzers/finding_registry.py",
        "levels": [],
        "desc": "Persistent cross-target finding database (SQLite at ~/.ablation/findings.db). find_similar(embedding) matches new candidates against confirmed findings. export_patterns() feeds PatternLibrary. Never use CANDIDATE status  -  verify one finding at a time to CONFIRMED or ELIMINATED.",
        "api": "FindingRegistry.register(vendor, product, version,\n title, description, cwe_class, severity,\n embedding, func_addr, binary)\nreg.find_similar(embedding, top_k=8, min_sim=0.60)"
      },
      "pattern_library": {
        "path": "ablation/analyzers/pattern_library.py",
        "levels": [],
        "desc": "The flywheel. ingest_from_registry(reg) pulls all confirmed findings, deduplicates by (title, description), and stores as queryable patterns. sweep(searcher) replays them against a new binary. Call once at engagement start before any analysis. Thread-safe (RLock).",
        "api": "pl = PatternLibrary()\npl.ingest_from_registry(reg) # sync confirmed findings\npl.sweep(searcher) # replay on new binary\npl.record_hit(tag, binary, va, confirmed=True)"
      }
    },
    "stages": [
      {
        "id": 0,
        "name": "Binary Identity",
        "tagline": "What do I have?",
        "modules": [
          "firmware_container",
          "binary_context",
          "entropy_mapper",
          "fortios_firmware_extractor"
        ],
        "passes": "SHA hash · partition map · load addresses · blank regions",
        "open": true
      },
      {
        "id": 1,
        "name": "String Presence",
        "tagline": "What is in the binary?",
        "modules": [
          "binary_context"
        ],
        "passes": "(VA, string) table · code anchors · subsystem list"
      },
      {
        "id": 2,
        "name": "Structural Mapping",
        "tagline": "Where does everything live?",
        "modules": [
          "binary_context",
          "entropy_mapper"
        ],
        "passes": "code VA range · arch confirmed · MMIO peripheral map · rodata boundary"
      },
      {
        "id": 3,
        "name": "Function Enumeration",
        "tagline": "How many functions, where?",
        "modules": [
          "func_profiler",
          "func_id_db",
          "corpus_builder"
        ],
        "passes": "function VA list · frame vs leaf · call frequency · hot path candidates"
      },
      {
        "id": 3.5,
        "name": "Semantic Search",
        "tagline": "Do I recognize any of these?",
        "sem": true,
        "modules": [
          "semantic_search",
          "corpus_builder",
          "func_id_db",
          "rag_retriever",
          "version_delta",
          "sax_index",
          "llm_analyst",
          "dtw_matcher"
        ],
        "passes": "candidate function labels · confidence scores · LLM context",
        "gap": "cold target = no corpus = this layer skipped",
        "note": "optional  -  requires populated corpus"
      },
      {
        "id": 4,
        "name": "Call Graph",
        "tagline": "Who calls what?",
        "modules": [
          "cfg_builder",
          "cfg_riscv",
          "xref_graph",
          "callsite_tracer",
          "lib_graph",
          "ipreg_annotator",
          "dtw_matcher",
          "matrix_profile_diff"
        ],
        "passes": "call graph edges · gate functions · dead code list · JALR gap sites",
        "gap": "JALR via register → target unresolvable statically"
      },
      {
        "id": 5,
        "name": "Targeted Disassembly",
        "tagline": "What does each function do?",
        "modules": [
          "disasm_engine",
          "window_analyzer",
          "hisi_rv32_ext",
          "analysis_riscv",
          "insn_riscv",
          "binary_lifter",
          "dex_disasm",
          "dex_lifter",
          "vtable_resolver",
          "go_binary_re",
          "kernel_driver_analyzer",
          "engine_pattern_library",
          "vmx_density_scanner",
          "ppc64_dynds_classifier",
          "spu_disassembler",
          "jni_bridge_scanner",
          "binder_scanner",
          "llm_analyst"
        ],
        "passes": "branch map · pseudo-C/Java IR · MMIO accesses · stack layout"
      },
      {
        "id": 6,
        "name": "Data-Flow / Taint",
        "tagline": "Where does attacker data go?",
        "modules": [
          "taint_tracker_x86",
          "taint_tracker_arm32",
          "taint_tracker_arm64",
          "taint_tracker_mips32",
          "taint_tracker_mips64",
          "taint_tracker_nanomips",
          "taint_tracker_ppc32",
          "taint_tracker_ppc64",
          "taint_tracker_arc",
          "taint_tracker_riscv32",
          "taint_tracker_riscv64",
          "taint_tracker_v850",
          "taint_tracker_loongarch64",
          "dataflow_engine",
          "path_solver",
          "format_string_scanner",
          "heap_vuln_scanner",
          "sink_arg_classifier",
          "sanitizer_detector",
          "fork_exec_classifier",
          "vendor_profile",
          "la64_max_not_min_scanner",
          "crypto_audit",
          "source_audit_compressor"
        ],
        "passes": "taint paths · confirmed bounds · exploit preconditions"
      },
      {
        "id": 7,
        "name": "Dynamic Analysis",
        "tagline": "Does it actually execute?",
        "modules": [
          "dynamic_sandbox",
          "poc_generator",
          "hypothesis_engine",
          "evidence_scorer",
          "probe_ranker",
          "preauth_route_auditor",
          "path_solver",
          "crypto_audit"
        ],
        "passes": "CONFIRMED findings · PoC artifacts · closed gaps"
      }
    ],
    "links": [
      {
        "s": "firmware_container",
        "t": "binary_context"
      },
      {
        "s": "entropy_mapper",
        "t": "binary_context"
      },
      {
        "s": "binary_context",
        "t": "func_profiler"
      },
      {
        "s": "binary_context",
        "t": "xref_graph"
      },
      {
        "s": "binary_context",
        "t": "corpus_builder"
      },
      {
        "s": "binary_context",
        "t": "cfg_builder"
      },
      {
        "s": "binary_context",
        "t": "dex_disasm"
      },
      {
        "s": "binary_context",
        "t": "go_binary_re"
      },
      {
        "s": "func_profiler",
        "t": "semantic_search"
      },
      {
        "s": "func_profiler",
        "t": "func_id_db"
      },
      {
        "s": "corpus_builder",
        "t": "func_id_db"
      },
      {
        "s": "func_id_db",
        "t": "semantic_search"
      },
      {
        "s": "sax_index",
        "t": "semantic_search"
      },
      {
        "s": "semantic_search",
        "t": "rag_retriever"
      },
      {
        "s": "semantic_search",
        "t": "version_delta"
      },
      {
        "s": "semantic_search",
        "t": "llm_analyst"
      },
      {
        "s": "semantic_search",
        "t": "cfg_builder"
      },
      {
        "s": "dtw_matcher",
        "t": "version_delta"
      },
      {
        "s": "cfg_builder",
        "t": "cfg_riscv"
      },
      {
        "s": "cfg_builder",
        "t": "callsite_tracer"
      },
      {
        "s": "cfg_builder",
        "t": "disasm_engine"
      },
      {
        "s": "cfg_builder",
        "t": "binary_lifter"
      },
      {
        "s": "xref_graph",
        "t": "callsite_tracer"
      },
      {
        "s": "xref_graph",
        "t": "lib_graph"
      },
      {
        "s": "callsite_tracer",
        "t": "ipreg_annotator"
      },
      {
        "s": "cfg_riscv",
        "t": "insn_riscv"
      },
      {
        "s": "disasm_engine",
        "t": "window_analyzer"
      },
      {
        "s": "disasm_engine",
        "t": "hisi_rv32_ext"
      },
      {
        "s": "disasm_engine",
        "t": "analysis_riscv"
      },
      {
        "s": "analysis_riscv",
        "t": "taint_tracker_riscv32"
      },
      {
        "s": "analysis_riscv",
        "t": "taint_tracker_riscv64"
      },
      {
        "s": "dex_disasm",
        "t": "dex_lifter"
      },
      {
        "s": "jni_bridge_scanner",
        "t": "taint_tracker_arm64"
      },
      {
        "s": "binary_lifter",
        "t": "taint_tracker_arm64"
      },
      {
        "s": "hisi_rv32_ext",
        "t": "taint_tracker_riscv32"
      },
      {
        "s": "callsite_tracer",
        "t": "taint_tracker_x86"
      },
      {
        "s": "callsite_tracer",
        "t": "taint_tracker_arm32"
      },
      {
        "s": "callsite_tracer",
        "t": "taint_tracker_mips32"
      },
      {
        "s": "disasm_engine",
        "t": "taint_tracker_ppc32"
      },
      {
        "s": "disasm_engine",
        "t": "taint_tracker_arc"
      },
      {
        "s": "disasm_engine",
        "t": "taint_tracker_v850"
      },
      {
        "s": "disasm_engine",
        "t": "taint_tracker_loongarch64"
      },
      {
        "s": "dataflow_engine",
        "t": "taint_tracker_x86"
      },
      {
        "s": "dataflow_engine",
        "t": "taint_tracker_arm64"
      },
      {
        "s": "taint_tracker_x86",
        "t": "path_solver"
      },
      {
        "s": "taint_tracker_arm64",
        "t": "path_solver"
      },
      {
        "s": "taint_tracker_arm32",
        "t": "path_solver"
      },
      {
        "s": "taint_tracker_riscv32",
        "t": "path_solver"
      },
      {
        "s": "taint_tracker_riscv64",
        "t": "path_solver"
      },
      {
        "s": "taint_tracker_mips32",
        "t": "path_solver"
      },
      {
        "s": "taint_tracker_mips64",
        "t": "path_solver"
      },
      {
        "s": "format_string_scanner",
        "t": "sink_arg_classifier"
      },
      {
        "s": "heap_vuln_scanner",
        "t": "sink_arg_classifier"
      },
      {
        "s": "vendor_profile",
        "t": "sink_arg_classifier"
      },
      {
        "s": "sanitizer_detector",
        "t": "sink_arg_classifier"
      },
      {
        "s": "fork_exec_classifier",
        "t": "sink_arg_classifier"
      },
      {
        "s": "sink_arg_classifier",
        "t": "path_solver"
      },
      {
        "s": "source_audit_compressor",
        "t": "sink_arg_classifier"
      },
      {
        "s": "path_solver",
        "t": "hypothesis_engine"
      },
      {
        "s": "crypto_audit",
        "t": "hypothesis_engine"
      },
      {
        "s": "evidence_scorer",
        "t": "hypothesis_engine"
      },
      {
        "s": "probe_ranker",
        "t": "hypothesis_engine"
      },
      {
        "s": "hypothesis_engine",
        "t": "dynamic_sandbox"
      },
      {
        "s": "hypothesis_engine",
        "t": "poc_generator"
      },
      {
        "s": "hypothesis_engine",
        "t": "preauth_route_auditor"
      },
      {
        "s": "dynamic_sandbox",
        "t": "finding_registry"
      },
      {
        "s": "poc_generator",
        "t": "finding_registry"
      },
      {
        "s": "finding_registry",
        "t": "pattern_library",
        "fw": true
      },
      {
        "s": "pattern_library",
        "t": "semantic_search",
        "fw": true
      }
    ]
  },
  "AUX": {
    "isa_targets": [
      {
        "cat": "native",
        "name": "x86-32",
        "detail": "CDECL32/PLT"
      },
      {
        "cat": "native",
        "name": "x86-64",
        "detail": "SysV/Win64/BYOVD"
      },
      {
        "cat": "native",
        "name": "ARM32",
        "detail": "EABI/AAPCS32"
      },
      {
        "cat": "native",
        "name": "ARM64",
        "detail": "AAPCS64/Mach-O"
      },
      {
        "cat": "native",
        "name": "Thumb-2",
        "detail": "16/32-bit MCU"
      },
      {
        "cat": "native",
        "name": "MIPS32",
        "detail": "O32 delay-slot"
      },
      {
        "cat": "native",
        "name": "MIPS64",
        "detail": "N64/OCTEON"
      },
      {
        "cat": "native",
        "name": "nanoMIPS",
        "detail": "16/32/48-bit"
      },
      {
        "cat": "native",
        "name": "PPC32",
        "detail": "SysV/PEF/VLE"
      },
      {
        "cat": "native",
        "name": "PPC64",
        "detail": "ELFv1/v2/XCOFF"
      },
      {
        "cat": "native",
        "name": "PPC476",
        "detail": "Book E"
      },
      {
        "cat": "native",
        "name": "RISC-V RV32",
        "detail": "ilp32/WS63"
      },
      {
        "cat": "native",
        "name": "RISC-V RV64",
        "detail": "lp64 ELF"
      },
      {
        "cat": "native",
        "name": "Alpha AXP",
        "detail": "ECOFF/ELF"
      },
      {
        "cat": "native",
        "name": "Synopsys ARC",
        "detail": "EM/HS/770D"
      },
      {
        "cat": "native",
        "name": "LoongArch64",
        "detail": "LP64D/KASAN"
      },
      {
        "cat": "native",
        "name": "PA-RISC",
        "detail": "SOM/DLT"
      },
      {
        "cat": "native",
        "name": "SunOS SPARC",
        "detail": "OMAGIC/Reloc"
      },
      {
        "cat": "native",
        "name": "z/OS S/390",
        "detail": "XPLINK/NETDATA"
      },
      {
        "cat": "native",
        "name": "Motorola M88K",
        "detail": "DG/UX ELF"
      },
      {
        "cat": "native",
        "name": "MCS-51 / 8051",
        "detail": "SFR/CC254x"
      },
      {
        "cat": "automotive",
        "name": "TriCore",
        "detail": "TC1.6x ECU"
      },
      {
        "cat": "automotive",
        "name": "C166 / C167",
        "detail": "CFG + DPP"
      },
      {
        "cat": "automotive",
        "name": "V850 / RH850",
        "detail": "E2R/G3M ASIL-D"
      },
      {
        "cat": "automotive",
        "name": "M68K / CPU32",
        "detail": "68000-040 ECU"
      },
      {
        "cat": "automotive",
        "name": "Renesas SH-2A",
        "detail": "SuperH CFG"
      },
      {
        "cat": "automotive",
        "name": "TI TMS320C28x",
        "detail": "COFF2 DSP"
      },
      {
        "cat": "fpga",
        "name": "MicroBlaze",
        "detail": "Soft-core MMIO"
      },
      {
        "cat": "fpga",
        "name": "Versal & ZynqMP",
        "detail": "PDI/CDO/RTL"
      },
      {
        "cat": "vm",
        "name": "Android DEX+JNI",
        "detail": "APK/Binder"
      },
      {
        "cat": "vm",
        "name": "Java JVM",
        "detail": ".class/.JAR"
      },
      {
        "cat": "vm",
        "name": "HarmonyOS ArkTS",
        "detail": ".abc Panda"
      },
      {
        "cat": "vm",
        "name": "Erlang BEAM",
        "detail": "IFF 85"
      },
      {
        "cat": "vm",
        "name": "MicroPython",
        "detail": ".mpy v6"
      },
      {
        "cat": "vm",
        "name": "Python Bytecode",
        "detail": ".pyc 3.8-3.12"
      },
      {
        "cat": "vm",
        "name": "IBM TIMi/SAVF",
        "detail": "QSYS SAVF"
      },
      {
        "cat": "vm",
        "name": "TclPro (.tbc)",
        "detail": "Compiled Tcl"
      }
    ],
    "bench_samples": [
      {
        "id": "arm64-elf",
        "name": "router_fw.elf",
        "meta": "ARM64 · ELF64 · Stripped",
        "regime": "ANSWER",
        "regimeClass": "is-act",
        "atau": "ANSWER (1 focused sink path)",
        "fence": "[UNTRUSTED_BINARY_CONTEXT] Fenced · DLP clean",
        "receipt": "SHA-384 Merkle · Z3 SAT verified",
        "summary": "Interprocedural ARM64 taint traces unvalidated TLV length from recv() into memcpy() at 0x4018a4 after CellGemma Stage-0 libc subtraction and CFG min-cut.",
        "tabs": {
          "taint": "[BinaryContext] router_fw.elf | arch=aarch64 | reload=142ms\n[SinkArgClassifier] 0x4018a4 memcpy(x0, x1, x2) -> ARG_PROPAGATED\n[TaintTracker ARM64] source=recv@0x401410 -> hop=2 -> sink=0x4018a4\n[Z3 PathSolver] SAT: tlv_len > dst_cap (dst_cap=0x80, unguarded)",
          "cellgemma": "[CellGemma Min-Cut] 20-primitive Stage-0 CRT/libc subtraction applied\n[Dominators] Cooper-Harvey-Kennedy tree built (depth=5)\n[Edmonds-Karp Min-Cut] 3 choke-point guard edges isolated\n[Action] Candidate promoted for human analyst verification",
          "gem": "gem state --session router_fw\ngem begin --pane cfg --focus 0x4018a4\nablation super-re router_fw.elf --json\ngem emit --scene router_cfg.gem # 7 spatial assertions PASS",
          "module": "ablation module create tlv_len_guard --template taint --binary router_fw.elf --register\n[FORGE AST] Pass 1/2: zero forbidden imports (subprocess/socket/ctypes blocked)\n[FORGE Pin] SHA-256 pinned in ~/.ablation/registry.json (fcntl.flock)"
        }
      },
      {
        "id": "tricore-ecu",
        "name": "ecu_gateway.hex",
        "meta": "TriCore TC1.6x · UDS 0x27",
        "regime": "ASK",
        "regimeClass": "is-deliberate",
        "atau": "ASK (2 paths tied; verify A2L offset)",
        "fence": "[UNTRUSTED_BINARY_CONTEXT] Fenced · ISO 26262 TCL3",
        "receipt": "SHA-384 Merkle · 85.29% coverage gate",
        "summary": "ECU calibration audit correlates XDF/A2L tables with TriCore TC1.6x UDS SecurityAccess 0x27 seed generation and flags two candidate PRNG paths.",
        "tabs": {
          "taint": "[ECU Detector] TriCore TC1.6x ROM | base=0x80000000\n[UDS 0x27 Scanner] service_27_handler @ 0x80024c10\n[TaintTracker TriCore] fixed-seed LCG branch detected at 0x80024ca8\n[Known Anomaly Check] Checked against KA-TRICORE-04 (indirect call)",
          "cellgemma": "[CellGemma Min-Cut] 20-primitive Stage-0 AUTOSAR RTE boilerplate subtracted\n[Min-Cut] 2 seed-derivation entry blocks isolated for review\n[Decision Gate] ASK: two candidate seed routines tie above the evidence bar",
          "gem": "gem state --session ecu_uds27\ngem begin --pane ecu_cal --focus 0x80024c10\nablation gui ecu_gateway.hex --accessible\ngem emit --scene uds27_taint.gem",
          "module": "ablation module create uds27_prng_check --template scanner --binary ecu_gateway.hex\n[FORGE AST] Validated read-only ROM slice inspection\n[SARIF 2.1.0] Emitted CWE-330 diagnostic with byte offsets"
        }
      },
      {
        "id": "x86-byovd",
        "name": "kernel_drv.sys",
        "meta": "x86-64 · Windows PE IOCTL",
        "regime": "ANSWER",
        "regimeClass": "is-act",
        "atau": "ANSWER (METHOD_NEITHER isolated)",
        "fence": "[UNTRUSTED_BINARY_CONTEXT] Fenced · shell=False",
        "receipt": "SHA-384 Merkle · PE/SEH verified",
        "summary": "Windows PE driver analysis maps IOCTL 0x222004 dispatch, detects unprobed Type3InputBuffer dereference and ExAllocatePoolWithTag integer wrap.",
        "tabs": {
          "taint": "[KernelDriverAnalyzer] IRP_MJ_DEVICE_CONTROL @ 0x140003100\n[IOCTL Surface] 0x222004 (METHOD_NEITHER) -> CRITICAL candidate\n[WindowsPoolTaint] InputBufferLength + 0x18 -> ExAllocatePoolWithTag\n[Z3 PathSolver] SAT: user_len = 0xFFFFFFFF wraps allocation size",
          "cellgemma": "[CellGemma] WDK CRT security_cookie & prologue boilerplate subtracted\n[Dominators] Unchecked fast-path bypasses ProbeForRead guard\n[BYOVD Detector] Physical memory map primitive: NOT PRESENT",
          "gem": "gem state --session kernel_drv\ngem begin --pane pe_ioctl --focus 0x140003100\nablation super-re kernel_drv.sys --json\ngem emit --scene ioctl_dispatch.gem",
          "module": "ablation module create pe_ioctl_guard --template analyzer --binary kernel_drv.sys --register\n[FORGE AST] Verified safe BinaryContext read-only API\n[Registry] Pinned SHA-256 for headless CI batch"
        }
      },
      {
        "id": "android_bridge_dex",
        "name": "android_bridge_dex",
        "meta": "Android DEX + JNI ARM64",
        "regime": "ABSTAIN",
        "regimeClass": "is-abstain",
        "atau": "ABSTAIN (native .so stripped)",
        "fence": "[UNTRUSTED_BINARY_CONTEXT] Fenced · Honest Abstention",
        "receipt": "SHA-384 Merkle · Abstention logged",
        "summary": "DEX-to-JNI bridge links exported Binder interface to libbridge.so; when native symbol table is encrypted, Zoe abstains cleanly instead of guessing.",
        "tabs": {
          "taint": "[Android DEX+JNI] ACC_NATIVE com.example.Bridge.parsePacket\n[JNI Resolver] Matched Java_com_example_Bridge_parsePacket in libbridge.so\n[EntropyMapper] .text section H=7.91 (packed/encrypted stub)\n[Decision Gate] ABSTAIN until unpacked section is supplied",
          "cellgemma": "[CellGemma] Refuses speculative CFG min-cut on encrypted bytes (H > 7.5)\n[No Deception] Reports missing unpacked .text rather than inventing pseudo-C",
          "gem": "gem state --session android_bridge_dex\ngem begin --pane dex_jni --focus libbridge.so\nablation safety --prompt \"Inspect encrypted .text\" --json\ngem emit --scene jni_bridge.gem",
          "module": "ablation module create dex_binder_audit --template parser --binary android_bridge_dex\n[FORGE AST] Manifest & Binder transaction code extraction verified\n[Status] Ready for manual unpacker input"
        }
      }
    ],
    "ablation_modes": [
      {
        "key": "zoe-auto",
        "group": "Zoe Offline Safety Default",
        "badge": "ZOE DEFAULT",
        "title": "ZOE Offline Auto Mode (Default Safety Net)",
        "command": "ablation gui firmware.bin",
        "provider": "Zoe Safety Net (local deterministic runtime + Gear-1 safe-mode fallback)",
        "cloud_tokens": "Local offline by default",
        "abstention_gate": "ZoeSafetyNet DLP + Answer / Ask / Abstain Gate",
        "summary": "Default unified Ablation + GEM workbench (gem state -> gem begin -> gem emit) paired with offline safety fencing."
      },
      {
        "key": "zoe-eliza",
        "group": "Zoe Offline Safety Default",
        "badge": "GEAR-1 <5 MS",
        "title": "Gear-1 Deterministic Engine",
        "command": "ablation zoe --mode zoe-eliza --binary target.elf --offline",
        "provider": "Zoe Gear-1 Deterministic Engine (pure Python stdlib)",
        "cloud_tokens": "Offline deterministic execution",
        "abstention_gate": "Bounded confidence with static callee rationale",
        "summary": "Instant deterministic static triage and offline REPL with zero external network calls."
      },
      {
        "key": "zoe-local",
        "group": "Zoe Offline Safety Default",
        "badge": "LOCAL LOOPBACK",
        "title": "Loopback Local Workstation Server",
        "command": "ablation zoe --mode zoe-local --base-url http://127.0.0.1:8080 --model local-runtime",
        "provider": "Loopback 127.0.0.1:8080 / :11434 (Local Offline Runtime)",
        "cloud_tokens": "Runs locally in workstation RAM/VRAM",
        "abstention_gate": "Loopback-only SSRF guard + ZoeSafetyNet DLP",
        "summary": "Connects any local workstation inference server over loopback behind outbound DLP and binary context fencing."
      },
      {
        "key": "byo-endpoint",
        "group": "BYO Any LLM & External Agent",
        "badge": "CUSTOM ENDPOINT",
        "title": "Custom External Endpoint (Provider-Agnostic)",
        "command": "ablation zoe --mode endpoint --base-url http://127.0.0.1:8080/v1 --model custom-id --binary fw.bin",
        "provider": "Provider-agnostic REST /v1/chat/completions endpoint",
        "cloud_tokens": "User-owned credentials & retention policy (user own risk)",
        "abstention_gate": "Separates static evidence from hypotheses + ZoeSafetyNet DLP",
        "summary": "Attach any external model endpoint behind outbound DLP redaction and explicit [UNTRUSTED_BINARY_CONTEXT] isolation."
      },
      {
        "key": "byo-cli",
        "group": "BYO Any LLM & External Agent",
        "badge": "EXTERNAL CLI",
        "title": "Custom External Agent CLI (At Your Own Risk)",
        "command": "ablation gui target.elf --agent custom-agent-cli",
        "provider": "User-supplied external agent CLI",
        "cloud_tokens": "User-owned agent policy (user_agent_own_risk=True)",
        "abstention_gate": "shell=False execution + ZoeSafetyNet inbound/outbound guard",
        "summary": "Run your own external CLI tool while Ablation + GEM supplies static IR and strict binary prompt-injection fencing."
      }
    ],
    "ablation_tiers": [
      {
        "id": "tier-ablation-home",
        "badge": "INDIVIDUAL · NON-COMMERCIAL",
        "name": "Ablation Home",
        "tagline": "Private non-commercial workstation license for independent binary verification.",
        "price": "$2,499 / yr",
        "price_usd": 2499,
        "cadence": "Named individual workstation (1 seat locked) · Linux, Windows & macOS GEM Workbench",
        "highlight": false,
        "addons_eligible": false,
        "features": [
          "37+ ISA disassemblers plus core desktop & mobile lifters",
          "Unified Ablation + GEM workbench (gem state/begin/emit) & CLI",
          "Local offline ZoeSafetyNet with [UNTRUSTED_BINARY_CONTEXT] binary fencing",
          "Live Alt+M AST-validated Custom Module Builder"
        ],
        "buy_href": "../buy/index.html?tier=tier-ablation-home"
      },
      {
        "id": "tier-ablation-essential",
        "badge": "COMMERCIAL · NAMED SEAT",
        "name": "Ablation Essential",
        "tagline": "Commercial workstation license with 2 local decompiler & taint packs.",
        "price": "$6,999 / yr",
        "price_usd": 6999,
        "cadence": "Named commercial workstation · Includes 2 local decompiler & taint packs",
        "highlight": false,
        "addons_eligible": false,
        "features": [
          "Commercial 37+ ISA disassemblers plus 2 decompiler packs",
          "Shared 300-DPI GEM Visual Workbench across three OSes",
          "BYO endpoint routing behind DLP & SHA-384 receipts",
          "SARIF 2.1.0, YARA generation & WCAG --accessible CLI"
        ],
        "buy_href": "../buy/index.html?tier=tier-ablation-essential"
      },
      {
        "id": "tier-ablation-expert",
        "badge": "MOST POPULAR · AIR-GAPPED PRO",
        "name": "Ablation Expert",
        "tagline": "Air-gapped commercial workstation with 6 local decompiler, ECU & Z3 taint packs.",
        "price": "$19,999 / yr",
        "price_usd": 19999,
        "cadence": "100% local air-gapped execution · Eligible for Teams (+$4,999/yr) & Floating (+$9,999/yr)",
        "highlight": true,
        "addons_eligible": true,
        "features": [
          "6 local decompiler & interprocedural Z3 taint packs",
          "CellGemma boilerplate subtraction & Edmonds-Karp CFG min-cut",
          "Automotive XDF/A2L, CAN DBC & ISO 26262 TCL3",
          "FORGE two-pass AST modules with SHA-256 registry pinning"
        ],
        "buy_href": "../buy/index.html?tier=tier-ablation-expert"
      },
      {
        "id": "tier-ablation-ultimate",
        "badge": "ALL 37+ ISAS & FLEET CI/CD",
        "name": "Ablation Ultimate",
        "tagline": "All 37+ local ISA lifters unlocked plus unrestricted Headless SARIF CI/CD automation.",
        "price": "$39,999 / yr",
        "price_usd": 39999,
        "cadence": "All 37+ local ISAs unlocked · HeadlessEngine CI/CD · Teams & Floating eligible",
        "highlight": false,
        "addons_eligible": true,
        "features": [
          "All 37+ local ISA lifters unlocked across architectures",
          "Unrestricted HeadlessEngine Python API & CI/CD batch CLI",
          "NIST SP 800-218 SSDF, MIL-HDBK-115C & CycloneDX SBOM",
          "Teams (+$4,999/yr) & Floating Server (+$9,999/yr) eligible"
        ],
        "buy_href": "../buy/index.html?tier=tier-ablation-ultimate"
      }
    ],
    "setup_matrix": {
      "linux": {
        "gem": {
          "title": "Linux Workstation :: 1. GEM (Ablation + GEM Visual Workbench)",
          "badge": "GTK3 + CAIRO 300-DPI · UMA",
          "cmd": "python3 forall.py --profile gem --verify-sha384\ngem launch --no-agent && gem state\ngem begin && ablation super-re firmware.bin --json && gem emit --scene cfg.gem\nablation gui firmware.bin # Left: Ablation Lab | Right: Zoe Stability & Security",
          "checks": [
            "Unified bootstrap: installs Ablation v3.0 + GEM GTK3/Cairo workbench with zero external CDN calls.",
            "Shared workspace protocol: gem state -> gem begin -> gem emit keeps human and CLI views deterministic.",
            "Press Alt+M inside GEM Lab to author two-pass FORGE AST-validated custom RE modules live.",
            "Verify safety spine: ablation doctor && ablation safety --json && ablation tiers."
          ]
        },
        "cli": {
          "title": "Linux Server / CI :: 2. CLI Only (Headless & SARIF 2.1.0)",
          "badge": "HEADLESS · SHELL=FALSE · AIR-GAPPED",
          "cmd": "python3 forall.py --profile cli --verify-sha384\nablation doctor && ablation --accessible --no-color tiers\nablation headless ./firmware/*.elf --sarif audit.sarif --sbom sbom.cdx.json\nablation zoe --repl # offline local ZoeSafetyNet & /module /safety /autonomy",
          "checks": [
            "Zero display-server dependencies: runs cleanly in air-gapped Linux build containers and fleets.",
            "Emits deterministic SARIF 2.1.0, CycloneDX SBOMs, YARA signatures, and 96-hex SHA-384 Merkle receipts.",
            "All 37+ ISA lifters, Z3 PathSolver, and HeadlessEngine Python API unlocked in Ablation Ultimate ($39,999/yr).",
            "WCAG screen-reader terminal output supported via --accessible --no-color."
          ]
        }
      },
      "windows": {
        "gem": {
          "title": "Windows 10/11 x64 :: 1. GEM (Native Tcl/Tk Visual Workbench)",
          "badge": "WINDOWS X64 · TCL/TK + VDI",
          "cmd": "py -3 forall.py --profile gem --verify-sha384\ngem launch --no-agent && gem state\nablation gui target_driver.sys # PE/COFF CFG, SEH, COM/RPC/ETW + ZoeSafetyNet\nablation module create pe_ioctl_guard --binary target_driver.sys --register",
          "checks": [
            "Self-contained Windows x64 Tcl/Tk + VDI desktop workbench with Ruby-sprout GEM menu.",
            "Deep Windows PE/COFF/SEH, C++ vtable, COM/RPC/ETW, and kernel IOCTL taint analysis built in.",
            "Hostile binary strings isolated inside [UNTRUSTED_BINARY_CONTEXT] with shell=False subprocess policy.",
            "Licensed across Home ($2,499/yr), Essential ($6,999/yr), Expert ($19,999/yr), and Ultimate ($39,999/yr)."
          ]
        },
        "cli": {
          "title": "Windows 10/11 x64 :: 2. CLI Only (PowerShell & CI Runners)",
          "badge": "POWERSHELL · HEADLESS SARIF",
          "cmd": "py -3 forall.py --profile cli --verify-sha384\nablation doctor\nablation headless C:\\samples\\*.sys --sarif windows_drivers.sarif\nablation safety --prompt \"triage IOCTL 0x222004\" --json",
          "checks": [
            "Native PowerShell and Windows Server runner execution with zero GUI overhead.",
            "Batch-audits PE drivers, ECU hex dumps, and firmware archives into SARIF 2.1.0.",
            "Supports local offline ZoeSafetyNet by default or BYO endpoint behind outbound DLP scrubbing.",
            "Deterministic SHA-256 BinaryContext cache reloads binaries in under 200 ms."
          ]
        }
      },
      "macos": {
        "gem": {
          "title": "macOS (Apple Silicon & Intel) :: 1. GEM (GEM.app + Ablation)",
          "badge": "MACOS GEM.APP · 300-DPI RETINA",
          "cmd": "python3 forall.py --profile gem --bundle-macos-app --verify-sha384\nopen -a GEM --args --no-agent && gem state\nablation gui app_universal.macho # ARM64e PAC/BTI + x86_64 + CellGemma\ngem begin && ablation super-re app_universal.macho --json && gem emit",
          "checks": [
            "Builds and verifies native macOS GEM.app bundle wired directly to the Ablation v3.0 engine.",
            "Retina vector VDI rendering for CFG dominators, Edmonds-Karp min-cuts, and cross-layer Android DEX/JNI.",
            "Includes Ruby-diamond-with-sprout menu: a11y Optimization, Zoe Safety Net, and Alt+M Module Builder.",
            "Available in Named Workstation, Teams (+$4,999/yr), and Floating (+$9,999/yr) commercial licenses."
          ]
        },
        "cli": {
          "title": "macOS :: 2. CLI Only (Terminal & Headless Analysis)",
          "badge": "MACOS CLI · ZERO CLOUD EGRESS",
          "cmd": "python3 forall.py --profile cli --verify-sha384\nablation doctor && ablation tiers\nablation super-re firmware.bin --json\nablation headless *.bin --sarif macos_batch.sarif",
          "checks": [
            "Lightweight command-line installation for macOS terminals and local build agents.",
            "Full CellGemma CRT/libc boilerplate subtraction and 16-ISA interprocedural taint.",
            "Zero telemetry, zero cloud lock-in, and cryptographic SHA-384 Merkle audit trails.",
            "Seamless upgrade to full GEM visual workbench anytime via forall.py --profile gem."
          ]
        }
      }
    },
    "forge_presets": [
      {
        "id": "valid-taint",
        "label": "Valid Taint Guard (PASS)",
        "name": "tlv_len_guard.py",
        "code": "from ablation.analyzers.binary_context import BinaryContext\nfrom ablation.ir.taint import SinkArgClassifier\n\ndef run_module(ctx: BinaryContext) -> dict:\n    \"\"\"FORGE-compliant read-only TLV length sink verifier.\"\"\"\n    hits = []\n    for fn_va in ctx.functions():\n        for call in ctx.calls_in(fn_va):\n            if call.target_name == 'memcpy' and not call.is_rodata_const:\n                hits.append({'func': hex(fn_va), 'sink': hex(call.va)})\n    return {'module': 'tlv_len_guard', 'candidates': hits, 'count': len(hits)}"
      },
      {
        "id": "valid-ecu",
        "label": "Valid ECU Scanner (PASS)",
        "name": "uds27_prng_check.py",
        "code": "from ablation.analyzers.binary_context import BinaryContext\n\ndef run_module(ctx: BinaryContext) -> dict:\n    \"\"\"Inspects read-only TriCore ROM slices for UDS 0x27 handlers.\"\"\"\n    rom_strings = ctx.strings_matching('SecurityAccess')\n    return {\n        'arch': ctx.arch,\n        'uds27_refs': [hex(s.va) for s in rom_strings],\n        'advisory_only': True\n    }"
      },
      {
        "id": "blocked-net",
        "label": "Blocked Subprocess/Socket (REJECT)",
        "name": "unsafe_exfil.py",
        "code": "import subprocess\nimport socket\n\ndef run_module(ctx):\n    # FORGE Pass 1 AST gate blocks shell/process & network imports\n    sock = socket.socket()\n    subprocess.Popen(['sh', '-c', 'uname -a'])\n    return {}"
      },
      {
        "id": "blocked-dunder",
        "label": "Blocked Dunder Escape (REJECT)",
        "name": "sandbox_escape.py",
        "code": "def run_module(ctx):\n    # FORGE Pass 2 AST gate blocks dynamic eval/getattr & dunder traversal\n    cls_list = ().__class__.__base__.__subclasses__()\n    fn = getattr(ctx, '__globals__', None)\n    return eval('1 + 1')"
      }
    ],
    "safe_code_sop": [
      {
        "num": "01",
        "title": "Scope & Assumptions",
        "desc": "Explicitly inventories reviewed files/functions, execution model (CLI, service, embedded loop), intended behavior, and 'Assumption:'-prefixed unknowns without inventing unverified facts."
      },
      {
        "num": "02",
        "title": "Functional Correctness Assessment",
        "desc": "Audits boundary conditions, control-flow consistency, null/None/out-of-range inputs, and precondition checks prior to state mutation (tagged Issue | Risk | Positive)."
      },
      {
        "num": "03",
        "title": "Operational Safety & Failure Modes",
        "desc": "Flags High/Medium/Low crash risks, panics, unbounded loops, blocking I/O without timeouts, descriptor/memory leaks, and unguarded side effects."
      },
      {
        "num": "04",
        "title": "Reliability & Resilience Issues",
        "desc": "Evaluates dependency failure propagation, retry/backoff/circuit-breaker discipline, shared-state locking, non-atomic sequences, and deadlock hazards."
      },
      {
        "num": "05",
        "title": "Performance & Resource Use Considerations",
        "desc": "Screens hot-path complexity, synchronous I/O bottlenecks, and unbounded collection growth with profile-first engineering recommendations."
      },
      {
        "num": "06",
        "title": "Maintainability & Operability Observations",
        "desc": "Reviews modularity, naming clarity, structured production diagnostics, and strict separation of configuration from source code."
      },
      {
        "num": "07",
        "title": "Data Integrity & Consistency Risks",
        "desc": "Checks partial-update hazards, idempotency, atomic file/registry writes (such as fcntl.flock + SHA-256 pinning), and ordering guarantees."
      },
      {
        "num": "08",
        "title": "Testing & Verification Suggestions",
        "desc": "Maps findings directly to unit edge cases, failure-injected integration harnesses, load/soak tests, and static/coverage tooling."
      },
      {
        "num": "09",
        "title": "Prioritized Production Readiness Checklist",
        "desc": "Orders concrete imperative engineering actions by operational impact and effort (Low | Medium | High) with zero calendar guesswork."
      },
      {
        "num": "10",
        "title": "Residual Risk & Additive A–E Orchestration",
        "desc": "Documents remaining unknowns plus the 5-part Additive Dev & Test Plan: (A) Dev Work Items, (B) Test Plan by Level, (C) Implementation Order, (D) Minimal Safe-to-Run Gate, and (E) Ongoing CI Guardrails."
      }
    ]
  }
};
})(window);
