#!/usr/bin/env python3
"""Controller-owned PF-2 executable procedural allowlist."""

from __future__ import annotations

import json
import pathlib
import uuid
from datetime import datetime, timezone
from typing import Any

import me_anna_procedural_schema_registry


CONFIG_REL = pathlib.Path("brain") / "config" / "me_anna_procedural_execution_allowlist.json"
STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "procedural-execution-allowlist-state.json"
EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "procedural-execution-allowlist-events.jsonl"
STATE_KIND = "me_anna_procedural_execution_allowlist_state_v1"
TURN_MODE_EXCLUSIONS_DEFAULT = ("recovery", "learning_eval", "maintenance", "body_task")
PRIMARY_FAMILY_EXCLUSIONS_DEFAULT = ("mutation_planning_coding",)
SAFE_AUTHORITIES_DEFAULT = ("safe_read", "safe_prepare")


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


def dedupe_strings(values: list[Any] | tuple[Any, ...], *, max_items: int = 16) -> list[str]:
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
        "kind": "me_anna_procedural_execution_allowlist_config_v1",
        "entries": [
            {
                "schemaId": "pf0:outbound_action_kind:timed_commitment",
                "enabled": True,
                "executionClass": "controller_timed_action_contract_commit",
                "allowedAuthorities": list(SAFE_AUTHORITIES_DEFAULT),
                "excludedTurnModes": list(TURN_MODE_EXCLUSIONS_DEFAULT),
                "excludedPrimaryFamilies": list(PRIMARY_FAMILY_EXCLUSIONS_DEFAULT),
                "requiresNoBackvoice": True,
                "summary": "PF-2 executable allowlist entry for structured timed outbound commitment contracts.",
            },
            {
                "schemaId": "pf0:fastpath_case:obvious_timed_outbound",
                "enabled": False,
                "executionClass": "",
                "allowedAuthorities": list(SAFE_AUTHORITIES_DEFAULT),
                "excludedTurnModes": list(TURN_MODE_EXCLUSIONS_DEFAULT),
                "excludedPrimaryFamilies": list(PRIMARY_FAMILY_EXCLUSIONS_DEFAULT),
                "requiresNoBackvoice": True,
                "summary": "Visible in PF-2 but not executable after P24-004; timed outbound uses the structured timed_commitment contract.",
            },
            {
                "schemaId": "pf0:fastpath_case:obvious_timed_directive",
                "enabled": True,
                "executionClass": "controller_fastpath_commit",
                "allowedAuthorities": list(SAFE_AUTHORITIES_DEFAULT),
                "excludedTurnModes": list(TURN_MODE_EXCLUSIONS_DEFAULT),
                "excludedPrimaryFamilies": list(PRIMARY_FAMILY_EXCLUSIONS_DEFAULT),
                "requiresNoBackvoice": True,
                "summary": "PF-2 executable allowlist entry for obvious timed directive fast-path commits.",
            },
            {
                "schemaId": "pf0:fastpath_case:ordinary_consult__self_identity",
                "enabled": False,
                "executionClass": "",
                "allowedAuthorities": list(SAFE_AUTHORITIES_DEFAULT),
                "excludedTurnModes": list(TURN_MODE_EXCLUSIONS_DEFAULT),
                "excludedPrimaryFamilies": list(PRIMARY_FAMILY_EXCLUSIONS_DEFAULT),
                "requiresNoBackvoice": True,
                "summary": "Visible in PF-2 but not executable yet; self-identity consult remains non-allowlisted.",
            },
            {
                "schemaId": "pf0:fastpath_case:ordinary_consult__operator_relationship",
                "enabled": False,
                "executionClass": "",
                "allowedAuthorities": list(SAFE_AUTHORITIES_DEFAULT),
                "excludedTurnModes": list(TURN_MODE_EXCLUSIONS_DEFAULT),
                "excludedPrimaryFamilies": list(PRIMARY_FAMILY_EXCLUSIONS_DEFAULT),
                "requiresNoBackvoice": True,
                "summary": "Visible in PF-2 but not executable yet; operator-relationship consult remains non-allowlisted.",
            },
            {
                "schemaId": "pf0:workbench_task_kind:openclaw_workbench_task_prepare",
                "enabled": False,
                "executionClass": "",
                "allowedAuthorities": list(SAFE_AUTHORITIES_DEFAULT),
                "excludedTurnModes": list(TURN_MODE_EXCLUSIONS_DEFAULT),
                "excludedPrimaryFamilies": list(PRIMARY_FAMILY_EXCLUSIONS_DEFAULT),
                "requiresNoBackvoice": True,
                "summary": "Visible in PF-2 but not executable in WB-002; OpenClaw workbench preparation waits for sandbox/tool proof.",
            },
            {
                "schemaId": "pf0:workbench_task_kind:openclaw_workbench_task_execute",
                "enabled": False,
                "executionClass": "",
                "allowedAuthorities": list(SAFE_AUTHORITIES_DEFAULT),
                "excludedTurnModes": list(TURN_MODE_EXCLUSIONS_DEFAULT),
                "excludedPrimaryFamilies": list(PRIMARY_FAMILY_EXCLUSIONS_DEFAULT),
                "requiresNoBackvoice": True,
                "summary": "Visible in PF-2 but not executable in WB-002; bounded workbench execution requires explicit proof and approval.",
            },
        ],
    }


def load_config(workspace: pathlib.Path) -> dict[str, Any]:
    payload = read_json(workspace / CONFIG_REL, {})
    base = default_config()
    if not isinstance(payload, dict):
        return base
    entries = payload.get("entries") if isinstance(payload.get("entries"), list) else list(base.get("entries") or [])
    return {
        "kind": coerce_text(payload.get("kind")) or base["kind"],
        "entries": [item for item in entries if isinstance(item, dict)],
    }


def default_entry() -> dict[str, Any]:
    return {
        "schemaId": "",
        "schemaClass": "",
        "enabled": False,
        "executionClass": "",
        "allowedAuthorities": list(SAFE_AUTHORITIES_DEFAULT),
        "excludedTurnModes": list(TURN_MODE_EXCLUSIONS_DEFAULT),
        "excludedPrimaryFamilies": list(PRIMARY_FAMILY_EXCLUSIONS_DEFAULT),
        "requiresNoBackvoice": True,
        "sourceRefs": [],
        "summary": "",
    }


def normalize_entry(value: Any, registry_state: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    registry_entry = me_anna_procedural_schema_registry.find_entry(registry_state, payload.get("schemaId"))
    base = default_entry()
    entry = {**base, **payload}
    entry["schemaId"] = coerce_text(entry.get("schemaId"))
    entry["schemaClass"] = coerce_text(entry.get("schemaClass")) or me_anna_procedural_schema_registry.schema_class_from_id(entry.get("schemaId")) or coerce_text(registry_entry.get("schemaClass"))
    entry["enabled"] = bool(entry.get("enabled"))
    entry["executionClass"] = coerce_text(entry.get("executionClass"))
    entry["allowedAuthorities"] = dedupe_strings(entry.get("allowedAuthorities") if isinstance(entry.get("allowedAuthorities"), list) else SAFE_AUTHORITIES_DEFAULT, max_items=8)
    entry["excludedTurnModes"] = dedupe_strings(entry.get("excludedTurnModes") if isinstance(entry.get("excludedTurnModes"), list) else TURN_MODE_EXCLUSIONS_DEFAULT, max_items=8)
    entry["excludedPrimaryFamilies"] = dedupe_strings(entry.get("excludedPrimaryFamilies") if isinstance(entry.get("excludedPrimaryFamilies"), list) else PRIMARY_FAMILY_EXCLUSIONS_DEFAULT, max_items=8)
    entry["requiresNoBackvoice"] = bool(entry.get("requiresNoBackvoice", True))
    entry["sourceRefs"] = dedupe_strings(
        [
            *([entry.get("sourceRefs")] if isinstance(entry.get("sourceRefs"), str) else (entry.get("sourceRefs") if isinstance(entry.get("sourceRefs"), list) else [])),
            *(
                registry_entry.get("sourceRefs")
                if isinstance(registry_entry.get("sourceRefs"), list)
                else []
            ),
            "brain/config/me_anna_procedural_execution_allowlist.json",
        ],
        max_items=12,
    )
    entry["summary"] = normalize_preview(entry.get("summary") or registry_entry.get("summary"), 220)
    return entry


def default_state() -> dict[str, Any]:
    return {
        "kind": STATE_KIND,
        "available": False,
        "entries": [],
        "enabledCount": 0,
        "disabledCount": 0,
        "invalidSchemaCount": 0,
        "summary": "No procedural execution allowlist state is recorded yet.",
        "statePath": str(STATE_REL),
        "eventsPath": str(EVENTS_REL),
        "lastUpdatedAt": "",
    }


def normalize_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    entries = [
        item
        for item in (payload.get("entries") if isinstance(payload.get("entries"), list) else [])
        if isinstance(item, dict)
    ]
    enabled_count = len([item for item in entries if bool(item.get("enabled"))])
    disabled_count = len([item for item in entries if not bool(item.get("enabled"))])
    invalid_schema_count = max(0, int(payload.get("invalidSchemaCount") or 0))
    summary = normalize_preview(payload.get("summary"), 220)
    if not summary:
        if entries:
            summary = normalize_preview(
                f"Procedural execution allowlist exposes {enabled_count} enabled and {disabled_count} disabled schema gate(s).",
                220,
            )
        else:
            summary = default_state()["summary"]
    return {
        "kind": coerce_text(payload.get("kind")) or STATE_KIND,
        "available": bool(payload.get("available", bool(entries))),
        "entries": entries,
        "enabledCount": enabled_count,
        "disabledCount": disabled_count,
        "invalidSchemaCount": invalid_schema_count,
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
        "eventType": coerce_text((payload or {}).get("eventType")) or "procedural_execution_allowlist_refreshed",
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        **(payload if isinstance(payload, dict) else {}),
    }
    append_jsonl(workspace / EVENTS_REL, event)
    return event


def refresh_state(workspace: pathlib.Path, registry_state: dict[str, Any] | None = None) -> dict[str, Any]:
    registry = (
        me_anna_procedural_schema_registry.normalize_state(registry_state)
        if isinstance(registry_state, dict)
        else me_anna_procedural_schema_registry.load_state(workspace)
    )
    if not bool(registry.get("available")):
        try:
            import codex_semantic_consult
            import me_anna_due_tasks
            import me_anna_outbound_actions

            registry = me_anna_procedural_schema_registry.refresh_registry_state(
                workspace,
                action_kinds=list(me_anna_outbound_actions.ACTION_KINDS),
                due_task_classes=list(me_anna_due_tasks.TASK_CLASSES),
                consult_registry=codex_semantic_consult.load_consult_taxonomy_registry(workspace),
            )
        except Exception:
            registry = me_anna_procedural_schema_registry.build_registry_state(
                workspace,
                action_kinds=["long_silence_checkin", "timed_commitment", "bounded_followup"],
                due_task_classes=["deferred_live_turn_due_task", "directive_state_write_due_task"],
                consult_registry={},
            )
    config = load_config(workspace)
    entries: list[dict[str, Any]] = []
    invalid_schema_count = 0
    seen: set[str] = set()
    for item in config.get("entries") if isinstance(config.get("entries"), list) else []:
        normalized = normalize_entry(item, registry)
        schema_id_value = coerce_text(normalized.get("schemaId"))
        if not schema_id_value or schema_id_value in seen:
            continue
        if not me_anna_procedural_schema_registry.find_entry(registry, schema_id_value):
            invalid_schema_count += 1
            continue
        seen.add(schema_id_value)
        entries.append(normalized)
    previous = load_state(workspace)
    persisted = write_state(
        workspace,
        {
            "available": True,
            "entries": entries,
            "invalidSchemaCount": invalid_schema_count,
        },
    )
    if json.dumps(previous, ensure_ascii=True, sort_keys=True) != json.dumps(persisted, ensure_ascii=True, sort_keys=True):
        append_event(
            workspace,
            {
                "eventType": "procedural_execution_allowlist_refreshed",
                "summary": coerce_text(persisted.get("summary")),
                "enabledCount": int(persisted.get("enabledCount") or 0),
                "disabledCount": int(persisted.get("disabledCount") or 0),
                "invalidSchemaCount": int(persisted.get("invalidSchemaCount") or 0),
            },
        )
    return persisted


def find_entry(state: dict[str, Any] | None, schema_id_value: Any) -> dict[str, Any]:
    target = coerce_text(schema_id_value)
    if not target:
        return {}
    payload = normalize_state(state if isinstance(state, dict) else {})
    for item in payload.get("entries") if isinstance(payload.get("entries"), list) else []:
        if isinstance(item, dict) and coerce_text(item.get("schemaId")) == target:
            return item
    return {}


def state_is_older_than_config(workspace: pathlib.Path) -> bool:
    config_path = workspace / CONFIG_REL
    state_path = workspace / STATE_REL
    try:
        return config_path.exists() and state_path.exists() and config_path.stat().st_mtime > state_path.stat().st_mtime
    except OSError:
        return False


def evaluate_route_allowlist(
    workspace: pathlib.Path,
    *,
    schema_id_value: Any,
    authority_class: Any,
    turn_mode: Any,
    backvoice_required: bool,
    route_primary_family: Any,
) -> dict[str, Any]:
    state = load_state(workspace)
    if not bool(state.get("available")) or state_is_older_than_config(workspace):
        state = refresh_state(workspace)
    entry = find_entry(state, schema_id_value)
    if not entry:
        state = refresh_state(workspace)
        entry = find_entry(state, schema_id_value)
    schema_id_text = coerce_text(schema_id_value)
    allowed = False
    reason_class = "no_allowlist_entry"
    execution_class = ""
    if entry:
        execution_class = coerce_text(entry.get("executionClass"))
        if not bool(entry.get("enabled")):
            reason_class = "disabled"
        elif coerce_text(authority_class) not in dedupe_strings(entry.get("allowedAuthorities") if isinstance(entry.get("allowedAuthorities"), list) else [], max_items=8):
            reason_class = "authority_class_not_allowed"
        elif coerce_text(turn_mode) in dedupe_strings(entry.get("excludedTurnModes") if isinstance(entry.get("excludedTurnModes"), list) else [], max_items=8):
            reason_class = "turn_mode_excluded"
        elif coerce_text(route_primary_family) in dedupe_strings(entry.get("excludedPrimaryFamilies") if isinstance(entry.get("excludedPrimaryFamilies"), list) else [], max_items=8):
            reason_class = "primary_family_excluded"
        elif bool(entry.get("requiresNoBackvoice")) and bool(backvoice_required):
            reason_class = "backvoice_required"
        else:
            allowed = True
            reason_class = "allowlisted"
    summary = {
        "allowlisted": f"PF-2 allowlist permits execution for {schema_id_text}.",
        "disabled": f"PF-2 allowlist knows {schema_id_text} but keeps it disabled.",
        "authority_class_not_allowed": f"PF-2 allowlist blocks {schema_id_text} because authority class is not in the executable floor.",
        "turn_mode_excluded": f"PF-2 allowlist blocks {schema_id_text} because this turn mode stays excluded.",
        "primary_family_excluded": f"PF-2 allowlist blocks {schema_id_text} because this route family stays excluded.",
        "backvoice_required": f"PF-2 allowlist blocks {schema_id_text} because backvoice is still required.",
        "no_allowlist_entry": f"PF-2 allowlist has no entry for {schema_id_text or 'this schema'}.",
    }.get(reason_class, "PF-2 allowlist did not permit execution.")
    return {
        "decisionId": f"pf2allow-{uuid.uuid4().hex[:12]}",
        "schemaId": schema_id_text,
        "allowed": allowed,
        "reasonClass": reason_class,
        "executionClass": execution_class,
        "summary": normalize_preview(summary, 220),
        "statePath": str(STATE_REL),
    }
