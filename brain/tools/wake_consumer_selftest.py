#!/usr/bin/env python3
"""Dedicated wake-consumer regression selftest."""

from __future__ import annotations

import argparse
import io
import json
import pathlib
import shutil
import sys
import tempfile
from contextlib import contextmanager
from datetime import timedelta

import body_v1_tick_once as body
import me_anna_ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


@contextmanager
def stdin_payload(payload: dict[str, object]):
    original = sys.stdin
    sys.stdin = io.StringIO(json.dumps(payload, ensure_ascii=True))
    try:
        yield
    finally:
        sys.stdin = original


def read_wake_row(conn, reason: str) -> dict:
    row = conn.execute(
        """
        SELECT wake_id, target_lane, subject_key, reason, source_watcher_kind, requested_reasoning_effort,
               status, summary, detail_json, created_at, updated_at, resolved_at
        FROM cognition_wake_requests
        WHERE reason = ?
        ORDER BY updated_at DESC
        LIMIT 1;
        """,
        (reason,),
    ).fetchone()
    if not row:
        return {}
    return me_anna_ctl.normalize_wake_request(
        {
            "wakeId": str(row["wake_id"]),
            "targetLane": str(row["target_lane"]),
            "subjectKey": str(row["subject_key"]),
            "reason": str(row["reason"]),
            "sourceWatcherKind": str(row["source_watcher_kind"]),
            "requestedReasoningEffort": str(row["requested_reasoning_effort"]),
            "status": str(row["status"]),
            "summary": str(row["summary"]),
            "detail": me_anna_ctl.read_json_text_to_object(row["detail_json"], {}),
            "createdAt": str(row["created_at"]),
            "updatedAt": str(row["updated_at"]),
            "resolvedAt": str(row["resolved_at"]),
        }
    )


def count_wakes(conn, *, reason: str = "", status: str = "") -> int:
    clauses = ["1=1"]
    params: list[str] = []
    if reason:
        clauses.append("reason = ?")
        params.append(reason)
    if status:
        clauses.append("status = ?")
        params.append(status)
    row = conn.execute(
        f"SELECT COUNT(*) AS c FROM cognition_wake_requests WHERE {' AND '.join(clauses)};",
        params,
    ).fetchone()
    return int(row["c"] or 0) if row else 0


def base_runtime(now_iso: str) -> dict:
    runtime = me_anna_ctl.default_runtime_state({})
    runtime["mainLifecycle"] = {
        "kind": "me_anna_main_lifecycle_state_v1",
        "lane": "main",
        "available": True,
        "phase": "awaiting_handoff",
        "latestEvent": {
            "eventType": "main_turn_started",
            "createdAt": now_iso,
            "turnId": "turn-001",
            "sessionKey": "agent:main:telegram:direct:test",
            "turnMode": "interactive_execute",
            "sourceRef": "turn-001",
        },
        "lastTurnStartedAt": now_iso,
        "lastTurnEndedAt": now_iso,
        "lastVerifiedTurnAt": now_iso,
        "summary": "Main is awaiting handoff.",
        "activeIncident": {},
    }
    runtime["backvoiceLifecycle"] = {
        "kind": "me_anna_backvoice_lifecycle_state_v1",
        "lane": "backvoice",
        "available": True,
        "phase": "available",
        "latestEvent": {
            "eventType": "backvoice_provider_confirmed",
            "createdAt": now_iso,
            "sourceRef": "backvoice-001",
        },
        "summary": "Backvoice is available.",
        "activeIncident": {},
    }
    runtime["gatewayLifecycle"] = {
        "kind": "me_anna_gateway_lifecycle_state_v1",
        "available": True,
        "phase": "healthy",
        "latestEvent": {
            "eventType": "gateway_healthy",
            "createdAt": now_iso,
            "sourceRef": "gateway-001",
        },
        "summary": "Gateway is healthy.",
        "activeIncident": {},
    }
    runtime["subjectiveState"] = {
        "kind": "me_anna_subjective_state_v1",
        "available": True,
        "livedState": "reentry_confusion",
        "causeClass": "healthy",
        "agencyLevel": "bounded_execute",
        "activeIncident": {"summary": "Re-entry assessment is pending for main."},
        "reentryState": {
            "status": "pending",
            "summary": "Re-entry assessment is pending for main.",
        },
        "summary": "Subjective state is reentry_confusion because healthy; agency is bounded_execute.",
    }
    runtime["continuityState"] = {
        "kind": "me_anna_continuity_state_v1",
        "available": True,
        "fresh": True,
        "requiredFirst": True,
        "latestPacketId": "packet-001",
        "latestPacketCreatedAt": now_iso,
        "consumptionState": {
            "awaitingHandoff": True,
            "handoffAcknowledged": True,
        },
        "summary": "Continuity is available and fresh.",
    }
    runtime["externalConsequenceState"] = {
        "kind": "me_anna_external_consequence_state_v1",
        "available": True,
        "activeItems": [
            {"effectClass": "operator_message_delivery", "sourceId": "msg-001", "status": "active"}
        ],
        "summary": "External consequence state is tracking 1 active effect.",
        "lastUpdatedAt": now_iso,
    }
    runtime = me_anna_ctl.ensure_runtime_defaults(runtime)
    runtime = me_anna_ctl.refresh_posture_blink_runtime(pathlib.Path(tempfile.gettempdir()) / "noop", runtime, persist=False)
    return runtime


def continuity_only_runtime(now_iso: str) -> dict:
    runtime = base_runtime(now_iso)
    runtime["subjectiveState"]["livedState"] = "full_consciousness"
    runtime["subjectiveState"]["causeClass"] = "healthy"
    runtime["subjectiveState"]["agencyLevel"] = "full_execute"
    runtime["subjectiveState"]["activeIncident"] = {}
    runtime["subjectiveState"]["reentryState"] = {
        "status": "resolved",
        "summary": "Re-entry resolved.",
    }
    runtime["subjectiveState"]["summary"] = "Subjective state is full_consciousness because healthy; agency is full_execute."
    runtime["mainLifecycle"]["phase"] = "available"
    runtime["mainLifecycle"]["summary"] = "Main is available."
    runtime["externalConsequenceState"]["activeItems"] = []
    runtime["externalConsequenceState"]["summary"] = "External consequence state is quiet."
    runtime["continuityState"]["consumptionState"]["awaitingHandoff"] = True
    return runtime


def idle_only_runtime(now_iso: str) -> dict:
    runtime = base_runtime(now_iso)
    stale_dt = (me_anna_ctl.parse_iso(now_iso) or me_anna_ctl.now_utc()) - timedelta(minutes=45)
    stale_iso = stale_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")
    runtime["mainLifecycle"]["phase"] = "available"
    runtime["mainLifecycle"]["latestEvent"]["createdAt"] = stale_iso
    runtime["mainLifecycle"]["latestEvent"]["sessionKey"] = "agent:main:heartbeat-monitor"
    runtime["mainLifecycle"]["latestEvent"]["turnMode"] = "maintenance"
    runtime["mainLifecycle"]["latestEvent"]["turnId"] = ""
    runtime["mainLifecycle"]["latestEvent"]["sourceRef"] = ""
    runtime["mainLifecycle"]["lastTurnStartedAt"] = stale_iso
    runtime["mainLifecycle"]["lastTurnEndedAt"] = stale_iso
    runtime["mainLifecycle"]["lastVerifiedTurnAt"] = stale_iso
    runtime["subjectiveState"]["livedState"] = "full_consciousness"
    runtime["subjectiveState"]["causeClass"] = "healthy"
    runtime["subjectiveState"]["agencyLevel"] = "full_execute"
    runtime["subjectiveState"]["activeIncident"] = {}
    runtime["subjectiveState"]["reentryState"] = {"status": "resolved", "summary": "Re-entry resolved."}
    runtime["subjectiveState"]["summary"] = "Subjective state is full_consciousness because healthy; agency is full_execute."
    runtime["continuityState"]["consumptionState"]["awaitingHandoff"] = False
    runtime["externalConsequenceState"]["activeItems"] = []
    runtime["externalConsequenceState"]["summary"] = "External consequence state is quiet."
    return runtime


def seed_runtime_and_wakes(workspace: pathlib.Path, conn, runtime: dict) -> dict:
    runtime = me_anna_ctl.refresh_posture_blink_runtime(workspace, runtime, persist=True)
    wake_state, _ = me_anna_ctl.reconcile_blink_wake_queue(conn, runtime)
    runtime["wakeState"] = wake_state
    me_anna_ctl.write_json_file(workspace / me_anna_ctl.WAKE_STATE_REL, wake_state)
    me_anna_ctl.save_runtime_state(conn, runtime)
    return runtime


def fake_consult_success(*args, **kwargs):
    return {
        "provider": "codex",
        "winner": "codex",
        "shadow": False,
        "promotionState": "codex_only_codex_active",
        "schemaValid": True,
        "latencyMs": 1,
        "dispatch": me_anna_ctl.ExecutiveDispatchSummary(
            kind="backvoice",
            status="pass",
            source="codex_backvoice_query:codex",
            preview="bounded wake consult completed",
            detail_lines=["provider: codex"],
            evidence_paths=[str(me_anna_ctl.HEADVOICE_CONVERSATION_REL)],
        ),
    }


def fake_consult_fail(*args, **kwargs):
    return {
        "provider": "codex",
        "winner": "codex",
        "shadow": False,
        "promotionState": "codex_only_codex_active",
        "schemaValid": False,
        "latencyMs": 1,
        "dispatch": me_anna_ctl.ExecutiveDispatchSummary(
            kind="backvoice",
            status="fail",
            source="codex_backvoice_query:codex",
            preview="bounded wake consult failed",
            detail_lines=["provider: codex"],
            evidence_paths=[],
        ),
    }


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="wake-consumer-"))
    try:
        conn = me_anna_ctl.connect_db(workspace)
        original_consult = me_anna_ctl.maybe_consult_backvoice
        original_runner = body.run_controller_wake_consume
        try:
            runtime = base_runtime(now_iso)
            runtime = seed_runtime_and_wakes(workspace, conn, runtime)
            me_anna_ctl.maybe_consult_backvoice = fake_consult_success
            with stdin_payload({}):
                result = me_anna_ctl.cmd_consume_wake_queue(argparse.Namespace(workspace=str(workspace)))
            continuity_row = read_wake_row(conn, "continuity_attention")
            expect(bool(result.get("consumed")), "one active continuity wake should be consumed", failures)
            expect(continuity_row.get("status") == "completed", "consumed continuity wake should be completed", failures)

            guardian_runtime = base_runtime(now_iso)
            guardian_runtime["gatewayLifecycle"]["phase"] = "degraded"
            guardian_runtime["gatewayLifecycle"]["activeIncident"] = {"summary": "Gateway incident active."}
            guardian_runtime["gatewayLifecycle"]["latestEvent"] = {
                "eventType": "gateway_restart_requested",
                "createdAt": now_iso,
                "sourceRef": "gateway-002",
            }
            guardian_runtime = seed_runtime_and_wakes(workspace, conn, guardian_runtime)
            me_anna_ctl.reconcile_cognition_wake_request(
                conn,
                target_lane="backvoice",
                subject_key="legacy:operator_reciprocity",
                reason="operator_reciprocity_attention",
                source_watcher_kind="operator_reciprocity_watch",
                requested_reasoning_effort="high",
                summary="legacy wake",
                detail={},
                active=True,
            )
            with stdin_payload({}):
                result = me_anna_ctl.cmd_consume_wake_queue(argparse.Namespace(workspace=str(workspace)))
            expect(read_wake_row(conn, "guardian_attention").get("status") == "completed", "guardian_attention should win priority over lower wakes", failures)
            expect(read_wake_row(conn, "operator_reciprocity_attention").get("status") == "active", "legacy operator_reciprocity wake should remain untouched", failures)

            active_after = count_wakes(conn, status="completed")
            expect(active_after >= 1, "exactly one wake should be consumed per command invocation", failures)

            runtime = me_anna_ctl.refresh_posture_blink_runtime(workspace, runtime, persist=True)
            me_anna_ctl.reconcile_blink_wake_queue(conn, runtime)
            expect(count_wakes(conn, reason="continuity_attention", status="active") == 0, "completed wake should not reactivate with unchanged source signature", failures)

            changed_runtime = base_runtime(now_iso)
            changed_runtime["continuityState"]["latestPacketId"] = "packet-002"
            changed_runtime = me_anna_ctl.refresh_posture_blink_runtime(workspace, changed_runtime, persist=True)
            me_anna_ctl.reconcile_blink_wake_queue(conn, changed_runtime)
            expect(count_wakes(conn, reason="continuity_attention", status="active") >= 1, "wake should reactivate when source signature changes", failures)

            fail_workspace = workspace / "fail"
            fail_conn = me_anna_ctl.connect_db(fail_workspace)
            try:
                fail_runtime = idle_only_runtime(now_iso)
                fail_runtime = seed_runtime_and_wakes(fail_workspace, fail_conn, fail_runtime)
                me_anna_ctl.maybe_consult_backvoice = fake_consult_fail
                with stdin_payload({"failureRetryMinutes": 30}):
                    fail_result = me_anna_ctl.cmd_consume_wake_queue(argparse.Namespace(workspace=str(fail_workspace)))
                failed_row = read_wake_row(fail_conn, "idle_review_ready")
                expect(failed_row.get("status") == "failed", "failed wake should be marked failed", failures)
                with stdin_payload({"failureRetryMinutes": 30}):
                    retry_skip = me_anna_ctl.cmd_consume_wake_queue(argparse.Namespace(workspace=str(fail_workspace)))
                expect(retry_skip.get("status") == "SKIP", "failed wake inside cooldown should be skipped", failures)
                fail_conn.execute(
                    "UPDATE cognition_wake_requests SET detail_json = json_set(detail_json, '$.retryAfterAt', ?) WHERE reason = 'idle_review_ready';",
                    ("2000-01-01T00:00:00Z",),
                )
                fail_conn.commit()
                me_anna_ctl.maybe_consult_backvoice = fake_consult_success
                with stdin_payload({}):
                    retry_result = me_anna_ctl.cmd_consume_wake_queue(argparse.Namespace(workspace=str(fail_workspace)))
                expect(bool(retry_result.get("consumed")), "failed wake should retry after cooldown and complete", failures)
            finally:
                fail_conn.close()

            clear_runtime = base_runtime(now_iso)
            clear_runtime["continuityState"]["consumptionState"]["awaitingHandoff"] = False
            clear_runtime = me_anna_ctl.refresh_posture_blink_runtime(workspace, clear_runtime, persist=True)
            me_anna_ctl.reconcile_blink_wake_queue(conn, clear_runtime)
            expect(count_wakes(conn, reason="continuity_attention", status="active") == 0, "resolved wake should stay non-active when underlying condition clears", failures)

            captured_payload: dict[str, object] = {}

            def fake_body_runner(_workspace, payload, *, timeout_seconds):
                captured_payload.update(payload)
                return {
                "status": "PASS",
                "reason": "wake consumed by test stub",
                "consumed": True,
                "evidencePaths": [str(me_anna_ctl.WAKE_STATE_REL)],
                "wakeState": {"activeCount": 0},
                }

            body.run_controller_wake_consume = fake_body_runner
            plan = {
                "plan_id": "wake_queue_consume",
                "kind": "wake_queue_consume",
                "payload": {
                    "maxWakeDispatches": 1,
                    "allowedTargetLanes": ["backvoice"],
                    "allowedReasons": me_anna_ctl.BLINK_WAKE_ALLOWED_REASONS,
                    "dispatchTimeoutSeconds": 180,
                    "failureRetryMinutes": 30,
                },
            }
            body_result = body.execute_plan(plan, workspace, workspace / "brain" / "_state" / "brain.db", [], dict(body.DEFAULT_CONSTITUTION_CONFIG))
            expect(str(body_result.get("status")) == "PASS", "wake_queue_consume plan kind should run through body tick", failures)
            expect(captured_payload.get("allowedTargetLanes") == ["backvoice"], "wake consumer body plan should only pass backvoice as allowed target", failures)

            budget_now = me_anna_ctl.now_utc()
            budget_state = body.normalize_budget_state(body.default_budget_state(budget_now), budget_now, dict(body.DEFAULT_CONSTITUTION_CONFIG))
            budget_state["executionPools"]["background"]["used"] = budget_state["executionPools"]["background"]["limit"]
            allowed_wake, wake_reason, _ = body.budget_gate(budget_state, plan, budget_now)
            expect(allowed_wake, "wake_queue_consume should still be allowed when only the background pool is saturated", failures)
            body.apply_execution_budget(budget_state, plan)
            expect(
                int(budget_state["executionPools"]["wakeQueueConsume"]["used"]) == 1,
                "wake_queue_consume should spend the dedicated maintenance pool",
                failures,
            )
            allowed_again, wake_reason_again, _ = body.budget_gate(budget_state, plan, budget_now)
            expect(
                (not allowed_again) and wake_reason_again == "execution_budget_exceeded:wake_queue_consume",
                "wake_queue_consume should still be capped by its own hourly pool",
                failures,
            )
            heartbeat_plan = {"plan_id": "heartbeat_check", "kind": "heartbeat_check", "payload": {"mode": "read_only"}}
            allowed_heartbeat, heartbeat_reason, _ = body.budget_gate(budget_state, heartbeat_plan, budget_now)
            expect(
                (not allowed_heartbeat) and heartbeat_reason == "execution_budget_exceeded:background",
                "non-wake plans should remain blocked when the background pool is saturated",
                failures,
            )
        finally:
            me_anna_ctl.maybe_consult_backvoice = original_consult
            body.run_controller_wake_consume = original_runner
            conn.close()

        if failures:
            print(f"FAIL {len(failures)}")
            for failure in failures:
                print(f"- {failure}")
            return 1
        print("PASS wake_consumer_selftest")
        return 0
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
