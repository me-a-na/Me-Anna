#!/usr/bin/env python3
"""Focused selftest for bounded history-archive failure replies."""

from __future__ import annotations

import argparse
import pathlib
import shutil
import tempfile

import me_anna_ctl_core
from compaction_truth_selftest import store_runtime
from ordinary_turn_inner_consult_selftest import route_result_for_prompt, seed_runtime


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def call_with_payload(func, payload: dict, *, workspace: pathlib.Path):
    original = me_anna_ctl_core.parse_json_stdin
    me_anna_ctl_core.parse_json_stdin = lambda: dict(payload if isinstance(payload, dict) else {})
    try:
        return func(argparse.Namespace(workspace=str(workspace)))
    finally:
        me_anna_ctl_core.parse_json_stdin = original


def call_turn_start_thin(payload: dict, *, workspace: pathlib.Path) -> dict:
    result = call_with_payload(me_anna_ctl_core.cmd_turn_start, dict(payload if isinstance(payload, dict) else {}), workspace=workspace)
    turn_id = me_anna_ctl_core.coerce_text(result.get("turnId"))
    if not turn_id:
        return result
    turn_state_result = call_with_payload(me_anna_ctl_core.cmd_turn_state, {"turnId": turn_id}, workspace=workspace)
    out = dict(result)
    out["turnState"] = turn_state_result.get("turnState") if isinstance(turn_state_result.get("turnState"), dict) else {}
    return out


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="history-archive-failure-"))
    (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
    conn = me_anna_ctl_core.connect_db(workspace)
    original_refresh = me_anna_ctl_core.me_anna_memory_index.refresh_memory_index_state
    try:
        now_iso = me_anna_ctl_core.now_iso()
        session_key = "agent:main:telegram:direct:history-archive-failure-selftest"
        store_runtime(conn, seed_runtime(now_iso, session_key))

        def fake_refresh_memory_index_state(*_args, **_kwargs):
            state = {
                "kind": "me_anna_memory_index_state_v1",
                "available": True,
                "summary": "history archive unavailable in focused selftest",
                "recallQueryClass": "history_archive",
                "memoryQueryClass": "history_archive",
                "historyRecallAvailable": False,
                "historyRecallSufficient": False,
                "historyRecallFallbackAllowed": False,
                "historyRecallFailureReason": "controller_archive_recall_unavailable",
                "historyRecallProvenanceClass": "history_archive_recall",
                "historyRecallFailureReplyOnly": "I cannot answer that reliably from the available archive evidence right now. Confidence is unavailable.",
                "historyRecallQuestionRows": [],
                "historyRecallPriorAnswerCandidates": [],
                "historyRecallContext": "History Recall (auto):\n- Archive recall unavailable: controller_archive_recall_unavailable",
                "durableSemanticRecallContext": "",
                "recallBindSummary": "Recall binder could not bind trustworthy history evidence.",
                "timeWindowClass": "oldest_available",
                "normalizedTimeWindow": "",
                "recallConfidenceClass": "unavailable",
                "recallTimeAnchorIso": "2026-04-18T00:00:00Z",
                "recallTimeAnchorSource": "runtime.timeState",
                "recallTimezone": "Europe/Bucharest",
            }
            me_anna_ctl_core.me_anna_memory_index.write_json(
                workspace / me_anna_ctl_core.me_anna_memory_index.MEMORY_INDEX_STATE_REL,
                state,
            )
            return state

        me_anna_ctl_core.me_anna_memory_index.refresh_memory_index_state = fake_refresh_memory_index_state

        prompt = "what is the oldest conversation you remember between me and you, what date?"
        result = call_turn_start_thin(
            {
                "prompt": prompt,
                "agentId": "main",
                "sessionKey": session_key,
                "routeDecision": route_result_for_prompt(prompt, "world_runtime"),
            },
            workspace=workspace,
        )
        turn_state = result.get("turnState") if isinstance(result.get("turnState"), dict) else {}
        failure_line = "I cannot answer that reliably from the available archive evidence right now. Confidence is unavailable."

        expect(
            str(result.get("controllerReplyOnly") or "") == failure_line,
            "turn-start should emit the bounded archive failure line directly",
            failures,
        )
        expect(
            str(turn_state.get("controllerReplyOnly") or "") == failure_line,
            "turn-state should persist the bounded archive failure line",
            failures,
        )
        expect(
            prompt != str(result.get("controllerReplyOnly") or ""),
            "turn-start should not echo the operator prompt on archive failure",
            failures,
        )
    finally:
        me_anna_ctl_core.me_anna_memory_index.refresh_memory_index_state = original_refresh
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        print("FAIL history_archive_failure_reply_selftest")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS history_archive_failure_reply_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
