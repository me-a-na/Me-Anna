#!/usr/bin/env python3
"""Create a human-readable session rollup from OpenClaw JSONL transcripts.

Writes:
- memory/session-rollups/YYYY-MM-DD/<timestamp>-session-rollup.md
- appends an index line to memory/YYYY-MM-DD.md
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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate OpenClaw session rollup markdown")
    parser.add_argument("--workspace", required=True, help="Workspace root (e.g. C:/OpenClaw Brain FastLane/workspace)")
    parser.add_argument("--state-dir", default=None, help="OpenClaw state dir (default: ~/.openclaw-fastlane)")
    parser.add_argument("--agent-id", default="main", help="Agent id (default: main)")
    parser.add_argument("--max-sessions", type=int, default=12, help="Max sessions to include")
    parser.add_argument("--max-messages-per-session", type=int, default=8, help="Max recent turns per session")
    parser.add_argument("--max-text-chars", type=int, default=320, help="Max chars per message")
    parser.add_argument("--include-cron", action="store_true", help="Include cron/heartbeat sessions")
    parser.add_argument("--dry-run", action="store_true", help="Print output path only")
    return parser.parse_args()


def default_state_dir() -> Path:
    return Path.home() / ".openclaw-fastlane"


def to_iso(ms: int | None) -> str:
    if not ms:
        return "unknown"
    return datetime.fromtimestamp(ms / 1000, tz=UTC).isoformat()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_transcript(sessions_dir: Path, session_id: str) -> Path | None:
    exact = sessions_dir / f"{session_id}.jsonl"
    if exact.exists():
        return exact
    matches = sorted(sessions_dir.glob(f"{session_id}*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    return matches[0] if matches else None


def load_sessions(index_path: Path, include_cron: bool) -> list[SessionEntry]:
    raw = read_json(index_path)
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


def extract_recent_messages(path: Path, limit: int) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = []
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
            messages.append(
                {
                    "timestamp": str(row.get("timestamp") or ""),
                    "role": role,
                    "text": "\n".join(text_parts).strip(),
                }
            )
    if len(messages) <= limit:
        return messages
    return messages[-limit:]


def clip(text: str, max_chars: int) -> str:
    text = " ".join(text.split())
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1] + "…"


def render_rollup(entries: list[SessionEntry], max_messages: int, max_text_chars: int, index_path: Path) -> tuple[str, int, int]:
    now = datetime.now(tz=UTC).isoformat()
    lines: list[str] = []
    lines.append(f"# Session Rollup ({now})")
    lines.append("")
    lines.append(f"- Source index: `{index_path}`")
    lines.append(f"- Sessions included: {len(entries)}")
    lines.append("")

    total_messages = 0
    sessions_with_messages = 0

    for idx, entry in enumerate(entries, start=1):
        lines.append(f"## {idx}. `{entry.key}`")
        lines.append(f"- Session ID: `{entry.session_id}`")
        lines.append(f"- Updated: `{to_iso(entry.updated_at_ms)}`")
        if entry.transcript_path is None:
            lines.append("- Transcript: _missing_")
            lines.append("")
            continue
        lines.append(f"- Transcript: `{entry.transcript_path}`")

        recent = extract_recent_messages(entry.transcript_path, max_messages)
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
    return body, sessions_with_messages, total_messages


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


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()
    state_dir = Path(args.state_dir).resolve() if args.state_dir else default_state_dir().resolve()

    index_path = state_dir / "agents" / args.agent_id / "sessions" / "sessions.json"
    if not index_path.exists():
        raise SystemExit(f"sessions index not found: {index_path}")

    all_entries = load_sessions(index_path=index_path, include_cron=args.include_cron)
    entries = all_entries[: max(args.max_sessions, 1)]

    markdown, sessions_with_messages, total_messages = render_rollup(
        entries=entries,
        max_messages=max(args.max_messages_per_session, 1),
        max_text_chars=max(args.max_text_chars, 80),
        index_path=index_path,
    )

    now = datetime.now(tz=UTC)
    day = now.strftime("%Y-%m-%d")
    stamp = now.strftime("%Y-%m-%dT%H-%M-%SZ")

    out_dir = workspace / "memory" / "session-rollups" / day
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{stamp}-session-rollup.md"

    if args.dry_run:
        print(out_file)
        return 0

    out_file.write_text(markdown, encoding="utf-8")

    daily_path = workspace / "memory" / f"{day}.md"
    rollup_rel = out_file.relative_to(workspace)
    append_daily_index(daily_path=daily_path, rollup_rel_path=rollup_rel, sessions=sessions_with_messages, messages=total_messages)

    print(f"rollup: {out_file}")
    print(f"daily: {daily_path}")
    print(f"sessions_with_messages={sessions_with_messages} total_messages={total_messages}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
