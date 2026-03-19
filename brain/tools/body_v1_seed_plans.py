#!/usr/bin/env python3
"""Seed Body v1 scheduler plans."""

from __future__ import annotations

import argparse
import json
import pathlib
import sqlite3
from datetime import datetime, timezone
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


DEFAULT_PLANS = (
    {
        "plan_id": "heartbeat_check",
        "kind": "heartbeat_check",
        "recurrence": "hourly",
        "priority": 130,
        "status": "active",
        "payload": {
            "v": 1,
            "mode": "read_only",
            "heartbeatMinutesGreen": 120,
            "heartbeatMinutesAlert": 30,
        },
    },
    {
        "plan_id": "integrity_check",
        "kind": "integrity_check",
        "recurrence": "daily",
        "priority": 115,
        "status": "active",
        "payload": {"v": 1, "mode": "read_only"},
    },
    {
        "plan_id": "gate_snapshot",
        "kind": "gate_snapshot",
        "recurrence": "hourly",
        "priority": 120,
        "status": "active",
        "payload": {"v": 1, "mode": "read_only"},
    },
    {
        "plan_id": "internal_voice_tick",
        "kind": "internal_voice_tick",
        "recurrence": "hourly",
        "priority": 125,
        "status": "active",
        "payload": {
            "v": 1,
            "mode": "read_only",
            "minHeartbeatMinutes": 30,
            "maxHeartbeatMinutes": 240,
            "minGateMinutes": 30,
            "maxGateMinutes": 240,
            "headvoiceEnabled": True,
            "headvoiceDistinctDreamerEnabled": False,
            "headvoiceIdleMinutes": 60,
            "headvoiceCooldownMinutes": 60,
            "headvoiceRoundtripBudget": 2,
            "headvoiceTokenBudgetMax": 6,
            "headvoiceTimeoutSeconds": 25,
            "headvoiceMainPromptLoaderPath": "",
            "headvoiceInternalSurface": "internal_voice",
            "headvoiceThreadId": "internal_voice",
            "headvoiceGuardEnforcement": "audit",
            "headvoiceAllowExecuteSurfaces": ["main"],
            "profile": "fastlane",
            "d3MicroActionEnabled": True,
            "d3MicroActionMinConfidence": 0.92,
            "d3MicroActionIntegrityStaleMinutes": 360,
        },
    },
    {
        "plan_id": "wake_queue_consume",
        "kind": "wake_queue_consume",
        "recurrence": "every_30m",
        "priority": 124,
        "status": "active",
        "payload": {
            "v": 1,
            "mode": "read_only",
            "maxWakeDispatches": 1,
            "allowedTargetLanes": ["backvoice"],
            "allowedReasons": [
                "guardian_attention",
                "continuity_attention",
                "runtime_recovering_attention",
                "external_consequence_attention",
                "idle_review_ready",
            ],
            "dispatchTimeoutSeconds": 180,
            "failureRetryMinutes": 30,
        },
    },
    {
        "plan_id": "healing_cycle",
        "kind": "healing_cycle",
        "recurrence": "every_15m",
        "priority": 123,
        "status": "active",
        "payload": {
            "v": 1,
            "mode": "heal_in_place",
            "executeActions": True,
            "immediateNotices": True,
            "guardianTimeoutSeconds": 240,
        },
    },
)


LEGACY_IDS = (
    "check_fallback_rate",
    "check_integrity_wal",
    "distill_run_summary",
    "run_matrix_snapshot",
)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Seed Body v1 scheduler plans")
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
        help="Delete and recreate default scheduler plans",
    )
    return parser.parse_args()


def upsert_plan(cur: sqlite3.Cursor, item: dict[str, Any], ts: str) -> bool:
    plan_id = str(item["plan_id"])
    kind = str(item["kind"])
    recurrence = str(item["recurrence"])
    priority = int(item["priority"])
    status = str(item["status"])
    payload_json = json.dumps(item.get("payload") or {}, ensure_ascii=True)

    cur.execute("SELECT plan_id, status FROM future_plans WHERE plan_id = ?;", (plan_id,))
    row = cur.fetchone()
    exists = row is not None
    if exists:
        cur.execute(
            """
            UPDATE future_plans
            SET kind = ?, recurrence = ?, priority = ?, payload_json = ?, status = ?, updated_at = ?
            WHERE plan_id = ?;
            """,
            (kind, recurrence, priority, payload_json, status, ts, plan_id),
        )
    else:
        cur.execute(
            """
            INSERT INTO future_plans (
                plan_id, due_at, recurrence, kind, priority, payload_json, status,
                cooldown_until, last_run_at, last_status, run_count, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL, NULL, 0, ?, ?);
            """,
            (plan_id, ts, recurrence, kind, priority, payload_json, status, ts, ts),
        )
    return not exists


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
    paused_legacy = 0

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
            if upsert_plan(cur, item, ts):
                created += 1
            else:
                updated += 1

        for plan_id in LEGACY_IDS:
            cur.execute(
                "UPDATE future_plans SET status = 'completed', updated_at = ? WHERE plan_id = ? AND status = 'active';",
                (ts, plan_id),
            )
            paused_legacy += int(cur.rowcount or 0)

    payload = {
        "status": "PASS",
        "workspace": str(workspace),
        "dbPath": str(db_path),
        "created": created,
        "updated": updated,
        "deleted": deleted,
        "pausedLegacy": paused_legacy,
        "plans": [str(item["plan_id"]) for item in DEFAULT_PLANS],
    }
    print(json.dumps(payload, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
