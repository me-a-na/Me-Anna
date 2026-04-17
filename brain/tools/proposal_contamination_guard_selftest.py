#!/usr/bin/env python3
"""Focused selftest for proposal contamination guard on non-proposal carry roots."""

from __future__ import annotations

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def runtime_with_proposals() -> dict:
    return {
        "activeSelfWorkspace": {
            "proposalFrontier": [
                {
                    "proposalId": "proposal-gateway-handoff",
                    "proposalInstanceId": "proposal-gateway-handoff-instance",
                    "gapId": "gateway-handoff",
                    "title": "gateway handoff repair",
                    "operatorVisibleSummary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                    "boundedIntent": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                    "sourceFindingIds": [],
                }
            ]
        },
        "proposalCompilerState": {
            "proposals": [
                {
                    "proposalId": "proposal-gateway-handoff",
                    "proposalInstanceId": "proposal-gateway-handoff-instance",
                    "gapId": "gateway-handoff",
                    "title": "gateway handoff repair",
                    "operatorVisibleSummary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                    "boundedIntent": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                    "sourceFindingIds": [],
                }
            ]
        },
    }


def main() -> int:
    failures: list[str] = []

    contaminated_runtime = core.ensure_runtime_defaults(runtime_with_proposals())
    contaminated_runtime["foregroundFocusState"] = {
        "activeReferentId": "proposal-gateway-handoff",
        "activeReferentLabel": "gateway handoff repair",
        "activeReferentClass": "proposal_continuation",
        "activeReferentKind": "proposal",
        "activeReferentSource": "followup_carryover",
        "linkedProposalIds": ["proposal-gateway-handoff"],
    }
    contaminated_runtime["selfTurnCarryContext"] = core.normalize_self_turn_carry_context(
        {
            "available": True,
            "eligible": True,
            "sourceTurnId": "turn-11d",
            "carryFamily": "self_runtime_introspection",
            "activeReferentId": "11d_learning",
            "activeReferentLabel": "11D",
            "activeReferentClass": "self_runtime_introspection",
            "activeReferentKind": "organ",
            "activeReferentSource": "prompt_explicit",
            "selfTurnFacet": "organ_role_map",
            "selfTopicAnchor": {"topicId": "11d_learning", "facet": "organ_role_map", "surfaceClass": "current_self_topology"},
            "selfAnswerSurfaceClass": "current_self_topology",
            "selfAnswerSurfaceId": "11d_learning",
            "selfAnswerSurfaceSummary": "11D is current self-topology referent.",
            "followupCarryAllowed": True,
        }
    )
    contaminated_runtime["selfRoutingShadow"] = {"interpretationFamily": "route_inherit"}
    contaminated_runtime["proposalContinuationResolution"] = {
        "available": True,
        "resolutionClass": "no_proposal_binding",
        "matchedProposalId": "",
        "matchedProposalInstanceId": "",
        "targetLabel": "",
        "targetSummary": "",
        "confidence": 0.84,
        "rationaleShort": "Current runtime carry root is not proposal-owned.",
    }
    contaminated_runtime["selfAnswerSurfaceClass"] = "current_self_topology"
    contaminated_runtime["selfTopicAnchor"] = {"topicId": "11d_learning", "facet": "organ_role_map", "surfaceClass": "current_self_topology"}

    expect(not core.resolve_current_compiled_proposal_referent(contaminated_runtime), "runtime/self carry roots should not resolve current_proposal_object from stale proposal focus residue", failures)

    proposal_runtime = core.ensure_runtime_defaults(runtime_with_proposals())
    proposal_runtime["foregroundFocusState"] = {
        "activeReferentId": "proposal-gateway-handoff",
        "activeReferentLabel": "gateway handoff repair",
        "activeReferentClass": "proposal_continuation",
        "activeReferentKind": "proposal",
        "activeReferentSource": "reply_choice_ephemeral",
        "linkedProposalIds": ["proposal-gateway-handoff"],
    }
    proposal_runtime["selfTurnCarryContext"] = core.normalize_self_turn_carry_context(
        {
            "available": True,
            "eligible": True,
            "sourceTurnId": "turn-proposal",
            "carryFamily": "self_proposal_continuation",
            "activeReferentId": "proposal-gateway-handoff",
            "activeReferentLabel": "gateway handoff repair",
            "activeReferentClass": "proposal_continuation",
            "activeReferentKind": "proposal",
            "activeReferentSource": "reply_choice_ephemeral",
            "linkedProposalIds": ["proposal-gateway-handoff"],
            "selfTurnFacet": "proposal_continuation",
            "selfTopicAnchor": {},
            "selfAnswerSurfaceClass": "current_proposal_object",
            "selfAnswerSurfaceId": "proposal-gateway-handoff",
            "selfAnswerSurfaceSummary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
            "followupCarryAllowed": True,
        }
    )
    proposal_runtime["selfRoutingShadow"] = {"interpretationFamily": "same_self_followup"}
    proposal_runtime["proposalContinuationResolution"] = {
        "available": True,
        "resolutionClass": "bind_compiled_proposal",
        "matchedProposalId": "proposal-gateway-handoff",
        "matchedProposalInstanceId": "proposal-gateway-handoff-instance",
        "targetLabel": "gateway handoff repair",
        "targetSummary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
        "confidence": 0.9,
        "rationaleShort": "Current proposal carry root is authoritative for this turn.",
    }
    proposal = core.resolve_current_compiled_proposal_referent(proposal_runtime)
    expect(core.coerce_text(proposal.get("proposalId")) == "proposal-gateway-handoff", "real proposal carry roots should still resolve the compiled proposal object", failures)
    facet_resolution = core.resolve_self_turn_facet_and_topic_anchor(proposal_runtime, consult_class_override="meaning_mission")
    topic_anchor = facet_resolution.get("topicAnchor") if isinstance(facet_resolution.get("topicAnchor"), dict) else {}
    expect(core.coerce_text(topic_anchor.get("topicId")) == "proposal-gateway-handoff", "real proposal carry roots should surface a proposal topic anchor", failures)

    if failures:
        raise SystemExit("FAIL proposal_contamination_guard_selftest\n- " + "\n- ".join(failures))
    print("PASS proposal_contamination_guard_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
