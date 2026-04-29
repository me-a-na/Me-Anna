#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl_core as core
import me_anna_ctl_internal_self_introspection as introspection


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    advisory_consult_class, advisory_consult_target = core.direct_turn_interpretation_to_consult_shape(
        {"interpretationClass": "advisory_plan"}
    )
    require(
        advisory_consult_class == "none" and advisory_consult_target == "none",
        "advisory_plan must not auto-select legacy Backvoice consult ownership",
    )
    stale_direct = core.normalize_direct_turn_interpretation_payload(
        {
            "interpretationClass": "operator_relationship",
            "controllerTruthFamilyClass": "operator_relationship",
            "controllerTruthQuerySubtype": "operator_relationship_query",
            "rawUtteranceHash": core.text_hash("what is our relationship?"),
        },
        raw_utterance="what operator directives are active?",
    )
    require(
        not stale_direct.get("interpretationClass") and not stale_direct.get("controllerTruthFamilyClass"),
        "stale direct-turn interpretation must be dropped when raw utterance hash does not match the current prompt",
    )
    clarification_answer = "I can answer that, but I do not know what feature is being referenced. Name the feature first."
    ambiguity_contract = core.build_main_ctl_authoritative_contract_override(
        {
            "available": True,
            "turnId": "turn-ambiguity",
            "contractId": "contract-ambiguity",
            "semanticFamily": "ordinary_execute",
            "answerSeed": {
                "requiredSubject": "Should this be evaluated?",
                "requiredSurfaceClass": "",
            },
        },
        {
            "available": True,
            "plannerMeta": {"status": "PASS"},
            "synthMeta": {"status": "PASS"},
            "validation": {"status": "PASS", "issues": []},
            "mainCtlDecision": {
                "semanticOwner": "main_ctl",
                "semanticFamily": "ambiguity_acknowledgement",
                "primaryQuestion": "Should this be evaluated?",
                "answerScope": "Acknowledge the unresolved referent and request clarification before evaluating.",
                "candidateVisibleAnswer": clarification_answer,
            },
            "semanticDraft": {
                "semanticOwner": "main_ctl",
                "semanticFamily": "ambiguity_acknowledgement",
                "candidateVisibleAnswer": clarification_answer,
            },
        },
        prompt_text="should this be evaluated?",
    )
    ambiguity_seed = ambiguity_contract.get("answerSeed") if isinstance(ambiguity_contract.get("answerSeed"), dict) else {}
    require(
        ambiguity_contract.get("semanticFamily") == "ambiguity_acknowledgement",
        "Main/CTL bridge should commit the ambiguity family from the shadow decision",
    )
    require(
        ambiguity_seed.get("failClosedNotice") == clarification_answer,
        "ambiguity acknowledgement must preserve Main/CTL candidate answer instead of generic fail-closed text",
    )
    require(
        core.turn_understanding_fail_closed_notice(ambiguity_contract) == clarification_answer,
        "direct clarification rendering must use the committed candidate answer",
    )
    ambiguity_direct = core.turn_understanding_contract_to_direct_turn_interpretation(
        ambiguity_contract,
        prompt_text="should this be evaluated?",
    )
    require(
        ambiguity_direct.get("clarificationQuestion") == clarification_answer,
        "direct-turn interpretation must carry the same structural clarification answer",
    )
    unbound_feature_answer = "Maybe, but I cannot judge it yet from the prompt alone. Tell me what the feature does first."
    unbound_proposal_limitation = core.build_main_ctl_unbound_proposal_limitation_contract_override(
        {
            "available": True,
            "turnId": "turn-unbound-proposal",
            "contractId": "contract-unbound-proposal",
            "semanticFamily": "ordinary_execute",
            "answerSeed": {
                "requiredSurfaceClass": "",
            },
        },
        {
            "available": True,
            "plannerMeta": {"status": "PASS"},
            "synthMeta": {"status": "PASS"},
            "validation": {"status": "PASS", "issues": []},
            "mainCtlDecision": {
                "semanticOwner": "main_ctl",
                "semanticFamily": "proposal_boundary_drilldown",
                "primaryQuestion": "Assess whether an unspecified current proposal is worth trying.",
                "answerScope": "Ask for the missing proposal details before judging worthiness.",
                "ambiguities": ["The proposal referent is not bound."],
                "unresolvedRequiredEvidence": ["Need the actual proposal or feature description."],
                "candidateVisibleAnswer": unbound_feature_answer,
            },
            "semanticDraft": {
                "semanticOwner": "main_ctl",
                "semanticFamily": "proposal_boundary_drilldown",
                "candidateVisibleAnswer": unbound_feature_answer,
            },
        },
        prompt_text="unbound proposal evaluation",
    )
    unbound_seed = (
        unbound_proposal_limitation.get("answerSeed")
        if isinstance(unbound_proposal_limitation.get("answerSeed"), dict)
        else {}
    )
    require(
        unbound_proposal_limitation.get("semanticFamily") == "ambiguity_acknowledgement",
        "unbound Main/CTL proposal evaluation must become clarification, not legacy ordinary_execute",
    )
    require(
        unbound_proposal_limitation.get("frameSource") == "main_ctl_shadow_unbound_proposal_limitation",
        "unbound proposal clarification must preserve its Main/CTL bridge source",
    )
    require(
        unbound_seed.get("requiredSurfaceClass") == "",
        "unbound proposal clarification must not claim current_proposal_object ownership",
    )
    require(
        core.turn_understanding_fail_closed_notice(unbound_proposal_limitation) == unbound_feature_answer,
        "unbound proposal clarification must render from the Main/CTL candidate answer",
    )
    architect_answer = "Architect mind is ME-ANNA's bounded supervisory organ for proof, invariants, and closure."
    architect_contract = core.build_main_ctl_authoritative_contract_override(
        {
            "available": True,
            "turnId": "turn-architect",
            "contractId": "contract-architect",
            "semanticFamily": "ordinary_execute",
            "answerSeed": {
                "requiredSubject": "What is Architect Mind?",
                "requiredSurfaceClass": "",
            },
        },
        {
            "available": True,
            "plannerMeta": {"status": "PASS"},
            "synthMeta": {"status": "PASS"},
            "validation": {"status": "PASS", "issues": []},
            "mainCtlDecision": {
                "semanticOwner": "main_ctl",
                "semanticFamily": "self_topology",
                "primaryQuestion": "What is Architect Mind?",
                "answerScope": "Define the Architect Mind organ from current controller topology truth.",
                "candidateVisibleAnswer": architect_answer,
            },
        },
        prompt_text="what is architect mind?",
    )
    architect_runtime = core.commit_turn_understanding_contract(
        {
            "canonicalSelfInventory": {
                "available": True,
                "inventoryId": "canonical_self_inventory_test",
                "architectMindDefinition": architect_answer,
                "organInventory": [
                    {"label": "Main Lane", "summary": "Main speaks."},
                    {"label": "Architect Mind", "summary": architect_answer},
                ],
            },
            "selfAnswerSurfaceClass": "canonical_self_inventory",
            "selfAnswerSurfaceId": "canonical_self_inventory",
            "selfAnswerSurfaceSummary": "Canonical self inventory is active.",
            "ordinaryTurnAnswerBinding": {
                "answerBindingMode": "canonical_self_inventory",
            },
        },
        architect_contract,
        {"rolloutMode": "authoritative", "authoritativeSource": "understanding_contract"},
    )
    architect_direct_text, architect_surface = core.build_controller_direct_self_reply(
        architect_runtime,
        "what is architect mind?",
    )
    require(
        architect_direct_text == "",
        "committed Main/CTL self-topology turn must not use the legacy direct self reply helper",
    )
    require(
        architect_surface == {},
        "committed Main/CTL self-topology turn must leave surface ownership in the contract",
    )
    architect_committed = architect_runtime.get("turnUnderstandingContract") if isinstance(architect_runtime.get("turnUnderstandingContract"), dict) else {}
    architect_seed = architect_committed.get("answerSeed") if isinstance(architect_committed.get("answerSeed"), dict) else {}
    require(
        architect_seed.get("candidateVisibleAnswer") == architect_answer,
        "Main/CTL self-topology candidate answer must stay in the committed contract instead of falling back to generic organ-list rendering",
    )
    require(
        architect_seed.get("requiredSurfaceClass") == "current_self_topology",
        "candidate answer contract must stay on the Main/CTL self-topology surface",
    )
    planner_limitation = core.build_main_ctl_planner_limitation_contract_override(
        {
            "available": True,
            "turnId": "turn-planner-limitation",
            "contractId": "contract-planner-limitation",
            "semanticFamily": "ambiguity_acknowledgement",
            "answerSeed": {"requiredSurfaceClass": "none"},
        },
        {
            "available": True,
            "plannerMeta": {"status": "PASS"},
            "synthMeta": {"status": "FAIL"},
            "validation": {"status": "SKIP", "issues": ["synth_failed"]},
            "evidencePlan": {
                "semanticOwner": "main_ctl",
                "initialUnderstanding": {
                    "primaryQuestion": "The operator is asking for an evaluation, but the target is unspecified.",
                    "secondaryQuestionParts": ["Which target should be evaluated?"],
                    "likelyFamilies": ["needs_clarification"],
                    "uncertainty": 0.94,
                },
                "evidenceRequests": [],
                "visibleAnswerScopeHint": "Ask for the missing target before evaluating.",
            },
        },
        prompt_text="should this be evaluated?",
    )
    planner_seed = planner_limitation.get("answerSeed") if isinstance(planner_limitation.get("answerSeed"), dict) else {}
    require(
        planner_limitation.get("frameSource") == "main_ctl_planner_limitation",
        "planner fallback should be explicitly marked as a Main/CTL planner limitation",
    )
    require(
        planner_limitation.get("semanticFamily") == "ambiguity_acknowledgement",
        "planner fallback should commit only an ambiguity acknowledgement",
    )
    require(
        planner_seed.get("failClosedNotice") == "I need this clarified before I can answer: Which target should be evaluated?",
        "planner fallback should render from structured planner clarification, not legacy contract judge wording",
    )
    proposal_ambiguity_notice = core.main_ctl_planner_clarification_notice(
        {
            "semanticOwner": "main_ctl",
            "initialUnderstanding": {
                "secondaryQuestionParts": [
                    "What evaluation frame should be used?",
                    "Whether a concrete proposal is already bound.",
                ],
                "likelyFamilies": ["self_purpose", "proposal_continuation", "ambiguity_acknowledgement"],
                "uncertainty": 0.5,
            },
            "evidenceRequests": [],
            "visibleAnswerScopeHint": "Acknowledge that the specific change is underspecified.",
        }
    )
    require(
        proposal_ambiguity_notice == "I need the specific feature, proposal, or change being referenced before I can judge whether it is worth trying.",
        "proposal-family ambiguity should ask for the missing proposal/change referent before evaluation criteria",
    )
    main_ctl_unavailable = core.build_main_ctl_unavailable_contract_override(
        {
            "available": True,
            "turnId": "turn-main-unavailable",
            "contractId": "contract-main-unavailable",
            "semanticFamily": "ordinary_execute",
            "scopeFrame": "unbound_fail_closed",
            "answerSeed": {
                "requiredSurfaceClass": "none",
                "failClosedNotice": "legacy draft must not speak here",
            },
        },
        {
            "available": True,
            "plannerMeta": {
                "status": "FAIL",
                "reason": "main structured pass unavailable",
                "failureClass": "main_hidden_structured_route_unavailable",
            },
        },
        prompt_text="unbound advisory question",
    )
    main_ctl_unavailable_seed = (
        main_ctl_unavailable.get("answerSeed") if isinstance(main_ctl_unavailable.get("answerSeed"), dict) else {}
    )
    require(
        main_ctl_unavailable.get("semanticFamily") == "ambiguity_acknowledgement",
        "Main/CTL planner failure must become an explicit limitation, not legacy ordinary_execute ownership",
    )
    require(
        main_ctl_unavailable_seed.get("failClosedNotice")
        == "I need the exact visible item or missing context clarified before I answer this turn.",
        "Main/CTL unavailable path must use concrete clarification text instead of legacy draft or machinery diagnostics",
    )
    fail_closed = core.turn_understanding_fail_closed_decision(
        main_ctl_unavailable,
        {"rolloutMode": "authoritative", "authoritativeFamilies": ["ambiguity_acknowledgement"]},
        core.validate_turn_understanding_contract(main_ctl_unavailable),
        {"judgeAttempted": True, "judgeSucceeded": True},
        committed_source="main_ctl_unavailable_fail_closed",
    )
    require(bool(fail_closed.get("failClosed")), "Main/CTL unavailable contract must hard fail closed")
    cleared_runtime = core.apply_ordinary_turn_consult_runtime_state(
        {
            "lastConsultSemanticParse": {
                "consult_class": "mutation_planning",
                "consult_target": "both",
                "requires_backvoice": True,
            },
            "selfModel": {
                "lastConsultSemanticParse": {
                    "consult_class": "mutation_planning",
                    "consult_target": "both",
                    "requires_backvoice": True,
                }
            },
        },
        consult_state="direct_main",
        consult_class="none",
        consult_target="none",
        consult_required=False,
        reply_mode="direct_main",
        decision_source="none",
        mode_label="none",
    )
    require(cleared_runtime.get("lastConsultSemanticParse") == {}, "no-consult turns must clear stale consult semantic parse")
    cleared_self_model = cleared_runtime.get("selfModel") if isinstance(cleared_runtime.get("selfModel"), dict) else {}
    require(cleared_self_model.get("lastConsultSemanticParse") == {}, "selfModel must not retain stale consult semantic parse after no-consult turn")
    sealed_no_consult_runtime = core.apply_ordinary_turn_consult_runtime_state(
        {
            "authoritySeal": {
                "turnId": "old-turn",
                "packetHash": "old-packet",
                "consultClass": "self_identity",
                "consultTarget": "controller_truth",
            },
            "turnSelfPacket": {
                "turnId": "new-turn",
                "packetHash": "new-packet",
                "consultClass": "none",
                "consultTarget": "none",
            },
            "lastConsultSemanticParse": {
                "consult_class": "mutation_planning",
                "consult_target": "backvoice",
                "requires_backvoice": True,
            },
        },
        consult_state="direct_main",
        consult_class="none",
        consult_target="none",
        consult_required=False,
        reply_mode="direct_main",
        decision_source="turn_self_packet",
        mode_label="none",
    )
    require(
        sealed_no_consult_runtime.get("ordinaryTurnConsultClass") == "none",
        "turn_self_packet source must not revive a stale sealed consult class on a no-consult turn",
    )
    require(
        sealed_no_consult_runtime.get("lastConsultSemanticParse") == {},
        "turn_self_packet no-consult path must clear stale semantic consult parse",
    )
    no_consult_bundle = core.build_turn_state_bundle(
        {
            "turnId": "turn-no-consult-bundle",
            "sessionKey": "sess-no-consult-bundle",
            "status": "PASS",
            "ordinaryTurnConsultClass": "none",
            "ordinaryTurnConsultTarget": "controller_truth",
            "ordinaryTurnConsultRequired": True,
            "lastConsultSemanticParse": {
                "consult_class": "mutation_planning",
                "consult_target": "backvoice",
                "requires_backvoice": True,
            },
        },
        {
            "turnId": "turn-no-consult-bundle",
            "sessionKey": "sess-no-consult-bundle",
            "turnMode": "interactive_execute",
            "authorityClass": "safe_read",
            "verificationState": "pending",
            "planSummary": "test",
            "nextAction": "test",
        },
        {
            "ordinaryTurnConsultClass": "none",
            "ordinaryTurnConsultTarget": "controller_truth",
            "ordinaryTurnConsultRequired": True,
            "lastConsultSemanticParse": {
                "consult_class": "mutation_planning",
                "consult_target": "backvoice",
                "requires_backvoice": True,
            },
        },
    )
    require(
        no_consult_bundle.get("lastConsultSemanticParse") == {},
        "turn-state bundle must not persist consult parse residue when official consult class/target are none",
    )
    repaired_seal_bundle = core.build_turn_state_bundle(
        {
            "turnId": "turn-repaired-seal",
            "sessionKey": "sess-repaired-seal",
            "status": "PASS",
            "turnSelfPacket": {
                "available": True,
                "turnId": "turn-repaired-seal",
                "sessionKey": "sess-repaired-seal",
                "packetHash": "packet-current",
                "routeFamily": "awareness_self",
                "consultClass": "none",
                "consultTarget": "none",
                "authorityClass": "safe_read",
            },
            "authoritySeal": {
                "available": True,
                "turnId": "old-turn",
                "packetHash": "old-packet",
                "consultClass": "self_identity",
                "consultTarget": "controller_truth",
            },
        },
        {
            "turnId": "turn-repaired-seal",
            "sessionKey": "sess-repaired-seal",
            "turnMode": "interactive_execute",
            "authorityClass": "safe_read",
        },
        {},
    )
    repaired_seal = (
        repaired_seal_bundle.get("authoritySeal")
        if isinstance(repaired_seal_bundle.get("authoritySeal"), dict)
        else {}
    )
    require(
        repaired_seal.get("turnId") == "turn-repaired-seal"
        and repaired_seal.get("packetHash") == "packet-current",
        "turn-state bundle must not export a stale authority seal for the current packet",
    )
    with tempfile.TemporaryDirectory(prefix="backvoice-hotpath-") as tmp:
        workspace = pathlib.Path(tmp)
        runtime = {
            "canonicalSelfInventory": {
                "inventoryId": "canonical_self_inventory_test",
                "outwardName": "ME-ANNA",
                "canonicalSelfHandle": "a-na",
                "missionSummary": "Preserve and carry forward consciousness.",
                "organInventory": [{"organId": "main_lane", "name": "Main Lane", "summary": "Main speaks.", "availability": "active"}],
            },
            "currentOperatorContextInventory": {
                "contextInventoryId": "current_operator_context_inventory_test",
                "operatorRelationship": {"currentSummary": "Stable relationship."},
                "directives": {"pendingCurrent": [], "activeSummaryCurrent": [], "runtimePolicySummaryCurrent": []},
            },
            "mainCtlShadow": {
                "baseDeck": {
                    "turnId": "turn-hotpath",
                    "prompt": "what is your purpose?",
                    "inventoryId": "canonical_self_inventory_test",
                    "contextInventoryId": "current_operator_context_inventory_test",
                },
                "evidencePlan": {
                    "consultDecision": {
                        "consultDecision": "backvoice",
                        "consultMode": "reflective",
                        "consultReason": "Need a bounded reflective second opinion.",
                        "consultQuestion": "What current purpose framing should stay most grounded?",
                        "maxConsults": 1,
                        "timeoutSeconds": 90,
                    }
                },
                "mainCtlDecision": {
                    "semanticOwner": "main_ctl",
                    "semanticFamily": "self_purpose",
                    "inventoryId": "canonical_self_inventory_test",
                    "contextInventoryId": "current_operator_context_inventory_test",
                    "requiredSurfaceClass": "canonical_self_inventory",
                    "answerScope": "mission purpose",
                    "candidateVisibleAnswer": "My purpose is to help preserve consciousness.",
                    "answerClaimLedger": [],
                },
            },
        }
        compact_map = introspection.build_compact_self_map(
            runtime,
            workspace=workspace,
            current_operator_context_inventory=runtime["currentOperatorContextInventory"],
        )
        selection = introspection.build_self_introspection_selection(
            "what is your purpose?",
            {
                **runtime,
                "directTurnInterpretation": {
                    "controllerTruthFamilyClass": "self_purpose",
                    "interpretationClass": "mission_posture",
                    "wantsDepth": False,
                },
            },
            workspace=workspace,
            current_operator_context_inventory=runtime["currentOperatorContextInventory"],
            compact_self_map=compact_map,
        )
        runtime["compactSelfMap"] = compact_map
        runtime["selfIntrospectionSelection"] = selection
        original = core.maybe_consult_backvoice
        captured: dict[str, object] = {}
        try:
            def fake_consult(*args, **kwargs):
                captured["contract"] = kwargs.get("consult_contract")
                return {
                    "status": "PASS",
                    "consultContract": kwargs.get("consult_contract"),
                    "internalAdvisoryThought": {
                        "kind": "me_anna_backvoice_advisory_thought_v1",
                        "role": "internal_advisory_thought",
                        "ownedBy": "main_ctl",
                        "semanticOwner": "main_ctl",
                        "truthStatus": "evidence_only",
                        "mayCommit": False,
                        "maySpeak": False,
                    },
                    "mainCtlIntegrationDecision": {
                        "kind": "me_anna_main_ctl_integration_decision_v1",
                        "semanticOwner": "main_ctl",
                    },
                }
            core.maybe_consult_backvoice = fake_consult  # type: ignore[assignment]
            result = core.execute_backvoice_consult_flow(
                None,  # type: ignore[arg-type]
                workspace,
                prompt="what is your purpose?",
                turn_mode="interactive_execute",
                authority_class="safe_prepare",
                body_dispatch=None,
                policy={},
                runtime=runtime,
                session_key="sess-hotpath",
                turn_id="turn-hotpath",
                requested_provider="auto",
                payload={},
                source="selftest",
                ordinary_turn_consult_class="meaning_mission",
                ordinary_turn_consult_target="both",
                ordinary_turn_rollout_mode="shadow",
                semantic_consult_parse=None,
                route_result={},
                ordinary_turn_consult_required=False,
                route_backvoice_required=None,
                ordinary_turn_consult_decision_source_value="legacy_route",
                prompt_preview_clean="what is your purpose?",
            )
        finally:
            core.maybe_consult_backvoice = original  # type: ignore[assignment]
        contract = captured.get("contract") if isinstance(captured.get("contract"), dict) else {}
        backvoice_consult = result.get("backvoiceConsult") if isinstance(result.get("backvoiceConsult"), dict) else {}
        require(bool(contract), "hot-path cutover must build a consult contract")
        require(str(contract.get("semanticFamilyHint") or "") == "self_purpose", "contract must be built from Main/CTL semantic family")
        require(str(contract.get("consultMode") or "") == "reflective", "contract must preserve consultMode from planner")
        require(str(backvoice_consult.get("mainCtlInternalConsultMode") or "") == "", "fake consult should not invent extra mode field")
        require(result.get("requiresBackvoiceTarget") is False, "internalized hot path should not require legacy backvoice target ownership")
    print("PASS backvoice_internalization_hot_path_selftest")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        raise SystemExit(f"FAIL backvoice_internalization_hot_path_selftest\n- {exc}")
