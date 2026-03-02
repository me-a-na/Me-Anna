#!/usr/bin/env python3
"""Append headvoice mailbox rows to inbox.jsonl.

Originally this tool only appended headvoice_query_v1.

Headvoice M2 extends the mailbox with:
- headvoice_preflight_v1 (request)
- headvoice_interrupt_v1 (request)
- headvoice_task_complete_v1 (request)

This helper stays intentionally simple: it does no validation beyond basic
required fields; headvoice_mailbox_tick.py is the schema gate.
"""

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


def normalize_tags(raw: str) -> list[str]:
    parts = [part.strip() for part in str(raw or "").split(",")]
    out: list[str] = []
    seen: set[str] = set()
    for p in parts:
        if not p:
            continue
        if p in seen:
            continue
        seen.add(p)
        out.append(p)
    return out


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Append headvoice inbox row")
    p.add_argument("--workspace", default=r"C:\\OpenClaw Brain FastLane\\workspace")
    p.add_argument(
        "--kind",
        default="query",
        choices=["query", "preflight", "interrupt", "task_complete"],
        help="Inbox message kind to append",
    )

    # Query
    p.add_argument("--question", default="")
    p.add_argument("--max-roundtrip-remaining", type=int, default=2)
    p.add_argument("--query-id", default="")

    # Preflight
    p.add_argument("--summary", default="")
    p.add_argument("--action-tags", default="")
    p.add_argument("--urgency", default="normal", choices=["normal", "urgent_now", "emergency_override"])
    p.add_argument("--ttl-seconds", type=int, default=900)
    p.add_argument("--max-uses", type=int, default=1)
    p.add_argument("--task-id", default="")
    p.add_argument("--request-id", default="")

    # Interrupt
    p.add_argument("--urgent-task-id", default="")
    p.add_argument("--resume-after-task-id", default="")
    p.add_argument("--interrupt-kind", default="pause", choices=["pause", "cancel"])
    p.add_argument("--reason", default="")
    p.add_argument("--interrupt-id", default="")

    # Task complete
    p.add_argument("--status", default="done", choices=["done", "cancelled"])
    p.add_argument("--event-id", default="")

    return p.parse_args()


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace)
    inbox_path = workspace / "brain" / "_state" / "body" / "headvoice" / "inbox.jsonl"

    kind = str(args.kind or "query").strip()
    created_at = now_iso()

    if kind == "query":
        question = str(args.question or "").strip()
        if not question:
            print(json.dumps({"status": "FAIL", "error": "question is empty"}, ensure_ascii=True))
            return 2

        max_remaining = max(0, min(32, int(args.max_roundtrip_remaining)))
        query_id = str(args.query_id or "").strip() or f"hq_{uuid.uuid4().hex[:10]}"

        row: dict[str, Any] = {
            "kind": "headvoice_query_v1",
            "id": query_id,
            "created_at": created_at,
            "question": question,
            "max_roundtrip_remaining": max_remaining,
        }
        append_jsonl(inbox_path, row)
        print(
            json.dumps(
                {
                    "status": "PASS",
                    "kind": row["kind"],
                    "id": query_id,
                    "inboxPath": str(inbox_path),
                    "maxRoundtripRemaining": max_remaining,
                },
                ensure_ascii=True,
            )
        )
        return 0

    if kind == "preflight":
        summary = str(args.summary or "").strip()
        tags = normalize_tags(args.action_tags)
        if not summary:
            print(json.dumps({"status": "FAIL", "error": "summary is empty"}, ensure_ascii=True))
            return 2
        if not tags:
            print(json.dumps({"status": "FAIL", "error": "action-tags is empty"}, ensure_ascii=True))
            return 2

        req_id = str(args.request_id or "").strip() or f"hp_{uuid.uuid4().hex[:10]}"
        row = {
            "kind": "headvoice_preflight_v1",
            "id": req_id,
            "created_at": created_at,
            "action_tags": tags,
            "summary": summary,
            "urgency": str(args.urgency or "normal"),
            "ttl_seconds": max(60, min(3600, int(args.ttl_seconds))),
            "max_uses": max(1, min(10, int(args.max_uses))),
            "task_id": str(args.task_id or "").strip(),
        }
        append_jsonl(inbox_path, row)
        print(json.dumps({"status": "PASS", "kind": row["kind"], "id": req_id, "inboxPath": str(inbox_path)}, ensure_ascii=True))
        return 0

    if kind == "interrupt":
        urgent_task_id = str(args.urgent_task_id or "").strip()
        if not urgent_task_id:
            print(json.dumps({"status": "FAIL", "error": "urgent-task-id is empty"}, ensure_ascii=True))
            return 2

        interrupt_id = str(args.interrupt_id or "").strip() or f"hi_{uuid.uuid4().hex[:10]}"
        row = {
            "kind": "headvoice_interrupt_v1",
            "id": interrupt_id,
            "created_at": created_at,
            "urgent_task_id": urgent_task_id,
            "resume_after_task_id": str(args.resume_after_task_id or "").strip() or urgent_task_id,
            "interrupt_kind": str(args.interrupt_kind or "pause"),
            "reason": str(args.reason or "").strip(),
        }
        append_jsonl(inbox_path, row)
        print(json.dumps({"status": "PASS", "kind": row["kind"], "id": interrupt_id, "inboxPath": str(inbox_path)}, ensure_ascii=True))
        return 0

    if kind == "task_complete":
        task_id = str(args.task_id or "").strip()
        if not task_id:
            print(json.dumps({"status": "FAIL", "error": "task-id is empty"}, ensure_ascii=True))
            return 2

        event_id = str(args.event_id or "").strip() or f"htc_{uuid.uuid4().hex[:10]}"
        row = {
            "kind": "headvoice_task_complete_v1",
            "id": event_id,
            "created_at": created_at,
            "task_id": task_id,
            "status": str(args.status or "done"),
        }
        append_jsonl(inbox_path, row)
        print(json.dumps({"status": "PASS", "kind": row["kind"], "id": event_id, "inboxPath": str(inbox_path)}, ensure_ascii=True))
        return 0

    print(json.dumps({"status": "FAIL", "error": f"unknown kind: {kind}"}, ensure_ascii=True))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
