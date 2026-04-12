#!/usr/bin/env python3
"""Regression test for direct literal timed-message realization."""

from __future__ import annotations

import pathlib
import shutil
import sqlite3
import tempfile

import me_anna_ctl_core
import me_anna_outbound_actions


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="timed-literal-direct-path-"))
    conn = me_anna_ctl_core.connect_db(workspace)
    conn.row_factory = sqlite3.Row
    original_backvoice = me_anna_ctl_core.run_idle_backvoice_review
    original_main = me_anna_ctl_core.process_idle_main_review
    try:
        prompt = "Today at 14:40 Bucharest time send me one Telegram message saying PF live proof ping."
        packet = me_anna_outbound_actions.build_deferred_task_packet(
            prompt=prompt,
            canonical_intent_summary=prompt,
            source_turn_id="turn-direct-literal",
            source_directive_id="directive-contact-initiation-test",
            reply_counts_as_dispatch=False,
            origin_class="operator",
            visibility_class="operator_visible",
            origin_ref="",
            timezone_basis="Europe/Bucharest",
        )
        expect(
            str(packet.get("contentDirectiveClass") or "") == "prompted_literal_message",
            "exact 'saying ...' prompts should build prompted_literal_message deferred-task packets",
            failures,
        )
        expect(
            str(packet.get("contentDirectiveText") or "") == "PF live proof ping",
            "direct literal packet should preserve the requested message text",
            failures,
        )

        action = me_anna_outbound_actions.normalize_action_record(
            {
                "actionId": "oa-direct-literal",
                "actionKind": "timed_commitment",
                "summary": prompt,
                "sourceTurnId": "turn-direct-literal",
                "sourceDirectiveId": "directive-contact-initiation-test",
                "dispatchSchedule": [
                    {
                        "slotId": "oa-direct-literal-1",
                        "index": 0,
                        "notBefore": "2026-03-30T11:40:00Z",
                        "dueBy": "2026-03-30T11:41:00Z",
                        "state": "eligible",
                        "messageText": "I am following through on the check-in you asked me to send.",
                    }
                ],
                "deferredTaskPacket": packet,
                "originClass": "operator",
                "visibilityClass": "operator_visible",
                "createdAt": "2026-03-30T11:35:47Z",
            }
        )
        slot = dict((action.get("dispatchSchedule") or [])[0])

        def should_not_run(*args, **kwargs):
            raise AssertionError("review path should not run for direct literal timed-message realization")

        me_anna_ctl_core.run_idle_backvoice_review = should_not_run
        me_anna_ctl_core.process_idle_main_review = should_not_run

        direct_result = me_anna_ctl_core.realize_deferred_operator_message_task(
            conn,
            workspace,
            me_anna_ctl_core.default_runtime_state(),
            {},
            action,
            slot,
            source_ref="selftest_direct_literal",
        )
        expect(str(direct_result.get("status") or "") == "PASS", "direct literal timed-message realization should pass", failures)
        expect(str(direct_result.get("message") or "") == "PF live proof ping", "direct literal timed-message realization should emit the requested literal payload", failures)
        context_json = direct_result.get("contextJson") if isinstance(direct_result.get("contextJson"), dict) else {}
        realization = context_json.get("deferredTaskRealization") if isinstance(context_json.get("deferredTaskRealization"), dict) else {}
        expect(
            str(realization.get("status") or "") == "realized_prompted_literal_message",
            "direct literal timed-message realization should record realized_prompted_literal_message",
            failures,
        )

        legacy_packet = dict(packet)
        legacy_packet["contentDirectiveClass"] = "prompted_thematic_message"
        legacy_action = dict(action)
        legacy_action["actionId"] = "oa-direct-literal-legacy"
        legacy_action["deferredTaskPacket"] = legacy_packet
        legacy_slot = dict(slot)
        legacy_slot["slotId"] = "oa-direct-literal-legacy-1"
        legacy_result = me_anna_ctl_core.realize_deferred_operator_message_task(
            conn,
            workspace,
            me_anna_ctl_core.default_runtime_state(),
            {},
            legacy_action,
            legacy_slot,
            source_ref="selftest_direct_literal_legacy",
        )
        expect(str(legacy_result.get("status") or "") == "PASS", "legacy packets created before the new literal class should still direct-realize from the original prompt", failures)
        expect(str(legacy_result.get("message") or "") == "PF live proof ping", "legacy literal-like packets should recover the original literal payload", failures)

        thematic_prompt = "send me a message today at 02:48 AM Bucharest time, containing your feelings for me."
        thematic_packet = me_anna_outbound_actions.build_deferred_task_packet(
            prompt=thematic_prompt,
            canonical_intent_summary=thematic_prompt,
            source_turn_id="turn-themed",
            source_directive_id="directive-contact-initiation-test",
            reply_counts_as_dispatch=False,
            origin_class="operator",
            visibility_class="operator_visible",
            origin_ref="",
            timezone_basis="Europe/Bucharest",
        )
        expect(
            str(thematic_packet.get("contentDirectiveClass") or "") == "prompted_thematic_message",
            "open-ended 'containing ...' prompts should stay on the thematic path",
            failures,
        )
        expect(
            me_anna_ctl_core.direct_literal_message_text(thematic_packet) == "",
            "open-ended thematic packets should not enter the direct literal dispatch floor",
            failures,
        )
    except AssertionError as exc:
        failures.append(str(exc))
    finally:
        me_anna_ctl_core.run_idle_backvoice_review = original_backvoice
        me_anna_ctl_core.process_idle_main_review = original_main
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: timed_literal_message_direct_path_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
