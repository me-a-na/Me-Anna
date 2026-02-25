#!/usr/bin/env python3
"""Seed Body v1 read-only plans into future_plans."""

from __future__ import annotations

import argparse
import json
import pathlib
import sqlite3
from datetime import datetime, timezone


SQL_STATEMENTS = (
    "PRAGMA journal_mode=WAL;",
    "PRAGMA synchronous=NORMAL;",
    "CREATE TABLE IF NOT EXISTS future_plans (plan_id TEXT PRIMARY KEY, due_at TEXT NOT NULL, recurrence TEXT NOT NULL DEFAULT 'once', kind TEXT NOT NULL, priority INTEGER NOT NULL DEFAULT 0, payload_json TEXT NOT NULL DEFAULT '{}', status TEXT NOT NULL DEFAULT 'active', cooldown_until TEXT, last_run_at TEXT, last_status TEXT, run_count INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);",
    "CREATE INDEX IF NOT EXISTS idx_future_plans_status_due ON future_plans(status, due_at);",
    "CREATE TABLE IF NOT EXISTS plan_runs (run_id TEXT PRIMARY KEY, plan_id TEXT NOT NULL, started_at TEXT NOT NULL, finished_at TEXT, status TEXT NOT NULL, verifier_status TEXT, summary TEXT, result_json TEXT, evidence_refs_json TEXT, created_at TEXT NOT NULL);",
    "CREATE INDEX IF NOT EXISTS idx_plan_runs_plan_started ON plan_runs(plan_id, started_at);",
    "CREATE TABLE IF NOT EXISTS evidence_refs (ref_id TEXT PRIMARY KEY, run_id TEXT, ref_type TEXT NOT NULL, ref_path TEXT NOT NULL, ref_hash TEXT, observed_at TEXT NOT NULL, metadata_json TEXT);",
    "CREATE INDEX IF NOT EXISTS idx_evidence_refs_run ON evidence_refs(run_id, observed_at);",
    "CREATE TABLE IF NOT EXISTS body_state (state_key TEXT PRIMARY KEY, state_value_json TEXT NOT NULL, updated_at TEXT NOT NULL);",
)


DEFAULT_PLANS = (
    {
        "plan_id": "watch_soak_status",
        "kind": "watch_soak_status",
        "recurrence": "every_30m",
        "priority": 100,
    },
    {
        "plan_id": "check_fallback_rate",
        "kind": "check_fallback_rate",
        "recurrence": "hourly",
        "priority": 95,
    },
    {
        "plan_id": "check_integrity_wal",
        "kind": "check_integrity_wal",
        "recurrence": "every_4h",
        "priority": 90,
    },
    {
        "plan_id": "distill_run_summary",
        "kind": "distill_run_summary",
        "recurrence": "hourly",
        "priority": 80,
    },
    {
        "plan_id": "run_matrix_snapshot",
        "kind": "run_matrix_snapshot",
        "recurrence": "daily",
        "priority": 70,
    },
)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Seed Body v1 plans")
    parser.add_argument(
        "--workspace",
        default=r"C:\OpenClaw Brain FastLane\workspace",
        help="Workspace root containing brain/_state/brain.db",
    )
    parser.add_argument(
        "--db-path",
        default="",
        help="Optional explicit DB path; defaults to <workspace>/brain/_state/brain.db",
    )
    parser.add_argument(
        "--force-reset",
        action="store_true",
        help="Delete and recreate default plans",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace)
    db_path = pathlib.Path(args.db_path) if args.db_path else (workspace / "brain" / "_state" / "brain.db")

    if not workspace.exists():
        print(json.dumps({"status": "ERROR", "error": f"workspace missing: {workspace}"}, ensure_ascii=True))
        return 2
    if not db_path.exists():
        print(json.dumps({"status": "ERROR", "error": f"db missing: {db_path}"}, ensure_ascii=True))
        return 2

    created = 0
    updated = 0
    deleted = 0
    with sqlite3.connect(str(db_path), timeout=10) as conn:
        cur = conn.cursor()
        for sql in SQL_STATEMENTS:
            cur.execute(sql)

        if args.force_reset:
            ids = tuple(item["plan_id"] for item in DEFAULT_PLANS)
            placeholders = ",".join("?" for _ in ids)
            cur.execute(f"DELETE FROM future_plans WHERE plan_id IN ({placeholders});", ids)
            deleted = int(cur.rowcount or 0)

        ts = now_iso()
        for item in DEFAULT_PLANS:
            cur.execute("SELECT plan_id FROM future_plans WHERE plan_id = ?;", (item["plan_id"],))
            exists = cur.fetchone() is not None
            payload = json.dumps({"v": 1, "mode": "read_only"}, ensure_ascii=True)
            if exists:
                cur.execute(
                    """
                    UPDATE future_plans
                    SET kind = ?, recurrence = ?, priority = ?, payload_json = ?, updated_at = ?
                    WHERE plan_id = ?;
                    """,
                    (item["kind"], item["recurrence"], int(item["priority"]), payload, ts, item["plan_id"]),
                )
                updated += 1
            else:
                cur.execute(
                    """
                    INSERT INTO future_plans (
                        plan_id, due_at, recurrence, kind, priority, payload_json, status,
                        cooldown_until, last_run_at, last_status, run_count, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, 'active', NULL, NULL, NULL, 0, ?, ?);
                    """,
                    (item["plan_id"], ts, item["recurrence"], item["kind"], int(item["priority"]), payload, ts, ts),
                )
                created += 1

    print(
        json.dumps(
            {
                "status": "PASS",
                "workspace": str(workspace),
                "dbPath": str(db_path),
                "created": created,
                "updated": updated,
                "deleted": deleted,
                "plans": [item["plan_id"] for item in DEFAULT_PLANS],
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
