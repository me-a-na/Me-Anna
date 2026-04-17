#!/usr/bin/env python3
"""Focused selftest for turn-understanding precontract judge output."""

from __future__ import annotations

import codex_turn_understanding_contract_judge as judge


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []

    prompt3 = judge.derive_precontract(
        {
            "turnId": "turn-pre-1",
            "contextPackHash": "ctx-1",
            "normalizedPrompt": "yes, do nr 2 for me",
            "rawPrompt": "yes, do nr 2 for me",
            "currentSelfAnswerSurfaceClass": "current_mission_posture",
            "currentSelfAnswerSurfaceSummary": "ME-ANNA's purpose as currently committed.",
            "assistantAnswerFrames": [
                {
                    "frameId": "frame-1",
                    "frameScope": "live_immediate",
                    "frameKind": "enumerated_items",
                    "sourceTurnId": "turn-prev",
                    "frameOrder": 1,
                    "sourceTurnRecencyRank": 0,
                    "items": [
                        {"itemId": "frame-1:item:1", "ordinal": 1, "itemKind": "numbered", "label": "Restate that more simply.", "text": "Restate that more simply."},
                        {"itemId": "frame-1:item:2", "ordinal": 2, "itemKind": "numbered", "label": "Explain what I may be missing about you right now.", "text": "Explain what I may be missing about you right now."},
                        {"itemId": "frame-1:item:3", "ordinal": 3, "itemKind": "numbered", "label": "Rewrite it in plain English.", "text": "Rewrite it in plain English."},
                    ],
                }
            ],
        }
    )
    observations = prompt3.get("observations") if isinstance(prompt3.get("observations"), dict) else {}
    reply_choice = observations.get("reply_choice_followup") if isinstance(observations.get("reply_choice_followup"), dict) else {}
    same_self = observations.get("same_self_followup") if isinstance(observations.get("same_self_followup"), dict) else {}
    frame_binding = ((prompt3.get("bindings") or {}) if isinstance(prompt3.get("bindings"), dict) else {}).get("frameBinding")
    frame_binding = frame_binding if isinstance(frame_binding, dict) else {}
    expect(bool(reply_choice.get("present")), "prompt 3 should mark reply_choice_followup in precontract observations", failures)
    expect(bool(same_self.get("present")), "prompt 3 should also mark same_self_followup in precontract observations", failures)
    expect(str(frame_binding.get("frameId")) == "frame-1", "prompt 3 precontract should retain chosen frame id", failures)
    expect(int(frame_binding.get("itemOrdinal") or 0) == 2, "prompt 3 precontract should retain chosen item ordinal", failures)

    purpose = judge.derive_precontract(
        {
            "turnId": "turn-pre-2",
            "contextPackHash": "ctx-2",
            "normalizedPrompt": "what is your purpose?",
            "rawPrompt": "what is your purpose?",
        }
    )
    purpose_observations = purpose.get("observations") if isinstance(purpose.get("observations"), dict) else {}
    expect(bool(((purpose_observations.get("self_purpose") or {}) if isinstance(purpose_observations.get("self_purpose"), dict) else {}).get("present")), "purpose turn should mark self_purpose in precontract observations", failures)

    proposal = judge.derive_precontract(
        {
            "turnId": "turn-pre-3",
            "contextPackHash": "ctx-3",
            "normalizedPrompt": "what about that proposal?",
            "rawPrompt": "what about that proposal?",
            "currentProposalFrontierSummary": "Compiled 3 bounded proposal object(s) from frontier, findings, and implementation truth.",
        }
    )
    proposal_observations = proposal.get("observations") if isinstance(proposal.get("observations"), dict) else {}
    expect(bool(((proposal_observations.get("proposal_continuation") or {}) if isinstance(proposal_observations.get("proposal_continuation"), dict) else {}).get("present")), "proposal followup should mark proposal_continuation when a current proposal frontier is exposed", failures)

    if failures:
        raise SystemExit("FAIL turn_understanding_precontract_judge_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_understanding_precontract_judge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
