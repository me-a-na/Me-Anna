#!/usr/bin/env python3
"""Run SQLite integrity and journal-mode checks for a brain workspace."""

from __future__ import annotations

import argparse
import json
import pathlib
import sqlite3
import sys
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run SQLite integrity checks")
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
        "--expect-journal-mode",
        default="wal",
        help="Expected PRAGMA journal_mode value (set empty string to skip check)",
    )
    parser.add_argument(
        "--include-counts",
        action="store_true",
        help="Include selected table row counts in output",
    )
    return parser.parse_args()


def fetch_single(cur: sqlite3.Cursor, sql: str, default: Any = None) -> Any:
    cur.execute(sql)
    row = cur.fetchone()
    if not row:
        return default
    return row[0]


def to_lower(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip().lower()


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
        integrity = fetch_single(cur, "PRAGMA integrity_check;", default="")
        quick = fetch_single(cur, "PRAGMA quick_check;", default="")
        journal_mode = fetch_single(cur, "PRAGMA journal_mode;", default="")

        counts: dict[str, int] = {}
        if args.include_counts:
            for table in (
                "captures",
                "transitions",
                "structural_edges",
                "continuity_segments",
            ):
                try:
                    counts[table] = int(fetch_single(cur, f"SELECT COUNT(*) FROM {table};", default=0) or 0)
                except sqlite3.Error:
                    continue

    integrity_ok = to_lower(integrity) == "ok"
    quick_ok = to_lower(quick) == "ok"
    expected_mode = to_lower(args.expect_journal_mode)
    journal_ok = True
    if expected_mode:
        journal_ok = to_lower(journal_mode) == expected_mode

    failures: list[str] = []
    if not integrity_ok:
        failures.append(f"integrity_check={integrity}")
    if not quick_ok:
        failures.append(f"quick_check={quick}")
    if not journal_ok:
        failures.append(f"journal_mode={journal_mode} expected={expected_mode}")

    payload = {
        "status": "PASS" if not failures else "FAIL",
        "workspace": str(workspace),
        "dbPath": str(db_path),
        "integrityCheck": str(integrity),
        "quickCheck": str(quick),
        "journalMode": str(journal_mode),
        "expectedJournalMode": expected_mode,
        "counts": counts,
        "failures": failures,
    }
    print(json.dumps(payload, ensure_ascii=True))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
