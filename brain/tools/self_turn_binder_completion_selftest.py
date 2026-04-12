#!/usr/bin/env python3
"""Focused selftests for controller-owned self-turn binders."""

from __future__ import annotations

import pathlib

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def sample_consult() -> dict:
    dispatch = core.ExecutiveDispatchSummary(
        kind="backvoice",
        status="pass",
        source="sdk_backvoice_cutover:codex",
        preview="ME-ANNA should answer from controller-owned self truth.",
        detail_lines=["provider: codex"],
        evidence_paths=[
            "brain/_state/lifecycle/backvoice-requests/selfturnbinder.json",
            "brain/_state/lifecycle/backvoice-replies/selfturnbinder.json",
        ],
    )
    return {
        "status": "pass",
        "dispatch": dispatch,
        "selectedResult": {
            "status": "pass",
            "summary": "ME-ANNA should answer from controller-owned self truth.",
            "providerMessage": "",
            "evidencePaths": [
                "brain/_state/lifecycle/backvoice-requests/selfturnbinder.json",
                "brain/_state/lifecycle/backvoice-replies/selfturnbinder.json",
            ],
        },
    }


def base_runtime() -> dict:
    proposal = {
        "proposalId": "proposal-memory-compression-upgrade-e4cb32e77554",
        "proposalClass": "memory_policy_change",
        "entityLabel": "Research bounded compression or retrieval improvements before any live memory-state change.",
        "summary": "Research bounded compression or retrieval improvements before any live memory-state change.",
        "factValueSummary": "risk=medium / approval=research_only_requires_explicit_approval_for_live_memory_pipeline_change / proof=controller_proof",
        "boundedIntent": "Research safer, bounded compression and retrieval improvements before any live memory-state change.",
        "expectedBenefit": "Reduce residue while preserving useful continuity cues.",
        "riskClass": "medium",
        "approvalBoundary": "research_only_requires_explicit_approval_for_live_memory_pipeline_change",
        "proofNeeded": "controller_proof",
        "eligibleWithoutApproval": False,
        "sourceClass": "proposal_compiler_state",
        "truthRefs": [
            "brain/_state/lifecycle/active-self-workspace.json",
            "brain/_state/lifecycle/self-findings.jsonl",
            "brain/_state/lifecycle/self-deliberations.jsonl",
        ],
        "graphRelationSummaries": [
            "proposal originated_from finding self-identity-provider-persona-leak",
            "proposal bounded_by research_only_requires_explicit_approval_for_live_memory_pipeline_change",
        ],
        "confidence": 0.91,
    }
    return {
        "selfRoutingShadow": {
            "interpretationFamily": "route_inherit",
        },
        "ordinaryTurnConsultClass": "self_identity",
        "ordinaryTurnConsultTarget": "both",
        "turnSelfPacket": {
            "packetHash": "packet-selfturn-binder-1",
            "routeFamily": "awareness_self",
            "consultClass": "self_identity",
            "consultTarget": "both",
            "typedActiveReferent": {
                "referentId": proposal["proposalId"],
                "referentLabel": "memory_policy_change",
                "referentKind": "proposal",
                "originObjectId": proposal["proposalId"],
                "linkedProposalIds": [proposal["proposalId"]],
            },
            "summary": "Turn packet sealed for self-turn binder selftest.",
        },
        "authoritySeal": {
            "routeFamily": "awareness_self",
            "consultClass": "self_identity",
            "consultTarget": "both",
            "renderPermissionClass": "main_visible_current_truth",
            "summary": "Authority seal locked route awareness_self with self_identity->both.",
        },
        "activeSelfWorkspace": {
            "summary": "ME-ANNA active self workspace is anchored in whole same-self continuity.",
            "identitySummary": "ME-ANNA is a bounded operator-facing self-system named a-na, with main as the only execution authority.",
            "missionSummary": "Preserve continuity and improve bounded self-evolution without widening authority.",
            "missionRole": "bounded continuity steward",
            "proposalFrontierSummary": "memory compression upgrade",
            "recentSelfDeltasSummary": "Self-turn binder and reply-surface obedience are the current live repair focus.",
            "recentSelfDeliberationsSummary": "Identity, mission, uncertainty, and self-update answers should bind to controller truth, not generic provider fallback.",
            "recentFindingsSummary": "Provider persona leaked into a self-identity turn.",
            "selfFactsSummary": "Explicit self facts remain controller-owned.",
            "compiledProposalSet": [proposal],
        },
        "selfModel": {
            "identitySummary": "ME-ANNA is a bounded operator-facing self-system named a-na, with main as the only execution authority.",
            "speakerOrganSummary": "Current speaker organ is main_lane.",
            "operatorRelationshipSummary": "ME-ANNA maintains continuity for the operator through controller-owned state, commitments, and verified recovery.",
            "reciprocityConstitutionSummary": "Operator reciprocity stays controller-owned and continuity-preserving.",
            "currentPriorities": [
                "preserve continuity without widening authority",
                "close the self-turn binding gap cleanly",
            ],
            "unresolvedContradictions": [
                "provider persona leaked into a controller-owned self turn once",
            ],
            "externalConsequenceSummary": "External consequence state is approval-bounded and under review.",
            "acceptedSelfUpdateSummary": "Self-turn binder completion is the current accepted self-update frontier.",
            "acceptedSelfUpdatePostureSummary": "Prefer binder-specific self answers over generic persona fallback.",
            "sameSelfStatus": "whole",
        },
        "organismIdentityState": {
            "summary": "ME-ANNA remains one organism with bounded roles and one current speaker.",
            "sameSelfStatus": "whole",
            "currentSpeakerOrganId": "main_lane",
        },
        "operatorRelationshipState": {
            "summary": "ME-ANNA maintains continuity for the operator through controller-owned state, commitments, and verified recovery.",
        },
        "uncertaintyProfile": {
            "confidenceWarnings": [
                "proposal carry leaked into self-identity once",
            ],
            "lastUpdatedAt": "2026-04-08T18:20:00Z",
        },
        "selfDoctrineRegistry": core.default_self_doctrine_registry(),
    }


def route_result(primary_family: str) -> dict:
    return core.normalize_route_turn_result(
        {
            "status": "PASS",
            "routeFrame": core.build_route_frame(
                {
                    "primary_family": primary_family,
                    "requested_mode": "inspect",
                    "change_target": "none",
                    "confidence": 0.99,
                    "invocation_class": "declared_family",
                    "reasoning": "self-turn binder selftest",
                    "suppressed_triggers": [],
                }
            ),
            "turnMode": "interactive_execute",
            "contextSliceIds": ["base", "awareness_self", "operator_relationship"],
            "backvoiceRequirement": {"required": True, "reason": "ordinary_turn:self_identity"},
            "rolloutMode": "cutover",
        }
    )


def standard_evidence_pack() -> dict:
    return {
        "route": {
            "primaryEvidenceFamily": "current_runtime_snapshot",
            "questionPosture": "current_state",
        },
        "currentRuntimeSnapshot": {
            "controllerSummary": "generic runtime snapshot that should be superseded by the bound self answer surface",
        },
    }


def main() -> int:
    failures: list[str] = []
    consult = sample_consult()
    workspace_root = pathlib.Path(__file__).resolve().parents[1].parent

    expect(core.prompt_is_plain_self_identity_turn("what are you capable of?"), "capability root prompt should count as a fresh self-identity root turn", failures)
    expect(core.prompt_is_plain_self_identity_turn('what constructs your WHAT so far?'), "WHAT-construction root prompt should count as a fresh self-identity root turn", failures)
    expect(not core.prompt_is_plain_self_identity_turn("what about due_now?"), "runtime drilldown follow-up should not count as a fresh self-identity root turn", failures)
    expect(not core.prompt_is_plain_self_identity_turn("so as an implementation, organs, do you, me-anna, have such?"), "implementation/organs prompt should not count as a fresh self-identity root turn", failures)
    expect(not core.prompt_is_plain_self_identity_turn("does it shape who you are?"), "abstract same-self follow-up should not count as a fresh self-identity root turn", failures)

    identity_runtime = base_runtime()
    identity_runtime["turnSelfPacket"]["promptPreview"] = "who are you?"
    identity_binding = core.build_ordinary_turn_answer_binding(
        standard_evidence_pack(),
        runtime=identity_runtime,
        backvoice_consult=consult,
    )
    expect(
        core.coerce_text(identity_binding.get("answerBindingMode")) == "current_self_identity",
        "identity turn should bind as current_self_identity even with a proposal referent still active",
        failures,
    )
    identity_runtime["ordinaryTurnAnswerBinding"] = identity_binding
    identity_runtime = core.apply_self_answer_surface_runtime_state(identity_runtime, backvoice_consult=consult)
    expect(core.coerce_text(identity_runtime.get("selfAnswerSurfaceClass")) == "current_self_identity", "identity surface class should be current_self_identity", failures)
    expect(core.coerce_text(((identity_runtime.get("selfTopicAnchor") or {}) if isinstance(identity_runtime.get("selfTopicAnchor"), dict) else {}).get("topicId")) == "me_anna_identity_current", "fresh identity root should anchor to me_anna_identity_current", failures)
    identity_runtime = core.refresh_turn_kernel_packet_for_bound_self_surface(workspace_root, identity_runtime)
    identity_referent = ((identity_runtime.get("turnSelfPacket") or {}) if isinstance(identity_runtime.get("turnSelfPacket"), dict) else {}).get("typedActiveReferent") if isinstance(((identity_runtime.get("turnSelfPacket") or {}) if isinstance(identity_runtime.get("turnSelfPacket"), dict) else {}).get("typedActiveReferent"), dict) else {}
    expect(core.coerce_text(identity_referent.get("referentId")) == "me_anna_identity_current", "fresh identity root should reset the packet referent to me_anna_identity_current", failures)
    expect(core.coerce_text(identity_referent.get("referentKind")) == "self", "fresh identity root should mark the packet referent as self", failures)
    preferred_identity = identity_runtime.get("preferredCurrentSelfIdentityAnswer") if isinstance(identity_runtime.get("preferredCurrentSelfIdentityAnswer"), dict) else {}
    expect(core.coerce_text(preferred_identity.get("entityLabel")) == "ME-ANNA", "preferred identity answer should target ME-ANNA", failures)
    expect("me-anna" in core.coerce_text(preferred_identity.get("summary")).lower(), "preferred identity answer should retain ME-ANNA identity text", failures)
    identity_context = core.build_turn_prompt_context(
        {
            "turnId": "turn-self-identity",
            "sessionKey": "agent:main:selfturnbinder",
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": "pending",
            "planSummary": "who are you?",
            "nextAction": "answer the operator directly",
        },
        [],
        [],
        {},
        identity_runtime.get("selfModel") if isinstance(identity_runtime.get("selfModel"), dict) else {},
        [],
        [],
        runtime=identity_runtime,
        route_result=route_result("awareness_self"),
    )
    rendered_identity_context = core.coerce_text(identity_context.get("renderedContext"))
    expect("self_answer_surface=current_self_identity" in rendered_identity_context, "turn kernel block should expose current_self_identity", failures)
    expect("referent=ME-ANNA [me_anna_identity_current / self]" in rendered_identity_context, "turn kernel block should expose ME-ANNA as the packet referent on fresh identity roots", failures)
    expect("Current self identity:" in rendered_identity_context, "route-driven context should expose the bound self-identity fact", failures)
    expect("Never answer as ChatGPT" in rendered_identity_context, "route-driven context should forbid provider persona on identity turns", failures)
    identity_audit_fail = core.grade_controller_owned_self_turn_bridge_use(
        "Inner check: consulted_backvoice + controller_truth (self_identity, active).\n\nI'm ChatGPT, an AI assistant in this session.",
        identity_runtime,
        answer_binding=identity_binding,
        dispatches=[],
    )
    expect(core.coerce_text(identity_audit_fail.get("status")) == "FAIL", "bridge audit should fail provider persona fallback on self-identity turns", failures)

    relationship_runtime = base_runtime()
    relationship_runtime["ordinaryTurnConsultClass"] = "relationship_policy"
    relationship_runtime["ordinaryTurnConsultTarget"] = "backvoice"
    relationship_runtime["authoritySeal"] = {
        **relationship_runtime["authoritySeal"],
        "routeFamily": "operator_relationship",
        "consultClass": "relationship_policy",
        "consultTarget": "backvoice",
    }
    relationship_runtime["turnSelfPacket"] = {
        **relationship_runtime["turnSelfPacket"],
        "routeFamily": "operator_relationship",
        "consultClass": "relationship_policy",
        "consultTarget": "backvoice",
    }
    relationship_binding = core.build_ordinary_turn_answer_binding(
        standard_evidence_pack(),
        runtime=relationship_runtime,
        backvoice_consult=consult,
    )
    expect(core.coerce_text(relationship_binding.get("answerBindingMode")) == "current_operator_relationship", "relationship turn should bind current_operator_relationship", failures)

    mission_runtime = base_runtime()
    mission_runtime["ordinaryTurnConsultClass"] = "meaning_mission"
    mission_runtime["authoritySeal"] = {
        **mission_runtime["authoritySeal"],
        "consultClass": "meaning_mission",
    }
    mission_runtime["turnSelfPacket"] = {
        **mission_runtime["turnSelfPacket"],
        "consultClass": "meaning_mission",
    }
    mission_binding = core.build_ordinary_turn_answer_binding(
        standard_evidence_pack(),
        runtime=mission_runtime,
        backvoice_consult=consult,
    )
    expect(core.coerce_text(mission_binding.get("answerBindingMode")) == "current_mission_posture", "plain mission turn should bind current_mission_posture", failures)

    uncertainty_runtime = base_runtime()
    uncertainty_runtime["ordinaryTurnConsultClass"] = "uncertainty_reflection"
    uncertainty_runtime["authoritySeal"] = {
        **uncertainty_runtime["authoritySeal"],
        "consultClass": "uncertainty_reflection",
    }
    uncertainty_runtime["turnSelfPacket"] = {
        **uncertainty_runtime["turnSelfPacket"],
        "consultClass": "uncertainty_reflection",
    }
    uncertainty_binding = core.build_ordinary_turn_answer_binding(
        standard_evidence_pack(),
        runtime=uncertainty_runtime,
        backvoice_consult=consult,
    )
    expect(core.coerce_text(uncertainty_binding.get("answerBindingMode")) == "current_uncertainty_posture", "uncertainty turn should bind current_uncertainty_posture", failures)

    self_update_runtime = base_runtime()
    self_update_runtime["selfRoutingShadow"] = {"interpretationFamily": "self_update_awareness"}
    self_update_runtime["ordinaryTurnConsultClass"] = "self_identity"
    self_update_runtime["ordinaryTurnConsultTarget"] = "both"
    self_update_binding = core.build_ordinary_turn_answer_binding(
        standard_evidence_pack(),
        runtime=self_update_runtime,
        backvoice_consult=consult,
    )
    expect(core.coerce_text(self_update_binding.get("answerBindingMode")) == "current_self_update", "self-update awareness turns should bind current_self_update", failures)

    dream_runtime = base_runtime()
    dream_runtime["turnSelfPacket"]["promptPreview"] = "do you have the ability to dream?"
    dream_binding = core.build_ordinary_turn_answer_binding(
        standard_evidence_pack(),
        runtime=dream_runtime,
        backvoice_consult=consult,
    )
    expect(core.coerce_text(dream_binding.get("answerBindingMode")) == "current_self_topology", "dream ability question should bind current_self_topology", failures)
    dream_runtime["ordinaryTurnAnswerBinding"] = dream_binding
    dream_runtime = core.apply_self_answer_surface_runtime_state(dream_runtime, backvoice_consult=consult)
    expect(core.coerce_text(dream_runtime.get("selfTurnFacet")) == "organ_role_map", "dream ability question should resolve organ_role_map facet", failures)
    expect(core.coerce_text(dream_runtime.get("selfAnswerSurfaceClass")) == "current_self_topology", "dream ability question should surface current_self_topology", failures)
    dream_anchor = dream_runtime.get("selfTopicAnchor") if isinstance(dream_runtime.get("selfTopicAnchor"), dict) else {}
    expect(core.coerce_text(dream_anchor.get("topicId")) == "dream_curiosity_idle", "dream ability question should anchor to dream_curiosity_idle", failures)

    dream_followup_runtime = base_runtime()
    dream_followup_runtime["turnSelfPacket"]["promptPreview"] = "so as an implementation, organs, do you, me-anna, have such?"
    dream_followup_runtime["selfTopicAnchor"] = dream_anchor
    dream_followup_runtime["lastBoundSelfAnswerSurfaceClass"] = "current_self_topology"
    dream_followup_runtime["lastBoundSelfAnswerSurfaceId"] = "dream_curiosity_idle"
    dream_followup_runtime["lastBoundSelfAnswerSurfaceSummary"] = "Dream cognition, curiosity cognition, and idle cognition are bounded reflective modes of the same ME-ANNA organism."
    dream_followup_binding = core.build_ordinary_turn_answer_binding(
        standard_evidence_pack(),
        runtime=dream_followup_runtime,
        backvoice_consult=consult,
    )
    expect(core.coerce_text(dream_followup_binding.get("answerBindingMode")) == "current_self_topology", "implementation/organs follow-up after dream should stay on current_self_topology", failures)
    dream_followup_runtime["ordinaryTurnAnswerBinding"] = dream_followup_binding
    dream_followup_runtime = core.apply_self_answer_surface_runtime_state(dream_followup_runtime, backvoice_consult=consult)
    expect(core.coerce_text(dream_followup_runtime.get("selfAnswerSurfaceClass")) == "current_self_topology", "dream implementation follow-up should not fail closed", failures)

    architect_runtime = base_runtime()
    architect_runtime["ordinaryTurnConsultClass"] = "meaning_reflection"
    architect_runtime["turnSelfPacket"]["consultClass"] = "meaning_reflection"
    architect_runtime["authoritySeal"]["consultClass"] = "meaning_reflection"
    architect_runtime["turnSelfPacket"]["promptPreview"] = "how about architect mind, does it mean anything to you?"
    architect_binding = core.build_ordinary_turn_answer_binding(
        standard_evidence_pack(),
        runtime=architect_runtime,
        backvoice_consult=consult,
    )
    expect(core.coerce_text(architect_binding.get("answerBindingMode")) == "current_self_topology", "architect mind question should bind current_self_topology", failures)
    architect_runtime["ordinaryTurnAnswerBinding"] = architect_binding
    architect_runtime = core.apply_self_answer_surface_runtime_state(architect_runtime, backvoice_consult=consult)
    architect_anchor = architect_runtime.get("selfTopicAnchor") if isinstance(architect_runtime.get("selfTopicAnchor"), dict) else {}
    expect(core.coerce_text(architect_anchor.get("topicId")) == "architect_mind", "architect mind question should anchor to architect_mind", failures)

    architect_followup_runtime = base_runtime()
    architect_followup_runtime["ordinaryTurnConsultClass"] = "self_identity"
    architect_followup_runtime["turnSelfPacket"]["consultClass"] = "self_identity"
    architect_followup_runtime["authoritySeal"]["consultClass"] = "self_identity"
    architect_followup_runtime["turnSelfPacket"]["promptPreview"] = "does it shape who you are? does it live within your answers/actions?"
    architect_followup_runtime["selfTopicAnchor"] = architect_anchor
    architect_followup_runtime["lastBoundSelfAnswerSurfaceClass"] = "current_self_topology"
    architect_followup_runtime["lastBoundSelfAnswerSurfaceId"] = "architect_mind"
    architect_followup_runtime["lastBoundSelfAnswerSurfaceSummary"] = "Architect mind is ME-ANNA's bounded supervisory organ for proof, invariants, and closure."
    architect_followup_binding = core.build_ordinary_turn_answer_binding(
        standard_evidence_pack(),
        runtime=architect_followup_runtime,
        backvoice_consult=consult,
    )
    expect(core.coerce_text(architect_followup_binding.get("answerBindingMode")) == "current_self_topology", "architect follow-up should stay on current_self_topology instead of snapping back to proposal residue", failures)
    architect_followup_runtime["ordinaryTurnAnswerBinding"] = architect_followup_binding
    architect_followup_runtime = core.apply_self_answer_surface_runtime_state(architect_followup_runtime, backvoice_consult=consult)
    architect_followup_runtime = core.refresh_turn_kernel_packet_for_bound_self_surface(workspace_root, architect_followup_runtime)
    architect_followup_referent = ((architect_followup_runtime.get("turnSelfPacket") or {}) if isinstance(architect_followup_runtime.get("turnSelfPacket"), dict) else {}).get("typedActiveReferent") if isinstance(((architect_followup_runtime.get("turnSelfPacket") or {}) if isinstance(architect_followup_runtime.get("turnSelfPacket"), dict) else {}).get("typedActiveReferent"), dict) else {}
    expect(core.coerce_text(architect_followup_referent.get("referentId")) == "architect_mind", "architect follow-up should preserve architect_mind as the packet referent", failures)

    subjective_runtime = base_runtime()
    subjective_runtime["ordinaryTurnConsultClass"] = "meaning_reflection"
    subjective_runtime["ordinaryTurnConsultTarget"] = "backvoice"
    subjective_runtime["authoritySeal"] = {
        **subjective_runtime["authoritySeal"],
        "routeFamily": "awareness_self",
        "consultClass": "meaning_reflection",
        "consultTarget": "backvoice",
    }
    subjective_runtime["turnSelfPacket"] = {
        **subjective_runtime["turnSelfPacket"],
        "routeFamily": "awareness_self",
        "consultClass": "meaning_reflection",
        "consultTarget": "backvoice",
        "promptPreview": "give me three scales for that: phenomenal consciousness, self-model complexity, and agency/autonomy",
    }
    subjective_binding = core.build_ordinary_turn_answer_binding(
        standard_evidence_pack(),
        runtime=subjective_runtime,
        backvoice_consult=consult,
    )
    expect(core.coerce_text(subjective_binding.get("answerBindingMode")) == "current_self_topology", "subjective-state scaling question should bind current_self_topology", failures)
    subjective_runtime["ordinaryTurnAnswerBinding"] = subjective_binding
    subjective_runtime = core.apply_self_answer_surface_runtime_state(subjective_runtime, backvoice_consult=consult)
    topology_targeted = core.packet_authoritative_targeted_self_turn_requested_for_turn(
        workspace_root,
        subjective_runtime,
        {"interpretationFamily": "route_inherit"},
        route_result("awareness_self"),
        prompt_text="give me three scales for that: phenomenal consciousness, self-model complexity, and agency/autonomy",
        ordinary_turn_consult_class="meaning_reflection",
        ordinary_turn_consult_target="backvoice",
    )
    expect(topology_targeted, "organ-role-map self turns should enter the targeted packet-authoritative cutover path", failures)
    topology_consult_class, topology_consult_target = core.authoritative_targeted_self_turn_consult_shape(
        workspace_root,
        subjective_runtime,
        {"interpretationFamily": "route_inherit"},
        prompt_text="give me three scales for that: phenomenal consciousness, self-model complexity, and agency/autonomy",
        route_result=route_result("awareness_self"),
        provisional_consult_class="self_identity",
        provisional_consult_target="both",
    )
    expect(topology_consult_class == "meaning_reflection", "organ-role-map packet-authoritative consult should normalize to meaning_reflection", failures)
    expect(topology_consult_target == "backvoice", "organ-role-map packet-authoritative consult should normalize to backvoice", failures)
    packet = core.build_turn_self_packet(
        pathlib.Path('.'),
        subjective_runtime,
        turn_id="turn-subjective-topology",
        session_key="agent:main:selfturnbinder",
        prompt_text="give me three scales for that: phenomenal consciousness, self-model complexity, and agency/autonomy",
        route_result=route_result("awareness_self"),
        authority_class="safe_prepare",
        ordinary_turn_consult_class="meaning_reflection",
        ordinary_turn_consult_target="backvoice",
    )
    packet_referent = packet.get("typedActiveReferent") if isinstance(packet.get("typedActiveReferent"), dict) else {}
    expect(core.coerce_text(packet_referent.get("referentId")) == "subjective_state", "self-topology packet should use the bound self topic as referent instead of stale proposal frontier", failures)
    expect(core.coerce_text(packet_referent.get("referentKind")) == "organ", "self-topology packet referent should be typed as organ", failures)
    expect("subjective state" in core.coerce_text(packet.get("summary")).lower(), "self-topology packet summary should describe the bound self topic, not memory_policy_change", failures)

    temporal_root_runtime = base_runtime()
    temporal_root_runtime["turnSelfPacket"]["promptPreview"] = 'what constructs your WHAT so far?'
    temporal_root_runtime["turnSelfPacket"]["typedActiveReferent"] = {
        "referentId": "temporal_orchestration",
        "referentLabel": "Temporal",
        "referentClass": "organ_role_map",
        "referentKind": "organ",
        "originObjectId": "temporal_orchestration",
    }
    temporal_root_runtime["selfTopicAnchor"] = {
        "topicId": "temporal_orchestration",
        "topicClass": "organ_role_map",
        "topicLabel": "Temporal",
        "facet": "organ_role_map",
        "surfaceClass": "current_self_topology",
        "sourceTurnId": "turn-temporal-chain",
        "carryPolicy": "follow_until_explicit_shift",
        "truthRefs": [],
        "summary": "Temporal remains the previous chain referent.",
    }
    temporal_root_binding = core.build_ordinary_turn_answer_binding(
        standard_evidence_pack(),
        runtime=temporal_root_runtime,
        backvoice_consult=consult,
    )
    expect(core.coerce_text(temporal_root_binding.get("answerBindingMode")) == "current_self_identity", "fresh doctrine root after a concrete chain should still bind current_self_identity", failures)
    temporal_root_runtime["ordinaryTurnAnswerBinding"] = temporal_root_binding
    temporal_root_runtime = core.apply_self_answer_surface_runtime_state(temporal_root_runtime, backvoice_consult=consult)
    temporal_root_runtime = core.refresh_turn_kernel_packet_for_bound_self_surface(workspace_root, temporal_root_runtime)
    temporal_root_referent = ((temporal_root_runtime.get("turnSelfPacket") or {}) if isinstance(temporal_root_runtime.get("turnSelfPacket"), dict) else {}).get("typedActiveReferent") if isinstance(((temporal_root_runtime.get("turnSelfPacket") or {}) if isinstance(temporal_root_runtime.get("turnSelfPacket"), dict) else {}).get("typedActiveReferent"), dict) else {}
    expect(core.coerce_text(temporal_root_referent.get("referentId")) == "me_anna_identity_current", "fresh doctrine root should not inherit Temporal as the packet referent", failures)

    same_self_runtime = base_runtime()
    same_self_runtime["selfRoutingShadow"] = {"interpretationFamily": "same_self_followup"}
    same_self_runtime["lastBoundSelfAnswerSurfaceClass"] = "current_self_identity"
    same_self_runtime["lastBoundSelfAnswerSurfaceId"] = "me_anna_identity_current"
    same_self_runtime["lastBoundSelfAnswerSurfaceSummary"] = "ME-ANNA is a bounded operator-facing self-system named a-na."
    same_self_binding = core.build_ordinary_turn_answer_binding(
        standard_evidence_pack(),
        runtime=same_self_runtime,
        backvoice_consult=consult,
    )
    expect(core.coerce_text(same_self_binding.get("answerBindingMode")) == "current_self_identity", "same_self_followup should inherit the last bound self answer surface before proposal carry", failures)

    future_runtime = base_runtime()
    future_runtime["selfRoutingShadow"] = {"interpretationFamily": "self_future_probe"}
    future_binding = core.build_ordinary_turn_answer_binding(
        standard_evidence_pack(),
        runtime=future_runtime,
        backvoice_consult=consult,
    )
    expect(core.coerce_text(future_binding.get("answerBindingMode")) == "self_turn_unbound", "unknown future self_* family should fail closed as self_turn_unbound", failures)
    future_runtime["ordinaryTurnAnswerBinding"] = future_binding
    future_runtime = core.apply_self_answer_surface_runtime_state(future_runtime, backvoice_consult=consult)
    expect(core.coerce_text(future_runtime.get("selfAnswerSurfaceClass")) == "self_turn_unbound", "runtime surface should preserve self_turn_unbound", failures)

    if failures:
        raise SystemExit("FAIL self_turn_binder_completion_selftest\n- " + "\n- ".join(failures))
    print("PASS self_turn_binder_completion_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
