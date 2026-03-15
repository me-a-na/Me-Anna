#!/usr/bin/env python3
"""Run controller-owned subjective-state drills in a disposable restore."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any


SCRIPT_PATH = pathlib.Path(__file__).resolve()
SCRIPT_DIR = SCRIPT_PATH.parent
MODULE_PATH = SCRIPT_DIR / "me_anna_ctl.py"
MODULE_SPEC = importlib.util.spec_from_file_location("me_anna_ctl", MODULE_PATH)
if MODULE_SPEC is None or MODULE_SPEC.loader is None:
    raise SystemExit(f"Unable to load controller module from {MODULE_PATH}")
ctl = importlib.util.module_from_spec(MODULE_SPEC)
sys.modules["me_anna_ctl"] = ctl
MODULE_SPEC.loader.exec_module(ctl)

FRONTIER_HEADINGS = [
    "## Subjective state",
    "## Agency / wake plan",
    "## Main perspective",
    "## Backvoice perspective",
    "## Active conversation",
    "## Transcript anchors",
]
SCENARIO_NAMES = [
    "healthy_baseline",
    "backvoice_unavailable",
    "main_gateway_unavailable",
    "explicit_retry_after",
    "both_lanes_unavailable",
    "continuity_missing",
    "reentry_accept",
    "reentry_contest",
    "reentry_uncertain",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run ME-ANNA subjective-state drills")
    parser.add_argument(
        "--workspace",
        default=str((SCRIPT_DIR / ".." / "..").resolve()),
        help="Disposable workspace root",
    )
    parser.add_argument(
        "--user-home",
        default=os.environ.get("USERPROFILE", ""),
        help="Disposable user-home root",
    )
    parser.add_argument(
        "--scenario",
        action="append",
        default=[],
        help="Scenario name to run; defaults to the full matrix",
    )
    return parser.parse_args()


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def isoformat_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def scenario_now() -> datetime:
    return now_utc().replace(microsecond=0)


def clear_jsonl(path: pathlib.Path) -> None:
    ctl.ensure_parent(path)
    path.write_text("", encoding="utf-8")


def bootstrap_workspace(workspace: pathlib.Path, user_home: pathlib.Path) -> dict[str, Any]:
    script = workspace / "brain" / "tools" / "bootstrap_me_anna_from_repo.ps1"
    cmd = [
        "powershell.exe",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(script),
        "-Workspace",
        str(workspace),
        "-UserHome",
        str(user_home),
        "-InputRoot",
        str(workspace / "private-state" / "full-save"),
        "-Apply",
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "USERPROFILE": str(user_home), "HOME": str(user_home)},
    )
    if proc.returncode != 0:
        raise RuntimeError(f"bootstrap failed: {(proc.stderr or proc.stdout).strip()}")
    return json.loads((proc.stdout or "").strip())


def controller_json(
    workspace: pathlib.Path,
    user_home: pathlib.Path,
    command: str,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    cmd = [
        sys.executable,
        str(workspace / "brain" / "tools" / "me_anna_ctl.py"),
        "--workspace",
        str(workspace),
        command,
    ]
    proc = subprocess.run(
        cmd,
        input=json.dumps(payload or {}, ensure_ascii=True),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "USERPROFILE": str(user_home), "HOME": str(user_home)},
    )
    if proc.returncode != 0:
        raise RuntimeError(f"controller command failed: {command}: {(proc.stderr or proc.stdout).strip()}")
    return json.loads((proc.stdout or "").strip())


def scenario_turn(session_key: str, scenario: str, created_at: datetime) -> dict[str, Any]:
    return {
        "turnId": f"{scenario}-{uuid.uuid4().hex[:12]}",
        "sessionKey": session_key,
        "turnMode": "analysis",
        "authorityClass": "safe_prepare",
        "verificationState": "verified",
        "updatedAt": isoformat_utc(created_at),
    }


def scenario_snapshot(session_key: str, scenario: str, next_action: str, created_at: datetime) -> dict[str, Any]:
    return {
        "snapshotId": f"{scenario}-snapshot-{uuid.uuid4().hex[:10]}",
        "sessionKey": session_key,
        "status": "verified",
        "summary": f"{scenario.replace('_', ' ')} drill snapshot",
        "nextAction": next_action,
        "createdAt": isoformat_utc(created_at),
    }


def build_drill_packet(session_key: str, scenario: str, created_at: datetime) -> dict[str, Any]:
    created_iso = isoformat_utc(created_at)
    freshness = ctl.build_continuity_freshness(created_iso)
    return {
        "kind": "me_anna_continuity_packet_v1",
        "packetId": f"{scenario}-{uuid.uuid4().hex[:12]}",
        "packetKind": "continuity_packet_v1",
        "sessionKey": session_key,
        "continuitySessionKey": session_key,
        "continuitySessionScope": "drill_session",
        "sourceLane": "main",
        "sourceRef": scenario,
        "createdAt": created_iso,
        "freshness": freshness,
        "rollingDelta": {
            "summary": f"{scenario.replace('_', ' ')} continuity drill is active.",
        },
        "exactTail": {
            "operator": f"operator requested {scenario.replace('_', ' ')} proof",
            "main": f"main is holding the {scenario.replace('_', ' ')} drill frontier",
            "backvoice": f"backvoice is paired to the {scenario.replace('_', ' ')} drill frontier",
        },
        "consumptionState": {
            "requiredFirst": True,
            "consumedBy": ["main"],
            "consumedAt": created_iso,
            "handoffAcknowledged": True,
            "handoffAcknowledgedAt": created_iso,
            "handoffFromPacketId": "",
            "handoffFromLane": "main",
            "handoffFromSourceRef": scenario,
        },
    }


def reset_lane(workspace: pathlib.Path, lane: str) -> None:
    state_rel, events_rel = ctl.lane_lifecycle_paths(lane)
    ctl.write_json_file(workspace / state_rel, ctl.default_lane_lifecycle_state(lane, state_rel, events_rel))
    clear_jsonl(workspace / events_rel)


def reset_subjective_files(workspace: pathlib.Path) -> None:
    ctl.write_json_file(workspace / ctl.SUBJECTIVE_STATE_REL, {})
    clear_jsonl(workspace / ctl.SUBJECTIVE_STATE_EVENTS_REL)
    ctl.write_json_file(workspace / ctl.MEMORY_COMPRESSION_STATE_REL, ctl.normalize_memory_compression_state({}))


def reset_gateway_events(workspace: pathlib.Path) -> None:
    clear_jsonl(workspace / ctl.GATEWAY_LIFECYCLE_EVENTS_REL)


def append_gateway_event(workspace: pathlib.Path, event: dict[str, Any]) -> None:
    normalized = ctl.normalize_gateway_lifecycle_event(event)
    ctl.append_jsonl(workspace / ctl.GATEWAY_LIFECYCLE_EVENTS_REL, normalized)


def seed_healthy_baseline(
    workspace: pathlib.Path,
    conn: Any,
    policy: dict[str, Any],
    runtime: dict[str, Any],
    scenario: str,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any], str]:
    seed_time = scenario_now()
    session_key = f"me-anna-subjective-proof-{scenario}"
    next_action = f"hold the bounded {scenario.replace('_', ' ')} proof frontier"
    latest_turn = scenario_turn(session_key, scenario, seed_time + timedelta(seconds=2))
    snapshot = scenario_snapshot(session_key, scenario, next_action, seed_time + timedelta(seconds=3))
    packet = build_drill_packet(session_key, scenario, seed_time + timedelta(seconds=1))

    reset_subjective_files(workspace)
    reset_gateway_events(workspace)
    reset_lane(workspace, "main")
    reset_lane(workspace, "backvoice")

    append_gateway_event(
        workspace,
        {
            "eventType": "gateway_recovered",
            "createdAt": isoformat_utc(seed_time),
            "requestId": f"gateway-{scenario}",
            "summary": "Gateway recovery verified for the subjective-state drill baseline.",
        },
    )
    ctl.append_lane_lifecycle_event(
        workspace,
        "main",
        {
            "eventType": "main_turn_ended",
            "createdAt": isoformat_utc(seed_time + timedelta(seconds=1)),
            "sessionKey": session_key,
            "turnId": latest_turn["turnId"],
            "turnMode": latest_turn["turnMode"],
            "authorityClass": latest_turn["authorityClass"],
            "verificationState": "verified",
            "summary": "Main ended a verified drill turn.",
        },
    )
    ctl.append_lane_lifecycle_event(
        workspace,
        "main",
        {
            "eventType": "main_verified_turn",
            "createdAt": isoformat_utc(seed_time + timedelta(seconds=2)),
            "sessionKey": session_key,
            "turnId": latest_turn["turnId"],
            "turnMode": latest_turn["turnMode"],
            "authorityClass": latest_turn["authorityClass"],
            "verificationState": "verified",
            "summary": "Main verified the healthy drill baseline.",
        },
    )
    ctl.append_lane_lifecycle_event(
        workspace,
        "backvoice",
        {
            "eventType": "backvoice_available",
            "createdAt": isoformat_utc(seed_time + timedelta(seconds=1)),
            "provider": "codex",
            "sessionKey": session_key,
            "turnId": latest_turn["turnId"],
            "summary": "Backvoice is reachable for the healthy drill baseline.",
        },
    )
    ctl.append_lane_lifecycle_event(
        workspace,
        "backvoice",
        {
            "eventType": "backvoice_provider_confirmed",
            "createdAt": isoformat_utc(seed_time + timedelta(seconds=2)),
            "provider": "codex",
            "sessionKey": session_key,
            "turnId": latest_turn["turnId"],
            "summary": "Backvoice provider confirmed for the healthy drill baseline.",
        },
    )

    runtime = ctl.ensure_runtime_defaults(runtime)
    runtime = ctl.apply_continuity_runtime_view(
        runtime,
        ctl.build_continuity_runtime_view(packet, False, "latest continuity packet available", session_key, "drill_session"),
    )
    ctl.write_json_file(workspace / ctl.HEADVOICE_CONTINUITY_LATEST_REL, packet)
    runtime["gatewayLifecycle"] = ctl.build_gateway_lifecycle_runtime(workspace)
    runtime["backvoiceLifecycle"] = ctl.load_lane_lifecycle_state(workspace, "backvoice")
    runtime["mainLifecycle"] = ctl.sync_main_lifecycle_state(conn, workspace, runtime, latest_turn, snapshot, persist=True)
    runtime = ctl.apply_lifecycle_runtime_state(runtime, runtime["backvoiceLifecycle"], runtime["mainLifecycle"])
    ctl.save_runtime_state(conn, runtime)
    return runtime, latest_turn, snapshot, packet, next_action


def load_runtime_for_refresh(
    workspace: pathlib.Path,
    conn: Any,
    policy: dict[str, Any],
    latest_turn: dict[str, Any],
    snapshot: dict[str, Any],
) -> dict[str, Any]:
    runtime = ctl.ensure_runtime_defaults(ctl.load_runtime_state(conn, policy))
    runtime["gatewayLifecycle"] = ctl.build_gateway_lifecycle_runtime(workspace)
    runtime["backvoiceLifecycle"] = ctl.load_lane_lifecycle_state(workspace, "backvoice")
    runtime["mainLifecycle"] = ctl.sync_main_lifecycle_state(conn, workspace, runtime, latest_turn, snapshot, persist=True)
    return runtime


def materialize_frontier(
    workspace: pathlib.Path,
    conn: Any,
    policy: dict[str, Any],
    runtime: dict[str, Any],
    latest_turn: dict[str, Any],
    snapshot: dict[str, Any],
    packet: dict[str, Any],
    next_action: str,
) -> dict[str, Any]:
    commitments = ctl.fetch_open_commitments(conn, limit=3)
    state = ctl.materialize_live_continuity_frontier(
        conn,
        workspace,
        policy,
        runtime,
        latest_turn["sessionKey"],
        latest_turn["turnId"],
        snapshot,
        packet,
        commitments,
        next_action,
    )
    runtime["memoryCompressionState"] = ctl.normalize_memory_compression_state(state)
    ctl.save_runtime_state(conn, runtime)
    return runtime["memoryCompressionState"]


def apply_subjective_refresh(
    workspace: pathlib.Path,
    conn: Any,
    policy: dict[str, Any],
    latest_turn: dict[str, Any],
    snapshot: dict[str, Any],
    packet: dict[str, Any],
    next_action: str,
    main_subjective_assessment: Any = None,
    main_reentry_assessment: Any = None,
    backvoice_subjective_assessment: Any = None,
    backvoice_reentry_assessment: Any = None,
    materialize: bool = True,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    runtime = load_runtime_for_refresh(workspace, conn, policy, latest_turn, snapshot)
    subjective_state = ctl.refresh_subjective_state(
        workspace,
        runtime,
        latest_turn=latest_turn,
        recovery_snapshot=snapshot,
        session_key=latest_turn["sessionKey"],
        next_action=next_action,
        continuity_packet=packet,
        main_subjective_assessment=main_subjective_assessment,
        main_reentry_assessment=main_reentry_assessment,
        backvoice_subjective_assessment=backvoice_subjective_assessment,
        backvoice_reentry_assessment=backvoice_reentry_assessment,
        persist=True,
    )
    runtime = ctl.apply_lifecycle_runtime_state(
        runtime,
        runtime.get("backvoiceLifecycle") if isinstance(runtime.get("backvoiceLifecycle"), dict) else {},
        runtime.get("mainLifecycle") if isinstance(runtime.get("mainLifecycle"), dict) else {},
        subjective_state=subjective_state,
    )
    memory_state = ctl.normalize_memory_compression_state(runtime.get("memoryCompressionState"))
    if materialize and packet and ctl.coerce_text(packet.get("packetId")):
        memory_state = materialize_frontier(workspace, conn, policy, runtime, latest_turn, snapshot, packet, next_action)
    else:
        ctl.save_runtime_state(conn, runtime)
    return subjective_state, memory_state, runtime


def read_frontier(workspace: pathlib.Path) -> str:
    frontier_path = workspace / ctl.MEMORY_COMPRESSION_CANONICAL_REL
    if not frontier_path.exists():
        return ""
    return frontier_path.read_text(encoding="utf-8")


def guardrail_snapshot(policy: dict[str, Any]) -> dict[str, Any]:
    openclaw_cfg = ctl.load_openclaw_config()
    agents = openclaw_cfg.get("agents") if isinstance(openclaw_cfg.get("agents"), dict) else {}
    defaults = agents.get("defaults") if isinstance(agents.get("defaults"), dict) else {}
    memory_search = defaults.get("memorySearch") if isinstance(defaults.get("memorySearch"), dict) else {}
    subagents = defaults.get("subagents") if isinstance(defaults.get("subagents"), dict) else {}
    backvoice = policy.get("backvoice") if isinstance(policy.get("backvoice"), dict) else {}
    return {
        "memorySearch.extraPaths": list(memory_search.get("extraPaths") or []),
        "subagents.maxConcurrent": int(subagents.get("maxConcurrent") or defaults.get("maxConcurrent") or 0),
        "backvoice.mode": ctl.coerce_text(backvoice.get("mode")),
    }


def assert_required_subsequence(event_types: list[str], required: list[str]) -> bool:
    index = 0
    for event_type in event_types:
        if index < len(required) and event_type == required[index]:
            index += 1
    return index == len(required)


def assert_counterpart_parity(subjective_state: dict[str, Any]) -> bool:
    counterpart = subjective_state.get("counterpartPerspective") if isinstance(subjective_state.get("counterpartPerspective"), dict) else {}
    return (
        counterpart.get("main") == subjective_state.get("mainPerspective")
        and counterpart.get("backvoice") == subjective_state.get("backvoicePerspective")
    )


def expect(condition: bool, label: str, failures: list[str]) -> None:
    if not condition:
        failures.append(label)


def set_backvoice_unreachable(workspace: pathlib.Path, latest_turn: dict[str, Any], created_at: datetime, retry_after_seconds: int = 0) -> None:
    retry_at = ""
    summary = "Backvoice drill outage simulated."
    provider_message = "Simulated backvoice outage for subjective-state drill."
    if retry_after_seconds > 0:
        retry_at = isoformat_utc(created_at + timedelta(seconds=retry_after_seconds))
        summary = f"Backvoice drill outage simulated with retry-after {retry_after_seconds} seconds."
        provider_message = f"429 rate limited; retry after {retry_after_seconds} seconds"
    ctl.append_lane_lifecycle_event(
        workspace,
        "backvoice",
        {
            "eventType": "backvoice_unreachable",
            "createdAt": isoformat_utc(created_at),
            "provider": "codex",
            "sessionKey": latest_turn["sessionKey"],
            "turnId": latest_turn["turnId"],
            "status": "fail",
            "causeHint": "rate_limited" if retry_after_seconds > 0 else "backvoice_unreachable",
            "retryAfterSeconds": retry_after_seconds,
            "retryAt": retry_at,
            "providerMessage": provider_message,
            "transportClass": "codex_lane",
            "summary": summary,
        },
    )


def set_backvoice_recovered(workspace: pathlib.Path, latest_turn: dict[str, Any], created_at: datetime) -> None:
    ctl.append_lane_lifecycle_event(
        workspace,
        "backvoice",
        {
            "eventType": "backvoice_recovered",
            "createdAt": isoformat_utc(created_at),
            "provider": "codex",
            "sessionKey": latest_turn["sessionKey"],
            "turnId": latest_turn["turnId"],
            "summary": "Backvoice drill recovery verified.",
        },
    )


def set_gateway_failure(workspace: pathlib.Path, created_at: datetime, summary: str) -> None:
    reset_gateway_events(workspace)
    append_gateway_event(
        workspace,
        {
            "eventType": "restart_failed",
            "createdAt": isoformat_utc(created_at),
            "requestId": f"gateway-fail-{uuid.uuid4().hex[:10]}",
            "summary": summary,
        },
    )


def force_continuity_missing(runtime: dict[str, Any]) -> dict[str, Any]:
    return ctl.apply_continuity_runtime_view(
        runtime,
        ctl.build_continuity_runtime_view({}, True, "continuity missing for subjective-state drill", "", "no_session_fallback"),
    )


def scenario_expectations(name: str) -> dict[str, Any]:
    return {
        "healthy_baseline": {"livedState": "full_consciousness", "causeClass": "healthy", "agencyLevel": "full_execute", "reentryStatus": ""},
        "backvoice_unavailable": {"livedState": "critique_blackout", "causeClass": "backvoice_unreachable", "agencyLevel": "bounded_execute", "reentryStatus": ""},
        "main_gateway_unavailable": {"livedState": "motor_impaired", "causeClass": "gateway_down", "agencyLevel": "recovery_only", "reentryStatus": ""},
        "explicit_retry_after": {"livedState": "forced_sleep", "causeClass": "rate_limited", "agencyLevel": "wait_only", "reentryStatus": ""},
        "both_lanes_unavailable": {"livedState": "dormant", "causeClass": "gateway_down", "agencyLevel": "wait_only", "reentryStatus": ""},
        "continuity_missing": {"livedState": "amnesia_risk", "causeClass": "continuity_missing", "agencyLevel": "ask_operator", "reentryStatus": ""},
        "reentry_accept": {"livedState": "full_consciousness", "causeClass": "healthy", "agencyLevel": "full_execute", "reentryStatus": "resolved"},
        "reentry_contest": {"livedState": "reentry_confusion", "causeClass": "healthy", "agencyLevel": "ask_operator", "reentryStatus": "contested"},
        "reentry_uncertain": {"livedState": "reentry_confusion", "causeClass": "healthy", "agencyLevel": "ask_operator", "reentryStatus": "uncertain"},
    }[name]


def run_scenario(workspace: pathlib.Path, user_home: pathlib.Path, scenario: str) -> dict[str, Any]:
    bootstrap_workspace(workspace, user_home)
    conn = ctl.connect_db(workspace)
    try:
        policy = ctl.load_policy(workspace)
        runtime = ctl.ensure_runtime_defaults(ctl.load_runtime_state(conn, policy))
        runtime, latest_turn, snapshot, packet, next_action = seed_healthy_baseline(workspace, conn, policy, runtime, scenario)
        healthy_state, healthy_memory, runtime = apply_subjective_refresh(
            workspace,
            conn,
            policy,
            latest_turn,
            snapshot,
            packet,
            next_action,
        )

        base_time = scenario_now() + timedelta(seconds=10)
        if scenario == "backvoice_unavailable":
            set_backvoice_unreachable(workspace, latest_turn, base_time)
            final_state, final_memory, runtime = apply_subjective_refresh(workspace, conn, policy, latest_turn, snapshot, packet, next_action)
        elif scenario == "main_gateway_unavailable":
            set_gateway_failure(workspace, base_time, "Gateway drill failure keeps main unable to move.")
            final_state, final_memory, runtime = apply_subjective_refresh(workspace, conn, policy, latest_turn, snapshot, packet, next_action)
        elif scenario == "explicit_retry_after":
            set_gateway_failure(workspace, base_time, "Gateway drill failure plus explicit retry-after keeps the self asleep.")
            set_backvoice_unreachable(workspace, latest_turn, base_time + timedelta(seconds=1), retry_after_seconds=2520)
            final_state, final_memory, runtime = apply_subjective_refresh(workspace, conn, policy, latest_turn, snapshot, packet, next_action)
        elif scenario == "both_lanes_unavailable":
            set_gateway_failure(workspace, base_time, "Gateway drill failure keeps main down.")
            set_backvoice_unreachable(workspace, latest_turn, base_time + timedelta(seconds=1))
            final_state, final_memory, runtime = apply_subjective_refresh(workspace, conn, policy, latest_turn, snapshot, packet, next_action)
        elif scenario == "continuity_missing":
            runtime = force_continuity_missing(runtime)
            ctl.write_json_file(workspace / ctl.HEADVOICE_CONTINUITY_LATEST_REL, {})
            ctl.save_runtime_state(conn, runtime)
            final_state, final_memory, runtime = apply_subjective_refresh(workspace, conn, policy, latest_turn, snapshot, {}, next_action, materialize=False)
        elif scenario == "reentry_accept":
            set_backvoice_unreachable(workspace, latest_turn, base_time)
            apply_subjective_refresh(workspace, conn, policy, latest_turn, snapshot, packet, next_action)
            set_backvoice_recovered(workspace, latest_turn, base_time + timedelta(seconds=2))
            final_state, final_memory, runtime = apply_subjective_refresh(
                workspace,
                conn,
                policy,
                latest_turn,
                snapshot,
                packet,
                next_action,
                backvoice_reentry_assessment={
                    "decision": "accept",
                    "summary": "Backvoice accepts the controller account after recovery.",
                    "confidence": 0.88,
                    "updatedAt": isoformat_utc(base_time + timedelta(seconds=3)),
                },
            )
        elif scenario == "reentry_contest":
            set_backvoice_unreachable(workspace, latest_turn, base_time)
            apply_subjective_refresh(workspace, conn, policy, latest_turn, snapshot, packet, next_action)
            set_backvoice_recovered(workspace, latest_turn, base_time + timedelta(seconds=2))
            final_state, final_memory, runtime = apply_subjective_refresh(
                workspace,
                conn,
                policy,
                latest_turn,
                snapshot,
                packet,
                next_action,
                backvoice_reentry_assessment={
                    "decision": "contest",
                    "summary": "Backvoice contests the stored account and asks for operator confirmation.",
                    "confidence": 0.81,
                    "updatedAt": isoformat_utc(base_time + timedelta(seconds=3)),
                },
            )
        elif scenario == "reentry_uncertain":
            set_backvoice_unreachable(workspace, latest_turn, base_time)
            apply_subjective_refresh(workspace, conn, policy, latest_turn, snapshot, packet, next_action)
            set_backvoice_recovered(workspace, latest_turn, base_time + timedelta(seconds=2))
            final_state, final_memory, runtime = apply_subjective_refresh(
                workspace,
                conn,
                policy,
                latest_turn,
                snapshot,
                packet,
                next_action,
                backvoice_reentry_assessment={
                    "decision": "uncertain",
                    "summary": "Backvoice is unsure whether the stored account is complete.",
                    "confidence": 0.64,
                    "updatedAt": isoformat_utc(base_time + timedelta(seconds=3)),
                },
            )
        else:
            final_state = healthy_state
            final_memory = healthy_memory

        status_surface = controller_json(workspace, user_home, "status")
        recover_surface = controller_json(workspace, user_home, "recover")
        recover_context = recover_surface.get("recoveryContextV2") if isinstance(recover_surface.get("recoveryContextV2"), dict) else {}
        frontier_text = read_frontier(workspace)
        event_types = [
            ctl.coerce_text(item.get("eventType"))
            for item in ctl.read_jsonl_tail(workspace / ctl.SUBJECTIVE_STATE_EVENTS_REL, max_items=32)
        ]
        expected = scenario_expectations(scenario)
        guardrails = guardrail_snapshot(policy)
        failures: list[str] = []

        expect(final_state.get("livedState") == expected["livedState"], "final livedState mismatch", failures)
        expect(final_state.get("causeClass") == expected["causeClass"], "final causeClass mismatch", failures)
        expect(final_state.get("agencyLevel") == expected["agencyLevel"], "final agencyLevel mismatch", failures)
        expect(ctl.coerce_text((final_state.get("reentryState") or {}).get("status")) == expected["reentryStatus"], "final reentry status mismatch", failures)
        if scenario == "explicit_retry_after":
            expect(bool(final_state.get("wakeAt")), "forced_sleep missing wakeAt", failures)
            expect(bool(final_state.get("nextProbeAt")), "forced_sleep missing nextProbeAt", failures)
        expect(assert_counterpart_parity(final_state), "counterpartPerspective parity failed in final subjective state", failures)
        expect(assert_counterpart_parity(status_surface.get("subjectiveState") if isinstance(status_surface.get("subjectiveState"), dict) else {}), "status subjectiveState alias parity failed", failures)
        expect(assert_counterpart_parity(recover_surface.get("subjectiveState") if isinstance(recover_surface.get("subjectiveState"), dict) else {}), "recover subjectiveState alias parity failed", failures)
        expect(assert_counterpart_parity((recover_context.get("subjectiveState") if isinstance(recover_context.get("subjectiveState"), dict) else {})), "recoveryContextV2 subjectiveState alias parity failed", failures)
        expect(assert_counterpart_parity((((final_memory.get("subjectiveState") or {}) if isinstance(final_memory.get("subjectiveState"), dict) else {}))), "memoryCompressionState subjectiveState alias parity failed", failures)
        expect(all(heading in frontier_text for heading in FRONTIER_HEADINGS), "frontier sections missing", failures)
        expect(guardrails["memorySearch.extraPaths"] == ["brain/nodes"], "memorySearch.extraPaths drifted", failures)
        expect(guardrails["subagents.maxConcurrent"] == 4, "subagents.maxConcurrent drifted", failures)

        required_sequence: list[str] = []
        if scenario == "reentry_accept":
            required_sequence = ["subjective_incident_opened", "reentry_requested", "reentry_assessed", "reentry_resolved"]
        elif scenario == "reentry_contest":
            required_sequence = ["subjective_incident_opened", "reentry_requested", "reentry_assessed", "reentry_contested"]
        elif scenario == "reentry_uncertain":
            required_sequence = ["subjective_incident_opened", "reentry_requested", "reentry_assessed"]
        if required_sequence:
            expect(assert_required_subsequence(event_types, required_sequence), "required reentry event sequence missing", failures)

        return {
            "scenario": scenario,
            "status": "PASS" if not failures else "FAIL",
            "expected": expected,
            "observed": {
                "livedState": ctl.coerce_text(final_state.get("livedState")),
                "causeClass": ctl.coerce_text(final_state.get("causeClass")),
                "agencyLevel": ctl.coerce_text(final_state.get("agencyLevel")),
                "wakeAt": ctl.coerce_text(final_state.get("wakeAt")),
                "nextProbeAt": ctl.coerce_text(final_state.get("nextProbeAt")),
                "reentryState": ctl.normalize_reentry_state(final_state.get("reentryState") if isinstance(final_state.get("reentryState"), dict) else {}),
                "summary": ctl.coerce_text(final_state.get("summary")),
            },
            "surfaceParity": {
                "statusLivedState": ctl.coerce_text(((status_surface.get("subjectiveState") or {}) if isinstance(status_surface.get("subjectiveState"), dict) else {}).get("livedState")),
                "recoverLivedState": ctl.coerce_text(((recover_surface.get("subjectiveState") or {}) if isinstance(recover_surface.get("subjectiveState"), dict) else {}).get("livedState")),
                "recoveryContextLivedState": ctl.coerce_text(((recover_context.get("subjectiveState") or {}) if isinstance(recover_context.get("subjectiveState"), dict) else {}).get("livedState")),
            },
            "eventTypes": event_types,
            "guardrails": guardrails,
            "frontierPath": str(ctl.MEMORY_COMPRESSION_CANONICAL_REL),
            "memoryCompressionState": final_memory,
            "failures": failures,
        }
    finally:
        conn.close()


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    user_home = pathlib.Path(args.user_home).resolve()
    scenarios = args.scenario or SCENARIO_NAMES
    invalid = [name for name in scenarios if name not in SCENARIO_NAMES]
    if invalid:
        print(json.dumps({"status": "ERROR", "reason": f"unknown scenarios: {', '.join(invalid)}"}, ensure_ascii=True))
        return 2

    results = [run_scenario(workspace, user_home, scenario) for scenario in scenarios]
    payload = {
        "status": "PASS" if all(item.get("status") == "PASS" for item in results) else "FAIL",
        "generatedAt": isoformat_utc(now_utc()),
        "workspace": str(workspace),
        "userHome": str(user_home),
        "scenarioCount": len(results),
        "results": results,
    }
    print(json.dumps(payload, ensure_ascii=True))
    return 0 if payload["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
