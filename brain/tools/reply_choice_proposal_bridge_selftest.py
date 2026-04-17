#!/usr/bin/env python3
"""Focused selftest for synthetic proposal-style reply-choice binding and bridge audit."""

from __future__ import annotations

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    runtime = core.ensure_runtime_defaults(
        {
            "replyChoiceSelection": {
                "active": True,
                "sessionKey": "agent:main:test-reply-choice",
                "sourceTurnId": "turn-source-1",
                "sourceConsultClass": "self_identity",
                "sourceConsultTarget": "backvoice",
                "sourceSelfTurnFacet": "organ_role_map",
                "sourceSelfAnswerSurfaceClass": "current_self_topology",
                "selectedOptions": [
                    {
                        "optionNumber": 2,
                        "label": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                        "summary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                    }
                ],
                "selectedTarget": {
                    "targetId": "proposal-reply-choice-test",
                    "targetLabel": "gateway handoff sparsity repair",
                    "targetSummary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                    "targetClass": "proposal_continuation",
                    "targetKind": "proposal",
                    "targetSource": "reply_choice_ephemeral",
                    "linkedProposalIds": [],
                    "linkedBoundaryIds": [],
                    "linkedFindingIds": [],
                },
                "summary": "Reply choice follow-up selected option 2.",
            },
            "replyChoiceTargetResolution": {
                "available": True,
                "resolutionClass": "proposal_target",
                "targetLabel": "gateway handoff sparsity repair",
                "targetSummary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                "confidence": 0.91,
                "rationaleShort": "The selected option is a concrete next task even without a compiled proposal match.",
            },
            "proposalContinuationResolution": {
                "available": True,
                "resolutionClass": "preserve_active_proposal",
                "matchedProposalId": "proposal-reply-choice-test",
                "matchedProposalInstanceId": "",
                "targetLabel": "gateway handoff sparsity repair",
                "targetSummary": "Repair gateway handoff sparsity so the visible answer surface stays obedient to controller truth.",
                "confidence": 0.91,
                "rationaleShort": "Reply-choice proposal follow-up should stay on the same proposal-like target.",
            },
            "selfRoutingShadow": {
                "interpretationFamily": "self_proposal_continuation",
            },
            "foregroundFocusState": {
                "activeReferentId": "proposal-reply-choice-test",
                "activeReferentLabel": "gateway handoff sparsity repair",
                "activeReferentClass": "proposal_continuation",
                "activeReferentSource": "reply_choice_ephemeral",
                "activeReferentKind": "proposal",
                "activeReferentOriginLane": "main",
                "activeReferentOriginTurnId": "turn-source-1",
                "activeReferentOriginObjectId": "proposal-reply-choice-test",
                "activeReferentConfidence": 0.82,
                "carryUntil": "resolved_or_replaced",
                "linkedProposalIds": ["proposal-reply-choice-test"],
                "linkedBoundaryIds": [],
                "linkedFindingIds": [],
                "handoffPolicy": "follow_until_resolved_or_replaced",
                "overrideRules": ["reply_choice_selected_target_has_priority_over_stale_carryover"],
            },
            "turnSelfPacket": {
                "available": True,
                "turnId": "turn-followup-1",
                "sessionKey": "agent:main:test-reply-choice",
                "promptPreview": "let's do option 2 next",
                "routeFamily": "awareness_self",
                "consultClass": "meaning_mission",
                "consultTarget": "both",
                "packetHash": "packet-reply-choice-test",
                "typedActiveReferent": {
                    "referentId": "proposal-reply-choice-test",
                    "referentLabel": "gateway handoff sparsity repair",
                    "referentClass": "proposal_continuation",
                    "referentKind": "proposal",
                    "source": "reply_choice_ephemeral",
                    "originLane": "main",
                    "originTurnId": "turn-source-1",
                    "originObjectId": "proposal-reply-choice-test",
                    "linkedProposalIds": ["proposal-reply-choice-test"],
                },
            },
            "authoritySeal": {
                "available": True,
                "turnId": "turn-followup-1",
                "packetHash": "packet-reply-choice-test",
                "routeFamily": "awareness_self",
                "consultClass": "meaning_mission",
                "consultTarget": "both",
                "renderPermissionClass": "main_visible_current_truth",
            },
        }
    )

    proposal = core.resolve_current_compiled_proposal_referent(runtime)
    expect(core.coerce_text(proposal.get("proposalId")) == "proposal-reply-choice-test", "synthetic reply-choice target should resolve as the current proposal referent", failures)
    expect(core.coerce_text(proposal.get("sourceClass")) == "reply_choice_ephemeral", "synthetic referent should keep reply_choice_ephemeral source class", failures)
    facet_resolution = core.resolve_self_turn_facet_and_topic_anchor(runtime, consult_class_override="meaning_mission")
    topic_anchor = facet_resolution.get("topicAnchor") if isinstance(facet_resolution.get("topicAnchor"), dict) else {}
    expect(core.coerce_text(facet_resolution.get("facet")) == "proposal_continuation", "synthetic proposal target should keep proposal_continuation facet", failures)
    expect(core.coerce_text(topic_anchor.get("topicId")) == "proposal-reply-choice-test", "synthetic proposal target should produce a non-empty proposal topic anchor", failures)

    binding = core.build_ordinary_turn_answer_binding({}, runtime=runtime)
    expect(core.coerce_text(binding.get("answerBindingMode")) == "current_proposal_object", "synthetic reply-choice proposal target should bind through current_proposal_object", failures)

    runtime["ordinaryTurnAnswerBinding"] = binding
    runtime["ordinaryTurnAnswerBindingSummary"] = core.coerce_text(binding.get("summary"))
    runtime = core.apply_self_answer_surface_runtime_state(runtime)
    contract = core.build_turn_kernel_transport_contract(runtime)
    expect(bool(contract.get("controllerOwnedSelfTurn")), "proposal-style reply-choice turn should still count as controller-owned self turn", failures)
    expect(core.coerce_text(contract.get("selfAnswerSurfaceClass")) == "current_proposal_object", "transport contract should surface current_proposal_object", failures)

    bridge = core.grade_controller_owned_self_turn_bridge_use(
        "Repair gateway handoff sparsity first because the visible answer surface is still losing sealed controller truth at the handoff layer.",
        runtime,
        answer_binding=binding,
        preferred_answer={},
        dispatches=[],
    )
    expect(bool(bridge.get("applicable")), "bridge audit should remain applicable on synthetic proposal-style reply-choice targets", failures)
    expect(core.coerce_text(bridge.get("status")) == "PASS", "bridge audit should pass for a visible reply that follows the selected proposal-like target", failures)

    if failures:
        raise SystemExit("FAIL reply_choice_proposal_bridge_selftest\n- " + "\n- ".join(failures))
    print("PASS reply_choice_proposal_bridge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
