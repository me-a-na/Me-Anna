#!/usr/bin/env python3
"""Focused selftest for history-archive evidence binding and source-role discipline."""

from __future__ import annotations

import pathlib

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []

    shared_runtime = {
        "historyRecallQuestionRows": [
            {
                "sessionFile": "archive-a.jsonl",
                "at": "2026-04-10T09:00:00Z",
                "text": "who are you?",
                "sourceClass": "operator_message",
                "sourceSpeakerRole": "operator",
                "sourceTurnId": "archive-a|2026-04-10T09:00:00Z|user",
                "sourceSurface": "archive_session",
                "sourceTimestamp": "2026-04-10T09:00:00Z",
                "sourceTextPreview": "who are you?",
                "claimType": "operator_question",
                "claimPolarity": "asked",
                "evidenceStrength": 1.0,
            }
        ],
        "historyRecallPriorAnswerCandidates": [
            {
                "sessionFile": "archive-a.jsonl",
                "questionAt": "2026-04-10T12:00:00Z",
                "answerAt": "2026-04-10T12:00:10Z",
                "question": "what organs do you have?",
                "answer": "I have several same-self different-function organs.",
                "sourceClass": "assistant_message",
                "sourceSpeakerRole": "assistant",
                "sourceTurnId": "archive-a|2026-04-10T12:00:10Z|assistant",
                "sourceSurface": "archive_session",
                "sourceTimestamp": "2026-04-10T12:00:10Z",
                "sourceTextPreview": "I have several same-self different-function organs.",
                "claimType": "assistant_answer",
                "claimPolarity": "asserted",
                "evidenceStrength": 1.0,
            }
        ],
        "historyRecallFailureReplyOnly": "I cannot answer that reliably from the available archive evidence right now. Confidence is unavailable.",
    }

    question_runtime = {
        **shared_runtime,
        "turnSelfPacket": {"promptPreview": "what questions did i ask you so far today?"},
    }
    question_pack = core.build_ordinary_turn_evidence_pack(
        None,  # unused for explicit history-archive packs
        pathlib.Path("."),  # placeholder, not read on explicit history-archive packs
        "what questions did i ask you so far today?",
        semantic_family="history_recall",
        session_key="agent:main:telegram:direct:test",
        runtime=question_runtime,
        explicit_recall_query_class="history_archive",
    )
    question_binding = core.build_ordinary_turn_answer_binding(question_pack, runtime=question_runtime)
    question_facts = question_binding.get("boundHistoricalFacts") if isinstance(question_binding.get("boundHistoricalFacts"), list) else []
    expect(all(str(item.get("factType") or "") == "history_question_row" for item in question_facts if isinstance(item, dict)), "question-list binding should keep only operator question rows", failures)
    expect(all(str(item.get("sourceSpeakerRole") or "") == "operator" for item in question_facts if isinstance(item, dict)), "question-list binding should preserve operator source role", failures)
    expect("operator-authored archive rows" in str(question_binding.get("ambiguityPolicy") or ""), "question-list binding should keep operator-only source-role discipline", failures)

    prior_runtime = {
        **shared_runtime,
        "turnSelfPacket": {"promptPreview": 'what answer did you give before when i asked you "what organs do you have"?'},
    }
    prior_pack = core.build_ordinary_turn_evidence_pack(
        None,
        pathlib.Path("."),
        'what answer did you give before when i asked you "what organs do you have"?',
        semantic_family="history_recall",
        session_key="agent:main:telegram:direct:test",
        runtime=prior_runtime,
        explicit_recall_query_class="history_archive",
    )
    prior_binding = core.build_ordinary_turn_answer_binding(prior_pack, runtime=prior_runtime)
    prior_facts = prior_binding.get("boundHistoricalFacts") if isinstance(prior_binding.get("boundHistoricalFacts"), list) else []
    expect(all(str(item.get("factType") or "") == "history_prior_answer" for item in prior_facts if isinstance(item, dict)), "prior-answer binding should keep only prior assistant answers", failures)
    expect(all(str(item.get("sourceSpeakerRole") or "") == "assistant" for item in prior_facts if isinstance(item, dict)), "prior-answer binding should preserve assistant source role", failures)
    expect("prior assistant answers only" in str(prior_binding.get("ambiguityPolicy") or ""), "prior-answer binding should keep assistant-only source-role discipline", failures)

    failure_runtime = {
        "turnSelfPacket": {"promptPreview": "what is the oldest conversation you remember between me and you, what date?"},
        "historyRecallFailureReplyOnly": "I cannot answer that reliably from the available archive evidence right now. Confidence is unavailable.",
    }
    failure_pack = core.build_ordinary_turn_evidence_pack(
        None,
        pathlib.Path("."),
        "what is the oldest conversation you remember between me and you, what date?",
        semantic_family="history_recall",
        session_key="agent:main:telegram:direct:test",
        runtime=failure_runtime,
        explicit_recall_query_class="history_archive",
    )
    failure_binding = core.build_ordinary_turn_answer_binding(failure_pack, runtime=failure_runtime)
    expect(str(failure_pack.get("historyRecallFailureReplyOnly") or "").startswith("I cannot answer that reliably"), "history-archive pack should retain the bounded failure line", failures)
    expect(str(failure_binding.get("ambiguityPolicy") or "").startswith("I cannot answer that reliably"), "history-archive binding should carry the bounded failure line when no archive facts exist", failures)

    if failures:
        print("FAIL history_archive_binding_selftest")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS history_archive_binding_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
