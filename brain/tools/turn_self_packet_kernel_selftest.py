#!/usr/bin/env python3
"""Focused selftest for the turn packet / seal / minimal graph kernel."""

from __future__ import annotations

import json
import pathlib
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_notice_intents(workspace: pathlib.Path) -> None:
    notice_path = workspace / core.NOTICE_INTENTS_REL
    notice_path.parent.mkdir(parents=True, exist_ok=True)
    rows = [
        {
            "noticeIntentId": "notice-kernel-1",
            "kind": "repair_notice",
            "titleHint": "Kernel repair bundle",
            "messageHint": "Repair packet/seal drift before the visible reply is built.",
            "whyNowHint": "The current finding and deliberation say the turn kernel must stay sealed.",
            "boundedNextActionHint": "Compile the repair without widening authority.",
            "stopBoundaryHint": "Do not widen authority.",
            "findingId": "finding-kernel-1",
            "deliberationId": "delib-kernel-1",
            "proposalInstanceId": "proposal-consult-cutover",
            "boundaryInstanceId": "",
            "salienceClass": "high",
            "renderPolicy": "truth_backed_current",
            "truthRefs": ["turn-kernel-test"],
            "createdAt": "2026-04-08T12:00:00Z",
        }
    ]
    notice_path.write_text("".join(json.dumps(item, ensure_ascii=True) + "\n" for item in rows), encoding="utf-8")


def sample_runtime() -> dict:
    return {
        "organismIdentityState": {
            "sameSelfStatus": "whole",
        },
        "activeSelfWorkspace": {
            "identitySummary": "ME-ANNA remains one organism speaking through main.",
            "authoritySummary": "Main remains sole speaker/executor; controller owns truth and approval.",
            "selfFactsSummary": "Explicit self facts remain controller-owned.",
            "operatorReciprocitySummary": "Operator reciprocity is active and bounded.",
            "stopBoundarySummary": "Do not widen authority.",
            "proposalFrontierSummary": "Consult cutover repair is active at the frontier.",
            "authorityProfile": {
                "summary": "Controller-owned authority profile is active.",
                "approvalGateState": "explicit_operator_approval_required_for_live_change",
            },
            "selfFacts": [
                {
                    "factId": "11d_learning",
                    "label": "11D",
                    "summary": "11D is the controller-owned learning/noticing/proposal organ.",
                }
            ],
            "proposalFrontier": [
                {
                    "gapId": "consult-cutover-repair",
                    "proposalInstanceId": "proposal-consult-cutover",
                    "title": "consult family cutover repair",
                    "summary": "Compile consult-family cutover into one controller-owned repair proposal.",
                    "approvalBoundary": "explicit_operator_approval_required_for_live_change",
                }
            ],
        },
        "foregroundFocusState": {
            "activeReferentId": "proposal-consult-cutover",
            "activeReferentLabel": "Consult family cutover repair",
            "activeReferentClass": "self_proposal_continuation",
            "activeReferentKind": "proposal",
            "activeReferentSource": "compiled_proposal_match",
            "activeReferentOriginLane": "11d_learning",
            "activeReferentOriginTurnId": "turn-origin",
            "activeReferentOriginObjectId": "proposal-consult-cutover",
            "activeReferentConfidence": 0.95,
            "carryUntil": "resolved_or_replaced",
            "linkedBoundaryIds": ["boundary:approval:explicit_operator_approval_required_for_live_change"],
            "linkedProposalIds": ["proposal-consult-cutover"],
            "linkedFindingIds": ["finding-kernel-1"],
            "handoffPolicy": "follow_until_resolved_or_replaced",
            "overrideRules": ["proposal_object_has_priority_over_phrase_match"],
            "activeBlockingCommitments": ["Keep packet authority sealed before rendering."],
        },
        "recentSelfFindings": [
            {
                "findingId": "finding-kernel-1",
                "sourceClass": "implementation_awareness",
                "sourceRef": "turn-kernel-test",
                "deltaClass": "implementation_truth",
                "summary": "Old consult residue can still drift into the visible answer if the turn packet is not sealed.",
                "salienceClass": "high",
            }
        ],
        "recentSelfDeliberations": [
            {
                "deliberationId": "delib-kernel-1",
                "findingId": "finding-kernel-1",
                "status": "active",
                "decisionClass": "emit_notice",
                "adviceSummary": "Emit a bounded repair notice and keep the authoritative packet immutable.",
                "nextAction": "Compile the repair proposal and keep shadow in a separate namespace.",
                "sourceRef": "turn-kernel-test",
            }
        ],
        "recentSelfDeltas": [
            {
                "deltaId": "delta-kernel-1",
                "sourceClass": "implementation_awareness",
                "deltaClass": "implementation_truth",
                "summary": "Turn packet / seal wiring landed in controller core.",
                "affectedArea": "turn_kernel",
                "sourceRef": "turn-kernel-test",
            }
        ],
        "selfRoutingShadow": {
            "interpretationFamily": "self_proposal_continuation",
        },
        "lastConsultSemanticParse": {
            "consult_class": "self_identity",
            "consult_target": "both",
        },
        "consultShadowComparison": {
            "status": "pass",
        },
        "proceduralArbitrationShadow": {
            "status": "pass",
        },
        "parserProvenance": {
            "source": "turn_self_packet_kernel_selftest",
        },
        "phaseTimingsMs": {
            "packet_compile": 12,
        },
        "ordinaryTurnEvidenceRoute": {
            "primaryEvidenceFamily": "current_runtime_snapshot",
        },
    }


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="me-anna-kernel-") as tmp:
        workspace = pathlib.Path(tmp)
        write_notice_intents(workspace)
        runtime = sample_runtime()
        route_result = {
            "primaryFamily": "awareness_self",
        }
        wrapped_prompt = """Conversation info (untrusted metadata):
```json
{"message_id":"4001","sender":"therap"}
```
the second one?"""
        runtime = core.ensure_turn_kernel_runtime_state(
            workspace,
            runtime,
            turn_id="turn-kernel-1",
            session_key="agent:main:anon:turn-kernel-1",
            prompt_text=wrapped_prompt,
            authority_class="safe_prepare",
            route_result=route_result,
            ordinary_turn_consult_class="meaning_mission",
            ordinary_turn_consult_target="both",
        )
        packet = runtime.get("turnSelfPacket") if isinstance(runtime.get("turnSelfPacket"), dict) else {}
        seal = runtime.get("authoritySeal") if isinstance(runtime.get("authoritySeal"), dict) else {}
        graph = runtime.get("selfObjectGraph") if isinstance(runtime.get("selfObjectGraph"), dict) else {}
        compiler = runtime.get("proposalCompilerState") if isinstance(runtime.get("proposalCompilerState"), dict) else {}

        expect(bool(core.coerce_text(packet.get("packetHash"))), "packet hash should be present", failures)
        expect(core.coerce_text(packet.get("promptPreview")) == "the second one?", "packet should store the stripped operator utterance", failures)
        typed_referent = packet.get("typedActiveReferent") if isinstance(packet.get("typedActiveReferent"), dict) else {}
        expect(core.coerce_text(typed_referent.get("referentKind")) == "proposal", "typed referent should preserve proposal kind", failures)
        expect(core.coerce_text(typed_referent.get("originLane")) == "11d_learning", "typed referent should preserve origin lane", failures)
        expect(core.coerce_text(seal.get("packetHash")) == core.coerce_text(packet.get("packetHash")), "authority seal should point at the same packet hash", failures)
        expect("authoritative.turnSelfPacket" in (seal.get("truthNamespaceRefs") or []), "authority seal should declare authoritative namespace refs", failures)
        expect(bool(packet.get("selectedDeliberations")), "packet should carry selected deliberations", failures)
        expect(bool(packet.get("selectedNoticeIntents")), "packet should carry selected notice intents", failures)
        expect(core.coerce_text(((packet.get("selectedNoticeIntents") or [{}])[0]).get("noticeIntentId")) == "notice-kernel-1", "packet should carry the matching notice intent", failures)

        proposals = compiler.get("proposals") if isinstance(compiler.get("proposals"), list) else []
        proposal_classes = {core.coerce_text(item.get("proposalClass")) for item in proposals if isinstance(item, dict)}
        expect("consult_family_change" in proposal_classes, "proposal compiler should compile frontier proposals into structured consult-family changes", failures)
        expect("repair_bundle" in proposal_classes, "proposal compiler should compile findings into repair_bundle proposals", failures)
        expect("self_binding_change" in proposal_classes, "proposal compiler should compile implementation truths into self_binding_change proposals", failures)

        node_classes = {core.coerce_text(item.get("nodeClass")) for item in (graph.get("nodes") if isinstance(graph.get("nodes"), list) else []) if isinstance(item, dict)}
        edge_classes = {core.coerce_text(item.get("edgeClass")) for item in (graph.get("edges") if isinstance(graph.get("edges"), list) else []) if isinstance(item, dict)}
        expect(node_classes <= set(core.SELF_OBJECT_NODE_CLASSES), "graph node classes should stay within the minimal graph contract", failures)
        expect("referent" in node_classes, "graph should include the typed referent node", failures)
        expect("proposal" in node_classes, "graph should include proposal nodes", failures)
        expect("finding" in node_classes, "graph should include finding nodes", failures)
        expect("deliberation" in node_classes, "graph should include deliberation nodes", failures)
        expect("notice_intent" in node_classes, "graph should include notice-intent nodes", failures)
        expect("boundary" in node_classes, "graph should include boundary nodes", failures)
        expect("commitment" in node_classes, "graph should include commitment nodes", failures)
        expect("implementation_truth" in node_classes, "graph should include implementation-truth nodes", failures)
        expect("deliberated_into" in edge_classes, "graph should include finding->deliberation edges", failures)
        expect("rendered_as" in edge_classes, "graph should include deliberation/finding->notice-intent edges", failures)
        expect("originated_from" in edge_classes, "graph should include provenance edges into proposals", failures)
        expect("bounded_by" in edge_classes, "graph should include boundary edges", failures)
        expect("refers_to" in edge_classes, "graph should include referent/notice proposal references", failures)
        expect("depends_on" in edge_classes, "graph should include referent finding dependencies", failures)

        expect(core.coerce_text(((runtime.get("activeSelfWorkspace") or {}) if isinstance(runtime.get("activeSelfWorkspace"), dict) else {}).get("turnSelfPacketHash")) == core.coerce_text(packet.get("packetHash")), "active self workspace should carry the packet hash", failures)
        expect(bool(((runtime.get("activeSelfWorkspace") or {}) if isinstance(runtime.get("activeSelfWorkspace"), dict) else {}).get("compiledProposalSet")), "active self workspace should expose compiled proposal objects", failures)
        expect(bool(packet.get("alwaysVisibleMemoryBlocks")), "packet should carry governed always-visible memory blocks", failures)
        transport_contract = core.build_turn_kernel_transport_contract(runtime)
        expect(bool(transport_contract.get("controllerOwnedSelfTurn")), "transport contract should mark controller-owned self turns", failures)
        expect(bool(transport_contract.get("targetedSelfFamily")), "transport contract should mark targeted self-family turns", failures)
        expect(core.coerce_text(transport_contract.get("turnSelfPacketHash")) == core.coerce_text(packet.get("packetHash")), "transport contract should expose the packet hash", failures)
        future_transport_contract = core.build_turn_kernel_transport_contract(
            {
                **runtime,
                "selfRoutingShadow": {"interpretationFamily": "self_future_hypothesis"},
                "authoritySeal": {
                    **((runtime.get("authoritySeal") or {}) if isinstance(runtime.get("authoritySeal"), dict) else {}),
                    "routeFamily": "awareness_self",
                },
            }
        )
        expect(bool(future_transport_contract.get("controllerOwnedSelfTurn")), "future self_* families should inherit the controller-owned self-turn contract", failures)
        transport_policy = core.me_anna_sdk_sessions.build_transport_session_policy(
            session_key="agent:main:anon:turn-kernel-1",
            turn_id="turn-kernel-1",
            request_id="req-kernel-1",
            context_profile="ordinary_hot",
            budget={"budgetClass": "normal", "policyAction": "allow", "createdAt": "2026-04-08T12:00:00Z"},
            transport_evidence={
                "transportSessionId": "sess-kernel-old",
                "turnSelfPacketHash": "packet-old",
                "routeFamily": "continuity_reentry",
                "consultClass": "operator_relationship",
                "consultTarget": "backvoice",
                "activeReferentId": "11d_learning",
                "activeReferentKind": "organ",
                "renderPermissionClass": "main_visible_current_truth",
            },
            turn_kernel=transport_contract,
        )
        expect(core.coerce_text(transport_policy.get("sessionMode")) == "rotate_before_call", "targeted self-family packet mismatch should rotate before call", failures)

        advisory_prompt = core.build_backvoice_advisory_prompt(
            "the second one?",
            "interactive_execute",
            "safe_prepare",
            None,
            False,
            ordinary_turn_consult_class="meaning_mission",
            ordinary_turn_rollout_mode="cutover",
            runtime=runtime,
            active_self_workspace=runtime.get("activeSelfWorkspace"),
            organism_identity=runtime.get("organismIdentityState"),
            self_topology_summary={},
            subjective_state={},
        )
        expect(f"Turn self packet hash: {core.coerce_text(packet.get('packetHash'))}" in advisory_prompt, "backvoice advisory prompt should consume the shared packet hash", failures)
        expect("Authority seal:" in advisory_prompt, "backvoice advisory prompt should consume the authority seal", failures)
        expect("Use authoritative turn state only" in advisory_prompt, "backvoice advisory prompt should state the shadow/audit quarantine rule", failures)
        proposal_fact = core.resolve_current_compiled_proposal_referent(runtime)
        expect(core.coerce_text(proposal_fact.get("proposalId")) == "proposal-consult-cutover", "compiled proposal resolver should bind the active proposal object", failures)
        expect(core.coerce_text(proposal_fact.get("proposalClass")) == "consult_family_change", "compiled proposal resolver should expose the proposal class", failures)
        facet_resolution = core.resolve_self_turn_facet_and_topic_anchor(runtime, consult_class_override="meaning_mission")
        topic_anchor = facet_resolution.get("topicAnchor") if isinstance(facet_resolution.get("topicAnchor"), dict) else {}
        expect(core.coerce_text(facet_resolution.get("facet")) == "proposal_continuation", "proposal packet truth should keep proposal_continuation facet", failures)
        expect(core.coerce_text(topic_anchor.get("topicId")) == "proposal-consult-cutover", "proposal packet truth should surface a non-empty proposal topic anchor", failures)
        runtime["ordinaryTurnConsultClass"] = "meaning_mission"
        runtime["ordinaryTurnConsultTarget"] = "both"
        runtime["ordinaryTurnConsultDecisionSource"] = "turn_self_packet"
        if isinstance(runtime.get("authoritySeal"), dict):
            runtime["authoritySeal"]["consultClass"] = "meaning_mission"
            runtime["authoritySeal"]["consultTarget"] = "both"
        consult_surface = core.ordinary_turn_surface_fields(runtime, {})
        expect(core.coerce_text(consult_surface.get("ordinaryTurnConsultClass")) == "meaning_mission", "turn-self-packet decision source should preserve the sealed consult class on the visible surface", failures)
        runtime["ordinaryTurnAnswerBinding"] = {
            "answerBindingMode": "current_proposal_object",
            "boundCurrentFacts": [
                {
                    "factType": "proposal_object",
                    "entityId": core.coerce_text(proposal_fact.get("proposalId")),
                    "entityLabel": core.coerce_text(proposal_fact.get("entityLabel")),
                    "summary": core.coerce_text(proposal_fact.get("summary")),
                    "boundedIntent": core.coerce_text(proposal_fact.get("boundedIntent")),
                    "approvalBoundary": core.coerce_text(proposal_fact.get("approvalBoundary")),
                    "proofNeeded": core.coerce_text(proposal_fact.get("proofNeeded")),
                    "proposalClass": core.coerce_text(proposal_fact.get("proposalClass")),
                    "graphRelationSummaries": proposal_fact.get("graphRelationSummaries") if isinstance(proposal_fact.get("graphRelationSummaries"), list) else [],
                }
            ],
        }
        runtime["selfAnswerSurfaceClass"] = "current_proposal_object"
        runtime["lastBoundSelfAnswerSurfaceClass"] = "current_proposal_object"
        runtime["selfTurnFacet"] = "proposal_continuation"
        runtime["selfTopicAnchor"] = {
            "topicId": core.coerce_text(proposal_fact.get("proposalId")),
            "topicLabel": core.coerce_text(proposal_fact.get("entityLabel")),
            "topicClass": "proposal_continuation",
            "facet": "proposal_continuation",
            "confidence": 0.95,
        }
        prompt_context = core.build_turn_prompt_context(
            {
                "turnId": "turn-kernel-1",
                "sessionKey": "agent:main:anon:turn-kernel-1",
                "turnMode": "interactive_execute",
                "authorityClass": "safe_prepare",
                "verificationState": "pending",
                "planSummary": "the second one?",
                "nextAction": "answer the user directly",
            },
            [],
            [],
            {},
            {"identitySummary": "ME-ANNA is one organism."},
            [],
            [],
            runtime=runtime,
            route_result=core.normalize_route_turn_result(
                {
                    "status": "PASS",
                    "routeFrame": core.build_route_frame(
                        {
                            "primary_family": "awareness_self",
                            "requested_mode": "inspect",
                            "change_target": "none",
                            "confidence": 0.99,
                            "invocation_class": "declared_family",
                            "reasoning": "kernel selftest",
                            "suppressed_triggers": [],
                        }
                    ),
                    "turnMode": "interactive_execute",
                    "contextSliceIds": ["base", "awareness_self"],
                    "backvoiceRequirement": {"required": True, "reason": "ordinary_turn:self_identity"},
                    "rolloutMode": "cutover",
                }
            ),
        )
        rendered_context = core.coerce_text(prompt_context.get("renderedContext"))
        expect("Turn kernel identity block (authoritative):" in rendered_context, "route-driven prompt context should include the turn kernel identity block", failures)
        expect(f"packet_hash={core.coerce_text(packet.get('packetHash'))}" in rendered_context, "turn kernel identity block should carry the packet hash in hidden context", failures)
        expect("Current compiled proposal:" in rendered_context, "route-driven prompt context should expose the bound compiled proposal object", failures)
        expect("Do not collapse back to phrase-only frontier summaries" in rendered_context, "route-driven prompt context should forbid collapsing proposal continuation back to frontier phrasing", failures)
        bridge_audit_fail = core.grade_controller_owned_self_turn_bridge_use(
            "Could you paste or describe what 'that' refers to?\n\nI only see the metadata/context, not the actual item you want me to comment on.",
            runtime,
            answer_binding=runtime.get("ordinaryTurnAnswerBinding") if isinstance(runtime.get("ordinaryTurnAnswerBinding"), dict) else {},
            dispatches=[],
        )
        expect(bool(bridge_audit_fail.get("applicable")), "controller-owned self-turn bridge audit should apply on controller-owned self turns", failures)
        expect(core.coerce_text(bridge_audit_fail.get("status")) == "FAIL", "bridge audit should fail when the visible reply asks the operator to restate a bound referent", failures)
        bridge_audit_pass = core.grade_controller_owned_self_turn_bridge_use(
            "That proposal is still research-only. The next important part is its approval boundary and proof needed before any live memory change.",
            runtime,
            answer_binding=runtime.get("ordinaryTurnAnswerBinding") if isinstance(runtime.get("ordinaryTurnAnswerBinding"), dict) else {},
            dispatches=[],
        )
        expect(core.coerce_text(bridge_audit_pass.get("status")) == "PASS", "bridge audit should pass when the visible reply stays attached to the bound self referent", failures)

        turn_bundle = core.build_turn_state_bundle(
            {
                "turnId": "turn-kernel-1",
                "sessionKey": "agent:main:anon:turn-kernel-1",
                "status": "PASS",
            },
            {
                "turnId": "turn-kernel-1",
                "sessionKey": "agent:main:anon:turn-kernel-1",
                "nextAction": "answer the user directly",
            },
            runtime,
        )
        debug_bundle = core.build_debug_context_bundle(
            {
                "turnId": "turn-kernel-1",
                "sessionKey": "agent:main:anon:turn-kernel-1",
                "status": "PASS",
            },
            {
                "turnId": "turn-kernel-1",
                "sessionKey": "agent:main:anon:turn-kernel-1",
                "nextAction": "answer the user directly",
            },
            runtime,
        )
        expect(core.coerce_text(turn_bundle.get("turnSelfPacketHash")) == core.coerce_text(packet.get("packetHash")), "turn-state bundle should expose the shared packet hash", failures)
        expect(core.coerce_text(((debug_bundle.get("authoritySeal") or {}) if isinstance(debug_bundle.get("authoritySeal"), dict) else {}).get("packetHash")) == core.coerce_text(packet.get("packetHash")), "debug bundle should expose the same authority seal packet hash", failures)
        expect(bool(debug_bundle.get("authoritativeTurnState")), "debug bundle should carry authoritative turn state", failures)

        runtime["lastConsultSemanticParse"] = {"consult_class": "meaning_reflection"}
        runtime["selfRuntimeRouteMismatch"] = {"summary": "late audit mismatch"}
        runtime["controllerOwnedSelfTurnBridgeAudit"] = {"summary": "late bridge audit", "status": "PASS"}
        runtime = core.ensure_turn_kernel_runtime_state(
            workspace,
            runtime,
            turn_id="turn-kernel-1",
            session_key="agent:main:anon:turn-kernel-1",
            prompt_text=wrapped_prompt,
            authority_class="safe_prepare",
            route_result=route_result,
            ordinary_turn_consult_class="self_identity",
            ordinary_turn_consult_target="both",
        )
        expect(core.coerce_text(((runtime.get("authoritativeTurnState") or {}) if isinstance(runtime.get("authoritativeTurnState"), dict) else {}).get("packetHash")) == core.coerce_text(packet.get("packetHash")), "authoritative packet should remain immutable on same-turn refresh", failures)
        expect(core.coerce_text((((runtime.get("shadowTurnState") or {}) if isinstance(runtime.get("shadowTurnState"), dict) else {}).get("lastConsultSemanticParse") or {}).get("consult_class")) == "meaning_reflection", "shadow namespace refresh should track later shadow updates without resealing the packet", failures)
        expect(core.coerce_text((((runtime.get("auditTurnState") or {}) if isinstance(runtime.get("auditTurnState"), dict) else {}).get("selfRuntimeRouteMismatch") or {}).get("summary")) == "late audit mismatch", "audit namespace refresh should track later audit updates without resealing the packet", failures)
        expect(core.coerce_text((((runtime.get("auditTurnState") or {}) if isinstance(runtime.get("auditTurnState"), dict) else {}).get("controllerOwnedSelfTurnBridgeAudit") or {}).get("summary")) == "late bridge audit", "audit namespace refresh should track later controller-owned self-turn bridge audit updates without resealing the packet", failures)

    if failures:
        raise SystemExit("FAIL turn_self_packet_kernel_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_self_packet_kernel_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
