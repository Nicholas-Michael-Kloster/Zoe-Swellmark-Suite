#include <cassert>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <numeric>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#include "scoring/a_tau.h"
#include "scoring/ankle_gait.h"
#include "scoring/arm_reach.h"
#include "scoring/autonomy_score.h"
#include "scoring/functional_task.h"
#include "scoring/knee_gait.h"
#include "scoring/sit_to_stand.h"
#include "scoring/unassisted_gait.h"
#include "scoring/wc_drive.h"

namespace fs = std::filesystem;
using namespace zoe::am1;

namespace {

constexpr double kTol = 1e-12;

void expect_near(double actual, double expected, double tol, const char* label) {
    if (!std::isfinite(actual) || std::fabs(actual - expected) > tol) {
        std::cerr << "FAIL [" << label << "]: actual=" << actual
                  << " expected=" << expected
                  << " diff=" << std::fabs(actual - expected)
                  << " tol=" << tol << "\n";
        std::abort();
    }
}

void expect_true(bool cond, const char* label) {
    if (!cond) {
        std::cerr << "FAIL [" << label << "]\n";
        std::abort();
    }
}

struct GoldenRow {
    int cycle_idx{0};
    double t_start_s{0.0};
    double t_end_s{0.0};
    KneeCycleInput input;
};

std::vector<GoldenRow> load_golden_csv(const fs::path& csv_path,
                                       double hr_rest_bpm) {
    std::ifstream ifs(csv_path);
    expect_true(ifs.is_open(), "open golden_10_knee_cycles.csv");

    std::vector<GoldenRow> rows;
    std::string line;
    bool saw_header = false;
    while (std::getline(ifs, line)) {
        if (line.empty() || line[0] == '#') {
            continue;
        }
        if (!saw_header) {
            saw_header = true;
            continue;
        }
        std::stringstream ss(line);
        std::string cell;
        std::vector<std::string> cols;
        while (std::getline(ss, cell, ',')) {
            cols.push_back(cell);
        }
        expect_true(cols.size() == 12, "golden csv 12 columns");
        GoldenRow r;
        r.cycle_idx = std::stoi(cols[0]);
        r.t_start_s = std::stod(cols[1]);
        r.t_end_s = std::stod(cols[2]);
        r.input.rom_deg = std::stod(cols[3]);
        r.input.peak_flexion_deg = std::stod(cols[4]);
        r.input.assist_torque_nm = std::stod(cols[5]);
        r.input.stance_fraction = std::stod(cols[6]);
        r.input.jerk_norm = std::stod(cols[7]);
        r.input.pain_0_10 = std::stod(cols[8]);
        r.input.fatigue_0_10 = std::stod(cols[9]);
        r.input.hr_bpm = std::stod(cols[10]);
        r.input.hr_rest_bpm = hr_rest_bpm;
        r.input.instability_flag = (std::stoi(cols[11]) != 0);
        rows.push_back(r);
    }
    return rows;
}

std::string read_file_text(const fs::path& p) {
    std::ifstream ifs(p);
    expect_true(ifs.is_open(), "open json file");
    std::ostringstream oss;
    oss << ifs.rdbuf();
    return oss.str();
}

// Lightweight STL JSON value extractor for known keys in golden_10_knee_expected.json.
double json_find_number_after(const std::string& json,
                              const std::string& key,
                              size_t start_pos = 0) {
    const std::string needle = "\"" + key + "\"";
    const size_t kpos = json.find(needle, start_pos);
    expect_true(kpos != std::string::npos, key.c_str());
    const size_t colon = json.find(':', kpos + needle.size());
    expect_true(colon != std::string::npos, "json colon");
    size_t vpos = colon + 1;
    while (vpos < json.size() &&
           (json[vpos] == ' ' || json[vpos] == '\t' || json[vpos] == '\n' ||
            json[vpos] == '\r')) {
        ++vpos;
    }
    size_t end_pos = vpos;
    while (end_pos < json.size() &&
           (std::isdigit(static_cast<unsigned char>(json[end_pos])) ||
            json[end_pos] == '.' || json[end_pos] == '-' ||
            json[end_pos] == '+' || json[end_pos] == 'e' ||
            json[end_pos] == 'E')) {
        ++end_pos;
    }
    expect_true(end_pos > vpos, "json number");
    return std::stod(json.substr(vpos, end_pos - vpos));
}

bool json_find_bool(const std::string& json, const std::string& key) {
    const std::string needle = "\"" + key + "\"";
    const size_t kpos = json.find(needle);
    expect_true(kpos != std::string::npos, key.c_str());
    const size_t colon = json.find(':', kpos + needle.size());
    expect_true(colon != std::string::npos, "json bool colon");
    const size_t tpos = json.find("true", colon);
    const size_t fpos = json.find("false", colon);
    const size_t next_comma = json.find_first_of(",}", colon);
    if (tpos != std::string::npos && tpos < next_comma) {
        return true;
    }
    if (fpos != std::string::npos && fpos < next_comma) {
        return false;
    }
    expect_true(false, "valid json boolean");
    return false;
}

std::vector<double> json_find_number_array_after(const std::string& json,
                                                 const std::string& key,
                                                 size_t start_pos = 0) {
    const std::string needle = "\"" + key + "\"";
    const size_t kpos = json.find(needle, start_pos);
    expect_true(kpos != std::string::npos, key.c_str());
    const size_t lbr = json.find('[', kpos + needle.size());
    const size_t rbr = json.find(']', lbr);
    expect_true(lbr != std::string::npos && rbr != std::string::npos, "json array");
    std::vector<double> out;
    std::stringstream ss(json.substr(lbr + 1, rbr - lbr - 1));
    std::string item;
    while (std::getline(ss, item, ',')) {
        out.push_back(std::stod(item));
    }
    return out;
}

void test_clamp_and_weighted_score() {
    expect_near(clamp01(-0.5), 0.0, kTol, "clamp01 negative");
    expect_near(clamp01(0.0), 0.0, kTol, "clamp01 zero");
    expect_near(clamp01(0.42), 0.42, kTol, "clamp01 mid");
    expect_near(clamp01(1.0), 1.0, kTol, "clamp01 one");
    expect_near(clamp01(2.5), 1.0, kTol, "clamp01 above");
    expect_near(clamp01(std::numeric_limits<double>::quiet_NaN()), 0.0, kTol, "clamp01 NaN");
    expect_near(clamp01(std::numeric_limits<double>::infinity()), 0.0, kTol, "clamp01 +inf");
    expect_near(clamp01(-std::numeric_limits<double>::infinity()), 0.0, kTol, "clamp01 -inf");

    const auto s = make_weighted_score({1.5, -0.2, 0.5}, {0.5, 0.25, 0.25});
    expect_true(s.n_components == 3, "n_components == 3");
    expect_near(s.components[0], 1.0, kTol, "clamped c0");
    expect_near(s.components[1], 0.0, kTol, "clamped c1");
    expect_near(s.components[2], 0.5, kTol, "clamped c2");
    for (int i = 3; i < 8; ++i) {
        expect_near(s.components[static_cast<size_t>(i)], 0.0, kTol, "unused slot zero");
    }
    expect_near(s.value, 0.625, kTol, "weighted value");

    bool threw_size = false;
    try {
        (void)make_weighted_score({0.5, 0.5}, {1.0});
    } catch (const std::invalid_argument&) {
        threw_size = true;
    }
    expect_true(threw_size, "throws on size mismatch");

    bool threw_sum = false;
    try {
        (void)make_weighted_score({0.5, 0.5}, {0.4, 0.4});
    } catch (const std::invalid_argument&) {
        threw_sum = true;
    }
    expect_true(threw_sum, "throws on weight sum != 1.0");

    bool threw_neg = false;
    try {
        (void)make_weighted_score({0.5, 0.5}, {1.2, -0.2});
    } catch (const std::invalid_argument&) {
        threw_neg = true;
    }
    expect_true(threw_neg, "throws on negative weight");
}

void test_all_seven_weights_and_scorers() {
    auto sum5 = [](const std::array<double, 5>& w) {
        return std::accumulate(w.begin(), w.end(), 0.0);
    };

    expect_near(sum5(RAW_DRAFT_KNEE_GAIT_WEIGHTS), 0.90, kTol, "raw draft knee weights sum == 0.90");
    expect_near(sum5(KNEE_GAIT_WEIGHTS), 1.0, kTol, "KNEE_GAIT_WEIGHTS sum == 1.0");
    for (size_t i = 0; i < 5; ++i) {
        expect_near(KNEE_GAIT_WEIGHTS[i],
                    RAW_DRAFT_KNEE_GAIT_WEIGHTS[i] * (10.0 / 9.0),
                    kTol,
                    "knee weight 10/9 scaling");
    }

    expect_near(sum5(ANKLE_GAIT_WEIGHTS), 1.0, kTol, "ANKLE_GAIT_WEIGHTS sum == 1.0");
    expect_near(sum5(ARM_REACH_WEIGHTS), 1.0, kTol, "ARM_REACH_WEIGHTS sum == 1.0");
    expect_near(sum5(WC_DRIVE_WEIGHTS), 1.0, kTol, "WC_DRIVE_WEIGHTS sum == 1.0");
    expect_near(sum5(FUNCTIONAL_TASK_WEIGHTS), 1.0, kTol, "FUNCTIONAL_TASK_WEIGHTS sum == 1.0");
    expect_near(sum5(SIT_TO_STAND_WEIGHTS), 1.0, kTol, "SIT_TO_STAND_WEIGHTS sum == 1.0");
    expect_near(sum5(UNASSISTED_GAIT_WEIGHTS), 1.0, kTol, "UNASSISTED_GAIT_WEIGHTS sum == 1.0");

    // Ankle gait
    AnkleCycleInput ankle_perfect{25.0, 35.0, 0.0, 3.5, 1.0, 1.0, false};
    expect_near(score_ankle_gait(ankle_perfect).value, 1.0, kTol, "ankle perfect");
    AnkleCycleInput ankle_instab{25.0, 35.0, 0.0, 3.5, 1.0, 1.0, true};
    expect_near(score_ankle_gait(ankle_instab).components[4], 0.25, kTol, "ankle instability penalty");

    // Arm reach
    ArmReachEpisode arm_ideal{1, 1.8, true, 1.0, 0.0, 0.0, 0.0};
    expect_near(score_arm_reach(arm_ideal).value, 1.0, kTol, "arm ideal");
    ArmReachEpisode arm_miss{2, 2.5, false, 2.0, 0.5, 7.5, 0.2};
    const auto arm_miss_s = score_arm_reach(arm_miss);
    expect_near(arm_miss_s.components[0], 0.5, kTol, "arm c0");
    expect_near(arm_miss_s.components[1], 0.25, kTol, "arm c1 miss");
    expect_near(arm_miss_s.components[2], 0.5, kTol, "arm c2 path ratio");
    expect_near(arm_miss_s.components[3], 0.5, kTol, "arm c3 accuracy");
    expect_near(arm_miss_s.components[4], 0.8, kTol, "arm c4 jerk");

    // WC drive
    WcDriveInput wc_ideal{100.0, 100.0, 0, 0, 1.0, 1.0, 1.0};
    expect_near(score_wc_drive(wc_ideal).value, 1.0, kTol, "wc ideal");
    WcDriveInput wc_zero{0.0, 0.0, 2, 1, 0.8, 0.6, 0.8};
    expect_near(score_wc_drive(wc_zero).components[0], 0.0, kTol, "wc zero total distance");

    // Functional task
    FunctionalTaskInput ft_ideal{1.0, 0, 8.0, 10.0, 0, 0.0};
    expect_near(score_functional_task(ft_ideal).value, 1.0, kTol, "functional task ideal");
    FunctionalTaskInput ft_slow{0.8, 1, 20.0, 10.0, 1, 2.0};
    const auto ft_s = score_functional_task(ft_slow);
    expect_near(ft_s.components[0], 0.8, kTol, "ft c0");
    expect_near(ft_s.components[1], 0.8, kTol, "ft c1");
    expect_near(ft_s.components[2], 0.5, kTol, "ft c2 duration ratio");
    expect_near(ft_s.components[3], 2.0 / 3.0, kTol, "ft c3 safety");
    expect_near(ft_s.components[4], 0.8, kTol, "ft c4 pain");

    // Universal Dock: Sit-to-Stand and Unassisted Gait + TransferComparison
    SitToStandInput sts_in{0.9, 0.8, 90.0, 0.85, 1.0, 1.0};
    const auto sts_score = score_sit_to_stand(sts_in);
    expect_near(sts_score.components[4], 0.9, kTol, "sts c4");
    expect_near(sts_score.value,
                0.25 * 0.9 + 0.20 * 0.8 + 0.20 * 1.0 + 0.20 * 0.85 + 0.15 * 0.9,
                kTol,
                "sts value");

    UnassistedGaitInput ug_in{0.85, 0.80, 54.0, 0.75, 2.0, 2.0};
    const auto ug_score = score_unassisted_gait(ug_in);
    expect_near(ug_score.components[2], 0.9, kTol, "unassisted gait rom");

    AutonomyScore assisted;
    assisted.value = 0.80;
    AutonomyScore unassisted;
    unassisted.value = 0.60;
    const auto cmp = compute_transfer_comparison(assisted, unassisted);
    expect_near(cmp.transfer_delta, 0.20, kTol, "transfer_delta");
    expect_near(cmp.retention_ratio, 0.75, kTol, "retention_ratio");

    AutonomyScore zero_assisted;
    zero_assisted.value = 0.0;
    const auto cmp_zero = compute_transfer_comparison(zero_assisted, unassisted);
    expect_near(cmp_zero.retention_ratio, 0.0, kTol, "retention_ratio zero assisted");
}

void test_golden_10_dataset(const fs::path& data_dir) {
    const fs::path csv_path = data_dir / "golden_10_knee_cycles.csv";
    const fs::path json_path = data_dir / "golden_10_knee_expected.json";

    const std::string expected_json = read_file_text(json_path);

    // Verify constitutional invariants in golden expected JSON
    expect_true(json_find_bool(expected_json, "advisory_only") == true, "advisory_only true");
    expect_true(json_find_bool(expected_json, "clinical_action_authorized") == false,
                "clinical_action_authorized false");
    expect_true(json_find_bool(expected_json, "cure_claim") == false, "cure_claim false");
    expect_true(json_find_bool(expected_json, "wet_lab_validation_required") == true,
                "wet_lab_validation_required true");
    expect_true(json_find_bool(expected_json, "sentience_claimed") == false,
                "sentience_claimed false");
    expect_true(json_find_bool(expected_json, "zoe_clone_claimed") == false,
                "zoe_clone_claimed false");
    expect_true(json_find_bool(expected_json, "l5_agi_qualified") == false,
                "l5_agi_qualified false");

    const double hr_rest = json_find_number_after(expected_json, "hr_rest_bpm");
    const auto rows = load_golden_csv(csv_path, hr_rest);
    expect_true(rows.size() == 10, "10 golden cycles");

    std::vector<double> p_values;
    p_values.reserve(rows.size());

    size_t search_pos = expected_json.find("\"cycles\"");
    expect_true(search_pos != std::string::npos, "cycles array in expected json");

    for (size_t i = 0; i < rows.size(); ++i) {
        const auto score = score_knee_gait(rows[i].input);
        p_values.push_back(score.value);

        const size_t cycle_pos = expected_json.find("\"cycle_idx\"", search_pos);
        expect_true(cycle_pos != std::string::npos, "cycle_idx entry");
        const int exp_idx = static_cast<int>(
            json_find_number_after(expected_json, "cycle_idx", cycle_pos));
        expect_true(exp_idx == rows[i].cycle_idx, "cycle_idx matches");

        const double exp_p =
            json_find_number_after(expected_json, "p_value", cycle_pos);
        const auto exp_c =
            json_find_number_array_after(expected_json, "components", cycle_pos);
        expect_true(exp_c.size() == 5, "5 expected components");

        expect_near(score.value, exp_p, kTol, "golden p_value");
        for (size_t j = 0; j < 5; ++j) {
            expect_near(score.components[j], exp_c[j], kTol, "golden component");
        }
        search_pos = cycle_pos + 10;
    }

    const size_t agg_pos = expected_json.find("\"aggregates\"");
    expect_true(agg_pos != std::string::npos, "aggregates section");

    expect_true(a_tau_count(p_values, 0.50) ==
                    static_cast<int>(json_find_number_after(expected_json, "a_0_50_count", agg_pos)),
                "A_0.50 count == 9");
    expect_near(a_tau_fraction(p_values, 0.50),
                json_find_number_after(expected_json, "a_0_50_fraction", agg_pos),
                kTol,
                "A_0.50 fraction == 0.9");

    expect_true(a_tau_count(p_values, 0.70) ==
                    static_cast<int>(json_find_number_after(expected_json, "a_0_70_count", agg_pos)),
                "A_0.70 count == 8");
    expect_near(a_tau_fraction(p_values, 0.70),
                json_find_number_after(expected_json, "a_0_70_fraction", agg_pos),
                kTol,
                "A_0.70 fraction == 0.8");

    expect_true(a_tau_count(p_values, 0.85) ==
                    static_cast<int>(json_find_number_after(expected_json, "a_0_85_count", agg_pos)),
                "A_0.85 count == 4");
    expect_near(a_tau_fraction(p_values, 0.85),
                json_find_number_after(expected_json, "a_0_85_fraction", agg_pos),
                kTol,
                "A_0.85 fraction == 0.4");

    expect_near(compute_k_phi(p_values, KernelKind::Uniform),
                json_find_number_after(expected_json, "k_uniform", agg_pos),
                kTol,
                "K_uniform golden");
    expect_near(compute_k_phi(p_values, KernelKind::Early),
                json_find_number_after(expected_json, "k_early", agg_pos),
                kTol,
                "K_early golden");
    expect_near(compute_k_phi(p_values, KernelKind::Late),
                json_find_number_after(expected_json, "k_late", agg_pos),
                kTol,
                "K_late golden");
}

}  // namespace

int main(int argc, char** argv) {
    fs::path data_dir = (argc >= 2) ? fs::path(argv[1]) : fs::path("data");
    if (!fs::exists(data_dir / "golden_10_knee_cycles.csv")) {
        data_dir = fs::path("../data");
    }

    test_clamp_and_weighted_score();
    test_all_seven_weights_and_scorers();
    test_golden_10_dataset(data_dir);

    std::cout << "test_scoring: ALL PASSED (tolerance < 1e-12)\n";
    return 0;
}
