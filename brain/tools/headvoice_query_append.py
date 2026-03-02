#!/usr/bin/env python3
"""Append bounded headvoice query rows to inbox.jsonl."""

from __future__ import annotations

import argparse
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Append headvoice_query_v1 to inbox")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--question", required=True)
    parser.add_argument("--max-roundtrip-remaining", type=int, default=2)
    parser.add_argument("--query-id", default="")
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
    }
    append_jsonl(inbox_path, row)

    out = {
        "status": "PASS",
        "queryId": query_id,
        "inboxPath": str(inbox_path),
        "maxRoundtripRemaining": max_remaining,
    }
    print(json.dumps(out, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
