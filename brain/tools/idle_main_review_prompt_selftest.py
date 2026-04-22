#!/usr/bin/env python3
"""Focused selftest for idle main review prompt hint handling."""

from __future__ import annotations

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    queue_item = {
        "queueId": "queue-idle-1",
        "mode": "operator_reciprocity",
        "title": "meaningful queued action",
        "summary": "A meaningful queued action is pending review.",
        "detail": {
            "operatorTitleHint": "operator title",
            "operatorSummaryHint": "operator summary hint",
            "whyNowHint": "why now hint",
            "boundedNextActionHint": "bounded next action hint",
            "stopBoundaryHint": "stop boundary hint",
        },
    }
    prompt = core.build_main_idle_review_prompt(
        queue_item,
        {"disposition": "defer", "summary": "backvoice summary"},
        {"implementationSummary": "impl", "evolutionNeedSummary": "evo"},
        [],
        [],
        {},
        [],
        runtime={},
        continuity_block="",
    )
    expect("Operator title hint: operator title" in prompt, "idle main review prompt should include packaged operator title hint", failures)
    expect("Operator summary hint: operator summary hint" in prompt, "idle main review prompt should include packaged operator summary hint", failures)
    expect("Why-now hint: why now hint" in prompt, "idle main review prompt should include why-now hint", failures)
    expect("Next-action hint: bounded next action hint" in prompt, "idle main review prompt should include next-action hint", failures)
    expect("Stop-boundary hint: stop boundary hint" in prompt, "idle main review prompt should include stop-boundary hint", failures)
    if failures:
        raise SystemExit("FAIL idle_main_review_prompt_selftest\n- " + "\n- ".join(failures))
    print("PASS idle_main_review_prompt_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
