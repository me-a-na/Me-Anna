#!/usr/bin/env python3
from __future__ import annotations

import me_anna_main_ctl_semantic_engine as engine


def fact(fact_id: str, text: str) -> engine.EvidenceFact:
    return engine.EvidenceFact(
        fact_id=fact_id,
        fact_kind="organ_authority_profile",
        source_role="controller_truth",
        source_surface="authority_profile",
        source_turn_id=None,
        source_timestamp=None,
        text=text,
        confidence=0.8,
        durability_rank=96,
        recency_rank=10,
        answer_allowed=True,
        can_support_operator_said_claim=False,
    )


def main() -> int:
    base_deck = {
        "prompt": "can Backvoice answer me directly, or only advise you?",
        "turnId": "turn-authority-selected-organ",
        "inventoryId": "canonical_self_inventory_test",
        "contextInventoryId": "current_operator_context_inventory_test",
        "canonicalSelfInventory": {"inventoryId": "canonical_self_inventory_test"},
    }
    evidence_deck = engine.EvidenceDeck(
        turn_id="turn-authority-selected-organ",
        base_deck_ref="turn-authority-selected-organ",
        evidence_requests=[],
        facts=[
            fact("authority_profile:main", "Main/CTL is ME-ANNA's foreground speaker and execution authority."),
            fact("authority_profile:backvoice", "Backvoice may advise internally but cannot speak or commit."),
            fact("authority_profile:11d_learning", "11D may notice and propose learning review items, but it does not speak or commit truth."),
            engine.EvidenceFact(
                fact_id="internal_notice_policy:visibility",
                fact_kind="internal_notice_policy",
                source_role="controller_truth",
                source_surface="internal_notice_policy",
                source_turn_id=None,
                source_timestamp=None,
                text="Internal notices remain internal unless Main/CTL explains them visibly.",
                confidence=0.8,
                durability_rank=90,
                recency_rank=12,
                answer_allowed=True,
                can_support_operator_said_claim=False,
            ),
        ],
        excluded_facts=[],
        unresolved_requests=[],
    )
    decision = engine.build_orientation_backed_main_ctl_decision(
        base_deck,
        evidence_deck,
        {
            "orientationClass": "authority_boundary",
            "answerDisposition": "authority_boundary_answer",
            "selectedOrgans": ["main", "backvoice"],
            "selectedTruthSurfaces": ["authority_profiles"],
        },
    )
    answer = decision.get("candidateVisibleAnswer", "")
    assert decision, "authority-boundary fallback must produce a decision"
    assert "Backvoice cannot answer you directly" in answer, answer
    assert "Backvoice may advise internally but cannot speak or commit" in answer, answer
    assert "11D may notice" not in answer, answer
    assert "authority_profile:backvoice" in decision.get("requiredFactsForAnswer", []), decision
    assert decision.get("finalAnswerOwnerSurface") == "authority_profiles", decision
    validation = engine.validate_decision(
        decision,
        evidence_deck,
        prompt_text=base_deck["prompt"],
        selected_evidence_deck={"openedSurfaceIds": ["authority_profiles"]},
    )
    assert validation.get("status") == "PASS", validation
    model_like = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "operator_context",
            "requiredSurfaceClass": "current operator truth surfaces with controller authority law",
            "requiredSurfaces": ["canonical_self_inventory", "current_operator_context_inventory", "authority_profiles"],
            "requiredFactsForAnswer": ["authority_profile:backvoice", "authority_profile:main"],
            "sourceClaimLaw": {"truthOwner": "current_operator_context_inventory", "supportSurface": "authority_profiles"},
            "answerClaimLedger": [
                {"claimId": "claim_1", "claimText": "Backvoice cannot answer the operator directly.", "supportingFactIds": ["authority_profile:11d_learning"], "status": "supported"},
                {"claimId": "claim_2", "claimText": "Backvoice only advises internally.", "supportingFactIds": ["authority_profile:11d_learning"], "status": "supported"},
                {"claimId": "claim_3", "claimText": "Main/CTL is the foreground speaker.", "supportingFactIds": ["authority_profile:11d_learning"], "status": "supported"},
            ],
            "candidateVisibleAnswer": "Backvoice can only advise internally; Main/CTL speaks outward.",
        },
        base_deck=base_deck,
        evidence_deck=evidence_deck,
    )
    assert model_like.get("semanticFamily") == "authority_boundary", model_like
    assert model_like.get("requiredSurfaceClass") == "authority_profile", model_like
    assert model_like.get("requiredSurfaces") == ["authority_profiles"], model_like
    assert model_like.get("finalAnswerOwnerSurface") == "authority_profiles", model_like
    for claim in model_like.get("answerClaimLedger", []):
        assert "authority_profile:backvoice" in claim.get("supportingFactIds", []), model_like
        assert "authority_profile:main" in claim.get("supportingFactIds", []), model_like
        assert "authority_profile:11d_learning" not in claim.get("supportingFactIds", []), model_like
    model_like_validation = engine.validate_decision(
        model_like,
        evidence_deck,
        prompt_text=base_deck["prompt"],
        selected_evidence_deck={"openedSurfaceIds": ["authority_profiles"]},
    )
    assert model_like_validation.get("status") == "PASS", model_like_validation
    legacy_family = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "authority_boundary_self_runtime",
            "requiredSurfaceClass": "controller_truth_and_canonical_self",
            "requiredSurfaces": ["authority_profiles", "canonical_self_inventory"],
            "requiredFactsForAnswer": ["authority_profile:backvoice", "authority_profile:main"],
            "answerClaimLedger": [
                {"claimId": "claim_1", "claimText": "Backvoice cannot answer directly.", "supportingFactIds": ["canonical_self_inventory:identity"], "status": "supported"},
                {"claimId": "claim_2", "claimText": "Main/CTL speaks outward.", "supportingFactIds": ["canonical_self_inventory:identity"], "status": "supported"},
            ],
            "candidateVisibleAnswer": "Backvoice only advises internally; Main/CTL speaks outward.",
        },
        base_deck=base_deck,
        evidence_deck=evidence_deck,
    )
    assert legacy_family.get("semanticFamily") == "authority_boundary", legacy_family
    assert legacy_family.get("requiredSurfaceClass") == "authority_profile", legacy_family
    assert legacy_family.get("requiredSurfaces") == ["authority_profiles"], legacy_family
    for claim in legacy_family.get("answerClaimLedger", []):
        assert "authority_profile:backvoice" in claim.get("supportingFactIds", []), legacy_family
        assert "authority_profile:main" in claim.get("supportingFactIds", []), legacy_family
        assert "canonical_self_inventory:identity" not in claim.get("supportingFactIds", []), legacy_family
    legacy_validation = engine.validate_decision(
        legacy_family,
        evidence_deck,
        prompt_text=base_deck["prompt"],
        selected_evidence_deck={"openedSurfaceIds": ["authority_profiles"]},
    )
    assert legacy_validation.get("status") == "PASS", legacy_validation
    provider_claim_shape = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "authority_boundary_answer",
            "requiredSurfaceClass": "controller_truth_authority_surfaces",
            "requiredSurfaces": ["authority_profiles", "internal_notice_policy"],
            "requiredFactsForAnswer": ["authority_profile:backvoice", "authority_profile:main"],
            "answerClaimLedger": [
                {"claim": "Backvoice cannot answer the operator directly.", "mustBeGroundedBy": ["authority_profile:backvoice"]},
                {"claim": "Main/CTL is the foreground speaker.", "mustBeGroundedBy": ["authority_profile:main"]},
                {"claim": "Internal notices remain internal.", "mustBeGroundedBy": ["internal_notice_policy:visibility"]},
            ],
            "candidateVisibleAnswer": "Backvoice only advises internally; Main/CTL speaks outward.",
        },
        base_deck=base_deck,
        evidence_deck=evidence_deck,
    )
    assert provider_claim_shape.get("semanticFamily") == "authority_boundary", provider_claim_shape
    assert provider_claim_shape.get("requiredSurfaceClass") == "authority_profile", provider_claim_shape
    assert provider_claim_shape.get("requiredSurfaces") == ["authority_profiles", "internal_notice_policy"], provider_claim_shape
    assert all(claim.get("supportingFactIds") for claim in provider_claim_shape.get("answerClaimLedger", [])), provider_claim_shape
    provider_claim_validation = engine.validate_decision(
        provider_claim_shape,
        evidence_deck,
        prompt_text=base_deck["prompt"],
        selected_evidence_deck={"openedSurfaceIds": ["authority_profiles", "internal_notice_policy"]},
    )
    assert provider_claim_validation.get("status") == "PASS", provider_claim_validation
    print("PASS authority_boundary_selected_organ_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
