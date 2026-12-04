"""Gate-script probes. Each gate is counterfactually broken, never just observed green."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load_script(name: str):
    path = ROOT / "scripts" / name
    spec = importlib.util.spec_from_file_location(name.removesuffix(".py"), path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_generated_fresh_gate_pass_and_mutate(repo: Path) -> None:
    gate = load_script("check_generated_fresh.py")
    assert gate.check(ROOT) == ()

    generated = repo / "generated" / "checksums.txt"
    generated.write_text(generated.read_text() + "stale\n")
    assert gate.check(repo) == ("content drift: checksums.txt",)

    (repo / "generated" / "new-file.txt").write_text("extra\n")
    assert "unexpected generated file: new-file.txt" in gate.check(repo)

    (repo / "generated" / "adapters" / "install-map.json").unlink()
    assert "missing generated file: adapters/install-map.json" in gate.check(repo)


def test_generated_fresh_main_success_and_failure(monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    gate = load_script("check_generated_fresh.py")
    assert gate.main() == 0
    monkeypatch.setattr(gate, "check", lambda root: ("content drift: x",))
    assert gate.main() == 1
    assert "content drift: x" in capsys.readouterr().err


def test_decision_drift_gate_pass_and_mutate(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    gate = load_script("check_decision_drift.py")
    assert gate.find_problems() == []
    monkeypatch.setattr(gate, "MIRROR_DIR", repo / "knowledge" / "decision-record" / "decisions")

    mirror = repo / "knowledge" / "decision-record" / "decisions" / "d-001-public-artifact-repo.md"
    mirror.unlink()
    assert gate.find_problems() == [
        "missing OKF mirror: d-001-public-artifact-repo.md for 0001-public-artifact-repo.md"
    ]

    mirror.write_text(
        mirror.read_text() if mirror.exists() else '---\nx-magi-decision-id: "D-999"\n---\n'
    )
    assert gate.find_problems()

    (repo / "knowledge" / "decision-record" / "decisions" / "d-999-orphan.md").write_text(
        "orphan\n"
    )
    assert any("orphan OKF mirror" in problem for problem in gate.find_problems())


def test_decision_drift_main_success_and_failure(monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    gate = load_script("check_decision_drift.py")
    assert gate.main() == 0
    monkeypatch.setattr(gate, "find_problems", lambda: ["bad mirror"])
    assert gate.main() == 1
    assert "bad mirror" in capsys.readouterr().err


@pytest.mark.parametrize(
    "addopts,expected",
    [
        ("--cov=magi_artifacts --cov-fail-under=100", 0),
        ("--cov=magi_artifacts --cov-fail-under=99", 1),
        ("--cov=magi_artifacts", 1),
        (["--cov=magi_artifacts", "--cov-fail-under", "100.0"], 0),
    ],
)
def test_coverage_gate_counterfactual(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, addopts: object, expected: int
) -> None:
    gate = load_script("check_coverage_gate.py")
    monkeypatch.setattr(gate, "ROOT", tmp_path)
    (tmp_path / "pyproject.toml").write_text(
        "[tool.pytest.ini_options]\naddopts = " + repr(addopts) + "\n", encoding="utf-8"
    )
    assert gate.main() == expected


def test_coverage_gate_reads_coverage_table(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    gate = load_script("check_coverage_gate.py")
    monkeypatch.setattr(gate, "ROOT", tmp_path)
    (tmp_path / "pyproject.toml").write_text(
        "[tool.coverage.report]\nfail_under = 100\n", encoding="utf-8"
    )
    assert gate.main() == 0


def test_check_all_lists_gates_and_aggregates(monkeypatch: pytest.MonkeyPatch) -> None:
    gate = load_script("check_all.py")
    labels = {label for label, _ in gate.CHECKS}
    assert {
        "ruff check",
        "pytest",
        "env ignore",
        "coverage gate",
        "decision drift",
        "generated fresh",
        "artifact validate",
    } <= labels

    monkeypatch.setattr(gate.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=0))
    assert gate.main() == 0

    codes = iter([1] + [0] * (len(gate.CHECKS) - 1))
    monkeypatch.setattr(
        gate.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=next(codes))
    )
    assert gate.main() == 1


def test_env_gate_detects_tracked_secret(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import subprocess

    gate = load_script("check_env_ignored.py")
    monkeypatch.setattr(gate, "ROOT", tmp_path)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_text(".env\n", encoding="utf-8")
    secret = tmp_path / ".env"
    secret.write_text("SECRET=1\n", encoding="utf-8")
    subprocess.run(["git", "add", "-f", ".env"], cwd=tmp_path, check=True)
    assert gate.main() == 1
