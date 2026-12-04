#include "daemons/sensor_interfaces/knee_exo_iface.h"

#include <algorithm>
#include <cmath>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <random>
#include <stdexcept>

namespace zoe::am1 {

namespace {

void write_le16(uint8_t* dst, uint16_t val) {
    dst[0] = static_cast<uint8_t>(val & 0xFFU);
    dst[1] = static_cast<uint8_t>((val >> 8U) & 0xFFU);
}

void write_le32(uint8_t* dst, uint32_t val) {
    dst[0] = static_cast<uint8_t>(val & 0xFFU);
    dst[1] = static_cast<uint8_t>((val >> 8U) & 0xFFU);
    dst[2] = static_cast<uint8_t>((val >> 16U) & 0xFFU);
    dst[3] = static_cast<uint8_t>((val >> 24U) & 0xFFU);
}

int16_t read_le_i16(const uint8_t* src) {
    const uint16_t u = static_cast<uint16_t>(src[0]) |
                       (static_cast<uint16_t>(src[1]) << 8U);
    return static_cast<int16_t>(u);
}

uint16_t read_le_u16(const uint8_t* src) {
    return static_cast<uint16_t>(src[0]) |
           (static_cast<uint16_t>(src[1]) << 8U);
}

Am1CanFrameRecord make_record(uint32_t ts_ms,
                              uint16_t can_id,
                              uint8_t dlc,
                              uint8_t flags) {
    Am1CanFrameRecord rec{};
    rec.timestamp_ms = ts_ms;
    rec.can_id = can_id;
    rec.dlc = dlc;
    rec.flags = flags;
    std::memset(rec.data, 0, sizeof(rec.data));
    return rec;
}

}  // namespace

std::vector<Am1CanFrameRecord> generate_synthetic_can_frames(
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
    std::mt19937 rng(seed);
    std::normal_distribution<double> angle_noise(0.0, 0.20);
    std::normal_distribution<double> torque_noise(0.0, 0.25);

    const double cycle_duration_s = 1.10;
    const int steps_per_cycle = std::max(
        10, static_cast<int>(std::lround(cycle_duration_s * static_cast<double>(rate_hz))));
    const double dt_ms = 1000.0 / static_cast<double>(rate_hz);

    std::vector<Am1CanFrameRecord> frames;
    frames.reserve(static_cast<size_t>(n_cycles) *
                   static_cast<size_t>(steps_per_cycle) * 6U);

    uint16_t seq = 0;
    uint32_t tick_idx = 0;

    for (int c = 0; c < n_cycles; ++c) {
        const bool is_instab = (c == instability_cycle);
        const double rom_target =
            is_instab ? 34.0 : (54.0 + 0.4 * static_cast<double>(c % 5));
        const double torque_amp =
            is_instab ? 26.0 : (11.0 - 0.35 * static_cast<double>(c % 6));

        for (int k = 0; k < steps_per_cycle; ++k) {
            const double phase =
                static_cast<double>(k) / static_cast<double>(steps_per_cycle);
            const uint32_t ts_ms =
                static_cast<uint32_t>(std::lround(static_cast<double>(tick_idx) * dt_ms));

            const double swing =
                0.5 * (1.0 - std::cos(kTwoPi * std::fmod(phase + 0.28, 1.0)));
            const double stance_bump =
                0.28 * std::exp(-std::pow((phase - 0.16) / 0.10, 2.0));
            double angle_deg = 2.0 + rom_target * (0.85 * swing + 0.20 * stance_bump) +
                               angle_noise(rng);
            if (is_instab && (k % 2 == 1)) {
                angle_deg += 4.5 * std::sin(kTwoPi * 7.0 * phase);
            }
            const double vel_dps =
                (rom_target * 0.85 * kTwoPi / cycle_duration_s) *
                0.5 * std::sin(kTwoPi * std::fmod(phase + 0.28, 1.0));

            const double torque_nm =
                torque_amp * (0.45 + 0.55 * std::sin(kTwoPi * phase)) +
                torque_noise(rng);
            const double current_ma = torque_nm * 180.0;

            const uint8_t frame_flags = is_instab ? 0x01U : 0x00U;
            const uint8_t foot_contact = (phase < 0.60) ? 1U : 0U;
            const uint8_t status_flags = is_instab ? 0x02U : 0x01U;

            // 0x100: angle & velocity
            {
                auto rec = make_record(ts_ms, 0x100, 4, frame_flags);
                const int16_t ang_i = static_cast<int16_t>(std::lround(angle_deg * 100.0));
                const int16_t vel_i = static_cast<int16_t>(std::lround(vel_dps * 100.0));
                write_le16(&rec.data[0], static_cast<uint16_t>(ang_i));
                write_le16(&rec.data[2], static_cast<uint16_t>(vel_i));
                frames.push_back(rec);
            }
            // 0x101: torque & current
            {
                auto rec = make_record(ts_ms, 0x101, 4, frame_flags);
                const int16_t trq_i = static_cast<int16_t>(std::lround(torque_nm * 100.0));
                const int16_t cur_i = static_cast<int16_t>(std::lround(current_ma));
                write_le16(&rec.data[0], static_cast<uint16_t>(trq_i));
                write_le16(&rec.data[2], static_cast<uint16_t>(cur_i));
                frames.push_back(rec);
            }
            // 0x102: gait phase & foot contact
            {
                auto rec = make_record(ts_ms, 0x102, 3, frame_flags);
                const uint16_t phase_u =
                    static_cast<uint16_t>(std::lround(phase * 10000.0));
                write_le16(&rec.data[0], phase_u);
                rec.data[2] = foot_contact;
                frames.push_back(rec);
            }
            // 0x103: assist mode, pattern id, gain pct
            {
                auto rec = make_record(ts_ms, 0x103, 3, frame_flags);
                rec.data[0] = is_instab ? 2U : 1U;
                rec.data[1] = 1U;
                rec.data[2] = is_instab ? 85U : 55U;
                frames.push_back(rec);
            }
            // 0x10F: exo clock ms
            {
                auto rec = make_record(ts_ms, 0x10F, 4, frame_flags);
                write_le32(&rec.data[0], ts_ms);
                frames.push_back(rec);
            }
            // 0x1FF: status flags & sequence
            {
                auto rec = make_record(ts_ms, 0x1FF, 3, frame_flags);
                rec.data[0] = status_flags;
                write_le16(&rec.data[1], seq++);
                frames.push_back(rec);
            }

            ++tick_idx;
        }
    }

    return frames;
}

std::vector<Am1CanFrameRecord> read_can_binary_file(const std::string& path) {
    std::error_code ec;
    const auto file_size = std::filesystem::file_size(path, ec);
    if (ec) {
        throw std::runtime_error("Unable to stat CAN binary file: " + path);
    }
    if (file_size == 0 || (file_size % sizeof(Am1CanFrameRecord)) != 0) {
        throw std::runtime_error(
            "Invalid CAN binary file size (expected non-zero multiple of 16 bytes): " + path);
    }

    std::ifstream ifs(path, std::ios::binary);
    if (!ifs.is_open()) {
        throw std::runtime_error("Unable to open CAN binary file: " + path);
    }

    std::vector<Am1CanFrameRecord> records(file_size / sizeof(Am1CanFrameRecord));
    ifs.read(reinterpret_cast<char*>(records.data()),
             static_cast<std::streamsize>(file_size));
    if (!ifs.good()) {
        throw std::runtime_error("Failed reading CAN binary file: " + path);
    }
    return records;
}

std::vector<CanTelemetrySample> decode_can_frames(
    const std::vector<Am1CanFrameRecord>& records) {
    std::vector<CanTelemetrySample> samples;
    if (records.empty()) {
        return samples;
    }

    CanTelemetrySample cur{};
    cur.status_ok = true;
    bool has_angle = false;
    bool has_torque = false;
    bool has_phase = false;
    uint32_t cur_ts = records.front().timestamp_ms;

    auto flush_tick = [&]() {
        if (has_angle && has_torque && has_phase) {
            samples.push_back(cur);
        }
        cur = CanTelemetrySample{};
        cur.status_ok = true;
        has_angle = false;
        has_torque = false;
        has_phase = false;
    };

    for (const auto& rec : records) {
        if (rec.timestamp_ms != cur_ts && (has_angle || has_torque || has_phase)) {
            flush_tick();
        }
        cur_ts = rec.timestamp_ms;
        cur.timestamp_s = static_cast<double>(rec.timestamp_ms) * 0.001;
        if (rec.flags != 0U) {
            cur.status_ok = false;
        }

        switch (rec.can_id) {
            case 0x100:
                if (rec.dlc >= 4) {
                    cur.angle_deg = static_cast<double>(read_le_i16(&rec.data[0])) * 0.01;
                    has_angle = true;
                }
                break;
            case 0x101:
                if (rec.dlc >= 4) {
                    cur.torque_nm = static_cast<double>(read_le_i16(&rec.data[0])) * 0.01;
                    has_torque = true;
                }
                break;
            case 0x102:
                if (rec.dlc >= 3) {
                    cur.gait_phase_0_1 =
                        static_cast<double>(read_le_u16(&rec.data[0])) / 10000.0;
                    has_phase = true;
                }
                break;
            case 0x103:
                if (rec.dlc >= 1) {
                    cur.assist_mode = rec.data[0];
                }
                break;
            case 0x1FF:
                if (rec.dlc >= 1 && (rec.data[0] & 0x02U) != 0U) {
                    cur.status_ok = false;
                }
                break;
            default:
                break;
        }
    }
    flush_tick();

    return samples;
}

std::vector<CanTelemetrySample> read_and_decode_can_file(
    const std::string& path) {
    return decode_can_frames(read_can_binary_file(path));
}

}  // namespace zoe::am1
