#!/usr/bin/env python3
"""Focused selftest for the proposal continuation target judge contract."""

from __future__ import annotations

import codex_proposal_continuation_target_judge as judge


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def sample_input() -> dict:
    return {
        "prompt_text": "the second one?",
        "preferred_ids": ["proposal-approved-external-source-expansion-cd93ae2960be"],
        "direct_turn": {
            "interpretationClass": "needs_clarification",
            "controllerTruthFamilyClass": "",
            "selfAnswerSurfaceClass": "none",
            "activeReferentId": "",
            "activeReferentKind": "",
            "clearWinner": False,
        },
        "self_routing_shadow": {
            "interpretationFamily": "self_proposal_continuation",
            "followupCarryAllowed": True,
            "summary": "Proposal follow-up should stay on the active proposal.",
        },
        "current_focus": {
            "activeReferentId": "proposal-approved-external-source-expansion-cd93ae2960be",
            "activeReferentLabel": "approved external source expansion",
            "activeReferentClass": "proposal_continuation",
            "activeReferentKind": "proposal",
            "linkedProposalIds": ["proposal-approved-external-source-expansion-cd93ae2960be"],
        },
        "current_surface": {
            "selfTurnFacet": "proposal_continuation",
            "selfAnswerSurfaceClass": "current_proposal_object",
            "selfAnswerSurfaceId": "proposal-approved-external-source-expansion-cd93ae2960be",
            "selfAnswerSurfaceSummary": "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
            "selfTopicAnchorSummary": "",
        },
        "proposal_frontier": [],
        "compiled_proposals": [
            {
                "proposalId": "proposal-approved-external-source-expansion-cd93ae2960be",
                "proposalInstanceId": "proposal-approved-external-source-expansion-cd93ae2960be",
                "gapId": "approved-external-source-expansion",
                "proposalClass": "approved_external_source_expansion",
                "title": "approved external source expansion",
                "operatorVisibleSummary": "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
                "boundedIntent": "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
                "expectedBenefit": "Increase grounded awareness without uncontrolled sensing.",
                "approvalBoundary": "explicit_external_source_approval_required_before_non_local_world_sensing",
            }
        ],
    }


def main() -> int:
    failures: list[str] = []

    fallback = judge.derive_fallback_resolution(sample_input())
    expect(fallback["resolution_class"] == "preserve_active_proposal", "fallback should preserve the active proposal by id when one is already linked", failures)

    bind_match = judge.finalize_resolution(
        {
            "resolution_class": "bind_compiled_proposal",
            "matched_proposal_id": "proposal-approved-external-source-expansion-cd93ae2960be",
            "matched_proposal_instance_id": "proposal-approved-external-source-expansion-cd93ae2960be",
            "target_label": "approved external source expansion",
            "target_summary": "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
            "confidence": 0.94,
            "rationale_short": "The prompt is selecting a concrete listed proposal.",
        },
        sample_input(),
    )
    expect(bind_match["resolution_class"] == "bind_compiled_proposal", "compiled match should stay bind_compiled_proposal", failures)
    expect(bind_match["matched_proposal_id"] == "proposal-approved-external-source-expansion-cd93ae2960be", "compiled match should preserve proposal id", failures)

    preserve = judge.finalize_resolution(
        {
            "resolution_class": "preserve_active_proposal",
            "matched_proposal_id": "",
            "matched_proposal_instance_id": "",
            "target_label": "",
            "target_summary": "",
            "confidence": 0.88,
            "rationale_short": "The prompt is a pointer follow-up that should keep the current proposal binding.",
        },
        sample_input(),
    )
    expect(preserve["resolution_class"] == "preserve_active_proposal", "pointer follow-up should preserve active proposal", failures)
    expect(preserve["matched_proposal_id"] == "proposal-approved-external-source-expansion-cd93ae2960be", "preserve_active_proposal should recover preferred ids", failures)

    label_match = judge.finalize_resolution(
        {
            "resolution_class": "bind_compiled_proposal",
            "matched_proposal_id": "",
            "matched_proposal_instance_id": "",
            "target_label": "approved external source expansion",
            "target_summary": "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
            "confidence": 0.83,
            "rationale_short": "The prompt clearly identifies the listed proposal by label.",
        },
        sample_input(),
    )
    expect(label_match["matched_proposal_id"] == "proposal-approved-external-source-expansion-cd93ae2960be", "bind_compiled_proposal should recover ids from a unique label match", failures)

    no_binding = judge.finalize_resolution(
        {
            "resolution_class": "no_proposal_binding",
            "matched_proposal_id": "proposal-approved-external-source-expansion-cd93ae2960be",
            "matched_proposal_instance_id": "proposal-approved-external-source-expansion-cd93ae2960be",
            "target_label": "not relevant",
            "target_summary": "not relevant",
            "confidence": 0.76,
            "rationale_short": "The prompt explicitly shifted away from the proposal.",
        },
        sample_input(),
    )
    expect(no_binding["resolution_class"] == "no_proposal_binding", "explicit shift should keep no_proposal_binding", failures)
    expect(not no_binding["matched_proposal_id"], "no_proposal_binding should clear matched ids", failures)

    if failures:
        raise SystemExit("FAIL proposal_continuation_target_judge_selftest\n- " + "\n- ".join(failures))
    print("PASS proposal_continuation_target_judge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
