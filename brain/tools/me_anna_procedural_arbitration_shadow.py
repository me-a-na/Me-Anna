#!/usr/bin/env python3
"""PF-1 shadow-only fast-vs-deliberative procedural arbitration."""

from __future__ import annotations

import json
import pathlib
import uuid
from datetime import datetime, timezone
from typing import Any

import me_anna_procedural_schema_registry


STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "procedural-arbitration-shadow-state.json"
EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "procedural-arbitration-shadow-events.jsonl"
STATE_KIND = "me_anna_procedural_arbitration_shadow_state_v1"
DECISION_KEEP = 48
FASTPATH_SAFE_AUTHORITIES = {"safe_read", "safe_prepare", ""}
EXCLUDED_TURN_MODES = {"recovery", "learning_eval", "maintenance", "body_task"}
EXCLUDED_PRIMARY_FAMILIES = {"mutation_planning_coding"}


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


def ensure_parent(path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    ensure_parent(path)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def default_decision() -> dict[str, Any]:
    return {
        "decisionId": "",
        "createdAt": "",
        "turnId": "",
        "sessionKey": "",
        "turnMode": "",
        "authorityClass": "",
        "routePrimaryFamily": "",
        "backvoiceRequired": False,
        "proceduralSchemaId": "",
        "schemaClass": "",
        "fastpathClass": "",
        "wouldChoose": "",
        "reasonClass": "",
        "shadowOnly": True,
        "summary": "",
    }


def normalize_decision(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    out = {**default_decision(), **payload}
    out["decisionId"] = coerce_text(out.get("decisionId")) or f"pf1shadow-{uuid.uuid4().hex[:12]}"
    out["createdAt"] = coerce_text(out.get("createdAt")) or now_iso()
    out["turnId"] = coerce_text(out.get("turnId"))
    out["sessionKey"] = coerce_text(out.get("sessionKey"))
    out["turnMode"] = coerce_text(out.get("turnMode"))
    out["authorityClass"] = coerce_text(out.get("authorityClass"))
    out["routePrimaryFamily"] = coerce_text(out.get("routePrimaryFamily"))
    out["backvoiceRequired"] = bool(out.get("backvoiceRequired"))
    out["proceduralSchemaId"] = coerce_text(out.get("proceduralSchemaId"))
    out["schemaClass"] = coerce_text(out.get("schemaClass"))
    out["fastpathClass"] = coerce_text(out.get("fastpathClass"))
    out["wouldChoose"] = coerce_text(out.get("wouldChoose"))
    out["reasonClass"] = coerce_text(out.get("reasonClass"))
    out["shadowOnly"] = True
    out["summary"] = normalize_preview(out.get("summary"), 220)
    return out


def default_state() -> dict[str, Any]:
    return {
        "kind": STATE_KIND,
        "available": False,
        "latestDecision": {},
        "recentDecisions": [],
        "fastPathCandidateCount": 0,
        "deliberativeCount": 0,
        "nonApplicableCount": 0,
        "summary": "No procedural arbitration shadow decisions recorded yet.",
        "statePath": str(STATE_REL),
        "eventsPath": str(EVENTS_REL),
        "lastUpdatedAt": "",
    }


def normalize_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    recent = [
        normalize_decision(item)
        for item in (payload.get("recentDecisions") if isinstance(payload.get("recentDecisions"), list) else [])
        if isinstance(item, dict)
    ][:DECISION_KEEP]
    latest = normalize_decision(payload.get("latestDecision")) if isinstance(payload.get("latestDecision"), dict) else (recent[0] if recent else {})
    fast_count = len([item for item in recent if coerce_text(item.get("wouldChoose")) == "fast_path"])
    deliberative_count = len([item for item in recent if coerce_text(item.get("wouldChoose")) == "deliberative"])
    non_applicable_count = len([item for item in recent if coerce_text(item.get("wouldChoose")) == "none"])
    summary = normalize_preview(payload.get("summary"), 220)
    if not summary:
        if latest:
            summary = normalize_preview(
                f"Procedural arbitration shadow latest decision is {coerce_text(latest.get('wouldChoose')) or 'none'} via {coerce_text(latest.get('reasonClass')) or 'unknown_reason'}.",
                220,
            )
        else:
            summary = default_state()["summary"]
    return {
        "kind": coerce_text(payload.get("kind")) or STATE_KIND,
        "available": bool(payload.get("available", bool(recent) or bool(latest))),
        "latestDecision": latest,
        "recentDecisions": recent,
        "fastPathCandidateCount": fast_count,
        "deliberativeCount": deliberative_count,
        "nonApplicableCount": non_applicable_count,
        "summary": summary,
        "statePath": str(STATE_REL),
        "eventsPath": str(EVENTS_REL),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def load_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_state(read_json(workspace / STATE_REL, {}))


def write_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_state(payload)
    normalized["lastUpdatedAt"] = now_iso()
    write_json(workspace / STATE_REL, normalized)
    return normalized


def append_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventType": coerce_text((payload or {}).get("eventType")) or "procedural_arbitration_shadow_decision",
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        **(payload if isinstance(payload, dict) else {}),
    }
    append_jsonl(workspace / EVENTS_REL, event)
    return event


def classify_route_decision(
    workspace: pathlib.Path,
    *,
    route_result: dict[str, Any] | None,
    authority_class: str = "",
    turn_id: str = "",
    session_key: str = "",
) -> dict[str, Any]:
    route = route_result if isinstance(route_result, dict) else {}
    route_frame = route.get("routeFrame") if isinstance(route.get("routeFrame"), dict) else {}
    primary_family = coerce_text(route_frame.get("primary_family") or route_frame.get("primaryFamily"))
    turn_mode = coerce_text(route.get("turnMode"))
    fastpath_class = coerce_text(route.get("fastpathClass"))
    schema_id_value = coerce_text(route.get("proceduralSchemaId")) or me_anna_procedural_schema_registry.fastpath_case_schema_id(fastpath_class)
    schema_class = me_anna_procedural_schema_registry.schema_class_from_id(schema_id_value)
    backvoice_required = bool(((route.get("backvoiceRequirement") or {}) if isinstance(route.get("backvoiceRequirement"), dict) else {}).get("required"))
    registry_state = me_anna_procedural_schema_registry.load_state(workspace)
    schema_entry = me_anna_procedural_schema_registry.find_entry(registry_state, schema_id_value)
    enabled = bool(schema_entry.get("enabled")) if schema_entry else False

    would_choose = "none"
    reason_class = "not_applicable"
    if primary_family in EXCLUDED_PRIMARY_FAMILIES:
        would_choose = "deliberative"
        reason_class = "primary_family_excluded"
    elif turn_mode in EXCLUDED_TURN_MODES:
        would_choose = "deliberative"
        reason_class = "turn_mode_excluded"
    elif backvoice_required:
        would_choose = "deliberative"
        reason_class = "backvoice_required"
    elif authority_class not in FASTPATH_SAFE_AUTHORITIES:
        would_choose = "deliberative"
        reason_class = "authority_class_requires_deliberation"
    elif schema_class == "fastpath_case" and enabled and fastpath_class:
        would_choose = "fast_path"
        reason_class = "registered_fastpath_case"
    else:
        would_choose = "deliberative"
        reason_class = "no_registered_fastpath_match"

    summary = {
        "fast_path": f"PF-1 shadow would choose fast_path for {fastpath_class or 'registered fast path'} under controller-only shadow arbitration.",
        "deliberative": f"PF-1 shadow would keep this turn deliberative because {reason_class.replace('_', ' ')}.",
        "none": "PF-1 shadow did not produce a procedural arbitration choice for this turn.",
    }.get(would_choose, "PF-1 shadow did not produce a procedural arbitration choice for this turn.")

    return normalize_decision(
        {
            "turnId": turn_id,
            "sessionKey": session_key,
            "turnMode": turn_mode,
            "authorityClass": authority_class,
            "routePrimaryFamily": primary_family,
            "backvoiceRequired": backvoice_required,
            "proceduralSchemaId": schema_id_value,
            "schemaClass": schema_class,
            "fastpathClass": fastpath_class,
            "wouldChoose": would_choose,
            "reasonClass": reason_class,
            "summary": summary,
        }
    )


def record_decision(workspace: pathlib.Path, decision: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_decision(decision)
    previous = load_state(workspace)
    recent = [normalized]
    for item in previous.get("recentDecisions") if isinstance(previous.get("recentDecisions"), list) else []:
        if not isinstance(item, dict):
            continue
        normalized_item = normalize_decision(item)
        if coerce_text(normalized_item.get("turnId")) and coerce_text(normalized_item.get("turnId")) == coerce_text(normalized.get("turnId")):
            continue
        recent.append(normalized_item)
        if len(recent) >= DECISION_KEEP:
            break
    state = write_state(
        workspace,
        {
            "available": True,
            "latestDecision": normalized,
            "recentDecisions": recent,
        },
    )
    append_event(
        workspace,
        {
            "eventType": "procedural_arbitration_shadow_decision",
            **normalized,
        },
    )
    return state
