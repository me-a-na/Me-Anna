from __future__ import annotations

from me_anna_ctl_core import (
    final_answer_obedience_contract_stale_for_turn,
    resolved_final_answer_obedience_contract,
    universal_turn_contract_candidate_visible_answer,
)
import me_anna_universal_turn_contract


def main() -> int:
    current_turn_id = "turn-current-temporal-prior"
    current_contract_id = "turn-understanding-current-temporal-prior"
    state = {
        "turnId": current_turn_id,
        "turnUnderstandingContract": {
            "available": True,
            "schemaVersion": "v3",
            "turnId": current_turn_id,
            "contractId": current_contract_id,
            "semanticFamily": "ordinary_execute",
            "primaryDomain": "other",
            "answerSeed": {
                "requiredSurfaceClass": "none",
                "requiredSurfaceId": "explicit_self_facts",
                "mustStayAbout": "Fresh controller-truth query about temporal priors.",
                "mustUseCurrentTruth": True,
            },
        },
        "turnUnderstandingRolloutMeta": {
            "available": True,
            "rolloutMode": "authoritative",
            "familyAllowlistMatch": False,
            "authoritativeSource": "legacy_fallback",
        },
        "finalAnswerObedienceContract": {
            "available": True,
            "contractVersion": "v1",
            "ownerFamily": "imaginarium_internal_reflection",
            "subjectLabel": "What Imaginarium trace or proposal was just created?",
            "requiredScopeClass": "recent_answer_frame",
            "requiredFrameId": "vf-old",
            "mustPreserveFrameBinding": True,
            "contextInstruction": "Answer this prompt as a stale follow-up.",
        },
    }

    assert final_answer_obedience_contract_stale_for_turn(state["finalAnswerObedienceContract"], state) is True
    resolved = resolved_final_answer_obedience_contract(state)
    assert resolved["turnId"] == current_turn_id
    assert resolved["sourceContractId"] == current_contract_id
    assert resolved["ownerFamily"] == "ordinary_execute"
    assert resolved["requiredFrameId"] == ""
    assert "temporal priors" in resolved["summary"]

    stale_universal_state = {
        "turnId": current_turn_id,
        "universalTurnContract": {
            "turnId": "prior-turn",
            "semanticOwner": "main_ctl",
            "candidateVisibleAnswer": "stale answer must not be reused",
        },
        "universalTurnContractValidation": {"status": "PASS"},
    }
    assert universal_turn_contract_candidate_visible_answer(stale_universal_state) == ""

    current_universal_state = {
        "turnId": current_turn_id,
        "universalTurnContract": {
            "turnId": current_turn_id,
            "semanticOwner": "main_ctl",
            "candidateVisibleAnswer": "current answer may be used",
        },
        "universalTurnContractValidation": {"turnId": current_turn_id, "status": "PASS"},
    }
    assert universal_turn_contract_candidate_visible_answer(current_universal_state) == "current answer may be used"

    built = me_anna_universal_turn_contract.build_universal_turn_contract(
        turn_id=current_turn_id,
        user_prompt="What are temporal priors allowed to do?",
        base_deck={},
        decision={"semanticFamily": "ordinary_execute", "candidateVisibleAnswer": "bounded answer"},
        evidence_plan={"initialUnderstanding": {"likelyFamilies": ["ordinary_execute"]}},
    )
    assert built["turnId"] == current_turn_id
    assert built["primaryIntent"] == "ordinary_execute"
    print("PASS turn_end_stale_final_contract_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
