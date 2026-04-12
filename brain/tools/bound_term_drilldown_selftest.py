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
