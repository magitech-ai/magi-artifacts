#!/usr/bin/env python3
"""Fail-closed gate: every ADR has a matching OKF decision-record concept.

Consumer: CI and check_all.py. Probe: tests/test_decision_drift_gate.py removes a
mirror in a temp repo and asserts exit 1, then restores it and asserts exit 0.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADR_DIR = ROOT / "docs" / "adr"
MIRROR_DIR = ROOT / "knowledge" / "decision-record" / "decisions"
ADR_RE = re.compile(r"^(\d{4})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")


def mirror_name(adr: Path) -> str:
    number = int(ADR_RE.fullmatch(adr.name).group(1))
    return f"d-{number:03d}-{'-'.join(adr.stem.split('-')[1:])}.md"


def find_problems() -> list[str]:
    problems: list[str] = []
    adrs = {p.name: p for p in ADR_DIR.glob("*.md") if ADR_RE.fullmatch(p.name)}
    mirrors = {p.name: p for p in MIRROR_DIR.glob("*.md") if p.name.startswith("d-")}

    for name, adr in sorted(adrs.items()):
        expected = mirror_name(adr)
        if expected not in mirrors:
            problems.append(f"missing OKF mirror: {expected} for {name}")
            continue
        text = mirrors[expected].read_text()
        number = int(ADR_RE.fullmatch(name).group(1))
        if f'x-magi-decision-id: "D-{number:03d}"' not in text:
            problems.append(f"wrong x-magi-decision-id in {expected}")

    expected_names = {mirror_name(p) for p in adrs.values()}
    for name in sorted(set(mirrors) - expected_names):
        problems.append(f"orphan OKF mirror: {name}")

    return problems


def main() -> int:
    problems = find_problems()
    if problems:
        print("FAIL: decision-record drift", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1
    print("PASS: decision-record drift")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
