#!/usr/bin/env python3
"""Focused regression for conn-aware outbound temporal sync."""

from __future__ import annotations

import pathlib
import shutil
import sqlite3
import sys
import tempfile
import types

import me_anna_outbound_actions
import me_anna_temporal_law


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def build_action(now_iso: str) -> dict[str, object]:
    return me_anna_outbound_actions.normalize_action_record(
        {
            "actionId": "oa-temporal-selftest",
            "actionKind": "timed_commitment",
            "laneClass": "literal",
            "sessionKey": "agent:main:test",
            "sourceTurnId": "turn-selftest-001",
            "canonicalPromptText": "send me 1 message after 4 minutes from this one",
            "channel": "telegram",
            "permissionState": "active",
            "reviewRequirementClass": "none",
            "notBefore": now_iso,
            "dueBy": now_iso,
            "desiredDispatchCount": 1,
            "state": "pending",
            "summary": "send me 1 message after 4 minutes from this one",
            "dispatchSchedule": [
                {
                    "slotId": "slot-temporal-selftest-001",
                    "notBefore": now_iso,
                    "dueBy": now_iso,
                    "state": "pending",
                    "messageText": "follow through later",
                }
            ],
            "createdAt": now_iso,
            "updatedAt": now_iso,
        }
    )


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="temporal-outbound-conn-"))
    db_path = workspace / me_anna_temporal_law.DB_REL
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))

    original_plain_alarm = me_anna_temporal_law.sync_body_alarm
    original_conn_alarm = me_anna_temporal_law.sync_body_alarm_with_conn
    original_due_task_sync = me_anna_temporal_law.me_anna_due_tasks.sync_message_due_task_from_action
    original_temporal_mirror = sys.modules.get("me_anna_temporal_mirror")
    try:
        now_iso = me_anna_temporal_law.now_iso()
        action = build_action(now_iso)
        fake_mirror = types.ModuleType("me_anna_temporal_mirror")
        fake_mirror.auto_sync_temporal_mirror = lambda *args, **kwargs: None  # type: ignore[attr-defined]
        sys.modules["me_anna_temporal_mirror"] = fake_mirror
        me_anna_temporal_law.me_anna_due_tasks.sync_message_due_task_from_action = lambda *args, **kwargs: None

        calls: list[str] = []

        def fail_plain_alarm(_workspace: pathlib.Path) -> dict[str, object]:
            calls.append("plain")
            raise AssertionError("plain sync_body_alarm should not run when conn is provided")

        def ok_conn_alarm(active_conn: sqlite3.Connection, _workspace: pathlib.Path) -> dict[str, object]:
            calls.append("conn")
            expect(active_conn is conn, "conn-aware body alarm should receive the caller-owned sqlite connection", failures)
            return {"status": "PASS", "reason": "temporal_reconcile_alarm_synced", "planId": me_anna_temporal_law.TEMPORAL_RECONCILE_PLAN_ID, "dueAt": now_iso}

        me_anna_temporal_law.sync_body_alarm = fail_plain_alarm
        me_anna_temporal_law.sync_body_alarm_with_conn = ok_conn_alarm
        intent = me_anna_temporal_law.sync_outbound_action(workspace, action, source_ref="temporal_outbound_conn_selftest", conn=conn)
        expect(calls == ["conn"], "conn-aware sync_outbound_action should use sync_body_alarm_with_conn only", failures)
        expect(me_anna_temporal_law.coerce_text(intent.get("temporalIntentId")).startswith("ti-oa-temporal-selftest"), "conn-aware sync should still produce a temporal intent", failures)

        calls.clear()

        def ok_plain_alarm(_workspace: pathlib.Path) -> dict[str, object]:
            calls.append("plain")
            return {"status": "PASS", "reason": "temporal_reconcile_alarm_synced", "planId": me_anna_temporal_law.TEMPORAL_RECONCILE_PLAN_ID, "dueAt": now_iso}

        def fail_conn_alarm(_conn: sqlite3.Connection, _workspace: pathlib.Path) -> dict[str, object]:
            calls.append("conn")
            raise AssertionError("sync_body_alarm_with_conn should not run without an explicit conn")

        me_anna_temporal_law.sync_body_alarm = ok_plain_alarm
        me_anna_temporal_law.sync_body_alarm_with_conn = fail_conn_alarm
        intent = me_anna_temporal_law.sync_outbound_action(workspace, action, source_ref="temporal_outbound_conn_selftest")
        expect(calls == ["plain"], "conn-less sync_outbound_action should use the plain sync_body_alarm path", failures)
        expect(me_anna_temporal_law.coerce_text(intent.get("temporalIntentId")).startswith("ti-oa-temporal-selftest"), "plain sync should still produce a temporal intent", failures)
    finally:
        me_anna_temporal_law.sync_body_alarm = original_plain_alarm
        me_anna_temporal_law.sync_body_alarm_with_conn = original_conn_alarm
        me_anna_temporal_law.me_anna_due_tasks.sync_message_due_task_from_action = original_due_task_sync
        if original_temporal_mirror is not None:
            sys.modules["me_anna_temporal_mirror"] = original_temporal_mirror
        else:
            sys.modules.pop("me_anna_temporal_mirror", None)
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        print(f"FAIL {len(failures)}")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS temporal_outbound_conn_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
