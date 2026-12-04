#include "scoring/ankle_gait.h"

#include <cmath>
#include <vector>

namespace zoe::am1 {

AutonomyScore score_ankle_gait(const AnkleCycleInput& input) {
    const double c0 = 1.0 - clamp01(std::fabs(input.assist_torque_nm) / 25.0);
    const double c1 = clamp01(input.dorsiflexion_rom_deg / 25.0);
    const double c2 =
        0.5 * clamp01(input.plantarflexion_pushoff_nm / 35.0) +
        0.5 * clamp01(input.foot_clearance_cm / 3.5);
    const double c3 = clamp01(input.symmetry_ratio);
    const double base_smooth = clamp01(input.smoothness);
    const double c4 = input.instability_flag ? (0.25 * base_smooth) : base_smooth;

    return make_weighted_score(
        {c0, c1, c2, c3, c4},
        std::vector<double>(ANKLE_GAIT_WEIGHTS.begin(), ANKLE_GAIT_WEIGHTS.end()));
}

}  // namespace zoe::am1
