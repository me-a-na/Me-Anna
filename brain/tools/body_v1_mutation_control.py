#!/usr/bin/env python3
"""Operator controls for Body v1 controlled mutation queue."""

from __future__ import annotations

import argparse
import json
import pathlib
import sqlite3
from datetime import datetime, timezone
from typing import Any


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Manage Body v1 mutation queue")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")

    sub = parser.add_subparsers(dest="command", required=True)

    list_cmd = sub.add_parser("list", help="List mutation queue items")
    list_cmd.add_argument("--status", default="", help="Optional status filter")
    list_cmd.add_argument("--limit", type=int, default=50, help="Max rows to return")

    decide_cmd = sub.add_parser("decide", help="Set manual decision for a queue item")
    decide_cmd.add_argument("--mutation-id", required=True)
    decide_cmd.add_argument("--status", choices=["approved_manual", "rejected"], required=True)
    decide_cmd.add_argument("--note", default="")

    return parser.parse_args()


def db_path_for_workspace(workspace: pathlib.Path) -> pathlib.Path:
    return workspace / "brain" / "_state" / "brain.db"


def ensure_mutation_queue_schema(cur: sqlite3.Cursor) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS mutation_queue (
            mutation_id TEXT PRIMARY KEY,
            run_id TEXT,
            plan_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            status TEXT NOT NULL,
            risk_level TEXT NOT NULL,
            mutation_class TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            evidence_ids_json TEXT NOT NULL,
            evidence_refs_json TEXT NOT NULL,
            rollback_handle TEXT NOT NULL,
            note TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL
        );
        """
    )
    cur.execute("CREATE INDEX IF NOT EXISTS idx_mutation_queue_status_created ON mutation_queue(status, created_at);")


def parse_json(raw: Any, default: Any) -> Any:
    text = str(raw or "").strip()
    if not text:
        return default
    try:
        return json.loads(text)
    except Exception:
        return default


def list_mutations(db_path: pathlib.Path, status: str, limit: int) -> dict[str, Any]:
    with sqlite3.connect(str(db_path), timeout=10) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        ensure_mutation_queue_schema(cur)

        limit_val = max(1, min(500, int(limit)))
        status_filter = str(status or "").strip().lower()
        if status_filter:
            cur.execute(
                """
                SELECT mutation_id, run_id, plan_id, created_at, status, risk_level, mutation_class,
                       payload_json, evidence_ids_json, evidence_refs_json, rollback_handle, note, updated_at
                FROM mutation_queue
                WHERE status = ?
                ORDER BY created_at DESC
                LIMIT ?;
                """,
                (status_filter, limit_val),
            )
        else:
            cur.execute(
                """
                SELECT mutation_id, run_id, plan_id, created_at, status, risk_level, mutation_class,
                       payload_json, evidence_ids_json, evidence_refs_json, rollback_handle, note, updated_at
                FROM mutation_queue
                ORDER BY created_at DESC
                LIMIT ?;
                """,
                (limit_val,),
            )
        rows = cur.fetchall() or []

    items: list[dict[str, Any]] = []
    for row in rows:
        entry = dict(row)
        entry["payload_json"] = parse_json(entry.get("payload_json"), {})
        entry["evidence_ids_json"] = parse_json(entry.get("evidence_ids_json"), [])
        entry["evidence_refs_json"] = parse_json(entry.get("evidence_refs_json"), [])
        items.append(entry)

    return {
        "status": "PASS",
        "command": "list",
        "dbPath": str(db_path),
        "count": len(items),
        "items": items,
    }


def decide_mutation(db_path: pathlib.Path, mutation_id: str, next_status: str, note: str) -> dict[str, Any]:
    m_id = str(mutation_id or "").strip()
    if not m_id:
        return {"status": "ERROR", "error": "mutation-id is required"}

    allowed = {"approved_manual", "rejected"}
    status_value = str(next_status or "").strip().lower()
    if status_value not in allowed:
        return {"status": "ERROR", "error": f"invalid status: {next_status}"}

    with sqlite3.connect(str(db_path), timeout=10) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        ensure_mutation_queue_schema(cur)
        cur.execute(
            "SELECT mutation_id, status, risk_level, mutation_class, rollback_handle, plan_id FROM mutation_queue WHERE mutation_id = ? LIMIT 1;",
            (m_id,),
        )
        existing = cur.fetchone()
        if not existing:
            return {"status": "ERROR", "error": f"mutation not found: {m_id}", "dbPath": str(db_path)}

        now_iso = to_iso(now_utc())
        cur.execute(
            "UPDATE mutation_queue SET status = ?, note = ?, updated_at = ? WHERE mutation_id = ?;",
            (status_value, str(note or "").strip(), now_iso, m_id),
        )

        cur.execute(
            "SELECT mutation_id, status, risk_level, mutation_class, rollback_handle, plan_id, note, updated_at FROM mutation_queue WHERE mutation_id = ? LIMIT 1;",
            (m_id,),
        )
        updated = cur.fetchone()

    return {
        "status": "PASS",
        "command": "decide",
        "dbPath": str(db_path),
        "mutation": dict(updated) if updated else {},
    }


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace)
    if not workspace.exists():
        print(json.dumps({"status": "ERROR", "error": f"workspace missing: {workspace}"}, ensure_ascii=True))
        return 2

    db_path = db_path_for_workspace(workspace)
    if not db_path.exists():
        print(json.dumps({"status": "ERROR", "error": f"db missing: {db_path}"}, ensure_ascii=True))
        return 2

    if args.command == "list":
        payload = list_mutations(db_path, status=args.status, limit=args.limit)
    elif args.command == "decide":
        payload = decide_mutation(db_path, mutation_id=args.mutation_id, next_status=args.status, note=args.note)
    else:
        payload = {"status": "ERROR", "error": f"unsupported command: {args.command}"}

    print(json.dumps(payload, ensure_ascii=True))
    return 0 if payload.get("status") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
