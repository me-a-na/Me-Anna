#!/usr/bin/env python3
"""Focused selftest for the reply-choice target judge contract."""

from __future__ import annotations

import codex_reply_choice_target_judge as judge


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def sample_input() -> dict:
    return {
        "prompt_text": "let's do option 2 next",
        "session_key": "agent:main:test-reply-choice",
        "selected_options": [
            {
                "optionNumber": 2,
                "label": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                "summary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
            }
        ],
        "anchor_source": {
            "sourceTurnId": "turn-source-1",
            "sourcePromptPreview": "what should we do next?",
            "sourceConsultClass": "self_identity",
            "sourceConsultTarget": "backvoice",
            "sourceSelfTurnFacet": "organ_role_map",
            "sourceSelfAnswerSurfaceClass": "current_self_topology",
        },
        "direct_turn": {
            "interpretationClass": "ordinary_execute",
            "mainDirectTurnClass": "ordinary_execute",
            "controllerTruthFamilyClass": "",
            "selfAnswerSurfaceClass": "",
            "activeReferentId": "",
            "activeReferentKind": "",
            "needsClarification": False,
            "clarificationQuestion": "",
        },
        "proposal_frontier": [],
        "compiled_proposals": [
            {
                "proposalId": "proposal-gateway-handoff",
                "proposalInstanceId": "proposal-gateway-handoff-instance",
                "gapId": "gateway-handoff",
                "title": "gateway handoff sparsity repair",
                "operatorVisibleSummary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                "boundedIntent": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                "expectedBenefit": "Reduce visible-answer drift.",
                "approvalBoundary": "",
            }
        ],
        "previous_focus": {
            "activeReferentLabel": "Backvoice",
            "activeReferentClass": "reflective_lane",
            "activeReferentKind": "organ",
            "currentTurnAnchor": "what should we do next?",
            "summary": "Active referent: Backvoice.",
        },
        "current_surface": {
            "selfTurnFacet": "organ_role_map",
            "selfAnswerSurfaceClass": "current_self_topology",
            "selfAnswerSurfaceId": "backvoice",
            "selfAnswerSurfaceSummary": "Backvoice is the reflective lane.",
            "selfTopicAnchorSummary": "Backvoice topic anchor.",
        },
    }


def main() -> int:
    failures: list[str] = []

    fallback = judge.derive_fallback_resolution(sample_input())
    expect(fallback["resolution_class"] == "preserve_source_surface", "fallback should preserve source surface", failures)

    proposal_match = judge.finalize_resolution(
        {
            "resolution_class": "proposal_target",
            "matched_proposal_id": "proposal-gateway-handoff",
            "matched_proposal_instance_id": "proposal-gateway-handoff-instance",
            "target_label": "gateway handoff sparsity repair",
            "target_summary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
            "confidence": 0.93,
            "rationale_short": "The selected option is a concrete bounded next tranche and matches the current compiled proposal.",
        },
        sample_input(),
    )
    expect(proposal_match["resolution_class"] == "proposal_target", "matched proposal target should stay proposal_target", failures)
    expect(proposal_match["matched_proposal_id"] == "proposal-gateway-handoff", "matched proposal id should survive validation", failures)

    proposal_ephemeral = judge.finalize_resolution(
        {
            "resolution_class": "proposal_target",
            "matched_proposal_id": "",
            "matched_proposal_instance_id": "",
            "target_label": "gateway handoff sparsity repair",
            "target_summary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
            "confidence": 0.87,
            "rationale_short": "The selected option is a concrete next task even though no current compiled proposal matched exactly.",
        },
        sample_input(),
    )
    expect(proposal_ephemeral["resolution_class"] == "proposal_target", "ephemeral proposal target should still return proposal_target", failures)
    expect(not proposal_ephemeral["matched_proposal_id"], "ephemeral proposal target should not invent a matched proposal id", failures)

    descriptive = judge.finalize_resolution(
        {
            "resolution_class": "preserve_source_surface",
            "matched_proposal_id": "proposal-gateway-handoff",
            "matched_proposal_instance_id": "proposal-gateway-handoff-instance",
            "target_label": "identity scales",
            "target_summary": "identity scales",
            "confidence": 0.82,
            "rationale_short": "The selected option is descriptive and should stay on the source self surface.",
        },
        sample_input(),
    )
    expect(descriptive["resolution_class"] == "preserve_source_surface", "descriptive option should preserve source surface", failures)
    expect(not descriptive["matched_proposal_id"], "preserve_source_surface should clear matched proposal ids", failures)

    if failures:
        raise SystemExit("FAIL reply_choice_target_judge_selftest\n- " + "\n- ".join(failures))
    print("PASS reply_choice_target_judge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
