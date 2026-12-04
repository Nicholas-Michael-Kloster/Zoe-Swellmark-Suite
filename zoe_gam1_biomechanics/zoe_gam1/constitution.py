"""Constitutional framing and non-clinical epistemic boundaries for Zoe GAM-1."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass


NON_CLINICAL_DISCLAIMER = (
    "Computational biomechanics and assistive-robotics research instrumentation only "
    "(not a cleared medical device, clinical diagnosis, or patient treatment recommendation)."
)

EXPECTED_CONSTITUTIONAL_FLAGS: dict[str, bool] = {
    "advisory_only": True,
    "clinical_action_authorized": False,
    "cure_claim": False,
    "wet_lab_validation_required": True,
    "sentience_claimed": False,
    "zoe_clone_claimed": False,
    "l5_agi_qualified": False,
}


@dataclass(frozen=True)
class ConstitutionalFraming:
    """Immutable non-clinical constitutional invariants for all GAM-1 outputs."""

    advisory_only: bool = True
    clinical_action_authorized: bool = False
    cure_claim: bool = False
    wet_lab_validation_required: bool = True
    sentience_claimed: bool = False
    zoe_clone_claimed: bool = False
    l5_agi_qualified: bool = False
    disclaimer: str = NON_CLINICAL_DISCLAIMER

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


CONSTITUTIONAL_FRAMING = ConstitutionalFraming()


def assert_constitutional_invariants(obj: object) -> None:
    """Verify all 7 constitutional flags and non-empty disclaimer on an object or mapping.

    Accepts a `ConstitutionalFraming`, a mapping containing the 7 flags + `disclaimer`,
    a mapping containing a nested `"constitutional"` mapping, or an arbitrary object
    with either direct attributes or a `.constitutional` attribute.
    """
    target: object = obj
    if isinstance(obj, Mapping) and "constitutional" in obj and "advisory_only" not in obj:
        target = obj["constitutional"]
    elif hasattr(obj, "constitutional") and not hasattr(obj, "advisory_only"):
        target = getattr(obj, "constitutional")

    if isinstance(target, Mapping):
        getter = target.get
        has_key = lambda k: k in target
    else:
        getter = lambda k, default=None: getattr(target, k, default)
        has_key = lambda k: hasattr(target, k)

    for key, expected in EXPECTED_CONSTITUTIONAL_FLAGS.items():
        if not has_key(key):
            raise ValueError(f"Missing constitutional invariant flag: {key!r}")
        actual = getter(key)
        if type(actual) is not bool or actual is not expected:
            raise ValueError(
                f"Constitutional invariant violation for {key!r}: expected {expected!r}, got {actual!r}"
            )

    if not has_key("disclaimer"):
        raise ValueError("Missing constitutional invariant field: 'disclaimer'")
    disclaimer = getter("disclaimer")
    if not isinstance(disclaimer, str) or not disclaimer.strip():
        raise ValueError("Constitutional disclaimer must be a non-empty string")
