"""Installer regression suite: verification before copy is the pinned behavior."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from magi_artifacts.install import InstallError, install, verify_checksums
from magi_artifacts.planner import plan_release
from magi_artifacts.writer import write_plan

ROOT = Path(__file__).resolve().parents[1]


def make_dist(repo: Path, tmp_path: Path) -> Path:
    dist = tmp_path / "dist"
    write_plan(plan_release(repo), dist)
    return dist


def refresh_checksums(dist: Path) -> None:
    lines = []
    for path in sorted(p for p in dist.rglob("*") if p.is_file() and p.name != "checksums.txt"):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {path.relative_to(dist).as_posix()}\n")
    (dist / "checksums.txt").write_text("".join(lines), encoding="utf-8")


def test_install_layout_and_marker(repo: Path, tmp_path: Path) -> None:
    dist = make_dist(repo, tmp_path)
    target = tmp_path / "home"
    result = install(dist, target)
    assert result.plugins == ("magi-core",)
    assert result.skills == ("artifact-promotion",)
    assert (target / "plugins" / "magi-core" / "plugin.json").is_file()
    assert (target / "plugins" / "magi-core" / "io.github.magitech-ai" / "catalog.json").is_file()
    assert (target / "skills" / "artifact-promotion" / "SKILL.md").is_file()
    marker = json.loads((target / ".magi-artifacts-installed.json").read_text())
    assert marker["artifacts"] == ["magi-core"]


def test_install_is_idempotent(repo: Path, tmp_path: Path) -> None:
    dist = make_dist(repo, tmp_path)
    target = tmp_path / "home"
    install(dist, target)
    marker = (target / ".magi-artifacts-installed.json").read_bytes()
    install(dist, target)
    assert (target / ".magi-artifacts-installed.json").read_bytes() == marker


def test_install_plugin_filter(repo: Path, tmp_path: Path) -> None:
    dist = make_dist(repo, tmp_path)
    target = tmp_path / "home"
    assert install(dist, target, plugin="magi-core").plugins == ("magi-core",)
    with pytest.raises(InstallError, match="unknown plugin"):
        install(dist, target, plugin="nope")


def test_verify_checksums_missing_file(tmp_path: Path) -> None:
    assert verify_checksums(tmp_path) == ("missing checksums.txt",)


def test_verify_checksums_tampered(repo: Path, tmp_path: Path) -> None:
    dist = make_dist(repo, tmp_path)
    manifest = dist / "plugins" / "magi-core" / "plugin.json"
    manifest.write_text(manifest.read_text() + "\n", encoding="utf-8")
    errors = verify_checksums(dist)
    assert errors and "checksum mismatch" in errors[0]
    with pytest.raises(InstallError, match="checksum mismatch"):
        install(dist, tmp_path / "home")


@pytest.mark.parametrize(
    "line,expected",
    [
        ("no-separator", "malformed checksum line"),
        ("abc  /etc/passwd", "unsafe checksum path"),
        ("abc  missing/file", "missing release file"),
    ],
)
def test_verify_checksums_malformed_lines(
    repo: Path, tmp_path: Path, line: str, expected: str
) -> None:
    dist = make_dist(repo, tmp_path)
    (dist / "checksums.txt").write_text(line + "\n", encoding="utf-8")
    errors = verify_checksums(dist)
    assert errors and expected in errors[0]


def test_verify_checksums_ignores_blank_lines(repo: Path, tmp_path: Path) -> None:
    dist = make_dist(repo, tmp_path)
    (dist / "checksums.txt").write_text(
        "\n" + (dist / "checksums.txt").read_text(), encoding="utf-8"
    )
    assert verify_checksums(dist) == ()


def test_install_missing_adapter(repo: Path, tmp_path: Path) -> None:
    dist = make_dist(repo, tmp_path)
    (dist / "adapters" / "install-map.json").unlink()
    refresh_checksums(dist)
    with pytest.raises(InstallError, match="missing adapters"):
        install(dist, tmp_path / "home")


def test_install_invalid_adapter(repo: Path, tmp_path: Path) -> None:
    dist = make_dist(repo, tmp_path)
    adapter = dist / "adapters" / "install-map.json"
    adapter.write_text("{", encoding="utf-8")
    refresh_checksums(dist)
    with pytest.raises(InstallError, match="invalid install map"):
        install(dist, tmp_path / "home")


@pytest.mark.parametrize("content", ['{"artifacts": {}}', '{"artifacts": [{}]}'])
def test_install_malformed_adapter_entries(repo: Path, tmp_path: Path, content: str) -> None:
    dist = make_dist(repo, tmp_path)
    (dist / "adapters" / "install-map.json").write_text(content, encoding="utf-8")
    refresh_checksums(dist)
    with pytest.raises(InstallError):
        install(dist, tmp_path / "home")


def test_install_missing_plugin_dir(repo: Path, tmp_path: Path) -> None:
    dist = make_dist(repo, tmp_path)
    adapter_path = dist / "adapters" / "install-map.json"
    adapter = json.loads(adapter_path.read_text())
    adapter["artifacts"][0]["plugin_path"] = "plugins/gone"
    adapter_path.write_text(json.dumps(adapter), encoding="utf-8")
    refresh_checksums(dist)
    with pytest.raises(InstallError, match="missing plugin directory"):
        install(dist, tmp_path / "home")


def test_install_skills_not_list(repo: Path, tmp_path: Path) -> None:
    dist = make_dist(repo, tmp_path)
    adapter_path = dist / "adapters" / "install-map.json"
    adapter = json.loads(adapter_path.read_text())
    adapter["artifacts"][0]["skills"] = "wrong"
    adapter_path.write_text(json.dumps(adapter), encoding="utf-8")
    refresh_checksums(dist)
    with pytest.raises(InstallError, match="skills is not a list"):
        install(dist, tmp_path / "home")


def test_install_missing_skill_dir(repo: Path, tmp_path: Path) -> None:
    dist = make_dist(repo, tmp_path)
    adapter_path = dist / "adapters" / "install-map.json"
    adapter = json.loads(adapter_path.read_text())
    adapter["artifacts"][0]["skills"] = ["gone"]
    adapter_path.write_text(json.dumps(adapter), encoding="utf-8")
    refresh_checksums(dist)
    with pytest.raises(InstallError, match="missing skill directory"):
        install(dist, tmp_path / "home")


@pytest.mark.parametrize(
    "relative", ["extra.sh", "plugins/magi-core/adapters/evil.sh", "skills/extra/SKILL.md"]
)
def test_unlisted_release_file_is_rejected(repo: Path, tmp_path: Path, relative: str) -> None:
    dist = make_dist(repo, tmp_path)
    extra = dist / relative
    extra.parent.mkdir(parents=True, exist_ok=True)
    extra.write_text("untrusted payload\n", encoding="utf-8")

    assert verify_checksums(dist) == (f"unlisted release file: {relative}",)
    with pytest.raises(InstallError, match="unlisted release file"):
        install(dist, tmp_path / "home")


@pytest.mark.parametrize(
    "field,value,expected",
    [
        ("plugin_path", "../outside", "unsafe plugin path"),
        ("id", "../escape", "unsafe artifact id"),
        ("skills", ["../escape"], "unsafe skill name"),
        ("skills", [7], "unsafe skill name"),
    ],
)
def test_install_rejects_traversal(
    repo: Path, tmp_path: Path, field: str, value: object, expected: str
) -> None:
    dist = make_dist(repo, tmp_path)
    adapter_path = dist / "adapters" / "install-map.json"
    adapter = json.loads(adapter_path.read_text())
    adapter["artifacts"][0][field] = value
    adapter_path.write_text(json.dumps(adapter), encoding="utf-8")
    refresh_checksums(dist)
    with pytest.raises(InstallError, match=expected):
        install(dist, tmp_path / "home")


@pytest.mark.parametrize(
    "relative,target_is_directory",
    [
        ("evil-link", True),
        ("plugins/magi-core/evil-link", True),
        ("plugins/magi-core/skills/artifact-promotion/evil-link", True),
        ("plugins/magi-core/evil-file", False),
    ],
)
def test_symlink_release_entries_rejected(
    repo: Path, tmp_path: Path, relative: str, target_is_directory: bool
) -> None:
    dist = make_dist(repo, tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    payload = outside / ("payload.txt" if target_is_directory else "payload.bin")
    payload.write_text("untrusted payload\n", encoding="utf-8")

    link = dist / relative
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(
        payload if not target_is_directory else outside, target_is_directory=target_is_directory
    )

    assert verify_checksums(dist) == (f"unsafe release entry: {relative}",)
    with pytest.raises(InstallError, match="unsafe release entry"):
        install(dist, tmp_path / "home")


def test_symlinked_checksums_file_rejected(repo: Path, tmp_path: Path) -> None:
    dist = make_dist(repo, tmp_path)
    external = tmp_path / "external-checksums.txt"
    external.write_text((dist / "checksums.txt").read_text(), encoding="utf-8")
    (dist / "checksums.txt").unlink()
    (dist / "checksums.txt").symlink_to(external)
    assert verify_checksums(dist) == ("unsafe release entry: checksums.txt",)


def test_normalized_checksum_paths_are_not_flagged(repo: Path, tmp_path: Path) -> None:
    dist = make_dist(repo, tmp_path)
    checksums = dist / "checksums.txt"
    lines = []
    for line in checksums.read_text().splitlines():
        digest, relative = line.split("  ", 1)
        lines.append(f"{digest}  ./{relative}")
    checksums.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert verify_checksums(dist) == ()


@pytest.mark.parametrize("target", ["same", "nested"])
def test_install_rejects_overlapping_target(repo: Path, tmp_path: Path, target: str) -> None:
    dist = make_dist(repo, tmp_path)
    destination = dist if target == "same" else dist / "nested"
    with pytest.raises(InstallError, match="target overlaps"):
        install(dist, destination)


def test_safe_relative_resolves_intermediate_symlink(tmp_path: Path) -> None:
    from magi_artifacts.install import _safe_relative

    root = tmp_path / "dist"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (root / "link").symlink_to(outside, target_is_directory=True)
    with pytest.raises(InstallError, match="escapes the release tree"):
        _safe_relative(root, "link/payload.txt", "plugin path")


def test_special_file_is_rejected(repo: Path, tmp_path: Path) -> None:
    import os

    dist = make_dist(repo, tmp_path)
    pipe = dist / "plugins" / "magi-core" / "pipe"
    os.mkfifo(pipe)

    assert verify_checksums(dist) == ("unsafe release entry: plugins/magi-core/pipe",)
    with pytest.raises(InstallError, match="unsafe release entry"):
        install(dist, tmp_path / "home")


def test_copy_error_is_wrapped(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import shutil

    import magi_artifacts.install as installer

    dist = make_dist(repo, tmp_path)

    def fail(*args, **kwargs):
        raise shutil.Error("simulated copy failure")

    monkeypatch.setattr(installer.shutil, "copytree", fail)
    with pytest.raises(InstallError, match="copy failed"):
        install(dist, tmp_path / "home")


def test_skill_copy_error_is_wrapped(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import shutil

    import magi_artifacts.install as installer

    dist = make_dist(repo, tmp_path)
    real_copytree = installer.shutil.copytree

    def fail_only_skill_copy(*args, **kwargs):
        dst = args[1] if len(args) > 1 else kwargs.get("dst")
        if (
            dst is not None
            and str(dst).endswith("/skills/artifact-promotion")
            and "/plugins/" not in str(dst)
        ):
            raise shutil.Error("simulated skill copy failure")
        return real_copytree(*args, **kwargs)

    monkeypatch.setattr(installer.shutil, "copytree", fail_only_skill_copy)
    with pytest.raises(InstallError, match="copy failed"):
        install(dist, tmp_path / "home")


def test_install_refuses_to_overwrite_conflicting_file(repo: Path, tmp_path: Path) -> None:
    dist = make_dist(repo, tmp_path)
    target = tmp_path / "home"
    canonical = target / "plugins" / "magi-core" / "plugin.json"
    canonical.parent.mkdir(parents=True)
    canonical.write_text("hand-maintained canonical source\n", encoding="utf-8")

    with pytest.raises(InstallError, match="destination conflict"):
        install(dist, target)

    assert canonical.read_text() == "hand-maintained canonical source\n"
    assert not (target / ".magi-artifacts-installed.json").exists()
    assert not (target / "skills" / "artifact-promotion").exists()


def test_install_refuses_directory_where_file_is_expected(repo: Path, tmp_path: Path) -> None:
    dist = make_dist(repo, tmp_path)
    target = tmp_path / "home"
    blocker = target / "plugins" / "magi-core" / "plugin.json"
    blocker.mkdir(parents=True)

    with pytest.raises(InstallError, match="destination conflict"):
        install(dist, target)


@pytest.mark.parametrize(
    "relative",
    ["plugins", "plugins/magi-core", "skills", "skills/artifact-promotion"],
)
def test_symlinked_parent_directory_is_rejected(repo: Path, tmp_path: Path, relative: str) -> None:
    dist = make_dist(repo, tmp_path)
    target = tmp_path / "home"
    outside = tmp_path / "outside"
    outside.mkdir()

    link = target / relative
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(outside, target_is_directory=True)

    with pytest.raises(InstallError, match="destination parent is a symlink"):
        install(dist, target)

    assert not list(outside.iterdir())
    assert not (target / ".magi-artifacts-installed.json").exists()


def test_skill_conflict_prevents_any_copy(repo: Path, tmp_path: Path) -> None:
    dist = make_dist(repo, tmp_path)
    target = tmp_path / "home"
    blocker = target / "skills" / "artifact-promotion" / "SKILL.md"
    blocker.parent.mkdir(parents=True)
    blocker.write_text("locally authored skill\n", encoding="utf-8")

    with pytest.raises(InstallError, match="destination conflict"):
        install(dist, target)

    assert not (target / "plugins" / "magi-core" / "plugin.json").exists()
    assert blocker.read_text() == "locally authored skill\n"


def test_install_refuses_symlinked_destination(repo: Path, tmp_path: Path) -> None:
    dist = make_dist(repo, tmp_path)
    target = tmp_path / "home"
    outside = tmp_path / "outside.txt"
    outside.write_text("attacker content\n", encoding="utf-8")
    blocker = target / "plugins" / "magi-core" / "plugin.json"
    blocker.parent.mkdir(parents=True)
    blocker.symlink_to(outside)

    with pytest.raises(InstallError, match="destination conflict"):
        install(dist, target)
