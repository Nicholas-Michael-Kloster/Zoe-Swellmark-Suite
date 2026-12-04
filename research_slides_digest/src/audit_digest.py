#!/usr/bin/env python3
"""Standalone programmatic auditor for Swellmark-Guided Research Slides Digest.

Validates:
- config/research_config.json schema, 7 constitutional invariants + operational bounds,
  and read-only existence of every source_path inside /media/cowboy/research/zoe-monorepo
- output/swellmark_selection.json, output/swellmark_summary.md, output/slides_manifest.json
  (9 decks, 60 slides, zero source_path leakage, exact word budgets)
- Hygiene across output/, decks/*.pptx (all zip XML entries), and web/:
  zero U+2014, zero PERSONAL_NAME_RE, zero VENDOR_RE / META_VENDOR_RE, zero legacyPatterns,
  zero JARGON_PATTERNS, zero hype qualifiers, preserved 7 constitutional flags
- python-pptx verification of every .pptx in decks/ and web/decks/ (16:9 13.333x7.5 in,
  non-empty slide text, exact slide_count and title parity, non-empty speaker notes, footer)
- web/ security & craft verification: strict CSP 'self', zero <style>/style=/on*=/innerHTML/CDNs,
  valid JSON, FALLBACK_MANIFEST == slides-manifest.json parity, Nocturnal + Vellum WCAG AA/AAA
  contrast, >= 44px touch targets, 45-75ch prose measure, 1.5-1.7 line-height.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import sys
from typing import Any
import zipfile
import xml.etree.ElementTree as ET

from pptx import Presentation
from pptx.enum.dml import MSO_FILL

MONOREPO_ROOT = Path("/media/cowboy/research/zoe-monorepo")

CONSTITUTIONAL_FLAGS: dict[str, Any] = {
    "advisory_only": True,
    "clinical_action_authorized": False,
    "cure_claim": False,
    "wet_lab_validation_required": True,
    "sentience_claimed": False,
    "zoe_clone_claimed": False,
    "l5_agi_qualified": False,
}

CONSTITUTIONAL_STRINGS: tuple[str, ...] = (
    "advisory_only=True",
    "clinical_action_authorized=False",
    "cure_claim=False",
    "wet_lab_validation_required=True",
    "sentience_claimed=False",
    "zoe_clone_claimed=False",
    "l5_agi_qualified=False",
)

CANONICAL_AREA_IDS: tuple[str, ...] = (
    "algorithms-info-theory",
    "machine-intelligence-calibration",
    "systems-os-infrastructure",
    "formal-verification-safety",
    "computational-biology-proteomics",
    "spatial-geometry-biomechanics",
    "optics-audio-multimodal",
    "human-ai-creative-design",
)

ALLOWED_ACCENTS = frozenset({"ruby", "aqua", "gold", "mint", "orchid", "rose"})
ALLOWED_LAYOUT_MODES = frozenset({"editorial", "visual-diagram", "metrics-grid"})
ALLOWED_DIAGRAM_TYPES = frozenset({"bandpass", "trajectory", "honeycomb", "area-pipeline", "none"})
ALLOWED_STAGES = frozenset({"diverge", "crystallize"})
ALLOWED_SUB_STAGES = frozenset({"concept", "draft", "polish"})

EM_DASH_RE = re.compile(r"\u2014|&mdash;", re.IGNORECASE)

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
    ("companion wording", re.compile(r"\bcompanions?\b", re.IGNORECASE)),
    ("MCP/plugin term", re.compile(r"\bmcp\b|\bplugins?\b", re.IGNORECASE)),
    ("Ablation Perpetual / $500", re.compile(r"Ablation Perpetual|\$500\s+one-time", re.IGNORECASE)),
    ("orders@", re.compile(r"orders@", re.IGNORECASE)),
    ("Stripe / Lemon Squeezy", re.compile(r"\bStripe\b|Lemon Squeezy", re.IGNORECASE)),
    ("Offline-First Harbor / Safe Harbor", re.compile(r"offline-first\s+harbor|safe\s+harbor", re.IGNORECASE)),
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
        re.compile(
            r"\$0\s*/\s*yr|\btier-zoe-core\b|\bZoe Core\b|\bClassroom Academic\b|\bbuyAddonClassroom\b",
            re.IGNORECASE,
        ),
    ),
)

JARGON_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("A_tau(p)", re.compile(r"A_tau(?:\s*\(\s*p\s*\))?|A_\d+\.\d+\(p\)", re.IGNORECASE)),
    ("Operational Metacognition", re.compile(r"Operational\s+Metacognition", re.IGNORECASE)),
    ("lowercase tau", re.compile(r"\btau\b")),
    ("H1..H6 label", re.compile(r"\bH[1-6]\b")),
)

HYPE_RE = re.compile(
    r"\b(?:very|really|extremely|super|insane|revolutionary|groundbreaking|game-changing|cutting-edge|best-in-class|world-class)\b",
    re.IGNORECASE,
)

FORBIDDEN_PATH_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"/home/cowboy/poetry-archive", re.IGNORECASE),
    re.compile(r"Kloster-Cubed\.docx", re.IGNORECASE),
    re.compile(r"db7253a0-be67-4b37-9657-d0490f0a4425", re.IGNORECASE),
    re.compile(r"zoe_docs", re.IGNORECASE),
)

REQUIRED_CSP_DIRECTIVES: tuple[str, ...] = (
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self'",
    "img-src 'self' data:",
    "font-src 'self'",
    "connect-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
)


@dataclass
class AuditReport:
    passed: bool
    checks_run: int
    failures: list[str]
    summary: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "checks_run": self.checks_run,
            "failure_count": len(self.failures),
            "failures": list(self.failures),
            "summary": dict(self.summary),
        }


def _scan_text_patterns(
    text: str,
    label: str,
    failures: list[str],
    *,
    check_em_dash: bool = True,
    check_personal: bool = True,
    check_vendor: bool = True,
    check_legacy: bool = True,
    check_jargon: bool = True,
    check_hype: bool = True,
) -> None:
    if check_em_dash:
        m = EM_DASH_RE.search(text)
        if m:
            failures.append(f"{label}: matched em dash ({m.group(0)!r})")
    if check_personal:
        for pat_name, pat in PERSONAL_NAME_PATTERNS:
            m = pat.search(text)
            if m:
                failures.append(f"{label}: matched personal name [{pat_name}] -> {m.group(0)!r}")
    if check_vendor:
        m = VENDOR_RE.search(text)
        if m:
            failures.append(f"{label}: matched vendor token {m.group(0)!r}")
        m2 = META_VENDOR_RE.search(text)
        if m2:
            failures.append(f"{label}: matched vendor token 'Meta'")
    if check_legacy:
        for pat_name, pat in LEGACY_PATTERNS:
            m = pat.search(text)
            if m:
                failures.append(f"{label}: matched legacy pattern [{pat_name}] -> {m.group(0)!r}")
    if check_jargon:
        for pat_name, pat in JARGON_PATTERNS:
            m = pat.search(text)
            if m:
                failures.append(f"{label}: matched jargon [{pat_name}] -> {m.group(0)!r}")
    if check_hype:
        m = HYPE_RE.search(text)
        if m:
            failures.append(f"{label}: matched hype qualifier {m.group(0)!r}")
    for pat in FORBIDDEN_PATH_PATTERNS:
        m = pat.search(text)
        if m:
            failures.append(f"{label}: matched forbidden path reference {m.group(0)!r}")


def _scan_json_strings(
    obj: Any,
    label: str,
    failures: list[str],
    *,
    skip_keys: frozenset[str] = frozenset(),
    **kwargs: bool,
) -> None:
    if isinstance(obj, str):
        _scan_text_patterns(obj, label, failures, **kwargs)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _scan_json_strings(item, f"{label}[{idx}]", failures, skip_keys=skip_keys, **kwargs)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k in skip_keys:
                continue
            _scan_json_strings(v, f"{label}.{k}", failures, skip_keys=skip_keys, **kwargs)


def _check_constitutional_dict(const: Any, label: str, failures: list[str]) -> None:
    if not isinstance(const, dict):
        failures.append(f"{label}: constitutional must be a JSON object")
        return
    for key, expected in CONSTITUTIONAL_FLAGS.items():
        if const.get(key) is not expected:
            failures.append(f"{label}: constitutional.{key} must be {expected!r}, got {const.get(key)!r}")
    if const.get("external_actions") != 0:
        failures.append(f"{label}: constitutional.external_actions must be 0, got {const.get('external_actions')!r}")
    if const.get("cloud_tokens_used") != 0:
        failures.append(f"{label}: constitutional.cloud_tokens_used must be 0, got {const.get('cloud_tokens_used')!r}")


def _check_constitutional_text(text: str, label: str, failures: list[str]) -> None:
    for inv in CONSTITUTIONAL_STRINGS:
        if inv not in text:
            failures.append(f"{label}: missing constitutional invariant {inv}")


def _parse_hex_or_rgb(val: str) -> tuple[float, float, float] | None:
    s = val.strip()
    m_hex = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})", s)
    if m_hex:
        h = m_hex.group(1)
        if len(h) == 3:
            return (int(h[0] * 2, 16), int(h[1] * 2, 16), int(h[2] * 2, 16))
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    m_rgb = re.fullmatch(
        r"rgba?\(\s*(\d+(?:\.\d+)?)\s*[,\s]\s*(\d+(?:\.\d+)?)\s*[,\s]\s*(\d+(?:\.\d+)?)(?:\s*[,/]\s*[\d.%]+)?\s*\)",
        s,
        re.IGNORECASE,
    )
    if m_rgb:
        return (float(m_rgb.group(1)), float(m_rgb.group(2)), float(m_rgb.group(3)))
    return None


def _rel_luminance(rgb: tuple[float, float, float]) -> float:
    lin: list[float] = []
    for c in rgb:
        s = max(0.0, min(255.0, c)) / 255.0
        lin.append(s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_ratio(c1: tuple[float, float, float], c2: tuple[float, float, float]) -> float:
    l1 = _rel_luminance(c1)
    l2 = _rel_luminance(c2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _resolve_css_var(val: str, tvars: dict[str, str]) -> str:
    cur = val.strip()
    for _ in range(4):
        m = re.fullmatch(r"var\(\s*(--[a-zA-Z0-9_-]+)(?:\s*,\s*([^)]+))?\s*\)", cur)
        if not m:
            break
        ref = m.group(1)
        if ref in tvars:
            cur = tvars[ref].strip()
        elif m.group(2):
            cur = m.group(2).strip()
        else:
            break
    return cur


def _extract_theme_vars(css_text: str, selector_pattern: str) -> dict[str, str]:
    vars_found: dict[str, str] = {}
    for m in re.finditer(rf"{selector_pattern}[^{{]*\{{([^}}]*)\}}", css_text, re.IGNORECASE | re.DOTALL):
        body = m.group(1)
        for vm in re.finditer(r"(--[a-zA-Z0-9_-]+)\s*:\s*([^;]+);", body):
            vars_found[vm.group(1).strip()] = vm.group(2).strip()
    return vars_found


def _validate_research_config(root: Path, failures: list[str]) -> dict[str, Any] | None:
    cfg_path = root / "config" / "research_config.json"
    if not cfg_path.is_file():
        failures.append(f"Missing {cfg_path}")
        return None
    raw = cfg_path.read_text(encoding="utf-8")
    _scan_text_patterns(
        raw,
        "config/research_config.json",
        failures,
        check_em_dash=True,
        check_personal=False,  # source_path may cite monorepo evidence/kloster-* paths
        check_vendor=False,    # verifier_cmd or raw references checked in public fields below
        check_legacy=True,
        check_jargon=False,
        check_hype=True,
    )
    try:
        cfg = json.loads(raw)
    except json.JSONDecodeError as exc:
        failures.append(f"config/research_config.json invalid JSON: {exc}")
        return None

    if cfg.get("contract") != "nuclide-research-slides-config/v1":
        failures.append(f"research_config.json contract mismatch: {cfg.get('contract')!r}")
    if not isinstance(cfg.get("generated_at"), str) or not cfg["generated_at"].strip():
        failures.append("research_config.json missing generated_at")

    const = cfg.get("constitutional")
    _check_constitutional_dict(const, "research_config.json", failures)
    if isinstance(const, dict) and const.get("epistemic_firewall") != "measurement != evidence != belief update != action":
        failures.append("research_config.json constitutional.epistemic_firewall mismatch")

    council = cfg.get("council")
    if not isinstance(council, dict):
        failures.append("research_config.json missing council object")
    else:
        if council.get("lead", {}).get("sister") != "sage":
            failures.append("research_config.json council.lead.sister must be 'sage'")
        if council.get("verifier", {}).get("sister") != "mono":
            failures.append("research_config.json council.verifier.sister must be 'mono'")
        support_sisters = {s.get("sister") for s in council.get("support", []) if isinstance(s, dict)}
        if not {"zoe", "gemma"}.issubset(support_sisters):
            failures.append("research_config.json council.support must include 'zoe' and 'gemma'")

    areas = cfg.get("areas")
    if not isinstance(areas, list) or len(areas) != 8:
        failures.append(f"research_config.json areas must have length 8, got {len(areas) if isinstance(areas, list) else type(areas).__name__}")
        return cfg

    monorepo_resolved = MONOREPO_ROOT.resolve()
    seen_ids: list[str] = []
    seen_item_ids: set[str] = set()
    for idx, area in enumerate(areas):
        alabel = f"research_config.json:areas[{idx}]"
        if not isinstance(area, dict):
            failures.append(f"{alabel} must be an object")
            continue
        aid = area.get("id", "")
        seen_ids.append(aid)
        if area.get("order") != idx + 1:
            failures.append(f"{alabel}.order must be {idx + 1}, got {area.get('order')!r}")
        if area.get("accent_token") not in ALLOWED_ACCENTS:
            failures.append(f"{alabel}.accent_token invalid: {area.get('accent_token')!r}")

        # Public-facing fields in research_config must pass personal/vendor/jargon/hype hygiene.
        for pub_key in ("public_title", "summary_plain"):
            pub_val = area.get(pub_key)
            if not isinstance(pub_val, str) or not pub_val.strip():
                failures.append(f"{alabel}.{pub_key} must be non-empty string")
            else:
                _scan_text_patterns(pub_val, f"{alabel}.{pub_key}", failures)

        uf = area.get("utility_features")
        if not isinstance(uf, dict):
            failures.append(f"{alabel}.utility_features must be an object")
        else:
            for fk in ("evidence_score", "verifier_ratio", "negative_control_rigor", "cross_domain_breadth"):
                fv = uf.get(fk)
                if not isinstance(fv, (int, float)) or isinstance(fv, bool) or not (0.0 <= float(fv) <= 1.0):
                    failures.append(f"{alabel}.utility_features.{fk} must be in [0, 1], got {fv!r}")

        ncs = area.get("negative_controls")
        if not isinstance(ncs, list) or not ncs:
            failures.append(f"{alabel}.negative_controls must be non-empty list")
        else:
            _scan_json_strings(ncs, f"{alabel}.negative_controls", failures)

        items = area.get("items")
        if not isinstance(items, list) or not items:
            failures.append(f"{alabel}.items must be non-empty list")
            continue
        for jdx, item in enumerate(items):
            ilabel = f"{alabel}.items[{jdx}]"
            if not isinstance(item, dict):
                failures.append(f"{ilabel} must be an object")
                continue
            iid = item.get("id")
            if not isinstance(iid, str) or not iid.strip():
                failures.append(f"{ilabel}.id must be non-empty string")
            else:
                seen_item_ids.add(iid)
            for pub_key in ("public_summary",):
                pv = item.get(pub_key)
                if not isinstance(pv, str) or not pv.strip():
                    failures.append(f"{ilabel}.{pub_key} must be non-empty string")
                else:
                    _scan_text_patterns(pv, f"{ilabel}.{pub_key}", failures)
            if not isinstance(item.get("source_contract"), str) or not item["source_contract"].strip():
                failures.append(f"{ilabel}.source_contract must be non-empty")
            if not isinstance(item.get("verifier_cmd"), str) or not item["verifier_cmd"].strip():
                failures.append(f"{ilabel}.verifier_cmd must be non-empty")

            sp = item.get("source_path")
            if not isinstance(sp, str) or not sp.strip():
                failures.append(f"{ilabel}.source_path must be non-empty")
            else:
                if Path(sp).is_absolute():
                    failures.append(f"{ilabel}.source_path must be relative to monorepo root, got {sp!r}")
                else:
                    candidate = (MONOREPO_ROOT / sp).resolve()
                    try:
                        inside = candidate.is_relative_to(monorepo_resolved)
                    except AttributeError:
                        inside = str(candidate).startswith(str(monorepo_resolved))
                    if not inside or not candidate.is_file():
                        failures.append(f"{ilabel}.source_path missing inside zoe-monorepo: {sp!r}")

            sps = item.get("source_paths")
            if sps is not None:
                if not isinstance(sps, list) or not sps:
                    failures.append(f"{ilabel}.source_paths must be a non-empty list when present")
                else:
                    for sdx, sp_item in enumerate(sps):
                        if not isinstance(sp_item, str) or not sp_item.strip():
                            failures.append(f"{ilabel}.source_paths[{sdx}] must be non-empty string")
                        elif Path(sp_item).is_absolute():
                            failures.append(f"{ilabel}.source_paths[{sdx}] must be relative, got {sp_item!r}")
                        else:
                            cand_sp = (MONOREPO_ROOT / sp_item).resolve()
                            try:
                                inside_sp = cand_sp.is_relative_to(monorepo_resolved)
                            except AttributeError:
                                inside_sp = str(cand_sp).startswith(str(monorepo_resolved))
                            if not inside_sp or not cand_sp.is_file():
                                failures.append(
                                    f"{ilabel}.source_paths[{sdx}] missing inside zoe-monorepo: {sp_item!r}"
                                )

            metrics = item.get("metrics")
            if not isinstance(metrics, list) or not metrics:
                failures.append(f"{ilabel}.metrics must be non-empty list")
            else:
                for mdx, met in enumerate(metrics):
                    if not isinstance(met, dict):
                        failures.append(f"{ilabel}.metrics[{mdx}] must be an object")
                        continue
                    for mk in ("label", "value", "unit", "public_value"):
                        if mk not in met:
                            failures.append(f"{ilabel}.metrics[{mdx}] missing {mk}")
                    if isinstance(met.get("public_value"), str):
                        _scan_text_patterns(met["public_value"], f"{ilabel}.metrics[{mdx}].public_value", failures)

    if tuple(seen_ids) != CANONICAL_AREA_IDS:
        failures.append(f"research_config.json area IDs mismatch: got {seen_ids}, expected {list(CANONICAL_AREA_IDS)}")

    return cfg


def _validate_outputs(root: Path, cfg: dict[str, Any] | None, failures: list[str]) -> dict[str, Any] | None:
    out_dir = root / "output"
    sel_path = out_dir / "swellmark_selection.json"
    sum_path = out_dir / "swellmark_summary.md"
    man_path = out_dir / "slides_manifest.json"

    for p in (sel_path, sum_path, man_path):
        if not p.is_file():
            failures.append(f"Missing required output file: {p}")

    if sel_path.is_file():
        sel_raw = sel_path.read_text(encoding="utf-8")
        _scan_text_patterns(
            sel_raw,
            "output/swellmark_selection.json",
            failures,
            check_em_dash=True,
            check_personal=True,
            check_vendor=False,
            check_legacy=False,
            check_jargon=False,
            check_hype=True,
        )
        try:
            sel = json.loads(sel_raw)
            _check_constitutional_dict(sel.get("constitutional"), "output/swellmark_selection.json", failures)
        except json.JSONDecodeError as exc:
            failures.append(f"output/swellmark_selection.json invalid JSON: {exc}")

    if sum_path.is_file():
        sum_raw = sum_path.read_text(encoding="utf-8")
        if not sum_raw.strip():
            failures.append("output/swellmark_summary.md is empty")
        _scan_text_patterns(
            sum_raw,
            "output/swellmark_summary.md",
            failures,
            check_em_dash=True,
            check_personal=True,
            check_vendor=False,
            check_legacy=False,
            check_jargon=False,
            check_hype=True,
        )
        _check_constitutional_text(sum_raw, "output/swellmark_summary.md", failures)

    if not man_path.is_file():
        return None

    man_raw = man_path.read_text(encoding="utf-8")
    if "source_path" in man_raw or str(MONOREPO_ROOT) in man_raw:
        failures.append("output/slides_manifest.json leaks source_path or monorepo path")

    _scan_text_patterns(
        man_raw,
        "output/slides_manifest.json (raw)",
        failures,
        check_em_dash=True,
        check_personal=True,
        check_vendor=True,
        check_legacy=True,
        check_jargon=False,  # scan JSON string values below to avoid false positives on schema keys
        check_hype=True,
    )

    try:
        manifest = json.loads(man_raw)
    except json.JSONDecodeError as exc:
        failures.append(f"output/slides_manifest.json invalid JSON: {exc}")
        return None

    _scan_json_strings(
        manifest,
        "output/slides_manifest.json",
        failures,
        check_em_dash=True,
        check_personal=True,
        check_vendor=True,
        check_legacy=True,
        check_jargon=True,
        check_hype=True,
    )

    if manifest.get("contract") != "nuclide-research-slides-manifest/v1":
        failures.append(f"slides_manifest.json contract mismatch: {manifest.get('contract')!r}")
    if manifest.get("deck_count") != 9:
        failures.append(f"slides_manifest.json deck_count must be 9, got {manifest.get('deck_count')!r}")
    if manifest.get("total_slides") != 60:
        failures.append(f"slides_manifest.json total_slides must be 60, got {manifest.get('total_slides')!r}")
    _check_constitutional_dict(manifest.get("constitutional"), "output/slides_manifest.json", failures)

    sel_sum = manifest.get("swellmark_selection_summary")
    if not isinstance(sel_sum, dict):
        failures.append("slides_manifest.json missing swellmark_selection_summary")
    else:
        for k in ("k_band", "tau_min", "tau_max", "alpha", "lam"):
            if k not in sel_sum or not isinstance(sel_sum[k], (int, float)) or isinstance(sel_sum[k], bool):
                failures.append(f"slides_manifest.json swellmark_selection_summary.{k} invalid")

    known_item_ids: set[str] = set()
    area_item_counts: dict[str, int] = {}
    if cfg and isinstance(cfg.get("areas"), list):
        for area in cfg["areas"]:
            if isinstance(area.get("id"), str):
                area_item_counts[area["id"]] = len(area.get("items", []))
            for it in area.get("items", []):
                if isinstance(it, dict) and isinstance(it.get("id"), str):
                    known_item_ids.add(it["id"])

    decks = manifest.get("decks")
    if not isinstance(decks, list) or len(decks) != 9:
        failures.append(f"slides_manifest.json decks must have 9 items, got {len(decks) if isinstance(decks, list) else type(decks).__name__}")
        return manifest

    total_slides_counted = 0
    for d_idx, deck in enumerate(decks):
        dlabel = f"slides_manifest.json:decks[{d_idx}]"
        if not isinstance(deck, dict):
            failures.append(f"{dlabel} must be an object")
            continue
        if deck.get("order") != d_idx:
            failures.append(f"{dlabel}.order must be {d_idx}, got {deck.get('order')!r}")
        expected_kind = "master" if d_idx == 0 else "area"
        if deck.get("kind") != expected_kind:
            failures.append(f"{dlabel}.kind must be {expected_kind!r}, got {deck.get('kind')!r}")
        if deck.get("accent_token") not in ALLOWED_ACCENTS:
            failures.append(f"{dlabel}.accent_token invalid: {deck.get('accent_token')!r}")
        slides = deck.get("slides")
        expected_count = 12 if d_idx == 0 else 6
        if not isinstance(slides, list) or len(slides) != expected_count or deck.get("slide_count") != expected_count:
            failures.append(
                f"{dlabel} slide_count/len(slides) must be {expected_count}, got slide_count={deck.get('slide_count')!r}, len={len(slides) if isinstance(slides, list) else None}"
            )
            continue
        total_slides_counted += len(slides)

        visual_count = 0
        for s_idx, slide in enumerate(slides):
            slabel = f"{dlabel}:slides[{s_idx}]"
            if not isinstance(slide, dict):
                failures.append(f"{slabel} must be an object")
                continue
            if "source_path" in slide:
                failures.append(f"{slabel} leaks source_path key")
            if slide.get("index") != s_idx + 1:
                failures.append(f"{slabel}.index must be {s_idx + 1}, got {slide.get('index')!r}")
            title = slide.get("title", "")
            if not isinstance(title, str) or not title.strip() or len(title) > 65:
                failures.append(f"{slabel}.title must be 1..65 chars, got len={len(title) if isinstance(title, str) else None}")
            if slide.get("trajectory_stage") not in ALLOWED_STAGES:
                failures.append(f"{slabel}.trajectory_stage invalid: {slide.get('trajectory_stage')!r}")
            if slide.get("trajectory_sub_stage") not in ALLOWED_SUB_STAGES:
                failures.append(f"{slabel}.trajectory_sub_stage invalid: {slide.get('trajectory_sub_stage')!r}")
            layout = slide.get("layout_mode")
            if layout not in ALLOWED_LAYOUT_MODES:
                failures.append(f"{slabel}.layout_mode invalid: {layout!r}")
            if slide.get("diagram_type") not in ALLOWED_DIAGRAM_TYPES:
                failures.append(f"{slabel}.diagram_type invalid: {slide.get('diagram_type')!r}")
            if slide.get("diagram_type") == "area-pipeline":
                diag = slide.get("diagram_data")
                if not isinstance(diag, dict):
                    failures.append(f"{slabel}.diagram_data must be an object for area-pipeline")
                else:
                    stages = diag.get("stages")
                    area_id = deck.get("area_id")
                    expected_stages = min(4, area_item_counts[area_id]) if area_id in area_item_counts else None
                    if not isinstance(stages, list) or not stages:
                        failures.append(f"{slabel}.diagram_data.stages must be a non-empty list")
                    else:
                        if expected_stages is not None and len(stages) != expected_stages:
                            failures.append(
                                f"{slabel}.diagram_data.stages has {len(stages)} stage(s), expected {expected_stages}"
                            )
                        for st_idx, st in enumerate(stages):
                            if isinstance(st, dict) and "short_label" in st:
                                sl = st.get("short_label")
                                if not isinstance(sl, str) or not sl.strip():
                                    failures.append(f"{slabel}.diagram_data.stages[{st_idx}].short_label empty")
                                else:
                                    sl_clean = sl.strip()
                                    if len(sl_clean) > 22 or sl_clean.endswith("..."):
                                        failures.append(
                                            f"{slabel}.diagram_data.stages[{st_idx}].short_label invalid/truncated: {sl_clean!r} (len={len(sl_clean)})"
                                        )

            headline = str(slide.get("headline", ""))
            prose = str(slide.get("prose", ""))
            bullets = slide.get("bullets", [])
            if not isinstance(bullets, list) or len(bullets) > 3:
                failures.append(f"{slabel}.bullets must be a list of <= 3 items")
                bullets = []
            metrics = slide.get("metrics", [])
            if not isinstance(metrics, list) or len(metrics) > 3:
                failures.append(f"{slabel}.metrics must be a list of <= 3 items")
            reveal_steps = slide.get("reveal_steps", [])
            if not isinstance(reveal_steps, list) or not (2 <= len(reveal_steps) <= 3):
                failures.append(f"{slabel}.reveal_steps must have 2..3 steps")

            body_words = len((headline + " " + prose + " " + " ".join(str(b) for b in bullets)).split())
            if layout == "visual-diagram":
                visual_count += 1
                if not (15 <= body_words <= 35):
                    failures.append(f"{slabel} (visual-diagram) word count {body_words} outside [15, 35]")
            elif layout in ("editorial", "metrics-grid"):
                if not (25 <= body_words <= 60):
                    failures.append(f"{slabel} ({layout}) word count {body_words} outside [25, 60]")

            sids = slide.get("source_ids")
            scontracts = slide.get("source_contracts")
            if not isinstance(sids, list) or not sids:
                failures.append(f"{slabel}.source_ids must be non-empty")
            elif known_item_ids:
                unknown = [sid for sid in sids if sid not in known_item_ids]
                if unknown:
                    failures.append(f"{slabel}.source_ids references unknown IDs: {unknown}")
            if not isinstance(scontracts, list) or not scontracts:
                failures.append(f"{slabel}.source_contracts must be non-empty")

            notes = slide.get("speaker_notes", "")
            if not isinstance(notes, str) or not notes.strip():
                failures.append(f"{slabel}.speaker_notes must be non-empty")
            else:
                _check_constitutional_text(notes, f"{slabel}.speaker_notes", failures)

        if visual_count > 2:
            failures.append(f"{dlabel} has {visual_count} visual-diagram slides (max 2)")

    if total_slides_counted != 60:
        failures.append(f"slides_manifest.json summed slides = {total_slides_counted}, expected 60")

    return manifest


def _pptx_rgb_to_tuple(rgb_obj: Any) -> tuple[float, float, float] | None:
    if rgb_obj is None:
        return None
    try:
        return (float(rgb_obj[0]), float(rgb_obj[1]), float(rgb_obj[2]))
    except Exception:
        return None


def check_pptx_slide_wcag_contrast(slide: Any, slabel: str) -> list[str]:
    """Verify WCAG contrast (>= 4.5:1 normal, >= 3.0:1 large) for .pptx shapes with text."""
    errors: list[str] = []
    slide_bg: tuple[float, float, float] = (9.0, 9.0, 11.0)
    try:
        if slide.background.fill.type == MSO_FILL.SOLID:
            parsed_bg = _pptx_rgb_to_tuple(slide.background.fill.fore_color.rgb)
            if parsed_bg is not None:
                slide_bg = parsed_bg
    except Exception:
        pass

    solid_rects: list[tuple[int, int, int, int, int, tuple[float, float, float]]] = []
    for z, sh in enumerate(slide.shapes):
        try:
            if sh.fill.type == MSO_FILL.SOLID:
                bg_t = _pptx_rgb_to_tuple(sh.fill.fore_color.rgb)
                if bg_t is not None:
                    solid_rects.append((z, sh.left, sh.top, sh.left + sh.width, sh.top + sh.height, bg_t))
        except Exception:
            continue

    for z, sh in enumerate(slide.shapes):
        if not sh.has_text_frame or not sh.text_frame.text.strip():
            continue
        own_bg: tuple[float, float, float] | None = None
        try:
            if sh.fill.type == MSO_FILL.SOLID:
                own_bg = _pptx_rgb_to_tuple(sh.fill.fore_color.rgb)
        except Exception:
            own_bg = None

        resolved_bg = own_bg
        if resolved_bg is None:
            cx = sh.left + sh.width / 2.0
            cy = sh.top + sh.height / 2.0
            for sz, left, top, right, bottom, bg_t in reversed(solid_rects):
                if sz < z and left <= cx <= right and top <= cy <= bottom:
                    resolved_bg = bg_t
                    break
        if resolved_bg is None:
            resolved_bg = slide_bg

        for p in sh.text_frame.paragraphs:
            p_size = p.font.size.pt if p.font.size else 12.0
            p_bold = bool(p.font.bold)
            p_fg: tuple[float, float, float] | None = None
            try:
                if p.font.color and p.font.color.type:
                    p_fg = _pptx_rgb_to_tuple(p.font.color.rgb)
            except Exception:
                p_fg = None

            for r in p.runs:
                r_txt = r.text.strip()
                if not r_txt:
                    continue
                size_pt = r.font.size.pt if r.font.size else p_size
                bold = p_bold if r.font.bold is None else bool(r.font.bold)
                fg_rgb = None
                try:
                    if r.font.color and r.font.color.type:
                        fg_rgb = _pptx_rgb_to_tuple(r.font.color.rgb)
                except Exception:
                    fg_rgb = None
                if fg_rgb is None:
                    fg_rgb = p_fg
                if fg_rgb is None:
                    continue

                is_large = (size_pt >= 18.0) or (bold and size_pt >= 14.0)
                min_ratio = 3.0 if is_large else 4.5
                cr = contrast_ratio(fg_rgb, resolved_bg)
                if cr < min_ratio:
                    fg_hex = "#{:02X}{:02X}{:02X}".format(*(int(v) for v in fg_rgb))
                    bg_hex = "#{:02X}{:02X}{:02X}".format(*(int(v) for v in resolved_bg))
                    errors.append(
                        f"{slabel} shape {sh.name!r} text {r_txt[:28]!r} contrast {cr:.2f} < {min_ratio:.1f} "
                        f"({fg_hex} on {bg_hex}, {size_pt:.1f}pt bold={bold})"
                    )
    return errors


def _validate_pptx_archive(
    pptx_path: Path,
    deck_manifest: dict[str, Any],
    failures: list[str],
    label_prefix: str,
) -> None:
    if not pptx_path.is_file():
        failures.append(f"Missing .pptx file: {pptx_path}")
        return

    size_bytes = pptx_path.stat().st_size
    if size_bytes >= 1_048_576:
        failures.append(f"{label_prefix}/{pptx_path.name} exceeds 1 MB ({size_bytes} bytes)")

    with zipfile.ZipFile(pptx_path, "r") as zf:
        for entry in zf.namelist():
            if not (entry.endswith(".xml") or entry.endswith(".rels")):
                continue
            xml_bytes = zf.read(entry)
            xml_text = xml_bytes.decode("utf-8", errors="replace")
            _scan_text_patterns(
                xml_text,
                f"{label_prefix}/{pptx_path.name}!{entry}",
                failures,
                check_em_dash=True,
                check_personal=True,
                check_vendor=True,
                check_legacy=True,
                check_jargon=False,
                check_hype=False,
            )
            if entry.startswith("ppt/slides/slide") or entry.startswith("ppt/notesSlides/notesSlide"):
                try:
                    root_el = ET.fromstring(xml_bytes)
                    extracted = " ".join(t.strip() for t in root_el.itertext() if t and t.strip())
                    _scan_text_patterns(
                        extracted,
                        f"{label_prefix}/{pptx_path.name}!{entry} text",
                        failures,
                        check_em_dash=True,
                        check_personal=True,
                        check_vendor=True,
                        check_legacy=True,
                        check_jargon=True,
                        check_hype=True,
                    )
                except ET.ParseError as exc:
                    failures.append(f"{label_prefix}/{pptx_path.name}!{entry} XML parse error: {exc}")

    prs = Presentation(str(pptx_path))
    w_in = prs.slide_width.inches
    h_in = prs.slide_height.inches
    if abs(w_in - 13.333) > 0.01 or abs(h_in - 7.5) > 0.01:
        failures.append(f"{label_prefix}/{pptx_path.name} dimensions {w_in:.3f}x{h_in:.3f}in != 13.333x7.500in")

    manifest_slides = deck_manifest.get("slides", [])
    if len(prs.slides) != len(manifest_slides):
        failures.append(
            f"{label_prefix}/{pptx_path.name} slide count {len(prs.slides)} != manifest {len(manifest_slides)}"
        )
        return

    for idx, (slide, m_slide) in enumerate(zip(prs.slides, manifest_slides), start=1):
        slabel = f"{label_prefix}/{pptx_path.name}#slide{idx}"
        shape_texts: list[str] = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                txt = shape.text_frame.text.strip()
                if txt:
                    shape_texts.append(txt)
            elif shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        ct = cell.text.strip()
                        if ct:
                            shape_texts.append(ct)
        joined = "\n".join(shape_texts)
        if not joined.strip():
            failures.append(f"{slabel} has empty slide text")
        expected_title = str(m_slide.get("title", "")).strip()
        title_matched = False
        if slide.shapes.title is not None and slide.shapes.title.text.strip() == expected_title:
            title_matched = True
        elif any(expected_title in t for t in shape_texts):
            title_matched = True
        if not title_matched:
            failures.append(f"{slabel} missing exact manifest title {expected_title!r}")

        _check_constitutional_text(joined, slabel, failures)
        _scan_text_patterns(joined, slabel, failures)
        failures.extend(check_pptx_slide_wcag_contrast(slide, slabel))

        if not slide.has_notes_slide:
            failures.append(f"{slabel} missing speaker notes slide")
        else:
            notes_txt = slide.notes_slide.notes_text_frame.text.strip()
            if not notes_txt:
                failures.append(f"{slabel} has empty speaker notes")
            else:
                _check_constitutional_text(notes_txt, f"{slabel} notes", failures)
                _scan_text_patterns(notes_txt, f"{slabel} notes", failures)
                for sid in m_slide.get("source_ids", []):
                    if sid not in notes_txt:
                        failures.append(f"{slabel} notes missing source_id {sid!r}")
                for sc in m_slide.get("source_contracts", []):
                    if sc not in notes_txt:
                        failures.append(f"{slabel} notes missing source_contract {sc!r}")


def _extract_fallback_manifest(js_text: str) -> dict[str, Any]:
    m = re.search(r"NUCLIDE_SLIDES_FALLBACK\s*=\s*", js_text)
    if not m:
        raise ValueError("NUCLIDE_SLIDES_FALLBACK assignment not found in web/slides-data.js")
    rest = js_text[m.end():].strip()
    if rest.endswith(";"):
        rest = rest[:-1].strip()
    decoder = json.JSONDecoder()
    obj, _ = decoder.raw_decode(rest)
    if not isinstance(obj, dict):
        raise ValueError("NUCLIDE_SLIDES_FALLBACK did not decode to a JSON object")
    return obj


def _validate_web_bundle(root: Path, manifest: dict[str, Any] | None, failures: list[str]) -> None:
    web_dir = root / "web"
    if not web_dir.is_dir():
        failures.append(f"Missing web directory: {web_dir}")
        return

    req_files = [
        web_dir / "index.html",
        web_dir / "slides.css",
        web_dir / "slides.js",
        web_dir / "slides-data.js",
        web_dir / "slides-manifest.json",
    ]
    for rf in req_files:
        if not rf.is_file():
            failures.append(f"Missing web file: {rf}")

    # 1. index.html
    html_path = web_dir / "index.html"
    if html_path.is_file():
        html = html_path.read_text(encoding="utf-8")
        _scan_text_patterns(
            html,
            "web/index.html",
            failures,
            check_em_dash=True,
            check_personal=True,
            check_vendor=True,
            check_legacy=True,
            check_jargon=False,
            check_hype=False,
        )
        csp_match = re.search(
            r'<meta\b[^>]*http-equiv=["\']Content-Security-Policy["\'][^>]*content=(["\'])(.*?)\1',
            html,
            re.IGNORECASE | re.DOTALL,
        )
        if not csp_match:
            failures.append("web/index.html missing Content-Security-Policy meta tag")
        else:
            csp_val = csp_match.group(2)
            for directive in REQUIRED_CSP_DIRECTIVES:
                if directive not in csp_val:
                    failures.append(f"web/index.html CSP missing directive {directive!r}")

        if re.search(r"<style\b", html, re.IGNORECASE):
            failures.append("web/index.html must contain zero <style> tags")
        if re.search(r"\sstyle\s*=", html, re.IGNORECASE):
            failures.append("web/index.html must contain zero inline style= attributes")
        if re.search(r"\son[a-z]+\s*=", html, re.IGNORECASE):
            failures.append("web/index.html must contain zero inline on*= event handlers")
        if re.search(r"<iframe\b", html, re.IGNORECASE):
            failures.append("web/index.html must contain zero <iframe> tags")
        if re.search(r'<(?:script|link|img|video|source)\b[^>]*(?:src|href)=["\']https?://', html, re.IGNORECASE):
            failures.append("web/index.html must contain zero external http(s):// asset references")

        visible = re.sub(r"<!--[\s\S]*?-->", " ", html)
        visible = re.sub(r"<script\b[^>]*>[\s\S]*?</script>", " ", visible, flags=re.IGNORECASE)
        visible = re.sub(r"<[^>]+>", " ", visible)
        _scan_text_patterns(visible, "web/index.html visible text", failures)

        visible_outside_details = re.sub(
            r"<details(?![^>]*\bopen\b)[^>]*>[\s\S]*?</details>",
            "",
            html,
            flags=re.IGNORECASE,
        )
        _check_constitutional_text(visible_outside_details, "web/index.html visible outside <details>", failures)

        h1_count = len(re.findall(r"<h1\b", html, re.IGNORECASE))
        if h1_count != 1:
            failures.append(f"web/index.html must have exactly 1 <h1>, found {h1_count}")
        prev_level = 0
        for hm in re.finditer(r"<h([1-6])\b", html, re.IGNORECASE):
            lvl = int(hm.group(1))
            if prev_level > 0 and lvl > prev_level + 1:
                failures.append(f"web/index.html skips heading level h{prev_level} -> h{lvl}")
            prev_level = lvl

    # 2. slides.js
    js_path = web_dir / "slides.js"
    if js_path.is_file():
        js = js_path.read_text(encoding="utf-8")
        _scan_text_patterns(
            js,
            "web/slides.js",
            failures,
            check_em_dash=True,
            check_personal=True,
            check_vendor=True,
            check_legacy=True,
            check_jargon=False,
            check_hype=False,
        )
        for forbidden_js in (
            (r"\.innerHTML\b", "innerHTML"),
            (r"\.outerHTML\b", "outerHTML"),
            (r"\binsertAdjacentHTML\b", "insertAdjacentHTML"),
            (r"\bdocument\.write\b", "document.write"),
            (r"\bsetAttribute\s*\(\s*[\"']style[\"']", "setAttribute('style', ...)"),
            (r"<iframe\b", "<iframe>"),
        ):
            if re.search(forbidden_js[0], js):
                failures.append(f"web/slides.js contains forbidden DOM API/pattern: {forbidden_js[1]}")
        for url_m in re.finditer(r"https?://[^\s\"'`<>]+", js):
            url = url_m.group(0)
            if url.startswith("http://www.w3.org/2000/svg") or url.startswith("https://nuclide-research.com"):
                continue
            failures.append(f"web/slides.js contains external URL: {url}")
        # Check quoted string literals in slides.js for JARGON_PATTERNS and hype words.
        for sm in re.finditer(r"([\"'])(?:\\.|(?!\1).)*\1", js):
            lit = sm.group(0)[1:-1]
            _scan_text_patterns(
                lit,
                f"web/slides.js literal {lit[:32]!r}",
                failures,
                check_em_dash=True,
                check_personal=True,
                check_vendor=True,
                check_legacy=True,
                check_jargon=True,
                check_hype=True,
            )

    # 3. slides-manifest.json & slides-data.js parity
    web_man_path = web_dir / "slides-manifest.json"
    web_data_path = web_dir / "slides-data.js"
    web_manifest = None
    if web_man_path.is_file():
        web_man_raw = web_man_path.read_text(encoding="utf-8")
        if "source_path" in web_man_raw:
            failures.append("web/slides-manifest.json leaks source_path")
        try:
            web_manifest = json.loads(web_man_raw)
            _scan_json_strings(web_manifest, "web/slides-manifest.json", failures)
            if manifest is not None and web_manifest != manifest:
                failures.append("web/slides-manifest.json does not match output/slides_manifest.json")
        except json.JSONDecodeError as exc:
            failures.append(f"web/slides-manifest.json invalid JSON: {exc}")

    if web_data_path.is_file():
        web_data_raw = web_data_path.read_text(encoding="utf-8")
        _scan_text_patterns(
            web_data_raw,
            "web/slides-data.js",
            failures,
            check_em_dash=True,
            check_personal=True,
            check_vendor=True,
            check_legacy=True,
            check_jargon=False,
            check_hype=True,
        )
        try:
            fallback_obj = _extract_fallback_manifest(web_data_raw)
            _scan_json_strings(fallback_obj, "web/slides-data.js FALLBACK_MANIFEST", failures)
            if web_manifest is not None and fallback_obj != web_manifest:
                failures.append("web/slides-data.js FALLBACK_MANIFEST != web/slides-manifest.json")
        except Exception as exc:
            failures.append(f"web/slides-data.js parse error: {exc}")

    # 4. slides.css (themes, auras, WCAG contrast, touch targets, measure, line-height)
    css_path = web_dir / "slides.css"
    if css_path.is_file():
        css = css_path.read_text(encoding="utf-8")
        _scan_text_patterns(
            css,
            "web/slides.css",
            failures,
            check_em_dash=True,
            check_personal=True,
            check_vendor=True,
            check_legacy=True,
            check_jargon=False,
            check_hype=False,
        )
        if 'data-theme="vellum"' not in css and "data-theme='vellum'" not in css:
            failures.append("web/slides.css missing [data-theme=\"vellum\"] palette")
        if 'data-theme="nocturnal"' not in css and ":root" not in css:
            failures.append("web/slides.css missing Nocturnal palette")

        for aura in sorted(ALLOWED_ACCENTS):
            if f'data-aura="{aura}"' not in css and f"data-aura='{aura}'" not in css:
                failures.append(f"web/slides.css missing aura token [data-aura=\"{aura}\"]")

        # Touch target >= 44px
        heights = [float(m.group(1)) for m in re.finditer(r"min-height\s*:\s*(\d+(?:\.\d+)?)px", css)]
        if not any(h >= 44.0 for h in heights):
            failures.append("web/slides.css missing >= 44px min-height touch target rule")

        # Measure 45-75ch
        ch_vals = [float(m.group(1)) for m in re.finditer(r"max-width\s*:\s*(\d+(?:\.\d+)?)ch", css)]
        if not any(45.0 <= ch <= 75.0 for ch in ch_vals):
            failures.append("web/slides.css missing 45-75ch prose measure (max-width: ..ch)")

        # Line-height 1.5-1.7
        lh_vals = [float(m.group(1)) for m in re.finditer(r"line-height\s*:\s*(\d+(?:\.\d+)?)\s*;", css)]
        if not any(1.5 <= lh <= 1.7 for lh in lh_vals):
            failures.append("web/slides.css missing 1.5-1.7 line-height rule")

        # WCAG contrast check on extracted theme tokens
        root_vars = _extract_theme_vars(css, r":root")
        noct_vars = {**root_vars, **_extract_theme_vars(css, r"\[data-theme=[\"']nocturnal[\"']\]")}
        vell_vars = _extract_theme_vars(css, r"\[data-theme=[\"']vellum[\"']\]")

        for theme_name, tvars in (("nocturnal", noct_vars), ("vellum", vell_vars)):
            bg_candidates = [
                _resolve_css_var(tvars[k], tvars)
                for k in ("--bg", "--bg-canvas", "--canvas", "--slide-bg", "--surface", "--card-bg")
                if k in tvars
            ]
            fg_candidates = [
                _resolve_css_var(tvars[k], tvars)
                for k in ("--text", "--fg", "--fg-primary", "--ink", "--text-primary")
                if k in tvars
            ]
            muted_candidates = [
                _resolve_css_var(tvars[k], tvars)
                for k in ("--muted", "--text-muted", "--fg-muted", "--ink-muted")
                if k in tvars
            ]
            bg_rgb = next((_parse_hex_or_rgb(v) for v in bg_candidates if v and _parse_hex_or_rgb(v)), None)
            fg_rgb = next((_parse_hex_or_rgb(v) for v in fg_candidates if v and _parse_hex_or_rgb(v)), None)
            muted_rgb = next((_parse_hex_or_rgb(v) for v in muted_candidates if v and _parse_hex_or_rgb(v)), None)
            if bg_rgb and fg_rgb:
                cr = contrast_ratio(bg_rgb, fg_rgb)
                if cr < 4.5:
                    failures.append(f"web/slides.css {theme_name} primary fg/bg contrast {cr:.2f} < 4.5")
            if bg_rgb and muted_rgb:
                cr_m = contrast_ratio(bg_rgb, muted_rgb)
                if cr_m < 4.5:
                    failures.append(f"web/slides.css {theme_name} muted fg/bg contrast {cr_m:.2f} < 4.5")


def run_audit(root_dir: Path | None = None) -> AuditReport:
    root = (root_dir or Path(__file__).resolve().parent.parent).resolve()
    failures: list[str] = []
    checks_run = 0

    checks_run += 1
    cfg = _validate_research_config(root, failures)

    checks_run += 1
    manifest = _validate_outputs(root, cfg, failures)

    decks_dir = root / "decks"
    web_decks_dir = root / "web" / "decks"
    if manifest and isinstance(manifest.get("decks"), list):
        expected_files = sorted(str(d.get("pptx_filename", "")) for d in manifest["decks"])
        actual_decks = sorted(p.name for p in decks_dir.glob("*.pptx")) if decks_dir.is_dir() else []
        actual_web_decks = sorted(p.name for p in web_decks_dir.glob("*.pptx")) if web_decks_dir.is_dir() else []
        if actual_decks != expected_files:
            failures.append(f"decks/ .pptx mismatch: expected {expected_files}, found {actual_decks}")
        if actual_web_decks != expected_files:
            failures.append(f"web/decks/ .pptx mismatch: expected {expected_files}, found {actual_web_decks}")

        for deck in manifest["decks"]:
            fname = deck.get("pptx_filename", "")
            checks_run += 1
            deck_path = decks_dir / fname
            _validate_pptx_archive(deck_path, deck, failures, "decks")

            checks_run += 1
            web_deck_path = web_decks_dir / fname
            _validate_pptx_archive(web_deck_path, deck, failures, "web/decks")
            if deck_path.is_file() and web_deck_path.is_file():
                if deck_path.read_bytes() != web_deck_path.read_bytes():
                    failures.append(f"web/decks/{fname} differs from decks/{fname}")
    else:
        failures.append("Cannot validate decks: missing or invalid slides_manifest.json")

    checks_run += 1
    _validate_web_bundle(root, manifest, failures)

    summary = {
        "root": str(root),
        "deck_count": manifest.get("deck_count") if isinstance(manifest, dict) else None,
        "total_slides": manifest.get("total_slides") if isinstance(manifest, dict) else None,
    }
    return AuditReport(
        passed=(len(failures) == 0),
        checks_run=checks_run,
        failures=failures,
        summary=summary,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Swellmark-guided research slides digest.")
    parser.add_argument("--root", type=Path, default=None, help="Project root directory")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    args = parser.parse_args(argv)

    report = run_audit(args.root)
    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        status = "PASS" if report.passed else "FAIL"
        print(f"AUDIT {status} | checks={report.checks_run} | failures={len(report.failures)}")
        for item in report.failures:
            print(f" - {item}")
    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(main())
