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
    with tempfile.TemporaryDirectory(prefix="backvoice-internal-contract-") as tmp:
        workspace = pathlib.Path(tmp)
        runtime = {
            "canonicalSelfInventory": {
                "inventoryId": "canonical_self_inventory_test",
                "outwardName": "ME-ANNA",
                "canonicalSelfHandle": "a-na",
                "missionSummary": "Preserve and carry forward consciousness.",
                "architectMindDefinition": "Architect mind is the proof and invariants organ.",
                "organInventory": [
                    {"organId": "main_lane", "name": "Main Lane", "summary": "Main speaks.", "availability": "active"},
                    {"organId": "architect_mind", "name": "Architect Mind", "summary": "Architect mind constrains proof and closure.", "availability": "active"},
                ],
            },
            "currentOperatorContextInventory": {
                "contextInventoryId": "current_operator_context_inventory_test",
                "operatorRelationship": {"currentSummary": "Stable operator relationship."},
                "directives": {"pendingCurrent": [], "activeSummaryCurrent": [], "runtimePolicySummaryCurrent": []},
            },
        }
        compact_map = introspection.build_compact_self_map(
            runtime,
            workspace=workspace,
            current_operator_context_inventory=runtime["currentOperatorContextInventory"],
        )
        selection = introspection.build_self_introspection_selection(
            "what is architect mind?",
            {
                **runtime,
                "directTurnInterpretation": {
                    "controllerTruthFamilyClass": "architect_mind",
                    "interpretationClass": "self_topology",
                    "wantsDepth": True,
                },
            },
            workspace=workspace,
            current_operator_context_inventory=runtime["currentOperatorContextInventory"],
            compact_self_map=compact_map,
        )
        runtime["compactSelfMap"] = compact_map
        runtime["selfIntrospectionSelection"] = selection
        contract = core.build_backvoice_internal_consult_contract(
            "what is architect mind?",
            runtime,
            turn_id="turn_contract_1",
            semantic_family_hint="architect_mind",
            consult_decision={
                "consultDecision": "backvoice",
                "consultMode": "architectural",
                "consultReason": "Need an internal architectural second opinion.",
                "consultQuestion": "Which organ and architectural framing matter most here?",
                "maxConsults": 1,
                "timeoutSeconds": 90,
            },
        )
        require(str(contract.get("ownedBy") or "") == "main_ctl", "contract must be owned by main_ctl")
        require(str(contract.get("semanticOwner") or "") == "main_ctl", "contract semanticOwner must stay main_ctl")
        require(str(contract.get("inventoryId") or "") == "canonical_self_inventory_test", "contract must carry same inventoryId")
        require(str(contract.get("contextInventoryId") or "") == "current_operator_context_inventory_test", "contract must carry same contextInventoryId")
        require(str(contract.get("compactSelfMapId") or "") == str(compact_map.get("compactSelfMapId") or ""), "contract must carry same compactSelfMapId")
        require(str(contract.get("consultMode") or "") == "architectural", "contract must preserve consultMode")
        require(not bool(contract.get("mayCommit")), "contract mayCommit must stay false")
        require(not bool(contract.get("maySpeak")), "contract maySpeak must stay false")
        require("codex_backvoice" in (contract.get("relevantOrgans") if isinstance(contract.get("relevantOrgans"), list) else []), "contract should include codex_backvoice as an internal organ")
        runtime = core.apply_backvoice_internal_consult_runtime_state(
            runtime,
            consult_contract=contract,
            advisory_thought={},
            integration_decision={},
        )
        evidence = runtime.get("turnUnderstandingEvidence") if isinstance(runtime.get("turnUnderstandingEvidence"), dict) else {}
        require(bool(evidence.get("backvoiceConsultContract")), "runtime evidence should persist backvoice consult contract")
    print("PASS backvoice_internalization_contract_selftest")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        raise SystemExit(f"FAIL backvoice_internalization_contract_selftest\n- {exc}")
