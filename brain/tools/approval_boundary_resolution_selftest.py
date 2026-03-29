#!/usr/bin/env python3
"""Approval-boundary explicit resolution regression selftest."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl
from compaction_truth_selftest import base_runtime, call_with_payload, seed_turn_plan, store_runtime


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def seed_runtime(conn, workspace: pathlib.Path, session_key: str, now_iso: str, *, gap_id: str = "gap-001", proposal_instance_id: str = "proposal-gap-001", boundary_instance_id: str = "boundary-gap-001") -> None:
    runtime = base_runtime(now_iso, session_key)
    proposal_key = me_anna_ctl.approval_request_proposal_key(proposal_instance_id)
    runtime["messageReadiness"] = {"state": "inactive", "reason": "", "resolutionState": {}}
    runtime["externalConsequenceState"] = {
        "kind": "me_anna_external_consequence_state_v1",
        "available": True,
        "activeItems": [
            {
                "kind": "me_anna_external_consequence_observation_v1",
                "observationId": f"approval-{gap_id}",
                "label": "approval_boundary_pending",
                "title": f"Approval boundary {gap_id}",
                "summary": f"Approval boundary remains active for {gap_id}.",
                "effectClass": "approval_boundary",
                "approvalBoundary": "runtime_or_hardware_change_requires_explicit_approval",
                "sourceGapId": gap_id,
                "proposalInstanceId": proposal_instance_id,
                "boundaryInstanceId": boundary_instance_id,
                "evidenceStatus": "direct_evidence",
                "observedAt": now_iso,
            }
        ],
        "staleItems": [],
        "rejectedItems": [],
        "summary": f"Approval boundary remains active for {gap_id}.",
        "approvalBoundaryState": "pending",
    }
    runtime["capabilityGapQueue"] = {
        "kind": "me_anna_capability_gap_queue_v1",
        "available": True,
        "entries": [
            {
                "gapId": gap_id,
                "proposalInstanceId": proposal_instance_id,
                "proposalFingerprint": f"fingerprint-{proposal_instance_id}",
                "title": f"Capability change {gap_id}",
                "approvalBoundary": "runtime_or_hardware_change_requires_explicit_approval",
                "approvalStopAt": "Do not change runtime or hardware without explicit approval.",
                "selectionState": "primary",
                "currentState": "proposed",
                "autonomyClass": "explicit_approval_required",
                "changeClass": "external_agent_or_authority_widening",
                "summary": f"Approval-boundary proposal {gap_id} is still pending.",
            }
        ],
        "summary": f"Capability gap queue carries {gap_id} as the primary approval boundary.",
    }
    runtime["operatorReciprocity"] = {
        "kind": "operator_reciprocity_state_v1",
        "available": True,
        "activeChallenge": {},
        "activeQuestion": {},
        "queuedCheckinCandidate": {},
        "queuedApprovalCandidate": {
            "initiativeClass": "approval_request",
            "reasonClass": "approval_boundary_pending",
            "proposalKey": proposal_key,
            "proposalInstanceId": proposal_instance_id,
            "boundaryInstanceId": boundary_instance_id,
            "sourceGapId": gap_id,
            "title": f"Approval request {gap_id}",
            "summary": f"Approval request for {gap_id} is pending.",
            "approvalBoundary": "runtime_or_hardware_change_requires_explicit_approval",
            "approvalStopAt": "Do not change runtime or hardware without explicit approval.",
            "deliveryState": "queued_only",
        },
        "summary": f"Approval request for {gap_id} is pending.",
    }
    store_runtime(conn, runtime)
    me_anna_ctl.write_capability_gap_queue_state(workspace, runtime["capabilityGapQueue"])
    me_anna_ctl.write_operator_reciprocity_state(workspace, runtime["operatorReciprocity"])
    seed_turn_plan(conn, turn_id=f"turn-{gap_id}", session_key=session_key, prompt_preview="Reconcile the approval boundary.")


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    session_key = "agent:main:telegram:direct:approval-boundary-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="approval-boundary-resolution-"))
    original_restore_snapshot = me_anna_ctl.architect_restore_snapshot
    original_existing_paths = me_anna_ctl.architect_existing_paths
    try:
        conn = me_anna_ctl.connect_db(workspace)
        seed_runtime(conn, workspace, session_key, now_iso)
        me_anna_ctl.architect_restore_snapshot = lambda _workspace: {"checkedAt": now_iso}
        me_anna_ctl.architect_existing_paths = lambda _workspace, _paths: ["docs/proof-placeholder.md"]

        resolved = call_with_payload(
            me_anna_ctl.cmd_reconcile_approval_boundary,
            {
                "sessionKey": session_key,
                "outcome": "resolved",
                "summary": "The active approval-boundary blocker was explicitly resolved.",
                "rationale": "This request is closed for the current blocker identity.",
                "sourceRef": "approval-boundary-resolution-selftest",
            },
            workspace=workspace,
        )
        expect(resolved.get("status") == "PASS", "resolved approval-boundary reconciliation should pass", failures)
        resolution_state = resolved.get("approvalBoundaryResolutionState") if isinstance(resolved.get("approvalBoundaryResolutionState"), dict) else {}
        expect(me_anna_ctl.coerce_text(resolution_state.get("outcome")) == "resolved", "resolved approval-boundary outcome should persist", failures)
        consequence_state = resolved.get("externalConsequenceState") if isinstance(resolved.get("externalConsequenceState"), dict) else {}
        expect(me_anna_ctl.coerce_text(consequence_state.get("approvalBoundaryState")) == "none", "resolved approval-boundary should demote blocker state to none for the same identity", failures)
        blocker_matrix = resolved.get("criticalBlockerMatrix") if isinstance(resolved.get("criticalBlockerMatrix"), list) else []
        approval_entry = next((item for item in blocker_matrix if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("subsystem")) == "approval_boundary"), {})
        expect(not bool(approval_entry.get("blocking")), "critical blocker matrix should show approval boundary as non-blocking after resolve", failures)
        expect(me_anna_ctl.coerce_text(approval_entry.get("state")) == "resolved", "critical blocker matrix should preserve resolved approval-boundary state", failures)

        deferred = call_with_payload(
            me_anna_ctl.cmd_reconcile_approval_boundary,
            {
                "sessionKey": session_key,
                "outcome": "deferred",
                "summary": "The active approval-boundary blocker was explicitly deferred.",
                "rationale": "The request remains real but parked for later revisit.",
                "sourceRef": "approval-boundary-resolution-selftest-deferred",
            },
            workspace=workspace,
        )
        expect(deferred.get("status") == "PASS", "deferred approval-boundary reconciliation should pass", failures)
        deferred_state = deferred.get("approvalBoundaryResolutionState") if isinstance(deferred.get("approvalBoundaryResolutionState"), dict) else {}
        expect(me_anna_ctl.coerce_text(deferred_state.get("outcome")) == "deferred", "deferred approval-boundary outcome should persist", failures)
        deferred_matrix = deferred.get("criticalBlockerMatrix") if isinstance(deferred.get("criticalBlockerMatrix"), list) else []
        deferred_entry = next((item for item in deferred_matrix if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("subsystem")) == "approval_boundary"), {})
        expect(not bool(deferred_entry.get("blocking")), "critical blocker matrix should show deferred approval boundary as non-blocking", failures)
        expect(me_anna_ctl.coerce_text(deferred_entry.get("state")) == "deferred", "critical blocker matrix should preserve deferred approval-boundary state", failures)

        seed_runtime(conn, workspace, session_key, now_iso, gap_id="gap-002", proposal_instance_id="proposal-gap-002", boundary_instance_id="boundary-gap-002")
        runtime = me_anna_ctl.load_runtime_state(conn, me_anna_ctl.load_policy(workspace))
        runtime = me_anna_ctl.apply_approval_boundary_resolution_runtime_state(
            runtime,
            me_anna_ctl.load_approval_boundary_resolution_state(workspace),
        )
        runtime = me_anna_ctl.apply_critical_blocker_matrix_runtime(
            runtime,
            me_anna_ctl.build_critical_blocker_matrix(conn, workspace, runtime),
        )
        matrix_after_new_identity = runtime.get("criticalBlockerMatrix") if isinstance(runtime.get("criticalBlockerMatrix"), list) else []
        new_entry = next((item for item in matrix_after_new_identity if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("subsystem")) == "approval_boundary"), {})
        expect(bool(new_entry.get("blocking")), "a new approval-boundary identity should reopen blocking even after the old identity was resolved/deferred", failures)
        expect(me_anna_ctl.coerce_text(new_entry.get("state")) == "pending", "new approval-boundary identity should report pending", failures)
    finally:
        me_anna_ctl.architect_restore_snapshot = original_restore_snapshot
        me_anna_ctl.architect_existing_paths = original_existing_paths

    if failures:
        raise SystemExit("FAIL approval_boundary_resolution_selftest\n- " + "\n- ".join(failures))
    print("PASS approval_boundary_resolution_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
