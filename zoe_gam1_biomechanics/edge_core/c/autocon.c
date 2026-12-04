/*
 * Zoe Swellmark GAM-1 Biomechanics Autonomy Monitor - Zero-Heap CP/M-Spirit AUTOCON CLI
 *
 * Strictly stdio + POSIX directory traversal + fixed static arrays (zero dynamic heap allocation).
 *
 * Constitutional Notice:
 *   advisory_only = true
 *   clinical_action_authorized = false
 *   cure_claim = false
 *   wet_lab_validation_required = true
 *   sentience_claimed = false
 *   zoe_clone_claimed = false
 *   l5_agi_qualified = false
 *   Computational biomechanics and assistive-robotics research instrumentation only
 *   (not a cleared medical device, clinical diagnosis, or patient treatment recommendation).
 */

#define _POSIX_C_SOURCE 200809L

#include <ctype.h>
#include <dirent.h>
#include <errno.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

#define AUTOCON_MAX_SCORES 8192
#define AUTOCON_MAX_SESSIONS 512
#define AUTOCON_MAX_PATH 2048
#define AUTOCON_MAX_DEPTH 8

typedef struct {
    char subject_id[64];
    char session_id[64];
    char p_type[64];
    char controller_version[64];
    int week_of_rehab;
    int has_controller;
    int has_week;
    size_t count;
} autocon_log_meta_t;

typedef struct {
    char subject_id[64];
    char session_id[64];
    char controller_version[64];
    char p_type[64];
    int week_of_rehab;
    int n_events;
    double mean;
    double median;
    double p25;
    double p75;
    double a050;
    double a070;
    double a085;
    double k_uniform;
    double k_early;
    double k_late;
} autocon_session_row_t;

static double g_scores[AUTOCON_MAX_SCORES];
static double g_sorted[AUTOCON_MAX_SCORES];
static autocon_session_row_t g_sessions[AUTOCON_MAX_SESSIONS];
static size_t g_session_count = 0;

static int ascii_strcasecmp(const char *a, const char *b) {
    while (*a != '\0' && *b != '\0') {
        int ca = tolower((unsigned char)*a);
        int cb = tolower((unsigned char)*b);
        if (ca != cb) {
            return ca - cb;
        }
        ++a;
        ++b;
    }
    return tolower((unsigned char)*a) - tolower((unsigned char)*b);
}

static int ends_with_ci(const char *str, const char *suffix) {
    size_t slen = strlen(str);
    size_t xlen = strlen(suffix);
    if (slen < xlen) {
        return 0;
    }
    return ascii_strcasecmp(str + (slen - xlen), suffix) == 0;
}

static void trim_right(char *s) {
    size_t len = strlen(s);
    while (len > 0 && (s[len - 1] == '\n' || s[len - 1] == '\r' ||
                       s[len - 1] == ' ' || s[len - 1] == '\t')) {
        s[--len] = '\0';
    }
}

static const char *skip_ws(const char *s) {
    while (*s == ' ' || *s == '\t') {
        ++s;
    }
    return s;
}

static void copy_str_bounded(char *dst, size_t dst_cap, const char *src) {
    size_t i = 0;
    if (dst_cap == 0) {
        return;
    }
    while (i + 1 < dst_cap && src[i] != '\0') {
        dst[i] = src[i];
        ++i;
    }
    dst[i] = '\0';
}

static void copy_fixed16(char *dst, size_t dst_cap, const unsigned char *src16) {
    size_t len = 0;
    while (len < 16 && src16[len] != '\0') {
        ++len;
    }
    if (len >= dst_cap) {
        len = dst_cap - 1;
    }
    memcpy(dst, src16, len);
    dst[len] = '\0';
}

static double clamp01_val(double x) {
    if (isnan(x) || x <= 0.0) {
        return 0.0;
    }
    if (x >= 1.0) {
        return 1.0;
    }
    return x;
}

static int cmp_double_asc(const void *pa, const void *pb) {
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

static double linear_quantile(const double *sorted, size_t n, double q) {
    double pos, frac;
    size_t lo, hi;
    if (n == 0) {
        return 0.0;
    }
    if (n == 1) {
        return sorted[0];
    }
    pos = q * (double)(n - 1);
    lo = (size_t)floor(pos);
    hi = (size_t)ceil(pos);
    if (lo == hi) {
        return sorted[lo];
    }
    frac = pos - (double)lo;
    return sorted[lo] * (1.0 - frac) + sorted[hi] * frac;
}

static int parse_p_text(const char *path, autocon_log_meta_t *meta) {
    FILE *fp = fopen(path, "r");
    char line[512];
    int saw_header = 0;
    int has_declared_count = 0;
    size_t declared_count = 0;
    size_t n = 0;

    if (fp == NULL) {
        fprintf(stderr, "AUTOCON ERROR: cannot open '%s': %s\n", path, strerror(errno));
        return 0;
    }

    memset(meta, 0, sizeof(*meta));
    copy_str_bounded(meta->subject_id, sizeof(meta->subject_id), "UNKNOWN");
    copy_str_bounded(meta->session_id, sizeof(meta->session_id), "UNKNOWN");
    copy_str_bounded(meta->p_type, sizeof(meta->p_type), "UNKNOWN");

    while (fgets(line, (int)sizeof(line), fp) != NULL) {
        const char *p;
        trim_right(line);
        p = skip_ws(line);
        if (*p == '\0') {
            continue;
        }
        if (!saw_header) {
            if (strcmp(p, "# AUTONOMY_P_LOG v1") != 0) {
                fprintf(stderr, "AUTOCON ERROR: '%s' missing '# AUTONOMY_P_LOG v1' header\n", path);
                fclose(fp);
                return 0;
            }
            saw_header = 1;
            continue;
        }
        if (*p == '#') {
            p = skip_ws(p + 1);
            if (strncmp(p, "subject_id=", 11) == 0) {
                copy_str_bounded(meta->subject_id, sizeof(meta->subject_id), p + 11);
            } else if (strncmp(p, "session_id=", 11) == 0) {
                copy_str_bounded(meta->session_id, sizeof(meta->session_id), p + 11);
            } else if (strncmp(p, "p_type=", 7) == 0) {
                copy_str_bounded(meta->p_type, sizeof(meta->p_type), p + 7);
            } else if (strncmp(p, "controller_version=", 19) == 0) {
                copy_str_bounded(meta->controller_version, sizeof(meta->controller_version), p + 19);
                meta->has_controller = 1;
            } else if (strncmp(p, "week_of_rehab=", 14) == 0) {
                meta->week_of_rehab = atoi(p + 14);
                meta->has_week = 1;
            } else if (strncmp(p, "count=", 6) == 0) {
                char *end = NULL;
                unsigned long cnt = strtoul(p + 6, &end, 10);
                if (end == p + 6 || *end != '\0' || cnt > AUTOCON_MAX_SCORES) {
                    fprintf(stderr, "AUTOCON ERROR: invalid count in '%s'\n", path);
                    fclose(fp);
                    return 0;
                }
                declared_count = (size_t)cnt;
                has_declared_count = 1;
            }
            continue;
        }

        {
            char *end = NULL;
            double val;
            if (n >= AUTOCON_MAX_SCORES) {
                fprintf(stderr, "AUTOCON ERROR: '%s' exceeds max score capacity (%d)\n",
                        path, AUTOCON_MAX_SCORES);
                fclose(fp);
                return 0;
            }
            errno = 0;
            val = strtod(p, &end);
            if (end == p || *skip_ws(end) != '\0' || !isfinite(val) || val < 0.0 || val > 1.0) {
                fprintf(stderr, "AUTOCON ERROR: invalid score '%s' in '%s'\n", p, path);
                fclose(fp);
                return 0;
            }
            g_scores[n++] = val;
        }
    }

    fclose(fp);
    if (!saw_header) {
        fprintf(stderr, "AUTOCON ERROR: empty file '%s'\n", path);
        return 0;
    }
    if (has_declared_count && n != declared_count) {
        fprintf(stderr, "AUTOCON ERROR: '%s' declared count=%zu but parsed %zu scores\n",
                path, declared_count, n);
        return 0;
    }
    meta->count = n;
    return 1;
}

static int parse_pbin(const char *path, autocon_log_meta_t *meta) {
    FILE *fp = fopen(path, "rb");
    unsigned char hdr[52];
    uint32_t n_u32;
    size_t i;
    unsigned char extra;

    if (fp == NULL) {
        fprintf(stderr, "AUTOCON ERROR: cannot open '%s': %s\n", path, strerror(errno));
        return 0;
    }
    if (fread(hdr, 1, 52, fp) != 52) {
        fprintf(stderr, "AUTOCON ERROR: '%s' truncated (< 52-byte .pbin header)\n", path);
        fclose(fp);
        return 0;
    }

    memset(meta, 0, sizeof(*meta));
    copy_fixed16(meta->subject_id, sizeof(meta->subject_id), hdr);
    copy_fixed16(meta->session_id, sizeof(meta->session_id), hdr + 16);
    copy_fixed16(meta->p_type, sizeof(meta->p_type), hdr + 32);

    n_u32 = (uint32_t)hdr[48] |
            ((uint32_t)hdr[49] << 8) |
            ((uint32_t)hdr[50] << 16) |
            ((uint32_t)hdr[51] << 24);

    if (n_u32 > AUTOCON_MAX_SCORES) {
        fprintf(stderr, "AUTOCON ERROR: '%s' count %u exceeds AUTOCON_MAX_SCORES (%d)\n",
                path, (unsigned)n_u32, AUTOCON_MAX_SCORES);
        fclose(fp);
        return 0;
    }

    for (i = 0; i < (size_t)n_u32; ++i) {
        unsigned char raw[8];
        double val = 0.0;
        if (fread(raw, 1, 8, fp) != 8) {
            fprintf(stderr, "AUTOCON ERROR: '%s' truncated at score %zu of %u\n",
                    path, i, (unsigned)n_u32);
            fclose(fp);
            return 0;
        }
        memcpy(&val, raw, 8);
        if (!isfinite(val) || val < 0.0 || val > 1.0) {
            fprintf(stderr, "AUTOCON ERROR: '%s' out-of-range float64 at index %zu\n", path, i);
            fclose(fp);
            return 0;
        }
        g_scores[i] = val;
    }

    if (fread(&extra, 1, 1, fp) != 0) {
        fprintf(stderr, "AUTOCON ERROR: '%s' size exceeds 52 + 8*%u bytes\n",
                path, (unsigned)n_u32);
        fclose(fp);
        return 0;
    }

    fclose(fp);
    meta->count = (size_t)n_u32;
    return 1;
}

static int load_score_file(const char *path, autocon_log_meta_t *meta) {
    if (ends_with_ci(path, ".pbin")) {
        return parse_pbin(path, meta);
    }
    if (ends_with_ci(path, ".p")) {
        return parse_p_text(path, meta);
    }
    {
        FILE *fp = fopen(path, "rb");
        int ch;
        if (fp == NULL) {
            fprintf(stderr, "AUTOCON ERROR: cannot open '%s': %s\n", path, strerror(errno));
            return 0;
        }
        ch = fgetc(fp);
        fclose(fp);
        if (ch == '#') {
            return parse_p_text(path, meta);
        }
        return parse_pbin(path, meta);
    }
}

static void print_advisory_banner(void) {
    printf("advisory_only=true clinical_action_authorized=false\n");
    printf("Computational biomechanics research instrumentation only (not a cleared medical device).\n");
}

static int cmd_summary(const char *path) {
    autocon_log_meta_t meta;
    size_t n, i;
    size_t c50 = 0, c70 = 0, c85 = 0;
    double sum = 0.0;
    double mean = 0.0, median = 0.0, p25 = 0.0, p75 = 0.0;
    double a050 = 0.0, a070 = 0.0, a085 = 0.0, k_uniform = 0.0;

    if (!load_score_file(path, &meta)) {
        return 1;
    }
    n = meta.count;
    for (i = 0; i < n; ++i) {
        double v = clamp01_val(g_scores[i]);
        g_sorted[i] = v;
        sum += v;
        if (v > 0.50) c50 += 1;
        if (v > 0.70) c70 += 1;
        if (v > 0.85) c85 += 1;
    }
    if (n > 0) {
        qsort(g_sorted, n, sizeof(double), cmp_double_asc);
        mean = sum / (double)n;
        median = linear_quantile(g_sorted, n, 0.50);
        p25 = linear_quantile(g_sorted, n, 0.25);
        p75 = linear_quantile(g_sorted, n, 0.75);
        a050 = (double)c50 / (double)n;
        a070 = (double)c70 / (double)n;
        a085 = (double)c85 / (double)n;
        k_uniform = mean;
    }

    printf("=== AUTOCON SUMMARY ===\n");
    print_advisory_banner();
    printf("file               : %s\n", path);
    printf("subject_id         : %s\n", meta.subject_id);
    printf("session_id         : %s\n", meta.session_id);
    printf("p_type             : %s\n", meta.p_type);
    if (meta.has_controller) {
        printf("controller_version : %s\n", meta.controller_version);
    }
    if (meta.has_week) {
        printf("week_of_rehab      : %d\n", meta.week_of_rehab);
    }
    printf("N                  : %zu\n", n);
    printf("mean               : %.6f\n", mean);
    printf("median             : %.6f\n", median);
    printf("p25                : %.6f\n", p25);
    printf("p75                : %.6f\n", p75);
    printf("A_0.50             : %.6f (%zu/%zu)\n", a050, c50, n);
    printf("A_0.70             : %.6f (%zu/%zu)\n", a070, c70, n);
    printf("A_0.85             : %.6f (%zu/%zu)\n", a085, c85, n);
    printf("K_uniform          : %.6f\n", k_uniform);
    return 0;
}

static int cmd_hist(const char *path) {
    autocon_log_meta_t meta;
    size_t bins[10];
    size_t max_cnt = 1;
    size_t i, n;
    const int bar_width = 36;

    if (!load_score_file(path, &meta)) {
        return 1;
    }
    memset(bins, 0, sizeof(bins));
    n = meta.count;
    for (i = 0; i < n; ++i) {
        double v = clamp01_val(g_scores[i]);
        int b = (int)floor(v * 10.0);
        if (b < 0) b = 0;
        if (b >= 10) b = 9;
        bins[b] += 1;
        if (bins[b] > max_cnt) {
            max_cnt = bins[b];
        }
    }

    printf("=== AUTOCON HISTOGRAM ===\n");
    print_advisory_banner();
    printf("subject_id=%s session_id=%s p_type=%s N=%zu\n",
           meta.subject_id, meta.session_id, meta.p_type, n);

    for (i = 0; i < 10; ++i) {
        double lo = (double)i * 0.1;
        double hi = (double)(i + 1) * 0.1;
        char close_br = (i == 9) ? ']' : ')';
        int filled = (n > 0) ? (int)((bins[i] * (size_t)bar_width + max_cnt / 2) / max_cnt) : 0;
        double pct = (n > 0) ? (100.0 * (double)bins[i] / (double)n) : 0.0;
        char bar[64];
        int k;
        if (bins[i] > 0 && filled == 0) {
            filled = 1;
        }
        if (filled > bar_width) {
            filled = bar_width;
        }
        for (k = 0; k < bar_width; ++k) {
            bar[k] = (k < filled) ? '#' : '.';
        }
        bar[bar_width] = '\0';
        printf("[%.1f-%.1f%c | %s | %4zu (%5.1f%%)\n", lo, hi, close_br, bar, bins[i], pct);
    }
    return 0;
}

static int parse_kv_double(const char *line, const char *key, double *out) {
    const char *p = strstr(line, key);
    char *end = NULL;
    double val;
    if (p == NULL) {
        return 0;
    }
    p += strlen(key);
    val = strtod(p, &end);
    if (end == p || !isfinite(val)) {
        return 0;
    }
    *out = val;
    return 1;
}

static int parse_kv_int(const char *line, const char *key, int *out) {
    const char *p = strstr(line, key);
    char *end = NULL;
    long val;
    if (p == NULL) {
        return 0;
    }
    p += strlen(key);
    val = strtol(p, &end, 10);
    if (end == p) {
        return 0;
    }
    *out = (int)val;
    return 1;
}

static void parse_summary_file_for_trend(
    const char *filepath,
    const char *target_subject,
    const char *target_ptype
) {
    FILE *fp = fopen(filepath, "r");
    char line[1024];
    int saw_header = 0;
    char subj[64] = "";
    char sess[64] = "";
    char ctrl[64] = "unknown";
    int week = 0;

    if (fp == NULL) {
        return;
    }

    while (fgets(line, (int)sizeof(line), fp) != NULL) {
        const char *p;
        trim_right(line);
        p = skip_ws(line);
        if (*p == '\0') {
            continue;
        }
        if (!saw_header) {
            if (strcmp(p, "# AUTONOMY_SESSION_SUMMARY v1") != 0) {
                fclose(fp);
                return;
            }
            saw_header = 1;
            continue;
        }
        if (*p == '#') {
            continue;
        }
        if (strncmp(p, "subject_id:", 11) == 0) {
            copy_str_bounded(subj, sizeof(subj), skip_ws(p + 11));
        } else if (strncmp(p, "session_id:", 11) == 0) {
            copy_str_bounded(sess, sizeof(sess), skip_ws(p + 11));
        } else if (strncmp(p, "controller_version:", 19) == 0) {
            copy_str_bounded(ctrl, sizeof(ctrl), skip_ws(p + 19));
        } else if (strncmp(p, "week_of_rehab:", 14) == 0) {
            week = atoi(skip_ws(p + 14));
        } else if (strncmp(p, "p_type:", 7) == 0) {
            const char *pt = skip_ws(p + 7);
            char ptype_buf[64];
            size_t plen = 0;
            autocon_session_row_t row;

            while (pt[plen] != '\0' && pt[plen] != ' ' && pt[plen] != '|' && plen + 1 < sizeof(ptype_buf)) {
                ptype_buf[plen] = pt[plen];
                ++plen;
            }
            ptype_buf[plen] = '\0';

            if (subj[0] == '\0' || sess[0] == '\0') {
                continue;
            }
            if (ascii_strcasecmp(subj, target_subject) != 0) {
                continue;
            }
            if (ascii_strcasecmp(ptype_buf, target_ptype) != 0) {
                continue;
            }
            if (g_session_count >= AUTOCON_MAX_SESSIONS) {
                continue;
            }

            memset(&row, 0, sizeof(row));
            copy_str_bounded(row.subject_id, sizeof(row.subject_id), subj);
            copy_str_bounded(row.session_id, sizeof(row.session_id), sess);
            copy_str_bounded(row.controller_version, sizeof(row.controller_version), ctrl);
            copy_str_bounded(row.p_type, sizeof(row.p_type), ptype_buf);
            row.week_of_rehab = week;
            (void)parse_kv_int(p, "n=", &row.n_events);
            (void)parse_kv_double(p, "mean=", &row.mean);
            (void)parse_kv_double(p, "median=", &row.median);
            (void)parse_kv_double(p, "p25=", &row.p25);
            (void)parse_kv_double(p, "p75=", &row.p75);
            (void)parse_kv_double(p, "a050=", &row.a050);
            (void)parse_kv_double(p, "a070=", &row.a070);
            (void)parse_kv_double(p, "a085=", &row.a085);
            (void)parse_kv_double(p, "k_uniform=", &row.k_uniform);
            (void)parse_kv_double(p, "k_early=", &row.k_early);
            (void)parse_kv_double(p, "k_late=", &row.k_late);

            g_sessions[g_session_count++] = row;
        }
    }

    fclose(fp);
}

static void scan_dir_for_summaries(
    const char *dir_path,
    int depth,
    const char *target_subject,
    const char *target_ptype
) {
    DIR *dp;
    struct dirent *ent;
    char child[AUTOCON_MAX_PATH];

    if (depth > AUTOCON_MAX_DEPTH) {
        return;
    }
    dp = opendir(dir_path);
    if (dp == NULL) {
        return;
    }
    while ((ent = readdir(dp)) != NULL) {
        struct stat st;
        size_t dlen, nlen;
        if (strcmp(ent->d_name, ".") == 0 || strcmp(ent->d_name, "..") == 0) {
            continue;
        }
        dlen = strlen(dir_path);
        nlen = strlen(ent->d_name);
        if (dlen + 1 + nlen + 1 >= sizeof(child)) {
            continue;
        }
        memcpy(child, dir_path, dlen);
        if (dlen > 0 && dir_path[dlen - 1] != '/') {
            child[dlen] = '/';
            memcpy(child + dlen + 1, ent->d_name, nlen + 1);
        } else {
            memcpy(child + dlen, ent->d_name, nlen + 1);
        }
        if (stat(child, &st) != 0) {
            continue;
        }
        if (S_ISDIR(st.st_mode)) {
            scan_dir_for_summaries(child, depth + 1, target_subject, target_ptype);
        } else if (S_ISREG(st.st_mode) && ends_with_ci(ent->d_name, "_SUMMARY.txt")) {
            parse_summary_file_for_trend(child, target_subject, target_ptype);
        }
    }
    closedir(dp);
}

static int cmp_session_row(const void *pa, const void *pb) {
    const autocon_session_row_t *a = (const autocon_session_row_t *)pa;
    const autocon_session_row_t *b = (const autocon_session_row_t *)pb;
    if (a->week_of_rehab != b->week_of_rehab) {
        return (a->week_of_rehab < b->week_of_rehab) ? -1 : 1;
    }
    return strcmp(a->session_id, b->session_id);
}

static char spark_char(double val01) {
    static const char LEVELS[10] = "._-=+*#%@";
    double c = clamp01_val(val01);
    int idx = (int)floor(c * 8.0 + 0.5);
    if (idx < 0) idx = 0;
    if (idx > 8) idx = 8;
    return LEVELS[idx];
}

static int cmd_trend(const char *subject_id, const char *dir_path, const char *p_type) {
    struct stat st;
    char spark_mean[AUTOCON_MAX_SESSIONS + 1];
    char spark_klate[AUTOCON_MAX_SESSIONS + 1];
    size_t i;

    if (stat(dir_path, &st) != 0 || !S_ISDIR(st.st_mode)) {
        fprintf(stderr, "AUTOCON ERROR: '%s' is not an accessible directory\n", dir_path);
        return 1;
    }

    g_session_count = 0;
    scan_dir_for_summaries(dir_path, 0, subject_id, p_type);
    if (g_session_count == 0) {
        fprintf(stderr, "AUTOCON ERROR: no summary records found for subject='%s' p_type='%s' under '%s'\n",
                subject_id, p_type, dir_path);
        return 1;
    }

    qsort(g_sessions, g_session_count, sizeof(autocon_session_row_t), cmp_session_row);

    printf("=== AUTOCON TREND ===\n");
    print_advisory_banner();
    printf("subject_id=%s p_type=%s sessions=%zu dir=%s\n",
           g_sessions[0].subject_id, g_sessions[0].p_type, g_session_count, dir_path);
    printf("%-18s | %2s | %-8s | %3s | %8s | %8s | %8s | %8s | %8s\n",
           "SESSION", "WK", "CTRL", "N", "MEAN", "A0.50", "A0.70", "A0.85", "K_LATE");
    printf("-------------------+----+----------+-----+----------+----------+----------+----------+----------\n");

    for (i = 0; i < g_session_count; ++i) {
        const autocon_session_row_t *r = &g_sessions[i];
        printf("%-18.18s | %2d | %-8.8s | %3d | %8.4f | %8.4f | %8.4f | %8.4f | %8.4f\n",
               r->session_id,
               r->week_of_rehab,
               r->controller_version,
               r->n_events,
               r->mean,
               r->a050,
               r->a070,
               r->a085,
               r->k_late);
        spark_mean[i] = spark_char(r->mean);
        spark_klate[i] = spark_char(r->k_late);
    }
    spark_mean[g_session_count] = '\0';
    spark_klate[g_session_count] = '\0';

    printf("SPARKLINE_MEAN     : [%s] (scale: . _ - = + * # %% @)\n", spark_mean);
    printf("SPARKLINE_K_LATE   : [%s]\n", spark_klate);
    if (g_session_count >= 2) {
        const autocon_session_row_t *first = &g_sessions[0];
        const autocon_session_row_t *last = &g_sessions[g_session_count - 1];
        printf("DELTA_LATEST_FIRST : mean=%+.4f  k_late=%+.4f\n",
               last->mean - first->mean, last->k_late - first->k_late);
    }
    return 0;
}

static void print_usage(FILE *fp) {
    fprintf(fp,
            "Zoe Swellmark GAM-1 AUTOCON (Zero-Heap C99 Console)\n"
            "advisory_only=true clinical_action_authorized=false\n"
            "Usage:\n"
            "  autocon summary <file.p|.pbin>\n"
            "  autocon hist <file.p|.pbin>\n"
            "  autocon trend <subject_id> <dir> [p_type]\n");
}

int main(int argc, char **argv) {
    if (argc < 2) {
        print_usage(stderr);
        return 2;
    }
    if (strcmp(argv[1], "-h") == 0 || strcmp(argv[1], "--help") == 0) {
        print_usage(stdout);
        return 0;
    }
    if (strcmp(argv[1], "summary") == 0) {
        if (argc != 3) {
            fprintf(stderr, "AUTOCON ERROR: summary requires <file.p|.pbin>\n");
            return 2;
        }
        return cmd_summary(argv[2]);
    }
    if (strcmp(argv[1], "hist") == 0) {
        if (argc != 3) {
            fprintf(stderr, "AUTOCON ERROR: hist requires <file.p|.pbin>\n");
            return 2;
        }
        return cmd_hist(argv[2]);
    }
    if (strcmp(argv[1], "trend") == 0) {
        const char *p_type = "OVERALL";
        if (argc < 4 || argc > 5) {
            fprintf(stderr, "AUTOCON ERROR: trend requires <subject_id> <dir> [p_type]\n");
            return 2;
        }
        if (argc == 5) {
            p_type = argv[4];
        }
        return cmd_trend(argv[2], argv[3], p_type);
    }

    fprintf(stderr, "AUTOCON ERROR: unknown subcommand '%s'\n", argv[1]);
    print_usage(stderr);
    return 2;
}
