//! Zoe Swellmark GAM-1 Production Autonomy Edge Stack (`zoe_edge`).
//!
//! Non-clinical computational research and instrumentation library.
//! Advisory only (`advisory_only = true`, `clinical_action_authorized = false`).
//! Zero external Crate dependencies; builds standalone with `rustc --edition 2021`.

use std::error::Error;
use std::fmt;
use std::fs;
use std::path::Path;

// ============================================================================
// Constitutional Invariants (Non-Clinical Research Framing)
// ============================================================================

pub const ADVISORY_ONLY: bool = true;
pub const CLINICAL_ACTION_AUTHORIZED: bool = false;
pub const CURE_CLAIM: bool = false;
pub const WET_LAB_VALIDATION_REQUIRED: bool = true;
pub const SENTIENCE_CLAIMED: bool = false;
pub const ZOE_CLONE_CLAIMED: bool = false;
pub const L5_AGI_QUALIFIED: bool = false;
pub const ACTUATOR_COMMAND_ISSUED: bool = false;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct ConstitutionalFlags {
    pub advisory_only: bool,
    pub clinical_action_authorized: bool,
    pub cure_claim: bool,
    pub wet_lab_validation_required: bool,
    pub sentience_claimed: bool,
    pub zoe_clone_claimed: bool,
    pub l5_agi_qualified: bool,
    pub actuator_command_issued: bool,
}

impl Default for ConstitutionalFlags {
    fn default() -> Self {
        Self::canonical()
    }
}

impl ConstitutionalFlags {
    pub const fn canonical() -> Self {
        Self {
            advisory_only: ADVISORY_ONLY,
            clinical_action_authorized: CLINICAL_ACTION_AUTHORIZED,
            cure_claim: CURE_CLAIM,
            wet_lab_validation_required: WET_LAB_VALIDATION_REQUIRED,
            sentience_claimed: SENTIENCE_CLAIMED,
            zoe_clone_claimed: ZOE_CLONE_CLAIMED,
            l5_agi_qualified: L5_AGI_QUALIFIED,
            actuator_command_issued: ACTUATOR_COMMAND_ISSUED,
        }
    }
}

// ============================================================================
// Enumerations
// ============================================================================

#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PType {
    KneeGait = 0,
    AnkleGait = 1,
    ArmReach = 2,
    WcDrive = 3,
    TaskWalkCarryPlace = 4,
}

impl PType {
    pub fn from_u8(v: u8) -> Option<Self> {
        match v {
            0 => Some(Self::KneeGait),
            1 => Some(Self::AnkleGait),
            2 => Some(Self::ArmReach),
            3 => Some(Self::WcDrive),
            4 => Some(Self::TaskWalkCarryPlace),
            _ => None,
        }
    }

    pub fn from_str_name(s: &str) -> Option<Self> {
        match s {
            "knee_gait" | "KneeExo_V5" => Some(Self::KneeGait),
            "ankle_gait" | "AnkleExo_A1" => Some(Self::AnkleGait),
            "arm_reach" | "ArmRobot_R1" => Some(Self::ArmReach),
            "wc_drive" | "PoweredWheelchair" => Some(Self::WcDrive),
            "task_walk_carry_place" | "Coupled_ADL" => Some(Self::TaskWalkCarryPlace),
            _ => None,
        }
    }

    pub fn as_str(self) -> &'static str {
        match self {
            Self::KneeGait => "knee_gait",
            Self::AnkleGait => "ankle_gait",
            Self::ArmReach => "arm_reach",
            Self::WcDrive => "wc_drive",
            Self::TaskWalkCarryPlace => "task_walk_carry_place",
        }
    }

    pub fn display_name(self) -> &'static str {
        match self {
            Self::KneeGait => "KneeExo_V5",
            Self::AnkleGait => "AnkleExo_A1",
            Self::ArmReach => "ArmRobot_R1",
            Self::WcDrive => "PoweredWheelchair",
            Self::TaskWalkCarryPlace => "Coupled_ADL",
        }
    }

    pub const fn ring_window_size(self) -> usize {
        match self {
            Self::KneeGait | Self::AnkleGait | Self::TaskWalkCarryPlace => 20,
            Self::ArmReach | Self::WcDrive => 10,
        }
    }

    pub const fn s2_threshold(self) -> f64 {
        match self {
            Self::KneeGait | Self::AnkleGait | Self::TaskWalkCarryPlace => 0.60,
            Self::ArmReach | Self::WcDrive => 0.50,
        }
    }
}

#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum RehabPhase {
    Unknown = 0,
    Early = 1,
    Middle = 2,
    Late = 3,
}

impl RehabPhase {
    pub fn from_u8_strict(v: u8) -> Option<Self> {
        match v {
            0 => Some(Self::Unknown),
            1 => Some(Self::Early),
            2 => Some(Self::Middle),
            3 => Some(Self::Late),
            _ => None,
        }
    }

    /// Lenient mapping for in-memory scorers and kernels: out-of-range (> 3) defaults to Early.
    pub fn from_u8_lenient(v: u8) -> Self {
        match v {
            0 => Self::Unknown,
            1 => Self::Early,
            2 => Self::Middle,
            3 => Self::Late,
            _ => Self::Early,
        }
    }

    pub fn from_str_name(s: &str) -> Option<Self> {
        match s {
            "unknown" => Some(Self::Unknown),
            "early" => Some(Self::Early),
            "middle" => Some(Self::Middle),
            "late" => Some(Self::Late),
            _ => None,
        }
    }

    pub fn as_str(self) -> &'static str {
        match self {
            Self::Unknown => "unknown",
            Self::Early => "early",
            Self::Middle => "middle",
            Self::Late => "late",
        }
    }

    /// Scoring weights and kernels map `Unknown` to `Early`.
    pub fn effective_scoring_phase(self) -> Self {
        match self {
            Self::Unknown | Self::Early => Self::Early,
            Self::Middle => Self::Middle,
            Self::Late => Self::Late,
        }
    }
}

#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum AdvisoryLevel {
    Green = 0,
    Yellow = 1,
    Red = 2,
}

impl AdvisoryLevel {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Green => "GREEN",
            Self::Yellow => "YELLOW",
            Self::Red => "RED",
        }
    }
}

// ============================================================================
// Floating-Point Helpers & Formatting
// ============================================================================

#[inline]
pub fn clamp01(x: f64) -> f64 {
    if x < 0.0 {
        0.0
    } else if x > 1.0 {
        1.0
    } else {
        x
    }
}

#[inline]
pub fn clamp_range(x: f64, lo: f64, hi: f64) -> f64 {
    if x < lo {
        lo
    } else if x > hi {
        hi
    } else {
        x
    }
}

/// Formats an `f64` matching C `printf("%.15g", v)` semantics.
pub fn format_g15(v: f64) -> String {
    if v.is_nan() {
        return "nan".to_string();
    }
    if v.is_infinite() {
        return if v.is_sign_negative() {
            "-inf".to_string()
        } else {
            "inf".to_string()
        };
    }
    if v == 0.0 {
        return "0".to_string();
    }

    let neg = v.is_sign_negative();
    let sci = format!("{:.14e}", v.abs());
    let (mantissa_part, exp_part) = sci.split_once('e').expect("scientific format contains e");
    let exp: i32 = exp_part.parse().expect("valid exponent");

    let mut digits = String::with_capacity(15);
    for ch in mantissa_part.chars() {
        if ch != '.' {
            digits.push(ch);
        }
    }

    let mut out = String::new();
    if neg {
        out.push('-');
    }

    if exp < -4 || exp >= 15 {
        let mut len = digits.len();
        while len > 1 && digits.as_bytes()[len - 1] == b'0' {
            len -= 1;
        }
        out.push(digits.as_bytes()[0] as char);
        if len > 1 {
            out.push('.');
            out.push_str(&digits[1..len]);
        }
        out.push('e');
        if exp >= 0 {
            out.push('+');
        } else {
            out.push('-');
        }
        let abs_exp = exp.abs();
        if abs_exp < 10 {
            out.push('0');
        }
        out.push_str(&abs_exp.to_string());
    } else if exp < 0 {
        let mut len = digits.len();
        while len > 1 && digits.as_bytes()[len - 1] == b'0' {
            len -= 1;
        }
        out.push_str("0.");
        let zeros = (-exp - 1) as usize;
        for _ in 0..zeros {
            out.push('0');
        }
        out.push_str(&digits[..len]);
    } else {
        let int_digits = (exp + 1) as usize;
        let mut len = digits.len();
        while len > int_digits && digits.as_bytes()[len - 1] == b'0' {
            len -= 1;
        }
        out.push_str(&digits[..int_digits]);
        if len > int_digits {
            out.push('.');
            out.push_str(&digits[int_digits..len]);
        }
    }

    out
}

// ============================================================================
// 5-Modality Scorers (Section 3.2 - 3.7)
// ============================================================================

pub const STATUS_OK: &str = "ok";
pub const STATUS_DATA_INCOMPLETE: &str = "data incomplete";

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct EpisodeScore {
    pub valid: bool,
    pub p: f64,
    pub linear_p: f64,
    pub gate: f64,
    pub safety_score: f64,
    pub weakest_limb: u8,
    pub instability_event: bool,
    pub status: &'static str,
    pub constitution: ConstitutionalFlags,
}

impl EpisodeScore {
    fn invalid() -> Self {
        Self {
            valid: false,
            p: 0.0,
            linear_p: 0.0,
            gate: 0.0,
            safety_score: 0.0,
            weakest_limb: 0,
            instability_event: false,
            status: STATUS_DATA_INCOMPLETE,
            constitution: ConstitutionalFlags::canonical(),
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct KneeGaitEpisode {
    pub stance_stability: f64,
    pub swing_flexion_score: f64,
    pub user_torque_share: f64,
    pub m_star: f64,
    pub symmetry: f64,
    pub comfort: f64,
    pub max_assist_torque: f64,
    pub pain: f64,
    pub stumble_event: bool,
    pub overload_event: bool,
    pub valid_sensors: bool,
    pub rehab_phase: RehabPhase,
}

pub fn score_knee_gait(ep: &KneeGaitEpisode) -> EpisodeScore {
    if !ep.valid_sensors
        || !ep.stance_stability.is_finite()
        || !ep.swing_flexion_score.is_finite()
        || !ep.user_torque_share.is_finite()
        || !ep.m_star.is_finite()
        || !ep.symmetry.is_finite()
        || !ep.comfort.is_finite()
        || !ep.max_assist_torque.is_finite()
        || !ep.pain.is_finite()
        || ep.max_assist_torque < 0.0
    {
        return EpisodeScore::invalid();
    }

    let s_stance = clamp01(ep.stance_stability);
    let s_flex = clamp01(ep.swing_flexion_score);
    let s_effort = (-((clamp01(ep.user_torque_share) - clamp01(ep.m_star)).abs()) / 0.22).exp();
    let s_sym = clamp01(ep.symmetry);
    let s_comfort = 0.5 * clamp01(ep.comfort) + 0.5 * (1.0 - clamp01(ep.pain));

    let linear_p = match ep.rehab_phase.effective_scoring_phase() {
        RehabPhase::Early | RehabPhase::Unknown => {
            0.25 * s_stance + 0.20 * s_flex + 0.15 * s_effort + 0.20 * s_sym + 0.20 * s_comfort
        }
        RehabPhase::Middle => {
            0.25 * s_stance + 0.22 * s_flex + 0.20 * s_effort + 0.20 * s_sym + 0.13 * s_comfort
        }
        RehabPhase::Late => {
            0.25 * s_stance + 0.22 * s_flex + 0.23 * s_effort + 0.20 * s_sym + 0.10 * s_comfort
        }
    };

    let instability = ep.stumble_event || ep.overload_event;
    let gate = if instability {
        0.0
    } else {
        let excess_t = if ep.max_assist_torque > 0.65 {
            ep.max_assist_torque - 0.65
        } else {
            0.0
        };
        let pain_c = clamp01(ep.pain);
        let pain_gate = if pain_c <= 0.60 {
            1.0
        } else {
            clamp01((1.0 - pain_c) / 0.40)
        };
        let torque_gate = if excess_t <= 0.20 {
            1.0
        } else {
            (-(excess_t - 0.20) / 0.15).exp()
        };
        pain_gate * torque_gate
    };

    let p = clamp01(linear_p * gate);
    EpisodeScore {
        valid: true,
        p,
        linear_p,
        gate,
        safety_score: gate,
        weakest_limb: 0,
        instability_event: instability,
        status: STATUS_OK,
        constitution: ConstitutionalFlags::canonical(),
    }
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct AnkleGaitEpisode {
    pub toe_clearance_score: f64,
    pub pushoff_timing_score: f64,
    pub user_torque_share: f64,
    pub m_star: f64,
    pub joint_load_norm: f64,
    pub comfort: f64,
    pub pain: f64,
    pub drop_foot_catch: bool,
    pub overload_event: bool,
    pub valid_sensors: bool,
    pub rehab_phase: RehabPhase,
}

pub fn score_ankle_gait(ep: &AnkleGaitEpisode) -> EpisodeScore {
    if !ep.valid_sensors
        || !ep.toe_clearance_score.is_finite()
        || !ep.pushoff_timing_score.is_finite()
        || !ep.user_torque_share.is_finite()
        || !ep.m_star.is_finite()
        || !ep.joint_load_norm.is_finite()
        || !ep.comfort.is_finite()
        || !ep.pain.is_finite()
        || ep.joint_load_norm < 0.0
    {
        return EpisodeScore::invalid();
    }

    let s_clear = clamp01(ep.toe_clearance_score);
    let s_push = clamp01(ep.pushoff_timing_score);
    let s_effort = (-((clamp01(ep.user_torque_share) - clamp01(ep.m_star)).abs()) / 0.22).exp();
    let excess_load = if ep.joint_load_norm > 0.65 {
        ep.joint_load_norm - 0.65
    } else {
        0.0
    };
    let s_load = (-excess_load / 0.20).exp();
    let s_comfort = 0.5 * clamp01(ep.comfort) + 0.5 * (1.0 - clamp01(ep.pain));

    let linear_p = match ep.rehab_phase.effective_scoring_phase() {
        RehabPhase::Early | RehabPhase::Unknown => {
            0.28 * s_clear + 0.22 * s_push + 0.15 * s_effort + 0.15 * s_load + 0.20 * s_comfort
        }
        RehabPhase::Middle => {
            0.28 * s_clear + 0.25 * s_push + 0.20 * s_effort + 0.15 * s_load + 0.12 * s_comfort
        }
        RehabPhase::Late => {
            0.28 * s_clear + 0.27 * s_push + 0.22 * s_effort + 0.13 * s_load + 0.10 * s_comfort
        }
    };

    let instability = ep.drop_foot_catch || ep.overload_event;
    let gate = if instability {
        0.0
    } else {
        let pain_c = clamp01(ep.pain);
        let pain_gate = if pain_c <= 0.60 {
            1.0
        } else {
            clamp01((1.0 - pain_c) / 0.40)
        };
        let load_gate = if excess_load <= 0.20 {
            1.0
        } else {
            (-(excess_load - 0.20) / 0.15).exp()
        };
        pain_gate * load_gate
    };

    let p = clamp01(linear_p * gate);
    EpisodeScore {
        valid: true,
        p,
        linear_p,
        gate,
        safety_score: gate,
        weakest_limb: 0,
        instability_event: instability,
        status: STATUS_OK,
        constitution: ConstitutionalFlags::canonical(),
    }
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct ArmReachEpisode {
    pub task_success: bool,
    pub endpoint_error_cm: f64,
    pub smoothness: f64,
    pub user_force_share: f64,
    pub m_star: f64,
    pub compensation: f64,
    pub max_assist_torque: f64,
    pub comfort: f64,
    pub pain: f64,
    pub safety_gate_enabled: bool,
    pub abort_event: bool,
    pub valid_sensors: bool,
    pub rehab_phase: RehabPhase,
}

pub fn score_arm_reach(ep: &ArmReachEpisode) -> EpisodeScore {
    if !ep.valid_sensors
        || !ep.endpoint_error_cm.is_finite()
        || !ep.smoothness.is_finite()
        || !ep.user_force_share.is_finite()
        || !ep.m_star.is_finite()
        || !ep.compensation.is_finite()
        || !ep.max_assist_torque.is_finite()
        || !ep.comfort.is_finite()
        || !ep.pain.is_finite()
        || ep.endpoint_error_cm < 0.0
        || ep.max_assist_torque < 0.0
    {
        return EpisodeScore::invalid();
    }

    let succ = if ep.task_success { 1.0 } else { 0.0 };
    let endpoint_acc = (-ep.endpoint_error_cm / 2.0).exp();
    let task_score = 0.5 * succ + 0.5 * endpoint_acc;
    let smooth_score = clamp01(ep.smoothness);
    let effort_balance =
        (-((clamp01(ep.user_force_share) - clamp01(ep.m_star)).abs()) / 0.22).exp();
    let comp_control = 1.0 - clamp01(ep.compensation);
    let excess_t = if ep.max_assist_torque > 0.65 {
        ep.max_assist_torque - 0.65
    } else {
        0.0
    };
    let load_safety = (-excess_t / 0.20).exp();
    let comfort_pain = 0.5 * clamp01(ep.comfort) + 0.5 * (1.0 - clamp01(ep.pain));

    let linear_p = match ep.rehab_phase.effective_scoring_phase() {
        RehabPhase::Early | RehabPhase::Unknown => {
            0.25 * task_score
                + 0.15 * smooth_score
                + 0.15 * effort_balance
                + 0.15 * comp_control
                + 0.10 * load_safety
                + 0.20 * comfort_pain
        }
        RehabPhase::Middle => {
            0.28 * task_score
                + 0.15 * smooth_score
                + 0.18 * effort_balance
                + 0.15 * comp_control
                + 0.10 * load_safety
                + 0.14 * comfort_pain
        }
        RehabPhase::Late => {
            0.30 * task_score
                + 0.15 * smooth_score
                + 0.20 * effort_balance
                + 0.15 * comp_control
                + 0.10 * load_safety
                + 0.10 * comfort_pain
        }
    };

    let gate = if ep.abort_event {
        0.0
    } else if ep.safety_gate_enabled {
        let pain_c = clamp01(ep.pain);
        let pain_gate = if pain_c <= 0.60 {
            1.0
        } else {
            clamp01((1.0 - pain_c) / 0.40)
        };
        let torque_gate = if excess_t <= 0.20 {
            1.0
        } else {
            (-(excess_t - 0.20) / 0.15).exp()
        };
        pain_gate * torque_gate
    } else {
        1.0
    };

    let p = clamp01(linear_p * gate);
    EpisodeScore {
        valid: true,
        p,
        linear_p,
        gate,
        safety_score: gate,
        weakest_limb: 0,
        instability_event: ep.abort_event,
        status: STATUS_OK,
        constitution: ConstitutionalFlags::canonical(),
    }
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct WheelchairEpisode {
    pub distance_m: f64,
    pub duration_s: f64,
    pub n_stops: i32,
    pub n_jerky_events: i32,
    pub collisions: i32,
    pub near_collisions: i32,
    pub therapist_interventions: i32,
    pub avoidance_triggers: i32,
    pub task_success: bool,
    pub path_deviation_m: f64,
    pub comfort: f64,
    pub anxiety: f64,
    pub fatigue: f64,
    pub valid_sensors: bool,
    pub rehab_phase: RehabPhase,
}

pub fn score_wheelchair(ep: &WheelchairEpisode) -> EpisodeScore {
    if !ep.valid_sensors
        || !ep.distance_m.is_finite()
        || !ep.duration_s.is_finite()
        || !ep.path_deviation_m.is_finite()
        || !ep.comfort.is_finite()
        || !ep.anxiety.is_finite()
        || !ep.fatigue.is_finite()
        || ep.duration_s <= 0.0
        || ep.distance_m < 0.0
        || ep.path_deviation_m < 0.0
        || ep.n_stops < 0
        || ep.n_jerky_events < 0
        || ep.collisions < 0
        || ep.near_collisions < 0
        || ep.therapist_interventions < 0
        || ep.avoidance_triggers < 0
    {
        return EpisodeScore::invalid();
    }

    let succ = if ep.task_success { 1.0 } else { 0.0 };
    let path_acc = (-ep.path_deviation_m / 0.50).exp();
    let task_score = 0.50 * succ + 0.50 * path_acc;

    let safety_score = if ep.collisions > 0 {
        0.0
    } else {
        (-(0.35 * (ep.near_collisions as f64)
            + 0.50 * (ep.therapist_interventions as f64)
            + 0.15 * (ep.avoidance_triggers as f64)))
            .exp()
    };

    let dist_scale = (if ep.distance_m > 1.0 {
        ep.distance_m
    } else {
        1.0
    }) / 10.0;
    let stops_per_10m = (ep.n_stops as f64) / dist_scale;
    let jerks_per_10m = (ep.n_jerky_events as f64) / dist_scale;
    let smooth_score = (-(0.35 * stops_per_10m + 0.65 * jerks_per_10m) / 2.0).exp();

    let dur_min = if ep.duration_s > 60.0 {
        ep.duration_s / 60.0
    } else {
        1.0
    };
    let assist_burden =
        ((ep.therapist_interventions as f64) + 0.5 * (ep.avoidance_triggers as f64)) / dur_min;
    let aut_bal = (-assist_burden / 1.5).exp();

    let comfort_score = 0.40 * clamp01(ep.comfort)
        + 0.30 * (1.0 - clamp01(ep.anxiety))
        + 0.30 * (1.0 - clamp01(ep.fatigue));

    let linear_p = match ep.rehab_phase.effective_scoring_phase() {
        RehabPhase::Early | RehabPhase::Unknown => {
            0.20 * task_score
                + 0.30 * safety_score
                + 0.15 * smooth_score
                + 0.15 * aut_bal
                + 0.20 * comfort_score
        }
        RehabPhase::Middle => {
            0.25 * task_score
                + 0.25 * safety_score
                + 0.18 * smooth_score
                + 0.17 * aut_bal
                + 0.15 * comfort_score
        }
        RehabPhase::Late => {
            0.30 * task_score
                + 0.22 * safety_score
                + 0.18 * smooth_score
                + 0.20 * aut_bal
                + 0.10 * comfort_score
        }
    };

    let (gate, p, instability) = if ep.collisions > 0 {
        (0.0, 0.0, true)
    } else {
        (1.0, clamp01(linear_p), false)
    };

    EpisodeScore {
        valid: true,
        p,
        linear_p,
        gate,
        safety_score,
        weakest_limb: 0,
        instability_event: instability,
        status: STATUS_OK,
        constitution: ConstitutionalFlags::canonical(),
    }
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct CoupledAdlEpisode {
    pub p_knee: f64,
    pub valid_knee: bool,
    pub p_ankle: f64,
    pub valid_ankle: bool,
    pub p_arm: f64,
    pub valid_arm: bool,
    pub lambda: f64,
    pub valid_sensors: bool,
}

pub fn score_coupled_adl(ep: &CoupledAdlEpisode) -> EpisodeScore {
    if !ep.valid_sensors
        || !ep.valid_knee
        || !ep.valid_ankle
        || !ep.valid_arm
        || !ep.p_knee.is_finite()
        || !ep.p_ankle.is_finite()
        || !ep.p_arm.is_finite()
        || !ep.lambda.is_finite()
    {
        return EpisodeScore::invalid();
    }

    let v0 = clamp01(ep.p_knee);
    let v1 = clamp01(ep.p_ankle);
    let v2 = clamp01(ep.p_arm);

    let (min_v, weakest_limb) = if v0 <= v1 && v0 <= v2 {
        (v0, 0u8)
    } else if v1 <= v2 {
        (v1, 1u8)
    } else {
        (v2, 2u8)
    };

    let (p_coupled, instability) = if min_v <= 0.001 {
        (0.0, true)
    } else {
        let geom = (v0 * v1 * v2).powf(1.0 / 3.0);
        let lam = clamp01(ep.lambda);
        (clamp01(min_v.powf(lam) * geom.powf(1.0 - lam)), false)
    };

    EpisodeScore {
        valid: true,
        p: p_coupled,
        linear_p: p_coupled,
        gate: if instability { 0.0 } else { 1.0 },
        safety_score: if instability { 0.0 } else { 1.0 },
        weakest_limb,
        instability_event: instability,
        status: STATUS_OK,
        constitution: ConstitutionalFlags::canonical(),
    }
}

// ============================================================================
// Normalized Swellmark Rehab Kernels & Slice Summary (Section 3.8 - 3.9)
// ============================================================================

#[inline]
fn logistic(x: f64, center: f64, steep: f64) -> f64 {
    1.0 / (1.0 + (-steep * (x - center)).exp())
}

pub fn swellmark_phi(phase: RehabPhase, uniform: bool, tau: f64) -> f64 {
    if !tau.is_finite() {
        return 0.0;
    }
    if uniform {
        return clamp01(tau);
    }
    let x = clamp01(tau);
    match phase.effective_scoring_phase() {
        RehabPhase::Early | RehabPhase::Unknown => {
            let center = 0.68;
            let steep = 6.5;
            let floor = 0.25;
            let s0 = logistic(0.0, center, steep);
            let s1 = logistic(1.0, center, steep);
            let span = s1 - s0;
            floor * x + (1.0 - floor) * ((logistic(x, center, steep) - s0) / span)
        }
        RehabPhase::Middle => {
            let center = 0.76;
            let steep = 7.0;
            let floor = 0.22;
            let s0 = logistic(0.0, center, steep);
            let s1 = logistic(1.0, center, steep);
            let span = s1 - s0;
            floor * x + (1.0 - floor) * ((logistic(x, center, steep) - s0) / span)
        }
        RehabPhase::Late => {
            let tau0 = 0.55;
            let power = 2.6;
            let floor = 0.20;
            let span = 0.45;
            let tail = if x > tau0 {
                ((x - tau0) / span).powf(power)
            } else {
                0.0
            };
            floor * x + (1.0 - floor) * tail
        }
    }
}

pub fn swellmark_phi_prime(phase: RehabPhase, uniform: bool, tau: f64) -> f64 {
    if tau < 0.0 || tau > 1.0 || !tau.is_finite() {
        return 0.0;
    }
    if uniform {
        return 1.0;
    }
    match phase.effective_scoring_phase() {
        RehabPhase::Early | RehabPhase::Unknown => {
            let center = 0.68;
            let steep = 6.5;
            let floor = 0.25;
            let s0 = logistic(0.0, center, steep);
            let s1 = logistic(1.0, center, steep);
            let span = s1 - s0;
            let st = logistic(tau, center, steep);
            floor + (1.0 - floor) * ((steep * st * (1.0 - st)) / span)
        }
        RehabPhase::Middle => {
            let center = 0.76;
            let steep = 7.0;
            let floor = 0.22;
            let s0 = logistic(0.0, center, steep);
            let s1 = logistic(1.0, center, steep);
            let span = s1 - s0;
            let st = logistic(tau, center, steep);
            floor + (1.0 - floor) * ((steep * st * (1.0 - st)) / span)
        }
        RehabPhase::Late => {
            let tau0 = 0.55;
            let power = 2.6;
            let floor = 0.20;
            let span = 0.45;
            if tau <= tau0 {
                floor
            } else {
                floor + (1.0 - floor) * (power / span) * ((tau - tau0) / span).powf(power - 1.0)
            }
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct SliceItem {
    pub p: f64,
    pub valid: bool,
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct SliceSummary {
    pub n_total: usize,
    pub n_valid: usize,
    pub incomplete_count: usize,
    pub valid_coverage: f64,
    pub mean_p: f64,
    pub k_phi: f64,
    pub a50: f64,
    pub a70: f64,
    pub a85: f64,
    pub data_incomplete: bool,
    pub status: &'static str,
    pub constitution: ConstitutionalFlags,
}

pub fn summarize_slice(items: &[SliceItem], phase: RehabPhase, uniform: bool) -> SliceSummary {
    let n_total = items.len();
    let mut n_valid = 0usize;
    let mut sum_p = 0.0f64;
    let mut sum_phi = 0.0f64;
    let mut cnt50 = 0usize;
    let mut cnt70 = 0usize;
    let mut cnt85 = 0usize;

    for item in items {
        if item.valid && item.p.is_finite() && item.p >= 0.0 && item.p <= 1.0 {
            n_valid += 1;
            sum_p += item.p;
            sum_phi += swellmark_phi(phase, uniform, item.p);
            if item.p > 0.50 {
                cnt50 += 1;
            }
            if item.p > 0.70 {
                cnt70 += 1;
            }
            if item.p > 0.85 {
                cnt85 += 1;
            }
        }
    }

    let incomplete_count = n_total - n_valid;
    let data_incomplete = incomplete_count > 0 || n_valid == 0;
    let status = if data_incomplete {
        STATUS_DATA_INCOMPLETE
    } else {
        STATUS_OK
    };

    if n_valid == 0 {
        return SliceSummary {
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
            status,
            constitution: ConstitutionalFlags::canonical(),
        };
    }

    let denom = n_valid as f64;
    SliceSummary {
        n_total,
        n_valid,
        incomplete_count,
        valid_coverage: denom / (n_total as f64),
        mean_p: sum_p / denom,
        k_phi: sum_phi / denom,
        a50: (cnt50 as f64) / denom,
        a70: (cnt70 as f64) / denom,
        a85: (cnt85 as f64) / denom,
        data_incomplete,
        status,
        constitution: ConstitutionalFlags::canonical(),
    }
}

/// Exact piecewise Stieltjes quadrature of `integral_0^1 phi'(tau) A_tau(p) d(tau)`
/// for independent verification of `K_phi = (1/N) * sum(phi(p_i))`.
pub fn stieltjes_k_phi(valid_ps: &[f64], phase: RehabPhase, uniform: bool) -> f64 {
    if valid_ps.is_empty() {
        return 0.0;
    }
    let mut sorted: Vec<f64> = valid_ps.iter().copied().map(clamp01).collect();
    sorted.sort_by(|a, b| a.total_cmp(b));

    let n = sorted.len() as f64;
    let mut breakpoints = Vec::with_capacity(sorted.len() + 2);
    breakpoints.push(0.0);
    for &p in &sorted {
        if (p - *breakpoints.last().unwrap()).abs() > 0.0 {
            breakpoints.push(p);
        }
    }
    if *breakpoints.last().unwrap() < 1.0 {
        breakpoints.push(1.0);
    }

    let mut total = 0.0f64;
    for w in breakpoints.windows(2) {
        let t_lo = w[0];
        let t_hi = w[1];
        let cnt_gt = sorted.iter().filter(|&&p| p > t_lo).count() as f64;
        let a_t = cnt_gt / n;
        let dphi = swellmark_phi(phase, uniform, t_hi) - swellmark_phi(phase, uniform, t_lo);
        total += a_t * dphi;
    }
    total
}

// ============================================================================
// Binary .PBIN v1 (APBF) & Text .P Formats (Section 4)
// ============================================================================

pub const PBIN_MAGIC: &[u8; 4] = b"APBF";
pub const PBIN_VERSION: u8 = 0x01;
pub const PBIN_HEADER_LEN: usize = 14;
pub const PBIN_MAX_ID_LEN: usize = 32;

#[derive(Debug, Clone, PartialEq)]
pub struct PBinData {
    pub p_type: PType,
    pub rehab_phase: RehabPhase,
    pub patient_id: String,
    pub session_id: String,
    pub p_values: Vec<f32>,
    pub constitution: ConstitutionalFlags,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PBinError {
    pub message: String,
}

impl PBinError {
    fn new(msg: impl Into<String>) -> Self {
        Self {
            message: msg.into(),
        }
    }
}

impl fmt::Display for PBinError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.message)
    }
}

impl Error for PBinError {}

fn validate_ascii_id(id: &str, field_name: &str) -> Result<(), PBinError> {
    let bytes = id.as_bytes();
    if bytes.len() > PBIN_MAX_ID_LEN {
        return Err(PBinError::new(format!(
            "{} length {} exceeds max {}",
            field_name,
            bytes.len(),
            PBIN_MAX_ID_LEN
        )));
    }
    for &b in bytes {
        if !(0x20..=0x7E).contains(&b) {
            return Err(PBinError::new(format!(
                "{} contains non-printable ASCII byte 0x{:02X}",
                field_name, b
            )));
        }
    }
    Ok(())
}

pub fn encode_pbin(data: &PBinData) -> Result<Vec<u8>, PBinError> {
    validate_ascii_id(&data.patient_id, "patient_id")?;
    validate_ascii_id(&data.session_id, "session_id")?;

    let n = data.p_values.len();
    if n > (u32::MAX as usize) {
        return Err(PBinError::new("p_values count exceeds u32::MAX"));
    }

    let pid_bytes = data.patient_id.as_bytes();
    let sid_bytes = data.session_id.as_bytes();

    let payload_bytes = n
        .checked_mul(4)
        .ok_or_else(|| PBinError::new("p_values byte length overflow"))?;
    let total_len = PBIN_HEADER_LEN
        .checked_add(pid_bytes.len())
        .and_then(|x| x.checked_add(sid_bytes.len()))
        .and_then(|x| x.checked_add(payload_bytes))
        .ok_or_else(|| PBinError::new("total pbin length overflow"))?;

    let mut out = Vec::with_capacity(total_len);
    out.extend_from_slice(PBIN_MAGIC);
    out.push(PBIN_VERSION);
    out.push(data.p_type as u8);
    out.push(data.rehab_phase as u8);
    out.push(0x00); // reserved
    out.extend_from_slice(&(n as u32).to_le_bytes());
    out.push(pid_bytes.len() as u8);
    out.push(sid_bytes.len() as u8);
    out.extend_from_slice(pid_bytes);
    out.extend_from_slice(sid_bytes);

    for (idx, &v) in data.p_values.iter().enumerate() {
        if !v.is_finite() || v < 0.0 || v > 1.0 {
            return Err(PBinError::new(format!(
                "p_values[{}]={} out of [0, 1] or non-finite",
                idx, v
            )));
        }
        out.extend_from_slice(&v.to_le_bytes());
    }

    Ok(out)
}

pub fn decode_pbin(bytes: &[u8]) -> Result<PBinData, PBinError> {
    if bytes.len() < PBIN_HEADER_LEN {
        return Err(PBinError::new(format!(
            "truncated pbin header: got {} bytes, need >= {}",
            bytes.len(),
            PBIN_HEADER_LEN
        )));
    }
    if &bytes[0..4] != PBIN_MAGIC {
        return Err(PBinError::new("invalid magic: expected APBF"));
    }
    if bytes[4] != PBIN_VERSION {
        return Err(PBinError::new(format!(
            "unsupported pbin version: 0x{:02X}",
            bytes[4]
        )));
    }
    let p_type = PType::from_u8(bytes[5])
        .ok_or_else(|| PBinError::new(format!("invalid p_type byte: {}", bytes[5])))?;
    let rehab_phase = RehabPhase::from_u8_strict(bytes[6])
        .ok_or_else(|| PBinError::new(format!("invalid rehab_phase byte: {}", bytes[6])))?;
    if bytes[7] != 0x00 {
        return Err(PBinError::new(format!(
            "non-zero reserved byte: 0x{:02X}",
            bytes[7]
        )));
    }

    let n = u32::from_le_bytes([bytes[8], bytes[9], bytes[10], bytes[11]]) as usize;
    let pid_len = bytes[12] as usize;
    let sid_len = bytes[13] as usize;

    if pid_len > PBIN_MAX_ID_LEN {
        return Err(PBinError::new(format!(
            "patient_id_len {} exceeds max {}",
            pid_len, PBIN_MAX_ID_LEN
        )));
    }
    if sid_len > PBIN_MAX_ID_LEN {
        return Err(PBinError::new(format!(
            "session_id_len {} exceeds max {}",
            sid_len, PBIN_MAX_ID_LEN
        )));
    }

    let payload_bytes = n
        .checked_mul(4)
        .ok_or_else(|| PBinError::new("pbin count overflow"))?;
    let expected_len = PBIN_HEADER_LEN
        .checked_add(pid_len)
        .and_then(|x| x.checked_add(sid_len))
        .and_then(|x| x.checked_add(payload_bytes))
        .ok_or_else(|| PBinError::new("pbin total size overflow"))?;

    if bytes.len() != expected_len {
        return Err(PBinError::new(format!(
            "pbin size mismatch: got {} bytes, expected {}",
            bytes.len(),
            expected_len
        )));
    }

    let pid_start = PBIN_HEADER_LEN;
    let pid_end = pid_start + pid_len;
    let sid_end = pid_end + sid_len;

    for &b in &bytes[pid_start..pid_end] {
        if !(0x20..=0x7E).contains(&b) {
            return Err(PBinError::new(format!(
                "patient_id contains non-printable ASCII byte 0x{:02X}",
                b
            )));
        }
    }
    for &b in &bytes[pid_end..sid_end] {
        if !(0x20..=0x7E).contains(&b) {
            return Err(PBinError::new(format!(
                "session_id contains non-printable ASCII byte 0x{:02X}",
                b
            )));
        }
    }

    let patient_id = String::from_utf8(bytes[pid_start..pid_end].to_vec())
        .map_err(|_| PBinError::new("invalid UTF-8 in patient_id"))?;
    let session_id = String::from_utf8(bytes[pid_end..sid_end].to_vec())
        .map_err(|_| PBinError::new("invalid UTF-8 in session_id"))?;

    let mut p_values = Vec::with_capacity(n);
    let mut offset = sid_end;
    for idx in 0..n {
        let v = f32::from_le_bytes([
            bytes[offset],
            bytes[offset + 1],
            bytes[offset + 2],
            bytes[offset + 3],
        ]);
        if !v.is_finite() || v < 0.0 || v > 1.0 {
            return Err(PBinError::new(format!(
                "p_values[{}]={} is non-finite or outside [0, 1]",
                idx, v
            )));
        }
        p_values.push(v);
        offset += 4;
    }

    Ok(PBinData {
        p_type,
        rehab_phase,
        patient_id,
        session_id,
        p_values,
        constitution: ConstitutionalFlags::canonical(),
    })
}

pub fn write_pbin_file(path: &Path, data: &PBinData) -> Result<(), PBinError> {
    let encoded = encode_pbin(data)?;
    fs::write(path, encoded).map_err(|e| PBinError::new(format!("io write error: {}", e)))
}

pub fn read_pbin_file(path: &Path) -> Result<PBinData, PBinError> {
    let bytes = fs::read(path).map_err(|e| PBinError::new(format!("io read error: {}", e)))?;
    decode_pbin(&bytes)
}

pub fn encode_p_text(
    p_type: PType,
    rehab_phase: RehabPhase,
    patient_id: &str,
    session_id: &str,
    p_values: &[f64],
) -> Result<String, PBinError> {
    validate_ascii_id(patient_id, "patient_id")?;
    validate_ascii_id(session_id, "session_id")?;

    let mut out = String::new();
    out.push_str("# AUTONOMY_P_LOG v1\n");
    out.push_str(&format!("# p_type={}\n", p_type.as_str()));
    out.push_str(&format!("# rehab_phase={}\n", rehab_phase.as_str()));
    out.push_str(&format!("# patient_id={}\n", patient_id));
    out.push_str(&format!("# session_id={}\n", session_id));
    out.push_str(&format!("# count={}\n", p_values.len()));
    out.push_str("# advisory_only=true\n");
    out.push_str("# clinical_action_authorized=false\n");

    for (idx, &v) in p_values.iter().enumerate() {
        if !v.is_finite() || v < 0.0 || v > 1.0 {
            return Err(PBinError::new(format!(
                "p_values[{}]={} out of [0, 1] or non-finite",
                idx, v
            )));
        }
        out.push_str(&format!("{:.8}\n", v));
    }

    Ok(out)
}

pub fn decode_p_text(text: &str) -> Result<(PType, RehabPhase, String, String, Vec<f64>), PBinError> {
    let mut lines = text.lines();
    let first_line = lines
        .next()
        .ok_or_else(|| PBinError::new("empty .P file"))?
        .trim_end_matches('\r');

    if !first_line.starts_with("# AUTONOMY_P_LOG v1")
        || (first_line.len() > "# AUTONOMY_P_LOG v1".len()
            && !first_line["# AUTONOMY_P_LOG v1".len()..]
                .starts_with(|c: char| c.is_ascii_whitespace()))
    {
        return Err(PBinError::new(
            "line 1 must start with '# AUTONOMY_P_LOG v1'",
        ));
    }

    let mut p_type = PType::ArmReach;
    let mut rehab_phase = RehabPhase::Unknown;
    let mut patient_id = String::new();
    let mut session_id = String::new();
    let mut expected_count: Option<usize> = None;
    let mut values = Vec::new();

    for raw_line in lines {
        let trimmed = raw_line.trim();
        if trimmed.is_empty() {
            continue;
        }
        if let Some(comment) = trimmed.strip_prefix('#') {
            let meta = comment.trim();
            if let Some((k, v)) = meta.split_once('=') {
                let key = k.trim();
                let val = v.trim();
                match key {
                    "p_type" => {
                        p_type = PType::from_str_name(val).ok_or_else(|| {
                            PBinError::new(format!("unknown p_type in .P header: {}", val))
                        })?;
                    }
                    "rehab_phase" => {
                        rehab_phase = RehabPhase::from_str_name(val).ok_or_else(|| {
                            PBinError::new(format!("unknown rehab_phase in .P header: {}", val))
                        })?;
                    }
                    "patient_id" => {
                        validate_ascii_id(val, "patient_id")?;
                        patient_id = val.to_string();
                    }
                    "session_id" => {
                        validate_ascii_id(val, "session_id")?;
                        session_id = val.to_string();
                    }
                    "count" => {
                        let parsed = val.parse::<usize>().map_err(|_| {
                            PBinError::new(format!("invalid count in .P header: {}", val))
                        })?;
                        expected_count = Some(parsed);
                    }
                    _ => {}
                }
            }
            continue;
        }

        let val = trimmed.parse::<f64>().map_err(|_| {
            PBinError::new(format!("non-numeric data line in .P file: {}", trimmed))
        })?;
        if !val.is_finite() || val < 0.0 || val > 1.0 {
            return Err(PBinError::new(format!(
                "out-of-range value {} in .P file",
                val
            )));
        }
        values.push(val);
    }

    if let Some(exp) = expected_count {
        if values.len() != exp {
            return Err(PBinError::new(format!(
                ".P count mismatch: header says {}, found {}",
                exp,
                values.len()
            )));
        }
    }

    Ok((p_type, rehab_phase, patient_id, session_id, values))
}

pub fn p_to_pbin_file(in_p: &Path, out_pbin: &Path) -> Result<(), PBinError> {
    let text = fs::read_to_string(in_p).map_err(|e| PBinError::new(format!("io read error: {}", e)))?;
    let (p_type, rehab_phase, patient_id, session_id, vals_f64) = decode_p_text(&text)?;
    let p_values: Vec<f32> = vals_f64.into_iter().map(|v| v as f32).collect();
    let data = PBinData {
        p_type,
        rehab_phase,
        patient_id,
        session_id,
        p_values,
        constitution: ConstitutionalFlags::canonical(),
    };
    write_pbin_file(out_pbin, &data)
}

pub fn pbin_to_p_file(in_pbin: &Path, out_p: &Path) -> Result<(), PBinError> {
    let data = read_pbin_file(in_pbin)?;
    let vals_f64: Vec<f64> = data.p_values.iter().map(|&v| v as f64).collect();
    let text = encode_p_text(
        data.p_type,
        data.rehab_phase,
        &data.patient_id,
        &data.session_id,
        &vals_f64,
    )?;
    fs::write(out_p, text).map_err(|e| PBinError::new(format!("io write error: {}", e)))
}

// ============================================================================
// Zero-Allocation Sliding Ring Buffer (Section 5.1)
// ============================================================================

pub const MAX_RING_W: usize = 20;

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct SafetyRingBuffer {
    pub modality: PType,
    pub window_size: usize,
    values: [f64; MAX_RING_W],
    instabilities: [bool; MAX_RING_W],
    head_idx: usize,
    count: usize,
    incomplete_count: usize,
    latest_instability: bool,
    last_incomplete: bool,
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct RingState {
    pub modality: PType,
    pub window_size: usize,
    pub n_valid: usize,
    pub incomplete_count: usize,
    pub warmed_up: bool,
    pub last_incomplete: bool,
    pub a50_w: f64,
    pub a70_w: f64,
    pub a85_w: f64,
    pub instability_last_10: usize,
    pub safety: AdvisoryLevel,
    pub quality: AdvisoryLevel,
    pub progression: AdvisoryLevel,
    pub constitution: ConstitutionalFlags,
}

impl SafetyRingBuffer {
    pub const fn new(modality: PType) -> Self {
        Self {
            modality,
            window_size: modality.ring_window_size(),
            values: [0.0; MAX_RING_W],
            instabilities: [false; MAX_RING_W],
            head_idx: 0,
            count: 0,
            incomplete_count: 0,
            latest_instability: false,
            last_incomplete: false,
        }
    }

    pub fn push(&mut self, p: f64, instability_event: bool, valid_sensors: bool) {
        if !valid_sensors || !p.is_finite() || p < 0.0 || p > 1.0 {
            self.incomplete_count += 1;
            self.last_incomplete = true;
            return;
        }
        self.values[self.head_idx] = p;
        self.instabilities[self.head_idx] = instability_event;
        self.head_idx = (self.head_idx + 1) % self.window_size;
        if self.count < self.window_size {
            self.count += 1;
        }
        self.latest_instability = instability_event;
        self.last_incomplete = false;
    }

    pub fn evaluate(&self) -> RingState {
        let warmed_up = self.count >= (self.window_size / 2);

        let mut cnt50 = 0usize;
        let mut cnt70 = 0usize;
        let mut cnt85 = 0usize;
        for i in 0..self.count {
            let v = self.values[i];
            if v > 0.50 {
                cnt50 += 1;
            }
            if v > 0.70 {
                cnt70 += 1;
            }
            if v > 0.85 {
                cnt85 += 1;
            }
        }

        let (a50_w, a70_w, a85_w) = if self.count == 0 {
            (0.0, 0.0, 0.0)
        } else {
            let denom = self.count as f64;
            (
                (cnt50 as f64) / denom,
                (cnt70 as f64) / denom,
                (cnt85 as f64) / denom,
            )
        };

        let recent_k = if self.count < 10 { self.count } else { 10 };
        let mut instability_last_10 = 0usize;
        for i in 0..recent_k {
            let idx = (self.head_idx + self.window_size - 1 - i) % self.window_size;
            if self.instabilities[idx] {
                instability_last_10 += 1;
            }
        }

        let safety = if self.count > 0
            && (self.latest_instability || instability_last_10 >= 2 || a50_w < 0.40)
        {
            AdvisoryLevel::Red
        } else if self.count > 0 && (instability_last_10 == 1 || a50_w < 0.60) {
            AdvisoryLevel::Yellow
        } else {
            AdvisoryLevel::Green
        };

        let quality = if !warmed_up {
            AdvisoryLevel::Green
        } else if a70_w < 0.30 {
            AdvisoryLevel::Red
        } else if a70_w < 0.65 {
            AdvisoryLevel::Yellow
        } else {
            AdvisoryLevel::Green
        };

        let progression = if !warmed_up {
            AdvisoryLevel::Green
        } else if safety == AdvisoryLevel::Red || a70_w < 0.30 {
            AdvisoryLevel::Red
        } else if safety == AdvisoryLevel::Green && a70_w >= 0.65 && a85_w >= 0.25 {
            AdvisoryLevel::Green
        } else {
            AdvisoryLevel::Yellow
        };

        RingState {
            modality: self.modality,
            window_size: self.window_size,
            n_valid: self.count,
            incomplete_count: self.incomplete_count,
            warmed_up,
            last_incomplete: self.last_incomplete,
            a50_w,
            a70_w,
            a85_w,
            instability_last_10,
            safety,
            quality,
            progression,
            constitution: ConstitutionalFlags::canonical(),
        }
    }
}

// ============================================================================
// Longitudinal Session Rule Engine S1-P3 (Section 5.2)
// ============================================================================

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct SessionSummary {
    pub p_type: PType,
    pub rehab_phase: RehabPhase,
    pub n_valid: u32,
    pub n_total: u32,
    pub incomplete_count: u32,
    pub a50: f64,
    pub a70: f64,
    pub a85: f64,
    pub k_phi: f64,
    pub mean_pain: f64,
    pub aborts: u32,
    pub instability_count: u32,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct RuleOutcome {
    pub s1: bool,
    pub s2: bool,
    pub q1: bool,
    pub q2: bool,
    pub p1: bool,
    pub p2: bool,
    pub p3: bool,
    pub conjunctive_gate_passed: bool,
    pub constitution: ConstitutionalFlags,
}

pub fn evaluate_rules(
    modality: PType,
    sessions: &[SessionSummary],
    days_without_major_instability: u32,
) -> RuleOutcome {
    if sessions.is_empty() {
        return RuleOutcome {
            s1: false,
            s2: false,
            q1: false,
            q2: false,
            p1: false,
            p2: false,
            p3: false,
            conjunctive_gate_passed: false,
            constitution: ConstitutionalFlags::canonical(),
        };
    }

    let m = sessions.len();
    let latest = &sessions[m - 1];

    let s1 = latest.instability_count >= 2
        || latest.aborts >= 1
        || latest.a50 < 0.40
        || latest.mean_pain > 0.60
        || (m >= 2 && (sessions[m - 2].a50 - latest.a50) >= 0.25);

    let mut total_n_valid: u64 = 0;
    let mut weighted_a50_sum: f64 = 0.0;
    for s in sessions {
        total_n_valid += s.n_valid as u64;
        weighted_a50_sum += (s.n_valid as f64) * s.a50;
    }
    let pooled_a50 = if total_n_valid > 0 {
        weighted_a50_sum / (total_n_valid as f64)
    } else {
        0.0
    };
    let s2 = total_n_valid > 100 && pooled_a50 < modality.s2_threshold();

    let latest_is_early =
        latest.rehab_phase == RehabPhase::Early || latest.rehab_phase == RehabPhase::Unknown;

    let q1 = latest_is_early
        && m >= 2
        && sessions[m - 1].a70 < 0.30
        && sessions[m - 2].a70 < 0.30
        && (sessions[m - 1].a70 - sessions[m - 2].a70).abs() < 0.05;

    let q2 = latest.rehab_phase == RehabPhase::Late
        && m >= 4
        && sessions[m - 4..m]
            .iter()
            .all(|s| s.a70 >= 0.50 && s.a70 <= 0.70 && s.a85 < 0.20);

    let p1 = !s1
        && !s2
        && m >= 3
        && sessions[m - 3..m]
            .iter()
            .all(|s| s.a70 > 0.70 && s.a85 > 0.30);

    let conjunctive_gate_passed = !s1
        && !s2
        && m >= 2
        && sessions[m - 2..m]
            .iter()
            .all(|s| s.a70 >= 0.65 && s.mean_pain <= 0.20 && s.aborts == 0);

    let p2 = conjunctive_gate_passed && latest_is_early;

    let p3 = if modality != PType::TaskWalkCarryPlace {
        false
    } else {
        !s1 && !s2
            && days_without_major_instability >= 14
            && latest.a70 > 0.60
            && latest.instability_count == 0
            && latest.aborts == 0
    };

    RuleOutcome {
        s1,
        s2,
        q1,
        q2,
        p1,
        p2,
        p3,
        conjunctive_gate_passed,
        constitution: ConstitutionalFlags::canonical(),
    }
}

// ============================================================================
// Comprehensive Unit Tests
// ============================================================================

#[cfg(test)]
mod tests {
    use super::*;

    fn approx_eq(a: f64, b: f64, tol: f64) -> bool {
        (a - b).abs() <= tol
    }

    #[test]
    fn test_constitutional_invariants() {
        let c = ConstitutionalFlags::canonical();
        assert!(c.advisory_only);
        assert!(!c.clinical_action_authorized);
        assert!(!c.cure_claim);
        assert!(c.wet_lab_validation_required);
        assert!(!c.sentience_claimed);
        assert!(!c.zoe_clone_claimed);
        assert!(!c.l5_agi_qualified);
        assert!(!c.actuator_command_issued);
    }

    #[test]
    fn test_knee_gait_nominal_and_failsafe() {
        let ep = KneeGaitEpisode {
            stance_stability: 0.90,
            swing_flexion_score: 0.85,
            user_torque_share: 0.50,
            m_star: 0.50,
            symmetry: 0.88,
            comfort: 0.92,
            max_assist_torque: 0.60,
            pain: 0.10,
            stumble_event: false,
            overload_event: false,
            valid_sensors: true,
            rehab_phase: RehabPhase::Early,
        };
        let r = score_knee_gait(&ep);
        assert!(r.valid);
        assert_eq!(r.status, "ok");
        assert!(!r.instability_event);
        assert!(approx_eq(r.gate, 1.0, 1e-12));
        // s_stance=0.90, s_flex=0.85, s_effort=1.0, s_sym=0.88, s_comfort=0.5*0.92+0.5*0.90=0.91
        // early = 0.25*0.90 + 0.20*0.85 + 0.15*1.0 + 0.20*0.88 + 0.20*0.91 = 0.225+0.17+0.15+0.176+0.182 = 0.903
        assert!(approx_eq(r.linear_p, 0.903, 1e-12));
        assert!(approx_eq(r.p, 0.903, 1e-12));

        // Stumble forces gate=0, p=0, instability=true
        let mut stumble = ep;
        stumble.stumble_event = true;
        let rs = score_knee_gait(&stumble);
        assert!(rs.valid);
        assert!(rs.instability_event);
        assert_eq!(rs.gate, 0.0);
        assert_eq!(rs.p, 0.0);

        // Missing sensor / NaN / negative torque -> invalid
        let mut bad_sensor = ep;
        bad_sensor.valid_sensors = false;
        let rb = score_knee_gait(&bad_sensor);
        assert!(!rb.valid);
        assert_eq!(rb.status, "data incomplete");
        assert_eq!(rb.p, 0.0);

        let mut bad_nan = ep;
        bad_nan.pain = f64::NAN;
        assert!(!score_knee_gait(&bad_nan).valid);

        let mut bad_neg = ep;
        bad_neg.max_assist_torque = -0.01;
        assert!(!score_knee_gait(&bad_neg).valid);
    }

    #[test]
    fn test_ankle_gait_phases_and_gate() {
        let ep = AnkleGaitEpisode {
            toe_clearance_score: 0.80,
            pushoff_timing_score: 0.75,
            user_torque_share: 0.68,
            m_star: 0.68,
            joint_load_norm: 0.90, // excess_load = 0.25 -> > 0.20 so load_gate = exp(-0.05/0.15)
            comfort: 0.80,
            pain: 0.70, // pain_gate = (1-0.7)/0.4 = 0.75
            drop_foot_catch: false,
            overload_event: false,
            valid_sensors: true,
            rehab_phase: RehabPhase::Middle,
        };
        let r = score_ankle_gait(&ep);
        assert!(r.valid);
        let expected_s_load = (-0.25_f64 / 0.20).exp();
        let expected_s_comf = 0.5 * 0.80 + 0.5 * 0.30;
        let expected_lin =
            0.28 * 0.80 + 0.25 * 0.75 + 0.20 * 1.0 + 0.15 * expected_s_load + 0.12 * expected_s_comf;
        let expected_gate = 0.75 * (-0.05_f64 / 0.15).exp();
        assert!(approx_eq(r.linear_p, expected_lin, 1e-12));
        assert!(approx_eq(r.gate, expected_gate, 1e-12));
        assert!(approx_eq(r.p, expected_lin * expected_gate, 1e-12));

        let mut bad = ep;
        bad.joint_load_norm = -1.0;
        assert!(!score_ankle_gait(&bad).valid);
    }

    #[test]
    fn test_arm_reach_nominal_and_abort() {
        let ep = ArmReachEpisode {
            task_success: true,
            endpoint_error_cm: 1.0,
            smoothness: 0.82,
            user_force_share: 0.80,
            m_star: 0.82,
            compensation: 0.15,
            max_assist_torque: 0.50,
            comfort: 0.90,
            pain: 0.10,
            safety_gate_enabled: true,
            abort_event: false,
            valid_sensors: true,
            rehab_phase: RehabPhase::Late,
        };
        let r = score_arm_reach(&ep);
        assert!(r.valid);
        let task_score = 0.5 + 0.5 * (-0.5_f64).exp();
        let eff = (-0.02_f64 / 0.22).exp();
        let expected_lin = 0.30 * task_score
            + 0.15 * 0.82
            + 0.20 * eff
            + 0.15 * 0.85
            + 0.10 * 1.0
            + 0.10 * 0.90;
        assert!(approx_eq(r.linear_p, expected_lin, 1e-12));
        assert!(approx_eq(r.gate, 1.0, 1e-12));

        let mut abort = ep;
        abort.abort_event = true;
        let ra = score_arm_reach(&abort);
        assert!(ra.valid);
        assert!(ra.instability_event);
        assert_eq!(ra.p, 0.0);
        assert_eq!(ra.gate, 0.0);
    }

    #[test]
    fn test_wheelchair_non_compensatory_collision_gate() {
        let ep = WheelchairEpisode {
            distance_m: 25.0,
            duration_s: 120.0,
            n_stops: 1,
            n_jerky_events: 1,
            collisions: 0,
            near_collisions: 1,
            therapist_interventions: 0,
            avoidance_triggers: 1,
            task_success: true,
            path_deviation_m: 0.25,
            comfort: 0.85,
            anxiety: 0.15,
            fatigue: 0.20,
            valid_sensors: true,
            rehab_phase: RehabPhase::Early,
        };
        let r = score_wheelchair(&ep);
        assert!(r.valid);
        assert!(!r.instability_event);
        assert!(r.p > 0.5);
        assert!(approx_eq(r.safety_score, (-0.50_f64).exp(), 1e-12));

        // Collision > 0 forces safety_score = 0, gate = 0, p = 0, instability = true
        let mut coll = ep;
        coll.collisions = 1;
        let rc = score_wheelchair(&coll);
        assert!(rc.valid);
        assert_eq!(rc.safety_score, 0.0);
        assert_eq!(rc.gate, 0.0);
        assert_eq!(rc.p, 0.0);
        assert!(rc.instability_event);

        // Zero duration_s or negative integer counts -> invalid
        let mut bad_dur = ep;
        bad_dur.duration_s = 0.0;
        assert!(!score_wheelchair(&bad_dur).valid);

        let mut bad_cnt = ep;
        bad_cnt.near_collisions = -1;
        assert!(!score_wheelchair(&bad_cnt).valid);
    }

    #[test]
    fn test_coupled_adl_weakest_link() {
        let ep = CoupledAdlEpisode {
            p_knee: 0.82,
            valid_knee: true,
            p_ankle: 0.64,
            valid_ankle: true,
            p_arm: 0.78,
            valid_arm: true,
            lambda: 0.45,
            valid_sensors: true,
        };
        let r = score_coupled_adl(&ep);
        assert!(r.valid);
        assert_eq!(r.weakest_limb, 1);
        assert!(!r.instability_event);
        let geom = (0.82_f64 * 0.64 * 0.78).powf(1.0 / 3.0);
        let expected = 0.64_f64.powf(0.45) * geom.powf(0.55);
        assert!(approx_eq(r.p, expected, 1e-12));

        // Collapse when min_v <= 0.001
        let mut collapse = ep;
        collapse.p_arm = 0.001;
        let rc = score_coupled_adl(&collapse);
        assert!(rc.valid);
        assert_eq!(rc.weakest_limb, 2);
        assert!(rc.instability_event);
        assert_eq!(rc.p, 0.0);

        // Missing constituent slice -> invalid
        let mut missing = ep;
        missing.valid_ankle = false;
        assert!(!score_coupled_adl(&missing).valid);
    }

    #[test]
    fn test_kernels_and_stieltjes_quadrature() {
        for &phase in &[
            RehabPhase::Unknown,
            RehabPhase::Early,
            RehabPhase::Middle,
            RehabPhase::Late,
        ] {
            for &uniform in &[false, true] {
                assert!(approx_eq(swellmark_phi(phase, uniform, 0.0), 0.0, 1e-12));
                assert!(approx_eq(swellmark_phi(phase, uniform, 1.0), 1.0, 1e-12));
                assert_eq!(swellmark_phi_prime(phase, uniform, -0.01), 0.0);
                assert_eq!(swellmark_phi_prime(phase, uniform, 1.01), 0.0);
                assert!(swellmark_phi_prime(phase, uniform, 0.5) > 0.0);

                // Verify derivative via central finite difference at tau=0.72
                let eps = 1e-6;
                let fd = (swellmark_phi(phase, uniform, 0.72 + eps)
                    - swellmark_phi(phase, uniform, 0.72 - eps))
                    / (2.0 * eps);
                let exact_d = swellmark_phi_prime(phase, uniform, 0.72);
                assert!(approx_eq(fd, exact_d, 1e-7));

                // Non-finite tau (NaN, +Inf, -Inf) must always return 0.0
                for &bad_tau in &[f64::NAN, f64::INFINITY, f64::NEG_INFINITY] {
                    assert_eq!(swellmark_phi(phase, uniform, bad_tau), 0.0);
                    assert_eq!(swellmark_phi_prime(phase, uniform, bad_tau), 0.0);
                }
            }
        }

        // Verify Stieltjes identity: (1/N)*sum(phi(p_i)) == sum A_{t_m}(p) * (phi(t_{m+1}) - phi(t_m))
        let ps = [0.21, 0.50, 0.50, 0.68, 0.74, 0.86, 0.94];
        let items: Vec<SliceItem> = ps
            .iter()
            .map(|&p| SliceItem { p, valid: true })
            .collect();
        for &phase in &[RehabPhase::Early, RehabPhase::Middle, RehabPhase::Late] {
            for &uniform in &[false, true] {
                let summ = summarize_slice(&items, phase, uniform);
                let stieltjes = stieltjes_k_phi(&ps, phase, uniform);
                assert!(approx_eq(summ.k_phi, stieltjes, 1e-12));
            }
        }
    }

    #[test]
    fn test_slice_summary_exclusion_and_strict_inequality() {
        let items = [
            SliceItem { p: 0.50, valid: true }, // NOT > 0.50!
            SliceItem { p: 0.70, valid: true }, // > 0.50, NOT > 0.70!
            SliceItem { p: 0.85, valid: true }, // > 0.50, > 0.70, NOT > 0.85!
            SliceItem { p: 0.90, valid: true }, // > 0.50, > 0.70, > 0.85
            SliceItem {
                p: 0.99,
                valid: false,
            },
            SliceItem {
                p: f64::NAN,
                valid: true,
            },
        ];
        let s = summarize_slice(&items, RehabPhase::Early, true);
        assert_eq!(s.n_total, 6);
        assert_eq!(s.n_valid, 4);
        assert_eq!(s.incomplete_count, 2);
        assert!(s.data_incomplete);
        assert_eq!(s.status, "data incomplete");
        assert!(approx_eq(s.valid_coverage, 4.0 / 6.0, 1e-12));
        assert!(approx_eq(s.a50, 0.75, 1e-12));
        assert!(approx_eq(s.a70, 0.50, 1e-12));
        assert!(approx_eq(s.a85, 0.25, 1e-12));
    }

    #[test]
    fn test_pbin_roundtrip_and_strict_validation() {
        let data = PBinData {
            p_type: PType::WcDrive,
            rehab_phase: RehabPhase::Middle,
            patient_id: "SUBJ_0007".to_string(),
            session_id: "S04".to_string(),
            p_values: vec![0.0, 0.5, 0.705, 0.88125, 1.0],
            constitution: ConstitutionalFlags::canonical(),
        };
        let bytes = encode_pbin(&data).expect("encode ok");
        assert_eq!(bytes.len(), 14 + 9 + 3 + 4 * 5);
        assert_eq!(&bytes[0..4], b"APBF");
        assert_eq!(bytes[4], 0x01);
        assert_eq!(bytes[5], 3);
        assert_eq!(bytes[6], 2);
        assert_eq!(bytes[7], 0x00);

        let decoded = decode_pbin(&bytes).expect("decode ok");
        assert_eq!(decoded, data);

        // Truncated
        assert!(decode_pbin(&bytes[..bytes.len() - 1]).is_err());
        // Trailing garbage
        let mut extra = bytes.clone();
        extra.push(0x00);
        assert!(decode_pbin(&extra).is_err());
        // Bad magic
        let mut bad_magic = bytes.clone();
        bad_magic[0] = b'X';
        assert!(decode_pbin(&bad_magic).is_err());
        // Bad version
        let mut bad_ver = bytes.clone();
        bad_ver[4] = 0x02;
        assert!(decode_pbin(&bad_ver).is_err());
        // Bad p_type
        let mut bad_pt = bytes.clone();
        bad_pt[5] = 5;
        assert!(decode_pbin(&bad_pt).is_err());
        // Bad rehab_phase
        let mut bad_ph = bytes.clone();
        bad_ph[6] = 4;
        assert!(decode_pbin(&bad_ph).is_err());
        // Non-zero reserved
        let mut bad_res = bytes.clone();
        bad_res[7] = 1;
        assert!(decode_pbin(&bad_res).is_err());
        // Non-printable ID byte
        let mut bad_id = bytes.clone();
        bad_id[14] = 0x07;
        assert!(decode_pbin(&bad_id).is_err());
        // Out-of-range float32
        let mut bad_f = bytes.clone();
        let len = bad_f.len();
        bad_f[len - 4..len].copy_from_slice(&1.05f32.to_le_bytes());
        assert!(decode_pbin(&bad_f).is_err());
    }

    #[test]
    fn test_p_text_roundtrip_and_defaults() {
        let vals = [0.805, 0.7412, 0.91234567];
        let txt = encode_p_text(
            PType::ArmReach,
            RehabPhase::Early,
            "SUBJ_0007",
            "S04",
            &vals,
        )
        .expect("encode .P");
        let (pt, ph, pid, sid, parsed) = decode_p_text(&txt).expect("decode .P");
        assert_eq!(pt, PType::ArmReach);
        assert_eq!(ph, RehabPhase::Early);
        assert_eq!(pid, "SUBJ_0007");
        assert_eq!(sid, "S04");
        assert_eq!(parsed.len(), 3);
        for (a, b) in parsed.iter().zip(vals.iter()) {
            assert!(approx_eq(*a, *b, 1e-8));
        }

        // Minimal .P with defaults
        let minimal = "# AUTONOMY_P_LOG v1\n0.50\n0.75\n";
        let (pt2, ph2, pid2, sid2, vals2) = decode_p_text(minimal).expect("minimal .P");
        assert_eq!(pt2, PType::ArmReach);
        assert_eq!(ph2, RehabPhase::Unknown);
        assert_eq!(pid2, "");
        assert_eq!(sid2, "");
        assert_eq!(vals2, vec![0.50, 0.75]);

        // Missing header -> error
        assert!(decode_p_text("0.5\n").is_err());
        // Count mismatch -> error
        assert!(decode_p_text("# AUTONOMY_P_LOG v1\n# count=3\n0.5\n0.6\n").is_err());
    }

    #[test]
    fn test_ring_buffer_warmup_and_safety() {
        // ArmReach -> W=10, warmup >= 5
        let mut rb = SafetyRingBuffer::new(PType::ArmReach);
        assert_eq!(rb.window_size, 10);

        // Push 1 bad-sensor item -> ignored by ring, increments incomplete_count
        rb.push(0.90, false, false);
        let s0 = rb.evaluate();
        assert_eq!(s0.n_valid, 0);
        assert_eq!(s0.incomplete_count, 1);
        assert!(s0.last_incomplete);
        assert_eq!(s0.safety, AdvisoryLevel::Green);

        // Push 3 low-quality items (0.45): warmed_up is still false (< 5),
        // so QUALITY & PROGRESSION stay GREEN, while SAFETY turns YELLOW (a50=0 < 0.60) -> actually RED (a50=0 < 0.40)!
        rb.push(0.45, false, true);
        rb.push(0.45, false, true);
        rb.push(0.45, false, true);
        let s1 = rb.evaluate();
        assert!(!s1.warmed_up);
        assert_eq!(s1.safety, AdvisoryLevel::Red);
        assert_eq!(s1.quality, AdvisoryLevel::Green);
        assert_eq!(s1.progression, AdvisoryLevel::Green);

        // Push 4 good items (0.90) -> count=7 (warmed_up=true), a50=4/7=0.5714 (<0.60 -> YELLOW safety),
        // a70=4/7=0.5714 (<0.65 -> YELLOW quality), progression=YELLOW
        for _ in 0..4 {
            rb.push(0.90, false, true);
        }
        let s2 = rb.evaluate();
        assert!(s2.warmed_up);
        assert_eq!(s2.safety, AdvisoryLevel::Yellow);
        assert_eq!(s2.quality, AdvisoryLevel::Yellow);
        assert_eq!(s2.progression, AdvisoryLevel::Yellow);

        // Push 10 more good items to flush out old 0.45 values -> all GREEN
        for _ in 0..10 {
            rb.push(0.90, false, true);
        }
        let s3 = rb.evaluate();
        assert_eq!(s3.n_valid, 10);
        assert_eq!(s3.safety, AdvisoryLevel::Green);
        assert_eq!(s3.quality, AdvisoryLevel::Green);
        assert_eq!(s3.progression, AdvisoryLevel::Green);

        // Single instability triggers immediate SAFETY RED
        rb.push(0.90, true, true);
        let s4 = rb.evaluate();
        assert_eq!(s4.safety, AdvisoryLevel::Red);
        assert_eq!(s4.progression, AdvisoryLevel::Red);
    }

    #[test]
    fn test_rule_engine_s1_to_p3() {
        let mk = |phase, n_valid, a50, a70, a85, pain, aborts, instab| SessionSummary {
            p_type: PType::TaskWalkCarryPlace,
            rehab_phase: phase,
            n_valid,
            n_total: n_valid,
            incomplete_count: 0,
            a50,
            a70,
            a85,
            k_phi: a70,
            mean_pain: pain,
            aborts,
            instability_count: instab,
        };

        // P1 + P2 + P3 firing together on clean walk_carry_place progression
        let sess_p = vec![
            mk(RehabPhase::Early, 30, 0.85, 0.72, 0.35, 0.10, 0, 0),
            mk(RehabPhase::Early, 30, 0.88, 0.75, 0.40, 0.12, 0, 0),
            mk(RehabPhase::Early, 30, 0.90, 0.78, 0.42, 0.15, 0, 0),
        ];
        let r = evaluate_rules(PType::TaskWalkCarryPlace, &sess_p, 14);
        assert!(!r.s1 && !r.s2);
        assert!(r.p1);
        assert!(r.conjunctive_gate_passed);
        assert!(r.p2);
        assert!(r.p3);

        // P3 must be false if modality != TaskWalkCarryPlace
        let r_arm = evaluate_rules(PType::ArmReach, &sess_p, 21);
        assert!(!r_arm.p3);

        // Q1 early stagnation
        let sess_q1 = vec![
            mk(RehabPhase::Early, 25, 0.55, 0.24, 0.05, 0.15, 0, 0),
            mk(RehabPhase::Early, 25, 0.56, 0.27, 0.05, 0.15, 0, 0),
        ];
        let rq1 = evaluate_rules(PType::KneeGait, &sess_q1, 5);
        assert!(rq1.q1);

        // Q2 late plateau
        let sess_q2 = vec![
            mk(RehabPhase::Late, 30, 0.80, 0.62, 0.15, 0.10, 0, 0),
            mk(RehabPhase::Late, 30, 0.82, 0.64, 0.18, 0.10, 0, 0),
            mk(RehabPhase::Late, 30, 0.81, 0.60, 0.14, 0.10, 0, 0),
            mk(RehabPhase::Late, 30, 0.83, 0.66, 0.19, 0.10, 0, 0),
        ];
        let rq2 = evaluate_rules(PType::KneeGait, &sess_q2, 10);
        assert!(rq2.q2);

        // S1 drop >= 0.25 and S2 > 100 events < threshold
        let sess_s = vec![
            mk(RehabPhase::Middle, 60, 0.72, 0.50, 0.20, 0.10, 0, 0),
            mk(RehabPhase::Middle, 60, 0.45, 0.30, 0.10, 0.10, 0, 0),
        ];
        let rs = evaluate_rules(PType::KneeGait, &sess_s, 0);
        assert!(rs.s1); // 0.72 - 0.45 = 0.27 >= 0.25
        assert!(rs.s2); // total_n_valid = 120 > 100, pooled_a50 = 0.585 < 0.60
    }

    #[test]
    fn test_format_g15() {
        assert_eq!(format_g15(0.0), "0");
        assert_eq!(format_g15(-0.0), "0");
        assert_eq!(format_g15(1.0), "1");
        assert_eq!(format_g15(0.5), "0.5");
        assert_eq!(format_g15(0.0001), "0.0001");
        assert_eq!(format_g15(0.00009), "9e-05");
        assert_eq!(format_g15(12345.0), "12345");
        assert_eq!(format_g15(1e15), "1e+15");
    }
}
