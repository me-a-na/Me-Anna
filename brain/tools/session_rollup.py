#!/usr/bin/env python3
"""Create a human-readable session rollup from OpenClaw JSONL transcripts.

Writes on trigger:
- memory/session-rollups/YYYY-MM-DD/<timestamp>-session-rollup.md
- appends an index line to memory/YYYY-MM-DD.md

Trigger behavior (default):
- Save once per new assistant reply (final reply style), not per tool call.
- No-op when conversation is unchanged.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass
class SessionEntry:
    key: str
    session_id: str
    updated_at_ms: int | None
    transcript_path: Path | None


@dataclass
class TranscriptStats:
    user_messages: int = 0
    assistant_messages: int = 0
    text_chars: int = 0
    last_assistant_ts: str = ""
    last_message_ts: str = ""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate OpenClaw session rollup markdown")
    parser.add_argument("--workspace", required=True, help="Workspace root (e.g. C:/OpenClaw Brain FastLane/workspace)")
    parser.add_argument("--state-dir", default=None, help="OpenClaw state dir (default: ~/.openclaw-fastlane)")
    parser.add_argument("--agent-id", default="main", help="Agent id (default: main)")
    parser.add_argument("--max-sessions", type=int, default=12, help="Max sessions to include")
    parser.add_argument("--max-messages-per-session", type=int, default=10, help="Max recent turns per session")
    parser.add_argument("--max-text-chars", type=int, default=320, help="Max chars per message")
    parser.add_argument("--include-cron", action="store_true", help="Include cron/heartbeat sessions")
    parser.add_argument(
        "--state-file",
        default="brain/_state/body/session-rollup-state.json",
        help="Workspace-relative state file for no-op detection",
    )
    parser.add_argument(
        "--trigger-mode",
        choices=["assistant", "chars", "either"],
        default="assistant",
        help="assistant=save on new assistant replies; chars=save on char delta; either=OR",
    )
    parser.add_argument("--min-new-chars", type=int, default=100000, help="Char threshold when trigger-mode uses chars")
    parser.add_argument("--force", action="store_true", help="Force write regardless of trigger")
    parser.add_argument("--dry-run", action="store_true", help="Compute output but do not write files")
    return parser.parse_args()


def default_state_dir() -> Path:
    return Path.home() / ".openclaw-fastlane"


def to_iso(ms: int | None) -> str:
    if not ms:
        return "unknown"
    return datetime.fromtimestamp(ms / 1000, tz=UTC).isoformat()


def parse_iso(value: str) -> datetime | None:
    raw = (value or "").strip()
    if not raw:
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def later_iso(a: str, b: str) -> str:
    da = parse_iso(a)
    db = parse_iso(b)
    if da and db:
        return a if da >= db else b
    if da:
        return a
    if db:
        return b
    return a or b


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def resolve_transcript(sessions_dir: Path, session_id: str) -> Path | None:
    exact = sessions_dir / f"{session_id}.jsonl"
    if exact.exists():
        return exact
    matches = sorted(sessions_dir.glob(f"{session_id}*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    return matches[0] if matches else None


def load_sessions(index_path: Path, include_cron: bool) -> list[SessionEntry]:
    raw = read_json(index_path, default={})
    sessions_dir = index_path.parent
    out: list[SessionEntry] = []
    if not isinstance(raw, dict):
        return out

    for key, value in raw.items():
        if not isinstance(value, dict):
            continue
        session_id = value.get("sessionId")
        if not isinstance(session_id, str) or not session_id:
            continue
        if not include_cron and (":cron:" in key or "heartbeat" in key):
            continue
        entry = SessionEntry(
            key=key,
            session_id=session_id,
            updated_at_ms=value.get("updatedAt") if isinstance(value.get("updatedAt"), int) else None,
            transcript_path=resolve_transcript(sessions_dir, session_id),
        )
        out.append(entry)

    out.sort(key=lambda e: (e.updated_at_ms or 0), reverse=True)
    return out


def extract_recent_messages_and_stats(path: Path, limit: int) -> tuple[list[dict[str, str]], TranscriptStats]:
    messages: list[dict[str, str]] = []
    stats = TranscriptStats()

    with path.open("r", encoding="utf-8", errors="ignore") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except Exception:
                continue
            if row.get("type") != "message":
                continue
            msg = row.get("message")
            if not isinstance(msg, dict):
                continue
            role = msg.get("role")
            if role not in ("user", "assistant"):
                continue

            parts = msg.get("content")
            if not isinstance(parts, list):
                continue
            text_parts: list[str] = []
            for part in parts:
                if not isinstance(part, dict):
                    continue
                if part.get("type") != "text":
                    continue
                text = part.get("text")
                if isinstance(text, str) and text.strip():
                    text_parts.append(text.strip())
            if not text_parts:
                continue

            ts = str(row.get("timestamp") or "")
            text = "\n".join(text_parts).strip()
            stats.text_chars += len(text)
            stats.last_message_ts = later_iso(stats.last_message_ts, ts)

            if role == "user":
                stats.user_messages += 1
            else:
                stats.assistant_messages += 1
                stats.last_assistant_ts = later_iso(stats.last_assistant_ts, ts)

            messages.append({"timestamp": ts, "role": role, "text": text})

    if len(messages) > limit:
        messages = messages[-limit:]
    return messages, stats


def clip(text: str, max_chars: int) -> str:
    text = " ".join(text.split())
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1] + "…"


def render_rollup(
    entries: list[SessionEntry],
    max_messages: int,
    max_text_chars: int,
    index_path: Path,
) -> tuple[str, int, int, TranscriptStats]:
    now = datetime.now(tz=UTC).isoformat()
    lines: list[str] = []
    lines.append(f"# Session Rollup ({now})")
    lines.append("")
    lines.append(f"- Source index: `{index_path}`")
    lines.append(f"- Sessions included: {len(entries)}")
    lines.append("")

    total_messages = 0
    sessions_with_messages = 0
    agg = TranscriptStats()

    for idx, entry in enumerate(entries, start=1):
        lines.append(f"## {idx}. `{entry.key}`")
        lines.append(f"- Session ID: `{entry.session_id}`")
        lines.append(f"- Updated: `{to_iso(entry.updated_at_ms)}`")

        if entry.transcript_path is None:
            lines.append("- Transcript: _missing_")
            lines.append("")
            continue

        lines.append(f"- Transcript: `{entry.transcript_path}`")
        recent, stats = extract_recent_messages_and_stats(entry.transcript_path, max_messages)

        agg.user_messages += stats.user_messages
        agg.assistant_messages += stats.assistant_messages
        agg.text_chars += stats.text_chars
        agg.last_assistant_ts = later_iso(agg.last_assistant_ts, stats.last_assistant_ts)
        agg.last_message_ts = later_iso(agg.last_message_ts, stats.last_message_ts)

        if not recent:
            lines.append("- Recent turns: _none found_")
            lines.append("")
            continue

        sessions_with_messages += 1
        total_messages += len(recent)
        lines.append("")
        lines.append("### Recent turns")
        for turn in recent:
            ts = turn.get("timestamp") or ""
            role = turn.get("role") or "?"
            text = clip(turn.get("text") or "", max_text_chars)
            lines.append(f"- `{ts}` **{role}**: {text}")
        lines.append("")

    body = "\n".join(lines).rstrip() + "\n"
    return body, sessions_with_messages, total_messages, agg


def ensure_daily_log(daily_path: Path) -> None:
    if daily_path.exists():
        return
    today = daily_path.stem
    daily_path.parent.mkdir(parents=True, exist_ok=True)
    daily_path.write_text(f"# Memory Log — {today}\n\n", encoding="utf-8")


def append_daily_index(daily_path: Path, rollup_rel_path: Path, sessions: int, messages: int) -> None:
    ensure_daily_log(daily_path)
    stamp = datetime.now(tz=UTC).strftime("%H:%M:%SZ")
    line = f"- {stamp} auto session rollup: `{rollup_rel_path.as_posix()}` ({sessions} sessions, {messages} turns)\n"
    with daily_path.open("a", encoding="utf-8") as handle:
        handle.write(line)


def should_write(
    trigger_mode: str,
    force: bool,
    delta_assistant: int,
    delta_chars: int,
    min_new_chars: int,
) -> bool:
    if force:
        return True
    assistant_trigger = delta_assistant > 0
    chars_trigger = delta_chars >= max(1, int(min_new_chars))
    if trigger_mode == "assistant":
        return assistant_trigger
    if trigger_mode == "chars":
        return chars_trigger
    return assistant_trigger or chars_trigger


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()
    state_dir = Path(args.state_dir).resolve() if args.state_dir else default_state_dir().resolve()

    index_path = state_dir / "agents" / args.agent_id / "sessions" / "sessions.json"
    if not index_path.exists():
        raise SystemExit(f"sessions index not found: {index_path}")

    all_entries = load_sessions(index_path=index_path, include_cron=args.include_cron)
    entries = all_entries[: max(args.max_sessions, 1)]

    markdown, sessions_with_messages, total_messages, agg = render_rollup(
        entries=entries,
        max_messages=max(args.max_messages_per_session, 1),
        max_text_chars=max(args.max_text_chars, 80),
        index_path=index_path,
    )

    state_file = Path(args.state_file)
    if not state_file.is_absolute():
        state_file = (workspace / state_file).resolve()
    prev = read_json(state_file, default={})
    prev_assistant = int(prev.get("assistantMessagesTotal", 0)) if isinstance(prev, dict) else 0
    prev_chars = int(prev.get("textCharsTotal", 0)) if isinstance(prev, dict) else 0

    delta_assistant = agg.assistant_messages - prev_assistant
    delta_chars = agg.text_chars - prev_chars

    do_write = should_write(
        trigger_mode=args.trigger_mode,
        force=bool(args.force),
        delta_assistant=delta_assistant,
        delta_chars=delta_chars,
        min_new_chars=max(1, int(args.min_new_chars)),
    )

    if args.dry_run:
        print(
            json.dumps(
                {
                    "status": "ok",
                    "saved": False,
                    "dryRun": True,
                    "triggerMode": args.trigger_mode,
                    "deltaAssistant": delta_assistant,
                    "deltaChars": delta_chars,
                    "wouldSave": do_write,
                },
                ensure_ascii=True,
            )
        )
        return 0

    if not do_write:
        print(
            json.dumps(
                {
                    "status": "ok",
                    "saved": False,
                    "reason": "no-new-final-reply-or-threshold",
                    "triggerMode": args.trigger_mode,
                    "deltaAssistant": delta_assistant,
                    "deltaChars": delta_chars,
                    "assistantMessagesTotal": agg.assistant_messages,
                    "textCharsTotal": agg.text_chars,
                },
                ensure_ascii=True,
            )
        )
        return 0

    now = datetime.now(tz=UTC)
    day = now.strftime("%Y-%m-%d")
    stamp = now.strftime("%Y-%m-%dT%H-%M-%SZ")

    out_dir = workspace / "memory" / "session-rollups" / day
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{stamp}-session-rollup.md"
    out_file.write_text(markdown, encoding="utf-8")

    daily_path = workspace / "memory" / f"{day}.md"
    rollup_rel = out_file.relative_to(workspace)
    append_daily_index(daily_path=daily_path, rollup_rel_path=rollup_rel, sessions=sessions_with_messages, messages=total_messages)

    new_state = {
        "updatedAt": datetime.now(tz=UTC).isoformat().replace("+00:00", "Z"),
        "assistantMessagesTotal": agg.assistant_messages,
        "userMessagesTotal": agg.user_messages,
        "textCharsTotal": agg.text_chars,
        "lastAssistantTs": agg.last_assistant_ts,
        "lastMessageTs": agg.last_message_ts,
        "lastRollupPath": str(out_file),
        "triggerMode": args.trigger_mode,
        "minNewChars": int(args.min_new_chars),
    }
    write_json(state_file, new_state)

    print(
        json.dumps(
            {
                "status": "ok",
                "saved": True,
                "rollup": str(out_file),
                "daily": str(daily_path),
                "sessionsWithMessages": sessions_with_messages,
                "displayTurns": total_messages,
                "assistantMessagesTotal": agg.assistant_messages,
                "deltaAssistant": delta_assistant,
                "deltaChars": delta_chars,
                "stateFile": str(state_file),
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
