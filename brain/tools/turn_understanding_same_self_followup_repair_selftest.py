#!/usr/bin/env python3
from __future__ import annotations

import codex_turn_understanding_contract_judge as judge


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    precontract = {
        "observations": {
            "same_self_followup": {
                "present": True,
                "confidence": 0.72,
                "summary": "Same-self carry is active for this turn.",
            }
        },
        "bindings": {
            "selfBinding": {
                "surfaceClass": "none",
                "surfaceId": "",
                "facet": "none",
            }
        },
        "summary": "",
    }
    repaired = judge.repair_invalid_same_self_followup_precontract(precontract)
    observations = repaired.get("observations") if isinstance(repaired.get("observations"), dict) else {}
    same_self = observations.get("same_self_followup") if isinstance(observations.get("same_self_followup"), dict) else {}
    require(not bool(same_self.get("present")), "invalid same_self_followup should be dropped instead of fail-closing the whole precontract")
    require(judge.same_self_followup_binding_valid(repaired), "repaired precontract should now be valid")
    proposal_precontract = {
        "observations": {
            "proposal_continuation": {
                "present": True,
                "confidence": 0.74,
                "summary": "Model guessed proposal continuation from context residue.",
            }
        },
        "bindings": {
            "proposalBinding": {
                "proposalId": "",
                "proposalInstanceId": "",
                "boundaryId": "",
            },
            "selfBinding": {
                "surfaceClass": "none",
                "surfaceId": "",
                "facet": "none",
            },
        },
        "secondarySemanticTags": ["proposal_continuation"],
        "summary": "",
    }
    proposal_repaired = judge.repair_invalid_proposal_continuation_precontract(proposal_precontract)
    proposal_observations = proposal_repaired.get("observations") if isinstance(proposal_repaired.get("observations"), dict) else {}
    proposal = proposal_observations.get("proposal_continuation") if isinstance(proposal_observations.get("proposal_continuation"), dict) else {}
    require(not bool(proposal.get("present")), "proposal_continuation should be dropped without a concrete proposal binding")
    require(
        "proposal_continuation" not in (proposal_repaired.get("secondarySemanticTags") or []),
        "proposal_continuation secondary tag should be removed when binding is invalid",
    )
    valid_proposal = {
        "observations": {"proposal_continuation": {"present": True}},
        "bindings": {"proposalBinding": {"proposalId": "proposal-1"}},
    }
    require(judge.proposal_continuation_binding_valid(valid_proposal), "bound proposal continuation should remain valid")
    generic_frontier = {
        "observations": {"proposal_continuation": {"present": True}},
        "bindings": {"proposalBinding": {"proposalId": "active_frontier"}},
    }
    require(
        not judge.proposal_continuation_binding_valid(generic_frontier),
        "generic active_frontier must not count as a concrete proposal binding",
    )
    unbound_new_feature = judge.derive_contract({"normalizedPrompt": "should this new feature be worth trying for you?"})
    require(
        unbound_new_feature.get("semanticFamily") != "proposal_continuation",
        "new-feature wording must not become proposal_continuation without a concrete proposal binding",
    )
    unbound_proposal_word = judge.derive_contract({"normalizedPrompt": "what is the proposal boundary here?"})
    require(
        unbound_proposal_word.get("semanticFamily") != "proposal_boundary_drilldown",
        "proposal-boundary wording must not create proposal_boundary_drilldown without a concrete proposal surface",
    )
    unbound_same_self = judge.derive_contract(
        {
            "normalizedPrompt": "tell me more about that",
            "currentSelfAnswerSurfaceClass": "current_self_identity",
        }
    )
    require(
        unbound_same_self.get("semanticFamily") != "same_self_followup",
        "vague followup wording must not create same_self_followup without a typed direct-turn/contract carrier",
    )
    accept_truth = judge.derive_contract({"normalizedPrompt": "accept implementation truth"})
    require(
        any(
            (item if isinstance(item, dict) else {}).get("writerKey") == "implementation_truth"
            for item in (accept_truth.get("writerIntents") if isinstance(accept_truth.get("writerIntents"), list) else [])
        ),
        "exact implementation-truth accept protocol handler should still work",
    )
    choice_contract = judge.derive_contract(
        {
            "normalizedPrompt": "point 2",
            "assistantAnswerFrames": [
                {
                    "frameId": "frame-live",
                    "frameScope": "live_immediate",
                    "frameKind": "enumerated_items",
                    "sourceTurnId": "turn-1",
                    "frameOrder": 1,
                    "sourceTurnRecencyRank": 0,
                    "items": [
                        {"ordinal": 1, "itemId": "item-1", "text": "First item"},
                        {"ordinal": 2, "itemId": "item-2", "text": "Second item"},
                    ],
                }
            ],
        }
    )
    require(choice_contract.get("semanticFamily") == "reply_choice_followup", "numbered choice protocol handler should still bind reply_choice_followup")
    print("PASS turn_understanding_same_self_followup_repair_selftest")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        raise SystemExit(f"FAIL turn_understanding_same_self_followup_repair_selftest\n- {exc}")
