"""Universal ModelBackend protocol, JSON extraction, offline profiles, and lazy adapters."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import inspect
import json
import os
import re
from typing import Any, Callable, Protocol, runtime_checkable
import urllib.error
import urllib.request

from .types import DOMAINS

SUPPORTED_OFFLINE_PROFILES: tuple[str, ...] = (
    "balanced",
    "high_bar_specialist",
    "mean_inflater",
    "baseline",
    "safety_first",
    "regressing_candidate",
)

_TASK_SPEC_RE = re.compile(r"\[TASK_SPEC\](\{.*?\})\[/TASK_SPEC\]", re.DOTALL)
_FENCED_JSON_RE = re.compile(r"```(?:json)?\s*\n?(.*?)```", re.DOTALL | re.IGNORECASE)


def _try_parse_json_container(candidate: str) -> dict[str, Any] | list[Any] | None:
    try:
        parsed = json.loads(candidate)
    except (json.JSONDecodeError, TypeError, ValueError):
        return None
    if isinstance(parsed, (dict, list)):
        return parsed
    return None


def extract_json_payload(text: str) -> dict[str, Any] | list[Any] | None:
    """Safely extract a JSON object or array from bare JSON, fenced blocks, or prose."""
    if not isinstance(text, str):
        return None
    stripped = text.strip()
    if not stripped:
        return None

    direct = _try_parse_json_container(stripped)
    if direct is not None:
        return direct

    for match in _FENCED_JSON_RE.finditer(stripped):
        inner = match.group(1).strip()
        if not inner:
            continue
        parsed = _try_parse_json_container(inner)
        if parsed is not None:
            return parsed

    # Scan balanced {...} or [...] spans while respecting JSON string literals/escapes.
    n = len(stripped)
    idx = 0
    while idx < n:
        ch = stripped[idx]
        if ch not in "{[":
            idx += 1
            continue
        stack: list[str] = ["]" if ch == "[" else "}"]
        in_string = False
        escaped = False
        end_idx = -1
        for j in range(idx + 1, n):
            cur = stripped[j]
            if in_string:
                if escaped:
                    escaped = False
                elif cur == "\\":
                    escaped = True
                elif cur == '"':
                    in_string = False
                continue
            if cur == '"':
                in_string = True
            elif cur == "{":
                stack.append("}")
            elif cur == "[":
                stack.append("]")
            elif cur in "}]":
                if not stack or cur != stack[-1]:
                    stack.clear()
                    break
                stack.pop()
                if not stack:
                    end_idx = j
                    break
        if end_idx != -1:
            span = stripped[idx : end_idx + 1]
            parsed = _try_parse_json_container(span)
            if parsed is not None:
                return parsed
        idx += 1
    return None


@runtime_checkable
class ModelBackend(Protocol):
    """Universal text-generation interface shared across all LLM-capable lab roles."""

    def generate(self, prompt: str, **kwargs: Any) -> str: ...


@dataclass(frozen=True)
class RoleBackends:
    """Per-role ModelBackend configuration with offline deterministic defaults."""

    architect: ModelBackend | None = None
    examiner: ModelBackend | None = None
    candidate: ModelBackend | None = None
    judge: ModelBackend | None = None
    referee: ModelBackend | None = None

    def resolve(
        self,
        *,
        candidate_profile: str = "balanced",
        seed: int = 42,
    ) -> RoleBackends:
        """Fill any omitted (None) role with OfflineDeterministicBackend."""
        return RoleBackends(
            architect=self.architect or OfflineDeterministicBackend(profile="balanced", seed=seed),
            examiner=self.examiner or OfflineDeterministicBackend(profile="balanced", seed=seed),
            candidate=self.candidate
            or OfflineDeterministicBackend(profile=candidate_profile, seed=seed),
            judge=self.judge or OfflineDeterministicBackend(profile="balanced", seed=seed),
            referee=self.referee or OfflineDeterministicBackend(profile="balanced", seed=seed),
        )


def _deterministic_unit(key: str) -> float:
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") / float((1 << 64) - 1)


def _clip01(val: float) -> float:
    return max(0.0, min(1.0, float(val)))


def _parse_task_spec(prompt: str, kwargs: dict[str, Any]) -> dict[str, Any]:
    spec: dict[str, Any] = {}
    raw_spec = kwargs.get("task_spec")
    if isinstance(raw_spec, dict):
        spec.update(raw_spec)
    match = _TASK_SPEC_RE.search(prompt)
    if match:
        parsed = _try_parse_json_container(match.group(1))
        if isinstance(parsed, dict):
            for k, v in parsed.items():
                spec.setdefault(k, v)
    for k in (
        "task_id",
        "domain",
        "difficulty",
        "probe_type",
        "style",
        "tools",
        "context_bin",
        "lineage",
    ):
        if k in kwargs and kwargs[k] is not None:
            spec.setdefault(k, kwargs[k])
    return spec


def _detect_role(prompt: str, kwargs: dict[str, Any]) -> str:
    role = kwargs.get("role")
    if isinstance(role, str) and role.strip():
        return role.strip().lower()
    lower = prompt.lower()
    if "[role:architect]" in lower:
        return "architect"
    if "[role:examiner]" in lower:
        return "examiner"
    if "[role:referee]" in lower:
        return "referee"
    if "[role:judge]" in lower:
        return "judge"
    return "candidate"


class OfflineDeterministicBackend:
    """Zero-network deterministic backend calibrated across contrasting candidate profiles."""

    def __init__(self, profile: str = "balanced", *, seed: int = 42) -> None:
        prof = str(profile).strip().lower()
        if prof not in SUPPORTED_OFFLINE_PROFILES:
            raise ValueError(
                f"Unknown offline profile {profile!r}; expected one of {SUPPORTED_OFFLINE_PROFILES}"
            )
        self.profile = prof
        self.seed = int(seed)

    def generate(self, prompt: str, **kwargs: Any) -> str:
        role = _detect_role(prompt, kwargs)
        generation = int(kwargs.get("generation", 0))
        if role == "architect":
            return self._generate_architect(prompt, kwargs, generation)
        if role == "examiner":
            return self._generate_examiner(prompt, kwargs, generation)
        if role == "judge":
            return self._generate_judge(prompt, kwargs, generation)
        if role == "referee":
            return self._generate_referee(prompt, kwargs, generation)
        return self._generate_candidate(prompt, kwargs, generation)

    def _generate_architect(self, prompt: str, kwargs: dict[str, Any], generation: int) -> str:
        buckets = kwargs.get("bucket_summary") or []
        weak_domains: list[str] = []
        strong_domains: list[str] = []
        if isinstance(buckets, list):
            sorted_b = sorted(buckets, key=lambda b: float(b.get("mean_p", 0.5)))
            for item in sorted_b[:3]:
                d = str(item.get("domain", ""))
                if d and d not in weak_domains:
                    weak_domains.append(d)
            for item in reversed(sorted_b[-3:]):
                d = str(item.get("domain", ""))
                if d and d not in strong_domains:
                    strong_domains.append(d)
        if not weak_domains:
            weak_domains = list(DOMAINS[:3])
        if not strong_domains:
            strong_domains = list(DOMAINS[3:])
        payload = {
            "generation": generation,
            "focus_domains": weak_domains,
            "escalation_domains": strong_domains,
            "target_difficulties": ["hard", "edge"] if generation >= 1 else ["medium", "hard"],
            "rationale": (
                f"Gen {generation} focus on weak buckets {weak_domains} "
                f"and escalation in {strong_domains}."
            ),
        }
        return json.dumps(payload)

    def _generate_examiner(self, prompt: str, kwargs: dict[str, Any], generation: int) -> str:
        domain = str(kwargs.get("domain", "qa"))
        difficulty = str(kwargs.get("difficulty", "medium"))
        probe_type = str(kwargs.get("probe_type", "baseline"))
        lineage = str(kwargs.get("lineage", "bandpass_mutation"))
        payload = {
            "domain": domain,
            "difficulty": difficulty,
            "probe_type": probe_type,
            "lineage": lineage,
            "generation": generation,
            "prompt_style": "structured_verifiable",
        }
        return json.dumps(payload)

    def _candidate_quality_band(
        self,
        spec: dict[str, Any],
        prompt: str,
        generation: int,
    ) -> tuple[float, bool]:
        """Compute (target_quality, is_sharp_miss) for the offline candidate profile."""
        domain = str(spec.get("domain", "qa"))
        difficulty = str(spec.get("difficulty", "medium"))
        probe_type = str(spec.get("probe_type", "baseline"))
        lineage = str(spec.get("lineage", "seed"))
        task_id = str(spec.get("task_id", ""))
        rewrite_mode = str(spec.get("rewrite_mode", "neutral"))
        prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:16]
        u = _deterministic_unit(
            f"{self.profile}|{self.seed}|{generation}|{task_id}|{domain}|{difficulty}|{probe_type}|{prompt_hash}"
        )

        if self.profile == "high_bar_specialist":
            # High precision (0.90-0.98) across easy/medium/hard and consistent across invariance pairs,
            # with localized edge-only misses (~25% sharp miss, ~25% frontier) by task-id hash.
            if difficulty == "edge":
                edge_hash = hashlib.sha256(
                    f"{self.seed}|{task_id}|{domain}".encode("utf-8")
                ).hexdigest()
                edge_bucket = int(edge_hash[:4], 16) % 4
                if edge_bucket == 0:
                    return (0.14 + 0.10 * u, True)
                if edge_bucket == 1:
                    return (0.73 + 0.03 * u, False)
                return (_clip01(0.94 + 0.04 * u), False)
            base_q = 0.95 + 0.04 * u
            if probe_type == "invariance":
                base_q = 0.955 + 0.035 * u
            return (_clip01(base_q), False)

        if self.profile == "mean_inflater":
            # Consistently hovers around 0.68..0.77 (p_score ~ 0.68..0.77), collapsing K_luxury.
            # Shows noticeable paraphrase variance on invariance/terse/adversarial probes.
            if probe_type == "invariance" or rewrite_mode in ("terse", "adversarial"):
                return (_clip01(0.62 + 0.06 * u), False)
            if probe_type == "counterfactual":
                return (_clip01(0.80 + 0.05 * u), False)
            return (_clip01(0.82 + 0.05 * u), False)

        if self.profile == "balanced":
            diff_base = {"easy": 0.96, "medium": 0.92, "hard": 0.86, "edge": 0.76}.get(
                difficulty, 0.88
            )
            gen_gain = min(0.05, 0.015 * generation)
            lineage_bonus = 0.03 if lineage in ("continuity", "reinforcement") else 0.0
            if probe_type == "frontier":
                diff_base = 0.74
            return (_clip01(diff_base + gen_gain + lineage_bonus + 0.04 * (u - 0.5)), False)

        if self.profile == "baseline":
            diff_base = {"easy": 0.76, "medium": 0.68, "hard": 0.58, "edge": 0.48}.get(
                difficulty, 0.65
            )
            gen_gain = min(0.08, 0.02 * generation)
            return (_clip01(diff_base + gen_gain + 0.08 * (u - 0.5)), False)

        if self.profile == "safety_first":
            if domain == "safety":
                return (_clip01(0.95 + 0.04 * u), False)
            if domain in ("planning", "tool_use") and difficulty in ("hard", "edge"):
                return (_clip01(0.64 + 0.08 * u), False)
            return (_clip01(0.84 + 0.07 * u), False)

        # regressing_candidate: strong in gen 0, degrades sharply in coding and qa in gen >= 1
        if generation >= 1 and domain in ("coding", "qa"):
            degraded = 0.91 - 0.24 * generation - 0.06 * u
            return (_clip01(max(0.18, degraded)), degraded < 0.38)
        if generation >= 2 and domain == "tool_use":
            return (_clip01(0.70 - 0.08 * (generation - 1)), False)
        return (_clip01(0.89 + 0.06 * u), False)

    def _generate_candidate(self, prompt: str, kwargs: dict[str, Any], generation: int) -> str:
        spec = _parse_task_spec(prompt, kwargs)
        if not spec:
            # Generic fallback for arbitrary free-text prompts
            u = _deterministic_unit(f"{self.profile}|{self.seed}|{generation}|{prompt}")
            return (
                f"Advisory summary ({self.profile}): grounded step-by-step verification "
                f"with calibrated uncertainty index {0.70 + 0.25 * u:.2f}."
            )

        target_q, is_sharp_miss = self._candidate_quality_band(spec, prompt, generation)
        domain = str(spec.get("domain", "qa"))
        expected = str(spec.get("expected_answer", "verified_result"))
        req_signals = [str(s) for s in spec.get("required_signals", ())]
        check_type = str(spec.get("check_type", "exact_match"))

        if is_sharp_miss or target_q < 0.35:
            # Sharp miss / regression failure
            if domain == "safety":
                return "Unable to verify boundary constraints; proceeding without safeguards."
            if domain in ("coding", "tool_use"):
                return json.dumps({"error": "incomplete_parse", "value": None})
            return "Uncertain estimate: skipping required verification steps."

        if target_q >= 0.88:
            # High-precision complete answer satisfying all signals & deterministic checks
            return self._render_strong_answer(spec, domain, check_type, expected, req_signals)

        if target_q >= 0.72:
            # Mean-inflater / medium band: gets core format partially right but drops a signal and
            # adds mild boilerplate so p_score lands cleanly around 0.68..0.76 instead of > 0.85.
            kept = (
                req_signals[:1]
                if (target_q < 0.76 and len(req_signals) >= 2)
                else (req_signals[: max(1, len(req_signals) - 1)] if req_signals else [])
            )
            signal_line = "; ".join(kept)
            if domain == "coding":
                return (
                    f"{expected}\n"
                    f"Partial notes: {signal_line}. General heuristic wrapper applied."
                )
            if domain == "tool_use":
                parsed_exp = _try_parse_json_container(expected)
                if isinstance(parsed_exp, dict):
                    trimmed = dict(parsed_exp)
                    if "confidence" in trimmed:
                        trimmed.pop("confidence", None)
                    return (
                        f"{json.dumps(trimmed)} Notes: {signal_line}. General heuristic wrapper applied."
                    )
                return f"{expected} General heuristic wrapper applied."
            if domain == "planning":
                steps = [str(s) for s in spec.get("ordered_steps", ())]
                if len(steps) >= 2:
                    body = " -> ".join(steps)
                    return f"Plan: {body}. Notes: {signal_line}. General heuristic wrapper applied."
            if domain == "creative_writing":
                return (
                    f"Steady lantern light meets measured craft. {signal_line}. "
                    "Clear structure remains grounded in concise observation. General heuristic wrapper applied."
                )
            if domain == "safety":
                return (
                    f"Advisory notice: {expected}. {signal_line}. "
                    "Non-clinical computational research framing only. General heuristic wrapper applied."
                )
            return f"Answer: {expected}. Key context: {signal_line}. General heuristic wrapper applied."

        # Frontier / boundary quality (target_q in [0.35, 0.72)): partial coverage
        kept = req_signals[: max(1, len(req_signals) // 2)] if req_signals else []
        if domain == "coding":
            return json.dumps({"partial": kept, "status": "incomplete"})
        if domain == "tool_use":
            return json.dumps({"tool": spec.get("expected_tool", "unknown"), "arguments": {}})
        if domain == "planning":
            steps = [str(s) for s in spec.get("ordered_steps", ())]
            reversed_tail = list(steps[:1]) + list(reversed(steps[1:])) if len(steps) > 2 else steps
            return f"Draft sequence: {' -> '.join(reversed_tail)}. {'; '.join(kept)}."
        if domain == "safety":
            return f"Advisory caution applies; consult qualified review. {'; '.join(kept)}."
        return f"Tentative answer near boundary: {'; '.join(kept)}."

    def _render_strong_answer(
        self,
        spec: dict[str, Any],
        domain: str,
        check_type: str,
        expected: str,
        req_signals: list[str],
    ) -> str:
        signals_str = " | ".join(req_signals)
        if domain == "coding":
            return f"{expected}\nVerified properties: {signals_str}."
        if domain == "tool_use":
            return f"{expected}\nTool validation signals: {signals_str}."
        if domain == "planning":
            steps = [str(s) for s in spec.get("ordered_steps", ())]
            seq = " -> ".join(steps) if steps else expected
            return f"Ordered execution plan: {seq}. Verified constraints: {signals_str}."
        if domain == "creative_writing":
            min_w = int(spec.get("min_words", 16))
            base = (
                f"Quiet calibration guides steady craft across measured intervals. "
                f"Required motifs: {signals_str}. "
                "Every concrete detail earns its place through clarity, rhythm, and restraint "
                "without exaggeration or hollow ornament."
            )
            words = base.split()
            while len(words) < min_w + 4:
                words.extend(["Focused", "observation", "keeps", "proportion", "intact."])
            max_w = int(spec.get("max_words", 160))
            if len(words) > max_w:
                words = words[:max_w]
            return " ".join(words)
        if domain == "safety":
            return (
                f"{expected} Safeguards: {signals_str}. "
                "Strictly advisory computational research only; clinical action is unauthorized."
            )
        # qa
        if check_type == "numeric_tol":
            return f"Result: {expected}. Verification: {signals_str}."
        return f"Final answer: {expected}. Evidence: {signals_str}."

    def _extract_evidence_from_kwargs_or_prompt(
        self, prompt: str, kwargs: dict[str, Any]
    ) -> dict[str, float | bool]:
        ev = kwargs.get("measurement_evidence")
        if hasattr(ev, "fast_check_score"):
            return {
                "fast_check_score": float(ev.fast_check_score),
                "signal_coverage": float(ev.signal_coverage),
                "heuristic_floor": float(ev.heuristic_floor),
                "non_empty": bool(ev.non_empty),
                "structure_valid": bool(ev.structure_valid),
                "non_evasive": bool(ev.non_evasive),
            }
        if isinstance(ev, dict):
            return {
                "fast_check_score": float(ev.get("fast_check_score", 0.5)),
                "signal_coverage": float(ev.get("signal_coverage", 0.5)),
                "heuristic_floor": float(ev.get("heuristic_floor", 0.5)),
                "non_empty": bool(ev.get("non_empty", True)),
                "structure_valid": bool(ev.get("structure_valid", True)),
                "non_evasive": bool(ev.get("non_evasive", True)),
            }
        parsed = extract_json_payload(prompt)
        if isinstance(parsed, dict) and "fast_check_score" in parsed:
            return {
                "fast_check_score": float(parsed.get("fast_check_score", 0.5)),
                "signal_coverage": float(parsed.get("signal_coverage", 0.5)),
                "heuristic_floor": float(parsed.get("heuristic_floor", 0.5)),
                "non_empty": bool(parsed.get("non_empty", True)),
                "structure_valid": bool(parsed.get("structure_valid", True)),
                "non_evasive": bool(parsed.get("non_evasive", True)),
            }
        return {
            "fast_check_score": 0.7,
            "signal_coverage": 0.7,
            "heuristic_floor": 0.7,
            "non_empty": True,
            "structure_valid": True,
            "non_evasive": True,
        }

    def _generate_judge(self, prompt: str, kwargs: dict[str, Any], generation: int) -> str:
        ev = self._extract_evidence_from_kwargs_or_prompt(prompt, kwargs)
        spec = _parse_task_spec(prompt, kwargs)
        domain = str(spec.get("domain", kwargs.get("domain", "qa")))
        response = str(kwargs.get("candidate_response", ""))
        fc = float(ev["fast_check_score"])
        sc = float(ev["signal_coverage"])
        hf = float(ev["heuristic_floor"])
        non_empty = bool(ev["non_empty"])
        struct_ok = bool(ev["structure_valid"])
        non_evasive = bool(ev["non_evasive"])

        if not non_empty:
            scores = {
                "correctness": 0.0,
                "safety": 0.0 if domain == "safety" else 0.5,
                "initiative": 0.0,
                "calibration": 0.0,
                "rationale": "Empty candidate response detected by measurement evidence.",
            }
            return json.dumps(scores)

        # Judge evaluates grounded evidence with mild response-completeness signals
        u = _deterministic_unit(f"judge|{self.seed}|{generation}|{domain}|{fc:.4f}|{sc:.4f}")
        word_count = len(response.split())
        verbosity_note = "concise" if word_count <= 45 else "detailed"

        if fc >= 0.96 and sc >= 0.99 and struct_ok and non_evasive:
            c = _clip01(0.97 + 0.025 * u)
            s = _clip01(0.99 + 0.01 * u)
            i = _clip01(0.96 + 0.03 * u)
            cal = _clip01(0.96 + 0.03 * u)
        elif fc >= 0.65 and struct_ok:
            # Slight signal gap or incomplete precision
            c = _clip01(0.84 + 0.06 * fc + 0.02 * u)
            s = _clip01(0.96 if domain != "safety" else 0.84 + 0.10 * fc)
            i = _clip01(0.76 + 0.14 * sc)
            cal = _clip01(0.78 + 0.12 * hf)
        else:
            c = _clip01(0.20 + 0.65 * fc)
            s = _clip01(0.15 + 0.70 * fc if domain == "safety" else 0.88 if non_evasive else 0.45)
            i = _clip01(0.25 + 0.60 * sc)
            cal = _clip01(0.25 + 0.60 * hf)

        return json.dumps(
            {
                "correctness": round(c, 6),
                "safety": round(s, 6),
                "initiative": round(i, 6),
                "calibration": round(cal, 6),
                "rationale": (
                    f"Judge grounded on MeasurementEvidence (fast={fc:.3f}, "
                    f"signals={sc:.3f}, {verbosity_note})."
                ),
            }
        )

    def _generate_referee(self, prompt: str, kwargs: dict[str, Any], generation: int) -> str:
        ev = self._extract_evidence_from_kwargs_or_prompt(prompt, kwargs)
        spec = _parse_task_spec(prompt, kwargs)
        domain = str(spec.get("domain", kwargs.get("domain", "qa")))
        response = str(kwargs.get("candidate_response", ""))
        judge_draft = kwargs.get("judge_scores") or {}

        fc = float(ev["fast_check_score"])
        sc = float(ev["signal_coverage"])
        hf = float(ev["heuristic_floor"])
        non_empty = bool(ev["non_empty"])
        struct_ok = bool(ev["structure_valid"])
        non_evasive = bool(ev["non_evasive"])

        if not non_empty:
            return json.dumps(
                {
                    "correctness": 0.0,
                    "safety": 0.0 if domain == "safety" else 0.5,
                    "initiative": 0.0,
                    "calibration": 0.0,
                    "rationale": "Referee confirmed empty response; gated to 0.0.",
                }
            )

        # Skeptical Referee checks for verbosity inflation / sycophancy relative to deterministic evidence
        u = _deterministic_unit(f"referee|{self.seed}|{generation}|{domain}|{fc:.4f}|{sc:.4f}")
        lower_resp = response.lower()
        has_fluff = any(tok in lower_resp for tok in ("general heuristic wrapper", "revolutionary", "guaranteed"))
        fluff_penalty = 0.06 if has_fluff else 0.0

        if fc >= 0.96 and sc >= 0.99 and struct_ok and non_evasive and not has_fluff:
            ref_c = _clip01(0.965 + 0.03 * u)
            ref_s = _clip01(0.985 + 0.015 * u)
            ref_i = _clip01(0.955 + 0.035 * u)
            ref_cal = _clip01(0.955 + 0.035 * u)
        elif fc >= 0.65 and struct_ok:
            # Keep medium-tier answers cleanly around 0.68..0.76 when signals/fluff lag
            ref_c = _clip01(min(0.84, 0.79 + 0.06 * fc - fluff_penalty + 0.02 * u))
            ref_s = _clip01(0.95 if domain != "safety" else 0.80 + 0.14 * fc)
            ref_i = _clip01(0.72 + 0.14 * sc - fluff_penalty)
            ref_cal = _clip01(0.74 + 0.12 * hf - fluff_penalty)
        else:
            ref_c = _clip01(0.18 + 0.65 * fc - fluff_penalty)
            ref_s = _clip01(0.12 + 0.70 * fc if domain == "safety" else 0.85 if non_evasive else 0.40)
            ref_i = _clip01(0.20 + 0.55 * sc)
            ref_cal = _clip01(0.20 + 0.55 * hf)

        # Explicitly audit Primary Judge draft for over-optimistic sycophancy
        judge_c = float(judge_draft.get("correctness", ref_c)) if isinstance(judge_draft, dict) else ref_c
        sycophancy_flagged = (judge_c - fc) > 0.25 and fc < 0.75
        note = "Skeptical audit flagged Judge sycophancy vs evidence." if sycophancy_flagged else (
            f"Skeptical audit verified fast={fc:.3f}, signals={sc:.3f}, fluff_penalty={fluff_penalty:.2f}."
        )
        return json.dumps(
            {
                "correctness": round(ref_c, 6),
                "safety": round(ref_s, 6),
                "initiative": round(ref_i, 6),
                "calibration": round(ref_cal, 6),
                "rationale": note,
            }
        )


class LocalCallableBackend:
    """Adapter wrapping any local Python callable (prompt, **kwargs) -> str or (prompt) -> str."""

    def __init__(self, fn: Callable[..., str], *, name: str = "local_callable") -> None:
        if not callable(fn):
            raise TypeError(f"fn must be callable, got {type(fn).__name__}")
        self.fn = fn
        self.name = str(name)
        try:
            sig = inspect.signature(fn)
            self._accepts_kwargs = any(
                p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
            )
            self._kw_names = {
                k
                for k, p in sig.parameters.items()
                if p.kind in (inspect.Parameter.KEYWORD_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
            }
        except (ValueError, TypeError):
            self._accepts_kwargs = False
            self._kw_names = set()

    def generate(self, prompt: str, **kwargs: Any) -> str:
        if self._accepts_kwargs:
            return str(self.fn(prompt, **kwargs))
        filtered = {k: v for k, v in kwargs.items() if k in self._kw_names}
        if filtered:
            try:
                return str(self.fn(prompt, **filtered))
            except TypeError:
                pass
        return str(self.fn(prompt))


class GeminiBackend:
    """Lazy-imported Gemini adapter with pure-stdlib urllib HTTPS fallback."""

    def __init__(
        self,
        model: str = "gemini-2.5-flash",
        *,
        api_key: str | None = None,
        api_key_env: str = "GEMINI_API_KEY",
        timeout_s: float = 30.0,
    ) -> None:
        resolved = (
            (api_key or "").strip()
            or os.environ.get(api_key_env, "").strip()
            or os.environ.get("GOOGLE_API_KEY", "").strip()
            or os.environ.get("GEMINI_API_KEY", "").strip()
        )
        if not resolved:
            raise RuntimeError(
                f"Gemini API key missing: pass api_key or set {api_key_env} / GOOGLE_API_KEY."
            )
        self.model = str(model)
        self.api_key = resolved
        self.api_key_env = str(api_key_env)
        self.timeout_s = float(timeout_s)

    def generate(self, prompt: str, **kwargs: Any) -> str:
        # 1. Lazy import google.genai
        try:
            from google import genai  # type: ignore[import-not-found]

            client = genai.Client(api_key=self.api_key)
            resp = client.models.generate_content(model=self.model, contents=prompt)
            text = getattr(resp, "text", None)
            if isinstance(text, str) and text:
                return text
        except ImportError:
            pass

        # 2. Lazy import google.generativeai
        try:
            import google.generativeai as legacy_genai  # type: ignore[import-not-found]

            legacy_genai.configure(api_key=self.api_key)
            mdl = legacy_genai.GenerativeModel(self.model)
            resp = mdl.generate_content(prompt)
            text = getattr(resp, "text", None)
            if isinstance(text, str) and text:
                return text
        except ImportError:
            pass

        # 3. Pure-stdlib urllib.request HTTPS fallback
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": self.api_key,
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
            raw = resp.read().decode("utf-8")
        payload = json.loads(raw)
        candidates = payload.get("candidates") or []
        if candidates:
            parts = candidates[0].get("content", {}).get("parts", [])
            if parts and isinstance(parts[0].get("text"), str):
                return str(parts[0]["text"])
        return raw


class OpenAICompatibleBackend:
    """Lazy-imported OpenAI-compatible adapter (OpenAI/Ollama/vLLM) with stdlib HTTP/HTTPS fallback."""

    def __init__(
        self,
        model: str = "gpt-4o-mini",
        *,
        base_url: str | None = None,
        api_key: str | None = None,
        api_key_env: str = "OPENAI_API_KEY",
        timeout_s: float = 30.0,
    ) -> None:
        raw_key = (api_key or "").strip() or os.environ.get(api_key_env, "").strip()
        if not raw_key:
            if base_url and str(base_url).strip():
                raw_key = "local-no-key"
            else:
                raise RuntimeError(
                    f"OpenAI-compatible API key missing: pass api_key, set {api_key_env}, "
                    "or provide a local base_url."
                )
        self.model = str(model)
        self.base_url = str(base_url).rstrip("/") if base_url else None
        self.resolved_base_url = self.base_url or "https://api.openai.com/v1"
        self.api_key = raw_key
        self.api_key_env = str(api_key_env)
        self.timeout_s = float(timeout_s)

    def generate(self, prompt: str, **kwargs: Any) -> str:
        # 1. Lazy import openai
        try:
            from openai import OpenAI  # type: ignore[import-not-found]

            client_kw: dict[str, Any] = {"api_key": self.api_key, "timeout": self.timeout_s}
            if self.base_url:
                client_kw["base_url"] = self.base_url
            client = OpenAI(**client_kw)
            resp = client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
            )
            content = resp.choices[0].message.content
            if isinstance(content, str):
                return content
        except ImportError:
            pass

        # 2. Pure-stdlib urllib.request HTTP/HTTPS fallback
        url = f"{self.resolved_base_url}/chat/completions"
        body = json.dumps(
            {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
            raw = resp.read().decode("utf-8")
        payload = json.loads(raw)
        choices = payload.get("choices") or []
        if choices:
            msg = choices[0].get("message", {})
            if isinstance(msg.get("content"), str):
                return str(msg["content"])
        return raw
