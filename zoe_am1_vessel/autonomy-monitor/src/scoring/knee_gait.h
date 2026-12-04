#ifndef ZOE_AM1_SCORING_KNEE_GAIT_H
#define ZOE_AM1_SCORING_KNEE_GAIT_H

#include <array>

#include "scoring/autonomy_score.h"

namespace zoe::am1 {

// Raw early draft weights {0.30, 0.20, 0.15, 0.15, 0.10} summed to 0.90 (deficit 0.10).
// Normalized by 10/9 to exact unit-sum fractions {1/3, 2/9, 1/6, 1/6, 1/9}.
inline constexpr std::array<double, 5> RAW_DRAFT_KNEE_GAIT_WEIGHTS = {
    0.30, 0.20, 0.15, 0.15, 0.10
};
inline constexpr double RAW_DRAFT_KNEE_GAIT_SUM = 0.90;
inline constexpr double KNEE_GAIT_NORMALIZATION_FACTOR = 10.0 / 9.0;

inline constexpr std::array<double, 5> KNEE_GAIT_WEIGHTS = {
    1.0 / 3.0, 2.0 / 9.0, 1.0 / 6.0, 1.0 / 6.0, 1.0 / 9.0
};

struct KneeCycleInput {
    double rom_deg{0.0};
    double peak_flexion_deg{0.0};
    double assist_torque_nm{0.0};
    double stance_fraction{0.60};
    double jerk_norm{0.0};
    double pain_0_10{0.0};
    double fatigue_0_10{0.0};
    double hr_bpm{75.0};
    double hr_rest_bpm{70.0};
    bool instability_flag{false};
};

AutonomyScore score_knee_gait(const KneeCycleInput& input);

}  // namespace zoe::am1

#endif  // ZOE_AM1_SCORING_KNEE_GAIT_H
