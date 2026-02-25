#!/usr/bin/env python3
"""Apply Body v1 SQLite schema tables and indexes."""

from __future__ import annotations

import argparse
import json
import pathlib
import sqlite3
from typing import Any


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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Apply Body v1 SQLite schema")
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

    applied = 0
    try:
        conn = sqlite3.connect(str(db_path), timeout=10)
    except sqlite3.Error as exc:
        print(json.dumps({"status": "ERROR", "error": f"sqlite connect failed: {exc}"}, ensure_ascii=True))
        return 2

    try:
        with conn:
            cur = conn.cursor()
            for sql in SQL_STATEMENTS:
                cur.execute(sql)
                applied += 1
    except sqlite3.Error as exc:
        payload: dict[str, Any] = {
            "status": "FAIL",
            "workspace": str(workspace),
            "dbPath": str(db_path),
            "appliedStatements": applied,
            "error": str(exc),
        }
        print(json.dumps(payload, ensure_ascii=True))
        return 1

    payload = {
        "status": "PASS",
        "workspace": str(workspace),
        "dbPath": str(db_path),
        "appliedStatements": applied,
    }
    print(json.dumps(payload, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
