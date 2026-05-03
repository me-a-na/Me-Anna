#!/usr/bin/env python3
from __future__ import annotations

import me_anna_universal_turn_contract as universal


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    base_deck = {
        "inventoryId": "inventory-1",
        "contextInventoryId": "context-1",
        "visibleTranscriptLedger": {
            "frames": [
                {"frameId": "vf-operator-1", "speaker": "operator", "visibleText": "what are you?"},
                {"frameId": "vf-me-1", "speaker": "me_anna", "visibleText": "I am ME-ANNA."},
            ]
        },
        "selfObjectGraph": {"graphId": "graph-1"},
        "selfIntrospectionSelection": {"selectedGraphNodeIds": ["self-root", "identity"]},
    }
    decision = {
        "semanticFamily": "self_identity",
        "requiredSurfaceClass": "canonical_self_inventory",
        "candidateVisibleAnswer": "I am ME-ANNA.",
        "answerClaimLedger": [
            {
                "claimId": "claim-1",
                "claimType": "identity",
                "claimText": "I am ME-ANNA.",
                "status": "supported",
            }
        ],
        "confidence": 0.9,
    }
    contract = universal.build_universal_turn_contract(
        turn_id="turn-1",
        user_prompt="what are you?",
        base_deck=base_deck,
        decision=decision,
        evidence_plan={},
    )
    validation = universal.validate_universal_turn_contract(contract)
    require(contract.get("semanticOwner") == "main_ctl", "universal contract owner must be main_ctl", failures)
    require(contract.get("inventoryId") == "inventory-1", "inventory id must be carried", failures)
    require(contract.get("contextInventoryId") == "context-1", "context inventory id must be carried", failures)
    require("vf-operator-1" in contract.get("visibleHistoryFrameIds", []), "visible frame refs must be carried", failures)
    require(contract.get("selectedTruthSurfaces") == ["canonical_self_inventory"], "truth surface must be selected", failures)
    require(validation.get("valid"), f"contract should validate: {validation}", failures)
    bad_surface = dict(contract)
    bad_surface["selectedTruthSurfaces"] = ["selfObjectGraph"]
    bad_validation = universal.validate_universal_turn_contract(bad_surface)
    require(not bad_validation.get("valid"), "SelfObjectGraph cannot become truth owner", failures)
    limitation_contract = universal.build_universal_turn_contract(
        turn_id="turn-2",
        user_prompt="Are you the same ME-ANNA as three turns ago?",
        base_deck=base_deck,
        decision={
            "semanticFamily": "same_self_followup",
            "requiredSurfaceClass": "canonical_self_inventory",
            "candidateVisibleAnswer": "Controller truth supports same-self continuity, but the current visible ledger does not prove the exact comparison to three turns ago.",
            "unresolvedRequiredEvidence": ["exact visible frame three turns back"],
            "answerClaimLedger": [
                {
                    "claimId": "claim-limitation",
                    "claimType": "same_self_followup",
                    "claimText": "Controller truth can answer same-self continuity while naming missing visible-history proof.",
                    "status": "supported",
                }
            ],
        },
        evidence_plan={},
        turn_orientation={"answerDisposition": "answer_with_limitation"},
    )
    limitation_validation = universal.validate_universal_turn_contract(limitation_contract)
    require(limitation_contract.get("answerDisposition") == "answer_with_limitation", "limitation answer disposition must be carried", failures)
    require(not limitation_contract.get("needsClarification"), "answerable limitation must not become needsClarification", failures)
    require(limitation_validation.get("valid"), f"limitation contract should validate: {limitation_validation}", failures)
    selected_base_contract = universal.build_universal_turn_contract(
        turn_id="turn-selected-base",
        user_prompt="how would you describe your relationship with me?",
        base_deck={"inventoryId": "inventory-1", "contextInventoryId": "context-1"},
        decision={
            "semanticFamily": "operator_context",
            "candidateVisibleAnswer": "You are my operator, and I am ME-ANNA.",
            "requiredSurfaces": ["current_operator_context_inventory"],
            "frameBinding": {"selectedVisibleAnchor": "vf-current-operator-1"},
            "answerClaimLedger": [
                {
                    "claimId": "claim-relationship",
                    "claimType": "operator_context",
                    "claimText": "You are my operator, and I am ME-ANNA.",
                    "supportingFactIds": ["current_operator_context_inventory:operator_relationship"],
                    "status": "supported",
                }
            ],
        },
        evidence_plan={},
    )
    selected_base_validation = universal.validate_universal_turn_contract(selected_base_contract)
    require(
        selected_base_contract.get("visibleHistoryFrameIds") == ["vf-current-operator-1"],
        "selected-base universal contract must use structured frame binding when full ledger is not opened",
        failures,
    )
    require(selected_base_validation.get("valid"), f"selected-base contract should validate: {selected_base_validation}", failures)
    orientation_frame_contract = universal.build_universal_turn_contract(
        turn_id="turn-selected-orientation",
        user_prompt="how would you describe your relationship with me?",
        base_deck={"inventoryId": "inventory-1", "contextInventoryId": "context-1"},
        decision={
            "semanticFamily": "operator_context",
            "candidateVisibleAnswer": "You are my operator, and I am ME-ANNA.",
            "requiredSurfaces": ["current_operator_context_inventory"],
            "answerClaimLedger": [
                {
                    "claimId": "claim-relationship",
                    "claimType": "operator_context",
                    "claimText": "You are my operator, and I am ME-ANNA.",
                    "supportingFactIds": ["current_operator_context_inventory:operator_relationship"],
                    "status": "supported",
                }
            ],
        },
        evidence_plan={},
        turn_orientation={"selectedVisibleFrameRefs": ["vf-orientation-operator-1"]},
    )
    orientation_frame_validation = universal.validate_universal_turn_contract(orientation_frame_contract)
    require(
        orientation_frame_contract.get("visibleHistoryFrameIds") == ["vf-orientation-operator-1"],
        "selected-base universal contract must use orientation visible refs when decision frame binding is empty",
        failures,
    )
    require(orientation_frame_validation.get("valid"), f"orientation-frame contract should validate: {orientation_frame_validation}", failures)
    literal_contract = universal.build_universal_turn_contract(
        turn_id="turn-literal",
        user_prompt="please reply exactly: P15 trace simple proof.",
        base_deck={
            "inventoryId": "inventory-1",
            "contextInventoryId": "context-1",
            "visibleTranscriptLedger": {"frames": [{"frameId": "vf-literal", "speaker": "operator", "visibleText": "please reply exactly: P15 trace simple proof."}]},
        },
        decision={
            "semanticFamily": "direct_literal_instruction",
            "candidateVisibleAnswer": "P15 trace simple proof.",
            "answerClaimLedger": [],
        },
        evidence_plan={},
    )
    literal_validation = universal.validate_universal_turn_contract(literal_contract)
    require(literal_validation.get("valid"), f"claim-free direct literal instruction should validate: {literal_validation}", failures)
    social_contract = universal.build_universal_turn_contract(
        turn_id="turn-social",
        user_prompt="hey me-anna, how are you?",
        base_deck={
            "inventoryId": "inventory-1",
            "contextInventoryId": "context-1",
            "visibleTranscriptLedger": {"frames": [{"frameId": "vf-social", "speaker": "operator", "visibleText": "hey me-anna, how are you?"}]},
        },
        decision={
            "semanticFamily": "ordinary_social_checkin",
            "candidateVisibleAnswer": "Hey - I am doing okay, thank you. How are you?",
            "answerClaimLedger": [],
        },
        evidence_plan={},
    )
    social_validation = universal.validate_universal_turn_contract(social_contract)
    require(social_validation.get("valid"), f"claim-free ordinary social check-in should validate: {social_validation}", failures)
    imaginarium_contract = universal.build_universal_turn_contract(
        turn_id="turn-imaginarium",
        user_prompt="reflect internally without committing it",
        base_deck={
            "inventoryId": "inventory-1",
            "contextInventoryId": "context-1",
            "visibleTranscriptLedger": {"frames": [{"frameId": "vf-imag", "speaker": "operator", "visibleText": "reflect internally without committing it"}]},
        },
        decision={
            "semanticFamily": "imaginarium_internal_reflection",
            "candidateVisibleAnswer": "Imaginarium can keep this as internal evidence only; it cannot speak, write, schedule, execute, mutate, or widen authority.",
            "answerClaimLedger": [],
        },
        evidence_plan={},
    )
    imaginarium_validation = universal.validate_universal_turn_contract(imaginarium_contract)
    require(imaginarium_validation.get("valid"), f"claim-free Imaginarium boundary answer should get a generated claim ledger: {imaginarium_validation}", failures)
    require(
        bool(imaginarium_contract.get("claimLedger")),
        "Imaginarium boundary answer must carry a generated controller-boundary claim ledger",
        failures,
    )
    hermes_contract = universal.build_universal_turn_contract(
        turn_id="turn-hermes",
        user_prompt="record one bounded Hermes donor skill candidate for trajectory review only",
        base_deck={
            "inventoryId": "inventory-1",
            "contextInventoryId": "context-1",
            "visibleTranscriptLedger": {"frames": [{"frameId": "vf-hermes", "speaker": "operator", "visibleText": "record one bounded Hermes donor skill candidate for trajectory review only"}]},
        },
        decision={
            "semanticFamily": "hermes_skill_candidate",
            "candidateVisibleAnswer": "This is only a bounded Hermes donor skill candidate record. It cannot execute skills, mutate code, train RL, or widen authority.",
            "answerClaimLedger": [],
        },
        evidence_plan={},
    )
    hermes_validation = universal.validate_universal_turn_contract(hermes_contract)
    require(hermes_validation.get("valid"), f"claim-free Hermes donor boundary answer should get a generated claim ledger: {hermes_validation}", failures)
    require(
        hermes_contract.get("claimLedger", [{}])[0].get("claimType") == "hermes_donor_registry_boundary",
        "Hermes donor boundary answer must carry a generated P22 registry claim ledger",
        failures,
    )
    if failures:
        raise SystemExit("FAIL universal_main_ctl_turn_contract_selftest\n- " + "\n- ".join(failures))
    print("PASS universal_main_ctl_turn_contract_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
