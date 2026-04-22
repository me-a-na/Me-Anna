#!/usr/bin/env python3
"""Focused selftest for implementation-awareness review queue metadata."""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="implementation-awareness-review-queue-"))
    conn = core.connect_db(workspace)
    try:
        write_json(
            workspace / "brain" / "_state" / "learning_v2" / "proposals" / "proposal-self-shape.json",
            {
                "proposalId": "proposal-self-shape",
                "domain": "self_shape",
                "proposalClass": "self_shape_review",
                "summary": "Self-shape proposal from trace: what is your name? and how do i call you usually?",
                "targetField": "identitySummary",
                "status": "evaluated_pass",
                "disposition": "ready_for_review",
                "evaluationPlan": {
                    "requiredProofKinds": [
                        "source_role_integrity",
                        "canonical_inventory_consistency",
                        "replay_matrix",
                    ],
                    "missingEvidence": [],
                    "reviewWhyNow": "self_shape finding met the evidence threshold and is ready for controller review.",
                    "operatorApprovalRequired": True,
                    "riskTier": "high",
                },
            },
        )
        delta = core.normalize_implementation_awareness_delta(
            {
                "deltaId": "awdelta-self-shape",
                "deltaClass": "learning_notice",
                "sourceClass": "11d_proposal",
                "sourceRef": "proposal-self-shape",
                "verificationState": "pending_review",
                "truthClass": "learning_evidence",
                "reviewClass": "internal_review",
                "reviewStatus": "pending_review",
                "awarenessImpact": "medium",
                "selfWritebackEligible": False,
                "operatorNoticeEligible": True,
                "summary": "11D produced a live learning proposal: Self-shape proposal from trace: what is your name? and how do i call you usually?",
                "evidencePaths": [str(workspace / "brain" / "_state" / "learning_v2" / "proposals" / "proposal-self-shape.json")],
                "originClass": "system",
                "visibilityClass": "internal_only",
                "originRef": "proposal-self-shape",
            }
        )
        queue_meta = core.queue_implementation_awareness_review(
            conn,
            workspace,
            delta,
            session_key="agent:main:test",
        )
        queue_item = core.fetch_idle_queue_item(conn, str(queue_meta.get("queueId") or "")) or {}
        detail = queue_item.get("detail") if isinstance(queue_item.get("detail"), dict) else {}
        expect(str(detail.get("learningProposalDomain") or "") == "self_shape", "queue detail should carry learning proposal domain", failures)
        expect(str(detail.get("learningProposalClass") or "") == "self_shape_review", "queue detail should carry learning proposal class", failures)
        expect(str(detail.get("learningProposalDisposition") or "") == "ready_for_review", "queue detail should carry learning proposal disposition", failures)
        expect(str(detail.get("learningProposalRiskTier") or "") == "high", "queue detail should carry learning proposal risk tier", failures)
        expect(bool(detail.get("learningProposalOperatorApprovalRequired")), "queue detail should carry operator approval requirement", failures)
        expect(
            detail.get("learningProposalRequiredProofKinds") == ["source_role_integrity", "canonical_inventory_consistency", "replay_matrix"],
            "queue detail should carry required proof kinds",
            failures,
        )
        expect(
            str(detail.get("learningProposalReviewWhyNow") or "") == "self_shape finding met the evidence threshold and is ready for controller review.",
            "queue detail should carry reviewWhyNow",
            failures,
        )
        expect(
            "self-shape refinement" in str(detail.get("operatorSummaryHint") or "").lower(),
            "queue detail should use the typed self-shape operator summary hint",
            failures,
        )
    finally:
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL implementation_awareness_review_queue_selftest\n- " + "\n- ".join(failures))
    print("PASS implementation_awareness_review_queue_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
