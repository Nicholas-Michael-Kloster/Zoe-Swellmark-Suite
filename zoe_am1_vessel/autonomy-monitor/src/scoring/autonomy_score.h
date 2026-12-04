#ifndef ZOE_AM1_SCORING_AUTONOMY_SCORE_H
#define ZOE_AM1_SCORING_AUTONOMY_SCORE_H

#include <array>
#include <vector>

namespace zoe::am1 {

struct AutonomyScore {
    double value{0.0};
    std::array<double, 8> components{};
    int n_components{0};
};

struct TransferComparison {
    double assisted_score{0.0};
    double unassisted_score{0.0};
    double transfer_delta{0.0};
    double retention_ratio{0.0};
};

double clamp01(double x);

AutonomyScore make_weighted_score(const std::vector<double>& raw_components,
                                  const std::vector<double>& weights);

TransferComparison compute_transfer_comparison(const AutonomyScore& assisted,
                                               const AutonomyScore& unassisted);

}  // namespace zoe::am1

#endif  // ZOE_AM1_SCORING_AUTONOMY_SCORE_H
