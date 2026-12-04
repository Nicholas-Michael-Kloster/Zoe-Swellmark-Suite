/*
 * autonomy_core.h
 * Zero-Allocation Portable C99/C89 Autonomy Scoring, Ring-Buffer Alerting,
 * Cartridge (.P / Binary / JSON) I/O, and Computational Biomechanics Research Engine.
 * Advisory only (not a cleared medical device).
 *
 * Compatible with embedded ARM/x86 Linux hubs, Atari ST / PC-DOS DRI GEM
 * workstations, and CP/M-class offline consoles.
 */

#ifndef AUTONOMY_CORE_H
#define AUTONOMY_CORE_H

#include <stdbool.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#define AUTONOMY_MAX_COMPONENTS 8
#define AUTONOMY_WINDOW_MAX     32
#define AUTONOMY_MAX_EVENTS     2048
#define AUTONOMY_MAX_RULES      8

typedef enum {
    REHAB_PHASE_EARLY  = 0,
    REHAB_PHASE_MIDDLE = 1,
    REHAB_PHASE_LATE   = 2
} RehabPhase;

typedef enum {
    ALERT_NONE        = 0,
    ALERT_PROGRESSION = 1, /* GEM form_alert [1] NOTE icon */
    ALERT_QUALITY     = 2, /* GEM form_alert [2] WAIT icon */
    ALERT_SAFETY      = 3  /* GEM form_alert [3] STOP icon */
} AlertSeverity;

typedef struct {
    double value;
    double components[AUTONOMY_MAX_COMPONENTS];
    int    n_components;
} AutonomyScore;

typedef struct {
    double speed_m_s;
    double target_speed_m_s;
    double step_len_paretic_m;
    double step_len_nonparetic_m;
    double peak_knee_moment_norm;
    double user_effort_proxy;     /* 0..1 */
    double phase_error;           /* >= 0 */
    double comfort_rating;        /* 0..1 */
    double pain_rating;           /* 0..1 */
    bool   stability_flag;
    bool   aborted;
    RehabPhase rehab_phase;
} KneeGaitCycle;

typedef struct {
    double mtc_cm;                /* minimum toe clearance (cm) */
    double step_len_paretic_m;
    double step_len_nonparetic_m;
    double peak_ankle_moment_norm;
    double user_effort_proxy;
    double dorsi_phase_error;
    double planta_phase_error;
    double comfort_rating;
    double pain_rating;
    bool   stability_flag;
    bool   aborted;
    RehabPhase rehab_phase;
} AnkleGaitCycle;

typedef struct {
    bool   task_success;
    double endpoint_error_cm;
    double movement_duration_s;
    double movement_smoothness;   /* 0..1 */
    double user_force_share;      /* 0..1 */
    double compensation_score;    /* 0..1 (1 = heavy trunk lean) */
    double max_assist_torque_norm;
    double comfort_rating;
    double pain_rating;
    double fatigue_rating;
    bool   instability_flag;
    bool   aborted;
    RehabPhase rehab_phase;
} ArmReachEpisode;

typedef struct {
    double knee_p_mean;           /* negative if unused */
    double ankle_p_mean;          /* negative if unused */
    double arm_p_mean;            /* negative if unused */
    bool   task_success;
    double task_duration_s;
    double comfort_task;
    double pain_task;
    double fatigue_task;
    bool   major_instability;
    bool   aborted;
} FunctionalTaskEpisode;

typedef struct {
    double tau;
    int    count;
    double fraction;
} ATauEntry;

/* Fixed-size O(1) sliding window monitor for live within-session alerts */
typedef struct {
    double buf[AUTONOMY_WINDOW_MAX];
    bool   instability_buf[AUTONOMY_WINDOW_MAX];
    int    capacity;
    int    head;
    int    count;
    int    count_above_050;
    int    count_above_070;
    int    count_above_085;
    int    instability_count;
} SlidingWindowMonitor;

typedef struct {
    AlertSeverity severity;
    const char   *rule_id;        /* e.g. "S1", "Q1", "P1" */
    char          message[160];
    char          gem_alert[192]; /* DRI GEM form_alert("[icon][lines][buttons]") string */
} LiveAlert;

typedef struct {
    bool advisory_only;
    bool clinical_action_authorized;
    bool cure_claim;
    bool wet_lab_validation_required;
    bool sentience_claimed;
    bool zoe_clone_claimed;
    bool l5_agi_qualified;
} AutonomyConstitution;

/* Constitutional non-clinical research governance accessor */
AutonomyConstitution autonomy_get_constitution(void);

/* Pure zero-allocation episode scorers */
double clamp01(double x);
int quantize_p8(double v);
AutonomyScore score_knee_gait_cycle(const KneeGaitCycle *c);
AutonomyScore score_ankle_gait_cycle(const AnkleGaitCycle *a);
AutonomyScore score_arm_reach(const ArmReachEpisode *r);
AutonomyScore score_functional_task(const FunctionalTaskEpisode *t);

/* Accessible Volume A_tau(p) & Exact Normalized Layer-Cake K_phi(p) */
void compute_A_tau(const double *p_values, int n, const double *taus, int m, ATauEntry *out_entries);
double phi_uniform(double u);
double phi_rehab_early(double u);
double phi_rehab_late(double u);
double compute_K_phi_exact(const double *p_values, int n, double (*phi_fn)(double));
double compute_K_uniform_21pt(const double *p_values, int n);

/* Live sliding-window safety & progression monitor */
void window_init(SlidingWindowMonitor *w, int capacity);
LiveAlert window_push(SlidingWindowMonitor *w, double p, bool instability, RehabPhase phase);

/* Cartridge CP/M & GEM-friendly .P file I/O + ASCII terminal renderer */
int write_cartridge_p_file(const char *filepath, const char *patient_id, const char *session_id,
                           const char *p_type, RehabPhase phase, const double *p_values, int n);
int read_cartridge_p_file(const char *filepath, char *patient_id_out, char *session_id_out,
                          char *p_type_out, RehabPhase *phase_out, double *p_out, int max_n);
void print_ascii_autonomy_report(const char *patient_id, const char *session_id,
                                 const char *p_type, RehabPhase phase,
                                 const double *p_values, int n);

#ifdef __cplusplus
}
#endif

#endif /* AUTONOMY_CORE_H */
