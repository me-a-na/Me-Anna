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
    expect(me_anna_ctl.coerce_text(message_entry.get("taskClass")) == "operator_message_due_task", "timed message due-task entry should preserve operator_message_due_task class", failures)
    expect(me_anna_ctl.coerce_text(message_entry.get("executionMode")) == "present_main_realization", "timed message due-task entry should preserve present_main_realization mode", failures)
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
    print("PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
