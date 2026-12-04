"""Pure release planner: catalog + canonical sources -> an immutable file plan.

No clock, environment, network, LLM or writes are used here. The same inputs
always produce the same ``ReleasePlan``, which the thin writer materializes.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .catalog import Artifact, Catalog, CatalogError, load_catalog

GENERATED_BY = "magi-artifacts/0.1"
SKIP_PARTS = frozenset({"__pycache__", ".git", ".venv"})
CATALOG_REL = "knowledge/catalog"


@dataclass(frozen=True)
class PlannedFile:
    path: str
    content: bytes


@dataclass(frozen=True)
class ReleasePlan:
    files: tuple[PlannedFile, ...]
    artifact_ids: tuple[str, ...]


def json_bytes(value: Any) -> bytes:
    """Canonical JSON: sorted keys, stable indentation, LF, trailing newline."""
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _safe_source(repo_root: Path, source: str) -> Path:
    candidate = (repo_root / source).resolve()
    root = repo_root.resolve()
    if root not in candidate.parents and candidate != root:
        raise CatalogError(f"artifact source escapes the repository: {source}")
    if not candidate.is_dir():
        raise CatalogError(f"artifact source is not a directory: {source}")
    return candidate


def _source_files(source: Path) -> list[Path]:
    return sorted(
        (
            path
            for path in source.rglob("*")
            if path.is_file()
            and not any(
                part in SKIP_PARTS or part.startswith(".")
                for part in path.relative_to(source).parts
            )
        ),
        key=lambda path: path.relative_to(source).as_posix(),
    )


def _plugin_json(content: bytes, artifact: Artifact) -> bytes:
    try:
        data = json.loads(content.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise CatalogError(f"{artifact.source}/plugin.json is invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise CatalogError(f"{artifact.source}/plugin.json is not a JSON object")
    data["version"] = artifact.version
    extensions = dict(data.get("extensions") or {})
    extensions[artifact.extension_namespace] = {
        "artifact": artifact.id,
        "catalog": f"/{artifact.extension_namespace}/catalog.json",
        "version": artifact.version,
    }
    data["extensions"] = extensions
    return json_bytes(data)


def _extension_index(catalog: Catalog, artifact: Artifact) -> dict[str, Any]:
    concepts: list[dict[str, str]] = []
    for candidate in sorted(
        (
            p
            for p in (catalog.root / "artifacts").rglob("*.md")
            if p.name not in {"index.md", "log.md"}
        ),
        key=lambda p: p.relative_to(catalog.root).as_posix(),
    ):
        concepts.append(
            {
                "id": candidate.stem,
                "path": f"/{candidate.relative_to(catalog.root).as_posix()}",
                "sha256": sha256_bytes(candidate.read_bytes()),
            }
        )
    return {
        "generated_by": GENERATED_BY,
        "artifact": artifact.id,
        "namespace": artifact.extension_namespace,
        "catalog_version": "0.3",
        "concepts": concepts,
        "note": "Generated from the OKF catalog. Edit knowledge/catalog/ instead.",
    }


def _skill_names(source: Path) -> list[str]:
    skills_dir = source / "skills"
    if not skills_dir.is_dir():
        return []
    return sorted(
        path.parent.name for path in skills_dir.glob("*/SKILL.md") if path.parent.is_dir()
    )


def plan_release(repo_root: Path, catalog_rel: str = CATALOG_REL) -> ReleasePlan:
    """Build the complete release file plan. Pure: reads inputs, writes nothing."""
    catalog = load_catalog(repo_root / catalog_rel)
    files: list[PlannedFile] = []
    install_entries: list[dict[str, Any]] = []

    for artifact in catalog.artifacts:
        if artifact.kind != "plugin":
            continue
        source = _safe_source(repo_root, artifact.source)
        for path in _source_files(source):
            rel = path.relative_to(source).as_posix()
            content = path.read_bytes()
            if rel == "plugin.json":
                content = _plugin_json(content, artifact)
            files.append(PlannedFile(f"plugins/{artifact.id}/{rel}", content))

        if artifact.generate_extension:
            extension = _extension_index(catalog, artifact)
            files.append(
                PlannedFile(
                    f"plugins/{artifact.id}/{artifact.extension_namespace}/catalog.json",
                    json_bytes(extension),
                )
            )

        install_entries.append(
            {
                "id": artifact.id,
                "kind": artifact.kind,
                "version": artifact.version,
                "install_target": artifact.install_target,
                "plugin_path": f"plugins/{artifact.id}",
                "skills": _skill_names(source),
            }
        )

    adapter = {
        "generated_by": GENERATED_BY,
        "checksums": "checksums.txt",
        "artifacts": install_entries,
    }
    files.append(PlannedFile("adapters/install-map.json", json_bytes(adapter)))
    files.append(
        PlannedFile(
            "checksums.txt",
            "".join(
                f"{sha256_bytes(item.content)}  {item.path}\n"
                for item in sorted(files, key=lambda f: f.path)
            ).encode("utf-8"),
        )
    )

    files.sort(key=lambda item: item.path)
    return ReleasePlan(files=tuple(files), artifact_ids=tuple(a.id for a in catalog.artifacts))
