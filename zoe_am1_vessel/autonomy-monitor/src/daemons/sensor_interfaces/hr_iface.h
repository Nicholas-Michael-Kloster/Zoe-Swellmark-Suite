#ifndef ZOE_AM1_DAEMONS_HR_IFACE_H
#define ZOE_AM1_DAEMONS_HR_IFACE_H

#include <cstdint>
#include <vector>

#include "features/knee_features.h"

namespace zoe::am1 {

std::vector<HrSample> generate_synthetic_hr_samples(
    int n_cycles,
    uint32_t seed = 42,
    int instability_cycle = 7,
    double hr_rest_bpm = 70.0,
    int rate_hz = 10);

std::vector<HrSample> generate_hr_samples_aligned(
    const std::vector<CanTelemetrySample>& can_samples,
    uint32_t seed = 42,
    int instability_cycle = 7,
    double hr_rest_bpm = 70.0);

}  // namespace zoe::am1

#endif  // ZOE_AM1_DAEMONS_HR_IFACE_H
