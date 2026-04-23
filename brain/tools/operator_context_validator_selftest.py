#!/usr/bin/env python3
from __future__ import annotations

import me_anna_kernel_validators as validators


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    relationship_bad = validators.validate_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "operator_relationship",
            "inventoryId": "canonical_self_inventory_live",
            "finalAnswerOwnerSurface": "canonical_self_inventory",
            "candidateVisibleAnswer": "We are in a stable operator relationship.",
            "answerClaimLedger": [],
        },
        {"facts": [], "excludedFacts": [], "unresolvedRequests": []},
        {"inventoryId": "canonical_self_inventory_live", "contextInventoryId": "current_operator_context_inventory_live"},
    )
    require("operator_relationship_misbound_to_canonical_self_inventory" in relationship_bad.get("issues", []), "relationship misbinding must fail",)

    context_bad = validators.validate_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "operator_context",
            "inventoryId": "canonical_self_inventory_live",
            "requiredSurfaceClass": "current_self_runtime",
            "finalAnswerOwnerSurface": "current_self_runtime",
            "candidateVisibleAnswer": "Active runtime policy overrides are present.",
            "answerClaimLedger": [],
        },
        {"facts": [], "excludedFacts": [], "unresolvedRequests": []},
        {"inventoryId": "canonical_self_inventory_live", "contextInventoryId": "current_operator_context_inventory_live"},
    )
    issues = context_bad.get("issues", [])
    require("operator_context_missing_contextInventoryId" in issues, "operator-context decision without contextInventoryId must fail")
    require("operator_context_misbound_to_current_self_runtime" in issues, "operator-context runtime misbinding must fail")
    require("operator_context_required_surface_is_current_self_runtime" in issues, "operator-context required surface misbinding must fail")

    subtype_bad = validators.validate_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "operator_context",
            "inventoryId": "canonical_self_inventory_live",
            "contextInventoryId": "wrong_context_inventory",
            "requiredSurfaceClass": "current_operator_context",
            "finalAnswerOwnerSurface": "current_operator_context",
            "controllerTruthQuerySubtype": "none",
            "candidateVisibleAnswer": "Some directive is active.",
            "answerClaimLedger": [],
        },
        {"facts": [], "excludedFacts": [], "unresolvedRequests": []},
        {"inventoryId": "canonical_self_inventory_live", "contextInventoryId": "current_operator_context_inventory_live"},
    )
    subtype_issues = subtype_bad.get("issues", [])
    require("context_inventory_mismatch_against_base_deck" in subtype_issues, "context inventory mismatch must fail")
    require("operator_context_missing_or_invalid_query_subtype" in subtype_issues, "operator-context subtype must be required")

    print("PASS operator_context_validator_selftest")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        raise SystemExit(f"FAIL operator_context_validator_selftest\n- {exc}")
