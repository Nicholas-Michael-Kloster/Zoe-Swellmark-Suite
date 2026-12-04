#include <arpa/inet.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <unistd.h>

#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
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
using namespace zoe::am1;

namespace {

void expect_true(bool cond, const char* label) {
    if (!cond) {
        std::cerr << "FAIL [" << label << "]\n";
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

struct RawHttpReply {
    int status_code{0};
    std::string headers;
    std::string body;
};

RawHttpReply http_request_loopback(uint16_t port,
                                   const std::string& method,
                                   const std::string& target,
                                   const std::string& body = "") {
    const int fd = ::socket(AF_INET, SOCK_STREAM, 0);
    expect_true(fd >= 0, "create client socket");

    struct sockaddr_in sa{};
    sa.sin_family = AF_INET;
    sa.sin_port = htons(port);
    expect_true(::inet_pton(AF_INET, "127.0.0.1", &sa.sin_addr) == 1, "inet_pton 127.0.0.1");
    expect_true(::connect(fd, reinterpret_cast<struct sockaddr*>(&sa), sizeof(sa)) == 0,
                "connect 127.0.0.1");

    std::ostringstream req;
    req << method << " " << target << " HTTP/1.1\r\n"
        << "Host: 127.0.0.1:" << port << "\r\n"
        << "Connection: close\r\n";
    if (!body.empty()) {
        req << "Content-Type: application/json\r\n"
            << "Content-Length: " << body.size() << "\r\n";
    }
    req << "\r\n" << body;

    const std::string raw_req = req.str();
    size_t sent = 0;
    while (sent < raw_req.size()) {
        const ssize_t n = ::send(fd, raw_req.data() + sent, raw_req.size() - sent, 0);
        expect_true(n > 0, "send HTTP request");
        sent += static_cast<size_t>(n);
    }

    std::string raw_resp;
    char buf[4096];
    while (true) {
        const ssize_t n = ::recv(fd, buf, sizeof(buf), 0);
        if (n <= 0) {
            break;
        }
        raw_resp.append(buf, static_cast<size_t>(n));
    }
    ::close(fd);

    const size_t sep = raw_resp.find("\r\n\r\n");
    expect_true(sep != std::string::npos, "HTTP response header separator");

    RawHttpReply reply;
    reply.headers = raw_resp.substr(0, sep);
    reply.body = raw_resp.substr(sep + 4);

    std::istringstream hss(reply.headers);
    std::string proto;
    hss >> proto >> reply.status_code;
    return reply;
}

void test_sensor_interfaces_and_binary_roundtrip(const fs::path& tmp_dir) {
    static_assert(sizeof(Am1CanFrameRecord) == 16, "Am1CanFrameRecord must be 16 bytes");

    const auto frames = generate_synthetic_can_frames(12, 42, 7, 100);
    expect_true(!frames.empty(), "generated CAN frames not empty");

    const fs::path bin_path = tmp_dir / "synthetic_can.bin";
    {
        std::ofstream ofs(bin_path, std::ios::binary);
        expect_true(ofs.is_open(), "open bin_path for write");
        ofs.write(reinterpret_cast<const char*>(frames.data()),
                  static_cast<std::streamsize>(frames.size() * sizeof(Am1CanFrameRecord)));
        expect_true(ofs.good(), "write CAN frames binary");
    }

    const auto loaded_frames = read_can_binary_file(bin_path.string());
    expect_true(loaded_frames.size() == frames.size(), "CAN binary roundtrip size match");
    expect_true(std::memcmp(loaded_frames.data(),
                            frames.data(),
                            frames.size() * sizeof(Am1CanFrameRecord)) == 0,
                "CAN binary roundtrip byte-for-byte match");

    const auto can_samples = decode_can_frames(loaded_frames);
    const auto imu_samples = generate_imu_samples_aligned(can_samples, 42, 7);
    const auto hr_samples = generate_hr_samples_aligned(can_samples, 42, 7, 70.0);
    expect_true(imu_samples.size() == can_samples.size(), "aligned IMU sample count");
    expect_true(!hr_samples.empty(), "aligned HR sample count");

    const SessionSubjectMeta meta{1.0, 1.5, 70.0};
    const auto cycles = segment_knee_cycles(can_samples, imu_samples, hr_samples, meta);
    expect_true(cycles.size() == 12, "12 segmented cycles from sensor interfaces");
    expect_true(cycles[7].input.instability_flag, "cycle 7 instability flag set");
    expect_true(!cycles[0].input.instability_flag, "cycle 0 stable");

    const auto results = evaluate_knee_cycles(cycles, 10);
    expect_true(results[7].windowed.instability_alert, "cycle 7 alert triggered");
    expect_true(results[7].score.value < results[0].score.value,
                "cycle 7 score lower than cycle 0");

    const auto summary = compute_session_summary("SUBJ_TEST", "S_SENSOR", results);
    expect_true(summary.n_cycles == 12, "summary n_cycles == 12");
    expect_true(summary.instability_alerts >= 1, "summary has instability alerts");
}

void test_loopback_enforcement() {
    HttpServerConfig bad_cfg;
    bad_cfg.bind_ip = "192.168.1.50";
    bad_cfg.port = 0;
    bad_cfg.allow_non_loopback = false;

    HttpServer server(bad_cfg, [](const HttpRequest&) { return HttpResponse{}; });
    bool threw = false;
    try {
        server.start();
    } catch (const std::invalid_argument&) {
        threw = true;
    }
    expect_true(threw, "non-loopback bind without --allow-non-loopback throws");
}

void test_http_server_and_api(const fs::path& src_dir, const fs::path& tmp_dir) {
    const fs::path out_dir = tmp_dir / "web_cartridge";
    const fs::path static_dir = src_dir / "src" / "web" / "static";
    fs::create_directories(out_dir);

    DemoRunnerFn demo_runner = [out_dir](const std::string& subject,
                                         const std::string& session) -> std::string {
        const auto frames = generate_synthetic_can_frames(12, 42, 7, 100);
        const auto can_samples = decode_can_frames(frames);
        const auto imu_samples = generate_imu_samples_aligned(can_samples, 42, 7);
        const SessionSubjectMeta meta{1.0, 1.5, 70.0};
        const auto hr_samples = generate_hr_samples_aligned(can_samples, 42, 7, meta.hr_rest_bpm);
        const auto cycles = segment_knee_cycles(can_samples, imu_samples, hr_samples, meta);
        const auto results = evaluate_knee_cycles(cycles, 10);
        const auto summary = compute_session_summary(subject, session, results);
        const std::string summary_json = format_summary_json(summary, results);

        const std::string prefix = subject + "_" + session;
        write_p_log((out_dir / (prefix + "_KNEE_GAIT.p")).string(), subject, session, results);
        write_summary_txt((out_dir / (prefix + "_KNEE_SUMMARY.txt")).string(), summary);
        write_summary_json((out_dir / (prefix + "_KNEE_SUMMARY.json")).string(), summary, results);

        std::ofstream bb(out_dir / (prefix + "_BLACKBOX.json"));
        bb << "{\n"
           << "  \"schema_version\": \"AUTONOMY_BLACKBOX_FDR_V1\",\n"
           << "  \"subject\": \"" << ApiHandlers::json_escape(subject) << "\",\n"
           << "  \"session\": \"" << ApiHandlers::json_escape(session) << "\",\n"
           << "  \"retention_window_s\": 300.0,\n"
           << "  \"n_samples\": 1,\n"
           << "  \"n_markers\": 1,\n"
           << "  \"samples\": [{\"t_s\": 0.0, \"cycle_idx\": 0, \"angle_deg\": 55.0, "
              "\"torque_nm\": 6.0, \"gait_phase\": 0.1, \"p_value\": 0.85, "
              "\"a_05_w\": 1.0, \"a_07_w\": 1.0, \"instability_flag\": false, "
              "\"instability_alert\": false, \"alert_reason\": \"\"}],\n"
           << "  \"markers\": [],\n"
           << "  \"constitutional_invariants\": " << ApiHandlers::constitutional_invariants_json() << "\n"
           << "}\n";
        return summary_json;
    };

    ApiHandlers handlers(out_dir.string(), static_dir.string(), demo_runner);
    HttpServerConfig cfg;
    cfg.bind_ip = "127.0.0.1";
    cfg.port = 0;  // Ephemeral port
    cfg.allow_non_loopback = false;

    HttpServer server(cfg, [&handlers](const HttpRequest& req) {
        return handlers.handle(req);
    });
    server.start();
    const uint16_t port = server.bound_port();
    expect_true(port > 0, "ephemeral HTTP port bound");

    // 1. Static files + security headers
    const auto html_resp = http_request_loopback(port, "GET", "/index.html");
    expect_true(html_resp.status_code == 200, "GET /index.html 200");
    expect_true(html_resp.headers.find("Content-Security-Policy:") != std::string::npos,
                "CSP header present");
    expect_true(html_resp.headers.find("X-Content-Type-Options: nosniff") != std::string::npos,
                "nosniff header present");
    expect_true(html_resp.body.find("AM-1 Autonomy Monitor") != std::string::npos,
                "index.html body content");
    expect_true(html_resp.body.find("<link rel=\"icon\" href=\"data:,\">") != std::string::npos,
                "favicon data link present");
    expect_true(html_resp.body.find("\xE2\x80\x94") == std::string::npos,
                "zero em-dashes in index.html");

    const auto js_resp = http_request_loopback(port, "GET", "/app.js");
    expect_true(js_resp.status_code == 200, "GET /app.js 200");
    expect_true(js_resp.body.find("\xE2\x80\x94") == std::string::npos,
                "zero em-dashes in app.js");

    const auto css_resp = http_request_loopback(port, "GET", "/style.css");
    expect_true(css_resp.status_code == 200, "GET /style.css 200");
    expect_true(css_resp.body.find("\xE2\x80\x94") == std::string::npos,
                "zero em-dashes in style.css");

    // 2. Path traversal rejection
    const auto trav_resp = http_request_loopback(port, "GET", "/../etc/passwd");
    expect_true(trav_resp.status_code == 403 || trav_resp.status_code == 400,
                "path traversal rejected");

    const auto enc_trav = http_request_loopback(port, "GET", "/api/patient/%2e%2e/secret");
    expect_true(enc_trav.status_code == 403 || enc_trav.status_code == 400,
                "encoded path traversal rejected");

    // 3. POST /api/demo/run malformed JSON must return 400 and NOT create files
    const fs::path default_demo_summary = out_dir / "SUBJ001_S_DEMO_KNEE_SUMMARY.json";
    expect_true(!fs::exists(default_demo_summary), "default demo summary absent before malformed test");

    const auto bad_json_resp = http_request_loopback(
        port, "POST", "/api/demo/run", "{not_valid_js}");
    expect_true(bad_json_resp.status_code == 400, "POST /api/demo/run malformed JSON returns 400");
    expect_true(bad_json_resp.body.find("invalid_json") != std::string::npos,
                "POST /api/demo/run malformed JSON error tag");
    expect_true(!fs::exists(default_demo_summary), "malformed JSON did not execute pipeline");

    const auto trailing_json_resp = http_request_loopback(
        port, "POST", "/api/demo/run", "{\"subject\":\"SUBJ001\"} trailing");
    expect_true(trailing_json_resp.status_code == 400, "trailing garbage JSON returns 400");
    expect_true(!fs::exists(default_demo_summary), "trailing garbage JSON did not execute pipeline");

    const auto array_json_resp = http_request_loopback(
        port, "POST", "/api/demo/run", "[1,2,3]");
    expect_true(array_json_resp.status_code == 400, "non-object JSON returns 400");

    // 3b. POST /api/demo/run valid JSON
    const auto demo_resp = http_request_loopback(
        port, "POST", "/api/demo/run", "{\"subject\":\"SUBJ001\",\"session\":\"S_WEB_TEST\"}");
    expect_true(demo_resp.status_code == 200, "POST /api/demo/run 200");
    expect_true(demo_resp.body.find("\"AUTONOMY_SESSION_SUMMARY_V1\"") != std::string::npos,
                "demo run returns summary JSON");
    expect_true(demo_resp.body.find("\"advisory_only\": true") != std::string::npos,
                "demo run advisory_only invariant");

    const auto empty_obj_resp = http_request_loopback(port, "POST", "/api/demo/run", "{}");
    expect_true(empty_obj_resp.status_code == 200, "POST /api/demo/run {} returns 200");
    expect_true(empty_obj_resp.body.find("\"S_DEMO\"") != std::string::npos,
                "POST /api/demo/run {} defaults to S_DEMO");

    // 4. GET /api/patients
    const auto pats_resp = http_request_loopback(port, "GET", "/api/patients");
    expect_true(pats_resp.status_code == 200, "GET /api/patients 200");
    expect_true(pats_resp.body.find("SUBJ001") != std::string::npos, "patients lists SUBJ001");

    // 5. GET /api/patient/SUBJ001/sessions
    const auto sess_resp = http_request_loopback(port, "GET", "/api/patient/SUBJ001/sessions");
    expect_true(sess_resp.status_code == 200, "GET sessions 200");
    expect_true(sess_resp.body.find("S_WEB_TEST") != std::string::npos, "sessions lists S_WEB_TEST");
    expect_true(sess_resp.body.find("\"has_blackbox\": true") != std::string::npos,
                "sessions reports blackbox present");

    // 6. GET /api/patient/SUBJ001/session/S_WEB_TEST/summary
    const auto sum_resp = http_request_loopback(
        port, "GET", "/api/patient/SUBJ001/session/S_WEB_TEST/summary");
    expect_true(sum_resp.status_code == 200, "GET summary 200");
    expect_true(sum_resp.body.find("\"S_WEB_TEST\"") != std::string::npos, "summary session match");

    // 7. GET /api/patient/SUBJ001/autonomy_trend
    const auto trend_resp = http_request_loopback(
        port, "GET", "/api/patient/SUBJ001/autonomy_trend");
    expect_true(trend_resp.status_code == 200, "GET autonomy_trend 200");
    expect_true(trend_resp.body.find("\"AM1_AUTONOMY_TREND_V1\"") != std::string::npos,
                "trend schema present");

    // 8. GET /api/blackbox/SUBJ001/S_WEB_TEST
    const auto bb_resp = http_request_loopback(
        port, "GET", "/api/blackbox/SUBJ001/S_WEB_TEST");
    expect_true(bb_resp.status_code == 200, "GET blackbox 200");
    expect_true(bb_resp.body.find("\"AUTONOMY_BLACKBOX_FDR_V1\"") != std::string::npos,
                "blackbox schema present");

    // 9. Missing blackbox -> 404
    const auto miss_resp = http_request_loopback(
        port, "GET", "/api/blackbox/SUBJ001/NO_SUCH_SESSION");
    expect_true(miss_resp.status_code == 404, "missing blackbox returns 404");

    server.stop();
}

void test_edge_daemon_cli_modes(const fs::path& build_dir, const fs::path& tmp_dir) {
    const fs::path daemon_bin = build_dir / "edge_daemon";
    const fs::path sim_bin = build_dir / "exo_can_sim";
    const fs::path out_dir = tmp_dir / "daemon_out";

    // Mode 1: --demo-session --once
    {
        const std::string cmd = shell_quote(daemon_bin.string()) +
                                " --demo-session --once --output-dir " +
                                shell_quote(out_dir.string()) +
                                " --subject SUBJ002 --session S_ONCE --cycles 12";
        expect_true(std::system(cmd.c_str()) == 0, "edge_daemon --demo-session --once exits 0");
        expect_true(fs::exists(out_dir / "SUBJ002_S_ONCE_KNEE_GAIT.p"), "daemon .p created");
        expect_true(fs::exists(out_dir / "SUBJ002_S_ONCE_KNEE_SUMMARY.txt"), "daemon txt created");
        expect_true(fs::exists(out_dir / "SUBJ002_S_ONCE_KNEE_SUMMARY.json"), "daemon json created");
        const fs::path bb = out_dir / "SUBJ002_S_ONCE_BLACKBOX.json";
        expect_true(fs::exists(bb), "daemon blackbox created");
        const std::string bb_txt = read_text(bb);
        expect_true(bb_txt.find("\"AUTONOMY_BLACKBOX_FDR_V1\"") != std::string::npos,
                    "daemon blackbox schema");
        expect_true(bb_txt.find("\"clinical_action_authorized\": false") != std::string::npos,
                    "daemon blackbox constitutional guard");
    }

    // Mode 2: exo_can_sim -> edge_daemon --replay-can --once
    {
        const fs::path can_bin = tmp_dir / "replay_12.bin";
        const std::string sim_cmd = shell_quote(sim_bin.string()) +
                                    " --out-file " + shell_quote(can_bin.string()) +
                                    " --cycles 12 --rate-hz 100 --seed 42 --instability-cycle 7";
        expect_true(std::system(sim_cmd.c_str()) == 0, "exo_can_sim for replay exits 0");

        const std::string replay_cmd = shell_quote(daemon_bin.string()) +
                                       " --replay-can " + shell_quote(can_bin.string()) +
                                       " --once --output-dir " + shell_quote(out_dir.string()) +
                                       " --subject SUBJ002 --session S_REPLAY";
        expect_true(std::system(replay_cmd.c_str()) == 0, "edge_daemon --replay-can --once exits 0");
        expect_true(fs::exists(out_dir / "SUBJ002_S_REPLAY_KNEE_GAIT.p"), "replay .p created");
        expect_true(fs::exists(out_dir / "SUBJ002_S_REPLAY_KNEE_SUMMARY.txt"), "replay txt created");
        expect_true(fs::exists(out_dir / "SUBJ002_S_REPLAY_KNEE_SUMMARY.json"), "replay json created");
        expect_true(fs::exists(out_dir / "SUBJ002_S_REPLAY_BLACKBOX.json"), "replay blackbox created");
    }
}

}  // namespace

int main() {
    const fs::path src_dir(AM1_SOURCE_DIR);
    const fs::path build_dir(AM1_BUILD_DIR);
    const fs::path tmp_dir =
        fs::temp_directory_path() / "zoe_am1_test_daemon_and_web";
    fs::remove_all(tmp_dir);
    fs::create_directories(tmp_dir);

    test_sensor_interfaces_and_binary_roundtrip(tmp_dir);
    test_loopback_enforcement();
    test_http_server_and_api(src_dir, tmp_dir);
    test_edge_daemon_cli_modes(build_dir, tmp_dir);

    fs::remove_all(tmp_dir);
    std::cout << "test_daemon_and_web: ALL PASSED\n";
    return 0;
}
