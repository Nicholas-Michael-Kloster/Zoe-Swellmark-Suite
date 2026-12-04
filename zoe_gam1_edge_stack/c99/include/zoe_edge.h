/*
 * Zoe Swellmark GAM-1 Production Autonomy Edge Stack - C99 Header
 * Non-clinical computational research & instrumentation prototype.
 * Constitutional invariants:
 *   advisory_only = true
 *   clinical_action_authorized = false
 *   cure_claim = false
 *   wet_lab_validation_required = true
 *   sentience_claimed = false
 *   zoe_clone_claimed = false
 *   l5_agi_qualified = false
 *   actuator_command_issued = false
 */

#ifndef ZOE_EDGE_H
#define ZOE_EDGE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Constitutional guardrails (compile-time & runtime constants) */
#define ZOE_ADVISORY_ONLY 1
#define ZOE_CLINICAL_ACTION_AUTHORIZED 0
#define ZOE_CURE_CLAIM 0
#define ZOE_WET_LAB_VALIDATION_REQUIRED 1
#define ZOE_SENTIENCE_CLAIMED 0
#define ZOE_ZOE_CLONE_CLAIMED 0
#define ZOE_L5_AGI_QUALIFIED 0
#define ZOE_ACTUATOR_COMMAND_ISSUED 0

/* Format & ring-buffer constants */
#define ZOE_PBIN_MAGIC_0 'A'
#define ZOE_PBIN_MAGIC_1 'P'
#define ZOE_PBIN_MAGIC_2 'B'
#define ZOE_PBIN_MAGIC_3 'F'
#define ZOE_PBIN_VERSION 0x01u
#define ZOE_PBIN_HEADER_BYTES 14u
#define ZOE_MAX_ID_LEN 32u
#define ZOE_RING_MAX_W 20u
#define ZOE_HIST_BINS 10u

typedef enum {
    ZOE_PTYPE_KNEE_GAIT = 0,
    ZOE_PTYPE_ANKLE_GAIT = 1,
    ZOE_PTYPE_ARM_REACH = 2,
    ZOE_PTYPE_WC_DRIVE = 3,
    ZOE_PTYPE_TASK_WALK_CARRY_PLACE = 4
} ZoePType;

typedef enum {
    ZOE_PHASE_UNKNOWN = 0,
    ZOE_PHASE_EARLY = 1,
    ZOE_PHASE_MIDDLE = 2,
    ZOE_PHASE_LATE = 3
} ZoeRehabPhase;

typedef enum {
    ZOE_ADV_GREEN = 0,
    ZOE_ADV_YELLOW = 1,
    ZOE_ADV_RED = 2
} ZoeAdvisoryLevel;

typedef struct {
    double stance_stability;
    double swing_flexion_score;
    double user_torque_share;
    double m_star;
    double symmetry;
    double comfort;
    double max_assist_torque;
    double pain;
    bool stumble_event;
    bool overload_event;
    bool valid_sensors;
    uint8_t rehab_phase;
} ZoeKneeGaitEpisode;

typedef struct {
    double toe_clearance_score;
    double pushoff_timing_score;
    double user_torque_share;
    double m_star;
    double joint_load_norm;
    double comfort;
    double pain;
    bool drop_foot_catch;
    bool overload_event;
    bool valid_sensors;
    uint8_t rehab_phase;
} ZoeAnkleGaitEpisode;

typedef struct {
    bool task_success;
    double endpoint_error_cm;
    double smoothness;
    double user_force_share;
    double m_star;
    double compensation;
    double max_assist_torque;
    double comfort;
    double pain;
    bool safety_gate_enabled;
    bool abort_event;
    bool valid_sensors;
    uint8_t rehab_phase;
} ZoeArmReachEpisode;

typedef struct {
    double distance_m;
    double duration_s;
    int32_t n_stops;
    int32_t n_jerky_events;
    int32_t collisions;
    int32_t near_collisions;
    int32_t therapist_interventions;
    int32_t avoidance_triggers;
    bool task_success;
    double path_deviation_m;
    double comfort;
    double anxiety;
    double fatigue;
    bool valid_sensors;
    uint8_t rehab_phase;
} ZoeWheelchairEpisode;

typedef struct {
    double p_knee;
    bool valid_knee;
    double p_ankle;
    bool valid_ankle;
    double p_arm;
    bool valid_arm;
    double lambda;
    bool valid_sensors;
} ZoeCoupledADLEpisode;

typedef struct {
    bool valid;
    double p;
    double linear_p;
    double gate;
    bool instability_event;
    const char *status;
} ZoeEpisodeScoreResult;

typedef struct {
    bool valid;
    double p;
    double linear_p;
    double safety_score;
    double gate;
    bool instability_event;
    const char *status;
} ZoeWheelchairScoreResult;

typedef struct {
    bool valid;
    double p;
    uint8_t weakest;
    bool instability_event;
    const char *status;
} ZoeCoupledScoreResult;

typedef struct {
    uint32_t n_total;
    uint32_t n_valid;
    uint32_t incomplete_count;
    double valid_coverage;
    double mean_p;
    double k_phi;
    double a50;
    double a70;
    double a85;
    bool data_incomplete;
    bool advisory_only;
    bool clinical_action_authorized;
} ZoeSliceSummary;

typedef struct {
    uint8_t modality;
    uint32_t window_size;
    uint32_t head_idx;
    uint32_t count;
    uint32_t incomplete_count;
    bool latest_instability;
    bool last_incomplete;
    double p_buf[ZOE_RING_MAX_W];
    bool instab_buf[ZOE_RING_MAX_W];
} ZoeRingBuffer;

typedef struct {
    uint32_t n_valid;
    uint32_t incomplete_count;
    bool warmed_up;
    double a50_w;
    double a70_w;
    double a85_w;
    uint32_t instability_last_10;
    uint8_t safety;
    uint8_t quality;
    uint8_t progression;
    bool advisory_only;
    bool clinical_action_authorized;
    bool actuator_command_issued;
} ZoeRingStatus;

typedef struct {
    uint8_t p_type;
    uint8_t rehab_phase;
    uint32_t n_valid;
    uint32_t n_total;
    uint32_t incomplete_count;
    double a50;
    double a70;
    double a85;
    double k_phi;
    double mean_pain;
    uint32_t aborts;
    uint32_t instability_count;
} ZoeSessionSummary;

typedef struct {
    bool s1;
    bool s2;
    bool q1;
    bool q2;
    bool p1;
    bool p2;
    bool p3;
    bool conjunctive_gate_passed;
    bool advisory_only;
    bool clinical_action_authorized;
    bool actuator_command_issued;
} ZoeRuleEngineResult;

typedef struct {
    uint8_t p_type;
    uint8_t rehab_phase;
    char patient_id[ZOE_MAX_ID_LEN + 1];
    char session_id[ZOE_MAX_ID_LEN + 1];
    uint32_t n_values;
} ZoePHeader;

typedef struct {
    uint32_t n;
    uint64_t sum_scaled;
    uint32_t cnt_050;
    uint32_t cnt_070;
    uint32_t cnt_085;
    uint32_t mean_p;
    uint32_t a_050;
    uint32_t a_070;
    uint32_t a_085;
    uint32_t min_p;
    uint32_t max_p;
    uint32_t hist[ZOE_HIST_BINS];
    bool advisory_only;
    bool clinical_action_authorized;
} ZoeAutoconStats;

/* Helpers */
double zoe_clamp01(double x);
double zoe_clamp_range(double x, double lo, double hi);
const char *zoe_ptype_name(uint8_t p_type);
const char *zoe_phase_name(uint8_t phase);
bool zoe_parse_ptype_name(const char *s, uint8_t *out_type);
bool zoe_parse_phase_name(const char *s, uint8_t *out_phase);

/* Modality scorers */
ZoeEpisodeScoreResult zoe_score_knee_gait(const ZoeKneeGaitEpisode *ep);
ZoeEpisodeScoreResult zoe_score_ankle_gait(const ZoeAnkleGaitEpisode *ep);
ZoeEpisodeScoreResult zoe_score_arm_reach(const ZoeArmReachEpisode *ep);
ZoeWheelchairScoreResult zoe_score_wc_drive(const ZoeWheelchairEpisode *ep);
ZoeCoupledScoreResult zoe_score_coupled_adl(const ZoeCoupledADLEpisode *ep);

/* Swellmark rehab kernels & summary */
double zoe_kernel_phi(uint8_t rehab_phase, bool uniform, double tau);
double zoe_kernel_phi_prime(uint8_t rehab_phase, bool uniform, double tau);
ZoeSliceSummary zoe_summarize_slice(const double *p_values, const bool *valid_flags,
                                    uint32_t n_total, uint8_t rehab_phase, bool uniform);

/* Zero-allocation sliding-window ring buffer */
void zoe_ring_init(ZoeRingBuffer *rb, uint8_t modality);
void zoe_ring_push(ZoeRingBuffer *rb, double p, bool instability_event, bool valid_sensors);
ZoeRingStatus zoe_ring_status(const ZoeRingBuffer *rb);

/* Longitudinal S1-P3 rule engine */
ZoeRuleEngineResult zoe_eval_rules(uint8_t modality, uint32_t days_without_major_instability,
                                   const ZoeSessionSummary *sessions, uint32_t n_sessions);

/* Zero-heap .PBIN v1 (APBF) and .P (# AUTONOMY_P_LOG v1) I/O */
bool zoe_pbin_write(const char *path, const ZoePHeader *hdr, const double *p_values, uint32_t n_values);
bool zoe_pbin_read(const char *path, ZoePHeader *out_hdr, double *out_values, uint32_t max_values, uint32_t *out_n);
bool zoe_p_write(const char *path, const ZoePHeader *hdr, const double *p_values, uint32_t n_values);
bool zoe_p_read(const char *path, ZoePHeader *out_hdr, double *out_values, uint32_t max_values, uint32_t *out_n);

/* Zero-heap fixed-point autocon (PL/M-80 parity) */
bool zoe_parse_scaled(const char *line, bool *is_skipped, uint32_t *out_scaled);
void zoe_autocon_init(ZoeAutoconStats *st);
void zoe_autocon_feed(ZoeAutoconStats *st, uint32_t scaled_val);
void zoe_autocon_finalize(ZoeAutoconStats *st);
uint32_t zoe_autocon_compute_k_uniform(const ZoeAutoconStats *st);
bool zoe_autocon_run_file(const char *path, ZoeAutoconStats *out_stats);

#ifdef __cplusplus
}
#endif

#endif /* ZOE_EDGE_H */
