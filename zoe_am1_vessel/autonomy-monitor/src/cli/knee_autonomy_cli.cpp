#include <filesystem>
#include <iostream>
#include <stdexcept>
#include <string>

#include "io/p_text_io.h"
#include "io/summary_io.h"

namespace fs = std::filesystem;

namespace {

void print_usage() {
    std::cout
        << "Zoe Swellmark AM-1 Autonomy Monitor CLI (advisory_only=True)\n"
        << "Usage:\n"
        << "  knee_autonomy analyze --input <csv_path> --output-dir <dir>\n"
        << "                        [--subject <SUBJ>] [--session <SESSION>] [--window <W>]\n";
}

}  // namespace

int main(int argc, char** argv) {
    if (argc < 2) {
        print_usage();
        return 1;
    }

    const std::string subcmd = argv[1];
    if (subcmd == "--help" || subcmd == "-h") {
        print_usage();
        return 0;
    }
    if (subcmd != "analyze") {
        std::cerr << "Unknown subcommand: " << subcmd << "\n";
        print_usage();
        return 1;
    }

    std::string input_path;
    std::string output_dir;
    std::string subject_override;
    std::string session_override;
    size_t window_size = 10;

    for (int i = 2; i < argc; ++i) {
        const std::string arg = argv[i];
        auto require_value = [&](const char* flag) -> std::string {
            if (i + 1 >= argc) {
                throw std::invalid_argument(
                    std::string("Missing value for ") + flag);
            }
            return argv[++i];
        };

        try {
            if (arg == "--input") {
                input_path = require_value("--input");
            } else if (arg == "--output-dir") {
                output_dir = require_value("--output-dir");
            } else if (arg == "--subject") {
                subject_override = require_value("--subject");
            } else if (arg == "--session") {
                session_override = require_value("--session");
            } else if (arg == "--window") {
                const long w = std::stol(require_value("--window"));
                if (w <= 0) {
                    throw std::invalid_argument("--window must be positive");
                }
                window_size = static_cast<size_t>(w);
            } else if (arg == "--help" || arg == "-h") {
                print_usage();
                return 0;
            } else {
                std::cerr << "Unknown option: " << arg << "\n";
                print_usage();
                return 1;
            }
        } catch (const std::exception& ex) {
            std::cerr << "Argument error: " << ex.what() << "\n";
            return 1;
        }
    }

    if (input_path.empty() || output_dir.empty()) {
        std::cerr << "Error: --input and --output-dir are required.\n";
        print_usage();
        return 1;
    }

    try {
        const auto csv_file = zoe::am1::read_knee_cycles_csv(input_path);
        const std::string subject =
            subject_override.empty() ? csv_file.subject : subject_override;
        const std::string session =
            session_override.empty() ? csv_file.session : session_override;

        const auto results =
            zoe::am1::evaluate_knee_cycles(csv_file.rows, window_size);
        const auto summary =
            zoe::am1::compute_session_summary(subject, session, results);

        const fs::path out_dir(output_dir);
        fs::create_directories(out_dir);

        const std::string prefix = subject + "_" + session + "_KNEE_";
        const fs::path p_log_path = out_dir / (prefix + "GAIT.p");
        const fs::path txt_path = out_dir / (prefix + "SUMMARY.txt");
        const fs::path json_path = out_dir / (prefix + "SUMMARY.json");

        zoe::am1::write_p_log(p_log_path.string(), subject, session, results);
        zoe::am1::write_summary_txt(txt_path.string(), summary);
        zoe::am1::write_summary_json(json_path.string(), summary, results);

        std::cout << "AM-1 Advisory Analysis Complete (advisory_only=True)\n"
                  << "  subject=" << subject << " session=" << session
                  << " n_cycles=" << summary.n_cycles
                  << " mean_p=" << summary.mean_p
                  << " a_05=" << summary.a_05_session
                  << " a_07=" << summary.a_07_session
                  << " k_uniform=" << summary.k_uniform
                  << " alerts=" << summary.instability_alerts << "\n"
                  << "  wrote: " << p_log_path.string() << "\n"
                  << "  wrote: " << txt_path.string() << "\n"
                  << "  wrote: " << json_path.string() << "\n";
    } catch (const std::exception& ex) {
        std::cerr << "Analysis failed: " << ex.what() << "\n";
        return 1;
    }

    return 0;
}
