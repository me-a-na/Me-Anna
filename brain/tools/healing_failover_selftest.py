#!/usr/bin/env python3
"""Lane-health and heal-in-place recovery regression selftest."""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile

import body_v1_tick_once as body
import me_anna_ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def base_runtime(now_iso: str) -> dict:
    runtime = me_anna_ctl.default_runtime_state({})
    runtime["mainLifecycle"] = {
        "kind": "me_anna_main_lifecycle_state_v1",
        "lane": "main",
        "available": True,
        "phase": "available",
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
        "summary": "Main is available.",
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
        "livedState": "full_consciousness",
        "causeClass": "healthy",
        "agencyLevel": "full_execute",
        "activeIncident": {},
        "reentryState": {
            "status": "resolved",
            "summary": "Re-entry resolved.",
        },
        "summary": "Subjective state is full_consciousness because healthy; agency is full_execute.",
    }
    runtime["continuityState"] = {
        "kind": "me_anna_continuity_state_v1",
        "available": True,
        "fresh": True,
        "requiredFirst": True,
        "latestPacketId": "packet-001",
        "latestPacketCreatedAt": now_iso,
        "consumptionState": {
            "awaitingHandoff": False,
            "handoffAcknowledged": True,
        },
        "summary": "Continuity is available and fresh.",
    }
    runtime["criticalRepairState"] = me_anna_ctl.normalize_critical_repair_state(
        {
            "available": True,
            "status": "monitoring",
            "mainHealth": "available",
            "backvoiceHealth": "available",
            "gatewayHealth": "available",
        }
    )
    runtime = me_anna_ctl.ensure_runtime_defaults(runtime)
    return runtime


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="healing-failover-"))
    try:
        conn = me_anna_ctl.connect_db(workspace)
        original_notice = me_anna_ctl.send_healing_operator_notice
        original_failover_notice = me_anna_ctl.send_failover_operator_notice
        original_guardian = me_anna_ctl.run_guardian_healing_action
        original_backvoice_worker_runtime = me_anna_ctl.build_backvoice_worker_runtime
        original_backvoice_worker_autostart = me_anna_ctl.backvoice_worker_autostart_state
        original_backvoice_worker_healing = me_anna_ctl.run_backvoice_worker_healing_action
        original_guardian_supervision = me_anna_ctl.run_gateway_port_guardian_supervision_action
        original_guardian_view = me_anna_ctl.build_gateway_port_guardian_runtime
        original_healing_runner = body.run_controller_healing_cycle
        try:
            main_runtime = base_runtime(now_iso)
            healthy_runtime = me_anna_ctl.refresh_lane_health_healing_runtime(
                conn,
                workspace,
                base_runtime(now_iso),
                persist=True,
                allow_action_mutation=True,
                execute_actions=False,
                immediate_notices=False,
                session_key="agent:main:telegram:direct:test",
            )
            healthy_failover = healthy_runtime.get("failoverState") if isinstance(healthy_runtime.get("failoverState"), dict) else {}
            expect(me_anna_ctl.coerce_text(healthy_failover.get("activeScenario")) == "healthy", "healthy runtime should derive healthy failover scenario", failures)
            expect(me_anna_ctl.coerce_text(healthy_failover.get("actingMode")) == "main_execute", "healthy runtime should keep main_execute acting mode", failures)
            expect(me_anna_ctl.coerce_text(healthy_failover.get("consequencePosture")) == "normal", "healthy runtime should keep normal consequence posture", failures)

            main_runtime = base_runtime(now_iso)
            main_runtime["mainLifecycle"]["phase"] = "awaiting_handoff"
            main_runtime["continuityState"]["consumptionState"]["awaitingHandoff"] = True
            main_runtime["continuitySourceLane"] = "recovery"
            main_runtime["latestContinuityPacket"] = {
                "packetId": "packet-live-001",
                "sourceLane": "recovery",
                "sourceRef": "turn-recovery-live",
                "createdAt": now_iso,
                "freshness": {"fresh": True},
            }
            main_runtime = me_anna_ctl.refresh_lane_health_healing_runtime(
                conn,
                workspace,
                main_runtime,
                persist=True,
                allow_action_mutation=True,
                execute_actions=False,
                immediate_notices=False,
                session_key="agent:main:telegram:direct:test",
            )
            main_lane = ((main_runtime.get("laneHealthState") or {}).get("byLane") or {}).get("main", {})
            expect(me_anna_ctl.coerce_text(main_lane.get("healthClass")) == "degraded", "main awaiting_handoff should be degraded", failures)
            expect(me_anna_ctl.coerce_text(main_lane.get("healthClass")) != "unavailable", "main awaiting_handoff must not be unavailable", failures)
            main_failover = main_runtime.get("failoverState") if isinstance(main_runtime.get("failoverState"), dict) else {}
            expect(me_anna_ctl.coerce_text(main_failover.get("activeScenario")) == "main_degraded", "main awaiting_handoff should derive main_degraded failover scenario", failures)
            expect(me_anna_ctl.coerce_text(main_failover.get("actingMode")) == "main_guarded_execute", "main degraded should keep guarded main acting mode", failures)
            expect(bool(main_failover.get("healingConsultRequired")), "main degraded should require healing consult", failures)

            acknowledged_runtime = base_runtime(now_iso)
            acknowledged_runtime["continuitySourceLane"] = "recovery"
            acknowledged_runtime["latestContinuityPacket"] = {
                "packetId": "packet-ack-001",
                "sourceLane": "recovery",
                "sourceRef": "turn-recovery-ack",
                "createdAt": now_iso,
                "freshness": {"fresh": True},
            }
            acknowledged_runtime["continuityState"]["consumptionState"].update(
                {
                    "awaitingHandoff": True,
                    "handoffAcknowledged": True,
                    "handoffAcknowledgedAt": now_iso,
                    "handoffFromPacketId": "older-packet",
                    "handoffFromLane": "recovery",
                }
            )
            acknowledged_runtime["continuityRequiredFirst"] = True
            acknowledged_runtime["continuityFallbackUsed"] = False
            acknowledged_state = me_anna_ctl.refresh_continuity_state(workspace, acknowledged_runtime, persist=False)
            expect(
                not bool(((acknowledged_state.get("consumptionState") or {}) if isinstance(acknowledged_state.get("consumptionState"), dict) else {}).get("awaitingHandoff")),
                "acknowledged continuity handoff should clear stale awaitingHandoff",
                failures,
            )

            later_turn_runtime = base_runtime(now_iso)
            older_iso = (
                (me_anna_ctl.parse_iso(now_iso) or me_anna_ctl.now_utc()) - me_anna_ctl.timedelta(minutes=20)
            ).replace(microsecond=0).isoformat().replace("+00:00", "Z")
            later_turn_runtime["continuitySourceLane"] = "recovery"
            later_turn_runtime["latestContinuityPacket"] = {
                "packetId": "packet-stale-001",
                "sourceLane": "recovery",
                "sourceRef": "turn-recovery-stale",
                "createdAt": older_iso,
                "freshness": {"fresh": True},
            }
            later_turn_runtime["continuityState"]["consumptionState"]["awaitingHandoff"] = True
            later_turn_runtime["continuityRequiredFirst"] = True
            later_turn_runtime["continuityFallbackUsed"] = False
            later_turn_runtime["mainLifecycle"]["latestEvent"]["createdAt"] = now_iso
            later_turn_runtime["mainLifecycle"]["latestEvent"]["sourceRef"] = "later-main-turn"
            later_turn_runtime["mainLifecycle"]["lastTurnEndedAt"] = now_iso
            later_turn_runtime["mainLifecycle"]["lastVerifiedTurnAt"] = now_iso
            later_turn_state = me_anna_ctl.refresh_continuity_state(workspace, later_turn_runtime, persist=False)
            expect(
                not bool(((later_turn_state.get("consumptionState") or {}) if isinstance(later_turn_state.get("consumptionState"), dict) else {}).get("awaitingHandoff")),
                "later main turn should clear stale recovery-origin handoff debt",
                failures,
            )

            backvoice_runtime = base_runtime(now_iso)
            backvoice_runtime["backvoiceLifecycle"]["available"] = False
            backvoice_runtime["backvoiceLifecycle"]["phase"] = "unreachable"
            backvoice_runtime["backvoiceLifecycle"]["summary"] = "Backvoice is unreachable."
            backvoice_runtime = me_anna_ctl.refresh_lane_health_healing_runtime(
                conn,
                workspace,
                backvoice_runtime,
                persist=True,
                allow_action_mutation=True,
                execute_actions=False,
                immediate_notices=False,
                session_key="agent:main:telegram:direct:test",
            )
            active_actions = backvoice_runtime.get("activeHealActions") if isinstance(backvoice_runtime.get("activeHealActions"), list) else []
            backvoice_action = next((item for item in active_actions if me_anna_ctl.coerce_text(item.get("laneId")) == "backvoice"), {})
            expect(me_anna_ctl.coerce_text(backvoice_action.get("actionClass")) == "review_only", "backvoice unreachable should create review_only healing action", failures)
            backvoice_failover = backvoice_runtime.get("failoverState") if isinstance(backvoice_runtime.get("failoverState"), dict) else {}
            expect(me_anna_ctl.coerce_text(backvoice_failover.get("activeScenario")) == "backvoice_degraded", "backvoice outage should derive backvoice_degraded failover scenario", failures)
            expect(me_anna_ctl.coerce_text(backvoice_failover.get("actingMode")) == "main_without_backvoice", "backvoice outage should keep main_without_backvoice acting mode", failures)

            backvoice_worker_recovery = {"ready": False}

            def fake_backvoice_worker_runtime_down(_workspace):
                return {
                    "available": True,
                    "workerPid": 31337 if backvoice_worker_recovery["ready"] else 0,
                    "workerRunning": bool(backvoice_worker_recovery["ready"]),
                    "workerHealthClass": "ready" if backvoice_worker_recovery["ready"] else "worker_down",
                    "workerReady": bool(backvoice_worker_recovery["ready"]),
                    "lastStartedAt": now_iso if backvoice_worker_recovery["ready"] else "",
                    "lastHeartbeatAt": now_iso if backvoice_worker_recovery["ready"] else "",
                    "summary": "Backvoice worker is ready." if backvoice_worker_recovery["ready"] else "Backvoice worker state is worker_down.",
                    "authProfileRef": "fastlane-backvoice",
                }

            def fake_backvoice_autostart_enabled(_workspace):
                return {
                    "taskName": "OpenClaw Backvoice Worker (fastlane)",
                    "taskExists": True,
                    "taskState": "Ready",
                    "autoStartEnabled": True,
                    "workspaceMatches": True,
                    "taskDetail": {"arguments": str(_workspace)},
                }

            def fake_backvoice_worker_healing(_workspace, _action, **kwargs):
                backvoice_worker_recovery["ready"] = True
                return {
                    "status": "PASS",
                    "reason": "backvoice worker restarted in selftest",
                    "workerState": {
                        "available": True,
                        "workerPid": 31337,
                        "workerRunning": True,
                        "workerHealthClass": "ready",
                        "workerReady": True,
                        "lastStartedAt": now_iso,
                        "lastHeartbeatAt": now_iso,
                        "summary": "Backvoice worker is ready.",
                        "authProfileRef": "fastlane-backvoice",
                    },
                    "evidencePaths": [str(me_anna_ctl.BACKVOICE_WORKER_STATE_REL), str(me_anna_ctl.BACKVOICE_WORKER_EVENTS_REL)],
                }

            me_anna_ctl.build_backvoice_worker_runtime = fake_backvoice_worker_runtime_down
            me_anna_ctl.backvoice_worker_autostart_state = fake_backvoice_autostart_enabled
            me_anna_ctl.run_backvoice_worker_healing_action = fake_backvoice_worker_healing
            backvoice_restart_runtime = base_runtime(now_iso)
            backvoice_restart_runtime = me_anna_ctl.refresh_lane_health_healing_runtime(
                conn,
                workspace,
                backvoice_restart_runtime,
                persist=True,
                allow_action_mutation=True,
                execute_actions=True,
                immediate_notices=False,
                session_key="agent:main:telegram:direct:test",
            )
            restart_healing_state = backvoice_restart_runtime.get("healingState") if isinstance(backvoice_restart_runtime.get("healingState"), dict) else {}
            restarted_action = next(
                (
                    item
                    for item in (restart_healing_state.get("recentActions") if isinstance(restart_healing_state.get("recentActions"), list) else [])
                    if me_anna_ctl.coerce_text(item.get("laneId")) == "backvoice"
                ),
                {},
            )
            restarted_lane = ((backvoice_restart_runtime.get("laneHealthState") or {}).get("byLane") or {}).get("backvoice", {})
            expect(me_anna_ctl.coerce_text(restarted_action.get("actionClass")) == "worker_restart", "autostart-enabled worker-down backvoice should use worker_restart healing action", failures)
            expect(me_anna_ctl.coerce_text(restarted_action.get("status")) == "completed", "worker_restart healing action should complete after successful restart", failures)
            expect(me_anna_ctl.coerce_text(restarted_lane.get("healthClass")) == "healthy", "successful worker restart should restore healthy backvoice lane state", failures)
            me_anna_ctl.build_backvoice_worker_runtime = original_backvoice_worker_runtime
            me_anna_ctl.backvoice_worker_autostart_state = original_backvoice_worker_autostart
            me_anna_ctl.run_backvoice_worker_healing_action = original_backvoice_worker_healing

            gateway_runtime = base_runtime(now_iso)
            gateway_runtime["gatewayLifecycle"]["activeIncident"] = {"summary": "Gateway incident active."}
            gateway_runtime["gatewayLifecycle"]["summary"] = "Gateway incident active."
            gateway_runtime = me_anna_ctl.refresh_lane_health_healing_runtime(
                conn,
                workspace,
                gateway_runtime,
                persist=True,
                allow_action_mutation=True,
                execute_actions=False,
                immediate_notices=False,
                session_key="agent:main:telegram:direct:test",
            )
            gateway_action = next(
                (
                    item
                    for item in (gateway_runtime.get("activeHealActions") if isinstance(gateway_runtime.get("activeHealActions"), list) else [])
                    if me_anna_ctl.coerce_text(item.get("laneId")) == "gateway"
                ),
                {},
            )
            expect(me_anna_ctl.coerce_text(gateway_action.get("actionClass")) == "guardian_restart", "gateway active incident should create guardian_restart action", failures)
            gateway_failover = gateway_runtime.get("failoverState") if isinstance(gateway_runtime.get("failoverState"), dict) else {}
            expect(me_anna_ctl.coerce_text(gateway_failover.get("activeScenario")) == "gateway_degraded", "gateway incident should derive gateway_degraded failover scenario", failures)
            expect(me_anna_ctl.coerce_text(gateway_failover.get("consequencePosture")) == "guarded_transport", "gateway incident should guard transport consequence posture", failures)

            dedupe_runtime = base_runtime(now_iso)
            dedupe_runtime["backvoiceLifecycle"]["available"] = False
            dedupe_runtime["backvoiceLifecycle"]["phase"] = "unreachable"
            first = me_anna_ctl.refresh_lane_health_healing_runtime(
                conn,
                workspace,
                dedupe_runtime,
                persist=True,
                allow_action_mutation=True,
                execute_actions=False,
                immediate_notices=False,
                session_key="agent:main:telegram:direct:test",
            )
            second = me_anna_ctl.refresh_lane_health_healing_runtime(
                conn,
                workspace,
                dedupe_runtime,
                persist=True,
                allow_action_mutation=True,
                execute_actions=False,
                immediate_notices=False,
                session_key="agent:main:telegram:direct:test",
            )
            first_action = next(
                (
                    item
                    for item in (first.get("activeHealActions") if isinstance(first.get("activeHealActions"), list) else [])
                    if me_anna_ctl.coerce_text(item.get("laneId")) == "backvoice"
                ),
                {},
            )
            second_action = next(
                (
                    item
                    for item in (second.get("activeHealActions") if isinstance(second.get("activeHealActions"), list) else [])
                    if me_anna_ctl.coerce_text(item.get("laneId")) == "backvoice"
                ),
                {},
            )
            expect(me_anna_ctl.coerce_text(first_action.get("actionId")) == me_anna_ctl.coerce_text(second_action.get("actionId")), "identical reason signature should not duplicate healing actions", failures)

            def fake_notice(_conn, _workspace, action, **kwargs):
                return {
                    "messageId": f"msg-{me_anna_ctl.coerce_text(action.get('laneId'))}",
                    "deliveryStatus": "sent",
                    "sentAt": me_anna_ctl.now_iso(),
                    "summary": me_anna_ctl.coerce_text(action.get("summary")),
                }

            me_anna_ctl.send_healing_operator_notice = fake_notice
            completion_runtime = me_anna_ctl.refresh_lane_health_healing_runtime(
                conn,
                workspace,
                main_runtime,
                persist=True,
                allow_action_mutation=True,
                execute_actions=False,
                immediate_notices=True,
                session_key="agent:main:telegram:direct:test",
            )
            healed_runtime = base_runtime(now_iso)
            healed_runtime = me_anna_ctl.refresh_lane_health_healing_runtime(
                conn,
                workspace,
                healed_runtime,
                persist=True,
                allow_action_mutation=True,
                execute_actions=False,
                immediate_notices=True,
                session_key="agent:main:telegram:direct:test",
            )
            completed_action = healed_runtime.get("lastHealingAction") if isinstance(healed_runtime.get("lastHealingAction"), dict) else {}
            expect(me_anna_ctl.coerce_text(completed_action.get("status")) == "completed", "healthy lane should complete existing healing action", failures)
            expect(bool(me_anna_ctl.coerce_text(completed_action.get("noticeSentAt"))), "completed healing action should record sent notice", failures)

            def fake_guardian_fail(_workspace, _action, **kwargs):
                return {
                    "status": "FAIL",
                    "reason": "guardian restart failed in selftest",
                    "evidencePaths": ["brain/_state/lifecycle/gateway-lifecycle-events.jsonl"],
                }

            me_anna_ctl.run_guardian_healing_action = fake_guardian_fail
            failed_runtime = base_runtime(now_iso)
            failed_runtime["gatewayLifecycle"]["activeIncident"] = {"summary": "Gateway incident active."}
            failed_runtime["gatewayLifecycle"]["summary"] = "Gateway incident active."
            failed_runtime = me_anna_ctl.refresh_lane_health_healing_runtime(
                conn,
                workspace,
                failed_runtime,
                persist=True,
                allow_action_mutation=True,
                execute_actions=True,
                immediate_notices=True,
                session_key="agent:main:telegram:direct:test",
            )
            failed_action = failed_runtime.get("lastHealingAction") if isinstance(failed_runtime.get("lastHealingAction"), dict) else {}
            expect(me_anna_ctl.coerce_text(failed_action.get("status")) == "failed", "failed guardian healing should mark action failed", failures)
            expect(bool(me_anna_ctl.coerce_text(failed_action.get("noticeSentAt"))), "failed healing action should record sent notice", failures)

            def fake_notice_queued(_conn, _workspace, action, **kwargs):
                return {
                    "messageId": f"msgq-{me_anna_ctl.coerce_text(action.get('laneId'))}",
                    "deliveryStatus": "queued",
                    "sentAt": "",
                    "summary": me_anna_ctl.coerce_text(action.get("summary")),
                }

            me_anna_ctl.send_healing_operator_notice = fake_notice_queued
            queued_notice_runtime = base_runtime(now_iso)
            queued_notice_runtime["backvoiceLifecycle"]["available"] = False
            queued_notice_runtime["backvoiceLifecycle"]["phase"] = "unreachable"
            queued_notice_runtime = me_anna_ctl.refresh_lane_health_healing_runtime(
                conn,
                workspace,
                queued_notice_runtime,
                persist=True,
                allow_action_mutation=True,
                execute_actions=False,
                immediate_notices=True,
                session_key="agent:main:telegram:direct:test",
            )
            queued_notice = queued_notice_runtime.get("lastHealingNotice") if isinstance(queued_notice_runtime.get("lastHealingNotice"), dict) else {}
            queued_action = queued_notice_runtime.get("lastHealingAction") if isinstance(queued_notice_runtime.get("lastHealingAction"), dict) else {}
            expect(me_anna_ctl.coerce_text(queued_notice.get("deliveryStatus")) == "queued", "unavailable delivery should leave healing notice queued", failures)
            expect(not me_anna_ctl.coerce_text(queued_action.get("noticeSentAt")), "queued notice must not claim sentAt", failures)

            def fake_failover_notice(_conn, _workspace, failover_state, **kwargs):
                return {
                    "messageId": f"failover-{me_anna_ctl.coerce_text(failover_state.get('activeScenario'))}",
                    "deliveryStatus": "sent",
                    "sentAt": me_anna_ctl.now_iso(),
                    "summary": me_anna_ctl.coerce_text(failover_state.get("summary")),
                }

            me_anna_ctl.send_failover_operator_notice = fake_failover_notice
            failover_notice_runtime = base_runtime(now_iso)
            failover_notice_runtime["gatewayLifecycle"]["activeIncident"] = {"summary": "Gateway incident active."}
            failover_notice_runtime["gatewayLifecycle"]["summary"] = "Gateway incident active."
            failover_notice_runtime = me_anna_ctl.refresh_lane_health_healing_runtime(
                conn,
                workspace,
                failover_notice_runtime,
                persist=True,
                allow_action_mutation=True,
                execute_actions=False,
                immediate_notices=True,
                session_key="agent:main:telegram:direct:test",
            )
            failover_notice = failover_notice_runtime.get("lastFailoverNotice") if isinstance(failover_notice_runtime.get("lastFailoverNotice"), dict) else {}
            expect(me_anna_ctl.coerce_text(failover_notice.get("deliveryStatus")) == "sent", "failover posture change should send an operator notice when immediate notices are enabled", failures)

            guardian_supervision_state = {"count": 0}

            def fake_guardian_view(_workspace):
                guardian_supervision_state["count"] += 1
                if guardian_supervision_state["count"] <= 1:
                    return {
                        "available": True,
                        "running": False,
                        "stale": True,
                        "guardianPid": 0,
                        "heartbeatAt": "",
                        "startupMode": "scheduled_task",
                        "startupCmdExists": False,
                        "scheduledTaskExists": True,
                        "processes": [],
                        "summary": "Gateway port guardian is stale or absent. Startup mode is scheduled_task.",
                        "statePath": str(me_anna_ctl.GUARDIAN_STATE_REL),
                        "startupPath": str(me_anna_ctl.gateway_port_guardian_startup_cmd_path()),
                        "lastUpdatedAt": "",
                    }
                return {
                    "available": True,
                    "running": True,
                    "stale": False,
                    "guardianPid": 4242,
                    "heartbeatAt": now_iso,
                    "startupMode": "scheduled_task",
                    "startupCmdExists": False,
                    "scheduledTaskExists": True,
                    "processes": [{"processId": 4242, "name": "powershell", "commandLine": "gateway-port-guardian.ps1", "startedAt": now_iso}],
                    "summary": "Gateway port guardian is running. Startup mode is scheduled_task.",
                    "statePath": str(me_anna_ctl.GUARDIAN_STATE_REL),
                    "startupPath": str(me_anna_ctl.gateway_port_guardian_startup_cmd_path()),
                    "lastUpdatedAt": now_iso,
                }

            def fake_guardian_supervision(_workspace, **kwargs):
                return {
                    "status": "PASS",
                    "reason": "gateway port guardian is running",
                    "guardianState": fake_guardian_view(_workspace),
                    "evidencePaths": [str(me_anna_ctl.GUARDIAN_STATE_REL)],
                }

            me_anna_ctl.build_gateway_port_guardian_runtime = fake_guardian_view
            me_anna_ctl.run_gateway_port_guardian_supervision_action = fake_guardian_supervision
            guardian_runtime = base_runtime(now_iso)
            guardian_runtime = me_anna_ctl.refresh_lane_health_healing_runtime(
                conn,
                workspace,
                guardian_runtime,
                persist=True,
                allow_action_mutation=True,
                execute_actions=True,
                immediate_notices=False,
                session_key="agent:main:telegram:direct:test",
            )
            guardian_action = guardian_runtime.get("gatewayPortGuardianAction") if isinstance(guardian_runtime.get("gatewayPortGuardianAction"), dict) else {}
            guardian_state = guardian_runtime.get("gatewayPortGuardianState") if isinstance(guardian_runtime.get("gatewayPortGuardianState"), dict) else {}
            expect(me_anna_ctl.coerce_text(guardian_action.get("status")) == "PASS", "stale guardian should be relaunched by healing supervision", failures)
            expect(bool(guardian_state.get("running")), "guardian supervision should refresh runtime to a running guardian state", failures)

            lifecycle_payload = me_anna_ctl.lifecycle_surface_payload(queued_notice_runtime)
            expect("laneHealthState" in lifecycle_payload and isinstance(lifecycle_payload.get("laneHealthState"), dict), "lifecycle surface should include laneHealthState", failures)
            expect("healingState" in lifecycle_payload and isinstance(lifecycle_payload.get("healingState"), dict), "lifecycle surface should include healingState", failures)
            expect("failoverState" in lifecycle_payload and isinstance(lifecycle_payload.get("failoverState"), dict), "lifecycle surface should include failoverState", failures)
            expect("laneHealthSummary" in lifecycle_payload, "lifecycle surface should include laneHealthSummary", failures)
            expect("healingSummary" in lifecycle_payload, "lifecycle surface should include healingSummary", failures)
            expect("failoverSummary" in lifecycle_payload, "lifecycle surface should include failoverSummary", failures)

            expect(body.DEFAULT_PLAN_DEF_BY_ID.get("healing_cycle", {}).get("recurrence") == "every_15m", "healing_cycle plan recurrence should be every_15m", failures)
            expect("healing_cycle" not in body.SLEEP_DEEP_STRETCHED_PLAN_IDS, "healing_cycle should not be stretched during sleep", failures)
            expect("healing_cycle" not in body.SLEEP_SUPPRESSED_PLAN_IDS, "healing_cycle should not be suppressed during sleep", failures)
            expect(body.execution_pool_name_for_plan({"kind": "healing_cycle"}) == "healingCycle", "healing_cycle should use the dedicated healing pool", failures)

            budget_now = me_anna_ctl.now_utc()
            budget_state = body.normalize_budget_state(body.default_budget_state(budget_now), budget_now, dict(body.DEFAULT_CONSTITUTION_CONFIG))
            allowed_healing, healing_reason, _ = body.budget_gate(
                budget_state,
                {"plan_id": "healing_cycle", "kind": "healing_cycle", "payload": {"mode": "heal_in_place"}},
                budget_now,
            )
            expect(allowed_healing, "healing_cycle should be allowed under its dedicated pool", failures)
            body.apply_execution_budget(budget_state, {"plan_id": "healing_cycle", "kind": "healing_cycle", "payload": {"mode": "heal_in_place"}})
            expect(int(((budget_state.get("executionPools") or {}).get("healingCycle") or {}).get("used") or 0) == 1, "healing_cycle should consume the dedicated healing pool", failures)

            def fake_healing_runner(_workspace, payload, **kwargs):
                return {
                    "status": "PASS",
                    "reason": "healing cycle selftest pass",
                    "evidencePaths": ["brain/_state/lifecycle/healing-state.json"],
                    "activeHealActions": [],
                    "lastHealingAction": {},
                    "lastHealingNotice": {},
                }

            body.run_controller_healing_cycle = fake_healing_runner
            plan_result = body.plan_healing_cycle(
                workspace,
                {
                    "plan_id": "healing_cycle",
                    "kind": "healing_cycle",
                    "payload": {
                        "executeActions": True,
                        "immediateNotices": True,
                        "guardianTimeoutSeconds": 240,
                    },
                },
            )
            expect(str(plan_result.get("status")) == "PASS", "healing_cycle body plan should run through the body plan handler", failures)
        finally:
            me_anna_ctl.send_healing_operator_notice = original_notice
            me_anna_ctl.send_failover_operator_notice = original_failover_notice
            me_anna_ctl.run_guardian_healing_action = original_guardian
            me_anna_ctl.build_backvoice_worker_runtime = original_backvoice_worker_runtime
            me_anna_ctl.backvoice_worker_autostart_state = original_backvoice_worker_autostart
            me_anna_ctl.run_backvoice_worker_healing_action = original_backvoice_worker_healing
            me_anna_ctl.run_gateway_port_guardian_supervision_action = original_guardian_supervision
            me_anna_ctl.build_gateway_port_guardian_runtime = original_guardian_view
            body.run_controller_healing_cycle = original_healing_runner
            conn.close()

        if failures:
            print(f"FAIL {len(failures)}")
            for failure in failures:
                print(f"- {failure}")
            return 1
        print("PASS healing_failover_selftest")
        return 0
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
