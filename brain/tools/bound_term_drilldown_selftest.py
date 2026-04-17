#!/usr/bin/env python3
"""Focused selftest for packet-bound term drilldowns."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_bundle(
    workspace: pathlib.Path,
    conn,
    *,
    turn_id: str,
    session_key: str,
    bundle: dict,
) -> None:
    plan = {
        "turnId": turn_id,
        "sessionKey": session_key,
        "agentId": "main",
        "turnMode": "interactive_execute",
        "authorityClass": "safe_prepare",
        "verificationState": "verified",
        "promptHash": "hash-" + turn_id,
        "promptPreview": core.coerce_text(bundle.get("reason")) or turn_id,
        "planSummary": core.coerce_text(bundle.get("reason")) or turn_id,
        "nextAction": "answer the user directly",
        "recoveryMode": False,
        "originClass": "operator",
        "visibilityClass": "operator_visible",
        "originRef": "",
        "createdAt": core.now_iso(),
        "updatedAt": core.now_iso(),
    }
    core.upsert_turn_plan(conn, plan)
    core.write_json_file(workspace / core.turn_state_bundle_rel(turn_id), bundle)


def temporal_turn_bundle(session_key: str, turn_id: str) -> dict:
    return {
        "turnId": turn_id,
        "sessionKey": session_key,
        "reason": "do you know what temporal is currently doing for you?",
        "ordinaryTurnConsultClass": "self_identity",
        "ordinaryTurnConsultTarget": "both",
        "ordinaryTurnConsultDecisionSource": "turn_self_packet",
        "selfTurnFacet": "self_runtime",
        "selfTopicAnchor": {
            "topicId": "temporal",
            "topicClass": "runtime_organ",
            "topicLabel": "Temporal Runtime and Orchestration",
            "facet": "self_runtime",
            "surfaceClass": "current_self_runtime",
            "sourceTurnId": turn_id,
            "truthRefs": ["brain/_state/lifecycle/temporal-awareness-state.json"],
            "summary": "Temporal runtime and orchestration are controller-owned current self-runtime truth.",
        },
        "selfAnswerSurfaceClass": "current_self_runtime",
        "selfAnswerSurfaceId": "temporal_orchestration",
        "selfAnswerSurfaceSummary": "Temporal runtime reached 127.0.0.1:9233 in namespace default. / Temporal worker is running for ME-ANNA mirror execution. / posture due_now / next deferred task ti-oa-long-silence-checkin.",
        "turnSelfPacket": {
            "packetHash": "packet-temporal-1",
            "routeFamily": "awareness_self",
            "consultClass": "self_identity",
            "consultTarget": "both",
            "selectedCurrentSelfRuntime": {
                "entityId": "temporal_orchestration",
                "entityLabel": "Temporal Runtime and Orchestration",
                "referentClass": "self_runtime_introspection",
                "summary": "Temporal runtime and orchestration are controller-owned current self-runtime truth.",
                "factValueSummary": "Temporal runtime reached 127.0.0.1:9233 in namespace default. / Temporal worker is running for ME-ANNA mirror execution. / posture due_now / next deferred task ti-oa-long-silence-checkin.",
                "factItems": [
                    {"label": "Temporal runtime", "canonicalPromptIdentity": "Temporal runtime reached 127.0.0.1:9233 in namespace default."},
                    {"label": "Temporal worker", "canonicalPromptIdentity": "Temporal worker is running for ME-ANNA mirror execution."},
                    {"label": "due_now", "canonicalPromptIdentity": "posture due_now"},
                    {"label": "next deferred task", "canonicalPromptIdentity": "next deferred task ti-oa-long-silence-checkin"},
                ],
            },
            "typedActiveReferent": {
                "referentId": "temporal",
                "referentLabel": "Temporal Runtime and Orchestration",
                "referentKind": "organ",
                "originObjectId": "temporal",
            },
            "summary": "Turn packet sealed for Temporal Runtime and Orchestration.",
        },
        "authoritySeal": {
            "routeFamily": "awareness_self",
            "consultClass": "self_identity",
            "consultTarget": "both",
            "renderPermissionClass": "main_visible_current_truth",
            "summary": "Authority seal locked route awareness_self with self_identity->both.",
        },
        "ordinaryTurnAnswerBinding": {
            "answerBindingClass": "runtime_answer_binding",
            "answerBindingMode": "current_self_runtime",
            "boundCurrentFacts": [
                {
                    "factType": "self_runtime_fact",
                    "entityId": "temporal_orchestration",
                    "entityLabel": "Temporal Runtime and Orchestration",
                    "summary": "Temporal runtime and orchestration are controller-owned current self-runtime truth.",
                    "factValueSummary": "Temporal runtime reached 127.0.0.1:9233 in namespace default. / Temporal worker is running for ME-ANNA mirror execution. / posture due_now / next deferred task ti-oa-long-silence-checkin.",
                    "factItems": [
                        {"label": "Temporal runtime", "canonicalPromptIdentity": "Temporal runtime reached 127.0.0.1:9233 in namespace default."},
                        {"label": "Temporal worker", "canonicalPromptIdentity": "Temporal worker is running for ME-ANNA mirror execution."},
                        {"label": "due_now", "canonicalPromptIdentity": "posture due_now"},
                        {"label": "next deferred task", "canonicalPromptIdentity": "next deferred task ti-oa-long-silence-checkin"},
                    ],
                }
            ],
        },
    }


def proposal_turn_bundle(session_key: str, turn_id: str) -> dict:
    return {
        "turnId": turn_id,
        "sessionKey": session_key,
        "reason": "what do you mean by memory-compression-upgrade?",
        "ordinaryTurnConsultClass": "meaning_mission",
        "ordinaryTurnConsultTarget": "both",
        "selfTurnFacet": "proposal_continuation",
        "selfAnswerSurfaceClass": "current_proposal_object",
        "selfAnswerSurfaceId": "proposal-memory-compression-upgrade-e4cb32e77554",
        "selfAnswerSurfaceSummary": "Research bounded compression or retrieval improvements before any live memory-state change.",
        "selfTopicAnchor": {
            "topicId": "proposal-memory-compression-upgrade-e4cb32e77554",
            "topicClass": "proposal",
            "topicLabel": "memory compression upgrade",
            "facet": "proposal_continuation",
            "surfaceClass": "current_proposal_object",
            "sourceTurnId": turn_id,
            "truthRefs": ["brain/_state/lifecycle/active-self-workspace.json"],
            "summary": "Research bounded compression or retrieval improvements before any live memory-state change.",
        },
        "turnSelfPacket": {
            "packetHash": "packet-proposal-1",
            "routeFamily": "awareness_self",
            "consultClass": "meaning_mission",
            "consultTarget": "both",
            "typedActiveReferent": {
                "referentId": "proposal-memory-compression-upgrade-e4cb32e77554",
                "referentLabel": "memory compression upgrade",
                "referentKind": "proposal",
                "originObjectId": "proposal-memory-compression-upgrade-e4cb32e77554",
            },
        },
        "ordinaryTurnAnswerBinding": {
            "answerBindingClass": "runtime_answer_binding",
            "answerBindingMode": "current_proposal_object",
            "boundCurrentFacts": [
                {
                    "factType": "proposal_object",
                    "entityId": "proposal-memory-compression-upgrade-e4cb32e77554",
                    "entityLabel": "memory compression upgrade",
                    "summary": "Research bounded compression or retrieval improvements before any live memory-state change.",
                    "factValueSummary": "risk=medium / approval=research_only_requires_explicit_approval_for_live_memory_pipeline_change / proof=controller_proof",
                    "approvalBoundary": "research_only_requires_explicit_approval_for_live_memory_pipeline_change",
                    "proofNeeded": "controller_proof",
                }
            ],
        },
    }


def topology_turn_bundle(session_key: str, turn_id: str) -> dict:
    return {
        "turnId": turn_id,
        "sessionKey": session_key,
        "reason": "do you have the ability to dream?",
        "ordinaryTurnConsultClass": "meaning_reflection",
        "ordinaryTurnConsultTarget": "backvoice",
        "selfTurnFacet": "organ_role_map",
        "selfAnswerSurfaceClass": "current_self_topology",
        "selfAnswerSurfaceId": "dream_curiosity_idle",
        "selfAnswerSurfaceSummary": "Dream mode is a bounded reflective organ-role in the same ME-ANNA organism.",
        "selfTopicAnchor": {
            "topicId": "dream_curiosity_idle",
            "topicClass": "reflective_mode_organ",
            "topicLabel": "Dream Mode",
            "facet": "organ_role_map",
            "surfaceClass": "current_self_topology",
            "sourceTurnId": turn_id,
            "truthRefs": ["brain/config/me_anna_self_doctrine_registry.json"],
            "summary": "Dream mode is a bounded reflective organ-role in the same ME-ANNA organism.",
        },
        "turnSelfPacket": {
            "packetHash": "packet-topology-1",
            "routeFamily": "awareness_self",
            "consultClass": "meaning_reflection",
            "consultTarget": "backvoice",
            "typedActiveReferent": {
                "referentId": "dream_curiosity_idle",
                "referentLabel": "Dream Mode",
                "referentKind": "organ",
                "originObjectId": "dream_curiosity_idle",
            },
        },
        "ordinaryTurnAnswerBinding": {
            "answerBindingClass": "runtime_answer_binding",
            "answerBindingMode": "current_self_topology",
            "boundCurrentFacts": [
                {
                    "factType": "self_topology_fact",
                    "entityId": "dream_curiosity_idle",
                    "entityLabel": "Dream Mode",
                    "summary": "Dream mode is a bounded reflective organ-role in the same ME-ANNA organism.",
                    "factValueSummary": "Dream mode is a bounded reflective organ-role used for associative, exploratory cognition.",
                }
            ],
        },
    }


def self_update_boundary_bundle(session_key: str, turn_id: str) -> dict:
    boundary = "explicit_external_source_approval_required_before_non_local_world_sensing"
    return {
        "turnId": turn_id,
        "sessionKey": session_key,
        "reason": "what changed in you in detail?",
        "ordinaryTurnConsultClass": "self_update",
        "ordinaryTurnConsultTarget": "both",
        "selfTurnFacet": "self_update",
        "selfAnswerSurfaceClass": "current_self_update",
        "selfAnswerSurfaceId": "self_update_current",
        "selfAnswerSurfaceSummary": f"Current self-update says the approval boundary {boundary} is currently satisfied with no active violations.",
        "selfTopicAnchor": {
            "topicId": "self_update_current",
            "topicClass": "self_update",
            "topicLabel": "current self update",
            "facet": "self_update",
            "surfaceClass": "current_self_update",
            "sourceTurnId": turn_id,
            "truthRefs": ["brain/_state/lifecycle/self-update-acceptance-state.json"],
            "summary": f"Current self-update says the approval boundary {boundary} is currently satisfied with no active violations.",
        },
        "turnSelfPacket": {
            "packetHash": "packet-self-update-1",
            "routeFamily": "awareness_self",
            "consultClass": "self_update",
            "consultTarget": "both",
            "typedActiveReferent": {
                "referentId": "self_update_current",
                "referentLabel": "current self update",
                "referentClass": "self_update_awareness",
                "referentKind": "finding",
                "originObjectId": "self_update_current",
            },
        },
        "ordinaryTurnAnswerBinding": {
            "answerBindingClass": "runtime_answer_binding",
            "answerBindingMode": "current_self_update",
            "boundCurrentFacts": [
                {
                    "factType": "self_update_fact",
                    "entityId": "self_update_current",
                    "entityLabel": "current self update",
                    "summary": f"Current self-update says the approval boundary {boundary} is currently satisfied with no active violations.",
                    "factValueSummary": f"approval boundary {boundary} is satisfied / no active violations / current truth remains bound",
                    "factItems": [
                        {
                            "label": "approval boundary",
                            "canonicalPromptIdentity": boundary,
                            "summary": f"approval boundary {boundary} is satisfied",
                        }
                    ],
                }
            ],
        },
    }


def contested_proposal_runtime(session_key: str, stale_index: dict) -> dict:
    proposal = {
        "proposalId": "proposal-approved-external-source-expansion-cd93ae2960be",
        "proposalInstanceId": "proposal-approved-external-source-expansion-cd93ae2960be",
        "gapId": "approved-external-source-expansion",
        "proposalClass": "approved_external_source_expansion",
        "title": "approved external source expansion",
        "operatorVisibleSummary": "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
        "boundedIntent": "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
        "expectedBenefit": "Increase grounded awareness without uncontrolled sensing.",
        "approvalBoundary": "explicit_external_source_approval_required_before_non_local_world_sensing",
    }
    return core.ensure_runtime_defaults(
        {
            "boundTermDrilldownIndex": stale_index,
            "proposalContinuationResolution": {
                "available": True,
                "resolutionClass": "preserve_active_proposal",
                "matchedProposalId": proposal["proposalId"],
                "matchedProposalInstanceId": proposal["proposalInstanceId"],
                "targetLabel": proposal["title"],
                "targetSummary": proposal["operatorVisibleSummary"],
                "confidence": 0.92,
                "rationaleShort": "The active proposal should remain bound by id.",
            },
            "selfRoutingShadow": {"interpretationFamily": "self_proposal_continuation", "followupCarryAllowed": True},
            "foregroundFocusState": {
                "activeReferentId": proposal["proposalId"],
                "activeReferentLabel": proposal["title"],
                "activeReferentClass": "proposal_continuation",
                "activeReferentKind": "proposal",
                "activeReferentOriginObjectId": proposal["proposalId"],
                "linkedProposalIds": [proposal["proposalId"]],
                "summary": "Foreground focus remains on the active proposal.",
            },
            "activeSelfWorkspace": {"proposalFrontier": [proposal]},
            "proposalCompilerState": {"proposals": [proposal]},
            "selfTurnCarryContext": {
                "eligible": True,
                "carryFamily": "self_proposal_continuation",
                "selfAnswerSurfaceClass": "current_proposal_object",
                "selfTurnFacet": "proposal_continuation",
                "selfTopicAnchor": {
                    "topicId": proposal["proposalId"],
                    "topicClass": "proposal",
                    "topicLabel": proposal["title"],
                    "facet": "proposal_continuation",
                    "surfaceClass": "current_proposal_object",
                    "sourceTurnId": "turn-proposal-anchor",
                    "summary": proposal["operatorVisibleSummary"],
                },
            },
            "turnSelfPacket": {
                "turnId": "turn-proposal-contested",
                "packetHash": "packet-proposal-contested",
                "routeFamily": "awareness_self",
                "consultClass": "meaning_mission",
                "consultTarget": "both",
                "typedActiveReferent": {
                    "referentId": proposal["proposalId"],
                    "referentLabel": proposal["title"],
                    "referentClass": "proposal_continuation",
                    "referentKind": "proposal",
                    "source": "compiled_proposal_match",
                    "originObjectId": proposal["proposalId"],
                    "linkedProposalIds": [proposal["proposalId"]],
                },
            },
            "ordinaryTurnConsultClass": "meaning_mission",
            "ordinaryTurnConsultTarget": "both",
        }
    )


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="me-anna-bound-term-") as tmp:
        workspace = pathlib.Path(tmp)
        conn = core.connect_db(workspace)
        try:
            session_key = "agent:main:test-bound-term"
            temporal_bundle = temporal_turn_bundle(session_key, "turn-temporal-1")
            temporal_index = core.build_bound_term_drilldown_index_from_turn_state(
                temporal_bundle,
                session_key=session_key,
                turn_id="turn-temporal-1",
            )
            expect(bool(temporal_index.get("available")), "temporal runtime turn should produce a bound-term drilldown index", failures)
            expect(any(core.coerce_text(item.get("normalizedToken")) == "due now" for item in (temporal_index.get("terms") or [])), "bound-term drilldown index should include due_now", failures)
            write_bundle(workspace, conn, turn_id="turn-temporal-1", session_key=session_key, bundle={**temporal_bundle, "boundTermDrilldownIndex": temporal_index})

            restored = core.restore_previous_self_turn_surface_from_session(
                conn,
                workspace,
                {},
                session_key=session_key,
                current_turn_id="turn-followup-temporal",
            )
            restored["selfRoutingShadow"] = {"interpretationFamily": "self_runtime_introspection", "followupCarryAllowed": True}
            temporal_match = core.resolve_bound_term_drilldown_match(
                restored,
                "what do you mean by due_now?",
                session_key=session_key,
            )
            expect(bool(temporal_match.get("active")), "due_now drilldown should resolve inside the active temporal referent", failures)
            expect(core.coerce_text(temporal_match.get("sourceSelfAnswerSurfaceClass")) == "current_self_runtime", "due_now drilldown should stay on current_self_runtime", failures)
            expect(core.coerce_text(temporal_match.get("matchedToken")) == "due_now", "matched token should preserve due_now", failures)

            quoted_match = core.resolve_bound_term_drilldown_match(
                restored,
                'that "due_now"',
                session_key=session_key,
            )
            expect(bool(quoted_match.get("active")), 'quoted due_now drilldown should resolve inside the active temporal referent', failures)

            deferred_match = core.resolve_bound_term_drilldown_match(
                restored,
                "what about that next deferred task?",
                session_key=session_key,
            )
            expect(bool(deferred_match.get("active")), "next deferred task drilldown should resolve inside the active temporal referent", failures)

            runtime_for_override = core.ensure_runtime_defaults(
                {
                    **restored,
                    "selfRoutingShadow": {"interpretationFamily": "route_inherit"},
                    "ordinaryTurnConsultClass": "meaning_reflection",
                    "ordinaryTurnConsultTarget": "backvoice",
                    "turnSelfPacket": temporal_bundle["turnSelfPacket"],
                    "authoritySeal": temporal_bundle["authoritySeal"],
                    "ordinaryTurnAnswerBinding": temporal_bundle["ordinaryTurnAnswerBinding"],
                    "selfTurnFacet": temporal_bundle["selfTurnFacet"],
                    "selfTopicAnchor": temporal_bundle["selfTopicAnchor"],
                    "selfAnswerSurfaceClass": temporal_bundle["selfAnswerSurfaceClass"],
                    "selfAnswerSurfaceId": temporal_bundle["selfAnswerSurfaceId"],
                    "selfAnswerSurfaceSummary": temporal_bundle["selfAnswerSurfaceSummary"],
                }
            )
            override_runtime, override_route, override_shadow = core.apply_bound_term_drilldown_override(
                runtime_for_override,
                core.normalize_route_turn_result(
                    {
                        "status": "PASS",
                        "routeFrame": core.build_route_frame(
                            {
                                "primary_family": "world_runtime",
                                "requested_mode": "inspect",
                                "change_target": "none",
                                "confidence": 0.99,
                                "invocation_class": "declared_family",
                                "reasoning": "bound term drilldown selftest",
                                "suppressed_triggers": [],
                            }
                        ),
                        "turnMode": "interactive_execute",
                    }
                ),
                {"interpretationFamily": "route_inherit"},
                "what do you mean by due_now?",
                session_key=session_key,
            )
            expect(core.coerce_text(override_shadow.get("interpretationFamily")) == "self_bound_term_drilldown", "bound-term override should force self_bound_term_drilldown interpretation", failures)
            route_frame = override_route.get("routeFrame")
            expect(isinstance(route_frame, core.RouteFrame) and route_frame.primary_family == "awareness_self", "bound-term override should move route onto awareness_self", failures)

            override_runtime["ordinaryTurnConsultClass"] = "self_identity"
            override_runtime["ordinaryTurnConsultTarget"] = "both"
            facet_resolution = core.resolve_self_turn_facet_and_topic_anchor(
                override_runtime,
                consult_class_override="self_identity",
            )
            expect(core.coerce_text(facet_resolution.get("facet")) == "self_runtime", "due_now drilldown should keep self_runtime facet", failures)

            narrowed_binding = core.build_ordinary_turn_answer_binding(
                {"route": {"primaryEvidenceFamily": "current_runtime_snapshot", "questionPosture": "current_state"}, "currentRuntimeSnapshot": {}},
                runtime=override_runtime,
            )
            narrowed_facts = narrowed_binding.get("boundCurrentFacts") if isinstance(narrowed_binding.get("boundCurrentFacts"), list) else []
            expect(core.coerce_text(narrowed_binding.get("answerBindingMode")) == "current_self_runtime", "due_now drilldown should bind current_self_runtime", failures)
            expect(any("due_now" in core.coerce_text(item.get("summary")).lower() or "due now" in core.coerce_text(item.get("summary")).lower() for item in narrowed_facts if isinstance(item, dict)), "due_now drilldown should narrow bound fact wording to the matched term", failures)

            proposal_bundle = proposal_turn_bundle(session_key, "turn-proposal-1")
            proposal_index = core.build_bound_term_drilldown_index_from_turn_state(
                proposal_bundle,
                session_key=session_key,
                turn_id="turn-proposal-1",
            )
            proposal_runtime = core.ensure_runtime_defaults(
                {
                    "boundTermDrilldownIndex": proposal_index,
                    "turnSelfPacket": proposal_bundle["turnSelfPacket"],
                    "authoritySeal": {
                        "routeFamily": "awareness_self",
                        "consultClass": "meaning_mission",
                        "consultTarget": "both",
                        "renderPermissionClass": "main_visible_current_truth",
                    },
                    "ordinaryTurnAnswerBinding": proposal_bundle["ordinaryTurnAnswerBinding"],
                    "ordinaryTurnConsultClass": "meaning_mission",
                    "ordinaryTurnConsultTarget": "both",
                }
            )
            proposal_match = core.resolve_bound_term_drilldown_match(
                proposal_runtime,
                "what do you mean by research_only_requires_explicit_approval_for_live_memory_pipeline_change?",
                session_key=session_key,
            )
            expect(bool(proposal_match.get("active")), "proposal approval-boundary drilldown should stay on current_proposal_object", failures)
            expect(core.coerce_text(proposal_match.get("sourceSelfAnswerSurfaceClass")) == "current_proposal_object", "proposal term drilldown should stay on proposal surface", failures)
            proposal_runtime["boundTermDrilldownMatch"] = proposal_match
            proposal_facet_resolution = core.resolve_self_turn_facet_and_topic_anchor(
                proposal_runtime,
                consult_class_override="meaning_mission",
            )
            proposal_anchor = proposal_facet_resolution.get("topicAnchor") if isinstance(proposal_facet_resolution.get("topicAnchor"), dict) else {}
            expect(core.coerce_text(proposal_facet_resolution.get("facet")) == "proposal_continuation", "proposal approval-boundary drilldown should keep proposal_continuation facet", failures)
            expect(core.coerce_text(proposal_anchor.get("topicClass")) == "proposal_boundary", "proposal approval-boundary drilldown should upgrade to a proposal-boundary anchor", failures)
            expect(core.coerce_text(proposal_anchor.get("topicId")) == "research_only_requires_explicit_approval_for_live_memory_pipeline_change", "proposal approval-boundary drilldown should anchor to the approval-boundary identity", failures)

            topology_bundle = topology_turn_bundle(session_key, "turn-topology-1")
            topology_index = core.build_bound_term_drilldown_index_from_turn_state(
                topology_bundle,
                session_key=session_key,
                turn_id="turn-topology-1",
            )
            topology_runtime = core.ensure_runtime_defaults(
                {
                    "boundTermDrilldownIndex": topology_index,
                    "turnSelfPacket": topology_bundle["turnSelfPacket"],
                    "authoritySeal": {
                        "routeFamily": "awareness_self",
                        "consultClass": "meaning_reflection",
                        "consultTarget": "backvoice",
                        "renderPermissionClass": "main_visible_current_truth",
                    },
                    "ordinaryTurnAnswerBinding": topology_bundle["ordinaryTurnAnswerBinding"],
                    "ordinaryTurnConsultClass": "meaning_reflection",
                    "ordinaryTurnConsultTarget": "backvoice",
                    "selfTopicAnchor": topology_bundle["selfTopicAnchor"],
                    "selfTurnFacet": topology_bundle["selfTurnFacet"],
                    "selfAnswerSurfaceClass": topology_bundle["selfAnswerSurfaceClass"],
                    "selfAnswerSurfaceId": topology_bundle["selfAnswerSurfaceId"],
                }
            )
            dream_match = core.resolve_bound_term_drilldown_match(
                topology_runtime,
                "what do you mean by dream mode?",
                session_key=session_key,
            )
            expect(bool(dream_match.get("active")), "dream mode drilldown should stay on current_self_topology", failures)
            expect(core.coerce_text(dream_match.get("sourceSelfAnswerSurfaceClass")) == "current_self_topology", "dream mode drilldown should stay on topology surface", failures)

            self_update_bundle = self_update_boundary_bundle(session_key, "turn-self-update-1")
            self_update_index = core.build_bound_term_drilldown_index_from_turn_state(
                self_update_bundle,
                session_key=session_key,
                turn_id="turn-self-update-1",
            )
            self_update_runtime = core.ensure_runtime_defaults(
                {
                    "boundTermDrilldownIndex": self_update_index,
                    "selfRoutingShadow": {"interpretationFamily": "self_update_awareness", "followupCarryAllowed": True},
                    "turnSelfPacket": self_update_bundle["turnSelfPacket"],
                    "ordinaryTurnAnswerBinding": self_update_bundle["ordinaryTurnAnswerBinding"],
                    "ordinaryTurnConsultClass": "self_update",
                    "ordinaryTurnConsultTarget": "both",
                    "selfTopicAnchor": self_update_bundle["selfTopicAnchor"],
                    "selfTurnFacet": self_update_bundle["selfTurnFacet"],
                    "selfAnswerSurfaceClass": self_update_bundle["selfAnswerSurfaceClass"],
                    "selfAnswerSurfaceId": self_update_bundle["selfAnswerSurfaceId"],
                }
            )
            self_update_match = core.resolve_bound_term_drilldown_match(
                self_update_runtime,
                "what do you mean by explicit_external_source_approval_required_before_non_local_world_sensing?",
                session_key=session_key,
            )
            expect(bool(self_update_match.get("active")) or bool(self_update_match.get("needsClarification")), "self-update drilldown should stay inside the current self-update container even if the repeated phrase needs scoped clarification", failures)
            expect(core.coerce_text(self_update_match.get("sourceSelfAnswerSurfaceClass")) == "current_self_update", "self-update drilldown should stay on current_self_update", failures)
            expect(core.coerce_text((self_update_match.get("containerResolution") or {}).get("containerSurfaceClass")) == "current_self_update", "self-update container resolution should keep the current self-update surface", failures)

            contested_runtime = contested_proposal_runtime(session_key, self_update_index)
            original_bound_term_judge = core.run_bound_term_container_judge
            try:
                core.run_bound_term_container_judge = lambda _workspace, _parse_input: (
                    core.normalize_bound_term_container_resolution(
                        {
                            "available": True,
                            "resolutionClass": "preserve_active_owner",
                            "containerSurfaceClass": "current_proposal_object",
                            "containerSurfaceId": "proposal-approved-external-source-expansion-cd93ae2960be",
                            "containerFacet": "proposal_continuation",
                            "matchedTerm": "approval boundary explicit_external_source_approval_required_before_non_local_world_sensing",
                            "confidence": 0.95,
                            "rationaleShort": "The prompt explicitly targets the active proposal boundary, so the stale self-update echo must not steal the turn.",
                            "winningOwner": "active_owner",
                            "judgeUsed": True,
                            "fallbackUsed": False,
                        }
                    ),
                    "",
                    0,
                    False,
                )
                contested_match = core.resolve_bound_term_drilldown_match(
                    contested_runtime,
                    "on the currently active proposal proposal-approved-external-source-expansion-cd93ae2960be, what does the approval boundary explicit_external_source_approval_required_before_non_local_world_sensing mean?",
                    session_key=session_key,
                )
            finally:
                core.run_bound_term_container_judge = original_bound_term_judge
            expect(bool(contested_match.get("active")), "proposal-boundary drilldown should stay active after judged container preservation", failures)
            expect(core.coerce_text(contested_match.get("sourceSelfAnswerSurfaceClass")) == "current_proposal_object", "proposal-boundary drilldown should stay on current_proposal_object even when stale self-update text also contains the boundary phrase", failures)
            expect(core.coerce_text((contested_match.get("containerResolution") or {}).get("containerSurfaceClass")) == "current_proposal_object", "container resolution should record the proposal surface as the winner", failures)
            contested_runtime["boundTermDrilldownMatch"] = contested_match
            contested_facet_resolution = core.resolve_self_turn_facet_and_topic_anchor(
                contested_runtime,
                consult_class_override="meaning_mission",
            )
            contested_anchor = contested_facet_resolution.get("topicAnchor") if isinstance(contested_facet_resolution.get("topicAnchor"), dict) else {}
            expect(core.coerce_text(contested_facet_resolution.get("facet")) == "proposal_continuation", "judged proposal-boundary drilldown should keep proposal_continuation facet", failures)
            expect(core.coerce_text(contested_anchor.get("topicClass")) == "proposal_boundary", "judged proposal-boundary drilldown should keep a proposal-boundary anchor", failures)
            expect(core.coerce_text(contested_anchor.get("topicId")) == "explicit_external_source_approval_required_before_non_local_world_sensing", "judged proposal-boundary drilldown should preserve the approval-boundary identity", failures)

            fallback_runtime = contested_proposal_runtime(session_key, self_update_index)
            original_bound_term_judge = core.run_bound_term_container_judge
            try:
                core.run_bound_term_container_judge = lambda _workspace, _parse_input: ({}, "judge unavailable", 0, True)
                fallback_match = core.resolve_bound_term_drilldown_match(
                    fallback_runtime,
                    "on the currently active proposal proposal-approved-external-source-expansion-cd93ae2960be, what does the approval boundary explicit_external_source_approval_required_before_non_local_world_sensing mean?",
                    session_key=session_key,
                )
            finally:
                core.run_bound_term_container_judge = original_bound_term_judge
            expect(bool(fallback_match.get("active")), "judge-unavailable fallback should still preserve the stronger active proposal owner when deterministic proposal facts already contain the boundary phrase", failures)
            expect(core.coerce_text(fallback_match.get("sourceSelfAnswerSurfaceClass")) == "current_proposal_object", "judge-unavailable fallback should not jump to stale self-update surface", failures)
            expect(bool((fallback_match.get("containerResolution") or {}).get("fallbackUsed")), "judge-unavailable fallback should mark the container resolution as fallbackUsed", failures)

            explicit_shift_runtime = core.ensure_runtime_defaults(
                {
                    "boundTermDrilldownIndex": self_update_index,
                    "directTurnInterpretation": {
                        "interpretationClass": "history_archive",
                        "controllerTruthFamilyClass": "history_archive",
                        "selfAnswerSurfaceClass": "none",
                        "activeReferentId": "history_archive",
                        "activeReferentKind": "archive",
                        "clearWinner": True,
                        "needsClarification": False,
                        "safeAbstainReason": "",
                    },
                }
            )
            explicit_shift_match = core.resolve_bound_term_drilldown_match(
                explicit_shift_runtime,
                "what do you mean by explicit_external_source_approval_required_before_non_local_world_sensing?",
                session_key=session_key,
            )
            expect(not bool(explicit_shift_match.get("active")), "explicit non-self direct-turn winner should block bound-term activation", failures)
            expect(core.coerce_text((explicit_shift_match.get("containerResolution") or {}).get("resolutionClass")) == "no_bound_term_override", "explicit non-self direct-turn winner should return no_bound_term_override", failures)

            ambiguous_runtime = core.ensure_runtime_defaults(
                {
                    "boundTermDrilldownIndex": core.normalize_bound_term_drilldown_index(
                        {
                            "available": True,
                            "sessionKey": session_key,
                            "sourceTurnId": "turn-ambiguous-1",
                            "sourceConsultClass": "self_identity",
                            "sourceConsultTarget": "both",
                            "sourceSelfTurnFacet": "self_runtime",
                            "sourceSelfAnswerSurfaceClass": "current_self_runtime",
                            "sourceSelfAnswerSurfaceId": "temporal_orchestration",
                            "sourceReferentId": "temporal_orchestration",
                            "sourceReferentKind": "organ",
                            "terms": [
                                {
                                    "normalizedToken": "status",
                                    "originalToken": "status",
                                    "sourceFactType": "self_runtime_fact",
                                    "sourceEntityId": "temporal_orchestration",
                                    "sourceLabel": "Current posture",
                                    "sourceValuePreview": "posture due_now",
                                    "sourceItemIndex": 2,
                                },
                                {
                                    "normalizedToken": "status",
                                    "originalToken": "status",
                                    "sourceFactType": "self_runtime_fact",
                                    "sourceEntityId": "temporal_orchestration",
                                    "sourceLabel": "Worker status",
                                    "sourceValuePreview": "Temporal worker is running",
                                    "sourceItemIndex": 1,
                                },
                            ],
                        }
                    ),
                    "turnSelfPacket": {
                        "typedActiveReferent": {
                            "referentId": "temporal_orchestration",
                            "referentLabel": "Temporal Runtime and Orchestration",
                            "referentKind": "organ",
                        }
                    },
                    "selfAnswerSurfaceId": "temporal_orchestration",
                }
            )
            ambiguous_match = core.resolve_bound_term_drilldown_match(
                ambiguous_runtime,
                "what do you mean by status?",
                session_key=session_key,
            )
            expect(bool(ambiguous_match.get("needsClarification")), "duplicate bound term inside the active referent should request scoped clarification", failures)
            expect(bool(core.coerce_text(ambiguous_match.get("clarifyPrompt"))), "ambiguous bound term should produce a scoped clarification prompt", failures)

            no_match = core.resolve_bound_term_drilldown_match(
                topology_runtime,
                "what do you mean by metabolism spiral?",
                session_key=session_key,
            )
            expect(not bool(no_match.get("active")), "no-match bound term drilldown should not jump to another surface by guess", failures)
        finally:
            conn.close()

    if failures:
        raise SystemExit("FAIL bound_term_drilldown_selftest\n- " + "\n- ".join(failures))
    print("PASS bound_term_drilldown_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
