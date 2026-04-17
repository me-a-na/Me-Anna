#!/usr/bin/env python3
"""Focused selftest for cmd_memory_score parity across sovereign and legacy modes."""

from __future__ import annotations

import argparse
import pathlib
import shutil
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def call_with_payload(workspace: pathlib.Path, payload: dict[str, object]) -> dict[str, object]:
    original = core.parse_json_stdin
    core.parse_json_stdin = lambda: dict(payload if isinstance(payload, dict) else {})
    try:
        return core.cmd_memory_score(argparse.Namespace(workspace=str(workspace)))
    finally:
        core.parse_json_stdin = original


def main() -> int:
    failures: list[str] = []
    tmp = tempfile.mkdtemp(prefix="me-anna-memory-score-parity-")
    conn = None
    try:
        workspace = pathlib.Path(tmp)
        (workspace / "brain" / "config").mkdir(parents=True, exist_ok=True)
        (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)

        sovereign_result = call_with_payload(
            workspace,
            {
                "writerKey": "memory_write",
                "overrideType": "operator_memory_write",
                "sessionKey": "agent:main:test-memory-score",
                "turnId": "turn-memory-score-1",
                "sourceRef": "memory-score-selftest-1",
                "normalizedStatements": ["Remember that ME-ANNA should retain the operator-bestowed naming law me-an-na."],
                "confidence": 0.99,
            },
        )
        sovereign_state = core.load_operator_memory_write_state(workspace)
        sovereign_latest = sovereign_state.get("latestWrite") if isinstance(sovereign_state.get("latestWrite"), dict) else {}

        conn = core.connect_db(workspace)
        row = conn.execute("SELECT COUNT(*) AS count FROM memory_candidates").fetchone()
        candidate_count_after_sovereign = int(row["count"] or 0) if row is not None else 0

        legacy_result = call_with_payload(
            workspace,
            {
                "sessionKey": "agent:main:test-memory-score",
                "turnId": "turn-memory-score-2",
                "memoryClass": "episodic",
                "title": "Legacy memory candidate",
                "content": "Legacy low-level memory scoring path should remain available.",
                "operatorSalience": 0.5,
                "recurrence": 0.1,
                "taskRelevance": 0.1,
                "relationalImportance": 0.1,
                "verifiedUsefulness": 0.1,
                "confidence": 0.6,
            },
        )
        legacy_state = core.load_operator_memory_write_state(workspace)
        legacy_latest = legacy_state.get("latestWrite") if isinstance(legacy_state.get("latestWrite"), dict) else {}
        row = conn.execute("SELECT COUNT(*) AS count FROM memory_candidates").fetchone()
        candidate_count_after_legacy = int(row["count"] or 0) if row is not None else 0

        expect(core.coerce_text(sovereign_result.get("status")) == "PASS", "sovereign cmd_memory_score mode should succeed", failures)
        expect(core.coerce_text(sovereign_result.get("writerKey")) == "memory_write", "sovereign cmd_memory_score mode should route to the canonical memory writer", failures)
        expect(bool(core.coerce_text(sovereign_latest.get("writeId"))), "sovereign cmd_memory_score mode should update the canonical memory-write journal", failures)
        expect(candidate_count_after_sovereign >= 1, "sovereign cmd_memory_score mode should still flow through the memory candidate pipeline", failures)
        expect(core.coerce_text(legacy_result.get("status")) == "PASS", "legacy cmd_memory_score mode should still succeed", failures)
        expect(bool(core.coerce_text(legacy_result.get("candidateId"))), "legacy cmd_memory_score mode should still return a raw candidate id", failures)
        expect(candidate_count_after_legacy > candidate_count_after_sovereign, "legacy cmd_memory_score mode should still store a low-level memory candidate", failures)
        expect(core.coerce_text(legacy_latest.get("writeId")) == core.coerce_text(sovereign_latest.get("writeId")), "legacy cmd_memory_score mode should not mutate the sovereign memory-write journal", failures)
    finally:
        if conn is not None:
            conn.close()
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL memory_score_parity_selftest\n- " + "\n- ".join(failures))
    print("PASS memory_score_parity_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
