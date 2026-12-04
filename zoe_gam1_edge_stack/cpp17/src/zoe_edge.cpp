#include "zoe_edge.hpp"

#include <algorithm>
#include <cctype>
#include <cerrno>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <limits>
#include <sstream>

namespace zoe_edge {

namespace {

RehabPhase effective_phase(RehabPhase phase) {
  uint8_t raw = static_cast<uint8_t>(phase);
  if (raw == 0 || raw > 3) {
    return RehabPhase::Early;
  }
  return phase;
}

bool is_printable_ascii(const std::string& s) {
  for (unsigned char c : s) {
    if (c < 0x20 || c > 0x7E) {
      return false;
    }
  }
  return true;
}

std::string trim_ws(const std::string& s) {
  std::size_t start = 0;
  while (start < s.size() && (s[start] == ' ' || s[start] == '\t' || s[start] == '\r' || s[start] == '\n')) {
    ++start;
  }
  std::size_t end = s.size();
  while (end > start && (s[end - 1] == ' ' || s[end - 1] == '\t' || s[end - 1] == '\r' || s[end - 1] == '\n')) {
    --end;
  }
  return s.substr(start, end - start);
}

bool parse_strict_decimal_double(const std::string& token, double& out) {
  if (token.empty()) {
    return false;
  }
  for (unsigned char c : token) {
    if (!(std::isdigit(c) || c == '.' || c == '+' || c == '-' || c == 'e' || c == 'E')) {
      return false;
    }
  }
  char* endptr = nullptr;
  double val = std::strtod(token.c_str(), &endptr);
  if (endptr == token.c_str() || *endptr != '\0') {
    return false;
  }
  if (!std::isfinite(val)) {
    return false;
  }
  out = val;
  return true;
}

bool parse_strict_u64(const std::string& token, uint64_t& out) {
  if (token.empty()) {
    return false;
  }
  for (unsigned char c : token) {
    if (!std::isdigit(c)) {
      return false;
    }
  }
  errno = 0;
  char* endptr = nullptr;
  unsigned long long val = std::strtoull(token.c_str(), &endptr, 10);
  if (errno == ERANGE || endptr == token.c_str() || *endptr != '\0') {
    return false;
  }
  out = static_cast<uint64_t>(val);
  return true;
}

uint32_t read_u32_le(const uint8_t* p) {
  return static_cast<uint32_t>(p[0]) |
         (static_cast<uint32_t>(p[1]) << 8) |
         (static_cast<uint32_t>(p[2]) << 16) |
         (static_cast<uint32_t>(p[3]) << 24);
}

void write_u32_le(uint8_t* p, uint32_t v) {
  p[0] = static_cast<uint8_t>(v & 0xFFu);
  p[1] = static_cast<uint8_t>((v >> 8) & 0xFFu);
  p[2] = static_cast<uint8_t>((v >> 16) & 0xFFu);
  p[3] = static_cast<uint8_t>((v >> 24) & 0xFFu);
}

double logistic_sig(double x, double center, double steep) {
  return 1.0 / (1.0 + std::exp(-steep * (x - center)));
}

double logistic_kernel_phi(double tau, double center, double steep, double floor_w) {
  double s0 = logistic_sig(0.0, center, steep);
  double s1 = logistic_sig(1.0, center, steep);
  double span = s1 - s0;
  double x = clamp01(tau);
  return floor_w * x + (1.0 - floor_w) * ((logistic_sig(x, center, steep) - s0) / span);
}

double logistic_kernel_phi_prime(double tau, double center, double steep, double floor_w) {
  if (tau < 0.0 || tau > 1.0) {
    return 0.0;
  }
  double s0 = logistic_sig(0.0, center, steep);
  double s1 = logistic_sig(1.0, center, steep);
  double span = s1 - s0;
  double st = logistic_sig(tau, center, steep);
  return floor_w + (1.0 - floor_w) * ((steep * st * (1.0 - st)) / span);
}

}  // namespace

double clamp01(double x) {
  if (x < 0.0) {
    return 0.0;
  }
  if (x > 1.0) {
    return 1.0;
  }
  return x;
}

double clamp_range(double x, double lo, double hi) {
  if (x < lo) {
    return lo;
  }
  if (x > hi) {
    return hi;
  }
  return x;
}

std::size_t window_size_for_modality(PType modality) {
  switch (modality) {
    case PType::ArmReach:
    case PType::WcDrive:
      return 10;
    case PType::KneeGait:
    case PType::AnkleGait:
    case PType::TaskWalkCarryPlace:
    default:
      return 20;
  }
}

ScoreResult score_knee(const KneeGaitEpisode& ep) {
  ScoreResult res;
  bool all_finite = std::isfinite(ep.stance_stability) &&
                    std::isfinite(ep.swing_flexion_score) &&
                    std::isfinite(ep.user_torque_share) &&
                    std::isfinite(ep.m_star) &&
                    std::isfinite(ep.symmetry) &&
                    std::isfinite(ep.comfort) &&
                    std::isfinite(ep.max_assist_torque) &&
                    std::isfinite(ep.pain);
  if (!ep.valid_sensors || !all_finite || ep.max_assist_torque < 0.0) {
    return res;
  }

  double s_stance = clamp01(ep.stance_stability);
  double s_flex = clamp01(ep.swing_flexion_score);
  double s_effort = std::exp(-std::fabs(clamp01(ep.user_torque_share) - clamp01(ep.m_star)) / 0.22);
  double s_sym = clamp01(ep.symmetry);
  double s_comfort = 0.5 * clamp01(ep.comfort) + 0.5 * (1.0 - clamp01(ep.pain));

  RehabPhase phase = effective_phase(ep.rehab_phase);
  double linear_p = 0.0;
  if (phase == RehabPhase::Middle) {
    linear_p = 0.25 * s_stance + 0.22 * s_flex + 0.20 * s_effort + 0.20 * s_sym + 0.13 * s_comfort;
  } else if (phase == RehabPhase::Late) {
    linear_p = 0.25 * s_stance + 0.22 * s_flex + 0.23 * s_effort + 0.20 * s_sym + 0.10 * s_comfort;
  } else {
    linear_p = 0.25 * s_stance + 0.20 * s_flex + 0.15 * s_effort + 0.20 * s_sym + 0.20 * s_comfort;
  }

  bool instab = (ep.stumble_event || ep.overload_event);
  double gate = 0.0;
  if (!instab) {
    double excess_t = (ep.max_assist_torque > 0.65) ? (ep.max_assist_torque - 0.65) : 0.0;
    double pain_c = clamp01(ep.pain);
    double pain_gate = (pain_c <= 0.60) ? 1.0 : clamp01((1.0 - pain_c) / 0.40);
    double torque_gate = (excess_t <= 0.20) ? 1.0 : std::exp(-(excess_t - 0.20) / 0.15);
    gate = pain_gate * torque_gate;
  }

  res.valid = true;
  res.linear_p = linear_p;
  res.gate = gate;
  res.p = clamp01(linear_p * gate);
  res.instability_event = instab;
  res.status = "ok";
  return res;
}

ScoreResult score_ankle(const AnkleGaitEpisode& ep) {
  ScoreResult res;
  bool all_finite = std::isfinite(ep.toe_clearance_score) &&
                    std::isfinite(ep.pushoff_timing_score) &&
                    std::isfinite(ep.user_torque_share) &&
                    std::isfinite(ep.m_star) &&
                    std::isfinite(ep.joint_load_norm) &&
                    std::isfinite(ep.comfort) &&
                    std::isfinite(ep.pain);
  if (!ep.valid_sensors || !all_finite || ep.joint_load_norm < 0.0) {
    return res;
  }

  double s_clear = clamp01(ep.toe_clearance_score);
  double s_push = clamp01(ep.pushoff_timing_score);
  double s_effort = std::exp(-std::fabs(clamp01(ep.user_torque_share) - clamp01(ep.m_star)) / 0.22);
  double excess_load = (ep.joint_load_norm > 0.65) ? (ep.joint_load_norm - 0.65) : 0.0;
  double s_load = std::exp(-excess_load / 0.20);
  double s_comfort = 0.5 * clamp01(ep.comfort) + 0.5 * (1.0 - clamp01(ep.pain));

  RehabPhase phase = effective_phase(ep.rehab_phase);
  double linear_p = 0.0;
  if (phase == RehabPhase::Middle) {
    linear_p = 0.28 * s_clear + 0.25 * s_push + 0.20 * s_effort + 0.15 * s_load + 0.12 * s_comfort;
  } else if (phase == RehabPhase::Late) {
    linear_p = 0.28 * s_clear + 0.27 * s_push + 0.22 * s_effort + 0.13 * s_load + 0.10 * s_comfort;
  } else {
    linear_p = 0.28 * s_clear + 0.22 * s_push + 0.15 * s_effort + 0.15 * s_load + 0.20 * s_comfort;
  }

  bool instab = (ep.drop_foot_catch || ep.overload_event);
  double gate = 0.0;
  if (!instab) {
    double pain_c = clamp01(ep.pain);
    double pain_gate = (pain_c <= 0.60) ? 1.0 : clamp01((1.0 - pain_c) / 0.40);
    double load_gate = (excess_load <= 0.20) ? 1.0 : std::exp(-(excess_load - 0.20) / 0.15);
    gate = pain_gate * load_gate;
  }

  res.valid = true;
  res.linear_p = linear_p;
  res.gate = gate;
  res.p = clamp01(linear_p * gate);
  res.instability_event = instab;
  res.status = "ok";
  return res;
}

ScoreResult score_arm(const ArmReachEpisode& ep) {
  ScoreResult res;
  bool all_finite = std::isfinite(ep.endpoint_error_cm) &&
                    std::isfinite(ep.smoothness) &&
                    std::isfinite(ep.user_force_share) &&
                    std::isfinite(ep.m_star) &&
                    std::isfinite(ep.compensation) &&
                    std::isfinite(ep.max_assist_torque) &&
                    std::isfinite(ep.comfort) &&
                    std::isfinite(ep.pain);
  if (!ep.valid_sensors || !all_finite || ep.endpoint_error_cm < 0.0 || ep.max_assist_torque < 0.0) {
    return res;
  }

  double succ = ep.task_success ? 1.0 : 0.0;
  double endpoint_acc = std::exp(-ep.endpoint_error_cm / 2.0);
  double task_score = 0.5 * succ + 0.5 * endpoint_acc;
  double smooth_score = clamp01(ep.smoothness);
  double effort_balance = std::exp(-std::fabs(clamp01(ep.user_force_share) - clamp01(ep.m_star)) / 0.22);
  double comp_control = 1.0 - clamp01(ep.compensation);
  double excess_t = (ep.max_assist_torque > 0.65) ? (ep.max_assist_torque - 0.65) : 0.0;
  double load_safety = std::exp(-excess_t / 0.20);
  double comfort_pain = 0.5 * clamp01(ep.comfort) + 0.5 * (1.0 - clamp01(ep.pain));

  RehabPhase phase = effective_phase(ep.rehab_phase);
  double linear_p = 0.0;
  if (phase == RehabPhase::Middle) {
    linear_p = 0.28 * task_score + 0.15 * smooth_score + 0.18 * effort_balance +
               0.15 * comp_control + 0.10 * load_safety + 0.14 * comfort_pain;
  } else if (phase == RehabPhase::Late) {
    linear_p = 0.30 * task_score + 0.15 * smooth_score + 0.20 * effort_balance +
               0.15 * comp_control + 0.10 * load_safety + 0.10 * comfort_pain;
  } else {
    linear_p = 0.25 * task_score + 0.15 * smooth_score + 0.15 * effort_balance +
               0.15 * comp_control + 0.10 * load_safety + 0.20 * comfort_pain;
  }

  double gate = 1.0;
  if (ep.abort_event) {
    gate = 0.0;
  } else if (ep.safety_gate_enabled) {
    double pain_c = clamp01(ep.pain);
    double pain_gate = (pain_c <= 0.60) ? 1.0 : clamp01((1.0 - pain_c) / 0.40);
    double torque_gate = (excess_t <= 0.20) ? 1.0 : std::exp(-(excess_t - 0.20) / 0.15);
    gate = pain_gate * torque_gate;
  }

  res.valid = true;
  res.linear_p = linear_p;
  res.gate = gate;
  res.p = clamp01(linear_p * gate);
  res.instability_event = ep.abort_event;
  res.status = "ok";
  return res;
}

WcScoreResult score_wc(const WheelchairEpisode& ep) {
  WcScoreResult res;
  bool all_finite = std::isfinite(ep.distance_m) &&
                    std::isfinite(ep.duration_s) &&
                    std::isfinite(ep.path_deviation_m) &&
                    std::isfinite(ep.comfort) &&
                    std::isfinite(ep.anxiety) &&
                    std::isfinite(ep.fatigue);
  bool counts_valid = (ep.n_stops >= 0) &&
                      (ep.n_jerky_events >= 0) &&
                      (ep.collisions >= 0) &&
                      (ep.near_collisions >= 0) &&
                      (ep.therapist_interventions >= 0) &&
                      (ep.avoidance_triggers >= 0);
  if (!ep.valid_sensors || !all_finite || !counts_valid ||
      ep.duration_s <= 0.0 || ep.distance_m < 0.0 || ep.path_deviation_m < 0.0) {
    return res;
  }

  double succ = ep.task_success ? 1.0 : 0.0;
  double path_acc = std::exp(-ep.path_deviation_m / 0.50);
  double task_score = 0.50 * succ + 0.50 * path_acc;

  double safety_score = 0.0;
  if (ep.collisions == 0) {
    safety_score = std::exp(-(0.35 * static_cast<double>(ep.near_collisions) +
                              0.50 * static_cast<double>(ep.therapist_interventions) +
                              0.15 * static_cast<double>(ep.avoidance_triggers)));
  }

  double dist_scale = ((ep.distance_m > 1.0) ? ep.distance_m : 1.0) / 10.0;
  double stops_per_10m = static_cast<double>(ep.n_stops) / dist_scale;
  double jerks_per_10m = static_cast<double>(ep.n_jerky_events) / dist_scale;
  double smooth_score = std::exp(-(0.35 * stops_per_10m + 0.65 * jerks_per_10m) / 2.0);

  double dur_min = (ep.duration_s > 60.0) ? (ep.duration_s / 60.0) : 1.0;
  double assist_burden = (static_cast<double>(ep.therapist_interventions) +
                          0.5 * static_cast<double>(ep.avoidance_triggers)) /
                         dur_min;
  double aut_bal = std::exp(-assist_burden / 1.5);
  double comfort_score = 0.40 * clamp01(ep.comfort) +
                         0.30 * (1.0 - clamp01(ep.anxiety)) +
                         0.30 * (1.0 - clamp01(ep.fatigue));

  RehabPhase phase = effective_phase(ep.rehab_phase);
  double linear_p = 0.0;
  if (phase == RehabPhase::Middle) {
    linear_p = 0.25 * task_score + 0.25 * safety_score + 0.18 * smooth_score +
               0.17 * aut_bal + 0.15 * comfort_score;
  } else if (phase == RehabPhase::Late) {
    linear_p = 0.30 * task_score + 0.22 * safety_score + 0.18 * smooth_score +
               0.20 * aut_bal + 0.10 * comfort_score;
  } else {
    linear_p = 0.20 * task_score + 0.30 * safety_score + 0.15 * smooth_score +
               0.15 * aut_bal + 0.20 * comfort_score;
  }

  res.valid = true;
  res.linear_p = linear_p;
  res.safety_score = safety_score;
  if (ep.collisions > 0) {
    res.gate = 0.0;
    res.p = 0.0;
    res.instability_event = true;
  } else {
    res.gate = 1.0;
    res.p = clamp01(linear_p);
    res.instability_event = false;
  }
  res.status = "ok";
  return res;
}

CoupledScoreResult score_coupled(const CoupledAdlInput& in) {
  CoupledScoreResult res;
  bool all_finite = std::isfinite(in.p_knee) &&
                    std::isfinite(in.p_ankle) &&
                    std::isfinite(in.p_arm) &&
                    std::isfinite(in.lambda);
  if (!in.valid_sensors || !in.valid_knee || !in.valid_ankle || !in.valid_arm || !all_finite) {
    return res;
  }

  double v0 = clamp01(in.p_knee);
  double v1 = clamp01(in.p_ankle);
  double v2 = clamp01(in.p_arm);

  double min_v = v0;
  uint8_t weakest = 0;
  if (v0 <= v1 && v0 <= v2) {
    min_v = v0;
    weakest = 0;
  } else if (v1 <= v2) {
    min_v = v1;
    weakest = 1;
  } else {
    min_v = v2;
    weakest = 2;
  }

  res.valid = true;
  res.weakest_limb = weakest;
  res.status = "ok";

  if (min_v <= 0.001) {
    res.p = 0.0;
    res.instability_event = true;
  } else {
    double geom = std::pow(v0 * v1 * v2, 1.0 / 3.0);
    double lam = clamp01(in.lambda);
    res.p = clamp01(std::pow(min_v, lam) * std::pow(geom, 1.0 - lam));
    res.instability_event = false;
  }
  return res;
}

double kernel_phi(RehabPhase phase, bool uniform, double tau) {
  if (!std::isfinite(tau)) {
    return 0.0;
  }
  if (uniform) {
    return clamp01(tau);
  }
  RehabPhase eff = effective_phase(phase);
  if (eff == RehabPhase::Early) {
    return logistic_kernel_phi(tau, 0.68, 6.5, 0.25);
  }
  if (eff == RehabPhase::Middle) {
    return logistic_kernel_phi(tau, 0.76, 7.0, 0.22);
  }
  // Late phase
  const double tau0 = 0.55;
  const double power = 2.6;
  const double floor_w = 0.20;
  const double span = 0.45;
  double x = clamp01(tau);
  double tail = (x > tau0) ? std::pow((x - tau0) / span, power) : 0.0;
  return floor_w * x + (1.0 - floor_w) * tail;
}

double kernel_phi_prime(RehabPhase phase, bool uniform, double tau) {
  if (!std::isfinite(tau)) {
    return 0.0;
  }
  if (uniform) {
    return (tau >= 0.0 && tau <= 1.0) ? 1.0 : 0.0;
  }
  RehabPhase eff = effective_phase(phase);
  if (eff == RehabPhase::Early) {
    return logistic_kernel_phi_prime(tau, 0.68, 6.5, 0.25);
  }
  if (eff == RehabPhase::Middle) {
    return logistic_kernel_phi_prime(tau, 0.76, 7.0, 0.22);
  }
  if (tau < 0.0 || tau > 1.0) {
    return 0.0;
  }
  const double tau0 = 0.55;
  const double power = 2.6;
  const double floor_w = 0.20;
  const double span = 0.45;
  if (tau <= tau0) {
    return floor_w;
  }
  return floor_w + (1.0 - floor_w) * (power / span) * std::pow((tau - tau0) / span, power - 1.0);
}

SliceSummary summarize_slice(const std::vector<SliceItem>& items,
                             RehabPhase phase,
                             bool uniform) {
  SliceSummary summary;
  summary.n_total = items.size();

  double sum_p = 0.0;
  double sum_phi = 0.0;
  std::size_t c50 = 0;
  std::size_t c70 = 0;
  std::size_t c85 = 0;

  for (const auto& item : items) {
    if (!item.valid || !std::isfinite(item.p) || item.p < 0.0 || item.p > 1.0) {
      ++summary.incomplete_count;
      continue;
    }
    ++summary.n_valid;
    sum_p += item.p;
    sum_phi += kernel_phi(phase, uniform, item.p);
    if (item.p > 0.50) {
      ++c50;
    }
    if (item.p > 0.70) {
      ++c70;
    }
    if (item.p > 0.85) {
      ++c85;
    }
  }

  if (summary.n_valid > 0 && summary.n_total > 0) {
    double nv = static_cast<double>(summary.n_valid);
    summary.valid_coverage = nv / static_cast<double>(summary.n_total);
    summary.mean_p = sum_p / nv;
    summary.k_phi = sum_phi / nv;
    summary.a50 = static_cast<double>(c50) / nv;
    summary.a70 = static_cast<double>(c70) / nv;
    summary.a85 = static_cast<double>(c85) / nv;
  }

  summary.data_incomplete = (summary.incomplete_count > 0 || summary.n_valid == 0);
  summary.status = summary.data_incomplete ? "data incomplete" : "ok";
  return summary;
}

SlidingRingBuffer::SlidingRingBuffer(PType modality) {
  reset(modality);
}

void SlidingRingBuffer::reset(PType modality) {
  modality_ = modality;
  window_size_ = window_size_for_modality(modality);
  head_idx_ = 0;
  count_ = 0;
  incomplete_count_ = 0;
  last_incomplete_ = false;
  latest_instability_ = false;
  p_slots_.fill(0.0);
  instab_slots_.fill(false);
}

void SlidingRingBuffer::push(double p, bool instability_event, bool valid_sensors) {
  if (!valid_sensors || !std::isfinite(p) || p < 0.0 || p > 1.0) {
    ++incomplete_count_;
    last_incomplete_ = true;
    return;
  }

  p_slots_[head_idx_] = p;
  instab_slots_[head_idx_] = instability_event;
  head_idx_ = (head_idx_ + 1) % window_size_;
  if (count_ < window_size_) {
    ++count_;
  }
  latest_instability_ = instability_event;
  last_incomplete_ = false;
}

RingBufferState SlidingRingBuffer::state() const {
  RingBufferState st;
  st.modality = modality_;
  st.window_size = window_size_;
  st.count = count_;
  st.incomplete_count = incomplete_count_;
  st.warmed_up = (count_ >= (window_size_ / 2));
  st.last_incomplete = last_incomplete_;
  st.latest_instability = latest_instability_;

  if (count_ > 0) {
    std::size_t c50 = 0;
    std::size_t c70 = 0;
    std::size_t c85 = 0;
    for (std::size_t i = 0; i < count_; ++i) {
      std::size_t idx = (head_idx_ + window_size_ - 1 - i) % window_size_;
      double v = p_slots_[idx];
      if (v > 0.50) {
        ++c50;
      }
      if (v > 0.70) {
        ++c70;
      }
      if (v > 0.85) {
        ++c85;
      }
      if (i < 10 && instab_slots_[idx]) {
        ++st.instability_last_10;
      }
    }
    double dc = static_cast<double>(count_);
    st.a50_w = static_cast<double>(c50) / dc;
    st.a70_w = static_cast<double>(c70) / dc;
    st.a85_w = static_cast<double>(c85) / dc;
  }

  // SAFETY evaluated immediately even before warm-up
  if (count_ > 0 && (st.latest_instability || st.instability_last_10 >= 2 || st.a50_w < 0.40)) {
    st.safety = AdvisoryLevel::Red;
  } else if (count_ > 0 && (st.instability_last_10 == 1 || st.a50_w < 0.60)) {
    st.safety = AdvisoryLevel::Yellow;
  } else {
    st.safety = AdvisoryLevel::Green;
  }

  // QUALITY gated by warmed_up
  if (!st.warmed_up) {
    st.quality = AdvisoryLevel::Green;
  } else if (st.a70_w < 0.30) {
    st.quality = AdvisoryLevel::Red;
  } else if (st.a70_w < 0.65) {
    st.quality = AdvisoryLevel::Yellow;
  } else {
    st.quality = AdvisoryLevel::Green;
  }

  // PROGRESSION gated by warmed_up
  if (!st.warmed_up) {
    st.progression = AdvisoryLevel::Green;
  } else if (st.safety == AdvisoryLevel::Red || st.a70_w < 0.30) {
    st.progression = AdvisoryLevel::Red;
  } else if (st.safety == AdvisoryLevel::Green && st.a70_w >= 0.65 && st.a85_w >= 0.25) {
    st.progression = AdvisoryLevel::Green;
  } else {
    st.progression = AdvisoryLevel::Yellow;
  }

  return st;
}

RuleEngineResult evaluate_rules(PType modality,
                                const std::vector<SessionSummary>& sessions,
                                uint32_t days_without_major_instability) {
  RuleEngineResult res;
  const std::size_t m = sessions.size();
  if (m == 0) {
    return res;
  }

  const SessionSummary& latest = sessions[m - 1];

  // S1: Acute safety drop
  res.s1 = (latest.instability_count >= 2) ||
           (latest.aborts >= 1) ||
           (latest.a50 < 0.40) ||
           (latest.mean_pain > 0.60) ||
           (m >= 2 && (sessions[m - 2].a50 - latest.a50) >= 0.25);

  // S2: Persistent low safety
  uint64_t total_n_valid = 0;
  double weighted_a50_sum = 0.0;
  for (const auto& s : sessions) {
    total_n_valid += static_cast<uint64_t>(s.n_valid);
    weighted_a50_sum += static_cast<double>(s.n_valid) * s.a50;
  }
  double pooled_a50 = (total_n_valid > 0) ? (weighted_a50_sum / static_cast<double>(total_n_valid)) : 0.0;
  double s2_threshold = (modality == PType::ArmReach || modality == PType::WcDrive) ? 0.50 : 0.60;
  res.s2 = (total_n_valid > 100) && (pooled_a50 < s2_threshold);

  // Q1: Early low mid-bar
  bool is_early_or_unknown = (latest.rehab_phase == RehabPhase::Early ||
                              latest.rehab_phase == RehabPhase::Unknown ||
                              static_cast<uint8_t>(latest.rehab_phase) > 3);
  if (is_early_or_unknown && m >= 2) {
    if (sessions[m - 1].a70 < 0.30 && sessions[m - 2].a70 < 0.30 &&
        std::fabs(sessions[m - 1].a70 - sessions[m - 2].a70) < 0.05) {
      res.q1 = true;
    }
  }

  // Q2: Late plateau
  if (latest.rehab_phase == RehabPhase::Late && m >= 4) {
    bool all_plateau = true;
    for (std::size_t i = m - 4; i < m; ++i) {
      if (!(sessions[i].a70 >= 0.50 && sessions[i].a70 <= 0.70 && sessions[i].a85 < 0.20)) {
        all_plateau = false;
        break;
      }
    }
    res.q2 = all_plateau;
  }

  // P1: Device progression
  if (!res.s1 && !res.s2 && m >= 3) {
    bool all_p1 = true;
    for (std::size_t i = m - 3; i < m; ++i) {
      if (!(sessions[i].a70 > 0.70 && sessions[i].a85 > 0.30)) {
        all_p1 = false;
        break;
      }
    }
    res.p1 = all_p1;
  }

  // P2: Phase shift + Conjunctive Advancement Gate
  if (!res.s1 && !res.s2 && m >= 2) {
    bool gate_ok = true;
    for (std::size_t i = m - 2; i < m; ++i) {
      if (!(sessions[i].a70 >= 0.65 && sessions[i].mean_pain <= 0.20 && sessions[i].aborts == 0)) {
        gate_ok = false;
        break;
      }
    }
    res.conjunctive_gate_passed = gate_ok;
    res.p2 = gate_ok && is_early_or_unknown;
  }

  // P3: Functional walk_carry_place progression
  if (modality == PType::TaskWalkCarryPlace) {
    res.p3 = (!res.s1 && !res.s2) &&
             (days_without_major_instability >= 14) &&
             (latest.a70 > 0.60) &&
             (latest.instability_count == 0) &&
             (latest.aborts == 0);
  } else {
    res.p3 = false;
  }

  return res;
}

const char* p_type_to_string(PType p_type) {
  switch (p_type) {
    case PType::KneeGait:
      return "knee_gait";
    case PType::AnkleGait:
      return "ankle_gait";
    case PType::ArmReach:
      return "arm_reach";
    case PType::WcDrive:
      return "wc_drive";
    case PType::TaskWalkCarryPlace:
      return "task_walk_carry_place";
  }
  return "arm_reach";
}

bool parse_p_type(const std::string& s, PType& out) {
  std::string t = trim_ws(s);
  if (t == "knee_gait" || t == "0") {
    out = PType::KneeGait;
    return true;
  }
  if (t == "ankle_gait" || t == "1") {
    out = PType::AnkleGait;
    return true;
  }
  if (t == "arm_reach" || t == "2") {
    out = PType::ArmReach;
    return true;
  }
  if (t == "wc_drive" || t == "3") {
    out = PType::WcDrive;
    return true;
  }
  if (t == "task_walk_carry_place" || t == "4") {
    out = PType::TaskWalkCarryPlace;
    return true;
  }
  return false;
}

const char* rehab_phase_to_string(RehabPhase phase) {
  switch (phase) {
    case RehabPhase::Unknown:
      return "unknown";
    case RehabPhase::Early:
      return "early";
    case RehabPhase::Middle:
      return "middle";
    case RehabPhase::Late:
      return "late";
  }
  return "unknown";
}

bool parse_rehab_phase(const std::string& s, RehabPhase& out) {
  std::string t = trim_ws(s);
  if (t == "unknown" || t == "0") {
    out = RehabPhase::Unknown;
    return true;
  }
  if (t == "early" || t == "1") {
    out = RehabPhase::Early;
    return true;
  }
  if (t == "middle" || t == "2") {
    out = RehabPhase::Middle;
    return true;
  }
  if (t == "late" || t == "3") {
    out = RehabPhase::Late;
    return true;
  }
  return false;
}

bool serialize_pbin(const PData& data, std::vector<uint8_t>& out_bytes, std::string& err) {
  out_bytes.clear();
  uint8_t pt = static_cast<uint8_t>(data.p_type);
  uint8_t ph = static_cast<uint8_t>(data.rehab_phase);
  if (pt > 4) {
    err = "invalid p_type";
    return false;
  }
  if (ph > 3) {
    err = "invalid rehab_phase";
    return false;
  }
  if (data.patient_id.size() > kMaxIdLength || !is_printable_ascii(data.patient_id)) {
    err = "invalid patient_id";
    return false;
  }
  if (data.session_id.size() > kMaxIdLength || !is_printable_ascii(data.session_id)) {
    err = "invalid session_id";
    return false;
  }
  if (data.p_values.size() > std::numeric_limits<uint32_t>::max()) {
    err = "p_values exceeds uint32 max";
    return false;
  }

  const uint32_t n = static_cast<uint32_t>(data.p_values.size());
  const std::size_t pid_len = data.patient_id.size();
  const std::size_t sid_len = data.session_id.size();
  const uint64_t total_len_64 = 14ULL + pid_len + sid_len + 4ULL * static_cast<uint64_t>(n);
  if (total_len_64 > std::numeric_limits<std::size_t>::max()) {
    err = "buffer size overflow";
    return false;
  }

  std::vector<uint8_t> buf(static_cast<std::size_t>(total_len_64), 0);
  buf[0] = 'A';
  buf[1] = 'P';
  buf[2] = 'B';
  buf[3] = 'F';
  buf[4] = kPbinVersion;
  buf[5] = pt;
  buf[6] = ph;
  buf[7] = 0x00;
  write_u32_le(&buf[8], n);
  buf[12] = static_cast<uint8_t>(pid_len);
  buf[13] = static_cast<uint8_t>(sid_len);

  std::size_t offset = 14;
  if (pid_len > 0) {
    std::memcpy(&buf[offset], data.patient_id.data(), pid_len);
    offset += pid_len;
  }
  if (sid_len > 0) {
    std::memcpy(&buf[offset], data.session_id.data(), sid_len);
    offset += sid_len;
  }

  for (uint32_t i = 0; i < n; ++i) {
    double d = data.p_values[i];
    if (!std::isfinite(d) || d < 0.0 || d > 1.0) {
      err = "p_value out of range [0, 1] or non-finite";
      return false;
    }
    float f = static_cast<float>(d);
    if (!std::isfinite(f) || f < 0.0f || f > 1.0f) {
      err = "float32 p_value out of range [0, 1] or non-finite";
      return false;
    }
    uint32_t bits = 0;
    static_assert(sizeof(float) == sizeof(uint32_t), "IEEE-754 float32 required");
    std::memcpy(&bits, &f, sizeof(uint32_t));
    write_u32_le(&buf[offset], bits);
    offset += 4;
  }

  out_bytes = std::move(buf);
  return true;
}

bool deserialize_pbin(const std::vector<uint8_t>& bytes, PData& out_data, std::string& err) {
  if (bytes.size() < 14) {
    err = "file shorter than 14-byte header";
    return false;
  }
  if (bytes[0] != 'A' || bytes[1] != 'P' || bytes[2] != 'B' || bytes[3] != 'F') {
    err = "invalid APBF magic";
    return false;
  }
  if (bytes[4] != kPbinVersion) {
    err = "unsupported PBIN version";
    return false;
  }
  if (bytes[5] > 4) {
    err = "invalid p_type";
    return false;
  }
  if (bytes[6] > 3) {
    err = "invalid rehab_phase";
    return false;
  }
  if (bytes[7] != 0x00) {
    err = "non-zero reserved byte";
    return false;
  }

  uint32_t n = read_u32_le(&bytes[8]);
  uint8_t pid_len = bytes[12];
  uint8_t sid_len = bytes[13];
  if (pid_len > kMaxIdLength || sid_len > kMaxIdLength) {
    err = "id length exceeds 32";
    return false;
  }

  uint64_t expected_size = 14ULL + static_cast<uint64_t>(pid_len) +
                           static_cast<uint64_t>(sid_len) +
                           4ULL * static_cast<uint64_t>(n);
  if (expected_size != static_cast<uint64_t>(bytes.size())) {
    err = "size mismatch (truncated or trailing bytes)";
    return false;
  }

  std::size_t offset = 14;
  std::string pid(reinterpret_cast<const char*>(&bytes[offset]), pid_len);
  offset += pid_len;
  std::string sid(reinterpret_cast<const char*>(&bytes[offset]), sid_len);
  offset += sid_len;

  if (!is_printable_ascii(pid) || !is_printable_ascii(sid)) {
    err = "non-printable ASCII in patient_id or session_id";
    return false;
  }

  std::vector<double> vals;
  vals.reserve(n);
  for (uint32_t i = 0; i < n; ++i) {
    uint32_t bits = read_u32_le(&bytes[offset]);
    offset += 4;
    float f = 0.0f;
    std::memcpy(&f, &bits, sizeof(float));
    if (!std::isfinite(f) || f < 0.0f || f > 1.0f) {
      err = "invalid float32 p_value";
      return false;
    }
    vals.push_back(static_cast<double>(f));
  }

  out_data.p_type = static_cast<PType>(bytes[5]);
  out_data.rehab_phase = static_cast<RehabPhase>(bytes[6]);
  out_data.patient_id = std::move(pid);
  out_data.session_id = std::move(sid);
  out_data.p_values = std::move(vals);
  return true;
}

bool write_pbin_file(const std::string& path, const PData& data, std::string& err) {
  std::vector<uint8_t> bytes;
  if (!serialize_pbin(data, bytes, err)) {
    return false;
  }
  std::ofstream ofs(path, std::ios::binary | std::ios::trunc);
  if (!ofs.is_open()) {
    err = "failed to open output pbin file";
    return false;
  }
  if (!bytes.empty()) {
    ofs.write(reinterpret_cast<const char*>(bytes.data()), static_cast<std::streamsize>(bytes.size()));
  }
  if (!ofs.good()) {
    err = "failed to write pbin file";
    return false;
  }
  return true;
}

bool read_pbin_file(const std::string& path, PData& out_data, std::string& err) {
  std::ifstream ifs(path, std::ios::binary | std::ios::ate);
  if (!ifs.is_open()) {
    err = "failed to open input pbin file";
    return false;
  }
  std::streamsize sz = ifs.tellg();
  if (sz < 0) {
    err = "failed to get pbin file size";
    return false;
  }
  ifs.seekg(0, std::ios::beg);
  std::vector<uint8_t> bytes(static_cast<std::size_t>(sz));
  if (sz > 0) {
    if (!ifs.read(reinterpret_cast<char*>(bytes.data()), sz)) {
      err = "failed to read pbin file";
      return false;
    }
  }
  return deserialize_pbin(bytes, out_data, err);
}

bool serialize_p_text(const PData& data, std::string& out_text, std::string& err) {
  uint8_t pt = static_cast<uint8_t>(data.p_type);
  uint8_t ph = static_cast<uint8_t>(data.rehab_phase);
  if (pt > 4) {
    err = "invalid p_type";
    return false;
  }
  if (ph > 3) {
    err = "invalid rehab_phase";
    return false;
  }
  if (data.patient_id.size() > kMaxIdLength || !is_printable_ascii(data.patient_id)) {
    err = "invalid patient_id";
    return false;
  }
  if (data.session_id.size() > kMaxIdLength || !is_printable_ascii(data.session_id)) {
    err = "invalid session_id";
    return false;
  }

  std::ostringstream oss;
  oss << "# AUTONOMY_P_LOG v1\n";
  oss << "# p_type=" << p_type_to_string(data.p_type) << "\n";
  oss << "# rehab_phase=" << rehab_phase_to_string(data.rehab_phase) << "\n";
  oss << "# patient_id=" << data.patient_id << "\n";
  oss << "# session_id=" << data.session_id << "\n";
  oss << "# count=" << data.p_values.size() << "\n";
  oss << "# advisory_only=true\n";
  oss << "# clinical_action_authorized=false\n";

  char buf[64];
  for (double v : data.p_values) {
    if (!std::isfinite(v) || v < 0.0 || v > 1.0) {
      err = "p_value out of range [0, 1] or non-finite";
      return false;
    }
    std::snprintf(buf, sizeof(buf), "%.8f", v);
    oss << buf << "\n";
  }

  out_text = oss.str();
  return true;
}

bool deserialize_p_text(const std::string& text, PData& out_data, std::string& err) {
  std::istringstream iss(text);
  std::string line;
  if (!std::getline(iss, line)) {
    err = "empty .P file";
    return false;
  }
  while (!line.empty() && (line.back() == ' ' || line.back() == '\t' || line.back() == '\r')) {
    line.pop_back();
  }
  if (line != "# AUTONOMY_P_LOG v1") {
    err = "line 1 must equal # AUTONOMY_P_LOG v1";
    return false;
  }

  PData parsed;
  parsed.p_type = PType::ArmReach;
  parsed.rehab_phase = RehabPhase::Unknown;
  bool has_count = false;
  uint64_t expected_count = 0;

  while (std::getline(iss, line)) {
    if (!line.empty() && line.back() == '\r') {
      line.pop_back();
    }
    std::string trimmed = trim_ws(line);
    if (trimmed.empty()) {
      continue;
    }
    if (trimmed[0] == '#') {
      std::string body = trim_ws(trimmed.substr(1));
      std::size_t eq = body.find('=');
      if (eq != std::string::npos) {
        std::string key = trim_ws(body.substr(0, eq));
        std::string val = trim_ws(body.substr(eq + 1));
        if (key == "p_type") {
          if (!parse_p_type(val, parsed.p_type)) {
            err = "invalid p_type metadata in .P file";
            return false;
          }
        } else if (key == "rehab_phase") {
          if (!parse_rehab_phase(val, parsed.rehab_phase)) {
            err = "invalid rehab_phase metadata in .P file";
            return false;
          }
        } else if (key == "patient_id") {
          if (val.size() > kMaxIdLength || !is_printable_ascii(val)) {
            err = "invalid patient_id metadata in .P file";
            return false;
          }
          parsed.patient_id = val;
        } else if (key == "session_id") {
          if (val.size() > kMaxIdLength || !is_printable_ascii(val)) {
            err = "invalid session_id metadata in .P file";
            return false;
          }
          parsed.session_id = val;
        } else if (key == "count") {
          std::string count_str = trim_ws(val);
          if (!parse_strict_u64(count_str, expected_count)) {
            err = "invalid count metadata in .P file";
            return false;
          }
          has_count = true;
        }
      }
      continue;
    }

    double v = 0.0;
    if (!parse_strict_decimal_double(trimmed, v) || v < 0.0 || v > 1.0) {
      err = "invalid numeric data line in .P file";
      return false;
    }
    parsed.p_values.push_back(v);
  }

  if (has_count && expected_count != static_cast<uint64_t>(parsed.p_values.size())) {
    err = "count metadata mismatch in .P file";
    return false;
  }

  out_data = std::move(parsed);
  return true;
}

bool write_p_file(const std::string& path, const PData& data, std::string& err) {
  std::string text;
  if (!serialize_p_text(data, text, err)) {
    return false;
  }
  std::ofstream ofs(path, std::ios::binary | std::ios::trunc);
  if (!ofs.is_open()) {
    err = "failed to open output .P file";
    return false;
  }
  ofs.write(text.data(), static_cast<std::streamsize>(text.size()));
  if (!ofs.good()) {
    err = "failed to write .P file";
    return false;
  }
  return true;
}

bool read_p_file(const std::string& path, PData& out_data, std::string& err) {
  std::ifstream ifs(path, std::ios::binary);
  if (!ifs.is_open()) {
    err = "failed to open input .P file";
    return false;
  }
  std::ostringstream oss;
  oss << ifs.rdbuf();
  if (ifs.bad()) {
    err = "failed to read .P file";
    return false;
  }
  return deserialize_p_text(oss.str(), out_data, err);
}

}  // namespace zoe_edge
