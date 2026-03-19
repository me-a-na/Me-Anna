#!/usr/bin/env python3
"""Queue-only blink-to-wake regression selftest."""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile
from datetime import timedelta

import me_anna_ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def read_json(path: pathlib.Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def count_wakes(conn, *, reason: str = "", status: str = "", target_lane: str = "") -> int:
    clauses = ["1=1"]
    params: list[str] = []
    if reason:
        clauses.append("reason = ?")
        params.append(reason)
    if status:
        clauses.append("status = ?")
        params.append(status)
    if target_lane:
        clauses.append("target_lane = ?")
        params.append(target_lane)
    row = conn.execute(
        f"SELECT COUNT(*) AS c FROM cognition_wake_requests WHERE {' AND '.join(clauses)};",
        params,
    ).fetchone()
    return int(row["c"] or 0) if row else 0


def latest_active_wake(conn, reason: str) -> dict:
    row = conn.execute(
        """
        SELECT wake_id, target_lane, subject_key, reason, source_watcher_kind, requested_reasoning_effort,
               status, summary, detail_json, created_at, updated_at, resolved_at
        FROM cognition_wake_requests
        WHERE reason = ? AND status = 'active'
        ORDER BY updated_at DESC
        LIMIT 1;
        """,
        (reason,),
    ).fetchone()
    if not row:
        return {}
    return me_anna_ctl.normalize_wake_request(
        {
            "wakeId": str(row["wake_id"]),
            "targetLane": str(row["target_lane"]),
            "subjectKey": str(row["subject_key"]),
            "reason": str(row["reason"]),
            "sourceWatcherKind": str(row["source_watcher_kind"]),
            "requestedReasoningEffort": str(row["requested_reasoning_effort"]),
            "status": str(row["status"]),
            "summary": str(row["summary"]),
            "detail": me_anna_ctl.read_json_text_to_object(row["detail_json"], {}),
            "createdAt": str(row["created_at"]),
            "updatedAt": str(row["updated_at"]),
            "resolvedAt": str(row["resolved_at"]),
        }
    )


def base_runtime(now_iso: str) -> dict:
    runtime = me_anna_ctl.default_runtime_state({})
    runtime["mainLifecycle"] = {
        "kind": "me_anna_main_lifecycle_state_v1",
        "lane": "main",
        "available": True,
        "phase": "available",
        "latestEvent": {
            "eventType": "main_turn_started",
            "createdAt": now_iso,
            "turnId": "turn-001",
            "sessionKey": "agent:main:telegram:direct:test",
            "turnMode": "interactive_execute",
            "sourceRef": "turn-001",
        },
        "lastTurnStartedAt": now_iso,
        "lastTurnEndedAt": now_iso,
        "lastVerifiedTurnAt": now_iso,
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
            "createdAt": now_iso,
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
            "createdAt": now_iso,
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
        "latestPacketCreatedAt": now_iso,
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
        "lastUpdatedAt": now_iso,
    }
    runtime["selfModel"] = me_anna_ctl.ensure_runtime_defaults(runtime)["selfModel"]
    runtime["awarenessSummary"] = me_anna_ctl.ensure_runtime_defaults(runtime)["awarenessSummary"]
    return runtime


def refresh_runtime(workspace: pathlib.Path, conn, runtime: dict) -> dict:
    runtime = me_anna_ctl.refresh_posture_blink_runtime(workspace, runtime, persist=True)
    wake_state, _ = me_anna_ctl.reconcile_blink_wake_queue(conn, runtime)
    runtime["wakeState"] = wake_state
    return runtime


def main() -> int:
    failures: list[str] = []
    now_iso = me_anna_ctl.now_iso()
    now_dt = me_anna_ctl.parse_iso(now_iso) or me_anna_ctl.now_utc()
    root = pathlib.Path(tempfile.mkdtemp(prefix="blink-wake-"))
    try:

        continuity_workspace = root / "continuity"
        continuity_conn = me_anna_ctl.connect_db(continuity_workspace)
        try:
            continuity_runtime = base_runtime(now_iso)
            continuity_runtime["continuityState"]["consumptionState"]["awaitingHandoff"] = True
            continuity_runtime = refresh_runtime(continuity_workspace, continuity_conn, continuity_runtime)
            expect(count_wakes(continuity_conn, reason="continuity_attention", status="active", target_lane="backvoice") == 1, "continuity_blink should queue one active backvoice wake", failures)
            continuity_runtime = refresh_runtime(continuity_workspace, continuity_conn, continuity_runtime)
            expect(count_wakes(continuity_conn, reason="continuity_attention", status="active", target_lane="backvoice") == 1, "duplicate continuity state should not create a second active wake", failures)
            continuity_cleared = base_runtime(now_iso)
            continuity_cleared = refresh_runtime(continuity_workspace, continuity_conn, continuity_cleared)
            expect(count_wakes(continuity_conn, reason="continuity_attention", status="active", target_lane="backvoice") == 0, "fresh continuity without awaiting_handoff should resolve continuity_attention", failures)
        finally:
            continuity_conn.close()

        runtime_workspace = root / "runtime"
        runtime_conn = me_anna_ctl.connect_db(runtime_workspace)
        try:
            runtime_recovering = base_runtime(now_iso)
            runtime_recovering["subjectiveState"]["livedState"] = "reentry_confusion"
            runtime_recovering["subjectiveState"]["reentryState"] = {
                "status": "pending",
                "summary": "Re-entry assessment is pending for main.",
            }
            runtime_recovering["mainLifecycle"]["phase"] = "awaiting_handoff"
            runtime_recovering = refresh_runtime(runtime_workspace, runtime_conn, runtime_recovering)
            expect(count_wakes(runtime_conn, reason="runtime_recovering_attention", status="active", target_lane="backvoice") == 1, "runtime_blink in reentry_recovering should queue one active backvoice wake", failures)
        finally:
            runtime_conn.close()

        guardian_workspace = root / "guardian"
        guardian_conn = me_anna_ctl.connect_db(guardian_workspace)
        try:
            healthy_guardian = base_runtime(now_iso)
            healthy_guardian = refresh_runtime(guardian_workspace, guardian_conn, healthy_guardian)
            expect(count_wakes(guardian_conn, reason="guardian_attention", status="active", target_lane="backvoice") == 0, "healthy guardian state should not queue a wake", failures)

            degraded_guardian = base_runtime(now_iso)
            degraded_guardian["gatewayLifecycle"]["phase"] = "degraded"
            degraded_guardian["gatewayLifecycle"]["activeIncident"] = {"summary": "Gateway incident active."}
            degraded_guardian["gatewayLifecycle"]["latestEvent"] = {
                "eventType": "gateway_restart_requested",
                "createdAt": now_iso,
                "sourceRef": "gateway-002",
            }
            degraded_guardian = refresh_runtime(guardian_workspace, guardian_conn, degraded_guardian)
            expect(count_wakes(guardian_conn, reason="guardian_attention", status="active", target_lane="backvoice") == 1, "degraded guardian state should queue a wake", failures)
        finally:
            guardian_conn.close()

        consequence_workspace = root / "consequence"
        consequence_conn = me_anna_ctl.connect_db(consequence_workspace)
        try:
            consequence_runtime = base_runtime(now_iso)
            consequence_runtime["externalConsequenceState"]["activeItems"] = [
                {"effectClass": "operator_message_delivery", "sourceId": "msg-001", "status": "active"}
            ]
            consequence_runtime = refresh_runtime(consequence_workspace, consequence_conn, consequence_runtime)
            expect(count_wakes(consequence_conn, reason="external_consequence_attention", status="active", target_lane="backvoice") == 1, "consequence_blink with active pressure should queue a wake", failures)

            consequence_cleared = base_runtime(now_iso)
            consequence_cleared = refresh_runtime(consequence_workspace, consequence_conn, consequence_cleared)
            expect(count_wakes(consequence_conn, reason="external_consequence_attention", status="active", target_lane="backvoice") == 0, "quiet consequence state should resolve external_consequence_attention", failures)
        finally:
            consequence_conn.close()

        idle_workspace = root / "idle"
        idle_conn = me_anna_ctl.connect_db(idle_workspace)
        try:
            idle_runtime = base_runtime(now_iso)
            stale_iso = (now_dt - timedelta(minutes=45)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
            idle_runtime["mainLifecycle"]["latestEvent"]["createdAt"] = stale_iso
            idle_runtime["mainLifecycle"]["latestEvent"]["sessionKey"] = "agent:main:heartbeat-monitor"
            idle_runtime["mainLifecycle"]["latestEvent"]["turnMode"] = "maintenance"
            idle_runtime["mainLifecycle"]["latestEvent"]["turnId"] = ""
            idle_runtime["mainLifecycle"]["latestEvent"]["sourceRef"] = ""
            idle_runtime["mainLifecycle"]["lastTurnStartedAt"] = stale_iso
            idle_runtime["mainLifecycle"]["lastTurnEndedAt"] = stale_iso
            idle_runtime["mainLifecycle"]["lastVerifiedTurnAt"] = stale_iso
            idle_runtime = refresh_runtime(idle_workspace, idle_conn, idle_runtime)
            idle_wake = latest_active_wake(idle_conn, "idle_review_ready")
            expect(idle_wake.get("status") == "active", "idle_review_blink entering idle_wait should queue an active wake", failures)
            expect(idle_wake.get("sourceWatcherKind") == "queue_authority_watch", "idle_review_ready should use queue_authority_watch", failures)

            operator_runtime = base_runtime(now_iso)
            operator_runtime["mainLifecycle"]["latestEvent"]["turnId"] = "turn-operator"
            operator_runtime["mainLifecycle"]["latestEvent"]["sourceRef"] = "turn-operator"
            operator_runtime = refresh_runtime(idle_workspace, idle_conn, operator_runtime)
            expect(count_wakes(idle_conn, reason="idle_review_ready", status="active", target_lane="backvoice") == 0, "operator_blink should resolve stale idle-review wakes", failures)
        finally:
            idle_conn.close()

        persist_workspace = root / "persist"
        persist_conn = me_anna_ctl.connect_db(persist_workspace)
        try:
            persist_runtime = base_runtime(now_iso)
            persist_runtime["continuityState"]["consumptionState"]["awaitingHandoff"] = True
            persist_runtime = me_anna_ctl.refresh_posture_blink_runtime(persist_workspace, persist_runtime, persist=True)
            persist_runtime = me_anna_ctl.refresh_stage3_substrate_runtime(persist_conn, persist_workspace, persist_runtime, {}, [], {}, persist=True)
            wake_file = read_json(persist_workspace / me_anna_ctl.WAKE_STATE_REL)
            wake_state = me_anna_ctl.build_wake_state_runtime(persist_conn)
            expect(bool(wake_file), "wake-state.json should be written by stage3 substrate refresh", failures)
            expect(wake_file.get("activeCount") == wake_state.get("activeCount"), "wake-state.json should match DB-derived wake state", failures)
            lifecycle_payload = me_anna_ctl.lifecycle_surface_payload(persist_runtime)
            expect("wakeState" in lifecycle_payload and isinstance(lifecycle_payload.get("wakeState"), dict), "lifecycle surface should include wakeState", failures)
            expect("wakeSummary" in lifecycle_payload, "lifecycle surface should include wakeSummary", failures)
        finally:
            persist_conn.close()

        if failures:
            print(f"FAIL {len(failures)}")
            for failure in failures:
                print(f"- {failure}")
            return 1
        print("PASS blink_wake_selftest")
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
