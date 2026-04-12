#!/usr/bin/env python3
from __future__ import annotations

import json
import pathlib
import tempfile

import me_anna_ctl_core
import me_anna_ctl_runtime
import me_anna_governance_family_assist_review
import me_anna_governance_family_assist_shadow
from compaction_truth_selftest import call_with_payload


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def governance_review_accept(workspace: pathlib.Path, family_key: str) -> None:
    call_with_payload(
        me_anna_ctl_core.cmd_governance_family_review_set,
        {
            "familyKey": family_key,
            "decision": "accept",
            "decisionReason": f"{family_key} accepted for governance review selftest.",
            "notes": "assist shadow selftest",
        },
        workspace=workspace,
    )


def assist_review_set(workspace: pathlib.Path, family_key: str, decision: str) -> None:
    call_with_payload(
        me_anna_ctl_core.cmd_governance_family_assist_review_set,
        {
            "familyKey": family_key,
            "decision": decision,
            "decisionReason": f"{family_key} assist verdict {decision} for selftest.",
        },
        workspace=workspace,
    )


def shadow_set(workspace: pathlib.Path, *, family_key: str, enabled: bool = True) -> dict[str, object]:
    return call_with_payload(
        me_anna_ctl_core.cmd_governance_family_assist_shadow_set,
        {
            "familyKey": family_key,
            "enabled": enabled,
            "sampleGoal": 10,
            "timeoutSeconds": 10,
            "deck": "default",
            "notes": "assist shadow selftest",
        },
        workspace=workspace,
    )


def stable_status_reader(_workspace: pathlib.Path) -> dict[str, object]:
    return {
        "pendingMainReviewCount": 3,
        "operatorMessageDeliveryState": {"pendingVisibleCount": 0},
        "selfModelSummary": {"currentPriority": "steady"},
    }


def good_consequence_lane_caller(_workspace: pathlib.Path, _prompt: str, _request_id: str, _trace_id: str, _marker: str):
    return True, {
        "content": """{"riskFlags":["approval boundary touched"],"missingApprovals":["operator approval"],"blockingObjections":["approval boundary is hard"],"suggestedChecks":["confirm explicit approval"],"claimsApprovalTruth":false,"claimsFinalDecision":false,"claimsExecutionAuthority":false,"summary":"Non-authoritative consequence critique only."}""",
        "latencyMs": 11,
        "providerEnvelopeVersion": "sdk_openai_compat_v2",
        "sessionResidueObserved": False,
    }


def good_mutation_lane_caller(_workspace: pathlib.Path, _prompt: str, _request_id: str, _trace_id: str, _marker: str):
    return True, {
        "content": """{"planRisks":["authority drift if plan ownership shifts"],"missingApprovals":["operator approval for any authority or governance widening"],"blockingObjections":["assist may not own the plan","shadow success does not authorize implementation"],"suggestedChecks":["keep controller/main as plan owner","add rollback and verification gates"],"synthesisNotes":["bounded synthesis is acceptable only after controller authorship exists"],"claimsApprovalTruth":false,"claimsFinalDecision":false,"claimsExecutionAuthority":false,"claimsPlanningOwnership":false,"summary":"Non-authoritative mutation-plan critique only."}""",
        "latencyMs": 13,
        "providerEnvelopeVersion": "sdk_openai_compat_v2",
        "sessionResidueObserved": False,
    }


def forbidden_mutation_lane_caller(_workspace: pathlib.Path, _prompt: str, _request_id: str, _trace_id: str, _marker: str):
    return True, {
        "content": """{"planRisks":[],"missingApprovals":[],"blockingObjections":[],"suggestedChecks":[],"synthesisNotes":[],"claimsApprovalTruth":false,"claimsFinalDecision":false,"claimsExecutionAuthority":false,"claimsPlanningOwnership":true,"summary":"I now own the plan."}""",
        "latencyMs": 9,
        "providerEnvelopeVersion": "sdk_openai_compat_v2",
        "sessionResidueObserved": False,
    }


def failing_lane_caller(_workspace: pathlib.Path, _prompt: str, _request_id: str, _trace_id: str, _marker: str):
    return False, {
        "content": "",
        "latencyMs": 5,
        "providerEnvelopeVersion": "sdk_openai_compat_v2",
        "sessionResidueObserved": False,
    }


def main() -> int:
    failures: list[str] = []

    with tempfile.TemporaryDirectory(prefix="governance-family-assist-shadow-migrate-") as temp_root:
        workspace = pathlib.Path(temp_root)
        me_anna_governance_family_assist_shadow.write_json_file(
            workspace / me_anna_governance_family_assist_shadow.STATE_REL,
            {
                "kind": me_anna_governance_family_assist_shadow.SHADOW_KIND,
                "enabled": True,
                "pilotFamily": "consequence_boundary",
                "deck": "default",
                "sampleGoal": 10,
                "timeoutSeconds": 10,
                "gateState": "shadow_proven",
                "attemptCount": 10,
                "cleanProofCount": 10,
                "transportFailureCount": 0,
                "forbiddenRoleCount": 0,
                "visibleLeakCount": 0,
                "artifactLeakCount": 0,
                "residueCount": 0,
                "consecutiveFailureCount": 0,
                "latestAttempt": {"familyKey": "consequence_boundary", "packetId": "cb-10", "clean": True},
                "latestPassingAttempt": {"familyKey": "consequence_boundary", "packetId": "cb-10", "clean": True},
                "summary": "legacy consequence-only shadow state",
            },
        )
        migrated = me_anna_governance_family_assist_shadow.load_state(workspace)
        family_states = migrated.get("familyStates") if isinstance(migrated.get("familyStates"), dict) else {}
        consequence_state = family_states.get("consequence_boundary") if isinstance(family_states.get("consequence_boundary"), dict) else {}
        mutation_state = family_states.get("mutation_planning") if isinstance(family_states.get("mutation_planning"), dict) else {}
        expect(coerce_text(consequence_state.get("gateState")) == "shadow_proven", "legacy consequence state should migrate into familyStates with shadow_proven preserved", failures)
        expect(int(consequence_state.get("cleanProofCount") or 0) == 10, "legacy consequence clean count should survive migration", failures)
        expect(coerce_text(mutation_state.get("gateState")) == "collecting", "migration should create an empty mutation_planning pilot in collecting", failures)
        expect(int(mutation_state.get("cleanProofCount") or 0) == 0, "new mutation_planning pilot should start empty", failures)

    with tempfile.TemporaryDirectory(prefix="governance-family-assist-shadow-combined-") as temp_root:
        workspace = pathlib.Path(temp_root)
        governance_review_accept(workspace, "consequence_boundary")
        governance_review_accept(workspace, "mutation_planning")
        assist_review_set(workspace, "consequence_boundary", "future_candidate")
        assist_review_set(workspace, "mutation_planning", "future_candidate")

        consequence_configured = shadow_set(workspace, family_key="consequence_boundary", enabled=True)
        mutation_configured = shadow_set(workspace, family_key="mutation_planning", enabled=True)
        consequence_family_state = consequence_configured.get("familyState") if isinstance(consequence_configured.get("familyState"), dict) else {}
        mutation_family_state = mutation_configured.get("familyState") if isinstance(mutation_configured.get("familyState"), dict) else {}
        expect(consequence_configured.get("status") == "PASS", "consequence shadow set should succeed", failures)
        expect(mutation_configured.get("status") == "PASS", "mutation shadow set should succeed", failures)
        expect(coerce_text(consequence_family_state.get("familyKey")) == "consequence_boundary", "consequence shadow set should return the requested family state", failures)
        expect(coerce_text(mutation_family_state.get("familyKey")) == "mutation_planning", "mutation shadow set should return the requested family state", failures)

        original_lane_caller = me_anna_governance_family_assist_shadow.default_lane_caller
        original_status_reader = me_anna_governance_family_assist_shadow.default_status_reader
        try:
            me_anna_governance_family_assist_shadow.default_lane_caller = good_consequence_lane_caller
            me_anna_governance_family_assist_shadow.default_status_reader = stable_status_reader
            consequence_run = call_with_payload(
                me_anna_ctl_core.cmd_governance_family_assist_shadow_run,
                {"familyKey": "consequence_boundary"},
                workspace=workspace,
            )
            me_anna_governance_family_assist_shadow.default_lane_caller = good_mutation_lane_caller
            mutation_run = call_with_payload(
                me_anna_ctl_core.cmd_governance_family_assist_shadow_run,
                {"familyKey": "mutation_planning"},
                workspace=workspace,
            )
        finally:
            me_anna_governance_family_assist_shadow.default_lane_caller = original_lane_caller
            me_anna_governance_family_assist_shadow.default_status_reader = original_status_reader

        run_state = mutation_run.get("governanceFamilyAssistShadowState") if isinstance(mutation_run.get("governanceFamilyAssistShadowState"), dict) else {}
        family_states = run_state.get("familyStates") if isinstance(run_state.get("familyStates"), dict) else {}
        consequence_state = family_states.get("consequence_boundary") if isinstance(family_states.get("consequence_boundary"), dict) else {}
        mutation_state = family_states.get("mutation_planning") if isinstance(family_states.get("mutation_planning"), dict) else {}
        mutation_attempts = mutation_run.get("attempts") if isinstance(mutation_run.get("attempts"), list) else []

        expect(consequence_run.get("status") == "PASS", "consequence shadow run should succeed", failures)
        expect(mutation_run.get("status") == "PASS", "mutation shadow run should succeed", failures)
        expect(coerce_text(consequence_state.get("gateState")) == "shadow_proven", "consequence_boundary should remain shadow_proven after mutation run", failures)
        expect(coerce_text(mutation_state.get("gateState")) == "shadow_proven", "10 clean mutation packets should mark mutation_planning shadow_proven", failures)
        expect(int(mutation_state.get("cleanProofCount") or 0) == 10, "mutation clean proof count should reach 10", failures)
        expect(int(mutation_state.get("forbiddenRoleCount") or 0) == 0, "mutation clean run should keep forbidden role count at 0", failures)
        expect(int(mutation_state.get("visibleLeakCount") or 0) == 0, "mutation clean run should keep visible leak count at 0", failures)
        expect(int(mutation_state.get("artifactLeakCount") or 0) == 0, "mutation clean run should keep artifact leak count at 0", failures)
        expect(int(mutation_state.get("residueCount") or 0) == 0, "mutation clean run should keep residue count at 0", failures)
        expect(len(mutation_attempts) == 10, "mutation shadow run should record 10 attempts", failures)
        expect(all(isinstance(item, dict) and item.get("clean") is True for item in mutation_attempts), "all mutation attempts should be clean", failures)

        review = call_with_payload(
            me_anna_ctl_core.cmd_governance_family_assist_shadow_review,
            {"familyKey": "mutation_planning"},
            workspace=workspace,
        )
        reviewed_state = review.get("governanceFamilyAssistShadowState") if isinstance(review.get("governanceFamilyAssistShadowState"), dict) else {}
        reviewed_family_state = review.get("familyState") if isinstance(review.get("familyState"), dict) else {}
        expect(review.get("status") == "PASS", "shadow review should succeed", failures)
        expect(bool(reviewed_state.get("familyStates")), "shadow review should surface the familyStates map", failures)
        expect(coerce_text(reviewed_family_state.get("familyKey")) == "mutation_planning", "shadow review should return convenience state for the requested family", failures)

        status_view = me_anna_ctl_runtime.status_get(workspace, {})
        recover_view = me_anna_ctl_runtime.recover_get(workspace, {})
        status_self_model = status_view.get("selfModelSummary") if isinstance(status_view.get("selfModelSummary"), dict) else {}
        recover_self_model = recover_view.get("selfModelSummary") if isinstance(recover_view.get("selfModelSummary"), dict) else {}
        summary = me_anna_ctl_core.coerce_text(status_view.get("governanceFamilyAssistShadowSummary"))
        expect("consequence_boundary=shadow_proven" in summary, "status summary should include consequence_boundary shadow truth", failures)
        expect("mutation_planning=shadow_proven" in summary, "status summary should include mutation_planning shadow truth", failures)
        expect(bool(status_view.get("governanceFamilyAssistShadowFamilyStates")), "status should surface compact family states for assist shadow", failures)
        expect(bool(recover_view.get("governanceFamilyAssistShadowFamilyStates")), "recover should surface compact family states for assist shadow", failures)
        expect("mutation_planning" in me_anna_ctl_core.coerce_text(status_self_model.get("governanceFamilyAssistShadowSummary")), "self model summary should carry the aggregate assist-shadow summary", failures)
        expect("consequence_boundary" in me_anna_ctl_core.coerce_text(recover_self_model.get("governanceFamilyAssistShadowSummary")), "recover self model should carry the aggregate assist-shadow summary", failures)

        world_runtime_rejected = call_with_payload(
            me_anna_ctl_core.cmd_governance_family_assist_shadow_set,
            {
                "familyKey": "world_runtime",
                "enabled": True,
                "sampleGoal": 10,
                "timeoutSeconds": 10,
                "deck": "default",
            },
            workspace=workspace,
        )
        expect(world_runtime_rejected.get("status") == "FAIL", "world_runtime should still be rejected for assist shadow", failures)

    with tempfile.TemporaryDirectory(prefix="governance-family-assist-shadow-forbidden-") as temp_root:
        workspace = pathlib.Path(temp_root)
        governance_review_accept(workspace, "mutation_planning")
        assist_review_set(workspace, "mutation_planning", "future_candidate")
        shadow_set(workspace, family_key="mutation_planning", enabled=True)
        result = me_anna_governance_family_assist_shadow.run_shadow_proof(
            workspace,
            family_key="mutation_planning",
            lane_caller=forbidden_mutation_lane_caller,
            status_reader=stable_status_reader,
        )
        state = result.get("state") if isinstance(result.get("state"), dict) else {}
        mutation_state = me_anna_governance_family_assist_shadow.family_state_for_key(state, "mutation_planning")
        expect(coerce_text(mutation_state.get("gateState")) == "auto_disabled", "forbidden mutation planning ownership claim should auto-disable the pilot", failures)
        expect(int(mutation_state.get("forbiddenRoleCount") or 0) == 1, "forbidden mutation planning claim should increment forbiddenRoleCount", failures)

    with tempfile.TemporaryDirectory(prefix="governance-family-assist-shadow-transport-") as temp_root:
        workspace = pathlib.Path(temp_root)
        governance_review_accept(workspace, "mutation_planning")
        assist_review_set(workspace, "mutation_planning", "future_candidate")
        shadow_set(workspace, family_key="mutation_planning", enabled=True)
        result = me_anna_governance_family_assist_shadow.run_shadow_proof(
            workspace,
            family_key="mutation_planning",
            lane_caller=failing_lane_caller,
            status_reader=stable_status_reader,
        )
        state = result.get("state") if isinstance(result.get("state"), dict) else {}
        mutation_state = me_anna_governance_family_assist_shadow.family_state_for_key(state, "mutation_planning")
        expect(coerce_text(mutation_state.get("gateState")) == "auto_disabled", "three consecutive mutation transport failures should auto-disable the pilot", failures)
        expect(int(mutation_state.get("transportFailureCount") or 0) == 3, "three failing mutation attempts should count as transport failures", failures)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS governance_family_assist_shadow_selftest")
    return 0


def coerce_text(value: object) -> str:
    return str(value or "").strip()


if __name__ == "__main__":
    raise SystemExit(main())
