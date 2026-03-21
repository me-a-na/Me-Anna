#!/usr/bin/env python3
"""Operator reciprocity explicit resolve regression selftest."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl
from compaction_truth_selftest import base_runtime, call_with_payload, seed_turn_plan, store_runtime


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    session_key = "agent:main:telegram:direct:reciprocity-resolve-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="operator-reciprocity-resolve-"))
    original_restore_snapshot = me_anna_ctl.architect_restore_snapshot
    original_existing_paths = me_anna_ctl.architect_existing_paths
    try:
        conn = me_anna_ctl.connect_db(workspace)
        runtime = base_runtime(now_iso, session_key)
        runtime["messageReadiness"] = {"state": "inactive", "reason": ""}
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
        runtime["operatorReciprocity"] = {
            "kind": "operator_reciprocity_state_v1",
            "available": True,
            "presenceState": "waiting_on_challenge_reply",
            "lastOperatorActivityAt": now_iso,
            "silenceClass": "challenge_followup_due",
            "activeQuestion": {},
            "activeChallenge": {
                "questionKey": "challenge-selftest",
                "initiativeClass": "challenge",
                "reasonClass": "high_risk_disagreement",
                "title": "Challenge selftest",
                "summary": "A high-risk clarification is still open.",
                "replyRequired": True,
                "followupLevel": 1,
                "openedAt": now_iso,
                "lastAskedAt": now_iso,
                "nextEligibleAt": "2026-03-01T00:00:00Z",
                "riskClass": "high_risk",
                "shouldPause": True,
                "boundedQuestions": ["Which exact truth should change?"],
            },
            "queuedCheckinCandidate": {},
            "queuedApprovalCandidate": {},
            "followupLevel": 1,
            "nextEligibleAt": "2026-03-01T00:00:00Z",
            "lastContactAt": now_iso,
            "initiativeMode": "strong",
            "summary": "Waiting on the operator to resolve a high-risk challenge.",
            "activeIncident": {
                "initiativeClass": "challenge",
                "reasonClass": "high_risk_disagreement",
                "questionKey": "challenge-selftest",
                "summary": "A high-risk clarification is still open.",
                "nextEligibleAt": "2026-03-01T00:00:00Z",
                "shouldPause": True,
            },
            "answerQualityScore": 0.3,
            "repairQualityScore": 0.3,
            "qualitySignals": [],
            "disagreementMemory": [],
            "proposalOrderingPressure": {"level": "high", "reasons": ["challenge_open"], "summary": "challenge open"},
            "longHorizonMemory": {},
            "semanticResolutionState": {"available": True, "replyTargeted": False, "summary": "Current operator prompt does not target the active reciprocity wait."},
            "policyAdjustments": {
                "questionIntervalMultiplier": 1.0,
                "challengeIntervalMultiplier": 1.0,
                "checkinIntervalMultiplier": 1.0,
                "replyResolutionThreshold": 0.7,
                "challengePersistence": "standard",
            },
            "relationshipPatternSummaries": {},
        }
        store_runtime(conn, runtime)
        me_anna_ctl.write_operator_reciprocity_state(workspace, runtime["operatorReciprocity"])
        seed_turn_plan(conn, turn_id="turn-reciprocity-resolve", session_key=session_key, prompt_preview="Resolve the open challenge.")

        me_anna_ctl.architect_restore_snapshot = lambda _workspace: {"checkedAt": now_iso}
        me_anna_ctl.architect_existing_paths = lambda _workspace, _paths: ["docs/proof-placeholder.md"]

        result = call_with_payload(
            me_anna_ctl.cmd_resolve_operator_wait,
            {
                "sessionKey": session_key,
                "target": "activeChallenge",
                "questionKey": "challenge-selftest",
                "summary": "The operator explicitly resolved this challenge in the restrictive direction.",
                "rationale": "No truth should change and no destructive or runtime mutation is authorized.",
                "sourceRef": "reciprocity-resolve-selftest",
            },
            workspace=workspace,
        )
        expect(result.get("status") == "PASS", "resolve-operator-wait should pass for an active challenge", failures)
        operator_reciprocity = result.get("operatorReciprocity") if isinstance(result.get("operatorReciprocity"), dict) else {}
        active_challenge = operator_reciprocity.get("activeChallenge") if isinstance(operator_reciprocity.get("activeChallenge"), dict) else {}
        expect(not bool(me_anna_ctl.coerce_text(active_challenge.get("questionKey"))), "resolved challenge should be cleared from activeChallenge", failures)
        architect_state = result.get("architectMindState") if isinstance(result.get("architectMindState"), dict) else {}
        dependency_gate = architect_state.get("dependencyGate") if isinstance(architect_state.get("dependencyGate"), dict) else {}
        closure_loop_state = result.get("closureLoopState") if isinstance(result.get("closureLoopState"), dict) else {}
        expect("operator_challenge_open" not in me_anna_ctl.dedupe_strings(dependency_gate.get("blockers"), max_items=8), "operator challenge should no longer block architect dependency gate after resolve", failures)
        expect(me_anna_ctl.coerce_text(closure_loop_state.get("status")) != "blocked", "closure loop should no longer be blocked after explicit resolve", failures)
        expect(
            "blocked operator-facing question before advancement" not in me_anna_ctl.coerce_text(closure_loop_state.get("smallestClosureAction")).lower(),
            "closure loop should no longer point at the blocked operator-facing question after explicit resolve",
            failures,
        )
        blocker_matrix = result.get("criticalBlockerMatrix") if isinstance(result.get("criticalBlockerMatrix"), list) else []
        operator_wait_entry = next((item for item in blocker_matrix if isinstance(item, dict) and me_anna_ctl.coerce_text(item.get("subsystem")) == "operator_wait"), {})
        expect(not bool(operator_wait_entry.get("blocking")), "critical blocker matrix should show operator wait as non-blocking after resolve", failures)
        expect(me_anna_ctl.coerce_text(operator_wait_entry.get("state")) in {"clear", "none"}, "critical blocker matrix should report the operator wait as clear", failures)

        no_wait = call_with_payload(
            me_anna_ctl.cmd_resolve_operator_wait,
            {
                "sessionKey": session_key,
                "target": "activeChallenge",
                "questionKey": "missing-question",
                "sourceRef": "reciprocity-resolve-selftest-missing",
            },
            workspace=workspace,
        )
        expect(no_wait.get("status") == "FAIL", "resolve-operator-wait should fail when no matching wait exists", failures)
    finally:
        me_anna_ctl.architect_restore_snapshot = original_restore_snapshot
        me_anna_ctl.architect_existing_paths = original_existing_paths

    if failures:
        raise SystemExit("FAIL operator_reciprocity_resolve_selftest\n- " + "\n- ".join(failures))
    print("PASS operator_reciprocity_resolve_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
