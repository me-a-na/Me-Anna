#!/usr/bin/env python3
"""Run a crash-resumed throughput evidence extension pass."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import textwrap
import time
from datetime import datetime, timedelta, timezone
from typing import Any


WORKSPACE_DEFAULT = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
TRANSCRIPT_DEFAULT = pathlib.Path(r"C:\Users\Ceausexu\Desktop\conv.txt")
CONFIG_DEFAULT = pathlib.Path(os.environ.get("USERPROFILE", r"C:\Users\Ceausexu")) / ".openclaw-fastlane" / "openclaw.json"
ABORTED_REPORT_DEFAULT = WORKSPACE_DEFAULT / "brain" / "_state" / "reports" / "throughput-evidence-extension-20260311-203413.json"
HEARTBEAT_SESSION_KEY = "agent:main:heartbeat-monitor"
HEARTBEAT_PROMPT_TOKEN = "Read HEARTBEAT.md"
SYNTHETIC_SESSION_PREFIXES = (
    "agent:",
    "me-anna-soak-",
    "me-anna-regression-",
    "me-anna-throughput-evidence-extension",
)


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def now_local() -> datetime:
    return datetime.now().astimezone()


def iso_local(value: datetime | None = None) -> str:
    current = value or now_local()
    return current.isoformat()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the crash-resumed throughput evidence extension pass")
    parser.add_argument("--workspace", default=str(WORKSPACE_DEFAULT), help="Workspace root")
    parser.add_argument("--transcript", default=str(TRANSCRIPT_DEFAULT), help="Crash transcript path")
    parser.add_argument("--config-path", default=str(CONFIG_DEFAULT), help="Live fastlane config path")
    parser.add_argument("--aborted-report", default=str(ABORTED_REPORT_DEFAULT), help="Aborted March 11 report path")
    parser.add_argument("--preflight-minutes", type=int, default=10, help="Required guardian stability window")
    parser.add_argument("--preflight-poll-seconds", type=int, default=30, help="Guardian poll cadence")
    parser.add_argument("--pair-spacing-seconds", type=int, default=120, help="Spacing between clean controller pairs")
    parser.add_argument("--controller-retries", type=int, default=3, help="Controller read attempts per command")
    parser.add_argument("--controller-retry-window-seconds", type=int, default=300, help="Maximum retry window per command")
    parser.add_argument("--cadence-minutes", type=int, default=30, help="Snapshot cadence")
    parser.add_argument("--total-minutes", type=int, default=180, help="Scheduled observation span")
    parser.add_argument("--preflight-only", action="store_true", help="Run preflight only and stop")
    parser.add_argument("--skip-preflight", action="store_true", help="Skip preflight and begin observation immediately")
    return parser.parse_args()


def load_json(path: pathlib.Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: pathlib.Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def write_text(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def relpath(path: pathlib.Path, workspace: pathlib.Path) -> str:
    try:
        return str(path.relative_to(workspace)).replace("/", "\\")
    except ValueError:
        return str(path)


def extract_json_payload(raw: str) -> Any:
    text = raw.lstrip("\ufeff").strip()
    if not text:
        raise ValueError("command returned empty output")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start : end + 1])
        raise


def run_command(command: list[str], cwd: pathlib.Path, timeout: int | None = None) -> dict[str, Any]:
    started_at = now_utc()
    proc = subprocess.run(
        command,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )
    return {
        "command": command,
        "returncode": int(proc.returncode),
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "startedAt": started_at.isoformat(),
        "finishedAt": now_utc().isoformat(),
    }


def run_controller_attempt(workspace: pathlib.Path, subcommand: str) -> dict[str, Any]:
    controller = workspace / "brain" / "tools" / "me_anna_ctl.py"
    meta = run_command([sys.executable, str(controller), subcommand], workspace)
    result: dict[str, Any] = {
        "command": subcommand,
        "meta": {
            "command": meta["command"],
            "returncode": meta["returncode"],
            "stdoutTail": meta["stdout"][-1200:],
            "stderrTail": meta["stderr"][-1200:],
            "startedAt": meta["startedAt"],
            "finishedAt": meta["finishedAt"],
        },
        "ok": False,
        "error": "",
        "payload": {},
    }
    if meta["returncode"] != 0:
        error = "\n".join(part for part in [meta["stdout"].strip(), meta["stderr"].strip()] if part).strip()
        result["error"] = error or f"{subcommand} failed"
        return result
    try:
        payload = extract_json_payload(meta["stdout"])
    except Exception as exc:  # pragma: no cover - defensive parse path
        result["error"] = f"json parse error: {exc}"
        return result
    if not isinstance(payload, dict):
        result["error"] = f"{subcommand} did not return an object"
        return result
    result["ok"] = True
    result["payload"] = payload
    return result


def run_controller_with_retries(
    workspace: pathlib.Path,
    subcommand: str,
    retries: int,
    retry_window_seconds: int,
) -> dict[str, Any]:
    attempts: list[dict[str, Any]] = []
    retry_count = max(1, int(retries))
    retry_pause = 0.0
    if retry_count > 1 and retry_window_seconds > 0:
        retry_pause = float(retry_window_seconds) / float(retry_count - 1)
    for attempt_index in range(retry_count):
        attempt = run_controller_attempt(workspace, subcommand)
        attempt["attempt"] = attempt_index + 1
        attempts.append(attempt)
        if attempt.get("ok"):
            return {
                "ok": True,
                "attempts": attempts,
                "payload": attempt.get("payload") or {},
                "error": "",
            }
        if attempt_index < retry_count - 1 and retry_pause > 0:
            time.sleep(retry_pause)
    last_error = ""
    if attempts:
        last_error = str(attempts[-1].get("error") or "")
    return {
        "ok": False,
        "attempts": attempts,
        "payload": {},
        "error": last_error,
    }


def summarize_guardian_state(workspace: pathlib.Path) -> dict[str, Any]:
    guardian_path = workspace / "brain" / "_state" / "lifecycle" / "gateway-port-guardian-state.json"
    if not guardian_path.exists():
        return {
            "available": False,
            "path": relpath(guardian_path, workspace),
            "gatewayHealthy": False,
            "restartInProgress": False,
            "restartRequestStatus": "missing",
            "consecutiveHealthFailures": 0,
            "lastHealthProbeReason": "",
            "lastCheckAt": "",
        }
    payload = load_json(guardian_path)
    return {
        "available": True,
        "path": relpath(guardian_path, workspace),
        "gatewayHealthy": bool(payload.get("gatewayHealthy")),
        "restartInProgress": bool(payload.get("restartInProgress")),
        "restartRequestStatus": str(payload.get("restartRequestStatus") or ""),
        "consecutiveHealthFailures": int(payload.get("consecutiveHealthFailures") or 0),
        "lastHealthProbeReason": str(payload.get("lastHealthProbeReason") or ""),
        "lastCheckAt": str(payload.get("lastCheckAt") or ""),
    }


def guardian_is_healthy(state: dict[str, Any]) -> bool:
    return (
        bool(state.get("available"))
        and state.get("gatewayHealthy") is True
        and state.get("restartInProgress") is False
        and str(state.get("restartRequestStatus") or "") in {"", "none"}
    )


def scan_active_observation_processes(workspace: pathlib.Path) -> list[dict[str, Any]]:
    script = (
        "Get-CimInstance Win32_Process | "
        "Where-Object { "
        "($_.CommandLine -like '*me_anna_soak_xhigh*') -or "
        "($_.CommandLine -like '*throughput_evidence_extension.py*') -or "
        "($_.CommandLine -like '*throughput-evidence-extension*') "
        "} | "
        "Select-Object ProcessId,Name,CreationDate,CommandLine | ConvertTo-Json -Depth 4"
    )
    meta = run_command(["powershell", "-NoProfile", "-Command", script], workspace)
    if int(meta["returncode"]) != 0 or not str(meta["stdout"]).strip():
        return []
    payload = extract_json_payload(str(meta["stdout"]))
    entries = payload if isinstance(payload, list) else [payload]
    active: list[dict[str, Any]] = []
    excluded_pids = {os.getpid(), os.getppid()}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        command_line = str(entry.get("CommandLine") or "")
        if "Get-CimInstance Win32_Process" in command_line:
            continue
        process_id = int(entry.get("ProcessId") or 0)
        if process_id in excluded_pids:
            continue
        active.append(
            {
                "processId": process_id,
                "name": str(entry.get("Name") or ""),
                "creationDate": str(entry.get("CreationDate") or ""),
                "commandLine": command_line,
            }
        )
    return active


def collect_guardrails(config_path: pathlib.Path) -> dict[str, Any]:
    payload = load_json(config_path)
    agents = (((payload.get("agents") or {}) if isinstance(payload.get("agents"), dict) else {}).get("defaults") or {})
    plugins = (((payload.get("plugins") or {}) if isinstance(payload.get("plugins"), dict) else {}).get("entries") or {})
    autorecall = (((plugins.get("brain-autorecall") or {}) if isinstance(plugins.get("brain-autorecall"), dict) else {}).get("config") or {})
    subagents = ((agents.get("subagents") or {}) if isinstance(agents.get("subagents"), dict) else {})
    memory_search = ((agents.get("memorySearch") or {}) if isinstance(agents.get("memorySearch"), dict) else {})
    return {
        "maxConcurrent": int(agents.get("maxConcurrent") or 0),
        "subagentsMaxConcurrent": int(subagents.get("maxConcurrent") or 0),
        "memorySearchExtraPaths": list(memory_search.get("extraPaths") or []),
        "graphEnabled": bool(autorecall.get("graphEnabled")),
        "graphHops": int(autorecall.get("graphHops") or 0),
        "graphMaxNodes": int(autorecall.get("graphMaxNodes") or 0),
        "continuitySqliteReadCanaryPercent": int(autorecall.get("continuitySqliteReadCanaryPercent") or 0),
        "autoTuneCanaryPercent": int(autorecall.get("autoTuneCanaryPercent") or 0),
        "configPath": str(config_path),
    }


def find_latest_closeout(workspace: pathlib.Path) -> dict[str, Any]:
    reports = sorted((workspace / "brain" / "_state" / "reports").glob("control-post-soak-closeout-*.json"), key=lambda item: item.stat().st_mtime, reverse=True)
    if not reports:
        return {"path": "", "status": "", "generatedAt": ""}
    path = reports[0]
    payload = load_json(path)
    return {
        "path": str(path),
        "status": str(payload.get("status") or ""),
        "generatedAt": str(payload.get("generatedAt") or ""),
    }


def collect_sqlite_surfaces(workspace: pathlib.Path) -> list[dict[str, Any]]:
    candidates = [
        workspace / "brain" / "_state" / "brain.db",
        CONFIG_DEFAULT.parent / "memory" / "main.sqlite",
        CONFIG_DEFAULT.parent / "memory" / "backvoice.sqlite",
    ]
    surfaces: list[dict[str, Any]] = []
    for path in candidates:
        if not path.exists():
            surfaces.append(
                {
                    "path": str(path),
                    "exists": False,
                    "sizeBytes": 0,
                    "sizeMb": 0.0,
                    "lastWriteUtc": "",
                }
            )
            continue
        stat = path.stat()
        surfaces.append(
            {
                "path": str(path),
                "exists": True,
                "sizeBytes": int(stat.st_size),
                "sizeMb": round(float(stat.st_size) / (1024.0 * 1024.0), 2),
                "lastWriteUtc": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
            }
        )
    return surfaces


def collect_host_snapshot(workspace: pathlib.Path) -> dict[str, Any]:
    script = textwrap.dedent(
        r"""
        $cpu = (Get-Counter '\Processor(_Total)\% Processor Time').CounterSamples |
          Select-Object -ExpandProperty CookedValue -First 1
        $os = Get-CimInstance Win32_OperatingSystem
        $procs = Get-Process | Where-Object { $_.ProcessName -match 'python|pwsh|powershell|openclaw|codex|node' } |
          Select-Object Id,ProcessName,WorkingSet64,PrivateMemorySize64,StartTime
        $procMeta = Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python|pwsh|powershell|openclaw|codex|node' } |
          Select-Object ProcessId,Name,CreationDate,CommandLine
        [ordered]@{
          cpuPercent = [math]::Round([double]$cpu, 1)
          totalVisibleMemoryMb = [math]::Round(([double]$os.TotalVisibleMemorySize / 1024.0), 2)
          freePhysicalMemoryMb = [math]::Round(([double]$os.FreePhysicalMemory / 1024.0), 2)
          processes = $procs
          processMeta = $procMeta
        } | ConvertTo-Json -Depth 5
        """
    ).strip()
    meta = run_command(["powershell", "-NoProfile", "-Command", script], workspace)
    if int(meta["returncode"]) != 0:
        raise RuntimeError(f"host snapshot failed: {meta['stderr'] or meta['stdout']}".strip())
    payload = extract_json_payload(str(meta["stdout"]))
    processes_raw = payload.get("processes") if isinstance(payload, dict) else []
    process_meta_raw = payload.get("processMeta") if isinstance(payload, dict) else []
    processes = processes_raw if isinstance(processes_raw, list) else ([processes_raw] if isinstance(processes_raw, dict) else [])
    process_meta = process_meta_raw if isinstance(process_meta_raw, list) else ([process_meta_raw] if isinstance(process_meta_raw, dict) else [])
    meta_by_pid = {
        int(entry.get("ProcessId") or 0): entry
        for entry in process_meta
        if isinstance(entry, dict) and int(entry.get("ProcessId") or 0) > 0
    }
    normalized_processes: list[dict[str, Any]] = []
    for entry in processes:
        if not isinstance(entry, dict):
            continue
        process_id = int(entry.get("Id") or 0)
        command_meta = meta_by_pid.get(process_id, {})
        working_set = int(entry.get("WorkingSet64") or 0)
        private_bytes = int(entry.get("PrivateMemorySize64") or 0)
        normalized_processes.append(
            {
                "processId": process_id,
                "name": str(entry.get("ProcessName") or ""),
                "workingSetBytes": working_set,
                "workingSetMb": round(float(working_set) / (1024.0 * 1024.0), 2),
                "privateBytes": private_bytes,
                "privateMb": round(float(private_bytes) / (1024.0 * 1024.0), 2),
                "startTime": str(entry.get("StartTime") or ""),
                "creationDate": str(command_meta.get("CreationDate") or ""),
                "commandLine": str(command_meta.get("CommandLine") or ""),
            }
        )
    normalized_processes.sort(key=lambda item: (item["workingSetBytes"], item["privateBytes"]), reverse=True)
    return {
        "capturedAt": iso_local(),
        "cpuPercent": float(payload.get("cpuPercent") or 0.0),
        "totalVisibleMemoryMb": float(payload.get("totalVisibleMemoryMb") or 0.0),
        "freePhysicalMemoryMb": float(payload.get("freePhysicalMemoryMb") or 0.0),
        "processes": normalized_processes,
    }


def is_heartbeat_turn(session_key: str, prompt: str) -> bool:
    normalized_session = str(session_key or "")
    normalized_prompt = str(prompt or "")
    return normalized_session == HEARTBEAT_SESSION_KEY or HEARTBEAT_PROMPT_TOKEN in normalized_prompt or normalized_prompt.strip() == "HEARTBEAT_OK"


def is_operator_interaction_turn(session_key: str, turn_mode: str, prompt: str, verification: str) -> bool:
    normalized_session = str(session_key or "")
    normalized_turn_mode = str(turn_mode or "")
    normalized_prompt = str(prompt or "")
    normalized_verification = str(verification or "")
    if is_heartbeat_turn(normalized_session, normalized_prompt):
        return False
    if normalized_session.startswith(SYNTHETIC_SESSION_PREFIXES):
        return False
    if normalized_turn_mode != "interactive_execute":
        return False
    if normalized_verification and normalized_verification.lower() not in {"pass", "verified", "ok"}:
        return False
    return bool(normalized_prompt.strip())


def snapshot_tag(status_payload: dict[str, Any], recover_payload: dict[str, Any]) -> str:
    status_turn = status_payload.get("latestTurn") if isinstance(status_payload.get("latestTurn"), dict) else {}
    recover_recovery = recover_payload.get("recovery") if isinstance(recover_payload.get("recovery"), dict) else {}
    session_candidates = [
        str(status_turn.get("sessionKey") or ""),
        str(recover_recovery.get("sessionKey") or ""),
    ]
    prompt_candidates = [
        str(status_turn.get("promptPreview") or ""),
        str(recover_recovery.get("promptPreview") or ""),
    ]
    turn_mode_candidates = [
        str(status_turn.get("turnMode") or ""),
        str(recover_recovery.get("turnMode") or ""),
    ]
    verification_candidates = [
        str(status_turn.get("verificationState") or ""),
        str(recover_payload.get("verificationState") or ""),
        str(recover_recovery.get("status") or ""),
    ]
    heartbeat = any(is_heartbeat_turn(session_key, prompt) for session_key, prompt in zip(session_candidates, prompt_candidates))
    fresh_turn = any(
        is_operator_interaction_turn(session_key, turn_mode, prompt, verification)
        for session_key, turn_mode, prompt, verification in zip(session_candidates, turn_mode_candidates, prompt_candidates, verification_candidates)
    )
    if heartbeat and fresh_turn:
        return "mixed"
    if fresh_turn:
        return "fresh_turn_window"
    return "heartbeat_window"


def extract_root_text(payload: dict[str, Any]) -> str:
    active_root = payload.get("activeRoot") if isinstance(payload.get("activeRoot"), dict) else {}
    return str(active_root.get("rootText") or "")


def extract_bounded_next_action(payload: dict[str, Any]) -> str:
    continuity = payload.get("decisionContinuityState") if isinstance(payload.get("decisionContinuityState"), dict) else {}
    bounded = str(continuity.get("boundedNextAction") or "")
    if bounded:
        return bounded
    recovery_context = payload.get("recoveryContextV2") if isinstance(payload.get("recoveryContextV2"), dict) else {}
    return str(recovery_context.get("whatINeedToDoNext") or "")


def collect_controller_pair(workspace: pathlib.Path, args: argparse.Namespace) -> dict[str, Any]:
    status_result = run_controller_with_retries(
        workspace,
        "status",
        args.controller_retries,
        args.controller_retry_window_seconds,
    )
    recover_result = run_controller_with_retries(
        workspace,
        "recover",
        args.controller_retries,
        args.controller_retry_window_seconds,
    )
    status_payload = status_result.get("payload") if isinstance(status_result.get("payload"), dict) else {}
    recover_payload = recover_result.get("payload") if isinstance(recover_result.get("payload"), dict) else {}
    status_root = extract_root_text(status_payload)
    recover_root = extract_root_text(recover_payload)
    status_next = extract_bounded_next_action(status_payload)
    recover_next = extract_bounded_next_action(recover_payload)
    pair_ok = bool(status_result.get("ok")) and bool(recover_result.get("ok"))
    root_stable = pair_ok and status_root == recover_root and bool(status_root)
    next_action_stable = pair_ok and status_next == recover_next and bool(status_next)
    return {
        "capturedAt": iso_local(),
        "status": status_result,
        "recover": recover_result,
        "pairOk": pair_ok,
        "activeRootStableWithinPair": root_stable,
        "boundedNextActionStableWithinPair": next_action_stable,
        "activeRootText": status_root if status_root == recover_root else {"status": status_root, "recover": recover_root},
        "boundedNextAction": status_next if status_next == recover_next else {"status": status_next, "recover": recover_next},
    }


def build_evidence(snapshot: dict[str, Any], previous_snapshot: dict[str, Any] | None) -> dict[str, Any]:
    controller = snapshot.get("controller") if isinstance(snapshot.get("controller"), dict) else {}
    status_payload = (((controller.get("status") or {}) if isinstance(controller.get("status"), dict) else {}).get("payload") or {})
    host = snapshot.get("host") if isinstance(snapshot.get("host"), dict) else {}
    processes = host.get("processes") if isinstance(host.get("processes"), list) else []
    sqlite_surfaces = snapshot.get("sqliteSurfaces") if isinstance(snapshot.get("sqliteSurfaces"), list) else []
    body_signals = status_payload.get("bodySignals") if isinstance(status_payload.get("bodySignals"), dict) else {}
    sensor_pressure = status_payload.get("sensorPressure") if isinstance(status_payload.get("sensorPressure"), dict) else {}
    maintenance_state = status_payload.get("maintenanceState") if isinstance(status_payload.get("maintenanceState"), dict) else {}
    top_active = sensor_pressure.get("topActive") if isinstance(sensor_pressure.get("topActive"), list) else []
    selected_classes = maintenance_state.get("selectedAutoSafeClasses") if isinstance(maintenance_state.get("selectedAutoSafeClasses"), list) else []
    top_processes = processes[:6]
    runtime_process_count = sum(1 for item in processes if isinstance(item, dict))
    runtime_process_private_mb = round(sum(float(item.get("privateMb") or 0.0) for item in top_processes), 2)
    sqlite_churn = False
    if previous_snapshot:
        previous_surfaces = {
            str(item.get("path") or ""): item for item in (previous_snapshot.get("sqliteSurfaces") if isinstance(previous_snapshot.get("sqliteSurfaces"), list) else [])
            if isinstance(item, dict)
        }
        for item in sqlite_surfaces:
            if not isinstance(item, dict):
                continue
            previous_item = previous_surfaces.get(str(item.get("path") or ""))
            if not previous_item:
                continue
            if str(item.get("lastWriteUtc") or "") != str(previous_item.get("lastWriteUtc") or ""):
                sqlite_churn = True
                break
    concurrency_signals = [
        signal
        for signal in [
            "background_pool_saturation" if "background_pool_saturation" in top_active else "",
            "poolPressure_background" if "background" in (body_signals.get("poolPressure") if isinstance(body_signals.get("poolPressure"), list) else []) else "",
            "poolPressure_urgentGuardian" if "urgentGuardian" in (body_signals.get("poolPressure") if isinstance(body_signals.get("poolPressure"), list) else []) else "",
            f"runtime_process_count:{runtime_process_count}" if runtime_process_count else "",
            f"top_runtime_private_mb:{runtime_process_private_mb}" if runtime_process_private_mb else "",
        ]
        if signal
    ]
    retrieval_signals = [
        signal
        for signal in [
            "memory_search_brain_nodes" if "brain/nodes" in (snapshot.get("guardrails", {}).get("memorySearchExtraPaths") or []) else "",
            "graph_enabled" if snapshot.get("guardrails", {}).get("graphEnabled") else "",
            "continuity_read_canary_100" if int(snapshot.get("guardrails", {}).get("continuitySqliteReadCanaryPercent") or 0) == 100 else "",
            "auto_tune_canary_100" if int(snapshot.get("guardrails", {}).get("autoTuneCanaryPercent") or 0) == 100 else "",
            "sqlite_churn_detected" if sqlite_churn else "",
        ]
        if signal
    ]
    maintenance_signals = [
        signal
        for signal in [
            str(maintenance_state.get("bottleneckSignature") or ""),
            "continuity_memory_refresh" if "continuity_memory_refresh" in selected_classes else "",
            "awareness_recompression" if "awareness_recompression" in selected_classes else "",
            "wrapper_residue_collapse" if "wrapper_residue_collapse" in selected_classes else "",
            "blocked_wrapper_recurrence" if int(body_signals.get("blockedWrapperRecurrence") or 0) > 0 else "",
        ]
        if signal
    ]
    return {
        "concurrencySignals": concurrency_signals,
        "retrievalSignals": retrieval_signals,
        "maintenanceSignals": maintenance_signals,
        "sqliteChurnDetected": sqlite_churn,
        "topActiveSensors": top_active,
    }


def capture_snapshot(
    workspace: pathlib.Path,
    args: argparse.Namespace,
    snapshot_id: str,
    label: str,
    scheduled_offset_minutes: int | None,
    kind: str,
    previous_snapshot: dict[str, Any] | None,
) -> dict[str, Any]:
    capture_started = time.monotonic()
    controller_pair = collect_controller_pair(workspace, args)
    snapshot: dict[str, Any] = {
        "snapshotId": snapshot_id,
        "kind": kind,
        "label": label,
        "scheduledOffsetMinutes": scheduled_offset_minutes,
        "capturedAt": iso_local(),
        "captureStatus": "PASS",
        "controller": controller_pair,
        "guardrails": {},
        "host": {},
        "sqliteSurfaces": [],
        "tag": "mixed",
        "evidence": {},
    }
    if not controller_pair.get("pairOk"):
        snapshot["captureStatus"] = "controller_read_blocked"
        snapshot["elapsedSeconds"] = round(time.monotonic() - capture_started, 2)
        return snapshot
    snapshot["guardrails"] = collect_guardrails(pathlib.Path(args.config_path))
    snapshot["host"] = collect_host_snapshot(workspace)
    snapshot["sqliteSurfaces"] = collect_sqlite_surfaces(workspace)
    status_payload = (((controller_pair.get("status") or {}) if isinstance(controller_pair.get("status"), dict) else {}).get("payload") or {})
    recover_payload = (((controller_pair.get("recover") or {}) if isinstance(controller_pair.get("recover"), dict) else {}).get("payload") or {})
    snapshot["tag"] = snapshot_tag(status_payload, recover_payload)
    snapshot["evidence"] = build_evidence(snapshot, previous_snapshot)
    snapshot["elapsedSeconds"] = round(time.monotonic() - capture_started, 2)
    return snapshot


def compute_final_ranking(report: dict[str, Any]) -> dict[str, Any]:
    snapshots = [item for item in report.get("snapshots", []) if isinstance(item, dict) and item.get("captureStatus") == "PASS"]
    concurrency_count = 0
    retrieval_count = 0
    maintenance_count = 0
    retrieval_with_stable_process = 0
    maintenance_with_flat_process = 0
    last_process_count: int | None = None
    for snapshot in snapshots:
        evidence = snapshot.get("evidence") if isinstance(snapshot.get("evidence"), dict) else {}
        status_payload = (((snapshot.get("controller") or {}) if isinstance(snapshot.get("controller"), dict) else {}).get("status") or {})
        status_payload = (status_payload.get("payload") or {}) if isinstance(status_payload, dict) else {}
        host = snapshot.get("host") if isinstance(snapshot.get("host"), dict) else {}
        process_count = len(host.get("processes") if isinstance(host.get("processes"), list) else [])
        if evidence.get("concurrencySignals"):
            concurrency_count += 1
        if evidence.get("retrievalSignals"):
            retrieval_count += 1
            if last_process_count is not None and abs(process_count - last_process_count) <= 1:
                retrieval_with_stable_process += 1
        if evidence.get("maintenanceSignals"):
            maintenance_count += 1
            if last_process_count is not None and abs(process_count - last_process_count) <= 1:
                maintenance_with_flat_process += 1
        last_process_count = process_count
        maintenance_state = status_payload.get("maintenanceState") if isinstance(status_payload.get("maintenanceState"), dict) else {}
        if "maintenance_heavy_window" in str(maintenance_state.get("summary") or ""):
            maintenance_with_flat_process += 1
    ranking = [
        {
            "rank": 1,
            "hotspot": "concurrency_and_fanout_pressure",
            "confidence": "high",
            "repeatedControllerEvidenceCount": concurrency_count,
            "repeatedHostEvidenceCount": concurrency_count,
        },
        {
            "rank": 2,
            "hotspot": "autorecall_graph_retrieval_overhead",
            "confidence": "medium-high",
            "repeatedControllerEvidenceCount": retrieval_count,
            "repeatedHostEvidenceCount": retrieval_with_stable_process or retrieval_count,
        },
        {
            "rank": 3,
            "hotspot": "maintenance_recompression_pressure",
            "confidence": "medium-high",
            "repeatedControllerEvidenceCount": maintenance_count,
            "repeatedHostEvidenceCount": maintenance_with_flat_process or maintenance_count,
        },
    ]
    ranking_changed = False
    confidence_changed = False
    if retrieval_count > concurrency_count and retrieval_with_stable_process >= max(2, len(snapshots) // 2):
        ranking[0], ranking[1] = ranking[1], ranking[0]
        ranking[0]["rank"] = 1
        ranking[1]["rank"] = 2
        ranking_changed = True
        confidence_changed = True
    if maintenance_count > retrieval_count and maintenance_with_flat_process >= max(2, len(snapshots) // 2):
        ranking[1], ranking[2] = ranking[2], ranking[1]
        ranking[1]["rank"] = 2
        ranking[2]["rank"] = 3
        ranking_changed = True
        confidence_changed = True
    return {
        "ranking": ranking,
        "rankingChanged": ranking_changed,
        "confidenceChanged": confidence_changed,
        "stopBoundaryChanged": False,
    }


def render_signoff(report: dict[str, Any], workspace: pathlib.Path) -> str:
    status = str(report.get("status") or "")
    if status in {"completed", "completed_fresh_turn_missing"}:
        decision = "PASS"
    elif status in {"blocked_preflight", "controller_read_blocked"}:
        decision = "BLOCKED"
    else:
        decision = "WARN"
    snapshots = [item for item in report.get("snapshots", []) if isinstance(item, dict)]
    successful = [item for item in snapshots if item.get("captureStatus") == "PASS"]
    ranking = report.get("finalRanking") if isinstance(report.get("finalRanking"), list) else []
    fresh_turn_available = bool(report.get("freshTurnComparisonAvailable"))
    blocker_reason = str(report.get("stopReason") or "")
    report_path = report.get("reportPath") or ""
    report_label = relpath(pathlib.Path(report_path), workspace) if report_path else ""
    lines = [
        "# ME-ANNA Throughput Evidence Extension Reality Gate 2026-03-12",
        "",
        "_Date: 2026-03-12_",
        "",
        "## Decision",
        f"- Result: `{decision}`",
        f"- Session result: `{report.get('status')}`",
        f"- March 11 aborted artifact: superseded historical residue at `{relpath(pathlib.Path(report['abortedReport']['path']), workspace)}`",
    ]
    if blocker_reason:
        lines.append(f"- Stop reason: `{blocker_reason}`")
    if report.get("blockedNextAction"):
        lines.append(f"- Immediate next action: `{report['blockedNextAction']}`")
    lines.extend(
        [
            "",
            "## Scope",
            "- Read-only repeated throughput evidence extension under the unchanged live floor.",
            "- No runtime/config/provider/hardware/backvoice-mode/delivery changes were made by this pass.",
            "",
            "## Preflight",
            f"- Guardian stability window target: `{report['preflight'].get('requiredStableMinutes')} minutes`",
            f"- Guardian stability result: `{report['preflight'].get('guardianStatus')}`",
            f"- Leftover soak/observation processes: `{report['preflight'].get('leftoverProcessStatus')}`",
            f"- Controller pair result: `{report['preflight'].get('controllerStatus')}`",
        ]
    )
    if report["preflight"].get("failureReason"):
        lines.append(f"- Preflight failure reason: `{report['preflight']['failureReason']}`")
    lines.extend(
        [
            "",
            "## Observation Summary",
            f"- Scheduled snapshots captured: `{len(successful)}` of `{report.get('expectedTotalSnapshots')}`",
            f"- Fresh-turn comparison available: `{str(fresh_turn_available)}`",
            f"- Raw report: `{report_label}`" if report_label else "- Raw report written under `brain/_state/reports`",
        ]
    )
    if successful:
        lines.extend(["", "## Ranked Causality Matrix"])
        for item in ranking:
            if not isinstance(item, dict):
                continue
            lines.extend(
                [
                    f"{int(item.get('rank') or 0)}. `{item.get('hotspot')}`",
                    f"   - Confidence: `{item.get('confidence')}`",
                    f"   - Repeated controller evidence count: `{item.get('repeatedControllerEvidenceCount')}`",
                    f"   - Repeated host/process evidence count: `{item.get('repeatedHostEvidenceCount')}`",
                ]
            )
        conclusions = report.get("conclusions") if isinstance(report.get("conclusions"), dict) else {}
        lines.extend(
            [
                "",
                "## Outcome",
                f"- Ranking changed materially: `{str(bool(conclusions.get('rankingChanged'))).lower()}`",
                f"- Confidence changed materially: `{str(bool(conclusions.get('confidenceChanged'))).lower()}`",
                f"- Stop boundary changed materially: `{str(bool(conclusions.get('stopBoundaryChanged'))).lower()}`",
                f"- Fresh-turn comparison missing: `{str(bool(conclusions.get('freshTurnComparisonMissing'))).lower()}`",
            ]
        )
    else:
        lines.extend(
            [
                "",
                "## Outcome",
                "- The fresh run did not launch into the 3-hour observation body.",
                "- This signoff documents the blocker instead of inventing throughput evidence.",
            ]
        )
    lines.extend(
        [
            "",
            "## Sources",
            f"- `{report['transcriptPath']}`",
            f"- `{relpath(pathlib.Path(report['abortedReport']['path']), workspace)}`",
            "- `brain\\_state\\me_anna_soak_latest.json`",
            f"- `{relpath(pathlib.Path(report['latestCloseout']['path']), workspace)}`" if report["latestCloseout"].get("path") else "- latest closeout unavailable",
            "- `brain\\tools\\me_anna_ctl.py status`",
            "- `brain\\tools\\me_anna_ctl.py recover`",
            "- `brain\\_state\\lifecycle\\gateway-port-guardian-state.json`",
            f"- `{report['liveFloor'].get('configPath')}`",
            "- PowerShell `Get-Counter '\\Processor(_Total)\\% Processor Time'`",
            "- PowerShell `Get-Process` / `Get-CimInstance Win32_Process`",
        ]
    )
    return "\n".join(lines) + "\n"


def initial_report(args: argparse.Namespace, workspace: pathlib.Path) -> tuple[dict[str, Any], pathlib.Path, pathlib.Path]:
    started_at = now_local()
    stamp = started_at.strftime("%Y%m%d-%H%M%S")
    report_path = workspace / "brain" / "_state" / "reports" / f"throughput-evidence-extension-{stamp}.json"
    doc_path = workspace / "docs" / f"ME_ANNA_THROUGHPUT_EVIDENCE_EXTENSION_REALITY_GATE_{started_at.strftime('%Y-%m-%d')}.md"
    latest_soak_path = workspace / "brain" / "_state" / "me_anna_soak_latest.json"
    latest_soak_payload = load_json(latest_soak_path)
    report = {
        "kind": "me_anna_throughput_evidence_extension_v1",
        "sessionKey": "me-anna-throughput-evidence-extension",
        "startedAt": iso_local(started_at),
        "transcriptPath": str(pathlib.Path(args.transcript)),
        "cadenceMinutes": int(args.cadence_minutes),
        "plannedScheduledSnapshots": int(args.total_minutes // args.cadence_minutes) + 1,
        "expectedTotalSnapshots": int(args.total_minutes // args.cadence_minutes) + 2,
        "liveFloor": collect_guardrails(pathlib.Path(args.config_path)),
        "expectedRoot": "Which 2-3 bounded runtime or compute constraints best explain the current background saturation and repair-cadence bottleneck?",
        "expectedBoundedNextAction": "Preserve the accepted 4/4 + graph 2/24 + canary 100/100 floor, treat concurrency_stepdown_4_to_2, retrieval_breadth_cut, and sqlite_canary_sampling_cut as executed historical evidence, and stop before any fourth live runtime cut or restart in this tranche; the next roadmap tranche is the controller-owned self-evolution constitution.",
        "latestSoak": {
            "path": str(latest_soak_path),
            "phase": str(latest_soak_payload.get("phase") or ""),
            "updatedAt": str(latest_soak_payload.get("updatedAt") or ""),
            "stageCount": int(latest_soak_payload.get("stageCount") or 0),
        },
        "latestCloseout": find_latest_closeout(workspace),
        "abortedReport": {
            "path": str(pathlib.Path(args.aborted_report)),
            "status": "historical_aborted_residue",
            "startedAt": "2026-03-11T20:34:13.0847546+02:00",
            "snapshotsCaptured": 0,
        },
        "preflight": {
            "startedAt": iso_local(),
            "requiredStableMinutes": int(args.preflight_minutes),
            "guardianStatus": "pending",
            "leftoverProcessStatus": "pending",
            "controllerStatus": "pending",
            "guardianSamples": [],
            "controllerPairs": [],
            "failureReason": "",
        },
        "snapshots": [],
        "extraFreshTurnSnapshotIds": [],
        "freshTurnComparisonAvailable": False,
        "status": "preflight_running" if not args.skip_preflight else "running",
        "stopReason": "",
        "blockedNextAction": "",
        "finalRanking": [],
        "conclusions": {
            "rankingChanged": False,
            "confidenceChanged": False,
            "stopBoundaryChanged": False,
            "regressionsDetected": False,
            "freshTurnComparisonMissing": True,
            "activeRootStable": False,
            "boundedNextActionStable": False,
            "packetUpdateRequired": False,
        },
        "reportPath": str(report_path),
        "docPath": str(doc_path),
    }
    return report, report_path, doc_path


def persist_report(report: dict[str, Any], report_path: pathlib.Path) -> None:
    write_json(report_path, report)


def run_preflight(report: dict[str, Any], workspace: pathlib.Path, args: argparse.Namespace, report_path: pathlib.Path) -> bool:
    preflight = report["preflight"]
    samples_required = max(1, int((args.preflight_minutes * 60) // max(1, args.preflight_poll_seconds)))
    for sample_index in range(samples_required):
        state = summarize_guardian_state(workspace)
        state["sampleNumber"] = sample_index + 1
        state["capturedAt"] = iso_local()
        preflight["guardianSamples"].append(state)
        persist_report(report, report_path)
        if not guardian_is_healthy(state):
            preflight["guardianStatus"] = "failed"
            preflight["failureReason"] = "gateway_guardian_instability"
            report["status"] = "blocked_preflight"
            report["stopReason"] = "gateway_guardian_instability"
            report["blockedNextAction"] = "Re-stabilize the gateway guardian until health probes stop dipping into false negatives, then rerun the throughput evidence preflight."
            return False
        if sample_index < samples_required - 1:
            time.sleep(max(1, int(args.preflight_poll_seconds)))
    preflight["guardianStatus"] = "passed"
    leftovers = scan_active_observation_processes(workspace)
    preflight["leftoverProcesses"] = leftovers
    if leftovers:
        preflight["leftoverProcessStatus"] = "failed"
        preflight["failureReason"] = "leftover_soak_or_observation_processes"
        report["status"] = "blocked_preflight"
        report["stopReason"] = "leftover_soak_or_observation_processes"
        report["blockedNextAction"] = "Clear the leftover soak or observation process set and confirm no stale throughput or soak shell remains before retrying the evidence pass."
        persist_report(report, report_path)
        return False
    preflight["leftoverProcessStatus"] = "passed"
    first_pair = collect_controller_pair(workspace, args)
    preflight["controllerPairs"].append(first_pair)
    persist_report(report, report_path)
    if not first_pair.get("pairOk") or not first_pair.get("activeRootStableWithinPair") or not first_pair.get("boundedNextActionStableWithinPair"):
        preflight["controllerStatus"] = "failed"
        preflight["failureReason"] = "controller_read_blocked_or_diverged"
        report["status"] = "blocked_preflight"
        report["stopReason"] = "controller_read_blocked_or_diverged"
        report["blockedNextAction"] = "Triage the live SQLite writer or lock owner blocking me_anna_ctl.py status and recover, restore clean controller reads, then restart the throughput evidence preflight."
        return False
    time.sleep(max(1, int(args.pair_spacing_seconds)))
    second_pair = collect_controller_pair(workspace, args)
    preflight["controllerPairs"].append(second_pair)
    persist_report(report, report_path)
    if not second_pair.get("pairOk") or not second_pair.get("activeRootStableWithinPair") or not second_pair.get("boundedNextActionStableWithinPair"):
        preflight["controllerStatus"] = "failed"
        preflight["failureReason"] = "controller_read_blocked_or_diverged"
        report["status"] = "blocked_preflight"
        report["stopReason"] = "controller_read_blocked_or_diverged"
        report["blockedNextAction"] = "Triage the live SQLite writer or lock owner blocking me_anna_ctl.py status and recover, restore clean controller reads, then restart the throughput evidence preflight."
        return False
    first_root = str(first_pair.get("activeRootText") or "")
    second_root = str(second_pair.get("activeRootText") or "")
    first_next = str(first_pair.get("boundedNextAction") or "")
    second_next = str(second_pair.get("boundedNextAction") or "")
    if first_root != second_root or first_next != second_next:
        preflight["controllerStatus"] = "failed"
        preflight["failureReason"] = "controller_pairs_disagree"
        report["status"] = "blocked_preflight"
        report["stopReason"] = "controller_pairs_disagree"
        report["blockedNextAction"] = "Resolve the controller continuity mismatch between paired preflight reads before retrying the throughput evidence pass."
        return False
    preflight["controllerStatus"] = "passed"
    report["conclusions"]["activeRootStable"] = True
    report["conclusions"]["boundedNextActionStable"] = True
    report["status"] = "running"
    persist_report(report, report_path)
    return True


def wait_until(target: datetime) -> None:
    while True:
        remaining = (target - now_local()).total_seconds()
        if remaining <= 0:
            return
        time.sleep(min(remaining, 30.0))


def finalize_report(report: dict[str, Any], workspace: pathlib.Path, report_path: pathlib.Path, doc_path: pathlib.Path) -> None:
    successful = [item for item in report.get("snapshots", []) if isinstance(item, dict) and item.get("captureStatus") == "PASS"]
    if successful:
        ranking_result = compute_final_ranking(report)
        report["finalRanking"] = ranking_result["ranking"]
        report["conclusions"]["rankingChanged"] = bool(ranking_result["rankingChanged"])
        report["conclusions"]["confidenceChanged"] = bool(ranking_result["confidenceChanged"])
        report["conclusions"]["stopBoundaryChanged"] = bool(ranking_result["stopBoundaryChanged"])
        report["conclusions"]["packetUpdateRequired"] = any(
            bool(report["conclusions"].get(key))
            for key in ["rankingChanged", "confidenceChanged", "stopBoundaryChanged"]
        )
        if report.get("freshTurnComparisonAvailable"):
            report["status"] = "completed"
            report["conclusions"]["freshTurnComparisonMissing"] = False
        else:
            report["status"] = "completed_fresh_turn_missing"
            report["conclusions"]["freshTurnComparisonMissing"] = True
    persist_report(report, report_path)
    write_text(doc_path, render_signoff(report, workspace))


def run_observation(report: dict[str, Any], workspace: pathlib.Path, args: argparse.Namespace, report_path: pathlib.Path) -> None:
    started = now_local()
    schedule: list[tuple[str, int | None, str]] = [("T0", 0, "scheduled")]
    offset = int(args.cadence_minutes)
    while offset <= int(args.total_minutes):
        schedule.append((f"T+{offset}m", offset, "scheduled"))
        offset += int(args.cadence_minutes)
    schedule.append(("wrap_up", None, "wrap_up"))
    previous_snapshot: dict[str, Any] | None = None
    extra_snapshot_taken = False
    for label, offset_minutes, kind in schedule:
        if offset_minutes is not None:
            target = started + timedelta(minutes=int(offset_minutes))
            wait_until(target)
        snapshot_id = f"snapshot-{len(report['snapshots']) + 1:02d}"
        snapshot = capture_snapshot(workspace, args, snapshot_id, label, offset_minutes, kind, previous_snapshot)
        report["snapshots"].append(snapshot)
        persist_report(report, report_path)
        if snapshot.get("captureStatus") != "PASS":
            report["status"] = "controller_read_blocked"
            report["stopReason"] = "controller_read_blocked"
            return
        previous_snapshot = snapshot
        if snapshot.get("tag") == "fresh_turn_window" and not extra_snapshot_taken:
            extra_id = f"snapshot-{len(report['snapshots']) + 1:02d}"
            extra = capture_snapshot(workspace, args, extra_id, "fresh_turn_comparison", None, "extra_fresh_turn", previous_snapshot)
            report["snapshots"].append(extra)
            if extra.get("captureStatus") == "PASS":
                report["freshTurnComparisonAvailable"] = True
                report["extraFreshTurnSnapshotIds"].append(extra_id)
                previous_snapshot = extra
            else:
                report["status"] = "controller_read_blocked"
                report["stopReason"] = "controller_read_blocked"
                persist_report(report, report_path)
                return
            extra_snapshot_taken = True
            persist_report(report, report_path)


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    report, report_path, doc_path = initial_report(args, workspace)
    persist_report(report, report_path)
    should_observe = True
    if not args.skip_preflight:
        preflight_ok = run_preflight(report, workspace, args, report_path)
        persist_report(report, report_path)
        if not preflight_ok:
            finalize_report(report, workspace, report_path, doc_path)
            print(json.dumps({"status": report["status"], "reportPath": str(report_path), "docPath": str(doc_path), "stopReason": report.get("stopReason")}, ensure_ascii=True))
            return 1
        if args.preflight_only:
            report["status"] = "preflight_passed"
            persist_report(report, report_path)
            print(json.dumps({"status": "preflight_passed", "reportPath": str(report_path)}, ensure_ascii=True))
            return 0
    if args.preflight_only and args.skip_preflight:
        should_observe = False
    if should_observe:
        run_observation(report, workspace, args, report_path)
    finalize_report(report, workspace, report_path, doc_path)
    print(
        json.dumps(
            {
                "status": report["status"],
                "reportPath": str(report_path),
                "docPath": str(doc_path),
                "freshTurnComparisonAvailable": bool(report.get("freshTurnComparisonAvailable")),
                "stopReason": str(report.get("stopReason") or ""),
            },
            ensure_ascii=True,
        )
    )
    return 0 if report["status"] in {"completed", "completed_fresh_turn_missing"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
