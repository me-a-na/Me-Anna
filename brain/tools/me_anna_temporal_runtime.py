#!/usr/bin/env python3
"""Temporal runtime config and connectivity review for ME-ANNA."""

from __future__ import annotations

import asyncio
import importlib.util
import pathlib
from typing import Any

import me_anna_temporal_law as temporal_law


TEMPORAL_RUNTIME_CONFIG_REL = pathlib.Path("brain") / "config" / "me_anna_temporal_runtime.json"
TEMPORAL_RUNTIME_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "temporal-runtime-state.json"
TEMPORAL_RUNTIME_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "temporal-runtime-events.jsonl"

TEMPORAL_DEFAULT_ENDPOINT = "127.0.0.1:7233"
TEMPORAL_DEFAULT_NAMESPACE = "default"
TEMPORAL_DEFAULT_TASK_QUEUE = "me-anna-outbound"
TEMPORAL_DEFAULT_WORKER_IDENTITY = "me-anna-temporal-worker"
TEMPORAL_DEFAULT_UI_URL = "http://127.0.0.1:8233"
TEMPORAL_DEFAULT_CONNECT_TIMEOUT_SECONDS = 3


def now_iso() -> str:
    return temporal_law.now_iso()


def coerce_text(value: Any) -> str:
    return temporal_law.coerce_text(value)


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    return temporal_law.normalize_preview(value, max_chars)


def read_json(path: pathlib.Path, default: Any) -> Any:
    return temporal_law.read_json(path, default)


def write_json_file(path: pathlib.Path, payload: Any) -> None:
    temporal_law.write_json_file(path, payload)


def append_jsonl(path: pathlib.Path, payload: Any) -> None:
    temporal_law.append_jsonl(path, payload)


def temporal_sdk_available() -> bool:
    return importlib.util.find_spec("temporalio") is not None


def default_temporal_runtime_config() -> dict[str, Any]:
    return {
        "kind": "me_anna_temporal_runtime_config_v1",
        "available": True,
        "enabled": False,
        "mirrorMode": True,
        "liveExecutionEnabled": False,
        "controllerReconcilePollSeconds": 60,
        "controllerReconcileActivityTimeoutSeconds": 240,
        "controllerDeliveryEnabled": False,
        "controllerDeliveryDryRun": False,
        "controllerDeliveryActivityTimeoutSeconds": 300,
        "endpoint": TEMPORAL_DEFAULT_ENDPOINT,
        "namespace": TEMPORAL_DEFAULT_NAMESPACE,
        "taskQueue": TEMPORAL_DEFAULT_TASK_QUEUE,
        "workerIdentity": TEMPORAL_DEFAULT_WORKER_IDENTITY,
        "workflowTypes": {
            "operator_contact": "OutboundCheckInWorkflow",
        },
        "connectTimeoutSeconds": TEMPORAL_DEFAULT_CONNECT_TIMEOUT_SECONDS,
        "tlsEnabled": False,
        "uiUrl": TEMPORAL_DEFAULT_UI_URL,
        "controllerOwnsTruth": True,
        "summary": "Temporal runtime scaffold is present but disabled until a self-hosted Temporal server is provisioned.",
        "configPath": str(TEMPORAL_RUNTIME_CONFIG_REL),
    }


def normalize_temporal_runtime_config(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    out = {**default_temporal_runtime_config(), **payload}
    out["available"] = bool(out.get("available"))
    out["enabled"] = bool(out.get("enabled"))
    out["mirrorMode"] = bool(out.get("mirrorMode"))
    out["liveExecutionEnabled"] = bool(out.get("liveExecutionEnabled"))
    try:
        out["controllerReconcilePollSeconds"] = max(5, int(out.get("controllerReconcilePollSeconds") or 60))
    except Exception:
        out["controllerReconcilePollSeconds"] = 60
    try:
        out["controllerReconcileActivityTimeoutSeconds"] = max(30, int(out.get("controllerReconcileActivityTimeoutSeconds") or 240))
    except Exception:
        out["controllerReconcileActivityTimeoutSeconds"] = 240
    out["controllerDeliveryEnabled"] = bool(out.get("controllerDeliveryEnabled"))
    out["controllerDeliveryDryRun"] = bool(out.get("controllerDeliveryDryRun"))
    try:
        out["controllerDeliveryActivityTimeoutSeconds"] = max(30, int(out.get("controllerDeliveryActivityTimeoutSeconds") or 300))
    except Exception:
        out["controllerDeliveryActivityTimeoutSeconds"] = 300
    out["endpoint"] = coerce_text(out.get("endpoint")) or TEMPORAL_DEFAULT_ENDPOINT
    out["namespace"] = coerce_text(out.get("namespace")) or TEMPORAL_DEFAULT_NAMESPACE
    out["taskQueue"] = coerce_text(out.get("taskQueue")) or TEMPORAL_DEFAULT_TASK_QUEUE
    out["workerIdentity"] = coerce_text(out.get("workerIdentity")) or TEMPORAL_DEFAULT_WORKER_IDENTITY
    workflow_types = out.get("workflowTypes") if isinstance(out.get("workflowTypes"), dict) else {}
    out["workflowTypes"] = {
        coerce_text(key): coerce_text(val)
        for key, val in workflow_types.items()
        if coerce_text(key) and coerce_text(val)
    }
    if not out["workflowTypes"]:
        out["workflowTypes"] = {"operator_contact": "OutboundCheckInWorkflow"}
    try:
        out["connectTimeoutSeconds"] = max(1, int(out.get("connectTimeoutSeconds") or TEMPORAL_DEFAULT_CONNECT_TIMEOUT_SECONDS))
    except Exception:
        out["connectTimeoutSeconds"] = TEMPORAL_DEFAULT_CONNECT_TIMEOUT_SECONDS
    out["tlsEnabled"] = bool(out.get("tlsEnabled"))
    out["uiUrl"] = coerce_text(out.get("uiUrl")) or TEMPORAL_DEFAULT_UI_URL
    out["controllerOwnsTruth"] = bool(out.get("controllerOwnsTruth"))
    out["summary"] = normalize_preview(out.get("summary"), 220) or default_temporal_runtime_config()["summary"]
    out["configPath"] = str(TEMPORAL_RUNTIME_CONFIG_REL)
    return out


def load_temporal_runtime_config(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_temporal_runtime_config(read_json(workspace / TEMPORAL_RUNTIME_CONFIG_REL, {}))


def runtime_config_is_effectively_configured(config: dict[str, Any]) -> bool:
    item = normalize_temporal_runtime_config(config)
    if not item.get("enabled"):
        return False
    return bool(coerce_text(item.get("endpoint")) and coerce_text(item.get("namespace")) and coerce_text(item.get("taskQueue")))


def default_temporal_runtime_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_temporal_runtime_state_v1",
        "available": True,
        "sdkAvailable": temporal_sdk_available(),
        "configured": False,
        "connected": False,
        "endpoint": TEMPORAL_DEFAULT_ENDPOINT,
        "namespace": TEMPORAL_DEFAULT_NAMESPACE,
        "taskQueue": TEMPORAL_DEFAULT_TASK_QUEUE,
        "workerIdentity": TEMPORAL_DEFAULT_WORKER_IDENTITY,
        "workflowTypes": ["OutboundCheckInWorkflow"],
        "connectAttemptedAt": "",
        "connectedAt": "",
        "lastError": "",
        "summary": "Temporal runtime has not been reviewed yet.",
        "configPath": str(TEMPORAL_RUNTIME_CONFIG_REL),
        "statePath": str(TEMPORAL_RUNTIME_STATE_REL),
        "eventsPath": str(TEMPORAL_RUNTIME_EVENTS_REL),
    }


def normalize_temporal_runtime_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    out = {**default_temporal_runtime_state(), **payload}
    out["available"] = bool(out.get("available"))
    out["sdkAvailable"] = bool(out.get("sdkAvailable"))
    out["configured"] = bool(out.get("configured"))
    out["connected"] = bool(out.get("connected"))
    out["endpoint"] = coerce_text(out.get("endpoint")) or TEMPORAL_DEFAULT_ENDPOINT
    out["namespace"] = coerce_text(out.get("namespace")) or TEMPORAL_DEFAULT_NAMESPACE
    out["taskQueue"] = coerce_text(out.get("taskQueue")) or TEMPORAL_DEFAULT_TASK_QUEUE
    out["workerIdentity"] = coerce_text(out.get("workerIdentity")) or TEMPORAL_DEFAULT_WORKER_IDENTITY
    out["workflowTypes"] = [coerce_text(item) for item in (out.get("workflowTypes") if isinstance(out.get("workflowTypes"), list) else []) if coerce_text(item)]
    if not out["workflowTypes"]:
        out["workflowTypes"] = ["OutboundCheckInWorkflow"]
    out["connectAttemptedAt"] = coerce_text(out.get("connectAttemptedAt"))
    out["connectedAt"] = coerce_text(out.get("connectedAt"))
    out["lastError"] = normalize_preview(out.get("lastError"), 220)
    out["summary"] = normalize_preview(out.get("summary"), 220) or default_temporal_runtime_state()["summary"]
    out["configPath"] = str(TEMPORAL_RUNTIME_CONFIG_REL)
    out["statePath"] = str(TEMPORAL_RUNTIME_STATE_REL)
    out["eventsPath"] = str(TEMPORAL_RUNTIME_EVENTS_REL)
    return out


def load_temporal_runtime_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_temporal_runtime_state(read_json(workspace / TEMPORAL_RUNTIME_STATE_REL, {}))


def write_temporal_runtime_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    state = normalize_temporal_runtime_state(payload)
    write_json_file(workspace / TEMPORAL_RUNTIME_STATE_REL, state)
    return state


def append_temporal_runtime_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventType": coerce_text(payload.get("eventType")) or "temporal_runtime_event",
        "createdAt": coerce_text(payload.get("createdAt")) or now_iso(),
        "endpoint": coerce_text(payload.get("endpoint")),
        "namespace": coerce_text(payload.get("namespace")),
        "taskQueue": coerce_text(payload.get("taskQueue")),
        "connected": bool(payload.get("connected")),
        "summary": normalize_preview(payload.get("summary"), 220),
        "sourceRef": coerce_text(payload.get("sourceRef")),
    }
    append_jsonl(workspace / TEMPORAL_RUNTIME_EVENTS_REL, event)
    return event


async def connect_temporal_client_async(config: dict[str, Any]):
    from temporalio.client import Client

    item = normalize_temporal_runtime_config(config)
    connect_kwargs: dict[str, Any] = {
        "namespace": coerce_text(item.get("namespace")) or TEMPORAL_DEFAULT_NAMESPACE,
        "identity": coerce_text(item.get("workerIdentity")) or TEMPORAL_DEFAULT_WORKER_IDENTITY,
    }
    if item.get("tlsEnabled"):
        connect_kwargs["tls"] = True
    timeout_seconds = max(1, int(item.get("connectTimeoutSeconds") or TEMPORAL_DEFAULT_CONNECT_TIMEOUT_SECONDS))
    return await asyncio.wait_for(
        Client.connect(coerce_text(item.get("endpoint")) or TEMPORAL_DEFAULT_ENDPOINT, **connect_kwargs),
        timeout=float(timeout_seconds),
    )


def review_temporal_runtime(workspace: pathlib.Path, *, source_ref: str = "", attempt_connect: bool = True) -> dict[str, Any]:
    config = load_temporal_runtime_config(workspace)
    previous = load_temporal_runtime_state(workspace)
    sdk_available = temporal_sdk_available()
    configured = runtime_config_is_effectively_configured(config)
    connected = False
    last_error = ""
    connected_at = ""
    attempted_at = ""
    summary = ""

    if not sdk_available:
        summary = "Temporal runtime review: the Temporal Python SDK is not installed."
    elif not configured:
        if config.get("enabled"):
            summary = "Temporal runtime review: runtime is enabled but incomplete; endpoint, namespace, or task queue is missing."
        else:
            summary = "Temporal runtime review: runtime scaffold is present, but the repo-tracked Temporal config is still disabled."
    elif not attempt_connect:
        summary = "Temporal runtime review: configuration is ready, but no connectivity attempt was requested."
    else:
        attempted_at = now_iso()
        try:
            asyncio.run(connect_temporal_client_async(config))
            connected = True
            connected_at = now_iso()
            summary = f"Temporal runtime reached {coerce_text(config.get('endpoint'))} in namespace {coerce_text(config.get('namespace'))}."
        except Exception as exc:
            last_error = normalize_preview(f"{type(exc).__name__}: {exc}", 220)
            summary = f"Temporal runtime could not reach {coerce_text(config.get('endpoint'))} in namespace {coerce_text(config.get('namespace'))}."

    state = write_temporal_runtime_state(
        workspace,
        {
            **previous,
            "available": True,
            "sdkAvailable": sdk_available,
            "configured": configured,
            "connected": connected,
            "endpoint": coerce_text(config.get("endpoint")),
            "namespace": coerce_text(config.get("namespace")),
            "taskQueue": coerce_text(config.get("taskQueue")),
            "workerIdentity": coerce_text(config.get("workerIdentity")),
            "workflowTypes": sorted({coerce_text(name) for name in normalize_temporal_runtime_config(config).get("workflowTypes", {}).values() if coerce_text(name)}),
            "connectAttemptedAt": attempted_at or coerce_text(previous.get("connectAttemptedAt")),
            "connectedAt": connected_at if connected else "",
            "lastError": last_error,
            "summary": normalize_preview(summary, 220),
        },
    )
    append_temporal_runtime_event(
        workspace,
        {
            "eventType": "temporal_runtime_reviewed",
            "endpoint": state.get("endpoint"),
            "namespace": state.get("namespace"),
            "taskQueue": state.get("taskQueue"),
            "connected": connected,
            "summary": state.get("summary"),
            "sourceRef": source_ref or "temporal_runtime_review",
        },
    )
    return state
