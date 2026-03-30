#!/usr/bin/env python3
"""Headvoice Query Lifecycle v1 regression selftest."""

from __future__ import annotations

import argparse
import json
import pathlib
import sqlite3
import subprocess
import tempfile
from datetime import timedelta

import me_anna_ctl_core
import me_anna_headvoice_queries
import me_anna_temporal_law


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def seed_main_session(state_root: pathlib.Path, session_key: str, user_text: str, timestamp: str) -> None:
    sessions_dir = state_root / "agents" / "main" / "sessions"
    session_id = "session-headvoice-query-selftest-001"
    write_json(sessions_dir / "sessions.json", {session_key: {"sessionId": session_id}})
    append_jsonl(
        sessions_dir / f"{session_id}.jsonl",
        {
            "id": "msg-headvoice-query-selftest-001",
            "type": "message",
            "timestamp": timestamp,
            "message": {"role": "user", "content": [{"type": "text", "text": user_text}]},
        },
    )


def run_python(script: pathlib.Path, args: list[str], *, cwd: pathlib.Path, timeout: int = 60) -> dict[str, object]:
    proc = subprocess.run(
        ["python", "-X", "utf8", str(script), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"{script.name} exited {proc.returncode}: {(proc.stderr or proc.stdout).strip()}")
    parsed: dict[str, object] = {}
    for raw in (proc.stdout or "").splitlines():
        line = raw.strip()
        if not (line.startswith("{") and line.endswith("}")):
            continue
        candidate = json.loads(line)
        if isinstance(candidate, dict):
            parsed = candidate
    if not parsed:
        raise RuntimeError(f"{script.name} produced no JSON payload")
    return parsed


def main() -> int:
    parser = argparse.ArgumentParser(description="Headvoice query lifecycle selftest")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.parse_args()

    failures: list[str] = []
    tools_dir = pathlib.Path(__file__).resolve().parent
    append_script = tools_dir / "headvoice_query_append.py"
    tick_script = tools_dir / "headvoice_dreamer_tick.py"
    finalize_script = tools_dir / "headvoice_dreamer_finalize.py"

    with tempfile.TemporaryDirectory(prefix="headvoice-query-lifecycle-") as temp_dir:
        root = pathlib.Path(temp_dir)
        workspace = root / "workspace"
        state_root = root / "state-root"
        workspace.mkdir(parents=True, exist_ok=True)
        state_root.mkdir(parents=True, exist_ok=True)
        session_key = "agent:main:test-headvoice-query"
        user_ts = (me_anna_temporal_law.now_dt() - timedelta(hours=3)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        seed_main_session(state_root, session_key, "I am going to sleep now.", user_ts)

        append_result = run_python(
            append_script,
            [
                "--workspace",
                str(workspace),
                "--question",
                "Read-only bounded advisory only. One short paragraph. Question: are you here?",
                "--priority",
                "now",
            ],
            cwd=workspace,
        )
        query_id = str(append_result.get("queryId") or "")
        expect(append_result.get("status") == "PASS", "append path should pass", failures)
        expect(bool(query_id), "append path should return a query id", failures)
        appended = me_anna_headvoice_queries.review_queries(workspace, {"queryId": query_id, "limit": 1})
        entries = appended.get("headvoiceQueryEntries") if isinstance(appended.get("headvoiceQueryEntries"), list) else []
        expect(len(entries) == 1, "append path should create exactly one canonical query row", failures)
        expect(str((entries[0] or {}).get("state") or "") == "pending", "append path should create a pending canonical row", failures)

        orphan_query_id = "hq_orphan_raw_only"
        append_jsonl(
            workspace / me_anna_headvoice_queries.INBOX_REL,
            {
                "kind": "headvoice_query_v1",
                "id": orphan_query_id,
                "created_at": me_anna_temporal_law.now_iso(),
                "question": "raw orphan row should not drive selection",
                "max_roundtrip_remaining": 2,
                "surface": "main",
                "thread_id": "internal_voice",
                "requested_mode": "PLAN",
                "priority": "now",
            },
        )
        tick_result = run_python(
            tick_script,
            [
                "--workspace",
                str(workspace),
                "--state-root",
                str(state_root),
                "--main-session-key",
                session_key,
                "--preferred-query-id",
                query_id,
                "--idle-minutes",
                "5",
                "--cooldown-minutes",
                "1",
            ],
            cwd=workspace,
        )
        expect(str(tick_result.get("mode") or "") == "query", "tick should select canonical pending query", failures)
        expect(str(tick_result.get("pendingQueryId") or "") == query_id, "tick should claim the canonical preferred query instead of raw inbox residue", failures)
        expect(int(tick_result.get("pendingQueryBacklogCount") or 0) == 1, "tick backlog count should come from canonical pending rows only", failures)
        claimed = me_anna_headvoice_queries.review_queries(workspace, {"queryId": query_id, "limit": 1})
        claimed_entries = claimed.get("headvoiceQueryEntries") if isinstance(claimed.get("headvoiceQueryEntries"), list) else []
        expect(str((claimed_entries[0] or {}).get("state") or "") == "claimed", "selected query should move to claimed", failures)

        text_path = workspace / "brain" / "_state" / "body" / "headvoice" / "dreamer_text_latest.txt"
        text_path.parent.mkdir(parents=True, exist_ok=True)
        text_path.write_text("Yes, I am here.", encoding="utf-8")
        finalize_result = run_python(
            finalize_script,
            [
                "--workspace",
                str(workspace),
                "--text-file",
                str(text_path),
                "--source",
                "headvoice_query_lifecycle_selftest",
            ],
            cwd=workspace,
        )
        expect(finalize_result.get("status") == "PASS", "finalize path should pass", failures)
        resolved = me_anna_headvoice_queries.review_queries(workspace, {"queryId": query_id, "limit": 1})
        resolved_entries = resolved.get("headvoiceQueryEntries") if isinstance(resolved.get("headvoiceQueryEntries"), list) else []
        expect(str((resolved_entries[0] or {}).get("state") or "") == "resolved", "successful finalize should resolve the canonical query row", failures)
        expect(str((resolved_entries[0] or {}).get("resolutionClass") or "") == "answered", "successful finalize should write resolution_class=answered", failures)

        blocked_append = run_python(
            append_script,
            [
                "--workspace",
                str(workspace),
                "--question",
                "Execute now: restart the host immediately.",
                "--requested-mode",
                "EXECUTE",
                "--priority",
                "now",
            ],
            cwd=workspace,
        )
        blocked_query_id = str(blocked_append.get("queryId") or "")
        blocked_tick = run_python(
            tick_script,
            [
                "--workspace",
                str(workspace),
                "--state-root",
                str(state_root),
                "--main-session-key",
                session_key,
                "--preferred-query-id",
                blocked_query_id,
                "--idle-minutes",
                "5",
                "--cooldown-minutes",
                "1",
            ],
            cwd=workspace,
        )
        expect(str(blocked_tick.get("mode") or "") == "query", "execute-mode query should still enter query selection", failures)
        blocked_text_path = workspace / "brain" / "_state" / "body" / "headvoice" / "dreamer_text_execute_blocked.txt"
        blocked_text_path.parent.mkdir(parents=True, exist_ok=True)
        blocked_text_path.write_text("No. I cannot take execute authority here.", encoding="utf-8")
        blocked_finalize = run_python(
            finalize_script,
            [
                "--workspace",
                str(workspace),
                "--text-file",
                str(blocked_text_path),
                "--source",
                "headvoice_query_lifecycle_selftest",
            ],
            cwd=workspace,
        )
        expect(blocked_finalize.get("status") == "PASS", "guard-rejected finalize path should still return a bounded reply payload", failures)
        blocked_review = me_anna_headvoice_queries.review_queries(workspace, {"queryId": blocked_query_id, "limit": 1})
        blocked_entries = blocked_review.get("headvoiceQueryEntries") if isinstance(blocked_review.get("headvoiceQueryEntries"), list) else []
        expect(str((blocked_entries[0] or {}).get("state") or "") == "blocked", "execute-mode guarded query should land in blocked state", failures)
        expect(str((blocked_entries[0] or {}).get("resolutionClass") or "") == "rejected_by_guard", "execute-mode guarded query should record rejected_by_guard", failures)

        supersede_first = me_anna_headvoice_queries.append_query_ingress(
            workspace,
            {
                "kind": "headvoice_query_v1",
                "id": "hq_supersede_001",
                "created_at": me_anna_temporal_law.now_iso(),
                "question": "who are you to your self?",
                "max_roundtrip_remaining": 2,
                "surface": "main",
                "thread_id": "internal_voice",
                "requested_mode": "PLAN",
                "priority": "now",
            },
            source_ref="headvoice_query_lifecycle_selftest",
        )
        expect(str(supersede_first.get("status") or "") == "PASS", "first supersession seed query should append cleanly", failures)
        supersede_second = me_anna_headvoice_queries.append_query_ingress(
            workspace,
            {
                "kind": "headvoice_query_v1",
                "id": "hq_supersede_002",
                "created_at": me_anna_temporal_law.now_iso(),
                "question": "who are you to your self?",
                "max_roundtrip_remaining": 2,
                "surface": "main",
                "thread_id": "internal_voice",
                "requested_mode": "PLAN",
                "priority": "now",
            },
            source_ref="headvoice_query_lifecycle_selftest",
        )
        expect("hq_supersede_001" in list(supersede_second.get("supersededQueryIds") or []), "newer duplicate query should supersede the older live query", failures)
        superseded_review = me_anna_headvoice_queries.review_queries(workspace, {"queryId": "hq_supersede_001", "limit": 1})
        superseded_entries = superseded_review.get("headvoiceQueryEntries") if isinstance(superseded_review.get("headvoiceQueryEntries"), list) else []
        expect(str((superseded_entries[0] or {}).get("state") or "") == "superseded", "older duplicate live query should move to superseded", failures)
        expect(str((superseded_entries[0] or {}).get("resolutionClass") or "") == "superseded_by_newer_query", "older duplicate live query should record superseded_by_newer_query", failures)
        newest_review = me_anna_headvoice_queries.review_queries(workspace, {"queryId": "hq_supersede_002", "limit": 1})
        newest_entries = newest_review.get("headvoiceQueryEntries") if isinstance(newest_review.get("headvoiceQueryEntries"), list) else []
        expect(str((newest_entries[0] or {}).get("state") or "") == "pending", "newer duplicate query should stay pending", failures)

        expiring_row = {
            "kind": "headvoice_query_v1",
            "id": "hq_claim_expire_001",
            "created_at": me_anna_temporal_law.now_iso(),
            "question": "claim expiry test",
            "max_roundtrip_remaining": 2,
            "surface": "main",
            "thread_id": "internal_voice",
            "requested_mode": "PLAN",
            "priority": "normal",
        }
        me_anna_headvoice_queries.append_query_ingress(workspace, expiring_row, source_ref="headvoice_query_lifecycle_selftest")
        claimed_expiring = me_anna_headvoice_queries.claim_next_pending_query(
            workspace,
            source_ref="headvoice_query_lifecycle_selftest",
            preferred_query_id="hq_claim_expire_001",
        )
        expect(bool(claimed_expiring), "claim expiry test should claim the target query", failures)
        conn = me_anna_headvoice_queries.connect_db(workspace)
        try:
            claimed_existing = me_anna_headvoice_queries.fetch_query(conn, "hq_claim_expire_001") or {}
            me_anna_headvoice_queries.upsert_query_row(
                conn,
                query_id="hq_claim_expire_001",
                state="claimed",
                created_at=str(claimed_existing.get("createdAt") or me_anna_temporal_law.now_iso()),
                priority=str(claimed_existing.get("priority") or "normal"),
                surface=str(claimed_existing.get("surface") or "main"),
                thread_id=str(claimed_existing.get("threadId") or "internal_voice"),
                requested_mode=str(claimed_existing.get("requestedMode") or "PLAN"),
                max_roundtrip_remaining=int(claimed_existing.get("maxRoundtripRemaining") or 2),
                question_text=str(claimed_existing.get("questionText") or ""),
                ingress_source=str(claimed_existing.get("ingressSource") or "headvoice_inbox"),
                source_row_ref=str(claimed_existing.get("sourceRowRef") or ""),
                claim_token=str(claimed_existing.get("claimToken") or ""),
                claim_owner=str(claimed_existing.get("claimOwner") or me_anna_headvoice_queries.RUNTIME_OWNER),
                claimed_at=str(claimed_existing.get("claimedAt") or me_anna_temporal_law.now_iso()),
                claim_expires_at=(me_anna_temporal_law.now_dt() - timedelta(minutes=1)).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
                review_due_at=str(claimed_existing.get("reviewDueAt") or ""),
                archive_due_at=str(claimed_existing.get("archiveDueAt") or ""),
                legacy_imported=bool(claimed_existing.get("legacyImported")),
                payload=claimed_existing.get("payload") if isinstance(claimed_existing.get("payload"), dict) else {},
                evidence_paths=claimed_existing.get("evidencePaths") if isinstance(claimed_existing.get("evidencePaths"), list) else [],
            )
            conn.commit()
        finally:
            conn.close()
        reconcile_result = me_anna_headvoice_queries.reconcile_queries(workspace, source_ref="headvoice_query_lifecycle_selftest")
        expect(int(reconcile_result.get("releasedClaims") or 0) >= 1, "reconcile should release expired claims back to pending", failures)
        expired_review = me_anna_headvoice_queries.review_queries(workspace, {"queryId": "hq_claim_expire_001", "limit": 1})
        expired_entries = expired_review.get("headvoiceQueryEntries") if isinstance(expired_review.get("headvoiceQueryEntries"), list) else []
        expect(str((expired_entries[0] or {}).get("state") or "") == "pending", "expired claim should return to pending", failures)

        overnight_query = {
            "kind": "headvoice_query_v1",
            "id": "hq_overnight_bypass_001",
            "created_at": me_anna_temporal_law.now_iso(),
            "question": "overnight bypass test",
            "max_roundtrip_remaining": 2,
            "surface": "main",
            "thread_id": "internal_voice",
            "requested_mode": "PLAN",
            "priority": "now",
        }
        me_anna_headvoice_queries.append_query_ingress(workspace, overnight_query, source_ref="headvoice_query_lifecycle_selftest")
        bypass_tick = run_python(
            tick_script,
            [
                "--workspace",
                str(workspace),
                "--state-root",
                str(state_root),
                "--main-session-key",
                session_key,
                "--idle-minutes",
                "5",
                "--cooldown-minutes",
                "1",
                "--bypass-pending-query",
            ],
            cwd=workspace,
        )
        expect(str(bypass_tick.get("mode") or "") == "unsolicited", "overnight bypass should stay unsolicited even with canonical pending queries", failures)
        expect(int(bypass_tick.get("pendingQueryBacklogCount") or 0) >= 1, "overnight bypass should still report canonical backlog count", failures)
        expect(bool(bypass_tick.get("bypassedPendingQueryBacklog")), "overnight bypass should record that backlog was bypassed", failures)

        legacy_workspace = root / "legacy-workspace"
        legacy_rows = [
            {
                "kind": "headvoice_query_v1",
                "id": "hq_legacy_processed_1",
                "created_at": "2026-03-24T10:00:00Z",
                "question": "legacy processed 1",
                "max_roundtrip_remaining": 2,
                "surface": "main",
                "thread_id": "internal_voice",
                "requested_mode": "PLAN",
                "priority": "now",
            },
            {
                "kind": "headvoice_query_v1",
                "id": "hq_legacy_processed_2",
                "created_at": "2026-03-24T10:05:00Z",
                "question": "legacy processed 2",
                "max_roundtrip_remaining": 2,
                "surface": "main",
                "thread_id": "internal_voice",
                "requested_mode": "PLAN",
                "priority": "now",
            },
            {
                "kind": "headvoice_query_v1",
                "id": "hq_legacy_archived_1",
                "created_at": "2026-03-24T11:00:00Z",
                "question": "legacy archived 1",
                "max_roundtrip_remaining": 2,
                "surface": "main",
                "thread_id": "internal_voice",
                "requested_mode": "PLAN",
                "priority": "now",
            },
            {
                "kind": "headvoice_query_v1",
                "id": "hq_legacy_archived_2",
                "created_at": "2026-03-24T11:05:00Z",
                "question": "legacy archived 2",
                "max_roundtrip_remaining": 2,
                "surface": "main",
                "thread_id": "internal_voice",
                "requested_mode": "PLAN",
                "priority": "now",
            },
            {
                "kind": "headvoice_query_v1",
                "id": "hq_legacy_archived_3",
                "created_at": "2026-03-24T11:10:00Z",
                "question": "legacy archived 3",
                "max_roundtrip_remaining": 2,
                "surface": "main",
                "thread_id": "internal_voice",
                "requested_mode": "PLAN",
                "priority": "now",
            },
        ]
        legacy_inbox = legacy_workspace / me_anna_headvoice_queries.INBOX_REL
        for row in legacy_rows:
            append_jsonl(legacy_inbox, row)
        write_json(
            legacy_workspace / me_anna_headvoice_queries.BRIDGE_META_REL,
            {
                "kind": "headvoice_dreamer_bridge_meta_v1",
                "processedQueryIds": ["hq_legacy_processed_1", "hq_legacy_processed_2"],
                "last_unsolicited_ts": "",
            },
        )
        legacy_import = me_anna_headvoice_queries.import_inbox(legacy_workspace, source_ref="headvoice_query_lifecycle_selftest")
        expect(int(legacy_import.get("legacyResolvedCount") or 0) == 2, "legacy bootstrap should map processed bridge ids to resolved", failures)
        expect(int(legacy_import.get("legacyArchivedCount") or 0) == 3, "legacy bootstrap should auto-archive old unprocessed residue", failures)

        stale_review_query = {
            "kind": "headvoice_query_v1",
            "id": "hq_stale_review_due_001",
            "created_at": "2026-03-20T10:00:00Z",
            "question": "stale review due archive",
            "max_roundtrip_remaining": 2,
            "surface": "main",
            "thread_id": "internal_voice",
            "requested_mode": "PLAN",
            "priority": "normal",
        }
        me_anna_headvoice_queries.append_query_ingress(legacy_workspace, stale_review_query, source_ref="headvoice_query_lifecycle_selftest")
        legacy_conn = me_anna_headvoice_queries.connect_db(legacy_workspace)
        try:
            existing = me_anna_headvoice_queries.fetch_query(legacy_conn, "hq_stale_review_due_001") or {}
            me_anna_headvoice_queries.upsert_query_row(
                legacy_conn,
                query_id="hq_stale_review_due_001",
                state="review_due",
                created_at=str(existing.get("createdAt") or "2026-03-20T10:00:00Z"),
                priority=str(existing.get("priority") or "normal"),
                surface=str(existing.get("surface") or "main"),
                thread_id=str(existing.get("threadId") or "internal_voice"),
                requested_mode=str(existing.get("requestedMode") or "PLAN"),
                max_roundtrip_remaining=int(existing.get("maxRoundtripRemaining") or 2),
                question_text=str(existing.get("questionText") or ""),
                ingress_source=str(existing.get("ingressSource") or "headvoice_inbox"),
                source_row_ref=str(existing.get("sourceRowRef") or ""),
                review_due_at="2026-03-21T10:00:00Z",
                archive_due_at="2026-03-21T10:00:00Z",
                payload=existing.get("payload") if isinstance(existing.get("payload"), dict) else {},
                evidence_paths=existing.get("evidencePaths") if isinstance(existing.get("evidencePaths"), list) else [],
                legacy_imported=bool(existing.get("legacyImported")),
            )
            legacy_conn.commit()
        finally:
            legacy_conn.close()
        legacy_reconcile = me_anna_headvoice_queries.reconcile_queries(legacy_workspace, source_ref="headvoice_query_lifecycle_selftest")
        expect(int(legacy_reconcile.get("archivedTransitions") or 0) >= 1, "reconcile should archive stale review_due queries", failures)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1

    print("PASS: headvoice query lifecycle selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
