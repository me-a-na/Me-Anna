#!/usr/bin/env python3
"""PF-3 derived replay/consolidation shadow from procedural evidence."""

from __future__ import annotations

import json
import pathlib
from datetime import datetime, timezone
from typing import Any

import me_anna_due_tasks
import me_anna_outbound_actions
import me_anna_procedural_schema_registry
import me_anna_visibility_contract


STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "procedural-replay-consolidation-state.json"
EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "procedural-replay-consolidation-events.jsonl"
TURN_STATE_DIR_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "turn-state"
STATE_KIND = "me_anna_procedural_replay_consolidation_state_v1"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_bool(value: Any) -> bool:
    return bool(value)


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


def compare_iso(candidate: str, current: str) -> bool:
    candidate_dt = parse_iso(candidate)
    current_dt = parse_iso(current)
    if candidate_dt and current_dt:
        return candidate_dt > current_dt
    if candidate_dt and not current_dt:
        return True
    if not candidate_dt and current_dt:
        return False
    return candidate > current


def default_slice() -> dict[str, Any]:
    return {
        "sliceId": "",
        "schemaId": "",
        "schemaClass": "",
        "matchKey": "",
        "routeFamily": "",
        "enabled": False,
        "rolloutMode": "shadow_only",
        "observedSourceKinds": [],
        "observationCount": 0,
        "successfulObservationCount": 0,
        "verifiedObservationCount": 0,
        "blockedObservationCount": 0,
        "allowlistedObservationCount": 0,
        "fastPathObservationCount": 0,
        "latestObservedAt": "",
        "latestSourceRef": "",
        "latestSummary": "",
        "readinessClass": "shadow_only_unobserved",
        "summary": "",
    }


def normalize_source_kinds(values: Any) -> list[str]:
    if not isinstance(values, list):
        return []
    out: list[str] = []
    for item in values:
        text = coerce_text(item)
        if not text or text in out:
            continue
        out.append(text)
    return out


def readiness_class_for_slice(slice_payload: dict[str, Any]) -> str:
    if int(slice_payload.get("successfulObservationCount") or 0) > 0:
        return "replay_candidate"
    if int(slice_payload.get("allowlistedObservationCount") or 0) > 0:
        return "replay_candidate"
    if int(slice_payload.get("verifiedObservationCount") or 0) > 0:
        return "replay_candidate"
    if int(slice_payload.get("observationCount") or 0) > 0:
        return "observed_needs_replay"
    return "shadow_only_unobserved"


def summary_for_slice(slice_payload: dict[str, Any]) -> str:
    readiness_class = coerce_text(slice_payload.get("readinessClass"))
    schema_id_value = coerce_text(slice_payload.get("schemaId")) or "unknown_schema"
    observation_count = int(slice_payload.get("observationCount") or 0)
    successful_count = int(slice_payload.get("successfulObservationCount") or 0)
    verified_count = int(slice_payload.get("verifiedObservationCount") or 0)
    allowlisted_count = int(slice_payload.get("allowlistedObservationCount") or 0)
    blocked_count = int(slice_payload.get("blockedObservationCount") or 0)
    if readiness_class == "replay_candidate":
        return normalize_preview(
            f"PF-3 replay shadow marks {schema_id_value} as a consolidation candidate from {observation_count} observation(s), {successful_count} successful, {verified_count} verified, {allowlisted_count} allowlisted.",
            220,
        )
    if readiness_class == "observed_needs_replay":
        return normalize_preview(
            f"PF-3 replay shadow has observed {schema_id_value} {observation_count} time(s) but it still needs consolidation evidence; blocked={blocked_count}.",
            220,
        )
    return normalize_preview(
        f"PF-3 replay shadow has not observed usable execution evidence for {schema_id_value} yet.",
        220,
    )


def normalize_slice(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    out = {**default_slice(), **payload}
    out["schemaId"] = coerce_text(out.get("schemaId"))
    out["sliceId"] = coerce_text(out.get("sliceId")) or (f"pf3:{out['schemaId']}" if out["schemaId"] else "")
    out["schemaClass"] = coerce_text(out.get("schemaClass")) or me_anna_procedural_schema_registry.schema_class_from_id(out.get("schemaId"))
    out["matchKey"] = coerce_text(out.get("matchKey"))
    out["routeFamily"] = coerce_text(out.get("routeFamily"))
    out["enabled"] = coerce_bool(out.get("enabled"))
    out["rolloutMode"] = coerce_text(out.get("rolloutMode")) or "shadow_only"
    out["observedSourceKinds"] = normalize_source_kinds(out.get("observedSourceKinds"))
    out["observationCount"] = max(0, int(out.get("observationCount") or 0))
    out["successfulObservationCount"] = max(0, int(out.get("successfulObservationCount") or 0))
    out["verifiedObservationCount"] = max(0, int(out.get("verifiedObservationCount") or 0))
    out["blockedObservationCount"] = max(0, int(out.get("blockedObservationCount") or 0))
    out["allowlistedObservationCount"] = max(0, int(out.get("allowlistedObservationCount") or 0))
    out["fastPathObservationCount"] = max(0, int(out.get("fastPathObservationCount") or 0))
    out["latestObservedAt"] = coerce_text(out.get("latestObservedAt"))
    out["latestSourceRef"] = coerce_text(out.get("latestSourceRef"))
    out["latestSummary"] = normalize_preview(out.get("latestSummary"), 220)
    out["readinessClass"] = coerce_text(out.get("readinessClass")) or readiness_class_for_slice(out)
    out["summary"] = normalize_preview(out.get("summary"), 220) or summary_for_slice(out)
    return out


def default_state() -> dict[str, Any]:
    return {
        "kind": STATE_KIND,
        "available": False,
        "slices": [],
        "schemaCount": 0,
        "observedSliceCount": 0,
        "candidateSliceCount": 0,
        "unobservedSliceCount": 0,
        "sourceCounts": {},
        "summary": "No procedural replay/consolidation shadow is recorded yet.",
        "statePath": str(STATE_REL),
        "eventsPath": str(EVENTS_REL),
        "lastUpdatedAt": "",
    }


def normalize_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    slices = [
        normalize_slice(item)
        for item in (payload.get("slices") if isinstance(payload.get("slices"), list) else [])
        if isinstance(item, dict)
    ]
    slices.sort(key=lambda item: (coerce_text(item.get("readinessClass")), int(item.get("observationCount") or 0), coerce_text(item.get("schemaId"))), reverse=True)
    source_counts: dict[str, int] = {}
    for item in slices:
        for source_kind in item.get("observedSourceKinds") if isinstance(item.get("observedSourceKinds"), list) else []:
            source_counts[source_kind] = source_counts.get(source_kind, 0) + 1
    observed_slice_count = len([item for item in slices if int(item.get("observationCount") or 0) > 0])
    candidate_slice_count = len([item for item in slices if coerce_text(item.get("readinessClass")) == "replay_candidate"])
    unobserved_slice_count = len([item for item in slices if coerce_text(item.get("readinessClass")) == "shadow_only_unobserved"])
    summary = normalize_preview(payload.get("summary"), 220)
    if not summary:
        if slices:
            summary = normalize_preview(
                f"Procedural replay/consolidation shadow tracks {len(slices)} schema slice(s): {candidate_slice_count} replay_candidate, {observed_slice_count - candidate_slice_count} observed_needs_replay, {unobserved_slice_count} shadow_only_unobserved.",
                220,
            )
        else:
            summary = default_state()["summary"]
    return {
        "kind": coerce_text(payload.get("kind")) or STATE_KIND,
        "available": bool(payload.get("available", bool(slices))),
        "slices": slices,
        "schemaCount": len(slices),
        "observedSliceCount": observed_slice_count,
        "candidateSliceCount": candidate_slice_count,
        "unobservedSliceCount": unobserved_slice_count,
        "sourceCounts": source_counts,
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
        "eventType": coerce_text((payload or {}).get("eventType")) or "procedural_replay_consolidation_refreshed",
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        **(payload if isinstance(payload, dict) else {}),
    }
    append_jsonl(workspace / EVENTS_REL, event)
    return event


def load_turn_state_observations(workspace: pathlib.Path) -> list[dict[str, Any]]:
    turn_state_dir = workspace / TURN_STATE_DIR_REL
    if not turn_state_dir.exists():
        return []
    observations: list[dict[str, Any]] = []
    for path in sorted(turn_state_dir.glob("*.json")):
        payload = read_json(path, {})
        if not isinstance(payload, dict):
            continue
        plan = payload.get("plan") if isinstance(payload.get("plan"), dict) else {}
        origin_class = plan.get("originClass")
        visibility_class = plan.get("visibilityClass")
        if not me_anna_visibility_contract.visible_in_normal_surfaces(origin_class, visibility_class, include_synthetic=False):
            continue
        schema_id_value = coerce_text(payload.get("proceduralSchemaId")) or me_anna_procedural_schema_registry.fastpath_case_schema_id(payload.get("fastpathClass"))
        if not schema_id_value:
            continue
        observations.append(
            {
                "schemaId": schema_id_value,
                "sourceKind": "turn_state",
                "observedAt": coerce_text(plan.get("updatedAt")) or coerce_text(plan.get("createdAt")) or coerce_text(payload.get("createdAt")),
                "sourceRef": coerce_text(payload.get("turnId")) or path.stem,
                "summary": coerce_text(payload.get("reason")) or coerce_text(plan.get("planSummary")),
                "successful": coerce_text(payload.get("status")) == "PASS",
                "verified": coerce_text(payload.get("verificationState")) == "verified",
                "blocked": coerce_text(payload.get("status")) not in {"", "PASS"},
                "allowlisted": bool(((payload.get("proceduralExecutionAllowlist") or {}) if isinstance(payload.get("proceduralExecutionAllowlist"), dict) else {}).get("allowed")),
                "fastPathUsed": bool(payload.get("fastpathUsed")),
            }
        )
    return observations


def load_outbound_action_observations(workspace: pathlib.Path) -> list[dict[str, Any]]:
    state = me_anna_outbound_actions.load_state(workspace)
    actions = state.get("actions") if isinstance(state.get("actions"), list) else []
    observations: list[dict[str, Any]] = []
    for item in actions:
        if not isinstance(item, dict):
            continue
        if not me_anna_visibility_contract.visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=False):
            continue
        action = me_anna_outbound_actions.normalize_action_record(item)
        schema_id_value = coerce_text(action.get("proceduralSchemaId")) or me_anna_procedural_schema_registry.action_kind_schema_id(action.get("actionKind"))
        if not schema_id_value:
            continue
        state_value = coerce_text(action.get("state"))
        observations.append(
            {
                "schemaId": schema_id_value,
                "sourceKind": "outbound_action",
                "observedAt": coerce_text(action.get("updatedAt")) or coerce_text(action.get("createdAt")),
                "sourceRef": coerce_text(action.get("actionId")),
                "summary": coerce_text(action.get("summary")),
                "successful": state_value == "sent",
                "verified": False,
                "blocked": state_value in {"blocked", "failed", "cancelled", "expired"},
                "allowlisted": False,
                "fastPathUsed": False,
            }
        )
    return observations


def load_due_task_observations(workspace: pathlib.Path) -> list[dict[str, Any]]:
    state = me_anna_due_tasks.load_due_task_state(workspace)
    entries = state.get("entries") if isinstance(state.get("entries"), list) else []
    observations: list[dict[str, Any]] = []
    for item in entries:
        if not isinstance(item, dict):
            continue
        if not me_anna_visibility_contract.visible_in_normal_surfaces(item.get("originClass"), item.get("visibilityClass"), include_synthetic=False):
            continue
        entry = me_anna_due_tasks.normalize_due_task_entry(item)
        schema_id_value = coerce_text(entry.get("proceduralSchemaId")) or me_anna_procedural_schema_registry.due_task_class_schema_id(entry.get("taskClass"))
        if not schema_id_value:
            continue
        state_value = coerce_text(entry.get("state"))
        observations.append(
            {
                "schemaId": schema_id_value,
                "sourceKind": "due_task",
                "observedAt": coerce_text(entry.get("updatedAt")) or coerce_text(entry.get("lastExecutionAt")) or coerce_text(entry.get("createdAt")),
                "sourceRef": coerce_text(entry.get("packetId")),
                "summary": coerce_text(entry.get("summary")),
                "successful": state_value == "completed",
                "verified": False,
                "blocked": state_value in {"clarification_sent", "failed", "cancelled", "superseded"},
                "allowlisted": False,
                "fastPathUsed": False,
            }
        )
    return observations


def bump_slice(slice_payload: dict[str, Any], observation: dict[str, Any]) -> dict[str, Any]:
    updated = normalize_slice(slice_payload)
    source_kind = coerce_text(observation.get("sourceKind"))
    if source_kind and source_kind not in updated["observedSourceKinds"]:
        updated["observedSourceKinds"] = [*updated["observedSourceKinds"], source_kind]
    updated["observationCount"] = int(updated.get("observationCount") or 0) + 1
    if observation.get("successful"):
        updated["successfulObservationCount"] = int(updated.get("successfulObservationCount") or 0) + 1
    if observation.get("verified"):
        updated["verifiedObservationCount"] = int(updated.get("verifiedObservationCount") or 0) + 1
    if observation.get("blocked"):
        updated["blockedObservationCount"] = int(updated.get("blockedObservationCount") or 0) + 1
    if observation.get("allowlisted"):
        updated["allowlistedObservationCount"] = int(updated.get("allowlistedObservationCount") or 0) + 1
    if observation.get("fastPathUsed"):
        updated["fastPathObservationCount"] = int(updated.get("fastPathObservationCount") or 0) + 1
    observed_at = coerce_text(observation.get("observedAt"))
    if observed_at and compare_iso(observed_at, coerce_text(updated.get("latestObservedAt"))):
        updated["latestObservedAt"] = observed_at
        updated["latestSourceRef"] = coerce_text(observation.get("sourceRef"))
        updated["latestSummary"] = normalize_preview(observation.get("summary"), 220)
    updated["readinessClass"] = readiness_class_for_slice(updated)
    updated["summary"] = summary_for_slice(updated)
    return updated


def refresh_state(workspace: pathlib.Path, registry_state: dict[str, Any] | None = None) -> dict[str, Any]:
    registry = (
        me_anna_procedural_schema_registry.normalize_state(registry_state)
        if isinstance(registry_state, dict)
        else me_anna_procedural_schema_registry.load_state(workspace)
    )
    slices_by_schema: dict[str, dict[str, Any]] = {}
    for item in registry.get("entries") if isinstance(registry.get("entries"), list) else []:
        if not isinstance(item, dict):
            continue
        normalized_entry = me_anna_procedural_schema_registry.normalize_entry(item)
        schema_id_value = coerce_text(normalized_entry.get("schemaId"))
        if not schema_id_value:
            continue
        slices_by_schema[schema_id_value] = normalize_slice(
            {
                "schemaId": schema_id_value,
                "schemaClass": coerce_text(normalized_entry.get("schemaClass")),
                "matchKey": coerce_text(normalized_entry.get("matchKey")),
                "routeFamily": coerce_text(normalized_entry.get("routeFamily")),
                "enabled": bool(normalized_entry.get("enabled")),
                "rolloutMode": coerce_text(normalized_entry.get("rolloutMode")) or "shadow_only",
            }
        )

    observations = [
        *load_turn_state_observations(workspace),
        *load_outbound_action_observations(workspace),
        *load_due_task_observations(workspace),
    ]
    for observation in observations:
        schema_id_value = coerce_text(observation.get("schemaId"))
        if not schema_id_value:
            continue
        if schema_id_value not in slices_by_schema:
            slices_by_schema[schema_id_value] = normalize_slice({"schemaId": schema_id_value})
        slices_by_schema[schema_id_value] = bump_slice(slices_by_schema[schema_id_value], observation)

    previous = load_state(workspace)
    persisted = write_state(
        workspace,
        {
            "available": True,
            "slices": list(slices_by_schema.values()),
        },
    )
    if json.dumps(previous, ensure_ascii=True, sort_keys=True) != json.dumps(persisted, ensure_ascii=True, sort_keys=True):
        append_event(
            workspace,
            {
                "eventType": "procedural_replay_consolidation_refreshed",
                "schemaCount": int(persisted.get("schemaCount") or 0),
                "observedSliceCount": int(persisted.get("observedSliceCount") or 0),
                "candidateSliceCount": int(persisted.get("candidateSliceCount") or 0),
                "summary": coerce_text(persisted.get("summary")),
            },
        )
    return persisted
