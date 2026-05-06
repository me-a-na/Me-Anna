#!/usr/bin/env python3
"""Controller-owned temporal law state for ME-ANNA."""

from __future__ import annotations

import json
import os
import pathlib
import re
import sqlite3
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import me_anna_due_tasks
import me_anna_outbound_actions
import me_anna_visibility_contract


TIME_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "time-state.json"
TEMPORAL_INTENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "temporal-intents.json"
TEMPORAL_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "temporal-events.jsonl"
TEMPORAL_INDEX_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "temporal-index.json"
TEMPORAL_LAW_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "temporal-law-state.json"
TEMPORAL_SIGNALS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "temporal-signals.json"
TEMPORAL_AWARENESS_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "temporal-awareness-state.json"
TEMPORAL_AWARENESS_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "temporal-awareness-events.jsonl"
TEMPORAL_MIRROR_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "temporal-mirror-state.json"
TEMPORAL_OVERDUE_RESOLUTION_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "temporal-overdue-resolution-state.json"
TEMPORAL_OVERDUE_RESOLUTION_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "temporal-overdue-resolution-events.jsonl"
DB_REL = pathlib.Path("brain") / "_state" / "brain.db"

DEFAULT_TIMEZONE = "Europe/Bucharest"
TEMPORAL_RECONCILE_PLAN_ID = "temporal_intent_reconcile"
TEMPORAL_RECONCILE_KIND = "temporal_intent_reconcile"
TEMPORAL_RECONCILE_PRIORITY = 128
TEMPORAL_RECONCILE_PAYLOAD = {"v": 1, "mode": "read_only", "dispatchTimeoutSeconds": 900, "deliverAfterQueue": True}

INTENT_STATES = (
    "pending",
    "scheduled",
    "due",
    "queued",
    "dispatched",
    "partially_dispatched",
    "blocked_for_approval",
    "blocked_for_capability",
    "failed",
    "expired",
    "cancelled",
    "superseded",
)
TERMINAL_STATES = {"dispatched", "failed", "expired", "cancelled", "superseded"}
SIGNAL_STATUSES = ("inactive", "active", "blocked", "stale")
TEMPORAL_INTENT_RECENT_DISPATCHED_KEEP = 12
TEMPORAL_INTENT_RECENT_TERMINAL_KEEP = 24
TEMPORAL_INTENT_RECENT_EXPIRED_OPERATOR_CONTACT_KEEP = 8
INTENT_STATE_PRIORITY = {
    "dispatched": 9,
    "partially_dispatched": 8,
    "queued": 7,
    "due": 6,
    "scheduled": 5,
    "pending": 4,
    "blocked_for_approval": 3,
    "blocked_for_capability": 3,
    "failed": 2,
    "expired": 2,
    "cancelled": 1,
    "superseded": 1,
}


def now_dt() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def now_iso() -> str:
    return now_dt().isoformat().replace("+00:00", "Z")


def monotonic_ms() -> int:
    return int(time.monotonic() * 1000)


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_origin_class(value: Any, default: str = "operator") -> str:
    return me_anna_visibility_contract.normalize_origin_class(value, default)


def normalize_visibility_class(value: Any, default: str = "operator_visible") -> str:
    return me_anna_visibility_contract.normalize_visibility_class(value, default)


def normalize_origin_ref(value: Any) -> str:
    return me_anna_visibility_contract.normalize_origin_ref(value)


def visible_in_normal_surfaces(origin_class: Any, visibility_class: Any, *, include_synthetic: bool = False) -> bool:
    return me_anna_visibility_contract.visible_in_normal_surfaces(
        origin_class,
        visibility_class,
        include_synthetic=include_synthetic,
    )


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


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


def text_hash(text: str) -> str:
    import hashlib

    return hashlib.sha1(coerce_text(text).encode("utf-8", "ignore")).hexdigest()[:12]


def guess_timezone_name() -> str:
    env_name = coerce_text(os.environ.get("BODY_OUTPUT_TIMEZONE"))
    if env_name:
        return env_name
    return DEFAULT_TIMEZONE


def default_time_state() -> dict[str, Any]:
    return {
        "kind": "time_state",
        "available": False,
        "wallTimeIso": "",
        "unixTimeMs": 0,
        "monotonicMs": 0,
        "timezone": DEFAULT_TIMEZONE,
        "source": "system_clock",
        "syncStatus": "unknown",
        "clockConfidence": "low",
        "lastSyncAt": "",
        "summary": "",
        "statePath": str(TIME_STATE_REL),
        "lastUpdatedAt": "",
    }


def build_time_state() -> dict[str, Any]:
    current = now_dt()
    tz_name = guess_timezone_name()
    return {
        "kind": "time_state",
        "available": True,
        "wallTimeIso": current.isoformat().replace("+00:00", "Z"),
        "unixTimeMs": int(current.timestamp() * 1000),
        "monotonicMs": monotonic_ms(),
        "timezone": tz_name,
        "source": "system_clock",
        "syncStatus": "ok",
        "clockConfidence": "high",
        "lastSyncAt": current.isoformat().replace("+00:00", "Z"),
        "summary": f"Controller time truth is available from system_clock in {tz_name}.",
        "statePath": str(TIME_STATE_REL),
        "lastUpdatedAt": current.isoformat().replace("+00:00", "Z"),
    }


def default_temporal_awareness_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_temporal_awareness_state_v1",
        "available": False,
        "nowUtcIso": "",
        "nowLocalIso": "",
        "timezone": DEFAULT_TIMEZONE,
        "unixTimeMs": 0,
        "monotonicMs": 0,
        "nextDueAt": "",
        "nextDueRef": "",
        "dueNowCount": 0,
        "dueSoonCount": 0,
        "overdueCount": 0,
        "activeIntentCount": 0,
        "activeWorkflowCount": 0,
        "mirroredWorkflowCount": 0,
        "liveWorkflowCount": 0,
        "syncedWorkflowCount": 0,
        "staleWorkflowCount": 0,
        "errorWorkflowCount": 0,
        "terminalWorkflowCount": 0,
        "queuedOperatorMessageCount": 0,
        "pendingDeferredTaskCount": 0,
        "lastOperatorContactAt": "",
        "operatorSilenceSeconds": 0,
        "currentTemporalPosture": "idle",
        "cadenceClass": "idle",
        "nextSuggestedRefreshAt": "",
        "sourceTriggers": [],
        "sourceRefs": [],
        "summary": "",
        "statePath": str(TEMPORAL_AWARENESS_STATE_REL),
        "eventsPath": str(TEMPORAL_AWARENESS_EVENTS_REL),
        "lastUpdatedAt": "",
    }


def default_temporal_overdue_resolution_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_temporal_overdue_resolution_state_v1",
        "available": True,
        "entries": [],
        "activeCount": 0,
        "summary": "No temporal overdue demotions are active.",
        "statePath": str(TEMPORAL_OVERDUE_RESOLUTION_STATE_REL),
        "eventsPath": str(TEMPORAL_OVERDUE_RESOLUTION_EVENTS_REL),
        "lastUpdatedAt": "",
    }


def normalize_temporal_overdue_resolution_entry(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    outcome = coerce_text(payload.get("outcome")).lower()
    if outcome not in {"demoted", "reopened"}:
        outcome = "demoted"
    status = coerce_text(payload.get("status")).lower()
    if status not in {"active", "cleared"}:
        status = "active" if outcome == "demoted" else "cleared"
    return {
        "resolutionId": coerce_text(payload.get("resolutionId")) or f"tor-{uuid.uuid4().hex[:12]}",
        "temporalIntentId": coerce_text(payload.get("temporalIntentId")),
        "actionId": coerce_text(payload.get("actionId")),
        "outcome": outcome,
        "status": status,
        "reasonClass": coerce_text(payload.get("reasonClass")) or "operator_acknowledged_miss",
        "summary": normalize_preview(payload.get("summary"), 220),
        "sourceRef": coerce_text(payload.get("sourceRef")),
        "createdAt": coerce_text(payload.get("createdAt")) or now_iso(),
        "updatedAt": coerce_text(payload.get("updatedAt")) or now_iso(),
        "clearedAt": coerce_text(payload.get("clearedAt")),
    }


def normalize_temporal_overdue_resolution_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    entries = [
        normalize_temporal_overdue_resolution_entry(item)
        for item in (payload.get("entries") if isinstance(payload.get("entries"), list) else [])
        if isinstance(item, dict) and coerce_text(item.get("temporalIntentId"))
    ]
    entries.sort(
        key=lambda item: parse_iso(item.get("updatedAt")) or parse_iso(item.get("createdAt")) or datetime.fromtimestamp(0, tz=timezone.utc),
        reverse=True,
    )
    active_count = len([item for item in entries if coerce_text(item.get("status")) == "active" and coerce_text(item.get("outcome")) == "demoted"])
    return {
        "kind": "me_anna_temporal_overdue_resolution_state_v1",
        "available": True,
        "entries": entries[:64],
        "activeCount": active_count,
        "summary": normalize_preview(
            f"{active_count} temporal overdue demotion(s) are currently active." if active_count else "No temporal overdue demotions are active.",
            220,
        ),
        "statePath": str(TEMPORAL_OVERDUE_RESOLUTION_STATE_REL),
        "eventsPath": str(TEMPORAL_OVERDUE_RESOLUTION_EVENTS_REL),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")) or now_iso(),
    }


def load_temporal_overdue_resolution_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_temporal_overdue_resolution_state(read_json(workspace / TEMPORAL_OVERDUE_RESOLUTION_STATE_REL, {}))


def write_temporal_overdue_resolution_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_temporal_overdue_resolution_state(payload)
    write_json_file(workspace / TEMPORAL_OVERDUE_RESOLUTION_STATE_REL, normalized)
    return normalized


def append_temporal_overdue_resolution_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventId": coerce_text((payload or {}).get("eventId")) or f"tore-{uuid.uuid4().hex[:12]}",
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        "temporalIntentId": coerce_text((payload or {}).get("temporalIntentId")),
        "actionId": coerce_text((payload or {}).get("actionId")),
        "outcome": coerce_text((payload or {}).get("outcome")) or "demoted",
        "status": coerce_text((payload or {}).get("status")) or "active",
        "reasonClass": coerce_text((payload or {}).get("reasonClass")) or "operator_acknowledged_miss",
        "summary": normalize_preview((payload or {}).get("summary"), 220),
        "sourceRef": coerce_text((payload or {}).get("sourceRef")),
    }
    append_jsonl(workspace / TEMPORAL_OVERDUE_RESOLUTION_EVENTS_REL, event)
    return event


def active_temporal_overdue_demotions(state: dict[str, Any] | None) -> set[str]:
    payload = normalize_temporal_overdue_resolution_state(state if isinstance(state, dict) else {})
    return {
        coerce_text(item.get("temporalIntentId"))
        for item in (payload.get("entries") if isinstance(payload.get("entries"), list) else [])
        if isinstance(item, dict)
        and coerce_text(item.get("temporalIntentId"))
        and coerce_text(item.get("status")) == "active"
        and coerce_text(item.get("outcome")) == "demoted"
    }


def set_temporal_overdue_resolution(
    workspace: pathlib.Path,
    *,
    temporal_intent_id: str,
    action_id: str = "",
    decision: str,
    reason_class: str = "operator_acknowledged_miss",
    source_ref: str = "",
    summary: str = "",
) -> dict[str, Any]:
    normalized_intent_id = coerce_text(temporal_intent_id)
    normalized_action_id = coerce_text(action_id)
    normalized_decision = coerce_text(decision).lower()
    current_state = load_temporal_overdue_resolution_state(workspace)
    entries = current_state.get("entries") if isinstance(current_state.get("entries"), list) else []
    updated_entries: list[dict[str, Any]] = []
    matched = False
    for item in entries:
        if not isinstance(item, dict):
            continue
        normalized = normalize_temporal_overdue_resolution_entry(item)
        if coerce_text(normalized.get("temporalIntentId")) != normalized_intent_id:
            updated_entries.append(normalized)
            continue
        matched = True
        if normalized_decision == "demote":
            normalized["outcome"] = "demoted"
            normalized["status"] = "active"
            normalized["reasonClass"] = coerce_text(reason_class) or coerce_text(normalized.get("reasonClass")) or "operator_acknowledged_miss"
            normalized["summary"] = normalize_preview(summary, 220) or normalize_preview(
                f"Temporal overdue miss {normalized_intent_id} was demoted from live awareness pressure.",
                220,
            )
            normalized["sourceRef"] = coerce_text(source_ref) or coerce_text(normalized.get("sourceRef"))
            normalized["updatedAt"] = now_iso()
            normalized["clearedAt"] = ""
        else:
            normalized["outcome"] = "reopened"
            normalized["status"] = "cleared"
            normalized["reasonClass"] = coerce_text(reason_class) or coerce_text(normalized.get("reasonClass")) or "operator_acknowledged_miss"
            normalized["summary"] = normalize_preview(summary, 220) or normalize_preview(
                f"Temporal overdue miss {normalized_intent_id} was reopened into live awareness pressure.",
                220,
            )
            normalized["sourceRef"] = coerce_text(source_ref) or coerce_text(normalized.get("sourceRef"))
            normalized["updatedAt"] = now_iso()
            normalized["clearedAt"] = now_iso()
        updated_entries.append(normalized)
    if not matched:
        updated_entries.append(
            normalize_temporal_overdue_resolution_entry(
                {
                    "temporalIntentId": normalized_intent_id,
                    "actionId": normalized_action_id,
                    "outcome": "demoted" if normalized_decision == "demote" else "reopened",
                    "status": "active" if normalized_decision == "demote" else "cleared",
                    "reasonClass": coerce_text(reason_class) or "operator_acknowledged_miss",
                    "summary": normalize_preview(summary, 220)
                    or normalize_preview(
                        f"Temporal overdue miss {normalized_intent_id} was {'demoted from' if normalized_decision == 'demote' else 'reopened into'} live awareness pressure.",
                        220,
                    ),
                    "sourceRef": coerce_text(source_ref),
                    "createdAt": now_iso(),
                    "updatedAt": now_iso(),
                    "clearedAt": "" if normalized_decision == "demote" else now_iso(),
                }
            )
        )
    updated_state = write_temporal_overdue_resolution_state(
        workspace,
        {
            **current_state,
            "entries": updated_entries,
            "lastUpdatedAt": now_iso(),
        },
    )
    append_temporal_overdue_resolution_event(
        workspace,
        {
            "temporalIntentId": normalized_intent_id,
            "actionId": normalized_action_id,
            "outcome": "demoted" if normalized_decision == "demote" else "reopened",
            "status": "active" if normalized_decision == "demote" else "cleared",
            "reasonClass": coerce_text(reason_class) or "operator_acknowledged_miss",
            "summary": normalize_preview(summary, 220)
            or normalize_preview(
                f"Temporal overdue miss {normalized_intent_id} was {'demoted from' if normalized_decision == 'demote' else 'reopened into'} live awareness pressure.",
                220,
            ),
            "sourceRef": coerce_text(source_ref),
        },
    )
    return updated_state


def normalize_temporal_awareness_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    out = {**default_temporal_awareness_state(), **payload}
    out["available"] = bool(out.get("available"))
    out["nowUtcIso"] = coerce_text(out.get("nowUtcIso"))
    out["nowLocalIso"] = coerce_text(out.get("nowLocalIso"))
    out["timezone"] = coerce_text(out.get("timezone")) or DEFAULT_TIMEZONE
    out["unixTimeMs"] = max(0, int(out.get("unixTimeMs") or 0))
    out["monotonicMs"] = max(0, int(out.get("monotonicMs") or 0))
    out["nextDueAt"] = coerce_text(out.get("nextDueAt"))
    out["nextDueRef"] = coerce_text(out.get("nextDueRef"))
    out["dueNowCount"] = max(0, int(out.get("dueNowCount") or 0))
    out["dueSoonCount"] = max(0, int(out.get("dueSoonCount") or 0))
    out["overdueCount"] = max(0, int(out.get("overdueCount") or 0))
    out["activeIntentCount"] = max(0, int(out.get("activeIntentCount") or 0))
    out["activeWorkflowCount"] = max(0, int(out.get("activeWorkflowCount") or 0))
    out["mirroredWorkflowCount"] = max(0, int(out.get("mirroredWorkflowCount") or 0))
    out["liveWorkflowCount"] = max(0, int(out.get("liveWorkflowCount") or 0))
    out["syncedWorkflowCount"] = max(0, int(out.get("syncedWorkflowCount") or 0))
    out["staleWorkflowCount"] = max(0, int(out.get("staleWorkflowCount") or 0))
    out["errorWorkflowCount"] = max(0, int(out.get("errorWorkflowCount") or 0))
    out["terminalWorkflowCount"] = max(0, int(out.get("terminalWorkflowCount") or 0))
    out["queuedOperatorMessageCount"] = max(0, int(out.get("queuedOperatorMessageCount") or 0))
    out["pendingDeferredTaskCount"] = max(0, int(out.get("pendingDeferredTaskCount") or 0))
    out["lastOperatorContactAt"] = coerce_text(out.get("lastOperatorContactAt"))
    out["operatorSilenceSeconds"] = max(0, int(out.get("operatorSilenceSeconds") or 0))
    posture = coerce_text(out.get("currentTemporalPosture")).lower()
    if posture not in {"overdue_pressure", "due_now", "due_soon", "scheduled_watch", "idle"}:
        posture = "idle"
    out["currentTemporalPosture"] = posture
    cadence = coerce_text(out.get("cadenceClass")).lower()
    if cadence not in {"immediate", "near_due", "watch", "idle"}:
        cadence = "idle"
    out["cadenceClass"] = cadence
    out["nextSuggestedRefreshAt"] = coerce_text(out.get("nextSuggestedRefreshAt"))
    out["sourceTriggers"] = dedupe_strings(coerce_string_list(out.get("sourceTriggers"), max_items=8), max_items=8)
    out["sourceRefs"] = dedupe_strings(coerce_string_list(out.get("sourceRefs"), max_items=8), max_items=8)
    out["summary"] = normalize_preview(out.get("summary"), 220)
    out["statePath"] = str(TEMPORAL_AWARENESS_STATE_REL)
    out["eventsPath"] = str(TEMPORAL_AWARENESS_EVENTS_REL)
    out["lastUpdatedAt"] = coerce_text(out.get("lastUpdatedAt"))
    return out


def load_temporal_awareness_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_temporal_awareness_state(read_json(workspace / TEMPORAL_AWARENESS_STATE_REL, {}))


def write_temporal_awareness_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_temporal_awareness_state(payload)
    write_json_file(workspace / TEMPORAL_AWARENESS_STATE_REL, normalized)
    return normalized


def append_temporal_awareness_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventId": coerce_text((payload or {}).get("eventId")) or f"taw-{uuid.uuid4().hex[:12]}",
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        "currentTemporalPosture": coerce_text((payload or {}).get("currentTemporalPosture")).lower(),
        "cadenceClass": coerce_text((payload or {}).get("cadenceClass")).lower(),
        "nextDueAt": coerce_text((payload or {}).get("nextDueAt")),
        "nextDueRef": coerce_text((payload or {}).get("nextDueRef")),
        "summary": normalize_preview((payload or {}).get("summary"), 220),
        "sourceTriggers": dedupe_strings(coerce_string_list((payload or {}).get("sourceTriggers"), max_items=8), max_items=8),
        "sourceRefs": dedupe_strings(coerce_string_list((payload or {}).get("sourceRefs"), max_items=8), max_items=8),
    }
    append_jsonl(workspace / TEMPORAL_AWARENESS_EVENTS_REL, event)
    return event


def _count_pending_operator_messages(workspace: pathlib.Path, *, include_synthetic: bool = False) -> int:
    db_path = workspace / DB_REL
    if not db_path.exists():
        return 0
    conn = sqlite3.connect(str(db_path), timeout=15)
    try:
        row = conn.execute(
            "SELECT COUNT(*) FROM operator_messages WHERE status = 'pending' AND (? = 1 OR visibility_class != 'hidden_synthetic');",
            (1 if include_synthetic else 0,),
        ).fetchone()
        return max(0, int(row[0] if row else 0))
    except Exception:
        return 0
    finally:
        conn.close()


def _latest_operator_contact_at(workspace: pathlib.Path) -> str:
    db_path = workspace / DB_REL
    if not db_path.exists():
        return ""
    conn = sqlite3.connect(str(db_path), timeout=15)
    try:
        row = conn.execute(
            """
            SELECT created_at
            FROM turn_plans
            WHERE session_key LIKE 'agent:main:telegram:direct:%'
            ORDER BY created_at DESC
            LIMIT 1;
            """
        ).fetchone()
        return coerce_text(row[0] if row else "")
    except Exception:
        return ""
    finally:
        conn.close()


def _active_outbound_actions(outbound_state: dict[str, Any], *, include_synthetic: bool = False) -> list[dict[str, Any]]:
    return [
        me_anna_outbound_actions.normalize_action_record(item)
        for item in (outbound_state.get("actions") if isinstance(outbound_state.get("actions"), list) else [])
        if isinstance(item, dict)
        and coerce_text(item.get("state")) not in {"sent", "failed", "expired", "cancelled"}
        and visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=include_synthetic)
    ]


def build_temporal_awareness_state(
    workspace: pathlib.Path,
    *,
    time_state: dict[str, Any] | None = None,
    intent_state: dict[str, Any] | None = None,
    outbound_state: dict[str, Any] | None = None,
    source_trigger: str = "",
    source_ref: str = "",
    include_synthetic: bool = False,
) -> dict[str, Any]:
    resolved_time_state = dict(default_time_state())
    resolved_time_state.update(time_state if isinstance(time_state, dict) else build_time_state())
    resolved_intent_state = normalize_intent_state(intent_state if isinstance(intent_state, dict) else load_intent_state(workspace))
    resolved_outbound_state = (
        outbound_state
        if isinstance(outbound_state, dict) and isinstance(outbound_state.get("actions"), list)
        else me_anna_outbound_actions.load_state(workspace)
    )
    due_task_state = me_anna_due_tasks.load_due_task_state(workspace)
    due_task_entries = due_task_state.get("entries") if isinstance(due_task_state.get("entries"), list) else []
    overdue_resolution_state = load_temporal_overdue_resolution_state(workspace)
    demoted_overdue_ids = active_temporal_overdue_demotions(overdue_resolution_state)
    current_dt = parse_iso(resolved_time_state.get("wallTimeIso")) or now_dt()
    timezone_name = coerce_text(resolved_time_state.get("timezone")) or DEFAULT_TIMEZONE
    local_tz = timezone.utc
    try:
        from zoneinfo import ZoneInfo

        local_tz = ZoneInfo(timezone_name)
    except Exception:
        local_tz = timezone.utc
    local_iso = current_dt.astimezone(local_tz).isoformat()
    intents = [
        normalize_intent_record(item)
        for item in (resolved_intent_state.get("entries") if isinstance(resolved_intent_state.get("entries"), list) else [])
        if isinstance(item, dict)
    ]
    active_intents = [
        item
        for item in intents
        if coerce_text(item.get("state")) not in TERMINAL_STATES
        and visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=include_synthetic)
    ]
    mirror_state = read_json(workspace / TEMPORAL_MIRROR_STATE_REL, {})
    mirror_entries = mirror_state.get("entries") if isinstance(mirror_state, dict) and isinstance(mirror_state.get("entries"), list) else []
    normalized_mirror_entries = [item for item in mirror_entries if isinstance(item, dict)]
    mirrored_workflow_count = len(normalized_mirror_entries)
    live_workflow_count = len(
        [item for item in normalized_mirror_entries if coerce_text(item.get("mirrorStatus")) in {"planned", "synced"}]
    )
    synced_workflow_count = len(
        [item for item in normalized_mirror_entries if coerce_text(item.get("mirrorStatus")) == "synced"]
    )
    stale_workflow_count = len(
        [item for item in normalized_mirror_entries if coerce_text(item.get("mirrorStatus")) == "stale"]
    )
    error_workflow_count = len(
        [item for item in normalized_mirror_entries if coerce_text(item.get("mirrorStatus")) == "error"]
    )
    terminal_workflow_count = len(
        [item for item in normalized_mirror_entries if coerce_text(item.get("mirrorStatus")) == "terminal"]
    )
    active_workflow_count = len(
        [
            item
            for item in active_intents
            if coerce_text(item.get("temporalWorkflowId")) and coerce_text(item.get("temporalMirrorState")) != "terminal"
        ]
    )
    overdue_cutoff = current_dt - timedelta(minutes=30)
    overdue_count = len(
        [
            item
            for item in intents
            if visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=include_synthetic)
            and coerce_text(item.get("state")) == "expired"
            and coerce_text(item.get("executorKey")) in {"operator_message_delivery", "main_ctl_deferred_turn"}
            and coerce_text(item.get("temporalIntentId")) not in demoted_overdue_ids
            and (parse_iso(item.get("windowEndAt")) or parse_iso(item.get("updatedAt")) or current_dt) >= overdue_cutoff
        ]
    )
    due_now_count = len(
        [
            item
            for item in intents
            if visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=include_synthetic)
            and coerce_text(item.get("state")) == "due"
        ]
    )
    due_soon_cutoff = current_dt + timedelta(minutes=5)
    watch_cutoff = current_dt + timedelta(minutes=30)
    due_soon_count = 0
    active_actions = _active_outbound_actions(
        resolved_outbound_state if isinstance(resolved_outbound_state, dict) else {},
        include_synthetic=include_synthetic,
    )
    pending_deferred_task_count = len(
        [
            item
            for item in due_task_entries
            if isinstance(item, dict) and coerce_text(item.get("state")) in {"pending", "scheduled", "executing"}
        ]
    )
    candidates: list[tuple[int, datetime, str]] = []
    for action in active_actions:
        action_id = coerce_text(action.get("actionId"))
        packet = action.get("deferredTaskPacket") if isinstance(action.get("deferredTaskPacket"), dict) else {}
        for idx, slot in enumerate(action.get("dispatchSchedule") if isinstance(action.get("dispatchSchedule"), list) else []):
            if not isinstance(slot, dict):
                continue
            normalized_slot = me_anna_outbound_actions.normalize_dispatch_slot(slot, action_id=action_id, index=idx)
            slot_state = coerce_text(normalized_slot.get("state"))
            slot_start = parse_iso(normalized_slot.get("notBefore"))
            if slot_state in {"sent", "failed", "expired", "cancelled"} or slot_start is None:
                continue
            if slot_start <= current_dt:
                candidates.append((1, slot_start, f"outbound_action:{action_id}:{coerce_text(normalized_slot.get('slotId'))}"))
                if coerce_text(packet.get("packetId")) and not coerce_text(normalized_slot.get("operatorMessageId")):
                    candidates.append((2, slot_start, f"deferred_task:{coerce_text(packet.get('packetId'))}"))
            else:
                if slot_start <= due_soon_cutoff:
                    due_soon_count += 1
                candidates.append((1, slot_start, f"outbound_action:{action_id}:{coerce_text(normalized_slot.get('slotId'))}"))
                if coerce_text(packet.get("packetId")) and not coerce_text(normalized_slot.get("operatorMessageId")):
                    candidates.append((2, slot_start, f"deferred_task:{coerce_text(packet.get('packetId'))}"))
    for intent in active_intents:
        executor_key = coerce_text(intent.get("executorKey"))
        state = coerce_text(intent.get("state"))
        next_due_text = next_pending_slot_due_at(intent, current_time=current_dt) or coerce_text(intent.get("nextEligibleAt")) or coerce_text(intent.get("windowStartAt"))
        next_due_dt = parse_iso(next_due_text)
        if next_due_dt is None:
            continue
        if executor_key in {"operator_message_delivery", "main_ctl_deferred_turn"}:
            if state == "due":
                candidates.append((1, current_dt, f"temporal_intent:{coerce_text(intent.get('temporalIntentId'))}"))
            else:
                candidates.append((2, next_due_dt, f"deferred_task:{coerce_text(intent.get('temporalIntentId'))}"))
            if next_due_dt > current_dt and next_due_dt <= due_soon_cutoff:
                due_soon_count += 1
        elif executor_key == "approval_review_queue":
            candidates.append((3, next_due_dt, f"approval_review:{coerce_text(intent.get('temporalIntentId'))}"))
            if next_due_dt > current_dt and next_due_dt <= due_soon_cutoff:
                due_soon_count += 1
        elif executor_key in {"wake_queue_consume", "stage_resume_continuation"}:
            candidates.append((4, next_due_dt, f"temporal_intent:{coerce_text(intent.get('temporalIntentId'))}"))
            if next_due_dt > current_dt and next_due_dt <= due_soon_cutoff:
                due_soon_count += 1
        elif executor_key == "directive_state_write":
            packet_id = coerce_text(((intent.get("metadata") or {}) if isinstance(intent.get("metadata"), dict) else {}).get("dueTaskPacketId"))
            due_ref = f"due_task:{packet_id}" if packet_id else f"temporal_intent:{coerce_text(intent.get('temporalIntentId'))}"
            candidates.append((5, current_dt if state == "due" else next_due_dt, due_ref))
            if next_due_dt > current_dt and next_due_dt <= due_soon_cutoff:
                due_soon_count += 1
        elif state == "due":
            candidates.append((1, current_dt, f"temporal_intent:{coerce_text(intent.get('temporalIntentId'))}"))
    next_due_at = ""
    next_due_ref = ""
    primary_due_dt: datetime | None = None
    if candidates:
        priority, due_dt, due_ref = min(candidates, key=lambda item: (item[0], item[1], item[2]))
        _ = priority
        primary_due_dt = due_dt
        next_due_at = due_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")
        next_due_ref = due_ref
    last_operator_contact_at = _latest_operator_contact_at(workspace)
    last_operator_contact_dt = parse_iso(last_operator_contact_at)
    operator_silence_seconds = max(0, int((current_dt - last_operator_contact_dt).total_seconds())) if last_operator_contact_dt else 0
    if overdue_count > 0:
        posture = "overdue_pressure"
        cadence = "immediate"
        next_refresh_dt = current_dt + timedelta(seconds=5)
    elif primary_due_dt is not None and primary_due_dt <= current_dt:
        posture = "due_now"
        cadence = "immediate"
        next_refresh_dt = current_dt + timedelta(seconds=5)
    elif primary_due_dt is not None and primary_due_dt <= due_soon_cutoff:
        posture = "due_soon"
        cadence = "near_due"
        next_refresh_dt = current_dt + timedelta(seconds=15)
    elif primary_due_dt is not None and primary_due_dt <= watch_cutoff:
        posture = "scheduled_watch"
        cadence = "watch"
        next_refresh_dt = current_dt + timedelta(seconds=60)
    else:
        posture = "idle"
        cadence = "idle"
        next_refresh_dt = None
    summary = normalize_preview(
        " / ".join(
            [
                f"posture {posture}",
                f"next {next_due_ref}" if next_due_ref else "no due temporal work",
                f"overdue={overdue_count}",
                f"queued_messages={_count_pending_operator_messages(workspace, include_synthetic=include_synthetic)}",
            ]
        ),
        220,
    )
    return normalize_temporal_awareness_state(
        {
            "kind": "me_anna_temporal_awareness_state_v1",
            "available": True,
            "nowUtcIso": current_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            "nowLocalIso": local_iso,
            "timezone": timezone_name,
            "unixTimeMs": max(0, int(resolved_time_state.get("unixTimeMs") or int(current_dt.timestamp() * 1000))),
            "monotonicMs": max(0, int(resolved_time_state.get("monotonicMs") or monotonic_ms())),
            "nextDueAt": next_due_at,
            "nextDueRef": next_due_ref,
            "dueNowCount": due_now_count,
            "dueSoonCount": due_soon_count,
            "overdueCount": overdue_count,
            "activeIntentCount": len(active_intents),
            "activeWorkflowCount": active_workflow_count,
            "mirroredWorkflowCount": mirrored_workflow_count,
            "liveWorkflowCount": live_workflow_count,
            "syncedWorkflowCount": synced_workflow_count,
            "staleWorkflowCount": stale_workflow_count,
            "errorWorkflowCount": error_workflow_count,
            "terminalWorkflowCount": terminal_workflow_count,
            "queuedOperatorMessageCount": _count_pending_operator_messages(workspace, include_synthetic=include_synthetic),
            "pendingDeferredTaskCount": pending_deferred_task_count,
            "lastOperatorContactAt": last_operator_contact_at,
            "operatorSilenceSeconds": operator_silence_seconds,
            "currentTemporalPosture": posture,
            "cadenceClass": cadence,
            "nextSuggestedRefreshAt": next_refresh_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z") if next_refresh_dt else "",
            "sourceTriggers": dedupe_strings([source_trigger] if source_trigger else [], max_items=8),
            "sourceRefs": dedupe_strings([source_ref] if source_ref else [], max_items=8),
            "summary": summary,
            "statePath": str(TEMPORAL_AWARENESS_STATE_REL),
            "eventsPath": str(TEMPORAL_AWARENESS_EVENTS_REL),
            "lastUpdatedAt": current_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        }
    )


def refresh_temporal_awareness_state(
    workspace: pathlib.Path,
    *,
    time_state: dict[str, Any] | None = None,
    intent_state: dict[str, Any] | None = None,
    outbound_state: dict[str, Any] | None = None,
    source_trigger: str = "",
    source_ref: str = "",
    include_synthetic: bool = False,
) -> dict[str, Any]:
    current_time_state = build_time_state()
    write_time_state(workspace, current_time_state)
    state = build_temporal_awareness_state(
        workspace,
        time_state=current_time_state,
        intent_state=intent_state,
        outbound_state=outbound_state,
        source_trigger=source_trigger,
        source_ref=source_ref,
        include_synthetic=include_synthetic,
    )
    write_temporal_awareness_state(workspace, state)
    append_temporal_awareness_event(
        workspace,
        {
            "createdAt": coerce_text(state.get("lastUpdatedAt")) or now_iso(),
            "currentTemporalPosture": coerce_text(state.get("currentTemporalPosture")),
            "cadenceClass": coerce_text(state.get("cadenceClass")),
            "nextDueAt": coerce_text(state.get("nextDueAt")),
            "nextDueRef": coerce_text(state.get("nextDueRef")),
            "summary": coerce_text(state.get("summary")),
            "sourceTriggers": state.get("sourceTriggers"),
            "sourceRefs": state.get("sourceRefs"),
        },
    )
    return state


def default_signal_record() -> dict[str, Any]:
    return {
        "signalId": "",
        "signalClass": "",
        "status": "inactive",
        "thresholdSeconds": 0,
        "active": False,
        "sourceKind": "",
        "sourceRef": "",
        "targetDomainKey": "",
        "evidenceRefs": [],
        "metadata": {},
        "summary": "",
        "lastEvaluatedAt": "",
    }


def normalize_signal_record(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    out = {**default_signal_record(), **payload}
    status = coerce_text(out.get("status")).lower()
    out["signalId"] = coerce_text(out.get("signalId"))
    out["signalClass"] = coerce_text(out.get("signalClass"))
    out["status"] = status if status in SIGNAL_STATUSES else "inactive"
    out["active"] = bool(out.get("active"))
    out["thresholdSeconds"] = max(0, int(out.get("thresholdSeconds") or 0))
    out["sourceKind"] = coerce_text(out.get("sourceKind"))
    out["sourceRef"] = coerce_text(out.get("sourceRef"))
    out["targetDomainKey"] = coerce_text(out.get("targetDomainKey"))
    out["evidenceRefs"] = coerce_string_list(out.get("evidenceRefs"), max_items=12)
    out["metadata"] = out.get("metadata") if isinstance(out.get("metadata"), dict) else {}
    out["summary"] = normalize_preview(out.get("summary"), 220)
    out["lastEvaluatedAt"] = coerce_text(out.get("lastEvaluatedAt"))
    return out


def default_dispatch_slot() -> dict[str, Any]:
    return {
        "slotId": "",
        "index": 0,
        "windowStartAt": "",
        "windowEndAt": "",
        "late": False,
        "lateBySeconds": 0,
        "dueWindowMissed": False,
        "deliveryTimingClass": "",
        "state": "pending",
        "attemptedAt": "",
        "dispatchedAt": "",
        "proofRef": "",
        "blockedReason": "",
        "failureClass": "",
        "queueId": "",
        "operatorMessageId": "",
        "messageText": "",
    }


def normalize_dispatch_slot(value: Any, *, intent_id: str, index: int) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    out = {**default_dispatch_slot(), **payload}
    out["slotId"] = coerce_text(out.get("slotId")) or f"{intent_id}-slot-{index + 1}"
    out["index"] = max(0, int(out.get("index") or index))
    out["windowStartAt"] = coerce_text(out.get("windowStartAt"))
    out["windowEndAt"] = coerce_text(out.get("windowEndAt"))
    out["late"] = bool(out.get("late"))
    out["lateBySeconds"] = max(0, int(float(out.get("lateBySeconds") or 0)))
    out["dueWindowMissed"] = bool(out.get("dueWindowMissed"))
    out["deliveryTimingClass"] = coerce_text(out.get("deliveryTimingClass"))
    state = coerce_text(out.get("state")).lower()
    out["state"] = state if state in {"pending", "scheduled", "due", "queued", "dispatched", "failed", "expired", "cancelled", "superseded"} else "pending"
    out["attemptedAt"] = coerce_text(out.get("attemptedAt"))
    out["dispatchedAt"] = coerce_text(out.get("dispatchedAt"))
    out["proofRef"] = coerce_text(out.get("proofRef"))
    out["blockedReason"] = coerce_text(out.get("blockedReason"))
    out["failureClass"] = coerce_text(out.get("failureClass"))
    out["queueId"] = coerce_text(out.get("queueId"))
    out["operatorMessageId"] = coerce_text(out.get("operatorMessageId"))
    out["messageText"] = coerce_text(out.get("messageText"))
    return out


def window_lateness_metadata(window_end_at: Any, *, current_time: datetime | None = None) -> dict[str, Any]:
    return me_anna_outbound_actions.slot_lateness_metadata(
        {"dueBy": coerce_text(window_end_at)},
        current_time=current_time or now_dt(),
    )


def apply_intent_slot_lateness(slot: dict[str, Any], *, current_time: datetime | None = None) -> dict[str, Any]:
    metadata = window_lateness_metadata(slot.get("windowEndAt"), current_time=current_time)
    slot["late"] = bool(metadata.get("late"))
    slot["lateBySeconds"] = max(0, int(metadata.get("lateBySeconds") or 0))
    slot["dueWindowMissed"] = bool(metadata.get("dueWindowMissed"))
    slot["deliveryTimingClass"] = coerce_text(metadata.get("deliveryTimingClass"))
    return slot


def normalize_temporal_intent_ref(value: Any) -> str:
    text = coerce_text(value)
    if not text:
        return ""
    text = re.sub(r"^(?:ti-)+", "ti-", text)
    text = re.sub(r"^ti-(?:oa-)+", "ti-oa-", text)
    if text in {"ti-", "ti-oa-"}:
        return ""
    return text


def intent_slot_counts_as_dispatched(slot: dict[str, Any] | None) -> bool:
    item = slot if isinstance(slot, dict) else {}
    return coerce_text(item.get("state")) == "dispatched" and bool(coerce_text(item.get("proofRef")))


def first_nonempty_intent_slot_field(slots: list[dict[str, Any]], field: str) -> str:
    for item in slots:
        if not isinstance(item, dict):
            continue
        text = coerce_text(item.get(field))
        if text:
            return text
    return ""


def derive_intent_dispatch_aggregate(intent: dict[str, Any], slots: list[dict[str, Any]], *, current_time: datetime | None = None) -> dict[str, Any]:
    current_time = current_time or now_dt()
    requested_dispatches = max(1, int(intent.get("requestedDispatchCount") or 1))
    completed_dispatches = len([item for item in slots if intent_slot_counts_as_dispatched(item)])
    remaining_dispatches = max(0, requested_dispatches - completed_dispatches)
    top_level_state = coerce_text(intent.get("state")) or "pending"
    unproven_dispatched_slots = [
        item
        for item in slots
        if isinstance(item, dict) and coerce_text(item.get("state")) == "dispatched" and not intent_slot_counts_as_dispatched(item)
    ]
    if completed_dispatches >= requested_dispatches and completed_dispatches > 0:
        top_level_state = "dispatched"
    elif completed_dispatches > 0:
        top_level_state = "partially_dispatched"
    elif any(coerce_text(item.get("state")) == "queued" for item in slots if isinstance(item, dict)):
        top_level_state = "queued"
    elif any(coerce_text(item.get("state")) == "due" for item in slots if isinstance(item, dict)):
        top_level_state = "due"
    elif any(coerce_text(item.get("state")) == "scheduled" for item in slots if isinstance(item, dict)):
        top_level_state = "scheduled"
    elif any(coerce_text(item.get("state")) == "pending" for item in slots if isinstance(item, dict)):
        top_level_state = "pending"
    elif any(coerce_text(item.get("state")) == "failed" for item in slots if isinstance(item, dict)):
        top_level_state = "failed"
    elif any(coerce_text(item.get("state")) == "expired" for item in slots if isinstance(item, dict)):
        top_level_state = "expired"
    elif any(coerce_text(item.get("state")) == "cancelled" for item in slots if isinstance(item, dict)):
        top_level_state = "cancelled"
    elif any(coerce_text(item.get("state")) == "superseded" for item in slots if isinstance(item, dict)):
        top_level_state = "superseded"
    elif unproven_dispatched_slots:
        top_level_state = "queued" if any(coerce_text(item.get("operatorMessageId")) or coerce_text(item.get("queueId")) for item in unproven_dispatched_slots) else "pending"
    latest_dispatch_result = "none"
    if completed_dispatches > 0:
        latest_dispatch_result = "success"
    elif top_level_state == "queued":
        latest_dispatch_result = "queued"
    elif top_level_state in {"failed", "expired", "blocked_for_capability", "blocked_for_approval"}:
        latest_dispatch_result = "failure"
    return {
        "state": top_level_state,
        "completedDispatchCount": completed_dispatches,
        "remainingDispatchCount": remaining_dispatches,
        "nextEligibleAt": next_pending_slot_due_at({"dispatchSchedule": slots}, current_time=current_time),
        "latestDispatchResult": latest_dispatch_result,
        "latestDispatchReason": first_nonempty_intent_slot_field(slots, "blockedReason") or coerce_text(intent.get("latestDispatchReason")),
        "blockedReason": first_nonempty_intent_slot_field(slots, "blockedReason") or coerce_text(intent.get("blockedReason")),
        "proofRefs": dedupe_strings(
            [*coerce_string_list(intent.get("proofRefs"), max_items=16), *[coerce_text(item.get("proofRef")) for item in slots if isinstance(item, dict)]],
            max_items=16,
        ),
    }


def intent_record_sort_key(intent: dict[str, Any]) -> tuple[datetime, int, int, int, int]:
    item = intent if isinstance(intent, dict) else {}
    slots = item.get("dispatchSchedule") if isinstance(item.get("dispatchSchedule"), list) else []
    state = coerce_text(item.get("state"))
    anchor_dt = parse_iso(item.get("updatedAt")) or parse_iso(item.get("createdAt")) or datetime.fromtimestamp(0, tz=timezone.utc)
    if state == "expired":
        anchor_dt = parse_iso(item.get("windowEndAt")) or anchor_dt
    return (
        anchor_dt,
        INTENT_STATE_PRIORITY.get(state, 0),
        int(item.get("completedDispatchCount") or 0),
        len([slot for slot in slots if isinstance(slot, dict) and coerce_text(slot.get("proofRef"))]),
        len(slots),
    )


def dedupe_intents(intents: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_projection_ids: set[str] = set()
    for item in sorted(intents, key=intent_record_sort_key, reverse=True):
        intent = normalize_intent_record(item)
        intent_id = normalize_temporal_intent_ref(intent.get("temporalIntentId"))
        intent["temporalIntentId"] = intent_id
        metadata = intent.get("metadata") if isinstance(intent.get("metadata"), dict) else {}
        projection_action_id = coerce_text(metadata.get("projectionActionId"))
        if intent_id and intent_id in seen_ids:
            continue
        if projection_action_id and projection_action_id in seen_projection_ids:
            continue
        if intent_id:
            seen_ids.add(intent_id)
        if projection_action_id:
            seen_projection_ids.add(projection_action_id)
        out.append(intent)
    return out


def prune_intents_for_live_state(intents: list[dict[str, Any]]) -> list[dict[str, Any]]:
    active = [
        item
        for item in intents
        if coerce_text(item.get("state")) not in TERMINAL_STATES
    ]
    recent_dispatched = sorted(
        [
            item
            for item in intents
            if coerce_text(item.get("state")) == "dispatched" and bool(coerce_string_list(item.get("proofRefs"), max_items=1))
        ],
        key=intent_record_sort_key,
        reverse=True,
    )[:TEMPORAL_INTENT_RECENT_DISPATCHED_KEEP]
    recent_expired_operator_contact = sorted(
        [
            item
            for item in intents
            if coerce_text(item.get("state")) == "expired" and coerce_text(item.get("executorKey")) == "operator_message_delivery"
        ],
        key=intent_record_sort_key,
        reverse=True,
    )[:TEMPORAL_INTENT_RECENT_EXPIRED_OPERATOR_CONTACT_KEEP]
    recent_terminal_other = sorted(
        [
            item
            for item in intents
            if coerce_text(item.get("state")) in {"failed", "cancelled", "superseded"}
            or (coerce_text(item.get("state")) == "expired" and coerce_text(item.get("executorKey")) != "operator_message_delivery")
        ],
        key=intent_record_sort_key,
        reverse=True,
    )[:TEMPORAL_INTENT_RECENT_TERMINAL_KEEP]
    pruned = dedupe_intents([*active, *recent_dispatched, *recent_expired_operator_contact, *recent_terminal_other])
    pruned.sort(key=intent_record_sort_key, reverse=True)
    return pruned


def default_intent_record() -> dict[str, Any]:
    return {
        "temporalIntentId": "",
        "temporalWorkflowId": "",
        "temporalRunId": "",
        "temporalMirrorState": "",
        "lastTemporalSyncAt": "",
        "temporalExecutionSummary": "",
        "sourceKind": "",
        "sourceRef": "",
        "sourceTurnId": "",
        "sourceDirectiveId": "",
        "domainKey": "",
        "triggerKind": "",
        "authorityClass": "",
        "executorKey": "",
        "sessionKey": "",
        "channel": "",
        "summary": "",
        "createdAt": "",
        "updatedAt": "",
        "windowStartAt": "",
        "windowEndAt": "",
        "nextEligibleAt": "",
        "cooldownUntil": "",
        "late": False,
        "lateBySeconds": 0,
        "dueWindowMissed": False,
        "deliveryTimingClass": "",
        "requestedDispatchCount": 1,
        "completedDispatchCount": 0,
        "remainingDispatchCount": 1,
        "state": "pending",
        "latestDispatchResult": "none",
        "latestDispatchReason": "",
        "reviewRequirementClass": "",
        "permissionState": "",
        "blockedReason": "",
        "proofRequired": True,
        "proposalOnly": False,
        "supersedesTemporalIntentId": "",
        "proofRefs": [],
        "evidenceRefs": [],
        "signalRefs": [],
        "dispatchSchedule": [],
        "metadata": {},
        "originClass": "operator",
        "visibilityClass": "operator_visible",
        "originRef": "",
    }


def normalize_intent_record(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    out = {**default_intent_record(), **payload}
    out["temporalIntentId"] = normalize_temporal_intent_ref(out.get("temporalIntentId"))
    out["temporalWorkflowId"] = coerce_text(out.get("temporalWorkflowId"))
    out["temporalRunId"] = coerce_text(out.get("temporalRunId"))
    out["temporalMirrorState"] = coerce_text(out.get("temporalMirrorState"))
    out["lastTemporalSyncAt"] = coerce_text(out.get("lastTemporalSyncAt"))
    out["temporalExecutionSummary"] = normalize_preview(out.get("temporalExecutionSummary"), 220)
    out["sourceKind"] = coerce_text(out.get("sourceKind"))
    out["sourceRef"] = coerce_text(out.get("sourceRef"))
    out["sourceTurnId"] = coerce_text(out.get("sourceTurnId"))
    out["sourceDirectiveId"] = coerce_text(out.get("sourceDirectiveId"))
    out["domainKey"] = coerce_text(out.get("domainKey"))
    out["triggerKind"] = coerce_text(out.get("triggerKind"))
    out["authorityClass"] = coerce_text(out.get("authorityClass"))
    out["executorKey"] = coerce_text(out.get("executorKey"))
    out["sessionKey"] = coerce_text(out.get("sessionKey"))
    out["channel"] = coerce_text(out.get("channel"))
    out["summary"] = normalize_preview(out.get("summary"), 280)
    out["createdAt"] = coerce_text(out.get("createdAt"))
    out["updatedAt"] = coerce_text(out.get("updatedAt"))
    out["windowStartAt"] = coerce_text(out.get("windowStartAt"))
    out["windowEndAt"] = coerce_text(out.get("windowEndAt"))
    out["nextEligibleAt"] = coerce_text(out.get("nextEligibleAt"))
    out["cooldownUntil"] = coerce_text(out.get("cooldownUntil"))
    out["late"] = bool(out.get("late"))
    out["lateBySeconds"] = max(0, int(float(out.get("lateBySeconds") or 0)))
    out["dueWindowMissed"] = bool(out.get("dueWindowMissed"))
    out["deliveryTimingClass"] = coerce_text(out.get("deliveryTimingClass"))
    out["requestedDispatchCount"] = max(1, int(out.get("requestedDispatchCount") or 1))
    out["completedDispatchCount"] = max(0, int(out.get("completedDispatchCount") or 0))
    out["remainingDispatchCount"] = max(0, int(out.get("remainingDispatchCount") or (out["requestedDispatchCount"] - out["completedDispatchCount"])))
    state = coerce_text(out.get("state")).lower()
    out["state"] = state if state in INTENT_STATES else "pending"
    result = coerce_text(out.get("latestDispatchResult")).lower()
    out["latestDispatchResult"] = result if result in {"success", "failure", "queued", "none"} else "none"
    out["latestDispatchReason"] = coerce_text(out.get("latestDispatchReason"))
    out["reviewRequirementClass"] = coerce_text(out.get("reviewRequirementClass"))
    out["permissionState"] = coerce_text(out.get("permissionState"))
    out["blockedReason"] = coerce_text(out.get("blockedReason"))
    out["proofRequired"] = bool(out.get("proofRequired"))
    out["proposalOnly"] = bool(out.get("proposalOnly"))
    out["supersedesTemporalIntentId"] = normalize_temporal_intent_ref(out.get("supersedesTemporalIntentId"))
    out["proofRefs"] = coerce_string_list(out.get("proofRefs"), max_items=16)
    out["evidenceRefs"] = coerce_string_list(out.get("evidenceRefs"), max_items=16)
    out["signalRefs"] = coerce_string_list(out.get("signalRefs"), max_items=8)
    schedule = out.get("dispatchSchedule") if isinstance(out.get("dispatchSchedule"), list) else []
    out["dispatchSchedule"] = [
        normalize_dispatch_slot(item, intent_id=out["temporalIntentId"] or "intent", index=index)
        for index, item in enumerate(schedule)
        if isinstance(item, dict)
    ]
    out["metadata"] = out.get("metadata") if isinstance(out.get("metadata"), dict) else {}
    out["originClass"] = normalize_origin_class(out.get("originClass"), "operator")
    out["visibilityClass"] = normalize_visibility_class(out.get("visibilityClass"), "operator_visible")
    out["originRef"] = normalize_origin_ref(out.get("originRef"))
    return out


def default_intent_state() -> dict[str, Any]:
    return {
        "kind": "temporal_intents",
        "available": True,
        "entries": [],
        "summary": "No temporal intents are active.",
        "statePath": str(TEMPORAL_INTENTS_REL),
        "lastUpdatedAt": "",
    }


def normalize_intent_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    out = {**default_intent_state(), **payload}
    out["available"] = bool(out.get("available"))
    out["entries"] = prune_intents_for_live_state(dedupe_intents(
        [normalize_intent_record(item) for item in (out.get("entries") if isinstance(out.get("entries"), list) else []) if isinstance(item, dict)]
    ))
    out["summary"] = normalize_preview(out.get("summary"), 220)
    out["statePath"] = coerce_text(out.get("statePath")) or str(TEMPORAL_INTENTS_REL)
    out["lastUpdatedAt"] = coerce_text(out.get("lastUpdatedAt"))
    return out


def default_signal_state() -> dict[str, Any]:
    return {
        "kind": "temporal_signals",
        "available": True,
        "entries": [],
        "summary": "No temporal signals are active.",
        "statePath": str(TEMPORAL_SIGNALS_REL),
        "lastUpdatedAt": "",
    }


def normalize_signal_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    out = {**default_signal_state(), **payload}
    out["available"] = bool(out.get("available"))
    out["entries"] = [normalize_signal_record(item) for item in (out.get("entries") if isinstance(out.get("entries"), list) else []) if isinstance(item, dict)]
    out["summary"] = normalize_preview(out.get("summary"), 220)
    out["statePath"] = coerce_text(out.get("statePath")) or str(TEMPORAL_SIGNALS_REL)
    out["lastUpdatedAt"] = coerce_text(out.get("lastUpdatedAt"))
    return out


def default_index_state() -> dict[str, Any]:
    return {
        "kind": "temporal_index",
        "available": True,
        "dueNow": [],
        "dueSoon": [],
        "expiredRecently": [],
        "pendingCount": 0,
        "scheduledCount": 0,
        "dueCount": 0,
        "failedCount": 0,
        "expiredCount": 0,
        "summary": "No temporal intents are active.",
        "statePath": str(TEMPORAL_INDEX_REL),
        "lastUpdatedAt": "",
    }


def default_law_state() -> dict[str, Any]:
    return {
        "kind": "temporal_law_state",
        "available": True,
        "canonicalOwner": "temporal_intents",
        "projectionTargets": ["operator_reciprocity", "outbound_action", "temporal_state_shadow"],
        "activeIntentCount": 0,
        "activeSignalCount": 0,
        "executorCoverage": {},
        "summary": "",
        "statePath": str(TEMPORAL_LAW_STATE_REL),
        "lastUpdatedAt": "",
    }


def load_time_state(workspace: pathlib.Path) -> dict[str, Any]:
    return read_json(workspace / TIME_STATE_REL, default_time_state())


def load_intent_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_intent_state(read_json(workspace / TEMPORAL_INTENTS_REL, {}))


def load_signal_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_signal_state(read_json(workspace / TEMPORAL_SIGNALS_REL, {}))


def write_time_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    write_json_file(workspace / TIME_STATE_REL, payload)
    return payload


def write_intent_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    payload = normalize_intent_state(payload)
    write_json_file(workspace / TEMPORAL_INTENTS_REL, payload)
    return payload


def write_signal_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    payload = normalize_signal_state(payload)
    write_json_file(workspace / TEMPORAL_SIGNALS_REL, payload)
    return payload


def write_index_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    write_json_file(workspace / TEMPORAL_INDEX_REL, payload)
    return payload


def write_law_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    write_json_file(workspace / TEMPORAL_LAW_STATE_REL, payload)
    return payload


def append_temporal_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventId": coerce_text(payload.get("eventId")) or f"tev-{uuid.uuid4().hex[:12]}",
        "temporalIntentId": coerce_text(payload.get("temporalIntentId")),
        "eventKind": coerce_text(payload.get("eventKind")) or "intent_checked",
        "at": coerce_text(payload.get("at")) or now_iso(),
        "detail": payload.get("detail") if isinstance(payload.get("detail"), dict) else {},
        "summary": normalize_preview(payload.get("summary"), 220),
    }
    append_jsonl(workspace / TEMPORAL_EVENTS_REL, event)
    try:
        import me_anna_spacetime_journal as spacetime_journal

        detail = event.get("detail") if isinstance(event.get("detail"), dict) else {}
        spacetime_journal.append_spacetime_event(
            workspace,
            {
                "stream": "temporal_intent",
                "event_type": event["eventKind"],
                "occurred_at": event["at"],
                "recorded_at": now_iso(),
                "lane": "temporal_orchestration",
                "organ_key": "temporal_orchestration",
                "action_id": coerce_text(detail.get("actionId")),
                "temporal_intent_id": event["temporalIntentId"],
                "workflow_id": coerce_text(detail.get("temporalWorkflowId")),
                "workflow_run_id": coerce_text(detail.get("temporalRunId")),
                "operator_message_id": coerce_text(detail.get("operatorMessageId")),
                "queue_id": coerce_text(detail.get("queueId")),
                "source_ref": coerce_text(detail.get("sourceRef")) or coerce_text(payload.get("sourceRef")),
                "summary": event["summary"],
                "payload_json": event,
            },
        )
    except Exception:
        pass
    return event


def build_outbound_temporal_intent(action: dict[str, Any]) -> dict[str, Any]:
    action_id = coerce_text(action.get("actionId"))
    action_kind = coerce_text(action.get("actionKind"))
    state = coerce_text(action.get("state")).lower()
    schedule: list[dict[str, Any]] = []
    for index, slot in enumerate(action.get("dispatchSchedule") if isinstance(action.get("dispatchSchedule"), list) else []):
        if not isinstance(slot, dict):
            continue
        schedule.append(
            normalize_dispatch_slot(
                {
                    "slotId": coerce_text(slot.get("slotId")) or f"ti-{action_id}-slot-{index + 1}",
                    "index": index,
                    "windowStartAt": coerce_text(slot.get("notBefore")),
                    "windowEndAt": coerce_text(slot.get("dueBy")),
                    "late": bool(slot.get("late")),
                    "lateBySeconds": max(0, int(slot.get("lateBySeconds") or 0)),
                    "dueWindowMissed": bool(slot.get("dueWindowMissed")),
                    "deliveryTimingClass": coerce_text(slot.get("deliveryTimingClass")),
                    "state": {
                        "sent": "dispatched",
                        "eligible": "due",
                    }.get(coerce_text(slot.get("state")).lower(), coerce_text(slot.get("state")).lower() or "pending"),
                    "attemptedAt": coerce_text(slot.get("attemptedAt")),
                    "dispatchedAt": coerce_text(slot.get("sentAt")),
                    "proofRef": coerce_text(slot.get("proofPath")),
                    "blockedReason": coerce_text(slot.get("blockedReason")),
                    "failureClass": coerce_text(slot.get("failureClass")),
                    "queueId": coerce_text(slot.get("deliveryQueueId")),
                    "operatorMessageId": coerce_text(slot.get("operatorMessageId")),
                    "messageText": "",
                },
                intent_id=f"ti-{action_id}",
                index=index,
            )
        )
    aggregate = derive_intent_dispatch_aggregate(
        {
            "requestedDispatchCount": max(1, int(action.get("desiredDispatchCount") or 1)),
            "state": state,
            "proofRefs": [coerce_text(action.get("proofPath"))],
            "latestDispatchReason": coerce_text(action.get("blockedReason")),
            "blockedReason": coerce_text(action.get("blockedReason")),
        },
        schedule,
        current_time=now_dt(),
    )
    packet = action.get("deferredTaskPacket") if isinstance(action.get("deferredTaskPacket"), dict) else {}
    executor_key = coerce_text(packet.get("executorKey")) or "main_ctl_deferred_turn"
    return normalize_intent_record(
        {
            "temporalIntentId": f"ti-{action_id}",
            "sourceKind": coerce_text(action.get("sourceKind")) or "operator_prompt",
            "sourceRef": action_id,
            "sourceTurnId": coerce_text(action.get("sourceTurnId")),
            "sourceDirectiveId": coerce_text(action.get("sourceDirectiveId")),
            "domainKey": "operator_contact",
            "triggerKind": "long_silence" if action_kind == "long_silence_checkin" else "relative_window",
            "authorityClass": "contact_permission_active",
            "executorKey": executor_key,
            "sessionKey": coerce_text(action.get("sessionKey")),
            "channel": coerce_text(action.get("channel")) or "telegram",
            "summary": coerce_text(action.get("summary")),
            "createdAt": coerce_text(action.get("createdAt")),
            "updatedAt": coerce_text(action.get("updatedAt")),
            "windowStartAt": coerce_text(action.get("notBefore")),
            "windowEndAt": coerce_text(action.get("dueBy")),
            "nextEligibleAt": coerce_text(aggregate.get("nextEligibleAt")) or coerce_text(action.get("notBefore")),
            "cooldownUntil": coerce_text(action.get("cooldownUntil")),
            "late": bool(action.get("late")),
            "lateBySeconds": max(0, int(action.get("lateBySeconds") or 0)),
            "dueWindowMissed": bool(action.get("dueWindowMissed")),
            "deliveryTimingClass": coerce_text(action.get("deliveryTimingClass")),
            "requestedDispatchCount": max(1, int(action.get("desiredDispatchCount") or 1)),
            "completedDispatchCount": max(0, int(aggregate.get("completedDispatchCount") or 0)),
            "remainingDispatchCount": max(0, int(aggregate.get("remainingDispatchCount") or 0)),
            "state": {
                "eligible": "due",
                "sent": "dispatched",
                "blocked": "blocked_for_capability",
                "cancelled": "cancelled",
            }.get(coerce_text(aggregate.get("state")) or state, coerce_text(aggregate.get("state")) or state or "pending"),
            "latestDispatchResult": coerce_text(aggregate.get("latestDispatchResult")) or "none",
            "latestDispatchReason": coerce_text(aggregate.get("latestDispatchReason")),
            "reviewRequirementClass": coerce_text(action.get("reviewRequirementClass")),
            "permissionState": coerce_text(action.get("permissionState")),
            "blockedReason": coerce_text(aggregate.get("blockedReason")) or coerce_text(action.get("blockedReason")),
            "proofRequired": True,
            "proposalOnly": False,
            "supersedesTemporalIntentId": f"ti-{coerce_text(action.get('supersededByActionId'))}" if coerce_text(action.get("supersededByActionId")) else "",
            "proofRefs": coerce_string_list(aggregate.get("proofRefs"), max_items=16),
            "evidenceRefs": [str(TEMPORAL_EVENTS_REL), str(TIME_STATE_REL)],
            "originClass": normalize_origin_class(action.get("originClass"), "operator"),
            "visibilityClass": normalize_visibility_class(action.get("visibilityClass"), "operator_visible"),
            "originRef": normalize_origin_ref(action.get("originRef")),
            "dispatchSchedule": schedule,
            "metadata": {
                "projectionKind": "outbound_action",
                "projectionActionId": action_id,
                "actionKind": action_kind,
                "laneClass": coerce_text(action.get("laneClass")),
                "supersessionKey": coerce_text(action.get("supersessionKey")),
                "parallelGroupKey": coerce_text(action.get("parallelGroupKey")),
                "canonicalPromptText": coerce_text(action.get("canonicalPromptText")),
                "rawTransportPrompt": coerce_text(action.get("rawTransportPrompt")),
                "sourceSurface": coerce_text(action.get("sourceSurface")),
                "messageTimestamp": coerce_text(action.get("messageTimestamp")),
                "lastOperatorMessageId": coerce_text(action.get("lastOperatorMessageId")),
                "deliveryQueueId": coerce_text(action.get("deliveryQueueId")),
                "messageText": "",
                "messageTextPolicy": "realize_from_main_ctl_at_due_time",
                "deferredTaskPacket": me_anna_outbound_actions.deferred_task_packet_for_action(action),
                "preparationState": coerce_text(action.get("preparationState")),
                "preparedTitle": coerce_text(action.get("preparedTitle")),
                "preparedMessage": coerce_text(action.get("preparedMessage")),
                "preparedWhyNow": coerce_text(action.get("preparedWhyNow")),
                "preparedBoundedNextAction": coerce_text(action.get("preparedBoundedNextAction")),
                "preparedBackvoiceReviewId": coerce_text(action.get("preparedBackvoiceReviewId")),
                "preparedMainReviewId": coerce_text(action.get("preparedMainReviewId")),
                "preparedAt": coerce_text(action.get("preparedAt")),
                "graceExpiresAt": coerce_text(action.get("graceExpiresAt")),
                "late": bool(action.get("late")),
                "lateBySeconds": max(0, int(action.get("lateBySeconds") or 0)),
                "dueWindowMissed": bool(action.get("dueWindowMissed")),
                "deliveryTimingClass": coerce_text(action.get("deliveryTimingClass")),
                "commitTimingClass": coerce_text(action.get("commitTimingClass")),
                "commitRecordedAt": coerce_text(action.get("commitRecordedAt")),
                "commitLagSeconds": action.get("commitLagSeconds") or 0,
            },
        }
    )


def build_long_silence_signal(reciprocity_state: dict[str, Any], *, source_ref: str) -> dict[str, Any]:
    candidate = reciprocity_state.get("queuedCheckinCandidate") if isinstance(reciprocity_state.get("queuedCheckinCandidate"), dict) else {}
    due_now = bool(candidate.get("dueNow"))
    active = due_now or coerce_text(reciprocity_state.get("silenceClass")) == "long_silence"
    return normalize_signal_record(
        {
            "signalId": "signal-long-silence-checkin",
            "signalClass": "long_silence",
            "status": "active" if active else "inactive",
            "active": active,
            "thresholdSeconds": 0,
            "sourceKind": "operator_reciprocity",
            "sourceRef": source_ref,
            "targetDomainKey": "operator_contact",
            "evidenceRefs": ["brain/_state/lifecycle/operator-reciprocity-state.json"],
            "summary": "Long-silence signal is active from operator reciprocity timing." if active else "Long-silence signal is not active.",
            "lastEvaluatedAt": now_iso(),
        }
    )


def build_affect_signal_prompt(prompt: str, *, source_turn_id: str) -> dict[str, Any]:
    lowered = coerce_text(prompt).lower()
    phrases = [
        "when you miss me",
        "when you feel like it",
        "when you think i need it",
        "when you think i need you",
    ]
    if not any(phrase in lowered for phrase in phrases):
        return {}
    return normalize_signal_record(
        {
            "signalId": f"signal-affect-{text_hash(lowered)}",
            "signalClass": "operator_missing_affect",
            "status": "inactive",
            "active": False,
            "thresholdSeconds": 4 * 60 * 60,
            "sourceKind": "operator_prompt",
            "sourceRef": source_turn_id,
            "targetDomainKey": "operator_contact",
            "metadata": {"promptPreview": normalize_preview(prompt, 180), "activationRule": "operator_idle_seconds_ge_threshold"},
            "summary": "Affect trigger was normalized into the named signal operator_missing_affect.",
            "lastEvaluatedAt": now_iso(),
        }
    )


def build_affect_intent_from_signal(
    signal: dict[str, Any],
    *,
    session_key: str,
    source_turn_id: str,
    source_directive_id: str,
) -> dict[str, Any]:
    signal_id = coerce_text(signal.get("signalId"))
    return normalize_intent_record(
        {
            "temporalIntentId": f"ti-affect-{text_hash(signal_id or source_turn_id)}",
            "sourceKind": "operator_prompt",
            "sourceRef": source_turn_id,
            "sourceTurnId": source_turn_id,
            "sourceDirectiveId": source_directive_id,
            "domainKey": "operator_contact",
            "triggerKind": "affect_signal",
            "authorityClass": "contact_permission_active",
            "executorKey": "main_ctl_deferred_turn",
            "sessionKey": session_key,
            "channel": "telegram",
            "summary": "Contact me on the named affect signal only after the persisted signal becomes active.",
            "createdAt": now_iso(),
            "updatedAt": now_iso(),
            "requestedDispatchCount": 1,
            "completedDispatchCount": 0,
            "remainingDispatchCount": 1,
            "state": "pending",
            "permissionState": "active",
            "proofRequired": True,
            "signalRefs": [signal_id] if signal_id else [],
            "metadata": {
                "projectionKind": "outbound_action",
                "actionKind": "bounded_followup",
                "laneClass": "live_turn",
                "messageText": "",
                "messageTextPolicy": "realize_from_main_ctl_at_due_time",
            },
        }
    )


def build_approval_intent(queued_approval: dict[str, Any]) -> dict[str, Any]:
    proposal_key = coerce_text(queued_approval.get("proposalKey"))
    delivery_state = coerce_text(queued_approval.get("deliveryState")).lower()
    state = "blocked_for_approval"
    if delivery_state == "delivered":
        state = "dispatched"
    elif delivery_state == "queued_operator_message":
        state = "queued"
    elif delivery_state in {"queued_for_review", "queued_only"}:
        state = "pending"
    return normalize_intent_record(
        {
            "temporalIntentId": f"ti-approval-{text_hash(proposal_key or coerce_text(queued_approval.get('boundaryInstanceId')))}",
            "sourceKind": "approval_boundary",
            "sourceRef": proposal_key,
            "domainKey": "approval_request",
            "triggerKind": "state_condition",
            "authorityClass": "approval_required",
            "executorKey": "approval_review_queue",
            "summary": coerce_text(queued_approval.get("summary")) or "A bounded approval request remains active.",
            "createdAt": coerce_text(queued_approval.get("openedAt")) or now_iso(),
            "updatedAt": now_iso(),
            "windowStartAt": coerce_text(queued_approval.get("openedAt")) or now_iso(),
            "nextEligibleAt": coerce_text(queued_approval.get("nextEligibleAt")) or coerce_text(queued_approval.get("openedAt")) or now_iso(),
            "state": state,
            "reviewRequirementClass": coerce_text(queued_approval.get("reviewRequirementClass")),
            "blockedReason": "approval_review_pending" if state == "blocked_for_approval" else "",
            "proofRequired": True,
            "evidenceRefs": ["brain/_state/lifecycle/operator-reciprocity-state.json"],
            "metadata": {
                "projectionKind": "approval_request",
                "proposalKey": proposal_key,
                "proposalInstanceId": coerce_text(queued_approval.get("proposalInstanceId")),
                "boundaryInstanceId": coerce_text(queued_approval.get("boundaryInstanceId")),
                "approvalBoundary": coerce_text(queued_approval.get("approvalBoundary")),
                "approvalStopAt": coerce_text(queued_approval.get("approvalStopAt")),
                "deliveryQueueId": coerce_text(queued_approval.get("deliveryQueueId")),
                "operatorMessageId": coerce_text(queued_approval.get("operatorMessageId")),
                "title": coerce_text(queued_approval.get("title")),
                "reasonClass": coerce_text(queued_approval.get("reasonClass")),
                "sourceGapId": coerce_text(queued_approval.get("sourceGapId")),
            },
        }
    )


def build_long_silence_intent(queued_checkin: dict[str, Any]) -> dict[str, Any]:
    if coerce_text(queued_checkin.get("questionKey")) != "operator-long-silence-checkin":
        return {}
    opened_at = coerce_text(queued_checkin.get("openedAt")) or coerce_text(queued_checkin.get("nextEligibleAt")) or now_iso()
    next_eligible = coerce_text(queued_checkin.get("nextEligibleAt")) or opened_at
    state = "due" if bool(queued_checkin.get("dueNow")) else "scheduled"
    delivery_state = coerce_text(queued_checkin.get("deliveryState")).lower()
    if delivery_state == "delivered":
        state = "dispatched"
    elif delivery_state == "queued_operator_message":
        state = "queued"
    return normalize_intent_record(
        {
            "temporalIntentId": "ti-long-silence-checkin",
            "sourceKind": "reciprocity_migration",
            "sourceRef": coerce_text(queued_checkin.get("questionKey")) or "operator-long-silence-checkin",
            "domainKey": "operator_contact",
            "triggerKind": "long_silence",
            "authorityClass": "contact_permission_active",
            "executorKey": "main_ctl_deferred_turn",
            "summary": coerce_text(queued_checkin.get("summary")) or "Operator silence is prolonged; a bounded check-in is due.",
            "createdAt": opened_at,
            "updatedAt": now_iso(),
            "windowStartAt": next_eligible,
            "windowEndAt": "",
            "nextEligibleAt": next_eligible,
            "requestedDispatchCount": 1,
            "completedDispatchCount": 1 if state == "dispatched" else 0,
            "remainingDispatchCount": 0 if state == "dispatched" else 1,
            "state": state,
            "permissionState": "active",
            "blockedReason": coerce_text(queued_checkin.get("blockedBy")),
            "proofRequired": True,
            "signalRefs": ["signal-long-silence-checkin"],
            "metadata": {
                "projectionKind": "outbound_action",
                "projectionActionId": "oa-long-silence-checkin",
                "actionKind": "long_silence_checkin",
                "laneClass": "live_turn",
                "messageText": "",
                "messageTextPolicy": "realize_from_main_ctl_at_due_time",
                "deliveryQueueId": coerce_text(queued_checkin.get("deliveryQueueId")),
                "lastOperatorMessageId": coerce_text(queued_checkin.get("operatorMessageId")),
            },
            "dispatchSchedule": [
                {
                    "slotId": "ti-long-silence-checkin-slot-1",
                    "index": 0,
                    "windowStartAt": next_eligible,
                    "windowEndAt": "",
                    "state": "dispatched" if state == "dispatched" else "queued" if state == "queued" else "due" if state == "due" else "scheduled",
                    "queueId": coerce_text(queued_checkin.get("deliveryQueueId")),
                    "operatorMessageId": coerce_text(queued_checkin.get("operatorMessageId")),
                    "messageText": "",
                }
            ],
        }
    )


def build_stage_resume_intent(stage_resume_state: dict[str, Any]) -> dict[str, Any]:
    status = coerce_text(stage_resume_state.get("status")).lower()
    next_command = coerce_text(stage_resume_state.get("nextCommand"))
    if status not in {"ready", "continuing", "blocked"} or not next_command:
        return {}
    intent_state = "due" if status == "ready" and bool(stage_resume_state.get("autoContinueEligible")) else "blocked_for_capability" if status == "blocked" else "queued"
    return normalize_intent_record(
        {
            "temporalIntentId": f"ti-stage-{text_hash(next_command + coerce_text(stage_resume_state.get('resumeId')))}",
            "sourceKind": "stage_resume",
            "sourceRef": coerce_text(stage_resume_state.get("resumeId")),
            "domainKey": "internal_controller_task",
            "triggerKind": "state_condition",
            "authorityClass": "controller_internal",
            "executorKey": "stage_resume_continuation",
            "summary": coerce_text(stage_resume_state.get("summary")) or f"Continue stage with {next_command}.",
            "createdAt": coerce_text(stage_resume_state.get("lastAttemptAt")) or now_iso(),
            "updatedAt": now_iso(),
            "windowStartAt": now_iso(),
            "nextEligibleAt": now_iso(),
            "state": intent_state,
            "blockedReason": "" if intent_state != "blocked_for_capability" else "stage_resume_blocked",
            "proofRequired": True,
            "evidenceRefs": ["brain/_state/lifecycle/stage-resume-state.json"],
            "metadata": {
                "resumeId": coerce_text(stage_resume_state.get("resumeId")),
                "nextCommand": next_command,
                "nextStageNumber": int(stage_resume_state.get("nextStageNumber") or 0),
            },
        }
    )


def build_wake_intent(wake_request: dict[str, Any]) -> dict[str, Any]:
    wake_id = coerce_text(wake_request.get("wakeId"))
    if not wake_id:
        return {}
    status = coerce_text(wake_request.get("status")).lower()
    intent_state = "due" if status in {"pending", "active"} else "queued" if status == "consuming" else "dispatched" if status == "completed" else "failed" if status == "failed" else "pending"
    detail = wake_request.get("detail") if isinstance(wake_request.get("detail"), dict) else {}
    return normalize_intent_record(
        {
            "temporalIntentId": f"ti-wake-{wake_id}",
            "sourceKind": "wake_queue",
            "sourceRef": wake_id,
            "domainKey": "consult_followup",
            "triggerKind": "state_condition",
            "authorityClass": "controller_internal",
            "executorKey": "wake_queue_consume",
            "summary": coerce_text(wake_request.get("summary")) or "A wake-backed consult followup is pending.",
            "createdAt": coerce_text(wake_request.get("createdAt")) or now_iso(),
            "updatedAt": now_iso(),
            "windowStartAt": coerce_text(wake_request.get("createdAt")) or now_iso(),
            "nextEligibleAt": coerce_text(detail.get("retryAfterAt")) or now_iso(),
            "state": intent_state,
            "blockedReason": "" if intent_state != "failed" else coerce_text(detail.get("lastFailureReason")),
            "proofRequired": True,
            "evidenceRefs": ["brain/_state/lifecycle/wake-state.json"],
            "metadata": {
                "wakeId": wake_id,
                "targetLane": coerce_text(wake_request.get("targetLane")),
                "reason": coerce_text(wake_request.get("reason")),
            },
        }
    )


def merge_intents(existing: list[dict[str, Any]], derived: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged = {coerce_text(item.get("temporalIntentId")): normalize_intent_record(item) for item in existing if isinstance(item, dict) and coerce_text(item.get("temporalIntentId"))}
    for item in derived:
        if not isinstance(item, dict):
            continue
        normalized = normalize_intent_record(item)
        intent_id = coerce_text(normalized.get("temporalIntentId"))
        if not intent_id:
            continue
        prior = merged.get(intent_id, {})
        if prior and coerce_text(prior.get("state")) in TERMINAL_STATES and coerce_text(normalized.get("state")) not in TERMINAL_STATES:
            normalized["state"] = coerce_text(prior.get("state"))
        merged[intent_id] = normalize_intent_record(
            {
                **prior,
                **normalized,
                "temporalWorkflowId": coerce_text(normalized.get("temporalWorkflowId")) or coerce_text(prior.get("temporalWorkflowId")),
                "temporalRunId": coerce_text(normalized.get("temporalRunId")) or coerce_text(prior.get("temporalRunId")),
                "temporalMirrorState": coerce_text(normalized.get("temporalMirrorState")) or coerce_text(prior.get("temporalMirrorState")),
                "lastTemporalSyncAt": coerce_text(normalized.get("lastTemporalSyncAt")) or coerce_text(prior.get("lastTemporalSyncAt")),
                "temporalExecutionSummary": coerce_text(normalized.get("temporalExecutionSummary")) or coerce_text(prior.get("temporalExecutionSummary")),
            }
        )
    return list(merged.values())


def evaluate_signal_activity(signal: dict[str, Any], *, operator_idle_minutes: int) -> dict[str, Any]:
    current = normalize_signal_record(signal)
    threshold_seconds = max(0, int(current.get("thresholdSeconds") or 0))
    active = bool(current.get("active"))
    if coerce_text(current.get("signalClass")) == "operator_missing_affect":
        active = operator_idle_minutes * 60 >= threshold_seconds > 0
    current["active"] = active
    current["status"] = "active" if active else "inactive"
    current["lastEvaluatedAt"] = now_iso()
    return current


def evaluate_intent(
    intent: dict[str, Any],
    *,
    signals_by_id: dict[str, dict[str, Any]],
    current_time: datetime,
) -> dict[str, Any]:
    current = normalize_intent_record(intent)
    schedule = current.get("dispatchSchedule") if isinstance(current.get("dispatchSchedule"), list) else []
    if schedule:
        aggregate = derive_intent_dispatch_aggregate(current, schedule, current_time=current_time)
        current["completedDispatchCount"] = max(0, int(aggregate.get("completedDispatchCount") or 0))
        current["remainingDispatchCount"] = max(0, int(aggregate.get("remainingDispatchCount") or 0))
        current["nextEligibleAt"] = coerce_text(aggregate.get("nextEligibleAt")) or coerce_text(current.get("nextEligibleAt"))
        current["latestDispatchResult"] = coerce_text(aggregate.get("latestDispatchResult")) or coerce_text(current.get("latestDispatchResult"))
        current["latestDispatchReason"] = coerce_text(aggregate.get("latestDispatchReason")) or coerce_text(current.get("latestDispatchReason"))
        current["blockedReason"] = coerce_text(aggregate.get("blockedReason")) or coerce_text(current.get("blockedReason"))
        current["proofRefs"] = coerce_string_list(aggregate.get("proofRefs"), max_items=16)
        current["state"] = coerce_text(aggregate.get("state")) or coerce_text(current.get("state"))
    if coerce_text(current.get("state")) in TERMINAL_STATES:
        current["updatedAt"] = coerce_text(current.get("updatedAt")) or coerce_text(current.get("createdAt")) or now_iso()
        return current
    signal_refs = [signals_by_id.get(item) for item in coerce_string_list(current.get("signalRefs"), max_items=8)]
    if signal_refs and not any(bool(item and item.get("active")) for item in signal_refs):
        current["state"] = "pending"
        current["nextEligibleAt"] = ""
        current["updatedAt"] = now_iso()
        return current
    start_dt = parse_iso(current.get("windowStartAt"))
    end_dt = parse_iso(current.get("windowEndAt"))
    metadata = current.get("metadata") if isinstance(current.get("metadata"), dict) else {}
    executor_key = coerce_text(current.get("executorKey"))
    grace_dt = parse_iso(metadata.get("graceExpiresAt")) if executor_key == "main_ctl_deferred_turn" else None
    effective_expiry_dt = grace_dt if grace_dt and (end_dt is None or grace_dt > end_dt) else end_dt
    slot_due_at = next_pending_slot_due_at(current, current_time=current_time)
    slot_due_dt = parse_iso(slot_due_at)
    lateness = window_lateness_metadata(current.get("windowEndAt"), current_time=current_time)
    current["late"] = bool(lateness.get("late"))
    current["lateBySeconds"] = max(0, int(lateness.get("lateBySeconds") or 0))
    current["dueWindowMissed"] = bool(lateness.get("dueWindowMissed"))
    current["deliveryTimingClass"] = coerce_text(lateness.get("deliveryTimingClass"))
    if current["late"]:
        metadata["late"] = current["late"]
        metadata["lateBySeconds"] = current["lateBySeconds"]
        metadata["dueWindowMissed"] = current["dueWindowMissed"]
        metadata["deliveryTimingClass"] = current["deliveryTimingClass"]
        current["metadata"] = metadata
    has_queued_slot = any(
        isinstance(slot, dict) and coerce_text(slot.get("state")) == "queued"
        for slot in schedule
    )
    if effective_expiry_dt and current_time > effective_expiry_dt and int(current.get("remainingDispatchCount") or 0) > 0 and not has_queued_slot:
        if executor_key in {"operator_message_delivery", "main_ctl_deferred_turn"}:
            current["state"] = "due"
            current["blockedReason"] = ""
            current["latestDispatchResult"] = "none"
            current["latestDispatchReason"] = "late_catchup_owed"
            current["nextEligibleAt"] = now_iso()
            current["updatedAt"] = now_iso()
            return current
        current["state"] = "expired"
        current["blockedReason"] = current.get("blockedReason") or (
            "execution_grace_elapsed" if grace_dt and effective_expiry_dt == grace_dt else "due_window_elapsed"
        )
        current["latestDispatchResult"] = "failure"
        current["latestDispatchReason"] = current["blockedReason"]
        current["nextEligibleAt"] = ""
        current["updatedAt"] = now_iso()
        return current
    if slot_due_dt and slot_due_dt <= current_time:
        if coerce_text(current.get("state")) not in {"queued", "dispatched", "blocked_for_approval", "blocked_for_capability"}:
            current["state"] = "due"
    else:
        if start_dt and current_time >= start_dt:
            if coerce_text(current.get("state")) not in {"queued", "dispatched", "partially_dispatched"}:
                current["state"] = "due"
        else:
            if coerce_text(current.get("state")) in {"pending", "due"}:
                current["state"] = "scheduled" if start_dt else "pending"
    if current.get("state") in {"pending", "scheduled", "partially_dispatched"}:
        current["nextEligibleAt"] = slot_due_at or coerce_text(current.get("windowStartAt"))
    else:
        current["nextEligibleAt"] = slot_due_at or now_iso()
    current["updatedAt"] = now_iso()
    return current


def next_pending_slot_due_at(intent: dict[str, Any], *, current_time: datetime) -> str:
    current = normalize_intent_record(intent)
    candidates: list[datetime] = []
    schedule = current.get("dispatchSchedule") if isinstance(current.get("dispatchSchedule"), list) else []
    for slot in schedule:
        if not isinstance(slot, dict):
            continue
        normalized_slot = normalize_dispatch_slot(slot, intent_id=coerce_text(current.get("temporalIntentId")) or "intent", index=int(slot.get("index") or 0))
        slot_state = coerce_text(normalized_slot.get("state")).lower()
        if slot_state in {"queued", "dispatched", "failed", "expired", "cancelled", "superseded"}:
            continue
        slot_start = parse_iso(normalized_slot.get("windowStartAt")) or parse_iso(current.get("windowStartAt"))
        if not slot_start:
            continue
        candidates.append(current_time if slot_start <= current_time else slot_start)
    if candidates:
        return min(candidates).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    fallback_dt = parse_iso(current.get("nextEligibleAt")) or parse_iso(current.get("windowStartAt"))
    if not fallback_dt:
        return ""
    return (current_time if fallback_dt <= current_time else fallback_dt).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def build_index(intents: list[dict[str, Any]], *, current_time: datetime) -> dict[str, Any]:
    due_now: list[dict[str, Any]] = []
    due_soon: list[dict[str, Any]] = []
    expired_recently: list[dict[str, Any]] = []
    pending_count = 0
    scheduled_count = 0
    due_count = 0
    failed_count = 0
    expired_count = 0
    soon_cutoff = current_time + timedelta(minutes=15)
    for item in intents:
        intent = normalize_intent_record(item)
        state = coerce_text(intent.get("state"))
        if state == "pending":
            pending_count += 1
        elif state == "scheduled":
            scheduled_count += 1
        elif state == "due":
            due_count += 1
            due_now.append({"temporalIntentId": intent.get("temporalIntentId"), "domainKey": intent.get("domainKey"), "summary": intent.get("summary")})
        elif state == "failed":
            failed_count += 1
        elif state == "expired":
            expired_count += 1
            expired_recently.append({"temporalIntentId": intent.get("temporalIntentId"), "domainKey": intent.get("domainKey"), "summary": intent.get("summary")})
        start_dt = parse_iso(intent.get("windowStartAt"))
        if state in {"pending", "scheduled"} and start_dt and start_dt <= soon_cutoff:
            due_soon.append({"temporalIntentId": intent.get("temporalIntentId"), "domainKey": intent.get("domainKey"), "summary": intent.get("summary")})
    summary = (
        f"Temporal law tracks {len(intents)} intent(s): {due_count} due, {scheduled_count} scheduled, "
        f"{expired_count} expired, {failed_count} failed."
    )
    return {
        "kind": "temporal_index",
        "available": True,
        "dueNow": due_now[:12],
        "dueSoon": due_soon[:12],
        "expiredRecently": expired_recently[:12],
        "pendingCount": pending_count,
        "scheduledCount": scheduled_count,
        "dueCount": due_count,
        "failedCount": failed_count,
        "expiredCount": expired_count,
        "summary": normalize_preview(summary, 220),
        "statePath": str(TEMPORAL_INDEX_REL),
        "lastUpdatedAt": now_iso(),
    }


def projection_action_from_intent(intent: dict[str, Any]) -> dict[str, Any]:
    current = normalize_intent_record(intent)
    metadata = current.get("metadata") if isinstance(current.get("metadata"), dict) else {}
    action_id = coerce_text(metadata.get("projectionActionId")) or coerce_text(current.get("temporalIntentId")).replace("ti-", "oa-", 1)
    action_kind = coerce_text(metadata.get("actionKind")) or (
        "long_silence_checkin"
        if coerce_text(current.get("triggerKind")) == "long_silence"
        else "bounded_followup"
        if coerce_text(current.get("triggerKind")) == "affect_signal"
        else "timed_commitment"
    )
    slots: list[dict[str, Any]] = []
    for index, slot in enumerate(current.get("dispatchSchedule") if isinstance(current.get("dispatchSchedule"), list) else []):
        if not isinstance(slot, dict):
            continue
        state = coerce_text(slot.get("state"))
        slots.append(
            {
                "slotId": coerce_text(slot.get("slotId")),
                "index": index,
                "notBefore": coerce_text(slot.get("windowStartAt")),
                "dueBy": coerce_text(slot.get("windowEndAt")),
                "late": bool(slot.get("late")),
                "lateBySeconds": max(0, int(slot.get("lateBySeconds") or 0)),
                "dueWindowMissed": bool(slot.get("dueWindowMissed")),
                "deliveryTimingClass": coerce_text(slot.get("deliveryTimingClass")),
                "state": {
                    "dispatched": "sent",
                    "due": "eligible",
                    "scheduled": "pending",
                    "blocked_for_capability": "blocked",
                    "blocked_for_approval": "blocked",
                }.get(state, state or "pending"),
                "operatorMessageId": coerce_text(slot.get("operatorMessageId")),
                "deliveryQueueId": coerce_text(slot.get("queueId")),
                "proofPath": coerce_text(slot.get("proofRef")),
                "messageText": "",
                "attemptedAt": coerce_text(slot.get("attemptedAt")),
                "sentAt": coerce_text(slot.get("dispatchedAt")),
                "blockedReason": coerce_text(slot.get("blockedReason")),
                "failureClass": coerce_text(slot.get("failureClass")),
            }
        )
    completed_count = len([item for item in slots if coerce_text(item.get("state")) == "sent"])
    return {
        "actionId": action_id,
        "actionKind": action_kind,
        "laneClass": coerce_text(metadata.get("laneClass")),
        "supersessionKey": coerce_text(metadata.get("supersessionKey")),
        "parallelGroupKey": coerce_text(metadata.get("parallelGroupKey")),
        "sessionKey": coerce_text(current.get("sessionKey")),
        "sourceDirectiveId": coerce_text(current.get("sourceDirectiveId")),
        "sourceTurnId": coerce_text(current.get("sourceTurnId")),
        "sourceCommitmentId": "",
        "canonicalPromptText": coerce_text(metadata.get("canonicalPromptText")),
        "rawTransportPrompt": coerce_text(metadata.get("rawTransportPrompt")),
        "sourceSurface": coerce_text(metadata.get("sourceSurface")),
        "messageTimestamp": coerce_text(metadata.get("messageTimestamp")),
        "channel": coerce_text(current.get("channel")) or "telegram",
        "permissionState": coerce_text(current.get("permissionState")) or "active",
        "reviewRequirementClass": coerce_text(current.get("reviewRequirementClass")) or "none",
        "priority": 900 if action_kind == "timed_commitment" else 700 if action_kind == "bounded_followup" else 300,
        "notBefore": coerce_text(current.get("windowStartAt")),
        "dueBy": coerce_text(current.get("windowEndAt")),
        "late": bool(current.get("late")) or bool(metadata.get("late")),
        "lateBySeconds": max(0, int(current.get("lateBySeconds") or metadata.get("lateBySeconds") or 0)),
        "dueWindowMissed": bool(current.get("dueWindowMissed")) or bool(metadata.get("dueWindowMissed")),
        "deliveryTimingClass": coerce_text(current.get("deliveryTimingClass")) or coerce_text(metadata.get("deliveryTimingClass")),
        "desiredDispatchCount": int(current.get("requestedDispatchCount") or 1),
        "completedDispatchCount": completed_count,
        "cooldownUntil": coerce_text(current.get("cooldownUntil")),
        "state": {
            "dispatched": "sent",
            "due": "eligible",
            "scheduled": "pending",
            "blocked_for_capability": "blocked",
            "blocked_for_approval": "blocked",
        }.get(coerce_text(current.get("state")), coerce_text(current.get("state")) or "pending"),
        "blockedReason": coerce_text(current.get("blockedReason")),
        "lastOperatorMessageId": coerce_text(metadata.get("lastOperatorMessageId")) or next((coerce_text(item.get("operatorMessageId")) for item in slots if coerce_text(item.get("operatorMessageId"))), ""),
        "deliveryQueueId": coerce_text(metadata.get("deliveryQueueId")) or next((coerce_text(item.get("deliveryQueueId")) for item in slots if coerce_text(item.get("deliveryQueueId"))), ""),
        "proofPath": coerce_text(next((coerce_text(item.get("proofPath")) for item in slots if coerce_text(item.get("proofPath"))), "")),
        "summary": coerce_text(current.get("summary")),
        "dispatchSchedule": slots,
        "deferredTaskPacket": me_anna_outbound_actions.normalize_deferred_task_packet(
            metadata.get("deferredTaskPacket") if isinstance(metadata.get("deferredTaskPacket"), dict) else {}
        ) if isinstance(metadata.get("deferredTaskPacket"), dict) else me_anna_outbound_actions.deferred_task_packet_for_action(
            {
                "actionId": action_id,
                "actionKind": action_kind,
                "summary": coerce_text(current.get("summary")),
                "sourceTurnId": coerce_text(current.get("sourceTurnId")),
                "sourceDirectiveId": coerce_text(current.get("sourceDirectiveId")),
                "createdAt": coerce_text(current.get("createdAt")),
            }
        ),
        "createdAt": coerce_text(current.get("createdAt")),
        "updatedAt": coerce_text(current.get("updatedAt")),
        "supersededByActionId": coerce_text(current.get("supersedesTemporalIntentId")).replace("ti-", "oa-", 1) if coerce_text(current.get("supersedesTemporalIntentId")) else "",
        "cancelledReason": "",
        "sourceKind": coerce_text(current.get("sourceKind")),
        "originClass": normalize_origin_class(current.get("originClass"), "operator"),
        "visibilityClass": normalize_visibility_class(current.get("visibilityClass"), "operator_visible"),
        "originRef": normalize_origin_ref(current.get("originRef")),
        "preparationState": coerce_text(metadata.get("preparationState")) or "none",
        "preparedTitle": coerce_text(metadata.get("preparedTitle")),
        "preparedMessage": coerce_text(metadata.get("preparedMessage")),
        "preparedWhyNow": coerce_text(metadata.get("preparedWhyNow")),
        "preparedBoundedNextAction": coerce_text(metadata.get("preparedBoundedNextAction")),
        "preparedBackvoiceReviewId": coerce_text(metadata.get("preparedBackvoiceReviewId")),
        "preparedMainReviewId": coerce_text(metadata.get("preparedMainReviewId")),
        "preparedAt": coerce_text(metadata.get("preparedAt")),
        "graceExpiresAt": coerce_text(metadata.get("graceExpiresAt")),
        "commitTimingClass": coerce_text(metadata.get("commitTimingClass")),
        "commitRecordedAt": coerce_text(metadata.get("commitRecordedAt")),
        "commitLagSeconds": metadata.get("commitLagSeconds") or 0,
    }


def project_outbound_actions(workspace: pathlib.Path, intents: list[dict[str, Any]]) -> dict[str, Any]:
    import me_anna_outbound_actions

    actions = [
        projection_action_from_intent(item)
        for item in intents
        if coerce_text((item.get("metadata") if isinstance(item.get("metadata"), dict) else {}).get("projectionKind")) == "outbound_action"
    ]
    state = me_anna_outbound_actions.state_for_actions(actions)
    me_anna_outbound_actions.write_state(workspace, state)
    return state


def due_task_registry_state_from_intent(intent: dict[str, Any]) -> str:
    normalized = normalize_intent_record(intent if isinstance(intent, dict) else {})
    state = coerce_text(normalized.get("state"))
    if state in {"dispatched"}:
        return "completed"
    if state in {"queued"}:
        return "executing"
    if state in {"failed", "expired"}:
        return "failed"
    if state in {"cancelled", "superseded"}:
        return "cancelled"
    return "scheduled" if state in {"scheduled", "due", "pending", "partially_dispatched", "blocked_for_approval", "blocked_for_capability"} else "pending"


def build_due_task_temporal_intent(
    packet: dict[str, Any],
    *,
    session_key: str,
    trigger_kind: str,
    window_start_at: str,
    window_end_at: str,
    summary: str,
    source_ref: str,
    source_turn_id: str,
    source_directive_id: str,
    channel: str = "telegram",
) -> dict[str, Any]:
    normalized_packet = me_anna_due_tasks.normalize_due_task_packet(packet)
    payload = normalized_packet.get("payload") if isinstance(normalized_packet.get("payload"), dict) else {}
    task_class = coerce_text(normalized_packet.get("taskClass"))
    if task_class == "directive_state_write_due_task":
        domain_key = coerce_text(payload.get("directiveDomain")) or "operational_policy"
        authority_class = "operator_directive_timed"
        executor_key = "directive_state_write"
    elif task_class == "deferred_live_turn_due_task":
        domain_key = "operator_contact"
        authority_class = "operator_instruction"
        executor_key = "main_ctl_deferred_turn"
    else:
        domain_key = "operator_contact"
        authority_class = "contact_permission_active"
        executor_key = "main_ctl_deferred_turn"
    start_at = coerce_text(window_start_at) or now_iso()
    end_at = coerce_text(window_end_at)
    if not end_at and start_at:
        start_dt = parse_iso(start_at) or now_dt()
        end_at = (start_dt + timedelta(minutes=1)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    return normalize_intent_record(
        {
            "temporalIntentId": f"ti-{coerce_text(normalized_packet.get('packetId'))}",
            "sourceKind": "operator_prompt",
            "sourceRef": source_ref or coerce_text(normalized_packet.get("packetId")),
            "sourceTurnId": source_turn_id or coerce_text(normalized_packet.get("sourceTurnId")),
            "sourceDirectiveId": source_directive_id or coerce_text(normalized_packet.get("sourceDirectiveId")),
            "domainKey": domain_key,
            "triggerKind": coerce_text(trigger_kind) or "state_condition",
            "authorityClass": authority_class,
            "executorKey": executor_key,
            "sessionKey": coerce_text(session_key),
            "channel": coerce_text(channel) or "telegram",
            "summary": coerce_text(summary) or coerce_text(normalized_packet.get("canonicalIntentSummary")) or coerce_text(normalized_packet.get("originalPromptText")),
            "createdAt": coerce_text(normalized_packet.get("createdAt")) or now_iso(),
            "updatedAt": now_iso(),
            "windowStartAt": start_at,
            "windowEndAt": end_at,
            "nextEligibleAt": start_at,
            "requestedDispatchCount": 1,
            "completedDispatchCount": 0,
            "remainingDispatchCount": 1,
            "state": "pending",
            "permissionState": "active",
            "proofRequired": True,
            "evidenceRefs": [str(TEMPORAL_EVENTS_REL), str(TIME_STATE_REL)],
            "originClass": normalize_origin_class(normalized_packet.get("originClass"), "system"),
            "visibilityClass": normalize_visibility_class(normalized_packet.get("visibilityClass"), "internal_only"),
            "originRef": normalize_origin_ref(normalized_packet.get("originRef")),
            "metadata": {
                "projectionKind": "deferred_due_task",
                "dueTaskPacket": normalized_packet,
                "dueTaskPacketId": coerce_text(normalized_packet.get("packetId")),
                "taskClass": task_class,
                "laneClass": coerce_text(normalized_packet.get("laneClass")),
                "canonicalPromptText": coerce_text(normalized_packet.get("canonicalPromptText")),
                "rawTransportPrompt": coerce_text(normalized_packet.get("rawTransportPrompt")),
                "sourceSurface": coerce_text(normalized_packet.get("sourceSurface")),
                "messageTimestamp": coerce_text(normalized_packet.get("messageTimestamp")),
                "directiveDomain": coerce_text(payload.get("directiveDomain")),
                "directiveSubjectKey": coerce_text(payload.get("directiveSubjectKey")),
            },
        }
    )


def sync_due_task_intent(
    workspace: pathlib.Path,
    packet: dict[str, Any],
    *,
    session_key: str,
    trigger_kind: str,
    window_start_at: str,
    window_end_at: str,
    summary: str,
    source_ref: str,
    source_turn_id: str,
    source_directive_id: str,
    channel: str = "telegram",
) -> dict[str, Any]:
    current_state = load_intent_state(workspace)
    existing = current_state.get("entries") if isinstance(current_state.get("entries"), list) else []
    normalized_packet = me_anna_due_tasks.normalize_due_task_packet(packet)
    intent = build_due_task_temporal_intent(
        normalized_packet,
        session_key=session_key,
        trigger_kind=trigger_kind,
        window_start_at=window_start_at,
        window_end_at=window_end_at,
        summary=summary,
        source_ref=source_ref,
        source_turn_id=source_turn_id,
        source_directive_id=source_directive_id,
        channel=channel,
    )
    merged = merge_intents(existing, [intent])
    write_intent_state(
        workspace,
        {
            "kind": "temporal_intents",
            "available": True,
            "entries": merged,
            "summary": normalize_preview(f"Temporal law tracks {len(merged)} intent(s).", 220),
            "statePath": str(TEMPORAL_INTENTS_REL),
            "lastUpdatedAt": now_iso(),
        },
    )
    project_outbound_actions(workspace, merged)
    append_temporal_event(
        workspace,
        {
            "temporalIntentId": coerce_text(intent.get("temporalIntentId")),
            "eventKind": "intent_synced_from_due_task",
            "detail": {
                "sourceRef": source_ref,
                "packetId": coerce_text(normalized_packet.get("packetId")),
                "executorKey": coerce_text(intent.get("executorKey")),
            },
            "summary": f"Temporal intent {coerce_text(intent.get('temporalIntentId'))} synced from deferred due task {coerce_text(normalized_packet.get('packetId'))}.",
        },
    )
    write_index_state(workspace, build_index(merged, current_time=now_dt()))
    write_law_state(
        workspace,
        {
            **default_law_state(),
            "activeIntentCount": len([item for item in merged if coerce_text(item.get("state")) not in TERMINAL_STATES]),
            "activeSignalCount": len([item for item in load_signal_state(workspace).get("entries", []) if bool(item.get("active"))]),
            "executorCoverage": {
                "operator_message_delivery": True,
                "main_ctl_deferred_turn": True,
                "approval_review_queue": True,
                "directive_state_write": True,
                "wake_queue_consume": True,
                "stage_resume_continuation": True,
            },
            "summary": normalize_preview("Temporal law is active with temporal_intents as canonical owner and controller-owned due tasks linked as timed executors.", 220),
            "lastUpdatedAt": now_iso(),
        },
    )
    write_time_state(workspace, build_time_state())
    sync_body_alarm(workspace)
    refreshed_intent = intent
    try:
        import me_anna_temporal_mirror as temporal_mirror

        temporal_mirror.auto_sync_temporal_mirror(
            workspace,
            source_ref=source_ref or coerce_text(intent.get("temporalIntentId")) or "sync_due_task_intent",
            temporal_intent_id=coerce_text(intent.get("temporalIntentId")),
        )
        refreshed_state = load_intent_state(workspace)
        refreshed_entries = refreshed_state.get("entries") if isinstance(refreshed_state.get("entries"), list) else []
        refreshed_intent = next(
            (
                normalize_intent_record(item)
                for item in refreshed_entries
                if isinstance(item, dict) and coerce_text(item.get("temporalIntentId")) == coerce_text(intent.get("temporalIntentId"))
            ),
            intent,
        )
    except Exception as exc:
        append_temporal_event(
            workspace,
            {
                "temporalIntentId": coerce_text(intent.get("temporalIntentId")),
                "eventKind": "intent_temporal_mirror_sync_failed",
                "detail": {"sourceRef": source_ref, "error": f"{type(exc).__name__}: {exc}"},
                "summary": f"Temporal mirror auto-sync failed for {coerce_text(intent.get('temporalIntentId'))}.",
            },
        )
    me_anna_due_tasks.sync_due_task_packet(
        workspace,
        normalized_packet,
        state=due_task_registry_state_from_intent(refreshed_intent),
        session_key=coerce_text(session_key),
        summary=coerce_text(summary) or coerce_text(normalized_packet.get("canonicalIntentSummary")),
        temporal_intent_id=coerce_text(refreshed_intent.get("temporalIntentId")),
        workflow_id=coerce_text(refreshed_intent.get("temporalWorkflowId")),
        workflow_run_id=coerce_text(refreshed_intent.get("temporalRunId")),
        source_ref=source_ref or coerce_text(normalized_packet.get("packetId")),
    )
    return refreshed_intent


def update_temporal_intent(
    workspace: pathlib.Path,
    temporal_intent_id: str,
    *,
    state: str | None = None,
    blocked_reason: str | None = None,
    latest_dispatch_result: str | None = None,
    latest_dispatch_reason: str | None = None,
    completed_dispatch_count: int | None = None,
    remaining_dispatch_count: int | None = None,
    next_eligible_at: str | None = None,
    proof_refs: list[str] | None = None,
    summary: str | None = None,
    metadata_patch: dict[str, Any] | None = None,
    source_ref: str = "",
    event_kind: str = "intent_updated",
) -> dict[str, Any]:
    target_id = normalize_temporal_intent_ref(temporal_intent_id)
    current_state = load_intent_state(workspace)
    entries = current_state.get("entries") if isinstance(current_state.get("entries"), list) else []
    updated: dict[str, Any] = {}
    merged_entries: list[dict[str, Any]] = []
    for item in entries:
        normalized = normalize_intent_record(item)
        if coerce_text(normalized.get("temporalIntentId")) != target_id:
            merged_entries.append(normalized)
            continue
        if state is not None:
            normalized["state"] = coerce_text(state)
        if blocked_reason is not None:
            normalized["blockedReason"] = coerce_text(blocked_reason)
        if latest_dispatch_result is not None:
            normalized["latestDispatchResult"] = coerce_text(latest_dispatch_result)
        if latest_dispatch_reason is not None:
            normalized["latestDispatchReason"] = coerce_text(latest_dispatch_reason)
        if completed_dispatch_count is not None:
            normalized["completedDispatchCount"] = max(0, int(completed_dispatch_count))
        if remaining_dispatch_count is not None:
            normalized["remainingDispatchCount"] = max(0, int(remaining_dispatch_count))
        if next_eligible_at is not None:
            normalized["nextEligibleAt"] = coerce_text(next_eligible_at)
        if proof_refs is not None:
            normalized["proofRefs"] = dedupe_strings(proof_refs, max_items=16)
        if summary is not None:
            normalized["summary"] = normalize_preview(summary, 280)
        if isinstance(metadata_patch, dict) and metadata_patch:
            metadata = normalized.get("metadata") if isinstance(normalized.get("metadata"), dict) else {}
            normalized["metadata"] = {**metadata, **metadata_patch}
        normalized["updatedAt"] = now_iso()
        updated = normalize_intent_record(normalized)
        merged_entries.append(updated)
    if not updated:
        return {}
    write_intent_state(
        workspace,
        {
            "kind": "temporal_intents",
            "available": True,
            "entries": merged_entries,
            "summary": normalize_preview(f"Temporal law tracks {len(merged_entries)} intent(s).", 220),
            "statePath": str(TEMPORAL_INTENTS_REL),
            "lastUpdatedAt": now_iso(),
        },
    )
    project_outbound_actions(workspace, merged_entries)
    append_temporal_event(
        workspace,
        {
            "temporalIntentId": target_id,
            "eventKind": event_kind,
            "detail": {"sourceRef": source_ref or target_id, "executorKey": coerce_text(updated.get("executorKey"))},
            "summary": f"Temporal intent {target_id} updated to {coerce_text(updated.get('state'))}.",
        },
    )
    write_index_state(workspace, build_index(merged_entries, current_time=now_dt()))
    write_law_state(
        workspace,
        {
            **default_law_state(),
            "activeIntentCount": len([item for item in merged_entries if coerce_text(item.get("state")) not in TERMINAL_STATES]),
            "activeSignalCount": len([item for item in load_signal_state(workspace).get("entries", []) if bool(item.get("active"))]),
            "executorCoverage": {
                "operator_message_delivery": True,
                "main_ctl_deferred_turn": True,
                "approval_review_queue": True,
                "directive_state_write": True,
                "wake_queue_consume": True,
                "stage_resume_continuation": True,
            },
            "summary": normalize_preview("Temporal law is active with temporal_intents as canonical owner and controller-owned due tasks linked as timed executors.", 220),
            "lastUpdatedAt": now_iso(),
        },
    )
    write_time_state(workspace, build_time_state())
    sync_body_alarm(workspace)
    try:
        import me_anna_temporal_mirror as temporal_mirror

        temporal_mirror.auto_sync_temporal_mirror(
            workspace,
            source_ref=source_ref or target_id,
            temporal_intent_id=target_id,
        )
    except Exception:
        pass
    return updated


def sync_outbound_action(
    workspace: pathlib.Path,
    action: dict[str, Any],
    *,
    source_ref: str,
    conn: sqlite3.Connection | None = None,
) -> dict[str, Any]:
    current_state = load_intent_state(workspace)
    existing = current_state.get("entries") if isinstance(current_state.get("entries"), list) else []
    intent = build_outbound_temporal_intent(action)
    merged = merge_intents(existing, [intent])
    write_intent_state(
        workspace,
        {
            "kind": "temporal_intents",
            "available": True,
            "entries": merged,
            "summary": normalize_preview(f"Temporal law tracks {len(merged)} intent(s).", 220),
            "statePath": str(TEMPORAL_INTENTS_REL),
            "lastUpdatedAt": now_iso(),
        },
    )
    project_outbound_actions(workspace, merged)
    append_temporal_event(
        workspace,
        {
            "temporalIntentId": coerce_text(intent.get("temporalIntentId")),
            "eventKind": "intent_synced_from_outbound_action",
            "detail": {"sourceRef": source_ref, "actionId": coerce_text(action.get("actionId"))},
            "summary": f"Temporal intent {coerce_text(intent.get('temporalIntentId'))} synced from outbound action {coerce_text(action.get('actionId'))}.",
        },
    )
    write_index_state(workspace, build_index(merged, current_time=now_dt()))
    write_law_state(
        workspace,
        {
            **default_law_state(),
            "activeIntentCount": len([item for item in merged if coerce_text(item.get("state")) not in TERMINAL_STATES]),
            "activeSignalCount": len([item for item in load_signal_state(workspace).get("entries", []) if bool(item.get("active"))]),
            "executorCoverage": {
                "operator_message_delivery": True,
                "main_ctl_deferred_turn": True,
                "approval_review_queue": True,
                "directive_state_write": True,
                "wake_queue_consume": True,
                "stage_resume_continuation": True,
            },
            "summary": normalize_preview("Temporal law is active with temporal_intents as canonical owner and outbound_action as a compatibility projection.", 220),
            "lastUpdatedAt": now_iso(),
        },
    )
    write_time_state(workspace, build_time_state())
    alarm_result: dict[str, Any]
    try:
        alarm_result = sync_body_alarm_with_conn(conn, workspace) if conn is not None else sync_body_alarm(workspace)
    except sqlite3.OperationalError as exc:
        alarm_result = {
            "status": "SKIP",
            "reason": f"body_alarm_sync_skipped:{exc}",
            "planId": TEMPORAL_RECONCILE_PLAN_ID,
            "dueAt": "",
        }
    except Exception as exc:
        alarm_result = {
            "status": "SKIP",
            "reason": f"body_alarm_sync_failed:{type(exc).__name__}:{exc}",
            "planId": TEMPORAL_RECONCILE_PLAN_ID,
            "dueAt": "",
        }
    if coerce_text(alarm_result.get("status")) != "PASS":
        append_temporal_event(
            workspace,
            {
                "temporalIntentId": coerce_text(intent.get("temporalIntentId")),
                "eventKind": "intent_body_alarm_sync_skipped",
                "detail": {
                    "sourceRef": source_ref,
                    "reason": coerce_text(alarm_result.get("reason")),
                },
                "summary": f"Body alarm sync was skipped for {coerce_text(intent.get('temporalIntentId'))}.",
            },
        )
    refreshed_intent = intent
    try:
        import me_anna_temporal_mirror as temporal_mirror

        temporal_mirror.auto_sync_temporal_mirror(
            workspace,
            source_ref=source_ref or coerce_text(intent.get("temporalIntentId")) or "sync_outbound_action",
            temporal_intent_id=coerce_text(intent.get("temporalIntentId")),
        )
        refreshed_state = load_intent_state(workspace)
        refreshed_entries = refreshed_state.get("entries") if isinstance(refreshed_state.get("entries"), list) else []
        refreshed_intent = next(
            (
                normalize_intent_record(item)
                for item in refreshed_entries
                if isinstance(item, dict) and coerce_text(item.get("temporalIntentId")) == coerce_text(intent.get("temporalIntentId"))
            ),
            intent,
        )
    except Exception as exc:
        append_temporal_event(
            workspace,
            {
                "temporalIntentId": coerce_text(intent.get("temporalIntentId")),
                "eventKind": "intent_temporal_mirror_sync_failed",
                "detail": {"sourceRef": source_ref, "error": f"{type(exc).__name__}: {exc}"},
                "summary": f"Temporal mirror auto-sync failed for {coerce_text(intent.get('temporalIntentId'))}.",
            },
        )
    try:
        me_anna_due_tasks.sync_message_due_task_from_action(workspace, action, refreshed_intent, source_ref=source_ref or coerce_text(action.get("actionId")))
    except Exception:
        pass
    return refreshed_intent


def ingest_affect_request(
    workspace: pathlib.Path,
    *,
    prompt: str,
    session_key: str,
    source_turn_id: str,
    source_directive_id: str,
) -> dict[str, Any]:
    signal = build_affect_signal_prompt(prompt, source_turn_id=source_turn_id)
    if not signal:
        return {"status": "SKIP", "reason": "no_affect_signal_phrase", "signal": {}, "intent": {}}
    signal_state = load_signal_state(workspace)
    existing_signals = signal_state.get("entries") if isinstance(signal_state.get("entries"), list) else []
    by_id = {coerce_text(item.get("signalId")): normalize_signal_record(item) for item in existing_signals if isinstance(item, dict)}
    by_id[coerce_text(signal.get("signalId"))] = signal
    write_signal_state(
        workspace,
        {
            "kind": "temporal_signals",
            "available": True,
            "entries": list(by_id.values()),
            "summary": normalize_preview("Temporal signals include affect-triggered operator contact rules.", 220),
            "statePath": str(TEMPORAL_SIGNALS_REL),
            "lastUpdatedAt": now_iso(),
        },
    )
    intent = build_affect_intent_from_signal(
        signal,
        session_key=session_key,
        source_turn_id=source_turn_id,
        source_directive_id=source_directive_id,
    )
    current_state = load_intent_state(workspace)
    merged = merge_intents(current_state.get("entries") if isinstance(current_state.get("entries"), list) else [], [intent])
    write_intent_state(
        workspace,
        {
            "kind": "temporal_intents",
            "available": True,
            "entries": merged,
            "summary": normalize_preview(f"Temporal law tracks {len(merged)} intent(s).", 220),
            "statePath": str(TEMPORAL_INTENTS_REL),
            "lastUpdatedAt": now_iso(),
        },
    )
    project_outbound_actions(workspace, merged)
    write_index_state(workspace, build_index(merged, current_time=now_dt()))
    append_temporal_event(
        workspace,
        {
            "temporalIntentId": coerce_text(intent.get("temporalIntentId")),
            "eventKind": "intent_created",
            "detail": {"triggerKind": "affect_signal", "signalId": coerce_text(signal.get("signalId")), "sourceTurnId": source_turn_id},
            "summary": f"Temporal intent {coerce_text(intent.get('temporalIntentId'))} was created from an affect signal prompt.",
        },
    )
    sync_body_alarm(workspace)
    return {"status": "PASS", "reason": "affect_signal_temporal_intent_created", "signal": signal, "intent": intent}


def commit_structured_signal_intent(
    workspace: pathlib.Path,
    *,
    signal_rule: str,
    session_key: str,
    source_turn_id: str,
    source_directive_id: str,
    operator_summary: str,
) -> dict[str, Any]:
    signal_class = coerce_text(signal_rule) or "operator_missing_affect"
    signal = normalize_signal_record(
        {
            "signalId": f"signal-affect-{text_hash(signal_class + source_turn_id)}",
            "signalClass": signal_class,
            "status": "inactive",
            "active": False,
            "thresholdSeconds": 4 * 60 * 60,
            "sourceKind": "operator_prompt",
            "sourceRef": source_turn_id,
            "targetDomainKey": "operator_contact",
            "metadata": {"activationRule": signal_class},
            "summary": f"Affect trigger is normalized into the named signal {signal_class}.",
            "lastEvaluatedAt": now_iso(),
        }
    )
    signal_state = load_signal_state(workspace)
    existing_signals = signal_state.get("entries") if isinstance(signal_state.get("entries"), list) else []
    by_id = {coerce_text(item.get("signalId")): normalize_signal_record(item) for item in existing_signals if isinstance(item, dict)}
    by_id[coerce_text(signal.get("signalId"))] = signal
    write_signal_state(
        workspace,
        {
            "kind": "temporal_signals",
            "available": True,
            "entries": list(by_id.values()),
            "summary": normalize_preview("Temporal signals include structured affect-triggered operator contact rules.", 220),
            "statePath": str(TEMPORAL_SIGNALS_REL),
            "lastUpdatedAt": now_iso(),
        },
    )
    intent = build_affect_intent_from_signal(
        signal,
        session_key=session_key,
        source_turn_id=source_turn_id,
        source_directive_id=source_directive_id,
    )
    intent["summary"] = normalize_preview(operator_summary, 220) or intent["summary"]
    current_state = load_intent_state(workspace)
    merged = merge_intents(current_state.get("entries") if isinstance(current_state.get("entries"), list) else [], [intent])
    write_intent_state(
        workspace,
        {
            "kind": "temporal_intents",
            "available": True,
            "entries": merged,
            "summary": normalize_preview(f"Temporal law tracks {len(merged)} intent(s).", 220),
            "statePath": str(TEMPORAL_INTENTS_REL),
            "lastUpdatedAt": now_iso(),
        },
    )
    project_outbound_actions(workspace, merged)
    write_index_state(workspace, build_index(merged, current_time=now_dt()))
    append_temporal_event(
        workspace,
        {
            "temporalIntentId": coerce_text(intent.get("temporalIntentId")),
            "eventKind": "intent_created",
            "detail": {"triggerKind": "affect_signal", "signalId": coerce_text(signal.get("signalId")), "sourceTurnId": source_turn_id},
            "summary": f"Temporal intent {coerce_text(intent.get('temporalIntentId'))} was created from a structured affect signal.",
        },
    )
    sync_body_alarm(workspace)
    return intent


def collect_derived_intents(
    *,
    outbound_state: dict[str, Any],
    reciprocity_state: dict[str, Any],
    stage_resume_state: dict[str, Any],
    wake_state: dict[str, Any],
) -> list[dict[str, Any]]:
    intents: list[dict[str, Any]] = []
    actions = outbound_state.get("actions") if isinstance(outbound_state.get("actions"), list) else []
    intents.extend(build_outbound_temporal_intent(item) for item in actions if isinstance(item, dict))
    queued_checkin = reciprocity_state.get("queuedCheckinCandidate") if isinstance(reciprocity_state.get("queuedCheckinCandidate"), dict) else {}
    long_silence_projection_present = any(
        isinstance(item, dict)
        and coerce_text(item.get("domainKey")) == "operator_contact"
        and coerce_text(item.get("triggerKind")) == "long_silence"
        for item in intents
    )
    if coerce_text(queued_checkin.get("questionKey")) == "operator-long-silence-checkin" and not long_silence_projection_present:
        intents.append(build_long_silence_intent(queued_checkin))
    queued_approval = reciprocity_state.get("queuedApprovalCandidate") if isinstance(reciprocity_state.get("queuedApprovalCandidate"), dict) else {}
    if coerce_text(queued_approval.get("initiativeClass")) == "approval_request":
        intents.append(build_approval_intent(queued_approval))
    stage_intent = build_stage_resume_intent(stage_resume_state if isinstance(stage_resume_state, dict) else {})
    if stage_intent:
        intents.append(stage_intent)
    for item in (wake_state.get("activeRequests") if isinstance(wake_state.get("activeRequests"), list) else []):
        if isinstance(item, dict):
            wake_intent = build_wake_intent(item)
            if wake_intent:
                intents.append(wake_intent)
    return [item for item in intents if isinstance(item, dict) and coerce_text(item.get("temporalIntentId"))]


def reconcile(
    workspace: pathlib.Path,
    *,
    outbound_state: dict[str, Any],
    reciprocity_state: dict[str, Any],
    stage_resume_state: dict[str, Any],
    wake_state: dict[str, Any],
    source_ref: str,
) -> dict[str, Any]:
    current_time = now_dt()
    time_state = write_time_state(workspace, build_time_state())
    existing_signals_state = load_signal_state(workspace)
    operator_idle_minutes = max(0, int(reciprocity_state.get("idleMinutes") or 0))
    signals = {
        coerce_text(item.get("signalId")): normalize_signal_record(item)
        for item in (existing_signals_state.get("entries") if isinstance(existing_signals_state.get("entries"), list) else [])
        if isinstance(item, dict) and coerce_text(item.get("signalId"))
    }
    long_silence = build_long_silence_signal(reciprocity_state, source_ref=source_ref)
    signals[coerce_text(long_silence.get("signalId"))] = long_silence
    evaluated_signals = [evaluate_signal_activity(item, operator_idle_minutes=operator_idle_minutes) for item in signals.values()]
    signal_state = write_signal_state(
        workspace,
        {
            "kind": "temporal_signals",
            "available": True,
            "entries": evaluated_signals,
            "summary": normalize_preview(
                f"Temporal law tracks {len([item for item in evaluated_signals if bool(item.get('active'))])} active signal(s).",
                220,
            ),
            "statePath": str(TEMPORAL_SIGNALS_REL),
            "lastUpdatedAt": now_iso(),
        },
    )
    existing_intents = load_intent_state(workspace)
    derived_intents = collect_derived_intents(
        outbound_state=outbound_state,
        reciprocity_state=reciprocity_state,
        stage_resume_state=stage_resume_state,
        wake_state=wake_state,
    )
    merged = merge_intents(existing_intents.get("entries") if isinstance(existing_intents.get("entries"), list) else [], derived_intents)
    evaluated: list[dict[str, Any]] = []
    previous_by_id = {
        coerce_text(item.get("temporalIntentId")): normalize_intent_record(item)
        for item in (existing_intents.get("entries") if isinstance(existing_intents.get("entries"), list) else [])
        if isinstance(item, dict)
    }
    signals_by_id = {coerce_text(item.get("signalId")): item for item in evaluated_signals}
    state_transitions: list[dict[str, Any]] = []
    for item in merged:
        evaluated_item = evaluate_intent(item, signals_by_id=signals_by_id, current_time=current_time)
        prior = previous_by_id.get(coerce_text(evaluated_item.get("temporalIntentId")), {})
        if coerce_text(prior.get("state")) != coerce_text(evaluated_item.get("state")):
            state_transitions.append(
                append_temporal_event(
                    workspace,
                    {
                        "temporalIntentId": coerce_text(evaluated_item.get("temporalIntentId")),
                        "eventKind": f"intent_{coerce_text(evaluated_item.get('state')) or 'updated'}",
                        "detail": {
                            "fromState": coerce_text(prior.get("state")),
                            "toState": coerce_text(evaluated_item.get("state")),
                            "sourceRef": source_ref,
                        },
                        "summary": f"Temporal intent {coerce_text(evaluated_item.get('temporalIntentId'))} transitioned from {coerce_text(prior.get('state')) or 'none'} to {coerce_text(evaluated_item.get('state')) or 'unknown'}.",
                    },
                )
            )
        evaluated.append(evaluated_item)
    intent_state = write_intent_state(
        workspace,
        {
            "kind": "temporal_intents",
            "available": True,
            "entries": evaluated,
            "summary": normalize_preview(f"Temporal law tracks {len(evaluated)} intent(s).", 220),
            "statePath": str(TEMPORAL_INTENTS_REL),
            "lastUpdatedAt": now_iso(),
        },
    )
    index_state = write_index_state(workspace, build_index(evaluated, current_time=current_time))
    law_state = write_law_state(
        workspace,
        {
            **default_law_state(),
            "activeIntentCount": len([item for item in evaluated if coerce_text(item.get("state")) not in TERMINAL_STATES]),
            "activeSignalCount": len([item for item in evaluated_signals if bool(item.get("active"))]),
            "executorCoverage": {
                "operator_message_delivery": True,
                "main_ctl_deferred_turn": True,
                "approval_review_queue": True,
                "directive_state_write": True,
                "wake_queue_consume": True,
                "stage_resume_continuation": True,
            },
            "summary": normalize_preview(
                f"Temporal law cutover is active with temporal_intents as canonical owner, {len(evaluated)} intent(s), and {len([item for item in evaluated_signals if bool(item.get('active'))])} active signal(s).",
                220,
            ),
            "lastUpdatedAt": now_iso(),
        },
    )
    project_outbound_actions(workspace, evaluated)
    refreshed_outbound_state = me_anna_outbound_actions.load_state(workspace)
    refresh_temporal_awareness_state(
        workspace,
        time_state=time_state,
        intent_state=intent_state,
        outbound_state=refreshed_outbound_state,
        source_trigger="temporal_reconcile",
        source_ref=source_ref,
    )
    alarm_state = sync_body_alarm(workspace)
    eligible = [
        item
        for item in evaluated
        if visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=False)
        and coerce_text(item.get("state")) == "due"
    ]
    blocked = [
        item
        for item in evaluated
        if visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=False)
        and coerce_text(item.get("state")) in {"blocked_for_approval", "blocked_for_capability"}
    ]
    expired = [
        item
        for item in evaluated
        if visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=False)
        and coerce_text(item.get("state")) == "expired"
    ]
    return {
        "status": "PASS",
        "reason": normalize_preview(f"Temporal law reconcile tracked {len(evaluated)} intents, {len(eligible)} due, {len(blocked)} blocked, and {len(expired)} expired.", 220),
        "timeState": time_state,
        "temporalIntentState": intent_state,
        "temporalSignals": signal_state,
        "temporalIndex": index_state,
        "temporalLawState": law_state,
        "eligibleIntents": eligible,
        "blockedIntents": blocked,
        "expiredIntents": expired,
        "transitionEvents": state_transitions[-12:],
        "alarmState": alarm_state,
        "evidencePaths": [
            str(TIME_STATE_REL),
            str(TEMPORAL_INTENTS_REL),
            str(TEMPORAL_EVENTS_REL),
            str(TEMPORAL_INDEX_REL),
            str(TEMPORAL_LAW_STATE_REL),
            str(TEMPORAL_SIGNALS_REL),
        ],
    }


def build_runtime_state(
    workspace: pathlib.Path,
    *,
    runtime: dict[str, Any],
    include_synthetic: bool = False,
) -> dict[str, Any]:
    time_state = load_time_state(workspace)
    intent_state = load_intent_state(workspace)
    signal_state = load_signal_state(workspace)
    outbound_state = me_anna_outbound_actions.load_state(workspace)
    overdue_resolution_state = load_temporal_overdue_resolution_state(workspace)
    due_task_runtime = me_anna_due_tasks.build_runtime_state(workspace)
    index_state = read_json(workspace / TEMPORAL_INDEX_REL, default_index_state())
    law_state = read_json(workspace / TEMPORAL_LAW_STATE_REL, default_law_state())
    intents = [
        normalize_intent_record(item)
        for item in (intent_state.get("entries") if isinstance(intent_state.get("entries"), list) else [])
        if isinstance(item, dict)
        and visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=include_synthetic)
    ]
    visible_intent_state = {
        **dict(intent_state if isinstance(intent_state, dict) else {}),
        "entries": intents,
        "summary": normalize_preview(f"Temporal law tracks {len(intents)} intent(s).", 220) if intents else "No temporal intents are active.",
    }
    next_due = next((item for item in intents if coerce_text(item.get("state")) in {"due", "scheduled", "pending"}), {})
    temporal_awareness_state = refresh_temporal_awareness_state(
        workspace,
        time_state=time_state,
        intent_state=visible_intent_state,
        outbound_state=outbound_state,
        source_trigger="temporal_runtime_build",
        source_ref="build_runtime_state",
        include_synthetic=include_synthetic,
    )
    runtime["timeState"] = time_state
    runtime["timeSummary"] = coerce_text(time_state.get("summary"))
    runtime["temporalIntentState"] = visible_intent_state
    runtime["temporalIntentSummary"] = coerce_text(visible_intent_state.get("summary")) or normalize_preview(f"Temporal law tracks {len(intents)} intent(s).", 220)
    runtime["temporalSignals"] = signal_state
    runtime["activeTemporalSignals"] = [
        item for item in (signal_state.get("entries") if isinstance(signal_state.get("entries"), list) else [])
        if isinstance(item, dict) and bool(item.get("active"))
    ][:8]
    runtime["temporalIndex"] = index_state
    runtime["nextDueTemporalIntent"] = next_due if isinstance(next_due, dict) else {}
    runtime["expiredTemporalIntentSummary"] = normalize_preview(f"{max(0, int(index_state.get('expiredCount') or 0))} temporal intent(s) are expired.", 220)
    runtime["temporalLawState"] = law_state
    runtime["temporalLawSummary"] = coerce_text(law_state.get("summary"))
    runtime["temporalAwarenessState"] = temporal_awareness_state
    runtime["temporalAwarenessSummary"] = coerce_text(temporal_awareness_state.get("summary"))
    runtime["temporalOverdueResolutionState"] = overdue_resolution_state
    runtime["temporalOverdueResolutionSummary"] = coerce_text(overdue_resolution_state.get("summary"))
    runtime["deferredDueTaskState"] = due_task_runtime.get("deferredDueTaskState") if isinstance(due_task_runtime.get("deferredDueTaskState"), dict) else {}
    runtime["deferredDueTaskSummary"] = coerce_text(due_task_runtime.get("deferredDueTaskSummary"))
    self_model = runtime.get("selfModel") if isinstance(runtime.get("selfModel"), dict) else {}
    self_model["timeSummary"] = runtime["timeSummary"]
    self_model["temporalIntentSummary"] = runtime["temporalIntentSummary"]
    self_model["temporalLawSummary"] = runtime["temporalLawSummary"]
    self_model["nextDueTemporalIntent"] = runtime["nextDueTemporalIntent"]
    self_model["temporalAwarenessSummary"] = runtime["temporalAwarenessSummary"]
    self_model["temporalOverdueResolutionSummary"] = runtime["temporalOverdueResolutionSummary"]
    self_model["deferredDueTaskSummary"] = runtime["deferredDueTaskSummary"]
    self_model["temporalPostureSummary"] = coerce_text(temporal_awareness_state.get("currentTemporalPosture"))
    self_model["nextDueSummary"] = normalize_preview(
        " / ".join(
            [
                coerce_text(temporal_awareness_state.get("nextDueRef")),
                coerce_text(temporal_awareness_state.get("nextDueAt")),
            ]
        ),
        220,
    )
    self_model["overdueTemporalSummary"] = normalize_preview(
        f"{max(0, int(temporal_awareness_state.get('overdueCount') or 0))} overdue temporal item(s).",
        220,
    )
    runtime["selfModel"] = self_model
    awareness_summary = runtime.get("awarenessSummary") if isinstance(runtime.get("awarenessSummary"), dict) else {}
    awareness_summary["temporalAwarenessSummary"] = runtime["temporalAwarenessSummary"]
    awareness_summary["temporalPostureSummary"] = coerce_text(temporal_awareness_state.get("currentTemporalPosture"))
    awareness_summary["nextDueSummary"] = normalize_preview(
        " / ".join(
            [
                coerce_text(temporal_awareness_state.get("nextDueRef")),
                coerce_text(temporal_awareness_state.get("nextDueAt")),
            ]
        ),
        220,
    )
    awareness_summary["overdueTemporalSummary"] = normalize_preview(
        f"{max(0, int(temporal_awareness_state.get('overdueCount') or 0))} overdue temporal item(s).",
        220,
    )
    awareness_summary["deferredDueTaskSummary"] = runtime["deferredDueTaskSummary"]
    runtime["awarenessSummary"] = awareness_summary
    return runtime


def next_temporal_due_at(workspace: pathlib.Path, *, now_iso_text: str = "", include_synthetic: bool = False) -> str:
    now_text = coerce_text(now_iso_text) or now_iso()
    now_point = parse_iso(now_text) or now_dt()
    intents = load_intent_state(workspace).get("entries") if isinstance(load_intent_state(workspace), dict) else []
    candidates: list[datetime] = []
    for item in intents if isinstance(intents, list) else []:
        if not isinstance(item, dict):
            continue
        intent = normalize_intent_record(item)
        if not visible_in_normal_surfaces(intent.get("originClass"), intent.get("visibilityClass"), include_synthetic=include_synthetic):
            continue
        state = coerce_text(intent.get("state"))
        if state in TERMINAL_STATES or state in {"queued", "dispatched", "failed", "expired", "cancelled", "superseded"}:
            continue
        if state == "blocked_for_capability":
            continue
        due_text = next_pending_slot_due_at(intent, current_time=now_point) or coerce_text(intent.get("nextEligibleAt")) or coerce_text(intent.get("windowStartAt"))
        due_dt = parse_iso(due_text)
        if not due_dt:
            continue
        candidates.append(now_point if due_dt <= now_point else due_dt)
    if not candidates:
        return ""
    return min(candidates).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sync_body_alarm(workspace: pathlib.Path) -> dict[str, Any]:
    db_path = workspace / DB_REL
    if not db_path.exists():
        return {"status": "SKIP", "reason": "db_missing", "planId": TEMPORAL_RECONCILE_PLAN_ID, "dueAt": ""}
    now_text = now_iso()
    due_at = next_temporal_due_at(workspace, now_iso_text=now_text)
    if not due_at:
        due_at = ((parse_iso(now_text) or now_dt()) + timedelta(hours=6)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    try:
        with sqlite3.connect(str(db_path), timeout=30) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS future_plans (
                    plan_id TEXT PRIMARY KEY,
                    due_at TEXT NOT NULL,
                    recurrence TEXT NOT NULL DEFAULT 'once',
                    kind TEXT NOT NULL,
                    priority INTEGER NOT NULL DEFAULT 0,
                    payload_json TEXT NOT NULL DEFAULT '{}',
                    status TEXT NOT NULL DEFAULT 'active',
                    cooldown_until TEXT,
                    last_run_at TEXT,
                    last_status TEXT,
                    run_count INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )
            row = conn.execute(
                "SELECT plan_id FROM future_plans WHERE plan_id = ? LIMIT 1;",
                (TEMPORAL_RECONCILE_PLAN_ID,),
            ).fetchone()
            payload_json = json.dumps(TEMPORAL_RECONCILE_PAYLOAD, ensure_ascii=True)
            if row:
                conn.execute(
                    """
                    UPDATE future_plans
                    SET due_at = ?, recurrence = ?, kind = ?, priority = ?, payload_json = ?, status = 'active', updated_at = ?
                    WHERE plan_id = ?;
                    """,
                    (due_at, "once", TEMPORAL_RECONCILE_KIND, TEMPORAL_RECONCILE_PRIORITY, payload_json, now_text, TEMPORAL_RECONCILE_PLAN_ID),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO future_plans (
                        plan_id, due_at, recurrence, kind, priority, payload_json, status,
                        cooldown_until, last_run_at, last_status, run_count, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, 'active', NULL, NULL, NULL, 0, ?, ?);
                    """,
                    (TEMPORAL_RECONCILE_PLAN_ID, due_at, "once", TEMPORAL_RECONCILE_KIND, TEMPORAL_RECONCILE_PRIORITY, payload_json, now_text, now_text),
                )
            conn.commit()
    except sqlite3.OperationalError as exc:
        return {"status": "SKIP", "reason": f"db_locked:{exc}", "planId": TEMPORAL_RECONCILE_PLAN_ID, "dueAt": due_at}
    return {"status": "PASS", "reason": "temporal_reconcile_alarm_synced", "planId": TEMPORAL_RECONCILE_PLAN_ID, "dueAt": due_at}


def sync_body_alarm_with_conn(conn: sqlite3.Connection, workspace: pathlib.Path) -> dict[str, Any]:
    now_text = now_iso()
    due_at = next_temporal_due_at(workspace, now_iso_text=now_text)
    if not due_at:
        due_at = ((parse_iso(now_text) or now_dt()) + timedelta(hours=6)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS future_plans (
            plan_id TEXT PRIMARY KEY,
            due_at TEXT NOT NULL,
            recurrence TEXT NOT NULL DEFAULT 'once',
            kind TEXT NOT NULL,
            priority INTEGER NOT NULL DEFAULT 0,
            payload_json TEXT NOT NULL DEFAULT '{}',
            status TEXT NOT NULL DEFAULT 'active',
            cooldown_until TEXT,
            last_run_at TEXT,
            last_status TEXT,
            run_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """
    )
    row = conn.execute(
        "SELECT plan_id FROM future_plans WHERE plan_id = ? LIMIT 1;",
        (TEMPORAL_RECONCILE_PLAN_ID,),
    ).fetchone()
    payload_json = json.dumps(TEMPORAL_RECONCILE_PAYLOAD, ensure_ascii=True)
    if row:
        conn.execute(
            """
            UPDATE future_plans
            SET due_at = ?, recurrence = ?, kind = ?, priority = ?, payload_json = ?, status = 'active', updated_at = ?
            WHERE plan_id = ?;
            """,
            (due_at, "once", TEMPORAL_RECONCILE_KIND, TEMPORAL_RECONCILE_PRIORITY, payload_json, now_text, TEMPORAL_RECONCILE_PLAN_ID),
        )
    else:
        conn.execute(
            """
            INSERT INTO future_plans (
                plan_id, due_at, recurrence, kind, priority, payload_json, status,
                cooldown_until, last_run_at, last_status, run_count, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'active', NULL, NULL, NULL, 0, ?, ?);
            """,
            (TEMPORAL_RECONCILE_PLAN_ID, due_at, "once", TEMPORAL_RECONCILE_KIND, TEMPORAL_RECONCILE_PRIORITY, payload_json, now_text, now_text),
        )
    return {"status": "PASS", "reason": "temporal_reconcile_alarm_synced", "planId": TEMPORAL_RECONCILE_PLAN_ID, "dueAt": due_at}
