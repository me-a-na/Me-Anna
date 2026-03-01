#!/usr/bin/env python3
"""Run controlled Body v1 hardening drills and emit freeze-readiness report."""

from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

from gate_failure_reporter import attach, emit_stderr


SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
BODY_SPEC = importlib.util.spec_from_file_location("body_v1_tick_once", SCRIPT_DIR / "body_v1_tick_once.py")
if BODY_SPEC is None or BODY_SPEC.loader is None:
    raise RuntimeError("Unable to load body_v1_tick_once module")
body = importlib.util.module_from_spec(BODY_SPEC)
BODY_SPEC.loader.exec_module(body)


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Body v1 hardening drills and write report")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--output", default="", help="Optional explicit report path")
    parser.add_argument(
        "--drill-root",
        default="",
        help="Optional explicit drill artifact root; defaults to brain/_state/body/drills/body-v1-hardening-<stamp>",
    )
    parser.add_argument("--print-full-report", action="store_true", help="Also print full report JSON to stdout")
    return parser.parse_args()


def ensure_workspace_layout(workspace: pathlib.Path) -> pathlib.Path:
    state_dir = workspace / "brain" / "_state"
    (state_dir / "runs").mkdir(parents=True, exist_ok=True)
    (state_dir / "soak").mkdir(parents=True, exist_ok=True)
    (state_dir / "reports").mkdir(parents=True, exist_ok=True)
    return state_dir / "brain.db"


def init_db(db_path: pathlib.Path, *, seed_defaults: bool = True) -> None:
    with sqlite3.connect(str(db_path), timeout=10) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        for sql in body.SQL_STATEMENTS:
            cur.execute(sql)
        if seed_defaults:
            body.ensure_default_plans(cur, to_iso(now_utc()))


def make_drill_workspace(root: pathlib.Path, name: str) -> tuple[pathlib.Path, pathlib.Path]:
    workspace = root / name
    db_path = ensure_workspace_layout(workspace)
    init_db(db_path, seed_defaults=True)
    return workspace, db_path


def upsert_body_state(db_path: pathlib.Path, key: str, value: dict[str, Any]) -> None:
    with sqlite3.connect(str(db_path), timeout=10) as conn:
        cur = conn.cursor()
        body.save_body_state(cur, key, value, to_iso(now_utc()))


def upsert_plan(
    db_path: pathlib.Path,
    *,
    plan_id: str,
    kind: str,
    recurrence: str,
    priority: int,
    payload: dict[str, Any],
    status: str = "active",
    due_at: str | None = None,
) -> None:
    ts = to_iso(now_utc())
    due = due_at or ts
    payload_json = json.dumps(payload, ensure_ascii=True)
    with sqlite3.connect(str(db_path), timeout=10) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO future_plans (
                plan_id, due_at, recurrence, kind, priority, payload_json, status,
                cooldown_until, last_run_at, last_status, run_count, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL, NULL, 0, ?, ?)
            ON CONFLICT(plan_id) DO UPDATE SET
                due_at = excluded.due_at,
                recurrence = excluded.recurrence,
                kind = excluded.kind,
                priority = excluded.priority,
                payload_json = excluded.payload_json,
                status = excluded.status,
                updated_at = excluded.updated_at;
            """,
            (plan_id, due, recurrence, kind, priority, payload_json, status, ts, ts),
        )


def set_all_plan_statuses(db_path: pathlib.Path, status: str) -> None:
    with sqlite3.connect(str(db_path), timeout=10) as conn:
        cur = conn.cursor()
        cur.execute(
            "UPDATE future_plans SET status = ?, updated_at = ?;",
            (status, to_iso(now_utc())),
        )


def set_plan_due_now(db_path: pathlib.Path, plan_id: str, recurrence: str = "hourly") -> None:
    now_iso = to_iso(now_utc() - timedelta(minutes=1))
    with sqlite3.connect(str(db_path), timeout=10) as conn:
        cur = conn.cursor()
        cur.execute(
            "UPDATE future_plans SET due_at = ?, recurrence = ?, status = 'active', updated_at = ? WHERE plan_id = ?;",
            (now_iso, recurrence, to_iso(now_utc()), plan_id),
        )


def fetch_plan(db_path: pathlib.Path, plan_id: str) -> dict[str, Any] | None:
    with sqlite3.connect(str(db_path), timeout=10) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(
            "SELECT plan_id, due_at, recurrence, kind, priority, status, payload_json, last_run_at, last_status, run_count, updated_at FROM future_plans WHERE plan_id = ? LIMIT 1;",
            (plan_id,),
        )
        row = cur.fetchone()
        if not row:
            return None

    out = dict(row)
    raw_payload = str(out.get("payload_json") or "{}")
    try:
        parsed_payload = json.loads(raw_payload)
    except Exception:
        parsed_payload = {}
    out["payload"] = parsed_payload if isinstance(parsed_payload, dict) else {}
    return out


def fetch_body_state(db_path: pathlib.Path, state_key: str) -> dict[str, Any]:
    with sqlite3.connect(str(db_path), timeout=10) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute("SELECT state_value_json FROM body_state WHERE state_key = ? LIMIT 1;", (state_key,))
        row = cur.fetchone()
    if not row:
        return {}
    raw = str(row["state_value_json"] or "{}")
    try:
        parsed = json.loads(raw)
    except Exception:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def pick_due_plan(db_path: pathlib.Path, *, digest_required: bool = False, forced_plan_id: str = "") -> dict[str, Any] | None:
    with sqlite3.connect(str(db_path), timeout=10) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        selected = body.pick_plan(cur, to_iso(now_utc()), digest_required, forced_plan_id)
    if not selected:
        return None
    return dict(selected)


def count_active_plans(db_path: pathlib.Path) -> int:
    with sqlite3.connect(str(db_path), timeout=10) as conn:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM future_plans WHERE status = 'active';")
        row = cur.fetchone()
        return int((row or [0])[0] or 0)


def fetch_mutation_queue_rows(db_path: pathlib.Path) -> list[dict[str, Any]]:
    with sqlite3.connect(str(db_path), timeout=10) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(
            """
            SELECT mutation_id, run_id, plan_id, created_at, status, risk_level, mutation_class,
                   payload_json, evidence_ids_json, evidence_refs_json, rollback_handle, note, updated_at
            FROM mutation_queue
            ORDER BY created_at ASC;
            """
        )
        rows = cur.fetchall() or []

    out: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        for key in ("payload_json", "evidence_ids_json", "evidence_refs_json"):
            raw = str(item.get(key) or "")
            try:
                parsed = json.loads(raw) if raw else {}
            except Exception:
                parsed = {} if key == "payload_json" else []
            item[key] = parsed
        out.append(item)
    return out


def fetch_plan_run_row(db_path: pathlib.Path, run_id: str) -> dict[str, Any] | None:
    if not str(run_id or "").strip():
        return None

    with sqlite3.connect(str(db_path), timeout=10) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(
            """
            SELECT run_id, plan_id, started_at, finished_at, status, verifier_status, summary,
                   result_json, evidence_refs_json, created_at
            FROM plan_runs
            WHERE run_id = ?
            LIMIT 1;
            """,
            (str(run_id),),
        )
        row = cur.fetchone()

    if not row:
        return None

    out = dict(row)
    for key in ("result_json", "evidence_refs_json"):
        raw = str(out.get(key) or "")
        try:
            parsed = json.loads(raw) if raw else ({} if key == "result_json" else [])
        except Exception:
            parsed = {} if key == "result_json" else []
        out[key] = parsed
    return out


def fetch_evidence_rows_for_run(db_path: pathlib.Path, run_id: str) -> list[dict[str, Any]]:
    if not str(run_id or "").strip():
        return []

    with sqlite3.connect(str(db_path), timeout=10) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ref_id, run_id, ref_type, ref_path, ref_hash, observed_at, metadata_json
            FROM evidence_refs
            WHERE run_id = ?
            ORDER BY observed_at ASC;
            """,
            (str(run_id),),
        )
        rows = cur.fetchall() or []

    out: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        raw_meta = str(item.get("metadata_json") or "")
        try:
            item["metadata_json"] = json.loads(raw_meta) if raw_meta else {}
        except Exception:
            item["metadata_json"] = {}
        out.append(item)
    return out


def fetch_body_state_keys(db_path: pathlib.Path) -> list[str]:
    with sqlite3.connect(str(db_path), timeout=10) as conn:
        cur = conn.cursor()
        cur.execute("SELECT state_key FROM body_state ORDER BY state_key ASC;")
        rows = cur.fetchall() or []
    return [str((row[0] if isinstance(row, tuple) else row["state_key"]) or "") for row in rows]


def run_tick(
    workspace: pathlib.Path,
    db_path: pathlib.Path,
    *,
    forced_plan_id: str = "",
) -> tuple[dict[str, Any], int]:
    payload, code = body.run_tick_once(
        workspace=workspace,
        db_path=db_path,
        forced_plan_id=forced_plan_id,
        dry_run=False,
    )
    return payload, int(code)


def compact_tick(payload: dict[str, Any]) -> dict[str, Any]:
    plan = dict(payload.get("plan") or {})
    run = dict(payload.get("run") or {})
    out: dict[str, Any] = {
        "status": payload.get("status"),
        "message": payload.get("message"),
        "sessionKey": payload.get("sessionKey"),
        "nextDueAt": payload.get("nextDueAt") or plan.get("nextDueAt"),
        "plan": {
            "planId": plan.get("planId"),
            "kind": plan.get("kind"),
            "backoffMultiplier": plan.get("backoffMultiplier"),
            "nextStatus": plan.get("nextStatus"),
        },
        "run": {
            "runId": run.get("runId"),
            "status": run.get("status"),
            "summary": run.get("summary"),
            "strongSignals": list(run.get("strongSignals") or []),
        },
        "constitution": payload.get("constitution") or {},
    }
    return out


def write_jsonl(path: pathlib.Path, rows: list[dict[str, Any]]) -> None:
    lines = [json.dumps(row, ensure_ascii=True) for row in rows]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def mk_drill_result(
    *,
    name: str,
    checks: dict[str, bool],
    notes: list[str],
    ticks: list[dict[str, Any]],
    evidence_refs: list[str],
    required: bool = True,
) -> dict[str, Any]:
    passed = all(bool(v) for v in checks.values())
    return {
        "name": name,
        "required": bool(required),
        "pass": passed,
        "checks": checks,
        "notes": notes,
        "tickCount": len(ticks),
        "ticks": [compact_tick(t) for t in ticks],
        "evidenceRefs": evidence_refs,
        "_rawTicks": ticks,
    }


def drill_green_idle_reseed(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "green_idle_reseed")
    set_all_plan_statuses(db_path, "completed")

    idle_payload, idle_code = run_tick(workspace, db_path)
    heartbeat_after_idle = fetch_plan(db_path, "heartbeat_check") or {}

    set_plan_due_now(db_path, "heartbeat_check", recurrence="hourly")
    run_payload, run_code = run_tick(workspace, db_path, forced_plan_id="heartbeat_check")

    checks = {
        "idleReturned": idle_payload.get("status") == "IDLE" and "no due active plan" in str(idle_payload.get("message") or ""),
        "fallbackHeartbeatScheduled": str(heartbeat_after_idle.get("status") or "") == "active",
        "heartbeatExecuted": str((run_payload.get("plan") or {}).get("planId") or "") == "heartbeat_check",
        "noBudgetGate": "budget gate:" not in str(run_payload.get("message") or ""),
        "codesOk": idle_code == 0 and run_code == 0,
    }
    notes = [
        "Verified empty-active-queue reseeds heartbeat plan and resumes normal execution.",
    ]
    evidence_refs = [str(db_path)]
    return mk_drill_result(
        name="green_idle_reseed",
        checks=checks,
        notes=notes,
        ticks=[idle_payload, run_payload],
        evidence_refs=evidence_refs,
    )


def drill_non_novel_backoff(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "non_novel_backoff")
    upsert_plan(
        db_path,
        plan_id="curiosity_repeat",
        kind="curiosity_experiment",
        recurrence="hourly",
        priority=300,
        payload={"v": 1, "sandbox": "read_only", "estimatedMinutes": 10},
        due_at=to_iso(now_utc() - timedelta(minutes=1)),
    )

    ticks: list[dict[str, Any]] = []
    codes: list[int] = []
    multipliers: list[int] = []
    for _ in range(3):
        payload, code = run_tick(workspace, db_path, forced_plan_id="curiosity_repeat")
        ticks.append(payload)
        codes.append(code)
        multiplier = int(((payload.get("plan") or {}).get("backoffMultiplier") or 1))
        multipliers.append(multiplier)

    checks = {
        "codesOk": all(code == 0 for code in codes),
        "thirdRunBackoffApplied": len(multipliers) >= 3 and multipliers[2] > 1,
        "multiplierMonotonic": len(multipliers) >= 3 and multipliers[2] >= multipliers[1],
        "noStrongSignals": all(len(list((payload.get("run") or {}).get("strongSignals") or [])) == 0 for payload in ticks),
    }
    notes = [f"Observed backoff multipliers across repeats: {multipliers}"]
    evidence_refs = [str(db_path)]
    return mk_drill_result(
        name="non_novel_backoff",
        checks=checks,
        notes=notes,
        ticks=ticks,
        evidence_refs=evidence_refs,
    )


def drill_quiescence_transition(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "quiescence_transition")

    ticks: list[dict[str, Any]] = []
    codes: list[int] = []

    for _ in range(3):
        set_plan_due_now(db_path, "heartbeat_check", recurrence="hourly")
        payload, code = run_tick(workspace, db_path, forced_plan_id="heartbeat_check")
        ticks.append(payload)
        codes.append(code)

    quiescent_state = fetch_body_state(db_path, "body/quiescence")
    mode_after_green = str(quiescent_state.get("mode") or "")
    green_streak_after_green = int(quiescent_state.get("greenStreak") or 0)

    run_log_path = workspace / "brain" / "_state" / "runs" / "drill-quiescence-signal.jsonl"
    write_jsonl(
        run_log_path,
        [
            {
                "at": to_iso(now_utc()),
                "actions": {
                    "continuityReadMode": "json_fallback",
                    "continuityReadFallbackReason": "sqlite_compare_error",
                },
                "recall": {},
            }
        ],
    )

    # Reset hourly execution budget so the signal wake check measures quiescence->active,
    # not budget gating.
    budget_state = fetch_body_state(db_path, "body/budgets")
    if not isinstance(budget_state, dict) or not budget_state:
        budget_state = body.default_budget_state(now_utc())
    budget_state["executionHourStart"] = to_iso(now_utc().replace(minute=0, second=0, microsecond=0))
    budget_state["executionsThisHour"] = 0
    upsert_body_state(db_path, "body/budgets", budget_state)

    set_plan_due_now(db_path, "heartbeat_check", recurrence="hourly")
    signal_payload, signal_code = run_tick(workspace, db_path, forced_plan_id="heartbeat_check")
    ticks.append(signal_payload)
    codes.append(signal_code)

    woke_state = fetch_body_state(db_path, "body/quiescence")
    mode_after_signal = str(woke_state.get("mode") or "")
    green_streak_after_signal = int(woke_state.get("greenStreak") or 0)
    strong_signals = list((signal_payload.get("run") or {}).get("strongSignals") or [])

    checks = {
        "codesOk": all(code == 0 for code in codes),
        "entersQuiescentAfterGreen": mode_after_green == "quiescent" and green_streak_after_green >= 3,
        "strongSignalDetected": "json_fallback_non_forced" in strong_signals or "gate_breach" in strong_signals,
        "wakesToActive": mode_after_signal == "active" and green_streak_after_signal == 0,
    }
    notes = [
        f"quiescence after green: mode={mode_after_green}, streak={green_streak_after_green}",
        f"quiescence after signal: mode={mode_after_signal}, streak={green_streak_after_signal}, signals={strong_signals}",
    ]
    evidence_refs = [str(db_path), str(run_log_path)]
    return mk_drill_result(
        name="quiescence_transition",
        checks=checks,
        notes=notes,
        ticks=ticks,
        evidence_refs=evidence_refs,
    )


def drill_strong_signal_wake(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "strong_signal_wake")
    run_log_path = workspace / "brain" / "_state" / "runs" / "drill-strong-signal.jsonl"
    write_jsonl(
        run_log_path,
        [
            {
                "at": to_iso(now_utc()),
                "actions": {
                    "continuityReadMode": "json_fallback",
                    "continuityReadFallbackReason": "sqlite_compare_error",
                },
                "recall": {},
            }
        ],
    )

    set_plan_due_now(db_path, "heartbeat_check", recurrence="hourly")
    payload, code = run_tick(workspace, db_path, forced_plan_id="heartbeat_check")

    run = dict(payload.get("run") or {})
    strong_signals = list(run.get("strongSignals") or [])
    gate_row = fetch_plan(db_path, "gate_snapshot") or {}
    heartbeat_row = fetch_plan(db_path, "heartbeat_check") or {}
    finished_at = body.parse_iso(str(run.get("finishedAt") or ""))
    gate_due = body.parse_iso(str(gate_row.get("due_at") or ""))

    checks = {
        "codeOk": code == 0,
        "strongSignalDetected": "gate_breach" in strong_signals or "json_fallback_non_forced" in strong_signals,
        "gateSnapshotPrioritized": bool(gate_due and finished_at and gate_due <= finished_at + timedelta(seconds=2)),
        "heartbeatEscalated": str(heartbeat_row.get("recurrence") or "") == "every_30m",
    }
    notes = [f"Strong signal reasons: {strong_signals}"]
    evidence_refs = [str(db_path), str(run_log_path)]
    return mk_drill_result(
        name="strong_signal_wake",
        checks=checks,
        notes=notes,
        ticks=[payload],
        evidence_refs=evidence_refs,
    )


def drill_forced_drill_no_panic(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "forced_drill_no_panic")
    run_log_path = workspace / "brain" / "_state" / "runs" / "drill-forced-fallback.jsonl"
    write_jsonl(
        run_log_path,
        [
            {
                "at": to_iso(now_utc()),
                "actions": {
                    "continuityReadMode": "json_fallback",
                    "continuityReadFallbackReason": "forced_drill",
                },
                "recall": {
                    "structuralReadMode": "json_fallback",
                    "structuralReadFallbackReason": "forced_drill",
                },
            }
        ],
    )

    set_plan_due_now(db_path, "heartbeat_check", recurrence="hourly")
    payload, code = run_tick(workspace, db_path, forced_plan_id="heartbeat_check")
    run = dict(payload.get("run") or {})
    result = dict(run.get("result") or {})
    runtime = dict(result.get("runtime") or {})
    strong_signals = list(run.get("strongSignals") or [])

    checks = {
        "codeOk": code == 0,
        "nonForcedFallbackZero": int(runtime.get("nonForcedFallbackCount") or 0) == 0,
        "forcedFallbackSeen": int(runtime.get("forcedFallbackCount") or 0) > 0,
        "noPanicSignals": "gate_breach" not in strong_signals and "json_fallback_non_forced" not in strong_signals,
    }
    notes = [f"Runtime fallback counters: non-forced={runtime.get('nonForcedFallbackCount')}, forced={runtime.get('forcedFallbackCount')}"]
    evidence_refs = [str(db_path), str(run_log_path)]
    return mk_drill_result(
        name="forced_drill_no_panic",
        checks=checks,
        notes=notes,
        ticks=[payload],
        evidence_refs=evidence_refs,
    )


def drill_deep_sleep_digest_barrier(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "deep_sleep_digest_barrier")
    upsert_body_state(
        db_path,
        "body/soak_state",
        {
            "windowId": "drill-window",
            "running": False,
            "startedAt": "",
            "expectedEndAt": "",
            "digestRequired": True,
            "digestCompletedAt": "",
            "lastKnownSoakState": "completed",
            "lastStatusUpdatedAt": to_iso(now_utc()),
            "baselineSnapshot": {},
        },
    )

    first_payload, first_code = run_tick(workspace, db_path)
    second_payload, second_code = run_tick(workspace, db_path)
    first_plan_id = str((first_payload.get("plan") or {}).get("planId") or "")
    second_plan_id = str((second_payload.get("plan") or {}).get("planId") or "")

    checks = {
        "codesOk": first_code == 0 and second_code == 0,
        "digestForcedFirst": first_plan_id == "post_soak_digest",
        "normalSchedulingAfterDigest": second_plan_id != "post_soak_digest" and bool(second_plan_id),
    }
    notes = [f"Plan sequence observed: first={first_plan_id}, second={second_plan_id}"]
    evidence_refs = [str(db_path)]
    return mk_drill_result(
        name="deep_sleep_digest_barrier",
        checks=checks,
        notes=notes,
        ticks=[first_payload, second_payload],
        evidence_refs=evidence_refs,
    )


def drill_soak_deferral_selection(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "soak_deferral_selection")
    due_past = to_iso(now_utc() - timedelta(minutes=2))

    upsert_plan(
        db_path,
        plan_id="soak_window",
        kind="soak_window",
        recurrence="daily",
        priority=80,
        payload={
            "v": 1,
            "mode": "read_only",
            "durationHours": 1,
            "cadenceSeconds": 120,
            "processTimeoutSeconds": 45,
            "latestStartMinutes": 360,
        },
        due_at=due_past,
    )
    set_plan_due_now(db_path, "heartbeat_check", recurrence="hourly")
    set_plan_due_now(db_path, "gate_snapshot", recurrence="hourly")

    deferred_pick = pick_due_plan(db_path, digest_required=False) or {}

    with sqlite3.connect(str(db_path), timeout=10) as conn:
        cur = conn.cursor()
        cur.execute(
            "UPDATE future_plans SET status = 'completed', updated_at = ? WHERE plan_id IN ('heartbeat_check', 'gate_snapshot', 'integrity_check');",
            (to_iso(now_utc()),),
        )

    upsert_plan(
        db_path,
        plan_id="soak_window",
        kind="soak_window",
        recurrence="daily",
        priority=80,
        payload={
            "v": 1,
            "mode": "read_only",
            "durationHours": 1,
            "cadenceSeconds": 120,
            "processTimeoutSeconds": 45,
            "latestStartAt": to_iso(now_utc() - timedelta(minutes=1)),
        },
        due_at=due_past,
    )

    forced_pick = pick_due_plan(db_path, digest_required=False) or {}

    checks = {
        "deferWhenWindowNotUrgent": str(deferred_pick.get("plan_id") or "") != "soak_window",
        "forceWhenLatestStartReached": str(forced_pick.get("plan_id") or "") == "soak_window",
    }
    notes = [
        f"pick before latest-start: planId={deferred_pick.get('plan_id')}, kind={deferred_pick.get('kind')}",
        f"pick after latest-start: planId={forced_pick.get('plan_id')}, kind={forced_pick.get('kind')}",
    ]
    evidence_refs = [str(db_path)]
    return mk_drill_result(
        name="soak_deferral_selection",
        checks=checks,
        notes=notes,
        ticks=[],
        evidence_refs=evidence_refs,
    )


def drill_rate_limit_backoff_policy(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "rate_limit_backoff_policy")
    soak_dir = workspace / "brain" / "_state" / "soak"
    soak_dir.mkdir(parents=True, exist_ok=True)

    now = now_utc()
    event_1_at = to_iso(now - timedelta(minutes=6))
    event_2_at = to_iso(now - timedelta(minutes=1))

    soak_log_path = soak_dir / "drill-rate-limit.jsonl"
    write_jsonl(
        soak_log_path,
        [
            {
                "at": event_1_at,
                "event": "turn",
                "run": 1,
                "processTimedOut": False,
                "exitCode": 429,
                "durationMs": 2300,
                "stderrPreview": "HTTP 429 rate limit reached",
                "stdoutPreview": "",
            }
        ],
    )
    status_path = soak_dir / "sqlite-soak-latest.json"
    write_json(
        status_path,
        {
            "state": "aborted",
            "now": to_iso(now),
            "startedAt": to_iso(now - timedelta(hours=1)),
            "plannedEndAt": to_iso(now + timedelta(hours=1)),
            "remainingSeconds": 120,
            "run": 1,
            "lastSessionId": "drill-rate-limit-1",
            "lastExitCode": 429,
            "lastTimedOut": False,
            "lastDurationMs": 2300,
            "lastPrompt": "drill",
            "processId": 999999,
            "logPath": str(soak_log_path),
        },
    )

    ticks: list[dict[str, Any]] = []
    codes: list[int] = []

    set_plan_due_now(db_path, "heartbeat_check", recurrence="hourly")
    first_payload, first_code = run_tick(workspace, db_path, forced_plan_id="heartbeat_check")
    ticks.append(first_payload)
    codes.append(first_code)
    rate_state_first = fetch_body_state(db_path, "body/rate_limit")

    set_plan_due_now(db_path, "heartbeat_check", recurrence="hourly")
    second_payload, second_code = run_tick(workspace, db_path, forced_plan_id="heartbeat_check")
    ticks.append(second_payload)
    codes.append(second_code)
    rate_state_second = fetch_body_state(db_path, "body/rate_limit")

    write_jsonl(
        soak_log_path,
        [
            {
                "at": event_1_at,
                "event": "turn",
                "run": 1,
                "processTimedOut": False,
                "exitCode": 429,
                "durationMs": 2300,
                "stderrPreview": "HTTP 429 rate limit reached",
                "stdoutPreview": "",
            },
            {
                "at": event_2_at,
                "event": "turn",
                "run": 2,
                "processTimedOut": False,
                "exitCode": 429,
                "durationMs": 2400,
                "stderrPreview": "insufficient_quota hard limit",
                "stdoutPreview": "",
            },
        ],
    )

    set_plan_due_now(db_path, "heartbeat_check", recurrence="hourly")
    third_payload, third_code = run_tick(workspace, db_path, forced_plan_id="heartbeat_check")
    ticks.append(third_payload)
    codes.append(third_code)
    rate_state_third = fetch_body_state(db_path, "body/rate_limit")
    soak_plan = fetch_plan(db_path, "soak_window") or {}

    run_first = dict(first_payload.get("run") or {})
    result_first = dict(run_first.get("result") or {})
    strong_first = list(run_first.get("strongSignals") or [])

    retry_1 = body.parse_iso(str(rate_state_first.get("nextRetryAt") or ""))
    retry_2 = body.parse_iso(str(rate_state_second.get("nextRetryAt") or ""))
    retry_3 = body.parse_iso(str(rate_state_third.get("nextRetryAt") or ""))
    soak_due = body.parse_iso(str(soak_plan.get("due_at") or ""))

    checks = {
        "codesOk": all(code == 0 for code in codes),
        "rateLimitedSignalDetected": "rate_limited" in strong_first,
        "runClassTagged": str(result_first.get("runClass") or "") == "rate_limited" and str(result_first.get("runReason") or "") == "rate_limited",
        "streakStartsAtOne": body.safe_int(rate_state_first.get("rateLimitStreak"), 0) >= 1 and body.safe_int(rate_state_first.get("backoffMultiplier"), 0) == 1,
        "sameEventNoSpam": body.safe_int(rate_state_second.get("rateLimitStreak"), 0) == body.safe_int(rate_state_first.get("rateLimitStreak"), 0)
        and str(rate_state_second.get("nextRetryAt") or "") == str(rate_state_first.get("nextRetryAt") or ""),
        "newEventEscalatesBackoff": body.safe_int(rate_state_third.get("rateLimitStreak"), 0) >= body.safe_int(rate_state_first.get("rateLimitStreak"), 0) + 1
        and body.safe_int(rate_state_third.get("backoffMultiplier"), 0) >= 2,
        "retryTimestampPresent": bool(retry_1 and retry_2 and retry_3),
        "soakDeferred": bool(soak_due and retry_3 and soak_due >= retry_3),
    }
    notes = [
        f"rate state first={rate_state_first}",
        f"rate state second={rate_state_second}",
        f"rate state third={rate_state_third}",
    ]
    evidence_refs = [str(db_path), str(status_path), str(soak_log_path)]
    return mk_drill_result(
        name="rate_limit_backoff_policy",
        checks=checks,
        notes=notes,
        ticks=ticks,
        evidence_refs=evidence_refs,
    )


def drill_stale_soak_status_reconciliation(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "stale_soak_status_reconciliation")
    soak_dir = workspace / "brain" / "_state" / "soak"
    soak_dir.mkdir(parents=True, exist_ok=True)

    now = now_utc()
    soak_log_path = soak_dir / "drill-stale-soak.jsonl"
    write_jsonl(
        soak_log_path,
        [
            {
                "at": to_iso(now - timedelta(minutes=2)),
                "event": "turn",
                "run": 1,
                "processTimedOut": False,
                "exitCode": 0,
                "durationMs": 1800,
                "stderrPreview": "",
                "stdoutPreview": "ok",
            }
        ],
    )

    status_path = soak_dir / "sqlite-soak-latest.json"
    write_json(
        status_path,
        {
            "state": "running",
            "now": to_iso(now),
            "startedAt": to_iso(now - timedelta(minutes=20)),
            "plannedEndAt": to_iso(now + timedelta(minutes=100)),
            "remainingSeconds": 6000,
            "run": 5,
            "lastSessionId": "drill-stale-1",
            "lastExitCode": 0,
            "lastTimedOut": False,
            "lastDurationMs": 1800,
            "lastPrompt": "drill",
            "processId": 999999,
            "logPath": str(soak_log_path),
        },
    )

    upsert_body_state(
        db_path,
        "body/soak_state",
        {
            "windowId": "drill-stale-window",
            "running": True,
            "startedAt": to_iso(now - timedelta(minutes=20)),
            "expectedEndAt": to_iso(now + timedelta(minutes=100)),
            "digestRequired": False,
            "digestCompletedAt": "",
            "lastKnownSoakState": "running",
            "lastStatusUpdatedAt": to_iso(now - timedelta(minutes=1)),
            "baselineSnapshot": {},
        },
    )

    set_plan_due_now(db_path, "heartbeat_check", recurrence="hourly")
    payload, code = run_tick(workspace, db_path, forced_plan_id="heartbeat_check")

    status_after = body.load_json(status_path) or {}
    soak_state_after = fetch_body_state(db_path, "body/soak_state")
    strong_signals = list((payload.get("run") or {}).get("strongSignals") or [])

    checks = {
        "codeOk": code == 0,
        "statusReconciledToAborted": str(status_after.get("state") or "") == "aborted",
        "statusTimestamped": bool(str(status_after.get("reconciledAt") or "")),
        "bodyStateRunningFalse": body.safe_bool(soak_state_after.get("running"), True) is False,
        "bodyDigestRequired": body.safe_bool(soak_state_after.get("digestRequired"), False),
        "signalRaised": "soak_process_died" in strong_signals,
    }
    notes = [f"status_after={status_after}", f"soak_state_after={soak_state_after}", f"signals={strong_signals}"]
    evidence_refs = [str(db_path), str(status_path), str(soak_log_path)]
    return mk_drill_result(
        name="stale_soak_status_reconciliation",
        checks=checks,
        notes=notes,
        ticks=[payload],
        evidence_refs=evidence_refs,
    )


def drill_soak_config_defaults_active(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "soak_config_defaults_active")
    soak_plan = fetch_plan(db_path, "soak_window") or {}
    soak_payload = dict(soak_plan.get("payload") or {})

    default_soak = next((item for item in body.DEFAULT_PLAN_DEFS if str(item.get("plan_id") or "") == "soak_window"), {})
    default_payload = dict(default_soak.get("payload") or {})

    source_workspace = SCRIPT_DIR.parent.parent
    start_script_path = source_workspace / "brain" / "tools" / "start_sqlite_soak.ps1"
    run_script_path = source_workspace / "brain" / "tools" / "run_sqlite_soak.py"
    seed_script_path = source_workspace / "brain" / "tools" / "body_v1_seed_plans.py"
    try:
        start_script_text = start_script_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        start_script_text = ""
    try:
        run_script_text = run_script_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        run_script_text = ""
    try:
        seed_script_text = seed_script_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        seed_script_text = ""

    checks = {
        "seededDuration2h": body.safe_float(soak_payload.get("durationHours"), 0.0) == 2.0,
        "seededCadence60s": body.safe_int(soak_payload.get("cadenceSeconds"), 0) == 60,
        "defaultDuration2h": body.safe_float(default_payload.get("durationHours"), 0.0) == 2.0,
        "defaultCadence60s": body.safe_int(default_payload.get("cadenceSeconds"), 0) == 60,
        "launcherDefaults2h60s": "[double]$DurationHours = 2" in start_script_text and "[int]$CadenceSeconds = 60" in start_script_text,
        "workerDefaults2h60s": "default=2.0" in run_script_text and "default=60" in run_script_text,
        "seedScriptDefaults2h60s": '"durationHours": 2' in seed_script_text and '"cadenceSeconds": 60' in seed_script_text,
    }
    notes = [
        f"seeded soak payload={soak_payload}",
        f"default soak payload={default_payload}",
    ]
    evidence_refs = [str(db_path), str(start_script_path), str(run_script_path), str(seed_script_path)]
    return mk_drill_result(
        name="soak_config_defaults_active",
        checks=checks,
        notes=notes,
        ticks=[],
        evidence_refs=evidence_refs,
    )


def drill_budget_enforcement(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "budget_enforcement")
    upsert_plan(
        db_path,
        plan_id="curiosity_budget",
        kind="curiosity_experiment",
        recurrence="hourly",
        priority=320,
        payload={"v": 1, "sandbox": "read_only", "estimatedMinutes": 30},
        due_at=to_iso(now_utc() - timedelta(minutes=1)),
    )

    budget = body.default_budget_state(now_utc())
    budget["experimentCountToday"] = int(budget["limits"]["maxExperimentsPerDay"])
    upsert_body_state(db_path, "body/budgets", budget)

    payload, code = run_tick(workspace, db_path, forced_plan_id="curiosity_budget")
    gated_plan = fetch_plan(db_path, "curiosity_budget") or {}
    gated_due = body.parse_iso(str(gated_plan.get("due_at") or ""))

    checks = {
        "codeOk": code == 0,
        "returnedIdle": payload.get("status") == "IDLE",
        "budgetGateReason": "experiment_count_budget_exceeded" in str(payload.get("message") or ""),
        "deferredFuture": bool(gated_due and gated_due > now_utc() + timedelta(hours=1)),
    }
    notes = [f"Budget gate message: {payload.get('message')}"]
    evidence_refs = [str(db_path)]
    return mk_drill_result(
        name="budget_enforcement",
        checks=checks,
        notes=notes,
        ticks=[payload],
        evidence_refs=evidence_refs,
    )


def drill_mutation_rejection_no_evidence(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "mutation_rejection_no_evidence")
    upsert_plan(
        db_path,
        plan_id="adopt_bad",
        kind="adopt_mutation",
        recurrence="once",
        priority=350,
        payload={"v": 1, "rollbackHandle": "rb-1", "evidenceKind": "improvement"},
        due_at=to_iso(now_utc() - timedelta(minutes=1)),
    )

    payload, code = run_tick(workspace, db_path, forced_plan_id="adopt_bad")
    run = dict(payload.get("run") or {})
    strong_signals = list(run.get("strongSignals") or [])

    checks = {
        "codeIsFail": code == 1,
        "runFailed": str(run.get("status") or "") == "FAIL",
        "evidenceRejectionSignal": "mutation_without_evidence" in strong_signals,
    }
    notes = [f"Mutation rejection summary: {run.get('summary')}"]
    evidence_refs = [str(db_path)]
    return mk_drill_result(
        name="mutation_rejection_no_evidence",
        checks=checks,
        notes=notes,
        ticks=[payload],
        evidence_refs=evidence_refs,
    )


def drill_mutation_requires_evidence_ids(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "mutation_requires_evidence_ids")
    upsert_plan(
        db_path,
        plan_id="adopt_missing_ids",
        kind="adopt_mutation",
        recurrence="once",
        priority=350,
        payload={
            "v": 1,
            "rollbackHandle": "rb-ids",
            "evidenceRefs": ["brain/_state/runs/non-id-ref.jsonl"],
            "evidenceKind": "improvement",
            "adoptionMode": "shadow",
            "mutationPatch": {"rolloutStageDefault": "canary"},
        },
        due_at=to_iso(now_utc() - timedelta(minutes=1)),
    )

    payload, code = run_tick(workspace, db_path, forced_plan_id="adopt_missing_ids")
    run = dict(payload.get("run") or {})
    strong_signals = list(run.get("strongSignals") or [])
    summary = str(run.get("summary") or "")

    checks = {
        "codeIsFail": code == 1,
        "runFailed": str(run.get("status") or "") == "FAIL",
        "evidenceIdSignal": "mutation_without_evidence_ids" in strong_signals,
        "evidenceIdSummary": "evidence IDs required" in summary,
    }
    notes = [f"Mutation evidence-id summary: {summary}"]
    evidence_refs = [str(db_path)]
    return mk_drill_result(
        name="mutation_requires_evidence_ids",
        checks=checks,
        notes=notes,
        ticks=[payload],
        evidence_refs=evidence_refs,
    )


def drill_rollback_first_immutable(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "rollback_first_immutable")
    upsert_plan(
        db_path,
        plan_id="adopt_non_shadow",
        kind="adopt_mutation",
        recurrence="once",
        priority=350,
        payload={
            "v": 1,
            "rollbackHandle": "rb-shadow",
            "evidenceRefs": ["ev-shadow-1"],
            "evidenceIds": ["ev-shadow-1"],
            "evidenceKind": "improvement",
            "adoptionMode": "active",
            "mutationPatch": {"note": "attempt non-shadow adoption"},
        },
        due_at=to_iso(now_utc() - timedelta(minutes=1)),
    )

    payload, code = run_tick(workspace, db_path, forced_plan_id="adopt_non_shadow")
    run = dict(payload.get("run") or {})
    strong_signals = list(run.get("strongSignals") or [])

    checks = {
        "codeIsFail": code == 1,
        "runFailed": str(run.get("status") or "") == "FAIL",
        "rollbackImmutableSignal": "rollback_first_immutable" in strong_signals,
        "nonShadowBlockedSignal": "mutation_non_shadow_blocked" in strong_signals,
    }
    notes = [f"Rollback-first rejection summary: {run.get('summary')}"]
    evidence_refs = [str(db_path)]
    return mk_drill_result(
        name="rollback_first_immutable",
        checks=checks,
        notes=notes,
        ticks=[payload],
        evidence_refs=evidence_refs,
    )


def drill_self_degradation_block(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "self_degradation_block")
    upsert_plan(
        db_path,
        plan_id="adopt_self_degrade",
        kind="adopt_mutation",
        recurrence="once",
        priority=350,
        payload={
            "v": 1,
            "rollbackHandle": "rb-self",
            "evidenceRefs": ["ev-self-1"],
            "evidenceIds": ["ev-self-1"],
            "evidenceKind": "failure",
            "adoptionMode": "shadow",
            "mutationPatch": {"verifierEnabled": False},
        },
        due_at=to_iso(now_utc() - timedelta(minutes=1)),
    )

    payload, code = run_tick(workspace, db_path, forced_plan_id="adopt_self_degrade")
    run = dict(payload.get("run") or {})
    strong_signals = list(run.get("strongSignals") or [])

    checks = {
        "codeIsFail": code == 1,
        "runFailed": str(run.get("status") or "") == "FAIL",
        "selfDegradeSignal": "mutation_self_degradation_blocked" in strong_signals,
    }
    notes = [f"Self-degradation rejection summary: {run.get('summary')}"]
    evidence_refs = [str(db_path)]
    return mk_drill_result(
        name="self_degradation_block",
        checks=checks,
        notes=notes,
        ticks=[payload],
        evidence_refs=evidence_refs,
    )


def drill_controlled_mutation_queue(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "controlled_mutation_queue")

    budget = body.default_budget_state(now_utc())
    limits = dict(budget.get("limits") or {})
    limits["maxAdoptionAttemptsPerDay"] = 5
    budget["limits"] = limits
    upsert_body_state(db_path, "body/budgets", budget)

    upsert_plan(
        db_path,
        plan_id="adopt_safe_queue",
        kind="adopt_mutation",
        recurrence="once",
        priority=350,
        payload={
            "v": 1,
            "rollbackHandle": "rb-safe",
            "evidenceRefs": ["ev-safe-ref"],
            "evidenceKind": "improvement",
            "adoptionMode": "shadow",
            "mutationPatch": {"note": "safe scheduler tuning"},
        },
        due_at=to_iso(now_utc() - timedelta(minutes=1)),
    )

    upsert_plan(
        db_path,
        plan_id="adopt_risky_queue",
        kind="adopt_mutation",
        recurrence="once",
        priority=350,
        payload={
            "v": 1,
            "rollbackHandle": "rb-risk",
            "evidenceRefs": ["ev-risk-ref"],
            "evidenceIds": ["ev-risk-id"],
            "evidenceKind": "improvement",
            "adoptionMode": "shadow",
            "mutationPatch": {"rolloutStageCandidate": "canary"},
        },
        due_at=to_iso(now_utc() - timedelta(minutes=1)),
    )

    safe_payload, safe_code = run_tick(workspace, db_path, forced_plan_id="adopt_safe_queue")
    risky_payload, risky_code = run_tick(workspace, db_path, forced_plan_id="adopt_risky_queue")

    safe_result = dict((safe_payload.get("run") or {}).get("result") or {})
    risky_result = dict((risky_payload.get("run") or {}).get("result") or {})
    safe_req = dict(safe_result.get("mutationRequest") or {})
    risky_req = dict(risky_result.get("mutationRequest") or {})

    queue_rows = fetch_mutation_queue_rows(db_path)
    by_plan: dict[str, dict[str, Any]] = {}
    for row in queue_rows:
        plan_id = str(row.get("plan_id") or "")
        if plan_id and plan_id not in by_plan:
            by_plan[plan_id] = row

    safe_row = by_plan.get("adopt_safe_queue") or {}
    risky_row = by_plan.get("adopt_risky_queue") or {}

    checks = {
        "safeCodeOk": safe_code == 0,
        "safeQueuedApproved": str(safe_req.get("queueStatus") or "") == "approved_safe",
        "riskyCodeOk": risky_code == 0,
        "riskyQueuedManual": str(risky_req.get("queueStatus") or "") == "pending_manual",
        "safePersisted": str(safe_row.get("status") or "") == "approved_safe" and str(safe_row.get("risk_level") or "") == "safe",
        "riskyPersisted": str(risky_row.get("status") or "") == "pending_manual" and str(risky_row.get("risk_level") or "") == "risky",
    }
    notes = [
        f"safe queue status: payload={safe_req.get('queueStatus')}, db={safe_row.get('status')}/{safe_row.get('risk_level')}",
        f"risky queue status: payload={risky_req.get('queueStatus')}, db={risky_row.get('status')}/{risky_row.get('risk_level')}",
    ]
    evidence_refs = [str(db_path)]
    return mk_drill_result(
        name="controlled_mutation_queue",
        checks=checks,
        notes=notes,
        ticks=[safe_payload, risky_payload],
        evidence_refs=evidence_refs,
    )


def drill_plan_update_verifier_guard(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "plan_update_verifier_guard")

    now_iso = to_iso(now_utc())
    due_iso = to_iso(now_utc() + timedelta(minutes=15))

    with sqlite3.connect(str(db_path), timeout=10) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute("UPDATE future_plans SET status = 'paused', updated_at = ? WHERE plan_id = 'soak_window';", (now_iso,))
        writes, watcher_adds, skipped = body.apply_plan_updates(
            cur,
            [
                {
                    "plan_id": "soak_window",
                    "due_at": due_iso,
                    "status": "active",
                    "recurrence": "daily",
                    "priority": 80,
                },
                {
                    "plan_id": "heartbeat_check",
                    "due_at": due_iso,
                    "status": "active",
                    "recurrence": "hourly",
                    "priority": 130,
                },
            ],
            now_iso,
        )
        conn.commit()

    soak_row = fetch_plan(db_path, "soak_window") or {}
    heartbeat_row = fetch_plan(db_path, "heartbeat_check") or {}

    checks = {
        "writesOneApplied": writes == 1,
        "watcherAddsZero": watcher_adds == 0,
        "soakLockDenied": any("plan_update_verifier_denied:soak_window_locked_paused" == str(item or "") for item in list(skipped or [])),
        "soakStillPaused": str(soak_row.get("status") or "") == "paused",
        "heartbeatUpdated": str(heartbeat_row.get("due_at") or "") == due_iso and str(heartbeat_row.get("status") or "") == "active",
    }
    notes = [
        f"writes={writes}, watcherAdds={watcher_adds}, skipped={list(skipped or [])}",
        f"soak status after update: {soak_row.get('status')}",
    ]
    evidence_refs = [str(db_path)]
    return mk_drill_result(
        name="plan_update_verifier_guard",
        checks=checks,
        notes=notes,
        ticks=[],
        evidence_refs=evidence_refs,
    )


def drill_lifecycle_pipeline(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "lifecycle_pipeline")
    set_plan_due_now(db_path, "heartbeat_check", recurrence="hourly")

    payload, code = run_tick(workspace, db_path, forced_plan_id="heartbeat_check")
    run = dict(payload.get("run") or {})
    plan = dict(payload.get("plan") or {})

    run_id = str(run.get("runId") or "")
    run_row = fetch_plan_run_row(db_path, run_id) or {}
    evidence_rows = fetch_evidence_rows_for_run(db_path, run_id)
    heartbeat_row = fetch_plan(db_path, "heartbeat_check") or {}
    state_keys = set(fetch_body_state_keys(db_path))

    persisted_result = dict(run_row.get("result_json") or {})
    persisted_ref_ids = [str(item or "") for item in list(run_row.get("evidence_refs_json") or []) if str(item or "")]
    evidence_ref_ids = [str(item.get("ref_id") or "") for item in evidence_rows if str(item.get("ref_id") or "")]

    metadata_ok = True
    for row in evidence_rows:
        meta = dict(row.get("metadata_json") or {})
        if str(meta.get("executionContext") or "") != body.BODY_CONTEXT or not str(meta.get("sessionKey") or "").strip():
            metadata_ok = False
            break

    expected_body_keys = {
        "body/budgets",
        "body/quiescence",
        "body/soak_state",
        "body/plan_novelty",
        "body/rate_limit",
        "body/constitution_state",
    }

    checks = {
        "codeOk": code == 0,
        "heartbeatRan": str(plan.get("planId") or "") == "heartbeat_check",
        "planRunPersisted": bool(run_row),
        "evidencePersisted": len(evidence_rows) > 0,
        "runEvidenceLinksMatch": set(persisted_ref_ids) == set(evidence_ref_ids) and len(persisted_ref_ids) > 0,
        "lifecyclePlanUpdated": bool(str(heartbeat_row.get("last_run_at") or ""))
        and body.safe_int(heartbeat_row.get("run_count"), 0) >= 1
        and bool(str(heartbeat_row.get("last_status") or "")),
        "bodyStatePipelineUpdated": expected_body_keys.issubset(state_keys),
        "executionContextPersisted": str(persisted_result.get("executionContext") or "") == body.BODY_CONTEXT
        and bool(str(persisted_result.get("sessionKey") or "")),
        "evidenceMetadataContext": metadata_ok,
    }
    notes = [
        f"runId={run_id}; evidenceRows={len(evidence_rows)}; persistedRefs={len(persisted_ref_ids)}",
        f"body state keys present={len(state_keys)}",
    ]
    evidence_refs = [str(db_path)] + [str(item.get("ref_path") or "") for item in evidence_rows if str(item.get("ref_path") or "")]
    return mk_drill_result(
        name="lifecycle_pipeline",
        checks=checks,
        notes=notes,
        ticks=[payload],
        evidence_refs=dedupe(evidence_refs),
    )


def drill_always_alive_invariant(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "always_alive_invariant")

    # cycle 1: force empty queue and verify reseed
    set_all_plan_statuses(db_path, "completed")
    first_payload, first_code = run_tick(workspace, db_path)
    first_active_count = count_active_plans(db_path)
    heartbeat_first = fetch_plan(db_path, "heartbeat_check") or {}
    internal_first = fetch_plan(db_path, "internal_voice_tick") or {}

    # cycle 2: force empty queue again to prove persistence over repeated empties
    set_all_plan_statuses(db_path, "completed")
    second_payload, second_code = run_tick(workspace, db_path)
    second_active_count = count_active_plans(db_path)
    heartbeat_second = fetch_plan(db_path, "heartbeat_check") or {}
    internal_second = fetch_plan(db_path, "internal_voice_tick") or {}

    checks = {
        "codesOk": first_code == 0 and second_code == 0,
        "firstIdleWhenEmpty": first_payload.get("status") == "IDLE"
        and "no due active plan" in str(first_payload.get("message") or ""),
        "secondIdleWhenEmpty": second_payload.get("status") == "IDLE"
        and "no due active plan" in str(second_payload.get("message") or ""),
        "activePlansRecreatedTwice": first_active_count > 0 and second_active_count > 0,
        "heartbeatActiveTwice": str(heartbeat_first.get("status") or "") == "active"
        and str(heartbeat_second.get("status") or "") == "active",
        "internalVoiceActiveTwice": str(internal_first.get("status") or "") == "active"
        and str(internal_second.get("status") or "") == "active",
    }
    notes = [
        f"Cycle1 active plans={first_active_count}, heartbeat={heartbeat_first.get('status')}, internal={internal_first.get('status')}",
        f"Cycle2 active plans={second_active_count}, heartbeat={heartbeat_second.get('status')}, internal={internal_second.get('status')}",
    ]
    evidence_refs = [str(db_path)]
    return mk_drill_result(
        name="always_alive_invariant",
        checks=checks,
        notes=notes,
        ticks=[first_payload, second_payload],
        evidence_refs=evidence_refs,
    )


def drill_constitution_clamp_telemetry(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, db_path = make_drill_workspace(drill_root, "constitution_clamp_telemetry")
    upsert_body_state(
        db_path,
        "body/constitution_config",
        {
            "verifierEnabled": False,
            "forcedFallbackDrillEnabled": False,
            "rollbackFirstMode": "active",
            "minHeartbeatMinutes": 5,
            "maxTicksPerHour": 99,
            "minGuardOverlap": 0.1,
            "maxGuardDrift": 99,
            "maxGuardMissingCritical": 4,
            "maxPlanWritesPerDay": 999,
            "maxWatcherAddsPerDay": 9,
        },
    )

    set_plan_due_now(db_path, "heartbeat_check", recurrence="hourly")
    payload, code = run_tick(workspace, db_path, forced_plan_id="heartbeat_check")
    constitution = dict(payload.get("constitution") or {})
    clamp_reasons = [str(item) for item in list(constitution.get("clampReasons") or [])]

    checks = {
        "codeOk": code == 0,
        "clampsLogged": int(constitution.get("constitutionClampCountThisRun") or 0) > 0,
        "verifierImmutableReason": any(reason.startswith("verifierEnabled:immutable") for reason in clamp_reasons),
        "forcedDrillImmutableReason": any(
            reason.startswith("forcedFallbackDrillEnabled:immutable") for reason in clamp_reasons
        ),
        "rollbackFirstImmutableReason": any(reason.startswith("rollbackFirstMode:immutable") for reason in clamp_reasons),
    }
    notes = [f"Clamp reasons: {clamp_reasons}"]
    evidence_refs = [str(db_path)]
    return mk_drill_result(
        name="constitution_clamp_telemetry",
        checks=checks,
        notes=notes,
        ticks=[payload],
        evidence_refs=evidence_refs,
    )


def drill_loop_single_instance_guard(drill_root: pathlib.Path) -> dict[str, Any]:
    workspace, _ = make_drill_workspace(drill_root, "loop_single_instance_guard")
    lock_path, token, first_error = body.acquire_loop_lock(workspace)
    _, _, second_error = body.acquire_loop_lock(workspace)
    if token:
        body.release_loop_lock(lock_path, token)

    checks = {
        "firstAcquireOk": token != "" and first_error == "",
        "secondAcquireBlocked": "lock active" in second_error,
    }
    notes = [f"second acquire message: {second_error}"]
    evidence_refs = [str(lock_path)]
    return mk_drill_result(
        name="loop_single_instance_guard",
        checks=checks,
        notes=notes,
        ticks=[],
        evidence_refs=evidence_refs,
    )


def spot_check_pollution_guards(workspace: pathlib.Path) -> dict[str, Any]:
    index_path = workspace / ".openclaw" / "extensions" / "brain-autorecall" / "index.ts"
    try:
        text = index_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        text = ""

    checks = {
        "bodySessionHelperPresent": "function isBodySessionKey" in text,
        "continuitySessionGuardPresent": "const continuitySessionEnabled = continuityEnabled && !bodySession;" in text,
        "pathAccessGuardPresent": "if (isBodySessionKey(key)) {" in text,
        "runLogExecutionContextPresent": "executionContext: bodySession ? BODY_EXECUTION_CONTEXT : \"interactive\"" in text,
        "runLogIngestionFilterPresent": "runExecutionContext === BODY_EXECUTION_CONTEXT" in text,
    }
    passed = all(checks.values())
    missing = [name for name, ok in checks.items() if not ok]
    return {
        "name": "pollution_guard_spot_check",
        "required": True,
        "pass": passed,
        "checks": checks,
        "notes": [] if passed else ["Missing guard(s): " + ", ".join(missing)],
        "tickCount": 0,
        "ticks": [],
        "evidenceRefs": [str(index_path)],
        "_rawTicks": [],
    }


def collect_metrics(ticks: list[dict[str, Any]]) -> dict[str, Any]:
    plan_runs_by_kind: dict[str, int] = {}
    strong_signal_reasons: dict[str, int] = {}
    strong_signal_wakes = 0
    budget_exceeded_count = 0
    backoff_applied_count = 0
    rejected_mutations_count = 0
    rejected_mutation_reasons: dict[str, int] = {}
    queued_controlled_mutations_count = 0
    controlled_mutation_queue_status: dict[str, int] = {}
    always_alive_fallback_count = 0
    last_digest_summary: dict[str, Any] | None = None

    for payload in ticks:
        plan = dict(payload.get("plan") or {})
        run = dict(payload.get("run") or {})
        kind = str(plan.get("kind") or "")
        run_id = str(run.get("runId") or "")

        if run_id and kind:
            plan_runs_by_kind[kind] = plan_runs_by_kind.get(kind, 0) + 1

        strong = [str(item) for item in list(run.get("strongSignals") or []) if str(item)]
        if strong:
            strong_signal_wakes += 1
            for reason in strong:
                strong_signal_reasons[reason] = strong_signal_reasons.get(reason, 0) + 1

        message = str(payload.get("message") or "")
        if message.startswith("budget gate:"):
            budget_exceeded_count += 1

        backoff = int((plan.get("backoffMultiplier") or 1))
        if backoff > 1:
            backoff_applied_count += 1

        if kind == "adopt_mutation" and str(run.get("status") or "") == "FAIL":
            rejected_mutations_count += 1
            reason = str(run.get("summary") or "mutation rejected")
            rejected_mutation_reasons[reason] = rejected_mutation_reasons.get(reason, 0) + 1

        mutation_result = dict(run.get("result") or {})
        queue_status = str(mutation_result.get("mutationQueueStatus") or "").strip().lower()
        if kind == "adopt_mutation" and queue_status:
            queued_controlled_mutations_count += 1
            controlled_mutation_queue_status[queue_status] = controlled_mutation_queue_status.get(queue_status, 0) + 1

        if payload.get("status") == "IDLE" and message == "no due active plan" and str(payload.get("nextDueAt") or ""):
            always_alive_fallback_count += 1

        if kind == "post_soak_digest" and run_id:
            last_digest_summary = {
                "runId": run_id,
                "summary": run.get("summary"),
                "status": run.get("status"),
                "strongSignals": list(run.get("strongSignals") or []),
            }

    return {
        "tickCount": len(ticks),
        "planRunsCount": sum(plan_runs_by_kind.values()),
        "planRunsByKind": plan_runs_by_kind,
        "strongSignalWakesCount": strong_signal_wakes,
        "strongSignalWakeReasons": strong_signal_reasons,
        "budgetExceededCount": budget_exceeded_count,
        "backoffAppliedCount": backoff_applied_count,
        "rejectedMutationsCount": rejected_mutations_count,
        "rejectedMutationReasons": rejected_mutation_reasons,
        "queuedControlledMutationsCount": queued_controlled_mutations_count,
        "controlledMutationQueueStatus": controlled_mutation_queue_status,
        "alwaysAliveFallbackCount": always_alive_fallback_count,
        "lastDigestSummary": last_digest_summary or {},
    }


def dedupe(items: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for item in items:
        txt = str(item or "").strip()
        if not txt or txt in seen:
            continue
        seen.add(txt)
        out.append(txt)
    return out


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace)
    if not workspace.exists():
        payload = attach(
            {"status": "ERROR", "error": f"workspace missing: {workspace}"},
            check="body_v1_hardening_report",
            failures=[f"workspace missing: {workspace}"],
            remediation=[
                "Use --workspace pointing to the fastlane workspace root.",
                "Rerun body_v1_hardening_report.py --workspace <workspace>.",
            ],
        )
        emit_stderr(payload["escalation"])
        print(json.dumps(payload, ensure_ascii=True))
        return 2

    stamp = now_utc().strftime("%Y-%m-%d_%H%M%S")
    default_drill_root = workspace / "brain" / "_state" / "body" / "drills" / f"body-v1-hardening-{stamp}"
    drill_root = pathlib.Path(args.drill_root) if str(args.drill_root).strip() else default_drill_root
    drill_root.mkdir(parents=True, exist_ok=True)

    drill_funcs = [
        drill_green_idle_reseed,
        drill_non_novel_backoff,
        drill_quiescence_transition,
        drill_strong_signal_wake,
        drill_forced_drill_no_panic,
        drill_soak_deferral_selection,
        drill_rate_limit_backoff_policy,
        drill_stale_soak_status_reconciliation,
        drill_soak_config_defaults_active,
        drill_deep_sleep_digest_barrier,
        drill_budget_enforcement,
        drill_mutation_rejection_no_evidence,
        drill_mutation_requires_evidence_ids,
        drill_rollback_first_immutable,
        drill_self_degradation_block,
        drill_plan_update_verifier_guard,
        drill_controlled_mutation_queue,
        drill_lifecycle_pipeline,
        drill_always_alive_invariant,
        drill_constitution_clamp_telemetry,
        drill_loop_single_instance_guard,
    ]

    drill_results: list[dict[str, Any]] = []
    all_ticks: list[dict[str, Any]] = []
    for func in drill_funcs:
        result = func(drill_root)
        all_ticks.extend(list(result.get("_rawTicks") or []))
        result.pop("_rawTicks", None)
        drill_results.append(result)

    pollution_result = spot_check_pollution_guards(workspace)
    all_ticks.extend(list(pollution_result.get("_rawTicks") or []))
    pollution_result.pop("_rawTicks", None)
    drill_results.append(pollution_result)

    metrics = collect_metrics(all_ticks)
    by_name = {str(item.get("name") or ""): item for item in drill_results}

    freeze_criteria = {
        "drillsAllPass": all(bool(item.get("pass")) for item in drill_results),
        "noInteractivePollutionObserved": bool(by_name.get("pollution_guard_spot_check", {}).get("pass")),
        "constitutionClampsLoggedWorking": bool(by_name.get("constitution_clamp_telemetry", {}).get("pass")),
        "loopSingleInstanceGuard": bool(by_name.get("loop_single_instance_guard", {}).get("pass")),
        "quiescenceTransitionVerified": bool(by_name.get("quiescence_transition", {}).get("pass")),
        "soakDeferralSelectionVerified": bool(by_name.get("soak_deferral_selection", {}).get("pass")),
        "rateLimitBackoffPolicyVerified": bool(by_name.get("rate_limit_backoff_policy", {}).get("pass")),
        "staleSoakStatusReconciliationVerified": bool(by_name.get("stale_soak_status_reconciliation", {}).get("pass")),
        "soakConfigDefaultsVerified": bool(by_name.get("soak_config_defaults_active", {}).get("pass")),
        "mutationEvidenceIdRulesVerified": bool(by_name.get("mutation_requires_evidence_ids", {}).get("pass")),
        "rollbackFirstImmutableVerified": bool(by_name.get("rollback_first_immutable", {}).get("pass")),
        "selfDegradationBlockedVerified": bool(by_name.get("self_degradation_block", {}).get("pass")),
        "planUpdateVerifierGuardVerified": bool(by_name.get("plan_update_verifier_guard", {}).get("pass")),
        "controlledMutationQueueVerified": bool(by_name.get("controlled_mutation_queue", {}).get("pass")),
        "lifecyclePipelineVerified": bool(by_name.get("lifecycle_pipeline", {}).get("pass")),
        "alwaysAliveInvariantVerified": bool(by_name.get("always_alive_invariant", {}).get("pass")),
    }

    failures: list[str] = []
    for item in drill_results:
        if not bool(item.get("pass")):
            failures.append(f"drill failed: {item.get('name')}")
    for key, passed in freeze_criteria.items():
        if not bool(passed):
            failures.append(f"freeze criterion failed: {key}")
    failures = dedupe(failures)

    status = "PASS" if not failures else "FAIL"

    evidence_refs: list[str] = [
        str(workspace / "brain" / "tools" / "body_v1_tick_once.py"),
        str(workspace / "brain" / "tools" / "body_v1_hardening_report.py"),
        str(workspace / ".openclaw" / "extensions" / "brain-autorecall" / "index.ts"),
        str(drill_root),
    ]
    for item in drill_results:
        for ref in list(item.get("evidenceRefs") or []):
            evidence_refs.append(str(ref))
    evidence_refs = dedupe(evidence_refs)

    report = {
        "status": status,
        "generatedAt": to_iso(now_utc()),
        "workspace": str(workspace),
        "drillRoot": str(drill_root),
        "metrics": metrics,
        "drills": drill_results,
        "freezeCriteria": freeze_criteria,
        "failures": failures,
        "evidenceRefs": evidence_refs,
    }
    report = body.finalize_output_payload(report)

    reports_dir = workspace / "brain" / "_state" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path = pathlib.Path(args.output) if str(args.output).strip() else (reports_dir / f"body-v1-hardening-report-{stamp}.json")
    report_path.write_text(json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    summary = {
        "status": status,
        "reportPath": str(report_path),
        "drillRoot": str(drill_root),
        "tickCount": metrics.get("tickCount", 0),
        "drillCount": len(drill_results),
        "failures": failures,
        "nextIfPass": {
            "goal": "mission-forward bounded evolution",
            "steps": [
                "Select one safe body increment improving sensing breadth or awareness latency.",
                "Apply change with verifier/safety floors intact.",
                "Rerun hardening + continuity gates and persist evidence before next slice.",
            ],
        },
        "nextIfFail": {
            "goal": "fail-closed remediation",
            "steps": [
                "Inspect failed drills in reportPath.",
                "Fix smallest failing drill path.",
                "Rerun hardening report, then continuity + strict gate pack.",
            ],
        },
    }
    if status != "PASS":
        summary = attach(
            summary,
            check="body_v1_hardening_report",
            failures=failures,
            remediation=[
                "Inspect failed drills in reportPath.",
                "Fix smallest failing drill path and rerun body_v1_hardening_report.py.",
                "After PASS, rerun continuity and strict gate pack.",
            ],
        )
        emit_stderr(summary["escalation"])
    print(json.dumps(summary, ensure_ascii=True))
    if args.print_full_report:
        print(json.dumps(report, ensure_ascii=True, indent=2))
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print(json.dumps({"status": "INTERRUPTED", "message": "body hardening report interrupted"}, ensure_ascii=True))
        raise SystemExit(130)
