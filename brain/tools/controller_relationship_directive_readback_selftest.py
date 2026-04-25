#!/usr/bin/env python3
"""Focused selftest for controller use of promoted relationship/directive facts."""

from __future__ import annotations

import me_anna_ctl_core


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    promoted_runtime = {
        "identityDoctrinePromotedFactsState": {
            "available": True,
            "facts": [
                {
                    "factId": "relationship:operator_current",
                    "promotionSlot": "relationship:operator_current",
                    "factClass": "relationship_fact",
                    "summary": "We are in a stable operator relationship grounded by reciprocity and clean delivery.",
                    "value": "We are in a stable operator relationship grounded by reciprocity and clean delivery.",
                    "sourceClass": "operator_relationship_state",
                    "sourceSpeakerRole": "controller",
                    "current": True,
                },
                {
                    "factId": "directive:pending_operator_current",
                    "promotionSlot": "directive:pending_operator_current",
                    "factClass": "directive_fact",
                    "summary": "Wait for explicit operator confirmation before sending contact outside the current thread.",
                    "value": "Wait for explicit operator confirmation before sending contact outside the current thread.",
                    "sourceClass": "operator_directives_state",
                    "sourceSpeakerRole": "operator",
                    "current": True,
                },
                {
                    "factId": "directive:active_summary_current",
                    "promotionSlot": "directive:active_summary_current",
                    "factClass": "directive_fact",
                    "summary": "reply_style: Use short direct replies and keep the answer bounded.",
                    "value": "reply_style: Use short direct replies and keep the answer bounded.",
                    "sourceClass": "operator_directives_state",
                    "sourceSpeakerRole": "operator",
                    "current": True,
                },
                {
                    "factId": "directive:runtime_policy_summary_current",
                    "promotionSlot": "directive:runtime_policy_summary_current",
                    "factClass": "directive_fact",
                    "summary": "Active runtime policy overrides: runtime:general: Allow bounded xhigh reasoning for controller-owned proof turns.",
                    "value": "Active runtime policy overrides: runtime:general: Allow bounded xhigh reasoning for controller-owned proof turns.",
                    "sourceClass": "runtime_policy_overrides_state",
                    "sourceSpeakerRole": "controller",
                    "current": True,
                },
            ],
        },
        "operatorRelationshipState": {
            "available": True,
            "posture": "strained",
            "summary": "Fallback relationship summary that should not win when a promoted fact exists.",
        },
        "operatorDirectivesState": {
            "available": True,
            "directives": [
                {
                    "directiveId": "directive-pending-1",
                    "status": "pending_confirmation",
                    "domain": "contact_initiation",
                    "subjectKey": "contact:operator",
                    "canonicalRestatement": "Fallback pending directive summary that should not win.",
                    "summary": "Fallback pending directive summary that should not win.",
                },
                {
                    "directiveId": "directive-active-1",
                    "status": "active",
                    "domain": "reply_style",
                    "subjectKey": "reply:operator",
                    "summary": "Fallback active directive summary that should not win.",
                },
            ],
            "pendingDirective": {
                "directiveId": "directive-pending-1",
                "canonicalRestatement": "Fallback pending directive summary that should not win.",
                "summary": "Fallback pending directive summary that should not win.",
                "domain": "contact_initiation",
                "subjectKey": "contact:operator",
            },
            "activeDirectives": [
                {
                    "directiveId": "directive-active-1",
                    "status": "active",
                    "domain": "reply_style",
                    "subjectKey": "reply:operator",
                    "summary": "Fallback active directive summary that should not win.",
                }
            ],
            "summary": "Fallback active directive summary that should not win.",
        },
        "operatorDirectiveRuntimePolicy": {
            "active": True,
            "summary": "Fallback runtime policy summary that should not win.",
        },
        "runtimePolicyOverridesState": {
            "available": True,
            "activeOverrides": [
                {
                    "overrideId": "override-1",
                    "status": "active",
                    "subjectKey": "runtime:general",
                    "summary": "Fallback runtime policy summary that should not win.",
                }
            ],
            "summary": "Fallback runtime policy summary that should not win.",
        },
    }

    relationship = me_anna_ctl_core.build_promoted_controller_memory_readback(
        promoted_runtime,
        readback_kind="operator_relationship",
    )
    require("stable operator relationship" in str(relationship.get("replyText") or ""), "controller relationship readback should prefer promoted fact")

    pending = me_anna_ctl_core.build_promoted_controller_memory_readback(
        promoted_runtime,
        readback_kind="pending_operator_directive",
    )
    require("explicit operator confirmation" in str(pending.get("replyText") or ""), "controller pending directive readback should prefer promoted fact")

    active = me_anna_ctl_core.build_promoted_controller_memory_readback(
        promoted_runtime,
        readback_kind="active_operator_directives",
    )
    require("reply_style" in str(active.get("replyText") or ""), "controller active-directive readback should prefer promoted fact")

    runtime_policy = me_anna_ctl_core.build_promoted_controller_memory_readback(
        promoted_runtime,
        readback_kind="runtime_policy_override",
    )
    require("runtime:general" in str(runtime_policy.get("replyText") or ""), "controller runtime-policy readback should prefer promoted fact")
    require(
        me_anna_ctl_core.controller_truth_surface_known("current_operator_context"),
        "current_operator_context must be accepted as a registered controller truth surface",
    )
    long_context_summary = "Active operator directives: " + " / ".join(
        f"directive_{index}: keep controller truth bounded and explicit"
        for index in range(1, 12)
    )
    preferred_context = me_anna_ctl_core.build_preferred_current_operator_context_answer(
        {
            "ordinaryTurnAnswerBinding": {
                "answerBindingMode": "current_operator_context",
                "boundCurrentFacts": [
                    {
                        "factType": "operator_context_fact",
                        "entityId": "active_operator_directives_current",
                        "entityLabel": "Active operator directives",
                        "summary": long_context_summary,
                        "factValueSummary": long_context_summary,
                    }
                ],
            }
        }
    )
    require(
        "..." not in str(preferred_context.get("summary") or ""),
        "preferred operator-context summaries must not be clipped into ellipsis residue",
    )
    long_promoted_runtime = {
        "identityDoctrinePromotedFactsState": {
            "available": True,
            "facts": [
                {
                    "factId": "directive:active_summary_current",
                    "promotionSlot": "directive:active_summary_current",
                    "factClass": "directive_fact",
                    "summary": long_context_summary,
                    "value": long_context_summary,
                    "sourceClass": "operator_directives_state",
                    "sourceSpeakerRole": "operator",
                    "current": True,
                    "confidence": 0.99,
                }
            ],
        },
        "turnUnderstandingContract": {
            "controllerTruthQuerySubtype": "active_operator_directive_query",
            "answerSeed": {
                "requiredSubtype": "active_operator_directive_query",
                "requiredSurfaceClass": "current_operator_context",
                "requiredSurfaceId": "active_operator_directives_current",
            },
        },
    }
    long_bound_facts = me_anna_ctl_core.bound_current_operator_context_facts(long_promoted_runtime)
    require(long_bound_facts, "operator-context bound facts should materialize from promoted facts")
    require(
        "..." not in str(long_bound_facts[0].get("summary") or ""),
        "operator-context bound fact summaries must not be clipped before surface assignment",
    )
    require(
        "..." not in str(long_bound_facts[0].get("factValueSummary") or ""),
        "operator-context bound fact value summaries must not be clipped before surface assignment",
    )

    fallback_runtime = {
        "operatorRelationshipState": {
            "available": True,
            "posture": "repairing",
            "summary": "Fallback controller relationship summary.",
        },
        "operatorDirectivesState": {
            "available": True,
            "directives": [
                {
                    "directiveId": "directive-pending-2",
                    "status": "pending_confirmation",
                    "domain": "reply_style",
                    "subjectKey": "reply:operator",
                    "canonicalRestatement": "Fallback pending directive summary.",
                    "summary": "Fallback pending directive summary.",
                },
                {
                    "directiveId": "directive-active-2",
                    "status": "active",
                    "domain": "reply_style",
                    "subjectKey": "reply:operator",
                    "summary": "reply_style: Fallback active directive summary.",
                },
            ],
            "pendingDirective": {
                "directiveId": "directive-pending-2",
                "canonicalRestatement": "Fallback pending directive summary.",
                "summary": "Fallback pending directive summary.",
                "domain": "reply_style",
                "subjectKey": "reply:operator",
            },
            "activeDirectives": [
                {
                    "directiveId": "directive-active-2",
                    "status": "active",
                    "domain": "reply_style",
                    "subjectKey": "reply:operator",
                    "summary": "reply_style: Fallback active directive summary.",
                }
            ],
            "summary": "reply_style: Fallback active directive summary.",
        },
        "runtimePolicyOverridesState": {
            "available": True,
            "activeOverrides": [
                {
                    "overrideId": "override-2",
                    "status": "active",
                    "subjectKey": "runtime:general",
                    "summary": "Active runtime policy overrides: runtime:general: Fallback runtime policy summary.",
                }
            ],
            "summary": "Active runtime policy overrides: runtime:general: Fallback runtime policy summary.",
        },
    }
    fallback_relationship = me_anna_ctl_core.build_promoted_controller_memory_readback(
        fallback_runtime,
        readback_kind="operator_relationship",
    )
    require("Fallback controller relationship summary." in str(fallback_relationship.get("replyText") or ""), "controller relationship readback should fall back cleanly when no promoted fact exists")
    parked_challenge_relationship = me_anna_ctl_core.build_operator_relationship_runtime(
        {
            "available": True,
            "presenceState": "dormant",
            "silenceClass": "challenge_parked",
            "activeChallenge": {
                "questionKey": "challenge-parked",
                "summary": "A high-risk clarification is parked.",
                "shouldPause": True,
                "nextEligibleAt": "2099-01-01T00:00:00Z",
            },
        },
        {},
        {},
        {
            "operatorRelationshipSummary": "Stale selfModel challenge text must not win.",
        },
    )
    parked_incident = (
        parked_challenge_relationship.get("activeIncident")
        if isinstance(parked_challenge_relationship.get("activeIncident"), dict)
        else {}
    )
    require(
        parked_incident.get("primaryForRelationshipSummary") is False,
        "parked challenge should remain incident evidence, not primary relationship summary",
    )
    require(
        "parked" not in str(parked_challenge_relationship.get("summary") or "").lower(),
        "parked challenge residue must not become the promoted operator relationship summary",
    )
    require(
        "repairing" in str(parked_challenge_relationship.get("summary") or "").lower(),
        "parked challenge should still keep the relationship posture in bounded repair",
    )
    due_challenge_relationship = me_anna_ctl_core.build_operator_relationship_runtime(
        {
            "available": True,
            "presenceState": "active",
            "silenceClass": "",
            "activeChallenge": {
                "questionKey": "challenge-due",
                "summary": "This high-risk challenge incident must not become the entire relationship.",
                "shouldPause": True,
                "nextEligibleAt": "2000-01-01T00:00:00Z",
            },
        },
        {},
        {},
        {},
    )
    due_incident = (
        due_challenge_relationship.get("activeIncident")
        if isinstance(due_challenge_relationship.get("activeIncident"), dict)
        else {}
    )
    require(
        due_incident.get("primaryForRelationshipSummary") is False,
        "due challenge should remain incident evidence, not primary relationship summary",
    )
    require(
        "entire relationship" not in str(due_challenge_relationship.get("summary") or "").lower(),
        "due challenge incident must not become the promoted operator relationship summary",
    )
    require(
        "strained" in str(due_challenge_relationship.get("summary") or "").lower(),
        "due challenge should keep the relationship posture in bounded strain",
    )

    directive_lines = me_anna_ctl_core.render_operator_directive_context_lines(
        promoted_runtime,
        {"turnId": "directive-pending-1"},
    )
    joined_lines = "\n".join(directive_lines)
    require("Wait for explicit operator confirmation before sending contact outside the current thread." in joined_lines, "directive context lines should surface promoted pending directive text")
    require("reply_style: Use short direct replies and keep the answer bounded." in joined_lines, "directive context lines should surface promoted active directive text")
    require("runtime:general: Allow bounded xhigh reasoning for controller-owned proof turns." in joined_lines, "directive context lines should surface promoted runtime-policy text")

    print("PASS controller_relationship_directive_readback_selftest")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        raise SystemExit(f"FAIL controller_relationship_directive_readback_selftest\n- {exc}")
