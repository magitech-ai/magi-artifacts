"""Slice 1 regression suite: the template surface is complete and self-consistent.

Consumer: a fresh `agents-home` checkout created from this repository as a GitHub
Template. Probe: these assertions plus the gate-script subprocess calls below.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_PATHS = [
    "AGENTS.md",
    "GLOSSARY.md",
    "README.md",
    "pyproject.toml",
    "ruff.toml",
    "docs/agents/issue-tracker.md",
    "docs/agents/triage-labels.md",
    "docs/agents/domain.md",
    "docs/adr",
    "knowledge/catalog/index.md",
    "knowledge/decision-record/index.md",
    "skills",
    "scripts/check_env_ignored.py",
    ".github/workflows/ci.yml",
]

AGENTS_LAWS = [
    "no dead code",
    ".env",
    "lower",
    "counterfactually",
    "source hierarchy",
    "worktree",
]

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def test_required_paths_exist() -> None:
    missing = [p for p in REQUIRED_PATHS if not (ROOT / p).exists()]
    assert missing == [], f"missing template surface: {missing}"


def test_env_is_always_git_ignored() -> None:
    lines = [line.strip() for line in (ROOT / ".gitignore").read_text().splitlines()]
    assert ".env" in lines
    assert any(line in {".env.*", ".env*"} for line in lines)
    assert "!.env.example" in lines
    assert "!.env" not in lines
    assert "!.env.*" not in lines


def test_env_ignore_gate_passes() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/check_env_ignored.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_agents_md_contains_workspace_laws() -> None:
    text = (ROOT / "AGENTS.md").read_text().lower()
    missing = [law for law in AGENTS_LAWS if law not in text]
    assert missing == [], f"AGENTS.md missing laws: {missing}"


def test_readme_documents_both_install_paths() -> None:
    text = (ROOT / "README.md").read_text().lower()
    for token in ("template repository", "uvx magi-artifacts", "npx skills", "agentplugins"):
        assert token in text, f"README.md missing: {token}"


def test_adr_naming_convention() -> None:
    adrs = sorted(p for p in (ROOT / "docs/adr").glob("*.md") if p.name != "README.md")
    assert adrs, "docs/adr must contain at least one decision record"
    for adr in adrs:
        assert re.fullmatch(r"\d{4}-[a-z0-9]+(?:-[a-z0-9]+)*\.md", adr.name), adr.name


@pytest.mark.parametrize("bundle", ["catalog", "decision-record"])
def test_okf_bundle_root_index(bundle: str) -> None:
    index = ROOT / "knowledge" / bundle / "index.md"
    text = index.read_text()
    assert text.startswith("---\n"), f"{index} has no frontmatter"
    frontmatter = yaml.safe_load(text.split("---", 2)[1])
    assert frontmatter["okf_version"] == "0.3"
    assert frontmatter["title"]
    assert frontmatter["description"]
    assert frontmatter["license"]


def test_skills_have_valid_agent_skills_frontmatter() -> None:
    skills_root = ROOT / "skills"
    discovered = sorted(p for p in skills_root.iterdir() if (p / "SKILL.md").is_file())
    assert discovered, "template must ship at least one real skill"
    for skill_dir in discovered:
        text = (skill_dir / "SKILL.md").read_text()
        assert text.startswith("---\n"), skill_dir
        frontmatter = yaml.safe_load(text.split("---", 2)[1])
        assert frontmatter["name"] == skill_dir.name, skill_dir
        assert NAME_RE.fullmatch(frontmatter["name"]), skill_dir
        assert 1 <= len(frontmatter["description"]) <= 1024, skill_dir


def test_ci_runs_env_gate() -> None:
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    assert "check_env_ignored.py" in workflow
