#ifndef ZOE_AM1_SCORING_UNASSISTED_GAIT_H
#define ZOE_AM1_SCORING_UNASSISTED_GAIT_H

#include <array>

#include "scoring/autonomy_score.h"

namespace zoe::am1 {

inline constexpr std::array<double, 5> UNASSISTED_GAIT_WEIGHTS = {
    0.25, 0.20, 0.25, 0.15, 0.15
};

struct UnassistedGaitInput {
    double symmetry{1.0};
    double smoothness{1.0};
    double rom_deg{60.0};
    double effort_stability{1.0};
    double pain_0_10{0.0};
    double fatigue_0_10{0.0};
};

AutonomyScore score_unassisted_gait(const UnassistedGaitInput& input);

}  // namespace zoe::am1

#endif  // ZOE_AM1_SCORING_UNASSISTED_GAIT_H
