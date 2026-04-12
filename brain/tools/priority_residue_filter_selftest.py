#!/usr/bin/env python3
"""Regression test for synthetic prompt residue in current priorities."""

from __future__ import annotations

import me_anna_ctl_core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    runtime = me_anna_ctl_core.default_runtime_state({})
    values = [
        "[Thu 2026-04-02 13:40 GMT+3] [CLAW wrapper hidden synthetic main]",
        "[Thu 2026-04-02 13:45 GMT+3] CLAW wrapper shadow compare probe. Reply with one short line only.",
        "[Thu 2026-04-02 05:34 GMT+3] SDK-1 isolated explicit-session probe. Reply with one short line only.",
        "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing.",
    ]
    filtered = me_anna_ctl_core.filter_runtime_priority_strings(values, runtime, max_items=8)
    expect(
        "Seed outward awareness with one tightly scoped approved external source instead of widening uncontrolled sensing." in filtered,
        "real priorities should survive filtering",
        failures,
    )
    expect(
        all("CLAW wrapper" not in item for item in filtered),
        "claw synthetic prompt markers must be filtered from current priorities",
        failures,
    )
    expect(
        all("SDK-1 isolated explicit-session probe." not in item for item in filtered),
        "SDK synthetic probe markers must be filtered from current priorities",
        failures,
    )
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: priority residue filter selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
