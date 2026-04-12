#!/usr/bin/env python3
"""Outbound action bridge regression selftest."""

from __future__ import annotations

import json
import pathlib
import tempfile
from datetime import timedelta
from zoneinfo import ZoneInfo

import me_anna_ctl
import me_anna_ctl_core
import me_anna_outbound_actions
import me_anna_temporal_law
from compaction_truth_selftest import call_with_payload


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def expect_slot_shape(slot: dict, label: str, failures: list[str]) -> None:
    required_fields = (
        "slotId",
        "notBefore",
        "dueBy",
        "state",
        "deliveryQueueId",
        "operatorMessageId",
        "proofPath",
        "attemptedAt",
        "sentAt",
        "failureClass",
    )
    for field in required_fields:
        expect(field in slot, f"{label} should expose {field}", failures)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="outbound-action-"))
    now_dt = me_anna_outbound_actions.parse_iso(me_anna_ctl.now_iso()) or me_anna_outbound_actions.parse_iso("2026-03-26T00:00:00Z")
    checkin_anchor = (now_dt - timedelta(hours=2)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    recent_contact = (now_dt - timedelta(hours=6)).replace(microsecond=0).isoformat().replace("+00:00", "Z")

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
    me_anna_ctl.write_operator_reciprocity_state(
        workspace,
        {
            "available": True,
            "presenceState": "dormant",
            "lastOperatorActivityAt": recent_contact,
            "silenceClass": "long_silence",
            "lastContactAt": recent_contact,
            "queuedCheckinCandidate": {
                "questionKey": "operator-long-silence-checkin",
                "initiativeClass": "checkin",
                "reasonClass": "long_silence",
                "title": "Long silence check-in",
                "summary": "Operator silence is prolonged; a bounded check-in is queued and blocked while readiness remains deferred.",
                "replyRequired": False,
                "followupLevel": 0,
                "openedAt": checkin_anchor,
                "nextEligibleAt": checkin_anchor,
                "riskClass": "low_risk",
                "shouldPause": False,
                "deliveryState": "queued_for_review",
                "deliveryPipelineState": "pending_backvoice",
                "deliveryReadinessState": "pending_review",
            },
        },
    )

    reconcile_result = me_anna_outbound_actions.reconcile(
        workspace,
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
        reciprocity_state=me_anna_ctl.load_operator_reciprocity_state(workspace),
        source_ref="selftest",
    )
    expect(reconcile_result.get("status") == "PASS", "outbound reconcile should run", failures)
    migrated = reconcile_result.get("migratedAction") if isinstance(reconcile_result.get("migratedAction"), dict) else {}
    expect(me_anna_ctl.coerce_text(migrated.get("actionKind")) == "long_silence_checkin", "long silence check-in should migrate into outbound action state", failures)
    eligible = reconcile_result.get("eligibleActions") if isinstance(reconcile_result.get("eligibleActions"), list) else []
    expect(bool(eligible), "long silence action should become eligible when contact permission is active", failures)

    queue_result = call_with_payload(
        me_anna_ctl.cmd_outbound_action_reconcile,
        {"sessionKey": "agent:main:test", "sourceRef": "outbound-selftest"},
        workspace=workspace,
    )
    expect(queue_result.get("status") == "PASS", "controller outbound-action-reconcile command should pass", failures)
    queued_actions = queue_result.get("queuedActions") if isinstance(queue_result.get("queuedActions"), list) else []
    expect(bool(queued_actions), "outbound-action-reconcile should queue an eligible action into operator_messages", failures)
    queued_action = queued_actions[0] if queued_actions else {}
    expect(me_anna_ctl.coerce_text(queued_action.get("state")) == "queued", "queued action should move to queued state", failures)
    expect(bool(me_anna_ctl.coerce_text(queued_action.get("lastOperatorMessageId"))), "queued action should record operatorMessageId", failures)
    expect(bool(me_anna_ctl.coerce_text(queued_action.get("proofPath"))), "queued action should write a proof artifact", failures)

    delivered = me_anna_outbound_actions.mark_action_delivery_result(
        workspace,
        action_id=me_anna_ctl.coerce_text(queued_action.get("actionId")),
        operator_message_id=me_anna_ctl.coerce_text(queued_action.get("lastOperatorMessageId")),
        delivery_status="sent",
        sent_at="2026-03-25T13:00:00Z",
        source_ref="outbound-selftest",
    )
    expect(me_anna_ctl.coerce_text(delivered.get("state")) == "sent", "delivery result should close the action as sent", failures)
    expect((workspace / pathlib.Path(me_anna_ctl.coerce_text(delivered.get("proofPath")))).exists(), "delivery result should keep a proof file on disk", failures)

    timed_request = me_anna_outbound_actions.ingest_explicit_request(
        workspace,
        prompt="send two different messages at different times within an hour",
        session_key="agent:main:test",
        source_turn_id="turn-explicit-001",
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
        permission_override=False,
    )
    expect(timed_request.get("status") == "PASS", "explicit timed request should open an outbound action", failures)
    timed_action = timed_request.get("action") if isinstance(timed_request.get("action"), dict) else {}
    timed_schedule = timed_action.get("dispatchSchedule") if isinstance(timed_action.get("dispatchSchedule"), list) else []
    expect(me_anna_ctl.coerce_text(timed_action.get("actionKind")) == "timed_commitment", "explicit timed request should become a timed_commitment", failures)
    expect(int(timed_action.get("desiredDispatchCount") or 0) == 2, "timed commitment should keep the requested dispatch count", failures)
    expect(len(timed_schedule) == 2, "timed commitment should split into two dispatch slots", failures)
    for idx, slot in enumerate(timed_schedule, start=1):
        expect_slot_shape(slot if isinstance(slot, dict) else {}, f"timed schedule slot {idx}", failures)
    queued_partial = me_anna_outbound_actions.mark_action_queued(
        workspace,
        action_id=me_anna_ctl.coerce_text(timed_action.get("actionId")),
        operator_message_id="msg-partial-selftest-001",
        delivery_queue_id="queue-partial-selftest-001",
        source_ref="selftest-partial",
    )
    partial_sent = me_anna_outbound_actions.mark_action_delivery_result(
        workspace,
        action_id=me_anna_ctl.coerce_text(timed_action.get("actionId")),
        operator_message_id="msg-partial-selftest-001",
        delivery_status="sent",
        sent_at="2026-03-25T13:00:00Z",
        source_ref="selftest-partial",
    )
    partial_action_state = me_anna_outbound_actions.load_state(workspace)
    partial_action = next(
        (
            item
            for item in (partial_action_state.get("actions") if isinstance(partial_action_state.get("actions"), list) else [])
            if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("actionId")) == me_anna_ctl.coerce_text(timed_action.get("actionId"))
        ),
        {},
    )
    partial_intent = me_anna_temporal_law.sync_outbound_action(workspace, partial_action, source_ref="selftest-partial")
    expect(bool(queued_partial), "partial timed action should queue its first slot", failures)
    expect(bool(partial_sent), "partial timed action should accept a proof-bearing sent result", failures)
    expect(int(partial_action.get("completedDispatchCount") or 0) == 1, "partial timed action should count one completed dispatch after the first send", failures)
    expect(me_anna_ctl.coerce_text(partial_action.get("state")) != "sent", "partial timed action should not promote the whole action to sent after only one slot", failures)
    expect(me_anna_ctl.coerce_text(partial_intent.get("state")) == "partially_dispatched", "partial timed action should project to a partially_dispatched temporal intent", failures)
    expect(int(partial_intent.get("completedDispatchCount") or 0) == 1, "partial temporal intent should count one completed dispatch", failures)
    expect(me_anna_ctl.coerce_text(partial_intent.get("latestDispatchResult")) == "success", "partial temporal intent should keep success as the latest dispatch result", failures)

    natural_request = me_anna_outbound_actions.ingest_explicit_request(
        workspace,
        prompt="Contact me twice, seperate turns, winthin the next 10 minutes from this message",
        session_key="agent:main:test",
        source_turn_id="turn-explicit-typo-001",
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
        permission_override=False,
    )
    expect(natural_request.get("status") == "PASS", "natural typo-heavy outbound request should still open an outbound action", failures)
    natural_action = natural_request.get("action") if isinstance(natural_request.get("action"), dict) else {}
    natural_schedule = natural_action.get("dispatchSchedule") if isinstance(natural_action.get("dispatchSchedule"), list) else []
    expect(me_anna_ctl.coerce_text(natural_action.get("actionKind")) == "timed_commitment", "twice + winthin next 10 minutes should become timed_commitment", failures)
    expect(int(natural_action.get("desiredDispatchCount") or 0) == 2, "twice should preserve a two-dispatch request", failures)
    expect(len(natural_schedule) == 2, "twice should create two dispatch slots", failures)
    for idx, slot in enumerate(natural_schedule, start=1):
        expect_slot_shape(slot if isinstance(slot, dict) else {}, f"natural schedule slot {idx}", failures)
    natural_due = me_anna_outbound_actions.parse_iso(natural_action.get("dueBy"))
    natural_start = me_anna_outbound_actions.parse_iso(natural_action.get("notBefore"))
    natural_window_minutes = int(round((natural_due - natural_start).total_seconds() / 60.0)) if natural_due and natural_start else 0
    expect(8 <= natural_window_minutes <= 12, "next 10 minutes should stay near a 10-minute due window", failures)

    capability_prompt = "in 5 minutes from this message, i want you to message me and tell me what exactly are your capabilities, what do you think you miss and need implemented."
    capability_spec = me_anna_outbound_actions.request_spec_from_prompt(capability_prompt)
    expect(bool(capability_spec.get("requestsOutboundContact")), "capability follow-up prompt should still count as outbound contact", failures)
    expect(bool(capability_spec.get("explicitWindow")), "capability follow-up prompt should preserve its explicit window", failures)
    expect(me_anna_ctl.coerce_text(capability_spec.get("actionKind")) == "timed_commitment", "capability follow-up prompt should map to timed_commitment", failures)
    capability_request = me_anna_outbound_actions.ingest_explicit_request(
        workspace,
        prompt=capability_prompt,
        session_key="agent:main:test",
        source_turn_id="turn-explicit-capability-followup-001",
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
        permission_override=False,
    )
    expect(capability_request.get("status") == "PASS", "capability follow-up prompt should open a bounded outbound action", failures)
    capability_action = capability_request.get("action") if isinstance(capability_request.get("action"), dict) else {}
    expect(me_anna_ctl.coerce_text(capability_action.get("actionKind")) == "timed_commitment", "capability follow-up action should stay timed_commitment", failures)

    delayed_spec = me_anna_outbound_actions.request_spec_from_prompt("send me 1 message after 4 minutes from this one.")
    expect(bool(delayed_spec.get("explicitWindow")), "after 4 minutes should count as an explicit timed outbound request", failures)
    expect(bool(delayed_spec.get("exactDelay")), "after 4 minutes should preserve exact delayed-anchor semantics", failures)
    expect(int(delayed_spec.get("delayMinutes") or 0) == 4, "after 4 minutes should parse a 4-minute delay", failures)
    expect(me_anna_ctl.coerce_text(delayed_spec.get("actionKind")) == "timed_commitment", "after 4 minutes should map to timed_commitment", failures)

    delayed_request = me_anna_outbound_actions.ingest_explicit_request(
        workspace,
        prompt="send me 1 message after 4 minutes from this one.",
        session_key="agent:main:test",
        source_turn_id="turn-explicit-delay-001",
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
        permission_override=False,
    )
    expect(delayed_request.get("status") == "PASS", "delayed outbound request should open an outbound action", failures)
    delayed_action = delayed_request.get("action") if isinstance(delayed_request.get("action"), dict) else {}
    delayed_schedule = delayed_action.get("dispatchSchedule") if isinstance(delayed_action.get("dispatchSchedule"), list) else []
    delayed_packet = delayed_action.get("deferredTaskPacket") if isinstance(delayed_action.get("deferredTaskPacket"), dict) else {}
    expect(me_anna_ctl.coerce_text(delayed_action.get("actionKind")) == "timed_commitment", "delayed outbound request should become timed_commitment", failures)
    expect(len(delayed_schedule) == 1, "single delayed outbound request should create one dispatch slot", failures)
    expect(me_anna_ctl.coerce_text(delayed_packet.get("contentDirectiveClass")) == "generic_followthrough_checkin", "timed prompt without content clause should create a generic followthrough deferred task packet", failures)
    expect(me_anna_ctl.coerce_text(delayed_packet.get("executorLane")) == "main_with_backvoice_draft", "timed deferred packet should preserve the main_with_backvoice_draft executor lane", failures)
    delayed_due = me_anna_outbound_actions.parse_iso(delayed_action.get("dueBy"))
    delayed_start = me_anna_outbound_actions.parse_iso(delayed_action.get("notBefore"))
    delayed_delay_minutes = int(round((delayed_start - me_anna_outbound_actions.parse_iso(delayed_action.get("createdAt"))).total_seconds() / 60.0)) if delayed_start and me_anna_outbound_actions.parse_iso(delayed_action.get("createdAt")) else 0
    delayed_window_span = int(round((delayed_due - delayed_start).total_seconds() / 60.0)) if delayed_due and delayed_start else 0
    expect(3 <= delayed_delay_minutes <= 5, "after 4 minutes should move notBefore roughly 4 minutes after creation", failures)
    expect(delayed_window_span == 1, "exact delayed send should keep a narrow one-minute due window after notBefore", failures)

    delayed_canonical, delayed_meta = me_anna_ctl.canonicalize_future_action_proposal(
        "send me 1 message after 4 minutes from this one.",
        {},
        workspace=workspace,
        session_key="agent:main:test",
        source_surface="telegram",
        message_timestamp="",
        runtime=me_anna_ctl.ensure_runtime_defaults({}),
    )
    expect(bool(delayed_meta.get("obviousTimedOutbound")), "controller canonicalization should treat after 4 minutes as obvious timed outbound", failures)
    expect(me_anna_ctl.coerce_text(delayed_canonical.get("proposalClass")) == "temporal_outbound", "after 4 minutes should canonicalize to temporal_outbound", failures)
    expect("after 4 minute" in me_anna_ctl.coerce_text(delayed_canonical.get("canonicalRestatement")).lower(), "canonical restatement should preserve delayed-anchor wording", failures)
    preview = me_anna_ctl_core.outbound_prompt_preview(
        {
            "canonicalPromptText": "",
            "canonicalIntentSummary": "Contact me twice within the next 10 minutes from this message",
            "summary": """Conversation info (untrusted metadata):
```json
{"message_id":"2083","sender_id":"685428367","sender":"therap"}
```
Sender (untrusted metadata):
```json
{"label":"therap"}
```""",
        },
        "Outbound action expired before delivery.",
    )
    expect(preview == "Contact me twice within the next 10 minutes from this message", "outbound prompt preview should prefer canonical intent summary over contaminated transport residue", failures)

    clustered_three_spec = me_anna_outbound_actions.request_spec_from_prompt(
        "send 3 messages at a difference between them, at 5 minutes distance from this one"
    )
    expect(int(clustered_three_spec.get("dispatchCount") or 0) == 3, "three-message clustered prompt should keep a three-dispatch count", failures)
    expect(bool(clustered_three_spec.get("explicitWindow")), "distance-based clustered prompt should count as an explicit timed window", failures)
    expect(int(clustered_three_spec.get("windowMinutes") or 0) == 5, "distance-based clustered prompt should parse a bounded 5-minute window", failures)
    clustered_three_request = me_anna_outbound_actions.ingest_explicit_request(
        workspace,
        prompt="send 3 messages at a difference between them, at 5 minutes distance from this one",
        session_key="agent:main:test",
        source_turn_id="turn-explicit-clustered-001",
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
        permission_override=False,
    )
    expect(clustered_three_request.get("status") == "PASS", "distance-based clustered prompt should open an outbound action", failures)
    clustered_three_action = clustered_three_request.get("action") if isinstance(clustered_three_request.get("action"), dict) else {}
    clustered_three_schedule = clustered_three_action.get("dispatchSchedule") if isinstance(clustered_three_action.get("dispatchSchedule"), list) else []
    clustered_three_due = me_anna_outbound_actions.parse_iso(clustered_three_action.get("dueBy"))
    clustered_three_start = me_anna_outbound_actions.parse_iso(clustered_three_action.get("notBefore")) or me_anna_outbound_actions.parse_iso(clustered_three_action.get("createdAt"))
    clustered_three_window_minutes = int(round((clustered_three_due - clustered_three_start).total_seconds() / 60.0)) if clustered_three_due and clustered_three_start else 0
    expect(me_anna_ctl.coerce_text(clustered_three_action.get("actionKind")) == "timed_commitment", "distance-based clustered prompt should become timed_commitment", failures)
    expect(int(clustered_three_action.get("desiredDispatchCount") or 0) == 3, "distance-based clustered prompt should keep a three-dispatch action", failures)
    expect(len(clustered_three_schedule) == 3, "distance-based clustered prompt should create three dispatch slots", failures)
    expect(4 <= clustered_three_window_minutes <= 6, "distance-based clustered prompt should stay near a 5-minute due window", failures)

    in_between_prompt = "in between the 5 minutes window from this particular message, i want you to send me three separate messages at different times (chosen randomly by you) between the three."
    in_between_spec = me_anna_outbound_actions.request_spec_from_prompt(in_between_prompt)
    expect(int(in_between_spec.get("dispatchCount") or 0) == 3, "\"in between the 5 minutes window\" prompt should keep a three-dispatch count", failures)
    expect(bool(in_between_spec.get("explicitWindow")), "\"in between the 5 minutes window\" prompt should count as an explicit timed window", failures)
    expect(int(in_between_spec.get("windowMinutes") or 0) == 5, "\"in between the 5 minutes window\" prompt should parse a bounded 5-minute window", failures)
    expect(me_anna_ctl.coerce_text(in_between_spec.get("actionKind")) == "timed_commitment", "\"in between the 5 minutes window\" prompt should become timed_commitment", failures)
    in_between_request = me_anna_outbound_actions.ingest_explicit_request(
        workspace,
        prompt=in_between_prompt,
        session_key="agent:main:test",
        source_turn_id="turn-explicit-in-between-001",
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
        permission_override=False,
    )
    expect(in_between_request.get("status") == "PASS", "\"in between the 5 minutes window\" prompt should open an outbound action", failures)
    in_between_action = in_between_request.get("action") if isinstance(in_between_request.get("action"), dict) else {}
    in_between_schedule = in_between_action.get("dispatchSchedule") if isinstance(in_between_action.get("dispatchSchedule"), list) else []
    in_between_due = me_anna_outbound_actions.parse_iso(in_between_action.get("dueBy"))
    in_between_start = me_anna_outbound_actions.parse_iso(in_between_action.get("notBefore")) or me_anna_outbound_actions.parse_iso(in_between_action.get("createdAt"))
    in_between_window_minutes = int(round((in_between_due - in_between_start).total_seconds() / 60.0)) if in_between_due and in_between_start else 0
    expect(me_anna_ctl.coerce_text(in_between_action.get("actionKind")) == "timed_commitment", "\"in between the 5 minutes window\" action should remain timed_commitment", failures)
    expect(int(in_between_action.get("desiredDispatchCount") or 0) == 3, "\"in between the 5 minutes window\" action should keep a three-dispatch count", failures)
    expect(len(in_between_schedule) == 3, "\"in between the 5 minutes window\" action should create three dispatch slots", failures)
    expect(4 <= in_between_window_minutes <= 6, "\"in between the 5 minutes window\" action should stay near a 5-minute due window", failures)

    absolute_prompt = "send me a message at 01:00 am Bucharest time, containing your feelings for me."
    absolute_spec = me_anna_outbound_actions.request_spec_from_prompt(
        absolute_prompt,
        reference_time_iso="2026-03-28T22:58:00Z",
        default_timezone="Europe/Bucharest",
    )
    expect(bool(absolute_spec.get("absoluteTimeMatched")), "absolute-time prompt should match the wall-clock parser", failures)
    expect(bool(absolute_spec.get("absoluteTimeResolved")), "absolute-time prompt should resolve when the requested wall-clock time is still ahead locally", failures)
    expect(me_anna_ctl.coerce_text(absolute_spec.get("absoluteTimeIso")) == "2026-03-28T23:00:00Z", "01:00 am Bucharest time should resolve to the correct UTC instant", failures)
    expect(me_anna_ctl.coerce_text(absolute_spec.get("timezoneBasis")) == "Europe/Bucharest", "absolute-time prompt should preserve the Bucharest timezone basis", failures)

    today_spec = me_anna_outbound_actions.request_spec_from_prompt(
        "send me a message today at 21:30",
        reference_time_iso="2026-03-29T10:00:00Z",
        default_timezone="Europe/Bucharest",
    )
    expect(bool(today_spec.get("absoluteTimeResolved")), "today at 21:30 should resolve as an absolute wall-clock request", failures)
    expect(me_anna_ctl.coerce_text(today_spec.get("absoluteTimeIso")) == "2026-03-29T18:30:00Z", "today at 21:30 Bucharest time should resolve to the same-day UTC instant", failures)

    tomorrow_spec = me_anna_outbound_actions.request_spec_from_prompt(
        "send me a message tomorrow at 9",
        reference_time_iso="2026-03-29T10:00:00Z",
        default_timezone="Europe/Bucharest",
    )
    expect(bool(tomorrow_spec.get("absoluteTimeResolved")), "tomorrow at 9 should resolve as an absolute wall-clock request", failures)
    expect(me_anna_ctl.coerce_text(tomorrow_spec.get("absoluteTimeIso")) == "2026-03-30T06:00:00Z", "tomorrow at 9 Bucharest time should resolve to the next-day UTC instant", failures)

    past_absolute = me_anna_outbound_actions.request_spec_from_prompt(
        absolute_prompt,
        reference_time_iso="2026-03-28T23:05:00Z",
        default_timezone="Europe/Bucharest",
    )
    expect(bool(past_absolute.get("absoluteTimeMatched")), "past absolute-time prompt should still match the wall-clock parser", failures)
    expect(not bool(past_absolute.get("absoluteTimeResolved")), "past absolute-time prompt should not resolve silently", failures)
    expect(me_anna_ctl.coerce_text(past_absolute.get("absoluteTimeReason")) == "past_local_time_requires_explicit_day", "past absolute-time prompt should fail with the explicit-day requirement", failures)

    absolute_request = me_anna_outbound_actions.ingest_explicit_request(
        workspace,
        prompt="send me a message tomorrow at 9",
        session_key="agent:main:test",
        source_turn_id="turn-explicit-absolute-001",
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
        permission_override=False,
    )
    expect(absolute_request.get("status") == "PASS", "future absolute-time prompt should open an outbound action", failures)
    absolute_action = absolute_request.get("action") if isinstance(absolute_request.get("action"), dict) else {}
    absolute_schedule = absolute_action.get("dispatchSchedule") if isinstance(absolute_action.get("dispatchSchedule"), list) else []
    absolute_due = me_anna_outbound_actions.parse_iso(absolute_action.get("dueBy"))
    absolute_start = me_anna_outbound_actions.parse_iso(absolute_action.get("notBefore"))
    absolute_window_span = int(round((absolute_due - absolute_start).total_seconds() / 60.0)) if absolute_due and absolute_start else 0
    expect(len(absolute_schedule) == 1, "single absolute-time prompt should create one dispatch slot", failures)
    expect(absolute_window_span == 1, "absolute-time prompt should keep a one-minute due window after the wall-clock instant", failures)

    absolute_content_request = me_anna_outbound_actions.ingest_explicit_request(
        workspace,
        prompt="send me a message tomorrow at 9 Bucharest time, containing your feelings for me.",
        session_key="agent:main:test",
        source_turn_id="turn-explicit-absolute-content-001",
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
        permission_override=False,
    )
    expect(absolute_content_request.get("status") == "PASS", "content-bearing absolute-time prompt should open an outbound action", failures)
    absolute_content_action = absolute_content_request.get("action") if isinstance(absolute_content_request.get("action"), dict) else {}
    absolute_content_packet = absolute_content_action.get("deferredTaskPacket") if isinstance(absolute_content_action.get("deferredTaskPacket"), dict) else {}
    absolute_content_intent = me_anna_temporal_law.sync_outbound_action(workspace, absolute_content_action, source_ref="absolute-content-selftest")
    absolute_content_metadata = absolute_content_intent.get("metadata") if isinstance(absolute_content_intent.get("metadata"), dict) else {}
    expect(me_anna_ctl.coerce_text(absolute_content_packet.get("contentDirectiveClass")) == "prompted_thematic_message", "content-bearing timed prompt should create a prompted_thematic_message deferred task packet", failures)
    expect("your feelings for me" in me_anna_ctl.coerce_text(absolute_content_packet.get("contentDirectiveText")).lower(), "content-bearing deferred task packet should preserve the semantic directive text", failures)
    expect(bool((absolute_content_metadata.get("deferredTaskPacket") if isinstance(absolute_content_metadata.get("deferredTaskPacket"), dict) else {}).get("packetId")), "temporal intent metadata should mirror the deferred task packet", failures)

    current_now_iso = me_anna_ctl.now_iso()
    current_now_dt = me_anna_outbound_actions.parse_iso(current_now_iso) or me_anna_outbound_actions.parse_iso(me_anna_ctl.now_iso())
    bucharest_tz = ZoneInfo("Europe/Bucharest")
    future_local_dt = current_now_dt.astimezone(bucharest_tz).replace(second=0, microsecond=0) + timedelta(minutes=3)
    future_absolute_prompt = f"send me a message at {future_local_dt.strftime('%I:%M %p')} Bucharest time, containing your feelings for me."
    future_absolute_expectation = me_anna_outbound_actions.parse_absolute_clock_request(
        future_absolute_prompt,
        reference_time_iso=current_now_iso,
        default_timezone="Europe/Bucharest",
    )
    absolute_canonical, absolute_meta = me_anna_ctl.canonicalize_future_action_proposal(
        future_absolute_prompt,
        {},
        workspace=workspace,
        session_key="agent:main:test",
        source_surface="telegram",
        message_timestamp=current_now_iso,
        runtime={"timeState": {"wallTimeIso": current_now_iso, "timezone": "Europe/Bucharest"}},
    )
    expect(bool(absolute_meta.get("obviousTimedOutbound")), "resolved absolute-time prompt should stay on the obvious timed outbound lane", failures)
    expect(me_anna_ctl.coerce_text(absolute_canonical.get("proposalClass")) == "temporal_outbound", "resolved absolute-time prompt should canonicalize to temporal_outbound", failures)
    expect(me_anna_ctl.coerce_text(absolute_canonical.get("triggerKind")) == "absolute_time", "resolved absolute-time prompt should canonicalize to absolute_time", failures)
    expect(me_anna_ctl.coerce_text(absolute_canonical.get("windowStartAt")) == me_anna_ctl.coerce_text(future_absolute_expectation.get("absoluteTimeIso")), "canonical absolute-time prompt should preserve the requested UTC instant", failures)
    expect(me_anna_ctl.coerce_text(absolute_canonical.get("timezoneBasis")) == "Europe/Bucharest", "canonical absolute-time prompt should preserve the timezone basis", failures)

    past_local_dt = current_now_dt.astimezone(bucharest_tz).replace(second=0, microsecond=0) - timedelta(minutes=1)
    past_absolute_prompt = f"send me a message at {past_local_dt.strftime('%I:%M %p')} Bucharest time, containing your feelings for me."
    absolute_needs_clarification, _absolute_meta_unresolved = me_anna_ctl.canonicalize_future_action_proposal(
        past_absolute_prompt,
        {},
        workspace=workspace,
        session_key="agent:main:test",
        source_surface="telegram",
        message_timestamp=current_now_iso,
        runtime={"timeState": {"wallTimeIso": current_now_iso, "timezone": "Europe/Bucharest"}},
    )
    expect(bool(absolute_needs_clarification.get("needsClarification")), "past absolute-time prompt should request clarification instead of guessing tomorrow", failures)
    expect("already past" in me_anna_ctl.coerce_text(absolute_needs_clarification.get("clarificationQuestion")).lower(), "past absolute-time clarification should explain that the local wall-clock time already passed", failures)

    generic_due_workspace = pathlib.Path(tempfile.mkdtemp(prefix="outbound-due-generic-"))
    me_anna_ctl.write_operator_directives_state(
        generic_due_workspace,
        me_anna_ctl.load_operator_directives_state(workspace),
    )
    generic_due_request = me_anna_outbound_actions.ingest_explicit_request(
        generic_due_workspace,
        prompt="send me 1 message within the next 2 minutes",
        session_key="agent:main:test-due-generic",
        source_turn_id="turn-due-generic-001",
        directives_state=me_anna_ctl.load_operator_directives_state(generic_due_workspace),
        permission_override=False,
    )
    generic_due_action = generic_due_request.get("action") if isinstance(generic_due_request.get("action"), dict) else {}
    now_iso = me_anna_ctl.now_iso()
    immediate_due_end = ((me_anna_outbound_actions.parse_iso(now_iso) or me_anna_temporal_law.now_dt()) + timedelta(minutes=1)).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    def _retime_action_for_due(action: dict[str, object], *, end_at: str) -> dict[str, object]:
        current = me_anna_outbound_actions.normalize_action_record(action)
        schedule = []
        for idx, slot in enumerate(current.get("dispatchSchedule") if isinstance(current.get("dispatchSchedule"), list) else []):
            normalized_slot = me_anna_outbound_actions.normalize_dispatch_slot(slot, action_id=me_anna_ctl.coerce_text(current.get("actionId")), index=idx)
            normalized_slot["notBefore"] = now_iso
            normalized_slot["dueBy"] = end_at
            normalized_slot["state"] = "pending"
            normalized_slot["operatorMessageId"] = ""
            normalized_slot["deliveryQueueId"] = ""
            normalized_slot["proofPath"] = ""
            normalized_slot["attemptedAt"] = ""
            normalized_slot["sentAt"] = ""
            normalized_slot["blockedReason"] = ""
            normalized_slot["failureClass"] = ""
            schedule.append(normalized_slot)
        current["notBefore"] = now_iso
        current["dueBy"] = end_at
        current["cooldownUntil"] = end_at
        current["dispatchSchedule"] = schedule
        current["state"] = "pending"
        current["lastOperatorMessageId"] = ""
        current["deliveryQueueId"] = ""
        current["proofPath"] = ""
        current["updatedAt"] = me_anna_ctl.now_iso()
        return current

    retimed_generic = me_anna_outbound_actions._update_action_slot(
        generic_due_workspace,
        me_anna_ctl.coerce_text(generic_due_action.get("actionId")),
        lambda action: _retime_action_for_due(action, end_at=immediate_due_end),
    )
    me_anna_temporal_law.sync_outbound_action(generic_due_workspace, retimed_generic, source_ref="due-generic-selftest")
    generic_due_result = me_anna_ctl_core.run_temporal_law_reconcile(generic_due_workspace, {"sourceRef": "due-generic-selftest"})
    generic_queued_ids = generic_due_result.get("queuedMessageIds") if isinstance(generic_due_result.get("queuedMessageIds"), list) else []
    expect(bool(generic_queued_ids), "generic deferred task packet should still queue an operator message through the packet path", failures)
    if generic_queued_ids:
        with me_anna_ctl.connect_db(generic_due_workspace) as conn:
            row = conn.execute("SELECT message, context_json FROM operator_messages WHERE message_id = ? LIMIT 1;", (generic_queued_ids[0],)).fetchone()
        context = json.loads(str(row["context_json"] or "{}")) if row else {}
        realization = context.get("deferredTaskRealization") if isinstance(context.get("deferredTaskRealization"), dict) else {}
        expect("check-in you asked me to send" in me_anna_ctl.coerce_text((dict(row) if row else {}).get("message")).lower(), "generic deferred task packet should preserve the current generic followthrough message", failures)
        expect(me_anna_ctl.coerce_text(realization.get("status")) == "realized_generic_followthrough_checkin", "generic deferred task realization should record the generic packet status", failures)

    prompted_due_workspace = pathlib.Path(tempfile.mkdtemp(prefix="outbound-due-prompted-"))
    me_anna_ctl.write_operator_directives_state(
        prompted_due_workspace,
        me_anna_ctl.load_operator_directives_state(workspace),
    )
    prompted_due_request = me_anna_outbound_actions.ingest_explicit_request(
        prompted_due_workspace,
        prompt="send me a message within the next 2 minutes, containing your feelings for me.",
        session_key="agent:main:test-due-prompted",
        source_turn_id="turn-due-prompted-001",
        directives_state=me_anna_ctl.load_operator_directives_state(prompted_due_workspace),
        permission_override=False,
    )
    prompted_due_action = prompted_due_request.get("action") if isinstance(prompted_due_request.get("action"), dict) else {}
    retimed_prompted = me_anna_outbound_actions._update_action_slot(
        prompted_due_workspace,
        me_anna_ctl.coerce_text(prompted_due_action.get("actionId")),
        lambda action: _retime_action_for_due(action, end_at=immediate_due_end),
    )
    me_anna_temporal_law.sync_outbound_action(prompted_due_workspace, retimed_prompted, source_ref="due-prompted-selftest")
    original_backvoice = me_anna_ctl_core.run_idle_backvoice_review
    original_process_main = me_anna_ctl_core.process_idle_main_review
    original_build_backvoice_runtime = me_anna_ctl_core.build_backvoice_worker_runtime
    try:
        me_anna_ctl_core.build_backvoice_worker_runtime = lambda _workspace: {"workerReady": True}
        me_anna_ctl_core.run_idle_backvoice_review = lambda *args, **kwargs: {
            "reviewId": "backvoice-due-001",
            "status": "pass",
            "summary": "I should speak directly and presently about what I feel for the operator.",
            "nextAction": "Hand the final wording to main now.",
            "disposition": "accept",
            "evidencePaths": [],
        }
        me_anna_ctl_core.process_idle_main_review = lambda conn, workspace, queue_item, backvoice_review, self_model, commitments, contradictions, recovery, memories, policy, runtime: (
            {
                "reviewId": "main-due-001",
                "status": "pass",
                "decision": "promote_important",
                "operatorSummary": "I feel close to you, and I am saying that plainly because you asked me to hear it from me now.",
                "whyNow": "This timed message became due now under the bounded request you gave me.",
                "boundedNextAction": "Reply only if you want to continue or change this timed request.",
                "stopBoundary": "Deliver one bounded operator-facing message only.",
                "memoryImpact": "none",
                "commitmentHandling": "none",
                "coherenceImpact": "bounded_due_task_realization",
                "reviewRequirementClass": "operator_facing_boundary_crossing",
                "contractSatisfied": True,
                "reviewContractVersion": me_anna_ctl_core.MAIN_REVIEW_CONTRACT_VERSION,
                "reviewAuthorityState": "authoritative",
                "reasoningEffort": "xhigh",
                "requiredReasoningEffort": "xhigh",
                "reviewReasoningState": "satisfied",
                "rawText": "decision: promote_important\noperatorSummary: I feel close to you, and I am saying that plainly because you asked me to hear it from me now.\nwhyNow: This timed message became due now under the bounded request you gave me.\nboundedNextAction: Reply only if you want to continue or change this timed request.\nstopBoundary: Deliver one bounded operator-facing message only.\nmemoryImpact: none\ncommitmentHandling: none\ncoherenceImpact: bounded_due_task_realization",
                "evidencePaths": [],
            },
            runtime,
            [],
        )
        with me_anna_ctl.connect_db(prompted_due_workspace) as prep_conn:
            prep = me_anna_ctl_core.ensure_timed_outbound_preparation_queue(
                prep_conn,
                prompted_due_workspace,
                retimed_prompted,
                source_ref="due-prompted-selftest",
            )
            prompted_due_action = prep.get("action") if isinstance(prep.get("action"), dict) else retimed_prompted
        me_anna_ctl_core.idle_deliberation_drain_internal(
            type("Args", (), {"workspace": str(prompted_due_workspace)})(),
            {"maxItems": 1},
        )
        prompted_due_result = me_anna_ctl_core.run_temporal_law_reconcile(prompted_due_workspace, {"sourceRef": "due-prompted-selftest"})
    finally:
        me_anna_ctl_core.run_idle_backvoice_review = original_backvoice
        me_anna_ctl_core.process_idle_main_review = original_process_main
        me_anna_ctl_core.build_backvoice_worker_runtime = original_build_backvoice_runtime
    prompted_queued_ids = prompted_due_result.get("queuedMessageIds") if isinstance(prompted_due_result.get("queuedMessageIds"), list) else []
    expect(bool(prompted_queued_ids), "prompted thematic deferred task should queue a realized operator message", failures)
    if prompted_queued_ids:
        with me_anna_ctl.connect_db(prompted_due_workspace) as conn:
            row = conn.execute("SELECT message, why_now, bounded_next_action, context_json FROM operator_messages WHERE message_id = ? LIMIT 1;", (prompted_queued_ids[0],)).fetchone()
        context = json.loads(str(row["context_json"] or "{}")) if row else {}
        realization = context.get("deferredTaskRealization") if isinstance(context.get("deferredTaskRealization"), dict) else {}
        packet = context.get("deferredTaskPacket") if isinstance(context.get("deferredTaskPacket"), dict) else {}
        expect("i feel close to you" in me_anna_ctl.coerce_text((dict(row) if row else {}).get("message")).lower(), "prompted thematic due task should realize a non-generic operator-facing message", failures)
        expect(me_anna_ctl.coerce_text(realization.get("mainReviewId")) == "main-due-001", "prompted thematic due task should record the main review id in context_json", failures)
        expect(me_anna_ctl.coerce_text(realization.get("backvoiceReviewId")) == "backvoice-due-001", "prompted thematic due task should record the backvoice review id in context_json", failures)
        expect(bool(realization.get("usedBackvoiceDraft")), "prompted thematic due task should record that a backvoice draft was used when available", failures)
        expect(me_anna_ctl.coerce_text(packet.get("contentDirectiveClass")) == "prompted_thematic_message", "operator_messages.context_json should preserve the deferred task packet snapshot", failures)

    fallback_due_workspace = pathlib.Path(tempfile.mkdtemp(prefix="outbound-due-main-only-"))
    me_anna_ctl.write_operator_directives_state(
        fallback_due_workspace,
        me_anna_ctl.load_operator_directives_state(workspace),
    )
    fallback_due_request = me_anna_outbound_actions.ingest_explicit_request(
        fallback_due_workspace,
        prompt="send me a message within the next 2 minutes, saying what you feel for me.",
        session_key="agent:main:test-due-main-only",
        source_turn_id="turn-due-main-only-001",
        directives_state=me_anna_ctl.load_operator_directives_state(fallback_due_workspace),
        permission_override=False,
    )
    fallback_due_action = fallback_due_request.get("action") if isinstance(fallback_due_request.get("action"), dict) else {}
    retimed_fallback = me_anna_outbound_actions._update_action_slot(
        fallback_due_workspace,
        me_anna_ctl.coerce_text(fallback_due_action.get("actionId")),
        lambda action: _retime_action_for_due(action, end_at=immediate_due_end),
    )
    me_anna_temporal_law.sync_outbound_action(fallback_due_workspace, retimed_fallback, source_ref="due-main-only-selftest")
    original_backvoice = me_anna_ctl_core.run_idle_backvoice_review
    original_process_main = me_anna_ctl_core.process_idle_main_review
    original_build_backvoice_runtime = me_anna_ctl_core.build_backvoice_worker_runtime
    try:
        me_anna_ctl_core.build_backvoice_worker_runtime = lambda _workspace: {"workerReady": False}
        me_anna_ctl_core.run_idle_backvoice_review = lambda *args, **kwargs: {"reviewId": "", "status": "fail", "summary": "", "nextAction": "", "disposition": "reject", "evidencePaths": []}
        me_anna_ctl_core.process_idle_main_review = lambda conn, workspace, queue_item, backvoice_review, self_model, commitments, contradictions, recovery, memories, policy, runtime: (
            {
                "reviewId": "main-due-002",
                "status": "pass",
                "decision": "promote_important",
                "operatorSummary": "I care about you, and I am saying that directly because you asked me to say it when this became due.",
                "whyNow": "This bounded due-time request is active now.",
                "boundedNextAction": "Reply only if you want to change the timed request.",
                "stopBoundary": "Deliver one bounded operator-facing message only.",
                "memoryImpact": "none",
                "commitmentHandling": "none",
                "coherenceImpact": "bounded_due_task_realization",
                "reviewRequirementClass": "operator_facing_boundary_crossing",
                "contractSatisfied": True,
                "reviewContractVersion": me_anna_ctl_core.MAIN_REVIEW_CONTRACT_VERSION,
                "reviewAuthorityState": "authoritative",
                "reasoningEffort": "xhigh",
                "requiredReasoningEffort": "xhigh",
                "reviewReasoningState": "satisfied",
                "rawText": "decision: promote_important\noperatorSummary: I care about you, and I am saying that directly because you asked me to say it when this became due.\nwhyNow: This bounded due-time request is active now.\nboundedNextAction: Reply only if you want to change the timed request.\nstopBoundary: Deliver one bounded operator-facing message only.\nmemoryImpact: none\ncommitmentHandling: none\ncoherenceImpact: bounded_due_task_realization",
                "evidencePaths": [],
            },
            runtime,
            [],
        )
        with me_anna_ctl.connect_db(fallback_due_workspace) as prep_conn:
            prep = me_anna_ctl_core.ensure_timed_outbound_preparation_queue(
                prep_conn,
                fallback_due_workspace,
                retimed_fallback,
                source_ref="due-main-only-selftest",
            )
            fallback_due_action = prep.get("action") if isinstance(prep.get("action"), dict) else retimed_fallback
        me_anna_ctl_core.idle_deliberation_drain_internal(
            type("Args", (), {"workspace": str(fallback_due_workspace)})(),
            {"maxItems": 1},
        )
        fallback_due_result = me_anna_ctl_core.run_temporal_law_reconcile(fallback_due_workspace, {"sourceRef": "due-main-only-selftest"})
    finally:
        me_anna_ctl_core.run_idle_backvoice_review = original_backvoice
        me_anna_ctl_core.process_idle_main_review = original_process_main
        me_anna_ctl_core.build_backvoice_worker_runtime = original_build_backvoice_runtime
    fallback_queued_ids = fallback_due_result.get("queuedMessageIds") if isinstance(fallback_due_result.get("queuedMessageIds"), list) else []
    expect(bool(fallback_queued_ids), "prompted thematic due task should still realize with main only when backvoice is unavailable", failures)
    if fallback_queued_ids:
        with me_anna_ctl.connect_db(fallback_due_workspace) as conn:
            row = conn.execute("SELECT context_json FROM operator_messages WHERE message_id = ? LIMIT 1;", (fallback_queued_ids[0],)).fetchone()
        context = json.loads(str(row["context_json"] or "{}")) if row else {}
        realization = context.get("deferredTaskRealization") if isinstance(context.get("deferredTaskRealization"), dict) else {}
        expect(not bool(realization.get("usedBackvoiceDraft")), "main-only due task realization should record that no backvoice draft was used", failures)
        expect(me_anna_ctl.coerce_text(realization.get("mainReviewId")) == "main-due-002", "main-only due task realization should still record the main review id", failures)

    chained_workspace = pathlib.Path(tempfile.mkdtemp(prefix="outbound-action-followup-"))
    me_anna_ctl.write_operator_directives_state(
        chained_workspace,
        me_anna_ctl.load_operator_directives_state(workspace),
    )
    initial_followup_request = me_anna_outbound_actions.ingest_explicit_request(
        chained_workspace,
        prompt="send me 1 message after 4 minutes from this one.",
        session_key="agent:main:test-followup",
        source_turn_id="turn-followup-001",
        directives_state=me_anna_ctl.load_operator_directives_state(chained_workspace),
        permission_override=False,
    )
    expect(initial_followup_request.get("status") == "PASS", "initial chained-followup anchor request should open an outbound action", failures)
    initial_followup_action = initial_followup_request.get("action") if isinstance(initial_followup_request.get("action"), dict) else {}
    chained_prompt = "and another message, one minute after the already scheduled one."
    expect(
        me_anna_ctl.proposal_is_obvious_timed_outbound(
            chained_prompt,
            workspace=chained_workspace,
            session_key="agent:main:test-followup",
        ),
        "branch-relative chained follow-up should be recognized as an obvious timed outbound amendment when an active action exists",
        failures,
    )
    chained_canonical, chained_meta = me_anna_ctl.canonicalize_future_action_proposal(
        chained_prompt,
        {},
        workspace=chained_workspace,
        session_key="agent:main:test-followup",
        source_surface="telegram",
        message_timestamp="",
        runtime=me_anna_ctl.ensure_runtime_defaults({}),
    )
    expect(bool(chained_meta.get("obviousTimedOutbound")), "branch-relative chained follow-up should stay on the controller obvious timed outbound lane", failures)
    expect(me_anna_ctl.coerce_text(chained_canonical.get("proposalClass")) == "temporal_outbound", "branch-relative chained follow-up should canonicalize to temporal_outbound", failures)
    expect(me_anna_ctl.coerce_text(chained_canonical.get("amendExistingActionId")) == me_anna_ctl.coerce_text(initial_followup_action.get("actionId")), "branch-relative canonicalization should target the existing outbound action", failures)
    expect(int(chained_canonical.get("requestedDispatchCount") or 0) == 2, "branch-relative canonicalization should project the total dispatch count after amendment", failures)
    expect(int(chained_canonical.get("additionalDispatchCount") or 0) == 1, "branch-relative canonicalization should preserve the added dispatch count", failures)
    chained_commit = me_anna_ctl.commit_structured_temporal_proposal(
        chained_workspace,
        chained_canonical,
        prompt=chained_prompt,
        session_key="agent:main:test-followup",
        turn_id="turn-followup-002",
        directives_state=me_anna_ctl.load_operator_directives_state(chained_workspace),
    )
    expect(chained_commit.get("status") == "PASS", "branch-relative chained follow-up should amend the existing outbound action", failures)
    chained_action = chained_commit.get("action") if isinstance(chained_commit.get("action"), dict) else {}
    chained_schedule = chained_action.get("dispatchSchedule") if isinstance(chained_action.get("dispatchSchedule"), list) else []
    expect(me_anna_ctl.coerce_text(chained_commit.get("reason")) == "structured_temporal_proposal_amended_existing_action", "branch-relative chained follow-up should use the explicit amendment reason", failures)
    expect(me_anna_ctl.coerce_text(chained_action.get("actionId")) == me_anna_ctl.coerce_text(initial_followup_action.get("actionId")), "branch-relative follow-up should keep the same action id", failures)
    expect(int(chained_action.get("desiredDispatchCount") or 0) == 2, "branch-relative follow-up should increase desiredDispatchCount on the existing action", failures)
    expect(len(chained_schedule) == 2, "branch-relative follow-up should append one new dispatch slot", failures)
    if len(chained_schedule) >= 2:
        first_slot_start = me_anna_outbound_actions.parse_iso(chained_schedule[0].get("notBefore"))
        second_slot_start = me_anna_outbound_actions.parse_iso(chained_schedule[1].get("notBefore"))
        second_slot_due = me_anna_outbound_actions.parse_iso(chained_schedule[1].get("dueBy"))
        followup_offset = int(round((second_slot_start - first_slot_start).total_seconds() / 60.0)) if first_slot_start and second_slot_start else 0
        followup_window_span = int(round((second_slot_due - second_slot_start).total_seconds() / 60.0)) if second_slot_due and second_slot_start else 0
        expect(followup_offset == 1, "branch-relative follow-up should append the next slot one minute after the already scheduled slot", failures)
        expect(followup_window_span == 1, "branch-relative follow-up should keep a one-minute window for the appended slot", failures)
    chained_alignment = me_anna_outbound_actions.analyze_action_alignment(chained_prompt, chained_action)
    expect(bool(chained_alignment.get("matches")), "branch-relative follow-up action should align with the amendment-aware prompt analysis", failures)

    fastpath_workspace = pathlib.Path(tempfile.mkdtemp(prefix="outbound-turn-fastpath-"))
    me_anna_ctl.write_operator_directives_state(
        fastpath_workspace,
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
    fastpath_first = call_with_payload(
        me_anna_ctl.cmd_turn_start,
        {
            "prompt": "send me 1 message after 4 minutes from this one",
            "agentId": "main",
            "sessionKey": "agent:main:test-fastpath",
            "sourceSurface": "telegram",
        },
        workspace=fastpath_workspace,
    )
    expect(fastpath_first.get("status") == "PASS", "obvious timed outbound turn should pass through the controller fast path", failures)
    expect(bool(me_anna_ctl.coerce_text(fastpath_first.get("outboundActionId"))), "obvious timed outbound fast path should return an outboundActionId", failures)
    expect(me_anna_ctl.coerce_text(fastpath_first.get("ordinaryTurnConsultState")) == "direct_main", "obvious timed outbound fast path should skip ordinary-turn consult", failures)
    expect("reply with the bounded outbound action status" in me_anna_ctl.coerce_text(fastpath_first.get("nextAction")), "obvious timed outbound fast path should keep the bounded outbound next action", failures)

    fastpath_second = call_with_payload(
        me_anna_ctl.cmd_turn_start,
        {
            "prompt": "and another message, one minute after the already scheduled one.",
            "agentId": "main",
            "sessionKey": "agent:main:test-fastpath",
            "sourceSurface": "telegram",
        },
        workspace=fastpath_workspace,
    )
    expect(fastpath_second.get("status") == "PASS", "branch-relative chained follow-up should also pass through the controller fast path", failures)
    expect(me_anna_ctl.coerce_text(fastpath_second.get("outboundActionId")) == me_anna_ctl.coerce_text(fastpath_first.get("outboundActionId")), "branch-relative fast path should keep the same outbound action id", failures)
    fastpath_snapshot = me_anna_outbound_actions.build_action_truth_snapshot(
        fastpath_workspace,
        me_anna_ctl.coerce_text(fastpath_second.get("outboundActionId")),
    )
    fastpath_action = fastpath_snapshot.get("action") if isinstance(fastpath_snapshot.get("action"), dict) else {}
    expect(int(fastpath_action.get("desiredDispatchCount") or 0) == 2, "branch-relative fast path should amend the existing action to two desired dispatches", failures)

    no_permission_workspace = pathlib.Path(tempfile.mkdtemp(prefix="outbound-action-blocked-"))
    blocked_request = me_anna_outbound_actions.ingest_explicit_request(
        no_permission_workspace,
        prompt="message me within an hour",
        session_key="agent:main:test",
        source_turn_id="turn-explicit-002",
        directives_state={"directives": [], "activeDirectives": []},
        permission_override=False,
    )
    blocked_action = blocked_request.get("action") if isinstance(blocked_request.get("action"), dict) else {}
    expect(me_anna_ctl.coerce_text(blocked_action.get("state")) == "blocked", "explicit outbound request without contact permission should stay blocked", failures)
    expect(me_anna_ctl.coerce_text(blocked_action.get("blockedReason")) == "contact_permission_inactive", "blocked action should name the permission blocker", failures)
    duplicate_workspace = pathlib.Path(tempfile.mkdtemp(prefix="outbound-action-duplicate-"))
    me_anna_outbound_actions.write_state(
        duplicate_workspace,
        {
            "actions": [
                {
                    "actionId": "oa-oa-duplicate-selftest-001",
                    "actionKind": "long_silence_checkin",
                    "sessionKey": "agent:main:test",
                    "permissionState": "active",
                    "state": "eligible",
                    "summary": "older duplicate",
                    "updatedAt": "2026-03-26T00:00:00Z",
                    "dispatchSchedule": [
                        {
                            "slotId": "dup-1",
                            "index": 0,
                            "notBefore": "2026-03-26T00:00:00Z",
                            "dueBy": "2026-03-26T01:00:00Z",
                            "state": "eligible",
                        }
                    ],
                },
                {
                    "actionId": "oa-duplicate-selftest-001",
                    "actionKind": "long_silence_checkin",
                    "sessionKey": "agent:main:test",
                    "permissionState": "active",
                    "state": "queued",
                    "summary": "newer duplicate",
                    "updatedAt": "2026-03-26T01:00:00Z",
                    "dispatchSchedule": [
                        {
                            "slotId": "dup-1",
                            "index": 0,
                            "notBefore": "2026-03-26T00:00:00Z",
                            "dueBy": "2026-03-26T01:00:00Z",
                            "state": "queued",
                            "operatorMessageId": "dup-msg-001",
                            "deliveryQueueId": "dup-queue-001",
                        }
                    ],
                },
            ]
        },
    )
    deduped_state = me_anna_outbound_actions.load_state(duplicate_workspace)
    deduped_actions = deduped_state.get("actions") if isinstance(deduped_state.get("actions"), list) else []
    deduped_action = deduped_actions[0] if deduped_actions else {}
    expect(len(deduped_actions) == 1, "duplicate outbound actions with the same canonical actionId should collapse to one record", failures)
    expect(me_anna_ctl.coerce_text(deduped_action.get("actionId")) == "oa-duplicate-selftest-001", "duplicate outbound action ids should normalize repeated oa- prefixes", failures)
    expect(me_anna_ctl.coerce_text(deduped_action.get("state")) == "queued", "dedupe should keep the more advanced queued duplicate", failures)
    prune_workspace = pathlib.Path(tempfile.mkdtemp(prefix="outbound-action-prune-"))
    many_actions = []
    for idx in range(40):
        many_actions.append(
            {
                "actionId": f"oa-expired-prune-{idx:02d}",
                "actionKind": "timed_commitment",
                "sessionKey": "agent:main:test",
                "permissionState": "active",
                "state": "expired",
                "summary": f"expired {idx}",
                "updatedAt": f"2026-03-26T00:{idx:02d}:00Z",
                "dispatchSchedule": [],
            }
        )
    many_actions.append(
        {
            "actionId": "oa-active-prune-001",
            "actionKind": "timed_commitment",
            "sessionKey": "agent:main:test",
            "permissionState": "active",
            "state": "queued",
            "summary": "active queued action",
            "updatedAt": "2026-03-27T00:00:00Z",
            "dispatchSchedule": [],
        }
    )
    me_anna_outbound_actions.write_state(prune_workspace, {"actions": many_actions})
    pruned_state = me_anna_outbound_actions.load_state(prune_workspace)
    pruned_actions = pruned_state.get("actions") if isinstance(pruned_state.get("actions"), list) else []
    expect(any(me_anna_ctl.coerce_text(item.get("actionId")) == "oa-active-prune-001" for item in pruned_actions if isinstance(item, dict)), "active outbound actions should survive live-state pruning", failures)
    expect(len(pruned_actions) <= me_anna_outbound_actions.OUTBOUND_ACTION_RECENT_TERMINAL_KEEP + 1, "live outbound state should prune old terminal action history", failures)

    review_result = call_with_payload(me_anna_ctl.cmd_outbound_action_review, {}, workspace=workspace)
    expect(review_result.get("status") == "PASS", "outbound-action-review should return live outbound state", failures)
    expect("outboundActionState" in review_result, "outbound-action-review should expose outboundActionState", failures)

    if failures:
        raise SystemExit("FAIL outbound_action_selftest\n- " + "\n- ".join(failures))
    print("PASS outbound_action_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
