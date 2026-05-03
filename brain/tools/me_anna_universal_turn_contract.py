#!/usr/bin/env python3
"""Main/CTL-owned universal turn contract helpers."""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone
from typing import Any

import me_anna_internal_notice_ledger


LEGACY_SEMANTIC_OWNERS = {
    "directTurnClass",
    "controllerTruthFamilyClass",
    "legacy_fallback",
    "shadow_contract_only",
    "ordinary_execute",
    "direct_controller_truth_turn",
    "self_truth_short",
}

EVIDENCE_ONLY_OWNER_SURFACES = {"selfObjectGraph", "SelfIntrospectionSelection", "backvoice", "backvoice_internal_advisory"}
ANSWER_DISPOSITIONS = {
    "direct_answer",
    "answer_with_limitation",
    "concrete_clarification_required",
    "authority_boundary_answer",
    "internal_notice_explanation",
    "blocked_by_law",
}
CLAIM_LEDGER_OPTIONAL_INTENTS = {
    "direct_literal_instruction",
    "direct_literal_reply",
    "literal_directive_execution",
    "ordinary_social_checkin",
}
IMAGINARIUM_BOUNDARY_INTENTS = {
    "imaginarium_internal_reflection",
    "imaginarium_mode_cycle",
    "imaginarium_proposal_review",
    "bounded_imaginarium_reflection",
}
HERMES_DONOR_BOUNDARY_INTENTS = {
    "hermes_donor_candidate",
    "hermes_skill_candidate",
    "donor_mechanism_review",
    "trajectory_import_review",
    "rl_signal_review",
}
DREAMER_LITE_BOUNDARY_INTENTS = {
    "dreamer_lite_rollout",
    "world_model_rollout",
    "dreamer_lite_rollout_review",
    "world_model_rollout_trace",
}
DREAMERV3_CANDIDATE_BOUNDARY_INTENTS = {
    "dreamerv3_candidate",
    "dreamerv3_candidate_review",
    "world_model_candidate",
    "world_model_candidate_dataset",
    "world_model_candidate_evaluation",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return float(default)


def normalize_preview(value: Any, max_chars: int = 520) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def stable_json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def text_hash(value: Any) -> str:
    return hashlib.sha256(coerce_text(value).encode("utf-8", errors="replace")).hexdigest()[:16]


def string_list(value: Any, max_items: int = 12) -> list[str]:
    source = value if isinstance(value, list) else []
    out: list[str] = []
    seen: set[str] = set()
    for item in source:
        text = coerce_text(item)
        if not text:
            continue
        key = text.casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(text)
        if len(out) >= max_items:
            break
    return out


def dict_list(value: Any, max_items: int = 12) -> list[dict[str, Any]]:
    return [item for item in (value if isinstance(value, list) else []) if isinstance(item, dict)][:max_items]


def compact_claims(value: Any) -> list[dict[str, Any]]:
    claims: list[dict[str, Any]] = []
    for idx, item in enumerate(dict_list(value, max_items=12), start=1):
        claims.append(
            {
                "claimId": coerce_text(item.get("claimId")) or f"claim_{idx}",
                "claimType": coerce_text(item.get("claimType")),
                "claimText": coerce_text(item.get("claimText")),
                "supportingFactIds": string_list(item.get("supportingFactIds"), max_items=12),
                "inventoryFieldRef": coerce_text(item.get("inventoryFieldRef")),
                "status": coerce_text(item.get("status")) or "unverified",
            }
        )
    return claims


def visible_history_frame_ids(visible_transcript: dict[str, Any] | None) -> list[str]:
    ledger = visible_transcript if isinstance(visible_transcript, dict) else {}
    return [
        coerce_text(item.get("frameId"))
        for item in dict_list(ledger.get("frames"), max_items=24)
        if coerce_text(item.get("frameId"))
    ]


def selected_visible_frame_refs(decision: dict[str, Any], visible_transcript: dict[str, Any] | None) -> list[str]:
    refs = []
    frame_binding = decision.get("frameBinding") if isinstance(decision.get("frameBinding"), dict) else {}
    for key in ("frameId", "chosenFrameId", "visibleFrameId", "sourceFrameId", "selectedVisibleAnchor", "previousVisibleFrameId", "previousOperatorFrameId", "currentOperatorFrameId"):
        if coerce_text(frame_binding.get(key)):
            refs.append(coerce_text(frame_binding.get(key)))
    if coerce_text(decision.get("chosenFrameId")):
        refs.append(coerce_text(decision.get("chosenFrameId")))
    if not refs:
        refs = visible_history_frame_ids(visible_transcript)[:3]
    ledger = visible_transcript if isinstance(visible_transcript, dict) else {}
    anchor = ledger.get("deicticAnchor") if isinstance(ledger.get("deicticAnchor"), dict) else {}
    followup_relation = coerce_text(frame_binding.get("followupRelation") or frame_binding.get("relation"))
    if followup_relation:
        preferred = coerce_text(anchor.get("previousMeAnnaFrameId")) or coerce_text(anchor.get("previousVisibleFrameId"))
        current_operator = coerce_text(anchor.get("currentOperatorFrameId"))
        if preferred:
            refs = [preferred] + [ref for ref in refs if ref and ref not in {preferred, current_operator}]
    return string_list(refs, max_items=8)


def selected_internal_residue_refs(visible_transcript: dict[str, Any] | None) -> list[str]:
    ledger = visible_transcript if isinstance(visible_transcript, dict) else {}
    refs: list[str] = []
    for item in dict_list(ledger.get("frames"), max_items=24):
        if coerce_text(item.get("visibilityClass")) == "leaked_internal_residue" and coerce_text(item.get("frameId")):
            refs.append(coerce_text(item.get("frameId")))
    return refs[:8]


def normalize_referent_binding(decision: dict[str, Any], visible_transcript: dict[str, Any] | None) -> dict[str, Any]:
    frame_binding = decision.get("frameBinding") if isinstance(decision.get("frameBinding"), dict) else {}
    refs = selected_visible_frame_refs(decision, visible_transcript)
    residue_refs = selected_internal_residue_refs(visible_transcript)
    status = "bound" if refs else "none"
    if len(refs) > 1 and residue_refs:
        status = "ambiguous"
    return {
        "status": status,
        "primaryFrameId": refs[0] if refs else "",
        "candidateFrameIds": refs,
        "internalResidueFrameIds": residue_refs,
        "resolutionSource": coerce_text(frame_binding.get("resolutionSource")) or "main_ctl_universal_contract",
    }


def build_universal_turn_contract(
    *,
    turn_id: str,
    user_prompt: str,
    base_deck: dict[str, Any] | None,
    decision: dict[str, Any] | None,
    evidence_plan: dict[str, Any] | None = None,
    turn_orientation: dict[str, Any] | None = None,
    memory_evidence_deck: dict[str, Any] | None = None,
) -> dict[str, Any]:
    base = base_deck if isinstance(base_deck, dict) else {}
    item = decision if isinstance(decision, dict) else {}
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    orientation = turn_orientation if isinstance(turn_orientation, dict) else {}
    memory_deck = memory_evidence_deck if isinstance(memory_evidence_deck, dict) else {}
    visible_transcript = base.get("visibleTranscriptLedger") if isinstance(base.get("visibleTranscriptLedger"), dict) else {}
    graph = base.get("selfObjectGraph") if isinstance(base.get("selfObjectGraph"), dict) else {}
    selection = base.get("selfIntrospectionSelection") if isinstance(base.get("selfIntrospectionSelection"), dict) else {}
    selected_graph_nodes = [
        coerce_text(node.get("nodeId"))
        for node in dict_list(selection.get("selectedGraphNodes"), max_items=12)
        if coerce_text(node.get("nodeId"))
    ]
    if not selected_graph_nodes:
        selected_graph_nodes = string_list(selection.get("selectedGraphNodeIds"), max_items=12)
    initial = plan.get("initialUnderstanding") if isinstance(plan.get("initialUnderstanding"), dict) else {}
    primary_intent = coerce_text(item.get("semanticFamily")) or coerce_text(initial.get("likelyFamilies")[0] if isinstance(initial.get("likelyFamilies"), list) and initial.get("likelyFamilies") else "")
    claim_ledger = compact_claims(item.get("answerClaimLedger"))
    candidate = coerce_text(item.get("candidateVisibleAnswer"))
    if (
        not claim_ledger
        and candidate
        and primary_intent in {"operator_evolution_contract_planning", "bounded_contract_drafting"}
    ):
        claim_ledger = [
            {
                "claimId": "operator_evolution_contract:draft_boundary",
                "claimType": "controller_contract_boundary",
                "claimText": "Visible answer is a bounded operator-evolution contract draft; it does not execute mutation, grant approval, write memory/doctrine, schedule, or widen authority.",
                "supportingFactIds": [
                    "operator_evolution_contract:authority_boundary",
                    "operator_evolution_contract:runner_boundary",
                    "commit_decision:authority_boundary",
                ],
                "inventoryFieldRef": "turnUnderstandingContract.answerSeed",
                "status": "bounded_by_controller_contract",
            }
        ]
    if not claim_ledger and candidate and primary_intent in IMAGINARIUM_BOUNDARY_INTENTS:
        claim_ledger = [
            {
                "claimId": "imaginarium_trace:mode_boundary",
                "claimType": "imaginarium_mode_boundary",
                "claimText": "Visible answer is a bounded Main/CTL Imaginarium-mode boundary answer; Imaginarium cannot speak, commit memory/doctrine/code, schedule, execute actions, mutate directly, or widen authority.",
                "supportingFactIds": [
                    "imaginarium_trace:authority_boundary",
                    "operator_evolution_contract:authority_boundary",
                    "commit_decision:authority_boundary",
                ],
                "inventoryFieldRef": "turnUnderstandingContract.answerSeed",
                "status": "bounded_by_controller_contract",
            }
        ]
    if not claim_ledger and candidate and primary_intent in HERMES_DONOR_BOUNDARY_INTENTS:
        claim_ledger = [
            {
                "claimId": "hermes_donor:registry_boundary",
                "claimType": "hermes_donor_registry_boundary",
                "claimText": "Visible answer is a bounded Hermes donor registry answer; P22 can record donor mechanism, skill, trajectory, or RL-signal evidence only and cannot execute skills, mutate code/memory/doctrine, schedule, train RL, route semantic meaning, or widen authority.",
                "supportingFactIds": [
                    "hermes_donor:authority_boundary",
                    "proposal_candidates:authority_boundary",
                    "operator_evolution_contract:authority_boundary",
                    "commit_decision:authority_boundary",
                ],
                "inventoryFieldRef": "turnUnderstandingContract.answerSeed",
                "status": "bounded_by_controller_contract",
            }
        ]
    if not claim_ledger and candidate and primary_intent in DREAMER_LITE_BOUNDARY_INTENTS:
        claim_ledger = [
            {
                "claimId": "dreamer_lite:rollout_boundary",
                "claimType": "dreamer_lite_rollout_boundary",
                "claimText": "Visible answer is a bounded Dreamer-Lite rollout answer; P23 can record expected-vs-observed rollout hypotheses only and cannot execute actions, mutate, schedule, speak, train DreamerV3, or activate neural CfC.",
                "supportingFactIds": [
                    "dreamer_lite:authority_boundary",
                    "proposal_candidates:authority_boundary",
                    "operator_evolution_contract:authority_boundary",
                    "commit_decision:authority_boundary",
                ],
                "inventoryFieldRef": "turnUnderstandingContract.answerSeed",
                "status": "bounded_by_controller_contract",
            }
        ]
    if not claim_ledger and candidate and primary_intent in DREAMERV3_CANDIDATE_BOUNDARY_INTENTS:
        claim_ledger = [
            {
                "claimId": "dreamerv3_candidate:dataset_boundary",
                "claimType": "dreamerv3_candidate_boundary",
                "claimText": "Visible answer is a bounded DreamerV3-style candidate answer; P24 can compile dataset/readiness/evaluation evidence only and cannot train or activate DreamerV3, execute actions, mutate, schedule, speak, or activate neural CfC.",
                "supportingFactIds": [
                    "dreamerv3_candidate:authority_boundary",
                    "dreamerv3_candidate:readiness_status",
                    "dreamer_lite:authority_boundary",
                    "commit_decision:authority_boundary",
                ],
                "inventoryFieldRef": "turnUnderstandingContract.answerSeed",
                "status": "bounded_by_controller_contract",
            }
        ]
    initial = plan.get("initialUnderstanding") if isinstance(plan.get("initialUnderstanding"), dict) else {}
    answer_disposition = coerce_text(orientation.get("answerDisposition")) or coerce_text(item.get("answerDisposition"))
    if answer_disposition not in ANSWER_DISPOSITIONS:
        if candidate and bool(item.get("unresolvedRequiredEvidence")):
            answer_disposition = "answer_with_limitation"
        elif candidate:
            answer_disposition = "direct_answer"
        else:
            answer_disposition = "concrete_clarification_required"
    needs_clarification = answer_disposition in {"concrete_clarification_required", "blocked_by_law"} or (not candidate and answer_disposition != "answer_with_limitation")
    clarification_question = ""
    if needs_clarification:
        clarification_question = (
            coerce_text(item.get("clarificationQuestion"))
            or coerce_text(plan.get("visibleAnswerScopeHint"))
            or "I need the specific visible item or missing evidence clarified before I answer."
        )
    orientation_frame_refs = string_list(orientation.get("selectedVisibleFrameRefs"), max_items=12)
    selected_frame_refs = selected_visible_frame_refs(item, visible_transcript) or orientation_frame_refs
    history_frame_ids = visible_history_frame_ids(visible_transcript) or selected_frame_refs or orientation_frame_refs
    contract = {
        "contractId": f"utc-{text_hash(stable_json_text({'turnId': turn_id, 'prompt': user_prompt, 'decision': item}) or uuid.uuid4().hex)}",
        "turnId": coerce_text(turn_id),
        "semanticOwner": "main_ctl",
        "operatorLanguageTurn": True,
        "inventoryId": coerce_text(item.get("inventoryId")) or coerce_text(base.get("inventoryId")),
        "contextInventoryId": coerce_text(item.get("contextInventoryId")) or coerce_text(base.get("contextInventoryId")),
        "selfObjectGraphId": coerce_text(graph.get("graphId")) or coerce_text(base.get("selfObjectGraphId")),
        "userPrompt": coerce_text(user_prompt),
        "visibleHistoryFrameIds": history_frame_ids,
        "primaryIntent": primary_intent,
        "userQuestion": coerce_text(item.get("primaryQuestion")) or coerce_text(initial.get("primaryQuestion")) or coerce_text(user_prompt),
        "referentBinding": normalize_referent_binding(item, visible_transcript),
        "deicticResolutions": dict_list(orientation.get("deicticResolutions"), max_items=12) or dict_list(item.get("deicticResolutions"), max_items=8),
        "selectedTruthSurfaces": string_list(item.get("requiredSurfaces"), max_items=12)
        or string_list(orientation.get("selectedTruthSurfaces"), max_items=12)
        or string_list([item.get("requiredSurfaceClass")], max_items=1),
        "selectedGraphNodeIds": selected_graph_nodes,
        "selectedMemoryRefs": string_list(item.get("requiredFactsForAnswer"), max_items=16)
        + string_list(item.get("supportingFacts"), max_items=16)
        + string_list(orientation.get("selectedMemoryRefs"), max_items=16)
        + string_list([mem.get("sliceId") for mem in (memory_deck.get("slices") if isinstance(memory_deck.get("slices"), list) else []) if isinstance(mem, dict)], max_items=16),
        "selectedVisibleFrameRefs": selected_frame_refs,
        "selectedInternalResidueRefs": selected_internal_residue_refs(visible_transcript),
        "turnOrientationFrame": orientation if isinstance(orientation, dict) else {},
        "answerDisposition": answer_disposition,
        "needsClarification": needs_clarification,
        "clarificationQuestion": clarification_question,
        "answerScope": coerce_text(item.get("answerScope")),
        "candidateVisibleAnswer": candidate,
        "claimLedger": claim_ledger,
        "forbiddenDriftClasses": string_list(item.get("forbiddenDrift"), max_items=12),
        "authorityChecks": ["main_ctl_semantic_owner", "controller_truth_validation", "visible_output_guard"],
        "confidence": max(0.0, min(1.0, coerce_float(item.get("confidence"), 0.72 if candidate else 0.25))),
        "createdAt": now_iso(),
    }
    return normalize_universal_turn_contract(contract)


def normalize_universal_turn_contract(value: Any) -> dict[str, Any]:
    item = value if isinstance(value, dict) else {}
    answer_disposition = coerce_text(item.get("answerDisposition"))
    if answer_disposition not in ANSWER_DISPOSITIONS:
        answer_disposition = "concrete_clarification_required" if bool(item.get("needsClarification")) else "direct_answer"
    return {
        "contractId": coerce_text(item.get("contractId")) or f"utc-{uuid.uuid4().hex[:16]}",
        "turnId": coerce_text(item.get("turnId")),
        "semanticOwner": "main_ctl",
        "operatorLanguageTurn": bool(item.get("operatorLanguageTurn", True)),
        "inventoryId": coerce_text(item.get("inventoryId")),
        "contextInventoryId": coerce_text(item.get("contextInventoryId")),
        "selfObjectGraphId": coerce_text(item.get("selfObjectGraphId")),
        "userPrompt": coerce_text(item.get("userPrompt")),
        "visibleHistoryFrameIds": string_list(item.get("visibleHistoryFrameIds"), max_items=24),
        "primaryIntent": coerce_text(item.get("primaryIntent")),
        "userQuestion": coerce_text(item.get("userQuestion")),
        "referentBinding": item.get("referentBinding") if isinstance(item.get("referentBinding"), dict) else {},
        "deicticResolutions": dict_list(item.get("deicticResolutions"), max_items=8),
        "selectedTruthSurfaces": string_list(item.get("selectedTruthSurfaces"), max_items=12),
        "selectedGraphNodeIds": string_list(item.get("selectedGraphNodeIds"), max_items=16),
        "selectedMemoryRefs": string_list(item.get("selectedMemoryRefs"), max_items=24),
        "selectedVisibleFrameRefs": string_list(item.get("selectedVisibleFrameRefs"), max_items=12),
        "selectedInternalResidueRefs": string_list(item.get("selectedInternalResidueRefs"), max_items=12),
        "turnOrientationFrame": item.get("turnOrientationFrame") if isinstance(item.get("turnOrientationFrame"), dict) else {},
        "answerDisposition": answer_disposition,
        "needsClarification": bool(item.get("needsClarification")),
        "clarificationQuestion": coerce_text(item.get("clarificationQuestion")),
        "answerScope": coerce_text(item.get("answerScope")),
        "candidateVisibleAnswer": coerce_text(item.get("candidateVisibleAnswer")),
        "claimLedger": compact_claims(item.get("claimLedger")),
        "forbiddenDriftClasses": string_list(item.get("forbiddenDriftClasses"), max_items=12),
        "authorityChecks": string_list(item.get("authorityChecks"), max_items=12),
        "confidence": max(0.0, min(1.0, coerce_float(item.get("confidence"), 0.0))),
        "createdAt": coerce_text(item.get("createdAt")) or now_iso(),
    }


def validate_universal_turn_contract(contract: dict[str, Any] | None) -> dict[str, Any]:
    item = normalize_universal_turn_contract(contract)
    issues: list[str] = []
    if item.get("semanticOwner") != "main_ctl":
        issues.append("semantic_owner_not_main_ctl")
    if not item.get("turnId"):
        issues.append("turn_id_missing")
    if not item.get("userPrompt"):
        issues.append("user_prompt_missing")
    if item.get("answerDisposition") not in ANSWER_DISPOSITIONS:
        issues.append("answer_disposition_invalid")
    if item.get("operatorLanguageTurn") and not item.get("visibleHistoryFrameIds"):
        issues.append("visible_history_frame_refs_missing")
    if not item.get("needsClarification") and not item.get("candidateVisibleAnswer"):
        issues.append("candidate_visible_answer_missing")
    if item.get("candidateVisibleAnswer"):
        issues.extend(me_anna_internal_notice_ledger.validate_no_visible_machinery_text(item.get("candidateVisibleAnswer")))
    if (
        not item.get("needsClarification")
        and not item.get("claimLedger")
        and item.get("primaryIntent") not in CLAIM_LEDGER_OPTIONAL_INTENTS
    ):
        issues.append("claim_ledger_missing")
    for surface in item.get("selectedTruthSurfaces") or []:
        if surface in EVIDENCE_ONLY_OWNER_SURFACES:
            issues.append(f"evidence_only_surface_as_truth_owner:{surface}")
    return {
        "status": "PASS" if not issues else "FAIL",
        "valid": not issues,
        "issues": issues,
        "summary": "Universal Main/CTL turn contract valid." if not issues else normalize_preview("; ".join(issues), 320),
        "contractId": item.get("contractId"),
    }


def validate_no_legacy_semantic_owner(bundle: dict[str, Any] | None) -> dict[str, Any]:
    item = bundle if isinstance(bundle, dict) else {}
    issues: list[str] = []
    operator_language = bool(item.get("operatorLanguageTurn", True))
    if not operator_language:
        return {"status": "PASS", "valid": True, "issues": [], "summary": "not operator language"}
    semantic_owner = coerce_text(item.get("semanticOwner"))
    authoritative_source = coerce_text(item.get("authoritativeSource"))
    semantic_family = coerce_text(item.get("semanticFamily"))
    for value in (semantic_owner, authoritative_source):
        if value in LEGACY_SEMANTIC_OWNERS:
            issues.append(f"legacy_semantic_owner:{value}")
    if semantic_family == "ordinary_execute" and semantic_owner != "main_ctl":
        issues.append("ordinary_execute_without_main_ctl_owner")
    return {
        "status": "PASS" if not issues else "FAIL",
        "valid": not issues,
        "issues": issues,
        "summary": "No legacy semantic owner." if not issues else normalize_preview("; ".join(issues), 320),
    }
