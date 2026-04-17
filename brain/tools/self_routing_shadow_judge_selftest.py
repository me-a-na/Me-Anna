#!/usr/bin/env python3
"""Focused selftest for the self-routing shadow judge contract."""

from __future__ import annotations

import codex_self_routing_shadow_judge as judge


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def sample_input() -> dict:
    return {
        "prompt_text": "what do you mean by memory compression upgrade?",
        "route_primary_family": "continuity_reentry",
        "direct_turn": {
            "interpretationClass": "ordinary_execute",
            "mainDirectTurnClass": "ordinary_execute",
            "controllerTruthFamilyClass": "",
            "selfAnswerSurfaceClass": "none",
            "activeReferentId": "",
            "activeReferentKind": "",
            "clearWinner": False,
            "needsClarification": False,
            "fallbackUsed": False,
        },
        "previous_focus": {
            "activeReferentId": "proposal-memory-compression-upgrade-e4cb32e77554",
            "activeReferentLabel": "memory compression upgrade",
            "activeReferentClass": "proposal_continuation",
            "activeReferentKind": "proposal",
            "linkedBoundaryIds": ["research_only_requires_explicit_approval_for_live_memory_pipeline_change"],
            "linkedProposalIds": ["proposal-memory-compression-upgrade-e4cb32e77554"],
            "summary": "Active referent: memory compression upgrade.",
        },
        "self_topic_anchor": {
            "topicId": "proposal-memory-compression-upgrade-e4cb32e77554",
            "topicClass": "proposal",
            "surfaceClass": "current_proposal_object",
            "summary": "memory compression upgrade proposal anchor.",
        },
        "carry_context": {
            "available": True,
            "eligible": True,
            "carryFamily": "self_proposal_continuation",
            "activeReferentId": "proposal-memory-compression-upgrade-e4cb32e77554",
            "activeReferentLabel": "memory compression upgrade",
            "activeReferentClass": "proposal_continuation",
            "activeReferentKind": "proposal",
            "linkedBoundaryIds": ["research_only_requires_explicit_approval_for_live_memory_pipeline_change"],
            "linkedProposalIds": ["proposal-memory-compression-upgrade-e4cb32e77554"],
            "selfTurnFacet": "proposal_continuation",
            "selfAnswerSurfaceClass": "current_proposal_object",
            "selfTopicAnchor": {
                "topicId": "proposal-memory-compression-upgrade-e4cb32e77554",
                "topicClass": "proposal",
                "surfaceClass": "current_proposal_object",
                "summary": "memory compression upgrade proposal anchor.",
            },
            "followupCarryAllowed": True,
            "explicitDirectTurnOwned": False,
        },
        "current_bound_proposal": {
            "proposalId": "proposal-memory-compression-upgrade-e4cb32e77554",
            "proposalInstanceId": "proposal-memory-compression-upgrade-e4cb32e77554",
            "gapId": "memory-compression-upgrade",
            "title": "memory compression upgrade",
            "summary": "Research bounded compression or retrieval improvements before any live memory-state change.",
            "approvalBoundary": "research_only_requires_explicit_approval_for_live_memory_pipeline_change",
        },
        "proposal_continuation_resolution": {
            "available": True,
            "resolutionClass": "preserve_active_proposal",
            "matchedProposalId": "proposal-memory-compression-upgrade-e4cb32e77554",
            "matchedProposalInstanceId": "proposal-memory-compression-upgrade-e4cb32e77554",
            "targetLabel": "memory compression upgrade",
            "targetSummary": "Research bounded compression or retrieval improvements before any live memory-state change.",
            "confidence": 0.96,
            "fallbackUsed": False,
        },
        "active_self_workspace": {
            "summary": "Top live proposal frontier: memory compression upgrade.",
            "proposalFrontier": [
                {
                    "proposalId": "proposal-memory-compression-upgrade-e4cb32e77554",
                    "proposalInstanceId": "proposal-memory-compression-upgrade-e4cb32e77554",
                    "gapId": "memory-compression-upgrade",
                    "title": "memory compression upgrade",
                    "summary": "Research bounded compression or retrieval improvements before any live memory-state change.",
                }
            ],
        },
        "organism_identity": {
            "sameSelfStatus": "impaired",
            "primaryReflectiveOrganIds": ["codex_backvoice"],
            "summary": "ME-ANNA remains one organism with codex backvoice as the reflective organ.",
        },
        "reply_choice": {"active": False, "selectedTargetClass": "", "summary": ""},
        "bound_term": {"active": False, "needsClarification": False, "matchedToken": "", "summary": ""},
        "prefilter_signals": {
            "proposalQuestion": True,
            "selfUpdateQuestion": False,
            "temporalRuntimeQuestion": False,
            "runtimeIntrospectionQuestion": False,
            "runtimeValueDrilldownQuestion": False,
            "retryFollowup": False,
            "indexedFollowup": False,
            "ambiguousFollowup": False,
            "sameSelfFollowup": False,
            "proposalAliasMatched": True,
        },
    }


def main() -> int:
    failures: list[str] = []

    fallback = judge.derive_fallback_decision(sample_input())
    expect(fallback["interpretation_family"] == "route_inherit", "fallback should keep route_inherit", failures)

    proposal = judge.finalize_decision(
        {
            "interpretation_family": "self_proposal_continuation",
            "reasoning_summary": "The prompt is a follow-up about ME-ANNA's own live proposal and should stay on proposal truth.",
            "mismatch_reasons": ["proposal_followup_should_not_reduce_to_quote_forensics_or_runtime"],
            "confidence": 0.94,
            "defer_to_direct_turn": False,
            "followup_carry_allowed": True,
        },
        sample_input(),
    )
    expect(proposal["interpretation_family"] == "self_proposal_continuation", "proposal follow-up should stay proposal continuation", failures)
    expect(bool(proposal["followup_carry_allowed"]), "proposal continuation should keep followup carry allowed", failures)

    mixed_proposal = judge.finalize_decision(
        {
            "interpretation_family": "self_proposal_continuation",
            "reasoning_summary": "Active proposal carry is still in force, and the mixed planning follow-up is about what to do next with that carried proposal rather than a fresh mission shift.",
            "mismatch_reasons": [],
            "confidence": 0.9,
            "defer_to_direct_turn": False,
            "followup_carry_allowed": True,
        },
        {
            **sample_input(),
            "prompt_text": "what should we fix next?",
            "prefilter_signals": {
                **sample_input()["prefilter_signals"],
                "proposalQuestion": False,
                "mixedPlanningFollowup": True,
            },
        },
    )
    expect(mixed_proposal["interpretation_family"] == "self_proposal_continuation", "mixed planning follow-up should be allowed to stay on proposal carry", failures)

    runtime = judge.finalize_decision(
        {
            "interpretation_family": "self_runtime_introspection",
            "reasoning_summary": "The prompt asks about ME-ANNA's own live runtime or organ state.",
            "mismatch_reasons": [],
            "confidence": 0.91,
            "defer_to_direct_turn": False,
            "followup_carry_allowed": True,
        },
        {**sample_input(), "prompt_text": "what is Temporal doing for you right now?"},
    )
    expect(runtime["interpretation_family"] == "self_runtime_introspection", "runtime introspection should survive validation", failures)

    runtime_mixed = judge.finalize_decision(
        {
            "interpretation_family": "self_runtime_introspection",
            "reasoning_summary": "The follow-up still refers to the active carried runtime object rather than shifting into generic planning.",
            "mismatch_reasons": [],
            "confidence": 0.87,
            "defer_to_direct_turn": False,
            "followup_carry_allowed": True,
        },
        {
            **sample_input(),
            "prompt_text": "which four?",
            "carry_context": {
                "available": True,
                "eligible": True,
                "carryFamily": "self_runtime_introspection",
                "activeReferentId": "11d_learning",
                "activeReferentLabel": "11D",
                "activeReferentClass": "self_runtime_introspection",
                "activeReferentKind": "organ",
                "linkedBoundaryIds": [],
                "linkedProposalIds": [],
                "selfTurnFacet": "self_runtime",
                "selfAnswerSurfaceClass": "current_self_topology",
                "selfTopicAnchor": {
                    "topicId": "11d_learning",
                    "topicClass": "self_runtime_introspection",
                    "surfaceClass": "current_self_topology",
                    "summary": "11D runtime anchor.",
                },
                "followupCarryAllowed": True,
                "explicitDirectTurnOwned": False,
            },
            "previous_focus": {
                "activeReferentId": "11d_learning",
                "activeReferentLabel": "11D",
                "activeReferentClass": "self_runtime_introspection",
                "activeReferentKind": "organ",
                "linkedBoundaryIds": [],
                "linkedProposalIds": [],
                "summary": "Active referent: 11D.",
            },
            "prefilter_signals": {
                **sample_input()["prefilter_signals"],
                "proposalQuestion": False,
                "runtimeIntrospectionQuestion": True,
                "runtimeValueDrilldownQuestion": True,
                "mixedPlanningFollowup": False,
                "proposalAliasMatched": False,
            },
        },
    )
    expect(runtime_mixed["interpretation_family"] == "self_runtime_introspection", "runtime carry drill-down should stay runtime introspection", failures)

    self_update_mixed = judge.finalize_decision(
        {
            "interpretation_family": "self_update_awareness",
            "reasoning_summary": "The prompt refers back to a carried list of current self-updates and asks which of those to fix next.",
            "mismatch_reasons": [],
            "confidence": 0.88,
            "defer_to_direct_turn": False,
            "followup_carry_allowed": True,
        },
        {
            **sample_input(),
            "prompt_text": "which of those should we fix next?",
            "carry_context": {
                "available": True,
                "eligible": True,
                "carryFamily": "self_update_awareness",
                "activeReferentId": "self_update_current",
                "activeReferentLabel": "self update",
                "activeReferentClass": "self_update_awareness",
                "activeReferentKind": "self_state",
                "linkedBoundaryIds": [],
                "linkedProposalIds": [],
                "selfTurnFacet": "self_update",
                "selfAnswerSurfaceClass": "current_self_update",
                "selfTopicAnchor": {
                    "topicId": "self_update_current",
                    "topicClass": "self_update",
                    "surfaceClass": "current_self_update",
                    "summary": "current self-update anchor.",
                },
                "followupCarryAllowed": True,
                "explicitDirectTurnOwned": False,
            },
            "previous_focus": {
                "activeReferentId": "self_update_current",
                "activeReferentLabel": "self update",
                "activeReferentClass": "self_update_awareness",
                "activeReferentKind": "self_state",
                "linkedBoundaryIds": [],
                "linkedProposalIds": [],
                "summary": "Active referent: self update.",
            },
            "prefilter_signals": {
                **sample_input()["prefilter_signals"],
                "proposalQuestion": False,
                "selfUpdateQuestion": False,
                "mixedPlanningFollowup": True,
                "proposalAliasMatched": False,
            },
            "current_bound_proposal": {
                "proposalId": "",
                "proposalInstanceId": "",
                "gapId": "",
                "title": "",
                "summary": "",
                "approvalBoundary": "",
            },
            "proposal_continuation_resolution": {
                "available": False,
                "resolutionClass": "",
                "matchedProposalId": "",
                "matchedProposalInstanceId": "",
                "targetLabel": "",
                "targetSummary": "",
                "confidence": 0.0,
                "fallbackUsed": False,
            },
        },
    )
    expect(self_update_mixed["interpretation_family"] == "self_update_awareness", "self-update mixed follow-up should stay self-update", failures)

    same_self = judge.finalize_decision(
        {
            "interpretation_family": "same_self_followup",
            "reasoning_summary": "The prompt is asking ME-ANNA to clarify her own prior speech in first person.",
            "mismatch_reasons": [],
            "confidence": 0.79,
            "defer_to_direct_turn": False,
            "followup_carry_allowed": True,
        },
        {**sample_input(), "prompt_text": "what did you mean there?"},
    )
    expect(same_self["interpretation_family"] == "same_self_followup", "same-self follow-up should survive validation", failures)

    deferred = judge.finalize_decision(
        {
            "interpretation_family": "route_inherit",
            "reasoning_summary": "The prompt clearly shifts into a non-self/world task, so direct-turn should own it instead of current carry.",
            "mismatch_reasons": [],
            "confidence": 0.88,
            "defer_to_direct_turn": True,
            "followup_carry_allowed": False,
        },
        {
            **sample_input(),
            "prompt_text": "what is 2+2?",
            "direct_turn": {
                "interpretationClass": "ordinary_execute",
                "mainDirectTurnClass": "ordinary_execute",
                "controllerTruthFamilyClass": "",
                "selfAnswerSurfaceClass": "none",
                "activeReferentId": "",
                "activeReferentKind": "",
                "clearWinner": True,
                "needsClarification": False,
                "fallbackUsed": False,
            },
            "prefilter_signals": {
                **sample_input()["prefilter_signals"],
                "proposalQuestion": False,
                "mixedPlanningFollowup": False,
                "proposalAliasMatched": False,
            },
        },
    )
    expect(deferred["interpretation_family"] == "route_inherit", "defer-to-direct-turn should force route_inherit", failures)
    expect(not deferred["followup_carry_allowed"], "defer-to-direct-turn should disable followup carry", failures)

    if failures:
        raise SystemExit("FAIL self_routing_shadow_judge_selftest\n- " + "\n- ".join(failures))
    print("PASS self_routing_shadow_judge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
