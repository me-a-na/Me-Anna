#!/usr/bin/env python3
"""Regression test for timed-outbound fastpath preempting TU fail-closed."""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import tempfile
from typing import Any

import me_anna_ctl_core
import me_anna_procedural_schema_registry


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def call_with_payload(func, payload: dict[str, Any], *, workspace: pathlib.Path) -> dict[str, Any]:
    original = me_anna_ctl_core.parse_json_stdin
    me_anna_ctl_core.parse_json_stdin = lambda: dict(payload)
    try:
        return func(argparse.Namespace(workspace=str(workspace)))
    finally:
        me_anna_ctl_core.parse_json_stdin = original


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="timed-outbound-failclosed-"))
    original_direct_turn = me_anna_ctl_core.resolve_direct_turn_semantic_interpretation
    original_turn_understanding = me_anna_ctl_core.resolve_turn_understanding_contract_draft
    original_fail_closed = me_anna_ctl_core.turn_understanding_fail_closed_decision
    original_resolve_committed = me_anna_ctl_core.resolve_committed_turn_understanding_contract
    original_build_rollout_meta = me_anna_ctl_core.build_turn_understanding_rollout_meta
    original_controller_truth_self_fastpath_parse = me_anna_ctl_core.build_controller_truth_self_fastpath_consult_parse
    original_run_shadow_turn = me_anna_ctl_core.me_anna_main_ctl_semantic_engine.run_shadow_turn
    try:
        structured_due_task_prompt = "Tell me how you feel."

        def structured_temporal_shadow(*args, **kwargs):
            prompt_text = str(kwargs.get("prompt") or "")
            return {
                "available": True,
                "semanticOwner": "main_ctl",
                "mode": "shadow",
                "validation": {"status": "PASS"},
                "summary": "planner=pass / synth=pass / validation=pass",
                "mainCtlDecision": {
                    "semanticOwner": "main_ctl",
                    "semanticFamily": "ordinary_execute",
                    "primaryQuestion": prompt_text,
                    "requiredSurfaces": ["temporal_state"],
                    "requiredFactsForAnswer": ["temporal_state:utterance_anchor"],
                    "candidateVisibleAnswer": "This should be committed by the controller timed-action path.",
                    "controllerActionRequests": [
                        {
                            "actionClass": "temporal_outbound",
                            "executorKey": "main_ctl_deferred_turn",
                            "temporalAnchorFactId": "temporal_state:utterance_anchor",
                            "operatorSummary": prompt_text,
                            "deferredTaskPrompt": structured_due_task_prompt,
                            "deferredTaskPromptMode": "fresh_main_ctl_due_turn",
                            "externalReferencePolicy": "open_external_reference_surface_when_needed",
                            "needsCommit": True,
                        }
                    ],
                },
                "turnOrientationFrame": {
                    "orientationClass": "ordinary_execute",
                    "selectedTruthSurfaces": ["temporal_state"],
                },
            }

        me_anna_ctl_core.me_anna_main_ctl_semantic_engine.run_shadow_turn = structured_temporal_shadow
        me_anna_procedural_schema_registry.refresh_registry_state(
            workspace,
            action_kinds=["timed_commitment"],
            due_task_classes=["deferred_live_turn_due_task", "directive_state_write_due_task"],
            consult_registry={"topLevelClasses": []},
        )
        directive = {
            "directiveId": "selftest-contact-permission",
            "status": "active",
            "domain": "contact_initiation",
            "subjectKey": "operator",
            "canonicalRestatement": "Selftest contact initiation permission is active.",
        }
        directives_path = workspace / me_anna_ctl_core.OPERATOR_DIRECTIVES_STATE_REL
        directives_path.parent.mkdir(parents=True, exist_ok=True)
        directives_path.write_text(
            json.dumps(
                {
                    "kind": "me_anna_operator_directives_state_v1",
                    "available": True,
                    "directives": [directive],
                    "activeDirectives": [directive],
                    "summary": "Selftest contact initiation permission is active.",
                },
                ensure_ascii=True,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        me_anna_ctl_core.resolve_direct_turn_semantic_interpretation = lambda *args, **kwargs: {}
        me_anna_ctl_core.resolve_turn_understanding_contract_draft = (
            lambda *args, **kwargs: (
                me_anna_ctl_core.default_turn_understanding_precontract(),
                {
                    "available": True,
                    "judgeAttempted": True,
                    "judgeSucceeded": True,
                    "fallbackUsed": False,
                    "reason": "selftest_stub",
                },
            )
        )
        me_anna_ctl_core.turn_understanding_fail_closed_decision = lambda *args, **kwargs: {
            "failClosed": True,
            "requiredEvidenceUnresolved": True,
            "transportFailed": False,
            "contractInvalid": False,
            "reason": "selftest_required_evidence_unresolved",
        }

        truncated_due_artifact = (
            "Decision continuity is stable around 'Due-time execution context: The time anchor for this stored "
            "operator request is already satisfied. Do not schedule, s...'"
        )
        expect(
            me_anna_ctl_core.text_is_deferred_due_protocol_envelope_artifact(truncated_due_artifact),
            "due protocol artifact guard should catch truncated protocol residue in current-state summaries",
            failures,
        )
        expect(
            me_anna_ctl_core.authority_text_is_non_authoritative_residue(truncated_due_artifact),
            "due protocol residue should be non-authoritative even when embedded in a generated summary",
            failures,
        )
        expect(
            me_anna_ctl_core.commitment_is_transient_authority_residue(
                {
                    "status": "open",
                    "title": truncated_due_artifact,
                    "detail": "reply with bounded status",
                    "nextAction": "reply with bounded status",
                    "originKind": "turn_end",
                    "ownerRole": "main",
                }
            ),
            "open commitments based on leaked due protocol envelopes should be treated as transient residue",
            failures,
        )
        expect(
            me_anna_ctl_core.self_model_signal_text(truncated_due_artifact) == "",
            "self model signal filtering should drop due protocol envelope residue",
            failures,
        )
        one_minute_text_spec = me_anna_ctl_core.me_anna_outbound_actions.request_spec_from_prompt(
            "Text me 1 minute after receiving this message, telling me whatever you want to tell me freely.",
            reference_time_iso="2026-05-05T15:07:19Z",
            assume_outbound_contact=False,
        )
        expect(
            bool(one_minute_text_spec.get("requestsOutboundContact")),
            f"text me should be treated as outbound-contact protocol wording: {one_minute_text_spec}",
            failures,
        )
        expect(
            bool(one_minute_text_spec.get("exactDelay")) and int(one_minute_text_spec.get("delayMinutes") or 0) == 1,
            f"one minute after receiving this message should parse as a one-minute receipt-relative delay: {one_minute_text_spec}",
            failures,
        )

        prompt = "Ok. Message me in 2 minutes and Tell me how do you feel"
        result = call_with_payload(
            me_anna_ctl_core.cmd_turn_start,
            {
                "prompt": prompt,
                "sessionKey": "agent:main:telegram:direct:timed-outbound-failclosed-selftest",
                "sourceSurface": "telegram",
                "sourceMessageId": "timed-outbound-failclosed-selftest-001",
            },
            workspace=workspace,
        )
        action_state_path = workspace / "brain" / "_state" / "lifecycle" / "outbound-action-state.json"
        action_state = json.loads(action_state_path.read_text(encoding="utf-8")) if action_state_path.exists() else {}
        action_id = str(result.get("outboundActionId") or "")
        action = next(
            (
                item
                for item in (action_state.get("actions") if isinstance(action_state.get("actions"), list) else [])
                if isinstance(item, dict) and str(item.get("actionId") or "") == action_id
            ),
            {},
        )
        packet = action.get("deferredTaskPacket") if isinstance(action.get("deferredTaskPacket"), dict) else {}
        expect(result.get("status") == "PASS", "turn-start should pass", failures)
        expect(not bool(result.get("fastpathUsed")), f"structured timed action contract should not mark fastpathUsed: {result}", failures)
        expect(str(result.get("fastpathClass") or "") != "obvious_timed_outbound", f"structured timed action contract should not use obvious_timed_outbound fastpath: {result}", failures)
        expect(str(result.get("promptFastPathClass") or "") != "obvious_timed_outbound", f"structured timed action contract should not stamp promptFastPathClass: {result}", failures)
        expect(
            str((((result.get("controllerTimedActionContract") or {}) if isinstance(result.get("controllerTimedActionContract"), dict) else {}).get("kind")) or "")
            == "controller_timed_action_contract_v1",
            f"initial timed scheduling should carry controller timed action contract: {result}",
            failures,
        )
        expect(
            str((((result.get("controllerTimedActionContract") or {}) if isinstance(result.get("controllerTimedActionContract"), dict) else {}).get("contractSource")) or "")
            == "main_ctl_temporal_outbound_bridge",
            f"initial timed scheduling contract must be sourced from Main/CTL, not the timing detector: {result}",
            failures,
        )
        expect(
            str(result.get("outboundActionId") or "").startswith("oa-"),
            "controller fastpath should commit an outbound action",
            failures,
        )
        expect(
            str(result.get("controllerReplyOnly") or "").startswith("Scheduled."),
            "visible reply should be the scheduling acknowledgement",
            failures,
        )
        expect(
            str(packet.get("taskClass") or "") == "deferred_live_turn_due_task",
            "non-literal timed prompt should create a live due task",
            failures,
        )
        expect(
            str(packet.get("answerSubjectText") or "") == structured_due_task_prompt,
            f"answerSubjectText should come from Main/CTL deferredTaskPrompt, not the full scheduling wrapper: {packet}",
            failures,
        )
        expect(
            str(packet.get("answerSubjectText") or "") != prompt,
            f"answerSubjectText must be separate from the full timed scheduling prompt: {packet}",
            failures,
        )
        expect(
            str(packet.get("taskPromptText") or "") == structured_due_task_prompt
            and "Due-time execution context:" not in str(packet.get("taskPromptText") or ""),
            "taskPromptText should persist the clean due task, not the due-time protocol envelope",
            failures,
        )

        me_anna_ctl_core.turn_understanding_fail_closed_decision = lambda *args, **kwargs: {
            "failClosed": False,
            "requiredEvidenceUnresolved": False,
            "transportFailed": False,
            "contractInvalid": False,
            "reason": "selftest_no_fail_closed",
        }

        def ordinary_execute_legacy_fallback_contract(*args, **kwargs):
            contract = me_anna_ctl_core.default_turn_understanding_contract()
            answer_seed = contract.get("answerSeed") if isinstance(contract.get("answerSeed"), dict) else {}
            contract = {
                **contract,
                "available": True,
                "contractId": "selftest-legacy-fallback-ordinary-execute",
                "confidence": 0.92,
                "summary": "Legacy fallback ordinary execution notice",
                "semanticFamily": "ordinary_execute",
                "answerSeed": {
                    **answer_seed,
                    "requiredSurfaceClass": "none",
                    "mustStayAbout": "Legacy fallback ordinary execution notice",
                },
            }
            return me_anna_ctl_core.normalize_turn_understanding_contract(contract), False, "legacy_fallback"

        def authoritative_legacy_fallback_meta(*args, **kwargs):
            return me_anna_ctl_core.normalize_turn_understanding_rollout_meta(
                {
                    **me_anna_ctl_core.default_turn_understanding_rollout_meta(),
                    "available": True,
                    "rolloutMode": "authoritative",
                    "authoritativeSource": "legacy_fallback",
                    "fallbackUsed": True,
                    "fallbackReason": "selftest_authoritative_legacy_fallback",
                    "summary": "authoritative legacy fallback",
                }
            )

        me_anna_ctl_core.resolve_committed_turn_understanding_contract = ordinary_execute_legacy_fallback_contract
        me_anna_ctl_core.build_turn_understanding_rollout_meta = authoritative_legacy_fallback_meta
        legacy_result = call_with_payload(
            me_anna_ctl_core.cmd_turn_start,
            {
                "prompt": prompt,
                "sessionKey": "agent:main:telegram:direct:timed-outbound-legacy-fallback-selftest",
                "sourceSurface": "telegram",
                "sourceMessageId": "timed-outbound-legacy-fallback-selftest-001",
            },
            workspace=workspace,
        )
        legacy_action_state = json.loads(action_state_path.read_text(encoding="utf-8")) if action_state_path.exists() else {}
        legacy_action_id = str(legacy_result.get("outboundActionId") or "")
        legacy_action = next(
            (
                item
                for item in (legacy_action_state.get("actions") if isinstance(legacy_action_state.get("actions"), list) else [])
                if isinstance(item, dict) and str(item.get("actionId") or "") == legacy_action_id
            ),
            {},
        )
        legacy_packet = (
            legacy_action.get("deferredTaskPacket") if isinstance(legacy_action.get("deferredTaskPacket"), dict) else {}
        )
        expect(not bool(legacy_result.get("fastpathUsed")), f"legacy-fallback bypass should not use fastpath after contract replacement: {legacy_result}", failures)
        expect(str(legacy_result.get("fastpathClass") or "") != "obvious_timed_outbound", f"legacy-fallback bypass should not stamp obvious timed fastpath: {legacy_result}", failures)
        expect(
            str(legacy_result.get("turnUnderstandingLegacyFallbackBypassReason") or "")
            == "controller_pinned_timed_action_contract",
            "legacy-fallback bypass reason should be persisted on the result",
            failures,
        )
        expect(
            str(legacy_result.get("controllerReplyOnly") or "").startswith("Scheduled."),
            "legacy-fallback bypass should still return the scheduling acknowledgement",
            failures,
        )
        expect(
            str((((legacy_result.get("controllerTimedActionContract") or {}) if isinstance(legacy_result.get("controllerTimedActionContract"), dict) else {}).get("contractSource")) or "")
            == "main_ctl_temporal_outbound_bridge",
            f"legacy-fallback bypass contract should still be sourced from Main/CTL: {legacy_result}",
            failures,
        )
        expect(
            str(legacy_packet.get("taskClass") or "") == "deferred_live_turn_due_task",
            "legacy-fallback bypass should commit a deferred live turn task",
            failures,
        )
        expect(
            str(legacy_packet.get("answerSubjectText") or "") == structured_due_task_prompt,
            f"legacy-fallback bypass should still preserve Main/CTL due answer subject: {legacy_packet}",
            failures,
        )

        def no_temporal_action_shadow(*args, **kwargs):
            prompt_text = str(kwargs.get("prompt") or "")
            return {
                "available": True,
                "semanticOwner": "main_ctl",
                "mode": "shadow",
                "validation": {"status": "PASS"},
                "summary": "planner=pass / synth=pass / validation=pass / no temporal action",
                "mainCtlDecision": {
                    "semanticOwner": "main_ctl",
                    "semanticFamily": "ordinary_execute",
                    "primaryQuestion": prompt_text,
                    "requiredSurfaces": ["temporal_state"],
                    "requiredFactsForAnswer": ["temporal_state:utterance_anchor"],
                    "candidateVisibleAnswer": "No timed action should be committed without a structured Main/CTL action request.",
                    "controllerActionRequests": [],
                },
                "turnOrientationFrame": {
                    "orientationClass": "ordinary_execute",
                    "selectedTruthSurfaces": ["temporal_state"],
                },
            }

        me_anna_ctl_core.me_anna_main_ctl_semantic_engine.run_shadow_turn = no_temporal_action_shadow
        no_contract_result = call_with_payload(
            me_anna_ctl_core.cmd_turn_start,
            {
                "prompt": prompt,
                "sessionKey": "agent:main:telegram:direct:timed-outbound-no-main-ctl-contract-selftest",
                "sourceSurface": "telegram",
                "sourceMessageId": "timed-outbound-no-main-ctl-contract-selftest-001",
            },
            workspace=workspace,
        )
        expect(not str(no_contract_result.get("outboundActionId") or ""), f"missing Main/CTL timed contract must not schedule an action: {no_contract_result}", failures)
        expect(not bool(no_contract_result.get("fastpathUsed")), f"missing Main/CTL timed contract must not use fastpath: {no_contract_result}", failures)
        expect(
            not no_contract_result.get("controllerTimedActionContract"),
            f"missing Main/CTL timed contract must not invent a controller_protocol_timing_detector contract: {no_contract_result}",
            failures,
        )
        expect(
            "could not safely commit" in str(no_contract_result.get("controllerReplyOnly") or "").lower(),
            f"missing Main/CTL timed contract should fail closed visibly instead of scheduling from detector fallback: {no_contract_result}",
            failures,
        )

        def retired_operator_message_delivery_shadow(*args, **kwargs):
            prompt_text = str(kwargs.get("prompt") or "")
            return {
                "available": True,
                "semanticOwner": "main_ctl",
                "mode": "shadow",
                "validation": {"status": "PASS"},
                "summary": "planner=pass / synth=pass / validation=pass / retired executor key",
                "mainCtlDecision": {
                    "semanticOwner": "main_ctl",
                    "semanticFamily": "ordinary_execute",
                    "primaryQuestion": prompt_text,
                    "requiredSurfaces": ["temporal_state"],
                    "requiredFactsForAnswer": ["temporal_state:utterance_anchor"],
                    "candidateVisibleAnswer": "Old direct executor names must not be accepted.",
                    "controllerActionRequests": [
                        {
                            "actionClass": "temporal_outbound",
                            "executorKey": "operator_message_delivery",
                            "operatorSummary": prompt_text,
                            "deferredTaskPrompt": structured_due_task_prompt,
                            "needsCommit": True,
                        }
                    ],
                },
                "turnOrientationFrame": {
                    "orientationClass": "ordinary_execute",
                    "selectedTruthSurfaces": ["temporal_state"],
                },
            }

        me_anna_ctl_core.me_anna_main_ctl_semantic_engine.run_shadow_turn = retired_operator_message_delivery_shadow
        retired_executor_result = call_with_payload(
            me_anna_ctl_core.cmd_turn_start,
            {
                "prompt": prompt,
                "sessionKey": "agent:main:telegram:direct:timed-outbound-retired-executor-selftest",
                "sourceSurface": "telegram",
                "sourceMessageId": "timed-outbound-retired-executor-selftest-001",
            },
            workspace=workspace,
        )
        expect(
            not str(retired_executor_result.get("outboundActionId") or ""),
            f"retired operator_message_delivery executor key must not schedule due content: {retired_executor_result}",
            failures,
        )
        expect(
            "could not safely commit" in str(retired_executor_result.get("controllerReplyOnly") or "").lower(),
            f"retired operator_message_delivery executor key should fail closed visibly: {retired_executor_result}",
            failures,
        )
        me_anna_ctl_core.me_anna_main_ctl_semantic_engine.run_shadow_turn = structured_temporal_shadow

        me_anna_ctl_core.turn_understanding_fail_closed_decision = lambda *args, **kwargs: {
            "failClosed": True,
            "requiredEvidenceUnresolved": True,
            "transportFailed": False,
            "contractInvalid": False,
            "reason": "selftest_due_source_should_not_reschedule",
        }
        me_anna_ctl_core.build_controller_truth_self_fastpath_consult_parse = lambda *args, **kwargs: {
            "consult_class": "self_identity",
            "consult_target": "controller_truth",
            "requires_backvoice": False,
            "requires_controller_truth": True,
            "confidence": 0.99,
            "rationale_short": "selftest forced ordinary self fastpath candidate",
            "controllerConsultClassHint": "self_identity",
        }
        due_source_result = call_with_payload(
            me_anna_ctl_core.cmd_turn_start,
            {
                "prompt": (
                    "Due-time execution context:\n"
                    "The time anchor for this stored operator request is already satisfied. Do not schedule, store, or acknowledge another reminder. "
                    "Respond now to the non-timing content of the original operator request using current controller truth.\n\n"
                    "Answer subject:\n"
                    + prompt
                ),
                "sessionKey": "agent:main:telegram:direct:timed-outbound-due-source-selftest",
                "sourceSurface": "telegram_deferred_due_task",
                "sourceMessageId": "dpt-timed-outbound-due-source-selftest-001",
            },
            workspace=workspace,
        )
        expect(
            not bool(due_source_result.get("fastpathUsed"))
            and not str(due_source_result.get("fastpathClass") or "").startswith("ordinary_consult:")
            and str(due_source_result.get("fastpathClass") or "") != "obvious_timed_outbound",
            "deferred due-task source surface must not enter scheduling or ordinary self-consult fastpaths",
            failures,
        )
        expect(
            not str(due_source_result.get("outboundActionId") or ""),
            "deferred due-task source surface must not commit a new outbound action",
            failures,
        )
        expect(
            str(due_source_result.get("sourceSurface") or "") == "telegram_deferred_due_task",
            f"deferred due-task source surface must be persisted on turn state: {due_source_result}",
            failures,
        )
        expect(
            bool(due_source_result.get("deferredDueTaskSourceSurface")),
            f"deferred due-task source flag must be persisted on turn state: {due_source_result}",
            failures,
        )
        expect(
            not str(due_source_result.get("controllerReplyOnly") or "").startswith("Scheduled."),
            "deferred due-task source surface must not return a scheduling acknowledgement",
            failures,
        )
        visible_ledger_path = workspace / me_anna_ctl_core.me_anna_visible_transcript_ledger.VISIBLE_TRANSCRIPT_LEDGER_REL
        visible_rows = []
        if visible_ledger_path.exists():
            visible_rows = [
                row
                for row in me_anna_ctl_core.me_anna_visible_transcript_ledger.read_jsonl(visible_ledger_path)
                if str(row.get("messageId") or "") == "dpt-timed-outbound-due-source-selftest-001"
            ]
        expect(
            not visible_rows,
            f"deferred due-task protocol envelope must not be recorded as an operator visible frame: {visible_rows}",
            failures,
        )
    finally:
        me_anna_ctl_core.resolve_direct_turn_semantic_interpretation = original_direct_turn
        me_anna_ctl_core.resolve_turn_understanding_contract_draft = original_turn_understanding
        me_anna_ctl_core.turn_understanding_fail_closed_decision = original_fail_closed
        me_anna_ctl_core.resolve_committed_turn_understanding_contract = original_resolve_committed
        me_anna_ctl_core.build_turn_understanding_rollout_meta = original_build_rollout_meta
        me_anna_ctl_core.build_controller_truth_self_fastpath_consult_parse = original_controller_truth_self_fastpath_parse
        me_anna_ctl_core.me_anna_main_ctl_semantic_engine.run_shadow_turn = original_run_shadow_turn
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: timed_outbound_turn_start_failclosed_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
