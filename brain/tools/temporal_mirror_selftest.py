#!/usr/bin/env python3
"""Temporal mirror scaffold regression selftest."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl
import me_anna_outbound_actions
import me_anna_temporal_law
import me_anna_temporal_mirror
import me_anna_temporal_runtime
from compaction_truth_selftest import call_with_payload


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="temporal-mirror-"))
    sdk_available = me_anna_temporal_runtime.temporal_sdk_available()
    live_runtime_template = me_anna_temporal_runtime.load_temporal_runtime_config(pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace"))

    me_anna_temporal_runtime.write_json_file(
        workspace / me_anna_temporal_runtime.TEMPORAL_RUNTIME_CONFIG_REL,
        {
            "enabled": True,
            "mirrorMode": True,
            "liveExecutionEnabled": False,
            "endpoint": str(live_runtime_template.get("endpoint") or "127.0.0.1:9233"),
            "namespace": str(live_runtime_template.get("namespace") or "default"),
            "taskQueue": "me-anna-outbound",
            "workerIdentity": "me-anna-temporal-worker-selftest",
        },
    )

    intent_state = me_anna_temporal_law.write_intent_state(
        workspace,
        {
            "entries": [
                {
                    "temporalIntentId": "ti-outbound-selftest-001",
                    "domainKey": "operator_contact",
                    "executorKey": "operator_message_delivery",
                    "state": "due",
                    "proposalOnly": False,
                    "sessionKey": "agent:main:test",
                    "summary": "Outbound selftest intent",
                    "dispatchSchedule": [],
                },
                {
                    "temporalIntentId": "ti-approval-selftest-001",
                    "domainKey": "approval_request",
                    "executorKey": "approval_review_queue",
                    "state": "due",
                    "proposalOnly": False,
                    "sessionKey": "agent:main:test",
                    "summary": "Approval selftest intent",
                    "dispatchSchedule": [],
                },
            ]
        },
    )
    expect(bool(intent_state.get("entries")), "seed intent state should contain entries", failures)

    sync_result = call_with_payload(
        me_anna_ctl.cmd_temporal_mirror_sync,
        {"dryRun": True, "sourceRef": "temporal-mirror-selftest"},
        workspace=workspace,
    )
    expect(sync_result.get("status") == "PASS", "temporal-mirror-sync should pass", failures)
    mirror_state = sync_result.get("temporalMirrorState") if isinstance(sync_result.get("temporalMirrorState"), dict) else {}
    entries = mirror_state.get("entries") if isinstance(mirror_state.get("entries"), list) else []
    expect(len(entries) == 1, "temporal mirror should only track operator-contact intents in the first scaffold", failures)
    expect(bool(mirror_state.get("configured")), "temporal mirror should inherit configured=true from the enabled runtime config", failures)
    entry = entries[0] if entries else {}
    expect(me_anna_ctl.coerce_text(entry.get("temporalIntentId")) == "ti-outbound-selftest-001", "mirror entry should track the outbound temporal intent", failures)
    expect(me_anna_ctl.coerce_text(entry.get("temporalWorkflowId")) == "temporal-intent:ti-outbound-selftest-001", "mirror entry should derive the canonical workflow id", failures)
    expect(me_anna_ctl.coerce_text(entry.get("workflowType")) == "OutboundCheckInWorkflow", "mirror entry should assign the outbound workflow type", failures)
    expect(me_anna_ctl.coerce_text(entry.get("mirrorStatus")) == "planned", "mirror scaffold should stay planned in dry-run mode", failures)
    expect("sdkAvailable" in entry, "mirror entry should disclose sdk availability", failures)
    expect(bool(entry.get("configured")), "mirror entry should expose configured=true when runtime config is enabled", failures)
    if sdk_available:
        expect("dry-run mode only" in me_anna_ctl.coerce_text(entry.get("temporalExecutionSummary")), "configured mirror entry should describe dry-run synchronization when SDK is present", failures)
    else:
        expect("SDK is not installed" in me_anna_ctl.coerce_text(entry.get("temporalExecutionSummary")), "mirror entry should explain missing SDK when Temporal SDK is absent", failures)

    refreshed_intent_state = me_anna_temporal_law.load_intent_state(workspace)
    refreshed_entries = refreshed_intent_state.get("entries") if isinstance(refreshed_intent_state.get("entries"), list) else []
    outbound_intent = next((item for item in refreshed_entries if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("temporalIntentId")) == "ti-outbound-selftest-001"), {})
    approval_intent = next((item for item in refreshed_entries if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("temporalIntentId")) == "ti-approval-selftest-001"), {})
    expect(me_anna_ctl.coerce_text(outbound_intent.get("temporalWorkflowId")) == "temporal-intent:ti-outbound-selftest-001", "outbound intent should receive the temporal workflow linkage field", failures)
    expect(me_anna_ctl.coerce_text(outbound_intent.get("temporalMirrorState")) == "planned", "outbound intent should receive the mirror state linkage field", failures)
    expect(bool(me_anna_ctl.coerce_text(outbound_intent.get("lastTemporalSyncAt"))), "outbound intent should record lastTemporalSyncAt", failures)
    expect(bool(me_anna_ctl.coerce_text(outbound_intent.get("temporalExecutionSummary"))), "outbound intent should record temporalExecutionSummary", failures)
    expect(not bool(me_anna_ctl.coerce_text(approval_intent.get("temporalWorkflowId"))), "non-outbound temporal intents should not be mirrored in the first scaffold", failures)

    review_result = call_with_payload(
        me_anna_ctl.cmd_temporal_mirror_review,
        {},
        workspace=workspace,
    )
    expect(review_result.get("status") == "PASS", "temporal-mirror-review should pass", failures)
    expect(bool(review_result.get("temporalMirrorState")), "temporal-mirror-review should expose temporalMirrorState", failures)

    auto_workspace = pathlib.Path(tempfile.mkdtemp(prefix="temporal-mirror-auto-"))
    me_anna_ctl.write_operator_directives_state(
        auto_workspace,
        {
            "directives": [
                {
                    "directiveId": "directive-contact-active-001",
                    "status": "active",
                    "domain": "contact_initiation",
                    "subjectKey": "contact:operator",
                    "summary": "Contact permission is active.",
                    "createdAt": "2026-03-25T12:00:00Z",
                }
            ],
            "activeDirectives": [
                {
                    "directiveId": "directive-contact-active-001",
                    "status": "active",
                    "domain": "contact_initiation",
                    "subjectKey": "contact:operator",
                    "summary": "Contact permission is active.",
                    "createdAt": "2026-03-25T12:00:00Z",
                }
            ],
        },
    )
    auto_request = me_anna_outbound_actions.ingest_explicit_request(
        auto_workspace,
        prompt="send me 1 message after 4 minutes from this one.",
        session_key="agent:main:test-auto-sync",
        source_turn_id="turn-auto-sync-001",
        directives_state=me_anna_ctl.load_operator_directives_state(auto_workspace),
        permission_override=False,
    )
    expect(auto_request.get("status") == "PASS", "auto-sync seed request should open an outbound action", failures)
    auto_action = auto_request.get("action") if isinstance(auto_request.get("action"), dict) else {}
    auto_intent = me_anna_temporal_law.sync_outbound_action(
        auto_workspace,
        auto_action,
        source_ref="temporal_mirror_selftest_auto",
    )
    expect(bool(me_anna_ctl.coerce_text(auto_intent.get("temporalWorkflowId"))), "sync_outbound_action should auto-populate temporal workflow linkage", failures)
    expect(me_anna_ctl.coerce_text(auto_intent.get("temporalMirrorState")) == "planned", "disabled/default auto mirror should still project planned mirror state", failures)
    auto_mirror_state = me_anna_temporal_mirror.load_temporal_mirror_state(auto_workspace)
    auto_entries = auto_mirror_state.get("entries") if isinstance(auto_mirror_state.get("entries"), list) else []
    expect(len(auto_entries) == 1, "auto mirror sync should write one mirror entry without an explicit mirror command", failures)
    auto_entry = auto_entries[0] if auto_entries else {}
    expect(me_anna_ctl.coerce_text(auto_entry.get("temporalWorkflowId")) == me_anna_ctl.coerce_text(auto_intent.get("temporalWorkflowId")), "auto mirror state should match the canonical intent workflow id", failures)
    expect(me_anna_ctl.coerce_text(auto_entry.get("mirrorStatus")) == "planned", "auto mirror state should stay planned when runtime config is disabled", failures)
    second_sync = me_anna_temporal_mirror.auto_sync_temporal_mirror(
        auto_workspace,
        source_ref="temporal_mirror_selftest_auto_repeat",
        temporal_intent_id=me_anna_ctl.coerce_text(auto_intent.get("temporalIntentId")),
    )
    second_entries = second_sync.get("entries") if isinstance(second_sync.get("entries"), list) else []
    expect(len(second_entries) == 1, "targeted auto mirror sync should not duplicate entries for the same intent", failures)

    if failures:
        raise SystemExit("FAIL temporal_mirror_selftest\n- " + "\n- ".join(failures))
    print("PASS temporal_mirror_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
