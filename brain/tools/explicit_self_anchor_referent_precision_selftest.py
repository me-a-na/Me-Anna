#!/usr/bin/env python3
"""Focused selftest for explicit self-anchor referent precision."""

from __future__ import annotations

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def apply(prompt: str, interpretation_class: str) -> dict:
    runtime = core.ensure_runtime_defaults({})
    return core.apply_direct_turn_interpretation_runtime_state(
        runtime,
        {
            "interpretationClass": interpretation_class,
            "confidence": 0.95,
            "winnerMargin": 0.44,
            "needsClarification": False,
        },
        prompt_text=prompt,
    )


def main() -> int:
    failures: list[str] = []

    runtime_11d = apply("do you know what 11d is?", "self_topology")
    focus_11d = runtime_11d.get("foregroundFocusState") if isinstance(runtime_11d.get("foregroundFocusState"), dict) else {}
    topic_11d = core.normalize_self_topic_anchor(runtime_11d.get("selfTopicAnchor"))
    expect(core.coerce_text(runtime_11d.get("selfAnswerSurfaceId")) == "11d_learning", "explicit 11D self anchor should bind 11d_learning instead of generic overview", failures)
    expect(core.coerce_text(focus_11d.get("activeReferentId")) == "11d_learning", "explicit 11D self anchor should write foreground focus precisely", failures)
    expect(core.coerce_text(topic_11d.get("topicId")) == "11d_learning", "explicit 11D self anchor should produce a specific topic anchor", failures)

    runtime_temporal = apply("do you know what temporal is currently doing for you?", "self_topology")
    focus_temporal = runtime_temporal.get("foregroundFocusState") if isinstance(runtime_temporal.get("foregroundFocusState"), dict) else {}
    topic_temporal = core.normalize_self_topic_anchor(runtime_temporal.get("selfTopicAnchor"))
    expect(core.coerce_text(runtime_temporal.get("selfAnswerSurfaceId")) == "temporal_orchestration", "explicit Temporal self anchor should bind temporal_orchestration instead of generic topology overview", failures)
    expect(core.coerce_text(focus_temporal.get("activeReferentId")) == "temporal_orchestration", "explicit Temporal self anchor should update focus precisely", failures)
    expect(core.coerce_text(topic_temporal.get("topicId")) == "temporal_orchestration", "explicit Temporal self anchor should produce a specific topic anchor", failures)

    if failures:
        raise SystemExit("FAIL explicit_self_anchor_referent_precision_selftest\n- " + "\n- ".join(failures))
    print("PASS explicit_self_anchor_referent_precision_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
