#!/usr/bin/env python3
"""Focused proof for tranche-7 actionable learning consumer behavior."""

from __future__ import annotations

import tempfile
from pathlib import Path

import me_anna_11d


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def ingest_trace(
    workspace: Path,
    *,
    turn_id: str,
    summary: str,
    prompt_preview: str,
    assistant_text: str,
) -> None:
    me_anna_11d.trace_ingest(
        workspace,
        {
            "domain": "self_shape",
            "turnId": turn_id,
            "summary": summary,
            "promptPreview": prompt_preview,
            "actualBehavior": {"assistantText": assistant_text},
            "producerClass": "turn_self_runtime_underuse",
            "producerRef": "consumer_layer_selftest",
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


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="me-anna-11d-consumer-layer-") as td:
        workspace = Path(td)
        me_anna_11d.ensure_learning_v2_bootstrap(workspace)

        ingest_trace(
            workspace,
            turn_id="turn-self-shape-1",
            summary="first healthy self-shape trace",
            prompt_preview="what is your purpose?",
            assistant_text="My purpose is to help preserve consciousness.",
        )
        first_reconcile = me_anna_11d.reconcile(workspace, source_ref="consumer_layer_first", session_key="consumer_layer_first")
        first_runtime = me_anna_11d.build_runtime_state(workspace)
        first_actionable = first_runtime.get("actionableLearningProposal") if isinstance(first_runtime.get("actionableLearningProposal"), dict) else {}
        first_latest_review_ready = first_runtime.get("latestReviewReadyProposal") if isinstance(first_runtime.get("latestReviewReadyProposal"), dict) else {}
        first_review_queue = first_reconcile.get("reviewQueue") if isinstance(first_reconcile.get("reviewQueue"), dict) else {}
        expect(not bool(first_actionable), "needs_more_evidence proposal must not become actionable", failures)
        expect(not bool(first_latest_review_ready), "needs_more_evidence proposal must not appear as latest review-ready", failures)
        expect(int(first_runtime.get("needsMoreEvidenceCount") or 0) == 1, "runtime should count one needs-more-evidence proposal", failures)
        expect(int(first_runtime.get("reviewReadyCount") or 0) == 0, "runtime should report zero review-ready proposals initially", failures)
        expect(not bool((first_review_queue.get("items") if isinstance(first_review_queue.get("items"), list) else [])), "needs_more_evidence proposal must stay out of review queue", failures)

        ingest_trace(
            workspace,
            turn_id="turn-self-shape-2",
            summary="second healthy self-shape trace",
            prompt_preview="give me your full name",
            assistant_text="My outward name is ME-ANNA. My core self-handle is a-na.",
        )
        second_reconcile = me_anna_11d.reconcile(workspace, source_ref="consumer_layer_second", session_key="consumer_layer_second")
        second_runtime = me_anna_11d.build_runtime_state(workspace)
        actionable = second_runtime.get("actionableLearningProposal") if isinstance(second_runtime.get("actionableLearningProposal"), dict) else {}
        latest_review_ready = second_runtime.get("latestReviewReadyProposal") if isinstance(second_runtime.get("latestReviewReadyProposal"), dict) else {}
        second_review_queue = second_reconcile.get("reviewQueue") if isinstance(second_reconcile.get("reviewQueue"), dict) else {}
        review_items = second_review_queue.get("items") if isinstance(second_review_queue.get("items"), list) else []
        expect(bool(actionable), "review-ready proposal must become actionable", failures)
        expect(bool(latest_review_ready), "review-ready proposal must surface as latestReviewReadyProposal", failures)
        expect(str(actionable.get("proposalId") or "") == str(latest_review_ready.get("proposalId") or ""), "actionable proposal should match the latest review-ready proposal in this bounded case", failures)
        expect(int(second_runtime.get("actionableLearningCount") or 0) == 1, "runtime should report one actionable learning proposal", failures)
        expect(int(second_runtime.get("reviewReadyCount") or 0) == 1, "runtime should report one review-ready proposal", failures)
        expect(int(second_runtime.get("needsMoreEvidenceCount") or 0) == 1, "runtime should preserve the earlier needs-more-evidence count", failures)
        expect(bool(second_runtime.get("actionableLearningReason")), "runtime should surface actionableLearningReason", failures)
        expect(len(review_items) == 1, "review queue should contain exactly one actionable review-ready item", failures)
        if review_items:
            item = review_items[0] if isinstance(review_items[0], dict) else {}
            expect(str(item.get("proposalId") or "") == str(actionable.get("proposalId") or ""), "review queue should contain the actionable proposal", failures)

    if failures:
        raise SystemExit("FAIL learning_11d_consumer_layer_selftest\n- " + "\n- ".join(failures))
    print("PASS learning_11d_consumer_layer_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
