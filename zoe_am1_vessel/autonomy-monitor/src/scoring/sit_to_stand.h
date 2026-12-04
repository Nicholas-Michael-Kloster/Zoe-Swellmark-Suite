#ifndef ZOE_AM1_SCORING_SIT_TO_STAND_H
#define ZOE_AM1_SCORING_SIT_TO_STAND_H

#include <array>

#include "scoring/autonomy_score.h"

namespace zoe::am1 {

inline constexpr std::array<double, 5> SIT_TO_STAND_WEIGHTS = {
    0.25, 0.20, 0.20, 0.20, 0.15
};

struct SitToStandInput {
    double symmetry{1.0};
    double smoothness{1.0};
    double rom_deg{90.0};
    double stability{1.0};
    double pain_0_10{0.0};
    double fatigue_0_10{0.0};
};

AutonomyScore score_sit_to_stand(const SitToStandInput& input);

}  // namespace zoe::am1

#endif  // ZOE_AM1_SCORING_SIT_TO_STAND_H
