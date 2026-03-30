#!/usr/bin/env python3
"""Controller-owned canonical headvoice query lifecycle helpers."""

from __future__ import annotations

import json
import pathlib
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any


DB_REL = pathlib.Path("brain") / "_state" / "brain.db"
INBOX_REL = pathlib.Path("brain") / "_state" / "body" / "headvoice" / "inbox.jsonl"
BRIDGE_META_REL = pathlib.Path("brain") / "_state" / "body" / "headvoice" / "dreamer_bridge_meta.json"
STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "headvoice-query-state.json"
EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "headvoice-query-events.jsonl"

QUERY_TABLE = "headvoice_queries"
EVENT_TABLE = "headvoice_query_events"
CURSOR_TABLE = "headvoice_query_import_cursors"

QUERY_STATES = {"pending", "claimed", "review_due", "resolved", "superseded", "archived", "blocked"}
TERMINAL_STATES = {"resolved", "superseded", "archived", "blocked"}
CLAIM_LEASE_MINUTES = 15
REVIEW_DUE_HOURS = 24
ARCHIVE_AFTER_DAYS = 7
CLAIM_EXPIRY_PRESSURE_MINUTES = 5
SAFE_SQLITE_MIN = (3, 51, 3)
SAFE_SQLITE_BACKPORTS = {(3, 50, 7), (3, 44, 6)}
INBOX_CURSOR_NAME = "headvoice_inbox_jsonl"
RUNTIME_OWNER = "headvoice_dreamer"


def now_dt() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def now_iso() -> str:
    return now_dt().isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def coerce_string_list(value: Any, *, max_items: int = 32) -> list[str]:
    if not isinstance(value, list):
        return []
    out: list[str] = []
    for item in value:
        text = coerce_text(item)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


def dedupe_strings(values: list[str], *, max_items: int = 32) -> list[str]:
    out: list[str] = []
    for item in values:
        text = coerce_text(item)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def parse_iso(value: Any) -> datetime | None:
    text = coerce_text(value)
    if not text:
        return None
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except Exception:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def iso_plus(value: Any, *, minutes: int = 0, hours: int = 0, days: int = 0) -> str:
    base = parse_iso(value) or now_dt()
    shifted = (base + timedelta(minutes=minutes, hours=hours, days=days)).replace(microsecond=0)
    return shifted.isoformat().replace("+00:00", "Z")


def sqlite_version_tuple(value: Any) -> tuple[int, int, int]:
    text = coerce_text(value)
    parts = text.split(".")
    nums: list[int] = []
    for part in parts[:3]:
        try:
            nums.append(int(part))
        except Exception:
            nums.append(0)
    while len(nums) < 3:
        nums.append(0)
    return nums[0], nums[1], nums[2]


def sqlite_runtime_status() -> dict[str, Any]:
    version = sqlite3.sqlite_version
    version_tuple = sqlite_version_tuple(version)
    safe = version_tuple >= SAFE_SQLITE_MIN or version_tuple in SAFE_SQLITE_BACKPORTS
    return {
        "version": version,
        "versionTuple": list(version_tuple),
        "safe": safe,
        "minimumSafeVersion": ".".join(str(item) for item in SAFE_SQLITE_MIN),
        "acceptedBackports": ["3.50.7", "3.44.6"],
        "reason": "" if safe else "wal_reset_bug_range_detected",
    }


def ensure_parent(path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def read_jsonl(path: pathlib.Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    try:
        with path.open("r", encoding="utf-8-sig") as handle:
            for raw in handle:
                text = raw.strip()
                if not text:
                    continue
                try:
                    parsed = json.loads(text)
                except Exception:
                    continue
                if isinstance(parsed, dict):
                    rows.append(parsed)
    except Exception:
        return []
    return rows


def write_json_file(path: pathlib.Path, payload: Any) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    ensure_parent(path)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def connect_db(workspace: pathlib.Path) -> sqlite3.Connection:
    db_path = workspace / DB_REL
    ensure_parent(db_path)
    conn = sqlite3.connect(str(db_path), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.execute("PRAGMA busy_timeout = 30000;")
    ensure_headvoice_query_tables(conn)
    conn.commit()
    return conn


def default_headvoice_query_state() -> dict[str, Any]:
    runtime = sqlite_runtime_status()
    return {
        "kind": "me_anna_headvoice_query_state_v1",
        "available": True,
        "sqliteRuntimeVersion": coerce_text(runtime.get("version")),
        "sqliteRuntimeSafe": bool(runtime.get("safe")),
        "pendingCount": 0,
        "claimedCount": 0,
        "reviewDueCount": 0,
        "resolvedCount": 0,
        "supersededCount": 0,
        "archivedCount": 0,
        "blockedCount": 0,
        "legacyImportedCount": 0,
        "claimExpiryPressureCount": 0,
        "oldestPendingQueryId": "",
        "oldestPendingCreatedAt": "",
        "oldestReviewDueQueryId": "",
        "oldestReviewDueCreatedAt": "",
        "latestEventSummary": "",
        "lastImportAt": "",
        "lastReconcileAt": "",
        "summary": "",
        "statePath": str(STATE_REL),
        "eventsPath": str(EVENTS_REL),
        "lastUpdatedAt": "",
    }


def normalize_headvoice_query_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    base = default_headvoice_query_state()
    out = {**base, **payload}
    out["kind"] = "me_anna_headvoice_query_state_v1"
    runtime = sqlite_runtime_status()
    out["sqliteRuntimeVersion"] = coerce_text(out.get("sqliteRuntimeVersion")) or coerce_text(runtime.get("version"))
    out["sqliteRuntimeSafe"] = bool(out.get("sqliteRuntimeSafe")) if "sqliteRuntimeSafe" in out else bool(runtime.get("safe"))
    for key in [
        "pendingCount",
        "claimedCount",
        "reviewDueCount",
        "resolvedCount",
        "supersededCount",
        "archivedCount",
        "blockedCount",
        "legacyImportedCount",
        "claimExpiryPressureCount",
    ]:
        out[key] = max(0, coerce_int(out.get(key)))
    for key in [
        "oldestPendingQueryId",
        "oldestPendingCreatedAt",
        "oldestReviewDueQueryId",
        "oldestReviewDueCreatedAt",
        "lastImportAt",
        "lastReconcileAt",
        "lastUpdatedAt",
    ]:
        out[key] = coerce_text(out.get(key))
    out["latestEventSummary"] = normalize_preview(out.get("latestEventSummary"), 220)
    out["summary"] = normalize_preview(out.get("summary"), 220)
    out["statePath"] = str(STATE_REL)
    out["eventsPath"] = str(EVENTS_REL)
    return out


def load_headvoice_query_state(workspace: pathlib.Path) -> dict[str, Any]:
    return normalize_headvoice_query_state(read_json(workspace / STATE_REL, {}))


def write_headvoice_query_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    current = load_headvoice_query_state(workspace)
    current.update(payload if isinstance(payload, dict) else {})
    current["lastUpdatedAt"] = now_iso()
    normalized = normalize_headvoice_query_state(current)
    write_json_file(workspace / STATE_REL, normalized)
    return normalized


def append_headvoice_query_event_file(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = {
        "eventType": coerce_text((payload or {}).get("eventType")) or "headvoice_query_event",
        "queryId": coerce_text((payload or {}).get("queryId")),
        "state": coerce_text((payload or {}).get("state")),
        "resolutionClass": coerce_text((payload or {}).get("resolutionClass")),
        "createdAt": coerce_text((payload or {}).get("createdAt")) or now_iso(),
        "sourceRef": coerce_text((payload or {}).get("sourceRef")),
        "summary": normalize_preview((payload or {}).get("summary"), 220),
        "evidencePaths": dedupe_strings(coerce_string_list((payload or {}).get("evidencePaths"), max_items=16), max_items=16),
    }
    append_jsonl(workspace / EVENTS_REL, event)
    return event


def default_import_cursor() -> dict[str, Any]:
    return {
        "sourceName": INBOX_CURSOR_NAME,
        "lastOffset": 0,
        "lastQueryId": "",
        "bootstrapCompleted": False,
        "updatedAt": "",
    }


def ensure_headvoice_query_tables(conn: sqlite3.Connection) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {QUERY_TABLE} (
          query_id TEXT PRIMARY KEY,
          state TEXT NOT NULL,
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL,
          claimed_at TEXT NOT NULL DEFAULT '',
          claim_expires_at TEXT NOT NULL DEFAULT '',
          resolved_at TEXT NOT NULL DEFAULT '',
          archived_at TEXT NOT NULL DEFAULT '',
          review_due_at TEXT NOT NULL DEFAULT '',
          archive_due_at TEXT NOT NULL DEFAULT '',
          priority TEXT NOT NULL DEFAULT 'normal',
          surface TEXT NOT NULL DEFAULT 'main',
          thread_id TEXT NOT NULL DEFAULT 'internal_voice',
          requested_mode TEXT NOT NULL DEFAULT 'PLAN',
          max_roundtrip_remaining INTEGER NOT NULL DEFAULT 2,
          question_text TEXT NOT NULL DEFAULT '',
          ingress_source TEXT NOT NULL DEFAULT 'headvoice_inbox',
          source_row_ref TEXT NOT NULL DEFAULT '',
          resolution_class TEXT NOT NULL DEFAULT '',
          resolution_ref TEXT NOT NULL DEFAULT '',
          claim_token TEXT NOT NULL DEFAULT '',
          claim_owner TEXT NOT NULL DEFAULT '',
          legacy_imported INTEGER NOT NULL DEFAULT 0,
          payload_json TEXT NOT NULL DEFAULT '{{}}',
          evidence_json TEXT NOT NULL DEFAULT '[]'
        );
        """
    )
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {EVENT_TABLE} (
          event_id TEXT PRIMARY KEY,
          query_id TEXT NOT NULL DEFAULT '',
          event_type TEXT NOT NULL,
          created_at TEXT NOT NULL,
          state TEXT NOT NULL DEFAULT '',
          resolution_class TEXT NOT NULL DEFAULT '',
          source_ref TEXT NOT NULL DEFAULT '',
          summary TEXT NOT NULL DEFAULT '',
          payload_json TEXT NOT NULL DEFAULT '{{}}',
          evidence_json TEXT NOT NULL DEFAULT '[]'
        );
        """
    )
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {CURSOR_TABLE} (
          source_name TEXT PRIMARY KEY,
          last_offset INTEGER NOT NULL DEFAULT 0,
          last_query_id TEXT NOT NULL DEFAULT '',
          bootstrap_completed INTEGER NOT NULL DEFAULT 0,
          updated_at TEXT NOT NULL
        );
        """
    )
    conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{QUERY_TABLE}_state_created ON {QUERY_TABLE}(state, created_at ASC);")
    conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{QUERY_TABLE}_priority_state_created ON {QUERY_TABLE}(priority, state, created_at ASC);")
    conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{QUERY_TABLE}_claim_expiry ON {QUERY_TABLE}(state, claim_expires_at ASC);")
    conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{QUERY_TABLE}_review_due ON {QUERY_TABLE}(state, review_due_at ASC);")
    conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{EVENT_TABLE}_query_created ON {EVENT_TABLE}(query_id, created_at DESC);")
    conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{EVENT_TABLE}_type_created ON {EVENT_TABLE}(event_type, created_at DESC);")


def load_import_cursor(conn: sqlite3.Connection, source_name: str = INBOX_CURSOR_NAME) -> dict[str, Any]:
    row = conn.execute(
        f"SELECT source_name, last_offset, last_query_id, bootstrap_completed, updated_at FROM {CURSOR_TABLE} WHERE source_name = ? LIMIT 1;",
        (coerce_text(source_name),),
    ).fetchone()
    if not row:
        return default_import_cursor()
    return {
        "sourceName": coerce_text(row["source_name"]),
        "lastOffset": max(0, coerce_int(row["last_offset"])),
        "lastQueryId": coerce_text(row["last_query_id"]),
        "bootstrapCompleted": bool(coerce_int(row["bootstrap_completed"])),
        "updatedAt": coerce_text(row["updated_at"]),
    }


def write_import_cursor(conn: sqlite3.Connection, payload: dict[str, Any]) -> dict[str, Any]:
    item = default_import_cursor()
    if isinstance(payload, dict):
        item.update(payload)
    item["sourceName"] = coerce_text(item.get("sourceName")) or INBOX_CURSOR_NAME
    item["lastOffset"] = max(0, coerce_int(item.get("lastOffset")))
    item["lastQueryId"] = coerce_text(item.get("lastQueryId"))
    item["bootstrapCompleted"] = bool(item.get("bootstrapCompleted"))
    item["updatedAt"] = coerce_text(item.get("updatedAt")) or now_iso()
    conn.execute(
        f"""
        INSERT INTO {CURSOR_TABLE}(source_name, last_offset, last_query_id, bootstrap_completed, updated_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(source_name) DO UPDATE SET
          last_offset = excluded.last_offset,
          last_query_id = excluded.last_query_id,
          bootstrap_completed = excluded.bootstrap_completed,
          updated_at = excluded.updated_at;
        """,
        (
            item["sourceName"],
            item["lastOffset"],
            item["lastQueryId"],
            1 if item["bootstrapCompleted"] else 0,
            item["updatedAt"],
        ),
    )
    return item


def read_json_text(raw: Any, default: Any) -> Any:
    text = coerce_text(raw)
    if not text:
        return default
    try:
        parsed = json.loads(text)
    except Exception:
        return default
    return parsed if isinstance(parsed, type(default)) else default


def fetch_query(conn: sqlite3.Connection, query_id: str) -> dict[str, Any] | None:
    normalized_id = coerce_text(query_id)
    if not normalized_id:
        return None
    row = conn.execute(
        f"SELECT * FROM {QUERY_TABLE} WHERE query_id = ? LIMIT 1;",
        (normalized_id,),
    ).fetchone()
    if not row:
        return None
    return {
        "queryId": coerce_text(row["query_id"]),
        "state": coerce_text(row["state"]),
        "createdAt": coerce_text(row["created_at"]),
        "updatedAt": coerce_text(row["updated_at"]),
        "claimedAt": coerce_text(row["claimed_at"]),
        "claimExpiresAt": coerce_text(row["claim_expires_at"]),
        "resolvedAt": coerce_text(row["resolved_at"]),
        "archivedAt": coerce_text(row["archived_at"]),
        "reviewDueAt": coerce_text(row["review_due_at"]),
        "archiveDueAt": coerce_text(row["archive_due_at"]),
        "priority": coerce_text(row["priority"]),
        "surface": coerce_text(row["surface"]),
        "threadId": coerce_text(row["thread_id"]),
        "requestedMode": coerce_text(row["requested_mode"]),
        "maxRoundtripRemaining": max(0, coerce_int(row["max_roundtrip_remaining"])),
        "questionText": coerce_text(row["question_text"]),
        "ingressSource": coerce_text(row["ingress_source"]),
        "sourceRowRef": coerce_text(row["source_row_ref"]),
        "resolutionClass": coerce_text(row["resolution_class"]),
        "resolutionRef": coerce_text(row["resolution_ref"]),
        "claimToken": coerce_text(row["claim_token"]),
        "claimOwner": coerce_text(row["claim_owner"]),
        "legacyImported": bool(coerce_int(row["legacy_imported"])),
        "payload": read_json_text(row["payload_json"], {}),
        "evidencePaths": read_json_text(row["evidence_json"], []),
    }


def append_query_event(
    conn: sqlite3.Connection,
    workspace: pathlib.Path,
    *,
    query_id: str,
    event_type: str,
    state: str,
    resolution_class: str = "",
    source_ref: str = "",
    summary: str = "",
    payload: dict[str, Any] | None = None,
    evidence_paths: list[str] | None = None,
) -> dict[str, Any]:
    created_at = now_iso()
    event_id = f"hvqevt-{uuid.uuid4().hex[:12]}"
    normalized_payload = payload if isinstance(payload, dict) else {}
    normalized_evidence = dedupe_strings(coerce_string_list(evidence_paths or [], max_items=16), max_items=16)
    conn.execute(
        f"""
        INSERT INTO {EVENT_TABLE}(event_id, query_id, event_type, created_at, state, resolution_class, source_ref, summary, payload_json, evidence_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            event_id,
            coerce_text(query_id),
            coerce_text(event_type),
            created_at,
            coerce_text(state),
            coerce_text(resolution_class),
            coerce_text(source_ref),
            normalize_preview(summary, 220),
            json.dumps(normalized_payload, ensure_ascii=True),
            json.dumps(normalized_evidence, ensure_ascii=True),
        ),
    )
    file_event = append_headvoice_query_event_file(
        workspace,
        {
            "eventType": event_type,
            "queryId": query_id,
            "state": state,
            "resolutionClass": resolution_class,
            "createdAt": created_at,
            "sourceRef": source_ref,
            "summary": summary,
            "evidencePaths": normalized_evidence,
        },
    )
    return {"eventId": event_id, "createdAt": created_at, "fileEvent": file_event}


def upsert_query_row(
    conn: sqlite3.Connection,
    *,
    query_id: str,
    state: str,
    created_at: str,
    priority: str,
    surface: str,
    thread_id: str,
    requested_mode: str,
    max_roundtrip_remaining: int,
    question_text: str,
    ingress_source: str,
    source_row_ref: str,
    resolution_class: str = "",
    resolution_ref: str = "",
    claim_token: str = "",
    claim_owner: str = "",
    claimed_at: str = "",
    claim_expires_at: str = "",
    resolved_at: str = "",
    archived_at: str = "",
    review_due_at: str = "",
    archive_due_at: str = "",
    legacy_imported: bool = False,
    payload: dict[str, Any] | None = None,
    evidence_paths: list[str] | None = None,
) -> dict[str, Any]:
    normalized_state = coerce_text(state).lower()
    if normalized_state not in QUERY_STATES:
        normalized_state = "pending"
    normalized_created = coerce_text(created_at) or now_iso()
    normalized_priority = "now" if coerce_text(priority).lower() in {"now", "urgent", "immediate", "priority"} else "normal"
    normalized_surface = coerce_text(surface).lower() or "main"
    normalized_thread = coerce_text(thread_id) or "internal_voice"
    normalized_requested_mode = coerce_text(requested_mode).upper() or "PLAN"
    normalized_payload = payload if isinstance(payload, dict) else {}
    normalized_evidence = dedupe_strings(coerce_string_list(evidence_paths or [], max_items=16), max_items=16)
    updated_at = now_iso()
    conn.execute(
        f"""
        INSERT INTO {QUERY_TABLE}(
          query_id, state, created_at, updated_at, claimed_at, claim_expires_at, resolved_at, archived_at,
          review_due_at, archive_due_at, priority, surface, thread_id, requested_mode, max_roundtrip_remaining,
          question_text, ingress_source, source_row_ref, resolution_class, resolution_ref, claim_token, claim_owner,
          legacy_imported, payload_json, evidence_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(query_id) DO UPDATE SET
          state = excluded.state,
          updated_at = excluded.updated_at,
          claimed_at = excluded.claimed_at,
          claim_expires_at = excluded.claim_expires_at,
          resolved_at = excluded.resolved_at,
          archived_at = excluded.archived_at,
          review_due_at = excluded.review_due_at,
          archive_due_at = excluded.archive_due_at,
          priority = excluded.priority,
          surface = excluded.surface,
          thread_id = excluded.thread_id,
          requested_mode = excluded.requested_mode,
          max_roundtrip_remaining = excluded.max_roundtrip_remaining,
          question_text = excluded.question_text,
          ingress_source = excluded.ingress_source,
          source_row_ref = excluded.source_row_ref,
          resolution_class = excluded.resolution_class,
          resolution_ref = excluded.resolution_ref,
          claim_token = excluded.claim_token,
          claim_owner = excluded.claim_owner,
          legacy_imported = excluded.legacy_imported,
          payload_json = excluded.payload_json,
          evidence_json = excluded.evidence_json;
        """,
        (
            coerce_text(query_id),
            normalized_state,
            normalized_created,
            updated_at,
            coerce_text(claimed_at),
            coerce_text(claim_expires_at),
            coerce_text(resolved_at),
            coerce_text(archived_at),
            coerce_text(review_due_at),
            coerce_text(archive_due_at),
            normalized_priority,
            normalized_surface,
            normalized_thread,
            normalized_requested_mode,
            max(0, coerce_int(max_roundtrip_remaining, 2)),
            coerce_text(question_text),
            coerce_text(ingress_source) or "headvoice_inbox",
            coerce_text(source_row_ref),
            coerce_text(resolution_class),
            coerce_text(resolution_ref),
            coerce_text(claim_token),
            coerce_text(claim_owner),
            1 if legacy_imported else 0,
            json.dumps(normalized_payload, ensure_ascii=True),
            json.dumps(normalized_evidence, ensure_ascii=True),
        ),
    )
    return fetch_query(conn, query_id) or {}


def summarize_state(conn: sqlite3.Connection, workspace: pathlib.Path, *, state_override: dict[str, Any] | None = None) -> dict[str, Any]:
    base = load_headvoice_query_state(workspace)
    counts = conn.execute(
        f"""
        SELECT
          SUM(CASE WHEN state = 'pending' THEN 1 ELSE 0 END) AS pending_count,
          SUM(CASE WHEN state = 'claimed' THEN 1 ELSE 0 END) AS claimed_count,
          SUM(CASE WHEN state = 'review_due' THEN 1 ELSE 0 END) AS review_due_count,
          SUM(CASE WHEN state = 'resolved' THEN 1 ELSE 0 END) AS resolved_count,
          SUM(CASE WHEN state = 'superseded' THEN 1 ELSE 0 END) AS superseded_count,
          SUM(CASE WHEN state = 'archived' THEN 1 ELSE 0 END) AS archived_count,
          SUM(CASE WHEN state = 'blocked' THEN 1 ELSE 0 END) AS blocked_count,
          SUM(CASE WHEN legacy_imported = 1 THEN 1 ELSE 0 END) AS legacy_imported_count
        FROM {QUERY_TABLE};
        """
    ).fetchone()
    oldest_pending = conn.execute(
        f"SELECT query_id, created_at FROM {QUERY_TABLE} WHERE state = 'pending' ORDER BY created_at ASC, query_id ASC LIMIT 1;"
    ).fetchone()
    oldest_review_due = conn.execute(
        f"SELECT query_id, created_at FROM {QUERY_TABLE} WHERE state = 'review_due' ORDER BY created_at ASC, query_id ASC LIMIT 1;"
    ).fetchone()
    claim_pressure_cutoff = iso_plus(now_iso(), minutes=CLAIM_EXPIRY_PRESSURE_MINUTES)
    claim_pressure = conn.execute(
        f"SELECT COUNT(*) AS count FROM {QUERY_TABLE} WHERE state = 'claimed' AND claim_expires_at != '' AND claim_expires_at <= ?;",
        (claim_pressure_cutoff,),
    ).fetchone()
    latest_event = conn.execute(
        f"SELECT summary, created_at FROM {EVENT_TABLE} ORDER BY created_at DESC LIMIT 1;"
    ).fetchone()
    out = {
        **base,
        "pendingCount": int(counts["pending_count"] or 0) if counts else 0,
        "claimedCount": int(counts["claimed_count"] or 0) if counts else 0,
        "reviewDueCount": int(counts["review_due_count"] or 0) if counts else 0,
        "resolvedCount": int(counts["resolved_count"] or 0) if counts else 0,
        "supersededCount": int(counts["superseded_count"] or 0) if counts else 0,
        "archivedCount": int(counts["archived_count"] or 0) if counts else 0,
        "blockedCount": int(counts["blocked_count"] or 0) if counts else 0,
        "legacyImportedCount": int(counts["legacy_imported_count"] or 0) if counts else 0,
        "claimExpiryPressureCount": int(claim_pressure["count"] or 0) if claim_pressure else 0,
        "oldestPendingQueryId": coerce_text(oldest_pending["query_id"]) if oldest_pending else "",
        "oldestPendingCreatedAt": coerce_text(oldest_pending["created_at"]) if oldest_pending else "",
        "oldestReviewDueQueryId": coerce_text(oldest_review_due["query_id"]) if oldest_review_due else "",
        "oldestReviewDueCreatedAt": coerce_text(oldest_review_due["created_at"]) if oldest_review_due else "",
        "latestEventSummary": coerce_text(latest_event["summary"]) if latest_event else "",
        "lastUpdatedAt": now_iso(),
    }
    if isinstance(state_override, dict):
        out.update(state_override)
    summary = (
        f"Headvoice queries: {int(out['pendingCount'])} pending, {int(out['claimedCount'])} claimed, "
        f"{int(out['reviewDueCount'])} review_due, {int(out['archivedCount'])} archived."
    )
    if int(out["claimExpiryPressureCount"]) > 0:
        summary = f"{summary} {int(out['claimExpiryPressureCount'])} claim(s) near expiry."
    if coerce_text(out.get("oldestPendingCreatedAt")):
        summary = f"{summary} Oldest pending at {coerce_text(out.get('oldestPendingCreatedAt'))}."
    runtime = sqlite_runtime_status()
    if not bool(runtime.get("safe")):
        summary = f"{summary} SQLite runtime {coerce_text(runtime.get('version'))} is inside the affected WAL-reset range."
    out["summary"] = normalize_preview(summary, 220)
    normalized = normalize_headvoice_query_state(out)
    write_json_file(workspace / STATE_REL, normalized)
    return normalized


def upsert_runtime_summary(conn: sqlite3.Connection, workspace: pathlib.Path, *, state_override: dict[str, Any] | None = None) -> dict[str, Any]:
    return summarize_state(conn, workspace, state_override=state_override)


def ingress_row_to_payload(row: dict[str, Any]) -> dict[str, Any]:
    item = row if isinstance(row, dict) else {}
    return {
        "kind": "headvoice_query_v1",
        "id": coerce_text(item.get("id")),
        "created_at": coerce_text(item.get("created_at")),
        "question": coerce_text(item.get("question")),
        "max_roundtrip_remaining": max(0, coerce_int(item.get("max_roundtrip_remaining"), 2)),
        "surface": coerce_text(item.get("surface")).lower() or "main",
        "thread_id": coerce_text(item.get("thread_id")) or "internal_voice",
        "requested_mode": coerce_text(item.get("requested_mode")).upper() or "PLAN",
        "priority": "now" if coerce_text(item.get("priority")).lower() in {"now", "urgent", "immediate", "priority"} else "normal",
    }


def query_subject_key(
    *,
    question_text: str,
    surface: str,
    thread_id: str,
    requested_mode: str,
) -> str:
    normalized_question = " ".join(coerce_text(question_text).lower().split())
    normalized_surface = coerce_text(surface).lower() or "main"
    normalized_thread = coerce_text(thread_id) or "internal_voice"
    normalized_mode = coerce_text(requested_mode).upper() or "PLAN"
    return "|".join([normalized_surface, normalized_thread, normalized_mode, normalized_question])


def append_query_ingress(
    workspace: pathlib.Path,
    row: dict[str, Any],
    *,
    source_ref: str = "headvoice_query_append",
) -> dict[str, Any]:
    payload = ingress_row_to_payload(row)
    query_id = coerce_text(payload.get("id"))
    if not query_id:
        return {"status": "FAIL", "reason": "missing_query_id"}
    conn = connect_db(workspace)
    try:
        existing = fetch_query(conn, query_id)
        if existing:
            state = upsert_runtime_summary(conn, workspace)
            conn.commit()
            return {
                "status": "PASS",
                "reason": "already_present",
                "query": existing,
                "headvoiceQueryState": state,
                "headvoiceQuerySummary": coerce_text(state.get("summary")),
            }
        created_at = coerce_text(payload.get("created_at")) or now_iso()
        review_due_at = iso_plus(created_at, hours=REVIEW_DUE_HOURS)
        archive_due_at = iso_plus(created_at, days=ARCHIVE_AFTER_DAYS)
        subject_key = query_subject_key(
            question_text=coerce_text(payload.get("question")),
            surface=coerce_text(payload.get("surface")),
            thread_id=coerce_text(payload.get("thread_id")),
            requested_mode=coerce_text(payload.get("requested_mode")),
        )
        superseded_ids: list[str] = []
        if subject_key:
            live_rows = conn.execute(
                f"""
                SELECT query_id
                FROM {QUERY_TABLE}
                WHERE state IN ('pending', 'claimed', 'review_due')
                  AND query_id != ?
                ORDER BY created_at ASC, query_id ASC;
                """,
                (query_id,),
            ).fetchall()
            for live_row in live_rows:
                live_id = coerce_text(live_row["query_id"])
                current = fetch_query(conn, live_id) or {}
                current_key = query_subject_key(
                    question_text=coerce_text(current.get("questionText")),
                    surface=coerce_text(current.get("surface")),
                    thread_id=coerce_text(current.get("threadId")),
                    requested_mode=coerce_text(current.get("requestedMode")),
                )
                if current_key != subject_key:
                    continue
                upsert_query_row(
                    conn,
                    query_id=live_id,
                    state="superseded",
                    created_at=coerce_text(current.get("createdAt")),
                    priority=coerce_text(current.get("priority")),
                    surface=coerce_text(current.get("surface")),
                    thread_id=coerce_text(current.get("threadId")),
                    requested_mode=coerce_text(current.get("requestedMode")),
                    max_roundtrip_remaining=max(0, coerce_int(current.get("maxRoundtripRemaining"), 2)),
                    question_text=coerce_text(current.get("questionText")),
                    ingress_source=coerce_text(current.get("ingressSource")),
                    source_row_ref=coerce_text(current.get("sourceRowRef")),
                    resolution_class="superseded_by_newer_query",
                    resolution_ref=query_id,
                    resolved_at=now_iso(),
                    review_due_at=coerce_text(current.get("reviewDueAt")),
                    archive_due_at=coerce_text(current.get("archiveDueAt")),
                    legacy_imported=bool(current.get("legacyImported")),
                    payload=current.get("payload") if isinstance(current.get("payload"), dict) else {},
                    evidence_paths=coerce_string_list(current.get("evidencePaths"), max_items=16),
                )
                append_query_event(
                    conn,
                    workspace,
                    query_id=live_id,
                    event_type="query_superseded",
                    state="superseded",
                    resolution_class="superseded_by_newer_query",
                    source_ref=source_ref,
                    summary=f"Headvoice query {live_id} was superseded by newer query {query_id}.",
                    payload=current.get("payload") if isinstance(current.get("payload"), dict) else {},
                    evidence_paths=coerce_string_list(current.get("evidencePaths"), max_items=16),
                )
                superseded_ids.append(live_id)
        query = upsert_query_row(
            conn,
            query_id=query_id,
            state="pending",
            created_at=created_at,
            priority=coerce_text(payload.get("priority")),
            surface=coerce_text(payload.get("surface")),
            thread_id=coerce_text(payload.get("thread_id")),
            requested_mode=coerce_text(payload.get("requested_mode")),
            max_roundtrip_remaining=max(0, coerce_int(payload.get("max_roundtrip_remaining"), 2)),
            question_text=coerce_text(payload.get("question")),
            ingress_source="headvoice_inbox",
            source_row_ref=f"{INBOX_REL.as_posix()}#{query_id}",
            review_due_at=review_due_at,
            archive_due_at=archive_due_at,
            payload=payload,
            evidence_paths=[str(INBOX_REL)],
        )
        append_query_event(
            conn,
            workspace,
            query_id=query_id,
            event_type="query_ingressed",
            state="pending",
            source_ref=source_ref,
            summary=f"Headvoice query {query_id} entered canonical pending state.",
            payload=payload,
            evidence_paths=[str(INBOX_REL)],
        )
        state = upsert_runtime_summary(conn, workspace)
        conn.commit()
        return {
            "status": "PASS",
            "reason": "canonical_pending_created",
            "query": query,
            "supersededQueryIds": superseded_ids,
            "headvoiceQueryState": state,
            "headvoiceQuerySummary": coerce_text(state.get("summary")),
        }
    finally:
        conn.close()


def _bridge_processed_ids(workspace: pathlib.Path) -> set[str]:
    bridge = read_json(workspace / BRIDGE_META_REL, {})
    processed = bridge.get("processedQueryIds") if isinstance(bridge.get("processedQueryIds"), list) else []
    return {coerce_text(item) for item in processed if coerce_text(item)}


def import_inbox(
    workspace: pathlib.Path,
    *,
    source_ref: str = "headvoice_query_import",
    force_bootstrap: bool = False,
) -> dict[str, Any]:
    inbox_rows = [ingress_row_to_payload(row) for row in read_jsonl(workspace / INBOX_REL) if coerce_text((row or {}).get("kind")) == "headvoice_query_v1"]
    processed_ids = _bridge_processed_ids(workspace)
    conn = connect_db(workspace)
    imported = 0
    legacy_resolved = 0
    legacy_archived = 0
    pending_imported = 0
    skipped_existing = 0
    updated_existing = 0
    try:
        cursor = load_import_cursor(conn, INBOX_CURSOR_NAME)
        bootstrap_mode = force_bootstrap or not bool(cursor.get("bootstrapCompleted"))
        for row in inbox_rows:
            query_id = coerce_text(row.get("id"))
            if not query_id:
                continue
            existing = fetch_query(conn, query_id)
            evidence_paths = [str(INBOX_REL), str(BRIDGE_META_REL)] if query_id in processed_ids else [str(INBOX_REL)]
            if existing:
                if query_id in processed_ids and coerce_text(existing.get("state")) in {"pending", "claimed", "review_due"}:
                    upsert_query_row(
                        conn,
                        query_id=query_id,
                        state="resolved",
                        created_at=coerce_text(existing.get("createdAt")),
                        priority=coerce_text(existing.get("priority")),
                        surface=coerce_text(existing.get("surface")),
                        thread_id=coerce_text(existing.get("threadId")),
                        requested_mode=coerce_text(existing.get("requestedMode")),
                        max_roundtrip_remaining=max(0, coerce_int(existing.get("maxRoundtripRemaining"), 2)),
                        question_text=coerce_text(existing.get("questionText")),
                        ingress_source=coerce_text(existing.get("ingressSource")) or "headvoice_inbox",
                        source_row_ref=coerce_text(existing.get("sourceRowRef")) or f"{INBOX_REL.as_posix()}#{query_id}",
                        resolution_class="legacy_processed_bridge_meta",
                        resolution_ref=str(BRIDGE_META_REL),
                        resolved_at=now_iso(),
                        review_due_at=coerce_text(existing.get("reviewDueAt")),
                        archive_due_at=coerce_text(existing.get("archiveDueAt")),
                        payload=row,
                        evidence_paths=dedupe_strings([*coerce_string_list(existing.get("evidencePaths"), max_items=16), *evidence_paths], max_items=16),
                        legacy_imported=bool(existing.get("legacyImported")),
                    )
                    append_query_event(
                        conn,
                        workspace,
                        query_id=query_id,
                        event_type="legacy_processed_resolved",
                        state="resolved",
                        resolution_class="legacy_processed_bridge_meta",
                        source_ref=source_ref,
                        summary=f"Legacy query {query_id} was marked resolved from bridge metadata.",
                        payload=row,
                        evidence_paths=evidence_paths,
                    )
                    updated_existing += 1
                else:
                    skipped_existing += 1
                continue
            created_at = coerce_text(row.get("created_at")) or now_iso()
            review_due_at = iso_plus(created_at, hours=REVIEW_DUE_HOURS)
            archive_due_at = iso_plus(created_at, days=ARCHIVE_AFTER_DAYS)
            state = "pending"
            resolution_class = ""
            resolution_ref = ""
            resolved_at = ""
            archived_at = ""
            legacy_imported = False
            event_type = "query_imported_pending"
            event_summary = f"Imported query {query_id} into canonical pending state."
            if query_id in processed_ids:
                state = "resolved"
                resolution_class = "legacy_processed_bridge_meta"
                resolution_ref = str(BRIDGE_META_REL)
                resolved_at = now_iso()
                legacy_imported = bootstrap_mode
                event_type = "legacy_processed_imported"
                event_summary = f"Imported legacy processed query {query_id} as resolved."
                legacy_resolved += 1
            elif bootstrap_mode:
                state = "archived"
                resolution_class = "legacy_backlog_auto_archive"
                resolution_ref = "one_time_import"
                archived_at = now_iso()
                legacy_imported = True
                event_type = "legacy_backlog_archived"
                event_summary = f"Imported legacy unprocessed query {query_id} as archived residue."
                legacy_archived += 1
            else:
                pending_imported += 1
            query = upsert_query_row(
                conn,
                query_id=query_id,
                state=state,
                created_at=created_at,
                priority=coerce_text(row.get("priority")),
                surface=coerce_text(row.get("surface")),
                thread_id=coerce_text(row.get("thread_id")),
                requested_mode=coerce_text(row.get("requested_mode")),
                max_roundtrip_remaining=max(0, coerce_int(row.get("max_roundtrip_remaining"), 2)),
                question_text=coerce_text(row.get("question")),
                ingress_source="headvoice_inbox",
                source_row_ref=f"{INBOX_REL.as_posix()}#{query_id}",
                resolution_class=resolution_class,
                resolution_ref=resolution_ref,
                resolved_at=resolved_at,
                archived_at=archived_at,
                review_due_at=review_due_at,
                archive_due_at=archive_due_at,
                legacy_imported=legacy_imported,
                payload=row,
                evidence_paths=evidence_paths,
            )
            append_query_event(
                conn,
                workspace,
                query_id=query_id,
                event_type=event_type,
                state=state,
                resolution_class=resolution_class,
                source_ref=source_ref,
                summary=event_summary,
                payload=query,
                evidence_paths=evidence_paths,
            )
            imported += 1
        write_import_cursor(
            conn,
            {
                "sourceName": INBOX_CURSOR_NAME,
                "lastOffset": len(inbox_rows),
                "lastQueryId": coerce_text(inbox_rows[-1].get("id")) if inbox_rows else "",
                "bootstrapCompleted": True if inbox_rows or bootstrap_mode else bool(cursor.get("bootstrapCompleted")),
                "updatedAt": now_iso(),
            },
        )
        state = upsert_runtime_summary(
            conn,
            workspace,
            state_override={"lastImportAt": now_iso()},
        )
        conn.commit()
        return {
            "status": "PASS",
            "reason": "headvoice_query_import_complete",
            "importedCount": imported,
            "pendingImportedCount": pending_imported,
            "legacyResolvedCount": legacy_resolved,
            "legacyArchivedCount": legacy_archived,
            "updatedExistingCount": updated_existing,
            "skippedExistingCount": skipped_existing,
            "bootstrapMode": bootstrap_mode,
            "headvoiceQueryState": state,
            "headvoiceQuerySummary": coerce_text(state.get("summary")),
        }
    finally:
        conn.close()


def reconcile_queries(
    workspace: pathlib.Path,
    *,
    source_ref: str = "headvoice_query_reconcile",
) -> dict[str, Any]:
    import_result = import_inbox(workspace, source_ref=source_ref)
    conn = connect_db(workspace)
    released_claims = 0
    review_due_count = 0
    archived_count = 0
    now_value = now_iso()
    try:
        expired_claims = conn.execute(
            f"SELECT query_id, priority, surface, thread_id, requested_mode, max_roundtrip_remaining, question_text, ingress_source, source_row_ref, created_at, review_due_at, archive_due_at, legacy_imported, payload_json, evidence_json FROM {QUERY_TABLE} WHERE state = 'claimed' AND claim_expires_at != '' AND claim_expires_at <= ?;",
            (now_value,),
        ).fetchall()
        for row in expired_claims:
            query_id = coerce_text(row["query_id"])
            existing_payload = read_json_text(row["payload_json"], {})
            existing_evidence = read_json_text(row["evidence_json"], [])
            upsert_query_row(
                conn,
                query_id=query_id,
                state="pending",
                created_at=coerce_text(row["created_at"]),
                priority=coerce_text(row["priority"]),
                surface=coerce_text(row["surface"]),
                thread_id=coerce_text(row["thread_id"]),
                requested_mode=coerce_text(row["requested_mode"]),
                max_roundtrip_remaining=max(0, coerce_int(row["max_roundtrip_remaining"], 2)),
                question_text=coerce_text(row["question_text"]),
                ingress_source=coerce_text(row["ingress_source"]),
                source_row_ref=coerce_text(row["source_row_ref"]),
                review_due_at=coerce_text(row["review_due_at"]),
                archive_due_at=coerce_text(row["archive_due_at"]),
                legacy_imported=bool(coerce_int(row["legacy_imported"])),
                payload=existing_payload,
                evidence_paths=coerce_string_list(existing_evidence, max_items=16),
            )
            append_query_event(
                conn,
                workspace,
                query_id=query_id,
                event_type="claim_expired_released",
                state="pending",
                source_ref=source_ref,
                summary=f"Claim on headvoice query {query_id} expired and was returned to pending.",
                payload=existing_payload,
                evidence_paths=coerce_string_list(existing_evidence, max_items=16),
            )
            released_claims += 1

        stale_pending = conn.execute(
            f"SELECT query_id, priority, surface, thread_id, requested_mode, max_roundtrip_remaining, question_text, ingress_source, source_row_ref, created_at, archive_due_at, legacy_imported, payload_json, evidence_json FROM {QUERY_TABLE} WHERE state = 'pending' AND review_due_at != '' AND review_due_at <= ?;",
            (now_value,),
        ).fetchall()
        for row in stale_pending:
            query_id = coerce_text(row["query_id"])
            existing_payload = read_json_text(row["payload_json"], {})
            existing_evidence = read_json_text(row["evidence_json"], [])
            upsert_query_row(
                conn,
                query_id=query_id,
                state="review_due",
                created_at=coerce_text(row["created_at"]),
                priority=coerce_text(row["priority"]),
                surface=coerce_text(row["surface"]),
                thread_id=coerce_text(row["thread_id"]),
                requested_mode=coerce_text(row["requested_mode"]),
                max_roundtrip_remaining=max(0, coerce_int(row["max_roundtrip_remaining"], 2)),
                question_text=coerce_text(row["question_text"]),
                ingress_source=coerce_text(row["ingress_source"]),
                source_row_ref=coerce_text(row["source_row_ref"]),
                review_due_at=now_value,
                archive_due_at=coerce_text(row["archive_due_at"]),
                legacy_imported=bool(coerce_int(row["legacy_imported"])),
                payload=existing_payload,
                evidence_paths=coerce_string_list(existing_evidence, max_items=16),
            )
            append_query_event(
                conn,
                workspace,
                query_id=query_id,
                event_type="stale_pending_escalated",
                state="review_due",
                source_ref=source_ref,
                summary=f"Headvoice query {query_id} aged into review_due.",
                payload=existing_payload,
                evidence_paths=coerce_string_list(existing_evidence, max_items=16),
            )
            review_due_count += 1

        stale_review_due = conn.execute(
            f"SELECT query_id, priority, surface, thread_id, requested_mode, max_roundtrip_remaining, question_text, ingress_source, source_row_ref, created_at, review_due_at, legacy_imported, payload_json, evidence_json FROM {QUERY_TABLE} WHERE state = 'review_due' AND archive_due_at != '' AND archive_due_at <= ?;",
            (now_value,),
        ).fetchall()
        for row in stale_review_due:
            query_id = coerce_text(row["query_id"])
            existing_payload = read_json_text(row["payload_json"], {})
            existing_evidence = read_json_text(row["evidence_json"], [])
            upsert_query_row(
                conn,
                query_id=query_id,
                state="archived",
                created_at=coerce_text(row["created_at"]),
                priority=coerce_text(row["priority"]),
                surface=coerce_text(row["surface"]),
                thread_id=coerce_text(row["thread_id"]),
                requested_mode=coerce_text(row["requested_mode"]),
                max_roundtrip_remaining=max(0, coerce_int(row["max_roundtrip_remaining"], 2)),
                question_text=coerce_text(row["question_text"]),
                ingress_source=coerce_text(row["ingress_source"]),
                source_row_ref=coerce_text(row["source_row_ref"]),
                archived_at=now_value,
                review_due_at=coerce_text(row["review_due_at"]),
                archive_due_at=now_value,
                resolution_class="review_due_auto_archive",
                resolution_ref="reconcile",
                legacy_imported=bool(coerce_int(row["legacy_imported"])),
                payload=existing_payload,
                evidence_paths=coerce_string_list(existing_evidence, max_items=16),
            )
            append_query_event(
                conn,
                workspace,
                query_id=query_id,
                event_type="review_due_archived",
                state="archived",
                resolution_class="review_due_auto_archive",
                source_ref=source_ref,
                summary=f"Headvoice query {query_id} aged out of review_due and was archived.",
                payload=existing_payload,
                evidence_paths=coerce_string_list(existing_evidence, max_items=16),
            )
            archived_count += 1

        state = upsert_runtime_summary(
            conn,
            workspace,
            state_override={"lastReconcileAt": now_value},
        )
        conn.commit()
        return {
            "status": "PASS",
            "reason": "headvoice_query_reconcile_complete",
            "importResult": import_result,
            "releasedClaims": released_claims,
            "reviewDueTransitions": review_due_count,
            "archivedTransitions": archived_count,
            "headvoiceQueryState": state,
            "headvoiceQuerySummary": coerce_text(state.get("summary")),
        }
    finally:
        conn.close()


def canonical_pending_backlog_summary(workspace: pathlib.Path) -> dict[str, Any]:
    conn = connect_db(workspace)
    try:
        pending_count_row = conn.execute(
            f"SELECT COUNT(*) AS count FROM {QUERY_TABLE} WHERE state = 'pending';"
        ).fetchone()
        oldest_row = conn.execute(
            f"SELECT query_id, created_at FROM {QUERY_TABLE} WHERE state = 'pending' ORDER BY created_at ASC, query_id ASC LIMIT 1;"
        ).fetchone()
        return {
            "pendingQueryBacklogCount": int(pending_count_row["count"] or 0) if pending_count_row else 0,
            "oldestPendingQueryCreatedAt": coerce_text(oldest_row["created_at"]) if oldest_row else "",
            "oldestPendingQueryId": coerce_text(oldest_row["query_id"]) if oldest_row else "",
        }
    finally:
        conn.close()


def claim_next_pending_query(
    workspace: pathlib.Path,
    *,
    owner: str = RUNTIME_OWNER,
    source_ref: str = "headvoice_dreamer_tick",
    preferred_query_id: str = "",
) -> dict[str, Any] | None:
    conn = connect_db(workspace)
    try:
        conn.execute("BEGIN IMMEDIATE;")
        selected: sqlite3.Row | None = None
        preferred = coerce_text(preferred_query_id)
        if preferred:
            selected = conn.execute(
                f"SELECT * FROM {QUERY_TABLE} WHERE query_id = ? AND state = 'pending' LIMIT 1;",
                (preferred,),
            ).fetchone()
        if selected is None:
            selected = conn.execute(
                f"""
                SELECT *
                FROM {QUERY_TABLE}
                WHERE state = 'pending'
                ORDER BY
                  CASE WHEN priority = 'now' THEN 0 ELSE 1 END ASC,
                  created_at ASC,
                  query_id ASC
                LIMIT 1;
                """
            ).fetchone()
        if selected is None:
            conn.commit()
            return None
        query_id = coerce_text(selected["query_id"])
        claim_token = f"hvqclaim-{uuid.uuid4().hex[:12]}"
        claimed_at = now_iso()
        claim_expires_at = iso_plus(claimed_at, minutes=CLAIM_LEASE_MINUTES)
        payload = read_json_text(selected["payload_json"], {})
        evidence = coerce_string_list(read_json_text(selected["evidence_json"], []), max_items=16)
        upsert_query_row(
            conn,
            query_id=query_id,
            state="claimed",
            created_at=coerce_text(selected["created_at"]),
            priority=coerce_text(selected["priority"]),
            surface=coerce_text(selected["surface"]),
            thread_id=coerce_text(selected["thread_id"]),
            requested_mode=coerce_text(selected["requested_mode"]),
            max_roundtrip_remaining=max(0, coerce_int(selected["max_roundtrip_remaining"], 2)),
            question_text=coerce_text(selected["question_text"]),
            ingress_source=coerce_text(selected["ingress_source"]),
            source_row_ref=coerce_text(selected["source_row_ref"]),
            claim_token=claim_token,
            claim_owner=coerce_text(owner) or RUNTIME_OWNER,
            claimed_at=claimed_at,
            claim_expires_at=claim_expires_at,
            review_due_at=coerce_text(selected["review_due_at"]),
            archive_due_at=coerce_text(selected["archive_due_at"]),
            legacy_imported=bool(coerce_int(selected["legacy_imported"])),
            payload=payload,
            evidence_paths=evidence,
        )
        append_query_event(
            conn,
            workspace,
            query_id=query_id,
            event_type="query_claimed",
            state="claimed",
            source_ref=source_ref,
            summary=f"Headvoice query {query_id} was claimed by {coerce_text(owner) or RUNTIME_OWNER}.",
            payload={"claimToken": claim_token, "preferredQueryId": preferred},
            evidence_paths=evidence,
        )
        state = upsert_runtime_summary(conn, workspace)
        conn.commit()
        claimed = fetch_query(conn, query_id) or {}
        claimed["headvoiceQueryState"] = state
        claimed["headvoiceQuerySummary"] = coerce_text(state.get("summary"))
        return claimed
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def resolve_query(
    workspace: pathlib.Path,
    *,
    query_id: str,
    state: str,
    resolution_class: str,
    resolution_ref: str = "",
    source_ref: str = "headvoice_dreamer_finalize",
    payload_patch: dict[str, Any] | None = None,
    evidence_paths: list[str] | None = None,
) -> dict[str, Any]:
    normalized_state = coerce_text(state).lower()
    if normalized_state not in {"resolved", "blocked", "superseded", "archived"}:
        return {"status": "FAIL", "reason": f"unsupported_resolution_state:{normalized_state}"}
    conn = connect_db(workspace)
    try:
        existing = fetch_query(conn, query_id)
        if not existing:
            return {"status": "FAIL", "reason": "query_not_found"}
        existing_state = coerce_text(existing.get("state")).lower()
        if existing_state in TERMINAL_STATES and existing_state != normalized_state:
            return {"status": "FAIL", "reason": f"query_already_terminal:{existing_state}"}
        payload = existing.get("payload") if isinstance(existing.get("payload"), dict) else {}
        if isinstance(payload_patch, dict):
            payload = {**payload, **payload_patch}
        merged_evidence = dedupe_strings(
            [
                *coerce_string_list(existing.get("evidencePaths"), max_items=16),
                *coerce_string_list(evidence_paths or [], max_items=16),
            ],
            max_items=16,
        )
        resolved_at = now_iso() if normalized_state in {"resolved", "blocked", "superseded"} else coerce_text(existing.get("resolvedAt"))
        archived_at = now_iso() if normalized_state == "archived" else coerce_text(existing.get("archivedAt"))
        row = upsert_query_row(
            conn,
            query_id=coerce_text(existing.get("queryId")),
            state=normalized_state,
            created_at=coerce_text(existing.get("createdAt")),
            priority=coerce_text(existing.get("priority")),
            surface=coerce_text(existing.get("surface")),
            thread_id=coerce_text(existing.get("threadId")),
            requested_mode=coerce_text(existing.get("requestedMode")),
            max_roundtrip_remaining=max(0, coerce_int(existing.get("maxRoundtripRemaining"), 2)),
            question_text=coerce_text(existing.get("questionText")),
            ingress_source=coerce_text(existing.get("ingressSource")),
            source_row_ref=coerce_text(existing.get("sourceRowRef")),
            resolution_class=resolution_class,
            resolution_ref=coerce_text(resolution_ref),
            resolved_at=resolved_at,
            archived_at=archived_at,
            review_due_at=coerce_text(existing.get("reviewDueAt")),
            archive_due_at=coerce_text(existing.get("archiveDueAt")),
            legacy_imported=bool(existing.get("legacyImported")),
            payload=payload,
            evidence_paths=merged_evidence,
        )
        append_query_event(
            conn,
            workspace,
            query_id=coerce_text(existing.get("queryId")),
            event_type=f"query_{normalized_state}",
            state=normalized_state,
            resolution_class=resolution_class,
            source_ref=source_ref,
            summary=f"Headvoice query {coerce_text(existing.get('queryId'))} moved to {normalized_state}.",
            payload=payload,
            evidence_paths=merged_evidence,
        )
        state_summary = upsert_runtime_summary(conn, workspace)
        conn.commit()
        return {
            "status": "PASS",
            "reason": f"query_{normalized_state}",
            "query": row,
            "headvoiceQueryState": state_summary,
            "headvoiceQuerySummary": coerce_text(state_summary.get("summary")),
        }
    finally:
        conn.close()


def review_queries(
    workspace: pathlib.Path,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    filters = payload if isinstance(payload, dict) else {}
    query_id = coerce_text(filters.get("queryId"))
    state_filter = coerce_text(filters.get("state")).lower()
    limit = max(1, min(128, coerce_int(filters.get("limit"), 32)))
    conn = connect_db(workspace)
    try:
        clauses: list[str] = []
        params: list[Any] = []
        if query_id:
            clauses.append("query_id = ?")
            params.append(query_id)
        if state_filter:
            clauses.append("state = ?")
            params.append(state_filter)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = conn.execute(
            f"""
            SELECT *
            FROM {QUERY_TABLE}
            {where}
            ORDER BY created_at ASC, query_id ASC
            LIMIT ?;
            """,
            (*params, limit),
        ).fetchall()
        state = upsert_runtime_summary(conn, workspace)
        conn.commit()
        return {
            "status": "PASS",
            "reason": "headvoice_query_review",
            "headvoiceQueryState": state,
            "headvoiceQuerySummary": coerce_text(state.get("summary")),
            "headvoiceQueryEntries": [fetch_query(conn, coerce_text(row["query_id"])) or {} for row in rows],
            "sqliteRuntime": sqlite_runtime_status(),
        }
    finally:
        conn.close()
