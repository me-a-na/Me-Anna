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
CONTROLLER_DAEMON_SCRIPT_REL = pathlib.Path("brain") / "tools" / "me_anna_ctl_daemon.py"
CONTROLLER_DAEMON_GUARDIAN_REL = pathlib.Path("brain") / "tools" / "me_anna_ctl_daemon_guardian.ps1"

CONTROLLER_DAEMON_HOST = "127.0.0.1"
CONTROLLER_DAEMON_PORT_START = 18791
CONTROLLER_DAEMON_PORT_END = 18810
CONTROLLER_DAEMON_BOOTSTRAP_WAIT_SECONDS = 20.0
CONTROLLER_DAEMON_RETRY_WAIT_SECONDS = 0.8
CONTROLLER_DAEMON_BOOTSTRAP_LOCK_STALE_SECONDS = 90.0
CONTROLLER_DAEMON_TASK_NAME = "OpenClaw Controller Daemon (fastlane)"

HOT_COMMAND_METHODS: dict[str, str] = {
    "turn-start": "turn.start",
    "turn-state": "turn.state.get",
    "debug-context": "debug.context.get",
    "status": "status.get",
    "recover": "recover.get",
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
HOT_COMMAND_TIMEOUT_SECONDS_STATUS = 120


def now_iso() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def hot_command_timeout_seconds(command: str) -> int:
    normalized = coerce_text(command)
    if normalized == "turn-start":
        return HOT_COMMAND_TIMEOUT_SECONDS_TURN_START
    if normalized in {"status", "recover"}:
        return HOT_COMMAND_TIMEOUT_SECONDS_STATUS
    return HOT_COMMAND_TIMEOUT_SECONDS_DEFAULT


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


def call_method(
    workspace: pathlib.Path,
    method: str,
    payload: dict[str, Any] | None = None,
    *,
    timeout_seconds: int = 30,
) -> dict[str, Any]:
    state = load_state(workspace)
    token = load_token(workspace)
    if not bool(state.get("ready")) or not process_exists(int(state.get("pid") or 0)) or not port_open(coerce_text(state.get("host")) or CONTROLLER_DAEMON_HOST, int(state.get("port") or 0), timeout_seconds=0.5):
        return {"status": "FAIL", "reason": "controller_daemon_unavailable", "controllerDaemonState": state}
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
        parsed["controllerDaemonState"] = state
        return parsed
    except Exception as err:
        return {
            "status": "FAIL",
            "reason": normalize_preview(f"controller_daemon_request_failed:{err}", 220),
            "controllerRpcLatencyMs": int((time.perf_counter() - started) * 1000),
            "controllerDaemonState": state,
        }
    try:
        parsed = json.loads(raw)
    except Exception:
        parsed = {"status": "FAIL", "reason": "controller_daemon_invalid_output"}
    if isinstance(parsed, dict):
        parsed["controllerRpcLatencyMs"] = int((time.perf_counter() - started) * 1000)
        parsed["controllerDaemonState"] = parsed.get("controllerDaemonState") if isinstance(parsed.get("controllerDaemonState"), dict) else state
        return parsed
    return {
        "status": "FAIL",
        "reason": "controller_daemon_invalid_output",
        "controllerRpcLatencyMs": int((time.perf_counter() - started) * 1000),
        "controllerDaemonState": state,
    }


def start_daemon_process(workspace: pathlib.Path) -> dict[str, Any]:
    script = workspace / CONTROLLER_DAEMON_SCRIPT_REL
    if not script.exists():
        return {"status": "FAIL", "reason": f"missing {CONTROLLER_DAEMON_SCRIPT_REL.as_posix()}"}
    existing_pids = running_daemon_process_ids(workspace)
    if existing_pids:
        state = load_state(workspace)
        return {
            "status": "PASS",
            "reason": "controller_daemon_already_running",
            "pid": int(existing_pids[0]),
            "port": int(state.get("port") or 0),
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
    return None


def bootstrap_and_wait_ready(workspace: pathlib.Path, *, timeout_seconds: float = CONTROLLER_DAEMON_BOOTSTRAP_WAIT_SECONDS) -> dict[str, Any]:
    deadline = time.time() + max(3.0, float(timeout_seconds))
    ready_state = daemon_ready_state(workspace)
    if ready_state is not None:
        return {"status": "PASS", "state": ready_state}
    acquired, _lock_path = acquire_bootstrap_lock(workspace)
    start_result: dict[str, Any] | None = None
    if acquired:
        try:
            ready_state = daemon_ready_state(workspace)
            if ready_state is not None:
                return {"status": "PASS", "state": ready_state}
            start_result = start_daemon_process(workspace)
            if coerce_text(start_result.get("status")).upper() != "PASS":
                return {"status": "FAIL", "reason": coerce_text(start_result.get("reason")) or "controller_daemon_start_failed"}
            while time.time() < deadline:
                ready_state = daemon_ready_state(workspace)
                if ready_state is not None:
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
                    start_result = start_daemon_process(workspace)
                    if coerce_text(start_result.get("status")).upper() != "PASS":
                        return {"status": "FAIL", "reason": coerce_text(start_result.get("reason")) or "controller_daemon_start_failed"}
                finally:
                    release_bootstrap_lock(workspace)
        time.sleep(0.5)
    return {"status": "FAIL", "reason": "controller_daemon_bootstrap_timeout", "state": load_state(workspace)}


def call_method_with_bootstrap(
    workspace: pathlib.Path,
    method: str,
    payload: dict[str, Any] | None = None,
    *,
    timeout_seconds: int = 30,
) -> dict[str, Any]:
    first = call_method(workspace, method, payload, timeout_seconds=timeout_seconds)
    if coerce_text(first.get("reason")) != "controller_daemon_unavailable":
        return first
    boot = bootstrap_and_wait_ready(workspace)
    if coerce_text(boot.get("status")).upper() != "PASS":
        return {
            "status": "FAIL",
            "reason": coerce_text(boot.get("reason")) or "controller_daemon_bootstrap_failed",
            "controllerDaemonState": boot.get("state") if isinstance(boot.get("state"), dict) else load_state(workspace),
        }
    time.sleep(CONTROLLER_DAEMON_RETRY_WAIT_SECONDS)
    second = call_method(workspace, method, payload, timeout_seconds=timeout_seconds)
    if coerce_text(second.get("reason")) == "controller_daemon_unavailable":
        second["reason"] = "controller_daemon_unavailable_after_bootstrap"
    return second


def command_uses_payload(command: str) -> bool:
    return command in {
        "turn-start",
        "turn-state",
        "debug-context",
        "recover",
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
    workspace = pathlib.Path(".")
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
