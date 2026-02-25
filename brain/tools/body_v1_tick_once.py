#!/usr/bin/env python3
"""Execute one Body v1 due plan (read-only + plan-writing only)."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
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


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    txt = str(value).strip()
    if not txt:
        return None
    if txt.endswith("Z"):
        txt = txt[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(txt)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def recurrence_minutes(recurrence: str) -> int | None:
    rec = (recurrence or "").strip().lower()
    if rec == "once":
        return None
    if rec == "every_30m":
        return 30
    if rec == "hourly":
        return 60
    if rec == "every_4h":
        return 240
    if rec == "daily":
        return 1440
    return 60


def file_hash(path: pathlib.Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def load_json(path: pathlib.Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return None
    if isinstance(data, dict):
        return data
    return None


def load_run_rows(run_dir: pathlib.Path, limit: int = 300) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    files = sorted(run_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    for file in files:
        try:
            lines = file.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception:
            continue
        for line in lines:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict):
                rows.append(row)
    if len(rows) > limit:
        return rows[-limit:]
    return rows


def plan_watch_soak_status(workspace: pathlib.Path) -> tuple[str, str, dict[str, Any], list[dict[str, str]]]:
    soak_path = workspace / "brain" / "_state" / "soak" / "sqlite-soak-latest.json"
    payload = load_json(soak_path)
    if not payload:
        return (
            "WARN",
            "soak status file missing or unreadable",
            {"state": "unknown"},
            [],
        )

    state = str(payload.get("state") or "unknown")
    status = "PASS" if state in {"running", "completed"} else "WARN"
    result = {
        "state": state,
        "run": int(payload.get("run") or 0),
        "remainingSeconds": int(payload.get("remainingSeconds") or 0),
        "startedAt": payload.get("startedAt"),
        "plannedEndAt": payload.get("plannedEndAt"),
    }
    evidence = [{"type": "file", "path": str(soak_path)}]
    return status, f"soak state={state}", result, evidence


def plan_check_integrity_wal(db_path: pathlib.Path) -> tuple[str, str, dict[str, Any], list[dict[str, str]]]:
    with sqlite3.connect(str(db_path), timeout=5) as conn:
        cur = conn.cursor()
        cur.execute("PRAGMA integrity_check;")
        integrity = str((cur.fetchone() or [""])[0])
        cur.execute("PRAGMA quick_check;")
        quick = str((cur.fetchone() or [""])[0])
        cur.execute("PRAGMA journal_mode;")
        journal = str((cur.fetchone() or [""])[0])

    ok = integrity.strip().lower() == "ok" and quick.strip().lower() == "ok" and journal.strip().lower() == "wal"
    status = "PASS" if ok else "FAIL"
    result = {
        "integrityCheck": integrity,
        "quickCheck": quick,
        "journalMode": journal,
    }
    evidence = [{"type": "file", "path": str(db_path)}]
    return status, f"integrity={integrity}, quick={quick}, journal={journal}", result, evidence


def plan_check_fallback_rate(workspace: pathlib.Path) -> tuple[str, str, dict[str, Any], list[dict[str, str]]]:
    run_dir = workspace / "brain" / "_state" / "runs"
    rows = load_run_rows(run_dir, limit=400)
    if not rows:
        return "WARN", "no run rows", {"sampleSize": 0, "fallbackRatio": 0.0}, []

    fallback = 0
    checked = 0
    for row in rows:
        actions = row.get("actions") or {}
        recall = row.get("recall") or {}
        continuity_mode = str(actions.get("continuityReadMode") or "")
        structural_mode = str(recall.get("structuralReadMode") or "")
        checked += 1
        if continuity_mode == "json_fallback" or structural_mode == "json_fallback":
            fallback += 1

    ratio = (fallback / checked) if checked else 0.0
    if ratio <= 0.05:
        status = "PASS"
    elif ratio <= 0.15:
        status = "WARN"
    else:
        status = "FAIL"
    result = {
        "sampleSize": checked,
        "fallbackCount": fallback,
        "fallbackRatio": round(ratio, 4),
    }
    evidence = [{"type": "directory", "path": str(run_dir)}]
    return status, f"fallbackRatio={ratio:.4f} over {checked} rows", result, evidence


def plan_run_matrix_snapshot(workspace: pathlib.Path) -> tuple[str, str, dict[str, Any], list[dict[str, str]]]:
    reports_dir = workspace / "brain" / "_state" / "reports"
    if not reports_dir.exists():
        return "WARN", "reports dir missing", {"latest": []}, []

    files = sorted(reports_dir.glob("*.json"), key=lambda p: p.stat().st_mtime)
    latest = [str(p) for p in files[-5:]]
    status = "PASS" if latest else "WARN"
    result = {"latest": latest}
    evidence = [{"type": "directory", "path": str(reports_dir)}]
    return status, f"found {len(latest)} recent report files", result, evidence


def plan_distill_run_summary(workspace: pathlib.Path) -> tuple[str, str, dict[str, Any], list[dict[str, str]]]:
    run_dir = workspace / "brain" / "_state" / "runs"
    rows = load_run_rows(run_dir, limit=600)
    if not rows:
        return "WARN", "no run rows", {"sampleSize": 0}, []

    cutoff = now_utc() - timedelta(hours=24)
    sample = 0
    fallback = 0
    sqlite_mode = 0
    for row in rows:
        at = parse_iso(str(row.get("at") or ""))
        if not at or at < cutoff:
            continue
        sample += 1
        actions = row.get("actions") or {}
        recall = row.get("recall") or {}
        continuity_mode = str(actions.get("continuityReadMode") or "")
        structural_mode = str(recall.get("structuralReadMode") or "")
        if continuity_mode.startswith("sqlite") and structural_mode.startswith("sqlite"):
            sqlite_mode += 1
        if continuity_mode == "json_fallback" or structural_mode == "json_fallback":
            fallback += 1

    ratio = (fallback / sample) if sample else 0.0
    status = "PASS" if sample > 0 else "WARN"
    result = {
        "sample24h": sample,
        "sqliteDualModeCount": sqlite_mode,
        "fallbackCount": fallback,
        "fallbackRatio": round(ratio, 4),
    }
    evidence = [{"type": "directory", "path": str(run_dir)}]
    return status, f"sample24h={sample}, fallbackRatio={ratio:.4f}", result, evidence


def execute_plan(kind: str, workspace: pathlib.Path, db_path: pathlib.Path) -> tuple[str, str, dict[str, Any], list[dict[str, str]]]:
    if kind == "watch_soak_status":
        return plan_watch_soak_status(workspace)
    if kind == "check_integrity_wal":
        return plan_check_integrity_wal(db_path)
    if kind == "check_fallback_rate":
        return plan_check_fallback_rate(workspace)
    if kind == "run_matrix_snapshot":
        return plan_run_matrix_snapshot(workspace)
    if kind == "distill_run_summary":
        return plan_distill_run_summary(workspace)
    return "FAIL", f"unsupported plan kind: {kind}", {}, []


def pick_plan(cur: sqlite3.Cursor, now_iso: str, plan_id: str) -> sqlite3.Row | None:
    if plan_id:
        cur.execute(
            """
            SELECT plan_id, due_at, recurrence, kind, priority, payload_json, status, cooldown_until,
                   last_run_at, last_status, run_count, created_at, updated_at
            FROM future_plans
            WHERE plan_id = ?
            LIMIT 1;
            """,
            (plan_id,),
        )
        return cur.fetchone()

    cur.execute(
        """
        SELECT plan_id, due_at, recurrence, kind, priority, payload_json, status, cooldown_until,
               last_run_at, last_status, run_count, created_at, updated_at
        FROM future_plans
        WHERE status = 'active'
          AND due_at <= ?
          AND (cooldown_until IS NULL OR cooldown_until = '' OR cooldown_until <= ?)
        ORDER BY priority DESC, due_at ASC
        LIMIT 1;
        """,
        (now_iso, now_iso),
    )
    return cur.fetchone()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run one Body v1 due plan")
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
        "--plan-id",
        default="",
        help="Optional explicit plan_id to run even if not due",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Execute without persisting plan_run/evidence/future_plan updates",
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

    started = now_utc()
    started_iso = to_iso(started)
    with sqlite3.connect(str(db_path), timeout=10) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        for sql in SQL_STATEMENTS:
            cur.execute(sql)

        plan = pick_plan(cur, started_iso, args.plan_id.strip())
        if not plan:
            print(
                json.dumps(
                    {
                        "status": "IDLE",
                        "workspace": str(workspace),
                        "dbPath": str(db_path),
                        "at": started_iso,
                        "message": "no due active plan",
                    },
                    ensure_ascii=True,
                )
            )
            return 0

        plan_id = str(plan["plan_id"])
        kind = str(plan["kind"])
        recurrence = str(plan["recurrence"])
        due_at = str(plan["due_at"])

        run_status, summary, result_payload, evidence = execute_plan(kind, workspace, db_path)
        verifier_status = "PASS" if run_status in {"PASS", "WARN", "FAIL"} else "FAIL"
        finished = now_utc()
        finished_iso = to_iso(finished)
        run_id = str(uuid.uuid4())

        evidence_rows: list[dict[str, Any]] = []
        for item in evidence:
            ref_path = pathlib.Path(str(item.get("path") or ""))
            ref_hash = ""
            if ref_path.exists() and ref_path.is_file():
                try:
                    ref_hash = file_hash(ref_path)
                except Exception:
                    ref_hash = ""
            evidence_rows.append(
                {
                    "ref_id": str(uuid.uuid4()),
                    "run_id": run_id,
                    "ref_type": str(item.get("type") or "file"),
                    "ref_path": str(ref_path),
                    "ref_hash": ref_hash,
                    "observed_at": finished_iso,
                    "metadata_json": json.dumps({"planId": plan_id, "kind": kind}, ensure_ascii=True),
                }
            )

        next_minutes = recurrence_minutes(recurrence)
        if next_minutes is None:
            next_due = None
            next_status = "completed"
        else:
            next_due = to_iso(finished + timedelta(minutes=next_minutes))
            next_status = "active"

        if not args.dry_run:
            cur.execute(
                """
                INSERT INTO plan_runs (
                    run_id, plan_id, started_at, finished_at, status, verifier_status, summary,
                    result_json, evidence_refs_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    run_id,
                    plan_id,
                    started_iso,
                    finished_iso,
                    run_status,
                    verifier_status,
                    summary,
                    json.dumps(result_payload, ensure_ascii=True),
                    json.dumps([row["ref_id"] for row in evidence_rows], ensure_ascii=True),
                    finished_iso,
                ),
            )

            for row in evidence_rows:
                cur.execute(
                    """
                    INSERT INTO evidence_refs (
                        ref_id, run_id, ref_type, ref_path, ref_hash, observed_at, metadata_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        row["ref_id"],
                        row["run_id"],
                        row["ref_type"],
                        row["ref_path"],
                        row["ref_hash"],
                        row["observed_at"],
                        row["metadata_json"],
                    ),
                )

            cur.execute(
                """
                UPDATE future_plans
                SET due_at = COALESCE(?, due_at),
                    status = ?,
                    cooldown_until = NULL,
                    last_run_at = ?,
                    last_status = ?,
                    run_count = COALESCE(run_count, 0) + 1,
                    updated_at = ?
                WHERE plan_id = ?;
                """,
                (
                    next_due,
                    next_status,
                    finished_iso,
                    run_status,
                    finished_iso,
                    plan_id,
                ),
            )

    payload = {
        "status": "PASS" if run_status in {"PASS", "WARN"} else "FAIL",
        "workspace": str(workspace),
        "dbPath": str(db_path),
        "dryRun": bool(args.dry_run),
        "plan": {
            "planId": plan_id,
            "kind": kind,
            "dueAt": due_at,
            "recurrence": recurrence,
            "nextDueAt": next_due,
            "nextStatus": next_status,
        },
        "run": {
            "runId": run_id,
            "startedAt": started_iso,
            "finishedAt": finished_iso,
            "status": run_status,
            "verifierStatus": verifier_status,
            "summary": summary,
            "result": result_payload,
            "evidenceCount": len(evidence_rows),
        },
    }
    print(json.dumps(payload, ensure_ascii=True))
    return 0 if payload["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
