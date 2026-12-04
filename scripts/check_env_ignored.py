#!/usr/bin/env python3
"""Fail-closed gate: credentials are never staged in this repository (D-037).

Checks actual git ignore behaviour, not just the presence of text in
.gitignore, and refuses to pass when a secret-looking file is tracked.

Consumer: CI and the local pre-push gate. Probe: tests/test_template_surface.py
runs this script as a subprocess and asserts a zero exit code.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

MUST_BE_IGNORED = [
    ".env",
    ".env.local",
    ".env.production",
    "config/.env",
    "config/service.env",
]
MUST_NOT_BE_IGNORED = [
    ".env.example",
    "config/service.env.example",
]


def _check_ignore(paths: list[str]) -> dict[str, bool]:
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", "--stdin"],
        cwd=ROOT,
        input="\n".join(paths) + "\n",
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode not in (0, 1):
        raise RuntimeError(f"git check-ignore failed: {result.stderr.strip()}")
    return {line.strip(): True for line in result.stdout.splitlines()}


def main() -> int:
    ignored = _check_ignore(MUST_BE_IGNORED + MUST_NOT_BE_IGNORED)
    problems: list[str] = []

    for path in MUST_BE_IGNORED:
        if path not in ignored:
            problems.append(f"NOT ignored: {path}")

    for path in MUST_NOT_BE_IGNORED:
        if path in ignored:
            problems.append(f"example file is ignored: {path}")

    tracked = subprocess.run(
        ["git", "ls-files"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    ).stdout.splitlines()
    for path in tracked:
        name = Path(path).name
        if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
            problems.append(f"tracked secret file: {path}")
        if name.endswith(".env") and name != ".env":
            problems.append(f"tracked secret file: {path}")

    if problems:
        print("FAIL: .env ignore gate", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1

    print("PASS: .env ignore gate")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
