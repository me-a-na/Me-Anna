#!/usr/bin/env python3
"""Regression selftest for canonical turn-state bundle/projection sync."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_ctl_core


SHARED_FIELDS = (
    ("turnId", "turn_id"),
    ("sessionKey", "session_key"),
    ("turnMode", "turn_mode"),
    ("authorityClass", "authority_class"),
    ("verificationState", "verification_state"),
    ("promptPreview", "prompt_preview"),
    ("nextAction", "next_action"),
    ("originClass", "origin_class"),
    ("visibilityClass", "visibility_class"),
    ("originRef", "origin_ref"),
    ("createdAt", "created_at"),
    ("updatedAt", "updated_at"),
)


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def assert_projection_matches(
    row,
    bundle: dict[str, object],
    failures: list[str],
    *,
    context: str,
) -> None:
    summary = bundle.get("canonicalSummary") if isinstance(bundle.get("canonicalSummary"), dict) else {}
    row_keys = set(row.keys()) if hasattr(row, "keys") else set()
    for bundle_key, row_key in SHARED_FIELDS:
        if row_key not in row_keys:
            continue
        expect(
            str(summary.get(bundle_key) or "") == str(row[row_key] or ""),
            f"{context}: {bundle_key} should match between bundle canonicalSummary and turn_plans projection",
            failures,
        )


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="turn-state-projection-sync-"))
    conn = me_anna_ctl_core.connect_db(workspace)
    try:
        session_key = "agent:main:telegram:direct:test"
        turn_id = "turn-sync-001"
        created_at = "2026-04-14T10:00:00Z"
        start_plan = {
            "turnId": turn_id,
            "sessionKey": session_key,
            "agentId": "main",
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": me_anna_ctl_core.VERIFICATION_PENDING,
            "promptHash": "hash-start",
            "promptPreview": "Test prompt preview",
            "planSummary": "Test plan summary",
            "nextAction": "reply with bounded answer only",
            "recoveryMode": False,
            "originClass": "operator",
            "visibilityClass": "operator_visible",
            "originRef": session_key,
            "createdAt": created_at,
            "updatedAt": created_at,
        }
        start_runtime = me_anna_ctl_core.ensure_runtime_defaults({})
        start_result = {
            "status": "PASS",
            "reason": "turn start selftest",
            "turnId": turn_id,
            "sessionKey": session_key,
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": me_anna_ctl_core.VERIFICATION_PENDING,
            "nextAction": "reply with bounded answer only",
        }
        start_bundle = me_anna_ctl_core.build_turn_state_bundle(start_result, start_plan, start_runtime)
        persisted_start = me_anna_ctl_core.persist_canonical_turn_state_bundle(
            conn,
            workspace,
            start_bundle,
            fallback_plan=start_plan,
        )
        start_row = conn.execute(
            """
            SELECT turn_id, session_key, turn_mode, authority_class, verification_state,
                   prompt_preview, next_action, origin_class, visibility_class, origin_ref,
                   created_at, updated_at
            FROM turn_plans WHERE turn_id = ?;
            """,
            (turn_id,),
        ).fetchone()
        expect(start_row is not None, "turn start projection row should be written", failures)
        if start_row is not None:
            assert_projection_matches(start_row, persisted_start["bundle"], failures, context="turn_start")

        end_bundle = dict(persisted_start["bundle"])
        end_bundle["replyChoiceSelection"] = {"selectedReplyId": "choice-1", "selectionClass": "single_choice"}
        end_bundle["boundTermDrilldownMatch"] = {"termId": "term-1", "needsClarification": False}
        end_bundle["sdkCutoverAttempt"] = {"status": "used", "family": "self_identity"}
        end_bundle["verificationState"] = "verified"
        end_bundle["nextAction"] = "reply with verified answer only"
        end_bundle["updatedAt"] = "2026-04-14T10:01:00Z"
        end_plan = {
            **persisted_start["turnPlan"],
            "verificationState": "verified",
            "nextAction": "reply with verified answer only",
            "updatedAt": "2026-04-14T10:01:00Z",
        }
        persisted_end = me_anna_ctl_core.persist_canonical_turn_state_bundle(
            conn,
            workspace,
            end_bundle,
            fallback_plan=end_plan,
        )
        end_row = conn.execute(
            """
            SELECT turn_id, session_key, turn_mode, authority_class, verification_state,
                   prompt_preview, next_action, origin_class, visibility_class, origin_ref,
                   created_at, updated_at
            FROM turn_plans WHERE turn_id = ?;
            """,
            (turn_id,),
        ).fetchone()
        expect(end_row is not None, "turn end projection row should remain present", failures)
        if end_row is not None:
            assert_projection_matches(end_row, persisted_end["bundle"], failures, context="turn_end")
            expect(
                "replyChoiceSelection" not in end_row.keys(),
                "turn_plans projection must not gain bundle-only replyChoiceSelection ownership",
                failures,
            )
            expect(
                "boundTermDrilldownMatch" not in end_row.keys(),
                "turn_plans projection must not gain bundle-only boundTermDrilldownMatch ownership",
                failures,
            )
            expect(
                "sdkCutoverAttempt" not in end_row.keys(),
                "turn_plans projection must not gain bundle-only sdkCutoverAttempt ownership",
                failures,
            )

        latest_row = me_anna_ctl_core.latest_visible_turn_plan(conn, session_key)
        expect(latest_row is not None, "latest_visible_turn_plan should return the canonical projected row", failures)
        hydrated_bundle = me_anna_ctl_core.read_turn_state_bundle(workspace, turn_id)
        if latest_row is not None:
            assert_projection_matches(latest_row, hydrated_bundle, failures, context="latest_visible_turn_plan")
        expect(
            isinstance(hydrated_bundle.get("replyChoiceSelection"), dict) and hydrated_bundle["replyChoiceSelection"].get("selectedReplyId") == "choice-1",
            "replyChoiceSelection should survive as a bundle-owned field after turn end",
            failures,
        )
        expect(
            isinstance(hydrated_bundle.get("boundTermDrilldownMatch"), dict) and hydrated_bundle["boundTermDrilldownMatch"].get("termId") == "term-1",
            "boundTermDrilldownMatch should survive as a bundle-owned field after turn end",
            failures,
        )
        expect(
            isinstance(hydrated_bundle.get("sdkCutoverAttempt"), dict) and hydrated_bundle["sdkCutoverAttempt"].get("status") == "used",
            "sdkCutoverAttempt should survive as a bundle-owned field after turn end",
            failures,
        )
    finally:
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for message in failures:
            print(f"FAIL: {message}")
        return 1

    print("PASS: turn_state_projection_sync_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
