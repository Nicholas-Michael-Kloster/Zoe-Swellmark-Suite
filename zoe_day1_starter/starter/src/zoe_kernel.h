#ifndef ZOE_KERNEL_H
#define ZOE_KERNEL_H

#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace zoe {

struct KernelResult {
    std::size_t n = 0;
    double mean_p = 0.0;
    double k_uniform = 0.0;
    std::vector<double> taus;
    std::vector<double> a_tau;
    double a_safe = 0.0;       // A[0.50] evaluated directly on p_values
    double a_good = 0.0;       // A[0.70] evaluated directly on p_values
    double a_very_good = 0.0;  // A[0.85] evaluated directly on p_values
};

std::vector<double> default_taus(); // 21 points: i / 20.0 for i = 0..20
KernelResult zoe_autonomy_kernel(const std::vector<double>& p_values,
                                 const std::vector<double>& taus = default_taus());

std::vector<std::uint8_t> zoe_encode_p8(const std::vector<double>& p_values);
std::vector<double> zoe_decode_p8(const std::vector<std::uint8_t>& bytes);

void zoe_write_p8(const std::string& path, const std::vector<double>& p_values);
std::vector<double> zoe_read_p8(const std::string& path);

std::string zoe_result_to_json(const KernelResult& res,
                               const std::string& source_label = "canonical");

} // namespace zoe

#endif // ZOE_KERNEL_H
