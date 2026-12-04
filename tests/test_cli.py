"""CLI regression suite: all three commands and their fail-closed paths."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from magi_artifacts.cli import main
from magi_artifacts.planner import plan_release
from magi_artifacts.writer import write_plan

ROOT = Path(__file__).resolve().parents[1]


def test_validate_success(monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    monkeypatch.chdir(ROOT)
    assert main(["validate"]) == 0
    assert "PASS" in capsys.readouterr().out


def test_validate_failure(monkeypatch: pytest.MonkeyPatch, repo: Path, capsys) -> None:
    shutil.rmtree(repo / "generated")
    monkeypatch.chdir(repo)
    assert main(["validate"]) == 1
    assert "missing generated file" in capsys.readouterr().err


def test_release(monkeypatch: pytest.MonkeyPatch, repo: Path, tmp_path: Path) -> None:
    out = tmp_path / "release"
    monkeypatch.chdir(repo)
    assert main(["release", "--out", str(out)]) == 0
    expected = plan_release(repo)
    for item in expected.files:
        assert (out / item.path).read_bytes() == item.content


def test_install_command(monkeypatch: pytest.MonkeyPatch, repo: Path, tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    write_plan(plan_release(repo), dist)
    target = tmp_path / "home"
    assert main(["install", "--from", str(dist), "--target", str(target)]) == 0
    assert (target / "skills" / "artifact-promotion" / "SKILL.md").is_file()


def test_install_command_failure(tmp_path: Path, capsys) -> None:
    assert (
        main(["install", "--from", str(tmp_path / "missing"), "--target", str(tmp_path / "home")])
        == 1
    )
    assert "FAIL: install" in capsys.readouterr().err


def test_subcommand_is_required() -> None:
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == 2


def test_module_entry_point(monkeypatch: pytest.MonkeyPatch) -> None:
    import runpy
    import sys

    monkeypatch.chdir(ROOT)
    monkeypatch.delitem(sys.modules, "magi_artifacts.cli", raising=False)
    monkeypatch.setattr("sys.argv", ["magi-artifacts", "validate"])
    with pytest.raises(SystemExit) as exc:
        runpy.run_module("magi_artifacts.cli", run_name="__main__")
    assert exc.value.code == 0
