#include "scoring/a_tau.h"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace zoe::am1 {

namespace {

constexpr double kEarlyMu = 0.70;
constexpr double kLateMu = 0.85;
constexpr double kKernelSigma = 0.12;
constexpr int kCanonicalQuadSteps = 1000;

double raw_gaussian(double mu, double tau) {
    const double z = (tau - mu) / kKernelSigma;
    return std::exp(-0.5 * z * z);
}

double kernel_normalization(KernelKind kind, int steps) {
    if (kind == KernelKind::Uniform) {
        return 1.0;
    }
    const double mu = (kind == KernelKind::Early) ? kEarlyMu : kLateMu;
    double sum = 0.0;
    const double inv_n = 1.0 / static_cast<double>(steps);
    for (int k = 0; k < steps; ++k) {
        const double tau = (static_cast<double>(k) + 0.5) * inv_n;
        sum += raw_gaussian(mu, tau);
    }
    return sum * inv_n;
}

}  // namespace

int a_tau_count(const std::vector<double>& p, double tau) {
    if (!std::isfinite(tau)) {
        return 0;
    }
    int count = 0;
    for (double x : p) {
        if (std::isfinite(x) && x > tau) {
            ++count;
        }
    }
    return count;
}

double a_tau_fraction(const std::vector<double>& p, double tau) {
    if (p.empty()) {
        return 0.0;
    }
    return static_cast<double>(a_tau_count(p, tau)) /
           static_cast<double>(p.size());
}

double kernel_phi_prime(KernelKind kind, double tau) {
    if (!std::isfinite(tau) || tau < 0.0 || tau > 1.0) {
        return 0.0;
    }
    if (kind == KernelKind::Uniform) {
        return 1.0;
    }
    const double mu = (kind == KernelKind::Early) ? kEarlyMu : kLateMu;
    static const double early_norm =
        kernel_normalization(KernelKind::Early, kCanonicalQuadSteps);
    static const double late_norm =
        kernel_normalization(KernelKind::Late, kCanonicalQuadSteps);
    const double norm = (kind == KernelKind::Early) ? early_norm : late_norm;
    return raw_gaussian(mu, tau) / norm;
}

double kernel_phi(KernelKind kind, double tau) {
    if (!std::isfinite(tau) || tau <= 0.0) {
        return 0.0;
    }
    if (tau >= 1.0) {
        return 1.0;
    }
    if (kind == KernelKind::Uniform) {
        return tau;
    }
    // Deterministic midpoint integral of normalized phi'(u) on [0, tau].
    const double h = tau / static_cast<double>(kCanonicalQuadSteps);
    double accum = 0.0;
    for (int k = 0; k < kCanonicalQuadSteps; ++k) {
        const double u = (static_cast<double>(k) + 0.5) * h;
        accum += kernel_phi_prime(kind, u);
    }
    const double val = accum * h;
    if (val < 0.0) {
        return 0.0;
    }
    if (val > 1.0) {
        return 1.0;
    }
    return val;
}

double compute_k_phi(const std::vector<double>& p,
                     KernelKind kind,
                     int grid_steps) {
    if (grid_steps <= 0) {
        throw std::invalid_argument("grid_steps must be positive");
    }
    if (p.empty()) {
        return 0.0;
    }

    std::vector<double> raw_weights(static_cast<size_t>(grid_steps), 0.0);
    double weight_sum = 0.0;
    const double inv_n = 1.0 / static_cast<double>(grid_steps);
    for (int k = 0; k < grid_steps; ++k) {
        const double tau_k = (static_cast<double>(k) + 0.5) * inv_n;
        const double w = kernel_phi_prime(kind, tau_k);
        raw_weights[static_cast<size_t>(k)] = w;
        weight_sum += w;
    }
    if (weight_sum <= 0.0) {
        return 0.0;
    }

    double k_phi = 0.0;
    for (int k = 0; k < grid_steps; ++k) {
        const double tau_k = (static_cast<double>(k) + 0.5) * inv_n;
        const double wk = raw_weights[static_cast<size_t>(k)] / weight_sum;
        k_phi += wk * a_tau_fraction(p, tau_k);
    }
    return k_phi;
}

std::vector<WindowedATau> compute_sliding_a_tau(
    const std::vector<double>& p,
    const std::vector<bool>& instability_flags,
    size_t window_size) {
    std::vector<WindowedATau> out;
    if (p.empty()) {
        return out;
    }
    const size_t effective_w = std::max<size_t>(1, window_size);
    out.reserve(p.size());

    for (size_t i = 0; i < p.size(); ++i) {
        const size_t start = (i + 1 > effective_w) ? (i + 1 - effective_w) : 0;
        const size_t w_len = i - start + 1;
        std::vector<double> win_p(p.begin() + static_cast<std::ptrdiff_t>(start),
                                  p.begin() + static_cast<std::ptrdiff_t>(i + 1));

        WindowedATau entry;
        entry.end_index = i;
        entry.a_05_w = a_tau_fraction(win_p, 0.50);
        entry.a_07_w = a_tau_fraction(win_p, 0.70);
        entry.k_uniform = compute_k_phi(win_p, KernelKind::Uniform);
        entry.k_early = compute_k_phi(win_p, KernelKind::Early);
        entry.k_late = compute_k_phi(win_p, KernelKind::Late);

        bool has_flag = false;
        for (size_t j = start; j <= i; ++j) {
            if (j < instability_flags.size() && instability_flags[j]) {
                has_flag = true;
                break;
            }
        }

        if (has_flag) {
            entry.instability_alert = true;
            entry.alert_reason = "kinematic_instability_flag";
        } else if (w_len >= std::min(effective_w, size_t{4}) &&
                   entry.a_05_w < (0.40 - 1e-12)) {
            entry.instability_alert = true;
            entry.alert_reason = "low_bandpass_a05";
        } else if (i >= 3 &&
                   (out[i - 1].a_07_w - entry.a_07_w) >= (0.30 - 1e-12)) {
            entry.instability_alert = true;
            entry.alert_reason = "sharp_a07_drop";
        }

        out.push_back(std::move(entry));
    }
    return out;
}

}  // namespace zoe::am1
