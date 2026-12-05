"""Pytest entrypoint for Unified Architecture Hub Playwright & path-guard checks."""

from __future__ import annotations

import pytest

from playwright_hub import (
    HUB_ROOT,
    resolve_screenshots_dir,
    test_unified_architecture_hub_playwright,
)


def test_rejects_in_repo_screenshots_dir() -> None:
    with pytest.raises(ValueError, match="inside repository"):
        resolve_screenshots_dir(str(HUB_ROOT / "screenshots"))


def test_hub_playwright_e2e_desktop_and_mobile() -> None:
    test_unified_architecture_hub_playwright()
