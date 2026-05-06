#!/usr/bin/env python3
"""Proof that due-task execution has one scheduler and no generic send owner."""

from __future__ import annotations

import me_anna_due_tasks


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []

    old_generic = me_anna_due_tasks.normalize_due_task_packet(
        {
            "packetId": "old-generic-001",
            "taskClass": "operator_message_due_task",
            "executionMode": "present_main_realization",
            "executorKey": "operator_message_delivery",
            "contentDirectiveClass": "generic_followthrough_checkin",
            "originalPromptText": "Ok. Message me in 2 minutes and tell me how you feel",
            "canonicalPromptText": "Ok. Message me in 2 minutes and tell me how you feel",
        }
    )
    expect(
        old_generic.get("taskClass") == "deferred_live_turn_due_task",
        f"old non-literal operator task should normalize to canonical live-turn due task: {old_generic}",
        failures,
    )
    expect(
        old_generic.get("executionMode") == "main_ctl_live_turn",
        f"old non-literal operator task should execute as main_ctl_live_turn: {old_generic}",
        failures,
    )
    expect(
        old_generic.get("executorKey") == "main_ctl_deferred_turn",
        f"old non-literal operator task should not retain operator_message_delivery authority: {old_generic}",
        failures,
    )
    expect(
        old_generic.get("payload", {}).get("contentDirectiveClass") != "generic_followthrough_checkin",
        f"generic followthrough must not survive as a dispatch payload: {old_generic}",
        failures,
    )

    raw_old_packet = me_anna_due_tasks.normalize_due_task_packet(
        {
            "packetId": "old-generic-raw",
            "taskClass": "operator_message_due_task",
            "contentDirectiveClass": "generic_followthrough_checkin",
            "canonicalPromptText": "old generic",
        }
    )
    expect(
        raw_old_packet.get("taskClass") == "deferred_live_turn_due_task"
        and raw_old_packet.get("executorKey") == "main_ctl_deferred_turn",
        f"raw old operator-message packets must be promoted before execution, not sent by a retired executor: {raw_old_packet}",
        failures,
    )

    literal = me_anna_due_tasks.normalize_due_task_packet(
        {
            "packetId": "literal-001",
            "taskClass": "operator_message_due_task",
            "executorKey": "operator_message_delivery",
            "contentDirectiveClass": "prompted_literal_message",
            "literalMessageText": "stand up",
            "originalPromptText": 'Message me "stand up" in 2 minutes',
        }
    )
    expect(
        literal.get("taskClass") == "deferred_live_turn_due_task",
        f"quoted literal-looking requests must normalize to ME-ANNA live-turn due tasks: {literal}",
        failures,
    )
    expect(
        literal.get("executionMode") == "main_ctl_live_turn",
        f"quoted literal-looking requests should not use literal delivery execution mode: {literal}",
        failures,
    )
    expect(
        literal.get("executorKey") == "main_ctl_deferred_turn",
        f"quoted literal-looking requests should use Main/CTL due executor: {literal}",
        failures,
    )
    expect(
        str(literal.get("payload", {}).get("literalMessageText") or "") == ""
        and literal.get("contentDirectiveClass") == ""
        and str(literal.get("payload", {}).get("contentDirectiveClass") or "") == "",
        f"quoted literal text must not survive as a direct-send payload or directive class: {literal}",
        failures,
    )

    if failures:
        print("FAIL single_due_scheduler_contract_selftest")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS single_due_scheduler_contract_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
