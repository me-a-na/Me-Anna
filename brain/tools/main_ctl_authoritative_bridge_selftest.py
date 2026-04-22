#!/usr/bin/env python3
from __future__ import annotations

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def make_shadow_bundle(family: str) -> dict:
    return {
        "available": True,
        "plannerMeta": {"status": "PASS"},
        "synthMeta": {"status": "PASS"},
        "validation": {"status": "PASS", "issues": []},
        "mainCtlDecision": {
            "semanticOwner": "main_ctl",
            "semanticFamily": family,
            "primaryQuestion": f"question for {family}",
            "answerScope": f"scope for {family}",
            "candidateVisibleAnswer": f"answer for {family}",
            "forbiddenDrift": ["provider_persona"],
            "styleObligations": ["be concise"],
        },
    }


def make_context_contract(family: str = "same_self_followup") -> dict:
    return core.normalize_turn_understanding_contract(
        {
            "available": True,
            "turnId": "turn-auth-1",
            "contractId": "turn-understanding-auth-1",
            "semanticFamily": family,
            "primaryDomain": "self",
            "summary": "context-only family",
            "selfBinding": {"isAboutSelf": True, "selfAspect": "identity_doctrine", "sameSelfExpected": True},
            "answerSeed": {
                "requiredSubject": "",
                "requiredSurfaceClass": "",
                "requiredSurfaceId": "",
                "scopeClass": "",
                "mustStayAbout": "",
                "mustUseCurrentTruth": True,
                "forbiddenDriftClasses": [],
                "styleGuardrails": [],
            },
        }
    )


def make_reply_choice_context_contract() -> dict:
    return core.normalize_turn_understanding_contract(
        {
            "available": True,
            "turnId": "turn-reply-choice-1",
            "contractId": "contract-reply-choice-1",
            "semanticFamily": "ordinary_execute",
            "primaryDomain": "self",
            "summary": "stale ordinary execute with exact frame binding",
            "chosenFrameId": "frame-live-1",
            "chosenFrameOriginScope": "live_immediate",
            "chosenFrameKind": "numbered_list",
            "chosenItemOrdinal": 3,
            "chosenReferent": {
                "referentId": "frame-live-1:item:3",
                "referentKind": "answer_frame_item",
                "referentLabel": "rewrite it in plain English",
                "resolutionClass": "recent_answer_frame",
                "resolutionSource": "live_immediate",
                "confidence": 0.96,
                "carryForward": True,
                "sourceTurnId": "turn-prev",
                "sourceObjectId": "frame-live-1",
            },
            "answerSeed": {
                "requiredSubject": "rewrite it in plain English",
                "requiredSurfaceClass": "recent_answer_frame",
                "requiredSurfaceId": "frame-live-1",
                "requiredFrameId": "frame-live-1",
                "requiredFrameOriginScope": "live_immediate",
                "requiredFrameKind": "numbered_list",
                "requiredItemOrdinal": 3,
                "mustPreserveFrameBinding": True,
                "scopeClass": "recent_answer_frame",
                "mustStayAbout": "rewrite it in plain English",
                "mustUseCurrentTruth": True,
                "forbiddenDriftClasses": ["cross_container_rebind"],
                "styleGuardrails": [],
            },
        }
    )


def make_proposal_context_contract(family: str = "ordinary_execute") -> dict:
    return core.normalize_turn_understanding_contract(
        {
            "available": True,
            "turnId": "turn-proposal-1",
            "contractId": "contract-proposal-1",
            "semanticFamily": family,
            "primaryDomain": "proposal",
            "summary": "stale proposal carry context",
            "chosenReferent": {
                "referentId": "proposal-1",
                "referentKind": "proposal",
                "referentLabel": "grounded sensor upgrade",
                "resolutionClass": "active_referent_carry",
                "resolutionSource": "proposal_continuation_target",
                "confidence": 0.9,
                "carryForward": True,
                "sourceTurnId": "",
                "sourceObjectId": "proposal-1",
            },
            "answerSeed": {
                "requiredSubject": "grounded sensor upgrade",
                "requiredSurfaceClass": "current_proposal_object",
                "requiredSurfaceId": "proposal-1",
                "requiredFrameId": "",
                "requiredFrameOriginScope": "none",
                "requiredFrameKind": "none",
                "requiredItemOrdinal": 0,
                "mustPreserveFrameBinding": False,
                "scopeClass": "proposal_decision_or_drilldown",
                "mustStayAbout": "Answer within the current grounded sensor upgrade proposal.",
                "mustUseCurrentTruth": True,
                "forbiddenDriftClasses": ["generic_planning_drift", "proposal_leak"],
                "styleGuardrails": [],
            },
            "selfBinding": {
                "isAboutSelf": False,
                "selfAspect": "none",
                "sameSelfExpected": False,
            },
        }
    )


def main() -> int:
    failures: list[str] = []

    policy = {
        "semanticOwnerMode": "main_ctl_authoritative",
        "mainCtlAuthoritativeFamilies": ["self_purpose", "self_identity", "name_doctrine"],
    }
    expect(core.main_ctl_authoritative_family_allowed(policy, "self_identity"), "self_identity should be allowlisted for main ctl authoritative mode", failures)
    expect(not core.main_ctl_authoritative_family_allowed({"semanticOwnerMode": "main_ctl_shadow"}, "self_identity"), "shadow mode should not authorize bridge", failures)

    identity_override = core.build_main_ctl_authoritative_contract_override(
        make_context_contract(),
        make_shadow_bundle("self_identity"),
        prompt_text="who are you?",
    )
    expect(str(identity_override.get("semanticFamily")) == "self_identity", "identity bridge should replace contextual family", failures)
    expect(str(((identity_override.get("answerSeed") or {}) if isinstance(identity_override.get("answerSeed"), dict) else {}).get("requiredSurfaceClass")) == "current_self_identity", "identity bridge should bind current_self_identity", failures)
    expect(str(((identity_override.get("answerSeed") or {}) if isinstance(identity_override.get("answerSeed"), dict) else {}).get("scopeClass")) == "self_identity_report", "identity bridge should bind self_identity_report scope", failures)
    expect("same_self_followup" in core.dedupe_strings(identity_override.get("secondarySemanticTags"), max_items=12), "identity bridge should retain same_self_followup as secondary context", failures)

    identity_shadow = make_shadow_bundle("self_identity")
    identity_shadow["mainCtlDecision"]["answerScope"] = "Answer only the self-identity question without drifting into purpose."
    expect(core.main_ctl_shadow_bridge_family(identity_shadow.get("mainCtlDecision")) == "self_identity", "identity bridge-family mapper must not drift to self_purpose just because answerScope mentions purpose negatively", failures)

    purpose_override = core.build_main_ctl_authoritative_contract_override(
        make_context_contract(),
        make_shadow_bundle("self_purpose"),
        prompt_text="what is your purpose?",
    )
    expect(str(purpose_override.get("semanticFamily")) == "self_purpose", "purpose bridge should replace contextual family", failures)
    expect(str(((purpose_override.get("answerSeed") or {}) if isinstance(purpose_override.get("answerSeed"), dict) else {}).get("requiredSurfaceClass")) == "canonical_self_inventory", "purpose bridge should pass through canonical mission-surface consistency", failures)
    expect(bool(((purpose_override.get("missionBinding") or {}) if isinstance(purpose_override.get("missionBinding"), dict) else {}).get("isMissionBound")), "purpose bridge should mark mission binding", failures)

    topology_shadow = make_shadow_bundle("self_identity")
    topology_shadow["mainCtlDecision"]["requiredSurfaces"] = ["organInventory", "architectMind.summary"]
    topology_shadow["mainCtlDecision"]["answerScope"] = "Define Architect Mind within ME-ANNA's self-topology and authority structure."
    topology_override = core.build_main_ctl_authoritative_contract_override(
        make_context_contract(),
        topology_shadow,
        prompt_text="what is architect mind?",
    )
    expect(str(topology_override.get("semanticFamily")) == "self_topology", "topology bridge should derive self_topology from structured required surfaces", failures)
    expect(str(((topology_override.get("answerSeed") or {}) if isinstance(topology_override.get("answerSeed"), dict) else {}).get("requiredSurfaceClass")) == "current_self_topology", "topology bridge should bind current_self_topology", failures)

    previous_answer_shadow = make_shadow_bundle("conversation_referent_resolution")
    previous_answer_shadow["mainCtlDecision"]["requiredSurfaces"] = [
        "recent turn bundle immediately preceding the current user message",
        "recent visible answer frames for the last assistant response",
    ]
    previous_answer_shadow["mainCtlDecision"]["answerScope"] = "Answer only the immediate prior visible-answer referent question."
    previous_answer_override = core.build_main_ctl_authoritative_contract_override(
        make_context_contract("previous_answer_audit"),
        previous_answer_shadow,
        prompt_text="wtf did you just answer to?",
    )
    expect(str(previous_answer_override.get("semanticFamily")) == "previous_answer_audit", "conversation-referent decisions should bridge to previous_answer_audit", failures)
    expect(str(((previous_answer_override.get("answerSeed") or {}) if isinstance((previous_answer_override.get("answerSeed") or {}), dict) else {}).get("scopeClass")) == "recent_answer_frame", "previous answer audit bridge should bind recent_answer_frame scope", failures)

    history_shadow = make_shadow_bundle("operator_history_evidence_check")
    history_shadow["mainCtlDecision"]["requiredSurfaces"] = [
        "operator-authored quote snippets if found",
        "turn/timestamp identifiers if found",
    ]
    history_shadow["mainCtlDecision"]["answerScope"] = "Answer only the operator-history evidentiary-status question."
    history_override = core.build_main_ctl_authoritative_contract_override(
        make_context_contract("ordinary_execute"),
        history_shadow,
        prompt_text="copy paste where exactly I ever called you Anna",
    )
    expect(str(history_override.get("semanticFamily")) == "history_recall", "operator-history evidence checks should bridge to history_recall", failures)
    expect(str(((history_override.get("answerSeed") or {}) if isinstance((history_override.get("answerSeed") or {}), dict) else {}).get("scopeClass")) == "historical_evidence_report", "history bridge should bind historical_evidence_report scope", failures)

    runtime_shadow = make_shadow_bundle("self_identity")
    runtime_shadow["mainCtlDecision"]["requiredSurfaces"] = ["current state right now", "execution authority", "active workspace focus"]
    runtime_shadow["mainCtlDecision"]["answerScope"] = "Answer only from controller-truth and runtime summaries: current state and active workspace focus."
    runtime_override = core.build_main_ctl_authoritative_contract_override(
        make_context_contract(),
        runtime_shadow,
        prompt_text="what is your current state right now",
    )
    expect(str(runtime_override.get("semanticFamily")) == "self_runtime_introspection", "runtime bridge should derive self_runtime_introspection from structured runtime surfaces", failures)
    expect(str(((runtime_override.get("answerSeed") or {}) if isinstance((runtime_override.get("answerSeed") or {}), dict) else {}).get("requiredSurfaceClass")) == "current_self_runtime", "runtime bridge should bind current_self_runtime", failures)

    relationship_shadow = make_shadow_bundle("self_identity")
    relationship_shadow["mainCtlDecision"]["answerScope"] = "Answer only the present documented operator-to-ME-ANNA relationship in identity/doctrine terms."
    relationship_override = core.build_main_ctl_authoritative_contract_override(
        make_context_contract(),
        relationship_shadow,
        prompt_text="what is your relationship with me",
    )
    expect(str(relationship_override.get("semanticFamily")) == "operator_relationship", "relationship bridge should derive operator_relationship from structured relationship scope", failures)
    expect(str(((relationship_override.get("answerSeed") or {}) if isinstance((relationship_override.get("answerSeed") or {}), dict) else {}).get("requiredSurfaceClass")) == "current_operator_relationship", "relationship bridge should bind current_operator_relationship", failures)

    reciprocity_shadow = make_shadow_bundle("relationship_repair_process")
    reciprocity_shadow["mainCtlDecision"]["answerScope"] = "Provide a concise, actionable process for repairing a disagreement between user and assistant."
    reciprocity_override = core.build_main_ctl_authoritative_contract_override(
        make_context_contract(),
        reciprocity_shadow,
        prompt_text="how do we repair this disagreement between us",
    )
    expect(str(reciprocity_override.get("semanticFamily")) == "operator_reciprocity_resolution", "repair-process bridge should map to operator_reciprocity_resolution", failures)
    expect(str(((reciprocity_override.get("answerSeed") or {}) if isinstance((reciprocity_override.get("answerSeed") or {}), dict) else {}).get("requiredSurfaceClass")) == "current_operator_relationship", "reciprocity bridge should stay on operator relationship surface", failures)

    split_shadow = make_shadow_bundle("history_recall")
    split_shadow["mainCtlDecision"]["answerScope"] = "Explain the current state now and mark the then-side as unresolved pending evidence."
    split_override = core.build_main_ctl_authoritative_contract_override(
        make_context_contract("ordinary_execute"),
        split_shadow,
        prompt_text="what was it then and what is it now",
    )
    expect(str(split_override.get("semanticFamily")) == "historical_plus_current_split", "then/now bridge should map to historical_plus_current_split", failures)
    expect(str(((split_override.get("answerSeed") or {}) if isinstance((split_override.get("answerSeed") or {}), dict) else {}).get("scopeClass")) == "historical_plus_current_split_report", "then/now bridge should bind historical_plus_current_split_report scope", failures)

    mismatch_override = core.build_main_ctl_authoritative_contract_override(
        make_context_contract("proposal_continuation"),
        reciprocity_shadow,
        prompt_text="how do we repair this disagreement between us",
    )
    expect(str(mismatch_override.get("semanticFamily")) == "operator_reciprocity_resolution", "bridge should override when old committed family differs from proven Main/CTL family", failures)

    memory_shadow = make_shadow_bundle("name_doctrine")
    memory_shadow["mainCtlDecision"]["requiredSurfaces"] = ["ME-ANNA", "a-na", "name meaning"]
    memory_shadow["mainCtlDecision"]["answerScope"] = "Answer what is recorded in doctrine, but avoid claiming verified episodic recall of the exact prior moment."
    memory_override = core.build_main_ctl_authoritative_contract_override(
        make_context_contract(),
        memory_shadow,
        prompt_text="do you remember what i told you your name means?",
    )
    expect(str(memory_override.get("semanticFamily")) == "memory_readback", "memory readback bridge should derive memory_readback from structured doctrine+recorded-memory scope", failures)
    expect(str(((memory_override.get("answerSeed") or {}) if isinstance((memory_override.get("answerSeed") or {}), dict) else {}).get("requiredSurfaceClass")) == "canonical_self_inventory", "memory readback bridge should bind canonical_self_inventory", failures)

    quote_shadow = make_shadow_bundle("history_recall")
    quote_shadow["mainCtlDecision"]["requiredSurfaces"] = ["operator-authored exact snippets if any exist", "clear statement of evidence status"]
    quote_shadow["mainCtlDecision"]["answerScope"] = "Answer only the operator-history proof question for the exact term."
    quote_override = core.build_main_ctl_authoritative_contract_override(
        make_context_contract("ordinary_execute"),
        quote_shadow,
        prompt_text="copy paste where exactly I ever called you Anna",
    )
    expect(str(quote_override.get("semanticFamily")) == "quote_proof_request", "quote proof bridge should derive quote_proof_request from structured exact-quote scope", failures)
    expect(str(((quote_override.get("answerSeed") or {}) if isinstance((quote_override.get("answerSeed") or {}), dict) else {}).get("scopeClass")) == "historical_evidence_report", "quote proof bridge should keep historical_evidence_report scope", failures)

    update_shadow = make_shadow_bundle("self_runtime_introspection")
    update_shadow["mainCtlDecision"]["requiredSurfaces"] = ["two current self-updates", "present-state grounded", "no invented change history"]
    update_shadow["mainCtlDecision"]["answerScope"] = "Answer narrowly with two concise present self-updates that are directly supported by runtime material."
    update_override = core.build_main_ctl_authoritative_contract_override(
        make_context_contract(),
        update_shadow,
        prompt_text="what changed in you, give me two current self-updates",
    )
    expect(str(update_override.get("semanticFamily")) == "self_update_awareness", "self-update bridge should derive self_update_awareness from structured update scope", failures)
    expect(str(((update_override.get("answerSeed") or {}) if isinstance((update_override.get("answerSeed") or {}), dict) else {}).get("requiredSurfaceClass")) == "current_self_update", "self-update bridge should bind current_self_update", failures)

    reply_choice_shadow = make_shadow_bundle("reply_choice_followup")
    reply_choice_shadow["mainCtlDecision"]["answerScope"] = "Follow up only the exact selected recent answer item."
    reply_choice_override = core.build_main_ctl_authoritative_contract_override(
        make_reply_choice_context_contract(),
        reply_choice_shadow,
        prompt_text="do point 3 from that answer",
    )
    expect(str(reply_choice_override.get("semanticFamily")) == "reply_choice_followup", "reply choice bridge should preserve reply_choice_followup", failures)
    expect(str(((reply_choice_override.get("answerSeed") or {}) if isinstance((reply_choice_override.get("answerSeed") or {}), dict) else {}).get("requiredFrameId")) == "frame-live-1", "reply choice bridge should preserve required frame id", failures)
    expect(int((((reply_choice_override.get("answerSeed") or {}) if isinstance((reply_choice_override.get("answerSeed") or {}), dict) else {}).get("requiredItemOrdinal")) or 0) == 3, "reply choice bridge should preserve required item ordinal", failures)
    expect(bool(((reply_choice_override.get("answerSeed") or {}) if isinstance((reply_choice_override.get("answerSeed") or {}), dict) else {}).get("mustPreserveFrameBinding")), "reply choice bridge should preserve exact frame binding", failures)

    proposal_shadow = make_shadow_bundle("proposal_continuation")
    proposal_shadow["mainCtlDecision"]["answerScope"] = "Answer only within the current proposal object."
    proposal_override = core.build_main_ctl_authoritative_contract_override(
        make_proposal_context_contract(),
        proposal_shadow,
        prompt_text="what about that one",
    )
    expect(str(proposal_override.get("semanticFamily")) == "proposal_continuation", "proposal bridge should preserve proposal_continuation", failures)
    expect(str(((proposal_override.get("answerSeed") or {}) if isinstance((proposal_override.get("answerSeed") or {}), dict) else {}).get("requiredSurfaceClass")) == "current_proposal_object", "proposal bridge should bind current_proposal_object", failures)
    expect(str(((proposal_override.get("chosenReferent") or {}) if isinstance((proposal_override.get("chosenReferent") or {}), dict) else {}).get("referentKind")) == "proposal", "proposal bridge should preserve chosen proposal referent", failures)

    proposal_boundary_shadow = make_shadow_bundle("proposal_boundary_drilldown")
    proposal_boundary_shadow["mainCtlDecision"]["answerScope"] = "Explain the approval boundary for the current proposal only."
    proposal_boundary_override = core.build_main_ctl_authoritative_contract_override(
        make_proposal_context_contract("proposal_continuation"),
        proposal_boundary_shadow,
        prompt_text="what is the approval boundary for that proposal",
    )
    expect(str(proposal_boundary_override.get("semanticFamily")) == "proposal_boundary_drilldown", "proposal-boundary bridge should preserve proposal_boundary_drilldown", failures)
    expect(str(((proposal_boundary_override.get("answerSeed") or {}) if isinstance((proposal_boundary_override.get("answerSeed") or {}), dict) else {}).get("scopeClass")) == "proposal_decision_or_drilldown", "proposal-boundary bridge should preserve proposal drilldown scope", failures)

    bound_term_shadow = make_shadow_bundle("bound_term_drilldown")
    bound_term_shadow["mainCtlDecision"]["answerScope"] = "Explain the requested term inside the currently bound proposal container."
    bound_term_override = core.build_main_ctl_authoritative_contract_override(
        make_proposal_context_contract("proposal_boundary_drilldown"),
        bound_term_shadow,
        prompt_text="what do you mean by that term here",
    )
    expect(str(bound_term_override.get("semanticFamily")) == "bound_term_drilldown", "bound-term bridge should preserve bound_term_drilldown", failures)
    expect(str(((bound_term_override.get("answerSeed") or {}) if isinstance((bound_term_override.get("answerSeed") or {}), dict) else {}).get("requiredSurfaceClass")) == "current_proposal_object", "bound-term bridge should stay on current proposal object when proposal container is active", failures)

    ambiguity_shadow = make_shadow_bundle("ambiguity_acknowledgement")
    ambiguity_shadow["mainCtlDecision"]["answerScope"] = "Clarify which bound thing is meant before answering."
    ambiguity_override = core.build_main_ctl_authoritative_contract_override(
        make_context_contract("ordinary_execute"),
        ambiguity_shadow,
        prompt_text="what do you mean by that term here",
    )
    expect(str(ambiguity_override.get("semanticFamily")) == "ambiguity_acknowledgement", "ambiguity bridge should preserve ambiguity_acknowledgement", failures)
    expect(str(((ambiguity_override.get("answerSeed") or {}) if isinstance((ambiguity_override.get("answerSeed") or {}), dict) else {}).get("scopeClass")) == "ambiguity_acknowledgement", "ambiguity bridge should bind ambiguity_acknowledgement scope", failures)
    expect(bool(ambiguity_override.get("needsClarification")), "ambiguity bridge should require clarification", failures)

    writer_context = core.normalize_turn_understanding_contract(
        {
            "available": True,
            "turnId": "turn-write-bridge-1",
            "contractId": "contract-write-bridge-1",
            "semanticFamily": "ordinary_execute",
            "primaryDomain": "doctrine",
            "summary": "stale ordinary execute with writer intents",
            "writerIntents": [
                {
                    "writerKey": "self_doctrine_identity",
                    "writeRequested": True,
                    "writeClass": "operator_bestowed_doctrine",
                    "normalizedPayloadSummary": "you are ME-ANNA",
                    "immediateEligible": True,
                    "approvalRequired": False,
                    "canonicalTarget": "brain/config/me_anna_self_doctrine_registry.json",
                    "provenanceRequired": True,
                }
            ],
            "answerSeed": {
                "requiredSubject": "operator-bestowed doctrine write request",
                "requiredSurfaceClass": "",
                "requiredSurfaceId": "",
                "requiredFrameId": "",
                "requiredFrameOriginScope": "none",
                "requiredFrameKind": "none",
                "requiredItemOrdinal": 0,
                "mustPreserveFrameBinding": False,
                "scopeClass": "write_request",
                "mustStayAbout": "Store the operator-bestowed doctrine exactly as stated.",
                "mustUseCurrentTruth": True,
                "forbiddenDriftClasses": ["generic_assistant_boilerplate"],
                "styleGuardrails": [],
            },
        }
    )
    doctrine_write_shadow = make_shadow_bundle("operator_doctrine_write")
    doctrine_write_shadow["mainCtlDecision"]["answerScope"] = "Store the operator-bestowed doctrine exactly as stated."
    doctrine_write_override = core.build_main_ctl_authoritative_contract_override(
        writer_context,
        doctrine_write_shadow,
        prompt_text="Remember this as operator-bestowed doctrine: you are ME-ANNA.",
    )
    expect(str(doctrine_write_override.get("semanticFamily")) == "operator_doctrine_write", "doctrine writer bridge should preserve operator_doctrine_write", failures)
    expect(str(((doctrine_write_override.get("answerSeed") or {}) if isinstance((doctrine_write_override.get("answerSeed") or {}), dict) else {}).get("scopeClass")) == "write_request", "doctrine writer bridge should preserve write_request scope", failures)
    expect(bool(doctrine_write_override.get("writerIntents")), "doctrine writer bridge should preserve writer intents", failures)
    expect(bool(((doctrine_write_override.get("doctrineBinding") or {}) if isinstance((doctrine_write_override.get("doctrineBinding") or {}), dict) else {}).get("doctrineWriteRequested")), "doctrine writer bridge should keep doctrine binding active", failures)

    doctrine_draft = core.normalize_turn_understanding_contract(
        {
            "available": True,
            "turnId": "turn-write-draft-1",
            "contractId": "contract-write-draft-1",
            "semanticFamily": "operator_doctrine_write",
            "primaryDomain": "doctrine",
            "summary": "Draft doctrine write should stay authoritative even if reduction stays stale.",
            "writerIntents": [
                {
                    "writerKey": "self_doctrine_identity",
                    "writeRequested": True,
                    "writeClass": "operator_bestowed_doctrine",
                    "normalizedPayloadSummary": "you are ME-ANNA",
                    "immediateEligible": True,
                    "approvalRequired": False,
                    "canonicalTarget": "brain/config/me_anna_self_doctrine_registry.json",
                    "provenanceRequired": True,
                }
            ],
            "answerSeed": {
                "requiredSubject": "operator-bestowed doctrine write request",
                "requiredSurfaceClass": "",
                "requiredSurfaceId": "",
                "requiredFrameId": "",
                "requiredFrameOriginScope": "none",
                "requiredFrameKind": "none",
                "requiredItemOrdinal": 0,
                "mustPreserveFrameBinding": False,
                "scopeClass": "write_request",
                "mustStayAbout": "Store the operator-bestowed doctrine exactly as stated.",
                "mustUseCurrentTruth": True,
                "forbiddenDriftClasses": ["generic_assistant_boilerplate"],
                "styleGuardrails": [],
            },
        }
    )
    stale_reduced = core.normalize_turn_understanding_contract(
        {
            "available": True,
            "turnId": "turn-write-reduced-1",
            "contractId": "contract-write-reduced-1",
            "semanticFamily": "ordinary_execute",
            "primaryDomain": "other",
            "summary": "Stale reduced contract should not own the committed writer turn.",
            "answerSeed": {
                "requiredSubject": "ordinary execute",
                "requiredSurfaceClass": "",
                "requiredSurfaceId": "",
                "requiredFrameId": "",
                "requiredFrameOriginScope": "none",
                "requiredFrameKind": "none",
                "requiredItemOrdinal": 0,
                "mustPreserveFrameBinding": False,
                "scopeClass": "current_only",
                "mustStayAbout": "ordinary execute",
                "mustUseCurrentTruth": True,
                "forbiddenDriftClasses": [],
                "styleGuardrails": [],
            },
        }
    )
    source_policy = {
        "semanticOwnerMode": "main_ctl_authoritative",
        "mainCtlAuthoritativeFamilies": ["operator_doctrine_write"],
    }
    resolved_contract, bridged, committed_source = core.resolve_committed_turn_understanding_contract(
        source_policy,
        reduced_contract=stale_reduced,
        contract_draft=doctrine_draft,
        shadow_bundle=doctrine_write_shadow,
        prompt_text="Remember this as operator-bestowed doctrine: you are ME-ANNA.",
    )
    expect(bridged, "committed contract resolver should bridge onto Main/CTL when writer family is green and allowlisted", failures)
    expect(str(committed_source) == "main_ctl_shadow_draft", "committed contract resolver should report main_ctl_shadow_draft as the authoritative source", failures)
    expect(str(resolved_contract.get("semanticFamily")) == "operator_doctrine_write", "committed contract resolver should choose the writer family, not the stale reduced family", failures)
    expect(bool(resolved_contract.get("writerIntents")), "committed contract resolver should preserve draft writer intents when reduction is stale", failures)

    bypass_review = core.build_turn_understanding_reduction_bypass_review(
        {"available": True, "turnId": "turn-write-bypass-1", "precontractId": "pre-write-bypass-1"},
        doctrine_draft,
        resolved_contract,
        {"summary": "draft-owned authoritative evidence"},
        reason=committed_source,
    )
    expect(bool(bypass_review.get("bypassed")), "bypass review should record that reduction was skipped", failures)
    expect(str(bypass_review.get("bypassReason")) == "main_ctl_shadow_draft", "bypass review should retain the authoritative committed source", failures)
    expect(str(bypass_review.get("reducedContractId") or "") == "", "bypass review should not claim a reduced contract id when reduction was skipped", failures)

    reduction_review = core.build_turn_understanding_reduction_review(
        {"available": True, "turnId": "turn-write-reduced-1", "precontractId": "pre-write-reduced-1"},
        doctrine_draft,
        stale_reduced,
        {"summary": "stale reduction evidence"},
        core.validate_turn_understanding_contract(stale_reduced),
    )
    marked_review = core.mark_turn_understanding_reduction_review_evidence_only(
        reduction_review,
        committed_contract=resolved_contract,
        rollout_meta={
            "available": True,
            "rolloutMode": "authoritative",
            "authoritativeSource": "understanding_contract",
        },
        committed_source=committed_source,
    )
    expect(str(marked_review.get("semanticOwnerState")) == "evidence_only", "reduction review should be evidence_only after Main/CTL authoritative commit", failures)
    expect(str(marked_review.get("semanticOwner")) == "turn_understanding_contract", "reduction review should report turn_understanding_contract as the semantic owner after Main/CTL commit", failures)
    expect(str(marked_review.get("committedSource")) == "main_ctl_shadow_draft", "reduction review should retain the committed source label for audit", failures)

    draft_only_contract = core.normalize_turn_understanding_contract(
        {
            "available": True,
            "turnId": "turn-draft-only-1",
            "contractId": "contract-draft-only-1",
            "semanticFamily": "name_doctrine",
            "identityQueryKind": "full_name",
            "primaryDomain": "self",
            "summary": "Answer from the current controller-owned full-name / doctrine readback.",
            "answerSeed": {
                "requiredSubject": "ME-ANNA full doctrinal name",
                "requiredSurfaceClass": "current_self_identity",
                "requiredSurfaceId": "me_anna_identity_current",
                "requiredFrameId": "",
                "requiredFrameOriginScope": "none",
                "requiredFrameKind": "none",
                "requiredItemOrdinal": 0,
                "mustPreserveFrameBinding": False,
                "scopeClass": "self_identity_report",
                "mustStayAbout": "Answer from the current controller-owned full-name / doctrine readback.",
                "mustUseCurrentTruth": True,
                "requiredSections": ["Current"],
                "forbiddenDriftClasses": ["generic_identity_fallback", "provider_persona"],
                "styleGuardrails": [],
            },
        }
    )
    direct_draft_contract, direct_draft_bridged, direct_draft_source = core.resolve_committed_turn_understanding_contract(
        {},
        reduced_contract=stale_reduced,
        contract_draft=draft_only_contract,
        shadow_bundle={},
        judge_meta={
            "judgeAttempted": True,
            "judgeSucceeded": True,
            "fallbackUsed": False,
        },
        prompt_text="what is your full name?",
    )
    expect(not direct_draft_bridged, "direct draft source should not report a Main/CTL bridge mismatch override", failures)
    expect(str(direct_draft_source) == "turn_understanding_draft", "valid judge-owned draft should commit directly when no reduction is needed", failures)
    expect(str(direct_draft_contract.get("semanticFamily")) == "name_doctrine", "direct draft source should preserve the collapsed name_doctrine family", failures)
    expect(str(direct_draft_contract.get("identityQueryKind")) == "full_name", "direct draft source should preserve the full-name query subtype", failures)
    direct_draft_review = core.mark_turn_understanding_reduction_review_evidence_only(
        core.build_turn_understanding_reduction_bypass_review(
            {"available": True, "turnId": "turn-draft-only-1", "precontractId": "pre-draft-only-1"},
            draft_only_contract,
            direct_draft_contract,
            {"summary": "direct draft commit"},
            reason=direct_draft_source,
        ),
        committed_contract=direct_draft_contract,
        rollout_meta={"available": True, "rolloutMode": "authoritative", "authoritativeSource": ""},
        committed_source=direct_draft_source,
    )
    expect(str(direct_draft_review.get("semanticOwnerState")) == "evidence_only", "reduction review should also demote to evidence_only when a non-authoritative CTL draft commits directly", failures)
    expect(str(direct_draft_review.get("committedSource")) == "turn_understanding_draft", "non-authoritative draft commit should preserve turn_understanding_draft source label", failures)

    active_rollout = {
        "available": True,
        "rolloutMode": "authoritative",
        "familyAllowlistMatch": True,
        "authoritativeSource": "understanding_contract",
    }
    active_policy = {
        "semanticOwnerMode": "main_ctl_authoritative",
        "mainCtlAuthoritativeFamilies": ["self_update_awareness", "operator_reciprocity_resolution", "operator_doctrine_write"],
    }
    expect(
        core.main_ctl_authoritative_state_active(active_policy, update_override, active_rollout, update_shadow),
        "main_ctl_authoritative_state_active should be true when the authoritative family is active even without a bridge mismatch",
        failures,
    )
    expect(
        not core.main_ctl_authoritative_state_active(active_policy, update_override, {"authoritativeSource": ""}, update_shadow),
        "main_ctl_authoritative_state_active should be false when authoritativeSource is not understanding_contract",
        failures,
    )

    fail_closed_state = core.turn_understanding_fail_closed_decision(
        purpose_override,
        {
            "rolloutMode": "authoritative",
            "authoritativeFamilies": ["self_purpose"],
            "failClosedFamilies": ["self_purpose"],
        },
        core.validate_turn_understanding_contract(purpose_override),
        {
            "judgeAttempted": True,
            "judgeSucceeded": False,
            "judgeSkipped": False,
            "fallbackUsed": True,
            "failureClass": "invalid_precontract_binding",
        },
        committed_source="main_ctl_shadow_draft",
    )
    expect(
        not bool(fail_closed_state.get("failClosed")),
        "green allowlisted main_ctl_shadow_draft should prevent fail_closed when the precontract judge failed first",
        failures,
    )

    no_override = core.build_main_ctl_authoritative_contract_override(
        make_context_contract(),
        {
            "available": True,
            "plannerMeta": {"status": "PASS"},
            "synthMeta": {"status": "FAIL"},
            "validation": {"status": "SKIP"},
            "mainCtlDecision": {"semanticOwner": "main_ctl", "semanticFamily": "self_identity"},
        },
        prompt_text="who are you?",
    )
    expect(not no_override, "bridge should not activate when synth/validation are not green", failures)

    if failures:
        raise SystemExit("FAIL main_ctl_authoritative_bridge_selftest\n- " + "\n- ".join(failures))
    print("PASS main_ctl_authoritative_bridge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
