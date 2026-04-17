#!/usr/bin/env python3
"""Focused selftest for the operator reciprocity resolution judge contract."""

from __future__ import annotations

import codex_operator_reciprocity_resolution_judge as judge


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def sample_input() -> dict:
    return {
        "prompt_text": "No exact truth should change. I agree and this is resolved.",
        "active_wait": {
            "questionKey": "challenge-selftest",
            "initiativeClass": "challenge",
            "reasonClass": "high_risk_disagreement",
            "title": "Challenge selftest",
            "summary": "Which exact truth should change?",
            "boundedQuestions": ["Which exact truth should change?"],
            "riskClass": "high_risk",
            "shouldPause": True,
            "followupLevel": 1,
        },
        "transcript_evidence": {
            "summary": "Transcript anchor matched the active challenge context.",
            "matchedPaths": ["brain/_state/lifecycle/operator-reciprocity-events.jsonl"],
            "transcriptPaths": ["brain/_state/lifecycle/operator-reciprocity-events.jsonl"],
            "promptOverlapScore": 0.61,
            "transcriptOverlapScore": 0.58,
        },
        "policy_adjustments": {
            "replyResolutionThreshold": 0.55,
            "challengePersistence": "standard",
            "summary": "Default reciprocity policy thresholds are active.",
        },
        "memory_summary": {
            "summary": "Relationship memory currently tracks one bounded disagreement cluster.",
            "longHorizonSummary": "Repair follow-through is mixed but improving.",
            "disagreementItems": [
                {
                    "memoryKey": "challenge-selftest",
                    "summary": "A bounded high-risk disagreement remains open.",
                    "disagreementClass": "active",
                    "proposalPressure": "high",
                }
            ],
            "relationshipPatternSummaries": {
                "repair_followthrough": "Repair follow-through remains mixed.",
            },
        },
    }


def main() -> int:
    failures: list[str] = []

    fallback = judge.derive_fallback_resolution(sample_input())
    expect(fallback["status"] == "not_resolve", "fallback should keep not_resolve", failures)
    expect(not fallback["reply_targeted"], "fallback should not claim the reply was targeted", failures)

    resolved = judge.finalize_resolution(
        {
            "status": "resolve",
            "reply_targeted": True,
            "clear_wait": True,
            "confidence": 0.92,
            "summary": "The reply directly settles the active reciprocity challenge and can clear it.",
            "signals": ["direct_answer", "repair_commitment"],
            "reply_source": "semantic_judge",
        },
        sample_input(),
    )
    expect(resolved["status"] == "resolve", "resolve output should survive validation", failures)
    expect(resolved["clear_wait"], "resolve output should keep clear_wait", failures)

    partial = judge.finalize_resolution(
        {
            "status": "partially_resolve",
            "reply_targeted": True,
            "clear_wait": False,
            "confidence": 0.74,
            "summary": "The reply addresses the challenge but leaves bounded follow-up open.",
            "signals": ["partial_answer"],
            "reply_source": "semantic_judge",
        },
        sample_input(),
    )
    expect(partial["status"] == "partially_resolve", "partial output should survive validation", failures)
    expect(partial["reply_targeted"], "partial output should stay targeted", failures)

    contest = judge.finalize_resolution(
        {
            "status": "contest",
            "reply_targeted": True,
            "clear_wait": False,
            "confidence": 0.79,
            "summary": "The reply contests the active challenge but keeps it open.",
            "signals": ["contest"],
            "reply_source": "semantic_judge",
        },
        sample_input(),
    )
    expect(contest["status"] == "contest", "contest output should survive validation", failures)
    expect(contest["reply_targeted"], "contest output should stay targeted", failures)

    unrelated = judge.finalize_resolution(
        {
            "status": "not_resolve",
            "reply_targeted": False,
            "clear_wait": False,
            "confidence": 0.81,
            "summary": "The reply is unrelated to the active challenge.",
            "signals": ["unrelated_reply"],
            "reply_source": "semantic_judge",
        },
        sample_input(),
    )
    expect(unrelated["status"] == "not_resolve", "unrelated reply should remain not_resolve", failures)
    expect(not unrelated["reply_targeted"], "unrelated reply should stay untargeted", failures)

    repaired = judge.finalize_resolution(
        {
            "status": "contest",
            "reply_targeted": False,
            "clear_wait": True,
            "confidence": 0.67,
            "summary": "",
            "signals": [],
            "reply_source": "",
        },
        sample_input(),
    )
    expect(repaired["status"] == "resolve", "clear_wait should force resolve", failures)
    expect(repaired["reply_targeted"], "clear_wait should force reply_targeted", failures)

    if failures:
        raise SystemExit("FAIL operator_reciprocity_resolution_judge_selftest\n- " + "\n- ".join(failures))
    print("PASS operator_reciprocity_resolution_judge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
