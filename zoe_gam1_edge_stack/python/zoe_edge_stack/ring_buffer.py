"""Zoe Swellmark GAM-1 Edge Stack: Fixed-capacity sliding-window safety ring buffer.

Non-clinical computational research and instrumentation prototype only.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

from .scorers import AdvisoryLevel, PType

MAX_W = 20


def window_for_modality(modality: int) -> int:
    if modality in (int(PType.ARM_REACH), int(PType.WC_DRIVE)):
        return 10
    if modality in (
        int(PType.KNEE_GAIT),
        int(PType.ANKLE_GAIT),
        int(PType.TASK_WALK_CARRY_PLACE),
    ):
        return 20
    raise ValueError(f"invalid modality: {modality!r}")


@dataclass(frozen=True)
class RingBufferState:
    modality: int
    window_size: int
    n_valid: int
    incomplete_count: int
    warmed_up: bool
    a50: float
    a70: float
    a85: float
    instability_last_10: int
    safety: AdvisoryLevel
    quality: AdvisoryLevel
    progression: AdvisoryLevel
    last_incomplete: bool
    advisory_only: bool = True
    clinical_action_authorized: bool = False
    cure_claim: bool = False
    wet_lab_validation_required: bool = True
    sentience_claimed: bool = False
    zoe_clone_claimed: bool = False
    l5_agi_qualified: bool = False
    actuator_command_issued: bool = False


class SlidingRingBuffer:
    """Fixed-capacity (MAX_W=20) sliding window with zero allocation during push()."""

    __slots__ = (
        "modality",
        "window_size",
        "_p_slots",
        "_instab_slots",
        "_head_idx",
        "_count",
        "_incomplete_count",
        "_latest_instability",
        "_last_incomplete",
    )

    def __init__(self, modality: int) -> None:
        self.modality = int(modality)
        self.window_size = window_for_modality(self.modality)
        self._p_slots: list[float] = [0.0] * MAX_W
        self._instab_slots: list[bool] = [False] * MAX_W
        self._head_idx: int = 0
        self._count: int = 0
        self._incomplete_count: int = 0
        self._latest_instability: bool = False
        self._last_incomplete: bool = False

    def reset(self) -> None:
        for i in range(MAX_W):
            self._p_slots[i] = 0.0
            self._instab_slots[i] = False
        self._head_idx = 0
        self._count = 0
        self._incomplete_count = 0
        self._latest_instability = False
        self._last_incomplete = False

    def push(self, p: float, instability_event: bool, valid_sensors: bool) -> None:
        if not valid_sensors or not math.isfinite(p) or p < 0.0 or p > 1.0:
            self._incomplete_count += 1
            self._last_incomplete = True
            return

        w = self.window_size
        self._p_slots[self._head_idx] = float(p)
        instab = bool(instability_event)
        self._instab_slots[self._head_idx] = instab
        self._head_idx = (self._head_idx + 1) % w
        if self._count < w:
            self._count += 1
        self._latest_instability = instab
        self._last_incomplete = False

    def state(self) -> RingBufferState:
        w = self.window_size
        n = self._count
        warmed_up = n >= (w // 2)

        if n > 0:
            cnt50 = 0
            cnt70 = 0
            cnt85 = 0
            for idx in range(n):
                val = self._p_slots[idx]
                if val > 0.50:
                    cnt50 += 1
                if val > 0.70:
                    cnt70 += 1
                if val > 0.85:
                    cnt85 += 1
            inv_n = 1.0 / float(n)
            a50_w = float(cnt50) * inv_n
            a70_w = float(cnt70) * inv_n
            a85_w = float(cnt85) * inv_n
        else:
            a50_w = 0.0
            a70_w = 0.0
            a85_w = 0.0

        recent_k = n if n < 10 else 10
        instab10 = 0
        for offset in range(recent_k):
            slot = (self._head_idx - 1 - offset) % w
            if self._instab_slots[slot]:
                instab10 += 1

        if n > 0 and (self._latest_instability or instab10 >= 2 or a50_w < 0.40):
            safety = AdvisoryLevel.RED
        elif n > 0 and (instab10 == 1 or a50_w < 0.60):
            safety = AdvisoryLevel.YELLOW
        else:
            safety = AdvisoryLevel.GREEN

        if not warmed_up:
            quality = AdvisoryLevel.GREEN
            progression = AdvisoryLevel.GREEN
        else:
            if a70_w < 0.30:
                quality = AdvisoryLevel.RED
            elif a70_w < 0.65:
                quality = AdvisoryLevel.YELLOW
            else:
                quality = AdvisoryLevel.GREEN

            if safety == AdvisoryLevel.RED or a70_w < 0.30:
                progression = AdvisoryLevel.RED
            elif safety == AdvisoryLevel.GREEN and a70_w >= 0.65 and a85_w >= 0.25:
                progression = AdvisoryLevel.GREEN
            else:
                progression = AdvisoryLevel.YELLOW

        return RingBufferState(
            modality=self.modality,
            window_size=w,
            n_valid=n,
            incomplete_count=self._incomplete_count,
            warmed_up=warmed_up,
            a50=a50_w,
            a70=a70_w,
            a85=a85_w,
            instability_last_10=instab10,
            safety=safety,
            quality=quality,
            progression=progression,
            last_incomplete=self._last_incomplete,
        )
