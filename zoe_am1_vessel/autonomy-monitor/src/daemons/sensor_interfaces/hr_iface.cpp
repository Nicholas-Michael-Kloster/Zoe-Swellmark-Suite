#include "daemons/sensor_interfaces/hr_iface.h"

#include <algorithm>
#include <cmath>
#include <random>
#include <stdexcept>

namespace zoe::am1 {

std::vector<HrSample> generate_synthetic_hr_samples(
    int n_cycles,
    uint32_t seed,
    int instability_cycle,
    double hr_rest_bpm,
    int rate_hz) {
    if (n_cycles <= 0) {
        throw std::invalid_argument("n_cycles must be positive");
    }
    if (rate_hz <= 0) {
        throw std::invalid_argument("rate_hz must be positive");
    }

    std::mt19937 rng(seed ^ 0x517CC1B7U);
    std::normal_distribution<double> hr_noise(0.0, 0.5);

    const double cycle_duration_s = 1.10;
    const double total_duration_s = static_cast<double>(n_cycles) * cycle_duration_s;
    const double dt_s = 1.0 / static_cast<double>(rate_hz);
    const int n_samples = std::max(2, static_cast<int>(std::ceil(total_duration_s * rate_hz)) + 1);

    std::vector<HrSample> samples;
    samples.reserve(static_cast<size_t>(n_samples));

    for (int i = 0; i < n_samples; ++i) {
        const double t_s = static_cast<double>(i) * dt_s;
        const int c_est = static_cast<int>(t_s / cycle_duration_s);
        const double progress = std::min(1.0, t_s / std::max(1e-6, total_duration_s));
        double hr = hr_rest_bpm + 12.0 + 10.0 * progress + hr_noise(rng);
        if (c_est == instability_cycle) {
            hr += 12.0;
        }
        samples.push_back(HrSample{t_s, std::clamp(hr, 40.0, 200.0)});
    }
    return samples;
}

std::vector<HrSample> generate_hr_samples_aligned(
    const std::vector<CanTelemetrySample>& can_samples,
    uint32_t seed,
    int instability_cycle,
    double hr_rest_bpm) {
    if (can_samples.empty()) {
        return {};
    }

    std::mt19937 rng(seed ^ 0x517CC1B7U);
    std::normal_distribution<double> hr_noise(0.0, 0.5);

    const double t_start = can_samples.front().timestamp_s;
    const double t_end = std::max(t_start + 0.1, can_samples.back().timestamp_s);
    const double span = t_end - t_start;

    std::vector<HrSample> samples;
    const int n_samples = std::max(2, static_cast<int>(std::ceil(span * 10.0)) + 1);
    samples.reserve(static_cast<size_t>(n_samples));

    const double instab_t =
        (instability_cycle >= 0) ? (t_start + static_cast<double>(instability_cycle) * 1.10) : -1e9;

    for (int i = 0; i < n_samples; ++i) {
        const double frac = static_cast<double>(i) / static_cast<double>(n_samples - 1);
        const double t_s = t_start + frac * span;
        double hr = hr_rest_bpm + 12.0 + 10.0 * frac + hr_noise(rng);
        if (instability_cycle >= 0 && t_s >= instab_t && t_s < instab_t + 1.10) {
            hr += 12.0;
        }
        samples.push_back(HrSample{t_s, std::clamp(hr, 40.0, 200.0)});
    }
    return samples;
}

}  // namespace zoe::am1
