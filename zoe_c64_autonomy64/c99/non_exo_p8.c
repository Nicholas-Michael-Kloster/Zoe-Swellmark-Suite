/*
 * Zoe Swellmark Autonomy Console 64 - C99 Non-Exo Scorers & .P8/.SEQ I/O
 * Framed strictly for non-clinical computational research, archival, and educational instrumentation.
 */

#include "non_exo_p8.h"

#include <ctype.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

const double ZOE_TAU_GRID_11[11] = {
    0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0
};

const uint8_t ZOE_THRESH_11[11] = {
    0, 26, 51, 77, 102, 128, 153, 179, 204, 230, 255
};

static int zoe_str_ieq(const char *a, const char *b) {
    if (a == NULL || b == NULL) {
        return 0;
    }
    while (*a != '\0' && *b != '\0') {
        if (tolower((unsigned char)*a) != tolower((unsigned char)*b)) {
            return 0;
        }
        a++;
        b++;
    }
    return (*a == '\0' && *b == '\0');
}

double zoe_clamp01(double x) {
    if (isnan(x)) {
        return 0.0;
    }
    return fmin(1.0, fmax(0.0, x));
}

uint8_t zoe_quantize_p(double p) {
    return (uint8_t)floor(zoe_clamp01(p) * 255.0 + 0.5);
}

double zoe_dequantize_p(uint8_t b) {
    return (double)b / 255.0;
}

int zoe_parse_rehab_phase(const char *phase_str) {
    if (phase_str == NULL) {
        return -1;
    }
    if (zoe_str_ieq(phase_str, "early")) {
        return ZOE_PHASE_EARLY;
    }
    if (zoe_str_ieq(phase_str, "late")) {
        return ZOE_PHASE_LATE;
    }
    return -1;
}

int zoe_parse_ptype(const char *ptype_str) {
    char *endptr = NULL;
    long val;
    uint8_t i;
    if (ptype_str == NULL || *ptype_str == '\0') {
        return -1;
    }
    if (isdigit((unsigned char)ptype_str[0])) {
        val = strtol(ptype_str, &endptr, 10);
        if (endptr != ptype_str && *endptr == '\0' && val >= 0 && val <= 6) {
            return (int)val;
        }
        return -1;
    }
    for (i = 0; i <= 6; i++) {
        if (zoe_str_ieq(ptype_str, zoe_ptype_name(i)) ||
            zoe_str_ieq(ptype_str, zoe_ptype_seq_label(i))) {
            return (int)i;
        }
    }
    return -1;
}

const char *zoe_ptype_name(uint8_t ptype) {
    switch (ptype) {
        case 0: return "knee_gait";
        case 1: return "ankle_gait";
        case 2: return "arm_reach";
        case 3: return "task";
        case 4: return "wc";
        case 5: return "sts";
        case 6: return "free_gait";
        default: return "unknown";
    }
}

const char *zoe_ptype_seq_label(uint8_t ptype) {
    switch (ptype) {
        case 0: return "KNEE_GAIT";
        case 1: return "ANKLE_GAIT";
        case 2: return "ARM_REACH";
        case 3: return "TASK";
        case 4: return "WC";
        case 5: return "STS";
        case 6: return "FREE_GAIT";
        default: return "UNKNOWN";
    }
}

static double zoe_safety_pain_gate(int stab_flag, double pain_clamped) {
    double stab_gate = (stab_flag != 0) ? 1.0 : 0.0;
    double pain_gate;
    if (pain_clamped <= 0.40) {
        pain_gate = 1.0;
    } else if (pain_clamped >= 0.70) {
        pain_gate = 0.0;
    } else {
        pain_gate = zoe_clamp01(1.0 - (pain_clamped - 0.40) / 0.30);
    }
    return stab_gate * pain_gate;
}

int zoe_p_sts(const zoe_sts_input_t *in, zoe_sts_result_t *out) {
    double t_stand;
    double t_ref;
    double ratio;
    double perf_time_score;
    double trunk_control_score;
    int stab_flag;
    double stability_score;
    double arms_clamped;
    double arms_use_score;
    double comfort_clamped;
    double pain_clamped;
    double comfort_pain;
    double w_time, w_trunk, w_stab, w_arms, w_comf;
    double gate;
    double p_raw;
    double p_val;

    if (in == NULL || out == NULL) {
        return -1;
    }
    if (in->rehab_phase != ZOE_PHASE_EARLY && in->rehab_phase != ZOE_PHASE_LATE) {
        return -1;
    }

    t_stand = fmax(0.0, in->time_to_stand_s);
    t_ref = fmax(1e-6, in->t_ref_s);
    ratio = t_stand / t_ref;
    perf_time_score = zoe_clamp01(1.0 - fmax(0.0, ratio - 1.0) / 1.5);

    trunk_control_score = zoe_clamp01(1.0 - fmax(0.0, in->peak_trunk_flexion_deg - 35.0) / 40.0);

    stab_flag = (in->stability_flag != 0) ? 1 : 0;
    if (stab_flag == 0) {
        stability_score = 0.0;
    } else {
        stability_score = zoe_clamp01(1.0 - fmax(0.0, in->sway_rms) / 0.60);
    }

    arms_clamped = zoe_clamp01(in->arms_use_level);
    if (in->rehab_phase == ZOE_PHASE_EARLY) {
        arms_use_score = zoe_clamp01(1.0 - 0.30 * arms_clamped);
        w_time = 0.15;
        w_trunk = 0.15;
        w_stab = 0.30;
        w_arms = 0.15;
        w_comf = 0.25;
    } else {
        arms_use_score = zoe_clamp01(1.0 - 0.90 * arms_clamped);
        w_time = 0.30;
        w_trunk = 0.20;
        w_stab = 0.15;
        w_arms = 0.25;
        w_comf = 0.10;
    }

    comfort_clamped = zoe_clamp01(in->comfort_rating);
    pain_clamped = zoe_clamp01(in->pain_rating);
    comfort_pain = zoe_clamp01(0.5 * comfort_clamped + 0.5 * (1.0 - pain_clamped));

    gate = zoe_safety_pain_gate(stab_flag, pain_clamped);
    p_raw = (
        w_time * perf_time_score +
        w_trunk * trunk_control_score +
        w_stab * stability_score +
        w_arms * arms_use_score +
        w_comf * comfort_pain
    );
    p_val = zoe_clamp01(p_raw * gate);

    out->p = p_val;
    out->p_raw = p_raw;
    out->gate = gate;
    out->perf_time_score = perf_time_score;
    out->trunk_control_score = trunk_control_score;
    out->stability_score = stability_score;
    out->arms_use_score = arms_use_score;
    out->comfort_pain = comfort_pain;
    out->p8_byte = zoe_quantize_p(p_val);

    return 0;
}

int zoe_p_free_gait(const zoe_free_gait_input_t *in, zoe_free_gait_result_t *out) {
    double speed;
    double target_speed;
    double speed_score;
    double s_p, s_np, s_max;
    double symmetry_score;
    int stab_flag;
    double imu_stability;
    double effort_score;
    double comfort_clamped;
    double pain_clamped;
    double comfort_pain;
    double w_speed, w_sym, w_stab, w_effort, w_comf;
    double gate;
    double p_raw;
    double p_val;

    if (in == NULL || out == NULL) {
        return -1;
    }
    if (in->rehab_phase != ZOE_PHASE_EARLY && in->rehab_phase != ZOE_PHASE_LATE) {
        return -1;
    }

    speed = fmax(0.0, in->speed_m_s);
    target_speed = fmax(1e-6, in->target_speed_m_s);
    speed_score = zoe_clamp01(speed / target_speed);

    s_p = fmax(0.0, in->step_len_paretic_m);
    s_np = fmax(0.0, in->step_len_nonparetic_m);
    s_max = fmax(s_p, s_np);
    if (s_max <= 0.0) {
        symmetry_score = 0.0;
    } else {
        symmetry_score = zoe_clamp01(fmin(s_p, s_np) / s_max);
    }

    stab_flag = (in->stability_flag != 0) ? 1 : 0;
    if (stab_flag == 0) {
        imu_stability = 0.0;
    } else {
        imu_stability = zoe_clamp01(in->imu_stability_score);
    }

    effort_score = zoe_clamp01(1.0 - zoe_clamp01(in->user_effort_proxy));

    comfort_clamped = zoe_clamp01(in->comfort_rating);
    pain_clamped = zoe_clamp01(in->pain_rating);
    comfort_pain = zoe_clamp01(0.5 * comfort_clamped + 0.5 * (1.0 - pain_clamped));

    if (in->rehab_phase == ZOE_PHASE_EARLY) {
        w_speed = 0.15;
        w_sym = 0.25;
        w_stab = 0.30;
        w_effort = 0.10;
        w_comf = 0.20;
    } else {
        w_speed = 0.30;
        w_sym = 0.25;
        w_stab = 0.20;
        w_effort = 0.15;
        w_comf = 0.10;
    }

    gate = zoe_safety_pain_gate(stab_flag, pain_clamped);
    p_raw = (
        w_speed * speed_score +
        w_sym * symmetry_score +
        w_stab * imu_stability +
        w_effort * effort_score +
        w_comf * comfort_pain
    );
    p_val = zoe_clamp01(p_raw * gate);

    out->p = p_val;
    out->p_raw = p_raw;
    out->gate = gate;
    out->speed_score = speed_score;
    out->symmetry_score = symmetry_score;
    out->imu_stability = imu_stability;
    out->effort_score = effort_score;
    out->comfort_pain = comfort_pain;
    out->p8_byte = zoe_quantize_p(p_val);

    return 0;
}

double zoe_score_micro_level(int level) {
    switch (level) {
        case 0: return 0.25;
        case 1: return 0.65;
        case 2: return 0.92;
        default: return -1.0;
    }
}

int zoe_byte_to_micro_level(uint8_t b) {
    if (b < 115) {
        return 0;
    }
    if (b < 201) {
        return 1;
    }
    return 2;
}

uint16_t zoe_count_above_bytes(const uint8_t *bytes, uint16_t n, uint8_t thresh) {
    uint16_t i;
    uint16_t count = 0;
    if (bytes == NULL || n == 0) {
        return 0;
    }
    for (i = 0; i < n; i++) {
        if (bytes[i] > thresh) {
            count++;
        }
    }
    return count;
}

void zoe_compute_k_uniform(const uint8_t *bytes, uint16_t n, zoe_k_uniform_t *out) {
    int k;
    uint16_t k_sum = 0;
    if (out == NULL) {
        return;
    }
    out->n = n;
    if (n == 0 || bytes == NULL) {
        for (k = 0; k < 11; k++) {
            out->counts[k] = 0;
            out->f_table[k] = 0;
        }
        out->k_sum = 0;
        out->k_scaled = 0;
        out->k_pct = 0;
        return;
    }
    for (k = 0; k < 11; k++) {
        uint16_t c = zoe_count_above_bytes(bytes, n, ZOE_THRESH_11[k]);
        uint32_t prod = (uint32_t)c * 255u;
        uint8_t fk = (uint8_t)(prod / (uint32_t)n);
        out->counts[k] = c;
        out->f_table[k] = fk;
        k_sum = (uint16_t)(k_sum + (uint16_t)fk);
    }
    out->k_sum = k_sum;
    out->k_scaled = (uint8_t)(k_sum / 11u);
    out->k_pct = (uint8_t)(((uint32_t)out->k_scaled * 100u) / 255u);
}

static int zoe_cmp_double(const void *pa, const void *pb) {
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

static double zoe_percentile_linear(const double *sorted, size_t n, double q) {
    double idx;
    size_t lo, hi;
    if (n == 0) {
        return 0.0;
    }
    idx = q * (double)(n - 1);
    lo = (size_t)floor(idx);
    hi = (size_t)ceil(idx);
    return sorted[lo] + (idx - (double)lo) * (sorted[hi] - sorted[lo]);
}

int zoe_compute_summary_stats(const double *p_values, size_t n, zoe_summary_stats_t *out) {
    size_t i;
    int k;
    double sum = 0.0;
    double *sorted;
    size_t c050 = 0, c070 = 0, c085 = 0;
    double k_sum = 0.0;

    if (out == NULL) {
        return -1;
    }
    out->n = n;
    if (n == 0 || p_values == NULL) {
        out->n = 0;
        out->mean = 0.0;
        out->median = 0.0;
        out->p25 = 0.0;
        out->p75 = 0.0;
        out->a_050 = 0.0;
        out->a_070 = 0.0;
        out->a_085 = 0.0;
        out->k_phi = 0.0;
        return 0;
    }

    sorted = (double *)malloc(n * sizeof(double));
    if (sorted == NULL) {
        return -1;
    }

    for (i = 0; i < n; i++) {
        double v = p_values[i];
        sorted[i] = v;
        sum += v;
        if (v > 0.50) {
            c050++;
        }
        if (v > 0.70) {
            c070++;
        }
        if (v > 0.85) {
            c085++;
        }
    }

    qsort(sorted, n, sizeof(double), zoe_cmp_double);

    out->mean = sum / (double)n;
    out->p25 = zoe_percentile_linear(sorted, n, 0.25);
    out->median = zoe_percentile_linear(sorted, n, 0.50);
    out->p75 = zoe_percentile_linear(sorted, n, 0.75);
    out->a_050 = (double)c050 / (double)n;
    out->a_070 = (double)c070 / (double)n;
    out->a_085 = (double)c085 / (double)n;

    for (k = 0; k < 11; k++) {
        size_t ck = 0;
        double tau = ZOE_TAU_GRID_11[k];
        for (i = 0; i < n; i++) {
            if (p_values[i] > tau) {
                ck++;
            }
        }
        k_sum += (double)ck / (double)n;
    }
    out->k_phi = k_sum / 11.0;

    free(sorted);
    return 0;
}

int zoe_write_p8_small(const char *path, const double *p_values, uint16_t n) {
    FILE *fp;
    uint8_t hdr[2];
    uint16_t i;

    if (path == NULL || (n > 0 && p_values == NULL)) {
        return -1;
    }
    fp = fopen(path, "wb");
    if (fp == NULL) {
        return -1;
    }

    hdr[0] = (uint8_t)(n & 0xFFu);
    hdr[1] = (uint8_t)((n >> 8) & 0xFFu);
    if (fwrite(hdr, 1, 2, fp) != 2) {
        fclose(fp);
        return -1;
    }
    for (i = 0; i < n; i++) {
        uint8_t b = zoe_quantize_p(p_values[i]);
        if (fwrite(&b, 1, 1, fp) != 1) {
            fclose(fp);
            return -1;
        }
    }

    if (fclose(fp) != 0) {
        return -1;
    }
    return 0;
}

int zoe_write_p8af(const char *path, uint8_t ptype, const double *p_values, uint16_t n) {
    FILE *fp;
    uint8_t hdr[ZOE_P8AF_HEADER_SIZE];
    uint16_t i;

    if (path == NULL || ptype > 6 || (n > 0 && p_values == NULL)) {
        return -1;
    }
    fp = fopen(path, "wb");
    if (fp == NULL) {
        return -1;
    }

    memset(hdr, 0, sizeof(hdr));
    hdr[0] = 'P';
    hdr[1] = '8';
    hdr[2] = 'A';
    hdr[3] = 'F';
    hdr[4] = ZOE_P8AF_VERSION;
    hdr[5] = ptype;
    hdr[6] = (uint8_t)(n & 0xFFu);
    hdr[7] = (uint8_t)((n >> 8) & 0xFFu);

    if (fwrite(hdr, 1, sizeof(hdr), fp) != sizeof(hdr)) {
        fclose(fp);
        return -1;
    }
    for (i = 0; i < n; i++) {
        uint8_t b = zoe_quantize_p(p_values[i]);
        if (fwrite(&b, 1, 1, fp) != 1) {
            fclose(fp);
            return -1;
        }
    }

    if (fclose(fp) != 0) {
        return -1;
    }
    return 0;
}

static void zoe_copy_upper(char *dst, size_t dst_size, const char *src) {
    size_t i = 0;
    if (dst_size == 0) {
        return;
    }
    while (src[i] != '\0' && i + 1 < dst_size) {
        dst[i] = (char)toupper((unsigned char)src[i]);
        i++;
    }
    dst[i] = '\0';
}

int zoe_write_seq_file(
    const char *path,
    const char *patient,
    const char *session,
    uint8_t ptype,
    const double *p_values,
    size_t n
) {
    FILE *fp;
    zoe_summary_stats_t stats;
    char pat_buf[128];
    char ses_buf[128];
    const char *label;
    int rc;

    if (path == NULL || patient == NULL || session == NULL || ptype > 6) {
        return -1;
    }
    if (zoe_compute_summary_stats(p_values, n, &stats) != 0) {
        return -1;
    }

    zoe_copy_upper(pat_buf, sizeof(pat_buf), patient);
    zoe_copy_upper(ses_buf, sizeof(ses_buf), session);
    label = zoe_ptype_seq_label(ptype);

    fp = fopen(path, "wb");
    if (fp == NULL) {
        return -1;
    }

    rc = fprintf(
        fp,
        "PATIENT:%s\r"
        "SESSION:%s\r"
        "P_TYPE:%s\r"
        "N:%lu\r"
        "MEAN:%.3f\r"
        "MEDIAN:%.3f\r"
        "P25:%.3f\r"
        "P75:%.3f\r"
        "A_0.50:%.3f\r"
        "A_0.70:%.3f\r"
        "A_0.85:%.3f\r"
        "KPHI:%.3f\r"
        "END\r",
        pat_buf,
        ses_buf,
        label,
        (unsigned long)stats.n,
        stats.mean,
        stats.median,
        stats.p25,
        stats.p75,
        stats.a_050,
        stats.a_070,
        stats.a_085,
        stats.k_phi
    );

    if (rc < 0 || fclose(fp) != 0) {
        return -1;
    }
    return 0;
}
