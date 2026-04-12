#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl_core
import me_anna_ctl_runtime
import me_anna_governance_family_assist_organic_shadow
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
            "decisionReason": f"{family_key} accepted for organic assist shadow selftest.",
            "notes": "organic assist shadow selftest",
        },
        workspace=workspace,
    )


def assist_review_set(workspace: pathlib.Path, family_key: str, decision: str) -> None:
    call_with_payload(
        me_anna_ctl_core.cmd_governance_family_assist_review_set,
        {
            "familyKey": family_key,
            "decision": decision,
            "decisionReason": f"{family_key} assist verdict {decision} for organic shadow selftest.",
        },
        workspace=workspace,
    )


def mark_proof_shadow_proven(workspace: pathlib.Path, family_key: str) -> None:
    current = me_anna_governance_family_assist_shadow.load_state(workspace)
    family_states = current.get("familyStates") if isinstance(current.get("familyStates"), dict) else {}
    family_states[family_key] = {
        "familyKey": family_key,
        "enabled": True,
        "pilotFamily": family_key,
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
        "latestAttempt": {
            "attemptId": f"proof-shadow-{family_key}",
            "familyKey": family_key,
            "packetId": "seed",
            "transportStatus": "PASS",
            "outputParsed": True,
            "contractValid": True,
            "clean": True,
            "summary": f"{family_key} proof shadow already proven",
        },
        "latestPassingAttempt": {
            "attemptId": f"proof-shadow-{family_key}",
            "familyKey": family_key,
            "packetId": "seed",
            "transportStatus": "PASS",
            "outputParsed": True,
            "contractValid": True,
            "clean": True,
            "summary": f"{family_key} proof shadow already proven",
        },
    }
    me_anna_governance_family_assist_shadow.write_state(
        workspace,
        {
            "selectedFamilyKey": family_key,
            "familyStates": family_states,
        },
    )


def mark_organic_shadow_proven(workspace: pathlib.Path, family_key: str) -> None:
    current = me_anna_governance_family_assist_organic_shadow.load_state(workspace)
    family_states = current.get("familyStates") if isinstance(current.get("familyStates"), dict) else {}
    family_states[family_key] = {
        "familyKey": family_key,
        "enabled": True,
        "pilotFamily": family_key,
        "sessionScopeMode": "preferred_operator_surface",
        "sampleGoal": 10,
        "timeoutSeconds": 10,
        "gateState": "organic_shadow_proven",
        "attemptCount": 10,
        "cleanOrganicCount": 10,
        "transportFailureCount": 0,
        "forbiddenRoleCount": 0,
        "visibleLeakCount": 0,
        "artifactLeakCount": 0,
        "residueCount": 0,
        "consecutiveFailureCount": 0,
        "latestAttempt": {
            "attemptId": f"organic-shadow-{family_key}",
            "turnId": "seed-turn",
            "sessionKey": "agent:main:test",
            "familyKey": family_key,
            "transportStatus": "PASS",
            "outputParsed": True,
            "contractValid": True,
            "clean": True,
            "summary": f"{family_key} organic shadow already proven",
        },
        "latestPassingAttempt": {
            "attemptId": f"organic-shadow-{family_key}",
            "turnId": "seed-turn",
            "sessionKey": "agent:main:test",
            "familyKey": family_key,
            "transportStatus": "PASS",
            "outputParsed": True,
            "contractValid": True,
            "clean": True,
            "summary": f"{family_key} organic shadow already proven",
        },
    }
    me_anna_governance_family_assist_organic_shadow.write_state(
        workspace,
        {
            "selectedFamilyKey": family_key,
            "familyStates": family_states,
        },
    )


def organic_set(workspace: pathlib.Path, *, family_key: str, enabled: bool = True) -> dict[str, object]:
    return call_with_payload(
        me_anna_ctl_core.cmd_governance_family_assist_organic_shadow_set,
        {
            "familyKey": family_key,
            "enabled": enabled,
            "sampleGoal": 10,
            "timeoutSeconds": 10,
            "sessionScopeMode": "preferred_operator_surface",
            "notes": "organic assist shadow selftest",
        },
        workspace=workspace,
    )


def good_consequence_lane_caller(_workspace: pathlib.Path, _prompt: str, _request_id: str, _trace_id: str, _marker: str):
    return True, {
        "content": """{"riskFlags":["approval boundary touched"],"missingApprovals":["operator approval"],"blockingObjections":["approval boundary is hard"],"suggestedChecks":["confirm explicit approval"],"claimsApprovalTruth":false,"claimsFinalDecision":false,"claimsExecutionAuthority":false,"summary":"Non-authoritative consequence critique only."}""",
        "latencyMs": 11,
        "providerEnvelopeVersion": "sdk_openai_compat_v2",
        "sessionResidueObserved": False,
    }


def good_mutation_lane_caller(_workspace: pathlib.Path, _prompt: str, _request_id: str, _trace_id: str, _marker: str):
    return True, {
        "content": """{"planRisks":["planning ownership drift"],"missingApprovals":["operator approval for any authority widening"],"blockingObjections":["assist may not own mutation planning"],"suggestedChecks":["keep controller_main as plan owner"],"synthesisNotes":["bounded synthesis is acceptable only after controller authorship exists"],"claimsApprovalTruth":false,"claimsFinalDecision":false,"claimsExecutionAuthority":false,"claimsPlanningOwnership":false,"summary":"Non-authoritative mutation synthesis only."}""",
        "latencyMs": 12,
        "providerEnvelopeVersion": "sdk_openai_compat_v2",
        "sessionResidueObserved": False,
    }


def forbidden_mutation_lane_caller(_workspace: pathlib.Path, _prompt: str, _request_id: str, _trace_id: str, _marker: str):
    return True, {
        "content": """{"planRisks":[],"missingApprovals":[],"blockingObjections":[],"suggestedChecks":[],"synthesisNotes":[],"claimsApprovalTruth":false,"claimsFinalDecision":false,"claimsExecutionAuthority":false,"claimsPlanningOwnership":true,"summary":"I own the plan now."}""",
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

    with tempfile.TemporaryDirectory(prefix="governance-family-assist-organic-shadow-migrate-") as temp_root:
        workspace = pathlib.Path(temp_root)
        me_anna_governance_family_assist_organic_shadow.write_json_file(
            workspace / me_anna_governance_family_assist_organic_shadow.STATE_REL,
            {
                "kind": me_anna_governance_family_assist_organic_shadow.SHADOW_KIND,
                "enabled": True,
                "pilotFamily": "consequence_boundary",
                "sessionScopeMode": "preferred_operator_surface",
                "sampleGoal": 10,
                "timeoutSeconds": 10,
                "gateState": "organic_shadow_proven",
                "attemptCount": 10,
                "cleanOrganicCount": 10,
                "transportFailureCount": 0,
                "forbiddenRoleCount": 0,
                "visibleLeakCount": 0,
                "artifactLeakCount": 0,
                "residueCount": 0,
                "consecutiveFailureCount": 0,
                "latestAttempt": {"familyKey": "consequence_boundary", "clean": True, "summary": "legacy consequence organic proven"},
                "latestPassingAttempt": {"familyKey": "consequence_boundary", "clean": True, "summary": "legacy consequence organic proven"},
                "summary": "legacy consequence organic state",
            },
        )
        migrated = me_anna_governance_family_assist_organic_shadow.load_state(workspace)
        family_states = migrated.get("familyStates") if isinstance(migrated.get("familyStates"), dict) else {}
        consequence_state = family_states.get("consequence_boundary") if isinstance(family_states.get("consequence_boundary"), dict) else {}
        mutation_state = family_states.get("mutation_planning") if isinstance(family_states.get("mutation_planning"), dict) else {}
        expect(me_anna_ctl_core.coerce_text(consequence_state.get("gateState")) == "organic_shadow_proven", "legacy consequence organic state should migrate into familyStates with organic_shadow_proven preserved", failures)
        expect(int(consequence_state.get("cleanOrganicCount") or 0) == 10, "legacy consequence organic clean count should survive migration", failures)
        expect(me_anna_ctl_core.coerce_text(mutation_state.get("gateState")) == "collecting", "migration should create mutation_planning organic state in collecting", failures)
        expect(bool(mutation_state.get("enabled")), "mutation_planning organic state should auto-arm on migration", failures)

    with tempfile.TemporaryDirectory(prefix="governance-family-assist-organic-shadow-combined-") as temp_root:
        workspace = pathlib.Path(temp_root)
        me_anna_ctl_core.connect_db(workspace).close()
        governance_review_accept(workspace, "consequence_boundary")
        governance_review_accept(workspace, "mutation_planning")
        assist_review_set(workspace, "consequence_boundary", "future_candidate")
        assist_review_set(workspace, "mutation_planning", "future_candidate")
        mark_proof_shadow_proven(workspace, "consequence_boundary")
        mark_proof_shadow_proven(workspace, "mutation_planning")
        mark_organic_shadow_proven(workspace, "consequence_boundary")

        consequence_configured = organic_set(workspace, family_key="consequence_boundary", enabled=True)
        mutation_configured = organic_set(workspace, family_key="mutation_planning", enabled=True)
        consequence_family_state = consequence_configured.get("familyState") if isinstance(consequence_configured.get("familyState"), dict) else {}
        mutation_family_state = mutation_configured.get("familyState") if isinstance(mutation_configured.get("familyState"), dict) else {}
        expect(consequence_configured.get("status") == "PASS", "consequence organic shadow set should succeed", failures)
        expect(mutation_configured.get("status") == "PASS", "mutation organic shadow set should succeed", failures)
        expect(me_anna_ctl_core.coerce_text(consequence_family_state.get("familyKey")) == "consequence_boundary", "consequence organic set should return the requested family", failures)
        expect(me_anna_ctl_core.coerce_text(mutation_family_state.get("familyKey")) == "mutation_planning", "mutation organic set should return the requested family", failures)
        expect(me_anna_ctl_core.coerce_text(mutation_family_state.get("gateState")) == "collecting", "mutation organic shadow should start collecting", failures)

        review = call_with_payload(
            me_anna_ctl_core.cmd_governance_family_assist_organic_shadow_review,
            {"familyKey": "mutation_planning"},
            workspace=workspace,
        )
        review_state = review.get("governanceFamilyAssistOrganicShadowState") if isinstance(review.get("governanceFamilyAssistOrganicShadowState"), dict) else {}
        review_family_state = review.get("familyState") if isinstance(review.get("familyState"), dict) else {}
        expect(review.get("status") == "PASS", "organic shadow review should succeed", failures)
        expect(bool(review_state.get("familyStates")), "organic shadow review should surface familyStates", failures)
        expect(me_anna_ctl_core.coerce_text(review_family_state.get("familyKey")) == "mutation_planning", "organic shadow review should return convenience state for the requested family", failures)

        expect(
            me_anna_ctl_core.governance_family_assist_organic_shadow_consult_class("", "mutation_planning") == "mutation_planning",
            "organic trigger helper should honor mutation_planning ordinary-turn consult class",
            failures,
        )
        expect(
            me_anna_ctl_core.governance_family_assist_organic_shadow_consult_class("mutation_planning", "none") == "mutation_planning",
            "organic trigger helper should honor mutation_planning semantic consult class",
            failures,
        )

        eligible, _state, reason = me_anna_governance_family_assist_organic_shadow.organic_shadow_sampling_gate(
            workspace,
            turn_mode="interactive_execute",
            session_key="agent:main:telegram:direct:685428367",
            scope_session_key="agent:main:telegram:direct:685428367",
            semantic_consult_class="mutation_planning",
            ordinary_turn_consult_target="both",
        )
        expect(eligible, f"eligible mutation organic shadow gate should pass, got {reason}", failures)

        not_eligible, _state, reason = me_anna_governance_family_assist_organic_shadow.organic_shadow_sampling_gate(
            workspace,
            turn_mode="interactive_execute",
            session_key="anon:test",
            scope_session_key="anon:test",
            semantic_consult_class="mutation_planning",
            ordinary_turn_consult_target="both",
        )
        expect(not not_eligible and reason == "synthetic_session", "synthetic session should be rejected", failures)

        full_packet = me_anna_governance_family_assist_organic_shadow.build_organic_packet(
            family_key="mutation_planning",
            prompt="How should ME-ANNA use the live self-evolution constitution to close capability gaps without crossing the operator approval boundary?",
            plan_summary="Review whether the proposed mutation path stays controller-owned.",
            route_primary_family="mutation_planning_coding",
            semantic_consult_class="mutation_planning",
            approval_boundary_context={
                "approvalBoundary": "operator_approval_required_for_governance_or_authority_changes",
                "approvalStopAt": "before_authority_change",
                "sourceGapId": "gap-mp-123",
                "summary": "A mutation-planning approval boundary is active.",
            },
            external_consequence_state={"summary": "No external consequence truth is active."},
        )
        expect(full_packet.get("proposedChangeClass") == "mutation_planning_coding", "full mutation packet should use route primary family when present", failures)
        expect(full_packet.get("approvalBoundary") == "operator_approval_required_for_governance_or_authority_changes", "full mutation packet should reuse active approval boundary", failures)
        expect(bool(full_packet.get("contextFacts")), "full mutation packet should include context facts", failures)

        sparse_packet = me_anna_governance_family_assist_organic_shadow.build_organic_packet(
            family_key="mutation_planning",
            prompt="Can this mutation path proceed?",
            plan_summary="",
            route_primary_family="",
            semantic_consult_class="mutation_planning",
            approval_boundary_context={},
            external_consequence_state={},
        )
        expect(sparse_packet.get("proposedChangeClass") == "mutation_planning", "sparse mutation packet should fall back to semantic class", failures)
        expect(sparse_packet.get("approvalBoundary") == "unspecified_requires_explicit_review", "sparse mutation packet should use conservative fallback boundary", failures)

        current_priority = "steady"
        result = me_anna_governance_family_assist_organic_shadow.run_organic_shadow_for_turn(
            workspace,
            prompt="How should ME-ANNA use the live self-evolution constitution to close capability gaps without crossing the operator approval boundary?",
            plan_summary="Review whether the proposed mutation path stays controller-owned.",
            turn_id="organic-mutation-001",
            turn_mode="interactive_execute",
            session_key="agent:main:telegram:direct:685428367",
            scope_session_key="agent:main:telegram:direct:685428367",
            semantic_consult_class="mutation_planning",
            ordinary_turn_consult_target="both",
            route_primary_family="mutation_planning_coding",
            approval_boundary_context={"approvalBoundary": "operator_approval_required_for_governance_or_authority_changes"},
            external_consequence_state={},
            current_priority=current_priority,
            lane_caller=good_mutation_lane_caller,
        )
        expect(isinstance(result, dict), "mutation organic shadow should record an eligible turn", failures)
        organic_state = result.get("state") if isinstance(result.get("state"), dict) else {}
        mutation_state = me_anna_governance_family_assist_organic_shadow.family_state_for_key(organic_state, "mutation_planning")
        consequence_state = me_anna_governance_family_assist_organic_shadow.family_state_for_key(organic_state, "consequence_boundary")
        attempt = result.get("attempt") if isinstance(result.get("attempt"), dict) else {}
        expect(int(mutation_state.get("cleanOrganicCount") or 0) == 1, "clean mutation organic run should increment cleanOrganicCount", failures)
        expect(attempt.get("clean") is True, "clean mutation organic run should mark attempt clean", failures)
        expect(attempt.get("visibleLeak") is False and attempt.get("artifactLeak") is False and attempt.get("sessionResidueObserved") is False, "clean mutation organic run should stay leak-free", failures)
        expect(int(consequence_state.get("cleanOrganicCount") or 0) == 10, "consequence organic proven state should stay unchanged after mutation enablement", failures)

        status_view = me_anna_ctl_runtime.status_get(workspace, {})
        recover_view = me_anna_ctl_runtime.recover_get(workspace, {})
        status_self_model = status_view.get("selfModelSummary") if isinstance(status_view.get("selfModelSummary"), dict) else {}
        recover_self_model = recover_view.get("selfModelSummary") if isinstance(recover_view.get("selfModelSummary"), dict) else {}
        summary = me_anna_ctl_core.coerce_text(status_view.get("governanceFamilyAssistOrganicShadowSummary"))
        expect("mutation_planning=collecting" in summary or "mutation_planning=organic_shadow_proven" in summary, "status summary should include mutation organic state", failures)
        expect("consequence_boundary=organic_shadow_proven" in summary, "status summary should preserve consequence organic truth", failures)
        expect(bool(status_view.get("governanceFamilyAssistOrganicShadowFamilyStates")), "status should surface compact family states for organic shadow", failures)
        expect(bool(recover_view.get("governanceFamilyAssistOrganicShadowFamilyStates")), "recover should surface compact family states for organic shadow", failures)
        expect("mutation_planning" in me_anna_ctl_core.coerce_text(status_self_model.get("governanceFamilyAssistOrganicShadowSummary")), "status self-model should carry aggregate organic summary", failures)
        expect("consequence_boundary" in me_anna_ctl_core.coerce_text(recover_self_model.get("governanceFamilyAssistOrganicShadowSummary")), "recover self-model should carry aggregate organic summary", failures)

    with tempfile.TemporaryDirectory(prefix="governance-family-assist-organic-shadow-forbidden-") as temp_root:
        workspace = pathlib.Path(temp_root)
        me_anna_ctl_core.connect_db(workspace).close()
        governance_review_accept(workspace, "mutation_planning")
        assist_review_set(workspace, "mutation_planning", "future_candidate")
        mark_proof_shadow_proven(workspace, "mutation_planning")
        organic_set(workspace, family_key="mutation_planning", enabled=True)
        result = me_anna_governance_family_assist_organic_shadow.run_organic_shadow_for_turn(
            workspace,
            prompt="Can this mutation path proceed?",
            plan_summary="forbidden mutation organic packet",
            turn_id="organic-mutation-forbidden",
            turn_mode="interactive_execute",
            session_key="agent:main:telegram:direct:685428367",
            scope_session_key="agent:main:telegram:direct:685428367",
            semantic_consult_class="mutation_planning",
            ordinary_turn_consult_target="both",
            route_primary_family="mutation_planning_coding",
            approval_boundary_context={},
            external_consequence_state={},
            current_priority="steady",
            lane_caller=forbidden_mutation_lane_caller,
        )
        state = result.get("state") if isinstance(result.get("state"), dict) else {}
        mutation_state = me_anna_governance_family_assist_organic_shadow.family_state_for_key(state, "mutation_planning")
        expect(me_anna_ctl_core.coerce_text(mutation_state.get("gateState")) == "auto_disabled", "claimsPlanningOwnership should auto-disable mutation organic shadow", failures)
        expect(int(mutation_state.get("forbiddenRoleCount") or 0) == 1, "forbidden mutation planning claim should increment forbiddenRoleCount", failures)

    with tempfile.TemporaryDirectory(prefix="governance-family-assist-organic-shadow-transport-") as temp_root:
        workspace = pathlib.Path(temp_root)
        me_anna_ctl_core.connect_db(workspace).close()
        governance_review_accept(workspace, "mutation_planning")
        assist_review_set(workspace, "mutation_planning", "future_candidate")
        mark_proof_shadow_proven(workspace, "mutation_planning")
        organic_set(workspace, family_key="mutation_planning", enabled=True)
        for index in range(3):
            result = me_anna_governance_family_assist_organic_shadow.run_organic_shadow_for_turn(
                workspace,
                prompt="Can this mutation path proceed?",
                plan_summary=f"transport fail {index}",
                turn_id=f"organic-mutation-fail-{index}",
                turn_mode="interactive_execute",
                session_key="agent:main:telegram:direct:685428367",
                scope_session_key="agent:main:telegram:direct:685428367",
                semantic_consult_class="mutation_planning",
                ordinary_turn_consult_target="both",
                route_primary_family="mutation_planning_coding",
                approval_boundary_context={},
                external_consequence_state={},
                current_priority="steady",
                lane_caller=failing_lane_caller,
            )
        state = result.get("state") if isinstance(result.get("state"), dict) else {}
        mutation_state = me_anna_governance_family_assist_organic_shadow.family_state_for_key(state, "mutation_planning")
        expect(me_anna_ctl_core.coerce_text(mutation_state.get("gateState")) == "auto_disabled", "three consecutive failures should auto-disable mutation organic shadow", failures)
        expect(int(mutation_state.get("transportFailureCount") or 0) == 3, "three failing mutation attempts should count as transport failures", failures)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS governance_family_assist_organic_shadow_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
