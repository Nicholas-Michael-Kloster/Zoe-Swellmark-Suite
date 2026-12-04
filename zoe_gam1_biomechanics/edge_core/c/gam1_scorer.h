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

#ifndef GAM1_SCORER_H
#define GAM1_SCORER_H

#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    int present;
    double value;
} gam1_opt_t;

typedef enum {
    GAM1_SAFETY_GATED = 0,
    GAM1_SAFETY_PURE_LINEAR = 1
} gam1_safety_mode_t;

typedef enum {
    GAM1_LENS_UNIFORM = 0,
    GAM1_LENS_EARLY = 1,
    GAM1_LENS_LATE = 2,
    GAM1_LENS_LUXURY = 3,
    GAM1_LENS_BANDPASS = 4
} gam1_lens_t;

static inline gam1_opt_t gam1_opt_none(void) {
    gam1_opt_t opt;
    opt.present = 0;
    opt.value = 0.0;
    return opt;
}

static inline gam1_opt_t gam1_opt_some(double value) {
    gam1_opt_t opt;
    opt.present = 1;
    opt.value = value;
    return opt;
}

/* --- Universal Accessible Volume A_tau(p) & K_phi(p) --- */

int gam1_clamp01(double value, double *out);

int gam1_accessible_volume(const double *scores, size_t n, double tau, size_t *out_count);

int gam1_normalized_accessible_volume(
    const double *scores,
    size_t n,
    double tau,
    double *out_ratio
);

int gam1_phi(gam1_lens_t lens, double tau, double *out_phi);

int gam1_phi_prime(gam1_lens_t lens, double tau, double *out_phi_prime);

int gam1_compute_k_phi(
    const double *scores,
    size_t n,
    gam1_lens_t lens,
    double *out_k_phi
);

int gam1_exact_stieltjes_k_phi(
    const double *scores,
    size_t n,
    gam1_lens_t lens,
    double *out_k_phi
);

int gam1_exact_staircase_integral(
    const double *scores,
    size_t n,
    double *out_area
);

/* --- Shared Safety Gate & Helpers --- */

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
);

/* --- Knee Exo (p_knee_gait) --- */

typedef struct {
    double speed_m_s;
    double target_speed_m_s;
    gam1_opt_t step_len_paretic_m;
    gam1_opt_t step_len_nonparetic_m;
    gam1_opt_t symmetry_index_override;
    gam1_opt_t peak_knee_moment_norm;
    int joint_safety_violation;
    gam1_opt_t user_effort_proxy;
    gam1_opt_t phase_error_norm;
    int torque_saturated;
    gam1_opt_t comfort_rating;
    gam1_opt_t pain_rating;
    int stability_intervention;
    int week_of_rehab;
} gam1_knee_episode_t;

typedef struct {
    double sigma_speed_m_s;
    double safe_knee_moment_max;
    double sigma_moment_norm;
    double target_effort;
    double sigma_effort;
    double sigma_phase_error;
    double torque_saturation_penalty;
    double torque_saturation_gate;
    double w_perf_speed;
    double w_assist_timing;
    double w_load_safety;
    double w_effort_zone;
    double w_symmetry;
    double w_comfort_pain;
    gam1_safety_mode_t safety_mode;
    double instability_penalty_factor;
} gam1_knee_config_t;

typedef struct {
    int valid;
    double p_exo_gait;
    double p_control;
    double p_rehab;
    double safety_gate;
} gam1_knee_breakdown_t;

gam1_knee_episode_t gam1_knee_episode_default(double speed_m_s);
gam1_knee_config_t gam1_knee_config_standard(gam1_safety_mode_t safety_mode);
gam1_knee_config_t gam1_knee_config_for_week(int week_of_rehab, gam1_safety_mode_t safety_mode);
gam1_knee_breakdown_t gam1_score_knee_gait(
    const gam1_knee_episode_t *episode,
    const gam1_knee_config_t *config
);

/* --- Ankle Exo (p_ankle, hard MTC <= 0 => 0) --- */

typedef struct {
    double mtc_m;
    gam1_opt_t push_off_power_ratio;
    gam1_opt_t dorsi_phase_error_norm;
    gam1_opt_t plantar_phase_error_norm;
    gam1_opt_t peak_ankle_moment_norm;
    int joint_safety_violation;
    gam1_opt_t step_len_paretic_m;
    gam1_opt_t step_len_nonparetic_m;
    gam1_opt_t symmetry_index_override;
    gam1_opt_t user_effort_proxy;
    int torque_saturated;
    gam1_opt_t comfort_rating;
    gam1_opt_t pain_rating;
    int stability_intervention;
    int week_of_rehab;
} gam1_ankle_episode_t;

typedef struct {
    double mtc_safe_m;
    double sigma_mtc_m;
    double target_push_off_ratio;
    double sigma_push_off;
    double sigma_timing_error;
    double safe_ankle_moment_max;
    double sigma_moment_norm;
    double target_effort;
    double sigma_effort;
    double torque_saturation_penalty;
    double torque_saturation_gate;
    double instability_penalty_factor;
    gam1_safety_mode_t safety_mode;
    double w_mtc;
    double w_push_off;
    double w_timing;
    double w_load_safety;
    double w_symmetry;
    double w_effort;
    double w_comfort_pain;
} gam1_ankle_config_t;

typedef struct {
    int valid;
    double p_ankle;
    double safety_gate;
    double mtc_score;
} gam1_ankle_breakdown_t;

gam1_ankle_episode_t gam1_ankle_episode_default(double mtc_m);
gam1_ankle_config_t gam1_ankle_config_early(gam1_safety_mode_t safety_mode);
gam1_ankle_config_t gam1_ankle_config_late(gam1_safety_mode_t safety_mode);
gam1_ankle_config_t gam1_ankle_config_for_week(int week_of_rehab, gam1_safety_mode_t safety_mode);
gam1_ankle_breakdown_t gam1_score_ankle(
    const gam1_ankle_episode_t *episode,
    const gam1_ankle_config_t *config
);

/* --- Upper-Limb Assistive Robot (p_arm, 6-channel + legacy task_success fallback) --- */

typedef struct {
    double endpoint_error_m;
    gam1_opt_t endpoint_error_cm;
    gam1_opt_t task_success;
    gam1_opt_t jerk_norm;
    gam1_opt_t active_effort_ratio;
    gam1_opt_t user_force_share;
    gam1_opt_t compensation_score;
    gam1_opt_t peak_shoulder_moment_norm;
    int joint_safety_violation;
    int torque_saturated;
    gam1_opt_t comfort_rating;
    gam1_opt_t pain_rating;
    int stability_intervention;
    int week_of_rehab;
} gam1_arm_episode_t;

typedef struct {
    double sigma_err_cm;
    double target_jerk_norm;
    double sigma_jerk_norm;
    double target_effort;
    double sigma_effort;
    double safe_shoulder_moment_max;
    double sigma_moment_norm;
    double torque_saturation_penalty;
    double torque_saturation_gate;
    double instability_penalty_factor;
    gam1_safety_mode_t safety_mode;
    double w_task;
    double w_smoothness;
    double w_effort_balance;
    double w_compensation_control;
    double w_load_safety;
    double w_comfort_pain;
} gam1_arm_config_t;

typedef struct {
    int valid;
    double p_arm;
    double safety_gate;
} gam1_arm_breakdown_t;

gam1_arm_episode_t gam1_arm_episode_default(double endpoint_error_m);
gam1_arm_config_t gam1_arm_config_early(gam1_safety_mode_t safety_mode);
gam1_arm_config_t gam1_arm_config_middle(gam1_safety_mode_t safety_mode);
gam1_arm_config_t gam1_arm_config_late(gam1_safety_mode_t safety_mode);
gam1_arm_config_t gam1_arm_config_for_phase(int phase, gam1_safety_mode_t safety_mode);
gam1_arm_config_t gam1_arm_config_for_week(int week_of_rehab, gam1_safety_mode_t safety_mode);
gam1_arm_breakdown_t gam1_score_arm(
    const gam1_arm_episode_t *episode,
    const gam1_arm_config_t *config
);

/* --- Multi-Joint Functional Task (p_task, walk_carry_place) --- */

typedef struct {
    gam1_opt_t p_knee;
    gam1_opt_t p_ankle;
    gam1_opt_t p_hip;
    gam1_opt_t p_arm;
    double task_success;
    double duration_s;
    gam1_opt_t reference_duration_s;
    gam1_opt_t comfort_rating;
    gam1_opt_t fatigue_rating;
    gam1_opt_t pain_rating;
    int major_instability;
    int joint_safety_violation;
    int torque_saturated;
    int week_of_rehab;
} gam1_task_episode_t;

typedef struct {
    double w_seg_quality;
    double w_task_result;
    double w_comfort_fatigue;
    double t_ref_s;
    double sigma_duration_s;
    double major_instability_penalty;
    double torque_saturation_gate;
    gam1_safety_mode_t safety_mode;
} gam1_task_config_t;

typedef struct {
    int valid;
    double p_task;
    double safety_gate;
} gam1_task_breakdown_t;

gam1_task_episode_t gam1_task_episode_default(void);
gam1_task_config_t gam1_task_config_default(gam1_safety_mode_t safety_mode);
gam1_task_config_t gam1_task_config_early(gam1_safety_mode_t safety_mode);
gam1_task_config_t gam1_task_config_late(gam1_safety_mode_t safety_mode);
gam1_task_config_t gam1_task_config_for_week(int week_of_rehab, gam1_safety_mode_t safety_mode);
gam1_task_breakdown_t gam1_score_task(
    const gam1_task_episode_t *episode,
    const gam1_task_config_t *config
);

/* --- Addendum #2 Embedded Zero-Heap API --- */

typedef struct {
    double value;
    double components[8];
    int n_components;
} AutonomyScore;

double clamp01(double x);

typedef struct {
    double speed_m_s;
    double target_speed_m_s;
    double step_len_paretic_m;
    double step_len_nonparetic_m;
    double symmetry_index_override;
    double peak_knee_moment_norm;
    double user_effort_proxy;
    double phase_error_norm;
    double comfort_rating;
    double pain_rating;
    int joint_safety_violation;
    int torque_saturated;
    int stability_intervention;
    int week_of_rehab;
    int safety_mode;
} KneeGaitCycle;

typedef struct {
    double mtc_m;
    double push_off_power_ratio;
    double dorsi_phase_error_norm;
    double plantar_phase_error_norm;
    double peak_ankle_moment_norm;
    double step_len_paretic_m;
    double step_len_nonparetic_m;
    double symmetry_index_override;
    double user_effort_proxy;
    double comfort_rating;
    double pain_rating;
    int joint_safety_violation;
    int torque_saturated;
    int stability_intervention;
    int week_of_rehab;
    int safety_mode;
} AnkleGaitCycle;

typedef struct {
    double endpoint_error_m;
    double endpoint_error_cm;
    double task_success;
    double jerk_norm;
    double active_effort_ratio;
    double user_force_share;
    double compensation_score;
    double peak_shoulder_moment_norm;
    double comfort_rating;
    double pain_rating;
    int joint_safety_violation;
    int torque_saturated;
    int stability_intervention;
    int phase; /* 0 = early, 1 = middle, 2 = late */
    int week_of_rehab;
    int safety_mode;
} ArmReachEpisode;

typedef struct {
    double p_knee;
    double p_ankle;
    double p_hip;
    double p_arm;
    double task_success;
    double duration_s;
    double reference_duration_s;
    double comfort_rating;
    double fatigue_rating;
    double pain_rating;
    int major_instability;
    int joint_safety_violation;
    int torque_saturated;
    int week_of_rehab;
    int safety_mode;
} FunctionalTaskEpisode;

KneeGaitCycle knee_gait_cycle_default(double speed_m_s);
AnkleGaitCycle ankle_gait_cycle_default(double mtc_m);
ArmReachEpisode arm_reach_episode_default(double endpoint_error_m);
FunctionalTaskEpisode functional_task_episode_default(void);

double score_knee_speed(double speed_m_s, double target_speed_m_s, double sigma_speed_m_s);
double score_knee_timing(
    double phase_error_norm,
    double sigma_phase_error,
    int torque_saturated,
    double torque_saturation_penalty
);
double score_knee_load_safety(
    double peak_knee_moment_norm,
    int joint_safety_violation,
    double safe_knee_moment_max,
    double sigma_moment_norm
);
double score_knee_effort(double user_effort_proxy, double target_effort, double sigma_effort);
double score_knee_symmetry(
    double step_len_paretic_m,
    double step_len_nonparetic_m,
    double symmetry_index_override
);
double score_comfort_pain(double comfort_rating, double pain_rating);

double score_ankle_mtc(double mtc_m, double mtc_safe_m, double sigma_mtc_m);
double score_ankle_push_off(
    double push_off_power_ratio,
    double target_push_off_ratio,
    double sigma_push_off
);
double score_ankle_timing(
    double dorsi_phase_error_norm,
    double plantar_phase_error_norm,
    double sigma_timing_error,
    int torque_saturated,
    double torque_saturation_penalty
);
double score_ankle_load_safety(
    double peak_ankle_moment_norm,
    int joint_safety_violation,
    double safe_ankle_moment_max,
    double sigma_moment_norm
);

double score_arm_task(
    double endpoint_error_m,
    double endpoint_error_cm,
    double task_success,
    double sigma_err_cm
);
double score_arm_smoothness(double jerk_norm, double target_jerk_norm, double sigma_jerk_norm);
double score_arm_effort_balance(
    double user_force_share,
    double active_effort_ratio,
    double target_effort,
    double sigma_effort
);
double score_arm_compensation(double compensation_score);
double score_arm_load_safety(
    double peak_shoulder_moment_norm,
    int joint_safety_violation,
    double safe_shoulder_moment_max,
    double sigma_moment_norm
);

double score_task_seg_quality(double p_knee, double p_ankle, double p_hip, double p_arm);
double score_task_result(
    double task_success,
    double duration_s,
    double t_ref_s,
    double sigma_duration_s
);
double score_task_comfort_fatigue(
    double comfort_rating,
    double fatigue_rating,
    double pain_rating
);

AutonomyScore score_knee_gait_cycle(const KneeGaitCycle *ep);
AutonomyScore score_ankle_gait_cycle(const AnkleGaitCycle *ep);
AutonomyScore score_arm_reach(const ArmReachEpisode *ep);
AutonomyScore score_functional_task(const FunctionalTaskEpisode *ep);

typedef struct {
    double tau;
    int count;
    double fraction;
} ATauEntry;

typedef double (*PhiPrimeFn)(double tau);

double phi_prime_uniform(double tau);
double phi_prime_early(double tau);
double phi_prime_late(double tau);
double phi_prime_luxury(double tau);
double phi_prime_bandpass(double tau);

void compute_A_tau(
    const double *scores,
    int n,
    const double *taus,
    int n_taus,
    ATauEntry *out_entries
);
double compute_K_phi(const double *scores, int n, PhiPrimeFn phi_prime);

#ifdef __cplusplus
}
#endif

#endif /* GAM1_SCORER_H */
