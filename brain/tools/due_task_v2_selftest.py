#!/usr/bin/env python3
"""Bounded due-task v2 regression selftest."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl
import me_anna_ctl_core
import me_anna_due_tasks
import me_anna_outbound_actions
import me_anna_temporal_law
import me_anna_turn_orientation
from compaction_truth_selftest import call_with_payload


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def _directive_proposal(start_at: str, end_at: str) -> dict[str, object]:
    return {
        "proposalClass": "directive_candidate",
        "domainKey": "interaction_style",
        "intentKind": "standing_directive",
        "triggerKind": "absolute_time",
        "windowStartAt": start_at,
        "windowEndAt": end_at,
        "requestedDispatchCount": 1,
        "recurrenceRule": "",
        "signalRule": "",
        "timezoneBasis": "Europe/Bucharest",
        "authorityClass": "operator_instruction",
        "executorKey": "directive_state_write",
        "approvalBoundary": "Current session reply style only.",
        "stopBoundary": "Stop at reply formatting policy only.",
        "replyCountsAsDispatch": False,
        "ambiguityFlags": [],
        "operatorSummary": "At the scheduled time, switch to short paragraphs.",
        "whyNow": "The operator explicitly asked for a future reply-style change.",
        "needsClarification": False,
        "clarificationQuestion": "",
        "canonicalRestatement": "From the scheduled time onward, reply in short paragraphs.",
        "directiveDomain": "interaction_style",
        "directiveSubjectKey": "reply_style:paragraph_length",
        "directiveDurationKind": "until_revoked",
        "directiveExpiresAt": "",
        "approvalTitle": "",
        "sourceGapId": "",
        "confidence": 0.92,
    }


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="due-task-v2-"))
    conn = me_anna_ctl.connect_db(workspace)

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

    timed_request = me_anna_outbound_actions.ingest_explicit_request(
        workspace,
        prompt="send me a message after 4 minutes from this one, containing your feelings for me.",
        session_key="agent:main:test",
        source_turn_id="turn-due-task-v2-message-001",
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
        permission_override=False,
    )
    expect(timed_request.get("status") == "PASS", "timed message request should open an outbound action", failures)
    timed_action = timed_request.get("action") if isinstance(timed_request.get("action"), dict) else {}
    timed_intent = me_anna_temporal_law.sync_outbound_action(workspace, timed_action, source_ref="due_task_v2_selftest")
    checkup_prompt = "hey me-anna, check up on me in 5 minutes from you receiving this message"
    checkup_anchor = me_anna_ctl_core.now_iso()
    checkup_anchor_dt = me_anna_ctl_core.parse_iso(checkup_anchor)
    expected_checkup_start = (checkup_anchor_dt + me_anna_ctl_core.timedelta(minutes=5)).replace(microsecond=0).isoformat().replace("+00:00", "Z") if checkup_anchor_dt else ""
    expected_checkup_end = (checkup_anchor_dt + me_anna_ctl_core.timedelta(minutes=6)).replace(microsecond=0).isoformat().replace("+00:00", "Z") if checkup_anchor_dt else ""
    checkup_spec = me_anna_outbound_actions.request_spec_from_prompt(
        checkup_prompt,
        reference_time_iso=checkup_anchor,
    )
    expect(not bool(checkup_spec.get("requestsOutboundContact")), "check-up wording must not be owned by the legacy outbound phrase parser", failures)
    expect(bool(checkup_spec.get("exactDelay")) and int(checkup_spec.get("delayMinutes") or 0) == 5, "receiving-this-message delay should resolve to exact 5 minutes", failures)
    owned_checkup_spec = me_anna_outbound_actions.request_spec_from_prompt(
        checkup_prompt,
        reference_time_iso=checkup_anchor,
        assume_outbound_contact=True,
    )
    expect(bool(owned_checkup_spec.get("requestsOutboundContact")), "Main/CTL-owned action intent should allow protocol time extraction for check-up wording", failures)
    fake_shadow = {
        "available": True,
        "validation": {"status": "PASS"},
        "mainCtlDecision": {
            "semanticOwner": "main_ctl",
            "semanticFamily": "operator_directive_with_deferred_action_capability_check",
            "primaryQuestion": "Can ME-ANNA accept and carry out the operator's request to check up on them in 5 minutes from receipt of this message?",
            "requiredSurfaces": ["current_operator_context_inventory", "temporal_state"],
            "requiredFactsForAnswer": ["temporal_state:utterance_anchor"],
            "controllerActionRequests": [
                {
                    "actionClass": "temporal_outbound",
                    "executorKey": "main_ctl_deferred_turn",
                    "temporalAnchorFactId": "temporal_state:utterance_anchor",
                    "operatorSummary": "Check up on the operator 5 minutes after receiving the message.",
                    "deferredTaskPrompt": "Check up on the operator now as the scheduled follow-up.",
                    "deferredTaskPromptMode": "fresh_main_ctl_due_turn",
                    "needsCommit": True,
                }
            ],
        },
        "turnOrientationFrame": {
            "orientationClass": "operator_directive_with_deferred_action_capability_check",
            "selectedTruthSurfaces": ["temporal_state"],
        },
    }
    bridge_proposal, bridge_meta = me_anna_ctl_core.build_main_ctl_temporal_outbound_proposal(
        checkup_prompt,
        fake_shadow,
        runtime={"timeState": {"wallTimeIso": checkup_anchor, "timezone": "Europe/Bucharest"}},
        message_timestamp=checkup_anchor,
        source_surface="telegram",
        session_key="agent:main:test",
    )
    expect(bool(bridge_meta.get("accepted")), f"Main/CTL bridge should accept structured timed outbound intent: {bridge_meta}", failures)
    expect(me_anna_ctl.coerce_text(bridge_proposal.get("proposalClass")) == "temporal_outbound", f"bridge should build temporal_outbound proposal: {bridge_proposal}", failures)
    expect(me_anna_ctl.coerce_text(bridge_proposal.get("windowStartAt")) == expected_checkup_start, f"bridge notBefore should be fresh receipt+5m: {bridge_proposal}", failures)
    expect(me_anna_ctl.coerce_text(bridge_proposal.get("windowEndAt")) == expected_checkup_end, f"bridge dueBy should allow the 1-minute due window: {bridge_proposal}", failures)
    late_runtime = {
        "timeState": {"wallTimeIso": checkup_anchor, "timezone": "Europe/Bucharest"},
        "mainCtlShadow": fake_shadow,
    }
    late_proposal, late_bridge = me_anna_ctl_core.refresh_main_ctl_temporal_outbound_proposal_from_runtime(
        checkup_prompt,
        late_runtime,
        current_proposal={},
        current_bridge={},
        message_timestamp=checkup_anchor,
        source_surface="telegram",
        session_key="agent:main:test",
    )
    expect(me_anna_ctl.coerce_text(late_proposal.get("proposalClass")) == "temporal_outbound", "late Main/CTL bridge refresh should rebuild a missing temporal proposal before direct-reply fallback", failures)
    expect(bool(late_bridge.get("accepted")), "late Main/CTL bridge refresh should preserve accepted bridge metadata", failures)
    expect(bool(late_runtime.get("mainCtlTemporalOutboundProposal")), "late Main/CTL bridge refresh should persist proposal in runtime", failures)
    future_orientation = me_anna_turn_orientation.build_turn_orientation_frame(
        turn_id="turn-due-task-v2-orientation-001",
        user_prompt=checkup_prompt,
        base_deck={},
        evidence_plan={
            "turnOrientationFrame": {
                "orientationClass": "operator_directive_with_timed_future_action",
                "selectedMemoryQueries": [
                    {
                        "queryId": "visible-offset-visible_frame-5",
                        "intent": "structured_visible_offset_retrieval",
                        "offsetKind": "visible_frame",
                        "targetOffset": 5,
                    }
                ],
            }
        },
        decision={
            "semanticFamily": "operator_directive_with_timed_future_action",
            "controllerActionRequests": fake_shadow["mainCtlDecision"]["controllerActionRequests"],
        },
    )
    expect(
        not future_orientation.get("selectedMemoryQueries"),
        f"future-action time quantity must not become exact-offset memory retrieval: {future_orientation}",
        failures,
    )
    checkup_commit = me_anna_ctl_core.commit_codex_temporal_directive_proposal(
        conn,
        workspace,
        bridge_proposal,
        prompt=checkup_prompt,
        session_key="agent:main:test",
        turn_id="turn-due-task-v2-checkup-001",
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
        message_timestamp=checkup_anchor,
        source_surface="telegram",
    )
    checkup_action = checkup_commit.get("action") if isinstance(checkup_commit.get("action"), dict) else {}
    checkup_packet = checkup_action.get("deferredTaskPacket") if isinstance(checkup_action.get("deferredTaskPacket"), dict) else {}
    expect(checkup_commit.get("status") == "PASS", "Main/CTL-owned check-up bridge should commit a timed outbound action", failures)
    expect(me_anna_ctl.coerce_text(checkup_action.get("laneClass")) == "live_turn", f"Main/CTL-owned check-up should execute as a delayed live ME-ANNA turn, not alarm/message transport: {checkup_action}", failures)
    expect(me_anna_ctl.coerce_text(checkup_packet.get("taskClass")) == "deferred_live_turn_due_task", f"Main/CTL-owned check-up should preserve live due-task packet: {checkup_packet}", failures)
    expect(me_anna_ctl.coerce_text(checkup_packet.get("executorKey")) == "main_ctl_deferred_turn", f"Main/CTL-owned check-up should use live-turn executor: {checkup_packet}", failures)
    expect(me_anna_ctl.coerce_text(checkup_packet.get("answerSubjectText")) == "Check up on the operator now as the scheduled follow-up.", f"check-up due task should store the answer subject: {checkup_packet}", failures)
    expect(me_anna_ctl.coerce_text(checkup_packet.get("taskPromptText")) == "Check up on the operator now as the scheduled follow-up.", f"check-up due task should store a clean task prompt, not the due protocol envelope: {checkup_packet}", failures)
    expect("due-time execution context" not in me_anna_ctl.coerce_text(checkup_packet.get("taskPromptText")).lower(), f"check-up due packet state must not persist due protocol context: {checkup_packet}", failures)
    expect("5 minutes" not in me_anna_ctl.coerce_text(checkup_packet.get("taskPromptText")).lower(), f"check-up due prompt should not reschedule itself: {checkup_packet}", failures)
    expect(me_anna_ctl.coerce_text(checkup_action.get("notBefore")) == expected_checkup_start, f"check-up notBefore should be fresh receipt+5m: {checkup_action}", failures)
    expect(me_anna_ctl.coerce_text(checkup_action.get("dueBy")) == expected_checkup_end, f"check-up dueBy should allow the 1-minute due window: {checkup_action}", failures)

    mixed_self_state_request = me_anna_outbound_actions.ingest_explicit_request(
        workspace,
        prompt="Ok. Message me in 5 minutes and Tell me how do you feel",
        session_key="agent:main:test",
        source_turn_id="turn-due-task-v2-mixed-self-state-001",
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
        message_timestamp=checkup_anchor,
        source_surface="telegram",
        permission_override=False,
    )
    mixed_self_state_action = mixed_self_state_request.get("action") if isinstance(mixed_self_state_request.get("action"), dict) else {}
    mixed_self_state_packet = mixed_self_state_action.get("deferredTaskPacket") if isinstance(mixed_self_state_action.get("deferredTaskPacket"), dict) else {}
    expect(mixed_self_state_request.get("status") == "PASS", "mixed timed self-state request should open an outbound action", failures)
    expect(me_anna_ctl.coerce_text(mixed_self_state_action.get("laneClass")) == "live_turn", f"mixed timed self-state request should execute as a deferred live turn: {mixed_self_state_action}", failures)
    expect(me_anna_ctl.coerce_text(mixed_self_state_packet.get("taskClass")) == "deferred_live_turn_due_task", f"mixed timed self-state request should not become a generic operator_message_due_task: {mixed_self_state_packet}", failures)
    expect("tell me how do you feel" in me_anna_ctl.coerce_text(mixed_self_state_packet.get("taskPromptText")).lower(), f"mixed timed self-state due prompt should preserve the answer-bearing request: {mixed_self_state_packet}", failures)
    expect("due-time execution context" not in me_anna_ctl.coerce_text(mixed_self_state_packet.get("taskPromptText")).lower(), f"mixed timed self-state packet state must not persist due protocol context: {mixed_self_state_packet}", failures)
    expect("respond now to the non-timing content" not in me_anna_ctl.coerce_text(mixed_self_state_packet.get("taskPromptText")).lower(), f"mixed timed self-state packet state must keep protocol instruction out of taskPromptText: {mixed_self_state_packet}", failures)
    expect("do not schedule" not in me_anna_ctl.coerce_text(mixed_self_state_packet.get("taskPromptText")).lower(), f"mixed timed self-state packet state must not store scheduler-control text in taskPromptText: {mixed_self_state_packet}", failures)
    checkup_slot = next(
        (
            item
            for item in (checkup_action.get("dispatchSchedule") if isinstance(checkup_action.get("dispatchSchedule"), list) else [])
            if isinstance(item, dict)
        ),
        {},
    )
    checkup_detail, checkup_title, checkup_message, checkup_why = me_anna_ctl_core.build_outbound_action_queue_detail(checkup_action, checkup_slot)
    checkup_queue_meta = me_anna_ctl_core.queue_operator_reciprocity_item(conn, "agent:main:test", checkup_detail, [])
    checkup_queue_item = me_anna_ctl_core.fetch_idle_queue_item(conn, me_anna_ctl.coerce_text(checkup_queue_meta.get("queueId"))) or {}
    expect(me_anna_ctl.coerce_text(checkup_queue_item.get("visibilityClass")) == "operator_visible", "operator-visible outbound actions should create operator-visible queue items", failures)
    checkup_message_meta = me_anna_ctl_core.create_operator_message(
        conn,
        workspace,
        checkup_queue_item,
        "important",
        checkup_title,
        checkup_message,
        checkup_why,
        "Reply only if you want to change the temporal rule or supersede this temporal intent.",
        "telegram",
        "",
        "",
        [],
        context_json={"sourceActionId": me_anna_ctl.coerce_text(checkup_action.get("actionId"))},
    )
    checkup_message_row = conn.execute(
        "SELECT visibility_class FROM operator_messages WHERE message_id = ? LIMIT 1;",
        (me_anna_ctl.coerce_text(checkup_message_meta.get("messageId")),),
    ).fetchone()
    expect(str(checkup_message_row["visibility_class"]) == "operator_visible", "operator-visible outbound actions should create operator-visible operator_messages rows", failures)
    conn.execute(
        "UPDATE operator_messages SET visibility_class = 'internal_only' WHERE message_id = ?;",
        (me_anna_ctl.coerce_text(checkup_message_meta.get("messageId")),),
    )
    conn.commit()
    visibility_repairs = me_anna_ctl_core.reconcile_outbound_operator_message_visibility(conn, workspace)
    repaired_message_row = conn.execute(
        "SELECT visibility_class FROM operator_messages WHERE message_id = ? LIMIT 1;",
        (me_anna_ctl.coerce_text(checkup_message_meta.get("messageId")),),
    ).fetchone()
    expect(bool(visibility_repairs), "operator-visible outbound action repair should detect hidden delivery rows", failures)
    expect(str(repaired_message_row["visibility_class"]) == "operator_visible", "operator-visible outbound action repair should promote hidden delivery rows", failures)
    message_due_tasks = me_anna_due_tasks.load_due_task_state(workspace)
    message_entry = next(
        (
            item
            for item in (message_due_tasks.get("entries") if isinstance(message_due_tasks.get("entries"), list) else [])
            if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("actionId")) == me_anna_ctl.coerce_text(timed_action.get("actionId"))
        ),
        {},
    )
    expect(bool(message_entry), "timed message action should create a v2 due-task registry entry", failures)
    expect(me_anna_ctl.coerce_text(message_entry.get("taskClass")) == "deferred_live_turn_due_task", "non-literal timed message due-task entry should become a fresh Main/CTL due turn", failures)
    expect(me_anna_ctl.coerce_text(message_entry.get("executionMode")) == "main_ctl_live_turn", "non-literal timed message due-task entry should preserve main_ctl_live_turn mode", failures)
    expect(me_anna_ctl.coerce_text(message_entry.get("temporalIntentId")) == me_anna_ctl.coerce_text(timed_intent.get("temporalIntentId")), "timed message due-task entry should link back to the mirrored temporal intent", failures)
    reference_message_timestamp = "2026-03-29T05:00:00Z"
    reference_time_state = me_anna_temporal_law.build_time_state()
    reference_time_state["wallTimeIso"] = reference_message_timestamp
    reference_time_state["lastSyncAt"] = reference_message_timestamp
    reference_time_state["lastUpdatedAt"] = reference_message_timestamp
    reference_time_state["timezone"] = "Europe/Bucharest"
    expect(
        me_anna_ctl_core.prompt_requests_structured_future_action("tomorrow at 9, from then on reply in short paragraphs"),
        "timed directive wording should be recognized as a structured future action prompt",
        failures,
    )
    obvious_timed_directive = me_anna_ctl_core.build_obvious_timed_directive_proposal(
        "tomorrow at 9, from then on reply in short paragraphs",
        workspace=workspace,
        runtime={"timeState": reference_time_state},
        message_timestamp=reference_message_timestamp,
    )
    expect(me_anna_ctl.coerce_text(obvious_timed_directive.get("proposalClass")) == "directive_candidate", "obvious timed directive helper should synthesize a directive_candidate proposal", failures)
    expect(me_anna_ctl.coerce_text(obvious_timed_directive.get("executorKey")) == "directive_state_write", "obvious timed directive helper should route to directive_state_write", failures)
    expect(me_anna_ctl.coerce_text(obvious_timed_directive.get("triggerKind")) in {"absolute_time", "relative_window"}, "obvious timed directive helper should produce a timed trigger kind", failures)
    canonicalized_directive, canonical_meta = me_anna_ctl_core.canonicalize_future_action_proposal(
        "tomorrow at 9, from then on reply in short paragraphs",
        obvious_timed_directive,
        workspace=workspace,
        session_key="agent:main:test",
        source_surface="telegram",
        message_timestamp=reference_message_timestamp,
        runtime={"timeState": reference_time_state},
    )
    expect(me_anna_ctl.coerce_text(canonicalized_directive.get("proposalClass")) == "directive_candidate", "timed directive canonicalization should preserve directive_candidate instead of collapsing to temporal_outbound", failures)
    expect(me_anna_ctl.coerce_text(canonicalized_directive.get("executorKey")) == "directive_state_write", "timed directive canonicalization should preserve directive_state_write executor", failures)
    expect(not bool(canonical_meta.get("obviousTimedOutbound")), "timed directive canonicalization should not report obviousTimedOutbound", failures)

    now_dt = me_anna_temporal_law.now_dt()
    start_at = (now_dt + me_anna_temporal_law.timedelta(minutes=2)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    end_at = (now_dt + me_anna_temporal_law.timedelta(minutes=3)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    directive_commit = me_anna_ctl_core.commit_codex_temporal_directive_proposal(
        conn,
        workspace,
        _directive_proposal(start_at, end_at),
        prompt="tomorrow at 9, from then on reply in short paragraphs",
        session_key="agent:main:test",
        turn_id="turn-due-task-v2-directive-001",
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
    )
    expect(directive_commit.get("status") == "PASS", "timed directive proposal should commit into a due task", failures)
    expect(me_anna_ctl.coerce_text(directive_commit.get("reason")) == "timed_directive_due_task_committed", "timed directive proposal should use the due-task commit path", failures)
    directive_packet = directive_commit.get("packet") if isinstance(directive_commit.get("packet"), dict) else {}
    directive_entry = directive_commit.get("dueTaskEntry") if isinstance(directive_commit.get("dueTaskEntry"), dict) else {}
    directive_intent = directive_commit.get("intent") if isinstance(directive_commit.get("intent"), dict) else {}
    expect(me_anna_ctl.coerce_text(directive_packet.get("taskClass")) == "directive_state_write_due_task", "timed directive packet should use directive_state_write_due_task", failures)
    expect(me_anna_ctl.coerce_text(directive_intent.get("executorKey")) == "directive_state_write", "timed directive intent should use executorKey=directive_state_write", failures)
    outbound_state = me_anna_outbound_actions.load_state(workspace)
    outbound_actions = outbound_state.get("actions") if isinstance(outbound_state.get("actions"), list) else []
    expect(
        not any(
            isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("sourceTurnId")) == "turn-due-task-v2-directive-001"
            for item in outbound_actions
        ),
        "timed directive commit should not create an outbound action projection",
        failures,
    )
    due_review = call_with_payload(
        me_anna_ctl_core.cmd_due_task_review,
        {"packetId": me_anna_ctl.coerce_text(directive_packet.get("packetId")), "limit": 5},
        workspace=workspace,
    )
    reviewed_entries = due_review.get("deferredDueTaskEntries") if isinstance(due_review.get("deferredDueTaskEntries"), list) else []
    expect(len(reviewed_entries) == 1, "due-task-review should filter to the requested packet id", failures)

    execution = me_anna_ctl_core.execute_due_task_packet(
        conn,
        workspace,
        {},
        directive_intent,
        source_ref="due_task_v2_selftest",
    )
    expect(execution.get("status") == "PASS", "timed directive due task should apply through the deterministic executor", failures)
    directives_state = me_anna_ctl.load_operator_directives_state(workspace)
    directives = directives_state.get("directives") if isinstance(directives_state.get("directives"), list) else []
    active_directive = next(
        (
            item
            for item in directives
            if isinstance(item, dict)
            and me_anna_ctl.coerce_text(item.get("directiveId")) == me_anna_ctl.coerce_text(((execution.get("directiveRecord") or {}) if isinstance(execution.get("directiveRecord"), dict) else {}).get("directiveId"))
        ),
        {},
    )
    expect(me_anna_ctl.coerce_text(active_directive.get("status")) == "active", "deterministic directive execution should activate the stored directive snapshot", failures)
    current_intents = me_anna_temporal_law.load_intent_state(workspace)
    executed_intent = next(
        (
            item
            for item in (current_intents.get("entries") if isinstance(current_intents.get("entries"), list) else [])
            if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("temporalIntentId")) == me_anna_ctl.coerce_text(directive_intent.get("temporalIntentId"))
        ),
        {},
    )
    expect(me_anna_ctl.coerce_text(executed_intent.get("state")) == "dispatched", "successful deterministic directive execution should close the temporal intent as dispatched", failures)
    post_execution_due_tasks = me_anna_due_tasks.load_due_task_state(workspace)
    executed_entry = next(
        (
            item
            for item in (post_execution_due_tasks.get("entries") if isinstance(post_execution_due_tasks.get("entries"), list) else [])
            if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("packetId")) == me_anna_ctl.coerce_text(directive_packet.get("packetId"))
        ),
        {},
    )
    expect(me_anna_ctl.coerce_text(executed_entry.get("state")) == "completed", "successful deterministic directive execution should complete the due-task entry", failures)
    expect(str(me_anna_ctl_core.OPERATOR_DIRECTIVES_STATE_REL) in list(executed_entry.get("proofRefs") or []), "successful deterministic directive execution should record directive-state evidence", failures)

    expired_candidate = me_anna_ctl_core.normalize_operator_directive_record(
        {
            "directiveId": "directive-expired-selftest-001",
            "status": "pending_confirmation",
            "domain": "interaction_style",
            "subjectKey": "reply_style:expired",
            "rawInstruction": "reply in short paragraphs",
            "canonicalRestatement": "Reply in short paragraphs.",
            "summary": "Reply in short paragraphs.",
            "durationKind": "fixed_window",
            "expiresAt": (now_dt - me_anna_temporal_law.timedelta(minutes=1)).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            "sourceTurnId": "turn-due-task-v2-expired-001",
            "createdAt": me_anna_temporal_law.now_iso(),
        }
    )
    expired_packet = me_anna_due_tasks.build_directive_due_task_packet(
        prompt="after two minutes, reply in short paragraphs",
        proposal=_directive_proposal(start_at, end_at),
        normalizedDirectiveCandidate={**expired_candidate, "sourceDirectiveId": "directive-expired-selftest-001"},
    )
    expired_intent = me_anna_temporal_law.sync_due_task_intent(
        workspace,
        expired_packet,
        session_key="agent:main:test",
        trigger_kind="relative_window",
        window_start_at=me_anna_temporal_law.now_iso(),
        window_end_at=(me_anna_temporal_law.now_dt() + me_anna_temporal_law.timedelta(minutes=1)).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        summary="Expired directive due task for clarification selftest.",
        source_ref="turn-due-task-v2-expired-001",
        source_turn_id="turn-due-task-v2-expired-001",
        source_directive_id="directive-expired-selftest-001",
    )
    me_anna_due_tasks.sync_due_task_packet(
        workspace,
        expired_packet,
        state=me_anna_temporal_law.due_task_registry_state_from_intent(expired_intent),
        session_key="agent:main:test",
        summary="Expired directive due task for clarification selftest.",
        temporal_intent_id=me_anna_ctl.coerce_text(expired_intent.get("temporalIntentId")),
        workflow_id=me_anna_ctl.coerce_text(expired_intent.get("temporalWorkflowId")),
        workflow_run_id=me_anna_ctl.coerce_text(expired_intent.get("temporalRunId")),
        source_ref="turn-due-task-v2-expired-001",
    )
    count_before = int(conn.execute("SELECT COUNT(*) FROM operator_messages;").fetchone()[0])
    first_failure = me_anna_ctl_core.execute_due_task_packet(
        conn,
        workspace,
        {},
        expired_intent,
        source_ref="due_task_v2_selftest",
    )
    count_after_first = int(conn.execute("SELECT COUNT(*) FROM operator_messages;").fetchone()[0])
    second_failure = me_anna_ctl_core.execute_due_task_packet(
        conn,
        workspace,
        {},
        expired_intent,
        source_ref="due_task_v2_selftest",
    )
    count_after_second = int(conn.execute("SELECT COUNT(*) FROM operator_messages;").fetchone()[0])
    expect(first_failure.get("status") == "FAIL", "expired timed directive task should fail deterministically", failures)
    expect(bool(me_anna_ctl.coerce_text(first_failure.get("clarificationMessageId"))), "expired timed directive task should send one due-time clarification notice", failures)
    expect(count_after_first == count_before + 1, "first due-time clarification failure should create exactly one operator message", failures)
    expect(count_after_second == count_after_first, "second due-time clarification failure should not create a duplicate operator message", failures)
    clarification_state = me_anna_due_tasks.load_due_task_state(workspace)
    clarification_entry = next(
        (
            item
            for item in (clarification_state.get("entries") if isinstance(clarification_state.get("entries"), list) else [])
            if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("packetId")) == me_anna_ctl.coerce_text(expired_packet.get("packetId"))
        ),
        {},
    )
    expect(me_anna_ctl.coerce_text(clarification_entry.get("state")) == "clarification_sent", "failed deterministic due task should settle into clarification_sent after the one allowed notice", failures)
    expect(
        me_anna_ctl.coerce_text(second_failure.get("clarificationMessageId")) == me_anna_ctl.coerce_text(first_failure.get("clarificationMessageId")),
        "repeated execution should reuse the same clarification message id instead of emitting a new notice",
        failures,
    )

    if failures:
        print("FAIL")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS due_task_v2_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
