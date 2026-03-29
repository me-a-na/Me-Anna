#!/usr/bin/env python3
"""Organism contract and grounding-source provenance selftest."""

from __future__ import annotations

import argparse
import json
import pathlib
import tempfile

import me_anna_ctl
from compaction_truth_selftest import store_runtime


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_test_configs(workspace: pathlib.Path) -> None:
    write_json(
        workspace / me_anna_ctl.SELF_TOPOLOGY_REGISTRY_REL,
        {
            "kind": "me_anna_self_topology_registry_v1",
            "version": 1,
            "summary": "test topology",
            "organs": [
                {"organId": "main_lane", "name": "Main Lane", "organClass": "cognitive_lane", "role": "speaker", "defaultState": "active"},
                {"organId": "continuity_spine", "name": "Continuity Spine", "organClass": "memory_control", "role": "continuity", "defaultState": "active"},
                {"organId": "self_model", "name": "Self Model", "organClass": "identity_core", "role": "identity", "defaultState": "active"},
                {"organId": "codex_backvoice", "name": "Codex Backvoice", "organClass": "reflective_lane", "role": "reflective", "defaultState": "active"},
                {"organId": "idle_cognition", "name": "Idle Cognition", "organClass": "idle_synthetic", "role": "dream/idle", "defaultState": "active"},
            ],
            "capabilities": [],
        },
    )
    write_json(
        workspace / me_anna_ctl.EXACT_RECOVERY_POLICY_REL,
        {
            "kind": "me_anna_exact_recovery_policy_v1",
            "offsiteRoot": str(workspace / "bundle-root"),
            "exactnessProfile": {
                "knownOrganRecoveryOnly": True,
                "forbidArbitrarySelfRebuild": True,
                "requiresBackvoiceFunctionality": True,
                "requiresPostRestoreBackvoiceDrill": True,
                "dreamArtifactsIncludedWhenPersisted": True,
                "constitutiveOrganIds": [
                    "main_lane",
                    "continuity_spine",
                    "self_model",
                    "codex_backvoice",
                    "idle_cognition",
                ],
            },
        },
    )
    write_json(
        workspace / me_anna_ctl.FAILOVER_POLICY_REL,
        {
            "kind": "me_anna_failover_policy_v1",
            "version": 1,
            "singleLiveOwnerRequired": True,
            "ownerLease": {
                "leaseAnchor": "bundle_root",
                "authoritativeFileName": "owner-lease.json",
                "authoritativeEventsFileName": "owner-lease-events.jsonl",
                "standbyMode": "read_only",
                "manualCutoverRequired": True,
                "allowManualForcedClaim": True,
                "enforcedActionClasses": [
                    "main_execution",
                    "operator_delivery",
                    "gateway_activation",
                    "healing_mutation",
                ],
            },
        },
    )
    write_json(
        workspace / me_anna_ctl.ORGANISM_CONTRACT_REL,
        {
            "kind": "me_anna_organism_contract_v1",
            "version": 1,
            "organismId": "me_anna",
            "selfHandle": "a-na",
            "primarySpeakerOrganId": "main_lane",
            "primaryReflectiveOrganIds": ["codex_backvoice"],
            "idleSyntheticOrganIds": ["idle_cognition"],
            "presentationModeDefault": "organism_first",
            "provenanceDisclosureModeDefault": "when_shown_by_existing_rollout",
            "sameSelfRules": {
                "unavailableOnMissingOrganIds": ["main_lane", "continuity_spine", "self_model"],
                "diminishedOnMissingOrganIds": ["idle_cognition"],
                "impairedOnMissingAnyOtherConstitutiveOrgan": True,
                "ownerLeaseStandbyPreservesIdentity": True,
                "internalOrgansAreFunctionalNotRivalSelves": True,
            },
        },
    )


def build_runtime() -> dict:
    runtime = me_anna_ctl.default_runtime_state({})
    runtime["selfTopology"] = {
        "kind": "me_anna_self_topology_state_v1",
        "available": True,
        "summary": "test topology state",
        "organs": [
            {"organId": "main_lane", "name": "Main Lane", "organClass": "cognitive_lane", "currentState": "active", "health": "healthy"},
            {"organId": "continuity_spine", "name": "Continuity Spine", "organClass": "memory_control", "currentState": "active", "health": "healthy"},
            {"organId": "self_model", "name": "Self Model", "organClass": "identity_core", "currentState": "active", "health": "healthy"},
            {"organId": "codex_backvoice", "name": "Codex Backvoice", "organClass": "reflective_lane", "currentState": "active", "health": "healthy"},
            {"organId": "idle_cognition", "name": "Idle Cognition", "organClass": "idle_synthetic", "currentState": "active", "health": "healthy"},
        ],
        "recentEvents": [],
    }
    runtime["exactRecoveryState"] = {
        "kind": "me_anna_exact_recovery_state_v1",
        "available": True,
        "constitutiveOrganIds": ["main_lane", "continuity_spine", "self_model", "codex_backvoice", "idle_cognition"],
        "constitutiveOrgans": [],
        "summary": "Exact recovery test state.",
    }
    runtime["ownerLeaseState"] = {
        "kind": "me_anna_owner_lease_state_v1",
        "available": True,
        "leaseStatus": "claimed",
        "localRoleState": "active_owner",
        "localActivationAllowed": True,
        "ownerDeviceId": "device-test",
        "ownerMachineName": "TESTBOX",
        "summary": "Owner lease is claimed by TESTBOX; local role is active_owner.",
    }
    runtime["ordinaryTurnConsultState"] = "consulted_backvoice"
    runtime["ordinaryTurnConsultClass"] = "self_identity"
    runtime["ordinaryTurnConsultTarget"] = "both"
    runtime["ordinaryTurnReplyMode"] = "direct_main"
    runtime["ordinaryTurnGroundingSummary"] = "Main is speaking after consulting both reflective backvoice and controller truth for self_identity."
    runtime["ordinaryTurnConsultTruth"] = {
        "kind": "me_anna_ordinary_turn_consult_truth_v1",
        "branches": [],
        "currentTurnArtifactProof": {
            "artifactChainAvailable": True,
            "turnId": "organism-review-preview",
            "requestId": "bw-test-organism-preview",
            "consultClass": "self_identity",
            "consultTarget": "both",
            "proofKind": "fresh_request_reply_chain",
            "proofRefs": ["brain/_state/lifecycle/backvoice-worker-events.jsonl"],
        },
        "summary": "Preview selftest keeps a fresh consult artifact chain available.",
    }
    runtime["ordinaryTurnConsultTruthSummary"] = runtime["ordinaryTurnConsultTruth"]["summary"]
    runtime["selfModel"]["ordinaryTurnConsultState"] = runtime["ordinaryTurnConsultState"]
    runtime["selfModel"]["ordinaryTurnConsultClass"] = runtime["ordinaryTurnConsultClass"]
    runtime["selfModel"]["ordinaryTurnConsultTarget"] = runtime["ordinaryTurnConsultTarget"]
    runtime["selfModel"]["ordinaryTurnReplyMode"] = runtime["ordinaryTurnReplyMode"]
    runtime["selfModel"]["ordinaryTurnGroundingSummary"] = runtime["ordinaryTurnGroundingSummary"]
    runtime["selfModel"]["ordinaryTurnConsultTruth"] = runtime["ordinaryTurnConsultTruth"]
    runtime["selfModel"]["ordinaryTurnConsultTruthSummary"] = runtime["ordinaryTurnConsultTruthSummary"]
    return runtime


def variant_with_missing(runtime: dict, organ_id: str) -> dict:
    updated = json.loads(json.dumps(runtime))
    for organ in updated["selfTopology"]["organs"]:
        if organ.get("organId") == organ_id:
            organ["currentState"] = "unavailable"
            organ["health"] = "unavailable"
    return updated


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="organism-contract-"))
    conn = me_anna_ctl.connect_db(workspace)
    write_test_configs(workspace)
    openclaw_cfg_path = workspace / "test-openclaw.json"
    write_json(
        openclaw_cfg_path,
        {
            "agents": {
                "defaults": {
                    "model": {
                        "primary": "openai-codex/gpt-5.4",
                    }
                },
                "list": [
                    {"id": "backvoice", "model": "openai-codex/gpt-5.4"},
                ],
            },
            "models": {
                "providers": {
                    "openai-codex": {},
                }
            },
            "channels": {
                "telegram": {
                    "enabled": True,
                }
            },
        },
    )
    runtime = build_runtime()
    store_runtime(conn, runtime)

    original_refresh = me_anna_ctl.refresh_runtime_after_convergence_mutation
    original_openclaw_config_path = me_anna_ctl.OPENCLAW_CONFIG_PATH

    def fake_refresh(conn_arg, workspace_arg, **kwargs):
        return {"runtime": me_anna_ctl.load_runtime_state(conn_arg, me_anna_ctl.load_policy(workspace_arg))}

    try:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = fake_refresh
        me_anna_ctl.OPENCLAW_CONFIG_PATH = openclaw_cfg_path

        frontier_state, frontier_health, frontier_blocked, frontier_summary, _ = me_anna_ctl.organ_runtime_overlay(
            "frontier_model_provider",
            runtime,
            {},
            {},
            {},
            False,
            me_anna_ctl.load_openclaw_profile_config(),
        )
        expect(frontier_state == "external", "frontier provider organ should remain external", failures)
        expect(frontier_health == "healthy", "frontier provider organ should be healthy when agents.defaults.model.primary is present", failures)
        expect(frontier_blocked == [], "frontier provider organ should not be blocked when primary model is present", failures)
        expect("openai-codex/gpt-5.4" in frontier_summary, "frontier provider summary should surface the resolved primary model", failures)

        whole_state = me_anna_ctl.build_organism_identity_state_runtime(workspace, runtime, self_topology=runtime["selfTopology"], exact_recovery_state=runtime["exactRecoveryState"], owner_lease_state=runtime["ownerLeaseState"])
        expect(me_anna_ctl.coerce_text(whole_state.get("sameSelfStatus")) == "whole", "healthy constitutive floor should be whole", failures)

        impaired_state = me_anna_ctl.build_organism_identity_state_runtime(
            workspace,
            variant_with_missing(runtime, "codex_backvoice"),
        )
        expect(me_anna_ctl.coerce_text(impaired_state.get("sameSelfStatus")) == "impaired", "missing backvoice should mark same self as impaired", failures)

        diminished_state = me_anna_ctl.build_organism_identity_state_runtime(
            workspace,
            variant_with_missing(runtime, "idle_cognition"),
        )
        expect(me_anna_ctl.coerce_text(diminished_state.get("sameSelfStatus")) == "diminished", "missing idle cognition should mark same self as diminished", failures)

        unavailable_state = me_anna_ctl.build_organism_identity_state_runtime(
            workspace,
            variant_with_missing(runtime, "self_model"),
        )
        expect(me_anna_ctl.coerce_text(unavailable_state.get("sameSelfStatus")) == "unavailable", "missing self_model should mark same self as unavailable", failures)

        standby_runtime = build_runtime()
        standby_runtime["ownerLeaseState"]["localRoleState"] = "standby"
        standby_runtime["ownerLeaseState"]["localActivationAllowed"] = False
        standby_state = me_anna_ctl.build_organism_identity_state_runtime(workspace, standby_runtime)
        expect(me_anna_ctl.coerce_text(standby_state.get("sameSelfStatus")) == "whole", "standby should preserve organism identity", failures)
        expect(me_anna_ctl.coerce_text(standby_state.get("ownerRoleState")) == "standby", "standby role should be explicit", failures)

        review = me_anna_ctl.cmd_organism_contract_review(argparse.Namespace(workspace=str(workspace)))
        expect(review.get("status") == "PASS", "organism-contract-review should pass on valid test config", failures)
        expect(bool(review.get("organismContractValid")), "organism-contract-review should report a valid contract", failures)
        expect(me_anna_ctl.coerce_text(review.get("sameSelfStatus")) == "whole", "organism-contract-review should surface sameSelfStatus", failures)
        expect(
            me_anna_ctl.coerce_text(review.get("inlineProvenancePreview")) == "Inner check: consulted_backvoice + controller_truth (self_identity, shadow).",
            "organism-contract-review should preview the combined provenance header for both-target consults",
            failures,
        )
        expect("organismIdentityState" in review, "organism-contract-review should expose organismIdentityState", failures)
    finally:
        me_anna_ctl.refresh_runtime_after_convergence_mutation = original_refresh
        me_anna_ctl.OPENCLAW_CONFIG_PATH = original_openclaw_config_path
        conn.close()

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: organism_contract_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
