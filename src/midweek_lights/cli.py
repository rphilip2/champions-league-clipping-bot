"""Command-line entry point: `midweek-lights <command>`.

GitHub Actions and local runs call exactly the same commands, so anything that works on a
laptop works in the pipeline.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys

from midweek_lights import __version__
from midweek_lights.config import load_settings


def _settings():
    return load_settings()


def cmd_sample(args) -> int:
    from midweek_lights.video.sample import main as sample_main

    sample_main()
    return 0


def cmd_voice_samples(args) -> int:
    from pathlib import Path

    from midweek_lights.voice.kokoro_tts import write_voice_samples

    paths = write_voice_samples(Path(args.out))
    print(f"wrote {len(paths)} voice samples to {args.out}")
    return 0


def cmd_snapshot(args) -> int:
    from midweek_lights.pipeline import snapshot

    snapshot(_settings(), os.environ["DRIVE_PLANS_FOLDER_ID"])
    return 0


def cmd_render(args) -> int:
    from midweek_lights.pipeline import render_scripts

    return 1 if render_scripts(_settings(), os.environ["DRIVE_PLANS_FOLDER_ID"]) else 0


def cmd_publish(args) -> int:
    from midweek_lights.pipeline import publish_approved

    return 1 if publish_approved(_settings()) else 0


def cmd_report(args) -> int:
    from midweek_lights.pipeline import weekly_report

    weekly_report(_settings(), os.environ["DRIVE_REPORTS_FOLDER_ID"])
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="midweek-lights", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("sample", help="build the sample short locally").set_defaults(func=cmd_sample)
    vs = sub.add_parser("voice-samples", help="one clip per candidate voice")
    vs.add_argument("--out", default="output/voices")
    vs.set_defaults(func=cmd_voice_samples)
    sub.add_parser("snapshot", help="Monday: data snapshot to Drive").set_defaults(
        func=cmd_snapshot
    )
    sub.add_parser("render", help="render Drive scripts to Previews").set_defaults(func=cmd_render)
    sub.add_parser("publish", help="post Approved videos").set_defaults(func=cmd_publish)
    sub.add_parser("report", help="Sunday report to Drive").set_defaults(func=cmd_report)
    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
