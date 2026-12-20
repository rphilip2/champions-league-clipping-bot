"""Command-line entry point: `midweek-lights <command>`.

Each pipeline stage adds its own sub-command here, so GitHub Actions jobs and local runs
call exactly the same code.
"""

from __future__ import annotations

import argparse
import sys

from midweek_lights import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="midweek-lights", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_subparsers(dest="command")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
