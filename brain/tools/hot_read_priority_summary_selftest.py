#!/usr/bin/env python3
"""Regression test for hot-read currentPriority synthetic residue filtering."""

from __future__ import annotations

import me_anna_ctl_core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    runtime = me_anna_ctl_core.default_runtime_state({})
    self_model = {
        "identitySummary": "identity",
        "implementationSummary": "implementation",
        "currentPriorities": [
            "[Thu 2026-04-02 13:40 GMT+3] [CLAW wrapper hidden synthetic main]",
            "[Thu 2026-04-02 05:34 GMT+3] SDK-1 isolated explicit-session probe. Reply with one short line only.",
            "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
        ],
    }
    summary = me_anna_ctl_core.build_hot_read_self_model_summary(self_model, runtime)
    expect(summary.get("identitySummary") == "identity", "identity summary should be preserved", failures)
    expect(summary.get("implementationSummary") == "implementation", "implementation summary should be preserved", failures)
    expect(
        summary.get("currentPriority") == "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
        "hot-read currentPriority should skip synthetic claw/SDK residue and keep the first real priority",
        failures,
    )
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: hot read priority summary selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
