//! YIN Fundamental Frequency (`F0`) Estimator (de Cheveigne & Kawahara, 2002)
//! and Inter-Onset Prosodic Entropy `H_meter(t)` for live spoken poetry.

use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ProsodyFrameReport {
    pub f0_hz: Option<f64>,
    pub clarity: f64,
    pub rms_energy: f64,
    pub prosodic_entropy_bits: f64,
    pub prosodic_lock: f64,
    pub vocal_texture_phi: f64,
}

/// Estimates fundamental frequency `F0` (Hz) and voicing clarity `[0, 1]` via YIN CMNDF
/// with strict-convexity parabolic lag interpolation and non-finite/boundary guards.
pub fn detect_pitch_yin(
    samples: &[f32],
    sample_rate: f64,
    min_freq_hz: f64,
    max_freq_hz: f64,
    threshold: f64,
) -> (Option<f64>, f64, f64) {
    let n = samples.len();
    if n < 64
        || !sample_rate.is_finite()
        || sample_rate <= 0.0
        || !min_freq_hz.is_finite()
        || !max_freq_hz.is_finite()
        || min_freq_hz <= 0.0
        || min_freq_hz >= max_freq_hz
        || !threshold.is_finite()
        || threshold <= 0.0
        || threshold >= 1.0
    {
        return (None, 0.0, 0.0);
    }

    let mut sum_sq = 0.0_f64;
    for &s in samples {
        if !s.is_finite() {
            return (None, 0.0, 0.0);
        }
        let sf = s as f64;
        sum_sq += sf * sf;
    }
    let rms = (sum_sq / (n as f64)).sqrt();
    if !rms.is_finite() || rms < 0.008 {
        return (None, 0.0, if rms.is_finite() { rms } else { 0.0 });
    }

    let tau_min = ((sample_rate / max_freq_hz).floor() as usize).max(2);
    let tau_max = ((sample_rate / min_freq_hz).ceil() as usize).min(n / 2);
    if tau_min >= tau_max {
        return (None, 0.0, rms);
    }

    let mut diff = vec![0.0_f64; tau_max + 1];
    let window = n - tau_max;
    for tau in 1..=tau_max {
        let mut acc = 0.0_f64;
        for j in 0..window {
            let delta = (samples[j] as f64) - (samples[j + tau] as f64);
            acc += delta * delta;
        }
        diff[tau] = acc;
    }

    // Cumulative Mean Normalized Difference Function d'(tau)
    let mut cmndf = vec![1.0_f64; tau_max + 1];
    let mut running_sum = 0.0_f64;
    for tau in 1..=tau_max {
        running_sum += diff[tau];
        if running_sum > 1e-15 {
            cmndf[tau] = diff[tau] * (tau as f64) / running_sum;
        }
    }

    // Absolute threshold search for first local minimum
    let mut best_tau: Option<usize> = None;
    let mut tau = tau_min;
    while tau < tau_max {
        if cmndf[tau] < threshold {
            while tau + 1 < tau_max && cmndf[tau + 1] < cmndf[tau] {
                tau += 1;
            }
            best_tau = Some(tau);
            break;
        }
        tau += 1;
    }

    let chosen_tau = match best_tau {
        Some(t) => t,
        None => {
            // Global minimum fallback if voiced clarity is moderate
            let mut min_idx = tau_min;
            for t in (tau_min + 1)..=tau_max {
                if cmndf[t] < cmndf[min_idx] {
                    min_idx = t;
                }
            }
            if cmndf[min_idx] < 0.38 {
                min_idx
            } else {
                return (None, (1.0 - cmndf[min_idx]).clamp(0.0, 1.0), rms);
            }
        }
    };

    // Parabolic interpolation around chosen_tau with strict-convexity & [-0.5, 0.5] clamp
    let refined_tau = if chosen_tau > 1 && chosen_tau < tau_max {
        let s0 = cmndf[chosen_tau - 1];
        let s1 = cmndf[chosen_tau];
        let s2 = cmndf[chosen_tau + 1];
        let curvature = s0 + s2 - 2.0 * s1;
        if curvature > 1e-12 {
            let delta = ((s0 - s2) / (2.0 * curvature)).clamp(-0.5, 0.5);
            ((chosen_tau as f64) + delta).max(1.0)
        } else {
            chosen_tau as f64
        }
    } else {
        chosen_tau as f64
    };

    let clarity = (1.0 - cmndf[chosen_tau]).clamp(0.0, 1.0);
    let freq = sample_rate / refined_tau;
    if !freq.is_finite() || freq < min_freq_hz * 0.98 || freq > max_freq_hz * 1.02 {
        return (None, clarity, rms);
    }
    (Some(freq), clarity, rms)
}

/// Computes discrete Shannon prosodic entropy `H_meter` (bits) over inter-onset intervals (ms).
pub fn compute_prosodic_entropy(intervals_ms: &[f64], lambda_meter: f64) -> (f64, f64) {
    let lam = if lambda_meter.is_finite() {
        lambda_meter.max(0.0)
    } else {
        0.0
    };
    let valid: Vec<f64> = intervals_ms
        .iter()
        .copied()
        .filter(|&dt| dt.is_finite() && (120.0..=2600.0).contains(&dt))
        .collect();
    if valid.len() < 2 {
        let lock = (-lam * 0.22).exp().clamp(0.22, 0.99);
        return (0.22, lock);
    }

    let mean = valid.iter().sum::<f64>() / (valid.len() as f64);
    // 4 syncopation deviation bins: [0..10%), [10..22%), [22..38%), [38%+)
    let mut bins = [0usize; 4];
    for &dt in &valid {
        let rel_dev = ((dt - mean).abs()) / mean.max(1.0);
        let idx = if rel_dev < 0.10 {
            0
        } else if rel_dev < 0.22 {
            1
        } else if rel_dev < 0.38 {
            2
        } else {
            3
        };
        bins[idx] += 1;
    }

    let total = valid.len() as f64;
    let mut h_bits = 0.0_f64;
    for &count in &bins {
        if count > 0 {
            let p = (count as f64) / total;
            h_bits -= p * p.log2();
        }
    }
    let lock = (-lam * h_bits).exp().clamp(0.22, 0.99);
    (h_bits, lock)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::f64::consts::PI;

    #[test]
    fn test_yin_220hz_pure_tone() {
        let fs = 44100.0;
        let target = 220.0;
        let samples: Vec<f32> = (0..2048)
            .map(|i| (0.5 * (2.0 * PI * target * (i as f64) / fs).sin()) as f32)
            .collect();
        let (f0, clarity, rms) = detect_pitch_yin(&samples, fs, 70.0, 520.0, 0.15);
        let f0_val = f0.expect("Should detect 220Hz");
        assert!((f0_val - target).abs() < 0.25, "F0 drift: {f0_val}");
        assert!(clarity > 0.95);
        assert!(rms > 0.3);
    }

    #[test]
    fn test_yin_nan_inf_silence_dc_and_short_buffer() {
        let mut with_nan = vec![0.3_f32; 512];
        with_nan[100] = f32::NAN;
        assert_eq!(detect_pitch_yin(&with_nan, 44100.0, 70.0, 520.0, 0.15), (None, 0.0, 0.0));

        let mut with_inf = vec![0.3_f32; 512];
        with_inf[10] = f32::INFINITY;
        assert_eq!(detect_pitch_yin(&with_inf, 44100.0, 70.0, 520.0, 0.15), (None, 0.0, 0.0));

        let silence = vec![0.001_f32; 1024];
        let (f0_s, cl_s, rms_s) = detect_pitch_yin(&silence, 44100.0, 70.0, 520.0, 0.15);
        assert!(f0_s.is_none());
        assert_eq!(cl_s, 0.0);
        assert!(rms_s < 0.008);

        let dc = vec![0.5_f32; 1024];
        let (f0_dc, cl_dc, rms_dc) = detect_pitch_yin(&dc, 44100.0, 70.0, 520.0, 0.15);
        assert!(f0_dc.is_none());
        assert_eq!(cl_dc, 0.0);
        assert!((rms_dc - 0.5).abs() < 1e-6);

        let short = vec![0.4_f32; 32];
        assert_eq!(detect_pitch_yin(&short, 44100.0, 70.0, 520.0, 0.15), (None, 0.0, 0.0));

        let short_band = vec![0.4_f32; 128];
        let (f0_sb, _, _) = detect_pitch_yin(&short_band, 44100.0, 70.0, 520.0, 0.15);
        assert!(f0_sb.is_none());
    }

    #[test]
    fn test_yin_invalid_params_and_out_of_band() {
        let samples = vec![0.5_f32; 1024];
        assert_eq!(detect_pitch_yin(&samples, 0.0, 70.0, 520.0, 0.15), (None, 0.0, 0.0));
        assert_eq!(detect_pitch_yin(&samples, f64::NAN, 70.0, 520.0, 0.15), (None, 0.0, 0.0));
        assert_eq!(detect_pitch_yin(&samples, 44100.0, 520.0, 70.0, 0.15), (None, 0.0, 0.0));
        assert_eq!(detect_pitch_yin(&samples, 44100.0, 70.0, 520.0, 1.0), (None, 0.0, 0.0));

        // 1500 Hz tone outside [70, 520] should be rejected or subharmonic-checked within bounds
        let fs = 44100.0;
        let high_tone: Vec<f32> = (0..2048)
            .map(|i| (0.5 * (2.0 * PI * 1500.0 * (i as f64) / fs).sin()) as f32)
            .collect();
        let (f0, _, _) = detect_pitch_yin(&high_tone, fs, 70.0, 520.0, 0.15);
        if let Some(hz) = f0 {
            assert!(hz >= 70.0 * 0.98 && hz <= 520.0 * 1.02);
        }
    }

    #[test]
    fn test_prosodic_entropy_edge_cases() {
        let (h0, l0) = compute_prosodic_entropy(&[f64::NAN, 50.0, 4000.0, 500.0], 0.55);
        assert!((h0 - 0.22).abs() < 1e-12);
        assert!((l0 - (-0.55 * 0.22_f64).exp().clamp(0.22, 0.99)).abs() < 1e-12);

        let (h_steady, l_steady) = compute_prosodic_entropy(&[500.0, 500.0, 505.0, 495.0], 0.55);
        assert_eq!(h_steady, 0.0);
        assert!((l_steady - 0.99).abs() < 1e-12);

        let (h_nan_lam, l_nan_lam) = compute_prosodic_entropy(&[500.0], f64::NAN);
        assert!((h_nan_lam - 0.22).abs() < 1e-12);
        assert!((l_nan_lam - 0.99).abs() < 1e-12);
    }
}
