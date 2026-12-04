#include "io/summary_io.h"

#include <algorithm>
#include <cstdio>
#include <fstream>
#include <iomanip>
#include <limits>
#include <sstream>
#include <stdexcept>

#include "scoring/a_tau.h"
#include "scoring/knee_gait.h"

namespace zoe::am1 {

namespace {

std::string json_escape(const std::string& s) {
    std::string out;
    out.reserve(s.size() + 8);
    for (unsigned char ch : s) {
        switch (ch) {
            case '"':
                out += "\\\"";
                break;
            case '\\':
                out += "\\\\";
                break;
            case '\b':
                out += "\\b";
                break;
            case '\f':
                out += "\\f";
                break;
            case '\n':
                out += "\\n";
                break;
            case '\r':
                out += "\\r";
                break;
            case '\t':
                out += "\\t";
                break;
            default:
                if (ch < 0x20) {
                    char buf[8];
                    std::snprintf(buf, sizeof(buf), "\\u%04x", ch);
                    out += buf;
                } else {
                    out.push_back(static_cast<char>(ch));
                }
                break;
        }
    }
    return out;
}

}  // namespace

SessionSummary compute_session_summary(
    const std::string& subject,
    const std::string& session,
    const std::vector<KneeCycleResult>& results) {
    SessionSummary summary;
    summary.subject = subject;
    summary.session = session;
    summary.modality = "KNEE_GAIT";
    summary.n_cycles = results.size();

    if (results.empty()) {
        return summary;
    }

    std::vector<double> p_values;
    p_values.reserve(results.size());
    double sum_p = 0.0;
    double min_p = std::numeric_limits<double>::infinity();
    double max_p = -std::numeric_limits<double>::infinity();
    int alerts = 0;

    for (const auto& r : results) {
        const double p = r.score.value;
        p_values.push_back(p);
        sum_p += p;
        min_p = std::min(min_p, p);
        max_p = std::max(max_p, p);
        if (r.windowed.instability_alert) {
            ++alerts;
        }
    }

    summary.mean_p = sum_p / static_cast<double>(results.size());
    summary.min_p = min_p;
    summary.max_p = max_p;
    summary.a_05_session = a_tau_fraction(p_values, 0.50);
    summary.a_07_session = a_tau_fraction(p_values, 0.70);
    summary.a_085_session = a_tau_fraction(p_values, 0.85);
    summary.k_uniform = compute_k_phi(p_values, KernelKind::Uniform);
    summary.k_early_070 = compute_k_phi(p_values, KernelKind::Early);
    summary.k_late_085 = compute_k_phi(p_values, KernelKind::Late);
    summary.instability_alerts = alerts;

    return summary;
}

std::string format_summary_txt(const SessionSummary& summary) {
    std::ostringstream oss;
    oss << "# AUTONOMY_SESSION_SUMMARY v1\n";
    oss << "subject=" << summary.subject << "\n";
    oss << "session=" << summary.session << "\n";
    oss << "modality=" << summary.modality << "\n";
    oss << "n_cycles=" << summary.n_cycles << "\n";
    oss << std::fixed << std::setprecision(9)
        << "mean_p=" << summary.mean_p << "\n"
        << "min_p=" << summary.min_p << "\n"
        << "max_p=" << summary.max_p << "\n"
        << "a_05_session=" << summary.a_05_session << "\n"
        << "a_07_session=" << summary.a_07_session << "\n"
        << "a_085_session=" << summary.a_085_session << "\n"
        << "k_uniform=" << summary.k_uniform << "\n"
        << "k_early_070=" << summary.k_early_070 << "\n"
        << "k_late_085=" << summary.k_late_085 << "\n";
    oss << "instability_alerts=" << summary.instability_alerts << "\n";
    oss << "advisory_only=True\n";
    oss << "clinical_action_authorized=False\n";
    oss << "cure_claim=False\n";
    oss << "wet_lab_validation_required=True\n";
    oss << "sentience_claimed=False\n";
    oss << "zoe_clone_claimed=False\n";
    oss << "l5_agi_qualified=False\n";
    return oss.str();
}

std::string format_summary_json(
    const SessionSummary& summary,
    const std::vector<KneeCycleResult>& results) {
    std::ostringstream oss;
    oss << "{\n";
    oss << "  \"schema_version\": \"AUTONOMY_SESSION_SUMMARY_V1\",\n";
    oss << "  \"subject\": \"" << json_escape(summary.subject) << "\",\n";
    oss << "  \"session\": \"" << json_escape(summary.session) << "\",\n";
    oss << "  \"modality\": \"" << json_escape(summary.modality) << "\",\n";
    oss << "  \"n_cycles\": " << summary.n_cycles << ",\n";
    oss << std::fixed << std::setprecision(12);
    oss << "  \"metrics\": {\n";
    oss << "    \"mean_p\": " << summary.mean_p << ",\n";
    oss << "    \"min_p\": " << summary.min_p << ",\n";
    oss << "    \"max_p\": " << summary.max_p << ",\n";
    oss << "    \"a_05_session\": " << summary.a_05_session << ",\n";
    oss << "    \"a_07_session\": " << summary.a_07_session << ",\n";
    oss << "    \"a_085_session\": " << summary.a_085_session << ",\n";
    oss << "    \"k_uniform\": " << summary.k_uniform << ",\n";
    oss << "    \"k_early_070\": " << summary.k_early_070 << ",\n";
    oss << "    \"k_late_085\": " << summary.k_late_085 << ",\n";
    oss << "    \"instability_alerts\": " << summary.instability_alerts << "\n";
    oss << "  },\n";
    oss << "  \"weights\": {\n";
    oss << "    \"raw_draft_sum\": " << std::setprecision(1) << RAW_DRAFT_KNEE_GAIT_SUM << ",\n";
    oss << "    \"normalized_sum\": 1.0,\n";
    oss << "    \"normalization_factor\": \"10/9\",\n";
    oss << std::setprecision(15);
    oss << "    \"values\": ["
        << KNEE_GAIT_WEIGHTS[0] << ", "
        << KNEE_GAIT_WEIGHTS[1] << ", "
        << KNEE_GAIT_WEIGHTS[2] << ", "
        << KNEE_GAIT_WEIGHTS[3] << ", "
        << KNEE_GAIT_WEIGHTS[4] << "],\n";
    oss << "    \"components\": {\n";
    oss << "      \"assist_independence\": " << KNEE_GAIT_WEIGHTS[0] << ",\n";
    oss << "      \"rom_score\": " << KNEE_GAIT_WEIGHTS[1] << ",\n";
    oss << "      \"symmetry_timing\": " << KNEE_GAIT_WEIGHTS[2] << ",\n";
    oss << "      \"smoothness_stability\": " << KNEE_GAIT_WEIGHTS[3] << ",\n";
    oss << "      \"effort_comfort\": " << KNEE_GAIT_WEIGHTS[4] << "\n";
    oss << "    }\n";
    oss << "  },\n";
    oss << "  \"cycles\": [";
    for (size_t i = 0; i < results.size(); ++i) {
        const auto& r = results[i];
        if (i == 0) {
            oss << "\n";
        }
        oss << "    {\n";
        oss << "      \"cycle_idx\": " << r.cycle_idx << ",\n";
        oss << std::setprecision(4)
            << "      \"t_start_s\": " << r.t_start_s << ",\n"
            << "      \"t_end_s\": " << r.t_end_s << ",\n";
        oss << std::setprecision(12)
            << "      \"p_value\": " << r.score.value << ",\n"
            << "      \"components\": ["
            << r.score.components[0] << ", "
            << r.score.components[1] << ", "
            << r.score.components[2] << ", "
            << r.score.components[3] << ", "
            << r.score.components[4] << "],\n"
            << "      \"a_05_w\": " << r.windowed.a_05_w << ",\n"
            << "      \"a_07_w\": " << r.windowed.a_07_w << ",\n";
        oss << "      \"instability_flag\": "
            << (r.input.instability_flag ? "true" : "false") << ",\n";
        oss << "      \"instability_alert\": "
            << (r.windowed.instability_alert ? "true" : "false") << ",\n";
        oss << "      \"alert_reason\": \""
            << json_escape(r.windowed.alert_reason) << "\"\n";
        oss << "    }" << ((i + 1 < results.size()) ? "," : "") << "\n";
    }
    oss << (results.empty() ? "],\n" : "  ],\n");
    oss << "  \"constitutional_invariants\": {\n";
    oss << "    \"advisory_only\": true,\n";
    oss << "    \"clinical_action_authorized\": false,\n";
    oss << "    \"cure_claim\": false,\n";
    oss << "    \"wet_lab_validation_required\": true,\n";
    oss << "    \"sentience_claimed\": false,\n";
    oss << "    \"zoe_clone_claimed\": false,\n";
    oss << "    \"l5_agi_qualified\": false\n";
    oss << "  }\n";
    oss << "}\n";
    return oss.str();
}

void write_summary_txt(const std::string& path,
                       const SessionSummary& summary) {
    std::ofstream ofs(path);
    if (!ofs.is_open()) {
        throw std::runtime_error("Unable to write summary TXT: " + path);
    }
    ofs << format_summary_txt(summary);
    if (!ofs.good()) {
        throw std::runtime_error("Failed writing summary TXT: " + path);
    }
}

void write_summary_json(const std::string& path,
                        const SessionSummary& summary,
                        const std::vector<KneeCycleResult>& results) {
    std::ofstream ofs(path);
    if (!ofs.is_open()) {
        throw std::runtime_error("Unable to write summary JSON: " + path);
    }
    ofs << format_summary_json(summary, results);
    if (!ofs.good()) {
        throw std::runtime_error("Failed writing summary JSON: " + path);
    }
}

}  // namespace zoe::am1
