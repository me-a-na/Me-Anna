#!/usr/bin/env python3
"""Focused selftest for canonical operator memory writes."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    tmp = tempfile.mkdtemp(prefix="me-anna-memory-write-writer-")
    try:
        workspace = pathlib.Path(tmp)
        (workspace / "brain" / "config").mkdir(parents=True, exist_ok=True)
        (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
        conn = core.connect_db(workspace)
        contract = {
            "overrideType": "operator_memory_write",
            "targetDomain": "memory",
            "mustExecute": True,
            "writerKey": "memory_write",
            "normalizedStatements": ["Remember that ME-ANNA should retain the naming law me-an-na under the celestial principle."],
            "sourceActId": "a3",
            "confidence": 0.99,
        }
        result = core.apply_operator_memory_write(
            conn,
            workspace,
            contract,
            session_key="agent:main:test-memory-write",
            source_turn_id="turn-memory-write-1",
            source_ref="prompt-memory-write-1",
        )
        state = core.load_operator_memory_write_state(workspace)
        latest = state.get("latestWrite") if isinstance(state.get("latestWrite"), dict) else {}
        row = conn.execute("SELECT COUNT(*) AS count FROM memory_candidates").fetchone()
        count = int(row["count"] or 0) if row is not None else 0
        expect(core.coerce_text(result.get("status")) == "PASS", "memory writer should succeed", failures)
        expect(bool(core.coerce_text(latest.get("candidateId"))), "memory writer should record the candidate id in the canonical journal", failures)
        expect(core.coerce_text(latest.get("promotionStatus")) in {"materialized", "quarantined", "scored"}, "memory writer should record promotion status", failures)
        expect(count >= 1, "memory writer should flow through the memory candidate pipeline", failures)
        conn.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL operator_memory_write_writer_selftest\n- " + "\n- ".join(failures))
    print("PASS operator_memory_write_writer_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
