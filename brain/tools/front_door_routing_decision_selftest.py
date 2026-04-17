#!/usr/bin/env python3
"""Focused selftest for front-door routing orchestration."""

from __future__ import annotations

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    ingress = {
        "available": True,
        "acts": [
            {
                "actId": "a1",
                "actClass": "followup_reference",
                "targetDomain": "recent_context",
                "referentNeed": "recent_context",
                "requiredJudges": ["recent_context_referent"],
            },
            {
                "actId": "a2",
                "actClass": "doctrine_assignment",
                "targetDomain": "doctrine",
                "referentNeed": "none",
                "operatorOverrideRequested": True,
                "requiredJudges": ["operator_sovereignty"],
                "requiredWriter": "self_doctrine_identity",
            },
        ],
        "summary": "mixed recent-context callback plus doctrine assignment",
    }
    recent = {
        "available": True,
        "chosenReferent": {
            "referentClass": "assistant_list_item",
            "referentId": "turn-prev:bullet:3",
            "referentLabel": "check whether me-anna has any direct attested cuneiform parallel",
        },
        "confidence": 0.92,
        "ambiguityFlag": False,
        "rationaleShort": "Recent context clearly points to bullet 3.",
    }
    operator = {
        "available": True,
        "operatorOverrideContract": {
            "overrideType": "operator_sovereign_doctrine",
            "targetDomain": "doctrine",
            "mustExecute": True,
            "writerKey": "self_doctrine_identity",
        },
        "summary": "Real sovereign doctrine write detected.",
    }
    recall = {
        "recallQueryClass": "durable_semantic",
        "shouldBindRecall": True,
        "historyRecallFallbackAllowed": False,
        "recallIntentSummary": "Heuristic raw recall classification before front-door correction.",
    }

    decision = core.build_front_door_routing_decision(
        "yes, do point 3 for me. remember this, this is who you are",
        ingress,
        recent,
        operator,
        recall,
    )
    expect(core.coerce_text(decision.get("primaryPathClass")) == "operator_sovereign_doctrine", "sovereign doctrine should outrank recent-context callback as the primary front-door path", failures)
    required = core.coerce_string_list(decision.get("requiredJudges"), max_items=12)
    expect("direct_turn_semantic" in required, "front-door routing should still require direct-turn semantic interpretation", failures)
    expect("recall_intent" in required, "front-door routing should still require recall intent", failures)
    expect("self_routing_shadow" in required, "front-door routing should still require self-routing shadow", failures)
    judge_routing = decision.get("judgeRouting") if isinstance(decision.get("judgeRouting"), dict) else {}
    reply_choice_route = judge_routing.get("reply_choice_target") if isinstance(judge_routing.get("reply_choice_target"), dict) else {}
    proposal_route = judge_routing.get("proposal_continuation_target") if isinstance(judge_routing.get("proposal_continuation_target"), dict) else {}
    expect(core.coerce_text(reply_choice_route.get("mode")) == "constrained", "mixed doctrine + recent-context should keep reply-choice constrained under the front door", failures)
    expect(core.coerce_text(proposal_route.get("mode")) == "disabled", "mixed doctrine + recent-context should suppress proposal continuation binding", failures)
    adjusted_recall = decision.get("recallReview") if isinstance(decision.get("recallReview"), dict) else {}
    expect(core.coerce_text(adjusted_recall.get("recallQueryClass")) == "controller_truth_only", "front-door doctrine ownership should override accidental recall binding", failures)

    if failures:
        raise SystemExit("FAIL front_door_routing_decision_selftest\n- " + "\n- ".join(failures))
    print("PASS front_door_routing_decision_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
