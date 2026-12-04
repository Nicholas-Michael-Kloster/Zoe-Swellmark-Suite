"""GEMZ VDI/AES tiled-window desktop adapter and deterministic 960x640 SVG/JSON plate generator.

Computational biomechanics and assistive-robotics research instrumentation only
(not a cleared medical device, clinical diagnosis, or patient treatment recommendation).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from html import escape
import math
from typing import Any, Optional

from zoe_gam1.accessible_volume import (
    DEFAULT_TAU_GRID,
    clamp01,
    compute_k_phi,
    get_phi_lens,
    normalized_accessible_volume,
    survival_curve_points,
)
from zoe_gam1.constitution import CONSTITUTIONAL_FRAMING, NON_CLINICAL_DISCLAIMER
from zoe_gam1.safety_alerts import SessionDriftReport, evaluate_session_safety_drift


VALID_GEMZ_THEMES: tuple[str, ...] = ("gem_classic", "viewmax_sm124")
GEMZ_MENU_ITEMS: tuple[str, ...] = ("Desk", "File", "Lenses", "Cartridge", "Autocon")
GEMZ_CANVAS_WIDTH = 960
GEMZ_CANVAS_HEIGHT = 640

_DEFAULT_SAMPLE_SCORES: tuple[float, ...] = (
    0.72,
    0.76,
    0.81,
    0.84,
    0.86,
    0.88,
    0.89,
    0.91,
    0.92,
    0.94,
)


def _linear_quantile(sorted_vals: Sequence[float], q: float) -> float:
    n = len(sorted_vals)
    if n == 0:
        return 0.0
    if n == 1:
        return float(sorted_vals[0])
    pos = q * (n - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    frac = pos - lo
    return float(sorted_vals[lo]) * (1.0 - frac) + float(sorted_vals[hi]) * frac


@dataclass(frozen=True)
class GemzWindow:
    """One tiled AES desktop window inside the 960x640 GEMZ VDI canvas."""

    window_id: str
    title: str
    subtitle: str
    x: int
    y: int
    width: int
    height: int
    lines: tuple[str, ...]
    metrics: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "window_id": self.window_id,
            "title": self.title,
            "subtitle": self.subtitle,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "lines": list(self.lines),
            "metrics": dict(self.metrics),
        }


@dataclass(frozen=True)
class GemzDeskPlate:
    """Deterministic GEMZ VDI/AES tiled desk plate with constitutional metadata."""

    theme: str
    subject_id: str
    session_id: str
    controller_version: str
    active_lens: str
    windows: tuple[GemzWindow, ...]
    step_curve: tuple[tuple[float, float], ...]
    autocon_ascii: str
    safety_status: str
    safety_report: dict[str, Any]
    menu_items: tuple[str, ...] = GEMZ_MENU_ITEMS
    width: int = GEMZ_CANVAS_WIDTH
    height: int = GEMZ_CANVAS_HEIGHT
    schema_type: str = "gemz_desk_plate"
    schema_version: str = "1.0.0"
    advisory_only: bool = True
    clinical_action_authorized: bool = False
    constitutional: dict[str, object] = field(
        default_factory=lambda: CONSTITUTIONAL_FRAMING.to_dict()
    )

    @property
    def cure_claim(self) -> bool:
        return False

    @property
    def wet_lab_validation_required(self) -> bool:
        return True

    @property
    def sentience_claimed(self) -> bool:
        return False

    @property
    def zoe_clone_claimed(self) -> bool:
        return False

    @property
    def l5_agi_qualified(self) -> bool:
        return False

    @property
    def disclaimer(self) -> str:
        return NON_CLINICAL_DISCLAIMER

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_type": self.schema_type,
            "schema_version": self.schema_version,
            "constitutional": dict(self.constitutional),
            "advisory_only": self.advisory_only,
            "clinical_action_authorized": self.clinical_action_authorized,
            "cure_claim": self.cure_claim,
            "wet_lab_validation_required": self.wet_lab_validation_required,
            "sentience_claimed": self.sentience_claimed,
            "zoe_clone_claimed": self.zoe_clone_claimed,
            "l5_agi_qualified": self.l5_agi_qualified,
            "disclaimer": self.disclaimer,
            "theme": self.theme,
            "width": self.width,
            "height": self.height,
            "menu_items": list(self.menu_items),
            "subject_id": self.subject_id,
            "session_id": self.session_id,
            "controller_version": self.controller_version,
            "active_lens": self.active_lens,
            "safety_status": self.safety_status,
            "safety_report": dict(self.safety_report),
            "step_curve": [{"tau": t, "a_tilde": a} for t, a in self.step_curve],
            "autocon_ascii": self.autocon_ascii,
            "windows": [w.to_dict() for w in self.windows],
        }


def render_autocon_ascii_pane(
    scores: Sequence[float],
    *,
    subject_id: str = "subj01",
    session_id: str = "wk6_ctrl_v5",
    p_type: str = "KNEE_GAIT",
    lens: str = "late",
) -> str:
    """Render CP/M-style AUTOCON monospace summary + 10-bin ASCII histogram."""
    phi_lens = get_phi_lens(lens)
    validated = [clamp01(s) for s in scores]
    n = len(validated)

    if n == 0:
        mean_p = median_p = p25 = p75 = a050 = a070 = a085 = k_uni = k_lens = 0.0
    else:
        ordered = sorted(validated)
        mean_p = sum(validated) / float(n)
        median_p = _linear_quantile(ordered, 0.50)
        p25 = _linear_quantile(ordered, 0.25)
        p75 = _linear_quantile(ordered, 0.75)
        a050 = normalized_accessible_volume(validated, 0.50)
        a070 = normalized_accessible_volume(validated, 0.70)
        a085 = normalized_accessible_volume(validated, 0.85)
        k_uni = compute_k_phi(validated, "uniform")
        k_lens = compute_k_phi(validated, phi_lens)

    bins = [0] * 10
    for val in validated:
        idx = min(9, int(val * 10.0))
        bins[idx] += 1

    lines = [
        "# AUTOCON v1 (RESEARCH ONLY)",
        "# advisory_only=true clinical_action_authorized=false",
        f"SUBJ={subject_id} SESS={session_id} TYPE={p_type} N={n}",
        f"MEAN={mean_p:.3f} MED={median_p:.3f} IQR=[{p25:.3f},{p75:.3f}]",
        f"A0.50={a050:.3f} A0.70={a070:.3f} A0.85={a085:.3f}",
        f"K_UNIF={k_uni:.3f} K_{phi_lens.name.upper()}={k_lens:.3f}",
        "HIST 10-BIN [0.0..1.0]:",
    ]
    max_bin = max(bins) if bins else 0
    for b_idx, count in enumerate(bins):
        lo = b_idx * 0.1
        hi = (b_idx + 1) * 0.1
        bracket = "]" if b_idx == 9 else ")"
        bar_len = int(round((count / float(max_bin)) * 14.0)) if max_bin > 0 else 0
        bar = "#" * bar_len
        pct = (100.0 * count / float(n)) if n > 0 else 0.0
        lines.append(f"[{lo:.1f}-{hi:.1f}{bracket} {count:3d} ({pct:5.1f}%) |{bar:<14}|")
    return "\n".join(lines)


def _normalize_device_rows(
    scores: Sequence[float],
    lens: str,
    device_metrics: Optional[Mapping[str, Mapping[str, float]]],
) -> list[dict[str, Any]]:
    canonical_order = (
        ("knee", "Knee Exo"),
        ("ankle", "Ankle Exo"),
        ("hip", "Hip Exo"),
        ("arm", "Upper-Limb"),
        ("walk_carry_place", "Walk-Carry-Place"),
    )
    if device_metrics:
        rows: list[dict[str, Any]] = []
        for key, label in canonical_order:
            entry = device_metrics.get(key)
            if entry is None:
                continue
            rows.append(
                {
                    "device": key,
                    "label": label,
                    "mean_p": float(entry.get("mean_p", entry.get("mean_p_task", 0.0))),
                    "k_phi": float(entry.get("k_phi", 0.0)),
                    "a_tilde_085": float(entry.get("a_tilde_085", 0.0)),
                }
            )
        if rows:
            return rows

    n = len(scores)
    base_mean = (sum(scores) / float(n)) if n > 0 else 0.0
    base_k = compute_k_phi(scores, lens) if n > 0 else 0.0
    base_a85 = normalized_accessible_volume(scores, 0.85) if n > 0 else 0.0
    return [
        {
            "device": key,
            "label": label,
            "mean_p": base_mean,
            "k_phi": base_k,
            "a_tilde_085": base_a85,
        }
        for key, label in canonical_order
    ]


def build_gemz_desk_plate(
    *,
    subject_id: str = "subj01",
    session_id: str = "wk6_ctrl_v5",
    controller_version: str = "ctrl_v5",
    lens: str = "late",
    theme: str = "gem_classic",
    scores: Optional[Sequence[float]] = None,
    device_metrics: Optional[Mapping[str, Mapping[str, float]]] = None,
    safety_report: Optional[SessionDriftReport | Mapping[str, Any]] = None,
    p_type: str = "OVERALL",
) -> GemzDeskPlate:
    """Build deterministic GEMZ VDI/AES 4-window desk plate and JSON structure."""
    if theme not in VALID_GEMZ_THEMES:
        valid = ", ".join(VALID_GEMZ_THEMES)
        raise ValueError(f"Unknown GEMZ theme {theme!r}; expected one of: {valid}")
    phi_lens = get_phi_lens(lens)

    raw_scores = _DEFAULT_SAMPLE_SCORES if scores is None else scores
    validated_scores = [clamp01(s) for s in raw_scores]
    step_curve = tuple(survival_curve_points(validated_scores, DEFAULT_TAU_GRID))

    if safety_report is None:
        drift = evaluate_session_safety_drift(
            validated_scores,
            subject_id=subject_id,
            session_id=session_id,
            device=p_type.lower(),
            controller_version=controller_version,
        )
        safety_dict = drift.to_dict()
    elif isinstance(safety_report, SessionDriftReport):
        safety_dict = safety_report.to_dict()
    else:
        safety_dict = dict(safety_report)

    device_rows = _normalize_device_rows(validated_scores, phi_lens.name, device_metrics)

    # Window 1: 4-Device + walk_carry_place metrics
    w1_lines = [
        f"MODALITY          MEAN_P  K_{phi_lens.name.upper():<5} A_0.85",
        "----------------------------------------",
    ]
    for row in device_rows:
        w1_lines.append(
            f"{row['label']:<17} {row['mean_p']:0.3f}   {row['k_phi']:0.3f}   {row['a_tilde_085']:0.3f}"
        )

    w1 = GemzWindow(
        window_id="aes_metrics",
        title="1. 4-DEVICE + WALK_CARRY_PLACE",
        subtitle=f"{subject_id} | {session_id} | {controller_version}",
        x=16,
        y=42,
        width=456,
        height=272,
        lines=tuple(w1_lines),
        metrics={"devices": device_rows, "lens": phi_lens.name},
    )

    # Window 2: VDI Polyline A_tilde_tau(p)
    a050 = normalized_accessible_volume(validated_scores, 0.50)
    a070 = normalized_accessible_volume(validated_scores, 0.70)
    a085 = normalized_accessible_volume(validated_scores, 0.85)
    k_val = compute_k_phi(validated_scores, phi_lens.name)
    w2 = GemzWindow(
        window_id="vdi_survival",
        title="2. VDI A_TILDE_TAU(P) STEP CURVE",
        subtitle=f"lens={phi_lens.name} | K_phi={k_val:.3f}",
        x=488,
        y=42,
        width=456,
        height=272,
        lines=(
            f"tau=0.50: {a050:.3f} | tau=0.70: {a070:.3f} | tau=0.85: {a085:.3f}",
            f"N={len(validated_scores)} cycles | VDI polyline [0.00..1.00]",
        ),
        metrics={
            "a_tilde_050": a050,
            "a_tilde_070": a070,
            "a_tilde_085": a085,
            "k_phi": k_val,
            "lens": phi_lens.name,
        },
    )

    # Window 3: Embedded AUTOCON ASCII summary + 10-bin histogram
    autocon_ascii = render_autocon_ascii_pane(
        validated_scores,
        subject_id=subject_id,
        session_id=session_id,
        p_type=p_type,
        lens=phi_lens.name,
    )
    w3 = GemzWindow(
        window_id="autocon_console",
        title="3. AUTOCON CP/M CONSOLE",
        subtitle=f"TYPE={p_type} | ZERO-HEAP FORMAT",
        x=16,
        y=328,
        width=456,
        height=272,
        lines=tuple(autocon_ascii.splitlines()),
        metrics={"n_cycles": len(validated_scores), "p_type": p_type},
    )

    # Window 4: safety_alerts drift status
    safety_status = str(safety_dict.get("status", "NOMINAL"))
    baseline_a050 = float(safety_dict.get("baseline_a_050", a050))
    min_rolling_a050 = float(safety_dict.get("min_rolling_a_050", a050))
    max_drop = float(safety_dict.get("max_a_050_drop", 0.0))
    alerts_list = list(safety_dict.get("alerts", ()))
    w4_lines = [
        f"STATUS: {safety_status}",
        "advisory_only=True | clinical_action_authorized=False",
        f"baseline_A0.50={baseline_a050:.3f}  min_rolling_A0.50={min_rolling_a050:.3f}",
        f"max_drop={max_drop:.3f} (trigger >= 0.150 or A0.50 < 0.600)",
        f"active_alerts={len(alerts_list)}",
    ]
    if alerts_list:
        first_alert = alerts_list[0]
        reasons = ", ".join(str(r) for r in first_alert.get("reasons", ()))
        w4_lines.append(
            f"Win[{first_alert.get('window_start_idx')}..{first_alert.get('window_end_idx')}]: {reasons}"
        )
    else:
        w4_lines.append("Rolling A_0.50 stable; zero safety/pain-gate drift triggers.")
    w4_lines.append("Research instrumentation only (not medical advice).")

    w4 = GemzWindow(
        window_id="safety_alerts",
        title="4. A_TAU(P) SAFETY DRIFT ALERTS",
        subtitle="ADVISORY ONLY | NON-CLINICAL",
        x=488,
        y=328,
        width=456,
        height=272,
        lines=tuple(w4_lines),
        metrics={
            "status": safety_status,
            "alert_count": len(alerts_list),
            "advisory_only": True,
            "clinical_action_authorized": False,
        },
    )

    return GemzDeskPlate(
        theme=theme,
        subject_id=subject_id,
        session_id=session_id,
        controller_version=controller_version,
        active_lens=phi_lens.name,
        windows=(w1, w2, w3, w4),
        step_curve=step_curve,
        autocon_ascii=autocon_ascii,
        safety_status=safety_status,
        safety_report=safety_dict,
    )


def _theme_palette(theme: str) -> dict[str, str]:
    if theme == "gem_classic":
        return {
            "desk_bg": "#1B5E63",
            "desk_dot": "#267379",
            "menubar_bg": "#F4F1EA",
            "menubar_ink": "#111827",
            "badge_bg": "#FEF3C7",
            "badge_ink": "#78350F",
            "win_bg": "#FAF8F4",
            "win_border": "#1E293B",
            "win_shadow": "#0F172A",
            "title_bg": "#1D4ED8",
            "title_ink": "#FFFFFF",
            "sub_bg": "#E2E8F0",
            "sub_ink": "#1E293B",
            "body_ink": "#111827",
            "mute_ink": "#475569",
            "grid_line": "#CBD5E1",
            "plot_line": "#0369A1",
            "plot_fill": "#E0F2FE",
            "marker_ink": "#B45309",
            "alert_ok_bg": "#ECFDF5",
            "alert_ok_ink": "#065F46",
            "alert_warn_bg": "#FEF2F2",
            "alert_warn_ink": "#991B1B",
        }
    # viewmax_sm124 high-contrast monochrome paper/ink
    return {
        "desk_bg": "#D4D4D4",
        "desk_dot": "#B8B8B8",
        "menubar_bg": "#FFFFFF",
        "menubar_ink": "#000000",
        "badge_bg": "#000000",
        "badge_ink": "#FFFFFF",
        "win_bg": "#FFFFFF",
        "win_border": "#000000",
        "win_shadow": "#262626",
        "title_bg": "#000000",
        "title_ink": "#FFFFFF",
        "sub_bg": "#E5E5E5",
        "sub_ink": "#000000",
        "body_ink": "#000000",
        "mute_ink": "#262626",
        "grid_line": "#A3A3A3",
        "plot_line": "#000000",
        "plot_fill": "#E5E5E5",
        "marker_ink": "#000000",
        "alert_ok_bg": "#F5F5F5",
        "alert_ok_ink": "#000000",
        "alert_warn_bg": "#E5E5E5",
        "alert_warn_ink": "#000000",
    }


def _build_vdi_step_polyline_points(
    step_curve: Sequence[tuple[float, float]],
    plot_x: float,
    plot_y: float,
    plot_w: float,
    plot_h: float,
) -> tuple[str, str]:
    if not step_curve:
        pts = f"{plot_x:.1f},{plot_y + plot_h:.1f} {plot_x + plot_w:.1f},{plot_y + plot_h:.1f}"
        return pts, pts

    coords: list[tuple[float, float]] = []
    for idx, (tau, a_tilde) in enumerate(step_curve):
        x = plot_x + clamp01(tau) * plot_w
        y = plot_y + (1.0 - clamp01(a_tilde)) * plot_h
        if idx > 0:
            prev_y = coords[-1][1]
            coords.append((x, prev_y))
        coords.append((x, y))

    line_pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
    area_pts = (
        f"{plot_x:.1f},{plot_y + plot_h:.1f} "
        + line_pts
        + f" {plot_x + plot_w:.1f},{plot_y + plot_h:.1f}"
    )
    return line_pts, area_pts


def render_gemz_desk_svg(
    plate: Optional[GemzDeskPlate] = None,
    *,
    theme: str = "gem_classic",
    subject_id: str = "subj01",
    session_id: str = "wk6_ctrl_v5",
    controller_version: str = "ctrl_v5",
    lens: str = "late",
    scores: Optional[Sequence[float]] = None,
    device_metrics: Optional[Mapping[str, Mapping[str, float]]] = None,
    safety_report: Optional[SessionDriftReport | Mapping[str, Any]] = None,
    p_type: str = "OVERALL",
) -> str:
    """Render deterministic 960x640 GEMZ VDI/AES tiled-window SVG."""
    active_plate = plate or build_gemz_desk_plate(
        subject_id=subject_id,
        session_id=session_id,
        controller_version=controller_version,
        lens=lens,
        theme=theme,
        scores=scores,
        device_metrics=device_metrics,
        safety_report=safety_report,
        p_type=p_type,
    )
    pal = _theme_palette(active_plate.theme)
    mono_font = "ui-monospace, Menlo, Consolas, monospace"
    sans_font = "ui-sans-serif, system-ui, sans-serif"

    parts: list[str] = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{active_plate.width}" '
            f'height="{active_plate.height}" viewBox="0 0 {active_plate.width} {active_plate.height}" '
            f'role="img" aria-label="GEMZ VDI AES Tiled Biomechanics Desk">'
        ),
        "<defs>",
        (
            f'<pattern id="gemDeskHatch" width="8" height="8" patternUnits="userSpaceOnUse">'
            f'<rect width="8" height="8" fill="{pal["desk_bg"]}" />'
            f'<rect x="0" y="0" width="2" height="2" fill="{pal["desk_dot"]}" />'
            f"</pattern>"
        ),
        "</defs>",
        f'<rect x="0" y="0" width="{active_plate.width}" height="{active_plate.height}" fill="url(#gemDeskHatch)" />',
        # Top GEM Menu Bar
        f'<rect x="0" y="0" width="{active_plate.width}" height="30" fill="{pal["menubar_bg"]}" stroke="{pal["win_border"]}" stroke-width="1.5" />',
        (
            f'<text x="16" y="20" font-family="{sans_font}" font-size="13" font-weight="700" fill="{pal["menubar_ink"]}">'
            + escape("   |   ".join(active_plate.menu_items))
            + "</text>"
        ),
        f'<rect x="780" y="4" width="166" height="22" fill="{pal["badge_bg"]}" stroke="{pal["win_border"]}" stroke-width="1" />',
        (
            f'<text x="863" y="19" text-anchor="middle" font-family="{mono_font}" font-size="11" font-weight="700" fill="{pal["badge_ink"]}">'
            "RESEARCH ONLY"
            "</text>"
        ),
    ]

    # Render each tiled AES window
    for win in active_plate.windows:
        parts.append(
            f'<rect x="{win.x + 4}" y="{win.y + 4}" width="{win.width}" height="{win.height}" fill="{pal["win_shadow"]}" />'
        )
        parts.append(
            f'<rect x="{win.x}" y="{win.y}" width="{win.width}" height="{win.height}" fill="{pal["win_bg"]}" stroke="{pal["win_border"]}" stroke-width="2" />'
        )
        # AES title bar + close gadget
        parts.append(
            f'<rect x="{win.x}" y="{win.y}" width="{win.width}" height="24" fill="{pal["title_bg"]}" stroke="{pal["win_border"]}" stroke-width="1.5" />'
        )
        parts.append(
            f'<rect x="{win.x + 5}" y="{win.y + 5}" width="14" height="14" fill="{pal["win_bg"]}" stroke="{pal["win_border"]}" stroke-width="1" />'
        )
        parts.append(
            f'<line x1="{win.x + 8}" y1="{win.y + 8}" x2="{win.x + 16}" y2="{win.y + 16}" stroke="{pal["win_border"]}" stroke-width="1.5" />'
        )
        parts.append(
            f'<line x1="{win.x + 16}" y1="{win.y + 8}" x2="{win.x + 8}" y2="{win.y + 16}" stroke="{pal["win_border"]}" stroke-width="1.5" />'
        )
        parts.append(
            f'<text x="{win.x + 28}" y="{win.y + 16}" font-family="{mono_font}" font-size="12" font-weight="700" fill="{pal["title_ink"]}">'
            + escape(win.title)
            + "</text>"
        )
        # Subheader strip
        parts.append(
            f'<rect x="{win.x + 1}" y="{win.y + 24}" width="{win.width - 2}" height="20" fill="{pal["sub_bg"]}" stroke="{pal["win_border"]}" stroke-width="1" />'
        )
        parts.append(
            f'<text x="{win.x + 10}" y="{win.y + 38}" font-family="{mono_font}" font-size="10.5" fill="{pal["sub_ink"]}">'
            + escape(win.subtitle)
            + "</text>"
        )

        if win.window_id == "vdi_survival":
            px = float(win.x + 44)
            py = float(win.y + 58)
            pw = float(win.width - 68)
            ph = float(win.height - 118)
            parts.append(
                f'<rect x="{px:.0f}" y="{py:.0f}" width="{pw:.0f}" height="{ph:.0f}" fill="{pal["win_bg"]}" stroke="{pal["grid_line"]}" stroke-width="1" />'
            )
            for frac in (0.25, 0.5, 0.75):
                gy = py + frac * ph
                parts.append(
                    f'<line x1="{px:.1f}" y1="{gy:.1f}" x2="{px + pw:.1f}" y2="{gy:.1f}" stroke="{pal["grid_line"]}" stroke-width="1" stroke-dasharray="3,3" />'
                )
            line_pts, area_pts = _build_vdi_step_polyline_points(
                active_plate.step_curve, px, py, pw, ph
            )
            parts.append(
                f'<polygon points="{area_pts}" fill="{pal["plot_fill"]}" opacity="0.65" />'
            )
            parts.append(
                f'<polyline points="{line_pts}" fill="none" stroke="{pal["plot_line"]}" stroke-width="2.5" />'
            )
            for marker_tau in (0.50, 0.70, 0.85):
                mx = px + marker_tau * pw
                parts.append(
                    f'<line x1="{mx:.1f}" y1="{py:.1f}" x2="{mx:.1f}" y2="{py + ph:.1f}" stroke="{pal["marker_ink"]}" stroke-width="1.2" stroke-dasharray="4,2" />'
                )
                parts.append(
                    f'<text x="{mx:.1f}" y="{py + ph + 13:.1f}" text-anchor="middle" font-family="{mono_font}" font-size="10" font-weight="700" fill="{pal["marker_ink"]}">{marker_tau:.2f}</text>'
                )
            parts.append(
                f'<text x="{px - 6:.1f}" y="{py + 10:.1f}" text-anchor="end" font-family="{mono_font}" font-size="10" fill="{pal["mute_ink"]}">1.0</text>'
            )
            parts.append(
                f'<text x="{px - 6:.1f}" y="{py + ph:.1f}" text-anchor="end" font-family="{mono_font}" font-size="10" fill="{pal["mute_ink"]}">0.0</text>'
            )
            for idx, line in enumerate(win.lines[:2]):
                parts.append(
                    f'<text x="{win.x + 12}" y="{win.y + win.height - 26 + idx * 14}" font-family="{mono_font}" font-size="10.5" fill="{pal["body_ink"]}">'
                    + escape(line)
                    + "</text>"
                )
        elif win.window_id == "autocon_console":
            start_y = win.y + 58
            for idx, line in enumerate(win.lines[:17]):
                parts.append(
                    f'<text x="{win.x + 10}" y="{start_y + idx * 12}" font-family="{mono_font}" font-size="9.5" xml:space="preserve" fill="{pal["body_ink"]}">'
                    + escape(line)
                    + "</text>"
                )
        elif win.window_id == "safety_alerts":
            is_alert = active_plate.safety_status != "NOMINAL"
            box_bg = pal["alert_warn_bg"] if is_alert else pal["alert_ok_bg"]
            box_ink = pal["alert_warn_ink"] if is_alert else pal["alert_ok_ink"]
            parts.append(
                f'<rect x="{win.x + 10}" y="{win.y + 52}" width="{win.width - 20}" height="28" fill="{box_bg}" stroke="{pal["win_border"]}" stroke-width="1" />'
            )
            parts.append(
                f'<text x="{win.x + 18}" y="{win.y + 70}" font-family="{mono_font}" font-size="12" font-weight="700" fill="{box_ink}">'
                + escape(win.lines[0])
                + "</text>"
            )
            for idx, line in enumerate(win.lines[1:10]):
                parts.append(
                    f'<text x="{win.x + 12}" y="{win.y + 98 + idx * 18}" font-family="{mono_font}" font-size="10.5" fill="{pal["body_ink"]}">'
                    + escape(line[:62])
                    + "</text>"
                )
        else:
            start_y = win.y + 64
            for idx, line in enumerate(win.lines[:10]):
                parts.append(
                    f'<text x="{win.x + 12}" y="{start_y + idx * 20}" font-family="{mono_font}" font-size="11" xml:space="preserve" fill="{pal["body_ink"]}">'
                    + escape(line)
                    + "</text>"
                )

    # Bottom Constitutional Status Strip
    parts.append(
        f'<rect x="0" y="612" width="{active_plate.width}" height="28" fill="{pal["menubar_bg"]}" stroke="{pal["win_border"]}" stroke-width="1.5" />'
    )
    parts.append(
        f'<text x="16" y="630" font-family="{mono_font}" font-size="10.5" fill="{pal["menubar_ink"]}">'
        + escape(
            f"ZOE-GEMZ VDI/AES [{active_plate.theme}] | advisory_only=True | "
            "clinical_action_authorized=False | Non-clinical research instrumentation only"
        )
        + "</text>"
    )
    parts.append("</svg>")
    return "\n".join(parts)
