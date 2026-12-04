"""Byte-for-byte comparison of committed generated files with a fresh plan."""

from __future__ import annotations

from pathlib import Path


def collect_tree(root: Path) -> dict[str, bytes]:
    if not root.is_dir():
        return {}
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def compare_trees(expected: Path, actual: Path) -> list[str]:
    expected_files = collect_tree(expected)
    actual_files = collect_tree(actual)
    problems: list[str] = []
    for path in sorted(set(expected_files) - set(actual_files)):
        problems.append(f"missing generated file: {path}")
    for path in sorted(set(actual_files) - set(expected_files)):
        problems.append(f"unexpected generated file: {path}")
    for path in sorted(set(expected_files) & set(actual_files)):
        if expected_files[path] != actual_files[path]:
            problems.append(f"content drift: {path}")
    return problems
