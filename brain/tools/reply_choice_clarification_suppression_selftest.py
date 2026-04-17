#!/usr/bin/env python3
"""Focused selftest for bare-number reply-choice clarification suppression."""

from __future__ import annotations

import json
import pathlib
import tempfile
from argparse import Namespace

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def seed_reply_choice_source_turn(workspace: pathlib.Path) -> None:
    conn = core.connect_db(workspace)
    try:
        plan = {
            "turnId": "turn-source-1",
            "sessionKey": "agent:main:test-reply-choice",
            "agentId": "main",
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": "verified",
            "promptHash": "hash-source-1",
            "promptPreview": "what should we do next?",
            "planSummary": "what should we do next?",
            "nextAction": "answer the user directly",
            "recoveryMode": False,
            "originClass": "operator",
            "visibilityClass": "operator_visible",
            "originRef": "",
            "createdAt": core.now_iso(),
            "updatedAt": core.now_iso(),
        }
        core.upsert_turn_plan(conn, plan)
        core.write_json_file(
            workspace / core.turn_state_bundle_rel("turn-source-1"),
            {
                "turnId": "turn-source-1",
                "sessionKey": "agent:main:test-reply-choice",
                "replyChoiceAnchor": {
                    "available": True,
                    "sessionKey": "agent:main:test-reply-choice",
                    "sourceTurnId": "turn-source-1",
                    "sourcePromptPreview": "what should we do next?",
                    "sourceConsultClass": "self_identity",
                    "sourceConsultTarget": "backvoice",
                    "sourceSelfTurnFacet": "organ_role_map",
                    "sourceSelfAnswerSurfaceClass": "current_self_topology",
                    "options": [
                        {
                            "optionNumber": 2,
                            "label": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                            "summary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                        }
                    ],
                    "summary": "Reply choice anchor holds option 2 for gateway handoff repair.",
                },
                "selfTurnFacet": "organ_role_map",
                "selfAnswerSurfaceClass": "current_self_topology",
                "selfAnswerSurfaceId": "backvoice",
                "selfAnswerSurfaceSummary": "Backvoice is the reflective lane.",
                "selfTopicAnchor": {
                    "topicId": "backvoice",
                    "topicClass": "reflective_lane",
                    "topicLabel": "Backvoice",
                    "facet": "organ_role_map",
                    "surfaceClass": "current_self_topology",
                    "sourceTurnId": "turn-source-1",
                    "carryPolicy": "follow_until_explicit_shift",
                    "truthRefs": [],
                    "summary": "Backvoice topic anchor.",
                },
            },
        )
    finally:
        conn.close()


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="me-anna-reply-choice-turn-start-"))
    seed_reply_choice_source_turn(workspace)

    original_parse_json_stdin = core.parse_json_stdin
    original_owner_gate = core.owner_lease_gate
    original_direct_interpret = core.resolve_direct_turn_semantic_interpretation
    original_route_turn = core.resolve_route_turn
    original_semantic_consult = core.resolve_semantic_consult_for_prompt
    original_backvoice = core.maybe_consult_backvoice
    original_reply_choice_judge = core.run_reply_choice_target_judge
    try:
        core.parse_json_stdin = lambda: {
            "prompt": "2",
            "agentId": "main",
            "sessionKey": "agent:main:test-reply-choice",
            "sourceSurface": "telegram",
            "sourceMessageId": "bare-two-test",
            "sourceMessageTimestamp": core.now_iso(),
        }
        core.owner_lease_gate = lambda *args, **kwargs: {"allowed": True, "reason": ""}
        core.resolve_direct_turn_semantic_interpretation = lambda *args, **kwargs: core.normalize_direct_turn_interpretation_payload(
            {
                "interpretationClass": "needs_clarification",
                "mainDirectTurnClass": "ordinary_execute",
                "needsClarification": True,
                "clarificationQuestion": 'What does "2" refer to here?',
                "confidence": 0.08,
                "winnerMargin": 0.02,
                "supportEvidence": [{"text": "2", "start": 0, "end": 1}],
            },
            raw_utterance="2",
        )
        core.resolve_route_turn = lambda *args, **kwargs: {}
        core.resolve_semantic_consult_for_prompt = lambda *args, **kwargs: {
            "mode": "shadow",
            "selectedParse": {},
            "semanticParse": {},
            "parseSource": "reply_choice_clarification_suppression_selftest",
            "shadowComparison": {},
        }
        core.maybe_consult_backvoice = lambda *args, **kwargs: {
            "schemaValid": True,
            "provider": "codex",
            "winner": "codex",
            "shadow": False,
            "promotionState": "",
            "latencyMs": 0,
            "selectedResult": {"status": "pass", "summary": "consult ok"},
        }
        core.run_reply_choice_target_judge = lambda workspace_arg, parse_input: (
            core.normalize_reply_choice_target_resolution(
                {
                    "available": True,
                    "resolutionClass": "proposal_target",
                    "matchedProposalId": "",
                    "matchedProposalInstanceId": "",
                    "targetLabel": "gateway handoff sparsity repair",
                    "targetSummary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                    "confidence": 0.91,
                    "rationaleShort": "The selected option is a concrete next task even without a compiled proposal match.",
                    "judgedAt": core.now_iso(),
                }
            ),
            "",
            0,
            False,
        )

        result = core.cmd_turn_start(Namespace(workspace=str(workspace)))
        expect(core.coerce_text(result.get("nextAction")) != "reply with the controller clarification notice only", "bare 2 should not exit through the clarification-only branch when reply-choice continuity is valid", failures)
        turn_id = core.coerce_text(result.get("turnId"))
        bundle = core.read_turn_state_bundle(workspace, turn_id)
        selection = bundle.get("replyChoiceSelection") if isinstance(bundle.get("replyChoiceSelection"), dict) else {}
        resolution = bundle.get("replyChoiceTargetResolution") if isinstance(bundle.get("replyChoiceTargetResolution"), dict) else {}
        selected_target = selection.get("selectedTarget") if isinstance(selection.get("selectedTarget"), dict) else {}
        expect(bool(selection.get("active")), "turn-start should keep reply-choice continuity active for bare 2", failures)
        expect(core.coerce_text(resolution.get("resolutionClass")) == "proposal_target", "bare 2 should resolve as a proposal-target continuation when the judge says so", failures)
        expect(core.coerce_text(selected_target.get("targetSource")) == "reply_choice_ephemeral", "bare 2 should synthesize an ephemeral proposal-like target when no compiled proposal matches", failures)
    finally:
        core.parse_json_stdin = original_parse_json_stdin
        core.owner_lease_gate = original_owner_gate
        core.resolve_direct_turn_semantic_interpretation = original_direct_interpret
        core.resolve_route_turn = original_route_turn
        core.resolve_semantic_consult_for_prompt = original_semantic_consult
        core.maybe_consult_backvoice = original_backvoice
        core.run_reply_choice_target_judge = original_reply_choice_judge

    if failures:
        raise SystemExit("FAIL reply_choice_clarification_suppression_selftest\n- " + "\n- ".join(failures))
    print("PASS reply_choice_clarification_suppression_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
