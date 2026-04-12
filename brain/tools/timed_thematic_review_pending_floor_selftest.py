#!/usr/bin/env python3
"""Regression test for thematic timed-message pending-review durability."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import body_v1_tick_once
import me_anna_outbound_actions


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="timed-thematic-review-pending-"))
    original_run_controller_idle_main_review = body_v1_tick_once.run_controller_idle_main_review
    try:
        action = me_anna_outbound_actions.normalize_action_record(
            {
                "actionId": "oa-review-pending",
                "actionKind": "timed_commitment",
                "summary": "send me a message today at 02:48 AM Bucharest time, containing your feelings for me.",
                "sourceTurnId": "turn-review-pending",
                "sourceDirectiveId": "directive-contact-initiation-test",
                "dispatchSchedule": [
                    {
                        "slotId": "oa-review-pending-1",
                        "index": 0,
                        "notBefore": "2026-03-30T11:40:00Z",
                        "dueBy": "2026-03-30T11:41:00Z",
                        "state": "pending",
                        "messageText": "I am following through on the check-in you asked me to send.",
                    }
                ],
                "originClass": "operator",
                "visibilityClass": "operator_visible",
                "createdAt": "2026-03-30T11:35:47Z",
                "updatedAt": "2026-03-30T11:35:47Z",
            }
        )
        me_anna_outbound_actions.write_state(
            workspace,
            me_anna_outbound_actions.state_for_actions([action], include_synthetic=True),
        )

        pending_action = me_anna_outbound_actions.mark_action_review_pending(
            workspace,
            action_id="oa-review-pending",
            slot_id="oa-review-pending-1",
            delivery_queue_id="queue-review-pending",
            review_state="pending_main",
            source_ref="selftest",
        )
        expect(me_anna_outbound_actions.coerce_text(pending_action.get("state")) == "blocked", "review-pending action should move to blocked state", failures)
        pending_slot = next(
            (
                item
                for item in (pending_action.get("dispatchSchedule") if isinstance(pending_action.get("dispatchSchedule"), list) else [])
                if isinstance(item, dict) and me_anna_outbound_actions.coerce_text(item.get("slotId")) == "oa-review-pending-1"
            ),
            {},
        )
        expect(me_anna_outbound_actions.coerce_text(pending_slot.get("blockedReason")) == "pending_main_review", "review-pending slot should record pending_main_review", failures)

        directives_state = {
            "activeDirectives": [
                {
                    "directiveId": "directive-contact-initiation-test",
                    "status": "active",
                    "domain": "contact_initiation",
                    "subjectKey": "contact:operator",
                    "summary": "Contact permission is active.",
                    "createdAt": "2026-03-25T12:00:00Z",
                }
            ]
        }
        reconcile_result = me_anna_outbound_actions.reconcile(
            workspace,
            directives_state=directives_state,
            reciprocity_state={},
            source_ref="selftest",
        )
        blocked_actions = reconcile_result.get("blockedActions") if isinstance(reconcile_result.get("blockedActions"), list) else []
        expired_actions = reconcile_result.get("expiredActions") if isinstance(reconcile_result.get("expiredActions"), list) else []
        expect(
            any(isinstance(item, dict) and me_anna_outbound_actions.coerce_text(item.get("actionId")) == "oa-review-pending" for item in blocked_actions),
            "review-pending thematic action should remain blocked instead of expiring during reconcile",
            failures,
        )
        expect(
            not any(isinstance(item, dict) and me_anna_outbound_actions.coerce_text(item.get("actionId")) == "oa-review-pending" for item in expired_actions),
            "review-pending thematic action should not be reported as expired during reconcile",
            failures,
        )

        expect(
            any(str(item.get("plan_id") or "") == body_v1_tick_once.IDLE_DELIBERATION_REVIEW_SWEEP_PLAN_ID for item in body_v1_tick_once.DEFAULT_PLAN_DEFS),
            "body default plans should seed the idle_deliberation_review_sweep owner path",
            failures,
        )

        body_v1_tick_once.run_controller_idle_main_review = lambda _workspace, _payload, timeout_seconds: {
            "status": "PASS",
            "reason": "idle deliberation drain completed",
            "processed": [{"queueId": "queue-review-pending", "message": {}}],
            "idleDeliberation": {"pendingMainCount": 1},
            "evidencePaths": [],
        }
        plan_result = body_v1_tick_once.plan_idle_deliberation_review_sweep(
            workspace,
            {
                "plan_id": body_v1_tick_once.IDLE_DELIBERATION_REVIEW_SWEEP_PLAN_ID,
                "kind": "idle_deliberation_review_sweep",
                "payload": {
                    "dispatchTimeoutSeconds": 180,
                    "maxItems": 1,
                    "idleRetryMinutes": 15,
                    "busyRetryMinutes": 5,
                    "failureRetrySeconds": 30,
                },
            },
        )
        expect(str(plan_result.get("status") or "") == "PASS", "idle main review sweep plan should succeed on controller PASS", failures)
        plan_updates = plan_result.get("planUpdates") if isinstance(plan_result.get("planUpdates"), list) else []
        expect(
            any(isinstance(item, dict) and str(item.get("plan_id") or "") == body_v1_tick_once.IDLE_DELIBERATION_REVIEW_SWEEP_PLAN_ID for item in plan_updates),
            "idle deliberation review sweep should reschedule itself through the body plan update contract",
            failures,
        )
    finally:
        body_v1_tick_once.run_controller_idle_main_review = original_run_controller_idle_main_review
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: timed_thematic_review_pending_floor_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
