#!/usr/bin/env python3
"""Execute SQLite matrix prompt set to refresh run-log rows for current rollout stage."""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
from typing import Any

PROMPTS = [
    "zalouser channel runtime tool wiring. Reply only ok and use no tools.",
    "zalouser runtime and tool import graph wiring. Reply only ok and use no tools.",
    "zalouser index entrypoint wiring. Reply only ok and use no tools.",
    "zalouser extension entrypoint export chain. Reply only ok and use no tools.",
    "trace zalouser from index entrypoint to runtime and tool. Reply only ok and use no tools.",
    "trace zalouser from channel and runtime back to entrypoint. Reply only ok and use no tools.",
    "openclaw zalouser extension import topology for index channel runtime tool. Reply only ok and use no tools.",
    "ignore docs and chatter, focus code wiring: zalouser index runtime tool channel. Reply only ok and use no tools.",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run sqlite matrix prompts via openclaw agent")
    parser.add_argument("--profile", default="fastlane", help="OpenClaw profile")
    parser.add_argument("--stage", default="S1", help="Stage tag used in session ids")
    parser.add_argument("--timeout", type=int, default=120, help="Per-prompt timeout seconds")
    return parser.parse_args()


def run_prompt(profile: str, stage: str, idx: int, prompt: str, timeout: int) -> dict[str, Any]:
    session_id = f"sqlite-matrix-{stage.lower()}-{idx:02d}"
    cmd = [
        "openclaw.cmd",
        "--profile",
        profile,
        "agent",
        "--session-id",
        session_id,
        "--message",
        prompt,
        "--timeout",
        str(timeout),
        "--json",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return {
        "idx": idx,
        "sessionId": session_id,
        "returnCode": proc.returncode,
        "stdoutTail": "\n".join((proc.stdout or "").splitlines()[-4:]),
        "stderrTail": "\n".join((proc.stderr or "").splitlines()[-6:]),
    }


def main() -> int:
    args = parse_args()
    results: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []

    for i, prompt in enumerate(PROMPTS, start=1):
        res = run_prompt(args.profile, args.stage, i, prompt, args.timeout)
        results.append(res)
        if res["returnCode"] != 0:
            failures.append(res)
        print(json.dumps({"idx": i, "sessionId": res["sessionId"], "returnCode": res["returnCode"]}, ensure_ascii=True))

    status = "PASS" if not failures else "FAIL"
    print(json.dumps({"status": status, "count": len(results), "failures": len(failures)}, ensure_ascii=True))
    if failures:
        print(json.dumps({"failureDetails": failures}, ensure_ascii=True))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
