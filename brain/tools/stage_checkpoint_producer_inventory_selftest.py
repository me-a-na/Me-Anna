#!/usr/bin/env python3
"""Inventory check for critical staged checkpoint writers."""

from __future__ import annotations

import pathlib


CRITICAL_PRODUCERS = {
    "me_anna_stage3_internal_proof_drill.py": [
        '"checkpointKind": "stage_run_v1"',
        '"sessionKey":',
        '"agentId": "main"',
        '"nextCommand":',
        '"nextStageNumber":',
    ],
}


def main() -> int:
    workspace = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
    tools_dir = workspace / "brain" / "tools"
    failures: list[str] = []

    discovered_writers = []
    for path in tools_dir.glob("*.py"):
        if path.name == pathlib.Path(__file__).name:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if "checkpoint_helper.save(" in text:
            discovered_writers.append(path.name)

    unexpected = sorted(name for name in discovered_writers if name not in CRITICAL_PRODUCERS)
    if unexpected:
        failures.append("unexpected staged checkpoint writers need inventory review: " + ", ".join(unexpected))

    for name, required_snippets in CRITICAL_PRODUCERS.items():
        path = tools_dir / name
        if not path.exists():
            failures.append(f"missing critical staged producer: {name}")
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for snippet in required_snippets:
            if snippet not in text:
                failures.append(f"{name} is missing canonical checkpoint field snippet: {snippet}")

    if failures:
        raise SystemExit("FAIL stage_checkpoint_producer_inventory_selftest\n- " + "\n- ".join(failures))
    print("PASS stage_checkpoint_producer_inventory_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
