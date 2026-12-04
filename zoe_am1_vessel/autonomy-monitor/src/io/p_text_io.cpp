#include "io/p_text_io.h"

#include <algorithm>
#include <cctype>
#include <fstream>
#include <iomanip>
#include <sstream>
#include <stdexcept>

namespace zoe::am1 {

namespace {

std::string trim_copy(const std::string& s) {
    size_t start = 0;
    while (start < s.size() &&
           std::isspace(static_cast<unsigned char>(s[start]))) {
        ++start;
    }
    size_t end = s.size();
    while (end > start &&
           std::isspace(static_cast<unsigned char>(s[end - 1]))) {
        --end;
    }
    return s.substr(start, end - start);
}

std::vector<std::string> split_csv_line(const std::string& line) {
    std::vector<std::string> cols;
    std::stringstream ss(line);
    std::string cell;
    while (std::getline(ss, cell, ',')) {
        cols.push_back(trim_copy(cell));
    }
    if (!line.empty() && line.back() == ',') {
        cols.emplace_back();
    }
    return cols;
}

bool parse_bool_flag(const std::string& token) {
    std::string lower;
    lower.reserve(token.size());
    for (char ch : token) {
        lower.push_back(static_cast<char>(
            std::tolower(static_cast<unsigned char>(ch))));
    }
    if (lower == "true" || lower == "yes") {
        return true;
    }
    if (lower == "false" || lower == "no" || lower.empty()) {
        return false;
    }
    return std::stoi(token) != 0;
}

}  // namespace

KneeCyclesFile read_knee_cycles_csv(const std::string& path) {
    std::ifstream ifs(path);
    if (!ifs.is_open()) {
        throw std::runtime_error("Unable to open knee cycles CSV: " + path);
    }

    KneeCyclesFile out;
    std::string raw_line;
    bool saw_header = false;
    size_t line_num = 0;

    while (std::getline(ifs, raw_line)) {
        ++line_num;
        const std::string line = trim_copy(raw_line);
        if (line.empty()) {
            continue;
        }
        if (line[0] == '#') {
            const std::string body = trim_copy(line.substr(1));
            const size_t eq = body.find('=');
            if (eq != std::string::npos) {
                const std::string key = trim_copy(body.substr(0, eq));
                const std::string val = trim_copy(body.substr(eq + 1));
                if (key == "subject" && !val.empty()) {
                    out.subject = val;
                } else if (key == "session" && !val.empty()) {
                    out.session = val;
                } else if (key == "hr_rest_bpm" && !val.empty()) {
                    out.hr_rest_bpm = std::stod(val);
                }
            }
            continue;
        }

        const auto cols = split_csv_line(line);
        if (!saw_header) {
            if (cols.size() != 12 || cols[0] != "cycle_idx") {
                throw std::runtime_error(
                    "Invalid CSV header in " + path + " at line " +
                    std::to_string(line_num));
            }
            saw_header = true;
            continue;
        }

        if (cols.size() != 12) {
            throw std::runtime_error(
                "Expected 12 CSV columns in " + path + " at line " +
                std::to_string(line_num));
        }

        KneeCycleRow row;
        row.cycle_idx = std::stoi(cols[0]);
        row.t_start_s = std::stod(cols[1]);
        row.t_end_s = std::stod(cols[2]);
        row.input.rom_deg = std::stod(cols[3]);
        row.input.peak_flexion_deg = std::stod(cols[4]);
        row.input.assist_torque_nm = std::stod(cols[5]);
        row.input.stance_fraction = std::stod(cols[6]);
        row.input.jerk_norm = std::stod(cols[7]);
        row.input.pain_0_10 = std::stod(cols[8]);
        row.input.fatigue_0_10 = std::stod(cols[9]);
        row.input.hr_bpm = std::stod(cols[10]);
        row.input.hr_rest_bpm = out.hr_rest_bpm;
        row.input.instability_flag = parse_bool_flag(cols[11]);
        out.rows.push_back(row);
    }

    if (!saw_header) {
        throw std::runtime_error("Missing CSV header in " + path);
    }
    return out;
}

std::vector<KneeCycleResult> evaluate_knee_cycles(
    const std::vector<KneeCycleRow>& rows,
    size_t window_size) {
    std::vector<KneeCycleResult> results;
    results.reserve(rows.size());

    std::vector<double> p_values;
    std::vector<bool> flags;
    p_values.reserve(rows.size());
    flags.reserve(rows.size());

    for (const auto& row : rows) {
        KneeCycleResult res;
        res.cycle_idx = row.cycle_idx;
        res.t_start_s = row.t_start_s;
        res.t_end_s = row.t_end_s;
        res.input = row.input;
        res.score = score_knee_gait(row.input);
        p_values.push_back(res.score.value);
        flags.push_back(row.input.instability_flag);
        results.push_back(res);
    }

    const auto windows = compute_sliding_a_tau(p_values, flags, window_size);
    for (size_t i = 0; i < results.size() && i < windows.size(); ++i) {
        results[i].windowed = windows[i];
    }
    return results;
}

std::vector<KneeCycleResult> evaluate_knee_cycles(
    const std::vector<SegmentedKneeCycle>& cycles,
    size_t window_size) {
    std::vector<KneeCycleRow> rows;
    rows.reserve(cycles.size());
    for (const auto& c : cycles) {
        KneeCycleRow r;
        r.cycle_idx = c.cycle_idx;
        r.t_start_s = c.t_start_s;
        r.t_end_s = c.t_end_s;
        r.input = c.input;
        rows.push_back(r);
    }
    return evaluate_knee_cycles(rows, window_size);
}

std::string format_p_log(const std::string& subject,
                         const std::string& session,
                         const std::vector<KneeCycleResult>& results) {
    std::ostringstream oss;
    oss << "# AUTONOMY_P_LOG v1\n";
    oss << "# subject=" << subject << "\n";
    oss << "# session=" << session << "\n";
    oss << "# modality=KNEE_GAIT\n";
    oss << "# advisory_only=True\n";
    oss << "# clinical_action_authorized=False\n";
    oss << "cycle_idx,t_start_s,t_end_s,p_value,c_assist_indep,c_rom,"
           "c_symmetry,c_smoothness,c_effort_comfort,a_05_w,a_07_w,"
           "instability_alert\n";

    for (const auto& r : results) {
        oss << r.cycle_idx << ","
            << std::fixed << std::setprecision(4)
            << r.t_start_s << ","
            << r.t_end_s << ","
            << std::setprecision(9)
            << r.score.value << ","
            << r.score.components[0] << ","
            << r.score.components[1] << ","
            << r.score.components[2] << ","
            << r.score.components[3] << ","
            << r.score.components[4] << ","
            << r.windowed.a_05_w << ","
            << r.windowed.a_07_w << ","
            << (r.windowed.instability_alert ? 1 : 0) << "\n";
    }
    return oss.str();
}

void write_p_log(const std::string& path,
                 const std::string& subject,
                 const std::string& session,
                 const std::vector<KneeCycleResult>& results) {
    std::ofstream ofs(path);
    if (!ofs.is_open()) {
        throw std::runtime_error("Unable to write .p log: " + path);
    }
    ofs << format_p_log(subject, session, results);
    if (!ofs.good()) {
        throw std::runtime_error("Failed writing .p log: " + path);
    }
}

}  // namespace zoe::am1
