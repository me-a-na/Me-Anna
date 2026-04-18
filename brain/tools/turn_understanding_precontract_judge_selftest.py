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

    full_name = judge.derive_precontract(
        {
            "turnId": "turn-pre-4",
            "contextPackHash": "ctx-4",
            "normalizedPrompt": "give me your full name",
            "rawPrompt": "give me your full name",
        }
    )
    full_name_observations = full_name.get("observations") if isinstance(full_name.get("observations"), dict) else {}
    expect(bool(((full_name_observations.get("self_full_name") or {}) if isinstance(full_name_observations.get("self_full_name"), dict) else {}).get("present")), "full-name prompt should mark self_full_name", failures)

    doctrine_meaning = judge.derive_precontract(
        {
            "turnId": "turn-pre-5",
            "contextPackHash": "ctx-5",
            "normalizedPrompt": "who is anna? what exactly does the articulated powers and principles of anna under the celestial principle mean?",
            "rawPrompt": "who is anna? what exactly does the articulated powers and principles of anna under the celestial principle mean?",
        }
    )
    doctrine_observations = doctrine_meaning.get("observations") if isinstance(doctrine_meaning.get("observations"), dict) else {}
    expect(bool(((doctrine_observations.get("self_doctrine_meaning") or {}) if isinstance(doctrine_observations.get("self_doctrine_meaning"), dict) else {}).get("present")), "doctrine-meaning prompt should mark self_doctrine_meaning", failures)

    memory_readback = judge.derive_precontract(
        {
            "turnId": "turn-pre-6",
            "contextPackHash": "ctx-6",
            "normalizedPrompt": "do you remember what i told you your name means?",
            "rawPrompt": "do you remember what i told you your name means?",
        }
    )
    memory_observations = memory_readback.get("observations") if isinstance(memory_readback.get("observations"), dict) else {}
    expect(bool(((memory_observations.get("memory_readback") or {}) if isinstance(memory_observations.get("memory_readback"), dict) else {}).get("present")), "name-meaning memory prompt should mark memory_readback", failures)

    previous_answer = judge.derive_precontract(
        {
            "turnId": "turn-pre-7",
            "contextPackHash": "ctx-7",
            "normalizedPrompt": "wtf did you just answer to?",
            "rawPrompt": "wtf did you just answer to?",
            "assistantAnswerFrames": [
                {
                    "frameId": "frame-latest",
                    "frameScope": "live_immediate",
                    "frameKind": "paragraph_reply",
                    "sourceTurnId": "turn-prev-answer",
                    "frameOrder": 1,
                    "sourceTurnRecencyRank": 0,
                    "items": [],
                    "summary": "latest assistant answer",
                }
            ],
        }
    )
    previous_observations = previous_answer.get("observations") if isinstance(previous_answer.get("observations"), dict) else {}
    previous_binding = ((previous_answer.get("bindings") or {}) if isinstance(previous_answer.get("bindings"), dict) else {}).get("frameBinding")
    previous_binding = previous_binding if isinstance(previous_binding, dict) else {}
    expect(bool(((previous_observations.get("previous_answer_audit") or {}) if isinstance(previous_observations.get("previous_answer_audit"), dict) else {}).get("present")), "previous-answer audit prompt should mark previous_answer_audit", failures)
    expect(str(previous_binding.get("frameId")) == "frame-latest", "previous-answer audit should bind the latest assistant answer frame", failures)

    quote_proof = judge.derive_precontract(
        {
            "turnId": "turn-pre-8",
            "contextPackHash": "ctx-8",
            "normalizedPrompt": "copy paste where exactly i ever called you anna",
            "rawPrompt": "copy paste where exactly i ever called you anna",
        }
    )
    quote_observations = quote_proof.get("observations") if isinstance(quote_proof.get("observations"), dict) else {}
    expect(bool(((quote_observations.get("quote_proof_request") or {}) if isinstance(quote_observations.get("quote_proof_request"), dict) else {}).get("present")), "quote-proof prompt should mark quote_proof_request", failures)

    repair_notice = judge.derive_precontract(
        {
            "turnId": "turn-pre-9",
            "contextPackHash": "ctx-9",
            "normalizedPrompt": "you tried, and what is the conclusion?",
            "rawPrompt": "you tried, and what is the conclusion?",
        }
    )
    repair_observations = repair_notice.get("observations") if isinstance(repair_notice.get("observations"), dict) else {}
    expect(bool(((repair_observations.get("repair_notice_explanation") or {}) if isinstance(repair_observations.get("repair_notice_explanation"), dict) else {}).get("present")), "repair-notice explanation prompt should mark repair_notice_explanation", failures)

    if failures:
        raise SystemExit("FAIL turn_understanding_precontract_judge_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_understanding_precontract_judge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
