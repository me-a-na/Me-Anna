#!/usr/bin/env python3
"""Append bounded headvoice query rows to inbox.jsonl."""

from __future__ import annotations

import argparse
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path


MODE_PLAN = "PLAN"
MODE_EXECUTE = "EXECUTE"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def append_jsonl(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def normalize_mode(value: str) -> str:
    raw = str(value or "").strip().upper()
    if raw == MODE_EXECUTE:
        return MODE_EXECUTE
    return MODE_PLAN


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Append headvoice_query_v1 to inbox")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--question", required=True)
    parser.add_argument("--max-roundtrip-remaining", type=int, default=2)
    parser.add_argument("--query-id", default="")
    parser.add_argument("--surface", default="main")
    parser.add_argument("--thread-id", default="internal_voice")
    parser.add_argument("--requested-mode", default=MODE_PLAN)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace)
    inbox_path = workspace / "brain" / "_state" / "body" / "headvoice" / "inbox.jsonl"

    question = str(args.question or "").strip()
    if not question:
        print(json.dumps({"status": "FAIL", "error": "question is empty"}, ensure_ascii=True))
        return 2

    max_remaining = max(0, min(32, int(args.max_roundtrip_remaining)))
    query_id = str(args.query_id or "").strip() or f"hq_{uuid.uuid4().hex[:10]}"

    row = {
        "kind": "headvoice_query_v1",
        "id": query_id,
        "created_at": now_iso(),
        "question": question,
        "max_roundtrip_remaining": max_remaining,
        "surface": str(args.surface or "main").strip().lower() or "main",
        "thread_id": str(args.thread_id or "internal_voice").strip() or "internal_voice",
        "requested_mode": normalize_mode(str(args.requested_mode or MODE_PLAN)),
    }
    append_jsonl(inbox_path, row)

    out = {
        "status": "PASS",
        "queryId": query_id,
        "inboxPath": str(inbox_path),
        "maxRoundtripRemaining": max_remaining,
        "requestedMode": row["requested_mode"],
        "surface": row["surface"],
        "threadId": row["thread_id"],
    }
    print(json.dumps(out, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
