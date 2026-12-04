#include "daemons/sensor_interfaces/imu_iface.h"

#include <algorithm>
#include <cmath>
#include <random>
#include <stdexcept>

namespace zoe::am1 {

std::vector<ImuSample> generate_synthetic_imu_samples(
    int n_cycles,
    uint32_t seed,
    int instability_cycle,
    int rate_hz) {
    if (n_cycles <= 0) {
        throw std::invalid_argument("n_cycles must be positive");
    }
    if (rate_hz <= 0) {
        throw std::invalid_argument("rate_hz must be positive");
    }

    constexpr double kTwoPi = 6.28318530717958647692;
    std::mt19937 rng(seed ^ 0x9E3779B9U);
    std::normal_distribution<double> accel_noise(0.0, 0.03);

    const double cycle_duration_s = 1.10;
    const int steps_per_cycle = std::max(
        10, static_cast<int>(std::lround(cycle_duration_s * static_cast<double>(rate_hz))));
    const double dt_s = 1.0 / static_cast<double>(rate_hz);

    std::vector<ImuSample> samples;
    samples.reserve(static_cast<size_t>(n_cycles) * static_cast<size_t>(steps_per_cycle));

    int tick = 0;
    for (int c = 0; c < n_cycles; ++c) {
        const bool is_instab = (c == instability_cycle);
        for (int k = 0; k < steps_per_cycle; ++k) {
            const double phase =
                static_cast<double>(k) / static_cast<double>(steps_per_cycle);
            const double t_s = static_cast<double>(tick) * dt_s;
            const double pitch_deg = 12.0 * std::sin(kTwoPi * phase);
            const double gyro_dps = 65.0 * std::cos(kTwoPi * phase);
            double accel_norm_g = 1.02 + 0.15 * std::sin(kTwoPi * phase) + accel_noise(rng);
            if (is_instab && k == (steps_per_cycle / 2)) {
                accel_norm_g = 3.25;  // > 2.8 g instability spike
            }
            samples.push_back(ImuSample{t_s, pitch_deg, gyro_dps, std::max(0.1, accel_norm_g)});
            ++tick;
        }
    }
    return samples;
}

std::vector<ImuSample> generate_imu_samples_aligned(
    const std::vector<CanTelemetrySample>& can_samples,
    uint32_t seed,
    int instability_cycle) {
    if (can_samples.empty()) {
        return {};
    }

    constexpr double kTwoPi = 6.28318530717958647692;
    std::mt19937 rng(seed ^ 0x9E3779B9U);
    std::normal_distribution<double> accel_noise(0.0, 0.03);

    std::vector<ImuSample> samples;
    samples.reserve(can_samples.size());

    int cycle_idx = 0;
    bool spiked_in_cycle = false;
    for (size_t i = 0; i < can_samples.size(); ++i) {
        if (i > 0 &&
            can_samples[i - 1].gait_phase_0_1 >= 0.80 &&
            can_samples[i].gait_phase_0_1 < 0.25) {
            ++cycle_idx;
            spiked_in_cycle = false;
        }
        const double phase = can_samples[i].gait_phase_0_1;
        const double pitch_deg = 12.0 * std::sin(kTwoPi * phase);
        const double gyro_dps = 65.0 * std::cos(kTwoPi * phase);
        double accel_norm_g = 1.02 + 0.15 * std::sin(kTwoPi * phase) + accel_noise(rng);
        if (cycle_idx == instability_cycle && !spiked_in_cycle && phase >= 0.45) {
            accel_norm_g = 3.25;
            spiked_in_cycle = true;
        }
        samples.push_back(ImuSample{
            can_samples[i].timestamp_s,
            pitch_deg,
            gyro_dps,
            std::max(0.1, accel_norm_g)});
    }
    return samples;
}

}  // namespace zoe::am1
