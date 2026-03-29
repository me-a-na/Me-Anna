#!/usr/bin/env python3
"""Selftest for bounded Temporal reconcile activity helpers."""

from __future__ import annotations

from me_anna_temporal_activities import extract_temporal_intent_snapshot


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    snapshot = extract_temporal_intent_snapshot(
        {
            "status": "PASS",
            "reason": "Temporal law reconcile completed.",
            "queuedOperatorContacts": [{"id": "oa-1"}],
            "queuedMessageIds": ["m-1", "m-2"],
            "temporalIntentState": {
                "entries": [
                    {
                        "temporalIntentId": "ti-selftest-001",
                        "state": "queued",
                        "nextEligibleAt": "2026-03-28T12:00:00Z",
                        "remainingDispatchCount": 1,
                        "completedDispatchCount": 0,
                        "summary": "Selftest intent",
                    }
                ]
            },
        },
        "ti-selftest-001",
    )
    expect(snapshot.get("status") == "PASS", "snapshot should preserve overall reconcile status", failures)
    expect(bool(snapshot.get("intentFound")), "snapshot should find the target intent", failures)
    expect(snapshot.get("intentState") == "queued", "snapshot should expose the intent state", failures)
    expect(snapshot.get("nextEligibleAt") == "2026-03-28T12:00:00Z", "snapshot should expose nextEligibleAt", failures)
    expect(int(snapshot.get("queuedOperatorContactsCount") or 0) == 1, "snapshot should count queued operator contacts", failures)
    expect(int(snapshot.get("queuedMessageIdsCount") or 0) == 2, "snapshot should count queued message ids", failures)

    if failures:
        raise SystemExit("FAIL temporal_reconcile_activity_selftest\n- " + "\n- ".join(failures))
    print("PASS temporal_reconcile_activity_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
