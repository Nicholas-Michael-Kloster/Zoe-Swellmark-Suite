#ifndef ZOE_AM1_SCORING_ANKLE_GAIT_H
#define ZOE_AM1_SCORING_ANKLE_GAIT_H

#include <array>

#include "scoring/autonomy_score.h"

namespace zoe::am1 {

inline constexpr std::array<double, 5> ANKLE_GAIT_WEIGHTS = {
    0.30, 0.25, 0.20, 0.15, 0.10
};

struct AnkleCycleInput {
    double dorsiflexion_rom_deg{0.0};
    double plantarflexion_pushoff_nm{0.0};
    double assist_torque_nm{0.0};
    double foot_clearance_cm{0.0};
    double symmetry_ratio{1.0};
    double smoothness{1.0};
    bool instability_flag{false};
};

AutonomyScore score_ankle_gait(const AnkleCycleInput& input);

}  // namespace zoe::am1

#endif  // ZOE_AM1_SCORING_ANKLE_GAIT_H
