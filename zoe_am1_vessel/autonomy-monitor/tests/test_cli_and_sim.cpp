#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

#include "features/knee_features.h"
#include "io/p_text_io.h"
#include "io/summary_io.h"
#include "scoring/a_tau.h"
#include "scoring/knee_gait.h"

namespace fs = std::filesystem;
using namespace zoe::am1;

namespace {

constexpr double kTol = 1e-12;

#pragma pack(push, 1)
struct RawCanRecord {
    uint32_t timestamp_ms;
    uint16_t can_id;
    uint8_t dlc;
    uint8_t flags;
    uint8_t data[8];
};
#pragma pack(pop)

static_assert(sizeof(RawCanRecord) == 16, "RawCanRecord must be 16 bytes");

int16_t read_le_i16(const uint8_t* p) {
    const uint16_t u = static_cast<uint16_t>(p[0]) |
                       (static_cast<uint16_t>(p[1]) << 8U);
    return static_cast<int16_t>(u);
}

uint16_t read_le_u16(const uint8_t* p) {
    return static_cast<uint16_t>(p[0]) |
           (static_cast<uint16_t>(p[1]) << 8U);
}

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
                  << " diff=" << std::fabs(actual - expected) << "\n";
        std::abort();
    }
}

std::string read_text(const fs::path& p) {
    std::ifstream ifs(p);
    expect_true(ifs.is_open(), "open text file");
    std::ostringstream oss;
    oss << ifs.rdbuf();
    return oss.str();
}

std::string shell_quote(const std::string& s) {
    std::string out = "'";
    for (char ch : s) {
        if (ch == '\'') {
            out += "'\\''";
        } else {
            out.push_back(ch);
        }
    }
    out.push_back('\'');
    return out;
}

void test_knee_features_segmentation() {
    std::vector<CanTelemetrySample> can;
    std::vector<ImuSample> imu;
    std::vector<HrSample> hr;

    // Generate 3 valid 1.0 s cycles (100 Hz) + 1 degenerate 0.15 s stub at end
    constexpr double kTwoPi = 6.28318530717958647692;
    for (int c = 0; c < 3; ++c) {
        for (int k = 0; k < 100; ++k) {
            const double t = static_cast<double>(c) + 0.01 * static_cast<double>(k);
            const double phase = 0.01 * static_cast<double>(k);
            const double rom = (c == 2) ? 6.0 : 54.0;  // cycle 2 low ROM < 10 deg
            const double angle = 3.0 + 0.5 * rom * (1.0 - std::cos(kTwoPi * phase));
            const double torque = (c == 1) ? 18.0 : 8.0;
            can.push_back(CanTelemetrySample{
                t, angle, torque, phase, 1, true});
            imu.push_back(ImuSample{
                t,
                10.0 * std::sin(kTwoPi * phase),
                40.0 * std::cos(kTwoPi * phase),
                (c == 1 && k == 50) ? 3.2 : 1.05});  // cycle 1 IMU spike > 2.8 g
        }
    }
    // Degenerate 0.10s stub after wraparound
    for (int k = 0; k < 10; ++k) {
        const double t = 3.0 + 0.01 * static_cast<double>(k);
        can.push_back(CanTelemetrySample{t, 10.0, 5.0, 0.01 * k, 1, true});
    }

    hr.push_back(HrSample{0.0, 80.0});
    hr.push_back(HrSample{3.0, 110.0});

    SessionSubjectMeta meta{1.5, 2.0, 70.0};
    const auto cycles = segment_knee_cycles(can, imu, hr, meta);

    expect_true(cycles.size() == 3, "3 valid segmented cycles (stub discarded)");
    expect_true(cycles[0].cycle_idx == 0, "cycle 0 idx");
    expect_near(cycles[0].t_start_s, 0.0, 1e-9, "cycle 0 t_start");
    expect_near(cycles[0].t_end_s, 1.0, 1e-9, "cycle 0 t_end");
    expect_true(cycles[0].input.rom_deg > 50.0, "cycle 0 rom > 50");
    expect_near(cycles[0].input.stance_fraction, 0.62, 1e-9, "cycle 0 stance_fraction");
    expect_near(cycles[0].input.hr_bpm, 85.0, 1e-9, "cycle 0 interpolated HR at 0.5s");
    expect_true(!cycles[0].input.instability_flag, "cycle 0 stable");

    expect_true(cycles[1].input.instability_flag, "cycle 1 IMU spike > 2.8g flagged");
    expect_near(cycles[1].input.hr_bpm, 95.0, 1e-9, "cycle 1 interpolated HR at 1.5s");

    expect_true(cycles[2].input.instability_flag, "cycle 2 ROM < 10 deg flagged");
    expect_near(cycles[2].input.hr_bpm, 105.0, 1e-9, "cycle 2 interpolated HR at 2.5s");
}

void test_io_and_cli_golden(const fs::path& src_dir,
                            const fs::path& build_dir,
                            const fs::path& tmp_dir) {
    const fs::path golden_csv = src_dir / "data" / "golden_10_knee_cycles.csv";
    const auto parsed = read_knee_cycles_csv(golden_csv.string());
    expect_true(parsed.subject == "GOLDEN10", "parsed golden subject");
    expect_true(parsed.session == "TARGET_V1", "parsed golden session");
    expect_true(parsed.rows.size() == 10, "parsed 10 golden rows");

    const auto results = evaluate_knee_cycles(parsed.rows, 10);
    const auto summary = compute_session_summary(parsed.subject, parsed.session, results);
    expect_true(summary.n_cycles == 10, "summary n_cycles == 10");
    expect_near(summary.a_05_session, 0.9, kTol, "golden a_05_session");
    expect_near(summary.a_07_session, 0.8, kTol, "golden a_07_session");
    expect_near(summary.a_085_session, 0.4, kTol, "golden a_085_session");
    expect_near(summary.k_uniform, 0.796900000000000, kTol, "golden k_uniform");
    expect_near(summary.k_early_070, 0.710725166243864, kTol, "golden k_early");
    expect_near(summary.k_late_085, 0.466264868013346, kTol, "golden k_late");
    expect_true(summary.instability_alerts >= 1, "golden instability alert on cycle 8");

    // Invoke knee_autonomy CLI binary
    const fs::path cli_bin = build_dir / "knee_autonomy";
    const fs::path cli_out = tmp_dir / "cli_out";
    const std::string cmd = shell_quote(cli_bin.string()) + " analyze --input " +
                            shell_quote(golden_csv.string()) + " --output-dir " +
                            shell_quote(cli_out.string()) + " --window 10";
    const int rc = std::system(cmd.c_str());
    expect_true(rc == 0, "knee_autonomy analyze exits 0");

    const fs::path p_file = cli_out / "GOLDEN10_TARGET_V1_KNEE_GAIT.p";
    const fs::path txt_file = cli_out / "GOLDEN10_TARGET_V1_KNEE_SUMMARY.txt";
    const fs::path json_file = cli_out / "GOLDEN10_TARGET_V1_KNEE_SUMMARY.json";
    expect_true(fs::exists(p_file), ".p file created");
    expect_true(fs::exists(txt_file), "SUMMARY.txt created");
    expect_true(fs::exists(json_file), "SUMMARY.json created");

    const std::string p_text = read_text(p_file);
    expect_true(p_text.find("# AUTONOMY_P_LOG v1") != std::string::npos, ".p header");
    expect_true(p_text.find("# advisory_only=True") != std::string::npos, ".p advisory_only");
    expect_true(p_text.find("# clinical_action_authorized=False") != std::string::npos,
                ".p clinical_action_authorized");

    const std::string txt_text = read_text(txt_file);
    expect_true(txt_text.find("# AUTONOMY_SESSION_SUMMARY v1") != std::string::npos,
                "txt header");
    expect_true(txt_text.find("l5_agi_qualified=False") != std::string::npos,
                "txt invariants");

    const std::string json_text = read_text(json_file);
    expect_true(json_text.find("\"AUTONOMY_SESSION_SUMMARY_V1\"") != std::string::npos,
                "json schema_version");
    expect_true(json_text.find("\"raw_draft_sum\": 0.9") != std::string::npos,
                "json weights raw_draft_sum");
    expect_true(json_text.find("\"advisory_only\": true") != std::string::npos,
                "json advisory_only");
    expect_true(json_text.find("\"clinical_action_authorized\": false") != std::string::npos,
                "json clinical_action_authorized");
}

void test_exo_can_sim_roundtrip(const fs::path& build_dir,
                                const fs::path& tmp_dir) {
    const fs::path sim_bin = build_dir / "exo_can_sim";
    const fs::path bin_file = tmp_dir / "sim_12_cycles.bin";

    const std::string cmd = shell_quote(sim_bin.string()) +
                            " --out-file " + shell_quote(bin_file.string()) +
                            " --cycles 12 --rate-hz 100 --seed 42 --instability-cycle 7";
    const int rc = std::system(cmd.c_str());
    expect_true(rc == 0, "exo_can_sim exits 0");
    expect_true(fs::exists(bin_file), "sim binary file exists");

    const uintmax_t file_size = fs::file_size(bin_file);
    expect_true(file_size > 0 && (file_size % sizeof(RawCanRecord)) == 0,
                "CAN file size is multiple of 16 bytes");

    std::ifstream ifs(bin_file, std::ios::binary);
    expect_true(ifs.is_open(), "open sim binary file");

    std::vector<RawCanRecord> records(file_size / sizeof(RawCanRecord));
    ifs.read(reinterpret_cast<char*>(records.data()),
             static_cast<std::streamsize>(file_size));
    expect_true(ifs.good(), "read all CAN records");

    // Reassemble per-tick CanTelemetrySample from 0x100..0x1FF records
    std::vector<CanTelemetrySample> samples;
    CanTelemetrySample cur{};
    bool has_angle = false;
    bool has_torque = false;
    bool has_phase = false;
    uint32_t cur_ts = 0;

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

    cur.status_ok = true;
    for (const auto& rec : records) {
        if (rec.timestamp_ms != cur_ts && (has_angle || has_torque || has_phase)) {
            flush_tick();
        }
        cur_ts = rec.timestamp_ms;
        cur.timestamp_s = static_cast<double>(rec.timestamp_ms) * 0.001;
        if (rec.flags != 0) {
            cur.status_ok = false;
        }
        switch (rec.can_id) {
            case 0x100:
                expect_true(rec.dlc == 4, "0x100 dlc == 4");
                cur.angle_deg = static_cast<double>(read_le_i16(&rec.data[0])) * 0.01;
                has_angle = true;
                break;
            case 0x101:
                expect_true(rec.dlc == 4, "0x101 dlc == 4");
                cur.torque_nm = static_cast<double>(read_le_i16(&rec.data[0])) * 0.01;
                has_torque = true;
                break;
            case 0x102:
                expect_true(rec.dlc == 3, "0x102 dlc == 3");
                cur.gait_phase_0_1 = static_cast<double>(read_le_u16(&rec.data[0])) / 10000.0;
                has_phase = true;
                break;
            case 0x103:
                expect_true(rec.dlc == 3, "0x103 dlc == 3");
                cur.assist_mode = rec.data[0];
                break;
            case 0x1FF:
                expect_true(rec.dlc == 3, "0x1FF dlc == 3");
                if ((rec.data[0] & 0x02U) != 0U) {
                    cur.status_ok = false;
                }
                break;
            default:
                break;
        }
    }
    flush_tick();

    SessionSubjectMeta meta{1.0, 1.5, 70.0};
    const auto segmented = segment_knee_cycles(samples, {}, {}, meta);
    expect_true(segmented.size() == 12, "12 segmented cycles from exo_can_sim");
    expect_true(segmented[7].input.instability_flag, "cycle 7 flagged instable");
    expect_true(!segmented[0].input.instability_flag, "cycle 0 normal");

    const auto results = evaluate_knee_cycles(segmented, 10);
    expect_true(results[7].windowed.instability_alert, "cycle 7 triggers alert");
    expect_true(results[7].score.value < results[0].score.value,
                "instable cycle 7 scores lower than cycle 0");
}

}  // namespace

int main() {
    const fs::path src_dir(AM1_SOURCE_DIR);
    const fs::path build_dir(AM1_BUILD_DIR);
    const fs::path tmp_dir =
        fs::temp_directory_path() / "zoe_am1_test_cli_and_sim";
    fs::remove_all(tmp_dir);
    fs::create_directories(tmp_dir);

    test_knee_features_segmentation();
    test_io_and_cli_golden(src_dir, build_dir, tmp_dir);
    test_exo_can_sim_roundtrip(build_dir, tmp_dir);

    fs::remove_all(tmp_dir);
    std::cout << "test_cli_and_sim: ALL PASSED\n";
    return 0;
}
