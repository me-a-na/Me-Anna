#!/usr/bin/env python3
"""Regression selftest for bundle-only writer discipline on turn-state projection."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_ctl_core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def projection_snapshot(row) -> tuple[str, ...]:
    return (
        str(row["turn_id"]),
        str(row["session_key"]),
        str(row["turn_mode"]),
        str(row["authority_class"]),
        str(row["verification_state"]),
        str(row["prompt_preview"]),
        str(row["next_action"]),
        str(row["origin_class"]),
        str(row["visibility_class"]),
        str(row["origin_ref"]),
        str(row["created_at"]),
        str(row["updated_at"]),
    )


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="turn-state-writer-discipline-"))
    conn = me_anna_ctl_core.connect_db(workspace)
    try:
        turn_id = "turn-discipline-001"
        session_key = "agent:main:telegram:direct:test"
        current_iso = me_anna_ctl_core.now_iso()
        plan = {
            "turnId": turn_id,
            "sessionKey": session_key,
            "agentId": "main",
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": me_anna_ctl_core.VERIFICATION_PENDING,
            "promptHash": "hash-discipline",
            "promptPreview": "Discipline prompt preview",
            "planSummary": "Discipline plan summary",
            "nextAction": "reply with bounded answer only",
            "recoveryMode": False,
            "originClass": "operator",
            "visibilityClass": "operator_visible",
            "originRef": session_key,
            "createdAt": current_iso,
            "updatedAt": current_iso,
        }
        runtime = me_anna_ctl_core.ensure_runtime_defaults({})
        result = {
            "status": "PASS",
            "reason": "writer discipline selftest",
            "turnId": turn_id,
            "sessionKey": session_key,
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": me_anna_ctl_core.VERIFICATION_PENDING,
            "nextAction": "reply with bounded answer only",
        }
        bundle = me_anna_ctl_core.build_turn_state_bundle(result, plan, runtime)
        persisted = me_anna_ctl_core.persist_canonical_turn_state_bundle(
            conn,
            workspace,
            bundle,
            fallback_plan=plan,
        )
        original_row = conn.execute(
            """
            SELECT turn_id, session_key, turn_mode, authority_class, verification_state,
                   prompt_preview, next_action, origin_class, visibility_class, origin_ref,
                   created_at, updated_at
            FROM turn_plans WHERE turn_id = ?;
            """,
            (turn_id,),
        ).fetchone()
        expect(original_row is not None, "baseline projected turn row should exist", failures)
        if original_row is None:
            raise RuntimeError("missing baseline row")
        original_projection = projection_snapshot(original_row)

        mutated_bundle = dict(persisted["bundle"])
        mutated_bundle["duplicateSuppressed"] = True
        mutated_bundle["duplicateReason"] = "duplicate_message"
        mutated_bundle["nonCanonicalReplay"] = True
        mutated_bundle["replyChoiceSelection"] = {"selectedReplyId": "choice-2"}
        mutated_bundle["boundTermDrilldownMatch"] = {"termId": "term-2"}
        mutated_bundle["sdkCutoverAttempt"] = {"status": "shadow"}
        mutated_bundle["assistantText"] = "Visible final answer.\n\n1. first option\n2. second option\n3. third option"
        mutated_bundle["directReplyText"] = "stale direct reply"
        mutated_bundle["finalAnswerObedienceAudit"] = {
            "available": True,
            "applicable": True,
            "status": "PASS",
            "reason": "final visible answer obeyed the contract",
        }
        persisted_mutation = me_anna_ctl_core.persist_canonical_turn_state_bundle(
            conn,
            workspace,
            mutated_bundle,
            fallback_plan=persisted["turnPlan"],
        )
        mutated_row = conn.execute(
            """
            SELECT turn_id, session_key, turn_mode, authority_class, verification_state,
                   prompt_preview, next_action, origin_class, visibility_class, origin_ref,
                   created_at, updated_at
            FROM turn_plans WHERE turn_id = ?;
            """,
            (turn_id,),
        ).fetchone()
        expect(mutated_row is not None, "mutated projected turn row should still exist", failures)
        if mutated_row is not None:
            expect(
                projection_snapshot(mutated_row) == original_projection,
                "bundle-only mutation and replay flags must not create a competing turn summary writer",
                failures,
            )
        latest_row = me_anna_ctl_core.latest_visible_turn_plan(conn, session_key)
        hydrated_bundle = me_anna_ctl_core.read_turn_state_bundle(workspace, turn_id)
        expect(latest_row is not None, "latest_visible_turn_plan should still resolve the canonical projected row", failures)
        expect(
            isinstance(hydrated_bundle.get("replyChoiceSelection"), dict) and hydrated_bundle["replyChoiceSelection"].get("selectedReplyId") == "choice-2",
            "bundle-only replyChoiceSelection mutation should be preserved in the bundle",
            failures,
        )
        expect(
            isinstance(hydrated_bundle.get("canonicalSummary"), dict)
            and str((hydrated_bundle.get("canonicalSummary") or {}).get("nextAction") or "") == "reply with bounded answer only",
            "canonicalSummary should remain stable when only bundle-owned fields mutate",
            failures,
        )
        expect(
            isinstance(persisted_mutation.get("turnPlan"), dict)
            and str((persisted_mutation.get("turnPlan") or {}).get("nextAction") or "") == "reply with bounded answer only",
            "projection helper should preserve the canonical nextAction under bundle-only mutations",
            failures,
        )
        expect(
            "Visible final answer." in me_anna_ctl_core.extract_assistant_text_from_turn_state_bundle(hydrated_bundle)
            and "1. first option" in me_anna_ctl_core.extract_assistant_text_from_turn_state_bundle(hydrated_bundle)
            and "3. third option" in me_anna_ctl_core.extract_assistant_text_from_turn_state_bundle(hydrated_bundle),
            "recent turn extraction should prefer the persisted visible assistantText over stale directReplyText",
            failures,
        )
        expect(
            isinstance(hydrated_bundle.get("finalAnswerObedienceAudit"), dict)
            and str((hydrated_bundle.get("finalAnswerObedienceAudit") or {}).get("status") or "") == "PASS",
            "persisted bundle should preserve an already-computed finalAnswerObedienceAudit instead of recomputing from stale direct reply text",
            failures,
        )
        enumerated_frame = next(
            (
                frame
                for frame in me_anna_ctl_core.normalize_assistant_answer_frames(hydrated_bundle.get("assistantAnswerFrames"))
                if me_anna_ctl_core.coerce_text((frame if isinstance(frame, dict) else {}).get("frameKind")) == "enumerated_items"
            ),
            {},
        )
        expect(
            bool(enumerated_frame),
            "persisted bundle should retain the current-turn enumerated answer frame instead of collapsing to stale answer-object-only frames",
            failures,
        )
    finally:
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for message in failures:
            print(f"FAIL: {message}")
        return 1

    print("PASS: turn_state_writer_discipline_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
