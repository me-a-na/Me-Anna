#!/usr/bin/env python3
"""Create a restart handoff ticket for an external gateway supervisor.

This script does NOT restart the gateway itself.
It writes a lifecycle request file that an external runner can process.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import uuid
from datetime import datetime, timezone
from typing import Any


DEFAULT_WORKSPACE = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create gateway restart handoff request")
    parser.add_argument("--workspace", default=str(DEFAULT_WORKSPACE), help="Workspace root")
    parser.add_argument("--profile", default="fastlane", help="OpenClaw profile name")
    parser.add_argument("--port", type=int, default=18790, help="Gateway port")
    parser.add_argument(
        "--bind",
        default="loopback",
        choices=["loopback", "lan", "tailnet", "auto", "custom"],
        help="Gateway bind mode",
    )
    parser.add_argument("--reason", default="runtime config reload", help="Why restart is requested")
    parser.add_argument(
        "--resume-command",
        default="",
        help="Optional shell command run by supervisor after health is restored",
    )
    parser.add_argument(
        "--request-path",
        default="",
        help="Optional absolute request path override",
    )
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Replace existing pending request instead of failing",
    )
    return parser.parse_args()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def lifecycle_paths(workspace: pathlib.Path, request_override: str) -> tuple[pathlib.Path, pathlib.Path]:
    lifecycle_dir = workspace / "brain" / "_state" / "lifecycle"
    lifecycle_dir.mkdir(parents=True, exist_ok=True)
    request_path = pathlib.Path(request_override) if request_override else lifecycle_dir / "gateway-restart-request.json"
    checkpoint_path = lifecycle_dir / "sqlite-rollout-checkpoint.json"
    return request_path, checkpoint_path


def load_checkpoint(path: pathlib.Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace)
    if not workspace.exists():
        print(json.dumps({"status": "ERROR", "error": f"workspace missing: {workspace}"}, ensure_ascii=True))
        return 2

    request_path, checkpoint_path = lifecycle_paths(workspace, args.request_path)
    if request_path.exists() and not args.replace:
        print(
            json.dumps(
                {
                    "status": "ERROR",
                    "error": "restart request already exists",
                    "requestPath": str(request_path),
                    "hint": "re-run with --replace to overwrite",
                },
                ensure_ascii=True,
            )
        )
        return 1

    checkpoint = load_checkpoint(checkpoint_path)
    request_id = f"gw-restart-{uuid.uuid4()}"
    payload: dict[str, Any] = {
        "version": 1,
        "requestId": request_id,
        "requestedAt": now_iso(),
        "source": "agent-handoff",
        "workspace": str(workspace),
        "profile": args.profile,
        "port": int(args.port),
        "bind": args.bind,
        "reason": args.reason,
        "resumeCommand": args.resume_command,
        "checkpoint": {
            "stage": checkpoint.get("stage", ""),
            "step": checkpoint.get("step", ""),
            "status": checkpoint.get("status", ""),
            "path": str(checkpoint_path),
        },
    }

    request_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "status": "REQUESTED",
                "requestId": request_id,
                "requestPath": str(request_path),
                "checkpointPath": str(checkpoint_path),
                "profile": args.profile,
                "port": int(args.port),
                "bind": args.bind,
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
