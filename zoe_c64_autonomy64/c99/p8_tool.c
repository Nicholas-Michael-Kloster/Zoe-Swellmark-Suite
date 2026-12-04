/*
 * Zoe Swellmark Autonomy Console 64 - C99 CLI Tool (`p8_tool`)
 * Framed strictly for non-clinical computational research, archival, and educational instrumentation.
 */

#include "non_exo_p8.h"

#include <errno.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int parse_double_arg(const char *s, double *out) {
    char *endptr = NULL;
    double val;
    if (s == NULL || *s == '\0') {
        return -1;
    }
    errno = 0;
    val = strtod(s, &endptr);
    if (errno == ERANGE || endptr == s || *endptr != '\0' || !isfinite(val)) {
        return -1;
    }
    *out = val;
    return 0;
}

static int parse_int_arg(const char *s, int *out) {
    char *endptr = NULL;
    long val;
    if (s == NULL || *s == '\0') {
        return -1;
    }
    errno = 0;
    val = strtol(s, &endptr, 10);
    if (errno == ERANGE || endptr == s || *endptr != '\0') {
        return -1;
    }
    *out = (int)val;
    return 0;
}

static void print_usage(void) {
    fprintf(
        stderr,
        "Usage:\n"
        "  p8_tool encode-small <out.p8> <p0> [p1 ...]\n"
        "  p8_tool encode-p8af <out.p8> <ptype> <p0> [p1 ...]\n"
        "  p8_tool inspect <in.p8>\n"
        "  p8_tool export-seq <out.seq> <patient> <session> <ptype> <p0> [p1 ...]\n"
        "  p8_tool sts <time_s> <t_ref_s> <flex_deg> <sway_rms> <arms> <comfort> <pain> <stab_flag> <early|late>\n"
        "  p8_tool free-gait <speed> <target_speed> <paretic_len> <nonparetic_len> <imu_stab> <effort> <comfort> <pain> <stab_flag> <early|late>\n"
        "  p8_tool micro <0|1|2>\n"
    );
}

static int cmd_encode_small(int argc, char **argv) {
    const char *out_path;
    size_t n;
    double *vals = NULL;
    size_t i;
    int rc;

    if (argc < 3) {
        print_usage();
        return 1;
    }
    out_path = argv[2];
    n = (size_t)(argc - 3);
    if (n > 65535u) {
        fprintf(stderr, "Error: sample count %lu exceeds 65535\n", (unsigned long)n);
        return 1;
    }
    if (n > 0) {
        vals = (double *)malloc(n * sizeof(double));
        if (vals == NULL) {
            fprintf(stderr, "Error: out of memory\n");
            return 1;
        }
        for (i = 0; i < n; i++) {
            if (parse_double_arg(argv[3 + (int)i], &vals[i]) != 0) {
                fprintf(stderr, "Error: invalid float '%s'\n", argv[3 + (int)i]);
                free(vals);
                return 1;
            }
        }
    }

    rc = zoe_write_p8_small(out_path, vals, (uint16_t)n);
    free(vals);
    if (rc != 0) {
        fprintf(stderr, "Error: failed to write '%s'\n", out_path);
        return 1;
    }
    return 0;
}

static int cmd_encode_p8af(int argc, char **argv) {
    const char *out_path;
    int ptype;
    size_t n;
    double *vals = NULL;
    size_t i;
    int rc;

    if (argc < 4) {
        print_usage();
        return 1;
    }
    out_path = argv[2];
    ptype = zoe_parse_ptype(argv[3]);
    if (ptype < 0 || ptype > 6) {
        fprintf(stderr, "Error: invalid ptype '%s'\n", argv[3]);
        return 1;
    }
    n = (size_t)(argc - 4);
    if (n > 65535u) {
        fprintf(stderr, "Error: sample count %lu exceeds 65535\n", (unsigned long)n);
        return 1;
    }
    if (n > 0) {
        vals = (double *)malloc(n * sizeof(double));
        if (vals == NULL) {
            fprintf(stderr, "Error: out of memory\n");
            return 1;
        }
        for (i = 0; i < n; i++) {
            if (parse_double_arg(argv[4 + (int)i], &vals[i]) != 0) {
                fprintf(stderr, "Error: invalid float '%s'\n", argv[4 + (int)i]);
                free(vals);
                return 1;
            }
        }
    }

    rc = zoe_write_p8af(out_path, (uint8_t)ptype, vals, (uint16_t)n);
    free(vals);
    if (rc != 0) {
        fprintf(stderr, "Error: failed to write '%s'\n", out_path);
        return 1;
    }
    return 0;
}

static int cmd_inspect(int argc, char **argv) {
    const char *in_path;
    FILE *fp;
    long raw_size;
    size_t file_size;
    uint8_t *buf;
    size_t nread;
    zoe_k_uniform_t ku;
    int k;

    if (argc != 3) {
        print_usage();
        return 1;
    }
    in_path = argv[2];
    fp = fopen(in_path, "rb");
    if (fp == NULL) {
        fprintf(stderr, "Error: cannot open '%s'\n", in_path);
        return 1;
    }
    if (fseek(fp, 0, SEEK_END) != 0) {
        fclose(fp);
        fprintf(stderr, "Error: seek failed on '%s'\n", in_path);
        return 1;
    }
    raw_size = ftell(fp);
    if (raw_size < 0) {
        fclose(fp);
        fprintf(stderr, "Error: ftell failed on '%s'\n", in_path);
        return 1;
    }
    if (fseek(fp, 0, SEEK_SET) != 0) {
        fclose(fp);
        fprintf(stderr, "Error: rewind failed on '%s'\n", in_path);
        return 1;
    }
    file_size = (size_t)raw_size;
    if (file_size < 2) {
        fclose(fp);
        fprintf(stderr, "Error: '%s' too small to be a .P8 file\n", in_path);
        return 1;
    }
    buf = (uint8_t *)malloc(file_size);
    if (buf == NULL) {
        fclose(fp);
        fprintf(stderr, "Error: out of memory\n");
        return 1;
    }
    nread = fread(buf, 1, file_size, fp);
    fclose(fp);
    if (nread != file_size) {
        free(buf);
        fprintf(stderr, "Error: short read on '%s'\n", in_path);
        return 1;
    }

    if (file_size >= ZOE_P8AF_HEADER_SIZE && memcmp(buf, "P8AF", 4) == 0) {
        uint8_t ptype = buf[5];
        uint16_t n = (uint16_t)((uint16_t)buf[6] | ((uint16_t)buf[7] << 8));
        if (file_size != (size_t)ZOE_P8AF_HEADER_SIZE + (size_t)n) {
            free(buf);
            fprintf(stderr, "Error: P8AF length mismatch in '%s'\n", in_path);
            return 1;
        }
        zoe_compute_k_uniform(buf + ZOE_P8AF_HEADER_SIZE, n, &ku);
        printf("FORMAT: P8AF\n");
        printf("PTYPE: %u (%s)\n", (unsigned int)ptype, zoe_ptype_name(ptype));
    } else {
        uint16_t n = (uint16_t)((uint16_t)buf[0] | ((uint16_t)buf[1] << 8));
        if (file_size != 2u + (size_t)n) {
            free(buf);
            fprintf(stderr, "Error: AUTOSMALL length mismatch in '%s'\n", in_path);
            return 1;
        }
        zoe_compute_k_uniform(buf + 2, n, &ku);
        printf("FORMAT: AUTOSMALL\n");
        printf("PTYPE: none\n");
    }

    printf("N: %u\n", (unsigned int)ku.n);
    printf("K_SUM: %u\n", (unsigned int)ku.k_sum);
    printf("K_SCALED: %u\n", (unsigned int)ku.k_scaled);
    printf("K_PCT: %u\n", (unsigned int)ku.k_pct);
    printf("F_TABLE:");
    for (k = 0; k < 11; k++) {
        printf(" %u", (unsigned int)ku.f_table[k]);
    }
    printf("\n");

    free(buf);
    return 0;
}

static int cmd_export_seq(int argc, char **argv) {
    const char *out_path;
    const char *patient;
    const char *session;
    int ptype;
    size_t n;
    double *vals = NULL;
    size_t i;
    int rc;

    if (argc < 6) {
        print_usage();
        return 1;
    }
    out_path = argv[2];
    patient = argv[3];
    session = argv[4];
    ptype = zoe_parse_ptype(argv[5]);
    if (ptype < 0 || ptype > 6) {
        fprintf(stderr, "Error: invalid ptype '%s'\n", argv[5]);
        return 1;
    }
    n = (size_t)(argc - 6);
    if (n > 0) {
        vals = (double *)malloc(n * sizeof(double));
        if (vals == NULL) {
            fprintf(stderr, "Error: out of memory\n");
            return 1;
        }
        for (i = 0; i < n; i++) {
            if (parse_double_arg(argv[6 + (int)i], &vals[i]) != 0) {
                fprintf(stderr, "Error: invalid float '%s'\n", argv[6 + (int)i]);
                free(vals);
                return 1;
            }
        }
    }

    rc = zoe_write_seq_file(out_path, patient, session, (uint8_t)ptype, vals, n);
    free(vals);
    if (rc != 0) {
        fprintf(stderr, "Error: failed to write '%s'\n", out_path);
        return 1;
    }
    return 0;
}

static int cmd_sts(int argc, char **argv) {
    zoe_sts_input_t in;
    zoe_sts_result_t out;
    int stab_flag;
    int phase;

    if (argc != 11) {
        print_usage();
        return 1;
    }
    if (parse_double_arg(argv[2], &in.time_to_stand_s) != 0 ||
        parse_double_arg(argv[3], &in.t_ref_s) != 0 ||
        parse_double_arg(argv[4], &in.peak_trunk_flexion_deg) != 0 ||
        parse_double_arg(argv[5], &in.sway_rms) != 0 ||
        parse_double_arg(argv[6], &in.arms_use_level) != 0 ||
        parse_double_arg(argv[7], &in.comfort_rating) != 0 ||
        parse_double_arg(argv[8], &in.pain_rating) != 0 ||
        parse_int_arg(argv[9], &stab_flag) != 0) {
        fprintf(stderr, "Error: invalid numeric argument for sts\n");
        return 1;
    }
    phase = zoe_parse_rehab_phase(argv[10]);
    if (phase < 0) {
        fprintf(stderr, "Error: invalid rehab_phase '%s'\n", argv[10]);
        return 1;
    }
    in.stability_flag = stab_flag;
    in.rehab_phase = phase;

    if (zoe_p_sts(&in, &out) != 0) {
        fprintf(stderr, "Error: zoe_p_sts failed\n");
        return 1;
    }

    printf(
        "p=%.15f p_raw=%.15f gate=%.15f byte=%u\n",
        out.p,
        out.p_raw,
        out.gate,
        (unsigned int)out.p8_byte
    );
    return 0;
}

static int cmd_free_gait(int argc, char **argv) {
    zoe_free_gait_input_t in;
    zoe_free_gait_result_t out;
    int stab_flag;
    int phase;

    if (argc != 12) {
        print_usage();
        return 1;
    }
    if (parse_double_arg(argv[2], &in.speed_m_s) != 0 ||
        parse_double_arg(argv[3], &in.target_speed_m_s) != 0 ||
        parse_double_arg(argv[4], &in.step_len_paretic_m) != 0 ||
        parse_double_arg(argv[5], &in.step_len_nonparetic_m) != 0 ||
        parse_double_arg(argv[6], &in.imu_stability_score) != 0 ||
        parse_double_arg(argv[7], &in.user_effort_proxy) != 0 ||
        parse_double_arg(argv[8], &in.comfort_rating) != 0 ||
        parse_double_arg(argv[9], &in.pain_rating) != 0 ||
        parse_int_arg(argv[10], &stab_flag) != 0) {
        fprintf(stderr, "Error: invalid numeric argument for free-gait\n");
        return 1;
    }
    phase = zoe_parse_rehab_phase(argv[11]);
    if (phase < 0) {
        fprintf(stderr, "Error: invalid rehab_phase '%s'\n", argv[11]);
        return 1;
    }
    in.stability_flag = stab_flag;
    in.rehab_phase = phase;

    if (zoe_p_free_gait(&in, &out) != 0) {
        fprintf(stderr, "Error: zoe_p_free_gait failed\n");
        return 1;
    }

    printf(
        "p=%.15f p_raw=%.15f gate=%.15f byte=%u\n",
        out.p,
        out.p_raw,
        out.gate,
        (unsigned int)out.p8_byte
    );
    return 0;
}

static int cmd_micro(int argc, char **argv) {
    int level;
    double p_val;
    uint8_t byte_val;

    if (argc != 3 || parse_int_arg(argv[2], &level) != 0) {
        print_usage();
        return 1;
    }
    p_val = zoe_score_micro_level(level);
    if (p_val < 0.0) {
        fprintf(stderr, "Error: invalid micro level %d (expected 0, 1, or 2)\n", level);
        return 1;
    }
    byte_val = zoe_quantize_p(p_val);
    printf("p=%.15f byte=%u\n", p_val, (unsigned int)byte_val);
    return 0;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        print_usage();
        return 1;
    }
    if (strcmp(argv[1], "encode-small") == 0) {
        return cmd_encode_small(argc, argv);
    }
    if (strcmp(argv[1], "encode-p8af") == 0) {
        return cmd_encode_p8af(argc, argv);
    }
    if (strcmp(argv[1], "inspect") == 0) {
        return cmd_inspect(argc, argv);
    }
    if (strcmp(argv[1], "export-seq") == 0) {
        return cmd_export_seq(argc, argv);
    }
    if (strcmp(argv[1], "sts") == 0) {
        return cmd_sts(argc, argv);
    }
    if (strcmp(argv[1], "free-gait") == 0) {
        return cmd_free_gait(argc, argv);
    }
    if (strcmp(argv[1], "micro") == 0) {
        return cmd_micro(argc, argv);
    }

    fprintf(stderr, "Error: unknown subcommand '%s'\n", argv[1]);
    print_usage();
    return 1;
}
