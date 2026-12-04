#include "zoe_edge.hpp"

#include <cctype>
#include <cerrno>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <map>
#include <sstream>
#include <string>
#include <vector>

namespace {

std::string fmt_double(double v) {
  if (v == 0.0) {
    v = 0.0;
  }
  char buf[64];
  std::snprintf(buf, sizeof(buf), "%.15g", v);
  return std::string(buf);
}

bool parse_double_token(const std::string& s, double& out) {
  if (s.empty()) {
    return false;
  }
  char* endptr = nullptr;
  double val = std::strtod(s.c_str(), &endptr);
  if (endptr == s.c_str() || *endptr != '\0') {
    return false;
  }
  out = val;
  return true;
}

bool parse_i32_token(const std::string& s, int32_t& out) {
  if (s.empty()) {
    return false;
  }
  std::size_t idx = 0;
  if (s[0] == '-' || s[0] == '+') {
    idx = 1;
  }
  if (idx >= s.size()) {
    return false;
  }
  for (std::size_t i = idx; i < s.size(); ++i) {
    if (!std::isdigit(static_cast<unsigned char>(s[i]))) {
      return false;
    }
  }
  errno = 0;
  char* endptr = nullptr;
  long val = std::strtol(s.c_str(), &endptr, 10);
  if (errno == ERANGE || endptr == s.c_str() || *endptr != '\0') {
    return false;
  }
  if (val < std::numeric_limits<int32_t>::min() ||
      val > std::numeric_limits<int32_t>::max()) {
    return false;
  }
  out = static_cast<int32_t>(val);
  return true;
}

bool parse_u32_token(const std::string& s, uint32_t& out) {
  if (s.empty()) {
    return false;
  }
  for (unsigned char c : s) {
    if (!std::isdigit(c)) {
      return false;
    }
  }
  errno = 0;
  char* endptr = nullptr;
  unsigned long val = std::strtoul(s.c_str(), &endptr, 10);
  if (errno == ERANGE || endptr == s.c_str() || *endptr != '\0') {
    return false;
  }
  if (val > std::numeric_limits<uint32_t>::max()) {
    return false;
  }
  out = static_cast<uint32_t>(val);
  return true;
}

bool parse_bool_token(const std::string& s, bool& out) {
  if (s == "1" || s == "true") {
    out = true;
    return true;
  }
  if (s == "0" || s == "false") {
    out = false;
    return true;
  }
  return false;
}

std::vector<std::string> split_char(const std::string& s, char delim) {
  std::vector<std::string> parts;
  std::size_t start = 0;
  while (true) {
    std::size_t pos = s.find(delim, start);
    if (pos == std::string::npos) {
      parts.push_back(s.substr(start));
      break;
    }
    parts.push_back(s.substr(start, pos - start));
    start = pos + 1;
  }
  return parts;
}

bool parse_kv_args(const std::vector<std::string>& tokens,
                   std::size_t start_idx,
                   std::map<std::string, std::string>& kv) {
  kv.clear();
  for (std::size_t i = start_idx; i < tokens.size(); ++i) {
    std::size_t eq = tokens[i].find('=');
    if (eq == std::string::npos) {
      return false;
    }
    std::string k = tokens[i].substr(0, eq);
    std::string v = tokens[i].substr(eq + 1);
    kv[k] = v;
  }
  return true;
}

bool get_double(const std::map<std::string, std::string>& kv, const std::string& k, double& out) {
  auto it = kv.find(k);
  if (it == kv.end()) {
    return false;
  }
  return parse_double_token(it->second, out);
}

bool get_i32(const std::map<std::string, std::string>& kv, const std::string& k, int32_t& out) {
  auto it = kv.find(k);
  if (it == kv.end()) {
    return false;
  }
  return parse_i32_token(it->second, out);
}

bool get_u32(const std::map<std::string, std::string>& kv, const std::string& k, uint32_t& out) {
  auto it = kv.find(k);
  if (it == kv.end()) {
    return false;
  }
  return parse_u32_token(it->second, out);
}

bool get_bool(const std::map<std::string, std::string>& kv, const std::string& k, bool& out) {
  auto it = kv.find(k);
  if (it == kv.end()) {
    return false;
  }
  return parse_bool_token(it->second, out);
}

bool get_phase_eval(const std::map<std::string, std::string>& kv,
                    const std::string& k,
                    zoe_edge::RehabPhase& out) {
  auto it = kv.find(k);
  if (it == kv.end()) {
    return false;
  }
  uint32_t val = 0;
  if (parse_u32_token(it->second, val)) {
    if (val > 3) {
      out = zoe_edge::RehabPhase::Early;
    } else {
      out = static_cast<zoe_edge::RehabPhase>(static_cast<uint8_t>(val));
    }
    return true;
  }
  return zoe_edge::parse_rehab_phase(it->second, out);
}

bool get_modality_eval(const std::map<std::string, std::string>& kv,
                       const std::string& k,
                       zoe_edge::PType& out) {
  auto it = kv.find(k);
  if (it == kv.end()) {
    return false;
  }
  return zoe_edge::parse_p_type(it->second, out);
}

const char* cli_status(bool valid) {
  return valid ? "ok" : "data_incomplete";
}

int handle_eval_line(const std::string& line) {
  std::istringstream iss(line);
  std::vector<std::string> tokens;
  std::string tok;
  while (iss >> tok) {
    tokens.push_back(tok);
  }
  if (tokens.empty()) {
    return 0;
  }

  const std::string& cmd = tokens[0];
  std::map<std::string, std::string> kv;
  if (!parse_kv_args(tokens, 1, kv)) {
    std::cerr << "invalid key=value argument\n";
    return 1;
  }

  if (cmd == "score_knee") {
    zoe_edge::KneeGaitEpisode ep;
    if (!get_double(kv, "stance", ep.stance_stability) ||
        !get_double(kv, "flex", ep.swing_flexion_score) ||
        !get_double(kv, "share", ep.user_torque_share) ||
        !get_double(kv, "m_star", ep.m_star) ||
        !get_double(kv, "sym", ep.symmetry) ||
        !get_double(kv, "comfort", ep.comfort) ||
        !get_double(kv, "torque", ep.max_assist_torque) ||
        !get_double(kv, "pain", ep.pain) ||
        !get_bool(kv, "stumble", ep.stumble_event) ||
        !get_bool(kv, "overload", ep.overload_event) ||
        !get_bool(kv, "valid", ep.valid_sensors) ||
        !get_phase_eval(kv, "phase", ep.rehab_phase)) {
      std::cerr << "missing or invalid score_knee argument\n";
      return 1;
    }
    auto res = zoe_edge::score_knee(ep);
    std::cout << "valid=" << (res.valid ? 1 : 0)
              << " p=" << fmt_double(res.p)
              << " linear_p=" << fmt_double(res.linear_p)
              << " gate=" << fmt_double(res.gate)
              << " instability=" << (res.instability_event ? 1 : 0)
              << " status=" << cli_status(res.valid) << "\n";
    return 0;
  }

  if (cmd == "score_ankle") {
    zoe_edge::AnkleGaitEpisode ep;
    if (!get_double(kv, "clear", ep.toe_clearance_score) ||
        !get_double(kv, "push", ep.pushoff_timing_score) ||
        !get_double(kv, "share", ep.user_torque_share) ||
        !get_double(kv, "m_star", ep.m_star) ||
        !get_double(kv, "load", ep.joint_load_norm) ||
        !get_double(kv, "comfort", ep.comfort) ||
        !get_double(kv, "pain", ep.pain) ||
        !get_bool(kv, "dropfoot", ep.drop_foot_catch) ||
        !get_bool(kv, "overload", ep.overload_event) ||
        !get_bool(kv, "valid", ep.valid_sensors) ||
        !get_phase_eval(kv, "phase", ep.rehab_phase)) {
      std::cerr << "missing or invalid score_ankle argument\n";
      return 1;
    }
    auto res = zoe_edge::score_ankle(ep);
    std::cout << "valid=" << (res.valid ? 1 : 0)
              << " p=" << fmt_double(res.p)
              << " linear_p=" << fmt_double(res.linear_p)
              << " gate=" << fmt_double(res.gate)
              << " instability=" << (res.instability_event ? 1 : 0)
              << " status=" << cli_status(res.valid) << "\n";
    return 0;
  }

  if (cmd == "score_arm") {
    zoe_edge::ArmReachEpisode ep;
    if (!get_bool(kv, "succ", ep.task_success) ||
        !get_double(kv, "err", ep.endpoint_error_cm) ||
        !get_double(kv, "smooth", ep.smoothness) ||
        !get_double(kv, "share", ep.user_force_share) ||
        !get_double(kv, "m_star", ep.m_star) ||
        !get_double(kv, "comp", ep.compensation) ||
        !get_double(kv, "torque", ep.max_assist_torque) ||
        !get_double(kv, "comfort", ep.comfort) ||
        !get_double(kv, "pain", ep.pain) ||
        !get_bool(kv, "gate_en", ep.safety_gate_enabled) ||
        !get_bool(kv, "abort", ep.abort_event) ||
        !get_bool(kv, "valid", ep.valid_sensors) ||
        !get_phase_eval(kv, "phase", ep.rehab_phase)) {
      std::cerr << "missing or invalid score_arm argument\n";
      return 1;
    }
    auto res = zoe_edge::score_arm(ep);
    std::cout << "valid=" << (res.valid ? 1 : 0)
              << " p=" << fmt_double(res.p)
              << " linear_p=" << fmt_double(res.linear_p)
              << " gate=" << fmt_double(res.gate)
              << " instability=" << (res.instability_event ? 1 : 0)
              << " status=" << cli_status(res.valid) << "\n";
    return 0;
  }

  if (cmd == "score_wc") {
    zoe_edge::WheelchairEpisode ep;
    if (!get_double(kv, "dist", ep.distance_m) ||
        !get_double(kv, "dur", ep.duration_s) ||
        !get_i32(kv, "stops", ep.n_stops) ||
        !get_i32(kv, "jerks", ep.n_jerky_events) ||
        !get_i32(kv, "coll", ep.collisions) ||
        !get_i32(kv, "near", ep.near_collisions) ||
        !get_i32(kv, "interv", ep.therapist_interventions) ||
        !get_i32(kv, "avoid", ep.avoidance_triggers) ||
        !get_bool(kv, "succ", ep.task_success) ||
        !get_double(kv, "path", ep.path_deviation_m) ||
        !get_double(kv, "comfort", ep.comfort) ||
        !get_double(kv, "anx", ep.anxiety) ||
        !get_double(kv, "fat", ep.fatigue) ||
        !get_bool(kv, "valid", ep.valid_sensors) ||
        !get_phase_eval(kv, "phase", ep.rehab_phase)) {
      std::cerr << "missing or invalid score_wc argument\n";
      return 1;
    }
    auto res = zoe_edge::score_wc(ep);
    std::cout << "valid=" << (res.valid ? 1 : 0)
              << " p=" << fmt_double(res.p)
              << " linear_p=" << fmt_double(res.linear_p)
              << " safety_score=" << fmt_double(res.safety_score)
              << " gate=" << fmt_double(res.gate)
              << " instability=" << (res.instability_event ? 1 : 0)
              << " status=" << cli_status(res.valid) << "\n";
    return 0;
  }

  if (cmd == "score_coupled") {
    zoe_edge::CoupledAdlInput in;
    if (!get_double(kv, "pk", in.p_knee) ||
        !get_bool(kv, "vk", in.valid_knee) ||
        !get_double(kv, "pa", in.p_ankle) ||
        !get_bool(kv, "va", in.valid_ankle) ||
        !get_double(kv, "parm", in.p_arm) ||
        !get_bool(kv, "varm", in.valid_arm) ||
        !get_double(kv, "lam", in.lambda) ||
        !get_bool(kv, "valid", in.valid_sensors)) {
      std::cerr << "missing or invalid score_coupled argument\n";
      return 1;
    }
    auto res = zoe_edge::score_coupled(in);
    std::cout << "valid=" << (res.valid ? 1 : 0)
              << " p=" << fmt_double(res.p)
              << " weakest=" << static_cast<unsigned int>(res.weakest_limb)
              << " instability=" << (res.instability_event ? 1 : 0)
              << " status=" << cli_status(res.valid) << "\n";
    return 0;
  }

  if (cmd == "kernel") {
    zoe_edge::RehabPhase phase = zoe_edge::RehabPhase::Early;
    bool uniform = false;
    double tau = 0.0;
    if (!get_phase_eval(kv, "phase", phase) ||
        !get_bool(kv, "uniform", uniform) ||
        !get_double(kv, "tau", tau)) {
      std::cerr << "missing or invalid kernel argument\n";
      return 1;
    }
    std::cout << "phi=" << fmt_double(zoe_edge::kernel_phi(phase, uniform, tau))
              << " phi_prime=" << fmt_double(zoe_edge::kernel_phi_prime(phase, uniform, tau)) << "\n";
    return 0;
  }

  if (cmd == "summarize") {
    zoe_edge::RehabPhase phase = zoe_edge::RehabPhase::Early;
    bool uniform = false;
    if (!get_phase_eval(kv, "phase", phase) || !get_bool(kv, "uniform", uniform)) {
      std::cerr << "missing or invalid summarize argument\n";
      return 1;
    }
    auto it = kv.find("items");
    if (it == kv.end()) {
      std::cerr << "missing items argument\n";
      return 1;
    }
    std::vector<zoe_edge::SliceItem> items;
    if (!it->second.empty() && it->second != "none") {
      auto entries = split_char(it->second, ',');
      for (const auto& entry : entries) {
        auto fields = split_char(entry, ':');
        if (fields.size() != 2) {
          std::cerr << "invalid summarize item: " << entry << "\n";
          return 1;
        }
        zoe_edge::SliceItem item;
        if (!parse_double_token(fields[0], item.p) || !parse_bool_token(fields[1], item.valid)) {
          std::cerr << "invalid summarize item values: " << entry << "\n";
          return 1;
        }
        items.push_back(item);
      }
    }
    auto res = zoe_edge::summarize_slice(items, phase, uniform);
    std::cout << "n_total=" << res.n_total
              << " n_valid=" << res.n_valid
              << " incomplete=" << res.incomplete_count
              << " valid_coverage=" << fmt_double(res.valid_coverage)
              << " mean_p=" << fmt_double(res.mean_p)
              << " k_phi=" << fmt_double(res.k_phi)
              << " a50=" << fmt_double(res.a50)
              << " a70=" << fmt_double(res.a70)
              << " a85=" << fmt_double(res.a85)
              << " data_incomplete=" << (res.data_incomplete ? 1 : 0) << "\n";
    return 0;
  }

  if (cmd == "ring_run") {
    zoe_edge::PType modality = zoe_edge::PType::KneeGait;
    if (!get_modality_eval(kv, "modality", modality)) {
      std::cerr << "missing or invalid ring_run modality\n";
      return 1;
    }
    auto it = kv.find("items");
    if (it == kv.end()) {
      std::cerr << "missing items argument\n";
      return 1;
    }
    zoe_edge::SlidingRingBuffer rb(modality);
    if (!it->second.empty() && it->second != "none") {
      auto entries = split_char(it->second, ',');
      for (const auto& entry : entries) {
        auto fields = split_char(entry, ':');
        if (fields.size() != 3) {
          std::cerr << "invalid ring_run item: " << entry << "\n";
          return 1;
        }
        double p = 0.0;
        bool inst = false;
        bool valid = false;
        if (!parse_double_token(fields[0], p) ||
            !parse_bool_token(fields[1], inst) ||
            !parse_bool_token(fields[2], valid)) {
          std::cerr << "invalid ring_run item values: " << entry << "\n";
          return 1;
        }
        rb.push(p, inst, valid);
      }
    }
    auto st = rb.state();
    std::cout << "n_valid=" << st.count
              << " incomplete=" << st.incomplete_count
              << " warmed_up=" << (st.warmed_up ? 1 : 0)
              << " a50=" << fmt_double(st.a50_w)
              << " a70=" << fmt_double(st.a70_w)
              << " a85=" << fmt_double(st.a85_w)
              << " inst10=" << st.instability_last_10
              << " safety=" << static_cast<unsigned int>(st.safety)
              << " quality=" << static_cast<unsigned int>(st.quality)
              << " progression=" << static_cast<unsigned int>(st.progression)
              << " advisory_only=" << (st.advisory_only ? 1 : 0)
              << " clinical_action_authorized=" << (st.clinical_action_authorized ? 1 : 0) << "\n";
    return 0;
  }

  if (cmd == "rules") {
    zoe_edge::PType modality = zoe_edge::PType::KneeGait;
    uint32_t days_no_instab = 0;
    if (!get_modality_eval(kv, "modality", modality) ||
        !get_u32(kv, "days_no_instab", days_no_instab)) {
      std::cerr << "missing or invalid rules argument\n";
      return 1;
    }
    auto it = kv.find("sessions");
    if (it == kv.end()) {
      std::cerr << "missing sessions argument\n";
      return 1;
    }
    std::vector<zoe_edge::SessionSummary> sessions;
    if (!it->second.empty() && it->second != "none") {
      auto entries = split_char(it->second, ';');
      for (const auto& entry : entries) {
        auto fields = split_char(entry, ':');
        if (fields.size() != 8) {
          std::cerr << "invalid session entry: " << entry << "\n";
          return 1;
        }
        zoe_edge::SessionSummary s;
        s.p_type = modality;
        uint32_t phase_raw = 0;
        if (!parse_u32_token(fields[0], phase_raw) ||
            !parse_u32_token(fields[1], s.n_valid) ||
            !parse_double_token(fields[2], s.a50) ||
            !parse_double_token(fields[3], s.a70) ||
            !parse_double_token(fields[4], s.a85) ||
            !parse_double_token(fields[5], s.mean_pain) ||
            !parse_u32_token(fields[6], s.aborts) ||
            !parse_u32_token(fields[7], s.instability_count)) {
          std::cerr << "invalid session values: " << entry << "\n";
          return 1;
        }
        s.rehab_phase = (phase_raw > 3)
                            ? zoe_edge::RehabPhase::Early
                            : static_cast<zoe_edge::RehabPhase>(static_cast<uint8_t>(phase_raw));
        s.n_total = s.n_valid;
        sessions.push_back(s);
      }
    }
    auto res = zoe_edge::evaluate_rules(modality, sessions, days_no_instab);
    std::cout << "S1=" << (res.s1 ? 1 : 0)
              << " S2=" << (res.s2 ? 1 : 0)
              << " Q1=" << (res.q1 ? 1 : 0)
              << " Q2=" << (res.q2 ? 1 : 0)
              << " P1=" << (res.p1 ? 1 : 0)
              << " P2=" << (res.p2 ? 1 : 0)
              << " P3=" << (res.p3 ? 1 : 0)
              << " gate_passed=" << (res.conjunctive_gate_passed ? 1 : 0)
              << " advisory_only=" << (res.advisory_only ? 1 : 0)
              << " clinical_action_authorized=" << (res.clinical_action_authorized ? 1 : 0) << "\n";
    return 0;
  }

  std::cerr << "unknown eval command: " << cmd << "\n";
  return 1;
}

}  // namespace

int main(int argc, char** argv) {
  if (argc < 2) {
    std::cerr << "usage: zoe_edge_cli <eval|write-pbin|read-pbin|p-to-pbin|pbin-to-p> ...\n";
    return 1;
  }

  std::string subcmd = argv[1];

  if (subcmd == "eval") {
    std::string line;
    while (std::getline(std::cin, line)) {
      if (!line.empty() && line.back() == '\r') {
        line.pop_back();
      }
      bool blank = true;
      for (unsigned char c : line) {
        if (!std::isspace(c)) {
          blank = false;
          break;
        }
      }
      if (blank) {
        continue;
      }
      if (handle_eval_line(line) != 0) {
        return 1;
      }
    }
    return 0;
  }

  if (subcmd == "write-pbin") {
    if (argc != 8) {
      std::cerr << "usage: zoe_edge_cli write-pbin <path> <p_type> <phase> <patient_id> <session_id> <comma_p_values>\n";
      return 1;
    }
    zoe_edge::PData data;
    if (!zoe_edge::parse_p_type(argv[3], data.p_type)) {
      std::cerr << "invalid p_type\n";
      return 1;
    }
    if (!zoe_edge::parse_rehab_phase(argv[4], data.rehab_phase)) {
      std::cerr << "invalid rehab_phase\n";
      return 1;
    }
    data.patient_id = argv[5];
    data.session_id = argv[6];
    std::string vals_str = argv[7];
    if (!vals_str.empty() && vals_str != "none") {
      auto parts = split_char(vals_str, ',');
      for (const auto& part : parts) {
        double v = 0.0;
        if (!parse_double_token(part, v)) {
          std::cerr << "invalid p_value: " << part << "\n";
          return 1;
        }
        data.p_values.push_back(v);
      }
    }
    std::string err;
    if (!zoe_edge::write_pbin_file(argv[2], data, err)) {
      std::cerr << "write-pbin failed: " << err << "\n";
      return 1;
    }
    return 0;
  }

  if (subcmd == "read-pbin") {
    if (argc != 3) {
      std::cerr << "usage: zoe_edge_cli read-pbin <path>\n";
      return 1;
    }
    zoe_edge::PData data;
    std::string err;
    if (!zoe_edge::read_pbin_file(argv[2], data, err)) {
      std::cerr << "read-pbin failed: " << err << "\n";
      return 1;
    }
    std::cout << "p_type=" << static_cast<unsigned int>(data.p_type)
              << " phase=" << static_cast<unsigned int>(data.rehab_phase)
              << " n=" << data.p_values.size()
              << " patient_id=" << data.patient_id
              << " session_id=" << data.session_id
              << " values=";
    for (std::size_t i = 0; i < data.p_values.size(); ++i) {
      if (i > 0) {
        std::cout << ",";
      }
      std::cout << fmt_double(data.p_values[i]);
    }
    std::cout << "\n";
    return 0;
  }

  if (subcmd == "p-to-pbin") {
    if (argc != 4) {
      std::cerr << "usage: zoe_edge_cli p-to-pbin <in.p> <out.pbin>\n";
      return 1;
    }
    zoe_edge::PData data;
    std::string err;
    if (!zoe_edge::read_p_file(argv[2], data, err)) {
      std::cerr << "read .P failed: " << err << "\n";
      return 1;
    }
    if (!zoe_edge::write_pbin_file(argv[3], data, err)) {
      std::cerr << "write .PBIN failed: " << err << "\n";
      return 1;
    }
    return 0;
  }

  if (subcmd == "pbin-to-p") {
    if (argc != 4) {
      std::cerr << "usage: zoe_edge_cli pbin-to-p <in.pbin> <out.p>\n";
      return 1;
    }
    zoe_edge::PData data;
    std::string err;
    if (!zoe_edge::read_pbin_file(argv[2], data, err)) {
      std::cerr << "read .PBIN failed: " << err << "\n";
      return 1;
    }
    if (!zoe_edge::write_p_file(argv[3], data, err)) {
      std::cerr << "write .P failed: " << err << "\n";
      return 1;
    }
    return 0;
  }

  std::cerr << "unknown subcommand: " << subcmd << "\n";
  return 1;
}
