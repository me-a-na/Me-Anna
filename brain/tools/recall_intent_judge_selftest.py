#!/usr/bin/env python3
"""Focused selftest for the recall intent judge contract."""

from __future__ import annotations

import codex_recall_intent_judge as judge


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def sample_input(prompt_text: str) -> dict:
    return {
        "prompt_text": prompt_text,
        "controller_state_prompt": False,
        "explicit_forensics_requested": False,
        "deterministic_hints": {
            "name_meaning_memory_hint": "told you your name means" in prompt_text.lower(),
            "time_window_hint": "",
            "mentions_remember": "remember" in prompt_text.lower(),
            "mentions_told_you": "told you" in prompt_text.lower(),
            "mentions_name_meaning": "name mean" in prompt_text.lower() or "me-anna mean" in prompt_text.lower(),
        },
    }


def main() -> int:
    failures: list[str] = []

    fallback = judge.derive_fallback_decision(sample_input("what does your name mean?"))
    expect(fallback["recall_query_class"] == "none", "fallback should not force recall on a plain present-tense name-meaning prompt", failures)

    identity = judge.finalize_decision(
        {
            "recall_query_class": "controller_truth_only",
            "confidence": 0.95,
            "rationale_short": "The prompt asks for current self-meaning, not remembered prior teaching.",
        },
        sample_input("do you know what your name means? what me-anna means?"),
    )
    expect(identity["recall_query_class"] == "controller_truth_only", "plain name-meaning prompt should stay controller_truth_only", failures)

    durable = judge.finalize_decision(
        {
            "recall_query_class": "durable_semantic",
            "confidence": 0.96,
            "rationale_short": "The prompt explicitly asks what the operator previously taught about the name's meaning.",
        },
        sample_input("do you remember what I told you your name means?"),
    )
    expect(durable["recall_query_class"] == "durable_semantic", "explicit taught/remembered name-meaning prompt should stay durable_semantic", failures)

    history = judge.finalize_decision(
        {
            "recall_query_class": "history_archive",
            "confidence": 0.91,
            "rationale_short": "The prompt explicitly asks for historical recall.",
        },
        sample_input("what happened on 2026-04-08?"),
    )
    expect(history["recall_query_class"] == "history_archive", "dated recall prompt should stay history_archive", failures)

    none_case = judge.finalize_decision(
        {
            "recall_query_class": "none",
            "confidence": 0.78,
            "rationale_short": "The prompt does not request memory recall.",
        },
        sample_input("please write a concise reply"),
    )
    expect(none_case["recall_query_class"] == "none", "non-recall prompt should stay none", failures)

    if failures:
        raise SystemExit("FAIL recall_intent_judge_selftest\n- " + "\n- ".join(failures))
    print("PASS recall_intent_judge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
