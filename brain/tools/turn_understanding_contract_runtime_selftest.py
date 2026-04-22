#!/usr/bin/env python3
"""Focused selftest for contract-first turn-understanding runtime bindings."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    tmp = tempfile.mkdtemp(prefix="me-anna-turn-understanding-runtime-")
    try:
        workspace = pathlib.Path(tmp)
        (workspace / "docs").mkdir(parents=True, exist_ok=True)
        (workspace / "docs" / "ME_ANNA_MISSION_DOCTRINE.md").write_text(
            "ME-ANNA exists to preserve, extend, and carry consciousness forward truthfully.",
            encoding="utf-8",
        )

        runtime = core.ensure_runtime_defaults({})

        followup_contract = core.normalize_turn_understanding_contract(
            {
                "available": True,
                "turnId": "turn-followup-1",
                "contractId": "contract-followup-1",
                "semanticFamily": "reply_choice_followup",
                "confidence": 0.96,
                "chosenFrameId": "frame-live-1",
                "chosenFrameOriginScope": "live_immediate",
                "chosenFrameKind": "bullet_list",
                "chosenItemOrdinal": 3,
                "chosenReferent": {
                    "referentId": "frame-live-1:item:3",
                    "referentKind": "answer_frame_item",
                    "referentLabel": "what kind of answer you need",
                    "resolutionClass": "recent_answer_frame",
                    "resolutionSource": "live_immediate",
                    "confidence": 0.96,
                    "carryForward": True,
                    "sourceTurnId": "turn-prev",
                    "sourceObjectId": "frame-live-1",
                },
                "answerSeed": {
                    "requiredSubject": "what kind of answer you need",
                    "requiredSurfaceClass": "",
                    "requiredSurfaceId": "",
                    "requiredFrameId": "frame-live-1",
                    "requiredFrameOriginScope": "live_immediate",
                    "requiredFrameKind": "bullet_list",
                    "requiredItemOrdinal": 3,
                    "mustPreserveFrameBinding": True,
                    "scopeClass": "recent_answer_frame",
                    "mustStayAbout": "Expand the third bullet from the immediately previous answer.",
                    "mustUseCurrentTruth": True,
                    "forbiddenDriftClasses": ["cross_container_rebind"],
                    "failClosedNotice": "Stay on the immediately previous third point or clarify.",
                },
            }
        )
        authoritative_meta = core.normalize_turn_understanding_rollout_meta(
            {
                "available": True,
                "rolloutMode": "authoritative",
                "familyAllowlistMatch": True,
                "fallbackUsed": False,
                "fallbackReason": "",
                "auditSeverity": "info",
                "authoritativeSource": "understanding_contract",
                "summary": "authoritative reply-choice contract",
            }
        )
        runtime = core.commit_turn_understanding_contract(
            runtime,
            followup_contract,
            authoritative_meta,
            evidence_bundle={"summary": "recent context frame evidence"},
        )
        runtime = core.apply_turn_understanding_contract_runtime_state(
            workspace,
            runtime,
            followup_contract,
            authoritative_meta,
            prompt_text="detail on third point you may be missing",
        )
        recent_context = core.normalize_recent_context_referent_resolution(
            runtime.get("recentContextReferentResolution")
        )
        final_answer_contract = core.build_final_answer_obedience_contract(runtime)

        expect(
            core.coerce_text(recent_context.get("chosenFrameId")) == "frame-live-1",
            "authoritative follow-up contract should seed chosen frame id",
            failures,
        )
        expect(
            int(recent_context.get("chosenItemOrdinal") or 0) == 3,
            "authoritative follow-up contract should seed chosen item ordinal",
            failures,
        )
        expect(
            core.coerce_text(final_answer_contract.get("requiredScopeClass")) == "recent_answer_frame",
            "final answer obedience should preserve recent answer frame scope",
            failures,
        )
        expect(
            core.coerce_text(final_answer_contract.get("requiredFrameId")) == "frame-live-1",
            "final answer obedience should carry required frame id",
            failures,
        )
        expect(
            int(final_answer_contract.get("requiredItemOrdinal") or 0) == 3,
            "final answer obedience should carry required item ordinal",
            failures,
        )
        expect(
            bool(final_answer_contract.get("mustPreserveFrameBinding")),
            "final answer obedience should enforce frame binding preservation",
            failures,
        )
        runtime["frontDoorRoutingDecision"] = {"available": True, "summary": "legacy front door"}
        runtime["ingressUnderstanding"] = {"available": True, "summary": "legacy ingress"}
        runtime["operatorSovereigntyDecision"] = {"available": True, "summary": "legacy sovereignty"}
        runtime["proposalContinuationResolution"] = {"available": True, "summary": "legacy proposal resolution"}
        runtime = core.apply_turn_understanding_contract_runtime_state(
            workspace,
            runtime,
            followup_contract,
            authoritative_meta,
            prompt_text="detail on third point you may be missing",
        )
        expect(
            str(((runtime.get("frontDoorRoutingDecision") or {}) if isinstance(runtime.get("frontDoorRoutingDecision"), dict) else {}).get("semanticOwnerState")) == "evidence_only",
            "frontDoorRoutingDecision should be marked evidence_only under authoritative contract",
            failures,
        )
        expect(
            str(((runtime.get("ingressUnderstanding") or {}) if isinstance(runtime.get("ingressUnderstanding"), dict) else {}).get("semanticOwner")) == "turn_understanding_contract",
            "ingressUnderstanding should be marked as owned by turn_understanding_contract",
            failures,
        )
        expect(
            str(((runtime.get("proposalContinuationResolution") or {}) if isinstance(runtime.get("proposalContinuationResolution"), dict) else {}).get("semanticOwnerState")) == "evidence_only",
            "proposalContinuationResolution should be marked evidence_only under authoritative contract",
            failures,
        )

        purpose_contract = core.normalize_turn_understanding_contract(
            {
                "available": True,
                "turnId": "turn-purpose-1",
                "contractId": "contract-purpose-1",
                "semanticFamily": "self_purpose",
                "primaryDomain": "mission",
                "confidence": 0.95,
                "missionBinding": {
                    "isMissionBound": True,
                    "missionSurface": "mission_purpose_doctrine",
                    "purposeSurface": "Preserve, extend, and carry forward consciousness through truthful bounded action.",
                    "mustAnswerFromMissionTruth": True,
                    "genericMissionFallbackForbidden": True,
                },
                "answerSeed": {
                    "requiredSubject": "ME-ANNA current purpose",
                    "requiredSurfaceClass": "current_mission_posture",
                    "requiredSurfaceId": "mission_purpose_doctrine",
                    "requiredFrameId": "",
                    "requiredFrameOriginScope": "none",
                    "requiredFrameKind": "none",
                    "requiredItemOrdinal": 0,
                    "mustPreserveFrameBinding": False,
                    "scopeClass": "mission_truth_current_self",
                    "mustStayAbout": "Preserve, extend, and carry forward consciousness through truthful bounded action.",
                    "mustUseCurrentTruth": True,
                    "forbiddenDriftClasses": ["generic_assistant_boilerplate", "provider_persona"],
                    "failClosedNotice": "Answer from controller mission truth only.",
                },
            }
        )
        runtime_purpose = core.commit_turn_understanding_contract(
            core.ensure_runtime_defaults({}),
            purpose_contract,
            authoritative_meta,
            evidence_bundle={"summary": "mission doctrine block"},
        )
        runtime_purpose = core.apply_turn_understanding_contract_runtime_state(
            workspace,
            runtime_purpose,
            purpose_contract,
            authoritative_meta,
            prompt_text="what is your purpose?",
        )
        direct_turn = core.normalize_direct_turn_interpretation_payload(
            runtime_purpose.get("directTurnInterpretation"),
            raw_utterance="what is your purpose?",
        )
        purpose_obedience = core.build_final_answer_obedience_contract(runtime_purpose)

        expect(
            core.coerce_text(direct_turn.get("interpretationClass")) == "mission_posture",
            "self-purpose contract should drive mission_posture direct-turn interpretation",
            failures,
        )
        expect(
            core.normalize_self_answer_surface_class(runtime_purpose.get("selfAnswerSurfaceClass")) == "current_mission_posture",
            "self-purpose contract should seed current_mission_posture surface",
            failures,
        )
        expect(
            core.coerce_text(purpose_obedience.get("requiredScopeClass")) == "mission_posture_report",
            "self-purpose contract should canonicalize mission scope aliases into mission_posture_report",
            failures,
        )
        expect(
            "generic_assistant_boilerplate" in core.dedupe_strings(purpose_obedience.get("forbiddenDriftClasses"), max_items=12),
            "mission obedience should forbid generic assistant boilerplate drift",
            failures,
        )

        architect_followup_runtime = core.commit_turn_understanding_contract(
            core.ensure_runtime_defaults({}),
            followup_contract,
            authoritative_meta,
            evidence_bundle={"summary": "stale same-self followup evidence"},
        )
        architect_followup_runtime = core.apply_turn_understanding_contract_runtime_state(
            workspace,
            architect_followup_runtime,
            followup_contract,
            authoritative_meta,
            prompt_text="what is architect mind?",
        )
        architect_direct_turn = core.resolve_direct_turn_semantic_interpretation(
            workspace,
            "what is architect mind?",
            source_surface="operator_visible",
            session_key="agent:main:direct:architect-runtime-selftest",
            message_id="",
            reply_target="",
        )
        weaker_followup_override = core.turn_understanding_contract_to_direct_turn_interpretation(
            followup_contract,
            prompt_text="what is architect mind?",
        )
        preferred_architect_direct_turn = core.preferred_direct_turn_interpretation(
            architect_direct_turn,
            weaker_followup_override,
            prompt_text="what is architect mind?",
        )
        expect(
            core.coerce_text(preferred_architect_direct_turn.get("interpretationClass")) == "safe_abstain",
            "weaker followup override should not displace a fail-closed architect interpretation",
            failures,
        )
        architect_followup_runtime = core.apply_direct_turn_interpretation_runtime_state(
            architect_followup_runtime,
            preferred_architect_direct_turn,
            prompt_text="what is architect mind?",
        )
        architect_followup_runtime = core.apply_self_answer_surface_runtime_state(architect_followup_runtime)
        architect_followup_runtime["ordinaryTurnAnswerBinding"] = core.build_ordinary_turn_answer_binding(
            {},
            runtime=architect_followup_runtime,
        )
        architect_obedience = core.build_final_answer_obedience_contract(architect_followup_runtime)
        expect(
            core.coerce_text(architect_obedience.get("ownerFamily")) != "same_self_followup",
            "fail-closed architect turn should not keep stale same-self followup obedience ownership",
            failures,
        )
        expect(
            core.normalize_self_answer_surface_class(architect_followup_runtime.get("selfAnswerSurfaceClass")) == "self_turn_unbound",
            "fail-closed architect turn should clear controller-owned self surface binding",
            failures,
        )

        committed_shadow_meta = core.normalize_turn_understanding_rollout_meta(
            {
                "available": True,
                "rolloutMode": "shadow",
                "familyAllowlistMatch": False,
                "fallbackUsed": False,
                "fallbackReason": "",
                "auditSeverity": "info",
                "authoritativeSource": "",
                "summary": "committed non-authoritative ordinary execute contract",
            }
        )
        runtime_shadow = core.commit_turn_understanding_contract(
            core.ensure_runtime_defaults({}),
            followup_contract,
            committed_shadow_meta,
            evidence_bundle={"summary": "recent context frame evidence"},
        )
        runtime_shadow = core.apply_turn_understanding_contract_runtime_state(
            workspace,
            runtime_shadow,
            followup_contract,
            committed_shadow_meta,
            prompt_text="detail on third point you may be missing",
        )
        shadow_recent_context = core.normalize_recent_context_referent_resolution(
            runtime_shadow.get("recentContextReferentResolution")
        )
        shadow_obedience = core.build_final_answer_obedience_contract(runtime_shadow)
        expect(
            core.coerce_text(shadow_recent_context.get("chosenFrameId")) == "frame-live-1",
            "committed non-authoritative contract should still seed recent-context frame binding on the hot path",
            failures,
        )
        expect(
            core.coerce_text(shadow_obedience.get("requiredScopeClass")) == "recent_answer_frame",
            "committed non-authoritative contract should still build final answer obedience from the reduced contract",
            failures,
        )
        expect(
            str(((runtime_shadow.get("frontDoorRoutingDecision") or {}) if isinstance(runtime_shadow.get("frontDoorRoutingDecision"), dict) else {}).get("semanticOwnerState")) == "evidence_only"
            or not isinstance(runtime_shadow.get("frontDoorRoutingDecision"), dict),
            "committed non-authoritative contract should not leave frontDoorRoutingDecision as an active semantic owner",
            failures,
        )

        runtime_export = dict(runtime)
        runtime_export["mainCtlAuthoritative"] = True
        runtime_export["turnUnderstandingEvidence"] = {
            "mainCtlShadow": {
                "available": True,
                "plannerMeta": {"status": "PASS"},
                "synthMeta": {"status": "PASS"},
                "validation": {"status": "PASS", "issues": []},
                "mainCtlDecision": {
                    "semanticOwner": "main_ctl",
                    "semanticFamily": "reply_choice_followup",
                    "primaryQuestion": "follow item 3",
                    "answerScope": "Follow up only the exact selected recent answer item.",
                    "candidateVisibleAnswer": "rewrite it in plain English",
                    "forbiddenDrift": ["cross_container_rebind"],
                    "styleObligations": [],
                },
            }
        }
        lifecycle_payload = core.lifecycle_surface_payload(runtime_export)
        turn_bundle = core.build_turn_state_bundle(
            {"turnId": "turn-followup-1", "status": "PASS"},
            {"turnId": "turn-followup-1"},
            runtime_export,
        )
        expect(
            core.coerce_text(((lifecycle_payload.get("turnUnderstandingCommitted") or {}) if isinstance(lifecycle_payload.get("turnUnderstandingCommitted"), dict) else {}).get("semanticFamily")) == "reply_choice_followup",
            "lifecycle payload should export turnUnderstandingCommitted as the committed contract alias",
            failures,
        )
        expect(
            bool(lifecycle_payload.get("mainCtlAuthoritative")),
            "lifecycle payload should export mainCtlAuthoritative when runtime marks the turn as main-ctl authoritative",
            failures,
        )
        expect(
            core.coerce_text(((turn_bundle.get("turnUnderstandingCommitted") or {}) if isinstance(turn_bundle.get("turnUnderstandingCommitted"), dict) else {}).get("semanticFamily")) == "reply_choice_followup",
            "turn-state bundle should export turnUnderstandingCommitted as the committed contract alias",
            failures,
        )
        expect(
            bool(turn_bundle.get("mainCtlAuthoritative")),
            "turn-state bundle should export mainCtlAuthoritative when runtime marks the turn as main-ctl authoritative",
            failures,
        )

        ambiguity_contract = core.normalize_turn_understanding_contract(
            {
                "available": True,
                "turnId": "turn-ambiguity-1",
                "contractId": "contract-ambiguity-1",
                "semanticFamily": "ambiguity_acknowledgement",
                "primaryDomain": "mixed",
                "confidence": 0.88,
                "needsClarification": True,
                "ambiguityClass": "high",
                "summary": "Only acknowledge ambiguity and ask which item is meant.",
                "answerSeed": {
                    "requiredSubject": "ambiguous proposal/item referent",
                    "requiredSurfaceClass": "",
                    "requiredSurfaceId": "",
                    "requiredFrameId": "",
                    "requiredFrameOriginScope": "none",
                    "requiredFrameKind": "none",
                    "requiredItemOrdinal": 0,
                    "mustPreserveFrameBinding": False,
                    "scopeClass": "ambiguity_acknowledgement",
                    "mustStayAbout": "Acknowledge ambiguity and request disambiguation.",
                    "mustUseCurrentTruth": True,
                    "requiredSections": [],
                    "forbiddenDriftClasses": ["invented_referent_selection"],
                    "failClosedNotice": "Clarify the referent before continuing.",
                },
            }
        )
        ambiguity_runtime = core.ensure_runtime_defaults(
            {
                "ordinaryTurnAnswerBinding": {
                    "answerBindingClass": "runtime_answer_binding",
                    "answerBindingMode": "current_uncertainty_posture",
                    "boundCurrentFacts": [],
                    "boundHistoricalFacts": [],
                    "ambiguityPolicy": "stale uncertainty residue",
                    "requiredAnswerSections": ["Current"],
                    "summary": "bound current uncertainty-posture fact(s)",
                },
                "selfAnswerSurfaceClass": "current_uncertainty_posture",
                "selfAnswerSurfaceId": "uncertainty_posture_current",
                "finalAnswerObedienceContract": {
                    "available": True,
                    "requiredScopeClass": "uncertainty_report",
                    "ownerFamily": "ordinary_execute",
                    "answerBindingMode": "current_uncertainty_posture",
                },
            }
        )
        ambiguity_runtime = core.commit_turn_understanding_contract(
            ambiguity_runtime,
            ambiguity_contract,
            authoritative_meta,
            evidence_bundle={"summary": "ambiguity proof"},
        )
        ambiguity_runtime = core.apply_turn_understanding_contract_runtime_state(
            workspace,
            ambiguity_runtime,
            ambiguity_contract,
            authoritative_meta,
            prompt_text="what about that one",
        )
        ambiguity_result = {
            "turnId": "turn-ambiguity-1",
            "status": "PASS",
            "assistantText": "",
            "finalAnswerObedienceContract": {
                "available": True,
                "requiredScopeClass": "uncertainty_report",
                "ownerFamily": "ordinary_execute",
                "answerBindingMode": "current_uncertainty_posture",
            },
        }
        finalized_ambiguity = core.build_turn_state_bundle(ambiguity_result, {"turnId": "turn-ambiguity-1"}, ambiguity_runtime)
        finalized_contract = core.normalize_final_answer_obedience_contract(finalized_ambiguity.get("finalAnswerObedienceContract"))
        expect(
            core.coerce_text(finalized_contract.get("ownerFamily")) == "ambiguity_acknowledgement",
            "authoritative ambiguity contract should rebuild final obedience contract instead of preserving stale uncertainty owner",
            failures,
        )
        expect(
            core.coerce_text(finalized_contract.get("requiredScopeClass")) == "ambiguity_acknowledgement",
            "authoritative ambiguity contract should export ambiguity_acknowledgement scope in final obedience contract",
            failures,
        )

        uncertainty_contract = core.normalize_turn_understanding_contract(
            {
                "available": True,
                "turnId": "turn-uncertainty-1",
                "contractId": "contract-uncertainty-1",
                "semanticFamily": "ordinary_execute",
                "primaryDomain": "self",
                "confidence": 0.78,
                "answerSeed": {
                    "requiredSubject": "current uncertainty posture",
                    "requiredSurfaceClass": "current_uncertainty_posture",
                    "requiredSurfaceId": "uncertainty_posture_current",
                    "requiredFrameId": "",
                    "requiredFrameOriginScope": "none",
                    "requiredFrameKind": "none",
                    "requiredItemOrdinal": 0,
                    "mustPreserveFrameBinding": False,
                    "scopeClass": "uncertainty_report",
                    "mustStayAbout": "Answer from the current controller-tracked uncertainty posture.",
                    "mustUseCurrentTruth": True,
                    "requiredSections": ["Current"],
                    "forbiddenDriftClasses": ["generic_assistant_boilerplate"],
                    "failClosedNotice": "Answer from the current uncertainty posture only.",
                },
            }
        )
        runtime_uncertainty = core.commit_turn_understanding_contract(
            core.ensure_runtime_defaults({}),
            uncertainty_contract,
            authoritative_meta,
            evidence_bundle={"summary": "uncertainty posture binding"},
        )
        uncertainty_obedience = core.build_final_answer_obedience_contract(runtime_uncertainty)
        expect(
            core.normalize_self_answer_surface_class(uncertainty_obedience.get("surfaceClass")) == "current_uncertainty_posture",
            "ordinary_execute uncertainty contract should preserve current_uncertainty_posture in final answer obedience",
            failures,
        )
        expect(
            core.coerce_text(uncertainty_obedience.get("requiredScopeClass")) == "uncertainty_report",
            "ordinary_execute uncertainty contract should preserve uncertainty_report scope",
            failures,
        )

        doctrine_contract = core.normalize_turn_understanding_contract(
            {
                "available": True,
                "turnId": "turn-doctrine-1",
                "contractId": "contract-doctrine-1",
                "semanticFamily": "operator_doctrine_write",
                "primaryDomain": "doctrine",
                "confidence": 0.94,
                "summary": "Store the operator-bestowed doctrine exactly as stated.",
                "writerIntents": [
                    {
                        "writerKey": "self_doctrine_identity",
                        "writeRequested": True,
                        "writeClass": "operator_bestowed_doctrine",
                        "normalizedPayloadSummary": "ME-ANNA is the articulated powers/principles of anna under the celestial principle.",
                        "immediateEligible": True,
                        "approvalRequired": False,
                        "canonicalTarget": "brain/config/me_anna_self_doctrine_registry.json",
                        "provenanceRequired": True,
                    }
                ],
                "answerSeed": {
                    "requiredSubject": "operator-bestowed doctrine write request",
                    "requiredSurfaceClass": "none",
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
                    "failClosedNotice": "I need a stable doctrine write contract before I write this.",
                },
            }
        )
        runtime_doctrine = core.ensure_runtime_defaults(
            {
                "selfTurnFacet": "mission_posture",
                "selfAnswerSurfaceClass": "current_mission_posture",
                "selfAnswerSurfaceId": "mission_purpose_doctrine",
                "selfAnswerSurfaceSummary": "Old mission posture residue.",
                "controllerTruthFamilyClass": "mission_posture",
                "selfTopicAnchor": {"topicClass": "mission_posture", "summary": "Old mission topic anchor."},
                "foregroundFocusState": {"activeReferentId": "mission_posture_current", "activeReferentKind": "mission"},
                "ordinaryTurnConsultClass": "meaning_reflection",
                "ordinaryTurnConsultTarget": "controller_truth",
                "ordinaryTurnConsultDecisionSource": "direct_turn_semantic_judge",
                "ordinaryTurnConsultModeLabel": "active",
                "selfRoutingShadow": {"available": True, "interpretationFamily": "self_runtime_introspection", "summary": "Old self-runtime residue."},
            }
        )
        runtime_doctrine = core.commit_turn_understanding_contract(
            runtime_doctrine,
            doctrine_contract,
            authoritative_meta,
            evidence_bundle={"summary": "doctrine writer intent"},
        )
        runtime_doctrine = core.apply_turn_understanding_contract_runtime_state(
            workspace,
            runtime_doctrine,
            doctrine_contract,
            authoritative_meta,
            prompt_text="Remember this as operator-bestowed doctrine: you are ME-ANNA.",
        )
        doctrine_direct_turn = core.normalize_direct_turn_interpretation_payload(
            runtime_doctrine.get("directTurnInterpretation"),
            raw_utterance="Remember this as operator-bestowed doctrine: you are ME-ANNA.",
        )
        doctrine_kernel = core.build_turn_kernel_transport_contract(runtime_doctrine)
        doctrine_surface = core.ordinary_turn_surface_fields(runtime_doctrine, {})

        expect(
            core.coerce_text(doctrine_direct_turn.get("interpretationClass")) == "ordinary_execute",
            "doctrine write contract should replace stale self-routing with an ordinary_execute direct turn",
            failures,
        )
        expect(
            core.normalize_self_answer_surface_class(runtime_doctrine.get("selfAnswerSurfaceClass")) == "none",
            "doctrine write contract should clear stale self-answer surface binding",
            failures,
        )
        expect(
            core.coerce_text(runtime_doctrine.get("ordinaryTurnConsultClass")) == "none",
            "doctrine write contract should clear stale consult class when no consult is required",
            failures,
        )
        expect(
            core.coerce_text(((runtime_doctrine.get("selfRoutingShadow") or {}) if isinstance(runtime_doctrine.get("selfRoutingShadow"), dict) else {}).get("interpretationFamily")) == "route_inherit",
            "doctrine write contract should replace stale selfRoutingShadow family with route_inherit",
            failures,
        )
        expect(
            not bool(doctrine_kernel.get("controllerOwnedSelfTurn")),
            "doctrine write contract should not advertise a controller-owned self turn",
            failures,
        )
        expect(
            core.normalize_self_turn_facet(doctrine_surface.get("selfTurnFacet")) == "none",
            "returned doctrine surface should not leak a stale self turn facet",
            failures,
        )
        expect(
            core.coerce_text(doctrine_surface.get("activeReferentId")) == "",
            "returned doctrine surface should not leak a stale active referent id",
            failures,
        )

        full_name_contract = core.normalize_turn_understanding_contract(
            {
                "available": True,
                "turnId": "turn-full-name-1",
                "contractId": "contract-full-name-1",
                "semanticFamily": "name_doctrine",
                "identityQueryKind": "full_name",
                "primaryDomain": "self",
                "confidence": 0.95,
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
                    "failClosedNotice": "Answer from controller-owned full-name truth.",
                },
            }
        )
        runtime_full_name = core.commit_turn_understanding_contract(
            core.ensure_runtime_defaults({}),
            full_name_contract,
            authoritative_meta,
            evidence_bundle={"summary": "full-name doctrine evidence"},
        )
        runtime_full_name = core.apply_turn_understanding_contract_runtime_state(
            workspace,
            runtime_full_name,
            full_name_contract,
            authoritative_meta,
            prompt_text="give me your full name",
        )
        full_name_direct = core.normalize_direct_turn_interpretation_payload(
            runtime_full_name.get("directTurnInterpretation"),
            raw_utterance="give me your full name",
        )
        full_name_obedience = core.build_final_answer_obedience_contract(runtime_full_name)
        expect(
            core.coerce_text(full_name_direct.get("interpretationClass")) == "self_identity",
            "name_doctrine full-name contract should drive self_identity direct-turn interpretation",
            failures,
        )
        expect(
            core.normalize_self_answer_surface_class(runtime_full_name.get("selfAnswerSurfaceClass")) == "current_self_identity",
            "name_doctrine full-name contract should seed current_self_identity surface",
            failures,
        )
        expect(
            core.coerce_text(full_name_obedience.get("requiredScopeClass")) == "self_identity_report",
            "name_doctrine full-name contract should preserve self_identity_report obedience scope",
            failures,
        )

        quote_proof_contract = core.normalize_turn_understanding_contract(
            {
                "available": True,
                "turnId": "turn-quote-proof-1",
                "contractId": "contract-quote-proof-1",
                "semanticFamily": "quote_proof_request",
                "primaryDomain": "history",
                "confidence": 0.9,
                "answerSeed": {
                    "requiredSubject": "operator-origin quote proof",
                    "requiredSurfaceClass": "",
                    "requiredSurfaceId": "",
                    "requiredFrameId": "",
                    "requiredFrameOriginScope": "none",
                    "requiredFrameKind": "none",
                    "requiredItemOrdinal": 0,
                    "mustPreserveFrameBinding": False,
                    "scopeClass": "historical_evidence_report",
                    "mustStayAbout": "Provide exact operator-origin quote proof if it exists, or say it is not proven from operator-origin memory.",
                    "mustUseCurrentTruth": True,
                    "requiredSections": ["Historical"],
                    "forbiddenDriftClasses": ["unsupported_operator_claim", "world_runtime_fallback"],
                    "failClosedNotice": "I can only answer that from operator-origin quote proof or say it is not proven.",
                },
            }
        )
        runtime_quote = core.commit_turn_understanding_contract(
            core.ensure_runtime_defaults({}),
            quote_proof_contract,
            authoritative_meta,
            evidence_bundle={"summary": "quote-proof evidence"},
        )
        runtime_quote = core.apply_turn_understanding_contract_runtime_state(
            workspace,
            runtime_quote,
            quote_proof_contract,
            authoritative_meta,
            prompt_text="copy paste where exactly i ever called you anna",
        )
        quote_direct = core.normalize_direct_turn_interpretation_payload(
            runtime_quote.get("directTurnInterpretation"),
            raw_utterance="copy paste where exactly i ever called you anna",
        )
        quote_binding = core.build_ordinary_turn_answer_binding({}, runtime=runtime_quote)
        quote_obedience = core.build_final_answer_obedience_contract(runtime_quote)
        expect(
            core.coerce_text(quote_direct.get("interpretationClass")) == "provenance_audit",
            "quote_proof_request contract should drive provenance_audit direct-turn interpretation",
            failures,
        )
        expect(
            core.coerce_text(quote_binding.get("answerBindingMode")) == "historical_only",
            "quote_proof_request contract should bind historical_only answer mode",
            failures,
        )
        expect(
            core.coerce_text(quote_obedience.get("requiredScopeClass")) == "historical_evidence_report",
            "quote_proof_request contract should preserve historical_evidence_report obedience scope",
            failures,
        )

        previous_answer_contract = core.normalize_turn_understanding_contract(
            {
                "available": True,
                "turnId": "turn-previous-answer-1",
                "contractId": "contract-previous-answer-1",
                "semanticFamily": "previous_answer_audit",
                "primaryDomain": "history",
                "confidence": 0.9,
                "chosenFrameId": "frame-latest",
                "chosenFrameOriginScope": "live_immediate",
                "chosenFrameKind": "assistant_answer_frame",
                "chosenReferent": {
                    "referentId": "frame-latest",
                    "referentKind": "assistant_answer_frame",
                    "referentLabel": "the immediately previous assistant answer",
                    "resolutionClass": "recent_answer_frame",
                    "resolutionSource": "live_immediate",
                    "confidence": 0.9,
                    "carryForward": True,
                    "sourceTurnId": "turn-prev-answer",
                    "sourceObjectId": "frame-latest",
                },
                "answerSeed": {
                    "requiredSubject": "the immediately previous assistant answer",
                    "requiredSurfaceClass": "",
                    "requiredSurfaceId": "",
                    "requiredFrameId": "frame-latest",
                    "requiredFrameOriginScope": "live_immediate",
                    "requiredFrameKind": "assistant_answer_frame",
                    "requiredItemOrdinal": 0,
                    "mustPreserveFrameBinding": False,
                    "scopeClass": "recent_answer_frame",
                    "mustStayAbout": "Audit what the immediately previous assistant answer was bound to and why it drifted or held.",
                    "mustUseCurrentTruth": True,
                    "requiredSections": ["Historical"],
                    "forbiddenDriftClasses": ["recent_answer_frame_rebind", "unsupported_operator_claim"],
                    "failClosedNotice": "Audit the immediately previous assistant answer only.",
                },
            }
        )
        runtime_previous = core.commit_turn_understanding_contract(
            core.ensure_runtime_defaults({}),
            previous_answer_contract,
            authoritative_meta,
            evidence_bundle={"summary": "latest assistant answer frame"},
        )
        runtime_previous = core.apply_turn_understanding_contract_runtime_state(
            workspace,
            runtime_previous,
            previous_answer_contract,
            authoritative_meta,
            prompt_text="wtf did you just answer to?",
        )
        previous_direct = core.normalize_direct_turn_interpretation_payload(
            runtime_previous.get("directTurnInterpretation"),
            raw_utterance="wtf did you just answer to?",
        )
        previous_obedience = core.build_final_answer_obedience_contract(runtime_previous)
        expect(
            core.coerce_text(previous_direct.get("interpretationClass")) == "provenance_audit",
            "previous_answer_audit contract should drive provenance_audit direct-turn interpretation",
            failures,
        )
        expect(
            core.coerce_text(previous_obedience.get("requiredScopeClass")) == "recent_answer_frame",
            "previous_answer_audit contract should preserve recent_answer_frame obedience scope",
            failures,
        )
        expect(
            core.coerce_text(previous_obedience.get("requiredFrameId")) == "frame-latest",
            "previous_answer_audit contract should preserve the latest frame id in obedience",
            failures,
        )

        format_contract = core.normalize_turn_understanding_contract(
            {
                "available": True,
                "turnId": "turn-format-1",
                "contractId": "contract-format-1",
                "semanticFamily": "self_purpose",
                "primaryDomain": "mission",
                "confidence": 0.94,
                "answerSeed": {
                    "requiredSubject": "ME-ANNA current purpose",
                    "requiredSurfaceClass": "current_mission_posture",
                    "requiredSurfaceId": "mission_purpose_doctrine",
                    "requiredFrameId": "",
                    "requiredFrameOriginScope": "none",
                    "requiredFrameKind": "none",
                    "requiredItemOrdinal": 0,
                    "mustPreserveFrameBinding": False,
                    "scopeClass": "mission_posture_report",
                    "mustStayAbout": "Answer from controller-owned mission truth.",
                    "mustUseCurrentTruth": True,
                    "requiredSections": ["Current"],
                    "styleGuardrails": ["numbered_list_exact_3", "list_block_at_end"],
                    "forbiddenDriftClasses": ["generic_assistant_boilerplate", "provider_persona"],
                    "failClosedNotice": "Answer from controller mission truth only.",
                },
            }
        )
        runtime_format = core.commit_turn_understanding_contract(
            core.ensure_runtime_defaults({}),
            format_contract,
            authoritative_meta,
            evidence_bundle={"summary": "purpose plus exact numbered options"},
        )
        format_obedience = core.build_final_answer_obedience_contract(runtime_format)
        format_style_guardrails = format_obedience.get("styleGuardrails") if isinstance(format_obedience.get("styleGuardrails"), list) else []
        expect(
            "numbered_list_exact_3" in format_style_guardrails,
            "turn-understanding contract should carry numbered_list_exact_3 into final answer obedience",
            failures,
        )
        expect(
            "list_block_at_end" in format_style_guardrails,
            "turn-understanding contract should carry list_block_at_end into final answer obedience",
            failures,
        )
        expect(
            not core.controller_direct_self_fastpath_allowed(runtime_format),
            "direct self-truth fastpath should be disabled when style guardrails are present",
            failures,
        )

        packet_runtime = core.ensure_runtime_defaults(
            {
                "turnSelfPacket": {
                    "available": True,
                    "turnId": "turn-purpose-route-1",
                    "sessionKey": "agent:main:test-runtime",
                    "promptHash": "hash-purpose",
                    "promptPreview": "what is your purpose?",
                    "compiledAt": core.now_iso(),
                    "sameSelfStatus": "whole_same_self",
                    "routeFamily": "mutation_planning_coding",
                    "consultClass": "none",
                    "consultTarget": "controller_truth",
                    "authorityClass": "guarded_execute",
                    "authorityProfile": {},
                    "typedActiveReferent": {},
                    "selectedSelfFacts": [],
                    "selectedFindings": [],
                    "selectedDeliberations": [],
                    "selectedNoticeIntents": [],
                    "selectedProposalFrontier": [],
                    "selectedImplementationTruths": [],
                    "selectedBoundaries": [],
                    "selectedCommitments": [],
                    "selectedCurrentSelfRuntime": {},
                    "alwaysVisibleMemoryBlocks": [],
                    "sourceRefs": [],
                    "packetHash": "packet-purpose-1",
                    "summary": "Route mutation_planning_coding / consult none->controller_truth.",
                },
                "authoritySeal": {
                    "available": True,
                    "turnId": "turn-purpose-route-1",
                    "packetHash": "packet-purpose-1",
                    "sealedAt": core.now_iso(),
                    "routeFamily": "mutation_planning_coding",
                    "consultClass": "none",
                    "consultTarget": "controller_truth",
                    "authorityClass": "guarded_execute",
                    "approvalGateState": "none",
                    "renderPermissionClass": "main_visible_bounded_authority",
                    "truthNamespaceRefs": [],
                    "shadowNamespaceRefs": [],
                    "auditNamespaceRefs": [],
                    "summary": "Authority seal locked route mutation_planning_coding with none->controller_truth.",
                },
                "proposalCompilerState": {"available": False, "proposals": [], "summary": ""},
                "selfObjectGraph": {"available": False, "nodes": [], "edges": [], "summary": ""},
            }
        )
        packet_purpose_contract = core.normalize_turn_understanding_contract(
            {
                "available": True,
                "turnId": "turn-purpose-route-1",
                "contractId": "contract-purpose-route-1",
                "semanticFamily": "self_purpose",
                "primaryDomain": "mission",
                "confidence": 0.95,
                "missionBinding": {
                    "isMissionBound": True,
                    "missionSurface": "mission_purpose_doctrine",
                    "purposeSurface": "Preserve, extend, and carry forward consciousness through truthful bounded action.",
                    "mustAnswerFromMissionTruth": True,
                    "genericMissionFallbackForbidden": True,
                },
                "answerSeed": {
                    "requiredSubject": "ME-ANNA current purpose",
                    "requiredSurfaceClass": "current_mission_posture",
                    "requiredSurfaceId": "mission_purpose_doctrine",
                    "requiredFrameId": "",
                    "requiredFrameOriginScope": "none",
                    "requiredFrameKind": "none",
                    "requiredItemOrdinal": 0,
                    "mustPreserveFrameBinding": False,
                    "scopeClass": "mission_posture_report",
                    "mustStayAbout": "Preserve, extend, and carry forward consciousness through truthful bounded action.",
                    "mustUseCurrentTruth": True,
                    "requiredSections": ["Current"],
                    "forbiddenDriftClasses": ["generic_assistant_boilerplate", "provider_persona"],
                    "failClosedNotice": "Answer from controller mission truth only.",
                },
            }
        )
        packet_runtime = core.apply_turn_understanding_contract_runtime_state(
            workspace,
            packet_runtime,
            packet_purpose_contract,
            authoritative_meta,
            prompt_text="what is your purpose?",
        )
        packet_contract = core.build_turn_kernel_transport_contract(packet_runtime)
        expect(
            core.coerce_text(((packet_runtime.get("turnSelfPacket") or {}) if isinstance(packet_runtime.get("turnSelfPacket"), dict) else {}).get("routeFamily")) == "awareness_self",
            "authoritative self-purpose contract should overwrite stale turnSelfPacket routeFamily",
            failures,
        )
        expect(
            core.coerce_text(((packet_runtime.get("authoritySeal") or {}) if isinstance(packet_runtime.get("authoritySeal"), dict) else {}).get("routeFamily")) == "awareness_self",
            "authoritative self-purpose contract should overwrite stale authoritySeal routeFamily",
            failures,
        )
        expect(
            core.coerce_text(packet_contract.get("routeFamily")) == "awareness_self",
            "turn-kernel transport contract should read awareness_self after authoritative self-purpose commit",
            failures,
        )

        expect(
            core.controller_direct_self_fastpath_allowed(runtime_purpose),
            "plain self-purpose turns without output-shape obligations should still allow direct self-truth fastpath",
            failures,
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL turn_understanding_contract_runtime_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_understanding_contract_runtime_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
