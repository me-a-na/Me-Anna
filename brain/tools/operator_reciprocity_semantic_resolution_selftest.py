#!/usr/bin/env python3
"""Focused selftests for judge-backed operator reciprocity semantic resolution."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl as ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def sample_wait() -> dict:
    return {
        "questionKey": "challenge-selftest",
        "initiativeClass": "challenge",
        "reasonClass": "high_risk_disagreement",
        "title": "Challenge selftest",
        "summary": "Which exact truth should change?",
        "replyRequired": True,
        "followupLevel": 1,
        "openedAt": ctl.now_iso(),
        "lastAskedAt": ctl.now_iso(),
        "nextEligibleAt": "2026-03-01T00:00:00Z",
        "riskClass": "high_risk",
        "shouldPause": True,
        "boundedQuestions": ["Which exact truth should change?"],
    }


def sample_state() -> dict:
    return {
        "summary": "Waiting on the operator to resolve a bounded challenge.",
        "disagreementMemory": [
            {
                "memoryKey": "challenge-selftest",
                "summary": "A bounded disagreement remains active.",
                "disagreementClass": "active",
                "proposalPressure": "high",
            }
        ],
        "relationshipPatternSummaries": {
            "repair_followthrough": "Repair follow-through is mixed but improving.",
        },
        "longHorizonMemory": {
            "summary": "Long-horizon reciprocity remembers one active disagreement cluster.",
        },
    }


def sample_policy() -> dict:
    return {
        "replyResolutionThreshold": 0.55,
        "challengePersistence": "standard",
        "summary": "Default reciprocity policy thresholds are active.",
    }


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="operator-reciprocity-semantic-"))
    original_runner = ctl.run_operator_reciprocity_resolution_judge

    try:
        ctl.run_operator_reciprocity_resolution_judge = lambda _workspace, _parse_input: (
            ctl.normalize_semantic_resolution_state(
                {
                    "available": True,
                    "questionKey": "challenge-selftest",
                    "initiativeClass": "challenge",
                    "status": "resolve",
                    "clearWait": True,
                    "replyTargeted": True,
                    "replySource": "semantic_judge",
                    "confidence": 0.92,
                    "signals": ["judge_resolve"],
                    "summary": "The reply settles the challenge.",
                }
            ),
            "",
            0,
            False,
        )
        resolved = ctl.evaluate_operator_reciprocity_semantic_resolution(
            workspace,
            sample_wait(),
            "No exact truth should change. I agree and this is resolved.",
            policy_adjustments=sample_policy(),
            reciprocity_state=sample_state(),
        )
        expect(ctl.coerce_text(resolved.get("status")) == "resolve", "judge resolve should surface resolve", failures)
        expect(bool(resolved.get("clearWait")), "judge resolve should clear the wait", failures)
        expect(ctl.coerce_text(resolved.get("replySource")) == "semantic_judge", "judge resolve should preserve replySource", failures)

        ctl.run_operator_reciprocity_resolution_judge = lambda _workspace, _parse_input: (
            ctl.normalize_semantic_resolution_state(
                {
                    "available": True,
                    "questionKey": "challenge-selftest",
                    "initiativeClass": "challenge",
                    "status": "partially_resolve",
                    "clearWait": False,
                    "replyTargeted": True,
                    "replySource": "semantic_judge",
                    "confidence": 0.74,
                    "signals": ["judge_partial"],
                    "summary": "The reply partially addresses the challenge.",
                }
            ),
            "",
            0,
            False,
        )
        partial = ctl.evaluate_operator_reciprocity_semantic_resolution(
            workspace,
            sample_wait(),
            "No exact truth should change, but I need one more bounded clarification.",
            policy_adjustments=sample_policy(),
            reciprocity_state=sample_state(),
        )
        expect(ctl.coerce_text(partial.get("status")) == "partially_resolve", "judge partial should surface partially_resolve", failures)
        expect(bool(partial.get("replyTargeted")), "judge partial should stay targeted", failures)

        ctl.run_operator_reciprocity_resolution_judge = lambda _workspace, _parse_input: (
            ctl.normalize_semantic_resolution_state(
                {
                    "available": True,
                    "questionKey": "challenge-selftest",
                    "initiativeClass": "challenge",
                    "status": "contest",
                    "clearWait": False,
                    "replyTargeted": True,
                    "replySource": "semantic_judge",
                    "confidence": 0.79,
                    "signals": ["judge_contest"],
                    "summary": "The reply contests the challenge.",
                }
            ),
            "",
            0,
            False,
        )
        contested = ctl.evaluate_operator_reciprocity_semantic_resolution(
            workspace,
            sample_wait(),
            "No, that truth should not change.",
            policy_adjustments=sample_policy(),
            reciprocity_state=sample_state(),
        )
        expect(ctl.coerce_text(contested.get("status")) == "contest", "judge contest should surface contest", failures)
        expect(bool(contested.get("replyTargeted")), "judge contest should stay targeted", failures)

        ctl.run_operator_reciprocity_resolution_judge = lambda _workspace, _parse_input: (
            ctl.normalize_semantic_resolution_state(
                {
                    "available": True,
                    "questionKey": "challenge-selftest",
                    "initiativeClass": "challenge",
                    "status": "not_resolve",
                    "clearWait": False,
                    "replyTargeted": False,
                    "replySource": "semantic_judge",
                    "confidence": 0.83,
                    "signals": ["judge_unrelated"],
                    "summary": "The reply is unrelated to the active wait.",
                }
            ),
            "",
            0,
            False,
        )
        unrelated = ctl.evaluate_operator_reciprocity_semantic_resolution(
            workspace,
            sample_wait(),
            "What is your current topology?",
            policy_adjustments=sample_policy(),
            reciprocity_state=sample_state(),
        )
        expect(ctl.coerce_text(unrelated.get("status")) == "not_resolve", "unrelated reply should remain not_resolve", failures)
        expect(not bool(unrelated.get("replyTargeted")), "unrelated reply should stay untargeted", failures)

        ctl.run_operator_reciprocity_resolution_judge = lambda _workspace, _parse_input: ({}, "judge unavailable", 0, True)
        fallback = ctl.evaluate_operator_reciprocity_semantic_resolution(
            workspace,
            sample_wait(),
            "Which exact truth should change? No exact truth should change. I agree and this is resolved.",
            policy_adjustments=sample_policy(),
            reciprocity_state=sample_state(),
        )
        expect(ctl.coerce_text(fallback.get("replySource")) == "deterministic_fallback", "judge failure should fall back to deterministic ownership", failures)
        expect(ctl.coerce_text(fallback.get("status")) == "resolve", "deterministic fallback should still resolve a clear repair reply", failures)
        expect("judge_unavailable" in ctl.coerce_string_list(fallback.get("signals"), max_items=8), "judge failure should be visible in signals", failures)
    finally:
        ctl.run_operator_reciprocity_resolution_judge = original_runner

    if failures:
        raise SystemExit("FAIL operator_reciprocity_semantic_resolution_selftest\n- " + "\n- ".join(failures))
    print("PASS operator_reciprocity_semantic_resolution_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
