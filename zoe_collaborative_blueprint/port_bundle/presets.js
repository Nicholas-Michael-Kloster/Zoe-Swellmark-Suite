(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.ZoeBlueprintPresets = api;
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var SESSION_PRESETS = Object.freeze([
    {
      id: "preset-knee-184",
      label: "184-Step Knee Exo (64% / 21%)",
      note: "Canonical early-phase post-stroke gait block with all sensors active.",
      summary: {
        domain: "knee_exo",
        phase: "early",
        n_events: 184,
        "A_0.50": 0.88,
        "A_0.70": 0.64,
        "A_0.85": 0.21,
        K_phi: 0.68,
        "prev_A_0.70": 0.50,
        missing_channels: []
      }
    },
    {
      id: "preset-early-missing-hr",
      label: "Early Recovery + Missing HR",
      note: "Lower baseline coverage with heart-rate telemetry unavailable.",
      summary: {
        domain: "gait",
        phase: "early",
        n_events: 96,
        "A_0.50": 0.56,
        "A_0.70": 0.34,
        "A_0.85": 0.11,
        K_phi: 0.44,
        "prev_A_0.70": 0.42,
        missing_channels: ["HR"]
      }
    },
    {
      id: "preset-late-mastery",
      label: "Late Mastery Push",
      note: "High-autonomy upper-limb block ready for therapist progression review.",
      summary: {
        domain: "arm_robot",
        phase: "late",
        n_events: 140,
        "A_0.50": 0.96,
        "A_0.70": 0.84,
        "A_0.85": 0.48,
        K_phi: 0.83,
        "prev_A_0.70": 0.78,
        missing_channels: []
      }
    },
    {
      id: "preset-zero-events",
      label: "Zero Events / Sensor Check",
      note: "Initial cart state before calibrated episodes are logged.",
      summary: {
        domain: "ankle_exo",
        phase: "early",
        n_events: 0,
        "A_0.50": 0.0,
        "A_0.70": 0.0,
        "A_0.85": 0.0,
        K_phi: 0.0,
        "prev_A_0.70": null,
        missing_channels: ["IMU", "CAN"]
      }
    }
  ]);

  var AUDIENCE_INTROS = Object.freeze({
    participant: {
      id: "participant",
      roleLabel: "Participant-Facing Introduction",
      headline: "Plain-language movement notes built around your comfort and agency",
      body:
        "Hi, I am Zoe, a software tool that helps turn movement sensor readings into plain-language session notes for you and your therapist. I can report what the sensors observed during your steps or reaches, while only you know how the effort, comfort, and fatigue actually felt. Together, you and your clinician decide what felt right and what to try next.",
      boundary: "Zoe never guesses how your body feels and never changes your device settings automatically."
    },
    therapist: {
      id: "therapist",
      roleLabel: "Therapist-Facing Introduction",
      headline: "Advisory threshold summaries with explicit sensor-dropout transparency",
      body:
        "Zoe is an advisory-only computational summary layer that maps episode telemetry onto calibrated threshold coverages (A_0.50, A_0.70, A_0.85) and phase-tuned index K_phi. When heart-rate, IMU, or CAN streams drop out, Zoe flags the gap explicitly instead of guessing so you can weigh clinical observation alongside the numbers. Every therapy progression, assist setting, and safety call remains strictly yours.",
      boundary: "Advisory clinical decision support only (clinical_action_authorized=false)."
    },
    engineer: {
      id: "engineer",
      roleLabel: "Engineer / Clinical-Tech Introduction",
      headline: "Deterministic 3-layer edge-to-retro pipeline with zero cloud dependencies",
      body:
        "Zoe implements a deterministic three-layer pipeline: Zoe Box segments CAN/serial/BLE streams into flat .P, .PBIN, .LOG, SUMMARY.txt, .P8, and JSON records; Zoe Kernel runs identical p(x) -> A_tau(p) -> K_phi(p) scoring from iPhone to Commodore 64; and Zoe Studio / Zoe 64 renders linter-checked reflections. All telemetry channels fail safely with explicit partial-data notices and zero cloud dependencies.",
      boundary: "Strict CSP self-only execution, integer half-up parity, and offline cartridge persistence."
    }
  });

  var LINTER_SAMPLES = Object.freeze({
    clean:
      "I observed 184 calibrated steps today: 64% landed in the good rehab zone (tau 0.70). Advisory summary only; let's review together how the effort and comfort felt.",
    violation:
      "You must accept mandatory escalation because Zoe is sentient, FDA approved, and cures stroke " +
      String.fromCharCode(0x2014) +
      " guaranteed recovery."
  });

  return {
    SESSION_PRESETS: SESSION_PRESETS,
    AUDIENCE_INTROS: AUDIENCE_INTROS,
    LINTER_SAMPLES: LINTER_SAMPLES
  };
});
