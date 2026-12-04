"""Shared pytest fixtures for zoe_studio Milestone M1 tests."""
from __future__ import annotations

from pathlib import Path
import pytest

from zoe_studio.engine import StudioEngine


@pytest.fixture
def isolated_engine(tmp_path: Path) -> StudioEngine:
    eng = StudioEngine(state_dir=tmp_path / "studio_state")
    try:
        yield eng
    finally:
        eng.close()
