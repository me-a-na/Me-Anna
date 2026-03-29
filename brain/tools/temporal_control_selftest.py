#!/usr/bin/env python3
"""Temporal law rewrite regression selftest."""

from __future__ import annotations

import pathlib
import sqlite3
import tempfile

import body_v1_tick_once
import me_anna_ctl
import me_anna_outbound_actions
import me_anna_temporal_law
from compaction_truth_selftest import call_with_payload


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="temporal-law-"))
    me_anna_ctl.connect_db(workspace).close()

    me_anna_ctl.write_operator_directives_state(
        workspace,
        {
            "directives": [
                {
                    "directiveId": "directive-contact-active-001",
                    "status": "active",
                    "domain": "contact_initiation",
                    "subjectKey": "contact:operator",
                    "summary": "Contact permission is active.",
                    "createdAt": "2026-03-26T00:00:00Z",
                }
            ],
            "activeDirectives": [
                {
                    "directiveId": "directive-contact-active-001",
                    "status": "active",
                    "domain": "contact_initiation",
                    "subjectKey": "contact:operator",
                    "summary": "Contact permission is active.",
                    "createdAt": "2026-03-26T00:00:00Z",
                }
            ],
        },
    )

    me_anna_ctl.write_operator_reciprocity_state(
        workspace,
        {
            "available": True,
            "presenceState": "dormant",
            "silenceClass": "long_silence",
            "idleMinutes": 300,
            "queuedCheckinCandidate": {
                "questionKey": "operator-long-silence-checkin",
                "initiativeClass": "checkin",
                "reasonClass": "unattended_duration",
                "title": "Long silence check-in",
                "summary": "Operator silence is prolonged; a bounded check-in is due.",
                "openedAt": "2026-03-26T00:00:00Z",
                "nextEligibleAt": "2026-03-26T00:00:00Z",
                "dueNow": True,
                "deliveryState": "queued_only",
                "deliveryPipelineState": "",
            },
            "queuedApprovalCandidate": {
                "initiativeClass": "approval_request",
                "reasonClass": "approval_boundary_pending",
                "title": "Approval request: bounded capability change",
                "summary": "A bounded approval request is pending.",
                "proposalKey": "approval-proposal-001",
                "proposalInstanceId": "proposal-instance-001",
                "boundaryInstanceId": "boundary-instance-001",
                "approvalBoundary": "explicit_approval_required",
                "approvalStopAt": "stop after one unsent operator-facing approval draft",
                "sourceGapId": "gap-approval-001",
                "openedAt": "2026-03-26T00:00:00Z",
                "nextEligibleAt": "2026-03-26T00:00:00Z",
                "deliveryState": "queued_for_review",
                "reviewRequirementClass": "operator_facing_boundary_crossing",
            },
        },
    )

    me_anna_ctl.write_json_file(
        workspace / me_anna_ctl.WAKE_STATE_REL,
        {
            "kind": "me_anna_wake_state_v1",
            "available": True,
            "activeRequests": [
                {
                    "wakeId": "wake-001",
                    "targetLane": "backvoice",
                    "reason": "continuity_attention",
                    "status": "active",
                    "summary": "Continuity attention is active and visible to the wake queue.",
                    "createdAt": "2026-03-26T00:00:00Z",
                    "detail": {},
                }
            ],
        },
    )

    me_anna_ctl.write_json_file(
        workspace / me_anna_ctl.STAGE_RESUME_STATE_REL,
        me_anna_ctl.normalize_stage_resume_state(
            {
                "resumeId": "resume-001",
                "checkpointKind": "canonical",
                "stage": "S4",
                "step": "phase-b-validation",
                "status": "blocked",
                "nextCommand": "python brain/tools/example.py",
                "nextStageNumber": 4,
                "summary": "Stage resume is blocked by the current checkpoint contract.",
                "blockedBy": ["checkpoint_contract_incomplete"],
            }
        ),
    )

    outbound_request = me_anna_outbound_actions.ingest_explicit_request(
        workspace,
        prompt="message me within the next 2 minutes from this message",
        session_key="agent:main:test",
        source_turn_id="turn-temporal-001",
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
        permission_override=False,
    )
    expect(outbound_request.get("status") == "PASS", "timed contact request should still open the outbound specialization", failures)
    action = outbound_request.get("action") if isinstance(outbound_request.get("action"), dict) else {}
    multi_schedule = me_anna_outbound_actions.build_dispatch_schedule(
        action_id="oa-schedule-selftest",
        count=2,
        not_before="2026-03-26T00:00:00Z",
        due_by="2026-03-26T00:10:00Z",
        first_message="first",
        followup_message="second",
    )
    short_schedule = me_anna_outbound_actions.build_dispatch_schedule(
        action_id="oa-schedule-short-selftest",
        count=2,
        not_before="2026-03-26T00:00:00Z",
        due_by="2026-03-26T00:05:00Z",
        first_message="first",
        followup_message="second",
    )
    expect(
        me_anna_ctl.coerce_text((multi_schedule[1] if len(multi_schedule) > 1 else {}).get("notBefore")) == "2026-03-26T00:05:00Z",
        "two sends in ten minutes should space the second slot at five minutes, not at the window edge",
        failures,
    )
    expect(
        me_anna_ctl.coerce_text((short_schedule[1] if len(short_schedule) > 1 else {}).get("notBefore")) == "2026-03-26T00:02:00Z",
        "two sends in five minutes should no longer inherit the old ten-minute minimum spacing",
        failures,
    )
    synced_intent = me_anna_temporal_law.sync_outbound_action(workspace, action, source_ref="temporal-selftest")
    expect(bool(me_anna_ctl.coerce_text(synced_intent.get("temporalIntentId"))), "outbound action should sync into a canonical temporal intent", failures)
    unproven_dispatch_intent = me_anna_temporal_law.build_outbound_temporal_intent(
        {
            **action,
            "actionId": "oa-unproven-selftest-001",
            "state": "sent",
            "proofPath": "",
            "dispatchSchedule": [
                {
                    "slotId": "oa-unproven-selftest-001-slot-1",
                    "index": 0,
                    "notBefore": "2026-03-26T00:00:00Z",
                    "dueBy": "2026-03-26T00:02:00Z",
                    "state": "sent",
                    "operatorMessageId": "msg-unproven-selftest-001",
                    "deliveryQueueId": "queue-unproven-selftest-001",
                    "proofPath": "",
                    "messageText": "No proof yet.",
                }
            ],
        }
    )
    expect(me_anna_ctl.coerce_text(unproven_dispatch_intent.get("state")) != "dispatched", "temporal intent should not claim dispatched without proof-bearing slot evidence", failures)
    expect(int(unproven_dispatch_intent.get("completedDispatchCount") or 0) == 0, "unproven sent slot should not count as a completed dispatch", failures)
    deduped_intent_state = me_anna_temporal_law.normalize_intent_state(
        {
            "entries": [
                {
                    "temporalIntentId": "ti-ti-duplicate-selftest-001",
                    "state": "scheduled",
                    "updatedAt": "2026-03-26T00:00:00Z",
                    "requestedDispatchCount": 1,
                    "completedDispatchCount": 0,
                    "dispatchSchedule": [],
                },
                {
                    "temporalIntentId": "ti-duplicate-selftest-001",
                    "state": "queued",
                    "updatedAt": "2026-03-26T01:00:00Z",
                    "requestedDispatchCount": 1,
                    "completedDispatchCount": 0,
                    "dispatchSchedule": [],
                },
            ]
        }
    )
    deduped_intents = deduped_intent_state.get("entries") if isinstance(deduped_intent_state.get("entries"), list) else []
    deduped_intent = deduped_intents[0] if deduped_intents else {}
    expect(len(deduped_intents) == 1, "duplicate temporal intents with the same canonical id should collapse to one record", failures)
    expect(me_anna_ctl.coerce_text(deduped_intent.get("temporalIntentId")) == "ti-duplicate-selftest-001", "duplicate temporal intent ids should normalize repeated ti- prefixes", failures)
    expect(me_anna_ctl.coerce_text(deduped_intent.get("state")) == "queued", "temporal intent dedupe should keep the more advanced queued duplicate", failures)
    pruned_intent_state = me_anna_temporal_law.normalize_intent_state(
        {
            "entries": [
                *[
                    {
                        "temporalIntentId": f"ti-expired-prune-{idx:02d}",
                        "state": "expired",
                        "updatedAt": f"2026-03-26T00:{idx:02d}:00Z",
                        "requestedDispatchCount": 1,
                        "completedDispatchCount": 0,
                        "dispatchSchedule": [],
                    }
                    for idx in range(40)
                ],
                {
                    "temporalIntentId": "ti-active-prune-001",
                    "state": "due",
                    "updatedAt": "2026-03-27T00:00:00Z",
                    "requestedDispatchCount": 1,
                    "completedDispatchCount": 0,
                    "dispatchSchedule": [],
                },
            ]
        }
    )
    pruned_intents = pruned_intent_state.get("entries") if isinstance(pruned_intent_state.get("entries"), list) else []
    expect(any(me_anna_ctl.coerce_text(item.get("temporalIntentId")) == "ti-active-prune-001" for item in pruned_intents if isinstance(item, dict)), "active temporal intents should survive live-state pruning", failures)
    expect(len(pruned_intents) <= me_anna_temporal_law.TEMPORAL_INTENT_RECENT_TERMINAL_KEEP + 1, "live temporal intent state should prune old terminal history", failures)
    db_path = workspace / "brain" / "_state" / "brain.db"
    with sqlite3.connect(str(db_path), timeout=30) as conn:
        row = conn.execute(
            "SELECT due_at, kind, status FROM future_plans WHERE plan_id = ? LIMIT 1;",
            (me_anna_temporal_law.TEMPORAL_RECONCILE_PLAN_ID,),
        ).fetchone()
    expect(bool(row), "temporal sync should register a future_plans alarm row", failures)
    if row:
        expect(str(row[1]) == me_anna_temporal_law.TEMPORAL_RECONCILE_KIND, "temporal alarm row should use temporal_intent_reconcile kind", failures)
        expect(str(row[2]) == "active", "temporal alarm row should stay active", failures)
        expect(bool(me_anna_temporal_law.parse_iso(row[0])), "temporal alarm row should store a real due_at", failures)
        first_slot_at = me_anna_ctl.coerce_text((action.get("dispatchSchedule") if isinstance(action.get("dispatchSchedule"), list) else [{}])[0].get("notBefore")) if isinstance(action.get("dispatchSchedule"), list) and action.get("dispatchSchedule") else ""
    slot_selection_time = me_anna_temporal_law.parse_iso(first_slot_at) or me_anna_temporal_law.now_dt()
    expect(
        me_anna_temporal_law.next_pending_slot_due_at(synced_intent, current_time=slot_selection_time) == first_slot_at,
        "temporal slot selection should wake on the earliest pending slot, not the window edge",
        failures,
    )
    partial_dispatch_intent = me_anna_temporal_law.normalize_intent_record(
        {
            "temporalIntentId": "ti-partial-dispatch-selftest-001",
            "domainKey": "operator_contact",
            "executorKey": "operator_message_delivery",
            "state": "partially_dispatched",
            "windowStartAt": "2026-03-26T00:00:00Z",
            "windowEndAt": "2026-03-26T00:02:00Z",
            "requestedDispatchCount": 2,
            "completedDispatchCount": 1,
            "remainingDispatchCount": 1,
            "dispatchSchedule": [
                {
                    "slotId": "ti-partial-dispatch-selftest-001-slot-1",
                    "index": 0,
                    "windowStartAt": "2026-03-26T00:00:00Z",
                    "windowEndAt": "2026-03-26T00:01:00Z",
                    "state": "dispatched",
                    "operatorMessageId": "msg-partial-dispatch-selftest-001",
                    "proofRef": "brain/_state/lifecycle/outbound-action-proofs/partial-dispatch-selftest-001.json",
                },
                {
                    "slotId": "ti-partial-dispatch-selftest-001-slot-2",
                    "index": 1,
                    "windowStartAt": "2026-03-26T00:01:00Z",
                    "windowEndAt": "2026-03-26T00:02:00Z",
                    "state": "pending",
                },
            ],
        }
    )
    partial_before_due = me_anna_temporal_law.evaluate_intent(
        partial_dispatch_intent,
        signals_by_id={},
        current_time=me_anna_temporal_law.parse_iso("2026-03-26T00:00:30Z") or me_anna_temporal_law.now_dt(),
    )
    partial_when_due = me_anna_temporal_law.evaluate_intent(
        partial_dispatch_intent,
        signals_by_id={},
        current_time=me_anna_temporal_law.parse_iso("2026-03-26T00:01:05Z") or me_anna_temporal_law.now_dt(),
    )
    expect(
        me_anna_ctl.coerce_text(partial_before_due.get("state")) == "partially_dispatched",
        "partially dispatched intent should stay partially_dispatched before the next slot opens",
        failures,
    )
    expect(
        me_anna_ctl.coerce_text(partial_before_due.get("nextEligibleAt")) == "2026-03-26T00:01:00Z",
        "partially dispatched intent should keep the next slot start as nextEligibleAt before it opens",
        failures,
    )
    expect(
        me_anna_ctl.coerce_text(partial_when_due.get("state")) == "due",
        "partially dispatched intent should become due again when the next pending slot opens",
        failures,
    )
    queued_past_window_intent = me_anna_temporal_law.normalize_intent_record(
        {
            "temporalIntentId": "ti-queued-past-window-selftest-001",
            "domainKey": "operator_contact",
            "executorKey": "operator_message_delivery",
            "state": "queued",
            "windowStartAt": "2026-03-26T00:00:00Z",
            "windowEndAt": "2026-03-26T00:01:00Z",
            "requestedDispatchCount": 1,
            "completedDispatchCount": 0,
            "remainingDispatchCount": 1,
            "dispatchSchedule": [
                {
                    "slotId": "ti-queued-past-window-selftest-001-slot-1",
                    "index": 0,
                    "windowStartAt": "2026-03-26T00:00:00Z",
                    "windowEndAt": "2026-03-26T00:01:00Z",
                    "state": "queued",
                    "operatorMessageId": "msg-queued-past-window-selftest-001",
                    "queueId": "queue-queued-past-window-selftest-001",
                }
            ],
        }
    )
    queued_past_window = me_anna_temporal_law.evaluate_intent(
        queued_past_window_intent,
        signals_by_id={},
        current_time=me_anna_temporal_law.parse_iso("2026-03-26T00:02:30Z") or me_anna_temporal_law.now_dt(),
    )
    expect(
        me_anna_ctl.coerce_text(queued_past_window.get("state")) == "queued",
        "queued operator-contact intent should stay queued after the due window while delivery is still pending",
        failures,
    )
    constitution = dict(body_v1_tick_once.DEFAULT_CONSTITUTION_CONFIG)
    budget_state = body_v1_tick_once.normalize_budget_state({}, me_anna_temporal_law.now_dt(), constitution)
    budget_state["executionPools"]["background"]["used"] = budget_state["executionPools"]["background"]["limit"]
    allowed, reason, _ = body_v1_tick_once.budget_gate(
        budget_state,
        {"kind": "temporal_intent_reconcile", "payload": {}},
        me_anna_temporal_law.now_dt(),
    )
    expect(body_v1_tick_once.execution_pool_name_for_plan({"kind": "temporal_intent_reconcile"}) == "temporalIntentReconcile", "temporal reconcile should use its own execution pool", failures)
    expect(allowed, f"temporal reconcile should not be blocked when only background budget is exhausted (got {reason})", failures)

    affect_result = me_anna_temporal_law.ingest_affect_request(
        workspace,
        prompt="you can contact me when you miss me",
        session_key="agent:main:test",
        source_turn_id="turn-affect-001",
        source_directive_id="directive-contact-active-001",
    )
    expect(affect_result.get("status") == "PASS", "affect-style prompt should become a named signal temporal intent", failures)

    reconcile_direct = me_anna_temporal_law.reconcile(
        workspace,
        outbound_state=me_anna_outbound_actions.load_state(workspace),
        reciprocity_state=me_anna_ctl.load_operator_reciprocity_state(workspace),
        stage_resume_state=me_anna_ctl.read_json(workspace / me_anna_ctl.STAGE_RESUME_STATE_REL, {}),
        wake_state=me_anna_ctl.read_json(workspace / me_anna_ctl.WAKE_STATE_REL, {}),
        source_ref="temporal-selftest",
    )
    expect(reconcile_direct.get("status") == "PASS", "direct temporal reconcile should pass", failures)
    time_state = reconcile_direct.get("timeState") if isinstance(reconcile_direct.get("timeState"), dict) else {}
    expect(bool(time_state.get("available")), "time-state should be available", failures)
    intents = (reconcile_direct.get("temporalIntentState") if isinstance(reconcile_direct.get("temporalIntentState"), dict) else {}).get("entries") if isinstance(reconcile_direct.get("temporalIntentState"), dict) else []
    domain_keys = {me_anna_ctl.coerce_text(item.get("domainKey")) for item in intents if isinstance(item, dict)}
    expect("operator_contact" in domain_keys, "operator_contact should be a first-class temporal domain", failures)
    expect("approval_request" in domain_keys, "approval_request should be a first-class temporal domain", failures)
    expect("consult_followup" in domain_keys, "consult_followup should be a first-class temporal domain", failures)
    expect("internal_controller_task" in domain_keys, "internal_controller_task should be a first-class temporal domain", failures)
    long_silence_intents = [
        item
        for item in intents
        if isinstance(item, dict)
        and me_anna_ctl.coerce_text(item.get("domainKey")) == "operator_contact"
        and me_anna_ctl.coerce_text(item.get("triggerKind")) == "long_silence"
    ]
    expect(len(long_silence_intents) == 1, "long-silence intent should have a single canonical temporal record, not both projection and reciprocity duplicates", failures)
    transition_events = reconcile_direct.get("transitionEvents") if isinstance(reconcile_direct.get("transitionEvents"), list) else []
    expect(bool(transition_events), "temporal reconcile should emit transition events when state changes occur", failures)
    for idx, event in enumerate(transition_events[:3], start=1):
        detail = event.get("detail") if isinstance(event.get("detail"), dict) else {}
        expect(bool(me_anna_ctl.coerce_text(event.get("temporalIntentId"))), f"transition event {idx} should carry temporalIntentId", failures)
        expect(bool(me_anna_ctl.coerce_text(event.get("eventKind"))), f"transition event {idx} should carry eventKind", failures)
        expect(bool(me_anna_ctl.coerce_text(detail.get("toState"))), f"transition event {idx} should carry detail.toState", failures)
        expect("sourceRef" in detail, f"transition event {idx} should carry detail.sourceRef", failures)

    reconcile_cmd = call_with_payload(
        me_anna_ctl.cmd_temporal_law_reconcile,
        {"sourceRef": "temporal-selftest"},
        workspace=workspace,
    )
    expect(reconcile_cmd.get("status") == "PASS", "controller temporal-law-reconcile should pass", failures)
    expect(bool(reconcile_cmd.get("queuedOperatorContacts")), "temporal-law-reconcile should queue at least one operator-contact temporal intent", failures)
    expect(bool(reconcile_cmd.get("queuedMessageIds")), "temporal-law-reconcile should return queuedMessageIds so body delivery can run", failures)
    expect(bool(reconcile_cmd.get("queuedApprovalIntents")), "temporal-law-reconcile should create an approval review packet through temporal law", failures)

    cleanup_conn = me_anna_ctl.connect_db(workspace)
    expired_queue = me_anna_ctl.record_idle_queue_item(
        cleanup_conn,
        {
            "reflectionId": "reflection-expired-001",
            "sessionKey": "agent:main:test",
            "mode": "operator_reciprocity",
            "title": "Expired queued action",
            "summary": "Queued operator message should be suppressed after the action window dies.",
            "scratchPath": "",
            "packetId": "",
            "significance": 0.6,
            "surfaced": False,
        },
        "important",
        {
            "initiativeClass": "checkin",
            "reasonClass": "timed_commitment",
            "questionKey": "outbound-action:expired-selftest:1",
            "replyRequired": False,
            "followupLevel": 0,
            "riskClass": "low_risk",
            "shouldPause": False,
            "deliveryState": "queued_operator_message",
        },
        [],
    )
    expired_message = me_anna_ctl.create_operator_message(
        cleanup_conn,
        workspace,
        expired_queue,
        "important",
        "Expired queued action",
        "This queued message should be suppressed once the action is expired.",
        "The action window is already dead.",
        "No operator reply is required.",
        "telegram",
        "",
        "",
        [],
    )
    me_anna_ctl.update_idle_queue_item(
        cleanup_conn,
        me_anna_ctl.coerce_text(expired_queue.get("queueId")),
        state="message_queued",
        operatorMessageId=me_anna_ctl.coerce_text(expired_message.get("messageId")),
    )
    expired_action = me_anna_outbound_actions.upsert_action(
        workspace,
        {
            "actionId": "oa-expired-selftest-001",
            "actionKind": "timed_commitment",
            "sessionKey": "agent:main:test",
            "sourceTurnId": "turn-expired-selftest-001",
            "channel": me_anna_outbound_actions.TELEGRAM_CHANNEL,
            "permissionState": "active",
            "reviewRequirementClass": "none",
            "priority": 900,
            "notBefore": "2026-03-26T00:00:00Z",
            "dueBy": "2026-03-26T00:01:00Z",
            "desiredDispatchCount": 1,
            "completedDispatchCount": 0,
            "state": "queued",
            "lastOperatorMessageId": me_anna_ctl.coerce_text(expired_message.get("messageId")),
            "deliveryQueueId": me_anna_ctl.coerce_text(expired_queue.get("queueId")),
            "summary": "Expired queued action selftest",
            "sourceKind": "operator_prompt",
            "dispatchSchedule": [
                {
                    "slotId": "oa-expired-selftest-001-slot-1",
                    "index": 0,
                    "notBefore": "2026-03-26T00:00:00Z",
                    "dueBy": "2026-03-26T00:01:00Z",
                    "state": "queued",
                    "operatorMessageId": me_anna_ctl.coerce_text(expired_message.get("messageId")),
                    "deliveryQueueId": me_anna_ctl.coerce_text(expired_queue.get("queueId")),
                    "messageText": "Expired queued action selftest",
                }
            ],
        },
        supersede_same_kind=False,
    )
    expired_intent = me_anna_temporal_law.sync_outbound_action(workspace, expired_action, source_ref="temporal-selftest-expired")
    expired_projection = me_anna_temporal_law.projection_action_from_intent(expired_intent)
    suppressed_expired = me_anna_ctl.suppress_expired_outbound_messages(
        cleanup_conn,
        workspace,
        [expired_projection],
        source_ref="temporal-selftest-expired",
    )
    suppressed_message_row = me_anna_ctl.fetch_operator_message_row(cleanup_conn, me_anna_ctl.coerce_text(expired_message.get("messageId"))) or {}
    suppressed_queue_row = me_anna_ctl.fetch_idle_queue_item(cleanup_conn, me_anna_ctl.coerce_text(expired_queue.get("queueId"))) or {}
    cleanup_conn.close()
    expired_runtime_state = me_anna_outbound_actions.load_state(workspace)
    expired_runtime_action = next(
        (
            item
            for item in (expired_runtime_state.get("actions") if isinstance(expired_runtime_state.get("actions"), list) else [])
            if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("actionId")) == "oa-expired-selftest-001"
        ),
        {},
    )
    expect(bool(suppressed_expired), "expired queued outbound messages should be suppressed instead of hanging pending", failures)
    expect(me_anna_ctl.coerce_text(suppressed_message_row.get("status")) == "suppressed", "expired queued operator message should be marked suppressed", failures)
    expect(me_anna_ctl.coerce_text(suppressed_queue_row.get("state")) == "hold", "expired queued idle queue item should be moved to hold", failures)
    expect(me_anna_ctl.coerce_text(expired_runtime_action.get("state")) == "expired", "expired queued outbound action should stay expired after suppression cleanup", failures)

    review_cmd = call_with_payload(me_anna_ctl.cmd_temporal_law_review, {}, workspace=workspace)
    expect(review_cmd.get("status") == "PASS", "temporal-law-review should pass", failures)
    expect(bool(me_anna_ctl.coerce_text(review_cmd.get("timeSummary"))), "temporal-law-review should expose timeSummary", failures)
    expect(bool(review_cmd.get("temporalIntentState")), "temporal-law-review should expose temporalIntentState", failures)
    expect(bool(review_cmd.get("temporalLawState")), "temporal-law-review should expose temporalLawState", failures)
    pending_active = review_cmd.get("activeOutboundAction") if isinstance(review_cmd.get("activeOutboundAction"), dict) else {}
    latest_outbound_proof = review_cmd.get("latestOutboundProof") if isinstance(review_cmd.get("latestOutboundProof"), dict) else {}
    if me_anna_ctl.coerce_text(pending_active.get("actionId")) == me_anna_ctl.coerce_text(action.get("actionId")):
        if me_anna_ctl.coerce_text(pending_active.get("state")) == "pending":
            expect(not bool(latest_outbound_proof), "pending current action should not borrow stale proof from another action", failures)
        elif me_anna_ctl.coerce_text(pending_active.get("state")) == "queued":
            expect(me_anna_ctl.coerce_text(latest_outbound_proof.get("actionId")) == me_anna_ctl.coerce_text(action.get("actionId")), "queued current action should surface only its own queued proof", failures)
            expect(me_anna_ctl.coerce_text(latest_outbound_proof.get("deliveryStatus")) == "queued_operator_message", "queued current action should surface queued_operator_message proof, not a sent proof", failures)

    if failures:
        raise SystemExit("FAIL temporal_control_selftest\n- " + "\n- ".join(failures))
    print("PASS temporal_control_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
