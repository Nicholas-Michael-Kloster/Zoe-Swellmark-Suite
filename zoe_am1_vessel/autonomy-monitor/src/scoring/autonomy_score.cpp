#include "scoring/autonomy_score.h"

#include <cmath>
#include <stdexcept>

namespace zoe::am1 {

double clamp01(double x) {
    if (!std::isfinite(x) || x <= 0.0) {
        return 0.0;
    }
    if (x >= 1.0) {
        return 1.0;
    }
    return x;
}

AutonomyScore make_weighted_score(const std::vector<double>& raw_components,
                                  const std::vector<double>& weights) {
    if (raw_components.size() != weights.size()) {
        throw std::invalid_argument("raw_components and weights must have equal size");
    }
    if (raw_components.empty() || raw_components.size() > 8) {
        throw std::invalid_argument("component count must be in [1, 8]");
    }

    double weight_sum = 0.0;
    for (double w : weights) {
        if (!std::isfinite(w) || w < 0.0) {
            throw std::invalid_argument("weights must be finite and non-negative");
        }
        weight_sum += w;
    }
    if (std::fabs(weight_sum - 1.0) > 1e-9) {
        throw std::invalid_argument("weights must sum to 1.0 within 1e-9");
    }

    AutonomyScore out;
    out.n_components = static_cast<int>(raw_components.size());
    out.components.fill(0.0);

    double total = 0.0;
    for (size_t i = 0; i < raw_components.size(); ++i) {
        const double c = clamp01(raw_components[i]);
        out.components[i] = c;
        total += c * weights[i];
    }
    out.value = clamp01(total);
    return out;
}

TransferComparison compute_transfer_comparison(const AutonomyScore& assisted,
                                               const AutonomyScore& unassisted) {
    TransferComparison cmp;
    cmp.assisted_score = clamp01(assisted.value);
    cmp.unassisted_score = clamp01(unassisted.value);
    cmp.transfer_delta = cmp.assisted_score - cmp.unassisted_score;
    cmp.retention_ratio = (cmp.assisted_score > 1e-9)
                              ? clamp01(cmp.unassisted_score / cmp.assisted_score)
                              : 0.0;
    return cmp;
}

}  // namespace zoe::am1
