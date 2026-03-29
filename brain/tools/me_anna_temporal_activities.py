#!/usr/bin/env python3
"""Temporal activities for bounded controller-owned execution."""

from __future__ import annotations

import asyncio
import pathlib
from typing import Any

from temporalio import activity

import me_anna_ctl_rpc
import me_anna_temporal_law as temporal_law


def _coerce_text(value: Any) -> str:
    return temporal_law.coerce_text(value)


def _normalize_preview(value: Any, max_chars: int = 220) -> str:
    return temporal_law.normalize_preview(value, max_chars)


def extract_temporal_intent_snapshot(result: dict[str, Any], temporal_intent_id: str) -> dict[str, Any]:
    payload = result if isinstance(result, dict) else {}
    intent_id = _coerce_text(temporal_intent_id)

    candidate_lists = [
        payload.get("eligibleIntents"),
        payload.get("blockedIntents"),
        payload.get("expiredIntents"),
    ]
    entries = []
    temporal_intent_state = payload.get("temporalIntentState")
    if isinstance(temporal_intent_state, dict):
        entries = temporal_intent_state.get("entries") if isinstance(temporal_intent_state.get("entries"), list) else []
    matched: dict[str, Any] = {}
    for item in entries:
        if isinstance(item, dict) and _coerce_text(item.get("temporalIntentId")) == intent_id:
            matched = item
            break
    if not matched:
        for collection in candidate_lists:
            for item in (collection if isinstance(collection, list) else []):
                if isinstance(item, dict) and _coerce_text(item.get("temporalIntentId")) == intent_id:
                    matched = item
                    break
            if matched:
                break

    intent_state = _coerce_text(matched.get("state"))
    schedule = matched.get("dispatchSchedule") if isinstance(matched.get("dispatchSchedule"), list) else []
    intent_operator_message_ids: list[str] = []
    for slot in schedule:
        if not isinstance(slot, dict):
            continue
        message_id = _coerce_text(slot.get("operatorMessageId"))
        if message_id and message_id not in intent_operator_message_ids:
            intent_operator_message_ids.append(message_id)
    return {
        "status": _coerce_text(payload.get("status")) or "FAIL",
        "reason": _normalize_preview(payload.get("reason"), 220),
        "temporalIntentId": intent_id,
        "intentFound": bool(matched),
        "intentState": intent_state,
        "nextEligibleAt": _coerce_text(matched.get("nextEligibleAt")),
        "remainingDispatchCount": max(0, int(matched.get("remainingDispatchCount") or 0)) if matched else 0,
        "completedDispatchCount": max(0, int(matched.get("completedDispatchCount") or 0)) if matched else 0,
        "queuedMessageIds": temporal_law.coerce_string_list(payload.get("queuedMessageIds"), max_items=24),
        "intentOperatorMessageIds": intent_operator_message_ids,
        "queuedOperatorContactsCount": len(payload.get("queuedOperatorContacts") if isinstance(payload.get("queuedOperatorContacts"), list) else []),
        "queuedMessageIdsCount": len(payload.get("queuedMessageIds") if isinstance(payload.get("queuedMessageIds"), list) else []),
        "intentSummary": _normalize_preview(matched.get("summary"), 220),
        "intentBlockedReason": _coerce_text(matched.get("blockedReason")),
    }


@activity.defn(name="controller_temporal_reconcile")
async def controller_temporal_reconcile(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    item = payload if isinstance(payload, dict) else {}
    workspace = pathlib.Path(str(item.get("workspacePath") or "").strip()).resolve()
    temporal_intent_id = _coerce_text(item.get("temporalIntentId"))
    source_ref = _coerce_text(item.get("sourceRef")) or f"temporal_activity_reconcile:{temporal_intent_id}"
    result = await asyncio.to_thread(
        me_anna_ctl_rpc.call_method_with_bootstrap,
        workspace,
        "temporal.reconcile",
        {"sourceRef": source_ref},
        timeout_seconds=max(30, int(item.get("timeoutSeconds") or 240)),
    )
    snapshot = extract_temporal_intent_snapshot(result if isinstance(result, dict) else {}, temporal_intent_id)
    snapshot["controllerRpcLatencyMs"] = max(0, int((result if isinstance(result, dict) else {}).get("controllerRpcLatencyMs") or 0))
    snapshot["sourceRef"] = source_ref
    return snapshot


def extract_delivery_run_snapshot(result: dict[str, Any], temporal_intent_id: str) -> dict[str, Any]:
    payload = result if isinstance(result, dict) else {}
    deliveries = payload.get("deliveries") if isinstance(payload.get("deliveries"), list) else []
    delivery_statuses: dict[str, int] = {}
    message_ids: list[str] = []
    for item in deliveries:
        if not isinstance(item, dict):
            continue
        status = _coerce_text(item.get("deliveryStatus")) or _coerce_text(item.get("status")) or "unknown"
        delivery_statuses[status] = int(delivery_statuses.get(status) or 0) + 1
        message_id = _coerce_text(item.get("messageId"))
        if message_id and message_id not in message_ids:
            message_ids.append(message_id)
    bypassed = payload.get("bypassed") if isinstance(payload.get("bypassed"), list) else []
    return {
        "status": _coerce_text(payload.get("status")) or "FAIL",
        "reason": _normalize_preview(payload.get("reason"), 220),
        "temporalIntentId": _coerce_text(temporal_intent_id),
        "deliveryCount": len(deliveries),
        "deliveryStatuses": delivery_statuses,
        "messageIds": message_ids,
        "bypassedCount": len(bypassed),
    }


@activity.defn(name="controller_delivery_run")
async def controller_delivery_run(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    item = payload if isinstance(payload, dict) else {}
    workspace = pathlib.Path(str(item.get("workspacePath") or "").strip()).resolve()
    temporal_intent_id = _coerce_text(item.get("temporalIntentId"))
    source_ref = _coerce_text(item.get("sourceRef")) or f"temporal_activity_delivery:{temporal_intent_id}"
    controller_payload = {
        "sourceRef": source_ref,
        "dryRun": bool(item.get("dryRun")),
        "messageIds": temporal_law.coerce_string_list(item.get("messageIds"), max_items=24),
        "maxItems": max(1, int(item.get("maxItems") or 6)),
    }
    result = await asyncio.to_thread(
        me_anna_ctl_rpc.call_method_with_bootstrap,
        workspace,
        "delivery.run",
        controller_payload,
        timeout_seconds=max(30, int(item.get("timeoutSeconds") or 300)),
    )
    snapshot = extract_delivery_run_snapshot(result if isinstance(result, dict) else {}, temporal_intent_id)
    snapshot["controllerRpcLatencyMs"] = max(0, int((result if isinstance(result, dict) else {}).get("controllerRpcLatencyMs") or 0))
    snapshot["sourceRef"] = source_ref
    return snapshot
