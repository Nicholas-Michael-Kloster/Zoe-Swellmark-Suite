/*
 * Zoe Swellmark Universal Autonomy Kernel - C++17 CLI
 *
 * Strictly non-clinical computational research framing:
 *   advisory_only = true, clinical_action_authorized = false,
 *   cure_claim = false, wet_lab_validation_required = true,
 *   sentience_claimed = false, zoe_clone_claimed = false,
 *   l5_agi_qualified = false
 */

#include "autonomy_kernel.hpp"

#include <cmath>
#include <cstdio>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

std::string format_double_exact(double v) {
    char buf[64];
    if (v == 0.0) {
        v = 0.0;
    }
    std::snprintf(buf, sizeof(buf), "%.17g", v);
    return std::string(buf);
}

std::string p8_to_json(const zoe::kernel::P8Result &res) {
    std::ostringstream os;
    os << "{\"format\":\"P8\",\"header_type\":\"" << res.header_type
       << "\",\"n\":" << res.n
       << ",\"sum_p\":" << res.sum_p
       << ",\"mean_p\":" << format_double_exact(res.mean_p)
       << ",\"thresholds\":[";
    for (size_t i = 0; i < res.thresholds.size(); ++i) {
        if (i > 0) os << ',';
        os << static_cast<unsigned int>(res.thresholds[i]);
    }
    os << "],\"counts\":[";
    for (size_t i = 0; i < res.counts.size(); ++i) {
        if (i > 0) os << ',';
        os << res.counts[i];
    }
    os << "],\"fractions\":[";
    for (size_t i = 0; i < res.fractions.size(); ++i) {
        if (i > 0) os << ',';
        os << format_double_exact(res.fractions[i]);
    }
    os << "],\"grid_11_counts\":[";
    for (size_t i = 0; i < res.grid_11_counts.size(); ++i) {
        if (i > 0) os << ',';
        os << res.grid_11_counts[i];
    }
    os << "],\"K_uniform\":" << format_double_exact(res.K_uniform)
       << ",\"K_trapezoid\":" << format_double_exact(res.K_trapezoid) << '}';
    return os.str();
}

std::string float_to_json(const zoe::kernel::FloatResult &res) {
    std::ostringstream os;
    os << "{\"format\":\"FLOAT\",\"n\":" << res.n
       << ",\"mean_p\":" << format_double_exact(res.mean_p)
       << ",\"taus\":[";
    for (size_t i = 0; i < res.taus.size(); ++i) {
        if (i > 0) os << ',';
        os << format_double_exact(res.taus[i]);
    }
    os << "],\"A_counts\":[";
    for (size_t i = 0; i < res.A_counts.size(); ++i) {
        if (i > 0) os << ',';
        os << res.A_counts[i];
    }
    os << "],\"A_fractions\":[";
    for (size_t i = 0; i < res.A_fractions.size(); ++i) {
        if (i > 0) os << ',';
        os << format_double_exact(res.A_fractions[i]);
    }
    os << "],\"grid_21_counts\":[";
    for (size_t i = 0; i < res.grid_21_counts.size(); ++i) {
        if (i > 0) os << ',';
        os << res.grid_21_counts[i];
    }
    os << "],\"K_uniform\":" << format_double_exact(res.K_uniform)
       << ",\"K_trapezoid\":" << format_double_exact(res.K_trapezoid) << '}';
    return os.str();
}

std::vector<double> parse_csv_doubles(const std::string &csv, bool allow_empty) {
    std::vector<double> out;
    if (csv.empty()) {
        if (!allow_empty) {
            throw std::invalid_argument("empty CSV list");
        }
        return out;
    }

    size_t start = 0;
    while (true) {
        size_t comma = csv.find(',', start);
        size_t len = (comma == std::string::npos) ? (csv.size() - start) : (comma - start);
        if (len == 0) {
            throw std::invalid_argument("empty CSV token");
        }
        out.push_back(zoe::kernel::parse_decimal_double(csv.substr(start, len)));
        if (comma == std::string::npos) {
            break;
        }
        start = comma + 1;
        if (start >= csv.size()) {
            throw std::invalid_argument("trailing comma in CSV");
        }
    }
    return out;
}

int cmd_canonical_check() {
    const std::vector<double> canon_p = {0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75};
    const std::vector<double> canon_taus = {0.5, 0.7, 0.85};
    const std::vector<uint8_t> canon_p8 = {
        10u, 0u, 51u, 102u, 128u, 166u, 179u, 204u, 230u, 26u, 153u, 191u
    };
    const std::array<uint64_t, 21> exp_g21 = {
        10, 10, 9, 9, 8, 8, 8, 8, 7, 7, 6, 6, 5, 4, 3, 2, 1, 1, 0, 0, 0
    };
    const std::array<uint64_t, 11> exp_g11 = {
        10, 9, 8, 8, 7, 6, 5, 3, 1, 0, 0
    };

    auto fres = zoe::kernel::autonomy_kernel(canon_p, canon_taus);
    for (size_t i = 0; i < canon_p.size(); ++i) {
        if (zoe::kernel::quantize_u8(canon_p[i]) != canon_p8[2 + i]) {
            throw std::runtime_error("quantize_u8 canonical mismatch");
        }
    }
    auto pres = zoe::kernel::eval_p8(canon_p8);

    if (fres.n != 10
        || std::fabs(fres.mean_p - 0.56) > 1e-12
        || fres.A_counts != std::vector<uint64_t>{6, 3, 1}
        || fres.grid_21_counts != exp_g21
        || fres.K_uniform != (112.0 / 210.0)
        || fres.K_trapezoid != 0.535) {
        throw std::runtime_error("float canonical mismatch");
    }
    if (pres.n != 10
        || pres.sum_p != 1430
        || pres.mean_p != (1430.0 / 2550.0)
        || pres.counts != std::vector<uint64_t>{6, 3, 1}
        || pres.grid_11_counts != exp_g11
        || pres.K_uniform != (57.0 / 110.0)
        || pres.K_trapezoid != 0.52) {
        throw std::runtime_error("p8 canonical mismatch");
    }

    std::cout << "{\"float_result\":" << float_to_json(fres)
              << ",\"p8_result\":" << p8_to_json(pres)
              << ",\"ok\":true}\n";
    return 0;
}

} // namespace

int main(int argc, char **argv) {
    try {
        if (argc < 2) {
            std::cerr << "Usage: cpp17_cli <eval-p8|eval-float|parse-log|to-log|canonical-check> ...\n";
            return 1;
        }
        std::string cmd = argv[1];

        if (cmd == "eval-p8") {
            if (argc != 3) {
                std::cerr << "Usage: cpp17_cli eval-p8 <path>\n";
                return 1;
            }
            auto res = zoe::kernel::eval_p8_file(argv[2]);
            std::cout << p8_to_json(res) << '\n';
            return 0;
        }
        if (cmd == "eval-float") {
            if (argc < 3 || argc > 4) {
                std::cerr << "Usage: cpp17_cli eval-float <p_csv> [taus_csv]\n";
                return 1;
            }
            auto p_vals = parse_csv_doubles(argv[2], true);
            std::vector<double> taus = {0.5, 0.7, 0.85};
            if (argc == 4) {
                taus = parse_csv_doubles(argv[3], false);
            }
            auto res = zoe::kernel::autonomy_kernel(p_vals, taus);
            std::cout << float_to_json(res) << '\n';
            return 0;
        }
        if (cmd == "parse-log") {
            if (argc != 3) {
                std::cerr << "Usage: cpp17_cli parse-log <line>\n";
                return 1;
            }
            auto rec = zoe::kernel::parse_log_line(argv[2]);
            std::cout << "{\"PAT\":\"" << rec.pat
                      << "\",\"SES\":\"" << rec.ses
                      << "\",\"TYPE\":\"" << rec.type
                      << "\",\"N\":" << rec.n
                      << ",\"M\":" << format_double_exact(rec.m)
                      << ",\"G\":" << format_double_exact(rec.g)
                      << ",\"VG\":" << format_double_exact(rec.vg)
                      << ",\"K\":" << format_double_exact(rec.k)
                      << "}\n";
            return 0;
        }
        if (cmd == "to-log") {
            if (argc != 6) {
                std::cerr << "Usage: cpp17_cli to-log <pat> <ses> <type> <path.p8>\n";
                return 1;
            }
            zoe::kernel::validate_log_id(argv[2]);
            zoe::kernel::validate_log_id(argv[3]);
            zoe::kernel::validate_log_id(argv[4]);
            auto res = zoe::kernel::eval_p8_file(argv[5]);
            std::cout << zoe::kernel::format_log_line(argv[2], argv[3], argv[4], res) << '\n';
            return 0;
        }
        if (cmd == "canonical-check") {
            if (argc != 2) {
                std::cerr << "Usage: cpp17_cli canonical-check\n";
                return 1;
            }
            return cmd_canonical_check();
        }

        std::cerr << "Unknown subcommand: " << cmd << '\n';
        return 1;
    } catch (const std::exception &ex) {
        std::cerr << "Error: " << ex.what() << '\n';
        return 1;
    }
}
