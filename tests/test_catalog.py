"""Catalog reader regression suite. Consumer: the planner. Probe: this suite."""

from __future__ import annotations

from pathlib import Path

import pytest

from magi_artifacts.catalog import CatalogError, load_catalog

ROOT = Path(__file__).resolve().parents[1]


def write_concept(root: Path, name: str = "sample.md", **fields: object) -> Path:
    artifacts = root / "knowledge" / "catalog" / "artifacts"
    artifacts.mkdir(parents=True, exist_ok=True)
    body = ["---"]
    if "type" not in fields:
        body.append("type: Artifact")
    for key, value in fields.items():
        body.append(f"{key}: {value}")
    body += ["---", "Body.", ""]
    path = artifacts / name
    path.write_text("\n".join(body), encoding="utf-8")
    return path


def base_fields() -> dict[str, object]:
    return {
        "x-magi-artifact-id": "sample",
        "x-magi-kind": "plugin",
        "x-magi-version": "1.2.3",
        "x-magi-source": "plugins/sample",
    }


def test_real_catalog_loads() -> None:
    catalog = load_catalog(ROOT / "knowledge" / "catalog")
    assert [artifact.id for artifact in catalog.artifacts] == ["magi-core"]
    artifact = catalog.artifacts[0]
    assert artifact.kind == "plugin"
    assert artifact.version == "0.1.0"
    assert artifact.source == "plugins/magi-core"
    assert artifact.generate_extension is True
    assert artifact.extension_namespace == "io.github.magitech-ai"
    assert artifact.install_target == "plugins"
    assert artifact.concept_rel == "artifacts/magi-core.md"


def test_missing_artifacts_directory(tmp_path: Path) -> None:
    with pytest.raises(CatalogError, match="no artifacts directory"):
        load_catalog(tmp_path)


@pytest.mark.parametrize("missing", list(base_fields()))
def test_missing_required_field(tmp_path: Path, missing: str) -> None:
    fields = base_fields()
    fields.pop(missing)
    write_concept(tmp_path, **fields)
    with pytest.raises(CatalogError, match=f"missing {missing}"):
        load_catalog(tmp_path / "knowledge" / "catalog")


def test_no_artifact_concepts(tmp_path: Path) -> None:
    write_concept(tmp_path, **{**base_fields(), "type": "Reference"})
    with pytest.raises(CatalogError, match="no Artifact concepts"):
        load_catalog(tmp_path / "knowledge" / "catalog")


def test_duplicate_ids(tmp_path: Path) -> None:
    write_concept(tmp_path, "a.md", **base_fields())
    write_concept(tmp_path, "b.md", **base_fields())
    with pytest.raises(CatalogError, match="duplicate artifact ids"):
        load_catalog(tmp_path / "knowledge" / "catalog")


@pytest.mark.parametrize("source", ["/etc/plugins", "../outside", "a/../b"])
def test_unsafe_source(tmp_path: Path, source: str) -> None:
    write_concept(tmp_path, **{**base_fields(), "x-magi-source": source})
    with pytest.raises(CatalogError, match="safe repo-relative"):
        load_catalog(tmp_path / "knowledge" / "catalog")


@pytest.mark.parametrize("version", ['"1.2"', '"v1.2.3"'])
def test_non_semantic_version(tmp_path: Path, version: str) -> None:
    write_concept(tmp_path, **{**base_fields(), "x-magi-version": version})
    with pytest.raises(CatalogError, match="must be semantic"):
        load_catalog(tmp_path / "knowledge" / "catalog")


def test_invalid_id(tmp_path: Path) -> None:
    write_concept(tmp_path, **{**base_fields(), "x-magi-artifact-id": "Bad ID"})
    with pytest.raises(CatalogError, match="invalid artifact id"):
        load_catalog(tmp_path / "knowledge" / "catalog")


def test_missing_frontmatter(tmp_path: Path) -> None:
    path = write_concept(tmp_path, **base_fields())
    path.write_text("no frontmatter\n", encoding="utf-8")
    with pytest.raises(CatalogError, match="missing frontmatter"):
        load_catalog(tmp_path / "knowledge" / "catalog")


def test_unterminated_frontmatter(tmp_path: Path) -> None:
    path = write_concept(tmp_path, **base_fields())
    path.write_text("---\ntype: Artifact\n", encoding="utf-8")
    with pytest.raises(CatalogError, match="unterminated frontmatter"):
        load_catalog(tmp_path / "knowledge" / "catalog")


def test_invalid_yaml(tmp_path: Path) -> None:
    path = write_concept(tmp_path, **base_fields())
    path.write_text("---\ntype: [broken\n---\n", encoding="utf-8")
    with pytest.raises(CatalogError, match="invalid YAML"):
        load_catalog(tmp_path / "knowledge" / "catalog")


def test_frontmatter_not_mapping(tmp_path: Path) -> None:
    path = write_concept(tmp_path, **base_fields())
    path.write_text("---\n- one\n- two\n---\n", encoding="utf-8")
    with pytest.raises(CatalogError, match="not a mapping"):
        load_catalog(tmp_path / "knowledge" / "catalog")


def test_non_string_field(tmp_path: Path) -> None:
    write_concept(tmp_path, **{**base_fields(), "x-magi-kind": 7})
    with pytest.raises(CatalogError, match="non-empty string"):
        load_catalog(tmp_path / "knowledge" / "catalog")


@pytest.mark.parametrize("value,expected", [("false", False), ("TRUE", True)])
def test_flag_strings(tmp_path: Path, value: str, expected: bool) -> None:
    write_concept(tmp_path, **{**base_fields(), "x-magi-generate-extension": value})
    catalog = load_catalog(tmp_path / "knowledge" / "catalog")
    assert catalog.artifacts[0].generate_extension is expected


def test_flag_boolean(tmp_path: Path) -> None:
    fields = base_fields()
    fields["x-magi-generate-extension"] = True
    write_concept(tmp_path, **fields)
    catalog = load_catalog(tmp_path / "knowledge" / "catalog")
    assert catalog.artifacts[0].generate_extension is True


def test_invalid_flag(tmp_path: Path) -> None:
    write_concept(tmp_path, **{**base_fields(), "x-magi-generate-extension": "perhaps"})
    with pytest.raises(CatalogError, match="must be true or false"):
        load_catalog(tmp_path / "knowledge" / "catalog")


def test_defaults_and_title(tmp_path: Path) -> None:
    write_concept(tmp_path, **base_fields())
    artifact = load_catalog(tmp_path / "knowledge" / "catalog").artifacts[0]
    assert artifact.title == "sample"
    assert artifact.description == ""
    assert artifact.extension_namespace == "io.github.magitech-ai"
    assert artifact.install_target == "plugins"


def test_explicit_title_and_description(tmp_path: Path) -> None:
    fields = base_fields()
    fields.update(title="Sample title", description="Sample description")
    write_concept(tmp_path, **fields)
    artifact = load_catalog(tmp_path / "knowledge" / "catalog").artifacts[0]
    assert artifact.title == "Sample title"
    assert artifact.description == "Sample description"


def test_artifacts_are_sorted(tmp_path: Path) -> None:
    for name in ("zebra", "alpha"):
        write_concept(tmp_path, f"{name}.md", **{**base_fields(), "x-magi-artifact-id": name})
    catalog = load_catalog(tmp_path / "knowledge" / "catalog")
    assert [a.id for a in catalog.artifacts] == ["alpha", "zebra"]
