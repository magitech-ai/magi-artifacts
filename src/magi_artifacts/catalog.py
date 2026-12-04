"""Read the hand-maintained OKF catalog into typed, deterministic records.

The catalog is the only source of release truth. This module never writes and
never decides what to publish; it only parses and validates what a human put
into `knowledge/catalog/artifacts/`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
ID_RE = re.compile(r"^[a-z0-9]+(?:[.-][a-z0-9]+)*$")
REQUIRED_FIELDS = (
    "x-magi-artifact-id",
    "x-magi-kind",
    "x-magi-version",
    "x-magi-source",
)


class CatalogError(ValueError):
    """Raised when the catalog cannot be trusted."""


@dataclass(frozen=True)
class Artifact:
    id: str
    kind: str
    version: str
    source: str
    generate_extension: bool
    extension_namespace: str
    install_target: str
    title: str
    description: str
    concept_rel: str


@dataclass(frozen=True)
class Catalog:
    root: Path
    artifacts: tuple[Artifact, ...]


def _frontmatter(text: str, path: Path) -> dict[str, Any]:
    if not text.startswith("---\n"):
        raise CatalogError(f"{path}: missing frontmatter")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise CatalogError(f"{path}: unterminated frontmatter")
    try:
        data = yaml.safe_load(parts[1])
    except yaml.YAMLError as exc:
        raise CatalogError(f"{path}: invalid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise CatalogError(f"{path}: frontmatter is not a mapping")
    return data


def _text(value: Any, field: str, path: Path) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CatalogError(f"{path}: {field} must be a non-empty string")
    return value.strip()


def _flag(value: Any, path: Path) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.lower() in {"true", "false"}:
        return value.lower() == "true"
    raise CatalogError(f"{path}: x-magi-generate-extension must be true or false")


def load_catalog(root: Path) -> Catalog:
    """Load and validate every Artifact concept under ``root/artifacts``."""
    artifacts_dir = root / "artifacts"
    if not artifacts_dir.is_dir():
        raise CatalogError(f"catalog has no artifacts directory: {artifacts_dir}")

    found: list[Artifact] = []
    paths = sorted(p for p in artifacts_dir.rglob("*.md") if p.name not in {"index.md", "log.md"})
    for path in paths:
        frontmatter = _frontmatter(path.read_text(encoding="utf-8"), path)
        if frontmatter.get("type") != "Artifact":
            continue
        for field in REQUIRED_FIELDS:
            if field not in frontmatter:
                raise CatalogError(f"{path}: missing {field}")

        artifact_id = _text(frontmatter["x-magi-artifact-id"], "x-magi-artifact-id", path)
        if not ID_RE.fullmatch(artifact_id):
            raise CatalogError(f"{path}: invalid artifact id {artifact_id!r}")

        source = _text(frontmatter["x-magi-source"], "x-magi-source", path)
        if source.startswith("/") or ".." in Path(source).parts:
            raise CatalogError(f"{path}: x-magi-source must be a safe repo-relative path")

        version = _text(frontmatter["x-magi-version"], "x-magi-version", path)
        if not VERSION_RE.fullmatch(version):
            raise CatalogError(f"{path}: x-magi-version must be semantic, got {version!r}")

        found.append(
            Artifact(
                id=artifact_id,
                kind=_text(frontmatter["x-magi-kind"], "x-magi-kind", path),
                version=version,
                source=source,
                generate_extension=_flag(frontmatter.get("x-magi-generate-extension", True), path),
                extension_namespace=_text(
                    frontmatter.get("x-magi-extension-namespace", "io.github.magitech-ai"),
                    "x-magi-extension-namespace",
                    path,
                ),
                install_target=_text(
                    frontmatter.get("x-magi-install-target", "plugins"),
                    "x-magi-install-target",
                    path,
                ),
                title=frontmatter.get("title") or artifact_id,
                description=frontmatter.get("description") or "",
                concept_rel=path.relative_to(root).as_posix(),
            )
        )

    if not found:
        raise CatalogError(f"catalog has no Artifact concepts: {artifacts_dir}")

    ids = [artifact.id for artifact in found]
    if len(ids) != len(set(ids)):
        raise CatalogError(
            f"duplicate artifact ids: {sorted({i for i in ids if ids.count(i) > 1})}"
        )

    return Catalog(root=root, artifacts=tuple(sorted(found, key=lambda a: a.id)))
