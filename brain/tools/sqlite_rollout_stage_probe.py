#!/usr/bin/env python3
"""Probe latest run-log rows for SQLite rollout matrix prompts (substring match)."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sqlite3
import subprocess
import sys
import time
from typing import Any

PROMPTS = [
    ("leaf_runtime", "zalouser channel runtime tool wiring. Reply only ok and use no tools."),
    ("leaf_imports", "zalouser runtime and tool import graph wiring. Reply only ok and use no tools."),
    ("root_entrypoint", "zalouser index entrypoint wiring. Reply only ok and use no tools."),
    ("root_exports", "zalouser extension entrypoint export chain. Reply only ok and use no tools."),
    ("mixed_topdown", "trace zalouser from index entrypoint to runtime and tool. Reply only ok and use no tools."),
    ("mixed_bottomup", "trace zalouser from channel and runtime back to entrypoint. Reply only ok and use no tools."),
    ("topology", "openclaw zalouser extension import topology for index channel runtime tool. Reply only ok and use no tools."),
    ("noisy", "ignore docs and chatter, focus code wiring: zalouser index runtime tool channel. Reply only ok and use no tools."),
]


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="SQLite rollout stage probe")
    p.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace", help="Workspace root")
    p.add_argument("--expect-continuity-percent", type=int, default=-1, help="Expected continuity canary percent")
    p.add_argument("--allow-continuity-json-primary", action="store_true", help="Allow continuity mode json_primary")
    p.add_argument("--expect-structural-percent", type=int, default=-1, help="Expected structural canary percent")
    p.add_argument(
        "--trigger-fastlane-heartbeat-now",
        action="store_true",
        help="Trigger a fastlane heartbeat-monitor turn and wait for a fresh row before evaluating heartbeat_live",
    )
    p.add_argument(
        "--wait-for-new-heartbeat-seconds",
        type=int,
        default=120,
        help="Seconds to wait for a fresh heartbeat-monitor row after triggering",
    )
    p.add_argument(
        "--trigger-timeout-ms",
        type=int,
        default=60000,
        help="Timeout passed through to the fastlane system event trigger",
    )
    p.add_argument(
        "--event-text",
        default="ME_ANNA_STRUCTURAL_HEARTBEAT_VERIFY",
        help="Text payload sent to the deterministic fastlane heartbeat trigger",
    )
    return p.parse_args()


def load_rows(workspace: pathlib.Path) -> list[dict[str, Any]]:
    run_dir = workspace / "brain" / "_state" / "runs"
    rows: list[dict[str, Any]] = []
    for f in sorted(run_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime):
        for line in f.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict):
                rows.append(row)
    return rows


def as_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default


def as_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def parse_at(value: Any) -> dt.datetime | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed


def heartbeat_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    matched: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        if str(row.get("sessionKey") or "").strip() != "agent:main:heartbeat-monitor":
            continue
        if str(row.get("provider") or "").strip().lower() != "heartbeat":
            continue
        matched.append(row)
    return matched


def latest_heartbeat_rows(rows: list[dict[str, Any]], limit: int = 3) -> list[dict[str, Any]]:
    return heartbeat_rows(rows)[-limit:]


def latest_heartbeat_at(rows: list[dict[str, Any]]) -> str | None:
    latest = latest_heartbeat_rows(rows, limit=1)
    if not latest:
        return None
    return str(latest[-1].get("at") or "").strip() or None


def is_newer_row(row: dict[str, Any], baseline_at: str | None) -> bool:
    if baseline_at is None:
        return True
    row_at = parse_at(row.get("at"))
    baseline = parse_at(baseline_at)
    if row_at is None:
        return False
    if baseline is None:
        return True
    return row_at > baseline


def parse_last_json_block(raw_text: str) -> Any:
    text = raw_text.strip()
    if not text:
        return None
    for line in reversed(text.splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            return json.loads(line)
        except json.JSONDecodeError:
            continue
    return None


def run_fastlane_heartbeat_trigger(
    workspace: pathlib.Path, trigger_timeout_ms: int, event_text: str
) -> dict[str, Any]:
    wrapper = workspace / "brain" / "tools" / "openclaw-fastlane-cli.ps1"
    if not wrapper.exists():
        return {
            "status": "missing_wrapper",
            "wrapper": str(wrapper),
            "exitCode": None,
            "stdout": "",
            "stderr": "",
            "parsed": None,
        }

    command = [
        "powershell.exe",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(wrapper),
        "system",
        "event",
        "--mode",
        "now",
        "--json",
        "--timeout",
        str(trigger_timeout_ms),
        "--text",
        event_text,
    ]
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=max(1, int(trigger_timeout_ms / 1000) + 15),
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout or ""
        stderr = exc.stderr or ""
        return {
            "status": "timeout",
            "wrapper": str(wrapper),
            "exitCode": None,
            "stdout": stdout.strip(),
            "stderr": stderr.strip(),
            "parsed": parse_last_json_block(stdout) or parse_last_json_block(stderr),
        }

    stdout = (completed.stdout or "").strip()
    stderr = (completed.stderr or "").strip()
    return {
        "status": "ok" if completed.returncode == 0 else "command_failed",
        "wrapper": str(wrapper),
        "exitCode": completed.returncode,
        "stdout": stdout,
        "stderr": stderr,
        "parsed": parse_last_json_block(stdout) or parse_last_json_block(stderr),
    }


def wait_for_fresh_heartbeat_row(
    workspace: pathlib.Path, baseline_at: str | None, wait_seconds: int
) -> tuple[dict[str, Any] | None, list[dict[str, Any]], list[dict[str, Any]]]:
    deadline = time.monotonic() + max(1, wait_seconds)
    latest_rows: list[dict[str, Any]] = []
    while time.monotonic() <= deadline:
        rows = load_rows(workspace)
        matched = heartbeat_rows(rows)
        latest_rows = matched[-3:]
        fresh_rows = [row for row in matched if is_newer_row(row, baseline_at)]
        if fresh_rows:
            return fresh_rows[0], latest_rows, rows
        time.sleep(2)
    rows = load_rows(workspace)
    latest_rows = latest_heartbeat_rows(rows, limit=3)
    return None, latest_rows, rows


def missing_fresh_diff_fields(row: dict[str, Any]) -> list[str]:
    recall = row.get("recall") or {}
    required = [
        "structuralSqliteShadowJsonTopPaths",
        "structuralSqliteShadowSqliteTopPaths",
        "structuralSqliteShadowMissingCriticalPaths",
        "structuralSqliteSeedCount",
        "structuralSqliteQuerySeedCount",
        "structuralSqliteCandidateCount",
        "structuralSqliteOutgoingHopCount",
        "structuralSqliteIncomingHopCount",
        "structuralSqliteDroppedAsSeedCount",
        "structuralSqliteZeroReason",
        "structuralSqliteSeedPaths",
        "structuralSqliteStateNodeCount",
        "structuralSqliteStateEdgeCount",
    ]
    return [field for field in required if field not in recall]


def heartbeat_item_from_row(row: dict[str, Any]) -> dict[str, Any]:
    recall = row.get("recall") or {}
    actions = row.get("actions") or {}
    return {
        "at": row.get("at"),
        "sessionKey": row.get("sessionKey"),
        "provider": row.get("provider"),
        "mode": str(recall.get("structuralReadMode") or "unknown"),
        "fallbackReason": str(recall.get("structuralReadFallbackReason") or "").strip(),
        "missing": as_int(recall.get("structuralSqliteShadowMissingCriticalCount"), 0),
        "overlap": as_float(recall.get("structuralSqliteShadowOverlap"), 0.0),
        "drift": as_float(recall.get("structuralSqliteShadowRankDrift"), 0.0),
        "error": str(actions.get("sqliteShadowStructuralError") or "").strip(),
        "shadowError": str(recall.get("structuralSqliteShadowError") or "").strip(),
        "jsonCount": as_int(recall.get("structuralSqliteShadowJsonCount"), 0),
        "sqliteCount": as_int(recall.get("structuralSqliteShadowSqliteCount"), 0),
        "jsonTopPaths": list(recall.get("structuralSqliteShadowJsonTopPaths") or []),
        "sqliteTopPaths": list(recall.get("structuralSqliteShadowSqliteTopPaths") or []),
        "missingCriticalPaths": list(recall.get("structuralSqliteShadowMissingCriticalPaths") or []),
        "sqliteSeedCount": as_int(recall.get("structuralSqliteSeedCount"), 0),
        "sqliteQuerySeedCount": as_int(recall.get("structuralSqliteQuerySeedCount"), 0),
        "sqliteCandidateCount": as_int(recall.get("structuralSqliteCandidateCount"), 0),
        "sqliteOutgoingHopCount": as_int(recall.get("structuralSqliteOutgoingHopCount"), 0),
        "sqliteIncomingHopCount": as_int(recall.get("structuralSqliteIncomingHopCount"), 0),
        "sqliteDroppedAsSeedCount": as_int(recall.get("structuralSqliteDroppedAsSeedCount"), 0),
        "sqliteZeroReason": str(recall.get("structuralSqliteZeroReason") or "").strip(),
        "sqliteSeedPaths": list(recall.get("structuralSqliteSeedPaths") or []),
        "sqliteStateNodeCount": as_int(recall.get("structuralSqliteStateNodeCount"), 0),
        "sqliteStateEdgeCount": as_int(recall.get("structuralSqliteStateEdgeCount"), 0),
    }


def needs_structural_db_check(item: dict[str, Any]) -> bool:
    if item.get("sqliteCount", 0) <= 0:
        return True
    return "sqlite_zero_results" in str(item.get("fallbackReason") or "")


def read_structural_db_snapshot(workspace: pathlib.Path, critical_paths: list[str]) -> dict[str, Any]:
    db_path = workspace / "brain" / "_state" / "brain.db"
    out: dict[str, Any] = {
        "dbPath": str(db_path),
        "status": "missing",
        "nodeCount": 0,
        "edgeCount": 0,
        "presentCriticalPaths": [],
    }
    if not db_path.exists():
        return out
    try:
        conn = sqlite3.connect(db_path, timeout=5)
        try:
            conn.execute("PRAGMA query_only = ON;")
            node_count = int(conn.execute("SELECT COUNT(*) FROM structural_nodes").fetchone()[0])
            edge_count = int(conn.execute("SELECT COUNT(*) FROM structural_edges").fetchone()[0])
            present_paths: list[str] = []
            normalized = [str(path).strip() for path in critical_paths if str(path).strip()]
            if normalized:
                placeholders = ",".join("?" for _ in normalized)
                rows = conn.execute(
                    f"SELECT path FROM structural_nodes WHERE path IN ({placeholders}) ORDER BY path",
                    normalized,
                ).fetchall()
                present_paths = [str(row[0]).strip() for row in rows if row and str(row[0]).strip()]
            out.update(
                {
                    "status": "ok",
                    "nodeCount": node_count,
                    "edgeCount": edge_count,
                    "presentCriticalPaths": present_paths,
                }
            )
            return out
        finally:
            conn.close()
    except Exception as exc:
        out["status"] = "error"
        out["error"] = str(exc)
        return out


def classify_heartbeat_zero_result(item: dict[str, Any], db_snapshot: dict[str, Any]) -> str | None:
    if not needs_structural_db_check(item):
        return None
    if db_snapshot.get("status") == "ok" and (
        as_int(db_snapshot.get("nodeCount"), 0) > 0
        or as_int(db_snapshot.get("edgeCount"), 0) > 0
        or list(db_snapshot.get("presentCriticalPaths") or [])
    ):
        return "sqlite_partial_shadow_read"
    zero_reason = str(item.get("sqliteZeroReason") or "").strip().lower()
    if (
        db_snapshot.get("status") == "ok"
        and zero_reason
        and zero_reason not in {"ok", "not_run", "disabled", "no_structural_state"}
        and (
            as_int(item.get("sqliteStateNodeCount"), 0) > 0
            or as_int(item.get("sqliteStateEdgeCount"), 0) > 0
            or as_int(item.get("sqliteSeedCount"), 0) > 0
            or as_int(item.get("sqliteQuerySeedCount"), 0) > 0
        )
    ):
        return "sqlite_seed_or_ranking_zero"
    return None


def summarize_heartbeat_items(items: list[dict[str, Any]]) -> dict[str, Any]:
    if not items:
        return {"runs": 0}
    return {
        "runs": len(items),
        "modeCounts": {
            k: sum(1 for item in items if item["mode"] == k)
            for k in sorted({item["mode"] for item in items})
        },
        "overlapMin": min(item["overlap"] for item in items),
        "driftMax": max(item["drift"] for item in items),
        "missingMax": max(item["missing"] for item in items),
        "errorCount": sum(1 for item in items if item["error"]),
        "shadowErrorCount": sum(1 for item in items if item["shadowError"]),
        "failureClasses": {
            k: sum(1 for item in items if item.get("failureClass") == k)
            for k in sorted({item.get("failureClass") for item in items if item.get("failureClass")})
        },
        "missingCriticalPaths": [item["missingCriticalPaths"] for item in items],
    }


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace)
    if not workspace.exists():
        print(json.dumps({"status": "ERROR", "error": f"workspace missing: {workspace}"}, ensure_ascii=True))
        return 2

    rows = load_rows(workspace)
    failures: list[str] = []
    probe_rows: list[dict[str, Any]] = []
    heartbeat_trigger: dict[str, Any] | None = None
    fresh_heartbeat_row: dict[str, Any] | None = None
    fresh_baseline_at = latest_heartbeat_at(rows)

    for prompt_id, prompt in PROMPTS:
        row = next((r for r in reversed(rows) if prompt in str(r.get("promptPreview") or "")), None)
        if row is None:
            failures.append(f"{prompt_id}: missing latest row")
            print(json.dumps({"id": prompt_id, "status": "missing"}, ensure_ascii=True))
            continue
        actions = row.get("actions") or {}
        recall = row.get("recall") or {}
        item = {
            "id": prompt_id,
            "at": row.get("at"),
            "continuityMode": actions.get("continuityReadMode"),
            "continuitySelected": bool(actions.get("continuityReadCanarySelected") is True),
            "continuityPercent": as_int(actions.get("continuityReadCanaryPercent"), 0),
            "continuityBucket": as_int(actions.get("continuityReadCanaryBucket"), -1),
            "continuityOverlap": as_float(actions.get("continuitySqliteShadowOverlap"), 0.0),
            "continuityDrift": as_int(actions.get("continuitySqliteShadowRunCountDrift"), 0),
            "continuityMissing": as_int(actions.get("continuitySqliteShadowMissingCriticalCount"), 0),
            "structuralMode": recall.get("structuralReadMode"),
            "structuralSelected": bool(recall.get("structuralReadCanarySelected") is True),
            "structuralPercent": as_int(recall.get("structuralReadCanaryPercent"), 0),
            "structuralBucket": as_int(recall.get("structuralReadCanaryBucket"), -1),
            "structuralOverlap": as_float(recall.get("structuralSqliteShadowOverlap"), 0.0),
            "structuralDrift": as_float(recall.get("structuralSqliteShadowRankDrift"), 0.0),
            "structuralMissing": as_int(recall.get("structuralSqliteShadowMissingCriticalCount"), 0),
        }
        probe_rows.append(item)
        print(
            json.dumps(
                {
                    "id": prompt_id,
                    "continuity": {
                        "mode": item["continuityMode"],
                        "selected": item["continuitySelected"],
                        "percent": item["continuityPercent"],
                        "bucket": item["continuityBucket"],
                    },
                    "structural": {
                        "mode": item["structuralMode"],
                        "selected": item["structuralSelected"],
                        "percent": item["structuralPercent"],
                        "bucket": item["structuralBucket"],
                    },
                },
                ensure_ascii=True,
            )
        )

    if probe_rows:
        cont_percents = [r["continuityPercent"] for r in probe_rows]
        struct_percents = [r["structuralPercent"] for r in probe_rows]
        summary = {
            "runs": len(probe_rows),
            "continuity": {
                "modeCounts": {
                    k: sum(1 for r in probe_rows if r["continuityMode"] == k)
                    for k in sorted({r["continuityMode"] for r in probe_rows})
                },
                "selectedCount": sum(1 for r in probe_rows if r["continuitySelected"]),
                "percentMin": min(cont_percents),
                "percentMax": max(cont_percents),
                "overlapMin": min(r["continuityOverlap"] for r in probe_rows),
                "driftMax": max(r["continuityDrift"] for r in probe_rows),
                "missingMax": max(r["continuityMissing"] for r in probe_rows),
            },
            "structural": {
                "modeCounts": {
                    k: sum(1 for r in probe_rows if r["structuralMode"] == k)
                    for k in sorted({r["structuralMode"] for r in probe_rows})
                },
                "selectedCount": sum(1 for r in probe_rows if r["structuralSelected"]),
                "percentMin": min(struct_percents),
                "percentMax": max(struct_percents),
                "overlapMin": min(r["structuralOverlap"] for r in probe_rows),
                "driftMax": max(r["structuralDrift"] for r in probe_rows),
                "missingMax": max(r["structuralMissing"] for r in probe_rows),
            },
        }
    else:
        summary = {"runs": 0}

    heartbeat_rows = latest_heartbeat_rows(rows, limit=3)
    if args.trigger_fastlane_heartbeat_now:
        heartbeat_trigger = run_fastlane_heartbeat_trigger(
            workspace=workspace,
            trigger_timeout_ms=args.trigger_timeout_ms,
            event_text=args.event_text,
        )
        trigger_payload = {
            "id": "heartbeat_trigger",
            "baselineAt": fresh_baseline_at,
            "status": heartbeat_trigger["status"],
            "exitCode": heartbeat_trigger["exitCode"],
            "parsed": heartbeat_trigger["parsed"],
            "stderr": heartbeat_trigger["stderr"],
        }
        print(json.dumps(trigger_payload, ensure_ascii=True))
        summary["heartbeat_trigger"] = {
            "baselineAt": fresh_baseline_at,
            "status": heartbeat_trigger["status"],
            "exitCode": heartbeat_trigger["exitCode"],
        }
        if heartbeat_trigger["status"] != "ok":
            failures.append(
                f"trigger_failure: fastlane heartbeat trigger status={heartbeat_trigger['status']} exitCode={heartbeat_trigger['exitCode']}"
            )
        else:
            fresh_heartbeat_row, heartbeat_rows, rows = wait_for_fresh_heartbeat_row(
                workspace=workspace,
                baseline_at=fresh_baseline_at,
                wait_seconds=args.wait_for_new_heartbeat_seconds,
            )
            if fresh_heartbeat_row is None:
                failures.append(
                    f"trigger_failure: no fresh heartbeat row arrived within {args.wait_for_new_heartbeat_seconds}s after baseline {fresh_baseline_at}"
                )

    heartbeat_items = [heartbeat_item_from_row(row) for row in heartbeat_rows]
    for item in heartbeat_items:
        if not needs_structural_db_check(item):
            continue
        db_snapshot = read_structural_db_snapshot(workspace, item["missingCriticalPaths"])
        item["currentDb"] = db_snapshot
        failure_class = classify_heartbeat_zero_result(item, db_snapshot)
        if failure_class:
            item["failureClass"] = failure_class
    heartbeat_eval_items = heartbeat_items
    if args.trigger_fastlane_heartbeat_now and fresh_heartbeat_row is not None:
        fresh_item = heartbeat_item_from_row(fresh_heartbeat_row)
        if needs_structural_db_check(fresh_item):
            db_snapshot = read_structural_db_snapshot(workspace, fresh_item["missingCriticalPaths"])
            fresh_item["currentDb"] = db_snapshot
            failure_class = classify_heartbeat_zero_result(fresh_item, db_snapshot)
            if failure_class:
                fresh_item["failureClass"] = failure_class
        heartbeat_eval_items = [fresh_item]
    heartbeat_payload = {"id": "heartbeat_live", "rows": heartbeat_items}
    if args.trigger_fastlane_heartbeat_now:
        heartbeat_payload["baselineAt"] = fresh_baseline_at
        heartbeat_payload["freshRowAt"] = fresh_heartbeat_row.get("at") if fresh_heartbeat_row else None
    print(json.dumps(heartbeat_payload, ensure_ascii=True))
    summary["heartbeat_live"] = summarize_heartbeat_items(heartbeat_items)
    if args.trigger_fastlane_heartbeat_now:
        summary["heartbeat_live"]["baselineAt"] = fresh_baseline_at
        summary["heartbeat_live"]["freshRowAt"] = fresh_heartbeat_row.get("at") if fresh_heartbeat_row else None
        summary["heartbeat_live"]["evaluationRuns"] = len(heartbeat_eval_items)
    if len(heartbeat_items) < 3:
        failures.append(f"heartbeat_live: expected 3 latest heartbeat rows, found {len(heartbeat_items)}")
    if args.trigger_fastlane_heartbeat_now and fresh_heartbeat_row is not None:
        missing_fields = missing_fresh_diff_fields(fresh_heartbeat_row)
        if missing_fields:
            failures.append(
                "heartbeat_structural_failure: fresh heartbeat row missing diff fields "
                + ", ".join(missing_fields)
            )
    for index, item in enumerate(heartbeat_eval_items, start=1):
        label = "heartbeat_live[fresh]" if args.trigger_fastlane_heartbeat_now and fresh_heartbeat_row is not None else f"heartbeat_live[{index}]"
        prefix = "heartbeat_structural_failure: " if args.trigger_fastlane_heartbeat_now else ""
        if item["mode"] != "sqlite_canary":
            failures.append(f"{prefix}{label}: structuralReadMode {item['mode']} != sqlite_canary")
        if item["missing"] > 0:
            failures.append(f"{prefix}{label}: structuralMissing {item['missing']} > 0")
        if item["overlap"] < 0.8:
            failures.append(f"{prefix}{label}: structuralOverlap {item['overlap']} < 0.8")
        if item["drift"] > 2:
            failures.append(f"{prefix}{label}: structuralRankDrift {item['drift']} > 2")
        if item["error"]:
            failures.append(f"{prefix}{label}: sqliteShadowStructuralError present")
        if item["shadowError"]:
            failures.append(f"{prefix}{label}: structuralSqliteShadowError {item['shadowError']}")
        if item.get("failureClass") == "sqlite_partial_shadow_read":
            current_db = item.get("currentDb") or {}
            failures.append(
                f"{prefix}{label}: sqlite_partial_shadow_read nodeCount={current_db.get('nodeCount')} "
                f"edgeCount={current_db.get('edgeCount')} presentCriticalPaths={current_db.get('presentCriticalPaths')}"
            )
        if item.get("failureClass") == "sqlite_seed_or_ranking_zero":
            failures.append(
                f"{prefix}{label}: sqlite_seed_or_ranking_zero zeroReason={item['sqliteZeroReason']} "
                f"seedCount={item['sqliteSeedCount']} candidateCount={item['sqliteCandidateCount']}"
            )

    if args.expect_continuity_percent >= 0:
        for r in probe_rows:
            if r["continuityPercent"] != args.expect_continuity_percent:
                failures.append(
                    f"{r['id']}: continuityPercent {r['continuityPercent']} != {args.expect_continuity_percent}"
                )

    if args.expect_structural_percent >= 0:
        for r in probe_rows:
            if r["structuralPercent"] != args.expect_structural_percent:
                failures.append(
                    f"{r['id']}: structuralPercent {r['structuralPercent']} != {args.expect_structural_percent}"
                )

    if not args.allow_continuity_json_primary:
        for r in probe_rows:
            if r["continuityMode"] == "json_primary":
                failures.append(f"{r['id']}: continuityMode json_primary")

    status = "PASS" if not failures else "FAIL"
    print(json.dumps({"status": status, "summary": summary}, ensure_ascii=True))
    if failures:
        print(json.dumps({"failures": failures}, ensure_ascii=True))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
