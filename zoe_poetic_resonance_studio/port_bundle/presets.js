/**
 * Zoe Swellmark Poetic Resonance Studio -- Zero-CDN Static Module
 * Canonical Poetry & Baseline Control Presets.
 * Dual-export UMD/IIFE for local file, HTTP, and Node.
 */
(function (root, factory) {
  "use strict";
  var api = factory();
  if (typeof module === "object" && module.exports) {
    module.exports = api;
  }
  root.ZoePresets = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var PRESETS = {
    coined: {
      title: "Coined-Word Ballad",
      subtitle: "Invented portmanteau words - Subword echo and Accessible-Volume fast-mapping",
      isMetered: true,
      text: [
        "Through gloaming mist the velverings",
        "Did skirl and glimmeridge the stone,",
        "All hushbound hung their glassy wings,",
        "Until the duskbell thrummed alone."
      ].join("\n")
    },
    lyric: {
      title: "Metered Lyric Stanza",
      subtitle: "Steady iambic pulse - Diverge across lines 1-3, Crystallize on metaphor turn",
      isMetered: true,
      text: [
        "A quiet ember keeps the frost",
        "From locking every shuttered pane,",
        "It asks no coin for what was lost,",
        "Yet turns the bitter ash to grain."
      ].join("\n")
    },
    nocturne: {
      title: "Internal-Rhyme Nocturne",
      subtitle: "Trochaic cadence and dense internal echoes - High prosodic locking and vocal motor gain",
      isMetered: true,
      text: [
        "Softly drifting, shadow shifting across the silver floor,",
        "Every spoken syllable waking echoes heard before,",
        "While the hollow midnight listens at the latched and silent door."
      ].join("\n")
    },
    prose: {
      title: "Flat Prose Baseline (Control)",
      subtitle: "Informational paraphrase - Irregular rhythm and predictable words suppress chills",
      isMetered: false,
      text: [
        "In the late afternoon some small animals moved quickly across the wet rocks near the field.",
        "They stayed very quiet for a while until a bell rang once in the distance."
      ].join("\n")
    }
  };

  return {
    PRESETS: PRESETS,
    coined: PRESETS.coined,
    lyric: PRESETS.lyric,
    nocturne: PRESETS.nocturne,
    prose: PRESETS.prose
  };
});
