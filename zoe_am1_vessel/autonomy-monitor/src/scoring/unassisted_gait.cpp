#include "scoring/unassisted_gait.h"

#include <vector>

namespace zoe::am1 {

AutonomyScore score_unassisted_gait(const UnassistedGaitInput& input) {
    const double c0 = clamp01(input.symmetry);
    const double c1 = clamp01(input.smoothness);
    const double c2 = clamp01(input.rom_deg / 60.0);
    const double c3 = clamp01(input.effort_stability);
    const double c4 =
        0.5 * clamp01(1.0 - input.pain_0_10 / 10.0) +
        0.5 * clamp01(1.0 - input.fatigue_0_10 / 10.0);

    return make_weighted_score(
        {c0, c1, c2, c3, c4},
        std::vector<double>(UNASSISTED_GAIT_WEIGHTS.begin(),
                            UNASSISTED_GAIT_WEIGHTS.end()));
}

}  // namespace zoe::am1
