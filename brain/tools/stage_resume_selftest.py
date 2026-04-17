#!/usr/bin/env python3
"""Stage resume orchestration regression selftest."""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import tempfile

import me_anna_ctl
from compaction_truth_selftest import base_runtime, call_turn_start_thin, call_with_payload, install_fake_codex_temporal_directive_harness, seed_turn_plan, store_runtime, write_json


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_canonical_checkpoint(
    workspace: pathlib.Path,
    *,
    session_key: str,
    agent_id: str = "main",
    phase: str = "stage_pending",
    stage: str = "S4",
    step: str = "phase-b-validation",
    status: str = "running",
    next_command: str = "dream-cycle",
    next_stage_number: int = 3,
    result_surface: dict | None = None,
) -> None:
    write_json(
        workspace / me_anna_ctl.SQLITE_ROLLOUT_CHECKPOINT_REL,
        {
            "version": 1,
            "checkpointKind": "stage_run_v1",
            "sessionKey": session_key,
            "agentId": agent_id,
            "phase": phase,
            "stage": stage,
            "step": step,
            "status": status,
            "nextCommand": next_command,
            "nextStageNumber": next_stage_number,
            "authorityClass": "safe_read",
            "verificationState": me_anna_ctl.VERIFICATION_PENDING,
            "resultSurface": result_surface or {"summary": "Continue from the preserved staged checkpoint."},
            "updatedAt": me_anna_ctl.now_iso(),
            "startedAt": me_anna_ctl.now_iso(),
            "note": "Canonical staged checkpoint for resume.",
        },
    )


def write_legacy_checkpoint(workspace: pathlib.Path) -> None:
    write_json(
        workspace / me_anna_ctl.SQLITE_ROLLOUT_CHECKPOINT_REL,
        {
            "version": 1,
            "stage": "S4",
            "step": "phase-b-validation",
            "status": "running",
            "updatedAt": me_anna_ctl.now_iso(),
            "note": "Old checkpoint shape only.",
        },
    )


def seed_acceptance_state(workspace: pathlib.Path, now_iso: str) -> None:
    accepted_record = me_anna_ctl.normalize_self_update_acceptance_record(
        {
            "recordId": "accepted-001",
            "status": "accepted",
            "promotionKind": me_anna_ctl.IMPLEMENTATION_TRUTH_PROMOTION_KIND,
            "candidateState": "accepted",
            "summary": "Accepted implementation truth summary.",
            "acceptedAt": now_iso,
        }
    )
    pending_record = me_anna_ctl.normalize_self_update_acceptance_record(
        {
            "recordId": "pending-001",
            "status": "pending",
            "promotionKind": me_anna_ctl.IMPLEMENTATION_TRUTH_PROMOTION_KIND,
            "candidateState": "pending_review",
            "summary": "Pending implementation truth summary.",
            "changedPaths": ["brain/tools/me_anna_ctl.py"],
            "verificationEvidence": ["brain/tools/stage_resume_selftest.py"],
        }
    )
    me_anna_ctl.write_self_update_acceptance_state(
        workspace,
        [pending_record, accepted_record],
        latest_record=pending_record,
        summary="Pending implementation truth summary.",
    )


def seed_runtime(conn, workspace: pathlib.Path, session_key: str, now_iso: str) -> None:
    runtime = base_runtime(now_iso, session_key)
    runtime["operatorReciprocity"] = {"activeChallenge": {}, "summary": ""}
    runtime["capabilityGapQueue"] = {"kind": "me_anna_capability_gap_queue_v1", "available": True, "entries": [], "summary": ""}
    runtime["externalConsequenceState"] = {"summary": "No live external consequence pressure is active.", "approvalBoundaryState": "none"}
    runtime["laneHealthState"] = {
        "kind": "me_anna_lane_health_state_v1",
        "available": True,
        "summary": "main=healthy; backvoice=healthy; gateway=healthy",
        "byLane": {
            "main": {"healthClass": "healthy", "reasonClass": "available"},
            "backvoice": {"healthClass": "healthy", "reasonClass": "available"},
            "gateway": {"healthClass": "healthy", "reasonClass": "available"},
        },
    }
    runtime["mainLifecycle"] = {
        "kind": "me_anna_main_lifecycle_state_v1",
        "lane": "main",
        "available": True,
        "phase": "available",
        "summary": "Main is available.",
        "latestEvent": {"eventType": "main_verified_turn", "createdAt": now_iso, "sourceRef": "turn-001", "sessionKey": session_key},
        "lastTurnStartedAt": now_iso,
        "lastTurnEndedAt": now_iso,
        "lastVerifiedTurnAt": now_iso,
        "activeIncident": {},
    }
    store_runtime(conn, runtime)
    seed_turn_plan(conn, turn_id="turn-001", session_key=session_key, prompt_preview="Continue staged work.")
    seed_acceptance_state(workspace, now_iso)


def with_stage_resume_patches(*, challenge_block: bool = False, approval_block: bool = False, truth_conflict: bool = False, main_unavailable: bool = False):
    originals = (
        me_anna_ctl.operator_challenge_requires_current_block,
        me_anna_ctl.stage_resume_approval_boundary_is_active,
        me_anna_ctl.stage_resume_has_truth_conflict,
        me_anna_ctl.stage_resume_main_is_unavailable,
    )
    me_anna_ctl.operator_challenge_requires_current_block = lambda active: challenge_block
    me_anna_ctl.stage_resume_approval_boundary_is_active = lambda runtime: approval_block
    me_anna_ctl.stage_resume_has_truth_conflict = lambda runtime: truth_conflict
    me_anna_ctl.stage_resume_main_is_unavailable = lambda runtime: main_unavailable
    return originals


def restore_stage_resume_patches(originals) -> None:
    (
        me_anna_ctl.operator_challenge_requires_current_block,
        me_anna_ctl.stage_resume_approval_boundary_is_active,
        me_anna_ctl.stage_resume_has_truth_conflict,
        me_anna_ctl.stage_resume_main_is_unavailable,
    ) = originals


def main() -> int:
    failures: list[str] = []
    notices: list[dict] = []
    now_iso = me_anna_ctl.now_iso()
    session_key = "agent:main:telegram:direct:resume-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="stage-resume-"))
    try:
        conn = me_anna_ctl.connect_db(workspace)
        original_notice = me_anna_ctl.send_stage_resume_operator_notice
        restore_structured_harness = install_fake_codex_temporal_directive_harness()

        def fake_notice(_conn, _workspace, state, **kwargs):
            payload = {
                "messageId": f"resume-{me_anna_ctl.coerce_text(state.get('status'))}",
                "deliveryStatus": "sent",
                "sentAt": me_anna_ctl.now_iso(),
                "reason": "selftest sent",
            }
            notices.append({"state": state, "notice": payload})
            return payload

        try:
            me_anna_ctl.send_stage_resume_operator_notice = fake_notice
            seed_runtime(conn, workspace, session_key, now_iso)

            originals = with_stage_resume_patches()
            try:
                write_legacy_checkpoint(workspace)
                legacy_result = call_with_payload(
                    me_anna_ctl.cmd_stage_resume_check,
                    {"sessionKey": session_key, "sourceRef": "legacy-check"},
                    workspace=workspace,
                )
                legacy_state = legacy_result.get("stageResumeState") if isinstance(legacy_result.get("stageResumeState"), dict) else {}
                expect(me_anna_ctl.coerce_text(legacy_state.get("status")) == "hint_only", "old-format checkpoint should become hint_only", failures)
                expect(not bool(legacy_state.get("autoContinueEligible")), "old-format checkpoint must not be auto-resume eligible", failures)

                write_canonical_checkpoint(workspace, session_key=session_key)
                ready_result = call_with_payload(
                    me_anna_ctl.cmd_stage_resume_check,
                    {"sessionKey": session_key, "sourceRef": "ready-check"},
                    workspace=workspace,
                )
                ready_state = ready_result.get("stageResumeState") if isinstance(ready_result.get("stageResumeState"), dict) else {}
                expect(me_anna_ctl.coerce_text(ready_state.get("status")) == "ready", "canonical checkpoint should become ready when strict safety holds", failures)
                expect(bool(ready_state.get("autoContinueEligible")), "canonical ready checkpoint should be auto-continue eligible", failures)
            finally:
                restore_stage_resume_patches(originals)

            originals = with_stage_resume_patches()
            try:
                write_canonical_checkpoint(workspace, session_key="agent:main:other-session")
                mismatch = call_with_payload(
                    me_anna_ctl.cmd_stage_resume_check,
                    {"sessionKey": session_key, "sourceRef": "mismatch-check"},
                    workspace=workspace,
                )
                mismatch_state = mismatch.get("stageResumeState") if isinstance(mismatch.get("stageResumeState"), dict) else {}
                expect("session_mismatch" in me_anna_ctl.dedupe_strings(mismatch_state.get("blockedBy"), max_items=8), "session mismatch should block auto-resume", failures)
            finally:
                restore_stage_resume_patches(originals)

            originals = with_stage_resume_patches()
            try:
                write_canonical_checkpoint(workspace, session_key=session_key, agent_id="backvoice")
                non_main = call_with_payload(
                    me_anna_ctl.cmd_stage_resume_check,
                    {"sessionKey": session_key, "sourceRef": "non-main-check"},
                    workspace=workspace,
                )
                non_main_state = non_main.get("stageResumeState") if isinstance(non_main.get("stageResumeState"), dict) else {}
                expect("non_main_lane" in me_anna_ctl.dedupe_strings(non_main_state.get("blockedBy"), max_items=8), "non-main checkpoint should block auto-resume", failures)
            finally:
                restore_stage_resume_patches(originals)

            originals = with_stage_resume_patches(challenge_block=True)
            try:
                write_canonical_checkpoint(workspace, session_key=session_key)
                challenge = call_with_payload(
                    me_anna_ctl.cmd_stage_resume_check,
                    {"sessionKey": session_key, "sourceRef": "challenge-check"},
                    workspace=workspace,
                )
                challenge_state = challenge.get("stageResumeState") if isinstance(challenge.get("stageResumeState"), dict) else {}
                expect("operator_challenge_open" in me_anna_ctl.dedupe_strings(challenge_state.get("blockedBy"), max_items=8), "active operator challenge should block auto-resume", failures)
            finally:
                restore_stage_resume_patches(originals)

            originals = with_stage_resume_patches(approval_block=True)
            try:
                write_canonical_checkpoint(workspace, session_key=session_key)
                approval = call_with_payload(
                    me_anna_ctl.cmd_stage_resume_check,
                    {"sessionKey": session_key, "sourceRef": "approval-check"},
                    workspace=workspace,
                )
                approval_state = approval.get("stageResumeState") if isinstance(approval.get("stageResumeState"), dict) else {}
                expect("approval_boundary_active" in me_anna_ctl.dedupe_strings(approval_state.get("blockedBy"), max_items=8), "approval boundary should block auto-resume", failures)
            finally:
                restore_stage_resume_patches(originals)

            originals = with_stage_resume_patches()
            try:
                runtime = me_anna_ctl.load_runtime_state(conn, me_anna_ctl.load_policy(workspace))
                runtime["externalConsequenceState"] = {
                    "kind": "me_anna_external_consequence_state_v1",
                    "available": True,
                    "activeItems": [
                        {
                            "kind": "me_anna_external_consequence_observation_v1",
                            "observationId": "approval-gap-001",
                            "label": "approval_boundary_pending",
                            "title": "Approval boundary gap-001",
                            "summary": "Approval boundary remains active for gap-001.",
                            "effectClass": "approval_boundary",
                            "approvalBoundary": "runtime_or_hardware_change_requires_explicit_approval",
                            "evidenceStatus": "direct_evidence",
                            "observedAt": now_iso,
                        }
                    ],
                    "staleItems": [],
                    "rejectedItems": [],
                    "summary": "Approval boundary remains active for gap-001.",
                    "approvalBoundaryState": "pending",
                }
                runtime["capabilityGapQueue"] = {
                    "kind": "me_anna_capability_gap_queue_v1",
                    "available": True,
                    "entries": [
                        {
                            "gapId": "gap-001",
                            "title": "Capability change gap-001",
                            "approvalBoundary": "runtime_or_hardware_change_requires_explicit_approval",
                            "approvalStopAt": "Do not change runtime or hardware without explicit approval.",
                            "selectionState": "primary",
                            "currentState": "proposed",
                            "autonomyClass": "explicit_approval_required",
                            "changeClass": "external_agent_or_authority_widening",
                            "summary": "Approval-boundary proposal gap-001 is still pending.",
                        }
                    ],
                    "summary": "gap-001 is the primary approval boundary.",
                }
                runtime["operatorReciprocity"] = {
                    "activeChallenge": {},
                    "activeQuestion": {},
                    "queuedApprovalCandidate": {
                        "initiativeClass": "approval_request",
                        "reasonClass": "approval_boundary_pending",
                        "proposalKey": "approval-request-gap-001",
                        "sourceGapId": "gap-001",
                        "title": "Approval request gap-001",
                        "summary": "Approval request for gap-001 is pending.",
                        "approvalBoundary": "runtime_or_hardware_change_requires_explicit_approval",
                        "approvalStopAt": "Do not change runtime or hardware without explicit approval.",
                        "deliveryState": "queued_only",
                    },
                    "summary": "Approval request gap-001 is pending.",
                }
                runtime = me_anna_ctl.apply_approval_boundary_resolution_runtime_state(
                    runtime,
                    {
                        "available": True,
                        "blockerIdentity": me_anna_ctl.approval_boundary_blocker_identity(
                            source_gap_id="gap-001",
                            proposal_key="approval-request-gap-001",
                            approval_boundary="runtime_or_hardware_change_requires_explicit_approval",
                            approval_stop_at="Do not change runtime or hardware without explicit approval.",
                            title="Approval request gap-001",
                        ),
                        "sourceGapId": "gap-001",
                        "proposalKey": "approval-request-gap-001",
                        "approvalBoundary": "runtime_or_hardware_change_requires_explicit_approval",
                        "approvalStopAt": "Do not change runtime or hardware without explicit approval.",
                        "outcome": "deferred",
                        "summary": "The current approval-boundary blocker is explicitly deferred.",
                        "deferredAt": now_iso,
                        "lastReviewedAt": now_iso,
                    },
                )
                store_runtime(conn, runtime)
                write_canonical_checkpoint(workspace, session_key=session_key)
                approval_resolved = call_with_payload(
                    me_anna_ctl.cmd_stage_resume_check,
                    {"sessionKey": session_key, "sourceRef": "approval-resolution-check"},
                    workspace=workspace,
                )
                approval_resolved_state = approval_resolved.get("stageResumeState") if isinstance(approval_resolved.get("stageResumeState"), dict) else {}
                expect("approval_boundary_active" not in me_anna_ctl.dedupe_strings(approval_resolved_state.get("blockedBy"), max_items=8), "explicitly deferred approval-boundary identity should not keep stage resume blocked", failures)
            finally:
                restore_stage_resume_patches(originals)

            originals = with_stage_resume_patches(truth_conflict=True)
            try:
                write_canonical_checkpoint(workspace, session_key=session_key)
                truth_conflict = call_with_payload(
                    me_anna_ctl.cmd_stage_resume_check,
                    {"sessionKey": session_key, "sourceRef": "truth-conflict-check"},
                    workspace=workspace,
                )
                truth_state = truth_conflict.get("stageResumeState") if isinstance(truth_conflict.get("stageResumeState"), dict) else {}
                expect("truth_conflict_active" in me_anna_ctl.dedupe_strings(truth_state.get("blockedBy"), max_items=8), "compaction truth conflict should block auto-resume", failures)
            finally:
                restore_stage_resume_patches(originals)

            notices.clear()
            originals = with_stage_resume_patches()
            try:
                write_canonical_checkpoint(workspace, session_key=session_key)
                turn_start = call_turn_start_thin(
                    {"sessionKey": session_key, "agentId": "main", "prompt": "Continue cleanly."},
                    workspace=workspace,
                )
                stage_resume = (((turn_start.get("turnState") or {}) if isinstance(turn_start.get("turnState"), dict) else {}).get("stageResume") or {}) if isinstance((((turn_start.get("turnState") or {}) if isinstance(turn_start.get("turnState"), dict) else {}).get("stageResume") or {}), dict) else {}
                expect(me_anna_ctl.coerce_text(stage_resume.get("status")) == "continuing", "turn-start should mark stage resume continuing when safe", failures)
                expect(max(0, me_anna_ctl.coerce_int(stage_resume.get("attemptCount"))) == 1, "turn-start should increment stage resume attempt count", failures)
                expect("Stage Resume (auto):" in me_anna_ctl.coerce_text(turn_start.get("context")), "turn-start context should include Stage Resume block", failures)
                expect(not notices, "ordinary successful continuation should not send a stage-resume notice", failures)
                expect(me_anna_ctl.coerce_text((((turn_start.get("turnState") or {}) if isinstance(turn_start.get("turnState"), dict) else {}).get("selfModel") or {}).get("acceptedSelfUpdateSummary")) == "Accepted implementation truth summary.", "accepted implementation truth must remain accepted during resume", failures)
                expect(max(0, me_anna_ctl.coerce_int(((turn_start.get("turnState") or {}) if isinstance(turn_start.get("turnState"), dict) else {}).get("pendingImplementationTruthCount"))) == 1, "pending implementation truth must remain pending during resume", failures)

                turn_end_unchanged = call_with_payload(
                    me_anna_ctl.cmd_turn_end,
                    {
                        "turnId": me_anna_ctl.coerce_text(turn_start.get("turnId")),
                        "sessionKey": session_key,
                        "success": True,
                        "prompt": "Continue cleanly.",
                        "assistantText": "Continuing without advancing the checkpoint yet.",
                        "toolNames": [],
                        "dispatches": [],
                    },
                    workspace=workspace,
                )
                unchanged_state = turn_end_unchanged.get("stageResumeState") if isinstance(turn_end_unchanged.get("stageResumeState"), dict) else {}
                expect(me_anna_ctl.coerce_text(unchanged_state.get("status")) != "completed", "unchanged checkpoint after attempt must not falsely mark complete", failures)
            finally:
                restore_stage_resume_patches(originals)

            originals = with_stage_resume_patches()
            try:
                write_canonical_checkpoint(workspace, session_key=session_key, next_stage_number=3)
                turn_start_adv = call_turn_start_thin(
                    {"sessionKey": session_key, "agentId": "main", "prompt": "Advance the stage."},
                    workspace=workspace,
                )
                write_canonical_checkpoint(workspace, session_key=session_key, next_stage_number=4, next_command="curiosity-cycle")
                turn_end_advanced = call_with_payload(
                    me_anna_ctl.cmd_turn_end,
                    {
                        "turnId": me_anna_ctl.coerce_text(turn_start_adv.get("turnId")),
                        "sessionKey": session_key,
                        "success": True,
                        "prompt": "Advance the stage.",
                        "assistantText": "Stage advanced.",
                        "toolNames": [],
                        "dispatches": [],
                    },
                    workspace=workspace,
                )
                advanced_state = turn_end_advanced.get("stageResumeState") if isinstance(turn_end_advanced.get("stageResumeState"), dict) else {}
                expect(me_anna_ctl.coerce_text(advanced_state.get("status")) == "completed", "advanced checkpoint should mark stage resume completed", failures)
                expect(bool(me_anna_ctl.coerce_text(advanced_state.get("lastCompletedAt"))), "completed stage resume should record lastCompletedAt", failures)
            finally:
                restore_stage_resume_patches(originals)

            notices.clear()
            originals = with_stage_resume_patches()
            try:
                write_canonical_checkpoint(workspace, session_key=session_key, next_stage_number=7, next_command="idle-deliberation-drain")
                for _ in range(3):
                    turn_start_loop = call_turn_start_thin(
                        {"sessionKey": session_key, "agentId": "main", "prompt": "Retry the same stage."},
                        workspace=workspace,
                    )
                    turn_end_loop = call_with_payload(
                        me_anna_ctl.cmd_turn_end,
                        {
                            "turnId": me_anna_ctl.coerce_text(turn_start_loop.get("turnId")),
                            "sessionKey": session_key,
                            "success": True,
                            "prompt": "Retry the same stage.",
                            "assistantText": "Still waiting on the same stage.",
                            "toolNames": [],
                            "dispatches": [],
                        },
                        workspace=workspace,
                    )
                loop_state = turn_end_loop.get("stageResumeState") if isinstance(turn_end_loop.get("stageResumeState"), dict) else {}
                expect(me_anna_ctl.coerce_text(loop_state.get("status")) == "suppressed", "non-advancing checkpoint should suppress after max attempts", failures)
                expect(bool(notices), "suppressed resume should send a meaningful notice", failures)
            finally:
                restore_stage_resume_patches(originals)

            status_result = me_anna_ctl.cmd_status_deep(argparse.Namespace(workspace=str(workspace)))
            recover_result = me_anna_ctl.cmd_recover_deep(argparse.Namespace(workspace=str(workspace)))
            for result in (status_result, recover_result):
                expect("stageResumeState" in result and isinstance(result.get("stageResumeState"), dict), "status/recover should expose stageResumeState", failures)
                expect("stageResumeSummary" in result, "status/recover should expose stageResumeSummary", failures)
                expect("pendingStageResume" in result, "status/recover should expose pendingStageResume", failures)
                expect("lastStageResumeEvent" in result, "status/recover should expose lastStageResumeEvent", failures)
        finally:
            me_anna_ctl.send_stage_resume_operator_notice = original_notice
            restore_structured_harness()
            conn.close()

        if failures:
            print(f"FAIL {len(failures)}")
            for failure in failures:
                print(f"- {failure}")
            return 1
        print("PASS stage_resume_selftest")
        return 0
    finally:
        shutil.rmtree(workspace, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
