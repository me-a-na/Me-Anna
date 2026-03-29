#!/usr/bin/env python3
"""Temporal worker skeleton for ME-ANNA."""

from __future__ import annotations

import argparse
import asyncio
import importlib
import subprocess
import pathlib
from typing import Any

import me_anna_temporal_runtime as temporal_runtime

TEMPORAL_WORKER_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "temporal-worker-state.json"
TEMPORAL_WORKER_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "temporal-worker-events.jsonl"


def _read_json(path: pathlib.Path, default: Any) -> Any:
    return temporal_runtime.read_json(path, default)


def _write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    temporal_runtime.write_json_file(path, payload)


def _append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    temporal_runtime.append_jsonl(path, payload)


def workflow_classes() -> list[type]:
    if not temporal_runtime.temporal_sdk_available():
        return []
    module = importlib.import_module("me_anna_temporal_workflows")
    workflow_cls = getattr(module, "OutboundCheckInWorkflow", None)
    return [workflow_cls] if isinstance(workflow_cls, type) else []


def activity_callables() -> list[Any]:
    if not temporal_runtime.temporal_sdk_available():
        return []
    module = importlib.import_module("me_anna_temporal_activities")
    activities: list[Any] = []
    for name in ("controller_temporal_reconcile", "controller_delivery_run"):
        activity_fn = getattr(module, name, None)
        if callable(activity_fn):
            activities.append(activity_fn)
    return activities


def workflow_type_names() -> list[str]:
    workflow_names = [cls.__name__ for cls in workflow_classes()]
    if workflow_names:
        return workflow_names
    config = temporal_runtime.default_temporal_runtime_config()
    return sorted({temporal_runtime.coerce_text(name) for name in config.get("workflowTypes", {}).values() if temporal_runtime.coerce_text(name)})


def default_temporal_worker_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_temporal_worker_state_v1",
        "running": False,
        "pid": 0,
        "endpoint": temporal_runtime.TEMPORAL_DEFAULT_ENDPOINT,
        "namespace": temporal_runtime.TEMPORAL_DEFAULT_NAMESPACE,
        "taskQueue": temporal_runtime.TEMPORAL_DEFAULT_TASK_QUEUE,
        "workerIdentity": temporal_runtime.TEMPORAL_DEFAULT_WORKER_IDENTITY,
        "workflowTypes": workflow_type_names(),
        "startedAt": "",
        "stoppedAt": "",
        "lastError": "",
        "summary": "Temporal worker is inactive.",
        "statePath": str(TEMPORAL_WORKER_STATE_REL),
        "eventsPath": str(TEMPORAL_WORKER_EVENTS_REL),
    }


def normalize_temporal_worker_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    out = {**default_temporal_worker_state(), **payload}
    out["running"] = bool(out.get("running"))
    try:
        out["pid"] = max(0, int(out.get("pid") or 0))
    except Exception:
        out["pid"] = 0
    out["endpoint"] = temporal_runtime.coerce_text(out.get("endpoint")) or temporal_runtime.TEMPORAL_DEFAULT_ENDPOINT
    out["namespace"] = temporal_runtime.coerce_text(out.get("namespace")) or temporal_runtime.TEMPORAL_DEFAULT_NAMESPACE
    out["taskQueue"] = temporal_runtime.coerce_text(out.get("taskQueue")) or temporal_runtime.TEMPORAL_DEFAULT_TASK_QUEUE
    out["workerIdentity"] = temporal_runtime.coerce_text(out.get("workerIdentity")) or temporal_runtime.TEMPORAL_DEFAULT_WORKER_IDENTITY
    out["workflowTypes"] = [temporal_runtime.coerce_text(item) for item in (out.get("workflowTypes") if isinstance(out.get("workflowTypes"), list) else []) if temporal_runtime.coerce_text(item)]
    if not out["workflowTypes"]:
        out["workflowTypes"] = workflow_type_names()
    out["startedAt"] = temporal_runtime.coerce_text(out.get("startedAt"))
    out["stoppedAt"] = temporal_runtime.coerce_text(out.get("stoppedAt"))
    out["lastError"] = temporal_runtime.normalize_preview(out.get("lastError"), 220)
    out["summary"] = temporal_runtime.normalize_preview(out.get("summary"), 220) or default_temporal_worker_state()["summary"]
    out["statePath"] = str(TEMPORAL_WORKER_STATE_REL)
    out["eventsPath"] = str(TEMPORAL_WORKER_EVENTS_REL)
    return out


def load_temporal_worker_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_temporal_worker_state(_read_json(workspace / TEMPORAL_WORKER_STATE_REL, {}))


def process_exists(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        proc = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except Exception:
        return False
    stdout = temporal_runtime.coerce_text(proc.stdout)
    if not stdout:
        return False
    return f'"{pid}"' in stdout or f",{pid}," in stdout


def write_temporal_worker_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    state = normalize_temporal_worker_state(payload)
    _write_json(workspace / TEMPORAL_WORKER_STATE_REL, state)
    return state


def append_temporal_worker_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventType": temporal_runtime.coerce_text((payload or {}).get("eventType")) or "temporal_worker_event",
        "createdAt": temporal_runtime.coerce_text((payload or {}).get("createdAt")) or temporal_runtime.now_iso(),
        "pid": max(0, int((payload or {}).get("pid") or 0)),
        "summary": temporal_runtime.normalize_preview((payload or {}).get("summary"), 220),
        "taskQueue": temporal_runtime.coerce_text((payload or {}).get("taskQueue")),
        "sourceRef": temporal_runtime.coerce_text((payload or {}).get("sourceRef")),
    }
    _append_jsonl(workspace / TEMPORAL_WORKER_EVENTS_REL, event)
    return event


def review_temporal_worker(workspace: pathlib.Path) -> dict[str, Any]:
    config = temporal_runtime.load_temporal_runtime_config(workspace)
    state = load_temporal_worker_state(workspace)
    sdk_available = temporal_runtime.temporal_sdk_available()
    configured = temporal_runtime.runtime_config_is_effectively_configured(config)
    workflow_types = workflow_type_names()
    activity_types = ["controller_temporal_reconcile", "controller_delivery_run"] if activity_callables() else []
    ready = sdk_available and configured and bool(workflow_types)
    running = bool(state.get("running")) and process_exists(int(state.get("pid") or 0))
    if not sdk_available:
        summary = "Temporal worker review: the Temporal Python SDK is not installed."
    elif not configured:
        summary = "Temporal worker review: workflow skeleton is present, but the Temporal runtime config is not enabled yet."
    elif running:
        summary = f"Temporal worker review: worker process is running for task queue {temporal_runtime.coerce_text(config.get('taskQueue'))}."
    else:
        summary = f"Temporal worker review: worker skeleton is ready for task queue {temporal_runtime.coerce_text(config.get('taskQueue'))}."
    return {
        "available": True,
        "sdkAvailable": sdk_available,
        "configured": configured,
        "ready": ready,
        "running": running,
        "pid": int(state.get("pid") or 0),
        "endpoint": temporal_runtime.coerce_text(config.get("endpoint")),
        "namespace": temporal_runtime.coerce_text(config.get("namespace")),
        "taskQueue": temporal_runtime.coerce_text(config.get("taskQueue")),
        "workerIdentity": temporal_runtime.coerce_text(config.get("workerIdentity")),
        "workflowTypes": workflow_types,
        "activityTypes": activity_types,
        "workerStatePath": str(TEMPORAL_WORKER_STATE_REL),
        "workerEventsPath": str(TEMPORAL_WORKER_EVENTS_REL),
        "summary": temporal_runtime.normalize_preview(summary, 220),
    }


async def run_temporal_worker_async(workspace: pathlib.Path) -> None:
    from temporalio.worker import Worker

    config = temporal_runtime.load_temporal_runtime_config(workspace)
    if not temporal_runtime.runtime_config_is_effectively_configured(config):
        raise RuntimeError("Temporal runtime config is not enabled and complete.")
    workflows = workflow_classes()
    activities = activity_callables()
    if not workflows:
        raise RuntimeError("Temporal workflow skeletons are unavailable because the Temporal Python SDK is not installed.")
    client = await temporal_runtime.connect_temporal_client_async(config)
    worker = Worker(
        client,
        task_queue=temporal_runtime.coerce_text(config.get("taskQueue")),
        workflows=workflows,
        activities=activities,
        identity=temporal_runtime.coerce_text(config.get("workerIdentity")) or None,
    )
    await worker.run()


def main() -> int:
    parser = argparse.ArgumentParser(description="ME-ANNA Temporal worker")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--review", action="store_true")
    args = parser.parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    if args.review:
        review = review_temporal_worker(workspace)
        print(review)
        return 0
    asyncio.run(run_temporal_worker_async(workspace))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
