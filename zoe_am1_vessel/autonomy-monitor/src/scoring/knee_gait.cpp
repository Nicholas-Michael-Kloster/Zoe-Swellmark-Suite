#include "scoring/knee_gait.h"

#include <cmath>
#include <vector>

namespace zoe::am1 {

AutonomyScore score_knee_gait(const KneeCycleInput& input) {
    const double c0_assist_indep =
        1.0 - clamp01(std::fabs(input.assist_torque_nm) / 40.0);
    const double c1_rom = clamp01(input.rom_deg / 60.0);
    const double c2_symmetry =
        clamp01(1.0 - std::fabs(input.stance_fraction - 0.60) / 0.40);
    const double base_smooth = clamp01(1.0 - input.jerk_norm);
    const double c3_smoothness =
        input.instability_flag ? (0.25 * base_smooth) : base_smooth;
    const double c4_effort_comfort =
        0.4 * clamp01(1.0 - input.pain_0_10 / 10.0) +
        0.3 * clamp01(1.0 - input.fatigue_0_10 / 10.0) +
        0.3 * (1.0 - clamp01((input.hr_bpm - input.hr_rest_bpm) / 80.0));

    return make_weighted_score(
        {c0_assist_indep, c1_rom, c2_symmetry, c3_smoothness, c4_effort_comfort},
        std::vector<double>(KNEE_GAIT_WEIGHTS.begin(), KNEE_GAIT_WEIGHTS.end()));
}

}  // namespace zoe::am1
