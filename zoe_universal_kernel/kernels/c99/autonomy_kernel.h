/*
 * Zoe Swellmark Universal Autonomy Kernel - C99 Header
 *
 * Constitutional framing (non-clinical computational research only):
 *   advisory_only = true
 *   clinical_action_authorized = false
 *   cure_claim = false
 *   wet_lab_validation_required = true
 *   sentience_claimed = false
 *   zoe_clone_claimed = false
 *   l5_agi_qualified = false
 */

#ifndef ZOE_UNIVERSAL_AUTONOMY_KERNEL_H
#define ZOE_UNIVERSAL_AUTONOMY_KERNEL_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define ZUK_MAX_N 65536u
#define ZUK_MAX_TAUS 32u
#define ZUK_GRID_11_N 11u
#define ZUK_GRID_21_N 21u
#define ZUK_P8_MAX_N 1048576u
#define ZUK_LOG_ID_MAX 64u

#define ZUK_OK 0
#define ZUK_ERR_NULL -1
#define ZUK_ERR_RANGE -2
#define ZUK_ERR_FORMAT -3
#define ZUK_ERR_CAPACITY -4
#define ZUK_ERR_PII -5
#define ZUK_ERR_STATE -6

#define ZUK_HDR_COMPACT2 1
#define ZUK_HDR_P8AF 2

typedef struct zuk_float_result {
    uint64_t n;
    double mean_p;
    size_t n_taus;
    double taus[ZUK_MAX_TAUS];
    uint64_t A_counts[ZUK_MAX_TAUS];
    double A_fractions[ZUK_MAX_TAUS];
    uint64_t grid_21_counts[ZUK_GRID_21_N];
    double K_uniform;
    double K_trapezoid;
} zuk_float_result_t;

typedef struct zuk_p8_result {
    int header_type;
    uint64_t n;
    uint64_t sum_p;
    double mean_p;
    size_t n_thresholds;
    uint8_t thresholds[ZUK_MAX_TAUS];
    uint64_t counts[ZUK_MAX_TAUS];
    double fractions[ZUK_MAX_TAUS];
    uint64_t grid_11_counts[ZUK_GRID_11_N];
    double K_uniform;
    double K_trapezoid;
} zuk_p8_result_t;

typedef struct zuk_p8_stream {
    uint8_t header_buf[16];
    size_t header_len;
    int state;
    int header_type;
    uint64_t expected_n;
    uint64_t seen_n;
    uint64_t sum_p;
    size_t n_thresholds;
    uint8_t thresholds[ZUK_MAX_TAUS];
    uint64_t counts[ZUK_MAX_TAUS];
    uint64_t grid_11_counts[ZUK_GRID_11_N];
} zuk_p8_stream_t;

typedef struct zuk_log_record {
    char pat[ZUK_LOG_ID_MAX + 1u];
    char ses[ZUK_LOG_ID_MAX + 1u];
    char type[ZUK_LOG_ID_MAX + 1u];
    uint64_t n;
    double m;
    double g;
    double vg;
    double k;
} zuk_log_record_t;

const char *zuk_header_type_name(int header_type);

int zuk_quantize_u8(double p, uint8_t *out);

int zuk_autonomy_kernel(
    const double *p,
    size_t n,
    const double *taus,
    size_t n_taus,
    zuk_float_result_t *out
);

int zuk_p8_stream_init(
    zuk_p8_stream_t *stream,
    const uint8_t *thresh,
    size_t n_thresh
);

int zuk_p8_stream_update(
    zuk_p8_stream_t *stream,
    const uint8_t *chunk,
    size_t chunk_len
);

int zuk_p8_stream_finish(
    zuk_p8_stream_t *stream,
    zuk_p8_result_t *out
);

int zuk_eval_p8(
    const uint8_t *buf,
    size_t len,
    const uint8_t *thresh,
    size_t n_thresh,
    zuk_p8_result_t *out
);

int zuk_validate_log_id(const char *id);

int zuk_parse_decimal_double(const char *str, size_t len, double *out);

int zuk_parse_log_line(const char *line, zuk_log_record_t *out);

int zuk_format_2dp(double val, char *out_buf, size_t out_cap);

int zuk_format_log_line(
    const char *pat,
    const char *ses,
    const char *type,
    const zuk_p8_result_t *res,
    char *out_buf,
    size_t out_cap
);

#ifdef __cplusplus
}
#endif

#endif /* ZOE_UNIVERSAL_AUTONOMY_KERNEL_H */
