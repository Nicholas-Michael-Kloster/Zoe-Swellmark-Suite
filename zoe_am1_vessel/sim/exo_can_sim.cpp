#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>

#ifdef __linux__
#include <linux/can.h>
#include <linux/can/raw.h>
#include <net/if.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>
#endif

namespace {

#pragma pack(push, 1)
struct Am1CanFrameRecord {
    uint32_t timestamp_ms;
    uint16_t can_id;
    uint8_t dlc;
    uint8_t flags;
    uint8_t data[8];
};
#pragma pack(pop)

static_assert(sizeof(Am1CanFrameRecord) == 16,
              "Am1CanFrameRecord must be exactly 16 bytes");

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

std::vector<Am1CanFrameRecord> generate_frames(int cycles,
                                               int rate_hz,
                                               uint32_t seed,
                                               int instability_cycle) {
    constexpr double kTwoPi = 6.28318530717958647692;
    std::mt19937 rng(seed);
    std::normal_distribution<double> angle_noise(0.0, 0.20);
    std::normal_distribution<double> torque_noise(0.0, 0.25);

    const double cycle_duration_s = 1.10;
    const int steps_per_cycle = std::max(
        10, static_cast<int>(std::lround(cycle_duration_s * static_cast<double>(rate_hz))));
    const double dt_ms = 1000.0 / static_cast<double>(rate_hz);

    std::vector<Am1CanFrameRecord> frames;
    frames.reserve(static_cast<size_t>(cycles) *
                   static_cast<size_t>(steps_per_cycle) * 6U);

    uint16_t seq = 0;
    uint32_t tick_idx = 0;

    for (int c = 0; c < cycles; ++c) {
        const bool is_instab = (c == instability_cycle);
        const double rom_target = is_instab ? 34.0 : (54.0 + 0.4 * static_cast<double>(c % 5));
        const double torque_amp = is_instab ? 26.0 : (11.0 - 0.35 * static_cast<double>(c % 6));

        for (int k = 0; k < steps_per_cycle; ++k) {
            const double phase =
                static_cast<double>(k) / static_cast<double>(steps_per_cycle);
            const uint32_t ts_ms =
                static_cast<uint32_t>(std::lround(static_cast<double>(tick_idx) * dt_ms));

            // Synthetic knee flexion profile: stance wave + swing peak around phase 0.72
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

#ifdef __linux__
void send_socketcan(const std::string& iface,
                    const std::vector<Am1CanFrameRecord>& frames,
                    int rate_hz) {
    const int sock = ::socket(PF_CAN, SOCK_RAW, CAN_RAW);
    if (sock < 0) {
        throw std::runtime_error("Failed to open SocketCAN socket");
    }

    struct ifreq ifr{};
    if (iface.size() >= IFNAMSIZ) {
        ::close(sock);
        throw std::invalid_argument("CAN interface name too long: " + iface);
    }
    std::strncpy(ifr.ifr_name, iface.c_str(), IFNAMSIZ - 1);
    if (::ioctl(sock, SIOCGIFINDEX, &ifr) < 0) {
        ::close(sock);
        throw std::runtime_error("Failed to resolve CAN interface: " + iface);
    }

    struct sockaddr_can addr{};
    addr.can_family = AF_CAN;
    addr.can_ifindex = ifr.ifr_ifindex;
    if (::bind(sock, reinterpret_cast<struct sockaddr*>(&addr), sizeof(addr)) < 0) {
        ::close(sock);
        throw std::runtime_error("Failed to bind SocketCAN interface: " + iface);
    }

    const auto step_sleep = std::chrono::microseconds(
        std::max<long>(100, 1000000L / std::max(1, rate_hz)));
    uint32_t prev_ts = 0;
    for (const auto& rec : frames) {
        if (rec.timestamp_ms > prev_ts) {
            std::this_thread::sleep_for(step_sleep);
            prev_ts = rec.timestamp_ms;
        }
        struct can_frame cf{};
        cf.can_id = static_cast<canid_t>(rec.can_id & CAN_SFF_MASK);
        cf.can_dlc = rec.dlc;
        std::memcpy(cf.data, rec.data, 8);
        const ssize_t sent = ::write(sock, &cf, sizeof(cf));
        if (sent != static_cast<ssize_t>(sizeof(cf))) {
            ::close(sock);
            throw std::runtime_error("SocketCAN write failed on " + iface);
        }
    }
    ::close(sock);
}
#endif

void print_usage() {
    std::cout
        << "Zoe Swellmark AM-1 Exoskeleton CAN 2.0A Simulator (advisory_only=True)\n"
        << "Usage:\n"
        << "  exo_can_sim [--out-file <path>] [--iface <can0>] [--cycles <N>]\n"
        << "              [--rate-hz <Hz>] [--seed <S>] [--instability-cycle <idx>]\n";
}

}  // namespace

int main(int argc, char** argv) {
    std::string out_file;
    std::string iface;
    int cycles = 12;
    int rate_hz = 100;
    uint32_t seed = 42;
    int instability_cycle = 7;

    for (int i = 1; i < argc; ++i) {
        const std::string arg = argv[i];
        auto require_val = [&](const char* flag) -> std::string {
            if (i + 1 >= argc) {
                throw std::invalid_argument(std::string("Missing value for ") + flag);
            }
            return argv[++i];
        };

        try {
            if (arg == "--out-file") {
                out_file = require_val("--out-file");
            } else if (arg == "--iface") {
                iface = require_val("--iface");
            } else if (arg == "--cycles") {
                cycles = std::stoi(require_val("--cycles"));
            } else if (arg == "--rate-hz") {
                rate_hz = std::stoi(require_val("--rate-hz"));
            } else if (arg == "--seed") {
                seed = static_cast<uint32_t>(std::stoul(require_val("--seed")));
            } else if (arg == "--instability-cycle") {
                instability_cycle = std::stoi(require_val("--instability-cycle"));
            } else if (arg == "--help" || arg == "-h") {
                print_usage();
                return 0;
            } else {
                std::cerr << "Unknown argument: " << arg << "\n";
                print_usage();
                return 1;
            }
        } catch (const std::exception& ex) {
            std::cerr << "Argument error: " << ex.what() << "\n";
            return 1;
        }
    }

    if (cycles <= 0 || rate_hz <= 0) {
        std::cerr << "Error: --cycles and --rate-hz must be positive.\n";
        return 1;
    }

    if (out_file.empty() && iface.empty()) {
        std::cerr << "Error: specify --out-file <path> and/or --iface <can0>.\n";
        print_usage();
        return 1;
    }

    try {
        const auto frames =
            generate_frames(cycles, rate_hz, seed, instability_cycle);

        if (!out_file.empty()) {
            std::ofstream ofs(out_file, std::ios::binary);
            if (!ofs.is_open()) {
                std::cerr << "Unable to open output file: " << out_file << "\n";
                return 1;
            }
            ofs.write(reinterpret_cast<const char*>(frames.data()),
                      static_cast<std::streamsize>(frames.size() * sizeof(Am1CanFrameRecord)));
            if (!ofs.good()) {
                std::cerr << "Failed writing CAN frame file: " << out_file << "\n";
                return 1;
            }
            std::cout << "exo_can_sim: wrote " << frames.size()
                      << " frames (" << (frames.size() * sizeof(Am1CanFrameRecord))
                      << " bytes) to " << out_file << "\n";
        }

        if (!iface.empty()) {
#ifdef __linux__
            send_socketcan(iface, frames, rate_hz);
            std::cout << "exo_can_sim: transmitted " << frames.size()
                      << " frames on " << iface << "\n";
#else
            std::cerr << "SocketCAN is only supported on Linux.\n";
            return 1;
#endif
        }
    } catch (const std::exception& ex) {
        std::cerr << "exo_can_sim error: " << ex.what() << "\n";
        return 1;
    }

    return 0;
}
