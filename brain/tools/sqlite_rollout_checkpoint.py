#!/usr/bin/env python3
"""Read/update SQLite rollout checkpoint state for restart-safe continuation."""

from __future__ import annotations

import argparse
import json
import pathlib
from datetime import datetime, timezone
from typing import Any


DEFAULT_WORKSPACE = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def checkpoint_path(workspace: pathlib.Path) -> pathlib.Path:
    path = workspace / "brain" / "_state" / "lifecycle" / "sqlite-rollout-checkpoint.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def load(path: pathlib.Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            return raw
    except Exception:
        pass
    return {}


def save(path: pathlib.Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="SQLite rollout checkpoint helper")
    parser.add_argument("--workspace", default=str(DEFAULT_WORKSPACE), help="Workspace root")
    parser.add_argument(
        "--action",
        default="show",
        choices=["show", "set", "clear"],
        help="Operation",
    )
    parser.add_argument("--stage", default="", help="Stage label (S0/S1/S2/S3/S4)")
    parser.add_argument("--step", default="", help="Step label")
    parser.add_argument(
        "--status",
        default="",
        choices=["", "planned", "running", "waiting_restart", "pass", "fail"],
        help="Checkpoint status",
    )
    parser.add_argument("--desired-percent", type=int, default=-1, help="Canary percent target")
    parser.add_argument("--note", default="", help="Optional note")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace)
    if not workspace.exists():
        print(json.dumps({"status": "ERROR", "error": f"workspace missing: {workspace}"}, ensure_ascii=True))
        return 2

    path = checkpoint_path(workspace)

    if args.action == "clear":
        if path.exists():
            path.unlink()
        print(json.dumps({"status": "CLEARED", "path": str(path)}, ensure_ascii=True))
        return 0

    data = load(path)
    if args.action == "set":
        updated = {
            "version": 1,
            "updatedAt": now_iso(),
            "stage": args.stage or data.get("stage", ""),
            "step": args.step or data.get("step", ""),
            "status": args.status or data.get("status", ""),
            "desiredPercent": (
                int(args.desired_percent)
                if int(args.desired_percent) >= 0
                else int(data.get("desiredPercent", -1))
            ),
            "note": args.note or data.get("note", ""),
        }
        if "startedAt" not in data:
            updated["startedAt"] = now_iso()
        else:
            updated["startedAt"] = data["startedAt"]
        save(path, updated)
        data = updated

    print(json.dumps({"status": "OK", "path": str(path), "checkpoint": data}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
