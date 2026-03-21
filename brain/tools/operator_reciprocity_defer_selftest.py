#!/usr/bin/env python3
"""Operator reciprocity explicit defer regression selftest."""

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
    session_key = "agent:main:telegram:direct:reciprocity-defer-selftest"
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="operator-reciprocity-defer-"))
    original_restore_snapshot = me_anna_ctl.architect_restore_snapshot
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
            "approvalBoundaryState": "",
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
        seed_turn_plan(conn, turn_id="turn-reciprocity-defer", session_key=session_key, prompt_preview="Defer the open challenge.")

        me_anna_ctl.architect_restore_snapshot = lambda _workspace: {"checkedAt": now_iso}

        result = call_with_payload(
            me_anna_ctl.cmd_defer_operator_wait,
            {
                "sessionKey": session_key,
                "target": "activeChallenge",
                "questionKey": "challenge-selftest",
                "summary": "High-risk clarification explicitly deferred from the current frontier.",
                "rationale": "The question remains real, but it is preserved as parked follow-up instead of blocking the current frontier.",
                "sourceRef": "reciprocity-defer-selftest",
            },
            workspace=workspace,
        )
        expect(result.get("status") == "PASS", "defer-operator-wait should pass for an active challenge", failures)
        operator_reciprocity = result.get("operatorReciprocity") if isinstance(result.get("operatorReciprocity"), dict) else {}
        active_challenge = operator_reciprocity.get("activeChallenge") if isinstance(operator_reciprocity.get("activeChallenge"), dict) else {}
        expect(me_anna_ctl.coerce_text(active_challenge.get("questionKey")) == "challenge-selftest", "deferred challenge should preserve question key", failures)
        expect(not bool(active_challenge.get("dueNow")), "deferred challenge should no longer be due now", failures)
        expect(me_anna_ctl.operator_reciprocity_wait_is_parked(active_challenge), "deferred challenge should be parked", failures)
        expect(me_anna_ctl.coerce_text(active_challenge.get("followThroughState")) == "explicitly_deferred", "deferred challenge should record explicit defer follow-through state", failures)
        expect("parked" in me_anna_ctl.coerce_text(result.get("operatorReciprocitySummary")).lower(), "operator reciprocity summary should report the challenge as parked", failures)
        architect_state = result.get("architectMindState") if isinstance(result.get("architectMindState"), dict) else {}
        dependency_gate = architect_state.get("dependencyGate") if isinstance(architect_state.get("dependencyGate"), dict) else {}
        closure_loop_state = result.get("closureLoopState") if isinstance(result.get("closureLoopState"), dict) else {}
        expect("operator_challenge_open" not in me_anna_ctl.dedupe_strings(dependency_gate.get("blockers"), max_items=8), "operator challenge should no longer block architect dependency gate after defer", failures)
        expect(
            "blocked operator-facing question before advancement" not in me_anna_ctl.coerce_text(closure_loop_state.get("smallestClosureAction")).lower(),
            "closure loop should no longer point at the operator-facing challenge after explicit defer",
            failures,
        )

        no_wait = call_with_payload(
            me_anna_ctl.cmd_defer_operator_wait,
            {
                "sessionKey": session_key,
                "target": "activeQuestion",
                "questionKey": "missing-question",
                "sourceRef": "reciprocity-defer-selftest-missing",
            },
            workspace=workspace,
        )
        expect(no_wait.get("status") == "FAIL", "defer-operator-wait should fail when no matching wait exists", failures)
    finally:
        me_anna_ctl.architect_restore_snapshot = original_restore_snapshot

    if failures:
        raise SystemExit("FAIL operator_reciprocity_defer_selftest\n- " + "\n- ".join(failures))
    print("PASS operator_reciprocity_defer_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
