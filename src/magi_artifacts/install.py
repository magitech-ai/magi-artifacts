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


def verify_checksums(dist: Path) -> tuple[str, ...]:
    checksum_file = dist / "checksums.txt"
    if not checksum_file.is_file():
        return ("missing checksums.txt",)
    problems: list[str] = []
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
        candidate = dist / path
        if not candidate.is_file():
            problems.append(f"missing release file: {relative}")
        elif sha256_bytes(candidate.read_bytes()) != digest:
            problems.append(f"checksum mismatch: {relative}")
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

    target.mkdir(parents=True, exist_ok=True)
    installed_plugins: list[str] = []
    installed_skills: list[str] = []
    for entry in entries:
        artifact_id = entry.get("id")
        plugin_path = entry.get("plugin_path")
        if not isinstance(artifact_id, str) or not isinstance(plugin_path, str):
            raise InstallError("install map entry is malformed")
        source = dist / plugin_path
        if not source.is_dir():
            raise InstallError(f"missing plugin directory: {plugin_path}")
        shutil.copytree(source, target / "plugins" / artifact_id, dirs_exist_ok=True)
        installed_plugins.append(artifact_id)

        skills = entry.get("skills", [])
        if not isinstance(skills, list):
            raise InstallError("install map skills is not a list")
        for skill in skills:
            skill_source = source / "skills" / skill
            if not skill_source.is_dir():
                raise InstallError(f"missing skill directory: {skill}")
            shutil.copytree(skill_source, target / "skills" / skill, dirs_exist_ok=True)
            installed_skills.append(skill)

    checksums = dist / "checksums.txt"
    marker = {
        "generated_by": GENERATED_BY,
        "artifacts": sorted({entry.get("id") for entry in entries}),
        "checksums_sha256": sha256_bytes(checksums.read_bytes()),
    }
    (target / ".magi-artifacts-installed.json").write_bytes(json_bytes(marker))
    return InstallResult(tuple(sorted(installed_plugins)), tuple(sorted(installed_skills)))
