#!/usr/bin/env python3
"""Fail-closed gate: committed generated files equal a fresh deterministic plan.

Consumer: CI and `magi-artifacts validate`. Probe:
tests/test_generated_fresh_gate.py mutates a generated file in a temp copy and
asserts this gate fails, then restores it and asserts it passes.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from magi_artifacts.freshness import compare_trees
from magi_artifacts.planner import plan_release
from magi_artifacts.writer import write_plan


def check(repo_root: Path) -> tuple[str, ...]:
    plan = plan_release(repo_root)
    with tempfile.TemporaryDirectory(prefix="magi-fresh-") as tmp:
        write_plan(plan, Path(tmp))
        return tuple(compare_trees(Path(tmp), repo_root / "generated"))


def main() -> int:
    problems = check(Path(__file__).resolve().parents[1])
    if problems:
        print("FAIL: generated files are stale", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1
    print("PASS: generated files are fresh")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
