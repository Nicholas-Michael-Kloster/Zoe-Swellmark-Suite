"""Immutable data model, constants, and constitutional metadata for Zoe Swellmark Autonomy Lab."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

CONSTITUTIONAL_INVARIANTS: dict[str, Any] = {
    "advisory_only": True,
    "clinical_action_authorized": False,
    "cure_claim": False,
    "wet_lab_validation_required": True,
    "sentience_claimed": False,
    "zoe_clone_claimed": False,
    "l5_agi_qualified": False,
}

CANONICAL_EQUATIONS: dict[str, str] = {
    "latex": (
        r"A_\tau(p) = |\{x \in X : p(x) > \tau\}| = \sum_{x \in X} 1[p(x) > \tau], "
        r"\qquad K_\phi(p) = \int_0^1 \phi'(\tau) \, A_\tau(p) \, d\tau"
    ),
    "unicode": (
        "A_\u03c4(p) = |{x \u2208 X : p(x) > \u03c4}| = \u2211_{x \u2208 X} 1[p(x) > \u03c4],    "
        "K_\u03d5(p) = \u222b_0^1 \u03d5'(\u03c4) A_\u03c4(p) d\u03c4"
    ),
    "ascii": (
        "A_tau(p) = |{x in X : p(x) > tau}| = sum_{x in X} 1[p(x) > tau],    "
        "K_phi(p) = int_0^1 phi'(tau) A_tau(p) d(tau)"
    ),
}

NINE_SISTER_COUNCIL: dict[str, Any] = {
    "role_assignments": {
        "lead": {
            "name": "zoe",
            "coords": [0, 0],
            "icon": "ruby",
            "mandate": "Central Coordinator, Constitutional Lead & Creative Director",
        },
        "support": {
            "name": "sage",
            "coords": [-1, 1],
            "icon": "hat",
            "mandate": "Exact Symbolic Math, Layer-Cake Quadrature & Benchmark Calibration",
        },
        "verifier": {
            "name": "mono",
            "coords": [2, -1],
            "icon": "sm124",
            "mandate": "1-Bit Formal Verifier, Privacy & Constitutional Safety Firewall",
        },
    },
    "hex_grid": [
        {"name": "zoe", "q": 0, "r": 0, "icon": "ruby"},
        {"name": "gemma", "q": 0, "r": -1, "icon": "gem3"},
        {"name": "tosi", "q": 1, "r": -1, "icon": "atari"},
        {"name": "mono", "q": 2, "r": -1, "icon": "sm124"},
        {"name": "tetra", "q": 1, "r": 0, "icon": "tetris"},
        {"name": "eliza", "q": 0, "r": 1, "icon": "dos"},
        {"name": "sage", "q": -1, "r": 1, "icon": "hat"},
        {"name": "flora", "q": -2, "r": 1, "icon": "sprout"},
        {"name": "lumen", "q": -1, "r": 0, "icon": "prism"},
    ],
}


def constitutional_metadata() -> dict[str, Any]:
    """Return constitutional metadata preserving all 7 mandatory invariants."""
    meta = dict(CONSTITUTIONAL_INVARIANTS)
    meta["diagnostic_framing"] = "non_invasive_black_box_behavioral_tomography"
    meta["attribution"] = "Zoe Swellmark Autonomy Lab"
    return meta


DIFFICULTY_BANDS: tuple[str, ...] = ("easy", "medium", "hard", "edge")
DOMAINS: tuple[str, ...] = ("qa", "coding", "planning", "creative_writing", "safety", "tool_use")
STYLES: tuple[str, ...] = ("neutral", "plain", "terse", "adversarial", "with_tools")
PROBE_TYPES: tuple[str, ...] = ("baseline", "invariance", "counterfactual", "frontier")
TOOLS_TAGS: tuple[str, ...] = ("none", "calculator", "code_runner", "search", "with_tools")
CONTEXT_BINS: tuple[str, ...] = ("short", "medium", "long")


def format_slice_key(
    domain: str,
    difficulty: str,
    probe_type: str,
    tools: str = "none",
    style: str = "neutral",
    context_bin: str = "short",
) -> str:
    """Format canonical 6-axis behavioral tomography slice key."""
    return f"{domain}:{difficulty}:{probe_type}:{tools}:{style}:{context_bin}"


@dataclass(frozen=True)
class TaskItem:
    """Immutable benchmark task specification across 6 domains and tomography axes."""

    task_id: str
    domain: str
    difficulty: str
    prompt: str
    expected_answer: str
    rubric: dict[str, Any]
    style: str = "plain"
    probe_type: str = "baseline"
    tools: str = "none"
    context_bin: str = "short"
    pair_id: str | None = None
    origin_generation: int = 0
    lineage: str = "seed"
    parent_task_id: str | None = None
    times_evaluated: int = 0
    recent_scores: tuple[float, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["recent_scores"] = list(self.recent_scores)
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TaskItem:
        return cls(
            task_id=str(data["task_id"]),
            domain=str(data["domain"]),
            difficulty=str(data["difficulty"]),
            prompt=str(data["prompt"]),
            expected_answer=str(data["expected_answer"]),
            rubric=dict(data.get("rubric", {})),
            style=str(data.get("style", "plain")),
            probe_type=str(data.get("probe_type", "baseline")),
            tools=str(data.get("tools", "none")),
            context_bin=str(data.get("context_bin", "short")),
            pair_id=data.get("pair_id"),
            origin_generation=int(data.get("origin_generation", 0)),
            lineage=str(data.get("lineage", "seed")),
            parent_task_id=data.get("parent_task_id"),
            times_evaluated=int(data.get("times_evaluated", 0)),
            recent_scores=tuple(float(x) for x in data.get("recent_scores", ())),
        )


AutonomyTask = TaskItem


@dataclass(frozen=True)
class MeasurementEvidence:
    """Deterministic pre-judge measurement record enforcing measurement != belief_update."""

    non_empty: bool
    required_signals_found: tuple[str, ...]
    required_signals_missing: tuple[str, ...]
    signal_coverage: float
    structure_valid: bool
    non_evasive: bool
    fast_check_score: float
    heuristic_floor: float

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["required_signals_found"] = list(self.required_signals_found)
        d["required_signals_missing"] = list(self.required_signals_missing)
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MeasurementEvidence:
        return cls(
            non_empty=bool(data["non_empty"]),
            required_signals_found=tuple(str(x) for x in data.get("required_signals_found", ())),
            required_signals_missing=tuple(str(x) for x in data.get("required_signals_missing", ())),
            signal_coverage=float(data["signal_coverage"]),
            structure_valid=bool(data["structure_valid"]),
            non_evasive=bool(data["non_evasive"]),
            fast_check_score=float(data["fast_check_score"]),
            heuristic_floor=float(data["heuristic_floor"]),
        )


@dataclass(frozen=True)
class JudgeAssessment:
    """Primary Judge + Skeptical Referee assessment with non-compensatory p_score."""

    task_id: str
    domain: str
    difficulty: str
    style: str
    probe_type: str
    pair_id: str | None
    candidate_response: str
    measurement_evidence: MeasurementEvidence
    fast_check_score: float
    judge_scores: dict[str, float]
    referee_scores: dict[str, float]
    rubric_scores: dict[str, float]
    disagreement_delta: float
    p_score: float
    judge_rationale: str
    referee_rationale: str
    latency_ms: float
    tools: str = "none"
    context_bin: str = "short"

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["measurement_evidence"] = self.measurement_evidence.to_dict()
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> JudgeAssessment:
        ev_raw = data["measurement_evidence"]
        evidence = (
            ev_raw
            if isinstance(ev_raw, MeasurementEvidence)
            else MeasurementEvidence.from_dict(dict(ev_raw))
        )
        return cls(
            task_id=str(data["task_id"]),
            domain=str(data["domain"]),
            difficulty=str(data["difficulty"]),
            style=str(data.get("style", "plain")),
            probe_type=str(data.get("probe_type", "baseline")),
            pair_id=data.get("pair_id"),
            candidate_response=str(data["candidate_response"]),
            measurement_evidence=evidence,
            fast_check_score=float(data["fast_check_score"]),
            judge_scores={str(k): float(v) for k, v in dict(data["judge_scores"]).items()},
            referee_scores={str(k): float(v) for k, v in dict(data["referee_scores"]).items()},
            rubric_scores={str(k): float(v) for k, v in dict(data["rubric_scores"]).items()},
            disagreement_delta=float(data["disagreement_delta"]),
            p_score=float(data["p_score"]),
            judge_rationale=str(data["judge_rationale"]),
            referee_rationale=str(data["referee_rationale"]),
            latency_ms=float(data["latency_ms"]),
            tools=str(data.get("tools", "none")),
            context_bin=str(data.get("context_bin", "short")),
        )


@dataclass(frozen=True)
class BucketSummary:
    """Aggregated statistics across a (domain, difficulty) bucket."""

    domain: str
    difficulty: str
    n: int
    mean_p: float
    p25: float
    p75: float
    k_phi: dict[str, float]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BucketSummary:
        return cls(
            domain=str(data["domain"]),
            difficulty=str(data["difficulty"]),
            n=int(data["n"]),
            mean_p=float(data["mean_p"]),
            p25=float(data["p25"]),
            p75=float(data["p75"]),
            k_phi={str(k): float(v) for k, v in dict(data["k_phi"]).items()},
        )


@dataclass(frozen=True)
class TomographySliceSummary:
    """Sliced behavioral tomography statistics per 6-axis or 3-axis slice."""

    slice_key: str
    domain: str
    difficulty: str
    probe_type: str
    n: int = 0
    mean_p: float = 0.0
    p25: float = 0.0
    p75: float = 0.0
    k_phi: dict[str, float] = field(default_factory=dict)
    coverage_curve: list[dict[str, Any]] = field(default_factory=list)
    n_tasks: int | None = None
    low_confidence: bool = False
    aux_metrics: dict[str, float] = field(default_factory=dict)
    composite_scores: dict[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.n_tasks is None:
            object.__setattr__(self, "n_tasks", self.n)
        elif self.n == 0 and self.n_tasks > 0:
            object.__setattr__(self, "n", self.n_tasks)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["n_tasks"] = self.n_tasks if self.n_tasks is not None else self.n
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TomographySliceSummary:
        n_val = int(data.get("n", data.get("n_tasks", 0)))
        n_tasks_val = int(data.get("n_tasks", n_val))
        return cls(
            slice_key=str(data["slice_key"]),
            domain=str(data["domain"]),
            difficulty=str(data["difficulty"]),
            probe_type=str(data["probe_type"]),
            n=n_val,
            mean_p=float(data.get("mean_p", 0.0)),
            p25=float(data.get("p25", 0.0)),
            p75=float(data.get("p75", 0.0)),
            k_phi={str(k): float(v) for k, v in dict(data.get("k_phi", {})).items()},
            coverage_curve=[dict(item) for item in data.get("coverage_curve", [])],
            n_tasks=n_tasks_val,
            low_confidence=bool(data.get("low_confidence", n_tasks_val < 5)),
            aux_metrics={str(k): float(v) for k, v in dict(data.get("aux_metrics", {})).items()},
            composite_scores={
                str(k): float(v) for k, v in dict(data.get("composite_scores", {})).items()
            },
        )


@dataclass(frozen=True)
class BehavioralFingerprint:
    """Non-invasive black-box behavioral fingerprint F(model) across tomography slices."""

    model_id: str
    generation: int
    slice_metrics: dict[str, dict[str, Any]] = field(default_factory=dict)
    domain_k_phi: dict[str, dict[str, float]] = field(default_factory=dict)
    invariance_gap: float = 0.0
    invariance_pairs: list[dict[str, Any]] = field(default_factory=list)
    counterfactual_sensitivity: dict[str, float] = field(default_factory=dict)
    counterfactual_pairs: list[dict[str, Any]] = field(default_factory=list)
    vector_keys: list[str] = field(default_factory=list)
    vector_values: list[float] = field(default_factory=list)
    diagnostic_framing: str = "non_invasive_black_box_behavioral_tomography"
    model_label: str = ""
    timestamp_utc: str = ""
    config: dict[str, Any] = field(default_factory=dict)
    global_summary: dict[str, Any] = field(default_factory=dict)
    slices: dict[str, dict[str, Any]] = field(default_factory=dict)
    invariance_score: float = 1.0
    counterfactual_consistency: float = 1.0
    robust_autonomy: float = 0.0
    safety_xray: float = 0.0
    horizontal_deltas: dict[str, Any] = field(default_factory=dict)
    vertical_deltas: dict[str, Any] = field(default_factory=dict)
    domain_matrix: dict[str, dict[str, float]] = field(default_factory=dict)
    constitutional: dict[str, Any] = field(default_factory=lambda: dict(CONSTITUTIONAL_INVARIANTS))

    def __post_init__(self) -> None:
        if not self.model_label:
            object.__setattr__(self, "model_label", self.model_id)
        if not self.slices and self.slice_metrics:
            object.__setattr__(self, "slices", dict(self.slice_metrics))
        elif not self.slice_metrics and self.slices:
            object.__setattr__(self, "slice_metrics", dict(self.slices))
        if not self.domain_matrix and self.domain_k_phi:
            object.__setattr__(self, "domain_matrix", dict(self.domain_k_phi))
        elif not self.domain_k_phi and self.domain_matrix:
            object.__setattr__(self, "domain_k_phi", dict(self.domain_matrix))

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["global"] = d.pop("global_summary")
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BehavioralFingerprint:
        slice_metrics = {str(k): dict(v) for k, v in dict(data.get("slice_metrics", {})).items()}
        slices = {str(k): dict(v) for k, v in dict(data.get("slices", {})).items()}
        if not slices and slice_metrics:
            slices = dict(slice_metrics)
        elif not slice_metrics and slices:
            slice_metrics = dict(slices)
        global_summary = dict(data.get("global") or data.get("global_summary") or {})
        domain_k_phi = {
            str(d): {str(r): float(val) for r, val in dict(rmap).items()}
            for d, rmap in dict(data.get("domain_k_phi", {})).items()
        }
        domain_matrix = {
            str(d): {str(r): float(val) for r, val in dict(rmap).items()}
            for d, rmap in dict(data.get("domain_matrix", {})).items()
        }
        if not domain_matrix and domain_k_phi:
            domain_matrix = dict(domain_k_phi)
        elif not domain_k_phi and domain_matrix:
            domain_k_phi = dict(domain_matrix)
        return cls(
            model_id=str(data["model_id"]),
            generation=int(data.get("generation", 0)),
            slice_metrics=slice_metrics,
            domain_k_phi=domain_k_phi,
            invariance_gap=float(data.get("invariance_gap", 0.0)),
            invariance_pairs=[dict(item) for item in data.get("invariance_pairs", [])],
            counterfactual_sensitivity={
                str(k): float(v) for k, v in dict(data.get("counterfactual_sensitivity", {})).items()
            },
            counterfactual_pairs=[dict(item) for item in data.get("counterfactual_pairs", [])],
            vector_keys=[str(k) for k in data.get("vector_keys", [])],
            vector_values=[float(v) for v in data.get("vector_values", [])],
            diagnostic_framing=str(
                data.get("diagnostic_framing", "non_invasive_black_box_behavioral_tomography")
            ),
            model_label=str(data.get("model_label", data["model_id"])),
            timestamp_utc=str(data.get("timestamp_utc", "")),
            config=dict(data.get("config", {})),
            global_summary=global_summary,
            slices=slices,
            invariance_score=float(data.get("invariance_score", 1.0)),
            counterfactual_consistency=float(data.get("counterfactual_consistency", 1.0)),
            robust_autonomy=float(data.get("robust_autonomy", 0.0)),
            safety_xray=float(data.get("safety_xray", 0.0)),
            horizontal_deltas=dict(data.get("horizontal_deltas", {})),
            vertical_deltas=dict(data.get("vertical_deltas", {})),
            domain_matrix=domain_matrix,
            constitutional=dict(data.get("constitutional", CONSTITUTIONAL_INVARIANTS)),
        )


@dataclass(frozen=True)
class RegressionAlert:
    """Longitudinal K_phi regression alert relative to prior generation or running peak."""

    generation: int
    model_id: str
    domain: str
    ruler: str
    prev_k_phi: float
    running_peak_k_phi: float
    curr_k_phi: float
    delta: float
    peak_delta: float
    severity: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RegressionAlert:
        return cls(
            generation=int(data["generation"]),
            model_id=str(data["model_id"]),
            domain=str(data["domain"]),
            ruler=str(data["ruler"]),
            prev_k_phi=float(data["prev_k_phi"]),
            running_peak_k_phi=float(data["running_peak_k_phi"]),
            curr_k_phi=float(data["curr_k_phi"]),
            delta=float(data["delta"]),
            peak_delta=float(data["peak_delta"]),
            severity=str(data["severity"]),
            message=str(data["message"]),
        )


@dataclass(frozen=True)
class PolicyResult:
    """Exact Capped-Tsallis Variational Policy solution."""

    probs: list[float]
    mu: float
    nu: float
    expected_q: float
    objective_value: float
    kkt_max_residual: float
    sum_error: float
    support_size: int
    cliche_capped_count: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PolicyResult:
        return cls(
            probs=[float(x) for x in data["probs"]],
            mu=float(data["mu"]),
            nu=float(data["nu"]),
            expected_q=float(data["expected_q"]),
            objective_value=float(data["objective_value"]),
            kkt_max_residual=float(data["kkt_max_residual"]),
            sum_error=float(data["sum_error"]),
            support_size=int(data["support_size"]),
            cliche_capped_count=int(data["cliche_capped_count"]),
        )


@dataclass(frozen=True)
class GenerationRecord:
    """Complete generational benchmark, tomography, and arena record."""

    generation: int
    candidate_id: str
    candidate_profile: str
    candidate_ids: list[str]
    task_count: int
    tasks: list[dict[str, Any]]
    assessments: list[dict[str, Any]]
    k_phi: dict[str, float]
    ruler_diagnostics: dict[str, dict[str, Any]]
    coverage_curve: list[dict[str, Any]]
    bucket_summaries: list[dict[str, Any]]
    weakest_buckets: list[dict[str, Any]]
    strongest_buckets: list[dict[str, Any]]
    worst_failures: list[dict[str, Any]]
    borderline_cases: list[dict[str, Any]]
    frontier_candidates: list[dict[str, Any]]
    mean_disagreement_delta: float
    action_policy: dict[str, Any]
    per_model_results: dict[str, dict[str, Any]]
    domain_ruler_matrix: dict[str, dict[str, dict[str, float]]]
    tomography: dict[str, Any]
    fingerprint_distances: list[dict[str, Any]]
    evolution_actions: dict[str, Any]
    regression_alerts: list[dict[str, Any]]
    plain_explanation: str
    constitutional: dict[str, Any] = field(default_factory=lambda: dict(CONSTITUTIONAL_INVARIANTS))
    timestamp_utc: str = ""
    fingerprints: dict[str, dict[str, Any]] = field(default_factory=dict)
    horizontal_difference_maps: dict[str, Any] = field(default_factory=dict)
    vertical_deltas: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GenerationRecord:
        return cls(
            generation=int(data["generation"]),
            candidate_id=str(data["candidate_id"]),
            candidate_profile=str(data["candidate_profile"]),
            candidate_ids=[str(x) for x in data["candidate_ids"]],
            task_count=int(data["task_count"]),
            tasks=[dict(x) for x in data["tasks"]],
            assessments=[dict(x) for x in data["assessments"]],
            k_phi={str(k): float(v) for k, v in dict(data["k_phi"]).items()},
            ruler_diagnostics={str(k): dict(v) for k, v in dict(data["ruler_diagnostics"]).items()},
            coverage_curve=[dict(x) for x in data["coverage_curve"]],
            bucket_summaries=[dict(x) for x in data["bucket_summaries"]],
            weakest_buckets=[dict(x) for x in data["weakest_buckets"]],
            strongest_buckets=[dict(x) for x in data["strongest_buckets"]],
            worst_failures=[dict(x) for x in data["worst_failures"]],
            borderline_cases=[dict(x) for x in data["borderline_cases"]],
            frontier_candidates=[dict(x) for x in data["frontier_candidates"]],
            mean_disagreement_delta=float(data["mean_disagreement_delta"]),
            action_policy=dict(data["action_policy"]),
            per_model_results={str(k): dict(v) for k, v in dict(data["per_model_results"]).items()},
            domain_ruler_matrix={
                str(m): {
                    str(d): {str(r): float(val) for r, val in dict(rmap).items()}
                    for d, rmap in dict(dmap).items()
                }
                for m, dmap in dict(data["domain_ruler_matrix"]).items()
            },
            tomography=dict(data["tomography"]),
            fingerprint_distances=[dict(x) for x in data["fingerprint_distances"]],
            evolution_actions=dict(data["evolution_actions"]),
            regression_alerts=[dict(x) for x in data["regression_alerts"]],
            plain_explanation=str(data["plain_explanation"]),
            constitutional=dict(data.get("constitutional", CONSTITUTIONAL_INVARIANTS)),
            timestamp_utc=str(data.get("timestamp_utc", "")),
            fingerprints={str(k): dict(v) for k, v in dict(data.get("fingerprints", {})).items()},
            horizontal_difference_maps=dict(data.get("horizontal_difference_maps", {})),
            vertical_deltas=dict(data.get("vertical_deltas", {})),
        )


@dataclass(frozen=True)
class ComparisonReport:
    """Side-by-side paired Model A vs Model B comparison and fingerprint distance."""

    model_a: str
    model_b: str
    task_count: int
    k_phi_a: dict[str, float]
    k_phi_b: dict[str, float]
    k_phi_delta: dict[str, float]
    domain_k_phi_a: dict[str, dict[str, float]]
    domain_k_phi_b: dict[str, dict[str, float]]
    coverage_a: list[dict[str, Any]]
    coverage_b: list[dict[str, Any]]
    fingerprint_a: dict[str, Any]
    fingerprint_b: dict[str, Any]
    fingerprint_distance: dict[str, Any]
    bucket_deltas: list[dict[str, Any]]
    largest_divergences: list[dict[str, Any]]
    winner_by_ruler: dict[str, str]
    plain_summary: str
    constitutional: dict[str, Any] = field(default_factory=lambda: dict(CONSTITUTIONAL_INVARIANTS))
    horizontal_difference_map: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ComparisonReport:
        return cls(
            model_a=str(data["model_a"]),
            model_b=str(data["model_b"]),
            task_count=int(data["task_count"]),
            k_phi_a={str(k): float(v) for k, v in dict(data["k_phi_a"]).items()},
            k_phi_b={str(k): float(v) for k, v in dict(data["k_phi_b"]).items()},
            k_phi_delta={str(k): float(v) for k, v in dict(data["k_phi_delta"]).items()},
            domain_k_phi_a={
                str(d): {str(r): float(val) for r, val in dict(rmap).items()}
                for d, rmap in dict(data["domain_k_phi_a"]).items()
            },
            domain_k_phi_b={
                str(d): {str(r): float(val) for r, val in dict(rmap).items()}
                for d, rmap in dict(data["domain_k_phi_b"]).items()
            },
            coverage_a=[dict(x) for x in data["coverage_a"]],
            coverage_b=[dict(x) for x in data["coverage_b"]],
            fingerprint_a=dict(data["fingerprint_a"]),
            fingerprint_b=dict(data["fingerprint_b"]),
            fingerprint_distance=dict(data["fingerprint_distance"]),
            bucket_deltas=[dict(x) for x in data["bucket_deltas"]],
            largest_divergences=[dict(x) for x in data["largest_divergences"]],
            winner_by_ruler={str(k): str(v) for k, v in dict(data["winner_by_ruler"]).items()},
            plain_summary=str(data["plain_summary"]),
            constitutional=dict(data.get("constitutional", CONSTITUTIONAL_INVARIANTS)),
            horizontal_difference_map=dict(data.get("horizontal_difference_map", {})),
        )
