/*
 * Zoe Swellmark Universal Autonomy Kernel - C99 Implementation
 *
 * Zero heap allocation: no malloc/calloc/realloc/free anywhere.
 * Strictly non-clinical computational research framing:
 *   advisory_only = true, clinical_action_authorized = false,
 *   cure_claim = false, wet_lab_validation_required = true,
 *   sentience_claimed = false, zoe_clone_claimed = false,
 *   l5_agi_qualified = false
 */

#include "autonomy_kernel.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const double ZUK_DEFAULT_TAUS[3] = {0.5, 0.7, 0.85};
static const uint8_t ZUK_DEFAULT_THRESH[3] = {128u, 179u, 217u};
static const uint8_t ZUK_GRID_11[ZUK_GRID_11_N] = {
    0u, 26u, 51u, 77u, 102u, 128u, 153u, 179u, 204u, 230u, 255u
};

static int zuk_is_ascii_digit(char c) {
    return c >= '0' && c <= '9';
}

static int zuk_is_id_char(unsigned char c) {
    if (c >= 'A' && c <= 'Z') {
        return 1;
    }
    if (c >= 'a' && c <= 'z') {
        return 1;
    }
    if (c >= '0' && c <= '9') {
        return 1;
    }
    if (c == '_' || c == '.' || c == '-') {
        return 1;
    }
    return 0;
}

static char zuk_ascii_tolower(char c) {
    if (c >= 'A' && c <= 'Z') {
        return (char)(c + ('a' - 'A'));
    }
    return c;
}

static uint16_t zuk_read_u16_le(const uint8_t *p) {
    return (uint16_t)p[0] | (uint16_t)((uint16_t)p[1] << 8);
}

static uint32_t zuk_read_u32_le(const uint8_t *p) {
    return (uint32_t)p[0]
        | ((uint32_t)p[1] << 8)
        | ((uint32_t)p[2] << 16)
        | ((uint32_t)p[3] << 24);
}

const char *zuk_header_type_name(int header_type) {
    if (header_type == ZUK_HDR_COMPACT2) {
        return "COMPACT2";
    }
    if (header_type == ZUK_HDR_P8AF) {
        return "P8AF";
    }
    return "UNKNOWN";
}

int zuk_quantize_u8(double p, uint8_t *out) {
    double scaled;
    if (out == NULL) {
        return ZUK_ERR_NULL;
    }
    if (!isfinite(p) || p < 0.0 || p > 1.0) {
        return ZUK_ERR_RANGE;
    }
    scaled = floor(p * 255.0 + 0.5);
    if (scaled < 0.0) {
        scaled = 0.0;
    }
    if (scaled > 255.0) {
        scaled = 255.0;
    }
    *out = (uint8_t)scaled;
    return ZUK_OK;
}

int zuk_autonomy_kernel(
    const double *p,
    size_t n,
    const double *taus,
    size_t n_taus,
    zuk_float_result_t *out
) {
    const double *eff_taus;
    size_t eff_n_taus;
    size_t j;
    size_t m;
    size_t i;
    double sum_p;
    uint64_t grid21_sum;
    uint64_t mid_sum;

    if (out == NULL) {
        return ZUK_ERR_NULL;
    }
    if (n > (size_t)ZUK_MAX_N) {
        return ZUK_ERR_CAPACITY;
    }
    if (n > 0u && p == NULL) {
        return ZUK_ERR_NULL;
    }

    if (taus == NULL && n_taus == 0u) {
        eff_taus = ZUK_DEFAULT_TAUS;
        eff_n_taus = 3u;
    } else {
        if (taus == NULL) {
            return ZUK_ERR_NULL;
        }
        if (n_taus == 0u || n_taus > (size_t)ZUK_MAX_TAUS) {
            return ZUK_ERR_CAPACITY;
        }
        eff_taus = taus;
        eff_n_taus = n_taus;
    }

    for (m = 0u; m < eff_n_taus; ++m) {
        if (!isfinite(eff_taus[m]) || eff_taus[m] < 0.0 || eff_taus[m] > 1.0) {
            return ZUK_ERR_RANGE;
        }
    }
    for (j = 0u; j < n; ++j) {
        if (!isfinite(p[j]) || p[j] < 0.0 || p[j] > 1.0) {
            return ZUK_ERR_RANGE;
        }
    }

    memset(out, 0, sizeof(*out));
    out->n = (uint64_t)n;
    out->n_taus = eff_n_taus;
    for (m = 0u; m < eff_n_taus; ++m) {
        out->taus[m] = (eff_taus[m] == 0.0) ? 0.0 : eff_taus[m];
    }

    if (n == 0u) {
        return ZUK_OK;
    }

    sum_p = 0.0;
    for (j = 0u; j < n; ++j) {
        double pj = (p[j] == 0.0) ? 0.0 : p[j];
        sum_p += pj;
        for (m = 0u; m < eff_n_taus; ++m) {
            if (pj > out->taus[m]) {
                out->A_counts[m] += 1u;
            }
        }
        for (i = 0u; i < (size_t)ZUK_GRID_21_N; ++i) {
            double g = (double)i / 20.0;
            if (pj > g) {
                out->grid_21_counts[i] += 1u;
            }
        }
    }

    out->mean_p = sum_p / (double)n;
    if (out->mean_p == 0.0) {
        out->mean_p = 0.0;
    }
    for (m = 0u; m < eff_n_taus; ++m) {
        out->A_fractions[m] = (double)out->A_counts[m] / (double)n;
    }

    grid21_sum = 0u;
    for (i = 0u; i < (size_t)ZUK_GRID_21_N; ++i) {
        grid21_sum += out->grid_21_counts[i];
    }
    out->K_uniform = (double)grid21_sum / (21.0 * (double)n);

    mid_sum = 0u;
    for (i = 1u; i <= 19u; ++i) {
        mid_sum += out->grid_21_counts[i];
    }
    out->K_trapezoid = (
        (double)out->grid_21_counts[0] * 0.5
        + (double)mid_sum
        + (double)out->grid_21_counts[20] * 0.5
    ) / (20.0 * (double)n);

    return ZUK_OK;
}

static void zuk_p8_process_byte(zuk_p8_stream_t *stream, uint8_t b) {
    size_t i;
    stream->sum_p += (uint64_t)b;
    for (i = 0u; i < stream->n_thresholds; ++i) {
        if (b > stream->thresholds[i]) {
            stream->counts[i] += 1u;
        }
    }
    for (i = 0u; i < (size_t)ZUK_GRID_11_N; ++i) {
        if (b > ZUK_GRID_11[i]) {
            stream->grid_11_counts[i] += 1u;
        }
    }
    stream->seen_n += 1u;
}

int zuk_p8_stream_init(
    zuk_p8_stream_t *stream,
    const uint8_t *thresh,
    size_t n_thresh
) {
    const uint8_t *eff_thresh;
    size_t eff_n_thresh;
    size_t i;

    if (stream == NULL) {
        return ZUK_ERR_NULL;
    }
    if (thresh == NULL && n_thresh == 0u) {
        eff_thresh = ZUK_DEFAULT_THRESH;
        eff_n_thresh = 3u;
    } else {
        if (thresh == NULL) {
            return ZUK_ERR_NULL;
        }
        if (n_thresh == 0u || n_thresh > (size_t)ZUK_MAX_TAUS) {
            return ZUK_ERR_CAPACITY;
        }
        eff_thresh = thresh;
        eff_n_thresh = n_thresh;
    }

    memset(stream, 0, sizeof(*stream));
    stream->state = 0;
    stream->n_thresholds = eff_n_thresh;
    for (i = 0u; i < eff_n_thresh; ++i) {
        stream->thresholds[i] = eff_thresh[i];
    }
    return ZUK_OK;
}

static int zuk_p8_decode_16byte_header(zuk_p8_stream_t *stream) {
    if (stream->header_buf[0] == 0x50u
        && stream->header_buf[1] == 0x38u
        && stream->header_buf[2] == 0x41u
        && stream->header_buf[3] == 0x46u) {
        uint16_t version = zuk_read_u16_le(stream->header_buf + 4);
        uint16_t flags = zuk_read_u16_le(stream->header_buf + 6);
        uint32_t n_val = zuk_read_u32_le(stream->header_buf + 8);
        uint32_t reserved = zuk_read_u32_le(stream->header_buf + 12);
        if (version != 1u || flags != 0u || reserved != 0u || n_val > ZUK_P8_MAX_N) {
            stream->state = -1;
            return ZUK_ERR_FORMAT;
        }
        stream->header_type = ZUK_HDR_P8AF;
        stream->expected_n = (uint64_t)n_val;
        stream->state = 1;
        return ZUK_OK;
    } else {
        uint16_t n_val = zuk_read_u16_le(stream->header_buf);
        size_t i;
        if (n_val < 14u) {
            stream->state = -1;
            return ZUK_ERR_FORMAT;
        }
        stream->header_type = ZUK_HDR_COMPACT2;
        stream->expected_n = (uint64_t)n_val;
        stream->state = 1;
        for (i = 2u; i < 16u; ++i) {
            zuk_p8_process_byte(stream, stream->header_buf[i]);
        }
        return ZUK_OK;
    }
}

int zuk_p8_stream_update(
    zuk_p8_stream_t *stream,
    const uint8_t *chunk,
    size_t chunk_len
) {
    size_t idx;

    if (stream == NULL) {
        return ZUK_ERR_NULL;
    }
    if (chunk_len > 0u && chunk == NULL) {
        return ZUK_ERR_NULL;
    }
    if (stream->state < 0 || stream->state == 2) {
        return ZUK_ERR_STATE;
    }

    idx = 0u;
    if (stream->state == 0) {
        while (idx < chunk_len && stream->header_len < 16u) {
            stream->header_buf[stream->header_len++] = chunk[idx++];
        }
        if (stream->header_len == 16u) {
            int rc = zuk_p8_decode_16byte_header(stream);
            if (rc != ZUK_OK) {
                return rc;
            }
        }
    }

    if (stream->state == 1) {
        while (idx < chunk_len) {
            if (stream->seen_n >= stream->expected_n) {
                stream->state = -1;
                return ZUK_ERR_FORMAT;
            }
            zuk_p8_process_byte(stream, chunk[idx++]);
        }
    }

    return ZUK_OK;
}

int zuk_p8_stream_finish(
    zuk_p8_stream_t *stream,
    zuk_p8_result_t *out
) {
    size_t i;
    uint64_t grid_sum;
    uint64_t mid_sum;

    if (stream == NULL || out == NULL) {
        return ZUK_ERR_NULL;
    }
    if (stream->state < 0 || stream->state == 2) {
        return ZUK_ERR_STATE;
    }

    if (stream->state == 0) {
        uint16_t n_val;
        if (stream->header_len < 2u) {
            stream->state = -1;
            return ZUK_ERR_FORMAT;
        }
        n_val = zuk_read_u16_le(stream->header_buf);
        if (stream->header_len != (size_t)n_val + 2u) {
            stream->state = -1;
            return ZUK_ERR_FORMAT;
        }
        stream->header_type = ZUK_HDR_COMPACT2;
        stream->expected_n = (uint64_t)n_val;
        stream->state = 1;
        for (i = 2u; i < stream->header_len; ++i) {
            zuk_p8_process_byte(stream, stream->header_buf[i]);
        }
    }

    if (stream->seen_n != stream->expected_n) {
        stream->state = -1;
        return ZUK_ERR_FORMAT;
    }

    memset(out, 0, sizeof(*out));
    out->header_type = stream->header_type;
    out->n = stream->expected_n;
    out->sum_p = stream->sum_p;
    out->n_thresholds = stream->n_thresholds;
    for (i = 0u; i < stream->n_thresholds; ++i) {
        out->thresholds[i] = stream->thresholds[i];
        out->counts[i] = stream->counts[i];
    }
    for (i = 0u; i < (size_t)ZUK_GRID_11_N; ++i) {
        out->grid_11_counts[i] = stream->grid_11_counts[i];
    }

    if (out->n > 0u) {
        double dn = (double)out->n;
        out->mean_p = (double)out->sum_p / (255.0 * dn);
        for (i = 0u; i < out->n_thresholds; ++i) {
            out->fractions[i] = (double)out->counts[i] / dn;
        }
        grid_sum = 0u;
        for (i = 0u; i < (size_t)ZUK_GRID_11_N; ++i) {
            grid_sum += out->grid_11_counts[i];
        }
        out->K_uniform = (double)grid_sum / (11.0 * dn);

        mid_sum = 0u;
        for (i = 1u; i <= 9u; ++i) {
            mid_sum += out->grid_11_counts[i];
        }
        out->K_trapezoid = (
            (double)out->grid_11_counts[0] * 0.5
            + (double)mid_sum
            + (double)out->grid_11_counts[10] * 0.5
        ) / (10.0 * dn);
    }

    stream->state = 2;
    return ZUK_OK;
}

int zuk_eval_p8(
    const uint8_t *buf,
    size_t len,
    const uint8_t *thresh,
    size_t n_thresh,
    zuk_p8_result_t *out
) {
    zuk_p8_stream_t stream;
    int rc;

    if (out == NULL) {
        return ZUK_ERR_NULL;
    }
    if (len > 0u && buf == NULL) {
        return ZUK_ERR_NULL;
    }

    rc = zuk_p8_stream_init(&stream, thresh, n_thresh);
    if (rc != ZUK_OK) {
        return rc;
    }
    if (len > 0u) {
        rc = zuk_p8_stream_update(&stream, buf, len);
        if (rc != ZUK_OK) {
            return rc;
        }
    }
    return zuk_p8_stream_finish(&stream, out);
}

int zuk_validate_log_id(const char *id) {
    size_t len;
    size_t i;

    if (id == NULL) {
        return ZUK_ERR_NULL;
    }
    len = strlen(id);
    if (len == 0u || len > (size_t)ZUK_LOG_ID_MAX) {
        return ZUK_ERR_FORMAT;
    }
    if ((len == 1u && id[0] == '.') || (len == 2u && id[0] == '.' && id[1] == '.')) {
        return ZUK_ERR_FORMAT;
    }
    for (i = 0u; i < len; ++i) {
        if (!zuk_is_id_char((unsigned char)id[i])) {
            return ZUK_ERR_FORMAT;
        }
    }

    /* PII firewall: reject (?i)^mrn prefix */
    if (len >= 3u
        && zuk_ascii_tolower(id[0]) == 'm'
        && zuk_ascii_tolower(id[1]) == 'r'
        && zuk_ascii_tolower(id[2]) == 'n') {
        return ZUK_ERR_PII;
    }

    /* PII firewall: reject SSN-like \d{3}-\d{2}-\d{4} anywhere in id */
    if (len >= 11u) {
        for (i = 0u; i + 10u < len; ++i) {
            if (zuk_is_ascii_digit(id[i])
                && zuk_is_ascii_digit(id[i + 1u])
                && zuk_is_ascii_digit(id[i + 2u])
                && id[i + 3u] == '-'
                && zuk_is_ascii_digit(id[i + 4u])
                && zuk_is_ascii_digit(id[i + 5u])
                && id[i + 6u] == '-'
                && zuk_is_ascii_digit(id[i + 7u])
                && zuk_is_ascii_digit(id[i + 8u])
                && zuk_is_ascii_digit(id[i + 9u])
                && zuk_is_ascii_digit(id[i + 10u])) {
                return ZUK_ERR_PII;
            }
        }
    }

    return ZUK_OK;
}

int zuk_parse_decimal_double(const char *str, size_t len, double *out) {
    char buf[1025];
    size_t i = 0u;
    int saw_int_digits = 0;
    int saw_frac_digits = 0;
    char *endptr = NULL;
    double val;

    if (str == NULL || out == NULL) {
        return ZUK_ERR_NULL;
    }
    if (len == 0u || len >= sizeof(buf)) {
        return ZUK_ERR_FORMAT;
    }

    if (str[i] == '+' || str[i] == '-') {
        i++;
    }
    while (i < len && zuk_is_ascii_digit(str[i])) {
        saw_int_digits = 1;
        i++;
    }
    if (i < len && str[i] == '.') {
        i++;
        while (i < len && zuk_is_ascii_digit(str[i])) {
            saw_frac_digits = 1;
            i++;
        }
        if (!saw_frac_digits) {
            /* Trailing dot like "1." is invalid */
            return ZUK_ERR_FORMAT;
        }
    }
    if (i != len || (!saw_int_digits && !saw_frac_digits)) {
        return ZUK_ERR_FORMAT;
    }

    memcpy(buf, str, len);
    buf[len] = '\0';

    val = strtod(buf, &endptr);
    if (endptr != buf + len || !isfinite(val)) {
        return ZUK_ERR_FORMAT;
    }
    if (val < 0.0 || val > 1.0) {
        return ZUK_ERR_RANGE;
    }
    if (val == 0.0) {
        val = 0.0;
    }

    *out = val;
    return ZUK_OK;
}

static int zuk_parse_log_uint(const char *str, size_t len, uint64_t *out) {
    uint64_t acc = 0u;
    size_t i;

    if (len == 0u) {
        return ZUK_ERR_FORMAT;
    }
    if (len == 1u) {
        if (str[0] < '0' || str[0] > '9') {
            return ZUK_ERR_FORMAT;
        }
        *out = (uint64_t)(str[0] - '0');
        return ZUK_OK;
    }
    if (str[0] < '1' || str[0] > '9') {
        return ZUK_ERR_FORMAT;
    }
    for (i = 0u; i < len; ++i) {
        if (!zuk_is_ascii_digit(str[i])) {
            return ZUK_ERR_FORMAT;
        }
        acc = acc * 10u + (uint64_t)(str[i] - '0');
        if (acc > (uint64_t)ZUK_P8_MAX_N) {
            return ZUK_ERR_RANGE;
        }
    }
    *out = acc;
    return ZUK_OK;
}

static int zuk_parse_log_frac(const char *str, size_t len, double *out) {
    /* Exact grammar: ^(0(\.[0-9]{1,6})?|1(\.0{1,6})?)$ */
    size_t i;

    if (len == 0u) {
        return ZUK_ERR_FORMAT;
    }
    if (str[0] == '0') {
        if (len > 1u) {
            if (str[1] != '.' || len < 3u || len > 8u) {
                return ZUK_ERR_FORMAT;
            }
            for (i = 2u; i < len; ++i) {
                if (!zuk_is_ascii_digit(str[i])) {
                    return ZUK_ERR_FORMAT;
                }
            }
        }
    } else if (str[0] == '1') {
        if (len > 1u) {
            if (str[1] != '.' || len < 3u || len > 8u) {
                return ZUK_ERR_FORMAT;
            }
            for (i = 2u; i < len; ++i) {
                if (str[i] != '0') {
                    return ZUK_ERR_FORMAT;
                }
            }
        }
    } else {
        return ZUK_ERR_FORMAT;
    }

    return zuk_parse_decimal_double(str, len, out);
}

int zuk_parse_log_line(const char *line, zuk_log_record_t *out) {
    static const char *const EXPECTED_KEYS[8] = {
        "PAT", "SES", "TYPE", "N", "M", "G", "VG", "K"
    };
    const char *cur;
    size_t field_idx;
    size_t total_len;

    if (line == NULL || out == NULL) {
        return ZUK_ERR_NULL;
    }

    memset(out, 0, sizeof(*out));
    total_len = strlen(line);
    if (total_len == 0u) {
        return ZUK_ERR_FORMAT;
    }

    /* Reject any whitespace, control chars, or non-ASCII bytes anywhere */
    for (field_idx = 0u; field_idx < total_len; ++field_idx) {
        unsigned char uc = (unsigned char)line[field_idx];
        if (uc <= 0x20u || uc >= 0x7Fu) {
            return ZUK_ERR_FORMAT;
        }
    }

    cur = line;
    for (field_idx = 0u; field_idx < 8u; ++field_idx) {
        const char *semi;
        const char *eq;
        size_t field_len;
        size_t key_len;
        size_t val_len;
        const char *val_ptr;
        const char *exp_key = EXPECTED_KEYS[field_idx];
        size_t exp_key_len = strlen(exp_key);
        int rc;

        semi = strchr(cur, ';');
        if (field_idx < 7u) {
            if (semi == NULL) {
                return ZUK_ERR_FORMAT;
            }
            field_len = (size_t)(semi - cur);
        } else {
            if (semi != NULL) {
                return ZUK_ERR_FORMAT;
            }
            field_len = strlen(cur);
        }

        eq = (const char *)memchr(cur, '=', field_len);
        if (eq == NULL) {
            return ZUK_ERR_FORMAT;
        }
        key_len = (size_t)(eq - cur);
        if (key_len != exp_key_len || memcmp(cur, exp_key, exp_key_len) != 0) {
            return ZUK_ERR_FORMAT;
        }

        val_ptr = eq + 1;
        val_len = field_len - key_len - 1u;

        if (field_idx < 3u) {
            char *dst = (field_idx == 0u) ? out->pat : ((field_idx == 1u) ? out->ses : out->type);
            if (val_len == 0u || val_len > (size_t)ZUK_LOG_ID_MAX) {
                return ZUK_ERR_FORMAT;
            }
            memcpy(dst, val_ptr, val_len);
            dst[val_len] = '\0';
            rc = zuk_validate_log_id(dst);
            if (rc != ZUK_OK) {
                return rc;
            }
        } else if (field_idx == 3u) {
            rc = zuk_parse_log_uint(val_ptr, val_len, &out->n);
            if (rc != ZUK_OK) {
                return rc;
            }
        } else {
            double *dst_d = NULL;
            if (field_idx == 4u) {
                dst_d = &out->m;
            } else if (field_idx == 5u) {
                dst_d = &out->g;
            } else if (field_idx == 6u) {
                dst_d = &out->vg;
            } else {
                dst_d = &out->k;
            }
            rc = zuk_parse_log_frac(val_ptr, val_len, dst_d);
            if (rc != ZUK_OK) {
                return rc;
            }
        }

        if (field_idx < 7u) {
            cur = semi + 1;
        }
    }

    if (out->n == 0u) {
        if (out->m != 0.0 || out->g != 0.0 || out->vg != 0.0 || out->k != 0.0) {
            return ZUK_ERR_RANGE;
        }
    }

    return ZUK_OK;
}

int zuk_format_2dp(double val, char *out_buf, size_t out_cap) {
    double scaled;
    int pct;
    int written;

    if (out_buf == NULL) {
        return ZUK_ERR_NULL;
    }
    if (out_cap < 5u) {
        return ZUK_ERR_CAPACITY;
    }
    if (!isfinite(val) || val < 0.0 || val > 1.0) {
        return ZUK_ERR_RANGE;
    }

    scaled = floor(val * 100.0 + 0.5);
    if (scaled < 0.0) {
        scaled = 0.0;
    }
    if (scaled > 100.0) {
        scaled = 100.0;
    }
    pct = (int)scaled;

    written = snprintf(out_buf, out_cap, "%d.%02d", pct / 100, pct % 100);
    if (written < 0 || (size_t)written >= out_cap) {
        return ZUK_ERR_CAPACITY;
    }
    return ZUK_OK;
}

int zuk_format_log_line(
    const char *pat,
    const char *ses,
    const char *type,
    const zuk_p8_result_t *res,
    char *out_buf,
    size_t out_cap
) {
    char m_buf[8];
    char g_buf[8];
    char vg_buf[8];
    char k_buf[8];
    int rc;
    int written;

    if (pat == NULL || ses == NULL || type == NULL || res == NULL || out_buf == NULL) {
        return ZUK_ERR_NULL;
    }
    rc = zuk_validate_log_id(pat);
    if (rc != ZUK_OK) {
        return rc;
    }
    rc = zuk_validate_log_id(ses);
    if (rc != ZUK_OK) {
        return rc;
    }
    rc = zuk_validate_log_id(type);
    if (rc != ZUK_OK) {
        return rc;
    }
    if (res->n > (uint64_t)ZUK_P8_MAX_N || res->n_thresholds < 3u) {
        return ZUK_ERR_RANGE;
    }

    rc = zuk_format_2dp(res->mean_p, m_buf, sizeof(m_buf));
    if (rc != ZUK_OK) {
        return rc;
    }
    rc = zuk_format_2dp(res->fractions[1], g_buf, sizeof(g_buf));
    if (rc != ZUK_OK) {
        return rc;
    }
    rc = zuk_format_2dp(res->fractions[2], vg_buf, sizeof(vg_buf));
    if (rc != ZUK_OK) {
        return rc;
    }
    rc = zuk_format_2dp(res->K_uniform, k_buf, sizeof(k_buf));
    if (rc != ZUK_OK) {
        return rc;
    }

    written = snprintf(
        out_buf,
        out_cap,
        "PAT=%s;SES=%s;TYPE=%s;N=%llu;M=%s;G=%s;VG=%s;K=%s",
        pat,
        ses,
        type,
        (unsigned long long)res->n,
        m_buf,
        g_buf,
        vg_buf,
        k_buf
    );
    if (written < 0 || (size_t)written >= out_cap) {
        return ZUK_ERR_CAPACITY;
    }
    return ZUK_OK;
}
