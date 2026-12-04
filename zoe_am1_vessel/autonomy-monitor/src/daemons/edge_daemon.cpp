#include <algorithm>
#include <atomic>
#include <chrono>
#include <csignal>
#include <cstdint>
#include <deque>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>

#include "daemons/sensor_interfaces/hr_iface.h"
#include "daemons/sensor_interfaces/imu_iface.h"
#include "daemons/sensor_interfaces/knee_exo_iface.h"
#include "features/knee_features.h"
#include "io/p_text_io.h"
#include "io/summary_io.h"
#include "web/api_handlers.h"
#include "web/http_server.h"

namespace fs = std::filesystem;

namespace {

std::atomic<bool> g_shutdown_requested{false};

void handle_signal(int /*sig*/) {
    g_shutdown_requested.store(true);
}

struct FdrSample {
    double t_s{0.0};
    int cycle_idx{0};
    double angle_deg{0.0};
    double torque_nm{0.0};
    double gait_phase{0.0};
    double p_value{0.0};
    double a_05_w{0.0};
    double a_07_w{0.0};
    bool instability_flag{false};
    bool instability_alert{false};
    std::string alert_reason;
};

struct FdrMarker {
    int marker_idx{0};
    double t_s{0.0};
    int cycle_idx{0};
    std::string reason;
    double p_value{0.0};
    double a_05_w{0.0};
    double a_07_w{0.0};
    int sample_index{-1};
};

std::string build_blackbox_fdr_json(
    const std::string& subject,
    const std::string& session,
    size_t window_size,
    const std::vector<zoe::am1::CanTelemetrySample>& can_samples,
    const std::vector<zoe::am1::KneeCycleResult>& results) {
    constexpr double kRetentionWindowS = 300.0;

    std::deque<FdrSample> fdr_samples;
    if (!can_samples.empty() && !results.empty()) {
        // Decimate to ~10 Hz (every 10th sample at 100 Hz) while retaining full 300 s horizon.
        const size_t step = std::max<size_t>(1, can_samples.size() / 1200);
        size_t res_idx = 0;

        for (size_t i = 0; i < can_samples.size(); i += step) {
            const auto& cs = can_samples[i];
            while (res_idx + 1 < results.size() && cs.timestamp_s > results[res_idx].t_end_s) {
                ++res_idx;
            }
            const auto& r = results[res_idx];
            FdrSample s;
            s.t_s = cs.timestamp_s;
            s.cycle_idx = r.cycle_idx;
            s.angle_deg = cs.angle_deg;
            s.torque_nm = cs.torque_nm;
            s.gait_phase = cs.gait_phase_0_1;
            s.p_value = r.score.value;
            s.a_05_w = r.windowed.a_05_w;
            s.a_07_w = r.windowed.a_07_w;
            s.instability_flag = r.input.instability_flag;
            s.instability_alert = r.windowed.instability_alert;
            s.alert_reason = r.windowed.alert_reason;
            fdr_samples.push_back(std::move(s));
        }
    } else {
        for (const auto& r : results) {
            FdrSample s;
            s.t_s = r.t_start_s;
            s.cycle_idx = r.cycle_idx;
            s.angle_deg = r.input.peak_flexion_deg;
            s.torque_nm = r.input.assist_torque_nm;
            s.gait_phase = 0.0;
            s.p_value = r.score.value;
            s.a_05_w = r.windowed.a_05_w;
            s.a_07_w = r.windowed.a_07_w;
            s.instability_flag = r.input.instability_flag;
            s.instability_alert = r.windowed.instability_alert;
            s.alert_reason = r.windowed.alert_reason;
            fdr_samples.push_back(std::move(s));
        }
    }

    const double end_s = fdr_samples.empty() ? 0.0 : fdr_samples.back().t_s;
    const double cutoff = end_s - kRetentionWindowS - 1e-9;
    while (!fdr_samples.empty() && fdr_samples.front().t_s < cutoff) {
        fdr_samples.pop_front();
    }

    const double actual_start_s = fdr_samples.empty() ? 0.0 : fdr_samples.front().t_s;
    const double span_s = fdr_samples.empty() ? 0.0 : (end_s - actual_start_s);

    std::vector<FdrMarker> markers;
    int next_marker_idx = 0;
    int last_marked_cycle = -1;
    for (size_t idx = 0; idx < fdr_samples.size(); ++idx) {
        const auto& s = fdr_samples[idx];
        if ((s.instability_flag || s.instability_alert) &&
            s.cycle_idx != last_marked_cycle) {
            FdrMarker m;
            m.marker_idx = next_marker_idx++;
            m.t_s = s.t_s;
            m.cycle_idx = s.cycle_idx;
            m.reason = s.alert_reason.empty() ? "kinematic_instability_flag" : s.alert_reason;
            m.p_value = s.p_value;
            m.a_05_w = s.a_05_w;
            m.a_07_w = s.a_07_w;
            m.sample_index = static_cast<int>(idx);
            markers.push_back(std::move(m));
            last_marked_cycle = s.cycle_idx;
        }
    }

    std::ostringstream oss;
    oss << "{\n";
    oss << "  \"schema_version\": \"AUTONOMY_BLACKBOX_FDR_V1\",\n";
    oss << "  \"subject\": \"" << zoe::am1::ApiHandlers::json_escape(subject) << "\",\n";
    oss << "  \"session\": \"" << zoe::am1::ApiHandlers::json_escape(session) << "\",\n";
    oss << std::fixed << std::setprecision(1)
        << "  \"retention_window_s\": " << kRetentionWindowS << ",\n";
    oss << "  \"window_size\": " << window_size << ",\n";
    oss << std::setprecision(6)
        << "  \"start_s\": " << actual_start_s << ",\n"
        << "  \"end_s\": " << end_s << ",\n"
        << "  \"span_s\": " << span_s << ",\n";
    oss << "  \"n_samples\": " << fdr_samples.size() << ",\n";
    oss << "  \"n_markers\": " << markers.size() << ",\n";

    oss << "  \"samples\": [";
    for (size_t i = 0; i < fdr_samples.size(); ++i) {
        const auto& s = fdr_samples[i];
        if (i == 0) {
            oss << "\n";
        }
        oss << "    {\n";
        oss << std::setprecision(6)
            << "      \"t_s\": " << s.t_s << ",\n"
            << "      \"cycle_idx\": " << s.cycle_idx << ",\n"
            << "      \"angle_deg\": " << s.angle_deg << ",\n"
            << "      \"torque_nm\": " << s.torque_nm << ",\n"
            << "      \"gait_phase\": " << s.gait_phase << ",\n";
        oss << std::setprecision(9)
            << "      \"p_value\": " << s.p_value << ",\n"
            << "      \"a_05_w\": " << s.a_05_w << ",\n"
            << "      \"a_07_w\": " << s.a_07_w << ",\n";
        oss << "      \"instability_flag\": " << (s.instability_flag ? "true" : "false") << ",\n";
        oss << "      \"instability_alert\": " << (s.instability_alert ? "true" : "false") << ",\n";
        oss << "      \"alert_reason\": \""
            << zoe::am1::ApiHandlers::json_escape(s.alert_reason) << "\"\n";
        oss << "    }" << ((i + 1 < fdr_samples.size()) ? "," : "") << "\n";
    }
    oss << (fdr_samples.empty() ? "],\n" : "  ],\n");

    oss << "  \"markers\": [";
    for (size_t i = 0; i < markers.size(); ++i) {
        const auto& m = markers[i];
        if (i == 0) {
            oss << "\n";
        }
        oss << "    {\n";
        oss << "      \"marker_idx\": " << m.marker_idx << ",\n";
        oss << std::setprecision(6)
            << "      \"t_s\": " << m.t_s << ",\n"
            << "      \"cycle_idx\": " << m.cycle_idx << ",\n";
        oss << "      \"reason\": \"" << zoe::am1::ApiHandlers::json_escape(m.reason) << "\",\n";
        oss << std::setprecision(9)
            << "      \"p_value\": " << m.p_value << ",\n"
            << "      \"a_05_w\": " << m.a_05_w << ",\n"
            << "      \"a_07_w\": " << m.a_07_w << ",\n";
        oss << "      \"sample_index\": " << m.sample_index << "\n";
        oss << "    }" << ((i + 1 < markers.size()) ? "," : "") << "\n";
    }
    oss << (markers.empty() ? "],\n" : "  ],\n");

    oss << "  \"constitutional_invariants\": "
        << zoe::am1::ApiHandlers::constitutional_invariants_json() << "\n";
    oss << "}\n";
    return oss.str();
}

struct PipelineOptions {
    std::string output_dir{"./cartridge_out"};
    int cycles{12};
    int instability_cycle{7};
    uint32_t seed{42};
    size_t window_size{10};
};

struct PipelineRunResult {
    zoe::am1::SessionSummary summary;
    std::string summary_json;
    fs::path p_path;
    fs::path txt_path;
    fs::path json_path;
    fs::path blackbox_path;
};

PipelineRunResult execute_pipeline(
    const std::string& subject,
    const std::string& session,
    const std::string& replay_can_path,
    const PipelineOptions& opts) {
    if (!zoe::am1::ApiHandlers::is_valid_identifier(subject) ||
        !zoe::am1::ApiHandlers::is_valid_identifier(session)) {
        throw std::invalid_argument("Invalid subject or session identifier");
    }

    std::vector<zoe::am1::CanTelemetrySample> can_samples;
    if (!replay_can_path.empty()) {
        can_samples = zoe::am1::read_and_decode_can_file(replay_can_path);
    } else {
        const auto frames = zoe::am1::generate_synthetic_can_frames(
            opts.cycles, opts.seed, opts.instability_cycle, 100);
        can_samples = zoe::am1::decode_can_frames(frames);
    }

    const int aligned_instab = replay_can_path.empty() ? opts.instability_cycle : -1;
    const auto imu_samples =
        zoe::am1::generate_imu_samples_aligned(can_samples, opts.seed, aligned_instab);
    const zoe::am1::SessionSubjectMeta meta{1.0, 1.5, 70.0};
    const auto hr_samples = zoe::am1::generate_hr_samples_aligned(
        can_samples, opts.seed, aligned_instab, meta.hr_rest_bpm);

    const auto segmented =
        zoe::am1::segment_knee_cycles(can_samples, imu_samples, hr_samples, meta);
    if (segmented.empty()) {
        throw std::runtime_error("No valid gait cycles segmented from CAN telemetry");
    }

    const auto results = zoe::am1::evaluate_knee_cycles(segmented, opts.window_size);
    const auto summary = zoe::am1::compute_session_summary(subject, session, results);
    const std::string summary_json = zoe::am1::format_summary_json(summary, results);
    const std::string blackbox_json = build_blackbox_fdr_json(
        subject, session, opts.window_size, can_samples, results);

    const fs::path out_dir(opts.output_dir);
    fs::create_directories(out_dir);

    const std::string prefix = subject + "_" + session;
    const fs::path p_path = out_dir / (prefix + "_KNEE_GAIT.p");
    const fs::path txt_path = out_dir / (prefix + "_KNEE_SUMMARY.txt");
    const fs::path json_path = out_dir / (prefix + "_KNEE_SUMMARY.json");
    const fs::path bb_path = out_dir / (prefix + "_BLACKBOX.json");

    zoe::am1::write_p_log(p_path.string(), subject, session, results);
    zoe::am1::write_summary_txt(txt_path.string(), summary);
    zoe::am1::write_summary_json(json_path.string(), summary, results);

    {
        std::ofstream ofs(bb_path);
        if (!ofs.is_open()) {
            throw std::runtime_error("Unable to write blackbox JSON: " + bb_path.string());
        }
        ofs << blackbox_json;
        if (!ofs.good()) {
            throw std::runtime_error("Failed writing blackbox JSON: " + bb_path.string());
        }
    }

    return PipelineRunResult{summary, summary_json, p_path, txt_path, json_path, bb_path};
}

std::string resolve_default_static_dir() {
#ifdef AM1_DEFAULT_STATIC_DIR
    std::error_code ec;
    if (fs::exists(AM1_DEFAULT_STATIC_DIR, ec)) {
        return AM1_DEFAULT_STATIC_DIR;
    }
#endif
    return "./src/web/static";
}

void print_usage() {
    std::cout
        << "Zoe Swellmark AM-1 Edge Daemon (advisory_only=True, receive-only)\n"
        << "Usage:\n"
        << "  edge_daemon [--demo-session] [--replay-can <file>] [--once]\n"
        << "              [--output-dir <dir>] [--subject <SUBJ>] [--session <SESSION>]\n"
        << "              [--cycles <N>] [--instability-cycle <idx>] [--seed <S>]\n"
        << "              [--window <W>] [--serve-http] [--bind <ip>]\n"
        << "              [--allow-non-loopback] [--port <port>] [--static-dir <dir>]\n";
}

}  // namespace

int main(int argc, char** argv) {
    bool demo_session = false;
    bool run_once = false;
    bool serve_http = false;
    std::string replay_can_path;
    std::string subject = "SUBJ001";
    std::string session = "S_DEMO";
    PipelineOptions opts;
    zoe::am1::HttpServerConfig http_cfg;
    http_cfg.bind_ip = "127.0.0.1";
    http_cfg.port = 8080;
    http_cfg.allow_non_loopback = false;
    std::string static_dir = resolve_default_static_dir();

    for (int i = 1; i < argc; ++i) {
        const std::string arg = argv[i];
        auto require_val = [&](const char* flag) -> std::string {
            if (i + 1 >= argc) {
                throw std::invalid_argument(std::string("Missing value for ") + flag);
            }
            return argv[++i];
        };

        try {
            if (arg == "--demo-session") {
                demo_session = true;
            } else if (arg == "--replay-can") {
                replay_can_path = require_val("--replay-can");
            } else if (arg == "--once") {
                run_once = true;
            } else if (arg == "--output-dir") {
                opts.output_dir = require_val("--output-dir");
            } else if (arg == "--subject") {
                subject = require_val("--subject");
            } else if (arg == "--session") {
                session = require_val("--session");
            } else if (arg == "--cycles") {
                opts.cycles = std::stoi(require_val("--cycles"));
            } else if (arg == "--instability-cycle") {
                opts.instability_cycle = std::stoi(require_val("--instability-cycle"));
            } else if (arg == "--seed") {
                opts.seed = static_cast<uint32_t>(std::stoul(require_val("--seed")));
            } else if (arg == "--window") {
                const long w = std::stol(require_val("--window"));
                if (w <= 0) {
                    throw std::invalid_argument("--window must be positive");
                }
                opts.window_size = static_cast<size_t>(w);
            } else if (arg == "--serve-http") {
                serve_http = true;
            } else if (arg == "--bind") {
                http_cfg.bind_ip = require_val("--bind");
            } else if (arg == "--allow-non-loopback") {
                http_cfg.allow_non_loopback = true;
            } else if (arg == "--port") {
                const long p = std::stol(require_val("--port"));
                if (p < 0 || p > 65535) {
                    throw std::invalid_argument("--port must be in 0..65535");
                }
                http_cfg.port = static_cast<uint16_t>(p);
            } else if (arg == "--static-dir") {
                static_dir = require_val("--static-dir");
            } else if (arg == "--help" || arg == "-h") {
                print_usage();
                return 0;
            } else {
                std::cerr << "Unknown option: " << arg << "\n";
                print_usage();
                return 1;
            }
        } catch (const std::exception& ex) {
            std::cerr << "Argument error: " << ex.what() << "\n";
            return 1;
        }
    }

    if (!demo_session && replay_can_path.empty() && !serve_http) {
        std::cerr << "Specify --demo-session, --replay-can <file>, and/or --serve-http.\n";
        print_usage();
        return 1;
    }

    if (!zoe::am1::ApiHandlers::is_valid_identifier(subject) ||
        !zoe::am1::ApiHandlers::is_valid_identifier(session)) {
        std::cerr << "Invalid --subject or --session identifier.\n";
        return 1;
    }

    if (!http_cfg.allow_non_loopback &&
        !zoe::am1::HttpServer::is_loopback_ipv4(http_cfg.bind_ip)) {
        std::cerr << "Refusing non-loopback --bind " << http_cfg.bind_ip
                  << " without --allow-non-loopback.\n";
        return 1;
    }

    try {
        if (demo_session || !replay_can_path.empty()) {
            const auto run_res = execute_pipeline(subject, session, replay_can_path, opts);
            std::cout << "edge_daemon: session complete (advisory_only=True)\n"
                      << "  subject=" << run_res.summary.subject
                      << " session=" << run_res.summary.session
                      << " n_cycles=" << run_res.summary.n_cycles
                      << " mean_p=" << run_res.summary.mean_p
                      << " a_05=" << run_res.summary.a_05_session
                      << " a_07=" << run_res.summary.a_07_session
                      << " k_uniform=" << run_res.summary.k_uniform
                      << " alerts=" << run_res.summary.instability_alerts << "\n"
                      << "  wrote: " << run_res.p_path.string() << "\n"
                      << "  wrote: " << run_res.txt_path.string() << "\n"
                      << "  wrote: " << run_res.json_path.string() << "\n"
                      << "  wrote: " << run_res.blackbox_path.string() << "\n";
        }

        if (!serve_http || (run_once && !serve_http)) {
            return 0;
        }

        zoe::am1::DemoRunnerFn demo_runner =
            [opts](const std::string& subj, const std::string& sess) -> std::string {
            const auto res = execute_pipeline(subj, sess, "", opts);
            return res.summary_json;
        };

        zoe::am1::ApiHandlers handlers(opts.output_dir, static_dir, demo_runner);
        zoe::am1::HttpServer server(
            http_cfg,
            [&handlers](const zoe::am1::HttpRequest& req) {
                return handlers.handle(req);
            });

        std::signal(SIGINT, handle_signal);
        std::signal(SIGTERM, handle_signal);

        server.start();
        std::cout << "edge_daemon: HTTP server listening on http://"
                  << server.bind_ip() << ":" << server.bound_port()
                  << " (advisory_only=True, CSP enabled)\n";

        if (run_once) {
            server.stop();
            return 0;
        }

        while (!g_shutdown_requested.load() && server.is_running()) {
            std::this_thread::sleep_for(std::chrono::milliseconds(100));
        }
        server.stop();
    } catch (const std::exception& ex) {
        std::cerr << "edge_daemon error: " << ex.what() << "\n";
        return 1;
    }

    return 0;
}
