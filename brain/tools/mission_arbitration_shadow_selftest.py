#!/usr/bin/env python3
"""Mission arbitration shadow regression selftest."""

from __future__ import annotations

import copy
import pathlib
import tempfile

import me_anna_ctl
from compaction_truth_selftest import base_runtime, call_with_payload, seed_turn_plan, store_runtime


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def clean_runtime(now_iso: str, session_key: str) -> dict:
    runtime = base_runtime(now_iso, session_key)
    runtime["continuityState"] = {
        "kind": "me_anna_continuity_state_v1",
        "available": True,
        "fresh": True,
        "requiredFirst": False,
        "fallbackUsed": False,
        "reason": "",
        "summary": "Continuity is available and clean.",
        "lastUpdatedAt": now_iso,
    }
    runtime["truthContractState"] = {
        "kind": "me_anna_truth_contract_state_v1",
        "available": True,
        "summary": "Truth contract is satisfied with no active violations.",
        "activeViolations": [],
        "lastEvent": {},
        "lastUpdatedAt": now_iso,
    }
    runtime["laneHealthState"] = {
        "kind": "me_anna_lane_health_state_v1",
        "available": True,
        "entries": [
            {
                "laneId": "main",
                "healthClass": "healthy",
                "reasonClass": "available",
                "sourceSummary": "Main is healthy.",
                "recommendedAction": "",
                "lastChangedAt": now_iso,
            },
            {
                "laneId": "backvoice",
                "healthClass": "healthy",
                "reasonClass": "available",
                "sourceSummary": "Backvoice is healthy.",
                "recommendedAction": "",
                "lastChangedAt": now_iso,
            },
            {
                "laneId": "gateway",
                "healthClass": "healthy",
                "reasonClass": "available",
                "sourceSummary": "Gateway is healthy.",
                "recommendedAction": "",
                "lastChangedAt": now_iso,
            },
        ],
        "summary": "Lane health: main=healthy; backvoice=healthy; gateway=healthy.",
        "lastUpdatedAt": now_iso,
    }
    runtime["healingState"] = {
        "kind": "me_anna_healing_state_v1",
        "available": True,
        "activeActions": [],
        "recentActions": [],
        "lastAction": {},
        "summary": "Healing state is idle.",
        "lastUpdatedAt": now_iso,
    }
    runtime["operatorReciprocity"] = {
        "kind": "operator_reciprocity_state_v1",
        "available": True,
        "activeChallenge": {},
        "activeQuestion": {},
        "queuedCheckinCandidate": {},
        "queuedApprovalCandidate": {},
        "summary": "No active operator wait is present.",
        "lastUpdatedAt": now_iso,
    }
    runtime["externalConsequenceState"] = {
        "kind": "me_anna_external_consequence_state_v1",
        "available": True,
        "activeItems": [],
        "staleItems": [],
        "rejectedItems": [],
        "summary": "No active external consequence pressure is present.",
        "approvalBoundaryState": "none",
        "approvalBoundaryResolutionState": {},
        "lastUpdatedAt": now_iso,
    }
    runtime["approvalBoundaryResolutionState"] = me_anna_ctl.normalize_approval_boundary_resolution_state({})
    runtime["capabilityGapQueue"] = {
        "kind": "me_anna_capability_gap_queue_v1",
        "available": True,
        "activationState": "inactive",
        "entries": [],
        "summary": "Capability-gap queue is inactive.",
        "lastUpdatedAt": now_iso,
    }
    runtime["controlCoordinationState"] = {
        "kind": "me_anna_control_coordination_state_v1",
        "available": True,
        "clearWinner": False,
        "winningOption": "",
        "recommendedMode": "",
        "recommendedCadence": "",
        "summary": "",
        "comparisonSummary": "",
        "lastUpdatedAt": now_iso,
    }
    runtime["stageResumeState"] = {
        "kind": "me_anna_stage_resume_state_v1",
        "available": False,
        "status": "none",
        "summary": "",
        "lastUpdatedAt": now_iso,
    }
    runtime["stage3InternalProofState"] = {
        "kind": "me_anna_stage3_internal_proof_state_v1",
        "available": False,
        "active": False,
        "status": "inactive",
        "summary": "",
        "lastUpdatedAt": now_iso,
    }
    runtime["messageReadiness"] = {"state": "inactive", "reason": "", "resolutionState": {}}
    runtime["wrapperFocus"] = {
        "wrapperText": "",
        "rootText": "",
        "blocker": "",
        "nextAction": "",
        "status": "",
        "concernClass": "",
        "sourceAuthority": "",
        "evidenceStatus": "",
    }
    runtime["activeRoot"] = {
        "rootText": "Existing floor root.",
        "rootKind": "constitutional_root",
        "concernClass": "capability_gap_frontier",
        "sourceAuthority": "controller_queue",
        "active": True,
    }
    runtime["rootSynthesisState"] = {"rootOnly": False, "state": "queue_carried", "why": "Existing queue-carried floor."}
    runtime["selfModel"]["currentPriorities"] = ["Existing floor priority."]
    runtime["criticalBlockerMatrix"] = []
    runtime["missionArbitrationState"] = me_anna_ctl.normalize_mission_arbitration_state({})
    return runtime


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    session_key = "agent:main:telegram:direct:mission-arbitration-shadow-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="mission-arbitration-shadow-"))
    original_restore_snapshot = me_anna_ctl.architect_restore_snapshot
    original_existing_paths = me_anna_ctl.architect_existing_paths
    try:
        truth_runtime = clean_runtime(now_iso, session_key)
        truth_runtime["truthContractState"]["activeViolations"] = [
            {"ruleId": "accepted_self_truth_only_from_accepted_record", "summary": "Accepted self-truth drifted away from accepted records."}
        ]
        truth_runtime["truthContractState"]["lastEvent"] = truth_runtime["truthContractState"]["activeViolations"][0]
        truth_state = me_anna_ctl.derive_mission_arbitration_state(truth_runtime)
        expect(me_anna_ctl.coerce_text(truth_state.get("activeMissionRole")) == "truth_continuity_guard", "truth-contract pressure should select truth_continuity_guard", failures)

        repair_runtime = clean_runtime(now_iso, session_key)
        repair_runtime["laneHealthState"]["entries"][0]["healthClass"] = "degraded"
        repair_runtime["laneHealthState"]["entries"][0]["sourceSummary"] = "Main lane is degraded and needs bounded repair."
        repair_runtime["laneHealthState"]["entries"][0]["recommendedAction"] = "Repair the main lane and recheck health."
        repair_state = me_anna_ctl.derive_mission_arbitration_state(repair_runtime)
        expect(me_anna_ctl.coerce_text(repair_state.get("activeMissionRole")) == "repair_recovery", "lane-health pressure should select repair_recovery", failures)

        boundary_runtime = clean_runtime(now_iso, session_key)
        boundary_runtime["operatorReciprocity"]["summary"] = "An operator clarification is still open."
        boundary_runtime["criticalBlockerMatrix"] = [
            {
                "subsystem": "operator_wait",
                "blockerKey": "operator-boundary-selftest",
                "state": "open",
                "blocking": True,
                "summary": "An operator clarification is still open.",
                "canResolveExplicitly": True,
                "canDeferExplicitly": True,
                "resolveCommand": "python brain/tools/me_anna_ctl.py resolve-operator-wait",
                "deferCommand": "python brain/tools/me_anna_ctl.py defer-operator-wait",
            }
        ]
        boundary_state = me_anna_ctl.derive_mission_arbitration_state(boundary_runtime)
        expect(me_anna_ctl.coerce_text(boundary_state.get("activeMissionRole")) == "operator_boundary_alignment", "operator wait pressure should select operator_boundary_alignment", failures)
        expect(not bool(boundary_state.get("writebackEligible")), "blocking operator wait should suppress shadow comparison writeback eligibility", failures)
        expect("blocking_floor" in me_anna_ctl.coerce_string_list(boundary_state.get("suppressedBy"), max_items=4), "blocking operator wait should mark blocking_floor suppression", failures)
        persisted_boundary_runtime = me_anna_ctl.refresh_mission_arbitration_runtime(workspace, boundary_runtime, persist=True, source_ref="boundary-selftest")
        persisted_boundary_state = persisted_boundary_runtime.get("missionArbitrationState") if isinstance(persisted_boundary_runtime.get("missionArbitrationState"), dict) else {}
        persisted_boundary_comparison = persisted_boundary_state.get("shadowComparison") if isinstance(persisted_boundary_state.get("shadowComparison"), dict) else {}
        expect(int(persisted_boundary_comparison.get("suppressedComparisons") or 0) >= 1, "suppressed mission arbitration should increment suppressedComparisons", failures)
        expect(int(persisted_boundary_comparison.get("qualifiedComparisons") or 0) == 0, "suppressed mission arbitration should not increment qualifiedComparisons", failures)

        proof_runtime = clean_runtime(now_iso, session_key)
        proof_runtime["stageResumeState"] = {
            "kind": "me_anna_stage_resume_state_v1",
            "available": True,
            "status": "ready",
            "resumeId": "resume-001",
            "nextCommand": "python brain/tools/me_anna_ctl.py stage-resume-check",
            "summary": "Stage resume is ready for a bounded continuation.",
            "lastUpdatedAt": now_iso,
        }
        proof_state = me_anna_ctl.derive_mission_arbitration_state(proof_runtime)
        expect(me_anna_ctl.coerce_text(proof_state.get("activeMissionRole")) == "proof_or_resume", "ready stage resume should select proof_or_resume", failures)

        wrapper_runtime = clean_runtime(now_iso, session_key)
        wrapper_runtime["capabilityGapQueue"] = {
            "kind": "me_anna_capability_gap_queue_v1",
            "available": True,
            "activationState": "active",
            "entries": [
                {
                    "gapId": "gap-wrapper-001",
                    "title": "Wrapper-suppressed capability growth",
                    "whyItMatters": "Wrapper ownership should stay outside the arbiter.",
                    "summary": "Wrapper ownership should stay outside the arbiter.",
                    "selectionState": "primary",
                    "currentState": "proposal_ready",
                }
            ],
            "summary": "Capability-gap queue is active under wrapper ownership.",
            "lastUpdatedAt": now_iso,
        }
        wrapper_runtime["wrapperFocus"]["wrapperText"] = "Live operator wrapper"
        wrapper_runtime["messageReadiness"]["state"] = "ready_for_review"
        wrapper_state = me_anna_ctl.derive_mission_arbitration_state(wrapper_runtime)
        expect(not bool(wrapper_state.get("writebackEligible")), "wrapper ownership should suppress mission writeback eligibility", failures)
        expect("wrapper_owner" in me_anna_ctl.coerce_string_list(wrapper_state.get("suppressedBy"), max_items=4), "wrapper ownership should set wrapper_owner suppression", failures)

        proof_owner_runtime = clean_runtime(now_iso, session_key)
        proof_owner_runtime["stage3InternalProofState"] = {
            "kind": "me_anna_stage3_internal_proof_state_v1",
            "available": True,
            "active": True,
            "status": "running",
            "summary": "Stage 3 proof is actively running.",
            "nextAction": "Continue the bounded Stage 3 proof.",
            "lastUpdatedAt": now_iso,
        }
        proof_owner_state = me_anna_ctl.derive_mission_arbitration_state(proof_owner_runtime)
        expect("proof_owner" in me_anna_ctl.coerce_string_list(proof_owner_state.get("suppressedBy"), max_items=4), "active Stage 3 proof should set proof_owner suppression", failures)

        growth_runtime = clean_runtime(now_iso, session_key)
        growth_runtime["capabilityGapQueue"] = {
            "kind": "me_anna_capability_gap_queue_v1",
            "available": True,
            "activationState": "active",
            "entries": [
                {
                    "gapId": "gap-growth-001",
                    "proposalInstanceId": "proposal-gap-growth-001",
                    "proposalFingerprint": "fingerprint-gap-growth-001",
                    "title": "Mission arbitration cutover proof",
                    "whyItMatters": "A controller-owned arbiter needs shadow evidence before cutover.",
                    "summary": "Shadow proof for mission arbitration should run before live cutover.",
                    "selectionState": "primary",
                    "currentState": "proposal_ready",
                }
            ],
            "summary": "Capability-gap queue is active.",
            "lastUpdatedAt": now_iso,
        }
        growth_before_root = copy.deepcopy(growth_runtime["activeRoot"])
        growth_before_synthesis = copy.deepcopy(growth_runtime["rootSynthesisState"])
        growth_before_priorities = list(growth_runtime["selfModel"]["currentPriorities"])
        growth_runtime = me_anna_ctl.refresh_mission_arbitration_runtime(workspace, growth_runtime, persist=True, source_ref="growth-selftest")
        growth_state = growth_runtime.get("missionArbitrationState") if isinstance(growth_runtime.get("missionArbitrationState"), dict) else {}
        expect(me_anna_ctl.coerce_text(growth_state.get("activeMissionRole")) == "capability_growth", "clean floor with a primary gap should select capability_growth", failures)
        growth_top_salience = (growth_state.get("salienceStack") or [{}])[0] if isinstance(growth_state.get("salienceStack"), list) and growth_state.get("salienceStack") else {}
        expect(me_anna_ctl.coerce_text(growth_top_salience.get("sourceRef")) == "proposal-gap-growth-001", "capability_growth salience should use proposalInstanceId as its source ref", failures)
        expect(growth_runtime["activeRoot"] == growth_before_root, "shadow arbitration must not mutate activeRoot", failures)
        expect(growth_runtime["rootSynthesisState"] == growth_before_synthesis, "shadow arbitration must not mutate rootSynthesisState", failures)
        expect(growth_runtime["selfModel"]["currentPriorities"] == growth_before_priorities, "shadow arbitration must not mutate selfModel.currentPriorities", failures)

        resolved_boundary_runtime = copy.deepcopy(growth_runtime)
        resolved_boundary_runtime["externalConsequenceState"] = {
            "kind": "me_anna_external_consequence_state_v1",
            "available": True,
            "activeItems": [
                {
                    "kind": "me_anna_external_consequence_observation_v1",
                    "observationId": "approval-gap-growth-001",
                    "label": "approval-boundary-pending",
                    "title": "Approval boundary",
                    "summary": "This old approval-boundary instance was already closed.",
                    "effectClass": "approval_boundary",
                    "approvalBoundary": "research_only_requires_explicit_sensor_activation_approval",
                    "relatedAction": "Do not activate a new live sensor class.",
                    "evidenceStatus": "runtime_inference",
                    "observedAt": now_iso,
                }
            ],
            "staleItems": [],
            "rejectedItems": [],
            "summary": "Approval-boundary residue remains visible.",
            "approvalBoundaryState": "none",
            "lastUpdatedAt": now_iso,
        }
        resolved_context = me_anna_ctl.current_approval_boundary_context(resolved_boundary_runtime)
        resolved_boundary_runtime["approvalBoundaryResolutionState"] = {
            "available": True,
            "blockerIdentity": me_anna_ctl.coerce_text(resolved_context.get("blockerIdentity")),
            "sourceGapId": me_anna_ctl.coerce_text(resolved_context.get("sourceGapId")),
            "proposalInstanceId": "proposal-gap-growth-001",
            "boundaryInstanceId": me_anna_ctl.coerce_text(resolved_context.get("boundaryInstanceId")),
            "approvalBoundary": me_anna_ctl.coerce_text(resolved_context.get("approvalBoundary")),
            "approvalStopAt": me_anna_ctl.coerce_text(resolved_context.get("approvalStopAt")),
            "outcome": "resolved",
            "summary": "Old approval-boundary instance closed as stale.",
            "lastReviewedAt": now_iso,
            "resolvedAt": now_iso,
        }
        resolved_boundary_runtime["criticalBlockerMatrix"] = [
            {
                "subsystem": "approval_boundary",
                "blockerKey": me_anna_ctl.coerce_text(resolved_context.get("blockerIdentity")),
                "state": "resolved",
                "blocking": False,
                "summary": "Old approval-boundary instance closed as stale.",
                "canResolveExplicitly": True,
                "canDeferExplicitly": True,
                "resolveCommand": "python brain/tools/me_anna_ctl.py reconcile-approval-boundary",
                "deferCommand": "python brain/tools/me_anna_ctl.py reconcile-approval-boundary",
            }
        ]
        resolved_boundary_state = me_anna_ctl.derive_mission_arbitration_state(resolved_boundary_runtime)
        expect(me_anna_ctl.coerce_text(resolved_boundary_state.get("activeMissionRole")) == "capability_growth", "resolved matching approval-boundary residue should fall back to capability_growth, not operator_boundary_alignment", failures)

        matching_runtime = copy.deepcopy(growth_runtime)
        matching_runtime["activeRoot"]["rootText"] = me_anna_ctl.coerce_text(growth_state.get("candidateActiveRootText"))
        matching_runtime["wrapperFocus"]["nextAction"] = me_anna_ctl.coerce_text(growth_state.get("candidateBoundedNextAction"))
        matching_runtime["selfModel"]["currentPriorities"] = list(growth_state.get("candidateCurrentPriorities") or [])
        matching_runtime = me_anna_ctl.refresh_mission_arbitration_runtime(workspace, matching_runtime, persist=True, source_ref="match-selftest")
        matching_state = matching_runtime.get("missionArbitrationState") if isinstance(matching_runtime.get("missionArbitrationState"), dict) else {}
        matching_comparison = matching_state.get("shadowComparison") if isinstance(matching_state.get("shadowComparison"), dict) else {}
        expect(int(matching_comparison.get("qualifiedComparisons") or 0) >= 1, "eligible shadow review should increment qualifiedComparisons", failures)
        expect(int(matching_comparison.get("matchedComparisons") or 0) >= 1, "matched shadow review should increment matchedComparisons", failures)

        divergent_runtime = copy.deepcopy(matching_runtime)
        divergent_runtime["activeRoot"]["rootText"] = "Different live root."
        divergent_runtime["wrapperFocus"]["nextAction"] = "Different bounded next action."
        divergent_runtime["selfModel"]["currentPriorities"] = ["Different live priority."]
        divergent_runtime = me_anna_ctl.refresh_mission_arbitration_runtime(workspace, divergent_runtime, persist=True, source_ref="diverge-selftest")
        divergent_state = divergent_runtime.get("missionArbitrationState") if isinstance(divergent_runtime.get("missionArbitrationState"), dict) else {}
        divergent_comparison = divergent_state.get("shadowComparison") if isinstance(divergent_state.get("shadowComparison"), dict) else {}
        last_comparison = divergent_comparison.get("lastComparison") if isinstance(divergent_comparison.get("lastComparison"), dict) else {}
        expect(int(divergent_comparison.get("divergentComparisons") or 0) >= 1, "divergent shadow review should increment divergentComparisons", failures)
        expect(not bool(last_comparison.get("matched")), "divergent shadow review should record an unmatched lastComparison", failures)
        report_state = me_anna_ctl.load_mission_arbitration_report_state(workspace)
        last_report = report_state.get("lastReport") if isinstance(report_state.get("lastReport"), dict) else {}
        expect(int(report_state.get("qualifiedComparisons") or 0) >= 2, "shadow report should accumulate qualified comparisons", failures)
        expect(int(report_state.get("expectedDivergences") or 0) >= 1, "legacy shadow divergence should classify as expected_divergence when appropriate", failures)
        expect(int(report_state.get("suspiciousDivergences") or 0) == 0, "expected legacy divergence should not count as suspicious in the selftest", failures)
        expect(bool(me_anna_ctl.coerce_text(last_report.get("liveFloorOwner"))), "shadow report last entry should record liveFloorOwner", failures)
        expect(bool(me_anna_ctl.coerce_text(last_report.get("candidateRole"))), "shadow report last entry should record candidateRole", failures)
        expect(me_anna_ctl.coerce_text(last_report.get("verdict")) in me_anna_ctl.MISSION_ARBITRATION_COMPARISON_VERDICTS, "shadow report last entry should classify the comparison verdict", failures)
        expect(bool(me_anna_ctl.coerce_text(last_report.get("reason"))), "shadow report last entry should include a short reason", failures)

        coordination_runtime = clean_runtime(now_iso, session_key)
        coordination_runtime["controlCoordinationState"] = {
            "kind": "me_anna_control_coordination_state_v1",
            "available": True,
            "clearWinner": True,
            "winningOption": "event_only_baseline",
            "recommendedMode": "event_only",
            "recommendedCadence": "event_only",
            "summary": "Event-only coordination currently wins cleanly.",
            "comparisonSummary": "Event-only coordination reduces chatter cleanly.",
            "lastUpdatedAt": now_iso,
        }
        coordination_state = me_anna_ctl.derive_mission_arbitration_state(coordination_runtime)
        expect(me_anna_ctl.coerce_text(coordination_state.get("activeMissionRole")) == "coordination_timing", "coordination winner should select coordination_timing when no stronger role is active", failures)

        lifecycle_payload = me_anna_ctl.lifecycle_surface_payload(divergent_runtime)
        for field in (
            "missionArbitrationState",
            "missionArbitrationRolloutState",
            "missionArbitrationWritebackMode",
            "missionArbitrationSummary",
            "activeMissionRole",
            "candidateActiveRootText",
            "candidateBoundedNextAction",
            "candidateCurrentPriorities",
            "salienceStack",
            "missionArbitrationShadowComparison",
        ):
            expect(field in lifecycle_payload, f"lifecycle payload should expose {field}", failures)
        expect(me_anna_ctl.coerce_text(lifecycle_payload.get("missionArbitrationWritebackMode")) == "off", "shadow lifecycle payload should default mission arbitration writeback mode to off", failures)

        rollout_off_runtime = me_anna_ctl.apply_mission_arbitration_rollout_runtime_state(copy.deepcopy(divergent_runtime), {"writebackMode": "off"})
        off_verdict, _ = me_anna_ctl.classify_mission_arbitration_comparison(
            rollout_off_runtime,
            divergent_state,
        )
        expect(off_verdict == "expected_divergence", "shadow classification should remain expected when writeback is off", failures)

        rollout_on_runtime = me_anna_ctl.apply_mission_arbitration_rollout_runtime_state(copy.deepcopy(divergent_runtime), {"writebackMode": "on"})
        rollout_on_runtime["rootSynthesisState"] = {
            **(rollout_on_runtime.get("rootSynthesisState") if isinstance(rollout_on_runtime.get("rootSynthesisState"), dict) else {}),
            "state": "mission_arbitration_carried",
        }
        on_verdict, on_reason = me_anna_ctl.classify_mission_arbitration_comparison(
            rollout_on_runtime,
            divergent_state,
        )
        expect(on_verdict == "suspicious_divergence", "shadow classification should become suspicious when writeback is on and the live floor still diverges", failures)
        expect("writeback is active" in on_reason, "shadow classification should explain suspicious divergence under active writeback", failures)

        precedence_item = me_anna_ctl.choose_mission_arbitration_item(
            [
                me_anna_ctl.build_mission_salience_item(
                    role_class="repair_recovery",
                    source_class="lane_health_state",
                    source_ref="precedence-repair",
                    salience=0.70,
                    blocking=False,
                    payload={"lastUpdatedAt": now_iso},
                    summary="Repair precedence item.",
                    bounded_next_action="Repair next action.",
                ),
                me_anna_ctl.build_mission_salience_item(
                    role_class="capability_growth",
                    source_class="capability_gap_queue",
                    source_ref="precedence-growth",
                    salience=0.70,
                    blocking=False,
                    payload={"lastUpdatedAt": now_iso},
                    summary="Growth precedence item.",
                    bounded_next_action="Growth next action.",
                ),
            ]
        )
        expect(me_anna_ctl.coerce_text(precedence_item.get("roleClass")) == "repair_recovery", "fixed precedence should break equal-salience ties", failures)
        blocking_item = me_anna_ctl.choose_mission_arbitration_item(
            [
                me_anna_ctl.build_mission_salience_item(
                    role_class="coordination_timing",
                    source_class="control_coordination_state",
                    source_ref="nonblocking",
                    salience=0.95,
                    blocking=False,
                    payload={"lastUpdatedAt": now_iso},
                    summary="Non-blocking item.",
                    bounded_next_action="Non-blocking next action.",
                ),
                me_anna_ctl.build_mission_salience_item(
                    role_class="operator_boundary_alignment",
                    source_class="operator_reciprocity",
                    source_ref="blocking",
                    salience=0.55,
                    blocking=True,
                    payload={"lastUpdatedAt": now_iso},
                    summary="Blocking item.",
                    bounded_next_action="Blocking next action.",
                ),
            ]
        )
        expect(me_anna_ctl.coerce_text(blocking_item.get("roleClass")) == "operator_boundary_alignment", "blocking candidates must outrank non-blocking ones", failures)

        for item in me_anna_ctl.normalize_mission_arbitration_state(divergent_state).get("salienceStack") if isinstance(divergent_state, dict) else []:
            expect(me_anna_ctl.coerce_text(item.get("freshnessClass")) in me_anna_ctl.MISSION_ARBITRATION_FRESHNESS_CLASSES, "salience item should include freshnessClass", failures)
            expect(isinstance(item.get("confidence"), float), "salience item should include confidence", failures)
            expect(bool(me_anna_ctl.coerce_text(item.get("lastEvaluatedAt"))), "salience item should include lastEvaluatedAt", failures)

        conn = me_anna_ctl.connect_db(workspace)
        command_runtime = clean_runtime(now_iso, session_key)
        command_runtime["capabilityGapQueue"] = growth_runtime["capabilityGapQueue"]
        store_runtime(conn, command_runtime)
        seed_turn_plan(conn, turn_id="turn-mission-shadow-selftest", session_key=session_key, prompt_preview="Review mission arbitration shadow state.")
        me_anna_ctl.architect_restore_snapshot = lambda _workspace: {"checkedAt": now_iso}
        me_anna_ctl.architect_existing_paths = lambda _workspace, _paths: ["docs/proof-placeholder.md"]
        review_result = call_with_payload(
            me_anna_ctl.cmd_mission_arbitration_review,
            {"sessionKey": session_key, "sourceRef": "mission-arbitration-shadow-selftest"},
            workspace=workspace,
        )
        conn.close()
        expect(review_result.get("status") == "PASS", "mission-arbitration-review command should pass", failures)
        expect(bool(me_anna_ctl.coerce_text(review_result.get("activeMissionRole"))), "mission-arbitration-review should expose activeMissionRole", failures)
        expect("missionArbitrationState" in review_result, "mission-arbitration-review should expose missionArbitrationState", failures)
        expect("missionArbitrationShadowReportState" in review_result, "mission-arbitration-review should expose the shadow report state", failures)
    finally:
        me_anna_ctl.architect_restore_snapshot = original_restore_snapshot
        me_anna_ctl.architect_existing_paths = original_existing_paths

    if failures:
        raise SystemExit("FAIL mission_arbitration_shadow_selftest\n- " + "\n- ".join(failures))
    print("PASS mission_arbitration_shadow_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
