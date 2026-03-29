#!/usr/bin/env python3
"""Live Temporal mirror sync selftest against a reachable local Temporal server."""

from __future__ import annotations

import asyncio
import pathlib
import subprocess
import sys
import tempfile
import time
import uuid

import me_anna_ctl
import me_anna_outbound_actions
import me_anna_temporal_law
import me_anna_temporal_mirror
import me_anna_temporal_runtime
from compaction_truth_selftest import call_with_payload


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


async def _query_workflow_state(workspace: pathlib.Path, workflow_id: str) -> dict[str, object]:
    config = me_anna_temporal_runtime.load_temporal_runtime_config(workspace)
    client = await me_anna_temporal_runtime.connect_temporal_client_async(config)
    handle = client.get_workflow_handle(workflow_id)
    state = await handle.query("state")
    return state if isinstance(state, dict) else {}


def main() -> int:
    failures: list[str] = []
    if not me_anna_temporal_runtime.temporal_sdk_available():
        print("SKIP temporal_mirror_live_selftest (Temporal Python SDK not installed)")
        return 0

    runtime_state = me_anna_temporal_runtime.review_temporal_runtime(
        pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace"),
        source_ref="temporal_mirror_live_selftest_preflight",
        attempt_connect=True,
    )
    if not runtime_state.get("connected"):
        print(f"SKIP temporal_mirror_live_selftest (Temporal server not reachable on {me_anna_temporal_runtime.coerce_text(runtime_state.get('endpoint')) or 'configured endpoint'})")
        return 0

    workspace = pathlib.Path(tempfile.mkdtemp(prefix="temporal-mirror-live-"))
    task_queue = f"me-anna-outbound-live-{uuid.uuid4().hex[:8]}"
    live_runtime_template = me_anna_temporal_runtime.load_temporal_runtime_config(pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace"))
    me_anna_temporal_runtime.write_json_file(
        workspace / me_anna_temporal_runtime.TEMPORAL_RUNTIME_CONFIG_REL,
        {
            "enabled": True,
            "mirrorMode": True,
            "liveExecutionEnabled": False,
            "endpoint": str(live_runtime_template.get("endpoint") or runtime_state.get("endpoint") or "127.0.0.1:9233"),
            "namespace": str(live_runtime_template.get("namespace") or runtime_state.get("namespace") or "default"),
            "taskQueue": task_queue,
            "workerIdentity": f"me-anna-temporal-live-worker-{uuid.uuid4().hex[:6]}",
        },
    )
    me_anna_temporal_law.write_intent_state(
        workspace,
        {
            "entries": [
                {
                    "temporalIntentId": f"ti-live-selftest-{uuid.uuid4().hex[:8]}",
                    "domainKey": "operator_contact",
                    "executorKey": "operator_message_delivery",
                    "state": "queued",
                    "proposalOnly": False,
                    "channel": "telegram",
                    "summary": "Live mirror selftest intent",
                    "requestedDispatchCount": 1,
                    "proofRequired": True,
                    "windowStartAt": "2026-03-28T00:00:00Z",
                    "windowEndAt": "",
                    "dispatchSchedule": [],
                }
            ]
        },
    )

    worker_script = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_temporal_worker.py")
    proc = subprocess.Popen(
        [sys.executable, str(worker_script), "--workspace", str(workspace)],
        cwd=str(worker_script.parent),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        time.sleep(2.5)
        mirror_state = me_anna_temporal_mirror.sync_temporal_mirror(
            workspace,
            source_ref="temporal_mirror_live_selftest",
            dry_run=False,
        )

        entries = mirror_state.get("entries") if isinstance(mirror_state.get("entries"), list) else []
        expect(len(entries) == 1, "live mirror sync should produce one mirror entry", failures)
        entry = entries[0] if entries else {}
        expect(str(entry.get("mirrorStatus") or "").strip() == "synced", "live mirror sync should mark the entry as synced", failures)
        expect(bool(str(entry.get("temporalRunId") or "").strip()), "live mirror sync should write a temporalRunId", failures)
        expect("synchronized" in str(entry.get("temporalExecutionSummary") or "").lower(), "live mirror sync summary should say synchronized", failures)
        expect("mirror_active" in str(entry.get("temporalExecutionSummary") or "").lower(), "live mirror sync summary should say the workflow is mirror_active", failures)
        workflow_id = str(entry.get("temporalWorkflowId") or "").strip()
        run_id = str(entry.get("temporalRunId") or "").strip()
        expect(bool(workflow_id), "live mirror sync should write a workflow id", failures)
        expect(bool(run_id), "live mirror sync should write a run id", failures)

        refreshed_intent_state = me_anna_temporal_law.load_intent_state(workspace)
        refreshed_entries = refreshed_intent_state.get("entries") if isinstance(refreshed_intent_state.get("entries"), list) else []
        refreshed = refreshed_entries[0] if refreshed_entries else {}
        expect(str(refreshed.get("temporalMirrorState") or "").strip() == "synced", "canonical intent should receive temporalMirrorState=synced", failures)
        expect(bool(str(refreshed.get("temporalRunId") or "").strip()), "canonical intent should receive the mirrored run id", failures)

        me_anna_outbound_action_workspace = pathlib.Path(tempfile.mkdtemp(prefix="temporal-mirror-live-auto-"))
        me_anna_temporal_runtime.write_json_file(
            me_anna_outbound_action_workspace / me_anna_temporal_runtime.TEMPORAL_RUNTIME_CONFIG_REL,
            {
                "enabled": True,
                "mirrorMode": True,
                "liveExecutionEnabled": False,
                "endpoint": str(live_runtime_template.get("endpoint") or runtime_state.get("endpoint") or "127.0.0.1:9233"),
                "namespace": str(live_runtime_template.get("namespace") or runtime_state.get("namespace") or "default"),
                "taskQueue": task_queue,
                "workerIdentity": f"me-anna-temporal-live-worker-{uuid.uuid4().hex[:6]}",
            },
        )
        me_anna_ctl.write_operator_directives_state(
            me_anna_outbound_action_workspace,
            {
                "directives": [{"directiveId": "directive-contact-active-001", "status": "active", "domain": "contact_initiation", "subjectKey": "contact:operator", "summary": "Contact permission is active.", "createdAt": "2026-03-25T12:00:00Z"}],
                "activeDirectives": [{"directiveId": "directive-contact-active-001", "status": "active", "domain": "contact_initiation", "subjectKey": "contact:operator", "summary": "Contact permission is active.", "createdAt": "2026-03-25T12:00:00Z"}],
            },
        )
        live_request = me_anna_outbound_actions.ingest_explicit_request(
            me_anna_outbound_action_workspace,
            prompt="send me 1 message after 4 minutes from this one.",
            session_key="agent:main:test-live-auto-sync",
            source_turn_id=f"turn-live-auto-{uuid.uuid4().hex[:8]}",
            directives_state=me_anna_ctl.load_operator_directives_state(me_anna_outbound_action_workspace),
            permission_override=False,
        )
        expect(live_request.get("status") == "PASS", "live auto-sync seed request should open an outbound action", failures)
        live_action = live_request.get("action") if isinstance(live_request.get("action"), dict) else {}
        auto_intent = me_anna_temporal_law.sync_outbound_action(
            me_anna_outbound_action_workspace,
            live_action,
            source_ref="temporal_mirror_live_selftest_auto",
        )
        expect(str(auto_intent.get("temporalMirrorState") or "").strip() == "synced", "sync_outbound_action should auto-sync the live mirror when runtime is enabled", failures)
        expect(bool(str(auto_intent.get("temporalRunId") or "").strip()), "sync_outbound_action auto-sync should return a temporal run id", failures)

        chained_workspace = pathlib.Path(tempfile.mkdtemp(prefix="temporal-mirror-live-chain-"))
        me_anna_temporal_runtime.write_json_file(
            chained_workspace / me_anna_temporal_runtime.TEMPORAL_RUNTIME_CONFIG_REL,
            {
                "enabled": True,
                "mirrorMode": True,
                "liveExecutionEnabled": True,
                "endpoint": str(live_runtime_template.get("endpoint") or runtime_state.get("endpoint") or "127.0.0.1:9233"),
                "namespace": str(live_runtime_template.get("namespace") or runtime_state.get("namespace") or "default"),
                "taskQueue": task_queue,
                "workerIdentity": f"me-anna-temporal-live-worker-{uuid.uuid4().hex[:6]}",
                "controllerDeliveryEnabled": True,
                "controllerDeliveryDryRun": False,
            },
        )
        me_anna_ctl.write_operator_directives_state(
            chained_workspace,
            {
                "directives": [{"directiveId": "directive-contact-active-001", "status": "active", "domain": "contact_initiation", "subjectKey": "contact:operator", "summary": "Contact permission is active.", "createdAt": "2026-03-25T12:00:00Z"}],
                "activeDirectives": [{"directiveId": "directive-contact-active-001", "status": "active", "domain": "contact_initiation", "subjectKey": "contact:operator", "summary": "Contact permission is active.", "createdAt": "2026-03-25T12:00:00Z"}],
            },
        )
        first_turn = call_with_payload(
            me_anna_ctl.cmd_turn_start,
            {
                "prompt": "send me 1 message after 4 minutes from this one",
                "agentId": "main",
                "sessionKey": "agent:main:test-live-chain",
                "sourceSurface": "telegram",
            },
            workspace=chained_workspace,
        )
        second_turn = call_with_payload(
            me_anna_ctl.cmd_turn_start,
            {
                "prompt": "and another message, one minute after the already scheduled one.",
                "agentId": "main",
                "sessionKey": "agent:main:test-live-chain",
                "sourceSurface": "telegram",
            },
            workspace=chained_workspace,
        )
        chained_action_id = str(second_turn.get("outboundActionId") or "").strip()
        chained_snapshot = me_anna_outbound_actions.build_action_truth_snapshot(chained_workspace, chained_action_id)
        chained_action = chained_snapshot.get("action") if isinstance(chained_snapshot.get("action"), dict) else {}
        chained_schedule = chained_action.get("dispatchSchedule") if isinstance(chained_action.get("dispatchSchedule"), list) else []
        expect(chained_action_id == str(first_turn.get("outboundActionId") or "").strip(), "chained live fast path should keep the same action id", failures)
        expect(int(chained_action.get("desiredDispatchCount") or 0) == 2, "chained live fast path should create a two-dispatch action", failures)
        expect(len(chained_schedule) == 2, "chained live fast path should have two dispatch slots", failures)
        if len(chained_schedule) >= 2:
            queued_action = me_anna_outbound_actions.mark_action_queued(
                chained_workspace,
                action_id=chained_action_id,
                operator_message_id="temporal-chain-slot1-msg",
                delivery_queue_id="temporal-chain-slot1-queue",
                source_ref="temporal_mirror_live_selftest_chain",
            )
            sent_action = me_anna_outbound_actions.mark_action_delivery_result(
                chained_workspace,
                action_id=chained_action_id,
                operator_message_id="temporal-chain-slot1-msg",
                delivery_status="sent",
                sent_at="2026-03-28T00:00:10Z",
                source_ref="temporal_mirror_live_selftest_chain",
            )
            expect(bool(queued_action), "first chained slot should queue successfully in the live mirror selftest", failures)
            expect(bool(sent_action), "first chained slot should accept a sent proof in the live mirror selftest", failures)
            refreshed_intent = me_anna_temporal_law.sync_outbound_action(
                chained_workspace,
                sent_action if isinstance(sent_action, dict) else chained_action,
                source_ref="temporal_mirror_live_selftest_chain_refresh",
            )
            expect(str(refreshed_intent.get("temporalMirrorState") or "").strip() == "synced", "sync_outbound_action should resync the chained intent after slot 1 send", failures)
            workflow_state = asyncio.run(_query_workflow_state(chained_workspace, f"temporal-intent:ti-{chained_action_id}"))
            expect(str(workflow_state.get("nextEligibleAt") or "").strip() == str((chained_schedule[1] if isinstance(chained_schedule[1], dict) else {}).get("notBefore") or "").strip(), "workflow should retarget nextEligibleAt to the second slot start after slot 1 is sent", failures)
            expect(int(refreshed_intent.get("remainingDispatchCount") or 0) == 1, "canonical intent should still see one remaining dispatch after slot 1 send", failures)
            expect(str(workflow_state.get("intentState") or "").strip() == "partially_dispatched", "workflow state should track the partially_dispatched post-slot-1 state", failures)

        terminal_intent = {
            **refreshed,
            "state": "superseded",
            "updatedAt": me_anna_temporal_runtime.now_iso(),
        }
        me_anna_temporal_law.write_intent_state(
            workspace,
            {
                **refreshed_intent_state,
                "entries": [terminal_intent],
            },
        )

        terminal_mirror_state = me_anna_temporal_mirror.sync_temporal_mirror(
            workspace,
            source_ref="temporal_mirror_live_selftest_terminal",
            dry_run=False,
        )
        terminal_entries = terminal_mirror_state.get("entries") if isinstance(terminal_mirror_state.get("entries"), list) else []
        terminal_entry = terminal_entries[0] if terminal_entries else {}
        expect(str(terminal_entry.get("mirrorStatus") or "").strip() == "terminal", "terminal mirror sync should mark the entry as terminal", failures)
        expect("closed" in str(terminal_entry.get("temporalExecutionSummary") or "").lower(), "terminal mirror sync should confirm the workflow was closed", failures)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except Exception:
            proc.kill()
            proc.wait(timeout=8)

    if failures:
        raise SystemExit("FAIL temporal_mirror_live_selftest\n- " + "\n- ".join(failures))
    print("PASS temporal_mirror_live_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
