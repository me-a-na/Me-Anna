#!/usr/bin/env python3
"""Focused proof for tranche-6 11D learning judgment quality."""

from __future__ import annotations

import tempfile
from pathlib import Path

import me_anna_11d


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="me-anna-11d-judgment-quality-") as td:
        workspace = Path(td)
        me_anna_11d.ensure_learning_v2_bootstrap(workspace)

        me_anna_11d.trace_ingest(
            workspace,
            {
                "domain": "self_shape",
                "turnId": "turn-self-shape-1",
                "summary": "first healthy self-shape trace",
                "promptPreview": "what is your name?",
                "actualBehavior": {"assistantText": "My outward name is ME-ANNA."},
                "producerClass": "turn_self_runtime_underuse",
                "producerRef": "judgment_quality_selftest",
                "learningGate": {
                    "available": True,
                    "healthyForLearning": True,
                    "learningEligibility": "healthy",
                    "blockers": [],
                    "source": "selftest",
                    "summary": "healthy self-shape trace",
                },
            },
        )
        me_anna_11d.trace_ingest(
            workspace,
            {
                "domain": "self_shape",
                "turnId": "turn-self-shape-blocked-1",
                "summary": "blocked self-shape trace",
                "producerClass": "turn_self_runtime_underuse",
                "producerRef": "judgment_quality_selftest",
                "learningGate": {
                    "available": True,
                    "healthyForLearning": False,
                    "learningEligibility": "blocked",
                    "blockers": ["final_answer_audit_not_pass"],
                    "source": "selftest",
                    "summary": "blocked self-shape trace",
                },
            },
        )

        first_reconcile = me_anna_11d.reconcile(workspace, source_ref="judgment_quality_first", session_key="judgment_quality_first")
        first_proposals = first_reconcile.get("proposals") if isinstance(first_reconcile.get("proposals"), list) else []
        first_review_queue = first_reconcile.get("reviewQueue") if isinstance(first_reconcile.get("reviewQueue"), dict) else {}
        needs_more_evidence = next((item for item in first_proposals if str(item.get("disposition") or "") == "needs_more_evidence"), {})
        blocked_proposal = next((item for item in first_proposals if str(item.get("disposition") or "") == "blocked_unhealthy_trace"), {})
        expect(bool(needs_more_evidence), "first reconcile should create a needs_more_evidence proposal", failures)
        expect(bool(blocked_proposal), "first reconcile should create a blocked_unhealthy_trace proposal", failures)
        expect(not bool((first_review_queue.get("items") if isinstance(first_review_queue.get("items"), list) else [])), "needs_more_evidence and blocked proposals should stay out of review queue", failures)
        if needs_more_evidence:
            needs_eval = me_anna_11d.evaluate_candidate(workspace, str(needs_more_evidence.get("proposalId") or ""))
            expect(str(needs_eval.get("status") or "") == "DEFER", "needs_more_evidence proposal should evaluate as DEFER", failures)
        if blocked_proposal:
            blocked_eval = me_anna_11d.evaluate_candidate(workspace, str(blocked_proposal.get("proposalId") or ""))
            expect(str(blocked_eval.get("status") or "") == "FAIL", "blocked_unhealthy_trace proposal should evaluate as FAIL", failures)

        me_anna_11d.trace_ingest(
            workspace,
            {
                "domain": "self_shape",
                "turnId": "turn-self-shape-2",
                "summary": "second healthy self-shape trace",
                "promptPreview": "give me your full name",
                "actualBehavior": {"assistantText": "My outward name is ME-ANNA and my core self-handle is a-na."},
                "producerClass": "turn_self_runtime_underuse",
                "producerRef": "judgment_quality_selftest",
                "learningGate": {
                    "available": True,
                    "healthyForLearning": True,
                    "learningEligibility": "healthy",
                    "blockers": [],
                    "source": "selftest",
                    "summary": "second healthy self-shape trace",
                },
            },
        )

        second_reconcile = me_anna_11d.reconcile(workspace, source_ref="judgment_quality_second", session_key="judgment_quality_second")
        second_runtime = second_reconcile.get("runtimeState") if isinstance(second_reconcile.get("runtimeState"), dict) else {}
        second_review_queue = second_reconcile.get("reviewQueue") if isinstance(second_reconcile.get("reviewQueue"), dict) else {}
        review_items = second_review_queue.get("items") if isinstance(second_review_queue.get("items"), list) else []
        ready_for_review = next(
            (
                item
                for item in (second_reconcile.get("proposals") if isinstance(second_reconcile.get("proposals"), list) else [])
                if str(item.get("disposition") or "") == "ready_for_review"
            ),
            {},
        )
        expect(bool(ready_for_review), "second reconcile should create a ready_for_review proposal", failures)
        expect(int(second_runtime.get("reviewReadyCount") or 0) >= 1, "runtime should report reviewReadyCount", failures)
        expect(int(second_runtime.get("needsMoreEvidenceCount") or 0) >= 1, "runtime should report needsMoreEvidenceCount", failures)
        expect(int(second_runtime.get("blockedProposalCount") or 0) >= 1, "runtime should report blockedProposalCount", failures)
        expect(int(second_runtime.get("autoCommitCandidateCount") or 0) == 0, "runtime should not widen auto-commit in this tranche", failures)
        expect(bool(second_runtime.get("latestReviewReadyProposal")), "runtime should surface latestReviewReadyProposal", failures)
        expect(len(review_items) == 1, "review queue should contain exactly the ready_for_review proposal", failures)
        if review_items:
            item = review_items[0] if isinstance(review_items[0], dict) else {}
            expect(str(item.get("proposalClass") or "") == "self_shape_review", "review queue should carry the self_shape_review proposal", failures)
            expect(str(item.get("disposition") or "") == "ready_for_review", "review queue item should preserve disposition", failures)
            expect(bool(item.get("requiredProofKinds")), "review queue item should include required proof kinds", failures)
            expect(bool(item.get("reviewWhyNow")), "review queue item should include reviewWhyNow", failures)
            expect("need" not in " ".join(item.get("missingEvidence") or []).lower(), "review-ready item should not report missing evidence", failures)

    if failures:
        raise SystemExit("FAIL learning_11d_judgment_quality_selftest\n- " + "\n- ".join(failures))
    print("PASS learning_11d_judgment_quality_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
