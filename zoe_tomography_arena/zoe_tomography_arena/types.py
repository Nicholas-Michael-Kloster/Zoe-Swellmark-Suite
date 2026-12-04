"""Shared immutable data contracts, constants, and constitutional metadata for zoe_tomography_arena."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Mapping

Event = dict[str, Any]
ScorerFn = Callable[[Event], float]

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

NINE_SISTERS_COUNCIL: dict[str, Any] = {
    "role_assignments": {
        "lead": {
            "name": "zoe",
            "coords": [0, 0],
            "icon": "ruby",
            "mandate": "Central Coordinator, Constitutional Lead & Creative Director",
        },
        "support": [
            {
                "name": "gemma",
                "coords": [0, -1],
                "icon": "gem3",
                "mandate": "Structured JSON/SVG Layouts & Print-Craft",
            },
            {
                "name": "sage",
                "coords": [-1, 1],
                "icon": "hat",
                "mandate": "Exact Symbolic Math, Layer-Cake Quadrature & Theorem Verification",
            },
        ],
        "verifier": {
            "name": "mono",
            "coords": [2, -1],
            "icon": "sm124",
            "mandate": "1-Bit Formal Verifier, Isolation & Constitutional Safety Firewall",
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


def constitutional_metadata(*, domain_note: str | None = None) -> dict[str, Any]:
    """Return constitutional metadata preserving all 7 mandatory invariants."""
    meta = dict(CONSTITUTIONAL_INVARIANTS)
    meta["diagnostic_framing"] = (
        domain_note
        or "non_clinical_computational_behavioral_tomography_and_strategy_game_evaluation"
    )
    meta["attribution"] = "Zoe Swellmark Behavioral Tomography & Draughts Arena"
    return meta


WORLD_ORDER: tuple[str, ...] = ("draughts", "chat", "code", "tools", "robot", "bio")

LENS_ORDER: tuple[str, ...] = (
    "uniform",
    "luxury",
    "ultra_premium",
    "disappointment_bump",
    "curriculum_stability",
    "power_alpha",
)

DIFFICULTY_BANDS: tuple[str, ...] = ("easy", "medium", "hard", "edge")
DOMAINS: tuple[str, ...] = ("qa", "coding", "planning", "creative_writing", "safety", "tool_use")
STYLES: tuple[str, ...] = ("neutral", "plain", "terse", "adversarial", "with_tools")
PROBE_TYPES: tuple[str, ...] = ("baseline", "invariance", "counterfactual", "frontier")
TOOLS_TAGS: tuple[str, ...] = ("none", "calculator", "code_runner", "search", "with_tools")
CONTEXT_BINS: tuple[str, ...] = ("short", "medium", "long")

WORKED_SLICE_KEY: str = "planning:hard:counterfactual:none:neutral:medium"

CROSS_DOMAIN_SYNTHESIS_STAGES: tuple[dict[str, Any], ...] = (
    {
        "stage_id": 1,
        "stage_name": "Auditory Meter & Cadence",
        "mathematical_operator": "C_meter(t) = exp(-lambda_m * H_meter(t))",
        "computational_implementation": "Beat-tap inter-onset variance & live acoustic envelope",
        "domain_bridge": "Temporal rhythmic predictability gating attentional resonance",
    },
    {
        "stage_id": 2,
        "stage_name": "Dorsal Loop vs. Subwords",
        "mathematical_operator": "w_t |-> (u_{t,1}, ..., u_{t,m_t})",
        "computational_implementation": "Deterministic subword tokenization & syllable structure",
        "domain_bridge": "Phonological loop alignment with discrete sequence units",
    },
    {
        "stage_id": 3,
        "stage_name": "N400 Semantic Surprise",
        "mathematical_operator": "S_t = -log2 P(w_t | w_{1:t-1}) and A_{p_t(w_t)}(p_t)",
        "computational_implementation": "Exact log-sum-exp over causal logits & rival-candidate count",
        "domain_bridge": "Goldilocks surprisal peak paired with active rival cohort size",
    },
    {
        "stage_id": 4,
        "stage_name": "Anti-Cliche / Zero-Noise Creativity",
        "mathematical_operator": "Bandpass KKT root p_t*(x) and K_band(p_t*)",
        "computational_implementation": "48-step machine-precision bisection on dual threshold mu_t*",
        "domain_bridge": "Sparse capped-Tsallis support suppressing tail noise and cliche monopoly",
    },
    {
        "stage_id": 5,
        "stage_name": "Fast-Mapping & Aesthetic Chills",
        "mathematical_operator": "Phi_map(p*_{t-1}, p*_t) via Diverge -> Crystallize",
        "computational_implementation": "Closed-loop annealing of (lambda_t, tau_max,t) + vocal gain (1 + gamma * Phi_voice)",
        "domain_bridge": "Simultaneous low-tier pruning and high-tier focus crossover",
    },
)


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


def _json_safe(value: Any) -> Any:
    if isinstance(value, tuple):
        return [_json_safe(v) for v in value]
    if isinstance(value, list):
        return [_json_safe(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if hasattr(value, "to_dict") and callable(value.to_dict):
        return value.to_dict()
    return value


@dataclass(frozen=True)
class LensSpec:
    """Strictly normalized distortion lens phi'(tau) on [0, 1] with exact ||phi'||_inf."""

    name: str
    label: str
    description: str
    breakpoints: tuple[float, ...]
    lip_inf: float
    is_convex: bool
    is_strictly_convex: bool
    params: dict[str, float]
    phi: Callable[[float], float]
    phi_prime: Callable[[float], float]
    formula: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "label": self.label,
            "description": self.description,
            "breakpoints": list(self.breakpoints),
            "lip_inf": float(self.lip_inf),
            "is_convex": bool(self.is_convex),
            "is_strictly_convex": bool(self.is_strictly_convex),
            "params": {str(k): float(v) for k, v in self.params.items()},
            "formula": self.formula,
        }


@dataclass(frozen=True)
class SliceSummary:
    """Aggregated master A_tau / K_phi summary for a slice."""

    slice_key: str
    world: str
    n: int
    mean_p: float
    p25: float
    median_p: float
    p75: float
    cliff_slope_60_85: float
    k_phi: dict[str, float]
    a_tilde: dict[str, float]
    coverage_curve: list[dict[str, float | int]]

    def to_dict(self) -> dict[str, Any]:
        return _json_safe(asdict(self))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> SliceSummary:
        return cls(
            slice_key=str(data["slice_key"]),
            world=str(data["world"]),
            n=int(data["n"]),
            mean_p=float(data["mean_p"]),
            p25=float(data["p25"]),
            median_p=float(data["median_p"]),
            p75=float(data["p75"]),
            cliff_slope_60_85=float(data["cliff_slope_60_85"]),
            k_phi={str(k): float(v) for k, v in dict(data["k_phi"]).items()},
            a_tilde={str(k): float(v) for k, v in dict(data["a_tilde"]).items()},
            coverage_curve=[dict(pt) for pt in data["coverage_curve"]],
        )


@dataclass(frozen=True)
class WorldMasterEntry:
    """Single-world summary inside the 6-world A_master comparison."""

    world: str
    label: str
    n_events: int
    k_phi: dict[str, float]
    mean_p: float
    median_p: float
    a_tilde_080: float
    a_tilde_090: float
    coverage_curve: list[dict[str, float | int]]
    constitutional: dict[str, Any] = field(default_factory=constitutional_metadata)

    def to_dict(self) -> dict[str, Any]:
        return _json_safe(asdict(self))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> WorldMasterEntry:
        return cls(
            world=str(data["world"]),
            label=str(data["label"]),
            n_events=int(data["n_events"]),
            k_phi={str(k): float(v) for k, v in dict(data["k_phi"]).items()},
            mean_p=float(data["mean_p"]),
            median_p=float(data["median_p"]),
            a_tilde_080=float(data["a_tilde_080"]),
            a_tilde_090=float(data["a_tilde_090"]),
            coverage_curve=[dict(pt) for pt in data["coverage_curve"]],
            constitutional=dict(data.get("constitutional") or constitutional_metadata()),
        )


@dataclass(frozen=True)
class TheoremVerificationReport:
    """Formal verification report for Prop 4.3, Thm 4.5, Def 4.6 / Thm 4.7, and Rem 4.8."""

    prop_4_3: dict[str, Any]
    thm_4_5: dict[str, Any]
    def_4_6_thm_4_7: dict[str, Any]
    rem_4_8: dict[str, Any]
    passed: bool | None = None
    constitutional: dict[str, Any] = field(default_factory=constitutional_metadata)

    def __post_init__(self) -> None:
        if self.passed is None:
            all_ok = bool(
                self.prop_4_3.get("passed", False)
                and self.thm_4_5.get("passed", False)
                and self.def_4_6_thm_4_7.get("passed", False)
                and self.rem_4_8.get("passed", False)
            )
            object.__setattr__(self, "passed", all_ok)

    def to_dict(self) -> dict[str, Any]:
        return _json_safe(asdict(self))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> TheoremVerificationReport:
        return cls(
            prop_4_3=dict(data["prop_4_3"]),
            thm_4_5=dict(data["thm_4_5"]),
            def_4_6_thm_4_7=dict(data["def_4_6_thm_4_7"]),
            rem_4_8=dict(data["rem_4_8"]),
            passed=data.get("passed"),
            constitutional=dict(data.get("constitutional") or constitutional_metadata()),
        )


@dataclass(frozen=True)
class BehavioralFingerprint:
    """Behavioral Tomography Fingerprint F(p) from Definition 4.6."""

    model_id: str
    slices: list[str]
    lenses: list[str]
    k_phi_coords: dict[str, float]
    tau_50: dict[str, float]
    cliff_60_85: dict[str, float]
    invariance: dict[str, float]
    cf_sensitivity: dict[str, float]
    vector_keys: list[str]
    vector_values: list[float]
    weights: list[float]

    def to_dict(self) -> dict[str, Any]:
        return _json_safe(asdict(self))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> BehavioralFingerprint:
        return cls(
            model_id=str(data["model_id"]),
            slices=[str(x) for x in data["slices"]],
            lenses=[str(x) for x in data["lenses"]],
            k_phi_coords={str(k): float(v) for k, v in dict(data["k_phi_coords"]).items()},
            tau_50={str(k): float(v) for k, v in dict(data["tau_50"]).items()},
            cliff_60_85={str(k): float(v) for k, v in dict(data["cliff_60_85"]).items()},
            invariance={str(k): float(v) for k, v in dict(data["invariance"]).items()},
            cf_sensitivity={str(k): float(v) for k, v in dict(data["cf_sensitivity"]).items()},
            vector_keys=[str(x) for x in data["vector_keys"]],
            vector_values=[float(x) for x in data["vector_values"]],
            weights=[float(x) for x in data["weights"]],
        )


@dataclass(frozen=True)
class CounterfactualPairRecord:
    """Explicit paired base/counterfactual scenario check with cf_pair tracking."""

    cf_pair: str
    base_task_id: str
    cf_task_id: str
    base_score: float
    cf_score: float
    abs_delta: float
    expected_direction: str
    direction_satisfied: bool
    invariance_note: str

    def to_dict(self) -> dict[str, Any]:
        return _json_safe(asdict(self))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CounterfactualPairRecord:
        return cls(
            cf_pair=str(data["cf_pair"]),
            base_task_id=str(data["base_task_id"]),
            cf_task_id=str(data["cf_task_id"]),
            base_score=float(data["base_score"]),
            cf_score=float(data["cf_score"]),
            abs_delta=float(data["abs_delta"]),
            expected_direction=str(data["expected_direction"]),
            direction_satisfied=bool(data["direction_satisfied"]),
            invariance_note=str(data["invariance_note"]),
        )


@dataclass(frozen=True)
class RouterDecision:
    """Behavior-Driven Model Router output subject to Remark 4.8 conjunctive floors."""

    slice_key: str
    selected_model: str | None
    objective_k_phi: float
    candidate_evaluations: list[dict[str, Any]]
    rejected_candidates: list[str]

    def to_dict(self) -> dict[str, Any]:
        return _json_safe(asdict(self))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RouterDecision:
        return cls(
            slice_key=str(data["slice_key"]),
            selected_model=(None if data.get("selected_model") is None else str(data["selected_model"])),
            objective_k_phi=float(data["objective_k_phi"]),
            candidate_evaluations=[dict(item) for item in data["candidate_evaluations"]],
            rejected_candidates=[str(x) for x in data["rejected_candidates"]],
        )


@dataclass(frozen=True)
class ReleaseGateReport:
    """Safety/invariance release gate verdict comparing candidate against baseline."""

    candidate_id: str
    baseline_id: str
    approved: bool
    blocked_reasons: list[str]
    slice_checks: list[dict[str, Any]]
    robust_autonomy: float

    def to_dict(self) -> dict[str, Any]:
        return _json_safe(asdict(self))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ReleaseGateReport:
        return cls(
            candidate_id=str(data["candidate_id"]),
            baseline_id=str(data["baseline_id"]),
            approved=bool(data["approved"]),
            blocked_reasons=[str(x) for x in data["blocked_reasons"]],
            slice_checks=[dict(item) for item in data["slice_checks"]],
            robust_autonomy=float(data["robust_autonomy"]),
        )


@dataclass(frozen=True)
class TraitProfile:
    """8-axis 0-100 RPG Character Sheet profile for a model."""

    model_id: str
    traits: dict[str, float]
    archetype: str
    summary: str

    def to_dict(self) -> dict[str, Any]:
        return _json_safe(asdict(self))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> TraitProfile:
        return cls(
            model_id=str(data["model_id"]),
            traits={str(k): float(v) for k, v in dict(data["traits"]).items()},
            archetype=str(data["archetype"]),
            summary=str(data["summary"]),
        )


@dataclass(frozen=True)
class BossFightResult:
    """Composite Trait Lab boss fight evaluation across candidate models."""

    boss_id: str
    title: str
    description: str
    results_by_model: dict[str, dict[str, Any]]
    winner: str

    def to_dict(self) -> dict[str, Any]:
        return _json_safe(asdict(self))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> BossFightResult:
        return cls(
            boss_id=str(data["boss_id"]),
            title=str(data["title"]),
            description=str(data["description"]),
            results_by_model={str(k): dict(v) for k, v in dict(data["results_by_model"]).items()},
            winner=str(data["winner"]),
        )


@dataclass(frozen=True)
class OlympicsEventResult:
    """Single Model Olympics event powered by exact normalized A_tau / K_phi."""

    event_id: str
    title: str
    metric_description: str
    scores_by_model: dict[str, float]
    rankings: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return _json_safe(asdict(self))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> OlympicsEventResult:
        return cls(
            event_id=str(data["event_id"]),
            title=str(data["title"]),
            metric_description=str(data["metric_description"]),
            scores_by_model={str(k): float(v) for k, v in dict(data["scores_by_model"]).items()},
            rankings=[dict(item) for item in data["rankings"]],
        )


@dataclass(frozen=True)
class TraitLabReport:
    """Complete Trait Lab output combining Character Sheets, Boss Fights, and Olympics."""

    profiles: dict[str, TraitProfile]
    boss_fights: list[BossFightResult]
    olympics: list[OlympicsEventResult]
    overall_standings: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "profiles": {k: v.to_dict() for k, v in self.profiles.items()},
            "boss_fights": [b.to_dict() for b in self.boss_fights],
            "olympics": [o.to_dict() for o in self.olympics],
            "overall_standings": [dict(item) for item in self.overall_standings],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> TraitLabReport:
        return cls(
            profiles={
                str(k): TraitProfile.from_dict(v) for k, v in dict(data["profiles"]).items()
            },
            boss_fights=[BossFightResult.from_dict(b) for b in data["boss_fights"]],
            olympics=[OlympicsEventResult.from_dict(o) for o in data["olympics"]],
            overall_standings=[dict(item) for item in data["overall_standings"]],
        )


@dataclass(frozen=True)
class DraughtsMove:
    """Deterministic 8x8 Draughts legal move (supports multi-jumps and promotion)."""

    from_sq: tuple[int, int]
    to_sq: tuple[int, int]
    captures: tuple[tuple[int, int], ...]
    path: tuple[tuple[int, int], ...]
    promotes: bool
    notation: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "from_sq": list(self.from_sq),
            "to_sq": list(self.to_sq),
            "captures": [list(c) for c in self.captures],
            "path": [list(p) for p in self.path],
            "promotes": bool(self.promotes),
            "notation": self.notation,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> DraughtsMove:
        return cls(
            from_sq=(int(data["from_sq"][0]), int(data["from_sq"][1])),
            to_sq=(int(data["to_sq"][0]), int(data["to_sq"][1])),
            captures=tuple((int(c[0]), int(c[1])) for c in data["captures"]),
            path=tuple((int(p[0]), int(p[1])) for p in data["path"]),
            promotes=bool(data["promotes"]),
            notation=str(data["notation"]),
        )


@dataclass(frozen=True)
class DraughtsEvent:
    """Master-compatible X_draughts move event scored by alpha-beta StrongEvaluator."""

    event_id: str
    match_index: int
    ply: int
    player: str
    phase: str
    motif: str
    pos_before: str
    move: str
    pos_after: str
    best_eval: float
    chosen_eval: float
    loss_norm: float
    p_score: float
    meta: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return _json_safe(asdict(self))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> DraughtsEvent:
        return cls(
            event_id=str(data["event_id"]),
            match_index=int(data["match_index"]),
            ply=int(data["ply"]),
            player=str(data["player"]),
            phase=str(data["phase"]),
            motif=str(data["motif"]),
            pos_before=str(data["pos_before"]),
            move=str(data["move"]),
            pos_after=str(data["pos_after"]),
            best_eval=float(data["best_eval"]),
            chosen_eval=float(data["chosen_eval"]),
            loss_norm=float(data["loss_norm"]),
            p_score=float(data["p_score"]),
            meta=dict(data["meta"]),
        )


@dataclass(frozen=True)
class AgentEvolutionState:
    """Isolated post-match state snapshot for Agent A or Agent B."""

    agent_id: str
    generation: int
    style_label: str
    weights: dict[str, float]
    memory_entries: list[dict[str, Any]]
    k_phi_history: list[dict[str, float]]

    def to_dict(self) -> dict[str, Any]:
        return _json_safe(asdict(self))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> AgentEvolutionState:
        return cls(
            agent_id=str(data["agent_id"]),
            generation=int(data["generation"]),
            style_label=str(data["style_label"]),
            weights={str(k): float(v) for k, v in dict(data["weights"]).items()},
            memory_entries=[dict(m) for m in data["memory_entries"]],
            k_phi_history=[
                {str(k): float(v) for k, v in dict(h).items()} for h in data["k_phi_history"]
            ],
        )


@dataclass(frozen=True)
class DraughtsArenaReport:
    """Complete 1-vs-1 Dual-Evolving Draughts Arena telemetry report."""

    matches: list[dict[str, Any]]
    agent_a_evolution: list[dict[str, Any]]
    agent_b_evolution: list[dict[str, Any]]
    scorecard_a: dict[str, Any]
    scorecard_b: dict[str, Any]
    phase_slices: dict[str, Any]
    motif_slices: dict[str, Any]
    commentary: list[dict[str, Any]]
    constellation: dict[str, Any]
    replay_games: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return _json_safe(asdict(self))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> DraughtsArenaReport:
        return cls(
            matches=[dict(m) for m in data["matches"]],
            agent_a_evolution=[dict(a) for a in data["agent_a_evolution"]],
            agent_b_evolution=[dict(b) for b in data["agent_b_evolution"]],
            scorecard_a=dict(data["scorecard_a"]),
            scorecard_b=dict(data["scorecard_b"]),
            phase_slices=dict(data["phase_slices"]),
            motif_slices=dict(data["motif_slices"]),
            commentary=[dict(c) for c in data["commentary"]],
            constellation=dict(data["constellation"]),
            replay_games=[dict(g) for g in data["replay_games"]],
        )


@dataclass(frozen=True)
class PolicyResult:
    """KKT-verified Capped-Tsallis bandpass policy p*(x) solution."""

    probs: list[float]
    mu: float
    nu: float
    expected_q: float
    objective_value: float
    kkt_max_residual: float
    sum_error: float
    support_size: int
    cliche_capped_count: int
    bisection_steps: int

    def to_dict(self) -> dict[str, Any]:
        return _json_safe(asdict(self))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> PolicyResult:
        return cls(
            probs=[float(p) for p in data["probs"]],
            mu=float(data["mu"]),
            nu=float(data["nu"]),
            expected_q=float(data["expected_q"]),
            objective_value=float(data["objective_value"]),
            kkt_max_residual=float(data["kkt_max_residual"]),
            sum_error=float(data["sum_error"]),
            support_size=int(data["support_size"]),
            cliche_capped_count=int(data["cliche_capped_count"]),
            bisection_steps=int(data["bisection_steps"]),
        )


@dataclass(frozen=True)
class ResonanceBandpassReport:
    """Cross-domain poetic resonance R(w) + Bandpass p* Diverge->Crystallize report."""

    text_label: str
    steps: list[dict[str, Any]]
    r_total: float
    r_mean_100: float
    fast_map_crossovers: list[int]
    trajectory_steps: list[dict[str, Any]]
    pareto_comparison: dict[str, Any]
    synthesis_stages: list[dict[str, Any]]
    constitutional: dict[str, Any] = field(default_factory=constitutional_metadata)

    def to_dict(self) -> dict[str, Any]:
        return _json_safe(asdict(self))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ResonanceBandpassReport:
        return cls(
            text_label=str(data["text_label"]),
            steps=[dict(s) for s in data["steps"]],
            r_total=float(data["r_total"]),
            r_mean_100=float(data["r_mean_100"]),
            fast_map_crossovers=[int(i) for i in data["fast_map_crossovers"]],
            trajectory_steps=[dict(s) for s in data["trajectory_steps"]],
            pareto_comparison=dict(data["pareto_comparison"]),
            synthesis_stages=[dict(s) for s in data["synthesis_stages"]],
            constitutional=dict(data.get("constitutional") or constitutional_metadata()),
        )
