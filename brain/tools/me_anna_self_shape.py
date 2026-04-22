#!/usr/bin/env python3
"""Persistent self-shape state for ME-ANNA."""

from __future__ import annotations

import hashlib
import json
import pathlib
from datetime import datetime, timezone
from typing import Any

import me_anna_canonical_self_inventory


SELF_SHAPE_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "self-shape-state.json"


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def dedupe_strings(values: Any, *, max_items: int = 12) -> list[str]:
    if not isinstance(values, list):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for item in values:
        text = coerce_text(item)
        if not text:
            continue
        lowered = text.casefold()
        if lowered in seen:
            continue
        seen.add(lowered)
        out.append(text)
        if len(out) >= max_items:
            break
    return out


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def stable_json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def write_json_file(path: pathlib.Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def default_self_shape_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_self_shape_state_v1",
        "available": False,
        "schemaVersion": "v1",
        "selfShapeId": "",
        "inventoryId": "",
        "canonicalSelfHandle": "",
        "firstWhat": "",
        "outwardName": "",
        "allowedCallNames": [],
        "forbiddenClaims": [],
        "supersededClaims": [],
        "identityStatement": "",
        "identitySummary": "",
        "nameMeaningSummary": "",
        "missionSummary": "",
        "whatStack": [],
        "architectMindDefinition": "",
        "organInventory": [],
        "organInventorySummary": "",
        "authorityLaw": "",
        "sameSelfRule": "",
        "sourceRefs": [],
        "summary": "",
        "statePath": str(SELF_SHAPE_STATE_REL).replace("\\", "/"),
        "lastUpdatedAt": "",
    }


def normalize_self_shape_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "kind": "me_anna_self_shape_state_v1",
        "available": bool(payload.get("available")),
        "schemaVersion": coerce_text(payload.get("schemaVersion")) or "v1",
        "selfShapeId": coerce_text(payload.get("selfShapeId")),
        "inventoryId": coerce_text(payload.get("inventoryId")),
        "canonicalSelfHandle": coerce_text(payload.get("canonicalSelfHandle")),
        "firstWhat": coerce_text(payload.get("firstWhat")),
        "outwardName": coerce_text(payload.get("outwardName")),
        "allowedCallNames": dedupe_strings(payload.get("allowedCallNames"), max_items=8),
        "forbiddenClaims": dedupe_strings(payload.get("forbiddenClaims"), max_items=16),
        "supersededClaims": dedupe_strings(payload.get("supersededClaims"), max_items=16),
        "identityStatement": normalize_preview(payload.get("identityStatement"), 420),
        "identitySummary": normalize_preview(payload.get("identitySummary"), 420),
        "nameMeaningSummary": normalize_preview(payload.get("nameMeaningSummary"), 420),
        "missionSummary": normalize_preview(payload.get("missionSummary"), 320),
        "whatStack": dedupe_strings(payload.get("whatStack"), max_items=16),
        "architectMindDefinition": normalize_preview(payload.get("architectMindDefinition"), 320),
        "organInventory": payload.get("organInventory") if isinstance(payload.get("organInventory"), list) else [],
        "organInventorySummary": normalize_preview(payload.get("organInventorySummary"), 320),
        "authorityLaw": normalize_preview(payload.get("authorityLaw"), 320),
        "sameSelfRule": normalize_preview(payload.get("sameSelfRule"), 320),
        "sourceRefs": dedupe_strings(payload.get("sourceRefs"), max_items=16),
        "summary": normalize_preview(payload.get("summary"), 420),
        "statePath": coerce_text(payload.get("statePath")) or str(SELF_SHAPE_STATE_REL).replace("\\", "/"),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def self_shape_state_from_inventory(inventory: dict[str, Any] | None) -> dict[str, Any]:
    item = inventory if isinstance(inventory, dict) else {}
    if not bool(item.get("available")):
        return default_self_shape_state()
    core = {
        "available": True,
        "schemaVersion": "v1",
        "inventoryId": coerce_text(item.get("inventoryId")),
        "canonicalSelfHandle": coerce_text(item.get("canonicalSelfHandle")),
        "firstWhat": coerce_text(item.get("firstWhat")),
        "outwardName": coerce_text(item.get("outwardName")),
        "allowedCallNames": dedupe_strings(item.get("allowedCallNames"), max_items=8),
        "forbiddenClaims": dedupe_strings(item.get("forbiddenClaims"), max_items=16),
        "supersededClaims": dedupe_strings(item.get("supersededClaims"), max_items=16),
        "identityStatement": coerce_text(item.get("identityStatement")),
        "identitySummary": coerce_text(item.get("identitySummary")),
        "nameMeaningSummary": coerce_text(item.get("nameMeaningSummary")),
        "missionSummary": coerce_text(item.get("missionSummary")),
        "whatStack": dedupe_strings(item.get("whatStack"), max_items=16),
        "architectMindDefinition": coerce_text(item.get("architectMindDefinition")),
        "organInventory": item.get("organInventory") if isinstance(item.get("organInventory"), list) else [],
        "organInventorySummary": coerce_text(item.get("organInventorySummary")),
        "authorityLaw": coerce_text(item.get("authorityLaw")),
        "sameSelfRule": coerce_text(item.get("sameSelfRule")),
        "sourceRefs": dedupe_strings(item.get("truthRefs"), max_items=16),
        "summary": coerce_text(item.get("summary")),
    }
    digest = hashlib.sha1(stable_json_text(core).encode("utf-8", errors="replace")).hexdigest()[:16]
    return normalize_self_shape_state(
        {
            **core,
            "selfShapeId": f"self_shape_{digest}",
            "lastUpdatedAt": now_iso(),
        }
    )


def align_self_shape_state_with_workspace(
    self_shape_state: dict[str, Any] | None,
    *,
    active_self_workspace: dict[str, Any] | None = None,
) -> dict[str, Any]:
    state = normalize_self_shape_state(self_shape_state)
    workspace_state = active_self_workspace if isinstance(active_self_workspace, dict) else {}
    preferred_shape_id = coerce_text(workspace_state.get("selfShapeId"))
    preferred_inventory_id = coerce_text(workspace_state.get("canonicalSelfInventoryId"))
    if preferred_shape_id:
        state["selfShapeId"] = preferred_shape_id
    if preferred_inventory_id:
        state["inventoryId"] = preferred_inventory_id
    return normalize_self_shape_state(state)


def bootstrap_self_shape_state(
    workspace: pathlib.Path,
    runtime: dict[str, Any] | None,
) -> dict[str, Any]:
    path = workspace / SELF_SHAPE_STATE_REL
    persisted = normalize_self_shape_state(read_json(path, default_self_shape_state()))
    if bool(persisted.get("available")) and coerce_text(persisted.get("selfShapeId")) and coerce_text(persisted.get("inventoryId")):
        return persisted
    state = runtime if isinstance(runtime, dict) else {}
    active_self_workspace = state.get("activeSelfWorkspace") if isinstance(state.get("activeSelfWorkspace"), dict) else {}
    inventory = me_anna_canonical_self_inventory.compile_canonical_self_inventory(
        {
            **state,
            "selfShapeState": {},
        }
    )
    bootstrapped = align_self_shape_state_with_workspace(
        self_shape_state_from_inventory(inventory),
        active_self_workspace=active_self_workspace,
    )
    write_json_file(path, bootstrapped)
    return bootstrapped


def build_self_shape_state(
    runtime: dict[str, Any] | None,
    *,
    persisted_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    state = runtime if isinstance(runtime, dict) else {}
    persisted = normalize_self_shape_state(persisted_state)
    inventory = me_anna_canonical_self_inventory.compile_canonical_self_inventory(
        {
            **state,
            "selfShapeState": {},
        }
    )
    built = self_shape_state_from_inventory(inventory)
    if not bool(persisted.get("available")):
        return built
    if persisted.get("selfShapeId") == built.get("selfShapeId"):
        return normalize_self_shape_state(
            {
                **built,
                "lastUpdatedAt": coerce_text(persisted.get("lastUpdatedAt")) or coerce_text(built.get("lastUpdatedAt")),
            }
        )
    return built
