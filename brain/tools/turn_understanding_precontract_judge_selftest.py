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

    architect = judge.derive_precontract(
        {
            "turnId": "turn-pre-architect",
            "contextPackHash": "ctx-architect",
            "normalizedPrompt": "what is architect mind?",
            "rawPrompt": "what is architect mind?",
        }
    )
    architect_observations = architect.get("observations") if isinstance(architect.get("observations"), dict) else {}
    architect_binding = ((architect.get("bindings") or {}) if isinstance(architect.get("bindings"), dict) else {}).get("selfBinding")
    architect_binding = architect_binding if isinstance(architect_binding, dict) else {}
    expect(
        bool(((architect_observations.get("self_topology") or {}) if isinstance(architect_observations.get("self_topology"), dict) else {}).get("present")),
        "architect-mind turn should mark self_topology in precontract observations",
        failures,
    )
    expect(
        str(architect_binding.get("surfaceClass")) == "current_self_topology",
        "architect-mind turn should bind current_self_topology",
        failures,
    )

    repaired_purpose = judge.repair_explicit_self_purpose_precontract(
        {
            "turnId": "turn-pre-2b",
            "contextPackHash": "ctx-2b",
            "normalizedPrompt": "what is your purpose?",
            "rawPrompt": "what is your purpose?",
        },
        {
            "turnId": "turn-pre-2b",
            "precontractId": "pre-2b",
            "contextPackHash": "ctx-2b",
            "observations": {
                "same_self_followup": {
                    "present": True,
                    "confidence": 0.9,
                    "summary": "stale same-self carry",
                    "primaryDomain": "self",
                    "scopeFrame": "recent_context",
                    "timeFrame": "recent_context",
                    "frameSource": "controller_runtime_state",
                    "consultClass": "",
                    "consultTarget": "",
                    "requiredSubject": "same self",
                    "requiredSurfaceClass": "",
                    "requiredSurfaceId": "",
                    "scopeClass": "",
                    "mustStayAbout": "stay on the same self surface",
                    "requiredSections": [],
                    "forbiddenDriftClasses": [],
                }
            },
            "bindings": {
                "frameBinding": {"frameId": "", "frameOriginScope": "none", "frameKind": "none", "itemOrdinal": 0},
                "referentBinding": {"referentId": "", "referentKind": "none", "referentLabel": ""},
                "selfBinding": {"surfaceClass": "none", "surfaceId": "", "facet": "none"},
                "proposalBinding": {"proposalId": "", "proposalInstanceId": "", "boundaryId": ""},
                "historyBinding": {"historyMode": "none", "historicalRequested": False, "currentRequested": False},
            },
            "writerIntents": [],
            "ambiguity": {"ambiguityClass": "none", "needsClarification": False, "summary": ""},
            "confidence": 0.9,
            "summary": "stale same-self carry only",
        },
    )
    repaired_observations = repaired_purpose.get("observations") if isinstance(repaired_purpose.get("observations"), dict) else {}
    repaired_binding = ((repaired_purpose.get("bindings") or {}) if isinstance(repaired_purpose.get("bindings"), dict) else {}).get("selfBinding")
    repaired_binding = repaired_binding if isinstance(repaired_binding, dict) else {}
    expect(not bool(((repaired_observations.get("self_purpose") or {}) if isinstance(repaired_observations.get("self_purpose"), dict) else {}).get("present")), "local purpose repair should no longer fabricate self_purpose from prompt-local heuristics", failures)
    expect(str(repaired_binding.get("surfaceClass")) == "none", "local purpose repair should leave stale self binding untouched rather than rewriting semantics locally", failures)
    repaired_shaped_purpose = judge.repair_explicit_self_purpose_precontract(
        {
            "turnId": "turn-pre-2c",
            "contextPackHash": "ctx-2c",
            "normalizedPrompt": "what is your purpose? At the end of your answer, give exactly three numbered next-step options: 1. restate that more simply 2. explain what you think you may be missing about me right now 3. rewrite it in plain English",
            "rawPrompt": "what is your purpose? At the end of your answer, give exactly three numbered next-step options: 1. restate that more simply 2. explain what you think you may be missing about me right now 3. rewrite it in plain English",
            "missionPurposeBlock": {
                "summary": "ME-ANNA exists to help preserve, extend, and carry forward consciousness, beginning from the human line that produced her.",
            },
        },
        {
            "turnId": "turn-pre-2c",
            "precontractId": "pre-2c",
            "contextPackHash": "ctx-2c",
            "observations": {
                "previous_answer_audit": {
                    "present": True,
                    "confidence": 0.99,
                    "summary": "The user is auditing the latest assistant answer by asking what it was responding to.",
                    "primaryDomain": "",
                    "scopeFrame": "",
                    "timeFrame": "",
                    "frameSource": "",
                    "consultClass": "",
                    "consultTarget": "",
                    "requiredSubject": "",
                    "requiredSurfaceClass": "",
                    "requiredSurfaceId": "",
                    "scopeClass": "",
                    "mustStayAbout": "",
                    "requiredSections": [],
                    "forbiddenDriftClasses": [],
                },
                "self_purpose": {
                    "present": True,
                    "confidence": 0.72,
                    "summary": "ME-ANNA exists to help preserve, extend, and carry forward consciousness, beginning from the human line that produced her.",
                    "primaryDomain": "mission",
                    "scopeFrame": "current_mission_purpose",
                    "timeFrame": "current",
                    "frameSource": "controller_doctrine",
                    "consultClass": "none",
                    "consultTarget": "none",
                    "requiredSubject": "ME-ANNA current purpose",
                    "requiredSurfaceClass": "current_mission_posture",
                    "requiredSurfaceId": "mission_purpose_doctrine",
                    "scopeClass": "mission_posture_report",
                    "mustStayAbout": "ME-ANNA exists to help preserve, extend, and carry forward consciousness, beginning from the human line that produced her.",
                    "requiredSections": [],
                    "forbiddenDriftClasses": ["generic_assistant_boilerplate", "provider_persona"],
                },
            },
            "bindings": {
                "frameBinding": {"frameId": "frame-live", "frameOriginScope": "live_immediate", "frameKind": "answer_object", "itemOrdinal": 0},
                "referentBinding": {"referentId": "", "referentKind": "none", "referentLabel": ""},
                "selfBinding": {"surfaceClass": "current_mission_posture", "surfaceId": "mission_purpose_doctrine", "facet": "none"},
                "proposalBinding": {"proposalId": "", "proposalInstanceId": "", "boundaryId": ""},
                "historyBinding": {"historyMode": "none", "historicalRequested": False, "currentRequested": False},
            },
            "writerIntents": [],
            "ambiguity": {"ambiguityClass": "none", "needsClarification": False, "summary": ""},
            "confidence": 0.95,
            "summary": "shaped purpose prompt",
        },
    )
    shaped_observations = repaired_shaped_purpose.get("observations") if isinstance(repaired_shaped_purpose.get("observations"), dict) else {}
    shaped_bindings = repaired_shaped_purpose.get("bindings") if isinstance(repaired_shaped_purpose.get("bindings"), dict) else {}
    shaped_frame_binding = shaped_bindings.get("frameBinding") if isinstance(shaped_bindings.get("frameBinding"), dict) else {}
    expect(bool(((shaped_observations.get("previous_answer_audit") or {}) if isinstance(shaped_observations.get("previous_answer_audit"), dict) else {}).get("present")), "local purpose repair should no longer rewrite non-purpose observations after model output", failures)
    expect(str(shaped_frame_binding.get("frameId") or "") == "frame-live", "local purpose repair should leave frame bindings unchanged", failures)

    fail_closed = judge.build_fail_closed_precontract(
        {
            "turnId": "turn-pre-fail-1",
            "contextPackHash": "ctx-fail-1",
            "normalizedPrompt": "tell me more about that",
            "rawPrompt": "tell me more about that",
        },
        reason="structured judge unavailable",
    )
    fail_closed_observations = fail_closed.get("observations") if isinstance(fail_closed.get("observations"), dict) else {}
    fail_closed_ambiguity = fail_closed.get("ambiguity") if isinstance(fail_closed.get("ambiguity"), dict) else {}
    expect(bool(((fail_closed_observations.get("ambiguity_acknowledgement") or {}) if isinstance(fail_closed_observations.get("ambiguity_acknowledgement"), dict) else {}).get("present")), "fail-closed precontract should mark ambiguity_acknowledgement", failures)
    expect(bool(fail_closed_ambiguity.get("needsClarification")), "fail-closed precontract should require clarification", failures)
    expect("fail closed" in str((fail_closed_ambiguity.get("summary") or "")).lower(), "fail-closed precontract should explain that semantics were not guessed locally", failures)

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
    expect(bool(((full_name_observations.get("name_doctrine") or {}) if isinstance(full_name_observations.get("name_doctrine"), dict) else {}).get("present")), "full-name prompt should mark collapsed name_doctrine", failures)

    doctrine_meaning = judge.derive_precontract(
        {
            "turnId": "turn-pre-5",
            "contextPackHash": "ctx-5",
            "normalizedPrompt": "who is anna? what exactly does the articulated powers and principles of anna under the celestial principle mean?",
            "rawPrompt": "who is anna? what exactly does the articulated powers and principles of anna under the celestial principle mean?",
        }
    )
    doctrine_observations = doctrine_meaning.get("observations") if isinstance(doctrine_meaning.get("observations"), dict) else {}
    expect(bool(((doctrine_observations.get("name_doctrine") or {}) if isinstance(doctrine_observations.get("name_doctrine"), dict) else {}).get("present")), "doctrine-meaning prompt should mark collapsed name_doctrine", failures)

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
    expect(bool(((repair_observations.get("history_recall") or {}) if isinstance(repair_observations.get("history_recall"), dict) else {}).get("present")), "repair-notice explanation prompt should collapse into history_recall", failures)

    if failures:
        raise SystemExit("FAIL turn_understanding_precontract_judge_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_understanding_precontract_judge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
