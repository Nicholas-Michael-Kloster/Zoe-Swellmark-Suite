(function () {
  "use strict";

  const FALLBACK_DATA = {
    meta: {
      title: "NuClide Research & Zoe Swellmark Unified Architecture Hub",
      version: "2.0.0-hardened",
      cspMode: "strict-self",
      epistemicFirewall: "measurement != evidence != belief update != action",
      council: {
        coordinator: "Zoe (0,0)",
        lead: "Mono (2,-1)",
        support: "Gemma (0,-1)",
        verifier: "Sage (-1,1)"
      }
    },
    constitutionalInvariants: [
      "advisory_only=True",
      "clinical_action_authorized=False",
      "cure_claim=False",
      "wet_lab_validation_required=True",
      "sentience_claimed=False",
      "zoe_clone_claimed=False",
      "l5_agi_qualified=False"
    ],
    frontDoors: [
      {
        id: "security-lab",
        badge: "Door 01 | Security Lab",
        title: "AI Infrastructure Security Lab",
        brand: "NuClide Research",
        domain: "nuclide-research.com",
        summary: "Independent passive telemetry and vulnerability disclosure lab organized into 5 top-navigation pillars (Findings, Research, Disclosures, Tools, Map & Lab), reinforced by DEADBUG + Kevlar defense research, ABLATION, CEROTTO, SafeConvert, Fieldglass Observatory, NuClide Atlas, and the 6D Behavioral Color Framework.",
        highlights: [
          "5 top-nav pillars + 3-column zero-orphan footer",
          "DEADBUG agent-bus taxonomy paired with Kevlar defensive proxy",
          "18 canonical public routes mapped cleanly with zero orphaned governance pages"
        ],
        targetHref: "https://nuclide-research.com/",
        targetLabel: "Explore Security Lab Architecture"
      },
      {
        id: "zoe-suite",
        badge: "Door 02 | Commercial Suite",
        title: "Creative Intelligence / Zoe Commercial Suite",
        brand: "Creative Intelligence / Zoe Swellmark",
        domain: "nuclide-research.com/zoe/",
        summary: "Collaborative human-machine movement partner spanning five deterministic embodiments (Zoe Box AM-1/GAM-1, Zoe Studio, Zoe Kernel, Zoe 64, and Zoe AZA) with Allan Variance IMU drift honesty and phase-tuned Early Safety vs. Late Mastery qualitative lenses.",
        highlights: [
          "Five unified embodiments sharing deterministic offline-first readouts",
          "Allan Variance IMU calibration flags loose or drifting sensors honestly",
          "Observe -> Summarize -> Open Choices dialogue preserves clinician authority"
        ],
        targetHref: "https://nuclide-research.com/zoe/",
        targetLabel: "Open Zoe Suite Overview"
      },
      {
        id: "assistive-hardware",
        badge: "Door 03 | Open-Hardware Systems",
        title: "Assistive & Open-Hardware Systems",
        brand: "Anatomical Index 00-09",
        domain: "nuclide-research.com/buy/",
        summary: "Sculptural titanium orthotics, passive Hall-flux fiducial rings, articulated prosthetic hand architecture, and modular core capsules reconciled under Option A IP Lock: technical summary specifications paired with commercial licensing from $1,999 to $45,000/yr and zero raw file downloads.",
        highlights: [
          "Anatomical Index MZ-01 through MZ-09 engineering specification ledger",
          "Option A IP Lock: zero raw geometry, firmware, or binary archives exposed",
          "Paid-only commercial licensing tiers ($1,999 to $45,000/yr)"
        ],
        targetHref: "https://nuclide-research.com/buy/",
        targetLabel: "Review Commercial Licensing"
      }
    ],
    routes: [
      {
        route: "/",
        title: "Findings Front Page",
        nav: "Main nav",
        group: "Main nav",
        target: "Findings (/)",
        action: "Keep as flagship front page with 2-line plain-language lab orientation and direct /policy/ link.",
        summary: "Lead live incident, rewindable exposure ledger, global exposure map preview, recent surveys, traced tools, and disclosure counters."
      },
      {
        route: "/library/",
        title: "Research Library (Aggregate Index)",
        nav: "Main nav + Footer",
        group: "Main nav",
        target: "Research (/library/)",
        action: "Unify publication index with visible tabs for Surveys, Cases, AI Stack, and Methodology.",
        summary: "Single unified front door for published research surveys, incident case studies, stack taxonomy, and methodology."
      },
      {
        route: "/map/",
        title: "Global Exposure Map",
        nav: "Main nav + Home",
        group: "Main nav",
        target: "Map & Lab (/map/)",
        action: "Keep in top navigation and pair with a secondary toggle to Live Telemetry (/lab/).",
        summary: "Interactive global map covering university and cloud AI infrastructure exposure counts across 202 countries."
      },
      {
        route: "/tools/",
        title: "Security Toolchain (24+ Tools)",
        nav: "Main nav + Footer",
        group: "Main nav",
        target: "Tools (/tools/)",
        action: "Resolve duplicate order 11 collision and add ABLATION, Kevlar, CEROTTO, SafeConvert, Fieldglass, and NuClide Atlas.",
        summary: "Custom toolchain spanning hunt, analyze, enrich, report, and instrument workflows."
      },
      {
        route: "/corpus/",
        title: "Corpus Overview",
        nav: "Main nav",
        group: "Main nav",
        target: "Research (/library/)",
        action: "Swap out of top navigation for Disclosures; 301-redirect /corpus/ into /library/.",
        summary: "Search-indexed archive overview previously duplicating /library/ functionality."
      },
      {
        route: "/research/",
        title: "Cross-Cloud Surveys & Synthesis",
        nav: "Footer only",
        group: "Footer",
        target: "Research (/library/)",
        action: "Preserve canonical URLs and surface as a first-class Surveys tab inside /library/.",
        summary: "Population surveys covering enterprise deployments, university infrastructure, and tier-2 cloud embeddings."
      },
      {
        route: "/cases/ & [slug]",
        title: "Per-Instance Engagement Cases (126+)",
        nav: "Footer + Home",
        group: "Footer",
        target: "Research (/library/)",
        action: "Decouple shared commercial glob from surveys inside content configuration.",
        summary: "Engagement records across commercial, university (80+), government, critical infrastructure, and K-12."
      },
      {
        route: "/stack/ & [slug]",
        title: "The AI Stack (6 Layers, 20+ Docs)",
        nav: "Footer only",
        group: "Footer",
        target: "Research (/library/)",
        action: "Promote as AI Stack tab in /library/ and enrich agent layer docs with DEADBUG & Kevlar defenses.",
        summary: "Attack-surface taxonomy spanning agent, application, gateway, model, data, and observability layers."
      },
      {
        route: "/discoveries/",
        title: "Discoveries Feed",
        nav: "Footer only",
        group: "Footer",
        target: "Research (/library/)",
        action: "Consolidate via 301-redirect from /discoveries/ to /library/?view=recent.",
        summary: "Exposure stream previously overlapping with /, /cases/, and /library/."
      },
      {
        route: "/lab/",
        title: "Lab (VisorLog Public Slice)",
        nav: "Footer only",
        group: "Footer",
        target: "Map & Lab (/map/)",
        action: "Replace static seed payloads with build-time public-safe VisorLog exports.",
        summary: "Public-safe operational findings ledger exported from VisorLog telemetry."
      },
      {
        route: "/reference/",
        title: "Reference & Query Catalog",
        nav: "Footer only",
        group: "Footer",
        target: "Tools (/tools/)",
        action: "Cross-link directly from /tools/ header tabs covering all 15 query categories.",
        summary: "Reference documentation and curated query catalog for passive infrastructure discovery."
      },
      {
        route: "/feeds/ & /rss*.xml",
        title: "Syndication & 4 RSS Feeds",
        nav: "Footer (/rss-cases.xml omitted)",
        group: "Footer",
        target: "Footer Governance",
        action: "Restore missing /rss-cases.xml link in the footer alongside the 3 existing feeds.",
        summary: "Syndication directory for automated threat-intelligence readers and security researchers."
      },
      {
        route: "/disclosures/outcomes/",
        title: "Coordinated Disclosure Ledger (64+)",
        nav: "Orphaned",
        group: "Orphaned",
        target: "Disclosures (Top Nav)",
        action: "Promote to top navigation (replacing /corpus/) and surface aggregate remediation metrics.",
        summary: "Tracks CRITICAL to INFO coordinated disclosures across fixed, engaged, acknowledged, sent, and pending states."
      },
      {
        route: "/policy/",
        title: "Disclosure & Authorization Policy",
        nav: "Orphaned",
        group: "Orphaned",
        target: "Disclosures & Footer",
        action: "Link in footer and top banner of every disclosure record, replacing external disclaimer links.",
        summary: "Passive-verification scope, embargo cadence, and good-faith authorization rules."
      },
      {
        route: "/methodology/[slug]",
        title: "Methodology Insights",
        nav: "Orphaned",
        group: "Orphaned",
        target: "Research (/library/)",
        action: "Surface in /library/ tabs and integrate Behavioral Tomography & 6D Color Framework notes.",
        summary: "Numbered methodology essays detailing non-intrusive measurement and verification standards."
      },
      {
        route: "/samples/",
        title: "Malware & Binary Samples (SHA-256)",
        nav: "Orphaned",
        group: "Orphaned",
        target: "Tools (/tools/)",
        action: "Link as a Malware Corpus tab inside /tools/ and in the 3-column footer.",
        summary: "Threat-intelligence sample records indexed by SHA-256 hash and family classification."
      },
      {
        route: "/visorbishop/",
        title: "VisorBishop Dedicated Dashboard",
        nav: "Orphaned",
        group: "Orphaned",
        target: "Tools (/tools/visorbishop/)",
        action: "Nest under /tools/visorbishop/ with a 301 redirect from the legacy top-level path.",
        summary: "Live observability fingerprinter dashboard across 12 AI/LLM platforms."
      },
      {
        route: "/track/",
        title: "Tracking View",
        nav: "Orphaned",
        group: "Orphaned",
        target: "Map & Lab (/lab/)",
        action: "Consolidate duplicate status tracker via 301-redirect from /track/ to /lab/.",
        summary: "Tracking interface previously overlapping with /lab/ and /disclosures/outcomes/."
      },
      {
        route: "/about/ (Missing)",
        title: "About, Ethics & Collaboration",
        nav: "Missing in snapshot",
        group: "Orphaned",
        target: "Footer + Hero CTA",
        action: "Publish dedicated governance and contact route; repoint /engage/ and /services/ redirects here.",
        summary: "Lab mission, passive research authorization standards, and coordination contacts for CISOs and CERTs."
      },
      {
        route: "/couture/",
        title: "Assistive Hardware & Couture Index",
        nav: "Orphaned Microsite",
        group: "Orphaned",
        target: "Door 03 & /buy/",
        action: "Separate cleanly from Security Lab OSINT navigation under Option A IP Lock.",
        summary: "Titanium spinal orthotics, kinetic cuffs, and articulated hand specifications backed by paid commercial licensing."
      },
      {
        route: "/search/ & /og/* & /404",
        title: "Static Search & System Endpoints",
        nav: "System",
        group: "System",
        target: "System Utility",
        action: "Retain static search fallback inside command palette and custom 404 recovery page.",
        summary: "Build-time search index, static route metadata, and fallback error recovery endpoints."
      }
    ],
    zoeStudio: {
      embodiments: [
        {
          id: "zoe-box",
          name: "Zoe Box",
          platform: "Edge SoM (AM-1 / GAM-1)",
          transport: "CAN-FD, Ethernet, BLE & wired IMUs",
          role: "Fanless cart-mounted telemetry recorder that segments movement events locally, monitors Allan Variance IMU drift, and writes offline-first session capsules."
        },
        {
          id: "zoe-studio",
          name: "Zoe Studio",
          platform: "Tablet & Offline Web Workstation",
          transport: "Local storage & removable session capsules",
          role: "Clinician co-reflection workspace presenting qualitative readiness bands, comfort/pain/fatigue sliders, and Observe -> Summarize -> Open Choices prompts."
        },
        {
          id: "zoe-kernel",
          name: "Zoe Kernel",
          platform: "Deterministic Multi-Runtime Engine",
          transport: "6 cross-verified runtime targets",
          role: "Black-box aggregation engine computing identical qualitative zone distributions across edge, desktop, mobile, and retro console embodiments without exposing proprietary internals."
        },
        {
          id: "zoe-64",
          name: "Zoe 64",
          platform: "40-Column PETSCII CRT Console",
          transport: "Cartridge slot & serial readout",
          role: "Distraction-free 40-column character display proving session summaries remain clear, portable, and legible on constrained 8-bit hardware."
        },
        {
          id: "zoe-aza",
          name: "Zoe AZA",
          platform: "Mobile & Ambient Eyewear Terminal",
          transport: "UCC-01 capsule & guided vision link",
          role: "Lightweight ambient partner for non-exo home tasks (kitchen reach, curb negotiation, sit-to-stand) using identical qualitative scales."
        }
      ],
      domains: [
        {
          id: "knee",
          label: "Knee Exoskeleton Gait (184 steps)",
          n: 184,
          unit: "assisted steps",
          baseGood: 64,
          baseMastery: 21,
          baseDeveloping: 15,
          history: [48, 52, 57, 60, 64]
        },
        {
          id: "ankle",
          label: "Ankle Exoskeleton Gait (162 strides)",
          n: 162,
          unit: "assisted strides",
          baseGood: 59,
          baseMastery: 18,
          baseDeveloping: 23,
          history: [44, 49, 53, 56, 59]
        },
        {
          id: "arm",
          label: "Upper-Limb Rehab Robot (96 reaches)",
          n: 96,
          unit: "reaching trials",
          baseGood: 68,
          baseMastery: 24,
          baseDeveloping: 8,
          history: [51, 56, 61, 65, 68]
        },
        {
          id: "wheelchair",
          label: "Powered Wheelchair Driving (48 segments)",
          n: 48,
          unit: "driving segments",
          baseGood: 72,
          baseMastery: 26,
          baseDeveloping: 2,
          history: [55, 60, 66, 69, 72]
        },
        {
          id: "nonexo",
          label: "Non-Exo Sit-to-Stand (60 reps)",
          n: 60,
          unit: "sit-to-stand reps",
          baseGood: 54,
          baseMastery: 15,
          baseDeveloping: 31,
          history: [39, 43, 47, 51, 54]
        }
      ],
      phaseLenses: [
        {
          id: "early",
          label: "Early Safety Focus",
          description: "Prioritizes safe exploratory diversity, smooth loading symmetry, and conservative pacing before raising challenge."
        },
        {
          id: "late",
          label: "Late Mastery Focus",
          description: "Emphasizes consistent high-mastery blocks, sustained endurance, and community-readiness stability."
        }
      ],
      cartridges: [
        {
          id: "SESS14",
          domain: "KNEE EXO V1",
          events: 184,
          zoneLabel: "GOOD ZONE",
          goodPct: 64,
          masteryPct: 21,
          bars: [6, 7, 7, 8, 8, 7, 8, 9],
          note: "WE SPENT 64% IN THE GOOD ZONE."
        },
        {
          id: "SESS15",
          domain: "UPPER-LIMB",
          events: 204,
          zoneLabel: "HIGH MASTERY",
          goodPct: 71,
          masteryPct: 27,
          bars: [7, 7, 8, 8, 9, 9, 9, 10],
          note: "SMOOTH SYMMETRY ACROSS 204 REPS."
        },
        {
          id: "ANKL08",
          domain: "ANKLE EXO",
          events: 150,
          zoneLabel: "DEVELOPING",
          goodPct: 58,
          masteryPct: 16,
          bars: [5, 6, 6, 7, 7, 7, 8, 8],
          note: "SENSOR DRIFT CHECK ADVISED MID-RUN."
        }
      ]
    },
    hardwareIndex: [
      {
        code: "MZ-01",
        name: "Aesthetic Spinal Recovery Titanium Corset",
        spec: "2.2 mm PA12 / TPU-90A hourglass liner (11,040 tris) + 12 Ti-6Al-4V rib blades, sternal shield & 7 MR63ZZ butterfly vertebral medallions (16,440 tris); single Torx T5 / M3 fastener spec; CBSI-01 carrier.",
        licenseTier: "Enterprise Hardware License ($12,500/yr)"
      },
      {
        code: "MZ-03",
        name: "Kinetic Calibration Cuff",
        spec: "Forearm kinematic reference cuff synchronizing cleanly with MZ-04 fiducial rings and Zoe Studio wrist/arm episode segmentation.",
        licenseTier: "Clinical Device SDK ($4,800/yr)"
      },
      {
        code: "MZ-04",
        name: "Phalanx Stabilizer Rings",
        spec: "Sculptural finger orthoses integrating passive N52 Hall-flux fiducials for zero-battery finger articulation telemetry.",
        licenseTier: "Clinical Device SDK ($4,800/yr)"
      },
      {
        code: "MZ-A4",
        name: "D'Manus-5 Articulated Hand",
        spec: "28,142-triangle watertight open-hardware prosthetic/assistive hand mechanical assembly synchronized with MZ-03 & MZ-04 telemetry.",
        licenseTier: "OEM Robotics Seat ($18,000/yr)"
      },
      {
        code: "UCC-01",
        name: "Universal Core Capsule & Assistive Jewelry",
        spec: "Modular core capsule across haath phool hand harnesses, bazuband arm cuffs, 4D cuffs, and perioral/shoulder pieces bridging to ambient smart eyewear.",
        licenseTier: "Studio Platform License ($1,999/yr)"
      },
      {
        code: "MZ-09",
        name: "Prosthetic Eye Collection",
        spec: "Sculptural ocular prosthetics engineered under the stark #FFFFFF / #F5F5F5 anatomical index design grammar.",
        licenseTier: "Custom Atelier License ($45,000/yr)"
      }
    ],
    nuclideUpgrades: [
      {
        badge: "Agent Tool-Bus Defense",
        title: "1. Integrate DEADBUG + Kevlar Proxy Defenses",
        summary: "Exposes cross-server context contamination, unvalidated metadata injection, and dynamic tool-redefinition risks across agent tool buses, paired with Kevlar defensive proxy filtering, metadata stripping, and egress DLP.",
        impact: "Turns the agent stack documentation into a verifiable offensive-plus-defensive reference."
      },
      {
        badge: "Toolchain Expansion (+6)",
        title: "2. Publish ABLATION, Kevlar, CEROTTO, SafeConvert, Fieldglass & NuClide Atlas",
        summary: "Resolves the order-11 metadata collision and elevates multi-arch binary reverse engineering, timeline forensics, offline SHA-256 proof vaults, and observatory telemetry.",
        impact: "Gives security engineers one cohesive 24+ tool catalog with deterministic ordering."
      },
      {
        badge: "Behavioral Measurement Spine",
        title: "3. Anchor Methodology With Behavioral Tomography & 6D Color Framework",
        summary: "Connects empirical population sweeps to a 6-axis behavioral spectrometer (Compression, Creativity, Transparency, Warmth, Autonomy, Certainty) for detecting compliance drift.",
        impact: "Links passive infrastructure discovery with formal black-box behavioral auditing."
      },
      {
        badge: "Build Pipeline Hygiene",
        title: "4. Live VisorLog Build Exports & Decoupled Content Globs",
        summary: "Separates surveys and engagement cases cleanly at content schema level while wiring build-time public-safe VisorLog telemetry exports into static CI checks.",
        impact: "Eliminates stale seed data and runtime schema coupling."
      },
      {
        badge: "Curated Showcase Exhibits",
        title: "5. Curate Generative Instruments Without Cluttering Security Nav",
        summary: "Groups ambient generative exhibits (clock, equalizer, portal, air) into dedicated showcase routes linked from the footer rather than competing with CISO disclosure links.",
        impact: "Preserves clear orientation for vendors, CERT teams, and researchers."
      }
    ],
    dualHostArchitecture: [
      {
        layer: "nuclide-research.com (Main Security Lab)",
        host: "Static Edge / Firebase Hosting + GitHub Actions",
        rationale: "Preserves strict CSP 'self', zero CDNs, static search index, 4 RSS feeds, and automated Playwright + SHA-256 verification gates."
      },
      {
        layer: "Creative Intelligence / Zoe Portal",
        host: "Static Edge Hosting + Google Sites Full-Page Embed Portal",
        rationale: "Embeds self-contained Zoe Studio / Unified Architecture modules via Full-Page Embed alongside collaborative workspace briefings."
      },
      {
        layer: "Assistive & Open-Hardware Systems",
        host: "Dedicated Flagship + Option A IP-Locked Licensing",
        rationale: "Presents clean Anatomical Index 00-09 engineering specs while keeping proprietary geometry and binaries behind commercial licensing at /buy/."
      },
      {
        layer: "DNS & Custom Domains",
        host: "Squarespace DNS + Search Console TXT",
        rationale: "Maintains canonical domain registration while routing static edge endpoints and Google Sites subdomains via CNAME verification."
      }
    ],
    checklist: [
      {
        id: "mc-1",
        group: "NuClide IA Hygiene",
        title: "Consolidate top nav to 5 pillars & surface all orphaned governance routes",
        detail: "Promote Disclosures (/disclosures/outcomes/) to top navigation, link /policy/, /methodology/, /samples/, /about/, and /rss-cases.xml in the 3-column footer, and resolve duplicate tool order numbers."
      },
      {
        id: "mc-2",
        group: "Redirect & About Graph",
        title: "Wire legacy redirects & dedicated /about/ governance route",
        detail: "Redirect /corpus/ and /discoveries/ to /library/, /track/ to /lab/, /visorbishop/ to /tools/visorbishop/, and /engage/ + /services/ to /about/."
      },
      {
        id: "mc-3",
        group: "Security Stack Expansion",
        title: "Publish DEADBUG + Kevlar & 6 flagship security tools",
        detail: "Document agent-bus contamination defenses alongside ABLATION, Kevlar, CEROTTO, SafeConvert v1.0.0, Fieldglass Observatory, and NuClide Atlas."
      },
      {
        id: "mc-4",
        group: "Build Pipeline & Seals",
        title: "Decouple survey vs. case globs & verify SHA-256 manifests",
        detail: "Split content schemas cleanly and automate build-time public-safe VisorLog telemetry exports with deterministic reseal verification."
      },
      {
        id: "mc-5",
        group: "Zoe Qualitative Studio",
        title: "Ship Early Safety vs. Late Mastery lenses & AVAR IMU uncertainty alerts",
        detail: "Present black-box qualitative zone charts, 5-embodiment parity, and honest Allan Variance sensor-drift messaging across Zoe Box and Zoe Studio."
      },
      {
        id: "mc-6",
        group: "Dual-Host & IP Lock",
        title: "Deploy Static Edge + Google Sites Embed Portal under Option A IP Lock",
        detail: "Keep zero CDNs, strict CSP 'self', and paid-only /buy/ commercial licensing ($1,999 to $45,000/yr) verified across desktop and mobile."
      }
    ]
  };

  const CHECK_STORAGE_KEY = "nz_hub_checks_v1";
  const THEME_STORAGE_KEY = "nz_hub_theme_v1";
  const QUALITY_LABELS = ["Low", "Developing", "Good", "High Mastery"];

  const state = {
    data: FALLBACK_DATA,
    theme: "nocturnal",
    routeGroup: "all",
    routeQuery: "",
    embodimentId: "zoe-box",
    domainId: "knee",
    qualityBand: 3,
    phaseLens: "early",
    extraSteps: 0,
    instabilityCount: 1,
    imuDriftAlert: false,
    comfort: 4,
    pain: 1,
    fatigue: 2,
    cartridgeIndex: 0,
    checked: {}
  };

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function clearNode(node) {
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function clamp(val, min, max) {
    return Math.max(min, Math.min(max, val));
  }

  function loadStorage() {
    try {
      const savedTheme = localStorage.getItem(THEME_STORAGE_KEY);
      if (savedTheme === "vellum" || savedTheme === "nocturnal") {
        state.theme = savedTheme;
      }
      const rawChecks = localStorage.getItem(CHECK_STORAGE_KEY);
      if (rawChecks) {
        const parsed = JSON.parse(rawChecks);
        if (parsed && typeof parsed === "object") {
          state.checked = parsed;
        }
      }
    } catch (_err) {
      state.checked = {};
    }
  }

  function saveChecks() {
    try {
      localStorage.setItem(CHECK_STORAGE_KEY, JSON.stringify(state.checked));
    } catch (_err) {
      // Storage unavailable in restricted private modes.
    }
  }

  function applyTheme(themeName) {
    state.theme = themeName === "vellum" ? "vellum" : "nocturnal";
    document.body.setAttribute("data-theme", state.theme);
    const label = document.getElementById("themeToggleLabel");
    if (label) {
      label.textContent = state.theme === "vellum" ? "Dark" : "Light";
    }
    const metaTheme = document.querySelector('meta[name="theme-color"]');
    if (metaTheme) {
      metaTheme.setAttribute("content", state.theme === "vellum" ? "#FAF9F6" : "#09090B");
    }
    try {
      localStorage.setItem(THEME_STORAGE_KEY, state.theme);
    } catch (_err) {
      // Ignore storage failures.
    }
  }

  function renderFrontDoors() {
    const grid = document.getElementById("frontDoorsGrid");
    if (!grid) return;
    clearNode(grid);

    state.data.frontDoors.forEach((door) => {
      const card = el("article", "hub-card hub-door-card");
      const top = el("div");
      top.appendChild(el("span", "hub-mono-tag hub-mb-md", door.badge));
      top.appendChild(el("h3", "", door.title));
      top.appendChild(el("p", "hub-door-meta", door.brand + " | " + door.domain));
      top.appendChild(el("p", "hub-prose", door.summary));

      const ul = el("ul", "hub-bullet-list");
      door.highlights.forEach((item) => {
        ul.appendChild(el("li", "", item));
      });
      top.appendChild(ul);
      card.appendChild(top);

      const link = el("a", "zs-btn zs-btn-ghost", door.targetLabel);
      link.setAttribute("href", door.targetHref);
      link.setAttribute("target", "_blank");
      link.setAttribute("rel", "noopener noreferrer");
      card.appendChild(link);
      grid.appendChild(card);
    });
  }

  function renderRoutePills() {
    const container = document.getElementById("routeFilterPills");
    if (!container) return;
    clearNode(container);

    const groups = ["all", "Main nav", "Footer", "Orphaned", "System"];
    groups.forEach((grp) => {
      const count = grp === "all"
        ? state.data.routes.length
        : state.data.routes.filter((r) => r.group === grp).length;
      const label = (grp === "all" ? "All" : grp) + " (" + count + ")";
      const btn = el("button", "hub-pill" + (state.routeGroup === grp ? " is-active" : ""), label);
      btn.setAttribute("type", "button");
      btn.setAttribute("data-route-group", grp);
      btn.setAttribute("aria-pressed", state.routeGroup === grp ? "true" : "false");
      btn.addEventListener("click", () => {
        state.routeGroup = grp;
        renderRoutePills();
        renderRouteTable();
      });
      container.appendChild(btn);
    });
  }

  function statusChipClass(group) {
    if (group === "Main nav") return "hub-status-chip hub-status-main";
    if (group === "Footer") return "hub-status-chip hub-status-footer";
    if (group === "Orphaned") return "hub-status-chip hub-status-orphaned";
    return "hub-status-chip hub-status-system";
  }

  function renderRouteTable() {
    const tbody = document.getElementById("routeTableBody");
    const badge = document.getElementById("routeCountBadge");
    if (!tbody || !badge) return;
    clearNode(tbody);

    const q = state.routeQuery.trim().toLowerCase();
    const filtered = state.data.routes.filter((item) => {
      const groupOk = state.routeGroup === "all" || item.group === state.routeGroup;
      if (!groupOk) return false;
      if (!q) return true;
      const hay = [item.route, item.title, item.summary, item.target, item.action, item.nav]
        .join(" ")
        .toLowerCase();
      return hay.includes(q);
    });

    badge.textContent = filtered.length + " of " + state.data.routes.length + " routes shown";

    if (filtered.length === 0) {
      const tr = el("tr");
      const td = el("td", "", "No routes match the active filter and search query.");
      td.setAttribute("colspan", "4");
      tr.appendChild(td);
      tbody.appendChild(tr);
      return;
    }

    filtered.forEach((item) => {
      const tr = el("tr");

      const tdRoute = el("td");
      tdRoute.appendChild(el("code", "", item.route));
      tr.appendChild(tdRoute);

      const tdTitle = el("td");
      tdTitle.appendChild(el("strong", "", item.title));
      tdTitle.appendChild(el("p", "hub-muted-note", item.summary));
      tr.appendChild(tdTitle);

      const tdNav = el("td");
      tdNav.appendChild(el("span", statusChipClass(item.group), item.nav));
      tr.appendChild(tdNav);

      const tdTarget = el("td");
      tdTarget.appendChild(el("strong", "", "Target: " + item.target));
      tdTarget.appendChild(el("p", "hub-muted-note", item.action));
      tr.appendChild(tdTarget);

      tbody.appendChild(tr);
    });
  }

  function computeQualitativeReadout() {
    const domains = state.data.zoeStudio.domains;
    const domain = domains.find((d) => d.id === state.domainId) || domains[0];
    const qualityOffset = (state.qualityBand - 3) * 8;
    const lensBonus = state.phaseLens === "late" ? 4 : -2;
    const comfortBonus = (state.comfort - 3) * 3;
    const burdenPenalty = (state.pain * 3) + (state.fatigue * 2) + (state.instabilityCount * 2);
    const driftPenalty = state.imuDriftAlert ? 5 : 0;

    const goodZone = clamp(domain.baseGood + qualityOffset + lensBonus + comfortBonus - burdenPenalty - driftPenalty, 22, 92);
    const masteryZone = clamp(domain.baseMastery + qualityOffset + (state.phaseLens === "late" ? 5 : -3) - Math.floor(burdenPenalty / 2), 6, goodZone - 6);
    const developingZone = clamp(100 - goodZone, 4, 78);
    const sessionIndex = clamp(Math.round((goodZone * 0.65) + (masteryZone * 0.35)), 18, 94);
    const totalEvents = domain.n + state.extraSteps;

    const trend = domain.history.slice(0, 4).concat([goodZone]);

    return {
      domain,
      totalEvents,
      developingZone,
      goodZone,
      masteryZone,
      sessionIndex,
      trend
    };
  }

  function renderEmbodiments() {
    const bar = document.getElementById("embodimentGrid");
    const detail = document.getElementById("embodimentDetailCard");
    if (!bar || !detail) return;
    clearNode(bar);
    clearNode(detail);

    const list = state.data.zoeStudio.embodiments;
    list.forEach((emb) => {
      const isActive = emb.id === state.embodimentId;
      const btn = el("button", "hub-pill" + (isActive ? " is-active" : ""), emb.name);
      btn.setAttribute("type", "button");
      btn.setAttribute("data-embodiment", emb.id);
      btn.setAttribute("aria-pressed", isActive ? "true" : "false");
      btn.addEventListener("click", () => {
        state.embodimentId = emb.id;
        renderEmbodiments();
        renderDialogue();
      });
      bar.appendChild(btn);
    });

    const active = list.find((e) => e.id === state.embodimentId) || list[0];
    detail.appendChild(el("span", "hub-mono-tag hub-mb-md", active.platform + " | " + active.transport));
    detail.appendChild(el("h3", "", active.name));
    detail.appendChild(el("p", "hub-prose", active.role));
  }

  function renderDomainSelect() {
    const select = document.getElementById("domainSelect");
    if (!select) return;
    clearNode(select);
    state.data.zoeStudio.domains.forEach((dom) => {
      const opt = el("option", "", dom.label);
      opt.setAttribute("value", dom.id);
      if (dom.id === state.domainId) opt.selected = true;
      select.appendChild(opt);
    });
  }

  function renderPhaseLenses() {
    const group = document.getElementById("phaseLensGroup");
    const note = document.getElementById("phaseLensNote");
    if (!group || !note) return;
    clearNode(group);

    state.data.zoeStudio.phaseLenses.forEach((lens) => {
      const isActive = lens.id === state.phaseLens;
      const btn = el("button", "hub-pill" + (isActive ? " is-active" : ""), lens.label);
      btn.setAttribute("type", "button");
      btn.setAttribute("data-phase-lens", lens.id);
      btn.setAttribute("aria-pressed", isActive ? "true" : "false");
      btn.addEventListener("click", () => {
        state.phaseLens = lens.id;
        renderPhaseLenses();
        refreshStudioOutputs();
      });
      group.appendChild(btn);
      if (isActive) {
        note.textContent = lens.description;
      }
    });
  }

  function renderSvgCoverageChart(metrics) {
    const svg = document.getElementById("zoeCoverageSvg");
    if (!svg) return;
    clearNode(svg);

    const ns = "http://www.w3.org/2000/svg";
    const isVellum = state.theme === "vellum";
    const inkColor = isVellum ? "#09090B" : "#F4F4F5";
    const mutedColor = isVellum ? "#52525B" : "#A1A1AA";
    const gridColor = isVellum ? "rgba(9,9,11,0.12)" : "rgba(255,255,255,0.12)";

    const rows = [
      { label: "Developing Band", pct: metrics.developingZone, fill: isVellum ? "#92400E" : "#FBBF24" },
      { label: "Good Autonomy Zone", pct: metrics.goodZone, fill: isVellum ? "#0F766E" : "#2DD4BF" },
      { label: "High Mastery Band", pct: metrics.masteryZone, fill: isVellum ? "#047857" : "#34D399" },
      { label: "Session Index", pct: metrics.sessionIndex, fill: isVellum ? "#BE123C" : "#E11D48" }
    ];

    const startX = 148;
    const maxWidth = 250;

    rows.forEach((row, idx) => {
      const y = 24 + (idx * 40);

      const txt = document.createElementNS(ns, "text");
      txt.setAttribute("x", "12");
      txt.setAttribute("y", String(y + 15));
      txt.setAttribute("fill", inkColor);
      txt.setAttribute("font-size", "12");
      txt.setAttribute("font-family", "Inter, sans-serif");
      txt.textContent = row.label;
      svg.appendChild(txt);

      const track = document.createElementNS(ns, "rect");
      track.setAttribute("x", String(startX));
      track.setAttribute("y", String(y + 2));
      track.setAttribute("width", String(maxWidth));
      track.setAttribute("height", "18");
      track.setAttribute("rx", "6");
      track.setAttribute("fill", gridColor);
      svg.appendChild(track);

      const bar = document.createElementNS(ns, "rect");
      bar.setAttribute("x", String(startX));
      bar.setAttribute("y", String(y + 2));
      bar.setAttribute("width", String(Math.round((row.pct / 100) * maxWidth)));
      bar.setAttribute("height", "18");
      bar.setAttribute("rx", "6");
      bar.setAttribute("fill", row.fill);
      svg.appendChild(bar);

      const val = document.createElementNS(ns, "text");
      val.setAttribute("x", String(startX + maxWidth + 10));
      val.setAttribute("y", String(y + 15));
      val.setAttribute("fill", mutedColor);
      val.setAttribute("font-size", "12");
      val.setAttribute("font-family", "JetBrains Mono, monospace");
      val.textContent = row.pct + "%";
      svg.appendChild(val);
    });
  }

  function renderCanvasTrajectory(metrics) {
    const canvas = document.getElementById("zoeTrajectoryCanvas");
    if (!canvas || !canvas.getContext) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const w = canvas.width;
    const h = canvas.height;
    const isVellum = state.theme === "vellum";
    const bg = isVellum ? "#F3F2EE" : "#111116";
    const grid = isVellum ? "rgba(9,9,11,0.14)" : "rgba(255,255,255,0.14)";
    const ink = isVellum ? "#09090B" : "#F4F4F5";
    const muted = isVellum ? "#52525B" : "#A1A1AA";
    const lineColor = isVellum ? "#0F766E" : "#2DD4BF";
    const pointColor = isVellum ? "#BE123C" : "#FB7185";

    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);

    const padLeft = 42;
    const padRight = 22;
    const padTop = 20;
    const padBottom = 30;
    const plotW = w - padLeft - padRight;
    const plotH = h - padTop - padBottom;

    ctx.strokeStyle = grid;
    ctx.lineWidth = 1;
    [25, 50, 75, 100].forEach((tick) => {
      const y = padTop + plotH - ((tick / 100) * plotH);
      ctx.beginPath();
      ctx.moveTo(padLeft, y);
      ctx.lineTo(w - padRight, y);
      ctx.stroke();

      ctx.fillStyle = muted;
      ctx.font = "11px monospace";
      ctx.fillText(tick + "%", 6, y + 4);
    });

    const pts = metrics.trend.map((val, i) => {
      const x = padLeft + (i * (plotW / (metrics.trend.length - 1)));
      const y = padTop + plotH - ((clamp(val, 0, 100) / 100) * plotH);
      return { x, y, val, label: i === metrics.trend.length - 1 ? "Now" : "S" + (i + 1) };
    });

    ctx.strokeStyle = lineColor;
    ctx.lineWidth = 3;
    ctx.beginPath();
    pts.forEach((p, idx) => {
      if (idx === 0) ctx.moveTo(p.x, p.y);
      else ctx.lineTo(p.x, p.y);
    });
    ctx.stroke();

    pts.forEach((p, idx) => {
      ctx.fillStyle = idx === pts.length - 1 ? pointColor : lineColor;
      ctx.beginPath();
      ctx.arc(p.x, p.y, 5, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = ink;
      ctx.font = "11px sans-serif";
      ctx.fillText(p.label, p.x - 10, h - 10);
      ctx.fillText(p.val + "%", p.x - 12, p.y - 9);
    });
  }

  function renderDialogue() {
    const grid = document.getElementById("dialogueGrid");
    if (!grid) return;
    clearNode(grid);

    const m = computeQualitativeReadout();
    const emb = state.data.zoeStudio.embodiments.find((e) => e.id === state.embodimentId) || state.data.zoeStudio.embodiments[0];
    const lensObj = state.data.zoeStudio.phaseLenses.find((l) => l.id === state.phaseLens) || state.data.zoeStudio.phaseLenses[0];

    const driftMessage = state.imuDriftAlert
      ? "Our shank IMU showed thermal Allan Variance drift mid-block, so we widened the confidence band on the latest interval."
      : "Allan Variance checks remain nominal across " + emb.name + " sensors with " + state.instabilityCount + " flagged instability event(s).";

    const nextChoice = state.pain >= 3 || state.fatigue >= 4
      ? "Because pain is " + state.pain + "/5 and fatigue is " + state.fatigue + "/5, we can pause for a rest check or soften assist resistance before continuing."
      : "Under " + lensObj.label + ", we can keep this pace for one more block or explore a mild cadence increase if comfort stays " + state.comfort + "/5.";

    const steps = [
      {
        heading: "1. Observe",
        body: "We completed " + m.totalEvents + " " + m.domain.unit + " via " + emb.name + "; " + m.goodZone + "% fell in the Good Zone and " + m.masteryZone + "% in High Mastery."
      },
      {
        heading: "2. Summarize",
        body: driftMessage + " Comfort is " + state.comfort + "/5 with " + m.sessionIndex + "% overall session readiness."
      },
      {
        heading: "3. Open Choices",
        body: nextChoice + " Zoe advises only and never overrides clinician or operator control."
      }
    ];

    steps.forEach((step) => {
      const box = el("article", "hub-dialogue-step");
      box.appendChild(el("h4", "", step.heading));
      box.appendChild(el("p", "", step.body));
      grid.appendChild(box);
    });
  }

  function renderC64Console() {
    const pre = document.getElementById("c64ConsolePre");
    if (!pre) return;
    const carts = state.data.zoeStudio.cartridges;
    const cart = carts[state.cartridgeIndex % carts.length];

    const barLines = cart.bars.map((count, i) => {
      const filled = "#".repeat(count);
      const empty = ".".repeat(10 - count);
      return "B" + (i + 1) + " [" + filled + empty + "]";
    });

    const lines = [
      "**** ZOE 64 CONSOLE (40-COL) ****",
      "SLOT: " + cart.id + "  DOMAIN: " + cart.domain,
      "EVENTS: " + cart.events + "   STATUS: " + cart.zoneLabel,
      "GOOD ZONE: " + cart.goodPct + "%   MASTERY: " + cart.masteryPct + "%",
      "",
      "  " + barLines[0] + "   " + barLines[4],
      "  " + barLines[1] + "   " + barLines[5],
      "  " + barLines[2] + "   " + barLines[6],
      "  " + barLines[3] + "   " + barLines[7],
      "",
      "ZOE: " + cart.note,
      "READY."
    ];
    pre.textContent = lines.join("\n");
  }

  function refreshStudioOutputs() {
    const metrics = computeQualitativeReadout();
    renderSvgCoverageChart(metrics);
    renderCanvasTrajectory(metrics);
    renderDialogue();
  }

  function renderHardwareAndUpgrades() {
    const tbody = document.getElementById("hardwareTableBody");
    const upgradesGrid = document.getElementById("nuclideUpgradesGrid");
    if (tbody) {
      clearNode(tbody);
      state.data.hardwareIndex.forEach((row) => {
        const tr = el("tr");
        const tdCode = el("td");
        tdCode.appendChild(el("code", "", row.code));
        tr.appendChild(tdCode);
        tr.appendChild(el("td", "", row.name));
        tr.appendChild(el("td", "", row.spec));
        const tdLic = el("td");
        const a = el("a", "zs-btn zs-btn-quiet zs-btn-compact", row.licenseTier);
        a.setAttribute("href", "https://nuclide-research.com/buy/");
        a.setAttribute("target", "_blank");
        a.setAttribute("rel", "noopener noreferrer");
        tdLic.appendChild(a);
        tr.appendChild(tdLic);
        tbody.appendChild(tr);
      });
    }

    if (upgradesGrid) {
      clearNode(upgradesGrid);
      state.data.nuclideUpgrades.forEach((upg) => {
        const card = el("article", "hub-card");
        card.appendChild(el("span", "hub-mono-tag hub-mb-md", upg.badge));
        card.appendChild(el("h4", "", upg.title));
        card.appendChild(el("p", "hub-prose", upg.summary));
        card.appendChild(el("p", "hub-muted-note", "Impact: " + upg.impact));
        upgradesGrid.appendChild(card);
      });
    }
  }

  function renderDualHostAndChecklist() {
    const tbody = document.getElementById("dualHostTableBody");
    if (tbody) {
      clearNode(tbody);
      state.data.dualHostArchitecture.forEach((row) => {
        const tr = el("tr");
        tr.appendChild(el("td", "", row.layer));
        tr.appendChild(el("td", "", row.host));
        tr.appendChild(el("td", "", row.rationale));
        tbody.appendChild(tr);
      });
    }

    const listEl = document.getElementById("checklistItems");
    const badge = document.getElementById("checklistBadge");
    const prog = document.getElementById("checklistProgress");
    if (!listEl || !badge || !prog) return;
    clearNode(listEl);

    const items = state.data.checklist;
    const done = items.filter((it) => Boolean(state.checked[it.id])).length;
    const pct = items.length ? Math.round((done / items.length) * 100) : 0;

    badge.textContent = done + " / " + items.length + " Complete (" + pct + "%)";
    prog.setAttribute("value", String(pct));
    prog.textContent = pct + "%";

    items.forEach((item) => {
      const checked = Boolean(state.checked[item.id]);
      const label = el("label", "hub-check-label" + (checked ? " is-checked" : ""));
      const input = el("input", "hub-check-input");
      input.setAttribute("type", "checkbox");
      input.setAttribute("data-check-id", item.id);
      input.checked = checked;
      input.addEventListener("change", () => {
        state.checked[item.id] = input.checked;
        saveChecks();
        renderDualHostAndChecklist();
      });

      const body = el("span");
      body.appendChild(el("span", "hub-check-group", item.group));
      body.appendChild(el("span", "hub-check-title", item.title));
      body.appendChild(el("span", "hub-check-detail", item.detail));

      label.appendChild(input);
      label.appendChild(body);
      listEl.appendChild(label);
    });
  }

  function wireControls() {
    const themeBtn = document.getElementById("themeToggle");
    if (themeBtn) {
      themeBtn.addEventListener("click", () => {
        applyTheme(state.theme === "vellum" ? "nocturnal" : "vellum");
        refreshStudioOutputs();
      });
    }

    const routeSearch = document.getElementById("routeSearch");
    if (routeSearch) {
      routeSearch.addEventListener("input", () => {
        state.routeQuery = routeSearch.value;
        renderRouteTable();
      });
    }

    const domainSelect = document.getElementById("domainSelect");
    if (domainSelect) {
      domainSelect.addEventListener("change", () => {
        state.domainId = domainSelect.value;
        state.extraSteps = 0;
        refreshStudioOutputs();
      });
    }

    const qualitySlider = document.getElementById("qualitySlider");
    const qualityLabel = document.getElementById("qualityValueLabel");
    if (qualitySlider && qualityLabel) {
      qualitySlider.addEventListener("input", () => {
        state.qualityBand = Number(qualitySlider.value) || 3;
        qualityLabel.textContent = QUALITY_LABELS[state.qualityBand - 1] || "Good";
        refreshStudioOutputs();
      });
    }

    const btnAddSteps = document.getElementById("btnAddSteps");
    if (btnAddSteps) {
      btnAddSteps.addEventListener("click", () => {
        state.extraSteps += 20;
        refreshStudioOutputs();
      });
    }

    const btnFlagInstab = document.getElementById("btnFlagInstability");
    if (btnFlagInstab) {
      btnFlagInstab.addEventListener("click", () => {
        state.instabilityCount += 1;
        btnFlagInstab.textContent = "Flag Instability (" + state.instabilityCount + ")";
        refreshStudioOutputs();
      });
    }

    const btnDrift = document.getElementById("btnToggleImuDrift");
    if (btnDrift) {
      btnDrift.addEventListener("click", () => {
        state.imuDriftAlert = !state.imuDriftAlert;
        btnDrift.textContent = "AVAR Drift Alert: " + (state.imuDriftAlert ? "Active" : "Off");
        refreshStudioOutputs();
      });
    }

    [
      { id: "comfortSlider", valId: "comfortVal", key: "comfort" },
      { id: "painSlider", valId: "painVal", key: "pain" },
      { id: "fatigueSlider", valId: "fatigueVal", key: "fatigue" }
    ].forEach((cfg) => {
      const input = document.getElementById(cfg.id);
      const valSpan = document.getElementById(cfg.valId);
      if (input && valSpan) {
        input.addEventListener("input", () => {
          state[cfg.key] = Number(input.value) || 0;
          valSpan.textContent = String(state[cfg.key]);
          refreshStudioOutputs();
        });
      }
    });

    const btnCycle = document.getElementById("btnCycleCartridge");
    if (btnCycle) {
      btnCycle.addEventListener("click", () => {
        state.cartridgeIndex = (state.cartridgeIndex + 1) % state.data.zoeStudio.cartridges.length;
        renderC64Console();
      });
    }

    const resetBtn = document.getElementById("resetChecklistBtn");
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        state.checked = {};
        saveChecks();
        renderDualHostAndChecklist();
      });
    }
  }

  function renderAll() {
    applyTheme(state.theme);
    renderFrontDoors();
    renderRoutePills();
    renderRouteTable();
    renderEmbodiments();
    renderDomainSelect();
    renderPhaseLenses();
    renderC64Console();
    refreshStudioOutputs();
    renderHardwareAndUpgrades();
    renderDualHostAndChecklist();
  }

  async function bootstrap() {
    loadStorage();
    wireControls();

    if (typeof window.fetch === "function" && window.location.protocol !== "file:") {
      try {
        const res = await window.fetch("./data.json", { cache: "no-store" });
        if (res && res.ok && res.status !== 204) {
          const payload = await res.json();
          if (payload && Array.isArray(payload.routes) && payload.zoeStudio) {
            state.data = payload;
          }
        }
      } catch (_err) {
        state.data = FALLBACK_DATA;
      }
    }

    renderAll();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bootstrap);
  } else {
    bootstrap();
  }
})();
