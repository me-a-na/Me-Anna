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
                    "requiredSurfaceClass": "current_mission_purpose",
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
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL turn_understanding_contract_runtime_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_understanding_contract_runtime_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
