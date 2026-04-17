#!/usr/bin/env python3
"""Focused selftest for handoff trim preservation."""

from __future__ import annotations

import me_anna_sdk_tool_trim as trim


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    sections = [
        {
            "key": "turn_kernel",
            "bucket": "handoff",
            "text": "long handoff kernel text " * 120,
            "compactText": "Turn kernel identity block is active for this targeted self turn.",
        },
        {
            "key": "route_driven",
            "bucket": "handoff",
            "text": "long route driven text " * 180,
            "compactText": "Current compiled proposal object is bound for approved external source expansion.",
        },
        {
            "key": "continuity",
            "bucket": "hidden",
            "text": "long continuity text " * 80,
            "compactText": "Continuity summary retained.",
        },
    ]
    result = trim.apply_controller_context_profile(sections, profile="ordinary_hot")
    rendered = str(result.get("renderedContext") or "")
    trimmed = result.get("trimmedSectionKeys") if isinstance(result.get("trimmedSectionKeys"), list) else []
    expect("Turn kernel identity block is active for this targeted self turn." in rendered, "handoff trim should preserve compact turn-kernel text", failures)
    expect("Current compiled proposal object is bound for approved external source expansion." in rendered, "handoff trim should preserve compact route-driven text", failures)
    expect("turn_kernel" in trimmed, "handoff trim should record turn-kernel as trimmed", failures)
    expect("route_driven" in trimmed, "handoff trim should record route-driven as trimmed", failures)
    if failures:
        raise SystemExit("FAIL main_visible_handoff_trim_selftest\n- " + "\n- ".join(failures))
    print("PASS main_visible_handoff_trim_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
