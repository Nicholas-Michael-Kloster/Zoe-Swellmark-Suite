#ifndef ZOE_AM1_DAEMONS_KNEE_EXO_IFACE_H
#define ZOE_AM1_DAEMONS_KNEE_EXO_IFACE_H

#include <cstdint>
#include <string>
#include <vector>

#include "features/knee_features.h"

namespace zoe::am1 {

#pragma pack(push, 1)
struct Am1CanFrameRecord {
    uint32_t timestamp_ms{0};
    uint16_t can_id{0};
    uint8_t dlc{0};
    uint8_t flags{0};
    uint8_t data[8]{};
};
#pragma pack(pop)

static_assert(sizeof(Am1CanFrameRecord) == 16,
              "Am1CanFrameRecord must be exactly 16 bytes");

std::vector<Am1CanFrameRecord> generate_synthetic_can_frames(
    int n_cycles,
    uint32_t seed = 42,
    int instability_cycle = 7,
    int rate_hz = 100);

std::vector<Am1CanFrameRecord> read_can_binary_file(const std::string& path);

std::vector<CanTelemetrySample> decode_can_frames(
    const std::vector<Am1CanFrameRecord>& records);

std::vector<CanTelemetrySample> read_and_decode_can_file(
    const std::string& path);

}  // namespace zoe::am1

#endif  // ZOE_AM1_DAEMONS_KNEE_EXO_IFACE_H
