#ifndef ZOE_NON_EXO_P8_H
#define ZOE_NON_EXO_P8_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define ZOE_PHASE_EARLY 0
#define ZOE_PHASE_LATE  1

#define ZOE_PTYPE_KNEE_GAIT  0
#define ZOE_PTYPE_ANKLE_GAIT 1
#define ZOE_PTYPE_ARM_REACH  2
#define ZOE_PTYPE_TASK       3
#define ZOE_PTYPE_WC         4
#define ZOE_PTYPE_STS        5
#define ZOE_PTYPE_FREE_GAIT  6

#define ZOE_T_050 128
#define ZOE_T_070 179
#define ZOE_T_085 217

#define ZOE_P8AF_HEADER_SIZE 16
#define ZOE_P8AF_VERSION     1

extern const double ZOE_TAU_GRID_11[11];
extern const uint8_t ZOE_THRESH_11[11];

typedef struct {
    double time_to_stand_s;
    double t_ref_s;
    double peak_trunk_flexion_deg;
    double sway_rms;
    double arms_use_level;
    double comfort_rating;
    double pain_rating;
    int stability_flag;
    int rehab_phase;
} zoe_sts_input_t;

typedef struct {
    double p;
    double p_raw;
    double gate;
    double perf_time_score;
    double trunk_control_score;
    double stability_score;
    double arms_use_score;
    double comfort_pain;
    uint8_t p8_byte;
} zoe_sts_result_t;

typedef struct {
    double speed_m_s;
    double target_speed_m_s;
    double step_len_paretic_m;
    double step_len_nonparetic_m;
    double imu_stability_score;
    double user_effort_proxy;
    double comfort_rating;
    double pain_rating;
    int stability_flag;
    int rehab_phase;
} zoe_free_gait_input_t;

typedef struct {
    double p;
    double p_raw;
    double gate;
    double speed_score;
    double symmetry_score;
    double imu_stability;
    double effort_score;
    double comfort_pain;
    uint8_t p8_byte;
} zoe_free_gait_result_t;

typedef struct {
    uint16_t n;
    uint16_t counts[11];
    uint8_t f_table[11];
    uint16_t k_sum;
    uint8_t k_scaled;
    uint8_t k_pct;
} zoe_k_uniform_t;

typedef struct {
    size_t n;
    double mean;
    double median;
    double p25;
    double p75;
    double a_050;
    double a_070;
    double a_085;
    double k_phi;
} zoe_summary_stats_t;

double zoe_clamp01(double x);
uint8_t zoe_quantize_p(double p);
double zoe_dequantize_p(uint8_t b);

int zoe_parse_rehab_phase(const char *phase_str);
int zoe_parse_ptype(const char *ptype_str);
const char *zoe_ptype_name(uint8_t ptype);
const char *zoe_ptype_seq_label(uint8_t ptype);

int zoe_p_sts(const zoe_sts_input_t *in, zoe_sts_result_t *out);
int zoe_p_free_gait(const zoe_free_gait_input_t *in, zoe_free_gait_result_t *out);

double zoe_score_micro_level(int level);
int zoe_byte_to_micro_level(uint8_t b);

uint16_t zoe_count_above_bytes(const uint8_t *bytes, uint16_t n, uint8_t thresh);
void zoe_compute_k_uniform(const uint8_t *bytes, uint16_t n, zoe_k_uniform_t *out);
int zoe_compute_summary_stats(const double *p_values, size_t n, zoe_summary_stats_t *out);

int zoe_write_p8_small(const char *path, const double *p_values, uint16_t n);
int zoe_write_p8af(const char *path, uint8_t ptype, const double *p_values, uint16_t n);
int zoe_write_seq_file(
    const char *path,
    const char *patient,
    const char *session,
    uint8_t ptype,
    const double *p_values,
    size_t n
);

#ifdef __cplusplus
}
#endif

#endif /* ZOE_NON_EXO_P8_H */
