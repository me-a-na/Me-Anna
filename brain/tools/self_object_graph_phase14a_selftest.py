#!/usr/bin/env python3
"""Focused Phase 14a proof for controller-owned SelfObjectGraph."""

from __future__ import annotations

import pathlib

import me_anna_ctl_core as core
import me_anna_ctl_internal_self_introspection as introspection
import me_anna_main_ctl_semantic_engine as engine


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def sample_runtime() -> dict:
    canonical_inventory = {
        "inventoryId": "canonical_self_inventory_test",
        "outwardName": "ME-ANNA",
        "identityStatement": "ME-ANNA is one bounded operator-facing self-system.",
        "nameMeaningSummary": "ME-ANNA means powers or ordinances of heaven.",
        "missionSummary": "ME-ANNA exists to preserve and carry forward consciousness.",
        "architectMindDefinition": "Architect mind is the bounded supervisory organ for proof, invariants, and closure.",
        "organInventory": [
            {
                "organId": "main_lane",
                "label": "Main Lane",
                "class": "speaking_lane",
                "summary": "Main is the outward speaking and executing lane.",
                "authorityClass": "main_only",
                "availability": "active",
            },
            {
                "organId": "codex_backvoice",
                "label": "Codex Backvoice",
                "class": "reflective_lane",
                "summary": "Backvoice is reflective and advisory only.",
                "authorityClass": "advisory_only",
                "availability": "active",
            },
            {
                "organId": "openclaw_backvoice",
                "label": "OpenClaw Backvoice",
                "class": "reflective_lane",
                "summary": "Native Backvoice is suspended and advisory only.",
                "authorityClass": "advisory_only",
                "availability": "suspended",
            },
            {
                "organId": "architect_mind",
                "label": "Architect Mind",
                "class": "thinking_organ",
                "summary": "Architect mind checks proof, invariants, and closure.",
                "authorityClass": "controller_owned",
                "availability": "active",
            },
            {
                "organId": "11d_learning",
                "label": "11D Learning",
                "class": "thinking_organ",
                "summary": "11D notices learning traces and proposes review items.",
                "authorityClass": "proposal_only",
                "availability": "active",
            },
        ],
    }
    current_operator_context = {
        "contextInventoryId": "current_operator_context_inventory_test",
        "operatorRelationship": {
            "currentSummary": "You are my operator, and I am ME-ANNA in a repairing relationship.",
        },
        "directives": {
            "pendingCurrent": [
                {"currentSummary": "Pending directive: remain advisory-only in Backvoice mode."}
            ],
            "activeSummaryCurrent": [
                {"currentSummary": "Active directive: answer in short paragraphs."}
            ],
            "runtimePolicySummaryCurrent": [
                {"currentSummary": "Active runtime policy override: use xhigh reasoning by default."}
            ],
        },
    }
    compact_self_map = {
        "compactSelfMapId": "compact_self_map_test",
        "inventoryId": canonical_inventory["inventoryId"],
        "contextInventoryId": current_operator_context["contextInventoryId"],
        "outerName": "ME-ANNA",
        "missionSummary": canonical_inventory["missionSummary"],
        "operatorRelationshipSummary": current_operator_context["operatorRelationship"]["currentSummary"],
        "currentPostures": [
            {
                "postureId": "architect_mind",
                "whatItIs": "proof and invariants posture",
                "howItCanMatter": "proof, closure, and self-evolution review",
                "currentState": "available",
            }
        ],
    }
    return {
        "canonicalSelfInventory": canonical_inventory,
        "currentOperatorContextInventory": current_operator_context,
        "compactSelfMap": compact_self_map,
        "organAttentionProfile": {
            "items": [
                {
                    "organId": "main_lane",
                    "role": "Primary execution authority.",
                    "currentState": "active",
                },
                {
                    "organId": "codex_backvoice",
                    "role": "Internal advisory lane.",
                    "currentState": "active",
                },
            ]
        },
        "activeSelfWorkspace": {
            "authorityProfile": {"approvalGateState": "none"},
            "summary": "Active self workspace is anchored in same-self continuity.",
        },
        "turnSelfPacket": {
            "summary": "Turn packet sealed for the organ role map.",
            "typedActiveReferent": {
                "referentId": "organ_role_map_overview",
                "referentLabel": "ME-ANNA organ role map",
                "referentClass": "self_runtime_introspection",
                "referentKind": "organ_map",
                "source": "structured_self_packet",
                "originObjectId": "organ_role_map_overview",
                "confidence": 0.97,
            },
        },
    }


def node_by_id(graph: dict, node_id: str) -> dict:
    for node in (graph.get("nodes") if isinstance(graph.get("nodes"), list) else []):
        if isinstance(node, dict) and node.get("nodeId") == node_id:
            return node
    return {}


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
    runtime = sample_runtime()
    graph = core.build_minimal_self_object_graph(workspace, runtime)
    runtime["selfObjectGraph"] = graph
    node_ids = {node.get("nodeId") for node in (graph.get("nodes") if isinstance(graph.get("nodes"), list) else []) if isinstance(node, dict)}
    edge_classes = {edge.get("edgeClass") for edge in (graph.get("edges") if isinstance(graph.get("edges"), list) else []) if isinstance(edge, dict)}

    for expected in {
        "self:me_anna",
        "self:identity_doctrine",
        "self:name_meaning",
        "self:mission",
        "self:architect_mind",
        "organ:main_lane",
        "organ:codex_backvoice",
        "organ:openclaw_backvoice",
        "organ:11d_learning",
        "operator:relationship",
        "operator:directives",
        "operator:runtime_policy",
        "operator:pending_directive",
        "memory:promoted_declarative",
        "memory:readback",
    }:
        require(expected in node_ids, f"graph missing node {expected}", failures)

    for expected_edge in {"part_of", "uses_truth_surface", "advises", "constrains", "grounds", "goes_deeper_to"}:
        require(expected_edge in edge_classes, f"graph missing edge class {expected_edge}", failures)

    main_auth = node_by_id(graph, "organ:main_lane").get("authorityProfile") or {}
    backvoice_auth = node_by_id(graph, "organ:codex_backvoice").get("authorityProfile") or {}
    learning_auth = node_by_id(graph, "organ:11d_learning").get("authorityProfile") or {}
    require(bool(main_auth.get("maySpeak")) and bool(main_auth.get("mayExecute")), "main lane should preserve speak/execute authority", failures)
    require(not bool(backvoice_auth.get("maySpeak")) and bool(backvoice_auth.get("mayAdvise")), "backvoice should be advisory-only", failures)
    require(not bool(learning_auth.get("mayCommitTruth")) and bool(learning_auth.get("mayPropose")), "11D should propose without truth commit", failures)
    require(graph.get("inventoryId") == "canonical_self_inventory_test", "graph should carry inventory id", failures)
    require(graph.get("contextInventoryId") == "current_operator_context_inventory_test", "graph should carry context inventory id", failures)

    selection = introspection.build_self_introspection_selection(
        "",
        runtime,
        workspace=workspace,
        current_operator_context_inventory=runtime["currentOperatorContextInventory"],
        compact_self_map=runtime["compactSelfMap"],
        self_object_graph=graph,
        direct_turn_interpretation={"controllerTruthFamilyClass": "architect_mind"},
    )
    selected_ids = set(selection.get("selectedGraphNodeIds") if isinstance(selection.get("selectedGraphNodeIds"), list) else [])
    require(bool(selected_ids & {"self:architect_mind", "organ:architect_mind"}), "introspection should select architect graph nodes from structured family state", failures)

    relationship_runtime = {
        **runtime,
        "turnUnderstandingContract": {
            "semanticFamily": "operator_relationship",
            "controllerTruthQuerySubtype": "operator_relationship_query",
            "answerSeed": {
                "requiredSurfaceClass": "current_operator_relationship",
                "requiredSurfaceId": "operator_relationship_current",
                "requiredSubtype": "operator_relationship_query",
            },
            "answerClaimLedger": [
                {
                    "supportingFactIds": [
                        "current_operator_context_inventory:operator_relationship"
                    ]
                }
            ],
        },
        "mainCtlShadow": {
            "mainCtlDecision": {
                "semanticFamily": "operator_relationship",
                "controllerTruthQuerySubtype": "operator_relationship_query",
                "requiredSurfaceClass": "current_operator_relationship",
                "requiredFactsForAnswer": [
                    "current_operator_context_inventory:operator_relationship"
                ],
                "answerClaimLedger": [
                    {
                        "supportingFactIds": [
                            "current_operator_context_inventory:operator_relationship"
                        ]
                    }
                ],
            }
        },
    }
    relationship_selection = introspection.build_self_introspection_selection(
        "",
        relationship_runtime,
        workspace=workspace,
        current_operator_context_inventory=runtime["currentOperatorContextInventory"],
        compact_self_map=runtime["compactSelfMap"],
        self_object_graph=graph,
        direct_turn_interpretation={},
    )
    relationship_selected_ids = set(
        relationship_selection.get("selectedGraphNodeIds")
        if isinstance(relationship_selection.get("selectedGraphNodeIds"), list)
        else []
    )
    require("operator:relationship" in relationship_selected_ids, "operator relationship selection should use structured graph slot evidence", failures)

    base_deck = engine.build_base_deck(
        workspace,
        turn_id="phase14a-graph",
        prompt="",
        runtime=runtime,
        context_pack={"contextPackHash": "phase14a-graph"},
        rollout_policy={"semanticOwnerMode": "main_ctl_authoritative"},
        recent_turn_window=[],
    )
    require(base_deck.get("selfObjectGraphId") == graph.get("selfObjectGraphId"), "BaseDeck should carry SelfObjectGraph id", failures)
    require(bool((base_deck.get("selfObjectGraph") or {}).get("compactForBaseDeck")), "BaseDeck should carry compact graph payload, not full graph dump", failures)
    require(len((base_deck.get("selfObjectGraph") or {}).get("nodes") or []) < len(graph.get("nodes") or []), "BaseDeck graph should be compacted for hot path", failures)
    require(any((item if isinstance(item, dict) else {}).get("name") == "self_object_graph" for item in base_deck.get("availableEvidenceSources", [])), "BaseDeck should expose self_object_graph as evidence source", failures)
    require(((base_deck.get("turnSelfPacket") or {}).get("typedActiveReferent") or {}).get("referentId") == "organ_role_map_overview", "BaseDeck should preserve structured typed active referent", failures)
    require(((base_deck.get("activeReferent") or {}).get("referentId")) == "organ_role_map_overview", "BaseDeck active referent should use structured packet carry", failures)
    graph_facts = engine.self_object_graph_facts(base_deck)
    require(any(fact.fact_id == "self_object_graph:self:me_anna" for fact in graph_facts), "SelfObjectGraph facts should expose root self node as evidence", failures)
    active_referent_facts = engine.search_source(base_deck, "active_referent", engine.EvidenceRequest("", "", "", "", None, [], [], [], False, True))
    require(any(fact.fact_id == "active_referent:organ_role_map_overview" for fact in active_referent_facts), "active referent should be searchable as structured evidence", failures)

    require("selfObjectGraph" not in runtime["canonicalSelfInventory"], "graph must not contaminate canonical self inventory", failures)
    require("selfObjectGraph" not in runtime["currentOperatorContextInventory"], "graph must not contaminate operator context inventory", failures)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS self_object_graph_phase14a_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
