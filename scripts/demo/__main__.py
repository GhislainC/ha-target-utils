"""Command line of the demo instance: `uv run python -m scripts.demo --help`."""

import argparse
import asyncio
import os
import sys

from . import instance


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.demo",
        description="A throwaway Home Assistant running this integration.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("start", help="install if needed, start, set up")
    start.add_argument("--ha-version", help="instead of the one of uv.lock")
    commands.add_parser("stop", help="stop it")
    commands.add_parser("reset", help="stop it and forget its configuration")
    commands.add_parser("status", help="say whether it runs")
    logs = commands.add_parser("logs", help="show the end of its log")
    logs.add_argument("-n", "--lines", type=int, default=50)
    render = commands.add_parser("render", help="render templates")
    render.add_argument("file", help="file of templates separated by ---, or -")
    call = commands.add_parser("call", help="run an action")
    call.add_argument("action", help="for example light.turn_off")
    call.add_argument("data", nargs="?", default="{}", help="JSON")
    call.add_argument("--response", action="store_true", help="print the answer")
    shots = commands.add_parser("shots", help="take the screenshots")
    shots.add_argument("names", nargs="*", help="all of them by default")
    shots.add_argument("--apply", action="store_true", help="copy them into docs/")
    return parser


def main() -> None:
    args = _parser().parse_args()
    match args.command:
        case "stop":
            instance.stop()
        case "reset":
            instance.reset()
        case "status":
            pid = instance.running_pid()
            print(f"running, process {pid}" if pid else "not running")
        case "logs":
            instance.show_log(args.lines)
        case _:
            if args.command == "start":
                instance.ensure_venv(args.ha_version or instance.locked_version())
            elif not instance.running_pid():
                sys.exit("The demo does not run: `uv run python -m scripts.demo start`")
            # The rest needs the packages of the demo's own environment
            if not instance.in_venv():
                python = str(instance.PYTHON)
                os.chdir(instance.ROOT)
                os.execv(python, [python, "-m", "scripts.demo", *sys.argv[1:]])
            from . import commands

            asyncio.run(commands.run(args))


if __name__ == "__main__":
    main()
