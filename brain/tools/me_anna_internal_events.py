#!/usr/bin/env python3
"""Controller-owned internal event sink for non-foreground organism events."""

from __future__ import annotations

import json
import os
import pathlib
import uuid
from datetime import datetime, timezone
from typing import Any


INTERNAL_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "internal-events.jsonl"
INTERNAL_EVENTS_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "internal-events-state.json"
STATE_KIND = "me_anna_internal_events_state_v1"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def debug_visible_default() -> bool:
    return coerce_text(os.environ.get("ME_ANNA_DEBUG_INTERNAL_NOTICES")) == "1"


def normalize_internal_event(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    created_at = coerce_text(payload.get("createdAt")) or now_iso()
    summary = normalize_preview(payload.get("summary"), 220)
    return {
        "eventId": coerce_text(payload.get("eventId")) or f"intevt-{uuid.uuid4().hex[:16]}",
        "eventClass": coerce_text(payload.get("eventClass")) or "internal_notice",
        "sourceOrgan": coerce_text(payload.get("sourceOrgan")) or "controller",
        "turnId": coerce_text(payload.get("turnId")),
        "summary": summary,
        "title": normalize_preview(payload.get("title"), 120),
        "message": normalize_preview(payload.get("message"), 700),
        "whyNow": normalize_preview(payload.get("whyNow"), 220),
        "nextAction": normalize_preview(payload.get("nextAction"), 220),
        "operatorVisible": False,
        "debugVisible": bool(payload.get("debugVisible")) if "debugVisible" in payload else debug_visible_default(),
        "originClass": coerce_text(payload.get("originClass")) or "system",
        "visibilityClass": coerce_text(payload.get("visibilityClass")) or "internal_only",
        "originRef": coerce_text(payload.get("originRef")),
        "evidencePaths": [
            coerce_text(item)
            for item in (payload.get("evidencePaths") if isinstance(payload.get("evidencePaths"), list) else [])
            if coerce_text(item)
        ][:12],
        "createdAt": created_at,
    }


def append_internal_event(workspace: pathlib.Path, payload: Any) -> dict[str, Any]:
    event = normalize_internal_event(payload)
    append_jsonl(workspace / INTERNAL_EVENTS_REL, event)
    state = {
        "kind": STATE_KIND,
        "available": True,
        "latestEvent": event,
        "latestEventId": coerce_text(event.get("eventId")),
        "latestEventClass": coerce_text(event.get("eventClass")),
        "latestSummary": coerce_text(event.get("summary")),
        "statePath": str(INTERNAL_EVENTS_STATE_REL).replace("\\", "/"),
        "eventsPath": str(INTERNAL_EVENTS_REL).replace("\\", "/"),
        "lastUpdatedAt": coerce_text(event.get("createdAt")) or now_iso(),
    }
    write_json(workspace / INTERNAL_EVENTS_STATE_REL, state)
    return event


def load_state(workspace: pathlib.Path) -> dict[str, Any]:
    payload = read_json(workspace / INTERNAL_EVENTS_STATE_REL, {})
    if not isinstance(payload, dict):
        payload = {}
    return {
        "kind": STATE_KIND,
        "available": bool(payload),
        "latestEvent": payload.get("latestEvent") if isinstance(payload.get("latestEvent"), dict) else {},
        "latestEventId": coerce_text(payload.get("latestEventId")),
        "latestEventClass": coerce_text(payload.get("latestEventClass")),
        "latestSummary": coerce_text(payload.get("latestSummary")),
        "statePath": str(INTERNAL_EVENTS_STATE_REL).replace("\\", "/"),
        "eventsPath": str(INTERNAL_EVENTS_REL).replace("\\", "/"),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }
