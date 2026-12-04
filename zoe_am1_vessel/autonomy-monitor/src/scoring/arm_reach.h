#ifndef ZOE_AM1_SCORING_ARM_REACH_H
#define ZOE_AM1_SCORING_ARM_REACH_H

#include <array>
#include <cstdint>

#include "scoring/autonomy_score.h"

namespace zoe::am1 {

inline constexpr std::array<double, 5> ARM_REACH_WEIGHTS = {
    0.30, 0.25, 0.20, 0.15, 0.10
};

struct ArmReachEpisode {
    uint32_t episode_id{0};
    double duration_s{0.0};
    bool target_reached{false};
    double path_length_ratio{1.0};
    double assist_fraction{0.0};
    double accuracy_err_cm{0.0};
    double jerk_norm{0.0};
};

AutonomyScore score_arm_reach(const ArmReachEpisode& ep);

}  // namespace zoe::am1

#endif  // ZOE_AM1_SCORING_ARM_REACH_H
