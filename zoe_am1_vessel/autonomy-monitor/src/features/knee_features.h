#ifndef ZOE_AM1_FEATURES_KNEE_FEATURES_H
#define ZOE_AM1_FEATURES_KNEE_FEATURES_H

#include <cstdint>
#include <vector>

#include "scoring/knee_gait.h"

namespace zoe::am1 {

struct CanTelemetrySample {
    double timestamp_s{0.0};
    double angle_deg{0.0};
    double torque_nm{0.0};
    double gait_phase_0_1{0.0};
    uint8_t assist_mode{0};
    bool status_ok{true};
};

struct ImuSample {
    double timestamp_s{0.0};
    double pitch_deg{0.0};
    double gyro_dps{0.0};
    double accel_norm_g{1.0};
};

struct HrSample {
    double timestamp_s{0.0};
    double hr_bpm{75.0};
};

struct SessionSubjectMeta {
    double pain_0_10{1.0};
    double fatigue_0_10{1.5};
    double hr_rest_bpm{70.0};
};

struct SegmentedKneeCycle {
    int cycle_idx{0};
    double t_start_s{0.0};
    double t_end_s{0.0};
    KneeCycleInput input;
};

std::vector<SegmentedKneeCycle> segment_knee_cycles(
    const std::vector<CanTelemetrySample>& can_samples,
    const std::vector<ImuSample>& imu_samples,
    const std::vector<HrSample>& hr_samples,
    const SessionSubjectMeta& meta);

}  // namespace zoe::am1

#endif  // ZOE_AM1_FEATURES_KNEE_FEATURES_H
