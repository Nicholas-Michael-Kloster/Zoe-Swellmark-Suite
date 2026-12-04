#ifndef ZOE_AM1_DAEMONS_IMU_IFACE_H
#define ZOE_AM1_DAEMONS_IMU_IFACE_H

#include <cstdint>
#include <vector>

#include "features/knee_features.h"

namespace zoe::am1 {

std::vector<ImuSample> generate_synthetic_imu_samples(
    int n_cycles,
    uint32_t seed = 42,
    int instability_cycle = 7,
    int rate_hz = 100);

std::vector<ImuSample> generate_imu_samples_aligned(
    const std::vector<CanTelemetrySample>& can_samples,
    uint32_t seed = 42,
    int instability_cycle = 7);

}  // namespace zoe::am1

#endif  // ZOE_AM1_DAEMONS_IMU_IFACE_H
