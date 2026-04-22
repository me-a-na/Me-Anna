#!/usr/bin/env python3
"""Daemon-owned Windows probe cache for hot controller paths."""

from __future__ import annotations

import csv
import json
import os
import pathlib
import socket
import threading
import time
import textwrap
from datetime import datetime, timezone
from typing import Any

import ctl_foundation_io as foundation


CONTROLLER_PROBE_CACHE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "controller-probe-cache.json"
ENV_USE_PROBE_CACHE = "ME_ANNA_CTL_USE_PROBE_CACHE"
ENV_PROBE_CACHE_PATH = "ME_ANNA_CTL_PROBE_CACHE_PATH"

PROCESS_REFRESH_SECONDS = 60
LOOPBACK_REFRESH_SECONDS = 15
TASK_REFRESH_SECONDS = 60
WRITE_RETRY_ATTEMPTS = 5
WRITE_RETRY_DELAY_SECONDS = 0.1
_WRITE_LOCK = threading.Lock()


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return foundation.coerce_text(value)


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    return foundation.normalize_preview(value, max_chars)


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
    base_name = path.name
    pid = os.getpid()
    tid = threading.get_ident()
    last_exc: Exception | None = None
    with _WRITE_LOCK:
        for attempt in range(WRITE_RETRY_ATTEMPTS):
            tmp = path.with_name(f"{base_name}.{pid}.{tid}.{attempt}.tmp")
            try:
                tmp.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
                os.replace(tmp, path)
                return
            except PermissionError as exc:
                last_exc = exc
            except OSError as exc:
                last_exc = exc
            finally:
                try:
                    if tmp.exists():
                        tmp.unlink()
                except Exception:
                    pass
            time.sleep(WRITE_RETRY_DELAY_SECONDS * (attempt + 1))
    if last_exc is not None:
        raise last_exc


def cache_path(workspace: pathlib.Path) -> pathlib.Path:
    return workspace / CONTROLLER_PROBE_CACHE_REL


def default_cache() -> dict[str, Any]:
    return {
        "kind": "me_anna_controller_probe_cache_v1",
        "available": False,
        "ready": False,
        "updatedAt": "",
        "summary": "Controller probe cache is inactive.",
        "statePath": str(CONTROLLER_PROBE_CACHE_REL).replace("\\", "/"),
        "processProbeRefreshedAt": "",
        "loopbackProbeRefreshedAt": "",
        "taskProbeRefreshedAt": "",
        "processes": {
            "pidSet": [],
            "gatewayPortGuardianProcesses": [],
            "bodyLoopWorkerProcesses": [],
            "backvoiceDrainProcesses": [],
        },
        "tasks": {"detailsByName": {}},
        "loopback": {"statesByTarget": {}},
    }


def normalize_windows_match_text(value: Any) -> str:
    return coerce_text(value).lower().replace("/", "\\")


def normalize_process_rows(value: Any, *, pid_key: str = "pid") -> list[dict[str, Any]]:
    rows = value if isinstance(value, list) else []
    out: list[dict[str, Any]] = []
    seen: set[int] = set()
    for item in rows:
        if not isinstance(item, dict):
            continue
        pid = max(0, int(item.get(pid_key) or item.get("processId") or item.get("ProcessId") or 0))
        if pid <= 0 or pid in seen:
            continue
        seen.add(pid)
        out.append(
            {
                "pid": pid,
                "processId": pid,
                "name": coerce_text(item.get("name") or item.get("Name")) or "",
                "commandLine": coerce_text(item.get("commandLine") or item.get("CommandLine")),
                "startedAt": coerce_text(item.get("startedAt") or item.get("CreationDate")),
            }
        )
    return out


def normalize_task_detail(value: Any) -> dict[str, Any]:
    item = value if isinstance(value, dict) else {}
    out = {
        "taskName": coerce_text(item.get("taskName")),
        "taskPath": coerce_text(item.get("taskPath")),
        "state": coerce_text(item.get("state")),
        "enabled": bool(item.get("enabled")),
        "lastRunTime": coerce_text(item.get("lastRunTime")),
        "nextRunTime": coerce_text(item.get("nextRunTime")),
        "execute": coerce_text(item.get("execute")),
        "arguments": coerce_text(item.get("arguments")),
        "workingDirectory": coerce_text(item.get("workingDirectory")),
    }
    if not any(
        [
            out["taskName"],
            out["taskPath"],
            out["state"],
            out["lastRunTime"],
            out["nextRunTime"],
            out["execute"],
            out["arguments"],
            out["workingDirectory"],
            out["enabled"],
        ]
    ):
        return {}
    return out


def normalize_cache(payload: dict[str, Any] | None) -> dict[str, Any]:
    item = payload if isinstance(payload, dict) else {}
    base = default_cache()
    out = {**base, **item}
    processes = item.get("processes") if isinstance(item.get("processes"), dict) else {}
    tasks = item.get("tasks") if isinstance(item.get("tasks"), dict) else {}
    loopback = item.get("loopback") if isinstance(item.get("loopback"), dict) else {}
    out["available"] = bool(out.get("available"))
    out["ready"] = bool(out.get("ready"))
    out["updatedAt"] = coerce_text(out.get("updatedAt"))
    out["summary"] = normalize_preview(out.get("summary"), 220) or base["summary"]
    out["statePath"] = str(CONTROLLER_PROBE_CACHE_REL).replace("\\", "/")
    out["processProbeRefreshedAt"] = coerce_text(out.get("processProbeRefreshedAt"))
    out["loopbackProbeRefreshedAt"] = coerce_text(out.get("loopbackProbeRefreshedAt"))
    out["taskProbeRefreshedAt"] = coerce_text(out.get("taskProbeRefreshedAt"))
    out["processes"] = {
        "pidSet": sorted({max(0, int(pid or 0)) for pid in list((processes.get("pidSet") if isinstance(processes.get("pidSet"), list) else [])) if int(pid or 0) > 0}),
        "gatewayPortGuardianProcesses": normalize_process_rows(processes.get("gatewayPortGuardianProcesses")),
        "bodyLoopWorkerProcesses": normalize_process_rows(processes.get("bodyLoopWorkerProcesses")),
        "backvoiceDrainProcesses": normalize_process_rows(processes.get("backvoiceDrainProcesses")),
    }
    details_by_name = tasks.get("detailsByName") if isinstance(tasks.get("detailsByName"), dict) else {}
    normalized_details: dict[str, Any] = {}
    for name, detail in details_by_name.items():
        task_name = coerce_text(name)
        normalized_detail = normalize_task_detail(detail)
        if task_name and normalized_detail:
            normalized_details[task_name] = normalized_detail
    out["tasks"] = {"detailsByName": normalized_details}
    states_by_target = loopback.get("statesByTarget") if isinstance(loopback.get("statesByTarget"), dict) else {}
    out["loopback"] = {
        "statesByTarget": {
            coerce_text(target): {
                "host": coerce_text((state if isinstance(state, dict) else {}).get("host")),
                "port": max(0, int((state if isinstance(state, dict) else {}).get("port") or 0)),
                "reachable": bool((state if isinstance(state, dict) else {}).get("reachable")),
                "checkedAt": coerce_text((state if isinstance(state, dict) else {}).get("checkedAt")),
            }
            for target, state in states_by_target.items()
            if coerce_text(target)
        }
    }
    return out


def load_cache(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_cache(read_json(cache_path(workspace), {}))


def write_cache(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_cache(payload)
    write_json(cache_path(workspace), normalized)
    return normalized


def cache_enabled() -> bool:
    return coerce_text(os.environ.get(ENV_USE_PROBE_CACHE)) == "1"


def load_env_cache() -> dict[str, Any]:
    cache_file = pathlib.Path(coerce_text(os.environ.get(ENV_PROBE_CACHE_PATH)))
    if not cache_file:
        return default_cache()
    return normalize_cache(read_json(cache_file, {}))


def cache_summary(cache: dict[str, Any]) -> str:
    process_at = coerce_text(cache.get("processProbeRefreshedAt")) or "stale"
    loopback_at = coerce_text(cache.get("loopbackProbeRefreshedAt")) or "stale"
    task_at = coerce_text(cache.get("taskProbeRefreshedAt")) or "stale"
    return normalize_preview(
        f"Controller probe cache ready={bool(cache.get('ready'))}; process={process_at}; loopback={loopback_at}; tasks={task_at}.",
        220,
    )


def freshness(cache: dict[str, Any]) -> dict[str, str]:
    return {
        "processProbeRefreshedAt": coerce_text(cache.get("processProbeRefreshedAt")),
        "loopbackProbeRefreshedAt": coerce_text(cache.get("loopbackProbeRefreshedAt")),
        "taskProbeRefreshedAt": coerce_text(cache.get("taskProbeRefreshedAt")),
        "updatedAt": coerce_text(cache.get("updatedAt")),
    }


def powershell_single_quoted(value: Any) -> str:
    return coerce_text(value).replace("'", "''")


def parse_json_text(raw: str) -> Any:
    text = coerce_text(raw)
    if not text:
        return None
    candidates = [text] + [line.strip() for line in text.splitlines() if line.strip()]
    for candidate in reversed(candidates):
        if not candidate.startswith("{") and not candidate.startswith("["):
            continue
        try:
            return json.loads(candidate)
        except Exception:
            continue
    return None


def query_scheduled_task_details_live(workspace: pathlib.Path, task_name: str) -> dict[str, Any]:
    task = coerce_text(task_name)
    if not task:
        return {}
    task_literal = powershell_single_quoted(task)
    script = textwrap.dedent(
        f"""
        $taskName = '{task_literal}'
        $task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
        if ($null -eq $task) {{ return }}
        $taskInfo = Get-ScheduledTaskInfo -TaskName $taskName -ErrorAction SilentlyContinue
        $action = $task.Actions | Select-Object -First 1
        [pscustomobject]@{{
          taskName = $task.TaskName
          taskPath = $task.TaskPath
          state = if ($taskInfo) {{ [string]$taskInfo.State }} else {{ [string]$task.State }}
          enabled = [bool]$task.Settings.Enabled
          lastRunTime = if ($taskInfo) {{ [string]$taskInfo.LastRunTime.ToString('o') }} else {{ '' }}
          nextRunTime = if ($taskInfo) {{ [string]$taskInfo.NextRunTime.ToString('o') }} else {{ '' }}
          execute = if ($action) {{ [string]$action.Execute }} else {{ '' }}
          arguments = if ($action) {{ [string]$action.Arguments }} else {{ '' }}
          workingDirectory = if ($action) {{ [string]$action.WorkingDirectory }} else {{ '' }}
        }} | ConvertTo-Json -Depth 6 -Compress
        """
    ).strip()
    try:
        proc = foundation.run_hidden_subprocess(["powershell", "-NoProfile", "-Command", script], cwd=workspace, timeout=8)
    except Exception:
        return {}
    if proc.returncode != 0:
        return {}
    parsed = parse_json_text(proc.stdout)
    return normalize_task_detail(parsed) if isinstance(parsed, dict) else {}


def query_scheduled_task_details_batch_live(workspace: pathlib.Path, task_names: list[str]) -> dict[str, dict[str, Any]]:
    tasks = [coerce_text(item) for item in task_names if coerce_text(item)]
    if not tasks:
        return {}
    task_array = ", ".join(f"'{powershell_single_quoted(task)}'" for task in tasks)
    script = textwrap.dedent(
        f"""
        $taskNames = @({task_array})
        $items = foreach ($taskName in $taskNames) {{
          $task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
          if ($null -eq $task) {{ continue }}
          $taskInfo = Get-ScheduledTaskInfo -TaskName $taskName -ErrorAction SilentlyContinue
          $action = $task.Actions | Select-Object -First 1
          [pscustomobject]@{{
            taskName = $task.TaskName
            taskPath = $task.TaskPath
            state = if ($taskInfo) {{ [string]$taskInfo.State }} else {{ [string]$task.State }}
            enabled = [bool]$task.Settings.Enabled
            lastRunTime = if ($taskInfo) {{ [string]$taskInfo.LastRunTime.ToString('o') }} else {{ '' }}
            nextRunTime = if ($taskInfo) {{ [string]$taskInfo.NextRunTime.ToString('o') }} else {{ '' }}
            execute = if ($action) {{ [string]$action.Execute }} else {{ '' }}
            arguments = if ($action) {{ [string]$action.Arguments }} else {{ '' }}
            workingDirectory = if ($action) {{ [string]$action.WorkingDirectory }} else {{ '' }}
          }}
        }}
        if ($items) {{ $items | ConvertTo-Json -Depth 6 -Compress }}
        """
    ).strip()
    try:
        proc = foundation.run_hidden_subprocess(["powershell", "-NoProfile", "-Command", script], cwd=workspace, timeout=12)
    except Exception:
        return {}
    if proc.returncode != 0:
        return {}
    parsed = parse_json_text(proc.stdout)
    rows = [parsed] if isinstance(parsed, dict) else ([item for item in parsed if isinstance(item, dict)] if isinstance(parsed, list) else [])
    out: dict[str, dict[str, Any]] = {}
    for row in rows:
        detail = normalize_task_detail(row)
        task_name = coerce_text(detail.get("taskName"))
        if task_name and detail:
            out[task_name] = detail
    return out


def collect_pid_set_live(workspace: pathlib.Path) -> list[int]:
    try:
        proc = foundation.run_hidden_subprocess(
            ["tasklist", "/FO", "CSV", "/NH"],
            cwd=workspace,
            timeout=8,
        )
    except Exception:
        return []
    if proc.returncode != 0:
        return []
    pids: list[int] = []
    seen: set[int] = set()
    for raw_line in coerce_text(proc.stdout).splitlines():
        line = raw_line.strip()
        if not line or line.upper().startswith("INFO:"):
            continue
        try:
            row = next(csv.reader([line]))
        except Exception:
            continue
        if len(row) < 2:
            continue
        try:
            pid = int(coerce_text(row[1]))
        except Exception:
            continue
        if pid > 0 and pid not in seen:
            seen.add(pid)
            pids.append(pid)
    pids.sort()
    return pids


def _query_process_rows_live(workspace: pathlib.Path, script: str) -> list[dict[str, Any]]:
    try:
        proc = foundation.run_hidden_subprocess(["powershell", "-NoProfile", "-Command", script], cwd=workspace, timeout=12)
    except Exception:
        return []
    if proc.returncode != 0:
        return []
    parsed = parse_json_text(proc.stdout)
    if isinstance(parsed, dict):
        return [parsed]
    if isinstance(parsed, list):
        return [item for item in parsed if isinstance(item, dict)]
    return []


def all_process_rows_live(workspace: pathlib.Path) -> list[dict[str, Any]]:
    script = textwrap.dedent(
        """
        Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
          Select-Object ProcessId, Name, CommandLine, CreationDate |
          ConvertTo-Json -Depth 4 -Compress
        """
    ).strip()
    return normalize_process_rows(_query_process_rows_live(workspace, script))


def _filter_gateway_port_guardian_rows(rows: list[dict[str, Any]], workspace: pathlib.Path) -> list[dict[str, Any]]:
    normalized_workspace = normalize_windows_match_text(workspace)
    normalized_script = normalize_windows_match_text(workspace / "brain" / "tools" / "gateway-port-guardian.ps1")
    out: list[dict[str, Any]] = []
    for item in rows:
        name = normalize_windows_match_text(item.get("name"))
        cmd = normalize_windows_match_text(item.get("commandLine"))
        if not name.startswith("powershell") and not name.startswith("pwsh"):
            continue
        if "gateway-port-guardian.ps1" not in cmd:
            continue
        if "-profile" not in cmd or "fastlane" not in cmd:
            continue
        if "-port" not in cmd or "18790" not in cmd:
            continue
        if normalized_script and normalized_script not in cmd and normalized_workspace and normalized_workspace not in cmd:
            continue
        if any(marker in cmd for marker in ["get-ciminstance win32_process", "-installstartup", "-status", "-once"]):
            continue
        out.append(item)
    return out


def _filter_body_loop_worker_rows(rows: list[dict[str, Any]], workspace: pathlib.Path) -> list[dict[str, Any]]:
    normalized_workspace = normalize_windows_match_text(workspace)
    normalized_worker_script = normalize_windows_match_text(workspace / "brain" / "tools" / "body_v1_tick_once.py")
    out: list[dict[str, Any]] = []
    for item in rows:
        name = normalize_windows_match_text(item.get("name"))
        cmd = normalize_windows_match_text(item.get("commandLine"))
        if not name.startswith("python"):
            continue
        if "body_v1_tick_once.py" not in cmd or "--loop" not in cmd:
            continue
        if normalized_worker_script and normalized_worker_script not in cmd and normalized_workspace and normalized_workspace not in cmd:
            continue
        out.append(item)
    return out


def _filter_backvoice_drain_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    patterns = [
        "backvoice_worker.py",
        "headvoice_direct_query.py",
        "headvoice_direct_router.py",
        "--profile fastlane-backvoice",
        "fastlane-backvoice",
    ]
    out: list[dict[str, Any]] = []
    for item in rows:
        cmd = coerce_text(item.get("commandLine"))
        if not cmd or "Get-CimInstance Win32_Process" in cmd:
            continue
        if any(pattern.lower() in cmd.lower() for pattern in patterns):
            out.append(item)
    out.sort(key=lambda item: (coerce_text(item.get("name")), int(item.get("pid") or item.get("processId") or 0)))
    return out


def gateway_port_guardian_processes_live(workspace: pathlib.Path) -> list[dict[str, Any]]:
    normalized_workspace = normalize_windows_match_text(workspace)
    normalized_script = normalize_windows_match_text(workspace / "brain" / "tools" / "gateway-port-guardian.ps1")
    script = (
        "$workspace = '"
        + powershell_single_quoted(normalized_workspace)
        + "'; "
        + "$script = '"
        + powershell_single_quoted(normalized_script)
        + "'; "
        + "$items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { "
        + "$name = ('' + $_.Name).ToLower(); "
        + "$cmd = ('' + $_.CommandLine).Trim().ToLower().Replace('/', '\\'); "
        + "(($name -like 'powershell*') -or ($name -like 'pwsh*')) -and "
        + "$cmd.Contains('gateway-port-guardian.ps1') -and "
        + "$cmd.Contains('-profile') -and $cmd.Contains('fastlane') -and "
        + "$cmd.Contains('-port') -and $cmd.Contains('18790') -and "
        + "(($script -and $cmd.Contains($script)) -or ($workspace -and $cmd.Contains($workspace))) -and "
        + "-not $cmd.Contains('get-ciminstance win32_process') -and "
        + "-not $cmd.Contains('-installstartup') -and "
        + "-not $cmd.Contains('-status') -and "
        + "-not $cmd.Contains('-once') "
        + "} | Sort-Object CreationDate -Descending | Select-Object ProcessId,Name,CommandLine,CreationDate; "
        + "if ($items) { $items | ConvertTo-Json -Depth 4 -Compress }"
    )
    return normalize_process_rows(_query_process_rows_live(workspace, script))


def body_loop_worker_processes_live(workspace: pathlib.Path) -> list[dict[str, Any]]:
    normalized_workspace = normalize_windows_match_text(workspace)
    normalized_worker_script = normalize_windows_match_text(workspace / "brain" / "tools" / "body_v1_tick_once.py")
    script = (
        "$workspace = '"
        + powershell_single_quoted(normalized_workspace)
        + "'; "
        + "$worker = '"
        + powershell_single_quoted(normalized_worker_script)
        + "'; "
        + "$items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { "
        + "$name = ('' + $_.Name).ToLower(); "
        + "$cmd = ('' + $_.CommandLine).Trim().ToLower().Replace('/', '\\'); "
        + "($name -like 'python*') -and "
        + "$cmd.Contains('body_v1_tick_once.py') -and "
        + "$cmd.Contains('--loop') -and "
        + "(($worker -and $cmd.Contains($worker)) -or ($workspace -and $cmd.Contains($workspace))) "
        + "} | Sort-Object CreationDate -Descending | Select-Object ProcessId,Name,CommandLine,CreationDate; "
        + "if ($items) { $items | ConvertTo-Json -Depth 4 -Compress }"
    )
    return normalize_process_rows(_query_process_rows_live(workspace, script))


def backvoice_drain_processes_live(workspace: pathlib.Path) -> list[dict[str, Any]]:
    script = textwrap.dedent(
        """
        $patterns = @(
          '*backvoice_worker.py*',
          '*headvoice_direct_query.py*',
          '*headvoice_direct_router.py*',
          '*--profile fastlane-backvoice*',
          '*fastlane-backvoice*'
        )
        Get-CimInstance Win32_Process |
          Where-Object {
            $cmd = [string]$_.CommandLine
            if ([string]::IsNullOrWhiteSpace($cmd)) { return $false }
            foreach ($pattern in $patterns) {
              if ($cmd -like $pattern) { return $true }
            }
            return $false
          } |
          Select-Object ProcessId, Name, CommandLine, CreationDate |
          ConvertTo-Json -Depth 4 -Compress
        """
    ).strip()
    rows = normalize_process_rows(_query_process_rows_live(workspace, script))
    out: list[dict[str, Any]] = []
    for row in rows:
        if "Get-CimInstance Win32_Process" in coerce_text(row.get("commandLine")):
            continue
        out.append(row)
    out.sort(key=lambda item: (coerce_text(item.get("name")), int(item.get("pid") or 0)))
    return out


def gateway_loopback_reachable_live(host: str = "127.0.0.1", port: int = 18790, timeout_seconds: float = 0.35) -> bool:
    try:
        with socket.create_connection((host, int(port)), timeout=float(timeout_seconds)):
            return True
    except Exception:
        return False


def target_key(host: str, port: int) -> str:
    return f"{coerce_text(host) or '127.0.0.1'}:{max(0, int(port or 0))}"


def current_task_detail(task_name: str) -> dict[str, Any]:
    details = load_env_cache().get("tasks", {}).get("detailsByName", {})
    detail = details.get(coerce_text(task_name)) if isinstance(details, dict) else {}
    return normalize_task_detail(detail)


def has_current_task_detail(task_name: str) -> bool:
    details = load_env_cache().get("tasks", {}).get("detailsByName", {})
    return bool(isinstance(details, dict) and coerce_text(task_name) in details)


def current_pid_exists(pid: int) -> bool | None:
    target = max(0, int(pid or 0))
    if target <= 0:
        return False
    if not cache_enabled():
        return None
    cache = load_env_cache()
    if not bool(cache.get("ready")) and not coerce_text(cache.get("processProbeRefreshedAt")):
        return None
    pid_set = cache.get("processes", {}).get("pidSet", [])
    if not isinstance(pid_set, list):
        return None
    return target in {int(item or 0) for item in pid_set}


def current_loopback_state(host: str, port: int) -> dict[str, Any]:
    states = load_env_cache().get("loopback", {}).get("statesByTarget", {})
    item = states.get(target_key(host, port)) if isinstance(states, dict) else {}
    if not isinstance(item, dict):
        return {}
    return {
        "host": coerce_text(item.get("host")),
        "port": max(0, int(item.get("port") or 0)),
        "reachable": bool(item.get("reachable")),
        "checkedAt": coerce_text(item.get("checkedAt")),
    }


def current_process_rows(family: str) -> list[dict[str, Any]]:
    processes = load_env_cache().get("processes", {}) if cache_enabled() else {}
    rows = processes.get(family) if isinstance(processes, dict) else []
    return normalize_process_rows(rows)


def refresh_tasks(workspace: pathlib.Path, task_names: list[str]) -> dict[str, Any]:
    details_by_name = query_scheduled_task_details_batch_live(workspace, task_names)
    return {
        "detailsByName": details_by_name,
        "refreshedAt": now_iso(),
    }


def refresh_processes(workspace: pathlib.Path) -> dict[str, Any]:
    pid_set = collect_pid_set_live(workspace)
    return {
        "pidSet": pid_set,
        "gatewayPortGuardianProcesses": gateway_port_guardian_processes_live(workspace),
        "bodyLoopWorkerProcesses": body_loop_worker_processes_live(workspace),
        "backvoiceDrainProcesses": backvoice_drain_processes_live(workspace),
        "refreshedAt": now_iso(),
    }


def refresh_loopback_states(host_port_pairs: list[tuple[str, int]]) -> dict[str, Any]:
    states: dict[str, Any] = {}
    checked_at = now_iso()
    for host, port in host_port_pairs:
        states[target_key(host, port)] = {
            "host": coerce_text(host) or "127.0.0.1",
            "port": max(0, int(port or 0)),
            "reachable": gateway_loopback_reachable_live(host, port),
            "checkedAt": checked_at,
        }
    return {
        "statesByTarget": states,
        "refreshedAt": checked_at,
    }
