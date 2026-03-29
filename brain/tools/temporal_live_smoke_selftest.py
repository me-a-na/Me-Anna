#!/usr/bin/env python3
"""Real Temporal worker/workflow smoke test for the ME-ANNA scaffold."""

from __future__ import annotations

import asyncio
import pathlib
import subprocess
import sys
import tempfile
import time
import uuid

import me_anna_temporal_runtime


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


async def _run_workflow(endpoint: str, namespace: str, task_queue: str) -> dict:
    from temporalio.client import Client
    from me_anna_temporal_workflows import OutboundCheckInInput, OutboundCheckInWorkflow

    client = await Client.connect(endpoint, namespace=namespace, identity="me-anna-temporal-smoke-client")
    workflow_id = f"me-anna-temporal-smoke-{uuid.uuid4().hex[:12]}"
    handle = await client.start_workflow(
        OutboundCheckInWorkflow.run,
        OutboundCheckInInput(
            temporal_intent_id=f"ti-smoke-{uuid.uuid4().hex[:8]}",
            channel="telegram",
            window_start="2026-03-28T00:00:00Z",
            window_end="2026-03-28T00:10:00Z",
            requested_dispatch_count=2,
            proof_required=True,
            proposal_only=False,
            authorization_snapshot={"authority": "controller_truth"},
        ),
        id=workflow_id,
        task_queue=task_queue,
    )
    state = await handle.query("state")
    await handle.signal("close", "temporal_live_smoke_selftest_complete")
    result = await handle.result()
    return {
        "queriedState": state if isinstance(state, dict) else {},
        "resultState": result if isinstance(result, dict) else {},
    }


def main() -> int:
    failures: list[str] = []
    if not me_anna_temporal_runtime.temporal_sdk_available():
        print("SKIP temporal_live_smoke_selftest (Temporal Python SDK not installed)")
        return 0

    runtime_state = me_anna_temporal_runtime.review_temporal_runtime(
        pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace"),
        source_ref="temporal_live_smoke_selftest_preflight",
        attempt_connect=True,
    )
    if not runtime_state.get("connected"):
        print(f"SKIP temporal_live_smoke_selftest (Temporal server not reachable on {me_anna_temporal_runtime.coerce_text(runtime_state.get('endpoint')) or 'configured endpoint'})")
        return 0

    workspace = pathlib.Path(tempfile.mkdtemp(prefix="temporal-live-smoke-"))
    task_queue = f"me-anna-outbound-smoke-{uuid.uuid4().hex[:8]}"
    live_runtime_template = me_anna_temporal_runtime.load_temporal_runtime_config(pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace"))
    endpoint = str(live_runtime_template.get("endpoint") or runtime_state.get("endpoint") or "127.0.0.1:9233")
    namespace = str(live_runtime_template.get("namespace") or runtime_state.get("namespace") or "default")
    me_anna_temporal_runtime.write_json_file(
        workspace / me_anna_temporal_runtime.TEMPORAL_RUNTIME_CONFIG_REL,
        {
            "enabled": True,
            "mirrorMode": True,
            "liveExecutionEnabled": False,
            "endpoint": endpoint,
            "namespace": namespace,
            "taskQueue": task_queue,
            "workerIdentity": f"me-anna-temporal-smoke-worker-{uuid.uuid4().hex[:6]}",
        },
    )

    worker_script = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_temporal_worker.py")
    worker_log = workspace / "worker.log"
    with worker_log.open("w", encoding="utf-8") as handle:
        proc = subprocess.Popen(
            [sys.executable, str(worker_script), "--workspace", str(workspace)],
            stdout=handle,
            stderr=subprocess.STDOUT,
            cwd=str(worker_script.parent),
        )
        try:
            time.sleep(2.5)
            result = asyncio.run(_run_workflow(endpoint, namespace, task_queue))
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=8)

    queried_state = result.get("queriedState") if isinstance(result, dict) and isinstance(result.get("queriedState"), dict) else {}
    final_state = result.get("resultState") if isinstance(result, dict) and isinstance(result.get("resultState"), dict) else {}
    expect(isinstance(result, dict), "workflow result should be a dict", failures)
    expect(queried_state.get("status") == "mirror_active", "workflow query should report mirror_active before close", failures)
    expect(final_state.get("status") == "mirror_closed", "workflow result should report mirror_closed after close", failures)
    expect(final_state.get("workflowType") == "OutboundCheckInWorkflow", "workflow should return its canonical workflow type", failures)
    expect(final_state.get("requestedDispatchCount") == 2, "workflow should preserve requested dispatch count", failures)
    expect(final_state.get("proofRequired") is True, "workflow should preserve proofRequired", failures)

    if failures:
        raise SystemExit("FAIL temporal_live_smoke_selftest\n- " + "\n- ".join(failures))
    print("PASS temporal_live_smoke_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
