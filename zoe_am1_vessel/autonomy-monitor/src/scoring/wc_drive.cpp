#include "scoring/wc_drive.h"

#include <vector>

namespace zoe::am1 {

AutonomyScore score_wc_drive(const WcDriveInput& input) {
    const double c0 = (input.total_distance_m > 1e-6)
                          ? clamp01(input.independent_distance_m / input.total_distance_m)
                          : 0.0;
    const double c1 =
        clamp01(1.0 - static_cast<double>(input.intervention_count) / 5.0);
    const double c2 =
        clamp01(1.0 - static_cast<double>(input.collision_near_misses) / 4.0);
    const double c3 = clamp01(input.path_smoothness);
    const double c4 =
        clamp01(0.5 * input.steering_effort_balance + 0.5 * input.comfort_score);

    return make_weighted_score(
        {c0, c1, c2, c3, c4},
        std::vector<double>(WC_DRIVE_WEIGHTS.begin(), WC_DRIVE_WEIGHTS.end()));
}

}  // namespace zoe::am1
