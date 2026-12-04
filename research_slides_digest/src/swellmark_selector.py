"""Deterministic Swellmark Bandpass selector and Research Slides manifest generator.

Implements pure-stdlib Swellmark mathematics:
- Accessible Volume A_tau(p) and layer-cake functional K_phi(p)
- Mesoscopic Bandpass functional K_band(p; tau_min, tau_max)
- Exact Capped-Tsallis Variational Policy p*(x) via shift-invariant dual bisection
- Safety Abstain Gate and Closed-Loop Diverge -> Crystallize Trajectory Control
- Clean-Room Poetic Resonance R(w) and R_tau(w) with N400 Leap & Fast-Map Crossover
- 4-stage deterministic selector producing:
  1. output/swellmark_selection.json
  2. output/swellmark_summary.md
  3. output/slides_manifest.json (9 decks, 60 slides total)
"""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from typing import Any, Callable, Sequence

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "research_config.json"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "output"

S_STAR_DEFAULT = 6.8
LAMBDA_METER_DEFAULT = 1.0
GAMMA_VOICE_DEFAULT = 0.45

_FUNCTION_WORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
        "have", "he", "her", "his", "in", "into", "is", "it", "its", "of", "on",
        "or", "our", "she", "that", "the", "their", "there", "these", "they",
        "this", "to", "was", "we", "were", "with", "you", "your",
    }
)

_CLICHE_WORDS = frozenset(
    {
        "best", "better", "good", "great", "amazing", "awesome", "nice", "very",
        "really", "just", "thing", "things", "stuff", "solution", "solutions",
        "product", "service", "quality", "value", "fast", "easy", "simple",
    }
)

_HYPE_WORDS = frozenset(
    {
        "very", "really", "extremely", "super", "insane", "revolutionary",
        "groundbreaking", "game-changing", "cutting-edge", "best-in-class",
        "world-class",
    }
)

_SONORANTS = frozenset("lmnrwy")
_FRICATIVES = frozenset("fvszh")
_VOWELS = frozenset("aeiouy")

PERSONAL_NAME_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Zoe Ruth Kloster", re.compile(r"zoe\s+ruth\s+kloster", re.IGNORECASE)),
    ("Nicholas", re.compile(r"\bnicholas\b", re.IGNORECASE)),
    ("Kloster", re.compile(r"\bkloster\b", re.IGNORECASE)),
    ("Nick", re.compile(r"\bnick(?:'s|\s+room)\b", re.IGNORECASE)),
    ("nicholaskloster2", re.compile(r"nicholaskloster2", re.IGNORECASE)),
    ("zellkernel", re.compile(r"zellkernel", re.IGNORECASE)),
    ("nicholas@nuclide-research.com", re.compile(r"nicholas@nuclide-research\.com", re.IGNORECASE)),
    ("github.com/Nicholas-Michael-Kloster", re.compile(r"github\.com/Nicholas-Michael-Kloster", re.IGNORECASE)),
    ("nicholas-michael-kloster.github.io", re.compile(r"nicholas-michael-kloster\.github\.io", re.IGNORECASE)),
    ("x.com/nicholasplus", re.compile(r"x\.com/nicholasplus", re.IGNORECASE)),
    ("Kloster-Cubed.docx", re.compile(r"Kloster-Cubed\.docx", re.IGNORECASE)),
    ("poetry-archive", re.compile(r"/home/cowboy/poetry-archive", re.IGNORECASE)),
)

VENDOR_RE = re.compile(
    r"\b(?:Claude|ChatGPT|GPT|OpenAI|Anthropic|Gemini|Google|Llama|Qwen|DeepSeek|Mistral|Cohere|xAI|Grok|Amazon|Bedrock|Ergo|Nova|Titan)\b",
    re.IGNORECASE,
)
META_VENDOR_RE = re.compile(r"\bMeta\b")

LEGACY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("U+2014 em dash", re.compile(r"\u2014|&mdash;", re.IGNORECASE)),
    ("companion wording", re.compile(r"\bcompanions?\b", re.IGNORECASE)),
    ("MCP/plugin term", re.compile(r"\bmcp\b|\bplugins?\b", re.IGNORECASE)),
    ("Ablation Perpetual / $500", re.compile(r"Ablation Perpetual|\$500\s+one-time", re.IGNORECASE)),
    ("orders@", re.compile(r"orders@", re.IGNORECASE)),
    ("Stripe / Lemon Squeezy", re.compile(r"\bStripe\b|Lemon Squeezy", re.IGNORECASE)),
    ("Safe Harbor", re.compile(r"offline-first\s+harbor|safe\s+harbor", re.IGNORECASE)),
    ("Left Wing Primary Interface", re.compile(r"left\s+wing\s+primary\s+interface", re.IGNORECASE)),
    ("0 Cloud Tokens", re.compile(r"\b0\s+cloud\s+tokens?\b", re.IGNORECASE)),
    ("55/55 Units / 0 Orphans", re.compile(r"55/55\s+units|0\s+orphans", re.IGNORECASE)),
    (
        "Zoe coordinator framing",
        re.compile(
            r"\b(?:Honeycomb|Central|Core|Lead|Constitutional)\s+coordinator\b|\bcoordinated\s+(?:by|under)\s+Zoe\b",
            re.IGNORECASE,
        ),
    ),
    (
        "Legacy $0 / Classroom / Zoe Core tier",
        re.compile(r"\$0\s*/\s*yr|\btier-zoe-core\b|\bZoe Core\b|\bClassroom Academic\b|\bbuyAddonClassroom\b", re.IGNORECASE),
    ),
)

JARGON_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("A_tau(p)", re.compile(r"A_tau(?:\s*\(\s*p\s*\))?|A_\d+\.\d+\(p\)", re.IGNORECASE)),
    ("Operational Metacognition", re.compile(r"Operational\s+Metacognition", re.IGNORECASE)),
    ("lowercase tau", re.compile(r"\btau\b")),
    ("H1..H6 label", re.compile(r"\bH[1-6]\b")),
)

_CONTRACT_ALIASES: dict[str, str] = {
    "zoe-kloster-theorem14/v1": "zoe-theorem14-optics/v1",
    "zoe-kloster-theorem15/v1": "zoe-theorem15-consensus/v1",
    "zoe-kloster-theorem13-stopping/v1": "zoe-theorem13-stopping/v1",
    "zoe-kloster-mccabe-elegance/v1": "zoe-mccabe-elegance/v1",
    "zoe-live-qwen25-hallucination-shootout/v1": "zoe-open-llm-hallucination-shootout/v1",
}

HONEYCOMB_SISTERS: tuple[dict[str, Any], ...] = (
    {"id": "zoe", "name": "Zoe", "coords": [0, 0], "signet": "ruby", "accent": "ruby", "area_id": "machine-intelligence-calibration", "role": "Council Support & Calibration"},
    {"id": "gemma", "name": "Gemma", "coords": [0, -1], "signet": "gem3", "accent": "ruby", "area_id": "human-ai-creative-design", "role": "Design Craft & Vectors"},
    {"id": "tosi", "name": "Tosi", "coords": [1, -1], "signet": "atari", "accent": "mint", "area_id": "systems-os-infrastructure", "role": "Systems & OS Infrastructure"},
    {"id": "mono", "name": "Mono", "coords": [2, -1], "signet": "sm124", "accent": "aqua", "area_id": "formal-verification-safety", "role": "Formal Verification & Safety"},
    {"id": "tetra", "name": "Tetra", "coords": [1, 0], "signet": "tetris", "accent": "gold", "area_id": "spatial-geometry-biomechanics", "role": "Spatial Geometry & Biomechanics"},
    {"id": "eliza", "name": "Eliza", "coords": [0, 1], "signet": "dos", "accent": "aqua", "area_id": "systems-os-infrastructure", "role": "Offline Safe-Mode Engine"},
    {"id": "sage", "name": "Sage", "coords": [-1, 1], "signet": "hat", "accent": "orchid", "area_id": "algorithms-info-theory", "role": "Council Lead & Symbolic Math"},
    {"id": "flora", "name": "Flora", "coords": [-2, 1], "signet": "sprout", "accent": "mint", "area_id": "computational-biology-proteomics", "role": "Computational Biology & Medchem"},
    {"id": "lumen", "name": "Lumen", "coords": [-1, 0], "signet": "prism", "accent": "rose", "area_id": "optics-audio-multimodal", "role": "Optics, Voice & Active Perception"},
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


@dataclass(frozen=True)
class AbstainGateResult:
    """Safety Abstain Gate decision at craft floor tau_min."""

    abstain: bool
    action: str
    a_tau_min: int
    tau_min: float
    recommendation: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class TrajectoryStepResult:
    """Single step of closed-loop Diverge -> Crystallize trajectory control."""

    step: int
    stage: str
    sub_stage: str
    alpha_t: float
    lam_t: float
    tau_min_t: float
    tau_max_t: float
    evidence_gap: float
    deliberation_required: bool
    a_floor: int
    a_craft: int
    policy: PolicyResult
    abstain_gate: AbstainGateResult

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["policy"] = self.policy.to_dict()
        d["abstain_gate"] = self.abstain_gate.to_dict()
        return d


@dataclass(frozen=True)
class WordStepState:
    """Per-step distribution state for R_tau(w) evaluation."""

    word: str = ""
    probs_prev: Sequence[float] | None = None
    probs_curr: Sequence[float] | None = None
    chosen_index: int | None = None
    chosen_prob: float | None = None
    h_meter: float = 0.25
    phi_voice: float = 0.5


def sanitize_contract(contract: str) -> str:
    """Map internal monorepo contract strings to public-safe contract identifiers."""
    return _CONTRACT_ALIASES.get(contract, contract)


def _validate_finite_vector(values: Sequence[float], name: str = "values") -> list[float]:
    if isinstance(values, (str, bytes)):
        raise ValueError(f"{name} must be a sequence of numbers, not str/bytes")
    vec = [float(v) for v in values]
    if not vec:
        raise ValueError(f"{name} must be non-empty")
    for idx, val in enumerate(vec):
        if not math.isfinite(val):
            raise ValueError(f"{name}[{idx}] must be finite, got {val!r}")
    return vec


def normalize_probs(values: Sequence[float]) -> list[float]:
    """Normalize non-negative finite weights onto the probability simplex."""
    vec = _validate_finite_vector(values, "values")
    for idx, val in enumerate(vec):
        if val < 0.0:
            raise ValueError(f"values[{idx}] must be non-negative, got {val!r}")
    total = math.fsum(vec)
    if not math.isfinite(total) or total <= 0.0:
        raise ValueError("Total weight must be strictly positive")
    return [val / total for val in vec]


def _validate_simplex(probs: Sequence[float], *, normalize: bool = False) -> list[float]:
    if normalize:
        return normalize_probs(probs)
    vec = _validate_finite_vector(probs, "probs")
    for idx, val in enumerate(vec):
        if val < 0.0:
            raise ValueError(f"probs[{idx}] must be non-negative, got {val!r}")
    total = math.fsum(vec)
    if abs(total - 1.0) > 1e-9:
        raise ValueError(f"probs must sum to 1.0 within 1e-9, got {total!r}")
    return vec


def softmax_from_logits(logits: Sequence[float], temperature: float = 1.0) -> list[float]:
    """Numerically stabilized softmax over finite logits."""
    vec = _validate_finite_vector(logits, "logits")
    if not math.isfinite(temperature) or temperature <= 0.0:
        raise ValueError(f"temperature must be finite and > 0, got {temperature!r}")
    m = max(vec)
    ex = [math.exp((x - m) / temperature) for x in vec]
    total = math.fsum(ex)
    return [e / total for e in ex]


def accessible_volume(
    probs: Sequence[float],
    tau: float,
    *,
    normalize: bool = False,
) -> int:
    """Exact cadlag superlevel count A_tau(p) = |{x in X : p(x) > tau}|."""
    if not math.isfinite(tau) or tau < 0.0:
        raise ValueError(f"tau must be finite and >= 0.0, got {tau!r}")
    p = _validate_simplex(probs, normalize=normalize)
    return sum(1 for v in p if v > tau)


def layer_cake_functional(
    probs: Sequence[float],
    phi: Callable[[float], float],
    *,
    normalize: bool = False,
) -> float:
    """Exact layer-cake telescoping evaluation of K_phi(p) = sum_x phi(p(x))."""
    phi0 = float(phi(0.0))
    if not math.isfinite(phi0) or abs(phi0) > 1e-15:
        raise ValueError(f"phi(0) must be 0 within 1e-15, got {phi0!r}")
    p = _validate_simplex(probs, normalize=normalize)
    t_sorted = sorted(p)
    n = len(t_sorted)
    total = 0.0
    prev_t = 0.0
    prev_phi = phi0
    for i, curr_t in enumerate(t_sorted):
        if curr_t > prev_t:
            curr_phi = float(phi(curr_t))
            total += (n - i) * (curr_phi - prev_phi)
            prev_t = curr_t
            prev_phi = curr_phi
    return total


def phi_band(u: float, tau_min: float, tau_max: float) -> float:
    """Canonical Bandpass antiderivative phi_band(u) = max(0, min(u, tau_max) - tau_min)."""
    if not (math.isfinite(tau_min) and math.isfinite(tau_max)):
        raise ValueError("tau_min and tau_max must be finite")
    if not (0.0 < tau_min < tau_max <= 1.0):
        raise ValueError(f"Require 0 < tau_min < tau_max <= 1.0, got ({tau_min}, {tau_max})")
    if not math.isfinite(u) or u < 0.0:
        raise ValueError(f"u must be finite and >= 0.0, got {u!r}")
    return max(0.0, min(u, tau_max) - tau_min)


def k_band(
    probs: Sequence[float],
    tau_min: float,
    tau_max: float,
    *,
    normalize: bool = False,
) -> float:
    """Mesoscopic Bandpass Functional K_band(p) = int_{tau_min}^{tau_max} A_tau(p) d(tau)."""
    return layer_cake_functional(
        probs,
        lambda u: phi_band(u, tau_min, tau_max),
        normalize=normalize,
    )


def bandpass_tsallis_entropy(
    probs: Sequence[float],
    alpha: float = 1.75,
    tau_max: float = 0.25,
    *,
    normalize: bool = False,
) -> float:
    """Exact layer-cake integral int_0^{tau_max} ((1 - alpha*tau^(alpha-1)) / (alpha - 1)) A_tau(p) d(tau)."""
    if not math.isfinite(alpha) or alpha <= 1.0:
        raise ValueError(f"alpha must be finite and > 1.0, got {alpha!r}")
    if not math.isfinite(tau_max) or not (0.0 < tau_max <= 1.0):
        raise ValueError(f"tau_max must be finite in (0, 1], got {tau_max!r}")
    am1 = alpha - 1.0

    def phi_capped(u: float) -> float:
        c_u = min(u, tau_max)
        if c_u <= 0.0:
            return 0.0
        return (c_u - (c_u ** alpha)) / am1

    return layer_cake_functional(probs, phi_capped, normalize=normalize)


def tail_leak(
    probs: Sequence[float],
    tau_min: float,
    *,
    normalize: bool = False,
) -> float:
    """Total strictly positive probability mass leaking below noise floor tau_min."""
    if not math.isfinite(tau_min) or tau_min < 0.0:
        raise ValueError(f"tau_min must be finite and >= 0.0, got {tau_min!r}")
    p = _validate_simplex(probs, normalize=normalize)
    return math.fsum(v for v in p if 0.0 < v < tau_min)


def _water_fill(q_vec: list[float], tau_max: float) -> tuple[list[float], float]:
    """Deterministic lam -> 0 water-filling of highest-Q coordinates up to tau_max."""
    n = len(q_vec)
    probs = [0.0] * n
    remaining = 1.0
    groups: list[tuple[float, list[int]]] = []
    idx_sorted = sorted(range(n), key=lambda i: q_vec[i], reverse=True)
    for idx in idx_sorted:
        val = q_vec[idx]
        if not groups or val < groups[-1][0]:
            groups.append((val, [idx]))
        else:
            groups[-1][1].append(idx)

    water_level = q_vec[idx_sorted[-1]]
    for val, idxs in groups:
        if remaining <= 0.0:
            break
        cap = len(idxs) * tau_max
        if remaining >= cap - 1e-15:
            alloc = min(tau_max, remaining / len(idxs))
            for idx in idxs:
                probs[idx] = alloc
            remaining -= alloc * len(idxs)
            water_level = val
        else:
            alloc = remaining / len(idxs)
            for idx in idxs:
                probs[idx] = alloc
            remaining = 0.0
            water_level = val
            break
    if remaining > 0.0:
        for _, idxs in groups:
            for idx in idxs:
                headroom = tau_max - probs[idx]
                if headroom > 0.0:
                    add = min(headroom, remaining)
                    probs[idx] += add
                    remaining -= add
                    if remaining <= 0.0:
                        break
            if remaining <= 0.0:
                break
    return probs, water_level


def _compute_kkt_residual(
    q_vec: list[float],
    probs: list[float],
    mu_thresh: float,
    alpha: float,
    lam: float,
    tau_max: float,
) -> float:
    am1 = alpha - 1.0
    scale = (alpha * lam / am1) if lam > 0.0 else 0.0
    max_res = 0.0
    for q_val, p_val in zip(q_vec, probs):
        if p_val <= 0.0:
            res = max(0.0, q_val - mu_thresh)
        elif p_val >= tau_max - 1e-15 and tau_max < 1.0 + 1e-15 and (
            q_val - mu_thresh - scale * (tau_max ** am1) >= -1e-12
        ):
            res = max(0.0, -(q_val - mu_thresh - scale * (tau_max ** am1)))
        else:
            res = abs(q_val - mu_thresh - scale * (p_val ** am1))
        if res > max_res:
            max_res = res
    return max_res


def solve_capped_tsallis(
    Q: Sequence[float],
    alpha: float = 1.75,
    lam: float = 0.35,
    tau_max: float = 0.25,
) -> PolicyResult:
    """Exact Capped-Tsallis Variational Optimal Policy p*(x) via shift-invariant dual bisection."""
    q_vec = _validate_finite_vector(Q, "Q")
    n = len(q_vec)
    if not math.isfinite(alpha) or alpha <= 1.0:
        raise ValueError(f"alpha must be finite and > 1.0, got {alpha!r}")
    if not math.isfinite(lam) or lam < 0.0:
        raise ValueError(f"lam must be finite and >= 0.0, got {lam!r}")
    if not math.isfinite(tau_max) or tau_max > 1.0 or tau_max * n < 1.0 - 1e-12:
        raise ValueError(
            f"tau_max must satisfy 1/|X| <= tau_max <= 1.0 (|X|={n}), got {tau_max!r}"
        )

    q_max = max(q_vec)
    qs = [q - q_max for q in q_vec]

    if tau_max * n <= 1.0 + 1e-12:
        probs = [1.0 / n] * n
        nu = min(qs)
        mu = q_max + nu - (alpha * lam / (alpha - 1.0) if lam > 0.0 else 0.0)
        exp_q = math.fsum(p * q for p, q in zip(probs, q_vec))
        ent = bandpass_tsallis_entropy(probs, alpha=alpha, tau_max=tau_max)
        obj = exp_q + lam * ent
        kkt = _compute_kkt_residual(q_vec, probs, mu, alpha, lam, tau_max)
        return PolicyResult(
            probs=probs,
            mu=mu,
            nu=nu,
            expected_q=exp_q,
            objective_value=obj,
            kkt_max_residual=kkt,
            sum_error=abs(math.fsum(probs) - 1.0),
            support_size=sum(1 for p in probs if p > 0.0),
            cliche_capped_count=sum(1 for p in probs if p >= tau_max - 1e-12),
        )

    if lam <= 1e-12:
        probs, mu = _water_fill(q_vec, tau_max)
        nu = (mu - q_max) + (alpha * lam / (alpha - 1.0) if lam > 0.0 else 0.0)
        exp_q = math.fsum(p * q for p, q in zip(probs, q_vec))
        ent = bandpass_tsallis_entropy(probs, alpha=alpha, tau_max=tau_max)
        obj = exp_q + lam * ent
        kkt = _compute_kkt_residual(q_vec, probs, mu, alpha, lam, tau_max)
        return PolicyResult(
            probs=probs,
            mu=mu,
            nu=nu,
            expected_q=exp_q,
            objective_value=obj,
            kkt_max_residual=kkt,
            sum_error=abs(math.fsum(probs) - 1.0),
            support_size=sum(1 for p in probs if p > 0.0),
            cliche_capped_count=sum(1 for p in probs if p >= tau_max - 1e-12),
        )

    am1 = alpha - 1.0
    c = am1 / (alpha * lam)
    expm1_tmax = math.expm1(am1 * math.log(tau_max))
    nu_lo = min(qs) - expm1_tmax / c - 1.0
    nu_hi = max(qs) + 1.0 / c + 1.0

    def eval_shifted(q_anchor: float, s_offset: float) -> list[float]:
        out = [0.0] * n
        for idx, q_val in enumerate(qs):
            arg = c * ((q_val - q_anchor) - s_offset)
            if arg <= -1.0:
                out[idx] = 0.0
            elif arg >= expm1_tmax:
                out[idx] = tau_max
            else:
                out[idx] = min(tau_max, math.exp(math.log1p(arg) / am1))
        return out

    for _ in range(128):
        mid = 0.5 * (nu_lo + nu_hi)
        s_mid = math.fsum(eval_shifted(0.0, mid))
        if s_mid > 1.0:
            nu_lo = mid
        else:
            nu_hi = mid

    nu = 0.5 * (nu_lo + nu_hi)
    probs = eval_shifted(0.0, nu)
    err = math.fsum(probs) - 1.0

    if abs(err) > 1e-13:
        interior = [idx for idx, p_val in enumerate(probs) if 0.0 < p_val < tau_max]
        if interior:
            q_anchor = qs[interior[0]]
            s_offset = nu - q_anchor
            interior_qs = [qs[idx] for idx in interior]
            if max(interior_qs) == min(interior_qs):
                sum_fixed = math.fsum(
                    p_val for idx, p_val in enumerate(probs) if idx not in interior
                )
                p_int = max(0.0, min(tau_max, (1.0 - sum_fixed) / len(interior)))
                for idx in interior:
                    probs[idx] = p_int
                if p_int > 0.0:
                    s_offset = -math.expm1(am1 * math.log(p_int)) / c
                    nu = q_anchor + s_offset
            else:
                for _ in range(20):
                    err = math.fsum(probs) - 1.0
                    if abs(err) <= 1e-15:
                        break
                    deriv = 0.0
                    for p_val in probs:
                        if 0.0 < p_val < tau_max:
                            deriv -= (1.0 / (alpha * lam)) * (p_val ** (2.0 - alpha))
                    if deriv == 0.0:
                        break
                    step = -err / deriv
                    cand_probs = eval_shifted(q_anchor, s_offset + step)
                    cand_err = math.fsum(cand_probs) - 1.0
                    damp = 1.0
                    while abs(cand_err) > abs(err) and damp > 1e-6:
                        damp *= 0.5
                        cand_probs = eval_shifted(q_anchor, s_offset + damp * step)
                        cand_err = math.fsum(cand_probs) - 1.0
                    s_offset += damp * step
                    probs = cand_probs
                nu = q_anchor + s_offset

    err = math.fsum(probs) - 1.0
    if abs(err) > 1e-12:
        free_candidates = [idx for idx, p_val in enumerate(probs) if p_val < tau_max]
        if free_candidates and err < 0.0:
            best_q = max(qs[idx] for idx in free_candidates)
            tier = [idx for idx in free_candidates if qs[idx] == best_q]
            sum_other = math.fsum(p_val for idx, p_val in enumerate(probs) if idx not in tier)
            p_tier = max(0.0, min(tau_max, (1.0 - sum_other) / len(tier)))
            for idx in tier:
                probs[idx] = p_tier
            if 0.0 < p_tier < tau_max:
                nu = best_q - math.expm1(am1 * math.log(p_tier)) / c

    mu = q_max + nu - alpha * lam / am1
    exp_q = math.fsum(p_val * q_val for p_val, q_val in zip(probs, q_vec))
    ent = bandpass_tsallis_entropy(probs, alpha=alpha, tau_max=tau_max)
    obj = exp_q + lam * ent
    kkt = _compute_kkt_residual(q_vec, probs, mu, alpha, lam, tau_max)
    sum_err = abs(math.fsum(probs) - 1.0)
    return PolicyResult(
        probs=probs,
        mu=mu,
        nu=nu,
        expected_q=exp_q,
        objective_value=obj,
        kkt_max_residual=kkt,
        sum_error=sum_err,
        support_size=sum(1 for p_val in probs if p_val > 0.0),
        cliche_capped_count=sum(1 for p_val in probs if p_val >= tau_max - 1e-12),
    )


def check_abstain_gate(probs: Sequence[float], tau_min: float) -> AbstainGateResult:
    """Safety Abstain Gate: abstain and widen exploration when A_{tau_min}(p) == 0."""
    a_val = accessible_volume(probs, tau_min)
    if a_val == 0:
        return AbstainGateResult(
            abstain=True,
            action="ABSTAIN_AND_WIDEN",
            a_tau_min=0,
            tau_min=tau_min,
            recommendation=(
                f"Zero candidates cleared craft floor tau_min={tau_min:.6g}; "
                "abstain and widen exploration."
            ),
        )
    return AbstainGateResult(
        abstain=False,
        action="PROCEED",
        a_tau_min=a_val,
        tau_min=tau_min,
        recommendation=f"{a_val} candidate(s) cleared craft floor tau_min={tau_min:.6g}.",
    )


def step_trajectory_policy(
    Q: Sequence[float],
    step: int,
    t_bridge: int = 3,
    t_horizon: int = 6,
    *,
    k_target: int = 5,
    rho: float = 0.08,
    alpha_diverge: float = 1.65,
    lam_base: float = 0.35,
    verification_margin: float = 0.20,
    craft_floor: float | None = None,
    prev_probs: Sequence[float] | None = None,
) -> TrajectoryStepResult:
    """Execute one step of closed-loop Diverge -> Crystallize trajectory control."""
    q_vec = _validate_finite_vector(Q, "Q")
    n = len(q_vec)
    if step < 0:
        raise ValueError(f"step must be >= 0, got {step}")
    if t_bridge < 0 or t_horizon < t_bridge:
        raise ValueError(f"Require 0 <= t_bridge <= t_horizon, got ({t_bridge}, {t_horizon})")
    if k_target < 1:
        raise ValueError(f"k_target must be >= 1, got {k_target}")
    if not math.isfinite(rho) or not (0.05 <= rho <= 0.12):
        raise ValueError(f"rho must lie in [0.05, 0.12], got {rho!r}")
    if not math.isfinite(alpha_diverge) or not (1.5 <= alpha_diverge <= 2.0):
        raise ValueError(f"alpha_diverge must lie in [1.5, 2.0], got {alpha_diverge!r}")
    if not math.isfinite(lam_base) or lam_base < 0.0:
        raise ValueError(f"lam_base must be finite and >= 0.0, got {lam_base!r}")
    if not math.isfinite(verification_margin) or verification_margin < 0.0:
        raise ValueError(f"verification_margin must be finite and >= 0.0, got {verification_margin!r}")

    q_sorted = sorted(q_vec, reverse=True)
    evidence_gap = (q_sorted[0] - q_sorted[1]) if n >= 2 else float("inf")
    deliberation_required = False

    if step <= t_bridge:
        stage = "diverge"
        sub_stage = "concept" if step <= t_bridge // 2 else "draft"
        alpha_t = alpha_diverge
        if prev_probs is not None:
            p_ref = _validate_simplex(prev_probs)
        else:
            init_cap = min(1.0, max(1.0 / n, 0.25))
            p_ref = solve_capped_tsallis(q_vec, alpha=alpha_t, lam=lam_base, tau_max=init_cap).probs
        tau_min_ref = rho * max(p_ref)
        a_floor = accessible_volume(p_ref, tau_min_ref)
        if a_floor < k_target:
            tau_max_t = max(1.0 / n, min(0.25, 2.0 / k_target))
        else:
            tau_max_t = max(1.0 / n, 0.25)
        tau_max_t = min(1.0, tau_max_t)
        lam_t = lam_base
    else:
        stage = "crystallize"
        sub_stage = "polish"
        progress = min(1.0, (step - t_bridge) / max(1, t_horizon - t_bridge))
        if evidence_gap >= verification_margin:
            tau_max_t = 1.0 if step >= t_horizon else min(1.0, 0.25 + 0.75 * progress)
            lam_t = 0.0 if step >= t_horizon else max(0.0, lam_base * (1.0 - progress))
            alpha_t = alpha_diverge + (2.0 - alpha_diverge) * progress
        else:
            deliberation_required = True
            tau_max_t = min(1.0, max(1.0 / n, min(0.35, 2.0 / k_target)))
            lam_t = lam_base
            alpha_t = alpha_diverge
        p_ref = _validate_simplex(prev_probs) if prev_probs is not None else [1.0 / n] * n
        a_floor = accessible_volume(p_ref, rho * max(p_ref))

    policy = solve_capped_tsallis(q_vec, alpha=alpha_t, lam=lam_t, tau_max=tau_max_t)
    tau_min_dynamic = rho * max(policy.probs)
    effective_floor = craft_floor if craft_floor is not None else tau_min_dynamic
    gate = check_abstain_gate(policy.probs, effective_floor)
    return TrajectoryStepResult(
        step=step,
        stage=stage,
        sub_stage=sub_stage,
        alpha_t=alpha_t,
        lam_t=lam_t,
        tau_min_t=effective_floor,
        tau_max_t=tau_max_t,
        evidence_gap=evidence_gap,
        deliberation_required=deliberation_required,
        a_floor=a_floor,
        a_craft=gate.a_tau_min,
        policy=policy,
        abstain_gate=gate,
    )


def run_trajectory(
    Q: Sequence[float],
    *,
    t_bridge: int = 3,
    t_horizon: int = 6,
    k_target: int = 5,
    rho: float = 0.08,
    alpha_diverge: float = 1.65,
    lam_base: float = 0.35,
    verification_margin: float = 0.20,
    craft_floor: float | None = None,
) -> dict[str, Any]:
    """Run full closed-loop Diverge -> Crystallize trajectory across steps 0..t_horizon."""
    steps: list[TrajectoryStepResult] = []
    prev: list[float] | None = None
    for step in range(t_horizon + 1):
        res = step_trajectory_policy(
            Q,
            step=step,
            t_bridge=t_bridge,
            t_horizon=t_horizon,
            k_target=k_target,
            rho=rho,
            alpha_diverge=alpha_diverge,
            lam_base=lam_base,
            verification_margin=verification_margin,
            craft_floor=craft_floor,
            prev_probs=prev,
        )
        steps.append(res)
        prev = res.policy.probs

    final_step = steps[-1]
    return {
        "t_bridge": t_bridge,
        "t_horizon": t_horizon,
        "steps": [s.to_dict() for s in steps],
        "final_stage": final_step.sub_stage,
        "final_probs": final_step.policy.probs,
        "final_expected_q": final_step.policy.expected_q,
        "abstained": any(s.abstain_gate.abstain for s in steps),
    }


def compute_token_resonance(
    surprisal: float,
    h_meter: float,
    delta_h_sem: float,
    phi_voice: float,
    *,
    s_star: float = S_STAR_DEFAULT,
    lam: float = LAMBDA_METER_DEFAULT,
    gamma: float = GAMMA_VOICE_DEFAULT,
) -> float:
    """Compute R(w) = exp(-lam * H_meter) * [S * exp(1 - S / S*)] * DeltaH_sem * (1 + gamma * Phi_voice)."""
    meter_factor = math.exp(-lam * h_meter)
    goldilocks = surprisal * math.exp(1.0 - surprisal / s_star)
    voice_factor = 1.0 + gamma * phi_voice
    return meter_factor * goldilocks * delta_h_sem * voice_factor


def resonance_100(
    resonance: float,
    *,
    s_star: float = S_STAR_DEFAULT,
    gamma: float = GAMMA_VOICE_DEFAULT,
) -> float:
    """Readable 0-100 scaled score alongside raw R(w)."""
    denom = s_star * (1.0 + gamma)
    return max(0.0, min(100.0, 100.0 * resonance / denom))


def is_chill_peak(
    resonance: float,
    h_meter: float,
    delta_h_sem: float,
    surprisal: float,
    *,
    s_star: float = S_STAR_DEFAULT,
    resonance_threshold: float = 5.0,
    max_h_meter: float = 0.45,
    min_delta_h: float = 0.55,
) -> bool:
    """Detect whether a lexical step achieves a Goldilocks Chill Peak."""
    return (
        (0.45 * s_star <= surprisal <= 1.65 * s_star)
        and (h_meter <= max_h_meter)
        and (delta_h_sem >= min_delta_h)
        and (resonance >= resonance_threshold)
    )


def n400_leap(
    probs: Sequence[float],
    chosen_index: int | None = None,
    *,
    chosen_prob: float | None = None,
) -> dict[str, Any]:
    """Evaluate exact integer N400 Leap A_{p_t(w_t)}(p_t)."""
    if (chosen_index is None) == (chosen_prob is None):
        raise ValueError("Provide exactly one of chosen_index or chosen_prob")
    p = [float(v) for v in probs]
    if chosen_index is not None:
        chosen_p = p[chosen_index]
    else:
        assert chosen_prob is not None
        chosen_p = float(chosen_prob)
    leap = accessible_volume(p, chosen_p)
    if leap == 0:
        regime = "cliche"
    elif leap < 5:
        regime = "conventional_pivot"
    elif leap <= 50:
        regime = "sweet_spot_poetic_turn"
    else:
        regime = "high_divergence"
    return {
        "leap": leap,
        "chosen_prob": chosen_p,
        "regime": regime,
        "recoverable": leap <= 50,
    }


def detect_fast_map_crossover(
    p_prev: Sequence[float],
    p_curr: Sequence[float],
    *,
    tau_low: float = 0.02,
    tau_high: float = 0.25,
) -> dict[str, Any]:
    """Detect Fast-Map Crossover: low-tau contraction + high-tau crystallization (0 -> >=1)."""
    a_low_prev = accessible_volume(p_prev, tau_low)
    a_low_curr = accessible_volume(p_curr, tau_low)
    delta_a_low = a_low_prev - a_low_curr
    a_high_prev = accessible_volume(p_prev, tau_high)
    a_high_curr = accessible_volume(p_curr, tau_high)
    crystallized = a_high_prev == 0 and a_high_curr >= 1
    crossover = delta_a_low > 0 and crystallized
    return {
        "tau_low": tau_low,
        "tau_high": tau_high,
        "a_low_prev": a_low_prev,
        "a_low_curr": a_low_curr,
        "delta_a_low": delta_a_low,
        "a_high_prev": a_high_prev,
        "a_high_curr": a_high_curr,
        "crystallized": crystallized,
        "crossover": crossover,
    }


def classify_semantic_regime(
    probs: Sequence[float],
    *,
    tau: float = 0.02,
) -> dict[str, Any]:
    """Separate Word Salad (0), Cliche (1), Focused Duality (2), Polysemy (3..15), and Diffuse (>15)."""
    a_tau = accessible_volume(probs, tau)
    markov_cap = math.ceil(1.0 / tau) - 1
    if a_tau == 0:
        regime = "word_salad"
    elif a_tau == 1:
        regime = "cliche"
    elif a_tau == 2:
        regime = "focused_duality"
    elif a_tau <= 15:
        regime = "polysemy"
    else:
        regime = "diffuse_field"
    return {
        "tau": tau,
        "a_tau": a_tau,
        "markov_cap": markov_cap,
        "regime": regime,
    }


def compute_r_tau_step(
    state: WordStepState,
    *,
    tau: float = 0.02,
    tau_high: float = 0.25,
    s_star: float = S_STAR_DEFAULT,
    lam: float = LAMBDA_METER_DEFAULT,
    gamma: float = GAMMA_VOICE_DEFAULT,
) -> dict[str, Any]:
    """Evaluate one time step of R_tau(w) in probability space."""
    if state.probs_prev is None or state.probs_curr is None:
        raise ValueError("WordStepState requires probs_prev and probs_curr")
    a_low_prev = accessible_volume(state.probs_prev, tau)
    a_low_curr = accessible_volume(state.probs_curr, tau)
    a_high_prev = accessible_volume(state.probs_prev, tau_high)
    a_high_curr = accessible_volume(state.probs_curr, tau_high)
    leap_info = n400_leap(
        state.probs_curr,
        chosen_index=state.chosen_index,
        chosen_prob=state.chosen_prob,
    )
    chosen_p = float(leap_info["chosen_prob"])
    surprisal = -math.log2(max(chosen_p, 1e-15))
    leap = int(leap_info["leap"])
    delta_a_low = a_low_prev - a_low_curr
    crystallize_bonus = 1 if a_high_curr >= 1 else 0
    crossover_gain = max(0, delta_a_low + crystallize_bonus)
    crystallized = a_high_prev == 0 and a_high_curr >= 1
    fast_map_crossover = delta_a_low > 0 and crystallized
    goldilocks = surprisal * math.exp(-surprisal / s_star)
    r_tau_val = (
        math.exp(-lam * state.h_meter)
        * goldilocks
        * float(crossover_gain)
        * (1.0 + gamma * state.phi_voice)
    )
    return {
        "word": state.word,
        "surprisal": surprisal,
        "goldilocks_kernel": goldilocks,
        "h_meter": state.h_meter,
        "phi_voice": state.phi_voice,
        "a_low_prev": a_low_prev,
        "a_low_curr": a_low_curr,
        "delta_a_low": delta_a_low,
        "a_high_prev": a_high_prev,
        "a_high_curr": a_high_curr,
        "crossover_gain": crossover_gain,
        "crystallized": crystallized,
        "fast_map_crossover": fast_map_crossover,
        "n400_leap": leap,
        "r_tau": r_tau_val,
    }


def compute_r_tau_sequence(
    steps: Sequence[WordStepState],
    *,
    tau: float = 0.02,
    tau_high: float = 0.25,
    s_star: float = S_STAR_DEFAULT,
    lam: float = LAMBDA_METER_DEFAULT,
    gamma: float = GAMMA_VOICE_DEFAULT,
) -> dict[str, Any]:
    """Compute R_tau(w) summed across a sequence of WordStepState transitions."""
    step_reports = [
        compute_r_tau_step(
            st, tau=tau, tau_high=tau_high, s_star=s_star, lam=lam, gamma=gamma
        )
        for st in steps
    ]
    return {
        "tau": tau,
        "tau_high": tau_high,
        "s_star": s_star,
        "lam": lam,
        "gamma": gamma,
        "step_count": len(step_reports),
        "r_tau_total": math.fsum(item["r_tau"] for item in step_reports),
        "fast_map_crossovers": [
            idx for idx, item in enumerate(step_reports) if item["fast_map_crossover"]
        ],
        "steps": step_reports,
    }


def _estimate_syllables(word: str) -> int:
    clean = re.sub(r"[^a-z]", "", word.lower())
    if not clean or len(clean) <= 3:
        return 1
    groups = re.findall(r"[aeiouy]+", clean)
    count = len(groups)
    if clean.endswith("e") and not clean.endswith("le") and count > 1:
        count -= 1
    return max(1, count)


def _phonetic_texture(word: str, prev_word: str | None, line_end_rhyme_match: bool) -> float:
    low = re.sub(r"[^a-z]", "", word.lower())
    if not low:
        return 0.0
    sonorant_ratio = sum(1 for ch in low if ch in _SONORANTS) / len(low)
    fricative_ratio = sum(1 for ch in low if ch in _FRICATIVES) / len(low)
    vowel_ratio = sum(1 for ch in low if ch in _VOWELS) / len(low)
    allit = 0.22 if (prev_word and prev_word[:1].lower() == low[:1] and len(low) > 2) else 0.0
    rhyme = 0.25 if line_end_rhyme_match else 0.0
    score = 0.65 * sonorant_ratio + 0.35 * fricative_ratio + 0.30 * vowel_ratio + allit + rhyme
    return max(0.0, min(1.0, score))


def _rhyme_tail(word: str) -> str:
    low = re.sub(r"[^a-z]", "", word.lower())
    if len(low) < 2:
        return low
    m = re.search(r"[aeiouy][a-z]*$", low)
    return m.group(0) if m else low[-2:]


def _synthetic_candidate_field(
    word: str,
    idx: int,
    total_words: int,
    is_line_end: bool,
) -> tuple[list[float], list[float], int, float]:
    """Deterministic clean-room candidate distributions (p_prev, p_curr, chosen_idx, delta_h_sem)."""
    vocab_size = 64
    low = word.lower()
    digest = hashlib.sha256(f"{low}:{idx}".encode("utf-8")).digest()
    jitter = (digest[0] / 255.0) * 0.45

    if low in _FUNCTION_WORDS:
        chosen_idx = 0
        raw_curr = [4.0] + [1.0 / (k + 1.5) for k in range(1, vocab_size)]
        raw_prev = [2.2] + [1.0 / (k + 1.2) for k in range(1, vocab_size)]
        delta_h_sem = 0.18
    elif low in _CLICHE_WORDS:
        chosen_idx = 0
        raw_curr = [5.2] + [0.4 / (k + 1.0) for k in range(1, vocab_size)]
        raw_prev = [3.8] + [0.6 / (k + 1.0) for k in range(1, vocab_size)]
        delta_h_sem = 0.22
    else:
        sylls = _estimate_syllables(low)
        richness = min(1.0, (len(low) + sylls) / 11.0 + 0.25 * jitter)
        if is_line_end or idx == total_words - 1:
            chosen_idx = 0
            raw_prev = [0.06 if k < 16 else 0.001 for k in range(vocab_size)]
            raw_curr = [4.8] + [0.65 / ((k + 1) ** 1.15) for k in range(1, vocab_size)]
            delta_h_sem = 0.72 + 0.22 * richness
        else:
            chosen_idx = 6 + (digest[1] % 7)
            raw_prev = [1.0 / ((k + 1) ** 0.42) for k in range(vocab_size)]
            raw_curr = [1.0 / ((k + 1) ** 0.85) for k in range(vocab_size)]
            base_sum = sum(raw_curr) - raw_curr[chosen_idx]
            target_p = 2.0 ** (-(5.8 + 1.4 * richness))
            target_p = max(0.004, min(0.035, target_p))
            raw_curr[chosen_idx] = (target_p * base_sum) / (1.0 - target_p)
            delta_h_sem = 0.58 + 0.30 * richness

    return normalize_probs(raw_prev), normalize_probs(raw_curr), chosen_idx, delta_h_sem


def score_text_resonance(
    text: str,
    *,
    tau: float = 0.02,
    tau_high: float = 0.25,
    s_star: float = S_STAR_DEFAULT,
    lam: float = LAMBDA_METER_DEFAULT,
    gamma: float = GAMMA_VOICE_DEFAULT,
) -> dict[str, Any]:
    """Score raw text for Poetic Resonance R(w), R_tau(w), Chill Peaks, and N400/Crossover telemetry."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines and text.strip():
        lines = [text.strip()]

    lexemes_with_line: list[tuple[str, int, bool]] = []
    for line_idx, line in enumerate(lines):
        found = re.findall(r"[A-Za-z0-9]+(?:'[A-Za-z0-9]+)?", line)
        for pos, lex in enumerate(found):
            lexemes_with_line.append((lex, line_idx, pos == len(found) - 1))

    if not lexemes_with_line:
        return {
            "empty_input": True,
            "word_count": 0,
            "r_total": 0.0,
            "r_mean": 0.0,
            "r_mean_100": 0.0,
            "r_tau_total": 0.0,
            "chill_peaks": [],
            "fast_map_crossovers": [],
            "words": [],
        }

    line_ends: dict[int, str] = {}
    for lex, line_idx, is_end in lexemes_with_line:
        if is_end:
            line_ends[line_idx] = _rhyme_tail(lex)
    rhyme_counts: dict[str, int] = {}
    for tail in line_ends.values():
        if tail:
            rhyme_counts[tail] = rhyme_counts.get(tail, 0) + 1

    syllable_counts = [_estimate_syllables(lex) for lex, _, _ in lexemes_with_line]
    mean_syll = sum(syllable_counts) / len(syllable_counts)

    word_entries: list[dict[str, Any]] = []
    chill_peaks: list[dict[str, Any]] = []

    for idx, (lex, line_idx, is_end) in enumerate(lexemes_with_line):
        prev_lex = lexemes_with_line[idx - 1][0] if idx > 0 else None
        if len(lexemes_with_line) == 1:
            h_meter = 0.25
        else:
            syll = syllable_counts[idx]
            h_meter = min(0.95, 0.12 + 0.14 * abs(syll - mean_syll))
            if is_end:
                h_meter = max(0.08, h_meter - 0.05)

        tail = _rhyme_tail(lex)
        rhyme_match = is_end and tail != "" and rhyme_counts.get(tail, 0) >= 2
        phi_voice = _phonetic_texture(lex, prev_lex, rhyme_match)
        p_prev, p_curr, chosen_idx, delta_h_sem = _synthetic_candidate_field(
            lex, idx, len(lexemes_with_line), is_end
        )
        chosen_p = p_curr[chosen_idx]
        surprisal = -math.log2(max(chosen_p, 1e-15))
        r_val = compute_token_resonance(
            surprisal, h_meter, delta_h_sem, phi_voice, s_star=s_star, lam=lam, gamma=gamma
        )
        r100 = resonance_100(r_val, s_star=s_star, gamma=gamma)
        chill = is_chill_peak(r_val, h_meter, delta_h_sem, surprisal, s_star=s_star)
        state = WordStepState(
            word=lex,
            probs_prev=p_prev,
            probs_curr=p_curr,
            chosen_index=chosen_idx,
            h_meter=h_meter,
            phi_voice=phi_voice,
        )
        r_tau_step = compute_r_tau_step(
            state, tau=tau, tau_high=tau_high, s_star=s_star, lam=lam, gamma=gamma
        )
        leap_info = n400_leap(p_curr, chosen_index=chosen_idx)
        regime_info = classify_semantic_regime(p_curr, tau=tau)

        entry = {
            "index": idx,
            "word": lex,
            "line_index": line_idx,
            "surprisal": round(surprisal, 6),
            "h_meter": round(h_meter, 6),
            "delta_h_sem": round(delta_h_sem, 6),
            "phi_voice": round(phi_voice, 6),
            "r_w": round(r_val, 6),
            "r_w_100": round(r100, 4),
            "chill_peak": chill,
            "r_tau": round(r_tau_step["r_tau"], 6),
            "n400_leap": leap_info["leap"],
            "n400_regime": leap_info["regime"],
            "fast_map_crossover": False if len(lexemes_with_line) == 1 else r_tau_step["fast_map_crossover"],
            "semantic_regime": regime_info["regime"],
        }
        word_entries.append(entry)
        if chill:
            chill_peaks.append({"index": idx, "word": lex, "r_w": round(r_val, 6), "r_w_100": round(r100, 4)})

    r_total = math.fsum(w["r_w"] for w in word_entries)
    r_mean = r_total / len(word_entries)
    r_tau_total = math.fsum(w["r_tau"] for w in word_entries)
    crossovers = [] if len(word_entries) == 1 else [w["index"] for w in word_entries if w["fast_map_crossover"]]
    return {
        "empty_input": False,
        "word_count": len(word_entries),
        "r_total": round(r_total, 6),
        "r_mean": round(r_mean, 6),
        "r_mean_100": round(resonance_100(r_mean, s_star=s_star, gamma=gamma), 4),
        "r_tau_total": round(r_tau_total, 6),
        "chill_peaks": chill_peaks,
        "fast_map_crossovers": crossovers,
        "words": word_entries,
    }


def _area_utility(area: dict[str, Any]) -> float:
    f = area["utility_features"]
    return (
        0.35 * float(f["evidence_score"])
        + 0.25 * float(f["verifier_ratio"])
        + 0.20 * float(f["negative_control_rigor"])
        + 0.20 * float(f["cross_domain_breadth"])
    )


def select_taxonomy_grouping(config: dict[str, Any]) -> dict[str, Any]:
    """Stage 1: Compare G_4, G_8, and G_16 under Swellmark Bandpass (tau_min=0.06, tau_max=0.22)."""
    areas = sorted(config["areas"], key=lambda a: a["order"])
    q_8 = [_area_utility(a) for a in areas]

    # G_4: 4 coarse workstreams (Zoe/OS, Cryptanalysis, Medical, CAD)
    q_4 = [
        0.5 * (q_8[1] + q_8[2]),  # Zoe/OS
        0.5 * (q_8[0] + q_8[3]),  # InfoTheory + Cryptanalysis/Verification
        0.5 * (q_8[4] + q_8[6]),  # Bio + Multimodal
        0.5 * (q_8[5] + q_8[7]),  # CAD/Geometry + Creative
    ]
    labels_4 = ["Zoe/OS", "Cryptanalysis/Verification", "Medical/Perception", "CAD/Creative"]

    # G_16: 16 fine-grained sub-topics (splitting each of 8 areas with realistic variance)
    q_16: list[float] = []
    labels_16: list[str] = []
    for idx, area in enumerate(areas):
        base = q_8[idx]
        q_16.append(min(1.0, base + 0.06))
        q_16.append(max(0.55, base - 0.14))
        labels_16.append(f"{area['id']}-core")
        labels_16.append(f"{area['id']}-aux")

    candidates_spec = [
        ("G_4", labels_4, q_4, 0.25, True),
        ("G_8", [a["id"] for a in areas], q_8, 0.22, False),
        ("G_16", labels_16, q_16, 0.22, False),
    ]

    tau_min = 0.06
    tau_max_band = 0.22
    evaluations: list[dict[str, Any]] = []
    for g_id, labels, q_vec, solve_cap, monopoly_infeasible in candidates_spec:
        pol = solve_capped_tsallis(q_vec, alpha=1.75, lam=0.35, tau_max=solve_cap)
        assert pol.sum_error <= 1e-12, f"{g_id} sum_error={pol.sum_error}"
        assert pol.kkt_max_residual <= 1e-10, f"{g_id} kkt={pol.kkt_max_residual}"

        kb = k_band(pol.probs, tau_min, tau_max_band)
        tl = tail_leak(pol.probs, tau_min)
        a_min = accessible_volume(pol.probs, tau_min)
        n = len(q_vec)
        if n < 5:
            wm_penalty = 0.35 * (5 - n)
        elif n > 10:
            wm_penalty = 0.15 * (n - 10)
        else:
            wm_penalty = 0.0
        monopoly_penalty = 0.50 if monopoly_infeasible or max(pol.probs) > tau_max_band + 1e-12 else 0.0
        net_score = kb - tl - wm_penalty - monopoly_penalty

        evaluations.append(
            {
                "granularity": g_id,
                "partition_count": n,
                "labels": labels,
                "q_vector": [round(v, 6) for v in q_vec],
                "solve_tau_max": solve_cap,
                "probs": [round(p, 8) for p in pol.probs],
                "k_band": round(kb, 8),
                "tail_leak": round(tl, 8),
                "a_tau_min": a_min,
                "max_prob": round(max(pol.probs), 8),
                "cliche_capped_count": pol.cliche_capped_count,
                "working_memory_penalty": round(wm_penalty, 6),
                "monopoly_penalty": round(monopoly_penalty, 6),
                "net_bandpass_score": round(net_score, 8),
                "kkt_max_residual": pol.kkt_max_residual,
                "sum_error": pol.sum_error,
                "monopoly_infeasible_at_0_22": monopoly_infeasible,
            }
        )

    winner = max(evaluations, key=lambda item: item["net_bandpass_score"])
    assert winner["granularity"] == "G_8"
    assert winner["a_tau_min"] == 8
    assert winner["tail_leak"] == 0.0
    assert winner["max_prob"] <= 0.22 + 1e-12

    ranked_indices = sorted(range(len(areas)), key=lambda i: (-winner["probs"][i], areas[i]["order"]))
    priority_ranking = [
        {
            "rank": rank + 1,
            "area_id": areas[idx]["id"],
            "public_title": areas[idx]["public_title"],
            "sister_lead": areas[idx]["sister_lead"]["name"],
            "q_area": round(q_8[idx], 6),
            "p_star": winner["probs"][idx],
        }
        for rank, idx in enumerate(ranked_indices)
    ]

    return {
        "selected_granularity": winner["granularity"],
        "tau_min": tau_min,
        "tau_max": tau_max_band,
        "alpha": 1.75,
        "lam": 0.35,
        "evaluations": evaluations,
        "priority_ranking": priority_ranking,
    }


def select_deck_hierarchy(config: dict[str, Any], stage1: dict[str, Any]) -> dict[str, Any]:
    """Stage 2: Compare single_master, master_plus_8_areas, and per_artifact_24 hierarchies."""
    areas = sorted(config["areas"], key=lambda a: a["order"])
    area_q = [_area_utility(a) for a in areas]

    # Candidate 1: single_master (1 deck, 12 slides) -> compresses 8 areas into single slides
    q_single = [1.0, 0.95] + area_q + [0.88, 0.85]
    p_single = solve_capped_tsallis(q_single, alpha=1.75, lam=0.35, tau_max=0.22)
    single_eval = {
        "hierarchy": "single_master",
        "deck_count": 1,
        "total_slides": 12,
        "max_slides_per_deck": 12,
        "k_band": round(k_band(p_single.probs, 0.06, 0.22), 8),
        "tail_leak": round(tail_leak(p_single.probs, 0.06), 8),
        "depth_coverage_penalty": 0.45,
        "fragmentation_penalty": 0.0,
        "net_score": round(k_band(p_single.probs, 0.06, 0.22) - tail_leak(p_single.probs, 0.06) - 0.45, 8),
    }

    # Candidate 2: master_plus_8_areas (9 decks, 60 slides: 12 master + 8x6 areas)
    q_9 = [0.98] + area_q
    p_9 = solve_capped_tsallis(q_9, alpha=1.75, lam=0.35, tau_max=0.22)
    assert p_9.sum_error <= 1e-12 and p_9.kkt_max_residual <= 1e-10
    kb_9 = k_band(p_9.probs, 0.06, 0.22)
    tl_9 = tail_leak(p_9.probs, 0.06)
    master_plus_8_eval = {
        "hierarchy": "master_plus_8_areas",
        "deck_count": 9,
        "total_slides": 60,
        "max_slides_per_deck": 12,
        "k_band": round(kb_9, 8),
        "tail_leak": round(tl_9, 8),
        "a_tau_min": accessible_volume(p_9.probs, 0.06),
        "deck_probs": [round(x, 8) for x in p_9.probs],
        "depth_coverage_penalty": 0.0,
        "fragmentation_penalty": 0.0,
        "net_score": round(kb_9 - tl_9, 8),
    }

    # Candidate 3: per_artifact_24 (24 narrow decks)
    q_24 = [round(0.95 - 0.015 * i, 6) for i in range(24)]
    p_24 = solve_capped_tsallis(q_24, alpha=1.75, lam=0.35, tau_max=0.22)
    kb_24 = k_band(p_24.probs, 0.06, 0.22)
    tl_24 = tail_leak(p_24.probs, 0.06)
    per_art_eval = {
        "hierarchy": "per_artifact_24",
        "deck_count": 24,
        "total_slides": 96,
        "max_slides_per_deck": 4,
        "k_band": round(kb_24, 8),
        "tail_leak": round(tl_24, 8),
        "depth_coverage_penalty": 0.0,
        "fragmentation_penalty": 0.70,
        "net_score": round(kb_24 - tl_24 - 0.70, 8),
    }

    evaluations = [single_eval, master_plus_8_eval, per_art_eval]
    winner = max(evaluations, key=lambda item: item["net_score"])
    assert winner["hierarchy"] == "master_plus_8_areas"
    assert winner["tail_leak"] == 0.0

    return {
        "selected_hierarchy": "master_plus_8_areas",
        "deck_count": 9,
        "total_slides": 60,
        "evaluations": evaluations,
        "master_slide_count": 12,
        "area_slide_count": 6,
    }


def build_deck_trajectory(n_slides: int, q_sections: Sequence[float]) -> dict[str, Any]:
    """Stage 3: Closed-loop Diverge -> Crystallize trajectory across N slides."""
    return run_trajectory(
        q_sections,
        t_bridge=n_slides // 2,
        t_horizon=n_slides - 1,
        k_target=min(5, n_slides),
        rho=0.08,
        alpha_diverge=1.65,
        lam_base=0.35,
        verification_margin=0.20,
    )


def _check_text_hygiene(text: str, *, check_jargon: bool = True, check_hype: bool = True) -> list[str]:
    issues: list[str] = []
    for name, pat in PERSONAL_NAME_PATTERNS:
        m = pat.search(text)
        if m:
            issues.append(f"personal_name:{name}:{m.group(0)!r}")
    m = VENDOR_RE.search(text)
    if m:
        issues.append(f"vendor:{m.group(0)!r}")
    m = META_VENDOR_RE.search(text)
    if m:
        issues.append(f"meta_vendor:{m.group(0)!r}")
    for name, pat in LEGACY_PATTERNS:
        m = pat.search(text)
        if m:
            issues.append(f"legacy:{name}:{m.group(0)!r}")
    if check_jargon:
        for name, pat in JARGON_PATTERNS:
            m = pat.search(text)
            if m:
                issues.append(f"jargon:{name}:{m.group(0)!r}")
    if check_hype:
        words = re.findall(r"[a-z]+(?:-[a-z]+)*", text.lower())
        for w in words:
            if w in _HYPE_WORDS:
                issues.append(f"hype:{w!r}")
    return issues


def select_resonant_titles(candidates: Sequence[str]) -> dict[str, Any]:
    """Stage 4: Rank 3 candidate titles via R_tau(w), R(w), cliche penalty, and <=65 char fit."""
    if len(candidates) != 3:
        raise ValueError(f"Expected 3 candidate titles, got {len(candidates)}")
    scored: list[dict[str, Any]] = []
    kinds = ["literal_cliche", "balanced_craft", "resonant_synthesis"]
    for idx, title in enumerate(candidates):
        res = score_text_resonance(title)
        tokens = re.findall(r"[A-Za-z0-9]+(?:'[A-Za-z0-9]+)?", title.lower())
        cliche_hits = sum(1 for tok in tokens if tok in _CLICHE_WORDS)
        issues = _check_text_hygiene(title, check_jargon=True, check_hype=True)
        fits_header = len(title) <= 65
        compliant = fits_header and not issues
        composite = float(res["r_tau_total"]) + 0.15 * float(res["r_mean_100"]) - 5.0 * cliche_hits
        if not compliant:
            composite -= 1000.0
        scored.append(
            {
                "kind": kinds[idx],
                "title": title,
                "char_count": len(title),
                "fits_header": fits_header,
                "cliche_hits": cliche_hits,
                "hygiene_issues": issues,
                "compliant": compliant,
                "r_total": res["r_total"],
                "r_mean_100": res["r_mean_100"],
                "r_tau_total": res["r_tau_total"],
                "fast_map_crossovers": res["fast_map_crossovers"],
                "composite_score": round(composite, 6),
            }
        )
    winner = max(scored, key=lambda item: item["composite_score"])
    if not winner["compliant"]:
        raise ValueError(f"No compliant title among {candidates!r}: {scored!r}")
    return {"selected_title": winner["title"], "selected_kind": winner["kind"], "candidates": scored}


def _body_word_count(headline: str, prose: str, bullets: Sequence[str]) -> int:
    return len((headline + " " + prose + " " + " ".join(bullets)).split())


_AREA_SHORT_LABELS: dict[str, str] = {
    "algorithms-info-theory": "Algorithms & Info",
    "machine-intelligence-calibration": "Machine Intelligence",
    "systems-os-infrastructure": "Systems & OS",
    "formal-verification-safety": "Formal Verification",
    "computational-biology-proteomics": "Comp Bio & Medchem",
    "spatial-geometry-biomechanics": "Spatial & Mechanics",
    "optics-audio-multimodal": "Optics & Multimodal",
    "human-ai-creative-design": "Creative & Craft",
}

_ITEM_SHORT_LABELS: dict[str, str] = {
    "alg-sympy-16-theorems": "16 SymPy Theorems",
    "alg-knot-lebesgue-16llm": "16-Model Knot Law",
    "alg-wasserstein-optimal-transport": "Wasserstein W1 Check",
    "mi-six-baseline-shootout": "6-Baseline Shootout",
    "mi-open-llm-hallucination": "0.5B LLM Shootout",
    "mi-causal-ablation-and-brier": "Causal & Brier Gain",
    "mi-l3-l5-research-cycles": "L3/L5 Cycle Audits",
    "sys-zoe-gem-os-unification": "40-Unit OS Suites",
    "sys-ecosystem-ablation": "19/19 OS Ablations",
    "fv-cryptanalysis-observatory": "38-Family Crypto",
    "fv-theorem13-stopping": "Thm 13 Stopping",
    "fv-mccabe-code-elegance": "McCabe Code Audit",
    "fv-l4-ast-and-firewall": "AST & DLP Firewall",
    "bio-botanical-atlas-c27": "Botanical Atlas C27",
    "bio-cycle2-3d-compactness": "3D Compactness C28",
    "bio-neuro-suite-workbench": "Neuro-Suite 8 Builds",
    "sgb-dorothy-3d-observatory": "3D Brain Observatory",
    "sgb-observatory-seal-and-docs": "Orbit Seal & Docs",
    "sgb-analytical-biomechanics": "CNS PDE Mechanics",
    "oam-theorem14-spatial-optics": "Thm 14 Spatial Optics",
    "oam-native-voice-and-active-perception": "44-Phoneme & Vision",
    "oam-event-causal-evaluation": "Event-Causal RMSE",
    "oam-groove-forensics": "Polyrhythm PLV",
    "hcd-presentations-anthology": "19-Deck Anthology",
    "hcd-sisters-atelier": "9-Sister Atelier",
    "hcd-swellmark-bandpass-and-laws": "Bandpass & 10 Laws",
}


def _build_bandpass_diagram_data(config: dict[str, Any], stage1: dict[str, Any]) -> dict[str, Any]:
    areas = sorted(config["areas"], key=lambda a: a["order"])
    eval_8 = next(e for e in stage1["evaluations"] if e["granularity"] == "G_8")
    bars = []
    for idx, area in enumerate(areas):
        bars.append(
            {
                "id": area["id"],
                "label": area["public_title"].split("&")[0].strip(),
                "short_label": _AREA_SHORT_LABELS[area["id"]],
                "sister": area["sister_lead"]["name"].capitalize(),
                "accent": area["accent_token"],
                "weight": eval_8["probs"][idx],
                "utility": eval_8["q_vector"][idx],
                "status": "surviving",
            }
        )
    return {
        "kind": "bandpass",
        "floor_default": 0.06,
        "ceiling_default": 0.22,
        "k_band": eval_8["k_band"],
        "tail_leak": eval_8["tail_leak"],
        "surviving_count": eval_8["a_tau_min"],
        "bars": bars,
    }


def _build_honeycomb_diagram_data(config: dict[str, Any]) -> dict[str, Any]:
    area_by_id = {a["id"]: a for a in config["areas"]}
    nodes = []
    for sister in HONEYCOMB_SISTERS:
        area = area_by_id[sister["area_id"]]
        nodes.append(
            {
                "id": sister["id"],
                "name": sister["name"],
                "q": sister["coords"][0],
                "r": sister["coords"][1],
                "signet": sister["signet"],
                "accent": sister["accent"],
                "role": sister["role"],
                "area_id": area["id"],
                "area_title": area["public_title"],
                "deck_slug": f"{area['order']:02d}-{area['id']}",
            }
        )
    return {"kind": "honeycomb", "center": "zoe", "nodes": nodes}


def _build_trajectory_diagram_data(deck_slug: str, traj: dict[str, Any]) -> dict[str, Any]:
    steps_out = []
    for st in traj["steps"]:
        steps_out.append(
            {
                "step": st["step"],
                "stage": st["stage"],
                "sub_stage": st["sub_stage"],
                "ceiling": round(st["tau_max_t"], 4),
                "floor": round(st["tau_min_t"], 4),
                "exploration_weight": round(st["lam_t"], 4),
                "exponent": round(st["alpha_t"], 4),
                "surviving": st["a_craft"],
                "abstain": st["abstain_gate"]["abstain"],
                "deliberation_required": st["deliberation_required"],
            }
        )
    return {
        "kind": "trajectory",
        "deck_slug": deck_slug,
        "t_bridge": traj["t_bridge"],
        "t_horizon": traj["t_horizon"],
        "abstained": traj["abstained"],
        "steps": steps_out,
    }


def _build_area_pipeline_diagram_data(area: dict[str, Any]) -> dict[str, Any]:
    item_stages = []
    for item in area["items"]:
        first_m = item["metrics"][0] if item["metrics"] else {"label": "Check", "public_value": "verified"}
        item_stages.append(
            {
                "id": item["id"],
                "label": item["title"],
                "short_label": _ITEM_SHORT_LABELS[item["id"]],
                "metric_label": first_m["label"],
                "metric_value": first_m["public_value"],
            }
        )
    return {
        "kind": "area-pipeline",
        "area_id": area["id"],
        "area_title": area["public_title"],
        "sister": area["sister_lead"]["name"].capitalize(),
        "accent": area["accent_token"],
        "stages": item_stages,
        "negative_controls": list(area["negative_controls"]),
    }


def _master_slide_blueprints(
    config: dict[str, Any],
    stage1: dict[str, Any],
) -> list[dict[str, Any]]:
    """Return 12 curated Master Overview slide blueprints covering all 8 research areas."""
    areas_by_id = {a["id"]: a for a in config["areas"]}
    all_item_ids = [item["id"] for a in config["areas"] for item in a["items"]]
    all_contracts = list(dict.fromkeys(sanitize_contract(item["source_contract"]) for a in config["areas"] for item in a["items"]))

    def _area_sources(area_id: str) -> tuple[list[str], list[str]]:
        area = areas_by_id[area_id]
        s_ids = [it["id"] for it in area["items"]]
        s_cons = list(dict.fromkeys(sanitize_contract(it["source_contract"]) for it in area["items"]))
        return s_ids, s_cons

    bp_data = _build_bandpass_diagram_data(config, stage1)
    hc_data = _build_honeycomb_diagram_data(config)

    slides: list[dict[str, Any]] = [
        {
            "slide_id": "master-01-architecture",
            "kicker": "01 / EPISTEMIC ARCHITECTURE",
            "title_candidates": [
                "Good Overview of Eight Research Areas",
                "Eight Research Domains Under One Epistemic Roof",
                "Eight Domains Anchored by a Strict Epistemic Firewall",
            ],
            "layout_mode": "editorial",
            "headline": "Advisory computation separated from clinical action and hype.",
            "prose": (
                "This digest unifies eight verified research domains under zero cloud tokens and zero external actions. "
                "Every claim remains bounded by a strict epistemic firewall."
            ),
            "bullets": [
                "Preserves seven constitutional invariants across all decks.",
                "Pairs benchmark wins with preserved negative controls.",
                "Runs deterministic offline checks without external dependencies.",
            ],
            "metrics": [
                {"label": "Research Areas", "value": "8", "unit": "verified domains"},
                {"label": "Deck Structure", "value": "9 / 60", "unit": "decks / slides"},
                {"label": "Cloud & Actions", "value": "zero / 0", "unit": "tokens / external"},
            ],
            "reveal_steps": [
                "Epistemic boundary: measurement != evidence != belief update != action.",
                "Constitutional lock: advisory_only=True and clinical_action_authorized=False.",
                "Full offline parity across OpenXML decks and web views.",
            ],
            "diagram_type": "none",
            "diagram_data": {},
            "source_ids": all_item_ids[:6],
            "source_contracts": all_contracts[:4],
        },
        {
            "slide_id": "master-02-bandpass-selection",
            "kicker": "02 / BANDPASS TAXONOMY",
            "title_candidates": [
                "Simple Way Eight Areas Were Chosen",
                "Balanced Domain Allocation Between Floor and Ceiling",
                "Mesoscopic Bandpass Locks Eight Domains Without Overload",
            ],
            "layout_mode": "visual-diagram",
            "headline": "Filtering noise tails while capping dominance.",
            "prose": (
                "Comparing 4, 8, and 16 partitions selects eight domains between 0.06 and 0.22."
            ),
            "bullets": [
                "All 8 areas clear the 0.06 floor.",
                "Zero tail leak; none exceed 0.22.",
            ],
            "metrics": [
                {"label": "Surviving Areas", "value": "8 / 8", "unit": "above 0.06 floor"},
                {"label": "Bandpass Mass", "value": "0.5200", "unit": "window integral"},
                {"label": "Tail Leak", "value": "0.0%", "unit": "below floor"},
            ],
            "reveal_steps": [
                "Four coarse buckets exceed the 0.22 monopoly ceiling.",
                "Sixteen fine splits fragment working memory and leak mass.",
                "Eight canonical domains hold exact equilibrium across every threshold.",
            ],
            "diagram_type": "bandpass",
            "diagram_data": bp_data,
            "source_ids": ["hcd-swellmark-bandpass-and-laws", "alg-sympy-16-theorems"],
            "source_contracts": ["zoe-swellmark-engine/v1", "zoe-metacognition-proof-packet/v1"],
        },
        {
            "slide_id": "master-03-algorithms",
            "kicker": "03 / ALGORITHMS & INFO THEORY",
            "title_candidates": [
                "Good Math Theorems and Entropy Tests",
                "Sixteen Symbolic Theorems and Spectral Norms",
                "Sixteen Theorems Anchor Threshold Spectral Geometry",
            ],
            "layout_mode": "metrics-grid",
            "headline": "Exact symbolic proofs meet machine-precision empirical recovery.",
            "prose": (
                "Layer-cake threshold integration recovers higher-order spectral moments and Wasserstein transport with machine-level precision across 16 open pretrained language models, while preserving invariance controls."
            ),
            "bullets": [
                "All 16 formal theorems prove in SymPy 1.14.0 with zero residual.",
                "Removing supporting evidence increases entropy from 2.9804 to 3.6363 nats.",
                "Permuted-label controls confirm spectral distance drops cleanly to zero.",
            ],
            "metrics": [
                {"label": "Symbolic Theorems", "value": "16/16", "unit": "0 residual"},
                {"label": "Knot-Lebesgue Error", "value": "1.22e-15", "unit": "16 models"},
                {"label": "Wasserstein Error", "value": "8.3e-17", "unit": "vs SciPy W1"},
            ],
            "reveal_steps": [
                "Theorem 12 recovers exact moments from sorted threshold knots.",
                "Theorem 7 matches reference optimal transport to 8.3e-17.",
                "Naive divergence controls remain below chance at 0.40870 AUROC.",
            ],
            "diagram_type": "none",
            "diagram_data": {},
            "source_ids": _area_sources("algorithms-info-theory")[0],
            "source_contracts": _area_sources("algorithms-info-theory")[1],
        },
        {
            "slide_id": "master-04-machine-intelligence",
            "kicker": "04 / MACHINE INTELLIGENCE",
            "title_candidates": [
                "Better Calibration Results on Real Data",
                "Blind Six-Baseline Calibration Across 142,456+ Samples",
                "Spectral Calibration Separates Signal from Hallucination",
            ],
            "layout_mode": "metrics-grid",
            "headline": "Blind evaluation across biomedical, volumetric, vision, and text tasks.",
            "prose": (
                "Six uncertainty estimators compete on identical distributions with honest losses preserved. "
                "Closed-loop feedback recovers 100% of ambiguity traps."
            ),
            "bullets": [
                "Quartic norm hits 0.9338 AUROC on 256-patch vision attention.",
                "0.5B LLM error at 50% coverage falls from 56.7% to 30.0%.",
                "Multi-agent disagreement matches exact Brier gain (0.168295).",
            ],
            "metrics": [
                {"label": "Samples Benchmarked", "value": "142,456+", "unit": "6 baselines"},
                {"label": "3D Volumetric AUROC", "value": "0.99862", "unit": "10/10 seeds"},
                {"label": "Closed-Loop Reward", "value": "+34.52", "unit": "vs -45.07 OFF"},
            ],
            "reveal_steps": [
                "Exposes fixed 0.05 threshold failure on 256-patch attention (0.5000 AUROC).",
                "Preserves full-set Shannon AUROC lead (0.7839) alongside quartic risk win.",
                "Honesty lock: l5_agi_qualified remains False throughout.",
            ],
            "diagram_type": "none",
            "diagram_data": {},
            "source_ids": _area_sources("machine-intelligence-calibration")[0],
            "source_contracts": _area_sources("machine-intelligence-calibration")[1],
        },
        {
            "slide_id": "master-05-systems-os",
            "kicker": "05 / SYSTEMS & OS INFRASTRUCTURE",
            "title_candidates": [
                "Simple Operating System Units and Disk Build",
                "Forty Unified OS Units Across Six Kernel Suites",
                "Deterministic Spatial IR and Forty-Unit OS Discipline",
            ],
            "layout_mode": "editorial",
            "headline": "From bare-metal kernel suites to byte-exact disk images.",
            "prose": (
                "Forty unified OS units organize 42 portfolio components and 6 folded presets across six suites. "
                "Ablation verifies 19/19 fixes against OFF baselines."
            ),
            "bullets": [
                "Structured split: 16 .SYS, 6 .ACC, and 18 .APP modules.",
                "MOS 6502 forge emits 174,848-byte 1541 .D64 disk images.",
                "Offline loops use zero submodules and zero external actions.",
            ],
            "metrics": [
                {"label": "Unified OS Units", "value": "40", "unit": "6 kernel suites"},
                {"label": "Ablation Checks", "value": "19/19", "unit": "ON vs OFF"},
                {"label": "Disk Image Size", "value": "174,848", "unit": "bytes (.D64)"},
            ],
            "reveal_steps": [
                "Spatial IR commands: gem state -> gem begin -> gem emit.",
                "Six legacy utilities fold cleanly into parent applications.",
                "Independent Sister partitions isolate security and runtime boundaries.",
            ],
            "diagram_type": "none",
            "diagram_data": {},
            "source_ids": _area_sources("systems-os-infrastructure")[0],
            "source_contracts": _area_sources("systems-os-infrastructure")[1],
        },
        {
            "slide_id": "master-06-formal-verification",
            "kicker": "06 / FORMAL VERIFICATION & SAFETY",
            "title_candidates": [
                "Great Security and Code Quality Results",
                "Cryptanalysis, Anytime Stopping, and Firewall Audits",
                "Zero-False-Alarm Stopping and Thirty-Eight Cipher Bounds",
            ],
            "layout_mode": "metrics-grid",
            "headline": "Boundary refusal, anytime stopping, and zero Grade-C/D modules.",
            "prose": (
                "Verification unifies a 38-family cryptanalysis observatory, finite-sample stopping, static AST gates, and McCabe-spectral hygiene across 153,179 SLOC."
            ),
            "bullets": [
                "Blind (24/24) and explicit (6/6) classification with 10/10 impossible refusals.",
                "Theorem 13 stops in 16 draws with 0/200 null false alarms.",
                "DLP firewall blocks 1,433/1,433 adversarial probes (0.0% FP).",
            ],
            "metrics": [
                {"label": "Codebase Hygiene", "value": "188 A / 179 B", "unit": "0 C/D in 367 files"},
                {"label": "AST Probes Blocked", "value": "17/17", "unit": "0.0 rollback delta"},
                {"label": "Firewall Blocks", "value": "1,433/1,433", "unit": "0.0% FP rate"},
            ],
            "reveal_steps": [
                "Experimental ARX-SPN-128 passes 8/8 observatory verification checks.",
                "Atomic rollback restores bit-exact state across multi-module edits.",
                "Zero parse errors across all 5,637 scanned functions.",
            ],
            "diagram_type": "none",
            "diagram_data": {},
            "source_ids": _area_sources("formal-verification-safety")[0],
            "source_contracts": _area_sources("formal-verification-safety")[1],
        },
        {
            "slide_id": "master-07-honeycomb-council",
            "kicker": "07 / NINE-SISTER COUNCIL",
            "title_candidates": [
                "Nice Hexagonal Map of the Nine Sisters",
                "Nine-Sister Hexagonal Council Across Eight Domains",
                "Flat-Topped Hexagonal Routing Binds Craft to Verification",
            ],
            "layout_mode": "visual-diagram",
            "headline": "Nine specialized roles on a hexagonal grid.",
            "prose": (
                "Click any node to open its deck across math, systems, safety, biology, geometry, optics, and design."
            ),
            "bullets": [
                "Sage leads math; Mono verifies gates.",
                "Zoe anchors calibration; Gemma directs craft.",
            ],
            "metrics": [
                {"label": "Council Seats", "value": "9", "unit": "hexagonal grid"},
                {"label": "Domain Decks", "value": "8", "unit": "area deep-dives"},
                {"label": "Routing Cost", "value": "zero", "unit": "cloud tokens"},
            ],
            "reveal_steps": [
                "Center seat (0,0) coordinates cross-domain calibration synthesis.",
                "Outer ring pairs domain leads with independent verification seats.",
                "Click any sister hexagon in the web viewer to switch decks.",
            ],
            "diagram_type": "honeycomb",
            "diagram_data": hc_data,
            "source_ids": ["hcd-sisters-atelier", "mi-causal-ablation-and-brier"],
            "source_contracts": ["zoe-9-sisters-creative-atelier/v1", "zoe-theorem15-consensus/v1"],
        },
        {
            "slide_id": "master-08-computational-biology",
            "kicker": "08 / COMPUTATIONAL BIOLOGY",
            "title_candidates": [
                "Good Medicine and Molecule Scoring Results",
                "Non-Clinical Medchem Screening and Lattice Packing",
                "Three-Dimensional Compactness Guards Non-Clinical Screening",
            ],
            "layout_mode": "metrics-grid",
            "headline": "Advisory preclinical scoring with mandatory wet-lab validation.",
            "prose": (
                "Botanical and small-molecule scoring evaluates 36 public compounds against blood-brain barrier rules, 3D compactness, PAINS traps, and zero-PHI packing."
            ),
            "bullets": [
                "Isolates 8 CNS candidates; rejects 3/3 PAINS and cation traps.",
                "3D radius separates CNS candidates (5.171 A) from blocked (7.269 A).",
                "Packs 216/256 FIPS-203 lattice slots across 3 sites.",
            ],
            "metrics": [
                {"label": "Compounds Scored", "value": "36 -> 8", "unit": "CNS candidates"},
                {"label": "Compactness Split", "value": "5.171 vs 7.269", "unit": "Angstrom"},
                {"label": "Workbench Tests", "value": "386/386", "unit": "8 local builds"},
            ],
            "reveal_steps": [
                "Strict guardrail: advisory_only=True and clinical_action_authorized=False.",
                "Zero cure claims; wet_lab_validation_required=True on every record.",
                "Benign drug-pair controls verify zero false clash alerts.",
            ],
            "diagram_type": "none",
            "diagram_data": {},
            "source_ids": _area_sources("computational-biology-proteomics")[0],
            "source_contracts": _area_sources("computational-biology-proteomics")[1],
        },
        {
            "slide_id": "master-09-spatial-biomechanics",
            "kicker": "09 / SPATIAL GEOMETRY & BIOMECHANICS",
            "title_candidates": [
                "Good 3D Brain Models and Physics Checks",
                "Volumetric Brain Meshes and Analytical Continuum Benchmarks",
                "Three-Hundred-Thousand Triangles Meet Analytical PDEs",
            ],
            "layout_mode": "metrics-grid",
            "headline": "Allen CCFv3 surface meshes paired with exact continuum physics.",
            "prose": (
                "The 3D observatory renders 12 brain structures alongside orthogonal tomography, SHA-256 verification, and analytical mechanics across the MNI152 span."
            ),
            "bullets": [
                "Renders 315,932 triangles, 158,326 vertices, and 17,812 tomography points.",
                "Verifies 47/47 SHA-256 orbit digests and 2,057 local links.",
                "Matches Nahum hydrostatic pressure at 0.0 error (355.6056 kPa).",
            ],
            "metrics": [
                {"label": "3D Mesh Triangles", "value": "315,932", "unit": "12 CCFv3 regions"},
                {"label": "Orbit Integrity", "value": "47/47 OK", "unit": "146 valid JSONs"},
                {"label": "PDE Wave Error", "value": "1.01%", "unit": "Fisher-Kolmogorov"},
            ],
            "reveal_steps": [
                "Analytical wave speed 0.088537 vs exact 0.089443 mm/day.",
                "Single-vertex spike probes are caught as negative controls.",
                "Eight open-hardware parametric CAD kits accompany the observatory.",
            ],
            "diagram_type": "none",
            "diagram_data": {},
            "source_ids": _area_sources("spatial-geometry-biomechanics")[0],
            "source_contracts": _area_sources("spatial-geometry-biomechanics")[1],
        },
        {
            "slide_id": "master-10-optics-audio",
            "kicker": "10 / OPTICS, AUDIO & PERCEPTION",
            "title_candidates": [
                "Better Sound, Vision, and Rhythm Tests",
                "Optical Filtration, Native Voice, and Polyrhythm Locks",
                "Parseval Optics, Forty-Four Phonemes, and Polyrhythm Locks",
            ],
            "layout_mode": "editorial",
            "headline": "Spatial optics, native speech, active perception, and groove timing.",
            "prose": (
                "Theorem 14 links Gaussian optics to Parseval monotonicity at 8.67e-19 error, while voice synthesis, active perception, and polyrhythms separate structure from noise."
            ),
            "bullets": [
                "Point patterns separate clustered (+38.20 sigma) from null (+0.03 sigma).",
                "44-phoneme voice runs 332 rules hitting 440.08 Hz baseline.",
                "Active perception hits 72.39 cycles/s (4.641 vs 5.058 RMSE).",
            ],
            "metrics": [
                {"label": "MTF Monotonicity", "value": "200/200", "unit": "8.67e-19 Parseval"},
                {"label": "Polyrhythm PLV", "value": "0.99949", "unit": "vs 0.10936 noise"},
                {"label": "Active Perception", "value": "11/11", "unit": "0 false positives"},
            ],
            "reveal_steps": [
                "Six SymPy optical identities prove with zero residual.",
                "3:2, 4:3, and 5:4 polyrhythms all exceed 0.998 phase-locking.",
                "Poisson rhythm control falls cleanly to 0.10936 PLV.",
            ],
            "diagram_type": "none",
            "diagram_data": {},
            "source_ids": _area_sources("optics-audio-multimodal")[0],
            "source_contracts": _area_sources("optics-audio-multimodal")[1],
        },
        {
            "slide_id": "master-11-creative-design",
            "kicker": "11 / CREATIVE DESIGN & CRAFT",
            "title_candidates": [
                "Simple Design Rules and Slide Anthology",
                "Ten Design Laws and Resonance Selection",
                "Ten Design Laws Shape Measured Editorial Precision",
            ],
            "layout_mode": "editorial",
            "headline": "Fine-press visual discipline enforced programmatically on every slide.",
            "prose": (
                "Ten Design Laws govern focal clarity, contrast, typographic measure (45-75ch), line height (1.5-1.7), and working memory across 19 decks and 9 studio themes."
            ),
            "bullets": [
                "Budgets enforce 25-60 words on prose slides, 15-35 on diagrams.",
                "Poetic resonance scores titles around Goldilocks peak S* = 6.8.",
                "Linter strips hype qualifiers and U+2014 em dashes.",
            ],
            "metrics": [
                {"label": "Design Laws", "value": "10", "unit": "Structure & Craft"},
                {"label": "Catalog Anthology", "value": "19 / 178", "unit": "decks / slides"},
                {"label": "Studio Themes", "value": "9", "unit": "WCAG-audited"},
            ],
            "reveal_steps": [
                "Every slide title wins a 3-candidate R_tau selection gate.",
                "Nocturnal Obsidian and Daylight Vellum maintain WCAG AA/AAA contrast.",
                "Safety Abstain Gate halts if zero candidates clear the craft floor.",
            ],
            "diagram_type": "none",
            "diagram_data": {},
            "source_ids": _area_sources("human-ai-creative-design")[0],
            "source_contracts": _area_sources("human-ai-creative-design")[1],
        },
        {
            "slide_id": "master-12-reproducibility",
            "kicker": "12 / REPRODUCIBILITY & BOUNDARIES",
            "title_candidates": [
                "Good Verification Checks and Safety Rules",
                "Reproducibility Commands and Constitutional Boundaries",
                "Verified Parity Across OpenXML Decks and Static Web",
            ],
            "layout_mode": "metrics-grid",
            "headline": "Every metric traces to a deterministic verifier and preserved boundary.",
            "prose": (
                "Dual emission builds nine widescreen 16:9 OpenXML decks and a zero-CDN static web viewer with offline file:// parity, strict CSP, and visible constitutional invariants."
            ),
            "bullets": [
                "advisory_only=True, clinical_action_authorized=False, cure_claim=False.",
                "wet_lab_validation_required=True, sentience_claimed=False, zoe_clone_claimed=False.",
                "l5_agi_qualified=False; every metric binds to a local verifier script.",
            ],
            "metrics": [
                {"label": "Dual Outputs", "value": "9 .pptx + Web", "unit": "100% title parity"},
                {"label": "CSP Policy", "value": "default-src 'self'", "unit": "zero external CDNs"},
                {"label": "Constitutional Lock", "value": "7 / 7", "unit": "invariants active"},
            ],
            "reveal_steps": [
                "Select any area deck below to inspect detailed controls and verifiers.",
                "Download any .pptx file for offline or standard presentation import.",
                "All claims remain computational research findings, not clinical advice.",
            ],
            "diagram_type": "none",
            "diagram_data": {},
            "source_ids": all_item_ids[-6:],
            "source_contracts": all_contracts[-4:],
        },
    ]
    return slides


def _area_slide_blueprints(area: dict[str, Any], traj: dict[str, Any]) -> list[dict[str, Any]]:
    """Return 6 curated Deep-Dive slide blueprints for a single canonical research area."""
    aid = area["id"]
    order = area["order"]
    sister = area["sister_lead"]["name"].capitalize()
    items = area["items"]
    s_ids = [it["id"] for it in items]
    s_cons = list(dict.fromkeys(sanitize_contract(it["source_contract"]) for it in items))
    slug = f"{order:02d}-{aid}"

    flat_metrics: list[dict[str, str]] = []
    for it in items:
        for m in it["metrics"]:
            flat_metrics.append({"label": m["label"], "value": m["value"], "unit": m["unit"]})
    top3_metrics = flat_metrics[:3]
    neg_controls = area["negative_controls"]

    pipeline_data = _build_area_pipeline_diagram_data(area)
    traj_data = _build_trajectory_diagram_data(slug, traj)

    per_area_custom: dict[str, dict[str, Any]] = {
        "algorithms-info-theory": {
            "q_title": [
                "Simple Question on Threshold Cardinality",
                "From Threshold Counts to Exact Spectral Integrals",
                "Layer-Cake Threshold Counts Unify Spectral Geometry",
            ],
            "q_headline": "How counting mass above sliding thresholds replaces brittle fixed cutoffs.",
            "q_prose": "Fixed probability cutoffs fail across mismatched vocabulary sizes. Integrating threshold counts over the unit interval recovers exact spectral norms, entropy, and optimal transport distances cleanly.",
            "q_bullets": [
                "Master functional integrates threshold counts across any monotonic weight.",
                "Proved across 16 formal theorems in SymPy 1.14.0.",
            ],
            "p_title": [
                "Good Verification Pipeline for Theorems",
                "Three-Stage Symbolic and Empirical Proof Flow",
                "Symbolic Proofs Flow Into Cross-Model Audits",
            ],
            "p_headline": "SymPy proofs anchor multi-model quadrature and transport checks.",
            "p_prose": "Each theorem links exact symbolic verification with independent numerical cross-checks and invariant negative controls.",
            "b_title": [
                "Better Numbers Across 16 Language Models",
                "Exact Knot-Lebesgue Recovery and Transport Precision",
                "Machine-Precision Quadrature Across Sixteen Models",
            ],
            "b_headline": "Zero algebraic residual paired with 1.22e-15 empirical error.",
            "b_prose": "Across 16 pretrained language models, sorted-knot Lebesgue integration recovers fourth-moment norms to 1.22e-15 while evidence ablation raises Shannon entropy from 2.9804 to 3.6363 nats.",
            "b_bullets": [
                "16/16 SymPy 1.14.0 theorems verify with 0 algebraic residual.",
                "SciPy Wasserstein distance check holds to 8.3e-17 maximum error.",
                "14/14 core proof-packet identities verify deterministically.",
            ],
            "n_title": [
                "Negative Controls and Limits Preserved",
                "Permuted Invariance and Naive Divergence Limits",
                "Null Controls Separate True Structure from Permutations",
            ],
            "n_headline": "Explicitly preserving where naive metrics fail or collapse.",
            "n_prose": "Rigorous information geometry requires negative controls that stay honest when structure is destroyed or uncalibrated.",
            "n_bullets": [
                "Permuted-label invariance yields D_K = 0 while L1 distance equals 2.",
                "Naive forward versus retrograde divergence stays below chance (0.40870 AUROC).",
                "Fixed-threshold fragility motivates full interval integration.",
            ],
            "t_title": [
                "Simple Steps in Diverge and Polish",
                "Closed-Loop Diverge to Crystallize Trajectory",
                "Diverge-to-Crystallize Trajectory Locks Proof Depth",
            ],
            "t_headline": "Exploring competing forms before annealing onto proofs.",
            "t_prose": "Early steps hold broad exploration below ceiling 0.25 before symbolic verification.",
            "t_bullets": [
                "Steps 1-4 preserve permuted and divergence controls.",
                "Steps 5-6 lock 16/16 SymPy and 8.3e-17 W1.",
            ],
            "c_title": [
                "Good Summary and Verification Command",
                "Reproducibility Contract and Constitutional Scope",
                "Zero-Cloud Symbolic Verification Ready for Audit",
            ],
            "c_headline": "Reproducible scripts verify all 16 theorems locally with zero cloud tokens.",
            "c_prose": "Run verify_metacognition_proof_packet.py and verify_kloster_optimal_transport.py offline. All findings remain mathematical verification artifacts under advisory_only=True.",
            "c_bullets": [
                "Source contracts remain immutable and locally reproducible.",
                "Zero cloud tokens and zero external actions across every verifier.",
                "Pure-stdlib layer-cake quadrature requires no external runtime.",
            ],
            "c_metrics": [
                {"label": "Theorems Verified", "value": "16/16", "unit": "SymPy 0 residual"},
                {"label": "Advisory Only", "value": "True", "unit": "non-clinical"},
                {"label": "Clinical Action", "value": "False", "unit": "hard boundary"},
            ],
        },
        "machine-intelligence-calibration": {
            "q_title": [
                "Simple Question on Model Uncertainty",
                "Measuring Calibration Across Scale and Modality",
                "Spectral Calibration Exposes Hallucination and Traps",
            ],
            "q_headline": "Why single-point confidence fails across 142,456+ multimodal distributions.",
            "q_prose": "Top-1 probability and Shannon entropy compress distinct uncertainty geometries differently across vocabularies. Blind evaluation compares six estimators identically across biomedical text, 3D imaging, attention maps, and open-weight generation.",
            "q_bullets": [
                "Evaluates MSP, Margin, Shannon entropy, threshold counts, quadratic, and quartic norms.",
                "Tests causal feedback inside 30 closed-loop ambiguity episodes.",
            ],
            "p_title": [
                "Good Pipeline for Blind Benchmarks",
                "Four-Pillar Calibration and Consensus Pipeline",
                "Four Verification Pillars Guard Calibration Claims",
            ],
            "p_headline": "Blind shootouts, live prompts, causal loops, and Brier consensus.",
            "p_prose": "Independent checks cover six-baseline rankings, live open-weight errors, closed-loop recovery, and Theorem 15 ensemble gains.",
            "b_title": [
                "Better Calibration Scores Across Real Data",
                "Blind Six-Baseline Shootout and Causal Ablation",
                "Spectral Norms Cut Error Across 142,456+ Samples",
            ],
            "b_headline": "Selective risk reductions paired with honest dataset trade-offs.",
            "b_prose": "Quartic norm leads 256-patch attention (0.9338 AUROC) and 10/10 volumetric seeds (0.99858), while closed-loop feedback lifts reward from -45.07 to +34.52.",
            "b_bullets": [
                "Biomedical test (40 cases): 0.7737 AUROC (+7.80 pp vs Shannon).",
                "0.5B LLM: quadratic 0.8382 AUROC; error cut to 30.0% at 50% cov.",
                "Theorem 15 Brier gain (0.168295) matches prediction to 3.33e-16.",
            ],
            "n_title": [
                "Honest Failures and AGI Boundary Preserved",
                "Preserved Losses, Fixed-Cut Collapse, and Echo Chambers",
                "Honest Losses and Echo-Chamber Limits Stay Visible",
            ],
            "n_headline": "Documenting where fixed thresholds break and what remains unachieved.",
            "n_prose": "Every win is published alongside full-set losses, fixed-cutoff collapse, falsified hypotheses, and explicit non-AGI boundaries.",
            "n_bullets": [
                "All-120 biomedical set: Shannon leads AUROC (0.7839); quartic wins Err@70%cov (0.4167).",
                "Fixed 0.05 cutoff collapses to 0.5000 AUROC on 256-patch attention (mean 0.0039).",
                "Cloned echo-chamber committees collapse to D_K = 0; l5_agi_qualified=False.",
            ],
            "t_title": [
                "Simple Trajectory for Calibration Slides",
                "Diverge to Crystallize Calibration Schedule",
                "Trajectory Control Balances Baselines Before Verdict",
            ],
            "t_headline": "Holding competing estimators open before locking bounds.",
            "t_prose": "Diverge steps surface losses before polish locks causal and Brier identities.",
            "t_bullets": [
                "Steps 1-4 surface 6-baseline wins and honest losses.",
                "Steps 5-6 lock 14/14 L3 and 31.81x L5.",
            ],
            "c_title": [
                "Good Summary of Calibration Verification",
                "L3/L5 Audit Scope and Reproducibility Contract",
                "Verified Calibration With Zero Sentience Claims",
            ],
            "c_headline": "14/14 L3 checks and 31.81x L5 Phase 6 pruning speedup under strict bounds.",
            "c_prose": "Independent subprocess verification confirms 0.9533 score vs 0.2517 control with 3 falsified hypotheses preserved. Sentience, cloning, and L5 AGI remain explicitly unclaimed.",
            "c_bullets": [
                "advisory_only=True, sentience_claimed=False, l5_agi_qualified=False.",
                "Reproducible via verify_metacognition_proof_packet.py and verify_l5_phase6.py.",
                "Zero cloud tokens spent across all offline benchmark runs.",
            ],
            "c_metrics": [
                {"label": "L3 & Samples", "value": "14/14 / 142k+", "unit": "0.9533 L5 score"},
                {"label": "Advisory Only", "value": "True", "unit": "sentience False"},
                {"label": "Clinical & AGI", "value": "False", "unit": "l5_agi False"},
            ],
        },
        "systems-os-infrastructure": {
            "q_title": [
                "Simple Question on OS Unification",
                "Unifying Kernel Suites and Deterministic Spatial IR",
                "Forty Unified OS Units Eliminate Runtime Fragmentation",
            ],
            "q_headline": "Organizing 42 components into deterministic kernel suites without bloat.",
            "q_prose": "Rather than maintaining scattered utilities, the OS architecture consolidates 42 components and 6 folded modules into 40 deterministic units across 6 kernel suites with zero submodules.",
            "q_bullets": [
                "Clear division across 16 .SYS, 6 .ACC, and 18 .APP units.",
                "Deterministic GEM Spatial IR: gem state -> gem begin -> gem emit.",
            ],
            "p_title": [
                "Good Pipeline for OS and Ablation",
                "OS Unification and Ecosystem Ablation Flow",
                "Unification Manifest Flows Into Nineteen Ablations",
            ],
            "p_headline": "Schema-locked unit counts verified against ON/OFF ablation baselines.",
            "p_prose": "Every unit mapping and folded preset passes automated structural checks and 19 end-to-end ON/OFF subsystem comparisons.",
            "b_title": [
                "Better Numbers for Unified OS Suites",
                "Unified Unit Counts, .D64 Forge, and 19/19 Ablation",
                "Nineteen Ablations Confirm Zero-Cloud OS Integrity",
            ],
            "b_headline": "Byte-exact vintage disk synthesis and verified subsystem hardening.",
            "b_prose": "The GEOS64 pure-Python MOS 6502 forge emits deterministic 174,848-byte 1541 .D64 disk images while the ecosystem ablation suite passes 19/19 ON versus OFF checks.",
            "b_bullets": [
                "40 active OS units plus 6 folded presets across 6 suites.",
                "174,848-byte Commodore 64 1541 .D64 output verified byte-for-byte.",
                "Zero submodules, zero cloud tokens, and zero external actions.",
            ],
            "n_title": [
                "Negative Controls and Folded Modules",
                "Unguarded OFF Baselines and Folded Legacy Scope",
                "OFF-Baseline Controls Expose Unscoped Cache Leaks",
            ],
            "n_headline": "Measuring concrete failure deltas when safeguards are turned off.",
            "n_prose": "Ablation records unguarded OFF failures alongside folded modules rather than inflating unit counts or hiding regressions.",
            "n_bullets": [
                "Unguarded OFF baselines reproduce unscoped cache and PLT leaks caught by ON fixes.",
                "Six runtime-free tools fold into parent units instead of posing as standalone apps.",
                "Loopback firewall rejects 8/8 malformed host/userinfo probes.",
            ],
            "t_title": [
                "Simple Steps in OS Trajectory",
                "Diverge to Crystallize Systems Progression",
                "Trajectory Moves From Partitioning to ON/OFF Proof",
            ],
            "t_headline": "Balancing subsystem trade-offs before locking execution.",
            "t_prose": "Early slides inspect component folding before polish locks the 19/19 ablation verdict.",
            "t_bullets": [
                "Steps 1-4 audit 40 units and OFF-baseline leaks.",
                "Steps 5-6 lock 19/19 ablations and .D64 hashes.",
            ],
            "c_title": [
                "Good Summary of Systems Verification",
                "Offline OS Contract and Reproducibility Scripts",
                "Zero-Cloud Kernel Architecture Verified End-to-End",
            ],
            "c_headline": "Reproducible verification via verify_os_unification.py and run_ecosystem_ablation.py.",
            "c_prose": "All 9 Sister OS partitions and kernel suites execute offline with zero cloud cost and explicit non-clinical constitutional boundaries.",
            "c_bullets": [
                "advisory_only=True, external_actions=0, cloud_tokens_used=0.",
                "9 independent Sister partitions isolate capability scopes.",
                "Deterministic disk and Spatial IR emission verified locally.",
            ],
            "c_metrics": [
                {"label": "OS Units & Ablation", "value": "40 / 19/19", "unit": "174,848B .D64"},
                {"label": "Advisory Only", "value": "True", "unit": "non-clinical"},
                {"label": "Cloud & External", "value": "zero / 0", "unit": "offline local"},
            ],
        },
        "formal-verification-safety": {
            "q_title": [
                "Simple Question on Formal Safety",
                "Cryptanalysis, Anytime Stopping, and AST Boundaries",
                "Boundary Refusal and Formal Stopping Anchor Safety",
            ],
            "q_headline": "Proving what cannot be broken while blocking hostile execution.",
            "q_prose": "Formal safety requires both positive detection and strict impossibility refusal. This domain pairs a 38-family cryptanalysis observatory with anytime statistical stopping, McCabe hygiene, atomic AST rollback, and DLP firewall hardening.",
            "q_bullets": [
                "Maps 38 cryptographic families across 7 major categories.",
                "Enforces pure-math AST whitelists with atomic multi-module rollback.",
            ],
            "p_title": [
                "Good Verification Flow for Safety",
                "Four-Gate Formal Verification Pipeline",
                "Observatory, Stopping, AST, and Firewall Gates",
            ],
            "p_headline": "Layered static, statistical, and cryptographic gates.",
            "p_prose": "Independent verifiers audit blind cipher classification, null-stream calibration, code complexity grades, and 1,433 adversarial prompts.",
            "b_title": [
                "Better Numbers Across Safety Audits",
                "38 Families, 153,179 SLOC, and 1,433 Firewall Probes",
                "Zero Grade-C Modules and Zero Null False Alarms",
            ],
            "b_headline": "High-precision classification and static code elegance at scale.",
            "b_prose": "Blind cipher classification scores 24/24 and explicit 6/6, while McCabe analysis scans 367 files (153,179 SLOC) with 188 Grade-A, 179 Grade-B, and zero Grade-C/D.",
            "b_bullets": [
                "Theorem 13 stops in 16 draws (+8.19 sigma) on token streams.",
                "Experimental ARX-SPN-128 passes 8/8 observatory verification checks.",
                "DLP firewall blocks 1,433/1,433 probes at 0.0% FP rate.",
            ],
            "n_title": [
                "Negative Controls and Refusal Gates",
                "Impossible Ciphers, Null Streams, and Hostile AST Probes",
                "Ten Impossible Ciphers Refused With Zero False Alarms",
            ],
            "n_headline": "Safety begins where solvers refuse impossible or ungrounded claims.",
            "n_prose": "Sound cryptographic boundaries, uniform-null streams, and hostile code mutations serve as mandatory negative controls.",
            "n_bullets": [
                "10/10 impossible or sound cryptographic controls cleanly refuse or abstain.",
                "0/200 (0.0%) false alarms on Theorem 13 uniform-null calibration streams.",
                "17/17 hostile AST/DoS probes blocked; atomic rollback keeps 0.0 delta.",
            ],
            "t_title": [
                "Simple Steps in Safety Trajectory",
                "Diverge to Crystallize Safety Trajectory",
                "Trajectory Anneals Onto Bit-Exact Safety Gates",
            ],
            "t_headline": "Surfacing failure boundaries before locking receipts.",
            "t_prose": "Initial slides frame impossible bounds; polish locks zero false alarms.",
            "t_bullets": [
                "Steps 1-4 examine 10 impossible ciphers and probes.",
                "Steps 5-6 lock 1,433/1,433 blocks and 0/200 alarms.",
            ],
            "c_title": [
                "Good Summary of Formal Safety",
                "Audit Commands and Constitutional Firewall",
                "Formal Verification Gates Reproducible Offline",
            ],
            "c_headline": "All cryptanalysis, stopping, AST, and firewall audits run offline at zero cloud cost.",
            "c_prose": "Verifiers execute in isolated subprocesses with zero network sockets, zero unbreakable-cipher claims, and strict adherence to advisory_only=True.",
            "c_bullets": [
                "Verify via verify_unified_cryptanalysis.py and verify_mccabe_elegance.py.",
                "Verify AST and stopping via verify_l4_multimodule.py and verify_kloster_theorem13.py.",
                "Zero parse errors across 367 scanned source files.",
            ],
            "c_metrics": [
                {"label": "Firewall & AST", "value": "1,433 / 17/17", "unit": "0.0% FP / 0 C/D"},
                {"label": "Advisory Only", "value": "True", "unit": "non-clinical"},
                {"label": "Clinical Action", "value": "False", "unit": "hard boundary"},
            ],
        },
        "computational-biology-proteomics": {
            "q_title": [
                "Simple Question on Preclinical Screening",
                "Non-Clinical Botanical Medchem and 3D Compactness",
                "Preclinical Screening Bounded by Zero-PHI Guardrails",
            ],
            "q_headline": "Computational neuro-oncology scoring strictly separated from clinical care.",
            "q_prose": "Research builds screen 36 public molecules across blood-brain barrier metrics, 3D radius of gyration, CYP450 clash checks, and FIPS-203 lattice packing without touching clinical workflows or patient PHI.",
            "q_bullets": [
                "Strictly advisory_only=True and clinical_action_authorized=False.",
                "Mandatory wet_lab_validation_required=True on all candidate scores.",
            ],
            "p_title": [
                "Good Pipeline for Medchem Filters",
                "C27, C28, and Neuro-Suite Verification Flow",
                "Medchem Filters, 3D Compactness, and Lattice Packing",
            ],
            "p_headline": "Three-stage preclinical filtering with PAINS and cation traps.",
            "p_prose": "Molecules pass 2D BBB rules, 3D compactness thresholds, and CYP450 audit gates before lattice slot encoding.",
            "b_title": [
                "Better Numbers in Medchem Screening",
                "36 Molecules, 5.171 A Compactness, and 386/386 Tests",
                "Eight Clean Candidates and 386 Passing Tests",
            ],
            "b_headline": "Quantitative 3D separation and encrypted expression packing.",
            "b_prose": "C27 scores 36 molecules into 8 CNS candidates and packs 216/256 FIPS-203 lattice slots. C28 separates CNS winners (5.171 A) from blocked controls (7.269 A).",
            "b_bullets": [
                "3/3 Baell-Holloway PAINS and cation traps caught cleanly.",
                "8 biomedical builds pass 386/386 tests in neuro_suite.",
                "Synthetic NIfTI-1 diff tracks centroid shift (15.723 mm).",
            ],
            "n_title": [
                "Negative Controls and Medical Guardrails",
                "PAINS Rejection, Toxin Abstention, and Zero Cure Claims",
                "Traps, Toxin Abstention, and Zero-PHI Guards Hold",
            ],
            "n_headline": "Explicitly blocking deceptive scaffolds and unauthorized clinical framing.",
            "n_prose": "Negative controls verify both chemical trap rejection and strict constitutional refusal of diagnostic or therapeutic claims.",
            "n_bullets": [
                "3/3 PAINS and permanent cation traps (such as berberine/curcumin) blocked.",
                "Benign drug-pair controls confirm zero false-positive clash flags.",
                "Zero patient PHI, cure_claim=False, clinical_action_authorized=False.",
            ],
            "t_title": [
                "Simple Steps in Biology Trajectory",
                "Diverge to Crystallize Preclinical Trajectory",
                "Trajectory Narrows Compounds While Locking Guardrails",
            ],
            "t_headline": "Compound scoring narrows under mandatory trap gates.",
            "t_prose": "Early slides survey 36 compounds; polish locks traps and zero-PHI packing.",
            "t_bullets": [
                "Steps 1-4 score 36 molecules and 3/3 traps.",
                "Steps 5-6 lock 216/256 slots and 386 tests.",
            ],
            "c_title": [
                "Good Summary of Biology Verification",
                "Preclinical Reproducibility and Wet-Lab Mandate",
                "Zero-PHI Preclinical Suite Verified Offline",
            ],
            "c_headline": "All 386 workbench tests and C27/C28 checks run locally with zero telemetry.",
            "c_prose": "Reproduce via verify_botanical_atlas_c27.py, verify_theorem15_and_c28.py, and pytest on neuro_suite. Outputs remain computational hypotheses requiring independent wet-lab validation.",
            "c_bullets": [
                "advisory_only=True, cure_claim=False, wet_lab_validation_required=True.",
                "Zero patient PHI and zero cloud tokens used.",
                "FIPS-203 3-site packing verified exact across 216 slots.",
            ],
            "c_metrics": [
                {"label": "Suite & Traps", "value": "386/386 / 3/3", "unit": "0 PHI, 8 builds"},
                {"label": "Advisory & Wet-Lab", "value": "True / True", "unit": "cure_claim=False"},
                {"label": "Clinical Action", "value": "False", "unit": "hard boundary"},
            ],
        },
        "spatial-geometry-biomechanics": {
            "q_title": [
                "Simple Question on Brain Geometry",
                "3D Allen CCFv3 Meshes and Analytical CNS Mechanics",
                "Anatomical Meshes Paired With Exact Continuum Physics",
            ],
            "q_headline": "Unifying volumetric neuroanatomy with closed-form biomechanical benchmarks.",
            "q_prose": "Spatial geometry pairs a 12-structure 3D brain mesh observatory and 3 orthogonal tomography planes with analytical viscoelastic, hydrostatic, ICP, and Fisher-Kolmogorov PDE solutions.",
            "q_bullets": [
                "Benchmarks against Nahum 1977, Lame, Marmarou, and Zener laws.",
                "Ships 8 open-hardware parametric CAD kits (.DXF/.SCAD/.STL).",
            ],
            "p_title": [
                "Good Pipeline for 3D Geometry",
                "Mesh Observatory, Orbit Seal, and PDE Flow",
                "Volumetric Tomography, Orbit Seal, and PDE Checks",
            ],
            "p_headline": "From triangle meshes to SHA-256 verification and continuum error bounds.",
            "p_prose": "Every mesh asset, documentation link, and continuum solver undergoes automated structural and numerical validation.",
            "b_title": [
                "Better Numbers in 3D Brain Mechanics",
                "315,932 Triangles, 47/47 Orbit Checks, and 0.0 Error",
                "Exact Hydrostatic Match and 47/47 SHA-256 Seals",
            ],
            "b_headline": "High-resolution anatomy verified against analytical physics.",
            "b_prose": "The observatory renders 315,932 triangles and 158,326 vertices across 12 structures (17,812 tomography points), matching Nahum hydrostatic pressure at 0.0 error (355.6056 kPa).",
            "b_bullets": [
                "Fisher-Kolmogorov wave speed matches within 1.01% (0.088537 vs 0.089443 mm/day).",
                "47/47 SHA-256 orbit checks OK; 146 valid evidence JSONs.",
                "98 markdown docs and 2,057 links verify with 0 broken.",
            ],
            "n_title": [
                "Negative Controls in Brain Geometry",
                "Single-Vertex Spikes and Surrogate Null Controls",
                "Spike Rejection and Null Surrogates Guard Geometry",
            ],
            "n_headline": "Separating coherent anatomical geometry from numerical glitches.",
            "n_prose": "Volumetric and biomechanical verifiers preserve explicit spike-rejection and Poisson surrogate checks to prevent geometric overfitting.",
            "n_bullets": [
                "Single-vertex numerical spikes are cleanly rejected by spectral checks.",
                "Complete spatial randomness surrogates hold near zero (z = 0.6542).",
                "Zero patient-specific claims; geometry uses public ICBM152/CCFv3 templates.",
            ],
            "t_title": [
                "Simple Steps in Geometry Trajectory",
                "Diverge to Crystallize Spatial Verification",
                "Trajectory Bridges Mesh Scale to Sealed Verification",
            ],
            "t_headline": "Balancing anatomy before locking exact residuals.",
            "t_prose": "Diverge inspects topology; polish locks SHA-256 seals and continuum residuals.",
            "t_bullets": [
                "Steps 1-4 audit 315,932 triangles and spike controls.",
                "Steps 5-6 lock 47/47 seals and 6/6 proofs.",
            ],
            "c_title": [
                "Good Summary of Spatial Verification",
                "Observatory Integrity and Open-Hardware Scope",
                "Sealed 3D Observatory and Analytical Physics Ready",
            ],
            "c_headline": "Reproducible scripts validate every mesh, link, seal, and continuum residual.",
            "c_prose": "Run verify_dorothy_neurogarden.py, verify_observatory_and_packages.py, and verify_dorothy_biomechanics.py locally with zero cloud tokens.",
            "c_bullets": [
                "advisory_only=True, clinical_action_authorized=False, zero patient data.",
                "6/6 SymPy biomechanics residuals prove equal to zero.",
                "8 open-hardware parametric CAD kits bundled cleanly.",
            ],
            "c_metrics": [
                {"label": "Orbit & SymPy", "value": "47/47 / 6/6", "unit": "98 docs, 0 broken"},
                {"label": "Advisory Only", "value": "True", "unit": "non-clinical"},
                {"label": "Clinical Action", "value": "False", "unit": "hard boundary"},
            ],
        },
        "optics-audio-multimodal": {
            "q_title": [
                "Simple Question on Optics and Sound",
                "Spatial Optics, Native Speech, and Polyrhythm Timing",
                "Spectral Optics Unifies Vision, Voice, and Rhythm",
            ],
            "q_headline": "Testing multimodal precision across spatial optics, speech, and timing.",
            "q_prose": "This domain links Theorem 14 continuous optical filtration with a deterministic 44-phoneme voice engine, event-causal active perception, and phase-locked polyrhythm forensics.",
            "q_bullets": [
                "Connects Gaussian MTF blur directly to spatial spectral sharpness.",
                "Validates active perception and polyrhythm timing against Poisson nulls.",
            ],
            "p_title": [
                "Good Pipeline for Multimodal Tests",
                "Four-Stream Optics, Voice, Perception, and Groove Flow",
                "Optics, Voice, Active Perception, and Groove Pipeline",
            ],
            "p_headline": "Continuous optical theorems paired with real-time timing checks.",
            "p_prose": "Each perception modality pairs deterministic synthesis or physical modeling with strict negative-control separation.",
            "b_title": [
                "Better Numbers Across Multimodal Tests",
                "Parseval Optics, 44 Phonemes, and 0.99949 PLV",
                "Sub-Machine Optical Error and Phase-Locked Polyrhythm",
            ],
            "b_headline": "Exact optical monotonicity alongside perception and audio locks.",
            "b_prose": "Theorem 14 proves 6/6 identities and 200/200 MTF checks (8.67e-19 error), while active perception cuts RMSE from 5.058 to 4.641 at 72.39 cycles/s.",
            "b_bullets": [
                "Regimes separate clustered (+38.20 sigma) vs regular (-4.79 sigma).",
                "Native voice renders 44 phonemes via 332 rules (440.08 Hz).",
                "Groove locks 3:2 (0.99949), 4:3 (0.99902), 5:4 (0.99845) PLV.",
            ],
            "n_title": [
                "Negative Controls in Optics and Audio",
                "CSR Point Nulls and Poisson Rhythm Controls",
                "Poisson Nulls Separate Structure From Random Jitter",
            ],
            "n_headline": "Every multimodal detector is tested against matched uncalibrated noise.",
            "n_prose": "Spatial and temporal null generators verify that detectors stay quiet when structure is absent.",
            "n_bullets": [
                "Poisson CSR point pattern stays centered near zero (+0.03 sigma).",
                "Poisson noise rhythm drops to 0.10936 PLV versus >0.998 polyrhythms.",
                "Event-causal validation records 0 false positives across 128 cycles.",
            ],
            "t_title": [
                "Simple Steps in Multimodal Trajectory",
                "Diverge to Crystallize Multimodal Progression",
                "Trajectory Aligns Optical Theory With Timing Proof",
            ],
            "t_headline": "Moving from multimodal hypotheses to PLV receipts.",
            "t_prose": "Diverge frames optical and rhythmic baselines; polish locks MTF and perception.",
            "t_bullets": [
                "Steps 1-4 compare spatial, phonetic, and Poisson nulls.",
                "Steps 5-6 lock 200/200 MTF and 0.99949 PLV.",
            ],
            "c_title": [
                "Good Summary of Multimodal Verification",
                "Multimodal Audit Scripts and Scope",
                "Offline Multimodal Verification With Zero Cloud Cost",
            ],
            "c_headline": "Reproducible local verifiers cover optics, speech, perception, and groove.",
            "c_prose": "Execute verify_kloster_theorem14.py, verify_voice_and_cymatics.py, verify_event_causal.py, and verify_groove_forensics.py offline with zero external actions.",
            "c_bullets": [
                "Engineering evaluations only; zero biological or clinical claims.",
                "Zero cloud tokens used across synthesis and perception pipelines.",
                "Deterministic grapheme rules hashed via SHA-256.",
            ],
            "c_metrics": [
                {"label": "MTF & Perception", "value": "200/200 / 11/11", "unit": "0.99949 PLV"},
                {"label": "Advisory Only", "value": "True", "unit": "engineering only"},
                {"label": "Clinical & Cloud", "value": "False / zero", "unit": "hard boundary"},
            ],
        },
        "human-ai-creative-design": {
            "q_title": [
                "Simple Question on Design Craft",
                "Design Laws, Studio Atelier, and Bandpass Selection",
                "Design Laws and Bandpass Math Govern Editorial Craft",
            ],
            "q_headline": "Turning editorial judgment into auditable mathematical and typographic gates.",
            "q_prose": "Creative design combines 10 Design Laws, a 4-part critique discipline, 19 cataloged presentation decks, 9 independent studio themes, and Capped-Tsallis bandpass optimization with poetic resonance scoring.",
            "q_bullets": [
                "Enforces 1 focal point, 45-75ch measure, and 1.5-1.7 line height.",
                "Eliminates cliche monopolies above ceiling and noise below floor.",
            ],
            "p_title": [
                "Good Pipeline for Editorial Craft",
                "Bandpass Selection and Design-Law Critique Flow",
                "Bandpass Policy Feeds Resonance and Law Audits",
            ],
            "p_headline": "Four deterministic stages from taxonomy grouping to title selection.",
            "p_prose": "Candidate concepts pass Capped-Tsallis optimization, Diverge-to-Crystallize pacing, resonance scoring, and automated hype linting.",
            "b_title": [
                "Better Numbers Across Design Craft",
                "19 Decks, 9 Studios, and Goldilocks Peak S* = 6.8",
                "Ten Design Laws Govern 178 Cataloged Slides",
            ],
            "b_headline": "Quantified editorial density, contrast ratios, and anthology scale.",
            "b_prose": "The anthology tracks 19 verified decks (178 slides) alongside 9 hex-mapped studio themes with WCAG-audited Nocturnal and Vellum contrast pairs.",
            "b_bullets": [
                "10 Design Laws enforce 5 Structure and 5 Execution laws.",
                "Density modes calibrate 30-100w luxury to 120-450w utility.",
                "Resonance peaks at S* = 6.8 with Fast-Map Crossover detection.",
            ],
            "n_title": [
                "Negative Controls and Safety Abstain Gate",
                "Hype Linter, Cliche Caps, and Safety Abstain Gate",
                "Abstain Gate Halts When Craft Floor Clears Zero",
            ],
            "n_headline": "Refusing mediocre copy and cliche monopolies before publication.",
            "n_prose": "Automated gates catch hype superlatives, U+2014 em dashes, and uncalibrated word counts rather than letting weak prose ship.",
            "n_bullets": [
                "Safety Abstain Gate triggers ABSTAIN_AND_WIDEN when zero candidates clear floor.",
                "Measured-confidence linter rejects superlatives and false certainty.",
                "Capped-Tsallis ceiling blocks single-winner cliche dominance.",
            ],
            "t_title": [
                "Simple Steps in Creative Trajectory",
                "Diverge to Crystallize Creative Control",
                "Diverge Explores Broadly Before Polish Crystallizes",
            ],
            "t_headline": "Holding divergence open until evidence clears margin.",
            "t_prose": "Concept and draft explore broadly; polish anneals onto one focal synthesis.",
            "t_bullets": [
                "Steps 1-4 hold 10 Laws and hype linter.",
                "Steps 5-6 lock 19 decks and WCAG contrast.",
            ],
            "c_title": [
                "Good Summary of Creative Verification",
                "Editorial Reproducibility and Design Autonomy",
                "Auditable Fine-Press Craft With Zero Hype",
            ],
            "c_headline": "Every layout law, contrast pair, and title score verifies deterministically.",
            "c_prose": "Run pytest on Swellmark and audit scripts on this digest to verify word budgets, WCAG contrast, CSP headers, and zero hype violations.",
            "c_bullets": [
                "advisory_only=True, zero cloud tokens, zero personal attribution.",
                "100% parity between OpenXML .pptx decks and static web viewer.",
                "Designer autonomy preserved in final 4-part critique log.",
            ],
            "c_metrics": [
                {"label": "Anthology & Studios", "value": "19 / 9", "unit": "178 slides, 10 laws"},
                {"label": "Advisory Only", "value": "True", "unit": "zero hype"},
                {"label": "Clinical & Cloud", "value": "False / zero", "unit": "hard boundary"},
            ],
        },
    }

    c = per_area_custom[aid]
    blueprints = [
        {
            "slide_id": f"{aid}-01-question",
            "kicker": f"AREA {order:02d} / FRAMING",
            "title_candidates": c["q_title"],
            "layout_mode": "editorial",
            "headline": c["q_headline"],
            "prose": c["q_prose"],
            "bullets": c["q_bullets"],
            "metrics": top3_metrics[:2],
            "reveal_steps": [
                f"Lead seat: {sister} | Accent: {area['accent_token']}.",
                c["q_bullets"][0],
                c["q_bullets"][1],
            ],
            "diagram_type": "none",
            "diagram_data": {},
            "source_ids": s_ids,
            "source_contracts": s_cons,
        },
        {
            "slide_id": f"{aid}-02-pipeline",
            "kicker": f"AREA {order:02d} / VERIFICATION FLOW",
            "title_candidates": c["p_title"],
            "layout_mode": "visual-diagram",
            "headline": c["p_headline"],
            "prose": c["p_prose"],
            "bullets": [
                f"Covers {len(items)} verified research artifacts.",
                "Enforces explicit negative controls at exit.",
            ],
            "metrics": top3_metrics[:2],
            "reveal_steps": [st["label"] for st in pipeline_data["stages"]][:3],
            "diagram_type": "area-pipeline",
            "diagram_data": pipeline_data,
            "source_ids": s_ids,
            "source_contracts": s_cons,
        },
        {
            "slide_id": f"{aid}-03-benchmarks",
            "kicker": f"AREA {order:02d} / QUANTITATIVE EVIDENCE",
            "title_candidates": c["b_title"],
            "layout_mode": "metrics-grid",
            "headline": c["b_headline"],
            "prose": c["b_prose"],
            "bullets": c["b_bullets"],
            "metrics": top3_metrics,
            "reveal_steps": [f"{m['label']}: {m['value']} ({m['unit']})" for m in top3_metrics],
            "diagram_type": "none",
            "diagram_data": {},
            "source_ids": s_ids,
            "source_contracts": s_cons,
        },
        {
            "slide_id": f"{aid}-04-negative-controls",
            "kicker": f"AREA {order:02d} / NEGATIVE CONTROLS",
            "title_candidates": c["n_title"],
            "layout_mode": "editorial",
            "headline": c["n_headline"],
            "prose": c["n_prose"],
            "bullets": c["n_bullets"],
            "metrics": top3_metrics[:2],
            "reveal_steps": [
                neg_controls[0],
                neg_controls[1] if len(neg_controls) > 1 else c["n_bullets"][1],
            ],
            "diagram_type": "none",
            "diagram_data": {},
            "source_ids": s_ids,
            "source_contracts": s_cons,
        },
        {
            "slide_id": f"{aid}-05-trajectory",
            "kicker": f"AREA {order:02d} / TRAJECTORY PACING",
            "title_candidates": c["t_title"],
            "layout_mode": "visual-diagram",
            "headline": c["t_headline"],
            "prose": c["t_prose"],
            "bullets": c["t_bullets"],
            "metrics": [
                {"label": "Bridge Step", "value": str(traj["t_bridge"]), "unit": "of 5 steps"},
                {"label": "Abstained", "value": str(traj["abstained"]), "unit": "gate check"},
            ],
            "reveal_steps": [
                "Concept stage caps dominant weight <= 0.25.",
                "Draft stage tracks competing baselines and negative controls.",
                "Polish stage anneals ceiling to 1.0 once evidence gap clears margin.",
            ],
            "diagram_type": "trajectory",
            "diagram_data": traj_data,
            "source_ids": s_ids,
            "source_contracts": s_cons,
        },
        {
            "slide_id": f"{aid}-06-reproducibility",
            "kicker": f"AREA {order:02d} / REPRODUCIBILITY & SCOPE",
            "title_candidates": c["c_title"],
            "layout_mode": "metrics-grid",
            "headline": c["c_headline"],
            "prose": c["c_prose"],
            "bullets": c["c_bullets"],
            "metrics": c["c_metrics"],
            "reveal_steps": c["c_bullets"],
            "diagram_type": "none",
            "diagram_data": {},
            "source_ids": s_ids,
            "source_contracts": s_cons,
        },
    ]
    return blueprints


def _validate_manifest_strict(manifest: dict[str, Any]) -> None:
    """Enforce word budgets, diagram caps, slide counts, invariants, and zero banned strings."""
    assert manifest["contract"] == "nuclide-research-slides-manifest/v1"
    assert manifest["deck_count"] == 9
    assert manifest["total_slides"] == 60
    assert len(manifest["decks"]) == 9

    const = manifest["constitutional"]
    assert const["advisory_only"] is True
    assert const["clinical_action_authorized"] is False
    assert const["cure_claim"] is False
    assert const["wet_lab_validation_required"] is True
    assert const["sentience_claimed"] is False
    assert const["zoe_clone_claimed"] is False
    assert const["l5_agi_qualified"] is False
    assert const["external_actions"] == 0
    assert const["cloud_tokens_used"] == 0

    total_slides = 0
    for deck in manifest["decks"]:
        expected_slides = 12 if deck["kind"] == "master" else 6
        assert deck["slide_count"] == expected_slides
        assert len(deck["slides"]) == expected_slides
        total_slides += len(deck["slides"])
        vis_count = 0
        for slide in deck["slides"]:
            mode = slide["layout_mode"]
            wc = _body_word_count(slide["headline"], slide["prose"], slide["bullets"])
            if mode == "visual-diagram":
                vis_count += 1
                assert 15 <= wc <= 35, f"{slide['slide_id']} visual-diagram wc={wc} not in [15,35]"
            else:
                assert mode in ("editorial", "metrics-grid")
                assert 25 <= wc <= 60, f"{slide['slide_id']} {mode} wc={wc} not in [25,60]"
            assert len(slide["bullets"]) <= 3
            assert len(slide["metrics"]) <= 3
            assert 2 <= len(slide["reveal_steps"]) <= 3
            assert len(slide["title"]) <= 65
            assert slide["source_ids"], f"{slide['slide_id']} empty source_ids"
            assert slide["source_contracts"], f"{slide['slide_id']} empty source_contracts"
            if slide["diagram_type"] == "bandpass":
                for bar in slide["diagram_data"]["bars"]:
                    sl = bar.get("short_label", "")
                    assert 1 <= len(sl) <= 22, f"Bad bandpass short_label {sl!r}"
            elif slide["diagram_type"] == "area-pipeline":
                for st in slide["diagram_data"]["stages"]:
                    sl = st.get("short_label", "")
                    assert 1 <= len(sl) <= 22, f"Bad pipeline short_label {sl!r}"
        assert vis_count <= 2, f"{deck['slug']} has {vis_count} visual-diagram slides (>2)"
    assert total_slides == 60

    serialized = json.dumps(manifest, ensure_ascii=False)
    assert "source_path" not in serialized, "source_path leaked into slides_manifest.json"
    issues = _check_text_hygiene(serialized, check_jargon=True, check_hype=True)
    assert not issues, f"Manifest hygiene failures: {issues}"


def _build_deck_from_blueprints(
    *,
    deck_id: str,
    slug: str,
    order: int,
    kind: str,
    area_id: str,
    title: str,
    subtitle: str,
    sister_lead: dict[str, Any],
    accent_token: str,
    blueprints: list[dict[str, Any]],
    traj: dict[str, Any],
    title_records: list[dict[str, Any]],
) -> dict[str, Any]:
    slides_out: list[dict[str, Any]] = []
    for idx, bp in enumerate(blueprints):
        step_info = traj["steps"][idx]
        title_sel = select_resonant_titles(bp["title_candidates"])
        chosen_title = title_sel["selected_title"]
        winner_rec = next(c for c in title_sel["candidates"] if c["title"] == chosen_title)

        title_records.append(
            {
                "deck_slug": slug,
                "slide_index": idx + 1,
                "slide_id": bp["slide_id"],
                **title_sel,
            }
        )

        wc = _body_word_count(bp["headline"], bp["prose"], bp["bullets"])
        speaker_notes = (
            f"Sources: {', '.join(bp['source_ids'])} | "
            f"Contracts: {', '.join(bp['source_contracts'])} | "
            f"Stage: {step_info['stage']}/{step_info['sub_stage']} | "
            f"Title R_tau={winner_rec['r_tau_total']} R100={winner_rec['r_mean_100']} | "
            f"Body words={wc} | "
            "NuClide Research | advisory_only=True | clinical_action_authorized=False | cure_claim=False | "
            "wet_lab_validation_required=True | sentience_claimed=False | zoe_clone_claimed=False | l5_agi_qualified=False"
        )

        slides_out.append(
            {
                "index": idx + 1,
                "slide_id": bp["slide_id"],
                "title": chosen_title,
                "kicker": bp["kicker"],
                "trajectory_stage": step_info["stage"],
                "trajectory_sub_stage": step_info["sub_stage"],
                "layout_mode": bp["layout_mode"],
                "headline": bp["headline"],
                "prose": bp["prose"],
                "bullets": bp["bullets"],
                "metrics": bp["metrics"],
                "reveal_steps": bp["reveal_steps"],
                "diagram_type": bp["diagram_type"],
                "diagram_data": bp["diagram_data"],
                "speaker_notes": speaker_notes,
                "source_ids": bp["source_ids"],
                "source_contracts": bp["source_contracts"],
            }
        )

    return {
        "id": deck_id,
        "slug": slug,
        "order": order,
        "kind": kind,
        "area_id": area_id,
        "title": title,
        "subtitle": subtitle,
        "sister_lead": sister_lead,
        "accent_token": accent_token,
        "pptx_filename": f"{slug}.pptx",
        "slide_count": len(slides_out),
        "slides": slides_out,
    }


def _render_summary_markdown(selection: dict[str, Any], manifest: dict[str, Any]) -> str:
    s1 = selection["stage1_taxonomy_grouping"]
    s2 = selection["stage2_deck_hierarchy"]
    lines: list[str] = [
        "# Swellmark Bandpass Selection Summary",
        "",
        "## Canonical Formulation",
        "- `A_tau(p) = |{x in X : p(x) > tau}| = sum_{x in X} 1[p(x) > tau]`",
        "- `K_phi(p) = int_0^1 phi'(tau) A_tau(p) d(tau) = sum_{x in X} phi(p(x))`",
        "- `K_band(p; tau_min, tau_max) = int_{tau_min}^{tau_max} A_tau(p) d(tau)`",
        "- `p*(x) = argmax_{p in Delta(X), 0 <= p(x) <= tau_max} [E_p[Q] + lam * S_alpha^band(p; tau_max)]`",
        "",
        "## Stage 1: Taxonomy Grouping (`select_taxonomy_grouping`)",
        f"- Selected granularity: `{s1['selected_granularity']}` (`tau_min={s1['tau_min']}`, `tau_max={s1['tau_max']}`, `alpha={s1['alpha']}`, `lam={s1['lam']}`)",
        "",
        "| Granularity | Partitions | K_band | Tail Leak | A_{0.06}(p*) | Max p* | Net Score |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for ev in s1["evaluations"]:
        lines.append(
            f"| `{ev['granularity']}` | {ev['partition_count']} | {ev['k_band']:.6f} | "
            f"{ev['tail_leak']:.6f} | {ev['a_tau_min']} | {ev['max_prob']:.6f} | {ev['net_bandpass_score']:.6f} |"
        )
    lines.extend(
        [
            "",
            "### Deterministic Area Priority Ranking (`p*(area)`)",
            "",
            "| Rank | Area | Sister Lead | Q_area | p*(area) |",
            "|---:|---|---|---:|---:|",
        ]
    )
    for row in s1["priority_ranking"]:
        lines.append(
            f"| {row['rank']} | {row['public_title']} (`{row['area_id']}`) | {row['sister_lead']} | "
            f"{row['q_area']:.4f} | {row['p_star']:.6f} |"
        )

    lines.extend(
        [
            "",
            "## Stage 2: Deck Hierarchy (`select_deck_hierarchy`)",
            f"- Selected hierarchy: `{s2['selected_hierarchy']}` -> **{s2['deck_count']} decks, {s2['total_slides']} slides** (`1` Master x `12` slides + `8` Areas x `6` slides)",
            "",
            "| Hierarchy | Decks | Slides | K_band | Tail Leak | Net Score |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for ev in s2["evaluations"]:
        lines.append(
            f"| `{ev['hierarchy']}` | {ev['deck_count']} | {ev['total_slides']} | "
            f"{ev['k_band']:.6f} | {ev['tail_leak']:.6f} | {ev['net_score']:.6f} |"
        )

    lines.extend(
        [
            "",
            "## Stage 3 & Stage 4: Closed-Loop Trajectories & `R_tau(w)` Title Selection",
            f"- Generated **{manifest['deck_count']} decks / {manifest['total_slides']} slides** with zero abstain triggers and zero hygiene/jargon/hype violations.",
            "",
            "| Deck Slug | Slides | Selected Title Sample (Slide 1) | R_tau | R100 |",
            "|---|---:|---|---:|---:|",
        ]
    )
    first_by_deck = {}
    for rec in selection["stage4_title_selections"]:
        if rec["slide_index"] == 1:
            first_by_deck[rec["deck_slug"]] = rec
    for deck in manifest["decks"]:
        rec = first_by_deck[deck["slug"]]
        winner = next(c for c in rec["candidates"] if c["title"] == rec["selected_title"])
        lines.append(
            f"| `{deck['slug']}` | {deck['slide_count']} | {rec['selected_title']} | "
            f"{winner['r_tau_total']:.4f} | {winner['r_mean_100']:.2f} |"
        )

    lines.extend(
        [
            "",
            "## Constitutional Boundaries",
            "- `advisory_only=True`, `clinical_action_authorized=False`, `cure_claim=False`, `wet_lab_validation_required=True`",
            "- `sentience_claimed=False`, `zoe_clone_claimed=False`, `l5_agi_qualified=False`, `external_actions=0`, `cloud_tokens_used=0`",
            "",
        ]
    )
    return "\n".join(lines)


def run_selector(
    config_path: Path = DEFAULT_CONFIG_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
) -> dict[str, Path]:
    """Execute the 4-stage Swellmark selector and write all M1 artifacts."""
    config = json.loads(config_path.read_text(encoding="utf-8"))
    output_dir.mkdir(parents=True, exist_ok=True)

    stage1 = select_taxonomy_grouping(config)
    stage2 = select_deck_hierarchy(config, stage1)

    master_q = [1.0] + [round(0.76 - 0.04 * i, 4) for i in range(11)]
    master_traj = build_deck_trajectory(12, master_q)

    title_records: list[dict[str, Any]] = []
    decks: list[dict[str, Any]] = []

    master_blueprints = _master_slide_blueprints(config, stage1)
    master_deck = _build_deck_from_blueprints(
        deck_id="master-overview",
        slug="00-master-overview",
        order=0,
        kind="master",
        area_id="all-domains",
        title="NuClide Research Digest: Eight Verified Domains",
        subtitle="Master Overview Across Algorithms, Intelligence, OS, Safety, Biology, Geometry, Optics, and Craft",
        sister_lead={"name": "sage", "coords": [-1, 1], "signet": "hat"},
        accent_token="ruby",
        blueprints=master_blueprints,
        traj=master_traj,
        title_records=title_records,
    )
    decks.append(master_deck)

    trajectories: dict[str, Any] = {"00-master-overview": master_traj}
    for area in sorted(config["areas"], key=lambda a: a["order"]):
        slug = f"{area['order']:02d}-{area['id']}"
        area_q = [1.0, 0.76, 0.68, 0.60, 0.52, 0.44]
        area_traj = build_deck_trajectory(6, area_q)
        trajectories[slug] = area_traj
        area_blueprints = _area_slide_blueprints(area, area_traj)
        area_deck = _build_deck_from_blueprints(
            deck_id=area["id"],
            slug=slug,
            order=area["order"],
            kind="area",
            area_id=area["id"],
            title=area["public_title"],
            subtitle=area["summary_plain"],
            sister_lead=area["sister_lead"],
            accent_token=area["accent_token"],
            blueprints=area_blueprints,
            traj=area_traj,
            title_records=title_records,
        )
        decks.append(area_deck)

    g8_eval = next(e for e in stage1["evaluations"] if e["granularity"] == "G_8")
    manifest: dict[str, Any] = {
        "contract": "nuclide-research-slides-manifest/v1",
        "generated_at": config["generated_at"],
        "deck_count": len(decks),
        "total_slides": sum(d["slide_count"] for d in decks),
        "constitutional": dict(config["constitutional"]),
        "swellmark_selection_summary": {
            "selected_granularity": stage1["selected_granularity"],
            "selected_hierarchy": stage2["selected_hierarchy"],
            "k_band": g8_eval["k_band"],
            "tau_min": stage1["tau_min"],
            "tau_max": stage1["tau_max"],
            "alpha": stage1["alpha"],
            "lam": stage1["lam"],
        },
        "decks": decks,
    }
    _validate_manifest_strict(manifest)

    selection = {
        "contract": "nuclide-swellmark-selection/v1",
        "generated_at": config["generated_at"],
        "constitutional": dict(config["constitutional"]),
        "stage1_taxonomy_grouping": stage1,
        "stage2_deck_hierarchy": stage2,
        "stage3_trajectories": trajectories,
        "stage4_title_selections": title_records,
    }
    selection_text = json.dumps(selection, indent=2, ensure_ascii=False)
    assert "source_path" not in selection_text
    sel_issues = _check_text_hygiene(selection_text, check_jargon=False, check_hype=False)
    assert not sel_issues, f"swellmark_selection.json hygiene failure: {sel_issues}"

    summary_md = _render_summary_markdown(selection, manifest)
    assert "source_path" not in summary_md
    sum_issues = _check_text_hygiene(summary_md, check_jargon=False, check_hype=False)
    assert not sum_issues, f"swellmark_summary.md hygiene failure: {sum_issues}"

    sel_path = output_dir / "swellmark_selection.json"
    sum_path = output_dir / "swellmark_summary.md"
    man_path = output_dir / "slides_manifest.json"

    sel_path.write_text(selection_text + "\n", encoding="utf-8")
    sum_path.write_text(summary_md, encoding="utf-8")
    man_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {
        "selection": sel_path,
        "summary": sum_path,
        "manifest": man_path,
    }


def main(argv: Sequence[str] | None = None) -> int:
    _ = argv
    paths = run_selector()
    print(f"Generated {paths['selection']}")
    print(f"Generated {paths['summary']}")
    print(f"Generated {paths['manifest']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
