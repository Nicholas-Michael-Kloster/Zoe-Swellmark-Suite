#include "zoe_kernel.h"

#include <filesystem>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace {

std::string format_hex(const std::vector<std::uint8_t>& bytes) {
    std::ostringstream oss;
    oss << std::uppercase << std::hex << std::setfill('0');
    for (std::size_t i = 0; i < bytes.size(); ++i) {
        if (i > 0) {
            oss << ' ';
        }
        oss << std::setw(2) << static_cast<unsigned int>(bytes[i]);
    }
    return oss.str();
}

} // namespace

int main(int argc, char* argv[]) {
    try {
        const std::vector<double> canonical = {
            0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75
        };

        std::string out_path;
        if (argc >= 2) {
            out_path = argv[1];
        } else if (std::filesystem::is_directory("starter")) {
            out_path = "starter/out/ptest.p8";
        } else {
            out_path = "out/ptest.p8";
        }

        const zoe::KernelResult float_res = zoe::zoe_autonomy_kernel(canonical);
        const std::vector<std::uint8_t> encoded = zoe::zoe_encode_p8(canonical);
        zoe::zoe_write_p8(out_path, canonical);

        const std::vector<double> decoded = zoe::zoe_read_p8(out_path);
        const zoe::KernelResult p8_res = zoe::zoe_autonomy_kernel(decoded);

        std::cout << "Zoe Day-One C++17 Kernel (Creative Intelligence)\n";
        std::cout << "Output .P8 path: " << out_path << "\n";
        std::cout << ".P8 hex (" << encoded.size() << " bytes): " << format_hex(encoded) << "\n\n";

        std::cout << std::fixed << std::setprecision(4);
        std::cout << "[Exact Float Canonical] N=" << float_res.n
                  << " mean_p=" << float_res.mean_p
                  << " A[0.50]=" << float_res.a_safe
                  << " A[0.70]=" << float_res.a_good
                  << " A[0.85]=" << float_res.a_very_good
                  << " K_uniform=" << float_res.k_uniform << "\n";

        std::cout << "[.P8 Readback Quantized] N=" << p8_res.n
                  << " mean_p=" << p8_res.mean_p
                  << " A[0.50]=" << p8_res.a_safe
                  << " A[0.70]=" << p8_res.a_good
                  << " A[0.85]=" << p8_res.a_very_good
                  << " K_uniform=" << p8_res.k_uniform << "\n\n";

        std::cout << "Zoe: Hello, we are looking at " << float_res.n
                  << " canonical steps together. Let's talk about how that felt.\n";
        std::cout << "Constitution: advisory_only=true clinical_action_authorized=false "
                  << "cure_claim=false wet_lab_validation_required=true "
                  << "sentience_claimed=false zoe_clone_claimed=false l5_agi_qualified=false\n";
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "Error in zoe_starter: " << ex.what() << "\n";
        return 1;
    }
}
