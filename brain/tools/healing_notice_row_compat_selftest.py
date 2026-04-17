#!/usr/bin/env python3
"""Regression for sqlite Row compatibility in healing notice suppression."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_ctl_core as ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="healing-row-compat-"))
    conn = ctl.connect_db(workspace)

    now = ctl.now_iso()
    conn.execute(
        """
        INSERT INTO turn_plans(
            turn_id, session_key, turn_mode, authority_class, verification_state,
            prompt_preview, next_action, created_at, updated_at, origin_class, visibility_class, origin_ref
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            "turn-healing-row-001",
            "agent:main:telegram:direct:test",
            "interactive_execute",
            "safe_prepare",
            "verified",
            "please patch the system now",
            "answer directly",
            now,
            now,
            "operator",
            "operator_visible",
            "",
        ),
    )
    conn.commit()
    action = {
        "laneId": "main",
        "actionClass": "review_only",
        "healthClass": "degraded",
        "summary": "Main lane review-only healing action.",
    }
    try:
        result = ctl.should_suppress_review_only_healing_notice(
            conn,
            workspace,
            action,
            effective_session="agent:main:telegram:direct:test",
        )
        expect(result is True, "review-only healing notice should suppress cleanly when latest_visible_turn_plan returns a sqlite row", failures)
    finally:
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        print(f"FAIL {len(failures)}")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS healing_notice_row_compat_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
