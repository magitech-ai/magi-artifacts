#!/usr/bin/env python3
"""Fail-closed backstop: this repo must declare a 100% line-coverage gate.

Consumer: CI and check_all.py. Probe: tests/test_coverage_gate.py rewrites the
declared value to 99 in a temp copy and asserts exit 1 (counterfactual), then
restores 100 and asserts exit 0.
"""

from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FLOOR = 100
FLAG_RE = re.compile(r"--cov-fail-under(?:=|\s+)(\d+(?:\.\d+)?)")


def declared_gates(pyproject: Path) -> list[float]:
    data = tomllib.loads(pyproject.read_text())
    values: list[float] = []
    addopts = data.get("tool", {}).get("pytest", {}).get("ini_options", {}).get("addopts", "")
    if isinstance(addopts, list):
        addopts = " ".join(addopts)
    values.extend(float(match) for match in FLAG_RE.findall(str(addopts)))
    fail_under = data.get("tool", {}).get("coverage", {}).get("report", {}).get("fail_under")
    if fail_under is not None:
        values.append(float(fail_under))
    return values


def main() -> int:
    pyproject = ROOT / "pyproject.toml"
    gates = declared_gates(pyproject)
    problems: list[str] = []
    if not gates:
        problems.append("no coverage gate declared")
    for gate in gates:
        if gate < FLOOR:
            problems.append(f"coverage gate {gate:g}% is below the {FLOOR}% floor")

    if problems:
        print("FAIL: coverage gate", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1
    print(f"PASS: coverage gate ({gates[0]:g}%)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
