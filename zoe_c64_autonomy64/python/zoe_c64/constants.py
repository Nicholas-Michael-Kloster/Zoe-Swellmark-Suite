"""Canonical constants, quantization helpers, and constitutional invariants for Zoe Swellmark Autonomy Console 64."""

from __future__ import annotations

import math

CONSTITUTIONAL_NOTICE = {
    "advisory_only": True,
    "clinical_action_authorized": False,
    "cure_claim": False,
    "wet_lab_validation_required": True,
    "sentience_claimed": False,
    "zoe_clone_claimed": False,
    "l5_agi_qualified": False,
    "framing": "non-clinical computational research, archival, and educational instrumentation only",
}

TAU_GRID_11: tuple[float, ...] = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
THRESH_11: tuple[int, ...] = (0, 26, 51, 77, 102, 128, 153, 179, 204, 230, 255)

T_050: int = 128
T_070: int = 179
T_085: int = 217

P8AF_MAGIC: bytes = b"P8AF"
P8AF_HEADER_SIZE: int = 16
P8AF_VERSION: int = 1

PTYPE_NAMES: dict[int, str] = {
    0: "knee_gait",
    1: "ankle_gait",
    2: "arm_reach",
    3: "task",
    4: "wc",
    5: "sts",
    6: "free_gait",
}

PTYPE_BY_NAME: dict[str, int] = {name: code for code, name in PTYPE_NAMES.items()}

PTYPE_SEQ_LABELS: dict[int, str] = {
    0: "KNEE_GAIT",
    1: "ANKLE_GAIT",
    2: "ARM_REACH",
    3: "TASK",
    4: "WC",
    5: "STS",
    6: "FREE_GAIT",
}

GOLDEN_AUTOSMALL_FLOATS: list[float] = [0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75]
GOLDEN_AUTOSMALL_HEX: str = "0A00336680A6B3CCE61A99BF"


def clamp01(x: float) -> float:
    """Clamp a scalar to [0.0, 1.0] matching C99 fmin(1.0, fmax(0.0, x))."""
    val = float(x)
    if math.isnan(val):
        return 0.0
    if val < 0.0:
        return 0.0
    if val > 1.0:
        return 1.0
    return val


def quantize_p(p: float) -> int:
    """Quantize a probability/autonomy value in [0.0, 1.0] to uint8 via floor(clamp01(p)*255 + 0.5)."""
    return int(math.floor(clamp01(p) * 255.0 + 0.5))


def dequantize_p(b: int) -> float:
    """Dequantize an 8-bit integer (0..255) back to float in [0.0, 1.0]."""
    b_int = int(b)
    if b_int < 0 or b_int > 255:
        raise ValueError(f"byte must be in 0..255, got {b}")
    return float(b_int) / 255.0
