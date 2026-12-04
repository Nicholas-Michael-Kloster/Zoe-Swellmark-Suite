#include <cmath>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <vector>

#include "scoring/a_tau.h"

using namespace zoe::am1;

namespace {

constexpr double kTol = 1e-12;

void expect_true(bool cond, const char* label) {
    if (!cond) {
        std::cerr << "FAIL [" << label << "]\n";
        std::abort();
    }
}

void expect_near(double actual, double expected, double tol, const char* label) {
    if (!std::isfinite(actual) || std::fabs(actual - expected) > tol) {
        std::cerr << "FAIL [" << label << "]: actual=" << actual
                  << " expected=" << expected
                  << " diff=" << std::fabs(actual - expected)
                  << " tol=" << tol << "\n";
        std::abort();
    }
}

void test_a_tau_basic() {
    const std::vector<double> empty_p;
    expect_true(a_tau_count(empty_p, 0.5) == 0, "empty count");
    expect_near(a_tau_fraction(empty_p, 0.5), 0.0, kTol, "empty fraction");

    const std::vector<double> p{0.2, 0.5, 0.500001, 0.7, 0.9,
                                std::numeric_limits<double>::quiet_NaN()};
    // Strictly > tau: 0.5 is NOT > 0.5
    expect_true(a_tau_count(p, 0.5) == 3, "strict > 0.5 count");
    expect_near(a_tau_fraction(p, 0.5), 3.0 / 6.0, kTol, "strict > 0.5 fraction");
    expect_true(a_tau_count(p, 0.7) == 1, "strict > 0.7 count");
    expect_true(a_tau_count(p, 1.0) == 0, "strict > 1.0 count");
}

void test_kernels_and_boundary_identities() {
    for (KernelKind kind : {KernelKind::Uniform, KernelKind::Early, KernelKind::Late}) {
        expect_true(kernel_phi(kind, 0.0) == 0.0, "phi(0.0) == 0.0 strictly");
        expect_true(kernel_phi(kind, 1.0) == 1.0, "phi(1.0) == 1.0 strictly");
        expect_true(kernel_phi(kind, -0.25) == 0.0, "phi(-0.25) == 0.0");
        expect_true(kernel_phi(kind, 1.25) == 1.0, "phi(1.25) == 1.0");

        // Monotone CDF
        double prev = kernel_phi(kind, 0.0);
        for (int i = 1; i <= 20; ++i) {
            const double t = static_cast<double>(i) / 20.0;
            const double curr = kernel_phi(kind, t);
            expect_true(curr >= prev, "phi monotone non-decreasing");
            prev = curr;
        }

        // Density integral over [0, 1] via 1000-step midpoint rule == 1.0
        double density_sum = 0.0;
        for (int k = 0; k < 1000; ++k) {
            const double tau = (static_cast<double>(k) + 0.5) / 1000.0;
            density_sum += kernel_phi_prime(kind, tau) / 1000.0;
        }
        expect_near(density_sum, 1.0, kTol, "kernel_phi_prime integral == 1.0");

        // K_phi(all 1.0) == 1.0 and K_phi(all 0.0) == 0.0
        const std::vector<double> ones(10, 1.0);
        const std::vector<double> zeros(10, 0.0);
        expect_near(compute_k_phi(ones, kind), 1.0, kTol, "K_phi(all 1.0) == 1.0");
        expect_near(compute_k_phi(zeros, kind), 0.0, kTol, "K_phi(all 0.0) == 0.0");
        expect_near(compute_k_phi({}, kind), 0.0, kTol, "K_phi(empty) == 0.0");
    }

    // Kernel focus check: Early peaks near 0.70, Late peaks near 0.85
    expect_true(kernel_phi_prime(KernelKind::Early, 0.70) >
                    kernel_phi_prime(KernelKind::Late, 0.70),
                "Early density > Late at 0.70");
    expect_true(kernel_phi_prime(KernelKind::Late, 0.85) >
                    kernel_phi_prime(KernelKind::Early, 0.85),
                "Late density > Early at 0.85");

    // Monotonicity of K_phi under pointwise improvement
    const std::vector<double> low_p{0.40, 0.55, 0.65, 0.72};
    const std::vector<double> high_p{0.60, 0.75, 0.88, 0.95};
    for (KernelKind kind : {KernelKind::Uniform, KernelKind::Early, KernelKind::Late}) {
        expect_true(compute_k_phi(high_p, kind) > compute_k_phi(low_p, kind),
                    "K_phi monotone under score improvement");
    }

    bool threw_grid = false;
    try {
        (void)compute_k_phi(low_p, KernelKind::Uniform, 0);
    } catch (const std::invalid_argument&) {
        threw_grid = true;
    }
    expect_true(threw_grid, "compute_k_phi throws on grid_steps <= 0");
}

void test_sliding_a_tau_alerts() {
    // 1. Kinematic instability flag enters window and later slides out.
    {
        const std::vector<double> p{0.9, 0.9, 0.6, 0.9, 0.9, 0.9};
        const std::vector<bool> flags{false, false, true, false, false, false};
        const auto res = compute_sliding_a_tau(p, flags, 3);
        expect_true(res.size() == 6, "sliding size == 6");
        expect_true(!res[0].instability_alert, "no alert at 0");
        expect_true(!res[1].instability_alert, "no alert at 1");
        expect_true(res[2].instability_alert &&
                        res[2].alert_reason == "kinematic_instability_flag",
                    "kinematic alert at 2");
        expect_true(res[3].instability_alert &&
                        res[3].alert_reason == "kinematic_instability_flag",
                    "kinematic alert still in window at 3");
        expect_true(res[4].instability_alert &&
                        res[4].alert_reason == "kinematic_instability_flag",
                    "kinematic alert still in window at 4");
        expect_true(!res[5].instability_alert, "kinematic alert slid out at 5");
    }

    // 2. Low bandpass A_0.5 < 0.40 once window length >= min(window_size, 4).
    {
        const std::vector<double> p{0.30, 0.30, 0.30, 0.30, 0.80};
        const std::vector<bool> flags(5, false);
        const auto res = compute_sliding_a_tau(p, flags, 10);
        // Indices 0..2 have window lengths 1..3 < 4, so low_bandpass_a05 must NOT trigger yet.
        expect_true(!res[0].instability_alert, "len 1 below min_w=4");
        expect_true(!res[1].instability_alert, "len 2 below min_w=4");
        expect_true(!res[2].instability_alert, "len 3 below min_w=4");
        expect_true(res[3].instability_alert &&
                        res[3].alert_reason == "low_bandpass_a05",
                    "low_bandpass_a05 triggers at len 4");
    }

    // 3. Sharp A_0.7 drop >= 0.30 for i >= 3 (including exact 0.7 - 0.4 == 0.30).
    {
        // Window size 10: first 4 cycles above 0.7 -> a_07=1.0; then add 0.4 -> 4/5 = 0.8 (drop 0.2).
        // With window size 2: [0.9, 0.9, 0.9, 0.4] -> at i=2 a_07=1.0, at i=3 [0.9, 0.4] a_07=0.5 (drop 0.5 >= 0.30, a_05=0.5 >= 0.40).
        const std::vector<double> p{0.90, 0.90, 0.90, 0.60};
        const std::vector<bool> flags(4, false);
        const auto res = compute_sliding_a_tau(p, flags, 2);
        expect_true(!res[2].instability_alert, "no alert at i=2");
        expect_true(res[3].instability_alert &&
                        res[3].alert_reason == "sharp_a07_drop",
                    "sharp_a07_drop at i=3");
    }
}

}  // namespace

int main() {
    test_a_tau_basic();
    test_kernels_and_boundary_identities();
    test_sliding_a_tau_alerts();
    std::cout << "test_a_tau: ALL PASSED\n";
    return 0;
}
