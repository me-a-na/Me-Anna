#!/usr/bin/env python3
"""Controller-owned spacetime journal helpers for ME-ANNA."""

from __future__ import annotations

import hashlib
import json
import pathlib
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any


DB_REL = pathlib.Path("brain") / "_state" / "brain.db"
SPACETIME_JOURNAL_TABLE = "spacetime_journal"
SPACETIME_JOURNAL_CURSOR_TABLE = "spacetime_journal_cursors"

IMPORTABLE_SOURCES: dict[str, dict[str, str]] = {
    "temporal-events.jsonl": {
        "path": "brain/_state/lifecycle/temporal-events.jsonl",
        "stream": "temporal_intent",
        "organKey": "temporal_orchestration",
    },
    "temporal-mirror-events.jsonl": {
        "path": "brain/_state/lifecycle/temporal-mirror-events.jsonl",
        "stream": "lifecycle_temporal",
        "organKey": "temporal_orchestration",
    },
    "outbound-action-events.jsonl": {
        "path": "brain/_state/lifecycle/outbound-action-events.jsonl",
        "stream": "outbound_action",
        "organKey": "main_lane",
    },
    "controller-daemon-events.jsonl": {
        "path": "brain/_state/lifecycle/controller-daemon-events.jsonl",
        "stream": "lifecycle_controller",
        "organKey": "controller_daemon",
    },
    "temporal-worker-events.jsonl": {
        "path": "brain/_state/lifecycle/temporal-worker-events.jsonl",
        "stream": "lifecycle_temporal",
        "organKey": "temporal_worker",
    },
    "gateway-lifecycle-events.jsonl": {
        "path": "brain/_state/lifecycle/gateway-lifecycle-events.jsonl",
        "stream": "lifecycle_gateway",
        "organKey": "",
    },
    "main-lifecycle-events.jsonl": {
        "path": "brain/_state/lifecycle/main-lifecycle-events.jsonl",
        "stream": "turn",
        "organKey": "main_lane",
    },
    "backvoice-lifecycle-events.jsonl": {
        "path": "brain/_state/lifecycle/backvoice-lifecycle-events.jsonl",
        "stream": "lifecycle_backvoice",
        "organKey": "codex_backvoice",
    },
    "self-topology-events.jsonl": {
        "path": "brain/_state/lifecycle/self-topology-events.jsonl",
        "stream": "lifecycle_controller",
        "organKey": "",
    },
    "organism-identity-events.jsonl": {
        "path": "brain/_state/lifecycle/organism-identity-events.jsonl",
        "stream": "lifecycle_controller",
        "organKey": "",
    },
}


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def coerce_string_list(value: Any, *, max_items: int = 16) -> list[str]:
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


def dedupe_strings(values: list[str], *, max_items: int = 16) -> list[str]:
    out: list[str] = []
    for item in values:
        text = coerce_text(item)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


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
            for line in handle:
                text = line.strip()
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


def default_spacetime_journal_summary() -> dict[str, Any]:
    return {
        "available": False,
        "latestEventAt": "",
        "latestEventSummary": "",
        "counts24hByStream": {},
        "latestFailureSummary": "",
        "nextDueRef": "",
        "nextDueAt": "",
        "summary": "",
    }


def ensure_spacetime_journal_tables(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS spacetime_journal (
          event_id TEXT PRIMARY KEY,
          stream TEXT NOT NULL,
          event_type TEXT NOT NULL,
          occurred_at TEXT NOT NULL,
          recorded_at TEXT NOT NULL,
          lane TEXT NOT NULL DEFAULT '',
          organ_key TEXT NOT NULL DEFAULT '',
          session_key TEXT NOT NULL DEFAULT '',
          turn_id TEXT NOT NULL DEFAULT '',
          action_id TEXT NOT NULL DEFAULT '',
          temporal_intent_id TEXT NOT NULL DEFAULT '',
          workflow_id TEXT NOT NULL DEFAULT '',
          workflow_run_id TEXT NOT NULL DEFAULT '',
          operator_message_id TEXT NOT NULL DEFAULT '',
          queue_id TEXT NOT NULL DEFAULT '',
          source_ref TEXT NOT NULL DEFAULT '',
          summary TEXT NOT NULL DEFAULT '',
          payload_json TEXT NOT NULL DEFAULT '{}',
          evidence_json TEXT NOT NULL DEFAULT '[]',
          import_source TEXT NOT NULL DEFAULT '',
          dedupe_key TEXT NOT NULL DEFAULT ''
        );
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS spacetime_journal_cursors (
          source_name TEXT PRIMARY KEY,
          last_offset INTEGER NOT NULL DEFAULT 0,
          last_dedupe_key TEXT NOT NULL DEFAULT '',
          updated_at TEXT NOT NULL
        );
        """
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{SPACETIME_JOURNAL_TABLE}_occurred_at ON {SPACETIME_JOURNAL_TABLE}(occurred_at DESC);"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{SPACETIME_JOURNAL_TABLE}_stream_occurred ON {SPACETIME_JOURNAL_TABLE}(stream, occurred_at DESC);"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{SPACETIME_JOURNAL_TABLE}_session_occurred ON {SPACETIME_JOURNAL_TABLE}(session_key, occurred_at DESC);"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{SPACETIME_JOURNAL_TABLE}_turn_occurred ON {SPACETIME_JOURNAL_TABLE}(turn_id, occurred_at DESC);"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{SPACETIME_JOURNAL_TABLE}_action_occurred ON {SPACETIME_JOURNAL_TABLE}(action_id, occurred_at DESC);"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{SPACETIME_JOURNAL_TABLE}_intent_occurred ON {SPACETIME_JOURNAL_TABLE}(temporal_intent_id, occurred_at DESC);"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{SPACETIME_JOURNAL_TABLE}_workflow_occurred ON {SPACETIME_JOURNAL_TABLE}(workflow_id, occurred_at DESC);"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{SPACETIME_JOURNAL_TABLE}_message_occurred ON {SPACETIME_JOURNAL_TABLE}(operator_message_id, occurred_at DESC);"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{SPACETIME_JOURNAL_TABLE}_queue_occurred ON {SPACETIME_JOURNAL_TABLE}(queue_id, occurred_at DESC);"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{SPACETIME_JOURNAL_TABLE}_dedupe_key ON {SPACETIME_JOURNAL_TABLE}(dedupe_key);"
    )


def _dedupe_key_for_event(payload: dict[str, Any]) -> str:
    material = "|".join(
        [
            coerce_text(payload.get("stream")),
            coerce_text(payload.get("event_type")),
            coerce_text(payload.get("occurred_at")),
            coerce_text(payload.get("lane")),
            coerce_text(payload.get("organ_key")),
            coerce_text(payload.get("session_key")),
            coerce_text(payload.get("turn_id")),
            coerce_text(payload.get("action_id")),
            coerce_text(payload.get("temporal_intent_id")),
            coerce_text(payload.get("workflow_id")),
            coerce_text(payload.get("workflow_run_id")),
            coerce_text(payload.get("operator_message_id")),
            coerce_text(payload.get("queue_id")),
            coerce_text(payload.get("source_ref")),
            coerce_text(payload.get("import_source")),
            normalize_preview(payload.get("summary"), 220),
        ]
    )
    return hashlib.sha256(material.encode("utf-8", errors="replace")).hexdigest()


def _normalize_event(payload: dict[str, Any]) -> dict[str, Any]:
    item = payload if isinstance(payload, dict) else {}
    normalized = {
        "event_id": coerce_text(item.get("event_id")) or f"ste-{uuid.uuid4().hex[:20]}",
        "stream": coerce_text(item.get("stream")),
        "event_type": coerce_text(item.get("event_type")),
        "occurred_at": coerce_text(item.get("occurred_at")) or now_iso(),
        "recorded_at": coerce_text(item.get("recorded_at")) or now_iso(),
        "lane": coerce_text(item.get("lane")),
        "organ_key": coerce_text(item.get("organ_key")),
        "session_key": coerce_text(item.get("session_key")),
        "turn_id": coerce_text(item.get("turn_id")),
        "action_id": coerce_text(item.get("action_id")),
        "temporal_intent_id": coerce_text(item.get("temporal_intent_id")),
        "workflow_id": coerce_text(item.get("workflow_id")),
        "workflow_run_id": coerce_text(item.get("workflow_run_id")),
        "operator_message_id": coerce_text(item.get("operator_message_id")),
        "queue_id": coerce_text(item.get("queue_id")),
        "source_ref": coerce_text(item.get("source_ref")),
        "summary": normalize_preview(item.get("summary"), 220),
        "payload_json": json.dumps(item.get("payload_json") if isinstance(item.get("payload_json"), dict) else {}, ensure_ascii=True),
        "evidence_json": json.dumps(dedupe_strings(coerce_string_list(item.get("evidence_json"), max_items=24), max_items=24), ensure_ascii=True),
        "import_source": coerce_text(item.get("import_source")),
        "dedupe_key": coerce_text(item.get("dedupe_key")),
    }
    if not normalized["dedupe_key"]:
        normalized["dedupe_key"] = _dedupe_key_for_event(normalized)
    return normalized


def append_spacetime_event(
    workspace: pathlib.Path,
    payload: dict[str, Any],
    *,
    conn: sqlite3.Connection | None = None,
    commit: bool = True,
) -> dict[str, Any]:
    local_conn = conn
    created_local = False
    if local_conn is None:
        db_path = workspace / DB_REL
        db_path.parent.mkdir(parents=True, exist_ok=True)
        # Spacetime mirroring is secondary to the hot turn path. If the main
        # controller connection already holds a write lock, fail fast so callers
        # that catch mirror errors do not stall turn execution.
        local_conn = sqlite3.connect(str(db_path), timeout=0.25)
        created_local = True
    try:
        ensure_spacetime_journal_tables(local_conn)
        event = _normalize_event(payload if isinstance(payload, dict) else {})
        local_conn.execute(
            f"""
            INSERT OR IGNORE INTO {SPACETIME_JOURNAL_TABLE}(
              event_id, stream, event_type, occurred_at, recorded_at, lane, organ_key, session_key, turn_id, action_id,
              temporal_intent_id, workflow_id, workflow_run_id, operator_message_id, queue_id, source_ref, summary,
              payload_json, evidence_json, import_source, dedupe_key
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                event["event_id"],
                event["stream"],
                event["event_type"],
                event["occurred_at"],
                event["recorded_at"],
                event["lane"],
                event["organ_key"],
                event["session_key"],
                event["turn_id"],
                event["action_id"],
                event["temporal_intent_id"],
                event["workflow_id"],
                event["workflow_run_id"],
                event["operator_message_id"],
                event["queue_id"],
                event["source_ref"],
                event["summary"],
                event["payload_json"],
                event["evidence_json"],
                event["import_source"],
                event["dedupe_key"],
            ),
        )
        if commit:
            local_conn.commit()
        return event
    finally:
        if created_local:
            local_conn.close()


def _cursor_row(conn: sqlite3.Connection, source_name: str) -> dict[str, Any]:
    row = conn.execute(
        f"SELECT source_name, last_offset, last_dedupe_key, updated_at FROM {SPACETIME_JOURNAL_CURSOR_TABLE} WHERE source_name = ? LIMIT 1;",
        (source_name,),
    ).fetchone()
    if not row:
        return {"source_name": source_name, "last_offset": 0, "last_dedupe_key": "", "updated_at": ""}
    return {
        "source_name": coerce_text(row[0]),
        "last_offset": max(0, int(row[1] or 0)),
        "last_dedupe_key": coerce_text(row[2]),
        "updated_at": coerce_text(row[3]),
    }


def _write_cursor(conn: sqlite3.Connection, source_name: str, last_offset: int, last_dedupe_key: str) -> None:
    conn.execute(
        f"""
        INSERT INTO {SPACETIME_JOURNAL_CURSOR_TABLE}(source_name, last_offset, last_dedupe_key, updated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(source_name) DO UPDATE SET
          last_offset = excluded.last_offset,
          last_dedupe_key = excluded.last_dedupe_key,
          updated_at = excluded.updated_at;
        """,
        (source_name, max(0, int(last_offset)), coerce_text(last_dedupe_key), now_iso()),
    )


def _import_event_id(source_name: str, line_no: int) -> str:
    return f"imp-{hashlib.sha256(f'{source_name}:{line_no}'.encode('utf-8', errors='replace')).hexdigest()[:24]}"


def _normalize_imported_event(source_name: str, spec: dict[str, str], raw_event: dict[str, Any], line_no: int) -> dict[str, Any]:
    occurred_at = (
        coerce_text(raw_event.get("at"))
        or coerce_text(raw_event.get("createdAt"))
        or coerce_text(raw_event.get("updatedAt"))
        or now_iso()
    )
    event_type = coerce_text(raw_event.get("eventType")) or coerce_text(raw_event.get("eventKind")) or "imported_event"
    stream = coerce_text(spec.get("stream"))
    organ_key = coerce_text(spec.get("organKey"))
    lane = ""
    if stream == "turn":
        lane = "main_lane"
    elif stream == "lifecycle_backvoice":
        lane = "codex_backvoice"
    elif stream in {"temporal_intent", "lifecycle_temporal"}:
        lane = "temporal_orchestration"
    return {
        "event_id": _import_event_id(source_name, line_no),
        "stream": stream,
        "event_type": event_type,
        "occurred_at": occurred_at,
        "recorded_at": now_iso(),
        "lane": lane,
        "organ_key": organ_key,
        "session_key": coerce_text(raw_event.get("sessionKey")),
        "turn_id": coerce_text(raw_event.get("turnId")),
        "action_id": coerce_text(raw_event.get("actionId")),
        "temporal_intent_id": coerce_text(raw_event.get("temporalIntentId")),
        "workflow_id": coerce_text(raw_event.get("temporalWorkflowId")),
        "workflow_run_id": coerce_text(raw_event.get("temporalRunId")),
        "operator_message_id": coerce_text(raw_event.get("messageId")) or coerce_text(raw_event.get("operatorMessageId")),
        "queue_id": coerce_text(raw_event.get("queueId")),
        "source_ref": coerce_text(raw_event.get("sourceRef")),
        "summary": normalize_preview(raw_event.get("summary"), 220),
        "payload_json": raw_event,
        "evidence_json": coerce_string_list(raw_event.get("evidencePaths"), max_items=24),
        "import_source": source_name,
        "dedupe_key": hashlib.sha256(
            json.dumps({"source": source_name, "line": line_no, "event": raw_event}, ensure_ascii=True, sort_keys=True).encode(
                "utf-8", errors="replace"
            )
        ).hexdigest(),
    }


def import_legacy_sources(
    workspace: pathlib.Path,
    conn: sqlite3.Connection,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ensure_spacetime_journal_tables(conn)
    item = payload if isinstance(payload, dict) else {}
    requested_sources = coerce_string_list(item.get("sources"), max_items=32)
    selected = requested_sources or list(IMPORTABLE_SOURCES.keys())
    imported_rows = 0
    imported_sources: list[dict[str, Any]] = []
    for source_name in selected:
        spec = IMPORTABLE_SOURCES.get(source_name)
        if not isinstance(spec, dict):
            continue
        path = workspace / pathlib.Path(spec["path"])
        rows = read_jsonl(path)
        cursor = _cursor_row(conn, source_name)
        start_offset = max(0, int(cursor.get("last_offset") or 0))
        imported_for_source = 0
        last_dedupe_key = coerce_text(cursor.get("last_dedupe_key"))
        for line_index, raw_event in enumerate(rows[start_offset:], start=start_offset + 1):
            normalized = _normalize_imported_event(source_name, spec, raw_event, line_index)
            append_spacetime_event(workspace, normalized, conn=conn, commit=False)
            imported_for_source += 1
            imported_rows += 1
            last_dedupe_key = normalized["dedupe_key"]
        _write_cursor(conn, source_name, len(rows), last_dedupe_key)
        imported_sources.append(
            {
                "sourceName": source_name,
                "path": str(path.relative_to(workspace)).replace("\\", "/") if path.exists() else spec["path"],
                "importedCount": imported_for_source,
                "lastOffset": len(rows),
            }
        )
    conn.commit()
    summary = normalize_preview(
        f"Spacetime journal imported {imported_rows} event(s) from {len(imported_sources)} source stream(s).",
        220,
    )
    return {
        "available": True,
        "importedCount": imported_rows,
        "sources": imported_sources,
        "summary": summary,
    }


def build_spacetime_journal_summary(
    conn: sqlite3.Connection,
    *,
    next_due_ref: str = "",
    next_due_at: str = "",
) -> dict[str, Any]:
    ensure_spacetime_journal_tables(conn)
    out = default_spacetime_journal_summary()
    out["available"] = True
    latest = conn.execute(
        f"SELECT occurred_at, summary, event_type FROM {SPACETIME_JOURNAL_TABLE} ORDER BY occurred_at DESC, recorded_at DESC LIMIT 1;"
    ).fetchone()
    if latest:
        out["latestEventAt"] = coerce_text(latest[0])
        out["latestEventSummary"] = normalize_preview(latest[1], 220)
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=24)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    counts = conn.execute(
        f"SELECT stream, COUNT(*) AS count FROM {SPACETIME_JOURNAL_TABLE} WHERE occurred_at >= ? GROUP BY stream ORDER BY stream ASC;",
        (cutoff,),
    ).fetchall()
    out["counts24hByStream"] = {coerce_text(row[0]): max(0, int(row[1] or 0)) for row in counts}
    latest_failure = conn.execute(
        f"""
        SELECT occurred_at, summary
        FROM {SPACETIME_JOURNAL_TABLE}
        WHERE lower(event_type) LIKE '%fail%'
           OR lower(event_type) LIKE '%suppress%'
           OR lower(event_type) LIKE '%expired%'
        ORDER BY occurred_at DESC, recorded_at DESC
        LIMIT 1;
        """
    ).fetchone()
    if latest_failure:
        out["latestFailureSummary"] = normalize_preview(
            f"{coerce_text(latest_failure[0])}: {coerce_text(latest_failure[1])}",
            220,
        )
    out["nextDueRef"] = coerce_text(next_due_ref)
    out["nextDueAt"] = coerce_text(next_due_at)
    out["summary"] = normalize_preview(
        " / ".join(
            [
                f"latest {out['latestEventAt']}" if out["latestEventAt"] else "",
                f"next due {out['nextDueRef']}" if out["nextDueRef"] else "",
                out["latestFailureSummary"],
            ]
        ).strip(" /"),
        220,
    )
    return out


def review_spacetime_journal(conn: sqlite3.Connection, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    ensure_spacetime_journal_tables(conn)
    item = payload if isinstance(payload, dict) else {}
    clauses: list[str] = []
    params: list[Any] = []
    filter_map = {
        "sessionKey": "session_key",
        "turnId": "turn_id",
        "actionId": "action_id",
        "temporalIntentId": "temporal_intent_id",
        "workflowId": "workflow_id",
        "operatorMessageId": "operator_message_id",
        "queueId": "queue_id",
        "stream": "stream",
    }
    for key, column in filter_map.items():
        value = coerce_text(item.get(key))
        if value:
            clauses.append(f"{column} = ?")
            params.append(value)
    since = coerce_text(item.get("since"))
    if since:
        clauses.append("occurred_at >= ?")
        params.append(since)
    limit = max(1, min(200, int(item.get("limit") or 50)))
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = conn.execute(
        f"""
        SELECT event_id, stream, event_type, occurred_at, recorded_at, lane, organ_key, session_key, turn_id, action_id,
               temporal_intent_id, workflow_id, workflow_run_id, operator_message_id, queue_id, source_ref, summary,
               payload_json, evidence_json, import_source, dedupe_key
        FROM {SPACETIME_JOURNAL_TABLE}
        {where}
        ORDER BY occurred_at DESC, recorded_at DESC
        LIMIT ?;
        """,
        (*params, limit),
    ).fetchall()
    entries = []
    for row in rows:
        payload_json = json.loads(coerce_text(row[17]) or "{}")
        evidence_json = json.loads(coerce_text(row[18]) or "[]")
        entries.append(
            {
                "eventId": coerce_text(row[0]),
                "stream": coerce_text(row[1]),
                "eventType": coerce_text(row[2]),
                "occurredAt": coerce_text(row[3]),
                "recordedAt": coerce_text(row[4]),
                "lane": coerce_text(row[5]),
                "organKey": coerce_text(row[6]),
                "sessionKey": coerce_text(row[7]),
                "turnId": coerce_text(row[8]),
                "actionId": coerce_text(row[9]),
                "temporalIntentId": coerce_text(row[10]),
                "workflowId": coerce_text(row[11]),
                "workflowRunId": coerce_text(row[12]),
                "operatorMessageId": coerce_text(row[13]),
                "queueId": coerce_text(row[14]),
                "sourceRef": coerce_text(row[15]),
                "summary": coerce_text(row[16]),
                "payload": payload_json if isinstance(payload_json, dict) else {},
                "evidencePaths": evidence_json if isinstance(evidence_json, list) else [],
                "importSource": coerce_text(row[19]),
                "dedupeKey": coerce_text(row[20]),
            }
        )
    summary = build_spacetime_journal_summary(
        conn,
        next_due_ref=coerce_text(item.get("nextDueRef")),
        next_due_at=coerce_text(item.get("nextDueAt")),
    )
    return {
        "available": True,
        "entries": entries,
        "summary": summary,
    }
