#!/usr/bin/env python3
"""Controller-owned deferred due-task registry helpers."""

from __future__ import annotations

import json
import pathlib
import uuid
from datetime import datetime, timezone
from typing import Any

import me_anna_outbound_actions
import me_anna_procedural_schema_registry
import me_anna_scheduled_due_task_contract
import me_anna_spacetime_journal
import me_anna_visibility_contract


DUE_TASK_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "deferred-due-task-state.json"
DUE_TASK_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "deferred-due-task-events.jsonl"

DEFERRED_DUE_TASK_KIND_V2 = "me_anna_deferred_due_task_v2"
TASK_CLASSES = {"deferred_live_turn_due_task", "directive_state_write_due_task"}
EXECUTION_MODES = {"main_ctl_live_turn", "deterministic_controller_executor"}
EXECUTOR_KEYS = {"main_ctl_deferred_turn", "directive_state_write"}
DUE_TASK_STATES = {"pending", "scheduled", "executing", "completed", "clarification_sent", "failed", "cancelled", "superseded"}
DIRECTIVE_DOMAINS = {"contact_initiation", "interaction_style", "bounded_runtime_authority", "operational_policy"}
DIRECTIVE_DURATION_KINDS = {"none", "fixed_window", "until_revoked", "unknown"}
RECENT_COMPLETED_KEEP = 32
RECENT_TERMINAL_KEEP = 32


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def text_hash(value: str) -> str:
    import hashlib

    return hashlib.sha1(str(value or "").encode("utf-8", errors="replace")).hexdigest()


def coerce_string_list(value: Any, *, max_items: int = 16) -> list[str]:
    if not isinstance(value, list):
        return []
    out: list[str] = []
    for item in value:
        text = coerce_text(item)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


def dedupe_strings(values: list[str], *, max_items: int = 16) -> list[str]:
    out: list[str] = []
    for item in values:
        text = coerce_text(item)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


def visible_in_normal_surfaces(origin_class: Any, visibility_class: Any, *, include_synthetic: bool = False) -> bool:
    return me_anna_visibility_contract.visible_in_normal_surfaces(
        origin_class,
        visibility_class,
        include_synthetic=include_synthetic,
    )


def filter_visible_entries(entries: list[dict[str, Any]], *, include_synthetic: bool = False) -> list[dict[str, Any]]:
    return [
        item
        for item in entries
        if visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=include_synthetic)
    ]


def parse_iso(value: Any) -> datetime | None:
    text = coerce_text(value)
    if not text:
        return None
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except Exception:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def ensure_parent(path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def write_json_file(path: pathlib.Path, payload: Any) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    import me_anna_jsonl_retention

    me_anna_jsonl_retention.append_jsonl_with_retention(path, payload)


def default_due_task_packet() -> dict[str, Any]:
    return {
        "kind": DEFERRED_DUE_TASK_KIND_V2,
        "packetId": "",
        "taskClass": "deferred_live_turn_due_task",
        "executionMode": "main_ctl_live_turn",
        "executorKey": "main_ctl_deferred_turn",
        "originalPromptText": "",
        "canonicalPromptText": "",
        "rawTransportPrompt": "",
        "taskPromptText": "",
        "answerSubjectText": "",
        "dueProtocolInstruction": "",
        "taskPromptMode": "",
        "externalReferencePolicy": "open_external_reference_surface_when_needed",
        "allowExternalReference": False,
        "literalMessageText": "",
        "scheduledDueTaskContract": {},
        "canonicalIntentSummary": "",
        "late": False,
        "lateBySeconds": 0,
        "dueWindowMissed": False,
        "deliveryTimingClass": "",
        "timezoneBasis": me_anna_outbound_actions.DEFAULT_OUTBOUND_TIMEZONE,
        "laneClass": "",
        "supersessionKey": "",
        "parallelGroupKey": "",
        "sourceSurface": "",
        "messageTimestamp": "",
        "sourceTurnId": "",
        "sourceDirectiveId": "",
        "originClass": "operator",
        "visibilityClass": "operator_visible",
        "originRef": "",
        "proceduralSchemaId": "",
        "clarificationPolicy": "one_due_time_operator_notice",
        "createdAt": "",
        "lastExecutionAt": "",
        "lastExecutionStatus": "",
        "payload": {},
    }


def _normalize_message_payload(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "contentMode": "",
        "contentDirectiveClass": "",
        "contentDirectiveText": "",
        "literalMessageText": "",
        "replyCountsAsDispatch": bool(payload.get("replyCountsAsDispatch")),
        "executorLane": "main_ctl_live_turn",
    }


def _normalize_live_turn_payload(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "contentMode": "main_ctl_live_turn",
        "taskPromptText": coerce_text(payload.get("taskPromptText")),
        "answerSubjectText": coerce_text(payload.get("answerSubjectText")),
        "originalPromptText": coerce_text(payload.get("originalPromptText")),
        "dueProtocolInstruction": coerce_text(payload.get("dueProtocolInstruction")),
        "scheduledDueTaskContract": payload.get("scheduledDueTaskContract") if isinstance(payload.get("scheduledDueTaskContract"), dict) else {},
        "taskPromptMode": coerce_text(payload.get("taskPromptMode")) or "fresh_main_ctl_due_turn",
        "externalReferencePolicy": coerce_text(payload.get("externalReferencePolicy")) or "open_external_reference_surface_when_needed",
        "allowExternalReference": bool(payload.get("allowExternalReference")),
        "sourceExecutorKey": "main_ctl_deferred_turn",
        "executorLane": "main_ctl_live_turn",
    }


def _normalize_directive_payload(payload: dict[str, Any]) -> dict[str, Any]:
    directive_domain = coerce_text(payload.get("directiveDomain"))
    if directive_domain not in DIRECTIVE_DOMAINS:
        directive_domain = ""
    duration_kind = coerce_text(payload.get("directiveDurationKind"))
    if duration_kind not in DIRECTIVE_DURATION_KINDS:
        duration_kind = "unknown"
    return {
        "directiveDomain": directive_domain,
        "directiveSubjectKey": coerce_text(payload.get("directiveSubjectKey")),
        "directiveInstructionText": normalize_preview(payload.get("directiveInstructionText"), 400),
        "directiveDurationKind": duration_kind,
        "directiveExpiresAt": coerce_text(payload.get("directiveExpiresAt")),
        "normalizedDirectiveCandidate": payload.get("normalizedDirectiveCandidate") if isinstance(payload.get("normalizedDirectiveCandidate"), dict) else {},
        "executorLane": "deterministic_controller_executor",
        "proposal": payload.get("proposal") if isinstance(payload.get("proposal"), dict) else {},
    }


def normalize_due_task_packet(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    out = {**default_due_task_packet(), **payload}
    if coerce_text(out.get("kind")) != DEFERRED_DUE_TASK_KIND_V2:
        out["kind"] = DEFERRED_DUE_TASK_KIND_V2
    contract_payload = out.get("scheduledDueTaskContract") if isinstance(out.get("scheduledDueTaskContract"), dict) else {}
    scheduled_contract = (
        me_anna_scheduled_due_task_contract.normalize_scheduled_due_task_contract(contract_payload)
        if contract_payload
        else {}
    )
    has_live_task_text = bool(
        coerce_text(out.get("taskPromptText"))
        or coerce_text(out.get("answerSubjectText"))
        or coerce_text(out.get("canonicalPromptText"))
        or coerce_text(out.get("originalPromptText"))
        or coerce_text(out.get("canonicalIntentSummary"))
        or coerce_text(out.get("literalMessageText"))
        or coerce_text((scheduled_contract or {}).get("literalMessageText"))
    )
    task_class = coerce_text(out.get("taskClass"))
    if scheduled_contract and bool(scheduled_contract.get("valid")):
        task_class = coerce_text(scheduled_contract.get("taskClass")) or task_class
    if task_class not in TASK_CLASSES:
        task_class = "deferred_live_turn_due_task"
    out["taskClass"] = task_class
    execution_mode = coerce_text(out.get("executionMode"))
    execution_mode = (
        "main_ctl_live_turn"
        if task_class == "deferred_live_turn_due_task"
        else "deterministic_controller_executor"
        if task_class == "directive_state_write_due_task"
        else execution_mode
        if execution_mode in EXECUTION_MODES
        else "main_ctl_live_turn"
    )
    out["executionMode"] = execution_mode
    executor_key = coerce_text(out.get("executorKey"))
    if executor_key not in EXECUTOR_KEYS:
        executor_key = (
            "main_ctl_deferred_turn"
            if task_class == "deferred_live_turn_due_task"
            else "directive_state_write"
        )
    out["executorKey"] = executor_key
    if execution_mode == "main_ctl_live_turn":
        task_class = "deferred_live_turn_due_task"
        out["taskClass"] = task_class
        out["executorKey"] = "main_ctl_deferred_turn"
        if not scheduled_contract:
            scheduled_contract = me_anna_scheduled_due_task_contract.build_scheduled_due_task_contract(
                content_mode=me_anna_scheduled_due_task_contract.CONTENT_MODE_MAIN_CTL_LIVE_TURN,
                original_prompt_text=out.get("originalPromptText") or out.get("canonicalPromptText") or out.get("literalMessageText"),
                task_prompt_text=out.get("answerSubjectText") or out.get("taskPromptText") or out.get("canonicalPromptText") or out.get("originalPromptText") or out.get("literalMessageText"),
                answer_subject_text=out.get("answerSubjectText") or out.get("taskPromptText") or out.get("literalMessageText"),
                source_turn_id=out.get("sourceTurnId"),
                source_directive_id=out.get("sourceDirectiveId"),
                source_surface=out.get("sourceSurface"),
                timezone_basis=out.get("timezoneBasis"),
                external_reference_policy=out.get("externalReferencePolicy"),
                allow_external_reference=bool(out.get("allowExternalReference")),
            )
        out["originalPromptText"] = me_anna_outbound_actions.normalize_task_prompt_text(out.get("originalPromptText"), 6000)
        out["canonicalPromptText"] = me_anna_outbound_actions.normalize_task_prompt_text(out.get("canonicalPromptText"), 6000)
        out["rawTransportPrompt"] = me_anna_outbound_actions.normalize_task_prompt_text(out.get("rawTransportPrompt"), 6000)
        out["taskPromptText"] = me_anna_outbound_actions.normalize_task_prompt_text(
            scheduled_contract.get("taskPromptText") or scheduled_contract.get("answerSubjectText") or out.get("taskPromptText") or out.get("canonicalPromptText") or out.get("originalPromptText"),
            6000,
        )
        out["answerSubjectText"] = me_anna_outbound_actions.normalize_task_prompt_text(
            out.get("answerSubjectText") or scheduled_contract.get("answerSubjectText") or scheduled_contract.get("taskPromptText"),
            6000,
        )
        out["dueProtocolInstruction"] = coerce_text(out.get("dueProtocolInstruction")) or coerce_text(scheduled_contract.get("dueProtocolInstruction"))
        out["literalMessageText"] = ""
        out["contentDirectiveClass"] = ""
        out["contentDirectiveText"] = ""
        out["scheduledDueTaskContract"] = scheduled_contract
        out["taskPromptMode"] = coerce_text(out.get("taskPromptMode")) or "fresh_main_ctl_due_turn"
        out["externalReferencePolicy"] = coerce_text(out.get("externalReferencePolicy")) or "open_external_reference_surface_when_needed"
        out["allowExternalReference"] = bool(out.get("allowExternalReference"))
    else:
        out["literalMessageText"] = ""
        out["originalPromptText"] = normalize_preview(out.get("originalPromptText"), 800)
        out["canonicalPromptText"] = normalize_preview(out.get("canonicalPromptText"), 800)
        out["rawTransportPrompt"] = normalize_preview(out.get("rawTransportPrompt"), 800)
    out["canonicalIntentSummary"] = normalize_preview(out.get("canonicalIntentSummary"), 280)
    out["late"] = bool(out.get("late"))
    out["lateBySeconds"] = max(0, int(float(out.get("lateBySeconds") or 0)))
    out["dueWindowMissed"] = bool(out.get("dueWindowMissed"))
    out["deliveryTimingClass"] = coerce_text(out.get("deliveryTimingClass"))
    out["timezoneBasis"] = coerce_text(out.get("timezoneBasis")) or me_anna_outbound_actions.DEFAULT_OUTBOUND_TIMEZONE
    payload_obj = out.get("payload") if isinstance(out.get("payload"), dict) else {}
    lane_class = coerce_text(out.get("laneClass"))
    if task_class == "deferred_live_turn_due_task":
        lane_class = "live_turn"
    out["laneClass"] = lane_class
    out["supersessionKey"] = coerce_text(out.get("supersessionKey"))
    out["parallelGroupKey"] = coerce_text(out.get("parallelGroupKey"))
    out["sourceSurface"] = coerce_text(out.get("sourceSurface"))
    out["messageTimestamp"] = coerce_text(out.get("messageTimestamp"))
    out["sourceTurnId"] = coerce_text(out.get("sourceTurnId"))
    out["sourceDirectiveId"] = coerce_text(out.get("sourceDirectiveId"))
    out["originClass"] = coerce_text(out.get("originClass")) or "operator"
    out["visibilityClass"] = coerce_text(out.get("visibilityClass")) or "operator_visible"
    out["originRef"] = coerce_text(out.get("originRef"))
    out["proceduralSchemaId"] = (
        coerce_text(out.get("proceduralSchemaId"))
        or me_anna_procedural_schema_registry.due_task_class_schema_id(task_class)
    )
    out["clarificationPolicy"] = "one_due_time_operator_notice"
    out["createdAt"] = coerce_text(out.get("createdAt")) or now_iso()
    out["lastExecutionAt"] = coerce_text(out.get("lastExecutionAt"))
    out["lastExecutionStatus"] = coerce_text(out.get("lastExecutionStatus"))
    packet_id = coerce_text(out.get("packetId"))
    if not packet_id:
        seed = "|".join([task_class, out["originalPromptText"], out["canonicalIntentSummary"], out["sourceTurnId"], out["sourceDirectiveId"]])
        packet_id = f"ddt-{text_hash(seed)[:12]}" if seed else f"ddt-{uuid.uuid4().hex[:12]}"
    out["packetId"] = packet_id
    if task_class == "deferred_live_turn_due_task":
        live_payload = {
            **payload_obj,
            "taskPromptText": out["taskPromptText"],
            "answerSubjectText": out["answerSubjectText"],
            "originalPromptText": out["originalPromptText"],
            "dueProtocolInstruction": out["dueProtocolInstruction"],
            "scheduledDueTaskContract": out["scheduledDueTaskContract"],
            "taskPromptMode": out["taskPromptMode"],
            "externalReferencePolicy": out["externalReferencePolicy"],
            "allowExternalReference": out["allowExternalReference"],
        }
        out["payload"] = _normalize_live_turn_payload(live_payload)
    else:
        out["payload"] = _normalize_directive_payload(payload_obj)
    return out


def default_due_task_entry() -> dict[str, Any]:
    return {
        "packetId": "",
        "taskClass": "deferred_live_turn_due_task",
        "executionMode": "main_ctl_live_turn",
        "executorKey": "main_ctl_deferred_turn",
        "state": "pending",
        "sessionKey": "",
        "actionId": "",
        "temporalIntentId": "",
        "workflowId": "",
        "workflowRunId": "",
        "clarificationMessageId": "",
        "lastFailureClass": "",
        "lastFailureReason": "",
        "proofRefs": [],
        "summary": "",
        "late": False,
        "lateBySeconds": 0,
        "dueWindowMissed": False,
        "deliveryTimingClass": "",
        "payload": {},
        "originalPromptText": "",
        "canonicalPromptText": "",
        "rawTransportPrompt": "",
        "taskPromptText": "",
        "answerSubjectText": "",
        "dueProtocolInstruction": "",
        "taskPromptMode": "",
        "externalReferencePolicy": "open_external_reference_surface_when_needed",
        "allowExternalReference": False,
        "literalMessageText": "",
        "scheduledDueTaskContract": {},
        "canonicalIntentSummary": "",
        "timezoneBasis": me_anna_outbound_actions.DEFAULT_OUTBOUND_TIMEZONE,
        "laneClass": "",
        "supersessionKey": "",
        "parallelGroupKey": "",
        "sourceSurface": "",
        "messageTimestamp": "",
        "sourceTurnId": "",
        "sourceDirectiveId": "",
        "originClass": "operator",
        "visibilityClass": "operator_visible",
        "originRef": "",
        "proceduralSchemaId": "",
        "clarificationPolicy": "one_due_time_operator_notice",
        "lastExecutionAt": "",
        "lastExecutionStatus": "",
        "createdAt": "",
        "updatedAt": "",
    }


def normalize_due_task_entry(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    packet = normalize_due_task_packet(
        {
            "packetId": payload.get("packetId"),
            "taskClass": payload.get("taskClass"),
            "executionMode": payload.get("executionMode"),
            "executorKey": payload.get("executorKey"),
            "originalPromptText": payload.get("originalPromptText"),
            "canonicalPromptText": payload.get("canonicalPromptText"),
            "rawTransportPrompt": payload.get("rawTransportPrompt"),
            "taskPromptText": payload.get("taskPromptText"),
            "answerSubjectText": payload.get("answerSubjectText"),
            "dueProtocolInstruction": payload.get("dueProtocolInstruction"),
            "taskPromptMode": payload.get("taskPromptMode"),
            "externalReferencePolicy": payload.get("externalReferencePolicy"),
            "allowExternalReference": payload.get("allowExternalReference"),
            "literalMessageText": payload.get("literalMessageText"),
            "scheduledDueTaskContract": payload.get("scheduledDueTaskContract"),
            "canonicalIntentSummary": payload.get("canonicalIntentSummary"),
            "timezoneBasis": payload.get("timezoneBasis"),
            "laneClass": payload.get("laneClass"),
            "supersessionKey": payload.get("supersessionKey"),
            "parallelGroupKey": payload.get("parallelGroupKey"),
            "sourceSurface": payload.get("sourceSurface"),
            "messageTimestamp": payload.get("messageTimestamp"),
            "sourceTurnId": payload.get("sourceTurnId"),
            "sourceDirectiveId": payload.get("sourceDirectiveId"),
            "originClass": payload.get("originClass"),
            "visibilityClass": payload.get("visibilityClass"),
            "originRef": payload.get("originRef"),
            "clarificationPolicy": payload.get("clarificationPolicy"),
            "createdAt": payload.get("createdAt"),
            "lastExecutionAt": payload.get("lastExecutionAt"),
            "lastExecutionStatus": payload.get("lastExecutionStatus"),
            "payload": payload.get("payload"),
        }
    )
    out = {**default_due_task_entry(), **payload}
    state = coerce_text(out.get("state"))
    if state not in DUE_TASK_STATES:
        state = "pending"
    out["state"] = state
    out["packetId"] = packet["packetId"]
    out["taskClass"] = packet["taskClass"]
    out["executionMode"] = packet["executionMode"]
    out["executorKey"] = packet["executorKey"]
    out["payload"] = packet["payload"]
    out["originalPromptText"] = packet["originalPromptText"]
    out["canonicalPromptText"] = packet["canonicalPromptText"]
    out["rawTransportPrompt"] = packet["rawTransportPrompt"]
    out["taskPromptText"] = packet.get("taskPromptText", "")
    out["answerSubjectText"] = packet.get("answerSubjectText", "")
    out["dueProtocolInstruction"] = packet.get("dueProtocolInstruction", "")
    out["taskPromptMode"] = packet.get("taskPromptMode", "")
    out["externalReferencePolicy"] = packet.get("externalReferencePolicy", "")
    out["allowExternalReference"] = bool(packet.get("allowExternalReference"))
    out["literalMessageText"] = packet.get("literalMessageText", "")
    out["scheduledDueTaskContract"] = packet.get("scheduledDueTaskContract") if isinstance(packet.get("scheduledDueTaskContract"), dict) else {}
    out["canonicalIntentSummary"] = packet["canonicalIntentSummary"]
    out["timezoneBasis"] = packet["timezoneBasis"]
    out["laneClass"] = packet["laneClass"]
    out["supersessionKey"] = packet["supersessionKey"]
    out["parallelGroupKey"] = packet["parallelGroupKey"]
    out["sourceSurface"] = packet["sourceSurface"]
    out["messageTimestamp"] = packet["messageTimestamp"]
    out["sourceTurnId"] = packet["sourceTurnId"]
    out["sourceDirectiveId"] = packet["sourceDirectiveId"]
    out["originClass"] = packet["originClass"]
    out["visibilityClass"] = packet["visibilityClass"]
    out["originRef"] = packet["originRef"]
    out["proceduralSchemaId"] = (
        coerce_text(out.get("proceduralSchemaId"))
        or coerce_text(packet.get("proceduralSchemaId"))
        or me_anna_procedural_schema_registry.due_task_class_schema_id(packet.get("taskClass"))
    )
    out["clarificationPolicy"] = packet["clarificationPolicy"]
    out["lastExecutionAt"] = coerce_text(payload.get("lastExecutionAt")) or packet["lastExecutionAt"]
    out["lastExecutionStatus"] = coerce_text(payload.get("lastExecutionStatus")) or packet["lastExecutionStatus"]
    out["sessionKey"] = coerce_text(out.get("sessionKey"))
    out["actionId"] = coerce_text(out.get("actionId"))
    out["temporalIntentId"] = coerce_text(out.get("temporalIntentId"))
    out["workflowId"] = coerce_text(out.get("workflowId"))
    out["workflowRunId"] = coerce_text(out.get("workflowRunId"))
    out["clarificationMessageId"] = coerce_text(out.get("clarificationMessageId"))
    out["lastFailureClass"] = coerce_text(out.get("lastFailureClass"))
    out["lastFailureReason"] = normalize_preview(out.get("lastFailureReason"), 220)
    out["proofRefs"] = dedupe_strings(coerce_string_list(out.get("proofRefs"), max_items=16), max_items=16)
    out["summary"] = normalize_preview(out.get("summary"), 220) or packet["canonicalIntentSummary"] or packet["originalPromptText"]
    out["late"] = bool(payload.get("late"))
    out["lateBySeconds"] = max(0, int(float(payload.get("lateBySeconds") or 0)))
    out["dueWindowMissed"] = bool(payload.get("dueWindowMissed"))
    out["deliveryTimingClass"] = coerce_text(payload.get("deliveryTimingClass"))
    out["createdAt"] = coerce_text(out.get("createdAt")) or packet["createdAt"] or now_iso()
    out["updatedAt"] = coerce_text(out.get("updatedAt")) or now_iso()
    return out


def due_task_entry_sort_key(entry: dict[str, Any]) -> tuple[datetime, int, str]:
    item = entry if isinstance(entry, dict) else {}
    return (
        parse_iso(item.get("updatedAt")) or parse_iso(item.get("createdAt")) or datetime.fromtimestamp(0, tz=timezone.utc),
        1 if coerce_text(item.get("state")) in {"pending", "scheduled", "executing"} else 0,
        coerce_text(item.get("packetId")),
    )


def dedupe_entries(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in sorted(entries, key=due_task_entry_sort_key, reverse=True):
        normalized = normalize_due_task_entry(item)
        packet_id = coerce_text(normalized.get("packetId"))
        if not packet_id or packet_id in seen:
            continue
        seen.add(packet_id)
        out.append(normalized)
    return out


def prune_entries(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    active = [item for item in entries if coerce_text(item.get("state")) in {"pending", "scheduled", "executing"}]
    recent_completed = [item for item in entries if coerce_text(item.get("state")) == "completed"][:RECENT_COMPLETED_KEEP]
    recent_terminal = [item for item in entries if coerce_text(item.get("state")) in {"clarification_sent", "failed", "cancelled", "superseded"}][:RECENT_TERMINAL_KEEP]
    pruned = dedupe_entries([*active, *recent_completed, *recent_terminal])
    pruned.sort(key=due_task_entry_sort_key, reverse=True)
    return pruned


def default_due_task_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_deferred_due_task_state_v1",
        "available": True,
        "entries": [],
        "summary": "No deferred due tasks are tracked.",
        "statePath": str(DUE_TASK_STATE_REL),
        "eventsPath": str(DUE_TASK_EVENTS_REL),
        "lastUpdatedAt": "",
    }


def normalize_due_task_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    entries = [
        normalize_due_task_entry(item)
        for item in (payload.get("entries") if isinstance(payload.get("entries"), list) else [])
        if isinstance(item, dict)
    ]
    entries = prune_entries(entries)
    active_count = len([item for item in entries if coerce_text(item.get("state")) in {"pending", "scheduled", "executing"}])
    return {
        "kind": "me_anna_deferred_due_task_state_v1",
        "available": True,
        "entries": entries,
        "summary": normalize_preview(payload.get("summary"), 220)
        or (f"Deferred due-task registry tracks {active_count} active packet(s)." if active_count else "No deferred due tasks are tracked."),
        "statePath": str(DUE_TASK_STATE_REL),
        "eventsPath": str(DUE_TASK_EVENTS_REL),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")) or now_iso(),
    }


def load_due_task_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_due_task_state(read_json(workspace / DUE_TASK_STATE_REL, {}))


def write_due_task_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_due_task_state(payload)
    write_json_file(workspace / DUE_TASK_STATE_REL, normalized)
    return normalized


def append_due_task_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventType": coerce_text((payload or {}).get("eventType")) or "deferred_due_task_event",
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        "packetId": coerce_text((payload or {}).get("packetId")),
        "taskClass": coerce_text((payload or {}).get("taskClass")),
        "state": coerce_text((payload or {}).get("state")),
        "actionId": coerce_text((payload or {}).get("actionId")),
        "temporalIntentId": coerce_text((payload or {}).get("temporalIntentId")),
        "workflowId": coerce_text((payload or {}).get("workflowId")),
        "workflowRunId": coerce_text((payload or {}).get("workflowRunId")),
        "clarificationMessageId": coerce_text((payload or {}).get("clarificationMessageId")),
        "summary": normalize_preview((payload or {}).get("summary"), 220),
        "sourceRef": coerce_text((payload or {}).get("sourceRef")),
    }
    append_jsonl(workspace / DUE_TASK_EVENTS_REL, event)
    try:
        me_anna_spacetime_journal.append_spacetime_event(
            workspace,
            {
                "stream": "deferred_task",
                "event_type": event["eventType"],
                "occurred_at": event["createdAt"],
                "recorded_at": now_iso(),
                "lane": "main_lane",
                "organ_key": "main_lane",
                "action_id": event["actionId"],
                "temporal_intent_id": event["temporalIntentId"],
                "workflow_id": event["workflowId"],
                "workflow_run_id": event["workflowRunId"],
                "operator_message_id": event["clarificationMessageId"],
                "source_ref": event["sourceRef"],
                "summary": event["summary"],
                "payload_json": event,
            },
        )
    except Exception:
        pass
    return event


def _upsert_entry(workspace: pathlib.Path, entry: dict[str, Any], *, event_type: str, source_ref: str) -> dict[str, Any]:
    state = load_due_task_state(workspace)
    entries = state.get("entries") if isinstance(state.get("entries"), list) else []
    normalized = normalize_due_task_entry(entry)
    updated_entries = [normalized, *[item for item in entries if coerce_text(item.get("packetId")) != coerce_text(normalized.get("packetId"))]]
    written = write_due_task_state(workspace, {**state, "entries": updated_entries, "lastUpdatedAt": now_iso()})
    append_due_task_event(
        workspace,
        {
            "eventType": event_type,
            "packetId": coerce_text(normalized.get("packetId")),
            "taskClass": coerce_text(normalized.get("taskClass")),
            "state": coerce_text(normalized.get("state")),
            "actionId": coerce_text(normalized.get("actionId")),
            "temporalIntentId": coerce_text(normalized.get("temporalIntentId")),
            "workflowId": coerce_text(normalized.get("workflowId")),
            "workflowRunId": coerce_text(normalized.get("workflowRunId")),
            "clarificationMessageId": coerce_text(normalized.get("clarificationMessageId")),
            "summary": normalize_preview(normalized.get("summary"), 220),
            "sourceRef": source_ref,
        },
    )
    return next(
        (
            item
            for item in (written.get("entries") if isinstance(written.get("entries"), list) else [])
            if isinstance(item, dict) and coerce_text(item.get("packetId")) == coerce_text(normalized.get("packetId"))
        ),
        normalized,
    )


def build_message_due_task_packet_from_action(action: dict[str, Any]) -> dict[str, Any]:
    current = me_anna_outbound_actions.normalize_action_record(action if isinstance(action, dict) else {})
    v1 = me_anna_outbound_actions.deferred_task_packet_for_action(current)
    task_class = coerce_text(v1.get("taskClass")) or "deferred_live_turn_due_task"
    if task_class not in TASK_CLASSES:
        task_class = "deferred_live_turn_due_task"
    execution_mode = (
        "main_ctl_live_turn"
        if task_class == "deferred_live_turn_due_task"
        else "deterministic_controller_executor"
    )
    executor_key = (
        "main_ctl_deferred_turn"
        if task_class == "deferred_live_turn_due_task"
        else "directive_state_write"
    )
    if task_class == "deferred_live_turn_due_task":
        payload = {
            "taskPromptText": coerce_text(v1.get("taskPromptText"))
            or coerce_text(v1.get("canonicalPromptText"))
            or coerce_text(current.get("canonicalPromptText"))
            or coerce_text(current.get("summary")),
            "answerSubjectText": coerce_text(v1.get("answerSubjectText")),
            "originalPromptText": coerce_text(v1.get("originalPromptText")) or coerce_text(current.get("summary")),
            "dueProtocolInstruction": coerce_text(v1.get("dueProtocolInstruction")),
            "scheduledDueTaskContract": v1.get("scheduledDueTaskContract") if isinstance(v1.get("scheduledDueTaskContract"), dict) else {},
            "taskPromptMode": coerce_text(v1.get("taskPromptMode")) or "fresh_main_ctl_due_turn",
            "externalReferencePolicy": coerce_text(v1.get("externalReferencePolicy")) or "open_external_reference_surface_when_needed",
            "allowExternalReference": bool(v1.get("allowExternalReference")),
            "executorLane": "main_ctl_live_turn",
        }
    else:
        payload = _normalize_directive_payload(v1.get("payload") if isinstance(v1.get("payload"), dict) else {})
    return normalize_due_task_packet(
        {
            "packetId": coerce_text(v1.get("packetId")),
            "taskClass": task_class,
            "executionMode": execution_mode,
            "executorKey": executor_key,
            "originalPromptText": coerce_text(v1.get("originalPromptText")) or coerce_text(current.get("summary")),
            "canonicalPromptText": coerce_text(v1.get("canonicalPromptText")) or coerce_text(current.get("canonicalPromptText")),
            "rawTransportPrompt": coerce_text(v1.get("rawTransportPrompt")) or coerce_text(current.get("rawTransportPrompt")),
            "canonicalIntentSummary": coerce_text(v1.get("canonicalIntentSummary")) or coerce_text(current.get("summary")),
            "taskPromptText": coerce_text(v1.get("taskPromptText")) or coerce_text(payload.get("taskPromptText")),
            "answerSubjectText": coerce_text(v1.get("answerSubjectText")) or coerce_text(payload.get("answerSubjectText")),
            "dueProtocolInstruction": coerce_text(v1.get("dueProtocolInstruction")) or coerce_text(payload.get("dueProtocolInstruction")),
            "taskPromptMode": coerce_text(v1.get("taskPromptMode")) or coerce_text(payload.get("taskPromptMode")),
            "externalReferencePolicy": coerce_text(v1.get("externalReferencePolicy")) or coerce_text(payload.get("externalReferencePolicy")),
            "allowExternalReference": bool(v1.get("allowExternalReference")) or bool(payload.get("allowExternalReference")),
            "literalMessageText": coerce_text(v1.get("literalMessageText")) or coerce_text(payload.get("literalMessageText")),
            "scheduledDueTaskContract": v1.get("scheduledDueTaskContract") if isinstance(v1.get("scheduledDueTaskContract"), dict) else {},
            "late": bool(current.get("late")),
            "lateBySeconds": max(0, int(current.get("lateBySeconds") or 0)),
            "dueWindowMissed": bool(current.get("dueWindowMissed")),
            "deliveryTimingClass": coerce_text(current.get("deliveryTimingClass")),
            "timezoneBasis": coerce_text(v1.get("timezoneBasis")) or me_anna_outbound_actions.DEFAULT_OUTBOUND_TIMEZONE,
            "laneClass": coerce_text(v1.get("laneClass")) or coerce_text(current.get("laneClass")),
            "supersessionKey": coerce_text(v1.get("supersessionKey")) or coerce_text(current.get("supersessionKey")),
            "parallelGroupKey": coerce_text(v1.get("parallelGroupKey")) or coerce_text(current.get("parallelGroupKey")),
            "sourceSurface": coerce_text(v1.get("sourceSurface")) or coerce_text(current.get("sourceSurface")),
            "messageTimestamp": coerce_text(v1.get("messageTimestamp")) or coerce_text(current.get("messageTimestamp")),
            "sourceTurnId": coerce_text(v1.get("sourceTurnId")) or coerce_text(current.get("sourceTurnId")),
            "sourceDirectiveId": coerce_text(v1.get("sourceDirectiveId")) or coerce_text(current.get("sourceDirectiveId")),
            "originClass": coerce_text(v1.get("originClass")) or coerce_text(current.get("originClass")) or "operator",
            "visibilityClass": coerce_text(v1.get("visibilityClass")) or coerce_text(current.get("visibilityClass")) or "operator_visible",
            "originRef": coerce_text(v1.get("originRef")) or coerce_text(current.get("originRef")),
            "clarificationPolicy": "one_due_time_operator_notice",
            "createdAt": coerce_text(v1.get("createdAt")) or coerce_text(current.get("createdAt")),
            "lastExecutionAt": coerce_text(v1.get("lastRealizationAt")),
            "lastExecutionStatus": coerce_text(v1.get("lastRealizationStatus")),
            "payload": payload,
        }
    )


def entry_state_from_message_action(action: dict[str, Any], temporal_intent: dict[str, Any] | None = None) -> str:
    current = me_anna_outbound_actions.normalize_action_record(action if isinstance(action, dict) else {})
    intent = temporal_intent if isinstance(temporal_intent, dict) else {}
    action_state = coerce_text(current.get("state"))
    intent_state = coerce_text(intent.get("state"))
    if action_state == "sent" or intent_state == "dispatched":
        return "completed"
    if action_state in {"failed", "expired"} or intent_state in {"failed", "expired"}:
        return "failed"
    if action_state == "cancelled" or intent_state in {"cancelled", "superseded"}:
        return "cancelled"
    if action_state == "queued" or any(
        isinstance(slot, dict) and (coerce_text(slot.get("operatorMessageId")) or coerce_text(slot.get("deliveryQueueId")))
        for slot in (current.get("dispatchSchedule") if isinstance(current.get("dispatchSchedule"), list) else [])
    ):
        return "executing"
    return "scheduled"


def sync_message_due_task_from_action(
    workspace: pathlib.Path,
    action: dict[str, Any],
    temporal_intent: dict[str, Any] | None = None,
    *,
    source_ref: str,
) -> dict[str, Any]:
    current = me_anna_outbound_actions.normalize_action_record(action if isinstance(action, dict) else {})
    packet = build_message_due_task_packet_from_action(current)
    intent = temporal_intent if isinstance(temporal_intent, dict) else {}
    proof_refs = dedupe_strings(
        [
            coerce_text(current.get("proofPath")),
            *[
                coerce_text(slot.get("proofPath"))
                for slot in (current.get("dispatchSchedule") if isinstance(current.get("dispatchSchedule"), list) else [])
                if isinstance(slot, dict)
            ],
        ],
        max_items=16,
    )
    entry = {
        "packetId": coerce_text(packet.get("packetId")),
        "taskClass": coerce_text(packet.get("taskClass")) or "deferred_live_turn_due_task",
        "executionMode": coerce_text(packet.get("executionMode")) or "main_ctl_live_turn",
        "executorKey": coerce_text(packet.get("executorKey")) or "main_ctl_deferred_turn",
        "state": entry_state_from_message_action(current, intent),
        "sessionKey": coerce_text(current.get("sessionKey")),
        "actionId": coerce_text(current.get("actionId")),
        "temporalIntentId": coerce_text(intent.get("temporalIntentId")) or f"ti-{coerce_text(current.get('actionId'))}",
        "workflowId": coerce_text(intent.get("temporalWorkflowId")),
        "workflowRunId": coerce_text(intent.get("temporalRunId")),
        "clarificationMessageId": "",
        "lastFailureClass": coerce_text(current.get("blockedReason")) if coerce_text(current.get("state")) in {"failed", "expired"} else "",
        "lastFailureReason": coerce_text(current.get("blockedReason")) if coerce_text(current.get("state")) in {"failed", "expired"} else "",
        "proofRefs": proof_refs,
        "summary": coerce_text(packet.get("canonicalIntentSummary")) or coerce_text(current.get("summary")),
        "late": bool(current.get("late")),
        "lateBySeconds": max(0, int(current.get("lateBySeconds") or 0)),
        "dueWindowMissed": bool(current.get("dueWindowMissed")),
        "deliveryTimingClass": coerce_text(current.get("deliveryTimingClass")),
        "payload": packet.get("payload"),
        "originalPromptText": packet.get("originalPromptText"),
        "canonicalPromptText": packet.get("canonicalPromptText"),
        "rawTransportPrompt": packet.get("rawTransportPrompt"),
        "taskPromptText": packet.get("taskPromptText"),
        "answerSubjectText": packet.get("answerSubjectText"),
        "dueProtocolInstruction": packet.get("dueProtocolInstruction"),
        "taskPromptMode": packet.get("taskPromptMode"),
        "externalReferencePolicy": packet.get("externalReferencePolicy"),
        "allowExternalReference": packet.get("allowExternalReference"),
        "literalMessageText": packet.get("literalMessageText"),
        "scheduledDueTaskContract": packet.get("scheduledDueTaskContract") if isinstance(packet.get("scheduledDueTaskContract"), dict) else {},
        "canonicalIntentSummary": packet.get("canonicalIntentSummary"),
        "timezoneBasis": packet.get("timezoneBasis"),
        "laneClass": packet.get("laneClass"),
        "supersessionKey": packet.get("supersessionKey"),
        "parallelGroupKey": packet.get("parallelGroupKey"),
        "sourceSurface": packet.get("sourceSurface"),
        "messageTimestamp": packet.get("messageTimestamp"),
        "sourceTurnId": packet.get("sourceTurnId"),
        "sourceDirectiveId": packet.get("sourceDirectiveId"),
        "originClass": packet.get("originClass"),
        "visibilityClass": packet.get("visibilityClass"),
        "originRef": packet.get("originRef"),
        "clarificationPolicy": packet.get("clarificationPolicy"),
        "lastExecutionAt": packet.get("lastExecutionAt"),
        "lastExecutionStatus": packet.get("lastExecutionStatus"),
        "createdAt": packet.get("createdAt"),
        "updatedAt": now_iso(),
    }
    return _upsert_entry(workspace, entry, event_type="due_task_synced_from_outbound_action", source_ref=source_ref or coerce_text(current.get("actionId")))


def build_directive_due_task_packet(
    *,
    prompt: str,
    proposal: dict[str, Any],
    normalizedDirectiveCandidate: dict[str, Any],
) -> dict[str, Any]:
    candidate = normalizedDirectiveCandidate if isinstance(normalizedDirectiveCandidate, dict) else {}
    seed = "|".join(
        [
            coerce_text(candidate.get("directiveId")),
            coerce_text(candidate.get("domain")),
            coerce_text(candidate.get("subjectKey")),
            coerce_text(candidate.get("canonicalRestatement")),
            coerce_text(candidate.get("sourceTurnId")),
        ]
    )
    return normalize_due_task_packet(
        {
            "packetId": f"ddt-{text_hash(seed)[:12]}",
            "taskClass": "directive_state_write_due_task",
            "executionMode": "deterministic_controller_executor",
            "executorKey": "directive_state_write",
            "originalPromptText": prompt,
            "canonicalIntentSummary": coerce_text(candidate.get("canonicalRestatement")) or coerce_text(candidate.get("summary")) or normalize_preview(prompt, 220),
            "timezoneBasis": me_anna_outbound_actions.DEFAULT_OUTBOUND_TIMEZONE,
            "sourceTurnId": coerce_text(candidate.get("sourceTurnId")),
            "sourceDirectiveId": coerce_text(candidate.get("sourceDirectiveId")) or coerce_text(candidate.get("directiveId")),
            "clarificationPolicy": "one_due_time_operator_notice",
            "createdAt": coerce_text(candidate.get("createdAt")) or now_iso(),
            "payload": {
                "directiveDomain": coerce_text(candidate.get("domain")),
                "directiveSubjectKey": coerce_text(candidate.get("subjectKey")),
                "directiveInstructionText": coerce_text(candidate.get("rawInstruction")) or normalize_preview(prompt, 400),
                "directiveDurationKind": coerce_text(candidate.get("durationKind")) or "unknown",
                "directiveExpiresAt": coerce_text(candidate.get("expiresAt")),
                "normalizedDirectiveCandidate": candidate,
                "executorLane": "deterministic_controller_executor",
                "proposal": proposal if isinstance(proposal, dict) else {},
            },
        }
    )


def sync_due_task_packet(
    workspace: pathlib.Path,
    packet: dict[str, Any],
    *,
    state: str,
    session_key: str,
    summary: str,
    action_id: str = "",
    temporal_intent_id: str = "",
    workflow_id: str = "",
    workflow_run_id: str = "",
    proof_refs: list[str] | None = None,
    clarification_message_id: str = "",
    last_failure_class: str = "",
    last_failure_reason: str = "",
    source_ref: str = "",
) -> dict[str, Any]:
    normalized_packet = normalize_due_task_packet(packet)
    entry = {
        "packetId": coerce_text(normalized_packet.get("packetId")),
        "taskClass": coerce_text(normalized_packet.get("taskClass")),
        "executionMode": coerce_text(normalized_packet.get("executionMode")),
        "executorKey": coerce_text(normalized_packet.get("executorKey")),
        "state": state,
        "sessionKey": session_key,
        "actionId": action_id,
        "temporalIntentId": temporal_intent_id,
        "workflowId": workflow_id,
        "workflowRunId": workflow_run_id,
        "clarificationMessageId": clarification_message_id,
        "lastFailureClass": last_failure_class,
        "lastFailureReason": last_failure_reason,
        "proofRefs": proof_refs or [],
        "summary": summary,
        "late": bool(normalized_packet.get("late")),
        "lateBySeconds": max(0, int(normalized_packet.get("lateBySeconds") or 0)),
        "dueWindowMissed": bool(normalized_packet.get("dueWindowMissed")),
        "deliveryTimingClass": coerce_text(normalized_packet.get("deliveryTimingClass")),
        "payload": normalized_packet.get("payload"),
        "originalPromptText": normalized_packet.get("originalPromptText"),
        "canonicalPromptText": normalized_packet.get("canonicalPromptText"),
        "rawTransportPrompt": normalized_packet.get("rawTransportPrompt"),
        "taskPromptText": normalized_packet.get("taskPromptText"),
        "answerSubjectText": normalized_packet.get("answerSubjectText"),
        "dueProtocolInstruction": normalized_packet.get("dueProtocolInstruction"),
        "taskPromptMode": normalized_packet.get("taskPromptMode"),
        "externalReferencePolicy": normalized_packet.get("externalReferencePolicy"),
        "allowExternalReference": normalized_packet.get("allowExternalReference"),
        "literalMessageText": normalized_packet.get("literalMessageText"),
        "scheduledDueTaskContract": normalized_packet.get("scheduledDueTaskContract") if isinstance(normalized_packet.get("scheduledDueTaskContract"), dict) else {},
        "canonicalIntentSummary": normalized_packet.get("canonicalIntentSummary"),
        "timezoneBasis": normalized_packet.get("timezoneBasis"),
        "sourceTurnId": normalized_packet.get("sourceTurnId"),
        "sourceDirectiveId": normalized_packet.get("sourceDirectiveId"),
        "clarificationPolicy": normalized_packet.get("clarificationPolicy"),
        "lastExecutionAt": normalized_packet.get("lastExecutionAt"),
        "lastExecutionStatus": normalized_packet.get("lastExecutionStatus"),
        "createdAt": normalized_packet.get("createdAt"),
        "updatedAt": now_iso(),
    }
    return _upsert_entry(workspace, entry, event_type="due_task_packet_synced", source_ref=source_ref or coerce_text(normalized_packet.get("packetId")))


def update_due_task_entry(
    workspace: pathlib.Path,
    packet_id: str,
    *,
    state: str | None = None,
    workflow_id: str | None = None,
    workflow_run_id: str | None = None,
    clarification_message_id: str | None = None,
    last_failure_class: str | None = None,
    last_failure_reason: str | None = None,
    proof_refs: list[str] | None = None,
    last_execution_at: str | None = None,
    last_execution_status: str | None = None,
    source_ref: str = "",
    event_type: str = "due_task_updated",
) -> dict[str, Any]:
    current_state = load_due_task_state(workspace)
    entries = current_state.get("entries") if isinstance(current_state.get("entries"), list) else []
    updated_entry: dict[str, Any] = {}
    new_entries: list[dict[str, Any]] = []
    for item in entries:
        normalized = normalize_due_task_entry(item)
        if coerce_text(normalized.get("packetId")) != coerce_text(packet_id):
            new_entries.append(normalized)
            continue
        if state is not None:
            normalized["state"] = coerce_text(state)
        if workflow_id is not None:
            normalized["workflowId"] = coerce_text(workflow_id)
        if workflow_run_id is not None:
            normalized["workflowRunId"] = coerce_text(workflow_run_id)
        if clarification_message_id is not None:
            normalized["clarificationMessageId"] = coerce_text(clarification_message_id)
        if last_failure_class is not None:
            normalized["lastFailureClass"] = coerce_text(last_failure_class)
        if last_failure_reason is not None:
            normalized["lastFailureReason"] = normalize_preview(last_failure_reason, 220)
        if proof_refs is not None:
            normalized["proofRefs"] = dedupe_strings(proof_refs, max_items=16)
        if last_execution_at is not None:
            normalized["lastExecutionAt"] = coerce_text(last_execution_at)
        if last_execution_status is not None:
            normalized["lastExecutionStatus"] = coerce_text(last_execution_status)
        normalized["updatedAt"] = now_iso()
        updated_entry = normalized
        new_entries.append(normalized)
    if not updated_entry:
        return {}
    written = write_due_task_state(workspace, {**current_state, "entries": new_entries, "lastUpdatedAt": now_iso()})
    append_due_task_event(
        workspace,
        {
            "eventType": event_type,
            "packetId": coerce_text(updated_entry.get("packetId")),
            "taskClass": coerce_text(updated_entry.get("taskClass")),
            "state": coerce_text(updated_entry.get("state")),
            "actionId": coerce_text(updated_entry.get("actionId")),
            "temporalIntentId": coerce_text(updated_entry.get("temporalIntentId")),
            "workflowId": coerce_text(updated_entry.get("workflowId")),
            "workflowRunId": coerce_text(updated_entry.get("workflowRunId")),
            "clarificationMessageId": coerce_text(updated_entry.get("clarificationMessageId")),
            "summary": normalize_preview(updated_entry.get("summary"), 220),
            "sourceRef": source_ref or coerce_text(updated_entry.get("packetId")),
        },
    )
    return next(
        (
            item
            for item in (written.get("entries") if isinstance(written.get("entries"), list) else [])
            if isinstance(item, dict) and coerce_text(item.get("packetId")) == coerce_text(packet_id)
        ),
        updated_entry,
    )


def review_due_task_state(state: dict[str, Any], payload: dict[str, Any] | None = None) -> dict[str, Any]:
    current_state = normalize_due_task_state(state)
    item = payload if isinstance(payload, dict) else {}
    entries = current_state.get("entries") if isinstance(current_state.get("entries"), list) else []
    include_synthetic = bool(item.get("includeSynthetic"))
    entries = filter_visible_entries(entries, include_synthetic=include_synthetic)
    filtered = []
    limit = max(1, min(200, int(item.get("limit") or 50)))
    for entry in entries:
        normalized = normalize_due_task_entry(entry)
        if not visible_in_normal_surfaces(normalized.get("originClass"), normalized.get("visibilityClass"), include_synthetic=include_synthetic):
            continue
        if coerce_text(item.get("packetId")) and coerce_text(normalized.get("packetId")) != coerce_text(item.get("packetId")):
            continue
        if coerce_text(item.get("sessionKey")) and coerce_text(normalized.get("sessionKey")) != coerce_text(item.get("sessionKey")):
            continue
        if coerce_text(item.get("actionId")) and coerce_text(normalized.get("actionId")) != coerce_text(item.get("actionId")):
            continue
        if coerce_text(item.get("temporalIntentId")) and coerce_text(normalized.get("temporalIntentId")) != coerce_text(item.get("temporalIntentId")):
            continue
        if coerce_text(item.get("workflowId")) and coerce_text(normalized.get("workflowId")) != coerce_text(item.get("workflowId")):
            continue
        if coerce_text(item.get("taskClass")) and coerce_text(normalized.get("taskClass")) != coerce_text(item.get("taskClass")):
            continue
        if coerce_text(item.get("executorKey")) and coerce_text(normalized.get("executorKey")) != coerce_text(item.get("executorKey")):
            continue
        if coerce_text(item.get("state")) and coerce_text(normalized.get("state")) != coerce_text(item.get("state")):
            continue
        filtered.append(normalized)
        if len(filtered) >= limit:
            break
    return {
        "available": True,
        "entries": filtered,
        "summary": current_state.get("summary"),
    }


def build_runtime_state(workspace: pathlib.Path) -> dict[str, Any]:
    state = load_due_task_state(workspace)
    entries = filter_visible_entries(
        state.get("entries") if isinstance(state.get("entries"), list) else [],
        include_synthetic=False,
    )
    active = [
        item
        for item in entries
        if isinstance(item, dict)
        and coerce_text(item.get("state")) in {"pending", "scheduled", "executing"}
    ]
    return {
        "deferredDueTaskState": {**state, "entries": entries},
        "deferredDueTaskSummary": normalize_preview(
            f"Deferred due-task registry tracks {len(active)} active packet(s)." if active else "No deferred due tasks are tracked.",
            220,
        ),
    }
