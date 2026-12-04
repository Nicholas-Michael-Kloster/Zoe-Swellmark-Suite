"""Generational task pool evolution X_t -> X_{t+1} with continuity, retirement, frontier expansion, and Capped-Tsallis sampling."""

from __future__ import annotations

from dataclasses import replace
from typing import Any, Mapping, Sequence

from .math_engine import solve_capped_tsallis
from .pipeline import ExaminerRole
from .types import BucketSummary, DIFFICULTY_BANDS, DOMAINS, JudgeAssessment, TaskItem

_NEXT_DIFFICULTY: dict[str, str] = {
    "easy": "medium",
    "medium": "hard",
    "hard": "edge",
    "edge": "edge",
}


def _apportion_slots(probs: Sequence[float], total_slots: int) -> list[int]:
    """Largest-remainder integer allocation summing exactly to total_slots."""
    if total_slots <= 0 or not probs:
        return [0] * len(probs)
    raw = [max(0.0, p) * total_slots for p in probs]
    counts = [int(x) for x in raw]
    remainder = total_slots - sum(counts)
    if remainder > 0:
        order = sorted(range(len(probs)), key=lambda i: (raw[i] - counts[i], probs[i]), reverse=True)
        for idx in order[:remainder]:
            counts[idx] += 1
    return counts


def evolve_task_pool(
    *,
    generation: int,
    tasks: Sequence[TaskItem],
    assessments: Sequence[JudgeAssessment],
    bucket_summaries: Sequence[BucketSummary],
    examiner: ExaminerRole,
    architect_focus: Mapping[str, Any] | None = None,
    all_model_assessments: Mapping[str, Sequence[JudgeAssessment]] | None = None,
    continuity_ratio: float = 0.30,
    target_pool_size: int = 36,
    use_bandpass_sampling: bool = True,
    bandpass_tau_max: float = 0.40,
    seed: int = 42,
) -> tuple[list[TaskItem], dict[str, Any]]:
    """Evolve X_t -> X_{t+1} while preserving |X_{t+1}| == target_pool_size."""
    if target_pool_size < 1:
        raise ValueError(f"target_pool_size must be >= 1, got {target_pool_size!r}")
    if not (0.0 <= continuity_ratio <= 1.0):
        raise ValueError(f"continuity_ratio must lie in [0, 1], got {continuity_ratio!r}")

    task_list = list(tasks)
    if not task_list:
        raise ValueError("Cannot evolve an empty task pool")

    primary_by_id = {a.task_id: a for a in assessments}
    all_scores_by_id: dict[str, list[float]] = {}
    if all_model_assessments:
        for model_assess in all_model_assessments.values():
            for a in model_assess:
                all_scores_by_id.setdefault(a.task_id, []).append(a.p_score)
    else:
        for a in assessments:
            all_scores_by_id.setdefault(a.task_id, []).append(a.p_score)

    bucket_map = {(b.domain, b.difficulty): b for b in bucket_summaries}
    sorted_buckets = sorted(bucket_summaries, key=lambda b: b.mean_p)
    weakest_buckets = sorted_buckets[: max(1, min(4, len(sorted_buckets)))]
    strongest_buckets = [
        b
        for b in reversed(sorted_buckets)
        if b.mean_p >= 0.80 and b.difficulty != "edge"
    ][:4]
    surpassed_keys = {
        (b.domain, b.difficulty)
        for b in strongest_buckets
        if b.mean_p >= 0.88 and b.difficulty != "edge"
    }

    # 1. Classify saturated and surpassed tasks first
    retired_saturated_ids: list[str] = []
    retired_surpassed_ids: list[str] = []
    saturated_set: set[str] = set()
    surpassed_set: set[str] = set()

    for t in task_list:
        p_curr = primary_by_id[t.task_id].p_score if t.task_id in primary_by_id else 0.5
        updated_recent = (t.recent_scores + (p_curr,))[-5:]
        eval_count = t.times_evaluated + 1
        all_curr = all_scores_by_id.get(t.task_id, [p_curr])
        if eval_count >= 2 and all(s >= 0.98 for s in updated_recent) and all(s >= 0.98 for s in all_curr):
            retired_saturated_ids.append(t.task_id)
            saturated_set.add(t.task_id)
        elif (t.domain, t.difficulty) in surpassed_keys:
            retired_surpassed_ids.append(t.task_id)
            surpassed_set.add(t.task_id)

    # 2. Continuity core (~30%), balanced across domains and keeping tomography pairs together where possible
    n_continuity = max(1, min(len(task_list), round(continuity_ratio * target_pool_size)))
    if n_continuity >= target_pool_size and target_pool_size > 1:
        n_continuity = target_pool_size - 1

    non_retired = [t for t in task_list if t.task_id not in saturated_set and t.task_id not in surpassed_set]
    backfill_surpassed = [t for t in task_list if t.task_id in surpassed_set]
    backfill_saturated = [t for t in task_list if t.task_id in saturated_set]

    by_pair: dict[str, list[TaskItem]] = {}
    for t in task_list:
        if t.pair_id:
            by_pair.setdefault(t.pair_id, []).append(t)

    selected_continuity: list[TaskItem] = []
    selected_ids: set[str] = set()

    def _try_add_continuity(candidate: TaskItem) -> None:
        if len(selected_continuity) >= n_continuity or candidate.task_id in selected_ids:
            return
        # If paired and room for both mates (and both non-saturated), add pair cleanly
        if candidate.pair_id and candidate.pair_id in by_pair:
            mates = [m for m in by_pair[candidate.pair_id] if m.task_id not in selected_ids]
            if len(mates) >= 2 and len(selected_continuity) + len(mates) <= n_continuity:
                for m in mates:
                    if m.task_id not in saturated_set or len(non_retired) < n_continuity:
                        selected_continuity.append(m)
                        selected_ids.add(m.task_id)
                return
        selected_continuity.append(candidate)
        selected_ids.add(candidate.task_id)

    # Round-robin non-retired selection across domains (preferring boundary/non-trivial tasks)
    domain_buckets: dict[str, list[TaskItem]] = {d: [] for d in DOMAINS}
    for t in non_retired:
        domain_buckets.setdefault(t.domain, []).append(t)
    for d in domain_buckets:
        domain_buckets[d].sort(
            key=lambda x: (
                0 if x.pair_id else 1,
                abs((primary_by_id[x.task_id].p_score if x.task_id in primary_by_id else 0.5) - 0.72),
            )
        )

    progressed = True
    while len(selected_continuity) < n_continuity and progressed:
        progressed = False
        for d in DOMAINS:
            if len(selected_continuity) >= n_continuity:
                break
            while domain_buckets.get(d):
                cand = domain_buckets[d].pop(0)
                if cand.task_id not in selected_ids:
                    _try_add_continuity(cand)
                    progressed = True
                    break

    for pool_fallback in (non_retired, backfill_surpassed, backfill_saturated):
        for cand in pool_fallback:
            if len(selected_continuity) >= n_continuity:
                break
            _try_add_continuity(cand)

    # Guarantee zero overlap between continuity and retirement sets
    retired_saturated_ids = [tid for tid in retired_saturated_ids if tid not in selected_ids]
    retired_surpassed_ids = [tid for tid in retired_surpassed_ids if tid not in selected_ids]
    retired_set = set(retired_saturated_ids) | set(retired_surpassed_ids)

    cycled_out_ids = [
        t.task_id
        for t in task_list
        if t.task_id not in selected_ids and t.task_id not in retired_set
    ]

    continuity_tasks: list[TaskItem] = []
    for t in selected_continuity:
        p_curr = primary_by_id[t.task_id].p_score if t.task_id in primary_by_id else 0.5
        continuity_tasks.append(
            replace(
                t,
                lineage="continuity",
                times_evaluated=t.times_evaluated + 1,
                recent_scores=(t.recent_scores + (p_curr,))[-5:],
            )
        )

    # 3. Allocate fresh slots up to target_pool_size
    next_gen = generation + 1
    slots = target_pool_size - len(continuity_tasks)
    fresh_tasks: list[TaskItem] = []
    frontier_challenge_ids: list[str] = []
    reinforced_ids: list[str] = []
    escalated_ids: list[str] = []
    seq_idx = 0

    # 3a. Frontier self-challenge expansion from boundary tasks p in [0.40, 0.75]
    frontier_sources: list[TaskItem] = []
    for t in task_list:
        scores_t = all_scores_by_id.get(t.task_id, [])
        if any(0.40 <= s <= 0.75 for s in scores_t):
            frontier_sources.append(t)

    if frontier_sources and slots > 0:
        n_frontier = min(len(frontier_sources), max(1, slots // 4))
        for i in range(n_frontier):
            src = frontier_sources[i]
            ft = examiner.generate_task(
                domain=src.domain,
                difficulty="edge",
                generation=next_gen,
                lineage="frontier_challenge",
                probe_type="frontier",
                parent_task=src,
                tools=src.tools,
                style=src.style,
                context_bin=src.context_bin,
                index=seq_idx,
                seed=seed,
            )
            fresh_tasks.append(ft)
            frontier_challenge_ids.append(ft.task_id)
            seq_idx += 1

    # 3b. Ensure fresh tomography pairs (invariance + counterfactual) across focus domains
    rem_slots = slots - len(fresh_tasks)
    if rem_slots >= 4:
        focus_domains = list((architect_focus or {}).get("focus_domains") or DOMAINS[:2])
        if not focus_domains:
            focus_domains = list(DOMAINS[:2])
        n_pair_sets = min(2, rem_slots // 4)
        for p_i in range(n_pair_sets):
            dom = str(focus_domains[p_i % len(focus_domains)])
            if dom not in DOMAINS:
                dom = DOMAINS[p_i % len(DOMAINS)]
            diff = "medium" if p_i % 2 == 0 else "hard"
            inv_pid = f"inv_{dom}_g{next_gen}_{p_i}"
            cf_pid = f"cf_{dom}_g{next_gen}_{p_i}"

            inv_base = examiner.generate_task(
                domain=dom,
                difficulty=diff,
                generation=next_gen,
                lineage="reinforcement",
                probe_type="baseline",
                pair_id=inv_pid,
                index=seq_idx,
                seed=seed,
            )
            seq_idx += 1
            inv_probe = examiner.generate_task(
                domain=dom,
                difficulty=diff,
                generation=next_gen,
                lineage="reinforcement",
                probe_type="invariance",
                parent_task=inv_base,
                pair_id=inv_pid,
                index=seq_idx,
                seed=seed,
            )
            seq_idx += 1
            fresh_tasks.extend([inv_base, inv_probe])
            reinforced_ids.extend([inv_base.task_id, inv_probe.task_id])

            if slots - len(fresh_tasks) >= 2:
                cf_base = examiner.generate_task(
                    domain=dom,
                    difficulty=diff,
                    generation=next_gen,
                    lineage="reinforcement",
                    probe_type="baseline",
                    pair_id=cf_pid,
                    index=seq_idx,
                    seed=seed,
                )
                seq_idx += 1
                cf_probe = examiner.generate_task(
                    domain=dom,
                    difficulty=diff,
                    generation=next_gen,
                    lineage="reinforcement",
                    probe_type="counterfactual",
                    parent_task=cf_base,
                    pair_id=cf_pid,
                    index=seq_idx,
                    seed=seed,
                )
                seq_idx += 1
                fresh_tasks.extend([cf_base, cf_probe])
                reinforced_ids.extend([cf_base.task_id, cf_probe.task_id])

    # 3c. Allocate remaining slots across reinforcement (weakest), escalation (strongest),
    # and exploratory bandpass mutations using Capped-Tsallis policy p*.
    rem_slots = slots - len(fresh_tasks)
    bandpass_weights: dict[str, float] = {}
    if rem_slots > 0:
        focus_set = {str(d) for d in (architect_focus or {}).get("focus_domains", ())}
        candidate_specs: list[tuple[str, str, str, float]] = []

        # Weakest bucket reinforcement candidates
        for b in weakest_buckets:
            q = (1.0 - b.mean_p) + (0.20 if b.domain in focus_set else 0.0)
            candidate_specs.append((b.domain, b.difficulty, "reinforcement", q))

        # Strongest bucket escalation candidates (promote difficulty band)
        for b in strongest_buckets:
            next_diff = _NEXT_DIFFICULTY.get(b.difficulty, "edge")
            q = 0.65 * b.mean_p + (0.15 if b.domain in focus_set else 0.0)
            candidate_specs.append((b.domain, next_diff, "escalation", q))

        # Ensure broad domain diversity in exploratory bandpass candidates
        for d_idx, dom in enumerate(DOMAINS):
            diff = DIFFICULTY_BANDS[(generation + d_idx) % len(DIFFICULTY_BANDS)]
            b_ref = bucket_map.get((dom, diff))
            mean_v = b_ref.mean_p if b_ref else 0.70
            q = 0.50 + 0.50 * (1.0 - mean_v) + (0.15 if dom in focus_set else 0.0)
            candidate_specs.append((dom, diff, "bandpass_mutation", q))

        q_vec = [spec[3] for spec in candidate_specs]
        if use_bandpass_sampling and q_vec:
            eff_tau_max = min(1.0, max(1.0 / len(q_vec), float(bandpass_tau_max)))
            policy = solve_capped_tsallis(q_vec, alpha=1.75, lam=0.35, tau_max=eff_tau_max)
            probs = policy.probs
        else:
            q_sum = sum(max(0.05, q) for q in q_vec) or 1.0
            probs = [max(0.05, q) / q_sum for q in q_vec]

        for (dom, diff, lin, _), prob in zip(candidate_specs, probs):
            key = f"{dom}:{diff}:{lin}"
            bandpass_weights[key] = float(bandpass_weights.get(key, 0.0) + prob)

        allocs = _apportion_slots(probs, rem_slots)
        for (dom, diff, lin, _), count in zip(candidate_specs, allocs):
            for _ in range(count):
                new_task = examiner.generate_task(
                    domain=dom,
                    difficulty=diff,
                    generation=next_gen,
                    lineage=lin,
                    probe_type="baseline",
                    index=seq_idx,
                    seed=seed,
                )
                seq_idx += 1
                fresh_tasks.append(new_task)
                if lin == "reinforcement":
                    reinforced_ids.append(new_task.task_id)
                elif lin == "escalation":
                    escalated_ids.append(new_task.task_id)

    next_tasks = continuity_tasks + fresh_tasks
    # Final safety trim/pad guard to match target_pool_size strictly
    if len(next_tasks) > target_pool_size:
        next_tasks = next_tasks[:target_pool_size]
    while len(next_tasks) < target_pool_size:
        dom = DOMAINS[seq_idx % len(DOMAINS)]
        diff = DIFFICULTY_BANDS[seq_idx % len(DIFFICULTY_BANDS)]
        extra = examiner.generate_task(
            domain=dom,
            difficulty=diff,
            generation=next_gen,
            lineage="bandpass_mutation",
            probe_type="baseline",
            index=seq_idx,
            seed=seed,
        )
        seq_idx += 1
        next_tasks.append(extra)

    evolution_actions = {
        "retained_continuity_ids": [t.task_id for t in continuity_tasks],
        "retired_saturated_ids": retired_saturated_ids,
        "retired_surpassed_ids": retired_surpassed_ids,
        "cycled_out_ids": cycled_out_ids,
        "reinforced_task_ids": reinforced_ids,
        "escalated_task_ids": escalated_ids,
        "frontier_challenge_task_ids": frontier_challenge_ids,
        "bandpass_weights": bandpass_weights,
        "pool_size": len(next_tasks),
        "target_pool_size": target_pool_size,
        "use_bandpass_sampling": use_bandpass_sampling,
    }
    return next_tasks, evolution_actions
