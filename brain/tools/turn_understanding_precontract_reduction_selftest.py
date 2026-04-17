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
                "implementation_truth_acceptance": observation("Doctrine acceptance wording is present.", primary_domain="implementation_truth"),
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
    expect(str(doctrine_writer_reduced.get("semanticFamily")) == "operator_doctrine_write", "explicit doctrine writer intent should win over implementation_truth_acceptance", failures)

    if failures:
        raise SystemExit("FAIL turn_understanding_precontract_reduction_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_understanding_precontract_reduction_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
