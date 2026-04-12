#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


class DummyConn:
    def close(self) -> None:
        return None


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="memory-index-anchor-selftest-"))
    original_connect_db = core.connect_db
    original_load_policy = core.load_policy
    original_load_runtime_state = core.load_runtime_state
    original_choose_anchor = core.choose_fresh_temporal_anchor
    original_now_iso = core.now_iso
    try:
        core.connect_db = lambda _workspace: DummyConn()
        core.load_policy = lambda _workspace: {}
        core.now_iso = lambda: "2026-04-10T20:30:00Z"

        core.load_runtime_state = lambda _conn, _policy: {
            "timeState": {
                "wallTimeIso": "2026-04-10T20:00:00Z",
                "timezone": "Europe/Bucharest",
            },
            "temporalAwarenessState": {
                "nowUtcIso": "2026-04-10T20:05:00Z",
                "timezone": "Europe/Bucharest",
            },
        }
        core.choose_fresh_temporal_anchor = lambda _message_timestamp, runtime_time_iso, **_kwargs: (runtime_time_iso, runtime_time_iso)
        anchored = core.resolve_memory_index_time_anchor(
            workspace,
            {"referenceTimeIso": "2026-04-10T20:01:00Z"},
        )
        expect(
            anchored.get("referenceTimeIso") == "2026-04-10T20:00:00Z",
            "fresh runtime time state should anchor recall to the controller runtime time",
            failures,
        )
        expect(
            anchored.get("referenceTimeSource") == "choose_fresh_temporal_anchor:runtime.timeState",
            "fresh runtime time state should report the choose_fresh_temporal_anchor runtime source",
            failures,
        )
        expect(
            anchored.get("timezone") == "Europe/Bucharest",
            "runtime time anchor should preserve controller timezone",
            failures,
        )

        core.load_runtime_state = lambda _conn, _policy: {
            "timeState": {
                "wallTimeIso": "2026-04-10T18:00:00Z",
                "timezone": "Europe/Bucharest",
            },
            "temporalAwarenessState": {
                "nowUtcIso": "2026-04-10T20:05:00Z",
                "timezone": "Europe/Bucharest",
            },
        }
        core.choose_fresh_temporal_anchor = lambda _message_timestamp, _runtime_time_iso, **_kwargs: ("2026-04-10T20:30:00Z", "2026-04-10T20:30:00Z")
        awareness_after_stale_runtime = core.resolve_memory_index_time_anchor(
            workspace,
            {"referenceTimeIso": "2026-04-10T20:01:00Z"},
        )
        expect(
            awareness_after_stale_runtime.get("referenceTimeIso") == "2026-04-10T20:05:00Z",
            "temporal awareness time should win before local clock when choose_fresh_temporal_anchor falls through",
            failures,
        )
        expect(
            awareness_after_stale_runtime.get("referenceTimeSource") == "runtime.temporalAwarenessState",
            "temporal awareness should be reported when runtime time falls through",
            failures,
        )

        core.load_runtime_state = lambda _conn, _policy: {
            "timeState": {},
            "temporalAwarenessState": {
                "nowUtcIso": "2026-04-10T20:05:00Z",
                "timezone": "Europe/Bucharest",
            },
        }
        awareness = core.resolve_memory_index_time_anchor(
            workspace,
            {"referenceTimeIso": "2026-04-10T20:01:00Z"},
        )
        expect(
            awareness.get("referenceTimeIso") == "2026-04-10T20:05:00Z",
            "temporal awareness time should anchor recall when runtime time is absent",
            failures,
        )
        expect(
            awareness.get("referenceTimeSource") == "runtime.temporalAwarenessState",
            "temporal awareness fallback should report its source",
            failures,
        )

        core.load_runtime_state = lambda _conn, _policy: {
            "timeState": {},
            "temporalAwarenessState": {},
        }
        caller_anchor = core.resolve_memory_index_time_anchor(
            workspace,
            {"referenceTimeIso": "2026-04-10T20:01:00Z"},
        )
        expect(
            caller_anchor.get("referenceTimeIso") == "2026-04-10T20:01:00Z",
            "caller reference time should anchor recall when controller time surfaces are missing",
            failures,
        )
        expect(
            caller_anchor.get("referenceTimeSource") == "caller.referenceTimeIso",
            "caller reference fallback should report its source",
            failures,
        )
    finally:
        core.connect_db = original_connect_db
        core.load_policy = original_load_policy
        core.load_runtime_state = original_load_runtime_state
        core.choose_fresh_temporal_anchor = original_choose_anchor
        core.now_iso = original_now_iso

    if failures:
        raise SystemExit("FAIL memory_index_anchor_selftest\n- " + "\n- ".join(failures))
    print("PASS memory_index_anchor_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
