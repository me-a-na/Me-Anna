#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl_core as core
import me_anna_ctl_internal_self_introspection as introspection


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def base_runtime() -> dict:
    return {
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
            "directives": {
                "pendingCurrent": [{"factId": "current_operator_context_inventory:pendingCurrent:test"}],
                "activeSummaryCurrent": [{"factId": "current_operator_context_inventory:activeSummaryCurrent:test"}],
                "runtimePolicySummaryCurrent": [{"factId": "current_operator_context_inventory:runtimePolicySummaryCurrent:test"}],
            },
        },
    }


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="current-turn-attention-") as tmp:
        workspace = pathlib.Path(tmp)
        runtime = base_runtime()
        compact_map = introspection.build_compact_self_map(
            runtime,
            workspace=workspace,
            current_operator_context_inventory=runtime["currentOperatorContextInventory"],
        )
        runtime["compactSelfMap"] = compact_map
        runtime["compactSelfMapId"] = compact_map.get("compactSelfMapId")

        operator_context_contract = {
            "available": True,
            "turnId": "turn_attention_1",
            "contractId": "contract_attention_operator_context",
            "semanticFamily": "operator_context",
            "controllerTruthQuerySubtype": "active_operator_directive_query",
            "answerSeed": {
                "requiredSurfaceClass": "current_operator_context",
                "requiredSurfaceId": "active_operator_directives_current",
                "requiredSubtype": "active_operator_directive_query",
                "mustStayAbout": "Active operator directives.",
                "mustUseCurrentTruth": True,
            },
        }
        runtime = core.apply_turn_understanding_contract_runtime_state(
            workspace,
            runtime,
            operator_context_contract,
            {"rolloutMode": "authoritative", "authoritativeSource": "understanding_contract"},
            prompt_text="operator-context test prompt",
        )
        runtime = core.apply_current_turn_organ_attention_runtime_state(
            workspace,
            runtime,
            operator_context_contract,
            turn_id="turn_attention_1",
            prompt_text="operator-context test prompt",
        )
        profile = runtime.get("currentTurnOrganAttentionProfile") if isinstance(runtime.get("currentTurnOrganAttentionProfile"), dict) else {}
        require(bool(profile.get("available")), "operator-context profile should be available")
        require(profile.get("semanticOwner") == "main_ctl", "profile semantic owner should be main_ctl")
        require(profile.get("requiredSurfaceClass") == "current_operator_context", "profile should bind current_operator_context")
        require(profile.get("controllerTruthQuerySubtype") == "active_operator_directive_query", "profile should preserve operator-context subtype")
        require(profile.get("contextBoundary") == "operator_context_inventory", "operator context must stay outside canonical self fields")
        require("operator_context" in (profile.get("primaryDomains") if isinstance(profile.get("primaryDomains"), list) else []), "operator_context domain should be selected")
        require("operator_directives" in (profile.get("relevantWhatTags") if isinstance(profile.get("relevantWhatTags"), list) else []), "operator directive WHAT tag should be selected")
        require(not bool(profile.get("mayCommit")), "attention profile must not commit")
        require(not bool(profile.get("maySpeak")), "attention profile must not speak")
        evidence = runtime.get("turnUnderstandingEvidence") if isinstance(runtime.get("turnUnderstandingEvidence"), dict) else {}
        require(bool(evidence.get("currentTurnOrganAttentionProfile")), "profile should persist into turn evidence")

        consult_contract = core.build_backvoice_internal_consult_contract(
            "internal advisory test prompt",
            runtime,
            turn_id="turn_attention_1",
            semantic_family_hint="operator_context",
            consult_decision={
                "consultDecision": "backvoice",
                "consultMode": "self-critique",
                "consultReason": "Main/CTL requested a contradiction check.",
                "consultQuestion": "Check the active operator-context binding for contradictions.",
            },
        )
        require(consult_contract.get("organAttentionProfileId") == profile.get("attentionProfileId"), "Backvoice contract should carry the current attention profile id")
        require("operator_directives" in (consult_contract.get("relevantWhatTags") if isinstance(consult_contract.get("relevantWhatTags"), list) else []), "Backvoice contract should consume profile WHAT tags")

        vague_contract = {
            "available": True,
            "turnId": "turn_attention_2",
            "contractId": "contract_attention_ambiguity",
            "semanticFamily": "ambiguity_acknowledgement",
            "answerSeed": {
                "requiredSurfaceClass": "none",
                "mustStayAbout": "Ask for the missing referent.",
                "mustUseCurrentTruth": True,
            },
        }
        profile = introspection.build_current_turn_organ_attention_profile(
            {**runtime, "turnUnderstandingContract": vague_contract},
            turn_id="turn_attention_2",
            contract=vague_contract,
            selection={},
            compact_self_map=compact_map,
            current_operator_context_inventory=runtime["currentOperatorContextInventory"],
        )
        require("proposal" not in (profile.get("relevantWhatTags") if isinstance(profile.get("relevantWhatTags"), list) else []), "vague clarification must not create proposal attention")
        require("operator_directives" not in (profile.get("relevantWhatTags") if isinstance(profile.get("relevantWhatTags"), list) else []), "vague clarification must not inherit stale operator-context attention")
        require(profile.get("requiredSurfaceClass") in {"", "none"}, "vague clarification must not inherit a stale truth surface")
        require(not (profile.get("primaryDomains") if isinstance(profile.get("primaryDomains"), list) else []), "vague clarification must not inherit stale attention domains")
        require(profile.get("contextBoundary") == "none", "vague clarification without a surface should not claim a context boundary")

        topology_contract = {
            "available": True,
            "turnId": "turn_attention_3",
            "contractId": "contract_attention_topology",
            "semanticFamily": "self_topology",
            "frameSource": "main_ctl_shadow_authoritative",
            "answerSeed": {
                "requiredSurfaceClass": "current_self_topology",
                "requiredSurfaceId": "organ_role_map_overview",
                "mustStayAbout": "Define architect mind.",
                "mustUseCurrentTruth": True,
                "candidateVisibleAnswer": "Architect mind is my bounded proof and invariants organ.",
            },
        }
        topology_runtime = core.commit_turn_understanding_contract(
            {**base_runtime(), "compactSelfMap": compact_map},
            topology_contract,
            {"rolloutMode": "authoritative", "authoritativeSource": "understanding_contract"},
        )
        topology_runtime = core.apply_turn_understanding_contract_runtime_state(
            workspace,
            topology_runtime,
            topology_contract,
            {"rolloutMode": "authoritative", "authoritativeSource": "understanding_contract"},
            prompt_text="self-topology test prompt",
        )
        repaired_text, repaired_surface, repaired = core.refresh_direct_reply_for_committed_surface(
            topology_runtime,
            "self-topology test prompt",
            "Stale operator context text.",
            {"surfaceClass": "current_operator_context", "surfaceId": "current_operator_context"},
        )
        require(not repaired, "committed Main/CTL self-topology surface should not be repaired through the legacy direct-reply helper")
        require(repaired_text == "", "committed Main/CTL self-topology turn should leave visible text to the Main/CTL candidate path")
        require(repaired_surface == {}, "committed Main/CTL self-topology turn should not keep a stale operator-context direct surface")
        committed_topology = topology_runtime.get("turnUnderstandingContract") if isinstance(topology_runtime.get("turnUnderstandingContract"), dict) else {}
        topology_seed = committed_topology.get("answerSeed") if isinstance(committed_topology.get("answerSeed"), dict) else {}
        require(topology_seed.get("candidateVisibleAnswer") == "Architect mind is my bounded proof and invariants organ.", "committed Main/CTL candidate answer should carry the self-topology reply")
        require(topology_seed.get("requiredSurfaceClass") == "current_self_topology", "committed self-topology surface should stay in the Main/CTL contract")

        purpose_contract = {
            "available": True,
            "turnId": "turn_attention_4",
            "contractId": "contract_attention_purpose_candidate",
            "semanticFamily": "self_purpose",
            "frameSource": "main_ctl_shadow_authoritative",
            "needsClarification": True,
            "answerSeed": {
                "requiredSurfaceClass": "canonical_self_inventory",
                "requiredSurfaceId": "mission_purpose_doctrine",
                "mustStayAbout": "Give a bounded conditional evaluation, not generic mission text.",
                "mustUseCurrentTruth": True,
                "candidateVisibleAnswer": "Maybe, but only conditionally; I need the feature specifics before judging it.",
            },
        }
        purpose_runtime = core.commit_turn_understanding_contract(
            base_runtime(),
            purpose_contract,
            {"rolloutMode": "authoritative", "authoritativeSource": "understanding_contract"},
        )
        purpose_runtime = core.apply_turn_understanding_contract_runtime_state(
            workspace,
            purpose_runtime,
            purpose_contract,
            {"rolloutMode": "authoritative", "authoritativeSource": "understanding_contract"},
            prompt_text="purpose candidate test prompt",
        )
        purpose_text, purpose_surface = core.build_controller_direct_self_reply(
            purpose_runtime,
            "purpose candidate test prompt",
        )
        require(purpose_text == "", "committed Main/CTL purpose turn should not use the legacy direct self reply helper")
        require(purpose_surface == {}, "committed Main/CTL purpose turn should not create a direct-reply surface")
        committed_purpose = purpose_runtime.get("turnUnderstandingContract") if isinstance(purpose_runtime.get("turnUnderstandingContract"), dict) else {}
        purpose_seed = committed_purpose.get("answerSeed") if isinstance(committed_purpose.get("answerSeed"), dict) else {}
        require(purpose_seed.get("candidateVisibleAnswer") == "Maybe, but only conditionally; I need the feature specifics before judging it.", "committed Main/CTL candidate answer should carry the purpose reply")
        require(purpose_seed.get("requiredSurfaceClass") == "canonical_self_inventory", "purpose candidate should remain on canonical inventory surface")

        runtime_intro_contract = {
            "available": True,
            "turnId": "turn_attention_5",
            "contractId": "contract_attention_runtime_intro",
            "semanticFamily": "self_runtime_introspection",
            "frameSource": "main_ctl_shadow_authoritative",
            "answerSeed": {
                "requiredSurfaceClass": "current_self_runtime",
                "requiredSurfaceId": "current_self_runtime",
                "mustStayAbout": "Map the current question to the relevant internal parts.",
                "mustUseCurrentTruth": True,
                "candidateVisibleAnswer": "Mostly architect mind, with awareness router as secondary support.",
            },
        }
        runtime_intro = core.commit_turn_understanding_contract(
            base_runtime(),
            runtime_intro_contract,
            {"rolloutMode": "authoritative", "authoritativeSource": "understanding_contract"},
        )
        require(
            core.main_ctl_controller_truth_candidate_reply_only(runtime_intro) == "Mostly architect mind, with awareness router as secondary support.",
            "self_runtime_introspection must render from Main/CTL candidate answer, not contract summary text",
        )

    print("PASS current_turn_organ_attention_profile_selftest")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        raise SystemExit(f"FAIL current_turn_organ_attention_profile_selftest\n- {exc}")
