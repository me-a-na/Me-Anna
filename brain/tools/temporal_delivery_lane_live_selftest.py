#!/usr/bin/env python3
"""Live selftest for the bounded Temporal delivery activity lane."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import pathlib
import sqlite3
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

import me_anna_ctl
import me_anna_outbound_actions
import me_anna_temporal_law
import me_anna_temporal_mirror
import me_anna_temporal_runtime


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def _iso_plus(base_iso: str, *, minutes: int = 0) -> str:
    base = me_anna_ctl.parse_iso(base_iso) or me_anna_ctl.parse_iso(me_anna_ctl.now_iso())
    shifted = (base + timedelta(minutes=minutes)).replace(microsecond=0)
    return shifted.isoformat().replace("+00:00", "Z")


async def _query_workflow_state(task_queue: str, workflow_id: str, run_id: str) -> dict:
    from temporalio.client import Client

    client = await Client.connect("127.0.0.1:9233", namespace="default", identity="temporal-delivery-lane-selftest")
    handle = client.get_workflow_handle(workflow_id, run_id=run_id)
    return await handle.query("state")


def _pending_operator_message_count(workspace: pathlib.Path) -> int:
    conn = sqlite3.connect(str(workspace / pathlib.Path("brain") / "_state" / "brain.db"))
    try:
        row = conn.execute("SELECT COUNT(*) FROM operator_messages WHERE status = 'pending';").fetchone()
        return int(row[0] if row else 0)
    finally:
        conn.close()


def main() -> int:
    failures: list[str] = []
    runtime_state = me_anna_temporal_runtime.review_temporal_runtime(
        pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace"),
        source_ref="temporal_delivery_lane_live_selftest_preflight",
        attempt_connect=True,
    )
    if not runtime_state.get("connected"):
        print("SKIP temporal_delivery_lane_live_selftest (Temporal server not reachable on 127.0.0.1:9233)")
        return 0

    workspace = pathlib.Path(tempfile.mkdtemp(prefix="temporal-delivery-lane-"))
    source_workspace = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
    shutil.copytree(source_workspace / "brain" / "tools", workspace / "brain" / "tools")
    shutil.copytree(source_workspace / "brain" / "config", workspace / "brain" / "config")
    task_queue = f"me-anna-outbound-delivery-{uuid.uuid4().hex[:8]}"
    me_anna_temporal_runtime.write_json_file(
        workspace / me_anna_temporal_runtime.TEMPORAL_RUNTIME_CONFIG_REL,
        {
            "enabled": True,
            "mirrorMode": True,
            "liveExecutionEnabled": True,
            "controllerReconcilePollSeconds": 5,
            "controllerReconcileActivityTimeoutSeconds": 240,
            "controllerDeliveryEnabled": True,
            "controllerDeliveryDryRun": True,
            "controllerDeliveryActivityTimeoutSeconds": 300,
            "endpoint": "127.0.0.1:9233",
            "namespace": "default",
            "taskQueue": task_queue,
            "workerIdentity": f"me-anna-temporal-delivery-worker-{uuid.uuid4().hex[:6]}",
        },
    )

    conn = me_anna_ctl.connect_db(workspace)
    conn.close()

    now_iso = me_anna_ctl.now_iso()
    action = {
        "actionId": f"oa-delivery-selftest-{uuid.uuid4().hex[:8]}",
        "actionKind": "timed_commitment",
        "sessionKey": "agent:main:test",
        "sourceDirectiveId": "",
        "sourceTurnId": f"delivery-selftest-{uuid.uuid4().hex[:8]}",
        "sourceCommitmentId": "",
        "channel": "telegram",
        "permissionState": "active",
        "reviewRequirementClass": "none",
        "priority": 900,
        "notBefore": _iso_plus(now_iso, minutes=-1),
        "dueBy": _iso_plus(now_iso, minutes=10),
        "desiredDispatchCount": 1,
        "completedDispatchCount": 0,
        "cooldownUntil": "",
        "state": "eligible",
        "blockedReason": "",
        "lastOperatorMessageId": "",
        "deliveryQueueId": "",
        "proofPath": "",
        "summary": "Temporal delivery lane selftest message",
        "dispatchSchedule": [
            {
                "slotId": f"slot-{uuid.uuid4().hex[:8]}",
                "index": 0,
                "notBefore": _iso_plus(now_iso, minutes=-1),
                "dueBy": _iso_plus(now_iso, minutes=10),
                "state": "eligible",
                "operatorMessageId": "",
                "deliveryQueueId": "",
                "proofPath": "",
                "messageText": "Temporal delivery lane selftest message",
                "attemptedAt": "",
                "sentAt": "",
                "blockedReason": "",
                "failureClass": "",
            }
        ],
        "createdAt": now_iso,
        "updatedAt": now_iso,
        "supersededByActionId": "",
        "cancelledReason": "",
        "sourceKind": "operator_prompt",
    }
    me_anna_outbound_actions.write_state(workspace, {"actions": [action]})
    me_anna_temporal_law.sync_outbound_action(
        workspace,
        action,
        source_ref="temporal_delivery_lane_live_selftest_seed",
    )

    worker_script = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_temporal_worker.py")
    proc = subprocess.Popen(
        [sys.executable, str(worker_script), "--workspace", str(workspace)],
        cwd=str(worker_script.parent),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        time.sleep(2.5)
        mirror_state = me_anna_temporal_mirror.sync_temporal_mirror(workspace, source_ref="temporal_delivery_lane_live_selftest", dry_run=False)
        entries = mirror_state.get("entries") if isinstance(mirror_state.get("entries"), list) else []
        entry = entries[0] if isinstance(entries, list) and entries else {}
        workflow_id = str(entry.get("temporalWorkflowId") or "").strip()
        run_id = str(entry.get("temporalRunId") or "").strip()
        expect(bool(workflow_id), "delivery lane selftest should create a workflow id", failures)
        expect(bool(run_id), "delivery lane selftest should create a run id", failures)
        time.sleep(12)
        state = asyncio.run(_query_workflow_state(task_queue, workflow_id, run_id))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except Exception:
            proc.kill()
            proc.wait(timeout=8)

    last_reconcile = state.get("lastReconcileResult") if isinstance(state.get("lastReconcileResult"), dict) else {}
    last_delivery = state.get("lastDeliveryResult") if isinstance(state.get("lastDeliveryResult"), dict) else {}
    queued_message_ids = last_reconcile.get("queuedMessageIds") if isinstance(last_reconcile.get("queuedMessageIds"), list) else []
    intent_operator_message_ids = last_reconcile.get("intentOperatorMessageIds") if isinstance(last_reconcile.get("intentOperatorMessageIds"), list) else []

    expect(state.get("controllerDeliveryEnabled") is True, "workflow state should show controllerDeliveryEnabled", failures)
    expect(bool(state.get("lastReconcileAt")), "workflow state should record lastReconcileAt", failures)
    expect(last_reconcile.get("status") == "PASS", "reconcile activity should pass", failures)
    expect(bool(queued_message_ids or intent_operator_message_ids), "reconcile should surface at least one operator message id through queued or queued-intent state", failures)
    expect(bool(state.get("lastDeliveryAt")), "workflow state should record lastDeliveryAt", failures)
    expect(last_delivery.get("status") == "PASS", "delivery activity should pass", failures)
    expect(int(last_delivery.get("deliveryCount") or 0) >= 1, "delivery activity should process at least one message", failures)
    expect("dry_run" in (last_delivery.get("deliveryStatuses") or {}), "delivery activity should stay in dry_run for the selftest", failures)
    expect(_pending_operator_message_count(workspace) >= 1, "dry-run delivery should leave the operator message pending in sqlite", failures)

    if failures:
        raise SystemExit("FAIL temporal_delivery_lane_live_selftest\n- " + "\n- ".join(failures))
    print("PASS temporal_delivery_lane_live_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
