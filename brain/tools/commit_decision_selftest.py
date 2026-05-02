#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import pathlib
import tempfile

import me_anna_commit_decision as commit
import me_anna_evaluation_plan as evaluation
import me_anna_proposal_compiler as proposals


LIVE_TURN_ID = "turn-p18-late-receipt"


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


def candidate(
    proposal_id: str,
    *,
    update_kind: str,
    failure_class: str,
    target_owner: str,
    target_surface: str,
    risk_tier: str,
    approval_required: bool,
    rollback_required: bool,
    mutation_boundary: str,
) -> dict:
    return {
        "kind": "ProposalCandidate",
        "schemaVersion": proposals.PROPOSAL_SCHEMA_VERSION,
        "proposalId": proposal_id,
        "candidateHash": f"hash-{proposal_id}",
        "createdAt": "2026-05-02T09:00:00Z",
        "lastObservedAt": "2026-05-02T09:00:01Z",
        "sourceTraceRefs": [{"traceId": f"trace-{proposal_id}", "turnId": LIVE_TURN_ID, "sessionKey": "agent:main:telegram:direct:685428367"}],
        "recurrenceKey": failure_class,
        "failureClass": failure_class,
        "targetOwner": target_owner,
        "targetSurface": target_surface,
        "targetModule": target_surface or target_owner,
        "candidateUpdateKind": update_kind,
        "problemStatement": f"{failure_class} observed.",
        "proposedChangeSummary": f"Evaluate {update_kind}.",
        "expectedEffect": "Reduce recurrence without widening authority.",
        "riskTier": risk_tier,
        "authorityBoundary": "ProposalCompiler is evidence-only.",
        "approvalRequired": approval_required,
        "proofHints": ["focused_regression_for_recurrence_key"],
        "forbiddenRegressionHints": ["no_prompt_word_semantic_ownership", "no_visible_output_contamination"],
        "rollbackRequiredHint": rollback_required,
        "mutationBoundary": mutation_boundary,
        "status": proposals.STATUS_NEEDS_EVALUATION,
        "confidence": 0.8,
        "dedupeKey": f"dedupe-{proposal_id}",
        "occurrenceCount": 1,
        "highSeverity": risk_tier == "high",
        "futureBacktraceSlots": {
            "operatorEvolutionContract": {"operatorRequestRefs": [f"operator_request:{proposal_id}"], "experimentHypothesis": f"Test {update_kind}."},
            "cfc": {"recurrenceKey": failure_class, "salience": 0.7, "pressure": 0.6},
        },
        "authority": {"maySpeak": False, "mayCommit": False, "mayMutate": False, "semanticOwner": False},
    }


def plan(
    cand: dict,
    *,
    status: str,
    replay_turn: bool = False,
    receipts: list[dict] | None = None,
) -> dict:
    required_proofs = [
        {
            "proofId": f"proof-{cand['proposalId']}",
            "proofKind": "focused_regression",
            "proofHint": "focused_regression_for_recurrence_key",
            "command": r"python brain\tools\proposal_compiler_selftest.py",
            "nonMutating": True,
            "requiresOperatorApproval": False,
            "status": evaluation.PROOF_STATUS_PASSED if status == evaluation.STATUS_PROOF_PASSED else evaluation.PROOF_STATUS_READY,
            "artifactRefs": [],
            "expectedEvidence": ["focused_regression"],
        }
    ]
    replay_refs = []
    if replay_turn:
        required_proofs.append(
            {
                "proofId": f"proof-replay-{cand['proposalId']}",
                "proofKind": "turn_replay_fixture",
                "proofHint": f"replay_turn:{LIVE_TURN_ID}",
                "command": "",
                "nonMutating": True,
                "requiresOperatorApproval": False,
                "status": evaluation.PROOF_STATUS_PASSED if status == evaluation.STATUS_PROOF_PASSED else evaluation.PROOF_STATUS_READY,
                "artifactRefs": [f"brain/_state/lifecycle/turn-state/{LIVE_TURN_ID}.json"],
                "expectedEvidence": [f"replay_turn:{LIVE_TURN_ID}"],
            }
        )
        replay_refs.append(
            {
                "turnId": LIVE_TURN_ID,
                "turnStatePath": f"brain/_state/lifecycle/turn-state/{LIVE_TURN_ID}.json",
                "available": True,
                "sourceRef": f"turn_state:{LIVE_TURN_ID}",
            }
        )
    return {
        "kind": "EvaluationPlan",
        "schemaVersion": evaluation.EVALUATION_SCHEMA_VERSION,
        "evaluationPlanId": f"eval-{cand['proposalId']}",
        "createdAt": "2026-05-02T09:01:00Z",
        "lastUpdatedAt": "2026-05-02T09:02:00Z",
        "sourceProposalId": cand["proposalId"],
        "sourceCandidateHash": cand["candidateHash"],
        "sourceCandidate": evaluation.candidate_summary(cand),
        "riskTier": cand["riskTier"],
        "mutationBoundary": cand["mutationBoundary"],
        "approvalRequired": cand["approvalRequired"],
        "rollbackRequired": cand["rollbackRequiredHint"],
        "requiredProofs": required_proofs,
        "forbiddenRegressions": cand["forbiddenRegressionHints"],
        "replayRefs": replay_refs,
        "liveProofRequirements": [],
        "expectedEvidence": ["proposal_candidate", "focused_regression"],
        "status": status,
        "authorityBoundary": "EvaluationPlan is proof evidence only.",
        "proofRunReceipts": receipts or [],
        "futureBacktraceSlots": evaluation.future_backtrace_slots(cand, status),
        "planKey": evaluation.candidate_plan_key(cand),
        "authority": {"maySpeak": False, "mayCommit": False, "mayMutate": False, "semanticOwner": False},
        "evaluationPlanHash": f"eval-hash-{cand['proposalId']}",
    }


def write_proposal_state(root: pathlib.Path, candidates: list[dict]) -> None:
    by_key = {item["dedupeKey"]: item for item in candidates}
    state = {
        "kind": "ProposalCompilerState",
        "schemaVersion": proposals.PROPOSAL_SCHEMA_VERSION,
        "available": True,
        "lastUpdatedAt": "2026-05-02T09:03:00Z",
        "statePath": str(proposals.PROPOSAL_STATE_REL),
        "eventsPath": str(proposals.PROPOSAL_EVENTS_REL),
        "latestCandidateIds": [item["proposalId"] for item in candidates],
        "candidatesByDedupeKey": by_key,
        "recentCandidates": [{"proposalId": item["proposalId"], "dedupeKey": item["dedupeKey"], "status": item["status"]} for item in candidates],
        "summary": "test proposal state",
        "authorityBoundary": "Proposal candidates are evidence-only.",
    }
    write_json(root / proposals.PROPOSAL_STATE_REL, state)


def write_evaluation_state(root: pathlib.Path, plans: list[dict]) -> None:
    by_key = {item["planKey"]: item for item in plans}
    state = {
        "kind": "EvaluationPlanState",
        "schemaVersion": evaluation.EVALUATION_SCHEMA_VERSION,
        "available": True,
        "lastUpdatedAt": "2026-05-02T09:04:00Z",
        "statePath": str(evaluation.EVALUATION_STATE_REL),
        "eventsPath": str(evaluation.EVALUATION_EVENTS_REL),
        "latestEvaluationPlanIds": [item["evaluationPlanId"] for item in plans],
        "plansByKey": by_key,
        "recentPlans": [evaluation.plan_summary(item) for item in plans],
        "summary": "test evaluation state",
        "authorityBoundary": "Evaluation plans are evidence-only.",
    }
    write_json(root / evaluation.EVALUATION_STATE_REL, state)


def main() -> int:
    failures: list[str] = []
    workspace = build_workspace("p18-commit-")
    write_json(
        workspace / "brain" / "_state" / "lifecycle" / "turn-state" / f"{LIVE_TURN_ID}.json",
        {
            "turnId": LIVE_TURN_ID,
            "deliveryReceiptStatus": "delivered",
            "deliveryMessageId": "3317",
            "telegramDeliveryReceipt": {"status": "delivered", "deliveryMessageId": "3317"},
        },
    )

    live = candidate(
        "prop-live-receipt",
        update_kind="delivery_receipt_persistence",
        failure_class="delivery_receipt_missing_or_failed",
        target_owner="transport_receipt",
        target_surface="delivery_receipt_surface",
        risk_tier="high",
        approval_required=True,
        rollback_required=True,
        mutation_boundary="transport_receipt_persistence_only",
    )
    high = candidate(
        "prop-high-risk",
        update_kind="write_contract_or_outcome_awareness",
        failure_class="write_contract_result_gap",
        target_owner="memory_write_or_doctrine_write",
        target_surface="memory_spine_surface",
        risk_tier="high",
        approval_required=True,
        rollback_required=True,
        mutation_boundary="write_contract_controller_path_only",
    )
    budget = candidate(
        "prop-budget",
        update_kind="budget_context_diet_advisory",
        failure_class="budget_over_target",
        target_owner="budget_policy",
        target_surface="budget_surface",
        risk_tier="low",
        approval_required=False,
        rollback_required=False,
        mutation_boundary="budget_observation_and_context_pack_only",
    )
    missing = candidate(
        "prop-missing-proof",
        update_kind="support_contract_validation",
        failure_class="validation_missing_support",
        target_owner="claim_ledger",
        target_surface="turn_experience_trace_surface",
        risk_tier="medium",
        approval_required=False,
        rollback_required=True,
        mutation_boundary="proposal_evaluation_required_before_any_mutation",
    )
    failed = candidate(
        "prop-proof-failed",
        update_kind="surface_requirement_reconciliation",
        failure_class="surface_requirement_not_opened",
        target_owner="surface_opening",
        target_surface="canonical_identity_spine_surface",
        risk_tier="medium",
        approval_required=False,
        rollback_required=True,
        mutation_boundary="surface_opening_policy_only",
    )
    candidates = [live, high, budget, missing, failed]
    write_proposal_state(workspace, candidates)
    proof_receipt = {
        "kind": "ProofRunReceipt",
        "schemaVersion": evaluation.EVALUATION_SCHEMA_VERSION,
        "proofRunReceiptId": "prr-pass",
        "proofId": "proof-prop-live-receipt",
        "status": evaluation.STATUS_PROOF_PASSED,
        "recordedAt": "2026-05-02T09:05:00Z",
        "summary": "proof passed",
    }
    plans = [
        plan(live, status=evaluation.STATUS_PROOF_PASSED, replay_turn=True, receipts=[proof_receipt]),
        plan(high, status=evaluation.STATUS_PROOF_PASSED, receipts=[proof_receipt]),
        plan(budget, status=evaluation.STATUS_PROOF_PASSED, receipts=[proof_receipt]),
        plan(missing, status=evaluation.STATUS_READY_FOR_PROOF),
        plan(failed, status=evaluation.STATUS_PROOF_FAILED, receipts=[{"proofRunReceiptId": "prr-fail", "status": evaluation.STATUS_PROOF_FAILED, "recordedAt": "2026-05-02T09:06:00Z"}]),
    ]
    write_evaluation_state(workspace, plans)

    result = commit.compile_commit_decisions_from_evaluations(workspace, decided_at="2026-05-02T09:10:00Z")
    require(result.get("status") == "PASS", f"compile should pass: {result}", failures)
    decisions = result.get("decisions", [])
    require(len(decisions) == 5, f"expected five decisions, got {len(decisions)}", failures)
    by_prop = {item.get("sourceProposalId"): item for item in decisions if isinstance(item, dict)}
    require(by_prop["prop-live-receipt"]["decision"] == commit.DECISION_RESOLVED_BY_LATER_EVIDENCE, f"late receipt should resolve: {by_prop['prop-live-receipt']}", failures)
    require(by_prop["prop-live-receipt"]["laterEvidence"].get("deliveryMessageId") == "3317", "resolved receipt must cite delivery id", failures)
    require(by_prop["prop-high-risk"]["decision"] == commit.DECISION_BLOCKED_REQUIRES_OPERATOR_APPROVAL, f"high risk must block: {by_prop['prop-high-risk']}", failures)
    require(by_prop["prop-high-risk"]["status"] == commit.STATUS_BLOCKED_REQUIRES_APPROVAL, "high risk status must block approval", failures)
    require(by_prop["prop-budget"]["decision"] == commit.DECISION_APPROVED_FOR_PATCH_PREPARATION, f"budget should be advisory patch preparation: {by_prop['prop-budget']}", failures)
    require("refusal" not in json.dumps(by_prop["prop-budget"], ensure_ascii=True).lower(), "budget decision must not become refusal policy", failures)
    require(by_prop["prop-missing-proof"]["decision"] == commit.DECISION_DEFERRED_NEEDS_MORE_PROOF, "missing proof must defer", failures)
    require(by_prop["prop-proof-failed"]["decision"] == commit.DECISION_REJECTED_NO_CHANGE, "proof failed must reject no-change", failures)
    require(all(item.get("authority", {}).get("mayMutate") is False and item.get("authority", {}).get("maySpeak") is False for item in decisions), "P18 decisions must not gain mutation/speech authority", failures)

    second = commit.compile_commit_decisions_from_evaluations(workspace, decided_at="2026-05-02T09:11:00Z")
    require(second.get("eventCount") == 0, f"second compile should dedupe without new events: {second.get('eventCount')}", failures)
    state = commit.load_state(workspace)
    require(len(state.get("decisionsByKey", {})) == 5, f"state should contain five deduped decisions: {len(state.get('decisionsByKey', {}))}", failures)

    downgraded_plans = [
        plan(live, status=evaluation.STATUS_READY_FOR_PROOF, replay_turn=False),
        plan(high, status=evaluation.STATUS_PROOF_PASSED, receipts=[proof_receipt]),
        plan(budget, status=evaluation.STATUS_PROOF_PASSED, receipts=[proof_receipt]),
        plan(missing, status=evaluation.STATUS_READY_FOR_PROOF),
        plan(failed, status=evaluation.STATUS_PROOF_FAILED, receipts=[{"proofRunReceiptId": "prr-fail", "status": evaluation.STATUS_PROOF_FAILED, "recordedAt": "2026-05-02T09:06:00Z"}]),
    ]
    write_evaluation_state(workspace, downgraded_plans)
    third = commit.compile_commit_decisions_from_evaluations(workspace, decided_at="2026-05-02T09:12:00Z")
    third_by_prop = {item.get("sourceProposalId"): item for item in third.get("decisions", []) if isinstance(item, dict)}
    require(third_by_prop["prop-live-receipt"]["decision"] == commit.DECISION_RESOLVED_BY_LATER_EVIDENCE, "later-evidence resolution must not be downgraded by a later stale proof-ready plan", failures)
    require(third_by_prop["prop-live-receipt"]["laterEvidence"].get("deliveryMessageId") == "3317", "preserved later-evidence resolution must retain delivery id", failures)

    surface = commit.surface_payload({"sourceCatalog": {"workspace": str(workspace)}})
    fact_ids = {fact.get("factId") for fact in surface.get("facts", []) if isinstance(fact, dict)}
    require(surface.get("surfaceId") == "commit_decision_surface", "surface id mismatch", failures)
    require("commit_decision:latest" in fact_ids and "commit_decision:authority_boundary" in fact_ids, f"surface missing facts: {fact_ids}", failures)
    surface_text = json.dumps(surface, ensure_ascii=True, sort_keys=True)
    require("raw_proof_logs" in surface_text and "full_prompts" in surface_text, "surface must omit raw artifacts by refs", failures)
    require("ProofRunReceipt" not in surface_text, "surface must expose summaries, not full proof receipt payloads", failures)

    if failures:
        for failure in failures:
            print("FAIL", failure)
        return 1
    print("PASS commit_decision_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
