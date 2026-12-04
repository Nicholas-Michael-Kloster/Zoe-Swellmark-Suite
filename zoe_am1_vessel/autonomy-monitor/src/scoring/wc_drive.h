#ifndef ZOE_AM1_SCORING_WC_DRIVE_H
#define ZOE_AM1_SCORING_WC_DRIVE_H

#include <array>

#include "scoring/autonomy_score.h"

namespace zoe::am1 {

inline constexpr std::array<double, 5> WC_DRIVE_WEIGHTS = {
    0.35, 0.25, 0.15, 0.15, 0.10
};

struct WcDriveInput {
    double independent_distance_m{0.0};
    double total_distance_m{0.0};
    int intervention_count{0};
    int collision_near_misses{0};
    double path_smoothness{1.0};
    double steering_effort_balance{1.0};
    double comfort_score{1.0};
};

AutonomyScore score_wc_drive(const WcDriveInput& input);

}  // namespace zoe::am1

#endif  // ZOE_AM1_SCORING_WC_DRIVE_H
