#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import sqlite3
import tempfile

import body_v1_tick_once as body


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        db_path = pathlib.Path(tmp) / "body-test.db"
        with sqlite3.connect(str(db_path)) as conn:
            conn.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY, value TEXT);")
            conn.execute("INSERT INTO sample(value) VALUES ('ok');")
            conn.commit()
            conn.execute("PRAGMA journal_mode=WAL;").fetchone()

        hot_snapshot, _ = body.collect_integrity_snapshot(db_path)
        require(hot_snapshot.get("fullCheckRequested") is False, "hot snapshot must not request full integrity check")
        require(
            hot_snapshot.get("integrityCheckStatus") == "skipped_hot_path",
            "hot snapshot must skip full integrity_check",
        )
        require(hot_snapshot.get("quickCheck") == "ok", "hot snapshot must still run quick_check")
        require(hot_snapshot.get("journalMode") == "wal", "hot snapshot must verify WAL journal mode")
        require(hot_snapshot.get("ok") is True, "hot snapshot should pass on a healthy db")

        full_snapshot, _ = body.collect_integrity_snapshot(db_path, full_check=True, full_timeout_seconds=10)
        require(full_snapshot.get("fullCheckRequested") is True, "explicit snapshot must request full check")
        require(full_snapshot.get("integrityCheck") == "ok", "explicit snapshot must run full integrity_check")
        require(full_snapshot.get("quickCheck") == "ok", "explicit snapshot must run quick_check")
        require(full_snapshot.get("ok") is True, "explicit snapshot should pass on a healthy db")

    print("PASS body_loop_integrity_snapshot_selftest")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        raise SystemExit(f"FAIL body_loop_integrity_snapshot_selftest\n- {exc}")
