#!/usr/bin/env python3
from __future__ import annotations

import json
import pathlib
import shutil
import tempfile

import me_anna_call_budget
import me_anna_ctl_core
import me_anna_notice_truth
import me_anna_request_attribution


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="main-budget-provenance-truth-"))
    (workspace / "brain" / "_state").mkdir(parents=True, exist_ok=True)
    conn = me_anna_ctl_core.connect_db(workspace)
    try:
        write_json(
            workspace / me_anna_ctl_core.CONTROLLER_DAEMON_STATE_REL,
            {
                "kind": "me_anna_controller_daemon_state_v1",
                "available": True,
                "ready": True,
                "host": "127.0.0.1",
                "port": 18796,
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
                "duplicatePids": [],
                "singletonState": "healthy",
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
                "worker": {"running": True, "processId": 5555, "workerCount": 1},
                "summary": "body loop healthy",
                "canonicalPid": 5555,
                "canonicalStartedAt": "2026-04-01T10:58:00Z",
                "canonicalSource": "lock_pid",
                "duplicatePids": [],
                "singletonState": "healthy",
                "lastSingletonDecision": "adopted_lock_pid",
                "lastSingletonDecisionAt": "2026-04-01T11:00:00Z",
            },
        )
        write_json(
            workspace / me_anna_ctl_core.BODY_LOOP_STATE_REL,
            {
                "available": True,
                "running": True,
                "workerPid": 5555,
                "workerCount": 1,
                "canonicalPid": 5555,
                "canonicalStartedAt": "2026-04-01T10:58:00Z",
                "canonicalSource": "lock_pid",
                "duplicatePids": [],
                "singletonState": "healthy",
                "lastSingletonDecision": "adopted_lock_pid",
                "lastSingletonDecisionAt": "2026-04-01T11:00:00Z",
                "summary": "body loop healthy",
                "lastUpdatedAt": "2026-04-01T11:00:00Z",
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
                "summary": "Backvoice worker is ready.",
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
                "actions": [],
                "summary": "empty",
                "lastUpdatedAt": "2026-04-01T11:00:00Z",
            },
        )

        huge_sections = [
            {"key": "control_plane", "bucket": "hidden", "text": ("ME-ANNA Control Plane (auto): " + ("persistent hidden core " * 120000))},
            {"key": "dispatches", "bucket": "tool_output", "text": ("dispatch detail " * 25000), "compactText": "dispatch compacted"},
            {"key": "memories", "bucket": "tool_output", "text": ("recall detail " * 25000), "compactText": "recall compacted"},
            {"key": "continuity", "bucket": "hidden", "text": ("continuity residue " * 40000), "compactText": "continuity trimmed"},
        ]
        budget = me_anna_call_budget.apply_main_turn_budget_policy(
            prompt_text="hello from operator",
            context_sections=huge_sections,
            model_ref="gpt-5.4",
        )
        expect(str(budget.get("policyAction")) == "fail_closed", "oversized ordinary main turn should fail closed", failures)
        budget_state = me_anna_call_budget.record_budget_observation(
            workspace,
            {
                **budget,
                "requestId": "req-main-budget",
                "turnId": "turn-main-budget",
                "sessionKey": "agent:main:test",
                "createdAt": "2026-04-01T11:05:00Z",
            },
            recorded_call=False,
        )
        expect(
            str(((budget_state.get("state") or {}) if isinstance(budget_state.get("state"), dict) else {}).get("latestOverBudgetDecision", {}).get("policyAction"))
            == "fail_closed",
            "budget state should retain the latest over-budget fail-closed decision",
            failures,
        )

        route_driven_workspace = pathlib.Path(tempfile.mkdtemp(prefix="main-budget-route-driven-"))
        try:
            (route_driven_workspace / "brain" / "_state").mkdir(parents=True, exist_ok=True)
            conn2 = me_anna_ctl_core.connect_db(route_driven_workspace)
            conn2.close()
            write_json(
                route_driven_workspace / me_anna_ctl_core.CONTROLLER_DAEMON_STATE_REL,
                {
                    "kind": "me_anna_controller_daemon_state_v1",
                    "available": True,
                    "ready": True,
                    "host": "127.0.0.1",
                    "port": 18796,
                    "pid": 1111,
                    "summary": "Controller daemon is ready.",
                    "lastUpdatedAt": "2026-04-01T11:00:00Z",
                },
            )
            original_parse_json_stdin = me_anna_ctl_core.parse_json_stdin
            try:
                me_anna_ctl_core.parse_json_stdin = lambda: {
                    "sessionKey": "agent:main:test",
                    "agentId": "main",
                    "prompt": "how about now, the same?",
                    "routeDecision": {
                        "status": "PASS",
                        "role": "main",
                        "turnMode": "interactive_execute",
                        "rolloutMode": "cutover",
                        "routeFrame": {
                            "primary_family": "continuity_reentry",
                            "modifier_families": [],
                            "requested_mode": "inspect",
                            "change_target": "none",
                            "confidence": 0.7,
                            "context_slices": ["base", "continuity_reentry"],
                            "heavy_mutation_unlocked": False,
                            "invocation_class": "semantic_route",
                            "reasoning": "continuity check",
                            "suppressed_triggers": [],
                        },
                        "backvoiceRequirement": {"required": False, "reason": ""},
                        "contextSliceIds": ["base", "continuity_reentry"],
                        "audit": {},
                    },
                }
                route_result = me_anna_ctl_core.cmd_turn_start(type("Args", (), {"workspace": str(route_driven_workspace)})())
                expect(bool(route_result.get("mainCallBudget")), "route-driven ordinary turn should still emit mainCallBudget", failures)
                expect(bool(route_result.get("mainRequestAttribution")), "route-driven ordinary turn should still emit mainRequestAttribution", failures)
            finally:
                me_anna_ctl_core.parse_json_stdin = original_parse_json_stdin
        finally:
            shutil.rmtree(route_driven_workspace, ignore_errors=True)

        ordinary_main = me_anna_ctl_core.record_ordinary_main_turn_attribution(
            workspace,
            turn_id="turn-main-1",
            session_key="agent:main:test",
            success=True,
            payload={
                "callMetadata": {
                    "requestId": "req-main-1",
                    "traceId": "trace-main-1",
                    "providerRef": "openai-codex",
                    "gatewayRef": "none",
                    "authProfileRef": "openai-codex:default",
                    "accountRef": "account:main-test|email:main@example.test",
                    "modelRef": "gpt-5.4",
                    "inputTokens": 1800,
                    "outputTokens": 120,
                    "totalTokens": 1920,
                }
            },
            turn_state_bundle={
                "mainRequestAttribution": {"requestId": "req-main-1", "traceId": "trace-main-1"},
                "mainCallBudget": {
                    "visiblePromptTokens": 120,
                    "hiddenContextTokens": 1500,
                    "toolOutputTokens": 180,
                    "totalInputTokens": 1800,
                    "budgetClass": "normal",
                    "policyAction": "allow",
                },
            },
        )
        expect(bool(ordinary_main.get("recorded")), "ordinary main turn attribution should record once", failures)
        request_state = me_anna_request_attribution.load_state(workspace)
        provenance = me_anna_request_attribution.provider_provenance_summary(request_state)
        expect(str((provenance.get("latestMainCall") or {}).get("requestId")) == "req-main-1", "latest main call should come from ordinary main attribution", failures)
        expect(str((provenance.get("latestMainCall") or {}).get("accountRef")) == "account:main-test|email:main@example.test", "main accountRef should stay explicit", failures)

        me_anna_request_attribution.record_call(
            workspace,
            {
                "requestId": "req-backvoice-1",
                "turnId": "turn-backvoice-1",
                "sessionKey": "agent:main:test",
                "lane": "backvoice",
                "callClass": "backvoice_consult",
                "providerRef": "openai-codex",
                "gatewayRef": "backvoice_gateway",
                "accountRef": "account:backvoice-test|email:backvoice@example.test",
                "authProfileRef": "fastlane-backvoice",
                "modelRef": "gpt-5.4",
                "inputTokens": 400,
                "outputTokens": 80,
                "totalTokens": 480,
                "visiblePromptTokens": 0,
                "hiddenContextTokens": 400,
                "toolOutputTokens": 0,
                "budgetClass": "unknown",
                "policyAction": "allow",
                "status": "pass",
                "latencyMs": 1200,
                "traceId": "trace-backvoice-1",
                "createdAt": "2026-04-01T11:06:00Z",
            },
        )

        decision = me_anna_notice_truth.classify_notice_truth(
            action_id="heal-1",
            lane="gateway",
            action_class="guardian_restart",
            before_pid=18004,
            after_pid=18004,
            before_start_time="2026-04-01T10:00:00Z",
            after_start_time="2026-04-01T10:00:00Z",
            verified_healthy=True,
            explicit_service_transition=False,
            operator_requested=False,
            closes_surfaced_alert=False,
        )
        expect(str(decision.get("noticeTruthClass")) == "restart_attempt_finished_without_proven_pid_change", "same-pid recovery should not claim restart completed", failures)
        expect(not bool(decision.get("surfaceAllowed")), "low-value same-pid recovery should be suppressed by default", failures)
        me_anna_notice_truth.record_notice_truth(workspace, decision)

        failover_recovery_decision = me_anna_ctl_core.failover_notice_truth_decision(
            {
                "activeScenario": "healthy",
                "actingMode": "main_execute",
                "consequencePosture": "normal",
                "lastTransitionAt": "2026-04-01T11:07:00Z",
            },
            {
                "activeScenario": "backvoice_degraded",
                "actingMode": "main_without_backvoice",
                "consequencePosture": "normal",
                "lastOperatorNotice": {"deliveryStatus": "sent"},
            },
        )
        expect(str(failover_recovery_decision.get("noticeTruthClass")) == "recovery_completed", "healthy failover recovery should classify as recovery_completed", failures)
        expect(bool(failover_recovery_decision.get("surfaceAllowed")), "healthy failover recovery should surface only when it closes a surfaced alert", failures)

        snapshot = me_anna_ctl_core.build_controller_hot_read_snapshot(workspace)
        status_view = snapshot.get("statusView") if isinstance(snapshot.get("statusView"), dict) else {}
        budget_summary = status_view.get("mainCallBudgetSummary") if isinstance(status_view.get("mainCallBudgetSummary"), dict) else {}
        provenance_summary = status_view.get("providerProvenanceSummary") if isinstance(status_view.get("providerProvenanceSummary"), dict) else {}
        notice_truth_summary = status_view.get("noticeTruthSummary") if isinstance(status_view.get("noticeTruthSummary"), dict) else {}
        expect(str((budget_summary.get("latestOverBudgetDecision") or {}).get("policyAction")) == "fail_closed", "hot status should surface latest over-budget decision", failures)
        expect(str((provenance_summary.get("latestBackvoiceCall") or {}).get("requestId")) == "req-backvoice-1", "hot status should surface latest backvoice provenance", failures)
        expect(str((notice_truth_summary.get("latestDecision") or {}).get("noticeTruthClass")) == "restart_attempt_finished_without_proven_pid_change", "hot status should surface latest notice truth class", failures)
    finally:
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: main_call_budget_provider_provenance_notice_truth_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
