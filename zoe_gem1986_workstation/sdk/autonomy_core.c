/*
 * autonomy_core.c
 * Deterministic C99 implementation of Whole-Body Exoskeleton Autonomy,
 * Cartridge .P / JSON serialization, Sliding-Window Advisory Alerts, and
 * CP/M + DRI GEM compatible console reporting.
 * Non-clinical computational biomechanics research prototype (advisory_only=true).
 */

#include "autonomy_core.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const double KNEE_WEIGHTS_EARLY[6]  = {0.15, 0.10, 0.20, 0.10, 0.20, 0.25};
static const double KNEE_WEIGHTS_MIDDLE[6] = {0.18, 0.10, 0.15, 0.15, 0.17, 0.25};
static const double KNEE_WEIGHTS_LATE[6]   = {0.20, 0.10, 0.10, 0.20, 0.15, 0.25};

static const double ANKLE_WEIGHTS_EARLY[6] = {0.25, 0.15, 0.15, 0.10, 0.15, 0.20};
static const double ANKLE_WEIGHTS_LATE[6]  = {0.22, 0.18, 0.10, 0.20, 0.18, 0.12};

static const double ARM_WEIGHTS_EARLY[6]   = {0.25, 0.15, 0.15, 0.15, 0.10, 0.20};
static const double ARM_WEIGHTS_MIDDLE[6]  = {0.28, 0.15, 0.18, 0.15, 0.10, 0.14};
static const double ARM_WEIGHTS_LATE[6]    = {0.30, 0.15, 0.20, 0.15, 0.10, 0.10};

static const double TASK_WEIGHTS[3]        = {0.50, 0.30, 0.20};

AutonomyConstitution autonomy_get_constitution(void) {
    AutonomyConstitution c;
    c.advisory_only = true;
    c.clinical_action_authorized = false;
    c.cure_claim = false;
    c.wet_lab_validation_required = true;
    c.sentience_claimed = false;
    c.zoe_clone_claimed = false;
    c.l5_agi_qualified = false;
    return c;
}

double clamp01(double x) {
    if (isnan(x) || x <= 0.0) return 0.0;
    if (x >= 1.0) return 1.0;
    return x;
}

int quantize_p8(double v) {
    return (int)floor(clamp01(v) * 255.0 + 0.5);
}

static double non_compensatory_pain_gate(double pain, bool aborted) {
    if (aborted) return 0.0;
    if (pain <= 0.60) return 1.0;
    return clamp01((1.0 - pain) / 0.40);
}

/* ---------------- 1. Knee Gait Cycle Scoring ---------------- */

AutonomyScore score_knee_gait_cycle(const KneeGaitCycle *c) {
    AutonomyScore out;
    out.n_components = 6;

    double v_target = (c->target_speed_m_s > 0.0) ? c->target_speed_m_s : c->speed_m_s;
    double perf = clamp01(exp(-fabs(c->speed_m_s - v_target) / 0.15));

    double denom = c->step_len_paretic_m + c->step_len_nonparetic_m;
    double sym = (denom > 1e-6) ? clamp01(1.0 - fabs(c->step_len_paretic_m - c->step_len_nonparetic_m) / denom) : 0.0;

    double overload = (c->peak_knee_moment_norm > 1.0) ? (c->peak_knee_moment_norm - 1.0) : 0.0;
    double load = clamp01(exp(-overload / 0.25));

    double e_star = (c->rehab_phase == REHAB_PHASE_LATE) ? 0.72 : 0.50;
    double effort = clamp01(exp(-fabs(clamp01(c->user_effort_proxy) - e_star) / 0.20));

    double pe = (c->phase_error < 0.0) ? 0.0 : c->phase_error;
    double assist_time = clamp01(exp(-pe / 0.10));

    double comfort = clamp01(c->comfort_rating);
    double pain = clamp01(c->pain_rating);
    double comfort_pain = clamp01(0.5 * comfort + 0.5 * (1.0 - pain));

    /* Exact normalized weights summing to 1.00 in every rehab phase */
    const double *w = (c->rehab_phase == REHAB_PHASE_EARLY)  ? KNEE_WEIGHTS_EARLY :
                      (c->rehab_phase == REHAB_PHASE_MIDDLE) ? KNEE_WEIGHTS_MIDDLE :
                                                               KNEE_WEIGHTS_LATE;

    double p_raw = w[0] * perf + w[1] * assist_time + w[2] * load +
                   w[3] * effort + w[4] * sym + w[5] * comfort_pain;

    double p = clamp01(p_raw) * non_compensatory_pain_gate(pain, c->aborted);
    if (c->stability_flag) {
        p *= 0.45;
    }

    out.value = p;
    out.components[0] = perf;
    out.components[1] = sym;
    out.components[2] = load;
    out.components[3] = effort;
    out.components[4] = assist_time;
    out.components[5] = comfort_pain;
    return out;
}

/* ---------------- 2. Ankle Gait Cycle Scoring ---------------- */

AutonomyScore score_ankle_gait_cycle(const AnkleGaitCycle *a) {
    AutonomyScore out;
    out.n_components = 6;

    /* Minimum toe clearance target >= 2.0 cm */
    double clearance_deficit = (a->mtc_cm < 2.0) ? (2.0 - a->mtc_cm) : 0.0;
    double toe_safety = clamp01(exp(-clearance_deficit / 1.2));

    double denom = a->step_len_paretic_m + a->step_len_nonparetic_m;
    double sym = (denom > 1e-6) ? clamp01(1.0 - fabs(a->step_len_paretic_m - a->step_len_nonparetic_m) / denom) : 0.0;

    double overload = (a->peak_ankle_moment_norm > 1.0) ? (a->peak_ankle_moment_norm - 1.0) : 0.0;
    double load = clamp01(exp(-overload / 0.25));

    double e_star = (a->rehab_phase == REHAB_PHASE_LATE) ? 0.70 : 0.48;
    double effort = clamp01(exp(-fabs(clamp01(a->user_effort_proxy) - e_star) / 0.22));

    double timing_err = 0.5 * (fabs(a->dorsi_phase_error) + fabs(a->planta_phase_error));
    double push_timing = clamp01(exp(-timing_err / 0.10));

    double pain = clamp01(a->pain_rating);
    double comfort_pain = clamp01(0.5 * clamp01(a->comfort_rating) + 0.5 * (1.0 - pain));

    const double *w = (a->rehab_phase == REHAB_PHASE_EARLY) ? ANKLE_WEIGHTS_EARLY : ANKLE_WEIGHTS_LATE;
    double p_raw = w[0] * toe_safety + w[1] * sym + w[2] * load +
                   w[3] * effort + w[4] * push_timing + w[5] * comfort_pain;

    double p = clamp01(p_raw) * non_compensatory_pain_gate(pain, a->aborted);
    if (a->stability_flag) p *= 0.45;

    out.value = p;
    out.components[0] = toe_safety;
    out.components[1] = sym;
    out.components[2] = load;
    out.components[3] = effort;
    out.components[4] = push_timing;
    out.components[5] = comfort_pain;
    return out;
}

/* ---------------- 3. Upper-Limb Reach Scoring ---------------- */

AutonomyScore score_arm_reach(const ArmReachEpisode *r) {
    AutonomyScore out;
    out.n_components = 6;

    double succ = r->task_success ? 1.0 : 0.0;
    double err_cm = (r->endpoint_error_cm < 0.0) ? 0.0 : r->endpoint_error_cm;
    double endpoint_acc = exp(-err_cm / 2.0);
    double task_score = clamp01(0.5 * succ + 0.5 * endpoint_acc);

    double smooth = clamp01(r->movement_smoothness);

    double m_star = (r->rehab_phase == REHAB_PHASE_LATE) ? 0.80 :
                    ((r->rehab_phase == REHAB_PHASE_MIDDLE) ? 0.65 : 0.50);
    double effort_bal = clamp01(exp(-fabs(clamp01(r->user_force_share) - m_star) / 0.22));

    double comp_ctrl = clamp01(1.0 - clamp01(r->compensation_score));

    double excess_t = (r->max_assist_torque_norm > 0.65) ? (r->max_assist_torque_norm - 0.65) : 0.0;
    double load_safe = clamp01(exp(-excess_t / 0.20));

    double pain = clamp01(r->pain_rating);
    double comfort_pain = clamp01(0.5 * clamp01(r->comfort_rating) + 0.5 * (1.0 - pain));

    const double *w = (r->rehab_phase == REHAB_PHASE_EARLY)  ? ARM_WEIGHTS_EARLY :
                      (r->rehab_phase == REHAB_PHASE_MIDDLE) ? ARM_WEIGHTS_MIDDLE :
                                                               ARM_WEIGHTS_LATE;
    double p_raw = w[0] * task_score + w[1] * smooth + w[2] * effort_bal +
                   w[3] * comp_ctrl + w[4] * load_safe + w[5] * comfort_pain;

    double p = clamp01(p_raw) * non_compensatory_pain_gate(pain, r->aborted);
    if (r->instability_flag) p *= 0.50;

    out.value = p;
    out.components[0] = task_score;
    out.components[1] = smooth;
    out.components[2] = effort_bal;
    out.components[3] = comp_ctrl;
    out.components[4] = load_safe;
    out.components[5] = comfort_pain;
    return out;
}

/* ---------------- 4. Coupled Multi-Joint Functional Task ---------------- */

AutonomyScore score_functional_task(const FunctionalTaskEpisode *t) {
    AutonomyScore out;
    out.n_components = 3;

    double active[3];
    int m = 0;
    if (t->knee_p_mean >= 0.0)  active[m++] = clamp01(t->knee_p_mean);
    if (t->ankle_p_mean >= 0.0) active[m++] = clamp01(t->ankle_p_mean);
    if (t->arm_p_mean >= 0.0)   active[m++] = clamp01(t->arm_p_mean);

    double seg_quality = 0.0;
    if (m > 0) {
        double min_v = active[0];
        double log_sum = 0.0;
        bool has_zero = false;
        for (int i = 0; i < m; ++i) {
            if (active[i] <= 1e-6) { has_zero = true; break; }
            if (active[i] < min_v) min_v = active[i];
            log_sum += log(active[i]);
        }
        if (!has_zero) {
            double geom = exp(log_sum / (double)m);
            seg_quality = pow(min_v, 0.45) * pow(geom, 0.55);
        }
    }

    double dur_factor = (t->task_duration_s > 30.0) ? exp(-(t->task_duration_s - 30.0) / 25.0) : 1.0;
    double task_result = (t->task_success ? 0.80 : 0.20) * dur_factor + 0.20 * dur_factor;
    task_result = clamp01(task_result);

    double pain = clamp01(t->pain_task);
    double comfort_fatigue = clamp01(0.5 * clamp01(t->comfort_task) + 0.3 * (1.0 - pain) + 0.2 * (1.0 - clamp01(t->fatigue_task)));

    double p = clamp01(TASK_WEIGHTS[0] * seg_quality + TASK_WEIGHTS[1] * task_result + TASK_WEIGHTS[2] * comfort_fatigue);
    p *= non_compensatory_pain_gate(pain, t->aborted);
    if (t->major_instability) p *= 0.35;

    out.value = p;
    out.components[0] = seg_quality;
    out.components[1] = task_result;
    out.components[2] = comfort_fatigue;
    return out;
}

/* ---------------- 5. A_tau(p) & Normalized K_phi(p) ---------------- */

void compute_A_tau(const double *p_values, int n, const double *taus, int m, ATauEntry *out_entries) {
    if (!taus || m <= 0 || !out_entries) return;
    for (int j = 0; j < m; ++j) {
        int cnt = 0;
        double tau = taus[j];
        if (p_values && n > 0) {
            for (int i = 0; i < n; ++i) {
                if (p_values[i] > tau) cnt++;
            }
        }
        out_entries[j].tau = tau;
        out_entries[j].count = cnt;
        out_entries[j].fraction = (p_values && n > 0) ? ((double)cnt / (double)n) : 0.0;
    }
}

double phi_uniform(double u) {
    return clamp01(u);
}

double phi_rehab_early(double u) {
    double x = clamp01(u);
    const double center = 0.68, steep = 6.5, floor_w = 0.25;
    double s0 = 1.0 / (1.0 + exp(steep * center));
    double s1 = 1.0 / (1.0 + exp(-steep * (1.0 - center)));
    double sx = 1.0 / (1.0 + exp(-steep * (x - center)));
    return floor_w * x + (1.0 - floor_w) * ((sx - s0) / (s1 - s0));
}

double phi_rehab_late(double u) {
    double x = clamp01(u);
    const double tau0 = 0.55, power = 2.6, floor_w = 0.20;
    double high = (x > tau0) ? pow((x - tau0) / (1.0 - tau0), power) : 0.0;
    return floor_w * x + (1.0 - floor_w) * high;
}

double compute_K_phi_exact(const double *p_values, int n, double (*phi_fn)(double)) {
    if (!p_values || n <= 0 || !phi_fn) return 0.0;
    double acc = 0.0;
    for (int i = 0; i < n; ++i) {
        acc += phi_fn(clamp01(p_values[i]));
    }
    return acc / (double)n;
}

double compute_K_uniform_21pt(const double *p_values, int n) {
    if (!p_values || n <= 0) return 0.0;
    double taus[20];
    ATauEntry entries[20];
    for (int k = 0; k < 20; ++k) {
        taus[k] = 0.05 * (double)k;
    }
    compute_A_tau(p_values, n, taus, 20, entries);
    double acc = 0.0;
    for (int k = 0; k < 20; ++k) {
        acc += entries[k].fraction;
    }
    return 0.05 * acc;
}

/* ---------------- 6. Live O(1) Sliding-Window Monitor (S1, Q1, P1) ---------------- */

void window_init(SlidingWindowMonitor *w, int capacity) {
    if (capacity < 2) capacity = 2;
    if (capacity > AUTONOMY_WINDOW_MAX) capacity = AUTONOMY_WINDOW_MAX;
    memset(w, 0, sizeof(*w));
    w->capacity = capacity;
}

LiveAlert window_push(SlidingWindowMonitor *w, double p, bool instability, RehabPhase phase) {
    LiveAlert alert;
    alert.severity = ALERT_NONE;
    alert.rule_id = "OK";
    alert.message[0] = '\0';
    alert.gem_alert[0] = '\0';

    double pc = clamp01(p);
    if (w->count == w->capacity) {
        double old_p = w->buf[w->head];
        bool old_inst = w->instability_buf[w->head];
        if (old_p > 0.50) w->count_above_050--;
        if (old_p > 0.70) w->count_above_070--;
        if (old_p > 0.85) w->count_above_085--;
        if (old_inst)     w->instability_count--;
    } else {
        w->count++;
    }

    w->buf[w->head] = pc;
    w->instability_buf[w->head] = instability;
    w->head = (w->head + 1) % w->capacity;

    if (pc > 0.50) w->count_above_050++;
    if (pc > 0.70) w->count_above_070++;
    if (pc > 0.85) w->count_above_085++;
    if (instability) w->instability_count++;

    if (w->count < (w->capacity / 2)) {
        return alert;
    }

    double a050 = (double)w->count_above_050 / (double)w->count;
    double a070 = (double)w->count_above_070 / (double)w->count;
    double a085 = (double)w->count_above_085 / (double)w->count;

    /* Rule S1: Acute Safety Drop (GEM STOP icon = 3) */
    if (w->instability_count >= 2 || instability || a050 < 0.40) {
        alert.severity = ALERT_SAFETY;
        alert.rule_id = "S1";
        snprintf(alert.message, sizeof(alert.message),
                 "S1 SAFETY: Window A_0.50=%.0f%% (instab=%d). Pause, check pain/fit, increase assist.",
                 a050 * 100.0, w->instability_count);
        snprintf(alert.gem_alert, sizeof(alert.gem_alert),
                 "[3][S1 ACUTE SAFETY DROP|Window A_0.50 = %.0f%% (Instab: %d)|Pause device & check brace/pain.][ PAUSE | +ASSIST ]",
                 a050 * 100.0, w->instability_count);
        return alert;
    }

    /* Rule Q1: Low Mid-Bar Coverage in Early Phase (GEM WAIT icon = 2) */
    if (phase == REHAB_PHASE_EARLY && a070 < 0.30) {
        alert.severity = ALERT_QUALITY;
        alert.rule_id = "Q1";
        snprintf(alert.message, sizeof(alert.message),
                 "Q1 QUALITY: Early window A_0.70=%.0f%% (<30%%). Consider +assist or slower target.",
                 a070 * 100.0);
        snprintf(alert.gem_alert, sizeof(alert.gem_alert),
                 "[2][Q1 QUALITY OPTIMIZATION|Window A_0.70 = %.0f%% (<30%%)|Increase assist or lower speed.][ ADJUST | HOLD ]",
                 a070 * 100.0);
        return alert;
    }

    /* Rule P1: High Mastery Window Push (GEM NOTE icon = 1) */
    if (phase == REHAB_PHASE_LATE && a070 > 0.80 && a085 > 0.50) {
        alert.severity = ALERT_PROGRESSION;
        alert.rule_id = "P1";
        snprintf(alert.message, sizeof(alert.message),
                 "P1 PROGRESSION: Window A_0.70=%.0f%%, A_0.85=%.0f%%. Ready for modest challenge push.",
                 a070 * 100.0, a085 * 100.0);
        snprintf(alert.gem_alert, sizeof(alert.gem_alert),
                 "[1][P1 MASTERY PROGRESSION|A_0.70 = %.0f%%  A_0.85 = %.0f%%|Ready to trial -assist or ADL.][ ADVANCE | KEEP ]",
                 a070 * 100.0, a085 * 100.0);
        return alert;
    }

    return alert;
}

/* ---------------- 7. CP/M & GEM Cartridge .P File I/O & TTY Console ---------------- */

int write_cartridge_p_file(const char *filepath, const char *patient_id, const char *session_id,
                           const char *p_type, RehabPhase phase, const double *p_values, int n) {
    if (!filepath || n < 0 || (n > 0 && !p_values)) return -1;
    FILE *fp = fopen(filepath, "w");
    if (!fp) return -1;
    const char *ph_str = (phase == REHAB_PHASE_LATE) ? "late" : ((phase == REHAB_PHASE_MIDDLE) ? "middle" : "early");
    fprintf(fp, "# Patient: %s\n", patient_id ? patient_id : "UNKNOWN");
    fprintf(fp, "# Session: %s\n", session_id ? session_id : "UNKNOWN");
    fprintf(fp, "# p_type: %s\n", p_type ? p_type : "unknown");
    fprintf(fp, "# phase: %s\n", ph_str);
    fprintf(fp, "# N: %d\n\n", n);
    for (int i = 0; i < n; ++i) {
        fprintf(fp, "%.4f\n", clamp01(p_values[i]));
    }
    fclose(fp);
    return 0;
}

int read_cartridge_p_file(const char *filepath, char *patient_id_out, char *session_id_out,
                          char *p_type_out, RehabPhase *phase_out, double *p_out, int max_n) {
    if (!filepath || !p_out || max_n <= 0) return -1;
    FILE *fp = fopen(filepath, "r");
    if (!fp) return -1;
    char line[128];
    int count = 0;
    if (phase_out) *phase_out = REHAB_PHASE_EARLY;

    while (fgets(line, sizeof(line), fp)) {
        if (strchr(line, '\n') == NULL && !feof(fp)) {
            int ch;
            while ((ch = fgetc(fp)) != '\n' && ch != EOF) {
            }
        }
        if (line[0] == '#') {
            char val[64];
            if (patient_id_out && sscanf(line, "# Patient: %63s", val) == 1) {
                snprintf(patient_id_out, 64, "%s", val);
            } else if (session_id_out && sscanf(line, "# Session: %63s", val) == 1) {
                snprintf(session_id_out, 64, "%s", val);
            } else if (p_type_out && sscanf(line, "# p_type: %63s", val) == 1) {
                snprintf(p_type_out, 64, "%s", val);
            } else if (phase_out && sscanf(line, "# phase: %63s", val) == 1) {
                if (strcmp(val, "late") == 0) *phase_out = REHAB_PHASE_LATE;
                else if (strcmp(val, "middle") == 0) *phase_out = REHAB_PHASE_MIDDLE;
                else *phase_out = REHAB_PHASE_EARLY;
            }
            continue;
        }
        char *endptr = NULL;
        double v = strtod(line, &endptr);
        if (endptr != line && isfinite(v) && count < max_n) {
            p_out[count++] = clamp01(v);
        }
    }
    fclose(fp);
    return count;
}

void print_ascii_autonomy_report(const char *patient_id, const char *session_id,
                                 const char *p_type, RehabPhase phase,
                                 const double *p_values, int n) {
    const double taus[3] = {0.50, 0.70, 0.85};
    ATauEntry entries[3];
    compute_A_tau(p_values, n, taus, 3, entries);

    double k_unif  = compute_K_phi_exact(p_values, n, phi_uniform);
    double k_early = compute_K_phi_exact(p_values, n, phi_rehab_early);
    double k_late  = compute_K_phi_exact(p_values, n, phi_rehab_late);
    const char *ph_str = (phase == REHAB_PHASE_LATE) ? "LATE" :
                         (phase == REHAB_PHASE_MIDDLE) ? "MIDDLE" : "EARLY";

    printf("============================================================\n");
    printf("AUTONOMY.COM CONSOLE  |  Subject: %-8s  Session: %s\n",
           patient_id ? patient_id : "UNKNOWN",
           session_id ? session_id : "UNKNOWN");
    printf("Slice: %-22s  Phase: %-6s  Events: %d\n",
           p_type ? p_type : "unknown", ph_str, n);
    printf("------------------------------------------------------------\n");
    for (int j = 0; j < 3; ++j) {
        printf("  tau = %.2f : A_tau = %4d / %-4d  (%.1f%%)\n",
               entries[j].tau, entries[j].count, n, entries[j].fraction * 100.0);
    }
    printf("  K_uniform = %.4f  |  K_early = %.4f  |  K_late = %.4f\n", k_unif, k_early, k_late);
    printf("------------------------------------------------------------\n");
    printf("p(x) Distribution Histogram:\n");
    int bins[5] = {0, 0, 0, 0, 0};
    const char *labels[5] = {"0.00-0.40", "0.40-0.55", "0.55-0.70", "0.70-0.85", "0.85-1.00"};
    if (p_values && n > 0) {
        for (int i = 0; i < n; ++i) {
            double v = clamp01(p_values[i]);
            int b = (v < 0.40) ? 0 : (v < 0.55) ? 1 : (v < 0.70) ? 2 : (v < 0.85) ? 3 : 4;
            bins[b]++;
        }
    }
    for (int b = 0; b < 5; ++b) {
        int stars = (n > 0) ? (int)round((double)bins[b] * 30.0 / (double)n) : 0;
        printf("  %s [%3d]: ", labels[b], bins[b]);
        for (int s = 0; s < stars; ++s) putchar('*');
        putchar('\n');
    }
    printf("============================================================\n");
}

#ifdef AUTONOMY_CLI_MAIN
static bool verify_weight_sum(const double *w, int len) {
    double s = 0.0;
    for (int i = 0; i < len; ++i) s += w[i];
    return fabs(s - 1.0) < 1e-12;
}

static bool check_all_weight_sums(void) {
    return verify_weight_sum(KNEE_WEIGHTS_EARLY, 6) &&
           verify_weight_sum(KNEE_WEIGHTS_MIDDLE, 6) &&
           verify_weight_sum(KNEE_WEIGHTS_LATE, 6) &&
           verify_weight_sum(ANKLE_WEIGHTS_EARLY, 6) &&
           verify_weight_sum(ANKLE_WEIGHTS_LATE, 6) &&
           verify_weight_sum(ARM_WEIGHTS_EARLY, 6) &&
           verify_weight_sum(ARM_WEIGHTS_MIDDLE, 6) &&
           verify_weight_sum(ARM_WEIGHTS_LATE, 6) &&
           verify_weight_sum(TASK_WEIGHTS, 3);
}

static bool check_phi_endpoints(void) {
    return fabs(phi_uniform(0.0)) < 1e-12 && fabs(phi_uniform(1.0) - 1.0) < 1e-12 &&
           fabs(phi_rehab_early(0.0)) < 1e-12 && fabs(phi_rehab_early(1.0) - 1.0) < 1e-12 &&
           fabs(phi_rehab_late(0.0)) < 1e-12 && fabs(phi_rehab_late(1.0) - 1.0) < 1e-12;
}

int main(int argc, char **argv) {
    static const double v10[10] = {0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75};
    static const int expected_p8[10] = {51, 102, 128, 166, 179, 204, 230, 26, 153, 191};
    static const double taus10[3] = {0.50, 0.70, 0.85};

    if (argc >= 2 && strcmp(argv[1], "--vector10") == 0) {
        double sum10 = 0.0;
        for (int i = 0; i < 10; ++i) sum10 += v10[i];
        double mean_p = sum10 / 10.0;
        ATauEntry at[3];
        compute_A_tau(v10, 10, taus10, 3, at);
        double k_unif = compute_K_phi_exact(v10, 10, phi_uniform);
        double k_21pt = compute_K_uniform_21pt(v10, 10);
        bool phi_ok = check_phi_endpoints();
        bool weights_ok = check_all_weight_sums();
        AutonomyConstitution con = autonomy_get_constitution();

        printf("{\"n\":10,\"meanP\":%.15f,\"A_tau\":{\"0.50\":%.15f,\"0.70\":%.15f,\"0.85\":%.15f},"
               "\"K_uniform\":%.15f,\"K_uniform_21pt\":%.15f,\"p8\":[",
               mean_p, at[0].fraction, at[1].fraction, at[2].fraction, k_unif, k_21pt);
        for (int i = 0; i < 10; ++i) {
            printf("%s%d", (i == 0) ? "" : ",", quantize_p8(v10[i]));
        }
        printf("],\"phi_endpoints_ok\":%s,\"weight_sums_ok\":%s,"
               "\"constitution\":{\"advisory_only\":%s,\"clinical_action_authorized\":%s,"
               "\"cure_claim\":%s,\"wet_lab_validation_required\":%s,"
               "\"sentience_claimed\":%s,\"zoe_clone_claimed\":%s,\"l5_agi_qualified\":%s}}\n",
               phi_ok ? "true" : "false",
               weights_ok ? "true" : "false",
               con.advisory_only ? "true" : "false",
               con.clinical_action_authorized ? "true" : "false",
               con.cure_claim ? "true" : "false",
               con.wet_lab_validation_required ? "true" : "false",
               con.sentience_claimed ? "true" : "false",
               con.zoe_clone_claimed ? "true" : "false",
               con.l5_agi_qualified ? "true" : "false");
        return 0;
    }

    if (argc >= 2 && strcmp(argv[1], "--selftest") != 0) {
        char pat[64] = "UNKNOWN", ses[64] = "UNKNOWN", ptype[64] = "unknown";
        RehabPhase ph = REHAB_PHASE_EARLY;
        double ps[AUTONOMY_MAX_EVENTS];
        int n = read_cartridge_p_file(argv[1], pat, ses, ptype, &ph, ps, AUTONOMY_MAX_EVENTS);
        if (n <= 0) {
            fprintf(stderr, "Error: could not load p(x) records from %s\n", argv[1]);
            return 1;
        }
        print_ascii_autonomy_report(pat, ses, ptype, ph, ps, n);
        return 0;
    }

    /* Self-test: verify constitution, kernel endpoints, weight sums, canonical vector, alerts, and .P roundtrip */
    AutonomyConstitution con = autonomy_get_constitution();
    if (!con.advisory_only || con.clinical_action_authorized || con.cure_claim ||
        !con.wet_lab_validation_required || con.sentience_claimed ||
        con.zoe_clone_claimed || con.l5_agi_qualified) {
        fprintf(stderr, "Constitution invariant check failed\n");
        return 1;
    }

    if (!check_phi_endpoints()) return 2;
    if (!check_all_weight_sums()) {
        fprintf(stderr, "Weight sum check failed\n");
        return 2;
    }

    /* Guard edge cases cleanly (NaN, -0.0, NULL, n<=0) */
    if (clamp01(NAN) != 0.0) return 2;
    if (clamp01(-0.0) != 0.0 || signbit(clamp01(-0.0))) return 2;
    if (compute_K_phi_exact(NULL, 0, phi_uniform) != 0.0) return 2;
    if (compute_K_uniform_21pt(NULL, 0) != 0.0) return 2;
    ATauEntry dummy_entry;
    compute_A_tau(NULL, 0, taus10, 1, &dummy_entry);
    if (dummy_entry.count != 0 || dummy_entry.fraction != 0.0) return 2;

    /* Canonical 10-Value Cross-Platform Vector < 1e-12 parity */
    ATauEntry v10_at[3];
    compute_A_tau(v10, 10, taus10, 3, v10_at);
    double v10_kunif = compute_K_phi_exact(v10, 10, phi_uniform);
    double v10_k21 = compute_K_uniform_21pt(v10, 10);
    if (fabs(v10_at[0].fraction - 0.6) > 1e-12 ||
        fabs(v10_at[1].fraction - 0.3) > 1e-12 ||
        fabs(v10_at[2].fraction - 0.1) > 1e-12 ||
        fabs(v10_kunif - 0.56) > 1e-12 ||
        fabs(v10_k21 - 0.56) > 1e-12) {
        fprintf(stderr, "Canonical 10-value vector parity mismatch\n");
        return 2;
    }
    for (int i = 0; i < 10; ++i) {
        if (quantize_p8(v10[i]) != expected_p8[i]) {
            fprintf(stderr, "Canonical p8 mismatch at index %d\n", i);
            return 2;
        }
    }

    /* Perfect knee gait cycle in EARLY, MIDDLE, LATE phases must score 1.0000 */
    const RehabPhase phases[3] = {REHAB_PHASE_EARLY, REHAB_PHASE_MIDDLE, REHAB_PHASE_LATE};
    for (int p = 0; p < 3; ++p) {
        double e_star = (phases[p] == REHAB_PHASE_LATE) ? 0.72 : 0.50;
        KneeGaitCycle ideal_knee = {0.60, 0.60, 0.55, 0.55, 0.80, e_star, 0.0, 1.0, 0.0, false, false, phases[p]};
        AutonomyScore ideal_k_score = score_knee_gait_cycle(&ideal_knee);
        if (fabs(ideal_k_score.value - 1.0) > 1e-9) {
            fprintf(stderr, "Ideal knee score mismatch (phase=%d): %.6f != 1.0\n", p, ideal_k_score.value);
            return 3;
        }
    }

    /* Generate Subj07 Week 3 Day 2 Cartridge .P files & test live sliding window */
    SlidingWindowMonitor mon;
    window_init(&mon, 10);
    double arm_ps[24];
    LiveAlert captured_s1 = {ALERT_NONE, "", "", ""};

    for (int i = 0; i < 24; ++i) {
        ArmReachEpisode ep = {
            .task_success = (i % 5 != 0),
            .endpoint_error_cm = 1.4 + 0.12 * (double)(i % 7),
            .movement_duration_s = 2.4,
            .movement_smoothness = 0.78 - 0.03 * (double)(i % 4),
            .user_force_share = 0.52,
            .compensation_score = 0.26,
            .max_assist_torque_norm = 0.35,
            .comfort_rating = 0.82,
            .pain_rating = 0.10,
            .fatigue_rating = 0.35,
            .instability_flag = (i == 18),
            .aborted = false,
            .rehab_phase = REHAB_PHASE_EARLY
        };
        AutonomyScore sc = score_arm_reach(&ep);
        arm_ps[i] = sc.value;
        LiveAlert al = window_push(&mon, sc.value, ep.instability_flag, REHAB_PHASE_EARLY);
        if (al.severity == ALERT_SAFETY) captured_s1 = al;
    }

    if (captured_s1.severity != ALERT_SAFETY) {
        fprintf(stderr, "Expected S1 safety alert on instability event!\n");
        return 4;
    }

    const char *tmpdir = getenv("TMPDIR");
    if (!tmpdir || tmpdir[0] == '\0') tmpdir = "/tmp";
    char p_file[512];
    snprintf(p_file, sizeof(p_file), "%s/autonomy_selftest_S07W3ARM.P", tmpdir);
    if (write_cartridge_p_file(p_file, "SUBJ07", "week3_day2", "arm_reach", REHAB_PHASE_EARLY, arm_ps, 24) != 0) {
        return 5;
    }

    char pat[64], ses[64], ptype[64];
    RehabPhase ph;
    double loaded[64];
    int n_loaded = read_cartridge_p_file(p_file, pat, ses, ptype, &ph, loaded, 64);
    (void)remove(p_file);
    if (n_loaded != 24) return 6;
    for (int i = 0; i < 24; ++i) {
        if (fabs(loaded[i] - arm_ps[i]) > 1e-4) return 6;
    }

    print_ascii_autonomy_report(pat, ses, ptype, ph, loaded, n_loaded);
    printf("Verified GEM Alert String: %s\n", captured_s1.gem_alert);
    return 0;
}
#endif
