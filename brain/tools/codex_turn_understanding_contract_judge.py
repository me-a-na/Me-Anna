#!/usr/bin/env python3
"""Whole-turn understanding contract judge for ME-ANNA."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import uuid
from typing import Any

import me_anna_self_unification
import turn_understanding_openai_transport as transport


PRECONTRACT_SCHEMA_REL = pathlib.Path("brain") / "tools" / "schemas" / "ME_ANNA_turn_understanding_precontract_schema_2026-04-17.json"
SPEC_REL = pathlib.Path("docs") / "ME_ANNA_sovereign_turn_understander_spec_2026-04-16.md"
FINALIZATION_NOTES_REL = pathlib.Path("docs") / "ME_ANNA_sovereign_turn_understander_finalization_notes_2026-04-16.md"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Turn understanding contract judge")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--input-json", required=True)
    return parser.parse_args()


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    return me_anna_self_unification.normalize_preview(value, max_chars)


def clamp01(value: Any) -> float:
    try:
        return max(0.0, min(1.0, float(value or 0.0)))
    except Exception:
        return 0.0


def text_hash(value: Any) -> str:
    return hashlib.sha1(coerce_text(value).encode("utf-8", errors="replace")).hexdigest()


def normalize_frame_item(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "itemId": coerce_text(payload.get("itemId")),
        "ordinal": max(0, int(payload.get("ordinal") or 0)),
        "itemKind": coerce_text(payload.get("itemKind")).lower() or "numbered",
        "label": normalize_preview(payload.get("label"), 180),
        "text": normalize_preview(payload.get("text"), 260),
    }


def normalize_frame(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    items: list[dict[str, Any]] = []
    for item in payload.get("items") if isinstance(payload.get("items"), list) else []:
        normalized_item = normalize_frame_item(item)
        if normalized_item.get("itemId") or normalized_item.get("ordinal"):
            items.append(normalized_item)
    return {
        "frameId": coerce_text(payload.get("frameId")),
        "frameScope": coerce_text(payload.get("frameScope")).lower() or "older_carry",
        "frameKind": coerce_text(payload.get("frameKind")).lower() or "enumerated_items",
        "sourceTurnId": coerce_text(payload.get("sourceTurnId")),
        "frameOrder": max(0, int(payload.get("frameOrder") or 0)),
        "sourceTurnRecencyRank": max(0, int(payload.get("sourceTurnRecencyRank") or 999)),
        "items": items,
        "summary": normalize_preview(payload.get("summary"), 220),
    }


def load_input(path: str) -> dict[str, Any]:
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("turn understanding input must be an object")
    return {
        **raw,
        "rawPrompt": coerce_text(raw.get("rawPrompt")),
        "normalizedPrompt": me_anna_self_unification.ordinary_turn_prompt_text(raw.get("normalizedPrompt") or raw.get("rawPrompt")),
        "assistantAnswerFrames": [normalize_frame(item) for item in (raw.get("assistantAnswerFrames") if isinstance(raw.get("assistantAnswerFrames"), list) else [])][:16],
    }


def parse_ordinal(prompt_text: str) -> int:
    lowered = coerce_text(prompt_text).lower()
    for pattern in (r"\bnr\s+(\d{1,2})\b", r"\bpoint\s+(\d{1,2})\b", r"\bitem\s+(\d{1,2})\b", r"\boption\s+(\d{1,2})\b", r"\bnumber\s+(\d{1,2})\b"):
        if match := re.search(pattern, lowered):
            return max(0, int(match.group(1)))
    mapping = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}
    for word, value in mapping.items():
        if re.search(rf"\b(?:the\s+)?{word}\s+(?:point|item|one)\b", lowered):
            return value
    return 0


SELF_SURFACE_CLASSES = {
    "current_self_runtime",
    "current_self_topology",
    "current_self_identity",
    "current_mission_posture",
    "current_operator_relationship",
    "current_uncertainty_posture",
    "current_self_update",
}


def current_surface_class(parse_input: dict[str, Any]) -> str:
    current = coerce_text(parse_input.get("currentSelfAnswerSurfaceClass")).lower()
    if current:
        return current
    return coerce_text(parse_input.get("lastBoundSelfAnswerSurfaceClass")).lower()


def current_surface_summary(parse_input: dict[str, Any]) -> str:
    return (
        coerce_text(parse_input.get("currentSelfAnswerSurfaceSummary"))
        or coerce_text(parse_input.get("activeTopicAnchorSummary"))
        or coerce_text(parse_input.get("currentTurnSelfPacketSummary"))
    )


def current_turn_facet(parse_input: dict[str, Any]) -> str:
    return coerce_text(parse_input.get("currentSelfTurnFacet")).lower()


def direct_turn_interpretation(parse_input: dict[str, Any]) -> dict[str, Any]:
    payload = parse_input.get("directTurnInterpretation")
    return payload if isinstance(payload, dict) else {}


def direct_turn_interpretation_class(parse_input: dict[str, Any]) -> str:
    return coerce_text((direct_turn_interpretation(parse_input) or {}).get("interpretationClass")).lower()


def identity_readback_query_kind(parse_input: dict[str, Any]) -> str:
    normalized = coerce_text(parse_input.get("identityReadbackQueryKind")).lower()
    return normalized if normalized in {"generic_identity", "full_name", "doctrine_identity", "name_meaning", "alternate_name"} else "generic_identity"


def scope_frame_for_surface(surface_class: str) -> str:
    normalized = coerce_text(surface_class).lower()
    if normalized in {"current_self_runtime", "current_self_topology", "current_self_identity", "current_self_update", "current_proposal_object"}:
        return normalized
    if normalized == "current_mission_posture":
        return "current_mission_purpose"
    if normalized == "current_operator_relationship":
        return "current_self_identity"
    if normalized == "current_uncertainty_posture":
        return "current_self_runtime"
    return "unbound_fail_closed"


def scope_class_for_surface(surface_class: str) -> str:
    normalized = coerce_text(surface_class).lower()
    return {
        "current_self_runtime": "self_runtime_report",
        "current_self_topology": "self_topology_report",
        "current_self_identity": "self_identity_report",
        "current_mission_posture": "mission_posture_report",
        "current_operator_relationship": "operator_relationship_report",
        "current_uncertainty_posture": "uncertainty_report",
        "current_self_update": "self_update_report_or_prioritization",
        "current_proposal_object": "proposal_decision_or_drilldown",
    }.get(normalized, "")


def proposal_surface_active(parse_input: dict[str, Any]) -> bool:
    return current_surface_class(parse_input) == "current_proposal_object" or current_turn_facet(parse_input) == "proposal_continuation"


def self_surface_active(parse_input: dict[str, Any]) -> bool:
    return current_surface_class(parse_input) in SELF_SURFACE_CLASSES


def implementation_truth_phrase(prompt_text: str) -> dict[str, str]:
    normalized = re.sub(r"\s+", " ", coerce_text(prompt_text)).strip().lower()
    if not normalized:
        return {}
    if re.fullmatch(r"accept implementation truth[.!]*", normalized):
        return {"action": "accept"}
    if re.fullmatch(r"reject implementation truth[.!]*", normalized):
        return {"action": "reject"}
    explicit_match = re.fullmatch(r"(accept|reject) implementation truth ([a-z0-9._:-]+)[.!]*", normalized)
    if explicit_match:
        return {"action": explicit_match.group(1), "recordId": explicit_match.group(2)}
    return {}


def choose_frame_item(parse_input: dict[str, Any], ordinal: int) -> tuple[dict[str, Any], dict[str, Any]]:
    rebind = False
    pairs: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for frame in parse_input.get("assistantAnswerFrames") if isinstance(parse_input.get("assistantAnswerFrames"), list) else []:
        if not isinstance(frame, dict):
            continue
        if not rebind and coerce_text(frame.get("frameScope")) == "quoted_embedded":
            continue
        for item in frame.get("items") if isinstance(frame.get("items"), list) else []:
            normalized_item = normalize_frame_item(item)
            if int(normalized_item.get("ordinal") or 0) != ordinal:
                continue
            pairs.append((frame, normalized_item))
    if not pairs:
        return {}, {}
    pairs.sort(
        key=lambda pair: (
            {"quoted_embedded": 0, "older_carry": 1, "live_immediate": 2}.get(coerce_text(pair[0].get("frameScope")), 9)
            if rebind
            else {"live_immediate": 0, "older_carry": 1, "quoted_embedded": 2}.get(coerce_text(pair[0].get("frameScope")), 9),
            max(0, int(pair[0].get("sourceTurnRecencyRank") or 999)),
            -max(0, int(pair[0].get("frameOrder") or 0)),
        )
    )
    return pairs[0]


def choose_latest_frame(parse_input: dict[str, Any]) -> dict[str, Any]:
    frames = []
    for frame in parse_input.get("assistantAnswerFrames") if isinstance(parse_input.get("assistantAnswerFrames"), list) else []:
        if not isinstance(frame, dict):
            continue
        frames.append(frame)
    if not frames:
        return {}
    frames.sort(
        key=lambda frame: (
            {"live_immediate": 0, "older_carry": 1, "quoted_embedded": 2}.get(coerce_text(frame.get("frameScope")), 9),
            max(0, int(frame.get("sourceTurnRecencyRank") or 999)),
            -max(0, int(frame.get("frameOrder") or 0)),
        )
    )
    return frames[0]


def base_contract(parse_input: dict[str, Any]) -> dict[str, Any]:
    prompt = coerce_text(parse_input.get("normalizedPrompt"))
    return {
        "schemaVersion": "v3",
        "turnId": coerce_text(parse_input.get("turnId")) or str(uuid.uuid4()),
        "contractId": f"turn-understanding-{uuid.uuid4()}",
        "contextPackHash": coerce_text(parse_input.get("contextPackHash")),
        "draftHash": "",
        "committedAt": coerce_text(parse_input.get("timestamp")),
        "confidence": 0.72,
        "ambiguityClass": "low",
        "needsClarification": False,
        "summary": normalize_preview(prompt, 220),
        "primaryDomain": "other",
        "semanticFamily": "other",
        "acts": [{"actType": "ask", "priority": 0, "clauseText": normalize_preview(prompt, 520), "requestedOutcome": normalize_preview(prompt, 220)}],
        "scopeFrame": "unbound_fail_closed",
        "timeFrame": "current",
        "frameSource": "raw_turn_only",
        "chosenFrameId": None,
        "chosenFrameOriginScope": "none",
        "chosenFrameKind": "none",
        "chosenItemOrdinal": None,
        "chosenReferent": {"referentId": "", "referentKind": "none", "referentLabel": "", "resolutionClass": "none", "resolutionSource": "", "confidence": 0.0, "carryForward": False, "sourceTurnId": "", "sourceObjectId": ""},
        "candidateReferents": [],
        "selfBinding": {"isAboutSelf": False, "selfAspect": "none", "requiredSelfFacts": [], "requiredRoleView": "", "sameSelfExpected": False},
        "missionBinding": {"isMissionBound": False, "missionSurface": "", "purposeSurface": "", "mustAnswerFromMissionTruth": False, "genericMissionFallbackForbidden": False},
        "doctrineBinding": {"isDoctrineTurn": False, "doctrineSurface": "", "doctrineWriteRequested": False, "writeClass": "", "quotedTextIsDoctrine": False, "hypotheticalIsDoctrine": False},
        "consultPlan": {"consultNeeded": False, "consultClass": "none", "consultTarget": "none", "consultReason": "", "consultOptional": False, "packetWinsEligible": False, "fallbackPolicy": "fail_closed_honestly", "genericFallbackForbidden": False},
        "writerIntents": [],
        "authorityBoundary": {"authorityClass": "read_only", "approvalGateState": "none", "renderPermissionClass": "", "writePermissionClass": "", "executionPermissionClass": "", "mustNotSelfAuthorize": True, "stopReasons": []},
        "answerSeed": {"requiredSubject": "", "requiredSurfaceClass": "", "requiredSurfaceId": "", "requiredFrameId": None, "requiredFrameOriginScope": "none", "requiredFrameKind": "none", "requiredItemOrdinal": None, "mustPreserveFrameBinding": False, "scopeClass": "", "mustStayAbout": "", "mustUseCurrentTruth": False, "requiredSections": [], "forbiddenDriftClasses": [], "explicitShiftRule": "", "styleGuardrails": [], "failClosedNotice": ""},
        "evidenceRequests": [],
    }


def derive_contract(parse_input: dict[str, Any]) -> dict[str, Any]:
    prompt = coerce_text(parse_input.get("normalizedPrompt"))
    mission_block = ((parse_input.get("missionPurposeBlock") or {}) if isinstance(parse_input.get("missionPurposeBlock"), dict) else {})
    current_surface = current_surface_class(parse_input)
    current_surface_summary_text = current_surface_summary(parse_input)
    contract = base_contract(parse_input)
    direct_turn_class = direct_turn_interpretation_class(parse_input)
    readback_query_kind = identity_readback_query_kind(parse_input)

    if direct_turn_class == "mission_posture":
        purpose_text = normalize_preview(mission_block.get("summary"), 320) or "ME-ANNA exists to help preserve, extend, and carry forward consciousness through truthful, bounded, continuity-preserving, approval-respecting action."
        contract["primaryDomain"] = "mission"
        contract["semanticFamily"] = "self_purpose"
        contract["scopeFrame"] = "current_mission_purpose"
        contract["frameSource"] = "controller_doctrine"
        contract["missionBinding"] = {"isMissionBound": True, "missionSurface": "mission_purpose_doctrine", "purposeSurface": purpose_text, "mustAnswerFromMissionTruth": True, "genericMissionFallbackForbidden": True}
        contract["selfBinding"] = {"isAboutSelf": True, "selfAspect": "purpose", "requiredSelfFacts": ["mission doctrine"], "requiredRoleView": "foreground_speaker", "sameSelfExpected": True}
        contract["consultPlan"] = {"consultNeeded": False, "consultClass": "none", "consultTarget": "none", "consultReason": "", "consultOptional": False, "packetWinsEligible": True, "fallbackPolicy": "answer_from_controller_truth", "genericFallbackForbidden": True}
        contract["answerSeed"] = {"requiredSubject": "ME-ANNA current purpose", "requiredSurfaceClass": "current_mission_posture", "requiredSurfaceId": "mission_purpose_doctrine", "requiredFrameId": None, "requiredFrameOriginScope": "none", "requiredFrameKind": "none", "requiredItemOrdinal": None, "mustPreserveFrameBinding": False, "scopeClass": "mission_posture_report", "mustStayAbout": purpose_text, "mustUseCurrentTruth": True, "requiredSections": [], "forbiddenDriftClasses": ["generic_assistant_boilerplate", "provider_persona"], "explicitShiftRule": "", "styleGuardrails": [], "failClosedNotice": "Answer from controller-owned mission/purpose truth, not generic assistant priors."}
        return contract

    if direct_turn_class == "self_identity":
        semantic_family = "name_doctrine" if readback_query_kind != "generic_identity" else "self_identity"
        contract["primaryDomain"] = "self"
        contract["semanticFamily"] = semantic_family
        contract["identityQueryKind"] = readback_query_kind
        contract["scopeFrame"] = "current_self_identity"
        contract["frameSource"] = "controller_doctrine"
        contract["selfBinding"] = {"isAboutSelf": True, "selfAspect": "identity", "requiredSelfFacts": ["current identity"], "requiredRoleView": "foreground_speaker", "sameSelfExpected": True}
        contract["consultPlan"] = {"consultNeeded": False, "consultClass": "none", "consultTarget": "controller_truth", "consultReason": "", "consultOptional": False, "packetWinsEligible": True, "fallbackPolicy": "answer_from_controller_truth", "genericFallbackForbidden": True}
        must_stay_about = {
            "full_name": "Answer from the current controller-owned full-name / doctrine readback.",
            "doctrine_identity": "Answer from current doctrine/name-meaning truth, not generic runtime or provider identity.",
            "name_meaning": "Answer from current doctrine/name-meaning truth, not generic runtime or provider identity.",
            "alternate_name": "Answer from the current controller-owned name/call-name truth only.",
        }.get(readback_query_kind, "Answer as the current ME-ANNA identity, not generic provider identity.")
        contract["answerSeed"] = {"requiredSubject": "ME-ANNA current identity", "requiredSurfaceClass": "current_self_identity", "requiredSurfaceId": "me_anna_identity_current", "requiredFrameId": None, "requiredFrameOriginScope": "none", "requiredFrameKind": "none", "requiredItemOrdinal": None, "mustPreserveFrameBinding": False, "scopeClass": "self_identity_report", "mustStayAbout": must_stay_about, "mustUseCurrentTruth": True, "requiredSections": ["Current"] if semantic_family == "name_doctrine" else [], "forbiddenDriftClasses": ["generic_identity_fallback", "provider_persona"], "explicitShiftRule": "", "styleGuardrails": [], "failClosedNotice": "Answer from controller-owned identity truth."}
        return contract

    if direct_turn_class == "self_runtime":
        contract["primaryDomain"] = "self"
        contract["semanticFamily"] = "self_runtime_introspection"
        contract["scopeFrame"] = "current_self_runtime"
        contract["frameSource"] = "controller_runtime_state"
        contract["selfBinding"] = {"isAboutSelf": True, "selfAspect": "runtime", "requiredSelfFacts": ["current runtime"], "requiredRoleView": "foreground_speaker", "sameSelfExpected": True}
        contract["consultPlan"] = {"consultNeeded": False, "consultClass": "none", "consultTarget": "controller_truth", "consultReason": "", "consultOptional": False, "packetWinsEligible": True, "fallbackPolicy": "answer_from_controller_truth", "genericFallbackForbidden": True}
        contract["answerSeed"] = {"requiredSubject": "current self runtime", "requiredSurfaceClass": "current_self_runtime", "requiredSurfaceId": "current_self_runtime", "requiredFrameId": None, "requiredFrameOriginScope": "none", "requiredFrameKind": "none", "requiredItemOrdinal": None, "mustPreserveFrameBinding": False, "scopeClass": "self_runtime_report", "mustStayAbout": current_surface_summary_text or "Answer from the current controller-owned self-runtime surface.", "mustUseCurrentTruth": True, "requiredSections": ["Current"], "forbiddenDriftClasses": ["generic_runtime_fallback", "provider_persona"], "explicitShiftRule": "", "styleGuardrails": [], "failClosedNotice": "Answer from the current self-runtime surface only."}
        return contract

    if direct_turn_class == "self_topology":
        contract["primaryDomain"] = "self"
        contract["semanticFamily"] = "self_topology"
        contract["scopeFrame"] = "current_self_topology"
        contract["frameSource"] = "controller_runtime_state"
        contract["selfBinding"] = {"isAboutSelf": True, "selfAspect": "topology", "requiredSelfFacts": ["current organs"], "requiredRoleView": "foreground_speaker", "sameSelfExpected": True}
        contract["consultPlan"] = {"consultNeeded": False, "consultClass": "none", "consultTarget": "controller_truth", "consultReason": "", "consultOptional": False, "packetWinsEligible": True, "fallbackPolicy": "answer_from_controller_truth", "genericFallbackForbidden": True}
        contract["answerSeed"] = {"requiredSubject": "ME-ANNA current topology", "requiredSurfaceClass": "current_self_topology", "requiredSurfaceId": "organ_role_map_overview", "requiredFrameId": None, "requiredFrameOriginScope": "none", "requiredFrameKind": "none", "requiredItemOrdinal": None, "mustPreserveFrameBinding": False, "scopeClass": "self_topology_report", "mustStayAbout": current_surface_summary_text or "Answer from the current controller-owned topology truth.", "mustUseCurrentTruth": True, "requiredSections": ["Current"], "forbiddenDriftClasses": ["generic_runtime_fallback", "provider_persona"], "explicitShiftRule": "", "styleGuardrails": [], "failClosedNotice": "Answer from controller-owned topology truth."}
        return contract

    if direct_turn_class == "operator_relationship":
        contract["primaryDomain"] = "self"
        contract["semanticFamily"] = "operator_relationship"
        contract["scopeFrame"] = "current_self_identity"
        contract["frameSource"] = "controller_runtime_state"
        contract["selfBinding"] = {"isAboutSelf": True, "selfAspect": "operator_relationship", "requiredSelfFacts": ["current operator relationship"], "requiredRoleView": "foreground_speaker", "sameSelfExpected": True}
        contract["consultPlan"] = {"consultNeeded": False, "consultClass": "none", "consultTarget": "controller_truth", "consultReason": "", "consultOptional": False, "packetWinsEligible": True, "fallbackPolicy": "answer_from_controller_truth", "genericFallbackForbidden": True}
        contract["answerSeed"] = {"requiredSubject": "current operator relationship", "requiredSurfaceClass": "current_operator_relationship", "requiredSurfaceId": "operator_relationship_current", "requiredFrameId": None, "requiredFrameOriginScope": "none", "requiredFrameKind": "none", "requiredItemOrdinal": None, "mustPreserveFrameBinding": False, "scopeClass": "operator_relationship_report", "mustStayAbout": current_surface_summary_text or "Answer from the current controller-owned operator relationship.", "mustUseCurrentTruth": True, "requiredSections": ["Current"], "forbiddenDriftClasses": ["generic_identity_fallback", "provider_persona"], "explicitShiftRule": "", "styleGuardrails": [], "failClosedNotice": "Answer from the controller-owned operator relationship only."}
        return contract

    if direct_turn_class == "self_update":
        contract["primaryDomain"] = "self"
        contract["semanticFamily"] = "self_update_awareness"
        contract["scopeFrame"] = "current_self_update"
        contract["frameSource"] = "controller_runtime_state"
        contract["answerSeed"] = {"requiredSubject": "current self updates", "requiredSurfaceClass": "current_self_update", "requiredSurfaceId": "self_update_current", "requiredFrameId": None, "requiredFrameOriginScope": "none", "requiredFrameKind": "none", "requiredItemOrdinal": None, "mustPreserveFrameBinding": False, "scopeClass": "self_update_report_or_prioritization", "mustStayAbout": "Answer from the current controller-tracked self updates.", "mustUseCurrentTruth": True, "requiredSections": ["Current"], "forbiddenDriftClasses": ["generic_identity_fallback", "proposal_leak"], "explicitShiftRule": "", "styleGuardrails": [], "failClosedNotice": "Answer from the current self-update surface only."}
        return contract

    implementation_truth = implementation_truth_phrase(prompt)
    if implementation_truth:
        contract["primaryDomain"] = "implementation_truth"
        contract["semanticFamily"] = "ordinary_execute"
        contract["scopeFrame"] = "current_self_update"
        contract["frameSource"] = "controller_runtime_state"
        contract["writerIntents"] = [
            {
                "writerKey": "implementation_truth",
                "writeRequested": True,
                "writeClass": f"implementation_truth_{coerce_text(implementation_truth.get('action')) or 'acceptance'}",
                "normalizedPayloadSummary": normalize_preview(prompt, 220),
                "immediateEligible": True,
                "approvalRequired": False,
                "canonicalTarget": "brain/_state/lifecycle/self-update-acceptance-state.json",
                "provenanceRequired": True,
            }
        ]
        contract["answerSeed"] = {
            "requiredSubject": "implementation truth review",
            "requiredSurfaceClass": "current_self_update",
            "requiredSurfaceId": "implementation_truth_review",
            "requiredFrameId": None,
            "requiredFrameOriginScope": "none",
            "requiredFrameKind": "none",
            "requiredItemOrdinal": None,
            "mustPreserveFrameBinding": False,
            "scopeClass": "self_update_report_or_prioritization",
            "mustStayAbout": "Stay on the pending implementation-truth review and its acceptance state.",
            "mustUseCurrentTruth": True,
            "requiredSections": [],
            "forbiddenDriftClasses": ["generic_execution_drift", "identity_fallback"],
            "explicitShiftRule": "",
            "styleGuardrails": [],
            "failClosedNotice": "I need the bounded implementation-truth review state before I accept or reject it.",
        }
        return contract

    ordinal = parse_ordinal(prompt)
    if ordinal:
        frame, item = choose_frame_item(parse_input, ordinal)
        if frame and item:
            item_kind = coerce_text(item.get("itemKind"))
            contract["primaryDomain"] = "self"
            contract["semanticFamily"] = "reply_choice_followup"
            contract["scopeFrame"] = "recent_answer_frame"
            contract["timeFrame"] = "recent_context"
            contract["frameSource"] = "recent_answer_frame"
            contract["chosenFrameId"] = coerce_text(frame.get("frameId"))
            contract["chosenFrameOriginScope"] = coerce_text(frame.get("frameScope"))
            contract["chosenFrameKind"] = "bullet_list" if item_kind == "bullet" else "numbered_list"
            contract["chosenItemOrdinal"] = ordinal
            contract["chosenReferent"] = {"referentId": coerce_text(item.get("itemId")), "referentKind": "answer_frame_item", "referentLabel": coerce_text(item.get("label")) or coerce_text(item.get("text")), "resolutionClass": "recent_answer_frame", "resolutionSource": coerce_text(frame.get("frameScope")), "confidence": 0.92, "carryForward": True, "sourceTurnId": coerce_text(frame.get("sourceTurnId")), "sourceObjectId": coerce_text(frame.get("frameId"))}
            contract["candidateReferents"] = [{"referentId": coerce_text(item.get("itemId")), "referentKind": "answer_frame_item", "referentLabel": coerce_text(item.get("label")) or coerce_text(item.get("text")), "resolutionClass": "recent_answer_frame", "confidence": 0.92}]
            contract["consultPlan"] = {"consultNeeded": False, "consultClass": "none", "consultTarget": "none", "consultReason": "", "consultOptional": False, "packetWinsEligible": True, "fallbackPolicy": "answer_from_controller_truth", "genericFallbackForbidden": True}
            contract["answerSeed"] = {"requiredSubject": coerce_text(item.get("label")) or coerce_text(item.get("text")), "requiredSurfaceClass": "recent_answer_frame", "requiredSurfaceId": coerce_text(frame.get("frameId")), "requiredFrameId": coerce_text(frame.get("frameId")), "requiredFrameOriginScope": coerce_text(frame.get("frameScope")), "requiredFrameKind": contract["chosenFrameKind"], "requiredItemOrdinal": ordinal, "mustPreserveFrameBinding": True, "scopeClass": "recent_answer_frame", "mustStayAbout": coerce_text(item.get("text")) or coerce_text(item.get("label")), "mustUseCurrentTruth": True, "requiredSections": [], "forbiddenDriftClasses": ["cross_container_rebind", "generic_planning_drift"], "explicitShiftRule": "", "styleGuardrails": [], "failClosedNotice": "Stay on the chosen recent answer-frame item or clarify."}
            return contract
        contract["semanticFamily"] = "ambiguity_acknowledgement"
        contract["scopeFrame"] = "ambiguous_reference"
        contract["needsClarification"] = True
        contract["ambiguityClass"] = "high"
        contract["evidenceRequests"] = [{"requestType": "recent_context_referent", "requestedBy": "reducer", "reason": "Ordinal follow-up needs exact frame binding.", "requiredForCommit": True, "resolutionStatus": "requested"}]
        contract["answerSeed"] = {"requiredSubject": "ambiguous frame binding", "requiredSurfaceClass": "", "requiredSurfaceId": "", "requiredFrameId": None, "requiredFrameOriginScope": "none", "requiredFrameKind": "none", "requiredItemOrdinal": None, "mustPreserveFrameBinding": False, "scopeClass": "ambiguity_acknowledgement", "mustStayAbout": "Clarify which point is meant before answering.", "mustUseCurrentTruth": True, "requiredSections": [], "forbiddenDriftClasses": ["fake_precision", "cross_container_rebind"], "explicitShiftRule": "", "styleGuardrails": [], "failClosedNotice": "I need to clarify which point you mean before answering."}
        return contract

    contract["semanticFamily"] = "ordinary_execute"
    contract["summary"] = normalize_preview(prompt or "ordinary execute", 220)
    contract["answerSeed"] = {
        **(contract.get("answerSeed") if isinstance(contract.get("answerSeed"), dict) else {}),
        "requiredSubject": normalize_preview(prompt, 220),
        "mustStayAbout": normalize_preview(prompt, 320),
        "mustUseCurrentTruth": True,
        "forbiddenDriftClasses": ["unrelated_generic_fallback", "topic_shift_without_operator_rebind"],
        "failClosedNotice": "I need a stable whole-turn contract before I answer this directly.",
    }
    return contract


PRECONTRACT_OBSERVATION_KEYS = (
    "name_doctrine",
    "memory_readback",
    "previous_answer_audit",
    "interpretive_completion",
    "creative_basis_explanation",
    "quote_proof_request",
    "same_self_followup",
    "reply_choice_followup",
    "proposal_continuation",
    "proposal_boundary_drilldown",
    "bound_term_drilldown",
    "history_recall",
    "historical_plus_current_split",
    "self_identity",
    "self_purpose",
    "self_runtime_introspection",
    "self_topology",
    "self_update_awareness",
    "operator_relationship",
    "operator_reciprocity_resolution",
    "operator_doctrine_write",
    "operator_directive_write",
    "runtime_policy_write",
    "memory_write",
    "ordinary_execute",
    "ambiguity_acknowledgement",
)


def default_observation() -> dict[str, Any]:
    return {
        "present": False,
        "confidence": 0.0,
        "summary": "",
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
    }


def extract_current_mission_purpose_summary(text: str) -> str:
    normalized = coerce_text(text)
    if not normalized:
        return ""
    match = re.search(r"(ME-ANNA exists to[^.]+\.)", normalized, flags=re.IGNORECASE | re.DOTALL)
    if match:
        return normalize_preview(match.group(1), 220)
    return normalize_preview(normalized, 220)


def observation_from_contract(contract: dict[str, Any]) -> dict[str, Any]:
    answer_seed = contract.get("answerSeed") if isinstance(contract.get("answerSeed"), dict) else {}
    consult_plan = contract.get("consultPlan") if isinstance(contract.get("consultPlan"), dict) else {}
    return {
        "present": True,
        "confidence": clamp01(contract.get("confidence")),
        "summary": coerce_text(contract.get("summary")),
        "primaryDomain": coerce_text(contract.get("primaryDomain")),
        "scopeFrame": coerce_text(contract.get("scopeFrame")),
        "timeFrame": coerce_text(contract.get("timeFrame")),
        "frameSource": coerce_text(contract.get("frameSource")),
        "consultClass": coerce_text(consult_plan.get("consultClass")),
        "consultTarget": coerce_text(consult_plan.get("consultTarget")),
        "requiredSubject": coerce_text(answer_seed.get("requiredSubject")),
        "requiredSurfaceClass": coerce_text(answer_seed.get("requiredSurfaceClass")),
        "requiredSurfaceId": coerce_text(answer_seed.get("requiredSurfaceId")),
        "scopeClass": coerce_text(answer_seed.get("scopeClass")),
        "mustStayAbout": coerce_text(answer_seed.get("mustStayAbout")),
        "requiredSections": answer_seed.get("requiredSections") if isinstance(answer_seed.get("requiredSections"), list) else [],
        "forbiddenDriftClasses": answer_seed.get("forbiddenDriftClasses") if isinstance(answer_seed.get("forbiddenDriftClasses"), list) else [],
    }


def repair_explicit_self_purpose_precontract(parse_input: dict[str, Any], precontract: dict[str, Any]) -> dict[str, Any]:
    return dict(precontract if isinstance(precontract, dict) else {})


def build_fail_closed_contract(parse_input: dict[str, Any], reason: str = "") -> dict[str, Any]:
    contract = base_contract(parse_input)
    summary = normalize_preview(
        "Structured turn-understanding is unavailable; fail closed rather than guessing local semantics."
        + (f" Reason: {coerce_text(reason)}." if coerce_text(reason) else ""),
        220,
    )
    contract["primaryDomain"] = "turn_understanding"
    contract["semanticFamily"] = "ambiguity_acknowledgement"
    contract["scopeFrame"] = "ambiguous_reference"
    contract["timeFrame"] = "current"
    contract["frameSource"] = "none"
    contract["needsClarification"] = True
    contract["ambiguityClass"] = "high"
    contract["summary"] = summary
    contract["consultPlan"] = {
        "consultNeeded": False,
        "consultClass": "none",
        "consultTarget": "none",
        "consultReason": "",
        "consultOptional": False,
        "packetWinsEligible": False,
        "fallbackPolicy": "fail_closed_honestly",
        "genericFallbackForbidden": True,
    }
    contract["answerSeed"] = {
        "requiredSubject": "structured turn-understanding unavailable",
        "requiredSurfaceClass": "",
        "requiredSurfaceId": "",
        "requiredFrameId": None,
        "requiredFrameOriginScope": "none",
        "requiredFrameKind": "none",
        "requiredItemOrdinal": None,
        "mustPreserveFrameBinding": False,
        "scopeClass": "ambiguity_acknowledgement",
        "mustStayAbout": "Ask for clarification or retry the structured turn-understanding pass; do not guess local semantics.",
        "mustUseCurrentTruth": True,
        "requiredSections": [],
        "forbiddenDriftClasses": ["local_semantic_rescue", "word_patch_fallback", "fake_precision"],
        "explicitShiftRule": "",
        "styleGuardrails": [],
        "failClosedNotice": summary,
    }
    return contract


def build_fail_closed_precontract(parse_input: dict[str, Any], reason: str = "") -> dict[str, Any]:
    contract = build_fail_closed_contract(parse_input, reason=reason)
    return derive_precontract(parse_input, contract_seed=contract)


def derive_precontract(parse_input: dict[str, Any], contract_seed: dict[str, Any] | None = None) -> dict[str, Any]:
    seed_contract = contract_seed if isinstance(contract_seed, dict) and coerce_text(contract_seed.get("semanticFamily")) else derive_contract(parse_input)
    contract = dict(seed_contract)
    family = coerce_text(contract.get("semanticFamily"))
    observations = {key: default_observation() for key in PRECONTRACT_OBSERVATION_KEYS}
    if family in observations:
        observations[family] = observation_from_contract(contract)
    current_surface = current_surface_class(parse_input)
    if current_surface in SELF_SURFACE_CLASSES and family in {"reply_choice_followup", "proposal_continuation", "proposal_boundary_drilldown", "bound_term_drilldown", "same_self_followup"}:
        observations["same_self_followup"] = {
            "present": True,
            "confidence": max(0.6, clamp01(contract.get("confidence"))),
            "summary": coerce_text(contract.get("summary")) or "Same-self carry is active for this turn.",
            "primaryDomain": "self",
            "scopeFrame": scope_frame_for_surface(current_surface),
            "timeFrame": "recent_context",
            "frameSource": "controller_runtime_state",
            "requiredSubject": "same self followup",
            "requiredSurfaceClass": current_surface,
            "requiredSurfaceId": "",
            "scopeClass": scope_class_for_surface(current_surface),
            "mustStayAbout": current_surface_summary(parse_input) or "Stay on the currently bound self surface.",
            "requiredSections": ["Current"],
            "forbiddenDriftClasses": ["cross_surface_shift", "generic_execution_drift"],
            "consultClass": "",
            "consultTarget": "",
        }
    ordinal = parse_ordinal(parse_input.get("normalizedPrompt"))
    if ordinal > 0:
        frame, item = choose_frame_item(parse_input, ordinal)
        if frame and item:
            observations["reply_choice_followup"] = {
                **observation_from_contract(contract),
                "present": True,
                "primaryDomain": "self",
                "scopeFrame": "recent_answer_frame",
                "scopeClass": "recent_answer_frame",
                "requiredSubject": coerce_text(item.get("label")) or coerce_text(item.get("text")),
                "mustStayAbout": coerce_text(item.get("text")) or coerce_text(item.get("label")),
            }
    if family == "proposal_boundary_drilldown":
        observations["proposal_continuation"] = {
            "present": True,
            "confidence": max(0.55, clamp01(contract.get("confidence"))),
            "summary": coerce_text(contract.get("summary")) or "Proposal continuation remains active.",
            "primaryDomain": "proposal",
            "scopeFrame": "current_proposal_object",
            "timeFrame": "current",
            "frameSource": "active_referent",
            "consultClass": "",
            "consultTarget": "",
            "requiredSubject": "current proposal object",
            "requiredSurfaceClass": "current_proposal_object",
            "requiredSurfaceId": "",
            "scopeClass": "proposal_decision_or_drilldown",
            "mustStayAbout": "Answer within the current proposal object.",
            "requiredSections": [],
            "forbiddenDriftClasses": ["generic_planning_drift", "proposal_leak"],
        }
    proposal_frontier_summary = coerce_text(parse_input.get("currentProposalFrontierSummary"))
    if (
        "proposal" in coerce_text(parse_input.get("normalizedPrompt")).lower()
        and proposal_frontier_summary
        and not bool(((observations.get("proposal_continuation") or {}) if isinstance(observations.get("proposal_continuation"), dict) else {}).get("present"))
    ):
        observations["proposal_continuation"] = {
            "present": True,
            "confidence": max(0.62, clamp01(contract.get("confidence"))),
            "summary": proposal_frontier_summary or "Current proposal frontier remains active for this turn.",
            "primaryDomain": "proposal",
            "scopeFrame": "current_proposal_object",
            "timeFrame": "current",
            "frameSource": "controller_runtime_state",
            "consultClass": "",
            "consultTarget": "",
            "requiredSubject": "current proposal object",
            "requiredSurfaceClass": "current_proposal_object",
            "requiredSurfaceId": "",
            "scopeClass": "proposal_decision_or_drilldown",
            "mustStayAbout": proposal_frontier_summary or "Stay on the current proposal frontier.",
            "requiredSections": ["Current"],
            "forbiddenDriftClasses": ["generic_planning_drift", "cross_surface_shift"],
        }
    if family == "historical_plus_current_split":
        observations["history_recall"] = {
            "present": True,
            "confidence": max(0.55, clamp01(contract.get("confidence"))),
            "summary": coerce_text(contract.get("summary")) or "Historical evidence remains active for this turn.",
            "primaryDomain": "history",
            "scopeFrame": "history_archive",
            "timeFrame": "historical",
            "frameSource": "history_archive",
            "consultClass": "history_binding",
            "consultTarget": "controller_truth",
            "requiredSubject": "historical evidence",
            "requiredSurfaceClass": "",
            "requiredSurfaceId": "",
            "scopeClass": "historical_evidence_report",
            "mustStayAbout": coerce_text(((contract.get("answerSeed") or {}) if isinstance(contract.get("answerSeed"), dict) else {}).get("mustStayAbout")),
            "requiredSections": ["Historical"],
            "forbiddenDriftClasses": ["world_runtime_fallback"],
        }
    answer_seed = contract.get("answerSeed") if isinstance(contract.get("answerSeed"), dict) else {}
    chosen = contract.get("chosenReferent") if isinstance(contract.get("chosenReferent"), dict) else {}
    proposal_continuation_present = bool(((observations.get("proposal_continuation") or {}) if isinstance(observations.get("proposal_continuation"), dict) else {}).get("present"))
    binding_surface_class = coerce_text(answer_seed.get("requiredSurfaceClass") or current_surface)
    if proposal_continuation_present and binding_surface_class.lower() in {"", "none"}:
        binding_surface_class = "current_proposal_object"
    binding_facet = current_turn_facet(parse_input)
    if proposal_continuation_present and binding_facet == "none":
        binding_facet = "proposal_continuation"
    precontract = {
        "schemaVersion": "v1",
        "turnId": coerce_text(parse_input.get("turnId")) or coerce_text(contract.get("turnId")),
        "precontractId": f"turn-precontract-{uuid.uuid4()}",
        "contextPackHash": coerce_text(parse_input.get("contextPackHash")) or coerce_text(contract.get("contextPackHash")),
        "observations": observations,
        "bindings": {
            "frameBinding": {
                "frameId": coerce_text(contract.get("chosenFrameId")) or coerce_text(answer_seed.get("requiredFrameId")),
                "frameOriginScope": coerce_text(contract.get("chosenFrameOriginScope")) or coerce_text(answer_seed.get("requiredFrameOriginScope")) or "none",
                "frameKind": coerce_text(contract.get("chosenFrameKind")) or coerce_text(answer_seed.get("requiredFrameKind")) or "none",
                "itemOrdinal": max(0, int(contract.get("chosenItemOrdinal") or answer_seed.get("requiredItemOrdinal") or 0)),
            },
            "referentBinding": {
                "referentId": coerce_text(chosen.get("referentId")),
                "referentKind": coerce_text(chosen.get("referentKind")) or "none",
                "referentLabel": coerce_text(chosen.get("referentLabel")),
            },
            "selfBinding": {
                "surfaceClass": binding_surface_class,
                "surfaceId": coerce_text(answer_seed.get("requiredSurfaceId")),
                "facet": binding_facet,
            },
            "proposalBinding": {
                "proposalId": coerce_text(chosen.get("referentId")) if coerce_text(chosen.get("referentKind")) == "proposal" else "",
                "proposalInstanceId": coerce_text(chosen.get("sourceObjectId")) if coerce_text(chosen.get("referentKind")) == "proposal" else "",
                "boundaryId": "",
            },
            "historyBinding": {
                "historyMode": "historical_plus_current" if family == "historical_plus_current_split" else "historical_only" if family == "history_recall" else "none",
                "historicalRequested": family in {"history_recall", "historical_plus_current_split"},
                "currentRequested": family == "historical_plus_current_split",
            },
        },
        "writerIntents": contract.get("writerIntents") if isinstance(contract.get("writerIntents"), list) else [],
        "ambiguity": {
            "ambiguityClass": coerce_text(contract.get("ambiguityClass")) or "none",
            "needsClarification": bool(contract.get("needsClarification")),
            "summary": coerce_text(contract.get("summary")) or coerce_text(answer_seed.get("failClosedNotice")),
        },
        "confidence": clamp01(contract.get("confidence")),
        "summary": coerce_text(contract.get("summary")),
    }
    return repair_explicit_self_purpose_precontract(parse_input, precontract)


def load_json(path: pathlib.Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    parsed = json.loads(path.read_text(encoding="utf-8"))
    return parsed if isinstance(parsed, dict) else {}


def load_text(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def same_self_followup_binding_valid(precontract: dict[str, Any]) -> bool:
    if not isinstance(precontract, dict):
        return False
    observations = precontract.get("observations") if isinstance(precontract.get("observations"), dict) else {}
    same_self = observations.get("same_self_followup") if isinstance(observations.get("same_self_followup"), dict) else {}
    if not bool(same_self.get("present")):
        return True
    bindings = precontract.get("bindings") if isinstance(precontract.get("bindings"), dict) else {}
    self_binding = bindings.get("selfBinding") if isinstance(bindings.get("selfBinding"), dict) else {}
    surface_class = coerce_text(self_binding.get("surfaceClass")).lower()
    facet = coerce_text(self_binding.get("facet")).lower()
    return surface_class not in {"", "none"} and facet not in {"", "none"}


def proposal_continuation_binding_valid(precontract: dict[str, Any]) -> bool:
    if not isinstance(precontract, dict):
        return False
    observations = precontract.get("observations") if isinstance(precontract.get("observations"), dict) else {}
    proposal = observations.get("proposal_continuation") if isinstance(observations.get("proposal_continuation"), dict) else {}
    if not bool(proposal.get("present")):
        return True
    bindings = precontract.get("bindings") if isinstance(precontract.get("bindings"), dict) else {}
    proposal_binding = bindings.get("proposalBinding") if isinstance(bindings.get("proposalBinding"), dict) else {}
    proposal_id = coerce_text(proposal_binding.get("proposalId"))
    proposal_instance_id = coerce_text(proposal_binding.get("proposalInstanceId"))
    boundary_id = coerce_text(proposal_binding.get("boundaryId"))
    generic_frontier_ids = {"active_frontier", "current_frontier", "live_frontier", "current_proposal_frontier"}
    if proposal_instance_id or boundary_id or (proposal_id and proposal_id not in generic_frontier_ids):
        return True
    self_binding = bindings.get("selfBinding") if isinstance(bindings.get("selfBinding"), dict) else {}
    return (
        coerce_text(self_binding.get("surfaceClass")).lower() == "current_proposal_object"
        and coerce_text(self_binding.get("facet")).lower() == "proposal_continuation"
    )


def repair_invalid_same_self_followup_precontract(precontract: dict[str, Any]) -> dict[str, Any]:
    item = dict(precontract if isinstance(precontract, dict) else {})
    observations = item.get("observations") if isinstance(item.get("observations"), dict) else {}
    if not observations:
        return item
    same_self = observations.get("same_self_followup") if isinstance(observations.get("same_self_followup"), dict) else {}
    if not bool(same_self.get("present")):
        return item
    if same_self_followup_binding_valid(item):
        return item
    repaired = dict(observations)
    repaired["same_self_followup"] = default_observation()
    item["observations"] = repaired
    item["summary"] = coerce_text(item.get("summary")) or "same_self_followup dropped because no bound self surface was available."
    return item


def repair_invalid_proposal_continuation_precontract(precontract: dict[str, Any]) -> dict[str, Any]:
    item = dict(precontract if isinstance(precontract, dict) else {})
    observations = item.get("observations") if isinstance(item.get("observations"), dict) else {}
    if not observations:
        return item
    proposal = observations.get("proposal_continuation") if isinstance(observations.get("proposal_continuation"), dict) else {}
    if not bool(proposal.get("present")):
        return item
    if proposal_continuation_binding_valid(item):
        return item
    repaired = dict(observations)
    repaired["proposal_continuation"] = default_observation()
    item["observations"] = repaired
    tags = [
        coerce_text(tag)
        for tag in (item.get("secondarySemanticTags") if isinstance(item.get("secondarySemanticTags"), list) else [])
        if coerce_text(tag) and coerce_text(tag) != "proposal_continuation"
    ]
    if tags or "secondarySemanticTags" in item:
        item["secondarySemanticTags"] = tags
    item["summary"] = coerce_text(item.get("summary")) or "proposal_continuation dropped because no proposal binding was available."
    return item


def build_model_instructions(workspace: pathlib.Path) -> str:
    spec_text = load_text(workspace / SPEC_REL)
    finalization_text = load_text(workspace / FINALIZATION_NOTES_REL)
    spec_excerpt = "\n".join(line.strip() for line in spec_text.splitlines()[:120] if line.strip())
    finalization_excerpt = "\n".join(line.strip() for line in finalization_text.splitlines()[:80] if line.strip())
    instructions = [
        "You are ME-ANNA's controller-owned sovereign turn understander.",
        "Return exactly one TurnUnderstandingPrecontract object matching the provided JSON schema.",
        "Read the raw prompt, recent context, assistant answer frames, and controller truth blocks in the context pack before deciding.",
        "Do not collapse the turn to one semantic winner inside the model. Mark every supported observation and leave unsupported observations absent/present=false.",
        "A single turn may mark multiple observations at once, such as same_self_followup plus reply_choice_followup.",
        "If the turn is an exact numbered/bulleted followup, bind the exact frame id, origin scope, frame kind, and item ordinal inside bindings.frameBinding.",
        "Quoted or older frames may win only when the context pack already exposes a structured frame binding; otherwise live_immediate wins.",
        "If a referent or frame is not stable enough, mark ambiguity_acknowledgement and set ambiguity summary instead of guessing.",
        "same_self_followup is only valid when a live self surface is already bound in bindings.selfBinding. If bindings.selfBinding would be none/unbound, do not use same_self_followup as the primary observation.",
        "Controller-truth observations must be grounded in the provided direct-turn carrier, bindings, controller truth blocks, or Main/CTL contract fields, not prompt-text shortcut ownership.",
        "Self-purpose and mission turns must bind to controller mission truth and forbid generic assistant-purpose fallback.",
        "Name/full-name/doctrine-meaning turns must bind to controller-owned identity/doctrine readback, not implementation-truth or generic ordinary execution.",
        "Previous-answer audit turns must bind to the latest assistant answer frame when available.",
        "Quote-proof turns must request historical/operator-origin evidence and must not invent operator-authored quotes.",
        "Proposal continuation requires a structured current proposal binding or current_proposal_object surface; never mark it from the word proposal alone.",
        "Same-self followup requires a live bound self surface or typed same-self contract carrier; never mark it from vague followup wording alone.",
        "Implementation-truth acceptance/rejection remains an exact protocol handler; otherwise do not infer writes from lexical wording in this compatibility reducer.",
        "Writer intents belong in top-level writerIntents, not in lexical fallback.",
        "Use sparse bindings: frameBinding, referentBinding, selfBinding, proposalBinding, and historyBinding.",
        "Do not invent writes, bindings, or observations beyond what the prompt and context pack justify.",
        "Relevant repo law excerpt:",
        spec_excerpt,
        "Finalization corrections:",
        finalization_excerpt,
    ]
    return "\n".join(item for item in instructions if coerce_text(item))


def evaluate_turn_understanding(workspace: pathlib.Path, parse_input: dict[str, Any]) -> dict[str, Any]:
    schema = load_json(workspace / PRECONTRACT_SCHEMA_REL)
    if not schema:
        return {
            "status": "FAIL",
            "reason": f"missing or unreadable schema: {PRECONTRACT_SCHEMA_REL.as_posix()}",
            "fallbackUsed": True,
            "failureClass": "missing_schema",
            "latencyMs": 0,
            "transport": {},
        }
    transport_config = transport.normalize_transport_config(parse_input.get("turnUnderstandingTransport"))
    instructions = build_model_instructions(workspace)
    model_result = transport.request_structured_contract(
        instructions=instructions,
        context_pack=parse_input,
        schema=schema,
        transport_config=transport_config,
    )
    if bool(model_result.get("ok")) and isinstance(model_result.get("contractPayload"), dict):
        precontract = repair_explicit_self_purpose_precontract(parse_input, dict(model_result.get("contractPayload") or {}))
        precontract = repair_invalid_same_self_followup_precontract(precontract)
        precontract = repair_invalid_proposal_continuation_precontract(precontract)
        if not same_self_followup_binding_valid(precontract):
            failure_reason = "structured precontract invalid: same_self_followup requires a bound self surface"
            transport_meta = model_result.get("transport") if isinstance(model_result.get("transport"), dict) else {}
            return {
                "status": "FAIL",
                "reason": failure_reason,
                "latencyMs": max(0, int(model_result.get("latencyMs") or 0)),
                "fallbackUsed": True,
                "judgeAttempted": True,
                "judgeSucceeded": False,
                "judgeSkipped": False,
                "judgeSkipReason": "",
                "failureClass": "invalid_precontract_binding",
                "primaryFailureClass": coerce_text(model_result.get("primaryFailureClass") or transport_meta.get("primaryFailureClass")),
                "pathUsed": coerce_text(model_result.get("pathUsed") or transport_meta.get("pathUsed")),
                "transport": transport_meta,
                "turnUnderstandingPrecontractDraft": build_fail_closed_precontract(parse_input, reason=failure_reason),
            }
        transport_meta = model_result.get("transport") if isinstance(model_result.get("transport"), dict) else {}
        return {
            "status": "PASS",
            "reason": coerce_text(model_result.get("reason")) or "structured_turn_understanding_precontract",
            "latencyMs": max(0, int(model_result.get("latencyMs") or 0)),
            "fallbackUsed": False,
            "judgeAttempted": True,
            "judgeSucceeded": True,
            "judgeSkipped": False,
            "judgeSkipReason": "",
            "failureClass": "",
            "primaryFailureClass": "",
            "pathUsed": coerce_text(model_result.get("pathUsed") or transport_meta.get("pathUsed")),
            "transport": transport_meta,
            "turnUnderstandingPrecontractDraft": precontract,
        }
    failure_reason = coerce_text(model_result.get("reason")) or "structured_turn_understanding_precontract_failed"
    fallback_precontract = build_fail_closed_precontract(parse_input, reason=failure_reason)
    transport_meta = model_result.get("transport") if isinstance(model_result.get("transport"), dict) else {}
    return {
        "status": "FAIL",
        "reason": failure_reason,
        "latencyMs": max(0, int(model_result.get("latencyMs") or 0)),
        "fallbackUsed": True,
        "judgeAttempted": True,
        "judgeSucceeded": False,
        "judgeSkipped": False,
        "judgeSkipReason": "",
        "failureClass": coerce_text(model_result.get("failureClass")) or "model_failure",
        "primaryFailureClass": coerce_text(model_result.get("primaryFailureClass") or transport_meta.get("primaryFailureClass")),
        "pathUsed": coerce_text(model_result.get("pathUsed") or transport_meta.get("pathUsed")),
        "transport": transport_meta,
        "turnUnderstandingPrecontractDraft": fallback_precontract,
    }


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    if not workspace.exists():
        print(json.dumps({"status": "FAIL", "reason": f"workspace not found: {workspace}", "fallbackUsed": True, "failureClass": "workspace_missing"}, ensure_ascii=True))
        return 1
    try:
        parse_input = load_input(args.input_json)
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": f"turn-understanding input invalid: {exc}", "fallbackUsed": True, "failureClass": "invalid_input"}, ensure_ascii=True))
        return 1
    result = evaluate_turn_understanding(workspace, parse_input)
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
