#!/usr/bin/env python3
"""Focused selftest for structured future-action false positives."""

from __future__ import annotations

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []

    numbered_options_prompt = (
        "At the end of your answer, give exactly three numbered next-step options:\n"
        "1. restate that more simply\n"
        "2. explain what you think you may be missing about me right now\n"
        "3. rewrite it in plain English"
    )
    expect(
        not core.operator_directive_has_standing_marker(numbered_options_prompt),
        "epistemic 'you may be' inside an answer-shaping prompt should not count as a standing directive marker",
        failures,
    )
    expect(
        not core.prompt_requests_structured_future_action(numbered_options_prompt),
        "numbered answer-shaping prompt should not be routed as a structured future-action request",
        failures,
    )

    timed_directive_prompt = "tomorrow at 9, from then on reply in short paragraphs"
    expect(
        core.operator_directive_has_standing_marker(timed_directive_prompt),
        "real standing directive wording should still count as a standing directive marker",
        failures,
    )
    expect(
        core.prompt_requests_structured_future_action(timed_directive_prompt),
        "real timed directive wording should still route as structured future action",
        failures,
    )

    if failures:
        raise SystemExit("FAIL structured_future_action_false_positive_selftest\n- " + "\n- ".join(failures))
    print("PASS structured_future_action_false_positive_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
