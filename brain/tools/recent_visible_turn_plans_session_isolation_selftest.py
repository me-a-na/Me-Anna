#!/usr/bin/env python3
"""Focused selftest for recent visible turn session isolation."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    tmp = tempfile.mkdtemp(prefix="me-anna-recent-visible-turn-plans-")
    try:
        workspace = pathlib.Path(tmp)
        conn = core.connect_db(workspace)
        now_a = "2026-04-17T01:00:00Z"
        now_b = "2026-04-17T01:01:00Z"
        now_c = "2026-04-17T01:02:00Z"

        core.upsert_turn_plan(
            conn,
            {
                "turnId": "turn-session-a",
                "sessionKey": "agent:main:test:session-a",
                "agentId": "main",
                "turnMode": "interactive_execute",
                "authorityClass": "safe_prepare",
                "verificationState": "verified",
                "promptHash": core.text_hash("session a prompt"),
                "promptPreview": "session a prompt",
                "planSummary": "session a prompt",
                "nextAction": "answer the user directly",
                "recoveryMode": False,
                "originClass": "operator",
                "visibilityClass": "operator_visible",
                "originRef": "",
                "createdAt": now_a,
                "updatedAt": now_a,
            },
        )
        core.upsert_turn_plan(
            conn,
            {
                "turnId": "turn-session-b-1",
                "sessionKey": "agent:main:test:session-b",
                "agentId": "main",
                "turnMode": "interactive_execute",
                "authorityClass": "safe_prepare",
                "verificationState": "verified",
                "promptHash": core.text_hash("session b prompt 1"),
                "promptPreview": "session b prompt 1",
                "planSummary": "session b prompt 1",
                "nextAction": "answer the user directly",
                "recoveryMode": False,
                "originClass": "operator",
                "visibilityClass": "operator_visible",
                "originRef": "",
                "createdAt": now_b,
                "updatedAt": now_b,
            },
        )
        core.upsert_turn_plan(
            conn,
            {
                "turnId": "turn-session-b-2",
                "sessionKey": "agent:main:test:session-b",
                "agentId": "main",
                "turnMode": "interactive_execute",
                "authorityClass": "safe_prepare",
                "verificationState": "verified",
                "promptHash": core.text_hash("session b prompt 2"),
                "promptPreview": "session b prompt 2",
                "planSummary": "session b prompt 2",
                "nextAction": "answer the user directly",
                "recoveryMode": False,
                "originClass": "operator",
                "visibilityClass": "operator_visible",
                "originRef": "",
                "createdAt": now_c,
                "updatedAt": now_c,
            },
        )
        conn.commit()

        isolated_rows = core.recent_visible_turn_plans(conn, "agent:main:test:session-a", limit=6)
        isolated_turn_ids = [core.coerce_text(row["turn_id"]) for row in isolated_rows]
        expect(
            isolated_turn_ids == ["turn-session-a"],
            "preferred session lookup should not backfill unrelated turns from other sessions",
            failures,
        )

        isolated_window = core.build_recent_turn_window(
            conn,
            workspace,
            session_key="agent:main:test:session-a",
            limit=6,
        )
        isolated_window_turn_ids = [core.coerce_text(item.get("turnId")) for item in isolated_window if isinstance(item, dict)]
        expect(
            isolated_window_turn_ids == ["turn-session-a"],
            "build_recent_turn_window should stay exact-session scoped when a preferred session key is provided",
            failures,
        )

        global_rows = core.recent_visible_turn_plans(conn, "", limit=3)
        global_turn_ids = [core.coerce_text(row["turn_id"]) for row in global_rows]
        expect(
            global_turn_ids == ["turn-session-b-2", "turn-session-b-1", "turn-session-a"],
            "global recent turn lookup should still return newest visible turns when no session is provided",
            failures,
        )

        conn.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL recent_visible_turn_plans_session_isolation_selftest\n- " + "\n- ".join(failures))
    print("PASS recent_visible_turn_plans_session_isolation_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
