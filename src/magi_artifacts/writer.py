"""Thin writer: materialize a release plan without making any decisions."""

from __future__ import annotations

from pathlib import Path

from .planner import ReleasePlan


def write_plan(plan: ReleasePlan, out_dir: Path) -> int:
    """Write every planned file under ``out_dir`` and return the file count."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written = 0
    for item in plan.files:
        relative = Path(item.path)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"unsafe planned path: {item.path}")
        destination = out_dir / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(item.content)
        written += 1
    return written
