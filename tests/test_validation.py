"""Validation regression suite: bad artifacts must fail closed."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

import magi_artifacts.validate as validation
from magi_artifacts.validate import (
    validate_all,
    validate_catalog,
    validate_generated,
    validate_okf_bundle,
    validate_plugin_manifest,
    validate_skill_dir,
)

ROOT = Path(__file__).resolve().parents[1]


def test_okf_bundle_valid() -> None:
    assert validate_okf_bundle(ROOT / "knowledge" / "catalog") == ()


def test_okf_bundle_warns_on_non_concept(repo: Path) -> None:
    (repo / "knowledge" / "catalog" / "notes.md").write_text("no frontmatter\n", encoding="utf-8")
    errors = validate_okf_bundle(repo / "knowledge" / "catalog")
    assert errors and "W120" in errors[0]


def test_okf_bundle_missing_validator(tmp_path: Path) -> None:
    errors = validate_okf_bundle(tmp_path / "knowledge" / "catalog")
    assert errors and "missing OKF validator" in errors[0]


def test_okf_bundle_bad_validator_output(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        validation.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(stdout="", stderr="boom", returncode=1),
    )
    errors = validate_okf_bundle(ROOT / "knowledge" / "catalog")
    assert errors == ("boom",)


def test_okf_bundle_nonzero_without_findings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        validation.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(stdout='{"findings": []}', stderr="", returncode=1),
    )
    errors = validate_okf_bundle(ROOT / "knowledge" / "catalog")
    assert errors and "exited 1" in errors[0]


def test_plugin_manifest_valid() -> None:
    schema = ROOT / "schemas" / "plugin.schema.json"
    assert validate_plugin_manifest(ROOT / "generated/plugins/magi-core/plugin.json", schema) == ()
    assert validate_plugin_manifest(ROOT / "plugins/magi-core/plugin.json", schema) == ()


def test_plugin_manifest_missing_schema(tmp_path: Path) -> None:
    errors = validate_plugin_manifest(tmp_path / "plugin.json", tmp_path / "nope.json")
    assert errors and "missing plugin schema" in errors[0]


def test_plugin_manifest_invalid_json(tmp_path: Path) -> None:
    manifest = tmp_path / "plugin.json"
    manifest.write_text("{", encoding="utf-8")
    errors = validate_plugin_manifest(manifest, ROOT / "schemas/plugin.schema.json")
    assert errors and "invalid JSON" in errors[0]


def test_plugin_manifest_schema_violation(repo: Path) -> None:
    manifest = repo / "plugins" / "magi-core" / "plugin.json"
    data = json.loads(manifest.read_text())
    data.pop("$schema")
    manifest.write_text(json.dumps(data), encoding="utf-8")
    errors = validate_plugin_manifest(manifest, ROOT / "schemas/plugin.schema.json")
    assert errors and "$schema" in errors[0]


def test_plugin_manifest_invalid_bytes(tmp_path: Path) -> None:
    manifest = tmp_path / "plugin.json"
    manifest.write_bytes(b"\xff\xfe")
    errors = validate_plugin_manifest(manifest, ROOT / "schemas/plugin.schema.json")
    assert errors and "invalid JSON" in errors[0]


def test_skill_valid() -> None:
    assert validate_skill_dir(ROOT / "skills" / "magi-artifacts", ROOT) == ()


def test_skill_missing_validator(tmp_path: Path) -> None:
    errors = validate_skill_dir(tmp_path / "skill", tmp_path)
    assert errors and "missing skill validator" in errors[0]


def test_skill_invalid(repo: Path) -> None:
    skill = repo / "skills" / "broken"
    skill.mkdir()
    (skill / "SKILL.md").write_text("not frontmatter\n", encoding="utf-8")
    errors = validate_skill_dir(skill, ROOT)
    assert errors and any("[FAIL]" in error for error in errors)


def test_skill_nonzero_without_failure_line(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        validation.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(stdout="", stderr="", returncode=1),
    )
    errors = validate_skill_dir(tmp_path / "skill", ROOT)
    assert errors and "exited 1" in errors[0]


def test_catalog_valid_and_invalid(repo: Path) -> None:
    assert validate_catalog(ROOT) == ()
    concept = repo / "knowledge" / "catalog" / "artifacts" / "magi-core.md"
    concept.write_text(
        concept.read_text().replace('x-magi-version: "0.1.0"', 'x-magi-version: "bad"')
    )
    errors = validate_catalog(repo)
    assert errors and "semantic" in errors[0]


def test_generated_fresh_and_stale(repo: Path) -> None:
    assert validate_generated(ROOT) == ()
    generated = repo / "generated" / "checksums.txt"
    generated.write_text(generated.read_text() + "stale\n")
    errors = validate_generated(repo)
    assert errors and "content drift" in errors[0]


def test_validate_all_clean_and_broken(repo: Path) -> None:
    assert validate_all(ROOT) == ()
    shutil.rmtree(repo / "generated")
    errors = validate_all(repo)
    assert any("missing generated file" in error for error in errors)


def test_validate_all_without_knowledge_dir(tmp_path: Path) -> None:
    errors = validate_all(tmp_path)
    assert errors and any("catalog" in error for error in errors)
