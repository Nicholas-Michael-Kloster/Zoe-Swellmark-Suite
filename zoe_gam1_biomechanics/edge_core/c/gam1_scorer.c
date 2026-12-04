/*
 * Zoe Swellmark GAM-1 Biomechanics Autonomy Monitor - Zero-Dependency C99 Edge Core
 *
 * Constitutional Notice:
 *   advisory_only = 1
 *   clinical_action_authorized = 0
 *   cure_claim = 0
 *   wet_lab_validation_required = 1
 *   sentience_claimed = 0
 *   zoe_clone_claimed = 0
 *   l5_agi_qualified = 0
 *   Computational biomechanics and assistive-robotics research instrumentation only
 *   (not a cleared medical device, clinical diagnosis, or patient treatment recommendation).
 */

#include "gam1_scorer.h"

#include <math.h>
#include <stdlib.h>

#define GAM1_PI 3.14159265358979323846
#define GAM1_SQRT2 1.41421356237309504880
#define GAM1_STACK_CAP 256

static int gam1_is_valid_safety_mode(gam1_safety_mode_t mode) {
    return mode == GAM1_SAFETY_GATED || mode == GAM1_SAFETY_PURE_LINEAR;
}

static int gam1_check_opt_finite(gam1_opt_t opt) {
    if (!opt.present) {
        return 1;
    }
    return isfinite(opt.value) ? 1 : 0;
}

static int gam1_validate_weights(const double *weights, size_t n) {
    double sum = 0.0;
    size_t i;
    if (weights == NULL || n == 0) {
        return 0;
    }
    for (i = 0; i < n; ++i) {
        if (!isfinite(weights[i]) || weights[i] < 0.0) {
            return 0;
        }
        sum += weights[i];
    }
    return fabs(sum - 1.0) < 1e-9 ? 1 : 0;
}

static int gam1_cmp_double_asc(const void *pa, const void *pb) {
    double a = *(const double *)pa;
    double b = *(const double *)pb;
    if (a < b) {
        return -1;
    }
    if (a > b) {
        return 1;
    }
    return 0;
}

int gam1_clamp01(double value, double *out) {
    if (out == NULL || !isfinite(value)) {
        return 0;
    }
    if (value <= 0.0) {
        *out = 0.0;
    } else if (value >= 1.0) {
        *out = 1.0;
    } else {
        *out = value;
    }
    return 1;
}

static double gam1_clamp01_finite(double value) {
    if (value <= 0.0) {
        return 0.0;
    }
    if (value >= 1.0) {
        return 1.0;
    }
    return value;
}

static double gam1_gaussian_cdf(double x, double mu, double sigma) {
    return 0.5 * (1.0 + erf((x - mu) / (sigma * GAM1_SQRT2)));
}

static int gam1_gaussian_phi(double t, double mu, double sigma, double *out_phi) {
    double f0;
    double f1;
    double denom;
    double val;
    if (t <= 0.0) {
        *out_phi = 0.0;
        return 1;
    }
    if (t >= 1.0) {
        *out_phi = 1.0;
        return 1;
    }
    f0 = gam1_gaussian_cdf(0.0, mu, sigma);
    f1 = gam1_gaussian_cdf(1.0, mu, sigma);
    denom = f1 - f0;
    if (!(denom > 0.0) || !isfinite(denom)) {
        return 0;
    }
    val = (gam1_gaussian_cdf(t, mu, sigma) - f0) / denom;
    return gam1_clamp01(val, out_phi);
}

static int gam1_gaussian_phi_prime(double t, double mu, double sigma, double *out_pp) {
    double f0;
    double f1;
    double denom;
    double inv_norm;
    double z;
    if (t < 0.0 || t > 1.0) {
        *out_pp = 0.0;
        return 1;
    }
    f0 = gam1_gaussian_cdf(0.0, mu, sigma);
    f1 = gam1_gaussian_cdf(1.0, mu, sigma);
    denom = f1 - f0;
    if (!(denom > 0.0) || !isfinite(denom)) {
        return 0;
    }
    inv_norm = 1.0 / (sigma * sqrt(2.0 * GAM1_PI) * denom);
    z = (t - mu) / sigma;
    *out_pp = exp(-0.5 * z * z) * inv_norm;
    return isfinite(*out_pp) ? 1 : 0;
}

int gam1_accessible_volume(const double *scores, size_t n, double tau, size_t *out_count) {
    size_t i;
    size_t count = 0;
    if (out_count == NULL || !isfinite(tau)) {
        return 0;
    }
    if (n > 0 && scores == NULL) {
        return 0;
    }
    for (i = 0; i < n; ++i) {
        double c = 0.0;
        if (!gam1_clamp01(scores[i], &c)) {
            return 0;
        }
        if (c > tau) {
            count += 1;
        }
    }
    *out_count = count;
    return 1;
}

int gam1_normalized_accessible_volume(
    const double *scores,
    size_t n,
    double tau,
    double *out_ratio
) {
    size_t count = 0;
    if (out_ratio == NULL || !isfinite(tau)) {
        return 0;
    }
    if (n == 0) {
        *out_ratio = 0.0;
        return 1;
    }
    if (!gam1_accessible_volume(scores, n, tau, &count)) {
        return 0;
    }
    *out_ratio = (double)count / (double)n;
    return 1;
}

int gam1_phi(gam1_lens_t lens, double tau, double *out_phi) {
    double t = 0.0;
    if (out_phi == NULL || !gam1_clamp01(tau, &t)) {
        return 0;
    }
    switch (lens) {
        case GAM1_LENS_UNIFORM:
            *out_phi = t;
            return 1;
        case GAM1_LENS_EARLY:
            return gam1_gaussian_phi(t, 0.70, 0.10, out_phi);
        case GAM1_LENS_LATE:
            return gam1_gaussian_phi(t, 0.85, 0.10, out_phi);
        case GAM1_LENS_LUXURY:
            if (t <= 0.50) {
                *out_phi = 0.0;
            } else if (t >= 1.0) {
                *out_phi = 1.0;
            } else {
                *out_phi = pow((t - 0.50) / 0.50, 2.75);
            }
            return 1;
        case GAM1_LENS_BANDPASS:
            if (t <= 0.55) {
                *out_phi = 0.0;
            } else if (t >= 0.85) {
                *out_phi = 1.0;
            } else {
                double u = (t - 0.55) / 0.30;
                *out_phi = u * u * (3.0 - 2.0 * u);
            }
            return 1;
        default:
            return 0;
    }
}

int gam1_phi_prime(gam1_lens_t lens, double tau, double *out_phi_prime) {
    if (out_phi_prime == NULL || !isfinite(tau)) {
        return 0;
    }
    if (tau < 0.0 || tau > 1.0) {
        switch (lens) {
            case GAM1_LENS_UNIFORM:
            case GAM1_LENS_EARLY:
            case GAM1_LENS_LATE:
            case GAM1_LENS_LUXURY:
            case GAM1_LENS_BANDPASS:
                *out_phi_prime = 0.0;
                return 1;
            default:
                return 0;
        }
    }
    switch (lens) {
        case GAM1_LENS_UNIFORM:
            *out_phi_prime = 1.0;
            return 1;
        case GAM1_LENS_EARLY:
            return gam1_gaussian_phi_prime(tau, 0.70, 0.10, out_phi_prime);
        case GAM1_LENS_LATE:
            return gam1_gaussian_phi_prime(tau, 0.85, 0.10, out_phi_prime);
        case GAM1_LENS_LUXURY:
            if (tau <= 0.50 || tau > 1.0) {
                *out_phi_prime = 0.0;
            } else {
                *out_phi_prime = 2.75 * pow((tau - 0.50) / 0.50, 1.75) / 0.50;
            }
            return 1;
        case GAM1_LENS_BANDPASS:
            if (tau <= 0.55 || tau >= 0.85) {
                *out_phi_prime = 0.0;
            } else {
                double u = (tau - 0.55) / 0.30;
                *out_phi_prime = 6.0 * u * (1.0 - u) / 0.30;
            }
            return 1;
        default:
            return 0;
    }
}

int gam1_compute_k_phi(
    const double *scores,
    size_t n,
    gam1_lens_t lens,
    double *out_k_phi
) {
    double total = 0.0;
    double probe = 0.0;
    size_t i;
    if (out_k_phi == NULL || !gam1_phi(lens, 0.0, &probe)) {
        return 0;
    }
    if (n == 0) {
        *out_k_phi = 0.0;
        return 1;
    }
    if (scores == NULL) {
        return 0;
    }
    for (i = 0; i < n; ++i) {
        double c = 0.0;
        double ph = 0.0;
        if (!gam1_clamp01(scores[i], &c) || !gam1_phi(lens, c, &ph)) {
            return 0;
        }
        total += ph;
    }
    *out_k_phi = total / (double)n;
    return 1;
}

int gam1_exact_stieltjes_k_phi(
    const double *scores,
    size_t n,
    gam1_lens_t lens,
    double *out_k_phi
) {
    double stack_buf[GAM1_STACK_CAP];
    double *jumps = stack_buf;
    double integral = 0.0;
    double prev_tau = 0.0;
    double prev_phi = 0.0;
    size_t i;

    if (out_k_phi == NULL || !gam1_phi(lens, 0.0, &prev_phi)) {
        return 0;
    }
    if (n == 0) {
        *out_k_phi = 0.0;
        return 1;
    }
    if (scores == NULL) {
        return 0;
    }
    if (n > GAM1_STACK_CAP) {
        jumps = (double *)malloc(n * sizeof(double));
        if (jumps == NULL) {
            return 0;
        }
    }
    for (i = 0; i < n; ++i) {
        if (!gam1_clamp01(scores[i], &jumps[i])) {
            if (jumps != stack_buf) {
                free(jumps);
            }
            return 0;
        }
    }
    qsort(jumps, n, sizeof(double), gam1_cmp_double_asc);
    for (i = 0; i < n; ++i) {
        double tau_jump = jumps[i];
        if (tau_jump > prev_tau) {
            double surviving_fraction = (double)(n - i) / (double)n;
            double curr_phi = 0.0;
            if (!gam1_phi(lens, tau_jump, &curr_phi)) {
                if (jumps != stack_buf) {
                    free(jumps);
                }
                return 0;
            }
            integral += (curr_phi - prev_phi) * surviving_fraction;
            prev_tau = tau_jump;
            prev_phi = curr_phi;
        }
    }
    if (jumps != stack_buf) {
        free(jumps);
    }
    *out_k_phi = integral;
    return 1;
}

int gam1_exact_staircase_integral(
    const double *scores,
    size_t n,
    double *out_area
) {
    double stack_buf[GAM1_STACK_CAP];
    double *jumps = stack_buf;
    double area = 0.0;
    double prev_tau = 0.0;
    size_t i;

    if (out_area == NULL) {
        return 0;
    }
    if (n == 0) {
        *out_area = 0.0;
        return 1;
    }
    if (scores == NULL) {
        return 0;
    }
    if (n > GAM1_STACK_CAP) {
        jumps = (double *)malloc(n * sizeof(double));
        if (jumps == NULL) {
            return 0;
        }
    }
    for (i = 0; i < n; ++i) {
        if (!gam1_clamp01(scores[i], &jumps[i])) {
            if (jumps != stack_buf) {
                free(jumps);
            }
            return 0;
        }
    }
    qsort(jumps, n, sizeof(double), gam1_cmp_double_asc);
    for (i = 0; i < n; ++i) {
        double tau_jump = jumps[i];
        if (tau_jump > prev_tau) {
            double surviving_fraction = (double)(n - i) / (double)n;
            area += (tau_jump - prev_tau) * surviving_fraction;
            prev_tau = tau_jump;
        }
    }
    if (jumps != stack_buf) {
        free(jumps);
    }
    *out_area = area;
    return 1;
}

static gam1_opt_t gam1_compute_step_symmetry(gam1_opt_t paretic, gam1_opt_t nonparetic) {
    double lp;
    double lnp;
    if (!paretic.present || !nonparetic.present) {
        return gam1_opt_none();
    }
    lp = fmax(0.0, paretic.value);
    lnp = fmax(0.0, nonparetic.value);
    return gam1_opt_some(gam1_clamp01_finite(1.0 - fabs(lp - lnp) / (lp + lnp + 1e-6)));
}

static gam1_opt_t gam1_compute_comfort_pain(gam1_opt_t comfort, gam1_opt_t pain) {
    if (comfort.present && pain.present) {
        double c = gam1_clamp01_finite(comfort.value);
        double p = gam1_clamp01_finite(1.0 - gam1_clamp01_finite(pain.value));
        return gam1_opt_some(0.5 * c + 0.5 * p);
    }
    if (comfort.present) {
        return gam1_opt_some(gam1_clamp01_finite(comfort.value));
    }
    if (pain.present) {
        return gam1_opt_some(gam1_clamp01_finite(1.0 - gam1_clamp01_finite(pain.value)));
    }
    return gam1_opt_none();
}

static void gam1_weighted_mean(
    const gam1_opt_t *vals,
    const double *weights,
    size_t n,
    double *out_mean,
    double *out_weight_sum
) {
    double num = 0.0;
    double den = 0.0;
    size_t i;
    for (i = 0; i < n; ++i) {
        if (vals[i].present) {
            num += vals[i].value * weights[i];
            den += weights[i];
        }
    }
    *out_mean = (den > 0.0) ? (num / den) : 0.0;
    *out_weight_sum = den;
}

int gam1_apply_safety_gate(
    gam1_safety_mode_t safety_mode,
    double instability_penalty_factor,
    double torque_saturation_gate,
    int joint_safety_violation,
    int stability_intervention,
    int torque_saturated,
    gam1_opt_t load_safety_score,
    gam1_opt_t pain_rating,
    double *out_gate
) {
    double gate = 1.0;
    if (out_gate == NULL || !gam1_is_valid_safety_mode(safety_mode)) {
        return 0;
    }
    if (!isfinite(instability_penalty_factor) || !isfinite(torque_saturation_gate)) {
        return 0;
    }
    if (!gam1_check_opt_finite(load_safety_score) || !gam1_check_opt_finite(pain_rating)) {
        return 0;
    }
    if (safety_mode == GAM1_SAFETY_PURE_LINEAR) {
        *out_gate = 1.0;
        return 1;
    }
    if (stability_intervention || joint_safety_violation) {
        gate *= instability_penalty_factor;
    }
    if (torque_saturated) {
        gate *= torque_saturation_gate;
    }
    if (load_safety_score.present && load_safety_score.value < 0.50) {
        gate *= gam1_clamp01_finite(load_safety_score.value) / 0.50;
    }
    if (pain_rating.present) {
        double pain_val = gam1_clamp01_finite(pain_rating.value);
        if (pain_val > 0.60) {
            gate *= fmax(0.0, (1.0 - pain_val) / 0.40);
        }
    }
    *out_gate = fmax(0.0, gate);
    return 1;
}

/* --- Knee Exo (p_knee_gait) --- */

gam1_knee_episode_t gam1_knee_episode_default(double speed_m_s) {
    gam1_knee_episode_t ep;
    ep.speed_m_s = speed_m_s;
    ep.target_speed_m_s = 0.80;
    ep.step_len_paretic_m = gam1_opt_none();
    ep.step_len_nonparetic_m = gam1_opt_none();
    ep.symmetry_index_override = gam1_opt_none();
    ep.peak_knee_moment_norm = gam1_opt_none();
    ep.joint_safety_violation = 0;
    ep.user_effort_proxy = gam1_opt_none();
    ep.phase_error_norm = gam1_opt_none();
    ep.torque_saturated = 0;
    ep.comfort_rating = gam1_opt_none();
    ep.pain_rating = gam1_opt_none();
    ep.stability_intervention = 0;
    ep.week_of_rehab = 1;
    return ep;
}

gam1_knee_config_t gam1_knee_config_standard(gam1_safety_mode_t safety_mode) {
    gam1_knee_config_t cfg;
    cfg.sigma_speed_m_s = 0.15;
    cfg.safe_knee_moment_max = 1.00;
    cfg.sigma_moment_norm = 0.25;
    cfg.target_effort = 0.50;
    cfg.sigma_effort = 0.22;
    cfg.sigma_phase_error = 0.12;
    cfg.torque_saturation_penalty = 0.80;
    cfg.torque_saturation_gate = 0.80;
    cfg.w_perf_speed = 0.15;
    cfg.w_assist_timing = 0.10;
    cfg.w_load_safety = 0.10;
    cfg.w_effort_zone = 0.15;
    cfg.w_symmetry = 0.25;
    cfg.w_comfort_pain = 0.25;
    cfg.safety_mode = safety_mode;
    cfg.instability_penalty_factor = 0.25;
    return cfg;
}

gam1_knee_config_t gam1_knee_config_for_week(int week_of_rehab, gam1_safety_mode_t safety_mode) {
    gam1_knee_config_t cfg = gam1_knee_config_standard(safety_mode);
    if (week_of_rehab <= 2) {
        cfg.sigma_speed_m_s = 0.18;
        cfg.target_effort = 0.42;
        cfg.w_perf_speed = 0.12;
        cfg.w_assist_timing = 0.13;
        cfg.w_load_safety = 0.18;
        cfg.w_effort_zone = 0.12;
        cfg.w_symmetry = 0.17;
        cfg.w_comfort_pain = 0.28;
    } else if (week_of_rehab >= 6) {
        cfg.sigma_speed_m_s = 0.12;
        cfg.target_effort = 0.62;
        cfg.w_perf_speed = 0.16;
        cfg.w_assist_timing = 0.08;
        cfg.w_load_safety = 0.10;
        cfg.w_effort_zone = 0.22;
        cfg.w_symmetry = 0.26;
        cfg.w_comfort_pain = 0.18;
    }
    return cfg;
}

gam1_knee_breakdown_t gam1_score_knee_gait(
    const gam1_knee_episode_t *episode,
    const gam1_knee_config_t *config
) {
    gam1_knee_breakdown_t out = {0, 0.0, 0.0, 0.0, 0.0};
    gam1_knee_config_t cfg;
    double weights[6];
    double sigma_speed, sigma_phase, safe_moment, sigma_moment, target_effort, sigma_effort, torque_pen;
    gam1_opt_t perf_score, assist_timing_score, load_safety_score;
    gam1_opt_t effort_score, symmetry_score, comfort_pain_score;
    gam1_opt_t ctrl_vals[3], rehab_vals[3];
    double ctrl_weights[3], rehab_weights[3];
    double p_control_raw = 0.0, ctrl_w = 0.0;
    double p_rehab_raw = 0.0, rehab_w = 0.0;
    double total_w = 0.0, linear_blend = 0.0, safety_gate = 0.0;

    if (episode == NULL) {
        return out;
    }
    cfg = (config != NULL) ? *config : gam1_knee_config_standard(GAM1_SAFETY_GATED);

    weights[0] = cfg.w_perf_speed;
    weights[1] = cfg.w_assist_timing;
    weights[2] = cfg.w_load_safety;
    weights[3] = cfg.w_effort_zone;
    weights[4] = cfg.w_symmetry;
    weights[5] = cfg.w_comfort_pain;

    if (!gam1_is_valid_safety_mode(cfg.safety_mode) || !gam1_validate_weights(weights, 6)) {
        return out;
    }
    if (!isfinite(cfg.sigma_speed_m_s) || !isfinite(cfg.safe_knee_moment_max) ||
        !isfinite(cfg.sigma_moment_norm) || !isfinite(cfg.target_effort) ||
        !isfinite(cfg.sigma_effort) || !isfinite(cfg.sigma_phase_error) ||
        !isfinite(cfg.torque_saturation_penalty) || !isfinite(cfg.torque_saturation_gate) ||
        !isfinite(cfg.instability_penalty_factor)) {
        return out;
    }
    if (!isfinite(episode->speed_m_s) || !isfinite(episode->target_speed_m_s) ||
        !gam1_check_opt_finite(episode->step_len_paretic_m) ||
        !gam1_check_opt_finite(episode->step_len_nonparetic_m) ||
        !gam1_check_opt_finite(episode->symmetry_index_override) ||
        !gam1_check_opt_finite(episode->peak_knee_moment_norm) ||
        !gam1_check_opt_finite(episode->user_effort_proxy) ||
        !gam1_check_opt_finite(episode->phase_error_norm) ||
        !gam1_check_opt_finite(episode->comfort_rating) ||
        !gam1_check_opt_finite(episode->pain_rating)) {
        return out;
    }

    sigma_speed = fmax(1e-6, cfg.sigma_speed_m_s);
    sigma_phase = fmax(1e-6, cfg.sigma_phase_error);
    safe_moment = cfg.safe_knee_moment_max;
    sigma_moment = fmax(1e-6, cfg.sigma_moment_norm);
    target_effort = cfg.target_effort;
    sigma_effort = fmax(1e-6, cfg.sigma_effort);
    torque_pen = cfg.torque_saturation_penalty;

    perf_score = gam1_opt_some(
        gam1_clamp01_finite(exp(-fabs(episode->speed_m_s - episode->target_speed_m_s) / sigma_speed))
    );

    if (episode->phase_error_norm.present) {
        double raw_timing = exp(-fmax(0.0, episode->phase_error_norm.value) / sigma_phase);
        if (episode->torque_saturated) {
            raw_timing *= torque_pen;
        }
        assist_timing_score = gam1_opt_some(gam1_clamp01_finite(raw_timing));
    } else {
        assist_timing_score = gam1_opt_none();
    }

    if (episode->joint_safety_violation) {
        load_safety_score = gam1_opt_some(0.0);
    } else if (episode->peak_knee_moment_norm.present) {
        double excess = fmax(0.0, episode->peak_knee_moment_norm.value - safe_moment);
        load_safety_score = gam1_opt_some(gam1_clamp01_finite(exp(-excess / sigma_moment)));
    } else {
        load_safety_score = gam1_opt_none();
    }

    if (episode->user_effort_proxy.present) {
        double effort_dev = fabs(gam1_clamp01_finite(episode->user_effort_proxy.value) - target_effort);
        effort_score = gam1_opt_some(gam1_clamp01_finite(exp(-effort_dev / sigma_effort)));
    } else {
        effort_score = gam1_opt_none();
    }

    if (episode->symmetry_index_override.present) {
        symmetry_score = gam1_opt_some(gam1_clamp01_finite(episode->symmetry_index_override.value));
    } else {
        symmetry_score = gam1_compute_step_symmetry(
            episode->step_len_paretic_m,
            episode->step_len_nonparetic_m
        );
    }

    comfort_pain_score = gam1_compute_comfort_pain(episode->comfort_rating, episode->pain_rating);

    ctrl_vals[0] = perf_score;
    ctrl_vals[1] = assist_timing_score;
    ctrl_vals[2] = load_safety_score;
    ctrl_weights[0] = cfg.w_perf_speed;
    ctrl_weights[1] = cfg.w_assist_timing;
    ctrl_weights[2] = cfg.w_load_safety;

    rehab_vals[0] = effort_score;
    rehab_vals[1] = symmetry_score;
    rehab_vals[2] = comfort_pain_score;
    rehab_weights[0] = cfg.w_effort_zone;
    rehab_weights[1] = cfg.w_symmetry;
    rehab_weights[2] = cfg.w_comfort_pain;

    gam1_weighted_mean(ctrl_vals, ctrl_weights, 3, &p_control_raw, &ctrl_w);
    gam1_weighted_mean(rehab_vals, rehab_weights, 3, &p_rehab_raw, &rehab_w);
    total_w = ctrl_w + rehab_w;
    linear_blend = (total_w > 0.0) ? ((p_control_raw * ctrl_w + p_rehab_raw * rehab_w) / total_w) : 0.0;

    if (!gam1_apply_safety_gate(
            cfg.safety_mode,
            cfg.instability_penalty_factor,
            cfg.torque_saturation_gate,
            episode->joint_safety_violation,
            episode->stability_intervention,
            episode->torque_saturated,
            load_safety_score,
            episode->pain_rating,
            &safety_gate)) {
        return out;
    }

    out.valid = 1;
    out.safety_gate = safety_gate;
    out.p_exo_gait = (total_w > 0.0) ? gam1_clamp01_finite(linear_blend * safety_gate) : 0.0;
    out.p_control = gam1_clamp01_finite(p_control_raw * (episode->joint_safety_violation ? 0.0 : 1.0));
    out.p_rehab = gam1_clamp01_finite(
        p_rehab_raw * ((episode->stability_intervention && cfg.safety_mode == GAM1_SAFETY_GATED)
                           ? cfg.instability_penalty_factor
                           : 1.0)
    );
    return out;
}

/* --- Ankle Exo (p_ankle, hard MTC <= 0 => 0) --- */

gam1_ankle_episode_t gam1_ankle_episode_default(double mtc_m) {
    gam1_ankle_episode_t ep;
    ep.mtc_m = mtc_m;
    ep.push_off_power_ratio = gam1_opt_none();
    ep.dorsi_phase_error_norm = gam1_opt_none();
    ep.plantar_phase_error_norm = gam1_opt_none();
    ep.peak_ankle_moment_norm = gam1_opt_none();
    ep.joint_safety_violation = 0;
    ep.step_len_paretic_m = gam1_opt_none();
    ep.step_len_nonparetic_m = gam1_opt_none();
    ep.symmetry_index_override = gam1_opt_none();
    ep.user_effort_proxy = gam1_opt_none();
    ep.torque_saturated = 0;
    ep.comfort_rating = gam1_opt_none();
    ep.pain_rating = gam1_opt_none();
    ep.stability_intervention = 0;
    ep.week_of_rehab = 1;
    return ep;
}

gam1_ankle_config_t gam1_ankle_config_early(gam1_safety_mode_t safety_mode) {
    gam1_ankle_config_t cfg;
    cfg.mtc_safe_m = 0.018;
    cfg.sigma_mtc_m = 0.008;
    cfg.target_push_off_ratio = 0.90;
    cfg.sigma_push_off = 0.20;
    cfg.sigma_timing_error = 0.10;
    cfg.safe_ankle_moment_max = 1.00;
    cfg.sigma_moment_norm = 0.25;
    cfg.target_effort = 0.45;
    cfg.sigma_effort = 0.22;
    cfg.torque_saturation_penalty = 0.80;
    cfg.torque_saturation_gate = 0.80;
    cfg.instability_penalty_factor = 0.25;
    cfg.safety_mode = safety_mode;
    cfg.w_mtc = 0.20;
    cfg.w_push_off = 0.15;
    cfg.w_timing = 0.15;
    cfg.w_load_safety = 0.10;
    cfg.w_symmetry = 0.15;
    cfg.w_effort = 0.10;
    cfg.w_comfort_pain = 0.15;
    return cfg;
}

gam1_ankle_config_t gam1_ankle_config_late(gam1_safety_mode_t safety_mode) {
    gam1_ankle_config_t cfg = gam1_ankle_config_early(safety_mode);
    cfg.target_push_off_ratio = 0.95;
    cfg.target_effort = 0.60;
    cfg.w_mtc = 0.18;
    cfg.w_push_off = 0.20;
    cfg.w_timing = 0.12;
    cfg.w_load_safety = 0.08;
    cfg.w_symmetry = 0.18;
    cfg.w_effort = 0.14;
    cfg.w_comfort_pain = 0.10;
    return cfg;
}

gam1_ankle_config_t gam1_ankle_config_for_week(int week_of_rehab, gam1_safety_mode_t safety_mode) {
    if (week_of_rehab <= 3) {
        return gam1_ankle_config_early(safety_mode);
    }
    return gam1_ankle_config_late(safety_mode);
}

gam1_ankle_breakdown_t gam1_score_ankle(
    const gam1_ankle_episode_t *episode,
    const gam1_ankle_config_t *config
) {
    gam1_ankle_breakdown_t out = {0, 0.0, 0.0, 0.0};
    gam1_ankle_config_t cfg;
    double weights[7];
    double mtc_safe, sigma_mtc, target_push_off, sigma_push_off, sigma_timing;
    double safe_moment, sigma_moment, target_effort, sigma_effort, torque_pen;
    double mtc_score = 0.0;
    gam1_opt_t push_off_score, timing_score, load_safety_score;
    gam1_opt_t symmetry_score, effort_score, comfort_pain_score;
    gam1_opt_t vals[7];
    double linear_blend = 0.0, total_w = 0.0, safety_gate = 0.0;

    if (episode == NULL) {
        return out;
    }
    cfg = (config != NULL) ? *config : gam1_ankle_config_early(GAM1_SAFETY_GATED);

    weights[0] = cfg.w_mtc;
    weights[1] = cfg.w_push_off;
    weights[2] = cfg.w_timing;
    weights[3] = cfg.w_load_safety;
    weights[4] = cfg.w_symmetry;
    weights[5] = cfg.w_effort;
    weights[6] = cfg.w_comfort_pain;

    if (!gam1_is_valid_safety_mode(cfg.safety_mode) || !gam1_validate_weights(weights, 7)) {
        return out;
    }
    if (!isfinite(cfg.mtc_safe_m) || !isfinite(cfg.sigma_mtc_m) ||
        !isfinite(cfg.target_push_off_ratio) || !isfinite(cfg.sigma_push_off) ||
        !isfinite(cfg.sigma_timing_error) || !isfinite(cfg.safe_ankle_moment_max) ||
        !isfinite(cfg.sigma_moment_norm) || !isfinite(cfg.target_effort) ||
        !isfinite(cfg.sigma_effort) || !isfinite(cfg.torque_saturation_penalty) ||
        !isfinite(cfg.torque_saturation_gate) || !isfinite(cfg.instability_penalty_factor)) {
        return out;
    }
    if (!isfinite(episode->mtc_m) ||
        !gam1_check_opt_finite(episode->push_off_power_ratio) ||
        !gam1_check_opt_finite(episode->dorsi_phase_error_norm) ||
        !gam1_check_opt_finite(episode->plantar_phase_error_norm) ||
        !gam1_check_opt_finite(episode->peak_ankle_moment_norm) ||
        !gam1_check_opt_finite(episode->step_len_paretic_m) ||
        !gam1_check_opt_finite(episode->step_len_nonparetic_m) ||
        !gam1_check_opt_finite(episode->symmetry_index_override) ||
        !gam1_check_opt_finite(episode->user_effort_proxy) ||
        !gam1_check_opt_finite(episode->comfort_rating) ||
        !gam1_check_opt_finite(episode->pain_rating)) {
        return out;
    }

    mtc_safe = fmax(1e-6, cfg.mtc_safe_m);
    sigma_mtc = fmax(1e-6, cfg.sigma_mtc_m);
    target_push_off = cfg.target_push_off_ratio;
    sigma_push_off = fmax(1e-6, cfg.sigma_push_off);
    sigma_timing = fmax(1e-6, cfg.sigma_timing_error);
    safe_moment = cfg.safe_ankle_moment_max;
    sigma_moment = fmax(1e-6, cfg.sigma_moment_norm);
    target_effort = cfg.target_effort;
    sigma_effort = fmax(1e-6, cfg.sigma_effort);
    torque_pen = cfg.torque_saturation_penalty;

    if (episode->mtc_m <= 0.0) {
        mtc_score = 0.0;
    } else if (episode->mtc_m < mtc_safe) {
        mtc_score = gam1_clamp01_finite(
            (episode->mtc_m / mtc_safe) * exp(-(mtc_safe - episode->mtc_m) / sigma_mtc)
        );
    } else {
        mtc_score = 1.0;
    }

    if (episode->push_off_power_ratio.present) {
        double deficit = fmax(0.0, target_push_off - episode->push_off_power_ratio.value);
        push_off_score = gam1_opt_some(gam1_clamp01_finite(exp(-deficit / sigma_push_off)));
    } else {
        push_off_score = gam1_opt_none();
    }

    {
        double err_sum = 0.0;
        int err_cnt = 0;
        if (episode->dorsi_phase_error_norm.present) {
            err_sum += fmax(0.0, episode->dorsi_phase_error_norm.value);
            err_cnt += 1;
        }
        if (episode->plantar_phase_error_norm.present) {
            err_sum += fmax(0.0, episode->plantar_phase_error_norm.value);
            err_cnt += 1;
        }
        if (err_cnt > 0) {
            double mean_err = err_sum / (double)err_cnt;
            double raw_timing = exp(-mean_err / sigma_timing);
            if (episode->torque_saturated) {
                raw_timing *= torque_pen;
            }
            timing_score = gam1_opt_some(gam1_clamp01_finite(raw_timing));
        } else {
            timing_score = gam1_opt_none();
        }
    }

    if (episode->joint_safety_violation) {
        load_safety_score = gam1_opt_some(0.0);
    } else if (episode->peak_ankle_moment_norm.present) {
        double excess = fmax(0.0, episode->peak_ankle_moment_norm.value - safe_moment);
        load_safety_score = gam1_opt_some(gam1_clamp01_finite(exp(-excess / sigma_moment)));
    } else {
        load_safety_score = gam1_opt_none();
    }

    if (episode->symmetry_index_override.present) {
        symmetry_score = gam1_opt_some(gam1_clamp01_finite(episode->symmetry_index_override.value));
    } else {
        symmetry_score = gam1_compute_step_symmetry(
            episode->step_len_paretic_m,
            episode->step_len_nonparetic_m
        );
    }

    if (episode->user_effort_proxy.present) {
        double dev = fabs(gam1_clamp01_finite(episode->user_effort_proxy.value) - target_effort);
        effort_score = gam1_opt_some(gam1_clamp01_finite(exp(-dev / sigma_effort)));
    } else {
        effort_score = gam1_opt_none();
    }

    comfort_pain_score = gam1_compute_comfort_pain(episode->comfort_rating, episode->pain_rating);

    vals[0] = gam1_opt_some(mtc_score);
    vals[1] = push_off_score;
    vals[2] = timing_score;
    vals[3] = load_safety_score;
    vals[4] = symmetry_score;
    vals[5] = effort_score;
    vals[6] = comfort_pain_score;

    gam1_weighted_mean(vals, weights, 7, &linear_blend, &total_w);

    if (episode->mtc_m <= 0.0 && cfg.safety_mode == GAM1_SAFETY_GATED) {
        safety_gate = 0.0;
    } else {
        if (!gam1_apply_safety_gate(
                cfg.safety_mode,
                cfg.instability_penalty_factor,
                cfg.torque_saturation_gate,
                episode->joint_safety_violation,
                episode->stability_intervention,
                episode->torque_saturated,
                load_safety_score,
                episode->pain_rating,
                &safety_gate)) {
            return out;
        }
    }

    out.valid = 1;
    out.mtc_score = mtc_score;
    out.safety_gate = safety_gate;
    out.p_ankle = (total_w > 0.0) ? gam1_clamp01_finite(linear_blend * safety_gate) : 0.0;
    return out;
}

/* --- Upper-Limb Assistive Robot (p_arm) --- */

gam1_arm_episode_t gam1_arm_episode_default(double endpoint_error_m) {
    gam1_arm_episode_t ep;
    ep.endpoint_error_m = endpoint_error_m;
    ep.endpoint_error_cm = gam1_opt_none();
    ep.task_success = gam1_opt_none();
    ep.jerk_norm = gam1_opt_none();
    ep.active_effort_ratio = gam1_opt_none();
    ep.user_force_share = gam1_opt_none();
    ep.compensation_score = gam1_opt_none();
    ep.peak_shoulder_moment_norm = gam1_opt_none();
    ep.joint_safety_violation = 0;
    ep.torque_saturated = 0;
    ep.comfort_rating = gam1_opt_none();
    ep.pain_rating = gam1_opt_none();
    ep.stability_intervention = 0;
    ep.week_of_rehab = 1;
    return ep;
}

gam1_arm_config_t gam1_arm_config_early(gam1_safety_mode_t safety_mode) {
    gam1_arm_config_t cfg;
    cfg.sigma_err_cm = 2.5;
    cfg.target_jerk_norm = 1.00;
    cfg.sigma_jerk_norm = 0.45;
    cfg.target_effort = 0.42;
    cfg.sigma_effort = 0.22;
    cfg.safe_shoulder_moment_max = 1.00;
    cfg.sigma_moment_norm = 0.25;
    cfg.torque_saturation_penalty = 0.80;
    cfg.torque_saturation_gate = 0.80;
    cfg.instability_penalty_factor = 0.25;
    cfg.safety_mode = safety_mode;
    cfg.w_task = 0.25;
    cfg.w_smoothness = 0.15;
    cfg.w_effort_balance = 0.15;
    cfg.w_compensation_control = 0.15;
    cfg.w_load_safety = 0.10;
    cfg.w_comfort_pain = 0.20;
    return cfg;
}

gam1_arm_config_t gam1_arm_config_middle(gam1_safety_mode_t safety_mode) {
    gam1_arm_config_t cfg = gam1_arm_config_early(safety_mode);
    cfg.target_effort = 0.67;
    cfg.w_task = 0.28;
    cfg.w_smoothness = 0.17;
    cfg.w_effort_balance = 0.18;
    cfg.w_compensation_control = 0.15;
    cfg.w_load_safety = 0.10;
    cfg.w_comfort_pain = 0.12;
    return cfg;
}

gam1_arm_config_t gam1_arm_config_late(gam1_safety_mode_t safety_mode) {
    gam1_arm_config_t cfg = gam1_arm_config_early(safety_mode);
    cfg.target_effort = 0.58;
    cfg.w_task = 0.30;
    cfg.w_smoothness = 0.15;
    cfg.w_effort_balance = 0.20;
    cfg.w_compensation_control = 0.15;
    cfg.w_load_safety = 0.10;
    cfg.w_comfort_pain = 0.10;
    return cfg;
}

gam1_arm_config_t gam1_arm_config_for_phase(int phase, gam1_safety_mode_t safety_mode) {
    if (phase == 0) {
        return gam1_arm_config_early(safety_mode);
    }
    if (phase == 1) {
        return gam1_arm_config_middle(safety_mode);
    }
    return gam1_arm_config_late(safety_mode);
}

gam1_arm_config_t gam1_arm_config_for_week(int week_of_rehab, gam1_safety_mode_t safety_mode) {
    if (week_of_rehab <= 3) {
        return gam1_arm_config_early(safety_mode);
    }
    return gam1_arm_config_late(safety_mode);
}

gam1_arm_breakdown_t gam1_score_arm(
    const gam1_arm_episode_t *episode,
    const gam1_arm_config_t *config
) {
    gam1_arm_breakdown_t out = {0, 0.0, 0.0};
    gam1_arm_config_t cfg;
    double weights[6];
    double sigma_err_cm, target_jerk, sigma_jerk, target_effort, sigma_effort;
    double safe_moment, sigma_moment, err_cm;
    gam1_opt_t task_score, smoothness_score, effort_balance_score;
    gam1_opt_t compensation_control_score, load_safety_score, comfort_pain_score;
    gam1_opt_t force_share;
    gam1_opt_t vals[6];
    double linear_blend = 0.0, total_w = 0.0, safety_gate = 0.0;

    if (episode == NULL) {
        return out;
    }
    cfg = (config != NULL) ? *config : gam1_arm_config_early(GAM1_SAFETY_GATED);

    weights[0] = cfg.w_task;
    weights[1] = cfg.w_smoothness;
    weights[2] = cfg.w_effort_balance;
    weights[3] = cfg.w_compensation_control;
    weights[4] = cfg.w_load_safety;
    weights[5] = cfg.w_comfort_pain;

    if (!gam1_is_valid_safety_mode(cfg.safety_mode) || !gam1_validate_weights(weights, 6)) {
        return out;
    }
    if (!isfinite(cfg.sigma_err_cm) || !isfinite(cfg.target_jerk_norm) ||
        !isfinite(cfg.sigma_jerk_norm) || !isfinite(cfg.target_effort) ||
        !isfinite(cfg.sigma_effort) || !isfinite(cfg.safe_shoulder_moment_max) ||
        !isfinite(cfg.sigma_moment_norm) || !isfinite(cfg.torque_saturation_penalty) ||
        !isfinite(cfg.torque_saturation_gate) || !isfinite(cfg.instability_penalty_factor)) {
        return out;
    }
    if (!isfinite(episode->endpoint_error_m) ||
        !gam1_check_opt_finite(episode->endpoint_error_cm) ||
        !gam1_check_opt_finite(episode->task_success) ||
        !gam1_check_opt_finite(episode->jerk_norm) ||
        !gam1_check_opt_finite(episode->active_effort_ratio) ||
        !gam1_check_opt_finite(episode->user_force_share) ||
        !gam1_check_opt_finite(episode->compensation_score) ||
        !gam1_check_opt_finite(episode->peak_shoulder_moment_norm) ||
        !gam1_check_opt_finite(episode->comfort_rating) ||
        !gam1_check_opt_finite(episode->pain_rating)) {
        return out;
    }

    sigma_err_cm = fmax(1e-6, cfg.sigma_err_cm);
    target_jerk = cfg.target_jerk_norm;
    sigma_jerk = fmax(1e-6, cfg.sigma_jerk_norm);
    target_effort = cfg.target_effort;
    sigma_effort = fmax(1e-6, cfg.sigma_effort);
    safe_moment = cfg.safe_shoulder_moment_max;
    sigma_moment = fmax(1e-6, cfg.sigma_moment_norm);

    err_cm = episode->endpoint_error_cm.present
                 ? fabs(episode->endpoint_error_cm.value)
                 : fabs(episode->endpoint_error_m) * 100.0;

    if (episode->task_success.present) {
        double succ = gam1_clamp01_finite(episode->task_success.value);
        task_score = gam1_opt_some(gam1_clamp01_finite(0.5 * succ + 0.5 * exp(-err_cm / sigma_err_cm)));
    } else {
        task_score = gam1_opt_some(gam1_clamp01_finite(exp(-err_cm / sigma_err_cm)));
    }

    if (episode->jerk_norm.present) {
        smoothness_score = gam1_opt_some(
            gam1_clamp01_finite(exp(-fabs(episode->jerk_norm.value - target_jerk) / sigma_jerk))
        );
    } else {
        smoothness_score = gam1_opt_none();
    }

    force_share = episode->user_force_share.present
                      ? episode->user_force_share
                      : episode->active_effort_ratio;
    if (force_share.present) {
        double dev = fabs(gam1_clamp01_finite(force_share.value) - target_effort);
        effort_balance_score = gam1_opt_some(gam1_clamp01_finite(exp(-dev / sigma_effort)));
    } else {
        effort_balance_score = gam1_opt_none();
    }

    if (episode->compensation_score.present) {
        compensation_control_score = gam1_opt_some(
            gam1_clamp01_finite(1.0 - gam1_clamp01_finite(episode->compensation_score.value))
        );
    } else {
        compensation_control_score = gam1_opt_none();
    }

    if (episode->joint_safety_violation) {
        load_safety_score = gam1_opt_some(0.0);
    } else if (episode->peak_shoulder_moment_norm.present) {
        double excess = fmax(0.0, episode->peak_shoulder_moment_norm.value - safe_moment);
        load_safety_score = gam1_opt_some(gam1_clamp01_finite(exp(-excess / sigma_moment)));
    } else {
        load_safety_score = gam1_opt_none();
    }

    comfort_pain_score = gam1_compute_comfort_pain(episode->comfort_rating, episode->pain_rating);

    vals[0] = task_score;
    vals[1] = smoothness_score;
    vals[2] = effort_balance_score;
    vals[3] = compensation_control_score;
    vals[4] = load_safety_score;
    vals[5] = comfort_pain_score;

    gam1_weighted_mean(vals, weights, 6, &linear_blend, &total_w);

    if (!gam1_apply_safety_gate(
            cfg.safety_mode,
            cfg.instability_penalty_factor,
            cfg.torque_saturation_gate,
            episode->joint_safety_violation,
            episode->stability_intervention,
            episode->torque_saturated,
            load_safety_score,
            episode->pain_rating,
            &safety_gate)) {
        return out;
    }

    out.valid = 1;
    out.safety_gate = safety_gate;
    out.p_arm = (total_w > 0.0) ? gam1_clamp01_finite(linear_blend * safety_gate) : 0.0;
    return out;
}

/* --- Multi-Joint Functional Task (p_task, walk_carry_place) --- */

gam1_task_episode_t gam1_task_episode_default(void) {
    gam1_task_episode_t ep;
    ep.p_knee = gam1_opt_none();
    ep.p_ankle = gam1_opt_none();
    ep.p_hip = gam1_opt_none();
    ep.p_arm = gam1_opt_none();
    ep.task_success = 1.0;
    ep.duration_s = 12.0;
    ep.reference_duration_s = gam1_opt_none();
    ep.comfort_rating = gam1_opt_none();
    ep.fatigue_rating = gam1_opt_none();
    ep.pain_rating = gam1_opt_none();
    ep.major_instability = 0;
    ep.joint_safety_violation = 0;
    ep.torque_saturated = 0;
    ep.week_of_rehab = 1;
    return ep;
}

gam1_task_config_t gam1_task_config_default(gam1_safety_mode_t safety_mode) {
    gam1_task_config_t cfg;
    cfg.w_seg_quality = 0.60;
    cfg.w_task_result = 0.25;
    cfg.w_comfort_fatigue = 0.15;
    cfg.t_ref_s = 12.0;
    cfg.sigma_duration_s = 6.0;
    cfg.major_instability_penalty = 0.30;
    cfg.torque_saturation_gate = 0.80;
    cfg.safety_mode = safety_mode;
    return cfg;
}

gam1_task_config_t gam1_task_config_early(gam1_safety_mode_t safety_mode) {
    gam1_task_config_t cfg = gam1_task_config_default(safety_mode);
    cfg.t_ref_s = 14.0;
    return cfg;
}

gam1_task_config_t gam1_task_config_late(gam1_safety_mode_t safety_mode) {
    gam1_task_config_t cfg = gam1_task_config_default(safety_mode);
    cfg.t_ref_s = 11.0;
    return cfg;
}

gam1_task_config_t gam1_task_config_for_week(int week_of_rehab, gam1_safety_mode_t safety_mode) {
    if (week_of_rehab <= 3) {
        return gam1_task_config_early(safety_mode);
    }
    return gam1_task_config_late(safety_mode);
}

gam1_task_breakdown_t gam1_score_task(
    const gam1_task_episode_t *episode,
    const gam1_task_config_t *config
) {
    gam1_task_breakdown_t out = {0, 0.0, 0.0};
    gam1_task_config_t cfg;
    double weights[3];
    double seg_sum = 0.0;
    int seg_cnt = 0;
    gam1_opt_t seg_quality, task_result, comfort_fatigue_task;
    double t_ref, sigma_dur, succ;
    double cf_sum = 0.0;
    int cf_cnt = 0;
    gam1_opt_t vals[3];
    double linear_blend = 0.0, total_w = 0.0, safety_gate = 1.0;

    if (episode == NULL) {
        return out;
    }
    cfg = (config != NULL) ? *config : gam1_task_config_default(GAM1_SAFETY_GATED);

    weights[0] = cfg.w_seg_quality;
    weights[1] = cfg.w_task_result;
    weights[2] = cfg.w_comfort_fatigue;

    if (!gam1_is_valid_safety_mode(cfg.safety_mode) || !gam1_validate_weights(weights, 3)) {
        return out;
    }
    if (!isfinite(cfg.t_ref_s) || !isfinite(cfg.sigma_duration_s) ||
        !isfinite(cfg.major_instability_penalty) || !isfinite(cfg.torque_saturation_gate)) {
        return out;
    }
    if (!gam1_check_opt_finite(episode->p_knee) ||
        !gam1_check_opt_finite(episode->p_ankle) ||
        !gam1_check_opt_finite(episode->p_hip) ||
        !gam1_check_opt_finite(episode->p_arm) ||
        !isfinite(episode->task_success) ||
        !isfinite(episode->duration_s) ||
        !gam1_check_opt_finite(episode->reference_duration_s) ||
        !gam1_check_opt_finite(episode->comfort_rating) ||
        !gam1_check_opt_finite(episode->fatigue_rating) ||
        !gam1_check_opt_finite(episode->pain_rating)) {
        return out;
    }

    if (episode->p_knee.present) {
        seg_sum += gam1_clamp01_finite(episode->p_knee.value);
        seg_cnt += 1;
    }
    if (episode->p_ankle.present) {
        seg_sum += gam1_clamp01_finite(episode->p_ankle.value);
        seg_cnt += 1;
    }
    if (episode->p_hip.present) {
        seg_sum += gam1_clamp01_finite(episode->p_hip.value);
        seg_cnt += 1;
    }
    if (episode->p_arm.present) {
        seg_sum += gam1_clamp01_finite(episode->p_arm.value);
        seg_cnt += 1;
    }
    seg_quality = (seg_cnt > 0) ? gam1_opt_some(seg_sum / (double)seg_cnt) : gam1_opt_none();

    succ = gam1_clamp01_finite(episode->task_success);
    t_ref = episode->reference_duration_s.present ? episode->reference_duration_s.value : cfg.t_ref_s;
    sigma_dur = fmax(1e-6, cfg.sigma_duration_s);
    task_result = gam1_opt_some(
        gam1_clamp01_finite(0.5 * succ + 0.5 * exp(-fmax(0.0, episode->duration_s - t_ref) / sigma_dur))
    );

    if (episode->comfort_rating.present) {
        cf_sum += gam1_clamp01_finite(episode->comfort_rating.value);
        cf_cnt += 1;
    }
    if (episode->fatigue_rating.present) {
        cf_sum += gam1_clamp01_finite(1.0 - episode->fatigue_rating.value);
        cf_cnt += 1;
    }
    if (episode->pain_rating.present) {
        cf_sum += gam1_clamp01_finite(1.0 - episode->pain_rating.value);
        cf_cnt += 1;
    }
    comfort_fatigue_task = (cf_cnt > 0) ? gam1_opt_some(cf_sum / (double)cf_cnt) : gam1_opt_none();

    vals[0] = seg_quality;
    vals[1] = task_result;
    vals[2] = comfort_fatigue_task;

    gam1_weighted_mean(vals, weights, 3, &linear_blend, &total_w);

    if (cfg.safety_mode == GAM1_SAFETY_PURE_LINEAR) {
        safety_gate = 1.0;
    } else {
        safety_gate = 1.0;
        if (episode->major_instability || episode->joint_safety_violation) {
            safety_gate *= cfg.major_instability_penalty;
        }
        if (episode->torque_saturated) {
            safety_gate *= cfg.torque_saturation_gate;
        }
        if (episode->pain_rating.present) {
            double pain_val = gam1_clamp01_finite(episode->pain_rating.value);
            if (pain_val > 0.60) {
                safety_gate *= fmax(0.0, (1.0 - pain_val) / 0.40);
            }
        }
        safety_gate = fmax(0.0, safety_gate);
    }

    out.valid = 1;
    out.safety_gate = safety_gate;
    out.p_task = (total_w > 0.0) ? gam1_clamp01_finite(linear_blend * safety_gate) : 0.0;
    return out;
}

/* ============================================================================
 * Addendum #2 Embedded Zero-Heap API
 * ============================================================================ */

static AutonomyScore gam1_empty_autonomy_score(void) {
    AutonomyScore s;
    int i;
    s.value = 0.0;
    s.n_components = 0;
    for (i = 0; i < 8; ++i) {
        s.components[i] = 0.0;
    }
    return s;
}

static int gam1_nan_opt_ok(double v) {
    return isnan(v) || isfinite(v);
}

static gam1_opt_t gam1_from_nan_opt(double v) {
    if (isnan(v)) {
        return gam1_opt_none();
    }
    return gam1_opt_some(v);
}

double clamp01(double x) {
    if (isnan(x) || x <= 0.0) {
        return 0.0;
    }
    if (x >= 1.0) {
        return 1.0;
    }
    return x;
}

KneeGaitCycle knee_gait_cycle_default(double speed_m_s) {
    KneeGaitCycle ep;
    ep.speed_m_s = speed_m_s;
    ep.target_speed_m_s = 0.80;
    ep.step_len_paretic_m = (double)NAN;
    ep.step_len_nonparetic_m = (double)NAN;
    ep.symmetry_index_override = (double)NAN;
    ep.peak_knee_moment_norm = (double)NAN;
    ep.user_effort_proxy = (double)NAN;
    ep.phase_error_norm = (double)NAN;
    ep.comfort_rating = (double)NAN;
    ep.pain_rating = (double)NAN;
    ep.joint_safety_violation = 0;
    ep.torque_saturated = 0;
    ep.stability_intervention = 0;
    ep.week_of_rehab = 1;
    ep.safety_mode = GAM1_SAFETY_GATED;
    return ep;
}

AnkleGaitCycle ankle_gait_cycle_default(double mtc_m) {
    AnkleGaitCycle ep;
    ep.mtc_m = mtc_m;
    ep.push_off_power_ratio = (double)NAN;
    ep.dorsi_phase_error_norm = (double)NAN;
    ep.plantar_phase_error_norm = (double)NAN;
    ep.peak_ankle_moment_norm = (double)NAN;
    ep.step_len_paretic_m = (double)NAN;
    ep.step_len_nonparetic_m = (double)NAN;
    ep.symmetry_index_override = (double)NAN;
    ep.user_effort_proxy = (double)NAN;
    ep.comfort_rating = (double)NAN;
    ep.pain_rating = (double)NAN;
    ep.joint_safety_violation = 0;
    ep.torque_saturated = 0;
    ep.stability_intervention = 0;
    ep.week_of_rehab = 1;
    ep.safety_mode = GAM1_SAFETY_GATED;
    return ep;
}

ArmReachEpisode arm_reach_episode_default(double endpoint_error_m) {
    ArmReachEpisode ep;
    ep.endpoint_error_m = endpoint_error_m;
    ep.endpoint_error_cm = (double)NAN;
    ep.task_success = (double)NAN;
    ep.jerk_norm = (double)NAN;
    ep.active_effort_ratio = (double)NAN;
    ep.user_force_share = (double)NAN;
    ep.compensation_score = (double)NAN;
    ep.peak_shoulder_moment_norm = (double)NAN;
    ep.comfort_rating = (double)NAN;
    ep.pain_rating = (double)NAN;
    ep.joint_safety_violation = 0;
    ep.torque_saturated = 0;
    ep.stability_intervention = 0;
    ep.phase = 0;
    ep.week_of_rehab = 1;
    ep.safety_mode = GAM1_SAFETY_GATED;
    return ep;
}

FunctionalTaskEpisode functional_task_episode_default(void) {
    FunctionalTaskEpisode ep;
    ep.p_knee = (double)NAN;
    ep.p_ankle = (double)NAN;
    ep.p_hip = (double)NAN;
    ep.p_arm = (double)NAN;
    ep.task_success = 1.0;
    ep.duration_s = 12.0;
    ep.reference_duration_s = (double)NAN;
    ep.comfort_rating = (double)NAN;
    ep.fatigue_rating = (double)NAN;
    ep.pain_rating = (double)NAN;
    ep.major_instability = 0;
    ep.joint_safety_violation = 0;
    ep.torque_saturated = 0;
    ep.week_of_rehab = 1;
    ep.safety_mode = GAM1_SAFETY_GATED;
    return ep;
}

/* --- Per-Component Scorers --- */

double score_knee_speed(double speed_m_s, double target_speed_m_s, double sigma_speed_m_s) {
    double sig;
    if (!isfinite(speed_m_s) || !isfinite(target_speed_m_s) || !isfinite(sigma_speed_m_s)) {
        return (double)NAN;
    }
    sig = fmax(1e-6, sigma_speed_m_s);
    return clamp01(exp(-fabs(speed_m_s - target_speed_m_s) / sig));
}

double score_knee_timing(
    double phase_error_norm,
    double sigma_phase_error,
    int torque_saturated,
    double torque_saturation_penalty
) {
    double sig, raw;
    if (!isfinite(phase_error_norm) || !isfinite(sigma_phase_error) || !isfinite(torque_saturation_penalty)) {
        return (double)NAN;
    }
    sig = fmax(1e-6, sigma_phase_error);
    raw = exp(-fmax(0.0, phase_error_norm) / sig);
    if (torque_saturated) {
        raw *= torque_saturation_penalty;
    }
    return clamp01(raw);
}

double score_knee_load_safety(
    double peak_knee_moment_norm,
    int joint_safety_violation,
    double safe_knee_moment_max,
    double sigma_moment_norm
) {
    double sig, excess;
    if (joint_safety_violation) {
        return 0.0;
    }
    if (!isfinite(peak_knee_moment_norm) || !isfinite(safe_knee_moment_max) || !isfinite(sigma_moment_norm)) {
        return (double)NAN;
    }
    sig = fmax(1e-6, sigma_moment_norm);
    excess = fmax(0.0, peak_knee_moment_norm - safe_knee_moment_max);
    return clamp01(exp(-excess / sig));
}

double score_knee_effort(double user_effort_proxy, double target_effort, double sigma_effort) {
    double sig, dev;
    if (!isfinite(user_effort_proxy) || !isfinite(target_effort) || !isfinite(sigma_effort)) {
        return (double)NAN;
    }
    sig = fmax(1e-6, sigma_effort);
    dev = fabs(clamp01(user_effort_proxy) - target_effort);
    return clamp01(exp(-dev / sig));
}

double score_knee_symmetry(
    double step_len_paretic_m,
    double step_len_nonparetic_m,
    double symmetry_index_override
) {
    double lp, lnp;
    if (isfinite(symmetry_index_override)) {
        return clamp01(symmetry_index_override);
    }
    if (!isfinite(step_len_paretic_m) || !isfinite(step_len_nonparetic_m)) {
        return (double)NAN;
    }
    lp = fmax(0.0, step_len_paretic_m);
    lnp = fmax(0.0, step_len_nonparetic_m);
    return clamp01(1.0 - fabs(lp - lnp) / (lp + lnp + 1e-6));
}

double score_comfort_pain(double comfort_rating, double pain_rating) {
    int has_c = isfinite(comfort_rating);
    int has_p = isfinite(pain_rating);
    if (has_c && has_p) {
        double c = clamp01(comfort_rating);
        double p = clamp01(1.0 - clamp01(pain_rating));
        return 0.5 * c + 0.5 * p;
    }
    if (has_c) {
        return clamp01(comfort_rating);
    }
    if (has_p) {
        return clamp01(1.0 - clamp01(pain_rating));
    }
    return (double)NAN;
}

double score_ankle_mtc(double mtc_m, double mtc_safe_m, double sigma_mtc_m) {
    double safe, sig;
    if (!isfinite(mtc_m) || !isfinite(mtc_safe_m) || !isfinite(sigma_mtc_m)) {
        return (double)NAN;
    }
    if (mtc_m <= 0.0) {
        return 0.0;
    }
    safe = fmax(1e-6, mtc_safe_m);
    sig = fmax(1e-6, sigma_mtc_m);
    if (mtc_m < safe) {
        return clamp01((mtc_m / safe) * exp(-(safe - mtc_m) / sig));
    }
    return 1.0;
}

double score_ankle_push_off(
    double push_off_power_ratio,
    double target_push_off_ratio,
    double sigma_push_off
) {
    double sig, deficit;
    if (!isfinite(push_off_power_ratio) || !isfinite(target_push_off_ratio) || !isfinite(sigma_push_off)) {
        return (double)NAN;
    }
    sig = fmax(1e-6, sigma_push_off);
    deficit = fmax(0.0, target_push_off_ratio - push_off_power_ratio);
    return clamp01(exp(-deficit / sig));
}

double score_ankle_timing(
    double dorsi_phase_error_norm,
    double plantar_phase_error_norm,
    double sigma_timing_error,
    int torque_saturated,
    double torque_saturation_penalty
) {
    double sum = 0.0;
    int cnt = 0;
    double sig, raw;
    if (!isfinite(sigma_timing_error) || !isfinite(torque_saturation_penalty)) {
        return (double)NAN;
    }
    if (isfinite(dorsi_phase_error_norm)) {
        sum += fmax(0.0, dorsi_phase_error_norm);
        cnt += 1;
    }
    if (isfinite(plantar_phase_error_norm)) {
        sum += fmax(0.0, plantar_phase_error_norm);
        cnt += 1;
    }
    if (cnt == 0) {
        return (double)NAN;
    }
    sig = fmax(1e-6, sigma_timing_error);
    raw = exp(-(sum / (double)cnt) / sig);
    if (torque_saturated) {
        raw *= torque_saturation_penalty;
    }
    return clamp01(raw);
}

double score_ankle_load_safety(
    double peak_ankle_moment_norm,
    int joint_safety_violation,
    double safe_ankle_moment_max,
    double sigma_moment_norm
) {
    return score_knee_load_safety(
        peak_ankle_moment_norm,
        joint_safety_violation,
        safe_ankle_moment_max,
        sigma_moment_norm
    );
}

double score_arm_task(
    double endpoint_error_m,
    double endpoint_error_cm,
    double task_success,
    double sigma_err_cm
) {
    double sig, err_cm, err_term;
    if (!isfinite(sigma_err_cm)) {
        return (double)NAN;
    }
    if (!isfinite(endpoint_error_cm) && !isfinite(endpoint_error_m)) {
        return (double)NAN;
    }
    sig = fmax(1e-6, sigma_err_cm);
    err_cm = isfinite(endpoint_error_cm) ? fabs(endpoint_error_cm) : fabs(endpoint_error_m) * 100.0;
    err_term = exp(-err_cm / sig);
    if (isfinite(task_success)) {
        return clamp01(0.5 * clamp01(task_success) + 0.5 * err_term);
    }
    return clamp01(err_term);
}

double score_arm_smoothness(double jerk_norm, double target_jerk_norm, double sigma_jerk_norm) {
    double sig;
    if (!isfinite(jerk_norm) || !isfinite(target_jerk_norm) || !isfinite(sigma_jerk_norm)) {
        return (double)NAN;
    }
    sig = fmax(1e-6, sigma_jerk_norm);
    return clamp01(exp(-fabs(jerk_norm - target_jerk_norm) / sig));
}

double score_arm_effort_balance(
    double user_force_share,
    double active_effort_ratio,
    double target_effort,
    double sigma_effort
) {
    double fs = isfinite(user_force_share) ? user_force_share : active_effort_ratio;
    double sig, dev;
    if (!isfinite(fs) || !isfinite(target_effort) || !isfinite(sigma_effort)) {
        return (double)NAN;
    }
    sig = fmax(1e-6, sigma_effort);
    dev = fabs(clamp01(fs) - target_effort);
    return clamp01(exp(-dev / sig));
}

double score_arm_compensation(double compensation_score) {
    if (!isfinite(compensation_score)) {
        return (double)NAN;
    }
    return clamp01(1.0 - clamp01(compensation_score));
}

double score_arm_load_safety(
    double peak_shoulder_moment_norm,
    int joint_safety_violation,
    double safe_shoulder_moment_max,
    double sigma_moment_norm
) {
    return score_knee_load_safety(
        peak_shoulder_moment_norm,
        joint_safety_violation,
        safe_shoulder_moment_max,
        sigma_moment_norm
    );
}

double score_task_seg_quality(double p_knee, double p_ankle, double p_hip, double p_arm) {
    double vals[4];
    double sum = 0.0;
    int cnt = 0;
    int i;
    vals[0] = p_knee;
    vals[1] = p_ankle;
    vals[2] = p_hip;
    vals[3] = p_arm;
    for (i = 0; i < 4; ++i) {
        if (isfinite(vals[i])) {
            sum += clamp01(vals[i]);
            cnt += 1;
        }
    }
    if (cnt == 0) {
        return (double)NAN;
    }
    return sum / (double)cnt;
}

double score_task_result(
    double task_success,
    double duration_s,
    double t_ref_s,
    double sigma_duration_s
) {
    double succ, sig;
    if (!isfinite(task_success) || !isfinite(duration_s) || !isfinite(t_ref_s) || !isfinite(sigma_duration_s)) {
        return (double)NAN;
    }
    succ = clamp01(task_success);
    sig = fmax(1e-6, sigma_duration_s);
    return clamp01(0.5 * succ + 0.5 * exp(-fmax(0.0, duration_s - t_ref_s) / sig));
}

double score_task_comfort_fatigue(
    double comfort_rating,
    double fatigue_rating,
    double pain_rating
) {
    double sum = 0.0;
    int cnt = 0;
    if (isfinite(comfort_rating)) {
        sum += clamp01(comfort_rating);
        cnt += 1;
    }
    if (isfinite(fatigue_rating)) {
        sum += clamp01(1.0 - clamp01(fatigue_rating));
        cnt += 1;
    }
    if (isfinite(pain_rating)) {
        sum += clamp01(1.0 - clamp01(pain_rating));
        cnt += 1;
    }
    if (cnt == 0) {
        return (double)NAN;
    }
    return sum / (double)cnt;
}

/* --- Top-Level Addendum #2 Episode Scorers --- */

AutonomyScore score_knee_gait_cycle(const KneeGaitCycle *ep) {
    AutonomyScore out = gam1_empty_autonomy_score();
    gam1_safety_mode_t mode;
    gam1_knee_config_t cfg;
    double c_speed, c_timing, c_load, c_effort, c_sym, c_cp;
    gam1_opt_t vals[6];
    double weights[6];
    double linear_blend = 0.0, total_w = 0.0, gate = 1.0;
    int i;

    if (ep == NULL || (ep->safety_mode != 0 && ep->safety_mode != 1)) {
        return out;
    }
    if (!isfinite(ep->speed_m_s) || !isfinite(ep->target_speed_m_s) ||
        !gam1_nan_opt_ok(ep->step_len_paretic_m) ||
        !gam1_nan_opt_ok(ep->step_len_nonparetic_m) ||
        !gam1_nan_opt_ok(ep->symmetry_index_override) ||
        !gam1_nan_opt_ok(ep->peak_knee_moment_norm) ||
        !gam1_nan_opt_ok(ep->user_effort_proxy) ||
        !gam1_nan_opt_ok(ep->phase_error_norm) ||
        !gam1_nan_opt_ok(ep->comfort_rating) ||
        !gam1_nan_opt_ok(ep->pain_rating)) {
        return out;
    }

    mode = (gam1_safety_mode_t)ep->safety_mode;
    cfg = gam1_knee_config_for_week(ep->week_of_rehab, mode);

    c_speed = score_knee_speed(ep->speed_m_s, ep->target_speed_m_s, cfg.sigma_speed_m_s);
    c_timing = score_knee_timing(
        ep->phase_error_norm, cfg.sigma_phase_error, ep->torque_saturated, cfg.torque_saturation_penalty
    );
    c_load = score_knee_load_safety(
        ep->peak_knee_moment_norm, ep->joint_safety_violation, cfg.safe_knee_moment_max, cfg.sigma_moment_norm
    );
    c_effort = score_knee_effort(ep->user_effort_proxy, cfg.target_effort, cfg.sigma_effort);
    c_sym = score_knee_symmetry(
        ep->step_len_paretic_m, ep->step_len_nonparetic_m, ep->symmetry_index_override
    );
    c_cp = score_comfort_pain(ep->comfort_rating, ep->pain_rating);

    vals[0] = gam1_from_nan_opt(c_speed);
    vals[1] = gam1_from_nan_opt(c_timing);
    vals[2] = gam1_from_nan_opt(c_load);
    vals[3] = gam1_from_nan_opt(c_effort);
    vals[4] = gam1_from_nan_opt(c_sym);
    vals[5] = gam1_from_nan_opt(c_cp);

    weights[0] = cfg.w_perf_speed;
    weights[1] = cfg.w_assist_timing;
    weights[2] = cfg.w_load_safety;
    weights[3] = cfg.w_effort_zone;
    weights[4] = cfg.w_symmetry;
    weights[5] = cfg.w_comfort_pain;

    gam1_weighted_mean(vals, weights, 6, &linear_blend, &total_w);
    if (!gam1_apply_safety_gate(
            mode,
            cfg.instability_penalty_factor,
            cfg.torque_saturation_gate,
            ep->joint_safety_violation,
            ep->stability_intervention,
            ep->torque_saturated,
            vals[2],
            gam1_from_nan_opt(ep->pain_rating),
            &gate)) {
        return out;
    }

    out.n_components = 6;
    for (i = 0; i < 6; ++i) {
        out.components[i] = vals[i].present ? vals[i].value : 0.0;
    }
    out.value = (total_w > 0.0) ? clamp01(linear_blend * gate) : 0.0;
    return out;
}

AutonomyScore score_ankle_gait_cycle(const AnkleGaitCycle *ep) {
    AutonomyScore out = gam1_empty_autonomy_score();
    gam1_safety_mode_t mode;
    gam1_ankle_config_t cfg;
    double c_mtc, c_push, c_timing, c_load, c_sym, c_effort, c_cp;
    gam1_opt_t vals[7];
    double weights[7];
    double linear_blend = 0.0, total_w = 0.0, gate = 1.0;
    int i;

    if (ep == NULL || (ep->safety_mode != 0 && ep->safety_mode != 1)) {
        return out;
    }
    if (!isfinite(ep->mtc_m) ||
        !gam1_nan_opt_ok(ep->push_off_power_ratio) ||
        !gam1_nan_opt_ok(ep->dorsi_phase_error_norm) ||
        !gam1_nan_opt_ok(ep->plantar_phase_error_norm) ||
        !gam1_nan_opt_ok(ep->peak_ankle_moment_norm) ||
        !gam1_nan_opt_ok(ep->step_len_paretic_m) ||
        !gam1_nan_opt_ok(ep->step_len_nonparetic_m) ||
        !gam1_nan_opt_ok(ep->symmetry_index_override) ||
        !gam1_nan_opt_ok(ep->user_effort_proxy) ||
        !gam1_nan_opt_ok(ep->comfort_rating) ||
        !gam1_nan_opt_ok(ep->pain_rating)) {
        return out;
    }

    mode = (gam1_safety_mode_t)ep->safety_mode;
    cfg = gam1_ankle_config_for_week(ep->week_of_rehab, mode);

    c_mtc = score_ankle_mtc(ep->mtc_m, cfg.mtc_safe_m, cfg.sigma_mtc_m);
    c_push = score_ankle_push_off(
        ep->push_off_power_ratio, cfg.target_push_off_ratio, cfg.sigma_push_off
    );
    c_timing = score_ankle_timing(
        ep->dorsi_phase_error_norm,
        ep->plantar_phase_error_norm,
        cfg.sigma_timing_error,
        ep->torque_saturated,
        cfg.torque_saturation_penalty
    );
    c_load = score_ankle_load_safety(
        ep->peak_ankle_moment_norm,
        ep->joint_safety_violation,
        cfg.safe_ankle_moment_max,
        cfg.sigma_moment_norm
    );
    c_sym = score_knee_symmetry(
        ep->step_len_paretic_m, ep->step_len_nonparetic_m, ep->symmetry_index_override
    );
    c_effort = score_knee_effort(ep->user_effort_proxy, cfg.target_effort, cfg.sigma_effort);
    c_cp = score_comfort_pain(ep->comfort_rating, ep->pain_rating);

    vals[0] = gam1_from_nan_opt(c_mtc);
    vals[1] = gam1_from_nan_opt(c_push);
    vals[2] = gam1_from_nan_opt(c_timing);
    vals[3] = gam1_from_nan_opt(c_load);
    vals[4] = gam1_from_nan_opt(c_sym);
    vals[5] = gam1_from_nan_opt(c_effort);
    vals[6] = gam1_from_nan_opt(c_cp);

    weights[0] = cfg.w_mtc;
    weights[1] = cfg.w_push_off;
    weights[2] = cfg.w_timing;
    weights[3] = cfg.w_load_safety;
    weights[4] = cfg.w_symmetry;
    weights[5] = cfg.w_effort;
    weights[6] = cfg.w_comfort_pain;

    gam1_weighted_mean(vals, weights, 7, &linear_blend, &total_w);
    if (ep->mtc_m <= 0.0 && mode == GAM1_SAFETY_GATED) {
        gate = 0.0;
    } else if (!gam1_apply_safety_gate(
                   mode,
                   cfg.instability_penalty_factor,
                   cfg.torque_saturation_gate,
                   ep->joint_safety_violation,
                   ep->stability_intervention,
                   ep->torque_saturated,
                   vals[3],
                   gam1_from_nan_opt(ep->pain_rating),
                   &gate)) {
        return out;
    }

    out.n_components = 7;
    for (i = 0; i < 7; ++i) {
        out.components[i] = vals[i].present ? vals[i].value : 0.0;
    }
    out.value = (total_w > 0.0) ? clamp01(linear_blend * gate) : 0.0;
    return out;
}

AutonomyScore score_arm_reach(const ArmReachEpisode *ep) {
    AutonomyScore out = gam1_empty_autonomy_score();
    gam1_safety_mode_t mode;
    gam1_arm_config_t cfg;
    int eff_phase;
    double c_task, c_smooth, c_effort, c_comp, c_load, c_cp;
    gam1_opt_t vals[6];
    double weights[6];
    double linear_blend = 0.0, total_w = 0.0, gate = 1.0;
    int i;

    if (ep == NULL || (ep->safety_mode != 0 && ep->safety_mode != 1)) {
        return out;
    }
    if (ep->phase < -1 || ep->phase > 2) {
        return out;
    }
    if (!isfinite(ep->endpoint_error_m) ||
        !gam1_nan_opt_ok(ep->endpoint_error_cm) ||
        !gam1_nan_opt_ok(ep->task_success) ||
        !gam1_nan_opt_ok(ep->jerk_norm) ||
        !gam1_nan_opt_ok(ep->active_effort_ratio) ||
        !gam1_nan_opt_ok(ep->user_force_share) ||
        !gam1_nan_opt_ok(ep->compensation_score) ||
        !gam1_nan_opt_ok(ep->peak_shoulder_moment_norm) ||
        !gam1_nan_opt_ok(ep->comfort_rating) ||
        !gam1_nan_opt_ok(ep->pain_rating)) {
        return out;
    }

    mode = (gam1_safety_mode_t)ep->safety_mode;
    eff_phase = (ep->phase == -1) ? (ep->week_of_rehab <= 3 ? 0 : 2) : ep->phase;
    cfg = gam1_arm_config_for_phase(eff_phase, mode);

    c_task = score_arm_task(
        ep->endpoint_error_m, ep->endpoint_error_cm, ep->task_success, cfg.sigma_err_cm
    );
    c_smooth = score_arm_smoothness(ep->jerk_norm, cfg.target_jerk_norm, cfg.sigma_jerk_norm);
    c_effort = score_arm_effort_balance(
        ep->user_force_share, ep->active_effort_ratio, cfg.target_effort, cfg.sigma_effort
    );
    c_comp = score_arm_compensation(ep->compensation_score);
    c_load = score_arm_load_safety(
        ep->peak_shoulder_moment_norm,
        ep->joint_safety_violation,
        cfg.safe_shoulder_moment_max,
        cfg.sigma_moment_norm
    );
    c_cp = score_comfort_pain(ep->comfort_rating, ep->pain_rating);

    vals[0] = gam1_from_nan_opt(c_task);
    vals[1] = gam1_from_nan_opt(c_smooth);
    vals[2] = gam1_from_nan_opt(c_effort);
    vals[3] = gam1_from_nan_opt(c_comp);
    vals[4] = gam1_from_nan_opt(c_load);
    vals[5] = gam1_from_nan_opt(c_cp);

    weights[0] = cfg.w_task;
    weights[1] = cfg.w_smoothness;
    weights[2] = cfg.w_effort_balance;
    weights[3] = cfg.w_compensation_control;
    weights[4] = cfg.w_load_safety;
    weights[5] = cfg.w_comfort_pain;

    gam1_weighted_mean(vals, weights, 6, &linear_blend, &total_w);
    if (!gam1_apply_safety_gate(
            mode,
            cfg.instability_penalty_factor,
            cfg.torque_saturation_gate,
            ep->joint_safety_violation,
            ep->stability_intervention,
            ep->torque_saturated,
            vals[4],
            gam1_from_nan_opt(ep->pain_rating),
            &gate)) {
        return out;
    }

    out.n_components = 6;
    for (i = 0; i < 6; ++i) {
        out.components[i] = vals[i].present ? vals[i].value : 0.0;
    }
    out.value = (total_w > 0.0) ? clamp01(linear_blend * gate) : 0.0;
    return out;
}

AutonomyScore score_functional_task(const FunctionalTaskEpisode *ep) {
    AutonomyScore out = gam1_empty_autonomy_score();
    gam1_safety_mode_t mode;
    gam1_task_config_t cfg;
    double t_ref, c_seg, c_res, c_cf;
    gam1_opt_t vals[3];
    double weights[3];
    double linear_blend = 0.0, total_w = 0.0, gate = 1.0;
    int i;

    if (ep == NULL || (ep->safety_mode != 0 && ep->safety_mode != 1)) {
        return out;
    }
    if (!gam1_nan_opt_ok(ep->p_knee) ||
        !gam1_nan_opt_ok(ep->p_ankle) ||
        !gam1_nan_opt_ok(ep->p_hip) ||
        !gam1_nan_opt_ok(ep->p_arm) ||
        !isfinite(ep->task_success) ||
        !isfinite(ep->duration_s) ||
        !gam1_nan_opt_ok(ep->reference_duration_s) ||
        !gam1_nan_opt_ok(ep->comfort_rating) ||
        !gam1_nan_opt_ok(ep->fatigue_rating) ||
        !gam1_nan_opt_ok(ep->pain_rating)) {
        return out;
    }

    mode = (gam1_safety_mode_t)ep->safety_mode;
    cfg = gam1_task_config_for_week(ep->week_of_rehab, mode);
    t_ref = isfinite(ep->reference_duration_s) ? ep->reference_duration_s : cfg.t_ref_s;

    c_seg = score_task_seg_quality(ep->p_knee, ep->p_ankle, ep->p_hip, ep->p_arm);
    c_res = score_task_result(ep->task_success, ep->duration_s, t_ref, cfg.sigma_duration_s);
    c_cf = score_task_comfort_fatigue(ep->comfort_rating, ep->fatigue_rating, ep->pain_rating);

    vals[0] = gam1_from_nan_opt(c_seg);
    vals[1] = gam1_from_nan_opt(c_res);
    vals[2] = gam1_from_nan_opt(c_cf);

    weights[0] = cfg.w_seg_quality;
    weights[1] = cfg.w_task_result;
    weights[2] = cfg.w_comfort_fatigue;

    gam1_weighted_mean(vals, weights, 3, &linear_blend, &total_w);

    if (mode == GAM1_SAFETY_PURE_LINEAR) {
        gate = 1.0;
    } else {
        gate = 1.0;
        if (ep->major_instability || ep->joint_safety_violation) {
            gate *= cfg.major_instability_penalty;
        }
        if (ep->torque_saturated) {
            gate *= cfg.torque_saturation_gate;
        }
        if (isfinite(ep->pain_rating)) {
            double pain_val = clamp01(ep->pain_rating);
            if (pain_val > 0.60) {
                gate *= fmax(0.0, (1.0 - pain_val) / 0.40);
            }
        }
        gate = fmax(0.0, gate);
    }

    out.n_components = 3;
    for (i = 0; i < 3; ++i) {
        out.components[i] = vals[i].present ? vals[i].value : 0.0;
    }
    out.value = (total_w > 0.0) ? clamp01(linear_blend * gate) : 0.0;
    return out;
}

/* --- Universal A_tau(p) & K_phi(p) Callback API --- */

double phi_prime_uniform(double tau) {
    double out = 0.0;
    return gam1_phi_prime(GAM1_LENS_UNIFORM, tau, &out) ? out : 0.0;
}

double phi_prime_early(double tau) {
    double out = 0.0;
    return gam1_phi_prime(GAM1_LENS_EARLY, tau, &out) ? out : 0.0;
}

double phi_prime_late(double tau) {
    double out = 0.0;
    return gam1_phi_prime(GAM1_LENS_LATE, tau, &out) ? out : 0.0;
}

double phi_prime_luxury(double tau) {
    double out = 0.0;
    return gam1_phi_prime(GAM1_LENS_LUXURY, tau, &out) ? out : 0.0;
}

double phi_prime_bandpass(double tau) {
    double out = 0.0;
    return gam1_phi_prime(GAM1_LENS_BANDPASS, tau, &out) ? out : 0.0;
}

void compute_A_tau(
    const double *scores,
    int n,
    const double *taus,
    int n_taus,
    ATauEntry *out_entries
) {
    int j, i;
    if (out_entries == NULL || taus == NULL || n_taus <= 0) {
        return;
    }
    for (j = 0; j < n_taus; ++j) {
        double tau = taus[j];
        int count = 0;
        if (n > 0 && scores != NULL && isfinite(tau)) {
            for (i = 0; i < n; ++i) {
                if (clamp01(scores[i]) > tau) {
                    count += 1;
                }
            }
        }
        out_entries[j].tau = tau;
        out_entries[j].count = count;
        out_entries[j].fraction = (n > 0 && scores != NULL) ? ((double)count / (double)n) : 0.0;
    }
}

double compute_K_phi(const double *scores, int n, PhiPrimeFn phi_prime) {
    static const double GL16_NODES[16] = {
        -9.89400934991649939e-01, -9.44575023073232600e-01,
        -8.65631202387831755e-01, -7.55404408355002999e-01,
        -6.17876244402643771e-01, -4.58016777657227370e-01,
        -2.81603550779258915e-01, -9.50125098376374405e-02,
         9.50125098376374405e-02,  2.81603550779258915e-01,
         4.58016777657227370e-01,  6.17876244402643771e-01,
         7.55404408355002999e-01,  8.65631202387831755e-01,
         9.44575023073232600e-01,  9.89400934991649939e-01
    };
    static const double GL16_WEIGHTS[16] = {
        2.71524594117540582e-02, 6.22535239386477757e-02,
        9.51585116824928967e-02, 1.24628971255533946e-01,
        1.49595988816576819e-01, 1.69156519395002564e-01,
        1.82603415044923612e-01, 1.89450610455068474e-01,
        1.89450610455068474e-01, 1.82603415044923612e-01,
        1.69156519395002564e-01, 1.49595988816576819e-01,
        1.24628971255533946e-01, 9.51585116824928967e-02,
        6.22535239386477757e-02, 2.71524594117540582e-02
    };
    static const double FIXED_BPS[8] = {
        0.0, 0.50, 0.50 + 1e-6, 0.50 + 1e-4, 0.50 + 1e-2, 0.55, 0.85, 1.0
    };
    double stack_scores[GAM1_STACK_CAP];
    double stack_bps[GAM1_STACK_CAP + 8];
    double *clamped = stack_scores;
    double *bps = stack_bps;
    size_t n_bps;
    double total = 0.0;
    int i, idx = 0;

    if (scores == NULL || n <= 0 || phi_prime == NULL) {
        return 0.0;
    }
    n_bps = (size_t)n + 8;
    if ((size_t)n > GAM1_STACK_CAP) {
        clamped = (double *)malloc((size_t)n * sizeof(double));
        bps = (double *)malloc(n_bps * sizeof(double));
        if (clamped == NULL || bps == NULL) {
            free(clamped);
            free(bps);
            return 0.0;
        }
    }
    for (i = 0; i < n; ++i) {
        double c = clamp01(scores[i]);
        clamped[i] = c;
        bps[i] = c;
    }
    for (i = 0; i < 8; ++i) {
        bps[(size_t)n + (size_t)i] = FIXED_BPS[i];
    }
    qsort(clamped, (size_t)n, sizeof(double), gam1_cmp_double_asc);
    qsort(bps, n_bps, sizeof(double), gam1_cmp_double_asc);

    for (size_t b_idx = 0; b_idx + 1 < n_bps; ++b_idx) {
        double a = bps[b_idx];
        double b = bps[b_idx + 1];
        double mid, half, frac, sub = 0.0;
        int m;
        if (b <= a) {
            continue;
        }
        mid = 0.5 * (a + b);
        half = 0.5 * (b - a);
        while (idx < n && clamped[idx] <= mid) {
            idx += 1;
        }
        frac = (double)(n - idx) / (double)n;
        if (frac == 0.0) {
            continue;
        }
        for (m = 0; m < 16; ++m) {
            sub += GL16_WEIGHTS[m] * phi_prime(mid + half * GL16_NODES[m]);
        }
        total += frac * half * sub;
    }

    if ((size_t)n > GAM1_STACK_CAP) {
        free(clamped);
        free(bps);
    }
    return total;
}
