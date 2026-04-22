#!/usr/bin/env python3
"""Focused proof for rebuilding the active 11D learning_v2 corpus."""

from __future__ import annotations

import tempfile
from pathlib import Path

import me_anna_11d


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="me-anna-11d-rebuild-") as td:
        workspace = Path(td)
        me_anna_11d.ensure_learning_v2_bootstrap(workspace)

        me_anna_11d.trace_ingest(
            workspace,
            {
                "domain": "self_shape",
                "turnId": "turn-before-rebuild",
                "summary": "healthy trace before rebuild",
                "producerClass": "turn_self_runtime_underuse",
                "producerRef": "selftest",
                "learningGate": {
                    "available": True,
                    "healthyForLearning": True,
                    "learningEligibility": "healthy",
                    "blockers": [],
                    "source": "selftest",
                    "summary": "healthy before rebuild",
                },
            },
        )

        before_state = me_anna_11d.read_json(
            workspace / me_anna_11d.LEARNING_V2_STATE_REL,
            {},
        )
        expect(bool(before_state), "bootstrap should create initial learning state", failures)

        rebuilt = me_anna_11d.rebuild_active_corpus(workspace)
        expect(str(rebuilt.get("status")) == "PASS", "rebuild should pass", failures)
        snapshot_rel = str(rebuilt.get("legacySnapshotPath") or "")
        expect(bool(snapshot_rel), "rebuild should preserve a legacy snapshot path", failures)

        snapshot_path = workspace / snapshot_rel
        expect(snapshot_path.exists(), "legacy snapshot path should exist on disk", failures)
        expect((snapshot_path / "traces").exists(), "legacy snapshot should contain the old traces directory", failures)
        expect((snapshot_path / "state.json").exists(), "legacy snapshot should contain the old state file", failures)

        state = me_anna_11d.read_json(workspace / me_anna_11d.LEARNING_V2_STATE_REL, {})
        runtime = me_anna_11d.read_json(workspace / me_anna_11d.LEARNING_V2_RUNTIME_STATE_REL, {})
        producer_health = me_anna_11d.read_json(workspace / me_anna_11d.LEARNING_V2_PRODUCER_HEALTH_STATE_REL, {})
        expect(str(state.get("legacyImportEnabled")).lower() == "false", "fresh corpus should disable automatic legacy import", failures)
        expect(bool(state.get("corpusEpoch")), "fresh corpus should stamp a corpusEpoch", failures)
        expect(bool(state.get("rebuiltAt")), "fresh corpus should stamp rebuiltAt", failures)
        expect(str(state.get("legacySnapshotPath") or "") == snapshot_rel, "fresh state should record legacySnapshotPath", failures)
        expect(int(state.get("activeTraceCount") or 0) == 0, "fresh corpus state should reset activeTraceCount to zero", failures)
        expect(int(runtime.get("activeTraceCount") or 0) == 0, "fresh corpus runtime should reset activeTraceCount to zero", failures)
        expect(int(runtime.get("activeHealthyTraceCount") or 0) == 0, "fresh corpus runtime should reset healthy active traces to zero", failures)
        expect(int(runtime.get("activeBlockedTraceCount") or 0) == 0, "fresh corpus runtime should reset blocked active traces to zero", failures)
        expect(bool(producer_health), "fresh corpus should bootstrap producer-health state", failures)
        expect((workspace / me_anna_11d.LEARNING_V2_PRODUCER_HEALTH_EVENTS_REL).exists(), "fresh corpus should bootstrap producer-health events file", failures)

        built_runtime = me_anna_11d.build_runtime_state(workspace)
        trace_state = built_runtime.get("learningTraceState") if isinstance(built_runtime.get("learningTraceState"), dict) else {}
        expect(int(trace_state.get("activeTraceCount") or 0) == 0, "rebuilt runtime summary should report zero active traces", failures)
        expect(str(built_runtime.get("legacySnapshotPath") or "") == snapshot_rel, "rebuilt runtime should surface legacySnapshotPath", failures)

    if failures:
        raise SystemExit("FAIL learning_11d_corpus_rebuild_selftest\n- " + "\n- ".join(failures))
    print("PASS learning_11d_corpus_rebuild_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
