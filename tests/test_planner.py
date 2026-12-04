"""Planner/writer regression suite: determinism is the pinned behavior.

Consumer: the release CLI and CI freshness gate. Probe: byte comparison of two
independent plans plus deliberate catalog mutation below.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from magi_artifacts.catalog import CatalogError
from magi_artifacts.planner import (
    _safe_source,
    json_bytes,
    plan_release,
    sha256_bytes,
)
from magi_artifacts.writer import write_plan

ROOT = Path(__file__).resolve().parents[1]


def test_plan_is_byte_identical_across_calls() -> None:
    first = plan_release(ROOT)
    second = plan_release(ROOT)
    assert first == second
    assert [(f.path, f.content) for f in first.files] == [(f.path, f.content) for f in second.files]


def test_plan_paths_and_checksums() -> None:
    plan = plan_release(ROOT)
    paths = [item.path for item in plan.files]
    assert paths == sorted(paths)
    assert "plugins/magi-core/plugin.json" in paths
    assert "plugins/magi-core/io.github.magitech-ai/catalog.json" in paths
    assert "adapters/install-map.json" in paths
    assert "checksums.txt" in paths

    checksums = next(item.content for item in plan.files if item.path == "checksums.txt").decode()
    for line in checksums.splitlines():
        digest, relative = line.split("  ", 1)
        content = next(item.content for item in plan.files if item.path == relative)
        assert digest == sha256_bytes(content)

    plugin = json.loads(
        next(item.content for item in plan.files if item.path == "plugins/magi-core/plugin.json")
    )
    assert plugin["version"] == "0.1.0"
    assert plugin["extensions"]["io.github.magitech-ai"]["artifact"] == "magi-core"

    adapter = json.loads(
        next(item.content for item in plan.files if item.path == "adapters/install-map.json")
    )
    assert adapter["artifacts"][0]["skills"] == ["artifact-promotion"]
    assert adapter["checksums"] == "checksums.txt"


def test_catalog_version_change_changes_plan(repo: Path) -> None:
    before = plan_release(repo)
    concept = repo / "knowledge" / "catalog" / "artifacts" / "magi-core.md"
    text = concept.read_text().replace('x-magi-version: "0.1.0"', 'x-magi-version: "9.9.9"')
    concept.write_text(text)
    after = plan_release(repo)
    assert before != after
    plugin = json.loads(
        next(item.content for item in after.files if item.path == "plugins/magi-core/plugin.json")
    )
    assert plugin["version"] == "9.9.9"


def test_hidden_files_are_not_packaged(repo: Path) -> None:
    source = repo / "plugins" / "magi-core"
    (source / ".DS_Store").write_bytes(b"junk")
    (source / "__pycache__").mkdir()
    (source / "__pycache__" / "x.pyc").write_bytes(b"junk")
    paths = [item.path for item in plan_release(repo).files]
    assert not any(".DS_Store" in path or "__pycache__" in path for path in paths)


def test_writer_produces_committed_tree(repo: Path, tmp_path: Path) -> None:
    plan = plan_release(repo)
    out = tmp_path / "release"
    assert write_plan(plan, out) == len(plan.files)
    assert write_plan(plan, out) == len(plan.files)
    for item in plan.files:
        assert (out / item.path).read_bytes() == item.content


def test_writer_rejects_unsafe_path(tmp_path: Path) -> None:
    from magi_artifacts.planner import PlannedFile, ReleasePlan

    for path in ("../escape", "/absolute"):
        plan = ReleasePlan(files=(PlannedFile(path=path, content=b"x"),), artifact_ids=())
        with pytest.raises(ValueError, match="unsafe planned path"):
            write_plan(plan, tmp_path / "out")


def test_safe_source_rejects_escape_and_missing_dir(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    (tmp_path / "outside").mkdir()
    with pytest.raises(CatalogError, match="escapes the repository"):
        _safe_source(root, "../outside")
    with pytest.raises(CatalogError, match="not a directory"):
        _safe_source(root, "missing")


def test_invalid_plugin_json(repo: Path) -> None:
    manifest = repo / "plugins" / "magi-core" / "plugin.json"
    manifest.write_text("not json", encoding="utf-8")
    with pytest.raises(CatalogError, match=r"not a JSON object|invalid"):
        plan_release(repo)


def test_plugin_json_must_be_object(repo: Path) -> None:
    manifest = repo / "plugins" / "magi-core" / "plugin.json"
    manifest.write_text("[]", encoding="utf-8")
    with pytest.raises(CatalogError, match="not a JSON object"):
        plan_release(repo)


def test_non_plugin_artifact_is_indexed_but_not_packaged(repo: Path) -> None:
    concept = repo / "knowledge" / "catalog" / "artifacts" / "extra.md"
    concept.write_text(
        textwrap_dedent(
            """
            ---
            type: Artifact
            x-magi-artifact-id: extra
            x-magi-kind: skill
            x-magi-version: "1.0.0"
            x-magi-source: skills/artifact-promotion
            ---
            Extra.
            """
        ),
        encoding="utf-8",
    )
    plan = plan_release(repo)
    assert plan.artifact_ids == ("extra", "magi-core")
    assert not any("plugins/extra" in path for path in (item.path for item in plan.files))


def test_no_skills_dir_yields_empty_skill_list(repo: Path) -> None:
    import shutil

    shutil.rmtree(repo / "plugins" / "magi-core" / "skills")
    adapter = json.loads(
        next(
            item.content
            for item in plan_release(repo).files
            if item.path == "adapters/install-map.json"
        )
    )
    assert adapter["artifacts"][0]["skills"] == []


def test_json_bytes_is_canonical() -> None:
    assert json_bytes({"b": 1, "a": 2}) == b'{\n  "a": 2,\n  "b": 1\n}\n'


def textwrap_dedent(text: str) -> str:
    import textwrap

    return textwrap.dedent(text).lstrip()
