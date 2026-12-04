#ifndef ZOE_AM1_IO_P_TEXT_IO_H
#define ZOE_AM1_IO_P_TEXT_IO_H

#include <cstddef>
#include <string>
#include <vector>

#include "features/knee_features.h"
#include "scoring/a_tau.h"
#include "scoring/autonomy_score.h"
#include "scoring/knee_gait.h"

namespace zoe::am1 {

struct KneeCycleRow {
    int cycle_idx{0};
    double t_start_s{0.0};
    double t_end_s{0.0};
    KneeCycleInput input;
};

struct KneeCyclesFile {
    std::string subject{"SUBJ001"};
    std::string session{"S01"};
    double hr_rest_bpm{70.0};
    std::vector<KneeCycleRow> rows;
};

struct KneeCycleResult {
    int cycle_idx{0};
    double t_start_s{0.0};
    double t_end_s{0.0};
    KneeCycleInput input;
    AutonomyScore score;
    WindowedATau windowed;
};

KneeCyclesFile read_knee_cycles_csv(const std::string& path);

std::vector<KneeCycleResult> evaluate_knee_cycles(
    const std::vector<KneeCycleRow>& rows,
    size_t window_size = 10);

std::vector<KneeCycleResult> evaluate_knee_cycles(
    const std::vector<SegmentedKneeCycle>& cycles,
    size_t window_size = 10);

std::string format_p_log(const std::string& subject,
                         const std::string& session,
                         const std::vector<KneeCycleResult>& results);

void write_p_log(const std::string& path,
                 const std::string& subject,
                 const std::string& session,
                 const std::vector<KneeCycleResult>& results);

}  // namespace zoe::am1

#endif  // ZOE_AM1_IO_P_TEXT_IO_H
