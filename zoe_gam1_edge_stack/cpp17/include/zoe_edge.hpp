#ifndef ZOE_SWELLMARK_GAM1_EDGE_HPP
#define ZOE_SWELLMARK_GAM1_EDGE_HPP

#include <array>
#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace zoe_edge {

// Constitutional & Governance Invariants (Zoe Swellmark GAM-1 Edge Stack)
inline constexpr bool kAdvisoryOnly = true;
inline constexpr bool kClinicalActionAuthorized = false;
inline constexpr bool kCureClaim = false;
inline constexpr bool kWetLabValidationRequired = true;
inline constexpr bool kSentienceClaimed = false;
inline constexpr bool kZoeCloneClaimed = false;
inline constexpr bool kL5AgiQualified = false;
inline constexpr bool kActuatorCommandIssued = false;

inline constexpr std::size_t kMaxRingWindow = 20;
inline constexpr std::size_t kMaxIdLength = 32;
inline constexpr uint8_t kPbinVersion = 0x01;

enum class PType : uint8_t {
  KneeGait = 0,
  AnkleGait = 1,
  ArmReach = 2,
  WcDrive = 3,
  TaskWalkCarryPlace = 4
};

enum class RehabPhase : uint8_t {
  Unknown = 0,
  Early = 1,
  Middle = 2,
  Late = 3
};

enum class AdvisoryLevel : uint8_t {
  Green = 0,
  Yellow = 1,
  Red = 2
};

struct KneeGaitEpisode {
  double stance_stability = 0.0;
  double swing_flexion_score = 0.0;
  double user_torque_share = 0.0;
  double m_star = 0.50;
  double symmetry = 0.0;
  double comfort = 0.0;
  double max_assist_torque = 0.0;
  double pain = 0.0;
  bool stumble_event = false;
  bool overload_event = false;
  bool valid_sensors = true;
  RehabPhase rehab_phase = RehabPhase::Early;
};

struct AnkleGaitEpisode {
  double toe_clearance_score = 0.0;
  double pushoff_timing_score = 0.0;
  double user_torque_share = 0.0;
  double m_star = 0.50;
  double joint_load_norm = 0.0;
  double comfort = 0.0;
  double pain = 0.0;
  bool drop_foot_catch = false;
  bool overload_event = false;
  bool valid_sensors = true;
  RehabPhase rehab_phase = RehabPhase::Early;
};

struct ArmReachEpisode {
  bool task_success = false;
  double endpoint_error_cm = 0.0;
  double smoothness = 0.0;
  double user_force_share = 0.0;
  double m_star = 0.50;
  double compensation = 0.0;
  double max_assist_torque = 0.0;
  double comfort = 0.0;
  double pain = 0.0;
  bool safety_gate_enabled = true;
  bool abort_event = false;
  bool valid_sensors = true;
  RehabPhase rehab_phase = RehabPhase::Early;
};

struct WheelchairEpisode {
  double distance_m = 0.0;
  double duration_s = 0.0;
  int32_t n_stops = 0;
  int32_t n_jerky_events = 0;
  int32_t collisions = 0;
  int32_t near_collisions = 0;
  int32_t therapist_interventions = 0;
  int32_t avoidance_triggers = 0;
  bool task_success = false;
  double path_deviation_m = 0.0;
  double comfort = 0.0;
  double anxiety = 0.0;
  double fatigue = 0.0;
  bool valid_sensors = true;
  RehabPhase rehab_phase = RehabPhase::Early;
};

struct CoupledAdlInput {
  double p_knee = 0.0;
  bool valid_knee = true;
  double p_ankle = 0.0;
  bool valid_ankle = true;
  double p_arm = 0.0;
  bool valid_arm = true;
  double lambda = 0.45;
  bool valid_sensors = true;
};

struct ScoreResult {
  bool valid = false;
  double p = 0.0;
  double linear_p = 0.0;
  double gate = 0.0;
  bool instability_event = false;
  std::string status = "data incomplete";
  bool advisory_only = kAdvisoryOnly;
  bool clinical_action_authorized = kClinicalActionAuthorized;
  bool actuator_command_issued = kActuatorCommandIssued;
};

struct WcScoreResult {
  bool valid = false;
  double p = 0.0;
  double linear_p = 0.0;
  double safety_score = 0.0;
  double gate = 0.0;
  bool instability_event = false;
  std::string status = "data incomplete";
  bool advisory_only = kAdvisoryOnly;
  bool clinical_action_authorized = kClinicalActionAuthorized;
  bool actuator_command_issued = kActuatorCommandIssued;
};

struct CoupledScoreResult {
  bool valid = false;
  double p = 0.0;
  uint8_t weakest_limb = 0;  // 0=knee, 1=ankle, 2=arm
  bool instability_event = false;
  std::string status = "data incomplete";
  bool advisory_only = kAdvisoryOnly;
  bool clinical_action_authorized = kClinicalActionAuthorized;
  bool actuator_command_issued = kActuatorCommandIssued;
};

struct SliceItem {
  double p = 0.0;
  bool valid = true;
};

struct SliceSummary {
  std::size_t n_total = 0;
  std::size_t n_valid = 0;
  std::size_t incomplete_count = 0;
  double valid_coverage = 0.0;
  double mean_p = 0.0;
  double k_phi = 0.0;
  double a50 = 0.0;
  double a70 = 0.0;
  double a85 = 0.0;
  bool data_incomplete = true;
  std::string status = "data incomplete";
  bool advisory_only = kAdvisoryOnly;
  bool clinical_action_authorized = kClinicalActionAuthorized;
  bool actuator_command_issued = kActuatorCommandIssued;
};

struct RingBufferState {
  PType modality = PType::KneeGait;
  std::size_t window_size = 20;
  std::size_t count = 0;
  std::size_t incomplete_count = 0;
  bool warmed_up = false;
  bool last_incomplete = false;
  bool latest_instability = false;
  std::size_t instability_last_10 = 0;
  double a50_w = 0.0;
  double a70_w = 0.0;
  double a85_w = 0.0;
  AdvisoryLevel safety = AdvisoryLevel::Green;
  AdvisoryLevel quality = AdvisoryLevel::Green;
  AdvisoryLevel progression = AdvisoryLevel::Green;
  bool advisory_only = kAdvisoryOnly;
  bool clinical_action_authorized = kClinicalActionAuthorized;
  bool actuator_command_issued = kActuatorCommandIssued;
};

class SlidingRingBuffer {
 public:
  explicit SlidingRingBuffer(PType modality = PType::KneeGait);

  void reset(PType modality);
  void push(double p, bool instability_event, bool valid_sensors);
  RingBufferState state() const;

 private:
  PType modality_ = PType::KneeGait;
  std::size_t window_size_ = 20;
  std::size_t head_idx_ = 0;
  std::size_t count_ = 0;
  std::size_t incomplete_count_ = 0;
  bool last_incomplete_ = false;
  bool latest_instability_ = false;
  std::array<double, kMaxRingWindow> p_slots_{};
  std::array<bool, kMaxRingWindow> instab_slots_{};
};

struct SessionSummary {
  PType p_type = PType::KneeGait;
  RehabPhase rehab_phase = RehabPhase::Unknown;
  uint32_t n_valid = 0;
  uint32_t n_total = 0;
  uint32_t incomplete_count = 0;
  double a50 = 0.0;
  double a70 = 0.0;
  double a85 = 0.0;
  double k_phi = 0.0;
  double mean_pain = 0.0;
  uint32_t aborts = 0;
  uint32_t instability_count = 0;
};

struct RuleEngineResult {
  bool s1 = false;
  bool s2 = false;
  bool q1 = false;
  bool q2 = false;
  bool p1 = false;
  bool p2 = false;
  bool p3 = false;
  bool conjunctive_gate_passed = false;
  bool advisory_only = kAdvisoryOnly;
  bool clinical_action_authorized = kClinicalActionAuthorized;
  bool actuator_command_issued = kActuatorCommandIssued;
  bool cure_claim = kCureClaim;
  bool wet_lab_validation_required = kWetLabValidationRequired;
  bool sentience_claimed = kSentienceClaimed;
  bool zoe_clone_claimed = kZoeCloneClaimed;
  bool l5_agi_qualified = kL5AgiQualified;
};

struct PData {
  PType p_type = PType::ArmReach;
  RehabPhase rehab_phase = RehabPhase::Unknown;
  std::string patient_id;
  std::string session_id;
  std::vector<double> p_values;
};

// Utility math helpers
double clamp01(double x);
double clamp_range(double x, double lo, double hi);
std::size_t window_size_for_modality(PType modality);

// Modality scorers (5 domains)
ScoreResult score_knee(const KneeGaitEpisode& ep);
ScoreResult score_ankle(const AnkleGaitEpisode& ep);
ScoreResult score_arm(const ArmReachEpisode& ep);
WcScoreResult score_wc(const WheelchairEpisode& ep);
CoupledScoreResult score_coupled(const CoupledAdlInput& in);

// Normalized Swellmark kernels: phi(0)=0, phi(1)=1
double kernel_phi(RehabPhase phase, bool uniform, double tau);
double kernel_phi_prime(RehabPhase phase, bool uniform, double tau);

// Slice summary (A_tau and K_phi) with fail-safe exclusion
SliceSummary summarize_slice(const std::vector<SliceItem>& items,
                             RehabPhase phase,
                             bool uniform);

// Longitudinal S1-P3 Rule Engine + Conjunctive Advancement Gate
RuleEngineResult evaluate_rules(PType modality,
                                const std::vector<SessionSummary>& sessions,
                                uint32_t days_without_major_instability);

// Enum string conversions
const char* p_type_to_string(PType p_type);
bool parse_p_type(const std::string& s, PType& out);
const char* rehab_phase_to_string(RehabPhase phase);
bool parse_rehab_phase(const std::string& s, RehabPhase& out);

// Binary .PBIN v1 (APBF) serialization
bool serialize_pbin(const PData& data, std::vector<uint8_t>& out_bytes, std::string& err);
bool deserialize_pbin(const std::vector<uint8_t>& bytes, PData& out_data, std::string& err);
bool write_pbin_file(const std::string& path, const PData& data, std::string& err);
bool read_pbin_file(const std::string& path, PData& out_data, std::string& err);

// Text .P (# AUTONOMY_P_LOG v1) serialization
bool serialize_p_text(const PData& data, std::string& out_text, std::string& err);
bool deserialize_p_text(const std::string& text, PData& out_data, std::string& err);
bool write_p_file(const std::string& path, const PData& data, std::string& err);
bool read_p_file(const std::string& path, PData& out_data, std::string& err);

}  // namespace zoe_edge

#endif  // ZOE_SWELLMARK_GAM1_EDGE_HPP
