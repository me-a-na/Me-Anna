#!/usr/bin/env python3
"""Headvoice mailbox tick (inner monologue DFN, read-only advisory lane).

M1 behavior:
- Emit unsolicited headvoice_packet_v1 when user idle + cooldown permits.
- Answer headvoice_query_v1 inbox rows with headvoice_reply_v1.
- Enforce bounded debate via optional debate_token.json.
- Schema-validate inbox/outbox and fail-closed with bounded headvoice_diagnostic_v1.

M2 additions (Hard Preflight + Suspend/Resume):
- Preflight requests (headvoice_preflight_v1) mint short-lived execution permits
  written to preflight_tokens.json. Main is expected to require a fresh permit
  for restricted action tags.
- Interrupt handling (headvoice_interrupt_v1) snapshots active thinking_state
  into suspended_threads.jsonl and queues resume reminders.
- Task completion (headvoice_task_complete_v1) emits headvoice_resume_note_v1
  and restores thinking_state.

This tool remains read-only with respect to external systems: it only reads the
main session transcript for user activity detection, and writes to
brain/_state/body/headvoice/*.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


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

# Mailbox kinds (inbox/outbox)
INBOX_ACCEPTED_KINDS = {
    "headvoice_query_v1",
    "headvoice_preflight_v1",
    "headvoice_interrupt_v1",
    "headvoice_task_complete_v1",
}

OUTBOX_ACCEPTED_KINDS = {
    "headvoice_packet_v1",
    "headvoice_reply_v1",
    "headvoice_preflight_v1",
    "headvoice_interrupt_v1",
    "headvoice_resume_note_v1",
    "headvoice_diagnostic_v1",
}

# Preflight tags are intentionally small and explicit.
ALLOWED_PREFLIGHT_TAGS = {
    "brain_body_access",
    "future_plan_mutation",
    "scheduler_mutation",
}

# Treat a thinking thread as "ongoing" only if it was touched recently.
DEFAULT_THREAD_STALE_MINUTES = 120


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


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default


def clamp_int(value: int, min_value: int, max_value: int) -> int:
    if value < min_value:
        return min_value
    if value > max_value:
        return max_value
    return value


def dedupe_strings(values: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for raw in values:
        item = str(raw or "").strip()
        if not item:
            continue
        if item in seen:
            continue
        seen.add(item)
        out.append(item)
    return out


def non_empty_text(value: Any) -> bool:
    return bool(str(value or "").strip())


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


def build_packet_id(prefix: str) -> str:
    return f"{prefix}_{now_utc().strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:6]}"


def normalize_action_tags(value: Any) -> list[str]:
    tags: list[str] = []
    if isinstance(value, list):
        tags = [str(item or "").strip() for item in value]
    elif isinstance(value, str):
        raw = [part.strip() for part in value.split(",")]
        tags = raw
    return [tag for tag in dedupe_strings(tags) if tag]


def append_unique_tail(items: list[str], value: str, *, max_len: int) -> list[str]:
    value = str(value or "").strip()
    if not value:
        return items
    try:
        items.remove(value)
    except ValueError:
        pass
    items.append(value)
    if len(items) > max_len:
        items = items[-max_len:]
    return items


def validate_mailbox_object(payload: dict[str, Any], *, direction: str) -> list[str]:
    """Schema validation for inbox/outbox rows.

    Note: Some kinds exist in both directions (e.g., headvoice_preflight_v1). The
    required fields differ by direction.
    """

    reasons: list[str] = []
    kind = str(payload.get("kind") or "").strip()

    if direction == "inbox":
        allowed = INBOX_ACCEPTED_KINDS
    elif direction == "outbox":
        allowed = OUTBOX_ACCEPTED_KINDS
    else:
        allowed = set()
        reasons.append(f"schema_unknown_direction:{direction}")

    if not kind:
        reasons.append("schema_missing_kind")
        return reasons
    if kind not in allowed:
        reasons.append(f"schema_kind_not_allowed:{kind}")
        return reasons

    # Shared base requirements.
    if not non_empty_text(payload.get("id")):
        reasons.append("schema_missing_id")
    if not non_empty_text(payload.get("created_at")):
        reasons.append("schema_missing_created_at")

    if kind == "headvoice_query_v1":
        if direction != "inbox":
            reasons.append("schema_query_wrong_direction")
            return reasons
        if not non_empty_text(payload.get("question")):
            reasons.append("schema_missing_question")
        if "max_roundtrip_remaining" not in payload:
            reasons.append("schema_missing_max_roundtrip_remaining")

    elif kind == "headvoice_packet_v1":
        if direction != "outbox":
            reasons.append("schema_packet_wrong_direction")
            return reasons
        for field in (
            "topic",
            "tone",
            "question_for_main",
            "confidence",
            "max_roundtrip_budget",
        ):
            if not non_empty_text(payload.get(field)):
                reasons.append(f"schema_missing_{field}")
        if not isinstance(payload.get("internal_monologue"), list):
            reasons.append("schema_internal_monologue_not_list")
        if not isinstance(payload.get("proposals"), list):
            reasons.append("schema_proposals_not_list")

    elif kind == "headvoice_reply_v1":
        if direction != "outbox":
            reasons.append("schema_reply_wrong_direction")
            return reasons
        for field in ("reply_to", "recommendation", "confidence"):
            if not non_empty_text(payload.get(field)):
                reasons.append(f"schema_missing_{field}")
        answer = payload.get("answer")
        if not isinstance(answer, list) or not answer:
            reasons.append("schema_answer_not_nonempty_list")

    elif kind == "headvoice_preflight_v1":
        if direction == "inbox":
            tags = payload.get("action_tags")
            if not isinstance(tags, list) or not normalize_action_tags(tags):
                reasons.append("schema_missing_action_tags")
            if not non_empty_text(payload.get("summary")):
                reasons.append("schema_missing_summary")
        else:
            # outbox response
            for field in ("reply_to", "decision", "allowed_tags", "action_summary", "confidence"):
                if payload.get(field) is None or (isinstance(payload.get(field), str) and not non_empty_text(payload.get(field))):
                    reasons.append(f"schema_missing_{field}")
            decision = str(payload.get("decision") or "").strip().lower()
            if decision not in {"grant", "deny"}:
                reasons.append("schema_invalid_decision")
            allowed_tags = payload.get("allowed_tags")
            if not isinstance(allowed_tags, list):
                reasons.append("schema_allowed_tags_not_list")
            if decision == "grant":
                if not non_empty_text(payload.get("permit_token")):
                    reasons.append("schema_missing_permit_token")
                if not non_empty_text(payload.get("expires_at")):
                    reasons.append("schema_missing_expires_at")

    elif kind == "headvoice_interrupt_v1":
        if direction == "inbox":
            if not non_empty_text(payload.get("urgent_task_id")):
                reasons.append("schema_missing_urgent_task_id")
        else:
            for field in ("reply_to", "status", "confidence"):
                if not non_empty_text(payload.get(field)):
                    reasons.append(f"schema_missing_{field}")

    elif kind == "headvoice_task_complete_v1":
        if direction != "inbox":
            reasons.append("schema_task_complete_wrong_direction")
            return reasons
        if not non_empty_text(payload.get("task_id")):
            reasons.append("schema_missing_task_id")

    elif kind == "headvoice_resume_note_v1":
        if direction != "outbox":
            reasons.append("schema_resume_note_wrong_direction")
            return reasons
        for field in ("resume_after_task_id", "thread_id", "status", "resume_note", "confidence"):
            if not non_empty_text(payload.get(field)):
                reasons.append(f"schema_missing_{field}")

    elif kind == "headvoice_diagnostic_v1":
        if direction != "outbox":
            reasons.append("schema_diagnostic_wrong_direction")
            return reasons
        for field in (
            "source",
            "error_code",
            "detail",
            "related_direction",
            "related_kind",
            "status",
        ):
            if not non_empty_text(payload.get(field)):
                reasons.append(f"schema_missing_{field}")

    return reasons


def load_json(path: Path, default: dict[str, Any] | None = None) -> dict[str, Any]:
    if not path.exists():
        return dict(default or {})
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return dict(default or {})
    if isinstance(data, dict):
        return data
    return dict(default or {})


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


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


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def ensure_file(path: Path) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("", encoding="utf-8")


def resolve_optional_path(workspace: Path, raw_path: str) -> Path | None:
    cleaned = str(raw_path or "").strip()
    if not cleaned:
        return None
    path = Path(cleaned).expanduser()
    if not path.is_absolute():
        path = workspace / path
    try:
        return path.resolve()
    except Exception:
        return path


def normalize_consumed_state(raw: dict[str, Any] | None = None) -> dict[str, Any]:
    state = dict(raw or {})
    state["kind"] = "headvoice_consumed_v1"
    state["last_consumed_id"] = str(state.get("last_consumed_id") or "")
    return state


def emit_outbox_packet(outbox_path: Path, latest_path: Path, payload: dict[str, Any]) -> tuple[bool, list[str]]:
    reasons = validate_mailbox_object(payload, direction="outbox")
    if reasons:
        return False, reasons
    append_jsonl(outbox_path, payload)
    write_json(latest_path, payload)
    return True, []


def build_diagnostic_packet(
    *,
    error_code: str,
    detail: str,
    related_direction: str,
    related_kind: str,
) -> dict[str, Any]:
    return {
        "kind": "headvoice_diagnostic_v1",
        "id": build_packet_id("hd"),
        "created_at": to_iso(now_utc()),
        "source": "headvoice_mailbox_tick",
        "error_code": str(error_code or "schema_validation_failed"),
        "detail": normalize_preview(str(detail or "schema validation failed"), max_chars=240),
        "related_direction": str(related_direction or "unknown"),
        "related_kind": str(related_kind or "unknown"),
        "status": "fail",
    }


def packet_hash(packet: dict[str, Any]) -> str:
    fingerprint_payload = {
        "kind": packet.get("kind"),
        "topic": packet.get("topic"),
        "internal_monologue": packet.get("internal_monologue"),
        "proposals": packet.get("proposals"),
        "question_for_main": packet.get("question_for_main"),
        "answer": packet.get("answer"),
        "recommendation": packet.get("recommendation"),
        "decision": packet.get("decision"),
        "status": packet.get("status"),
    }
    raw = json.dumps(fingerprint_payload, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(raw.encode("utf-8", errors="replace")).hexdigest()


def load_context(args: argparse.Namespace) -> dict[str, Any]:
    if args.context_path:
        return load_json(Path(args.context_path))
    raw = str(args.context_json or "").strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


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


def latest_pending_inbox_message(
    inbox_path: Path,
    processed_ids: set[str],
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Return the next inbox message to handle, with strict schema checking.

    Priority order (highest first): interrupt, task_complete, preflight, query.
    """

    priority = [
        "headvoice_interrupt_v1",
        "headvoice_task_complete_v1",
        "headvoice_preflight_v1",
        "headvoice_query_v1",
    ]

    rows = read_jsonl(inbox_path, max_lines=500)
    candidates: dict[str, dict[str, Any]] = {}

    for row in reversed(rows):
        kind = str(row.get("kind") or "").strip()
        if not kind:
            return None, {
                "code": "schema_missing_kind",
                "detail": "inbox row missing kind",
                "kind": "unknown",
                "direction": "inbox",
            }

        if kind not in INBOX_ACCEPTED_KINDS:
            return None, {
                "code": "schema_kind_not_allowed",
                "detail": f"inbox kind not allowed: {kind}",
                "kind": kind,
                "direction": "inbox",
            }

        reasons = validate_mailbox_object(row, direction="inbox")
        if reasons:
            return None, {
                "code": "schema_invalid_inbox_object",
                "detail": ",".join(reasons),
                "kind": kind,
                "direction": "inbox",
            }

        msg_id = str(row.get("id") or "").strip()
        if not msg_id or msg_id in processed_ids:
            continue

        # Store latest candidate per kind.
        if kind not in candidates:
            candidates[kind] = row

        if len(candidates) == len(priority):
            break

    for kind in priority:
        if kind in candidates:
            return candidates[kind], None

    return None, None


def token_state_allows(token: dict[str, Any], now_dt: datetime) -> bool:
    if not bool(token.get("enabled")):
        return False
    expires_at = parse_iso(token.get("expires_at"))
    if expires_at is not None and now_dt > expires_at:
        return False
    budget_remaining = safe_int(token.get("budget_remaining"), 0)
    return budget_remaining > 0


def apply_token_budget(token_path: Path, token: dict[str, Any]) -> None:
    token_out = dict(token)
    token_out["budget_remaining"] = max(0, safe_int(token_out.get("budget_remaining"), 0) - 1)
    token_out["updated_at"] = to_iso(now_utc())
    write_json(token_path, token_out)


def load_preflight_tokens(path: Path) -> dict[str, Any]:
    default = {
        "kind": "headvoice_preflight_tokens_v1",
        "updated_at": "",
        "tokens": [],
    }
    state = load_json(path, default=default)
    state.setdefault("kind", "headvoice_preflight_tokens_v1")
    if not isinstance(state.get("tokens"), list):
        state["tokens"] = []
    return state


def prune_preflight_tokens(state: dict[str, Any], now_dt: datetime) -> dict[str, Any]:
    tokens_raw = state.get("tokens")
    tokens = tokens_raw if isinstance(tokens_raw, list) else []
    kept: list[dict[str, Any]] = []
    for item in tokens:
        if not isinstance(item, dict):
            continue
        expires_at = parse_iso(item.get("expires_at"))
        if expires_at is not None and now_dt > expires_at:
            continue
        max_uses = safe_int(item.get("max_uses"), 1)
        uses = safe_int(item.get("uses"), 0)
        if uses >= max(1, max_uses):
            continue
        kept.append(item)
    state["tokens"] = kept
    return state


def issue_preflight_token(
    state: dict[str, Any],
    *,
    request_id: str,
    action_tags: list[str],
    action_summary: str,
    urgency: str,
    ttl_seconds: int,
    max_uses: int,
    now_dt: datetime,
) -> dict[str, Any]:
    token = f"hvp_{uuid.uuid4().hex[:18]}"
    issued_at = to_iso(now_dt)
    expires_at = to_iso(now_dt + timedelta(seconds=ttl_seconds))

    entry = {
        "token": token,
        "request_id": request_id,
        "issued_at": issued_at,
        "expires_at": expires_at,
        "max_uses": max_uses,
        "uses": 0,
        "allowed_tags": action_tags,
        "action_summary": action_summary,
        "urgency": urgency,
    }

    tokens_raw = state.get("tokens")
    tokens = tokens_raw if isinstance(tokens_raw, list) else []
    tokens.append(entry)
    state["tokens"] = tokens
    state["updated_at"] = issued_at
    return entry


def normalize_thinking_state(raw: dict[str, Any] | None = None) -> dict[str, Any]:
    state = dict(raw or {})
    state.setdefault("kind", "headvoice_thinking_state_v1")
    state["thread_id"] = str(state.get("thread_id") or "")
    state["status"] = str(state.get("status") or "idle")
    state["topic"] = str(state.get("topic") or "")
    state["started_at"] = str(state.get("started_at") or "")
    state["updated_at"] = str(state.get("updated_at") or "")
    state["last_emitted_id"] = str(state.get("last_emitted_id") or "")
    state["last_emitted_kind"] = str(state.get("last_emitted_kind") or "")
    state["last_emitted_at"] = str(state.get("last_emitted_at") or "")
    state["resume_after_task_id"] = str(state.get("resume_after_task_id") or "")
    state["urgent_task_id"] = str(state.get("urgent_task_id") or "")
    state["interrupt_id"] = str(state.get("interrupt_id") or "")

    if not isinstance(state.get("notes"), list):
        state["notes"] = []
    if not isinstance(state.get("latest_payload"), dict):
        state["latest_payload"] = {}

    return state


def thinking_state_is_active(thinking: dict[str, Any], *, now_dt: datetime, stale_minutes: int) -> bool:
    if str(thinking.get("status") or "") != "active":
        return False
    last_touch = parse_iso(thinking.get("updated_at")) or parse_iso(thinking.get("last_emitted_at"))
    if last_touch is None:
        return False
    return (now_dt - last_touch) <= timedelta(minutes=max(1, stale_minutes))


def update_thinking_state_from_payload(
    thinking_path: Path,
    thinking: dict[str, Any],
    *,
    payload: dict[str, Any],
    now_iso: str,
) -> dict[str, Any]:
    """Update thinking_state for packet/reply emissions."""

    kind = str(payload.get("kind") or "")
    if kind == "headvoice_packet_v1":
        topic = str(payload.get("topic") or "")
        thread_id = str(thinking.get("thread_id") or "")
        if not thread_id or str(thinking.get("topic") or "") != topic:
            thread_id = str(payload.get("id") or build_packet_id("ht"))
        thinking.update(
            {
                "thread_id": thread_id,
                "status": "active",
                "topic": topic,
                "started_at": str(thinking.get("started_at") or now_iso),
                "updated_at": now_iso,
                "last_emitted_id": str(payload.get("id") or ""),
                "last_emitted_kind": kind,
                "last_emitted_at": str(payload.get("created_at") or now_iso),
                "resume_after_task_id": "",
                "urgent_task_id": "",
                "interrupt_id": "",
                "latest_payload": {
                    "kind": kind,
                    "id": str(payload.get("id") or ""),
                    "created_at": str(payload.get("created_at") or ""),
                    "topic": topic,
                    "proposal_titles": [
                        str(item.get("title") or "")
                        for item in (payload.get("proposals") or [])
                        if isinstance(item, dict) and str(item.get("title") or "").strip()
                    ][:8],
                },
            }
        )
    elif kind == "headvoice_reply_v1":
        reply_to = str(payload.get("reply_to") or "")
        thinking.update(
            {
                "thread_id": reply_to or str(thinking.get("thread_id") or build_packet_id("ht")),
                "status": "active",
                "topic": str(thinking.get("topic") or "query_reply"),
                "started_at": str(thinking.get("started_at") or now_iso),
                "updated_at": now_iso,
                "last_emitted_id": str(payload.get("id") or ""),
                "last_emitted_kind": kind,
                "last_emitted_at": str(payload.get("created_at") or now_iso),
                "latest_payload": {
                    "kind": kind,
                    "id": str(payload.get("id") or ""),
                    "created_at": str(payload.get("created_at") or ""),
                    "reply_to": reply_to,
                },
            }
        )

    write_json(thinking_path, thinking)
    return thinking


def suspend_thinking_state(
    thinking_path: Path,
    suspended_threads_path: Path,
    resume_queue_path: Path,
    *,
    thinking: dict[str, Any],
    interrupt_request: dict[str, Any],
    now_iso: str,
    now_dt: datetime,
    stale_minutes: int,
) -> tuple[dict[str, Any], dict[str, Any], bool]:
    """Pause/cancel an active thinking thread and enqueue resume reminder.

    Returns: (updated_thinking_state, ack_payload, did_suspend)
    """

    interrupt_id = str(interrupt_request.get("id") or "")
    interrupt_kind = str(interrupt_request.get("interrupt_kind") or "pause").strip().lower()
    if interrupt_kind not in {"pause", "cancel"}:
        interrupt_kind = "pause"

    urgent_task_id = str(interrupt_request.get("urgent_task_id") or "").strip()
    resume_after_task_id = str(interrupt_request.get("resume_after_task_id") or urgent_task_id).strip()
    reason = normalize_preview(str(interrupt_request.get("reason") or ""), max_chars=240)

    active = thinking_state_is_active(thinking, now_dt=now_dt, stale_minutes=stale_minutes)

    if not active:
        ack = {
            "kind": "headvoice_interrupt_v1",
            "id": build_packet_id("hi"),
            "created_at": now_iso,
            "reply_to": interrupt_id,
            "status": "noop",
            "thread_id": str(thinking.get("thread_id") or ""),
            "resume_after_task_id": "",
            "note": "No active thinking thread to suspend.",
            "confidence": 0.6,
        }
        return thinking, ack, False

    thread_id = str(thinking.get("thread_id") or "")
    status = "paused" if interrupt_kind == "pause" else "cancelled"

    snapshot_row = {
        "kind": "headvoice_suspended_thread_v1",
        "id": build_packet_id("hs"),
        "created_at": now_iso,
        "thread_id": thread_id,
        "status": status,
        "topic": str(thinking.get("topic") or ""),
        "urgent_task_id": urgent_task_id,
        "resume_after_task_id": resume_after_task_id if interrupt_kind == "pause" else "",
        "interrupt_id": interrupt_id,
        "interrupt_kind": interrupt_kind,
        "reason": reason,
        "snapshot": thinking,
    }
    append_jsonl(suspended_threads_path, snapshot_row)

    if interrupt_kind == "pause" and resume_after_task_id:
        resume_entry = {
            "kind": "headvoice_resume_queue_entry_v1",
            "id": build_packet_id("rq"),
            "created_at": now_iso,
            "resume_after_task_id": resume_after_task_id,
            "thread_id": thread_id,
            "status": "pending",
        }
        resume_rows = read_jsonl(resume_queue_path, max_lines=500)
        resume_rows.append(resume_entry)
        # Keep bounded tail.
        resume_rows = resume_rows[-500:]
        write_jsonl(resume_queue_path, resume_rows)

    thinking.update(
        {
            "status": status,
            "updated_at": now_iso,
            "resume_after_task_id": resume_after_task_id if interrupt_kind == "pause" else "",
            "urgent_task_id": urgent_task_id,
            "interrupt_id": interrupt_id,
        }
    )
    write_json(thinking_path, thinking)

    ack_note = (
        f"Suspended active thread ({status}). Resume queued for task_id={resume_after_task_id}."
        if interrupt_kind == "pause"
        else f"Cancelled active thread; snapshot saved (thread_id={thread_id})."
    )

    ack = {
        "kind": "headvoice_interrupt_v1",
        "id": build_packet_id("hi"),
        "created_at": now_iso,
        "reply_to": interrupt_id,
        "status": status,
        "thread_id": thread_id,
        "resume_after_task_id": resume_after_task_id if interrupt_kind == "pause" else "",
        "note": ack_note,
        "confidence": 0.78,
    }
    return thinking, ack, True


def build_resume_note(
    *,
    thread_id: str,
    resume_after_task_id: str,
    snapshot: dict[str, Any] | None,
    now_iso: str,
) -> dict[str, Any]:
    snapshot = snapshot if isinstance(snapshot, dict) else {}
    topic = str(snapshot.get("topic") or "")
    last_payload = snapshot.get("latest_payload") if isinstance(snapshot.get("latest_payload"), dict) else {}
    last_kind = str(last_payload.get("kind") or "")
    last_id = str(last_payload.get("id") or "")

    proposal_titles = []
    if isinstance(last_payload.get("proposal_titles"), list):
        proposal_titles = [str(item) for item in last_payload.get("proposal_titles") if str(item).strip()]

    lines = []
    if topic:
        lines.append(f"Topic: {topic}")
    if last_kind and last_id:
        lines.append(f"Last emitted: {last_kind} {last_id}")
    if proposal_titles:
        lines.append("Proposals: " + ", ".join(proposal_titles[:6]))

    resume_note = " | ".join(lines) if lines else "Paused headvoice thread is ready to resume."

    payload: dict[str, Any] = {
        "kind": "headvoice_resume_note_v1",
        "id": build_packet_id("rn"),
        "created_at": now_iso,
        "resume_after_task_id": resume_after_task_id,
        "thread_id": thread_id,
        "status": "ready_to_resume",
        "resume_note": normalize_preview(resume_note, max_chars=220),
        "confidence": 0.72,
    }

    # Optional bounded snapshot preview.
    payload["snapshot"] = {
        "topic": topic,
        "last_emitted_kind": last_kind,
        "last_emitted_id": last_id,
        "proposal_titles": proposal_titles[:8],
    }

    return payload


def handle_task_complete(
    thinking_path: Path,
    suspended_threads_path: Path,
    resume_queue_path: Path,
    *,
    thinking: dict[str, Any],
    task_complete_request: dict[str, Any],
    now_iso: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Handle a headvoice_task_complete_v1 inbox event.

    Returns: (updated_thinking_state, emitted_resume_note)
    """

    task_id = str(task_complete_request.get("task_id") or "").strip()

    resume_rows = read_jsonl(resume_queue_path, max_lines=500)
    # Find latest pending entry for this task.
    entry_index = -1
    entry: dict[str, Any] | None = None
    for idx in range(len(resume_rows) - 1, -1, -1):
        row = resume_rows[idx]
        if not isinstance(row, dict):
            continue
        if str(row.get("status") or "") != "pending":
            continue
        if str(row.get("resume_after_task_id") or "").strip() != task_id:
            continue
        entry_index = idx
        entry = row
        break

    if entry is None:
        emitted = {
            "kind": "headvoice_resume_note_v1",
            "id": build_packet_id("rn"),
            "created_at": now_iso,
            "resume_after_task_id": task_id,
            "thread_id": str(thinking.get("thread_id") or ""),
            "status": "no_thread",
            "resume_note": "No paused headvoice thread was waiting for this task completion.",
            "confidence": 0.62,
        }
        return thinking, emitted

    thread_id = str(entry.get("thread_id") or "").strip()

    # Find latest suspended snapshot for the thread.
    suspended_rows = read_jsonl(suspended_threads_path, max_lines=1000)
    snapshot: dict[str, Any] | None = None
    for row in reversed(suspended_rows):
        if not isinstance(row, dict):
            continue
        if str(row.get("thread_id") or "").strip() != thread_id:
            continue
        if str(row.get("status") or "") != "paused":
            continue
        candidate = row.get("snapshot")
        if isinstance(candidate, dict):
            snapshot = candidate
            break

    # Restore thinking state from snapshot (bounded).
    if snapshot is not None:
        restored = normalize_thinking_state(snapshot)
        restored.update(
            {
                "status": "active",
                "updated_at": now_iso,
                "resume_after_task_id": "",
                "urgent_task_id": "",
                "interrupt_id": "",
            }
        )
        thinking = restored
        write_json(thinking_path, thinking)

    # Mark entry handled.
    if entry_index >= 0:
        resume_rows[entry_index] = dict(entry)
        resume_rows[entry_index]["status"] = "handled"
        resume_rows[entry_index]["handled_at"] = now_iso
        write_jsonl(resume_queue_path, resume_rows[-500:])

    emitted = build_resume_note(
        thread_id=thread_id,
        resume_after_task_id=task_id,
        snapshot=thinking,
        now_iso=now_iso,
    )
    return thinking, emitted


def build_unsolicited_packet(
    *,
    idle_minutes: int,
    user_preview: str,
    context: dict[str, Any],
    default_roundtrip_budget: int,
) -> dict[str, Any]:
    metrics = context.get("metrics") if isinstance(context.get("metrics"), dict) else {}
    fallback_rate = safe_float(metrics.get("fallbackRate"), 0.0)
    mismatch_rate = safe_float(metrics.get("mismatchRate"), 0.0)
    latency_p95 = safe_float(metrics.get("latencyP95Ms"), 0.0)
    profile = str(context.get("profile") or "monitor")
    signals = dedupe_strings([str(item) for item in list(context.get("signals") or [])])

    critical = any(
        sig
        in {
            "gate_breach",
            "integrity_check_failed",
            "json_fallback_non_forced",
            "soak_process_died",
            "process_timeout",
        }
        for sig in signals
    )

    topic = "continuity-stability" if critical else "self-improvement-while-idle"
    monologue: list[dict[str, str]] = [
        {
            "q": "What should improve while the operator is idle?",
            "a": (
                f"Prioritize bounded reliability gains; idleMinutes={idle_minutes}, profile={profile}, "
                f"fallbackRate={fallback_rate:.4f}, mismatchRate={mismatch_rate:.4f}."
            ),
        },
        {
            "q": "What is the highest-risk drift right now?",
            "a": (
                "Signal-driven instability detected: " + ", ".join(signals)
                if signals
                else "No critical drift signals in this cycle; favor strategic improvements."
            ),
        },
    ]

    if user_preview:
        monologue.append({"q": "What user context should anchor this proposal?", "a": f"Latest user signal: {user_preview}"})

    proposals: list[dict[str, Any]] = []
    if critical:
        proposals.append(
            {
                "title": "Stability-first cadence lock for two cycles",
                "why": "Critical drift signals are present; keep execution conservative until two stable cycles pass.",
                "risk": "low",
                "requires_user_ok": False,
                "evidence_paths": [
                    "brain/_state/body/live-supervisor-latest.md",
                    "brain/_state/body/headvoice/latest.json",
                ],
                "suggested_next_step": {
                    "kind": "investigation",
                    "summary": "Validate drift signatures and require explicit evidence before widening cadence.",
                },
            }
        )
    else:
        proposals.append(
            {
                "title": "Checkpoint-to-headvoice bridge refinement",
                "why": "Idle exploration is most useful when proposals attach to latest mission checkpoint and continuity metrics.",
                "risk": "low",
                "requires_user_ok": True,
                "evidence_paths": [
                    "brain/_state/body/cognitive-core.json",
                    "brain/_state/body/headvoice/latest.json",
                ],
                "suggested_next_step": {
                    "kind": "patch_plan",
                    "summary": "Add concise checkpoint digest fields to headvoice packets for tighter executive handoff.",
                },
            }
        )

    proposals.append(
        {
            "title": "Bounded internal debate policy",
            "why": "Keep creativity active without runaway loops by enforcing default roundtrip budget and tokenized extension.",
            "risk": "low",
            "requires_user_ok": False,
            "evidence_paths": [
                "brain/_state/body/headvoice/meta.json",
                "brain/_state/body/headvoice/debate_token.json",
            ],
            "suggested_next_step": {
                "kind": "test_plan",
                "summary": "Run simulated query/reply sequences and verify budget enforcement under token/no-token modes.",
            },
        }
    )

    question = "Approve a deeper debate token for this topic if you want more than the default bounded exchange."

    return {
        "kind": "headvoice_packet_v1",
        "id": build_packet_id("hv"),
        "created_at": to_iso(now_utc()),
        "idle_minutes": max(0, idle_minutes),
        "topic": topic,
        "tone": "artistic_exploratory",
        "internal_monologue": monologue,
        "proposals": proposals,
        "question_for_main": question,
        "confidence": 0.72 if not critical else 0.64,
        "max_roundtrip_budget": max(1, default_roundtrip_budget),
    }


def build_reply_packet(
    *,
    query: dict[str, Any],
    context: dict[str, Any],
    default_roundtrip_budget: int,
    token_allowed: bool,
) -> dict[str, Any]:
    query_id = str(query.get("id") or "")
    question = normalize_preview(str(query.get("question") or ""), max_chars=220)
    remaining = safe_int(query.get("max_roundtrip_remaining"), default_roundtrip_budget)

    signals = dedupe_strings([str(item) for item in list(context.get("signals") or [])])
    metrics = context.get("metrics") if isinstance(context.get("metrics"), dict) else {}

    answer_lines: list[str] = []
    if question:
        answer_lines.append(f"Received: {question}")

    answer_lines.append("Recommendation bias: keep execution authority with main; headvoice remains advisory and read-only.")

    if signals:
        answer_lines.append("Current strong signals: " + ", ".join(signals[:6]))

    answer_lines.append(
        "Metrics snapshot: "
        f"fallbackRate={safe_float(metrics.get('fallbackRate'), 0.0):.4f}, "
        f"mismatchRate={safe_float(metrics.get('mismatchRate'), 0.0):.4f}, "
        f"latencyP95Ms={safe_float(metrics.get('latencyP95Ms'), 0.0):.1f}."
    )

    if remaining <= 0:
        answer_lines.append("Roundtrip budget exhausted; forcing decision handoff.")
        recommendation = "Decide now: accept / reject / defer."
    elif remaining > default_roundtrip_budget and not token_allowed:
        answer_lines.append("Requested depth exceeds default budget and no valid debate token is active.")
        recommendation = "Use default budget or provide valid debate token for deeper thread."
    else:
        recommendation = "Proceed with one bounded next question or close with accept/reject/defer."

    return {
        "kind": "headvoice_reply_v1",
        "id": build_packet_id("hr"),
        "created_at": to_iso(now_utc()),
        "reply_to": query_id,
        "answer": answer_lines,
        "recommendation": recommendation,
        "confidence": 0.69,
    }


def build_preflight_response(
    *,
    request: dict[str, Any],
    decision: str,
    now_iso: str,
    token_entry: dict[str, Any] | None,
    notes: list[str],
) -> dict[str, Any]:
    request_id = str(request.get("id") or "")
    summary = normalize_preview(str(request.get("summary") or ""), max_chars=240)
    urgency = str(request.get("urgency") or "normal").strip().lower()
    task_id = str(request.get("task_id") or "").strip()
    tags = normalize_action_tags(request.get("action_tags"))

    payload: dict[str, Any] = {
        "kind": "headvoice_preflight_v1",
        "id": build_packet_id("hp"),
        "created_at": now_iso,
        "reply_to": request_id,
        "decision": decision,
        "allowed_tags": tags if decision == "grant" else [],
        "action_summary": summary,
        "urgency": urgency,
        "task_id": task_id,
        "notes": [normalize_preview(item, max_chars=200) for item in notes if str(item).strip()][:8],
        "confidence": 0.74 if decision == "grant" else 0.58,
    }

    if decision == "grant" and token_entry is not None:
        payload["permit_token"] = str(token_entry.get("token") or "")
        payload["expires_at"] = str(token_entry.get("expires_at") or "")
        payload["max_uses"] = safe_int(token_entry.get("max_uses"), 1)

    return payload


def handle_preflight_request(
    preflight_tokens_path: Path,
    *,
    request: dict[str, Any],
    context: dict[str, Any],
    now_dt: datetime,
    now_iso: str,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Return (response_payload, issued_token_entry_or_none)."""

    tags = normalize_action_tags(request.get("action_tags"))
    summary = normalize_preview(str(request.get("summary") or ""), max_chars=240)
    urgency = str(request.get("urgency") or "normal").strip().lower()
    if urgency not in {"normal", "urgent_now", "emergency_override"}:
        urgency = "normal"

    ttl_seconds = clamp_int(safe_int(request.get("ttl_seconds"), 900), 60, 3600)
    max_uses = clamp_int(safe_int(request.get("max_uses"), 1), 1, 10)

    notes: list[str] = []

    invalid_tags = [tag for tag in tags if tag not in ALLOWED_PREFLIGHT_TAGS]
    if invalid_tags:
        notes.append("Denied: unknown action tag(s): " + ", ".join(invalid_tags))
        response = build_preflight_response(request=request, decision="deny", now_iso=now_iso, token_entry=None, notes=notes)
        return response, None

    # Optional context-based caution notes.
    signals = dedupe_strings([str(item) for item in list((context.get("signals") or []))])
    if signals:
        critical = any(sig in {"gate_breach", "integrity_check_failed", "json_fallback_non_forced"} for sig in signals)
        if critical and any(tag in {"scheduler_mutation", "future_plan_mutation"} for tag in tags):
            notes.append("Caution: critical stability signals present; prefer defer unless operator-approved.")
            ttl_seconds = min(ttl_seconds, 300)
            max_uses = 1

    state = load_preflight_tokens(preflight_tokens_path)
    state = prune_preflight_tokens(state, now_dt)

    token_entry = issue_preflight_token(
        state,
        request_id=str(request.get("id") or ""),
        action_tags=tags,
        action_summary=summary,
        urgency=urgency,
        ttl_seconds=ttl_seconds,
        max_uses=max_uses,
        now_dt=now_dt,
    )
    write_json(preflight_tokens_path, state)

    notes.append("Grant: attach this token to the next restricted action, then consume it.")

    response = build_preflight_response(request=request, decision="grant", now_iso=now_iso, token_entry=token_entry, notes=notes)
    return response, token_entry


def write_main_prompt_loader_snapshot(
    loader_path: Path,
    *,
    latest_payload: dict[str, Any],
    run_mode: str,
    run_reason: str,
    contract_json_path: Path,
    contract_md_path: Path,
    preflight_tokens_path: Path,
) -> None:
    generated_at = to_iso(now_utc())
    latest_kind = str(latest_payload.get("kind") or "")
    latest_id = str(latest_payload.get("id") or "")
    latest_topic = str(latest_payload.get("topic") or "")
    latest_question = str(latest_payload.get("question_for_main") or "")
    latest_recommendation = str(latest_payload.get("recommendation") or "")
    latest_created = str(latest_payload.get("created_at") or "")

    proposals_raw = latest_payload.get("proposals")
    proposals = proposals_raw if isinstance(proposals_raw, list) else []
    proposal_titles = [
        str(item.get("title") or "")
        for item in proposals
        if isinstance(item, dict) and str(item.get("title") or "").strip()
    ]

    payload = {
        "kind": "headvoice_main_prompt_loader_payload_v1",
        "generated_at": generated_at,
        "run": {
            "mode": run_mode,
            "reason": run_reason,
        },
        "latest": {
            "kind": latest_kind,
            "id": latest_id,
            "created_at": latest_created,
            "topic": latest_topic,
            "question_for_main": latest_question,
            "recommendation": latest_recommendation,
            "proposal_titles": proposal_titles,
        },
        "contract": {
            "json_path": str(contract_json_path),
            "md_path": str(contract_md_path),
        },
        "preflight": {
            "tokens_path": str(preflight_tokens_path),
            "required_tags": sorted(ALLOWED_PREFLIGHT_TAGS),
        },
        "decision_contract": [
            "Main remains authoritative: accept / reject / defer.",
            "Hard rule (M2): require a fresh headvoice preflight token before restricted actions.",
        ],
    }

    loader_path.parent.mkdir(parents=True, exist_ok=True)
    if loader_path.suffix.lower() == ".json":
        write_json(loader_path, payload)
        return

    lines = [
        "# Headvoice Auto-Main Consumption Snapshot",
        "",
        f"Generated: {generated_at}",
        f"Run mode: {run_mode}",
        f"Run reason: {run_reason}",
        "",
        "## Latest headvoice artifact",
        f"- kind: `{latest_kind}`",
        f"- id: `{latest_id}`",
    ]
    if latest_created:
        lines.append(f"- created_at: `{latest_created}`")
    if latest_topic:
        lines.append(f"- topic: `{latest_topic}`")
    if proposal_titles:
        lines.append("- proposals:")
        for title in proposal_titles[:8]:
            lines.append(f"  - {title}")
    if latest_question:
        lines.extend(["", "## Question for main", latest_question])
    if latest_recommendation:
        lines.extend(["", "## Recommendation", latest_recommendation])

    lines.extend(
        [
            "",
            "## Contract handoff",
            f"- JSON: `{contract_json_path}`",
            f"- Markdown: `{contract_md_path}`",
            "- Main remains final arbiter: accept / reject / defer.",
            "",
            "## Hard preflight (M2)",
            "- Before restricted actions, require a fresh preflight token.",
            f"- Tokens file: `{preflight_tokens_path}`",
        ]
    )

    loader_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def write_main_contract_snapshot(
    headvoice_dir: Path,
    *,
    latest_payload: dict[str, Any],
    run_mode: str,
    run_reason: str,
    default_roundtrip_budget: int,
    workspace: Path,
    preflight_tokens_path: Path,
) -> tuple[Path, Path]:
    contract_json_path = headvoice_dir / "main_contract_latest.json"
    contract_md_path = headvoice_dir / "main_contract_latest.md"

    latest_kind = str(latest_payload.get("kind") or "")
    latest_id = str(latest_payload.get("id") or "")
    latest_created = str(latest_payload.get("created_at") or "")
    latest_topic = str(latest_payload.get("topic") or "")
    latest_question = str(latest_payload.get("question_for_main") or "")
    latest_recommendation = str(latest_payload.get("recommendation") or "")

    proposals_raw = latest_payload.get("proposals")
    proposals = proposals_raw if isinstance(proposals_raw, list) else []
    proposal_titles = [
        str(item.get("title") or "")
        for item in proposals
        if isinstance(item, dict) and str(item.get("title") or "").strip()
    ]

    latest_budget = safe_int(latest_payload.get("max_roundtrip_budget"), default_roundtrip_budget)
    effective_budget = max(1, min(max(1, default_roundtrip_budget), max(1, latest_budget)))

    contract_json = {
        "kind": "headvoice_main_contract_v2",
        "generated_at": to_iso(now_utc()),
        "run": {
            "mode": run_mode,
            "reason": run_reason,
        },
        "latest": {
            "kind": latest_kind,
            "id": latest_id,
            "created_at": latest_created,
            "topic": latest_topic,
            "question_for_main": latest_question,
            "recommendation": latest_recommendation,
            "max_roundtrip_budget": latest_budget,
            "proposal_titles": proposal_titles,
        },
        "main_actions": [
            "Main remains authoritative: accept / reject / defer.",
            "If deeper debate is needed, append one headvoice_query_v1 row to inbox.jsonl.",
            "Keep max_roundtrip_remaining bounded by default unless a valid debate token exists.",
            "Hard preflight (M2): before restricted actions (brain_body_access / future_plan_mutation / scheduler_mutation), obtain a fresh headvoice_preflight_v1 permit token.",
        ],
        "query_template": {
            "kind": "headvoice_query_v1",
            "id": "hq_<uuid>",
            "created_at": "<ISO-8601-Z>",
            "question": "<challenge or clarify>",
            "max_roundtrip_remaining": effective_budget,
        },
        "preflight_template": {
            "kind": "headvoice_preflight_v1",
            "id": "hp_<uuid>",
            "created_at": "<ISO-8601-Z>",
            "action_tags": sorted(ALLOWED_PREFLIGHT_TAGS),
            "summary": "<what main intends to do>",
            "urgency": "normal",
            "ttl_seconds": 900,
            "max_uses": 1,
        },
        "preflight_tokens_path": str(preflight_tokens_path),
    }
    write_json(contract_json_path, contract_json)

    helper = workspace / "brain" / "tools" / "headvoice_query_append.py"
    preflight_helper = workspace / "brain" / "tools" / "headvoice_query_append.py"

    lines = [
        "# Headvoice Main Contract Snapshot",
        "",
        f"Generated: {contract_json['generated_at']}",
        f"Run mode: {run_mode}",
        f"Run reason: {run_reason}",
        "",
        "## Latest headvoice artifact",
        f"- kind: `{latest_kind}`",
        f"- id: `{latest_id}`",
        f"- created_at: `{latest_created}`",
    ]

    if latest_topic:
        lines.append(f"- topic: `{latest_topic}`")

    if proposal_titles:
        lines.append("- proposals:")
        for title in proposal_titles[:8]:
            lines.append(f"  - {title}")

    if latest_question:
        lines.extend(["", "## Question for main", latest_question])

    if latest_recommendation:
        lines.extend(["", "## Recommendation", latest_recommendation])

    lines.extend(
        [
            "",
            "## Main decision contract",
            "- Main is final arbiter: accept / reject / defer.",
            "- For follow-up debate, append one bounded query:",
            f"  `python \"{helper}\" --workspace \"{workspace}\" --kind query --question \"<question>\" --max-roundtrip-remaining {effective_budget}`",
            "",
            "## Hard preflight (M2)",
            "- Before restricted actions, obtain a fresh preflight token:",
            f"  `python \"{preflight_helper}\" --workspace \"{workspace}\" --kind preflight --summary \"<action>\" --action-tags brain_body_access`",
            f"- Tokens file: `{preflight_tokens_path}`",
        ]
    )

    contract_md_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return contract_json_path, contract_md_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Headvoice mailbox tick")
    parser.add_argument("--workspace", default=r"C:\\OpenClaw Brain FastLane\\workspace")
    parser.add_argument("--profile", default="fastlane")
    parser.add_argument("--state-root", default="")
    parser.add_argument("--main-session-key", default="agent:main:main")
    parser.add_argument("--idle-minutes", type=int, default=60)
    parser.add_argument("--cooldown-minutes", type=int, default=60)
    parser.add_argument("--default-roundtrip-budget", type=int, default=2)
    parser.add_argument("--token-budget-max", type=int, default=6)
    parser.add_argument("--context-path", default="")
    parser.add_argument("--context-json", default="")
    parser.add_argument("--main-prompt-loader-path", default="")
    parser.add_argument("--thread-stale-minutes", type=int, default=DEFAULT_THREAD_STALE_MINUTES)
    parser.add_argument("--source", default="body_v1.internal_voice_tick")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace)
    now_dt = now_utc()
    now_iso = to_iso(now_dt)

    headvoice_dir = workspace / "brain" / "_state" / "body" / "headvoice"
    outbox_path = headvoice_dir / "outbox.jsonl"
    latest_path = headvoice_dir / "latest.json"
    inbox_path = headvoice_dir / "inbox.jsonl"
    consumed_path = headvoice_dir / "consumed.json"
    meta_path = headvoice_dir / "meta.json"
    token_path = headvoice_dir / "debate_token.json"
    runlog_path = headvoice_dir / "runlog.jsonl"

    thinking_state_path = headvoice_dir / "thinking_state.json"
    suspended_threads_path = headvoice_dir / "suspended_threads.jsonl"
    resume_queue_path = headvoice_dir / "resume_queue.jsonl"
    preflight_tokens_path = headvoice_dir / "preflight_tokens.json"

    last_user_activity_path = workspace / "brain" / "_state" / "body" / "last_user_activity.json"

    ensure_file(outbox_path)
    ensure_file(inbox_path)
    ensure_file(runlog_path)
    ensure_file(suspended_threads_path)
    ensure_file(resume_queue_path)

    context = load_context(args)

    session_id, session_file = resolve_main_session_file(
        args.profile,
        args.main_session_key,
        state_root_override=str(args.state_root or ""),
    )

    latest_user = (
        latest_role_message(session_file, "user")
        if session_file
        else {"timestamp": "", "epochMs": 0, "messageId": "", "text": ""}
    )

    # Track last user activity.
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

    meta = load_json(
        meta_path,
        default={
            "kind": "headvoice_meta_v1",
            "last_unsolicited_ts": "",
            "last_packet_id": "",
            "last_packet_hash": "",
            "cooldown_minutes": max(1, safe_int(args.cooldown_minutes, 60)),
            "answeredQueryIds": [],
            "processedInboxIds": [],
        },
    )

    answered_query_ids_list = [str(item) for item in list(meta.get("answeredQueryIds") or []) if str(item).strip()]
    processed_inbox_ids_list = [str(item) for item in list(meta.get("processedInboxIds") or []) if str(item).strip()]

    answered_ids = set(answered_query_ids_list)
    processed_ids = set(processed_inbox_ids_list) | answered_ids

    pending_inbox, inbox_schema_issue = latest_pending_inbox_message(inbox_path, processed_ids)

    mode = "noop"
    reason = "not_triggered"
    emitted: dict[str, Any] | None = None
    schema_issue = dict(inbox_schema_issue or {}) if isinstance(inbox_schema_issue, dict) else None

    thinking = normalize_thinking_state(load_json(thinking_state_path, default={}))

    default_roundtrip_budget = max(1, safe_int(args.default_roundtrip_budget, 2))
    token_budget_max = max(default_roundtrip_budget, safe_int(args.token_budget_max, 6))

    token_state = load_json(token_path)

    pending_inbox_kind = str((pending_inbox or {}).get("kind") or "")
    pending_inbox_id = str((pending_inbox or {}).get("id") or "")

    if schema_issue is None and pending_inbox is not None:
        if pending_inbox_kind == "headvoice_interrupt_v1":
            thinking, emitted, did_suspend = suspend_thinking_state(
                thinking_state_path,
                suspended_threads_path,
                resume_queue_path,
                thinking=thinking,
                interrupt_request=pending_inbox,
                now_iso=now_iso,
                now_dt=now_dt,
                stale_minutes=max(5, safe_int(args.thread_stale_minutes, DEFAULT_THREAD_STALE_MINUTES)),
            )
            emit_ok, emit_reasons = emit_outbox_packet(outbox_path, latest_path, emitted)
            if not emit_ok:
                schema_issue = {
                    "code": "schema_invalid_outbox_interrupt",
                    "detail": ",".join(emit_reasons),
                    "kind": str(emitted.get("kind") or "headvoice_interrupt_v1"),
                    "direction": "outbox",
                }
                emitted = None
            else:
                mode = "interrupt"
                reason = "suspended_active_thread" if did_suspend else "interrupt_noop"
                processed_inbox_ids_list = append_unique_tail(processed_inbox_ids_list, pending_inbox_id, max_len=500)

        elif pending_inbox_kind == "headvoice_task_complete_v1":
            thinking, emitted = handle_task_complete(
                thinking_state_path,
                suspended_threads_path,
                resume_queue_path,
                thinking=thinking,
                task_complete_request=pending_inbox,
                now_iso=now_iso,
            )
            emit_ok, emit_reasons = emit_outbox_packet(outbox_path, latest_path, emitted)
            if not emit_ok:
                schema_issue = {
                    "code": "schema_invalid_outbox_resume_note",
                    "detail": ",".join(emit_reasons),
                    "kind": str(emitted.get("kind") or "headvoice_resume_note_v1"),
                    "direction": "outbox",
                }
                emitted = None
            else:
                mode = "resume_note"
                reason = "resume_note_emitted"
                processed_inbox_ids_list = append_unique_tail(processed_inbox_ids_list, pending_inbox_id, max_len=500)

        elif pending_inbox_kind == "headvoice_preflight_v1":
            emitted, _token_entry = handle_preflight_request(
                preflight_tokens_path,
                request=pending_inbox,
                context=context,
                now_dt=now_dt,
                now_iso=now_iso,
            )
            emit_ok, emit_reasons = emit_outbox_packet(outbox_path, latest_path, emitted)
            if not emit_ok:
                schema_issue = {
                    "code": "schema_invalid_outbox_preflight",
                    "detail": ",".join(emit_reasons),
                    "kind": str(emitted.get("kind") or "headvoice_preflight_v1"),
                    "direction": "outbox",
                }
                emitted = None
            else:
                mode = "preflight"
                reason = "preflight_issued" if str(emitted.get("decision") or "") == "grant" else "preflight_denied"
                processed_inbox_ids_list = append_unique_tail(processed_inbox_ids_list, pending_inbox_id, max_len=500)

        elif pending_inbox_kind == "headvoice_query_v1":
            remaining = safe_int(pending_inbox.get("max_roundtrip_remaining"), default_roundtrip_budget)
            token_allowed = True
            if remaining > default_roundtrip_budget:
                token_allowed = token_state_allows(token_state, now_dt)

            emitted = build_reply_packet(
                query=pending_inbox,
                context=context,
                default_roundtrip_budget=default_roundtrip_budget,
                token_allowed=token_allowed,
            )
            emit_ok, emit_reasons = emit_outbox_packet(outbox_path, latest_path, emitted)
            if not emit_ok:
                schema_issue = {
                    "code": "schema_invalid_outbox_reply",
                    "detail": ",".join(emit_reasons),
                    "kind": str(emitted.get("kind") or "headvoice_reply_v1"),
                    "direction": "outbox",
                }
                emitted = None
            else:
                answered_query_ids_list = append_unique_tail(answered_query_ids_list, pending_inbox_id, max_len=200)
                processed_inbox_ids_list = append_unique_tail(processed_inbox_ids_list, pending_inbox_id, max_len=500)
                if remaining > default_roundtrip_budget and token_allowed:
                    apply_token_budget(token_path, token_state)
                mode = "reply"
                reason = "answered_pending_query"

    elif schema_issue is None:
        min_idle = max(5, safe_int(args.idle_minutes, 60))
        cooldown_minutes = max(1, safe_int(meta.get("cooldown_minutes"), safe_int(args.cooldown_minutes, 60)))
        last_unsolicited_ts = parse_iso(meta.get("last_unsolicited_ts"))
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
            emitted = build_unsolicited_packet(
                idle_minutes=idle_minutes,
                user_preview=sanitized_user_preview(str(latest_user.get("text") or ""), max_chars=180),
                context=context,
                default_roundtrip_budget=default_roundtrip_budget,
            )
            fingerprint = packet_hash(emitted)
            if fingerprint and fingerprint == str(meta.get("last_packet_hash") or ""):
                mode = "noop"
                reason = "deduped_packet"
                emitted = None
            else:
                emit_ok, emit_reasons = emit_outbox_packet(outbox_path, latest_path, emitted)
                if not emit_ok:
                    schema_issue = {
                        "code": "schema_invalid_outbox_packet",
                        "detail": ",".join(emit_reasons),
                        "kind": str(emitted.get("kind") or "headvoice_packet_v1"),
                        "direction": "outbox",
                    }
                    emitted = None
                else:
                    meta["last_unsolicited_ts"] = now_iso
                    meta["last_packet_id"] = str(emitted.get("id") or "")
                    meta["last_packet_hash"] = fingerprint
                    mode = "unsolicited"
                    reason = "idle_triggered_packet"

    # Update thinking_state for packet/reply emissions.
    if isinstance(emitted, dict) and str(emitted.get("kind") or "") in {"headvoice_packet_v1", "headvoice_reply_v1"}:
        thinking = update_thinking_state_from_payload(thinking_state_path, thinking, payload=emitted, now_iso=now_iso)

    # Schema failures => bounded diagnostic and FAIL tick.
    if schema_issue is not None:
        issue_code = str(schema_issue.get("code") or "schema_validation_failed")
        issue_detail = str(schema_issue.get("detail") or "schema validation failure")
        issue_kind = str(schema_issue.get("kind") or "unknown")
        issue_direction = str(schema_issue.get("direction") or "inbox")
        issue_fingerprint = hashlib.sha256(
            f"{issue_code}|{issue_detail}|{issue_direction}|{issue_kind}".encode("utf-8", errors="replace")
        ).hexdigest()

        last_issue_fingerprint = str(meta.get("lastSchemaIssueFingerprint") or "")
        diagnostic_emitted = False
        diagnostic_payload: dict[str, Any] | None = None

        if issue_fingerprint != last_issue_fingerprint:
            diagnostic_payload = build_diagnostic_packet(
                error_code=issue_code,
                detail=issue_detail,
                related_direction=issue_direction,
                related_kind=issue_kind,
            )
            diag_ok, diag_reasons = emit_outbox_packet(outbox_path, latest_path, diagnostic_payload)
            if diag_ok:
                emitted = diagnostic_payload
                diagnostic_emitted = True
            else:
                issue_detail = issue_detail + "; diagnostic_emit_failed=" + ",".join(diag_reasons)

        meta["lastSchemaIssueFingerprint"] = issue_fingerprint
        meta["lastSchemaIssueAt"] = now_iso
        if diagnostic_emitted and diagnostic_payload is not None:
            meta["lastSchemaDiagnosticId"] = str(diagnostic_payload.get("id") or "")

        mode = "diagnostic"
        reason = f"schema_validation_failed:{issue_code}"
        if not diagnostic_emitted:
            reason += ":deduped_or_emit_failed"

    meta["kind"] = "headvoice_meta_v1"
    meta["cooldown_minutes"] = max(1, safe_int(meta.get("cooldown_minutes"), safe_int(args.cooldown_minutes, 60)))
    meta["answeredQueryIds"] = answered_query_ids_list[-200:]
    meta["processedInboxIds"] = processed_inbox_ids_list[-500:]
    meta["lastRunAt"] = now_iso
    meta["lastRunMode"] = mode
    meta["lastRunReason"] = reason
    meta["defaultRoundtripBudget"] = default_roundtrip_budget
    meta["tokenBudgetMax"] = token_budget_max
    write_json(meta_path, meta)

    latest_for_contract = emitted if isinstance(emitted, dict) else load_json(latest_path)
    contract_json_path, contract_md_path = write_main_contract_snapshot(
        headvoice_dir,
        latest_payload=latest_for_contract,
        run_mode=mode,
        run_reason=reason,
        default_roundtrip_budget=default_roundtrip_budget,
        workspace=workspace,
        preflight_tokens_path=preflight_tokens_path,
    )

    consumed_state = normalize_consumed_state(load_json(consumed_path, default={}))
    auto_main_consumption: dict[str, Any] = {
        "enabled": False,
        "path": "",
        "status": "disabled",
        "reason": "not_configured",
        "consumedId": "",
    }

    loader_path = resolve_optional_path(workspace, str(args.main_prompt_loader_path or ""))
    if loader_path is not None:
        auto_main_consumption["enabled"] = True
        auto_main_consumption["path"] = str(loader_path)
        latest_id = str((latest_for_contract or {}).get("id") or "")
        already_consumed = latest_id and latest_id == str(consumed_state.get("last_consumed_id") or "")
        if not latest_id:
            auto_main_consumption["status"] = "noop"
            auto_main_consumption["reason"] = "no_latest_id"
        elif already_consumed:
            auto_main_consumption["status"] = "noop"
            auto_main_consumption["reason"] = "already_consumed"
            auto_main_consumption["consumedId"] = latest_id
        else:
            try:
                write_main_prompt_loader_snapshot(
                    loader_path,
                    latest_payload=latest_for_contract,
                    run_mode=mode,
                    run_reason=reason,
                    contract_json_path=contract_json_path,
                    contract_md_path=contract_md_path,
                    preflight_tokens_path=preflight_tokens_path,
                )
                consumed_state["last_consumed_id"] = latest_id
                consumed_state["last_consumed_at"] = now_iso
                consumed_state["last_loader_path"] = str(loader_path)
                consumed_state["last_loader_status"] = "consumed"
                auto_main_consumption["status"] = "consumed"
                auto_main_consumption["reason"] = "new_packet_consumed"
                auto_main_consumption["consumedId"] = latest_id
            except Exception as exc:
                consumed_state["last_loader_path"] = str(loader_path)
                consumed_state["last_loader_status"] = "failed"
                auto_main_consumption["status"] = "fail"
                auto_main_consumption["reason"] = f"loader_write_failed:{exc}"
                auto_main_consumption["consumedId"] = latest_id

    write_json(consumed_path, consumed_state)
    auto_consumption_failed = str(auto_main_consumption.get("status") or "").lower() == "fail"
    result_status = "FAIL" if auto_consumption_failed or schema_issue is not None else "PASS"

    pending_query_kind = pending_inbox_kind if pending_inbox_kind == "headvoice_query_v1" else ""
    pending_query_id = pending_inbox_id if pending_inbox_kind == "headvoice_query_v1" else ""

    runlog_row = {
        "at": now_iso,
        "source": str(args.source or "headvoice-mailbox-tick"),
        "mode": mode,
        "reason": reason,
        "idleMinutes": idle_minutes,
        "lastUserActivityTs": str(last_user_activity.get("ts") or ""),
        "pendingInboxKind": pending_inbox_kind,
        "pendingInboxId": pending_inbox_id,
        "pendingQueryKind": pending_query_kind,
        "pendingQueryId": pending_query_id,
        "emittedId": str((emitted or {}).get("id") or ""),
        "sessionId": session_id,
        "thinkingStatePath": str(thinking_state_path),
        "suspendedThreadsPath": str(suspended_threads_path),
        "resumeQueuePath": str(resume_queue_path),
        "preflightTokensPath": str(preflight_tokens_path),
        "mainContractJsonPath": str(contract_json_path),
        "mainContractMdPath": str(contract_md_path),
        "mainPromptLoaderPath": str(auto_main_consumption.get("path") or ""),
        "autoMainConsumption": auto_main_consumption,
        "schemaIssue": schema_issue or {},
        "status": result_status,
    }
    append_jsonl(runlog_path, runlog_row)

    result = {
        "status": result_status,
        "mode": mode,
        "reason": reason,
        "idleMinutes": idle_minutes,
        "stateRoot": str(args.state_root or ""),
        "lastUserActivityUpdated": last_user_updated,
        "pendingInboxKind": pending_inbox_kind,
        "pendingInboxId": pending_inbox_id,
        "pendingQueryKind": pending_query_kind,
        "pendingQueryId": pending_query_id,
        "emittedId": str((emitted or {}).get("id") or ""),
        "outboxPath": str(outbox_path),
        "latestPath": str(latest_path),
        "metaPath": str(meta_path),
        "consumedPath": str(consumed_path),
        "runlogPath": str(runlog_path),
        "thinkingStatePath": str(thinking_state_path),
        "suspendedThreadsPath": str(suspended_threads_path),
        "resumeQueuePath": str(resume_queue_path),
        "preflightTokensPath": str(preflight_tokens_path),
        "lastUserActivityPath": str(last_user_activity_path),
        "mainContractJsonPath": str(contract_json_path),
        "mainContractMdPath": str(contract_md_path),
        "autoMainConsumption": auto_main_consumption,
        "schemaIssue": schema_issue or {},
    }

    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
