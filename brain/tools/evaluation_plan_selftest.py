#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import pathlib
import tempfile

import me_anna_evaluation_plan as evaluation
import me_anna_proposal_compiler as proposals


LIVE_TURN_ID = "bd9061c4-7fa0-41c4-bb95-8a2bcf62fc38"


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_workspace(prefix: str) -> pathlib.Path:
    tmp_root = pathlib.Path(os.environ.get("OPENCLAW_TEST_TMPDIR", r"C:\tmp"))
    tmp_root.mkdir(parents=True, exist_ok=True)
    return pathlib.Path(tempfile.mkdtemp(prefix=prefix, dir=str(tmp_root)))


def live_receipt_candidate() -> dict:
    return {
        "kind": "ProposalCandidate",
        "schemaVersion": proposals.PROPOSAL_SCHEMA_VERSION,
        "proposalId": "prop-09cc6cf3e4d06744",
        "candidateHash": "candidate-hash-live-receipt",
        "createdAt": "2026-05-02T08:00:00Z",
        "lastObservedAt": "2026-05-02T08:10:00Z",
        "sourceTraceRefs": [
            {
                "traceId": "trace-live-receipt",
                "turnId": LIVE_TURN_ID,
                "sessionKey": "agent:main:telegram:direct:685428367",
                "compiledAt": "2026-05-02T08:10:00Z",
            }
        ],
        "recurrenceKey": "delivery_receipt_direct_cli",
        "failureClass": "delivery_receipt_missing_or_failed",
        "targetOwner": "transport_receipt",
        "targetSurface": "delivery_receipt_surface",
        "targetModule": "delivery_receipt_surface",
        "candidateUpdateKind": "delivery_receipt_persistence",
        "problemStatement": "Direct Telegram delivery initially lacked a persisted numeric message id.",
        "proposedChangeSummary": "Evaluate direct receipt persistence proof before any repair decision.",
        "expectedEffect": "Ensure direct delivery receipts persist without widening speech authority.",
        "riskTier": "high",
        "authorityBoundary": "ProposalCompiler is evidence-only.",
        "approvalRequired": True,
        "proofHints": [
            "focused_regression_for_recurrence_key",
            "telegram_receipt_persistence_fixture",
            "surface_fixture:delivery_receipt_surface",
            f"replay_turn:{LIVE_TURN_ID}",
        ],
        "forbiddenRegressionHints": [
            "no_prompt_word_semantic_ownership",
            "no_visible_output_contamination",
            "no_organ_speech_or_authority_widening",
            "no_unapproved_mutation",
        ],
        "rollbackRequiredHint": True,
        "mutationBoundary": "transport_receipt_persistence_only",
        "status": proposals.STATUS_NEEDS_EVALUATION,
        "confidence": 0.82,
        "dedupeKey": "dedupe-live-receipt",
        "occurrenceCount": 1,
        "highSeverity": True,
        "futureBacktraceSlots": {
            "operatorEvolutionContract": {
                "operatorRequestRefs": ["operator_request:receipt_cleanup"],
                "experimentHypothesis": "If direct receipt persistence is repaired, missing message id should not recur.",
            },
            "imaginarium": {"failedTurnRefs": [LIVE_TURN_ID], "ideaSourceRefs": [], "curiosityPressureRef": "proposal_candidate:receipt"},
            "cfc": {"recurrenceKey": "delivery_receipt_direct_cli", "salience": 0.9, "pressure": 0.8, "freshness": "2026-05-02T08:10:00Z"},
            "dreamerLite": {"candidateAction": {"action": "evaluate_proposal", "candidateUpdateKind": "delivery_receipt_persistence"}},
            "dreamerV3": {"experienceTupleReady": True, "activatesLearnedWorldModel": False},
        },
        "authority": {"maySpeak": False, "mayCommit": False, "mayMutate": False, "semanticOwner": False},
    }


def budget_candidate() -> dict:
    return {
        "kind": "ProposalCandidate",
        "schemaVersion": proposals.PROPOSAL_SCHEMA_VERSION,
        "proposalId": "prop-budget-advisory",
        "candidateHash": "candidate-hash-budget",
        "lastObservedAt": "2026-05-02T08:11:00Z",
        "recurrenceKey": "budget_soft_over_target",
        "failureClass": "budget_over_target",
        "targetOwner": "budget_policy",
        "targetSurface": "budget_surface",
        "targetModule": "budget_surface",
        "candidateUpdateKind": "budget_context_diet_advisory",
        "riskTier": "low",
        "approvalRequired": False,
        "proofHints": ["focused_regression_for_recurrence_key", "budget_audit_soft_over_target_fixture"],
        "forbiddenRegressionHints": ["no_visible_output_contamination"],
        "rollbackRequiredHint": False,
        "mutationBoundary": "budget_observation_and_context_pack_only",
        "status": proposals.STATUS_CANDIDATE_ONLY,
        "confidence": 0.64,
        "dedupeKey": "dedupe-budget",
        "occurrenceCount": 1,
        "futureBacktraceSlots": {"cfc": {"recurrenceKey": "budget_soft_over_target"}},
    }


def write_proposal_state(root: pathlib.Path, candidates: list[dict]) -> None:
    by_key = {item["dedupeKey"]: item for item in candidates}
    state = {
        "kind": "ProposalCompilerState",
        "schemaVersion": proposals.PROPOSAL_SCHEMA_VERSION,
        "available": True,
        "lastUpdatedAt": "2026-05-02T08:12:00Z",
        "statePath": str(proposals.PROPOSAL_STATE_REL),
        "eventsPath": str(proposals.PROPOSAL_EVENTS_REL),
        "latestCandidateIds": [item["proposalId"] for item in candidates],
        "candidatesByDedupeKey": by_key,
        "recentCandidates": [
            {"proposalId": item["proposalId"], "dedupeKey": item["dedupeKey"], "status": item["status"]}
            for item in candidates
        ],
        "summary": "test proposal state",
        "authorityBoundary": "Proposal candidates are evidence-only.",
    }
    write_json(root / proposals.PROPOSAL_STATE_REL, state)


def main() -> int:
    failures: list[str] = []
    workspace = build_workspace("p17-eval-")
    turn_state = workspace / "brain" / "_state" / "lifecycle" / "turn-state" / f"{LIVE_TURN_ID}.json"
    write_json(turn_state, {"turnId": LIVE_TURN_ID, "deliveryRefs": {"deliveryMessageId": "3316"}})
    write_proposal_state(workspace, [live_receipt_candidate(), budget_candidate()])

    result = evaluation.compile_evaluation_plans_from_proposals(workspace, compiled_at="2026-05-02T08:20:00Z")
    require(result.get("status") == "PASS", f"compile should pass: {result}", failures)
    plans = result.get("plans", [])
    require(len(plans) == 2, f"expected two plans, got {len(plans)}", failures)
    live_plan = next((item for item in plans if item.get("sourceProposalId") == "prop-09cc6cf3e4d06744"), {})
    require(live_plan.get("status") == evaluation.STATUS_READY_FOR_PROOF, f"live plan should be ready_for_proof: {live_plan.get('status')}", failures)
    require(live_plan.get("approvalRequired") is True and live_plan.get("rollbackRequired") is True, "high-risk plan must require approval and rollback hints", failures)
    proof_hints = {item.get("proofHint") for item in live_plan.get("requiredProofs", []) if isinstance(item, dict)}
    require("telegram_receipt_persistence_fixture" in proof_hints, f"live plan missing receipt proof: {proof_hints}", failures)
    require(f"replay_turn:{LIVE_TURN_ID}" in proof_hints, f"live plan missing replay proof: {proof_hints}", failures)
    require(any(item.get("available") for item in live_plan.get("replayRefs", []) if isinstance(item, dict)), "live replay fixture must be available", failures)
    require(live_plan.get("authority", {}).get("mayMutate") is False and live_plan.get("authority", {}).get("maySpeak") is False, "evaluation plan must be non-authority", failures)

    budget_plan = next((item for item in plans if item.get("sourceProposalId") == "prop-budget-advisory"), {})
    require(budget_plan.get("riskTier") == "low", f"budget plan must remain low risk: {budget_plan}", failures)
    require(budget_plan.get("approvalRequired") is False, "budget advisory must not require approval by default", failures)
    require("refusal" not in json.dumps(budget_plan, ensure_ascii=True).lower(), "budget advisory must not become refusal policy", failures)

    second = evaluation.compile_evaluation_plans_from_proposals(workspace, compiled_at="2026-05-02T08:21:00Z")
    require(second.get("eventCount") == 0, f"second compile should dedupe without new events: {second.get('eventCount')}", failures)
    state = evaluation.load_state(workspace)
    require(len(state.get("plansByKey", {})) == 2, f"deduped state should contain two plans: {len(state.get('plansByKey', {}))}", failures)

    first_proof = live_plan["requiredProofs"][0]
    receipt = evaluation.record_proof_run_receipt(
        workspace,
        live_plan["evaluationPlanId"],
        first_proof["proofId"],
        proof_kind=first_proof["proofKind"],
        command=first_proof["command"],
        exit_status=0,
        status=evaluation.STATUS_PROOF_PASSED,
        summary="Focused proof command passed; raw logs omitted by P17.",
        artifact_refs=["artifact:p17-focused-proof"],
        recorded_at="2026-05-02T08:22:00Z",
    )
    require(receipt.get("status") == "PASS", f"receipt record should pass: {receipt}", failures)
    receipt_text = json.dumps(receipt, ensure_ascii=True, sort_keys=True)
    require("raw logs omitted" in receipt_text and "stdout" not in receipt_text.lower(), "proof receipt must store compact summary only", failures)

    surface = evaluation.surface_payload({"sourceCatalog": {"workspace": str(workspace)}})
    facts = {fact.get("factId") for fact in surface.get("facts", []) if isinstance(fact, dict)}
    require(surface.get("surfaceId") == "evaluation_plan_surface", "surface id mismatch", failures)
    require("evaluation_plan:latest" in facts and "evaluation_plan:authority_boundary" in facts, f"surface missing facts: {facts}", failures)
    surface_text = json.dumps(surface, ensure_ascii=True, sort_keys=True)
    require("raw_command_output" in surface_text and "full_prompts" in surface_text, "surface must omit raw artifacts by refs", failures)
    require("ProofRunReceipt" not in surface_text, "surface must expose compact summaries, not full receipts", failures)

    missing_workspace = build_workspace("p17-missing-")
    missing = live_receipt_candidate()
    missing["proposalId"] = "prop-missing-replay"
    missing["candidateHash"] = "candidate-hash-missing"
    missing["dedupeKey"] = "dedupe-missing"
    missing["proofHints"] = ["focused_regression_for_recurrence_key", "replay_turn:missing-turn"]
    write_proposal_state(missing_workspace, [missing])
    missing_result = evaluation.compile_evaluation_plans_from_proposals(missing_workspace, compiled_at="2026-05-02T08:23:00Z")
    missing_plan = missing_result.get("plans", [{}])[0]
    require(missing_plan.get("status") == evaluation.STATUS_BLOCKED_MISSING_FIXTURE, f"missing replay must block: {missing_plan.get('status')}", failures)

    if failures:
        for failure in failures:
            print("FAIL", failure)
        return 1
    print("PASS evaluation_plan_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
