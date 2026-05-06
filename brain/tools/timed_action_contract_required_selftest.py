#!/usr/bin/env python3
"""WB-007 proof that timed scheduling requires a Main/CTL timed-action contract."""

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
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="timed-action-contract-required-"))
    original_direct_turn = me_anna_ctl_core.resolve_direct_turn_semantic_interpretation
    original_turn_understanding = me_anna_ctl_core.resolve_turn_understanding_contract_draft
    original_fail_closed = me_anna_ctl_core.turn_understanding_fail_closed_decision
    original_shadow = me_anna_ctl_core.me_anna_main_ctl_semantic_engine.run_shadow_turn
    try:
        prompt = "Ok. Message me in 2 minutes and Tell me how do you feel"
        task_prompt = "Tell me how you feel."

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
            "failClosed": False,
            "requiredEvidenceUnresolved": False,
            "transportFailed": False,
            "contractInvalid": False,
            "reason": "selftest_no_fail_closed",
        }

        def structured_shadow(*args, **kwargs):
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
                            "deferredTaskPrompt": task_prompt,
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

        me_anna_ctl_core.me_anna_main_ctl_semantic_engine.run_shadow_turn = structured_shadow
        structured_result = call_with_payload(
            me_anna_ctl_core.cmd_turn_start,
            {
                "prompt": prompt,
                "sessionKey": "agent:main:telegram:direct:timed-action-contract-required-structured",
                "sourceSurface": "telegram",
                "sourceMessageId": "timed-action-contract-required-structured-001",
                "sourceMessageTimestamp": "2026-05-06T10:00:00Z",
            },
            workspace=workspace,
        )
        contract = (
            structured_result.get("controllerTimedActionContract")
            if isinstance(structured_result.get("controllerTimedActionContract"), dict)
            else {}
        )
        expect(structured_result.get("status") == "PASS", f"structured contract run should pass: {structured_result}", failures)
        expect(bool(str(structured_result.get("outboundActionId") or "")), f"structured contract run should schedule: {structured_result}", failures)
        expect(not bool(structured_result.get("fastpathUsed")), f"structured contract run must not use fastpath: {structured_result}", failures)
        expect(str(contract.get("kind") or "") == "controller_timed_action_contract_v1", f"structured run must carry controller contract: {structured_result}", failures)
        expect(str(contract.get("contractSource") or "") == "main_ctl_temporal_outbound_bridge", f"contract source must be Main/CTL bridge: {structured_result}", failures)
        expect(str(contract.get("dueContentAuthority") or "") == "main_ctl_live_turn_only", f"contract must preserve Main/CTL due authority: {structured_result}", failures)

        def no_action_shadow(*args, **kwargs):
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
                    "controllerActionRequests": [],
                },
                "turnOrientationFrame": {
                    "orientationClass": "ordinary_execute",
                    "selectedTruthSurfaces": ["temporal_state"],
                },
            }

        me_anna_ctl_core.me_anna_main_ctl_semantic_engine.run_shadow_turn = no_action_shadow
        no_contract_result = call_with_payload(
            me_anna_ctl_core.cmd_turn_start,
            {
                "prompt": prompt,
                "sessionKey": "agent:main:telegram:direct:timed-action-contract-required-missing",
                "sourceSurface": "telegram",
                "sourceMessageId": "timed-action-contract-required-missing-001",
                "sourceMessageTimestamp": "2026-05-06T10:00:00Z",
            },
            workspace=workspace,
        )
        expect(not str(no_contract_result.get("outboundActionId") or ""), f"missing Main/CTL contract must not schedule: {no_contract_result}", failures)
        expect(not no_contract_result.get("controllerTimedActionContract"), f"missing Main/CTL contract must not invent detector contract: {no_contract_result}", failures)
        expect("could not safely commit" in str(no_contract_result.get("controllerReplyOnly") or "").lower(), f"missing Main/CTL contract should fail closed visibly: {no_contract_result}", failures)

        def retired_executor_shadow(*args, **kwargs):
            prompt_text = str(kwargs.get("prompt") or "")
            return {
                "available": True,
                "semanticOwner": "main_ctl",
                "mode": "shadow",
                "validation": {"status": "PASS"},
                "summary": "planner=pass / synth=pass / validation=pass / retired executor",
                "mainCtlDecision": {
                    "semanticOwner": "main_ctl",
                    "semanticFamily": "ordinary_execute",
                    "primaryQuestion": prompt_text,
                    "requiredSurfaces": ["temporal_state"],
                    "requiredFactsForAnswer": ["temporal_state:utterance_anchor"],
                    "controllerActionRequests": [
                        {
                            "actionClass": "temporal_outbound",
                            "executorKey": "operator_message_delivery",
                            "operatorSummary": prompt_text,
                            "deferredTaskPrompt": task_prompt,
                            "needsCommit": True,
                        }
                    ],
                },
                "turnOrientationFrame": {
                    "orientationClass": "ordinary_execute",
                    "selectedTruthSurfaces": ["temporal_state"],
                },
            }

        me_anna_ctl_core.me_anna_main_ctl_semantic_engine.run_shadow_turn = retired_executor_shadow
        retired_executor_result = call_with_payload(
            me_anna_ctl_core.cmd_turn_start,
            {
                "prompt": prompt,
                "sessionKey": "agent:main:telegram:direct:timed-action-contract-required-retired",
                "sourceSurface": "telegram",
                "sourceMessageId": "timed-action-contract-required-retired-001",
                "sourceMessageTimestamp": "2026-05-06T10:00:00Z",
            },
            workspace=workspace,
        )
        expect(not str(retired_executor_result.get("outboundActionId") or ""), f"retired operator_message_delivery key must not schedule: {retired_executor_result}", failures)
        expect("could not safely commit" in str(retired_executor_result.get("controllerReplyOnly") or "").lower(), f"retired operator_message_delivery key should fail closed visibly: {retired_executor_result}", failures)
    finally:
        me_anna_ctl_core.resolve_direct_turn_semantic_interpretation = original_direct_turn
        me_anna_ctl_core.resolve_turn_understanding_contract_draft = original_turn_understanding
        me_anna_ctl_core.turn_understanding_fail_closed_decision = original_fail_closed
        me_anna_ctl_core.me_anna_main_ctl_semantic_engine.run_shadow_turn = original_shadow
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS timed_action_contract_required_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
