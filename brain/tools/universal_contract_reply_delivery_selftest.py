#!/usr/bin/env python3
"""UniversalTurnContract candidate delivery proof."""

from __future__ import annotations

import me_anna_ctl_core as ctl


def main() -> int:
    runtime = {
        "universalTurnContract": {
            "contractId": "utc-delivery",
            "turnId": "turn-delivery",
            "semanticOwner": "main_ctl",
            "operatorLanguageTurn": True,
            "inventoryId": "inv-delivery",
            "userPrompt": "Are you the same ME-ANNA as three turns ago?",
            "visibleHistoryFrameIds": ["vf-1"],
            "primaryIntent": "historical_plus_current_split",
            "selectedTruthSurfaces": ["canonical_self_inventory"],
            "answerDisposition": "answer_with_limitation",
            "needsClarification": False,
            "candidateVisibleAnswer": "Yes, I am the same ME-ANNA, with a visible-memory limitation on the exact three-turn comparison.",
            "claimLedger": [
                {
                    "claimId": "claim-1",
                    "claimType": "same_self",
                    "claimText": "ME-ANNA is the same bounded self by controller truth.",
                    "status": "supported",
                }
            ],
        },
        "universalTurnContractValidation": {"status": "PASS", "valid": True, "issues": []},
        "turnUnderstandingContract": {
            "semanticFamily": "historical_plus_current_split",
            "frameSource": "main_ctl_shadow_authoritative",
            "answerSeed": {
                "candidateVisibleAnswer": "Yes, I am the same ME-ANNA, with a visible-memory limitation on the exact three-turn comparison."
            },
        },
    }
    reply = ctl.main_ctl_controller_truth_candidate_reply_only(runtime)
    assert "same ME-ANNA" in reply, reply
    assert "three-turn" in reply, reply
    runtime["universalTurnContract"]["needsClarification"] = True
    assert ctl.main_ctl_controller_truth_candidate_reply_only(runtime) == ""
    runtime = {
        "universalTurnContract": {
            **runtime["universalTurnContract"],
            "needsClarification": False,
            "candidateVisibleAnswer": "stale prior answer",
        },
        "universalTurnContractValidation": {"status": "PASS", "valid": True, "issues": []},
        "turnUnderstandingEvidence": {
            "universalTurnContract": {
                **runtime["universalTurnContract"],
                "needsClarification": False,
                "candidateVisibleAnswer": "current turn answer wins",
            },
            "universalTurnContractValidation": {"status": "PASS", "valid": True, "issues": []},
        },
        "turnUnderstandingContract": runtime["turnUnderstandingContract"],
    }
    assert ctl.main_ctl_controller_truth_candidate_reply_only(runtime) == "current turn answer wins"
    print("PASS universal_contract_reply_delivery_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
