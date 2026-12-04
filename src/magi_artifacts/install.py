"""Checksum-verified installer for published artifacts.

Installs a plugin package (for `agentplugins`) and flattens its skills into
`skills/` (for `npx skills` discovery), so one verified release serves both
external installer paths.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from pathlib import Path

from .planner import GENERATED_BY, json_bytes, sha256_bytes


class InstallError(ValueError):
    """Raised when a release cannot be trusted or an artifact is missing."""


@dataclass(frozen=True)
class InstallResult:
    plugins: tuple[str, ...]
    skills: tuple[str, ...]


IGNORED_RELEASE_FILES = frozenset({"checksums.txt", ".magi-artifacts-installed.json"})


def _safe_relative(root: Path, value: str, label: str) -> Path:
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        raise InstallError(f"unsafe {label}: {value}")
    resolved_root = root.resolve()
    resolved = (root / path).resolve()
    if resolved != resolved_root and resolved_root not in resolved.parents:
        raise InstallError(f"{label} escapes the release tree: {value}")
    return root / path


def _destination_conflicts(source: Path, destination: Path) -> tuple[str, ...]:
    """Refuse to overwrite files the target already owns with different content.

    Identical files are allowed so reinstalls remain idempotent. This protects
    hand-maintained canonical sources in a consuming agents-home from being
    silently replaced by generated release copies.
    """
    problems: list[str] = []
    for path in sorted(source.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(source).as_posix()
        existing = destination / relative
        if (
            existing.is_symlink()
            or (existing.exists() and not existing.is_file())
            or (existing.is_file() and existing.read_bytes() != path.read_bytes())
        ):
            problems.append(f"destination conflict: {relative}")
    return tuple(problems)


def _symlinked_parents(target: Path, destination: Path) -> tuple[str, ...]:
    """Reject symlinks anywhere between the target root and a copy destination.

    Otherwise ``copytree`` follows them and writes outside the declared target,
    even when no conflicting file exists at the destination yet.
    """
    problems: list[str] = []
    current = target
    for part in destination.relative_to(target).parts:
        current = current / part
        if current.is_symlink():
            problems.append(
                f"destination parent is a symlink: {current.relative_to(target).as_posix()}"
            )
    return tuple(problems)


def verify_checksums(dist: Path) -> tuple[str, ...]:
    """Verify every release file, and reject files that have no checksum entry."""
    checksum_file = dist / "checksums.txt"
    if checksum_file.is_symlink():
        return ("unsafe release entry: checksums.txt",)
    if not checksum_file.is_file():
        return ("missing checksums.txt",)
    problems: list[str] = []
    listed: set[str] = set()
    for line in checksum_file.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        if "  " not in line:
            problems.append(f"malformed checksum line: {line!r}")
            continue
        digest, relative = line.split("  ", 1)
        path = Path(relative)
        if path.is_absolute() or ".." in path.parts:
            problems.append(f"unsafe checksum path: {relative}")
            continue
        listed.add(path.as_posix())
        candidate = dist / path
        if not candidate.is_file():
            problems.append(f"missing release file: {relative}")
        elif sha256_bytes(candidate.read_bytes()) != digest:
            problems.append(f"checksum mismatch: {relative}")

    for path in sorted(dist.rglob("*")):
        relative = path.relative_to(dist).as_posix()
        if relative in IGNORED_RELEASE_FILES:
            continue
        if path.is_symlink():
            problems.append(f"unsafe release entry: {relative}")
            continue
        if path.is_dir():
            continue
        if not path.is_file():
            problems.append(f"unsafe release entry: {relative}")
            continue
        if relative not in listed:
            problems.append(f"unlisted release file: {relative}")
    return tuple(problems)


def install(dist: Path, target: Path, plugin: str | None = None) -> InstallResult:
    problems = verify_checksums(dist)
    if problems:
        raise InstallError("; ".join(problems))

    adapter_path = dist / "adapters" / "install-map.json"
    if not adapter_path.is_file():
        raise InstallError("missing adapters/install-map.json")
    try:
        adapter = json.loads(adapter_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InstallError(f"invalid install map: {exc}") from exc

    entries = adapter.get("artifacts", [])
    if not isinstance(entries, list):
        raise InstallError("install map artifacts is not a list")
    if plugin is not None:
        entries = [entry for entry in entries if entry.get("id") == plugin]
        if not entries:
            raise InstallError(f"unknown plugin: {plugin}")

    resolved_dist = dist.resolve()
    resolved_target = target.resolve()
    if (
        resolved_target == resolved_dist
        or resolved_dist in resolved_target.parents
        or resolved_target in resolved_dist.parents
    ):
        raise InstallError("target overlaps the release directory")
    target.mkdir(parents=True, exist_ok=True)
    installed_plugins: list[str] = []
    installed_skills: list[str] = []
    copies: list[tuple[Path, Path]] = []
    for entry in entries:
        artifact_id = entry.get("id")
        plugin_path = entry.get("plugin_path")
        if not isinstance(artifact_id, str) or not isinstance(plugin_path, str):
            raise InstallError("install map entry is malformed")
        if Path(artifact_id).name != artifact_id:
            raise InstallError(f"unsafe artifact id: {artifact_id}")
        source = _safe_relative(dist, plugin_path, "plugin path")
        if not source.is_dir():
            raise InstallError(f"missing plugin directory: {plugin_path}")
        copies.append((source, target / "plugins" / artifact_id))
        installed_plugins.append(artifact_id)

        skills = entry.get("skills", [])
        if not isinstance(skills, list):
            raise InstallError("install map skills is not a list")
        for skill in skills:
            if not isinstance(skill, str) or Path(skill).name != skill:
                raise InstallError(f"unsafe skill name: {skill}")
            skill_source = _safe_relative(source / "skills", skill, "skill name")
            if not skill_source.is_dir():
                raise InstallError(f"missing skill directory: {skill}")
            copies.append((skill_source, target / "skills" / skill))
            installed_skills.append(skill)

    conflicts: list[str] = []
    for source, destination in copies:
        conflicts.extend(_symlinked_parents(target, destination))
        conflicts.extend(_destination_conflicts(source, destination))
    if conflicts:
        raise InstallError("; ".join(sorted(set(conflicts))))

    for source, destination in copies:
        try:
            shutil.copytree(source, destination, dirs_exist_ok=True, symlinks=True)
        except shutil.Error as exc:
            raise InstallError(f"copy failed: {exc}") from exc

    checksums = dist / "checksums.txt"
    marker = {
        "generated_by": GENERATED_BY,
        "artifacts": sorted({entry.get("id") for entry in entries}),
        "checksums_sha256": sha256_bytes(checksums.read_bytes()),
    }
    (target / ".magi-artifacts-installed.json").write_bytes(json_bytes(marker))
    return InstallResult(tuple(sorted(installed_plugins)), tuple(sorted(installed_skills)))
