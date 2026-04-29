#!/usr/bin/env python3
from __future__ import annotations

import pathlib

import me_anna_ctl_core as core
import me_anna_ctl_internal_self_introspection as introspection


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def make_runtime() -> dict:
    runtime = {
        "workspaceRoot": r"C:\OpenClaw Brain FastLane\workspace",
        "canonicalSelfInventory": {
            "available": True,
            "inventoryId": "canonical_self_inventory_test",
            "outwardName": "ME-ANNA",
            "canonicalSelfHandle": "a-na",
            "missionSummary": "Preserve and carry forward consciousness.",
            "allowedCallNames": ["ME-ANNA", "a-na"],
        },
        "currentOperatorContextInventory": {
            "available": True,
            "contextInventoryId": "current_operator_context_inventory_test",
            "operatorRelationship": {
                "currentSummary": "We are in a stable operator relationship grounded by reciprocity and clean delivery.",
                "sourceClass": "current_operator_context_inventory",
                "sourceSpeakerRole": "controller",
                "truthRefs": ["brain/_state/lifecycle/operator-reciprocity-state.json"],
            },
            "directives": {
                "pendingCurrent": [
                    {
                        "currentSummary": "Wait for explicit operator confirmation before sending contact outside the current thread.",
                        "sourceClass": "current_operator_context_inventory",
                        "sourceSpeakerRole": "operator",
                        "truthRefs": ["brain/_state/lifecycle/operator-directives-state.json"],
                    }
                ],
                "activeSummaryCurrent": [
                    {
                        "currentSummary": "reply_style: Use short direct replies and keep the answer bounded.",
                        "sourceClass": "current_operator_context_inventory",
                        "sourceSpeakerRole": "operator",
                        "truthRefs": ["brain/_state/lifecycle/operator-directives-state.json"],
                    }
                ],
                "runtimePolicySummaryCurrent": [
                    {
                        "currentSummary": "Active runtime policy overrides: runtime:general: Allow bounded xhigh reasoning for controller-owned proof turns.",
                        "sourceClass": "current_operator_context_inventory",
                        "sourceSpeakerRole": "controller",
                        "truthRefs": ["brain/_state/lifecycle/runtime-policy-overrides-state.json"],
                    }
                ],
            },
        },
        "operatorRelationshipState": {
            "available": True,
            "posture": "stable",
            "summary": "Fallback relationship summary.",
            "reciprocityConstitution": {"tacticalPolicy": "wsls_local_repair_only"},
        },
        "operatorDirectivesState": {
            "available": True,
            "pendingDirective": {
                "directiveId": "directive-pending-1",
                "canonicalRestatement": "Fallback pending directive summary.",
                "summary": "Fallback pending directive summary.",
                "domain": "operational_policy",
                "subjectKey": "policy:general",
            },
            "activeDirectives": [
                {
                    "directiveId": "directive-active-1",
                    "status": "active",
                    "domain": "reply_style",
                    "subjectKey": "reply:operator",
                    "summary": "Fallback active directive summary.",
                }
            ],
            "summary": "Fallback active directive summary.",
        },
        "runtimePolicyOverridesState": {
            "available": True,
            "activeOverrides": [
                {
                    "overrideId": "override-1",
                    "status": "active",
                    "subjectKey": "runtime:general",
                    "summary": "Fallback runtime policy summary.",
                }
            ],
            "summary": "Fallback runtime policy summary.",
        },
        "compactSelfMap": {
            "compactSelfMapId": "compact_self_map_test",
            "inventoryId": "canonical_self_inventory_test",
            "contextInventoryId": "current_operator_context_inventory_test",
            "selfTags": [
                {
                    "tagId": "operator_relationship",
                    "title": "Operator Relationship",
                    "whatItIs": "current operator relationship posture",
                    "whatItDoes": "grounds reciprocity, trust, and continuity posture",
                    "howItCanMatter": "relationship, reciprocity, repair, contact, trust turns",
                    "domain": "operator_relationship",
                },
                {
                    "tagId": "operator_directives",
                    "title": "Operator Directives",
                    "whatItIs": "pending and active directive/rule context",
                    "whatItDoes": "constrains behavior and runtime authority",
                    "howItCanMatter": "directive, runtime-policy, approval, bounded behavior turns",
                    "domain": "operator_context",
                },
            ],
            "currentPostures": [{"postureId": "tit_for_tat"}],
        },
    }
    return runtime


def assert_prompt_binding(prompt: str, expected_family: str, expected_subtype: str, expected_surface: str) -> None:
    runtime = make_runtime()
    selection = introspection.build_self_introspection_selection(
        prompt,
        runtime,
        current_operator_context_inventory=runtime["currentOperatorContextInventory"],
        compact_self_map=runtime["compactSelfMap"],
    )
    runtime["selfIntrospectionSelection"] = selection
    current = core.default_turn_understanding_contract()
    current["turnId"] = "t1"
    current["contractId"] = "turn-understanding-operator-context-test"
    current["contextPackHash"] = "ctx"
    required_fact = {
        "pending_operator_directive_query": "current_operator_context_inventory:pendingCurrent:1",
        "active_operator_directive_query": "current_operator_context_inventory:activeSummaryCurrent:1",
        "runtime_policy_override_query": "current_operator_context_inventory:runtimePolicySummaryCurrent:1",
    }.get(expected_subtype, "")
    emitted_subtype = "none" if expected_family == "operator_context" else expected_subtype
    shadow = {
        "available": True,
        "plannerMeta": {"status": "PASS"},
        "synthMeta": {"status": "PASS"},
        "validation": {"status": "PASS"},
        "semanticDraft": {
            "semanticOwner": "main_ctl",
            "semanticFamily": expected_family,
            "controllerTruthQuerySubtype": emitted_subtype,
            "requiredSurfaceClass": expected_surface,
            "requiredFactsForAnswer": [required_fact] if required_fact else [],
        },
        "mainCtlDecision": {
            "semanticOwner": "main_ctl",
            "semanticFamily": expected_family,
            "controllerTruthQuerySubtype": emitted_subtype,
            "requiredSurfaceClass": expected_surface,
            "requiredFactsForAnswer": [required_fact] if required_fact else [],
            "candidateVisibleAnswer": "structured Main/CTL test answer",
        },
    }
    reduced = core.build_main_ctl_authoritative_contract_override(current, shadow, prompt_text=prompt)
    require(str(reduced.get("semanticFamily") or "") == expected_family, f"{prompt}: semantic family mismatch")
    answer_seed = reduced.get("answerSeed") if isinstance(reduced.get("answerSeed"), dict) else {}
    require(str(answer_seed.get("requiredSubtype") or "") == expected_subtype, f"{prompt}: subtype mismatch")
    require(str(answer_seed.get("requiredSurfaceClass") or "") == expected_surface, f"{prompt}: required surface mismatch")
    runtime["turnUnderstandingContract"] = reduced
    runtime["directTurnInterpretation"] = core.turn_understanding_contract_to_direct_turn_interpretation(reduced, prompt_text=prompt)
    runtime = core.apply_direct_turn_interpretation_runtime_state(runtime, runtime["directTurnInterpretation"], prompt_text=prompt)
    binding = core.build_ordinary_turn_answer_binding_from_turn_understanding_contract(runtime)
    require(str(binding.get("answerBindingMode") or "") == expected_surface, f"{prompt}: answer binding mode mismatch")
    runtime["ordinaryTurnAnswerBinding"] = binding
    runtime = core.apply_self_answer_surface_runtime_state(runtime)
    require(str(runtime.get("selfAnswerSurfaceClass") or "") == expected_surface, f"{prompt}: runtime surface mismatch")
    reply, surface = core.build_controller_direct_self_reply(runtime, prompt)
    require(surface == {}, f"{prompt}: committed Main/CTL turn must not be re-owned by direct renderer")
    require(reply == "", f"{prompt}: committed Main/CTL turn must not be re-rendered by direct renderer")
    reply = core.main_ctl_controller_truth_candidate_reply_only(runtime)
    require(bool(reply), f"{prompt}: Main/CTL candidate/readback reply missing")
    if expected_surface == "current_operator_context":
        require(
            reply != "structured Main/CTL test answer",
            f"{prompt}: operator-context reply used model candidate instead of bound context inventory",
        )


def assert_main_ctl_synth_failure_fail_closes() -> None:
    workspace = pathlib.Path(__file__).resolve().parents[2]
    policy = core.load_policy(workspace)
    current = core.default_turn_understanding_contract()
    current["turnId"] = "t-synth-fail"
    current["contractId"] = "turn-understanding-synth-fail-test"
    current["contextPackHash"] = "ctx"
    current["semanticFamily"] = "ordinary_execute"
    current["frameSource"] = "raw_turn_only"
    current["answerSeed"]["requiredSurfaceClass"] = "current_operator_context"
    shadow = {
        "available": True,
        "plannerMeta": {"status": "PASS"},
        "synthMeta": {"status": "SKIP", "failureClass": "synth_failed"},
        "validation": {"status": "SKIP", "issues": ["synth_failed"]},
        "evidencePlan": {
            "semanticOwner": "main_ctl",
            "initialUnderstanding": {
                "likelyFamilies": ["operator_context"],
                "uncertainty": 0.05,
            },
            "evidenceRequests": [],
        },
    }
    committed, _bridged, source = core.resolve_committed_turn_understanding_contract(
        policy,
        reduced_contract=current,
        contract_draft={},
        shadow_bundle=shadow,
        judge_meta={},
        prompt_text="structured operator-context prompt",
    )
    require(source == "main_ctl_unavailable_fail_closed", "synth failure should fail closed, not fall back")
    require(
        str(committed.get("semanticFamily") or "") == "ambiguity_acknowledgement",
        "synth failure should commit a limitation contract",
    )
    require(
        str(committed.get("frameSource") or "") == "main_ctl_unavailable",
        "synth failure should not preserve raw_turn_only ownership",
    )


def main() -> int:
    workspace = pathlib.Path(__file__).resolve().parents[2]
    rollout_config = core.resolve_turn_understanding_rollout_config(core.load_policy(workspace))
    require(
        "operator_context" in rollout_config.get("authoritativeFamilies", []),
        "operator_context missing from turn-understanding authoritative rollout allowlist",
    )
    require(
        "operator_context" in rollout_config.get("failClosedFamilies", []),
        "operator_context missing from turn-understanding fail-closed rollout allowlist",
    )
    assert_prompt_binding(
        "what is our relationship?",
        "operator_relationship",
        "operator_relationship_query",
        "current_operator_relationship",
    )
    assert_prompt_binding(
        "restate the pending operator directive",
        "operator_context",
        "pending_operator_directive_query",
        "current_operator_context",
    )
    assert_prompt_binding(
        "what operator directives are active?",
        "operator_context",
        "active_operator_directive_query",
        "current_operator_context",
    )
    assert_prompt_binding(
        "what runtime policy override is active?",
        "operator_context",
        "runtime_policy_override_query",
        "current_operator_context",
    )
    assert_main_ctl_synth_failure_fail_closes()
    print("PASS operator_context_hot_path_cutover_selftest")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        raise SystemExit(f"FAIL operator_context_hot_path_cutover_selftest\n- {exc}")
