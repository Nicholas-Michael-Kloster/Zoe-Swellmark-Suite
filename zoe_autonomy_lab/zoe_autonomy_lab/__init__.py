"""Zoe Swellmark Autonomy Lab public package exports (with PEP 562 lazy re-exports)."""

from __future__ import annotations

import importlib
from typing import Any

from .math_engine import (
    CANONICAL_TAUS,
    accessible_volume,
    compare_exact_vs_grid,
    coverage_curve,
    gated_autonomy_score,
    integrate_grid_trapezoidal,
    integrate_layer_cake_piecewise,
    layer_cake_functional,
    normalized_accessible_volume,
    solve_capped_tsallis,
    validate_scores,
    validate_tau,
)
from .rulers import CANONICAL_RULERS, RULER_ALIASES, Ruler, get_ruler, list_rulers
from .types import (
    CANONICAL_EQUATIONS,
    CONSTITUTIONAL_INVARIANTS,
    CONTEXT_BINS,
    DIFFICULTY_BANDS,
    DOMAINS,
    NINE_SISTER_COUNCIL,
    PROBE_TYPES,
    STYLES,
    TOOLS_TAGS,
    AutonomyTask,
    BehavioralFingerprint,
    BucketSummary,
    ComparisonReport,
    GenerationRecord,
    JudgeAssessment,
    MeasurementEvidence,
    PolicyResult,
    RegressionAlert,
    TaskItem,
    TomographySliceSummary,
    constitutional_metadata,
    format_slice_key,
)

__version__ = "0.1.0"

_LAZY_EXPORTS: dict[str, tuple[str, str]] = {
    "ModelBackend": (".backends", "ModelBackend"),
    "RoleBackends": (".backends", "RoleBackends"),
    "OfflineDeterministicBackend": (".backends", "OfflineDeterministicBackend"),
    "LocalCallableBackend": (".backends", "LocalCallableBackend"),
    "GeminiBackend": (".backends", "GeminiBackend"),
    "OpenAICompatibleBackend": (".backends", "OpenAICompatibleBackend"),
    "extract_json_payload": (".backends", "extract_json_payload"),
    "build_seed_pool": (".seed_pool", "build_seed_pool"),
    "ArchitectRole": (".pipeline", "ArchitectRole"),
    "ExaminerRole": (".pipeline", "ExaminerRole"),
    "CandidateRole": (".pipeline", "CandidateRole"),
    "JudgeRole": (".pipeline", "JudgeRole"),
    "RefereeRole": (".pipeline", "RefereeRole"),
    "AnalystRole": (".pipeline", "AnalystRole"),
    "evaluate_measurement_evidence": (".pipeline", "evaluate_measurement_evidence"),
    "safe_eval_python_predicate": (".pipeline", "safe_eval_python_predicate"),
    "compute_invariance_score": (".pipeline", "compute_invariance_score"),
    "compute_counterfactual_consistency": (".pipeline", "compute_counterfactual_consistency"),
    "evolve_task_pool": (".evolver", "evolve_task_pool"),
    "EvolvingAutonomyLab": (".lab", "EvolvingAutonomyLab"),
    "build_dashboard_data": (".dashboard", "build_dashboard_data"),
    "write_dashboard_and_port_bundle": (".dashboard", "write_dashboard_and_port_bundle"),
    "main": (".cli", "main"),
}

__all__ = [
    "__version__",
    "CONSTITUTIONAL_INVARIANTS",
    "constitutional_metadata",
    "NINE_SISTER_COUNCIL",
    "CANONICAL_EQUATIONS",
    "DOMAINS",
    "DIFFICULTY_BANDS",
    "STYLES",
    "PROBE_TYPES",
    "TOOLS_TAGS",
    "CONTEXT_BINS",
    "format_slice_key",
    "TaskItem",
    "AutonomyTask",
    "MeasurementEvidence",
    "JudgeAssessment",
    "BucketSummary",
    "TomographySliceSummary",
    "BehavioralFingerprint",
    "RegressionAlert",
    "GenerationRecord",
    "ComparisonReport",
    "PolicyResult",
    "CANONICAL_RULERS",
    "RULER_ALIASES",
    "Ruler",
    "get_ruler",
    "list_rulers",
    "CANONICAL_TAUS",
    "validate_scores",
    "validate_tau",
    "accessible_volume",
    "normalized_accessible_volume",
    "coverage_curve",
    "layer_cake_functional",
    "integrate_layer_cake_piecewise",
    "integrate_grid_trapezoidal",
    "compare_exact_vs_grid",
    "gated_autonomy_score",
    "solve_capped_tsallis",
    *_LAZY_EXPORTS.keys(),
]


def __getattr__(name: str) -> Any:
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod_name, attr_name = target
    module = importlib.import_module(mod_name, __name__)
    return getattr(module, attr_name)


def __dir__() -> list[str]:
    return sorted(set(globals().keys()) | set(__all__))
