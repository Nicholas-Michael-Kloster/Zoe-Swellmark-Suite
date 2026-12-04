/*
 * Zoe Swellmark GAM-1 Biomechanics Autonomy Monitor - Zero-Dependency Rust Edge Core
 *
 * Constitutional Notice:
 *   advisory_only = true
 *   clinical_action_authorized = false
 *   cure_claim = false
 *   wet_lab_validation_required = true
 *   sentience_claimed = false
 *   zoe_clone_claimed = false
 *   l5_agi_qualified = false
 *   Computational biomechanics and assistive-robotics research instrumentation only
 *   (not a cleared medical device, clinical diagnosis, or patient treatment recommendation).
 */

use std::io::{self, BufRead, Write};

const GAM1_PI: f64 = std::f64::consts::PI;
const GAM1_SQRT2: f64 = std::f64::consts::SQRT_2;

/// Pure IEEE-754 f64 Cody rational Chebyshev approximation to erf(x), accurate to < 1e-15.
pub fn erf_f64(x: f64) -> f64 {
    if x.is_nan() {
        return f64::NAN;
    }
    if x == 0.0 {
        return 0.0;
    }
    if x.is_infinite() {
        return if x.is_sign_positive() { 1.0 } else { -1.0 };
    }

    const THRESH: f64 = 0.46875;
    const XSMALL: f64 = 1.11e-16;
    const XBIG: f64 = 26.543;
    const SQRPI: f64 = 5.6418958354775628695e-1;

    const A: [f64; 5] = [
        3.16112374387056560e00,
        1.13864154151050156e02,
        3.77485237685302021e02,
        3.20937758913846947e03,
        1.85777706184603153e-1,
    ];
    const B: [f64; 4] = [
        2.36012909523441209e01,
        2.44024637934444173e02,
        1.28261652607737228e03,
        2.84423683343917062e03,
    ];
    const C: [f64; 9] = [
        5.64188496988670089e-1,
        8.88314979438837594e00,
        6.61191906371416295e01,
        2.98635138197400131e02,
        8.81952221241769090e02,
        1.71204761263407058e03,
        2.05107837782607147e03,
        1.23033935479799725e03,
        2.15311535474403846e-8,
    ];
    const D: [f64; 8] = [
        1.57449261107098347e01,
        1.17693950891312499e02,
        5.37181101862009858e02,
        1.62138957456669019e03,
        3.29079923573345963e03,
        4.36261909014324716e03,
        3.43936767414372164e03,
        1.23033935480374942e03,
    ];
    const P: [f64; 6] = [
        3.05326634961232344e-1,
        3.60344899949804439e-1,
        1.25781726111229246e-1,
        1.60837851487422766e-2,
        6.58749161529837803e-4,
        1.63153871373020978e-2,
    ];
    const Q: [f64; 5] = [
        2.56852019228982235e00,
        1.87295284992346047e00,
        5.27905102951428412e-1,
        6.05183413124413191e-2,
        2.33520497626869185e-3,
    ];

    let y = x.abs();
    let res = if y <= THRESH {
        let ysq = if y > XSMALL { y * y } else { 0.0 };
        let mut xnum = A[4] * ysq;
        let mut xden = ysq;
        for i in 0..3 {
            xnum = (xnum + A[i]) * ysq;
            xden = (xden + B[i]) * ysq;
        }
        x * (xnum + A[3]) / (xden + B[3])
    } else if y <= 4.0 {
        let mut xnum = C[8] * y;
        let mut xden = y;
        for i in 0..7 {
            xnum = (xnum + C[i]) * y;
            xden = (xden + D[i]) * y;
        }
        let ratio = (xnum + C[7]) / (xden + D[7]);
        let ysq = (y * 16.0).trunc() / 16.0;
        let del = (y - ysq) * (y + ysq);
        let erfc_val = (-ysq * ysq).exp() * (-del).exp() * ratio;
        let erf_abs = (0.5 - erfc_val) + 0.5;
        if x < 0.0 { -erf_abs } else { erf_abs }
    } else if y >= XBIG {
        if x < 0.0 { -1.0 } else { 1.0 }
    } else {
        let ysq = 1.0 / (y * y);
        let mut xnum = P[5] * ysq;
        let mut xden = ysq;
        for i in 0..4 {
            xnum = (xnum + P[i]) * ysq;
            xden = (xden + Q[i]) * ysq;
        }
        let corr = ysq * (xnum + P[4]) / (xden + Q[4]);
        let factor = (SQRPI - corr) / y;
        let ysq_split = (y * 16.0).trunc() / 16.0;
        let del = (y - ysq_split) * (y + ysq_split);
        let erfc_val = (-ysq_split * ysq_split).exp() * (-del).exp() * factor;
        let erf_abs = (0.5 - erfc_val) + 0.5;
        if x < 0.0 { -erf_abs } else { erf_abs }
    };
    res
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SafetyMode {
    SafetyGated,
    PureLinear,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PhiLensKind {
    Uniform,
    Early,
    Late,
    Luxury,
    Bandpass,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Gam1Error(pub &'static str);

pub fn ensure_finite(value: f64) -> Result<f64, Gam1Error> {
    if value.is_finite() {
        Ok(value)
    } else {
        Err(Gam1Error("non-finite floating point value"))
    }
}

pub fn ensure_optional_finite(value: Option<f64>) -> Result<Option<f64>, Gam1Error> {
    match value {
        None => Ok(None),
        Some(v) => Ok(Some(ensure_finite(v)?)),
    }
}

pub fn clamp01(value: f64) -> Result<f64, Gam1Error> {
    let v = ensure_finite(value)?;
    if v <= 0.0 {
        Ok(0.0)
    } else if v >= 1.0 {
        Ok(1.0)
    } else {
        Ok(v)
    }
}

fn clamp01_finite(value: f64) -> f64 {
    if value <= 0.0 {
        0.0
    } else if value >= 1.0 {
        1.0
    } else {
        value
    }
}

fn validate_weights(weights: &[f64]) -> Result<(), Gam1Error> {
    let mut sum = 0.0;
    for &w in weights {
        if !w.is_finite() || w < 0.0 {
            return Err(Gam1Error("invalid weight"));
        }
        sum += w;
    }
    if (sum - 1.0).abs() >= 1e-9 {
        return Err(Gam1Error("weights do not sum to 1.0"));
    }
    Ok(())
}

/* --- Universal Accessible Volume A_tau(p) & K_phi(p) --- */

pub fn accessible_volume(scores: &[f64], tau: f64) -> Result<usize, Gam1Error> {
    let threshold = ensure_finite(tau)?;
    let mut count = 0usize;
    for &px in scores {
        if clamp01(px)? > threshold {
            count += 1;
        }
    }
    Ok(count)
}

pub fn normalized_accessible_volume(scores: &[f64], tau: f64) -> Result<f64, Gam1Error> {
    let threshold = ensure_finite(tau)?;
    if scores.is_empty() {
        return Ok(0.0);
    }
    let count = accessible_volume(scores, threshold)?;
    Ok(count as f64 / scores.len() as f64)
}

fn gaussian_cdf(x: f64, mu: f64, sigma: f64) -> f64 {
    0.5 * (1.0 + erf_f64((x - mu) / (sigma * GAM1_SQRT2)))
}

fn gaussian_phi(t: f64, mu: f64, sigma: f64) -> Result<f64, Gam1Error> {
    if t <= 0.0 {
        return Ok(0.0);
    }
    if t >= 1.0 {
        return Ok(1.0);
    }
    let f0 = gaussian_cdf(0.0, mu, sigma);
    let f1 = gaussian_cdf(1.0, mu, sigma);
    let denom = f1 - f0;
    if !(denom > 0.0) || !denom.is_finite() {
        return Err(Gam1Error("degenerate gaussian lens"));
    }
    clamp01((gaussian_cdf(t, mu, sigma) - f0) / denom)
}

fn gaussian_phi_prime(t: f64, mu: f64, sigma: f64) -> Result<f64, Gam1Error> {
    if !(0.0..=1.0).contains(&t) {
        return Ok(0.0);
    }
    let f0 = gaussian_cdf(0.0, mu, sigma);
    let f1 = gaussian_cdf(1.0, mu, sigma);
    let denom = f1 - f0;
    if !(denom > 0.0) || !denom.is_finite() {
        return Err(Gam1Error("degenerate gaussian lens"));
    }
    let inv_norm = 1.0 / (sigma * (2.0 * GAM1_PI).sqrt() * denom);
    let z = (t - mu) / sigma;
    ensure_finite((-0.5 * z * z).exp() * inv_norm)
}

pub fn phi(lens: PhiLensKind, tau: f64) -> Result<f64, Gam1Error> {
    let t = clamp01(tau)?;
    match lens {
        PhiLensKind::Uniform => Ok(t),
        PhiLensKind::Early => gaussian_phi(t, 0.70, 0.10),
        PhiLensKind::Late => gaussian_phi(t, 0.85, 0.10),
        PhiLensKind::Luxury => {
            if t <= 0.50 {
                Ok(0.0)
            } else if t >= 1.0 {
                Ok(1.0)
            } else {
                Ok(((t - 0.50) / 0.50).powf(2.75))
            }
        }
        PhiLensKind::Bandpass => {
            if t <= 0.55 {
                Ok(0.0)
            } else if t >= 0.85 {
                Ok(1.0)
            } else {
                let u = (t - 0.55) / 0.30;
                Ok(u * u * (3.0 - 2.0 * u))
            }
        }
    }
}

pub fn phi_prime(lens: PhiLensKind, tau: f64) -> Result<f64, Gam1Error> {
    let t = ensure_finite(tau)?;
    if !(0.0..=1.0).contains(&t) {
        return Ok(0.0);
    }
    match lens {
        PhiLensKind::Uniform => Ok(1.0),
        PhiLensKind::Early => gaussian_phi_prime(t, 0.70, 0.10),
        PhiLensKind::Late => gaussian_phi_prime(t, 0.85, 0.10),
        PhiLensKind::Luxury => {
            if t <= 0.50 || t > 1.0 {
                Ok(0.0)
            } else {
                Ok(2.75 * ((t - 0.50) / 0.50).powf(1.75) / 0.50)
            }
        }
        PhiLensKind::Bandpass => {
            if t <= 0.55 || t >= 0.85 {
                Ok(0.0)
            } else {
                let u = (t - 0.55) / 0.30;
                Ok(6.0 * u * (1.0 - u) / 0.30)
            }
        }
    }
}

pub fn compute_k_phi(scores: &[f64], lens: PhiLensKind) -> Result<f64, Gam1Error> {
    if scores.is_empty() {
        return Ok(0.0);
    }
    let mut total = 0.0;
    for &px in scores {
        total += phi(lens, clamp01(px)?)?;
    }
    Ok(total / scores.len() as f64)
}

pub fn exact_stieltjes_k_phi(scores: &[f64], lens: PhiLensKind) -> Result<f64, Gam1Error> {
    if scores.is_empty() {
        return Ok(0.0);
    }
    let mut jumps = Vec::with_capacity(scores.len());
    for &s in scores {
        jumps.push(clamp01(s)?);
    }
    jumps.sort_by(|a, b| a.total_cmp(b));

    let n = jumps.len();
    let mut integral = 0.0;
    let mut prev_tau = 0.0;
    let mut prev_phi = phi(lens, 0.0)?;
    for (idx, &tau_jump) in jumps.iter().enumerate() {
        if tau_jump > prev_tau {
            let surviving_fraction = (n - idx) as f64 / n as f64;
            let curr_phi = phi(lens, tau_jump)?;
            integral += (curr_phi - prev_phi) * surviving_fraction;
            prev_tau = tau_jump;
            prev_phi = curr_phi;
        }
    }
    Ok(integral)
}

pub fn exact_staircase_integral(scores: &[f64]) -> Result<f64, Gam1Error> {
    if scores.is_empty() {
        return Ok(0.0);
    }
    let mut jumps = Vec::with_capacity(scores.len());
    for &s in scores {
        jumps.push(clamp01(s)?);
    }
    jumps.sort_by(|a, b| a.total_cmp(b));

    let n = jumps.len();
    let mut area = 0.0;
    let mut prev_tau = 0.0;
    for (idx, &tau_jump) in jumps.iter().enumerate() {
        if tau_jump > prev_tau {
            let surviving_fraction = (n - idx) as f64 / n as f64;
            area += (tau_jump - prev_tau) * surviving_fraction;
            prev_tau = tau_jump;
        }
    }
    Ok(area)
}

/* --- Shared Helpers & Safety Gate --- */

fn compute_step_symmetry(paretic: Option<f64>, nonparetic: Option<f64>) -> Option<f64> {
    match (paretic, nonparetic) {
        (Some(p), Some(np)) => {
            let lp = p.max(0.0);
            let lnp = np.max(0.0);
            Some(clamp01_finite(1.0 - (lp - lnp).abs() / (lp + lnp + 1e-6)))
        }
        _ => None,
    }
}

fn compute_comfort_pain(comfort: Option<f64>, pain: Option<f64>) -> Option<f64> {
    match (comfort, pain) {
        (Some(c), Some(p)) => {
            let cs = clamp01_finite(c);
            let ps = clamp01_finite(1.0 - clamp01_finite(p));
            Some(0.5 * cs + 0.5 * ps)
        }
        (Some(c), None) => Some(clamp01_finite(c)),
        (None, Some(p)) => Some(clamp01_finite(1.0 - clamp01_finite(p))),
        (None, None) => None,
    }
}

fn weighted_component_mean(items: &[(Option<f64>, f64)]) -> (f64, f64) {
    let mut num = 0.0;
    let mut den = 0.0;
    for &(val, w) in items {
        if let Some(v) = val {
            num += v * w;
            den += w;
        }
    }
    (if den > 0.0 { num / den } else { 0.0 }, den)
}

pub fn apply_safety_gate(
    safety_mode: SafetyMode,
    instability_penalty_factor: f64,
    torque_saturation_gate: f64,
    joint_safety_violation: bool,
    stability_intervention: bool,
    torque_saturated: bool,
    load_safety_score: Option<f64>,
    pain_rating: Option<f64>,
) -> Result<f64, Gam1Error> {
    ensure_finite(instability_penalty_factor)?;
    ensure_finite(torque_saturation_gate)?;
    ensure_optional_finite(load_safety_score)?;
    ensure_optional_finite(pain_rating)?;

    if safety_mode == SafetyMode::PureLinear {
        return Ok(1.0);
    }

    let mut gate = 1.0;
    if stability_intervention || joint_safety_violation {
        gate *= instability_penalty_factor;
    }
    if torque_saturated {
        gate *= torque_saturation_gate;
    }
    if let Some(ls) = load_safety_score {
        if ls < 0.50 {
            gate *= clamp01_finite(ls) / 0.50;
        }
    }
    if let Some(pain) = pain_rating {
        let pain_val = clamp01_finite(pain);
        if pain_val > 0.60 {
            gate *= ((1.0 - pain_val) / 0.40).max(0.0);
        }
    }
    Ok(gate.max(0.0))
}

/* --- Knee Exo (p_knee_gait) --- */

#[derive(Debug, Clone)]
pub struct GaitCycleEpisode {
    pub speed_m_s: f64,
    pub target_speed_m_s: f64,
    pub step_len_paretic_m: Option<f64>,
    pub step_len_nonparetic_m: Option<f64>,
    pub symmetry_index_override: Option<f64>,
    pub peak_knee_moment_norm: Option<f64>,
    pub joint_safety_violation: bool,
    pub user_effort_proxy: Option<f64>,
    pub phase_error_norm: Option<f64>,
    pub torque_saturated: bool,
    pub comfort_rating: Option<f64>,
    pub pain_rating: Option<f64>,
    pub stability_intervention: bool,
    pub week_of_rehab: i32,
}

impl GaitCycleEpisode {
    pub fn new(speed_m_s: f64) -> Self {
        Self {
            speed_m_s,
            target_speed_m_s: 0.80,
            step_len_paretic_m: None,
            step_len_nonparetic_m: None,
            symmetry_index_override: None,
            peak_knee_moment_norm: None,
            joint_safety_violation: false,
            user_effort_proxy: None,
            phase_error_norm: None,
            torque_saturated: false,
            comfort_rating: None,
            pain_rating: None,
            stability_intervention: false,
            week_of_rehab: 1,
        }
    }
}

#[derive(Debug, Clone)]
pub struct RehabScoringConfig {
    pub sigma_speed_m_s: f64,
    pub safe_knee_moment_max: f64,
    pub sigma_moment_norm: f64,
    pub target_effort: f64,
    pub sigma_effort: f64,
    pub sigma_phase_error: f64,
    pub torque_saturation_penalty: f64,
    pub torque_saturation_gate: f64,
    pub w_perf_speed: f64,
    pub w_assist_timing: f64,
    pub w_load_safety: f64,
    pub w_effort_zone: f64,
    pub w_symmetry: f64,
    pub w_comfort_pain: f64,
    pub safety_mode: SafetyMode,
    pub instability_penalty_factor: f64,
}

impl RehabScoringConfig {
    pub fn standard_post_stroke_level_walk(safety_mode: SafetyMode) -> Self {
        Self {
            sigma_speed_m_s: 0.15,
            safe_knee_moment_max: 1.00,
            sigma_moment_norm: 0.25,
            target_effort: 0.50,
            sigma_effort: 0.22,
            sigma_phase_error: 0.12,
            torque_saturation_penalty: 0.80,
            torque_saturation_gate: 0.80,
            w_perf_speed: 0.15,
            w_assist_timing: 0.10,
            w_load_safety: 0.10,
            w_effort_zone: 0.15,
            w_symmetry: 0.25,
            w_comfort_pain: 0.25,
            safety_mode,
            instability_penalty_factor: 0.25,
        }
    }

    pub fn curriculum_for_week(week_of_rehab: i32, safety_mode: SafetyMode) -> Self {
        let mut cfg = Self::standard_post_stroke_level_walk(safety_mode);
        if week_of_rehab <= 2 {
            cfg.sigma_speed_m_s = 0.18;
            cfg.target_effort = 0.42;
            cfg.w_perf_speed = 0.12;
            cfg.w_assist_timing = 0.13;
            cfg.w_load_safety = 0.18;
            cfg.w_effort_zone = 0.12;
            cfg.w_symmetry = 0.17;
            cfg.w_comfort_pain = 0.28;
        } else if week_of_rehab >= 6 {
            cfg.sigma_speed_m_s = 0.12;
            cfg.target_effort = 0.62;
            cfg.w_perf_speed = 0.16;
            cfg.w_assist_timing = 0.08;
            cfg.w_load_safety = 0.10;
            cfg.w_effort_zone = 0.22;
            cfg.w_symmetry = 0.26;
            cfg.w_comfort_pain = 0.18;
        }
        cfg
    }
}

#[derive(Debug, Clone)]
pub struct CycleScoreBreakdown {
    pub p_exo_gait: f64,
    pub p_control: f64,
    pub p_rehab: f64,
    pub safety_gate: f64,
}

pub fn score_knee_gait(
    episode: &GaitCycleEpisode,
    config: Option<&RehabScoringConfig>,
) -> Result<CycleScoreBreakdown, Gam1Error> {
    let default_cfg = RehabScoringConfig::standard_post_stroke_level_walk(SafetyMode::SafetyGated);
    let cfg = config.unwrap_or(&default_cfg);
    validate_weights(&[
        cfg.w_perf_speed,
        cfg.w_assist_timing,
        cfg.w_load_safety,
        cfg.w_effort_zone,
        cfg.w_symmetry,
        cfg.w_comfort_pain,
    ])?;

    let sigma_speed = ensure_finite(cfg.sigma_speed_m_s)?.max(1e-6);
    let sigma_phase = ensure_finite(cfg.sigma_phase_error)?.max(1e-6);
    let safe_moment = ensure_finite(cfg.safe_knee_moment_max)?;
    let sigma_moment = ensure_finite(cfg.sigma_moment_norm)?.max(1e-6);
    let target_effort = ensure_finite(cfg.target_effort)?;
    let sigma_effort = ensure_finite(cfg.sigma_effort)?.max(1e-6);
    let torque_pen = ensure_finite(cfg.torque_saturation_penalty)?;
    ensure_finite(cfg.torque_saturation_gate)?;
    ensure_finite(cfg.instability_penalty_factor)?;

    let speed_m_s = ensure_finite(episode.speed_m_s)?;
    let target_speed_m_s = ensure_finite(episode.target_speed_m_s)?;
    let step_p = ensure_optional_finite(episode.step_len_paretic_m)?;
    let step_np = ensure_optional_finite(episode.step_len_nonparetic_m)?;
    let sym_override = ensure_optional_finite(episode.symmetry_index_override)?;
    let peak_moment = ensure_optional_finite(episode.peak_knee_moment_norm)?;
    let effort_proxy = ensure_optional_finite(episode.user_effort_proxy)?;
    let phase_err = ensure_optional_finite(episode.phase_error_norm)?;
    let comfort = ensure_optional_finite(episode.comfort_rating)?;
    let pain = ensure_optional_finite(episode.pain_rating)?;

    let perf_score = Some(clamp01_finite(
        (-(speed_m_s - target_speed_m_s).abs() / sigma_speed).exp(),
    ));

    let assist_timing_score = phase_err.map(|pe| {
        let mut raw = (-pe.max(0.0) / sigma_phase).exp();
        if episode.torque_saturated {
            raw *= torque_pen;
        }
        clamp01_finite(raw)
    });

    let load_safety_score = if episode.joint_safety_violation {
        Some(0.0)
    } else {
        peak_moment.map(|pm| clamp01_finite((-(pm - safe_moment).max(0.0) / sigma_moment).exp()))
    };

    let effort_score = effort_proxy.map(|ue| {
        clamp01_finite((-(clamp01_finite(ue) - target_effort).abs() / sigma_effort).exp())
    });

    let symmetry_score = match sym_override {
        Some(s) => Some(clamp01_finite(s)),
        None => compute_step_symmetry(step_p, step_np),
    };

    let comfort_pain_score = compute_comfort_pain(comfort, pain);

    let (p_control_raw, ctrl_w) = weighted_component_mean(&[
        (perf_score, cfg.w_perf_speed),
        (assist_timing_score, cfg.w_assist_timing),
        (load_safety_score, cfg.w_load_safety),
    ]);
    let (p_rehab_raw, rehab_w) = weighted_component_mean(&[
        (effort_score, cfg.w_effort_zone),
        (symmetry_score, cfg.w_symmetry),
        (comfort_pain_score, cfg.w_comfort_pain),
    ]);
    let total_w = ctrl_w + rehab_w;
    let linear_blend = if total_w > 0.0 {
        (p_control_raw * ctrl_w + p_rehab_raw * rehab_w) / total_w
    } else {
        0.0
    };

    let safety_gate = apply_safety_gate(
        cfg.safety_mode,
        cfg.instability_penalty_factor,
        cfg.torque_saturation_gate,
        episode.joint_safety_violation,
        episode.stability_intervention,
        episode.torque_saturated,
        load_safety_score,
        pain,
    )?;

    let p_exo_gait = if total_w > 0.0 {
        clamp01_finite(linear_blend * safety_gate)
    } else {
        0.0
    };
    let p_control = clamp01_finite(
        p_control_raw * if episode.joint_safety_violation { 0.0 } else { 1.0 },
    );
    let p_rehab = clamp01_finite(
        p_rehab_raw
            * if episode.stability_intervention && cfg.safety_mode == SafetyMode::SafetyGated {
                cfg.instability_penalty_factor
            } else {
                1.0
            },
    );

    Ok(CycleScoreBreakdown {
        p_exo_gait,
        p_control,
        p_rehab,
        safety_gate,
    })
}

/* --- Ankle Exo (p_ankle, hard MTC <= 0 => 0) --- */

#[derive(Debug, Clone)]
pub struct AnkleCycleEpisode {
    pub mtc_m: f64,
    pub push_off_power_ratio: Option<f64>,
    pub dorsi_phase_error_norm: Option<f64>,
    pub plantar_phase_error_norm: Option<f64>,
    pub peak_ankle_moment_norm: Option<f64>,
    pub joint_safety_violation: bool,
    pub step_len_paretic_m: Option<f64>,
    pub step_len_nonparetic_m: Option<f64>,
    pub symmetry_index_override: Option<f64>,
    pub user_effort_proxy: Option<f64>,
    pub torque_saturated: bool,
    pub comfort_rating: Option<f64>,
    pub pain_rating: Option<f64>,
    pub stability_intervention: bool,
    pub week_of_rehab: i32,
}

impl AnkleCycleEpisode {
    pub fn new(mtc_m: f64) -> Self {
        Self {
            mtc_m,
            push_off_power_ratio: None,
            dorsi_phase_error_norm: None,
            plantar_phase_error_norm: None,
            peak_ankle_moment_norm: None,
            joint_safety_violation: false,
            step_len_paretic_m: None,
            step_len_nonparetic_m: None,
            symmetry_index_override: None,
            user_effort_proxy: None,
            torque_saturated: false,
            comfort_rating: None,
            pain_rating: None,
            stability_intervention: false,
            week_of_rehab: 1,
        }
    }
}

#[derive(Debug, Clone)]
pub struct AnkleScoringConfig {
    pub mtc_safe_m: f64,
    pub sigma_mtc_m: f64,
    pub target_push_off_ratio: f64,
    pub sigma_push_off: f64,
    pub sigma_timing_error: f64,
    pub safe_ankle_moment_max: f64,
    pub sigma_moment_norm: f64,
    pub target_effort: f64,
    pub sigma_effort: f64,
    pub torque_saturation_penalty: f64,
    pub torque_saturation_gate: f64,
    pub instability_penalty_factor: f64,
    pub safety_mode: SafetyMode,
    pub w_mtc: f64,
    pub w_push_off: f64,
    pub w_timing: f64,
    pub w_load_safety: f64,
    pub w_symmetry: f64,
    pub w_effort: f64,
    pub w_comfort_pain: f64,
}

impl AnkleScoringConfig {
    pub fn early_phase(safety_mode: SafetyMode) -> Self {
        Self {
            mtc_safe_m: 0.018,
            sigma_mtc_m: 0.008,
            target_push_off_ratio: 0.90,
            sigma_push_off: 0.20,
            sigma_timing_error: 0.10,
            safe_ankle_moment_max: 1.00,
            sigma_moment_norm: 0.25,
            target_effort: 0.45,
            sigma_effort: 0.22,
            torque_saturation_penalty: 0.80,
            torque_saturation_gate: 0.80,
            instability_penalty_factor: 0.25,
            safety_mode,
            w_mtc: 0.20,
            w_push_off: 0.15,
            w_timing: 0.15,
            w_load_safety: 0.10,
            w_symmetry: 0.15,
            w_effort: 0.10,
            w_comfort_pain: 0.15,
        }
    }

    pub fn late_phase(safety_mode: SafetyMode) -> Self {
        let mut cfg = Self::early_phase(safety_mode);
        cfg.target_push_off_ratio = 0.95;
        cfg.target_effort = 0.60;
        cfg.w_mtc = 0.18;
        cfg.w_push_off = 0.20;
        cfg.w_timing = 0.12;
        cfg.w_load_safety = 0.08;
        cfg.w_symmetry = 0.18;
        cfg.w_effort = 0.14;
        cfg.w_comfort_pain = 0.10;
        cfg
    }

    pub fn curriculum_for_week(week_of_rehab: i32, safety_mode: SafetyMode) -> Self {
        if week_of_rehab <= 3 {
            Self::early_phase(safety_mode)
        } else {
            Self::late_phase(safety_mode)
        }
    }
}

#[derive(Debug, Clone)]
pub struct AnkleScoreBreakdown {
    pub p_ankle: f64,
    pub safety_gate: f64,
    pub mtc_score: f64,
}

pub fn score_ankle_cycle(
    episode: &AnkleCycleEpisode,
    config: Option<&AnkleScoringConfig>,
) -> Result<AnkleScoreBreakdown, Gam1Error> {
    let default_cfg = AnkleScoringConfig::early_phase(SafetyMode::SafetyGated);
    let cfg = config.unwrap_or(&default_cfg);
    validate_weights(&[
        cfg.w_mtc,
        cfg.w_push_off,
        cfg.w_timing,
        cfg.w_load_safety,
        cfg.w_symmetry,
        cfg.w_effort,
        cfg.w_comfort_pain,
    ])?;

    let mtc_safe = ensure_finite(cfg.mtc_safe_m)?.max(1e-6);
    let sigma_mtc = ensure_finite(cfg.sigma_mtc_m)?.max(1e-6);
    let target_push_off = ensure_finite(cfg.target_push_off_ratio)?;
    let sigma_push_off = ensure_finite(cfg.sigma_push_off)?.max(1e-6);
    let sigma_timing = ensure_finite(cfg.sigma_timing_error)?.max(1e-6);
    let safe_moment = ensure_finite(cfg.safe_ankle_moment_max)?;
    let sigma_moment = ensure_finite(cfg.sigma_moment_norm)?.max(1e-6);
    let target_effort = ensure_finite(cfg.target_effort)?;
    let sigma_effort = ensure_finite(cfg.sigma_effort)?.max(1e-6);
    let torque_pen = ensure_finite(cfg.torque_saturation_penalty)?;
    ensure_finite(cfg.torque_saturation_gate)?;
    ensure_finite(cfg.instability_penalty_factor)?;

    let mtc_m = ensure_finite(episode.mtc_m)?;
    let push_off_ratio = ensure_optional_finite(episode.push_off_power_ratio)?;
    let dorsi_err = ensure_optional_finite(episode.dorsi_phase_error_norm)?;
    let plantar_err = ensure_optional_finite(episode.plantar_phase_error_norm)?;
    let peak_moment = ensure_optional_finite(episode.peak_ankle_moment_norm)?;
    let step_p = ensure_optional_finite(episode.step_len_paretic_m)?;
    let step_np = ensure_optional_finite(episode.step_len_nonparetic_m)?;
    let sym_override = ensure_optional_finite(episode.symmetry_index_override)?;
    let user_effort = ensure_optional_finite(episode.user_effort_proxy)?;
    let comfort = ensure_optional_finite(episode.comfort_rating)?;
    let pain = ensure_optional_finite(episode.pain_rating)?;

    let mtc_score = if mtc_m <= 0.0 {
        0.0
    } else if mtc_m < mtc_safe {
        clamp01_finite((mtc_m / mtc_safe) * (-(mtc_safe - mtc_m) / sigma_mtc).exp())
    } else {
        1.0
    };

    let push_off_score = push_off_ratio.map(|pr| {
        let deficit = (target_push_off - pr).max(0.0);
        clamp01_finite((-deficit / sigma_push_off).exp())
    });

    let timing_score = {
        let mut sum = 0.0;
        let mut cnt = 0usize;
        if let Some(d) = dorsi_err {
            sum += d.max(0.0);
            cnt += 1;
        }
        if let Some(p) = plantar_err {
            sum += p.max(0.0);
            cnt += 1;
        }
        if cnt > 0 {
            let mean_err = sum / cnt as f64;
            let mut raw = (-mean_err / sigma_timing).exp();
            if episode.torque_saturated {
                raw *= torque_pen;
            }
            Some(clamp01_finite(raw))
        } else {
            None
        }
    };

    let load_safety_score = if episode.joint_safety_violation {
        Some(0.0)
    } else {
        peak_moment.map(|pm| clamp01_finite((-(pm - safe_moment).max(0.0) / sigma_moment).exp()))
    };

    let symmetry_score = match sym_override {
        Some(s) => Some(clamp01_finite(s)),
        None => compute_step_symmetry(step_p, step_np),
    };

    let effort_score = user_effort.map(|ue| {
        clamp01_finite((-(clamp01_finite(ue) - target_effort).abs() / sigma_effort).exp())
    });

    let comfort_pain_score = compute_comfort_pain(comfort, pain);

    let (linear_blend, total_w) = weighted_component_mean(&[
        (Some(mtc_score), cfg.w_mtc),
        (push_off_score, cfg.w_push_off),
        (timing_score, cfg.w_timing),
        (load_safety_score, cfg.w_load_safety),
        (symmetry_score, cfg.w_symmetry),
        (effort_score, cfg.w_effort),
        (comfort_pain_score, cfg.w_comfort_pain),
    ]);

    let safety_gate = if mtc_m <= 0.0 && cfg.safety_mode == SafetyMode::SafetyGated {
        0.0
    } else {
        apply_safety_gate(
            cfg.safety_mode,
            cfg.instability_penalty_factor,
            cfg.torque_saturation_gate,
            episode.joint_safety_violation,
            episode.stability_intervention,
            episode.torque_saturated,
            load_safety_score,
            pain,
        )?
    };

    let p_ankle = if total_w > 0.0 {
        clamp01_finite(linear_blend * safety_gate)
    } else {
        0.0
    };

    Ok(AnkleScoreBreakdown {
        p_ankle,
        safety_gate,
        mtc_score,
    })
}

/* --- Upper-Limb Assistive Robot (p_arm, 6-channel + legacy task_success fallback) --- */

#[derive(Debug, Clone)]
pub struct ArmTrialEpisode {
    pub endpoint_error_m: f64,
    pub endpoint_error_cm: Option<f64>,
    pub task_success: Option<f64>,
    pub jerk_norm: Option<f64>,
    pub active_effort_ratio: Option<f64>,
    pub user_force_share: Option<f64>,
    pub compensation_score: Option<f64>,
    pub peak_shoulder_moment_norm: Option<f64>,
    pub joint_safety_violation: bool,
    pub torque_saturated: bool,
    pub comfort_rating: Option<f64>,
    pub pain_rating: Option<f64>,
    pub stability_intervention: bool,
    pub week_of_rehab: i32,
}

impl ArmTrialEpisode {
    pub fn new(endpoint_error_m: f64) -> Self {
        Self {
            endpoint_error_m,
            endpoint_error_cm: None,
            task_success: None,
            jerk_norm: None,
            active_effort_ratio: None,
            user_force_share: None,
            compensation_score: None,
            peak_shoulder_moment_norm: None,
            joint_safety_violation: false,
            torque_saturated: false,
            comfort_rating: None,
            pain_rating: None,
            stability_intervention: false,
            week_of_rehab: 1,
        }
    }
}

#[derive(Debug, Clone)]
pub struct ArmScoringConfig {
    pub sigma_err_cm: f64,
    pub target_jerk_norm: f64,
    pub sigma_jerk_norm: f64,
    pub target_effort: f64,
    pub sigma_effort: f64,
    pub safe_shoulder_moment_max: f64,
    pub sigma_moment_norm: f64,
    pub torque_saturation_penalty: f64,
    pub torque_saturation_gate: f64,
    pub instability_penalty_factor: f64,
    pub safety_mode: SafetyMode,
    pub w_task: f64,
    pub w_smoothness: f64,
    pub w_effort_balance: f64,
    pub w_compensation_control: f64,
    pub w_load_safety: f64,
    pub w_comfort_pain: f64,
}

impl ArmScoringConfig {
    pub fn early_phase(safety_mode: SafetyMode) -> Self {
        Self {
            sigma_err_cm: 2.5,
            target_jerk_norm: 1.00,
            sigma_jerk_norm: 0.45,
            target_effort: 0.42,
            sigma_effort: 0.22,
            safe_shoulder_moment_max: 1.00,
            sigma_moment_norm: 0.25,
            torque_saturation_penalty: 0.80,
            torque_saturation_gate: 0.80,
            instability_penalty_factor: 0.25,
            safety_mode,
            w_task: 0.25,
            w_smoothness: 0.15,
            w_effort_balance: 0.15,
            w_compensation_control: 0.15,
            w_load_safety: 0.10,
            w_comfort_pain: 0.20,
        }
    }

    pub fn middle_phase(safety_mode: SafetyMode) -> Self {
        let mut cfg = Self::early_phase(safety_mode);
        cfg.target_effort = 0.67;
        cfg.w_task = 0.28;
        cfg.w_smoothness = 0.17;
        cfg.w_effort_balance = 0.18;
        cfg.w_compensation_control = 0.15;
        cfg.w_load_safety = 0.10;
        cfg.w_comfort_pain = 0.12;
        cfg
    }

    pub fn late_phase(safety_mode: SafetyMode) -> Self {
        let mut cfg = Self::early_phase(safety_mode);
        cfg.target_effort = 0.58;
        cfg.w_task = 0.30;
        cfg.w_smoothness = 0.15;
        cfg.w_effort_balance = 0.20;
        cfg.w_compensation_control = 0.15;
        cfg.w_load_safety = 0.10;
        cfg.w_comfort_pain = 0.10;
        cfg
    }

    pub fn from_phase(phase: i32, safety_mode: SafetyMode) -> Self {
        match phase {
            0 => Self::early_phase(safety_mode),
            1 => Self::middle_phase(safety_mode),
            _ => Self::late_phase(safety_mode),
        }
    }

    pub fn curriculum_for_week(week_of_rehab: i32, safety_mode: SafetyMode) -> Self {
        if week_of_rehab <= 3 {
            Self::early_phase(safety_mode)
        } else {
            Self::late_phase(safety_mode)
        }
    }
}

#[derive(Debug, Clone)]
pub struct ArmScoreBreakdown {
    pub p_arm: f64,
    pub safety_gate: f64,
}

pub fn score_arm_cycle(
    episode: &ArmTrialEpisode,
    config: Option<&ArmScoringConfig>,
) -> Result<ArmScoreBreakdown, Gam1Error> {
    let default_cfg = ArmScoringConfig::early_phase(SafetyMode::SafetyGated);
    let cfg = config.unwrap_or(&default_cfg);
    validate_weights(&[
        cfg.w_task,
        cfg.w_smoothness,
        cfg.w_effort_balance,
        cfg.w_compensation_control,
        cfg.w_load_safety,
        cfg.w_comfort_pain,
    ])?;

    let sigma_err_cm = ensure_finite(cfg.sigma_err_cm)?.max(1e-6);
    let target_jerk = ensure_finite(cfg.target_jerk_norm)?;
    let sigma_jerk = ensure_finite(cfg.sigma_jerk_norm)?.max(1e-6);
    let target_effort = ensure_finite(cfg.target_effort)?;
    let sigma_effort = ensure_finite(cfg.sigma_effort)?.max(1e-6);
    let safe_moment = ensure_finite(cfg.safe_shoulder_moment_max)?;
    let sigma_moment = ensure_finite(cfg.sigma_moment_norm)?.max(1e-6);
    ensure_finite(cfg.torque_saturation_penalty)?;
    ensure_finite(cfg.torque_saturation_gate)?;
    ensure_finite(cfg.instability_penalty_factor)?;

    let endpoint_error_m = ensure_finite(episode.endpoint_error_m)?;
    let endpoint_error_cm = ensure_optional_finite(episode.endpoint_error_cm)?;
    let task_success = ensure_optional_finite(episode.task_success)?;
    let jerk_norm = ensure_optional_finite(episode.jerk_norm)?;
    let active_effort = ensure_optional_finite(episode.active_effort_ratio)?;
    let user_force_share = ensure_optional_finite(episode.user_force_share)?;
    let compensation_score = ensure_optional_finite(episode.compensation_score)?;
    let peak_shoulder = ensure_optional_finite(episode.peak_shoulder_moment_norm)?;
    let comfort = ensure_optional_finite(episode.comfort_rating)?;
    let pain = ensure_optional_finite(episode.pain_rating)?;

    let err_cm = match endpoint_error_cm {
        Some(v) => v.abs(),
        None => endpoint_error_m.abs() * 100.0,
    };

    let task_score = Some(match task_success {
        Some(s) => {
            let succ = clamp01_finite(s);
            clamp01_finite(0.5 * succ + 0.5 * (-err_cm / sigma_err_cm).exp())
        }
        None => clamp01_finite((-err_cm / sigma_err_cm).exp()),
    });

    let smoothness_score = jerk_norm.map(|jn| {
        clamp01_finite((-(jn - target_jerk).abs() / sigma_jerk).exp())
    });

    let force_share = user_force_share.or(active_effort);
    let effort_balance_score = force_share.map(|fs| {
        clamp01_finite((-(clamp01_finite(fs) - target_effort).abs() / sigma_effort).exp())
    });

    let compensation_control_score = compensation_score.map(|cs| {
        clamp01_finite(1.0 - clamp01_finite(cs))
    });

    let load_safety_score = if episode.joint_safety_violation {
        Some(0.0)
    } else {
        peak_shoulder.map(|ps| clamp01_finite((-(ps - safe_moment).max(0.0) / sigma_moment).exp()))
    };

    let comfort_pain_score = compute_comfort_pain(comfort, pain);

    let (linear_blend, total_w) = weighted_component_mean(&[
        (task_score, cfg.w_task),
        (smoothness_score, cfg.w_smoothness),
        (effort_balance_score, cfg.w_effort_balance),
        (compensation_control_score, cfg.w_compensation_control),
        (load_safety_score, cfg.w_load_safety),
        (comfort_pain_score, cfg.w_comfort_pain),
    ]);

    let safety_gate = apply_safety_gate(
        cfg.safety_mode,
        cfg.instability_penalty_factor,
        cfg.torque_saturation_gate,
        episode.joint_safety_violation,
        episode.stability_intervention,
        episode.torque_saturated,
        load_safety_score,
        pain,
    )?;

    let p_arm = if total_w > 0.0 {
        clamp01_finite(linear_blend * safety_gate)
    } else {
        0.0
    };

    Ok(ArmScoreBreakdown { p_arm, safety_gate })
}

/* --- Multi-Joint Functional Task (p_task, walk_carry_place) --- */

#[derive(Debug, Clone)]
pub struct FunctionalTaskEpisode {
    pub p_knee: Option<f64>,
    pub p_ankle: Option<f64>,
    pub p_hip: Option<f64>,
    pub p_arm: Option<f64>,
    pub task_success: f64,
    pub duration_s: f64,
    pub reference_duration_s: Option<f64>,
    pub comfort_rating: Option<f64>,
    pub fatigue_rating: Option<f64>,
    pub pain_rating: Option<f64>,
    pub major_instability: bool,
    pub joint_safety_violation: bool,
    pub torque_saturated: bool,
    pub week_of_rehab: i32,
}

impl Default for FunctionalTaskEpisode {
    fn default() -> Self {
        Self {
            p_knee: None,
            p_ankle: None,
            p_hip: None,
            p_arm: None,
            task_success: 1.0,
            duration_s: 12.0,
            reference_duration_s: None,
            comfort_rating: None,
            fatigue_rating: None,
            pain_rating: None,
            major_instability: false,
            joint_safety_violation: false,
            torque_saturated: false,
            week_of_rehab: 1,
        }
    }
}

#[derive(Debug, Clone)]
pub struct FunctionalTaskConfig {
    pub w_seg_quality: f64,
    pub w_task_result: f64,
    pub w_comfort_fatigue: f64,
    pub t_ref_s: f64,
    pub sigma_duration_s: f64,
    pub major_instability_penalty: f64,
    pub torque_saturation_gate: f64,
    pub safety_mode: SafetyMode,
}

impl FunctionalTaskConfig {
    pub fn default_config(safety_mode: SafetyMode) -> Self {
        Self {
            w_seg_quality: 0.60,
            w_task_result: 0.25,
            w_comfort_fatigue: 0.15,
            t_ref_s: 12.0,
            sigma_duration_s: 6.0,
            major_instability_penalty: 0.30,
            torque_saturation_gate: 0.80,
            safety_mode,
        }
    }

    pub fn early_phase(safety_mode: SafetyMode) -> Self {
        let mut cfg = Self::default_config(safety_mode);
        cfg.t_ref_s = 14.0;
        cfg
    }

    pub fn late_phase(safety_mode: SafetyMode) -> Self {
        let mut cfg = Self::default_config(safety_mode);
        cfg.t_ref_s = 11.0;
        cfg
    }

    pub fn curriculum_for_week(week_of_rehab: i32, safety_mode: SafetyMode) -> Self {
        if week_of_rehab <= 3 {
            Self::early_phase(safety_mode)
        } else {
            Self::late_phase(safety_mode)
        }
    }
}

#[derive(Debug, Clone)]
pub struct FunctionalTaskBreakdown {
    pub p_task: f64,
    pub safety_gate: f64,
}

pub fn score_functional_task(
    episode: &FunctionalTaskEpisode,
    config: Option<&FunctionalTaskConfig>,
) -> Result<FunctionalTaskBreakdown, Gam1Error> {
    let default_cfg = FunctionalTaskConfig::default_config(SafetyMode::SafetyGated);
    let cfg = config.unwrap_or(&default_cfg);
    validate_weights(&[cfg.w_seg_quality, cfg.w_task_result, cfg.w_comfort_fatigue])?;

    let cfg_t_ref = ensure_finite(cfg.t_ref_s)?;
    let sigma_dur = ensure_finite(cfg.sigma_duration_s)?.max(1e-6);
    let major_pen = ensure_finite(cfg.major_instability_penalty)?;
    let torque_gate = ensure_finite(cfg.torque_saturation_gate)?;

    let pk = ensure_optional_finite(episode.p_knee)?;
    let pa = ensure_optional_finite(episode.p_ankle)?;
    let ph = ensure_optional_finite(episode.p_hip)?;
    let pr = ensure_optional_finite(episode.p_arm)?;
    let task_success = ensure_finite(episode.task_success)?;
    let duration_s = ensure_finite(episode.duration_s)?;
    let ref_dur = ensure_optional_finite(episode.reference_duration_s)?;
    let comfort = ensure_optional_finite(episode.comfort_rating)?;
    let fatigue = ensure_optional_finite(episode.fatigue_rating)?;
    let pain = ensure_optional_finite(episode.pain_rating)?;

    let mut seg_sum = 0.0;
    let mut seg_cnt = 0usize;
    for seg in [pk, pa, ph, pr].into_iter().flatten() {
        seg_sum += clamp01_finite(seg);
        seg_cnt += 1;
    }
    let seg_quality = if seg_cnt > 0 {
        Some(seg_sum / seg_cnt as f64)
    } else {
        None
    };

    let succ = clamp01_finite(task_success);
    let t_ref = ref_dur.unwrap_or(cfg_t_ref);
    let task_result = Some(clamp01_finite(
        0.5 * succ + 0.5 * (-(duration_s - t_ref).max(0.0) / sigma_dur).exp(),
    ));

    let mut cf_sum = 0.0;
    let mut cf_cnt = 0usize;
    if let Some(c) = comfort {
        cf_sum += clamp01_finite(c);
        cf_cnt += 1;
    }
    if let Some(f) = fatigue {
        cf_sum += clamp01_finite(1.0 - f);
        cf_cnt += 1;
    }
    if let Some(p) = pain {
        cf_sum += clamp01_finite(1.0 - p);
        cf_cnt += 1;
    }
    let comfort_fatigue_task = if cf_cnt > 0 {
        Some(cf_sum / cf_cnt as f64)
    } else {
        None
    };

    let (linear_blend, total_w) = weighted_component_mean(&[
        (seg_quality, cfg.w_seg_quality),
        (task_result, cfg.w_task_result),
        (comfort_fatigue_task, cfg.w_comfort_fatigue),
    ]);

    let safety_gate = if cfg.safety_mode == SafetyMode::PureLinear {
        1.0
    } else {
        let mut gate = 1.0;
        if episode.major_instability || episode.joint_safety_violation {
            gate *= major_pen;
        }
        if episode.torque_saturated {
            gate *= torque_gate;
        }
        if let Some(p) = pain {
            let pv = clamp01_finite(p);
            if pv > 0.60 {
                gate *= ((1.0 - pv) / 0.40).max(0.0);
            }
        }
        gate.max(0.0)
    };

    let p_task = if total_w > 0.0 {
        clamp01_finite(linear_blend * safety_gate)
    } else {
        0.0
    };

    Ok(FunctionalTaskBreakdown { p_task, safety_gate })
}

/* ============================================================================
 * Addendum #2 Embedded Zero-Heap API
 * ============================================================================ */

pub mod embedded {
    use super::{
        apply_safety_gate, phi_prime, weighted_component_mean, AnkleScoringConfig,
        ArmScoringConfig, FunctionalTaskConfig, PhiLensKind, RehabScoringConfig, SafetyMode,
    };

    #[derive(Debug, Clone, Copy, PartialEq)]
    pub struct AutonomyScore {
        pub value: f64,
        pub components: [f64; 8],
        pub n_components: usize,
    }

    impl AutonomyScore {
        pub const fn empty() -> Self {
            Self {
                value: 0.0,
                components: [0.0; 8],
                n_components: 0,
            }
        }
    }

    pub fn clamp01(x: f64) -> f64 {
        if x.is_nan() || x <= 0.0 {
            0.0
        } else if x >= 1.0 {
            1.0
        } else {
            x
        }
    }

    #[inline]
    fn nan_opt_ok(v: f64) -> bool {
        v.is_nan() || v.is_finite()
    }

    #[inline]
    fn from_nan_opt(v: f64) -> Option<f64> {
        if v.is_nan() {
            None
        } else {
            Some(v)
        }
    }

    #[derive(Debug, Clone, Copy, PartialEq)]
    pub struct KneeGaitCycle {
        pub speed_m_s: f64,
        pub target_speed_m_s: f64,
        pub step_len_paretic_m: f64,
        pub step_len_nonparetic_m: f64,
        pub symmetry_index_override: f64,
        pub peak_knee_moment_norm: f64,
        pub user_effort_proxy: f64,
        pub phase_error_norm: f64,
        pub comfort_rating: f64,
        pub pain_rating: f64,
        pub joint_safety_violation: bool,
        pub torque_saturated: bool,
        pub stability_intervention: bool,
        pub week_of_rehab: i32,
        pub safety_mode: i32,
    }

    impl KneeGaitCycle {
        pub fn new(speed_m_s: f64) -> Self {
            Self {
                speed_m_s,
                target_speed_m_s: 0.80,
                step_len_paretic_m: f64::NAN,
                step_len_nonparetic_m: f64::NAN,
                symmetry_index_override: f64::NAN,
                peak_knee_moment_norm: f64::NAN,
                user_effort_proxy: f64::NAN,
                phase_error_norm: f64::NAN,
                comfort_rating: f64::NAN,
                pain_rating: f64::NAN,
                joint_safety_violation: false,
                torque_saturated: false,
                stability_intervention: false,
                week_of_rehab: 1,
                safety_mode: 0,
            }
        }
    }

    #[derive(Debug, Clone, Copy, PartialEq)]
    pub struct AnkleGaitCycle {
        pub mtc_m: f64,
        pub push_off_power_ratio: f64,
        pub dorsi_phase_error_norm: f64,
        pub plantar_phase_error_norm: f64,
        pub peak_ankle_moment_norm: f64,
        pub step_len_paretic_m: f64,
        pub step_len_nonparetic_m: f64,
        pub symmetry_index_override: f64,
        pub user_effort_proxy: f64,
        pub comfort_rating: f64,
        pub pain_rating: f64,
        pub joint_safety_violation: bool,
        pub torque_saturated: bool,
        pub stability_intervention: bool,
        pub week_of_rehab: i32,
        pub safety_mode: i32,
    }

    impl AnkleGaitCycle {
        pub fn new(mtc_m: f64) -> Self {
            Self {
                mtc_m,
                push_off_power_ratio: f64::NAN,
                dorsi_phase_error_norm: f64::NAN,
                plantar_phase_error_norm: f64::NAN,
                peak_ankle_moment_norm: f64::NAN,
                step_len_paretic_m: f64::NAN,
                step_len_nonparetic_m: f64::NAN,
                symmetry_index_override: f64::NAN,
                user_effort_proxy: f64::NAN,
                comfort_rating: f64::NAN,
                pain_rating: f64::NAN,
                joint_safety_violation: false,
                torque_saturated: false,
                stability_intervention: false,
                week_of_rehab: 1,
                safety_mode: 0,
            }
        }
    }

    #[derive(Debug, Clone, Copy, PartialEq)]
    pub struct ArmReachEpisode {
        pub endpoint_error_m: f64,
        pub endpoint_error_cm: f64,
        pub task_success: f64,
        pub jerk_norm: f64,
        pub active_effort_ratio: f64,
        pub user_force_share: f64,
        pub compensation_score: f64,
        pub peak_shoulder_moment_norm: f64,
        pub comfort_rating: f64,
        pub pain_rating: f64,
        pub joint_safety_violation: bool,
        pub torque_saturated: bool,
        pub stability_intervention: bool,
        pub phase: i32,
        pub week_of_rehab: i32,
        pub safety_mode: i32,
    }

    impl ArmReachEpisode {
        pub fn new(endpoint_error_m: f64) -> Self {
            Self {
                endpoint_error_m,
                endpoint_error_cm: f64::NAN,
                task_success: f64::NAN,
                jerk_norm: f64::NAN,
                active_effort_ratio: f64::NAN,
                user_force_share: f64::NAN,
                compensation_score: f64::NAN,
                peak_shoulder_moment_norm: f64::NAN,
                comfort_rating: f64::NAN,
                pain_rating: f64::NAN,
                joint_safety_violation: false,
                torque_saturated: false,
                stability_intervention: false,
                phase: 0,
                week_of_rehab: 1,
                safety_mode: 0,
            }
        }
    }

    #[derive(Debug, Clone, Copy, PartialEq)]
    pub struct FunctionalTaskEpisode {
        pub p_knee: f64,
        pub p_ankle: f64,
        pub p_hip: f64,
        pub p_arm: f64,
        pub task_success: f64,
        pub duration_s: f64,
        pub reference_duration_s: f64,
        pub comfort_rating: f64,
        pub fatigue_rating: f64,
        pub pain_rating: f64,
        pub major_instability: bool,
        pub joint_safety_violation: bool,
        pub torque_saturated: bool,
        pub week_of_rehab: i32,
        pub safety_mode: i32,
    }

    impl Default for FunctionalTaskEpisode {
        fn default() -> Self {
            Self {
                p_knee: f64::NAN,
                p_ankle: f64::NAN,
                p_hip: f64::NAN,
                p_arm: f64::NAN,
                task_success: 1.0,
                duration_s: 12.0,
                reference_duration_s: f64::NAN,
                comfort_rating: f64::NAN,
                fatigue_rating: f64::NAN,
                pain_rating: f64::NAN,
                major_instability: false,
                joint_safety_violation: false,
                torque_saturated: false,
                week_of_rehab: 1,
                safety_mode: 0,
            }
        }
    }

    /* --- Per-Component Scorers --- */

    pub fn score_knee_speed(speed_m_s: f64, target_speed_m_s: f64, sigma_speed_m_s: f64) -> f64 {
        if !speed_m_s.is_finite() || !target_speed_m_s.is_finite() || !sigma_speed_m_s.is_finite() {
            return f64::NAN;
        }
        let sig = sigma_speed_m_s.max(1e-6);
        clamp01((-(speed_m_s - target_speed_m_s).abs() / sig).exp())
    }

    pub fn score_knee_timing(
        phase_error_norm: f64,
        sigma_phase_error: f64,
        torque_saturated: bool,
        torque_saturation_penalty: f64,
    ) -> f64 {
        if !phase_error_norm.is_finite()
            || !sigma_phase_error.is_finite()
            || !torque_saturation_penalty.is_finite()
        {
            return f64::NAN;
        }
        let sig = sigma_phase_error.max(1e-6);
        let mut raw = (-phase_error_norm.max(0.0) / sig).exp();
        if torque_saturated {
            raw *= torque_saturation_penalty;
        }
        clamp01(raw)
    }

    pub fn score_knee_load_safety(
        peak_knee_moment_norm: f64,
        joint_safety_violation: bool,
        safe_knee_moment_max: f64,
        sigma_moment_norm: f64,
    ) -> f64 {
        if joint_safety_violation {
            return 0.0;
        }
        if !peak_knee_moment_norm.is_finite()
            || !safe_knee_moment_max.is_finite()
            || !sigma_moment_norm.is_finite()
        {
            return f64::NAN;
        }
        let sig = sigma_moment_norm.max(1e-6);
        let excess = (peak_knee_moment_norm - safe_knee_moment_max).max(0.0);
        clamp01((-excess / sig).exp())
    }

    pub fn score_knee_effort(user_effort_proxy: f64, target_effort: f64, sigma_effort: f64) -> f64 {
        if !user_effort_proxy.is_finite() || !target_effort.is_finite() || !sigma_effort.is_finite() {
            return f64::NAN;
        }
        let sig = sigma_effort.max(1e-6);
        let dev = (clamp01(user_effort_proxy) - target_effort).abs();
        clamp01((-dev / sig).exp())
    }

    pub fn score_knee_symmetry(
        step_len_paretic_m: f64,
        step_len_nonparetic_m: f64,
        symmetry_index_override: f64,
    ) -> f64 {
        if symmetry_index_override.is_finite() {
            return clamp01(symmetry_index_override);
        }
        if !step_len_paretic_m.is_finite() || !step_len_nonparetic_m.is_finite() {
            return f64::NAN;
        }
        let lp = step_len_paretic_m.max(0.0);
        let lnp = step_len_nonparetic_m.max(0.0);
        clamp01(1.0 - (lp - lnp).abs() / (lp + lnp + 1e-6))
    }

    pub fn score_comfort_pain(comfort_rating: f64, pain_rating: f64) -> f64 {
        match (comfort_rating.is_finite(), pain_rating.is_finite()) {
            (true, true) => 0.5 * clamp01(comfort_rating) + 0.5 * clamp01(1.0 - clamp01(pain_rating)),
            (true, false) => clamp01(comfort_rating),
            (false, true) => clamp01(1.0 - clamp01(pain_rating)),
            (false, false) => f64::NAN,
        }
    }

    pub fn score_ankle_mtc(mtc_m: f64, mtc_safe_m: f64, sigma_mtc_m: f64) -> f64 {
        if !mtc_m.is_finite() || !mtc_safe_m.is_finite() || !sigma_mtc_m.is_finite() {
            return f64::NAN;
        }
        if mtc_m <= 0.0 {
            return 0.0;
        }
        let safe = mtc_safe_m.max(1e-6);
        let sig = sigma_mtc_m.max(1e-6);
        if mtc_m < safe {
            clamp01((mtc_m / safe) * (-(safe - mtc_m) / sig).exp())
        } else {
            1.0
        }
    }

    pub fn score_ankle_push_off(
        push_off_power_ratio: f64,
        target_push_off_ratio: f64,
        sigma_push_off: f64,
    ) -> f64 {
        if !push_off_power_ratio.is_finite()
            || !target_push_off_ratio.is_finite()
            || !sigma_push_off.is_finite()
        {
            return f64::NAN;
        }
        let sig = sigma_push_off.max(1e-6);
        let deficit = (target_push_off_ratio - push_off_power_ratio).max(0.0);
        clamp01((-deficit / sig).exp())
    }

    pub fn score_ankle_timing(
        dorsi_phase_error_norm: f64,
        plantar_phase_error_norm: f64,
        sigma_timing_error: f64,
        torque_saturated: bool,
        torque_saturation_penalty: f64,
    ) -> f64 {
        if !sigma_timing_error.is_finite() || !torque_saturation_penalty.is_finite() {
            return f64::NAN;
        }
        let mut sum = 0.0;
        let mut cnt = 0usize;
        if dorsi_phase_error_norm.is_finite() {
            sum += dorsi_phase_error_norm.max(0.0);
            cnt += 1;
        }
        if plantar_phase_error_norm.is_finite() {
            sum += plantar_phase_error_norm.max(0.0);
            cnt += 1;
        }
        if cnt == 0 {
            return f64::NAN;
        }
        let sig = sigma_timing_error.max(1e-6);
        let mut raw = (-(sum / cnt as f64) / sig).exp();
        if torque_saturated {
            raw *= torque_saturation_penalty;
        }
        clamp01(raw)
    }

    pub fn score_ankle_load_safety(
        peak_ankle_moment_norm: f64,
        joint_safety_violation: bool,
        safe_ankle_moment_max: f64,
        sigma_moment_norm: f64,
    ) -> f64 {
        score_knee_load_safety(
            peak_ankle_moment_norm,
            joint_safety_violation,
            safe_ankle_moment_max,
            sigma_moment_norm,
        )
    }

    pub fn score_arm_task(
        endpoint_error_m: f64,
        endpoint_error_cm: f64,
        task_success: f64,
        sigma_err_cm: f64,
    ) -> f64 {
        if !sigma_err_cm.is_finite() || (!endpoint_error_cm.is_finite() && !endpoint_error_m.is_finite()) {
            return f64::NAN;
        }
        let sig = sigma_err_cm.max(1e-6);
        let err_cm = if endpoint_error_cm.is_finite() {
            endpoint_error_cm.abs()
        } else {
            endpoint_error_m.abs() * 100.0
        };
        let err_term = (-err_cm / sig).exp();
        if task_success.is_finite() {
            clamp01(0.5 * clamp01(task_success) + 0.5 * err_term)
        } else {
            clamp01(err_term)
        }
    }

    pub fn score_arm_smoothness(
        jerk_norm: f64,
        target_jerk_norm: f64,
        sigma_jerk_norm: f64,
    ) -> f64 {
        if !jerk_norm.is_finite() || !target_jerk_norm.is_finite() || !sigma_jerk_norm.is_finite() {
            return f64::NAN;
        }
        let sig = sigma_jerk_norm.max(1e-6);
        clamp01((-(jerk_norm - target_jerk_norm).abs() / sig).exp())
    }

    pub fn score_arm_effort_balance(
        user_force_share: f64,
        active_effort_ratio: f64,
        target_effort: f64,
        sigma_effort: f64,
    ) -> f64 {
        let fs = if user_force_share.is_finite() {
            user_force_share
        } else {
            active_effort_ratio
        };
        if !fs.is_finite() || !target_effort.is_finite() || !sigma_effort.is_finite() {
            return f64::NAN;
        }
        let sig = sigma_effort.max(1e-6);
        let dev = (clamp01(fs) - target_effort).abs();
        clamp01((-dev / sig).exp())
    }

    pub fn score_arm_compensation(compensation_score: f64) -> f64 {
        if !compensation_score.is_finite() {
            return f64::NAN;
        }
        clamp01(1.0 - clamp01(compensation_score))
    }

    pub fn score_arm_load_safety(
        peak_shoulder_moment_norm: f64,
        joint_safety_violation: bool,
        safe_shoulder_moment_max: f64,
        sigma_moment_norm: f64,
    ) -> f64 {
        score_knee_load_safety(
            peak_shoulder_moment_norm,
            joint_safety_violation,
            safe_shoulder_moment_max,
            sigma_moment_norm,
        )
    }

    pub fn score_task_seg_quality(p_knee: f64, p_ankle: f64, p_hip: f64, p_arm: f64) -> f64 {
        let mut sum = 0.0;
        let mut cnt = 0usize;
        for v in [p_knee, p_ankle, p_hip, p_arm] {
            if v.is_finite() {
                sum += clamp01(v);
                cnt += 1;
            }
        }
        if cnt == 0 {
            f64::NAN
        } else {
            sum / cnt as f64
        }
    }

    pub fn score_task_result(
        task_success: f64,
        duration_s: f64,
        t_ref_s: f64,
        sigma_duration_s: f64,
    ) -> f64 {
        if !task_success.is_finite()
            || !duration_s.is_finite()
            || !t_ref_s.is_finite()
            || !sigma_duration_s.is_finite()
        {
            return f64::NAN;
        }
        let sig = sigma_duration_s.max(1e-6);
        clamp01(0.5 * clamp01(task_success) + 0.5 * (-(duration_s - t_ref_s).max(0.0) / sig).exp())
    }

    pub fn score_task_comfort_fatigue(
        comfort_rating: f64,
        fatigue_rating: f64,
        pain_rating: f64,
    ) -> f64 {
        let mut sum = 0.0;
        let mut cnt = 0usize;
        if comfort_rating.is_finite() {
            sum += clamp01(comfort_rating);
            cnt += 1;
        }
        if fatigue_rating.is_finite() {
            sum += clamp01(1.0 - clamp01(fatigue_rating));
            cnt += 1;
        }
        if pain_rating.is_finite() {
            sum += clamp01(1.0 - clamp01(pain_rating));
            cnt += 1;
        }
        if cnt == 0 {
            f64::NAN
        } else {
            sum / cnt as f64
        }
    }

    fn safety_mode_from_i32(mode: i32) -> Option<SafetyMode> {
        match mode {
            0 => Some(SafetyMode::SafetyGated),
            1 => Some(SafetyMode::PureLinear),
            _ => None,
        }
    }

    pub fn score_knee_gait_cycle(ep: &KneeGaitCycle) -> AutonomyScore {
        let mode = match safety_mode_from_i32(ep.safety_mode) {
            Some(m) => m,
            None => return AutonomyScore::empty(),
        };
        if !ep.speed_m_s.is_finite()
            || !ep.target_speed_m_s.is_finite()
            || !nan_opt_ok(ep.step_len_paretic_m)
            || !nan_opt_ok(ep.step_len_nonparetic_m)
            || !nan_opt_ok(ep.symmetry_index_override)
            || !nan_opt_ok(ep.peak_knee_moment_norm)
            || !nan_opt_ok(ep.user_effort_proxy)
            || !nan_opt_ok(ep.phase_error_norm)
            || !nan_opt_ok(ep.comfort_rating)
            || !nan_opt_ok(ep.pain_rating)
        {
            return AutonomyScore::empty();
        }

        let cfg = RehabScoringConfig::curriculum_for_week(ep.week_of_rehab, mode);
        let c_speed = score_knee_speed(ep.speed_m_s, ep.target_speed_m_s, cfg.sigma_speed_m_s);
        let c_timing = score_knee_timing(
            ep.phase_error_norm,
            cfg.sigma_phase_error,
            ep.torque_saturated,
            cfg.torque_saturation_penalty,
        );
        let c_load = score_knee_load_safety(
            ep.peak_knee_moment_norm,
            ep.joint_safety_violation,
            cfg.safe_knee_moment_max,
            cfg.sigma_moment_norm,
        );
        let c_effort = score_knee_effort(ep.user_effort_proxy, cfg.target_effort, cfg.sigma_effort);
        let c_sym = score_knee_symmetry(
            ep.step_len_paretic_m,
            ep.step_len_nonparetic_m,
            ep.symmetry_index_override,
        );
        let c_cp = score_comfort_pain(ep.comfort_rating, ep.pain_rating);

        let vals = [
            from_nan_opt(c_speed),
            from_nan_opt(c_timing),
            from_nan_opt(c_load),
            from_nan_opt(c_effort),
            from_nan_opt(c_sym),
            from_nan_opt(c_cp),
        ];
        let (linear_blend, total_w) = weighted_component_mean(&[
            (vals[0], cfg.w_perf_speed),
            (vals[1], cfg.w_assist_timing),
            (vals[2], cfg.w_load_safety),
            (vals[3], cfg.w_effort_zone),
            (vals[4], cfg.w_symmetry),
            (vals[5], cfg.w_comfort_pain),
        ]);
        let gate = match apply_safety_gate(
            mode,
            cfg.instability_penalty_factor,
            cfg.torque_saturation_gate,
            ep.joint_safety_violation,
            ep.stability_intervention,
            ep.torque_saturated,
            vals[2],
            from_nan_opt(ep.pain_rating),
        ) {
            Ok(g) => g,
            Err(_) => return AutonomyScore::empty(),
        };

        let mut out = AutonomyScore::empty();
        out.n_components = 6;
        for (i, v) in vals.iter().enumerate() {
            out.components[i] = v.unwrap_or(0.0);
        }
        out.value = if total_w > 0.0 {
            clamp01(linear_blend * gate)
        } else {
            0.0
        };
        out
    }

    pub fn score_ankle_gait_cycle(ep: &AnkleGaitCycle) -> AutonomyScore {
        let mode = match safety_mode_from_i32(ep.safety_mode) {
            Some(m) => m,
            None => return AutonomyScore::empty(),
        };
        if !ep.mtc_m.is_finite()
            || !nan_opt_ok(ep.push_off_power_ratio)
            || !nan_opt_ok(ep.dorsi_phase_error_norm)
            || !nan_opt_ok(ep.plantar_phase_error_norm)
            || !nan_opt_ok(ep.peak_ankle_moment_norm)
            || !nan_opt_ok(ep.step_len_paretic_m)
            || !nan_opt_ok(ep.step_len_nonparetic_m)
            || !nan_opt_ok(ep.symmetry_index_override)
            || !nan_opt_ok(ep.user_effort_proxy)
            || !nan_opt_ok(ep.comfort_rating)
            || !nan_opt_ok(ep.pain_rating)
        {
            return AutonomyScore::empty();
        }

        let cfg = AnkleScoringConfig::curriculum_for_week(ep.week_of_rehab, mode);
        let c_mtc = score_ankle_mtc(ep.mtc_m, cfg.mtc_safe_m, cfg.sigma_mtc_m);
        let c_push = score_ankle_push_off(
            ep.push_off_power_ratio,
            cfg.target_push_off_ratio,
            cfg.sigma_push_off,
        );
        let c_timing = score_ankle_timing(
            ep.dorsi_phase_error_norm,
            ep.plantar_phase_error_norm,
            cfg.sigma_timing_error,
            ep.torque_saturated,
            cfg.torque_saturation_penalty,
        );
        let c_load = score_ankle_load_safety(
            ep.peak_ankle_moment_norm,
            ep.joint_safety_violation,
            cfg.safe_ankle_moment_max,
            cfg.sigma_moment_norm,
        );
        let c_sym = score_knee_symmetry(
            ep.step_len_paretic_m,
            ep.step_len_nonparetic_m,
            ep.symmetry_index_override,
        );
        let c_effort = score_knee_effort(ep.user_effort_proxy, cfg.target_effort, cfg.sigma_effort);
        let c_cp = score_comfort_pain(ep.comfort_rating, ep.pain_rating);

        let vals = [
            from_nan_opt(c_mtc),
            from_nan_opt(c_push),
            from_nan_opt(c_timing),
            from_nan_opt(c_load),
            from_nan_opt(c_sym),
            from_nan_opt(c_effort),
            from_nan_opt(c_cp),
        ];
        let (linear_blend, total_w) = weighted_component_mean(&[
            (vals[0], cfg.w_mtc),
            (vals[1], cfg.w_push_off),
            (vals[2], cfg.w_timing),
            (vals[3], cfg.w_load_safety),
            (vals[4], cfg.w_symmetry),
            (vals[5], cfg.w_effort),
            (vals[6], cfg.w_comfort_pain),
        ]);
        let gate = if ep.mtc_m <= 0.0 && mode == SafetyMode::SafetyGated {
            0.0
        } else {
            match apply_safety_gate(
                mode,
                cfg.instability_penalty_factor,
                cfg.torque_saturation_gate,
                ep.joint_safety_violation,
                ep.stability_intervention,
                ep.torque_saturated,
                vals[3],
                from_nan_opt(ep.pain_rating),
            ) {
                Ok(g) => g,
                Err(_) => return AutonomyScore::empty(),
            }
        };

        let mut out = AutonomyScore::empty();
        out.n_components = 7;
        for (i, v) in vals.iter().enumerate() {
            out.components[i] = v.unwrap_or(0.0);
        }
        out.value = if total_w > 0.0 {
            clamp01(linear_blend * gate)
        } else {
            0.0
        };
        out
    }

    pub fn score_arm_reach(ep: &ArmReachEpisode) -> AutonomyScore {
        let mode = match safety_mode_from_i32(ep.safety_mode) {
            Some(m) => m,
            None => return AutonomyScore::empty(),
        };
        if ep.phase < -1 || ep.phase > 2 {
            return AutonomyScore::empty();
        }
        if !ep.endpoint_error_m.is_finite()
            || !nan_opt_ok(ep.endpoint_error_cm)
            || !nan_opt_ok(ep.task_success)
            || !nan_opt_ok(ep.jerk_norm)
            || !nan_opt_ok(ep.active_effort_ratio)
            || !nan_opt_ok(ep.user_force_share)
            || !nan_opt_ok(ep.compensation_score)
            || !nan_opt_ok(ep.peak_shoulder_moment_norm)
            || !nan_opt_ok(ep.comfort_rating)
            || !nan_opt_ok(ep.pain_rating)
        {
            return AutonomyScore::empty();
        }

        let eff_phase = if ep.phase == -1 {
            if ep.week_of_rehab <= 3 { 0 } else { 2 }
        } else {
            ep.phase
        };
        let cfg = ArmScoringConfig::from_phase(eff_phase, mode);

        let c_task = score_arm_task(
            ep.endpoint_error_m,
            ep.endpoint_error_cm,
            ep.task_success,
            cfg.sigma_err_cm,
        );
        let c_smooth = score_arm_smoothness(ep.jerk_norm, cfg.target_jerk_norm, cfg.sigma_jerk_norm);
        let c_effort = score_arm_effort_balance(
            ep.user_force_share,
            ep.active_effort_ratio,
            cfg.target_effort,
            cfg.sigma_effort,
        );
        let c_comp = score_arm_compensation(ep.compensation_score);
        let c_load = score_arm_load_safety(
            ep.peak_shoulder_moment_norm,
            ep.joint_safety_violation,
            cfg.safe_shoulder_moment_max,
            cfg.sigma_moment_norm,
        );
        let c_cp = score_comfort_pain(ep.comfort_rating, ep.pain_rating);

        let vals = [
            from_nan_opt(c_task),
            from_nan_opt(c_smooth),
            from_nan_opt(c_effort),
            from_nan_opt(c_comp),
            from_nan_opt(c_load),
            from_nan_opt(c_cp),
        ];
        let (linear_blend, total_w) = weighted_component_mean(&[
            (vals[0], cfg.w_task),
            (vals[1], cfg.w_smoothness),
            (vals[2], cfg.w_effort_balance),
            (vals[3], cfg.w_compensation_control),
            (vals[4], cfg.w_load_safety),
            (vals[5], cfg.w_comfort_pain),
        ]);
        let gate = match apply_safety_gate(
            mode,
            cfg.instability_penalty_factor,
            cfg.torque_saturation_gate,
            ep.joint_safety_violation,
            ep.stability_intervention,
            ep.torque_saturated,
            vals[4],
            from_nan_opt(ep.pain_rating),
        ) {
            Ok(g) => g,
            Err(_) => return AutonomyScore::empty(),
        };

        let mut out = AutonomyScore::empty();
        out.n_components = 6;
        for (i, v) in vals.iter().enumerate() {
            out.components[i] = v.unwrap_or(0.0);
        }
        out.value = if total_w > 0.0 {
            clamp01(linear_blend * gate)
        } else {
            0.0
        };
        out
    }

    pub fn score_functional_task(ep: &FunctionalTaskEpisode) -> AutonomyScore {
        let mode = match safety_mode_from_i32(ep.safety_mode) {
            Some(m) => m,
            None => return AutonomyScore::empty(),
        };
        if !nan_opt_ok(ep.p_knee)
            || !nan_opt_ok(ep.p_ankle)
            || !nan_opt_ok(ep.p_hip)
            || !nan_opt_ok(ep.p_arm)
            || !ep.task_success.is_finite()
            || !ep.duration_s.is_finite()
            || !nan_opt_ok(ep.reference_duration_s)
            || !nan_opt_ok(ep.comfort_rating)
            || !nan_opt_ok(ep.fatigue_rating)
            || !nan_opt_ok(ep.pain_rating)
        {
            return AutonomyScore::empty();
        }

        let cfg = FunctionalTaskConfig::curriculum_for_week(ep.week_of_rehab, mode);
        let t_ref = if ep.reference_duration_s.is_finite() {
            ep.reference_duration_s
        } else {
            cfg.t_ref_s
        };
        let c_seg = score_task_seg_quality(ep.p_knee, ep.p_ankle, ep.p_hip, ep.p_arm);
        let c_res = score_task_result(ep.task_success, ep.duration_s, t_ref, cfg.sigma_duration_s);
        let c_cf = score_task_comfort_fatigue(ep.comfort_rating, ep.fatigue_rating, ep.pain_rating);

        let vals = [
            from_nan_opt(c_seg),
            from_nan_opt(c_res),
            from_nan_opt(c_cf),
        ];
        let (linear_blend, total_w) = weighted_component_mean(&[
            (vals[0], cfg.w_seg_quality),
            (vals[1], cfg.w_task_result),
            (vals[2], cfg.w_comfort_fatigue),
        ]);

        let gate = if mode == SafetyMode::PureLinear {
            1.0
        } else {
            let mut g = 1.0;
            if ep.major_instability || ep.joint_safety_violation {
                g *= cfg.major_instability_penalty;
            }
            if ep.torque_saturated {
                g *= cfg.torque_saturation_gate;
            }
            if ep.pain_rating.is_finite() {
                let pv = clamp01(ep.pain_rating);
                if pv > 0.60 {
                    g *= ((1.0 - pv) / 0.40).max(0.0);
                }
            }
            g.max(0.0)
        };

        let mut out = AutonomyScore::empty();
        out.n_components = 3;
        for (i, v) in vals.iter().enumerate() {
            out.components[i] = v.unwrap_or(0.0);
        }
        out.value = if total_w > 0.0 {
            clamp01(linear_blend * gate)
        } else {
            0.0
        };
        out
    }

    /* --- Universal A_tau(p) & K_phi(p) Callback API --- */

    #[derive(Debug, Clone, Copy, PartialEq)]
    pub struct ATauEntry {
        pub tau: f64,
        pub count: usize,
        pub fraction: f64,
    }

    pub type PhiPrimeFn = fn(f64) -> f64;

    pub fn phi_prime_uniform(tau: f64) -> f64 {
        phi_prime(PhiLensKind::Uniform, tau).unwrap_or(0.0)
    }

    pub fn phi_prime_early(tau: f64) -> f64 {
        phi_prime(PhiLensKind::Early, tau).unwrap_or(0.0)
    }

    pub fn phi_prime_late(tau: f64) -> f64 {
        phi_prime(PhiLensKind::Late, tau).unwrap_or(0.0)
    }

    pub fn phi_prime_luxury(tau: f64) -> f64 {
        phi_prime(PhiLensKind::Luxury, tau).unwrap_or(0.0)
    }

    pub fn phi_prime_bandpass(tau: f64) -> f64 {
        phi_prime(PhiLensKind::Bandpass, tau).unwrap_or(0.0)
    }

    #[allow(non_snake_case)]
    pub fn compute_A_tau_into(scores: &[f64], taus: &[f64], out: &mut [ATauEntry]) -> usize {
        let n = scores.len();
        let m = taus.len().min(out.len());
        for j in 0..m {
            let tau = taus[j];
            let mut count = 0usize;
            if n > 0 && tau.is_finite() {
                for &s in scores {
                    if clamp01(s) > tau {
                        count += 1;
                    }
                }
            }
            let fraction = if n > 0 { count as f64 / n as f64 } else { 0.0 };
            out[j] = ATauEntry {
                tau,
                count,
                fraction,
            };
        }
        m
    }

    #[allow(non_snake_case)]
    pub fn compute_A_tau(scores: &[f64], taus: &[f64]) -> Vec<ATauEntry> {
        let mut out = vec![
            ATauEntry {
                tau: 0.0,
                count: 0,
                fraction: 0.0,
            };
            taus.len()
        ];
        compute_A_tau_into(scores, taus, &mut out);
        out
    }

    #[allow(non_snake_case)]
    pub fn compute_K_phi(scores: &[f64], phi_prime_fn: PhiPrimeFn) -> f64 {
        const GL16_NODES: [f64; 16] = [
            -9.89400934991649939e-01, -9.44575023073232600e-01,
            -8.65631202387831755e-01, -7.55404408355002999e-01,
            -6.17876244402643771e-01, -4.58016777657227370e-01,
            -2.81603550779258915e-01, -9.50125098376374405e-02,
             9.50125098376374405e-02,  2.81603550779258915e-01,
             4.58016777657227370e-01,  6.17876244402643771e-01,
             7.55404408355002999e-01,  8.65631202387831755e-01,
             9.44575023073232600e-01,  9.89400934991649939e-01,
        ];
        const GL16_WEIGHTS: [f64; 16] = [
            2.71524594117540582e-02, 6.22535239386477757e-02,
            9.51585116824928967e-02, 1.24628971255533946e-01,
            1.49595988816576819e-01, 1.69156519395002564e-01,
            1.82603415044923612e-01, 1.89450610455068474e-01,
            1.89450610455068474e-01, 1.82603415044923612e-01,
            1.69156519395002564e-01, 1.49595988816576819e-01,
            1.24628971255533946e-01, 9.51585116824928967e-02,
            6.22535239386477757e-02, 2.71524594117540582e-02,
        ];
        const FIXED_BPS: [f64; 8] = [
            0.0, 0.50, 0.50 + 1e-6, 0.50 + 1e-4, 0.50 + 1e-2, 0.55, 0.85, 1.0,
        ];

        if scores.is_empty() {
            return 0.0;
        }
        let n = scores.len();
        let mut clamped: Vec<f64> = scores.iter().map(|&s| clamp01(s)).collect();
        clamped.sort_by(|a, b| a.total_cmp(b));

        let mut bps = Vec::with_capacity(n + FIXED_BPS.len());
        bps.extend_from_slice(&clamped);
        bps.extend_from_slice(&FIXED_BPS);
        bps.sort_by(|a, b| a.total_cmp(b));

        let mut total = 0.0;
        let mut idx = 0usize;
        for w_pair in bps.windows(2) {
            let a = w_pair[0];
            let b = w_pair[1];
            if b <= a {
                continue;
            }
            let mid = 0.5 * (a + b);
            let half = 0.5 * (b - a);
            while idx < n && clamped[idx] <= mid {
                idx += 1;
            }
            let frac = (n - idx) as f64 / n as f64;
            if frac == 0.0 {
                continue;
            }
            let mut sub = 0.0;
            for m in 0..16 {
                sub += GL16_WEIGHTS[m] * phi_prime_fn(mid + half * GL16_NODES[m]);
            }
            total += frac * half * sub;
        }
        total
    }
}

pub use embedded::{
    clamp01 as clamp01_nan_safe, compute_A_tau, compute_A_tau_into, compute_K_phi,
    phi_prime_bandpass, phi_prime_early, phi_prime_late, phi_prime_luxury, phi_prime_uniform,
    score_ankle_gait_cycle, score_ankle_load_safety, score_ankle_mtc, score_ankle_push_off,
    score_ankle_timing, score_arm_compensation, score_arm_effort_balance, score_arm_load_safety,
    score_arm_reach, score_arm_smoothness, score_arm_task, score_comfort_pain,
    score_functional_task as score_functional_task_cycle, score_knee_effort,
    score_knee_gait_cycle, score_knee_load_safety, score_knee_speed, score_knee_symmetry,
    score_knee_timing, score_task_comfort_fatigue, score_task_result, score_task_seg_quality,
    ATauEntry, AnkleGaitCycle, ArmReachEpisode, AutonomyScore,
    FunctionalTaskEpisode as FunctionalTaskCycle, KneeGaitCycle, PhiPrimeFn,
};

/* --- --parity CLI Mode --- */

fn parse_safety_mode(tok: &str) -> Result<SafetyMode, Gam1Error> {
    match tok {
        "safety_gated" => Ok(SafetyMode::SafetyGated),
        "pure_linear" => Ok(SafetyMode::PureLinear),
        _ => Err(Gam1Error("invalid safety_mode")),
    }
}

fn parse_arm_phase(tok: &str) -> Result<i32, Gam1Error> {
    match tok {
        "0" | "early" => Ok(0),
        "1" | "middle" | "mid" => Ok(1),
        "2" | "late" => Ok(2),
        _ => Err(Gam1Error("invalid arm phase")),
    }
}

fn parse_nan_opt_f64(tok: &str) -> Result<f64, Gam1Error> {
    if tok == "none" {
        Ok(f64::NAN)
    } else {
        tok.parse::<f64>().map_err(|_| Gam1Error("invalid float"))
    }
}

fn parse_phi_prime_fn(tok: &str) -> Result<PhiPrimeFn, Gam1Error> {
    match tok {
        "uniform" => Ok(phi_prime_uniform),
        "early" => Ok(phi_prime_early),
        "late" => Ok(phi_prime_late),
        "luxury" => Ok(phi_prime_luxury),
        "bandpass" => Ok(phi_prime_bandpass),
        _ => Err(Gam1Error("invalid phi_prime")),
    }
}

fn parse_lens(tok: &str) -> Result<PhiLensKind, Gam1Error> {
    match tok {
        "uniform" => Ok(PhiLensKind::Uniform),
        "early" => Ok(PhiLensKind::Early),
        "late" => Ok(PhiLensKind::Late),
        "luxury" => Ok(PhiLensKind::Luxury),
        "bandpass" => Ok(PhiLensKind::Bandpass),
        _ => Err(Gam1Error("invalid lens")),
    }
}

fn parse_bool(tok: &str) -> Result<bool, Gam1Error> {
    match tok {
        "0" => Ok(false),
        "1" => Ok(true),
        _ => Err(Gam1Error("invalid bool")),
    }
}

fn parse_opt_f64(tok: &str) -> Result<Option<f64>, Gam1Error> {
    if tok == "none" {
        Ok(None)
    } else {
        tok.parse::<f64>()
            .map(Some)
            .map_err(|_| Gam1Error("invalid float"))
    }
}

fn parse_f64(tok: &str) -> Result<f64, Gam1Error> {
    tok.parse::<f64>().map_err(|_| Gam1Error("invalid float"))
}

fn parse_i32(tok: &str) -> Result<i32, Gam1Error> {
    tok.parse::<i32>().map_err(|_| Gam1Error("invalid int"))
}

fn handle_parity_line(tokens: &[&str]) -> String {
    match tokens[0] {
        "KNEE" => {
            if tokens.len() != 16 {
                return "ERR invalid_knee_args".to_string();
            }
            let res = (|| -> Result<CycleScoreBreakdown, Gam1Error> {
                let week = parse_i32(tokens[1])?;
                let mode = parse_safety_mode(tokens[2])?;
                let mut ep = GaitCycleEpisode::new(parse_f64(tokens[3])?);
                ep.target_speed_m_s = parse_f64(tokens[4])?;
                ep.step_len_paretic_m = parse_opt_f64(tokens[5])?;
                ep.step_len_nonparetic_m = parse_opt_f64(tokens[6])?;
                ep.symmetry_index_override = parse_opt_f64(tokens[7])?;
                ep.peak_knee_moment_norm = parse_opt_f64(tokens[8])?;
                ep.joint_safety_violation = parse_bool(tokens[9])?;
                ep.user_effort_proxy = parse_opt_f64(tokens[10])?;
                ep.phase_error_norm = parse_opt_f64(tokens[11])?;
                ep.torque_saturated = parse_bool(tokens[12])?;
                ep.comfort_rating = parse_opt_f64(tokens[13])?;
                ep.pain_rating = parse_opt_f64(tokens[14])?;
                ep.stability_intervention = parse_bool(tokens[15])?;
                ep.week_of_rehab = week;
                let cfg = RehabScoringConfig::curriculum_for_week(week, mode);
                score_knee_gait(&ep, Some(&cfg))
            })();
            match res {
                Ok(bd) => format!(
                    "OK {:.17} {:.17} {:.17} {:.17}",
                    bd.p_exo_gait, bd.p_control, bd.p_rehab, bd.safety_gate
                ),
                Err(_) => "ERR invalid_knee_input".to_string(),
            }
        }
        "ANKLE" => {
            if tokens.len() != 17 {
                return "ERR invalid_ankle_args".to_string();
            }
            let res = (|| -> Result<AnkleScoreBreakdown, Gam1Error> {
                let week = parse_i32(tokens[1])?;
                let mode = parse_safety_mode(tokens[2])?;
                let mut ep = AnkleCycleEpisode::new(parse_f64(tokens[3])?);
                ep.push_off_power_ratio = parse_opt_f64(tokens[4])?;
                ep.dorsi_phase_error_norm = parse_opt_f64(tokens[5])?;
                ep.plantar_phase_error_norm = parse_opt_f64(tokens[6])?;
                ep.peak_ankle_moment_norm = parse_opt_f64(tokens[7])?;
                ep.joint_safety_violation = parse_bool(tokens[8])?;
                ep.step_len_paretic_m = parse_opt_f64(tokens[9])?;
                ep.step_len_nonparetic_m = parse_opt_f64(tokens[10])?;
                ep.symmetry_index_override = parse_opt_f64(tokens[11])?;
                ep.user_effort_proxy = parse_opt_f64(tokens[12])?;
                ep.torque_saturated = parse_bool(tokens[13])?;
                ep.comfort_rating = parse_opt_f64(tokens[14])?;
                ep.pain_rating = parse_opt_f64(tokens[15])?;
                ep.stability_intervention = parse_bool(tokens[16])?;
                ep.week_of_rehab = week;
                let cfg = AnkleScoringConfig::curriculum_for_week(week, mode);
                score_ankle_cycle(&ep, Some(&cfg))
            })();
            match res {
                Ok(bd) => format!("OK {:.17} {:.17}", bd.p_ankle, bd.safety_gate),
                Err(_) => "ERR invalid_ankle_input".to_string(),
            }
        }
        "ARM" => {
            if tokens.len() != 16 {
                return "ERR invalid_arm_args".to_string();
            }
            let res = (|| -> Result<ArmScoreBreakdown, Gam1Error> {
                let week = parse_i32(tokens[1])?;
                let mode = parse_safety_mode(tokens[2])?;
                let mut ep = ArmTrialEpisode::new(parse_f64(tokens[3])?);
                ep.endpoint_error_cm = parse_opt_f64(tokens[4])?;
                ep.task_success = parse_opt_f64(tokens[5])?;
                ep.jerk_norm = parse_opt_f64(tokens[6])?;
                ep.active_effort_ratio = parse_opt_f64(tokens[7])?;
                ep.user_force_share = parse_opt_f64(tokens[8])?;
                ep.compensation_score = parse_opt_f64(tokens[9])?;
                ep.peak_shoulder_moment_norm = parse_opt_f64(tokens[10])?;
                ep.joint_safety_violation = parse_bool(tokens[11])?;
                ep.torque_saturated = parse_bool(tokens[12])?;
                ep.comfort_rating = parse_opt_f64(tokens[13])?;
                ep.pain_rating = parse_opt_f64(tokens[14])?;
                ep.stability_intervention = parse_bool(tokens[15])?;
                ep.week_of_rehab = week;
                let cfg = ArmScoringConfig::curriculum_for_week(week, mode);
                score_arm_cycle(&ep, Some(&cfg))
            })();
            match res {
                Ok(bd) => format!("OK {:.17} {:.17}", bd.p_arm, bd.safety_gate),
                Err(_) => "ERR invalid_arm_input".to_string(),
            }
        }
        "TASK" => {
            if tokens.len() != 16 {
                return "ERR invalid_task_args".to_string();
            }
            let res = (|| -> Result<FunctionalTaskBreakdown, Gam1Error> {
                let week = parse_i32(tokens[1])?;
                let mode = parse_safety_mode(tokens[2])?;
                let mut ep = FunctionalTaskEpisode::default();
                ep.p_knee = parse_opt_f64(tokens[3])?;
                ep.p_ankle = parse_opt_f64(tokens[4])?;
                ep.p_hip = parse_opt_f64(tokens[5])?;
                ep.p_arm = parse_opt_f64(tokens[6])?;
                ep.task_success = parse_f64(tokens[7])?;
                ep.duration_s = parse_f64(tokens[8])?;
                ep.reference_duration_s = parse_opt_f64(tokens[9])?;
                ep.comfort_rating = parse_opt_f64(tokens[10])?;
                ep.fatigue_rating = parse_opt_f64(tokens[11])?;
                ep.pain_rating = parse_opt_f64(tokens[12])?;
                ep.major_instability = parse_bool(tokens[13])?;
                ep.joint_safety_violation = parse_bool(tokens[14])?;
                ep.torque_saturated = parse_bool(tokens[15])?;
                ep.week_of_rehab = week;
                let cfg = FunctionalTaskConfig::curriculum_for_week(week, mode);
                score_functional_task(&ep, Some(&cfg))
            })();
            match res {
                Ok(bd) => format!("OK {:.17} {:.17}", bd.p_task, bd.safety_gate),
                Err(_) => "ERR invalid_task_input".to_string(),
            }
        }
        "LENS" => {
            if tokens.len() != 3 {
                return "ERR invalid_lens_args".to_string();
            }
            let res = (|| -> Result<(f64, f64), Gam1Error> {
                let lens = parse_lens(tokens[1])?;
                let tau = parse_f64(tokens[2])?;
                Ok((phi(lens, tau)?, phi_prime(lens, tau)?))
            })();
            match res {
                Ok((ph, pp)) => format!("OK {:.17} {:.17}", ph, pp),
                Err(_) => "ERR invalid_lens_input".to_string(),
            }
        }
        "VOLUME" => {
            if tokens.len() < 4 {
                return "ERR invalid_volume_args".to_string();
            }
            let res = (|| -> Result<(usize, f64, f64, f64, f64), Gam1Error> {
                let lens = parse_lens(tokens[1])?;
                let tau = parse_f64(tokens[2])?;
                let n_raw = parse_i32(tokens[3])?;
                if n_raw < 0 || tokens.len() != 4 + n_raw as usize {
                    return Err(Gam1Error("invalid length"));
                }
                let n = n_raw as usize;
                let mut scores = Vec::with_capacity(n);
                for &tok in &tokens[4..] {
                    scores.push(parse_f64(tok)?);
                }
                Ok((
                    accessible_volume(&scores, tau)?,
                    normalized_accessible_volume(&scores, tau)?,
                    compute_k_phi(&scores, lens)?,
                    exact_stieltjes_k_phi(&scores, lens)?,
                    exact_staircase_integral(&scores)?,
                ))
            })();
            match res {
                Ok((a_tau, a_tilde, k_phi, stieltjes, staircase)) => format!(
                    "OK {} {:.17} {:.17} {:.17} {:.17}",
                    a_tau, a_tilde, k_phi, stieltjes, staircase
                ),
                Err(_) => "ERR invalid_volume_input".to_string(),
            }
        }
        "ARM_PHASE" => {
            if tokens.len() != 16 {
                return "ERR invalid_arm_phase_args".to_string();
            }
            let res = (|| -> Result<AutonomyScore, Gam1Error> {
                let phase = parse_arm_phase(tokens[1])?;
                let mode = parse_safety_mode(tokens[2])?;
                let mut ep = ArmReachEpisode::new(parse_f64(tokens[3])?);
                ep.endpoint_error_cm = parse_nan_opt_f64(tokens[4])?;
                ep.task_success = parse_nan_opt_f64(tokens[5])?;
                ep.jerk_norm = parse_nan_opt_f64(tokens[6])?;
                ep.active_effort_ratio = parse_nan_opt_f64(tokens[7])?;
                ep.user_force_share = parse_nan_opt_f64(tokens[8])?;
                ep.compensation_score = parse_nan_opt_f64(tokens[9])?;
                ep.peak_shoulder_moment_norm = parse_nan_opt_f64(tokens[10])?;
                ep.joint_safety_violation = parse_bool(tokens[11])?;
                ep.torque_saturated = parse_bool(tokens[12])?;
                ep.comfort_rating = parse_nan_opt_f64(tokens[13])?;
                ep.pain_rating = parse_nan_opt_f64(tokens[14])?;
                ep.stability_intervention = parse_bool(tokens[15])?;
                ep.phase = phase;
                ep.safety_mode = match mode {
                    SafetyMode::SafetyGated => 0,
                    SafetyMode::PureLinear => 1,
                };
                let sc = score_arm_reach(&ep);
                if sc.n_components == 0 {
                    return Err(Gam1Error("invalid_arm_phase_input"));
                }
                Ok(sc)
            })();
            match res {
                Ok(sc) => format!(
                    "OK {:.17} {:.17} {:.17} {:.17} {:.17} {:.17} {:.17}",
                    sc.value,
                    sc.components[0],
                    sc.components[1],
                    sc.components[2],
                    sc.components[3],
                    sc.components[4],
                    sc.components[5],
                ),
                Err(_) => "ERR invalid_arm_phase_input".to_string(),
            }
        }
        "KPHI_CALLBACK" => {
            if tokens.len() < 3 {
                return "ERR invalid_kphi_callback_args".to_string();
            }
            let res = (|| -> Result<(f64, f64, f64, f64), Gam1Error> {
                let pfn = parse_phi_prime_fn(tokens[1])?;
                let n_raw = parse_i32(tokens[2])?;
                if n_raw < 0 || tokens.len() != 3 + n_raw as usize {
                    return Err(Gam1Error("invalid length"));
                }
                let mut scores = Vec::with_capacity(n_raw as usize);
                for &tok in &tokens[3..] {
                    scores.push(ensure_finite(parse_f64(tok)?)?);
                }
                let taus = [0.50, 0.70, 0.85];
                let entries = compute_A_tau(&scores, &taus);
                let k_phi = compute_K_phi(&scores, pfn);
                Ok((k_phi, entries[0].fraction, entries[1].fraction, entries[2].fraction))
            })();
            match res {
                Ok((k_phi, a050, a070, a085)) => {
                    format!("OK {:.17} {:.17} {:.17} {:.17}", k_phi, a050, a070, a085)
                }
                Err(_) => "ERR invalid_kphi_callback_input".to_string(),
            }
        }
        _ => "ERR unknown_command".to_string(),
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    if args.get(1).map(|s| s.as_str()) == Some("--parity") {
        let stdin = io::stdin();
        let stdout = io::stdout();
        let mut out = io::BufWriter::new(stdout.lock());
        for line_res in stdin.lock().lines() {
            let line = match line_res {
                Ok(l) => l,
                Err(_) => break,
            };
            let trimmed = line.trim();
            if trimmed.is_empty() || trimmed.starts_with('#') {
                continue;
            }
            let tokens: Vec<&str> = trimmed.split_whitespace().collect();
            let resp = handle_parity_line(&tokens);
            let _ = writeln!(out, "{}", resp);
        }
        let _ = out.flush();
    } else {
        println!("gam1_scorer Rust edge core: run with --parity or compile with rustc --test");
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn assert_near(actual: f64, expected: f64, tol: f64) {
        assert!(
            actual.is_finite() && (actual - expected).abs() < tol,
            "actual={actual:.17} expected={expected:.17} diff={}",
            (actual - expected).abs()
        );
    }

    #[test]
    fn test_cody_erf_key_values_and_symmetry() {
        assert_near(erf_f64(0.0), 0.0, 1e-16);
        assert_near(erf_f64(0.46875), 0.49261347321793797, 1e-15);
        assert_near(erf_f64(1.0), 0.8427007929497149, 1e-15);
        assert_near(erf_f64(-1.0), -0.8427007929497149, 1e-15);
        assert_near(erf_f64(2.5), 0.9995930479825550, 1e-15);
        assert_near(erf_f64(4.5), 0.9999999998033839, 1e-15);
        assert_near(erf_f64(10.0), 1.0, 1e-15);
        assert!(erf_f64(f64::NAN).is_nan());
    }

    #[test]
    fn test_lenses_stieltjes_and_staircase_identity() {
        let scores = [0.15, 0.42, 0.68, 0.75, 0.88, 0.94];
        let mean = scores.iter().sum::<f64>() / scores.len() as f64;
        let staircase = exact_staircase_integral(&scores).unwrap();
        assert_near(staircase, mean, 1e-12);

        let lenses = [
            PhiLensKind::Uniform,
            PhiLensKind::Early,
            PhiLensKind::Late,
            PhiLensKind::Luxury,
            PhiLensKind::Bandpass,
        ];
        for lens in lenses {
            assert_near(phi(lens, 0.0).unwrap(), 0.0, 1e-12);
            assert_near(phi(lens, 1.0).unwrap(), 1.0, 1e-12);
            assert_near(phi_prime(lens, -0.01).unwrap(), 0.0, 1e-15);
            assert_near(phi_prime(lens, 1.01).unwrap(), 0.0, 1e-15);
            let k1 = compute_k_phi(&scores, lens).unwrap();
            let k2 = exact_stieltjes_k_phi(&scores, lens).unwrap();
            assert_near(k1, k2, 1e-12);
        }

        assert_eq!(accessible_volume(&[], 0.5).unwrap(), 0);
        assert_eq!(normalized_accessible_volume(&[], 0.5).unwrap(), 0.0);
        assert_eq!(compute_k_phi(&[], PhiLensKind::Late).unwrap(), 0.0);
        assert_eq!(exact_stieltjes_k_phi(&[], PhiLensKind::Late).unwrap(), 0.0);
        assert_eq!(exact_staircase_integral(&[]).unwrap(), 0.0);
    }

    #[test]
    fn test_nan_inf_rejection() {
        assert!(clamp01(f64::NAN).is_err());
        assert!(clamp01(f64::INFINITY).is_err());

        let kep = GaitCycleEpisode::new(f64::NAN);
        assert!(score_knee_gait(&kep, None).is_err());

        let mut aep = AnkleCycleEpisode::new(0.02);
        aep.push_off_power_ratio = Some(f64::INFINITY);
        assert!(score_ankle_cycle(&aep, None).is_err());

        let mut arm = ArmTrialEpisode::new(0.01);
        arm.compensation_score = Some(f64::NAN);
        assert!(score_arm_cycle(&arm, None).is_err());

        let mut tep = FunctionalTaskEpisode::default();
        tep.p_knee = Some(f64::NEG_INFINITY);
        assert!(score_functional_task(&tep, None).is_err());
    }

    #[test]
    fn test_knee_ankle_arm_and_task_scorers() {
        let mut kep = GaitCycleEpisode::new(0.78);
        kep.step_len_paretic_m = Some(0.55);
        kep.step_len_nonparetic_m = Some(0.58);
        kep.peak_knee_moment_norm = Some(0.85);
        kep.user_effort_proxy = Some(0.50);
        kep.phase_error_norm = Some(0.04);
        kep.comfort_rating = Some(0.85);
        kep.pain_rating = Some(0.10);
        let k_mid = score_knee_gait(
            &kep,
            Some(&RehabScoringConfig::curriculum_for_week(4, SafetyMode::SafetyGated)),
        )
        .unwrap();
        assert!(k_mid.p_exo_gait > 0.70);

        let mut aep = AnkleCycleEpisode::new(0.0);
        aep.push_off_power_ratio = Some(1.0);
        aep.comfort_rating = Some(0.95);
        let a_zero = score_ankle_cycle(
            &aep,
            Some(&AnkleScoringConfig::curriculum_for_week(2, SafetyMode::SafetyGated)),
        )
        .unwrap();
        assert_near(a_zero.p_ankle, 0.0, 1e-15);
        assert_near(a_zero.safety_gate, 0.0, 1e-15);

        let mut arm = ArmTrialEpisode::new(0.012);
        arm.jerk_norm = Some(1.05);
        arm.active_effort_ratio = Some(0.45);
        arm.comfort_rating = Some(0.85);
        let arm_legacy = score_arm_cycle(
            &arm,
            Some(&ArmScoringConfig::curriculum_for_week(2, SafetyMode::SafetyGated)),
        )
        .unwrap();
        assert!(arm_legacy.p_arm > 0.70);

        arm.task_success = Some(1.0);
        arm.user_force_share = Some(0.56);
        arm.compensation_score = Some(0.10);
        let arm_full = score_arm_cycle(
            &arm,
            Some(&ArmScoringConfig::curriculum_for_week(5, SafetyMode::SafetyGated)),
        )
        .unwrap();
        assert!(arm_full.p_arm > 0.75);

        let mut tep = FunctionalTaskEpisode::default();
        tep.p_knee = Some(0.86);
        tep.p_ankle = Some(0.84);
        tep.p_arm = Some(0.88);
        tep.duration_s = 11.0;
        tep.comfort_rating = Some(0.85);
        tep.fatigue_rating = Some(0.20);
        tep.pain_rating = Some(0.10);
        let tcfg = FunctionalTaskConfig::curriculum_for_week(5, SafetyMode::SafetyGated);
        let t_ok = score_functional_task(&tep, Some(&tcfg)).unwrap();
        assert!(t_ok.p_task > 0.85);

        tep.major_instability = true;
        let t_bad = score_functional_task(&tep, Some(&tcfg)).unwrap();
        assert_near(t_bad.safety_gate, 0.30, 1e-12);
        assert_near(t_bad.p_task, t_ok.p_task * 0.30, 1e-12);
    }

    #[test]
    fn test_addendum2_embedded_api_and_kphi_quadrature() {
        assert_near(clamp01_nan_safe(f64::NAN), 0.0, 1e-15);
        assert_near(clamp01_nan_safe(-0.5), 0.0, 1e-15);
        assert_near(clamp01_nan_safe(0.37), 0.37, 1e-15);
        assert_near(clamp01_nan_safe(1.5), 1.0, 1e-15);

        let scores = [0.0, 0.15, 0.42, 0.50, 0.5005, 0.52, 0.55, 0.68, 0.75, 0.85, 0.88, 0.94, 1.0];
        let taus = [0.50, 0.70, 0.85];
        let mut entries_buf = [ATauEntry { tau: 0.0, count: 0, fraction: 0.0 }; 3];
        assert_eq!(compute_A_tau_into(&scores, &taus, &mut entries_buf), 3);
        let entries = compute_A_tau(&scores, &taus);
        assert_eq!(entries, entries_buf);
        assert_eq!(entries[0].count, 9);
        assert_eq!(entries[1].count, 5);
        assert_eq!(entries[2].count, 3);

        let pairs: [(PhiLensKind, PhiPrimeFn); 5] = [
            (PhiLensKind::Uniform, phi_prime_uniform),
            (PhiLensKind::Early, phi_prime_early),
            (PhiLensKind::Late, phi_prime_late),
            (PhiLensKind::Luxury, phi_prime_luxury),
            (PhiLensKind::Bandpass, phi_prime_bandpass),
        ];
        for (kind, pfn) in pairs {
            let k_ref = compute_k_phi(&scores, kind).unwrap();
            let k_quad = compute_K_phi(&scores, pfn);
            assert_near(k_quad, k_ref, 1e-12);
        }

        let mut k_ep = KneeGaitCycle::new(0.78);
        k_ep.week_of_rehab = 4;
        k_ep.step_len_paretic_m = 0.55;
        k_ep.step_len_nonparetic_m = 0.58;
        k_ep.user_effort_proxy = 0.50;
        k_ep.comfort_rating = 0.85;
        let k_emb = score_knee_gait_cycle(&k_ep);
        assert_eq!(k_emb.n_components, 6);
        assert!(k_emb.value > 0.80);

        let mut a_ep = AnkleGaitCycle::new(0.0);
        assert_near(score_ankle_gait_cycle(&a_ep).value, 0.0, 1e-15);
        a_ep.mtc_m = 0.020;
        a_ep.push_off_power_ratio = 0.95;
        assert!(score_ankle_gait_cycle(&a_ep).value > 0.90);

        let mut r_ep = ArmReachEpisode::new(0.010);
        r_ep.task_success = 1.0;
        r_ep.jerk_norm = 1.0;
        r_ep.user_force_share = 0.67;
        r_ep.compensation_score = 0.10;
        r_ep.peak_shoulder_moment_norm = 0.80;
        r_ep.comfort_rating = 0.85;
        r_ep.pain_rating = 0.10;
        r_ep.phase = 1;
        let r_mid = score_arm_reach(&r_ep);
        assert_eq!(r_mid.n_components, 6);
        assert_near(r_mid.components[2], 1.0, 1e-15);

        let mut f_ep = embedded::FunctionalTaskEpisode::default();
        f_ep.p_knee = 0.90;
        f_ep.p_arm = 0.80;
        f_ep.duration_s = 10.0;
        f_ep.comfort_rating = 0.85;
        let f_sc = embedded::score_functional_task(&f_ep);
        assert_eq!(f_sc.n_components, 3);
        assert_near(f_sc.value, 0.60 * 0.85 + 0.25 * 1.0 + 0.15 * 0.85, 1e-12);
    }
}
