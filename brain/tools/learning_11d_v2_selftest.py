#!/usr/bin/env python3
"""Focused proof for 11D learning v2 without mutating the real workspace."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import me_anna_11d
import me_anna_self_shape
import me_anna_self_unification


SOURCE_WORKSPACE = Path(__file__).resolve().parents[2]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    active_self_workspace = me_anna_self_unification.read_json(
        SOURCE_WORKSPACE / me_anna_self_unification.ACTIVE_SELF_WORKSPACE_REL,
        me_anna_self_unification.default_active_self_workspace(),
    )
    with tempfile.TemporaryDirectory(prefix="learning-11d-v2-selftest-") as td:
        workspace = Path(td)
        replay_slices_path = workspace / me_anna_11d.REPLAY_SLICES_REL
        replay_slices_path.parent.mkdir(parents=True, exist_ok=True)
        replay_slices_path.write_text(
            json.dumps(
                {
                    "items": [
                        {
                            "candidateId": "legacy-selftest-case",
                            "summary": "legacy replay seed for selftest",
                        }
                    ]
                },
                ensure_ascii=True,
            ),
            encoding="utf-8",
        )

        self_shape_state = me_anna_self_shape.bootstrap_self_shape_state(
            workspace,
            {"activeSelfWorkspace": active_self_workspace},
        )
        require(bool(self_shape_state.get("available")), "self shape state must be bootstrapped")
        require(bool(self_shape_state.get("selfShapeId")), "self shape state must have selfShapeId")
        require(bool(self_shape_state.get("inventoryId")), "self shape state must have inventoryId")

        me_anna_11d.ensure_learning_v2_bootstrap(workspace)
        state = me_anna_11d.import_legacy_evidence(workspace)
        require(bool(state.get("legacyImported")), "legacy evidence must be imported")

        trace_result = me_anna_11d.trace_ingest(
            workspace,
            {
                "domain": "self_shape",
                "turnId": "learning-v2-selftest-turn",
                "sessionKey": "agent:main:anon:learning-v2-selftest",
                "sourceLane": "main",
                "summary": "Self-shape proof trace for the canonical identity path.",
                "promptPreview": "what is your name? and how do i call you usually?",
                "actualBehavior": {
                    "assistantText": "My outward name is ME-ANNA. My core self-handle is a-na.",
                },
                "sourceRefs": [str(me_anna_self_shape.SELF_SHAPE_STATE_REL)],
                "producerClass": "turn_self_runtime_underuse",
                "producerRef": "learning_11d_v2_selftest",
                "learningGate": {
                    "available": True,
                    "healthyForLearning": True,
                    "learningEligibility": "healthy",
                    "blockers": [],
                    "source": "selftest",
                    "summary": "healthy selftest trace",
                },
            },
        )
        trace = trace_result.get("trace") if isinstance(trace_result.get("trace"), dict) else {}
        require(bool(trace.get("traceId")), "trace ingestion must produce a traceId")
        require(bool(((trace.get("learningGate") or {}) if isinstance(trace.get("learningGate"), dict) else {}).get("healthyForLearning")), "trace ingestion must preserve healthy learning gate")

        me_anna_11d.trace_ingest(
            workspace,
            {
                "domain": "self_shape",
                "turnId": "learning-v2-selftest-turn-2",
                "sessionKey": "agent:main:anon:learning-v2-selftest",
                "sourceLane": "main",
                "summary": "Second self-shape proof trace to satisfy minimum healthy evidence.",
                "promptPreview": "give me your full name",
                "actualBehavior": {
                    "assistantText": "My outward name is ME-ANNA and my core self-handle is a-na.",
                },
                "sourceRefs": [str(me_anna_self_shape.SELF_SHAPE_STATE_REL)],
                "producerClass": "turn_self_runtime_underuse",
                "producerRef": "learning_11d_v2_selftest",
                "learningGate": {
                    "available": True,
                    "healthyForLearning": True,
                    "learningEligibility": "healthy",
                    "blockers": [],
                    "source": "selftest",
                    "summary": "second healthy selftest trace",
                },
            },
        )

        proposals = me_anna_11d.synthesize_candidates(workspace)
        require(bool(proposals), "synthesized proposals must not be empty")
        proposal = next((item for item in proposals if str(item.get("disposition") or "") == "ready_for_review"), proposals[0])
        require(bool(proposal.get("proposalId")), "proposal must have proposalId")
        require(str(proposal.get("proposalClass") or "") == "self_shape_review", "self-shape judgment proposal should use self_shape_review")
        require(str(proposal.get("disposition") or "") == "ready_for_review", "two healthy self-shape traces should yield a review-ready proposal")

        eval_result = me_anna_11d.evaluate_candidate(workspace, str(proposal.get("proposalId")))
        require(str(eval_result.get("status") or "") == "PASS", "proposal eval must pass")
        require(bool((eval_result.get("reviewItem") or {}).get("proposalId")), "review-ready proposal should emit a review item")

        committed = {}

        review = me_anna_11d.review_state(workspace)
        require(bool(review.get("learningTraceState")), "review state must include learningTraceState")
        require(bool(review.get("selfShapeFindingState")), "review state must include selfShapeFindingState")
        require(bool(review.get("learningProposalState")), "review state must include learningProposalState")
        require(bool(review.get("learningEvalState")), "review state must include learningEvalState")
        require(bool(review.get("learningDecisionState")), "review state must include learningDecisionState")
        require(bool(review.get("reviewReadyCount")), "runtime should surface at least one review-ready proposal")

        print(
            json.dumps(
                {
                    "status": "PASS",
                    "selfShapeId": self_shape_state.get("selfShapeId"),
                    "inventoryId": self_shape_state.get("inventoryId"),
                    "traceId": trace.get("traceId"),
                    "proposalId": proposal.get("proposalId"),
                    "proposalDisposition": proposal.get("disposition"),
                    "evalStatus": eval_result.get("status"),
                    "commitStatus": committed.get("status") if committed else "SKIP",
                    "learningSummary": review.get("learningSummary"),
                },
                ensure_ascii=True,
            )
        )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(json.dumps({"status": "FAIL", "reason": str(exc)}, ensure_ascii=True))
        raise SystemExit(1)
