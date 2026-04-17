#!/usr/bin/env python3
"""Controller/body sleep + metabolism regression selftest."""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import sqlite3
import tempfile
from datetime import timedelta

import body_v1_tick_once as body
import me_anna_ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def base_runtime(event_iso: str, *, session_key: str = "agent:main:telegram:direct:test") -> dict:
    runtime = me_anna_ctl.default_runtime_state({})
    runtime["mainLifecycle"] = {
        "kind": "me_anna_main_lifecycle_state_v1",
        "lane": "main",
        "available": True,
        "phase": "available",
        "latestEvent": {
            "eventType": "main_turn_started",
            "createdAt": event_iso,
            "turnId": "turn-001",
            "sessionKey": session_key,
            "turnMode": "interactive_execute",
            "sourceRef": "turn-001",
        },
        "lastTurnStartedAt": event_iso,
        "lastTurnEndedAt": event_iso,
        "lastVerifiedTurnAt": event_iso,
        "summary": "Main is available.",
        "activeIncident": {},
    }
    runtime["backvoiceLifecycle"] = {
        "kind": "me_anna_backvoice_lifecycle_state_v1",
        "lane": "backvoice",
        "available": True,
        "phase": "available",
        "latestEvent": {
            "eventType": "backvoice_provider_confirmed",
            "createdAt": event_iso,
            "sourceRef": "backvoice-001",
        },
        "summary": "Backvoice is available.",
        "activeIncident": {},
    }
    runtime["gatewayLifecycle"] = {
        "kind": "me_anna_gateway_lifecycle_state_v1",
        "available": True,
        "phase": "healthy",
        "latestEvent": {
            "eventType": "gateway_healthy",
            "createdAt": event_iso,
            "sourceRef": "gateway-001",
        },
        "summary": "Gateway is healthy.",
        "activeIncident": {},
    }
    runtime["subjectiveState"] = {
        "kind": "me_anna_subjective_state_v1",
        "available": True,
        "livedState": "full_consciousness",
        "causeClass": "healthy",
        "agencyLevel": "full_execute",
        "activeIncident": {},
        "reentryState": {
            "status": "resolved",
            "summary": "Re-entry resolved.",
        },
        "summary": "Subjective state is full_consciousness because healthy; agency is full_execute.",
    }
    runtime["continuityState"] = {
        "kind": "me_anna_continuity_state_v1",
        "available": True,
        "fresh": True,
        "requiredFirst": True,
        "latestPacketId": "packet-001",
        "latestPacketCreatedAt": event_iso,
        "consumptionState": {
            "awaitingHandoff": False,
            "handoffAcknowledged": True,
        },
        "summary": "Continuity is available and fresh.",
    }
    runtime["externalConsequenceState"] = {
        "kind": "me_anna_external_consequence_state_v1",
        "available": True,
        "activeItems": [],
        "summary": "External consequence state is quiet.",
        "lastUpdatedAt": event_iso,
    }
    runtime = me_anna_ctl.ensure_runtime_defaults(runtime)
    return runtime


def write_body_runtime_state(
    conn: sqlite3.Connection,
    now_iso: str,
    *,
    quiescence_mode: str = "quiescent",
    background_used: int = 0,
    background_limit: int = 14,
    api_pause: bool = False,
    early_attention: bool = False,
) -> dict:
    now_dt = me_anna_ctl.parse_iso(now_iso) or me_anna_ctl.now_utc()
    for sql in body.SQL_STATEMENTS:
        conn.execute(sql)

    constitution = dict(body.DEFAULT_CONSTITUTION_CONFIG)
    budgets = body.normalize_budget_state(body.default_budget_state(now_dt), now_dt, constitution)
    budgets["executionPools"]["background"]["used"] = max(0, int(background_used))
    budgets["executionPools"]["background"]["limit"] = max(1, int(background_limit))
    budgets["executionsThisHour"] = sum(
        max(0, int(((pool or {}) if isinstance(pool, dict) else {}).get("used", 0)))
        for pool in budgets["executionPools"].values()
    )

    quiescence = body.normalize_quiescence_state(body.default_quiescence_state())
    quiescence["mode"] = quiescence_mode
    quiescence["greenStreak"] = 3 if quiescence_mode == "quiescent" else 0
    quiescence["lastUpdatedAt"] = now_iso

    latency_budget = body.normalize_latency_budget_state(body.default_latency_budget_state())
    if early_attention:
        latency_budget["earlyAttentionCyclesRemaining"] = 1
        latency_budget["rollingP95Ms"] = float(latency_budget["targetMs"]) + 1000.0
        latency_budget["lastBreachAt"] = now_iso
    latency_budget["lastUpdatedAt"] = now_iso

    rate_limit = body.normalize_rate_limit_state(body.default_rate_limit_state())
    if api_pause:
        retry_at = (now_dt + timedelta(minutes=15)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        rate_limit["nextRetryAt"] = retry_at
        rate_limit["lastRateLimitAt"] = now_iso

    body.save_body_state(conn, "body/quiescence", quiescence, now_iso)
    body.save_body_state(conn, "body/budgets", budgets, now_iso)
    body.save_body_state(conn, "body/latency_budget", latency_budget, now_iso)
    body.save_body_state(conn, "body/rate_limit", rate_limit, now_iso)
    conn.commit()
    return {
        "quiescence": quiescence,
        "budgets": budgets,
        "latencyBudget": latency_budget,
        "rateLimit": rate_limit,
    }


def plan_row(cur: sqlite3.Cursor, plan_id: str) -> dict:
    cur.execute(f"{body.PLAN_SELECT} WHERE plan_id = ? LIMIT 1;", (plan_id,))
    return body.row_to_plan(cur.fetchone()) or {}


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    now_dt = me_anna_ctl.parse_iso(now_iso) or me_anna_ctl.now_utc()
    stale_iso = (now_dt - timedelta(minutes=180)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    recent_iso = (now_dt - timedelta(minutes=10)).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    root = pathlib.Path(tempfile.mkdtemp(prefix="sleep-metabolism-"))
    try:

        telegram_workspace = root / "telegram-first"
        telegram_conn = me_anna_ctl.connect_db(telegram_workspace)
        try:
            telegram_body = write_body_runtime_state(telegram_conn, now_iso, quiescence_mode="quiescent")
            runtime = base_runtime(stale_iso, session_key="agent:main:main")
            me_anna_ctl.append_lane_lifecycle_event(
                telegram_workspace,
                "main",
                {
                    "eventType": "main_turn_started",
                    "createdAt": recent_iso,
                    "turnId": "turn-telegram",
                    "sessionKey": "agent:main:telegram:direct:test",
                    "turnMode": "interactive_execute",
                    "sourceRef": "turn-telegram",
                },
            )
            write_json(
                telegram_workspace / me_anna_ctl.LAST_USER_ACTIVITY_REL,
                {
                    "kind": "headvoice_last_user_activity_v1",
                    "ts": stale_iso,
                    "sessionKey": "agent:main:main",
                    "updatedAt": stale_iso,
                },
            )
            runtime = me_anna_ctl.refresh_posture_blink_runtime(
                telegram_workspace,
                runtime,
                persist=True,
                body_runtime_context=telegram_body,
            )
            activity_state = runtime.get("operatorActivityState", {})
            expect(activity_state.get("primarySource") == "telegram", "Telegram should be the primary operator activity source", failures)
            expect(runtime.get("postureState", {}).get("currentPosture") == "awake_engaged", "recent Telegram activity should prevent sleep_hibernating", failures)
        finally:
            telegram_conn.close()

        sleep_workspace = root / "sleep"
        sleep_conn = me_anna_ctl.connect_db(sleep_workspace)
        try:
            quiet_body = write_body_runtime_state(sleep_conn, now_iso, quiescence_mode="quiescent")
            sleep_runtime = base_runtime(stale_iso, session_key="agent:main:telegram:direct:test")
            sleep_runtime = me_anna_ctl.refresh_posture_blink_runtime(
                sleep_workspace,
                sleep_runtime,
                persist=True,
                body_runtime_context=quiet_body,
            )
            expect(sleep_runtime.get("postureState", {}).get("currentPosture") == "sleep_hibernating", "quiet idle runtime should derive sleep_hibernating", failures)

            reciprocity_sleep = dict(sleep_runtime)
            reciprocity_sleep["wakeState"] = me_anna_ctl.normalize_wake_state(
                {
                    "available": True,
                    "activeCount": 1,
                    "backvoiceCount": 1,
                    "mainCount": 0,
                    "activeRequests": [
                        {
                            "wakeId": "legacy-001",
                            "targetLane": "backvoice",
                            "subjectKey": "operator_reciprocity",
                            "reason": "operator_reciprocity_attention",
                            "sourceWatcherKind": "operator_reciprocity_watch",
                            "requestedReasoningEffort": "high",
                            "status": "active",
                            "summary": "legacy wake",
                            "detail": {},
                            "createdAt": now_iso,
                            "updatedAt": now_iso,
                            "resolvedAt": "",
                        }
                    ],
                }
            )
            reciprocity_sleep = me_anna_ctl.refresh_posture_blink_runtime(
                sleep_workspace,
                reciprocity_sleep,
                persist=True,
                body_runtime_context=quiet_body,
            )
            expect(reciprocity_sleep.get("postureState", {}).get("currentPosture") == "sleep_hibernating", "legacy operator_reciprocity alone should not break sleep", failures)

            reentry_runtime = base_runtime(stale_iso, session_key="agent:main:telegram:direct:test")
            reentry_runtime["subjectiveState"]["livedState"] = "reentry_confusion"
            reentry_runtime["subjectiveState"]["reentryState"] = {
                "status": "pending",
                "summary": "Re-entry assessment is pending for main.",
            }
            reentry_runtime = me_anna_ctl.refresh_posture_blink_runtime(
                sleep_workspace,
                reentry_runtime,
                persist=True,
                body_runtime_context=quiet_body,
            )
            expect(reentry_runtime.get("postureState", {}).get("currentPosture") == "reentry_recovering", "reentry pressure should prevent sleep", failures)

            continuity_runtime = base_runtime(stale_iso, session_key="agent:main:telegram:direct:test")
            continuity_runtime["continuityState"]["consumptionState"]["awaitingHandoff"] = True
            continuity_runtime = me_anna_ctl.refresh_posture_blink_runtime(
                sleep_workspace,
                continuity_runtime,
                persist=True,
                body_runtime_context=quiet_body,
            )
            expect(continuity_runtime.get("postureState", {}).get("currentPosture") != "sleep_hibernating", "continuity handoff pressure should prevent sleep", failures)

            guardian_runtime = base_runtime(stale_iso, session_key="agent:main:telegram:direct:test")
            guardian_runtime["gatewayLifecycle"]["phase"] = "degraded"
            guardian_runtime["gatewayLifecycle"]["summary"] = "Gateway is degraded."
            guardian_runtime = me_anna_ctl.refresh_posture_blink_runtime(
                sleep_workspace,
                guardian_runtime,
                persist=True,
                body_runtime_context=quiet_body,
            )
            expect(guardian_runtime.get("postureState", {}).get("currentPosture") == "idle_wait", "guardian unhealthy state should block sleep without forcing reentry posture", failures)

            consequence_runtime = base_runtime(stale_iso, session_key="agent:main:telegram:direct:test")
            consequence_runtime["externalConsequenceState"]["activeItems"] = [
                {"effectClass": "delivery_state", "sourceId": "msg-001", "status": "active"}
            ]
            consequence_runtime = me_anna_ctl.refresh_posture_blink_runtime(
                sleep_workspace,
                consequence_runtime,
                persist=True,
                body_runtime_context=quiet_body,
            )
            expect(consequence_runtime.get("postureState", {}).get("currentPosture") == "idle_wait", "external consequence pressure should prevent sleep", failures)

            approval_only_runtime = base_runtime(stale_iso, session_key="agent:main:telegram:direct:test")
            approval_only_runtime["externalConsequenceState"]["activeItems"] = [
                {"effectClass": "approval_boundary", "sourceId": "approval-001", "status": "active"}
            ]
            approval_only_runtime["externalConsequenceState"]["summary"] = "Approval boundary is pending."
            approval_only_runtime = me_anna_ctl.refresh_posture_blink_runtime(
                sleep_workspace,
                approval_only_runtime,
                persist=True,
                body_runtime_context=quiet_body,
            )
            expect(
                approval_only_runtime.get("postureState", {}).get("currentPosture") == "sleep_hibernating",
                "approval_boundary alone should not block sleep_hibernating",
                failures,
            )

            backvoice_packet_view = me_anna_ctl.build_continuity_runtime_view(
                {
                    "packetId": "packet-backvoice-001",
                    "sessionKey": "agent:main:telegram:direct:test",
                    "sourceLane": "backvoice",
                    "createdAt": now_iso,
                    "freshness": {
                        "fresh": True,
                        "ageMinutes": 0,
                        "ttlMinutes": 240,
                        "expired": False,
                        "reason": "fresh continuity packet",
                        "evaluatedAt": now_iso,
                    },
                    "consumptionState": {
                        "requiredFirst": True,
                        "consumedBy": [],
                        "consumedAt": "",
                        "handoffAcknowledged": True,
                        "handoffAcknowledgedAt": now_iso,
                        "handoffFromPacketId": "packet-prev",
                        "handoffFromLane": "backvoice",
                        "handoffFromSourceRef": "me_anna_ctl.consume-wake-queue",
                    },
                },
                False,
                "fresh continuity packet",
                "agent:main:telegram:direct:test",
                "preferred_session",
            )
            expect(
                not bool(((backvoice_packet_view.get("continuityConsumptionState") or {}) if isinstance(backvoice_packet_view.get("continuityConsumptionState"), dict) else {}).get("awaitingHandoff")),
                "backvoice continuity packets should not stay in awaitingHandoff",
                failures,
            )
        finally:
            sleep_conn.close()

        metabolism_workspace = root / "metabolism"
        metabolism_conn = me_anna_ctl.connect_db(metabolism_workspace)
        try:
            quiet_runtime = base_runtime(stale_iso, session_key="agent:main:telegram:direct:test")
            normal_ctx = write_body_runtime_state(metabolism_conn, now_iso, quiescence_mode="quiescent", background_used=1, background_limit=14)
            normal_state = me_anna_ctl.derive_metabolism_state(
                metabolism_workspace,
                quiet_runtime,
                body_runtime_context=normal_ctx,
            )
            expect(normal_state.get("currentMode") == "normal", "quiet body state should derive normal metabolism", failures)

            conserving_ctx = write_body_runtime_state(metabolism_conn, now_iso, quiescence_mode="active", background_used=8, background_limit=14)
            conserving_runtime = dict(quiet_runtime)
            conserving_runtime["wakeState"] = me_anna_ctl.normalize_wake_state(
                {"available": True, "activeCount": 1, "backvoiceCount": 1, "mainCount": 0, "activeRequests": []}
            )
            conserving_state = me_anna_ctl.derive_metabolism_state(
                metabolism_workspace,
                conserving_runtime,
                body_runtime_context=conserving_ctx,
            )
            expect(conserving_state.get("currentMode") == "conserving", "moderate execution or wake pressure should derive conserving metabolism", failures)

            depleted_ctx = write_body_runtime_state(metabolism_conn, now_iso, quiescence_mode="active", background_used=13, background_limit=14, api_pause=True, early_attention=True)
            depleted_state = me_anna_ctl.derive_metabolism_state(
                metabolism_workspace,
                quiet_runtime,
                body_runtime_context=depleted_ctx,
            )
            expect(depleted_state.get("currentMode") == "depleted", "api pause or early attention should derive depleted metabolism", failures)
        finally:
            metabolism_conn.close()

        status_workspace = root / "status"
        status_conn = me_anna_ctl.connect_db(status_workspace)
        try:
            status_body = write_body_runtime_state(status_conn, now_iso, quiescence_mode="quiescent")
            status_runtime = base_runtime(stale_iso, session_key="agent:main:telegram:direct:test")
            status_runtime = me_anna_ctl.refresh_posture_blink_runtime(
                status_workspace,
                status_runtime,
                persist=True,
                body_runtime_context=status_body,
            )
            me_anna_ctl.save_runtime_state(status_conn, status_runtime)
            status_payload = me_anna_ctl.cmd_status_deep(argparse.Namespace(workspace=str(status_workspace)))
            recover_payload = me_anna_ctl.cmd_recover_deep(argparse.Namespace(workspace=str(status_workspace)))
            for name, payload in [("status", status_payload), ("recover", recover_payload)]:
                expect("operatorActivityState" in payload, f"{name} output missing operatorActivityState", failures)
                expect("metabolismState" in payload, f"{name} output missing metabolismState", failures)
                expect("operatorActivitySummary" in payload, f"{name} output missing operatorActivitySummary", failures)
                expect("currentMetabolismSummary" in payload, f"{name} output missing currentMetabolismSummary", failures)
                expect("postureState" in payload, f"{name} output missing postureState", failures)
                expect("blinkState" in payload, f"{name} output missing blinkState", failures)
                expect("wakeState" in payload, f"{name} output missing wakeState", failures)
        finally:
            status_conn.close()

        cadence_workspace = root / "cadence"
        cadence_db = cadence_workspace / "brain" / "_state" / "brain.db"
        cadence_db.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(str(cadence_db), timeout=10) as cadence_conn:
            cadence_conn.row_factory = sqlite3.Row
            cur = cadence_conn.cursor()
            for sql in body.SQL_STATEMENTS:
                cur.execute(sql)
            writes = body.ensure_default_plans(cur, now_iso)
            expect(writes >= 0, "default plan seed should succeed", failures)

            sleep_writes = body.reconcile_sleep_plan_cadence(
                cur,
                now_iso=now_iso,
                sleep_snapshot={"sleeping": True, "currentPosture": "sleep_hibernating"},
            )
            cadence_conn.commit()
            expect(sleep_writes >= 2, "sleep cadence reconcile should write scheduler changes", failures)
            heartbeat_plan = plan_row(cur, "heartbeat_check")
            runtime_watch_plan = plan_row(cur, "runtime_watch")
            continuity_plan = plan_row(cur, "continuity_watch")
            internal_plan = plan_row(cur, "internal_voice_tick")
            wake_plan = plan_row(cur, "wake_queue_consume")
            gate_snapshot_plan = plan_row(cur, "gate_snapshot")
            integrity_plan = plan_row(cur, "integrity_check")
            sleep_due_cutoff = (now_dt + timedelta(minutes=239))
            sentinel_due_cutoff = (now_dt + timedelta(minutes=61))
            sentinel_due_cutoff_30m = (now_dt + timedelta(minutes=31))
            expect(heartbeat_plan.get("recurrence") == "hourly", "sleep should keep heartbeat_check on cheap sentinel cadence", failures)
            expect((me_anna_ctl.parse_iso(heartbeat_plan.get("due_at")) or now_dt) <= sentinel_due_cutoff, "sleep should keep heartbeat_check within the cheap sentinel window", failures)
            expect(runtime_watch_plan.get("recurrence") == "every_30m", "sleep should keep runtime_watch on cheap sentinel cadence", failures)
            expect((me_anna_ctl.parse_iso(runtime_watch_plan.get("due_at")) or now_dt) <= sentinel_due_cutoff_30m, "sleep should keep runtime_watch within the cheap sentinel window", failures)
            expect(continuity_plan.get("recurrence") == "hourly", "sleep should keep continuity_watch on cheap sentinel cadence", failures)
            expect((me_anna_ctl.parse_iso(continuity_plan.get("due_at")) or now_dt) <= sentinel_due_cutoff, "sleep should keep continuity_watch within the cheap sentinel window", failures)
            expect(bool((internal_plan.get("payload") or {}).get(body.SLEEP_DEFER_PAYLOAD_FLAG)), "sleep should suppress internal_voice_tick", failures)
            expect(not bool((wake_plan.get("payload") or {}).get(body.SLEEP_DEFER_PAYLOAD_FLAG)), "sleep should keep wake_queue_consume available as a cheap sentinel", failures)
            expect((me_anna_ctl.parse_iso(internal_plan.get("due_at")) or now_dt) >= sleep_due_cutoff, "sleep should push internal_voice_tick out", failures)
            expect(wake_plan.get("recurrence") == "every_30m", "sleep should keep wake_queue_consume on its default cheap cadence", failures)
            expect((me_anna_ctl.parse_iso(wake_plan.get("due_at")) or now_dt) <= sentinel_due_cutoff_30m, "sleep should keep wake_queue_consume within the cheap sentinel window", failures)
            expect(gate_snapshot_plan.get("recurrence") == "every_4h", "sleep should still stretch heavier gate_snapshot work deeply", failures)
            expect((me_anna_ctl.parse_iso(gate_snapshot_plan.get("due_at")) or now_dt) >= sleep_due_cutoff, "sleep should push gate_snapshot into the deep cadence window", failures)
            expect(integrity_plan.get("recurrence") == "daily", "sleep should not change integrity_check cadence", failures)
            picked_while_sleeping = body.pick_plan(cur, now_iso, "")
            expect(not picked_while_sleeping or picked_while_sleeping.get("plan_id") != "internal_voice_tick", "sleep should keep internal voice out of immediate due selection", failures)

            awake_writes = body.reconcile_sleep_plan_cadence(
                cur,
                now_iso=now_iso,
                sleep_snapshot={"sleeping": False, "currentPosture": "awake_engaged"},
            )
            cadence_conn.commit()
            expect(awake_writes >= 2, "waking should restore scheduler cadence", failures)
            heartbeat_plan = plan_row(cur, "heartbeat_check")
            runtime_watch_plan = plan_row(cur, "runtime_watch")
            internal_plan = plan_row(cur, "internal_voice_tick")
            wake_plan = plan_row(cur, "wake_queue_consume")
            gate_snapshot_plan = plan_row(cur, "gate_snapshot")
            expect(heartbeat_plan.get("recurrence") == "hourly", "waking should restore heartbeat_check cadence", failures)
            expect(runtime_watch_plan.get("recurrence") == "every_30m", "waking should preserve runtime_watch cheap sentinel cadence", failures)
            expect(not bool((internal_plan.get("payload") or {}).get(body.SLEEP_DEFER_PAYLOAD_FLAG)), "waking should clear internal_voice_tick sleep suppression", failures)
            expect(not bool((wake_plan.get("payload") or {}).get(body.SLEEP_DEFER_PAYLOAD_FLAG)), "waking should keep wake_queue_consume unsuppressed", failures)
            expect(gate_snapshot_plan.get("recurrence") == "hourly", "waking should restore gate_snapshot cadence", failures)
            expect((me_anna_ctl.parse_iso(internal_plan.get("due_at")) or now_dt) <= now_dt, "waking should make internal_voice_tick due immediately", failures)

        latency_state = body.normalize_latency_budget_state(body.default_latency_budget_state())
        latency_state["recentWakeToPersistMs"] = [74000, 128000]
        latency_state["rollingP95Ms"] = 74000.0
        latency_state["breachStreak"] = 6
        latency_state["earlyAttentionCyclesRemaining"] = 4
        cooled_state, cooled_snapshot = body.apply_latency_budget_state(latency_state, observed_ms=0, now_iso=now_iso)
        expect(int(cooled_state.get("earlyAttentionCyclesRemaining") or 0) == 3, "idle latency samples should decay earlyAttentionCyclesRemaining", failures)
        expect(not bool(cooled_snapshot.get("breach")), "idle latency cooldown should not register a fresh breach", failures)

    finally:
        shutil.rmtree(root, ignore_errors=True)

    if failures:
        print(f"FAIL {len(failures)}")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS sleep_metabolism_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
