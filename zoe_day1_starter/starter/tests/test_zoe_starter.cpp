#include "zoe_kernel.h"

#include <cmath>
#include <cstdint>
#include <filesystem>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

bool approx_equal(double a, double b, double tol = 1e-12) {
    return std::fabs(a - b) < tol;
}

template <typename Fn>
bool expect_throws(Fn&& fn) {
    try {
        fn();
    } catch (const std::invalid_argument&) {
        return true;
    } catch (const std::runtime_error&) {
        return true;
    } catch (...) {
        return false;
    }
    return false;
}

} // namespace

int main() {
    const std::vector<double> canonical = {
        0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75
    };

    // 1. Canonical float vector checks
    {
        const zoe::KernelResult res = zoe::zoe_autonomy_kernel(canonical);
        if (res.n != 10 ||
            !approx_equal(res.mean_p, 0.56) ||
            !approx_equal(res.a_safe, 0.6) ||
            !approx_equal(res.a_good, 0.3) ||
            !approx_equal(res.a_very_good, 0.1) ||
            !approx_equal(res.k_uniform, 0.535)) {
            std::cerr << "FAIL: canonical float kernel mismatch\n";
            return 1;
        }
    }

    // 2. Custom taus grid omitting 0.50/0.70/0.85 still computes exact zone coverages
    {
        const std::vector<double> custom_taus = {0.0, 0.25, 0.60, 1.0};
        const zoe::KernelResult res = zoe::zoe_autonomy_kernel(canonical, custom_taus);
        if (!approx_equal(res.a_safe, 0.6) ||
            !approx_equal(res.a_good, 0.3) ||
            !approx_equal(res.a_very_good, 0.1)) {
            std::cerr << "FAIL: custom taus zone coverage mismatch\n";
            return 1;
        }
    }

    // 3. Exact 12-byte canonical .P8 encoding
    const std::vector<std::uint8_t> expected_bytes = {
        0x0A, 0x00, 0x33, 0x66, 0x80, 0xA6, 0xB3, 0xCC, 0xE6, 0x1A, 0x99, 0xBF
    };
    {
        const std::vector<std::uint8_t> actual = zoe::zoe_encode_p8(canonical);
        if (actual != expected_bytes) {
            std::cerr << "FAIL: canonical .P8 byte encoding mismatch\n";
            return 1;
        }
    }

    // 4. Write + Read roundtrip & .P8-decoded kernel verification
    {
        const std::filesystem::path temp_p8 =
            std::filesystem::temp_directory_path() / "zoe_starter_unit_test.p8";
        zoe::zoe_write_p8(temp_p8.string(), canonical);
        const std::vector<double> decoded = zoe::zoe_read_p8(temp_p8.string());
        std::error_code ec;
        std::filesystem::remove(temp_p8, ec);

        if (decoded.size() != 10) {
            std::cerr << "FAIL: decoded .P8 size != 10\n";
            return 1;
        }
        for (std::size_t i = 0; i < decoded.size(); ++i) {
            if (std::fabs(decoded[i] - canonical[i]) > (0.5 / 255.0 + 1e-9)) {
                std::cerr << "FAIL: quantization error bound exceeded at index " << i << "\n";
                return 1;
            }
        }
        const zoe::KernelResult p8_res = zoe::zoe_autonomy_kernel(decoded);
        if (!approx_equal(p8_res.a_safe, 0.7) ||
            !approx_equal(p8_res.a_good, 0.4) ||
            !approx_equal(p8_res.a_very_good, 0.1) ||
            !approx_equal(p8_res.k_uniform, 0.56)) {
            std::cerr << "FAIL: .P8-decoded kernel metrics mismatch\n";
            return 1;
        }
    }

    // 5. Validation & error handling checks
    {
        const std::vector<double> empty_vec;
        const std::vector<double> nan_vec = {0.5, std::numeric_limits<double>::quiet_NaN()};
        const std::vector<double> inf_vec = {0.5, std::numeric_limits<double>::infinity()};
        const std::vector<std::uint8_t> zero_p8 = {0x00, 0x00};
        const std::vector<std::uint8_t> trunc_p8 = {0x03, 0x00, 0x80};

        if (!expect_throws([&]() { (void)zoe::zoe_autonomy_kernel(empty_vec); }) ||
            !expect_throws([&]() { (void)zoe::zoe_autonomy_kernel(nan_vec); }) ||
            !expect_throws([&]() { (void)zoe::zoe_autonomy_kernel(inf_vec); }) ||
            !expect_throws([&]() { (void)zoe::zoe_encode_p8(empty_vec); }) ||
            !expect_throws([&]() { (void)zoe::zoe_encode_p8(nan_vec); }) ||
            !expect_throws([&]() { (void)zoe::zoe_decode_p8(zero_p8); }) ||
            !expect_throws([&]() { (void)zoe::zoe_decode_p8(trunc_p8); })) {
            std::cerr << "FAIL: invalid input validation did not throw expected exception\n";
            return 1;
        }
    }

    std::cout << "ALL ZOE STARTER UNIT TESTS PASSED\n";
    return 0;
}
