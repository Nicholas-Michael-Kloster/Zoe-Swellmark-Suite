/*
 * Zoe Swellmark Universal Autonomy Kernel - C++17 Header Wrapper
 *
 * Wraps the C99 zero-heap core via extern "C".
 * Strictly non-clinical computational research framing:
 *   advisory_only = true, clinical_action_authorized = false,
 *   cure_claim = false, wet_lab_validation_required = true,
 *   sentience_claimed = false, zoe_clone_claimed = false,
 *   l5_agi_qualified = false
 */

#ifndef ZOE_KERNEL_CPP17_AUTONOMY_KERNEL_HPP
#define ZOE_KERNEL_CPP17_AUTONOMY_KERNEL_HPP

#include "autonomy_kernel.h"

#include <array>
#include <cstdint>
#include <cstdio>
#include <stdexcept>
#include <string>
#include <vector>

namespace zoe::kernel {

struct FloatResult {
    uint64_t n = 0;
    double mean_p = 0.0;
    std::vector<double> taus;
    std::vector<uint64_t> A_counts;
    std::vector<double> A_fractions;
    std::array<uint64_t, 21> grid_21_counts{};
    double K_uniform = 0.0;
    double K_trapezoid = 0.0;
};

struct P8Result {
    std::string header_type;
    uint64_t n = 0;
    uint64_t sum_p = 0;
    double mean_p = 0.0;
    std::vector<uint8_t> thresholds;
    std::vector<uint64_t> counts;
    std::vector<double> fractions;
    std::array<uint64_t, 11> grid_11_counts{};
    double K_uniform = 0.0;
    double K_trapezoid = 0.0;
};

struct LogRecord {
    std::string pat;
    std::string ses;
    std::string type;
    uint64_t n = 0;
    double m = 0.0;
    double g = 0.0;
    double vg = 0.0;
    double k = 0.0;
};

namespace detail {

inline void throw_on_err(int rc, const char *ctx) {
    if (rc != ZUK_OK) {
        throw std::invalid_argument(std::string(ctx) + ": error code " + std::to_string(rc));
    }
}

inline P8Result convert_p8(const zuk_p8_result_t &c_res) {
    P8Result out;
    out.header_type = zuk_header_type_name(c_res.header_type);
    out.n = c_res.n;
    out.sum_p = c_res.sum_p;
    out.mean_p = c_res.mean_p;
    out.thresholds.assign(c_res.thresholds, c_res.thresholds + c_res.n_thresholds);
    out.counts.assign(c_res.counts, c_res.counts + c_res.n_thresholds);
    out.fractions.assign(c_res.fractions, c_res.fractions + c_res.n_thresholds);
    for (size_t i = 0; i < 11u; ++i) {
        out.grid_11_counts[i] = c_res.grid_11_counts[i];
    }
    out.K_uniform = c_res.K_uniform;
    out.K_trapezoid = c_res.K_trapezoid;
    return out;
}

} // namespace detail

inline uint8_t quantize_u8(double p) {
    uint8_t out = 0;
    detail::throw_on_err(zuk_quantize_u8(p, &out), "quantize_u8");
    return out;
}

inline double parse_decimal_double(const std::string &token) {
    double val = 0.0;
    detail::throw_on_err(
        zuk_parse_decimal_double(token.data(), token.size(), &val),
        "parse_decimal_double"
    );
    return val;
}

inline void validate_log_id(const std::string &id) {
    detail::throw_on_err(zuk_validate_log_id(id.c_str()), "validate_log_id");
}

inline FloatResult autonomy_kernel(
    const std::vector<double> &p_values,
    const std::vector<double> &taus = {0.5, 0.7, 0.85}
) {
    if (taus.empty()) {
        throw std::invalid_argument("autonomy_kernel: taus must not be empty");
    }
    zuk_float_result_t c_res;
    const double *p_ptr = p_values.empty() ? nullptr : p_values.data();
    int rc = zuk_autonomy_kernel(
        p_ptr,
        p_values.size(),
        taus.data(),
        taus.size(),
        &c_res
    );
    detail::throw_on_err(rc, "autonomy_kernel");

    FloatResult out;
    out.n = c_res.n;
    out.mean_p = c_res.mean_p;
    out.taus.assign(c_res.taus, c_res.taus + c_res.n_taus);
    out.A_counts.assign(c_res.A_counts, c_res.A_counts + c_res.n_taus);
    out.A_fractions.assign(c_res.A_fractions, c_res.A_fractions + c_res.n_taus);
    for (size_t i = 0; i < 21u; ++i) {
        out.grid_21_counts[i] = c_res.grid_21_counts[i];
    }
    out.K_uniform = c_res.K_uniform;
    out.K_trapezoid = c_res.K_trapezoid;
    return out;
}

inline P8Result eval_p8(
    const std::vector<uint8_t> &buf,
    const std::vector<uint8_t> &thresholds = {128u, 179u, 217u}
) {
    if (thresholds.empty()) {
        throw std::invalid_argument("eval_p8: thresholds must not be empty");
    }
    zuk_p8_result_t c_res;
    const uint8_t *b_ptr = buf.empty() ? nullptr : buf.data();
    int rc = zuk_eval_p8(
        b_ptr,
        buf.size(),
        thresholds.data(),
        thresholds.size(),
        &c_res
    );
    detail::throw_on_err(rc, "eval_p8");
    return detail::convert_p8(c_res);
}

inline P8Result eval_p8_file(
    const std::string &path,
    const std::vector<uint8_t> &thresholds = {128u, 179u, 217u}
) {
    if (thresholds.empty()) {
        throw std::invalid_argument("eval_p8_file: thresholds must not be empty");
    }
    std::FILE *fp = std::fopen(path.c_str(), "rb");
    if (fp == nullptr) {
        throw std::runtime_error("eval_p8_file: failed to open file");
    }

    zuk_p8_stream_t stream;
    int rc = zuk_p8_stream_init(&stream, thresholds.data(), thresholds.size());
    if (rc != ZUK_OK) {
        std::fclose(fp);
        detail::throw_on_err(rc, "eval_p8_file");
    }

    std::array<uint8_t, 4096> buf{};
    std::size_t nr = 0;
    while ((nr = std::fread(buf.data(), 1u, buf.size(), fp)) > 0u) {
        rc = zuk_p8_stream_update(&stream, buf.data(), nr);
        if (rc != ZUK_OK) {
            std::fclose(fp);
            detail::throw_on_err(rc, "eval_p8_file");
        }
    }
    if (std::ferror(fp)) {
        std::fclose(fp);
        throw std::runtime_error("eval_p8_file: read error");
    }
    std::fclose(fp);

    zuk_p8_result_t c_res;
    rc = zuk_p8_stream_finish(&stream, &c_res);
    detail::throw_on_err(rc, "eval_p8_file");
    return detail::convert_p8(c_res);
}

inline LogRecord parse_log_line(const std::string &line) {
    if (line.find('\0') != std::string::npos) {
        throw std::invalid_argument("parse_log_line: embedded NUL byte");
    }
    zuk_log_record_t c_rec;
    int rc = zuk_parse_log_line(line.c_str(), &c_rec);
    detail::throw_on_err(rc, "parse_log_line");

    LogRecord out;
    out.pat = c_rec.pat;
    out.ses = c_rec.ses;
    out.type = c_rec.type;
    out.n = c_rec.n;
    out.m = c_rec.m;
    out.g = c_rec.g;
    out.vg = c_rec.vg;
    out.k = c_rec.k;
    return out;
}

inline std::string format_log_line(
    const std::string &pat,
    const std::string &ses,
    const std::string &type,
    const P8Result &res
) {
    if (res.thresholds.size() < 3u || res.thresholds.size() > ZUK_MAX_TAUS) {
        throw std::invalid_argument("format_log_line: invalid threshold count");
    }
    zuk_p8_result_t c_res{};
    c_res.header_type = (res.header_type == "P8AF") ? ZUK_HDR_P8AF : ZUK_HDR_COMPACT2;
    c_res.n = res.n;
    c_res.sum_p = res.sum_p;
    c_res.mean_p = res.mean_p;
    c_res.n_thresholds = res.thresholds.size();
    for (size_t i = 0; i < res.thresholds.size(); ++i) {
        c_res.thresholds[i] = res.thresholds[i];
        c_res.counts[i] = (i < res.counts.size()) ? res.counts[i] : 0u;
        c_res.fractions[i] = (i < res.fractions.size()) ? res.fractions[i] : 0.0;
    }
    for (size_t i = 0; i < 11u; ++i) {
        c_res.grid_11_counts[i] = res.grid_11_counts[i];
    }
    c_res.K_uniform = res.K_uniform;
    c_res.K_trapezoid = res.K_trapezoid;

    std::array<char, 512> line_buf{};
    int rc = zuk_format_log_line(
        pat.c_str(),
        ses.c_str(),
        type.c_str(),
        &c_res,
        line_buf.data(),
        line_buf.size()
    );
    detail::throw_on_err(rc, "format_log_line");
    return std::string(line_buf.data());
}

} // namespace zoe::kernel

#endif // ZOE_KERNEL_CPP17_AUTONOMY_KERNEL_HPP
