"""Regression tests for AST sandbox resource-exhaustion (DoS) bypasses."""

from __future__ import annotations

import pytest

import evolving_autonomy_lab as standalone
from zoe_autonomy_lab.pipeline import safe_eval_python_predicate


@pytest.mark.parametrize(
    "expr",
    [
        "[1] * 1000000",
        "(1,) * 1000000",
        "'a' * 1000000",
        "1 << 1000000",
        "len([x for x in range(200) for y in range(200)])",
        "(2 ** 1000) ** 1000",
    ],
)
def test_package_sandbox_blocks_resource_amplification_dos(expr: str) -> None:
    """AST sandbox must reject sequence/string multiplication, huge bit-shifts, nested comp blowup, and chained pow."""
    with pytest.raises(ValueError):
        safe_eval_python_predicate(expr, {"parsed": []})


@pytest.mark.parametrize(
    "expr",
    [
        "[1] * 1000000",
        "(1,) * 1000000",
        "'a' * 1000000",
        "(2 ** 1000) ** 1000",
    ],
)
def test_standalone_sandbox_blocks_resource_amplification_dos(expr: str) -> None:
    """Standalone AST sandbox must also reject sequence/string multiplication and chained pow amplification."""
    with pytest.raises(ValueError):
        standalone.safe_eval_python_predicate(expr, {"parsed": []})
