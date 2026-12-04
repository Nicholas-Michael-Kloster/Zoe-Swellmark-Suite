#include "features/knee_features.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <limits>
#include <utility>

#include "scoring/autonomy_score.h"

namespace zoe::am1 {

namespace {

double interpolate_hr(const std::vector<HrSample>& sorted_hr,
                      double t_query,
                      double fallback_hr) {
    if (sorted_hr.empty()) {
        return fallback_hr;
    }
    if (sorted_hr.size() == 1 || t_query <= sorted_hr.front().timestamp_s) {
        return sorted_hr.front().hr_bpm;
    }
    if (t_query >= sorted_hr.back().timestamp_s) {
        return sorted_hr.back().hr_bpm;
    }

    auto it = std::lower_bound(
        sorted_hr.begin(),
        sorted_hr.end(),
        t_query,
        [](const HrSample& sample, double t) { return sample.timestamp_s < t; });

    if (it == sorted_hr.begin()) {
        return it->hr_bpm;
    }
    if (it == sorted_hr.end()) {
        return sorted_hr.back().hr_bpm;
    }
    const HrSample& right = *it;
    const HrSample& left = *(it - 1);
    const double dt = right.timestamp_s - left.timestamp_s;
    if (dt <= 1e-9) {
        return right.hr_bpm;
    }
    const double alpha = (t_query - left.timestamp_s) / dt;
    return left.hr_bpm + alpha * (right.hr_bpm - left.hr_bpm);
}

}  // namespace

std::vector<SegmentedKneeCycle> segment_knee_cycles(
    const std::vector<CanTelemetrySample>& can_samples,
    const std::vector<ImuSample>& imu_samples,
    const std::vector<HrSample>& hr_samples,
    const SessionSubjectMeta& meta) {
    std::vector<SegmentedKneeCycle> cycles;
    if (can_samples.size() < 5) {
        return cycles;
    }

    std::vector<CanTelemetrySample> can = can_samples;
    std::stable_sort(
        can.begin(),
        can.end(),
        [](const CanTelemetrySample& a, const CanTelemetrySample& b) {
            return a.timestamp_s < b.timestamp_s;
        });

    std::vector<ImuSample> imu = imu_samples;
    std::stable_sort(
        imu.begin(),
        imu.end(),
        [](const ImuSample& a, const ImuSample& b) {
            return a.timestamp_s < b.timestamp_s;
        });

    std::vector<HrSample> hr = hr_samples;
    std::stable_sort(
        hr.begin(),
        hr.end(),
        [](const HrSample& a, const HrSample& b) {
            return a.timestamp_s < b.timestamp_s;
        });

    // Identify heel-strike boundaries on gait_phase_0_1 wraparound.
    std::vector<size_t> boundaries;
    boundaries.push_back(0);
    for (size_t i = 1; i < can.size(); ++i) {
        if (can[i - 1].gait_phase_0_1 >= 0.80 && can[i].gait_phase_0_1 < 0.25) {
            boundaries.push_back(i);
        }
    }
    boundaries.push_back(can.size());

    int cycle_counter = 0;
    for (size_t b = 0; b + 1 < boundaries.size(); ++b) {
        const size_t start = boundaries[b];
        const size_t end = boundaries[b + 1];
        if (end <= start) {
            continue;
        }
        const size_t n_samples = end - start;
        if (n_samples < 5) {
            continue;
        }

        const double t_start = can[start].timestamp_s;
        const double t_end = (end < can.size())
                                 ? can[end].timestamp_s
                                 : can[end - 1].timestamp_s;
        const double duration_s = t_end - t_start;
        if (!std::isfinite(duration_s) || duration_s < 0.40) {
            continue;
        }

        double min_angle = std::numeric_limits<double>::infinity();
        double max_angle = -std::numeric_limits<double>::infinity();
        double sum_torque_sq = 0.0;
        size_t stance_count = 0;
        bool can_fault = false;

        for (size_t i = start; i < end; ++i) {
            const auto& s = can[i];
            if (std::isfinite(s.angle_deg)) {
                min_angle = std::min(min_angle, s.angle_deg);
                max_angle = std::max(max_angle, s.angle_deg);
            }
            if (std::isfinite(s.torque_nm)) {
                sum_torque_sq += s.torque_nm * s.torque_nm;
            }
            if (s.gait_phase_0_1 < 0.62) {
                ++stance_count;
            }
            if (!s.status_ok) {
                can_fault = true;
            }
        }

        if (!std::isfinite(min_angle) || !std::isfinite(max_angle)) {
            continue;
        }

        const double rom_deg = std::max(0.0, max_angle - min_angle);
        const double peak_flexion_deg = max_angle;
        const double rms_torque =
            std::sqrt(sum_torque_sq / static_cast<double>(n_samples));
        const double stance_fraction =
            static_cast<double>(stance_count) / static_cast<double>(n_samples);

        double sum_d2_sq = 0.0;
        size_t d2_count = 0;
        for (size_t i = start + 1; i + 1 < end; ++i) {
            const double dt1 = can[i].timestamp_s - can[i - 1].timestamp_s;
            const double dt2 = can[i + 1].timestamp_s - can[i].timestamp_s;
            const double dt_avg = 0.5 * (dt1 + dt2);
            if (dt1 > 1e-6 && dt2 > 1e-6 && dt_avg > 1e-6) {
                const double v1 = (can[i].angle_deg - can[i - 1].angle_deg) / dt1;
                const double v2 = (can[i + 1].angle_deg - can[i].angle_deg) / dt2;
                const double d2 = (v2 - v1) / dt_avg;
                if (std::isfinite(d2)) {
                    sum_d2_sq += d2 * d2;
                    ++d2_count;
                }
            }
        }
        const double rms_d2 =
            (d2_count > 0) ? std::sqrt(sum_d2_sq / static_cast<double>(d2_count)) : 0.0;
        const double jerk_norm = clamp01(rms_d2 / 1500.0);

        bool imu_spike = false;
        auto imu_it = std::lower_bound(
            imu.begin(),
            imu.end(),
            t_start,
            [](const ImuSample& sample, double t) { return sample.timestamp_s < t; });
        for (; imu_it != imu.end() && imu_it->timestamp_s <= t_end; ++imu_it) {
            if (std::isfinite(imu_it->accel_norm_g) && imu_it->accel_norm_g > 2.8) {
                imu_spike = true;
                break;
            }
        }

        const double t_mid = 0.5 * (t_start + t_end);
        const double hr_bpm = interpolate_hr(hr, t_mid, meta.hr_rest_bpm);

        SegmentedKneeCycle seg;
        seg.cycle_idx = cycle_counter++;
        seg.t_start_s = t_start;
        seg.t_end_s = t_end;
        seg.input.rom_deg = rom_deg;
        seg.input.peak_flexion_deg = peak_flexion_deg;
        seg.input.assist_torque_nm = rms_torque;
        seg.input.stance_fraction = stance_fraction;
        seg.input.jerk_norm = jerk_norm;
        seg.input.pain_0_10 = meta.pain_0_10;
        seg.input.fatigue_0_10 = meta.fatigue_0_10;
        seg.input.hr_bpm = hr_bpm;
        seg.input.hr_rest_bpm = meta.hr_rest_bpm;
        seg.input.instability_flag = can_fault || imu_spike || (rom_deg < 10.0);

        cycles.push_back(seg);
    }

    return cycles;
}

}  // namespace zoe::am1
