#!/usr/bin/env python3
"""Temporal awareness and spacetime journal regression selftest."""

from __future__ import annotations

import json
import pathlib
import sqlite3
import tempfile

import me_anna_ctl
import me_anna_ctl_core
import me_anna_spacetime_journal
import me_anna_temporal_law
from compaction_truth_selftest import call_with_payload


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def _intent(
    intent_id: str,
    *,
    state: str,
    next_due_at: str,
    window_end_at: str,
    executor_key: str = "operator_message_delivery",
) -> dict[str, object]:
    return me_anna_temporal_law.normalize_intent_record(
        {
            "temporalIntentId": intent_id,
            "domainKey": "operator_contact" if executor_key == "operator_message_delivery" else "meta",
            "executorKey": executor_key,
            "state": state,
            "windowStartAt": next_due_at,
            "windowEndAt": window_end_at,
            "nextEligibleAt": next_due_at,
            "requestedDispatchCount": 1,
            "remainingDispatchCount": 1 if state != "dispatched" else 0,
            "completedDispatchCount": 0,
            "dispatchSchedule": [
                {
                    "slotId": f"{intent_id}-slot-1",
                    "index": 0,
                    "windowStartAt": next_due_at,
                    "windowEndAt": window_end_at,
                    "state": "due" if state == "due" else "pending",
                }
            ],
        }
    )


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="temporal-awareness-"))
    conn = me_anna_ctl.connect_db(workspace)

    now_text = me_anna_temporal_law.now_iso()
    current_dt = me_anna_temporal_law.parse_iso(now_text) or me_anna_temporal_law.now_dt()
    base_time_state = me_anna_temporal_law.build_time_state()

    idle_state = me_anna_temporal_law.build_temporal_awareness_state(
        workspace,
        time_state=base_time_state,
        intent_state={"entries": []},
        outbound_state={"actions": []},
        source_trigger="selftest_idle",
        source_ref="temporal_awareness_spacetime_selftest",
    )
    expect(me_anna_ctl.coerce_text(idle_state.get("currentTemporalPosture")) == "idle", "no due work should map to idle posture", failures)

    due_soon_intent = _intent(
        "ti-due-soon-selftest-001",
        state="pending",
        next_due_at=(current_dt + me_anna_temporal_law.timedelta(minutes=3)).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        window_end_at=(current_dt + me_anna_temporal_law.timedelta(minutes=4)).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    )
    due_soon_state = me_anna_temporal_law.build_temporal_awareness_state(
        workspace,
        time_state=base_time_state,
        intent_state={"entries": [due_soon_intent]},
        outbound_state={"actions": []},
        source_trigger="selftest_due_soon",
        source_ref="temporal_awareness_spacetime_selftest",
    )
    expect(me_anna_ctl.coerce_text(due_soon_state.get("currentTemporalPosture")) == "due_soon", "next due within 3 minutes should map to due_soon posture", failures)

    watch_intent = _intent(
        "ti-watch-selftest-001",
        state="scheduled",
        next_due_at=(current_dt + me_anna_temporal_law.timedelta(minutes=20)).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        window_end_at=(current_dt + me_anna_temporal_law.timedelta(minutes=21)).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    )
    watch_state = me_anna_temporal_law.build_temporal_awareness_state(
        workspace,
        time_state=base_time_state,
        intent_state={"entries": [watch_intent]},
        outbound_state={"actions": []},
        source_trigger="selftest_watch",
        source_ref="temporal_awareness_spacetime_selftest",
    )
    expect(me_anna_ctl.coerce_text(watch_state.get("currentTemporalPosture")) == "scheduled_watch", "next due within 20 minutes should map to scheduled_watch posture", failures)

    due_now_intent = _intent(
        "ti-due-now-selftest-001",
        state="due",
        next_due_at=(current_dt - me_anna_temporal_law.timedelta(minutes=1)).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        window_end_at=(current_dt + me_anna_temporal_law.timedelta(minutes=1)).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    )
    due_now_state = me_anna_temporal_law.build_temporal_awareness_state(
        workspace,
        time_state=base_time_state,
        intent_state={"entries": [due_now_intent]},
        outbound_state={"actions": []},
        source_trigger="selftest_due_now",
        source_ref="temporal_awareness_spacetime_selftest",
    )
    expect(me_anna_ctl.coerce_text(due_now_state.get("currentTemporalPosture")) == "due_now", "due item open now should map to due_now posture", failures)

    overdue_intent = _intent(
        "ti-overdue-selftest-001",
        state="expired",
        next_due_at=(current_dt - me_anna_temporal_law.timedelta(minutes=10)).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        window_end_at=(current_dt - me_anna_temporal_law.timedelta(minutes=5)).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    )
    overdue_state = me_anna_temporal_law.build_temporal_awareness_state(
        workspace,
        time_state=base_time_state,
        intent_state={"entries": [overdue_intent]},
        outbound_state={"actions": []},
        source_trigger="selftest_overdue",
        source_ref="temporal_awareness_spacetime_selftest",
    )
    expect(me_anna_ctl.coerce_text(overdue_state.get("currentTemporalPosture")) == "overdue_pressure", "overdue item present should map to overdue_pressure posture", failures)
    overdue_resolution = me_anna_temporal_law.set_temporal_overdue_resolution(
        workspace,
        temporal_intent_id="ti-overdue-selftest-001",
        action_id="oa-overdue-selftest-001",
        decision="demote",
        source_ref="temporal_awareness_spacetime_selftest",
        summary="Selftest demoted the recent overdue miss from awareness pressure.",
    )
    demoted_overdue_state = me_anna_temporal_law.build_temporal_awareness_state(
        workspace,
        time_state=base_time_state,
        intent_state={"entries": [overdue_intent]},
        outbound_state={"actions": []},
        source_trigger="selftest_overdue_demoted",
        source_ref="temporal_awareness_spacetime_selftest",
    )
    expect(int(overdue_resolution.get("activeCount") or 0) == 1, "temporal overdue demotion should create one active demotion entry", failures)
    expect(int(demoted_overdue_state.get("overdueCount") or 0) == 0, "demoted overdue miss should no longer count as active overdue pressure", failures)

    me_anna_ctl_core.append_lane_lifecycle_event(
        workspace,
        "main",
        {
            "eventType": "main_turn_started",
            "sessionKey": "agent:main:telegram:direct:test",
            "turnId": "turn-spacetime-selftest-001",
            "summary": "Main turn started for spacetime journal selftest.",
            "sourceRef": "temporal_awareness_spacetime_selftest",
        },
    )
    me_anna_temporal_law.append_temporal_event(
        workspace,
        {
            "temporalIntentId": "ti-journal-selftest-001",
            "eventKind": "intent_due",
            "detail": {
                "actionId": "oa-journal-selftest-001",
                "temporalWorkflowId": "temporal-intent:ti-journal-selftest-001",
                "temporalRunId": "run-journal-selftest-001",
                "operatorMessageId": "msg-journal-selftest-001",
                "queueId": "queue-journal-selftest-001",
                "sourceRef": "temporal_awareness_spacetime_selftest",
            },
            "summary": "Temporal intent became due during the selftest.",
        },
    )
    me_anna_ctl_core.create_operator_message(
        conn,
        workspace,
        {
            "queueId": "queue-journal-selftest-001",
            "reflectionId": "",
            "sessionKey": "agent:main:telegram:direct:test",
            "mode": "operator_reciprocity",
            "title": "Check-in",
            "summary": "Journal selftest message",
            "detail": {"actionId": "oa-journal-selftest-001"},
            "packetId": "",
            "scratchPath": "",
        },
        "important",
        "Check-in",
        "Journal selftest message",
        "Why now",
        "Do the bounded thing.",
        "telegram",
        "",
        "",
        [],
        context_json={
            "sourceActionId": "oa-journal-selftest-001",
            "sourceTurnId": "turn-spacetime-selftest-001",
            "deferredTaskPacket": {"packetId": "dpt-journal-selftest-001"},
        },
    )

    turn_review = me_anna_spacetime_journal.review_spacetime_journal(
        conn,
        {
            "sessionKey": "agent:main:telegram:direct:test",
            "turnId": "turn-spacetime-selftest-001",
            "limit": 20,
        },
    )
    turn_entries = turn_review.get("entries") if isinstance(turn_review.get("entries"), list) else []
    action_review = me_anna_spacetime_journal.review_spacetime_journal(
        conn,
        {
            "actionId": "oa-journal-selftest-001",
            "limit": 20,
        },
    )
    action_entries = action_review.get("entries") if isinstance(action_review.get("entries"), list) else []
    expect(bool(turn_entries), "journal review should return entries for linked turn filters", failures)
    expect(bool(action_entries), "journal review should return entries for linked action filters", failures)
    expect(any(me_anna_ctl.coerce_text(item.get("stream")) == "turn" for item in turn_entries if isinstance(item, dict)), "turn lifecycle should direct-write into the spacetime journal", failures)
    expect(any(me_anna_ctl.coerce_text(item.get("stream")) == "temporal_intent" for item in action_entries if isinstance(item, dict)), "temporal lifecycle should direct-write into the spacetime journal", failures)
    expect(any(me_anna_ctl.coerce_text(item.get("stream")) == "operator_message" for item in action_entries if isinstance(item, dict)), "operator message creation should direct-write into the spacetime journal", failures)
    expect(
        any(
            me_anna_ctl.coerce_text(item.get("workflowId")) == "temporal-intent:ti-journal-selftest-001"
            and me_anna_ctl.coerce_text(item.get("workflowRunId")) == "run-journal-selftest-001"
            for item in action_entries
            if isinstance(item, dict)
        ),
        "journal rows should preserve workflow id and workflow run id when Temporal linkage exists",
        failures,
    )

    lifecycle_dir = workspace / "brain" / "_state" / "lifecycle"
    lifecycle_dir.mkdir(parents=True, exist_ok=True)
    temporal_import_path = lifecycle_dir / "temporal-events.jsonl"
    mirror_import_path = lifecycle_dir / "temporal-mirror-events.jsonl"
    temporal_import_path.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "eventId": "tev-import-selftest-001",
                        "temporalIntentId": "ti-import-selftest-001",
                        "eventKind": "intent_due",
                        "at": "2026-03-29T00:00:00Z",
                        "detail": {"actionId": "oa-import-selftest-001"},
                        "summary": "Imported temporal event.",
                    },
                    ensure_ascii=True,
                )
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    mirror_import_path.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "eventType": "temporal_mirror_synced",
                        "createdAt": "2026-03-29T00:00:01Z",
                        "temporalIntentId": "ti-import-selftest-001",
                        "temporalWorkflowId": "temporal-intent:ti-import-selftest-001",
                        "temporalRunId": "run-import-selftest-001",
                        "summary": "Imported temporal mirror event.",
                        "sourceRef": "temporal_awareness_spacetime_selftest",
                    },
                    ensure_ascii=True,
                )
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    import_first = me_anna_spacetime_journal.import_legacy_sources(
        workspace,
        conn,
        {"sources": ["temporal-events.jsonl", "temporal-mirror-events.jsonl"]},
    )
    import_second = me_anna_spacetime_journal.import_legacy_sources(
        workspace,
        conn,
        {"sources": ["temporal-events.jsonl", "temporal-mirror-events.jsonl"]},
    )
    expect(int(import_first.get("importedCount") or 0) >= 2, "first import should ingest the selected legacy sources", failures)
    expect(int(import_second.get("importedCount") or 0) == 0, "repeated import should be idempotent through journal cursors", failures)

    awareness_cmd = call_with_payload(
        me_anna_ctl_core.cmd_temporal_awareness_review,
        {"sourceRef": "temporal_awareness_spacetime_selftest"},
        workspace=workspace,
    )
    expect(awareness_cmd.get("status") == "PASS", "temporal-awareness-review should pass", failures)
    expect(bool(awareness_cmd.get("temporalAwarenessState")), "temporal-awareness-review should expose temporalAwarenessState", failures)

    journal_review_cmd = call_with_payload(
        me_anna_ctl_core.cmd_spacetime_journal_review,
        {"actionId": "oa-journal-selftest-001", "limit": 20},
        workspace=workspace,
    )
    expect(journal_review_cmd.get("status") == "PASS", "spacetime-journal-review should pass", failures)
    expect(bool(journal_review_cmd.get("spacetimeJournalEntries")), "spacetime-journal-review should return filtered journal entries", failures)

    journal_import_cmd = call_with_payload(
        me_anna_ctl_core.cmd_spacetime_journal_import,
        {"sources": ["temporal-events.jsonl", "temporal-mirror-events.jsonl"]},
        workspace=workspace,
    )
    expect(journal_import_cmd.get("status") == "PASS", "spacetime-journal-import should pass", failures)
    expect(bool(journal_import_cmd.get("spacetimeJournalSummary")), "spacetime-journal-import should surface the updated journal summary", failures)

    if failures:
        raise SystemExit("FAIL temporal_awareness_spacetime_selftest\n- " + "\n- ".join(failures))
    print("PASS temporal_awareness_spacetime_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
