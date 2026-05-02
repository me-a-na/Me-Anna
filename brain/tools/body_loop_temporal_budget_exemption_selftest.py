#!/usr/bin/env python3
"""Regression coverage for urgent Temporal/body-loop budget bypass."""

from __future__ import annotations

import pathlib
import tempfile
from datetime import timedelta

import body_v1_tick_once
import me_anna_ctl_core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="body-loop-temporal-budget-"))
    now = body_v1_tick_once.now_utc().replace(microsecond=0)
    now_iso = body_v1_tick_once.to_iso(now)

    awareness_path = workspace / "brain" / "_state" / "lifecycle" / "temporal-awareness-state.json"
    body_v1_tick_once.write_json(
        awareness_path,
        {
            "kind": "me_anna_temporal_awareness_state_v1",
            "available": True,
            "nowUtcIso": now_iso,
            "nextDueAt": now_iso,
            "nextDueRef": "outbound_action:oa-selftest:slot-1",
            "dueNowCount": 1,
            "currentTemporalPosture": "due_now",
            "summary": "selftest due now",
            "lastUpdatedAt": now_iso,
        },
    )
    body_v1_tick_once.write_json(
        workspace / "brain" / "_state" / "lifecycle" / "outbound-action-state.json",
        {
            "kind": "me_anna_outbound_action_state_v1",
            "available": True,
            "actions": [
                {
                    "actionId": "oa-selftest",
                    "actionKind": "timed_commitment",
                    "originClass": "operator",
                    "visibilityClass": "operator_visible",
                    "state": "pending",
                    "desiredDispatchCount": 1,
                    "completedDispatchCount": 0,
                    "notBefore": now_iso,
                    "dueBy": body_v1_tick_once.to_iso(now + timedelta(minutes=1)),
                }
            ],
            "lastUpdatedAt": now_iso,
        },
    )
    temporal_plan = {
        "plan_id": "temporal_intent_reconcile",
        "kind": "temporal_intent_reconcile",
        "payload": {},
    }
    exhausted_budget = body_v1_tick_once.default_budget_state(now)
    pools = exhausted_budget.get("executionPools") if isinstance(exhausted_budget.get("executionPools"), dict) else {}
    temporal_pool = pools.get("temporalIntentReconcile") if isinstance(pools.get("temporalIntentReconcile"), dict) else {}
    temporal_pool["used"] = int(temporal_pool.get("limit") or 1)
    pools["temporalIntentReconcile"] = temporal_pool
    exhausted_budget["executionPools"] = pools

    allowed, reason, _retry = body_v1_tick_once.budget_gate(exhausted_budget, temporal_plan, now)
    expect(not allowed and reason == "execution_budget_exceeded:temporal_intent_reconcile", "plain budget gate should still expose exhausted temporal pool", failures)

    exemption = body_v1_tick_once.urgent_plan_budget_exemption_reason(workspace, temporal_plan, now=now)
    expect(exemption.startswith("urgent_temporal_reconcile:"), f"urgent temporal reconcile should be budget-exempt, got {exemption!r}", failures)

    body_v1_tick_once.write_json(
        awareness_path,
        {
            "kind": "me_anna_temporal_awareness_state_v1",
            "available": True,
            "nowUtcIso": now_iso,
            "nextDueAt": body_v1_tick_once.to_iso(now + timedelta(minutes=30)),
            "nextDueRef": "outbound_action:oa-selftest:slot-1",
            "dueNowCount": 0,
            "currentTemporalPosture": "scheduled",
            "summary": "selftest not due",
            "lastUpdatedAt": now_iso,
        },
    )
    body_v1_tick_once.write_json(
        workspace / "brain" / "_state" / "lifecycle" / "outbound-action-state.json",
        {
            "kind": "me_anna_outbound_action_state_v1",
            "available": True,
            "actions": [],
            "lastUpdatedAt": now_iso,
        },
    )
    expect(
        body_v1_tick_once.urgent_plan_budget_exemption_reason(workspace, temporal_plan, now=now) == "",
        "non-urgent temporal reconcile should stay under normal budget policy",
        failures,
    )
    future_due = body_v1_tick_once.to_iso(now + timedelta(minutes=5))
    body_v1_tick_once.write_json(
        workspace / "brain" / "_state" / "lifecycle" / "outbound-action-state.json",
        {
            "kind": "me_anna_outbound_action_state_v1",
            "available": True,
            "actions": [
                {
                    "actionId": "oa-selftest-future",
                    "actionKind": "timed_commitment",
                    "originClass": "operator",
                    "visibilityClass": "operator_visible",
                    "state": "pending",
                    "desiredDispatchCount": 1,
                    "completedDispatchCount": 0,
                    "notBefore": future_due,
                    "dueBy": body_v1_tick_once.to_iso(now + timedelta(minutes=6)),
                }
            ],
            "lastUpdatedAt": now_iso,
        },
    )
    expect(
        body_v1_tick_once.urgent_plan_budget_exemption_reason(workspace, temporal_plan, now=now) == "",
        "future operator-visible timed action should preserve wake time but not bypass budget before due",
        failures,
    )
    expect(
        body_v1_tick_once.next_explicit_operator_outbound_action_due_at(workspace, now=now) == future_due,
        "future operator-visible timed action due time should be discoverable for budget-throttle wake preservation",
        failures,
    )
    live_turn_not_before = body_v1_tick_once.to_iso(now - timedelta(minutes=2))
    body_v1_tick_once.write_json(
        awareness_path,
        {
            "kind": "me_anna_temporal_awareness_state_v1",
            "available": True,
            "nowUtcIso": now_iso,
            "nextDueAt": live_turn_not_before,
            "nextDueRef": "outbound_action:oa-selftest-live:slot-1",
            "dueNowCount": 1,
            "currentTemporalPosture": "due_now",
            "summary": "selftest live-turn due now inside execution grace",
            "lastUpdatedAt": now_iso,
        },
    )
    body_v1_tick_once.write_json(
        workspace / "brain" / "_state" / "lifecycle" / "outbound-action-state.json",
        {
            "kind": "me_anna_outbound_action_state_v1",
            "available": True,
            "actions": [
                {
                    "actionId": "oa-selftest-live",
                    "actionKind": "timed_commitment",
                    "laneClass": "live_turn",
                    "originClass": "operator",
                    "visibilityClass": "operator_visible",
                    "state": "pending",
                    "desiredDispatchCount": 1,
                    "completedDispatchCount": 0,
                    "notBefore": live_turn_not_before,
                    "dueBy": body_v1_tick_once.to_iso(now - timedelta(minutes=1)),
                    "graceExpiresAt": body_v1_tick_once.to_iso(now + timedelta(minutes=10)),
                    "deferredTaskPacket": {
                        "taskClass": "deferred_live_turn_due_task",
                        "executorKey": "main_ctl_deferred_turn",
                    },
                }
            ],
            "lastUpdatedAt": now_iso,
        },
    )
    expect(
        body_v1_tick_once.next_explicit_operator_outbound_action_due_at(workspace, now=now) == live_turn_not_before,
        "deferred live turn should remain discoverable after dueBy while inside execution grace",
        failures,
    )
    grace_exemption = body_v1_tick_once.urgent_plan_budget_exemption_reason(workspace, temporal_plan, now=now)
    expect(
        grace_exemption.startswith("urgent_temporal_reconcile:"),
        f"deferred live turn inside execution grace should keep temporal reconcile budget-exempt, got {grace_exemption!r}",
        failures,
    )

    conn = me_anna_ctl_core.connect_db(workspace)
    conn.execute(
        """
        INSERT INTO operator_messages(message_id, session_key, status, visibility_class, channel, created_at, message)
        VALUES (?, ?, 'pending', 'operator_visible', 'telegram', ?, ?);
        """,
        ("om-selftest-1", "agent:main:test", now_iso, "selftest visible operator message"),
    )
    conn.commit()
    conn.close()
    delivery_plan = {
        "plan_id": "operator_message_delivery_sweep",
        "kind": "operator_message_delivery_sweep",
        "payload": {},
    }
    expect(
        body_v1_tick_once.urgent_plan_budget_exemption_reason(workspace, delivery_plan, now=now) == "operator_visible_message_due",
        "due operator-visible delivery sweep should be budget-exempt",
        failures,
    )

    large_evidence = workspace / "large-evidence.log"
    large_evidence.write_bytes((b"x" * (body_v1_tick_once.MAX_EVIDENCE_HASH_BYTES + 1024)))
    digest = body_v1_tick_once.file_hash(large_evidence)
    expect(
        digest.startswith("sha256_prefix4m:"),
        f"large evidence refs should use bounded hash mode, got {digest!r}",
        failures,
    )

    if failures:
        raise SystemExit("FAIL body_loop_temporal_budget_exemption_selftest\n- " + "\n- ".join(failures))
    print("PASS body_loop_temporal_budget_exemption_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
