#!/usr/bin/env python3
"""Detect when the distinct DREAMER lane should emit a headvoice artifact."""

from __future__ import annotations

import argparse
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import me_anna_headvoice_queries

IGNORED_USER_PREVIEW_PREFIXES = (
    "accessed memory (auto):",
    "session continuity (auto):",
    "operational policies (auto):",
    "recent prompts:",
    "recent touched paths:",
    "frequent recall paths:",
    "recent error signatures:",
    "recent policy transitions:",
    "recent operational episodes:",
)

MODE_PLAN = "PLAN"
SURFACE_MAIN = "main"
SURFACE_INTERNAL_VOICE = "internal_voice"
THREAD_INTERNAL_VOICE = "internal_voice"


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_iso(value: Any) -> datetime | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def normalize_mode(value: Any, *, default: str = MODE_PLAN) -> str:
    raw = str(value or "").strip().upper()
    if raw == MODE_PLAN:
        return MODE_PLAN
    if raw == "EXECUTE":
        return "EXECUTE"
    return normalize_mode(default, default=MODE_PLAN) if default != MODE_PLAN else MODE_PLAN


def normalize_slug(value: Any, fallback: str) -> str:
    text = str(value or "").strip().lower()
    if not text:
        return fallback
    allowed = [ch if ch.isalnum() or ch in {"_", "-"} else "_" for ch in text]
    cleaned = "".join(allowed).strip("_")
    return cleaned or fallback


def dedupe_strings(values: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for raw in values:
        item = str(raw or "").strip()
        if not item or item in seen:
            continue
        seen.add(item)
        out.append(item)
    return out


def load_json(path: Path, default: dict[str, Any] | None = None) -> dict[str, Any]:
    if not path.exists():
        return dict(default or {})
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return dict(default or {})
    return dict(data) if isinstance(data, dict) else dict(default or {})


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def ensure_file(path: Path) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("", encoding="utf-8")


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def read_jsonl(path: Path, max_lines: int = 0) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    try:
        lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except Exception:
        return []
    if max_lines > 0:
        lines = lines[-max_lines:]
    rows: list[dict[str, Any]] = []
    for line in lines:
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def resolve_main_session_file(profile: str, session_key: str, state_root_override: str = "") -> tuple[str, Path | None]:
    if str(state_root_override or "").strip():
        state_root = Path(state_root_override).expanduser()
    else:
        state_root = Path.home() / f".openclaw-{profile}"
    sessions_dir = state_root / "agents" / "main" / "sessions"
    sessions_index = sessions_dir / "sessions.json"
    index = load_json(sessions_index)
    entry = index.get(session_key)
    if isinstance(entry, dict):
        session_id = str(entry.get("sessionId") or "").strip()
        if session_id:
            path = sessions_dir / f"{session_id}.jsonl"
            if path.exists():
                return session_id, path
    return "", None


def extract_message_text(message: dict[str, Any]) -> str:
    content = message.get("content")
    if not isinstance(content, list):
        return ""
    for part in content:
        if not isinstance(part, dict):
            continue
        if str(part.get("type") or "") != "text":
            continue
        text = str(part.get("text") or "").strip()
        if text:
            return text
    return ""


def latest_role_message(session_file: Path, role: str) -> dict[str, Any]:
    latest = {
        "timestamp": "",
        "epochMs": 0,
        "messageId": "",
        "text": "",
    }
    if not session_file.exists():
        return latest

    try:
        lines = session_file.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except Exception:
        return latest

    for line in lines:
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(row, dict):
            continue
        if str(row.get("type") or "") != "message":
            continue
        message = row.get("message")
        if not isinstance(message, dict):
            continue
        if str(message.get("role") or "") != role:
            continue
        text = extract_message_text(message)
        ts = parse_iso(row.get("timestamp"))
        if ts is None:
            continue
        epoch_ms = int(ts.timestamp() * 1000)
        if epoch_ms <= safe_int(latest.get("epochMs"), 0):
            continue
        latest = {
            "timestamp": to_iso(ts),
            "epochMs": epoch_ms,
            "messageId": str(row.get("id") or ""),
            "text": text,
        }
    return latest


def normalize_preview(text: str, max_chars: int = 180) -> str:
    normalized = " ".join(str(text or "").split()).strip()
    if len(normalized) <= max_chars:
        return normalized
    return normalized[: max(0, max_chars - 3)] + "..."


def should_ignore_user_preview(text: str) -> bool:
    normalized = normalize_preview(text, max_chars=800)
    if not normalized:
        return True
    lowered = normalized.lower()
    if lowered.startswith("system:"):
        return True
    return any(lowered.startswith(prefix) for prefix in IGNORED_USER_PREVIEW_PREFIXES)


def sanitized_user_preview(text: str, max_chars: int = 180) -> str:
    if should_ignore_user_preview(text):
        return ""
    return normalize_preview(text, max_chars=max_chars)


def extract_user_intent(text: str, max_chars: int = 260) -> str:
    raw = str(text or "")
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    if not lines:
        return ""

    # Prefer explicit source-prefixed message lines, e.g.
    # [Telegram ...] <actual user message>
    for line in reversed(lines):
        lowered = line.lower()
        if lowered.startswith("[message_id:"):
            continue
        match = re.match(r"^\[[^\]]+\]\s*(.*)$", line)
        if not match:
            continue
        payload = str(match.group(1) or "").strip()
        payload = re.sub(r"\s*\[message_id:[^\]]+\]\s*$", "", payload, flags=re.IGNORECASE).strip()
        if payload:
            return normalize_preview(payload, max_chars=max_chars)

    if not should_ignore_user_preview(raw):
        return normalize_preview(raw, max_chars=max_chars)

    # Fallback: pick latest non-system/non-bullet line.
    for line in reversed(lines):
        lowered = line.lower()
        if lowered.startswith("system:"):
            continue
        if lowered.startswith("-"):
            continue
        if lowered.endswith("(auto):"):
            continue
        if lowered.startswith("[message_id:"):
            continue
        if line:
            return normalize_preview(line, max_chars=max_chars)

    return ""


def recent_role_messages(session_file: Path | None, *, max_items: int = 6, max_chars: int = 220) -> list[dict[str, Any]]:
    if session_file is None or not session_file.exists():
        return []

    try:
        lines = session_file.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except Exception:
        return []

    rows: list[dict[str, Any]] = []
    for line in lines:
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(row, dict):
            continue
        if str(row.get("type") or "") != "message":
            continue
        message = row.get("message")
        if not isinstance(message, dict):
            continue
        role = str(message.get("role") or "").strip().lower()
        if role not in {"user", "assistant"}:
            continue
        text = extract_message_text(message)
        if not text:
            continue
        rows.append(
            {
                "timestamp": str(row.get("timestamp") or ""),
                "role": role,
                "text": normalize_preview(text, max_chars=max_chars),
            }
        )

    if max_items <= 0:
        return rows
    return rows[-max_items:]


def latest_error_signatures(path: Path, *, max_lines: int = 400, max_items: int = 5) -> list[dict[str, Any]]:
    rows = read_jsonl(path, max_lines=max_lines)
    out: list[dict[str, Any]] = []
    seen: set[str] = set()

    for row in reversed(rows):
        signature = str(row.get("signature") or "").strip()
        if not signature or signature in seen:
            continue
        seen.add(signature)
        out.append(
            {
                "at": str(row.get("at") or ""),
                "signature": signature,
                "tool": str(row.get("toolName") or ""),
                "outcome": str(row.get("outcome") or ""),
                "sample": normalize_preview(str(row.get("sample") or ""), max_chars=140),
            }
        )
        if len(out) >= max_items:
            break

    return out


def latest_exec_event(path: Path, *, max_lines: int = 600) -> dict[str, Any]:
    rows = read_jsonl(path, max_lines=max_lines)
    for row in reversed(rows):
        if str(row.get("toolName") or "").strip().lower() != "exec":
            continue
        return {
            "at": str(row.get("at") or ""),
            "signature": str(row.get("signature") or ""),
            "outcome": str(row.get("outcome") or ""),
            "sample": normalize_preview(str(row.get("sample") or ""), max_chars=180),
            "captureSource": str(row.get("captureSource") or ""),
        }
    return {}


def latest_exec_status_line(text: str, max_chars: int = 260) -> str:
    lines = [ln.strip() for ln in str(text or "").splitlines() if ln.strip()]
    for line in reversed(lines):
        if "Exec completed" in line or "Exec failed" in line:
            return normalize_preview(line, max_chars=max_chars)
    return ""


def normalize_bridge_meta(raw: dict[str, Any] | None = None) -> dict[str, Any]:
    meta = dict(raw or {})
    processed = [str(item).strip() for item in list(meta.get("processedQueryIds") or [])]
    meta["kind"] = "headvoice_dreamer_bridge_meta_v1"
    meta["processedQueryIds"] = [item for item in processed if item][-400:]
    meta["last_unsolicited_ts"] = str(meta.get("last_unsolicited_ts") or "")
    meta["last_dispatch_id"] = str(meta.get("last_dispatch_id") or "")
    return meta


def latest_pending_query(inbox_path: Path, processed_ids: set[str]) -> dict[str, Any] | None:
    rows = read_jsonl(inbox_path, max_lines=500)
    latest_normal: dict[str, Any] | None = None

    for row in reversed(rows):
        if str(row.get("kind") or "") != "headvoice_query_v1":
            continue
        query_id = str(row.get("id") or "").strip()
        if not query_id or query_id in processed_ids:
            continue

        priority = str(row.get("priority") or "").strip().lower()
        if priority in {"now", "urgent", "immediate", "priority"}:
            return row

        if latest_normal is None:
            latest_normal = row

    return latest_normal


def pending_query_backlog_summary(inbox_path: Path, processed_ids: set[str]) -> dict[str, Any]:
    rows = read_jsonl(inbox_path, max_lines=500)
    count = 0
    oldest_created_at = ""
    oldest_dt: datetime | None = None

    for row in rows:
        if str(row.get("kind") or "") != "headvoice_query_v1":
            continue
        query_id = str(row.get("id") or "").strip()
        if not query_id or query_id in processed_ids:
            continue
        count += 1
        created_dt = parse_iso(row.get("created_at") or row.get("createdAt"))
        if created_dt is None:
            continue
        if oldest_dt is None or created_dt < oldest_dt:
            oldest_dt = created_dt
            oldest_created_at = to_iso(created_dt)

    return {
        "pendingQueryBacklogCount": count,
        "oldestPendingQueryCreatedAt": oldest_created_at,
    }


def build_dispatch_id() -> str:
    return f"hd_{now_utc().strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:6]}"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Headvoice distinct dreamer dispatch tick")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--profile", default="fastlane")
    parser.add_argument("--state-root", default="")
    parser.add_argument("--main-session-key", default="agent:main:main")
    parser.add_argument("--preferred-query-id", default="")
    parser.add_argument("--idle-minutes", type=int, default=60)
    parser.add_argument("--cooldown-minutes", type=int, default=60)
    parser.add_argument("--default-roundtrip-budget", type=int, default=2)
    parser.add_argument("--internal-voice-surface", default=SURFACE_INTERNAL_VOICE)
    parser.add_argument("--internal-voice-thread-id", default=THREAD_INTERNAL_VOICE)
    parser.add_argument("--bypass-pending-query", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace)
    now_dt = now_utc()
    now_iso = to_iso(now_dt)

    internal_voice_surface = normalize_slug(args.internal_voice_surface, SURFACE_INTERNAL_VOICE)
    internal_voice_thread_id = normalize_slug(args.internal_voice_thread_id, internal_voice_surface or THREAD_INTERNAL_VOICE)

    headvoice_dir = workspace / "brain" / "_state" / "body" / "headvoice"
    inbox_path = headvoice_dir / "inbox.jsonl"
    dispatch_latest_path = headvoice_dir / "dreamer_dispatch_latest.json"
    dispatch_log_path = headvoice_dir / "dreamer_dispatch_log.jsonl"
    bridge_meta_path = headvoice_dir / "dreamer_bridge_meta.json"
    last_user_activity_path = workspace / "brain" / "_state" / "body" / "last_user_activity.json"

    ensure_file(inbox_path)
    ensure_file(dispatch_log_path)

    session_id, session_file = resolve_main_session_file(
        args.profile,
        args.main_session_key,
        state_root_override=str(args.state_root or ""),
    )

    latest_user = latest_role_message(session_file, "user") if session_file else {
        "timestamp": "",
        "epochMs": 0,
        "messageId": "",
        "text": "",
    }

    latest_user_text = str(latest_user.get("text") or "")
    user_intent = extract_user_intent(latest_user_text, max_chars=320)
    user_preview = user_intent or sanitized_user_preview(latest_user_text, max_chars=260)

    conversation_tail = recent_role_messages(session_file, max_items=6, max_chars=240)

    error_events_path = workspace / "brain" / "_state" / "error-events.jsonl"
    latest_errors = latest_error_signatures(error_events_path, max_lines=400, max_items=5)
    latest_exec = latest_exec_event(error_events_path, max_lines=600)
    latest_exec_line = latest_exec_status_line(latest_user_text, max_chars=280)

    runs_log_path = workspace / "brain" / "_state" / "runs" / f"{now_iso[:10]}.jsonl"
    tool_results_root = workspace / "brain" / "_state" / "tool-results"
    gateway_lifecycle_dir = workspace / "brain" / "_state" / "lifecycle"
    gateway_fastlane_dir = workspace / "brain" / "_state" / "gateway-fastlane"

    recovery_envelope_path = headvoice_dir / "recovery_envelope_latest.json"
    recovery_envelope = {
        "kind": "headvoice_recovery_envelope_v1",
        "generatedAt": now_iso,
        "sessionKey": args.main_session_key,
        "sessionId": session_id,
        "latestUser": {
            "timestamp": str(latest_user.get("timestamp") or ""),
            "messageId": str(latest_user.get("messageId") or ""),
            "intent": user_intent,
            "preview": user_preview,
            "latestExecStatusLine": latest_exec_line,
        },
        "conversationTail": conversation_tail,
        "latestErrorSignatures": latest_errors,
        "latestExecEvent": latest_exec,
        "paths": {
            "mainSessionFile": str(session_file) if session_file else "",
            "errorEventsPath": str(error_events_path),
            "runsLogPath": str(runs_log_path),
            "toolResultsRoot": str(tool_results_root),
            "gatewayLifecycleDir": str(gateway_lifecycle_dir),
            "gatewayFastlaneDir": str(gateway_fastlane_dir),
        },
        "confidence": {
            "hasMainSessionFile": bool(session_file and session_file.exists()),
            "hasUserIntent": bool(user_intent),
            "hasLatestErrors": bool(latest_errors),
            "hasLatestExecEvent": bool(latest_exec),
        },
    }
    write_json(recovery_envelope_path, recovery_envelope)

    last_user_activity = load_json(last_user_activity_path)
    previous_epoch = safe_int(last_user_activity.get("epochMs"), 0)
    latest_epoch = safe_int(latest_user.get("epochMs"), 0)
    last_user_updated = latest_epoch > previous_epoch and latest_epoch > 0

    if latest_epoch > 0:
        last_user_activity = {
            "kind": "headvoice_last_user_activity_v1",
            "ts": str(latest_user.get("timestamp") or ""),
            "epochMs": latest_epoch,
            "sessionKey": args.main_session_key,
            "sessionId": session_id,
            "messageId": str(latest_user.get("messageId") or ""),
            "source": "session-transcript-scan",
            "updatedAt": now_iso,
        }
        write_json(last_user_activity_path, last_user_activity)

    idle_minutes = 0
    last_user_ts = parse_iso(last_user_activity.get("ts"))
    if last_user_ts is not None:
        idle_minutes = max(0, int((now_dt - last_user_ts).total_seconds() // 60))

    bridge_meta = normalize_bridge_meta(load_json(bridge_meta_path, default={}))
    backlog = me_anna_headvoice_queries.canonical_pending_backlog_summary(workspace)
    bypass_pending_query = bool(args.bypass_pending_query)
    pending_query = None if bypass_pending_query else me_anna_headvoice_queries.claim_next_pending_query(
        workspace,
        source_ref="headvoice_dreamer_tick",
        preferred_query_id=str(args.preferred_query_id or "").strip(),
    )
    bypassed_pending_query_backlog = bool(bypass_pending_query and int(backlog.get("pendingQueryBacklogCount") or 0) > 0)

    mode = "noop"
    reason = "not_triggered"
    dispatch: dict[str, Any] | None = None

    default_roundtrip_budget = max(1, safe_int(args.default_roundtrip_budget, 2))
    min_idle = max(5, safe_int(args.idle_minutes, 60))
    cooldown_minutes = max(1, safe_int(args.cooldown_minutes, 60))

    if pending_query is not None:
        mode = "query"
        reason = "pending_query"
        dispatch = {
            "kind": "headvoice_dreamer_dispatch_v1",
            "dispatch_id": build_dispatch_id(),
            "created_at": now_iso,
            "mode": "query",
            "reason": reason,
            "query": {
                "id": str(pending_query.get("queryId") or ""),
                "created_at": str(pending_query.get("createdAt") or ""),
                "question": str(pending_query.get("questionText") or "").strip(),
                "max_roundtrip_remaining": safe_int(
                    pending_query.get("maxRoundtripRemaining"),
                    default_roundtrip_budget,
                ),
                "surface": normalize_slug(pending_query.get("surface"), SURFACE_MAIN),
                "thread_id": normalize_slug(pending_query.get("threadId"), internal_voice_thread_id),
                "requested_mode": normalize_mode(pending_query.get("requestedMode"), default=MODE_PLAN),
                "priority": "now"
                if str(pending_query.get("priority") or "").strip().lower() in {"now", "urgent", "immediate", "priority"}
                else "normal",
                "interrupt_current": str(pending_query.get("priority") or "").strip().lower()
                in {"now", "urgent", "immediate", "priority"},
                "effective_mode": MODE_PLAN,
                "claim_token": str(pending_query.get("claimToken") or ""),
            },
            "surface": internal_voice_surface,
            "thread_id": internal_voice_thread_id,
            "interaction_mode": MODE_PLAN,
            "idleMinutes": idle_minutes,
            "userPreview": user_preview,
            "userIntent": user_intent,
            "conversationTail": conversation_tail,
            "latestErrorSignatures": latest_errors,
            "latestExecEvent": latest_exec,
            "latestExecStatusLine": latest_exec_line,
            "defaultRoundtripBudget": default_roundtrip_budget,
            "paths": {
                "headvoiceDir": str(headvoice_dir),
                "bridgeMetaPath": str(bridge_meta_path),
                "dispatchLogPath": str(dispatch_log_path),
                "recoveryEnvelopePath": str(recovery_envelope_path),
                "mainSessionFile": str(session_file) if session_file else "",
                "errorEventsPath": str(error_events_path),
                "runsLogPath": str(runs_log_path),
                "toolResultsRoot": str(tool_results_root),
                "gatewayLifecycleDir": str(gateway_lifecycle_dir),
                "gatewayFastlaneDir": str(gateway_fastlane_dir),
            },
            "pendingQueryBacklogCount": int(backlog.get("pendingQueryBacklogCount") or 0),
            "oldestPendingQueryCreatedAt": str(backlog.get("oldestPendingQueryCreatedAt") or ""),
            "bypassedPendingQueryBacklog": bypassed_pending_query_backlog,
        }
    else:
        last_unsolicited_ts = parse_iso(bridge_meta.get("last_unsolicited_ts"))
        cooldown_active = False
        if last_unsolicited_ts is not None:
            elapsed = int((now_dt - last_unsolicited_ts).total_seconds() // 60)
            cooldown_active = elapsed < cooldown_minutes

        if latest_epoch <= 0:
            mode = "noop"
            reason = "no_user_activity"
        elif idle_minutes < min_idle:
            mode = "noop"
            reason = f"not_idle({idle_minutes}<{min_idle})"
        elif cooldown_active:
            mode = "noop"
            reason = "cooldown_active"
        else:
            mode = "unsolicited"
            reason = "idle_triggered"
            dispatch = {
                "kind": "headvoice_dreamer_dispatch_v1",
                "dispatch_id": build_dispatch_id(),
                "created_at": now_iso,
                "mode": "unsolicited",
                "reason": reason,
                "surface": internal_voice_surface,
                "thread_id": internal_voice_thread_id,
                "interaction_mode": MODE_PLAN,
                "idleMinutes": idle_minutes,
                "userPreview": user_preview,
                "userIntent": user_intent,
                "conversationTail": conversation_tail,
                "latestErrorSignatures": latest_errors,
                "latestExecEvent": latest_exec,
                "latestExecStatusLine": latest_exec_line,
                "defaultRoundtripBudget": default_roundtrip_budget,
                "paths": {
                    "headvoiceDir": str(headvoice_dir),
                    "bridgeMetaPath": str(bridge_meta_path),
                    "dispatchLogPath": str(dispatch_log_path),
                    "recoveryEnvelopePath": str(recovery_envelope_path),
                    "mainSessionFile": str(session_file) if session_file else "",
                    "errorEventsPath": str(error_events_path),
                    "runsLogPath": str(runs_log_path),
                    "toolResultsRoot": str(tool_results_root),
                    "gatewayLifecycleDir": str(gateway_lifecycle_dir),
                    "gatewayFastlaneDir": str(gateway_fastlane_dir),
                },
                "pendingQueryBacklogCount": int(backlog.get("pendingQueryBacklogCount") or 0),
                "oldestPendingQueryCreatedAt": str(backlog.get("oldestPendingQueryCreatedAt") or ""),
                "bypassedPendingQueryBacklog": bypassed_pending_query_backlog,
            }

    if dispatch is not None:
        write_json(dispatch_latest_path, dispatch)
        append_jsonl(
            dispatch_log_path,
            {
                "at": now_iso,
                "mode": mode,
                "reason": reason,
                "dispatchId": str(dispatch.get("dispatch_id") or ""),
                "queryId": str(((dispatch.get("query") or {}) if isinstance(dispatch.get("query"), dict) else {}).get("id") or ""),
            },
        )
        bridge_meta["last_dispatch_id"] = str(dispatch.get("dispatch_id") or "")

    bridge_meta["lastRunAt"] = now_iso
    bridge_meta["lastRunMode"] = mode
    bridge_meta["lastRunReason"] = reason
    bridge_meta["idleMinutes"] = idle_minutes
    bridge_meta["lastUserActivityTs"] = str(last_user_activity.get("ts") or "")
    bridge_meta["cooldownMinutes"] = cooldown_minutes
    bridge_meta["minIdleMinutes"] = min_idle
    bridge_meta["defaultRoundtripBudget"] = default_roundtrip_budget
    bridge_meta["internalVoiceSurface"] = internal_voice_surface
    bridge_meta["internalVoiceThreadId"] = internal_voice_thread_id
    bridge_meta["pendingQueryBacklogCount"] = int(backlog.get("pendingQueryBacklogCount") or 0)
    bridge_meta["oldestPendingQueryCreatedAt"] = str(backlog.get("oldestPendingQueryCreatedAt") or "")
    bridge_meta["bypassedPendingQueryBacklog"] = bypassed_pending_query_backlog
    write_json(bridge_meta_path, bridge_meta)

    result = {
        "status": "PASS",
        "mode": mode,
        "reason": reason,
        "idleMinutes": idle_minutes,
        "lastUserActivityUpdated": last_user_updated,
        "pendingQueryId": str((pending_query or {}).get("queryId") or ""),
        "dispatchId": str((dispatch or {}).get("dispatch_id") or ""),
        "dispatchPath": str(dispatch_latest_path),
        "dispatchLogPath": str(dispatch_log_path),
        "bridgeMetaPath": str(bridge_meta_path),
        "lastUserActivityPath": str(last_user_activity_path),
        "recoveryEnvelopePath": str(recovery_envelope_path),
        "pendingQueryBacklogCount": int(backlog.get("pendingQueryBacklogCount") or 0),
        "oldestPendingQueryCreatedAt": str(backlog.get("oldestPendingQueryCreatedAt") or ""),
        "bypassedPendingQueryBacklog": bypassed_pending_query_backlog,
        "internalVoiceSurface": internal_voice_surface,
        "internalVoiceThreadId": internal_voice_thread_id,
    }
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
