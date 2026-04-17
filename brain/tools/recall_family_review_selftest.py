#!/usr/bin/env python3
from __future__ import annotations

import me_anna_recall_family


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []

    history = me_anna_recall_family.review_recall_family(
        prompt_text="how about 3 days ago?",
        prompt_flags={},
    )
    expect(history.get("recallQueryClass") == "history_archive", "3 days ago should classify as history_archive", failures)
    expect(bool(history.get("shouldBindRecall")), "history recall should request full recall binding", failures)
    expect(history.get("timeWindowClass") == "recent_history_unspecified", "cheap family review should stay cheap and avoid full date normalization", failures)

    semantic = me_anna_recall_family.review_recall_family(
        prompt_text="what preferences of mine do you remember?",
        prompt_flags={},
    )
    expect(semantic.get("recallQueryClass") == "durable_semantic", "preferences prompt should classify as durable_semantic", failures)
    expect(bool(semantic.get("shouldBindRecall")), "durable semantic recall should request full recall binding", failures)

    truth_only = me_anna_recall_family.review_recall_family(
        prompt_text="do you know what temporal is currently doing for you?",
        prompt_flags={},
    )
    expect(truth_only.get("recallQueryClass") == "controller_truth_only", "runtime self prompt should classify as controller_truth_only", failures)
    expect(not bool(truth_only.get("shouldBindRecall")), "controller truth only prompt should not request full recall binding", failures)

    plain_name_meaning = me_anna_recall_family.review_recall_family(
        prompt_text="do you know what your name means? what me-anna means?",
        prompt_flags={},
    )
    expect(plain_name_meaning.get("recallQueryClass") == "none", "plain present-tense name-meaning prompt should not count as durable semantic recall by marker logic alone", failures)

    explicit_taught_name = me_anna_recall_family.review_recall_family(
        prompt_text="do you remember what I told you your name means?",
        prompt_flags={},
    )
    expect(explicit_taught_name.get("recallQueryClass") == "durable_semantic", "explicit remembered/taught name-meaning prompt should stay durable_semantic", failures)

    none_case = me_anna_recall_family.review_recall_family(
        prompt_text="please write a concise reply",
        prompt_flags={},
    )
    expect(none_case.get("recallQueryClass") == "none", "unrelated prompt should classify as none", failures)
    expect(not bool(none_case.get("recallCandidate")), "unrelated prompt should not be marked as a recall candidate", failures)

    wrapped_history = me_anna_recall_family.review_recall_family(
        prompt_text=(
            "Conversation info (untrusted metadata):\n"
            "```json\n"
            '{\n  "message_id": "2591",\n  "sender_id": "685428367",\n  "sender": "therap",\n  "timestamp": "Fri 2026-04-10 05:30 GMT+3"\n}\n'
            "```\n\n"
            "Sender (untrusted metadata):\n"
            "```json\n"
            '{\n  "label": "therap (685428367)",\n  "id": "685428367",\n  "name": "therap"\n}\n'
            "```\n\n"
            "what happened on 2026-04-08?"
        ),
        prompt_flags={},
    )
    expect(wrapped_history.get("recallQueryClass") == "history_archive", "wrapped Telegram prompt should still classify as history_archive", failures)

    explicit_forensics = me_anna_recall_family.review_recall_family(
        prompt_text="inspect logs/files for 2026-04-08 and tell me what happened",
        prompt_flags={},
    )
    expect(explicit_forensics.get("recallQueryClass") == "history_archive", "explicit log/file inspection prompt should stay in history_archive", failures)
    expect(bool(explicit_forensics.get("explicitForensicsRequested")), "explicit log/file inspection prompt should set explicitForensicsRequested", failures)
    expect(bool(explicit_forensics.get("historyRecallFallbackAllowed")), "explicit log/file inspection prompt should allow bounded history recall fallback", failures)

    if failures:
        raise SystemExit("FAIL recall_family_review_selftest\n- " + "\n- ".join(failures))
    print("PASS recall_family_review_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
