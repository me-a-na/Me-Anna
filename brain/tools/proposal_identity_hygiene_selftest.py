#!/usr/bin/env python3
"""Proposal identity hygiene regression selftest."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl
from compaction_truth_selftest import base_runtime, store_runtime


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
    runtime["continuityConsumptionState"] = {
        "requiredFirst": False,
        "consumedBy": ["main"],
        "consumedAt": now_iso,
        "handoffAcknowledged": True,
        "handoffAcknowledgedAt": now_iso,
        "awaitingHandoff": False,
        "reason": "",
    }
    runtime["continuityRequiredFirst"] = False
    runtime["continuityFallbackUsed"] = False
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
            {"laneId": "main", "healthClass": "healthy", "reasonClass": "available", "sourceSummary": "Main is healthy.", "recommendedAction": "", "lastChangedAt": now_iso},
            {"laneId": "backvoice", "healthClass": "healthy", "reasonClass": "available", "sourceSummary": "Backvoice is healthy.", "recommendedAction": "", "lastChangedAt": now_iso},
            {"laneId": "gateway", "healthClass": "healthy", "reasonClass": "available", "sourceSummary": "Gateway is healthy.", "recommendedAction": "", "lastChangedAt": now_iso},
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
        "rootText": "Existing queue-carried floor.",
        "rootKind": "constitutional_root",
        "concernClass": "capability_gap_frontier",
        "sourceAuthority": "controller_queue",
        "active": True,
    }
    runtime["rootSynthesisState"] = {"rootOnly": False, "state": "queue_carried", "why": "Existing queue-carried floor."}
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
    runtime["criticalBlockerMatrix"] = []
    runtime["missionArbitrationState"] = me_anna_ctl.normalize_mission_arbitration_state({})
    runtime["selfModel"]["currentPriorities"] = ["Existing queue-carried floor."]
    return runtime


def gap_queue_payload(
    *,
    gap_id: str,
    title: str,
    sensor_class: str,
    subgap: str,
    follow_through: str,
    approval_boundary: str = "research_only_requires_explicit_sensor_activation_approval",
    approval_stop_at: str = "Stop after comparing bounded grounded-sensor improvements; do not activate a new live sensor class.",
) -> dict:
    return {
        "kind": "me_anna_capability_gap_queue_v1",
        "available": True,
        "activationState": "active",
        "activationReason": "identity hygiene selftest",
        "entries": [
            {
                "gapId": gap_id,
                "title": title,
                "sourceKind": "evolution_proposal",
                "sourceRef": gap_id.replace("-", "_"),
                "originatingGap": f"Blind spots remain in grounded sensing ({sensor_class}).",
                "changeClass": "bounded_sensing_improvement",
                "linkedWhatClass": "awareness",
                "whyItMatters": f"Grounded sensor proving currently needs a stable target in {sensor_class}.",
                "autonomyClass": "notice_and_propose",
                "approvalBoundary": approval_boundary,
                "approvalStopAt": approval_stop_at,
                "survivalCritical": False,
                "backupRequired": False,
                "operatorNoticeRequired": False,
                "currentState": "noticed",
                "selectionState": "primary",
                "provingPriority": 0.72,
                "provingReason": "identity hygiene selftest",
                "provingTargetSensorClass": sensor_class,
                "provingTargetSubgap": subgap,
                "provingTargetSubgapConfidence": 0.81,
                "provingTargetFollowThrough": follow_through,
                "provingTargetFollowThroughConfidence": 0.66,
                "provingTargetSelectionBasis": f"Grounded target is {sensor_class}.",
                "provingTargetConfidence": 0.74,
                "evidenceStatus": "runtime_inference",
                "evidenceHighlights": [f"{sensor_class} is the current stable grounded-sensor target"],
                "summary": f"Prove {sensor_class} next through {subgap}.",
            }
        ],
        "summary": "Capability-gap queue is active with one primary proposal.",
    }


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    session_key = "agent:main:telegram:direct:proposal-identity-hygiene-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="proposal-identity-hygiene-"))
    original_restore_snapshot = me_anna_ctl.architect_restore_snapshot
    original_existing_paths = me_anna_ctl.architect_existing_paths
    try:
        conn = me_anna_ctl.connect_db(workspace)
        me_anna_ctl.architect_restore_snapshot = lambda _workspace: {"checkedAt": now_iso}
        me_anna_ctl.architect_existing_paths = lambda _workspace, _paths: ["docs/proof-placeholder.md"]

        initial_queue = me_anna_ctl.reconcile_capability_gap_queue_instances(
            gap_queue_payload(
                gap_id="grounded-sensor-upgrade",
                title="grounded sensor upgrade",
                sensor_class="memory_state",
                subgap="continuity_memory_lag",
                follow_through="repeated_episodic_dominance",
            ),
            {},
        )
        initial_entry = me_anna_ctl.primary_capability_gap_queue_entry(initial_queue)
        proposal_instance_1 = me_anna_ctl.coerce_text(initial_entry.get("proposalInstanceId"))
        expect(bool(proposal_instance_1), "initial queue reconcile should mint proposalInstanceId", failures)
        expect(
            me_anna_ctl.coerce_text(initial_entry.get("proposalFingerprint")) == me_anna_ctl.capability_gap_proposal_fingerprint(initial_entry),
            "initial queue entry should carry the deterministic proposal fingerprint",
            failures,
        )

        stable_queue = me_anna_ctl.reconcile_capability_gap_queue_instances(
            gap_queue_payload(
                gap_id="grounded-sensor-upgrade",
                title="grounded sensor upgrade",
                sensor_class="memory_state",
                subgap="continuity_memory_lag",
                follow_through="repeated_episodic_dominance",
            ),
            initial_queue,
        )
        stable_entry = me_anna_ctl.primary_capability_gap_queue_entry(stable_queue)
        expect(
            me_anna_ctl.coerce_text(stable_entry.get("proposalInstanceId")) == proposal_instance_1,
            "unchanged structural queue entry should reuse proposalInstanceId",
            failures,
        )

        changed_queue = me_anna_ctl.reconcile_capability_gap_queue_instances(
            gap_queue_payload(
                gap_id="grounded-sensor-upgrade",
                title="grounded sensor upgrade",
                sensor_class="external_consequence_state",
                subgap="approval_boundary_pending",
                follow_through="approval_review_packet",
            ),
            stable_queue,
        )
        changed_entry = me_anna_ctl.primary_capability_gap_queue_entry(changed_queue)
        proposal_instance_2 = me_anna_ctl.coerce_text(changed_entry.get("proposalInstanceId"))
        expect(proposal_instance_2 and proposal_instance_2 != proposal_instance_1, "fingerprint change should mint a new proposalInstanceId", failures)
        expect(
            me_anna_ctl.coerce_text(changed_entry.get("supersedesProposalInstanceId")) == proposal_instance_1,
            "fingerprint change should supersede the prior proposal instance",
            failures,
        )

        disappeared_queue = me_anna_ctl.reconcile_capability_gap_queue_instances(
            {
                "kind": "me_anna_capability_gap_queue_v1",
                "available": True,
                "activationState": "inactive",
                "activationReason": "queue temporarily empty",
                "entries": [],
                "instanceHistoryByGapId": changed_queue.get("instanceHistoryByGapId"),
                "summary": "Queue is empty.",
            },
            changed_queue,
        )
        resurfaced_queue = me_anna_ctl.reconcile_capability_gap_queue_instances(
            gap_queue_payload(
                gap_id="grounded-sensor-upgrade",
                title="grounded sensor upgrade",
                sensor_class="memory_state",
                subgap="continuity_memory_lag",
                follow_through="repeated_episodic_dominance",
            ),
            disappeared_queue,
        )
        resurfaced_entry = me_anna_ctl.primary_capability_gap_queue_entry(resurfaced_queue)
        proposal_instance_3 = me_anna_ctl.coerce_text(resurfaced_entry.get("proposalInstanceId"))
        expect(proposal_instance_3 and proposal_instance_3 not in {proposal_instance_1, proposal_instance_2}, "resurfacing after disappearance should mint a new proposalInstanceId", failures)
        expect(
            me_anna_ctl.coerce_text(resurfaced_entry.get("supersedesProposalInstanceId")) == proposal_instance_2,
            "resurfacing should supersede the latest prior proposal instance for the concept",
            failures,
        )
        history = resurfaced_queue.get("instanceHistoryByGapId") if isinstance(resurfaced_queue.get("instanceHistoryByGapId"), dict) else {}
        expect(
            me_anna_ctl.coerce_text(((history.get("grounded-sensor-upgrade") or {}) if isinstance(history.get("grounded-sensor-upgrade"), dict) else {}).get("latestProposalInstanceId")) == proposal_instance_3,
            "queue state history should track the latest proposal instance id by gapId",
            failures,
        )

        queue_state = me_anna_ctl.write_capability_gap_queue_state(workspace, resurfaced_queue)
        candidate = me_anna_ctl.build_queued_approval_candidate(
            conn,
            queue_state,
            {"state": "inactive", "reason": ""},
            {},
        )
        boundary_instance_1 = me_anna_ctl.coerce_text(candidate.get("boundaryInstanceId"))
        expect(me_anna_ctl.coerce_text(candidate.get("proposalInstanceId")) == proposal_instance_3, "queued approval candidate should carry the live proposalInstanceId", failures)
        expect(me_anna_ctl.coerce_text(candidate.get("proposalKey")) == me_anna_ctl.approval_request_proposal_key(proposal_instance_3), "proposalKey should derive from proposalInstanceId, not gapId", failures)
        expect(bool(boundary_instance_1), "queued approval candidate should mint a boundaryInstanceId", failures)

        runtime = clean_runtime(now_iso, session_key)
        runtime["capabilityGapQueue"] = queue_state
        runtime["operatorReciprocity"]["queuedApprovalCandidate"] = candidate
        runtime["externalConsequenceState"]["summary"] = "External consequence state reflects an active approval boundary."
        context = me_anna_ctl.current_approval_boundary_context(runtime)
        expect(bool(context.get("active")), "queued approval candidate with boundary instance should create an active approval-boundary context", failures)
        expect(me_anna_ctl.coerce_text(context.get("boundaryInstanceId")) == boundary_instance_1, "approval context should use boundaryInstanceId as the live blocker identity", failures)

        resolution_state = me_anna_ctl.normalize_approval_boundary_resolution_state(
            {
                "available": True,
                "blockerIdentity": me_anna_ctl.coerce_text(context.get("blockerIdentity")),
                "target": "active_approval_boundary",
                "sourceGapId": "grounded-sensor-upgrade",
                "proposalKey": me_anna_ctl.approval_request_proposal_key(proposal_instance_3),
                "proposalInstanceId": proposal_instance_3,
                "boundaryInstanceId": boundary_instance_1,
                "approvalBoundary": me_anna_ctl.coerce_text(candidate.get("approvalBoundary")),
                "approvalStopAt": me_anna_ctl.coerce_text(candidate.get("approvalStopAt")),
                "outcome": "resolved",
                "summary": "Old boundary instance resolved cleanly.",
                "lastReviewedAt": now_iso,
                "resolvedAt": now_iso,
            }
        )
        runtime = me_anna_ctl.apply_approval_boundary_resolution_runtime_state(runtime, resolution_state)
        runtime["operatorReciprocity"]["queuedApprovalCandidate"] = {}
        context_after_resolve = me_anna_ctl.current_approval_boundary_context(runtime)
        expect(not bool(context_after_resolve.get("active")), "resolved stale boundary instance should no longer appear as the current active boundary", failures)

        mission_runtime = clean_runtime(now_iso, session_key)
        mission_runtime["capabilityGapQueue"] = queue_state
        mission_runtime["approvalBoundaryResolutionState"] = resolution_state
        mission_runtime["operatorReciprocity"]["queuedApprovalCandidate"] = {}
        mission_runtime["externalConsequenceState"] = runtime.get("externalConsequenceState")
        mission_runtime["criticalBlockerMatrix"] = [
            {
                "subsystem": "approval_boundary",
                "blockerKey": boundary_instance_1,
                "state": "resolved",
                "blocking": False,
                "summary": "Old approval-boundary instance resolved cleanly.",
                "canResolveExplicitly": True,
                "canDeferExplicitly": True,
                "resolveCommand": "python brain/tools/me_anna_ctl.py reconcile-approval-boundary",
                "deferCommand": "python brain/tools/me_anna_ctl.py reconcile-approval-boundary",
            }
        ]
        mission_state = me_anna_ctl.derive_mission_arbitration_state(mission_runtime)
        expect(me_anna_ctl.coerce_text(mission_state.get("activeMissionRole")) == "capability_growth", "a resolved stale boundary with a still-live queue proposal should yield capability_growth", failures)
        top_salience = (mission_state.get("salienceStack") or [{}])[0] if isinstance(mission_state.get("salienceStack"), list) and mission_state.get("salienceStack") else {}
        expect(me_anna_ctl.coerce_text(top_salience.get("sourceRef")) == proposal_instance_3, "mission arbitration should use proposalInstanceId as the capability_growth source ref", failures)

        candidate_resurfaced = me_anna_ctl.build_queued_approval_candidate(
            conn,
            queue_state,
            {"state": "inactive", "reason": ""},
            {},
        )
        boundary_instance_2 = me_anna_ctl.coerce_text(candidate_resurfaced.get("boundaryInstanceId"))
        expect(boundary_instance_2 and boundary_instance_2 != boundary_instance_1, "new active approval-boundary pressure should mint a new boundaryInstanceId instead of reusing the resolved one", failures)

        boundary_runtime = clean_runtime(now_iso, session_key)
        boundary_runtime["capabilityGapQueue"] = queue_state
        boundary_runtime["operatorReciprocity"]["queuedApprovalCandidate"] = candidate_resurfaced
        boundary_runtime["criticalBlockerMatrix"] = [
            {
                "subsystem": "approval_boundary",
                "blockerKey": boundary_instance_2,
                "state": "pending",
                "blocking": True,
                "summary": "Fresh approval-boundary instance is active.",
                "canResolveExplicitly": True,
                "canDeferExplicitly": True,
                "resolveCommand": "python brain/tools/me_anna_ctl.py reconcile-approval-boundary",
                "deferCommand": "python brain/tools/me_anna_ctl.py reconcile-approval-boundary",
            }
        ]
        boundary_mission_state = me_anna_ctl.derive_mission_arbitration_state(boundary_runtime)
        expect(me_anna_ctl.coerce_text(boundary_mission_state.get("activeMissionRole")) == "operator_boundary_alignment", "a real current boundary instance should yield operator_boundary_alignment", failures)
        boundary_salience = (boundary_mission_state.get("salienceStack") or [{}])[0] if isinstance(boundary_mission_state.get("salienceStack"), list) and boundary_mission_state.get("salienceStack") else {}
        expect(me_anna_ctl.coerce_text(boundary_salience.get("sourceRef")) == boundary_instance_2, "mission arbitration should use boundaryInstanceId as the operator_boundary_alignment source ref", failures)

        lifecycle = me_anna_ctl.lifecycle_surface_payload(boundary_runtime)
        queue_surface = lifecycle.get("capabilityGapQueue") if isinstance(lifecycle.get("capabilityGapQueue"), dict) else {}
        queue_surface_entry = me_anna_ctl.primary_capability_gap_queue_entry(queue_surface)
        expect(me_anna_ctl.coerce_text(queue_surface_entry.get("proposalInstanceId")) == proposal_instance_3, "lifecycle surface should expose proposalInstanceId on queue entries", failures)
        boundary_runtime["approvalBoundaryResolutionState"] = resolution_state
        lifecycle = me_anna_ctl.lifecycle_surface_payload(boundary_runtime)
        resolution_surface = lifecycle.get("approvalBoundaryResolutionState") if isinstance(lifecycle.get("approvalBoundaryResolutionState"), dict) else {}
        expect(me_anna_ctl.coerce_text(resolution_surface.get("proposalInstanceId")) == proposal_instance_3, "lifecycle surface should expose proposalInstanceId on approval-boundary resolution state", failures)
        expect(me_anna_ctl.coerce_text(resolution_surface.get("boundaryInstanceId")) == boundary_instance_1, "lifecycle surface should expose boundaryInstanceId on approval-boundary resolution state", failures)

        prompt_missing = me_anna_ctl.build_minimal_approval_main_review_prompt(
            {
                "queueId": "queue-missing",
                "title": "Approval request",
                "summary": "Approval object missing identity.",
                "detail": {"initiativeClass": "approval_request"},
            }
        )
        expect("grounded-sensor-upgrade" not in prompt_missing, "approval-review prompt should not hardcode grounded-sensor-upgrade when identity is missing", failures)
        expect("proposalInstanceId: none" in prompt_missing and "boundaryInstanceId: none" in prompt_missing, "approval-review prompt should fail closed when instance ids are missing", failures)
        idle_prompt_missing = me_anna_ctl.build_main_idle_review_prompt(
            {
                "queueId": "queue-missing",
                "title": "Approval request",
                "summary": "Approval object missing identity.",
                "detail": {"initiativeClass": "approval_request"},
            },
            {},
            boundary_runtime["selfModel"],
            [],
            [],
            {},
            [],
        )
        expect("grounded-sensor-upgrade" not in idle_prompt_missing, "main idle review prompt should not hardcode grounded-sensor-upgrade when identity is missing", failures)
        expect("proposalInstanceId: none" in idle_prompt_missing and "boundaryInstanceId: none" in idle_prompt_missing, "main idle review prompt should expose missing ids instead of fabricating them", failures)

        contract = me_anna_ctl.evaluate_main_review_contract(
            {
                "detail": {
                    "initiativeClass": "approval_request",
                    "reviewRequirementClass": "operator_facing_boundary_crossing",
                    "sourceGapId": "",
                    "proposalKey": "",
                    "proposalInstanceId": "",
                    "boundaryInstanceId": "",
                }
            },
            {"decision": "hold"},
        )
        expect(me_anna_ctl.coerce_text(contract.get("reviewContractState")) == "invalid_missing_subject_identity", "approval main-review contract should fail closed when subject identity is missing", failures)

        store_runtime(conn, boundary_runtime)
        live_runtime = me_anna_ctl.load_runtime_state(conn, me_anna_ctl.load_policy(workspace))
        queued_approval = ((live_runtime.get("operatorReciprocity") or {}) if isinstance(live_runtime.get("operatorReciprocity"), dict) else {}).get("queuedApprovalCandidate")
        expect(me_anna_ctl.coerce_text((queued_approval or {}).get("proposalInstanceId")) == boundary_runtime["operatorReciprocity"]["queuedApprovalCandidate"]["proposalInstanceId"], "runtime load/save should preserve queued approval proposalInstanceId", failures)
        expect(me_anna_ctl.coerce_text((queued_approval or {}).get("boundaryInstanceId")) == boundary_runtime["operatorReciprocity"]["queuedApprovalCandidate"]["boundaryInstanceId"], "runtime load/save should preserve queued approval boundaryInstanceId", failures)
    finally:
        me_anna_ctl.architect_restore_snapshot = original_restore_snapshot
        me_anna_ctl.architect_existing_paths = original_existing_paths

    if failures:
        raise SystemExit("FAIL proposal_identity_hygiene_selftest\n- " + "\n- ".join(failures))
    print("PASS proposal_identity_hygiene_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
