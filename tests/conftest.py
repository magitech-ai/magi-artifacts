"""Shared fixtures for artifact release tests."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
COPY_DIRS = ("knowledge", "plugins", "skills", "schemas", "generated", "scripts")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A disposable copy of the repository surfaces the planner reads."""
    destination = tmp_path / "repo"
    destination.mkdir()
    for name in COPY_DIRS:
        source = ROOT / name
        if source.is_dir():
            shutil.copytree(source, destination / name)
    return destination
