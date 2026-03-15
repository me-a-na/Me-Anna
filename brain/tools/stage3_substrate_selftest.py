#!/usr/bin/env python3
"""Selftest for the Stage 3 substrate sensor mesh and self-index."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

import me_anna_ctl as ctl


@dataclass
class CaseResult:
    name: str
    ok: bool
    detail: dict[str, Any]


def repo_workspace() -> Path:
    return Path(__file__).resolve().parents[2]


def make_workspace(prefix: str, source_workspace: Path) -> Path:
    root = Path(tempfile.mkdtemp(prefix=prefix))
    workspace = root / "workspace"
    for rel in [
        Path("brain") / "_state" / "lifecycle",
        Path("brain") / "_state" / "body" / "headvoice",
        Path("brain") / "_state" / "reports",
        Path("brain") / "tools",
        Path("brain") / "config",
        Path("docs"),
        Path("private-state") / "full-save",
    ]:
        (workspace / rel).mkdir(parents=True, exist_ok=True)
    for rel in [
        Path("brain") / "tools" / "me_anna_ctl.py",
        Path("brain") / "tools" / "body_v1_tick_once.py",
        Path("brain") / "config" / "me_anna_self_topology_registry.json",
    ]:
        shutil.copy2(source_workspace / rel, workspace / rel)
    return workspace


def seed_workspace(workspace: Path) -> None:
    conn = ctl.connect_db(workspace)
    runtime = ctl.ensure_runtime_defaults({})
    runtime["selfModel"] = {
        "currentPriorities": ["prove Stage 3 sensor mesh and self-index substrate"],
        "activeWhats": ["Do persistent watchers stay bounded while surfacing live embodiment truth?"],
    }
    runtime["activeRoot"] = {
        "rootText": "Stage 3 substrate selftest",
        "rootKind": "situational_root",
    }
    runtime["wrapperFocus"] = {
        "title": "Stage 3 substrate selftest",
        "nextAction": "verify watcher writes, wake dedupe, and self-index drilldown visibility",
    }
    runtime["messageReadiness"] = {"state": "resolved", "reason": "stage3 substrate selftest is bounded and internal-only"}
    ctl.save_runtime_state(conn, runtime)
    ctl.upsert_turn_plan(
        conn,
        {
            "turnId": "turn-stage3-substrate-baseline",
            "sessionKey": ctl.HEARTBEAT_SESSION_KEY,
            "agentId": "main",
            "turnMode": ctl.TURN_MODE_DEFAULT,
            "authorityClass": ctl.AUTHORITY_DEFAULT,
            "verificationState": "verified",
            "promptHash": ctl.text_hash("stage3 substrate baseline"),
            "promptPreview": "stage3 substrate baseline",
            "planSummary": "stage3 substrate baseline",
            "nextAction": "verify watcher substrate parity",
            "createdAt": ctl.now_iso(),
            "updatedAt": ctl.now_iso(),
        },
    )
    now = ctl.now_utc()
    sample_at = (now - timedelta(minutes=1)).astimezone(ctl.timezone.utc).isoformat().replace("+00:00", "Z")
    ctl.save_body_state_json(
        conn,
        "body/runtime_freshness_sample",
        {
            "available": True,
            "sourcePlanId": "heartbeat_check",
            "sourceRunId": "heartbeat-stage3-substrate-baseline",
            "sourceFinishedAt": sample_at,
            "freshnessCutoffAt": sample_at,
            "staleThresholdMinutes": 20,
            "sampleSize": 4,
            "staleRowsDropped": 0,
            "freshWindowEmpty": False,
            "latestObservedAt": sample_at,
            "latestFreshObservationAt": sample_at,
            "summary": "Fresh runtime window contains 4 row(s).",
        },
    )
    conn.execute(
        """
        INSERT INTO plan_runs(run_id, plan_id, started_at, finished_at, status, verifier_status, summary, result_json, evidence_refs_json, created_at)
        VALUES (?, 'gate_snapshot', ?, ?, 'PASS', 'PASS', 'class=runtime_surface_recovered', ?, '[]', ?);
        """,
        (
            "gate-run-stage3-baseline",
            (now - timedelta(minutes=3)).astimezone(ctl.timezone.utc).isoformat().replace("+00:00", "Z"),
            sample_at,
            json.dumps(
                {
                    "runtime": {
                        "sampleSize": 4,
                        "staleRowsDropped": 0,
                        "continuityFallbackRows": 0,
                        "structuralFallbackRows": 0,
                        "continuityZeroComparableRows": 0,
                        "structuralZeroComparableRows": 0,
                        "continuityGateBreachCount": 0,
                        "structuralGateBreachCount": 0,
                        "continuityFallbackReasonCounts": {},
                        "structuralFallbackReasonCounts": {},
                    },
                    "integrity": {"ok": True},
                    "fallbackRate": 0.0,
                    "mismatchRate": 0.0,
                },
                ensure_ascii=True,
            ),
            sample_at,
        ),
    )
    conn.commit()
    ctl.append_jsonl(
        workspace / ctl.GATEWAY_LIFECYCLE_EVENTS_REL,
        {
            "eventType": "gateway_recovered",
            "createdAt": ctl.now_iso(),
            "summary": "Gateway recovery verified.",
            "port": 18790,
        },
    )
    ctl.write_json_file(
        workspace / ctl.BACKVOICE_LIFECYCLE_STATE_REL,
        {
            "kind": "me_anna_backvoice_lifecycle_state_v1",
            "lane": "backvoice",
            "available": True,
            "phase": "reachable",
            "summary": "Backvoice is available.",
            "lastUpdatedAt": ctl.now_iso(),
        },
    )
    ctl.ensure_live_continuity_packet(
        conn,
        workspace,
        ctl.HEARTBEAT_SESSION_KEY,
        runtime,
        [],
        ctl.latest_visible_turn_plan(conn, ctl.HEARTBEAT_SESSION_KEY),
        {},
        source_lane="recovery",
        source_ref="stage3-substrate-selftest",
        event_text="stage3 substrate continuity emit",
        provenance_summary="stage3 substrate continuity emit",
        uncertainty_class="mixed",
    )


def run_controller_command(workspace: Path, command: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    controller = workspace / "brain" / "tools" / "me_anna_ctl.py"
    proc = subprocess.run(
        [sys.executable, str(controller), "--workspace", str(workspace), command],
        input=(json.dumps(payload, ensure_ascii=True) if payload is not None else ""),
        text=True,
        capture_output=True,
        encoding="utf-8",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"{command} failed\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    parsed = json.loads(proc.stdout)
    if not isinstance(parsed, dict):
        raise RuntimeError(f"{command} returned non-object JSON")
    return parsed


def run_body_plan(workspace: Path, plan_id: str) -> dict[str, Any]:
    body = workspace / "brain" / "tools" / "body_v1_tick_once.py"
    proc = subprocess.run(
        [sys.executable, str(body), "--workspace", str(workspace), "--plan-id", plan_id],
        text=True,
        capture_output=True,
        encoding="utf-8",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"{plan_id} failed\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    parsed = json.loads(proc.stdout)
    if not isinstance(parsed, dict):
        raise RuntimeError(f"{plan_id} returned non-object JSON")
    return parsed


def stage3_bundle(view: dict[str, Any]) -> dict[str, Any]:
    sensor_mesh = view.get("sensorMeshState") if isinstance(view.get("sensorMeshState"), dict) else {}
    pressure_state = view.get("pressureState") if isinstance(view.get("pressureState"), dict) else {}
    wake_state = view.get("wakeState") if isinstance(view.get("wakeState"), dict) else {}
    self_index = view.get("selfIndexSummary") if isinstance(view.get("selfIndexSummary"), dict) else {}
    return {
        "sensorMesh": {
            "activeWatcherCount": int(sensor_mesh.get("activeWatcherCount") or 0),
            "healthyWatcherCount": int(sensor_mesh.get("healthyWatcherCount") or 0),
            "activeWakeCount": int(sensor_mesh.get("activeWakeCount") or 0),
        },
        "pressureState": {
            "activeCount": len(pressure_state.get("activePressures") if isinstance(pressure_state.get("activePressures"), list) else []),
            "maxMagnitude": float(pressure_state.get("maxMagnitude") or 0.0),
        },
        "wakeState": {
            "activeCount": int(wake_state.get("activeCount") or 0),
            "backvoiceCount": int(wake_state.get("backvoiceCount") or 0),
            "mainCount": int(wake_state.get("mainCount") or 0),
        },
        "selfIndexSummary": {
            "available": bool(self_index.get("available")),
            "subjectCountsByKind": self_index.get("subjectCountsByKind") if isinstance(self_index.get("subjectCountsByKind"), dict) else {},
        },
    }


def runtime_watch_surface_parity_case(source_workspace: Path) -> CaseResult:
    workspace = make_workspace("stage3-runtime-watch-", source_workspace)
    seed_workspace(workspace)
    before = run_controller_command(workspace, "status")
    before_turn_id = ctl.coerce_text(((before.get("latestTurn") or {}) if isinstance(before.get("latestTurn"), dict) else {}).get("turnId"))
    result = run_controller_command(workspace, "sensor-watch", {"watcherKind": "runtime_watch"})
    status = run_controller_command(workspace, "status")
    recover = run_controller_command(workspace, "recover")
    after_turn_id = ctl.coerce_text(((status.get("latestTurn") or {}) if isinstance(status.get("latestTurn"), dict) else {}).get("turnId"))
    conn = ctl.connect_db(workspace)
    obs_count = int(
        conn.execute(
            "SELECT COUNT(*) FROM sensor_observations WHERE watcher_kind = 'runtime_watch';"
        ).fetchone()[0]
    )
    state_paths = [
        workspace / ctl.SENSOR_MESH_STATE_REL,
        workspace / ctl.PRESSURE_STATE_REL,
        workspace / ctl.SELF_INDEX_STATE_REL,
    ]
    ok = (
        str(result.get("status")) == "PASS"
        and obs_count >= 1
        and stage3_bundle(status) == stage3_bundle(recover)
        and all(path.exists() for path in state_paths)
        and before_turn_id == after_turn_id == "turn-stage3-substrate-baseline"
    )
    return CaseResult(
        "runtime_watch_surface_parity",
        ok,
        {
            "resultStatus": result.get("status"),
            "observationStatus": ((result.get("observation") or {}) if isinstance(result.get("observation"), dict) else {}).get("status"),
            "observationCount": obs_count,
            "statusBundle": stage3_bundle(status),
            "recoverBundle": stage3_bundle(recover),
            "statePaths": [str(path) for path in state_paths],
            "beforeTurnId": before_turn_id,
            "afterTurnId": after_turn_id,
        },
    )


def contradiction_triage_dedupe_case(source_workspace: Path) -> CaseResult:
    workspace = make_workspace("stage3-contradiction-", source_workspace)
    seed_workspace(workspace)
    conn = ctl.connect_db(workspace)
    ctl.ensure_contradiction(
        conn,
        ctl.HEARTBEAT_SESSION_KEY,
        "effect_boundary",
        "Operator boundary contradiction about the effect-bearing send path.",
        "Operator boundary contradiction about the effect-bearing send path remains unresolved.",
        [str(ctl.BLOCKED_MESSAGE_RESOLUTION_STATE_REL)],
        [str(ctl.BLOCKED_MESSAGE_RESOLUTION_STATE_REL)],
    )
    conn.commit()
    first = run_controller_command(workspace, "sensor-watch", {"watcherKind": "contradiction_triage"})
    second = run_controller_command(workspace, "sensor-watch", {"watcherKind": "contradiction_triage"})
    rows = conn.execute(
        """
        SELECT target_lane, requested_reasoning_effort, status
        FROM cognition_wake_requests
        WHERE source_watcher_kind = 'contradiction_triage' AND subject_key = 'contradiction_triage' AND status = 'active';
        """
    ).fetchall()
    ok = len(rows) == 1 and str(rows[0]["target_lane"]) == "main" and str(rows[0]["requested_reasoning_effort"]) == "xhigh"
    return CaseResult(
        "contradiction_triage_dedupe",
        ok,
        {
            "firstWakeRequests": first.get("wakeRequests"),
            "secondWakeRequests": second.get("wakeRequests"),
            "activeWakeRows": [dict(row) for row in rows],
        },
    )


def body_scheduler_bridge_case(source_workspace: Path) -> CaseResult:
    workspace = make_workspace("stage3-body-bridge-", source_workspace)
    seed_workspace(workspace)
    result = run_body_plan(workspace, "runtime_watch")
    conn = ctl.connect_db(workspace)
    obs_count = int(conn.execute("SELECT COUNT(*) FROM sensor_observations WHERE watcher_kind = 'runtime_watch';").fetchone()[0])
    ok = str(result.get("status")) in {"PASS", "WARN"} and obs_count >= 1
    return CaseResult(
        "body_scheduler_bridge",
        ok,
        {
            "status": result.get("status"),
            "summary": result.get("summary"),
            "observationCount": obs_count,
        },
    )


def self_index_skill_visibility_case(source_workspace: Path) -> CaseResult:
    workspace = make_workspace("stage3-self-index-", source_workspace)
    seed_workspace(workspace)
    run_controller_command(workspace, "sensor-watch", {"watcherKind": "runtime_watch"})
    state = ctl.read_json(workspace / ctl.SELF_INDEX_STATE_REL, {})
    subjects = state.get("subjects") if isinstance(state.get("subjects"), list) else []
    skill_catalog = ctl.load_me_anna_skill_catalog()
    skill_subjects = [
        item
        for item in subjects
        if isinstance(item, dict)
        and ctl.coerce_text(item.get("subjectKind")) == "capability"
        and ctl.coerce_text(item.get("canonicalId")).startswith("skill:me-anna-")
    ]
    ok = bool(skill_catalog) and bool(skill_subjects)
    return CaseResult(
        "self_index_skill_visibility",
        ok,
        {
            "skillCatalogCount": len(skill_catalog),
            "skillSubjects": [
                {
                    "canonicalId": item.get("canonicalId"),
                    "title": item.get("title"),
                }
                for item in skill_subjects[:8]
            ],
        },
    )


def run_all() -> list[CaseResult]:
    source_workspace = repo_workspace()
    return [
        runtime_watch_surface_parity_case(source_workspace),
        contradiction_triage_dedupe_case(source_workspace),
        body_scheduler_bridge_case(source_workspace),
        self_index_skill_visibility_case(source_workspace),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Stage 3 substrate selftest.")
    parser.parse_args()
    results = run_all()
    passed = sum(1 for item in results if item.ok)
    for item in results:
        status = "PASS" if item.ok else "FAIL"
        print(f"{status} {item.name}: {json.dumps(item.detail, ensure_ascii=True)}")
    print(f"SUMMARY {passed}/{len(results)}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
