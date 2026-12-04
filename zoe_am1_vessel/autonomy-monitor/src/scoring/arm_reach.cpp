#include "scoring/arm_reach.h"

#include <cmath>
#include <vector>

namespace zoe::am1 {

AutonomyScore score_arm_reach(const ArmReachEpisode& ep) {
    const double c0 = 1.0 - clamp01(ep.assist_fraction);
    const double c1 = ep.target_reached ? 1.0 : 0.25;
    double c2 = 0.0;
    if (std::isfinite(ep.path_length_ratio)) {
        if (ep.path_length_ratio <= 0.0) {
            c2 = 1.0;
        } else if (ep.path_length_ratio <= 1.0) {
            c2 = 1.0;
        } else {
            c2 = clamp01(1.0 / ep.path_length_ratio);
        }
    }
    const double c3 = clamp01(1.0 - ep.accuracy_err_cm / 15.0);
    const double c4 = clamp01(1.0 - ep.jerk_norm);

    return make_weighted_score(
        {c0, c1, c2, c3, c4},
        std::vector<double>(ARM_REACH_WEIGHTS.begin(), ARM_REACH_WEIGHTS.end()));
}

}  // namespace zoe::am1
