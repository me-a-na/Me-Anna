#!/usr/bin/env python3
"""Immediate main->backvoice advice request with urgent-now routing.

Flow:
1) append headvoice_query_v1 (priority=now)
2) run headvoice_direct_router once for immediate dispatch
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Headvoice direct query")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--profile", default="fastlane")
    parser.add_argument("--session-id", default="dreamer-headvoice")
    parser.add_argument("--question", required=True)
    parser.add_argument("--max-roundtrip-remaining", type=int, default=2)
    parser.add_argument("--router-timeout", type=int, default=260)
    parser.add_argument("--source", default="headvoice-direct-query")
    return parser.parse_args()


def parse_json_output(raw: str) -> dict[str, Any] | None:
    text = str(raw or "").strip()
    if not text:
        return None
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    for candidate in [text, *reversed(lines)]:
        if not candidate.startswith("{"):
            continue
        try:
            parsed = json.loads(candidate)
        except Exception:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def run_cmd(command: list[str], *, cwd: Path, timeout: int) -> dict[str, Any]:
    try:
        completed = subprocess.run(
            command,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=max(1, int(timeout)),
            check=False,
        )
        return {
            "ok": completed.returncode == 0,
            "code": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
        }
    except subprocess.TimeoutExpired as err:
        return {"ok": False, "code": -1, "stdout": str(err.stdout or ""), "stderr": f"timeout: {err}"}
    except Exception as err:
        return {"ok": False, "code": -2, "stdout": "", "stderr": str(err)}


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()

    append_script = workspace / "brain" / "tools" / "headvoice_query_append.py"
    router_script = workspace / "brain" / "tools" / "headvoice_direct_router.py"

    append_cmd = [
        sys.executable,
        str(append_script),
        "--workspace",
        str(workspace),
        "--question",
        str(args.question),
        "--max-roundtrip-remaining",
        str(max(1, int(args.max_roundtrip_remaining))),
        "--requested-mode",
        "PLAN",
        "--priority",
        "now",
    ]
    append_run = run_cmd(append_cmd, cwd=workspace, timeout=45)
    append_json = parse_json_output(append_run.get("stdout", "")) if append_run.get("ok") else None
    if not append_json or str(append_json.get("status") or "") != "PASS":
        out = {
            "status": "FAIL",
            "stage": "append_query",
            "error": (append_run.get("stderr") or append_run.get("stdout") or "append failed")[:700],
        }
        print(json.dumps(out, ensure_ascii=True))
        return 2

    router_cmd = [
        sys.executable,
        str(router_script),
        "--workspace",
        str(workspace),
        "--profile",
        str(args.profile),
        "--session-id",
        str(args.session_id),
        "--source",
        str(args.source),
    ]
    router_run = run_cmd(router_cmd, cwd=workspace, timeout=max(60, int(args.router_timeout)))
    router_json = parse_json_output(router_run.get("stdout", "")) if router_run.get("ok") else None
    if not router_json:
        out = {
            "status": "RETRY",
            "stage": "router",
            "queryId": str(append_json.get("queryId") or ""),
            "queued": True,
            "error": (router_run.get("stderr") or router_run.get("stdout") or "router failed")[:700],
        }
        print(json.dumps(out, ensure_ascii=True))
        return 0

    out = {
        "status": str(router_json.get("status") or "PASS"),
        "queryId": str(append_json.get("queryId") or ""),
        "router": router_json,
    }
    print(json.dumps(out, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
