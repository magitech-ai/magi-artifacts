"""Release archive probe: deterministic bytes are the pinned behavior."""

from __future__ import annotations

import importlib.util
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "make_release_archive.py"


def load_script():
    spec = importlib.util.spec_from_file_location("make_release_archive", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_archive_is_byte_identical(tmp_path: Path) -> None:
    script = load_script()
    first = tmp_path / "first.zip"
    second = tmp_path / "second.zip"
    assert script.make_archive(ROOT / "generated", first) > 0
    assert script.make_archive(ROOT / "generated", second) > 0
    assert first.read_bytes() == second.read_bytes()


def test_archive_contents(tmp_path: Path) -> None:
    script = load_script()
    path = tmp_path / "release.zip"
    script.make_archive(ROOT / "generated", path)
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        timestamps = {info.date_time for info in archive.infolist()}
        systems = {info.create_system for info in archive.infolist()}
    assert "checksums.txt" in names
    assert "plugins/magi-core/plugin.json" in names
    assert timestamps == {(1980, 1, 1, 0, 0, 0)}
    assert systems == {3}


@pytest.mark.parametrize(
    "argv,expected",
    [([], 2), (["0.1.0", "x.zip"], 2), (["v9.9.9", "x.zip"], 2)],
)
def test_cli_rejects_bad_arguments(
    monkeypatch: pytest.MonkeyPatch, argv: list[str], expected: int
) -> None:
    script = load_script()
    monkeypatch.setattr(sys, "argv", ["make_release_archive.py", *argv])
    assert script.main() == expected


def test_cli_success(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    script = load_script()
    monkeypatch.setattr(sys, "argv", ["make_release_archive.py", "v0.1.1", str(tmp_path / "x.zip")])
    assert script.main() == 0
    assert (tmp_path / "x.zip").is_file()
