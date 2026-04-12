#!/usr/bin/env python3
"""Grouped runtime/status/recover controller wrappers for daemon use."""

from __future__ import annotations

import importlib
import json
import os
import pathlib
from datetime import datetime, timezone
from typing import Any

from me_anna_ctl_command_bridge import invoke_command
import me_anna_ctl_rpc as ctl_rpc


CONTROLLER_HOT_READ_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "controller-hot-read-state.json"
CONTROLLER_DAEMON_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "controller-daemon-state.json"
CONTROLLER_HOT_READ_STALE_SECONDS = 300
SYNTHETIC_SESSION_EXACT = {"__no_session__", "__idle__"}
SYNTHETIC_SESSION_PREFIXES = (
    "me-anna-regression-",
    "anon:",
    "agent:main:anon:",
    "agent:backvoice:sdk-handshake:",
)


def _load_core():
    return importlib.import_module("me_anna_ctl_core")


def _read_json(path: pathlib.Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}
    return payload if isinstance(payload, dict) else {}


def _hot_read_state(workspace: pathlib.Path) -> dict[str, Any]:
    return _read_json(pathlib.Path(workspace).resolve() / CONTROLLER_HOT_READ_STATE_REL)


def _parse_iso_utc(value: Any) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        normalized = text.replace("Z", "+00:00")
        parsed = datetime.fromisoformat(normalized)
    except Exception:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _hot_state_is_fresh(state: dict[str, Any]) -> bool:
    if not isinstance(state, dict) or not bool(state.get("available")):
        return False
    snapshot_at = _parse_iso_utc(state.get("snapshotAt"))
    if snapshot_at is None:
        return False
    return (datetime.now(timezone.utc) - snapshot_at).total_seconds() <= CONTROLLER_HOT_READ_STALE_SECONDS


def _is_synthetic_session_key(value: Any) -> bool:
    normalized = str(value or "").strip()
    if not normalized:
        return False
    if normalized in SYNTHETIC_SESSION_EXACT:
        return True
    return any(normalized.startswith(prefix) for prefix in SYNTHETIC_SESSION_PREFIXES)


def _read_controller_daemon_pid(workspace: pathlib.Path) -> int:
    observation = ctl_rpc.canonical_daemon_observation(pathlib.Path(workspace).resolve())
    payload = observation.get("state") if isinstance(observation.get("state"), dict) else _read_json(pathlib.Path(workspace).resolve() / CONTROLLER_DAEMON_STATE_REL)
    try:
        return int((payload if isinstance(payload, dict) else {}).get("pid") or 0)
    except Exception:
        return 0


def _process_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _hot_state_requires_refresh(workspace: pathlib.Path, state: dict[str, Any]) -> bool:
    if not isinstance(state, dict):
        return True
    latest_turn = state.get("latestTurn") if isinstance(state.get("latestTurn"), dict) else {}
    if _is_synthetic_session_key(latest_turn.get("sessionKey")):
        return True
    hot_daemon = state.get("controllerDaemonState") if isinstance(state.get("controllerDaemonState"), dict) else {}
    try:
        hot_pid = int(hot_daemon.get("pid") or 0)
    except Exception:
        hot_pid = 0
    observation = ctl_rpc.canonical_daemon_observation(pathlib.Path(workspace).resolve())
    current_state = observation.get("state") if isinstance(observation.get("state"), dict) else {}
    current_pid = int((current_state if isinstance(current_state, dict) else {}).get("pid") or 0)
    if current_pid > 0 and hot_pid != current_pid:
        return True
    if hot_pid > 0 and not _process_alive(hot_pid):
        return True
    if isinstance(observation.get("rogueInstances"), list) and observation.get("rogueInstances"):
        return True
    return False


def _apply_canonical_daemon_state(workspace: pathlib.Path, view: dict[str, Any]) -> dict[str, Any]:
    payload = dict(view if isinstance(view, dict) else {})
    observation = ctl_rpc.canonical_daemon_observation(pathlib.Path(workspace).resolve())
    state = observation.get("state") if isinstance(observation.get("state"), dict) else {}
    rogue_instances = observation.get("rogueInstances") if isinstance(observation.get("rogueInstances"), list) else []
    if isinstance(state, dict) and state:
        payload["controllerDaemonState"] = state
        payload["controllerDaemonReady"] = bool(state.get("ready")) or bool(payload.get("controllerDaemonReady"))
    payload["controllerDaemonOwnership"] = {
        "serviceManagedWorkspace": bool((state or {}).get("serviceManagedWorkspace")),
        "canonicalPid": int((state or {}).get("pid") or 0),
        "canonicalOrigin": str((state or {}).get("daemonOrigin") or ""),
        "roguePids": [
            int(item.get("pid") or 0)
            for item in rogue_instances
            if isinstance(item, dict) and int(item.get("pid") or 0) > 0
        ],
    }
    return payload


def status_get(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    resolved_workspace = pathlib.Path(workspace).resolve()
    state = _hot_read_state(resolved_workspace)
    view = state.get("statusView") if isinstance(state.get("statusView"), dict) else {}
    if view and _hot_state_is_fresh(state) and not _hot_state_requires_refresh(resolved_workspace, view):
        return _apply_canonical_daemon_state(resolved_workspace, view)
    core = _load_core()
    include_synthetic = bool((payload or {}).get("includeSynthetic")) if isinstance(payload, dict) else False
    refreshed = core.refresh_controller_hot_read_state(
        resolved_workspace,
        include_synthetic=include_synthetic,
        force=True,
    )
    refreshed_view = refreshed.get("statusView") if isinstance(refreshed.get("statusView"), dict) else {}
    if refreshed_view:
        return _apply_canonical_daemon_state(resolved_workspace, refreshed_view)
    return _apply_canonical_daemon_state(
        resolved_workspace,
        core.build_controller_hot_status_response(resolved_workspace, include_synthetic=include_synthetic),
    )


def turn_state_get(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_turn_state, workspace, payload)


def debug_context_get(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_debug_context, workspace, payload)


def recover_get(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    resolved_workspace = pathlib.Path(workspace).resolve()
    state = _hot_read_state(resolved_workspace)
    view = state.get("recoverView") if isinstance(state.get("recoverView"), dict) else {}
    if view and _hot_state_is_fresh(state) and not _hot_state_requires_refresh(resolved_workspace, view):
        return _apply_canonical_daemon_state(resolved_workspace, view)
    core = _load_core()
    include_synthetic = bool((payload or {}).get("includeSynthetic")) if isinstance(payload, dict) else False
    refreshed = core.refresh_controller_hot_read_state(
        resolved_workspace,
        include_synthetic=include_synthetic,
        force=True,
    )
    refreshed_view = refreshed.get("recoverView") if isinstance(refreshed.get("recoverView"), dict) else {}
    if refreshed_view:
        return _apply_canonical_daemon_state(resolved_workspace, refreshed_view)
    return _apply_canonical_daemon_state(
        resolved_workspace,
        core.build_controller_hot_recover_response(resolved_workspace, include_synthetic=include_synthetic),
    )


def temporal_awareness_review(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_temporal_awareness_review, workspace, payload)


def recall_family_review(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_recall_family_review, workspace, payload)


def spacetime_journal_review(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_spacetime_journal_review, workspace, payload)


def spacetime_journal_import(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_spacetime_journal_import, workspace, payload)


def due_task_review(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_due_task_review, workspace, payload)


def headvoice_query_review(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_headvoice_query_review, workspace, payload)


def headvoice_query_import(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_headvoice_query_import, workspace, payload)


def headvoice_query_reconcile(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    core = _load_core()
    return invoke_command(core.cmd_headvoice_query_reconcile, workspace, payload)
