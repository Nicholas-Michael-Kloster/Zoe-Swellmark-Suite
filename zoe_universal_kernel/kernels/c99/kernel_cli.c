/*
 * Zoe Swellmark Universal Autonomy Kernel - C99 CLI
 *
 * Strictly zero heap allocation. Uses a 4096-byte streaming buffer for .P8 I/O.
 * Strictly non-clinical computational research framing:
 *   advisory_only = true, clinical_action_authorized = false,
 *   cure_claim = false, wet_lab_validation_required = true,
 *   sentience_claimed = false, zoe_clone_claimed = false,
 *   l5_agi_qualified = false
 */

#include "autonomy_kernel.h"

#include <math.h>
#include <stdio.h>
#include <string.h>

static double g_p_buf[ZUK_MAX_N];

static void print_double_exact(double v) {
    char buf[64];
    if (v == 0.0) {
        v = 0.0;
    }
    snprintf(buf, sizeof(buf), "%.17g", v);
    fputs(buf, stdout);
}

static void print_p8_json(const zuk_p8_result_t *res) {
    size_t i;

    fputs("{\"format\":\"P8\",\"header_type\":\"", stdout);
    fputs(zuk_header_type_name(res->header_type), stdout);
    fprintf(stdout, "\",\"n\":%llu,\"sum_p\":%llu,\"mean_p\":",
            (unsigned long long)res->n,
            (unsigned long long)res->sum_p);
    print_double_exact(res->mean_p);

    fputs(",\"thresholds\":[", stdout);
    for (i = 0u; i < res->n_thresholds; ++i) {
        if (i > 0u) {
            putchar(',');
        }
        fprintf(stdout, "%u", (unsigned int)res->thresholds[i]);
    }

    fputs("],\"counts\":[", stdout);
    for (i = 0u; i < res->n_thresholds; ++i) {
        if (i > 0u) {
            putchar(',');
        }
        fprintf(stdout, "%llu", (unsigned long long)res->counts[i]);
    }

    fputs("],\"fractions\":[", stdout);
    for (i = 0u; i < res->n_thresholds; ++i) {
        if (i > 0u) {
            putchar(',');
        }
        print_double_exact(res->fractions[i]);
    }

    fputs("],\"grid_11_counts\":[", stdout);
    for (i = 0u; i < (size_t)ZUK_GRID_11_N; ++i) {
        if (i > 0u) {
            putchar(',');
        }
        fprintf(stdout, "%llu", (unsigned long long)res->grid_11_counts[i]);
    }

    fputs("],\"K_uniform\":", stdout);
    print_double_exact(res->K_uniform);
    fputs(",\"K_trapezoid\":", stdout);
    print_double_exact(res->K_trapezoid);
    putchar('}');
}

static void print_float_json(const zuk_float_result_t *res) {
    size_t i;

    fprintf(stdout, "{\"format\":\"FLOAT\",\"n\":%llu,\"mean_p\":",
            (unsigned long long)res->n);
    print_double_exact(res->mean_p);

    fputs(",\"taus\":[", stdout);
    for (i = 0u; i < res->n_taus; ++i) {
        if (i > 0u) {
            putchar(',');
        }
        print_double_exact(res->taus[i]);
    }

    fputs("],\"A_counts\":[", stdout);
    for (i = 0u; i < res->n_taus; ++i) {
        if (i > 0u) {
            putchar(',');
        }
        fprintf(stdout, "%llu", (unsigned long long)res->A_counts[i]);
    }

    fputs("],\"A_fractions\":[", stdout);
    for (i = 0u; i < res->n_taus; ++i) {
        if (i > 0u) {
            putchar(',');
        }
        print_double_exact(res->A_fractions[i]);
    }

    fputs("],\"grid_21_counts\":[", stdout);
    for (i = 0u; i < (size_t)ZUK_GRID_21_N; ++i) {
        if (i > 0u) {
            putchar(',');
        }
        fprintf(stdout, "%llu", (unsigned long long)res->grid_21_counts[i]);
    }

    fputs("],\"K_uniform\":", stdout);
    print_double_exact(res->K_uniform);
    fputs(",\"K_trapezoid\":", stdout);
    print_double_exact(res->K_trapezoid);
    putchar('}');
}

static int parse_csv_doubles(
    const char *csv,
    int allow_empty,
    double *out,
    size_t max_count,
    size_t *out_count
) {
    const char *cur;
    size_t count = 0u;

    if (csv == NULL || out == NULL || out_count == NULL) {
        return ZUK_ERR_NULL;
    }
    if (csv[0] == '\0') {
        if (!allow_empty) {
            return ZUK_ERR_FORMAT;
        }
        *out_count = 0u;
        return ZUK_OK;
    }

    cur = csv;
    for (;;) {
        const char *comma = strchr(cur, ',');
        size_t tok_len = (comma != NULL) ? (size_t)(comma - cur) : strlen(cur);
        double val;
        int rc;

        if (tok_len == 0u) {
            return ZUK_ERR_FORMAT;
        }
        if (count >= max_count) {
            return ZUK_ERR_CAPACITY;
        }
        rc = zuk_parse_decimal_double(cur, tok_len, &val);
        if (rc != ZUK_OK) {
            return rc;
        }
        out[count++] = val;

        if (comma == NULL) {
            break;
        }
        cur = comma + 1;
        if (cur[0] == '\0') {
            /* Trailing comma creates an empty token */
            return ZUK_ERR_FORMAT;
        }
    }

    *out_count = count;
    return ZUK_OK;
}

static int eval_p8_file(const char *path, zuk_p8_result_t *out) {
    FILE *fp;
    uint8_t buf[4096];
    zuk_p8_stream_t stream;
    int rc;
    size_t nr;

    if (path == NULL || out == NULL) {
        return ZUK_ERR_NULL;
    }

    fp = fopen(path, "rb");
    if (fp == NULL) {
        return ZUK_ERR_FORMAT;
    }

    rc = zuk_p8_stream_init(&stream, NULL, 0u);
    if (rc != ZUK_OK) {
        fclose(fp);
        return rc;
    }

    while ((nr = fread(buf, 1u, sizeof(buf), fp)) > 0u) {
        rc = zuk_p8_stream_update(&stream, buf, nr);
        if (rc != ZUK_OK) {
            fclose(fp);
            return rc;
        }
    }
    if (ferror(fp)) {
        fclose(fp);
        return ZUK_ERR_FORMAT;
    }
    fclose(fp);

    return zuk_p8_stream_finish(&stream, out);
}

static int cmd_eval_p8(int argc, char **argv) {
    zuk_p8_result_t res;
    int rc;

    if (argc != 3) {
        fprintf(stderr, "Usage: c99_cli eval-p8 <path>\n");
        return 1;
    }
    rc = eval_p8_file(argv[2], &res);
    if (rc != ZUK_OK) {
        fprintf(stderr, "eval-p8 failed: error %d\n", rc);
        return 1;
    }
    print_p8_json(&res);
    putchar('\n');
    return 0;
}

static int cmd_eval_float(int argc, char **argv) {
    size_t n = 0u;
    double taus_buf[ZUK_MAX_TAUS];
    const double *taus_ptr = NULL;
    size_t n_taus = 0u;
    zuk_float_result_t res;
    int rc;

    if (argc < 3 || argc > 4) {
        fprintf(stderr, "Usage: c99_cli eval-float <p_csv> [taus_csv]\n");
        return 1;
    }

    rc = parse_csv_doubles(argv[2], 1, g_p_buf, (size_t)ZUK_MAX_N, &n);
    if (rc != ZUK_OK) {
        fprintf(stderr, "eval-float invalid p_csv: error %d\n", rc);
        return 1;
    }

    if (argc == 4) {
        rc = parse_csv_doubles(argv[3], 0, taus_buf, (size_t)ZUK_MAX_TAUS, &n_taus);
        if (rc != ZUK_OK) {
            fprintf(stderr, "eval-float invalid taus_csv: error %d\n", rc);
            return 1;
        }
        taus_ptr = taus_buf;
    }

    rc = zuk_autonomy_kernel(g_p_buf, n, taus_ptr, n_taus, &res);
    if (rc != ZUK_OK) {
        fprintf(stderr, "eval-float kernel failed: error %d\n", rc);
        return 1;
    }

    print_float_json(&res);
    putchar('\n');
    return 0;
}

static int cmd_parse_log(int argc, char **argv) {
    zuk_log_record_t rec;
    int rc;

    if (argc != 3) {
        fprintf(stderr, "Usage: c99_cli parse-log <line>\n");
        return 1;
    }

    rc = zuk_parse_log_line(argv[2], &rec);
    if (rc != ZUK_OK) {
        fprintf(stderr, "parse-log invalid line: error %d\n", rc);
        return 1;
    }

    fprintf(stdout, "{\"PAT\":\"%s\",\"SES\":\"%s\",\"TYPE\":\"%s\",\"N\":%llu,\"M\":",
            rec.pat, rec.ses, rec.type, (unsigned long long)rec.n);
    print_double_exact(rec.m);
    fputs(",\"G\":", stdout);
    print_double_exact(rec.g);
    fputs(",\"VG\":", stdout);
    print_double_exact(rec.vg);
    fputs(",\"K\":", stdout);
    print_double_exact(rec.k);
    fputs("}\n", stdout);
    return 0;
}

static int cmd_to_log(int argc, char **argv) {
    zuk_p8_result_t res;
    char line_buf[512];
    int rc;

    if (argc != 6) {
        fprintf(stderr, "Usage: c99_cli to-log <pat> <ses> <type> <path.p8>\n");
        return 1;
    }

    rc = zuk_validate_log_id(argv[2]);
    if (rc != ZUK_OK) {
        fprintf(stderr, "to-log invalid pat: error %d\n", rc);
        return 1;
    }
    rc = zuk_validate_log_id(argv[3]);
    if (rc != ZUK_OK) {
        fprintf(stderr, "to-log invalid ses: error %d\n", rc);
        return 1;
    }
    rc = zuk_validate_log_id(argv[4]);
    if (rc != ZUK_OK) {
        fprintf(stderr, "to-log invalid type: error %d\n", rc);
        return 1;
    }

    rc = eval_p8_file(argv[5], &res);
    if (rc != ZUK_OK) {
        fprintf(stderr, "to-log eval-p8 failed: error %d\n", rc);
        return 1;
    }

    rc = zuk_format_log_line(argv[2], argv[3], argv[4], &res, line_buf, sizeof(line_buf));
    if (rc != ZUK_OK) {
        fprintf(stderr, "to-log format failed: error %d\n", rc);
        return 1;
    }

    fprintf(stdout, "%s\n", line_buf);
    return 0;
}

static int cmd_canonical_check(int argc) {
    static const double CANON_P[10] = {0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75};
    static const double CANON_TAUS[3] = {0.5, 0.7, 0.85};
    static const uint8_t CANON_P8[12] = {
        10u, 0u, 51u, 102u, 128u, 166u, 179u, 204u, 230u, 26u, 153u, 191u
    };
    static const uint64_t EXP_G21[21] = {
        10u, 10u, 9u, 9u, 8u, 8u, 8u, 8u, 7u, 7u, 6u, 6u, 5u, 4u, 3u, 2u, 1u, 1u, 0u, 0u, 0u
    };
    static const uint64_t EXP_G11[11] = {
        10u, 9u, 8u, 8u, 7u, 6u, 5u, 3u, 1u, 0u, 0u
    };

    zuk_float_result_t fres;
    zuk_p8_result_t pres;
    size_t i;
    int rc;

    if (argc != 2) {
        fprintf(stderr, "Usage: c99_cli canonical-check\n");
        return 1;
    }

    rc = zuk_autonomy_kernel(CANON_P, 10u, CANON_TAUS, 3u, &fres);
    if (rc != ZUK_OK) {
        fprintf(stderr, "canonical-check float failed: %d\n", rc);
        return 1;
    }
    for (i = 0u; i < 10u; ++i) {
        uint8_t q = 0u;
        if (zuk_quantize_u8(CANON_P[i], &q) != ZUK_OK || q != CANON_P8[2u + i]) {
            fprintf(stderr, "canonical-check quantize mismatch at %zu\n", i);
            return 1;
        }
    }
    rc = zuk_eval_p8(CANON_P8, sizeof(CANON_P8), NULL, 0u, &pres);
    if (rc != ZUK_OK) {
        fprintf(stderr, "canonical-check p8 failed: %d\n", rc);
        return 1;
    }

    if (fres.n != 10u
        || fabs(fres.mean_p - 0.56) > 1e-12
        || fres.A_counts[0] != 6u || fres.A_counts[1] != 3u || fres.A_counts[2] != 1u
        || fres.K_uniform != (112.0 / 210.0)
        || fres.K_trapezoid != 0.535) {
        fprintf(stderr, "canonical-check float expectation failed\n");
        return 1;
    }
    for (i = 0u; i < 21u; ++i) {
        if (fres.grid_21_counts[i] != EXP_G21[i]) {
            fprintf(stderr, "canonical-check grid_21 mismatch at %zu\n", i);
            return 1;
        }
    }
    if (pres.n != 10u
        || pres.sum_p != 1430u
        || pres.mean_p != (1430.0 / 2550.0)
        || pres.counts[0] != 6u || pres.counts[1] != 3u || pres.counts[2] != 1u
        || pres.K_uniform != (57.0 / 110.0)
        || pres.K_trapezoid != 0.52) {
        fprintf(stderr, "canonical-check p8 expectation failed\n");
        return 1;
    }
    for (i = 0u; i < 11u; ++i) {
        if (pres.grid_11_counts[i] != EXP_G11[i]) {
            fprintf(stderr, "canonical-check grid_11 mismatch at %zu\n", i);
            return 1;
        }
    }

    fputs("{\"float_result\":", stdout);
    print_float_json(&fres);
    fputs(",\"p8_result\":", stdout);
    print_p8_json(&pres);
    fputs(",\"ok\":true}\n", stdout);
    return 0;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "Usage: c99_cli <eval-p8|eval-float|parse-log|to-log|canonical-check> ...\n");
        return 1;
    }
    if (strcmp(argv[1], "eval-p8") == 0) {
        return cmd_eval_p8(argc, argv);
    }
    if (strcmp(argv[1], "eval-float") == 0) {
        return cmd_eval_float(argc, argv);
    }
    if (strcmp(argv[1], "parse-log") == 0) {
        return cmd_parse_log(argc, argv);
    }
    if (strcmp(argv[1], "to-log") == 0) {
        return cmd_to_log(argc, argv);
    }
    if (strcmp(argv[1], "canonical-check") == 0) {
        return cmd_canonical_check(argc);
    }
    fprintf(stderr, "Unknown subcommand: %s\n", argv[1]);
    return 1;
}
