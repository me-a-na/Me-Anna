#!/usr/bin/env python3
"""Focused selftest for the bound-term container judge contract."""

from __future__ import annotations

import codex_bound_term_container_judge as judge


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def sample_input() -> dict:
    return {
        "prompt_text": "on the currently active proposal proposal-approved-external-source-expansion-cd93ae2960be, what does the approval boundary explicit_external_source_approval_required_before_non_local_world_sensing mean?",
        "requested_terms": ["approval boundary explicit_external_source_approval_required_before_non_local_world_sensing"],
        "active_owner": {
            "ownerClass": "active_owner",
            "containerSurfaceClass": "current_proposal_object",
            "containerSurfaceId": "proposal-approved-external-source-expansion-cd93ae2960be",
            "containerFacet": "proposal_continuation",
            "containerTopicClass": "proposal_boundary",
            "containerTopicId": "explicit_external_source_approval_required_before_non_local_world_sensing",
            "containerTopicLabel": "explicit_external_source_approval_required_before_non_local_world_sensing",
            "referentId": "proposal-approved-external-source-expansion-cd93ae2960be",
            "referentKind": "proposal",
            "sourceTurnId": "turn-proposal",
            "summary": "The active proposal continuation already owns this turn.",
            "matchedTerms": [
                {
                    "requestedTerm": "approval boundary explicit_external_source_approval_required_before_non_local_world_sensing",
                    "matchedToken": "explicit_external_source_approval_required_before_non_local_world_sensing",
                    "matchedLabel": "approvalBoundary",
                    "matchedValuePreview": "explicit_external_source_approval_required_before_non_local_world_sensing",
                    "score": 100,
                }
            ],
        },
        "self_routing_shadow": {
            "interpretationFamily": "self_proposal_continuation",
            "summary": "The active proposal continuation already owns this turn.",
            "winningOwner": "self_routing_shadow",
        },
        "current_focus": {
            "activeReferentId": "proposal-approved-external-source-expansion-cd93ae2960be",
            "activeReferentLabel": "approved external source expansion",
            "activeReferentClass": "proposal_continuation",
            "activeReferentKind": "proposal",
            "summary": "Foreground focus remains on the active proposal.",
        },
        "current_bound_surface": {
            "selfTurnFacet": "proposal_continuation",
            "selfAnswerSurfaceClass": "current_proposal_object",
            "selfAnswerSurfaceId": "proposal-approved-external-source-expansion-cd93ae2960be",
            "selfAnswerSurfaceSummary": "Seed outward awareness with one tightly scoped approved external source.",
            "selfTopicAnchorSummary": "proposal boundary active",
        },
        "proposal_continuation_resolution": {
            "resolutionClass": "preserve_active_proposal",
            "matchedProposalId": "proposal-approved-external-source-expansion-cd93ae2960be",
            "matchedProposalInstanceId": "proposal-approved-external-source-expansion-cd93ae2960be",
            "targetSummary": "Seed outward awareness with one tightly scoped approved external source.",
        },
        "candidate_containers": [
            {
                "ownerClass": "active_owner",
                "containerSurfaceClass": "current_proposal_object",
                "containerSurfaceId": "proposal-approved-external-source-expansion-cd93ae2960be",
                "containerFacet": "proposal_continuation",
                "containerTopicClass": "proposal_boundary",
                "containerTopicId": "explicit_external_source_approval_required_before_non_local_world_sensing",
                "containerTopicLabel": "explicit_external_source_approval_required_before_non_local_world_sensing",
                "referentId": "proposal-approved-external-source-expansion-cd93ae2960be",
                "referentKind": "proposal",
                "sourceTurnId": "turn-proposal",
                "summary": "Active proposal continuation owns this turn.",
                "matchedTerms": [
                    {
                        "requestedTerm": "approval boundary explicit_external_source_approval_required_before_non_local_world_sensing",
                        "matchedToken": "explicit_external_source_approval_required_before_non_local_world_sensing",
                        "matchedLabel": "approvalBoundary",
                        "matchedValuePreview": "explicit_external_source_approval_required_before_non_local_world_sensing",
                        "score": 100,
                    }
                ],
            },
            {
                "ownerClass": "indexed_source",
                "containerSurfaceClass": "current_self_update",
                "containerSurfaceId": "self_update_current",
                "containerFacet": "self_update",
                "containerTopicClass": "self_update",
                "containerTopicId": "self_update_current",
                "containerTopicLabel": "current self update",
                "referentId": "self_update_current",
                "referentKind": "finding",
                "sourceTurnId": "turn-self-update",
                "summary": "A prior self-update answer also mentioned the same boundary text.",
                "matchedTerms": [
                    {
                        "requestedTerm": "approval boundary explicit_external_source_approval_required_before_non_local_world_sensing",
                        "matchedToken": "explicit_external_source_approval_required_before_non_local_world_sensing",
                        "matchedLabel": "self update detail",
                        "matchedValuePreview": "approval boundary explicit_external_source_approval_required_before_non_local_world_sensing",
                        "score": 100,
                    }
                ],
            },
        ],
    }


def main() -> int:
    failures: list[str] = []

    fallback = judge.derive_fallback_resolution(sample_input())
    expect(fallback["resolution_class"] == "preserve_active_owner", "fallback should preserve the stronger active owner", failures)
    expect(fallback["container_surface_class"] == "current_proposal_object", "fallback should keep the active proposal surface", failures)

    preserve = judge.finalize_resolution(
        {
            "resolution_class": "preserve_active_owner",
            "container_surface_class": "",
            "container_surface_id": "",
            "container_facet": "",
            "matched_term": "",
            "confidence": 0.93,
            "rationale_short": "The prompt is explicitly about the active proposal boundary, so the stale self-update echo should not steal the turn.",
        },
        sample_input(),
    )
    expect(preserve["resolution_class"] == "preserve_active_owner", "proposal-preserving decision should survive validation", failures)
    expect(preserve["container_surface_class"] == "current_proposal_object", "preserve_active_owner should recover the active proposal surface", failures)

    bind_candidate = judge.finalize_resolution(
        {
            "resolution_class": "bind_candidate_container",
            "container_surface_class": "current_self_update",
            "container_surface_id": "self_update_current",
            "container_facet": "self_update",
            "matched_term": "approval boundary explicit_external_source_approval_required_before_non_local_world_sensing",
            "confidence": 0.71,
            "rationale_short": "The prompt explicitly refers back to the prior self-update container.",
        },
        sample_input(),
    )
    expect(bind_candidate["resolution_class"] == "bind_candidate_container", "candidate binding should survive validation when the container exists", failures)
    expect(bind_candidate["container_surface_class"] == "current_self_update", "candidate binding should preserve the chosen container", failures)

    no_override = judge.finalize_resolution(
        {
            "resolution_class": "no_bound_term_override",
            "container_surface_class": "current_self_update",
            "container_surface_id": "self_update_current",
            "container_facet": "self_update",
            "matched_term": "approval boundary explicit_external_source_approval_required_before_non_local_world_sensing",
            "confidence": 0.66,
            "rationale_short": "The prompt is too broad to justify a bound-term override.",
        },
        sample_input(),
    )
    expect(no_override["resolution_class"] == "no_bound_term_override", "no_bound_term_override should survive validation", failures)
    expect(not no_override["container_surface_class"], "no_bound_term_override should clear container binding", failures)

    clarify = judge.finalize_resolution(
        {
            "resolution_class": "needs_clarification",
            "container_surface_class": "",
            "container_surface_id": "",
            "container_facet": "",
            "matched_term": "",
            "confidence": 0.62,
            "rationale_short": "The prompt could refer to either listed container.",
        },
        sample_input(),
    )
    expect(clarify["resolution_class"] == "needs_clarification", "needs_clarification should survive validation", failures)

    if failures:
        raise SystemExit("FAIL bound_term_container_judge_selftest\n- " + "\n- ".join(failures))
    print("PASS bound_term_container_judge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
