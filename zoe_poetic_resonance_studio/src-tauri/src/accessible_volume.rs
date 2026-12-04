//! Accessible Volume `A_tau(p)` and Bandpass Variational Optimal Policy `p*(x)`.
//!
//! Enforces strict separation between candidate evidence `Q(x)` and generative/interpretive
//! policy `p*(x)` (`measurement != evidence != belief update != action`).

use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct BandpassParams {
    /// Tsallis exponent `alpha > 1.0` (default `2.0`, generalizing Sparsemax with upper cap).
    pub alpha: f64,
    /// Exploration weight `lambda >= 0.0` (default `0.80`).
    pub lambda: f64,
    /// Anti-cliche probability ceiling `tau_max in [1/|X|, 1]` (default `0.25` in Diverge).
    pub tau_max: f64,
    /// Relative viability floor ratio `rho` where `tau_min = max(0.015, rho * max_x p*(x))`.
    pub tau_min_rho: f64,
}

impl Default for BandpassParams {
    fn default() -> Self {
        Self {
            alpha: 2.0,
            lambda: 0.80,
            tau_max: 0.25,
            tau_min_rho: 0.08,
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct BandpassSolution {
    pub p_star: Vec<f64>,
    pub p_softmax: Vec<f64>,
    pub mu_star: f64,
    pub safe_tau_max: f64,
    pub tau_min: f64,
    /// Exact sparse support `A_0(p*) = |{x : p*(x) > 0}|`.
    pub a0_support: usize,
    /// Active viable band volume `A_{tau_min}(p*)`.
    pub a_tau_min_star: usize,
    /// Baseline Softmax volume `A_{tau_min}(p_SM)`.
    pub a_tau_min_softmax: usize,
    /// High-certainty crystallization indicator `A_{0.50}(p*)`.
    pub a_tau_high_star: usize,
    /// Sub-threshold probability mass leaked by Softmax (`0.0 < p < tau_min`).
    pub softmax_tail_leak: f64,
    /// Exact analytical Capped-Tsallis bandpass entropy `bandpass_tsallis_entropy(p*)` (UI compat).
    pub k_band_star: f64,
    /// Expected evidence `sum_x p*(x) Q(x)`.
    pub expected_evidence_star: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PolicyResult {
    pub probs: Vec<f64>,
    pub mu: f64,
    pub nu: f64,
    pub expected_q: f64,
    pub objective_value: f64,
    pub kkt_max_residual: f64,
    pub sum_error: f64,
    pub support_size: usize,
    pub cliche_capped_count: usize,
}

/// Exact Shewchuk adaptive floating-point summation matching Python `math.fsum`.
pub(crate) fn fsum(values: &[f64]) -> f64 {
    let mut partials: Vec<f64> = Vec::with_capacity(8);
    for &val in values {
        let mut x = val;
        if !x.is_finite() {
            return x;
        }
        let mut i = 0usize;
        for j in 0..partials.len() {
            let mut y = partials[j];
            if x.abs() < y.abs() {
                std::mem::swap(&mut x, &mut y);
            }
            let hi = x + y;
            let lo = y - (hi - x);
            if lo != 0.0 {
                partials[i] = lo;
                i += 1;
            }
            x = hi;
        }
        partials.truncate(i);
        if x != 0.0 {
            partials.push(x);
        }
    }
    let mut sum = 0.0_f64;
    for &p in partials.iter().rev() {
        sum += p;
    }
    sum
}

pub(crate) fn validate_finite_vector(values: &[f64], name: &str) -> Result<(), String> {
    if values.is_empty() {
        return Err(format!("{name} must be non-empty"));
    }
    for (idx, &v) in values.iter().enumerate() {
        if !v.is_finite() {
            return Err(format!("{name}[{idx}] must be finite, got {v}"));
        }
    }
    Ok(())
}

pub fn normalize_probs(values: &[f64]) -> Result<Vec<f64>, String> {
    validate_finite_vector(values, "values")?;
    for (idx, &v) in values.iter().enumerate() {
        if v < 0.0 {
            return Err(format!("values[{idx}] must be non-negative, got {v}"));
        }
    }
    let total = fsum(values);
    if !total.is_finite() || total <= 0.0 {
        return Err("Total weight must be strictly positive".to_string());
    }
    Ok(values.iter().map(|&v| v / total).collect())
}

pub(crate) fn validate_simplex(probs: &[f64], normalize: bool) -> Result<Vec<f64>, String> {
    if normalize {
        return normalize_probs(probs);
    }
    validate_finite_vector(probs, "probs")?;
    for (idx, &v) in probs.iter().enumerate() {
        if v < 0.0 {
            return Err(format!("probs[{idx}] must be non-negative, got {v}"));
        }
    }
    let total = fsum(probs);
    if (total - 1.0).abs() > 1e-9 {
        return Err(format!("probs must sum to 1.0 within 1e-9, got {total}"));
    }
    Ok(probs.to_vec())
}

/// Strict superlevel-set cardinality `A_tau(p) = |{x in X : p(x) > tau}|`.
pub fn accessible_volume(probs: &[f64], tau: f64) -> usize {
    probs.iter().filter(|&&px| px > tau).count()
}

/// Checked superlevel-set cardinality `A_tau(p) = |{x in X : p(x) > tau}|`.
pub fn accessible_volume_checked(probs: &[f64], tau: f64, normalize: bool) -> Result<usize, String> {
    if !tau.is_finite() || tau < 0.0 {
        return Err(format!("tau must be finite and >= 0.0, got {tau}"));
    }
    let p = validate_simplex(probs, normalize)?;
    Ok(p.iter().filter(|&&v| v > tau).count())
}

/// Exact layer-cake area `int_0^1 A_tau(p) d_tau = sum_x p(x)` (equals `1.0` on the simplex).
pub fn enclosed_staircase_area(probs: &[f64]) -> f64 {
    let pos: Vec<f64> = probs.iter().copied().filter(|&px| px > 0.0).collect();
    fsum(&pos)
}

/// Numerically stabilized softmax over finite logits.
pub fn softmax_from_logits(logits: &[f64], temperature: f64) -> Result<Vec<f64>, String> {
    validate_finite_vector(logits, "logits")?;
    if !temperature.is_finite() || temperature <= 0.0 {
        return Err(format!("temperature must be finite and > 0, got {temperature}"));
    }
    let m = logits.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    let ex: Vec<f64> = logits.iter().map(|&x| ((x - m) / temperature).exp()).collect();
    let total = fsum(&ex);
    Ok(ex.into_iter().map(|e| e / total).collect())
}

pub(crate) fn count_from_sorted_z(
    z_sorted: &[f64],
    min_z: f64,
    ln_z: f64,
    pos_exp: usize,
    tau: f64,
) -> usize {
    let n = z_sorted.len();
    if tau == 0.0 {
        return pos_exp;
    }
    if tau >= 1.0 {
        return 0;
    }
    if min_z == 0.0 {
        return if tau >= (1.0 / (n as f64)) { 0 } else { n };
    }
    let thresh = ln_z + tau.ln();
    let idx = z_sorted.partition_point(|&v| v <= thresh);
    let count = n - idx;
    let markov_cap = ((1.0 / tau).ceil() as usize).saturating_sub(1);
    count.min(markov_cap)
}

/// Evaluate single `A_tau(softmax(logits))` in logit space.
pub fn a_tau_from_logits_scalar(logits: &[f64], tau: f64) -> Result<usize, String> {
    validate_finite_vector(logits, "logits")?;
    if !tau.is_finite() || tau < 0.0 {
        return Err(format!("tau must be finite and >= 0.0, got {tau}"));
    }
    let n = logits.len();
    let m = logits.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    let z: Vec<f64> = logits.iter().map(|&v| v - m).collect();
    let min_z = z.iter().copied().fold(f64::INFINITY, f64::min);
    let ex: Vec<f64> = z.iter().map(|&zx| zx.exp()).collect();
    let pos_exp = ex.iter().filter(|&&e| e > 0.0).count();
    let ln_z = fsum(&ex).ln();

    if tau == 0.0 {
        return Ok(pos_exp);
    }
    if tau >= 1.0 {
        return Ok(0);
    }
    if min_z == 0.0 {
        return Ok(if tau >= (1.0 / (n as f64)) { 0 } else { n });
    }
    let thresh = ln_z + tau.ln();
    let count = z.iter().filter(|&&zx| zx > thresh).count();
    let markov_cap = ((1.0 / tau).ceil() as usize).saturating_sub(1);
    Ok(count.min(markov_cap))
}

/// Evaluate `A_tau(softmax(logits))` across a slice of thresholds with zero extra `exp()` calls.
pub fn a_tau_from_logits(logits: &[f64], taus: &[f64]) -> Result<Vec<usize>, String> {
    validate_finite_vector(logits, "logits")?;
    for (idx, &t) in taus.iter().enumerate() {
        if !t.is_finite() || t < 0.0 {
            return Err(format!("taus[{idx}] must be finite and >= 0.0, got {t}"));
        }
    }
    let m = logits.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    let z: Vec<f64> = logits.iter().map(|&v| v - m).collect();
    let min_z = z.iter().copied().fold(f64::INFINITY, f64::min);
    let ex: Vec<f64> = z.iter().map(|&zx| zx.exp()).collect();
    let pos_exp = ex.iter().filter(|&&e| e > 0.0).count();
    let ln_z = fsum(&ex).ln();

    let mut z_sorted = z;
    z_sorted.sort_by(|a, b| a.total_cmp(b));
    Ok(taus
        .iter()
        .map(|&tau| count_from_sorted_z(&z_sorted, min_z, ln_z, pos_exp, tau))
        .collect())
}

fn layer_cake_functional<F>(probs: &[f64], phi: F, normalize: bool) -> Result<f64, String>
where
    F: Fn(f64) -> f64,
{
    let phi0 = phi(0.0);
    if !phi0.is_finite() || phi0.abs() > 1e-15 {
        return Err(format!("phi(0) must be 0 within 1e-15, got {phi0}"));
    }
    let mut t_sorted = validate_simplex(probs, normalize)?;
    t_sorted.sort_by(|a, b| a.total_cmp(b));
    let n = t_sorted.len();
    let mut total = 0.0_f64;
    let mut prev_t = 0.0_f64;
    let mut prev_phi = phi0;
    for (i, &curr_t) in t_sorted.iter().enumerate() {
        if curr_t > prev_t {
            let curr_phi = phi(curr_t);
            total += ((n - i) as f64) * (curr_phi - prev_phi);
            prev_t = curr_t;
            prev_phi = curr_phi;
        }
    }
    Ok(total)
}

/// Mesoscopic Bandpass Creativity Functional `K_band(p) = int_{tau_min}^{tau_max} A_tau(p) d(tau)`.
pub fn k_band(probs: &[f64], tau_min: f64, tau_max: f64, normalize: bool) -> Result<f64, String> {
    if !tau_min.is_finite() || !tau_max.is_finite() {
        return Err("tau_min and tau_max must be finite".to_string());
    }
    if !(0.0 < tau_min && tau_min < tau_max && tau_max <= 1.0) {
        return Err(format!(
            "Require 0 < tau_min < tau_max <= 1.0, got ({tau_min}, {tau_max})"
        ));
    }
    layer_cake_functional(
        probs,
        |u| (u.min(tau_max) - tau_min).max(0.0),
        normalize,
    )
}

/// Cancellation-free Capped-Tsallis bandpass entropy using `-u * expm1((alpha - 1) * ln(u)) / (alpha - 1)`.
pub fn bandpass_tsallis_entropy(
    probs: &[f64],
    alpha: f64,
    tau_max: f64,
    normalize: bool,
) -> Result<f64, String> {
    if !alpha.is_finite() || alpha <= 1.0 {
        return Err(format!("alpha must be finite and > 1.0, got {alpha}"));
    }
    if !tau_max.is_finite() || !(0.0 < tau_max && tau_max <= 1.0) {
        return Err(format!("tau_max must be finite in (0, 1], got {tau_max}"));
    }
    let am1 = alpha - 1.0;
    layer_cake_functional(
        probs,
        |u| {
            let cu = u.min(tau_max);
            if cu <= 0.0 {
                0.0
            } else {
                -cu * (am1 * cu.ln()).exp_m1() / am1
            }
        },
        normalize,
    )
}

/// Total strictly positive probability mass leaking below noise floor `tau_min`.
pub fn tail_leak(probs: &[f64], tau_min: f64, normalize: bool) -> Result<f64, String> {
    if !tau_min.is_finite() || tau_min < 0.0 {
        return Err(format!("tau_min must be finite and >= 0.0, got {tau_min}"));
    }
    let p = validate_simplex(probs, normalize)?;
    let leaked: Vec<f64> = p
        .into_iter()
        .filter(|&v| v > 0.0 && v < tau_min)
        .collect();
    Ok(fsum(&leaked))
}

fn water_fill(q_vec: &[f64], tau_max: f64) -> (Vec<f64>, f64) {
    let n = q_vec.len();
    let mut probs = vec![0.0_f64; n];
    let mut remaining = 1.0_f64;
    let mut idx_sorted: Vec<usize> = (0..n).collect();
    idx_sorted.sort_by(|&a, &b| q_vec[b].total_cmp(&q_vec[a]));

    let mut groups: Vec<(f64, Vec<usize>)> = Vec::new();
    for &idx in &idx_sorted {
        let val = q_vec[idx];
        match groups.last_mut() {
            Some((last_val, idxs)) if val >= *last_val => idxs.push(idx),
            _ => groups.push((val, vec![idx])),
        }
    }

    let mut water_level = q_vec[idx_sorted[n - 1]];
    for (val, idxs) in &groups {
        if remaining <= 0.0 {
            break;
        }
        let len_f = idxs.len() as f64;
        let cap = len_f * tau_max;
        if remaining >= cap - 1e-15 {
            let alloc = (remaining / len_f).min(tau_max);
            for &idx in idxs {
                probs[idx] = alloc;
            }
            remaining -= alloc * len_f;
            water_level = *val;
        } else {
            let alloc = remaining / len_f;
            for &idx in idxs {
                probs[idx] = alloc;
            }
            remaining = 0.0;
            water_level = *val;
            break;
        }
    }
    if remaining > 0.0 {
        'outer: for (_, idxs) in &groups {
            for &idx in idxs {
                let headroom = tau_max - probs[idx];
                if headroom > 0.0 {
                    let add = headroom.min(remaining);
                    probs[idx] += add;
                    remaining -= add;
                    if remaining <= 0.0 {
                        break 'outer;
                    }
                }
            }
        }
    }
    (probs, water_level)
}

fn compute_kkt_residual_shifted(
    qs: &[f64],
    probs: &[f64],
    nu: f64,
    alpha: f64,
    lam: f64,
    tau_max: f64,
) -> f64 {
    let am1 = alpha - 1.0;
    if lam <= 0.0 {
        let mut max_res = 0.0_f64;
        for (&q_s, &p_val) in qs.iter().zip(probs.iter()) {
            let gx = q_s - nu;
            let res = if p_val <= 0.0 {
                gx.max(0.0)
            } else if p_val >= tau_max - 1e-15 && tau_max < 1.0 + 1e-15 {
                (-gx).max(0.0)
            } else {
                gx.abs()
            };
            if res > max_res {
                max_res = res;
            }
        }
        return max_res;
    }

    let c = am1 / (alpha * lam);
    let ln_tau_max = tau_max.ln();
    let mut max_res = 0.0_f64;
    for (&q_s, &p_val) in qs.iter().zip(probs.iter()) {
        let res = if p_val <= 0.0 {
            let arg = c * (q_s - nu);
            if arg > -1.0 {
                let gx = q_s - (alpha * lam / am1) * arg - nu;
                gx.abs()
            } else {
                let gx = q_s - nu + (alpha * lam) / am1;
                gx.max(0.0)
            }
        } else if p_val >= tau_max - 1e-15 && tau_max < 1.0 + 1e-15 {
            let scale_t = (alpha * lam) * ((am1 * ln_tau_max).exp_m1() / am1);
            let gx = q_s - scale_t - nu;
            (-gx).max(0.0)
        } else {
            let scale_p = (alpha * lam) * ((am1 * p_val.ln()).exp_m1() / am1);
            let gx = q_s - scale_p - nu;
            gx.abs()
        };
        if res > max_res {
            max_res = res;
        }
    }
    max_res
}

/// Exact Capped-Tsallis Variational Optimal Policy `p*(x)` via shift-invariant dual bisection.
pub fn solve_capped_tsallis(
    q_vec: &[f64],
    alpha: f64,
    lam: f64,
    tau_max: f64,
) -> Result<PolicyResult, String> {
    validate_finite_vector(q_vec, "Q")?;
    let n = q_vec.len();
    if !alpha.is_finite() || alpha <= 1.0 {
        return Err(format!("alpha must be finite and > 1.0, got {alpha}"));
    }
    if !lam.is_finite() || lam < 0.0 {
        return Err(format!("lam must be finite and >= 0.0, got {lam}"));
    }
    if !tau_max.is_finite() || tau_max > 1.0 || tau_max * (n as f64) < 1.0 - 1e-12 {
        return Err(format!(
            "tau_max must satisfy 1/|X| <= tau_max <= 1.0 (|X|={n}), got {tau_max}"
        ));
    }

    let q_max = q_vec.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    let qs: Vec<f64> = q_vec.iter().map(|&q| q - q_max).collect();
    let q_min_shift = qs.iter().copied().fold(f64::INFINITY, f64::min);
    let am1 = alpha - 1.0;

    let finalize = |probs: Vec<f64>, mu: f64, nu: f64, eff_lam: f64| -> Result<PolicyResult, String> {
        let pq: Vec<f64> = probs.iter().zip(q_vec.iter()).map(|(&p, &q)| p * q).collect();
        let exp_q = fsum(&pq);
        let ent = bandpass_tsallis_entropy(&probs, alpha, tau_max, false)?;
        let obj = exp_q + eff_lam * ent;
        let kkt = compute_kkt_residual_shifted(&qs, &probs, nu, alpha, eff_lam, tau_max);
        let sum_error = (fsum(&probs) - 1.0).abs();
        let support_size = probs.iter().filter(|&&p| p > 0.0).count();
        let cliche_capped_count = probs.iter().filter(|&&p| p >= tau_max - 1e-12).count();
        Ok(PolicyResult {
            probs,
            mu,
            nu,
            expected_q: exp_q,
            objective_value: obj,
            kkt_max_residual: kkt,
            sum_error,
            support_size,
            cliche_capped_count,
        })
    };

    if tau_max * (n as f64) <= 1.0 + 1e-12 {
        let probs = vec![1.0 / (n as f64); n];
        let nu = q_min_shift;
        let mu = q_max + nu - if lam > 0.0 { alpha * lam / am1 } else { 0.0 };
        return finalize(probs, mu, nu, lam);
    }

    let c = if lam > 0.0 { am1 / (alpha * lam) } else { f64::INFINITY };
    if lam == 0.0 || !c.is_finite() {
        let (probs, mu) = water_fill(q_vec, tau_max);
        let nu = mu - q_max;
        return finalize(probs, mu, nu, 0.0);
    }

    let expm1_tmax = (am1 * tau_max.ln()).exp_m1();
    let mut nu_lo = q_min_shift - expm1_tmax / c - 1.0;
    let mut nu_hi = 1.0 / c + 1.0;

    let eval_shifted = |q_anchor: f64, s_offset: f64| -> Vec<f64> {
        let mut out = Vec::with_capacity(n);
        for &q_val in &qs {
            let arg = c * ((q_val - q_anchor) - s_offset);
            if arg <= -1.0 {
                out.push(0.0);
            } else if arg >= expm1_tmax {
                out.push(tau_max);
            } else {
                out.push(((arg.ln_1p() / am1).exp()).min(tau_max));
            }
        }
        out
    };

    let mut nu = 0.5 * (nu_lo + nu_hi);
    let mut probs = eval_shifted(0.0, nu);
    let mut converged_early = false;
    for _ in 0..128 {
        let mid = 0.5 * (nu_lo + nu_hi);
        let cand = eval_shifted(0.0, mid);
        let s_mid = fsum(&cand);
        if s_mid == 1.0 && cand.iter().all(|&px| px == 0.0 || px == tau_max) {
            nu = mid;
            probs = cand;
            converged_early = true;
            break;
        }
        if s_mid > 1.0 {
            nu_lo = mid;
        } else {
            nu_hi = mid;
        }
    }
    if !converged_early {
        nu = 0.5 * (nu_lo + nu_hi);
        probs = eval_shifted(0.0, nu);
    }

    let mut err = fsum(&probs) - 1.0;
    if err.abs() > 1e-13 {
        let interior: Vec<usize> = probs
            .iter()
            .enumerate()
            .filter_map(|(i, &p_val)| if p_val > 0.0 && p_val < tau_max { Some(i) } else { None })
            .collect();
        if !interior.is_empty() {
            let q_anchor = qs[interior[0]];
            let mut s_offset = nu - q_anchor;
            let int_min = interior.iter().map(|&i| qs[i]).fold(f64::INFINITY, f64::min);
            let int_max = interior.iter().map(|&i| qs[i]).fold(f64::NEG_INFINITY, f64::max);
            if int_max == int_min {
                let fixed_vals: Vec<f64> = probs
                    .iter()
                    .enumerate()
                    .filter(|(i, _)| !interior.contains(i))
                    .map(|(_, &p)| p)
                    .collect();
                let sum_fixed = fsum(&fixed_vals);
                let p_int = ((1.0 - sum_fixed) / (interior.len() as f64)).clamp(0.0, tau_max);
                for &idx in &interior {
                    probs[idx] = p_int;
                }
                if p_int > 0.0 {
                    s_offset = -(am1 * p_int.ln()).exp_m1() / c;
                    nu = q_anchor + s_offset;
                }
            } else {
                for _ in 0..20 {
                    err = fsum(&probs) - 1.0;
                    if err.abs() <= 1e-15 {
                        break;
                    }
                    let mut deriv = 0.0_f64;
                    for &p_val in &probs {
                        if p_val > 0.0 && p_val < tau_max {
                            deriv -= (1.0 / (alpha * lam)) * p_val.powf(2.0 - alpha);
                        }
                    }
                    if deriv == 0.0 {
                        break;
                    }
                    let step = -err / deriv;
                    let mut cand_probs = eval_shifted(q_anchor, s_offset + step);
                    let mut cand_err = fsum(&cand_probs) - 1.0;
                    let mut damp = 1.0_f64;
                    while cand_err.abs() > err.abs() && damp > 1e-6 {
                        damp *= 0.5;
                        cand_probs = eval_shifted(q_anchor, s_offset + damp * step);
                        cand_err = fsum(&cand_probs) - 1.0;
                    }
                    s_offset += damp * step;
                    probs = cand_probs;
                }
                nu = q_anchor + s_offset;
            }
        }
    }

    err = fsum(&probs) - 1.0;
    if err.abs() > 1e-13 {
        let interior: Vec<usize> = probs
            .iter()
            .enumerate()
            .filter_map(|(i, &p_val)| if p_val > 0.0 && p_val < tau_max { Some(i) } else { None })
            .collect();
        if !interior.is_empty() {
            let mut rem = -err;
            let mut active = interior.clone();
            for _ in 0..interior.len() {
                if rem.abs() <= 1e-15 || active.is_empty() {
                    break;
                }
                let mut weights: Vec<f64> = active
                    .iter()
                    .map(|&idx| probs[idx].powf(2.0 - alpha))
                    .collect();
                let mut w_sum = fsum(&weights);
                if !w_sum.is_finite() || w_sum <= 0.0 {
                    w_sum = active.len() as f64;
                    weights = vec![1.0; active.len()];
                }
                let mut next_active = Vec::new();
                for (&idx, &w_i) in active.iter().zip(weights.iter()) {
                    let cand = probs[idx] + rem * (w_i / w_sum);
                    if cand < 0.0 {
                        probs[idx] = 0.0;
                    } else if cand > tau_max {
                        probs[idx] = tau_max;
                    } else {
                        probs[idx] = cand;
                        next_active.push(idx);
                    }
                }
                rem = 1.0 - fsum(&probs);
                active = next_active;
            }
        } else {
            for _ in 0..n {
                err = fsum(&probs) - 1.0;
                if err.abs() <= 1e-12 {
                    break;
                }
                if err < 0.0 {
                    let free_cands: Vec<usize> = probs
                        .iter()
                        .enumerate()
                        .filter_map(|(i, &p)| if p < tau_max { Some(i) } else { None })
                        .collect();
                    if free_cands.is_empty() {
                        break;
                    }
                    let best_q = free_cands
                        .iter()
                        .map(|&i| qs[i])
                        .fold(f64::NEG_INFINITY, f64::max);
                    let tier: Vec<usize> = free_cands
                        .into_iter()
                        .filter(|&i| qs[i] == best_q)
                        .collect();
                    let others: Vec<f64> = probs
                        .iter()
                        .enumerate()
                        .filter(|(i, _)| !tier.contains(i))
                        .map(|(_, &p)| p)
                        .collect();
                    let sum_other = fsum(&others);
                    let p_tier = ((1.0 - sum_other) / (tier.len() as f64)).clamp(0.0, tau_max);
                    for &idx in &tier {
                        probs[idx] = p_tier;
                    }
                    if p_tier > 0.0 && p_tier < tau_max {
                        nu = best_q - (am1 * p_tier.ln()).exp_m1() / c;
                    }
                } else {
                    let cap_cands: Vec<usize> = probs
                        .iter()
                        .enumerate()
                        .filter_map(|(i, &p)| if p > 0.0 { Some(i) } else { None })
                        .collect();
                    if cap_cands.is_empty() {
                        break;
                    }
                    let worst_q = cap_cands
                        .iter()
                        .map(|&i| qs[i])
                        .fold(f64::INFINITY, f64::min);
                    let tier: Vec<usize> = cap_cands
                        .into_iter()
                        .filter(|&i| qs[i] == worst_q)
                        .collect();
                    let others: Vec<f64> = probs
                        .iter()
                        .enumerate()
                        .filter(|(i, _)| !tier.contains(i))
                        .map(|(_, &p)| p)
                        .collect();
                    let sum_other = fsum(&others);
                    let p_tier = ((1.0 - sum_other) / (tier.len() as f64)).clamp(0.0, tau_max);
                    for &idx in &tier {
                        probs[idx] = p_tier;
                    }
                    if p_tier > 0.0 && p_tier < tau_max {
                        nu = worst_q - (am1 * p_tier.ln()).exp_m1() / c;
                    }
                }
            }
        }
    }

    let mu = q_max + nu - alpha * lam / am1;
    finalize(probs, mu, nu, lam)
}

/// Legacy UI wrapper around `solve_capped_tsallis` and `softmax_from_logits`.
pub fn solve_bandpass_kkt(logits_desc: &[f64], params: &BandpassParams) -> BandpassSolution {
    let empty_sol = || BandpassSolution {
        p_star: vec![],
        p_softmax: vec![],
        mu_star: 0.0,
        safe_tau_max: 1.0,
        tau_min: 0.02,
        a0_support: 0,
        a_tau_min_star: 0,
        a_tau_min_softmax: 0,
        a_tau_high_star: 0,
        softmax_tail_leak: 0.0,
        k_band_star: 0.0,
        expected_evidence_star: 0.0,
    };

    let n = logits_desc.len();
    if n == 0 || logits_desc.iter().any(|v| !v.is_finite()) {
        return empty_sol();
    }

    let alpha = if params.alpha.is_finite() && params.alpha > 1.0 {
        params.alpha
    } else {
        1.0 + 1e-12
    };
    let lambda = if params.lambda.is_finite() {
        params.lambda.max(0.0)
    } else {
        0.0
    };
    let safe_tau_max = if params.tau_max.is_finite() {
        params.tau_max.clamp(1.0 / (n as f64), 1.0)
    } else {
        1.0
    };
    let tau_min_rho = if params.tau_min_rho.is_finite() {
        params.tau_min_rho.max(0.0)
    } else {
        0.08
    };

    let p_softmax = match softmax_from_logits(logits_desc, 1.0) {
        Ok(v) => v,
        Err(_) => return empty_sol(),
    };
    let policy = match solve_capped_tsallis(logits_desc, alpha, lambda, safe_tau_max) {
        Ok(p) => p,
        Err(_) => return empty_sol(),
    };

    let p_max_star = policy.probs.iter().copied().fold(0.0_f64, f64::max);
    let tau_min = (tau_min_rho * p_max_star).max(0.015);

    let a0_support = accessible_volume(&policy.probs, 0.0);
    let a_tau_min_star = accessible_volume(&policy.probs, tau_min);
    let a_tau_min_softmax = accessible_volume(&p_softmax, tau_min);
    let a_tau_high_star = accessible_volume(&policy.probs, 0.50);

    let softmax_tail_leak = tail_leak(&p_softmax, tau_min, false).unwrap_or(0.0);
    let k_band_star =
        bandpass_tsallis_entropy(&policy.probs, alpha, safe_tau_max, false).unwrap_or(0.0);

    BandpassSolution {
        p_star: policy.probs,
        p_softmax,
        mu_star: policy.mu,
        safe_tau_max,
        tau_min,
        a0_support,
        a_tau_min_star,
        a_tau_min_softmax,
        a_tau_high_star,
        softmax_tail_leak,
        k_band_star,
        expected_evidence_star: policy.expected_q,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_kkt_simplex_and_bandpass_cap() {
        let q: Vec<f64> = (1..=12).map(|k| 4.5 - 1.15 * (k as f64).ln()).collect();
        let params = BandpassParams {
            alpha: 2.0,
            lambda: 0.80,
            tau_max: 0.25,
            tau_min_rho: 0.05,
        };
        let sol = solve_bandpass_kkt(&q, &params);
        let sum: f64 = enclosed_staircase_area(&sol.p_star);
        assert!((sum - 1.0).abs() < 1e-12, "Simplex normalization failed: {sum}");
        for &p in &sol.p_star {
            assert!(p <= 0.25 + 1e-12, "Violated anti-cliche cap tau_max: {p}");
        }
        assert_eq!(sol.a0_support, 5, "Expected exact sparse support");
        let tau = 0.12;
        let a_tau = accessible_volume(&sol.p_star, tau);
        let markov_bound = (1.0 / tau).ceil() as usize - 1;
        assert!(a_tau <= markov_bound);
    }

    #[test]
    fn test_alpha_near_one_and_shannon_limit() {
        let q = vec![4.0, 3.2, 2.5, 1.8, 0.5, -1.0];
        let alpha = 1.0 + 1e-12;
        let tau_max = 0.4;
        let res = solve_capped_tsallis(&q, alpha, 0.5, tau_max).unwrap();
        assert!(res.sum_error < 1e-13);
        assert!(res.kkt_max_residual < 1e-12);
        let ent = bandpass_tsallis_entropy(&res.probs, alpha, tau_max, false).unwrap();
        let shannon_capped: f64 = res
            .probs
            .iter()
            .filter(|&&p| p > 0.0)
            .map(|&p| {
                let u = p.min(tau_max);
                -u * u.ln()
            })
            .sum();
        assert!((ent - shannon_capped).abs() < 1e-10);
    }

    #[test]
    fn test_zero_lambda_and_small_lambda_and_boundary_tau_max() {
        let q = vec![5.0, 5.0, 3.0, 1.0];
        let wf = solve_capped_tsallis(&q, 1.75, 0.0, 0.35).unwrap();
        assert!((wf.probs[0] - 0.35).abs() < 1e-14);
        assert!((wf.probs[1] - 0.35).abs() < 1e-14);
        assert!((wf.probs[2] - 0.30).abs() < 1e-14);
        assert_eq!(wf.probs[3], 0.0);
        assert!(wf.kkt_max_residual < 1e-12);

        let tiny_lam = solve_capped_tsallis(&q, 1.75, 1e-9, 0.35).unwrap();
        assert!(tiny_lam.sum_error < 1e-13);
        assert!(tiny_lam.kkt_max_residual < 1e-12);

        let exact_uniform = solve_capped_tsallis(&q, 2.0, 0.5, 0.25).unwrap();
        for &p in &exact_uniform.probs {
            assert!((p - 0.25).abs() < 1e-14);
        }
    }

    #[test]
    fn test_a_tau_from_logits_and_k_band_and_tail_leak() {
        let logits = vec![1000.0, 999.2, 998.0, 995.0, 990.0];
        let sm = softmax_from_logits(&logits, 1.0).unwrap();
        let taus = vec![0.0, 0.01, 0.05, 0.2, 0.5, 1.0];
        let from_logits = a_tau_from_logits(&logits, &taus).unwrap();
        for (&t, &cnt) in taus.iter().zip(from_logits.iter()) {
            assert_eq!(cnt, accessible_volume(&sm, t));
        }

        let probs = vec![0.4, 0.3, 0.2, 0.09, 0.01];
        let kb = k_band(&probs, 0.05, 0.30, false).unwrap();
        // (0.3-0.05) + (0.3-0.05) + (0.2-0.05) + (0.09-0.05) + 0 = 0.25 + 0.25 + 0.15 + 0.04 = 0.69
        assert!((kb - 0.69).abs() < 1e-14);
        let leak = tail_leak(&probs, 0.05, false).unwrap();
        assert!((leak - 0.01).abs() < 1e-14);
    }

    #[test]
    fn test_validation_rejects_empty_and_non_finite() {
        assert!(solve_capped_tsallis(&[], 2.0, 0.5, 0.5).is_err());
        assert!(solve_capped_tsallis(&[1.0, f64::NAN], 2.0, 0.5, 0.5).is_err());
        assert!(softmax_from_logits(&[f64::INFINITY, 1.0], 1.0).is_err());
        assert!(k_band(&[0.5, 0.5], 0.0, 0.5, false).is_err());
        assert!(bandpass_tsallis_entropy(&[0.5, 0.5], 1.0, 0.5, false).is_err());
    }
}
