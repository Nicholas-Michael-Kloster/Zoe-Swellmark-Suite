#ifndef ZOE_AM1_SCORING_A_TAU_H
#define ZOE_AM1_SCORING_A_TAU_H

#include <cstddef>
#include <string>
#include <vector>

namespace zoe::am1 {

enum class KernelKind {
    Uniform,
    Early,
    Late
};

struct WindowedATau {
    size_t end_index{0};
    double a_05_w{0.0};
    double a_07_w{0.0};
    double k_uniform{0.0};
    double k_early{0.0};
    double k_late{0.0};
    bool instability_alert{false};
    std::string alert_reason;
};

int a_tau_count(const std::vector<double>& p, double tau);
double a_tau_fraction(const std::vector<double>& p, double tau);

double kernel_phi(KernelKind kind, double tau);
double kernel_phi_prime(KernelKind kind, double tau);

double compute_k_phi(const std::vector<double>& p,
                     KernelKind kind,
                     int grid_steps = 1000);

std::vector<WindowedATau> compute_sliding_a_tau(
    const std::vector<double>& p,
    const std::vector<bool>& instability_flags,
    size_t window_size = 10);

}  // namespace zoe::am1

#endif  // ZOE_AM1_SCORING_A_TAU_H
