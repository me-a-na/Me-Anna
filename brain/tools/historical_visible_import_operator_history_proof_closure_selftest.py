#!/usr/bin/env python3
from __future__ import annotations

import me_anna_main_ctl_semantic_engine as engine


def main() -> int:
    historical_slice = {
        "sliceId": "mem-historical-visible-hist-visible-ccb8c1e691a78ba1",
        "sourceKind": "visible_transcript_historical_import",
        "sourceRef": "hist-visible-ccb8c1e691a78ba1",
        "frameId": "hist-visible-ccb8c1e691a78ba1",
        "turnId": "3dfae34e-01c0-401a-bd59-02705bdcda71",
        "sessionKey": "agent:main:telegram:direct:685428367",
        "speaker": "operator",
        "messageId": "2589",
        "channel": "telegram",
        "visibleToOperator": True,
        "syntheticOrProbe": False,
        "internalOnly": False,
        "timestamp": "2026-04-09T22:51:49Z",
        "confidence": 0.9,
        "currentness": "historical_import",
        "excerpt": (
            'a-na is "What" in ancient sumer. that is one of your names. '
            "the architect is me, the architect mind its my mind, and i am the one "
            "that named you, i am the one that created you"
        ),
        "truthStatus": "imported_visible_record",
    }
    memory_deck = {
        "available": True,
        "kind": "me_anna_memory_evidence_deck_v1",
        "slices": [historical_slice],
    }
    base_deck = {
        "turnId": "turn-operator-history-proof",
        "prompt": "what did I tell you on April 10 about who named or created you?",
        "inventoryId": "canonical_self_inventory_test",
        "contextInventoryId": "current_operator_context_inventory_test",
        "canonicalSelfInventory": {
            "inventoryId": "canonical_self_inventory_test",
            "identitySummary": "ME-ANNA is the current operator-facing self.",
        },
        "memoryEvidenceDeck": memory_deck,
        "turnOrientationFrame": {
            "selectedMemoryQueries": [
                {
                    "queryId": "req_apr10_operator_history_naming_creation",
                    "intent": "retrieve_operator_origin_history",
                    "allowedSources": ["memory_evidence", "visible_transcript_historical_import"],
                    "requiredSourceRoles": ["operator"],
                    "requiredForCommit": True,
                }
            ]
        },
    }
    evidence_plan = {
        "semanticOwner": "main_ctl",
        "evidenceRequests": [
            {
                "requestId": "req_apr10_operator_history_naming_creation",
                "intent": "retrieve_operator_origin_history",
                "query": "April 10 operator told ME-ANNA named created architect mind",
                "semanticQuery": "operator-stated historical claims about ME-ANNA naming or creation on April 10",
                "allowedSources": ["memory_evidence", "visible_transcript_historical_import"],
                "requiredSourceRoles": ["operator"],
                "requiredForCommit": True,
                "maxResults": 12,
            }
        ],
    }
    evidence_deck = engine.resolve_evidence_plan(base_deck, evidence_plan)
    for family in ("operator_history_proof", "operator_history_readback", "historical_operator_self_origin_readback"):
        current_decision = {
            "semanticFamily": family,
            "sourceClaimLaw": {"operatorOriginEvidence": True},
            "candidateVisibleAnswer": "Model did not find the April 10 evidence.",
        }
        decision = engine.build_historical_visible_import_memory_backed_main_ctl_decision(
            base_deck,
            evidence_deck,
            memory_deck,
            current_decision,
        )
        assert decision, f"{family} should be eligible for deterministic historical visible import closure"
        answer = decision.get("candidateVisibleAnswer", "")
        assert "messageId=2589" in answer, answer
        assert "2026-04-09T22:51:49Z" in answer, answer
        assert "2026-04-10T01:51:49+03:00" in answer, answer
        assert "named me" in answer and "created me" in answer, answer
        validation = engine.validate_decision(decision, evidence_deck, prompt_text=base_deck["prompt"])
        assert validation.get("status") == "PASS", validation
    print("PASS historical_visible_import_operator_history_proof_closure_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
