#!/usr/bin/env python3
from __future__ import annotations

import me_anna_kernel_validators as validators
import me_anna_ctl_core as core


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

    surface_alias_ok = validators.validate_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "operator_context",
            "inventoryId": "canonical_self_inventory_live",
            "contextInventoryId": "current_operator_context_inventory_live",
            "requiredSurfaceClass": "current_operator_context_truth",
            "finalAnswerOwnerSurface": "current_operator_context",
            "controllerTruthQuerySubtype": "operator_relationship_query",
            "candidateVisibleAnswer": "You are my operator, and I am ME-ANNA.",
            "answerClaimLedger": [
                {
                    "claimId": "relationship",
                    "claimText": "You are my operator, and I am ME-ANNA.",
                    "supportingFactIds": ["current_operator_context_inventory:operator_relationship"],
                    "status": "supported",
                }
            ],
        },
        {"facts": [], "excludedFacts": [], "unresolvedRequests": []},
        {"inventoryId": "canonical_self_inventory_live", "contextInventoryId": "current_operator_context_inventory_live"},
    )
    require(
        "operator_context_wrong_required_surface:current_operator_context_truth" not in surface_alias_ok.get("issues", []),
        "current_operator_context_truth must normalize to current_operator_context before validation",
    )
    singular_surface_alias_ok = validators.validate_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "operator_context",
            "inventoryId": "canonical_self_inventory_live",
            "contextInventoryId": "current_operator_context_inventory_live",
            "requiredSurfaceClass": "current_operator_truth_surface",
            "finalAnswerOwnerSurface": "current_operator_context",
            "controllerTruthQuerySubtype": "operator_relationship_query",
            "candidateVisibleAnswer": "The current operator relationship is bounded evidence.",
            "answerClaimLedger": [
                {
                    "claimId": "relationship",
                    "claimText": "The current operator relationship is bounded evidence.",
                    "supportingFactIds": ["current_operator_context_inventory:operator_relationship"],
                    "status": "supported",
                }
            ],
        },
        {
            "facts": [
                {
                    "factId": "current_operator_context_inventory:operator_relationship",
                    "sourceRole": "controller",
                    "sourceSurface": "current_operator_context_inventory",
                    "text": "relationship evidence",
                }
            ],
            "excludedFacts": [],
            "unresolvedRequests": [],
        },
        {"inventoryId": "canonical_self_inventory_live", "contextInventoryId": "current_operator_context_inventory_live"},
    )
    require(
        singular_surface_alias_ok.get("status") == "PASS",
        "current_operator_truth_surface must normalize to current_operator_context before validation",
    )

    contract = core.enforce_turn_understanding_contract_consistency(
        {
            "available": True,
            "turnId": "turn-context-inventory-preservation",
            "contractId": "contract-context-inventory-preservation",
            "semanticFamily": "operator_context",
            "inventoryId": "canonical_self_inventory_live",
            "contextInventoryId": "current_operator_context_inventory_live",
            "frameSource": "main_ctl_shadow_authoritative",
            "controllerTruthQuerySubtype": "pending_operator_directive_query",
            "answerSeed": {
                "requiredSurfaceClass": "current_operator_context",
                "requiredSubtype": "pending_operator_directive_query",
                "candidateVisibleAnswer": "Pending directive.",
            },
        }
    )
    require(
        core.coerce_text(contract.get("inventoryId")) == "canonical_self_inventory_live",
        "turn understanding normalization must preserve inventoryId",
    )
    require(
        core.coerce_text(contract.get("contextInventoryId")) == "current_operator_context_inventory_live",
        "turn understanding normalization must preserve contextInventoryId",
    )
    active_candidate_reply = core.main_ctl_controller_truth_candidate_reply_only(
        {
            "turnUnderstandingContract": {
                "available": True,
                "turnId": "turn-active-directive-slot-scope",
                "contractId": "contract-active-directive-slot-scope",
                "semanticFamily": "operator_context",
                "frameSource": "main_ctl_shadow_authoritative",
                "controllerTruthQuerySubtype": "active_operator_directive_query",
                "answerSeed": {
                    "requiredSurfaceClass": "current_operator_context",
                    "requiredSubtype": "active_operator_directive_query",
                    "candidateVisibleAnswer": "Active directive. Pending directive. Runtime policy.",
                },
            },
            "currentOperatorContextInventory": {
                "contextInventoryId": "current_operator_context_inventory_live",
                "directives": {
                    "activeSummaryCurrent": [
                        {"currentSummary": "Active directive only."}
                    ],
                    "pendingCurrent": [
                        {"currentSummary": "Pending directive must not leak."}
                    ],
                    "runtimePolicySummaryCurrent": [
                        {"currentSummary": "Runtime policy must not leak."}
                    ],
                },
            },
        }
    )
    require(
        active_candidate_reply == "Active directive. Pending directive. Runtime policy.",
        "validated Main/CTL operator-context candidate must win when present",
    )
    active_scoped_reply = core.main_ctl_controller_truth_candidate_reply_only(
        {
            "turnUnderstandingContract": {
                "available": True,
                "turnId": "turn-active-directive-slot-scope",
                "contractId": "contract-active-directive-slot-scope",
                "semanticFamily": "operator_context",
                "frameSource": "main_ctl_shadow_authoritative",
                "controllerTruthQuerySubtype": "active_operator_directive_query",
                "answerSeed": {
                    "requiredSurfaceClass": "current_operator_context",
                    "requiredSubtype": "active_operator_directive_query",
                    "candidateVisibleAnswer": "",
                },
            },
            "currentOperatorContextInventory": {
                "contextInventoryId": "current_operator_context_inventory_live",
                "directives": {
                    "activeSummaryCurrent": [
                        {"currentSummary": "Active directive only."}
                    ],
                    "pendingCurrent": [
                        {"currentSummary": "Pending directive must not leak."}
                    ],
                    "runtimePolicySummaryCurrent": [
                        {"currentSummary": "Runtime policy must not leak."}
                    ],
                },
            },
        }
    )
    require(active_scoped_reply == "Active directive only.", "active directive fallback must render only the active directive slot")

    print("PASS operator_context_validator_selftest")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        raise SystemExit(f"FAIL operator_context_validator_selftest\n- {exc}")
