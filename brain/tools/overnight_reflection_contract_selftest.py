#!/usr/bin/env python3
"""Overnight Reflection Contract v1 regression selftest."""

from __future__ import annotations

import json
import pathlib
import subprocess
import tempfile
from datetime import timedelta

import me_anna_ctl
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


def read_json(path: pathlib.Path) -> dict[str, object]:
    if not path.exists():
        return {}
    try:
        parsed = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def read_jsonl(path: pathlib.Path) -> list[dict[str, object]]:
    if not path.exists():
        return []
    rows: list[dict[str, object]] = []
    for raw in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        if not raw.strip():
            continue
        try:
            parsed = json.loads(raw)
        except Exception:
            continue
        if isinstance(parsed, dict):
            rows.append(parsed)
    return rows


def seed_main_session(state_root: pathlib.Path, session_key: str, user_text: str, timestamp: str) -> None:
    sessions_dir = state_root / "agents" / "main" / "sessions"
    session_id = "session-overnight-selftest-001"
    write_json(sessions_dir / "sessions.json", {session_key: {"sessionId": session_id}})
    session_row = {
        "id": "msg-overnight-selftest-001",
        "type": "message",
        "timestamp": timestamp,
        "message": {
            "role": "user",
            "content": [{"type": "text", "text": user_text}],
        },
    }
    append_jsonl(sessions_dir / f"{session_id}.jsonl", session_row)


def seed_pending_query(workspace: pathlib.Path, *, query_id: str, created_at: str) -> None:
    row = {
        "kind": "headvoice_query_v1",
        "id": query_id,
        "created_at": created_at,
        "question": "are you here?",
        "surface": "internal_voice",
        "thread_id": "internal_voice",
        "requested_mode": "PLAN",
        "priority": "now",
        "max_roundtrip_remaining": 2,
    }
    append_jsonl(workspace / me_anna_headvoice_queries.INBOX_REL, row)
    me_anna_headvoice_queries.append_query_ingress(workspace, row, source_ref="overnight_reflection_contract_selftest")


def run_headvoice_tick(workspace: pathlib.Path, state_root: pathlib.Path, *, session_key: str, bypass_pending_query: bool) -> dict[str, object]:
    script = pathlib.Path(__file__).resolve().with_name("headvoice_dreamer_tick.py")
    cmd = [
        "python",
        "-X",
        "utf8",
        str(script),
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
    ]
    if bypass_pending_query:
        cmd.append("--bypass-pending-query")
    proc = subprocess.run(
        cmd,
        cwd=str(workspace),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"headvoice_dreamer_tick.py exited {proc.returncode}: {(proc.stderr or proc.stdout).strip()}")
    parsed = json.loads(proc.stdout)
    return parsed if isinstance(parsed, dict) else {}


def seed_headvoice_packet(workspace: pathlib.Path, packet: dict[str, object]) -> None:
    write_json(workspace / me_anna_ctl_core.HEADVOICE_LATEST_REL, packet)


def build_packet(*, packet_id: str, significance: float | None, confidence: float) -> dict[str, object]:
    packet: dict[str, object] = {
        "kind": "headvoice_packet_v1",
        "id": packet_id,
        "confidence": confidence,
        "question_for_main": "Should main review this overnight reflection?",
        "proposals": [
            {
                "title": "Overnight reflection selftest",
                "why": "Overnight reflection produced a bounded internal artifact.",
                "suggested_next_step": {"summary": "Review the overnight reflection artifact."},
            }
        ],
        "internal_monologue": [{"a": "I kept the reflection bounded and internal."}],
    }
    if significance is not None:
        packet["significance"] = significance
    return packet


def main() -> int:
    failures: list[str] = []

    selection_workspace = pathlib.Path(tempfile.mkdtemp(prefix="overnight-reflection-selection-"))
    selection_state_root = selection_workspace / "state-root"
    session_key = "agent:main:overnight-selftest"
    idle_ts = (me_anna_temporal_law.now_dt() - timedelta(hours=3)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    stale_query_ts = (me_anna_temporal_law.now_dt() - timedelta(days=2)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    seed_main_session(selection_state_root, session_key, "I am going to sleep now.", idle_ts)
    seed_pending_query(selection_workspace, query_id="query-stale-001", created_at=stale_query_ts)

    query_mode = run_headvoice_tick(selection_workspace, selection_state_root, session_key=session_key, bypass_pending_query=False)
    expect(query_mode.get("status") == "PASS", "normal dreamer tick should succeed in query mode selftest", failures)
    expect(query_mode.get("mode") == "query", "without bypass, stale headvoice query backlog should still drive query mode", failures)
    expect(query_mode.get("reason") == "pending_query", "without bypass, dreamer tick should report pending_query", failures)

    seed_pending_query(selection_workspace, query_id="query-stale-002", created_at=stale_query_ts)
    bypass_mode = run_headvoice_tick(selection_workspace, selection_state_root, session_key=session_key, bypass_pending_query=True)
    expect(bypass_mode.get("status") == "PASS", "bypass dreamer tick should succeed", failures)
    expect(bypass_mode.get("mode") == "unsolicited", "overnight bypass mode should force unsolicited reflection instead of query mode", failures)
    expect(bool(bypass_mode.get("bypassedPendingQueryBacklog")), "overnight bypass mode should report that stale query backlog was bypassed", failures)
    expect(int(bypass_mode.get("pendingQueryBacklogCount") or 0) == 1, "overnight bypass mode should report the stale query backlog count", failures)
    expect(str(bypass_mode.get("pendingQueryId") or "") == "", "overnight bypass mode should not select a pending query id", failures)

    low_workspace = pathlib.Path(tempfile.mkdtemp(prefix="overnight-reflection-low-"))
    low_conn = me_anna_ctl.connect_db(low_workspace)
    low_packet = build_packet(packet_id="pkt-overnight-low-001", significance=None, confidence=0.61)
    seed_headvoice_packet(low_workspace, low_packet)
    low_state = me_anna_ctl_core.record_overnight_reflection_result(
        low_workspace,
        {
            "status": "PASS",
            "mode": "unsolicited",
            "reason": "idle_triggered",
            "dispatchId": "dispatch-low-001",
            "emittedId": "pkt-overnight-low-001",
            "providerRef": "openai-codex",
            "pendingQueryBacklogCount": 3,
            "oldestPendingQueryCreatedAt": stale_query_ts,
            "bypassedPendingQueryBacklog": True,
        },
        source_ref="overnight_reflection_contract_selftest.low",
        session_key="agent:main:heartbeat-monitor",
    )
    expect(str(low_state.get("lastOutcome") or "") == "produced", "low-significance overnight reflection should record produced outcome", failures)
    expect(not bool(low_state.get("surfacedToMain")), "low-significance overnight reflection should stay internal", failures)
    expect(bool(low_state.get("artifactPaths")), "low-significance overnight reflection should still write an artifact path", failures)
    low_artifact = low_workspace / pathlib.Path(str((low_state.get("artifactPaths") or [""])[0]))
    expect(low_artifact.exists(), "low-significance overnight reflection scratch artifact should exist", failures)
    expect(int(low_conn.execute("SELECT COUNT(*) FROM idle_deliberation_queue;").fetchone()[0]) == 0, "low-significance overnight reflection should not create a main queue item", failures)
    low_events = read_jsonl(low_workspace / me_anna_ctl_core.OVERNIGHT_REFLECTION_EVENTS_REL)
    expect(bool(low_events), "low-significance overnight reflection should append an overnight event", failures)

    high_workspace = pathlib.Path(tempfile.mkdtemp(prefix="overnight-reflection-high-"))
    high_conn = me_anna_ctl.connect_db(high_workspace)
    high_packet = build_packet(packet_id="pkt-overnight-high-001", significance=0.93, confidence=0.93)
    seed_headvoice_packet(high_workspace, high_packet)
    high_state = me_anna_ctl_core.record_overnight_reflection_result(
        high_workspace,
        {
            "status": "PASS",
            "mode": "unsolicited",
            "reason": "idle_triggered",
            "dispatchId": "dispatch-high-001",
            "emittedId": "pkt-overnight-high-001",
            "providerRef": "openai-codex",
            "pendingQueryBacklogCount": 2,
            "oldestPendingQueryCreatedAt": stale_query_ts,
            "bypassedPendingQueryBacklog": True,
        },
        source_ref="overnight_reflection_contract_selftest.high",
        session_key="agent:main:heartbeat-monitor",
    )
    expect(str(high_state.get("lastOutcome") or "") == "produced", "high-significance overnight reflection should record produced outcome", failures)
    expect(bool(high_state.get("surfacedToMain")), "high-significance overnight reflection should surface to main", failures)
    expect(bool(str(high_state.get("lastQueueId") or "")), "high-significance overnight reflection should record a queue id", failures)
    queued_row = high_conn.execute(
        "SELECT state FROM idle_deliberation_queue WHERE queue_id = ? LIMIT 1;",
        (str(high_state.get("lastQueueId") or ""),),
    ).fetchone()
    expect(bool(queued_row), "high-significance overnight reflection should create an idle deliberation queue row", failures)
    expect(str(queued_row[0] if queued_row else "") == "pending_main", "high-significance overnight reflection queue row should be promoted to pending_main", failures)
    expect(int(high_conn.execute("SELECT COUNT(*) FROM operator_messages;").fetchone()[0]) == 0, "overnight reflection should not send operator messages directly", failures)

    high_runtime = me_anna_ctl_core.load_runtime_state(high_conn)
    expect(
        str(((high_runtime.get("overnightReflectionState") or {}) if isinstance(high_runtime.get("overnightReflectionState"), dict) else {}).get("lastOutcome") or "") == "produced",
        "runtime state should expose overnight reflection state after a produced run",
        failures,
    )
    expect(bool(str(high_runtime.get("overnightReflectionSummary") or "").strip()), "runtime state should expose overnight reflection summary after a produced run", failures)

    blocked_workspace = pathlib.Path(tempfile.mkdtemp(prefix="overnight-reflection-blocked-"))
    blocked_conn = me_anna_ctl.connect_db(blocked_workspace)
    blocked_state = me_anna_ctl_core.record_overnight_reflection_result(
        blocked_workspace,
        {
            "status": "FAIL",
            "mode": "noop",
            "reason": "OAuth token refresh failed for openai-codex",
            "providerRef": "openai-codex",
            "pendingQueryBacklogCount": 4,
            "oldestPendingQueryCreatedAt": stale_query_ts,
            "bypassedPendingQueryBacklog": True,
        },
        source_ref="overnight_reflection_contract_selftest.blocked",
        session_key="agent:main:heartbeat-monitor",
    )
    expect(str(blocked_state.get("lastOutcome") or "") == "blocked", "provider/auth failure should record blocked overnight outcome", failures)
    expect(str(blocked_state.get("blockedCauseClass") or "") == "auth_expired", "provider/auth failure should classify as auth_expired", failures)
    expect(not bool(blocked_state.get("artifactPaths")), "blocked overnight reflection should not claim artifact paths", failures)
    expect(int(blocked_conn.execute("SELECT COUNT(*) FROM idle_reflections;").fetchone()[0]) == 0, "blocked overnight reflection should not record a fake successful idle reflection", failures)
    expect(int(blocked_conn.execute("SELECT COUNT(*) FROM idle_deliberation_queue;").fetchone()[0]) == 0, "blocked overnight reflection should not create a queue item", failures)
    blocked_state_file = read_json(blocked_workspace / me_anna_ctl_core.OVERNIGHT_REFLECTION_STATE_REL)
    blocked_events = read_jsonl(blocked_workspace / me_anna_ctl_core.OVERNIGHT_REFLECTION_EVENTS_REL)
    expect(str(blocked_state_file.get("lastOutcome") or "") == "blocked", "blocked overnight reflection should persist blocked state to disk", failures)
    expect(bool(blocked_events), "blocked overnight reflection should append an overnight event", failures)

    low_conn.close()
    high_conn.close()
    blocked_conn.close()

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1

    print("PASS: overnight reflection contract selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
