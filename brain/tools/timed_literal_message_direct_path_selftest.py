#!/usr/bin/env python3
"""Regression proof that quoted timed messages still run as ME-ANNA due tasks."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_due_tasks
import me_anna_outbound_actions


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="timed-literal-main-ctl-task-"))
    try:
        prompt = 'Today at 14:40 Bucharest time send me one Telegram message saying "PF live proof ping".'
        packet = me_anna_outbound_actions.build_deferred_task_packet(
            prompt=prompt,
            canonical_intent_summary=prompt,
            source_turn_id="turn-quoted-main-ctl",
            source_directive_id="directive-contact-initiation-test",
            reply_counts_as_dispatch=False,
            origin_class="operator",
            visibility_class="operator_visible",
            origin_ref="",
            timezone_basis="Europe/Bucharest",
        )
        due_packet = me_anna_due_tasks.normalize_due_task_packet(packet)
        expect(
            str(due_packet.get("taskClass") or "") == "deferred_live_turn_due_task",
            f"quoted timed prompts must normalize to ME-ANNA live due tasks, not direct sends: {due_packet}",
            failures,
        )
        expect(
            str(due_packet.get("executionMode") or "") == "main_ctl_live_turn",
            f"quoted timed prompts must execute as main_ctl_live_turn: {due_packet}",
            failures,
        )
        expect(
            str(due_packet.get("executorKey") or "") == "main_ctl_deferred_turn",
            f"quoted timed prompts must use main_ctl_deferred_turn: {due_packet}",
            failures,
        )
        expect(
            "PF live proof ping" in str(due_packet.get("answerSubjectText") or due_packet.get("taskPromptText") or due_packet.get("originalPromptText")),
            f"quoted text can remain input evidence for ME-ANNA, not a copy-send payload: {due_packet}",
            failures,
        )
    finally:
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: timed_literal_message_direct_path_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
