/*
 * Zoe Swellmark GAM-1 Production Autonomy Edge Stack - C99 Core Implementation
 * Zero-heap implementation (no malloc/calloc/realloc/free).
 * Non-clinical computational research & instrumentation prototype.
 */

#include "zoe_edge.h"

#include <ctype.h>
#include <errno.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *ZOE_STATUS_OK = "ok";
static const char *ZOE_STATUS_INCOMPLETE = "data incomplete";

double zoe_clamp01(double x) {
    if (x < 0.0) {
        return 0.0;
    }
    if (x > 1.0) {
        return 1.0;
    }
    return x;
}

double zoe_clamp_range(double x, double lo, double hi) {
    if (x < lo) {
        return lo;
    }
    if (x > hi) {
        return hi;
    }
    return x;
}

static uint8_t zoe_normalize_phase(uint8_t phase) {
    if (phase > (uint8_t)ZOE_PHASE_LATE) {
        return (uint8_t)ZOE_PHASE_EARLY;
    }
    return phase;
}

static bool zoe_is_printable_ascii(const char *s, size_t max_len, uint8_t *out_len) {
    size_t len = 0;
    if (s == NULL) {
        return false;
    }
    while (s[len] != '\0') {
        unsigned char c = (unsigned char)s[len];
        if (c < 0x20u || c > 0x7Eu) {
            return false;
        }
        len++;
        if (len > max_len) {
            return false;
        }
    }
    if (out_len != NULL) {
        *out_len = (uint8_t)len;
    }
    return true;
}

static bool zoe_is_printable_ascii_buf(const char *buf, size_t len) {
    for (size_t i = 0; i < len; i++) {
        unsigned char c = (unsigned char)buf[i];
        if (c < 0x20u || c > 0x7Eu) {
            return false;
        }
    }
    return true;
}

const char *zoe_ptype_name(uint8_t p_type) {
    switch (p_type) {
        case ZOE_PTYPE_KNEE_GAIT:
            return "knee_gait";
        case ZOE_PTYPE_ANKLE_GAIT:
            return "ankle_gait";
        case ZOE_PTYPE_ARM_REACH:
            return "arm_reach";
        case ZOE_PTYPE_WC_DRIVE:
            return "wc_drive";
        case ZOE_PTYPE_TASK_WALK_CARRY_PLACE:
            return "task_walk_carry_place";
        default:
            return "unknown";
    }
}

const char *zoe_phase_name(uint8_t phase) {
    switch (phase) {
        case ZOE_PHASE_UNKNOWN:
            return "unknown";
        case ZOE_PHASE_EARLY:
            return "early";
        case ZOE_PHASE_MIDDLE:
            return "middle";
        case ZOE_PHASE_LATE:
            return "late";
        default:
            return "unknown";
    }
}

bool zoe_parse_ptype_name(const char *s, uint8_t *out_type) {
    if (s == NULL || out_type == NULL) {
        return false;
    }
    if (strcmp(s, "knee_gait") == 0 || strcmp(s, "KneeExo_V5") == 0 || strcmp(s, "0") == 0) {
        *out_type = (uint8_t)ZOE_PTYPE_KNEE_GAIT;
        return true;
    }
    if (strcmp(s, "ankle_gait") == 0 || strcmp(s, "AnkleExo_A1") == 0 || strcmp(s, "1") == 0) {
        *out_type = (uint8_t)ZOE_PTYPE_ANKLE_GAIT;
        return true;
    }
    if (strcmp(s, "arm_reach") == 0 || strcmp(s, "ArmRobot_R1") == 0 || strcmp(s, "2") == 0) {
        *out_type = (uint8_t)ZOE_PTYPE_ARM_REACH;
        return true;
    }
    if (strcmp(s, "wc_drive") == 0 || strcmp(s, "PoweredWheelchair") == 0 || strcmp(s, "3") == 0) {
        *out_type = (uint8_t)ZOE_PTYPE_WC_DRIVE;
        return true;
    }
    if (strcmp(s, "task_walk_carry_place") == 0 || strcmp(s, "Coupled_ADL") == 0 || strcmp(s, "4") == 0) {
        *out_type = (uint8_t)ZOE_PTYPE_TASK_WALK_CARRY_PLACE;
        return true;
    }
    return false;
}

bool zoe_parse_phase_name(const char *s, uint8_t *out_phase) {
    if (s == NULL || out_phase == NULL) {
        return false;
    }
    if (strcmp(s, "unknown") == 0 || strcmp(s, "0") == 0) {
        *out_phase = (uint8_t)ZOE_PHASE_UNKNOWN;
        return true;
    }
    if (strcmp(s, "early") == 0 || strcmp(s, "1") == 0) {
        *out_phase = (uint8_t)ZOE_PHASE_EARLY;
        return true;
    }
    if (strcmp(s, "middle") == 0 || strcmp(s, "2") == 0) {
        *out_phase = (uint8_t)ZOE_PHASE_MIDDLE;
        return true;
    }
    if (strcmp(s, "late") == 0 || strcmp(s, "3") == 0) {
        *out_phase = (uint8_t)ZOE_PHASE_LATE;
        return true;
    }
    return false;
}

/* ---------------- Modality Scorers ---------------- */

ZoeEpisodeScoreResult zoe_score_knee_gait(const ZoeKneeGaitEpisode *ep) {
    ZoeEpisodeScoreResult res = {false, 0.0, 0.0, 0.0, false, ZOE_STATUS_INCOMPLETE};
    if (ep == NULL || !ep->valid_sensors) {
        return res;
    }
    if (!isfinite(ep->stance_stability) || !isfinite(ep->swing_flexion_score) ||
        !isfinite(ep->user_torque_share) || !isfinite(ep->m_star) ||
        !isfinite(ep->symmetry) || !isfinite(ep->comfort) ||
        !isfinite(ep->max_assist_torque) || !isfinite(ep->pain) ||
        ep->max_assist_torque < 0.0) {
        return res;
    }

    double s_stance = zoe_clamp01(ep->stance_stability);
    double s_flex = zoe_clamp01(ep->swing_flexion_score);
    double s_effort = exp(-fabs(zoe_clamp01(ep->user_torque_share) - zoe_clamp01(ep->m_star)) / 0.22);
    double s_sym = zoe_clamp01(ep->symmetry);
    double s_comfort = 0.5 * zoe_clamp01(ep->comfort) + 0.5 * (1.0 - zoe_clamp01(ep->pain));

    uint8_t phase = zoe_normalize_phase(ep->rehab_phase);
    double linear_p = 0.0;
    if (phase == ZOE_PHASE_MIDDLE) {
        linear_p = 0.25 * s_stance + 0.22 * s_flex + 0.20 * s_effort + 0.20 * s_sym + 0.13 * s_comfort;
    } else if (phase == ZOE_PHASE_LATE) {
        linear_p = 0.25 * s_stance + 0.22 * s_flex + 0.23 * s_effort + 0.20 * s_sym + 0.10 * s_comfort;
    } else {
        linear_p = 0.25 * s_stance + 0.20 * s_flex + 0.15 * s_effort + 0.20 * s_sym + 0.20 * s_comfort;
    }

    bool instab = (ep->stumble_event || ep->overload_event);
    double gate = 0.0;
    if (!instab) {
        double excess_t = (ep->max_assist_torque > 0.65) ? (ep->max_assist_torque - 0.65) : 0.0;
        double pain_c = zoe_clamp01(ep->pain);
        double pain_gate = (pain_c <= 0.60) ? 1.0 : zoe_clamp01((1.0 - pain_c) / 0.40);
        double torque_gate = (excess_t <= 0.20) ? 1.0 : exp(-(excess_t - 0.20) / 0.15);
        gate = pain_gate * torque_gate;
    }

    res.valid = true;
    res.linear_p = linear_p;
    res.gate = gate;
    res.p = zoe_clamp01(linear_p * gate);
    res.instability_event = instab;
    res.status = ZOE_STATUS_OK;
    return res;
}

ZoeEpisodeScoreResult zoe_score_ankle_gait(const ZoeAnkleGaitEpisode *ep) {
    ZoeEpisodeScoreResult res = {false, 0.0, 0.0, 0.0, false, ZOE_STATUS_INCOMPLETE};
    if (ep == NULL || !ep->valid_sensors) {
        return res;
    }
    if (!isfinite(ep->toe_clearance_score) || !isfinite(ep->pushoff_timing_score) ||
        !isfinite(ep->user_torque_share) || !isfinite(ep->m_star) ||
        !isfinite(ep->joint_load_norm) || !isfinite(ep->comfort) ||
        !isfinite(ep->pain) || ep->joint_load_norm < 0.0) {
        return res;
    }

    double s_clear = zoe_clamp01(ep->toe_clearance_score);
    double s_push = zoe_clamp01(ep->pushoff_timing_score);
    double s_effort = exp(-fabs(zoe_clamp01(ep->user_torque_share) - zoe_clamp01(ep->m_star)) / 0.22);
    double excess_load = (ep->joint_load_norm > 0.65) ? (ep->joint_load_norm - 0.65) : 0.0;
    double s_load = exp(-excess_load / 0.20);
    double s_comfort = 0.5 * zoe_clamp01(ep->comfort) + 0.5 * (1.0 - zoe_clamp01(ep->pain));

    uint8_t phase = zoe_normalize_phase(ep->rehab_phase);
    double linear_p = 0.0;
    if (phase == ZOE_PHASE_MIDDLE) {
        linear_p = 0.28 * s_clear + 0.25 * s_push + 0.20 * s_effort + 0.15 * s_load + 0.12 * s_comfort;
    } else if (phase == ZOE_PHASE_LATE) {
        linear_p = 0.28 * s_clear + 0.27 * s_push + 0.22 * s_effort + 0.13 * s_load + 0.10 * s_comfort;
    } else {
        linear_p = 0.28 * s_clear + 0.22 * s_push + 0.15 * s_effort + 0.15 * s_load + 0.20 * s_comfort;
    }

    bool instab = (ep->drop_foot_catch || ep->overload_event);
    double gate = 0.0;
    if (!instab) {
        double pain_c = zoe_clamp01(ep->pain);
        double pain_gate = (pain_c <= 0.60) ? 1.0 : zoe_clamp01((1.0 - pain_c) / 0.40);
        double load_gate = (excess_load <= 0.20) ? 1.0 : exp(-(excess_load - 0.20) / 0.15);
        gate = pain_gate * load_gate;
    }

    res.valid = true;
    res.linear_p = linear_p;
    res.gate = gate;
    res.p = zoe_clamp01(linear_p * gate);
    res.instability_event = instab;
    res.status = ZOE_STATUS_OK;
    return res;
}

ZoeEpisodeScoreResult zoe_score_arm_reach(const ZoeArmReachEpisode *ep) {
    ZoeEpisodeScoreResult res = {false, 0.0, 0.0, 0.0, false, ZOE_STATUS_INCOMPLETE};
    if (ep == NULL || !ep->valid_sensors) {
        return res;
    }
    if (!isfinite(ep->endpoint_error_cm) || !isfinite(ep->smoothness) ||
        !isfinite(ep->user_force_share) || !isfinite(ep->m_star) ||
        !isfinite(ep->compensation) || !isfinite(ep->max_assist_torque) ||
        !isfinite(ep->comfort) || !isfinite(ep->pain) ||
        ep->endpoint_error_cm < 0.0 || ep->max_assist_torque < 0.0) {
        return res;
    }

    double succ = ep->task_success ? 1.0 : 0.0;
    double endpoint_acc = exp(-ep->endpoint_error_cm / 2.0);
    double task_score = 0.5 * succ + 0.5 * endpoint_acc;
    double smooth_score = zoe_clamp01(ep->smoothness);
    double effort_balance = exp(-fabs(zoe_clamp01(ep->user_force_share) - zoe_clamp01(ep->m_star)) / 0.22);
    double comp_control = 1.0 - zoe_clamp01(ep->compensation);
    double excess_t = (ep->max_assist_torque > 0.65) ? (ep->max_assist_torque - 0.65) : 0.0;
    double load_safety = exp(-excess_t / 0.20);
    double comfort_pain = 0.5 * zoe_clamp01(ep->comfort) + 0.5 * (1.0 - zoe_clamp01(ep->pain));

    uint8_t phase = zoe_normalize_phase(ep->rehab_phase);
    double linear_p = 0.0;
    if (phase == ZOE_PHASE_MIDDLE) {
        linear_p = 0.28 * task_score + 0.15 * smooth_score + 0.18 * effort_balance +
                   0.15 * comp_control + 0.10 * load_safety + 0.14 * comfort_pain;
    } else if (phase == ZOE_PHASE_LATE) {
        linear_p = 0.30 * task_score + 0.15 * smooth_score + 0.20 * effort_balance +
                   0.15 * comp_control + 0.10 * load_safety + 0.10 * comfort_pain;
    } else {
        linear_p = 0.25 * task_score + 0.15 * smooth_score + 0.15 * effort_balance +
                   0.15 * comp_control + 0.10 * load_safety + 0.20 * comfort_pain;
    }

    double gate = 0.0;
    if (ep->abort_event) {
        gate = 0.0;
    } else if (ep->safety_gate_enabled) {
        double pain_c = zoe_clamp01(ep->pain);
        double pain_gate = (pain_c <= 0.60) ? 1.0 : zoe_clamp01((1.0 - pain_c) / 0.40);
        double torque_gate = (excess_t <= 0.20) ? 1.0 : exp(-(excess_t - 0.20) / 0.15);
        gate = pain_gate * torque_gate;
    } else {
        gate = 1.0;
    }

    res.valid = true;
    res.linear_p = linear_p;
    res.gate = gate;
    res.p = zoe_clamp01(linear_p * gate);
    res.instability_event = ep->abort_event;
    res.status = ZOE_STATUS_OK;
    return res;
}

ZoeWheelchairScoreResult zoe_score_wc_drive(const ZoeWheelchairEpisode *ep) {
    ZoeWheelchairScoreResult res = {false, 0.0, 0.0, 0.0, 0.0, false, ZOE_STATUS_INCOMPLETE};
    if (ep == NULL || !ep->valid_sensors) {
        return res;
    }
    if (!isfinite(ep->distance_m) || !isfinite(ep->duration_s) ||
        !isfinite(ep->path_deviation_m) || !isfinite(ep->comfort) ||
        !isfinite(ep->anxiety) || !isfinite(ep->fatigue) ||
        ep->duration_s <= 0.0 || ep->distance_m < 0.0 || ep->path_deviation_m < 0.0 ||
        ep->n_stops < 0 || ep->n_jerky_events < 0 || ep->collisions < 0 ||
        ep->near_collisions < 0 || ep->therapist_interventions < 0 || ep->avoidance_triggers < 0) {
        return res;
    }

    double succ = ep->task_success ? 1.0 : 0.0;
    double path_acc = exp(-ep->path_deviation_m / 0.50);
    double task_score = 0.50 * succ + 0.50 * path_acc;

    double safety_score = (ep->collisions > 0)
        ? 0.0
        : exp(-(0.35 * (double)ep->near_collisions +
                0.50 * (double)ep->therapist_interventions +
                0.15 * (double)ep->avoidance_triggers));

    double dist_scale = ((ep->distance_m > 1.0) ? ep->distance_m : 1.0) / 10.0;
    double stops_per_10m = (double)ep->n_stops / dist_scale;
    double jerks_per_10m = (double)ep->n_jerky_events / dist_scale;
    double smooth_score = exp(-(0.35 * stops_per_10m + 0.65 * jerks_per_10m) / 2.0);

    double dur_min = (ep->duration_s > 60.0) ? (ep->duration_s / 60.0) : 1.0;
    double assist_burden = ((double)ep->therapist_interventions + 0.5 * (double)ep->avoidance_triggers) / dur_min;
    double aut_bal = exp(-assist_burden / 1.5);

    double comfort_score = 0.40 * zoe_clamp01(ep->comfort) +
                           0.30 * (1.0 - zoe_clamp01(ep->anxiety)) +
                           0.30 * (1.0 - zoe_clamp01(ep->fatigue));

    uint8_t phase = zoe_normalize_phase(ep->rehab_phase);
    double linear_p = 0.0;
    if (phase == ZOE_PHASE_MIDDLE) {
        linear_p = 0.25 * task_score + 0.25 * safety_score + 0.18 * smooth_score +
                   0.17 * aut_bal + 0.15 * comfort_score;
    } else if (phase == ZOE_PHASE_LATE) {
        linear_p = 0.30 * task_score + 0.22 * safety_score + 0.18 * smooth_score +
                   0.20 * aut_bal + 0.10 * comfort_score;
    } else {
        linear_p = 0.20 * task_score + 0.30 * safety_score + 0.15 * smooth_score +
                   0.15 * aut_bal + 0.20 * comfort_score;
    }

    res.valid = true;
    res.linear_p = linear_p;
    res.safety_score = safety_score;
    if (ep->collisions > 0) {
        res.safety_score = 0.0;
        res.gate = 0.0;
        res.p = 0.0;
        res.instability_event = true;
    } else {
        res.gate = 1.0;
        res.p = zoe_clamp01(linear_p);
        res.instability_event = false;
    }
    res.status = ZOE_STATUS_OK;
    return res;
}

ZoeCoupledScoreResult zoe_score_coupled_adl(const ZoeCoupledADLEpisode *ep) {
    ZoeCoupledScoreResult res = {false, 0.0, 0u, false, ZOE_STATUS_INCOMPLETE};
    if (ep == NULL || !ep->valid_sensors ||
        !ep->valid_knee || !ep->valid_ankle || !ep->valid_arm ||
        !isfinite(ep->p_knee) || !isfinite(ep->p_ankle) ||
        !isfinite(ep->p_arm) || !isfinite(ep->lambda)) {
        return res;
    }

    double v0 = zoe_clamp01(ep->p_knee);
    double v1 = zoe_clamp01(ep->p_ankle);
    double v2 = zoe_clamp01(ep->p_arm);

    double min_v = v0;
    uint8_t weakest = 0u;
    if (v0 <= v1 && v0 <= v2) {
        min_v = v0;
        weakest = 0u;
    } else if (v1 <= v2) {
        min_v = v1;
        weakest = 1u;
    } else {
        min_v = v2;
        weakest = 2u;
    }

    res.valid = true;
    res.weakest = weakest;
    res.status = ZOE_STATUS_OK;

    if (min_v <= 0.001) {
        res.p = 0.0;
        res.instability_event = true;
    } else {
        double geom = pow(v0 * v1 * v2, 1.0 / 3.0);
        double lam = zoe_clamp01(ep->lambda);
        res.p = zoe_clamp01(pow(min_v, lam) * pow(geom, 1.0 - lam));
        res.instability_event = false;
    }
    return res;
}

/* ---------------- Swellmark Rehab Kernels & Summary ---------------- */

static double zoe_logistic(double x, double center, double steep) {
    return 1.0 / (1.0 + exp(-steep * (x - center)));
}

double zoe_kernel_phi(uint8_t rehab_phase, bool uniform, double tau) {
    if (!isfinite(tau)) {
        return 0.0;
    }
    if (uniform) {
        return zoe_clamp01(tau);
    }
    uint8_t phase = zoe_normalize_phase(rehab_phase);
    double x = zoe_clamp01(tau);

    if (phase == ZOE_PHASE_LATE) {
        const double tau0 = 0.55;
        const double power = 2.6;
        const double floor_v = 0.20;
        const double span = 0.45;
        double tail = (x > tau0) ? pow((x - tau0) / span, power) : 0.0;
        return floor_v * x + (1.0 - floor_v) * tail;
    }

    double center = (phase == ZOE_PHASE_MIDDLE) ? 0.76 : 0.68;
    double steep = (phase == ZOE_PHASE_MIDDLE) ? 7.0 : 6.5;
    double floor_v = (phase == ZOE_PHASE_MIDDLE) ? 0.22 : 0.25;
    double s0 = zoe_logistic(0.0, center, steep);
    double s1 = zoe_logistic(1.0, center, steep);
    double span = s1 - s0;
    double sx = zoe_logistic(x, center, steep);
    return floor_v * x + (1.0 - floor_v) * ((sx - s0) / span);
}

double zoe_kernel_phi_prime(uint8_t rehab_phase, bool uniform, double tau) {
    if (!isfinite(tau) || tau < 0.0 || tau > 1.0) {
        return 0.0;
    }
    if (uniform) {
        return 1.0;
    }
    uint8_t phase = zoe_normalize_phase(rehab_phase);

    if (phase == ZOE_PHASE_LATE) {
        const double tau0 = 0.55;
        const double power = 2.6;
        const double floor_v = 0.20;
        const double span = 0.45;
        if (tau <= tau0) {
            return floor_v;
        }
        return floor_v + (1.0 - floor_v) * (power / span) * pow((tau - tau0) / span, power - 1.0);
    }

    double center = (phase == ZOE_PHASE_MIDDLE) ? 0.76 : 0.68;
    double steep = (phase == ZOE_PHASE_MIDDLE) ? 7.0 : 6.5;
    double floor_v = (phase == ZOE_PHASE_MIDDLE) ? 0.22 : 0.25;
    double s0 = zoe_logistic(0.0, center, steep);
    double s1 = zoe_logistic(1.0, center, steep);
    double span = s1 - s0;
    double st = zoe_logistic(tau, center, steep);
    return floor_v + (1.0 - floor_v) * ((steep * st * (1.0 - st)) / span);
}

ZoeSliceSummary zoe_summarize_slice(const double *p_values, const bool *valid_flags,
                                    uint32_t n_total, uint8_t rehab_phase, bool uniform) {
    ZoeSliceSummary s;
    memset(&s, 0, sizeof(s));
    s.n_total = n_total;
    s.advisory_only = true;
    s.clinical_action_authorized = false;

    uint32_t n_valid = 0u;
    uint32_t c50 = 0u;
    uint32_t c70 = 0u;
    uint32_t c85 = 0u;
    double sum_p = 0.0;
    double sum_phi = 0.0;

    for (uint32_t i = 0u; i < n_total; i++) {
        bool v = (valid_flags != NULL) ? valid_flags[i] : true;
        double pv = (p_values != NULL) ? p_values[i] : 0.0;
        if (!v || !isfinite(pv) || pv < 0.0 || pv > 1.0) {
            continue;
        }
        n_valid++;
        sum_p += pv;
        sum_phi += zoe_kernel_phi(rehab_phase, uniform, pv);
        if (pv > 0.50) {
            c50++;
        }
        if (pv > 0.70) {
            c70++;
        }
        if (pv > 0.85) {
            c85++;
        }
    }

    s.n_valid = n_valid;
    s.incomplete_count = n_total - n_valid;
    if (n_valid > 0u) {
        double denom = (double)n_valid;
        s.valid_coverage = denom / (double)n_total;
        s.mean_p = sum_p / denom;
        s.k_phi = sum_phi / denom;
        s.a50 = (double)c50 / denom;
        s.a70 = (double)c70 / denom;
        s.a85 = (double)c85 / denom;
    } else {
        s.valid_coverage = 0.0;
        s.mean_p = 0.0;
        s.k_phi = 0.0;
        s.a50 = 0.0;
        s.a70 = 0.0;
        s.a85 = 0.0;
    }
    s.data_incomplete = (s.incomplete_count > 0u || n_valid == 0u);
    return s;
}

/* ---------------- Zero-Allocation Sliding-Window Ring Buffer ---------------- */

void zoe_ring_init(ZoeRingBuffer *rb, uint8_t modality) {
    if (rb == NULL) {
        return;
    }
    memset(rb, 0, sizeof(*rb));
    rb->modality = modality;
    if (modality == (uint8_t)ZOE_PTYPE_ARM_REACH || modality == (uint8_t)ZOE_PTYPE_WC_DRIVE) {
        rb->window_size = 10u;
    } else {
        rb->window_size = 20u;
    }
}

void zoe_ring_push(ZoeRingBuffer *rb, double p, bool instability_event, bool valid_sensors) {
    if (rb == NULL) {
        return;
    }
    if (rb->window_size == 0u || rb->window_size > ZOE_RING_MAX_W) {
        zoe_ring_init(rb, rb->modality);
    }
    if (!valid_sensors || !isfinite(p) || p < 0.0 || p > 1.0) {
        rb->incomplete_count++;
        rb->last_incomplete = true;
        return;
    }
    rb->p_buf[rb->head_idx] = p;
    rb->instab_buf[rb->head_idx] = instability_event;
    rb->head_idx = (rb->head_idx + 1u) % rb->window_size;
    if (rb->count < rb->window_size) {
        rb->count++;
    }
    rb->latest_instability = instability_event;
    rb->last_incomplete = false;
}

ZoeRingStatus zoe_ring_status(const ZoeRingBuffer *rb) {
    ZoeRingStatus st;
    memset(&st, 0, sizeof(st));
    st.advisory_only = true;
    st.clinical_action_authorized = false;
    st.actuator_command_issued = false;
    st.safety = (uint8_t)ZOE_ADV_GREEN;
    st.quality = (uint8_t)ZOE_ADV_GREEN;
    st.progression = (uint8_t)ZOE_ADV_GREEN;

    if (rb == NULL || rb->window_size == 0u) {
        return st;
    }

    st.n_valid = rb->count;
    st.incomplete_count = rb->incomplete_count;
    st.warmed_up = (rb->count >= (rb->window_size / 2u));

    if (rb->count > 0u) {
        uint32_t c50 = 0u, c70 = 0u, c85 = 0u;
        for (uint32_t i = 0u; i < rb->count; i++) {
            double v = rb->p_buf[i];
            if (v > 0.50) {
                c50++;
            }
            if (v > 0.70) {
                c70++;
            }
            if (v > 0.85) {
                c85++;
            }
        }
        double denom = (double)rb->count;
        st.a50_w = (double)c50 / denom;
        st.a70_w = (double)c70 / denom;
        st.a85_w = (double)c85 / denom;

        uint32_t lookback = (rb->count < 10u) ? rb->count : 10u;
        uint32_t inst10 = 0u;
        for (uint32_t k = 0u; k < lookback; k++) {
            uint32_t idx = (rb->head_idx + rb->window_size - 1u - k) % rb->window_size;
            if (rb->instab_buf[idx]) {
                inst10++;
            }
        }
        st.instability_last_10 = inst10;

        /* SAFETY evaluated immediately even before warmed_up */
        if (rb->latest_instability || inst10 >= 2u || st.a50_w < 0.40) {
            st.safety = (uint8_t)ZOE_ADV_RED;
        } else if (inst10 == 1u || st.a50_w < 0.60) {
            st.safety = (uint8_t)ZOE_ADV_YELLOW;
        } else {
            st.safety = (uint8_t)ZOE_ADV_GREEN;
        }
    }

    /* QUALITY gated by warmed_up */
    if (!st.warmed_up) {
        st.quality = (uint8_t)ZOE_ADV_GREEN;
    } else if (st.a70_w < 0.30) {
        st.quality = (uint8_t)ZOE_ADV_RED;
    } else if (st.a70_w < 0.65) {
        st.quality = (uint8_t)ZOE_ADV_YELLOW;
    } else {
        st.quality = (uint8_t)ZOE_ADV_GREEN;
    }

    /* PROGRESSION gated by warmed_up */
    if (!st.warmed_up) {
        st.progression = (uint8_t)ZOE_ADV_GREEN;
    } else if (st.safety == (uint8_t)ZOE_ADV_RED || st.a70_w < 0.30) {
        st.progression = (uint8_t)ZOE_ADV_RED;
    } else if (st.safety == (uint8_t)ZOE_ADV_GREEN && st.a70_w >= 0.65 && st.a85_w >= 0.25) {
        st.progression = (uint8_t)ZOE_ADV_GREEN;
    } else {
        st.progression = (uint8_t)ZOE_ADV_YELLOW;
    }

    return st;
}

/* ---------------- Longitudinal Session Rule Engine (S1-P3) ---------------- */

ZoeRuleEngineResult zoe_eval_rules(uint8_t modality, uint32_t days_without_major_instability,
                                   const ZoeSessionSummary *sessions, uint32_t n_sessions) {
    ZoeRuleEngineResult res;
    memset(&res, 0, sizeof(res));
    res.advisory_only = true;
    res.clinical_action_authorized = false;
    res.actuator_command_issued = false;

    if (sessions == NULL || n_sessions == 0u) {
        return res;
    }

    const ZoeSessionSummary *latest = &sessions[n_sessions - 1u];
    uint8_t latest_phase = zoe_normalize_phase(latest->rehab_phase);

    /* S1: Acute safety drop */
    res.s1 = (latest->instability_count >= 2u ||
              latest->aborts >= 1u ||
              latest->a50 < 0.40 ||
              latest->mean_pain > 0.60 ||
              (n_sessions >= 2u && (sessions[n_sessions - 2u].a50 - latest->a50) >= 0.25));

    /* S2: Persistent low safety */
    uint64_t total_n_valid = 0u;
    double weighted_a50 = 0.0;
    for (uint32_t i = 0u; i < n_sessions; i++) {
        total_n_valid += (uint64_t)sessions[i].n_valid;
        weighted_a50 += (double)sessions[i].n_valid * sessions[i].a50;
    }
    double pooled_a50 = (total_n_valid > 0u) ? (weighted_a50 / (double)total_n_valid) : 0.0;
    double s2_thresh = (modality == (uint8_t)ZOE_PTYPE_ARM_REACH ||
                        modality == (uint8_t)ZOE_PTYPE_WC_DRIVE) ? 0.50 : 0.60;
    res.s2 = (total_n_valid > 100u && pooled_a50 < s2_thresh);

    /* Q1: Early low mid-bar */
    if ((latest_phase == (uint8_t)ZOE_PHASE_EARLY || latest_phase == (uint8_t)ZOE_PHASE_UNKNOWN) &&
        n_sessions >= 2u) {
        double a1 = sessions[n_sessions - 1u].a70;
        double a2 = sessions[n_sessions - 2u].a70;
        if (a1 < 0.30 && a2 < 0.30 && fabs(a1 - a2) < 0.05) {
            res.q1 = true;
        }
    }

    /* Q2: Late plateau */
    if (latest_phase == (uint8_t)ZOE_PHASE_LATE && n_sessions >= 4u) {
        bool all_match = true;
        for (uint32_t k = n_sessions - 4u; k < n_sessions; k++) {
            if (!(sessions[k].a70 >= 0.50 && sessions[k].a70 <= 0.70 && sessions[k].a85 < 0.20)) {
                all_match = false;
                break;
            }
        }
        res.q2 = all_match;
    }

    /* P1: Device progression */
    if (!res.s1 && !res.s2 && n_sessions >= 3u) {
        bool all_match = true;
        for (uint32_t k = n_sessions - 3u; k < n_sessions; k++) {
            if (!(sessions[k].a70 > 0.70 && sessions[k].a85 > 0.30)) {
                all_match = false;
                break;
            }
        }
        res.p1 = all_match;
    }

    /* P2: Phase shift + Conjunctive Advancement Gate */
    if (!res.s1 && !res.s2 && n_sessions >= 2u) {
        bool gate_ok = true;
        for (uint32_t k = n_sessions - 2u; k < n_sessions; k++) {
            if (!(sessions[k].a70 >= 0.65 && sessions[k].mean_pain <= 0.20 && sessions[k].aborts == 0u)) {
                gate_ok = false;
                break;
            }
        }
        res.conjunctive_gate_passed = gate_ok;
        if (gate_ok && (latest_phase == (uint8_t)ZOE_PHASE_EARLY || latest_phase == (uint8_t)ZOE_PHASE_UNKNOWN)) {
            res.p2 = true;
        }
    }

    /* P3: Functional walk_carry_place progression */
    if (modality == (uint8_t)ZOE_PTYPE_TASK_WALK_CARRY_PLACE) {
        res.p3 = (!res.s1 && !res.s2 &&
                  days_without_major_instability >= 14u &&
                  latest->a70 > 0.60 &&
                  latest->instability_count == 0u &&
                  latest->aborts == 0u);
    } else {
        res.p3 = false;
    }

    return res;
}

/* ---------------- .PBIN v1 (APBF) & .P (# AUTONOMY_P_LOG v1) I/O ---------------- */

static void zoe_write_u32_le(uint8_t *dst, uint32_t val) {
    dst[0] = (uint8_t)(val & 0xFFu);
    dst[1] = (uint8_t)((val >> 8) & 0xFFu);
    dst[2] = (uint8_t)((val >> 16) & 0xFFu);
    dst[3] = (uint8_t)((val >> 24) & 0xFFu);
}

static uint32_t zoe_read_u32_le(const uint8_t *src) {
    return ((uint32_t)src[0]) |
           ((uint32_t)src[1] << 8) |
           ((uint32_t)src[2] << 16) |
           ((uint32_t)src[3] << 24);
}

static void zoe_write_f32_le(uint8_t *dst, float f) {
    uint32_t bits = 0u;
    memcpy(&bits, &f, sizeof(bits));
    zoe_write_u32_le(dst, bits);
}

static float zoe_read_f32_le(const uint8_t *src) {
    uint32_t bits = zoe_read_u32_le(src);
    float f = 0.0f;
    memcpy(&f, &bits, sizeof(f));
    return f;
}

bool zoe_pbin_write(const char *path, const ZoePHeader *hdr, const double *p_values, uint32_t n_values) {
    if (path == NULL || hdr == NULL) {
        return false;
    }
    if (hdr->p_type > (uint8_t)ZOE_PTYPE_TASK_WALK_CARRY_PLACE || hdr->rehab_phase > (uint8_t)ZOE_PHASE_LATE) {
        return false;
    }
    uint8_t pid_len = 0u;
    uint8_t sid_len = 0u;
    if (!zoe_is_printable_ascii(hdr->patient_id, ZOE_MAX_ID_LEN, &pid_len)) {
        return false;
    }
    if (!zoe_is_printable_ascii(hdr->session_id, ZOE_MAX_ID_LEN, &sid_len)) {
        return false;
    }
    if (n_values > 0u && p_values == NULL) {
        return false;
    }
    for (uint32_t i = 0u; i < n_values; i++) {
        if (!isfinite(p_values[i]) || p_values[i] < 0.0 || p_values[i] > 1.0) {
            return false;
        }
        float fv = (float)p_values[i];
        if (!isfinite(fv) || fv < 0.0f || fv > 1.0f) {
            return false;
        }
    }

    FILE *f = fopen(path, "wb");
    if (f == NULL) {
        return false;
    }

    uint8_t raw_hdr[ZOE_PBIN_HEADER_BYTES];
    raw_hdr[0] = (uint8_t)ZOE_PBIN_MAGIC_0;
    raw_hdr[1] = (uint8_t)ZOE_PBIN_MAGIC_1;
    raw_hdr[2] = (uint8_t)ZOE_PBIN_MAGIC_2;
    raw_hdr[3] = (uint8_t)ZOE_PBIN_MAGIC_3;
    raw_hdr[4] = (uint8_t)ZOE_PBIN_VERSION;
    raw_hdr[5] = hdr->p_type;
    raw_hdr[6] = hdr->rehab_phase;
    raw_hdr[7] = 0x00u;
    zoe_write_u32_le(&raw_hdr[8], n_values);
    raw_hdr[12] = pid_len;
    raw_hdr[13] = sid_len;

    bool ok = true;
    if (fwrite(raw_hdr, 1u, ZOE_PBIN_HEADER_BYTES, f) != ZOE_PBIN_HEADER_BYTES) {
        ok = false;
    }
    if (ok && pid_len > 0u && fwrite(hdr->patient_id, 1u, pid_len, f) != pid_len) {
        ok = false;
    }
    if (ok && sid_len > 0u && fwrite(hdr->session_id, 1u, sid_len, f) != sid_len) {
        ok = false;
    }
    if (ok) {
        for (uint32_t i = 0u; i < n_values; i++) {
            uint8_t fbuf[4];
            float fv = (float)p_values[i];
            zoe_write_f32_le(fbuf, fv);
            if (fwrite(fbuf, 1u, 4u, f) != 4u) {
                ok = false;
                break;
            }
        }
    }
    if (fclose(f) != 0) {
        ok = false;
    }
    return ok;
}

static bool zoe_pbin_open_and_parse_header(FILE *f, ZoePHeader *out_hdr, uint64_t *out_file_size) {
    if (fseek(f, 0L, SEEK_END) != 0) {
        return false;
    }
    long fsz_l = ftell(f);
    if (fsz_l < (long)ZOE_PBIN_HEADER_BYTES) {
        return false;
    }
    uint64_t file_size = (uint64_t)fsz_l;
    if (fseek(f, 0L, SEEK_SET) != 0) {
        return false;
    }

    uint8_t raw_hdr[ZOE_PBIN_HEADER_BYTES];
    if (fread(raw_hdr, 1u, ZOE_PBIN_HEADER_BYTES, f) != ZOE_PBIN_HEADER_BYTES) {
        return false;
    }
    if (raw_hdr[0] != (uint8_t)ZOE_PBIN_MAGIC_0 ||
        raw_hdr[1] != (uint8_t)ZOE_PBIN_MAGIC_1 ||
        raw_hdr[2] != (uint8_t)ZOE_PBIN_MAGIC_2 ||
        raw_hdr[3] != (uint8_t)ZOE_PBIN_MAGIC_3) {
        return false;
    }
    if (raw_hdr[4] != (uint8_t)ZOE_PBIN_VERSION) {
        return false;
    }
    if (raw_hdr[5] > (uint8_t)ZOE_PTYPE_TASK_WALK_CARRY_PLACE) {
        return false;
    }
    if (raw_hdr[6] > (uint8_t)ZOE_PHASE_LATE) {
        return false;
    }
    if (raw_hdr[7] != 0x00u) {
        return false;
    }
    uint32_t n = zoe_read_u32_le(&raw_hdr[8]);
    uint8_t pid_len = raw_hdr[12];
    uint8_t sid_len = raw_hdr[13];
    if (pid_len > ZOE_MAX_ID_LEN || sid_len > ZOE_MAX_ID_LEN) {
        return false;
    }

    uint64_t expected_size = (uint64_t)ZOE_PBIN_HEADER_BYTES +
                             (uint64_t)pid_len +
                             (uint64_t)sid_len +
                             4ULL * (uint64_t)n;
    if (expected_size != file_size) {
        return false;
    }

    memset(out_hdr, 0, sizeof(*out_hdr));
    out_hdr->p_type = raw_hdr[5];
    out_hdr->rehab_phase = raw_hdr[6];
    out_hdr->n_values = n;

    if (pid_len > 0u) {
        if (fread(out_hdr->patient_id, 1u, pid_len, f) != pid_len) {
            return false;
        }
        if (!zoe_is_printable_ascii_buf(out_hdr->patient_id, pid_len)) {
            return false;
        }
        out_hdr->patient_id[pid_len] = '\0';
    }
    if (sid_len > 0u) {
        if (fread(out_hdr->session_id, 1u, sid_len, f) != sid_len) {
            return false;
        }
        if (!zoe_is_printable_ascii_buf(out_hdr->session_id, sid_len)) {
            return false;
        }
        out_hdr->session_id[sid_len] = '\0';
    }

    if (out_file_size != NULL) {
        *out_file_size = file_size;
    }
    return true;
}

bool zoe_pbin_read(const char *path, ZoePHeader *out_hdr, double *out_values, uint32_t max_values, uint32_t *out_n) {
    if (path == NULL || out_hdr == NULL || out_n == NULL) {
        return false;
    }
    FILE *f = fopen(path, "rb");
    if (f == NULL) {
        return false;
    }

    ZoePHeader hdr;
    uint64_t file_size = 0u;
    if (!zoe_pbin_open_and_parse_header(f, &hdr, &file_size)) {
        fclose(f);
        return false;
    }
    if (hdr.n_values > max_values || (hdr.n_values > 0u && out_values == NULL)) {
        fclose(f);
        return false;
    }

    bool ok = true;
    for (uint32_t i = 0u; i < hdr.n_values; i++) {
        uint8_t fbuf[4];
        if (fread(fbuf, 1u, 4u, f) != 4u) {
            ok = false;
            break;
        }
        float fv = zoe_read_f32_le(fbuf);
        if (!isfinite(fv) || fv < 0.0f || fv > 1.0f) {
            ok = false;
            break;
        }
        out_values[i] = (double)fv;
    }

    if (ok && fgetc(f) != EOF) {
        ok = false;
    }
    fclose(f);
    if (!ok) {
        return false;
    }

    *out_hdr = hdr;
    *out_n = hdr.n_values;
    return true;
}

bool zoe_p_write(const char *path, const ZoePHeader *hdr, const double *p_values, uint32_t n_values) {
    if (path == NULL || hdr == NULL) {
        return false;
    }
    if (hdr->p_type > (uint8_t)ZOE_PTYPE_TASK_WALK_CARRY_PLACE || hdr->rehab_phase > (uint8_t)ZOE_PHASE_LATE) {
        return false;
    }
    if (!zoe_is_printable_ascii(hdr->patient_id, ZOE_MAX_ID_LEN, NULL) ||
        !zoe_is_printable_ascii(hdr->session_id, ZOE_MAX_ID_LEN, NULL)) {
        return false;
    }
    if (n_values > 0u && p_values == NULL) {
        return false;
    }
    for (uint32_t i = 0u; i < n_values; i++) {
        if (!isfinite(p_values[i]) || p_values[i] < 0.0 || p_values[i] > 1.0) {
            return false;
        }
    }

    FILE *f = fopen(path, "wb");
    if (f == NULL) {
        return false;
    }

    bool ok = true;
    if (fprintf(f,
                "# AUTONOMY_P_LOG v1\n"
                "# p_type=%s\n"
                "# rehab_phase=%s\n"
                "# patient_id=%s\n"
                "# session_id=%s\n"
                "# count=%u\n"
                "# advisory_only=true\n"
                "# clinical_action_authorized=false\n",
                zoe_ptype_name(hdr->p_type),
                zoe_phase_name(hdr->rehab_phase),
                hdr->patient_id,
                hdr->session_id,
                (unsigned)n_values) < 0) {
        ok = false;
    }
    if (ok) {
        for (uint32_t i = 0u; i < n_values; i++) {
            if (fprintf(f, "%.8f\n", p_values[i]) < 0) {
                ok = false;
                break;
            }
        }
    }
    if (fclose(f) != 0) {
        ok = false;
    }
    return ok;
}

static char *zoe_trim_inplace(char *s) {
    while (*s == ' ' || *s == '\t' || *s == '\r' || *s == '\n') {
        s++;
    }
    size_t len = strlen(s);
    while (len > 0u && (s[len - 1u] == ' ' || s[len - 1u] == '\t' ||
                        s[len - 1u] == '\r' || s[len - 1u] == '\n')) {
        s[--len] = '\0';
    }
    return s;
}

bool zoe_p_read(const char *path, ZoePHeader *out_hdr, double *out_values, uint32_t max_values, uint32_t *out_n) {
    if (path == NULL || out_hdr == NULL || out_n == NULL) {
        return false;
    }
    FILE *f = fopen(path, "rb");
    if (f == NULL) {
        return false;
    }

    ZoePHeader hdr;
    memset(&hdr, 0, sizeof(hdr));
    hdr.p_type = (uint8_t)ZOE_PTYPE_ARM_REACH;
    hdr.rehab_phase = (uint8_t)ZOE_PHASE_UNKNOWN;

    bool has_count = false;
    uint32_t expected_count = 0u;
    uint32_t actual_count = 0u;
    char line[4096];

    if (fgets(line, (int)sizeof(line), f) == NULL) {
        fclose(f);
        return false;
    }
    size_t l1_len = strlen(line);
    if (l1_len == sizeof(line) - 1u && line[l1_len - 1u] != '\n') {
        fclose(f);
        return false;
    }
    const char *magic = "# AUTONOMY_P_LOG v1";
    size_t magic_len = strlen(magic);
    if (strncmp(line, magic, magic_len) != 0) {
        fclose(f);
        return false;
    }
    char after_magic = line[magic_len];
    if (after_magic != '\0' && after_magic != '\n' && after_magic != '\r' &&
        after_magic != ' ' && after_magic != '\t') {
        fclose(f);
        return false;
    }

    while (fgets(line, (int)sizeof(line), f) != NULL) {
        size_t len = strlen(line);
        if (len == sizeof(line) - 1u && line[len - 1u] != '\n') {
            fclose(f);
            return false;
        }
        char *trimmed = zoe_trim_inplace(line);
        if (*trimmed == '\0') {
            continue;
        }
        if (*trimmed == '#') {
            char *body = zoe_trim_inplace(trimmed + 1);
            char *eq = strchr(body, '=');
            if (eq != NULL) {
                *eq = '\0';
                char *key = zoe_trim_inplace(body);
                char *val = zoe_trim_inplace(eq + 1);
                if (strcmp(key, "p_type") == 0) {
                    if (!zoe_parse_ptype_name(val, &hdr.p_type)) {
                        fclose(f);
                        return false;
                    }
                } else if (strcmp(key, "rehab_phase") == 0) {
                    if (!zoe_parse_phase_name(val, &hdr.rehab_phase)) {
                        fclose(f);
                        return false;
                    }
                } else if (strcmp(key, "patient_id") == 0) {
                    if (!zoe_is_printable_ascii(val, ZOE_MAX_ID_LEN, NULL)) {
                        fclose(f);
                        return false;
                    }
                    snprintf(hdr.patient_id, sizeof(hdr.patient_id), "%s", val);
                } else if (strcmp(key, "session_id") == 0) {
                    if (!zoe_is_printable_ascii(val, ZOE_MAX_ID_LEN, NULL)) {
                        fclose(f);
                        return false;
                    }
                    snprintf(hdr.session_id, sizeof(hdr.session_id), "%s", val);
                } else if (strcmp(key, "count") == 0) {
                    if (*val == '\0') {
                        fclose(f);
                        return false;
                    }
                    for (size_t i = 0u; val[i] != '\0'; i++) {
                        if (val[i] < '0' || val[i] > '9') {
                            fclose(f);
                            return false;
                        }
                    }
                    errno = 0;
                    unsigned long parsed = strtoul(val, NULL, 10);
                    if (errno != 0 || parsed > (unsigned long)UINT32_MAX) {
                        fclose(f);
                        return false;
                    }
                    expected_count = (uint32_t)parsed;
                    has_count = true;
                }
            }
            continue;
        }

        errno = 0;
        char *endptr = NULL;
        double dv = strtod(trimmed, &endptr);
        if (errno == ERANGE && !isfinite(dv)) {
            fclose(f);
            return false;
        }
        if (endptr == trimmed || *endptr != '\0' || !isfinite(dv) || dv < 0.0 || dv > 1.0) {
            fclose(f);
            return false;
        }
        if (actual_count >= max_values || out_values == NULL) {
            fclose(f);
            return false;
        }
        out_values[actual_count++] = dv;
    }

    fclose(f);
    if (has_count && actual_count != expected_count) {
        return false;
    }
    hdr.n_values = actual_count;
    *out_hdr = hdr;
    *out_n = actual_count;
    return true;
}

/* ---------------- Zero-Heap Fixed-Point Autocon (PL/M-80 Parity) ---------------- */

bool zoe_parse_scaled(const char *line, bool *is_skipped, uint32_t *out_scaled) {
    if (line == NULL || is_skipped == NULL || out_scaled == NULL) {
        return false;
    }
    const char *p = line;
    while (*p == ' ' || *p == '\t') {
        p++;
    }
    const char *end = p;
    while (*end != '\0' && *end != '\r' && *end != '\n') {
        end++;
    }
    while (end > p && (end[-1] == ' ' || end[-1] == '\t')) {
        end--;
    }

    if (p == end || *p == '#') {
        *is_skipped = true;
        *out_scaled = 0u;
        return true;
    }

    *is_skipped = false;
    char int_ch = *p++;
    if (int_ch != '0' && int_ch != '1') {
        return false;
    }
    uint32_t v = (int_ch == '1') ? 10000u : 0u;

    if (p < end) {
        if (*p != '.') {
            return false;
        }
        p++;
        uint32_t frac = 0u;
        uint32_t frac_digits = 0u;
        uint32_t total_frac = 0u;
        char d5 = '0';

        while (p < end) {
            char ch = *p++;
            if (ch < '0' || ch > '9') {
                return false;
            }
            if (int_ch == '1' && ch != '0') {
                return false;
            }
            if (total_frac < 4u) {
                frac = frac * 10u + (uint32_t)(ch - '0');
                frac_digits++;
            } else if (total_frac == 4u) {
                d5 = ch;
            }
            total_frac++;
        }
        if (total_frac == 0u) {
            return false;
        }

        while (frac_digits < 4u) {
            frac *= 10u;
            frac_digits++;
        }

        if (int_ch == '0') {
            v = frac;
            if (d5 >= '5' && v < 10000u) {
                v += 1u;
            }
        }
    }

    *out_scaled = v;
    return true;
}

void zoe_autocon_init(ZoeAutoconStats *st) {
    if (st == NULL) {
        return;
    }
    memset(st, 0, sizeof(*st));
    st->min_p = 10000u;
    st->max_p = 0u;
    st->advisory_only = true;
    st->clinical_action_authorized = false;
}

void zoe_autocon_feed(ZoeAutoconStats *st, uint32_t scaled_val) {
    if (st == NULL) {
        return;
    }
    if (scaled_val > 10000u) {
        scaled_val = 10000u;
    }
    if (st->n == 0u || scaled_val < st->min_p) {
        st->min_p = scaled_val;
    }
    if (st->n == 0u || scaled_val > st->max_p) {
        st->max_p = scaled_val;
    }
    st->n++;
    st->sum_scaled += (uint64_t)scaled_val;
    if (scaled_val > 5000u) {
        st->cnt_050++;
    }
    if (scaled_val > 7000u) {
        st->cnt_070++;
    }
    if (scaled_val > 8500u) {
        st->cnt_085++;
    }
    uint32_t bin = (scaled_val >= 10000u) ? 9u : (scaled_val / 1000u);
    st->hist[bin]++;
}

void zoe_autocon_finalize(ZoeAutoconStats *st) {
    if (st == NULL) {
        return;
    }
    st->advisory_only = true;
    st->clinical_action_authorized = false;
    if (st->n == 0u) {
        st->min_p = 0u;
        st->max_p = 0u;
        st->mean_p = 0u;
        st->a_050 = 0u;
        st->a_070 = 0u;
        st->a_085 = 0u;
        return;
    }
    st->mean_p = (uint32_t)(st->sum_scaled / (uint64_t)st->n);
    st->a_050 = (uint32_t)(((uint64_t)st->cnt_050 * 10000ULL) / (uint64_t)st->n);
    st->a_070 = (uint32_t)(((uint64_t)st->cnt_070 * 10000ULL) / (uint64_t)st->n);
    st->a_085 = (uint32_t)(((uint64_t)st->cnt_085 * 10000ULL) / (uint64_t)st->n);
}

uint32_t zoe_autocon_compute_k_uniform(const ZoeAutoconStats *st) {
    if (st == NULL || st->n == 0u) {
        return 0u;
    }
    return st->mean_p;
}

static bool zoe_has_pbin_ext(const char *path) {
    size_t len = strlen(path);
    if (len < 5u) {
        return false;
    }
    const char *ext = path + (len - 5u);
    return (ext[0] == '.' &&
            (ext[1] == 'p' || ext[1] == 'P') &&
            (ext[2] == 'b' || ext[2] == 'B') &&
            (ext[3] == 'i' || ext[3] == 'I') &&
            (ext[4] == 'n' || ext[4] == 'N'));
}

bool zoe_autocon_run_file(const char *path, ZoeAutoconStats *out_stats) {
    if (path == NULL || out_stats == NULL) {
        return false;
    }
    zoe_autocon_init(out_stats);

    FILE *f = fopen(path, "rb");
    if (f == NULL) {
        return false;
    }

    uint8_t magic[4] = {0, 0, 0, 0};
    size_t mread = fread(magic, 1u, 4u, f);
    bool is_apbf = (mread == 4u &&
                    magic[0] == (uint8_t)ZOE_PBIN_MAGIC_0 &&
                    magic[1] == (uint8_t)ZOE_PBIN_MAGIC_1 &&
                    magic[2] == (uint8_t)ZOE_PBIN_MAGIC_2 &&
                    magic[3] == (uint8_t)ZOE_PBIN_MAGIC_3);
    if (fseek(f, 0L, SEEK_SET) != 0) {
        fclose(f);
        return false;
    }

    if (is_apbf || zoe_has_pbin_ext(path)) {
        ZoePHeader hdr;
        uint64_t file_size = 0u;
        if (!zoe_pbin_open_and_parse_header(f, &hdr, &file_size)) {
            fclose(f);
            return false;
        }
        bool ok = true;
        for (uint32_t i = 0u; i < hdr.n_values; i++) {
            uint8_t fbuf[4];
            if (fread(fbuf, 1u, 4u, f) != 4u) {
                ok = false;
                break;
            }
            float fv = zoe_read_f32_le(fbuf);
            if (!isfinite(fv) || fv < 0.0f || fv > 1.0f) {
                ok = false;
                break;
            }
            double sd = floor((double)fv * 10000.0 + 0.5);
            if (sd < 0.0) {
                sd = 0.0;
            }
            if (sd > 10000.0) {
                sd = 10000.0;
            }
            zoe_autocon_feed(out_stats, (uint32_t)sd);
        }
        if (ok && fgetc(f) != EOF) {
            ok = false;
        }
        fclose(f);
        if (!ok) {
            return false;
        }
        zoe_autocon_finalize(out_stats);
        return true;
    }

    char line[4096];
    while (fgets(line, (int)sizeof(line), f) != NULL) {
        size_t len = strlen(line);
        if (len == sizeof(line) - 1u && line[len - 1u] != '\n') {
            fclose(f);
            return false;
        }
        bool skipped = false;
        uint32_t scaled = 0u;
        if (!zoe_parse_scaled(line, &skipped, &scaled)) {
            fclose(f);
            return false;
        }
        if (!skipped) {
            zoe_autocon_feed(out_stats, scaled);
        }
    }

    fclose(f);
    zoe_autocon_finalize(out_stats);
    return true;
}
