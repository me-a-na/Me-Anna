#!/usr/bin/env python3
"""11D opportunity compaction selftest."""

from __future__ import annotations

import argparse
import json
import pathlib
import tempfile

import me_anna_11d


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    parser = argparse.ArgumentParser(description="11D opportunity compaction selftest")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.parse_args()

    failures: list[str] = []

    with tempfile.TemporaryDirectory(prefix="opp-compaction-") as temp_dir:
        workspace = pathlib.Path(temp_dir)
        payload = {
            "sourceLane": "main",
            "sessionKey": "agent:main:test",
            "turnId": "turn-opp-compaction",
            "opportunityClass": "outbound_action_miss",
            "targetSubsystem": "operator_action_bridge",
            "candidateClass": "reply_surface_overlay",
            "rawPromptPreview": "send me a message later",
            "expectedBehavior": {"state": "dispatched"},
            "actualBehavior": {"state": "expired", "failureClass": "due_window_elapsed"},
            "evidenceRefs": ["temporal.json"],
            "trustTier": "tier1_main_truth",
            "severity": "high",
            "retryEligible": False,
            "sameSessionRetryClass": "none",
            "sourceRef": "ti-oa-compact-selftest",
            "summary": "duplicate opportunity test",
        }
        first = me_anna_11d.record_opportunity(workspace, payload)
        second = me_anna_11d.record_opportunity(workspace, payload)
        third = me_anna_11d.record_opportunity(workspace, payload)
        rows_before = me_anna_11d.read_jsonl(workspace / me_anna_11d.LEARNING_OPPORTUNITIES_REL)
        expect(len(rows_before) == 1, "exact duplicate open opportunities should no longer append repeatedly", failures)
        expect(bool(second.get("deduped")), "second duplicate opportunity should report deduped=true", failures)
        expect(bool(third.get("deduped")), "third duplicate opportunity should report deduped=true", failures)

        # Seed old historical duplicates directly to simulate the pre-fix pile.
        row = rows_before[0]
        with (workspace / me_anna_11d.LEARNING_OPPORTUNITIES_REL).open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")

        compacted = me_anna_11d.compact_opportunity_history(workspace)
        rows_after = me_anna_11d.read_jsonl(workspace / me_anna_11d.LEARNING_OPPORTUNITIES_REL)
        compaction_state = me_anna_11d.load_opportunity_compaction_state(workspace)
        expect(len(rows_after) == 1, "compaction should keep one representative row for duplicate open opportunity ids", failures)
        expect(int(compacted.get("archivedRows") or 0) == 2, "compaction should archive the seeded duplicate rows", failures)
        expect(bool(compacted.get("archivePath")), "compaction should write an archive file", failures)
        expect(int(compaction_state.get("archivedRowCount") or 0) == 2, "compaction state should record archived row count", failures)
        expect((workspace / pathlib.Path(str(compacted.get("archivePath")))).exists(), "archive file should exist on disk", failures)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1

    print("PASS: opportunity compaction selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
