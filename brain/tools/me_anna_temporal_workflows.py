#!/usr/bin/env python3
"""Temporal workflow skeletons for ME-ANNA."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

from temporalio.common import RetryPolicy
from temporalio import workflow


@dataclass
class OutboundCheckInInput:
    temporal_intent_id: str
    channel: str = "telegram"
    window_start: str = ""
    window_end: str = ""
    requested_dispatch_count: int = 1
    proof_required: bool = True
    proposal_only: bool = False
    authorization_snapshot: dict[str, Any] = field(default_factory=dict)
    workspace_path: str = ""
    next_eligible_at: str = ""
    intent_state: str = ""
    source_ref: str = ""
    controller_reconcile_enabled: bool = False
    controller_reconcile_poll_seconds: int = 60
    controller_reconcile_activity_timeout_seconds: int = 240
    controller_delivery_enabled: bool = False
    controller_delivery_dry_run: bool = False
    controller_delivery_activity_timeout_seconds: int = 300


def _parse_iso_text(value: str) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except Exception:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


@workflow.defn(name="OutboundCheckInWorkflow")
class OutboundCheckInWorkflow:
    """Mirror-first outbound workflow skeleton.

    This intentionally carries no delivery authority. It is only the first
    workflow contract that will later mirror controller-owned temporal intents.
    """

    def __init__(self) -> None:
        self._state: dict[str, Any] = {
            "status": "initialized",
            "workflowType": "OutboundCheckInWorkflow",
            "temporalIntentId": "",
            "requestedDispatchCount": 0,
            "proofRequired": True,
            "proposalOnly": False,
            "closeRequested": False,
            "closeReason": "",
            "workspacePath": "",
            "nextEligibleAt": "",
            "intentState": "",
            "sourceRef": "",
            "controllerReconcileEnabled": False,
            "controllerReconcilePollSeconds": 60,
            "controllerReconcileActivityTimeoutSeconds": 240,
            "controllerDeliveryEnabled": False,
            "controllerDeliveryDryRun": False,
            "controllerDeliveryActivityTimeoutSeconds": 300,
            "lastReconcileAt": "",
            "lastReconcileResult": {},
            "lastDeliveryAt": "",
            "lastDeliveryResult": {},
            "refreshRevision": 0,
        }

    def _apply_payload(self, payload: OutboundCheckInInput) -> None:
        poll_seconds = max(5, int(payload.controller_reconcile_poll_seconds or 60))
        timeout_seconds = max(30, int(payload.controller_reconcile_activity_timeout_seconds or 240))
        delivery_timeout_seconds = max(30, int(payload.controller_delivery_activity_timeout_seconds or 300))
        self._state.update(
            {
                "workflowType": "OutboundCheckInWorkflow",
                "temporalIntentId": str(payload.temporal_intent_id or "").strip(),
                "channel": str(payload.channel or "").strip() or "telegram",
                "windowStart": str(payload.window_start or "").strip(),
                "windowEnd": str(payload.window_end or "").strip(),
                "requestedDispatchCount": max(1, int(payload.requested_dispatch_count or 1)),
                "proofRequired": bool(payload.proof_required),
                "proposalOnly": bool(payload.proposal_only),
                "authorizationSnapshot": payload.authorization_snapshot if isinstance(payload.authorization_snapshot, dict) else {},
                "workspacePath": str(payload.workspace_path or "").strip(),
                "nextEligibleAt": str(payload.next_eligible_at or "").strip(),
                "intentState": str(payload.intent_state or "").strip(),
                "sourceRef": str(payload.source_ref or "").strip(),
                "controllerReconcileEnabled": bool(payload.controller_reconcile_enabled),
                "controllerReconcilePollSeconds": poll_seconds,
                "controllerReconcileActivityTimeoutSeconds": timeout_seconds,
                "controllerDeliveryEnabled": bool(payload.controller_delivery_enabled),
                "controllerDeliveryDryRun": bool(payload.controller_delivery_dry_run),
                "controllerDeliveryActivityTimeoutSeconds": delivery_timeout_seconds,
            }
        )
        self._state["refreshRevision"] = int(self._state.get("refreshRevision") or 0) + 1

    def _reconcile_wait_timeout(self) -> timedelta | None:
        if not bool(self._state.get("controllerReconcileEnabled")):
            return None
        poll_seconds = max(5, int(self._state.get("controllerReconcilePollSeconds") or 60))
        next_dt = _parse_iso_text(str(self._state.get("nextEligibleAt") or ""))
        now_dt = workflow.now()
        if next_dt is not None and next_dt > now_dt:
            delta = next_dt - now_dt
            if delta.total_seconds() > 0:
                return delta
        return timedelta(seconds=poll_seconds)

    @workflow.run
    async def run(self, payload: OutboundCheckInInput) -> dict[str, Any]:
        self._apply_payload(payload)
        self._state["status"] = "mirror_active"
        self._state["closeRequested"] = False
        self._state["closeReason"] = ""
        while not bool(self._state.get("closeRequested")):
            current_revision = int(self._state.get("refreshRevision") or 0)
            wait_timeout = self._reconcile_wait_timeout()
            try:
                await workflow.wait_condition(
                    lambda: bool(self._state.get("closeRequested")) or int(self._state.get("refreshRevision") or 0) != current_revision,
                    timeout=wait_timeout,
                )
                continue
            except TimeoutError:
                if not bool(self._state.get("controllerReconcileEnabled")):
                    continue
                reconcile_input = {
                    "workspacePath": str(self._state.get("workspacePath") or "").strip(),
                    "temporalIntentId": str(self._state.get("temporalIntentId") or "").strip(),
                    "sourceRef": str(self._state.get("sourceRef") or "").strip() or f"temporal_workflow:{str(self._state.get('temporalIntentId') or '').strip()}",
                    "timeoutSeconds": max(30, int(self._state.get("controllerReconcileActivityTimeoutSeconds") or 240)),
                }
                result = await workflow.execute_activity(
                    "controller_temporal_reconcile",
                    reconcile_input,
                    start_to_close_timeout=timedelta(seconds=max(30, int(self._state.get("controllerReconcileActivityTimeoutSeconds") or 240))),
                    retry_policy=RetryPolicy(
                        initial_interval=timedelta(seconds=5),
                        maximum_interval=timedelta(seconds=30),
                        maximum_attempts=3,
                    ),
                    summary="controller_temporal_reconcile",
                )
                self._state["lastReconcileAt"] = workflow.now().isoformat()
                self._state["lastReconcileResult"] = result if isinstance(result, dict) else {}
                if isinstance(result, dict):
                    next_eligible_at = str(result.get("nextEligibleAt") or "").strip()
                    if next_eligible_at:
                        self._state["nextEligibleAt"] = next_eligible_at
                    intent_state = str(result.get("intentState") or "").strip()
                    if intent_state:
                        self._state["intentState"] = intent_state
                    queued_message_ids = result.get("queuedMessageIds") if isinstance(result.get("queuedMessageIds"), list) else []
                    if bool(self._state.get("controllerDeliveryEnabled")) and queued_message_ids:
                        delivery_result = await workflow.execute_activity(
                            "controller_delivery_run",
                            {
                                "workspacePath": str(self._state.get("workspacePath") or "").strip(),
                                "temporalIntentId": str(self._state.get("temporalIntentId") or "").strip(),
                                "sourceRef": str(self._state.get("sourceRef") or "").strip() or f"temporal_delivery:{str(self._state.get('temporalIntentId') or '').strip()}",
                                "timeoutSeconds": max(30, int(self._state.get("controllerDeliveryActivityTimeoutSeconds") or 300)),
                                "messageIds": queued_message_ids,
                                "maxItems": max(1, len(queued_message_ids)),
                                "dryRun": bool(self._state.get("controllerDeliveryDryRun")),
                            },
                            start_to_close_timeout=timedelta(seconds=max(30, int(self._state.get("controllerDeliveryActivityTimeoutSeconds") or 300))),
                            retry_policy=RetryPolicy(
                                initial_interval=timedelta(seconds=5),
                                maximum_interval=timedelta(seconds=30),
                                maximum_attempts=3,
                            ),
                            summary="controller_delivery_run",
                        )
                        self._state["lastDeliveryAt"] = workflow.now().isoformat()
                        self._state["lastDeliveryResult"] = delivery_result if isinstance(delivery_result, dict) else {}
                        # Reconcile once more after delivery so the workflow advances to the next slot's window
                        # using the controller's canonical post-send truth, not the pre-delivery snapshot.
                        if isinstance(delivery_result, dict) and str(delivery_result.get("status") or "").strip().upper() == "PASS":
                            post_delivery_result = await workflow.execute_activity(
                                "controller_temporal_reconcile",
                                reconcile_input,
                                start_to_close_timeout=timedelta(seconds=max(30, int(self._state.get("controllerReconcileActivityTimeoutSeconds") or 240))),
                                retry_policy=RetryPolicy(
                                    initial_interval=timedelta(seconds=5),
                                    maximum_interval=timedelta(seconds=30),
                                    maximum_attempts=3,
                                ),
                                summary="controller_temporal_reconcile_post_delivery",
                            )
                            self._state["lastReconcileAt"] = workflow.now().isoformat()
                            self._state["lastReconcileResult"] = post_delivery_result if isinstance(post_delivery_result, dict) else {}
                            if isinstance(post_delivery_result, dict):
                                next_eligible_at = str(post_delivery_result.get("nextEligibleAt") or "").strip()
                                if next_eligible_at:
                                    self._state["nextEligibleAt"] = next_eligible_at
                                intent_state = str(post_delivery_result.get("intentState") or "").strip()
                                if intent_state:
                                    self._state["intentState"] = intent_state
        self._state["status"] = "mirror_closed"
        return dict(self._state)

    @workflow.query(name="state")
    def state(self) -> dict[str, Any]:
        return dict(self._state)

    @workflow.signal(name="refresh")
    def refresh(self, payload: OutboundCheckInInput) -> None:
        self._apply_payload(payload)
        self._state["status"] = "mirror_active"

    @workflow.signal(name="close")
    def close(self, reason: str = "") -> None:
        self._state["closeRequested"] = True
        self._state["closeReason"] = str(reason or "").strip()
