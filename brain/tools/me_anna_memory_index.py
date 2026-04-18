from __future__ import annotations

import json
import os
import pathlib
import re
from datetime import date, datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

import dateparser
from dateparser.search import search_dates
import me_anna_recall_family


MEMORY_INDEX_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "memory-index-state.json"
MEMORY_EPISODIC_SUMMARIES_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "memory-episodic-summaries.json"
SDK_RUNTIME_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "sdk-runtime-state.json"
LIVE_CONTINUITY_FRONTIER_REL = pathlib.Path("brain") / "nodes" / "me-anna" / "memory" / "episodic" / "live-continuity-frontier.md"


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = re.sub(r"\s+", " ", coerce_text(value)).strip()
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return f"{text[: max(1, max_chars - 3)].rstrip()}..."


def normalize_visible_reply_text(value: Any) -> str:
    text = str(value or "")
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    out: list[str] = []
    previous_blank = False
    for line in lines:
        if not line:
            if previous_blank:
                continue
            out.append("")
            previous_blank = True
            continue
        out.append(line)
        previous_blank = False
    return "\n".join(out).strip()


def read_json(path: pathlib.Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(path: pathlib.Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def parse_iso(value: str) -> datetime | None:
    text = coerce_text(value)
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except Exception:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def timezone_or_utc(timezone_name: str) -> ZoneInfo:
    try:
        return ZoneInfo(coerce_text(timezone_name) or "UTC")
    except Exception:
        return ZoneInfo("UTC")


def format_iso_in_timezone(value: str, timezone_name: str) -> str:
    parsed = parse_iso(value)
    if parsed is None:
        return coerce_text(value)
    return parsed.astimezone(timezone_or_utc(timezone_name)).strftime("%Y-%m-%d %H:%M:%S")


def local_date_from_iso(value: str, timezone_name: str) -> date | None:
    parsed = parse_iso(value)
    if parsed is None:
        return None
    return parsed.astimezone(timezone_or_utc(timezone_name)).date()


def normalize_relative_window(
    prompt_text: str,
    *,
    timezone_name: str,
    reference_time_iso: str,
) -> dict[str, Any]:
    prompt = me_anna_recall_family.normalized_recall_prompt_text(prompt_text)
    lowered = prompt.lower()
    now_local_dt = (parse_iso(reference_time_iso) or datetime.now(timezone.utc)).astimezone(timezone_or_utc(timezone_name))
    if "oldest memory" in lowered or "oldest thing you remember" in lowered:
        return {
            "timeWindowClass": "oldest_available",
            "normalizedTimeWindow": "oldest_available",
            "requestedDates": [],
        }
    if "earlier this week" in lowered:
        week_start = now_local_dt.date() - timedelta(days=now_local_dt.weekday())
        dates = [week_start + timedelta(days=offset) for offset in range(max(0, (now_local_dt.date() - week_start).days - 2))]
        return {
            "timeWindowClass": "earlier_this_week",
            "normalizedTimeWindow": "earlier_this_week",
            "requestedDates": [str(item) for item in (dates or [week_start])],
        }
    if "last week" in lowered:
        week_start = now_local_dt.date() - timedelta(days=now_local_dt.weekday())
        last_week_start = week_start - timedelta(days=7)
        last_week_dates = [last_week_start + timedelta(days=offset) for offset in range(7)]
        return {
            "timeWindowClass": "last_week",
            "normalizedTimeWindow": "last_week",
            "requestedDates": [str(item) for item in last_week_dates],
        }
    if "today" in lowered or "so far today" in lowered:
        target = now_local_dt.date()
        return {
            "timeWindowClass": "today",
            "normalizedTimeWindow": str(target),
            "requestedDates": [str(target)],
        }
    if "yesterday" in lowered:
        target = now_local_dt.date() - timedelta(days=1)
        return {
            "timeWindowClass": "yesterday",
            "normalizedTimeWindow": str(target),
            "requestedDates": [str(target)],
        }
    if "two days ago" in lowered:
        target = now_local_dt.date() - timedelta(days=2)
        return {
            "timeWindowClass": "two_days_ago",
            "normalizedTimeWindow": str(target),
            "requestedDates": [str(target)],
        }
    relative_days = re.search(r"\b(\d+)\s+days?\s+ago\b", lowered)
    if relative_days:
        days = max(0, int(relative_days.group(1)))
        target = now_local_dt.date() - timedelta(days=days)
        return {
            "timeWindowClass": "relative_days_ago",
            "normalizedTimeWindow": str(target),
            "requestedDates": [str(target)],
        }
    iso_date_match = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", prompt)
    if iso_date_match:
        return {
            "timeWindowClass": "explicit_date",
            "normalizedTimeWindow": iso_date_match.group(1),
            "requestedDates": [iso_date_match.group(1)],
        }
    parser_settings = {
        "RELATIVE_BASE": now_local_dt,
        "TIMEZONE": timezone_name,
        "TO_TIMEZONE": timezone_name,
        "RETURN_AS_TIMEZONE_AWARE": True,
        "PREFER_DATES_FROM": "past",
    }
    parsed = None
    found = search_dates(prompt, settings=parser_settings, languages=["en"])
    if found:
        parsed = found[0][1]
    if parsed is None:
        parsed = dateparser.parse(prompt, settings=parser_settings)
    if parsed is not None:
        parsed_local = parsed.astimezone(timezone_or_utc(timezone_name))
        target_date = parsed_local.date()
        delta_days = (now_local_dt.date() - target_date).days
        if delta_days == 1:
            time_window_class = "yesterday"
        elif delta_days == 2:
            time_window_class = "two_days_ago"
        elif delta_days >= 0:
            time_window_class = "relative_days_ago"
        else:
            time_window_class = "explicit_date"
        return {
            "timeWindowClass": time_window_class,
            "normalizedTimeWindow": parsed_local.strftime("%Y-%m-%d"),
            "requestedDates": [str(target_date)],
        }
    return {
        "timeWindowClass": "recent_history_unspecified",
        "normalizedTimeWindow": "",
        "requestedDates": [],
    }


def deep_get(mapping: dict[str, Any] | None, path: list[str]) -> Any:
    current: Any = mapping if isinstance(mapping, dict) else {}
    for key in path:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


def session_entry_updated_at_ms(entry: dict[str, Any]) -> int:
    try:
        return int(entry.get("updatedAt") or 0)
    except Exception:
        return 0


def load_openclaw_memory_config(
    *,
    openclaw_config_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    config_path = openclaw_config_path if isinstance(openclaw_config_path, pathlib.Path) else pathlib.Path.home() / ".openclaw-fastlane" / "openclaw.json"
    cfg = read_json(config_path, {})
    return deep_get(cfg, ["agents", "defaults", "memorySearch"]) if isinstance(cfg, dict) else {}


def retrieval_backend_status(memory_cfg: dict[str, Any] | None) -> dict[str, Any]:
    cfg = memory_cfg if isinstance(memory_cfg, dict) else {}
    remote_cfg = cfg.get("remote") if isinstance(cfg.get("remote"), dict) else {}
    configured_provider = coerce_text(cfg.get("provider")) or "local"
    explicit_api_key = coerce_text(remote_cfg.get("apiKey"))
    env_api_key = coerce_text(os.environ.get("OPENAI_API_KEY"))
    configured = bool(explicit_api_key or env_api_key)
    return {
        "primaryRetrievalBackend": "controller_archive_hybrid",
        "primaryRetrievalBackendStatus": "configured",
        "primaryRetrievalBackendConfigured": True,
        "managedRetrievalBackend": "openai_file_search",
        "managedRetrievalBackendStatus": "configured" if configured else "optional_unconfigured_no_api_key",
        "managedRetrievalBackendConfigured": configured,
        "retrievalCredentialSource": "config.remote.apiKey" if explicit_api_key else "env:OPENAI_API_KEY" if env_api_key else "none",
        "localSemanticProvider": configured_provider,
        "localFallbackMode": coerce_text(cfg.get("fallback")) or "none",
        "extraPaths": [
            coerce_text(item)
            for item in (cfg.get("extraPaths") if isinstance(cfg.get("extraPaths"), list) else [])
            if coerce_text(item)
        ],
    }


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    raw = str(text or "")
    if not raw.startswith("---\n"):
        return {}, raw
    parts = raw.split("\n---\n", 1)
    if len(parts) != 2:
        return {}, raw
    frontmatter_raw = parts[0].splitlines()[1:]
    body = parts[1]
    frontmatter: dict[str, str] = {}
    for line in frontmatter_raw:
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        frontmatter[coerce_text(key)] = coerce_text(value)
    return frontmatter, body


def scan_node_corpus(workspace: pathlib.Path) -> dict[str, Any]:
    root = workspace / "brain" / "nodes"
    files = [item for item in root.rglob("*") if item.is_file()] if root.exists() else []
    files.sort(key=lambda item: item.stat().st_mtime, reverse=True)
    namespace_counts: dict[str, int] = {}
    for item in files:
        parts = item.relative_to(root).parts
        if not parts:
            continue
        namespace = parts[0]
        if namespace == "me-anna" and len(parts) > 1:
            namespace = f"{parts[0]}/{parts[1]}"
        elif namespace == "openclaw" and len(parts) > 1:
            namespace = f"{parts[0]}/{parts[1]}"
        namespace_counts[namespace] = int(namespace_counts.get(namespace, 0)) + 1
    latest = files[0] if files else None
    return {
        "root": str(root),
        "count": len(files),
        "latestPath": str(latest) if latest else "",
        "latestUpdatedAt": latest.stat().st_mtime if latest else 0,
        "latestUpdatedAtIso": datetime.fromtimestamp(latest.stat().st_mtime, timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z") if latest else "",
        "namespaces": namespace_counts,
    }


def _node_is_oldest_recall_candidate(root: pathlib.Path, path: pathlib.Path) -> bool:
    try:
        parts = path.relative_to(root).parts
    except Exception:
        return False
    if not parts:
        return False
    lowered_parts = [part.lower() for part in parts]
    filename = lowered_parts[-1]
    if lowered_parts[0] == "demo":
        return False
    if filename in {"test.md", "_template.md"}:
        return False
    if "auto-promote" in filename:
        return False
    return True


def _node_is_preferred_oldest_recall_candidate(root: pathlib.Path, path: pathlib.Path) -> bool:
    try:
        parts = path.relative_to(root).parts
    except Exception:
        return False
    if not parts:
        return False
    top = parts[0].lower()
    if top in {"user", "preferences", "lessons"}:
        return True
    if top == "me-anna":
        return True
    if top == "openclaw" and len(parts) > 1 and parts[1].lower() == "lessons":
        return True
    return False


def extract_oldest_node_memory(workspace: pathlib.Path, timezone_name: str) -> dict[str, Any]:
    root = workspace / "brain" / "nodes"
    if not root.exists():
        return {}
    candidates: list[pathlib.Path] = [path for path in root.rglob("*") if path.is_file() and _node_is_oldest_recall_candidate(root, path)]
    preferred = [path for path in candidates if _node_is_preferred_oldest_recall_candidate(root, path)]
    search_set = preferred or candidates
    best: dict[str, Any] = {}
    best_dt: datetime | None = None
    for path in search_set:
        try:
            raw = path.read_text(encoding="utf-8")
        except Exception:
            continue
        frontmatter, body = parse_frontmatter(raw)
        created_at = parse_iso(frontmatter.get("created_at", ""))
        if created_at is None:
            created_at = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)
        if best_dt is not None and created_at >= best_dt:
            continue
        title = coerce_text(frontmatter.get("title")) or path.stem
        body_lines = [line.strip() for line in body.splitlines() if line.strip() and not line.strip().startswith("#")]
        recalled_points = [normalize_preview(title, 180)]
        if body_lines:
            recalled_points.append(normalize_preview(body_lines[0], 180))
        best_dt = created_at
        best = {
            "sourceKind": "durable_node",
            "dateIso": created_at.replace(microsecond=0).astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
            "dateLocal": format_iso_in_timezone(created_at.isoformat().replace("+00:00", "Z"), timezone_name),
            "path": str(path),
            "label": title,
            "recalledPoints": recalled_points[:2],
            "summary": normalize_preview(" / ".join(recalled_points), 220),
        }
    return best


def collect_session_file_candidates(
    *,
    session_key: str,
    openclaw_state_dir: pathlib.Path | None = None,
    workspace: pathlib.Path | None = None,
    max_files: int = 24,
) -> list[dict[str, Any]]:
    state_dir = openclaw_state_dir if isinstance(openclaw_state_dir, pathlib.Path) else pathlib.Path.home() / ".openclaw-fastlane"
    sessions_dir = state_dir / "agents" / "main" / "sessions"
    sessions_store = read_json(sessions_dir / "sessions.json", {})
    runtime_state = read_json(workspace / SDK_RUNTIME_STATE_REL, {}) if isinstance(workspace, pathlib.Path) else {}
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()

    if isinstance(sessions_store, dict):
        entry = sessions_store.get(session_key) if isinstance(sessions_store.get(session_key), dict) else {}
        session_file = pathlib.Path(coerce_text(entry.get("sessionFile")))
        if session_file.exists():
            key = str(session_file).lower()
            seen.add(key)
            rows.append(
                {
                    "sessionKey": session_key,
                    "sessionFile": str(session_file),
                    "transportSessionId": coerce_text(entry.get("sessionId")),
                    "sourceKind": "live_session",
                    "updatedAt": session_entry_updated_at_ms(entry),
                }
            )

    latest_policy = runtime_state.get("latestMainTransportPolicy") if isinstance(runtime_state, dict) and isinstance(runtime_state.get("latestMainTransportPolicy"), dict) else {}
    policy_session_key = coerce_text(latest_policy.get("sessionKey"))
    policy_evidence = latest_policy.get("transportSessionEvidence") if isinstance(latest_policy.get("transportSessionEvidence"), dict) else {}
    policy_file = pathlib.Path(coerce_text(policy_evidence.get("sessionFile")))
    if policy_session_key == session_key and policy_file.exists():
        key = str(policy_file).lower()
        if key not in seen:
            seen.add(key)
            rows.append(
                {
                    "sessionKey": session_key,
                    "sessionFile": str(policy_file),
                    "transportSessionId": coerce_text(policy_evidence.get("transportSessionId")),
                    "sourceKind": "live_transport_evidence",
                    "updatedAt": 0,
                }
            )

    archives = runtime_state.get("mainTransportArchives") if isinstance(runtime_state, dict) and isinstance(runtime_state.get("mainTransportArchives"), list) else []
    for item in archives:
        if not isinstance(item, dict):
            continue
        if coerce_text(item.get("sessionKey")) != session_key:
            continue
        session_file = pathlib.Path(coerce_text(item.get("sessionFile")))
        if not session_file.exists():
            continue
        key = str(session_file).lower()
        if key in seen:
            continue
        seen.add(key)
        archived_at = parse_iso(coerce_text(item.get("archivedAt")))
        rows.append(
            {
                "sessionKey": session_key,
                "sessionFile": str(session_file),
                "transportSessionId": coerce_text(item.get("transportSessionId")),
                "sourceKind": "archive",
                "updatedAt": archived_at.timestamp() if archived_at is not None else 0,
            }
        )

    if sessions_dir.exists():
        for item in sorted((entry for entry in sessions_dir.glob("*.jsonl") if entry.is_file()), key=lambda path: path.stat().st_mtime, reverse=True):
            key = str(item).lower()
            if key in seen:
                continue
            seen.add(key)
            rows.append(
                {
                    "sessionKey": "",
                    "sessionFile": str(item),
                    "transportSessionId": item.stem,
                    "sourceKind": "recent_file_scan",
                    "updatedAt": item.stat().st_mtime,
                }
            )
            if len(rows) >= max(8, int(max_files)):
                break

    rows.sort(key=lambda item: float(item.get("updatedAt") or 0), reverse=True)
    return rows[: max(1, int(max_files))]


def session_file_matches_history_scope(
    session_file: pathlib.Path,
    *,
    session_key: str,
) -> bool:
    normalized_session_key = coerce_text(session_key)
    if not normalized_session_key or not session_file.exists():
        return True
    if normalized_session_key.startswith("agent:main:telegram:direct:"):
        expected_sender_id = normalized_session_key.rsplit(":", 1)[-1]
        stem = session_file.stem.lower()
        if not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", stem):
            return False
        try:
            raw = session_file.read_text(encoding="utf-8")
        except Exception:
            return False
        lowered = raw.lower()
        if "openclaw-control-ui" in lowered:
            return False
        if "\"session: agent:main:main" in lowered or "session: agent:main:main" in lowered:
            return False
        if expected_sender_id and expected_sender_id not in raw:
            return False
        return True
    return True


def compact_transcript_text(role: str, text: str) -> str:
    lines = [line.strip() for line in str(text or "").replace("\r", "").split("\n") if line.strip()]
    if not lines:
        return ""
    if role == "user":
        noise_prefixes = (
            "Executive Context (auto):",
            "ME-ANNA Control Plane (auto):",
            "Accessed Memory (auto):",
            "Conversation info (untrusted metadata):",
            "Sender (untrusted metadata):",
            "```json",
            "{",
            "}",
        )
        filtered = [line for line in lines if not any(line.startswith(prefix) for prefix in noise_prefixes)]
        if filtered:
            return normalize_visible_reply_text(filtered[-1])
        return normalize_visible_reply_text(lines[-1])
    filtered = [line for line in lines if not line.startswith("textSignature")]
    if filtered and filtered[0].lower().startswith("inner "):
        filtered = filtered[1:] or filtered
    return normalize_visible_reply_text("\n".join(filtered))


def extract_transcript_turns(session_file: pathlib.Path, max_turns: int = 12) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    try:
        for raw in session_file.read_text(encoding="utf-8").splitlines():
            if not raw.strip():
                continue
            try:
                item = json.loads(raw)
            except Exception:
                continue
            if not isinstance(item, dict) or coerce_text(item.get("type")) != "message":
                continue
            message = item.get("message") if isinstance(item.get("message"), dict) else {}
            role = coerce_text(message.get("role")).lower()
            if role not in {"user", "assistant"}:
                continue
            content = message.get("content") if isinstance(message.get("content"), list) else []
            text_parts = [
                coerce_text(part.get("text"))
                for part in content
                if isinstance(part, dict) and coerce_text(part.get("type")) == "text" and coerce_text(part.get("text"))
            ]
            compact = compact_transcript_text(role, "\n".join(text_parts))
            if not compact:
                continue
            rows.append(
                {
                    "at": coerce_text(item.get("timestamp")) or now_iso(),
                    "role": role,
                    "text": compact,
                }
            )
    except Exception:
        return []
    rows.sort(key=lambda item: coerce_text(item.get("at")))
    return rows[-max(1, int(max_turns)) :]


def is_operator_visible_history_candidate(turns: list[dict[str, Any]]) -> bool:
    if not turns:
        return False
    joined = " ".join(coerce_text(turn.get("text")).lower() for turn in turns)
    synthetic_markers = (
        "hidden synthetic",
        "[sdk-",
        "sdk-1 isolated explicit-session probe",
        "heartbeat_ok",
        "[claw wrapper hidden synthetic",
        "resume probe explicit session",
    )
    if any(marker in joined for marker in synthetic_markers):
        return False
    return any(coerce_text(turn.get("role")) == "user" for turn in turns)


def extract_frontier_excerpt(workspace: pathlib.Path) -> dict[str, list[str]]:
    path = workspace / LIVE_CONTINUITY_FRONTIER_REL
    try:
        raw = path.read_text(encoding="utf-8")
    except Exception:
        return {"whatMattersNow": [], "whatChanged": []}
    sections: dict[str, list[str]] = {"whatMattersNow": [], "whatChanged": []}
    current = ""
    for line in raw.splitlines():
        stripped = line.strip()
        if stripped.lower() == "## what matters now":
            current = "whatMattersNow"
            continue
        if stripped.lower() == "## what changed":
            current = "whatChanged"
            continue
        if stripped.startswith("## "):
            current = ""
            continue
        if current and stripped.startswith("- "):
            sections[current].append(normalize_preview(stripped[2:], 220))
    return sections


def _normalized_history_match_text(value: Any) -> str:
    text = me_anna_recall_family.normalized_recall_prompt_text(coerce_text(value)).lower()
    text = re.sub(r"[\"'`“”‘’]+", " ", text)
    text = re.sub(r"[^a-z0-9\s:?-]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def history_prompt_requests_question_list(prompt_text: str) -> bool:
    prompt = _normalized_history_match_text(prompt_text)
    if not prompt:
        return False
    return bool(
        (re.search(r"\b(what|which)\s+questions\b", prompt) and re.search(r"\b(ask|asked)\b", prompt))
        or "what did i ask" in prompt
    )


def history_prompt_requests_prior_answer(prompt_text: str) -> bool:
    prompt = _normalized_history_match_text(prompt_text)
    if not prompt:
        return False
    return bool(
        "what answer did you give" in prompt
        or "what did you answer" in prompt
        or ("what did you say" in prompt and "when i asked" in prompt)
        or ("what was your answer" in prompt and "when i asked" in prompt)
    )


def extract_history_prompt_anchors(prompt_text: str) -> list[str]:
    prompt = me_anna_recall_family.normalized_recall_prompt_text(prompt_text)
    anchors: list[str] = []
    for quoted in re.findall(r"[\"“”'‘’]([^\"“”'‘’]{1,220})[\"“”'‘’]", prompt):
        normalized = _normalized_history_match_text(quoted)
        if normalized:
            anchors.append(normalized)
    for pattern in (
        r"(?i)\bwhen i asked you\s+(.+?)(?:\?|$)",
        r"(?i)\bwhen i asked\s+(.+?)(?:\?|$)",
    ):
        match = re.search(pattern, prompt)
        if not match:
            continue
        normalized = _normalized_history_match_text(match.group(1))
        if normalized:
            anchors.append(normalized)
    deduped: list[str] = []
    seen: set[str] = set()
    for item in anchors:
        if item in seen:
            continue
        seen.add(item)
        deduped.append(item)
    return deduped[:6]


def history_row_source_turn_id(
    *,
    session_file: str,
    turn: dict[str, Any] | None,
    role: str,
) -> str:
    item = turn if isinstance(turn, dict) else {}
    explicit = (
        coerce_text(item.get("turnId"))
        or coerce_text(item.get("messageId"))
        or coerce_text(item.get("id"))
    )
    if explicit:
        return explicit
    timestamp = coerce_text(item.get("at")) or coerce_text(item.get("timestamp"))
    if session_file or timestamp or role:
        return f"{session_file}|{timestamp}|{role}"
    return ""


def history_recall_question_rows(
    *,
    history_window: dict[str, Any] | None,
    timezone_name: str,
    max_items: int = 16,
) -> list[dict[str, Any]]:
    selected_window = history_window if isinstance(history_window, dict) else {}
    summaries = selected_window.get("summaries") if isinstance(selected_window.get("summaries"), list) else []
    out: list[dict[str, Any]] = []
    for summary in sorted(
        [item for item in summaries if isinstance(item, dict)],
        key=lambda item: coerce_text(item.get("firstTurnAt")) or coerce_text(item.get("latestTurnAt")),
    ):
        turns = summary.get("turns") if isinstance(summary.get("turns"), list) else []
        for turn in turns:
            if not isinstance(turn, dict) or coerce_text(turn.get("role")).lower() != "user":
                continue
            text = coerce_text(turn.get("text"))
            if not text:
                continue
            out.append(
                {
                    "sessionFile": coerce_text(summary.get("sessionFile")),
                    "at": coerce_text(turn.get("at")),
                    "atLocal": format_iso_in_timezone(coerce_text(turn.get("at")), timezone_name)
                    if coerce_text(turn.get("at"))
                    else "",
                    "text": normalize_visible_reply_text(text),
                    "sourceClass": "operator_message",
                    "sourceSpeakerRole": "operator",
                    "sourceTurnId": history_row_source_turn_id(
                        session_file=coerce_text(summary.get("sessionFile")),
                        turn=turn,
                        role="user",
                    ),
                    "sourceSurface": "archive_session",
                    "sourceTimestamp": coerce_text(turn.get("at")),
                    "sourceTextPreview": normalize_preview(text, 220),
                    "claimType": "operator_question",
                    "claimPolarity": "asked",
                    "evidenceStrength": 1.0,
                }
            )
            if len(out) >= max_items:
                return out
    return out


def history_recall_prior_answer_candidates(
    *,
    prompt_text: str,
    history_window: dict[str, Any] | None,
    timezone_name: str,
    max_items: int = 6,
) -> list[dict[str, Any]]:
    selected_window = history_window if isinstance(history_window, dict) else {}
    summaries = selected_window.get("summaries") if isinstance(selected_window.get("summaries"), list) else []
    anchors = extract_history_prompt_anchors(prompt_text)
    if not anchors:
        return []
    current_prompt_normalized = _normalized_history_match_text(prompt_text)
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    exact_out: list[dict[str, Any]] = []
    exact_seen: set[str] = set()
    for summary in sorted(
        [item for item in summaries if isinstance(item, dict)],
        key=lambda item: coerce_text(item.get("latestTurnAt")),
        reverse=True,
    ):
        turns = summary.get("turns") if isinstance(summary.get("turns"), list) else []
        for idx_turn, turn in enumerate(turns):
            if not isinstance(turn, dict) or coerce_text(turn.get("role")).lower() != "user":
                continue
            question_text = coerce_text(turn.get("text"))
            normalized_question = _normalized_history_match_text(question_text)
            if not normalized_question:
                continue
            if normalized_question == current_prompt_normalized:
                continue
            exact_anchor_match = any(normalized_question == anchor for anchor in anchors)
            fuzzy_anchor_match = any(anchor in normalized_question for anchor in anchors)
            if not exact_anchor_match and not fuzzy_anchor_match:
                continue
            answer_turn = next(
                (
                    follow
                    for follow in turns[idx_turn + 1 : idx_turn + 4]
                    if isinstance(follow, dict) and coerce_text(follow.get("role")).lower() == "assistant" and coerce_text(follow.get("text"))
                ),
                {},
            )
            answer_text = coerce_text(answer_turn.get("text"))
            if not answer_text:
                continue
            key = f"{coerce_text(answer_turn.get('at'))}|{_normalized_history_match_text(answer_text)}"
            candidate = {
                "sessionFile": coerce_text(summary.get("sessionFile")),
                "questionAt": coerce_text(turn.get("at")),
                "questionAtLocal": format_iso_in_timezone(coerce_text(turn.get("at")), timezone_name)
                if coerce_text(turn.get("at"))
                else "",
                "answerAt": coerce_text(answer_turn.get("at")),
                "answerAtLocal": format_iso_in_timezone(coerce_text(answer_turn.get("at")), timezone_name)
                if coerce_text(answer_turn.get("at"))
                else "",
                "question": normalize_visible_reply_text(question_text),
                "answer": normalize_visible_reply_text(answer_text),
                "sourceClass": "assistant_message",
                "sourceSpeakerRole": "assistant",
                "sourceTurnId": history_row_source_turn_id(
                    session_file=coerce_text(summary.get("sessionFile")),
                    turn=answer_turn,
                    role="assistant",
                ),
                "sourceSurface": "archive_session",
                "sourceTimestamp": coerce_text(answer_turn.get("at")),
                "sourceTextPreview": normalize_preview(answer_text, 220),
                "claimType": "assistant_answer",
                "claimPolarity": "asserted",
                "evidenceStrength": 1.0 if exact_anchor_match else 0.75,
            }
            if exact_anchor_match:
                if key in exact_seen:
                    continue
                exact_seen.add(key)
                exact_out.append(candidate)
                if len(exact_out) >= max_items:
                    return exact_out
                continue
            if key in seen:
                continue
            seen.add(key)
            out.append(candidate)
            if len(out) >= max_items:
                break
    return exact_out if exact_out else out


def build_episodic_summaries(
    *,
    workspace: pathlib.Path,
    session_key: str,
    timezone_name: str,
    openclaw_state_dir: pathlib.Path | None = None,
    max_files: int = 24,
    max_turns: int = 12,
) -> list[dict[str, Any]]:
    summaries: list[dict[str, Any]] = []
    for item in collect_session_file_candidates(
        session_key=session_key,
        openclaw_state_dir=openclaw_state_dir,
        workspace=workspace,
        max_files=max_files,
    ):
        session_file = pathlib.Path(coerce_text(item.get("sessionFile")))
        if not session_file_matches_history_scope(session_file, session_key=session_key):
            continue
        turns = extract_transcript_turns(session_file, max_turns=max_turns)
        if not is_operator_visible_history_candidate(turns):
            continue
        latest_turn = turns[-1]
        first_turn = turns[0]
        latest_turn_at = coerce_text(latest_turn.get("at"))
        first_turn_at = coerce_text(first_turn.get("at"))
        summaries.append(
            {
                "sessionKey": coerce_text(item.get("sessionKey")) or session_key,
                "sessionFile": str(session_file),
                "transportSessionId": coerce_text(item.get("transportSessionId")) or session_file.stem,
                "sourceKind": coerce_text(item.get("sourceKind")) or "unknown",
                "latestTurnAt": latest_turn_at,
                "latestTurnAtLocal": format_iso_in_timezone(latest_turn_at, timezone_name),
                "firstTurnAt": first_turn_at,
                "firstTurnAtLocal": format_iso_in_timezone(first_turn_at, timezone_name),
                "localDate": str(local_date_from_iso(latest_turn_at, timezone_name) or ""),
                "turnCount": len(turns),
                "latestUserPrompt": next((coerce_text(turn.get("text")) for turn in reversed(turns) if coerce_text(turn.get("role")) == "user"), ""),
                "transcriptPreview": normalize_preview(" | ".join(f"{coerce_text(turn.get('role'))[:1].upper()}: {coerce_text(turn.get('text'))}" for turn in turns[-6:]), 800),
                "recalledPoints": [normalize_preview(coerce_text(turn.get("text")), 180) for turn in turns[-3:]],
                "turns": turns[-6:],
            }
        )
    summaries.sort(key=lambda item: coerce_text(item.get("latestTurnAt")), reverse=True)
    return summaries


def group_summaries_by_local_date(summaries: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for item in summaries:
        local_date = coerce_text(item.get("localDate"))
        if not local_date:
            continue
        grouped.setdefault(local_date, []).append(item)
    return grouped


def select_exact_or_nearest_window(
    *,
    grouped_by_date: dict[str, list[dict[str, Any]]],
    candidate_dates: list[date],
    time_window_class: str,
    max_summaries: int = 4,
) -> dict[str, Any]:
    exact_dates = [str(item) for item in candidate_dates]
    exact_items = [summary for day in exact_dates for summary in grouped_by_date.get(day, [])]
    if exact_items:
        exact_items.sort(key=lambda item: coerce_text(item.get("latestTurnAt")), reverse=True)
        return {
            "windowClass": time_window_class,
            "status": "exact",
            "requestedDates": exact_dates,
            "selectedDate": coerce_text(exact_items[0].get("localDate")),
            "approximate": False,
            "summaries": exact_items[: max(1, int(max_summaries))],
        }
    available_dates: list[date] = []
    for key in grouped_by_date:
        try:
            available_dates.append(date.fromisoformat(key))
        except Exception:
            continue
    if not available_dates or not candidate_dates:
        return {
            "windowClass": time_window_class,
            "status": "unavailable",
            "requestedDates": exact_dates,
            "selectedDate": "",
            "approximate": False,
            "summaries": [],
        }
    target = candidate_dates[-1]
    nearest = min(available_dates, key=lambda item: abs((item - target).days))
    nearest_items = grouped_by_date.get(str(nearest), [])
    nearest_items.sort(key=lambda item: coerce_text(item.get("latestTurnAt")), reverse=True)
    return {
        "windowClass": time_window_class,
        "status": "approximate",
        "requestedDates": exact_dates,
        "selectedDate": str(nearest),
        "approximate": True,
        "summaries": nearest_items[: max(1, int(max_summaries))],
    }


def build_episodic_windows(
    summaries: list[dict[str, Any]],
    *,
    timezone_name: str,
    reference_time_iso: str,
    requested_window: dict[str, Any] | None = None,
) -> dict[str, dict[str, Any]]:
    grouped = group_summaries_by_local_date(summaries)
    now_local = local_date_from_iso(reference_time_iso, timezone_name) or datetime.now(timezone_or_utc(timezone_name)).date()
    week_start = now_local - timedelta(days=now_local.weekday())
    last_week_start = week_start - timedelta(days=7)
    last_week_end = week_start - timedelta(days=1)
    earlier_this_week_dates = [week_start + timedelta(days=offset) for offset in range(max(0, (now_local - week_start).days - 2))]
    requested = requested_window if isinstance(requested_window, dict) else {}
    windows = {
        "today": select_exact_or_nearest_window(grouped_by_date=grouped, candidate_dates=[now_local], time_window_class="today", max_summaries=12),
        "yesterday": select_exact_or_nearest_window(grouped_by_date=grouped, candidate_dates=[now_local - timedelta(days=1)], time_window_class="yesterday"),
        "two_days_ago": select_exact_or_nearest_window(grouped_by_date=grouped, candidate_dates=[now_local - timedelta(days=2)], time_window_class="two_days_ago"),
        "earlier_this_week": select_exact_or_nearest_window(
            grouped_by_date=grouped,
            candidate_dates=earlier_this_week_dates or [week_start],
            time_window_class="earlier_this_week",
        ),
        "last_week": select_exact_or_nearest_window(
            grouped_by_date=grouped,
            candidate_dates=[last_week_start + timedelta(days=offset) for offset in range((last_week_end - last_week_start).days + 1)],
            time_window_class="last_week",
        ),
        "recent_history_unspecified": {
            "windowClass": "recent_history_unspecified",
            "status": "exact" if summaries else "unavailable",
            "requestedDates": [],
            "selectedDate": coerce_text(summaries[0].get("localDate")) if summaries else "",
            "approximate": False,
            "summaries": summaries[:12],
        },
    }
    normalized_dates = []
    for item in (requested.get("requestedDates") if isinstance(requested.get("requestedDates"), list) else []):
        try:
            normalized_dates.append(date.fromisoformat(coerce_text(item)))
        except Exception:
            continue
    if normalized_dates:
        windows["normalized_request"] = select_exact_or_nearest_window(
            grouped_by_date=grouped,
            candidate_dates=normalized_dates,
            time_window_class=coerce_text(requested.get("timeWindowClass")) or "normalized_request",
            max_summaries=12 if coerce_text(requested.get("timeWindowClass")) in {"today", "recent_history_unspecified"} else 4,
        )
        windows["normalized_request"]["normalizedTimeWindow"] = coerce_text(requested.get("normalizedTimeWindow"))
    else:
        windows["normalized_request"] = {
            "windowClass": coerce_text(requested.get("timeWindowClass")) or "recent_history_unspecified",
            "status": "unavailable",
            "requestedDates": [],
            "selectedDate": "",
            "approximate": False,
            "summaries": [],
            "normalizedTimeWindow": coerce_text(requested.get("normalizedTimeWindow")),
        }
    return windows


def resolve_selected_history_window(
    episodic_windows: dict[str, dict[str, Any]] | None,
    *,
    time_window_class: str,
) -> dict[str, Any]:
    windows = episodic_windows if isinstance(episodic_windows, dict) else {}
    normalized_request = windows.get("normalized_request") if isinstance(windows.get("normalized_request"), dict) else {}
    normalized_requested_dates = (
        normalized_request.get("requestedDates") if isinstance(normalized_request.get("requestedDates"), list) else []
    )
    normalized_summaries = normalized_request.get("summaries") if isinstance(normalized_request.get("summaries"), list) else []
    if (
        normalized_request
        and coerce_text(normalized_request.get("windowClass")) == coerce_text(time_window_class)
        and (
            normalized_summaries
            or normalized_requested_dates
            or coerce_text(normalized_request.get("normalizedTimeWindow"))
        )
    ):
        return normalized_request
    selected = (
        windows.get(coerce_text(time_window_class))
        if isinstance(windows.get(coerce_text(time_window_class)), dict)
        else {}
    )
    if selected:
        return selected
    fallback = windows.get("recent_history_unspecified") if isinstance(windows.get("recent_history_unspecified"), dict) else {}
    return fallback


def extract_oldest_episodic_memory(summaries: list[dict[str, Any]], timezone_name: str) -> dict[str, Any]:
    if not summaries:
        return {}
    oldest = min(summaries, key=lambda item: coerce_text(item.get("firstTurnAt")) or coerce_text(item.get("latestTurnAt")))
    oldest_at = coerce_text(oldest.get("firstTurnAt")) or coerce_text(oldest.get("latestTurnAt"))
    points = [
        normalize_preview(point, 180)
        for point in (oldest.get("recalledPoints") if isinstance(oldest.get("recalledPoints"), list) else [])
        if coerce_text(point)
    ]
    return {
        "sourceKind": "episodic_archive",
        "dateIso": oldest_at,
        "dateLocal": format_iso_in_timezone(oldest_at, timezone_name),
        "path": coerce_text(oldest.get("sessionFile")),
        "label": coerce_text(oldest.get("latestUserPrompt")) or "oldest episodic archive",
        "recalledPoints": points[:3],
        "summary": normalize_preview(coerce_text(oldest.get("transcriptPreview")), 220),
    }


def choose_oldest_available_memory(
    *,
    workspace: pathlib.Path,
    summaries: list[dict[str, Any]],
    timezone_name: str,
) -> dict[str, Any]:
    oldest_node = extract_oldest_node_memory(workspace, timezone_name)
    oldest_archive = extract_oldest_episodic_memory(summaries, timezone_name)
    node_dt = parse_iso(coerce_text(oldest_node.get("dateIso")))
    archive_dt = parse_iso(coerce_text(oldest_archive.get("dateIso")))
    if node_dt is not None and archive_dt is not None:
        return oldest_node if node_dt <= archive_dt else oldest_archive
    if node_dt is not None:
        return oldest_node
    return oldest_archive


def recall_query_intent_summary(recall_query_class: str, prompt_text: str, time_window_class: str) -> str:
    if recall_query_class == "history_archive":
        if time_window_class == "oldest_available":
            return "Oldest available memory recall was requested."
        return f"History/date recall was requested for {time_window_class or 'recent_history_unspecified'}."
    if recall_query_class == "durable_semantic":
        prompt = coerce_text(prompt_text).lower()
        if "preference" in prompt:
            return "Durable semantic recall was requested for operator preferences."
        if "decision" in prompt:
            return "Durable semantic recall was requested for operator decisions."
        return "Durable semantic recall was requested for known-about-X memory."
    if recall_query_class == "controller_truth_only":
        return "Prompt should stay on controller truth surfaces without recall organ binding."
    return "No recall organ binding was requested."


def requested_organs_for_recall_query(recall_query_class: str, prompt_text: str = "") -> list[str]:
    if recall_query_class == "history_archive":
        return ["time_anchor", "continuity_frontier", "episodic_archive", "transcript_anchors"]
    if recall_query_class == "durable_semantic":
        query_family = durable_semantic_query_family(prompt_text)
        if query_family == "decisions":
            return ["durable_nodes", "operator_profile", "procedural_memory"]
        return ["durable_nodes", "operator_profile"]
    return []


def durable_semantic_query_family(prompt_text: str) -> str:
    prompt = coerce_text(prompt_text).lower()
    if "preference" in prompt:
        return "preferences"
    if "decision" in prompt:
        return "decisions"
    if "what do you know about" in prompt or "what do you remember about" in prompt or "what do you remember of mine" in prompt:
        return "known_about"
    return "general"


def durable_candidate_namespace(path: pathlib.Path, root: pathlib.Path) -> tuple[str, str]:
    try:
        parts = path.relative_to(root).parts
    except Exception:
        return "", ""
    top = parts[0].lower() if parts else ""
    second = parts[1].lower() if len(parts) > 1 else ""
    return top, second


def durable_namespace_boost(query_family: str, top: str, second: str, lowered_path: str, searchable: str) -> float:
    score = 0.0
    if query_family == "preferences":
        if top == "user" and second == "preferences":
            score += 4.0
        elif top == "preferences":
            score += 3.5
        elif top == "user":
            score += 2.4
        elif top == "capture":
            score += 0.6
        if "preference" in searchable:
            score += 1.2
        if "decision" in searchable:
            score -= 0.4
    elif query_family == "decisions":
        if top == "openclaw" and second == "decisions":
            score += 4.0
        elif "decision" in lowered_path:
            score += 3.0
        elif top == "capture":
            score += 0.8
        if "preference" in searchable:
            score -= 0.2
    else:
        if top == "user":
            score += 1.8
        elif top == "preferences":
            score += 1.4
        elif top == "openclaw" and second in {"decisions", "lessons"}:
            score += 1.4
        elif top == "capture":
            score += 0.5
    if top == "capture":
        score -= 0.2
    return score


def compact_oldest_memory_ref(oldest_available_memory: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(oldest_available_memory, dict) or not oldest_available_memory:
        return {}
    return {
        "sourceKind": coerce_text(oldest_available_memory.get("sourceKind")),
        "dateIso": coerce_text(oldest_available_memory.get("dateIso")),
        "path": coerce_text(oldest_available_memory.get("path")),
        "label": coerce_text(oldest_available_memory.get("label")),
    }


def recall_used_organs(
    *,
    recall_query_class: str,
    time_window_class: str,
    history_window: dict[str, Any] | None,
    oldest_available_memory: dict[str, Any],
    frontier_excerpt: dict[str, list[str]],
    durable_candidates: list[dict[str, Any]],
    recall_time_anchor_source: str,
    workspace: pathlib.Path,
) -> list[str]:
    used: list[str] = []
    if recall_query_class == "history_archive":
        if recall_time_anchor_source:
            used.append("time_anchor")
        if frontier_excerpt.get("whatMattersNow") or frontier_excerpt.get("whatChanged"):
            used.append("continuity_frontier")
        if time_window_class == "oldest_available":
            source_kind = coerce_text(oldest_available_memory.get("sourceKind"))
            if source_kind == "durable_node":
                used.append("durable_nodes")
            elif source_kind == "episodic_archive":
                used.extend(["episodic_archive", "transcript_anchors"])
            return used
        selected = history_window if isinstance(history_window, dict) else {}
        summaries = selected.get("summaries") if isinstance(selected.get("summaries"), list) else []
        if summaries:
            used.append("episodic_archive")
            if any(bool(item.get("turns")) for item in summaries if isinstance(item, dict)):
                used.append("transcript_anchors")
        return used
    if recall_query_class == "durable_semantic":
        if durable_candidates:
            used.append("durable_nodes")
            root = workspace / "brain" / "nodes"
            if any("capture" in coerce_text(item.get("path")).lower() or "\\user\\" in coerce_text(item.get("path")).lower() or "/user/" in coerce_text(item.get("path")).lower() for item in durable_candidates):
                used.append("operator_profile")
            if any("\\openclaw\\" in coerce_text(item.get("path")).lower() or "/openclaw/" in coerce_text(item.get("path")).lower() for item in durable_candidates):
                used.append("procedural_memory")
        return used
    return used


def recall_evidence_pack(
    *,
    recall_query_class: str,
    normalized_time_window: str,
    time_window_class: str,
    history_window: dict[str, Any] | None,
    episodic_summaries: list[dict[str, Any]],
    durable_candidates: list[dict[str, Any]],
    oldest_available_memory: dict[str, Any],
    recall_time_anchor_iso: str,
    recall_time_anchor_source: str,
    recall_timezone: str,
    frontier_excerpt: dict[str, list[str]],
) -> dict[str, Any]:
    selected_window = history_window if isinstance(history_window, dict) else {}
    summaries = selected_window.get("summaries") if isinstance(selected_window.get("summaries"), list) else []
    history_sources = sorted(
        {
            coerce_text(item.get("sourceKind"))
            for item in summaries
            if isinstance(item, dict) and coerce_text(item.get("sourceKind"))
        }
    )
    return {
        "timeAnchor": {
            "iso": recall_time_anchor_iso,
            "source": recall_time_anchor_source,
            "timezone": recall_timezone,
        },
        "requestedWindow": time_window_class,
        "normalizedTimeWindow": normalized_time_window,
        "history": {
            "selectedDate": coerce_text(selected_window.get("selectedDate")),
            "status": coerce_text(selected_window.get("status")),
            "summaryCount": len(summaries),
            "sourceKinds": history_sources,
            "continuityFrontierUsed": bool(frontier_excerpt.get("whatMattersNow") or frontier_excerpt.get("whatChanged")),
            "episodicSummaryCount": len(episodic_summaries),
        }
        if recall_query_class == "history_archive"
        else {},
        "durableSemantic": {
            "candidateCount": len(durable_candidates),
            "topPaths": [coerce_text(item.get("path")) for item in durable_candidates[:3] if coerce_text(item.get("path"))],
        }
        if recall_query_class == "durable_semantic"
        else {},
        "oldestAvailableMemory": compact_oldest_memory_ref(oldest_available_memory) if time_window_class == "oldest_available" else {},
    }


def recall_bind_summary(
    *,
    recall_query_class: str,
    recall_confidence_class: str,
    time_window_class: str,
    normalized_time_window: str,
    history_window: dict[str, Any] | None,
    durable_candidates: list[dict[str, Any]],
    durable_transcript_evidence: list[dict[str, Any]] | None = None,
) -> str:
    if recall_query_class == "controller_truth_only":
        return "Recall binder deferred to controller truth only."
    if recall_query_class == "history_archive":
        selected_window = history_window if isinstance(history_window, dict) else {}
        selected_date = coerce_text(selected_window.get("selectedDate"))
        if time_window_class == "oldest_available":
            return "Recall binder selected the oldest available surfaced memory."
        if recall_confidence_class == "exact":
            return f"Recall binder selected exact history evidence for {selected_date or normalized_time_window or time_window_class}."
        if recall_confidence_class == "nearest_available":
            return f"Recall binder selected nearest available history evidence for {normalized_time_window or time_window_class}, using {selected_date or 'the nearest available date'}."
        return "Recall binder could not bind trustworthy history evidence."
    if recall_query_class == "durable_semantic":
        if durable_candidates:
            return f"Recall binder selected durable semantic evidence from {len(durable_candidates[:4])} durable memory candidate(s)."
        if durable_transcript_evidence:
            return f"Recall binder selected answer-bearing transcript evidence from {len((durable_transcript_evidence or [])[:4])} recent dialogue item(s)."
        return "Recall binder could not bind durable semantic evidence."
    return "Recall binder was not used."


def _normalized_durable_text(value: Any) -> str:
    return " ".join(coerce_text(value).lower().split())


def _normalized_durable_probe_title(value: Any) -> str:
    normalized = _normalized_durable_text(value).strip().strip("\"'`")
    normalized = re.sub(r"^[#>\-\s]+", "", normalized)
    normalized = re.sub(r"^(preference|decision|fact):\s*", "", normalized, flags=re.I)
    return normalized.strip().strip("\"'`")


def _durable_semantic_probe_like_text(text: str) -> bool:
    normalized = _normalized_durable_probe_title(text)
    if not normalized:
        return False
    return bool(
        normalized.endswith("?")
        and (
            normalized.startswith("do you remember")
            or normalized.startswith("what do you remember")
            or normalized.startswith("what did i tell you")
            or normalized.startswith("do you know what i told you")
        )
    )


def _durable_semantic_answer_bearing_text(text: str, *, prompt_text: str = "") -> bool:
    normalized = _normalized_durable_text(text)
    prompt_normalized = _normalized_durable_text(prompt_text)
    if not normalized:
        return False
    if prompt_normalized and normalized == prompt_normalized:
        return False
    if _durable_semantic_probe_like_text(normalized):
        return False
    if any(
        marker in normalized
        for marker in (
            "i don't actually remember",
            "i dont actually remember",
            "i don't remember",
            "i dont remember",
            "i do not remember",
            "tell me again",
            "if you want, tell me again",
        )
    ):
        return False
    return True


def durable_semantic_candidate_exclusion_reason(
    *,
    prompt_text: str,
    path: pathlib.Path,
    frontmatter: dict[str, Any],
    title: str,
    body_preview: str,
) -> str:
    normalized_prompt = _normalized_durable_text(prompt_text)
    normalized_title = _normalized_durable_probe_title(title)
    normalized_body = _normalized_durable_text(body_preview)
    lowered_path = str(path).lower()
    capture_class = coerce_text(frontmatter.get("capture_class")).lower()
    if capture_class == "retrieval_probe":
        return "capture_class_retrieval_probe"
    if "capture" in lowered_path and normalized_prompt:
        if (
            normalized_title == normalized_prompt
            or normalized_prompt in normalized_title
            or normalized_body == normalized_prompt
            or normalized_body.startswith(normalized_prompt)
        ):
            return "question_echo_capture"
        if _durable_semantic_probe_like_text(normalized_title) and not _durable_semantic_answer_bearing_text(body_preview, prompt_text=prompt_text):
            return "probe_like_capture"
    return ""


def durable_semantic_candidates(
    workspace: pathlib.Path,
    *,
    prompt_text: str,
    max_items: int = 6,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    root = workspace / "brain" / "nodes"
    if not root.exists():
        return [], []
    tokens = [token for token in re.split(r"[^a-z0-9]+", coerce_text(prompt_text).lower()) if len(token) >= 3]
    query_family = durable_semantic_query_family(prompt_text)
    candidates: list[tuple[float, dict[str, Any]]] = []
    excluded: list[dict[str, Any]] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except Exception:
            continue
        lowered_path = str(path).lower()
        frontmatter, body = parse_frontmatter(raw)
        title = coerce_text(frontmatter.get("title")) or path.stem
        body_preview = normalize_preview(" ".join(line.strip() for line in body.splitlines()[:8]), 320)
        capture_class = coerce_text(frontmatter.get("capture_class")).lower()
        exclusion_reason = durable_semantic_candidate_exclusion_reason(
            prompt_text=prompt_text,
            path=path,
            frontmatter=frontmatter,
            title=title,
            body_preview=body_preview,
        )
        if exclusion_reason:
            excluded.append(
                {
                    "path": str(path),
                    "title": title,
                    "summary": body_preview,
                    "reason": exclusion_reason,
                }
            )
            continue
        searchable = " ".join([lowered_path, title.lower(), body_preview.lower()])
        top, second = durable_candidate_namespace(path, root)
        score = 0.0
        for token in tokens:
            if token in searchable:
                score += 1.0
            if token in lowered_path:
                score += 0.8
        score += durable_namespace_boost(query_family, top, second, lowered_path, searchable)
        if "preference" in lowered_path or "decision" in lowered_path:
            score += 0.5
        if capture_class == "answer_fact":
            score += 2.0
        if score <= 0:
            continue
        candidates.append(
            (
                score,
                {
                    "path": str(path),
                    "title": title,
                    "summary": body_preview,
                },
            )
        )
    candidates.sort(key=lambda item: (-item[0], item[1]["path"]))
    excluded_reason_priority = {
        "question_echo_capture": 0,
        "capture_class_retrieval_probe": 1,
        "probe_like_capture": 2,
    }
    excluded.sort(key=lambda item: (excluded_reason_priority.get(coerce_text(item.get("reason")), 9), coerce_text(item.get("path"))))
    return [item for _score, item in candidates[: max(1, int(max_items))]], excluded[: max(24, int(max_items) * 4)]


def durable_semantic_transcript_evidence(
    *,
    prompt_text: str,
    history_window: dict[str, Any] | None,
    fallback_summaries: list[dict[str, Any]] | None = None,
    max_items: int = 4,
) -> list[dict[str, Any]]:
    selected_window = history_window if isinstance(history_window, dict) else {}
    summaries = (
        selected_window.get("summaries")
        if isinstance(selected_window.get("summaries"), list) and selected_window.get("summaries")
        else fallback_summaries
        if isinstance(fallback_summaries, list)
        else []
    )
    prompt_tokens = {
        token
        for token in re.split(r"[^a-z0-9]+", _normalized_durable_text(prompt_text))
        if len(token) >= 3
    }
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for summary in summaries:
        if not isinstance(summary, dict):
            continue
        turns = summary.get("turns") if isinstance(summary.get("turns"), list) else []
        for idx_turn, turn in enumerate(turns):
            if not isinstance(turn, dict) or coerce_text(turn.get("role")).lower() != "user":
                continue
            user_text = coerce_text(turn.get("text"))
            user_tokens = {
                token
                for token in re.split(r"[^a-z0-9]+", _normalized_durable_text(user_text))
                if len(token) >= 3
            }
            overlap = len(prompt_tokens.intersection(user_tokens))
            if overlap < min(2, max(1, len(prompt_tokens))):
                continue
            for follow in turns[idx_turn + 1 : idx_turn + 3]:
                if not isinstance(follow, dict) or coerce_text(follow.get("role")).lower() != "assistant":
                    continue
                answer_text = coerce_text(follow.get("text"))
                if not _durable_semantic_answer_bearing_text(answer_text, prompt_text=prompt_text):
                    continue
                key = _normalized_durable_text(answer_text)
                if key in seen:
                    continue
                seen.add(key)
                out.append(
                    {
                        "sessionFile": coerce_text(summary.get("sessionFile")),
                        "latestTurnAt": coerce_text(summary.get("latestTurnAt")),
                        "latestTurnAtLocal": coerce_text(summary.get("latestTurnAtLocal")),
                        "question": user_text,
                        "answer": answer_text,
                        "summary": normalize_preview(answer_text, 220),
                        "sourceClass": "assistant_message",
                        "sourceSpeakerRole": "assistant",
                        "sourceTurnId": history_row_source_turn_id(
                            session_file=coerce_text(summary.get("sessionFile")),
                            turn=follow,
                            role="assistant",
                        ),
                        "sourceSurface": "archive_session",
                        "sourceTimestamp": coerce_text(follow.get("at")),
                        "sourceTextPreview": normalize_preview(answer_text, 220),
                        "claimType": "assistant_answer",
                        "claimPolarity": "asserted",
                        "evidenceStrength": round(min(1.0, max(0.5, overlap / max(1, len(prompt_tokens)))), 4),
                    }
                )
                break
            if len(out) >= max_items:
                return out
    return out


def render_durable_semantic_recall_context(
    *,
    prompt_text: str,
    candidates: list[dict[str, Any]],
    transcript_evidence: list[dict[str, Any]] | None = None,
    recall_query_class: str,
) -> str:
    if recall_query_class != "durable_semantic":
        return ""
    transcript_items = transcript_evidence if isinstance(transcript_evidence, list) else []
    if not candidates and not transcript_items:
        return ""
    lines = ["Durable Semantic Recall (auto):", f"- Query intent: {normalize_preview(prompt_text, 180)}"]
    for item in candidates[:4]:
        lines.append(
            f"- {normalize_preview(item.get('title'), 120)} :: {normalize_preview(item.get('summary'), 220)}"
        )
    for item in transcript_items[:4]:
        lines.append(
            f"- Transcript evidence @ {normalize_preview(item.get('latestTurnAtLocal') or item.get('latestTurnAt'), 60)} :: {normalize_preview(item.get('summary'), 220)}"
        )
    lines.append("- Use this durable memory context first for preferences, decisions, and what-is-known-about-X questions.")
    return "\n".join(lines)


def render_history_recall_context(
    *,
    workspace: pathlib.Path,
    session_key: str,
    timezone_name: str,
    memory_query_class: str,
    time_window_class: str,
    episodic_summaries: list[dict[str, Any]],
    episodic_windows: dict[str, dict[str, Any]],
    oldest_available_memory: dict[str, Any],
    history_question_rows: list[dict[str, Any]] | None = None,
    history_prior_answer_candidates: list[dict[str, Any]] | None = None,
    prompt_text: str = "",
) -> str:
    if memory_query_class != "history_archive":
        return ""
    question_rows = history_question_rows if isinstance(history_question_rows, list) else []
    prior_answer_candidates = history_prior_answer_candidates if isinstance(history_prior_answer_candidates, list) else []
    frontier = extract_frontier_excerpt(workspace)
    lines: list[str] = ["History Recall (auto):"]
    lines.append(f"- Requested window: {time_window_class or 'recent_history_unspecified'}")
    if frontier.get("whatMattersNow"):
        lines.append("- Continuity frontier / what matters now:")
        lines.extend([f"  - {item}" for item in frontier.get("whatMattersNow", [])[:2]])
    if frontier.get("whatChanged"):
        lines.append("- Continuity frontier / what changed:")
        lines.extend([f"  - {item}" for item in frontier.get("whatChanged", [])[:2]])
    if time_window_class == "oldest_available":
        if oldest_available_memory:
            lines.append(
                f"- Oldest available surfaced memory: {coerce_text(oldest_available_memory.get('dateLocal')) or coerce_text(oldest_available_memory.get('dateIso'))} [{coerce_text(oldest_available_memory.get('sourceKind'))}]"
            )
            for point in (oldest_available_memory.get("recalledPoints") if isinstance(oldest_available_memory.get("recalledPoints"), list) else [])[:3]:
                lines.append(f"  - {coerce_text(point)}")
        else:
            lines.append("- Oldest available surfaced memory: unavailable.")
    else:
        selected_window = resolve_selected_history_window(episodic_windows, time_window_class=time_window_class)
        if selected_window:
            status = coerce_text(selected_window.get("status")) or "unavailable"
            selected_date = coerce_text(selected_window.get("selectedDate"))
            if status == "exact":
                lines.append(f"- Archive window status: exact ({selected_date or 'available'})")
            elif status == "approximate":
                lines.append(f"- Archive window status: approximate; nearest available date is {selected_date or 'unknown'}")
            else:
                lines.append("- Archive window status: unavailable")
            for summary in (selected_window.get("summaries") if isinstance(selected_window.get("summaries"), list) else [])[:4]:
                when = coerce_text(summary.get("latestTurnAtLocal")) or coerce_text(summary.get("latestTurnAt"))
                source_kind = coerce_text(summary.get("sourceKind")) or "session"
                preview = coerce_text(summary.get("transcriptPreview"))
                if preview:
                    lines.append(f"- {source_kind} @ {when}: {preview}")
    if question_rows:
        lines.append("- User question rows in scope:")
        for item in question_rows[:10]:
            if not isinstance(item, dict):
                continue
            lines.append(
                f"  - {coerce_text(item.get('atLocal')) or coerce_text(item.get('at'))}: {coerce_text(item.get('text'))}"
            )
        if history_prompt_requests_question_list(prompt_text):
            lines.append("- If the operator asks what they asked, list only these user-question rows in chronological order.")
    if prior_answer_candidates:
        if len(prior_answer_candidates) == 1:
            item = prior_answer_candidates[0] if isinstance(prior_answer_candidates[0], dict) else {}
            lines.append(
                f"- Matched prior assistant answer @ {coerce_text(item.get('answerAtLocal')) or coerce_text(item.get('answerAt'))}: {coerce_text(item.get('answer'))}"
            )
            lines.append("- If the operator asks what you answered before, answer from that matched prior assistant answer only.")
        else:
            lines.append("- Prior assistant answer candidates:")
            for item in prior_answer_candidates[:4]:
                if not isinstance(item, dict):
                    continue
                lines.append(
                    f"  - {coerce_text(item.get('answerAtLocal')) or coerce_text(item.get('answerAt'))} :: Q={coerce_text(item.get('question'))} / A={coerce_text(item.get('answer'))}"
                )
            lines.append("- If the operator asks what you answered before, do not invent one answer; ask which timestamp they mean.")
    elif history_prompt_requests_prior_answer(prompt_text):
        lines.append("- No matched prior assistant answer candidate was found inside the bound archive window.")
    if episodic_summaries and time_window_class != "oldest_available":
        lines.append(f"- Total episodic summaries considered: {len(episodic_summaries)}")
    lines.append(f"- Session key: {session_key}")
    lines.append("- Use this archive/continuity context first for earlier/yesterday recall before relying on semantic search.")
    return "\n".join(lines)


def refresh_memory_index_state(
    workspace: pathlib.Path,
    *,
    session_key: str = "",
    timezone_name: str = "Europe/Bucharest",
    openclaw_state_dir: pathlib.Path | None = None,
    openclaw_config_path: pathlib.Path | None = None,
    prompt_text: str = "",
    reference_time_iso: str = "",
    reference_time_source: str = "",
    explicit_recall_query_class: str = "",
    explicit_forensics_requested: bool | None = None,
    explicit_history_recall_fallback_allowed: bool | None = None,
) -> dict[str, Any]:
    state_dir = openclaw_state_dir if isinstance(openclaw_state_dir, pathlib.Path) else pathlib.Path.home() / ".openclaw-fastlane"
    normalized_prompt_text = me_anna_recall_family.normalized_recall_prompt_text(prompt_text)
    memory_cfg = load_openclaw_memory_config(openclaw_config_path=openclaw_config_path)
    backend = retrieval_backend_status(memory_cfg)
    memory_query = me_anna_recall_family.review_recall_family(prompt_text=normalized_prompt_text, prompt_flags={})
    override_recall_query_class = coerce_text(explicit_recall_query_class).lower()
    recall_query_class = (
        override_recall_query_class
        if override_recall_query_class in {"history_archive", "durable_semantic", "controller_truth_only"}
        else coerce_text(memory_query.get("memoryQueryClass")) or "none"
    )
    explicit_forensics_requested_value = (
        bool(explicit_forensics_requested)
        if explicit_forensics_requested is not None
        else bool(memory_query.get("explicitForensicsRequested"))
    )
    effective_timezone = coerce_text(timezone_name) or "Europe/Bucharest"
    effective_reference_time = coerce_text(reference_time_iso) or now_iso()
    effective_reference_source = coerce_text(reference_time_source) or ("caller.referenceTimeIso" if coerce_text(reference_time_iso) else "local_clock")
    normalized_window = normalize_relative_window(
        normalized_prompt_text,
        timezone_name=effective_timezone,
        reference_time_iso=effective_reference_time,
    )
    node_corpus = scan_node_corpus(workspace)
    episodic_summaries = (
        build_episodic_summaries(
            workspace=workspace,
            session_key=session_key,
            timezone_name=effective_timezone,
            openclaw_state_dir=state_dir,
        )
        if session_key
        else []
    )
    episodic_windows = build_episodic_windows(
        episodic_summaries,
        timezone_name=effective_timezone,
        reference_time_iso=effective_reference_time,
        requested_window=normalized_window,
    )
    frontier_excerpt = extract_frontier_excerpt(workspace)
    oldest_available_memory = choose_oldest_available_memory(
        workspace=workspace,
        summaries=episodic_summaries,
        timezone_name=effective_timezone,
    )
    durable_candidates, durable_excluded_candidates = durable_semantic_candidates(
        workspace,
        prompt_text=normalized_prompt_text,
    )
    selected_history_window = resolve_selected_history_window(
        episodic_windows,
        time_window_class=coerce_text(normalized_window.get("timeWindowClass")),
    )
    history_question_rows = history_recall_question_rows(
        history_window=selected_history_window if isinstance(selected_history_window, dict) else {},
        timezone_name=effective_timezone,
    )
    history_prior_answer_candidates = history_recall_prior_answer_candidates(
        prompt_text=normalized_prompt_text,
        history_window=selected_history_window if isinstance(selected_history_window, dict) else {},
        timezone_name=effective_timezone,
    )
    durable_transcript_evidence = durable_semantic_transcript_evidence(
        prompt_text=normalized_prompt_text,
        history_window=selected_history_window if isinstance(selected_history_window, dict) else {},
        fallback_summaries=episodic_summaries,
    )
    durable_semantic_recall_context = render_durable_semantic_recall_context(
        prompt_text=normalized_prompt_text,
        candidates=durable_candidates,
        transcript_evidence=durable_transcript_evidence,
        recall_query_class=recall_query_class,
    )
    if recall_query_class == "history_archive":
        if coerce_text(normalized_window.get("timeWindowClass")) == "oldest_available":
            recall_confidence_class = "exact" if oldest_available_memory else "unavailable"
        else:
            selected_status = coerce_text((selected_history_window or {}).get("status"))
            recall_confidence_class = "exact" if selected_status == "exact" else "nearest_available" if selected_status == "approximate" else "unavailable"
    elif recall_query_class == "durable_semantic":
        recall_confidence_class = "approximate" if durable_candidates or durable_transcript_evidence else "unavailable"
    else:
        recall_confidence_class = "unavailable"
    recall_used = recall_used_organs(
        recall_query_class=recall_query_class,
        time_window_class=coerce_text(normalized_window.get("timeWindowClass")),
        history_window=selected_history_window if isinstance(selected_history_window, dict) else {},
        oldest_available_memory=oldest_available_memory,
        frontier_excerpt=frontier_excerpt,
        durable_candidates=durable_candidates,
        recall_time_anchor_source=effective_reference_source,
        workspace=workspace,
    )
    recall_evidence = recall_evidence_pack(
        recall_query_class=recall_query_class,
        normalized_time_window=coerce_text(normalized_window.get("normalizedTimeWindow")),
        time_window_class=coerce_text(normalized_window.get("timeWindowClass")),
        history_window=selected_history_window if isinstance(selected_history_window, dict) else {},
        episodic_summaries=episodic_summaries,
        durable_candidates=durable_candidates,
        oldest_available_memory=oldest_available_memory,
        recall_time_anchor_iso=effective_reference_time,
        recall_time_anchor_source=effective_reference_source,
        recall_timezone=effective_timezone,
        frontier_excerpt=frontier_excerpt,
    )
    bind_summary = recall_bind_summary(
        recall_query_class=recall_query_class,
        recall_confidence_class=recall_confidence_class,
        time_window_class=coerce_text(normalized_window.get("timeWindowClass")),
        normalized_time_window=coerce_text(normalized_window.get("normalizedTimeWindow")),
        history_window=selected_history_window if isinstance(selected_history_window, dict) else {},
        durable_candidates=durable_candidates,
        durable_transcript_evidence=durable_transcript_evidence,
    )
    write_json(
        workspace / MEMORY_EPISODIC_SUMMARIES_REL,
        {
            "kind": "me_anna_memory_episodic_summaries_v1",
            "available": True,
            "sessionKey": session_key,
            "summaries": episodic_summaries,
            "episodicWindows": episodic_windows,
            "oldestAvailableMemory": oldest_available_memory,
            "recallQueryClass": recall_query_class,
            "recallConfidenceClass": recall_confidence_class,
            "explicitForensicsRequested": explicit_forensics_requested_value,
            "recallTimeAnchorIso": effective_reference_time,
            "recallTimeAnchorSource": effective_reference_source,
            "updatedAt": now_iso(),
        },
    )
    history_selected_window = selected_history_window if isinstance(selected_history_window, dict) else {}
    history_recall_available = False
    history_recall_sufficient = False
    history_recall_failure_reason = ""
    history_recall_provenance_class = ""
    if recall_query_class == "history_archive":
        if coerce_text(normalized_window.get("timeWindowClass")) == "oldest_available":
            history_recall_available = bool(oldest_available_memory)
        else:
            history_recall_available = bool(
                history_selected_window and isinstance(history_selected_window.get("summaries"), list) and history_selected_window.get("summaries")
            )
        history_recall_sufficient = history_recall_available
        history_recall_failure_reason = "" if history_recall_available else "controller_archive_recall_unavailable"
        history_recall_provenance_class = "history_archive_recall"
    history_recall_fallback_allowed = (
        bool(explicit_history_recall_fallback_allowed)
        if explicit_history_recall_fallback_allowed is not None and recall_query_class == "history_archive"
        else bool(memory_query.get("historyRecallFallbackAllowed")) if recall_query_class == "history_archive"
        else False
    )
    history_recall_failure_reply_only = ""
    if recall_query_class == "history_archive" and not history_recall_available:
        nearest_available = coerce_text(history_selected_window.get("selectedDate"))
        if nearest_available and coerce_text(history_selected_window.get("status")) == "approximate":
            history_recall_failure_reply_only = normalize_visible_reply_text(
                f"I cannot answer that reliably from the requested archive window. The nearest available date I have is {nearest_available}, and this recall is {recall_confidence_class or 'unavailable'}.",
            )
        else:
            history_recall_failure_reply_only = normalize_visible_reply_text(
                f"I cannot answer that reliably from the available archive evidence right now. Confidence is {recall_confidence_class or 'unavailable'}.",
            )
    state = {
        "kind": "me_anna_memory_index_state_v1",
        "available": True,
        "primaryRetrievalBackend": backend["primaryRetrievalBackend"],
        "primaryRetrievalBackendStatus": backend["primaryRetrievalBackendStatus"],
        "primaryRetrievalBackendConfigured": backend["primaryRetrievalBackendConfigured"],
        "managedRetrievalBackend": backend["managedRetrievalBackend"],
        "managedRetrievalBackendStatus": backend["managedRetrievalBackendStatus"],
        "managedRetrievalBackendConfigured": backend["managedRetrievalBackendConfigured"],
        "retrievalCredentialSource": backend["retrievalCredentialSource"],
        "localSemanticProvider": backend["localSemanticProvider"],
        "localFallbackMode": backend["localFallbackMode"],
        "extraPaths": backend["extraPaths"],
        "nodeCorpus": node_corpus,
        "namespaces": {
            "identity_doctrine": ["brain/nodes/me-anna", str(LIVE_CONTINUITY_FRONTIER_REL)],
            "operator_profile": ["brain/nodes/capture"],
            "semantic_memory": ["brain/nodes"],
            "procedural_memory": ["brain/nodes/openclaw", "brain/nodes/me-anna/memory/procedural"],
            "episodic_sessions": [str(MEMORY_EPISODIC_SUMMARIES_REL)],
            "continuity_frontier": [str(LIVE_CONTINUITY_FRONTIER_REL)],
            "implementation_truth": ["brain/_state/lifecycle"],
            "project_lessons": ["brain/nodes/openclaw/lessons"],
        },
        "memoryQueryClass": recall_query_class,
        "recallQueryClass": recall_query_class,
        "recallIntentSummary": recall_query_intent_summary(
            recall_query_class,
            normalized_prompt_text,
            coerce_text(normalized_window.get("timeWindowClass")) or coerce_text(memory_query.get("timeWindowClass")),
        ),
        "recallRequestedOrgans": requested_organs_for_recall_query(recall_query_class, normalized_prompt_text),
        "recallUsedOrgans": recall_used,
        "recallEvidencePack": recall_evidence,
        "recallBindSummary": bind_summary,
        "explicitForensicsRequested": explicit_forensics_requested_value,
        "historyRecallAvailable": history_recall_available,
        "historyRecallSufficient": history_recall_sufficient,
        "historyRecallFallbackAllowed": history_recall_fallback_allowed,
        "historyRecallFailureReason": history_recall_failure_reason,
        "historyRecallProvenanceClass": history_recall_provenance_class,
        "historyRecallFailureReplyOnly": history_recall_failure_reply_only,
        "timeWindowClass": coerce_text(normalized_window.get("timeWindowClass")) or coerce_text(memory_query.get("timeWindowClass")),
        "normalizedTimeWindow": coerce_text(normalized_window.get("normalizedTimeWindow")),
        "recallTimeAnchorIso": effective_reference_time,
        "recallTimeAnchorSource": effective_reference_source,
        "recallTimezone": effective_timezone,
        "queryNamespaces": [
            coerce_text(item)
            for item in (
                memory_query.get("queryNamespaces")
                if isinstance(memory_query.get("queryNamespaces"), list) and coerce_text(memory_query.get("memoryQueryClass")) == recall_query_class
                else me_anna_recall_family._query_namespaces(recall_query_class)
            )
            if coerce_text(item)
        ],
        "sessionKey": session_key,
        "episodicSummaryCount": len(episodic_summaries),
        "episodicWindows": episodic_windows,
        "oldestAvailableMemory": oldest_available_memory,
        "durableSemanticCandidates": durable_candidates,
        "durableSemanticExcludedCandidates": durable_excluded_candidates,
        "durableSemanticTranscriptEvidence": durable_transcript_evidence,
        "durableSemanticRecallContext": durable_semantic_recall_context,
        "historyRecallQuestionRows": history_question_rows,
        "historyRecallPriorAnswerCandidates": history_prior_answer_candidates,
        "episodicSummariesPath": str(workspace / MEMORY_EPISODIC_SUMMARIES_REL),
        "statePath": str(workspace / MEMORY_INDEX_STATE_REL),
        "updatedAt": now_iso(),
        "summary": normalize_preview(
            f"primary={backend['primaryRetrievalBackend']} managed={backend['managedRetrievalBackendStatus']} query={recall_query_class or 'none'} nodes={node_corpus.get('count') or 0} episodicSummaries={len(episodic_summaries)}",
            220,
        ),
    }
    state["historyRecallContext"] = render_history_recall_context(
        workspace=workspace,
        session_key=session_key,
        timezone_name=effective_timezone,
        memory_query_class=recall_query_class,
        time_window_class=coerce_text(state.get("timeWindowClass")),
        episodic_summaries=episodic_summaries,
        episodic_windows=episodic_windows,
        oldest_available_memory=oldest_available_memory,
        history_question_rows=history_question_rows,
        history_prior_answer_candidates=history_prior_answer_candidates,
        prompt_text=normalized_prompt_text,
    )
    state["recallConfidenceClass"] = recall_confidence_class
    if recall_query_class == "history_archive" and not history_recall_available:
        state["historyRecallContext"] = "\n".join(
            [
                "History Recall (auto):",
                f"- Requested window: {coerce_text(state.get('timeWindowClass')) or 'recent_history_unspecified'}",
                f"- Archive recall unavailable: {history_recall_failure_reason or 'controller archive evidence not available'}",
                f"- Confidence: {recall_confidence_class or 'unavailable'}",
                "- Use one bounded failure line only. Do not inspect files/logs unless explicitly requested.",
            ]
        )
    write_json(workspace / MEMORY_INDEX_STATE_REL, state)
    return state


def review_memory_index_state(workspace: pathlib.Path) -> dict[str, Any]:
    return read_json(
        workspace / MEMORY_INDEX_STATE_REL,
        {"kind": "me_anna_memory_index_state_v1", "available": False, "summary": "memory index state unavailable"},
    )
