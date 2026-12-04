(function (global) {
  "use strict";

  const PType = Object.freeze({
    KNEE_GAIT: 0,
    ANKLE_GAIT: 1,
    ARM_REACH: 2,
    WC_DRIVE: 3,
    TASK_WALK_CARRY_PLACE: 4
  });

  const PTYPE_NAMES = Object.freeze([
    "knee_gait",
    "ankle_gait",
    "arm_reach",
    "wc_drive",
    "task_walk_carry_place"
  ]);

  const PTYPE_LABELS = Object.freeze([
    "KneeExo_V5",
    "AnkleExo_A1",
    "ArmRobot_R1",
    "Powered Wheelchair (wc_drive)",
    "Coupled Walk + Carry"
  ]);

  const RehabPhase = Object.freeze({
    UNKNOWN: 0,
    EARLY: 1,
    MIDDLE: 2,
    LATE: 3
  });

  const PHASE_NAMES = Object.freeze(["unknown", "early", "middle", "late"]);

  const AdvisoryLevel = Object.freeze({
    GREEN: 0,
    YELLOW: 1,
    RED: 2
  });

  const LEVEL_NAMES = Object.freeze(["GREEN", "YELLOW", "RED"]);

  const CONSTITUTIONAL_FLAGS = Object.freeze({
    advisory_only: true,
    clinical_action_authorized: false,
    cure_claim: false,
    wet_lab_validation_required: true,
    sentience_claimed: false,
    zoe_clone_claimed: false,
    l5_agi_qualified: false,
    actuator_command_issued: false
  });

  function clamp01(x) {
    if (x < 0.0) return 0.0;
    if (x > 1.0) return 1.0;
    return x;
  }

  function clampRange(x, lo, hi) {
    if (x < lo) return lo;
    if (x > hi) return hi;
    return x;
  }

  function isFiniteNumber(v) {
    return typeof v === "number" && Number.isFinite(v);
  }

  function normalizePhase(phase) {
    if (typeof phase === "string") {
      const idx = PHASE_NAMES.indexOf(phase.toLowerCase());
      return idx >= 0 ? idx : RehabPhase.EARLY;
    }
    if (typeof phase === "number" && Number.isInteger(phase) && phase >= 0 && phase <= 3) {
      return phase;
    }
    return RehabPhase.EARLY;
  }

  function phaseToScoringGroup(phase) {
    const p = normalizePhase(phase);
    if (p === RehabPhase.MIDDLE) return "middle";
    if (p === RehabPhase.LATE) return "late";
    return "early";
  }

  function normalizePType(pType) {
    if (typeof pType === "string") {
      const idx = PTYPE_NAMES.indexOf(pType);
      if (idx >= 0) return idx;
    }
    if (typeof pType === "number" && Number.isInteger(pType) && pType >= 0 && pType <= 4) {
      return pType;
    }
    return PType.ARM_REACH;
  }

  function halton(index, base) {
    let r = 0.0;
    let f = 1.0 / base;
    let i = index;
    while (i > 0) {
      r += f * (i % base);
      i = Math.floor(i / base);
      f /= base;
    }
    return r;
  }

  function invNormal(u) {
    const p = Math.min(0.999, Math.max(0.001, u));
    const a1 = -39.6968302866538;
    const a2 = 220.946098424521;
    const a3 = -275.928510446969;
    const a4 = 138.357751867269;
    const a5 = -30.6647980661472;
    const a6 = 2.50662827745924;
    const b1 = -54.4760987982241;
    const b2 = 161.585836858041;
    const b3 = -155.698979859887;
    const b4 = 66.8013118877197;
    const b5 = -13.2806815528857;
    const c1 = -0.00778489400243029;
    const c2 = -0.322396458041136;
    const c3 = -2.40075827716184;
    const c4 = -2.54973253934373;
    const c5 = 4.37466414146497;
    const c6 = 2.93816398269878;
    const d1 = 0.00778469570904146;
    const d2 = 0.32246712907004;
    const d3 = 2.445134137143;
    const d4 = 3.75440866190742;
    const pLow = 0.02425;
    const pHigh = 1.0 - pLow;
    let q;
    let r;
    if (p < pLow) {
      q = Math.sqrt(-2.0 * Math.log(p));
      return (
        (((((c1 * q + c2) * q + c3) * q + c4) * q + c5) * q + c6) /
        ((((d1 * q + d2) * q + d3) * q + d4) * q + 1.0)
      );
    }
    if (p <= pHigh) {
      q = p - 0.5;
      r = q * q;
      return (
        ((((((a1 * r + a2) * r + a3) * r + a4) * r + a5) * r + a6) * q) /
        (((((b1 * r + b2) * r + b3) * r + b4) * r + b5) * r + 1.0)
      );
    }
    q = Math.sqrt(-2.0 * Math.log(1.0 - p));
    return (
      -(((((c1 * q + c2) * q + c3) * q + c4) * q + c5) * q + c6) /
      ((((d1 * q + d2) * q + d3) * q + d4) * q + 1.0)
    );
  }

  function invalidResult(instabilityEvent) {
    return {
      valid: false,
      p: 0.0,
      linear_p: 0.0,
      gate: 0.0,
      instability_event: Boolean(instabilityEvent),
      status: "data incomplete",
      components: []
    };
  }

  // Modality 0: knee_gait (KneeExo_V5)
  function scoreKnee(ep) {
    const inst = Boolean(ep && (ep.stumble_event || ep.overload_event));
    if (
      !ep ||
      !ep.valid_sensors ||
      !isFiniteNumber(ep.stance_stability) ||
      !isFiniteNumber(ep.swing_flexion_score) ||
      !isFiniteNumber(ep.user_torque_share) ||
      !isFiniteNumber(ep.m_star) ||
      !isFiniteNumber(ep.symmetry) ||
      !isFiniteNumber(ep.comfort) ||
      !isFiniteNumber(ep.max_assist_torque) ||
      !isFiniteNumber(ep.pain) ||
      ep.max_assist_torque < 0.0
    ) {
      return invalidResult(inst);
    }

    const s_stance = clamp01(ep.stance_stability);
    const s_flex = clamp01(ep.swing_flexion_score);
    const s_effort = Math.exp(-Math.abs(clamp01(ep.user_torque_share) - clamp01(ep.m_star)) / 0.22);
    const s_sym = clamp01(ep.symmetry);
    const s_comfort = 0.5 * clamp01(ep.comfort) + 0.5 * (1.0 - clamp01(ep.pain));

    const grp = phaseToScoringGroup(ep.rehab_phase);
    let wStance = 0.25;
    let wFlex = 0.20;
    let wEffort = 0.15;
    let wSym = 0.20;
    let wComfort = 0.20;
    if (grp === "middle") {
      wFlex = 0.22;
      wEffort = 0.20;
      wComfort = 0.13;
    } else if (grp === "late") {
      wFlex = 0.22;
      wEffort = 0.23;
      wComfort = 0.10;
    }

    const linear_p =
      wStance * s_stance +
      wFlex * s_flex +
      wEffort * s_effort +
      wSym * s_sym +
      wComfort * s_comfort;

    let gate = 1.0;
    if (inst) {
      gate = 0.0;
    } else {
      const excess_t = ep.max_assist_torque > 0.65 ? ep.max_assist_torque - 0.65 : 0.0;
      const pain_c = clamp01(ep.pain);
      const pain_gate = pain_c <= 0.60 ? 1.0 : clamp01((1.0 - pain_c) / 0.40);
      const torque_gate = excess_t <= 0.20 ? 1.0 : Math.exp(-(excess_t - 0.20) / 0.15);
      gate = pain_gate * torque_gate;
    }

    const p = clamp01(linear_p * gate);
    return {
      valid: true,
      p,
      linear_p,
      gate,
      instability_event: inst,
      status: "ok",
      components: [
        { label: "Stance Stability", val: s_stance, weight: wStance },
        { label: "Swing Flexion", val: s_flex, weight: wFlex },
        { label: "Effort Match (m*)", val: s_effort, weight: wEffort },
        { label: "Gait Symmetry", val: s_sym, weight: wSym },
        { label: "Comfort & Pain", val: s_comfort, weight: wComfort }
      ]
    };
  }

  // Modality 1: ankle_gait (AnkleExo_A1)
  function scoreAnkle(ep) {
    const inst = Boolean(ep && (ep.drop_foot_catch || ep.overload_event));
    if (
      !ep ||
      !ep.valid_sensors ||
      !isFiniteNumber(ep.toe_clearance_score) ||
      !isFiniteNumber(ep.pushoff_timing_score) ||
      !isFiniteNumber(ep.user_torque_share) ||
      !isFiniteNumber(ep.m_star) ||
      !isFiniteNumber(ep.joint_load_norm) ||
      !isFiniteNumber(ep.comfort) ||
      !isFiniteNumber(ep.pain) ||
      ep.joint_load_norm < 0.0
    ) {
      return invalidResult(inst);
    }

    const s_clear = clamp01(ep.toe_clearance_score);
    const s_push = clamp01(ep.pushoff_timing_score);
    const s_effort = Math.exp(-Math.abs(clamp01(ep.user_torque_share) - clamp01(ep.m_star)) / 0.22);
    const excess_load = ep.joint_load_norm > 0.65 ? ep.joint_load_norm - 0.65 : 0.0;
    const s_load = Math.exp(-excess_load / 0.20);
    const s_comfort = 0.5 * clamp01(ep.comfort) + 0.5 * (1.0 - clamp01(ep.pain));

    const grp = phaseToScoringGroup(ep.rehab_phase);
    let wClear = 0.28;
    let wPush = 0.22;
    let wEffort = 0.15;
    let wLoad = 0.15;
    let wComfort = 0.20;
    if (grp === "middle") {
      wPush = 0.25;
      wEffort = 0.20;
      wLoad = 0.15;
      wComfort = 0.12;
    } else if (grp === "late") {
      wPush = 0.27;
      wEffort = 0.22;
      wLoad = 0.13;
      wComfort = 0.10;
    }

    const linear_p =
      wClear * s_clear +
      wPush * s_push +
      wEffort * s_effort +
      wLoad * s_load +
      wComfort * s_comfort;

    let gate = 1.0;
    if (inst) {
      gate = 0.0;
    } else {
      const pain_c = clamp01(ep.pain);
      const pain_gate = pain_c <= 0.60 ? 1.0 : clamp01((1.0 - pain_c) / 0.40);
      const load_gate = excess_load <= 0.20 ? 1.0 : Math.exp(-(excess_load - 0.20) / 0.15);
      gate = pain_gate * load_gate;
    }

    const p = clamp01(linear_p * gate);
    return {
      valid: true,
      p,
      linear_p,
      gate,
      instability_event: inst,
      status: "ok",
      components: [
        { label: "Toe Clearance", val: s_clear, weight: wClear },
        { label: "Push-Off Timing", val: s_push, weight: wPush },
        { label: "Effort Match (m*)", val: s_effort, weight: wEffort },
        { label: "Joint Load Safety", val: s_load, weight: wLoad },
        { label: "Comfort & Pain", val: s_comfort, weight: wComfort }
      ]
    };
  }

  // Modality 2: arm_reach (ArmRobot_R1)
  function scoreArm(ep) {
    const inst = Boolean(ep && ep.abort_event);
    if (
      !ep ||
      !ep.valid_sensors ||
      !isFiniteNumber(ep.endpoint_error_cm) ||
      !isFiniteNumber(ep.smoothness) ||
      !isFiniteNumber(ep.user_force_share) ||
      !isFiniteNumber(ep.m_star) ||
      !isFiniteNumber(ep.compensation) ||
      !isFiniteNumber(ep.max_assist_torque) ||
      !isFiniteNumber(ep.comfort) ||
      !isFiniteNumber(ep.pain) ||
      ep.endpoint_error_cm < 0.0 ||
      ep.max_assist_torque < 0.0
    ) {
      return invalidResult(inst);
    }

    const succ = ep.task_success ? 1.0 : 0.0;
    const endpoint_acc = Math.exp(-ep.endpoint_error_cm / 2.0);
    const task_score = 0.5 * succ + 0.5 * endpoint_acc;
    const smooth_score = clamp01(ep.smoothness);
    const effort_balance = Math.exp(-Math.abs(clamp01(ep.user_force_share) - clamp01(ep.m_star)) / 0.22);
    const comp_control = 1.0 - clamp01(ep.compensation);
    const excess_t = ep.max_assist_torque > 0.65 ? ep.max_assist_torque - 0.65 : 0.0;
    const load_safety = Math.exp(-excess_t / 0.20);
    const comfort_pain = 0.5 * clamp01(ep.comfort) + 0.5 * (1.0 - clamp01(ep.pain));

    const grp = phaseToScoringGroup(ep.rehab_phase);
    let wTask = 0.25;
    let wSmooth = 0.15;
    let wEffort = 0.15;
    let wComp = 0.15;
    let wLoad = 0.10;
    let wComfort = 0.20;
    if (grp === "middle") {
      wTask = 0.28;
      wEffort = 0.18;
      wComfort = 0.14;
    } else if (grp === "late") {
      wTask = 0.30;
      wEffort = 0.20;
      wComfort = 0.10;
    }

    const linear_p =
      wTask * task_score +
      wSmooth * smooth_score +
      wEffort * effort_balance +
      wComp * comp_control +
      wLoad * load_safety +
      wComfort * comfort_pain;

    let gate = 1.0;
    if (ep.abort_event) {
      gate = 0.0;
    } else if (ep.safety_gate_enabled !== false) {
      const pain_c = clamp01(ep.pain);
      const pain_gate = pain_c <= 0.60 ? 1.0 : clamp01((1.0 - pain_c) / 0.40);
      const torque_gate = excess_t <= 0.20 ? 1.0 : Math.exp(-(excess_t - 0.20) / 0.15);
      gate = pain_gate * torque_gate;
    }

    const p = clamp01(linear_p * gate);
    return {
      valid: true,
      p,
      linear_p,
      gate,
      instability_event: inst,
      status: "ok",
      components: [
        { label: "Task & Accuracy", val: task_score, weight: wTask },
        { label: "Smoothness", val: smooth_score, weight: wSmooth },
        { label: "Effort Match (m*)", val: effort_balance, weight: wEffort },
        { label: "Trunk Isolation", val: comp_control, weight: wComp },
        { label: "Torque Safety", val: load_safety, weight: wLoad },
        { label: "Comfort & Pain", val: comfort_pain, weight: wComfort }
      ]
    };
  }

  // Modality 3: wc_drive (PoweredWheelchair)
  function scoreWheelchair(ep) {
    const hasCollision = Boolean(ep && Number.isInteger(ep.collisions) && ep.collisions > 0);
    if (
      !ep ||
      !ep.valid_sensors ||
      !isFiniteNumber(ep.distance_m) ||
      !isFiniteNumber(ep.duration_s) ||
      !isFiniteNumber(ep.path_deviation_m) ||
      !isFiniteNumber(ep.comfort) ||
      !isFiniteNumber(ep.anxiety) ||
      !isFiniteNumber(ep.fatigue) ||
      !Number.isInteger(ep.n_stops) ||
      !Number.isInteger(ep.n_jerky_events) ||
      !Number.isInteger(ep.collisions) ||
      !Number.isInteger(ep.near_collisions) ||
      !Number.isInteger(ep.therapist_interventions) ||
      !Number.isInteger(ep.avoidance_triggers) ||
      ep.duration_s <= 0.0 ||
      ep.distance_m < 0.0 ||
      ep.path_deviation_m < 0.0 ||
      ep.n_stops < 0 ||
      ep.n_jerky_events < 0 ||
      ep.collisions < 0 ||
      ep.near_collisions < 0 ||
      ep.therapist_interventions < 0 ||
      ep.avoidance_triggers < 0
    ) {
      const res = invalidResult(hasCollision);
      res.safety_score = 0.0;
      return res;
    }

    const succ = ep.task_success ? 1.0 : 0.0;
    const path_acc = Math.exp(-ep.path_deviation_m / 0.50);
    const task_score = 0.50 * succ + 0.50 * path_acc;

    const safety_score =
      ep.collisions > 0
        ? 0.0
        : Math.exp(
            -(
              0.35 * ep.near_collisions +
              0.50 * ep.therapist_interventions +
              0.15 * ep.avoidance_triggers
            )
          );

    const dist_scale = (ep.distance_m > 1.0 ? ep.distance_m : 1.0) / 10.0;
    const stops_per_10m = ep.n_stops / dist_scale;
    const jerks_per_10m = ep.n_jerky_events / dist_scale;
    const smooth_score = Math.exp(-(0.35 * stops_per_10m + 0.65 * jerks_per_10m) / 2.0);

    const dur_min = ep.duration_s > 60.0 ? ep.duration_s / 60.0 : 1.0;
    const assist_burden = (ep.therapist_interventions + 0.5 * ep.avoidance_triggers) / dur_min;
    const aut_bal = Math.exp(-assist_burden / 1.5);

    const comfort_score =
      0.40 * clamp01(ep.comfort) +
      0.30 * (1.0 - clamp01(ep.anxiety)) +
      0.30 * (1.0 - clamp01(ep.fatigue));

    const grp = phaseToScoringGroup(ep.rehab_phase);
    let wTask = 0.20;
    let wSafety = 0.30;
    let wSmooth = 0.15;
    let wAut = 0.15;
    let wComfort = 0.20;
    if (grp === "middle") {
      wTask = 0.25;
      wSafety = 0.25;
      wSmooth = 0.18;
      wAut = 0.17;
      wComfort = 0.15;
    } else if (grp === "late") {
      wTask = 0.30;
      wSafety = 0.22;
      wSmooth = 0.18;
      wAut = 0.20;
      wComfort = 0.10;
    }

    const linear_p =
      wTask * task_score +
      wSafety * safety_score +
      wSmooth * smooth_score +
      wAut * aut_bal +
      wComfort * comfort_score;

    let gate = 1.0;
    let p = clamp01(linear_p);
    let inst = false;
    if (ep.collisions > 0) {
      gate = 0.0;
      p = 0.0;
      inst = true;
    }

    return {
      valid: true,
      p,
      linear_p,
      safety_score,
      gate,
      instability_event: inst,
      status: "ok",
      components: [
        { label: "Path & Task", val: task_score, weight: wTask },
        { label: "Collision Safety", val: safety_score, weight: wSafety },
        { label: "Drive Smoothness", val: smooth_score, weight: wSmooth },
        { label: "Autonomy Balance", val: aut_bal, weight: wAut },
        { label: "Comfort / Calm", val: comfort_score, weight: wComfort }
      ]
    };
  }

  // Modality 4: task_walk_carry_place (Coupled_ADL)
  function scoreCoupled(pKnee, validKnee, pAnkle, validAnkle, pArm, validArm, lambda, validSensors) {
    if (
      !validSensors ||
      !validKnee ||
      !validAnkle ||
      !validArm ||
      !isFiniteNumber(pKnee) ||
      !isFiniteNumber(pAnkle) ||
      !isFiniteNumber(pArm) ||
      !isFiniteNumber(lambda)
    ) {
      return {
        valid: false,
        p: 0.0,
        weakest: 0,
        instability_event: false,
        status: "data incomplete",
        components: []
      };
    }

    const v0 = clamp01(pKnee);
    const v1 = clamp01(pAnkle);
    const v2 = clamp01(pArm);
    const min_v = Math.min(v0, v1, v2);
    let weakest = 2;
    if (v0 <= v1 && v0 <= v2) {
      weakest = 0;
    } else if (v1 <= v2) {
      weakest = 1;
    }

    let p = 0.0;
    let inst = false;
    if (min_v <= 0.001) {
      p = 0.0;
      inst = true;
    } else {
      const geom = Math.pow(v0 * v1 * v2, 1.0 / 3.0);
      const lam = clamp01(lambda);
      p = clamp01(Math.pow(min_v, lam) * Math.pow(geom, 1.0 - lam));
      inst = false;
    }

    return {
      valid: true,
      p,
      weakest,
      instability_event: inst,
      status: "ok",
      components: [
        { label: "KneeExo_V5 p_k", val: v0, weight: 1.0 / 3.0 },
        { label: "AnkleExo_A1 p_a", val: v1, weight: 1.0 / 3.0 },
        { label: "ArmRobot_R1 p_r", val: v2, weight: 1.0 / 3.0 },
        { label: "Weakest Limb", val: min_v, weight: clamp01(lambda) },
        { label: "Coupled ADL p", val: p, weight: 1.0 }
      ]
    };
  }

  // Normalized Swellmark Rehab Kernels (phi(0)=0, phi(1)=1)
  function buildKernel(phase, uniform) {
    if (uniform) {
      return {
        name: "phi_uniform",
        label: "phi_uniform",
        phi(tau) {
          return clamp01(tau);
        },
        phiPrime(tau) {
          return tau >= 0.0 && tau <= 1.0 ? 1.0 : 0.0;
        }
      };
    }

    const grp = phaseToScoringGroup(phase);
    if (grp === "late") {
      const tau0 = 0.55;
      const power = 2.6;
      const floor = 0.20;
      const span = 0.45;
      return {
        name: "phi_late",
        label: "\u03c6_late",
        phi(tau) {
          const x = clamp01(tau);
          return floor * x + (1.0 - floor) * (x > tau0 ? Math.pow((x - tau0) / span, power) : 0.0);
        },
        phiPrime(tau) {
          if (tau < 0.0 || tau > 1.0) return 0.0;
          if (tau <= tau0) return floor;
          return floor + (1.0 - floor) * (power / span) * Math.pow((tau - tau0) / span, power - 1.0);
        }
      };
    }

    const center = grp === "middle" ? 0.76 : 0.68;
    const steep = grp === "middle" ? 7.0 : 6.5;
    const floor = grp === "middle" ? 0.22 : 0.25;
    const sig = (x) => 1.0 / (1.0 + Math.exp(-steep * (x - center)));
    const s0 = sig(0.0);
    const s1 = sig(1.0);
    const span = s1 - s0;
    return {
      name: grp === "middle" ? "phi_mid" : "phi_early",
      label: grp === "middle" ? "\u03c6_mid" : "\u03c6_early",
      phi(tau) {
        const x = clamp01(tau);
        return floor * x + (1.0 - floor) * ((sig(x) - s0) / span);
      },
      phiPrime(tau) {
        if (tau < 0.0 || tau > 1.0) return 0.0;
        const s = sig(tau);
        return floor + (1.0 - floor) * ((steep * s * (1.0 - s)) / span);
      }
    };
  }

  // Session slice summary with strict fail-safe invalid exclusion
  function summarizeSlice(items, phase, uniform) {
    const normPhase = normalizePhase(phase);
    const kern = buildKernel(normPhase, Boolean(uniform));
    const n_total = Array.isArray(items) ? items.length : 0;
    const validValues = [];

    for (let i = 0; i < n_total; i++) {
      const item = items[i];
      if (typeof item === "number") {
        if (isFiniteNumber(item) && item >= 0.0 && item <= 1.0) {
          validValues.push(item);
        }
      } else if (item && item.valid === true && isFiniteNumber(item.p) && item.p >= 0.0 && item.p <= 1.0) {
        validValues.push(item.p);
      }
    }

    const n_valid = validValues.length;
    const incomplete_count = n_total - n_valid;
    const data_incomplete = incomplete_count > 0 || n_valid === 0;
    const valid_coverage = n_total > 0 ? n_valid / n_total : 0.0;

    if (n_valid === 0) {
      return {
        phase: PHASE_NAMES[normPhase],
        phaseCode: normPhase,
        kernName: kern.name,
        kernLabel: kern.label,
        ps: [],
        n_total,
        n_valid: 0,
        incomplete_count,
        valid_coverage: 0.0,
        mean_p: 0.0,
        k_phi: 0.0,
        a50: 0.0,
        a70: 0.0,
        a85: 0.0,
        data_incomplete: true,
        status: "data incomplete",
        ...CONSTITUTIONAL_FLAGS
      };
    }

    let sumP = 0.0;
    let sumK = 0.0;
    let c50 = 0;
    let c70 = 0;
    let c85 = 0;
    for (let i = 0; i < n_valid; i++) {
      const v = validValues[i];
      sumP += v;
      sumK += kern.phi(v);
      if (v > 0.50) c50++;
      if (v > 0.70) c70++;
      if (v > 0.85) c85++;
    }

    return {
      phase: PHASE_NAMES[normPhase],
      phaseCode: normPhase,
      kernName: kern.name,
      kernLabel: kern.label,
      ps: validValues,
      n_total,
      n_valid,
      incomplete_count,
      valid_coverage,
      mean_p: sumP / n_valid,
      k_phi: sumK / n_valid,
      a50: c50 / n_valid,
      a70: c70 / n_valid,
      a85: c85 / n_valid,
      data_incomplete,
      status: data_incomplete ? "data incomplete" : "ok",
      ...CONSTITUTIONAL_FLAGS
    };
  }

  // Fixed-capacity sliding ring buffer matching SPEC.md §5.1
  class SlidingRingBuffer {
    constructor(modality) {
      this.reset(modality);
    }

    reset(modality) {
      this.modality = normalizePType(modality !== undefined ? modality : this.modality);
      this.W =
        this.modality === PType.ARM_REACH || this.modality === PType.WC_DRIVE ? 10 : 20;
      this.pSlots = new Float64Array(20);
      this.instSlots = new Uint8Array(20);
      this.head_idx = 0;
      this.count = 0;
      this.incomplete_count = 0;
      this.last_incomplete = false;
      this.latest_instability = false;
    }

    push(p, instabilityEvent, validSensors) {
      if (!validSensors || !isFiniteNumber(p) || p < 0.0 || p > 1.0) {
        this.incomplete_count += 1;
        this.last_incomplete = true;
        return this.state();
      }
      this.pSlots[this.head_idx] = p;
      this.instSlots[this.head_idx] = instabilityEvent ? 1 : 0;
      this.head_idx = (this.head_idx + 1) % this.W;
      if (this.count < this.W) {
        this.count += 1;
      }
      this.latest_instability = Boolean(instabilityEvent);
      this.last_incomplete = false;
      return this.state();
    }

    state() {
      const warmed_up = this.count >= Math.floor(this.W / 2);
      let a50_w = 0.0;
      let a70_w = 0.0;
      let a85_w = 0.0;
      let instability_last_10 = 0;

      if (this.count > 0) {
        let c50 = 0;
        let c70 = 0;
        let c85 = 0;
        for (let i = 0; i < this.count; i++) {
          const idx = (this.head_idx - 1 - i + this.W) % this.W;
          const v = this.pSlots[idx];
          if (v > 0.50) c50++;
          if (v > 0.70) c70++;
          if (v > 0.85) c85++;
          if (i < 10 && this.instSlots[idx] === 1) {
            instability_last_10++;
          }
        }
        a50_w = c50 / this.count;
        a70_w = c70 / this.count;
        a85_w = c85 / this.count;
      }

      let safety = AdvisoryLevel.GREEN;
      if (this.count > 0) {
        if (this.latest_instability || instability_last_10 >= 2 || a50_w < 0.40) {
          safety = AdvisoryLevel.RED;
        } else if (instability_last_10 === 1 || a50_w < 0.60) {
          safety = AdvisoryLevel.YELLOW;
        }
      }

      let quality = AdvisoryLevel.GREEN;
      if (warmed_up) {
        if (a70_w < 0.30) {
          quality = AdvisoryLevel.RED;
        } else if (a70_w < 0.65) {
          quality = AdvisoryLevel.YELLOW;
        }
      }

      let progression = AdvisoryLevel.GREEN;
      if (warmed_up) {
        if (safety === AdvisoryLevel.RED || a70_w < 0.30) {
          progression = AdvisoryLevel.RED;
        } else if (safety === AdvisoryLevel.GREEN && a70_w >= 0.65 && a85_w >= 0.25) {
          progression = AdvisoryLevel.GREEN;
        } else {
          progression = AdvisoryLevel.YELLOW;
        }
      }

      const history = [];
      for (let i = this.count - 1; i >= 0; i--) {
        const idx = (this.head_idx - 1 - i + this.W) % this.W;
        history.push({
          p: this.pSlots[idx],
          instability: this.instSlots[idx] === 1
        });
      }

      return {
        modality: this.modality,
        W: this.W,
        n_valid: this.count,
        incomplete_count: this.incomplete_count,
        last_incomplete: this.last_incomplete,
        warmed_up,
        a50_w,
        a70_w,
        a85_w,
        instability_last_10,
        safety,
        quality,
        progression,
        safety_label: LEVEL_NAMES[safety],
        quality_label: LEVEL_NAMES[quality],
        progression_label: LEVEL_NAMES[progression],
        history,
        ...CONSTITUTIONAL_FLAGS
      };
    }
  }

  // Longitudinal Session Rule Engine (S1-P3) matching SPEC.md §5.2
  function evaluateRules(modality, daysWithoutMajorInstability, sessions) {
    const mod = normalizePType(modality);
    const list = Array.isArray(sessions) ? sessions : [];
    const M = list.length;

    if (M === 0) {
      return {
        S1: false,
        S2: false,
        Q1: false,
        Q2: false,
        P1: false,
        P2: false,
        P3: false,
        conjunctive_gate_passed: false,
        ...CONSTITUTIONAL_FLAGS
      };
    }

    const latest = list[M - 1];
    const latestPhase = normalizePhase(latest.rehab_phase);

    const s1Drop = M >= 2 && list[M - 2].a50 - latest.a50 >= 0.25;
    const S1 =
      latest.instability_count >= 2 ||
      latest.aborts >= 1 ||
      latest.a50 < 0.40 ||
      latest.mean_pain > 0.60 ||
      s1Drop;

    let total_n_valid = 0;
    let weighted_a50 = 0.0;
    for (let i = 0; i < M; i++) {
      total_n_valid += list[i].n_valid;
      weighted_a50 += list[i].n_valid * list[i].a50;
    }
    const pooled_a50 = total_n_valid > 0 ? weighted_a50 / total_n_valid : 0.0;
    const s2Threshold =
      mod === PType.ARM_REACH || mod === PType.WC_DRIVE ? 0.50 : 0.60;
    const S2 = total_n_valid > 100 && pooled_a50 < s2Threshold;

    const Q1 =
      (latestPhase === RehabPhase.EARLY || latestPhase === RehabPhase.UNKNOWN) &&
      M >= 2 &&
      list[M - 1].a70 < 0.30 &&
      list[M - 2].a70 < 0.30 &&
      Math.abs(list[M - 1].a70 - list[M - 2].a70) < 0.05;

    let Q2 = false;
    if (latestPhase === RehabPhase.LATE && M >= 4) {
      Q2 = true;
      for (let i = M - 4; i < M; i++) {
        const s = list[i];
        if (!(s.a70 >= 0.50 && s.a70 <= 0.70 && s.a85 < 0.20)) {
          Q2 = false;
          break;
        }
      }
    }

    let P1 = false;
    if (!S1 && !S2 && M >= 3) {
      P1 = true;
      for (let i = M - 3; i < M; i++) {
        const s = list[i];
        if (!(s.a70 > 0.70 && s.a85 > 0.30)) {
          P1 = false;
          break;
        }
      }
    }

    const conjunctive_gate_passed =
      !S1 &&
      !S2 &&
      M >= 2 &&
      list[M - 1].a70 >= 0.65 &&
      list[M - 1].mean_pain <= 0.20 &&
      list[M - 1].aborts === 0 &&
      list[M - 2].a70 >= 0.65 &&
      list[M - 2].mean_pain <= 0.20 &&
      list[M - 2].aborts === 0;

    const P2 =
      conjunctive_gate_passed &&
      (latestPhase === RehabPhase.EARLY || latestPhase === RehabPhase.UNKNOWN);

    const P3 =
      mod === PType.TASK_WALK_CARRY_PLACE &&
      !S1 &&
      !S2 &&
      daysWithoutMajorInstability >= 14 &&
      latest.a70 > 0.60 &&
      latest.instability_count === 0 &&
      latest.aborts === 0;

    return {
      S1,
      S2,
      Q1,
      Q2,
      P1,
      P2,
      P3,
      conjunctive_gate_passed,
      ...CONSTITUTIONAL_FLAGS
    };
  }

  // ASCII validation for .PBIN patient_id / session_id (0x20..0x7E, max 32 bytes)
  function encodePrintableAscii(str, fieldName) {
    const s = String(str || "");
    if (s.length > 32) {
      throw new Error(fieldName + " length exceeds 32 bytes");
    }
    const bytes = new Uint8Array(s.length);
    for (let i = 0; i < s.length; i++) {
      const code = s.charCodeAt(i);
      if (code < 0x20 || code > 0x7e) {
        throw new Error(fieldName + " contains non-printable ASCII");
      }
      bytes[i] = code;
    }
    return bytes;
  }

  // .PBIN v1 (APBF) DataView Little-Endian Encoder
  function encodePbin(opts) {
    const pType = normalizePType(opts.p_type);
    const phase = normalizePhase(opts.rehab_phase);
    const values = Array.isArray(opts.p_values) ? opts.p_values : [];
    const pidBytes = encodePrintableAscii(opts.patient_id || "", "patient_id");
    const sidBytes = encodePrintableAscii(opts.session_id || "", "session_id");
    const n = values.length;

    const totalLen = 14 + pidBytes.length + sidBytes.length + 4 * n;
    const buffer = new ArrayBuffer(totalLen);
    const view = new DataView(buffer);
    const u8 = new Uint8Array(buffer);

    // Magic "APBF"
    view.setUint8(0, 0x41);
    view.setUint8(1, 0x50);
    view.setUint8(2, 0x42);
    view.setUint8(3, 0x46);
    // Version 0x01
    view.setUint8(4, 0x01);
    view.setUint8(5, pType);
    view.setUint8(6, phase);
    view.setUint8(7, 0x00);
    view.setUint32(8, n, true);
    view.setUint8(12, pidBytes.length);
    view.setUint8(13, sidBytes.length);

    let offset = 14;
    u8.set(pidBytes, offset);
    offset += pidBytes.length;
    u8.set(sidBytes, offset);
    offset += sidBytes.length;

    for (let i = 0; i < n; i++) {
      const v = values[i];
      if (!isFiniteNumber(v) || v < 0.0 || v > 1.0) {
        throw new Error("Invalid p_value at index " + i);
      }
      view.setFloat32(offset + i * 4, v, true);
    }

    return new Uint8Array(buffer);
  }

  // .PBIN v1 (APBF) Strict Decoder
  function decodePbin(bufferLike) {
    const u8 =
      bufferLike instanceof Uint8Array
        ? bufferLike
        : new Uint8Array(bufferLike);
    if (u8.byteLength < 14) {
      throw new Error("Truncated APBF header (< 14 bytes)");
    }
    const view = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
    if (
      view.getUint8(0) !== 0x41 ||
      view.getUint8(1) !== 0x50 ||
      view.getUint8(2) !== 0x42 ||
      view.getUint8(3) !== 0x46
    ) {
      throw new Error("Invalid APBF magic");
    }
    const version = view.getUint8(4);
    if (version !== 0x01) {
      throw new Error("Unsupported APBF version");
    }
    const p_type = view.getUint8(5);
    if (p_type > 4) {
      throw new Error("Invalid p_type in APBF");
    }
    const rehab_phase = view.getUint8(6);
    if (rehab_phase > 3) {
      throw new Error("Invalid rehab_phase in APBF");
    }
    const reserved = view.getUint8(7);
    if (reserved !== 0x00) {
      throw new Error("Non-zero reserved byte in APBF");
    }
    const n = view.getUint32(8, true);
    const pidLen = view.getUint8(12);
    const sidLen = view.getUint8(13);
    if (pidLen > 32 || sidLen > 32) {
      throw new Error("Identifier length exceeds 32 bytes");
    }
    const expectedSize = 14 + pidLen + sidLen + 4 * n;
    if (u8.byteLength !== expectedSize) {
      throw new Error("APBF size mismatch");
    }

    let offset = 14;
    let patient_id = "";
    for (let i = 0; i < pidLen; i++) {
      const b = u8[offset + i];
      if (b < 0x20 || b > 0x7e) {
        throw new Error("Invalid ASCII byte in patient_id");
      }
      patient_id += String.fromCharCode(b);
    }
    offset += pidLen;

    let session_id = "";
    for (let i = 0; i < sidLen; i++) {
      const b = u8[offset + i];
      if (b < 0x20 || b > 0x7e) {
        throw new Error("Invalid ASCII byte in session_id");
      }
      session_id += String.fromCharCode(b);
    }
    offset += sidLen;

    const p_values = [];
    for (let i = 0; i < n; i++) {
      const val = view.getFloat32(offset + i * 4, true);
      if (!Number.isFinite(val) || val < 0.0 || val > 1.0) {
        throw new Error("Out-of-range float32 value in APBF");
      }
      p_values.push(val);
    }

    return {
      version,
      p_type,
      rehab_phase,
      patient_id,
      session_id,
      p_values
    };
  }

  // .P Text Format (# AUTONOMY_P_LOG v1)
  function formatPText(opts) {
    const pType = normalizePType(opts.p_type);
    const phase = normalizePhase(opts.rehab_phase);
    const pid = String(opts.patient_id || "SUBJ_0007").slice(0, 32);
    const sid = String(opts.session_id || "S04").slice(0, 32);
    const values = Array.isArray(opts.p_values) ? opts.p_values : [];

    const lines = [
      "# AUTONOMY_P_LOG v1",
      "# p_type=" + PTYPE_NAMES[pType],
      "# rehab_phase=" + PHASE_NAMES[phase],
      "# patient_id=" + pid,
      "# session_id=" + sid,
      "# count=" + values.length,
      "# advisory_only=true",
      "# clinical_action_authorized=false"
    ];

    for (let i = 0; i < values.length; i++) {
      const v = clamp01(values[i]);
      lines.push(v.toFixed(8));
    }
    return lines.join("\n") + "\n";
  }

  global.ZoeEngine = Object.freeze({
    PType,
    PTYPE_NAMES,
    PTYPE_LABELS,
    RehabPhase,
    PHASE_NAMES,
    AdvisoryLevel,
    LEVEL_NAMES,
    CONSTITUTIONAL_FLAGS,
    clamp01,
    clampRange,
    normalizePhase,
    normalizePType,
    halton,
    invNormal,
    scoreKnee,
    scoreAnkle,
    scoreArm,
    scoreWheelchair,
    scoreCoupled,
    buildKernel,
    summarizeSlice,
    SlidingRingBuffer,
    evaluateRules,
    encodePbin,
    decodePbin,
    formatPText
  });
})(typeof window !== "undefined" ? window : globalThis);
