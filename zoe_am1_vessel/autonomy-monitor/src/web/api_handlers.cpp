#include "web/api_handlers.h"

#include <algorithm>
#include <cctype>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <map>
#include <set>
#include <sstream>
#include <stdexcept>
#include <utility>
#include <vector>

namespace fs = std::filesystem;

namespace zoe::am1 {

namespace {

std::string read_file_text(const fs::path& p) {
    std::ifstream ifs(p, std::ios::binary);
    if (!ifs.is_open()) {
        throw std::runtime_error("Unable to open file: " + p.string());
    }
    std::ostringstream oss;
    oss << ifs.rdbuf();
    return oss.str();
}

HttpResponse make_json_error(int code, const std::string& status, const std::string& msg) {
    HttpResponse resp;
    resp.status_code = code;
    resp.status_text = status;
    resp.content_type = "application/json; charset=utf-8";
    resp.body = std::string("{\"error\":\"") + ApiHandlers::json_escape(msg) +
                "\",\"advisory_only\":true}\n";
    return resp;
}

// Lightweight JSON scalar field extraction for our deterministic schemas.
bool extract_json_string_field(const std::string& json,
                               const std::string& key,
                               std::string& out) {
    const std::string needle = "\"" + key + "\"";
    size_t pos = json.find(needle);
    while (pos != std::string::npos) {
        size_t cur = pos + needle.size();
        while (cur < json.size() && std::isspace(static_cast<unsigned char>(json[cur]))) {
            ++cur;
        }
        if (cur < json.size() && json[cur] == ':') {
            ++cur;
            while (cur < json.size() && std::isspace(static_cast<unsigned char>(json[cur]))) {
                ++cur;
            }
            if (cur < json.size() && json[cur] == '"') {
                ++cur;
                std::string val;
                while (cur < json.size()) {
                    char ch = json[cur++];
                    if (ch == '\\' && cur < json.size()) {
                        char esc = json[cur++];
                        switch (esc) {
                            case '"': val.push_back('"'); break;
                            case '\\': val.push_back('\\'); break;
                            case '/': val.push_back('/'); break;
                            case 'n': val.push_back('\n'); break;
                            case 'r': val.push_back('\r'); break;
                            case 't': val.push_back('\t'); break;
                            default: val.push_back(esc); break;
                        }
                    } else if (ch == '"') {
                        out = val;
                        return true;
                    } else {
                        val.push_back(ch);
                    }
                }
            }
        }
        pos = json.find(needle, pos + needle.size());
    }
    return false;
}

bool extract_json_number_field(const std::string& json,
                               const std::string& key,
                               double& out) {
    const std::string needle = "\"" + key + "\"";
    size_t pos = json.find(needle);
    while (pos != std::string::npos) {
        size_t cur = pos + needle.size();
        while (cur < json.size() && std::isspace(static_cast<unsigned char>(json[cur]))) {
            ++cur;
        }
        if (cur < json.size() && json[cur] == ':') {
            ++cur;
            while (cur < json.size() && std::isspace(static_cast<unsigned char>(json[cur]))) {
                ++cur;
            }
            const size_t start = cur;
            while (cur < json.size() &&
                   (std::isdigit(static_cast<unsigned char>(json[cur])) ||
                    json[cur] == '-' || json[cur] == '+' || json[cur] == '.' ||
                    json[cur] == 'e' || json[cur] == 'E')) {
                ++cur;
            }
            if (cur > start) {
                try {
                    out = std::stod(json.substr(start, cur - start));
                    return true;
                } catch (...) {
                    return false;
                }
            }
        }
        pos = json.find(needle, pos + needle.size());
    }
    return false;
}

struct ParsedSessionSummaryRecord {
    std::string subject;
    std::string session;
    std::string modality{"KNEE_GAIT"};
    int n_cycles{0};
    double mean_p{0.0};
    double min_p{0.0};
    double max_p{0.0};
    double a_05_session{0.0};
    double a_07_session{0.0};
    double a_085_session{0.0};
    double k_uniform{0.0};
    double k_early_070{0.0};
    double k_late_085{0.0};
    int instability_alerts{0};
    bool has_blackbox{false};
};

bool ends_with(const std::string& str, const std::string& suffix) {
    return str.size() >= suffix.size() &&
           str.compare(str.size() - suffix.size(), suffix.size(), suffix) == 0;
}

std::vector<ParsedSessionSummaryRecord> scan_output_summaries(const fs::path& out_dir) {
    std::vector<ParsedSessionSummaryRecord> records;
    std::error_code ec;
    if (!fs::exists(out_dir, ec) || !fs::is_directory(out_dir, ec)) {
        return records;
    }

    std::set<std::string> blackbox_keys;
    std::vector<fs::path> summary_files;
    for (const auto& entry : fs::directory_iterator(out_dir, ec)) {
        if (!entry.is_regular_file(ec)) {
            continue;
        }
        const std::string name = entry.path().filename().string();
        if (ends_with(name, "_BLACKBOX.json")) {
            blackbox_keys.insert(name.substr(0, name.size() - std::string("_BLACKBOX.json").size()));
        } else if (ends_with(name, "_KNEE_SUMMARY.json")) {
            summary_files.push_back(entry.path());
        }
    }

    std::sort(summary_files.begin(), summary_files.end());

    for (const auto& path : summary_files) {
        try {
            const std::string content = read_file_text(path);
            ParsedSessionSummaryRecord rec;
            if (!extract_json_string_field(content, "subject", rec.subject) ||
                !extract_json_string_field(content, "session", rec.session)) {
                continue;
            }
            if (!ApiHandlers::is_valid_identifier(rec.subject) ||
                !ApiHandlers::is_valid_identifier(rec.session)) {
                continue;
            }
            extract_json_string_field(content, "modality", rec.modality);
            double tmp = 0.0;
            if (extract_json_number_field(content, "n_cycles", tmp)) {
                rec.n_cycles = static_cast<int>(tmp);
            }
            extract_json_number_field(content, "mean_p", rec.mean_p);
            extract_json_number_field(content, "min_p", rec.min_p);
            extract_json_number_field(content, "max_p", rec.max_p);
            extract_json_number_field(content, "a_05_session", rec.a_05_session);
            extract_json_number_field(content, "a_07_session", rec.a_07_session);
            extract_json_number_field(content, "a_085_session", rec.a_085_session);
            extract_json_number_field(content, "k_uniform", rec.k_uniform);
            extract_json_number_field(content, "k_early_070", rec.k_early_070);
            extract_json_number_field(content, "k_late_085", rec.k_late_085);
            if (extract_json_number_field(content, "instability_alerts", tmp)) {
                rec.instability_alerts = static_cast<int>(tmp);
            }
            const std::string bb_key = rec.subject + "_" + rec.session;
            rec.has_blackbox = (blackbox_keys.find(bb_key) != blackbox_keys.end());
            records.push_back(std::move(rec));
        } catch (...) {
            continue;
        }
    }

    std::sort(records.begin(),
              records.end(),
              [](const ParsedSessionSummaryRecord& a, const ParsedSessionSummaryRecord& b) {
                  if (a.subject != b.subject) {
                      return a.subject < b.subject;
                  }
                  return a.session < b.session;
              });
    return records;
}

std::vector<std::string> split_path_segments(const std::string& path) {
    std::vector<std::string> segs;
    std::stringstream ss(path);
    std::string seg;
    while (std::getline(ss, seg, '/')) {
        if (!seg.empty()) {
            segs.push_back(seg);
        }
    }
    return segs;
}

class StrictJsonObjectParser {
public:
    explicit StrictJsonObjectParser(const std::string& input) : s_(input) {}

    bool parse_root_object(std::map<std::string, std::string>& string_fields,
                           std::set<std::string>& present_keys,
                           std::set<std::string>& non_string_keys) {
        skip_ws();
        if (pos_ >= s_.size() || s_[pos_] != '{') {
            return false;
        }
        ++pos_;
        skip_ws();
        if (pos_ < s_.size() && s_[pos_] == '}') {
            ++pos_;
            skip_ws();
            return pos_ == s_.size();
        }
        while (true) {
            skip_ws();
            std::string key;
            if (!parse_string(key)) {
                return false;
            }
            skip_ws();
            if (pos_ >= s_.size() || s_[pos_] != ':') {
                return false;
            }
            ++pos_;
            skip_ws();

            present_keys.insert(key);
            if (pos_ < s_.size() && s_[pos_] == '"') {
                std::string val;
                if (!parse_string(val)) {
                    return false;
                }
                string_fields[key] = std::move(val);
            } else {
                if (!parse_value(1)) {
                    return false;
                }
                non_string_keys.insert(key);
            }

            skip_ws();
            if (pos_ >= s_.size()) {
                return false;
            }
            if (s_[pos_] == '}') {
                ++pos_;
                break;
            }
            if (s_[pos_] != ',') {
                return false;
            }
            ++pos_;
        }
        skip_ws();
        return pos_ == s_.size();
    }

private:
    void skip_ws() {
        while (pos_ < s_.size()) {
            const char ch = s_[pos_];
            if (ch == ' ' || ch == '\t' || ch == '\r' || ch == '\n') {
                ++pos_;
            } else {
                break;
            }
        }
    }

    bool parse_string(std::string& out) {
        if (pos_ >= s_.size() || s_[pos_] != '"') {
            return false;
        }
        ++pos_;
        out.clear();
        while (pos_ < s_.size()) {
            const unsigned char ch = static_cast<unsigned char>(s_[pos_++]);
            if (ch == '"') {
                return true;
            }
            if (ch < 0x20) {
                return false;
            }
            if (ch == '\\') {
                if (pos_ >= s_.size()) {
                    return false;
                }
                const char esc = s_[pos_++];
                switch (esc) {
                    case '"': out.push_back('"'); break;
                    case '\\': out.push_back('\\'); break;
                    case '/': out.push_back('/'); break;
                    case 'b': out.push_back('\b'); break;
                    case 'f': out.push_back('\f'); break;
                    case 'n': out.push_back('\n'); break;
                    case 'r': out.push_back('\r'); break;
                    case 't': out.push_back('\t'); break;
                    case 'u': {
                        if (pos_ + 4 > s_.size()) {
                            return false;
                        }
                        for (size_t k = 0; k < 4; ++k) {
                            if (!std::isxdigit(static_cast<unsigned char>(s_[pos_ + k]))) {
                                return false;
                            }
                        }
                        pos_ += 4;
                        break;
                    }
                    default:
                        return false;
                }
            } else {
                out.push_back(static_cast<char>(ch));
            }
        }
        return false;
    }

    bool parse_number() {
        const size_t start = pos_;
        if (pos_ < s_.size() && s_[pos_] == '-') {
            ++pos_;
        }
        if (pos_ >= s_.size()) {
            return false;
        }
        if (s_[pos_] == '0') {
            ++pos_;
        } else if (std::isdigit(static_cast<unsigned char>(s_[pos_]))) {
            while (pos_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[pos_]))) {
                ++pos_;
            }
        } else {
            return false;
        }
        if (pos_ < s_.size() && s_[pos_] == '.') {
            ++pos_;
            if (pos_ >= s_.size() || !std::isdigit(static_cast<unsigned char>(s_[pos_]))) {
                return false;
            }
            while (pos_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[pos_]))) {
                ++pos_;
            }
        }
        if (pos_ < s_.size() && (s_[pos_] == 'e' || s_[pos_] == 'E')) {
            ++pos_;
            if (pos_ < s_.size() && (s_[pos_] == '+' || s_[pos_] == '-')) {
                ++pos_;
            }
            if (pos_ >= s_.size() || !std::isdigit(static_cast<unsigned char>(s_[pos_]))) {
                return false;
            }
            while (pos_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[pos_]))) {
                ++pos_;
            }
        }
        return pos_ > start;
    }

    bool parse_literal(const char* lit) {
        const size_t len = std::strlen(lit);
        if (pos_ + len > s_.size()) {
            return false;
        }
        if (s_.compare(pos_, len, lit) != 0) {
            return false;
        }
        pos_ += len;
        return true;
    }

    bool parse_value(int depth) {
        if (depth > 32) {
            return false;
        }
        skip_ws();
        if (pos_ >= s_.size()) {
            return false;
        }
        const char ch = s_[pos_];
        if (ch == '"') {
            std::string ignored;
            return parse_string(ignored);
        }
        if (ch == '{') {
            ++pos_;
            skip_ws();
            if (pos_ < s_.size() && s_[pos_] == '}') {
                ++pos_;
                return true;
            }
            while (true) {
                skip_ws();
                std::string k;
                if (!parse_string(k)) {
                    return false;
                }
                skip_ws();
                if (pos_ >= s_.size() || s_[pos_] != ':') {
                    return false;
                }
                ++pos_;
                if (!parse_value(depth + 1)) {
                    return false;
                }
                skip_ws();
                if (pos_ >= s_.size()) {
                    return false;
                }
                if (s_[pos_] == '}') {
                    ++pos_;
                    return true;
                }
                if (s_[pos_] != ',') {
                    return false;
                }
                ++pos_;
            }
        }
        if (ch == '[') {
            ++pos_;
            skip_ws();
            if (pos_ < s_.size() && s_[pos_] == ']') {
                ++pos_;
                return true;
            }
            while (true) {
                if (!parse_value(depth + 1)) {
                    return false;
                }
                skip_ws();
                if (pos_ >= s_.size()) {
                    return false;
                }
                if (s_[pos_] == ']') {
                    ++pos_;
                    return true;
                }
                if (s_[pos_] != ',') {
                    return false;
                }
                ++pos_;
            }
        }
        if (ch == 't') {
            return parse_literal("true");
        }
        if (ch == 'f') {
            return parse_literal("false");
        }
        if (ch == 'n') {
            return parse_literal("null");
        }
        if (ch == '-' || std::isdigit(static_cast<unsigned char>(ch))) {
            return parse_number();
        }
        return false;
    }

    const std::string& s_;
    size_t pos_{0};
};

std::string trim_ws_copy(const std::string& s) {
    size_t start = 0;
    while (start < s.size() && std::isspace(static_cast<unsigned char>(s[start]))) {
        ++start;
    }
    size_t end = s.size();
    while (end > start && std::isspace(static_cast<unsigned char>(s[end - 1]))) {
        --end;
    }
    return s.substr(start, end - start);
}

}  // namespace

ApiHandlers::ApiHandlers(std::string output_dir,
                         std::string static_dir,
                         DemoRunnerFn demo_runner)
    : output_dir_(std::move(output_dir)),
      static_dir_(std::move(static_dir)),
      demo_runner_(std::move(demo_runner)) {}

bool ApiHandlers::is_valid_identifier(const std::string& id) {
    if (id.empty() || id.size() > 64) {
        return false;
    }
    for (unsigned char ch : id) {
        if (!(std::isalnum(ch) || ch == '_' || ch == '-')) {
            return false;
        }
    }
    return true;
}

std::string ApiHandlers::json_escape(const std::string& s) {
    std::string out;
    out.reserve(s.size() + 8);
    for (unsigned char ch : s) {
        switch (ch) {
            case '"': out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\b': out += "\\b"; break;
            case '\f': out += "\\f"; break;
            case '\n': out += "\\n"; break;
            case '\r': out += "\\r"; break;
            case '\t': out += "\\t"; break;
            default:
                if (ch < 0x20) {
                    char buf[8];
                    std::snprintf(buf, sizeof(buf), "\\u%04x", ch);
                    out += buf;
                } else {
                    out.push_back(static_cast<char>(ch));
                }
                break;
        }
    }
    return out;
}

std::string ApiHandlers::constitutional_invariants_json() {
    return "{\n"
           "    \"advisory_only\": true,\n"
           "    \"clinical_action_authorized\": false,\n"
           "    \"cure_claim\": false,\n"
           "    \"wet_lab_validation_required\": true,\n"
           "    \"sentience_claimed\": false,\n"
           "    \"zoe_clone_claimed\": false,\n"
           "    \"l5_agi_qualified\": false\n"
           "  }";
}

HttpResponse ApiHandlers::handle(const HttpRequest& req) {
    if (req.method == "GET") {
        if (req.path == "/" || req.path == "/index.html" ||
            req.path == "/app.js" || req.path == "/style.css") {
            return handle_static_file(req.path);
        }
        if (req.path == "/api/patients") {
            return handle_get_patients();
        }

        const auto segs = split_path_segments(req.path);
        if (segs.size() == 4 && segs[0] == "api" && segs[1] == "patient" &&
            segs[3] == "sessions") {
            return handle_get_patient_sessions(segs[2]);
        }
        if (segs.size() == 4 && segs[0] == "api" && segs[1] == "patient" &&
            segs[3] == "autonomy_trend") {
            return handle_get_autonomy_trend(segs[2]);
        }
        if (segs.size() == 6 && segs[0] == "api" && segs[1] == "patient" &&
            segs[3] == "session" && segs[5] == "summary") {
            return handle_get_session_summary(segs[2], segs[4]);
        }
        if (segs.size() == 4 && segs[0] == "api" && segs[1] == "blackbox") {
            return handle_get_blackbox(segs[2], segs[3]);
        }

        return make_json_error(404, "Not Found", "Route not found: " + req.path);
    }

    if (req.method == "POST") {
        if (req.path == "/api/demo/run") {
            return handle_post_demo_run(req);
        }
        return make_json_error(404, "Not Found", "POST route not found: " + req.path);
    }

    return make_json_error(405, "Method Not Allowed", "Unsupported HTTP method: " + req.method);
}

HttpResponse ApiHandlers::handle_get_patients() {
    std::lock_guard<std::mutex> lock(io_mutex_);
    const auto records = scan_output_summaries(fs::path(output_dir_));

    std::map<std::string, std::vector<ParsedSessionSummaryRecord>> by_subject;
    for (const auto& r : records) {
        by_subject[r.subject].push_back(r);
    }

    std::ostringstream oss;
    oss << "{\n";
    oss << "  \"schema_version\": \"AM1_PATIENTS_V1\",\n";
    oss << "  \"patients\": [";
    size_t p_idx = 0;
    for (const auto& [subj, sess_list] : by_subject) {
        if (p_idx == 0) {
            oss << "\n";
        }
        const auto& latest = sess_list.back();
        oss << "    {\n";
        oss << "      \"subject\": \"" << json_escape(subj) << "\",\n";
        oss << "      \"n_sessions\": " << sess_list.size() << ",\n";
        oss << "      \"latest_session\": \"" << json_escape(latest.session) << "\",\n";
        oss << "      \"latest_mean_p\": " << latest.mean_p << ",\n";
        oss << "      \"sessions\": [";
        for (size_t i = 0; i < sess_list.size(); ++i) {
            oss << "\"" << json_escape(sess_list[i].session) << "\"";
            if (i + 1 < sess_list.size()) {
                oss << ", ";
            }
        }
        oss << "]\n";
        oss << "    }" << ((p_idx + 1 < by_subject.size()) ? "," : "") << "\n";
        ++p_idx;
    }
    oss << (by_subject.empty() ? "],\n" : "  ],\n");
    oss << "  \"constitutional_invariants\": " << constitutional_invariants_json() << "\n";
    oss << "}\n";

    return HttpResponse{200, "OK", "application/json; charset=utf-8", oss.str()};
}

HttpResponse ApiHandlers::handle_get_patient_sessions(const std::string& subject) {
    if (!is_valid_identifier(subject)) {
        return make_json_error(400, "Bad Request", "Invalid subject identifier");
    }

    std::lock_guard<std::mutex> lock(io_mutex_);
    const auto records = scan_output_summaries(fs::path(output_dir_));

    std::vector<ParsedSessionSummaryRecord> filtered;
    for (const auto& r : records) {
        if (r.subject == subject) {
            filtered.push_back(r);
        }
    }

    std::ostringstream oss;
    oss << "{\n";
    oss << "  \"schema_version\": \"AM1_PATIENT_SESSIONS_V1\",\n";
    oss << "  \"subject\": \"" << json_escape(subject) << "\",\n";
    oss << "  \"sessions\": [";
    for (size_t i = 0; i < filtered.size(); ++i) {
        const auto& r = filtered[i];
        if (i == 0) {
            oss << "\n";
        }
        oss << "    {\n";
        oss << "      \"session\": \"" << json_escape(r.session) << "\",\n";
        oss << "      \"modality\": \"" << json_escape(r.modality) << "\",\n";
        oss << "      \"n_cycles\": " << r.n_cycles << ",\n";
        oss << "      \"mean_p\": " << r.mean_p << ",\n";
        oss << "      \"a_05_session\": " << r.a_05_session << ",\n";
        oss << "      \"a_07_session\": " << r.a_07_session << ",\n";
        oss << "      \"a_085_session\": " << r.a_085_session << ",\n";
        oss << "      \"k_uniform\": " << r.k_uniform << ",\n";
        oss << "      \"k_early_070\": " << r.k_early_070 << ",\n";
        oss << "      \"k_late_085\": " << r.k_late_085 << ",\n";
        oss << "      \"instability_alerts\": " << r.instability_alerts << ",\n";
        oss << "      \"has_blackbox\": " << (r.has_blackbox ? "true" : "false") << "\n";
        oss << "    }" << ((i + 1 < filtered.size()) ? "," : "") << "\n";
    }
    oss << (filtered.empty() ? "],\n" : "  ],\n");
    oss << "  \"constitutional_invariants\": " << constitutional_invariants_json() << "\n";
    oss << "}\n";

    return HttpResponse{200, "OK", "application/json; charset=utf-8", oss.str()};
}

HttpResponse ApiHandlers::handle_get_session_summary(const std::string& subject,
                                                     const std::string& session) {
    if (!is_valid_identifier(subject) || !is_valid_identifier(session)) {
        return make_json_error(400, "Bad Request", "Invalid subject or session identifier");
    }

    std::lock_guard<std::mutex> lock(io_mutex_);
    const fs::path p =
        fs::path(output_dir_) / (subject + "_" + session + "_KNEE_SUMMARY.json");
    std::error_code ec;
    if (!fs::exists(p, ec) || !fs::is_regular_file(p, ec)) {
        return make_json_error(404, "Not Found", "Session summary not found");
    }

    try {
        return HttpResponse{200, "OK", "application/json; charset=utf-8", read_file_text(p)};
    } catch (const std::exception& ex) {
        return make_json_error(500, "Internal Server Error", ex.what());
    }
}

HttpResponse ApiHandlers::handle_get_autonomy_trend(const std::string& subject) {
    if (!is_valid_identifier(subject)) {
        return make_json_error(400, "Bad Request", "Invalid subject identifier");
    }

    std::lock_guard<std::mutex> lock(io_mutex_);
    const auto records = scan_output_summaries(fs::path(output_dir_));

    std::vector<ParsedSessionSummaryRecord> filtered;
    for (const auto& r : records) {
        if (r.subject == subject) {
            filtered.push_back(r);
        }
    }

    std::ostringstream oss;
    oss << "{\n";
    oss << "  \"schema_version\": \"AM1_AUTONOMY_TREND_V1\",\n";
    oss << "  \"subject\": \"" << json_escape(subject) << "\",\n";
    oss << "  \"n_sessions\": " << filtered.size() << ",\n";
    oss << "  \"trend\": [";
    for (size_t i = 0; i < filtered.size(); ++i) {
        const auto& r = filtered[i];
        if (i == 0) {
            oss << "\n";
        }
        oss << "    {\n";
        oss << "      \"session\": \"" << json_escape(r.session) << "\",\n";
        oss << "      \"n_cycles\": " << r.n_cycles << ",\n";
        oss << "      \"mean_p\": " << r.mean_p << ",\n";
        oss << "      \"min_p\": " << r.min_p << ",\n";
        oss << "      \"max_p\": " << r.max_p << ",\n";
        oss << "      \"a_05_session\": " << r.a_05_session << ",\n";
        oss << "      \"a_07_session\": " << r.a_07_session << ",\n";
        oss << "      \"a_085_session\": " << r.a_085_session << ",\n";
        oss << "      \"k_uniform\": " << r.k_uniform << ",\n";
        oss << "      \"k_early_070\": " << r.k_early_070 << ",\n";
        oss << "      \"k_late_085\": " << r.k_late_085 << ",\n";
        oss << "      \"instability_alerts\": " << r.instability_alerts << "\n";
        oss << "    }" << ((i + 1 < filtered.size()) ? "," : "") << "\n";
    }
    oss << (filtered.empty() ? "],\n" : "  ],\n");
    oss << "  \"constitutional_invariants\": " << constitutional_invariants_json() << "\n";
    oss << "}\n";

    return HttpResponse{200, "OK", "application/json; charset=utf-8", oss.str()};
}

HttpResponse ApiHandlers::handle_get_blackbox(const std::string& subject,
                                              const std::string& session) {
    if (!is_valid_identifier(subject) || !is_valid_identifier(session)) {
        return make_json_error(400, "Bad Request", "Invalid subject or session identifier");
    }

    std::lock_guard<std::mutex> lock(io_mutex_);
    const fs::path p =
        fs::path(output_dir_) / (subject + "_" + session + "_BLACKBOX.json");
    std::error_code ec;
    if (!fs::exists(p, ec) || !fs::is_regular_file(p, ec)) {
        return make_json_error(404, "Not Found", "Blackbox FDR artifact not found");
    }

    try {
        return HttpResponse{200, "OK", "application/json; charset=utf-8", read_file_text(p)};
    } catch (const std::exception& ex) {
        return make_json_error(500, "Internal Server Error", ex.what());
    }
}

HttpResponse ApiHandlers::handle_post_demo_run(const HttpRequest& req) {
    std::string subject = "SUBJ001";
    std::string session = "S_DEMO";

    const std::string trimmed_body = trim_ws_copy(req.body);
    if (!trimmed_body.empty()) {
        StrictJsonObjectParser parser(trimmed_body);
        std::map<std::string, std::string> string_fields;
        std::set<std::string> present_keys;
        std::set<std::string> non_string_keys;
        if (!parser.parse_root_object(string_fields, present_keys, non_string_keys)) {
            return make_json_error(400, "Bad Request", "invalid_json");
        }
        if (non_string_keys.count("subject") > 0 || non_string_keys.count("session") > 0) {
            return make_json_error(400, "Bad Request", "invalid_json");
        }
        auto subj_it = string_fields.find("subject");
        if (subj_it != string_fields.end() && !subj_it->second.empty()) {
            subject = subj_it->second;
        }
        auto sess_it = string_fields.find("session");
        if (sess_it != string_fields.end() && !sess_it->second.empty()) {
            session = sess_it->second;
        }
    }

    if (!is_valid_identifier(subject) || !is_valid_identifier(session)) {
        return make_json_error(
            400, "Bad Request", "Invalid subject or session identifier for demo run");
    }

    if (!demo_runner_) {
        return make_json_error(
            503, "Service Unavailable", "Demo runner callback is not configured");
    }

    std::lock_guard<std::mutex> lock(io_mutex_);
    try {
        const std::string summary_json = demo_runner_(subject, session);
        return HttpResponse{200, "OK", "application/json; charset=utf-8", summary_json};
    } catch (const std::exception& ex) {
        return make_json_error(500, "Internal Server Error", ex.what());
    }
}

HttpResponse ApiHandlers::handle_static_file(const std::string& url_path) {
    if (static_dir_.empty()) {
        return make_json_error(404, "Not Found", "Static directory not configured");
    }

    std::string rel = "index.html";
    std::string mime = "text/html; charset=utf-8";
    if (url_path == "/" || url_path == "/index.html") {
        rel = "index.html";
        mime = "text/html; charset=utf-8";
    } else if (url_path == "/app.js") {
        rel = "app.js";
        mime = "application/javascript; charset=utf-8";
    } else if (url_path == "/style.css") {
        rel = "style.css";
        mime = "text/css; charset=utf-8";
    } else {
        return make_json_error(404, "Not Found", "Static asset not found");
    }

    std::error_code ec;
    const fs::path base = fs::weakly_canonical(fs::path(static_dir_), ec);
    if (ec) {
        return make_json_error(404, "Not Found", "Static directory missing");
    }
    const fs::path target = fs::weakly_canonical(base / rel, ec);
    if (ec || target.parent_path() != base || !fs::exists(target, ec) ||
        !fs::is_regular_file(target, ec)) {
        return make_json_error(404, "Not Found", "Static asset missing: " + rel);
    }

    try {
        return HttpResponse{200, "OK", mime, read_file_text(target)};
    } catch (const std::exception& ex) {
        return make_json_error(500, "Internal Server Error", ex.what());
    }
}

}  // namespace zoe::am1
