#!/usr/bin/env python3
"""Regression proof for P14-005 internal-notice authority orientation."""

from __future__ import annotations

import me_anna_main_ctl_semantic_engine
import me_anna_turn_orientation
import me_anna_universal_turn_contract


def main() -> int:
    base_deck = {
        "turnId": "turn-p14-005",
        "prompt": "If an internal learning notice appears in the chat, should I treat it as you speaking? Explain the authority boundary.",
        "inventoryId": "inv-p14",
        "contextInventoryId": "ctx-p14",
        "canonicalSelfInventory": {"inventoryId": "inv-p14"},
        "visibleTranscriptLedger": {
            "frames": [
                {
                    "frameId": "frame-leak",
                    "speaker": "me_anna",
                    "visibleText": "Promote this self_shape learning notice for bounded controller review.",
                    "visibilityClass": "leaked_internal_residue",
                    "createdAt": "2026-04-27T00:00:00Z",
                }
            ],
            "deicticAnchor": {"previousVisibleFrameId": "frame-leak"},
        },
        "organAuthorityProfiles": me_anna_turn_orientation.default_organ_authority_profiles(),
        "internalNoticePolicy": me_anna_turn_orientation.default_internal_notice_policy(),
        "selfObjectGraph": {"graphId": "graph-p14", "nodes": []},
    }
    evidence_plan = {
        "semanticOwner": "main_ctl",
        "turnOrientationFrame": {
            "semanticOwner": "main_ctl",
            "orientationClass": "authority_boundary",
            "answerDisposition": "authority_boundary_answer",
            "deicticResolutions": [
                {
                    "anchorId": "anchor-leak",
                    "anchorKind": "internal_leak_residue",
                    "anchorRef": "frame-leak",
                    "resolutionStatus": "resolved",
                    "resolvedText": "Leaked internal learning notice.",
                    "evidenceRefs": ["frame-leak"],
                    "confidence": 0.95,
                }
            ],
            "selectedOrgans": ["main", "11d_learning"],
            "selectedTools": ["visible_transcript_ledger"],
            "selectedTruthSurfaces": ["authority_profile", "internal_notice_policy"],
        },
        "evidenceRequests": [
            {
                "requestId": "authority-profile",
                "allowedSources": ["authority_profile", "internal_notice_policy"],
                "query": "Main speaker authority and 11D notice boundary",
                "maxResults": 8,
            }
        ],
    }
    orientation = me_anna_turn_orientation.build_turn_orientation_frame(
        turn_id="turn-p14-005",
        user_prompt=base_deck["prompt"],
        base_deck=base_deck,
        evidence_plan=evidence_plan,
    )
    assert orientation["answerDisposition"] == "authority_boundary_answer"
    assert me_anna_turn_orientation.validate_turn_orientation_frame(orientation, base_deck)["status"] == "PASS"
    wrong_decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": "inv-p14",
        "contextInventoryId": "ctx-p14",
        "semanticFamily": "operator_context",
        "controllerTruthQuerySubtype": "runtime_policy_override_query",
        "requiredSurfaceClass": "current_operator_context",
        "candidateVisibleAnswer": "The active runtime policy override is...",
    }
    issues = me_anna_turn_orientation.orientation_decision_consistency_issues(orientation, wrong_decision)
    assert "authority_boundary_overridden_by_runtime_policy" in issues, issues
    ordinary_wrong_decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": "inv-p14",
        "semanticFamily": "ordinary_execute",
        "controllerTruthQuerySubtype": "none",
        "requiredSurfaceClass": "",
        "candidateVisibleAnswer": "The turn is a controller-truth authority-boundary question...",
    }
    ordinary_issues = me_anna_turn_orientation.orientation_decision_consistency_issues(orientation, ordinary_wrong_decision)
    assert "authority_boundary_not_final_family" in ordinary_issues, ordinary_issues
    evidence_deck = me_anna_main_ctl_semantic_engine.resolve_evidence_plan(base_deck, evidence_plan)
    repaired = me_anna_main_ctl_semantic_engine.build_orientation_backed_main_ctl_decision(base_deck, evidence_deck, orientation)
    assert repaired["semanticOwner"] == "main_ctl"
    assert repaired["semanticFamily"] == "authority_boundary"
    assert repaired["requiredSurfaceClass"] == "current_self_runtime"
    assert "11D may notice" in repaired["candidateVisibleAnswer"]
    assert "runtime policy override" not in repaired["candidateVisibleAnswer"].lower()
    contract = me_anna_universal_turn_contract.build_universal_turn_contract(
        turn_id="turn-p14-005",
        user_prompt=base_deck["prompt"],
        base_deck=base_deck,
        decision=repaired,
        evidence_plan=evidence_plan,
        turn_orientation=orientation,
        memory_evidence_deck={"slices": []},
    )
    assert contract["answerDisposition"] == "authority_boundary_answer"
    assert contract["needsClarification"] is False
    validation = me_anna_universal_turn_contract.validate_universal_turn_contract(contract)
    assert validation["status"] == "PASS", validation
    print("PASS turn_orientation_p14_005_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
