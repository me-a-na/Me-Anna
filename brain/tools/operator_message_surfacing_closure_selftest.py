#!/usr/bin/env python3
"""Operator message surfacing closure selftest."""

from __future__ import annotations

import argparse
import io
import json
import pathlib
import sqlite3
import tempfile
import sys
import shutil
import types

import body_v1_tick_once
import me_anna_ctl_core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def with_stdin_text(text: str):
    class _StdinSwap:
        def __enter__(self):
            self._original = sys.stdin
            sys.stdin = io.StringIO(text)

        def __exit__(self, exc_type, exc, tb):
            sys.stdin = self._original

    return _StdinSwap()


def create_pending_message(
    conn: sqlite3.Connection,
    workspace: pathlib.Path,
    *,
    session_key: str,
    title: str,
    message: str,
    origin_class: str,
    visibility_class: str,
    origin_ref: str,
    deliver_after: str = "",
    mode: str = "11d_notice",
    detail: dict | None = None,
) -> dict[str, object]:
    queue_item = {
        "queueId": "",
        "reflectionId": "",
        "sessionKey": session_key,
        "mode": mode,
        "title": title,
        "summary": message,
        "detail": detail if isinstance(detail, dict) else {},
        "originClass": origin_class,
        "visibilityClass": visibility_class,
        "originRef": origin_ref,
    }
    return me_anna_ctl_core.create_operator_message(
        conn,
        workspace,
        queue_item,
        "important",
        title,
        message,
        "selftest why now",
        "selftest next action",
        "telegram",
        "",
        "",
        [],
        deliver_after=deliver_after,
    )


def seed_active_main_turn(conn: sqlite3.Connection, workspace: pathlib.Path) -> None:
    me_anna_ctl_core.upsert_turn_plan(
        conn,
        {
            "turnId": "turn-real-main",
            "sessionKey": "agent:main:real-operator",
            "agentId": "main",
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": "pending",
            "promptHash": "hash-real-main",
            "promptPreview": "real operator turn",
            "planSummary": "real operator turn",
            "nextAction": "answer the operator",
            "recoveryMode": False,
            "originClass": "operator",
            "visibilityClass": "operator_visible",
            "originRef": "real_turn",
            "createdAt": "2026-03-30T00:00:00Z",
            "updatedAt": "2026-03-30T00:00:00Z",
        },
    )
    me_anna_ctl_core.append_lane_lifecycle_event(
        workspace,
        "main",
        {
            "eventType": "main_turn_started",
            "sessionKey": "agent:main:real-operator",
            "turnId": "turn-real-main",
            "turnMode": "interactive_execute",
            "authorityClass": "safe_prepare",
            "verificationState": "pending",
            "sourceRef": "turn-real-main",
            "summary": "Real operator turn",
            "originClass": "operator",
            "visibilityClass": "operator_visible",
            "originRef": "real_turn",
        },
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Operator message surfacing closure selftest")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.parse_args()

    failures: list[str] = []

    workspace = pathlib.Path(tempfile.mkdtemp(prefix="operator-message-surfacing-"))
    notify_target = workspace / "brain" / "tools" / "me_anna_notify.py"
    notify_target.parent.mkdir(parents=True, exist_ok=True)
    notify_target.write_text(
        pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_notify.py").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    conn = me_anna_ctl_core.connect_db(workspace)
    conn.row_factory = sqlite3.Row
    try:
            visible_msg = create_pending_message(
                conn,
                workspace,
                session_key="agent:main:real-operator",
                title="11D candidate: reply_surface_overlay",
                message="real visible 11d notice",
                origin_class="operator",
                visibility_class="operator_visible",
                origin_ref="cand-real",
            )
            hidden_msg = create_pending_message(
                conn,
                workspace,
                session_key="agent:main:synthetic-acceptance",
                title="11D candidate: hidden",
                message="hidden synthetic 11d notice",
                origin_class="synthetic_acceptance",
                visibility_class="hidden_synthetic",
                origin_ref="cand-hidden",
            )

            gate_idle = me_anna_ctl_core.build_operator_message_delivery_autosweep_gate(conn, workspace)
            expect(bool(gate_idle.get("shouldRun")), "autosweep should run when a visible pending message exists and main is idle", failures)
            expect(int(gate_idle.get("pendingVisibleCount") or 0) == 1, "autosweep should initially count the one visible pending operator message", failures)
            expect(
                str(visible_msg.get("messageId") or "") in (gate_idle.get("eligibleMessageIds") or []),
                "autosweep should include the visible pending message id",
                failures,
            )
            expect(
                str(hidden_msg.get("messageId") or "") not in (gate_idle.get("eligibleMessageIds") or []),
                "autosweep should exclude hidden synthetic pending message ids",
                failures,
            )
            original_record_self_finding = me_anna_ctl_core.record_self_finding_for_notice
            original_deliberate_self_finding = me_anna_ctl_core.deliberate_self_finding
            me_anna_ctl_core.record_self_finding_for_notice = lambda *_args, **_kwargs: {
                "findingId": "finding-awareness-test",
                "summary": "bounded internal awareness update",
            }
            me_anna_ctl_core.deliberate_self_finding = lambda *_args, **_kwargs: {
                "deliberationId": "delib-awareness-test",
                "decisionClass": "emit_notice",
                "adviceSummary": "emit_notice",
            }
            try:
                awareness_msg = create_pending_message(
                    conn,
                    workspace,
                    session_key="agent:main:real-operator",
                    title="Implementation awareness update",
                    message="bounded internal awareness update",
                    origin_class="operator",
                    visibility_class="operator_visible",
                    origin_ref="awdelta-test",
                    mode="implementation_awareness_review",
                    detail={
                        "operatorSurfaceCandidate": True,
                        "implementationAwarenessDeltaId": "awdelta-test",
                        "awarenessSourceClass": "implementation_awareness",
                    },
                )
            finally:
                me_anna_ctl_core.record_self_finding_for_notice = original_record_self_finding
                me_anna_ctl_core.deliberate_self_finding = original_deliberate_self_finding
            awareness_row = conn.execute(
                "SELECT context_json FROM operator_messages WHERE message_id = ? LIMIT 1;",
                (str(awareness_msg.get("messageId") or ""),),
            ).fetchone()
            awareness_context = json.loads(str(awareness_row["context_json"] or "{}")) if awareness_row else {}
            expect(bool(str(awareness_context.get("selfFindingId") or "")), "generic awareness operator message should capture selfFindingId", failures)
            expect(bool(str(awareness_context.get("selfDeliberationId") or "")), "generic awareness operator message should capture selfDeliberationId", failures)
            expect(isinstance(awareness_context.get("noticeIntent"), dict), "generic awareness operator message should attach a noticeIntent", failures)
            gate_idle = me_anna_ctl_core.build_operator_message_delivery_autosweep_gate(conn, workspace)
            expect(
                str(awareness_msg.get("messageId") or "") in (gate_idle.get("eligibleMessageIds") or []),
                "autosweep should include the visible awareness pending message id",
                failures,
            )

            seed_active_main_turn(conn, workspace)
            gate_busy = me_anna_ctl_core.build_operator_message_delivery_autosweep_gate(conn, workspace)
            expect(not bool(gate_busy.get("shouldRun")), "autosweep should skip while a visible main turn is active", failures)
            expect(str(gate_busy.get("gateReason") or "") == "main_turn_active", "busy autosweep gate should report main_turn_active", failures)
            expect(bool(str(gate_busy.get("nextEligibleAt") or "")), "busy autosweep gate should set nextEligibleAt", failures)

            delivery_state = me_anna_ctl_core.refresh_operator_message_delivery_state(
                conn,
                workspace,
                last_sweep_at="2026-03-30T00:01:00Z",
                last_sweep_status="SKIP",
                last_gate_reason="main_turn_active",
                next_eligible_at="2026-03-30T00:06:00Z",
                persist=False,
            )
            runtime = me_anna_ctl_core.apply_operator_message_delivery_runtime_state(conn, workspace, {"selfModel": {}})
            expect(
                int((runtime.get("operatorMessageDeliveryState") or {}).get("pendingVisibleCount") or 0) == 2,
                "runtime delivery state should expose visible pending operator-message count",
                failures,
            )
            expect(
                bool(str(runtime.get("operatorMessageDeliverySummary") or "")),
                "runtime delivery summary should be populated",
                failures,
            )

            with with_stdin_text(json.dumps({"dryRun": True, "autoSweep": True, "maxItems": 2})):
                auto_result = me_anna_ctl_core.cmd_deliver_operator_messages(argparse.Namespace(workspace=str(workspace)))
            expect(str(auto_result.get("status") or "") == "SKIP", "autosweep delivery command should skip while main is active", failures)
            expect(str(auto_result.get("reason") or "") == "main_turn_active", "autosweep delivery command should surface the main_turn_active gate reason", failures)

            with with_stdin_text(json.dumps({"dryRun": True, "maxItems": 2})):
                manual_result = me_anna_ctl_core.cmd_deliver_operator_messages(argparse.Namespace(workspace=str(workspace)))
            expect(str(manual_result.get("status") or "") == "PASS", "manual delivery command should still work while autosweep would skip", failures)
            dry_run_statuses = {
                str(item.get("deliveryStatus") or "")
                for item in (manual_result.get("deliveries") if isinstance(manual_result.get("deliveries"), list) else [])
                if isinstance(item, dict)
            }
            expect("dry_run" in dry_run_statuses, "manual delivery command should reach the real dry-run notification path", failures)

            future_workspace = workspace / "future"
            future_workspace.mkdir(parents=True, exist_ok=True)
            future_conn = me_anna_ctl_core.connect_db(future_workspace)
            future_conn.row_factory = sqlite3.Row
            try:
                create_pending_message(
                    future_conn,
                    future_workspace,
                    session_key="agent:main:real-operator",
                    title="Future message",
                    message="not yet deliverable",
                    origin_class="operator",
                    visibility_class="operator_visible",
                    origin_ref="future-msg",
                    deliver_after="2099-01-01T00:00:00Z",
                )
                future_gate = me_anna_ctl_core.build_operator_message_delivery_autosweep_gate(future_conn, future_workspace)
                expect(not bool(future_gate.get("shouldRun")), "autosweep should skip when deliver_after is still in the future", failures)
                expect(str(future_gate.get("gateReason") or "") == "deliver_after_not_reached", "future deliver_after should gate autosweep with deliver_after_not_reached", failures)
            finally:
                future_conn.close()

            original_run_controller_deliver = body_v1_tick_once.run_controller_deliver_operator_messages
            body_v1_tick_once.run_controller_deliver_operator_messages = lambda _workspace, _payload, timeout_seconds: {
                "status": "PASS",
                "reason": "operator message delivery processed",
                "pendingVisibleCount": 0,
                "nextEligibleAt": "2026-03-30T00:15:00Z",
                "operatorMessageDeliveryState": {
                    "pendingVisibleCount": 0,
                    "deliveredCount": 1,
                    "summary": "Operator-message delivery processed sent=1, suppressed=0. Pending visible=0.",
                },
                "evidencePaths": [str(me_anna_ctl_core.OPERATOR_MESSAGE_DELIVERY_STATE_REL)],
            }
            try:
                plan_result = body_v1_tick_once.plan_operator_message_delivery_sweep(
                    workspace,
                    {
                        "plan_id": body_v1_tick_once.OPERATOR_MESSAGE_DELIVERY_SWEEP_PLAN_ID,
                        "kind": "operator_message_delivery_sweep",
                        "payload": {"dryRun": True, "maxItems": 2},
                    },
                )
            finally:
                body_v1_tick_once.run_controller_deliver_operator_messages = original_run_controller_deliver
            expect(str(plan_result.get("status") or "") == "PASS", "body delivery sweep plan should complete cleanly in dry-run mode", failures)
            plan_updates = plan_result.get("planUpdates") if isinstance(plan_result.get("planUpdates"), list) else []
            expect(
                any(str(item.get("plan_id") or item.get("planId") or "") == body_v1_tick_once.OPERATOR_MESSAGE_DELIVERY_SWEEP_PLAN_ID for item in plan_updates if isinstance(item, dict)),
                "body delivery sweep should reschedule its own future plan",
                failures,
            )
    finally:
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1

    print("PASS: operator_message_surfacing_closure_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
