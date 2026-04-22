#!/usr/bin/env python3
"""Local RPC client/state helpers for the ME-ANNA controller daemon."""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import secrets
import shutil
import socket
import subprocess
import sys
import textwrap
import time
import urllib.error
import urllib.request
from typing import Any

import ctl_foundation_io as foundation
import me_anna_ctl_probe_cache as probe_cache


CONTROLLER_DAEMON_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "controller-daemon-state.json"
CONTROLLER_DAEMON_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "controller-daemon-events.jsonl"
CONTROLLER_DAEMON_TOKEN_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "controller-daemon-token.txt"
CONTROLLER_DAEMON_BOOTSTRAP_LOCK_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "controller-daemon-bootstrap.lock"
CONTROLLER_SERVICE_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "controller-service-state.json"
CONTROLLER_DAEMON_SCRIPT_REL = pathlib.Path("brain") / "tools" / "me_anna_ctl_daemon.py"
CONTROLLER_DAEMON_GUARDIAN_REL = pathlib.Path("brain") / "tools" / "me_anna_ctl_daemon_guardian.ps1"
CONTROLLER_WINSW_HELPER_REL = pathlib.Path("brain") / "tools" / "controller-daemon-winsw.ps1"

CONTROLLER_DAEMON_HOST = "127.0.0.1"
CONTROLLER_DAEMON_PORT_START = 18791
CONTROLLER_DAEMON_PORT_END = 18810
CONTROLLER_DAEMON_BOOTSTRAP_WAIT_SECONDS = 20.0
CONTROLLER_DAEMON_RETRY_WAIT_SECONDS = 0.8
CONTROLLER_DAEMON_BOOTSTRAP_LOCK_STALE_SECONDS = 90.0
CONTROLLER_DAEMON_TASK_NAME = "OpenClaw Controller Daemon (fastlane)"
CONTROLLER_WINSW_SERVICE_NAME = "MEAnnaControllerDaemon"

HOT_COMMAND_METHODS: dict[str, str] = {
    "turn-start": "turn.start",
    "turn-state": "turn.state.get",
    "debug-context": "debug.context.get",
    "recall-family-review": "recall.family.review",
    "status": "status.get",
    "recover": "recover.get",
    "status-deep": "status.deep",
    "recover-deep": "recover.deep",
    "temporal-awareness-review": "temporal.awareness.review",
    "spacetime-journal-review": "spacetime.journal.review",
    "spacetime-journal-import": "spacetime.journal.import",
    "due-task-review": "due.task.review",
    "headvoice-query-review": "headvoice.query.review",
    "headvoice-query-import": "headvoice.query.import",
    "headvoice-query-reconcile": "headvoice.query.reconcile",
    "temporal-law-reconcile": "temporal.reconcile",
    "outbound-action-reconcile": "outbound.reconcile",
    "deliver-operator-messages": "delivery.run",
    "consume-wake-queue": "wake.consume",
    "healing-cycle": "healing.run",
    "sensor-watch": "sensor.watch",
    "11d-reconcile": "11d.reconcile",
    "implementation-awareness-refresh": "implementation.awareness.refresh",
    "idle-deliberation-drain": "idle.deliberation.drain",
    "probe-refresh": "probe.refresh",
}

HOT_COMMANDS = set(HOT_COMMAND_METHODS.keys())
HOT_COMMAND_TIMEOUT_SECONDS_DEFAULT = 30
HOT_COMMAND_TIMEOUT_SECONDS_TURN_START = 900
HOT_COMMAND_TIMEOUT_SECONDS_STATUS = 30
HOT_COMMAND_TIMEOUT_SECONDS_STATUS_DEEP = 600
HOT_COMMAND_TIMEOUT_SECONDS_11D_RECONCILE = 600


def now_iso() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def hot_command_timeout_seconds(command: str) -> int:
    normalized = coerce_text(command)
    if normalized == "turn-start":
        return HOT_COMMAND_TIMEOUT_SECONDS_TURN_START
    if normalized == "11d-reconcile":
        return HOT_COMMAND_TIMEOUT_SECONDS_11D_RECONCILE
    if normalized in {"status", "recover"}:
        return HOT_COMMAND_TIMEOUT_SECONDS_STATUS
    if normalized in {"status-deep", "recover-deep"}:
        return HOT_COMMAND_TIMEOUT_SECONDS_STATUS_DEEP
    return HOT_COMMAND_TIMEOUT_SECONDS_DEFAULT


def local_hot_fallback(method: str, workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    normalized = coerce_text(method)
    if normalized not in {"status.get", "recover.get", "status.deep", "recover.deep"}:
        return {}
    import me_anna_ctl_runtime

    if normalized == "status.get":
        result = me_anna_ctl_runtime.status_get(workspace, payload if isinstance(payload, dict) else {})
    elif normalized == "recover.get":
        result = me_anna_ctl_runtime.recover_get(workspace, payload if isinstance(payload, dict) else {})
    elif normalized == "status.deep":
        result = me_anna_ctl_runtime.status_deep_get(workspace, payload if isinstance(payload, dict) else {})
    else:
        result = me_anna_ctl_runtime.recover_deep_get(workspace, payload if isinstance(payload, dict) else {})
    return result if isinstance(result, dict) else {}


def should_use_local_hot_fallback(method: str, result: dict[str, Any] | None) -> bool:
    normalized = coerce_text(method)
    if normalized not in {"status.get", "recover.get", "status.deep", "recover.deep"}:
        return False
    reason = coerce_text((result or {}).get("reason"))
    if not reason:
        return False
    return (
        reason.startswith("controller_daemon_request_failed")
        or reason.startswith("controller_daemon_unavailable")
        or reason.startswith("controller_daemon_invalid_output")
        or "me_anna_ctl_rpc" in reason
    )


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


def token_hash(token: str) -> str:
    text = coerce_text(token)
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest() if text else ""


def load_token(workspace: pathlib.Path) -> str:
    path = workspace / CONTROLLER_DAEMON_TOKEN_REL
    if not path.exists():
        return ""
    try:
        return coerce_text(path.read_text(encoding="utf-8"))
    except Exception:
        return ""


def write_token(workspace: pathlib.Path, token: str) -> str:
    path = workspace / CONTROLLER_DAEMON_TOKEN_REL
    ensure_parent(path)
    path.write_text(coerce_text(token) + "\n", encoding="utf-8")
    return str(path.relative_to(workspace)).replace("\\", "/")


def default_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_controller_daemon_state_v1",
        "available": False,
        "ready": False,
        "host": CONTROLLER_DAEMON_HOST,
        "port": 0,
        "pid": 0,
        "startedAt": "",
        "heartbeatAt": "",
        "tokenHash": "",
        "tokenPath": str(CONTROLLER_DAEMON_TOKEN_REL).replace("\\", "/"),
        "daemonOrigin": "",
        "serviceManagedWorkspace": False,
        "ownershipWarnings": [],
        "lastError": "",
        "summary": "Controller daemon is inactive.",
        "statePath": str(CONTROLLER_DAEMON_STATE_REL).replace("\\", "/"),
        "eventsPath": str(CONTROLLER_DAEMON_EVENTS_REL).replace("\\", "/"),
    }


def normalize_state(payload: dict[str, Any] | None) -> dict[str, Any]:
    item = payload if isinstance(payload, dict) else {}
    base = default_state()
    out = {**base, **item}
    out["available"] = bool(out.get("available"))
    out["ready"] = bool(out.get("ready"))
    out["host"] = coerce_text(out.get("host")) or CONTROLLER_DAEMON_HOST
    out["port"] = max(0, int(out.get("port") or 0))
    out["pid"] = max(0, int(out.get("pid") or 0))
    out["startedAt"] = coerce_text(out.get("startedAt"))
    out["heartbeatAt"] = coerce_text(out.get("heartbeatAt"))
    out["tokenHash"] = coerce_text(out.get("tokenHash"))
    out["tokenPath"] = coerce_text(out.get("tokenPath")) or str(CONTROLLER_DAEMON_TOKEN_REL).replace("\\", "/")
    out["daemonOrigin"] = coerce_text(out.get("daemonOrigin"))
    out["serviceManagedWorkspace"] = bool(out.get("serviceManagedWorkspace"))
    warnings = out.get("ownershipWarnings") if isinstance(out.get("ownershipWarnings"), list) else []
    out["ownershipWarnings"] = [normalize_preview(item, 120) for item in warnings if coerce_text(item)][:8]
    out["lastError"] = normalize_preview(out.get("lastError"), 220)
    out["summary"] = normalize_preview(out.get("summary"), 220) or ("Controller daemon is ready." if out["ready"] else "Controller daemon is inactive.")
    out["statePath"] = str(CONTROLLER_DAEMON_STATE_REL).replace("\\", "/")
    out["eventsPath"] = str(CONTROLLER_DAEMON_EVENTS_REL).replace("\\", "/")
    return out


def load_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_state(read_json(workspace / CONTROLLER_DAEMON_STATE_REL, {}))


def write_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    state = normalize_state(payload)
    write_json(workspace / CONTROLLER_DAEMON_STATE_REL, state)
    return state


def append_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventType": coerce_text((payload or {}).get("eventType")) or "controller_daemon_event",
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        "summary": normalize_preview((payload or {}).get("summary"), 220),
        "reason": normalize_preview((payload or {}).get("reason"), 220),
        "port": max(0, int((payload or {}).get("port") or 0)),
        "pid": max(0, int((payload or {}).get("pid") or 0)),
    }
    append_jsonl(workspace / CONTROLLER_DAEMON_EVENTS_REL, event)
    return event


def normalize_windows_match_text(value: Any) -> str:
    return coerce_text(value).lower().replace("/", "\\")


def powershell_single_quoted(value: Any) -> str:
    return coerce_text(value).replace("'", "''")


def controller_winsw_root(workspace: pathlib.Path) -> pathlib.Path:
    return workspace / "brain" / "_state" / "lifecycle" / "winsw" / "controller-daemon"


def controller_winsw_exe_path(workspace: pathlib.Path) -> pathlib.Path:
    return controller_winsw_root(workspace) / f"{CONTROLLER_WINSW_SERVICE_NAME}.exe"


def controller_winsw_helper_path(workspace: pathlib.Path) -> pathlib.Path:
    return workspace / CONTROLLER_WINSW_HELPER_REL


def query_controller_service_detail(workspace: pathlib.Path) -> dict[str, Any]:
    service_literal = powershell_single_quoted(CONTROLLER_WINSW_SERVICE_NAME)
    command = textwrap.dedent(
        f"""
        [Console]::OutputEncoding=[System.Text.Encoding]::UTF8
        $serviceName = '{service_literal}'
        $service = Get-CimInstance Win32_Service -Filter ("Name='" + $serviceName + "'") -ErrorAction SilentlyContinue
        if ($null -eq $service) {{ return }}
        [pscustomobject]@{{
          serviceName = [string]$service.Name
          displayName = [string]$service.DisplayName
          state = [string]$service.State
          started = [bool]$service.Started
          startMode = [string]$service.StartMode
          pathName = [string]$service.PathName
          startName = [string]$service.StartName
        }} | ConvertTo-Json -Depth 4 -Compress
        """
    ).strip()
    try:
        proc = foundation.run_hidden_subprocess(
            ["powershell", "-NoProfile", "-Command", command],
            cwd=workspace,
            timeout=8,
        )
    except Exception:
        return {}
    if int(proc.returncode or 1) != 0:
        return {}
    try:
        parsed = json.loads(coerce_text(proc.stdout))
    except Exception:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def controller_service_observation(workspace: pathlib.Path) -> dict[str, Any]:
    persisted = read_json(workspace / CONTROLLER_SERVICE_STATE_REL, {})
    detail = query_controller_service_detail(workspace)
    winsw_exe = coerce_text((persisted if isinstance(persisted, dict) else {}).get("winswExePath")) or str(controller_winsw_exe_path(workspace))
    direct_service_path = coerce_text((detail if isinstance(detail, dict) else {}).get("pathName"))
    direct_service_matches_workspace = bool(detail) and normalize_windows_match_text(direct_service_path).find(normalize_windows_match_text(winsw_exe)) >= 0
    persisted_service_path = coerce_text((persisted if isinstance(persisted, dict) else {}).get("servicePath"))
    persisted_service_matches_workspace = (
        bool((persisted if isinstance(persisted, dict) else {}).get("serviceExists"))
        and normalize_windows_match_text(persisted_service_path).find(normalize_windows_match_text(winsw_exe)) >= 0
    )
    service_exists = bool(direct_service_matches_workspace or persisted_service_matches_workspace)
    manager = "winsw_service" if service_exists else coerce_text((persisted if isinstance(persisted, dict) else {}).get("manager")) or "manual"
    return {
        "manager": manager,
        "serviceExists": service_exists,
        "serviceStarted": bool(detail.get("started")) if direct_service_matches_workspace else bool((persisted if isinstance(persisted, dict) else {}).get("serviceStarted")) if persisted_service_matches_workspace else False,
        "serviceState": coerce_text((detail if direct_service_matches_workspace and isinstance(detail, dict) else {}).get("state") or (persisted if persisted_service_matches_workspace and isinstance(persisted, dict) else {}).get("serviceState")),
        "servicePath": coerce_text(direct_service_path if direct_service_matches_workspace else persisted_service_path if persisted_service_matches_workspace else ""),
        "serviceUser": coerce_text((detail if direct_service_matches_workspace and isinstance(detail, dict) else {}).get("startName") or (persisted if persisted_service_matches_workspace and isinstance(persisted, dict) else {}).get("serviceUser")),
        "canonicalDaemonPid": max(0, int((persisted if isinstance(persisted, dict) else {}).get("canonicalDaemonPid") or 0)),
        "rogueDaemonPids": [
            max(0, int(item or 0))
            for item in (((persisted if isinstance(persisted, dict) else {}).get("rogueDaemonPids")) if isinstance((persisted if isinstance(persisted, dict) else {}).get("rogueDaemonPids"), list) else [])
            if max(0, int(item or 0)) > 0
        ],
        "winswExePath": winsw_exe,
        "helperPath": str(controller_winsw_helper_path(workspace)),
    }


def lightweight_controller_service_observation(workspace: pathlib.Path) -> dict[str, Any]:
    persisted = read_json(workspace / CONTROLLER_SERVICE_STATE_REL, {})
    winsw_exe = coerce_text((persisted if isinstance(persisted, dict) else {}).get("winswExePath")) or str(controller_winsw_exe_path(workspace))
    persisted_service_path = coerce_text((persisted if isinstance(persisted, dict) else {}).get("servicePath"))
    persisted_service_matches_workspace = (
        bool((persisted if isinstance(persisted, dict) else {}).get("serviceExists"))
        and normalize_windows_match_text(persisted_service_path).find(normalize_windows_match_text(winsw_exe)) >= 0
    )
    service_exists = bool(persisted_service_matches_workspace)
    manager = "winsw_service" if service_exists else coerce_text((persisted if isinstance(persisted, dict) else {}).get("manager")) or "manual"
    return {
        "manager": manager,
        "serviceExists": service_exists,
        "serviceStarted": bool((persisted if isinstance(persisted, dict) else {}).get("serviceStarted")) if persisted_service_matches_workspace else False,
        "serviceState": coerce_text((persisted if isinstance(persisted, dict) else {}).get("serviceState")) if persisted_service_matches_workspace else "",
        "servicePath": persisted_service_path if persisted_service_matches_workspace else "",
        "serviceUser": coerce_text((persisted if isinstance(persisted, dict) else {}).get("serviceUser")) if persisted_service_matches_workspace else "",
        "canonicalDaemonPid": max(0, int((persisted if isinstance(persisted, dict) else {}).get("canonicalDaemonPid") or 0)),
        "rogueDaemonPids": [
            max(0, int(item or 0))
            for item in (((persisted if isinstance(persisted, dict) else {}).get("rogueDaemonPids")) if isinstance((persisted if isinstance(persisted, dict) else {}).get("rogueDaemonPids"), list) else [])
            if max(0, int(item or 0)) > 0
        ],
        "winswExePath": winsw_exe,
        "helperPath": str(controller_winsw_helper_path(workspace)),
    }


def workspace_is_service_managed(workspace: pathlib.Path, service_state: dict[str, Any] | None = None) -> bool:
    state = service_state if isinstance(service_state, dict) else controller_service_observation(workspace)
    return coerce_text(state.get("manager")) == "winsw_service" and bool(state.get("serviceExists"))


def running_daemon_process_rows(workspace: pathlib.Path) -> list[dict[str, Any]]:
    script = workspace / CONTROLLER_DAEMON_SCRIPT_REL
    if not script.exists():
        return []
    script_literal = powershell_single_quoted(str(script))
    command = (
        "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; "
        + "$scriptPath = '"
        + script_literal
        + "'.ToLower().Replace('/','\\'); "
        + "Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { "
        + "(($_.Name -eq 'python.exe') -or ($_.Name -eq 'pythonw.exe')) -and "
        + "([string]$_.CommandLine).ToLower().Replace('/','\\').Contains($scriptPath) "
        + "} | Sort-Object CreationDate -Descending | "
        + "Select-Object ProcessId,ParentProcessId,Name,CommandLine,CreationDate | ConvertTo-Json -Depth 4 -Compress"
    )
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            cwd=workspace,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=8,
            check=False,
        )
    except Exception:
        return []
    if int(proc.returncode or 1) != 0:
        return []
    raw = coerce_text(proc.stdout)
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
    except Exception:
        return []
    rows = parsed if isinstance(parsed, list) else [parsed] if isinstance(parsed, dict) else []
    out: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        pid = max(0, int(row.get("ProcessId") or 0))
        if pid <= 0:
            continue
        out.append(
            {
                "pid": pid,
                "parentPid": max(0, int(row.get("ParentProcessId") or 0)),
                "name": coerce_text(row.get("Name")),
                "commandLine": coerce_text(row.get("CommandLine")),
                "startedAt": coerce_text(row.get("CreationDate")),
                "parentName": "",
                "parentCommandLine": "",
            }
        )
    return out


def classify_daemon_instance_origin(
    workspace: pathlib.Path,
    instance: dict[str, Any],
    *,
    service_state: dict[str, Any] | None = None,
) -> str:
    state = service_state if isinstance(service_state, dict) else controller_service_observation(workspace)
    service_managed = workspace_is_service_managed(workspace, state)
    pid = max(0, int((instance or {}).get("pid") or 0))
    command_line = normalize_windows_match_text(instance.get("commandLine"))
    process_name = normalize_windows_match_text(instance.get("name"))
    parent_name = normalize_windows_match_text(instance.get("parentName"))
    parent_command = normalize_windows_match_text(instance.get("parentCommandLine"))
    winsw_exe = normalize_windows_match_text(state.get("winswExePath"))
    canonical_pid = max(0, int((state or {}).get("canonicalDaemonPid") or 0))
    rogue_pids = {
        max(0, int(item or 0))
        for item in (((state or {}).get("rogueDaemonPids")) if isinstance((state or {}).get("rogueDaemonPids"), list) else [])
        if max(0, int(item or 0)) > 0
    }
    if service_managed and canonical_pid > 0 and pid == canonical_pid:
        return "winsw_service_owned"
    if service_managed and (
        parent_name == f"{CONTROLLER_WINSW_SERVICE_NAME.lower()}.exe"
        or (winsw_exe and winsw_exe in parent_command)
        or "--port 0" in command_line
        or "--port=0" in command_line
    ):
        return "winsw_service_owned"
    if service_managed and pid in rogue_pids:
        return "bootstrap_local"
    if process_name.endswith("pythonw.exe") or ("--port" in command_line and "--port 0" not in command_line and "--port=0" not in command_line):
        return "bootstrap_local"
    return "rogue_unexpected" if service_managed else "bootstrap_local"


def choose_canonical_daemon_instance(
    workspace: pathlib.Path,
    *,
    instances: list[dict[str, Any]] | None = None,
    service_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    observed_service_state = service_state if isinstance(service_state, dict) else controller_service_observation(workspace)
    service_managed = workspace_is_service_managed(workspace, observed_service_state)
    items = instances if isinstance(instances, list) else running_daemon_instances(workspace, service_state=observed_service_state)
    if not items:
        return {}
    state = load_state(workspace)
    preferred_pid = int(state.get("pid") or 0)
    if service_managed:
        winsw_items = [item for item in items if coerce_text(item.get("origin")) == "winsw_service_owned"]
        if not winsw_items and len(items) == 1 and bool(items[0].get("ready")):
            promoted = dict(items[0])
            promoted["origin"] = "winsw_service_owned"
            return promoted
        if not winsw_items:
            return {}
        winsw_items.sort(
            key=lambda item: (
                0 if bool(item.get("ready")) else 1,
                0 if int(item.get("pid") or 0) == preferred_pid else 1,
                -int(item.get("pid") or 0),
            )
        )
        return dict(winsw_items[0])
    ready_items = [item for item in items if bool(item.get("ready"))]
    pool = ready_items or items
    pool.sort(
        key=lambda item: (
            0 if int(item.get("pid") or 0) == preferred_pid else 1,
            0 if bool(item.get("ready")) else 1,
            -int(item.get("pid") or 0),
        )
    )
    return dict(pool[0]) if pool else {}


def state_from_daemon_instance(workspace: pathlib.Path, instance: dict[str, Any]) -> dict[str, Any]:
    current = load_state(workspace)
    pid = max(0, int((instance or {}).get("pid") or 0))
    port = max(0, int((instance or {}).get("port") or 0))
    ready = bool((instance or {}).get("ready")) and pid > 0 and port > 0
    origin = coerce_text((instance or {}).get("origin"))
    state = normalize_state(
        {
            **current,
            "available": pid > 0,
            "ready": ready,
            "host": CONTROLLER_DAEMON_HOST,
            "port": port,
            "pid": pid,
            "startedAt": coerce_text((instance or {}).get("startedAt")) or coerce_text(current.get("startedAt")),
            "heartbeatAt": coerce_text(current.get("heartbeatAt")),
            "tokenHash": coerce_text(current.get("tokenHash")) or token_hash(load_token(workspace)),
            "daemonOrigin": origin,
            "summary": "Controller daemon is ready." if ready else "Controller daemon is inactive.",
        }
    )
    return state


def canonical_daemon_observation(workspace: pathlib.Path) -> dict[str, Any]:
    service_state = controller_service_observation(workspace)
    instances = running_daemon_instances(workspace, service_state=service_state)
    canonical_instance = choose_canonical_daemon_instance(workspace, instances=instances, service_state=service_state)
    service_managed = workspace_is_service_managed(workspace, service_state)
    warnings: list[str] = []
    canonical_pid = max(0, int((canonical_instance or {}).get("pid") or 0))
    rogue_instances = [
        dict(item)
        for item in instances
        if service_managed and max(0, int(item.get("pid") or 0)) != canonical_pid and coerce_text(item.get("origin")) != "winsw_service_owned"
    ]
    if service_managed and rogue_instances:
        warnings.append("controller_daemon_rogue_local_processes_present")
    if service_managed and not canonical_instance:
        warnings.append("controller_daemon_service_owned_process_missing")
    if canonical_instance:
        state = state_from_daemon_instance(workspace, canonical_instance)
    elif service_managed:
        current = load_state(workspace)
        state = normalize_state(
            {
                **current,
                "available": bool(current.get("available")),
                "ready": False,
                "pid": 0,
                "port": 0,
                "daemonOrigin": "",
                "summary": "Controller daemon service-managed canonical instance is unavailable.",
            }
        )
    else:
        state = load_state(workspace)
    state["serviceManagedWorkspace"] = service_managed
    state["ownershipWarnings"] = warnings
    return {
        "serviceState": service_state,
        "instances": instances,
        "canonicalInstance": canonical_instance,
        "rogueInstances": rogue_instances,
        "state": normalize_state(state),
    }


def canonical_daemon_state(workspace: pathlib.Path) -> dict[str, Any]:
    observation = canonical_daemon_observation(workspace)
    state = observation.get("state") if isinstance(observation.get("state"), dict) else {}
    return normalize_state(state)


def observation_has_rogue_instances(observation: dict[str, Any] | None) -> bool:
    if not isinstance(observation, dict):
        return False
    rogue_instances = observation.get("rogueInstances") if isinstance(observation.get("rogueInstances"), list) else []
    if any(isinstance(item, dict) and max(0, int(item.get("pid") or 0)) > 0 for item in rogue_instances):
        return True
    service_state = observation.get("serviceState") if isinstance(observation.get("serviceState"), dict) else {}
    rogue_pids = service_state.get("rogueDaemonPids") if isinstance(service_state.get("rogueDaemonPids"), list) else []
    return any(max(0, int(item or 0)) > 0 for item in rogue_pids)


def should_cleanup_rogue_local_daemons(
    workspace: pathlib.Path,
    observation: dict[str, Any] | None = None,
) -> bool:
    snapshot = observation if isinstance(observation, dict) else canonical_daemon_observation(workspace)
    service_state = snapshot.get("serviceState") if isinstance(snapshot.get("serviceState"), dict) else {}
    return workspace_is_service_managed(workspace, service_state) and observation_has_rogue_instances(snapshot)


def lightweight_daemon_observation(
    workspace: pathlib.Path,
    *,
    service_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    observed_service_state = service_state if isinstance(service_state, dict) else controller_service_observation(workspace)
    state = load_state(workspace)
    service_managed = workspace_is_service_managed(workspace, observed_service_state)
    normalized_state = normalize_state(
        {
            **state,
            "serviceManagedWorkspace": service_managed,
            "daemonOrigin": coerce_text(state.get("daemonOrigin")) or ("winsw_service_owned" if service_managed else ""),
        }
    )
    canonical_instance = {
        "pid": max(0, int(normalized_state.get("pid") or 0)),
        "port": max(0, int(normalized_state.get("port") or 0)),
        "origin": coerce_text(normalized_state.get("daemonOrigin")),
        "ready": bool(normalized_state.get("ready")),
        "name": "",
        "commandLine": "",
        "parentPid": 0,
        "parentName": "",
        "parentCommandLine": "",
        "startedAt": coerce_text(normalized_state.get("startedAt")),
    } if max(0, int(normalized_state.get("pid") or 0)) > 0 else {}
    return {
        "serviceState": observed_service_state,
        "instances": [canonical_instance] if canonical_instance else [],
        "canonicalInstance": canonical_instance,
        "rogueInstances": [],
        "state": normalized_state,
    }


def hot_call_daemon_observation(workspace: pathlib.Path) -> dict[str, Any]:
    service_state = lightweight_controller_service_observation(workspace)
    state = load_state(workspace)
    service_managed = workspace_is_service_managed(workspace, service_state)
    state_pid = max(0, int(state.get("pid") or 0))
    state_port = max(0, int(state.get("port") or 0))
    if (
        state_pid > 0
        and state_port > 0
        and bool(state.get("ready"))
        and process_exists(state_pid)
        and not observation_has_rogue_instances({"serviceState": service_state, "rogueInstances": [], "state": state})
    ):
        return lightweight_daemon_observation(workspace, service_state=service_state)
    return canonical_daemon_observation(workspace)


def observation_with_state(observation: dict[str, Any] | None, state: dict[str, Any] | None) -> dict[str, Any]:
    snapshot = dict(observation if isinstance(observation, dict) else {})
    snapshot["state"] = normalize_state(state if isinstance(state, dict) else snapshot.get("state"))
    return snapshot


def invoke_controller_winsw_action(
    workspace: pathlib.Path,
    action: str,
    *,
    timeout_seconds: int = 120,
) -> dict[str, Any]:
    helper = controller_winsw_helper_path(workspace)
    if not helper.exists():
        return {"status": "FAIL", "reason": "controller_winsw_helper_missing"}
    try:
        proc = foundation.run_hidden_subprocess(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(helper),
                "-Action",
                action,
                "-WorkspaceRoot",
                str(workspace),
            ],
            cwd=workspace,
            timeout=max(15, int(timeout_seconds)),
        )
    except Exception as exc:
        return {"status": "FAIL", "reason": normalize_preview(exc, 220)}
    stdout = coerce_text(proc.stdout)
    stderr = coerce_text(proc.stderr)
    parsed: dict[str, Any] = {}
    if stdout:
        try:
            loaded = json.loads(stdout)
            if isinstance(loaded, dict):
                parsed = loaded
        except Exception:
            parsed = {}
    if int(proc.returncode or 1) != 0:
        return {
            "status": "FAIL",
            "reason": normalize_preview(stderr or stdout or f"winsw_helper_{action}_failed", 220),
            "payload": parsed,
        }
    return {"status": "PASS", "payload": parsed, "stdout": stdout}


def kill_controller_daemon_process(workspace: pathlib.Path, pid: int) -> bool:
    target_pid = max(0, int(pid or 0))
    if target_pid <= 0:
        return False
    try:
        proc = foundation.run_hidden_subprocess(
            ["taskkill", "/PID", str(target_pid), "/T", "/F"],
            cwd=workspace,
            timeout=15,
        )
    except Exception:
        return False
    return int(proc.returncode or 1) == 0 or not process_exists(target_pid)


def cleanup_rogue_local_daemons(workspace: pathlib.Path) -> dict[str, Any]:
    observation = canonical_daemon_observation(workspace)
    service_state = observation.get("serviceState") if isinstance(observation.get("serviceState"), dict) else {}
    canonical = observation.get("canonicalInstance") if isinstance(observation.get("canonicalInstance"), dict) else {}
    if not workspace_is_service_managed(workspace, service_state):
        return {"status": "SKIP", "reason": "non_service_managed_workspace"}
    if not observation_has_rogue_instances(observation):
        return {"status": "SKIP", "reason": "no_rogue_instances"}
    if not canonical or not bool(canonical.get("ready")):
        return {"status": "SKIP", "reason": "service_owned_daemon_not_ready"}
    invoke_controller_winsw_action(workspace, "cleanup", timeout_seconds=90)
    refreshed = canonical_daemon_observation(workspace)
    canonical_pid = max(0, int(((refreshed.get("canonicalInstance") or {}) if isinstance(refreshed.get("canonicalInstance"), dict) else {}).get("pid") or 0))
    targets = [
        item
        for item in (refreshed.get("rogueInstances") if isinstance(refreshed.get("rogueInstances"), list) else [])
        if isinstance(item, dict) and max(0, int(item.get("pid") or 0)) > 0 and max(0, int(item.get("pid") or 0)) != canonical_pid
    ]
    killed_pids: list[int] = []
    for item in targets:
        pid = max(0, int(item.get("pid") or 0))
        if pid <= 0:
            continue
        if kill_controller_daemon_process(workspace, pid):
            killed_pids.append(pid)
            append_event(
                workspace,
                {
                    "eventType": "controller_daemon_rogue_process_terminated",
                    "summary": f"Terminated rogue local controller daemon process {pid}.",
                    "pid": pid,
                },
            )
    final_observation = canonical_daemon_observation(workspace)
    remaining = [
        max(0, int(item.get("pid") or 0))
        for item in (final_observation.get("rogueInstances") if isinstance(final_observation.get("rogueInstances"), list) else [])
        if isinstance(item, dict) and max(0, int(item.get("pid") or 0)) > 0
    ]
    return {
        "status": "PASS",
        "killedPids": killed_pids,
        "remainingRoguePids": remaining,
    }


def bootstrap_lock_path(workspace: pathlib.Path) -> pathlib.Path:
    return workspace / CONTROLLER_DAEMON_BOOTSTRAP_LOCK_REL


def load_bootstrap_lock(workspace: pathlib.Path) -> dict[str, Any]:
    return read_json(bootstrap_lock_path(workspace), {})


def acquire_bootstrap_lock(workspace: pathlib.Path) -> tuple[bool, pathlib.Path]:
    path = bootstrap_lock_path(workspace)
    ensure_parent(path)
    payload = {
        "pid": int(os.getpid()),
        "createdAt": now_iso(),
    }
    try:
        fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return False, path
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True, indent=2) + "\n")
    return True, path


def release_bootstrap_lock(workspace: pathlib.Path) -> None:
    path = bootstrap_lock_path(workspace)
    try:
        path.unlink()
    except FileNotFoundError:
        return
    except OSError:
        return


def clear_stale_bootstrap_lock(workspace: pathlib.Path, *, stale_seconds: float = CONTROLLER_DAEMON_BOOTSTRAP_LOCK_STALE_SECONDS) -> bool:
    path = bootstrap_lock_path(workspace)
    if not path.exists():
        return False
    payload = load_bootstrap_lock(workspace)
    pid = max(0, int((payload or {}).get("pid") or 0))
    if pid > 0 and process_exists(pid):
        return False
    try:
        age_seconds = max(0.0, time.time() - path.stat().st_mtime)
    except OSError:
        age_seconds = stale_seconds + 1
    if age_seconds < max(1.0, float(stale_seconds)):
        return False
    try:
        path.unlink()
    except OSError:
        return False
    return True


def process_exists(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        proc = foundation.run_hidden_subprocess(
            ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
            cwd=pathlib.Path.cwd(),
            timeout=5,
        )
    except Exception:
        return False
    stdout = coerce_text(proc.stdout)
    if not stdout:
        return False
    return f'"{pid}"' in stdout or f",{pid}," in stdout


def running_daemon_process_ids(workspace: pathlib.Path) -> list[int]:
    script = workspace / CONTROLLER_DAEMON_SCRIPT_REL
    if not script.exists():
        return []
    pattern = str(script).replace("'", "''")
    command = (
        "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; "
        f"Get-CimInstance Win32_Process | Where-Object {{ ($_.Name -match '^python(w)?\\.exe$') -and ($_.CommandLine -like '*{pattern}*') }} "
        "| Select-Object -ExpandProperty ProcessId | ConvertTo-Json -Compress"
    )
    try:
        proc = foundation.run_hidden_subprocess(
            ["powershell", "-NoProfile", "-Command", command],
            cwd=workspace,
            timeout=8,
        )
    except Exception:
        return []
    if int(proc.returncode or 1) != 0:
        return []
    raw = coerce_text(proc.stdout)
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
    except Exception:
        return []
    if isinstance(parsed, list):
        out: list[int] = []
        for item in parsed:
            try:
                pid = int(item)
            except Exception:
                continue
            if pid > 0 and pid not in out:
                out.append(pid)
        return out
    try:
        pid = int(parsed)
    except Exception:
        return []
    return [pid] if pid > 0 else []


def listening_controller_endpoints() -> list[dict[str, int]]:
    command = (
        "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; "
        f"Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue "
        f"| Where-Object {{ $_.LocalPort -ge {CONTROLLER_DAEMON_PORT_START} -and $_.LocalPort -le {CONTROLLER_DAEMON_PORT_END} }} "
        "| Select-Object OwningProcess,LocalPort | ConvertTo-Json -Compress"
    )
    try:
        proc = foundation.run_hidden_subprocess(
            ["powershell", "-NoProfile", "-Command", command],
            cwd=pathlib.Path.cwd(),
            timeout=8,
        )
    except Exception:
        return []
    if int(proc.returncode or 1) != 0:
        return []
    raw = coerce_text(proc.stdout)
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
    except Exception:
        return []
    rows = parsed if isinstance(parsed, list) else [parsed]
    out: list[dict[str, int]] = []
    seen: set[tuple[int, int]] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        try:
            pid = int(row.get("OwningProcess") or 0)
            port = int(row.get("LocalPort") or 0)
        except Exception:
            continue
        key = (pid, port)
        if pid <= 0 or port <= 0 or key in seen:
            continue
        seen.add(key)
        out.append({"pid": pid, "port": port})
    return out


def running_daemon_instances(
    workspace: pathlib.Path,
    *,
    service_state: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    state = load_state(workspace)
    observed_service_state = service_state if isinstance(service_state, dict) else controller_service_observation(workspace)
    endpoints_by_pid: dict[int, int] = {}
    for endpoint in listening_controller_endpoints():
        pid = int(endpoint.get("pid") or 0)
        port = int(endpoint.get("port") or 0)
        if pid > 0 and port > 0:
            endpoints_by_pid[pid] = port
    rows_by_pid = {int(item.get("pid") or 0): item for item in running_daemon_process_rows(workspace) if int(item.get("pid") or 0) > 0}
    state_pid = int(state.get("pid") or 0)
    if state_pid > 0 and state_pid not in rows_by_pid and process_exists(state_pid):
        rows_by_pid[state_pid] = {"pid": state_pid, "name": "", "commandLine": "", "parentPid": 0, "parentName": "", "parentCommandLine": "", "startedAt": ""}
    for pid in list(endpoints_by_pid.keys()):
        if pid > 0 and pid not in rows_by_pid and process_exists(pid):
            rows_by_pid[pid] = {"pid": pid, "name": "", "commandLine": "", "parentPid": 0, "parentName": "", "parentCommandLine": "", "startedAt": ""}
    out: list[dict[str, Any]] = []
    for pid, row in rows_by_pid.items():
        if pid <= 0 or not process_exists(pid):
            continue
        port = int(endpoints_by_pid.get(pid) or (state.get("port") if pid == state_pid else 0) or 0)
        origin = classify_daemon_instance_origin(workspace, row, service_state=observed_service_state)
        ready = bool(port > 0 and health_ping(workspace, {"host": CONTROLLER_DAEMON_HOST, "port": port}, timeout_seconds=1.0))
        out.append(
            {
                "pid": pid,
                "port": port,
                "source": "observed_process",
                "origin": origin,
                "ready": ready,
                "name": coerce_text(row.get("name")),
                "commandLine": coerce_text(row.get("commandLine")),
                "parentPid": max(0, int(row.get("parentPid") or 0)),
                "parentName": coerce_text(row.get("parentName")),
                "parentCommandLine": coerce_text(row.get("parentCommandLine")),
                "startedAt": coerce_text(row.get("startedAt")),
            }
        )
    out.sort(
        key=lambda item: (
            0 if coerce_text(item.get("origin")) == "winsw_service_owned" else 1 if coerce_text(item.get("origin")) == "bootstrap_local" else 2,
            0 if bool(item.get("ready")) else 1,
            -int(item.get("pid") or 0),
        )
    )
    return out


def port_open(host: str, port: int, timeout_seconds: float = 1.0) -> bool:
    if port <= 0:
        return False
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(max(0.2, float(timeout_seconds)))
        try:
            sock.connect((host, int(port)))
        except Exception:
            return False
    return True


def pick_port(preferred: int = 0) -> int:
    candidates: list[int] = []
    if preferred and CONTROLLER_DAEMON_PORT_START <= int(preferred) <= CONTROLLER_DAEMON_PORT_END:
        candidates.append(int(preferred))
    candidates.extend([port for port in range(CONTROLLER_DAEMON_PORT_START, CONTROLLER_DAEMON_PORT_END + 1) if port not in candidates])
    for port in candidates:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind((CONTROLLER_DAEMON_HOST, port))
            except OSError:
                continue
        return port
    return 0


def daemon_url(state: dict[str, Any]) -> str:
    host = coerce_text(state.get("host")) or CONTROLLER_DAEMON_HOST
    port = max(0, int(state.get("port") or 0))
    return f"http://{host}:{port}"


def health_ping(workspace: pathlib.Path, state: dict[str, Any] | None = None, *, timeout_seconds: float = 2.0) -> bool:
    current = normalize_state(state) if isinstance(state, dict) else load_state(workspace)
    token = load_token(workspace)
    if not token:
        return False
    request = urllib.request.Request(
        daemon_url(current) + "/health",
        headers={"Authorization": f"Bearer {token}"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=max(0.5, float(timeout_seconds))) as response:
            raw = response.read().decode("utf-8", errors="replace")
    except Exception:
        return False
    try:
        payload = json.loads(raw)
    except Exception:
        return False
    return isinstance(payload, dict) and coerce_text(payload.get("status")).upper() == "PASS"


def enrich_controller_result_with_canonical_state(
    workspace: pathlib.Path,
    result: dict[str, Any],
    *,
    observation: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload = dict(result if isinstance(result, dict) else {})
    snapshot = observation if isinstance(observation, dict) else canonical_daemon_observation(workspace)
    state = snapshot.get("state") if isinstance(snapshot.get("state"), dict) else canonical_daemon_state(workspace)
    rogue_instances = snapshot.get("rogueInstances") if isinstance(snapshot.get("rogueInstances"), list) else []
    payload["controllerDaemonState"] = state
    payload["controllerDaemonReady"] = bool((state or {}).get("ready")) or bool(payload.get("controllerDaemonReady"))
    payload["controllerDaemonOwnership"] = {
        "serviceManagedWorkspace": bool((state or {}).get("serviceManagedWorkspace")),
        "canonicalPid": max(0, int((state or {}).get("pid") or 0)),
        "canonicalOrigin": coerce_text((state or {}).get("daemonOrigin")),
        "roguePids": [
            max(0, int(item.get("pid") or 0))
            for item in rogue_instances
            if isinstance(item, dict) and max(0, int(item.get("pid") or 0)) > 0
        ],
    }
    return payload


def call_method(
    workspace: pathlib.Path,
    method: str,
    payload: dict[str, Any] | None = None,
    *,
    timeout_seconds: int = 30,
) -> dict[str, Any]:
    observation = hot_call_daemon_observation(workspace)
    state = observation.get("state") if isinstance(observation.get("state"), dict) else canonical_daemon_state(workspace)
    token = load_token(workspace)
    if not bool(state.get("ready")) or not process_exists(int(state.get("pid") or 0)) or not port_open(coerce_text(state.get("host")) or CONTROLLER_DAEMON_HOST, int(state.get("port") or 0), timeout_seconds=0.5):
        return enrich_controller_result_with_canonical_state(
            workspace,
            {"status": "FAIL", "reason": "controller_daemon_unavailable", "controllerDaemonState": state},
            observation=observation,
        )
    request = urllib.request.Request(
        daemon_url(state) + "/rpc",
        data=json.dumps({"method": method, "payload": payload if isinstance(payload, dict) else {}}).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        },
        method="POST",
    )
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=max(2, int(timeout_seconds))) as response:
            raw = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = {"status": "FAIL", "reason": normalize_preview(raw or err.reason, 220)}
        parsed["controllerRpcLatencyMs"] = int((time.perf_counter() - started) * 1000)
        return enrich_controller_result_with_canonical_state(workspace, parsed, observation=observation)
    except Exception as err:
        return enrich_controller_result_with_canonical_state(
            workspace,
            {
                "status": "FAIL",
                "reason": normalize_preview(f"controller_daemon_request_failed:{err}", 220),
                "controllerRpcLatencyMs": int((time.perf_counter() - started) * 1000),
                "controllerDaemonState": state,
            },
            observation=observation,
        )
    try:
        parsed = json.loads(raw)
    except Exception:
        parsed = {"status": "FAIL", "reason": "controller_daemon_invalid_output"}
    if isinstance(parsed, dict):
        parsed["controllerRpcLatencyMs"] = int((time.perf_counter() - started) * 1000)
        response_state = parsed.get("controllerDaemonState") if isinstance(parsed.get("controllerDaemonState"), dict) else None
        observation = observation_with_state(observation, response_state)
        if should_cleanup_rogue_local_daemons(
            workspace,
            observation,
        ):
            cleanup_rogue_local_daemons(workspace)
            observation = canonical_daemon_observation(workspace)
        return enrich_controller_result_with_canonical_state(workspace, parsed, observation=observation)
    return enrich_controller_result_with_canonical_state(
        workspace,
        {
            "status": "FAIL",
            "reason": "controller_daemon_invalid_output",
            "controllerRpcLatencyMs": int((time.perf_counter() - started) * 1000),
            "controllerDaemonState": state,
        },
        observation=observation,
    )


def start_daemon_process(workspace: pathlib.Path) -> dict[str, Any]:
    script = workspace / CONTROLLER_DAEMON_SCRIPT_REL
    if not script.exists():
        return {"status": "FAIL", "reason": f"missing {CONTROLLER_DAEMON_SCRIPT_REL.as_posix()}"}
    service_state = controller_service_observation(workspace)
    if workspace_is_service_managed(workspace, service_state):
        return {"status": "FAIL", "reason": "controller_daemon_service_managed_requires_winsw"}
    state = load_state(workspace)
    state_pid = int(state.get("pid") or 0)
    if state_pid > 0 and process_exists(state_pid):
        return {
            "status": "PASS",
            "reason": "controller_daemon_already_running",
            "pid": state_pid,
            "port": int(state.get("port") or 0),
            "tokenHash": token_hash(load_token(workspace)),
        }
    existing_instances = running_daemon_instances(workspace, service_state=service_state)
    if existing_instances:
        first = existing_instances[0]
        return {
            "status": "PASS",
            "reason": "controller_daemon_already_running",
            "pid": int(first.get("pid") or 0),
            "port": int(first.get("port") or 0),
            "tokenHash": token_hash(load_token(workspace)),
        }
    python_bin = shutil.which("pythonw.exe") or shutil.which("python.exe") or shutil.which("python")
    if not python_bin:
        return {"status": "FAIL", "reason": "python executable not found on PATH"}
    state = load_state(workspace)
    port = pick_port(int(state.get("port") or 0))
    if port <= 0:
        return {"status": "FAIL", "reason": "controller_daemon_no_free_port"}
    token = load_token(workspace) or secrets.token_hex(24)
    write_token(workspace, token)
    try:
        env = dict(os.environ)
        env[probe_cache.ENV_USE_PROBE_CACHE] = "1"
        env[probe_cache.ENV_PROBE_CACHE_PATH] = str(probe_cache.cache_path(workspace))
        proc = foundation.popen_hidden(
            [python_bin, str(script), "--workspace", str(workspace), "--host", CONTROLLER_DAEMON_HOST, "--port", str(port)],
            cwd=str(workspace),
            env=env,
        )
    except Exception as exc:
        return {"status": "FAIL", "reason": normalize_preview(exc, 220)}
    append_event(
        workspace,
        {
            "eventType": "controller_daemon_start_requested",
            "summary": "Controller daemon start requested.",
            "port": port,
            "pid": int(proc.pid or 0),
        },
    )
    return {"status": "PASS", "pid": int(proc.pid or 0), "port": port, "tokenHash": token_hash(token)}


def daemon_ready_state(workspace: pathlib.Path) -> dict[str, Any] | None:
    state = load_state(workspace)
    if (
        bool(state.get("ready"))
        and process_exists(int(state.get("pid") or 0))
        and port_open(coerce_text(state.get("host")) or CONTROLLER_DAEMON_HOST, int(state.get("port") or 0), timeout_seconds=0.5)
        and health_ping(workspace, state, timeout_seconds=1.5)
    ):
        return state
    if int(state.get("pid") or 0) <= 0 and int(state.get("port") or 0) <= 0:
        return None
    observation = hot_call_daemon_observation(workspace)
    state = observation.get("state") if isinstance(observation.get("state"), dict) else canonical_daemon_state(workspace)
    if (
        bool(state.get("ready"))
        and process_exists(int(state.get("pid") or 0))
        and port_open(coerce_text(state.get("host")) or CONTROLLER_DAEMON_HOST, int(state.get("port") or 0), timeout_seconds=0.5)
        and health_ping(workspace, state, timeout_seconds=1.5)
    ):
        return state
    return None


def bootstrap_and_wait_ready(workspace: pathlib.Path, *, timeout_seconds: float = CONTROLLER_DAEMON_BOOTSTRAP_WAIT_SECONDS) -> dict[str, Any]:
    deadline = time.time() + max(3.0, float(timeout_seconds))
    ready_state = daemon_ready_state(workspace)
    if ready_state is not None:
        ready_observation = lightweight_daemon_observation(workspace)
        if should_cleanup_rogue_local_daemons(workspace, ready_observation):
            cleanup_rogue_local_daemons(workspace)
        return {"status": "PASS", "state": ready_state}
    acquired, _lock_path = acquire_bootstrap_lock(workspace)
    start_result: dict[str, Any] | None = None
    if acquired:
        try:
            ready_state = daemon_ready_state(workspace)
            if ready_state is not None:
                if bool(ready_state.get("serviceManagedWorkspace")):
                    cleanup_rogue_local_daemons(workspace)
                return {"status": "PASS", "state": ready_state}
            service_state = controller_service_observation(workspace)
            if workspace_is_service_managed(workspace, service_state):
                if not bool(service_state.get("serviceStarted")):
                    start_result = invoke_controller_winsw_action(workspace, "start", timeout_seconds=max(30, int(deadline - time.time())))
                else:
                    start_result = invoke_controller_winsw_action(workspace, "restart", timeout_seconds=max(30, int(deadline - time.time())))
            else:
                start_result = start_daemon_process(workspace)
            if coerce_text(start_result.get("status")).upper() != "PASS":
                reason = coerce_text(start_result.get("reason")) or (
                    "controller_daemon_service_managed_unavailable"
                    if workspace_is_service_managed(workspace, service_state if 'service_state' in locals() else None)
                    else "controller_daemon_start_failed"
                )
                return {"status": "FAIL", "reason": reason}
            while time.time() < deadline:
                ready_state = daemon_ready_state(workspace)
                if ready_state is not None:
                    ready_observation = lightweight_daemon_observation(workspace)
                    if should_cleanup_rogue_local_daemons(workspace, ready_observation):
                        cleanup_rogue_local_daemons(workspace)
                    return {"status": "PASS", "state": ready_state}
                time.sleep(0.5)
        finally:
            release_bootstrap_lock(workspace)
    takeover_attempted = False
    while time.time() < deadline:
        ready_state = daemon_ready_state(workspace)
        if ready_state is not None:
            return {"status": "PASS", "state": ready_state}
        if not takeover_attempted and clear_stale_bootstrap_lock(workspace):
            takeover_attempted = True
            acquired, _lock_path = acquire_bootstrap_lock(workspace)
            if acquired:
                try:
                    service_state = controller_service_observation(workspace)
                    if workspace_is_service_managed(workspace, service_state):
                        if not bool(service_state.get("serviceStarted")):
                            start_result = invoke_controller_winsw_action(workspace, "start", timeout_seconds=max(30, int(deadline - time.time())))
                        else:
                            start_result = invoke_controller_winsw_action(workspace, "restart", timeout_seconds=max(30, int(deadline - time.time())))
                    else:
                        start_result = start_daemon_process(workspace)
                    if coerce_text(start_result.get("status")).upper() != "PASS":
                        reason = coerce_text(start_result.get("reason")) or (
                            "controller_daemon_service_managed_unavailable"
                            if workspace_is_service_managed(workspace, service_state if 'service_state' in locals() else None)
                            else "controller_daemon_start_failed"
                        )
                        return {"status": "FAIL", "reason": reason}
                finally:
                    release_bootstrap_lock(workspace)
        time.sleep(0.5)
    return {"status": "FAIL", "reason": "controller_daemon_bootstrap_timeout", "state": canonical_daemon_state(workspace)}


def call_method_with_bootstrap(
    workspace: pathlib.Path,
    method: str,
    payload: dict[str, Any] | None = None,
    *,
    timeout_seconds: int = 30,
) -> dict[str, Any]:
    first = call_method(workspace, method, payload, timeout_seconds=timeout_seconds)
    if should_use_local_hot_fallback(method, first):
        fallback = local_hot_fallback(workspace=workspace, method=method, payload=payload)
        if isinstance(fallback, dict) and fallback:
            fallback["controllerRpcFallbackUsed"] = True
            fallback["controllerDaemonState"] = first.get("controllerDaemonState") if isinstance(first.get("controllerDaemonState"), dict) else canonical_daemon_state(workspace)
            return enrich_controller_result_with_canonical_state(workspace, fallback)
    if coerce_text(first.get("reason")) != "controller_daemon_unavailable":
        return first
    boot = bootstrap_and_wait_ready(workspace)
    if coerce_text(boot.get("status")).upper() != "PASS":
        return enrich_controller_result_with_canonical_state(
            workspace,
            {
                "status": "FAIL",
                "reason": coerce_text(boot.get("reason")) or "controller_daemon_bootstrap_failed",
                "controllerDaemonState": boot.get("state") if isinstance(boot.get("state"), dict) else canonical_daemon_state(workspace),
            },
        )
    time.sleep(CONTROLLER_DAEMON_RETRY_WAIT_SECONDS)
    second = call_method(workspace, method, payload, timeout_seconds=timeout_seconds)
    if should_use_local_hot_fallback(method, second):
        fallback = local_hot_fallback(workspace=workspace, method=method, payload=payload)
        if isinstance(fallback, dict) and fallback:
            fallback["controllerRpcFallbackUsed"] = True
            fallback["controllerDaemonState"] = second.get("controllerDaemonState") if isinstance(second.get("controllerDaemonState"), dict) else canonical_daemon_state(workspace)
            return enrich_controller_result_with_canonical_state(workspace, fallback)
    if coerce_text(second.get("reason")) == "controller_daemon_unavailable":
        second["reason"] = "controller_daemon_unavailable_after_bootstrap"
    return enrich_controller_result_with_canonical_state(workspace, second)


def command_uses_payload(command: str) -> bool:
    return command in {
        "turn-start",
        "turn-state",
        "debug-context",
        "recall-family-review",
        "status",
        "status-deep",
        "recover",
        "recover-deep",
        "temporal-awareness-review",
        "spacetime-journal-review",
        "spacetime-journal-import",
        "headvoice-query-review",
        "headvoice-query-import",
        "headvoice-query-reconcile",
        "temporal-law-reconcile",
        "outbound-action-reconcile",
        "deliver-operator-messages",
        "consume-wake-queue",
        "healing-cycle",
        "sensor-watch",
        "11d-reconcile",
        "probe-refresh",
    }


def parse_workspace_and_command(argv: list[str]) -> tuple[pathlib.Path, str]:
    workspace = pathlib.Path(__file__).resolve().parents[2]
    command = ""
    idx = 0
    while idx < len(argv):
        token = argv[idx]
        if token == "--workspace" and idx + 1 < len(argv):
            workspace = pathlib.Path(argv[idx + 1]).resolve()
            idx += 2
            continue
        if token.startswith("-"):
            idx += 1
            continue
        command = token
        break
    return workspace.resolve(), command
