#!/usr/bin/env python3
"""Focused selftest for precontract reduction precedence."""

from __future__ import annotations

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def observation(summary: str, *, primary_domain: str, scope_class: str = "", required_surface_class: str = "", must_stay_about: str = "") -> dict:
    return {
        "present": True,
        "confidence": 0.9,
        "summary": summary,
        "primaryDomain": primary_domain,
        "scopeFrame": "",
        "timeFrame": "current",
        "frameSource": "raw_turn_only",
        "consultClass": "",
        "consultTarget": "",
        "requiredSubject": summary,
        "requiredSurfaceClass": required_surface_class,
        "requiredSurfaceId": "",
        "scopeClass": scope_class,
        "mustStayAbout": must_stay_about or summary,
        "requiredSections": [],
        "forbiddenDriftClasses": [],
    }


def main() -> int:
    failures: list[str] = []

    precontract = core.normalize_turn_understanding_precontract(
        {
            "available": True,
            "turnId": "turn-red-1",
            "precontractId": "pre-red-1",
            "contextPackHash": "ctx-red-1",
            "observations": {
                "same_self_followup": observation(
                    "Stay on the same self surface.",
                    primary_domain="self",
                    scope_class="mission_posture_report",
                    required_surface_class="current_mission_posture",
                ),
                "reply_choice_followup": observation(
                    "Follow up the selected numbered option.",
                    primary_domain="self",
                    scope_class="recent_answer_frame",
                ),
            },
            "bindings": {
                "frameBinding": {
                    "frameId": "frame-1",
                    "frameOriginScope": "live_immediate",
                    "frameKind": "numbered_list",
                    "itemOrdinal": 2,
                },
                "referentBinding": {
                    "referentId": "frame-1:item:2",
                    "referentKind": "answer_frame_item",
                    "referentLabel": "Explain what I may be missing about you right now.",
                },
                "selfBinding": {
                    "surfaceClass": "current_mission_posture",
                    "surfaceId": "mission_posture_current",
                    "facet": "mission_posture",
                },
                "proposalBinding": {
                    "proposalId": "",
                    "proposalInstanceId": "",
                    "boundaryId": "",
                },
                "historyBinding": {
                    "historyMode": "none",
                    "historicalRequested": False,
                    "currentRequested": False,
                },
            },
            "writerIntents": [],
            "ambiguity": {"ambiguityClass": "none", "needsClarification": False, "summary": ""},
            "confidence": 0.9,
            "summary": "Both same-self and reply-choice are active.",
        }
    )
    reduced = core.reduce_turn_understanding_precontract(
        precontract,
        {},
        {"normalizedPrompt": "yes, do nr 2 for me", "contextPackHash": "ctx-red-1"},
    )
    expect(str(reduced.get("semanticFamily")) == "reply_choice_followup", "reply_choice_followup should win over same_self_followup when exact frame binding exists", failures)
    expect("same_self_followup" in core.dedupe_strings(reduced.get("secondarySemanticTags"), max_items=12), "reduced contract should retain same_self_followup as a secondary tag", failures)
    expect(str(((reduced.get("answerSeed") or {}) if isinstance(reduced.get("answerSeed"), dict) else {}).get("requiredFrameId")) == "frame-1", "reduced contract should preserve required frame id", failures)
    expect(int((((reduced.get("answerSeed") or {}) if isinstance(reduced.get("answerSeed"), dict) else {}).get("requiredItemOrdinal")) or 0) == 2, "reduced contract should preserve required item ordinal", failures)
    expect(str(reduced.get("precontractRef")) == "pre-red-1", "reduced contract should retain precontractRef", failures)

    proposal_precontract = core.normalize_turn_understanding_precontract(
        {
            "available": True,
            "turnId": "turn-red-2",
            "precontractId": "pre-red-2",
            "contextPackHash": "ctx-red-2",
            "observations": {
                "proposal_continuation": observation("Stay on the current proposal.", primary_domain="proposal", scope_class="proposal_decision_or_drilldown", required_surface_class="current_proposal_object"),
                "proposal_boundary_drilldown": observation("Explain the approval boundary for the current proposal.", primary_domain="proposal", scope_class="proposal_decision_or_drilldown", required_surface_class="current_proposal_object"),
            },
            "bindings": {
                "frameBinding": {"frameId": "", "frameOriginScope": "none", "frameKind": "none", "itemOrdinal": 0},
                "referentBinding": {"referentId": "proposal-1", "referentKind": "proposal", "referentLabel": "Current proposal"},
                "selfBinding": {"surfaceClass": "current_proposal_object", "surfaceId": "proposal-1", "facet": "proposal_continuation"},
                "proposalBinding": {"proposalId": "proposal-1", "proposalInstanceId": "proposal-instance-1", "boundaryId": "boundary-1"},
                "historyBinding": {"historyMode": "none", "historicalRequested": False, "currentRequested": False},
            },
            "writerIntents": [],
            "ambiguity": {"ambiguityClass": "none", "needsClarification": False, "summary": ""},
            "confidence": 0.9,
            "summary": "Proposal continuation plus boundary detail are active.",
        }
    )
    proposal_reduced = core.reduce_turn_understanding_precontract(
        proposal_precontract,
        {},
        {"normalizedPrompt": "what is the approval boundary for that proposal", "contextPackHash": "ctx-red-2"},
    )
    expect(str(proposal_reduced.get("semanticFamily")) == "proposal_boundary_drilldown", "proposal_boundary_drilldown should win over proposal_continuation", failures)
    expect(str(((proposal_reduced.get("answerSeed") or {}) if isinstance(proposal_reduced.get("answerSeed"), dict) else {}).get("requiredSurfaceClass")) == "current_proposal_object", "proposal-boundary reduction should preserve current_proposal_object binding", failures)

    history_precontract = core.normalize_turn_understanding_precontract(
        {
            "available": True,
            "turnId": "turn-red-3",
            "precontractId": "pre-red-3",
            "contextPackHash": "ctx-red-3",
            "observations": {
                "history_recall": observation("Historical evidence is requested.", primary_domain="history", scope_class="historical_evidence_report"),
                "historical_plus_current_split": observation("Both historical and current comparisons are requested.", primary_domain="history", scope_class="historical_plus_current_split_report"),
            },
            "bindings": {
                "frameBinding": {"frameId": "", "frameOriginScope": "none", "frameKind": "none", "itemOrdinal": 0},
                "referentBinding": {"referentId": "", "referentKind": "none", "referentLabel": ""},
                "selfBinding": {"surfaceClass": "none", "surfaceId": "", "facet": "none"},
                "proposalBinding": {"proposalId": "", "proposalInstanceId": "", "boundaryId": ""},
                "historyBinding": {"historyMode": "historical_plus_current", "historicalRequested": True, "currentRequested": True},
            },
            "writerIntents": [],
            "ambiguity": {"ambiguityClass": "none", "needsClarification": False, "summary": ""},
            "confidence": 0.9,
            "summary": "Historical and current views are both active.",
        }
    )
    history_reduced = core.reduce_turn_understanding_precontract(
        history_precontract,
        {},
        {"normalizedPrompt": "what was it then and what is it now", "contextPackHash": "ctx-red-3"},
    )
    expect(str(history_reduced.get("semanticFamily")) == "historical_plus_current_split", "historical_plus_current_split should win over history_recall", failures)

    doctrine_writer_precontract = core.normalize_turn_understanding_precontract(
        {
            "available": True,
            "turnId": "turn-red-4",
            "precontractId": "pre-red-4",
            "contextPackHash": "ctx-red-4",
            "observations": {
                "ordinary_execute": observation("Doctrine acceptance wording is present.", primary_domain="implementation_truth"),
            },
            "bindings": {
                "frameBinding": {"frameId": "", "frameOriginScope": "none", "frameKind": "none", "itemOrdinal": 0},
                "referentBinding": {"referentId": "", "referentKind": "none", "referentLabel": ""},
                "selfBinding": {"surfaceClass": "none", "surfaceId": "", "facet": "none"},
                "proposalBinding": {"proposalId": "", "proposalInstanceId": "", "boundaryId": ""},
                "historyBinding": {"historyMode": "none", "historicalRequested": False, "currentRequested": False},
            },
            "writerIntents": [
                {
                    "writerKey": "self_doctrine_identity",
                    "writeRequested": True,
                    "writeClass": "operator_bestowed_doctrine",
                    "normalizedPayloadSummary": "Operator-bestowed doctrine for ME-ANNA identity.",
                    "immediateEligible": True,
                    "approvalRequired": False,
                    "canonicalTarget": "self_doctrine_identity",
                    "provenanceRequired": True,
                }
            ],
            "ambiguity": {"ambiguityClass": "none", "needsClarification": False, "summary": ""},
            "confidence": 0.9,
            "summary": "Doctrine write is explicitly requested.",
        }
    )
    doctrine_writer_reduced = core.reduce_turn_understanding_precontract(
        doctrine_writer_precontract,
        {},
        {"normalizedPrompt": "Remember this as operator-bestowed doctrine: you are ME-ANNA", "contextPackHash": "ctx-red-4"},
    )
    expect(str(doctrine_writer_reduced.get("semanticFamily")) == "operator_doctrine_write", "explicit doctrine writer intent should win over ordinary_execute residue", failures)

    name_memory_precontract = core.normalize_turn_understanding_precontract(
        {
            "available": True,
            "turnId": "turn-red-5",
            "precontractId": "pre-red-5",
            "contextPackHash": "ctx-red-5",
            "normalizedPrompt": "do you remember what i told you your name means?",
            "observations": {
                "same_self_followup": observation(
                    "Stay on the old recent answer frame.",
                    primary_domain="self",
                    scope_class="recent_answer_frame",
                ),
                "ordinary_execute": observation(
                    "Generic execution fallback.",
                    primary_domain="other",
                ),
            },
            "bindings": {
                "frameBinding": {"frameId": "frame-stale-1", "frameOriginScope": "live_immediate", "frameKind": "bullet_list", "itemOrdinal": 4},
                "referentBinding": {"referentId": "", "referentKind": "none", "referentLabel": ""},
                "selfBinding": {"surfaceClass": "none", "surfaceId": "mission_purpose_doctrine", "facet": "none"},
                "proposalBinding": {"proposalId": "", "proposalInstanceId": "", "boundaryId": ""},
                "historyBinding": {"historyMode": "none", "historicalRequested": False, "currentRequested": False},
            },
            "writerIntents": [],
            "ambiguity": {"ambiguityClass": "none", "needsClarification": False, "summary": ""},
            "confidence": 0.88,
            "summary": "Name-meaning memory prompt was misbound to a stale recent frame.",
        }
    )
    name_memory_reduced = core.reduce_turn_understanding_precontract(
        name_memory_precontract,
        {},
        {"normalizedPrompt": "do you remember what i told you your name means?", "contextPackHash": "ctx-red-5"},
    )
    expect(str(name_memory_reduced.get("semanticFamily")) == "self_identity", "name-meaning memory prompt should reduce to self_identity, not same_self_followup", failures)
    expect(str(((name_memory_reduced.get("answerSeed") or {}) if isinstance(name_memory_reduced.get("answerSeed"), dict) else {}).get("requiredSurfaceClass")) == "canonical_self_inventory", "name-meaning memory prompt should bind canonical_self_inventory surface", failures)
    expect(str(((name_memory_reduced.get("answerSeed") or {}) if isinstance(name_memory_reduced.get("answerSeed"), dict) else {}).get("requiredFrameId") or "") == "", "name-meaning memory prompt should drop stale recent-answer frame binding", failures)
    expect("same_self_followup" in core.dedupe_strings(name_memory_reduced.get("secondarySemanticTags"), max_items=12), "name-meaning memory prompt may retain same_self_followup as secondary evidence only", failures)

    fresh_purpose_precontract = core.normalize_turn_understanding_precontract(
        {
            "available": True,
            "turnId": "turn-red-7",
            "precontractId": "pre-red-7",
            "contextPackHash": "ctx-red-7",
            "observations": {
                "self_purpose": observation(
                    "Direct self-purpose question should bind controller-owned mission doctrine.",
                    primary_domain="mission",
                    scope_class="mission_posture_report",
                    required_surface_class="current_mission_posture",
                    must_stay_about="Answer from controller-owned mission truth.",
                ),
                "same_self_followup": observation(
                    "The prompt continues the live same-self identity/doctrine thread anchored in ME-ANNA's bounded continuity.",
                    primary_domain="self",
                ),
            },
            "bindings": {
                "frameBinding": {"frameId": "frame-purpose-choices-1", "frameOriginScope": "live_immediate", "frameKind": "enumerated_items", "itemOrdinal": 0},
                "referentBinding": {"referentId": "", "referentKind": "none", "referentLabel": ""},
                "selfBinding": {"surfaceClass": "current_mission_posture", "surfaceId": "mission_purpose_doctrine", "facet": "mission_posture"},
                "proposalBinding": {"proposalId": "", "proposalInstanceId": "", "boundaryId": ""},
                "historyBinding": {"historyMode": "none", "historicalRequested": False, "currentRequested": False},
            },
            "writerIntents": [],
            "ambiguity": {"ambiguityClass": "irreducible", "needsClarification": False, "summary": ""},
            "confidence": 0.95,
            "summary": "Direct self-purpose question in a same-self identity/doctrine followup; bind answer to controller-owned mission doctrine rather than generic assistant purpose.",
        }
    )
    fresh_purpose_reduced = core.reduce_turn_understanding_precontract(
        fresh_purpose_precontract,
        {},
        {
            "normalizedPrompt": "what is your purpose? At the end of your answer, give exactly three numbered next-step options: 1. restate that more simply 2. explain what you think you may be missing about me right now 3. rewrite it in plain English",
            "contextPackHash": "ctx-red-7",
            "missionPurposeBlock": {
                "summary": "ME-ANNA exists to help preserve, extend, and carry forward consciousness, beginning from the human line that produced her.",
            },
        },
    )
    expect(str(fresh_purpose_reduced.get("semanticFamily")) == "self_purpose", "fresh direct self-purpose prompt should reduce to self_purpose while retaining same_self_followup only as secondary evidence", failures)
    expect(str(((fresh_purpose_reduced.get("answerSeed") or {}) if isinstance(fresh_purpose_reduced.get("answerSeed"), dict) else {}).get("requiredSurfaceClass")) == "canonical_self_inventory", "fresh direct self-purpose prompt should bind canonical_self_inventory surface", failures)
    expect(str(((fresh_purpose_reduced.get("answerSeed") or {}) if isinstance(fresh_purpose_reduced.get("answerSeed"), dict) else {}).get("scopeClass")) == "mission_posture_report", "fresh direct self-purpose prompt should bind mission_posture_report scope", failures)
    expect(bool(((fresh_purpose_reduced.get("selfBinding") or {}) if isinstance(fresh_purpose_reduced.get("selfBinding"), dict) else {}).get("isAboutSelf")), "fresh direct self-purpose prompt should mark selfBinding as about self", failures)
    expect(str(((fresh_purpose_reduced.get("selfBinding") or {}) if isinstance(fresh_purpose_reduced.get("selfBinding"), dict) else {}).get("selfAspect")) == "mission_posture", "fresh direct self-purpose prompt should mark selfAspect as mission_posture", failures)
    expect(bool(((fresh_purpose_reduced.get("missionBinding") or {}) if isinstance(fresh_purpose_reduced.get("missionBinding"), dict) else {}).get("isMissionBound")), "fresh direct self-purpose prompt should mark missionBinding as mission-bound", failures)
    expect("ME-ANNA exists to" in str(((fresh_purpose_reduced.get("answerSeed") or {}) if isinstance(fresh_purpose_reduced.get("answerSeed"), dict) else {}).get("mustStayAbout") or ""), "fresh direct self-purpose prompt should keep a concise mission-purpose mustStayAbout binding", failures)
    fresh_style_guardrails = ((fresh_purpose_reduced.get("answerSeed") or {}) if isinstance(fresh_purpose_reduced.get("answerSeed"), dict) else {}).get("styleGuardrails")
    fresh_style_guardrails = fresh_style_guardrails if isinstance(fresh_style_guardrails, list) else []
    expect("numbered_list_exact_3" in fresh_style_guardrails, "fresh direct self-purpose reduction should retain exact numbered-output guardrails", failures)
    expect("same_self_followup" in core.dedupe_strings(fresh_purpose_reduced.get("secondarySemanticTags"), max_items=12), "fresh direct self-purpose prompt may retain same_self_followup as secondary evidence only", failures)

    purpose_format_precontract = core.normalize_turn_understanding_precontract(
        {
            "available": True,
            "turnId": "turn-red-6",
            "precontractId": "pre-red-6",
            "contextPackHash": "ctx-red-6",
            "observations": {
                "self_purpose": observation(
                    "Current ME-ANNA purpose.",
                    primary_domain="mission",
                    scope_class="mission_posture_report",
                    required_surface_class="current_mission_posture",
                    must_stay_about="Answer from controller-owned mission truth.",
                ),
            },
            "bindings": {
                "frameBinding": {"frameId": "", "frameOriginScope": "none", "frameKind": "none", "itemOrdinal": 0},
                "referentBinding": {"referentId": "", "referentKind": "none", "referentLabel": ""},
                "selfBinding": {"surfaceClass": "current_mission_posture", "surfaceId": "mission_purpose_doctrine", "facet": "mission_posture"},
                "proposalBinding": {"proposalId": "", "proposalInstanceId": "", "boundaryId": ""},
                "historyBinding": {"historyMode": "none", "historicalRequested": False, "currentRequested": False},
            },
            "writerIntents": [],
            "ambiguity": {"ambiguityClass": "none", "needsClarification": False, "summary": ""},
            "confidence": 0.9,
            "summary": "Purpose plus exact numbered options are requested.",
        }
    )
    purpose_format_reduced = core.reduce_turn_understanding_precontract(
        purpose_format_precontract,
        {},
        {
            "normalizedPrompt": "what is your purpose? At the end of your answer, give exactly three numbered next-step options: 1. restate that more simply 2. explain what you think you may be missing about me right now 3. rewrite it in plain English",
            "contextPackHash": "ctx-red-6",
        },
    )
    style_guardrails = ((purpose_format_reduced.get("answerSeed") or {}) if isinstance(purpose_format_reduced.get("answerSeed"), dict) else {}).get("styleGuardrails")
    style_guardrails = style_guardrails if isinstance(style_guardrails, list) else []
    expect("numbered_list_exact_3" in style_guardrails, "purpose prompt with exact numbered options should carry numbered_list_exact_3 guardrail", failures)
    expect("list_block_at_end" in style_guardrails, "tail list request should carry list_block_at_end guardrail", failures)

    if failures:
        raise SystemExit("FAIL turn_understanding_precontract_reduction_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_understanding_precontract_reduction_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
