#include "zoe_kernel.h"

#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <sstream>
#include <stdexcept>

namespace zoe {

namespace {

double clamp01(double v) {
    return std::clamp(v, 0.0, 1.0);
}

double compute_coverage(const std::vector<double>& clamped_p, double tau) {
    std::size_t count = 0;
    for (double p : clamped_p) {
        if (p > tau) {
            ++count;
        }
    }
    return static_cast<double>(count) / static_cast<double>(clamped_p.size());
}

std::string json_escape(const std::string& s) {
    std::ostringstream oss;
    for (unsigned char c : s) {
        switch (c) {
            case '"': oss << "\\\""; break;
            case '\\': oss << "\\\\"; break;
            case '\b': oss << "\\b"; break;
            case '\f': oss << "\\f"; break;
            case '\n': oss << "\\n"; break;
            case '\r': oss << "\\r"; break;
            case '\t': oss << "\\t"; break;
            default:
                if (c < 0x20) {
                    oss << "\\u" << std::hex << std::setw(4) << std::setfill('0')
                        << static_cast<int>(c) << std::dec;
                } else {
                    oss << static_cast<char>(c);
                }
                break;
        }
    }
    return oss.str();
}

std::string format_pct(double ratio) {
    std::ostringstream oss;
    oss << std::fixed << std::setprecision(1) << (ratio * 100.0);
    return oss.str();
}

std::string build_narrative(const KernelResult& res) {
    std::ostringstream oss;
    oss << "Observe: Across " << res.n << " cycles, we recorded a mean score of "
        << std::fixed << std::setprecision(3) << res.mean_p
        << " with " << format_pct(res.a_safe) << "% above 0.50, "
        << format_pct(res.a_good) << "% above 0.70, and "
        << format_pct(res.a_very_good) << "% above 0.85. "
        << "Interpret: Together, you and I see an autonomy integral K_uniform of "
        << std::fixed << std::setprecision(3) << res.k_uniform
        << " across the threshold grid, keeping partial views visible without overclaiming. "
        << "Invite: Let's talk about how that felt and decide what you want to explore next.";
    return oss.str();
}

} // namespace

std::vector<double> default_taus() {
    std::vector<double> taus;
    taus.reserve(21);
    for (int i = 0; i <= 20; ++i) {
        taus.push_back(static_cast<double>(i) / 20.0);
    }
    return taus;
}

KernelResult zoe_autonomy_kernel(const std::vector<double>& p_values,
                                 const std::vector<double>& taus) {
    if (p_values.empty()) {
        throw std::invalid_argument("p_values must be non-empty");
    }
    if (taus.empty()) {
        throw std::invalid_argument("taus must be non-empty");
    }

    std::vector<double> clamped_p;
    clamped_p.reserve(p_values.size());
    double sum_p = 0.0;
    for (double v : p_values) {
        if (!std::isfinite(v)) {
            throw std::invalid_argument("p_values must contain only finite numbers");
        }
        double c = clamp01(v);
        clamped_p.push_back(c);
        sum_p += c;
    }

    for (std::size_t j = 0; j < taus.size(); ++j) {
        if (!std::isfinite(taus[j])) {
            throw std::invalid_argument("taus must contain only finite numbers");
        }
        if (j > 0 && taus[j] < taus[j - 1]) {
            throw std::invalid_argument("taus must be sorted in non-decreasing order");
        }
    }

    KernelResult res;
    res.n = clamped_p.size();
    res.mean_p = sum_p / static_cast<double>(res.n);
    res.taus = taus;
    res.a_tau.reserve(taus.size());

    for (double tau : taus) {
        res.a_tau.push_back(compute_coverage(clamped_p, tau));
    }

    if (taus.size() < 2) {
        res.k_uniform = res.a_tau[0];
    } else {
        double integral = 0.0;
        for (std::size_t j = 0; j + 1 < taus.size(); ++j) {
            double width = taus[j + 1] - taus[j];
            integral += 0.5 * (res.a_tau[j] + res.a_tau[j + 1]) * width;
        }
        res.k_uniform = integral;
    }

    res.a_safe = compute_coverage(clamped_p, 0.50);
    res.a_good = compute_coverage(clamped_p, 0.70);
    res.a_very_good = compute_coverage(clamped_p, 0.85);

    return res;
}

std::vector<std::uint8_t> zoe_encode_p8(const std::vector<double>& p_values) {
    if (p_values.empty()) {
        throw std::invalid_argument("p_values must be non-empty for .P8 encoding");
    }
    if (p_values.size() > 65535u) {
        throw std::invalid_argument("p_values length exceeds uint16_t .P8 limit (65535)");
    }

    const std::uint16_t n = static_cast<std::uint16_t>(p_values.size());
    std::vector<std::uint8_t> bytes;
    bytes.reserve(2u + n);
    bytes.push_back(static_cast<std::uint8_t>(n & 0xFFu));
    bytes.push_back(static_cast<std::uint8_t>((n >> 8) & 0xFFu));

    for (double v : p_values) {
        if (!std::isfinite(v)) {
            throw std::invalid_argument("p_values must contain only finite numbers for .P8 encoding");
        }
        long q = std::lround(clamp01(v) * 255.0);
        q = std::clamp(q, 0L, 255L);
        bytes.push_back(static_cast<std::uint8_t>(q));
    }

    return bytes;
}

std::vector<double> zoe_decode_p8(const std::vector<std::uint8_t>& bytes) {
    if (bytes.size() < 2u) {
        throw std::invalid_argument(".P8 buffer too short (< 2 bytes)");
    }
    const std::uint16_t n = static_cast<std::uint16_t>(bytes[0]) |
                            (static_cast<std::uint16_t>(bytes[1]) << 8);
    if (n == 0u) {
        throw std::invalid_argument(".P8 header declares N == 0");
    }
    if (bytes.size() != 2u + static_cast<std::size_t>(n)) {
        throw std::invalid_argument(".P8 buffer length does not match header count N");
    }

    std::vector<double> values;
    values.reserve(n);
    for (std::size_t i = 0; i < n; ++i) {
        values.push_back(static_cast<double>(bytes[2u + i]) / 255.0);
    }
    return values;
}

void zoe_write_p8(const std::string& path, const std::vector<double>& p_values) {
    const std::vector<std::uint8_t> bytes = zoe_encode_p8(p_values);
    std::filesystem::path fs_path(path);
    std::filesystem::path parent = fs_path.parent_path();
    if (!parent.empty()) {
        std::error_code ec;
        std::filesystem::create_directories(parent, ec);
        if (ec) {
            throw std::runtime_error("Failed to create parent directory for .P8 output: " + ec.message());
        }
    }

    std::ofstream out(fs_path, std::ios::binary | std::ios::trunc);
    if (!out.is_open()) {
        throw std::runtime_error("Failed to open .P8 output file for writing: " + path);
    }
    out.write(reinterpret_cast<const char*>(bytes.data()),
              static_cast<std::streamsize>(bytes.size()));
    if (!out.good()) {
        throw std::runtime_error("Failed while writing .P8 output file: " + path);
    }
    out.flush();
    if (!out.good()) {
        throw std::runtime_error("Failed to flush .P8 output file: " + path);
    }
}

std::vector<double> zoe_read_p8(const std::string& path) {
    std::ifstream in(path, std::ios::binary | std::ios::ate);
    if (!in.is_open()) {
        throw std::runtime_error("Failed to open .P8 input file: " + path);
    }
    std::streamsize size = in.tellg();
    if (size < 0) {
        throw std::runtime_error("Failed to determine .P8 file size: " + path);
    }
    in.seekg(0, std::ios::beg);

    std::vector<std::uint8_t> bytes(static_cast<std::size_t>(size));
    if (size > 0) {
        in.read(reinterpret_cast<char*>(bytes.data()), size);
        if (!in.good()) {
            throw std::runtime_error("Failed while reading .P8 file: " + path);
        }
    }
    return zoe_decode_p8(bytes);
}

std::string zoe_result_to_json(const KernelResult& res,
                               const std::string& source_label) {
    std::ostringstream oss;
    oss << std::setprecision(12);
    oss << "{\n";
    oss << "  \"source\": \"" << json_escape(source_label) << "\",\n";
    oss << "  \"n\": " << res.n << ",\n";
    oss << "  \"mean_p\": " << res.mean_p << ",\n";
    oss << "  \"k_uniform\": " << res.k_uniform << ",\n";
    oss << "  \"a_safe\": " << res.a_safe << ",\n";
    oss << "  \"a_good\": " << res.a_good << ",\n";
    oss << "  \"a_very_good\": " << res.a_very_good << ",\n";
    oss << "  \"taus\": [";
    for (std::size_t i = 0; i < res.taus.size(); ++i) {
        if (i > 0) oss << ", ";
        oss << res.taus[i];
    }
    oss << "],\n";
    oss << "  \"a_tau\": [";
    for (std::size_t i = 0; i < res.a_tau.size(); ++i) {
        if (i > 0) oss << ", ";
        oss << res.a_tau[i];
    }
    oss << "],\n";
    oss << "  \"advisory_only\": true,\n";
    oss << "  \"clinical_action_authorized\": false,\n";
    oss << "  \"cure_claim\": false,\n";
    oss << "  \"wet_lab_validation_required\": true,\n";
    oss << "  \"sentience_claimed\": false,\n";
    oss << "  \"zoe_clone_claimed\": false,\n";
    oss << "  \"l5_agi_qualified\": false,\n";
    oss << "  \"narrative\": \"" << json_escape(build_narrative(res)) << "\"\n";
    oss << "}";
    return oss.str();
}

} // namespace zoe
