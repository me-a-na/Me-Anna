#!/usr/bin/env python3
"""Blocked message readiness explicit resolution regression selftest."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl
from compaction_truth_selftest import base_runtime, call_with_payload, seed_turn_plan, store_runtime


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def seed_gate_commitments(conn, session_key: str) -> None:
    me_anna_ctl.record_commitments(
        conn,
        session_key,
        "turn-gate-selftest",
        [
            {
                "title": me_anna_ctl.ACTIVE_GATE_WRAPPER_TITLE,
                "detail": "Gate wrapper is active.",
                "nextAction": "Review the wrapper after blocker reconciliation.",
                "ownerRole": "main",
            },
            {
                "title": me_anna_ctl.ACTIVE_GATE_PREREQUISITE_TITLE,
                "detail": "Blocked readiness still needs explicit reconciliation.",
                "nextAction": "Resolve the blocked readiness before advancement.",
                "ownerRole": "main",
            },
        ],
    )


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    session_key = "agent:main:telegram:direct:blocked-message-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="blocked-message-resolution-"))
    original_restore_snapshot = me_anna_ctl.architect_restore_snapshot
    original_existing_paths = me_anna_ctl.architect_existing_paths
    try:
        conn = me_anna_ctl.connect_db(workspace)
        runtime = base_runtime(now_iso, session_key)
        runtime["messageReadiness"] = {
            "state": "blocked",
            "reason": "blocked by prerequisite: " + me_anna_ctl.ACTIVE_GATE_PREREQUISITE_TITLE,
            "resolutionState": {},
        }
        runtime["operatorReciprocity"] = {"activeChallenge": {}, "activeQuestion": {}, "summary": ""}
        runtime["externalConsequenceState"] = {
            "kind": "me_anna_external_consequence_state_v1",
            "available": True,
            "activeItems": [],
            "staleItems": [],
            "rejectedItems": [],
            "summary": "",
            "approvalBoundaryState": "none",
        }
        runtime["capabilityGapQueue"] = {
            "kind": "me_anna_capability_gap_queue_v1",
            "available": True,
            "entries": [],
            "summary": "",
        }
        store_runtime(conn, runtime)
        seed_turn_plan(conn, turn_id="turn-gate-selftest", session_key=session_key, prompt_preview="Reconcile blocked message readiness.")
        seed_gate_commitments(conn, session_key)

        me_anna_ctl.architect_restore_snapshot = lambda _workspace: {"checkedAt": now_iso}
        me_anna_ctl.architect_existing_paths = lambda _workspace, _paths: ["docs/proof-placeholder.md"]

        resolved = call_with_payload(
            me_anna_ctl.cmd_reconcile_message_readiness,
            {
                "sessionKey": session_key,
                "outcome": "resolved",
                "summary": "Blocked readiness is reconciled and the wrapper can move again.",
                "rationale": "The blocker is explicitly cleared.",
                "sourceRef": "blocked-message-resolution-selftest",
            },
            workspace=workspace,
        )
        expect(resolved.get("status") == "PASS", "resolved readiness reconciliation should pass", failures)
        resolved_state = resolved.get("blockedMessageResolutionState") if isinstance(resolved.get("blockedMessageResolutionState"), dict) else {}
        expect(me_anna_ctl.coerce_text(resolved_state.get("outcome")) == "resolved", "resolved outcome should persist", failures)
        message_readiness = resolved.get("messageReadiness") if isinstance(resolved.get("messageReadiness"), dict) else {}
        expect(me_anna_ctl.coerce_text(message_readiness.get("state")) == "ready_for_review", "resolved readiness should become ready_for_review", failures)
        architect_state = resolved.get("architectMindState") if isinstance(resolved.get("architectMindState"), dict) else {}
        dependency_gate = architect_state.get("dependencyGate") if isinstance(architect_state.get("dependencyGate"), dict) else {}
        expect("blocked_message_readiness" not in me_anna_ctl.dedupe_strings(dependency_gate.get("blockers"), max_items=8), "resolved readiness should not leave blocked_message_readiness in architect blockers", failures)
        blocker_matrix = resolved.get("criticalBlockerMatrix") if isinstance(resolved.get("criticalBlockerMatrix"), list) else []
        readiness_entry = next((item for item in blocker_matrix if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("subsystem")) == "message_readiness"), {})
        expect(not bool(readiness_entry.get("blocking")), "critical blocker matrix should show message readiness as non-blocking after resolve", failures)

        deferred = call_with_payload(
            me_anna_ctl.cmd_reconcile_message_readiness,
            {
                "sessionKey": session_key,
                "outcome": "deferred",
                "summary": "Blocked readiness is explicitly deferred under a stop boundary.",
                "rationale": "The blocker remains real but is parked for later review.",
                "sourceRef": "blocked-message-resolution-selftest-deferred",
            },
            workspace=workspace,
        )
        expect(deferred.get("status") == "PASS", "deferred readiness reconciliation should pass", failures)
        deferred_state = deferred.get("blockedMessageResolutionState") if isinstance(deferred.get("blockedMessageResolutionState"), dict) else {}
        expect(me_anna_ctl.coerce_text(deferred_state.get("outcome")) == "deferred", "deferred outcome should persist", failures)
        deferred_readiness = deferred.get("messageReadiness") if isinstance(deferred.get("messageReadiness"), dict) else {}
        expect(me_anna_ctl.coerce_text(deferred_readiness.get("state")) == "deferred", "deferred readiness should become deferred", failures)
        deferred_architect = deferred.get("architectMindState") if isinstance(deferred.get("architectMindState"), dict) else {}
        deferred_dependency_gate = deferred_architect.get("dependencyGate") if isinstance(deferred_architect.get("dependencyGate"), dict) else {}
        expect("blocked_message_readiness" not in me_anna_ctl.dedupe_strings(deferred_dependency_gate.get("blockers"), max_items=8), "deferred readiness should not keep blocked_message_readiness as a live blocker", failures)
        deferred_matrix = deferred.get("criticalBlockerMatrix") if isinstance(deferred.get("criticalBlockerMatrix"), list) else []
        deferred_entry = next((item for item in deferred_matrix if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("subsystem")) == "message_readiness"), {})
        expect(not bool(deferred_entry.get("blocking")), "critical blocker matrix should show deferred message readiness as non-blocking", failures)
        expect(me_anna_ctl.coerce_text(deferred_entry.get("state")) == "deferred", "critical blocker matrix should preserve deferred message readiness state", failures)
    finally:
        me_anna_ctl.architect_restore_snapshot = original_restore_snapshot
        me_anna_ctl.architect_existing_paths = original_existing_paths

    if failures:
        raise SystemExit("FAIL blocked_message_resolution_selftest\n- " + "\n- ".join(failures))
    print("PASS blocked_message_resolution_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
