#include "zoe_kernel.h"

#include <algorithm>
#include <cctype>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

std::string trim(const std::string& s) {
    std::size_t start = 0;
    while (start < s.size() && std::isspace(static_cast<unsigned char>(s[start]))) {
        ++start;
    }
    std::size_t end = s.size();
    while (end > start && std::isspace(static_cast<unsigned char>(s[end - 1]))) {
        --end;
    }
    return s.substr(start, end - start);
}

std::string to_lower(std::string s) {
    for (char& ch : s) {
        ch = static_cast<char>(std::tolower(static_cast<unsigned char>(ch)));
    }
    return s;
}

std::vector<std::string> split_csv_line(const std::string& line) {
    std::vector<std::string> fields;
    std::string current;
    std::istringstream iss(line);
    while (std::getline(iss, current, ',')) {
        fields.push_back(trim(current));
    }
    if (!line.empty() && line.back() == ',') {
        fields.push_back("");
    }
    return fields;
}

double parse_finite_double(const std::string& token, std::size_t row_num, const std::string& col_name) {
    if (token.empty()) {
        throw std::invalid_argument("Empty numeric field at row " + std::to_string(row_num) +
                                    " column '" + col_name + "'");
    }
    std::size_t idx = 0;
    double val = 0.0;
    try {
        val = std::stod(token, &idx);
    } catch (const std::exception&) {
        throw std::invalid_argument("Non-numeric field '" + token + "' at row " +
                                    std::to_string(row_num) + " column '" + col_name + "'");
    }
    if (idx != token.size() || !std::isfinite(val)) {
        throw std::invalid_argument("Non-finite or trailing characters in '" + token +
                                    "' at row " + std::to_string(row_num) + " column '" + col_name + "'");
    }
    return val;
}

double clamp01(double v) {
    return std::clamp(v, 0.0, 1.0);
}

std::string format_hex_compact(const std::vector<std::uint8_t>& bytes) {
    std::ostringstream oss;
    oss << std::uppercase << std::hex << std::setfill('0');
    for (std::uint8_t b : bytes) {
        oss << std::setw(2) << static_cast<unsigned int>(b);
    }
    return oss.str();
}

int find_column(const std::vector<std::string>& headers_lower, const std::string& target) {
    for (std::size_t i = 0; i < headers_lower.size(); ++i) {
        if (headers_lower[i] == target) {
            return static_cast<int>(i);
        }
    }
    return -1;
}

std::string inject_p_values_and_hex(const std::string& base_json,
                                    const std::vector<double>& p_values,
                                    const std::string& p8_hex) {
    const std::size_t close_pos = base_json.rfind('}');
    if (close_pos == std::string::npos) {
        return base_json;
    }
    std::ostringstream extra;
    extra << std::setprecision(12);
    extra << ",\n  \"p8_hex\": \"" << p8_hex << "\",\n";
    extra << "  \"p_values\": [";
    for (std::size_t i = 0; i < p_values.size(); ++i) {
        if (i > 0) extra << ", ";
        extra << p_values[i];
    }
    extra << "]\n}";
    return base_json.substr(0, close_pos) + extra.str();
}

} // namespace

int main(int argc, char* argv[]) {
    if (argc < 3 || argc > 4) {
        std::cerr << "Usage: zoe_csv_ingest <input_csv> <output_p8> [output_json]\n";
        return 1;
    }

    const std::string input_csv = argv[1];
    const std::string output_p8 = argv[2];
    const std::string output_json = (argc == 4) ? argv[3] : "";

    try {
        std::ifstream in(input_csv);
        if (!in.is_open()) {
            throw std::runtime_error("Failed to open input CSV: " + input_csv);
        }

        std::string header_line;
        while (std::getline(in, header_line)) {
            header_line = trim(header_line);
            if (!header_line.empty()) {
                break;
            }
        }
        if (header_line.empty()) {
            throw std::invalid_argument("CSV file is empty or missing header row");
        }

        const std::vector<std::string> headers = split_csv_line(header_line);
        std::vector<std::string> headers_lower;
        headers_lower.reserve(headers.size());
        for (const std::string& h : headers) {
            headers_lower.push_back(to_lower(h));
        }

        const int idx_knee = find_column(headers_lower, "knee_flex_deg");
        const int idx_sym = find_column(headers_lower, "symmetry");
        const int idx_comf = find_column(headers_lower, "comfort");
        const int idx_smth = find_column(headers_lower, "smoothness");

        const int idx_p = find_column(headers_lower, "p");
        const int idx_p_score = find_column(headers_lower, "p_score");

        std::vector<std::vector<std::string>> raw_rows;
        std::string line;
        while (std::getline(in, line)) {
            std::string trimmed = trim(line);
            if (trimmed.empty()) {
                continue;
            }
            std::vector<std::string> fields = split_csv_line(trimmed);
            if (fields.size() != headers.size()) {
                throw std::invalid_argument("Row column count mismatch: expected " +
                                            std::to_string(headers.size()) + ", got " +
                                            std::to_string(fields.size()));
            }
            raw_rows.push_back(std::move(fields));
        }

        if (raw_rows.empty()) {
            throw std::invalid_argument("CSV contains zero data rows");
        }

        std::vector<double> p_values;
        p_values.reserve(raw_rows.size());

        if (idx_knee >= 0 && idx_sym >= 0 && idx_comf >= 0 && idx_smth >= 0) {
            for (std::size_t r = 0; r < raw_rows.size(); ++r) {
                const auto& row = raw_rows[r];
                const double knee_deg = parse_finite_double(row[idx_knee], r + 2, headers[idx_knee]);
                const double symmetry = parse_finite_double(row[idx_sym], r + 2, headers[idx_sym]);
                const double comfort = parse_finite_double(row[idx_comf], r + 2, headers[idx_comf]);
                const double smoothness = parse_finite_double(row[idx_smth], r + 2, headers[idx_smth]);

                const double rom_norm = clamp01(knee_deg / 65.0);
                const double sym_norm = clamp01(symmetry);
                const double comf_norm = clamp01(comfort);
                const double smth_norm = clamp01(smoothness);
                const double p_cycle = clamp01(
                    0.30 * rom_norm + 0.30 * sym_norm + 0.25 * comf_norm + 0.15 * smth_norm);
                p_values.push_back(p_cycle);
            }
        } else if (idx_p >= 0 || idx_p_score >= 0) {
            const int p_col = (idx_p >= 0) ? idx_p : idx_p_score;
            for (std::size_t r = 0; r < raw_rows.size(); ++r) {
                const double val = parse_finite_double(raw_rows[r][p_col], r + 2, headers[p_col]);
                p_values.push_back(clamp01(val));
            }
        } else {
            std::vector<std::size_t> active_cols;
            for (std::size_t c = 0; c < headers_lower.size(); ++c) {
                if (c == 0 && (headers_lower[0] == "cycle_id" ||
                               headers_lower[0] == "step_id" ||
                               headers_lower[0] == "id" ||
                               headers_lower[0] == "time")) {
                    continue;
                }
                active_cols.push_back(c);
            }
            if (active_cols.empty()) {
                throw std::invalid_argument("CSV has no numeric data columns to normalize");
            }

            std::vector<std::vector<double>> matrix(
                raw_rows.size(), std::vector<double>(active_cols.size(), 0.0));
            std::vector<double> col_max(active_cols.size(), 0.0);

            for (std::size_t r = 0; r < raw_rows.size(); ++r) {
                for (std::size_t j = 0; j < active_cols.size(); ++j) {
                    const std::size_t c = active_cols[j];
                    const double v = parse_finite_double(raw_rows[r][c], r + 2, headers[c]);
                    matrix[r][j] = v;
                    if (r == 0 || v > col_max[j]) {
                        col_max[j] = v;
                    }
                }
            }

            for (std::size_t r = 0; r < raw_rows.size(); ++r) {
                double sum_norm = 0.0;
                for (std::size_t j = 0; j < active_cols.size(); ++j) {
                    double v = matrix[r][j];
                    if (col_max[j] > 1.0) {
                        const double scale = 1.0 / std::max(90.0, col_max[j]);
                        v *= scale;
                    }
                    sum_norm += clamp01(v);
                }
                p_values.push_back(clamp01(sum_norm / static_cast<double>(active_cols.size())));
            }
        }

        const std::vector<std::uint8_t> encoded = zoe::zoe_encode_p8(p_values);
        zoe::zoe_write_p8(output_p8, p_values);

        const zoe::KernelResult res = zoe::zoe_autonomy_kernel(p_values);
        const std::string base_json = zoe::zoe_result_to_json(res, "csv_ingest");
        const std::string full_json = inject_p_values_and_hex(
            base_json, p_values, format_hex_compact(encoded));

        if (!output_json.empty()) {
            std::filesystem::path json_path(output_json);
            if (!json_path.parent_path().empty()) {
                std::filesystem::create_directories(json_path.parent_path());
            }
            std::ofstream jout(json_path, std::ios::trunc);
            if (!jout.is_open()) {
                throw std::runtime_error("Failed to open output JSON file: " + output_json);
            }
            jout << full_json << "\n";
            if (!jout.good()) {
                throw std::runtime_error("Failed writing output JSON file: " + output_json);
            }
        }

        std::cout << full_json << "\n";
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "Error in zoe_csv_ingest: " << ex.what() << "\n";
        return 1;
    }
}
