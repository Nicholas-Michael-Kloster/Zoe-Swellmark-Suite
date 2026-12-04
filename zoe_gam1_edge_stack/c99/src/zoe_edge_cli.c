/*
 * Zoe Swellmark GAM-1 Production Autonomy Edge Stack - C99 Standardized CLI
 * Zero-heap static-buffer CLI matching SPEC.md section 11.
 * Non-clinical computational research & instrumentation prototype.
 * advisory_only=true, clinical_action_authorized=false, actuator_command_issued=false
 */

#include "zoe_edge.h"

#include <errno.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define ZOE_CLI_MAX_VALUES 65536u
#define ZOE_CLI_MAX_SESSIONS 4096u
#define ZOE_CLI_MAX_LINE 131072u
#define ZOE_CLI_MAX_TOKENS 64u

static double g_values[ZOE_CLI_MAX_VALUES];
static bool g_valids[ZOE_CLI_MAX_VALUES];
static ZoeSessionSummary g_sessions[ZOE_CLI_MAX_SESSIONS];
static char g_line[ZOE_CLI_MAX_LINE];

static double norm_zero(double x) {
    return (x == 0.0) ? 0.0 : x;
}

typedef struct {
    const char *key;
    const char *val;
} ZoeKV;

static bool parse_double_str(const char *s, double *out) {
    if (s == NULL || *s == '\0') {
        return false;
    }
    char *endptr = NULL;
    errno = 0;
    double v = strtod(s, &endptr);
    if (endptr == s || *endptr != '\0') {
        return false;
    }
    /* Note: NaN / Inf are allowed here so scorers trigger fail-safe invalid rule */
    (void)errno;
    *out = v;
    return true;
}

static bool parse_i32_str(const char *s, int32_t *out) {
    if (s == NULL || *s == '\0') {
        return false;
    }
    char *endptr = NULL;
    errno = 0;
    long v = strtol(s, &endptr, 10);
    if (errno != 0 || endptr == s || *endptr != '\0' || v < INT32_MIN || v > INT32_MAX) {
        return false;
    }
    *out = (int32_t)v;
    return true;
}

static bool parse_u32_str(const char *s, uint32_t *out) {
    if (s == NULL || *s == '\0' || *s == '-') {
        return false;
    }
    char *endptr = NULL;
    errno = 0;
    unsigned long v = strtoul(s, &endptr, 10);
    if (errno != 0 || endptr == s || *endptr != '\0' || v > UINT32_MAX) {
        return false;
    }
    *out = (uint32_t)v;
    return true;
}

static bool parse_bool_str(const char *s, bool *out) {
    int32_t v = 0;
    if (parse_i32_str(s, &v)) {
        if (v == 0) {
            *out = false;
            return true;
        }
        if (v == 1) {
            *out = true;
            return true;
        }
    }
    if (strcmp(s, "true") == 0) {
        *out = true;
        return true;
    }
    if (strcmp(s, "false") == 0) {
        *out = false;
        return true;
    }
    return false;
}

static const char *kv_find(const ZoeKV *kvs, size_t n_kvs, const char *key) {
    for (size_t i = 0u; i < n_kvs; i++) {
        if (strcmp(kvs[i].key, key) == 0) {
            return kvs[i].val;
        }
    }
    return NULL;
}

static bool kv_double(const ZoeKV *kvs, size_t n_kvs, const char *key, double *out) {
    return parse_double_str(kv_find(kvs, n_kvs, key), out);
}

static bool kv_i32(const ZoeKV *kvs, size_t n_kvs, const char *key, int32_t *out) {
    return parse_i32_str(kv_find(kvs, n_kvs, key), out);
}

static bool kv_u32(const ZoeKV *kvs, size_t n_kvs, const char *key, uint32_t *out) {
    return parse_u32_str(kv_find(kvs, n_kvs, key), out);
}

static bool kv_u8(const ZoeKV *kvs, size_t n_kvs, const char *key, uint8_t *out) {
    uint32_t v = 0u;
    if (!kv_u32(kvs, n_kvs, key, &v) || v > 255u) {
        return false;
    }
    *out = (uint8_t)v;
    return true;
}

static bool kv_bool(const ZoeKV *kvs, size_t n_kvs, const char *key, bool *out) {
    return parse_bool_str(kv_find(kvs, n_kvs, key), out);
}

static bool handle_eval_line(char *line) {
    char *p = line;
    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') {
        p++;
    }
    size_t len = strlen(p);
    while (len > 0u && (p[len - 1u] == ' ' || p[len - 1u] == '\t' ||
                        p[len - 1u] == '\r' || p[len - 1u] == '\n')) {
        p[--len] = '\0';
    }
    if (*p == '\0' || *p == '#') {
        return true;
    }

    char *cmd = p;
    while (*p != '\0' && *p != ' ' && *p != '\t') {
        p++;
    }
    if (*p != '\0') {
        *p++ = '\0';
    }

    ZoeKV kvs[ZOE_CLI_MAX_TOKENS];
    size_t n_kvs = 0u;
    while (*p != '\0') {
        while (*p == ' ' || *p == '\t') {
            p++;
        }
        if (*p == '\0') {
            break;
        }
        char *tok = p;
        while (*p != '\0' && *p != ' ' && *p != '\t') {
            p++;
        }
        if (*p != '\0') {
            *p++ = '\0';
        }
        char *eq = strchr(tok, '=');
        if (eq == NULL || n_kvs >= ZOE_CLI_MAX_TOKENS) {
            return false;
        }
        *eq = '\0';
        kvs[n_kvs].key = tok;
        kvs[n_kvs].val = eq + 1;
        n_kvs++;
    }

    if (strcmp(cmd, "score_knee") == 0) {
        ZoeKneeGaitEpisode ep;
        memset(&ep, 0, sizeof(ep));
        if (!kv_double(kvs, n_kvs, "stance", &ep.stance_stability) ||
            !kv_double(kvs, n_kvs, "flex", &ep.swing_flexion_score) ||
            !kv_double(kvs, n_kvs, "share", &ep.user_torque_share) ||
            !kv_double(kvs, n_kvs, "m_star", &ep.m_star) ||
            !kv_double(kvs, n_kvs, "sym", &ep.symmetry) ||
            !kv_double(kvs, n_kvs, "comfort", &ep.comfort) ||
            !kv_double(kvs, n_kvs, "torque", &ep.max_assist_torque) ||
            !kv_double(kvs, n_kvs, "pain", &ep.pain) ||
            !kv_bool(kvs, n_kvs, "stumble", &ep.stumble_event) ||
            !kv_bool(kvs, n_kvs, "overload", &ep.overload_event) ||
            !kv_bool(kvs, n_kvs, "valid", &ep.valid_sensors) ||
            !kv_u8(kvs, n_kvs, "phase", &ep.rehab_phase)) {
            return false;
        }
        ZoeEpisodeScoreResult r = zoe_score_knee_gait(&ep);
        printf("valid=%d p=%.15g linear_p=%.15g gate=%.15g instability=%d status=%s\n",
               r.valid ? 1 : 0, norm_zero(r.p), norm_zero(r.linear_p), norm_zero(r.gate),
               r.instability_event ? 1 : 0, r.valid ? "ok" : "data_incomplete");
        return true;
    }

    if (strcmp(cmd, "score_ankle") == 0) {
        ZoeAnkleGaitEpisode ep;
        memset(&ep, 0, sizeof(ep));
        if (!kv_double(kvs, n_kvs, "clear", &ep.toe_clearance_score) ||
            !kv_double(kvs, n_kvs, "push", &ep.pushoff_timing_score) ||
            !kv_double(kvs, n_kvs, "share", &ep.user_torque_share) ||
            !kv_double(kvs, n_kvs, "m_star", &ep.m_star) ||
            !kv_double(kvs, n_kvs, "load", &ep.joint_load_norm) ||
            !kv_double(kvs, n_kvs, "comfort", &ep.comfort) ||
            !kv_double(kvs, n_kvs, "pain", &ep.pain) ||
            !kv_bool(kvs, n_kvs, "dropfoot", &ep.drop_foot_catch) ||
            !kv_bool(kvs, n_kvs, "overload", &ep.overload_event) ||
            !kv_bool(kvs, n_kvs, "valid", &ep.valid_sensors) ||
            !kv_u8(kvs, n_kvs, "phase", &ep.rehab_phase)) {
            return false;
        }
        ZoeEpisodeScoreResult r = zoe_score_ankle_gait(&ep);
        printf("valid=%d p=%.15g linear_p=%.15g gate=%.15g instability=%d status=%s\n",
               r.valid ? 1 : 0, norm_zero(r.p), norm_zero(r.linear_p), norm_zero(r.gate),
               r.instability_event ? 1 : 0, r.valid ? "ok" : "data_incomplete");
        return true;
    }

    if (strcmp(cmd, "score_arm") == 0) {
        ZoeArmReachEpisode ep;
        memset(&ep, 0, sizeof(ep));
        if (!kv_bool(kvs, n_kvs, "succ", &ep.task_success) ||
            !kv_double(kvs, n_kvs, "err", &ep.endpoint_error_cm) ||
            !kv_double(kvs, n_kvs, "smooth", &ep.smoothness) ||
            !kv_double(kvs, n_kvs, "share", &ep.user_force_share) ||
            !kv_double(kvs, n_kvs, "m_star", &ep.m_star) ||
            !kv_double(kvs, n_kvs, "comp", &ep.compensation) ||
            !kv_double(kvs, n_kvs, "torque", &ep.max_assist_torque) ||
            !kv_double(kvs, n_kvs, "comfort", &ep.comfort) ||
            !kv_double(kvs, n_kvs, "pain", &ep.pain) ||
            !kv_bool(kvs, n_kvs, "gate_en", &ep.safety_gate_enabled) ||
            !kv_bool(kvs, n_kvs, "abort", &ep.abort_event) ||
            !kv_bool(kvs, n_kvs, "valid", &ep.valid_sensors) ||
            !kv_u8(kvs, n_kvs, "phase", &ep.rehab_phase)) {
            return false;
        }
        ZoeEpisodeScoreResult r = zoe_score_arm_reach(&ep);
        printf("valid=%d p=%.15g linear_p=%.15g gate=%.15g instability=%d status=%s\n",
               r.valid ? 1 : 0, norm_zero(r.p), norm_zero(r.linear_p), norm_zero(r.gate),
               r.instability_event ? 1 : 0, r.valid ? "ok" : "data_incomplete");
        return true;
    }

    if (strcmp(cmd, "score_wc") == 0) {
        ZoeWheelchairEpisode ep;
        memset(&ep, 0, sizeof(ep));
        if (!kv_double(kvs, n_kvs, "dist", &ep.distance_m) ||
            !kv_double(kvs, n_kvs, "dur", &ep.duration_s) ||
            !kv_i32(kvs, n_kvs, "stops", &ep.n_stops) ||
            !kv_i32(kvs, n_kvs, "jerks", &ep.n_jerky_events) ||
            !kv_i32(kvs, n_kvs, "coll", &ep.collisions) ||
            !kv_i32(kvs, n_kvs, "near", &ep.near_collisions) ||
            !kv_i32(kvs, n_kvs, "interv", &ep.therapist_interventions) ||
            !kv_i32(kvs, n_kvs, "avoid", &ep.avoidance_triggers) ||
            !kv_bool(kvs, n_kvs, "succ", &ep.task_success) ||
            !kv_double(kvs, n_kvs, "path", &ep.path_deviation_m) ||
            !kv_double(kvs, n_kvs, "comfort", &ep.comfort) ||
            !kv_double(kvs, n_kvs, "anx", &ep.anxiety) ||
            !kv_double(kvs, n_kvs, "fat", &ep.fatigue) ||
            !kv_bool(kvs, n_kvs, "valid", &ep.valid_sensors) ||
            !kv_u8(kvs, n_kvs, "phase", &ep.rehab_phase)) {
            return false;
        }
        ZoeWheelchairScoreResult r = zoe_score_wc_drive(&ep);
        printf("valid=%d p=%.15g linear_p=%.15g safety_score=%.15g gate=%.15g instability=%d status=%s\n",
               r.valid ? 1 : 0, norm_zero(r.p), norm_zero(r.linear_p), norm_zero(r.safety_score),
               norm_zero(r.gate), r.instability_event ? 1 : 0, r.valid ? "ok" : "data_incomplete");
        return true;
    }

    if (strcmp(cmd, "score_coupled") == 0) {
        ZoeCoupledADLEpisode ep;
        memset(&ep, 0, sizeof(ep));
        if (!kv_double(kvs, n_kvs, "pk", &ep.p_knee) ||
            !kv_bool(kvs, n_kvs, "vk", &ep.valid_knee) ||
            !kv_double(kvs, n_kvs, "pa", &ep.p_ankle) ||
            !kv_bool(kvs, n_kvs, "va", &ep.valid_ankle) ||
            !kv_double(kvs, n_kvs, "parm", &ep.p_arm) ||
            !kv_bool(kvs, n_kvs, "varm", &ep.valid_arm) ||
            !kv_double(kvs, n_kvs, "lam", &ep.lambda) ||
            !kv_bool(kvs, n_kvs, "valid", &ep.valid_sensors)) {
            return false;
        }
        ZoeCoupledScoreResult r = zoe_score_coupled_adl(&ep);
        printf("valid=%d p=%.15g weakest=%u instability=%d status=%s\n",
               r.valid ? 1 : 0, norm_zero(r.p), (unsigned)r.weakest,
               r.instability_event ? 1 : 0, r.valid ? "ok" : "data_incomplete");
        return true;
    }

    if (strcmp(cmd, "kernel") == 0) {
        uint8_t phase = 0u;
        bool uniform = false;
        double tau = 0.0;
        if (!kv_u8(kvs, n_kvs, "phase", &phase) ||
            !kv_bool(kvs, n_kvs, "uniform", &uniform) ||
            !kv_double(kvs, n_kvs, "tau", &tau)) {
            return false;
        }
        double phi = zoe_kernel_phi(phase, uniform, tau);
        double phi_p = zoe_kernel_phi_prime(phase, uniform, tau);
        printf("phi=%.15g phi_prime=%.15g\n", norm_zero(phi), norm_zero(phi_p));
        return true;
    }

    if (strcmp(cmd, "summarize") == 0) {
        uint8_t phase = 0u;
        bool uniform = false;
        if (!kv_u8(kvs, n_kvs, "phase", &phase) ||
            !kv_bool(kvs, n_kvs, "uniform", &uniform)) {
            return false;
        }
        const char *items = kv_find(kvs, n_kvs, "items");
        uint32_t n_total = 0u;
        if (items != NULL && *items != '\0' && strcmp(items, "none") != 0) {
            /* Parse p:valid,... */
            char *cur = (char *)(uintptr_t)items;
            while (*cur != '\0') {
                char *comma = strchr(cur, ',');
                if (comma != NULL) {
                    *comma = '\0';
                }
                char *colon = strchr(cur, ':');
                if (colon == NULL || n_total >= ZOE_CLI_MAX_VALUES) {
                    return false;
                }
                *colon = '\0';
                double pv = 0.0;
                bool v = false;
                if (!parse_double_str(cur, &pv) || !parse_bool_str(colon + 1, &v)) {
                    return false;
                }
                if (v && (!isfinite(pv) || pv < 0.0 || pv > 1.0)) {
                    v = false;
                }
                g_values[n_total] = pv;
                g_valids[n_total] = v;
                n_total++;
                if (comma == NULL) {
                    break;
                }
                cur = comma + 1;
            }
        }
        ZoeSliceSummary s = zoe_summarize_slice(g_values, g_valids, n_total, phase, uniform);
        printf("n_total=%u n_valid=%u incomplete=%u valid_coverage=%.15g "
               "mean_p=%.15g k_phi=%.15g a50=%.15g a70=%.15g a85=%.15g data_incomplete=%d\n",
               (unsigned)s.n_total,
               (unsigned)s.n_valid,
               (unsigned)s.incomplete_count,
               norm_zero(s.valid_coverage),
               norm_zero(s.mean_p),
               norm_zero(s.k_phi),
               norm_zero(s.a50),
               norm_zero(s.a70),
               norm_zero(s.a85),
               s.data_incomplete ? 1 : 0);
        return true;
    }

    if (strcmp(cmd, "ring_run") == 0) {
        uint8_t modality = 0u;
        if (!kv_u8(kvs, n_kvs, "modality", &modality)) {
            return false;
        }
        ZoeRingBuffer rb;
        zoe_ring_init(&rb, modality);
        const char *items = kv_find(kvs, n_kvs, "items");
        if (items != NULL && *items != '\0' && strcmp(items, "none") != 0) {
            char *cur = (char *)(uintptr_t)items;
            while (*cur != '\0') {
                char *comma = strchr(cur, ',');
                if (comma != NULL) {
                    *comma = '\0';
                }
                char *c1 = strchr(cur, ':');
                if (c1 == NULL) {
                    return false;
                }
                *c1 = '\0';
                char *c2 = strchr(c1 + 1, ':');
                if (c2 == NULL) {
                    return false;
                }
                *c2 = '\0';
                double pv = 0.0;
                bool inst = false;
                bool v = false;
                if (!parse_double_str(cur, &pv) ||
                    !parse_bool_str(c1 + 1, &inst) ||
                    !parse_bool_str(c2 + 1, &v)) {
                    return false;
                }
                if (v && (!isfinite(pv) || pv < 0.0 || pv > 1.0)) {
                    v = false;
                }
                zoe_ring_push(&rb, pv, inst, v);
                if (comma == NULL) {
                    break;
                }
                cur = comma + 1;
            }
        }
        ZoeRingStatus st = zoe_ring_status(&rb);
        printf("n_valid=%u incomplete=%u warmed_up=%d a50=%.15g a70=%.15g a85=%.15g "
               "inst10=%u safety=%u quality=%u progression=%u "
               "advisory_only=%d clinical_action_authorized=%d\n",
               (unsigned)st.n_valid,
               (unsigned)st.incomplete_count,
               st.warmed_up ? 1 : 0,
               norm_zero(st.a50_w),
               norm_zero(st.a70_w),
               norm_zero(st.a85_w),
               (unsigned)st.instability_last_10,
               (unsigned)st.safety,
               (unsigned)st.quality,
               (unsigned)st.progression,
               ZOE_ADVISORY_ONLY,
               ZOE_CLINICAL_ACTION_AUTHORIZED);
        return true;
    }

    if (strcmp(cmd, "rules") == 0) {
        uint8_t modality = 0u;
        uint32_t days_no_instab = 0u;
        if (!kv_u8(kvs, n_kvs, "modality", &modality) ||
            !kv_u32(kvs, n_kvs, "days_no_instab", &days_no_instab)) {
            return false;
        }
        const char *sess_str = kv_find(kvs, n_kvs, "sessions");
        uint32_t n_sess = 0u;
        if (sess_str != NULL && *sess_str != '\0' && strcmp(sess_str, "none") != 0) {
            char *cur = (char *)(uintptr_t)sess_str;
            while (*cur != '\0') {
                char *semi = strchr(cur, ';');
                if (semi != NULL) {
                    *semi = '\0';
                }
                if (n_sess >= ZOE_CLI_MAX_SESSIONS) {
                    return false;
                }
                /* phase:n_valid:a50:a70:a85:pain:aborts:instab */
                char *fields[8];
                char *fp = cur;
                for (int i = 0; i < 8; i++) {
                    fields[i] = fp;
                    if (i < 7) {
                        char *col = strchr(fp, ':');
                        if (col == NULL) {
                            return false;
                        }
                        *col = '\0';
                        fp = col + 1;
                    } else if (strchr(fp, ':') != NULL) {
                        return false;
                    }
                }
                ZoeSessionSummary s;
                memset(&s, 0, sizeof(s));
                s.p_type = modality;
                uint32_t phase_u = 0u;
                if (!parse_u32_str(fields[0], &phase_u) || phase_u > 255u ||
                    !parse_u32_str(fields[1], &s.n_valid) ||
                    !parse_double_str(fields[2], &s.a50) ||
                    !parse_double_str(fields[3], &s.a70) ||
                    !parse_double_str(fields[4], &s.a85) ||
                    !parse_double_str(fields[5], &s.mean_pain) ||
                    !parse_u32_str(fields[6], &s.aborts) ||
                    !parse_u32_str(fields[7], &s.instability_count)) {
                    return false;
                }
                s.rehab_phase = (uint8_t)phase_u;
                s.n_total = s.n_valid;
                g_sessions[n_sess++] = s;
                if (semi == NULL) {
                    break;
                }
                cur = semi + 1;
            }
        }
        ZoeRuleEngineResult r = zoe_eval_rules(modality, days_no_instab, g_sessions, n_sess);
        printf("S1=%d S2=%d Q1=%d Q2=%d P1=%d P2=%d P3=%d gate_passed=%d "
               "advisory_only=%d clinical_action_authorized=%d\n",
               r.s1 ? 1 : 0,
               r.s2 ? 1 : 0,
               r.q1 ? 1 : 0,
               r.q2 ? 1 : 0,
               r.p1 ? 1 : 0,
               r.p2 ? 1 : 0,
               r.p3 ? 1 : 0,
               r.conjunctive_gate_passed ? 1 : 0,
               ZOE_ADVISORY_ONLY,
               ZOE_CLINICAL_ACTION_AUTHORIZED);
        return true;
    }

    return false;
}

static int cmd_eval(void) {
    while (fgets(g_line, (int)sizeof(g_line), stdin) != NULL) {
        size_t len = strlen(g_line);
        if (len == sizeof(g_line) - 1u && g_line[len - 1u] != '\n') {
            fprintf(stderr, "eval input line exceeds limit\n");
            return 2;
        }
        if (!handle_eval_line(g_line)) {
            fprintf(stderr, "eval invalid command or arguments\n");
            return 2;
        }
        fflush(stdout);
    }
    return 0;
}

static int cmd_write_pbin(int argc, char **argv) {
    if (argc != 8) {
        fprintf(stderr, "Usage: zoe_edge_cli write-pbin <path> <p_type> <phase> <patient_id> <session_id> <comma_p_values>\n");
        return 1;
    }
    const char *path = argv[2];
    uint32_t pt = 0u, ph = 0u;
    if (!parse_u32_str(argv[3], &pt) || pt > 4u ||
        !parse_u32_str(argv[4], &ph) || ph > 3u) {
        fprintf(stderr, "Invalid p_type or phase\n");
        return 2;
    }
    if (strlen(argv[5]) > ZOE_MAX_ID_LEN || strlen(argv[6]) > ZOE_MAX_ID_LEN) {
        fprintf(stderr, "ID exceeds 32 bytes\n");
        return 2;
    }

    ZoePHeader hdr;
    memset(&hdr, 0, sizeof(hdr));
    hdr.p_type = (uint8_t)pt;
    hdr.rehab_phase = (uint8_t)ph;
    snprintf(hdr.patient_id, sizeof(hdr.patient_id), "%s", argv[5]);
    snprintf(hdr.session_id, sizeof(hdr.session_id), "%s", argv[6]);

    uint32_t n = 0u;
    const char *vals_arg = argv[7];
    if (*vals_arg != '\0' && strcmp(vals_arg, "none") != 0) {
        /* Copy safely into g_line to tokenize */
        if (strlen(vals_arg) >= sizeof(g_line)) {
            fprintf(stderr, "Values argument too long\n");
            return 2;
        }
        strcpy(g_line, vals_arg);
        char *cur = g_line;
        while (*cur != '\0') {
            char *comma = strchr(cur, ',');
            if (comma != NULL) {
                *comma = '\0';
            }
            if (n >= ZOE_CLI_MAX_VALUES) {
                fprintf(stderr, "Too many values\n");
                return 2;
            }
            double dv = 0.0;
            if (!parse_double_str(cur, &dv) || !isfinite(dv) || dv < 0.0 || dv > 1.0) {
                fprintf(stderr, "Invalid p value: %s\n", cur);
                return 2;
            }
            g_values[n++] = dv;
            if (comma == NULL) {
                break;
            }
            cur = comma + 1;
        }
    }
    hdr.n_values = n;
    if (!zoe_pbin_write(path, &hdr, g_values, n)) {
        fprintf(stderr, "Failed to write .pbin: %s\n", path);
        return 2;
    }
    return 0;
}

static int cmd_read_pbin(int argc, char **argv) {
    if (argc != 3) {
        fprintf(stderr, "Usage: zoe_edge_cli read-pbin <path>\n");
        return 1;
    }
    ZoePHeader hdr;
    uint32_t n = 0u;
    if (!zoe_pbin_read(argv[2], &hdr, g_values, ZOE_CLI_MAX_VALUES, &n)) {
        fprintf(stderr, "Failed to read .pbin: %s\n", argv[2]);
        return 2;
    }
    printf("p_type=%u phase=%u n=%u patient_id=%s session_id=%s values=",
           (unsigned)hdr.p_type,
           (unsigned)hdr.rehab_phase,
           (unsigned)n,
           hdr.patient_id,
           hdr.session_id);
    for (uint32_t i = 0u; i < n; i++) {
        if (i > 0u) {
            putchar(',');
        }
        printf("%.9g", norm_zero(g_values[i]));
    }
    putchar('\n');
    return 0;
}

static int cmd_p_to_pbin(int argc, char **argv) {
    if (argc != 4) {
        fprintf(stderr, "Usage: zoe_edge_cli p-to-pbin <in.p> <out.pbin>\n");
        return 1;
    }
    ZoePHeader hdr;
    uint32_t n = 0u;
    if (!zoe_p_read(argv[2], &hdr, g_values, ZOE_CLI_MAX_VALUES, &n)) {
        fprintf(stderr, "Failed to read .p: %s\n", argv[2]);
        return 2;
    }
    if (!zoe_pbin_write(argv[3], &hdr, g_values, n)) {
        fprintf(stderr, "Failed to write .pbin: %s\n", argv[3]);
        return 2;
    }
    return 0;
}

static int cmd_pbin_to_p(int argc, char **argv) {
    if (argc != 4) {
        fprintf(stderr, "Usage: zoe_edge_cli pbin-to-p <in.pbin> <out.p>\n");
        return 1;
    }
    ZoePHeader hdr;
    uint32_t n = 0u;
    if (!zoe_pbin_read(argv[2], &hdr, g_values, ZOE_CLI_MAX_VALUES, &n)) {
        fprintf(stderr, "Failed to read .pbin: %s\n", argv[2]);
        return 2;
    }
    if (!zoe_p_write(argv[3], &hdr, g_values, n)) {
        fprintf(stderr, "Failed to write .p: %s\n", argv[3]);
        return 2;
    }
    return 0;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "Usage: zoe_edge_cli <eval|write-pbin|read-pbin|p-to-pbin|pbin-to-p> ...\n");
        return 1;
    }
    if (strcmp(argv[1], "eval") == 0) {
        return cmd_eval();
    }
    if (strcmp(argv[1], "write-pbin") == 0) {
        return cmd_write_pbin(argc, argv);
    }
    if (strcmp(argv[1], "read-pbin") == 0) {
        return cmd_read_pbin(argc, argv);
    }
    if (strcmp(argv[1], "p-to-pbin") == 0) {
        return cmd_p_to_pbin(argc, argv);
    }
    if (strcmp(argv[1], "pbin-to-p") == 0) {
        return cmd_pbin_to_p(argc, argv);
    }
    fprintf(stderr, "Unknown subcommand: %s\n", argv[1]);
    return 1;
}
