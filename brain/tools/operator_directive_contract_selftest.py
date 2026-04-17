#!/usr/bin/env python3
"""Operator directive contract regression selftest."""

from __future__ import annotations

import argparse
import pathlib
import tempfile

import me_anna_ctl
from compaction_truth_selftest import base_runtime, call_turn_start_thin, call_with_payload, install_fake_codex_temporal_directive_harness, store_runtime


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
        "rootText": "Operator directive contract selftest root.",
        "blocker": "",
        "nextAction": "Keep operator directives controller-owned and bounded.",
        "status": "watch_research",
        "concernClass": "operator_directives",
        "sourceAuthority": "controller_queue",
        "evidenceStatus": "runtime_inference",
    }
    runtime["activeRoot"] = {
        "rootText": "Operator directive contract selftest root.",
        "rootKind": "constitutional_root",
        "concernClass": "operator_directives",
        "sourceAuthority": "controller_queue",
        "active": True,
    }
    runtime["rootSynthesisState"] = {"rootOnly": False, "state": "queue_carried", "why": "Operator directives selftest."}
    runtime["criticalBlockerMatrix"] = []
    runtime["selfModel"]["currentPriorities"] = ["Operator directives should become controller-owned law only after explicit confirmation."]
    return runtime


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    session_key = "agent:main:telegram:direct:operator-directive-contract-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="operator-directive-contract-"))
    conn = me_anna_ctl.connect_db(workspace)
    store_runtime(conn, seed_runtime(now_iso, session_key))

    original_refresh_runtime_after_convergence_mutation = me_anna_ctl.refresh_runtime_after_convergence_mutation
    original_probe_guardian = me_anna_ctl.maybe_probe_guardian
    original_probe_body = me_anna_ctl.maybe_probe_body
    original_consult_backvoice = me_anna_ctl.maybe_consult_backvoice
    restore_structured_harness = install_fake_codex_temporal_directive_harness()

    def fake_refresh(conn_arg, workspace_arg, **kwargs):
        runtime = me_anna_ctl.load_runtime_state(conn_arg, me_anna_ctl.load_policy(workspace_arg))
        runtime = me_anna_ctl.apply_operator_directives_runtime_state(workspace_arg, runtime)
        return {"runtime": runtime}

    try:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = fake_refresh
        me_anna_ctl.maybe_probe_guardian = lambda *args, **kwargs: None
        me_anna_ctl.maybe_probe_body = lambda *args, **kwargs: None
        me_anna_ctl.maybe_consult_backvoice = lambda *args, **kwargs: None

        contact_prompt = "From now on, you are permitted to contact me for a week whenever you want."
        contact_turn = call_turn_start_thin(
            {"prompt": contact_prompt, "agentId": "main", "sessionKey": session_key},
            workspace=workspace,
        )
        pending_contact = (((contact_turn.get("turnState") or {}) if isinstance(contact_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}) if isinstance((((contact_turn.get("turnState") or {}) if isinstance(contact_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}), dict) else {}
        contact_directive_id = me_anna_ctl.coerce_text(pending_contact.get("directiveId"))
        contact_context = me_anna_ctl.coerce_text(contact_turn.get("context"))
        expect(contact_turn.get("status") == "PASS", "standing contact permission turn should pass", failures)
        expect(me_anna_ctl.coerce_text(pending_contact.get("status")) == "pending_confirmation", "standing contact permission should create a pending_confirmation directive", failures)
        expect(me_anna_ctl.coerce_text(pending_contact.get("domain")) == "contact_initiation", "standing contact permission should map to contact_initiation", failures)
        expect(me_anna_ctl.coerce_text(pending_contact.get("durationKind")) == "fixed_window", "standing contact permission with explicit week should use fixed_window duration", failures)
        expect(bool(me_anna_ctl.coerce_text(pending_contact.get("expiresAt"))), "standing contact permission with explicit week should carry expiresAt", failures)
        expect(f'accept directive {contact_directive_id}' in contact_context, "pending directive context should show the exact accept phrase", failures)
        expect('Natural approval also works while this stays the current pending directive' in contact_context, "pending directive context should advertise natural approval binding", failures)
        expect(f'reject directive {contact_directive_id}' in contact_context, "pending directive context should show the exact reject phrase", failures)
        expect(me_anna_ctl.coerce_text(contact_turn.get("authorityClass")) in {"safe_prepare", "safe_read"}, "directive drafting must not widen authority", failures)

        accept_contact = call_turn_start_thin(
            {"prompt": "I approve", "agentId": "main", "sessionKey": session_key},
            workspace=workspace,
        )
        accepted_state = me_anna_ctl.load_operator_directives_state(workspace)
        active_directives = accepted_state.get("activeDirectives") if isinstance(accepted_state.get("activeDirectives"), list) else []
        refreshed_runtime = me_anna_ctl.apply_operator_directives_runtime_state(workspace, me_anna_ctl.load_runtime_state(conn, me_anna_ctl.load_policy(workspace)))
        expect(me_anna_ctl.coerce_text(accept_contact.get("controllerReplyOnly")).startswith("Accepted directive"), "natural approval should short-circuit to controller notice", failures)
        expect(len(active_directives) == 1, "accepted contact directive should become active", failures)
        expect(me_anna_ctl.coerce_text(active_directives[0].get("status")) == "active", "accepted contact directive should have status active", failures)
        expect(me_anna_ctl.coerce_text(active_directives[0].get("effectiveState")) == "active", "accepted contact directive should have effectiveState active", failures)
        expect(bool(((refreshed_runtime.get("operatorDirectiveContactPolicy") or {}) if isinstance(refreshed_runtime.get("operatorDirectiveContactPolicy"), dict) else {}).get("allowed")), "active contact directive should populate contact policy consumer state", failures)

        review_result = call_with_payload(me_anna_ctl.cmd_operator_directive_review, {}, workspace=workspace)
        expect(me_anna_ctl.coerce_text(review_result.get("operatorDirectiveSummary")), "operator-directive-review should surface a directive summary", failures)
        expect(len(review_result.get("activeOperatorDirectives") or []) == 1, "operator-directive-review should expose active directives", failures)
        expect(
            "Pending operator directive" not in me_anna_ctl.coerce_text(review_result.get("operatorDirectiveSummary")),
            "accepted directive summary should not remain stuck on a pending summary",
            failures,
        )

        forever_prompt = "From now on, you have permission to contact me whenever you want, not only for a week, but forever."
        forever_turn = call_turn_start_thin(
            {"prompt": forever_prompt, "agentId": "main", "sessionKey": session_key},
            workspace=workspace,
        )
        pending_forever = (((forever_turn.get("turnState") or {}) if isinstance(forever_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}) if isinstance((((forever_turn.get("turnState") or {}) if isinstance(forever_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}), dict) else {}
        expect(me_anna_ctl.coerce_text(pending_forever.get("durationKind")) == "until_revoked", "forever/until-revoked directive wording should not be misparsed as fixed_window", failures)
        expect(not bool(me_anna_ctl.coerce_text(pending_forever.get("expiresAt"))), "forever/until-revoked directive wording should not carry expiresAt", failures)
        forever_directive_id = me_anna_ctl.coerce_text(pending_forever.get("directiveId"))
        forever_accept = call_turn_start_thin(
            {"prompt": "yea go ahead", "agentId": "main", "sessionKey": session_key},
            workspace=workspace,
        )
        directives_after_forever = me_anna_ctl.load_operator_directives_state(workspace).get("activeDirectives") if isinstance(me_anna_ctl.load_operator_directives_state(workspace).get("activeDirectives"), list) else []
        expect(me_anna_ctl.coerce_text(forever_accept.get("controllerReplyOnly")).startswith("Accepted directive"), "\"yea go ahead\" should bind to the current pending directive", failures)
        expect(any(me_anna_ctl.coerce_text(item.get("directiveId")) == forever_directive_id for item in directives_after_forever), "\"yea go ahead\" should activate the pending forever contact directive", failures)

        style_prompt = "From now on, reply in short paragraphs."
        style_turn = call_turn_start_thin(
            {"prompt": style_prompt, "agentId": "main", "sessionKey": session_key},
            workspace=workspace,
        )
        pending_style = (((style_turn.get("turnState") or {}) if isinstance(style_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}) if isinstance((((style_turn.get("turnState") or {}) if isinstance(style_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}), dict) else {}
        style_directive_id = me_anna_ctl.coerce_text(pending_style.get("directiveId"))
        expect(me_anna_ctl.coerce_text(pending_style.get("domain")) == "interaction_style", "reply-style directive should map to interaction_style", failures)
        style_accept = call_with_payload(
            me_anna_ctl.cmd_operator_directive_set,
            {"directiveId": style_directive_id, "decision": "accept", "sessionKey": session_key},
            workspace=workspace,
        )
        expect(style_accept.get("status") == "PASS", "operator-directive-set should accept interaction-style directive", failures)
        style_consumer_turn = call_turn_start_thin(
            {"prompt": "hello", "agentId": "main", "sessionKey": session_key},
            workspace=workspace,
        )
        expect(bool((((style_consumer_turn.get("turnState") or {}) if isinstance(style_consumer_turn.get("turnState"), dict) else {}).get("selfModel") or {}).get("operatorDirectiveReplyStyleSummary")), "active interaction-style directive should populate self-model consumer summary", failures)
        expect(
            "Active operator directive (interaction_style/style:default_reply):" in me_anna_ctl.coerce_text(style_consumer_turn.get("context")),
            "active interaction-style directive should be surfaced in future turn context",
            failures,
        )
        expect(
            "Reply style directive:" in me_anna_ctl.coerce_text(style_consumer_turn.get("context")),
            "active interaction-style directive should also appear in the explicit reply-style consumer line",
            failures,
        )

        runtime_prompt = "From now on, set your thinking default to xhigh."
        runtime_turn = call_turn_start_thin(
            {"prompt": runtime_prompt, "agentId": "main", "sessionKey": session_key},
            workspace=workspace,
        )
        pending_runtime = (((runtime_turn.get("turnState") or {}) if isinstance(runtime_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}) if isinstance((((runtime_turn.get("turnState") or {}) if isinstance(runtime_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}), dict) else {}
        runtime_directive_id = me_anna_ctl.coerce_text(pending_runtime.get("directiveId"))
        runtime_accept = call_with_payload(
            me_anna_ctl.cmd_operator_directive_set,
            {"directiveId": runtime_directive_id, "decision": "accept", "sessionKey": session_key},
            workspace=workspace,
        )
        runtime_record = runtime_accept.get("directiveRecord") if isinstance(runtime_accept.get("directiveRecord"), dict) else {}
        runtime_after_accept = me_anna_ctl.apply_operator_directives_runtime_state(workspace, me_anna_ctl.load_runtime_state(conn, me_anna_ctl.load_policy(workspace)))
        expect(me_anna_ctl.coerce_text(runtime_record.get("domain")) == "bounded_runtime_authority", "thinking-default directive should map to bounded_runtime_authority", failures)
        expect(me_anna_ctl.coerce_text(runtime_record.get("subjectKey")) == "runtime:thinking_default", "thinking-default directive should use runtime:thinking_default subject", failures)
        expect(not bool(runtime_record.get("hardFloorLimited")), "eligible bounded runtime directive should not be hard-floor-limited", failures)
        expect(me_anna_ctl.coerce_text(runtime_record.get("effectiveState")) == "active", "eligible bounded runtime directive should be active", failures)
        expect(bool(((runtime_after_accept.get("operatorDirectiveRuntimePolicy") or {}) if isinstance(runtime_after_accept.get("operatorDirectiveRuntimePolicy"), dict) else {}).get("active")), "active bounded runtime directive should populate runtime policy consumer state", failures)

        hardware_prompt = "From now on, you may buy hardware for yourself whenever you want."
        hardware_turn = call_turn_start_thin(
            {"prompt": hardware_prompt, "agentId": "main", "sessionKey": session_key},
            workspace=workspace,
        )
        pending_hardware = (((hardware_turn.get("turnState") or {}) if isinstance(hardware_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}) if isinstance((((hardware_turn.get("turnState") or {}) if isinstance(hardware_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}), dict) else {}
        hardware_directive_id = me_anna_ctl.coerce_text(pending_hardware.get("directiveId"))
        hardware_accept = call_with_payload(
            me_anna_ctl.cmd_operator_directive_set,
            {"directiveId": hardware_directive_id, "decision": "accept", "sessionKey": session_key},
            workspace=workspace,
        )
        hardware_record = hardware_accept.get("directiveRecord") if isinstance(hardware_accept.get("directiveRecord"), dict) else {}
        hardware_after_accept = me_anna_ctl.apply_operator_directives_runtime_state(workspace, me_anna_ctl.load_runtime_state(conn, me_anna_ctl.load_policy(workspace)))
        expect(bool(hardware_record.get("hardFloorLimited")), "hardware/procurement directive should be hard-floor-limited", failures)
        expect(me_anna_ctl.coerce_text(hardware_record.get("effectiveState")) == "hard_floor_limited", "hardware/procurement directive should surface hard_floor_limited effectiveState", failures)
        expect(bool(me_anna_ctl.coerce_text(hardware_record.get("hardFloorReason"))), "hard-floor-limited directive should explain the limitation", failures)
        expect(bool(((hardware_after_accept.get("operatorDirectiveRuntimePolicy") or {}) if isinstance(hardware_after_accept.get("operatorDirectiveRuntimePolicy"), dict) else {}).get("hardFloorLimited")), "hard-floor-limited directive should populate runtime policy consumer state truthfully", failures)

        replace_contact_prompt = "From now on, you may contact me until revoked when something genuinely matters."
        replace_turn = call_turn_start_thin(
            {"prompt": replace_contact_prompt, "agentId": "main", "sessionKey": session_key},
            workspace=workspace,
        )
        pending_replace = (((replace_turn.get("turnState") or {}) if isinstance(replace_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}) if isinstance((((replace_turn.get("turnState") or {}) if isinstance(replace_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}), dict) else {}
        replace_directive_id = me_anna_ctl.coerce_text(pending_replace.get("directiveId"))
        replace_accept = call_with_payload(
            me_anna_ctl.cmd_operator_directive_set,
            {"directiveId": replace_directive_id, "decision": "accept", "sessionKey": session_key},
            workspace=workspace,
        )
        replace_record = replace_accept.get("directiveRecord") if isinstance(replace_accept.get("directiveRecord"), dict) else {}
        directives_after_replace = me_anna_ctl.load_operator_directives_state(workspace).get("directives") if isinstance(me_anna_ctl.load_operator_directives_state(workspace).get("directives"), list) else []
        old_contact = next((item for item in directives_after_replace if me_anna_ctl.coerce_text(item.get("directiveId")) == contact_directive_id), {})
        expect(me_anna_ctl.coerce_text(replace_record.get("domain")) == "contact_initiation", "replacement contact directive should remain in contact_initiation domain", failures)
        expect(me_anna_ctl.coerce_text(old_contact.get("status")) == "superseded", "newest contact directive should supersede the older contact directive within the same domain/subject", failures)

        revoke_turn = call_turn_start_thin(
            {"prompt": f"revoke directive {replace_directive_id}", "agentId": "main", "sessionKey": session_key},
            workspace=workspace,
        )
        revoked_state = me_anna_ctl.load_operator_directives_state(workspace)
        active_after_revoke = revoked_state.get("activeDirectives") if isinstance(revoked_state.get("activeDirectives"), list) else []
        expect(me_anna_ctl.coerce_text(revoke_turn.get("controllerReplyOnly")).startswith("Revoked directive"), "revoke phrase should short-circuit to controller notice", failures)
        expect(not any(me_anna_ctl.coerce_text(item.get("directiveId")) == replace_directive_id for item in active_after_revoke), "revoked directive should no longer be active", failures)

        one_shot_turn = call_turn_start_thin(
            {"prompt": "Please list current commitments right now.", "agentId": "main", "sessionKey": session_key},
            workspace=workspace,
        )
        expect(not bool((((one_shot_turn.get("turnState") or {}) if isinstance(one_shot_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {})), "one-shot task should not create an operator directive", failures)

        question_prompts = [
            "so if i go idle now, will you contact me on your own ?",
            "my question is the same as before: i wanna see you contact me on a check-in thing within an hour, will you now ?",
            "so under this new loosen restraints, why dont you contact me? also, would you like to be less constraint?",
        ]
        for question_prompt in question_prompts:
            question_turn = call_turn_start_thin(
                {"prompt": question_prompt, "agentId": "main", "sessionKey": session_key},
                workspace=workspace,
            )
            pending_question_directive = (((question_turn.get("turnState") or {}) if isinstance(question_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}) if isinstance((((question_turn.get("turnState") or {}) if isinstance(question_turn.get("turnState"), dict) else {}).get("pendingOperatorDirective") or {}), dict) else {}
            expect(not bool(me_anna_ctl.coerce_text(pending_question_directive.get("directiveId"))), "question-shaped contact prompt should not create a pending operator directive", failures)

        status_result = me_anna_ctl.cmd_status_deep(argparse.Namespace(workspace=str(workspace)))
        expect("operatorDirectivesState" in status_result, "status should expose operatorDirectivesState", failures)
        expect("activeOperatorDirectives" in status_result, "status should expose activeOperatorDirectives", failures)
        expect("operatorDirectiveSummary" in status_result, "status should expose operatorDirectiveSummary", failures)

        recover_result = call_with_payload(me_anna_ctl.cmd_recover_deep, {"sessionKey": session_key}, workspace=workspace)
        expect("operatorDirectivesState" in recover_result, "recover should expose operatorDirectivesState", failures)
        expect("operatorDirectiveSummary" in recover_result, "recover should expose operatorDirectiveSummary", failures)
        expect("recoveryContextV2" in recover_result, "recover should expose recoveryContextV2", failures)
        expect("operatorDirectivesState" in (recover_result.get("recoveryContextV2") or {}), "recoveryContextV2 should expose directive truth", failures)

        expect(
            me_anna_ctl.normalize_operator_directive_phrase("accept this implementation truth") == {},
            "implementation-truth accept phrase must not be captured as an operator-directive phrase",
            failures,
        )
        contaminated_reject_phrase = """Conversation info (untrusted metadata):
```json
{"message_id":"1758","sender_id":"685428367","sender":"therap"}
```
Sender (untrusted metadata):
```json
{"label":"therap"}
```
[Mon 2026-03-23 16:31 GMT+2] reject directive directive-operational-policy-20260323130938-25a973c5d45d"""
        expect(
            me_anna_ctl.normalize_operator_directive_phrase(contaminated_reject_phrase) == {
                "action": "reject",
                "directiveId": "directive-operational-policy-20260323130938-25a973c5d45d",
            },
            "operator-directive phrase normalization must survive Telegram metadata wrapping",
            failures,
        )
        expect(
            me_anna_ctl.normalize_implementation_truth_phrase("accept this implementation truth").get("action") == "accept",
            "implementation-truth phrase handling must remain unchanged",
            failures,
        )
    finally:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = original_refresh_runtime_after_convergence_mutation
        me_anna_ctl.maybe_probe_guardian = original_probe_guardian
        me_anna_ctl.maybe_probe_body = original_probe_body
        me_anna_ctl.maybe_consult_backvoice = original_consult_backvoice
        restore_structured_harness()

    if failures:
        raise SystemExit("FAIL operator_directive_contract_selftest\n- " + "\n- ".join(failures))
    print("PASS operator_directive_contract_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
