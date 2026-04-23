#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl_internal_self_introspection as introspection


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="ctl-self-introspection-") as tmp:
        workspace = pathlib.Path(tmp)
        runtime = {
            "canonicalSelfInventory": {
                "inventoryId": "canonical_self_inventory_test",
                "outwardName": "ME-ANNA",
                "canonicalSelfHandle": "a-na",
                "missionSummary": "Preserve and carry forward consciousness.",
                "architectMindDefinition": "Architect mind is the proof and invariants organ.",
                "organInventory": [
                    {"organId": "main_lane", "name": "Main Lane", "summary": "Main is the speaking and executing lane.", "availability": "active"},
                    {"organId": "architect_mind", "name": "Architect Mind", "summary": "Architect mind constrains proof and closure.", "availability": "active"},
                    {"organId": "self_model", "name": "Self Model", "summary": "Self model tracks self-state.", "availability": "active"},
                ],
            },
            "currentOperatorContextInventory": {
                "contextInventoryId": "current_operator_context_inventory_test",
                "operatorRelationship": {"currentSummary": "We are in a stable operator relationship grounded by reciprocity."},
                "directives": {
                    "pendingCurrent": [{"currentSummary": "Wait for explicit confirmation before sending contact outside the thread.", "sourceSpeakerRole": "operator"}],
                    "activeSummaryCurrent": [],
                    "runtimePolicySummaryCurrent": [],
                },
            },
            "operatorRelationshipState": {
                "posture": "stable",
                "reciprocityConstitution": {"tacticalPolicy": "wsls_local_repair_only"},
            },
            "activeSelfWorkspace": {
                "activeFrontierSummary": "Finish controller-first convergence.",
            },
            "directTurnInterpretation": {
                "controllerTruthFamilyClass": "operator_relationship",
                "interpretationClass": "operator_relationship",
                "wantsDepth": False,
            },
        }
        compact_map = introspection.build_compact_self_map(runtime, workspace=workspace)
        expect(bool(compact_map.get("compactSelfMapId")), "compact self map should expose compactSelfMapId", failures)
        expect(str(compact_map.get("outerName") or "") == "ME-ANNA", "compact self map should preserve outward name", failures)
        expect(any((item if isinstance(item, dict) else {}).get("tagId") == "architect_mind" for item in (compact_map.get("selfTags") if isinstance(compact_map.get("selfTags"), list) else [])), "compact self map should include architect mind tag", failures)
        expect(any((item if isinstance(item, dict) else {}).get("postureId") == "tit_for_tat" for item in (compact_map.get("currentPostures") if isinstance(compact_map.get("currentPostures"), list) else [])), "compact self map should include tit-for-tat posture", failures)

        relationship_selection = introspection.build_self_introspection_selection(
            "what is our relationship?",
            runtime,
            workspace=workspace,
            current_operator_context_inventory=runtime["currentOperatorContextInventory"],
            compact_self_map=compact_map,
        )
        expect("operator_relationship" in (relationship_selection.get("primaryDomains") if isinstance(relationship_selection.get("primaryDomains"), list) else []), "relationship prompt should select operator_relationship as a primary domain", failures)
        expect("current_operator_context_inventory" in (relationship_selection.get("requiredTruthSurfaces") if isinstance(relationship_selection.get("requiredTruthSurfaces"), list) else []), "relationship prompt should require operator context inventory", failures)
        expect("tit_for_tat" in (relationship_selection.get("relevantPostures") if isinstance(relationship_selection.get("relevantPostures"), list) else []), "relationship prompt should activate tit-for-tat posture", failures)
        expect(str(relationship_selection.get("depthLevel") or "") == "surface_truth", "plain relationship prompt should stay surface_truth depth", failures)

        inferred_relationship_selection = introspection.build_self_introspection_selection(
            "what is our relationship and what part of you does this touch?",
            {**runtime, "directTurnInterpretation": {}},
            workspace=workspace,
            current_operator_context_inventory=runtime["currentOperatorContextInventory"],
            compact_self_map=compact_map,
        )
        expect("operator_relationship" in (inferred_relationship_selection.get("primaryDomains") if isinstance(inferred_relationship_selection.get("primaryDomains"), list) else []), "selector should infer operator relationship from the compact self map when no direct interpretation is present", failures)

        mechanism_selection = introspection.build_self_introspection_selection(
            "how does the architect mind mechanism work in detail?",
            {
                **runtime,
                "directTurnInterpretation": {
                    "controllerTruthFamilyClass": "self_topology",
                    "interpretationClass": "self_topology",
                    "wantsDepth": True,
                },
            },
            workspace=workspace,
            current_operator_context_inventory=runtime["currentOperatorContextInventory"],
            compact_self_map=compact_map,
        )
        expect("self_topology" in (mechanism_selection.get("primaryDomains") if isinstance(mechanism_selection.get("primaryDomains"), list) else []), "architect-mind mechanism prompt should select self_topology domain", failures)
        expect(str(mechanism_selection.get("depthLevel") or "") in {"mechanism_detail", "structural_detail"}, "mechanism-oriented prompt should deepen beyond surface truth", failures)
        expect(bool(mechanism_selection.get("needsDeeperMechanics")), "mechanism-oriented prompt should require deeper mechanics", failures)

        evolution_selection = introspection.build_self_introspection_selection(
            "how should you evolve this part of yourself through cfc and hermes?",
            {
                **runtime,
                "directTurnInterpretation": {
                    "controllerTruthFamilyClass": "self_update",
                    "interpretationClass": "self_update",
                    "wantsDepth": True,
                },
            },
            workspace=workspace,
            current_operator_context_inventory=runtime["currentOperatorContextInventory"],
            compact_self_map=compact_map,
        )
        expect(str(evolution_selection.get("depthLevel") or "") == "self_evolution_detail", "evolution prompt should select self_evolution_detail depth", failures)
        expect("self_evolution" in (evolution_selection.get("secondaryDomains") if isinstance(evolution_selection.get("secondaryDomains"), list) else []), "evolution prompt should expose self_evolution as a secondary domain", failures)
        expect(bool(evolution_selection.get("consultMayBeUseful")), "evolution prompt should allow bounded consult usefulness", failures)

    if failures:
        raise SystemExit("FAIL ctl_internal_self_introspection_selftest\n- " + "\n- ".join(failures))
    print("PASS ctl_internal_self_introspection_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
