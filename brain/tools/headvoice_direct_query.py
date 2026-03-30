#!/usr/bin/env python3
"""Immediate main->backvoice advice request with urgent-now routing.

Flow:
1) append headvoice_query_v1 (priority=now)
2) run headvoice_direct_router once for immediate dispatch
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Headvoice direct query")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument(
        "--profile",
        default="fastlane",
        help="Deprecated alias for --main-profile (kept for compatibility).",
    )
    parser.add_argument(
        "--main-profile",
        default="",
        help="Main/router profile used for query append + tick context.",
    )
    parser.add_argument(
        "--backvoice-profile",
        default="fastlane-backvoice",
        help="Backvoice profile used for advisory direct send.",
    )
    parser.add_argument("--main-agent", default="main", help="Main agent id (authority lane).")
    parser.add_argument("--backvoice-agent", default="backvoice", help="Backvoice agent id (read-only advisory lane).")
    parser.add_argument(
        "--policy-path",
        default="",
        help="Optional explicit deny-first policy path passed to router.",
    )
    parser.add_argument(
        "--allow-auth-profile-match",
        action="store_true",
        help="Unsafe/testing override: allow identical main/backvoice profiles.",
    )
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


def windows_no_window_kwargs() -> dict[str, Any]:
    if os.name != "nt":
        return {}

    out: dict[str, Any] = {}

    create_no_window = int(getattr(subprocess, "CREATE_NO_WINDOW", 0) or 0)
    if create_no_window:
        out["creationflags"] = create_no_window

    startupinfo_cls = getattr(subprocess, "STARTUPINFO", None)
    startf_use_showwindow = int(getattr(subprocess, "STARTF_USESHOWWINDOW", 0) or 0)
    if startupinfo_cls and startf_use_showwindow:
        startupinfo = startupinfo_cls()
        startupinfo.dwFlags |= startf_use_showwindow
        startupinfo.wShowWindow = 0
        out["startupinfo"] = startupinfo

    return out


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
            **windows_no_window_kwargs(),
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

    main_profile = str(args.main_profile or "").strip() or str(args.profile or "").strip() or "fastlane"
    backvoice_profile = str(args.backvoice_profile or "").strip() or "fastlane-backvoice"
    main_agent = str(args.main_agent or "").strip() or "main"
    backvoice_agent = str(args.backvoice_agent or "").strip() or "backvoice"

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
        "--main-profile",
        str(main_profile),
        "--backvoice-profile",
        str(backvoice_profile),
        "--main-agent",
        str(main_agent),
        "--backvoice-agent",
        str(backvoice_agent),
        "--session-id",
        str(args.session_id),
        "--preferred-query-id",
        str(append_json.get("queryId") or ""),
        "--source",
        str(args.source),
    ]
    if str(args.policy_path or "").strip():
        router_cmd.extend(["--policy-path", str(args.policy_path)])
    if bool(args.allow_auth_profile_match):
        router_cmd.append("--allow-auth-profile-match")

    router_run = run_cmd(router_cmd, cwd=workspace, timeout=max(60, int(args.router_timeout)))
    router_json = parse_json_output(router_run.get("stdout", "")) if router_run.get("ok") else None
    if not router_json:
        out = {
            "status": "RETRY",
            "stage": "router",
            "queryId": str(append_json.get("queryId") or ""),
            "queued": True,
            "error": (router_run.get("stderr") or router_run.get("stdout") or "router failed")[:700],
            "mainProfile": main_profile,
            "backvoiceProfile": backvoice_profile,
            "mainAgent": main_agent,
            "backvoiceAgent": backvoice_agent,
        }
        print(json.dumps(out, ensure_ascii=True))
        return 0

    out = {
        "status": str(router_json.get("status") or "PASS"),
        "queryId": str(append_json.get("queryId") or ""),
        "mainProfile": main_profile,
        "backvoiceProfile": backvoice_profile,
        "mainAgent": main_agent,
        "backvoiceAgent": backvoice_agent,
        "router": router_json,
    }
    print(json.dumps(out, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
