/*
 * Zoe Swellmark GAM-1 Biomechanics Autonomy Monitor - C99 Unit Tests & --parity CLI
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

#include <ctype.h>
#include <errno.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define ASSERT_TRUE(cond)                                                         \
    do {                                                                          \
        if (!(cond)) {                                                            \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);       \
            return 1;                                                             \
        }                                                                         \
    } while (0)

#define ASSERT_NEAR(actual, expected, tol)                                        \
    do {                                                                          \
        double _a = (actual);                                                     \
        double _e = (expected);                                                   \
        if (!isfinite(_a) || fabs(_a - _e) >= (tol)) {                            \
            fprintf(stderr, "FAIL %s:%d: %.17g != %.17g (tol=%.3g)\n",            \
                    __FILE__, __LINE__, _a, _e, (tol));                           \
            return 1;                                                             \
        }                                                                         \
    } while (0)

static int parse_double_strict(const char *tok, double *out) {
    char *end = NULL;
    double val;
    if (tok == NULL || tok[0] == '\0') {
        return 0;
    }
    errno = 0;
    val = strtod(tok, &end);
    if (end == tok || *end != '\0') {
        return 0;
    }
    if (errno == ERANGE && !isfinite(val)) {
        /* Keep +/-inf if overflowed so finite check handles it cleanly. */
    }
    *out = val;
    return 1;
}

static int parse_opt_double(const char *tok, gam1_opt_t *out) {
    double v = 0.0;
    if (tok == NULL) {
        return 0;
    }
    if (strcmp(tok, "none") == 0) {
        *out = gam1_opt_none();
        return 1;
    }
    if (!parse_double_strict(tok, &v)) {
        return 0;
    }
    *out = gam1_opt_some(v);
    return 1;
}

static int parse_int_strict(const char *tok, int *out) {
    char *end = NULL;
    long v;
    if (tok == NULL || tok[0] == '\0') {
        return 0;
    }
    errno = 0;
    v = strtol(tok, &end, 10);
    if (errno != 0 || end == tok || *end != '\0') {
        return 0;
    }
    *out = (int)v;
    return 1;
}

static int parse_bool_strict(const char *tok, int *out) {
    if (tok == NULL) {
        return 0;
    }
    if (strcmp(tok, "0") == 0) {
        *out = 0;
        return 1;
    }
    if (strcmp(tok, "1") == 0) {
        *out = 1;
        return 1;
    }
    return 0;
}

static int parse_safety_mode(const char *tok, gam1_safety_mode_t *out) {
    if (tok == NULL) {
        return 0;
    }
    if (strcmp(tok, "safety_gated") == 0) {
        *out = GAM1_SAFETY_GATED;
        return 1;
    }
    if (strcmp(tok, "pure_linear") == 0) {
        *out = GAM1_SAFETY_PURE_LINEAR;
        return 1;
    }
    return 0;
}

static int parse_arm_phase(const char *tok, int *out) {
    if (tok == NULL) {
        return 0;
    }
    if (strcmp(tok, "0") == 0 || strcmp(tok, "early") == 0) {
        *out = 0;
        return 1;
    }
    if (strcmp(tok, "1") == 0 || strcmp(tok, "middle") == 0 || strcmp(tok, "mid") == 0) {
        *out = 1;
        return 1;
    }
    if (strcmp(tok, "2") == 0 || strcmp(tok, "late") == 0) {
        *out = 2;
        return 1;
    }
    return 0;
}

static int parse_nan_opt_double(const char *tok, double *out) {
    if (tok == NULL) {
        return 0;
    }
    if (strcmp(tok, "none") == 0) {
        *out = (double)NAN;
        return 1;
    }
    return parse_double_strict(tok, out);
}

static PhiPrimeFn parse_phi_prime_fn(const char *tok) {
    if (tok == NULL) {
        return NULL;
    }
    if (strcmp(tok, "uniform") == 0) {
        return phi_prime_uniform;
    }
    if (strcmp(tok, "early") == 0) {
        return phi_prime_early;
    }
    if (strcmp(tok, "late") == 0) {
        return phi_prime_late;
    }
    if (strcmp(tok, "luxury") == 0) {
        return phi_prime_luxury;
    }
    if (strcmp(tok, "bandpass") == 0) {
        return phi_prime_bandpass;
    }
    return NULL;
}

static int parse_lens(const char *tok, gam1_lens_t *out) {
    if (tok == NULL) {
        return 0;
    }
    if (strcmp(tok, "uniform") == 0) {
        *out = GAM1_LENS_UNIFORM;
        return 1;
    }
    if (strcmp(tok, "early") == 0) {
        *out = GAM1_LENS_EARLY;
        return 1;
    }
    if (strcmp(tok, "late") == 0) {
        *out = GAM1_LENS_LATE;
        return 1;
    }
    if (strcmp(tok, "luxury") == 0) {
        *out = GAM1_LENS_LUXURY;
        return 1;
    }
    if (strcmp(tok, "bandpass") == 0) {
        *out = GAM1_LENS_BANDPASS;
        return 1;
    }
    return 0;
}

static char *read_line_dynamic(FILE *fp) {
    size_t cap = 512;
    size_t len = 0;
    char *buf = (char *)malloc(cap);
    if (buf == NULL) {
        return NULL;
    }
    for (;;) {
        if (fgets(buf + len, (int)(cap - len), fp) == NULL) {
            if (len == 0) {
                free(buf);
                return NULL;
            }
            break;
        }
        len += strlen(buf + len);
        if (len > 0 && buf[len - 1] == '\n') {
            break;
        }
        if (len + 1 >= cap) {
            size_t new_cap = cap * 2;
            char *next = (char *)realloc(buf, new_cap);
            if (next == NULL) {
                free(buf);
                return NULL;
            }
            buf = next;
            cap = new_cap;
        }
    }
    return buf;
}

static int tokenize_whitespace(char *line, char ***out_tokens, size_t *out_count) {
    size_t cap = 32;
    size_t count = 0;
    char **tokens = (char **)malloc(cap * sizeof(char *));
    char *p = line;
    if (tokens == NULL) {
        return 0;
    }
    while (*p != '\0') {
        while (*p != '\0' && isspace((unsigned char)*p)) {
            ++p;
        }
        if (*p == '\0') {
            break;
        }
        if (count == cap) {
            size_t new_cap = cap * 2;
            char **next = (char **)realloc(tokens, new_cap * sizeof(char *));
            if (next == NULL) {
                free(tokens);
                return 0;
            }
            tokens = next;
            cap = new_cap;
        }
        tokens[count++] = p;
        while (*p != '\0' && !isspace((unsigned char)*p)) {
            ++p;
        }
        if (*p != '\0') {
            *p = '\0';
            ++p;
        }
    }
    *out_tokens = tokens;
    *out_count = count;
    return 1;
}

static void handle_parity_tokens(char **tok, size_t ntok) {
    const char *cmd = tok[0];

    if (strcmp(cmd, "KNEE") == 0) {
        int week = 0;
        gam1_safety_mode_t mode;
        gam1_knee_episode_t ep = gam1_knee_episode_default(0.0);
        gam1_knee_config_t cfg;
        gam1_knee_breakdown_t bd;
        if (ntok != 16 ||
            !parse_int_strict(tok[1], &week) ||
            !parse_safety_mode(tok[2], &mode) ||
            !parse_double_strict(tok[3], &ep.speed_m_s) ||
            !parse_double_strict(tok[4], &ep.target_speed_m_s) ||
            !parse_opt_double(tok[5], &ep.step_len_paretic_m) ||
            !parse_opt_double(tok[6], &ep.step_len_nonparetic_m) ||
            !parse_opt_double(tok[7], &ep.symmetry_index_override) ||
            !parse_opt_double(tok[8], &ep.peak_knee_moment_norm) ||
            !parse_bool_strict(tok[9], &ep.joint_safety_violation) ||
            !parse_opt_double(tok[10], &ep.user_effort_proxy) ||
            !parse_opt_double(tok[11], &ep.phase_error_norm) ||
            !parse_bool_strict(tok[12], &ep.torque_saturated) ||
            !parse_opt_double(tok[13], &ep.comfort_rating) ||
            !parse_opt_double(tok[14], &ep.pain_rating) ||
            !parse_bool_strict(tok[15], &ep.stability_intervention)) {
            printf("ERR invalid_knee_args\n");
            return;
        }
        ep.week_of_rehab = week;
        cfg = gam1_knee_config_for_week(week, mode);
        bd = gam1_score_knee_gait(&ep, &cfg);
        if (!bd.valid) {
            printf("ERR invalid_knee_input\n");
            return;
        }
        printf("OK %.17g %.17g %.17g %.17g\n",
               bd.p_exo_gait, bd.p_control, bd.p_rehab, bd.safety_gate);
        return;
    }

    if (strcmp(cmd, "ANKLE") == 0) {
        int week = 0;
        gam1_safety_mode_t mode;
        gam1_ankle_episode_t ep = gam1_ankle_episode_default(0.0);
        gam1_ankle_config_t cfg;
        gam1_ankle_breakdown_t bd;
        if (ntok != 17 ||
            !parse_int_strict(tok[1], &week) ||
            !parse_safety_mode(tok[2], &mode) ||
            !parse_double_strict(tok[3], &ep.mtc_m) ||
            !parse_opt_double(tok[4], &ep.push_off_power_ratio) ||
            !parse_opt_double(tok[5], &ep.dorsi_phase_error_norm) ||
            !parse_opt_double(tok[6], &ep.plantar_phase_error_norm) ||
            !parse_opt_double(tok[7], &ep.peak_ankle_moment_norm) ||
            !parse_bool_strict(tok[8], &ep.joint_safety_violation) ||
            !parse_opt_double(tok[9], &ep.step_len_paretic_m) ||
            !parse_opt_double(tok[10], &ep.step_len_nonparetic_m) ||
            !parse_opt_double(tok[11], &ep.symmetry_index_override) ||
            !parse_opt_double(tok[12], &ep.user_effort_proxy) ||
            !parse_bool_strict(tok[13], &ep.torque_saturated) ||
            !parse_opt_double(tok[14], &ep.comfort_rating) ||
            !parse_opt_double(tok[15], &ep.pain_rating) ||
            !parse_bool_strict(tok[16], &ep.stability_intervention)) {
            printf("ERR invalid_ankle_args\n");
            return;
        }
        ep.week_of_rehab = week;
        cfg = gam1_ankle_config_for_week(week, mode);
        bd = gam1_score_ankle(&ep, &cfg);
        if (!bd.valid) {
            printf("ERR invalid_ankle_input\n");
            return;
        }
        printf("OK %.17g %.17g\n", bd.p_ankle, bd.safety_gate);
        return;
    }

    if (strcmp(cmd, "ARM") == 0) {
        int week = 0;
        gam1_safety_mode_t mode;
        gam1_arm_episode_t ep = gam1_arm_episode_default(0.0);
        gam1_arm_config_t cfg;
        gam1_arm_breakdown_t bd;
        if (ntok != 16 ||
            !parse_int_strict(tok[1], &week) ||
            !parse_safety_mode(tok[2], &mode) ||
            !parse_double_strict(tok[3], &ep.endpoint_error_m) ||
            !parse_opt_double(tok[4], &ep.endpoint_error_cm) ||
            !parse_opt_double(tok[5], &ep.task_success) ||
            !parse_opt_double(tok[6], &ep.jerk_norm) ||
            !parse_opt_double(tok[7], &ep.active_effort_ratio) ||
            !parse_opt_double(tok[8], &ep.user_force_share) ||
            !parse_opt_double(tok[9], &ep.compensation_score) ||
            !parse_opt_double(tok[10], &ep.peak_shoulder_moment_norm) ||
            !parse_bool_strict(tok[11], &ep.joint_safety_violation) ||
            !parse_bool_strict(tok[12], &ep.torque_saturated) ||
            !parse_opt_double(tok[13], &ep.comfort_rating) ||
            !parse_opt_double(tok[14], &ep.pain_rating) ||
            !parse_bool_strict(tok[15], &ep.stability_intervention)) {
            printf("ERR invalid_arm_args\n");
            return;
        }
        ep.week_of_rehab = week;
        cfg = gam1_arm_config_for_week(week, mode);
        bd = gam1_score_arm(&ep, &cfg);
        if (!bd.valid) {
            printf("ERR invalid_arm_input\n");
            return;
        }
        printf("OK %.17g %.17g\n", bd.p_arm, bd.safety_gate);
        return;
    }

    if (strcmp(cmd, "TASK") == 0) {
        int week = 0;
        gam1_safety_mode_t mode;
        gam1_task_episode_t ep = gam1_task_episode_default();
        gam1_task_config_t cfg;
        gam1_task_breakdown_t bd;
        if (ntok != 16 ||
            !parse_int_strict(tok[1], &week) ||
            !parse_safety_mode(tok[2], &mode) ||
            !parse_opt_double(tok[3], &ep.p_knee) ||
            !parse_opt_double(tok[4], &ep.p_ankle) ||
            !parse_opt_double(tok[5], &ep.p_hip) ||
            !parse_opt_double(tok[6], &ep.p_arm) ||
            !parse_double_strict(tok[7], &ep.task_success) ||
            !parse_double_strict(tok[8], &ep.duration_s) ||
            !parse_opt_double(tok[9], &ep.reference_duration_s) ||
            !parse_opt_double(tok[10], &ep.comfort_rating) ||
            !parse_opt_double(tok[11], &ep.fatigue_rating) ||
            !parse_opt_double(tok[12], &ep.pain_rating) ||
            !parse_bool_strict(tok[13], &ep.major_instability) ||
            !parse_bool_strict(tok[14], &ep.joint_safety_violation) ||
            !parse_bool_strict(tok[15], &ep.torque_saturated)) {
            printf("ERR invalid_task_args\n");
            return;
        }
        ep.week_of_rehab = week;
        cfg = gam1_task_config_for_week(week, mode);
        bd = gam1_score_task(&ep, &cfg);
        if (!bd.valid) {
            printf("ERR invalid_task_input\n");
            return;
        }
        printf("OK %.17g %.17g\n", bd.p_task, bd.safety_gate);
        return;
    }

    if (strcmp(cmd, "LENS") == 0) {
        gam1_lens_t lens;
        double tau = 0.0, ph = 0.0, pp = 0.0;
        if (ntok != 3 ||
            !parse_lens(tok[1], &lens) ||
            !parse_double_strict(tok[2], &tau)) {
            printf("ERR invalid_lens_args\n");
            return;
        }
        if (!gam1_phi(lens, tau, &ph) || !gam1_phi_prime(lens, tau, &pp)) {
            printf("ERR invalid_lens_input\n");
            return;
        }
        printf("OK %.17g %.17g\n", ph, pp);
        return;
    }

    if (strcmp(cmd, "VOLUME") == 0) {
        gam1_lens_t lens;
        double tau = 0.0;
        int n_int = 0;
        size_t n = 0;
        size_t i;
        double *scores = NULL;
        size_t a_tau = 0;
        double a_tilde = 0.0, k_phi = 0.0, stieltjes = 0.0, staircase = 0.0;
        if (ntok < 4 ||
            !parse_lens(tok[1], &lens) ||
            !parse_double_strict(tok[2], &tau) ||
            !parse_int_strict(tok[3], &n_int) ||
            n_int < 0 ||
            ntok != (size_t)(4 + n_int)) {
            printf("ERR invalid_volume_args\n");
            return;
        }
        n = (size_t)n_int;
        if (n > 0) {
            scores = (double *)malloc(n * sizeof(double));
            if (scores == NULL) {
                printf("ERR oom\n");
                return;
            }
            for (i = 0; i < n; ++i) {
                if (!parse_double_strict(tok[4 + i], &scores[i])) {
                    free(scores);
                    printf("ERR invalid_score\n");
                    return;
                }
            }
        }
        if (!gam1_accessible_volume(scores, n, tau, &a_tau) ||
            !gam1_normalized_accessible_volume(scores, n, tau, &a_tilde) ||
            !gam1_compute_k_phi(scores, n, lens, &k_phi) ||
            !gam1_exact_stieltjes_k_phi(scores, n, lens, &stieltjes) ||
            !gam1_exact_staircase_integral(scores, n, &staircase)) {
            free(scores);
            printf("ERR invalid_volume_input\n");
            return;
        }
        free(scores);
        printf("OK %zu %.17g %.17g %.17g %.17g\n",
               a_tau, a_tilde, k_phi, stieltjes, staircase);
        return;
    }

    if (strcmp(cmd, "ARM_PHASE") == 0) {
        int phase = 0;
        gam1_safety_mode_t mode;
        ArmReachEpisode ep = arm_reach_episode_default(0.0);
        AutonomyScore sc;
        if (ntok != 16 ||
            !parse_arm_phase(tok[1], &phase) ||
            !parse_safety_mode(tok[2], &mode) ||
            !parse_double_strict(tok[3], &ep.endpoint_error_m) ||
            !parse_nan_opt_double(tok[4], &ep.endpoint_error_cm) ||
            !parse_nan_opt_double(tok[5], &ep.task_success) ||
            !parse_nan_opt_double(tok[6], &ep.jerk_norm) ||
            !parse_nan_opt_double(tok[7], &ep.active_effort_ratio) ||
            !parse_nan_opt_double(tok[8], &ep.user_force_share) ||
            !parse_nan_opt_double(tok[9], &ep.compensation_score) ||
            !parse_nan_opt_double(tok[10], &ep.peak_shoulder_moment_norm) ||
            !parse_bool_strict(tok[11], &ep.joint_safety_violation) ||
            !parse_bool_strict(tok[12], &ep.torque_saturated) ||
            !parse_nan_opt_double(tok[13], &ep.comfort_rating) ||
            !parse_nan_opt_double(tok[14], &ep.pain_rating) ||
            !parse_bool_strict(tok[15], &ep.stability_intervention)) {
            printf("ERR invalid_arm_phase_args\n");
            return;
        }
        ep.phase = phase;
        ep.safety_mode = (int)mode;
        sc = score_arm_reach(&ep);
        if (sc.n_components == 0) {
            printf("ERR invalid_arm_phase_input\n");
            return;
        }
        printf("OK %.17g %.17g %.17g %.17g %.17g %.17g %.17g\n",
               sc.value, sc.components[0], sc.components[1], sc.components[2],
               sc.components[3], sc.components[4], sc.components[5]);
        return;
    }

    if (strcmp(cmd, "KPHI_CALLBACK") == 0) {
        PhiPrimeFn fn;
        int n_int = 0;
        int i;
        double *scores = NULL;
        double taus[3] = {0.50, 0.70, 0.85};
        ATauEntry entries[3];
        double k_phi = 0.0;
        if (ntok < 3 ||
            (fn = parse_phi_prime_fn(tok[1])) == NULL ||
            !parse_int_strict(tok[2], &n_int) ||
            n_int < 0 ||
            ntok != (size_t)(3 + n_int)) {
            printf("ERR invalid_kphi_callback_args\n");
            return;
        }
        if (n_int > 0) {
            scores = (double *)malloc((size_t)n_int * sizeof(double));
            if (scores == NULL) {
                printf("ERR oom\n");
                return;
            }
            for (i = 0; i < n_int; ++i) {
                if (!parse_double_strict(tok[3 + i], &scores[i]) || !isfinite(scores[i])) {
                    free(scores);
                    printf("ERR invalid_kphi_callback_score\n");
                    return;
                }
            }
        }
        compute_A_tau(scores, n_int, taus, 3, entries);
        k_phi = compute_K_phi(scores, n_int, fn);
        free(scores);
        printf("OK %.17g %.17g %.17g %.17g\n",
               k_phi, entries[0].fraction, entries[1].fraction, entries[2].fraction);
        return;
    }

    printf("ERR unknown_command\n");
}

static int run_parity_mode(void) {
    char *line;
    while ((line = read_line_dynamic(stdin)) != NULL) {
        char **tokens = NULL;
        size_t ntok = 0;
        if (!tokenize_whitespace(line, &tokens, &ntok)) {
            free(line);
            return 1;
        }
        if (ntok > 0 && tokens[0][0] != '#') {
            handle_parity_tokens(tokens, ntok);
        }
        free(tokens);
        free(line);
    }
    return 0;
}

static int run_unit_tests(void) {
    /* 1. Lens boundary & Stieltjes vs K_phi & staircase == mean */
    {
        gam1_lens_t lenses[5] = {
            GAM1_LENS_UNIFORM,
            GAM1_LENS_EARLY,
            GAM1_LENS_LATE,
            GAM1_LENS_LUXURY,
            GAM1_LENS_BANDPASS
        };
        double scores[6] = {0.15, 0.42, 0.68, 0.75, 0.88, 0.94};
        double mean = 0.0;
        double staircase = 0.0;
        size_t i;
        for (i = 0; i < 6; ++i) {
            mean += scores[i];
        }
        mean /= 6.0;
        ASSERT_TRUE(gam1_exact_staircase_integral(scores, 6, &staircase));
        ASSERT_NEAR(staircase, mean, 1e-12);

        for (i = 0; i < 5; ++i) {
            double p0 = -1.0, p1 = -1.0, k1 = 0.0, k2 = 0.0, pp_neg = 1.0, pp_hi = 1.0;
            ASSERT_TRUE(gam1_phi(lenses[i], 0.0, &p0));
            ASSERT_TRUE(gam1_phi(lenses[i], 1.0, &p1));
            ASSERT_NEAR(p0, 0.0, 1e-12);
            ASSERT_NEAR(p1, 1.0, 1e-12);
            ASSERT_TRUE(gam1_phi_prime(lenses[i], -0.01, &pp_neg));
            ASSERT_TRUE(gam1_phi_prime(lenses[i], 1.01, &pp_hi));
            ASSERT_NEAR(pp_neg, 0.0, 1e-15);
            ASSERT_NEAR(pp_hi, 0.0, 1e-15);
            ASSERT_TRUE(gam1_compute_k_phi(scores, 6, lenses[i], &k1));
            ASSERT_TRUE(gam1_exact_stieltjes_k_phi(scores, 6, lenses[i], &k2));
            ASSERT_NEAR(k1, k2, 1e-12);
        }

        /* Empty slice behavior */
        {
            size_t cnt = 99;
            double ratio = 99.0, kp = 99.0, st = 99.0, sc = 99.0;
            ASSERT_TRUE(gam1_accessible_volume(NULL, 0, 0.5, &cnt) && cnt == 0);
            ASSERT_TRUE(gam1_normalized_accessible_volume(NULL, 0, 0.5, &ratio) && ratio == 0.0);
            ASSERT_TRUE(gam1_compute_k_phi(NULL, 0, GAM1_LENS_LATE, &kp) && kp == 0.0);
            ASSERT_TRUE(gam1_exact_stieltjes_k_phi(NULL, 0, GAM1_LENS_LATE, &st) && st == 0.0);
            ASSERT_TRUE(gam1_exact_staircase_integral(NULL, 0, &sc) && sc == 0.0);
        }
    }

    /* 2. NaN / Inf rejection */
    {
        double nan_val = NAN;
        double inf_val = INFINITY;
        double out = 0.0;
        gam1_knee_episode_t kep = gam1_knee_episode_default(nan_val);
        gam1_ankle_episode_t aep = gam1_ankle_episode_default(0.02);
        gam1_arm_episode_t arm_ep = gam1_arm_episode_default(0.01);
        gam1_task_episode_t tep = gam1_task_episode_default();

        ASSERT_TRUE(!gam1_clamp01(nan_val, &out));
        ASSERT_TRUE(!gam1_clamp01(inf_val, &out));
        ASSERT_TRUE(!gam1_score_knee_gait(&kep, NULL).valid);

        aep.push_off_power_ratio = gam1_opt_some(inf_val);
        ASSERT_TRUE(!gam1_score_ankle(&aep, NULL).valid);

        arm_ep.compensation_score = gam1_opt_some(nan_val);
        ASSERT_TRUE(!gam1_score_arm(&arm_ep, NULL).valid);

        tep.p_knee = gam1_opt_some(-inf_val);
        ASSERT_TRUE(!gam1_score_task(&tep, NULL).valid);
    }

    /* 3. Knee Exo early/mid/late + safety_gated + missing channels */
    {
        gam1_knee_episode_t ep = gam1_knee_episode_default(0.78);
        gam1_knee_config_t early_cfg = gam1_knee_config_for_week(1, GAM1_SAFETY_GATED);
        gam1_knee_config_t mid_cfg = gam1_knee_config_for_week(4, GAM1_SAFETY_GATED);
        gam1_knee_config_t late_cfg = gam1_knee_config_for_week(7, GAM1_SAFETY_GATED);
        gam1_knee_breakdown_t bd_early, bd_mid, bd_late, bd_unsafe;

        ep.step_len_paretic_m = gam1_opt_some(0.55);
        ep.step_len_nonparetic_m = gam1_opt_some(0.58);
        ep.peak_knee_moment_norm = gam1_opt_some(0.85);
        ep.user_effort_proxy = gam1_opt_some(0.50);
        ep.phase_error_norm = gam1_opt_some(0.04);
        ep.comfort_rating = gam1_opt_some(0.85);
        ep.pain_rating = gam1_opt_some(0.10);

        bd_early = gam1_score_knee_gait(&ep, &early_cfg);
        bd_mid = gam1_score_knee_gait(&ep, &mid_cfg);
        bd_late = gam1_score_knee_gait(&ep, &late_cfg);
        ASSERT_TRUE(bd_early.valid && bd_mid.valid && bd_late.valid);
        ASSERT_TRUE(bd_mid.p_exo_gait > 0.70);

        ep.stability_intervention = 1;
        bd_unsafe = gam1_score_knee_gait(&ep, &mid_cfg);
        ASSERT_TRUE(bd_unsafe.valid);
        ASSERT_NEAR(bd_unsafe.safety_gate, 0.25, 1e-12);
        ASSERT_TRUE(bd_unsafe.p_exo_gait < 0.50);
    }

    /* 4. Ankle Exo hard MTC <= 0 => 0 rule */
    {
        gam1_ankle_episode_t ep = gam1_ankle_episode_default(0.0);
        gam1_ankle_config_t cfg_gated = gam1_ankle_config_for_week(2, GAM1_SAFETY_GATED);
        gam1_ankle_config_t cfg_linear = gam1_ankle_config_for_week(2, GAM1_SAFETY_PURE_LINEAR);
        gam1_ankle_breakdown_t bd_gated, bd_linear, bd_good;

        ep.push_off_power_ratio = gam1_opt_some(1.0);
        ep.dorsi_phase_error_norm = gam1_opt_some(0.01);
        ep.plantar_phase_error_norm = gam1_opt_some(0.01);
        ep.peak_ankle_moment_norm = gam1_opt_some(0.8);
        ep.comfort_rating = gam1_opt_some(0.95);
        ep.pain_rating = gam1_opt_some(0.0);

        bd_gated = gam1_score_ankle(&ep, &cfg_gated);
        bd_linear = gam1_score_ankle(&ep, &cfg_linear);
        ASSERT_TRUE(bd_gated.valid && bd_linear.valid);
        ASSERT_NEAR(bd_gated.p_ankle, 0.0, 1e-15);
        ASSERT_NEAR(bd_gated.safety_gate, 0.0, 1e-15);
        ASSERT_NEAR(bd_gated.mtc_score, 0.0, 1e-15);
        ASSERT_NEAR(bd_linear.safety_gate, 1.0, 1e-15);
        ASSERT_TRUE(bd_linear.p_ankle > 0.50);

        ep.mtc_m = 0.021;
        bd_good = gam1_score_ankle(&ep, &cfg_gated);
        ASSERT_TRUE(bd_good.valid && bd_good.p_ankle > 0.85);
    }

    /* 5. Upper-Limb 6-channel + legacy task_success fallback */
    {
        gam1_arm_episode_t ep = gam1_arm_episode_default(0.012);
        gam1_arm_config_t early_cfg = gam1_arm_config_for_week(2, GAM1_SAFETY_GATED);
        gam1_arm_config_t late_cfg = gam1_arm_config_for_week(5, GAM1_SAFETY_GATED);
        gam1_arm_breakdown_t bd_legacy, bd_full;

        ep.jerk_norm = gam1_opt_some(1.05);
        ep.active_effort_ratio = gam1_opt_some(0.45);
        ep.peak_shoulder_moment_norm = gam1_opt_some(0.80);
        ep.comfort_rating = gam1_opt_some(0.85);
        ep.pain_rating = gam1_opt_some(0.10);

        bd_legacy = gam1_score_arm(&ep, &early_cfg);
        ASSERT_TRUE(bd_legacy.valid && bd_legacy.p_arm > 0.70);

        ep.task_success = gam1_opt_some(1.0);
        ep.user_force_share = gam1_opt_some(0.56);
        ep.compensation_score = gam1_opt_some(0.10);
        bd_full = gam1_score_arm(&ep, &late_cfg);
        ASSERT_TRUE(bd_full.valid && bd_full.p_arm > 0.75);
    }

    /* 6. Multi-joint Functional Task p_task (walk_carry_place) */
    {
        gam1_task_episode_t ep = gam1_task_episode_default();
        gam1_task_config_t cfg = gam1_task_config_for_week(5, GAM1_SAFETY_GATED);
        gam1_task_breakdown_t bd_ok, bd_instab;

        ep.p_knee = gam1_opt_some(0.86);
        ep.p_ankle = gam1_opt_some(0.84);
        ep.p_arm = gam1_opt_some(0.88);
        ep.task_success = 1.0;
        ep.duration_s = 11.0;
        ep.comfort_rating = gam1_opt_some(0.85);
        ep.fatigue_rating = gam1_opt_some(0.20);
        ep.pain_rating = gam1_opt_some(0.10);

        bd_ok = gam1_score_task(&ep, &cfg);
        ASSERT_TRUE(bd_ok.valid && bd_ok.p_task > 0.85);

        ep.major_instability = 1;
        bd_instab = gam1_score_task(&ep, &cfg);
        ASSERT_TRUE(bd_instab.valid);
        ASSERT_NEAR(bd_instab.safety_gate, 0.30, 1e-12);
        ASSERT_NEAR(bd_instab.p_task, bd_ok.p_task * 0.30, 1e-12);
    }

    /* 7. Addendum #2 embedded API: AutonomyScore, clamp01, 3-phase ArmReachEpisode, compute_A_tau & compute_K_phi */
    {
        double scores[13] = {0.0, 0.15, 0.42, 0.50, 0.5005, 0.52, 0.55, 0.68, 0.75, 0.85, 0.88, 0.94, 1.0};
        double taus[3] = {0.50, 0.70, 0.85};
        ATauEntry entries[3];
        PhiPrimeFn fns[5] = {
            phi_prime_uniform,
            phi_prime_early,
            phi_prime_late,
            phi_prime_luxury,
            phi_prime_bandpass
        };
        gam1_lens_t lenses[5] = {
            GAM1_LENS_UNIFORM,
            GAM1_LENS_EARLY,
            GAM1_LENS_LATE,
            GAM1_LENS_LUXURY,
            GAM1_LENS_BANDPASS
        };
        int i;

        ASSERT_NEAR(clamp01((double)NAN), 0.0, 1e-15);
        ASSERT_NEAR(clamp01(-0.5), 0.0, 1e-15);
        ASSERT_NEAR(clamp01(0.37), 0.37, 1e-15);
        ASSERT_NEAR(clamp01(1.5), 1.0, 1e-15);

        compute_A_tau(scores, 13, taus, 3, entries);
        ASSERT_TRUE(entries[0].count == 9);
        ASSERT_TRUE(entries[1].count == 5);
        ASSERT_TRUE(entries[2].count == 3);
        ASSERT_NEAR(entries[0].fraction, 9.0 / 13.0, 1e-15);

        for (i = 0; i < 5; ++i) {
            double k_quad = compute_K_phi(scores, 13, fns[i]);
            double k_ref = 0.0;
            ASSERT_TRUE(gam1_compute_k_phi(scores, 13, lenses[i], &k_ref));
            ASSERT_NEAR(k_quad, k_ref, 1e-12);
        }

        /* KneeGaitCycle parity */
        {
            KneeGaitCycle k_ep = knee_gait_cycle_default(0.78);
            gam1_knee_episode_t k_m5 = gam1_knee_episode_default(0.78);
            gam1_knee_config_t k_cfg = gam1_knee_config_for_week(4, GAM1_SAFETY_GATED);
            AutonomyScore k_emb;
            gam1_knee_breakdown_t k_bd;
            k_ep.week_of_rehab = 4;
            k_ep.step_len_paretic_m = 0.55;
            k_ep.step_len_nonparetic_m = 0.58;
            k_ep.user_effort_proxy = 0.50;
            k_ep.comfort_rating = 0.85;
            k_m5.week_of_rehab = 4;
            k_m5.step_len_paretic_m = gam1_opt_some(0.55);
            k_m5.step_len_nonparetic_m = gam1_opt_some(0.58);
            k_m5.user_effort_proxy = gam1_opt_some(0.50);
            k_m5.comfort_rating = gam1_opt_some(0.85);
            k_emb = score_knee_gait_cycle(&k_ep);
            k_bd = gam1_score_knee_gait(&k_m5, &k_cfg);
            ASSERT_TRUE(k_emb.n_components == 6);
            ASSERT_NEAR(k_emb.value, k_bd.p_exo_gait, 1e-15);
        }

        /* AnkleGaitCycle MTC <= 0 => 0 */
        {
            AnkleGaitCycle a_ep = ankle_gait_cycle_default(0.0);
            AutonomyScore a_sc = score_ankle_gait_cycle(&a_ep);
            ASSERT_TRUE(a_sc.n_components == 7);
            ASSERT_NEAR(a_sc.value, 0.0, 1e-15);
            a_ep.mtc_m = 0.020;
            a_ep.push_off_power_ratio = 0.95;
            a_sc = score_ankle_gait_cycle(&a_ep);
            ASSERT_TRUE(a_sc.value > 0.90);
        }

        /* ArmReachEpisode 3 phases (0=early, 1=middle, 2=late) */
        {
            ArmReachEpisode r_ep = arm_reach_episode_default(0.010);
            AutonomyScore r_early, r_mid, r_late;
            r_ep.task_success = 1.0;
            r_ep.jerk_norm = 1.0;
            r_ep.user_force_share = 0.67;
            r_ep.compensation_score = 0.10;
            r_ep.peak_shoulder_moment_norm = 0.80;
            r_ep.comfort_rating = 0.85;
            r_ep.pain_rating = 0.10;

            r_ep.phase = 0;
            r_early = score_arm_reach(&r_ep);
            r_ep.phase = 1;
            r_mid = score_arm_reach(&r_ep);
            r_ep.phase = 2;
            r_late = score_arm_reach(&r_ep);
            ASSERT_TRUE(r_early.n_components == 6 && r_mid.n_components == 6 && r_late.n_components == 6);
            /* At m*=0.67, middle phase effort balance peaks at 1.0 */
            ASSERT_NEAR(r_mid.components[2], 1.0, 1e-15);
            ASSERT_TRUE(r_mid.components[2] > r_early.components[2]);
            ASSERT_TRUE(r_mid.components[2] > r_late.components[2]);
        }

        /* FunctionalTaskEpisode NAN-safe optional means */
        {
            FunctionalTaskEpisode f_ep = functional_task_episode_default();
            AutonomyScore f_sc;
            f_ep.p_knee = 0.90;
            f_ep.p_arm = 0.80;
            f_ep.duration_s = 10.0;
            f_ep.comfort_rating = 0.85;
            f_sc = score_functional_task(&f_ep);
            ASSERT_TRUE(f_sc.n_components == 3);
            ASSERT_NEAR(f_sc.components[0], 0.85, 1e-15);
            ASSERT_NEAR(f_sc.components[1], 1.0, 1e-15);
            ASSERT_NEAR(f_sc.components[2], 0.85, 1e-15);
            ASSERT_NEAR(f_sc.value, 0.60 * 0.85 + 0.25 * 1.0 + 0.15 * 0.85, 1e-12);
        }
    }

    printf("ALL C99 UNIT TESTS PASSED\n");
    return 0;
}

int main(int argc, char **argv) {
    if (argc >= 2 && strcmp(argv[1], "--parity") == 0) {
        return run_parity_mode();
    }
    return run_unit_tests();
}
