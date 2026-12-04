#!/usr/bin/env python3
"""Local gate aggregator. Each command is also a standalone CI step.

Consumer: humans before pushing and the pre-commit hook. Probe:
tests/test_gate_scripts.py asserts every gate script is listed and that a failing
sub-check produces a non-zero aggregate exit code.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CHECKS: tuple[tuple[str, list[str]], ...] = (
    ("ruff check", [sys.executable, "-m", "ruff", "check", "."]),
    ("ruff format", [sys.executable, "-m", "ruff", "format", "--check", "."]),
    ("pytest", [sys.executable, "-m", "pytest", "-q"]),
    ("env ignore", [sys.executable, str(ROOT / "scripts/check_env_ignored.py")]),
    ("coverage gate", [sys.executable, str(ROOT / "scripts/check_coverage_gate.py")]),
    ("decision drift", [sys.executable, str(ROOT / "scripts/check_decision_drift.py")]),
    ("generated fresh", [sys.executable, str(ROOT / "scripts/check_generated_fresh.py")]),
    ("artifact validate", [sys.executable, "-m", "magi_artifacts.cli", "validate"]),
)


def main() -> int:
    failed: list[str] = []
    for label, command in CHECKS:
        print(f"==> {label}")
        result = subprocess.run(command, cwd=ROOT, check=False)
        if result.returncode != 0:
            failed.append(label)
    if failed:
        print("FAIL: " + ", ".join(failed), file=sys.stderr)
        return 1
    print("PASS: all gates")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
