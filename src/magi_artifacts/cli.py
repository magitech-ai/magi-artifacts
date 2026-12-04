"""Command line surface: validate, release, install."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .install import InstallError, install
from .planner import plan_release
from .validate import validate_all
from .writer import write_plan


def cmd_validate(args: argparse.Namespace) -> int:
    errors = validate_all(Path.cwd())
    if errors:
        print("FAIL: artifact validation", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1
    print("PASS: artifact validation")
    return 0


def cmd_release(args: argparse.Namespace) -> int:
    plan = plan_release(Path.cwd())
    count = write_plan(plan, Path(args.out))
    print(f"wrote {count} files to {args.out}")
    return 0


def cmd_install(args: argparse.Namespace) -> int:
    try:
        result = install(Path(args.source), Path(args.target), args.plugin)
    except InstallError as exc:
        print(f"FAIL: install: {exc}", file=sys.stderr)
        return 1
    print(f"installed plugins: {', '.join(result.plugins) or 'none'}")
    print(f"installed skills: {', '.join(result.skills) or 'none'}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="magi-artifacts", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    validate = commands.add_parser(
        "validate", help="Validate schemas, OKF bundles and generated files"
    )
    validate.set_defaults(handler=cmd_validate)

    release = commands.add_parser("release", help="Plan and write a deterministic release tree")
    release.add_argument("--out", default="dist", help="output directory (default: dist)")
    release.set_defaults(handler=cmd_release)

    installer = commands.add_parser(
        "install", help="Install verified artifacts into a target directory"
    )
    installer.add_argument("--from", dest="source", required=True, help="release directory")
    installer.add_argument("--target", required=True, help="target agents-home directory")
    installer.add_argument("--plugin", help="install only this plugin id")
    installer.set_defaults(handler=cmd_install)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
