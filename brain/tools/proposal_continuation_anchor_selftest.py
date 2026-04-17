#!/usr/bin/env python3
"""Focused selftests for proposal continuation anchor alignment."""

from __future__ import annotations

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def proposal_runtime() -> dict:
    return core.ensure_runtime_defaults(
        {
            "proposalContinuationResolution": {
                "available": True,
                "resolutionClass": "bind_compiled_proposal",
                "matchedProposalId": "proposal-approved-external-source-expansion-cd93ae2960be",
                "matchedProposalInstanceId": "proposal-approved-external-source-expansion-cd93ae2960be",
                "targetLabel": "approved external source expansion",
                "targetSummary": "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
                "confidence": 0.91,
                "rationaleShort": "Pointer follow-up stays on the compiled proposal.",
            },
            "selfRoutingShadow": {"interpretationFamily": "self_proposal_continuation", "followupCarryAllowed": True},
            "foregroundFocusState": {
                "activeReferentId": "proposal-approved-external-source-expansion-cd93ae2960be",
                "activeReferentLabel": "approved external source expansion",
                "activeReferentClass": "proposal_continuation",
                "activeReferentKind": "proposal",
                "activeReferentSource": "compiled_proposal_match",
                "activeReferentOriginObjectId": "proposal-approved-external-source-expansion-cd93ae2960be",
                "linkedProposalIds": ["proposal-approved-external-source-expansion-cd93ae2960be"],
            },
            "activeSelfWorkspace": {
                "proposalFrontier": [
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
                ]
            },
            "proposalCompilerState": {
                "proposals": [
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
                ]
            },
            "turnSelfPacket": {
                "turnId": "turn-proposal-anchor",
                "routeFamily": "awareness_self",
                "consultClass": "meaning_mission",
                "consultTarget": "both",
                "typedActiveReferent": {
                    "referentId": "proposal-approved-external-source-expansion-cd93ae2960be",
                    "referentLabel": "approved external source expansion",
                    "referentClass": "proposal_continuation",
                    "referentKind": "proposal",
                    "source": "compiled_proposal_match",
                    "linkedProposalIds": ["proposal-approved-external-source-expansion-cd93ae2960be"],
                },
            },
            "ordinaryTurnConsultClass": "meaning_mission",
            "ordinaryTurnConsultTarget": "both",
            "selfTurnFacet": "proposal_continuation",
            "selfAnswerSurfaceClass": "current_proposal_object",
            "selfAnswerSurfaceId": "proposal-approved-external-source-expansion-cd93ae2960be",
            "selfAnswerSurfaceSummary": "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
        }
    )


def main() -> int:
    failures: list[str] = []

    runtime = proposal_runtime()
    proposal = core.resolve_current_compiled_proposal_referent(runtime)
    expect(core.coerce_text(proposal.get("proposalId")) == "proposal-approved-external-source-expansion-cd93ae2960be", "proposal resolver should bind the compiled proposal", failures)

    facet_resolution = core.resolve_self_turn_facet_and_topic_anchor(runtime, consult_class_override="meaning_mission")
    anchor = facet_resolution.get("topicAnchor") if isinstance(facet_resolution.get("topicAnchor"), dict) else {}
    expect(core.coerce_text(facet_resolution.get("facet")) == "proposal_continuation", "proposal binding should keep proposal_continuation facet", failures)
    expect(core.coerce_text(anchor.get("topicId")) == "proposal-approved-external-source-expansion-cd93ae2960be", "bound proposal should produce a non-empty proposal topic anchor", failures)
    expect(core.coerce_text(anchor.get("surfaceClass")) == "current_proposal_object", "proposal topic anchor should stay on current_proposal_object", failures)

    runtime["boundTermDrilldownMatch"] = {
        "active": True,
        "sessionKey": "agent:main:test",
        "sourceTurnId": "turn-proposal-anchor",
        "sourceConsultClass": "meaning_mission",
        "sourceConsultTarget": "both",
        "sourceSelfTurnFacet": "proposal_continuation",
        "sourceSelfAnswerSurfaceClass": "current_proposal_object",
        "sourceSelfAnswerSurfaceId": "proposal-approved-external-source-expansion-cd93ae2960be",
        "sourceReferentId": "proposal-approved-external-source-expansion-cd93ae2960be",
        "sourceReferentKind": "proposal",
        "sourceTopicAnchor": {},
        "matchedToken": "explicit_external_source_approval_required_before_non_local_world_sensing",
        "matchedFactType": "proposal_object",
        "matchedEntityId": "proposal-approved-external-source-expansion-cd93ae2960be",
        "matchedItemIndex": -1,
        "matchedLabel": "approvalBoundary",
        "matchedValuePreview": "explicit_external_source_approval_required_before_non_local_world_sensing",
        "summary": "Proposal boundary drilldown is active.",
        "clarifyPrompt": "",
    }
    boundary_resolution = core.resolve_self_turn_facet_and_topic_anchor(runtime, consult_class_override="meaning_mission")
    boundary_anchor = boundary_resolution.get("topicAnchor") if isinstance(boundary_resolution.get("topicAnchor"), dict) else {}
    expect(core.coerce_text(boundary_resolution.get("facet")) == "proposal_continuation", "proposal-boundary drilldown should keep proposal_continuation facet", failures)
    expect(core.coerce_text(boundary_anchor.get("topicClass")) == "proposal_boundary", "boundary drilldown should bind a proposal-boundary-owned anchor", failures)
    expect(core.coerce_text(boundary_anchor.get("topicId")) == "explicit_external_source_approval_required_before_non_local_world_sensing", "boundary drilldown should anchor to approval boundary identity", failures)

    prompt_runtime = proposal_runtime()
    prompt_runtime["turnSelfPacket"]["promptPreview"] = "what does the approval boundary mean on that proposal?"
    prompt_runtime["selfTurnFacet"] = "proposal_continuation"
    prompt_runtime["selfAnswerSurfaceClass"] = "current_proposal_object"
    prompt_resolution = core.resolve_self_turn_facet_and_topic_anchor(prompt_runtime, consult_class_override="meaning_mission")
    prompt_anchor = prompt_resolution.get("topicAnchor") if isinstance(prompt_resolution.get("topicAnchor"), dict) else {}
    expect(core.coerce_text(prompt_anchor.get("topicClass")) == "proposal_boundary", "explicit approval-boundary proposal prompts should also narrow to a boundary anchor", failures)
    expect(core.coerce_text(prompt_anchor.get("topicId")) == "explicit_external_source_approval_required_before_non_local_world_sensing", "explicit approval-boundary proposal prompts should bind the approval-boundary identity", failures)

    contaminated_runtime = proposal_runtime()
    contaminated_runtime["selfTurnCarryContext"] = {
        "eligible": True,
        "carryFamily": "self_update_awareness",
        "selfTurnFacet": "self_update",
        "selfAnswerSurfaceClass": "current_self_update",
        "selfAnswerSurfaceId": "self_update_current",
        "selfTopicAnchor": {
            "topicId": "self_update_current",
            "topicClass": "self_update",
            "topicLabel": "current self update",
            "facet": "self_update",
            "surfaceClass": "current_self_update",
            "sourceTurnId": "turn-self-update-anchor",
            "summary": "The current self-update also mentions the approval boundary.",
        },
    }
    contaminated_runtime["turnSelfPacket"]["promptPreview"] = "on the currently active proposal proposal-approved-external-source-expansion-cd93ae2960be, what does the approval boundary explicit_external_source_approval_required_before_non_local_world_sensing mean?"
    contaminated_resolution = core.resolve_self_turn_facet_and_topic_anchor(contaminated_runtime, consult_class_override="meaning_mission")
    contaminated_anchor = contaminated_resolution.get("topicAnchor") if isinstance(contaminated_resolution.get("topicAnchor"), dict) else {}
    expect(core.coerce_text(contaminated_resolution.get("facet")) == "proposal_continuation", "stale self-update carry must not override an explicit active proposal-boundary prompt", failures)
    expect(core.coerce_text(contaminated_anchor.get("topicClass")) == "proposal_boundary", "stale self-update carry must not dislodge the proposal-boundary anchor", failures)

    shifted_runtime = proposal_runtime()
    shifted_runtime["directTurnInterpretation"] = {
        "interpretationClass": "self_runtime",
        "controllerTruthFamilyClass": "self_runtime",
        "selfAnswerSurfaceClass": "current_self_runtime",
        "activeReferentId": "temporal_orchestration",
        "activeReferentKind": "organ",
        "clearWinner": True,
        "needsClarification": False,
        "safeAbstainReason": "",
    }
    shifted = core.resolve_self_turn_facet_and_topic_anchor(shifted_runtime, consult_class_override="self_identity")
    shifted_anchor = shifted.get("topicAnchor") if isinstance(shifted.get("topicAnchor"), dict) else {}
    expect(core.coerce_text(shifted.get("facet")) == "self_runtime", "explicit runtime shift should clear proposal facet ownership", failures)
    expect(core.coerce_text(shifted_anchor.get("topicId")) == "temporal_orchestration", "explicit runtime shift should bind runtime topic anchor instead of proposal anchor", failures)

    if failures:
        raise SystemExit("FAIL proposal_continuation_anchor_selftest\n- " + "\n- ".join(failures))
    print("PASS proposal_continuation_anchor_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
