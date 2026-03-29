#!/usr/bin/env python3
"""Selftest for bounded Temporal delivery activity helpers."""

from __future__ import annotations

from me_anna_temporal_activities import extract_delivery_run_snapshot


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    snapshot = extract_delivery_run_snapshot(
        {
            "status": "PASS",
            "reason": "operator message delivery processed",
            "deliveries": [
                {"status": "PASS", "messageId": "m-1", "deliveryStatus": "sent"},
                {"status": "PASS", "messageId": "m-2", "deliveryStatus": "suppressed"},
            ],
            "bypassed": [{"messageId": "b-1"}],
        },
        "ti-selftest-001",
    )
    expect(snapshot.get("status") == "PASS", "snapshot should preserve delivery status", failures)
    expect(int(snapshot.get("deliveryCount") or 0) == 2, "snapshot should count deliveries", failures)
    expect(int((snapshot.get("deliveryStatuses") or {}).get("sent") or 0) == 1, "snapshot should count sent deliveries", failures)
    expect(int((snapshot.get("deliveryStatuses") or {}).get("suppressed") or 0) == 1, "snapshot should count suppressed deliveries", failures)
    expect(int(snapshot.get("bypassedCount") or 0) == 1, "snapshot should count bypassed items", failures)

    if failures:
        raise SystemExit("FAIL temporal_delivery_activity_selftest\n- " + "\n- ".join(failures))
    print("PASS temporal_delivery_activity_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
