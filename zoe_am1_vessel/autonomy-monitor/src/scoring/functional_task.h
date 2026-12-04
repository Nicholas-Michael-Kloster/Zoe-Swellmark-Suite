#ifndef ZOE_AM1_SCORING_FUNCTIONAL_TASK_H
#define ZOE_AM1_SCORING_FUNCTIONAL_TASK_H

#include <array>

#include "scoring/autonomy_score.h"

namespace zoe::am1 {

inline constexpr std::array<double, 5> FUNCTIONAL_TASK_WEIGHTS = {
    0.35, 0.25, 0.15, 0.15, 0.10
};

struct FunctionalTaskInput {
    double completion_fraction{0.0};
    int cue_assistance_level{0};
    double duration_s{1.0};
    double target_duration_s{1.0};
    int safety_flags{0};
    double pain_0_10{0.0};
};

AutonomyScore score_functional_task(const FunctionalTaskInput& input);

}  // namespace zoe::am1

#endif  // ZOE_AM1_SCORING_FUNCTIONAL_TASK_H
