//! Unified Accessible-Volume Poetic Resonance Functional `R(w)`, `R_tau(w)`,
//! and Closed-Loop Controller.

use serde::{Deserialize, Serialize};
use crate::accessible_volume::{
    a_tau_from_logits, accessible_volume_checked, count_from_sorted_z, fsum,
    solve_bandpass_kkt, validate_finite_vector, BandpassParams, BandpassSolution,
};

pub const S_STAR_DEFAULT: f64 = 6.8;
pub const LAMBDA_METER_DEFAULT: f64 = 1.0;
pub const GAMMA_VOICE_DEFAULT: f64 = 0.45;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct TokenEvalInput {
    pub index: usize,
    pub total_tokens: usize,
    pub raw_word: String,
    pub surprisal_bits: f64,
    pub top_logits_desc: Vec<f64>,
    pub prev_a_tau_min: Option<usize>,
    pub meter_lock: f64,
    pub voice_phi: f64,
    pub is_line_end: bool,
    pub has_clause_break: bool,
    pub rhyme_match: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ResonanceConfig {
    pub sweet_spot_bits: f64,
    pub voice_gain_gamma: f64,
    pub bandpass: BandpassParams,
    pub closed_loop: bool,
    pub target_branch_k: usize,
    pub margin_delta: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct TokenEvalOutput {
    pub phase_mode: String,
    pub goldilocks_factor: f64,
    pub fast_map_click: f64,
    pub resonance_score: f64,
    pub is_chill_peak: bool,
    pub bandpass: BandpassSolution,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct N400LeapResult {
    pub leap: usize,
    pub chosen_prob: f64,
    pub regime: String,
    pub recoverable: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct FastMapCrossoverResult {
    pub tau_low: f64,
    pub tau_high: f64,
    pub a_low_prev: usize,
    pub a_low_curr: usize,
    pub delta_a_low: isize,
    pub a_high_prev: usize,
    pub a_high_curr: usize,
    pub crystallized: bool,
    pub crossover: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SemanticRegimeResult {
    pub tau: f64,
    pub a_tau: usize,
    pub markov_cap: usize,
    pub regime: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct WordStepState {
    pub word: String,
    pub probs_prev: Option<Vec<f64>>,
    pub probs_curr: Option<Vec<f64>>,
    pub logits_prev: Option<Vec<f64>>,
    pub logits_curr: Option<Vec<f64>>,
    pub chosen_index: Option<usize>,
    pub chosen_prob: Option<f64>,
    pub h_meter: f64,
    pub phi_voice: f64,
}

impl Default for WordStepState {
    fn default() -> Self {
        Self {
            word: String::new(),
            probs_prev: None,
            probs_curr: None,
            logits_prev: None,
            logits_curr: None,
            chosen_index: None,
            chosen_prob: None,
            h_meter: 0.25,
            phi_voice: 0.5,
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RTauStepResult {
    pub word: String,
    pub mode: String,
    pub surprisal: f64,
    pub goldilocks_kernel: f64,
    pub h_meter: f64,
    pub phi_voice: f64,
    pub a_low_prev: usize,
    pub a_low_curr: usize,
    pub delta_a_low: isize,
    pub a_high_prev: usize,
    pub a_high_curr: usize,
    pub crossover_gain: usize,
    pub crystallized: bool,
    pub fast_map_crossover: bool,
    pub n400_leap: usize,
    pub r_tau: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RTauSequenceResult {
    pub tau: f64,
    pub tau_high: f64,
    pub s_star: f64,
    pub lam: f64,
    pub gamma: f64,
    pub step_count: usize,
    pub r_tau_total: f64,
    pub fast_map_crossovers: Vec<usize>,
    pub steps: Vec<RTauStepResult>,
}

/// Compute `R(w) = exp(-lam * H_meter) * [S * exp(1 - S / S*)] * DeltaH_sem * (1 + gamma * Phi_voice)`.
pub fn compute_token_resonance(
    surprisal: f64,
    h_meter: f64,
    delta_h_sem: f64,
    phi_voice: f64,
    s_star: f64,
    lam: f64,
    gamma: f64,
) -> Result<f64, String> {
    for (name, val) in [
        ("surprisal", surprisal),
        ("h_meter", h_meter),
        ("delta_h_sem", delta_h_sem),
        ("phi_voice", phi_voice),
        ("s_star", s_star),
        ("lam", lam),
        ("gamma", gamma),
    ] {
        if !val.is_finite() {
            return Err(format!("{name} must be finite, got {val}"));
        }
    }
    if s_star <= 0.0 {
        return Err(format!("s_star must be > 0.0, got {s_star}"));
    }
    if lam < 0.0 || gamma < 0.0 {
        return Err("lam and gamma must be >= 0.0".to_string());
    }
    if surprisal < 0.0 || h_meter < 0.0 || delta_h_sem < 0.0 || phi_voice < 0.0 {
        return Err("surprisal, h_meter, delta_h_sem, and phi_voice must be >= 0.0".to_string());
    }

    let meter_factor = (-lam * h_meter).exp();
    let goldilocks = surprisal * (1.0 - surprisal / s_star).exp();
    let voice_factor = 1.0 + gamma * phi_voice;
    Ok(meter_factor * goldilocks * delta_h_sem * voice_factor)
}

/// Readable 0-100 scaled score alongside raw `R(w)`.
pub fn resonance_100(resonance: f64, s_star: f64, gamma: f64) -> Result<f64, String> {
    if !resonance.is_finite() || !s_star.is_finite() || !gamma.is_finite() {
        return Err("resonance, s_star, and gamma must be finite".to_string());
    }
    if s_star <= 0.0 || gamma < 0.0 {
        return Err("s_star must be > 0 and gamma >= 0".to_string());
    }
    let denom = s_star * (1.0 + gamma);
    Ok((100.0 * resonance / denom).clamp(0.0, 100.0))
}

/// Detect whether a lexical step achieves a Goldilocks Chill Peak.
pub fn is_chill_peak(
    resonance: f64,
    h_meter: f64,
    delta_h_sem: f64,
    surprisal: f64,
    s_star: f64,
    resonance_threshold: f64,
    max_h_meter: f64,
    min_delta_h: f64,
) -> bool {
    (0.45 * s_star <= surprisal && surprisal <= 1.65 * s_star)
        && (h_meter <= max_h_meter)
        && (delta_h_sem >= min_delta_h)
        && (resonance >= resonance_threshold)
}

/// Evaluate exact integer N400 Leap `A_{p_t(w_t)}(p_t)`.
pub fn n400_leap(
    probs: &[f64],
    chosen_index: Option<usize>,
    chosen_prob: Option<f64>,
) -> Result<N400LeapResult, String> {
    if chosen_index.is_some() == chosen_prob.is_some() {
        return Err("Provide exactly one of chosen_index or chosen_prob".to_string());
    }
    if probs.is_empty() {
        return Err("probs must be non-empty".to_string());
    }
    let chosen_p = match (chosen_index, chosen_prob) {
        (Some(idx), None) => {
            if idx >= probs.len() {
                return Err(format!("chosen_index {idx} out of range [0, {})", probs.len()));
            }
            probs[idx]
        }
        (None, Some(cp)) => {
            if !cp.is_finite() || !(0.0..=1.0).contains(&cp) {
                return Err(format!("chosen_prob must be finite in [0, 1], got {cp}"));
            }
            cp
        }
        _ => unreachable!(),
    };
    let leap = accessible_volume_checked(probs, chosen_p, false)?;
    let regime = if leap == 0 {
        "cliche"
    } else if leap < 5 {
        "conventional_pivot"
    } else if leap <= 50 {
        "sweet_spot_poetic_turn"
    } else {
        "high_divergence"
    };
    Ok(N400LeapResult {
        leap,
        chosen_prob: chosen_p,
        regime: regime.to_string(),
        recoverable: leap <= 50,
    })
}

/// Detect Fast-Map Crossover: low-tau contraction + high-tau crystallization (`0 -> >=1`).
pub fn detect_fast_map_crossover(
    p_prev: &[f64],
    p_curr: &[f64],
    tau_low: f64,
    tau_high: f64,
) -> Result<FastMapCrossoverResult, String> {
    if !tau_low.is_finite() || !tau_high.is_finite() {
        return Err("tau_low and tau_high must be finite".to_string());
    }
    if !(0.0 <= tau_low && tau_low < tau_high && tau_high <= 1.0) {
        return Err(format!(
            "Require 0 <= tau_low < tau_high <= 1, got ({tau_low}, {tau_high})"
        ));
    }
    let a_low_prev = accessible_volume_checked(p_prev, tau_low, false)?;
    let a_low_curr = accessible_volume_checked(p_curr, tau_low, false)?;
    let delta_a_low = (a_low_prev as isize) - (a_low_curr as isize);
    let a_high_prev = accessible_volume_checked(p_prev, tau_high, false)?;
    let a_high_curr = accessible_volume_checked(p_curr, tau_high, false)?;
    let crystallized = a_high_prev == 0 && a_high_curr >= 1;
    let crossover = delta_a_low > 0 && crystallized;
    Ok(FastMapCrossoverResult {
        tau_low,
        tau_high,
        a_low_prev,
        a_low_curr,
        delta_a_low,
        a_high_prev,
        a_high_curr,
        crystallized,
        crossover,
    })
}

/// Separate Word Salad (0), Cliche (1), Focused Duality (2), Polysemy (3..15), and Diffuse (>15).
pub fn classify_semantic_regime(probs: &[f64], tau: f64) -> Result<SemanticRegimeResult, String> {
    if !tau.is_finite() || !(0.0 < tau && tau <= 1.0) {
        return Err(format!("tau must be finite in (0, 1], got {tau}"));
    }
    let a_tau = accessible_volume_checked(probs, tau, false)?;
    let markov_cap = ((1.0 / tau).ceil() as usize).saturating_sub(1);
    if a_tau > markov_cap {
        return Err(format!("Markov envelope violated: A_tau={a_tau} > {markov_cap}"));
    }
    let regime = match a_tau {
        0 => "word_salad",
        1 => "cliche",
        2 => "focused_duality",
        3..=15 => "polysemy",
        _ => "diffuse_field",
    };
    Ok(SemanticRegimeResult {
        tau,
        a_tau,
        markov_cap,
        regime: regime.to_string(),
    })
}

fn eval_curr_logits_single_pass(
    logits: &[f64],
    taus: &[f64],
    chosen_index: usize,
) -> Result<(Vec<usize>, f64, usize), String> {
    validate_finite_vector(logits, "logits")?;
    if chosen_index >= logits.len() {
        return Err(format!(
            "chosen_index {chosen_index} out of range [0, {})",
            logits.len()
        ));
    }
    let m = logits.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    let z: Vec<f64> = logits.iter().map(|&v| v - m).collect();
    let min_z = z.iter().copied().fold(f64::INFINITY, f64::min);
    let ex: Vec<f64> = z.iter().map(|&zx| zx.exp()).collect();
    let pos_exp = ex.iter().filter(|&&e| e > 0.0).count();
    let ln_z = fsum(&ex).ln();
    let z_chosen = z[chosen_index];
    let surprisal_bits = ((ln_z - z_chosen) / std::f64::consts::LN_2).max(0.0);
    let leap = z.iter().filter(|&&zx| zx > z_chosen).count();
    let mut z_sorted = z;
    z_sorted.sort_by(|a, b| a.total_cmp(b));
    let counts = taus
        .iter()
        .map(|&tau| count_from_sorted_z(&z_sorted, min_z, ln_z, pos_exp, tau))
        .collect();
    Ok((counts, surprisal_bits, leap))
}

/// Evaluate one time step of `R_tau(w)` in either probability space or logit space.
pub fn compute_r_tau_step(
    state: &WordStepState,
    tau: f64,
    tau_high: f64,
    s_star: f64,
    lam: f64,
    gamma: f64,
) -> Result<RTauStepResult, String> {
    if !tau.is_finite() || !tau_high.is_finite() {
        return Err("tau and tau_high must be finite".to_string());
    }
    if !(0.0 <= tau && tau < tau_high && tau_high <= 1.0) {
        return Err(format!(
            "Require 0 <= tau < tau_high <= 1, got ({tau}, {tau_high})"
        ));
    }
    if !s_star.is_finite() || s_star <= 0.0 {
        return Err(format!("s_star must be finite and > 0, got {s_star}"));
    }
    if !lam.is_finite() || lam < 0.0 || !gamma.is_finite() || gamma < 0.0 {
        return Err("lam and gamma must be finite and >= 0".to_string());
    }
    if !state.h_meter.is_finite() || state.h_meter < 0.0 {
        return Err(format!("h_meter must be finite and >= 0, got {}", state.h_meter));
    }
    if !state.phi_voice.is_finite() || state.phi_voice < 0.0 {
        return Err(format!(
            "phi_voice must be finite and >= 0, got {}",
            state.phi_voice
        ));
    }

    let (a_low_prev, a_low_curr, a_high_prev, a_high_curr, surprisal, leap, mode) =
        if let (Some(lp), Some(lc)) = (&state.logits_prev, &state.logits_curr) {
            let c_idx = state
                .chosen_index
                .ok_or_else(|| "chosen_index is required in logit mode".to_string())?;
            let counts_prev = a_tau_from_logits(lp, &[tau, tau_high])?;
            let (counts_curr, s_bits, leap_val) =
                eval_curr_logits_single_pass(lc, &[tau, tau_high], c_idx)?;
            (
                counts_prev[0],
                counts_curr[0],
                counts_prev[1],
                counts_curr[1],
                s_bits,
                leap_val,
                "logit",
            )
        } else if let (Some(pp), Some(pc)) = (&state.probs_prev, &state.probs_curr) {
            let alp = accessible_volume_checked(pp, tau, false)?;
            let alc = accessible_volume_checked(pc, tau, false)?;
            let ahp = accessible_volume_checked(pp, tau_high, false)?;
            let ahc = accessible_volume_checked(pc, tau_high, false)?;
            let leap_info = n400_leap(pc, state.chosen_index, state.chosen_prob)?;
            let s_bits = -leap_info.chosen_prob.max(1e-300).log2();
            (alp, alc, ahp, ahc, s_bits, leap_info.leap, "probability")
        } else {
            return Err(
                "WordStepState must provide either (logits_prev, logits_curr) or (probs_prev, probs_curr)"
                    .to_string(),
            );
        };

    let delta_a_low = (a_low_prev as isize) - (a_low_curr as isize);
    let crystallize_bonus: isize = if a_high_curr >= 1 { 1 } else { 0 };
    let crossover_gain = (delta_a_low + crystallize_bonus).max(0) as usize;
    let crystallized = a_high_prev == 0 && a_high_curr >= 1;
    let fast_map_crossover = delta_a_low > 0 && crystallized;
    let goldilocks = surprisal * (-surprisal / s_star).exp();
    let r_tau = (-lam * state.h_meter).exp()
        * goldilocks
        * (crossover_gain as f64)
        * (1.0 + gamma * state.phi_voice);

    Ok(RTauStepResult {
        word: state.word.clone(),
        mode: mode.to_string(),
        surprisal,
        goldilocks_kernel: goldilocks,
        h_meter: state.h_meter,
        phi_voice: state.phi_voice,
        a_low_prev,
        a_low_curr,
        delta_a_low,
        a_high_prev,
        a_high_curr,
        crossover_gain,
        crystallized,
        fast_map_crossover,
        n400_leap: leap,
        r_tau,
    })
}

/// Compute `R_tau(w)` summed across a sequence of `WordStepState` transitions.
pub fn compute_r_tau_sequence(
    steps: &[WordStepState],
    tau: f64,
    tau_high: f64,
    s_star: f64,
    lam: f64,
    gamma: f64,
) -> Result<RTauSequenceResult, String> {
    let mut step_reports = Vec::with_capacity(steps.len());
    for st in steps {
        step_reports.push(compute_r_tau_step(st, tau, tau_high, s_star, lam, gamma)?);
    }
    let r_vals: Vec<f64> = step_reports.iter().map(|s| s.r_tau).collect();
    let r_tau_total = fsum(&r_vals);
    let fast_map_crossovers: Vec<usize> = step_reports
        .iter()
        .enumerate()
        .filter_map(|(idx, s)| if s.fast_map_crossover { Some(idx) } else { None })
        .collect();
    Ok(RTauSequenceResult {
        tau,
        tau_high,
        s_star,
        lam,
        gamma,
        step_count: step_reports.len(),
        r_tau_total,
        fast_map_crossovers,
        steps: step_reports,
    })
}

pub fn evaluate_poetic_token(input: &TokenEvalInput, cfg: &ResonanceConfig) -> TokenEvalOutput {
    let q_gap = if input.top_logits_desc.len() >= 2 {
        input.top_logits_desc[0] - input.top_logits_desc[1]
    } else {
        0.0
    };
    let progress = (input.index as f64) / (input.total_tokens.max(1) as f64);

    // Closed-loop Diverge -> Crystallize trajectory law
    let is_crystallize = cfg.closed_loop
        && ((input.is_line_end && (input.has_clause_break || input.index + 2 >= input.total_tokens))
            || (progress > 0.72 && q_gap > cfg.margin_delta));

    let k_target = cfg.target_branch_k.max(3) as f64;
    let eff_tau_max = if is_crystallize {
        cfg.bandpass.tau_max.max(0.82)
    } else {
        cfg.bandpass.tau_max.min((2.0 / k_target).max(0.16))
    };
    let eff_lambda = if is_crystallize {
        (cfg.bandpass.lambda * 0.42).max(0.15)
    } else {
        cfg.bandpass.lambda
    };

    let step_params = BandpassParams {
        alpha: cfg.bandpass.alpha,
        lambda: eff_lambda,
        tau_max: eff_tau_max,
        tau_min_rho: cfg.bandpass.tau_min_rho,
    };

    let bp = solve_bandpass_kkt(&input.top_logits_desc, &step_params);

    // Goldilocks N400 curve: (S_t / S*) * exp(1 - S_t / S*)
    let s_star = cfg.sweet_spot_bits.max(2.0);
    let ratio = (input.surprisal_bits.max(0.05)) / s_star;
    let goldilocks = ratio * (1.0 - ratio).exp();

    // Accessible-Volume Fast-Mapping Crossover Operator Phi_map
    let prev_vol = input.prev_a_tau_min.unwrap_or(bp.a_tau_min_star + 1);
    let contraction = (prev_vol as isize - bp.a_tau_min_star as isize).max(0) as f64;
    let high_focus_bonus = if bp.a_tau_high_star >= 1 { 0.36 } else { 0.0 };
    let rhyme_bonus = if input.rhyme_match { 0.16 } else { 0.0 };
    let fast_map_click = (0.58 + (contraction * 0.14).min(0.48) + high_focus_bonus + rhyme_bonus)
        .clamp(0.24, 1.42);

    let gamma = cfg.voice_gain_gamma.clamp(0.0, 1.5);
    let voice_boost = (1.0 + gamma * input.voice_phi) / (1.0 + gamma * 0.65);

    let raw_score = 100.0 * input.meter_lock * goldilocks * (fast_map_click / 1.05) * voice_boost;
    let resonance_score = raw_score.clamp(3.0, 100.0);

    let is_chill_peak = resonance_score >= 68.0
        && input.meter_lock >= 0.68
        && fast_map_click >= 0.82
        && (is_crystallize || input.rhyme_match || input.is_line_end);

    TokenEvalOutput {
        phase_mode: if is_crystallize {
            "crystallize".to_string()
        } else {
            "diverge".to_string()
        },
        goldilocks_factor: goldilocks,
        fast_map_click,
        resonance_score,
        is_chill_peak,
        bandpass: bp,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_token_resonance_and_chill_peak() {
        let r = compute_token_resonance(6.8, 0.0, 1.0, 1.0, S_STAR_DEFAULT, 1.0, GAMMA_VOICE_DEFAULT)
            .unwrap();
        // At S == S*, S * exp(0) = S*, meter=1, delta_h=1, voice=1.45
        let expected = 6.8 * 1.45;
        assert!((r - expected).abs() < 1e-12);
        let r100 = resonance_100(r, S_STAR_DEFAULT, GAMMA_VOICE_DEFAULT).unwrap();
        assert!((r100 - 100.0).abs() < 1e-12);
        assert!(is_chill_peak(r, 0.2, 0.8, 6.8, S_STAR_DEFAULT, 5.0, 0.45, 0.55));
        assert!(!is_chill_peak(r, 0.6, 0.8, 6.8, S_STAR_DEFAULT, 5.0, 0.45, 0.55));
    }

    #[test]
    fn test_n400_leap_crossover_and_semantic_regime() {
        let p_prev = vec![0.05; 20];
        let mut p_curr = vec![0.01; 20];
        p_curr[0] = 0.60;
        p_curr[1] = 0.22;
        for i in 2..20 {
            p_curr[i] = 0.18 / 18.0;
        }
        let leap = n400_leap(&p_curr, Some(2), None).unwrap();
        assert_eq!(leap.leap, 2);
        assert_eq!(leap.regime, "conventional_pivot");
        assert!(leap.recoverable);

        let cross = detect_fast_map_crossover(&p_prev, &p_curr, 0.02, 0.25).unwrap();
        assert!(cross.crystallized);
        assert!(cross.crossover);
        assert_eq!(cross.delta_a_low, 20 - 2);

        let reg = classify_semantic_regime(&p_prev, 0.02).unwrap();
        assert_eq!(reg.regime, "diffuse_field");
    }

    #[test]
    fn test_r_tau_step_prob_and_logit_modes() {
        let p_prev = vec![0.05; 20];
        let mut p_curr = vec![0.01; 20];
        p_curr[0] = 0.60;
        p_curr[1] = 0.22;
        for i in 2..20 {
            p_curr[i] = 0.18 / 18.0;
        }
        let st_prob = WordStepState {
            word: "lantern".to_string(),
            probs_prev: Some(p_prev),
            probs_curr: Some(p_curr),
            chosen_index: Some(0),
            h_meter: 0.2,
            phi_voice: 0.6,
            ..Default::default()
        };
        let res_prob =
            compute_r_tau_step(&st_prob, 0.02, 0.25, S_STAR_DEFAULT, 1.0, GAMMA_VOICE_DEFAULT)
                .unwrap();
        assert_eq!(res_prob.mode, "probability");
        assert!(res_prob.fast_map_crossover);
        assert_eq!(res_prob.crossover_gain, 19);
        assert!(res_prob.r_tau > 0.0);

        let st_logit = WordStepState {
            word: "ember".to_string(),
            logits_prev: Some(vec![1.0; 20]),
            logits_curr: Some(vec![4.5, 2.5, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1,
                                    0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1]),
            chosen_index: Some(0),
            h_meter: 0.2,
            phi_voice: 0.6,
            ..Default::default()
        };
        let seq = compute_r_tau_sequence(
            &[st_prob, st_logit],
            0.02,
            0.25,
            S_STAR_DEFAULT,
            1.0,
            GAMMA_VOICE_DEFAULT,
        )
        .unwrap();
        assert_eq!(seq.step_count, 2);
        assert!(seq.r_tau_total > 0.0);
        assert_eq!(seq.fast_map_crossovers, vec![0, 1]);
    }
}
