#!/usr/bin/env python3
"""Reality-grounded kernel validation helpers for Main/CTL structured decisions."""

from __future__ import annotations

from typing import Any

import me_anna_internalized_ownership_validators


SELF_RELATED_FAMILIES = {
    "self_purpose",
    "self_identity",
    "name_doctrine",
    "self_topology",
    "architect_mind",
    "organ_inventory",
}
OPERATOR_CONTEXT_FAMILIES = {
    "operator_context",
}

LOCAL_SELF_SURFACES = {
    "current_self_identity",
    "current_self_topology",
    "quoted_artifact_forensics",
    "recent_followup_carry",
    "legacy_fallback",
    "self_turn_unbound",
}


def coerce_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def canonical_required_surface_class(value: Any) -> str:
    raw = coerce_text(value)
    return {
        "controller_context_and_self": "current_operator_context",
        "controller_context_and_controller_self": "current_operator_context",
        "current_operator_context_inventory": "current_operator_context",
        "current_operator_context_truth": "current_operator_context",
        "current_operator_context_with_visible_grounding": "current_operator_context",
        "current_operator_truth": "current_operator_context",
        "current_operator_truth_surface": "current_operator_context",
        "current_operator_truth_surfaces": "current_operator_context",
        "current_operator_truth_with_self_authority_boundary": "current_operator_context",
        "current operator truth surfaces": "current_operator_context",
    }.get(raw, raw)


def coerce_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def main_ctl_decision_from_runtime(runtime: dict[str, Any] | None) -> dict[str, Any]:
    state = runtime if isinstance(runtime, dict) else {}
    decision = state.get("mainCtlDecision")
    if isinstance(decision, dict) and decision:
        return decision
    shadow = state.get("mainCtlShadow") if isinstance(state.get("mainCtlShadow"), dict) else {}
    decision = shadow.get("mainCtlDecision")
    if isinstance(decision, dict) and decision:
        return decision
    decision = shadow.get("semanticDraft")
    if isinstance(decision, dict) and decision:
        return decision
    return {}


def evidence_deck_from_runtime(runtime: dict[str, Any] | None) -> dict[str, Any]:
    state = runtime if isinstance(runtime, dict) else {}
    deck = state.get("evidenceDeck")
    if isinstance(deck, dict) and deck:
        return deck
    shadow = state.get("mainCtlShadow") if isinstance(state.get("mainCtlShadow"), dict) else {}
    deck = shadow.get("evidenceDeck")
    if isinstance(deck, dict):
        return deck
    return {"facts": [], "excludedFacts": [], "unresolvedRequests": []}


def base_deck_from_runtime(runtime: dict[str, Any] | None) -> dict[str, Any]:
    state = runtime if isinstance(runtime, dict) else {}
    deck = state.get("baseDeck")
    if isinstance(deck, dict) and deck:
        return deck
    shadow = state.get("mainCtlShadow") if isinstance(state.get("mainCtlShadow"), dict) else {}
    deck = shadow.get("baseDeck")
    if isinstance(deck, dict):
        return deck
    return {"prompt": coerce_text(state.get("prompt"))}


def validate_claim(claim: dict[str, Any], facts: dict[str, dict[str, Any]], base_deck: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    claim_id = coerce_text(claim.get("claimId")) or "<unknown>"
    required_role = coerce_text(claim.get("requiresSourceRole"))
    supporting = [coerce_text(item) for item in coerce_list(claim.get("supportingFactIds")) if coerce_text(item)]
    if required_role and not supporting and not bool(claim.get("allowedIfUnsupported")):
        issues.append(f"claim_unsupported:{claim_id}")
    for fact_id in supporting:
        fact = facts.get(fact_id)
        if not isinstance(fact, dict):
            issues.append(f"claim_fact_missing:{claim_id}:{fact_id}")
            continue
        source_role = coerce_text(fact.get("sourceRole") or fact.get("source_role"))
        if required_role and source_role != required_role:
            issues.append(
                f"claim_source_role_violation:{claim_id}:{fact_id}:{source_role}!={required_role}"
            )
    inventory_ref = coerce_text(claim.get("inventoryFieldRef"))
    if (
        coerce_text(claim.get("claimType")) in {"self_identity", "self_purpose", "name_meaning", "topology_claim"}
        and not inventory_ref
        and not bool(claim.get("allowedIfUnsupported"))
    ):
        issues.append(f"self_claim_missing_inventory_ref:{claim_id}")
    if required_role == "operator" and not supporting and not bool(claim.get("allowedIfUnsupported")):
        issues.append(f"operator_claim_missing_operator_fact:{claim_id}")
    return issues


def decision_explicitly_limits_due_to_missing_evidence(decision: dict[str, Any]) -> bool:
    item = decision if isinstance(decision, dict) else {}
    provisional = item.get("provisionalAnswerContract") if isinstance(item.get("provisionalAnswerContract"), dict) else {}
    status = coerce_text(provisional.get("status")).lower()
    answer_mode = coerce_text(provisional.get("answerMode")).lower()
    candidate = coerce_text(item.get("candidateVisibleAnswer")).lower()
    if status == "insufficient_evidence":
        return True
    if answer_mode == "limitations_only":
        return True
    if answer_mode == "bounded_insufficient_evidence" and bool(provisional.get("mustInclude")) and bool(provisional.get("mustNotInclude")):
        return True
    if bool(provisional.get("allowedBecauseEvidenceMissing")):
        return True
    if bool(provisional.get("mustAcknowledgeMissingProof")):
        return True
    if bool(provisional.get("mustAcknowledgeMissingSpecifics")):
        return True
    if coerce_text(provisional.get("allowed")) and (coerce_text(provisional.get("notAllowed")) or coerce_text(provisional.get("disallowed"))):
        return True
    if bool(provisional.get("mayAnswerNow")) and coerce_text(provisional.get("answerType")).lower() in {"clarifying_repair_invitation", "bounded_repair_guidance"}:
        return True
    if bool(provisional.get("canAnswerNow")) and coerce_text(provisional.get("answerType")).lower() == "bounded conditional guidance" and bool(provisional.get("mustIncludeRequestForSpecificDisputedClaim")):
        return True
    if bool(provisional.get("mustAcknowledgeMissingContext")) and bool(provisional.get("mustRequestSpecificDisagreementDetails")):
        return True
    if bool(coerce_list(provisional.get("canCommit"))) and bool(coerce_list(provisional.get("cannotCommit"))) and coerce_text(provisional.get("visibleAnswerGoal")):
        return True
    if coerce_text(provisional.get("mode")).lower() == "clarify_before_commit" and (
        (coerce_text(provisional.get("allowedClaimLevel")) and coerce_text(provisional.get("disallowedClaimLevel")))
        or (bool(provisional.get("mayStateLikelyCandidate")) and bool(provisional.get("mustAvoidDefiniteReferentClaim")) and bool(provisional.get("shouldRequestUserDisambiguation")))
    ):
        return True
    if coerce_text(provisional.get("goal")) and bool(provisional.get("mustInclude")) and bool(provisional.get("mustAvoid")) and any(
        token in candidate for token in ("i don't have", "i don’t have", "i do not have", "missing context", "missing details", "do not invent", "don’t invent")
    ):
        return True
    if coerce_text(provisional.get("visibleOutcome")).lower() == "cannot_prove_from_current_evidence":
        return True
    if provisional.get("mayAnswerDirectly") is False and coerce_text(provisional.get("otherwise")):
        return True
    if bool(provisional.get("mayAnswerThenAsUnresolved")):
        return True
    if bool(provisional.get("mustQualifyHistoricalGap")):
        return True
    if any(token in candidate for token in ("i can't", "i can’t", "i cannot", "isn't present", "not available in the evidence", "shouldn't guess", "won't fabricate", "won’t fabricate")):
        return True
    return False


def decision_contract_requests_list_like_answer(decision: dict[str, Any]) -> bool:
    item = decision if isinstance(decision, dict) else {}
    parts: list[str] = [
        coerce_text(item.get("primaryQuestion")),
        coerce_text(item.get("answerScope")),
    ]
    for key in ("secondaryQuestionParts", "styleObligations"):
        parts.extend(coerce_text(value) for value in coerce_list(item.get(key)))
    contract_text = " ".join(part for part in parts if part).lower()
    if not contract_text:
        return False
    return any(
        marker in contract_text
        for marker in (
            " list",
            "list ",
            "itemized",
            "enumerat",
            "all preserved",
            "all available",
            "all known",
            "overview of",
            "list or overview",
        )
    )


def candidate_defers_declared_list_like_answer(decision: dict[str, Any]) -> bool:
    if not decision_contract_requests_list_like_answer(decision):
        return False
    candidate = coerce_text((decision or {}).get("candidateVisibleAnswer") or (decision or {}).get("finalCandidateAnswer")).lower()
    if not candidate:
        return False
    deferral_markers = (
        "if you want, i can",
        "if you want i can",
        "i can now give you",
        "i can give the gist",
        "i can give you the gist",
        "would you like",
    )
    list_markers = ("list", "itemized", "items", "all the", "longer")
    return any(marker in candidate for marker in deferral_markers) and any(marker in candidate for marker in list_markers)


def validate_main_ctl_decision(
    decision: dict[str, Any],
    evidence_deck: dict[str, Any],
    base_deck: dict[str, Any],
    *,
    visible_answer: str | None = None,
    authoritative: bool = False,
) -> dict[str, Any]:
    issues: list[str] = []
    item = decision if isinstance(decision, dict) else {}
    if not item:
        return {"status": "FAIL", "issues": ["decision_missing"]}

    semantic_owner = coerce_text(item.get("semanticOwner"))
    if semantic_owner != "main_ctl":
        issues.append("semantic_owner_not_main_ctl")

    family = coerce_text(item.get("semanticFamily"))
    inventory_id = coerce_text(item.get("inventoryId"))
    if family in SELF_RELATED_FAMILIES and not inventory_id:
        issues.append("self_related_missing_inventoryId")
    base_inventory_id = coerce_text(base_deck.get("inventoryId"))
    if inventory_id and base_inventory_id and inventory_id != base_inventory_id:
        issues.append("inventory_mismatch_against_base_deck")

    owner_surface = coerce_text(item.get("finalAnswerOwnerSurface"))
    if owner_surface in LOCAL_SELF_SURFACES:
        issues.append(f"local_self_surface_direct_owner:{owner_surface}")
    context_inventory_id = coerce_text(item.get("contextInventoryId"))
    base_context_inventory_id = coerce_text(base_deck.get("contextInventoryId"))
    required_surface_class = canonical_required_surface_class(item.get("requiredSurfaceClass"))
    query_subtype = coerce_text(item.get("controllerTruthQuerySubtype"))
    if family == "operator_relationship" and owner_surface == "canonical_self_inventory":
        issues.append("operator_relationship_misbound_to_canonical_self_inventory")
    if family in OPERATOR_CONTEXT_FAMILIES and not context_inventory_id:
        issues.append("operator_context_missing_contextInventoryId")
    if context_inventory_id and base_context_inventory_id and context_inventory_id != base_context_inventory_id:
        issues.append("context_inventory_mismatch_against_base_deck")
    if family in OPERATOR_CONTEXT_FAMILIES and owner_surface == "current_self_runtime":
        issues.append("operator_context_misbound_to_current_self_runtime")
    if family in OPERATOR_CONTEXT_FAMILIES and required_surface_class == "current_self_runtime":
        issues.append("operator_context_required_surface_is_current_self_runtime")
    if family in OPERATOR_CONTEXT_FAMILIES and owner_surface != "current_operator_context":
        issues.append(f"operator_context_wrong_owner_surface:{owner_surface or 'none'}")
    if family in OPERATOR_CONTEXT_FAMILIES and required_surface_class not in {"current_operator_context", ""}:
        issues.append(f"operator_context_wrong_required_surface:{required_surface_class}")
    valid_subtypes = {
        "operator_relationship_query",
        "pending_operator_directive_query",
        "active_operator_directive_query",
        "runtime_policy_override_query",
    }
    if family in OPERATOR_CONTEXT_FAMILIES and query_subtype not in valid_subtypes:
        issues.append("operator_context_missing_or_invalid_query_subtype")

    facts = {
        coerce_text(fact.get("factId") or fact.get("fact_id")): fact
        for fact in coerce_list(evidence_deck.get("facts"))
        if isinstance(fact, dict) and coerce_text(fact.get("factId") or fact.get("fact_id"))
    }
    for claim in coerce_list(item.get("answerClaimLedger")):
        if isinstance(claim, dict):
            issues.extend(validate_claim(claim, facts, base_deck))

    unresolved = coerce_list(evidence_deck.get("unresolvedRequests"))
    unresolved.extend(coerce_list(item.get("unresolvedRequiredEvidence")))
    if authoritative and unresolved and not decision_explicitly_limits_due_to_missing_evidence(item):
        issues.append("unresolved_required_evidence_authoritative")

    candidate_answer = coerce_text(item.get("candidateVisibleAnswer") or item.get("finalCandidateAnswer"))
    prompt_text = coerce_text(base_deck.get("prompt"))
    if not candidate_answer:
        issues.append("candidate_visible_answer_empty")
    if visible_answer is not None and not coerce_text(visible_answer):
        issues.append("assistantText_empty")
    if candidate_answer and prompt_text and candidate_answer == prompt_text:
        issues.append("prompt_echo_fail_closed")
    if candidate_defers_declared_list_like_answer(item):
        issues.append("declared_list_request_deferred_in_visible_answer")

    used_fact_ids = {
        coerce_text(fact_id)
        for fact_id in [*coerce_list(item.get("requiredFactsForAnswer")), *coerce_list(item.get("supportingFacts"))]
        if coerce_text(fact_id)
    }
    lowered_candidate = candidate_answer.lower()
    operator_said_supported = not ("you said" in lowered_candidate)
    for fact_id in used_fact_ids:
        fact = facts.get(fact_id)
        if not isinstance(fact, dict):
            issues.append(f"used_fact_not_found:{fact_id}")
            continue
        if bool(fact.get("canSupportOperatorSaidClaim") or fact.get("can_support_operator_said_claim")):
            operator_said_supported = True
    if "you said" in lowered_candidate and not operator_said_supported:
        issues.append("operator_claim_lacks_operator_proof")

    return {"status": "PASS" if not issues else "FAIL", "issues": issues}


def audit_final_visible_answer(runtime: dict[str, Any] | None, visible_answer: str) -> dict[str, Any]:
    decision = main_ctl_decision_from_runtime(runtime)
    if not decision:
        return {"status": "SKIP", "issues": ["main_ctl_decision_missing"], "applicable": False}
    evidence_deck = evidence_deck_from_runtime(runtime)
    base_deck = base_deck_from_runtime(runtime)
    result = validate_main_ctl_decision(
        decision,
        evidence_deck,
        base_deck,
        visible_answer=visible_answer,
        authoritative=bool(((runtime or {}).get("mainCtlAuthoritative"))),
    )
    state = runtime if isinstance(runtime, dict) else {}
    evidence = state.get("turnUnderstandingEvidence") if isinstance(state.get("turnUnderstandingEvidence"), dict) else {}
    advisory_artifacts = [
        state.get("latestBackvoiceConsultContract") if isinstance(state.get("latestBackvoiceConsultContract"), dict) else {},
        state.get("latestBackvoiceAdvisoryThought") if isinstance(state.get("latestBackvoiceAdvisoryThought"), dict) else {},
        state.get("latestMainCtlIntegrationDecision") if isinstance(state.get("latestMainCtlIntegrationDecision"), dict) else {},
        evidence.get("backvoiceConsultContract") if isinstance(evidence.get("backvoiceConsultContract"), dict) else {},
        evidence.get("backvoiceAdvisoryThought") if isinstance(evidence.get("backvoiceAdvisoryThought"), dict) else {},
        evidence.get("mainCtlIntegrationDecision") if isinstance(evidence.get("mainCtlIntegrationDecision"), dict) else {},
    ]
    internalization_issues: list[str] = []
    seen: set[str] = set()
    for artifact in advisory_artifacts:
        if not artifact:
            continue
        for issue in me_anna_internalized_ownership_validators.validate_backvoice_internalization(artifact):
            if issue and issue not in seen:
                seen.add(issue)
                internalization_issues.append(issue)
    issues = coerce_list(result.get("issues")) + internalization_issues
    return {
        "status": "PASS" if not issues else "FAIL",
        "issues": issues,
        "applicable": True,
    }
