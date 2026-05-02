#!/usr/bin/env python3
"""Codex structured temporal/directive harness regression selftest."""

from __future__ import annotations

import pathlib
import tempfile
from datetime import timedelta

import me_anna_ctl
from compaction_truth_selftest import (
    base_runtime,
    call_turn_start_thin,
    call_with_payload,
    install_fake_codex_temporal_directive_harness,
    store_runtime,
)


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def seed_runtime(now_iso: str, session_key: str) -> dict:
    runtime = base_runtime(now_iso, session_key)
    runtime["continuityRequiredFirst"] = False
    runtime["continuityFallbackUsed"] = False
    runtime["continuityState"]["requiredFirst"] = False
    runtime["continuityState"]["fallbackUsed"] = False
    runtime["continuitySessionKey"] = session_key
    runtime["continuitySessionScope"] = "preferred_session"
    runtime["messageReadiness"] = {"state": "inactive", "reason": "", "resolutionState": {}}
    runtime["wrapperFocus"] = {
        "wrapperText": "",
        "rootText": "Structured Codex harness should own future-action interpretation at turn start.",
        "blocker": "",
        "nextAction": "Keep structured proposal, critique, and controller-owned commit aligned.",
        "status": "watch_research",
        "concernClass": "structured_future_action_harness",
        "sourceAuthority": "controller_queue",
        "evidenceStatus": "runtime_inference",
    }
    runtime["activeRoot"] = {
        "rootText": "Structured Codex harness should own future-action interpretation at turn start.",
        "rootKind": "constitutional_root",
        "concernClass": "structured_future_action_harness",
        "sourceAuthority": "controller_queue",
        "active": True,
    }
    runtime["rootSynthesisState"] = {"rootOnly": False, "state": "queue_carried", "why": "Structured future-action harness selftest."}
    runtime["criticalBlockerMatrix"] = []
    runtime["selfModel"]["currentPriorities"] = ["Use structured Codex proposal/critique instead of old phrase-matcher authority."]
    return runtime


def route_result_for_prompt(prompt: str) -> dict:
    frame = me_anna_ctl.build_route_frame(
        {
            "primary_family": "world_runtime",
            "modifier_families": [],
            "requested_mode": "inspect",
            "change_target": "none",
            "confidence": 0.98,
            "invocation_class": "semantic_route",
            "reasoning": "structured harness selftest",
            "suppressed_triggers": [],
        }
    )
    return me_anna_ctl.normalize_route_turn_result(
        {
            "status": "PASS",
            "promptHash": me_anna_ctl.text_hash(prompt),
            "role": "main",
            "rolloutMode": "cutover",
            "routeFrame": frame,
            "turnMode": "interactive_execute",
            "contextSliceIds": list(frame.context_slices),
            "backvoiceRequirement": {"required": False, "reason": ""},
            "subsystems": ["main", "brain"],
        }
    )


def turn_start(workspace: pathlib.Path, session_key: str, prompt: str) -> dict:
    return call_turn_start_thin(
        {
            "prompt": prompt,
            "agentId": "main",
            "sessionKey": session_key,
            "routeDecision": route_result_for_prompt(prompt),
        },
        workspace=workspace,
    )


def custom_proposal_builder(parse_input: dict) -> dict:
    prompt = me_anna_ctl.ordinary_turn_consult_prompt_text(me_anna_ctl.coerce_text(parse_input.get("raw_utterance"))).lower()
    current_time_iso = me_anna_ctl.coerce_text(parse_input.get("current_time_iso")) or me_anna_ctl.now_iso()
    if "2 separate messages within 10 minutes" in prompt:
        return {
            "proposalClass": "temporal_outbound",
            "domainKey": "operator_contact",
            "intentKind": "timed_commitment",
            "triggerKind": "relative_window",
            "requestedDispatchCount": 2,
            "windowStartAt": current_time_iso,
            "windowEndAt": ((me_anna_ctl.parse_iso(current_time_iso) or me_anna_ctl.parse_iso(me_anna_ctl.now_iso())) + timedelta(minutes=10)).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            "recurrenceRule": "",
            "signalRule": "",
            "timezoneBasis": me_anna_ctl.coerce_text(parse_input.get("timezone")) or "Europe/Bucharest",
            "authorityClass": me_anna_ctl.coerce_text(parse_input.get("authority_class")),
            "executorKey": "operator_message_delivery",
            "approvalBoundary": "",
            "stopBoundary": "",
            "replyCountsAsDispatch": False,
            "ambiguityFlags": [],
            "operatorSummary": "Send two separate operator-facing messages within the next ten minutes.",
            "whyNow": "The operator issued an explicit bounded multi-send contact request.",
            "needsClarification": False,
            "clarificationQuestion": "",
            "canonicalRestatement": "Send two separate messages within the next ten minutes.",
            "directiveDomain": "none",
            "directiveSubjectKey": "",
            "directiveDurationKind": "none",
            "directiveExpiresAt": "",
            "approvalTitle": "",
            "sourceGapId": "",
            "confidence": 0.98,
        }
    if "reply in short paragraphs" in prompt:
        return {
            "proposalClass": "directive_candidate",
            "domainKey": "interaction_style",
            "intentKind": "standing_directive",
            "triggerKind": "none",
            "requestedDispatchCount": 0,
            "windowStartAt": "",
            "windowEndAt": "",
            "recurrenceRule": "",
            "signalRule": "",
            "timezoneBasis": me_anna_ctl.coerce_text(parse_input.get("timezone")) or "Europe/Bucharest",
            "authorityClass": me_anna_ctl.coerce_text(parse_input.get("authority_class")),
            "executorKey": "directive_state_write",
            "approvalBoundary": "",
            "stopBoundary": "",
            "replyCountsAsDispatch": True,
            "ambiguityFlags": [],
            "operatorSummary": "Reply in short paragraphs until revoked.",
            "whyNow": "The operator issued a standing reply-style directive.",
            "needsClarification": False,
            "clarificationQuestion": "",
            "canonicalRestatement": "Reply in short paragraphs until revoked.",
            "directiveDomain": "interaction_style",
            "directiveSubjectKey": "style:default_reply",
            "directiveDurationKind": "until_revoked",
            "directiveExpiresAt": "",
            "approvalTitle": "",
            "sourceGapId": "",
            "confidence": 0.97,
        }
    if "approval packet" in prompt:
        return {
            "proposalClass": "approval_request",
            "domainKey": "approval_request",
            "intentKind": "approval_request",
            "triggerKind": "state_condition",
            "requestedDispatchCount": 0,
            "windowStartAt": current_time_iso,
            "windowEndAt": "",
            "recurrenceRule": "",
            "signalRule": "",
            "timezoneBasis": me_anna_ctl.coerce_text(parse_input.get("timezone")) or "Europe/Bucharest",
            "authorityClass": me_anna_ctl.coerce_text(parse_input.get("authority_class")),
            "executorKey": "approval_review_queue",
            "approvalBoundary": "explicit_operator_approval_required",
            "stopBoundary": "Stop after drafting and queueing one bounded approval request.",
            "replyCountsAsDispatch": True,
            "ambiguityFlags": [],
            "operatorSummary": "Queue one bounded approval request for the proposed runtime widening only.",
            "whyNow": "The operator asked for a bounded approval packet rather than immediate execution.",
            "needsClarification": False,
            "clarificationQuestion": "",
            "canonicalRestatement": "",
            "directiveDomain": "none",
            "directiveSubjectKey": "",
            "directiveDurationKind": "none",
            "directiveExpiresAt": "",
            "approvalTitle": "Approval packet for bounded runtime widening",
            "sourceGapId": "approval-gap-selftest",
            "confidence": 0.96,
        }
    if "ambiguous boundary" in prompt:
        return {
            "proposalClass": "temporal_outbound",
            "domainKey": "operator_contact",
            "intentKind": "timed_commitment",
            "triggerKind": "relative_window",
            "requestedDispatchCount": 1,
            "windowStartAt": current_time_iso,
            "windowEndAt": current_time_iso,
            "recurrenceRule": "",
            "signalRule": "",
            "timezoneBasis": me_anna_ctl.coerce_text(parse_input.get("timezone")) or "Europe/Bucharest",
            "authorityClass": me_anna_ctl.coerce_text(parse_input.get("authority_class")),
            "executorKey": "operator_message_delivery",
            "approvalBoundary": "",
            "stopBoundary": "",
            "replyCountsAsDispatch": True,
            "ambiguityFlags": ["boundary_ambiguous"],
            "operatorSummary": "Possible future outbound request exists but the boundary is ambiguous.",
            "whyNow": "The prompt hints at future contact but does not specify a safe commit boundary.",
            "needsClarification": True,
            "clarificationQuestion": "State the exact timing boundary for the future message in one sentence.",
            "canonicalRestatement": "Unclear future outbound request.",
            "directiveDomain": "none",
            "directiveSubjectKey": "",
            "directiveDurationKind": "none",
            "directiveExpiresAt": "",
            "approvalTitle": "",
            "sourceGapId": "",
            "confidence": 0.41,
        }
    return {
        "proposalClass": "none",
        "domainKey": "none",
        "intentKind": "none",
        "triggerKind": "none",
        "requestedDispatchCount": 0,
        "windowStartAt": "",
        "windowEndAt": "",
        "recurrenceRule": "",
        "signalRule": "",
        "timezoneBasis": me_anna_ctl.coerce_text(parse_input.get("timezone")) or "Europe/Bucharest",
        "authorityClass": me_anna_ctl.coerce_text(parse_input.get("authority_class")),
        "executorKey": "none",
        "approvalBoundary": "",
        "stopBoundary": "",
        "replyCountsAsDispatch": True,
        "ambiguityFlags": [],
        "operatorSummary": "No structured future action is needed.",
        "whyNow": "The prompt does not require future-action commit.",
        "needsClarification": False,
        "clarificationQuestion": "",
        "canonicalRestatement": "",
        "directiveDomain": "none",
        "directiveSubjectKey": "",
        "directiveDurationKind": "none",
        "directiveExpiresAt": "",
        "approvalTitle": "",
        "sourceGapId": "",
        "confidence": 0.95,
    }


def custom_critique_builder(critique_input: dict, proposal: dict) -> dict:
    prompt = me_anna_ctl.ordinary_turn_consult_prompt_text(me_anna_ctl.coerce_text(critique_input.get("raw_utterance"))).lower()
    if "ambiguous boundary" in prompt:
        return {
            "decision": "clarify",
            "blockCommit": True,
            "mismatchFields": ["windowEndAt"],
            "riskFlags": ["boundary_ambiguous"],
            "narrowerReading": "Clarify the exact timing boundary before committing any future message.",
            "clarifyInstead": True,
            "why": "The boundary is too ambiguous for a safe commit.",
            "confidence": 0.97,
        }
    return {
        "decision": "accept",
        "blockCommit": False,
        "mismatchFields": [],
        "riskFlags": [],
        "narrowerReading": "",
        "clarifyInstead": False,
        "why": "The structured proposal is bounded and acceptable.",
        "confidence": 0.96,
    }


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    session_key = "agent:main:telegram:direct:codex-structured-harness-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="codex-structured-harness-"))
    conn = me_anna_ctl.connect_db(workspace)
    store_runtime(conn, seed_runtime(now_iso, session_key))

    def parse_input(prompt: str, turn_id: str) -> dict:
        return {
            "raw_utterance": prompt,
            "current_time_iso": now_iso,
            "timezone": "Europe/Bucharest",
            "authority_class": "safe_prepare",
            "session_key": session_key,
            "turn_id": turn_id,
        }

    def commit(prompt: str, proposal: dict, turn_id: str) -> dict:
        return me_anna_ctl.commit_codex_temporal_directive_proposal(
            conn,
            workspace,
            proposal,
            prompt=prompt,
            session_key=session_key,
            turn_id=turn_id,
            directives_state=me_anna_ctl.load_operator_directives_state(workspace),
            message_timestamp=now_iso,
            source_surface="codex_temporal_directive_harness_selftest",
        )

    try:
        temporal_prompt = "send 2 separate messages within 10 minutes from this one"
        temporal_turn_id = "selftest-temporal-" + me_anna_ctl.text_hash(temporal_prompt)[:12]
        temporal_proposal = custom_proposal_builder(parse_input(temporal_prompt, temporal_turn_id))
        temporal_critique = custom_critique_builder(parse_input(temporal_prompt, temporal_turn_id), temporal_proposal)
        temporal_commit = commit(temporal_prompt, temporal_proposal, temporal_turn_id)
        temporal_action = temporal_commit.get("action") if isinstance(temporal_commit.get("action"), dict) else {}
        expect(me_anna_ctl.coerce_text(temporal_proposal.get("proposalClass")) == "temporal_outbound", "temporal prompt should produce temporal_outbound proposal", failures)
        expect(max(0, int(temporal_proposal.get("requestedDispatchCount") or 0)) == 2, "numeric multi-send wording should stay at dispatch count 2", failures)
        expect(not bool(temporal_critique.get("blockCommit")), "bounded temporal proposal should pass critique", failures)
        expect(me_anna_ctl.coerce_text(temporal_commit.get("status")) == "PASS", "temporal commit should pass controller-owned commit path", failures)
        expect(me_anna_ctl.coerce_text(temporal_commit.get("reason")) == "structured_temporal_proposal_committed", "temporal commit should use structured_temporal_proposal_committed reason", failures)
        expect(max(0, int(temporal_action.get("desiredDispatchCount") or 0)) == 2, "committed outbound action should preserve dispatch count 2", failures)

        directive_prompt = "From now on, reply in short paragraphs."
        directive_turn_id = "selftest-directive-" + me_anna_ctl.text_hash(directive_prompt)[:12]
        directive_proposal = custom_proposal_builder(parse_input(directive_prompt, directive_turn_id))
        directive_critique = custom_critique_builder(parse_input(directive_prompt, directive_turn_id), directive_proposal)
        directive_commit = commit(directive_prompt, directive_proposal, directive_turn_id)
        pending_directive = directive_commit.get("candidate") if isinstance(directive_commit.get("candidate"), dict) else {}
        expect(me_anna_ctl.coerce_text(directive_proposal.get("proposalClass")) == "directive_candidate", "directive prompt should produce directive_candidate proposal", failures)
        expect(not bool(directive_critique.get("blockCommit")), "directive proposal should pass critique", failures)
        expect(me_anna_ctl.coerce_text(directive_commit.get("reason")) == "operator_directive_drafted", "directive commit should use operator_directive_drafted reason", failures)
        expect(me_anna_ctl.coerce_text(pending_directive.get("status")) == "pending_confirmation", "directive commit should create a pending_confirmation directive", failures)
        expect(me_anna_ctl.coerce_text(pending_directive.get("domain")) == "interaction_style", "reply-style directive should map to interaction_style", failures)

        approval_prompt = "Create one approval packet for bounded runtime widening only."
        approval_turn_id = "selftest-approval-" + me_anna_ctl.text_hash(approval_prompt)[:12]
        approval_proposal = custom_proposal_builder(parse_input(approval_prompt, approval_turn_id))
        approval_critique = custom_critique_builder(parse_input(approval_prompt, approval_turn_id), approval_proposal)
        approval_commit = commit(approval_prompt, approval_proposal, approval_turn_id)
        expect(me_anna_ctl.coerce_text(approval_proposal.get("proposalClass")) == "approval_request", "approval prompt should produce approval_request proposal", failures)
        expect(not bool(approval_critique.get("blockCommit")), "approval proposal should pass critique", failures)
        expect(me_anna_ctl.coerce_text(approval_commit.get("reason")) == "approval_request_queued", "approval proposal should queue through the controller-owned approval path", failures)
        expect(bool(me_anna_ctl.coerce_text(approval_commit.get("proposalKey"))), "approval commit should return a proposalKey", failures)

        blocked_prompt = "ambiguous boundary: maybe send something later"
        blocked_turn_id = "selftest-blocked-" + me_anna_ctl.text_hash(blocked_prompt)[:12]
        blocked_proposal = custom_proposal_builder(parse_input(blocked_prompt, blocked_turn_id))
        blocked_critique = custom_critique_builder(parse_input(blocked_prompt, blocked_turn_id), blocked_proposal)
        expect(me_anna_ctl.coerce_text(blocked_proposal.get("proposalClass")) == "temporal_outbound", "ambiguous prompt still produces a temporal proposal candidate", failures)
        expect(bool(blocked_critique.get("blockCommit")), "blocked critique should block commit", failures)
        expect(bool(blocked_critique.get("clarifyInstead")), "blocked critique should request clarification instead of committing", failures)
        expect("boundary_ambiguous" in me_anna_ctl.coerce_string_list(blocked_critique.get("riskFlags")), "blocked critique should preserve ambiguity risk flag", failures)

    finally:
        conn.close()

    if failures:
        raise SystemExit("FAIL codex_temporal_directive_harness_selftest\n- " + "\n- ".join(failures))
    print("PASS codex_temporal_directive_harness_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
