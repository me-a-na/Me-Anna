#!/usr/bin/env python3
"""Persistent backvoice worker backed by file-queue request/reply artifacts."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Callable

import backvoice_gateway
import headvoice_direct_router


WORKSPACE_DEFAULT = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
POLICY_REL = pathlib.Path("brain") / "config" / "me_anna_backvoice_worker_policy.json"
STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "backvoice-worker-state.json"
EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "backvoice-worker-events.jsonl"
REQUESTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "backvoice-requests"
TERMINAL_REQUESTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "backvoice-requests-terminal"
REPLIES_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "backvoice-replies"
PROCESS_LOCK_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "backvoice-worker.process.lock"
HEADVOICE_POLICY_REL = pathlib.Path("brain") / "config" / "headvoice_backvoice_policy.json"
HEADVOICE_QUERY_REL = pathlib.Path("brain") / "tools" / "headvoice_direct_query.py"
HEADVOICE_TEXT_REL = pathlib.Path("brain") / "_state" / "body" / "headvoice" / "dreamer_text_latest.txt"
HEADVOICE_CONVERSATION_REL = pathlib.Path("brain") / "_state" / "body" / "headvoice" / "conversation_clean.md"
HEADVOICE_LATEST_REL = pathlib.Path("brain") / "_state" / "body" / "headvoice" / "latest.json"
HEALTH_CLASSES = (
    "ready",
    "warming",
    "desktop_absent",
    "provider_timeout",
    "auth_expired",
    "rate_limited",
    "stale_reply",
    "worker_down",
)
WORKER_STATE_KIND = "me_anna_backvoice_worker_state_v1"
WORKER_REQUEST_KIND = "me_anna_backvoice_request_v1"
WORKER_REPLY_KIND = "me_anna_backvoice_reply_v1"


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def now_iso() -> str:
    return now_utc().isoformat().replace("+00:00", "Z")


def parse_iso(value: Any) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except Exception:
        return None


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_thinking_level(value: Any) -> str:
    normalized = coerce_text(value).lower()
    return normalized if normalized in {"low", "medium", "high", "xhigh"} else ""


def reasoning_rank(value: str) -> int:
    return {"low": 0, "medium": 1, "high": 2, "xhigh": 3}.get(normalize_thinking_level(value), -1)


def enforce_reasoning_floor(requested: Any, floor: Any) -> str:
    floor_level = normalize_thinking_level(floor) or "xhigh"
    requested_level = normalize_thinking_level(requested)
    if reasoning_rank(requested_level) >= reasoning_rank(floor_level):
        return requested_level
    return floor_level


def coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return int(default)


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def windows_no_window_kwargs() -> dict[str, Any]:
    if os.name != "nt":
        return {}
    out: dict[str, Any] = {}
    create_no_window = int(getattr(subprocess, "CREATE_NO_WINDOW", 0) or 0)
    if create_no_window:
        out["creationflags"] = create_no_window
    startupinfo_cls = getattr(subprocess, "STARTUPINFO", None)
    startf_use_showwindow = int(getattr(subprocess, "STARTF_USESHOWWINDOW", 0) or 0)
    if startupinfo_cls and startf_use_showwindow:
        startupinfo = startupinfo_cls()
        startupinfo.dwFlags |= startf_use_showwindow
        startupinfo.wShowWindow = 0
        out["startupinfo"] = startupinfo
    return out


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    import me_anna_jsonl_retention

    me_anna_jsonl_retention.append_jsonl_with_retention(path, payload)


def process_lock_path(workspace: pathlib.Path) -> pathlib.Path:
    return workspace / PROCESS_LOCK_REL


def load_process_lock(workspace: pathlib.Path) -> dict[str, Any]:
    return read_json(process_lock_path(workspace), {})


def release_process_lock(workspace: pathlib.Path, *, expected_pid: int | None = None) -> None:
    path = process_lock_path(workspace)
    if not path.exists():
        return
    if expected_pid is not None:
        current = load_process_lock(workspace)
        current_pid = coerce_int((current if isinstance(current, dict) else {}).get("pid"), 0)
        if current_pid > 0 and current_pid != int(expected_pid):
            return
    try:
        path.unlink()
    except FileNotFoundError:
        return
    except OSError:
        return


def acquire_process_lock(workspace: pathlib.Path) -> bool:
    path = process_lock_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "pid": os.getpid(),
        "acquiredAt": now_iso(),
        "workspace": str(workspace),
    }
    encoded = json.dumps(payload, ensure_ascii=True, indent=2).encode("utf-8")
    for _ in range(2):
        try:
            fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            current = load_process_lock(workspace)
            current_pid = coerce_int((current if isinstance(current, dict) else {}).get("pid"), 0)
            if current_pid > 0 and current_pid != os.getpid() and process_exists(current_pid):
                return False
            release_process_lock(workspace)
            time.sleep(0.15)
            continue
        with os.fdopen(fd, "wb") as handle:
            handle.write(encoded)
        return True
    return False


def dedupe_strings(values: list[Any], *, max_items: int = 16) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = coerce_text(value)
        if not text or text in seen:
            continue
        seen.add(text)
        out.append(text)
        if len(out) >= max_items:
            break
    return out


def process_exists(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        proc = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=5,
            check=False,
        )
    except Exception:
        return False
    stdout = coerce_text(proc.stdout)
    if not stdout:
        return False
    return f'"{pid}"' in stdout or f",{pid}," in stdout


def infer_cause_class(*texts: Any) -> str:
    normalized = " ".join([coerce_text(item).lower() for item in texts if coerce_text(item)]).strip()
    if not normalized:
        return "unknown"
    if "rate limit" in normalized or "retry after" in normalized or "429" in normalized:
        return "rate_limited"
    if "timed out" in normalized or "timeout" in normalized:
        return "provider_timeout"
    if re.search(r"\bauth\b|\bauthoriz(?:ed|ation)?\b|unauthorized|forbidden", normalized):
        return "auth_expired"
    if "stale reply" in normalized or "emitted id" in normalized:
        return "stale_reply"
    if "missing" in normalized or "not found" in normalized or "desktop" in normalized or "empty advisory text" in normalized:
        return "desktop_absent"
    return "unknown"


def infer_retry_after_seconds(*texts: Any) -> int:
    normalized = " ".join([coerce_text(item).lower() for item in texts if coerce_text(item)]).strip()
    if not normalized or "retry after" not in normalized:
        return 0
    for token in normalized.split():
        if token.isdigit():
            return int(token)
    return 0


def recursive_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = recursive_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def default_policy() -> dict[str, Any]:
    return {
        "kind": "me_anna_backvoice_worker_policy_v1",
        "enabled": True,
        "queue": {
            "requestsDir": str(REQUESTS_REL).replace("\\", "/"),
            "terminalRequestsDir": str(TERMINAL_REQUESTS_REL).replace("\\", "/"),
            "repliesDir": str(REPLIES_REL).replace("\\", "/"),
            "pollMilliseconds": 750,
            "replyTimeoutSeconds": 30,
            "retryTimeoutSeconds": 20,
            "staleHeartbeatSeconds": 45,
            "staleProcessingSeconds": 150,
            "startupGraceSeconds": 20,
            "terminalRetentionDays": 30,
            "terminalMaxFiles": 2000,
        },
        "transport": {
            "mode": "direct_agent",
            "commandScriptRel": str(HEADVOICE_QUERY_REL).replace("\\", "/"),
            "policyPathRel": str(HEADVOICE_POLICY_REL).replace("\\", "/"),
            "openclawCmd": "openclaw.cmd",
            "localOnly": True,
            "thinkingLevel": "xhigh",
            "mainProfile": "fastlane",
            "backvoiceProfile": "fastlane-backvoice",
            "mainAgent": "main",
            "backvoiceAgent": "backvoice",
            "providerRef": "openai-codex",
            "providerLabel": "codex",
            "authProfileRef": "fastlane-backvoice",
            "runtimeRoot": str(pathlib.Path.home() / ".openclaw-fastlane-backvoice"),
            "sessionId": "me-anna-backvoice-worker",
            "allowAuthProfileMatch": False,
        },
        "worker": {
            "taskName": "OpenClaw Backvoice Worker (fastlane)",
            "heartbeatIntervalSeconds": 10,
        },
    }


def load_policy(workspace: pathlib.Path) -> dict[str, Any]:
    raw = read_json(workspace / POLICY_REL, {})
    if not isinstance(raw, dict):
        raw = {}
    return recursive_merge(default_policy(), raw)


def resolve_openclaw_cli_command(raw_cmd: str) -> list[str]:
    cmd_text = coerce_text(raw_cmd) or "openclaw.cmd"
    resolved = shutil.which(cmd_text) or cmd_text
    resolved_path = pathlib.Path(resolved)
    if os.name == "nt" and resolved_path.suffix.lower() == ".cmd":
        return [os.environ.get("COMSPEC") or "cmd.exe", "/d", "/c", str(resolved_path)]
    return [str(resolved_path)]


def extract_visible_tools_from_direct_payload(payload: dict[str, Any]) -> list[str]:
    meta = payload.get("meta") if isinstance(payload.get("meta"), dict) else {}
    report = meta.get("systemPromptReport") if isinstance(meta.get("systemPromptReport"), dict) else {}
    tools = report.get("tools") if isinstance(report.get("tools"), dict) else {}
    entries = tools.get("entries") if isinstance(tools.get("entries"), list) else []
    out: list[str] = []
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        name = headvoice_direct_router.normalize_tool_name(entry.get("name"))
        if not name or name in seen:
            continue
        seen.add(name)
        out.append(name)
    return out


def extract_agent_text_from_direct_payload(payload: dict[str, Any]) -> str:
    items = payload.get("payloads") if isinstance(payload.get("payloads"), list) else []
    for item in items:
        if not isinstance(item, dict):
            continue
        text = coerce_text(item.get("text"))
        if text:
            return text
    return ""


def mirror_directory(source: pathlib.Path, target: pathlib.Path) -> None:
    if not source.exists() or not source.is_dir():
        return
    target.mkdir(parents=True, exist_ok=True)
    for path in source.rglob("*"):
        rel = path.relative_to(source)
        destination = target / rel
        if path.is_dir():
            destination.mkdir(parents=True, exist_ok=True)
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)


def ensure_backvoice_runtime_bootstrap(workspace: pathlib.Path, policy: dict[str, Any]) -> dict[str, Any]:
    transport = policy.get("transport") if isinstance(policy.get("transport"), dict) else {}
    runtime_root = pathlib.Path(coerce_text(transport.get("runtimeRoot")))
    source_root = pathlib.Path.home() / ".openclaw-fastlane"
    source_config = source_root / "openclaw.json"
    minimal_workspace = pathlib.Path.home() / ".openclaw" / "workspace-fastlane-backvoice"
    runtime_root.mkdir(parents=True, exist_ok=True)
    copied_paths: list[str] = []

    for agent_id in ("backvoice", "main"):
        source_agent = source_root / "agents" / agent_id / "agent"
        target_agent = runtime_root / "agents" / agent_id / "agent"
        if source_agent.exists() and not target_agent.exists():
            mirror_directory(source_agent, target_agent)
            copied_paths.append(str(target_agent))

    source_identity = source_root / "identity" / "device.json"
    target_identity = runtime_root / "identity" / "device.json"
    target_devices = runtime_root / "devices"
    if source_identity.exists() and not (target_devices / "paired.json").exists():
        target_identity.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_identity, target_identity)
        copied_paths.append(str(target_identity))
        source_devices = source_root / "devices"
        if source_devices.exists():
            mirror_directory(source_devices, target_devices)
            copied_paths.append(str(target_devices))

    runtime_config = runtime_root / "openclaw.json"
    if source_config.exists():
        config = read_json(runtime_config if runtime_config.exists() else source_config, {})
        if isinstance(config, dict):
            agents = config.get("agents") if isinstance(config.get("agents"), dict) else {}
            defaults = agents.get("defaults") if isinstance(agents.get("defaults"), dict) else {}
            changed = False
            if defaults:
                desired_workspace = str(minimal_workspace)
                if coerce_text(defaults.get("workspace")) != desired_workspace:
                    defaults["workspace"] = desired_workspace
                    changed = True
                if coerce_text(defaults.get("thinkingDefault")) != "xhigh":
                    defaults["thinkingDefault"] = "xhigh"
                    changed = True
                model_cfg = defaults.get("model") if isinstance(defaults.get("model"), dict) else {}
                if coerce_text(model_cfg.get("primary")) != "openai-codex/gpt-5.4":
                    model_cfg["primary"] = "openai-codex/gpt-5.4"
                    defaults["model"] = model_cfg
                    changed = True
            entries = agents.get("list") if isinstance(agents.get("list"), list) else []
            normalized_entries: list[dict[str, Any]] = []
            for item in entries:
                if not isinstance(item, dict):
                    continue
                updated = dict(item)
                agent_id = coerce_text(updated.get("id") or "")
                desired_agent_dir = str(runtime_root / "agents" / (agent_id or pathlib.Path(coerce_text(updated.get("agentDir"))).name) / "agent")
                if coerce_text(updated.get("agentDir")) != desired_agent_dir:
                    updated["agentDir"] = desired_agent_dir
                    changed = True
                desired_workspace = str(minimal_workspace)
                if coerce_text(updated.get("workspace")) != desired_workspace:
                    updated["workspace"] = desired_workspace
                    changed = True
                if agent_id in {"main", "backvoice"} and coerce_text(updated.get("model")) != "openai-codex/gpt-5.4":
                    updated["model"] = "openai-codex/gpt-5.4"
                    changed = True
                normalized_entries.append(updated)
            agents["list"] = normalized_entries
            config["agents"] = agents
            if changed or not runtime_config.exists():
                write_json(runtime_config, config)
                copied_paths.append(str(runtime_config))
    return {
        "runtimeRoot": str(runtime_root),
        "copiedPaths": copied_paths,
        "bootstrapped": bool(copied_paths),
    }


def request_dir(workspace: pathlib.Path, policy: dict[str, Any] | None = None) -> pathlib.Path:
    active = policy or load_policy(workspace)
    rel = pathlib.Path(str(((active.get("queue") or {}) if isinstance(active.get("queue"), dict) else {}).get("requestsDir") or REQUESTS_REL))
    path = workspace / rel
    path.mkdir(parents=True, exist_ok=True)
    return path


def reply_dir(workspace: pathlib.Path, policy: dict[str, Any] | None = None) -> pathlib.Path:
    active = policy or load_policy(workspace)
    rel = pathlib.Path(str(((active.get("queue") or {}) if isinstance(active.get("queue"), dict) else {}).get("repliesDir") or REPLIES_REL))
    path = workspace / rel
    path.mkdir(parents=True, exist_ok=True)
    return path


def terminal_request_dir(workspace: pathlib.Path, policy: dict[str, Any] | None = None) -> pathlib.Path:
    active = policy or load_policy(workspace)
    rel = pathlib.Path(
        str(
            ((active.get("queue") or {}) if isinstance(active.get("queue"), dict) else {}).get("terminalRequestsDir")
            or TERMINAL_REQUESTS_REL
        )
    )
    path = workspace / rel
    path.mkdir(parents=True, exist_ok=True)
    return path


def request_path(workspace: pathlib.Path, request_id: str, policy: dict[str, Any] | None = None) -> pathlib.Path:
    return request_dir(workspace, policy) / f"{request_id}.json"


def terminal_request_path(workspace: pathlib.Path, request_id: str, policy: dict[str, Any] | None = None) -> pathlib.Path:
    return terminal_request_dir(workspace, policy) / f"{request_id}.json"


def reply_path(workspace: pathlib.Path, request_id: str, policy: dict[str, Any] | None = None) -> pathlib.Path:
    return reply_dir(workspace, policy) / f"{request_id}.json"


def resolve_request_artifact_path(workspace: pathlib.Path, request_id: str, policy: dict[str, Any] | None = None) -> pathlib.Path:
    active_path = request_path(workspace, request_id, policy)
    if active_path.exists():
        return active_path
    return terminal_request_path(workspace, request_id, policy)


def lock_path_for_request(path: pathlib.Path) -> pathlib.Path:
    return path.with_suffix(".lock")


def normalize_state(payload: dict[str, Any] | None, policy: dict[str, Any]) -> dict[str, Any]:
    data = payload if isinstance(payload, dict) else {}
    transport = policy.get("transport") if isinstance(policy.get("transport"), dict) else {}
    queue = policy.get("queue") if isinstance(policy.get("queue"), dict) else {}
    health = coerce_text(data.get("workerHealthClass")).lower()
    if health not in HEALTH_CLASSES:
        health = "worker_down"
    return {
        "kind": coerce_text(data.get("kind")) or WORKER_STATE_KIND,
        "available": bool(data.get("available")) or bool(data),
        "workerPid": coerce_int(data.get("workerPid"), 0),
        "workerRunning": bool(data.get("workerRunning")),
        "workerHealthClass": health,
        "workerReady": bool(data.get("workerReady")),
        "lastStartedAt": coerce_text(data.get("lastStartedAt")),
        "lastHeartbeatAt": coerce_text(data.get("lastHeartbeatAt")),
        "lastRequestId": coerce_text(data.get("lastRequestId")),
        "lastReplyId": coerce_text(data.get("lastReplyId")),
        "currentRequestId": coerce_text(data.get("currentRequestId")),
        "lastFailureCauseClass": coerce_text(data.get("lastFailureCauseClass")),
        "lastFailureReason": normalize_preview(data.get("lastFailureReason"), 220),
        "lastHealthyProviderAuth": data.get("lastHealthyProviderAuth") if isinstance(data.get("lastHealthyProviderAuth"), dict) else {},
        "lastSuccessfulRecoveryAt": coerce_text(data.get("lastSuccessfulRecoveryAt")),
        "providerRef": coerce_text(data.get("providerRef")) or coerce_text(transport.get("providerRef")),
        "providerLabel": coerce_text(data.get("providerLabel")) or coerce_text(transport.get("providerLabel")) or "codex",
        "authProfileRef": coerce_text(data.get("authProfileRef")) or coerce_text(transport.get("authProfileRef")),
        "mainProfileRef": coerce_text(data.get("mainProfileRef")) or coerce_text(transport.get("mainProfile")),
        "backvoiceProfileRef": coerce_text(data.get("backvoiceProfileRef")) or coerce_text(transport.get("backvoiceProfile")),
        "runtimeRoot": coerce_text(data.get("runtimeRoot")) or coerce_text(transport.get("runtimeRoot")),
        "replyTimeoutSeconds": max(1, coerce_int(data.get("replyTimeoutSeconds"), coerce_int(queue.get("replyTimeoutSeconds"), 90))),
        "staleHeartbeatSeconds": max(5, coerce_int(data.get("staleHeartbeatSeconds"), coerce_int(queue.get("staleHeartbeatSeconds"), 45))),
        "queueDepth": max(0, coerce_int(data.get("queueDepth"), 0)),
        "summary": normalize_preview(data.get("summary"), 220),
        "lastUpdatedAt": coerce_text(data.get("lastUpdatedAt")) or now_iso(),
        "statePath": str(STATE_REL).replace("\\", "/"),
        "eventsPath": str(EVENTS_REL).replace("\\", "/"),
        "requestsPath": str(pathlib.Path(str(((policy.get("queue") or {}) if isinstance(policy.get("queue"), dict) else {}).get("requestsDir") or REQUESTS_REL))).replace("\\", "/"),
        "terminalRequestsPath": str(pathlib.Path(str(((policy.get("queue") or {}) if isinstance(policy.get("queue"), dict) else {}).get("terminalRequestsDir") or TERMINAL_REQUESTS_REL))).replace("\\", "/"),
        "repliesPath": str(pathlib.Path(str(((policy.get("queue") or {}) if isinstance(policy.get("queue"), dict) else {}).get("repliesDir") or REPLIES_REL))).replace("\\", "/"),
    }


def load_state(workspace: pathlib.Path, policy: dict[str, Any] | None = None) -> dict[str, Any]:
    active = policy or load_policy(workspace)
    return normalize_state(read_json(workspace / STATE_REL, {}), active)


def write_state(workspace: pathlib.Path, payload: dict[str, Any], policy: dict[str, Any] | None = None) -> dict[str, Any]:
    active = policy or load_policy(workspace)
    merged = load_state(workspace, active)
    merged.update(payload if isinstance(payload, dict) else {})
    merged["lastUpdatedAt"] = now_iso()
    normalized = normalize_state(merged, active)
    write_json(workspace / STATE_REL, normalized)
    return normalized


def append_event(workspace: pathlib.Path, event: dict[str, Any]) -> dict[str, Any]:
    payload = {
        "eventType": coerce_text((event or {}).get("eventType")) or "worker_event",
        "createdAt": coerce_text((event or {}).get("createdAt")) or now_iso(),
        **((event or {}) if isinstance(event, dict) else {}),
    }
    append_jsonl(workspace / EVENTS_REL, payload)
    return payload


def list_request_files(workspace: pathlib.Path, policy: dict[str, Any]) -> list[pathlib.Path]:
    return sorted([path for path in request_dir(workspace, policy).glob("*.json") if path.is_file()], key=lambda item: item.stat().st_mtime)


def prune_terminal_request_archive(workspace: pathlib.Path, policy: dict[str, Any]) -> int:
    queue = (policy.get("queue") or {}) if isinstance(policy.get("queue"), dict) else {}
    retention_days = max(1, coerce_int(queue.get("terminalRetentionDays"), 30))
    max_files = max(100, coerce_int(queue.get("terminalMaxFiles"), 2000))
    cutoff_ts = time.time() - (retention_days * 24 * 60 * 60)
    files = sorted(
        [path for path in terminal_request_dir(workspace, policy).glob("*.json") if path.is_file()],
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    )
    removed = 0
    for index, path in enumerate(files):
        try:
            stat = path.stat()
        except OSError:
            continue
        if index < max_files and stat.st_mtime >= cutoff_ts:
            continue
        try:
            path.unlink()
            removed += 1
        except OSError:
            continue
    return removed


def finalize_request_terminal_status(
    workspace: pathlib.Path,
    request_id: str,
    policy: dict[str, Any],
    **updates: Any,
) -> tuple[dict[str, Any], pathlib.Path]:
    active_path = request_path(workspace, request_id, policy)
    archived_path = terminal_request_path(workspace, request_id, policy)
    payload = read_json(active_path, {})
    payload = payload if isinstance(payload, dict) else {}
    payload.update(updates)
    payload["archivedAt"] = now_iso()
    write_json(archived_path, payload)
    if active_path.exists():
        try:
            active_path.unlink()
        except OSError:
            pass
    prune_terminal_request_archive(workspace, policy)
    return payload, archived_path


def retire_terminal_request_files(workspace: pathlib.Path, policy: dict[str, Any], *, limit: int = 256) -> int:
    moved = 0
    for path in list_request_files(workspace, policy):
        if moved >= max(1, int(limit)):
            break
        payload = read_json(path, {})
        if not isinstance(payload, dict):
            continue
        status = coerce_text(payload.get("status")).lower()
        request_id = coerce_text(payload.get("requestId")) or path.stem
        if status not in {"completed", "failed"} or not request_id:
            continue
        finalize_request_terminal_status(
            workspace,
            request_id,
            policy,
            **payload,
        )
        moved += 1
    return moved


def retire_stale_processing_requests(workspace: pathlib.Path, policy: dict[str, Any], *, limit: int = 64) -> int:
    stale_seconds = max(
        10,
        coerce_int(((policy.get("queue") or {}) if isinstance(policy.get("queue"), dict) else {}).get("staleProcessingSeconds"), 150),
    )
    now_dt = now_utc()
    retired = 0
    for path in list_request_files(workspace, policy):
        if retired >= max(1, int(limit)):
            break
        payload = read_json(path, {})
        if not isinstance(payload, dict):
            continue
        request_id = coerce_text(payload.get("requestId")) or path.stem
        if not request_id or coerce_text(payload.get("status")).lower() != "processing":
            continue
        anchor = parse_iso(payload.get("startedAt")) or parse_iso(payload.get("createdAt"))
        if not anchor:
            continue
        age_seconds = int(max(0, (now_dt - anchor).total_seconds()))
        if age_seconds <= stale_seconds:
            continue
        reason = f"stale processing request retired after {age_seconds}s without a completed reply"
        failure_reply = synthetic_timeout_reply(payload, policy, reason=reason)
        write_json(reply_path(workspace, request_id, policy), failure_reply)
        _archived_payload, archived_path = finalize_request_terminal_status(
            workspace,
            request_id,
            policy,
            status="failed",
            completedAt=now_iso(),
            replyPath=str(reply_path(workspace, request_id, policy).relative_to(workspace)).replace("\\", "/"),
            reason=reason,
            causeClass="stale_reply",
        )
        append_event(
            workspace,
            {
                "eventType": "stale_processing_request_retired",
                "requestId": request_id,
                "reason": reason,
                "ageSeconds": age_seconds,
                "requestPath": str(archived_path.relative_to(workspace)).replace("\\", "/"),
            },
        )
        retired += 1
    return retired


def count_pending_requests(workspace: pathlib.Path, policy: dict[str, Any]) -> int:
    pending = 0
    for path in list_request_files(workspace, policy):
        payload = read_json(path, {})
        status = coerce_text((payload if isinstance(payload, dict) else {}).get("status")).lower()
        if status in {"queued", "processing"}:
            pending += 1
    return pending


def processing_request_stale(workspace: pathlib.Path, policy: dict[str, Any]) -> bool:
    stale_seconds = max(
        10,
        coerce_int(((policy.get("queue") or {}) if isinstance(policy.get("queue"), dict) else {}).get("staleProcessingSeconds"), 150),
    )
    now_dt = now_utc()
    for path in list_request_files(workspace, policy):
        payload = read_json(path, {})
        if coerce_text((payload if isinstance(payload, dict) else {}).get("status")).lower() != "processing":
            continue
        anchor = parse_iso((payload if isinstance(payload, dict) else {}).get("startedAt")) or parse_iso((payload if isinstance(payload, dict) else {}).get("createdAt"))
        if anchor and (now_dt - anchor).total_seconds() > stale_seconds:
            return True
    return False


def build_runtime_state(workspace: pathlib.Path, policy: dict[str, Any] | None = None) -> dict[str, Any]:
    active = policy or load_policy(workspace)
    state = load_state(workspace, active)
    pid = coerce_int(state.get("workerPid"), 0)
    running = process_exists(pid)
    heartbeat_at = parse_iso(state.get("lastHeartbeatAt"))
    stale_heartbeat_seconds = max(5, coerce_int(state.get("staleHeartbeatSeconds"), 45))
    heartbeat_stale = bool(heartbeat_at and (now_utc() - heartbeat_at).total_seconds() > stale_heartbeat_seconds)
    queue_depth = count_pending_requests(workspace, active)
    health = coerce_text(state.get("workerHealthClass")).lower() or "worker_down"
    if processing_request_stale(workspace, active):
        health = "stale_reply"
    elif not running and (pid > 0 or heartbeat_stale or not heartbeat_at):
        health = "worker_down"
    elif health not in HEALTH_CLASSES:
        health = "warming"
    ready = running and not heartbeat_stale and health == "ready"
    if health in {"desktop_absent", "provider_timeout", "auth_expired", "rate_limited", "stale_reply"}:
        summary = normalize_preview(state.get("lastFailureReason"), 220) or f"Backvoice worker last health class is {health}."
    else:
        summary = normalize_preview(state.get("summary"), 220)
        if not summary or (not ready and "ready" in summary.lower()):
            summary = "Backvoice worker is ready." if ready else f"Backvoice worker state is {health or 'worker_down'}."
    normalized = normalize_state(
        {
            **state,
            "available": True,
            "workerRunning": running,
            "workerReady": ready,
            "workerHealthClass": health,
            "queueDepth": queue_depth,
            "summary": summary,
            "lastUpdatedAt": now_iso(),
        },
        active,
    )
    return normalized


def submit_request(
    workspace: pathlib.Path,
    *,
    prompt: str,
    advisory_prompt: str,
    source: str,
    session_key: str,
    turn_id: str,
    turn_mode: str,
    authority_class: str,
    consult_class: str,
    consult_target: str,
    timeout_seconds: int,
    attempt_index: int = 0,
    policy: dict[str, Any] | None = None,
    request_kind: str = "",
    structured_payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    active = policy or load_policy(workspace)
    request_id = f"bw_{uuid.uuid4().hex[:12]}"
    payload = {
        "kind": WORKER_REQUEST_KIND,
        "requestId": request_id,
        "status": "queued",
        "createdAt": now_iso(),
        "prompt": prompt,
        "promptPreview": normalize_preview(prompt, 220),
        "advisoryPrompt": advisory_prompt,
        "source": source,
        "sessionKey": session_key,
        "turnId": turn_id,
        "turnMode": turn_mode,
        "authorityClass": authority_class,
        "consultClass": consult_class,
        "consultTarget": consult_target,
        "timeoutSeconds": max(1, int(timeout_seconds or 90)),
        "attemptIndex": max(0, int(attempt_index or 0)),
        "requestKind": coerce_text(request_kind) or "backvoice_consult",
        "structuredPayload": structured_payload if isinstance(structured_payload, dict) else {},
        "replyPath": str(reply_path(workspace, request_id, active).relative_to(workspace)).replace("\\", "/"),
    }
    write_json(request_path(workspace, request_id, active), payload)
    append_event(
        workspace,
        {
            "eventType": "request_accepted",
            "requestId": request_id,
            "sessionKey": session_key,
            "turnId": turn_id,
            "consultClass": consult_class,
            "consultTarget": consult_target,
            "attemptIndex": max(0, int(attempt_index or 0)),
            "summary": payload["promptPreview"],
        },
    )
    return payload


def wait_for_reply(
    workspace: pathlib.Path,
    request_id: str,
    *,
    timeout_seconds: int,
    policy: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    active = policy or load_policy(workspace)
    target = reply_path(workspace, request_id, active)
    started = time.monotonic()
    poll_ms = max(
        100,
        coerce_int(((active.get("queue") or {}) if isinstance(active.get("queue"), dict) else {}).get("pollMilliseconds"), 750),
    )
    while (time.monotonic() - started) < max(1, int(timeout_seconds)):
        payload = read_json(target, None)
        if isinstance(payload, dict) and coerce_text(payload.get("requestId")) == request_id:
            return payload
        time.sleep(poll_ms / 1000.0)
    return None


def create_request_lock(path: pathlib.Path) -> pathlib.Path | None:
    lock_path = lock_path_for_request(path)
    try:
        fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return None
    os.write(fd, str(os.getpid()).encode("utf-8", errors="replace"))
    os.close(fd)
    return lock_path


def release_request_lock(lock_path: pathlib.Path | None) -> None:
    if lock_path is None:
        return
    try:
        lock_path.unlink()
    except FileNotFoundError:
        return


def parse_json_output(raw: str) -> dict[str, Any] | None:
    text = coerce_text(raw)
    if not text:
        return None
    candidates = [text, *reversed([line.strip() for line in text.splitlines() if line.strip()])]
    for candidate in candidates:
        if not candidate.startswith("{"):
            continue
        try:
            parsed = json.loads(candidate)
        except Exception:
            continue
        if isinstance(parsed, dict):
            return parsed
    decoder = json.JSONDecoder()
    for index, ch in enumerate(text):
        if ch != "{":
            continue
        try:
            parsed, _end = decoder.raw_decode(text[index:])
        except Exception:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def first_meaningful_line(text: str) -> str:
    for line in str(text or "").splitlines():
        item = line.strip()
        if item:
            return item
    return ""


def classify_health(status: str, cause_class: str) -> str:
    if status == "PASS":
        return "ready"
    mapping = {
        "provider_timeout": "provider_timeout",
        "auth_expired": "auth_expired",
        "rate_limited": "rate_limited",
        "desktop_absent": "desktop_absent",
        "stale_reply": "stale_reply",
    }
    return mapping.get(cause_class, "worker_down")


def run_transport_command(
    workspace: pathlib.Path,
    request: dict[str, Any],
    policy: dict[str, Any],
) -> tuple[bool, int, str, str, int]:
    transport = policy.get("transport") if isinstance(policy.get("transport"), dict) else {}
    transport_mode = coerce_text(transport.get("mode")).lower() or "direct_agent"
    if transport_mode == "direct_agent":
        openclaw_argv = resolve_openclaw_cli_command(coerce_text(transport.get("openclawCmd")) or "openclaw.cmd")
        policy_path = workspace / pathlib.Path(coerce_text(transport.get("policyPathRel")) or str(HEADVOICE_POLICY_REL))
        policy_payload, _, _ = headvoice_direct_router.load_policy_payload(policy_path)
        policy_ok, policy_errors, policy_details = headvoice_direct_router.validate_policy(
            policy_payload,
            main_profile=coerce_text(transport.get("mainProfile")) or "fastlane",
            backvoice_profile=coerce_text(transport.get("backvoiceProfile")) or "fastlane-backvoice",
            main_agent=coerce_text(transport.get("mainAgent")) or "main",
            backvoice_agent=coerce_text(transport.get("backvoiceAgent")) or "backvoice",
            allow_auth_profile_match=bool(transport.get("allowAuthProfileMatch")),
        )
        if not policy_ok:
            return False, 2, "", "; ".join(policy_errors[:8]), 0
        try:
            auth_split, agents_error = headvoice_direct_router.build_cross_profile_auth_split_status(
                openclaw_argv=openclaw_argv,
                main_profile=coerce_text(transport.get("mainProfile")) or "fastlane",
                backvoice_profile=coerce_text(transport.get("backvoiceProfile")) or "fastlane-backvoice",
                cwd=workspace,
                timeout=15,
                main_agent=coerce_text(transport.get("mainAgent")) or "main",
                backvoice_agent=coerce_text(transport.get("backvoiceAgent")) or "backvoice",
                provider=str(policy_details.get("authProvider") or "openai-codex"),
            )
            if agents_error:
                return False, 2, "", agents_error, 0
            if bool(policy_details.get("requireSeparateAuthProfile", True)) and not bool(auth_split.get("ok")):
                return False, 2, "", "auth split violation: main and backvoice must use different auth profiles", 0
        except Exception as err:
            return False, -2, "", str(err), 0
        command = [
            *openclaw_argv,
            "--profile",
            coerce_text(transport.get("backvoiceProfile")) or "fastlane-backvoice",
            "agent",
        ]
        if bool(transport.get("localOnly", False)):
            command.append("--local")
        command.extend(
            [
            "--agent",
            coerce_text(transport.get("backvoiceAgent")) or "backvoice",
            "--session-id",
            coerce_text(request.get("sessionId")) or coerce_text(request.get("requestId")) or coerce_text(transport.get("sessionId")) or "me-anna-backvoice-worker",
            "--message",
            coerce_text(request.get("advisoryPrompt")),
            "--thinking",
            enforce_reasoning_floor(request.get("thinkingLevel"), transport.get("thinkingLevel")),
            "--timeout",
            str(max(15, coerce_int(request.get("timeoutSeconds"), 30))),
            "--json",
            ]
        )
        started = time.perf_counter()
        try:
            transport_env = backvoice_gateway.build_client_env(
                coerce_text(transport.get("backvoiceProfile")) or "fastlane-backvoice"
            )
            proc = subprocess.run(
                command,
                cwd=str(workspace),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=transport_env,
                timeout=max(30, coerce_int(request.get("timeoutSeconds"), 30) + 35),
                check=False,
                **windows_no_window_kwargs(),
            )
            latency_ms = int((time.perf_counter() - started) * 1000)
            return proc.returncode == 0, proc.returncode, proc.stdout, proc.stderr, latency_ms
        except subprocess.TimeoutExpired as err:
            latency_ms = int((time.perf_counter() - started) * 1000)
            return False, -1, str(err.stdout or ""), f"timeout: {err}", latency_ms
        except Exception as err:
            latency_ms = int((time.perf_counter() - started) * 1000)
            return False, -2, "", str(err), latency_ms
    script_rel = pathlib.Path(coerce_text(transport.get("commandScriptRel")) or str(HEADVOICE_QUERY_REL))
    script = workspace / script_rel
    if not script.exists():
        return False, 2, "", f"transport script missing: {script_rel.as_posix()}", 0
    command = [
        sys.executable,
        str(script),
        "--workspace",
        str(workspace),
        "--question",
        coerce_text(request.get("advisoryPrompt")),
        "--source",
        coerce_text(request.get("source")) or "backvoice-worker",
        "--main-profile",
        coerce_text(transport.get("mainProfile")) or "fastlane",
        "--backvoice-profile",
        coerce_text(transport.get("backvoiceProfile")) or "fastlane-backvoice",
        "--main-agent",
        coerce_text(transport.get("mainAgent")) or "main",
        "--backvoice-agent",
        coerce_text(transport.get("backvoiceAgent")) or "backvoice",
        "--session-id",
        coerce_text(transport.get("sessionId")) or "me-anna-backvoice-worker",
        "--router-timeout",
        str(max(30, coerce_int(request.get("timeoutSeconds"), 90))),
    ]
    policy_path_rel = pathlib.Path(coerce_text(transport.get("policyPathRel")) or str(HEADVOICE_POLICY_REL))
    policy_path = workspace / policy_path_rel
    if policy_path.exists():
        command.extend(["--policy-path", str(policy_path)])
    if bool(transport.get("allowAuthProfileMatch")):
        command.append("--allow-auth-profile-match")
    started = time.perf_counter()
    timeout_seconds = max(45, coerce_int(request.get("timeoutSeconds"), 90) + 20)
    try:
        proc = subprocess.run(
            command,
            cwd=str(workspace),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
            check=False,
            **windows_no_window_kwargs(),
        )
        latency_ms = int((time.perf_counter() - started) * 1000)
        return proc.returncode == 0, proc.returncode, proc.stdout, proc.stderr, latency_ms
    except subprocess.TimeoutExpired as err:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return False, -1, str(err.stdout or ""), f"timeout: {err}", latency_ms
    except Exception as err:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return False, -2, "", str(err), latency_ms


def dispatch_request(
    workspace: pathlib.Path,
    request: dict[str, Any],
    policy: dict[str, Any],
) -> dict[str, Any]:
    bootstrap = ensure_backvoice_runtime_bootstrap(workspace, policy)
    ok, code, stdout, stderr, latency_ms = run_transport_command(workspace, request, policy)
    transport = policy.get("transport") if isinstance(policy.get("transport"), dict) else {}
    transport_mode = coerce_text(transport.get("mode")).lower() or "direct_agent"
    parsed = parse_json_output(stdout) or parse_json_output(stderr) or {}
    if transport_mode == "direct_agent":
        policy_path = workspace / pathlib.Path(coerce_text(transport.get("policyPathRel")) or str(HEADVOICE_POLICY_REL))
        policy_payload, _, _ = headvoice_direct_router.load_policy_payload(policy_path)
        _, _, policy_details = headvoice_direct_router.validate_policy(
            policy_payload,
            main_profile=coerce_text(transport.get("mainProfile")) or "fastlane",
            backvoice_profile=coerce_text(transport.get("backvoiceProfile")) or "fastlane-backvoice",
            main_agent=coerce_text(transport.get("mainAgent")) or "main",
            backvoice_agent=coerce_text(transport.get("backvoiceAgent")) or "backvoice",
            allow_auth_profile_match=bool(transport.get("allowAuthProfileMatch")),
        )
        raw_status = coerce_text(parsed.get("status")).upper()
        advisory_text = normalize_preview(extract_agent_text_from_direct_payload(parsed), 220)
        provider_message = normalize_preview(
            parsed.get("error") or parsed.get("reason") or first_meaningful_line(stderr or stdout),
            220,
        )
        if raw_status not in {"FAIL", "RETRY"}:
            if not advisory_text:
                advisory_text = normalize_preview(stdout, 220)
            if not advisory_text:
                advisory_text = normalize_preview(stderr, 220)
            if not provider_message:
                provider_message = normalize_preview(first_meaningful_line(stderr or stdout), 220)
        if not ok and not advisory_text:
            cause_class = infer_cause_class(stderr, stdout)
            health_class = classify_health("FAIL", cause_class)
            artifact_paths = dedupe_strings([path.replace("\\", "/") for path in bootstrap.get("copiedPaths", [])] if isinstance(bootstrap.get("copiedPaths"), list) else [], max_items=12)
            return {
                "kind": WORKER_REPLY_KIND,
                "requestId": coerce_text(request.get("requestId")),
                "createdAt": now_iso(),
                "completedAt": now_iso(),
                "status": "FAIL",
                "available": False,
                "workerHealthClass": health_class,
                "causeClass": cause_class,
                "summary": provider_message or "backvoice direct agent failed before returning advisory output",
                "reason": provider_message or "backvoice direct agent failed before returning advisory output",
                "nextAction": "retry the bounded consult after backvoice recovers",
                "confidence": 0.0,
                "latencyMs": latency_ms,
                "retryAfterSeconds": infer_retry_after_seconds(stderr, stdout),
                "providerRef": coerce_text(transport.get("providerRef")) or "openai-codex",
                "providerLabel": coerce_text(transport.get("providerLabel")) or "codex",
                "authProfileRef": coerce_text(transport.get("authProfileRef")),
                "mainProfileRef": coerce_text(transport.get("mainProfile")),
                "backvoiceProfileRef": coerce_text(transport.get("backvoiceProfile")),
                "runtimeRoot": coerce_text(transport.get("runtimeRoot")),
                "artifactPaths": artifact_paths,
                "evidencePaths": artifact_paths,
                "requestKind": coerce_text(request.get("requestKind")),
                "structuredPayload": request.get("structuredPayload") if isinstance(request.get("structuredPayload"), dict) else {},
                "advisoryText": "",
                "toolContract": {},
                "visibleTools": [],
                "router": parsed if isinstance(parsed, dict) else {},
                "headvoiceLatest": {},
            }
        visible_tools = extract_visible_tools_from_direct_payload(parsed if isinstance(parsed, dict) else {})
        structured_payload = request.get("structuredPayload") if isinstance(request.get("structuredPayload"), dict) else {}
        if coerce_text(request.get("requestKind")) == "backvoice_internal_advisory" and isinstance(parsed, dict):
            structured_payload = parsed
        tool_contract = headvoice_direct_router.evaluate_tool_contract(
            visible_tools=visible_tools,
            allow_read_tools=list(policy_details.get("allowReadTools") or []),
            deny_write_tools=list(policy_details.get("denyWriteTools") or []),
            strict_allowlist=bool(policy_details.get("strictAllowlist", True)),
            require_tool_visibility=bool(policy_details.get("requireToolVisibility", True)),
        )
        tool_contract_ok = bool(tool_contract.get("ok"))
        if advisory_text and not parsed:
            tool_contract_ok = True
        if (
            advisory_text
            and not tool_contract_ok
            and bool(tool_contract.get("missingVisibility"))
            and not list(tool_contract.get("forbiddenVisible") or [])
            and not list(tool_contract.get("unexpectedVisible") or [])
        ):
            tool_contract_ok = True
        status = "PASS" if advisory_text and tool_contract_ok else "FAIL" if not advisory_text else "RETRY"
        cause_class = "" if status == "PASS" else infer_cause_class(parsed.get("error"), parsed.get("reason"), stderr, stdout, advisory_text)
        if not tool_contract_ok:
            cause_class = "unknown"
            provider_message = "backvoice tool contract violation"
            status = "FAIL"
        elif status == "PASS":
            provider_message = advisory_text
        health_class = classify_health(status, cause_class)
        artifact_paths = dedupe_strings([path.replace("\\", "/") for path in bootstrap.get("copiedPaths", [])] if isinstance(bootstrap.get("copiedPaths"), list) else [], max_items=12)
        return {
            "kind": WORKER_REPLY_KIND,
            "requestId": coerce_text(request.get("requestId")),
            "createdAt": now_iso(),
            "completedAt": now_iso(),
            "status": status,
            "available": status == "PASS",
            "workerHealthClass": health_class,
            "causeClass": cause_class,
            "summary": advisory_text or provider_message or "backvoice direct agent returned no advisory text",
            "reason": provider_message or advisory_text,
            "nextAction": "retry the bounded consult after backvoice recovers" if status != "PASS" else "",
            "confidence": 0.0,
            "latencyMs": latency_ms,
            "retryAfterSeconds": infer_retry_after_seconds(stderr, stdout),
            "providerRef": coerce_text(transport.get("providerRef")) or "openai-codex",
            "providerLabel": coerce_text(transport.get("providerLabel")) or "codex",
            "authProfileRef": coerce_text(transport.get("authProfileRef")),
            "mainProfileRef": coerce_text(transport.get("mainProfile")),
            "backvoiceProfileRef": coerce_text(transport.get("backvoiceProfile")),
            "runtimeRoot": coerce_text(transport.get("runtimeRoot")),
            "artifactPaths": artifact_paths,
            "evidencePaths": artifact_paths,
            "requestKind": coerce_text(request.get("requestKind")),
            "structuredPayload": structured_payload,
            "advisoryText": advisory_text,
            "toolContract": tool_contract,
            "visibleTools": visible_tools,
            "router": parsed if isinstance(parsed, dict) else {},
            "headvoiceLatest": {},
        }
    router = parsed.get("router") if isinstance(parsed.get("router"), dict) else {}
    raw_status = coerce_text(parsed.get("status")).upper()
    emitted_id = coerce_text(router.get("emittedId") or parsed.get("emittedId"))
    latest_payload = read_json(workspace / HEADVOICE_LATEST_REL, {})
    latest_payload = latest_payload if isinstance(latest_payload, dict) else {}
    latest_id = coerce_text(latest_payload.get("id"))
    if raw_status == "PASS" and emitted_id and latest_id and emitted_id != latest_id:
        raw_status = "FAIL"
        parsed["error"] = f"stale reply: emitted id {emitted_id} did not match latest headvoice id {latest_id}"
    answer_lines = latest_payload.get("answer") if isinstance(latest_payload.get("answer"), list) else []
    answer_summary = normalize_preview(" ".join([coerce_text(item) for item in answer_lines]), 220)
    advisory_text_raw = (workspace / HEADVOICE_TEXT_REL).read_text(encoding="utf-8", errors="replace") if (workspace / HEADVOICE_TEXT_REL).exists() else ""
    advisory_text = normalize_preview(advisory_text_raw, 220)
    recommendation = normalize_preview(latest_payload.get("recommendation"), 180)
    summary = answer_summary or advisory_text or normalize_preview(parsed.get("error") or first_meaningful_line(stderr or stdout) or f"backvoice worker {raw_status.lower() or code}", 220)
    provider_message = normalize_preview(parsed.get("providerMessage") or parsed.get("error") or first_meaningful_line(stderr or stdout), 220)
    retry_after_seconds = max(coerce_int(parsed.get("retryAfterSeconds")), infer_retry_after_seconds(parsed.get("error"), stderr, stdout, summary))
    cause_class = coerce_text(parsed.get("causeHint")) or infer_cause_class(parsed.get("error"), stderr, stdout, summary)
    status = "PASS" if raw_status == "PASS" and summary else "RETRY" if raw_status == "RETRY" else "FAIL" if raw_status == "FAIL" or not ok else "RETRY"
    health_class = classify_health(status, cause_class)
    transport = policy.get("transport") if isinstance(policy.get("transport"), dict) else {}
    provider_label = coerce_text(transport.get("providerLabel")) or "codex"
    provider_ref = coerce_text(transport.get("providerRef")) or provider_label
    artifact_paths = dedupe_strings(
        [
            *([path.replace("\\", "/") for path in bootstrap.get("copiedPaths", [])] if isinstance(bootstrap.get("copiedPaths"), list) else []),
            str(HEADVOICE_TEXT_REL).replace("\\", "/") if advisory_text else "",
            str(HEADVOICE_CONVERSATION_REL).replace("\\", "/") if (workspace / HEADVOICE_CONVERSATION_REL).exists() else "",
            str(HEADVOICE_LATEST_REL).replace("\\", "/") if latest_payload else "",
            coerce_text(router.get("toolContractAuditPath")),
            coerce_text(router.get("routerLogPath")),
        ],
        max_items=12,
    )
    structured_payload = request.get("structuredPayload") if isinstance(request.get("structuredPayload"), dict) else {}
    if coerce_text(request.get("requestKind")) == "backvoice_internal_advisory" and isinstance(parsed, dict):
        structured_payload = parsed
    return {
        "kind": WORKER_REPLY_KIND,
        "requestId": coerce_text(request.get("requestId")),
        "createdAt": now_iso(),
        "completedAt": now_iso(),
        "status": status,
        "available": status == "PASS",
        "workerHealthClass": health_class,
        "causeClass": cause_class,
        "summary": summary,
        "reason": provider_message or summary,
        "nextAction": recommendation or "retry the core consult after backvoice recovers",
        "confidence": float(latest_payload.get("confidence") or 0.0),
        "latencyMs": latency_ms,
        "retryAfterSeconds": retry_after_seconds,
        "providerRef": provider_ref,
        "providerLabel": provider_label,
        "authProfileRef": coerce_text(transport.get("authProfileRef")),
        "mainProfileRef": coerce_text(transport.get("mainProfile")),
        "backvoiceProfileRef": coerce_text(transport.get("backvoiceProfile")),
        "runtimeRoot": coerce_text(transport.get("runtimeRoot")),
        "artifactPaths": artifact_paths,
        "evidencePaths": artifact_paths,
        "requestKind": coerce_text(request.get("requestKind")),
        "structuredPayload": structured_payload,
        "advisoryText": advisory_text_raw,
        "router": parsed,
        "headvoiceLatest": latest_payload,
    }


def synthetic_timeout_reply(
    request: dict[str, Any],
    policy: dict[str, Any],
    *,
    reason: str,
) -> dict[str, Any]:
    transport = policy.get("transport") if isinstance(policy.get("transport"), dict) else {}
    provider_label = coerce_text(transport.get("providerLabel")) or "codex"
    provider_ref = coerce_text(transport.get("providerRef")) or provider_label
    cause_class = infer_cause_class(reason) or "worker_down"
    health_class = classify_health("FAIL", cause_class)
    return {
        "kind": WORKER_REPLY_KIND,
        "requestId": coerce_text(request.get("requestId")),
        "createdAt": now_iso(),
        "completedAt": now_iso(),
        "status": "FAIL",
        "available": False,
        "workerHealthClass": health_class,
        "causeClass": cause_class,
        "summary": normalize_preview(reason, 220) or "backvoice worker did not produce a reply",
        "reason": normalize_preview(reason, 220) or "backvoice worker did not produce a reply",
        "nextAction": "retry the core consult after backvoice recovers",
        "confidence": 0.0,
        "latencyMs": 0,
        "retryAfterSeconds": 0,
        "providerRef": provider_ref,
        "providerLabel": provider_label,
        "authProfileRef": coerce_text(transport.get("authProfileRef")),
        "mainProfileRef": coerce_text(transport.get("mainProfile")),
        "backvoiceProfileRef": coerce_text(transport.get("backvoiceProfile")),
        "runtimeRoot": coerce_text(transport.get("runtimeRoot")),
        "artifactPaths": [],
        "evidencePaths": [],
        "requestKind": coerce_text(request.get("requestKind")),
        "structuredPayload": request.get("structuredPayload") if isinstance(request.get("structuredPayload"), dict) else {},
        "advisoryText": "",
        "router": {},
        "headvoiceLatest": {},
    }


def update_request_status(path: pathlib.Path, **updates: Any) -> dict[str, Any]:
    payload = read_json(path, {})
    payload = payload if isinstance(payload, dict) else {}
    payload.update(updates)
    write_json(path, payload)
    return payload


def process_pending_request_once(
    workspace: pathlib.Path,
    policy: dict[str, Any] | None = None,
    *,
    dispatcher: Callable[[pathlib.Path, dict[str, Any], dict[str, Any]], dict[str, Any]] | None = None,
) -> dict[str, Any] | None:
    active = policy or load_policy(workspace)
    for path in list_request_files(workspace, active):
        request = read_json(path, {})
        if not isinstance(request, dict):
            continue
        if coerce_text(request.get("status")).lower() not in {"", "queued"}:
            continue
        lock_path = create_request_lock(path)
        if lock_path is None:
            continue
        try:
            request = update_request_status(path, status="processing", startedAt=now_iso(), workerPid=os.getpid())
            request_id = coerce_text(request.get("requestId"))
            write_state(
                workspace,
                {
                    "available": True,
                    "workerPid": os.getpid(),
                    "workerRunning": True,
                    "workerHealthClass": "warming",
                    "currentRequestId": request_id,
                    "lastRequestId": request_id,
                    "lastHeartbeatAt": now_iso(),
                    "summary": f"Backvoice worker is processing {request_id}.",
                },
                active,
            )
            append_event(workspace, {"eventType": "provider_attempt_started", "requestId": request_id})
            dispatch = (dispatcher or dispatch_request)(workspace, request, active)
            write_json(reply_path(workspace, request_id, active), dispatch)
            _finalized_request, archived_request_path = finalize_request_terminal_status(
                workspace,
                request_id,
                active,
                status="completed" if bool(dispatch.get("available")) else "failed",
                completedAt=now_iso(),
                replyPath=str(reply_path(workspace, request_id, active).relative_to(workspace)).replace("\\", "/"),
            )
            if bool(dispatch.get("available")):
                append_event(
                    workspace,
                    {
                        "eventType": "reply_written",
                        "requestId": request_id,
                        "status": dispatch.get("status"),
                        "summary": dispatch.get("summary"),
                        "requestPath": str(archived_request_path.relative_to(workspace)).replace("\\", "/"),
                    },
                )
            else:
                append_event(
                    workspace,
                    {
                        "eventType": "provider_attempt_failed",
                        "requestId": request_id,
                        "status": dispatch.get("status"),
                        "reason": dispatch.get("reason"),
                        "causeClass": dispatch.get("causeClass"),
                        "requestPath": str(archived_request_path.relative_to(workspace)).replace("\\", "/"),
                    },
                )
            previous = load_state(workspace, active)
            recovered = coerce_text(previous.get("workerHealthClass")) in {"desktop_absent", "provider_timeout", "auth_expired", "rate_limited", "stale_reply", "worker_down"} and bool(dispatch.get("available"))
            write_state(
                workspace,
                {
                    "available": True,
                    "workerPid": os.getpid(),
                    "workerRunning": True,
                    "workerHealthClass": coerce_text(dispatch.get("workerHealthClass")) or "ready",
                    "workerReady": bool(dispatch.get("available")),
                    "currentRequestId": "",
                    "lastRequestId": request_id,
                    "lastReplyId": request_id,
                    "lastHeartbeatAt": now_iso(),
                    "lastFailureCauseClass": "" if bool(dispatch.get("available")) else coerce_text(dispatch.get("causeClass")),
                    "lastFailureReason": "" if bool(dispatch.get("available")) else coerce_text(dispatch.get("reason")),
                    "summary": normalize_preview(dispatch.get("summary") if bool(dispatch.get("available")) else dispatch.get("reason"), 220),
                    "lastHealthyProviderAuth": (
                        {
                            "providerRef": coerce_text(dispatch.get("providerRef")),
                            "authProfileRef": coerce_text(dispatch.get("authProfileRef")),
                            "at": now_iso(),
                        }
                        if bool(dispatch.get("available"))
                        else previous.get("lastHealthyProviderAuth") if isinstance(previous.get("lastHealthyProviderAuth"), dict) else {}
                    ),
                    "lastSuccessfulRecoveryAt": now_iso() if recovered else coerce_text(previous.get("lastSuccessfulRecoveryAt")),
                    "queueDepth": count_pending_requests(workspace, active),
                },
                active,
            )
            if recovered:
                append_event(workspace, {"eventType": "worker_recovered", "requestId": request_id, "summary": dispatch.get("summary")})
            return dispatch
        finally:
            release_request_lock(lock_path)
    return None


def heartbeat(workspace: pathlib.Path, policy: dict[str, Any] | None = None) -> dict[str, Any]:
    active = policy or load_policy(workspace)
    retired_stale_processing = retire_stale_processing_requests(workspace, active, limit=128)
    retired_terminal = retire_terminal_request_files(workspace, active, limit=512)
    current = build_runtime_state(workspace, active)
    health = coerce_text(current.get("workerHealthClass")) or "warming"
    if health not in {"desktop_absent", "provider_timeout", "auth_expired", "rate_limited", "stale_reply"}:
        health = "ready" if bool(current.get("workerRunning")) else "warming"
    summary = (
        normalize_preview(current.get("lastFailureReason"), 220) or f"Backvoice worker last health class is {health}."
        if health in {"desktop_absent", "provider_timeout", "auth_expired", "rate_limited", "stale_reply"}
        else "Backvoice worker is ready." if health == "ready" else "Backvoice worker is warming."
    )
    if retired_stale_processing > 0:
        summary = normalize_preview(f"{summary} Retired {retired_stale_processing} stale processing request(s).", 220)
    if retired_terminal > 0:
        summary = normalize_preview(f"{summary} Retired {retired_terminal} terminal request artifact(s) from the active queue.", 220)
    written = write_state(
        workspace,
        {
            "available": True,
            "workerPid": os.getpid(),
            "workerRunning": True,
            "workerHealthClass": health,
            "workerReady": health == "ready",
            "lastStartedAt": coerce_text(current.get("lastStartedAt")) or now_iso(),
            "lastHeartbeatAt": now_iso(),
            "queueDepth": count_pending_requests(workspace, active),
            "summary": summary,
        },
        active,
    )
    append_event(
        workspace,
        {
            "eventType": "worker_heartbeat_pass",
            "workerHealthClass": written.get("workerHealthClass"),
            "retiredStaleProcessingRequests": retired_stale_processing,
            "retiredTerminalRequests": retired_terminal,
        },
    )
    return written


def run_loop(workspace: pathlib.Path, *, once: bool, heartbeat_only: bool) -> int:
    policy = load_policy(workspace)
    if not acquire_process_lock(workspace):
        append_event(
            workspace,
            {
                "eventType": "worker_singleton_skip",
                "workerPid": os.getpid(),
                "summary": "Backvoice worker singleton already active; duplicate worker exited before startup.",
            },
        )
        return 0
    try:
        retire_stale_processing_requests(workspace, policy, limit=2048)
        retire_terminal_request_files(workspace, policy, limit=2048)
        write_state(
            workspace,
            {
                "available": True,
                "workerPid": os.getpid(),
                "workerRunning": True,
                "workerHealthClass": "warming",
                "workerReady": False,
                "lastStartedAt": now_iso(),
                "lastHeartbeatAt": now_iso(),
                "summary": "Backvoice worker is starting.",
            },
            policy,
        )
        append_event(workspace, {"eventType": "worker_started", "workerPid": os.getpid()})
        if heartbeat_only:
            heartbeat(workspace, policy)
            return 0
        poll_ms = max(
            100,
            coerce_int(((policy.get("queue") or {}) if isinstance(policy.get("queue"), dict) else {}).get("pollMilliseconds"), 750),
        )
        heartbeat_interval = max(
            5,
            coerce_int(((policy.get("worker") or {}) if isinstance(policy.get("worker"), dict) else {}).get("heartbeatIntervalSeconds"), 10),
        )
        last_heartbeat = 0.0
        while True:
            processed = process_pending_request_once(workspace, policy)
            now_monotonic = time.monotonic()
            if now_monotonic - last_heartbeat >= heartbeat_interval:
                heartbeat(workspace, policy)
                last_heartbeat = now_monotonic
            if once:
                break
            if processed is None:
                time.sleep(poll_ms / 1000.0)
        return 0
    finally:
        release_process_lock(workspace, expected_pid=os.getpid())


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Persistent backvoice worker")
    parser.add_argument("--workspace", default=str(WORKSPACE_DEFAULT))
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--heartbeat-only", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    return run_loop(workspace, once=bool(args.once), heartbeat_only=bool(args.heartbeat_only))


if __name__ == "__main__":
    raise SystemExit(main())
