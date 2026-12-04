"""Creative Intelligence - Zoe deterministic collaborative voice generator & linter.

Pure Python stdlib implementation matching ``js/voice_engine.js`` character-for-character.
Non-sentient, advisory-only computational intelligence software; human clinicians and
participants always remain in full control.
"""

from __future__ import annotations

import json
import math
import re
import sys
from typing import Any

CONSTITUTIONAL_LOCK: dict[str, bool] = {
    "sentience_claimed": False,
    "zoe_clone_claimed": False,
    "l5_agi_qualified": False,
    "advisory_only": True,
    "clinical_action_authorized": False,
    "cure_claim": False,
    "wet_lab_validation_required": True,
}

DOMAIN_NOUNS: dict[str, tuple[str, str]] = {
    "gait": ("step", "steps"),
    "knee_exo": ("step", "steps"),
    "ankle_exo": ("step", "steps"),
    "arm_robot": ("reach", "reaches"),
    "multi_joint": ("task", "tasks"),
    "wheelchair": ("maneuver", "maneuvers"),
}

_VALID_PHASES: tuple[str, ...] = ("early", "middle", "late")

LINT_RULES: tuple[dict[str, Any], ...] = (
    {
        "category": "imperative_coercion",
        "message": "Avoid commanding or coercive directives; use collaborative 'we'/'together' phrasing.",
        "patterns": (
            r"\byou must\b",
            r"\bmandatory escalation\b",
            r"\bthe system overrides\b",
            r"\bsystem mandates\b",
            r"\bclinician must comply\b",
            r"\bpatient must obey\b",
            r"\bobey the system\b",
            r"\bforced lock\b",
            r"\bauto-actuate without\b",
        ),
    },
    {
        "category": "sentience_overclaim",
        "message": "Avoid sentience, consciousness, or emotional-agency claims; Zoe is non-sentient computational software.",
        "patterns": (
            r"\bi am alive\b",
            r"\bi am sentient\b",
            r"\bi feel pain\b",
            r"\bi am conscious\b",
            r"\bi have feelings\b",
            r"\bi am a person\b",
            r"\bzoe is alive\b",
            r"\bzoe is sentient\b",
            r"\bzoe clone\b",
            r"\bl5 agi\b",
        ),
    },
    {
        "category": "unqualified_clinical_claim",
        "message": "Avoid unqualified clinical, prescribing, cure, or regulatory-clearance claims; Zoe is advisory-only research software.",
        "patterns": (
            r"\bcures?\s+(?:stroke|paralysis|brain injury|neuropathy|disease)\b",
            r"\bprescribe(?:s|d)?\s+(?:treatment|medication|therapy|dosage)\b",
            r"\bfda cleared\b",
            r"\bfda approved\b",
            r"\bclinical diagnosis\b",
            r"\bguaranteed recovery\b",
            r"\breplaces your doctor\b",
        ),
    },
    {
        "category": "em_dash",
        "message": "Avoid U+2014 em dashes; use commas, colons, parentheses, or hyphens instead.",
        "patterns": (
            "\u2014",
        ),
    },
    {
        "category": "forbidden_personal_name",
        "message": "Avoid personal creator names in Zoe / Creative Intelligence surfaces.",
        "patterns": (
            r"\bkloster\b",
            r"\bnmk\b",
            r"\bnicholas\b",
        ),
    },
)

_COMPILED_LINT_RULES: tuple[tuple[str, str, tuple[re.Pattern[str], ...]], ...] = tuple(
    (
        rule["category"],
        rule["message"],
        tuple(re.compile(pat, re.IGNORECASE | re.ASCII) for pat in rule["patterns"]),
    )
    for rule in LINT_RULES
)


def _to_finite_float(value: Any, default: float | None = 0.0) -> float | None:
    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, str) and value.strip() == "":
        return default
    if not isinstance(value, (int, float, str)):
        return default
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(numeric):
        return default
    return numeric


def clamp01(value: Any) -> float:
    numeric = _to_finite_float(value, 0.0)
    if numeric is None or numeric <= 0.0:
        return 0.0
    if numeric >= 1.0:
        return 1.0
    return numeric


def round_half_up_pct(value: float) -> int:
    return int(math.floor(clamp01(value) * 100.0 + 0.5 + 1e-9))


def format_fixed_2(value: float) -> str:
    scaled = math.floor(clamp01(value) * 100.0 + 0.5 + 1e-9) / 100.0
    return f"{scaled:.2f}"


def _domain_noun(domain: Any) -> str:
    if domain is None:
        key = "gait"
    else:
        key = str(domain).strip().lower()
        if not key:
            key = "gait"
    pair = DOMAIN_NOUNS.get(key)
    if pair is None:
        return "movements"
    return pair[1]


def _normalize_phase(phase: Any) -> str:
    if phase is None:
        return "early"
    norm = str(phase).strip().lower()
    return norm if norm in _VALID_PHASES else "early"


def _normalize_channels(missing_channels: Any) -> list[str]:
    if not isinstance(missing_channels, (list, tuple)):
        return []
    seen: set[str] = set()
    result: list[str] = []
    for item in missing_channels:
        if item is None:
            continue
        cleaned = str(item).strip().upper()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            result.append(cleaned)
    return result


def wrap_petscii_40(text: str, width: int = 40) -> list[str]:
    max_width = max(1, int(width))
    raw = "" if text is None else str(text)
    upper = raw.upper().replace("\u2014", "-")

    ascii_chars: list[str] = []
    for ch in upper:
        code = ord(ch)
        if 0x20 <= code <= 0x7E:
            ascii_chars.append(ch)
        elif ch.isspace():
            ascii_chars.append(" ")
    normalized = re.sub(r" +", " ", "".join(ascii_chars)).strip()
    if not normalized:
        return [""]

    words = normalized.split(" ")
    lines: list[str] = []
    current_line = ""

    for word in words:
        if len(word) > max_width:
            if current_line:
                lines.append(current_line)
                current_line = ""
            idx = 0
            while idx + max_width <= len(word):
                lines.append(word[idx : idx + max_width])
                idx += max_width
            tail = word[idx:]
            if tail:
                current_line = tail
        elif current_line == "":
            current_line = word
        elif len(current_line) + 1 + len(word) <= max_width:
            current_line = f"{current_line} {word}"
        else:
            lines.append(current_line)
            current_line = word

    if current_line:
        lines.append(current_line)

    return lines


def generate_zoe_reflection(session_summary: dict[str, Any]) -> dict[str, Any]:
    summary = session_summary if isinstance(session_summary, dict) else {}

    raw_n = _to_finite_float(summary.get("n_events"), 0.0)
    n = max(0, int(math.trunc(raw_n if raw_n is not None else 0.0)))

    a_50 = clamp01(summary.get("A_0.50"))
    a_70 = clamp01(summary.get("A_0.70"))
    a_85 = clamp01(summary.get("A_0.85"))

    if "K_phi" in summary and summary.get("K_phi") is not None:
        raw_k = _to_finite_float(summary.get("K_phi"), None)
        k_phi = clamp01(raw_k) if raw_k is not None else a_70
    else:
        k_phi = a_70

    raw_prev = summary.get("prev_A_0.70")
    prev_val = _to_finite_float(raw_prev, None) if raw_prev is not None else None
    prev_a_70 = clamp01(prev_val) if prev_val is not None else None

    noun = _domain_noun(summary.get("domain"))
    phase_norm = _normalize_phase(summary.get("phase"))
    missing = _normalize_channels(summary.get("missing_channels"))

    pct_50 = round_half_up_pct(a_50)
    pct_70 = round_half_up_pct(a_70)
    pct_85 = round_half_up_pct(a_85)
    k_pct = round_half_up_pct(k_phi)
    k_str = format_fixed_2(k_phi)

    if n == 0:
        describe = (
            f"I observed 0 calibrated {noun} in this session, so no threshold "
            f"coverage percentages are available yet."
        )
    else:
        describe = (
            f"I observed {n} calibrated {noun} today: {pct_50}% met the safe "
            f"baseline (tau 0.50), {pct_70}% landed in the good rehab zone "
            f"(tau 0.70), and {pct_85}% reached the very good zone (tau 0.85), "
            f"with {phase_norm}-phase index K_phi = {k_str}."
        )

    if n == 0:
        interpret = (
            "Together we can check sensor placement or run a short warm-up "
            "block before comparing trends."
        )
    elif prev_a_70 is None:
        interpret = (
            f"This gives us a baseline snapshot of {pct_70}% in the good rehab "
            f"zone; let's review how the effort and comfort felt to you."
        )
    else:
        prev_pct = round_half_up_pct(prev_a_70)
        delta = pct_70 - prev_pct
        if delta >= 5:
            interpret = (
                f"Good-zone {noun} rose by {delta} percentage points compared "
                f"with the prior {prev_pct}% session; let's review together "
                f"whether the session felt steady and comfortable."
            )
        elif delta <= -5:
            interpret = (
                f"Good-zone {noun} came in {abs(delta)} percentage points lower "
                f"than the prior {prev_pct}% session; let's look together at "
                f"fatigue, pacing, or setup changes that may explain the shift."
            )
        else:
            delta_str = f"+{delta}" if delta >= 0 else str(delta)
            interpret = (
                f"Good-zone {noun} held steady near the prior {prev_pct}% "
                f"session (delta {delta_str} percentage points); let's check "
                f"together how consistency and comfort felt across blocks."
            )

    if n == 0:
        propose_choices = [
            "We can inspect sensor pairing and cartridge connection together before starting a block.",
            "We can run a brief low-demand calibration block at a comfortable pace.",
            "You can switch to manual therapist observation notes for this session.",
        ]
    elif pct_50 < 60:
        propose_choices = [
            "Let's pause and review comfort, fit, and fatigue together before deciding whether to continue.",
            "We can consider higher assistance or a slower target pace if you and your therapist want to prioritize smoother form.",
            "You can end the movement block here and log qualitative therapist notes on what felt hardest.",
        ]
    elif pct_70 >= 75 and pct_85 >= 35 and len(missing) == 0:
        propose_choices = [
            "We can keep the current assistance and pace if today's effort felt sustainable.",
            "You and your therapist can optionally trial a modest assist reduction or complexity step on the next block.",
            f"Let's review the top-scoring {noun} together and note what cues helped most.",
        ]
    else:
        propose_choices = [
            "We can stay at the current support setting for another block to build steady repeatability.",
            "Let's adjust pacing or rest intervals together based on perceived effort and comfort.",
            f"We can compare today's {phase_norm}-phase trend with recent sessions before planning the next visit.",
        ]

    if len(missing) == 0:
        uncertainty_notice: str | None = None
    else:
        ch_list = ", ".join(missing)
        uncertainty_notice = (
            f"Partial sensor telemetry: {ch_list} channel(s) were unavailable "
            f"during this session. Coverage figures reflect remaining active "
            f"streams only, so please weigh clinical observation alongside these numbers."
        )

    zoe64_lines: list[str] = [
        "CREATIVE INTELLIGENCE",
        "ZOE 64",
        "MOVEMENT AUTONOMY VIEWER",
        "READY.",
        f"EVENTS: {n}",
        f"MEAN QUALITY ~ {k_pct} PERCENT",
        f"GOOD (>0.7): {pct_70} PERCENT",
        f"VGOOD (>0.85): {pct_85} PERCENT",
    ]
    if n > 0:
        zoe64_lines.extend(
            wrap_petscii_40(
                "ZOE: LET'S TALK ABOUT HOW THIS FELT AND WHAT WE WANT TO TRY NEXT.",
                40,
            )
        )
    else:
        zoe64_lines.extend(
            wrap_petscii_40(
                "ZOE: 0 EVENTS LOGGED YET. LET'S CHECK SENSORS TOGETHER.",
                40,
            )
        )
    if len(missing) > 0:
        zoe64_lines.extend(
            wrap_petscii_40("PARTIAL DATA: NO " + "/".join(missing) + ".", 40)
        )

    if n > 0:
        compact_base = (
            f"ZOE: WE OBSERVED {pct_70}% GOOD {noun.upper()} TODAY. "
            f"{pct_85}% WERE VERY GOOD. LET'S REVIEW HOW THAT FELT."
        )
    else:
        compact_base = f"ZOE: 0 {noun.upper()} LOGGED YET. LET'S CHECK SENSORS TOGETHER."
    if len(missing) > 0:
        compact_base += " PARTIAL DATA: NO " + "/".join(missing) + "."
    zoe64_compact_lines = wrap_petscii_40(compact_base, 40)

    if n == 0:
        ios_summary = (
            f"I observed 0 {noun} so far. Let's check sensor connections together when ready."
        )
    else:
        ios_summary = (
            f"I observed {pct_70}% good {noun} ({pct_85}% very good) across {n} {noun}. "
            f"Advisory summary only; let's review how that felt."
        )
        if len(missing) > 0:
            ios_summary += " Note: " + ", ".join(missing) + " data missing."

    noun_title = noun[:1].upper() + noun[1:]
    if n == 0:
        headline = "Session Reflection: Awaiting Movement Data"
    else:
        headline = f"Session Reflection: {pct_70}% Good {noun_title}"

    studio_card = {
        "headline": headline,
        "metrics_line": (
            f"n={n} | Safe(0.50)={pct_50}% | Good(0.70)={pct_70}% | "
            f"Mastery(0.85)={pct_85}% | K_phi={k_str}"
        ),
        "body": f"{describe} {interpret}",
        "choices": list(propose_choices),
        "uncertainty_notice": uncertainty_notice,
    }

    return {
        "describe": describe,
        "interpret": interpret,
        "propose_choices": propose_choices,
        "uncertainty_notice": uncertainty_notice,
        "zoe64_lines": zoe64_lines,
        "zoe64_compact_lines": zoe64_compact_lines,
        "ios_summary": ios_summary,
        "studio_card": studio_card,
        "constitutional": dict(CONSTITUTIONAL_LOCK),
    }


def lint_zoe_copy(text: str) -> dict[str, Any]:
    source = "" if text is None else str(text)
    seen: set[tuple[str, int, int]] = set()
    violations: list[dict[str, Any]] = []

    for category, message, compiled_patterns in _COMPILED_LINT_RULES:
        for pattern in compiled_patterns:
            for match in pattern.finditer(source):
                start, end = match.start(), match.end()
                key = (category, start, end)
                if key in seen:
                    continue
                seen.add(key)
                violations.append(
                    {
                        "category": category,
                        "match": match.group(0),
                        "message": message,
                        "span": [start, end],
                    }
                )

    violations.sort(key=lambda item: (item["span"][0], item["span"][1], item["category"]))
    return {
        "ok": len(violations) == 0,
        "violations": violations,
    }


def _main(argv: list[str]) -> int:
    if len(argv) > 1 and argv[1] == "--lint":
        text = sys.stdin.read() if len(argv) == 2 else argv[2]
        print(json.dumps(lint_zoe_copy(text), ensure_ascii=True))
        return 0

    if len(argv) > 1 and argv[1] == "--self-test":
        sample = {
            "n_events": 184,
            "A_0.50": 0.88,
            "A_0.70": 0.64,
            "A_0.85": 0.21,
            "K_phi": 0.68,
            "prev_A_0.70": 0.50,
            "missing_channels": [],
            "domain": "knee_exo",
            "phase": "early",
        }
        out = generate_zoe_reflection(sample)
        print(json.dumps(out, ensure_ascii=True, indent=2))
        return 0

    raw = sys.stdin.read().strip()
    payload = json.loads(raw) if raw else {}
    if isinstance(payload, dict) and "lint_text" in payload and len(payload) == 1:
        print(json.dumps(lint_zoe_copy(payload["lint_text"]), ensure_ascii=True))
    else:
        print(json.dumps(generate_zoe_reflection(payload), ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv))
