#!/usr/bin/env python3
"""Verify Body v1 SQLite schema tables exist."""

from __future__ import annotations

import argparse
import json
import pathlib
import sqlite3
from typing import Any


EXPECTED_TABLES = (
    "future_plans",
    "plan_runs",
    "evidence_refs",
    "body_state",
)

EXPECTED_INDEXES = (
    "idx_future_plans_status_due",
    "idx_plan_runs_plan_started",
    "idx_evidence_refs_run",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Verify Body v1 SQLite schema")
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
        "--check-indexes",
        action="store_true",
        help="Also verify required indexes exist",
    )
    parser.add_argument(
        "--include-counts",
        action="store_true",
        help="Include row counts for expected tables",
    )
    return parser.parse_args()


def fetch_names(cur: sqlite3.Cursor, kind: str) -> set[str]:
    cur.execute("SELECT name FROM sqlite_master WHERE type = ?;", (kind,))
    return {str(row[0]) for row in cur.fetchall() if row and row[0]}


def safe_count(cur: sqlite3.Cursor, table: str) -> int:
    try:
        cur.execute(f"SELECT COUNT(*) FROM {table};")
        row = cur.fetchone()
    except sqlite3.Error:
        return -1
    if not row:
        return -1
    try:
        return int(row[0])
    except Exception:
        return -1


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

    try:
        conn = sqlite3.connect(str(db_path), timeout=5)
    except sqlite3.Error as exc:
        print(json.dumps({"status": "ERROR", "error": f"sqlite connect failed: {exc}"}, ensure_ascii=True))
        return 2

    with conn:
        cur = conn.cursor()
        tables = fetch_names(cur, "table")
        indexes = fetch_names(cur, "index")

        missing_tables = [name for name in EXPECTED_TABLES if name not in tables]
        missing_indexes = [name for name in EXPECTED_INDEXES if name not in indexes] if args.check_indexes else []

        counts: dict[str, int] = {}
        if args.include_counts:
            for table in EXPECTED_TABLES:
                counts[table] = safe_count(cur, table)

    failures: list[str] = []
    if missing_tables:
        failures.append("missing tables: " + ", ".join(missing_tables))
    if missing_indexes:
        failures.append("missing indexes: " + ", ".join(missing_indexes))

    payload: dict[str, Any] = {
        "status": "PASS" if not failures else "FAIL",
        "workspace": str(workspace),
        "dbPath": str(db_path),
        "expectedTables": list(EXPECTED_TABLES),
        "expectedIndexes": list(EXPECTED_INDEXES) if args.check_indexes else [],
        "missingTables": missing_tables,
        "missingIndexes": missing_indexes,
        "counts": counts,
        "failures": failures,
    }
    print(json.dumps(payload, ensure_ascii=True))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
