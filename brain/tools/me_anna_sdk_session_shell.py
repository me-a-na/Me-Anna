from __future__ import annotations

import hashlib
import json
import pathlib
from typing import Any

import me_anna_sdk_registry as sdk_registry


SESSION_SHELL_VERSION = "sdk_session_shell_v2"


def coerce_text(value: Any) -> str:
    return sdk_registry.coerce_text(value)


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def lane_state_root(config: dict[str, Any], lane: str) -> pathlib.Path:
    normalized_lane = coerce_text(lane).lower() or "main"
    if normalized_lane == "backvoice":
        configured = coerce_text(config.get("backvoiceStateRoot"))
        return pathlib.Path(configured) if configured else pathlib.Path.home() / ".openclaw-fastlane-backvoice"
    configured = coerce_text(config.get("mainStateRoot"))
    return pathlib.Path(configured) if configured else pathlib.Path.home() / ".openclaw-fastlane"


def cleanup_agent_id(lane: str) -> str:
    return "backvoice" if coerce_text(lane).lower() == "backvoice" else "main"


def build_lane_session_shell(
    config: dict[str, Any],
    *,
    lane: str,
    request_id: str,
) -> dict[str, Any]:
    normalized_lane = coerce_text(lane).lower() or "main"
    prefix_key = "syntheticBackvoiceSessionKeyPrefix" if normalized_lane == "backvoice" else "syntheticMainSessionKeyPrefix"
    request_token = hashlib.sha256(coerce_text(request_id).encode("utf-8", errors="replace")).hexdigest()[:16]
    session_key = f"{coerce_text(config.get(prefix_key))}{normalized_lane}:{request_token}"
    return {
        "sessionShellVersion": SESSION_SHELL_VERSION,
        "lane": normalized_lane,
        "requestId": coerce_text(request_id),
        "sessionKey": session_key,
        "syntheticHidden": True,
        "liveTransportAllowed": bool(config.get("liveBackvoiceTransportEnabled")) if normalized_lane == "backvoice" else bool(config.get("liveMainTransportEnabled")),
        "stateRoot": str(lane_state_root(config, normalized_lane)),
        "cleanupAgentId": cleanup_agent_id(normalized_lane),
        "cleanupPlan": build_cleanup_plan(config, lane=normalized_lane, session_key=session_key),
        "createdAt": sdk_registry.now_iso(),
    }


def build_cleanup_plan(
    config: dict[str, Any],
    *,
    lane: str,
    session_key: str,
    session_id: str = "",
) -> dict[str, Any]:
    normalized_lane = coerce_text(lane).lower() or "main"
    return {
        "sessionShellVersion": SESSION_SHELL_VERSION,
        "lane": normalized_lane,
        "stateRoot": str(lane_state_root(config, normalized_lane)),
        "agentId": cleanup_agent_id(normalized_lane),
        "sessionKey": coerce_text(session_key),
        "sessionId": coerce_text(session_id),
    }


def load_session_index(state_root: pathlib.Path, agent_id: str) -> dict[str, Any]:
    index_path = state_root / "agents" / agent_id / "sessions" / "sessions.json"
    payload = read_json(index_path, {})
    return payload if isinstance(payload, dict) else {}


def resolve_session_key_from_index(state_root: pathlib.Path, agent_id: str, session_id: str) -> str:
    normalized_session_id = coerce_text(session_id)
    if not normalized_session_id:
        return ""
    payload = load_session_index(state_root, agent_id)
    for key, value in payload.items():
        entry = value if isinstance(value, dict) else {}
        if coerce_text(entry.get("sessionId")) == normalized_session_id:
            return coerce_text(key)
    return ""


def session_residue_state(plan: dict[str, Any]) -> dict[str, Any]:
    state_root = pathlib.Path(coerce_text(plan.get("stateRoot")))
    agent_id = coerce_text(plan.get("agentId"))
    session_key = coerce_text(plan.get("sessionKey"))
    session_id = coerce_text(plan.get("sessionId"))
    payload = load_session_index(state_root, agent_id)
    entry = payload.get(session_key) if isinstance(payload.get(session_key), dict) else {}
    resolved_session_key = resolve_session_key_from_index(state_root, agent_id, session_id) if session_id else ""
    session_file = pathlib.Path(coerce_text(entry.get("sessionFile"))) if coerce_text(entry.get("sessionFile")) else None
    fallback_file = state_root / "agents" / agent_id / "sessions" / f"{session_id}.jsonl" if session_id else None
    residue_paths = [str(path) for path in [session_file, fallback_file] if path is not None and path.exists()]
    return {
        "sessionKeyPresent": bool(session_key and session_key in payload),
        "sessionIdPresent": bool(session_id and resolved_session_key),
        "sessionFilePresent": bool(session_file is not None and session_file.exists()),
        "fallbackFilePresent": bool(fallback_file is not None and fallback_file.exists()),
        "sessionResidueObserved": bool(residue_paths) or bool(session_key and session_key in payload) or bool(session_id and resolved_session_key),
        "resolvedSessionKey": resolved_session_key,
        "residuePaths": residue_paths,
    }


def cleanup_session(plan: dict[str, Any]) -> dict[str, Any]:
    state_root = pathlib.Path(coerce_text(plan.get("stateRoot")))
    agent_id = coerce_text(plan.get("agentId"))
    session_key = coerce_text(plan.get("sessionKey"))
    session_id = coerce_text(plan.get("sessionId"))
    index_path = state_root / "agents" / agent_id / "sessions" / "sessions.json"
    payload = load_session_index(state_root, agent_id)
    resolved_session_key = session_key or resolve_session_key_from_index(state_root, agent_id, session_id)
    entry = payload.get(resolved_session_key) if isinstance(payload.get(resolved_session_key), dict) else {}
    session_file = pathlib.Path(coerce_text(entry.get("sessionFile"))) if coerce_text(entry.get("sessionFile")) else None
    if resolved_session_key and resolved_session_key in payload:
        del payload[resolved_session_key]
        index_path.parent.mkdir(parents=True, exist_ok=True)
        index_path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    if session_file is not None:
        session_file.unlink(missing_ok=True)
        session_file.with_suffix(session_file.suffix + ".lock").unlink(missing_ok=True)
    if session_id:
        fallback_file = index_path.parent / f"{session_id}.jsonl"
        fallback_file.unlink(missing_ok=True)
        fallback_file.with_suffix(fallback_file.suffix + ".lock").unlink(missing_ok=True)
    residue = session_residue_state({**plan, "sessionKey": resolved_session_key or session_key})
    return {
        **residue,
        "cleanupObserved": not bool(residue.get("sessionResidueObserved")),
        "cleanupPlan": {**plan, "sessionKey": resolved_session_key or session_key},
    }
