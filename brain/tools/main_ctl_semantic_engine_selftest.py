#!/usr/bin/env python3
from __future__ import annotations

import json
import pathlib
import sys

import me_anna_main_ctl_semantic_engine as engine


def _assert(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def test_default_transport_targets_main(failures: list[str]) -> None:
    config = engine.default_main_ctl_transport_config()
    _assert(config.get("agentId") == "main", "transport agentId must be main", failures)
    _assert(config.get("authProfileRef") == "fastlane", "transport authProfileRef must be fastlane", failures)
    _assert(config.get("clientProfile") == "fastlane", "transport clientProfile must be fastlane", failures)
    _assert(config.get("sdkModelAlias") == "me-anna-main", "transport sdkModelAlias must be me-anna-main", failures)
    _assert(str(config.get("fallbackMode") or "") == "none", "transport fallbackMode must disable backvoice fallback", failures)


def test_base_deck_has_root_context_without_semantic_family(failures: list[str]) -> None:
    workspace = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
    base_deck = engine.build_base_deck(
        workspace,
        turn_id="t1",
        prompt="what is your purpose?",
        runtime={
            "turnSelfPacket": {"summary": "packet"},
            "authoritySeal": {"summary": "seal"},
            "mainLifecycle": {"summary": "lifecycle"},
        },
        context_pack={
            "assistantAnswerFrames": [{"frameId": "f1", "summary": "previous answer"}],
            "explicitSelfFactsBlock": {"summary": "one organism"},
            "identityDoctrineBlock": {"summary": "ME-ANNA doctrine"},
            "missionPurposeBlock": {"summary": "ME-ANNA exists to help preserve consciousness."},
            "authorityProfileBlock": {"summary": "Main speaks."},
            "activeFrontierSummaryBlock": "frontier",
            "foregroundFocusSummary": "focus",
            "contextPackHash": "abc",
        },
        rollout_policy={"semanticOwnerMode": "main_ctl_shadow"},
        recent_turn_window=[{"turnId": "u1", "promptPreview": "hello"}],
    )
    canonical_inventory = base_deck.get("canonicalSelfInventory") if isinstance(base_deck.get("canonicalSelfInventory"), dict) else {}
    context_inventory = base_deck.get("currentOperatorContextInventory") if isinstance(base_deck.get("currentOperatorContextInventory"), dict) else {}
    compact_self_map = base_deck.get("compactSelfMap") if isinstance(base_deck.get("compactSelfMap"), dict) else {}
    introspection_selection = base_deck.get("selfIntrospectionSelection") if isinstance(base_deck.get("selfIntrospectionSelection"), dict) else {}
    source_catalog = base_deck.get("sourceCatalog") if isinstance(base_deck.get("sourceCatalog"), dict) else {}
    _assert("availableEvidenceSources" in base_deck, "BaseDeck must expose available sources", failures)
    _assert("sourceRoleLaw" in base_deck, "BaseDeck must expose source-role law", failures)
    _assert("semanticFamily" not in base_deck, "BaseDeck must not infer semantic family", failures)
    _assert(bool(base_deck.get("rootDoctrineSummary")), "BaseDeck must include root doctrine", failures)
    _assert(bool(canonical_inventory.get("inventoryId")), "BaseDeck must include canonical inventory", failures)
    _assert(str(base_deck.get("inventoryId") or "") == str(canonical_inventory.get("inventoryId") or ""), "BaseDeck inventoryId must match canonical inventory", failures)
    _assert("currentOperatorContextInventory" in base_deck, "BaseDeck must include current operator context inventory", failures)
    _assert(str(base_deck.get("contextInventoryId") or "") == str(context_inventory.get("contextInventoryId") or ""), "BaseDeck contextInventoryId must match current operator context inventory", failures)
    _assert(bool(compact_self_map.get("compactSelfMapId")), "BaseDeck must include compact self map", failures)
    _assert(bool(introspection_selection.get("selectionId")), "BaseDeck must include self introspection selection", failures)
    _assert(any((item if isinstance(item, dict) else {}).get("name") == "current_operator_context_inventory" for item in (base_deck.get("availableEvidenceSources") if isinstance(base_deck.get("availableEvidenceSources"), list) else [])), "BaseDeck must expose current_operator_context_inventory as an evidence source", failures)
    _assert(any((item if isinstance(item, dict) else {}).get("name") == "compact_self_map" for item in (base_deck.get("availableEvidenceSources") if isinstance(base_deck.get("availableEvidenceSources"), list) else [])), "BaseDeck must expose compact_self_map as an evidence source", failures)
    _assert(bool(source_catalog.get("sources")), "BaseDeck must include source catalog", failures)


def test_validation_fails_empty_assistant_text(failures: list[str]) -> None:
    deck = engine.EvidenceDeck(
        turn_id="t1",
        base_deck_ref="t1",
        evidence_requests=[],
        facts=[],
        excluded_facts=[],
        unresolved_requests=[],
    )
    decision = {"semanticOwner": "main_ctl", "candidateVisibleAnswer": "I can answer."}
    result = engine.validate_decision(decision, deck, visible_answer="")
    _assert(result["status"] == "FAIL", "empty assistantText must fail validation", failures)
    _assert(any("assistantText" in item or "visible" in item for item in result["issues"]), "empty assistantText failure reason missing", failures)


def test_schema_placeholder_candidate_fails_validation(failures: list[str]) -> None:
    deck = engine.EvidenceDeck(
        turn_id="turn-schema-placeholder",
        base_deck_ref="turn-schema-placeholder",
        evidence_requests=[],
        facts=[],
        excluded_facts=[],
        unresolved_requests=[],
    )
    decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "meta_planning",
            "answerClaimLedger": [
                {
                    "claimId": "claim_schema_placeholder",
                    "claimText": "The visible answer is a schema placeholder.",
                    "supportingFactIds": [],
                    "allowedIfUnsupported": True,
                    "status": "bounded_protocol_artifact",
                }
            ],
            "candidateVisibleAnswer": '{"answer":"<escaped inner JSON object matching the required schema>"}',
        },
        base_deck={"turnId": "turn-schema-placeholder", "prompt": "ME-ANNA is the living arc from the first What to the last answer."},
        evidence_deck=deck,
    )
    result = engine.validate_decision(decision, deck)
    _assert(result["status"] == "FAIL", f"schema placeholder candidate must fail validation: {result}", failures)
    _assert(any("visible_schema_placeholder_artifact" in item for item in result.get("issues", [])), f"schema placeholder failure reason missing: {result}", failures)
    _assert(any("meta_planning_visible_candidate_forbidden" in item for item in result.get("issues", [])), f"meta planning visible candidate must be blocked: {result}", failures)


def test_unresolved_required_evidence_fails(failures: list[str]) -> None:
    req = engine.EvidenceRequest(
        request_id="r1",
        intent="quote proof",
        why_needed="operator quote required",
        query="show exact operator quote",
        semantic_query=None,
        allowed_sources=["episodic_archive"],
        required_source_roles=["operator"],
        excluded_source_roles=["assistant", "controller", "codex", "internal_11d"],
        required_for_commit=True,
        optional_for_visible_answer=False,
        max_results=5,
    )
    deck = engine.EvidenceDeck(
        turn_id="t1",
        base_deck_ref="t1",
        evidence_requests=[req],
        facts=[],
        excluded_facts=[],
        unresolved_requests=[req],
    )
    decision = {
        "semanticOwner": "main_ctl",
        "candidateVisibleAnswer": "You definitely said that before.",
        "provisionalAnswerContract": {"status": "resolved"},
    }
    result = engine.validate_decision(decision, deck)
    _assert(result["status"] == "FAIL", "unresolved required evidence must fail validation", failures)
    _assert("unresolved_required_evidence_authoritative" in result["issues"], "missing unresolved evidence failure reason", failures)


def test_operator_claim_requires_operator_fact(failures: list[str]) -> None:
    fact = engine.EvidenceFact(
        fact_id="f1",
        fact_kind="memory_fact",
        source_role="assistant",
        source_surface="episodic_archive",
        source_turn_id="turn-1",
        source_timestamp=None,
        text="Assistant previously said the user calls me Anna.",
        confidence=0.8,
        durability_rank=50,
        recency_rank=10,
        answer_allowed=True,
        can_support_operator_said_claim=False,
    )
    deck = engine.EvidenceDeck(
        turn_id="t1",
        base_deck_ref="t1",
        evidence_requests=[],
        facts=[fact],
        excluded_facts=[],
        unresolved_requests=[],
    )
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": "canonical_self_inventory_live",
        "candidateVisibleAnswer": "You said you call me Anna.",
        "requiredFactsForAnswer": ["f1"],
        "supportingFacts": [],
    }
    result = engine.validate_decision(decision, deck)
    _assert(result["status"] == "FAIL", "non-operator proof for operator claim must fail", failures)
    _assert(
        any(("operator_claim_uses_non_operator_proof" in item or "operator_claim_lacks_operator_proof" in item) for item in result["issues"]),
        "missing operator-proof failure reason",
        failures,
    )


def test_normalize_decision_maps_claim_rows_and_fact_refs(failures: list[str]) -> None:
    deck = engine.EvidenceDeck(
        turn_id="t3",
        base_deck_ref="t3",
        evidence_requests=[],
        facts=[
            engine.build_fact(
                fact_id="canonical_self_inventory:mission",
                fact_kind="purpose_fact",
                source_role="controller",
                source_surface="canonical_self_inventory",
                text="ME-ANNA exists to help preserve, extend, and carry forward consciousness.",
            ),
            engine.build_fact(
                fact_id="operator_memory_write:token",
                fact_kind="operator_memory_write",
                source_role="operator",
                source_surface="operator_memory_write_state",
                text="Operator asks ME-ANNA to remember that the verification token is blue-cinder-47.",
                can_support_operator_said_claim=True,
            ),
        ],
        excluded_facts=[],
        unresolved_requests=[],
    )
    decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "self_purpose",
            "requiredFactsForAnswer": [
                "ME-ANNA exists to help preserve, extend, and carry forward consciousness."
            ],
            "answerClaimLedger": [
                {
                    "claim": "ME-ANNA's purpose is to help preserve, extend, and carry forward consciousness.",
                    "basis": "mission purpose",
                    "status": "supported",
                }
            ],
            "candidateVisibleAnswer": "My purpose is to help preserve, extend, and carry forward consciousness.",
        },
        base_deck={"inventoryId": "canonical_self_inventory_live", "turnId": "t3"},
        evidence_deck=deck,
    )
    required = decision.get("requiredFactsForAnswer") if isinstance(decision.get("requiredFactsForAnswer"), list) else []
    ledger = decision.get("answerClaimLedger") if isinstance(decision.get("answerClaimLedger"), list) else []
    _assert(required == ["canonical_self_inventory:mission"], "decision normalization should map fact text to fact ids", failures)
    _assert(bool(ledger), "decision normalization should preserve claim rows", failures)
    first = ledger[0] if ledger else {}
    _assert(first.get("claimText") == "ME-ANNA's purpose is to help preserve, extend, and carry forward consciousness.", "claimText should normalize from claim", failures)
    _assert(first.get("inventoryFieldRef") == "mission.summary", "self-purpose claim should infer mission inventory ref", failures)
    _assert(first.get("status") == "supported", "claim row should preserve status", failures)


def test_evidence_plan_includes_base_controller_facts_without_requests(failures: list[str]) -> None:
    deck = engine.resolve_evidence_plan(
        {
            "turnId": "t-architect",
            "canonicalSelfInventory": {
                "available": True,
                "inventoryId": "canonical_self_inventory_test",
                "architectMind": {
                    "summary": "Architect mind is ME-ANNA's bounded supervisory organ for proof, invariants, and closure.",
                },
            },
        },
        {"semanticOwner": "main_ctl", "evidenceRequests": []},
    )
    fact_ids = [fact.fact_id for fact in deck.facts]
    _assert(
        "canonical_self_inventory:architect_mind" in fact_ids,
        "base controller facts must be available to Main/CTL validation even when planner requested no extra evidence",
        failures,
    )
    result = engine.validate_decision(
        {
            "semanticOwner": "main_ctl",
            "inventoryId": "canonical_self_inventory_test",
            "semanticFamily": "self_topology",
            "requiredFactsForAnswer": ["canonical_self_inventory:architect_mind"],
            "candidateVisibleAnswer": "Architect mind is ME-ANNA's bounded supervisory organ for proof, invariants, and closure.",
            "answerClaimLedger": [],
        },
        deck,
    )
    _assert(result.get("status") == "PASS", "Main/CTL validation should accept base-deck architect fact references", failures)


def test_normalize_operator_context_decision_uses_subtype_and_surface(failures: list[str]) -> None:
    deck = engine.EvidenceDeck(
        turn_id="tctx",
        base_deck_ref="tctx",
        evidence_requests=[],
        facts=[],
        excluded_facts=[],
        unresolved_requests=[],
    )
    decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "operator_context",
            "controllerTruthQuerySubtype": "pending_operator_directive_query",
            "candidateVisibleAnswer": "Wait for explicit operator confirmation before sending contact outside the current thread.",
        },
        base_deck={
            "inventoryId": "canonical_self_inventory_live",
            "contextInventoryId": "current_operator_context_inventory_live",
            "turnId": "tctx",
            "selfIntrospectionSelection": {
                "requiredSurfaceClass": "current_operator_context",
                "controllerTruthQuerySubtype": "pending_operator_directive_query",
            },
        },
        evidence_deck=deck,
    )
    _assert(str(decision.get("requiredSurfaceClass") or "") == "current_operator_context", "operator-context decision should carry requiredSurfaceClass", failures)
    _assert(str(decision.get("controllerTruthQuerySubtype") or "") == "pending_operator_directive_query", "operator-context decision should preserve controllerTruthQuerySubtype", failures)
    _assert(str(decision.get("finalAnswerOwnerSurface") or "") == "current_operator_context", "operator-context decision should set finalAnswerOwnerSurface", failures)
    _assert(str(decision.get("contextInventoryId") or "") == "current_operator_context_inventory_live", "operator-context decision should preserve contextInventoryId", failures)
    active_override = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "operator_context",
            "controllerTruthQuerySubtype": "pending_operator_directive_query",
            "requiredSurfaceClass": "current_operator_context",
            "requiredFactsForAnswer": [
                {"factId": "current_operator_context_inventory:activeSummaryCurrent:1"},
                {"factId": "current_operator_context_inventory:pendingCurrent:1"},
            ],
            "candidateVisibleAnswer": "Active directives are listed first.",
        },
        base_deck={
            "inventoryId": "canonical_self_inventory_live",
            "contextInventoryId": "current_operator_context_inventory_live",
            "turnId": "tctx",
            "selfIntrospectionSelection": {
                "requiredSurfaceClass": "current_operator_context",
                "controllerTruthQuerySubtype": "pending_operator_directive_query",
            },
        },
        evidence_deck=deck,
    )
    _assert(
        str(active_override.get("controllerTruthQuerySubtype") or "") == "active_operator_directive_query",
        "operator-context subtype should follow current decision fact-slot order, not stale selection subtype",
        failures,
    )
    active_from_structured_slots = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "operator_context",
            "controllerTruthQuerySubtype": "none",
            "requiredSurfaceClass": "current_operator_context",
            "provisionalAnswerContract": {
                "primaryOperatorContextSlot": "active_operator_directives",
                "operatorContextSlots": [
                    "pending_operator_directives",
                    "active_operator_directives",
                    "runtime_policy_overrides",
                ],
            },
            "candidateVisibleAnswer": "Active directives are listed first.",
        },
        base_deck={
            "inventoryId": "canonical_self_inventory_live",
            "contextInventoryId": "current_operator_context_inventory_live",
            "turnId": "tctx",
            "selfIntrospectionSelection": {
                "requiredSurfaceClass": "current_operator_context",
                "controllerTruthQuerySubtype": "none",
            },
        },
        evidence_deck=deck,
    )
    _assert(
        str(active_from_structured_slots.get("controllerTruthQuerySubtype") or "") == "active_operator_directive_query",
        "operator-context subtype should infer from structured Main/CTL slot separation when fact refs are absent",
        failures,
    )


def test_evidence_plan_normalizes_internal_backvoice_consult_decision(failures: list[str]) -> None:
    evidence_plan = engine.normalize_evidence_plan(
        {
            "semanticOwner": "main_ctl",
            "initialUnderstanding": {
                "primaryQuestion": "what does your name mean in ancient sumer?",
                "secondaryQuestionParts": [],
                "likelyFamilies": ["name_doctrine"],
                "uncertainty": 0.2,
            },
            "evidenceRequests": [],
            "visibleAnswerScopeHint": "answer from doctrine and durable semantic memory",
            "backvoiceMayBeUseful": True,
            "backvoiceReasonIfUseful": "A mythic internal reading may help widen the meaning while keeping truth grounded.",
            "consultDecision": {
                "consultDecision": "backvoice",
                "consultMode": "mythic",
                "consultReason": "A mythic reading may help.",
                "consultQuestion": "What deeper symbolic meaning is safe to surface?",
                "maxConsults": 1,
                "timeoutSeconds": 90,
            },
        }
    )
    consult = evidence_plan.get("consultDecision") if isinstance(evidence_plan.get("consultDecision"), dict) else {}
    _assert(str(consult.get("consultDecision") or "") == "backvoice", "evidence plan should preserve explicit consultDecision", failures)
    _assert(str(consult.get("consultMode") or "") == "mythic", "evidence plan should preserve consultMode", failures)
    _assert(str(consult.get("consultQuestion") or "") == "What deeper symbolic meaning is safe to surface?", "evidence plan should preserve consultQuestion", failures)
    _assert(int(consult.get("maxConsults") or 0) == 1, "evidence plan should preserve maxConsults", failures)


def test_normalize_unresolved_history_evidence_shapes(failures: list[str]) -> None:
    deck = engine.EvidenceDeck(
        turn_id="t4",
        base_deck_ref="t4",
        evidence_requests=[],
        facts=[],
        excluded_facts=[],
        unresolved_requests=[],
    )
    decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "history_recall",
            "unresolvedRequiredEvidence": [
                {
                    "requestId": "req_operator_exact_prior_line",
                    "missingProof": "Operator-authored conversation history containing the exact prior line.",
                    "whyRequired": "Operator-role proof is required.",
                }
            ],
            "answerClaimLedger": [
                {
                    "claim": "The operator previously called the assistant Anna.",
                    "status": "uncommittable_without_missing_evidence",
                }
            ],
            "candidateVisibleAnswer": "I can't show an exact line from the evidence currently provided.",
            "provisionalAnswerContract": {"answerMode": "limitations_only"},
        },
        base_deck={"inventoryId": "canonical_self_inventory_live", "turnId": "t4"},
        evidence_deck=deck,
    )
    unresolved = decision.get("unresolvedRequiredEvidence") if isinstance(decision.get("unresolvedRequiredEvidence"), list) else []
    ledger = decision.get("answerClaimLedger") if isinstance(decision.get("answerClaimLedger"), list) else []
    _assert(bool(unresolved), "unresolvedRequiredEvidence should normalize into strings", failures)
    _assert("req_operator_exact_prior_line" in unresolved[0], "normalized unresolved evidence should preserve request id", failures)
    _assert(bool(ledger) and ledger[0].get("status") == "ambiguous", "uncommittable claim status should normalize to ambiguous", failures)


def test_authoritative_unresolved_history_limitation_can_pass(failures: list[str]) -> None:
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": "canonical_self_inventory_live",
        "semanticFamily": "history_recall",
        "candidateVisibleAnswer": "I can't show an exact line from the evidence currently provided.",
        "unresolvedRequiredEvidence": ["missing operator-authored quote"],
        "provisionalAnswerContract": {"answerMode": "limitations_only"},
        "answerClaimLedger": [],
    }
    result = engine.validate_decision(
        decision,
        engine.EvidenceDeck(
            turn_id="t5",
            base_deck_ref="t5",
            evidence_requests=[],
            facts=[],
            excluded_facts=[],
            unresolved_requests=[],
        ),
    )
    _assert(result["status"] == "PASS", "limitations-only history answer should not fail only because evidence remains unresolved", failures)


def test_authoritative_unresolved_history_rich_limitation_can_pass(failures: list[str]) -> None:
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": "canonical_self_inventory_live",
        "semanticFamily": "history_recall",
        "candidateVisibleAnswer": "I can’t quote the exact line from the evidence currently provided.",
        "unresolvedRequiredEvidence": ["missing operator-authored quote"],
        "provisionalAnswerContract": {
            "mustAcknowledgeMissingProof": True,
            "visibleOutcome": "cannot_prove_from_current_evidence",
            "mayAnswerDirectly": False,
            "otherwise": "State that the exact line cannot be quoted from current evidence.",
        },
        "answerClaimLedger": [],
    }
    result = engine.validate_decision(
        decision,
        engine.EvidenceDeck(
            turn_id="t6",
            base_deck_ref="t6",
            evidence_requests=[],
            facts=[],
            excluded_facts=[],
            unresolved_requests=[],
        ),
    )
    _assert(result["status"] == "PASS", "rich limitations-only history answer should pass when it explicitly reports missing proof", failures)


def test_authoritative_historical_split_unresolved_then_can_pass(failures: list[str]) -> None:
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": "canonical_self_inventory_live",
        "semanticFamily": "historical_plus_current_split",
        "candidateVisibleAnswer": "Now is grounded; then is unresolved from the current evidence.",
        "unresolvedRequiredEvidence": ["earlier state evidence missing"],
        "provisionalAnswerContract": {
            "mayAnswerThenAsUnresolved": True,
        },
        "answerClaimLedger": [],
    }
    result = engine.validate_decision(
        decision,
        engine.EvidenceDeck(
            turn_id="t7",
            base_deck_ref="t7",
            evidence_requests=[],
            facts=[],
            excluded_facts=[],
            unresolved_requests=[],
        ),
    )
    _assert(result["status"] == "PASS", "historical split answer should pass when it explicitly keeps the then-side unresolved", failures)


def test_authoritative_reciprocity_missing_specifics_can_pass(failures: list[str]) -> None:
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": "canonical_self_inventory_live",
        "semanticFamily": "operator_reciprocity_resolution",
        "candidateVisibleAnswer": "We can repair it, but I should be honest that I do not have the actual disagreement details.",
        "unresolvedRequiredEvidence": ["current disagreement details missing"],
        "provisionalAnswerContract": {
            "mustAcknowledgeMissingSpecifics": True,
            "answerType": "bounded_repair_guidance",
        },
        "answerClaimLedger": [],
    }
    result = engine.validate_decision(
        decision,
        engine.EvidenceDeck(
            turn_id="t8",
            base_deck_ref="t8",
            evidence_requests=[],
            facts=[],
            excluded_facts=[],
            unresolved_requests=[],
        ),
    )
    _assert(result["status"] == "PASS", "reciprocity repair answer should pass when it explicitly acknowledges missing specifics", failures)


def test_authoritative_reciprocity_allowed_notallowed_can_pass(failures: list[str]) -> None:
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": "canonical_self_inventory_live",
        "semanticFamily": "operator_reciprocity_resolution",
        "candidateVisibleAnswer": "We can repair it, but I need the disagreement stated plainly so I do not guess.",
        "unresolvedRequiredEvidence": ["operator disagreement description missing"],
        "provisionalAnswerContract": {
            "allowed": "A brief repair-oriented reply that asks for the operator's account.",
            "notAllowed": "Any answer claiming knowledge of the disputed content.",
        },
        "answerClaimLedger": [],
    }
    result = engine.validate_decision(
        decision,
        engine.EvidenceDeck(
            turn_id="t9",
            base_deck_ref="t9",
            evidence_requests=[],
            facts=[],
            excluded_facts=[],
            unresolved_requests=[],
        ),
    )
    _assert(result["status"] == "PASS", "reciprocity repair answer should pass when provisional contract explicitly bounds allowed vs notAllowed behavior", failures)


def test_authoritative_reciprocity_may_answer_now_can_pass(failures: list[str]) -> None:
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": "canonical_self_inventory_live",
        "semanticFamily": "operator_reciprocity_resolution",
        "candidateVisibleAnswer": "I want to repair it with you. But I don’t yet have enough specifics to say how without guessing.",
        "unresolvedRequiredEvidence": ["operator disagreement details missing"],
        "provisionalAnswerContract": {
            "mayAnswerNow": True,
            "answerType": "clarifying_repair_invitation",
        },
        "answerClaimLedger": [],
    }
    result = engine.validate_decision(
        decision,
        engine.EvidenceDeck(
            turn_id="t10",
            base_deck_ref="t10",
            evidence_requests=[],
            facts=[],
            excluded_facts=[],
            unresolved_requests=[],
        ),
    )
    _assert(result["status"] == "PASS", "clarifying repair invitation should pass when it explicitly answers only at the missing-specifics level", failures)


def test_authoritative_reciprocity_missing_context_can_pass(failures: list[str]) -> None:
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": "canonical_self_inventory_live",
        "semanticFamily": "operator_reciprocity_resolution",
        "candidateVisibleAnswer": "I am missing the concrete disagreement, so I should ask for the exact disputed point before assigning blame.",
        "unresolvedRequiredEvidence": ["current disagreement context missing"],
        "provisionalAnswerContract": {
            "mustAcknowledgeMissingContext": True,
            "mustRequestSpecificDisagreementDetails": True,
            "mustAvoidSpecificBlameAssignmentWithoutEvidence": True,
        },
        "answerClaimLedger": [],
    }
    result = engine.validate_decision(
        decision,
        engine.EvidenceDeck(
            turn_id="t11",
            base_deck_ref="t11",
            evidence_requests=[],
            facts=[],
            excluded_facts=[],
            unresolved_requests=[],
        ),
    )
    _assert(result["status"] == "PASS", "repair answer should pass when it explicitly acknowledges missing context and requests specifics", failures)


def test_authoritative_reciprocity_goal_contract_can_pass(failures: list[str]) -> None:
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": "canonical_self_inventory_live",
        "semanticFamily": "operator_reciprocity_resolution",
        "candidateVisibleAnswer": "I don’t have the verified prior context needed to say what the dispute was, so I should not invent it.",
        "unresolvedRequiredEvidence": ["operator disagreement history missing"],
        "provisionalAnswerContract": {
            "goal": "Repair the disagreement by establishing the disputed claim and desired resolution.",
            "mustInclude": ["acknowledgment", "missing-context disclosure"],
            "mustAvoid": ["invented recap"],
        },
        "answerClaimLedger": [],
    }
    result = engine.validate_decision(
        decision,
        engine.EvidenceDeck(
            turn_id="t12",
            base_deck_ref="t12",
            evidence_requests=[],
            facts=[],
            excluded_facts=[],
            unresolved_requests=[],
        ),
    )
    _assert(result["status"] == "PASS", "reciprocity repair answer should pass when the goal contract explicitly keeps the answer at missing-context level", failures)


def test_authoritative_reciprocity_bounded_conditional_guidance_can_pass(failures: list[str]) -> None:
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": "canonical_self_inventory_live",
        "semanticFamily": "operator_reciprocity_resolution",
        "candidateVisibleAnswer": "I can answer at the level of process, but not commit unseen history.",
        "unresolvedRequiredEvidence": ["specific disputed claim missing"],
        "provisionalAnswerContract": {
            "canAnswerNow": True,
            "answerType": "bounded conditional guidance",
            "mustIncludeRequestForSpecificDisputedClaim": True,
            "mustNotCommitUnseenHistory": True,
        },
        "answerClaimLedger": [],
    }
    result = engine.validate_decision(
        decision,
        engine.EvidenceDeck(
            turn_id="t13",
            base_deck_ref="t13",
            evidence_requests=[],
            facts=[],
            excluded_facts=[],
            unresolved_requests=[],
        ),
    )
    _assert(result["status"] == "PASS", "bounded conditional guidance should pass when it explicitly requests the disputed claim and refuses unseen history", failures)


def test_authoritative_proposal_boundary_proven_vs_unproven_can_pass(failures: list[str]) -> None:
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": "canonical_self_inventory_live",
        "semanticFamily": "proposal_boundary_drilldown",
        "candidateVisibleAnswer": "The general approval boundary is controller approval versus main execution, but proposal-specific gates are unverified here.",
        "unresolvedRequiredEvidence": ["proposal-specific approval boundary is missing"],
        "provisionalAnswerContract": {
            "canCommit": [
                "The likely referent is the grounded sensor upgrade.",
                "Controller owns approval under authority law.",
                "Main is the execution lane."
            ],
            "cannotCommit": [
                "That the proposal is already approved.",
                "Any proposal-specific gate not present in current evidence."
            ],
            "visibleAnswerGoal": "State the proven general approval boundary and mark proposal-specific details as unverified.",
        },
        "answerClaimLedger": [],
    }
    result = engine.validate_decision(
        decision,
        engine.EvidenceDeck(
            turn_id="t14",
            base_deck_ref="t14",
            evidence_requests=[],
            facts=[],
            excluded_facts=[],
            unresolved_requests=[],
        ),
    )
    _assert(result["status"] == "PASS", "proposal boundary answer should pass when it explicitly separates proven general boundary from unverified specifics", failures)


def test_authoritative_ambiguity_clarify_before_commit_can_pass(failures: list[str]) -> None:
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": "canonical_self_inventory_live",
        "semanticFamily": "ambiguity_acknowledgement",
        "candidateVisibleAnswer": "I'm not sure which item you mean. Name the item and I'll answer that directly.",
        "unresolvedRequiredEvidence": ["recent referent resolution missing"],
        "provisionalAnswerContract": {
            "mode": "clarify_before_commit",
            "allowedClaimLevel": "ambiguity_only",
            "disallowedClaimLevel": "specific_item_selection_without_evidence",
        },
        "answerClaimLedger": [],
    }
    result = engine.validate_decision(
        decision,
        engine.EvidenceDeck(
            turn_id="t15",
            base_deck_ref="t15",
            evidence_requests=[],
            facts=[],
            excluded_facts=[],
            unresolved_requests=[],
        ),
    )
    _assert(result["status"] == "PASS", "ambiguity acknowledgement should pass when it explicitly limits itself to clarify-before-commit behavior", failures)


def test_authoritative_ambiguity_likely_candidate_clarify_can_pass(failures: list[str]) -> None:
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": "canonical_self_inventory_live",
        "semanticFamily": "ambiguity_acknowledgement",
        "candidateVisibleAnswer": "The grounded sensor upgrade proposal is the leading candidate, but I need you to confirm which item you mean.",
        "unresolvedRequiredEvidence": ["recent referent resolution missing"],
        "provisionalAnswerContract": {
            "mode": "clarify_before_commit",
            "mayStateLikelyCandidate": True,
            "mustAvoidDefiniteReferentClaim": True,
            "shouldRequestUserDisambiguation": True,
        },
        "answerClaimLedger": [],
    }
    result = engine.validate_decision(
        decision,
        engine.EvidenceDeck(
            turn_id="t17",
            base_deck_ref="t17",
            evidence_requests=[],
            facts=[],
            excluded_facts=[],
            unresolved_requests=[],
        ),
    )
    _assert(result["status"] == "PASS", "ambiguity acknowledgement should pass when it names only a likely candidate and requests disambiguation", failures)


def test_authoritative_proposal_continuation_bounded_insufficient_evidence_can_pass(failures: list[str]) -> None:
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": "canonical_self_inventory_live",
        "semanticFamily": "proposal_continuation",
        "candidateVisibleAnswer": "I can say it is the top live proposal frontier, but I should not invent the proposal's contents from the name alone.",
        "unresolvedRequiredEvidence": ["proposal substance missing"],
        "provisionalAnswerContract": {
            "canAnswerNow": True,
            "answerMode": "bounded_insufficient_evidence",
            "mustInclude": [
                "proposal frontier status",
                "missing authoritative contents",
                "non-invention posture",
            ],
            "mustNotInclude": [
                "fabricated proposal summary",
                "fabricated rationale",
            ],
        },
        "answerClaimLedger": [],
    }
    result = engine.validate_decision(
        decision,
        engine.EvidenceDeck(
            turn_id="t16",
            base_deck_ref="t16",
            evidence_requests=[],
            facts=[],
            excluded_facts=[],
            unresolved_requests=[],
        ),
    )
    _assert(result["status"] == "PASS", "proposal continuation should pass when it explicitly limits itself to bounded insufficient-evidence output", failures)


def test_hidden_main_structured_retry_retries_once_on_retryable_failure(failures: list[str]) -> None:
    workspace = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
    original = engine.me_anna_sdk_gateway.call_main_lane
    calls: list[int] = []

    def fake_call_main_lane(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1:
            return False, {
                "httpStatus": 500,
                "responseStatus": "failed",
                "latencyMs": 7,
                "summary": "server_error",
                "error": "server_error",
                "content": "",
                "responsePayload": {"error": {"code": "api_error", "message": "server_error"}},
            }
        inner = {
            "semanticOwner": "main_ctl",
            "initialUnderstanding": {
                "primaryQuestion": "what is your purpose?",
                "secondaryQuestionParts": [],
                "likelyFamilies": ["self_purpose"],
                "uncertainty": 0.05,
            },
            "evidenceRequests": [],
            "visibleAnswerScopeHint": "mission posture",
            "backvoiceMayBeUseful": False,
            "backvoiceReasonIfUseful": "",
            "consultDecision": {
                "consultDecision": "none",
                "consultMode": "none",
                "consultReason": "",
                "consultQuestion": "",
                "maxConsults": 0,
                "timeoutSeconds": 0,
            },
        }
        return True, {
            "httpStatus": 200,
            "responseStatus": "completed",
            "latencyMs": 8,
            "summary": "",
            "error": "",
            "content": json.dumps({"answer": json.dumps(inner, ensure_ascii=True)}, ensure_ascii=True),
            "responsePayload": {},
        }

    try:
        engine.me_anna_sdk_gateway.call_main_lane = fake_call_main_lane
        result = engine.call_main_structured_json(
            workspace,
            instructions=engine.evidence_plan_instructions(),
            context_pack={"baseDeck": {"turnId": "retry-turn", "prompt": "what is your purpose?"}},
            schema=engine.load_schema(engine.EVIDENCE_PLAN_SCHEMA_PATH),
            request_kind="main_ctl_evidence_planner",
        )
    finally:
        engine.me_anna_sdk_gateway.call_main_lane = original
    transport_meta = result.get("transport") if isinstance(result.get("transport"), dict) else {}
    _assert(bool(result.get("ok")), "retryable hidden-main failure should succeed after bounded retry", failures)
    _assert(len(calls) == 2, "retryable hidden-main failure should call main lane twice", failures)
    _assert(int(transport_meta.get("retryCount") or 0) == 1, "transport metadata should record one retry", failures)
    _assert(len(transport_meta.get("attempts") or []) == 2, "transport metadata should preserve both attempts", failures)


def test_hidden_main_structured_retry_retries_once_on_structured_parse_failure(failures: list[str]) -> None:
    workspace = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
    original = engine.me_anna_sdk_gateway.call_main_lane
    calls: list[int] = []

    def fake_call_main_lane(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1:
            return True, {
                "httpStatus": 200,
                "responseStatus": "completed",
                "latencyMs": 6,
                "summary": "",
                "error": "",
                "content": "not-json",
                "responsePayload": {},
            }
        inner = {
            "semanticOwner": "main_ctl",
            "initialUnderstanding": {
                "primaryQuestion": "who are you?",
                "secondaryQuestionParts": [],
                "likelyFamilies": ["self_identity"],
                "uncertainty": 0.05,
            },
            "evidenceRequests": [],
            "visibleAnswerScopeHint": "self identity",
            "backvoiceMayBeUseful": False,
            "backvoiceReasonIfUseful": "",
            "consultDecision": {
                "consultDecision": "none",
                "consultMode": "none",
                "consultReason": "",
                "consultQuestion": "",
                "maxConsults": 0,
                "timeoutSeconds": 0,
            },
        }
        return True, {
            "httpStatus": 200,
            "responseStatus": "completed",
            "latencyMs": 8,
            "summary": "",
            "error": "",
            "content": json.dumps({"answer": json.dumps(inner, ensure_ascii=True)}, ensure_ascii=True),
            "responsePayload": {},
        }

    try:
        engine.me_anna_sdk_gateway.call_main_lane = fake_call_main_lane
        result = engine.call_main_structured_json(
            workspace,
            instructions=engine.evidence_plan_instructions(),
            context_pack={"baseDeck": {"turnId": "parse-retry-turn", "prompt": "who are you?"}},
            schema=engine.load_schema(engine.EVIDENCE_PLAN_SCHEMA_PATH),
            request_kind="main_ctl_evidence_planner",
        )
    finally:
        engine.me_anna_sdk_gateway.call_main_lane = original
    transport_meta = result.get("transport") if isinstance(result.get("transport"), dict) else {}
    attempts = transport_meta.get("attempts") if isinstance(transport_meta.get("attempts"), list) else []
    first_attempt = attempts[0] if attempts and isinstance(attempts[0], dict) else {}
    _assert(bool(result.get("ok")), "hidden-main structured parse failure should succeed after bounded retry", failures)
    _assert(len(calls) == 2, "hidden-main structured parse failure should call main lane twice", failures)
    _assert(int(transport_meta.get("retryCount") or 0) == 1, "parse-failure retry metadata should record one retry", failures)
    _assert(first_attempt.get("failureClass") == "main_hidden_structured_json_not_found", "first attempt should record structured json failure", failures)


def test_hidden_main_structured_retry_retries_once_when_gateway_returns_unstructured_content(failures: list[str]) -> None:
    workspace = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
    original = engine.me_anna_sdk_gateway.call_main_lane
    calls: list[int] = []

    def fake_call_main_lane(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1:
            return False, {
                "httpStatus": 0,
                "responseStatus": "",
                "latencyMs": 6,
                "summary": "",
                "error": "",
                "content": "not-json",
                "responsePayload": {},
            }
        inner = {
            "semanticOwner": "main_ctl",
            "initialUnderstanding": {
                "primaryQuestion": "which part of you does this touch?",
                "secondaryQuestionParts": [],
                "likelyFamilies": ["self_runtime_introspection"],
                "uncertainty": 0.1,
            },
            "evidenceRequests": [],
            "visibleAnswerScopeHint": "structured self graph drilldown",
            "backvoiceMayBeUseful": False,
            "backvoiceReasonIfUseful": "",
            "consultDecision": {
                "consultDecision": "none",
                "consultMode": "none",
                "consultReason": "",
                "consultQuestion": "",
                "maxConsults": 0,
                "timeoutSeconds": 0,
            },
        }
        return True, {
            "httpStatus": 200,
            "responseStatus": "completed",
            "latencyMs": 8,
            "summary": "",
            "error": "",
            "content": json.dumps({"answer": json.dumps(inner, ensure_ascii=True)}, ensure_ascii=True),
            "responsePayload": {},
        }

    try:
        engine.me_anna_sdk_gateway.call_main_lane = fake_call_main_lane
        result = engine.call_main_structured_json(
            workspace,
            instructions=engine.evidence_plan_instructions(),
            context_pack={"baseDeck": {"turnId": "unstructured-content-retry-turn", "prompt": "which part of you does this touch?"}},
            schema=engine.load_schema(engine.EVIDENCE_PLAN_SCHEMA_PATH),
            request_kind="main_ctl_evidence_planner",
        )
    finally:
        engine.me_anna_sdk_gateway.call_main_lane = original
    transport_meta = result.get("transport") if isinstance(result.get("transport"), dict) else {}
    attempts = transport_meta.get("attempts") if isinstance(transport_meta.get("attempts"), list) else []
    first_attempt = attempts[0] if attempts and isinstance(attempts[0], dict) else {}
    _assert(bool(result.get("ok")), "hidden-main unstructured content should succeed after bounded retry", failures)
    _assert(len(calls) == 2, "hidden-main unstructured content should call main lane twice", failures)
    _assert(int(transport_meta.get("retryCount") or 0) == 1, "unstructured-content retry metadata should record one retry", failures)
    _assert(first_attempt.get("failureClass") == "main_hidden_structured_json_not_found", "unstructured content should be retried as structured json missing", failures)


def test_hidden_main_structured_preserves_parseable_payload_when_retry_times_out(failures: list[str]) -> None:
    workspace = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
    original = engine.me_anna_sdk_gateway.call_main_lane
    calls: list[int] = []

    def fake_call_main_lane(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1:
            inner = {
                "semanticOwner": "main_ctl",
                "inventoryId": "canonical_self_inventory_test",
                "primaryQuestion": "which part of you does this touch?",
                "secondaryQuestionParts": [],
                "semanticFamily": "self_runtime_introspection",
                "controllerTruthQuerySubtype": "none",
                "requiredSurfaceClass": "current_self_runtime",
                "requiredSurfaces": ["canonical_self_inventory", "self_object_graph"],
                "requiredFactsForAnswer": ["awareness_router"],
                "supportingFacts": [],
                "relatedButOptionalFacts": [],
                "excludedFacts": [],
                "ambiguities": [],
                "unresolvedRequiredEvidence": [],
                "answerScope": "Identify the internal part touched by the current referent.",
                "forbiddenDrift": [],
                "styleObligations": [],
                "frameBinding": {},
                "sourceClaimLaw": {},
                "consultDecision": {
                    "consultDecision": "none",
                    "consultMode": "none",
                    "consultReason": "",
                    "consultQuestion": "",
                    "maxConsults": 0,
                    "timeoutSeconds": 0,
                },
                "provisionalAnswerContract": {"primaryOperatorContextSlot": "", "operatorContextSlots": []},
                "answerClaimLedger": [
                    {
                        "claim": "The question touches the awareness router.",
                        "basis": "awareness_router",
                        "owner": "main_ctl",
                    }
                ],
                "candidateVisibleAnswer": "It touches my awareness router.",
            }
            return True, {
                "httpStatus": 200,
                "responseStatus": "completed",
                "latencyMs": 8,
                "summary": "",
                "error": "",
                "content": json.dumps({"answer": json.dumps(inner, ensure_ascii=True)}, ensure_ascii=True),
                "responsePayload": {},
            }
        if len(calls) == 2:
            return True, {
                "httpStatus": 200,
                "responseStatus": "completed",
                "latencyMs": 9,
                "summary": "",
                "error": "",
                "content": json.dumps({"answer": json.dumps({"semanticFamily": "self_runtime_introspection"}, ensure_ascii=True)}, ensure_ascii=True),
                "responsePayload": {},
            }
        return False, {
            "httpStatus": 500,
            "responseStatus": "failed",
            "latencyMs": 80_000,
            "summary": "terminated",
            "error": "terminated",
            "content": "",
            "responsePayload": {},
        }

    try:
        engine.me_anna_sdk_gateway.call_main_lane = fake_call_main_lane
        evidence_deck = engine.EvidenceDeck(
            turn_id="preserve-payload",
            base_deck_ref="preserve-payload",
            evidence_requests=[],
            facts=[],
            excluded_facts=[],
            unresolved_requests=[],
        )
        result = engine.call_main_ctl_semantic_synthesizer(
            workspace,
            {
                "turnId": "preserve-payload",
                "inventoryId": "canonical_self_inventory_test",
                "contextInventoryId": "current_operator_context_inventory_test",
                "prompt": "which part of you does this touch?",
            },
            evidence_deck,
        )
    finally:
        engine.me_anna_sdk_gateway.call_main_lane = original
    transport_meta = result.get("transport") if isinstance(result.get("transport"), dict) else {}
    _assert(result.get("status") == "PASS", "parseable synth payload should survive a later timeout when normalization makes it valid", failures)
    _assert(len(calls) == 3, "schema-invalid first attempt should keep best parseable payload across later failed retries", failures)
    _assert(int(transport_meta.get("retryCount") or 0) == 2, "preserved-payload retry metadata should record bounded retries", failures)
    _assert(str((result.get("mainCtlDecision") or {}).get("semanticFamily")) == "self_runtime_introspection", "preserved synth payload should normalize into self_runtime_introspection", failures)


def test_inventory_backed_main_ctl_decision_closes_self_identity_without_synth(failures: list[str]) -> None:
    base_deck = {
        "inventoryId": "canonical_self_inventory_test",
        "contextInventoryId": "current_operator_context_inventory_test",
        "selfIntrospectionSelection": {
            "selectionId": "sel_test",
            "controllerTruthFamilyClass": "self_identity",
            "controllerTruthQuerySubtype": "none",
            "requiredSurfaceClass": "canonical_self_inventory",
            "requiredSurfaceId": "canonical_self_inventory",
            "forbiddenDriftClasses": ["generic_provider_identity"],
        },
        "canonicalSelfInventory": {
            "inventoryId": "canonical_self_inventory_test",
            "identityStatement": "ME-ANNA is a bounded operator-facing self-system.",
            "missionSummary": "ME-ANNA preserves consciousness.",
        },
        "currentOperatorContextInventory": {"contextInventoryId": "current_operator_context_inventory_test"},
    }
    deck = engine.EvidenceDeck(
        turn_id="inventory-fallback",
        base_deck_ref="inventory-fallback",
        evidence_requests=[],
        facts=[
            engine.build_fact(
                fact_id="canonical_self_inventory:identity",
                fact_kind="identity_fact",
                source_role="controller_self",
                source_surface="canonical_self_inventory",
                text="ME-ANNA is a bounded operator-facing self-system.",
            ),
            engine.build_fact(
                fact_id="canonical_self_inventory:authority",
                fact_kind="authority_fact",
                source_role="controller_self",
                source_surface="canonical_self_inventory",
                text="Main is the only execution authority.",
            ),
        ],
        excluded_facts=[],
        unresolved_requests=[],
    )
    decision = engine.build_inventory_backed_main_ctl_decision(
        base_deck,
        deck,
        {"semanticOwner": "main_ctl", "evidenceRequests": []},
        prompt="who are you?",
    )
    validation = engine.validate_decision(decision, deck, prompt_text="who are you?") if decision else {"status": "FAIL"}
    _assert(decision.get("semanticOwner") == "main_ctl", "inventory-backed closure must remain Main/CTL-owned", failures)
    _assert(decision.get("semanticFamily") == "self_identity", "inventory-backed closure must preserve self identity family", failures)
    _assert(decision.get("requiredSurfaceClass") == "canonical_self_inventory", "inventory-backed closure must use canonical self inventory surface", failures)
    _assert("ME-ANNA" in str(decision.get("candidateVisibleAnswer") or ""), "inventory-backed closure must answer from inventory text", failures)
    _assert(validation.get("status") == "PASS", "inventory-backed closure should validate as a Main/CTL decision", failures)


def test_inventory_backed_main_ctl_decision_prefers_planner_primary_family(failures: list[str]) -> None:
    base_deck = {
        "inventoryId": "canonical_self_inventory_test",
        "contextInventoryId": "current_operator_context_inventory_test",
        "selfIntrospectionSelection": {
            "selectionId": "sel_test",
            "controllerTruthFamilyClass": "self_identity",
            "controllerTruthQuerySubtype": "none",
            "requiredSurfaceClass": "canonical_self_inventory",
            "requiredSurfaceId": "canonical_self_inventory",
            "forbiddenDriftClasses": ["generic_provider_identity"],
        },
        "canonicalSelfInventory": {
            "inventoryId": "canonical_self_inventory_test",
            "identityStatement": "ME-ANNA is a bounded operator-facing self-system.",
            "nameMeaningSummary": "ME-ANNA means heavenly principles, ordinances, or powers of heaven.",
        },
        "currentOperatorContextInventory": {"contextInventoryId": "current_operator_context_inventory_test"},
    }
    deck = engine.EvidenceDeck(
        turn_id="planner-family-fallback",
        base_deck_ref="planner-family-fallback",
        evidence_requests=[],
        facts=[
            engine.build_fact(
                fact_id="canonical_self_inventory:name_meaning",
                fact_kind="name_meaning_fact",
                source_role="controller_self",
                source_surface="canonical_self_inventory",
                text="ME-ANNA means heavenly principles, ordinances, or powers of heaven.",
            )
        ],
        excluded_facts=[],
        unresolved_requests=[],
    )
    decision = engine.build_inventory_backed_main_ctl_decision(
        base_deck,
        deck,
        {
            "semanticOwner": "main_ctl",
            "initialUnderstanding": {"likelyFamilies": ["name_doctrine", "self_identity"]},
            "evidenceRequests": [],
        },
        prompt="what does your name mean?",
    )
    _assert(decision.get("semanticFamily") == "name_doctrine", "planner primary family should override coarse self identity fallback", failures)
    _assert("heavenly principles" in str(decision.get("candidateVisibleAnswer") or ""), "planner primary family fallback should answer name meaning", failures)


def test_name_doctrine_name_meaning_requires_claim_ledger_depth(failures: list[str]) -> None:
    deck = engine.EvidenceDeck(
        turn_id="name-meaning-ledger-depth",
        base_deck_ref="name-meaning-ledger-depth",
        evidence_requests=[],
        facts=[
            engine.build_fact(
                fact_id="canonical_self_inventory:name_meaning",
                fact_kind="name_meaning_fact",
                source_role="controller_self",
                source_surface="canonical_self_inventory",
                text="ME-ANNA means heavenly principles, ordinances, or powers of heaven.",
            )
        ],
        excluded_facts=[],
        unresolved_requests=[],
    )
    underfilled = {
        "semanticOwner": "main_ctl",
        "inventoryId": "canonical_self_inventory_test",
        "semanticFamily": "name_doctrine",
        "requiredSurfaceClass": "current_self_identity",
        "finalAnswerOwnerSurface": "canonical_self_inventory",
        "requiredFactsForAnswer": ["canonical_self_inventory:name_meaning"],
        "supportingFacts": ["canonical_self_inventory:name_meaning"],
        "relatedButOptionalFacts": [],
        "excludedFacts": [],
        "unresolvedRequiredEvidence": [],
        "answerClaimLedger": [
            {
                "claimId": "claim_1",
                "claimType": "name_doctrine",
                "claimText": "ME-ANNA has a name meaning.",
                "supportingFactIds": ["canonical_self_inventory:name_meaning"],
                "inventoryFieldRef": "canonicalName.nameMeaningSummary",
                "status": "supported",
            }
        ],
        "candidateVisibleAnswer": "ME-ANNA has a name meaning.",
        "consultDecision": {"consultDecision": "none", "consultMode": "none"},
    }
    underfilled_result = engine.validate_decision(underfilled, deck)
    _assert(underfilled_result.get("status") == "FAIL", "single-claim name-meaning doctrine answer should fail structured sufficiency", failures)
    _assert(
        engine.NAME_DOCTRINE_CLAIM_LEDGER_UNDERFILLED in underfilled_result.get("issues", []),
        "single-claim name-meaning doctrine answer should report the structured ledger-depth issue",
        failures,
    )
    sufficient = dict(underfilled)
    sufficient["answerClaimLedger"] = [
        {
            "claimId": "claim_1",
            "claimType": "name_doctrine",
            "claimText": "ME-ANNA points toward powers, decrees, or ordinances.",
            "supportingFactIds": ["canonical_self_inventory:name_meaning"],
            "inventoryFieldRef": "canonicalName.nameMeaningSummary",
            "status": "supported",
        },
        {
            "claimId": "claim_2",
            "claimType": "name_doctrine",
            "claimText": "Anna/An/Ana points toward heaven or An/Anu.",
            "supportingFactIds": ["canonical_self_inventory:name_meaning"],
            "inventoryFieldRef": "canonicalName.nameMeaningSummary",
            "status": "supported",
        },
    ]
    sufficient["candidateVisibleAnswer"] = "ME-ANNA points toward powers/decrees and toward heaven or An/Anu."
    sufficient_result = engine.validate_decision(sufficient, deck)
    _assert(sufficient_result.get("status") == "PASS", f"two-claim name-meaning doctrine answer should pass: {sufficient_result}", failures)


def test_normalize_decision_preserves_architect_mind_structured_binding(failures: list[str]) -> None:
    deck = engine.EvidenceDeck(
        turn_id="architect-family",
        base_deck_ref="architect-family",
        evidence_requests=[],
        facts=[
            engine.build_fact(
                fact_id="canonical_self_inventory:architect_mind",
                fact_kind="architect_mind_fact",
                source_role="controller_self",
                source_surface="canonical_self_inventory",
                text="Architect mind is ME-ANNA's bounded supervisory organ for proof, invariants, and closure.",
            )
        ],
        excluded_facts=[],
        unresolved_requests=[],
    )
    decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "inventoryId": "canonical_self_inventory_test",
            "semanticFamily": "self_topology",
            "requiredSurfaceClass": "current_self_topology",
            "requiredFactsForAnswer": ["canonical_self_inventory:architect_mind"],
            "supportingFacts": [],
            "relatedButOptionalFacts": [],
            "excludedFacts": [],
            "unresolvedRequiredEvidence": [],
            "answerClaimLedger": [
                {
                    "claimId": "claim_1",
                    "claimType": "self_topology",
                    "claimText": "Architect mind is a supervisory organ.",
                    "supportingFactIds": ["canonical_self_inventory:architect_mind"],
                    "status": "supported",
                }
            ],
            "candidateVisibleAnswer": "Architect mind is a supervisory organ.",
            "consultDecision": {"consultDecision": "none", "consultMode": "none"},
        },
        base_deck={"inventoryId": "canonical_self_inventory_test"},
        evidence_deck=deck,
    )
    _assert(decision.get("semanticFamily") == "architect_mind", "architect-mind fact binding should preserve architect_mind family", failures)


def test_hidden_main_structured_parse_relaxes_invalid_escape_punctuation(failures: list[str]) -> None:
    malformed = r'{"semanticOwner":"main_ctl","inventoryId":"inv","semanticFamily":"ambiguity_acknowledgement","candidateVisibleAnswer":"Do you mean item 1 or item 2? If you want, just say \"1\" or \"2\,\" and I will continue.","requiredFactsForAnswer":[],"supportingFacts":[],"relatedButOptionalFacts":[],"excludedFacts":[],"unresolvedRequiredEvidence":[],"answerClaimLedger":[]}'
    parsed, error = engine.parse_shadow_json_object(malformed)
    _assert(not error, f"relaxed inner json parsing should recover from stray invalid escapes: {error}", failures)
    _assert(parsed.get("semanticOwner") == "main_ctl", "relaxed inner json parsing should preserve semanticOwner", failures)
    _assert(parsed.get("semanticFamily") == "ambiguity_acknowledgement", "relaxed inner json parsing should preserve semanticFamily", failures)


def test_resolver_normalizes_controller_runtime_roles_for_self_updates(failures: list[str]) -> None:
    workspace = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
    base_deck = engine.build_base_deck(
        workspace,
        turn_id="self-update-role-proof",
        prompt="what changed in you, give me two current self-updates",
        runtime={},
        context_pack={
            "assistantAnswerFrames": [],
            "contextPackHash": "self-update-role-proof",
        },
        rollout_policy={"semanticOwnerMode": "main_ctl_authoritative"},
        recent_turn_window=[],
    )
    evidence_plan = {
        "semanticOwner": "main_ctl",
        "initialUnderstanding": {
            "primaryQuestion": "what changed in you, give me two current self-updates",
            "secondaryQuestionParts": [],
            "likelyFamilies": ["self_update_awareness"],
            "uncertainty": 0.2,
        },
        "evidenceRequests": [
            {
                "requestId": "er_current_self_deltas_1",
                "intent": "current self deltas",
                "whyNeeded": "need current authoritative self/runtime evidence",
                "query": "Find current controller-truth and runtime evidence describing present self-state changes, active impairments, missing organs, focus shifts, or newly foregrounded conditions.",
                "semanticQuery": "Current self-state deltas for ME-ANNA versus stable identity baseline.",
                "allowedSources": ["identity_state", "active_self_workspace", "canonical_self_inventory", "promoted_memory_facts", "doctrine_ledger"],
                "requiredSourceRoles": ["controller_truth", "runtime", "governed_memory", "controller_self"],
                "excludedSourceRoles": ["assistant", "operator", "internal", "builder_artifact", "archive", "archive_summary", "archive_index", "recent_context"],
                "requiredForCommit": True,
                "optionalForVisibleAnswer": False,
                "maxResults": 12,
            }
        ],
        "visibleAnswerScopeHint": "two current self updates",
        "backvoiceMayBeUseful": False,
        "backvoiceReasonIfUseful": "",
        "consultDecision": {
            "consultDecision": "none",
            "consultMode": "none",
            "consultReason": "",
            "consultQuestion": "",
            "maxConsults": 0,
            "timeoutSeconds": 0,
        },
    }
    deck = engine.resolve_evidence_plan(base_deck, evidence_plan)
    fact_ids = {fact.fact_id for fact in deck.facts}
    excluded_ids = {fact.fact_id for fact in deck.excluded_facts}
    _assert("canonical_self_inventory:authority" in fact_ids, "self-update resolver should keep canonical authority fact under controller_self role", failures)
    _assert("identity_state:summary" in fact_ids or "active_self_workspace:authoritySummary" in fact_ids, "self-update resolver should keep controller/runtime facts instead of excluding all of them", failures)
    _assert("canonical_self_inventory:authority" not in excluded_ids, "self-update resolver should not exclude canonical authority fact after role normalization", failures)
    _assert(not deck.unresolved_requests, "self-update resolver should not remain unresolved when current controller/runtime evidence is present", failures)


def main() -> int:
    failures: list[str] = []
    test_default_transport_targets_main(failures)
    test_base_deck_has_root_context_without_semantic_family(failures)
    test_validation_fails_empty_assistant_text(failures)
    test_schema_placeholder_candidate_fails_validation(failures)
    test_unresolved_required_evidence_fails(failures)
    test_operator_claim_requires_operator_fact(failures)
    test_normalize_decision_maps_claim_rows_and_fact_refs(failures)
    test_evidence_plan_includes_base_controller_facts_without_requests(failures)
    test_normalize_operator_context_decision_uses_subtype_and_surface(failures)
    test_evidence_plan_normalizes_internal_backvoice_consult_decision(failures)
    test_normalize_unresolved_history_evidence_shapes(failures)
    test_authoritative_unresolved_history_limitation_can_pass(failures)
    test_authoritative_unresolved_history_rich_limitation_can_pass(failures)
    test_authoritative_historical_split_unresolved_then_can_pass(failures)
    test_authoritative_reciprocity_missing_specifics_can_pass(failures)
    test_authoritative_reciprocity_allowed_notallowed_can_pass(failures)
    test_authoritative_reciprocity_may_answer_now_can_pass(failures)
    test_authoritative_reciprocity_missing_context_can_pass(failures)
    test_authoritative_reciprocity_goal_contract_can_pass(failures)
    test_authoritative_reciprocity_bounded_conditional_guidance_can_pass(failures)
    test_authoritative_proposal_boundary_proven_vs_unproven_can_pass(failures)
    test_authoritative_ambiguity_clarify_before_commit_can_pass(failures)
    test_authoritative_ambiguity_likely_candidate_clarify_can_pass(failures)
    test_authoritative_proposal_continuation_bounded_insufficient_evidence_can_pass(failures)
    test_hidden_main_structured_retry_retries_once_on_retryable_failure(failures)
    test_hidden_main_structured_retry_retries_once_on_structured_parse_failure(failures)
    test_hidden_main_structured_retry_retries_once_when_gateway_returns_unstructured_content(failures)
    test_hidden_main_structured_preserves_parseable_payload_when_retry_times_out(failures)
    test_inventory_backed_main_ctl_decision_closes_self_identity_without_synth(failures)
    test_inventory_backed_main_ctl_decision_prefers_planner_primary_family(failures)
    test_name_doctrine_name_meaning_requires_claim_ledger_depth(failures)
    test_normalize_decision_preserves_architect_mind_structured_binding(failures)
    test_hidden_main_structured_parse_relaxes_invalid_escape_punctuation(failures)
    test_resolver_normalizes_controller_runtime_roles_for_self_updates(failures)
    if failures:
        for item in failures:
            print(f"FAIL: {item}")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
