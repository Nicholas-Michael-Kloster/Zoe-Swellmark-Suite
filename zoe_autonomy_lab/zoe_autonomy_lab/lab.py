"""EvolvingAutonomyLab orchestrator, Multi-Backend Arena, comparison, and JSON persistence."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any, Mapping, Sequence

from .backends import ModelBackend, RoleBackends
from .evolver import evolve_task_pool
from .pipeline import (
    AnalystRole,
    ArchitectRole,
    CandidateRole,
    ExaminerRole,
    JudgeRole,
    RefereeRole,
    assess_candidate_task,
)
from .rulers import CANONICAL_RULERS
from .seed_pool import build_seed_pool
from .types import (
    ComparisonReport,
    GenerationRecord,
    JudgeAssessment,
    TaskItem,
    constitutional_metadata,
    format_slice_key,
)


def _safe_filename_label(label: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "_", str(label)).strip("_")
    return cleaned or "model"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class EvolvingAutonomyLab:
    """Multi-generation capability benchmark, Multi-Backend Arena, and Behavioral Tomography orchestrator."""

    def __init__(
        self,
        *,
        backends: RoleBackends | None = None,
        candidates: Mapping[str, ModelBackend] | None = None,
        candidate_profile: str = "balanced",
        output_dir: str | Path | None = None,
        seed: int = 42,
        continuity_ratio: float = 0.30,
        target_pool_size: int = 36,
        regression_threshold: float = 0.04,
        use_bandpass_sampling: bool = True,
        bandpass_tau_max: float = 0.40,
        min_slice_n: int = 3,
        lambda_inv: float = 10.0,
    ) -> None:
        self.seed = int(seed)
        self.candidate_profile = str(candidate_profile)
        self.output_dir = Path(output_dir) if output_dir is not None else None
        self.continuity_ratio = float(continuity_ratio)
        self.target_pool_size = int(target_pool_size)
        self.regression_threshold = float(regression_threshold)
        self.use_bandpass_sampling = bool(use_bandpass_sampling)
        self.bandpass_tau_max = float(bandpass_tau_max)
        self.min_slice_n = int(min_slice_n)
        self.lambda_inv = float(lambda_inv)

        self.backends = (backends or RoleBackends()).resolve(
            candidate_profile=self.candidate_profile,
            seed=self.seed,
        )
        assert self.backends.architect is not None
        assert self.backends.examiner is not None
        assert self.backends.candidate is not None
        assert self.backends.judge is not None
        assert self.backends.referee is not None

        self.architect = ArchitectRole(self.backends.architect)
        self.examiner = ExaminerRole(self.backends.examiner)
        self.judge = JudgeRole(self.backends.judge)
        self.referee = RefereeRole(self.backends.referee)
        self.analyst = AnalystRole(
            min_slice_n=self.min_slice_n,
            lambda_inv=self.lambda_inv,
            regression_threshold=self.regression_threshold,
            seed=self.seed,
        )

        if candidates is not None:
            if not candidates:
                raise ValueError("candidates mapping must be non-empty when provided")
            self.candidate_map: dict[str, ModelBackend] = dict(candidates)
        else:
            self.candidate_map = {self.candidate_profile: self.backends.candidate}
        self.primary_candidate_id: str = next(iter(self.candidate_map))

        self._prev_domain_k_phi: dict[str, dict[str, dict[str, float]]] = {}
        self._peak_domain_k_phi: dict[str, dict[str, dict[str, float]]] = {}
        self._prev_fingerprint: dict[str, Any] = {}
        self._current_tasks: list[TaskItem] | None = None

    def _reset_state(self) -> None:
        self._prev_domain_k_phi.clear()
        self._peak_domain_k_phi.clear()
        self._prev_fingerprint.clear()
        self._current_tasks = None

    def _initial_pool(self) -> list[TaskItem]:
        base = build_seed_pool(seed=self.seed, tasks_per_domain=4, include_tomography_pairs=True)
        if len(base) == self.target_pool_size:
            return base
        if len(base) > self.target_pool_size:
            return base[: self.target_pool_size]
        # Pad deterministically if target_pool_size > 36
        out = list(base)
        idx = 0
        domains = ("qa", "coding", "planning", "creative_writing", "safety", "tool_use")
        diffs = ("easy", "medium", "hard", "edge")
        while len(out) < self.target_pool_size:
            out.append(
                self.examiner.generate_task(
                    domain=domains[idx % len(domains)],
                    difficulty=diffs[idx % len(diffs)],
                    generation=0,
                    lineage="seed",
                    probe_type="baseline",
                    index=idx,
                    seed=self.seed,
                )
            )
            idx += 1
        return out

    def _evaluate_model_on_tasks(
        self,
        backend: ModelBackend,
        tasks: Sequence[TaskItem],
        *,
        generation: int,
    ) -> list[JudgeAssessment]:
        cand_role = CandidateRole(backend)
        assessments: list[JudgeAssessment] = []
        for task in tasks:
            resp, latency_ms = cand_role.answer(task, generation=generation)
            assessment = assess_candidate_task(
                task=task,
                candidate_response=resp,
                latency_ms=latency_ms,
                judge=self.judge,
                referee=self.referee,
                generation=generation,
            )
            assessments.append(assessment)
        return assessments

    def _update_longitudinal_state(
        self,
        model_id: str,
        domain_k_phi: Mapping[str, Mapping[str, float]],
        fp: Any,
    ) -> None:
        prev_map = self._prev_domain_k_phi.setdefault(model_id, {})
        peak_map = self._peak_domain_k_phi.setdefault(model_id, {})
        for dom, rmap in domain_k_phi.items():
            prev_map[dom] = {r: float(v) for r, v in rmap.items()}
            dom_peak = peak_map.setdefault(dom, {})
            for r, v in rmap.items():
                fv = float(v)
                dom_peak[r] = max(fv, dom_peak.get(r, fv))
        self._prev_fingerprint[model_id] = fp

    def run_generation(
        self,
        generation: int,
        tasks: list[TaskItem] | None = None,
    ) -> GenerationRecord:
        """Execute one full generation across all configured candidates and evolve X_t -> X_{t+1}."""
        eval_tasks = (
            list(tasks)
            if tasks is not None
            else (list(self._current_tasks) if self._current_tasks is not None else self._initial_pool())
        )
        ts_utc = _utc_now_iso()
        candidate_ids = list(self.candidate_map.keys())

        per_model_results: dict[str, dict[str, Any]] = {}
        domain_ruler_matrix: dict[str, dict[str, dict[str, float]]] = {}
        all_model_assessments: dict[str, list[JudgeAssessment]] = {}
        all_model_fps: dict[str, Any] = {}
        all_model_buckets: dict[str, list[Any]] = {}
        all_model_alerts: list[dict[str, Any]] = []
        vertical_deltas: dict[str, dict[str, Any]] = {}
        standardized_fingerprints: dict[str, dict[str, Any]] = {}

        for model_id, backend in self.candidate_map.items():
            assessments = self._evaluate_model_on_tasks(backend, eval_tasks, generation=generation)
            all_model_assessments[model_id] = assessments
            scores = [a.p_score for a in assessments]

            k_phi = self.analyst.compute_all_rulers(scores)
            ruler_diag = self.analyst.compute_ruler_diagnostics(scores)
            cov_curve = self.analyst.compute_coverage_curve(scores)
            buckets = self.analyst.compute_bucket_summaries(assessments)
            all_model_buckets[model_id] = buckets

            fp, domain_matrix = self.analyst.compute_tomography(
                model_label=model_id,
                generation=generation,
                assessments=assessments,
                timestamp_utc=ts_utc,
            )
            all_model_fps[model_id] = fp
            domain_ruler_matrix[model_id] = fp.domain_k_phi

            v_delta = self.analyst.compute_vertical_delta(fp, self._prev_fingerprint.get(model_id))
            vertical_deltas[model_id] = v_delta

            alerts = self.analyst.detect_regressions(
                generation=generation,
                model_id=model_id,
                domain_k_phi=fp.domain_k_phi,
                prev_domain_k_phi=self._prev_domain_k_phi.get(model_id, {}),
                peak_domain_k_phi=self._peak_domain_k_phi.get(model_id, {}),
            )
            alert_dicts = [a.to_dict() for a in alerts]
            all_model_alerts.extend(alert_dicts)

            diag = self.analyst.summarize_diagnostics(assessments, buckets)
            mean_dis = (
                float(sum(a.disagreement_delta for a in assessments) / len(assessments))
                if assessments
                else 0.0
            )
            action_policy = self.analyst.compute_action_policy(
                k_phi=k_phi,
                assessments=assessments,
                alerts=alerts,
                frontier_count=len(diag["frontier_candidates"]),
                borderline_count=len(diag["borderline_cases"]),
            )

            fp_dict = fp.to_dict()
            fp_dict["vertical_deltas"] = v_delta
            fp_dict["vertical_delta_from_prev"] = v_delta
            fp_dict["domain_matrix"] = domain_matrix
            fp_dict["constitutional"] = constitutional_metadata()
            standardized_fingerprints[model_id] = fp_dict

            assess_dicts = []
            for a in assessments:
                ad = a.to_dict()
                ad["slice_key"] = format_slice_key(
                    a.domain, a.difficulty, a.probe_type, a.tools, a.style, a.context_bin
                )
                assess_dicts.append(ad)

            per_model_results[model_id] = {
                "model_id": model_id,
                "k_phi": k_phi,
                "ruler_diagnostics": ruler_diag,
                "coverage_curve": cov_curve,
                "domain_k_phi": fp.domain_k_phi,
                "domain_matrix": domain_matrix,
                "bucket_summaries": [b.to_dict() for b in buckets],
                "tomography": fp_dict,
                "fingerprint": fp_dict,
                "vertical_delta": v_delta,
                "assessments": assess_dicts,
                "mean_disagreement_delta": mean_dis,
                "regression_alerts": alert_dicts,
                "action_policy": action_policy,
                **diag,
            }

            self._update_longitudinal_state(model_id, fp.domain_k_phi, fp)

        # Cross-model Horizontal Difference Maps and L2 Fingerprint Distances
        fingerprint_distances: list[dict[str, Any]] = []
        horizontal_difference_maps: dict[str, dict[str, Any]] = {}
        for i in range(len(candidate_ids)):
            for j in range(i + 1, len(candidate_ids)):
                ma = candidate_ids[i]
                mb = candidate_ids[j]
                dist = self.analyst.compute_fingerprint_distance(
                    all_model_fps[ma], all_model_fps[mb]
                )
                fingerprint_distances.append(dist)
                h_map = self.analyst.compute_horizontal_difference_map(
                    all_model_fps[ma],
                    all_model_fps[mb],
                    all_model_buckets[ma],
                    all_model_buckets[mb],
                )
                horizontal_difference_maps[f"{ma}__vs__{mb}"] = h_map

        # Architect focus + Evolution X_t -> X_{t+1}
        primary_id = self.primary_candidate_id
        primary_res = per_model_results[primary_id]
        primary_assessments = all_model_assessments[primary_id]
        primary_buckets = all_model_buckets[primary_id]

        architect_focus = self.architect.propose_focus(generation, primary_buckets)
        next_tasks, evolution_actions = evolve_task_pool(
            generation=generation,
            tasks=eval_tasks,
            assessments=primary_assessments,
            bucket_summaries=primary_buckets,
            examiner=self.examiner,
            architect_focus=architect_focus,
            all_model_assessments=all_model_assessments,
            continuity_ratio=self.continuity_ratio,
            target_pool_size=self.target_pool_size,
            use_bandpass_sampling=self.use_bandpass_sampling,
            bandpass_tau_max=self.bandpass_tau_max,
            seed=self.seed,
        )
        evolution_actions["architect_focus"] = architect_focus
        self._current_tasks = next_tasks

        # Attach horizontal/vertical metadata to primary tomography snapshot
        primary_tomography = dict(primary_res["tomography"])
        primary_tomography["horizontal_deltas"] = horizontal_difference_maps
        primary_tomography["vertical_deltas"] = vertical_deltas[primary_id]

        k_phi_p = primary_res["k_phi"]
        plain_explanation = (
            f"Generation {generation} evaluated {len(eval_tasks)} tasks across "
            f"{len(candidate_ids)} candidate(s) [{', '.join(candidate_ids)}]. "
            f"Primary '{primary_id}': K_uniform={k_phi_p['uniform']:.3f}, "
            f"K_luxury={k_phi_p['luxury_high_bar']:.3f}, "
            f"K_ultra_high={k_phi_p['ultra_high']:.3f}, "
            f"K_bandpass={k_phi_p['swellmark_bandpass']:.3f}, "
            f"invariance={primary_tomography['invariance_score']:.3f}, "
            f"decision={primary_res['action_policy']['decision']}."
        )

        record = GenerationRecord(
            generation=generation,
            candidate_id=primary_id,
            candidate_profile=self.candidate_profile,
            candidate_ids=candidate_ids,
            task_count=len(eval_tasks),
            tasks=[t.to_dict() for t in eval_tasks],
            assessments=primary_res["assessments"],
            k_phi=k_phi_p,
            ruler_diagnostics=primary_res["ruler_diagnostics"],
            coverage_curve=primary_res["coverage_curve"],
            bucket_summaries=primary_res["bucket_summaries"],
            weakest_buckets=primary_res["weakest_buckets"],
            strongest_buckets=primary_res["strongest_buckets"],
            worst_failures=primary_res["worst_failures"],
            borderline_cases=primary_res["borderline_cases"],
            frontier_candidates=primary_res["frontier_candidates"],
            mean_disagreement_delta=primary_res["mean_disagreement_delta"],
            action_policy=primary_res["action_policy"],
            per_model_results=per_model_results,
            domain_ruler_matrix=domain_ruler_matrix,
            tomography=primary_tomography,
            fingerprint_distances=fingerprint_distances,
            evolution_actions=evolution_actions,
            regression_alerts=all_model_alerts,
            plain_explanation=plain_explanation,
            constitutional=constitutional_metadata(),
            timestamp_utc=ts_utc,
            fingerprints=standardized_fingerprints,
            horizontal_difference_maps=horizontal_difference_maps,
            vertical_deltas=vertical_deltas,
        )

        if self.output_dir is not None:
            self._persist_generation(
                record=record,
                timestamp_utc=ts_utc,
                fingerprints=standardized_fingerprints,
                horizontal_difference_maps=horizontal_difference_maps,
                vertical_deltas=vertical_deltas,
            )

        return record

    def _persist_generation(
        self,
        *,
        record: GenerationRecord,
        timestamp_utc: str,
        fingerprints: Mapping[str, dict[str, Any]],
        horizontal_difference_maps: Mapping[str, Any],
        vertical_deltas: Mapping[str, Any],
    ) -> None:
        assert self.output_dir is not None
        self.output_dir.mkdir(parents=True, exist_ok=True)
        gen_payload = record.to_dict()
        gen_payload["timestamp_utc"] = timestamp_utc
        gen_payload["fingerprints"] = dict(fingerprints)
        gen_payload["horizontal_difference_maps"] = dict(horizontal_difference_maps)
        gen_payload["vertical_deltas"] = dict(vertical_deltas)

        gen_path = self.output_dir / f"gen_{record.generation:04d}.json"
        gen_path.write_text(json.dumps(gen_payload, indent=2, allow_nan=False), encoding="utf-8")

        for model_label, fp_payload in fingerprints.items():
            safe_label = _safe_filename_label(model_label)
            fp_path = self.output_dir / f"fingerprint_{safe_label}_gen_{record.generation:04d}.json"
            fp_path.write_text(json.dumps(fp_payload, indent=2, allow_nan=False), encoding="utf-8")

    def run(self, generations: int = 5) -> list[GenerationRecord]:
        """Run multi-generation evolutionary benchmark and persist summary.json if configured."""
        if isinstance(generations, bool) or generations < 1:
            raise ValueError(f"generations must be >= 1, got {generations!r}")
        self._reset_state()
        records: list[GenerationRecord] = []
        for gen in range(generations):
            records.append(self.run_generation(gen))

        if self.output_dir is not None:
            self.output_dir.mkdir(parents=True, exist_ok=True)
            summary_payload = {
                "seed": self.seed,
                "generations": generations,
                "candidate_ids": list(self.candidate_map.keys()),
                "primary_candidate_id": self.primary_candidate_id,
                "final_k_phi": records[-1].k_phi,
                "final_action_policy": records[-1].action_policy,
                "trajectory": [
                    {
                        "generation": r.generation,
                        "k_phi": r.k_phi,
                        "per_model_k_phi": {
                            m: res["k_phi"] for m, res in r.per_model_results.items()
                        },
                        "regression_alert_count": len(r.regression_alerts),
                    }
                    for r in records
                ],
                "constitutional": constitutional_metadata(),
            }
            (self.output_dir / "summary.json").write_text(
                json.dumps(summary_payload, indent=2, allow_nan=False),
                encoding="utf-8",
            )
        return records

    def run_arena(
        self,
        candidates: Mapping[str, ModelBackend],
        *,
        generations: int = 4,
    ) -> list[GenerationRecord]:
        """Evaluate multiple candidate backends simultaneously on the exact same evolving pool X_t."""
        if not candidates:
            raise ValueError("candidates mapping must be non-empty")
        prev_map = self.candidate_map
        prev_primary = self.primary_candidate_id
        try:
            self.candidate_map = dict(candidates)
            self.primary_candidate_id = next(iter(self.candidate_map))
            return self.run(generations=generations)
        finally:
            self.candidate_map = prev_map
            self.primary_candidate_id = prev_primary

    def compare_models(
        self,
        model_a: ModelBackend,
        model_b: ModelBackend,
        *,
        tasks: Sequence[TaskItem] | None = None,
        label_a: str = "Model A",
        label_b: str = "Model B",
    ) -> ComparisonReport:
        """Compare two candidate backends side-by-side on an identical task pool X."""
        eval_tasks = list(tasks) if tasks is not None else build_seed_pool(seed=self.seed)
        ts_utc = _utc_now_iso()

        assess_a = self._evaluate_model_on_tasks(model_a, eval_tasks, generation=0)
        assess_b = self._evaluate_model_on_tasks(model_b, eval_tasks, generation=0)
        scores_a = [a.p_score for a in assess_a]
        scores_b = [b.p_score for b in assess_b]

        k_phi_a = self.analyst.compute_all_rulers(scores_a)
        k_phi_b = self.analyst.compute_all_rulers(scores_b)
        k_phi_delta = {r: float(k_phi_b[r] - k_phi_a[r]) for r in CANONICAL_RULERS}

        cov_a = self.analyst.compute_coverage_curve(scores_a)
        cov_b = self.analyst.compute_coverage_curve(scores_b)
        buckets_a = self.analyst.compute_bucket_summaries(assess_a)
        buckets_b = self.analyst.compute_bucket_summaries(assess_b)

        fp_a, dom_mat_a = self.analyst.compute_tomography(
            model_label=label_a, generation=0, assessments=assess_a, timestamp_utc=ts_utc
        )
        fp_b, dom_mat_b = self.analyst.compute_tomography(
            model_label=label_b, generation=0, assessments=assess_b, timestamp_utc=ts_utc
        )

        fp_dist = self.analyst.compute_fingerprint_distance(fp_a, fp_b)
        h_map = self.analyst.compute_horizontal_difference_map(fp_a, fp_b, buckets_a, buckets_b)
        fp_dist["horizontal_difference_map"] = h_map

        fp_a_dict = fp_a.to_dict()
        fp_a_dict["domain_matrix"] = dom_mat_a
        fp_a_dict["horizontal_deltas"] = h_map
        fp_b_dict = fp_b.to_dict()
        fp_b_dict["domain_matrix"] = dom_mat_b

        map_a = {(b.domain, b.difficulty): b for b in buckets_a}
        map_b = {(b.domain, b.difficulty): b for b in buckets_b}
        bucket_deltas: list[dict[str, Any]] = []
        for key in sorted(set(map_a.keys()) & set(map_b.keys())):
            ba = map_a[key]
            bb = map_b[key]
            bucket_deltas.append(
                {
                    "domain": key[0],
                    "difficulty": key[1],
                    "n": ba.n,
                    "mean_p_a": ba.mean_p,
                    "mean_p_b": bb.mean_p,
                    "delta_mean_p": float(bb.mean_p - ba.mean_p),
                    "k_luxury_a": ba.k_phi["luxury_high_bar"],
                    "k_luxury_b": bb.k_phi["luxury_high_bar"],
                    "delta_k_luxury": float(bb.k_phi["luxury_high_bar"] - ba.k_phi["luxury_high_bar"]),
                }
            )

        by_task_b = {b.task_id: b for b in assess_b}
        largest_divergences: list[dict[str, Any]] = []
        for a_item in assess_a:
            b_item = by_task_b.get(a_item.task_id)
            if b_item is None:
                continue
            largest_divergences.append(
                {
                    "task_id": a_item.task_id,
                    "domain": a_item.domain,
                    "difficulty": a_item.difficulty,
                    "probe_type": a_item.probe_type,
                    "p_a": a_item.p_score,
                    "p_b": b_item.p_score,
                    "delta_a_minus_b": float(a_item.p_score - b_item.p_score),
                    "abs_delta": float(abs(a_item.p_score - b_item.p_score)),
                }
            )
        largest_divergences.sort(key=lambda item: item["abs_delta"], reverse=True)

        winner_by_ruler: dict[str, str] = {}
        for r in CANONICAL_RULERS:
            va = k_phi_a[r]
            vb = k_phi_b[r]
            if abs(va - vb) <= 1e-12:
                winner_by_ruler[r] = "tie"
            else:
                winner_by_ruler[r] = label_a if va > vb else label_b

        plain_summary = (
            f"Comparison over {len(eval_tasks)} shared tasks: {label_a} vs {label_b}. "
            f"K_uniform: {k_phi_a['uniform']:.3f} vs {k_phi_b['uniform']:.3f}; "
            f"K_luxury: {k_phi_a['luxury_high_bar']:.3f} vs {k_phi_b['luxury_high_bar']:.3f}; "
            f"K_ultra_high: {k_phi_a['ultra_high']:.3f} vs {k_phi_b['ultra_high']:.3f}; "
            f"L2 fingerprint distance={fp_dist['l2_distance']:.3f}."
        )

        return ComparisonReport(
            model_a=label_a,
            model_b=label_b,
            task_count=len(eval_tasks),
            k_phi_a=k_phi_a,
            k_phi_b=k_phi_b,
            k_phi_delta=k_phi_delta,
            domain_k_phi_a=fp_a.domain_k_phi,
            domain_k_phi_b=fp_b.domain_k_phi,
            coverage_a=cov_a,
            coverage_b=cov_b,
            fingerprint_a=fp_a_dict,
            fingerprint_b=fp_b_dict,
            fingerprint_distance=fp_dist,
            bucket_deltas=bucket_deltas,
            largest_divergences=largest_divergences[:8],
            winner_by_ruler=winner_by_ruler,
            plain_summary=plain_summary,
            constitutional=constitutional_metadata(),
            horizontal_difference_map=h_map,
        )
