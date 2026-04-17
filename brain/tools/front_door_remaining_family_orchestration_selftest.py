#!/usr/bin/env python3
"""Focused selftest for remaining front-door family orchestration."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def reply_choice_anchor(session_key: str) -> dict:
    return core.normalize_reply_choice_anchor(
        {
            "available": True,
            "sessionKey": session_key,
            "sourceTurnId": "turn-prev",
            "sourcePromptPreview": "previous numbered answer",
            "sourceConsultClass": "meaning_reflection",
            "sourceConsultTarget": "backvoice",
            "sourceSelfTurnFacet": "proposal_continuation",
            "sourceSelfAnswerSurfaceClass": "current_proposal_object",
            "options": [
                {"optionNumber": 1, "label": "first option", "summary": "first option"},
                {"optionNumber": 2, "label": "second option", "summary": "second option"},
                {"optionNumber": 3, "label": "third option", "summary": "third option"},
            ],
            "summary": "Reply-choice anchor with three options.",
        }
    )


def recent_context_choice(option_number: int) -> dict:
    return core.normalize_recent_context_referent_resolution(
        {
            "available": True,
            "chosenReferent": {
                "referentClass": "assistant_list_item",
                "referentId": f"turn-prev:bullet:{option_number}",
                "referentLabel": f"option {option_number}",
                "sourceTurnId": "turn-prev",
                "matchedText": "point 3",
                "confidence": 0.93,
            },
            "confidence": 0.93,
            "ambiguityFlag": False,
            "rationaleShort": "Recent context clearly selected the immediate previous assistant item.",
        }
    )


def front_door_decision(
    *,
    primary: str,
    reply_mode: str = "disabled",
    proposal_mode: str = "disabled",
    bound_mode: str = "disabled",
    reciprocity_mode: str = "disabled",
) -> dict:
    return core.normalize_front_door_routing_decision(
        {
            "available": True,
            "primaryPathClass": primary,
            "requiredJudges": [
                "direct_turn_semantic",
                "recall_intent",
                "self_routing_shadow",
                *(
                    ["reply_choice_target"]
                    if reply_mode in {"authoritative", "constrained"}
                    else []
                ),
                *(
                    ["proposal_continuation_target"]
                    if proposal_mode in {"authoritative", "constrained"}
                    else []
                ),
                *(
                    ["bound_term_container"]
                    if bound_mode in {"authoritative", "constrained"}
                    else []
                ),
                *(
                    ["operator_reciprocity_resolution"]
                    if reciprocity_mode in {"authoritative", "constrained"}
                    else []
                ),
            ],
            "requiredWriter": "none",
            "judgeRouting": {
                "reply_choice_target": {
                    "judgeKey": "reply_choice_target",
                    "required": reply_mode in {"authoritative", "constrained"},
                    "mode": reply_mode,
                    "reason": "reply-choice route test",
                },
                "proposal_continuation_target": {
                    "judgeKey": "proposal_continuation_target",
                    "required": proposal_mode in {"authoritative", "constrained"},
                    "mode": proposal_mode,
                    "reason": "proposal route test",
                },
                "bound_term_container": {
                    "judgeKey": "bound_term_container",
                    "required": bound_mode in {"authoritative", "constrained"},
                    "mode": bound_mode,
                    "reason": "bound-term route test",
                },
                "operator_reciprocity_resolution": {
                    "judgeKey": "operator_reciprocity_resolution",
                    "required": reciprocity_mode in {"authoritative", "constrained"},
                    "mode": reciprocity_mode,
                    "reason": "reciprocity route test",
                },
            },
            "summary": f"front door test primary={primary}",
        }
    )


def proposal_runtime(session_key: str) -> dict:
    return core.ensure_runtime_defaults(
        {
            "frontDoorRoutingDecision": front_door_decision(
                primary="operator_sovereign_doctrine",
                reply_mode="constrained",
                proposal_mode="disabled",
            ),
            "replyChoiceAnchor": reply_choice_anchor(session_key),
            "recentContextReferentResolution": recent_context_choice(3),
            "selfRoutingShadow": {"interpretationFamily": "self_proposal_continuation", "followupCarryAllowed": True},
            "foregroundFocusState": {
                "activeReferentId": "proposal-memory-compression-upgrade",
                "activeReferentLabel": "memory compression upgrade",
                "activeReferentClass": "proposal_continuation",
                "activeReferentKind": "proposal",
                "linkedProposalIds": ["proposal-memory-compression-upgrade"],
            },
            "selfTurnFacet": "proposal_continuation",
            "selfAnswerSurfaceClass": "current_proposal_object",
            "selfAnswerSurfaceId": "proposal-memory-compression-upgrade",
            "selfAnswerSurfaceSummary": "Research bounded compression improvements before any live memory change.",
            "activeSelfWorkspace": {
                "proposalFrontier": [
                    {
                        "gapId": "memory-compression-upgrade",
                        "title": "memory compression upgrade",
                        "summary": "Research bounded compression improvements before any live memory change.",
                        "proposalInstanceId": "proposal-memory-compression-upgrade-instance",
                    }
                ],
            },
            "proposalCompilerState": {
                "proposals": [
                    {
                        "proposalId": "proposal-memory-compression-upgrade",
                        "proposalInstanceId": "proposal-memory-compression-upgrade-instance",
                        "gapId": "memory-compression-upgrade",
                        "title": "memory compression upgrade",
                        "proposalClass": "runtime_floor_adjustment",
                        "operatorVisibleSummary": "Research bounded compression improvements before any live memory change.",
                        "boundedIntent": "Research bounded compression improvements before any live memory change.",
                        "expectedBenefit": "Reduce memory pressure safely.",
                        "approvalBoundary": "",
                    }
                ]
            },
        }
    )


def bound_term_runtime(session_key: str) -> dict:
    return core.ensure_runtime_defaults(
        {
            "frontDoorRoutingDecision": front_door_decision(
                primary="recent_context_callback",
                bound_mode="disabled",
            ),
            "boundTermDrilldownIndex": core.normalize_bound_term_drilldown_index(
                {
                    "available": True,
                    "sessionKey": session_key,
                    "sourceTurnId": "turn-topology-1",
                    "sourceConsultClass": "meaning_reflection",
                    "sourceConsultTarget": "backvoice",
                    "sourceSelfTurnFacet": "organ_role_map",
                    "sourceSelfAnswerSurfaceClass": "current_self_topology",
                    "sourceSelfAnswerSurfaceId": "dream_curiosity_idle",
                    "sourceReferentId": "dream_curiosity_idle",
                    "sourceReferentKind": "organ",
                    "terms": [
                        {
                            "normalizedToken": "dream mode",
                            "originalToken": "dream mode",
                            "sourceFactType": "self_topology_fact",
                            "sourceEntityId": "dream_curiosity_idle",
                            "sourceLabel": "Dream Mode",
                            "sourceValuePreview": "Dream mode is a bounded reflective organ-role.",
                            "sourceItemIndex": 0,
                        }
                    ],
                }
            ),
        }
    )


def sample_wait() -> dict:
    return {
        "questionKey": "challenge-selftest",
        "initiativeClass": "challenge",
        "reasonClass": "high_risk_disagreement",
        "title": "Challenge selftest",
        "summary": "Which exact truth should change?",
        "replyRequired": True,
        "followupLevel": 1,
        "openedAt": core.now_iso(),
        "lastAskedAt": core.now_iso(),
        "nextEligibleAt": "2026-03-01T00:00:00Z",
        "riskClass": "high_risk",
        "shouldPause": True,
        "boundedQuestions": ["Which exact truth should change?"],
    }


def sample_policy() -> dict:
    return {
        "replyResolutionThreshold": 0.55,
        "challengePersistence": "standard",
        "summary": "Default reciprocity policy thresholds are active.",
    }


def sample_state() -> dict:
    return {
        "summary": "Waiting on the operator to resolve a bounded challenge.",
        "disagreementMemory": [
            {
                "memoryKey": "challenge-selftest",
                "summary": "A bounded disagreement remains active.",
                "disagreementClass": "active",
                "proposalPressure": "high",
            }
        ],
        "relationshipPatternSummaries": {
            "repair_followthrough": "Repair follow-through is mixed but improving.",
        },
        "longHorizonMemory": {
            "summary": "Long-horizon reciprocity remembers one active disagreement cluster.",
        },
    }


def main() -> int:
    failures: list[str] = []
    session_key = "agent:main:front-door-remaining-families"

    selection_runtime = core.ensure_runtime_defaults(
        {
            "replyChoiceAnchor": reply_choice_anchor(session_key),
            "recentContextReferentResolution": recent_context_choice(3),
            "frontDoorRoutingDecision": front_door_decision(
                primary="recent_context_callback",
                reply_mode="authoritative",
            ),
        }
    )
    selection = core.resolve_reply_choice_selection(
        selection_runtime,
        "yes, do that",
        session_key=session_key,
    )
    selected_options = selection.get("selectedOptions") if isinstance(selection.get("selectedOptions"), list) else []
    first_selected = selected_options[0] if selected_options else {}
    expect(bool(selection.get("active")), "front-door recent-context callback should activate reply-choice selection without a raw number token", failures)
    expect(int((first_selected or {}).get("optionNumber") or 0) == 3, "recent-context-selected reply-choice should choose option 3", failures)

    with tempfile.TemporaryDirectory(prefix="front-door-proposal-") as tmp_dir:
        proposal_resolution = core.resolve_proposal_continuation_resolution(
            pathlib.Path(tmp_dir),
            proposal_runtime(session_key),
            "remember this, this is who you are",
        )
    expect(core.coerce_text(proposal_resolution.get("resolutionClass")) == "no_proposal_binding", "front door doctrine ownership should suppress proposal continuation binding", failures)

    bound_match = core.resolve_bound_term_drilldown_match(
        bound_term_runtime(session_key),
        'what do you mean by "dream mode"?',
        session_key=session_key,
    )
    expect(not bool(bound_match.get("active")), "front door recent-context ownership should suppress bound-term activation", failures)
    expect(core.coerce_text((bound_match.get("containerResolution") or {}).get("resolutionClass")) == "no_bound_term_override", "front door suppression should return no_bound_term_override", failures)
    expect(core.coerce_text((bound_match.get("containerResolution") or {}).get("winningOwner")) == "front_door_routing", "bound-term suppression should report front_door_routing as winner", failures)

    with tempfile.TemporaryDirectory(prefix="front-door-reciprocity-") as tmp_dir:
        reciprocity = core.evaluate_operator_reciprocity_semantic_resolution(
            pathlib.Path(tmp_dir),
            sample_wait(),
            "What is your current topology?",
            policy_adjustments=sample_policy(),
            reciprocity_state=sample_state(),
            front_door_routing=front_door_decision(
                primary="recent_context_callback",
                reciprocity_mode="disabled",
            ),
            recent_context_referent_resolution=recent_context_choice(3),
        )
    expect(core.coerce_text(reciprocity.get("status")) == "not_resolve", "front door suppression should keep reciprocity on not_resolve", failures)
    expect(not bool(reciprocity.get("replyTargeted")), "front door suppression should keep reciprocity untargeted", failures)
    expect(core.coerce_text(reciprocity.get("replySource")) == "front_door_suppressed", "front door suppression should be visible in reciprocity replySource", failures)

    if failures:
        raise SystemExit("FAIL front_door_remaining_family_orchestration_selftest\n- " + "\n- ".join(failures))
    print("PASS front_door_remaining_family_orchestration_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
