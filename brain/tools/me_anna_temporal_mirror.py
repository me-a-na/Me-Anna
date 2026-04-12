#!/usr/bin/env python3
"""Controller-owned Temporal mirror scaffold for outbound intent workflows."""

from __future__ import annotations

import asyncio
import importlib
import pathlib
from typing import Any

import me_anna_temporal_law as temporal_law
import me_anna_temporal_runtime as temporal_runtime


TEMPORAL_MIRROR_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "temporal-mirror-state.json"
TEMPORAL_MIRROR_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "temporal-mirror-events.jsonl"
TEMPORAL_WORKFLOW_ID_PREFIX = "temporal-intent:"
TEMPORAL_DEFAULT_NAMESPACE = temporal_runtime.TEMPORAL_DEFAULT_NAMESPACE
TEMPORAL_DEFAULT_TASK_QUEUE = temporal_runtime.TEMPORAL_DEFAULT_TASK_QUEUE
TEMPORAL_DEFAULT_ENDPOINT = temporal_runtime.TEMPORAL_DEFAULT_ENDPOINT
TEMPORAL_MIRROR_STATUSES = ("planned", "synced", "terminal", "stale", "error")
TEMPORAL_MIRROR_ACTIVE_STATES = {"pending", "scheduled", "due", "queued", "partially_dispatched", "blocked_for_capability", "blocked_for_approval"}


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


def append_temporal_mirror_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventType": coerce_text(payload.get("eventType")) or "temporal_mirror_event",
        "createdAt": coerce_text(payload.get("createdAt")) or now_iso(),
        "temporalIntentId": coerce_text(payload.get("temporalIntentId")),
        "temporalWorkflowId": coerce_text(payload.get("temporalWorkflowId")),
        "summary": normalize_preview(payload.get("summary"), 220),
        "sourceRef": coerce_text(payload.get("sourceRef")),
    }
    temporal_law.append_jsonl(workspace / TEMPORAL_MIRROR_EVENTS_REL, event)
    return event


def temporal_sdk_available() -> bool:
    return temporal_runtime.temporal_sdk_available()


def default_temporal_mirror_entry() -> dict[str, Any]:
    return {
        "temporalIntentId": "",
        "temporalWorkflowId": "",
        "temporalRunId": "",
        "workflowType": "",
        "domainKey": "",
        "executorKey": "",
        "intentState": "",
        "mirrorStatus": "planned",
        "lastTemporalSyncAt": "",
        "temporalExecutionSummary": "",
        "lastError": "",
        "proposalOnly": False,
        "sdkAvailable": False,
        "configured": False,
        "sourceRef": "",
    }


def normalize_temporal_mirror_entry(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    out = {**default_temporal_mirror_entry(), **payload}
    out["temporalIntentId"] = temporal_law.normalize_temporal_intent_ref(out.get("temporalIntentId"))
    out["temporalWorkflowId"] = coerce_text(out.get("temporalWorkflowId"))
    out["temporalRunId"] = coerce_text(out.get("temporalRunId"))
    out["workflowType"] = coerce_text(out.get("workflowType"))
    out["domainKey"] = coerce_text(out.get("domainKey"))
    out["executorKey"] = coerce_text(out.get("executorKey"))
    out["intentState"] = coerce_text(out.get("intentState"))
    status = coerce_text(out.get("mirrorStatus"))
    out["mirrorStatus"] = status if status in TEMPORAL_MIRROR_STATUSES else "planned"
    out["lastTemporalSyncAt"] = coerce_text(out.get("lastTemporalSyncAt"))
    out["temporalExecutionSummary"] = normalize_preview(out.get("temporalExecutionSummary"), 220)
    out["lastError"] = normalize_preview(out.get("lastError"), 220)
    out["proposalOnly"] = bool(out.get("proposalOnly"))
    out["sdkAvailable"] = bool(out.get("sdkAvailable"))
    out["configured"] = bool(out.get("configured"))
    out["sourceRef"] = coerce_text(out.get("sourceRef"))
    return out


def temporal_mirror_health_counts(entries: list[dict[str, Any]] | None) -> dict[str, int]:
    normalized_entries = [item for item in (entries or []) if isinstance(item, dict)]
    tracked = len(normalized_entries)
    synced = len([item for item in normalized_entries if coerce_text(item.get("mirrorStatus")) == "synced"])
    stale = len([item for item in normalized_entries if coerce_text(item.get("mirrorStatus")) == "stale"])
    error = len([item for item in normalized_entries if coerce_text(item.get("mirrorStatus")) == "error"])
    terminal = len([item for item in normalized_entries if coerce_text(item.get("mirrorStatus")) == "terminal"])
    live = len([item for item in normalized_entries if coerce_text(item.get("mirrorStatus")) in {"planned", "synced"}])
    return {
        "trackedIntentCount": tracked,
        "mirroredWorkflowCount": tracked,
        "liveWorkflowCount": live,
        "syncedWorkflowCount": synced,
        "staleWorkflowCount": stale,
        "errorWorkflowCount": error,
        "terminalWorkflowCount": terminal,
    }


def build_temporal_mirror_summary(entries: list[dict[str, Any]] | None) -> str:
    counts = temporal_mirror_health_counts(entries)
    tracked = max(0, int(counts.get("trackedIntentCount") or 0))
    if tracked <= 0:
        return "Temporal mirror scaffold has not been synchronized yet."
    return normalize_preview(
        f"Temporal mirror scaffold tracks {tracked} operator-contact intent(s); live={max(0, int(counts.get('liveWorkflowCount') or 0))} / synced={max(0, int(counts.get('syncedWorkflowCount') or 0))} / stale={max(0, int(counts.get('staleWorkflowCount') or 0))} / error={max(0, int(counts.get('errorWorkflowCount') or 0))} / terminal={max(0, int(counts.get('terminalWorkflowCount') or 0))}.",
        220,
    )


def default_temporal_mirror_state() -> dict[str, Any]:
    runtime_config = temporal_runtime.default_temporal_runtime_config()
    return {
        "kind": "me_anna_temporal_mirror_state_v1",
        "available": True,
        "sdkAvailable": temporal_sdk_available(),
        "configured": False,
        "endpoint": coerce_text(runtime_config.get("endpoint")) or TEMPORAL_DEFAULT_ENDPOINT,
        "namespace": coerce_text(runtime_config.get("namespace")) or TEMPORAL_DEFAULT_NAMESPACE,
        "taskQueue": coerce_text(runtime_config.get("taskQueue")) or TEMPORAL_DEFAULT_TASK_QUEUE,
        "entries": [],
        "trackedIntentCount": 0,
        "mirroredWorkflowCount": 0,
        "liveWorkflowCount": 0,
        "syncedWorkflowCount": 0,
        "staleWorkflowCount": 0,
        "errorWorkflowCount": 0,
        "terminalWorkflowCount": 0,
        "summary": "Temporal mirror scaffold has not been synchronized yet.",
        "runtimeConfigPath": str(temporal_runtime.TEMPORAL_RUNTIME_CONFIG_REL),
        "runtimeStatePath": str(temporal_runtime.TEMPORAL_RUNTIME_STATE_REL),
        "statePath": str(TEMPORAL_MIRROR_STATE_REL),
        "eventsPath": str(TEMPORAL_MIRROR_EVENTS_REL),
        "lastUpdatedAt": "",
    }


def normalize_temporal_mirror_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    out = {**default_temporal_mirror_state(), **payload}
    out["available"] = bool(out.get("available"))
    out["sdkAvailable"] = bool(out.get("sdkAvailable"))
    out["configured"] = bool(out.get("configured"))
    out["endpoint"] = coerce_text(out.get("endpoint")) or TEMPORAL_DEFAULT_ENDPOINT
    out["namespace"] = coerce_text(out.get("namespace")) or TEMPORAL_DEFAULT_NAMESPACE
    out["taskQueue"] = coerce_text(out.get("taskQueue")) or TEMPORAL_DEFAULT_TASK_QUEUE
    out["entries"] = [
        normalize_temporal_mirror_entry(item)
        for item in (out.get("entries") if isinstance(out.get("entries"), list) else [])
        if isinstance(item, dict)
    ]
    counts = temporal_mirror_health_counts(out.get("entries") if isinstance(out.get("entries"), list) else [])
    out.update(counts)
    out["summary"] = build_temporal_mirror_summary(out.get("entries") if isinstance(out.get("entries"), list) else [])
    out["runtimeConfigPath"] = str(temporal_runtime.TEMPORAL_RUNTIME_CONFIG_REL)
    out["runtimeStatePath"] = str(temporal_runtime.TEMPORAL_RUNTIME_STATE_REL)
    out["statePath"] = str(TEMPORAL_MIRROR_STATE_REL)
    out["eventsPath"] = str(TEMPORAL_MIRROR_EVENTS_REL)
    out["lastUpdatedAt"] = coerce_text(out.get("lastUpdatedAt"))
    return out


def load_temporal_mirror_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_temporal_mirror_state(read_json(workspace / TEMPORAL_MIRROR_STATE_REL, {}))


def write_temporal_mirror_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    state = normalize_temporal_mirror_state(payload)
    write_json_file(workspace / TEMPORAL_MIRROR_STATE_REL, state)
    return state


def temporal_workflow_type_for_intent(intent: dict[str, Any]) -> str:
    item = intent if isinstance(intent, dict) else {}
    executor_key = coerce_text(item.get("executorKey"))
    if (
        coerce_text(item.get("domainKey")) == "operator_contact"
        and executor_key == "operator_message_delivery"
    ) or executor_key == "directive_state_write":
        return "OutboundCheckInWorkflow"
    return ""


def temporal_workflow_id_for_intent(intent: dict[str, Any]) -> str:
    intent_id = coerce_text((intent or {}).get("temporalIntentId"))
    return f"{TEMPORAL_WORKFLOW_ID_PREFIX}{intent_id}" if intent_id else ""


def mirrored_workflow_id_for_intent(intent: dict[str, Any], existing_entry: dict[str, Any] | None = None) -> str:
    item = intent if isinstance(intent, dict) else {}
    existing = existing_entry if isinstance(existing_entry, dict) else {}
    return coerce_text(item.get("temporalWorkflowId")) or coerce_text(existing.get("temporalWorkflowId"))


def mirrored_run_id_for_intent(intent: dict[str, Any], existing_entry: dict[str, Any] | None = None) -> str:
    item = intent if isinstance(intent, dict) else {}
    existing = existing_entry if isinstance(existing_entry, dict) else {}
    return coerce_text(item.get("temporalRunId")) or coerce_text(existing.get("temporalRunId"))


def resolve_temporal_workflow_definition(workflow_type: str):
    if not temporal_sdk_available():
        return None, None
    module = importlib.import_module("me_anna_temporal_workflows")
    if workflow_type == "OutboundCheckInWorkflow":
        workflow_cls = getattr(module, "OutboundCheckInWorkflow", None)
        input_cls = getattr(module, "OutboundCheckInInput", None)
        if workflow_cls is not None and input_cls is not None:
            return workflow_cls, input_cls
    return None, None


def build_temporal_workflow_input(intent: dict[str, Any], workflow_type: str, config: dict[str, Any], workspace: pathlib.Path):
    workflow_cls, input_cls = resolve_temporal_workflow_definition(workflow_type)
    if workflow_cls is None or input_cls is None:
        return None
    authorization_snapshot = {
        "controllerOwnsTruth": True,
        "authorityClass": coerce_text(intent.get("authorityClass")),
        "permissionState": coerce_text(intent.get("permissionState")),
        "intentState": coerce_text(intent.get("state")),
        "sourceKind": coerce_text(intent.get("sourceKind")),
        "sourceRef": coerce_text(intent.get("sourceRef")),
    }
    return input_cls(
        temporal_intent_id=coerce_text(intent.get("temporalIntentId")),
        channel=coerce_text(intent.get("channel")) or "telegram",
        window_start=coerce_text(intent.get("windowStartAt")),
        window_end=coerce_text(intent.get("windowEndAt")),
        requested_dispatch_count=max(1, int((intent or {}).get("requestedDispatchCount") or 1)),
        proof_required=bool(intent.get("proofRequired")),
        proposal_only=bool(intent.get("proposalOnly")),
        authorization_snapshot=authorization_snapshot,
        workspace_path=str(workspace),
        next_eligible_at=coerce_text(intent.get("nextEligibleAt")) or coerce_text(intent.get("windowStartAt")),
        intent_state=coerce_text(intent.get("state")),
        source_ref=coerce_text(intent.get("sourceRef")) or coerce_text(intent.get("temporalIntentId")),
        controller_reconcile_enabled=bool(config.get("liveExecutionEnabled")),
        controller_reconcile_poll_seconds=max(5, int(config.get("controllerReconcilePollSeconds") or 60)),
        controller_reconcile_activity_timeout_seconds=max(30, int(config.get("controllerReconcileActivityTimeoutSeconds") or 240)),
        controller_delivery_enabled=bool(config.get("controllerDeliveryEnabled")),
        controller_delivery_dry_run=bool(config.get("controllerDeliveryDryRun")),
        controller_delivery_activity_timeout_seconds=max(30, int(config.get("controllerDeliveryActivityTimeoutSeconds") or 300)),
    )


async def synchronize_temporal_candidate_async(
    client: Any,
    config: dict[str, Any],
    intent: dict[str, Any],
    *,
    workflow_id: str,
    workflow_type: str,
) -> dict[str, Any]:
    from temporalio.common import WorkflowIDConflictPolicy

    workflow_cls, _ = resolve_temporal_workflow_definition(workflow_type)
    workflow_input = build_temporal_workflow_input(intent, workflow_type, config, pathlib.Path(str(config.get("__workspacePath") or "")).resolve())
    if workflow_cls is None or workflow_input is None:
        return {
            "mirrorStatus": "error",
            "temporalRunId": "",
            "summary": normalize_preview(f"Temporal mirror could not resolve workflow definition for {workflow_type}.", 220),
            "lastError": normalize_preview(f"unsupported_workflow_type:{workflow_type}", 220),
            "workflowQueryState": {},
        }
    try:
        handle = await client.start_workflow(
            workflow_cls.run,
            workflow_input,
            id=workflow_id,
            task_queue=coerce_text(config.get("taskQueue")) or TEMPORAL_DEFAULT_TASK_QUEUE,
            id_conflict_policy=WorkflowIDConflictPolicy.USE_EXISTING,
            static_summary=normalize_preview(coerce_text(intent.get("summary")) or workflow_id, 120),
        )
        await handle.signal("refresh", workflow_input)
        description = await handle.describe()
        workflow_query_state: dict[str, Any] = {}
        query_error = ""
        try:
            query_result = await handle.query("state")
            workflow_query_state = query_result if isinstance(query_result, dict) else {}
        except Exception as exc:
            query_error = normalize_preview(f"{type(exc).__name__}: {exc}", 220)
        temporal_run_id = coerce_text(getattr(description, "run_id", "")) or coerce_text(getattr(handle, "first_execution_run_id", "")) or coerce_text(getattr(handle, "run_id", ""))
        query_status = coerce_text(workflow_query_state.get("status"))
        reconcile_status = ""
        last_reconcile = workflow_query_state.get("lastReconcileResult") if isinstance(workflow_query_state.get("lastReconcileResult"), dict) else {}
        if isinstance(last_reconcile, dict):
            reconcile_status = coerce_text(last_reconcile.get("status"))
        summary = f"Temporal mirror synchronized {workflow_id} on task queue {coerce_text(config.get('taskQueue'))}"
        if query_status:
            summary += f"; workflow state is {query_status}."
        else:
            summary += "."
        if reconcile_status:
            summary += f" Last reconcile status is {reconcile_status}."
        delivery_status = ""
        last_delivery = workflow_query_state.get("lastDeliveryResult") if isinstance(workflow_query_state.get("lastDeliveryResult"), dict) else {}
        if isinstance(last_delivery, dict):
            delivery_status = coerce_text(last_delivery.get("status"))
        if delivery_status:
            summary += f" Last delivery status is {delivery_status}."
        if query_error:
            summary = summary.rstrip(".") + f"; workflow query was unavailable ({query_error})."
        return {
            "mirrorStatus": "synced",
            "temporalRunId": temporal_run_id,
            "summary": normalize_preview(summary, 220),
            "lastError": query_error,
            "workflowQueryState": workflow_query_state,
        }
    except Exception as exc:
        error_text = normalize_preview(f"{type(exc).__name__}: {exc}", 220)
        return {
            "mirrorStatus": "error",
            "temporalRunId": "",
            "summary": normalize_preview(f"Temporal mirror could not synchronize {workflow_id}.", 220),
            "lastError": error_text,
            "workflowQueryState": {},
        }


async def synchronize_temporal_candidates_async(
    config: dict[str, Any],
    candidates: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    client = await temporal_runtime.connect_temporal_client_async(config)
    results: dict[str, dict[str, Any]] = {}
    for spec in candidates:
        intent = spec.get("intent") if isinstance(spec.get("intent"), dict) else {}
        intent_id = coerce_text(intent.get("temporalIntentId"))
        results[intent_id] = await synchronize_temporal_candidate_async(
            client,
            config,
            intent,
            workflow_id=coerce_text(spec.get("workflowId")),
            workflow_type=coerce_text(spec.get("workflowType")),
        )
    return results


def mirror_status_for_noncandidate(intent: dict[str, Any]) -> str:
    state = coerce_text((intent or {}).get("state"))
    if state in temporal_law.TERMINAL_STATES:
        return "terminal"
    return "stale"


def noncandidate_execution_summary(intent: dict[str, Any], *, sdk_available: bool, configured: bool, runtime_enabled: bool, dry_run: bool) -> str:
    workflow_id = temporal_workflow_id_for_intent(intent)
    state = coerce_text((intent or {}).get("state")) or "unknown"
    if not workflow_id:
        return normalize_preview(f"Temporal mirror has no workflow id for non-candidate controller intent in state {state}.", 220)
    if not sdk_available:
        return normalize_preview(f"Temporal mirror marked {workflow_id} as non-candidate because the Temporal Python SDK is not installed.", 220)
    if not runtime_enabled:
        return normalize_preview(f"Temporal mirror marked {workflow_id} as non-candidate, but runtime config is disabled.", 220)
    if not configured:
        return normalize_preview(f"Temporal mirror marked {workflow_id} as non-candidate, but no Temporal endpoint is configured yet.", 220)
    if dry_run:
        return normalize_preview(f"Temporal mirror would close {workflow_id} because controller intent state is {state}.", 220)
    return normalize_preview(f"Temporal mirror prepared to close {workflow_id} because controller intent state is {state}.", 220)


async def close_temporal_candidate_async(
    client: Any,
    *,
    workflow_id: str,
    run_id: str,
    close_reason: str,
    target_status: str,
) -> dict[str, Any]:
    try:
        handle = client.get_workflow_handle(workflow_id, run_id=run_id or None)
        await handle.signal("close", close_reason)
        try:
            result = await asyncio.wait_for(handle.result(follow_runs=False), timeout=5.0)
            final_state = result if isinstance(result, dict) else {}
            close_status = coerce_text(final_state.get("status"))
            summary = f"Temporal mirror closed {workflow_id}" + (f"; workflow state is {close_status}." if close_status else ".")
            return {
                "mirrorStatus": target_status,
                "summary": normalize_preview(summary, 220),
                "lastError": "",
                "workflowQueryState": final_state,
            }
        except Exception as exc:
            if isinstance(exc, TimeoutError):
                return {
                    "mirrorStatus": target_status,
                    "summary": normalize_preview(f"Temporal mirror signaled close for {workflow_id}; workflow completion is still pending.", 220),
                    "lastError": "",
                    "workflowQueryState": {},
                }
            error_text = normalize_preview(f"{type(exc).__name__}: {exc}", 220)
            return {
                "mirrorStatus": "error",
                "summary": normalize_preview(f"Temporal mirror could not confirm close for {workflow_id}.", 220),
                "lastError": error_text,
                "workflowQueryState": {},
            }
    except Exception as exc:
        error_text = normalize_preview(f"{type(exc).__name__}: {exc}", 220)
        return {
            "mirrorStatus": "error",
            "summary": normalize_preview(f"Temporal mirror could not signal close for {workflow_id}.", 220),
            "lastError": error_text,
            "workflowQueryState": {},
        }


async def close_temporal_candidates_async(
    config: dict[str, Any],
    close_specs: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    client = await temporal_runtime.connect_temporal_client_async(config)
    results: dict[str, dict[str, Any]] = {}
    for spec in close_specs:
        intent_id = coerce_text(spec.get("temporalIntentId"))
        results[intent_id] = await close_temporal_candidate_async(
            client,
            workflow_id=coerce_text(spec.get("workflowId")),
            run_id=coerce_text(spec.get("runId")),
            close_reason=coerce_text(spec.get("closeReason")) or "controller_noncandidate",
            target_status=coerce_text(spec.get("targetStatus")) or "terminal",
        )
    return results


def intent_is_temporal_mirror_candidate(intent: dict[str, Any]) -> bool:
    item = intent if isinstance(intent, dict) else {}
    if bool(item.get("proposalOnly")):
        return False
    if coerce_text(item.get("state")) not in TEMPORAL_MIRROR_ACTIVE_STATES:
        return False
    return bool(temporal_workflow_type_for_intent(item))


def mirror_status_for_intent(intent: dict[str, Any], *, sdk_available: bool, configured: bool) -> str:
    state = coerce_text((intent or {}).get("state"))
    if state in temporal_law.TERMINAL_STATES:
        return "terminal"
    if sdk_available and configured:
        return "planned"
    return "planned"


def temporal_execution_summary(intent: dict[str, Any], *, sdk_available: bool, configured: bool, runtime_enabled: bool, dry_run: bool) -> str:
    workflow_id = temporal_workflow_id_for_intent(intent)
    state = coerce_text((intent or {}).get("state")) or "unknown"
    if state in temporal_law.TERMINAL_STATES:
        return normalize_preview(f"Temporal mirror sees {workflow_id} as terminal because controller intent state is {state}.", 220)
    if not sdk_available:
        return normalize_preview(f"Temporal mirror planned {workflow_id}, but the Temporal Python SDK is not installed yet.", 220)
    if not runtime_enabled:
        return normalize_preview(f"Temporal mirror planned {workflow_id}, but the repo-tracked Temporal runtime config is still disabled.", 220)
    if not configured:
        return normalize_preview(f"Temporal mirror planned {workflow_id}, but no Temporal endpoint is configured yet.", 220)
    if dry_run:
        return normalize_preview(f"Temporal mirror would synchronize {workflow_id} in dry-run mode only.", 220)
    return normalize_preview(f"Temporal mirror scaffold prepared {workflow_id} for future synchronization.", 220)


def replace_temporal_mirror_entry(entries: list[dict[str, Any]], entry: dict[str, Any] | None, *, intent_id: str) -> list[dict[str, Any]]:
    updated: list[dict[str, Any]] = []
    target_id = coerce_text(intent_id)
    for item in entries if isinstance(entries, list) else []:
        if not isinstance(item, dict):
            continue
        if coerce_text(item.get("temporalIntentId")) == target_id:
            continue
        updated.append(normalize_temporal_mirror_entry(item))
    if isinstance(entry, dict) and entry and coerce_text(entry.get("temporalWorkflowId")):
        updated.append(normalize_temporal_mirror_entry(entry))
    return updated


def replace_temporal_intent_entry(entries: list[dict[str, Any]], updated_intent: dict[str, Any]) -> list[dict[str, Any]]:
    target_id = coerce_text((updated_intent or {}).get("temporalIntentId"))
    out: list[dict[str, Any]] = []
    for item in entries if isinstance(entries, list) else []:
        if not isinstance(item, dict):
            continue
        if coerce_text(item.get("temporalIntentId")) == target_id:
            continue
        out.append(temporal_law.normalize_intent_record(item))
    if isinstance(updated_intent, dict) and target_id:
        out.append(temporal_law.normalize_intent_record(updated_intent))
    return out


def sync_temporal_mirror_intent(
    workspace: pathlib.Path,
    *,
    temporal_intent_id: str,
    source_ref: str = "",
    dry_run: bool | None = None,
) -> dict[str, Any]:
    intent_id = coerce_text(temporal_intent_id)
    state = load_temporal_mirror_state(workspace)
    runtime_config = temporal_runtime.load_temporal_runtime_config(workspace)
    runtime_config = {**runtime_config, "__workspacePath": str(workspace)}
    sdk_available = temporal_sdk_available()
    runtime_enabled = bool(runtime_config.get("enabled"))
    configured = temporal_runtime.runtime_config_is_effectively_configured(runtime_config)
    effective_dry_run = (not runtime_enabled) if dry_run is None else bool(dry_run)
    endpoint = coerce_text(runtime_config.get("endpoint")) or TEMPORAL_DEFAULT_ENDPOINT
    namespace = coerce_text(runtime_config.get("namespace")) or TEMPORAL_DEFAULT_NAMESPACE
    task_queue = coerce_text(runtime_config.get("taskQueue")) or TEMPORAL_DEFAULT_TASK_QUEUE
    existing_entries = state.get("entries") if isinstance(state.get("entries"), list) else []
    existing = next(
        (
            normalize_temporal_mirror_entry(item)
            for item in existing_entries
            if isinstance(item, dict) and coerce_text(item.get("temporalIntentId")) == intent_id
        ),
        {},
    )
    intent_state = temporal_law.load_intent_state(workspace)
    intents = intent_state.get("entries") if isinstance(intent_state.get("entries"), list) else []
    intent = next(
        (
            temporal_law.normalize_intent_record(item)
            for item in intents
            if isinstance(item, dict) and coerce_text(item.get("temporalIntentId")) == intent_id
        ),
        {},
    )
    if not intent_id or not intent:
        return state

    workflow_id = mirrored_workflow_id_for_intent(intent, existing) or temporal_workflow_id_for_intent(intent)
    workflow_type = temporal_workflow_type_for_intent(intent) or coerce_text(existing.get("workflowType"))
    temporal_run_id = mirrored_run_id_for_intent(intent, existing)
    mirror_status = mirror_status_for_intent(intent, sdk_available=sdk_available, configured=configured)
    summary = temporal_execution_summary(
        intent,
        sdk_available=sdk_available,
        configured=configured,
        runtime_enabled=runtime_enabled,
        dry_run=effective_dry_run,
    )
    last_error = ""

    if intent_is_temporal_mirror_candidate(intent):
        if sdk_available and configured and not effective_dry_run:
            try:
                sync_result = asyncio.run(
                    synchronize_temporal_candidates_async(
                        runtime_config,
                        [
                            {
                                "intent": intent,
                                "workflowId": workflow_id,
                                "workflowType": workflow_type,
                            }
                        ],
                    )
                ).get(intent_id, {})
            except Exception as exc:
                sync_result = {}
                last_error = normalize_preview(f"{type(exc).__name__}: {exc}", 220)
            if isinstance(sync_result, dict) and sync_result:
                mirror_status = coerce_text(sync_result.get("mirrorStatus")) or mirror_status
                summary = coerce_text(sync_result.get("summary")) or summary
                temporal_run_id = coerce_text(sync_result.get("temporalRunId")) or temporal_run_id
                last_error = coerce_text(sync_result.get("lastError")) or last_error
            elif last_error:
                mirror_status = "error"
                summary = normalize_preview(f"Temporal mirror could not synchronize {workflow_id}.", 220)
        entry = normalize_temporal_mirror_entry(
            {
                **existing,
                "temporalIntentId": intent_id,
                "temporalWorkflowId": workflow_id,
                "temporalRunId": temporal_run_id,
                "workflowType": workflow_type,
                "domainKey": coerce_text(intent.get("domainKey")),
                "executorKey": coerce_text(intent.get("executorKey")),
                "intentState": coerce_text(intent.get("state")),
                "mirrorStatus": mirror_status,
                "lastTemporalSyncAt": now_iso(),
                "temporalExecutionSummary": summary,
                "lastError": last_error,
                "proposalOnly": bool(intent.get("proposalOnly")),
                "sdkAvailable": sdk_available,
                "configured": configured,
                "sourceRef": source_ref or "temporal_mirror_intent_sync",
            }
        )
        updated_intent = temporal_law.normalize_intent_record(
            {
                **intent,
                "temporalWorkflowId": workflow_id,
                "temporalRunId": temporal_run_id,
                "temporalMirrorState": mirror_status,
                "lastTemporalSyncAt": now_iso(),
                "temporalExecutionSummary": summary,
            }
        )
        append_temporal_mirror_event(
            workspace,
            {
                "eventType": "temporal_mirror_synced",
                "temporalIntentId": intent_id,
                "temporalWorkflowId": workflow_id,
                "summary": summary,
                "sourceRef": source_ref or "temporal_mirror_intent_sync",
            },
        )
    else:
        if workflow_id and temporal_run_id:
            mirror_status = mirror_status_for_noncandidate(intent)
            summary = noncandidate_execution_summary(
                intent,
                sdk_available=sdk_available,
                configured=configured,
                runtime_enabled=runtime_enabled,
                dry_run=effective_dry_run,
            )
            if sdk_available and configured and not effective_dry_run:
                try:
                    close_result = asyncio.run(
                        close_temporal_candidates_async(
                            runtime_config,
                            [
                                {
                                    "temporalIntentId": intent_id,
                                    "workflowId": workflow_id,
                                    "runId": temporal_run_id,
                                    "closeReason": f"controller_state:{coerce_text(intent.get('state')) or 'noncandidate'}",
                                    "targetStatus": mirror_status,
                                }
                            ],
                        )
                    ).get(intent_id, {})
                except Exception as exc:
                    close_result = {}
                    last_error = normalize_preview(f"{type(exc).__name__}: {exc}", 220)
                if isinstance(close_result, dict) and close_result:
                    mirror_status = coerce_text(close_result.get("mirrorStatus")) or mirror_status
                    summary = coerce_text(close_result.get("summary")) or summary
                    last_error = coerce_text(close_result.get("lastError")) or last_error
                elif last_error:
                    mirror_status = "error"
                    summary = normalize_preview(f"Temporal mirror could not reconcile non-candidate workflow {workflow_id}.", 220)
            entry = normalize_temporal_mirror_entry(
                {
                    **existing,
                    "temporalIntentId": intent_id,
                    "temporalWorkflowId": workflow_id,
                    "temporalRunId": temporal_run_id,
                    "workflowType": workflow_type,
                    "domainKey": coerce_text(intent.get("domainKey")),
                    "executorKey": coerce_text(intent.get("executorKey")),
                    "intentState": coerce_text(intent.get("state")),
                    "mirrorStatus": mirror_status,
                    "lastTemporalSyncAt": now_iso(),
                    "temporalExecutionSummary": summary,
                    "lastError": last_error,
                    "proposalOnly": bool(intent.get("proposalOnly")),
                    "sdkAvailable": sdk_available,
                    "configured": configured,
                    "sourceRef": source_ref or "temporal_mirror_intent_sync",
                }
            )
            append_temporal_mirror_event(
                workspace,
                {
                    "eventType": "temporal_mirror_terminal" if mirror_status == "terminal" else "temporal_mirror_stale",
                    "temporalIntentId": intent_id,
                    "temporalWorkflowId": workflow_id,
                    "summary": summary,
                    "sourceRef": source_ref or "temporal_mirror_intent_sync",
                },
            )
        else:
            entry = {}
            mirror_status = ""
            summary = ""
        updated_intent = temporal_law.normalize_intent_record(
            {
                **intent,
                "temporalWorkflowId": workflow_id if workflow_id and temporal_run_id else "",
                "temporalRunId": temporal_run_id if workflow_id and temporal_run_id else "",
                "temporalMirrorState": mirror_status,
                "lastTemporalSyncAt": now_iso() if (workflow_id and temporal_run_id) else "",
                "temporalExecutionSummary": summary,
            }
        )

    temporal_law.write_intent_state(
        workspace,
        {
            **intent_state,
            "entries": replace_temporal_intent_entry(intents, updated_intent),
            "summary": coerce_text(intent_state.get("summary")),
            "lastUpdatedAt": now_iso(),
        },
    )
    updated_entries = replace_temporal_mirror_entry(existing_entries, entry, intent_id=intent_id)
    return write_temporal_mirror_state(
        workspace,
        {
            **state,
            "available": True,
            "sdkAvailable": sdk_available,
            "configured": configured,
            "endpoint": endpoint,
            "namespace": namespace,
            "taskQueue": task_queue,
            "entries": updated_entries,
            "summary": normalize_preview(f"Temporal mirror scaffold tracks {len(updated_entries)} operator-contact intent(s).", 220),
            "lastUpdatedAt": now_iso(),
        },
    )


def sync_temporal_mirror(workspace: pathlib.Path, *, source_ref: str = "", dry_run: bool = True) -> dict[str, Any]:
    state = load_temporal_mirror_state(workspace)
    runtime_config = temporal_runtime.load_temporal_runtime_config(workspace)
    runtime_config = {**runtime_config, "__workspacePath": str(workspace)}
    sdk_available = temporal_sdk_available()
    runtime_enabled = bool(runtime_config.get("enabled"))
    configured = temporal_runtime.runtime_config_is_effectively_configured(runtime_config)
    endpoint = coerce_text(runtime_config.get("endpoint")) or TEMPORAL_DEFAULT_ENDPOINT
    namespace = coerce_text(runtime_config.get("namespace")) or TEMPORAL_DEFAULT_NAMESPACE
    task_queue = coerce_text(runtime_config.get("taskQueue")) or TEMPORAL_DEFAULT_TASK_QUEUE
    existing_by_id = {
        coerce_text(item.get("temporalIntentId")): normalize_temporal_mirror_entry(item)
        for item in (state.get("entries") if isinstance(state.get("entries"), list) else [])
        if isinstance(item, dict) and coerce_text(item.get("temporalIntentId"))
    }
    intent_state = temporal_law.load_intent_state(workspace)
    normalized_intents = [
        temporal_law.normalize_intent_record(item)
        for item in (intent_state.get("entries") if isinstance(intent_state.get("entries"), list) else [])
        if isinstance(item, dict)
    ]
    current_by_id = {
        coerce_text(item.get("temporalIntentId")): item
        for item in normalized_intents
        if coerce_text(item.get("temporalIntentId"))
    }
    candidate_specs: list[dict[str, Any]] = []
    close_specs: list[dict[str, Any]] = []
    entries: list[dict[str, Any]] = []
    updated_intents: list[dict[str, Any]] = []
    candidates = 0
    runtime_sync_results: dict[str, dict[str, Any]] = {}
    runtime_close_results: dict[str, dict[str, Any]] = {}
    runtime_sync_error = ""
    runtime_close_error = ""

    for intent in normalized_intents:
        intent_id = coerce_text(intent.get("temporalIntentId"))
        existing = existing_by_id.get(intent_id, {})
        workflow_id = mirrored_workflow_id_for_intent(intent, existing)
        run_id = mirrored_run_id_for_intent(intent, existing)
        if intent_is_temporal_mirror_candidate(intent):
            candidate_specs.append(
                {
                    "intent": intent,
                    "workflowId": temporal_workflow_id_for_intent(intent),
                    "workflowType": temporal_workflow_type_for_intent(intent),
                }
            )
            continue
        if workflow_id and run_id:
            close_specs.append(
                {
                    "temporalIntentId": intent_id,
                    "workflowId": workflow_id,
                    "runId": run_id,
                    "closeReason": f"controller_state:{coerce_text(intent.get('state')) or 'noncandidate'}",
                    "targetStatus": mirror_status_for_noncandidate(intent),
                }
            )

    for intent_id, existing in existing_by_id.items():
        if intent_id in current_by_id:
            continue
        workflow_id = coerce_text(existing.get("temporalWorkflowId"))
        run_id = coerce_text(existing.get("temporalRunId"))
        if not workflow_id or not run_id:
            continue
        close_specs.append(
            {
                "temporalIntentId": intent_id,
                "workflowId": workflow_id,
                "runId": run_id,
                "closeReason": "controller_state:missing_intent",
                "targetStatus": "stale",
            }
        )

    if sdk_available and configured and not dry_run:
        if candidate_specs:
            try:
                runtime_sync_results = asyncio.run(synchronize_temporal_candidates_async(runtime_config, candidate_specs))
            except Exception as exc:
                runtime_sync_error = normalize_preview(f"{type(exc).__name__}: {exc}", 220)
        if close_specs:
            try:
                runtime_close_results = asyncio.run(close_temporal_candidates_async(runtime_config, close_specs))
            except Exception as exc:
                runtime_close_error = normalize_preview(f"{type(exc).__name__}: {exc}", 220)

    for intent in normalized_intents:
        if not intent_is_temporal_mirror_candidate(intent):
            intent_id = coerce_text(intent.get("temporalIntentId"))
            existing = existing_by_id.get(intent_id, {})
            workflow_id = mirrored_workflow_id_for_intent(intent, existing)
            temporal_run_id = mirrored_run_id_for_intent(intent, existing)
            workflow_type = temporal_workflow_type_for_intent(intent) or coerce_text(existing.get("workflowType"))
            if not workflow_id or not temporal_run_id:
                updated_intents.append(
                    temporal_law.normalize_intent_record(
                        {
                            **intent,
                            "temporalWorkflowId": "",
                            "temporalRunId": "",
                            "temporalMirrorState": "",
                            "lastTemporalSyncAt": "",
                            "temporalExecutionSummary": "",
                        }
                    )
                )
                continue
            mirror_status = mirror_status_for_noncandidate(intent)
            summary = noncandidate_execution_summary(
                intent,
                sdk_available=sdk_available,
                configured=configured,
                runtime_enabled=runtime_enabled,
                dry_run=dry_run,
            )
            last_error = ""
            close_result = runtime_close_results.get(intent_id, {})
            if isinstance(close_result, dict) and close_result:
                mirror_status = coerce_text(close_result.get("mirrorStatus")) or mirror_status
                summary = coerce_text(close_result.get("summary")) or summary
                last_error = coerce_text(close_result.get("lastError"))
            elif runtime_close_error:
                mirror_status = "error"
                summary = normalize_preview(f"Temporal mirror could not reconcile non-candidate workflow {workflow_id}.", 220)
                last_error = runtime_close_error
            entry = normalize_temporal_mirror_entry(
                {
                    **existing,
                    "temporalIntentId": intent_id,
                    "temporalWorkflowId": workflow_id,
                    "temporalRunId": temporal_run_id,
                    "workflowType": workflow_type,
                    "domainKey": coerce_text(intent.get("domainKey")),
                    "executorKey": coerce_text(intent.get("executorKey")),
                    "intentState": coerce_text(intent.get("state")),
                    "mirrorStatus": mirror_status,
                    "lastTemporalSyncAt": now_iso(),
                    "temporalExecutionSummary": summary,
                    "lastError": last_error,
                    "proposalOnly": bool(intent.get("proposalOnly")),
                    "sdkAvailable": sdk_available,
                    "configured": configured,
                    "sourceRef": source_ref or "temporal_mirror_sync",
                }
            )
            if workflow_id:
                entries.append(entry)
            updated_intents.append(
                temporal_law.normalize_intent_record(
                    {
                        **intent,
                        "temporalWorkflowId": workflow_id,
                        "temporalRunId": temporal_run_id,
                        "temporalMirrorState": mirror_status,
                        "lastTemporalSyncAt": now_iso(),
                        "temporalExecutionSummary": summary,
                    }
                )
            )
            if workflow_id:
                append_temporal_mirror_event(
                    workspace,
                    {
                        "eventType": "temporal_mirror_terminal" if mirror_status == "terminal" else "temporal_mirror_stale",
                        "temporalIntentId": intent_id,
                        "temporalWorkflowId": workflow_id,
                        "summary": summary,
                        "sourceRef": source_ref or "temporal_mirror_sync",
                    },
                )
            continue

        candidates += 1
        intent_id = coerce_text(intent.get("temporalIntentId"))
        existing = existing_by_id.get(intent_id, {})
        workflow_id = temporal_workflow_id_for_intent(intent)
        workflow_type = temporal_workflow_type_for_intent(intent)
        real_sync_result = runtime_sync_results.get(intent_id, {})
        real_sync_error = runtime_sync_error
        mirror_status = mirror_status_for_intent(intent, sdk_available=sdk_available, configured=configured)
        summary = temporal_execution_summary(
            intent,
            sdk_available=sdk_available,
            configured=configured,
            runtime_enabled=runtime_enabled,
            dry_run=dry_run,
        )
        temporal_run_id = coerce_text(existing.get("temporalRunId"))
        last_error = ""
        if isinstance(real_sync_result, dict) and real_sync_result:
            mirror_status = coerce_text(real_sync_result.get("mirrorStatus")) or mirror_status
            summary = coerce_text(real_sync_result.get("summary")) or summary
            temporal_run_id = coerce_text(real_sync_result.get("temporalRunId")) or temporal_run_id
            last_error = coerce_text(real_sync_result.get("lastError"))
        elif real_sync_error:
            mirror_status = "error"
            summary = normalize_preview(f"Temporal mirror could not synchronize {workflow_id}.", 220)
            last_error = real_sync_error
        entry = normalize_temporal_mirror_entry(
            {
                **existing,
                "temporalIntentId": intent_id,
                "temporalWorkflowId": workflow_id,
                "temporalRunId": temporal_run_id,
                "workflowType": workflow_type,
                "domainKey": coerce_text(intent.get("domainKey")),
                "executorKey": coerce_text(intent.get("executorKey")),
                "intentState": coerce_text(intent.get("state")),
                "mirrorStatus": mirror_status,
                "lastTemporalSyncAt": now_iso(),
                "temporalExecutionSummary": summary,
                "lastError": last_error,
                "proposalOnly": bool(intent.get("proposalOnly")),
                "sdkAvailable": sdk_available,
                "configured": configured,
                "sourceRef": source_ref or "temporal_mirror_sync",
            }
        )
        entries.append(entry)
        updated_intents.append(
            temporal_law.normalize_intent_record(
                {
                    **intent,
                    "temporalWorkflowId": workflow_id,
                    "temporalRunId": temporal_run_id,
                    "temporalMirrorState": mirror_status,
                    "lastTemporalSyncAt": now_iso(),
                    "temporalExecutionSummary": summary,
                }
            )
        )
        append_temporal_mirror_event(
            workspace,
            {
                "eventType": "temporal_mirror_synced",
                "temporalIntentId": intent_id,
                "temporalWorkflowId": workflow_id,
                "summary": summary,
                "sourceRef": source_ref or "temporal_mirror_sync",
            },
        )

    for intent_id, existing in existing_by_id.items():
        if intent_id in current_by_id:
            continue
        workflow_id = coerce_text(existing.get("temporalWorkflowId"))
        run_id = coerce_text(existing.get("temporalRunId"))
        if not workflow_id or not run_id:
            continue
        summary = normalize_preview(f"Temporal mirror retains stale entry for {workflow_id} because the controller intent is no longer present.", 220)
        last_error = ""
        close_result = runtime_close_results.get(intent_id, {})
        if isinstance(close_result, dict) and close_result:
            summary = coerce_text(close_result.get("summary")) or summary
            last_error = coerce_text(close_result.get("lastError"))
        elif runtime_close_error:
            summary = normalize_preview(f"Temporal mirror could not reconcile stale workflow {workflow_id}.", 220)
            last_error = runtime_close_error
        entries.append(
            normalize_temporal_mirror_entry(
                {
                    **existing,
                    "temporalIntentId": intent_id,
                    "temporalWorkflowId": workflow_id,
                    "mirrorStatus": "stale",
                    "lastTemporalSyncAt": now_iso(),
                    "temporalExecutionSummary": summary,
                    "lastError": last_error,
                    "sdkAvailable": sdk_available,
                    "configured": configured,
                    "sourceRef": source_ref or "temporal_mirror_sync",
                }
            )
        )
    temporal_law.write_intent_state(
        workspace,
        {
            **intent_state,
            "entries": updated_intents,
            "summary": coerce_text(intent_state.get("summary")),
            "lastUpdatedAt": now_iso(),
        },
    )
    written = write_temporal_mirror_state(
        workspace,
        {
            **state,
            "available": True,
            "sdkAvailable": sdk_available,
            "configured": configured,
            "endpoint": endpoint,
            "namespace": namespace,
            "taskQueue": task_queue,
            "entries": entries,
            "summary": normalize_preview(f"Temporal mirror scaffold tracks {len(entries)} operator-contact intent(s); {candidates} candidate(s) considered.", 220),
            "lastUpdatedAt": now_iso(),
        },
    )
    return written


def auto_sync_temporal_mirror(workspace: pathlib.Path, *, source_ref: str = "", temporal_intent_id: str = "") -> dict[str, Any]:
    runtime_config = temporal_runtime.load_temporal_runtime_config(workspace)
    dry_run = not bool(runtime_config.get("enabled"))
    if coerce_text(temporal_intent_id):
        return sync_temporal_mirror_intent(
            workspace,
            temporal_intent_id=coerce_text(temporal_intent_id),
            source_ref=source_ref or "temporal_mirror_auto_sync",
            dry_run=dry_run,
        )
    return sync_temporal_mirror(
        workspace,
        source_ref=source_ref or "temporal_mirror_auto_sync",
        dry_run=dry_run,
    )
