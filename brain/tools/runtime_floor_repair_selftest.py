#!/usr/bin/env python3
"""Runtime floor repair regression selftest."""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import tempfile

import me_anna_ctl_core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="runtime-floor-repair-"))
    (workspace / "brain" / "_state").mkdir(parents=True, exist_ok=True)
    conn = me_anna_ctl_core.connect_db(workspace)
    original_query_windows_service_details = me_anna_ctl_core.query_windows_service_details
    original_query_scheduled_task_details = me_anna_ctl_core.query_scheduled_task_details
    try:
        conn.execute("DELETE FROM idle_deliberation_queue;")
        conn.execute("DELETE FROM idle_main_reviews;")
        conn.execute("DELETE FROM idle_backvoice_reviews;")
        conn.execute("DELETE FROM operator_messages;")
        conn.commit()
        write_json(
            workspace / me_anna_ctl_core.CONTROLLER_DAEMON_STATE_REL,
            {
                "kind": "me_anna_controller_daemon_state_v1",
                "available": True,
                "ready": True,
                "host": "127.0.0.1",
                "port": 18794,
                "pid": 1111,
                "summary": "Controller daemon is ready.",
                "lastUpdatedAt": "2026-04-01T11:00:00Z",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.CONTROLLER_DAEMON_GUARDIAN_STATE_REL,
            {
                "guardianPid": 2222,
                "guardianRunning": True,
                "lastPassAt": "2026-04-01T11:00:00Z",
                "lastDecision": "daemon_healthy_no_restart",
                "canonicalPid": 1111,
                "canonicalStartedAt": "2026-04-01T10:59:00Z",
                "canonicalSource": "state_pid",
                "duplicatePids": [3333],
                "singletonState": "duplicate_daemons_evicted",
                "summary": "Controller daemon guardian is running and daemon is ready.",
                "lastUpdatedAt": "2026-04-01T11:00:00Z",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BODY_LOOP_GUARDIAN_STATE_REL,
            {
                "updatedAt": "2026-04-01T11:00:00Z",
                "guardianHeartbeatAt": "2026-04-01T11:00:00Z",
                "guardian": {"running": True, "pid": 4444, "heartbeatAt": "2026-04-01T11:00:00Z"},
                "worker": {"running": False, "processId": 0},
                "summary": "body loop not running; launch_cooldown_active",
                "canonicalPid": 5555,
                "canonicalStartedAt": "2026-04-01T10:58:00Z",
                "canonicalSource": "lock_pid",
                "duplicatePids": [],
                "singletonState": "not_running",
                "lastSingletonDecision": "none",
                "lastSingletonDecisionAt": "2026-04-01T11:00:00Z",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BODY_LOOP_STATE_REL,
            {
                "available": True,
                "running": False,
                "workerPid": 0,
                "canonicalPid": 0,
                "canonicalStartedAt": "",
                "canonicalSource": "",
                "duplicatePids": [],
                "singletonState": "not_running",
                "lastSingletonDecision": "none",
                "lastSingletonDecisionAt": "2026-04-01T11:00:00Z",
                "summary": "body loop not running; launch_cooldown_active",
                "lastUpdatedAt": "2026-04-01T11:00:00Z",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BODY_LOOP_LOCK_REL,
            {
                "pid": os.getpid(),
                "startedAt": "2026-04-01T10:58:00Z",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BODY_LOOP_GUARDIAN_LOCK_REL,
            {
                "pid": os.getpid(),
                "startedAt": "2026-04-01T10:57:00Z",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BACKVOICE_WORKER_STATE_REL,
            {
                "available": True,
                "ready": True,
                "running": True,
                "pid": 6666,
                "workerPid": 6666,
                "workerReady": True,
                "summary": "Backvoice gateway is ready.",
                "lastUpdatedAt": "2026-04-01T11:00:00Z",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BACKVOICE_GATEWAY_GUARDIAN_STATE_REL,
            {
                "guardianPid": 7777,
                "guardianRunning": True,
                "canonicalPid": 6666,
                "canonicalSource": "node_process_scan",
                "duplicatePids": [],
                "singletonState": "healthy",
                "summary": "Backvoice gateway guardian is running and gateway is ready.",
                "lastUpdatedAt": "2026-04-01T11:00:00Z",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BACKVOICE_GATEWAY_PROBE_STATE_REL,
            {
                "probePid": 0,
                "timedOut": False,
                "lastExitCode": 0,
                "lastDurationMs": 1200,
                "summary": "Backvoice gateway probe confirmed readiness.",
                "lastUpdatedAt": "2026-04-01T11:00:00Z",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.OUTBOUND_ACTION_STATE_REL,
            {
                "kind": "me_anna_outbound_action_state_v1",
                "actions": [
                    {
                        "actionId": "oa-1",
                        "laneClass": "literal",
                        "state": "queued",
                        "visibilityClass": "operator_visible",
                        "preparationState": "none",
                    },
                    {
                        "actionId": "oa-2",
                        "laneClass": "thematic",
                        "state": "blocked",
                        "visibilityClass": "operator_visible",
                        "preparationState": "pending_main",
                        "graceExpiresAt": "2026-04-01T10:00:00Z",
                    },
                ],
                "summary": "Timed outbound state test.",
                "lastUpdatedAt": "2026-04-01T11:00:00Z",
            },
        )

        approval_detail = {
            "initiativeClass": "approval_request",
            "proposalKey": "approval-request-grounded-sensor-upgrade",
            "proposalInstanceId": "",
            "boundaryInstanceId": "",
            "sourceGapId": "grounded-sensor-upgrade",
            "approvalBoundary": "research_only_requires_explicit_sensor_activation_approval",
            "approvalStopAt": "Stop after comparing bounded grounded-sensor improvements; do not activate a new live sensor class.",
        }
        conn.execute(
            """
            INSERT INTO idle_deliberation_queue(
                queue_id, reflection_id, session_key, mode, title, summary, scratch_path, packet_id,
                significance, surfaced, state, severity_hint, backvoice_review_id, main_review_id,
                operator_message_id, failover_after, bypassed_main, detail_json, evidence_json,
                canonical_subject_kind, canonical_subject_key, origin_class, visibility_class, origin_ref,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, '', '', 0.7, 0, 'pending_main', 'important', '', '', '', '', 0, ?, '[]', 'approval_request', 'approval_request:approval-request-grounded-sensor-upgrade', 'system', 'internal_only', '', '2026-04-01T10:50:00Z', '2026-04-01T11:00:00Z');
            """,
            (
                "queue-approval",
                "reflection-approval",
                "agent:main:test",
                "operator_reciprocity",
                "Approval request: grounded sensor upgrade",
                "grounded sensor upgrade now needs operator approval.",
                json.dumps(approval_detail, ensure_ascii=True),
            ),
        )
        queue_item = me_anna_ctl_core.fetch_idle_queue_item(conn, "queue-approval")
        contract = me_anna_ctl_core.evaluate_main_review_contract(
            queue_item,
            {
                "decision": "hold",
                "operatorSummary": "I need approval.",
                "whyNow": "Needed now.",
                "boundedNextAction": "Do one bounded thing.",
                "stopBoundary": "Stop here.",
                "coherenceImpact": "bounded",
                "rawText": "decision: hold",
            },
        )
        expect(
            str(contract.get("reviewContractState") or "") == "invalid_missing_subject_identity",
            "approval review contract should detect missing subject identity",
            failures,
        )
        terminal_state = me_anna_ctl_core.queue_review_terminal_state(queue_item, contract)
        expect(
            terminal_state == "blocked_contract_incomplete",
            "approval review should terminate as blocked_contract_incomplete",
            failures,
        )

        stale_detail = {
            "initiativeClass": "checkin",
            "actionId": "oa-old",
            "slotId": "oa-old-1",
        }
        conn.execute(
            """
            INSERT INTO idle_deliberation_queue(
                queue_id, reflection_id, session_key, mode, title, summary, scratch_path, packet_id,
                significance, surfaced, state, severity_hint, backvoice_review_id, main_review_id,
                operator_message_id, failover_after, bypassed_main, detail_json, evidence_json,
                canonical_subject_kind, canonical_subject_key, origin_class, visibility_class, origin_ref,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, '', '', 0.5, 0, 'pending_main', 'important', '', '', '', '', 0, ?, '[]', '', ?, 'system', 'internal_only', '', '2026-03-29T01:00:00Z', '2026-04-01T11:00:00Z');
            """,
            (
                "queue-stale",
                "reflection-stale",
                "agent:main:test",
                "operator_reciprocity",
                "Check-in: old residue",
                "old residue",
                json.dumps(stale_detail, ensure_ascii=True),
                "checkin:queue-stale:1",
            ),
        )
        stale_queue_item = me_anna_ctl_core.fetch_idle_queue_item(conn, "queue-stale")
        stale_state = me_anna_ctl_core.queue_review_terminal_state(stale_queue_item, {})
        expect(
            stale_state == "archived_stale_review",
            "stale timed review residue should archive out of pending_main",
            failures,
        )

        stale_challenge_detail = {
            "initiativeClass": "challenge",
            "questionKey": "legacy-challenge",
            "followupLevel": 1,
            "replyRequired": True,
            "shouldPause": True,
            "summary": "legacy challenge residue",
            "title": "Challenge: stale residue",
            "mainReviewLease": {
                "reviewAttemptId": "attempt-stale",
                "reviewOwnerPid": 999999,
                "reviewLeaseStartedAt": "2026-04-01T10:58:00Z",
                "reviewLeaseExpiresAt": "2026-04-01T11:58:00Z",
                "reviewFingerprint": "stale",
                "reviewAttemptCount": 7,
            },
        }
        conn.execute(
            """
            INSERT INTO idle_deliberation_queue(
                queue_id, reflection_id, session_key, mode, title, summary, scratch_path, packet_id,
                significance, surfaced, state, severity_hint, backvoice_review_id, main_review_id,
                operator_message_id, failover_after, bypassed_main, detail_json, evidence_json,
                canonical_subject_kind, canonical_subject_key, origin_class, visibility_class, origin_ref,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, '', '', 0.9, 0, 'pending_main', 'important', 'backvoice-stale', '', '', '', 0, ?, '[]', 'challenge', ?, 'system', 'internal_only', '', '2026-03-15T17:22:07Z', '2026-04-01T11:00:00Z');
            """,
            (
                "queue-stale-challenge",
                "reflection-stale-challenge",
                "agent:main:heartbeat-monitor",
                "operator_reciprocity",
                "Challenge: stale residue",
                "legacy challenge residue",
                json.dumps(stale_challenge_detail, ensure_ascii=True),
                "challenge:legacy-challenge:1",
            ),
        )

        conn.commit()
        conn.close()
        conn = me_anna_ctl_core.connect_db(workspace)
        snapshot = me_anna_ctl_core.build_controller_hot_read_snapshot(workspace)
        status_view = snapshot.get("statusView") if isinstance(snapshot.get("statusView"), dict) else {}
        recover_view = snapshot.get("recoverView") if isinstance(snapshot.get("recoverView"), dict) else {}
        status_json = json.dumps(status_view, ensure_ascii=False)
        recover_json = json.dumps(recover_view, ensure_ascii=False)
        expect(len(status_json.encode("utf-8")) < 250_000, "hot status payload should stay under 250 KB", failures)
        expect(len(recover_json.encode("utf-8")) < 400_000, "hot recover payload should stay under 400 KB", failures)
        expect(int(status_view.get("pendingMainReviewCount") or 0) == 1, "hot status should clear stale operator reciprocity pending-main residue", failures)
        expect(int(status_view.get("pendingTimedPreparationCount") or 0) == 1, "hot status should report pending timed preparation count", failures)
        expect(int(status_view.get("staleTimedPreparationCount") or 0) == 1, "hot status should report stale timed preparation count", failures)
        expect(bool((status_view.get("controllerGuardianState") or {}).get("available")), "hot status should expose controller guardian state", failures)
        expect(bool((status_view.get("bodyLoopState") or {}).get("available")), "hot status should expose body loop state", failures)
        expect(bool((status_view.get("bodyLoopState") or {}).get("running")), "hot status should prefer live body-loop truth over stale file snapshots", failures)
        held_stale_queue = me_anna_ctl_core.fetch_idle_queue_item(conn, "queue-stale-challenge") or {}
        expect(
            str(held_stale_queue.get("state") or "") == "resolved",
            "stale operator reciprocity queue residue should move to resolved when no live wait exists",
            failures,
        )
        held_detail = held_stale_queue.get("detail") if isinstance(held_stale_queue.get("detail"), dict) else {}
        expect(
            bool(held_detail.get("operatorReciprocitySuperseded")),
            "held stale operator reciprocity queue residue should record supersession in detail",
            failures,
        )
        expect(
            str(held_detail.get("queueTerminalState") or "") == "resolved",
            "resolved stale operator reciprocity queue residue should record the resolved terminal queue state",
            failures,
        )
        me_anna_ctl_core.query_windows_service_details = lambda workspace_arg, service_name: {
            "serviceName": service_name,
            "state": "Running",
            "started": True,
            "pathName": str(workspace_arg / "brain" / "_state" / "lifecycle" / "winsw" / "controller-daemon" / "MEAnnaControllerDaemon.exe"),
            "startMode": "Auto",
            "startName": ".\\tester",
        }
        me_anna_ctl_core.query_scheduled_task_details = lambda workspace_arg, task_name: {
            "name": task_name,
            "enabled": False,
            "state": "Disabled",
        }
        retired_guardian_state = me_anna_ctl_core.build_controller_guardian_runtime(workspace)
        expect(
            str(retired_guardian_state.get("startupMode") or "") == "winsw_service",
            "controller guardian runtime should report winsw_service after service cutover with disabled task",
            failures,
        )
        expect(
            "retired under winsw supervision" in str(retired_guardian_state.get("summary") or "").lower(),
            "controller guardian runtime should describe the guardian as retired under WinSW after service cutover",
            failures,
        )
    finally:
        me_anna_ctl_core.query_windows_service_details = original_query_windows_service_details
        me_anna_ctl_core.query_scheduled_task_details = original_query_scheduled_task_details
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: runtime_floor_repair_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
