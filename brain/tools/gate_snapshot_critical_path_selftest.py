#!/usr/bin/env python3
"""Deterministic selftest for gate critical-path selection and projection."""

from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import me_anna_ctl as ctl


@dataclass
class TestResult:
    name: str
    ok: bool
    detail: str


def make_workspace(prefix: str) -> tuple[Path, Path]:
    root = Path(tempfile.mkdtemp(prefix=prefix))
    workspace = root / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    return root, workspace


def insert_gate_run(
    conn: Any,
    *,
    run_id: str,
    started_at: str,
    finished_at: str,
    status: str,
    summary: str,
    result: dict[str, Any],
) -> None:
    conn.execute(
        """
        INSERT INTO plan_runs(
            run_id, plan_id, started_at, finished_at, status, verifier_status, summary,
            result_json, evidence_refs_json, created_at
        )
        VALUES (?, 'gate_snapshot', ?, ?, ?, '', ?, ?, '[]', ?);
        """,
        (
            run_id,
            started_at,
            finished_at,
            status,
            summary,
            json.dumps(result, ensure_ascii=True),
            started_at,
        ),
    )
    conn.commit()


def structural_result(
    *,
    run_id: str = "",
    probe_scope: str = "bodyDefault",
    residue: bool = False,
) -> dict[str, Any]:
    residue_signals = ["historical_residue_only"] if residue else []
    return {
        "executionContext": "body_v1",
        "probeScope": probe_scope,
        "latencyP95Ms": 45349.0,
        "runtime": {
            "sampleSize": 120,
            "fallbackRate": 0.0,
            "mismatchRate": 0.0083,
            "nonForcedFallbackCount": 0,
            "gateBreachRows": 1,
            "continuityGateBreachCount": 0,
            "structuralGateBreachCount": 1,
            "continuityFallbackRows": 119,
            "structuralFallbackRows": 0,
            "continuityZeroComparableRows": 119,
            "structuralZeroComparableRows": 0,
            "continuityFallbackReasonCounts": {"low_overlap": 119},
            "structuralFallbackReasonCounts": {},
            "apiBudgetRateLimitDetected": False,
        },
        "classification": {
            "status": "classified",
            "primaryFault": "live_structural_gate_breach",
            "faultDomain": "structural",
            "residueSignals": residue_signals,
            "confidence": 0.97,
            "blockingImpact": "message_readiness_blocked_until_structural_shadow_isolated",
            "messageDisposition": "keep_pending_preclassification_message_unsent",
            "nextAction": ctl.ACTIVE_GATE_STRUCTURAL_NEXT_ACTION,
            "summary": "Primary fault is a live structural gate breach.",
            "strongSignals": ["gate_breach", "process_timeout", "process_nonzero_exit"],
            "runClass": "live_structural_gate_breach",
            "runReason": "live_structural_gate_breach",
            "sourcePlanId": "gate_snapshot",
            "sourceRunId": run_id,
            "sourceFinishedAt": "2026-03-14T03:00:37Z",
            "evidenceStatus": "direct_evidence",
            "uncertaintyClass": "grounded",
            "continuityEvidenceSummary": "Continuity fallback rows=119, zero-comparable rows=119, gate breaches=0, reasons=low_overlap=119.",
            "structuralEvidenceSummary": "Structural fallback rows=0, zero-comparable rows=0, gate breaches=1, reasons=none.",
        },
    }


def benign_result(*, residue: bool = False) -> dict[str, Any]:
    residue_signals = ["historical_residue_only"] if residue else []
    return {
        "executionContext": "body_v1",
        "probeScope": "bodyDefault",
        "latencyP95Ms": 31000.0,
        "runtime": {
            "sampleSize": 120,
            "fallbackRate": 0.0,
            "mismatchRate": 0.0,
            "gateBreachRows": 0,
            "continuityGateBreachCount": 0,
            "structuralGateBreachCount": 0,
            "continuityFallbackRows": 120,
            "structuralFallbackRows": 0,
            "continuityZeroComparableRows": 120,
            "structuralZeroComparableRows": 0,
            "benignContinuityFallbackCount": 120,
            "continuityFallbackReasonCounts": {"low_overlap": 120},
            "structuralFallbackReasonCounts": {},
            "apiBudgetRateLimitDetected": False,
        },
        "classification": {
            "status": "classified",
            "primaryFault": "benign_continuity_empty_overlap",
            "faultDomain": "continuity",
            "residueSignals": residue_signals,
            "confidence": 0.88,
            "blockingImpact": "historical_only",
            "messageDisposition": "keep_pending_preclassification_message_unsent",
            "nextAction": ctl.ACTIVE_GATE_THROUGHPUT_NEXT_ACTION,
            "summary": "Primary fault is benign continuity empty overlap.",
            "strongSignals": [],
            "runClass": "benign_continuity_empty_overlap",
            "runReason": "benign_continuity_empty_overlap",
            "sourcePlanId": "gate_snapshot",
            "evidenceStatus": "direct_evidence",
            "uncertaintyClass": "grounded",
        },
    }


def ambiguous_result() -> dict[str, Any]:
    return {
        "executionContext": "body_v1",
        "latencyP95Ms": 38047.0,
        "runtime": {
            "sampleSize": 120,
            "gateBreachRows": 1,
            "continuityGateBreachCount": 0,
            "structuralGateBreachCount": 0,
        },
    }


def wrapper_commitments() -> list[dict[str, Any]]:
    return [
        {
            "title": ctl.ACTIVE_GATE_WRAPPER_TITLE,
            "status": "watch",
            "nextAction": ctl.ACTIVE_GATE_CLASSIFICATION_NEXT_ACTION,
        },
        {
            "title": ctl.ACTIVE_GATE_PREREQUISITE_TITLE,
            "status": "watch",
            "nextAction": ctl.ACTIVE_GATE_STRUCTURAL_NEXT_ACTION,
        },
    ]


def latest_grounded_structural_wins_case() -> TestResult:
    _, workspace = make_workspace("gate-critical-structural-")
    conn = ctl.connect_db(workspace)
    insert_gate_run(
        conn,
        run_id="older-benign",
        started_at="2026-03-14T02:40:00Z",
        finished_at="2026-03-14T02:40:30Z",
        status="PASS",
        summary="checkpoint=pass; class=benign_continuity_empty_overlap",
        result=benign_result(),
    )
    insert_gate_run(
        conn,
        run_id="64bdbf54-82a5-49ee-9f6d-cee697f0300c",
        started_at="2026-03-14T03:00:36Z",
        finished_at="2026-03-14T03:00:37Z",
        status="FAIL",
        summary="checkpoint=fail; class=live_structural_gate_breach",
        result=structural_result(run_id="64bdbf54-82a5-49ee-9f6d-cee697f0300c"),
    )
    ctl.write_json_file(
        workspace / ctl.BODY_HANDOFF_NOTE_LATEST_REL,
        {
            "kind": "handoff_note_v1",
            "id": "hn_test_structural",
            "created_at": "2026-03-14T03:00:37Z",
            "source": "body_v1_tick_once",
            "plan": {"planId": "gate_snapshot", "runId": "64bdbf54-82a5-49ee-9f6d-cee697f0300c"},
        },
    )
    selected = ctl.authoritative_gate_snapshot_run_record(conn) or {}
    artifact = ctl.refresh_gate_snapshot_latest_artifact(workspace, conn)
    ok = (
        ctl.coerce_text(selected.get("runId")) == "64bdbf54-82a5-49ee-9f6d-cee697f0300c"
        and ctl.coerce_text(artifact.get("criticalPathCauseClass")) == "process_timeout_nonzero_exit"
        and ctl.coerce_text(artifact.get("criticalPathNextAction")) == ctl.ACTIVE_GATE_PROCESS_FAILURE_NEXT_ACTION
    )
    return TestResult(
        "latest_grounded_structural_wins",
        ok,
        f"selected={selected.get('runId')} critical={artifact.get('criticalPathCauseClass')} next={artifact.get('criticalPathNextAction')}",
    )


def ambiguous_latest_loses_to_grounded_case() -> TestResult:
    _, workspace = make_workspace("gate-critical-ambiguous-")
    conn = ctl.connect_db(workspace)
    insert_gate_run(
        conn,
        run_id="grounded-older",
        started_at="2026-03-14T02:55:00Z",
        finished_at="2026-03-14T02:55:30Z",
        status="FAIL",
        summary="checkpoint=fail; class=live_structural_gate_breach",
        result=structural_result(run_id="grounded-older"),
    )
    insert_gate_run(
        conn,
        run_id="latest-ambiguous",
        started_at="2026-03-14T03:00:00Z",
        finished_at="2026-03-14T03:00:10Z",
        status="WARN",
        summary="checkpoint=blocked; ambiguous latest gate row",
        result=ambiguous_result(),
    )
    selected = ctl.authoritative_gate_snapshot_run_record(conn) or {}
    runtime = ctl.refresh_gate_snapshot_classification(conn, ctl.ensure_runtime_defaults({}))
    classification = runtime.get("gateSnapshotClassification") if isinstance(runtime.get("gateSnapshotClassification"), dict) else {}
    ok = (
        ctl.coerce_text(selected.get("runId")) == "grounded-older"
        and ctl.coerce_text(selected.get("_gateSelectionReason")).startswith("superseded_")
        and ctl.coerce_text(classification.get("criticalPathCauseClass")) == "process_timeout_nonzero_exit"
        and "transport-poor" in ctl.coerce_text(classification.get("criticalPathCauseSummary")).lower()
    )
    return TestResult(
        "ambiguous_latest_loses_to_grounded",
        ok,
        f"selected={selected.get('runId')} reason={selected.get('_gateSelectionReason')} critical={classification.get('criticalPathCauseClass')}",
    )


def blocked_refresh_follows_critical_path_case() -> TestResult:
    _, workspace = make_workspace("gate-critical-blocked-")
    conn = ctl.connect_db(workspace)
    insert_gate_run(
        conn,
        run_id="64bdbf54-82a5-49ee-9f6d-cee697f0300c",
        started_at="2026-03-14T03:00:36Z",
        finished_at="2026-03-14T03:00:37Z",
        status="FAIL",
        summary="checkpoint=fail; class=live_structural_gate_breach",
        result=structural_result(run_id="64bdbf54-82a5-49ee-9f6d-cee697f0300c"),
    )
    ctl.write_json_file(
        workspace / ctl.BODY_HANDOFF_NOTE_LATEST_REL,
        {
            "kind": "handoff_note_v1",
            "id": "hn_test_blocked",
            "created_at": "2026-03-14T03:00:37Z",
            "source": "body_v1_tick_once",
            "plan": {"planId": "gate_snapshot", "runId": "old-run"},
        },
    )
    runtime = ctl.refresh_gate_snapshot_classification(conn, ctl.ensure_runtime_defaults({}))
    ctl.refresh_gate_snapshot_latest_artifact(workspace, conn)
    blocked = ctl.refresh_blocked_message_resolution_state(workspace, runtime, persist=False)
    latest_artifact = ctl.read_json(workspace / ctl.GATE_SNAPSHOT_LATEST_REL, {})
    handoff = ctl.read_json(workspace / ctl.BODY_HANDOFF_NOTE_LATEST_REL, {})
    handoff_diag = (handoff.get("gateDiagnostic") or {}) if isinstance(handoff.get("gateDiagnostic"), dict) else {}
    ok = (
        ctl.coerce_text(blocked.get("criticalPathCauseClass")) == "process_timeout_nonzero_exit"
        and ctl.coerce_text(blocked.get("criticalPathCauseClass")) == ctl.coerce_text(latest_artifact.get("criticalPathCauseClass"))
        and ctl.coerce_text(blocked.get("criticalPathCauseClass")) == ctl.coerce_text(handoff_diag.get("criticalPathCauseClass"))
        and "timeout/nonzero-exit" in ctl.coerce_text(blocked.get("summary")).lower()
    )
    return TestResult(
        "blocked_refresh_follows_critical_path",
        ok,
        f"blocked={blocked.get('criticalPathCauseClass')} artifact={latest_artifact.get('criticalPathCauseClass')} handoff={handoff_diag.get('criticalPathCauseClass')}",
    )


def stale_residue_subordinate_case() -> TestResult:
    _, workspace = make_workspace("gate-critical-residue-")
    conn = ctl.connect_db(workspace)
    insert_gate_run(
        conn,
        run_id="64bdbf54-82a5-49ee-9f6d-cee697f0300c",
        started_at="2026-03-14T03:00:36Z",
        finished_at="2026-03-14T03:00:37Z",
        status="FAIL",
        summary="checkpoint=fail; class=live_structural_gate_breach",
        result=structural_result(run_id="64bdbf54-82a5-49ee-9f6d-cee697f0300c", residue=True),
    )
    runtime = ctl.refresh_gate_snapshot_classification(conn, ctl.ensure_runtime_defaults({}))
    classification = runtime.get("gateSnapshotClassification") if isinstance(runtime.get("gateSnapshotClassification"), dict) else {}
    ok = (
        ctl.coerce_text(classification.get("criticalPathCauseClass")) == "process_timeout_nonzero_exit"
        and "historical only" in ctl.coerce_text(classification.get("criticalPathCauseSummary")).lower()
        and ctl.coerce_text(classification.get("criticalPathCauseClass")) != "historical_residue_only"
    )
    return TestResult(
        "stale_residue_subordinate",
        ok,
        f"critical={classification.get('criticalPathCauseClass')} summary={classification.get('criticalPathCauseSummary')}",
    )


def no_readiness_widening_while_structural_live_case() -> TestResult:
    _, workspace = make_workspace("gate-critical-focus-")
    conn = ctl.connect_db(workspace)
    insert_gate_run(
        conn,
        run_id="64bdbf54-82a5-49ee-9f6d-cee697f0300c",
        started_at="2026-03-14T03:00:36Z",
        finished_at="2026-03-14T03:00:37Z",
        status="FAIL",
        summary="checkpoint=fail; class=live_structural_gate_breach",
        result=structural_result(run_id="64bdbf54-82a5-49ee-9f6d-cee697f0300c"),
    )
    ctl.write_json_file(
        workspace / ctl.BLOCKED_MESSAGE_RESOLUTION_STATE_REL,
        {
            "available": True,
            "target": "gate_snapshot_message_readiness",
            "outcome": "resolved",
            "summary": "Old benign state.",
            "rationale": "Old benign state.",
            "stopBoundary": "",
            "pendingMessageIds": [
                "46524abf-067a-480e-85e7-8abb8f6d1259",
                "e82b99e4-8945-46ba-82b6-34bf116d4986",
            ],
        },
    )
    runtime = ctl.refresh_gate_snapshot_classification(conn, ctl.ensure_runtime_defaults({}))
    blocked_state = ctl.refresh_blocked_message_resolution_state(workspace, runtime, persist=False)
    focus = ctl.build_active_focus_state(
        wrapper_commitments(),
        {"recent": []},
        runtime.get("gateSnapshotClassification"),
        blocker_resolution_state=blocked_state,
    )
    message_readiness = (focus.get("messageReadiness") or {}) if isinstance(focus.get("messageReadiness"), dict) else {}
    ok = (
        ctl.coerce_text(blocked_state.get("outcome")) == "deferred"
        and ctl.coerce_text(message_readiness.get("state")) == "deferred"
        and "timeout/nonzero-exit" in ctl.coerce_text(message_readiness.get("reason")).lower()
        and bool(ctl.coerce_text(blocked_state.get("stopBoundary")))
    )
    return TestResult(
        "no_readiness_widening_while_structural_live",
        ok,
        f"blocked={blocked_state.get('outcome')} readiness={message_readiness.get('state')} reason={message_readiness.get('reason')}",
    )


def main() -> int:
    tests = [
        latest_grounded_structural_wins_case(),
        ambiguous_latest_loses_to_grounded_case(),
        blocked_refresh_follows_critical_path_case(),
        stale_residue_subordinate_case(),
        no_readiness_widening_while_structural_live_case(),
    ]
    passed = sum(1 for test in tests if test.ok)
    payload = {
        "status": "PASS" if passed == len(tests) else "FAIL",
        "passed": passed,
        "total": len(tests),
        "tests": [test.__dict__ for test in tests],
    }
    print(json.dumps(payload, indent=2))
    return 0 if passed == len(tests) else 1


if __name__ == "__main__":
    raise SystemExit(main())
