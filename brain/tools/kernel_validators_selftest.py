#!/usr/bin/env python3
from __future__ import annotations

import json

import me_anna_kernel_validators


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    base_deck = {"prompt": "what is your name?", "inventoryId": "canonical_self_inventory_live"}
    result = me_anna_kernel_validators.validate_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "self_identity",
            "answerClaimLedger": [],
            "candidateVisibleAnswer": "I am ME-ANNA.",
        },
        {"facts": [], "unresolvedRequests": []},
        base_deck,
    )
    require(result["status"] == "FAIL", "self-related decision without inventoryId must fail")
    require("self_related_missing_inventoryId" in result["issues"], "missing inventoryId issue must be present")

    result = me_anna_kernel_validators.validate_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "name_doctrine",
            "inventoryId": "canonical_self_inventory_live",
            "answerClaimLedger": [
                {
                    "claimId": "c1",
                    "claimType": "operator_usage_claim",
                    "claimText": "You call me Anna.",
                    "requiresSourceRole": "operator",
                    "supportingFactIds": ["f1"],
                    "allowedIfUnsupported": False,
                }
            ],
            "candidateVisibleAnswer": "You call me Anna.",
        },
        {"facts": [{"factId": "f1", "sourceRole": "assistant", "sourceSurface": "episodic_archive"}], "unresolvedRequests": []},
        base_deck,
    )
    require(result["status"] == "FAIL", "operator claim with assistant source must fail")
    require(any("claim_source_role_violation" in item for item in result["issues"]), "source-role violation must be present")

    result = me_anna_kernel_validators.validate_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "name_doctrine",
            "inventoryId": "canonical_self_inventory_live",
            "answerClaimLedger": [
                {
                    "claimId": "c_snake",
                    "claimType": "name_doctrine",
                    "claimText": "My name has a current doctrine meaning.",
                    "supportingFactIds": ["canonical_self_inventory:name_meaning"],
                    "inventoryFieldRef": "canonicalName.nameMeaningSummary",
                }
            ],
            "requiredFactsForAnswer": ["canonical_self_inventory:name_meaning"],
            "candidateVisibleAnswer": "My name has a current doctrine meaning.",
            "finalAnswerOwnerSurface": "canonical_self_inventory",
        },
        {
            "facts": [
                {
                    "fact_id": "canonical_self_inventory:name_meaning",
                    "source_role": "controller_self",
                    "source_surface": "canonical_self_inventory",
                    "can_support_operator_said_claim": False,
                }
            ],
            "unresolvedRequests": [],
        },
        base_deck,
        visible_answer="My name has a current doctrine meaning.",
        authoritative=True,
    )
    require(result["status"] == "PASS", "snake_case evidence-deck facts must support Main/CTL claims")

    result = me_anna_kernel_validators.validate_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "self_identity",
            "inventoryId": "canonical_self_inventory_live",
            "answerClaimLedger": [],
            "candidateVisibleAnswer": "what is your name?",
            "finalAnswerOwnerSurface": "legacy_fallback",
        },
        {"facts": [], "unresolvedRequests": []},
        base_deck,
        visible_answer="",
        authoritative=True,
    )
    require(result["status"] == "FAIL", "prompt echo and empty assistantText must fail")
    require("assistantText_empty" in result["issues"], "assistantText_empty must be present")
    require("prompt_echo_fail_closed" in result["issues"], "prompt_echo_fail_closed must be present")
    require(any("local_self_surface_direct_owner" in item for item in result["issues"]), "local self owner issue must be present")

    print(json.dumps({"status": "PASS"}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(json.dumps({"status": "FAIL", "reason": str(exc)}, ensure_ascii=True))
        raise SystemExit(1)
