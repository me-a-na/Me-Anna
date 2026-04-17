#!/usr/bin/env python3
"""Focused selftest for self-routing obeying front-door recent-context ownership."""

from __future__ import annotations

import me_anna_self_unification as su


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    shadow = su.build_self_routing_shadow(
        "yes, do point 3 for me",
        {"routeFrame": {"primary_family": "awareness_self"}},
        {"summary": "identity/name-meaning conversation is active"},
        {"activeReferentId": "me_anna_identity_current", "activeReferentClass": "identity_doctrine"},
        {"sameSelfStatus": "whole", "summary": "ME-ANNA remains one organism."},
        direct_turn_interpretation={},
        self_topic_anchor={},
        reply_choice_selection={},
        bound_term_match={},
        self_turn_carry_context={},
        proposal_continuation_resolution={},
        front_door_routing={
            "primaryPathClass": "recent_context_callback",
            "requiredJudges": ["recent_context_referent", "direct_turn_semantic", "self_routing_shadow"],
            "requiredWriter": "none",
            "suppressedLegacyFamilies": ["legacy_reply_choice_number_only"],
            "summary": "front door owns recent-context callback",
        },
        recent_context_referent_resolution={
            "chosenReferent": {
                "referentClass": "assistant_list_item",
                "referentId": "turn-prev:bullet:3",
                "referentLabel": "check whether me-anna has any direct attested cuneiform parallel",
            },
            "confidence": 0.91,
            "ambiguityFlag": False,
        },
        operator_sovereignty_decision={},
        ingress_understanding={
            "acts": [
                {
                    "actClass": "followup_reference",
                    "targetDomain": "recent_context",
                    "referentNeed": "recent_context",
                }
            ]
        },
    )
    expect(su.coerce_text(shadow.get("interpretationFamily")) == "route_inherit", "front-door recent-context callback should keep self-routing on route_inherit", failures)
    expect(su.coerce_text(shadow.get("winningOwner")) == "front_door_routing", "front-door guard should become the winning owner for this case", failures)

    if failures:
        raise SystemExit("FAIL self_routing_front_door_guard_selftest\n- " + "\n- ".join(failures))
    print("PASS self_routing_front_door_guard_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
