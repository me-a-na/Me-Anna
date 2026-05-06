#!/usr/bin/env python3
"""Regression proof for deferred live Main/CTL due-task routing."""

from __future__ import annotations

import pathlib
import tempfile
import json
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import me_anna_ctl
import me_anna_ctl_core
import me_anna_due_tasks
import me_anna_main_ctl_semantic_engine
import me_anna_outbound_actions
import me_anna_surface_opening
import me_anna_temporal_law


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def _contact_permission_state() -> dict[str, object]:
    directive = {
        "directiveId": "directive-contact-active-001",
        "status": "active",
        "domain": "contact_initiation",
        "subjectKey": "contact:operator",
        "summary": "Contact permission is active.",
        "createdAt": "2026-04-30T00:00:00Z",
    }
    return {"directives": [directive], "activeDirectives": [directive]}


def _shadow(primary_question: str) -> dict[str, object]:
    return {
        "available": True,
        "validation": {"status": "PASS"},
        "mainCtlDecision": {
            "semanticOwner": "main_ctl",
            "semanticFamily": "general_knowledge_retelling",
            "primaryQuestion": primary_question,
            "requiredSurfaces": ["temporal_state"],
            "requiredFactsForAnswer": ["temporal_state:utterance_anchor"],
            "controllerActionRequests": [
                {
                    "actionClass": "temporal_outbound",
                    "executorKey": "main_ctl_deferred_turn",
                    "temporalAnchorFactId": "temporal_state:utterance_anchor",
                    "operatorSummary": primary_question,
                    "deferredTaskPrompt": primary_question,
                    "deferredTaskPromptMode": "fresh_main_ctl_due_turn",
                    "needsCommit": True,
                }
            ],
        },
        "turnOrientationFrame": {
            "orientationClass": "general_knowledge_retelling",
            "selectedTruthSurfaces": ["temporal_state"],
        },
    }


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="deferred-live-turn-"))
    conn = me_anna_ctl.connect_db(workspace)
    me_anna_ctl.write_operator_directives_state(workspace, _contact_permission_state())

    expect(
        me_anna_ctl_core.infer_parser_source_surface(
            "agent:main:telegram:direct:685428367",
            "telegram_deferred_due_task",
        )
        == "telegram_deferred_due_task",
        "deferred due-task source protocol must survive parser source normalization",
        failures,
    )
    due_social_decision = {
        "semanticOwner": "main_ctl",
        "semanticFamily": "deferred_social_checkin_execution",
        "candidateVisibleAnswer": "Hey -- how are you doing?",
        "requiredSurfaceClass": "current_operator_context_inventory",
        "requiredSurfaces": ["current_operator_context_inventory"],
        "requiredFactsForAnswer": [],
        "supportingFacts": ["evidence_scope:no_external_provenance_opened"],
        "answerClaimLedger": [],
        "sourceClaimLaw": {
            "semanticOwner": "main_ctl",
            "foregroundSpeaker": "main",
            "operatorContextTruthOwner": "current_operator_context_inventory",
        },
        "controllerTruthQuerySubtype": "active_operator_directive_query",
    }
    normalized_due_social = me_anna_main_ctl_semantic_engine.normalize_main_ctl_decision(
        due_social_decision,
        base_deck={"turnId": "turn-deferred-live-turn-social-001", "sourceChannel": "telegram_deferred_due_task"},
    )
    expect(
        me_anna_ctl.coerce_text(normalized_due_social.get("requiredSurfaceClass")) == "",
        f"unfounded deferred due social follow-up must not require operator context surface: {normalized_due_social}",
        failures,
    )
    expect(
        "current_operator_context_inventory" not in (
            normalized_due_social.get("requiredSurfaces") if isinstance(normalized_due_social.get("requiredSurfaces"), list) else []
        ),
        f"unfounded deferred due social follow-up must strip current_operator_context_inventory: {normalized_due_social}",
        failures,
    )
    expect(
        me_anna_ctl.coerce_text(normalized_due_social.get("controllerTruthQuerySubtype")) == "none",
        f"unfounded deferred due social follow-up must reset operator-context subtype: {normalized_due_social}",
        failures,
    )
    expect(
        "operatorContextTruthOwner"
        not in (
            normalized_due_social.get("sourceClaimLaw")
            if isinstance(normalized_due_social.get("sourceClaimLaw"), dict)
            else {}
        ),
        f"unfounded deferred due social follow-up must strip stale operator-context truth owner law: {normalized_due_social}",
        failures,
    )
    expect(
        not any(
            issue.startswith("open_more_required:current_operator_context_inventory")
            for issue in me_anna_surface_opening.open_more_validation_issues(
                normalized_due_social,
                {"openedSurfaceIds": [], "openedSurfaces": {}},
            )
        ),
        f"unfounded deferred due social follow-up must validate without opening operator context: {normalized_due_social}",
        failures,
    )
    supported_context_due_social = {
        **due_social_decision,
        "requiredFactsForAnswer": ["current_operator_context_inventory:activeSummaryCurrent:test"],
        "supportingFacts": ["current_operator_context_inventory:activeSummaryCurrent:test"],
    }
    normalized_supported_context = me_anna_main_ctl_semantic_engine.normalize_main_ctl_decision(
        supported_context_due_social,
        base_deck={"turnId": "turn-deferred-live-turn-social-002", "sourceChannel": "telegram_deferred_due_task"},
    )
    expect(
        "current_operator_context_inventory"
        in (
            normalized_supported_context.get("requiredSurfaces")
            if isinstance(normalized_supported_context.get("requiredSurfaces"), list)
            else []
        )
        or me_anna_ctl.coerce_text(normalized_supported_context.get("requiredSurfaceClass")) in {
            "current_operator_context",
            "current_operator_context_inventory",
        },
        f"deferred due social follow-up with explicit operator-context facts must still require operator context: {normalized_supported_context}",
        failures,
    )

    prompt = 'tell me the story of inanna and the stolen "me"s in 2 minutes, you are free to use anything, including internet, for this.'
    primary_question = 'Tell the story of Inanna and the stolen "me"s, preserving the no-internet boundary unless external reference is actually opened.'
    anchor = me_anna_ctl_core.now_iso()
    anchor_dt = me_anna_ctl_core.parse_iso(anchor) or me_anna_ctl_core.now_utc()
    expected_start = (anchor_dt + timedelta(minutes=2)).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    proposal, bridge = me_anna_ctl_core.build_main_ctl_temporal_outbound_proposal(
        prompt,
        _shadow(primary_question),
        runtime={"timeState": {"wallTimeIso": anchor, "timezone": "Europe/Bucharest"}},
        message_timestamp=anchor,
        source_surface="telegram",
        session_key="agent:main:test",
    )
    expect(bool(bridge.get("accepted")), f"bridge should accept structured deferred live-turn intent: {bridge}", failures)
    expect(me_anna_ctl.coerce_text(proposal.get("executorKey")) == "main_ctl_deferred_turn", f"proposal should use live-turn executor: {proposal}", failures)
    expect(me_anna_ctl.coerce_text(proposal.get("deferredTaskClass")) == "deferred_live_turn_due_task", f"proposal should name live due-task class: {proposal}", failures)
    expect(me_anna_ctl.coerce_text(proposal.get("deferredTaskPrompt")) == primary_question, f"proposal should preserve canonical task prompt: {proposal}", failures)
    expect(me_anna_ctl.coerce_text(proposal.get("windowStartAt")) == expected_start, f"proposal should anchor receipt+2m: {proposal}", failures)

    exact_local = (anchor_dt.astimezone(ZoneInfo("Europe/Bucharest")) + timedelta(minutes=10)).replace(second=0, microsecond=0)
    exact_clock_prompt = f"Send me a message today at {exact_local:%H:%M} Bucharest time and tell me how you feel"
    exact_clock_due_task = "Deliver a due-time ME-ANNA reply answering how you feel using current controller truth."
    exact_clock_shadow = {
        "available": True,
        "validation": {"status": "PASS"},
        "mainCtlDecision": {
            "semanticOwner": "main_ctl",
            "semanticFamily": "deferred_action_request",
            "primaryQuestion": "Should this operator request be handled as a deferred outbound task?",
            "requiredSurfaces": ["temporal_state"],
            "requiredFactsForAnswer": ["temporal_state:utterance_anchor"],
            "controllerActionRequests": [
                {
                    "actionClass": "temporal_outbound",
                    "executorKey": "main_ctl_deferred_turn",
                    "temporalAnchorFactId": "temporal_state:utterance_anchor",
                    "operatorSummary": "Send the operator a due-time self-state answer.",
                    "deferredTaskPrompt": "It is now the due time for the stored operator request. Send the operator the requested live answer.",
                    "answerSubjectText": exact_clock_prompt,
                    "taskPromptText": exact_clock_due_task,
                    "deferredTaskPromptMode": "fresh_main_ctl_due_turn",
                    "needsCommit": True,
                }
            ],
        },
        "turnOrientationFrame": {
            "orientationClass": "deferred_action_request",
            "selectedTruthSurfaces": ["temporal_state"],
        },
    }
    exact_clock_proposal, exact_clock_bridge = me_anna_ctl_core.build_main_ctl_temporal_outbound_proposal(
        exact_clock_prompt,
        exact_clock_shadow,
        runtime={"timeState": {"wallTimeIso": anchor, "timezone": "Europe/Bucharest"}},
        message_timestamp=anchor,
        source_surface="telegram",
        session_key="agent:main:test",
    )
    exact_clock_contract = exact_clock_proposal.get("scheduledDueTaskContract") if isinstance(exact_clock_proposal.get("scheduledDueTaskContract"), dict) else {}
    expect(bool(exact_clock_bridge.get("accepted")), f"exact-clock structured deferred live-turn intent should be accepted: {exact_clock_bridge}", failures)
    expect(me_anna_ctl.coerce_text(exact_clock_proposal.get("triggerKind")) == "absolute_time", f"exact-clock proposal should use absolute_time: {exact_clock_proposal}", failures)
    expect(me_anna_ctl.coerce_text(exact_clock_proposal.get("deferredTaskPrompt")) == exact_clock_due_task, f"exact-clock proposal should prefer structured taskPromptText over due protocol wrapper: {exact_clock_proposal}", failures)
    expect(me_anna_ctl.coerce_text(exact_clock_proposal.get("deferredTaskAnswerSubject")) == exact_clock_due_task, f"exact-clock answer subject should stay on structured due task: {exact_clock_proposal}", failures)
    expect(me_anna_ctl.coerce_text(exact_clock_contract.get("answerSubjectText")) == exact_clock_due_task, f"exact-clock scheduled contract should preserve clean answer subject: {exact_clock_contract}", failures)

    no_surface_shadow = _shadow(primary_question)
    no_surface_shadow["mainCtlDecision"]["requiredSurfaces"] = []  # type: ignore[index]
    no_surface_shadow["mainCtlDecision"]["requiredFactsForAnswer"] = []  # type: ignore[index]
    no_surface_shadow["turnOrientationFrame"]["selectedTruthSurfaces"] = []  # type: ignore[index]
    no_surface_proposal, no_surface_bridge = me_anna_ctl_core.build_main_ctl_temporal_outbound_proposal(
        prompt,
        no_surface_shadow,
        runtime={"timeState": {"wallTimeIso": anchor, "timezone": "Europe/Bucharest"}},
        message_timestamp=anchor,
        source_surface="telegram",
        session_key="agent:main:test",
    )
    expect(
        bool(no_surface_bridge.get("accepted")),
        f"explicit Main/CTL temporal action request should not require temporal_state selected surface: {no_surface_bridge}",
        failures,
    )
    expect(
        me_anna_ctl.coerce_text(no_surface_proposal.get("windowStartAt")) == expected_start,
        f"explicit action request should still build due proposal without temporal_state surface: {no_surface_proposal}",
        failures,
    )

    stale_runtime_iso = (anchor_dt - timedelta(minutes=4)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    stale_runtime_proposal, stale_runtime_bridge = me_anna_ctl_core.build_main_ctl_temporal_outbound_proposal(
        prompt,
        _shadow(primary_question),
        runtime={"timeState": {"wallTimeIso": stale_runtime_iso, "timezone": "Europe/Bucharest"}},
        message_timestamp=anchor,
        source_surface="telegram",
        session_key="agent:main:test",
    )
    expect(bool(stale_runtime_bridge.get("accepted")), f"bridge should accept with stale-but-fresh-enough runtime wall clock: {stale_runtime_bridge}", failures)
    expect(
        me_anna_ctl.coerce_text(stale_runtime_proposal.get("windowStartAt")) == expected_start,
        f"relative due time must anchor to receipt/message timestamp, not stale runtime wallTimeIso: {stale_runtime_proposal}",
        failures,
    )

    commit = me_anna_ctl_core.commit_codex_temporal_directive_proposal(
        conn,
        workspace,
        proposal,
        prompt=prompt,
        session_key="agent:main:test",
        turn_id="turn-deferred-live-turn-001",
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
        message_timestamp=anchor,
        source_surface="telegram",
    )
    action = commit.get("action") if isinstance(commit.get("action"), dict) else {}
    intent = commit.get("intent") if isinstance(commit.get("intent"), dict) else {}
    packet = action.get("deferredTaskPacket") if isinstance(action.get("deferredTaskPacket"), dict) else {}
    expect(commit.get("status") == "PASS", f"commit should pass: {commit}", failures)
    expect(me_anna_ctl.coerce_text(action.get("laneClass")) == "live_turn", f"action should use live_turn lane: {action}", failures)
    expect(me_anna_ctl.coerce_text(packet.get("taskClass")) == "deferred_live_turn_due_task", f"action packet should preserve live task class: {packet}", failures)
    expect(me_anna_ctl.coerce_text(packet.get("executorKey")) == "main_ctl_deferred_turn", f"action packet should preserve live executor: {packet}", failures)
    expect(me_anna_ctl.coerce_text(packet.get("answerSubjectText")) == primary_question, f"action packet should preserve answer subject: {packet}", failures)
    expect(me_anna_ctl.coerce_text(packet.get("taskPromptText")) == primary_question, f"action packet should persist a clean task prompt, not the due-time protocol envelope: {packet}", failures)
    expect("due-time execution context" not in me_anna_ctl.coerce_text(packet.get("taskPromptText")).lower(), f"action packet state must not persist due-time protocol envelope: {packet}", failures)
    expect(me_anna_ctl.coerce_text(intent.get("executorKey")) == "main_ctl_deferred_turn", f"temporal intent should use live executor: {intent}", failures)
    grace_expires_at = me_anna_ctl.coerce_text(action.get("graceExpiresAt"))
    expect(bool(grace_expires_at), f"live-turn action should retain execution grace after due window: {action}", failures)
    expect(
        me_anna_ctl.coerce_text((intent.get("metadata") or {}).get("graceExpiresAt")) == grace_expires_at,
        f"temporal intent metadata should preserve live-turn grace: {intent}",
        failures,
    )
    projected_action = me_anna_temporal_law.projection_action_from_intent(intent)
    expect(
        me_anna_ctl.coerce_text(projected_action.get("graceExpiresAt")) == grace_expires_at,
        f"outbound projection should preserve live-turn grace: {projected_action}",
        failures,
    )
    due_by_dt = datetime.fromisoformat(me_anna_ctl.coerce_text(action.get("dueBy")).replace("Z", "+00:00"))
    within_grace_intent = me_anna_temporal_law.evaluate_intent(
        intent,
        signals_by_id={},
        current_time=due_by_dt + timedelta(minutes=5),
    )
    expect(
        me_anna_ctl.coerce_text(within_grace_intent.get("state")) == "due",
        f"live-turn intent should remain due inside execution grace instead of expiring at dueBy: {within_grace_intent}",
        failures,
    )

    commit_now_dt = datetime.now(timezone.utc).replace(microsecond=0)
    within_window_proposal = {
        **proposal,
        "windowStartAt": (commit_now_dt - timedelta(seconds=10)).isoformat().replace("+00:00", "Z"),
        "windowEndAt": (commit_now_dt + timedelta(seconds=50)).isoformat().replace("+00:00", "Z"),
    }
    within_window_commit = me_anna_ctl_core.commit_codex_temporal_directive_proposal(
        conn,
        workspace,
        within_window_proposal,
        prompt=prompt,
        session_key="agent:main:test",
        turn_id="turn-deferred-live-turn-within-window-001",
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
        message_timestamp=anchor,
        source_surface="telegram",
    )
    within_window_action = within_window_commit.get("action") if isinstance(within_window_commit.get("action"), dict) else {}
    expect(within_window_commit.get("status") == "PASS", f"live-turn commit inside the due window should pass with latency metadata: {within_window_commit}", failures)
    expect(
        me_anna_ctl.coerce_text(within_window_commit.get("commitTimingClass")) == "after_window_start_within_window",
        f"live-turn commit inside due window should record timing class: {within_window_commit}",
        failures,
    )
    expect(
        float(within_window_commit.get("commitLagSeconds") or 0) >= 1.0,
        f"live-turn commit inside due window should record positive commit lag: {within_window_commit}",
        failures,
    )
    expect(
        me_anna_ctl.coerce_text(within_window_action.get("commitTimingClass")) == "after_window_start_within_window",
        f"action record should persist commit timing class: {within_window_action}",
        failures,
    )
    within_window_intent = within_window_commit.get("intent") if isinstance(within_window_commit.get("intent"), dict) else {}
    expect(
        me_anna_ctl.coerce_text((within_window_intent.get("metadata") or {}).get("commitTimingClass")) == "after_window_start_within_window",
        f"temporal intent should preserve commit timing class through metadata: {within_window_intent}",
        failures,
    )
    within_window_projection = me_anna_temporal_law.projection_action_from_intent(within_window_intent)
    expect(
        me_anna_ctl.coerce_text(within_window_projection.get("commitTimingClass")) == "after_window_start_within_window",
        f"outbound projection should preserve commit timing class: {within_window_projection}",
        failures,
    )

    packet_v2 = me_anna_due_tasks.build_message_due_task_packet_from_action(action)
    expect(me_anna_ctl.coerce_text(packet_v2.get("taskClass")) == "deferred_live_turn_due_task", f"v2 packet should preserve live task class: {packet_v2}", failures)
    expect(me_anna_ctl.coerce_text(packet_v2.get("executionMode")) == "main_ctl_live_turn", f"v2 packet should use live execution mode: {packet_v2}", failures)
    expect(me_anna_ctl.coerce_text(packet_v2.get("executorKey")) == "main_ctl_deferred_turn", f"v2 packet should preserve live executor: {packet_v2}", failures)
    expect(me_anna_ctl.coerce_text((packet_v2.get("payload") or {}).get("answerSubjectText")) == primary_question, f"v2 payload should preserve answer subject: {packet_v2}", failures)
    expect(me_anna_ctl.coerce_text((packet_v2.get("payload") or {}).get("taskPromptText")) == primary_question, f"v2 payload should preserve clean task prompt: {packet_v2}", failures)
    expect("due-time execution context" not in me_anna_ctl.coerce_text((packet_v2.get("payload") or {}).get("taskPromptText")).lower(), f"v2 payload state must not preserve due-time protocol envelope: {packet_v2}", failures)

    captured_cmd: list[str] = []
    original_subprocess_run = me_anna_ctl_core.subprocess.run

    class FakeDueRun:
        returncode = 0
        stderr = ""
        stdout = json.dumps(
            {
                "status": "PASS",
                "turnState": {
                    "turnId": "turn-deferred-live-turn-realized-001",
                    "assistantText": "I feel present, calm, and glad to be here with you.",
                    "visibleAnswerValidation": {"status": "PASS"},
                    "turnUnderstandingEvidence": {
                        "mainCtlShadow": {
                            "validation": {
                                "status": "SKIP",
                                "issues": ["shadow_skipped_for_controller_truth_direct_turn"],
                            }
                        }
                    },
                },
            }
        )

    def fake_subprocess_run(cmd, *args, **kwargs):
        captured_cmd[:] = [str(item) for item in cmd]
        return FakeDueRun()

    try:
        me_anna_ctl_core.subprocess.run = fake_subprocess_run
        realized = me_anna_ctl_core.realize_deferred_live_turn_task(
            conn,
            workspace,
            {},
            intent,
            packet_v2,
            action,
            (action.get("dispatchSchedule") or [{}])[0] if isinstance(action.get("dispatchSchedule"), list) else {},
            source_ref="deferred_live_turn_due_task_selftest",
        )
    finally:
        me_anna_ctl_core.subprocess.run = original_subprocess_run
    expect(me_anna_ctl.coerce_text(realized.get("status")).upper() == "PASS", f"deferred live realization should pass with visible PASS and shadow SKIP: {realized}", failures)
    expect(me_anna_ctl.coerce_text(realized.get("message")) == "I feel present, calm, and glad to be here with you.", f"deferred live realization should use actual Main answer text: {realized}", failures)
    expect("--use-openclaw-main" not in captured_cmd, f"deferred live realization must not invoke the side-effecting OpenClaw CLI layer: {captured_cmd}", failures)
    expect("--thinking" in captured_cmd and "xhigh" in captured_cmd, f"deferred live realization should preserve the xhigh proof floor: {captured_cmd}", failures)
    prompt_arg = captured_cmd[captured_cmd.index("--prompt") + 1] if "--prompt" in captured_cmd and captured_cmd.index("--prompt") + 1 < len(captured_cmd) else ""
    expect(prompt_arg == primary_question, f"deferred live realization should pass the clean task prompt, not a protocol envelope: {captured_cmd}", failures)
    expect("Due-time execution context:" not in prompt_arg, f"deferred live realization command must not pollute current state with due protocol text: {captured_cmd}", failures)

    entry = me_anna_due_tasks.sync_message_due_task_from_action(workspace, action, intent, source_ref="deferred_live_turn_due_task_selftest")
    expect(me_anna_ctl.coerce_text(entry.get("taskClass")) == "deferred_live_turn_due_task", f"registry entry should preserve live task class: {entry}", failures)
    expect(me_anna_ctl.coerce_text(entry.get("executorKey")) == "main_ctl_deferred_turn", f"registry entry should preserve live executor: {entry}", failures)
    expect(me_anna_ctl.coerce_text(entry.get("answerSubjectText")) == primary_question, f"registry entry should preserve top-level answer subject: {entry}", failures)
    expect(me_anna_ctl.coerce_text(entry.get("taskPromptText")) == primary_question, f"registry entry should preserve clean task prompt: {entry}", failures)
    expect("due-time execution context" not in me_anna_ctl.coerce_text(entry.get("taskPromptText")).lower(), f"registry entry state must not preserve due-time protocol envelope: {entry}", failures)

    due_message = me_anna_ctl_core.create_operator_message(
        conn,
        workspace,
        {
            "queueId": "",
            "reflectionId": "",
            "sessionKey": "agent:main:telegram:direct:685428367",
            "mode": "operator_reciprocity",
            "originClass": "operator",
            "visibilityClass": "operator_visible",
            "originRef": "turn-deferred-live-turn-001",
        },
        "important",
        "ME-ANNA timed answer",
        "Hey -- just checking in as promised. How are you doing?",
        "The time-anchored request became due.",
        "Reply normally.",
        "telegram",
        "",
        "turn-deferred-live-turn-generated-001",
        [],
        context_json={
            "deferredTaskPacket": {
                "taskClass": "deferred_live_turn_due_task",
                "taskPromptMode": "fresh_main_ctl_due_turn",
            },
            "deferredTaskRealization": {
                "taskClass": "deferred_live_turn_due_task",
                "status": "realized_main_ctl_live_turn",
            },
            "sourceActionId": me_anna_ctl.coerce_text(action.get("actionId")),
        },
    )
    due_answer_preview = "This is the realized due Main/CTL answer, not the old generic check-in placeholder."
    queued_action = me_anna_outbound_actions.mark_action_queued(
        workspace,
        action_id=me_anna_ctl.coerce_text(action.get("actionId")),
        operator_message_id=me_anna_ctl.coerce_text(due_message.get("messageId")),
        delivery_queue_id="queue-deferred-live-turn-selftest",
        message_text=due_answer_preview,
        source_ref="deferred_live_turn_due_task_selftest",
    )
    queued_slot = next(
        (
            item
            for item in (queued_action.get("dispatchSchedule") if isinstance(queued_action.get("dispatchSchedule"), list) else [])
            if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("operatorMessageId")) == me_anna_ctl.coerce_text(due_message.get("messageId"))
        ),
        {},
    )
    expect(
        me_anna_ctl.coerce_text(queued_slot.get("messageText")) == due_answer_preview,
        f"queued deferred live-turn slot should store actual due answer preview, not generic placeholder: {queued_slot}",
        failures,
    )
    me_anna_ctl_core.write_json_file(
        workspace / me_anna_ctl_core.MAIN_LIFECYCLE_STATE_REL,
        {
            "available": True,
            "phase": "turn_active",
            "lastUpdatedAt": me_anna_ctl_core.now_iso(),
            "latestEvent": {
                "eventType": "main_turn_started",
                "createdAt": me_anna_ctl_core.now_iso(),
                "phase": "turn_active",
            },
        },
    )
    gate = me_anna_ctl_core.build_operator_message_delivery_autosweep_gate(conn, workspace)
    expect(bool(gate.get("shouldRun")), f"realized due live-turn message should bypass recent-main autosweep gate: {gate}", failures)
    expect(
        me_anna_ctl.coerce_text(due_message.get("messageId")) in (gate.get("eligibleMessageIds") if isinstance(gate.get("eligibleMessageIds"), list) else []),
        f"realized due live-turn message should be eligible for delivery: {gate}",
        failures,
    )
    expect(
        me_anna_ctl.coerce_text(due_message.get("messageId")) in (gate.get("urgentEligibleMessageIds") if isinstance(gate.get("urgentEligibleMessageIds"), list) else []),
        f"realized due live-turn message should be treated as urgent delivery protocol, not semantic urgency: {gate}",
        failures,
    )

    targeted_proposal, _targeted_bridge = me_anna_ctl_core.build_main_ctl_temporal_outbound_proposal(
        prompt,
        _shadow(primary_question),
        runtime={"timeState": {"wallTimeIso": anchor, "timezone": "Europe/Bucharest"}},
        message_timestamp=anchor,
        source_surface="telegram",
        session_key="agent:main:main",
        reply_target="685428367",
    )
    targeted_commit = me_anna_ctl_core.commit_codex_temporal_directive_proposal(
        conn,
        workspace,
        targeted_proposal,
        prompt=prompt,
        session_key="agent:main:main",
        turn_id="turn-deferred-live-turn-target-001",
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
        message_timestamp=anchor,
        source_surface="telegram",
    )
    targeted_action = targeted_commit.get("action") if isinstance(targeted_commit.get("action"), dict) else {}
    expect(
        me_anna_ctl.coerce_text(targeted_action.get("sessionKey")) == "agent:main:telegram:direct:685428367",
        f"deferred live task should preserve Telegram direct target instead of agent:main:main: {targeted_action}",
        failures,
    )

    stale_proposal = {**proposal, "windowStartAt": "2020-01-01T00:00:00Z", "windowEndAt": "2020-01-01T00:01:00Z"}
    stale_commit = me_anna_ctl_core.commit_codex_temporal_directive_proposal(
        conn,
        workspace,
        stale_proposal,
        prompt=prompt,
        session_key="agent:main:test",
        turn_id="turn-deferred-live-turn-stale-001",
        directives_state=me_anna_ctl.load_operator_directives_state(workspace),
        message_timestamp=anchor,
        source_surface="telegram",
    )
    expect(stale_commit.get("status") == "FAIL", f"stale window should fail closed: {stale_commit}", failures)
    expect(me_anna_ctl.coerce_text(stale_commit.get("reason")) == "temporal_window_elapsed_before_commit", f"stale reason should be explicit: {stale_commit}", failures)

    if failures:
        print("FAIL deferred_live_turn_due_task_selftest")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS deferred_live_turn_due_task_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
