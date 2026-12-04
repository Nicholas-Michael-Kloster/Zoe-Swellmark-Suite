#ifndef ZOE_AM1_IO_SUMMARY_IO_H
#define ZOE_AM1_IO_SUMMARY_IO_H

#include <cstddef>
#include <string>
#include <vector>

#include "io/p_text_io.h"

namespace zoe::am1 {

struct SessionSummary {
    std::string subject;
    std::string session;
    std::string modality{"KNEE_GAIT"};
    size_t n_cycles{0};
    double mean_p{0.0};
    double min_p{0.0};
    double max_p{0.0};
    double a_05_session{0.0};
    double a_07_session{0.0};
    double a_085_session{0.0};
    double k_uniform{0.0};
    double k_early_070{0.0};
    double k_late_085{0.0};
    int instability_alerts{0};
};

SessionSummary compute_session_summary(
    const std::string& subject,
    const std::string& session,
    const std::vector<KneeCycleResult>& results);

std::string format_summary_txt(const SessionSummary& summary);

std::string format_summary_json(
    const SessionSummary& summary,
    const std::vector<KneeCycleResult>& results);

void write_summary_txt(const std::string& path,
                       const SessionSummary& summary);

void write_summary_json(const std::string& path,
                        const SessionSummary& summary,
                        const std::vector<KneeCycleResult>& results);

}  // namespace zoe::am1

#endif  // ZOE_AM1_IO_SUMMARY_IO_H
