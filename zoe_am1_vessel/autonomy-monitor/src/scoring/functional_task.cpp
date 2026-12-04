#include "scoring/functional_task.h"

#include <vector>

namespace zoe::am1 {

AutonomyScore score_functional_task(const FunctionalTaskInput& input) {
    const double c0 =
        clamp01(1.0 - static_cast<double>(input.cue_assistance_level) / 5.0);
    const double c1 = clamp01(input.completion_fraction);
    double c2 = 0.0;
    if (input.target_duration_s > 0.0 && input.duration_s > 0.0 &&
        input.duration_s <= input.target_duration_s) {
        c2 = 1.0;
    } else if (input.duration_s > 0.0 && input.target_duration_s > 0.0) {
        c2 = clamp01(input.target_duration_s / input.duration_s);
    } else if (input.target_duration_s > 0.0 && input.duration_s <= 0.0) {
        c2 = 1.0;
    }
    const double c3 =
        clamp01(1.0 - static_cast<double>(input.safety_flags) / 3.0);
    const double c4 = clamp01(1.0 - input.pain_0_10 / 10.0);

    return make_weighted_score(
        {c0, c1, c2, c3, c4},
        std::vector<double>(FUNCTIONAL_TASK_WEIGHTS.begin(),
                            FUNCTIONAL_TASK_WEIGHTS.end()));
}

}  // namespace zoe::am1
