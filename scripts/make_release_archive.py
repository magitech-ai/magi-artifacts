#!/usr/bin/env python3
"""Build a deterministic ZIP of the committed generated release tree.

Consumer: the release procedure in docs/RELEASING.md. Probe:
tests/test_release_archive.py asserts byte-identical output from two runs.
"""

from __future__ import annotations

import sys
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXED_TIMESTAMP = (1980, 1, 1, 0, 0, 0)


def make_archive(generated: Path, out: Path) -> int:
    files = sorted(path for path in generated.rglob("*") if path.is_file())
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            info = zipfile.ZipInfo(
                path.relative_to(generated).as_posix(), date_time=FIXED_TIMESTAMP
            )
            info.create_system = 3
            info.external_attr = 0o644 << 16
            archive.writestr(info, path.read_bytes())
    return len(files)


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: make_release_archive.py VERSION OUT.zip", file=sys.stderr)
        return 2
    version = sys.argv[1]
    if not version.startswith("v"):
        print("version must start with 'v'", file=sys.stderr)
        return 2
    project_version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    if version[1:] != project_version:
        print(f"version {version} does not match pyproject {project_version}", file=sys.stderr)
        return 2
    count = make_archive(ROOT / "generated", Path(sys.argv[2]))
    print(f"wrote {count} files to {sys.argv[2]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
