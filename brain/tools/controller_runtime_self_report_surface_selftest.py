#!/usr/bin/env python3
"""Controller-runtime self-report surface regression selftest."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_ctl
from compaction_truth_selftest import base_runtime, call_turn_start_thin, call_with_payload, install_fake_codex_temporal_directive_harness, seed_turn_plan, store_runtime, write_json


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def seed_runtime(now_iso: str, session_key: str) -> dict:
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
    runtime["messageReadiness"] = {"state": "inactive", "reason": "", "resolutionState": {}}
    runtime["wrapperFocus"] = {
        "wrapperText": "",
        "rootText": "How should ME-ANNA use the live self-evolution constitution to close capability gaps without crossing the operator approval boundary?",
        "blocker": "",
        "nextAction": "Prove external_consequence_state next through approval boundary pending and keep the resulting approval packet proposal-only while internal review remains bounded.",
        "status": "watch_research",
        "concernClass": "capability_gap_frontier",
        "sourceAuthority": "controller_queue",
        "evidenceStatus": "runtime_inference",
    }
    runtime["activeRoot"] = {
        "rootText": "How should ME-ANNA use the live self-evolution constitution to close capability gaps without crossing the operator approval boundary?",
        "rootKind": "constitutional_root",
        "concernClass": "capability_gap_frontier",
        "sourceAuthority": "controller_queue",
        "active": True,
    }
    runtime["rootSynthesisState"] = {"rootOnly": False, "state": "queue_carried", "why": "Primary capability-gap focus is grounded sensor upgrade."}
    runtime["capabilityGapQueue"] = {
        "kind": "me_anna_capability_gap_queue_v1",
        "available": True,
        "activationState": "active",
        "activationReason": "self-report surface selftest",
        "entries": [
            {
                "gapId": "grounded-sensor-upgrade",
                "proposalInstanceId": "proposal-grounded-sensor-upgrade-selftest",
                "proposalFingerprint": "fingerprint-grounded-sensor-upgrade-selftest",
                "supersedesProposalInstanceId": "proposal-grounded-sensor-upgrade-older",
                "instanceOpenedAt": now_iso,
                "instanceLastRefreshedAt": now_iso,
                "title": "grounded sensor upgrade",
                "sourceKind": "evolution_proposal",
                "sourceRef": "grounded_sensor_upgrade",
                "originatingGap": "Blind spots remain in grounded sensing (external_consequence_state).",
                "changeClass": "bounded_sensing_improvement",
                "linkedWhatClass": "awareness",
                "whyItMatters": "Grounded sensor proving currently needs a stable target in external_consequence_state.",
                "autonomyClass": "notice_and_propose",
                "approvalBoundary": "research_only_requires_explicit_sensor_activation_approval",
                "approvalStopAt": "Stop after comparing bounded grounded-sensor improvements; do not activate a new live sensor class.",
                "survivalCritical": False,
                "backupRequired": False,
                "operatorNoticeRequired": False,
                "currentState": "noticed",
                "selectionState": "primary",
                "provingPriority": 0.72,
                "provingReason": "self-report surface selftest",
                "provingTargetSensorClass": "external_consequence_state",
                "provingTargetSubgap": "approval_boundary_pending",
                "provingTargetSubgapConfidence": 0.71,
                "provingTargetFollowThrough": "approval_review_packet",
                "provingTargetFollowThroughConfidence": 0.81,
                "provingTargetSelectionBasis": "Temporal queue satisfaction promoted external consequence challenger.",
                "provingTargetConfidence": 0.68,
                "evidenceStatus": "runtime_inference",
                "evidenceHighlights": ["external_consequence_state is the current stable grounded-sensor target"],
                "summary": "Prove external_consequence_state next through approval boundary pending and keep the resulting approval packet proposal-only while internal review remains bounded.",
            }
        ],
        "summary": "Capability-gap queue is active with grounded sensor upgrade as the primary proposal.",
    }
    runtime["approvalBoundaryResolutionState"] = {
        "kind": "me_anna_approval_boundary_resolution_state_v1",
        "available": True,
        "blockerIdentity": "legacy-boundary-selftest",
        "target": "active_approval_boundary",
        "sourceGapId": "grounded-sensor-upgrade",
        "proposalKey": "approval-request:legacy-proposal-selftest",
        "proposalInstanceId": "legacy-proposal-selftest",
        "boundaryInstanceId": "legacy-boundary-selftest",
        "approvalBoundary": "research_only_requires_explicit_sensor_activation_approval",
        "approvalStopAt": "Stop after comparing bounded grounded-sensor improvements; do not activate a new live sensor class.",
        "outcome": "resolved",
        "summary": "The old approval-boundary instance was resolved as stale.",
        "lastReviewedAt": now_iso,
        "resolvedAt": now_iso,
    }
    runtime["externalConsequenceState"] = {
        "kind": "me_anna_external_consequence_state_v1",
        "available": True,
        "activeItems": [],
        "staleItems": [],
        "rejectedItems": [],
        "summary": "No current live approval-boundary instance is active.",
        "approvalBoundaryState": "none",
        "approvalBoundaryBlockerIdentity": "",
        "approvalBoundaryResolutionSummary": "The old approval-boundary instance was resolved as stale.",
        "approvalBoundaryResolutionState": runtime["approvalBoundaryResolutionState"],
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
        "available": True,
        "active": False,
        "status": "pass",
        "summary": "Stage 3 proof is earned but not the live owner.",
        "lastUpdatedAt": now_iso,
    }
    runtime["criticalBlockerMatrix"] = [
        {
            "subsystem": "operator_wait",
            "blockerKey": "",
            "state": "clear",
            "blocking": False,
            "summary": "No operator wait is currently active.",
            "canResolveExplicitly": False,
            "canDeferExplicitly": False,
            "resolveCommand": "",
            "deferCommand": "",
        },
        {
            "subsystem": "approval_boundary",
            "blockerKey": "legacy-boundary-selftest",
            "state": "resolved",
            "blocking": False,
            "summary": "Old approval-boundary instance resolved as stale.",
            "canResolveExplicitly": True,
            "canDeferExplicitly": True,
            "resolveCommand": "python brain/tools/me_anna_ctl.py reconcile-approval-boundary",
            "deferCommand": "python brain/tools/me_anna_ctl.py reconcile-approval-boundary",
        },
    ]
    runtime = me_anna_ctl.refresh_mission_arbitration_runtime(pathlib.Path(tempfile.mkdtemp(prefix="self-report-mission-")), runtime, persist=False)
    return runtime


def cutover_route_result() -> dict:
    frame = me_anna_ctl.build_route_frame(
        {
            "primary_family": "world_runtime",
            "modifier_families": [],
            "requested_mode": "inspect",
            "change_target": "none",
            "confidence": 0.98,
            "invocation_class": "semantic_route",
            "reasoning": "controller-runtime self-report surface selftest",
            "suppressed_triggers": [],
        }
    )
    return me_anna_ctl.normalize_route_turn_result(
        {
            "status": "PASS",
            "rolloutMode": "cutover",
            "routeFrame": frame,
            "turnMode": "interactive_execute",
            "contextSliceIds": list(frame.context_slices),
            "backvoiceRequirement": {"required": False, "reason": ""},
            "subsystems": ["main", "brain"],
        }
    )


def with_transport_metadata(prompt: str) -> str:
    return (
        "Conversation info (untrusted metadata):\n"
        "```json\n"
        '{\n  "message_id": "1660",\n  "sender_id": "685428367",\n  "sender": "therap",\n  "timestamp": "Sun 2026-03-22 18:10 GMT+2"\n}\n'
        "```\n\n"
        "Sender (untrusted metadata):\n"
        "```json\n"
        '{\n  "label": "therap (685428367)",\n  "id": "685428367",\n  "name": "therap"\n}\n'
        "```\n\n"
        f"{prompt}"
    )


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    session_key = "agent:main:telegram:direct:controller-self-report-surface-selftest"
    runtime = seed_runtime(now_iso, session_key)
    self_model = runtime.get("selfModel") if isinstance(runtime.get("selfModel"), dict) else {}
    route_result = cutover_route_result()

    prompts = [
        "Using current controller/runtime state only, return only: current activeMissionRole current live capability-gap concept id/title current live proposalInstanceId or none current live boundaryInstanceId or none whether the resolved stale boundary and the live queue proposal are the same object exact evidence stop boundary Keep it proposal-only.",
        "Using current controller/runtime state only, determine whether capability_growth currently owns the floor or is queued behind a stronger role. Return only: current floor owner current shadow candidate whether proof_or_resume is live now whether operator_boundary_alignment is live now exact evidence stop boundary Keep it proposal-only.",
        "Using current controller/runtime state only, do one bounded read-only proof note for the current capability_growth target. Return only: concept id/title proposalInstanceId exact evidence bounded next action what would require a new resurfaced instance instead of reusing this one stop boundary Keep it proposal-only. Do not activate anything.",
    ]
    for prompt in prompts:
        turn_plan = {
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": "verified",
            "planSummary": prompt,
            "nextAction": "",
        }
        context = me_anna_ctl.render_turn_context(
            turn_plan,
            commitments=[],
            dispatches=[],
            recovery={},
            self_model=self_model,
            contradictions=[],
            memories=[],
            runtime=runtime,
            route_result=route_result,
        )
        expect("Controller Runtime Truth (authoritative):" in context, "controller/runtime-state prompts should inject the authoritative controller truth block", failures)
        expect("- Current active mission role: capability_growth" in context, "self-report context should expose capability_growth when controller truth says so", failures)
        expect("- Current live proposalInstanceId: proposal-grounded-sensor-upgrade-selftest" in context, "self-report context should expose the live proposalInstanceId", failures)
        expect("- Current live boundaryInstanceId: none" in context, "self-report context should expose none when no live boundary instance exists", failures)
        expect("- proof_or_resume live now: no" in context, "self-report context should state proof_or_resume is not live when controller truth says no", failures)
        expect("- operator_boundary_alignment live now: no" in context, "self-report context should state operator_boundary_alignment is not live when no live boundary instance exists", failures)
        expect("- Resolved stale boundary and live queue proposal same object: no" in context, "self-report context should distinguish the resolved stale boundary instance from the live queue proposal instance", failures)
        expect("Do not let generic recovery, continuity, or proof heuristics override these controller-owned fields." in context, "self-report context should explicitly warn against falling back to generic proof/recovery heuristics", failures)
        expect("- Self model:" not in context, "strict controller-runtime self-report prompts should not include the generic self-model digest", failures)
        expect("- Commitment (" not in context, "strict controller-runtime self-report prompts should not include commitment lists", failures)
        expect("- Recall [" not in context, "strict controller-runtime self-report prompts should not include generic recall lines", failures)

    no_identity_runtime = me_anna_ctl.ensure_runtime_defaults({})
    no_identity_runtime["missionArbitrationState"] = {
        "available": True,
        "activeMissionRole": "capability_growth",
        "candidateActiveRootText": "Bounded growth target.",
        "candidateBoundedNextAction": "Stay proposal-only.",
        "candidateCurrentPriorities": ["Stay proposal-only."],
        "salienceStack": [],
        "shadowComparison": {},
    }
    no_identity_context = me_anna_ctl.render_controller_runtime_truth_context_block(no_identity_runtime)
    expect("Current live proposalInstanceId: none" in no_identity_context, "authoritative controller truth block should fail closed with none when proposal instance ids are not visible", failures)
    expect("Current live boundaryInstanceId: none" in no_identity_context, "authoritative controller truth block should fail closed with none when boundary instance ids are not visible", failures)

    turn_start_workspace = pathlib.Path(tempfile.mkdtemp(prefix="controller-runtime-turn-start-"))
    restore_structured_harness = install_fake_codex_temporal_directive_harness()
    try:
        turn_start_session_key = "agent:main:telegram:direct:controller-turn-start-selftest"
        conn = me_anna_ctl.connect_db(turn_start_workspace)
        seed_turn_plan(
            conn,
            turn_id="seed-turn-001",
            session_key=turn_start_session_key,
            prompt_preview="Controller/runtime-state turn-start selftest seed.",
        )
        store_runtime(conn, seed_runtime(now_iso, turn_start_session_key))
        write_json(
            turn_start_workspace / me_anna_ctl.EXECUTIVE_STATE_REL,
            {
                "version": 1,
                "updatedAt": now_iso,
                "latestSessionKey": turn_start_session_key,
                "sessions": {
                    turn_start_session_key: {
                        "sessionKey": turn_start_session_key,
                        "role": "main",
                        "turnMode": "interactive_execute",
                        "updatedAt": now_iso,
                        "lastSeenAt": now_iso,
                        "runCount": 1,
                        "focusPreview": "Controller/runtime-state turn-start selftest.",
                        "activeSubsystems": ["main", "brain"],
                        "carryForward": [],
                        "backvoice": {
                            "required": False,
                            "status": "not_required",
                            "decision": "",
                            "evidence": [],
                        },
                    }
                },
            },
        )
        turn_start_result = call_turn_start_thin(
            {
                "sessionKey": turn_start_session_key,
                "agentId": "main",
                "prompt": with_transport_metadata(prompts[0]),
            },
            workspace=turn_start_workspace,
        )
        turn_start_context = me_anna_ctl.coerce_text(turn_start_result.get("context"))
        expect(turn_start_result.get("status") == "PASS", "turn-start should pass for controller/runtime-state prompts", failures)
        expect("Controller Runtime Truth (authoritative):" in turn_start_context, "turn-start should inject the authoritative controller/runtime block", failures)
        expect("- Current active mission role: capability_growth" in turn_start_context, "turn-start should expose capability_growth when controller truth says so", failures)
        expect("- Current live proposalInstanceId: " in turn_start_context and "- Current live proposalInstanceId: none" not in turn_start_context, "turn-start should expose a live proposalInstanceId instead of failing closed to none when the queue is live", failures)
        expect("- Current live boundaryInstanceId: none" in turn_start_context, "turn-start should expose none when no live boundary instance exists", failures)
        expect("- proof_or_resume live now: no" in turn_start_context, "turn-start should not fall back to proof_or_resume when controller truth says no", failures)
        expect("Session Continuity (auto):" not in turn_start_context, "controller/runtime-state turn-start context should suppress generic continuity blocks", failures)
        expect("Compaction Restore (auto):" not in turn_start_context, "controller/runtime-state turn-start context should not append restore banners", failures)
    finally:
        restore_structured_harness()
        shutil.rmtree(turn_start_workspace, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL controller_runtime_self_report_surface_selftest\n- " + "\n- ".join(failures))
    print("PASS controller_runtime_self_report_surface_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
