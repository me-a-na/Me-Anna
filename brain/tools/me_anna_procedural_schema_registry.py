#!/usr/bin/env python3
"""Controller-owned PF-0 procedural schema registry helpers."""

from __future__ import annotations

import json
import pathlib
from datetime import datetime, timezone
from typing import Any


CONFIG_REL = pathlib.Path("brain") / "config" / "me_anna_procedural_schema_registry.json"
STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "procedural-schema-registry-state.json"
EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "procedural-schema-registry-events.jsonl"
STATE_KIND = "me_anna_procedural_schema_registry_state_v1"
SCHEMA_CLASSES = ("outbound_action_kind", "due_task_class", "fastpath_case", "workbench_task_kind")
DEFAULT_WORKBENCH_TASK_KINDS = ("openclaw_workbench_task_prepare", "openclaw_workbench_task_execute")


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
    import me_anna_jsonl_retention

    me_anna_jsonl_retention.append_jsonl_with_retention(path, payload)


def dedupe_strings(values: list[Any] | tuple[Any, ...], *, max_items: int = 12) -> list[str]:
    out: list[str] = []
    for item in values:
        text = coerce_text(item)
        if not text or text in out:
            continue
        out.append(text)
        if len(out) >= max_items:
            break
    return out


def default_config() -> dict[str, Any]:
    return {
        "kind": "me_anna_procedural_schema_registry_config_v1",
        "rolloutModeDefault": "shadow_only",
        "authorityBoundaryDefault": "no_authority_widening",
        "proofOwnerDefault": "controller",
        "classDefaults": {
            "outbound_action_kind": {
                "routeFamily": "outbound_action",
                "executionOwner": "controller",
                "enabled": True,
            },
            "due_task_class": {
                "routeFamily": "due_task",
                "executionOwner": "controller",
                "enabled": True,
            },
            "fastpath_case": {
                "routeFamily": "turn_start_fastpath",
                "executionOwner": "controller",
                "enabled": True,
            },
            "workbench_task_kind": {
                "routeFamily": "openclaw_workbench_task",
                "executionOwner": "controller",
                "enabled": False,
            },
        },
        "matchOverrides": {
            "outbound_action_kind:long_silence_checkin": {
                "summary": "Controller-owned long-silence follow-through action schema.",
            },
            "outbound_action_kind:timed_commitment": {
                "summary": "Controller-owned explicit timed outbound commitment schema.",
            },
            "outbound_action_kind:bounded_followup": {
                "summary": "Controller-owned bounded outbound follow-up schema.",
            },
            "due_task_class:deferred_live_turn_due_task": {
                "summary": "Deferred live Main/CTL turn realization schema for time-anchored operator prompts.",
            },
            "due_task_class:directive_state_write_due_task": {
                "summary": "Deterministic directive state-write due-task schema.",
            },
            "fastpath_case:obvious_timed_outbound": {
                "routeFamily": "turn_start_outbound_fastpath",
                "summary": "Retired non-executable shadow for the old obvious timed outbound controller fast path.",
            },
            "fastpath_case:obvious_timed_directive": {
                "routeFamily": "turn_start_directive_fastpath",
                "summary": "Obvious timed directive controller fast path.",
            },
            "workbench_task_kind:openclaw_workbench_task_prepare": {
                "routeFamily": "openclaw_workbench_task",
                "enabled": False,
                "summary": "WB-002 controller-owned OpenClaw workbench task preparation schema; disabled until sandbox/tool proof passes.",
            },
            "workbench_task_kind:openclaw_workbench_task_execute": {
                "routeFamily": "openclaw_workbench_task",
                "enabled": False,
                "summary": "WB-002 bounded OpenClaw workbench execution schema; disabled until explicit sandbox/tool proof and approval pass.",
            },
        },
    }


def load_config(workspace: pathlib.Path) -> dict[str, Any]:
    payload = read_json(workspace / CONFIG_REL, {})
    config = default_config()
    if isinstance(payload, dict):
        class_defaults = payload.get("classDefaults") if isinstance(payload.get("classDefaults"), dict) else {}
        match_overrides = payload.get("matchOverrides") if isinstance(payload.get("matchOverrides"), dict) else {}
        config.update({k: v for k, v in payload.items() if k not in {"classDefaults", "matchOverrides"}})
        config["classDefaults"] = {
            **config["classDefaults"],
            **{k: v for k, v in class_defaults.items() if isinstance(v, dict)},
        }
        config["matchOverrides"] = {
            **config["matchOverrides"],
            **{k: v for k, v in match_overrides.items() if isinstance(v, dict)},
        }
    return config


def sanitize_match_key(value: str) -> str:
    return coerce_text(value).replace(":", "__").replace("/", "_").replace("\\", "_").replace(" ", "_")


def schema_id(schema_class: str, match_key: str) -> str:
    return f"pf0:{coerce_text(schema_class)}:{sanitize_match_key(match_key)}"


def action_kind_schema_id(action_kind: Any) -> str:
    text = coerce_text(action_kind)
    return schema_id("outbound_action_kind", text) if text else ""


def due_task_class_schema_id(task_class: Any) -> str:
    text = coerce_text(task_class)
    return schema_id("due_task_class", text) if text else ""


def fastpath_case_schema_id(fastpath_class: Any) -> str:
    text = coerce_text(fastpath_class)
    return schema_id("fastpath_case", text) if text else ""


def workbench_task_schema_id(task_kind: Any) -> str:
    text = coerce_text(task_kind)
    return schema_id("workbench_task_kind", text) if text else ""


def schema_class_from_id(value: Any) -> str:
    text = coerce_text(value)
    parts = text.split(":", 2)
    if len(parts) < 3:
        return ""
    schema_class = coerce_text(parts[1])
    return schema_class if schema_class in SCHEMA_CLASSES else ""


def find_entry(state: dict[str, Any] | None, schema_id_value: Any) -> dict[str, Any]:
    target = coerce_text(schema_id_value)
    if not target:
        return {}
    payload = normalize_state(state if isinstance(state, dict) else {})
    for item in payload.get("entries") if isinstance(payload.get("entries"), list) else []:
        if isinstance(item, dict) and coerce_text(item.get("schemaId")) == target:
            return item
    return {}


def default_state() -> dict[str, Any]:
    return {
        "kind": STATE_KIND,
        "available": False,
        "entries": [],
        "schemaCount": 0,
        "classCounts": {},
        "malformedCount": 0,
        "disabledCount": 0,
        "summary": "No procedural schema registry state is recorded yet.",
        "statePath": str(STATE_REL),
        "eventsPath": str(EVENTS_REL),
        "lastUpdatedAt": "",
    }


def normalize_entry(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    schema_class = coerce_text(payload.get("schemaClass"))
    if schema_class not in SCHEMA_CLASSES:
        schema_class = ""
    match_key = coerce_text(payload.get("matchKey"))
    route_family = coerce_text(payload.get("routeFamily"))
    execution_owner = coerce_text(payload.get("executionOwner")) or "controller"
    proof_owner = coerce_text(payload.get("proofOwner")) or "controller"
    authority_boundary = coerce_text(payload.get("authorityBoundary")) or "no_authority_widening"
    rollout_mode = coerce_text(payload.get("rolloutMode")) or "shadow_only"
    return {
        "schemaId": coerce_text(payload.get("schemaId")) or schema_id(schema_class, match_key),
        "schemaClass": schema_class,
        "matchKey": match_key,
        "routeFamily": route_family,
        "executionOwner": execution_owner,
        "proofOwner": proof_owner,
        "authorityBoundary": authority_boundary,
        "rolloutMode": rollout_mode,
        "enabled": bool(payload.get("enabled", True)),
        "sourceRefs": dedupe_strings(payload.get("sourceRefs") if isinstance(payload.get("sourceRefs"), list) else [], max_items=12),
        "summary": normalize_preview(payload.get("summary"), 220),
    }


def normalize_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    entries = [
        normalize_entry(item)
        for item in (payload.get("entries") if isinstance(payload.get("entries"), list) else [])
        if isinstance(item, dict)
    ]
    class_counts: dict[str, int] = {}
    for item in entries:
        schema_class = coerce_text(item.get("schemaClass"))
        if schema_class:
            class_counts[schema_class] = class_counts.get(schema_class, 0) + 1
    disabled_count = len([item for item in entries if not bool(item.get("enabled"))])
    base = default_state()
    summary = normalize_preview(payload.get("summary"), 220)
    if not summary:
        if entries:
            parts = [f"{schema_class}={count}" for schema_class, count in sorted(class_counts.items())]
            summary = normalize_preview(
                f"Procedural schema registry tracks {len(entries)} shadow-only schema(s) ({', '.join(parts)}).",
                220,
            )
        else:
            summary = base["summary"]
    return {
        "kind": coerce_text(payload.get("kind")) or base["kind"],
        "available": bool(payload.get("available", bool(entries))),
        "entries": entries,
        "schemaCount": len(entries),
        "classCounts": class_counts,
        "malformedCount": max(0, int(payload.get("malformedCount") or 0)),
        "disabledCount": disabled_count,
        "summary": summary,
        "statePath": str(STATE_REL),
        "eventsPath": str(EVENTS_REL),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def write_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_state(payload)
    normalized["lastUpdatedAt"] = now_iso()
    write_json(workspace / STATE_REL, normalized)
    return normalized


def load_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_state(read_json(workspace / STATE_REL, {}))


def append_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventType": coerce_text((payload or {}).get("eventType")) or "procedural_schema_registry_refreshed",
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        **(payload if isinstance(payload, dict) else {}),
    }
    append_jsonl(workspace / EVENTS_REL, event)
    return event


def entry_from_defaults(
    config: dict[str, Any],
    *,
    schema_class: str,
    match_key: str,
    route_family: str,
    summary: str,
    source_refs: list[str],
) -> dict[str, Any]:
    class_defaults = (config.get("classDefaults") or {}).get(schema_class) if isinstance(config.get("classDefaults"), dict) else {}
    class_defaults = class_defaults if isinstance(class_defaults, dict) else {}
    override_key = f"{schema_class}:{match_key}"
    override = (config.get("matchOverrides") or {}).get(override_key) if isinstance(config.get("matchOverrides"), dict) else {}
    override = override if isinstance(override, dict) else {}
    return normalize_entry(
        {
            "schemaClass": schema_class,
            "matchKey": match_key,
            "routeFamily": coerce_text(override.get("routeFamily")) or coerce_text(class_defaults.get("routeFamily")) or route_family,
            "executionOwner": coerce_text(override.get("executionOwner")) or coerce_text(class_defaults.get("executionOwner")) or "controller",
            "proofOwner": coerce_text(override.get("proofOwner")) or coerce_text(config.get("proofOwnerDefault")) or "controller",
            "authorityBoundary": coerce_text(override.get("authorityBoundary")) or coerce_text(config.get("authorityBoundaryDefault")) or "no_authority_widening",
            "rolloutMode": coerce_text(override.get("rolloutMode")) or coerce_text(config.get("rolloutModeDefault")) or "shadow_only",
            "enabled": bool(override.get("enabled", class_defaults.get("enabled", True))),
            "sourceRefs": source_refs,
            "summary": coerce_text(override.get("summary")) or summary,
        }
    )


def build_registry_state(
    workspace: pathlib.Path,
    *,
    action_kinds: list[str] | tuple[str, ...],
    due_task_classes: list[str] | tuple[str, ...] | set[str],
    consult_registry: dict[str, Any] | None,
    workbench_task_kinds: list[str] | tuple[str, ...] | set[str] = DEFAULT_WORKBENCH_TASK_KINDS,
) -> dict[str, Any]:
    config = load_config(workspace)
    entries: list[dict[str, Any]] = []
    malformed_count = 0

    for action_kind in action_kinds:
        kind = coerce_text(action_kind)
        if not kind:
            continue
        entries.append(
            entry_from_defaults(
                config,
                schema_class="outbound_action_kind",
                match_key=kind,
                route_family="outbound_action",
                summary=f"PF-0 shadow schema for outbound action kind {kind}.",
                source_refs=["brain/tools/me_anna_outbound_actions.py"],
            )
        )

    for task_class in sorted({coerce_text(item) for item in due_task_classes if coerce_text(item)}):
        entries.append(
            entry_from_defaults(
                config,
                schema_class="due_task_class",
                match_key=task_class,
                route_family="due_task",
                summary=f"PF-0 shadow schema for due-task class {task_class}.",
                source_refs=["brain/tools/me_anna_due_tasks.py"],
            )
        )

    fastpath_pairs = [
        ("obvious_timed_outbound", "turn_start_outbound_fastpath", "PF-0 shadow schema for the retired non-executable obvious timed outbound controller fast path."),
        ("obvious_timed_directive", "turn_start_directive_fastpath", "PF-0 shadow schema for the obvious timed directive controller fast path."),
    ]
    for match_key, route_family, summary in fastpath_pairs:
        entries.append(
            entry_from_defaults(
                config,
                schema_class="fastpath_case",
                match_key=match_key,
                route_family=route_family,
                summary=summary,
                source_refs=["brain/tools/me_anna_fastpath_semantics.py"],
            )
        )

    for task_kind in sorted({coerce_text(item) for item in workbench_task_kinds if coerce_text(item)}):
        entries.append(
            entry_from_defaults(
                config,
                schema_class="workbench_task_kind",
                match_key=task_kind,
                route_family="openclaw_workbench_task",
                summary=f"PF-0 shadow schema for WB-002 OpenClaw workbench task kind {task_kind}.",
                source_refs=["brain/tools/me_anna_openclaw_workbench_task_env.py"],
            )
        )

    registry = consult_registry if isinstance(consult_registry, dict) else {}
    top_level = registry.get("topLevelClasses") if isinstance(registry.get("topLevelClasses"), list) else []
    for item in top_level:
        if not isinstance(item, dict):
            malformed_count += 1
            continue
        class_key = coerce_text(item.get("classKey"))
        if not class_key or class_key == "routine":
            continue
        entries.append(
            entry_from_defaults(
                config,
                schema_class="fastpath_case",
                match_key=f"ordinary_consult:{class_key}",
                route_family="turn_start_consult_fastpath",
                summary=coerce_text(item.get("summary")) or f"PF-0 shadow schema for ordinary consult fast path {class_key}.",
                source_refs=["brain/tools/me_anna_fastpath_semantics.py", "brain/config/me_anna_consult_taxonomy_registry.json"],
            )
        )

    deduped: list[dict[str, Any]] = []
    seen: set[str] = set()
    for entry in entries:
        schema_id_value = coerce_text(entry.get("schemaId"))
        if not schema_id_value or schema_id_value in seen:
            continue
        seen.add(schema_id_value)
        deduped.append(entry)
    return normalize_state(
        {
            "available": True,
            "entries": deduped,
            "malformedCount": malformed_count,
            "lastUpdatedAt": now_iso(),
        }
    )


def refresh_registry_state(
    workspace: pathlib.Path,
    *,
    action_kinds: list[str] | tuple[str, ...],
    due_task_classes: list[str] | tuple[str, ...] | set[str],
    consult_registry: dict[str, Any] | None,
    workbench_task_kinds: list[str] | tuple[str, ...] | set[str] = DEFAULT_WORKBENCH_TASK_KINDS,
) -> dict[str, Any]:
    state = build_registry_state(
        workspace,
        action_kinds=action_kinds,
        due_task_classes=due_task_classes,
        consult_registry=consult_registry,
        workbench_task_kinds=workbench_task_kinds,
    )
    previous = load_state(workspace)
    persisted = write_state(workspace, state)
    if json.dumps(previous, ensure_ascii=True, sort_keys=True) != json.dumps(persisted, ensure_ascii=True, sort_keys=True):
        append_event(
            workspace,
            {
                "eventType": "procedural_schema_registry_refreshed",
                "summary": coerce_text(persisted.get("summary")),
                "schemaCount": int(persisted.get("schemaCount") or 0),
                "classCounts": persisted.get("classCounts") if isinstance(persisted.get("classCounts"), dict) else {},
            },
        )
    return persisted
