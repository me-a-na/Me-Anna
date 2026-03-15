#!/usr/bin/env python3
"""Regression selftest for continuity spine restoration and session hygiene."""

from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass
from pathlib import Path

import me_anna_ctl as ctl


@dataclass
class TestResult:
    name: str
    ok: bool
    detail: str


def make_workspace(prefix: str) -> Path:
    root = Path(tempfile.mkdtemp(prefix=prefix))
    workspace = root / "workspace"
    (workspace / "brain" / "_state" / "body" / "headvoice").mkdir(parents=True, exist_ok=True)
    (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
    (workspace / "docs").mkdir(parents=True, exist_ok=True)
    (workspace / "private-state" / "full-save").mkdir(parents=True, exist_ok=True)
    return workspace


def runtime_seed() -> dict[str, object]:
    runtime = ctl.ensure_runtime_defaults({})
    runtime["selfModel"] = {
        "currentPriorities": ["repair continuity spine"],
        "activeWhats": ["Does the live controller have a fresh canonical packet?"],
    }
    runtime["activeRoot"] = {
        "rootText": "Repair continuity spine",
        "rootKind": "situational_root",
    }
    runtime["wrapperFocus"] = {
        "title": "Repair continuity spine",
        "nextAction": "emit a fresh canonical continuity packet",
    }
    runtime["messageReadiness"] = {"state": "blocked", "reason": "await continuity repair"}
    return runtime


def seed_turn_plan(conn: ctl.sqlite3.Connection, session_key: str, turn_id: str, prompt_preview: str) -> None:
    ctl.upsert_turn_plan(
        conn,
        {
            "turnId": turn_id,
            "sessionKey": session_key,
            "agentId": "main",
            "turnMode": ctl.TURN_MODE_DEFAULT,
            "authorityClass": ctl.AUTHORITY_DEFAULT,
            "verificationState": ctl.VERIFICATION_PENDING,
            "promptHash": ctl.text_hash(prompt_preview),
            "promptPreview": prompt_preview,
            "planSummary": prompt_preview,
            "nextAction": "emit a fresh canonical continuity packet",
            "createdAt": ctl.now_iso(),
            "updatedAt": ctl.now_iso(),
        },
    )


def canonical_session_resolution_case() -> TestResult:
    workspace = make_workspace("continuity-session-resolution-")
    conn = ctl.connect_db(workspace)
    seed_turn_plan(conn, "__no_session__", "turn-synth", "synthetic fallback row")
    seed_turn_plan(conn, ctl.HEARTBEAT_SESSION_KEY, "turn-heartbeat", "heartbeat row")
    resolved = ctl.continuity_session_key(conn, "__no_session__")
    latest_turn = ctl.latest_visible_turn_plan(conn, "__no_session__")
    latest_turn_session = ctl.coerce_text(latest_turn["session_key"]) if latest_turn else ""
    ok = resolved == ctl.HEARTBEAT_SESSION_KEY and latest_turn_session == ctl.HEARTBEAT_SESSION_KEY
    return TestResult(
        "canonical_session_resolution",
        ok,
        json.dumps(
            {
                "resolvedSessionKey": resolved,
                "latestVisibleTurnSessionKey": latest_turn_session,
            },
            ensure_ascii=False,
        ),
    )


def continuity_emit_creates_packet_and_artifacts_case() -> TestResult:
    workspace = make_workspace("continuity-emit-")
    conn = ctl.connect_db(workspace)
    runtime = runtime_seed()
    seed_turn_plan(conn, ctl.HEARTBEAT_SESSION_KEY, "turn-emit", "emit canonical continuity")
    packet, error = ctl.ensure_live_continuity_packet(
        conn,
        workspace,
        "__no_session__",
        runtime,
        [],
        ctl.latest_visible_turn_plan(conn, ctl.HEARTBEAT_SESSION_KEY),
        {},
        source_lane="recovery",
        source_ref="continuity-spine-selftest",
        event_text="selftest continuity emit",
        provenance_summary="selftest continuity emit",
        uncertainty_class="mixed",
    )
    packet_id = ctl.coerce_text(packet.get("packetId"))
    latest = ctl.read_json(workspace / ctl.HEADVOICE_CONTINUITY_LATEST_REL, {})
    ok = (
        not error
        and ctl.coerce_text(packet.get("sessionKey")) == ctl.HEARTBEAT_SESSION_KEY
        and ctl.continuity_packet_exists(conn, packet_id)
        and ctl.continuity_packet_artifacts_present(workspace, packet)
        and ctl.coerce_text(latest.get("packetId")) == packet_id
    )
    return TestResult(
        "continuity_emit_creates_packet_and_artifacts",
        ok,
        json.dumps(
            {
                "error": error,
                "packetId": packet_id,
                "sessionKey": packet.get("sessionKey"),
                "artifactsPresent": ctl.continuity_packet_artifacts_present(workspace, packet),
            },
            ensure_ascii=False,
        ),
    )


def resolve_live_continuity_view_repairs_missing_packet_case() -> TestResult:
    workspace = make_workspace("continuity-view-repair-")
    conn = ctl.connect_db(workspace)
    runtime = runtime_seed()
    seed_turn_plan(conn, ctl.HEARTBEAT_SESSION_KEY, "turn-view", "repair missing continuity packet")
    continuity_view, error = ctl.resolve_live_continuity_view(
        conn,
        workspace,
        "__no_session__",
        "recovery",
        runtime,
        [],
        ctl.latest_visible_turn_plan(conn, ctl.HEARTBEAT_SESSION_KEY),
        {},
        mutate=False,
        source_ref="continuity-spine-selftest",
        event_text="selftest continuity repair",
        provenance_summary="selftest continuity repair",
        uncertainty_class="mixed",
    )
    continuity_state = continuity_view.get("continuityState") if isinstance(continuity_view.get("continuityState"), dict) else {}
    latest_packet = continuity_view.get("latestContinuityPacket") if isinstance(continuity_view.get("latestContinuityPacket"), dict) else {}
    ok = (
        not error
        and bool(continuity_state.get("available"))
        and ctl.coerce_text(continuity_view.get("continuitySessionKey")) == ctl.HEARTBEAT_SESSION_KEY
        and ctl.coerce_text(latest_packet.get("packetId"))
        and ctl.continuity_packet_artifacts_present(workspace, latest_packet)
    )
    return TestResult(
        "resolve_live_continuity_view_repairs_missing_packet",
        ok,
        json.dumps(
            {
                "error": error,
                "continuityState": continuity_state,
                "latestPacket": latest_packet,
            },
            ensure_ascii=False,
        ),
    )


def orphan_packet_refs_are_cleared_case() -> TestResult:
    workspace = make_workspace("continuity-orphan-clear-")
    conn = ctl.connect_db(workspace)
    ctl.write_json_file(
        workspace / ctl.MAIN_LIFECYCLE_STATE_REL,
        {
            "kind": "me_anna_main_lifecycle_state_v1",
            "lane": "main",
            "available": True,
            "sessionKey": ctl.HEARTBEAT_SESSION_KEY,
            "turnId": "turn-orphan",
            "packetId": "missing-packet-id",
            "latestEvent": {
                "eventType": "main_turn_failed",
                "createdAt": ctl.now_iso(),
                "sessionKey": ctl.HEARTBEAT_SESSION_KEY,
                "packetId": "missing-packet-id",
                "summary": "orphan packet ref",
            },
            "recentEvents": [],
            "summary": "orphan packet ref",
            "lastUpdatedAt": ctl.now_iso(),
        },
    )
    ctl.append_jsonl(
        workspace / ctl.MAIN_LIFECYCLE_EVENTS_REL,
        {
            "eventType": "main_turn_failed",
            "createdAt": ctl.now_iso(),
            "sessionKey": ctl.HEARTBEAT_SESSION_KEY,
            "packetId": "missing-packet-id",
            "summary": "orphan packet ref",
        },
    )
    runtime = runtime_seed()
    state = ctl.sync_main_lifecycle_state(conn, workspace, runtime, None, None, persist=True)
    latest_event = state.get("latestEvent") if isinstance(state.get("latestEvent"), dict) else {}
    recent_events = state.get("recentEvents") if isinstance(state.get("recentEvents"), list) else []
    ok = (
        ctl.coerce_text(state.get("packetId")) == ""
        and ctl.coerce_text(latest_event.get("packetId")) == ""
        and all(ctl.coerce_text(item.get("packetId")) == "" for item in recent_events if isinstance(item, dict))
    )
    return TestResult(
        "orphan_packet_refs_are_cleared",
        ok,
        json.dumps(
            {
                "statePacketId": state.get("packetId"),
                "latestEventPacketId": latest_event.get("packetId"),
                "recentEventPacketIds": [item.get("packetId") for item in recent_events if isinstance(item, dict)],
            },
            ensure_ascii=False,
        ),
    )


def main() -> int:
    tests = [
        canonical_session_resolution_case(),
        continuity_emit_creates_packet_and_artifacts_case(),
        resolve_live_continuity_view_repairs_missing_packet_case(),
        orphan_packet_refs_are_cleared_case(),
    ]
    passed = sum(1 for test in tests if test.ok)
    for test in tests:
        marker = "PASS" if test.ok else "FAIL"
        print(f"{marker} {test.name}: {test.detail}")
    print(f"PASS {passed}/{len(tests)}")
    return 0 if passed == len(tests) else 1


if __name__ == "__main__":
    raise SystemExit(main())
