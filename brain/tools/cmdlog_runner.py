#!/usr/bin/env python3
import argparse
import datetime as dt
import subprocess
import sys
from pathlib import Path


def now_stamp() -> str:
    return dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")


def quote_part(part: str) -> str:
    if any(ch.isspace() for ch in part) or '"' in part:
        return '"' + part.replace('"', '\\"') + '"'
    return part


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run a command and append timestamped entry to a command log."
    )
    parser.add_argument("--log-path", default=r"C:\OpenClaw Brain FastLane\workspace\commands log")
    parser.add_argument(
        "command",
        nargs=argparse.REMAINDER,
        help="Command tokens. Use -- before command, e.g. cmdlog_runner.py -- python --version",
    )
    args = parser.parse_args()

    command_parts = list(args.command)
    if command_parts and command_parts[0] == "--":
        command_parts = command_parts[1:]

    if not command_parts:
        parser.error("No command provided. Example: cmdlog_runner.py -- python --version")

    command_display = " ".join(quote_part(p) for p in command_parts)

    log_path = Path(args.log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    start = now_stamp()
    with log_path.open("a", encoding="utf-8") as f:
        f.write(f"[{start}] {command_display}\n")

    completed = subprocess.run(command_parts)

    end = now_stamp()
    with log_path.open("a", encoding="utf-8") as f:
        f.write(f"[{end}] EXIT {completed.returncode}\n")

    return int(completed.returncode)


if __name__ == "__main__":
    raise SystemExit(main())
