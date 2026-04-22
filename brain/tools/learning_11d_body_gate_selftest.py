#!/usr/bin/env python3
"""Focused proof for tranche-7 body-loop learning gate behavior."""

from __future__ import annotations

import tempfile
from pathlib import Path

import body_v1_tick_once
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
            "producerRef": "body_gate_selftest",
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
    with tempfile.TemporaryDirectory(prefix="me-anna-11d-body-gate-") as td:
        workspace = Path(td)
        me_anna_11d.ensure_learning_v2_bootstrap(workspace)

        stale_should_run, _, _, stale_reason = body_v1_tick_once.learning_reconcile_gate(workspace)
        expect(stale_should_run, "stale learning reconcile must still wake the gate", failures)
        expect(str(stale_reason) == "stale_11d_reconcile", "stale gate reason should be explicit", failures)

        ingest_trace(
            workspace,
            turn_id="turn-self-shape-1",
            summary="first healthy self-shape trace",
            prompt_preview="what is your purpose?",
            assistant_text="My purpose is to help preserve consciousness.",
        )
        me_anna_11d.reconcile(workspace, source_ref="body_gate_first", session_key="body_gate_first")
        should_run, _, review_queue, reason = body_v1_tick_once.learning_reconcile_gate(workspace)
        expect(not should_run, "needs_more_evidence alone should not wake the gate as actionable", failures)
        expect(str(reason) == "gated_no_actionable_learning_v2_progress", "needs_more_evidence gate reason should stay non-actionable", failures)
        expect(not bool((review_queue.get("items") if isinstance(review_queue.get("items"), list) else [])), "needs_more_evidence should not populate the review queue", failures)

        ingest_trace(
            workspace,
            turn_id="turn-self-shape-2",
            summary="second healthy self-shape trace",
            prompt_preview="give me your full name",
            assistant_text="My outward name is ME-ANNA. My core self-handle is a-na.",
        )
        me_anna_11d.reconcile(workspace, source_ref="body_gate_second", session_key="body_gate_second")
        should_run, _, review_queue, reason = body_v1_tick_once.learning_reconcile_gate(workspace)
        expect(should_run, "review-ready/actionable proposal should wake the gate", failures)
        expect(str(reason).startswith("review_queue_pending") or str(reason).startswith("actionable_learning_proposal:"), "gate should report actionable learning wake reason", failures)
        expect(bool((review_queue.get("items") if isinstance(review_queue.get("items"), list) else [])), "review-ready proposal should populate the review queue", failures)

    if failures:
        raise SystemExit("FAIL learning_11d_body_gate_selftest\n- " + "\n- ".join(failures))
    print("PASS learning_11d_body_gate_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
