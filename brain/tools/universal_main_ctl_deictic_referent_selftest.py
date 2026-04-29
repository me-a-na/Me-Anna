#!/usr/bin/env python3
from __future__ import annotations

import me_anna_universal_turn_contract as universal


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    visible_transcript = {
        "deicticAnchor": {
            "currentOperatorFrameId": "vf-current-operator",
            "previousVisibleFrameId": "vf-answer-1",
            "previousMeAnnaFrameId": "vf-answer-1",
            "previousOperatorFrameId": "vf-operator-1",
        },
        "frames": [
            {
                "frameId": "vf-current-operator",
                "speaker": "operator",
                "visibleText": "No. You said this. What about it",
                "visibilityClass": "visible_operator",
                "internalResidueClass": "none",
            },
            {
                "frameId": "vf-leak-1",
                "speaker": "me_anna",
                "visibleText": "Bounded review candidate should have stayed internal.",
                "visibilityClass": "leaked_internal_residue",
                "internalResidueClass": "leaked_review_notice",
            },
            {
                "frameId": "vf-answer-1",
                "speaker": "me_anna",
                "visibleText": "My self shape is one-self, many-organs.",
                "visibilityClass": "visible_me_anna",
                "internalResidueClass": "none",
            },
            {
                "frameId": "vf-operator-1",
                "speaker": "operator",
                "visibleText": "What about the self shape?",
                "visibilityClass": "visible_operator",
                "internalResidueClass": "none",
            },
        ]
    }
    contract = universal.build_universal_turn_contract(
        turn_id="turn-2",
        user_prompt="No. You said this. What about it",
        base_deck={
            "inventoryId": "inventory-1",
            "contextInventoryId": "context-1",
            "visibleTranscriptLedger": visible_transcript,
            "selfObjectGraph": {"graphId": "graph-1"},
        },
        decision={
            "semanticFamily": "visible_referent_followup",
            "needsClarification": True,
            "clarificationQuestion": "Do you mean the self-shape answer or the internal review notice that appeared?",
            "frameBinding": {
                "followupRelation": "deictic_followup_to_prior_visible_answer",
            },
        },
        evidence_plan={},
    )
    referent = contract.get("referentBinding") if isinstance(contract.get("referentBinding"), dict) else {}
    validation = universal.validate_universal_turn_contract(contract)
    require(referent.get("status") == "ambiguous", "leaked residue plus visible answer should be ambiguous", failures)
    require(referent.get("primaryFrameId") == "vf-answer-1", "structured followup should prefer previous ME-ANNA frame", failures)
    require("vf-leak-1" in contract.get("selectedInternalResidueRefs", []), "leaked frame must be tracked separately", failures)
    require(contract.get("needsClarification"), "ambiguous deictic followup should require clarification", failures)
    require(validation.get("valid"), f"clarification contract should validate: {validation}", failures)
    if failures:
        raise SystemExit("FAIL universal_main_ctl_deictic_referent_selftest\n- " + "\n- ".join(failures))
    print("PASS universal_main_ctl_deictic_referent_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
