#!/usr/bin/env python3
"""Focused sleep cadence guard regression selftest."""

from __future__ import annotations

import sqlite3
import tempfile
from datetime import timedelta
from pathlib import Path

import body_v1_tick_once as body
import me_anna_ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def plan_row(cur: sqlite3.Cursor, plan_id: str) -> dict:
    cur.execute(f"{body.PLAN_SELECT} WHERE plan_id = ? LIMIT 1;", (plan_id,))
    return body.row_to_plan(cur.fetchone()) or {}


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    now_dt = me_anna_ctl.parse_iso(now_iso) or me_anna_ctl.now_utc()
    root = Path(tempfile.mkdtemp(prefix="sleep-cadence-guard-"))
    workspace = root / "workspace"
    conn = me_anna_ctl.connect_db(workspace)
    try:
        cur = conn.cursor()
        for sql in body.SQL_STATEMENTS:
            cur.execute(sql)
        writes = body.ensure_default_plans(cur, now_iso)
        expect(writes >= 0, "default plan seed should succeed", failures)

        body.reconcile_sleep_plan_cadence(
            cur,
            now_iso=now_iso,
            sleep_snapshot={"sleeping": True, "currentPosture": "sleep_hibernating"},
        )
        conn.commit()

        heartbeat_plan = plan_row(cur, "heartbeat_check")
        runtime_watch_plan = plan_row(cur, "runtime_watch")
        gateway_watch_plan = plan_row(cur, "gateway_transport_watch")
        continuity_plan = plan_row(cur, "continuity_watch")
        wake_plan = plan_row(cur, "wake_queue_consume")
        gate_snapshot_plan = plan_row(cur, "gate_snapshot")
        internal_plan = plan_row(cur, "internal_voice_tick")

        expect(heartbeat_plan.get("recurrence") == "hourly", "sleep should keep heartbeat_check on cheap sentinel cadence", failures)
        expect(runtime_watch_plan.get("recurrence") == "every_30m", "sleep should keep runtime_watch on cheap sentinel cadence", failures)
        expect(gateway_watch_plan.get("recurrence") == "every_30m", "sleep should keep gateway_transport_watch on cheap sentinel cadence", failures)
        expect(continuity_plan.get("recurrence") == "hourly", "sleep should keep continuity_watch on cheap sentinel cadence", failures)
        expect(wake_plan.get("recurrence") == "every_30m", "sleep should keep wake_queue_consume on cheap sentinel cadence", failures)
        expect(not bool((wake_plan.get("payload") or {}).get(body.SLEEP_DEFER_PAYLOAD_FLAG)), "sleep should not suppress wake_queue_consume", failures)

        sentinel_30m_cutoff = now_dt + timedelta(minutes=31)
        sentinel_60m_cutoff = now_dt + timedelta(minutes=61)
        expect((me_anna_ctl.parse_iso(runtime_watch_plan.get("due_at")) or now_dt) <= sentinel_30m_cutoff, "sleep should keep runtime_watch within the sentinel window", failures)
        expect((me_anna_ctl.parse_iso(gateway_watch_plan.get("due_at")) or now_dt) <= sentinel_30m_cutoff, "sleep should keep gateway_transport_watch within the sentinel window", failures)
        expect((me_anna_ctl.parse_iso(heartbeat_plan.get("due_at")) or now_dt) <= sentinel_60m_cutoff, "sleep should keep heartbeat_check within the sentinel window", failures)
        expect((me_anna_ctl.parse_iso(continuity_plan.get("due_at")) or now_dt) <= sentinel_60m_cutoff, "sleep should keep continuity_watch within the sentinel window", failures)

        deep_cutoff = now_dt + timedelta(minutes=239)
        expect(gate_snapshot_plan.get("recurrence") == "every_4h", "sleep should still stretch heavier gate_snapshot work deeply", failures)
        expect((me_anna_ctl.parse_iso(gate_snapshot_plan.get("due_at")) or now_dt) >= deep_cutoff, "sleep should push gate_snapshot to the deep cadence window", failures)
        expect(bool((internal_plan.get("payload") or {}).get(body.SLEEP_DEFER_PAYLOAD_FLAG)), "sleep should suppress internal_voice_tick", failures)

        body.reconcile_sleep_plan_cadence(
            cur,
            now_iso=now_iso,
            sleep_snapshot={"sleeping": False, "currentPosture": "awake_engaged"},
        )
        conn.commit()
        gate_snapshot_plan = plan_row(cur, "gate_snapshot")
        internal_plan = plan_row(cur, "internal_voice_tick")
        expect(gate_snapshot_plan.get("recurrence") == "hourly", "waking should restore gate_snapshot cadence", failures)
        expect(not bool((internal_plan.get("payload") or {}).get(body.SLEEP_DEFER_PAYLOAD_FLAG)), "waking should clear internal_voice_tick suppression", failures)
    finally:
        conn.close()

    if failures:
        raise SystemExit("FAIL sleep_cadence_guard_selftest\n- " + "\n- ".join(failures))
    print("PASS sleep_cadence_guard_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
