"""Fail-closed conformance checks for plugins, skills, OKF bundles and generated output."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from jsonschema import Draft202012Validator

from .catalog import CatalogError, load_catalog
from .freshness import compare_trees
from .planner import plan_release
from .writer import write_plan


def validate_okf_bundle(bundle: Path) -> tuple[str, ...]:
    script = bundle.parents[1] / "scripts" / "vendor" / "okf_validate.py"
    if not script.is_file():
        return (f"missing OKF validator: {script}",)
    result = subprocess.run(
        [sys.executable, str(script), str(bundle), "--strict", "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError:
        return (result.stderr.strip() or f"OKF validator produced no JSON for {bundle}",)
    errors: list[str] = []
    for finding in payload.get("findings", []):
        if finding.get("level") in {"error", "warning"}:
            errors.append(
                f"{bundle.name}: {finding.get('code', 'OKF')} {finding.get('message', '')}"
            )
    if result.returncode != 0 and not errors:
        errors.append(f"{bundle.name}: validator exited {result.returncode}")
    return tuple(errors)


def validate_plugin_manifest(manifest: Path, schema_path: Path) -> tuple[str, ...]:
    if not schema_path.is_file():
        return (f"missing plugin schema: {schema_path}",)
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        return (f"{manifest}: invalid JSON: {exc}",)
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    return tuple(
        f"{manifest.name}: {error.message}"
        for error in sorted(validator.iter_errors(data), key=lambda e: (list(e.path), e.message))
    )


def validate_skill_dir(skill_dir: Path, repo_root: Path) -> tuple[str, ...]:
    script = repo_root / "scripts" / "vendor" / "validate_skill.py"
    if not script.is_file():
        return (f"missing skill validator: {script}",)
    result = subprocess.run(
        [sys.executable, str(script), "--skill-dir", str(skill_dir)],
        capture_output=True,
        text=True,
        check=False,
    )
    errors = tuple(line for line in result.stdout.splitlines() if line.startswith("[FAIL]"))
    if result.returncode != 0 and not errors:
        errors = (f"{skill_dir.name}: skill validator exited {result.returncode}",)
    return errors


def validate_catalog(repo_root: Path) -> tuple[str, ...]:
    try:
        load_catalog(repo_root / "knowledge" / "catalog")
    except CatalogError as exc:
        return (f"catalog: {exc}",)
    return ()


def validate_generated(repo_root: Path) -> tuple[str, ...]:
    generated = repo_root / "generated"
    try:
        plan = plan_release(repo_root)
    except CatalogError as exc:
        return (f"catalog: {exc}",)
    with tempfile.TemporaryDirectory(prefix="magi-validate-") as tmp:
        write_plan(plan, Path(tmp))
        return tuple(compare_trees(Path(tmp), generated))


def validate_all(repo_root: Path) -> tuple[str, ...]:
    errors: list[str] = []
    schema_path = repo_root / "schemas" / "plugin.schema.json"

    plugins_dir = repo_root / "plugins"
    for manifest in sorted(plugins_dir.glob("*/plugin.json")):
        errors.extend(validate_plugin_manifest(manifest, schema_path))

    skill_dirs = sorted(
        {path.parent for path in repo_root.glob("skills/*/SKILL.md")}
        | {path.parent for path in plugins_dir.glob("*/skills/*/SKILL.md")}
    )
    for skill_dir in skill_dirs:
        errors.extend(validate_skill_dir(skill_dir, repo_root))

    knowledge_dir = repo_root / "knowledge"
    if knowledge_dir.is_dir():
        for bundle in sorted(path for path in knowledge_dir.iterdir() if path.is_dir()):
            if (bundle / "index.md").is_file():
                errors.extend(validate_okf_bundle(bundle))

    errors.extend(validate_catalog(repo_root))
    errors.extend(validate_generated(repo_root))
    return tuple(errors)
