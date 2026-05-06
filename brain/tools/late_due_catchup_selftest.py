#!/usr/bin/env python3
"""Focused proof that dueBy is SLA metadata, not an owed-send cutoff."""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile
from datetime import timedelta
from zoneinfo import ZoneInfo

import me_anna_ctl
import me_anna_ctl_core
import me_anna_outbound_actions
import me_anna_temporal_law


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def contact_permission_state() -> dict[str, object]:
    directive = {
        "directiveId": "directive-contact-active-late-catchup",
        "status": "active",
        "domain": "contact_initiation",
        "subjectKey": "contact:operator",
        "summary": "Contact permission is active.",
        "createdAt": "2026-05-05T00:00:00Z",
    }
    return {"directives": [directive], "activeDirectives": [directive]}


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="late-due-catchup-"))
    conn = me_anna_ctl.connect_db(workspace)
    try:
        me_anna_ctl.write_operator_directives_state(workspace, contact_permission_state())
        now_dt = me_anna_outbound_actions.parse_iso(me_anna_ctl.now_iso()) or me_anna_temporal_law.now_dt()
        anchor_dt = now_dt - timedelta(minutes=5)
        due_at = (anchor_dt + timedelta(minutes=1)).replace(microsecond=0)
        due_by = (anchor_dt + timedelta(minutes=2)).replace(microsecond=0)
        due_at_iso = due_at.isoformat().replace("+00:00", "Z")
        due_by_iso = due_by.isoformat().replace("+00:00", "Z")

        action = me_anna_outbound_actions.upsert_action(
            workspace,
            {
                "actionId": "oa-late-catchup",
                "actionKind": "timed_commitment",
                "laneClass": "live_turn",
                "sessionKey": "agent:main:test",
                "sourceTurnId": "turn-late-catchup-001",
                "sourceDirectiveId": "directive-contact-active-late-catchup",
                "canonicalPromptText": "Ok. Message me in 2 minutes and tell me how you feel",
                "rawTransportPrompt": "Ok. Message me in 2 minutes and tell me how you feel",
                "messageTimestamp": anchor_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
                "permissionState": "active",
                "notBefore": due_at_iso,
                "dueBy": due_by_iso,
                "state": "pending",
                "summary": "Late catch-up selftest",
                "deferredTaskPacket": {
                    "taskClass": "deferred_live_turn_due_task",
                    "executorKey": "main_ctl_deferred_turn",
                    "taskPromptText": "Due-time execution context: answer the stored request.",
                    "answerSubjectText": "tell me how you feel",
                },
                "dispatchSchedule": [
                    {
                        "slotId": "oa-late-catchup-1",
                        "index": 0,
                        "notBefore": due_at_iso,
                        "dueBy": due_by_iso,
                        "state": "pending",
                    }
                ],
            },
        )
        reconcile = me_anna_outbound_actions.reconcile(
            workspace,
            directives_state=me_anna_ctl.load_operator_directives_state(workspace),
            reciprocity_state={},
            source_ref="late_due_catchup_selftest",
        )
        eligible = reconcile.get("eligibleActions") if isinstance(reconcile.get("eligibleActions"), list) else []
        expect(reconcile.get("status") == "PASS", f"reconcile should pass: {reconcile}", failures)
        expect(bool(eligible), f"overdue owed task should be eligible, not expired: {reconcile}", failures)
        expect(not (reconcile.get("expiredActions") if isinstance(reconcile.get("expiredActions"), list) else []), f"dueBy must not expire owed task: {reconcile}", failures)
        eligible_slot = ((eligible[0].get("dispatchSchedule") if isinstance(eligible[0], dict) else []) or [{}])[0]
        expect(me_anna_ctl.coerce_text(eligible_slot.get("state")) == "eligible", f"late slot should be eligible: {eligible_slot}", failures)
        expect(bool(eligible_slot.get("late")), f"late slot should record late=true: {eligible_slot}", failures)
        expect(bool(eligible_slot.get("dueWindowMissed")), f"late slot should record dueWindowMissed=true: {eligible_slot}", failures)
        expect(int(eligible_slot.get("lateBySeconds") or 0) > 0, f"late slot should record positive lateBySeconds: {eligible_slot}", failures)

        queued = me_anna_outbound_actions.mark_action_queued(
            workspace,
            action_id="oa-late-catchup",
            operator_message_id="opmsg-late-catchup",
            delivery_queue_id="queue-late-catchup",
            message_text="Realized late answer",
            source_ref="late_due_catchup_selftest",
        )
        queued_slot = ((queued.get("dispatchSchedule") if isinstance(queued.get("dispatchSchedule"), list) else []) or [{}])[0]
        expect(me_anna_ctl.coerce_text(queued.get("state")) == "queued", f"late task should queue: {queued}", failures)
        expect(bool(queued_slot.get("late")), f"queued late slot should preserve late metadata: {queued_slot}", failures)

        sent = me_anna_outbound_actions.mark_action_delivery_result(
            workspace,
            action_id="oa-late-catchup",
            operator_message_id="opmsg-late-catchup",
            delivery_status="sent",
            sent_at=me_anna_ctl.now_iso(),
            telegram_message_id="tg-late-catchup",
            delivery_receipt_at=me_anna_ctl.now_iso(),
            source_ref="late_due_catchup_selftest",
        )
        sent_slot = ((sent.get("dispatchSchedule") if isinstance(sent.get("dispatchSchedule"), list) else []) or [{}])[0]
        proof_path = workspace / pathlib.Path(me_anna_ctl.coerce_text(sent_slot.get("proofPath")))
        proof = json.loads(proof_path.read_text(encoding="utf-8")) if proof_path.exists() else {}
        expect(me_anna_ctl.coerce_text(sent.get("state")) == "sent", f"late task should close as sent: {sent}", failures)
        expect(bool(sent.get("late")), f"sent action should expose late=true: {sent}", failures)
        expect(bool(proof.get("late")), f"delivery proof should expose late=true: {proof}", failures)
        expect(me_anna_ctl.coerce_text(proof.get("deliveryTimingClass")) == "late_catchup", f"proof should mark late_catchup: {proof}", failures)

        intent = me_anna_temporal_law.sync_outbound_action(workspace, action, source_ref="late_due_catchup_selftest")
        evaluated = me_anna_temporal_law.evaluate_intent(
            intent,
            signals_by_id={},
            current_time=now_dt + timedelta(minutes=20),
        )
        expect(me_anna_ctl.coerce_text(evaluated.get("state")) == "due", f"late temporal intent should remain due, not expired: {evaluated}", failures)
        expect(bool(evaluated.get("late")), f"late temporal intent should record late=true: {evaluated}", failures)
        expect(me_anna_ctl.coerce_text(evaluated.get("latestDispatchReason")) == "late_catchup_owed", f"late intent should name owed catch-up: {evaluated}", failures)

        source_anchor = (now_dt - timedelta(minutes=4)).replace(microsecond=0)
        late_start = (source_anchor + timedelta(minutes=1)).isoformat().replace("+00:00", "Z")
        late_end = (source_anchor + timedelta(minutes=2)).isoformat().replace("+00:00", "Z")
        late_commit = me_anna_ctl_core.commit_codex_temporal_directive_proposal(
            conn,
            workspace,
            {
                "proposalClass": "temporal_outbound",
                "domainKey": "operator_contact",
                "intentKind": "timed_commitment",
                "triggerKind": "relative_window",
                "requestedDispatchCount": 1,
                "windowStartAt": late_start,
                "windowEndAt": late_end,
                "timezoneBasis": "Europe/Bucharest",
                "executorKey": "main_ctl_deferred_turn",
                "operatorSummary": "Late commit should catch up.",
                "deferredTaskPrompt": "Tell me how you feel.",
                "deferredTaskAnswerSubject": "Tell me how you feel.",
            },
            prompt="Ok. Message me in 2 minutes and tell me how you feel",
            session_key="agent:main:test",
            turn_id="turn-late-commit-001",
            directives_state=me_anna_ctl.load_operator_directives_state(workspace),
            message_timestamp=source_anchor.isoformat().replace("+00:00", "Z"),
            source_surface="telegram",
        )
        expect(late_commit.get("status") == "PASS", f"commit after dueBy but after source anchor should catch up: {late_commit}", failures)
        expect(me_anna_ctl.coerce_text(late_commit.get("commitTimingClass")) == "after_window_end_late_catchup", f"late commit should record timing class: {late_commit}", failures)
        expect(bool(late_commit.get("late")), f"late commit should expose late=true: {late_commit}", failures)

        stale_commit = me_anna_ctl_core.commit_codex_temporal_directive_proposal(
            conn,
            workspace,
            {
                "proposalClass": "temporal_outbound",
                "domainKey": "operator_contact",
                "intentKind": "timed_commitment",
                "triggerKind": "relative_window",
                "requestedDispatchCount": 1,
                "windowStartAt": "2020-01-01T00:00:00Z",
                "windowEndAt": "2020-01-01T00:01:00Z",
                "timezoneBasis": "Europe/Bucharest",
                "executorKey": "main_ctl_deferred_turn",
                "operatorSummary": "Ancient malformed proposal should not resurrect.",
                "deferredTaskPrompt": "Tell me how you feel.",
            },
            prompt="Ok. Message me in 2 minutes and tell me how you feel",
            session_key="agent:main:test",
            turn_id="turn-stale-commit-001",
            directives_state=me_anna_ctl.load_operator_directives_state(workspace),
            message_timestamp=source_anchor.isoformat().replace("+00:00", "Z"),
            source_surface="telegram",
        )
        expect(stale_commit.get("status") == "FAIL", f"window before source anchor should still fail closed: {stale_commit}", failures)

        clock_spec = me_anna_outbound_actions.request_spec_from_prompt(
            "send me a message today at 21:30 Bucharest time",
            reference_time_iso="2026-03-29T10:00:00Z",
            default_timezone="Europe/Bucharest",
        )
        expect(bool(clock_spec.get("absoluteTimeResolved")), f"exact clock-time prompt should resolve: {clock_spec}", failures)
        expect(me_anna_ctl.coerce_text(clock_spec.get("absoluteTimeIso")) == "2026-03-29T18:30:00Z", f"exact clock-time prompt should normalize to UTC: {clock_spec}", failures)
        expect(me_anna_ctl.coerce_text(clock_spec.get("absoluteWindowEndAt")) == "2026-03-29T18:31:00Z", f"exact clock-time prompt should keep SLA dueBy: {clock_spec}", failures)

        slow_source_anchor = (now_dt - timedelta(minutes=5)).replace(microsecond=0)
        slow_target = (slow_source_anchor + timedelta(minutes=2)).replace(second=0, microsecond=0)
        slow_target_local = slow_target.astimezone(ZoneInfo("Europe/Bucharest"))
        slow_runtime_now = (now_dt + timedelta(seconds=30)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        slow_prompt = f"send me a message today at {slow_target_local:%H:%M} Bucharest time and tell me how you feel"
        slow_canonical, slow_meta = me_anna_ctl_core.canonicalize_future_action_proposal(
            slow_prompt,
            {
                "controllerTimedActionContract": {
                    "kind": "controller_timed_action_contract_v1",
                    "contractSource": "controller_protocol_timing_detector",
                    "actionKind": "timed_commitment",
                }
            },
            workspace=workspace,
            session_key="agent:main:test",
            source_surface="telegram",
            message_timestamp=slow_source_anchor.isoformat().replace("+00:00", "Z"),
            runtime={"timeState": {"wallTimeIso": slow_runtime_now, "timezone": "Europe/Bucharest"}},
        )
        expect(bool(slow_meta.get("obviousTimedOutbound")), f"slow exact-clock canonicalization should still be timed outbound: {slow_meta}", failures)
        expect(not bool(slow_canonical.get("needsClarification")), f"slow exact-clock parse must not clarify only because xhigh crossed the due time: {slow_canonical}", failures)
        expect(
            me_anna_ctl.coerce_text(slow_canonical.get("windowStartAt")) == slow_target.isoformat().replace("+00:00", "Z"),
            f"slow exact-clock should anchor to source receipt, not late parser wall time: {slow_canonical}",
            failures,
        )
        expect(
            me_anna_ctl.coerce_text(slow_canonical.get("windowEndAt"))
            == (slow_target + timedelta(minutes=1)).isoformat().replace("+00:00", "Z"),
            f"slow exact-clock should preserve one-minute SLA dueBy after source-anchored dueAt: {slow_canonical}",
            failures,
        )
    finally:
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        print("FAIL late_due_catchup_selftest")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS late_due_catchup_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
