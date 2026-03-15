#!/usr/bin/env python3
"""Deterministic selftest for gate fallback-cause selection and projection."""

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


def structural_result(*, run_id: str = "", probe_scope: str = "bodyDefault") -> dict[str, Any]:
    return {
        "probeScope": probe_scope,
        "latencyP95Ms": 45349.0,
        "runtime": {
            "sampleSize": 120,
            "fallbackRate": 0.0,
            "mismatchRate": 0.0083,
            "gateBreachRows": 1,
            "continuityGateBreachCount": 0,
            "structuralGateBreachCount": 1,
            "continuityFallbackRows": 119,
            "structuralFallbackRows": 0,
            "continuityZeroComparableRows": 119,
            "structuralZeroComparableRows": 0,
            "continuityFallbackReasonCounts": {"low_overlap": 119},
            "structuralFallbackReasonCounts": {},
        },
        "classification": {
            "status": "classified",
            "primaryFault": "live_structural_gate_breach",
            "faultDomain": "structural",
            "residueSignals": [],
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
        },
    }


def benign_result(*, residue: bool = False) -> dict[str, Any]:
    residue_signals = ["historical_residue_only"] if residue else []
    return {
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
        "latencyP95Ms": 38047.0,
        "runtime": {
            "sampleSize": 120,
            "gateBreachRows": 20,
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


def structural_cause_case() -> TestResult:
    _, workspace = make_workspace("gate-fallback-structural-")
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
    runtime = ctl.refresh_gate_snapshot_classification(conn, ctl.ensure_runtime_defaults({}))
    classification = runtime.get("gateSnapshotClassification") if isinstance(runtime.get("gateSnapshotClassification"), dict) else {}
    ok = (
        ctl.coerce_text(classification.get("primaryFault")) == "live_structural_gate_breach"
        and ctl.coerce_text(classification.get("fallbackCauseClass")) == "structural_critical_path_mismatch"
        and ctl.coerce_text(classification.get("fallbackCauseEvidenceState")) == "grounded_current_evidence"
    )
    return TestResult(
        "grounded_structural_cause",
        ok,
        f"class={classification.get('fallbackCauseClass')} state={classification.get('fallbackCauseEvidenceState')}",
    )


def ambiguous_latest_superseded_case() -> TestResult:
    _, workspace = make_workspace("gate-fallback-ambiguous-")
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
        and ctl.coerce_text(classification.get("fallbackCauseClass")) == "structural_critical_path_mismatch"
        and "transport-poor" in ctl.coerce_text(classification.get("fallbackCauseSummary")).lower()
    )
    return TestResult(
        "ambiguous_latest_superseded",
        ok,
        f"selected={selected.get('runId')} reason={selected.get('_gateSelectionReason')} summary={classification.get('fallbackCauseSummary')}",
    )


def blocked_refresh_follows_fallback_case() -> TestResult:
    _, workspace = make_workspace("gate-fallback-blocked-")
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
            "id": "hn_test",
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
        ctl.coerce_text(blocked.get("fallbackCauseClass")) == "structural_critical_path_mismatch"
        and ctl.coerce_text(blocked.get("criticalPathCauseClass")) == "process_timeout_nonzero_exit"
        and ctl.coerce_text(latest_artifact.get("fallbackCauseClass")) == "structural_critical_path_mismatch"
        and ctl.coerce_text(handoff_diag.get("fallbackCauseClass")) == "structural_critical_path_mismatch"
        and ctl.coerce_text(handoff_diag.get("criticalPathCauseClass")) == "process_timeout_nonzero_exit"
    )
    return TestResult(
        "blocked_refresh_follows_fallback",
        ok,
        f"blocked={blocked.get('fallbackCauseClass')} artifact={latest_artifact.get('fallbackCauseClass')} handoff={((handoff.get('gateDiagnostic') or {}) if isinstance(handoff.get('gateDiagnostic'), dict) else {}).get('fallbackCauseClass')}",
    )


def stale_residue_historical_only_case() -> TestResult:
    _, workspace = make_workspace("gate-fallback-residue-")
    conn = ctl.connect_db(workspace)
    insert_gate_run(
        conn,
        run_id="benign-residue",
        started_at="2026-03-14T02:40:00Z",
        finished_at="2026-03-14T02:40:30Z",
        status="PASS",
        summary="checkpoint=pass; class=benign_continuity_empty_overlap",
        result=benign_result(residue=True),
    )
    runtime = ctl.refresh_gate_snapshot_classification(conn, ctl.ensure_runtime_defaults({}))
    classification = runtime.get("gateSnapshotClassification") if isinstance(runtime.get("gateSnapshotClassification"), dict) else {}
    ok = (
        ctl.coerce_text(classification.get("primaryFault")) == "benign_continuity_empty_overlap"
        and ctl.coerce_text(classification.get("fallbackCauseClass")) == "historical_residue_only"
        and ctl.coerce_text(classification.get("fallbackCauseEvidenceState")) == "historical_residue_only"
    )
    return TestResult(
        "stale_residue_historical_only",
        ok,
        f"class={classification.get('fallbackCauseClass')} state={classification.get('fallbackCauseEvidenceState')}",
    )


def no_widening_while_structural_live_case() -> TestResult:
    _, workspace = make_workspace("gate-fallback-focus-")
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
        ctl.coerce_text(message_readiness.get("state")) == "deferred"
        and "timeout/nonzero-exit" in ctl.coerce_text(message_readiness.get("reason")).lower()
    )
    return TestResult(
        "no_widening_while_structural_live",
        ok,
        f"state={message_readiness.get('state')} reason={message_readiness.get('reason')}",
    )


def main() -> int:
    tests = [
        structural_cause_case(),
        ambiguous_latest_superseded_case(),
        blocked_refresh_follows_fallback_case(),
        stale_residue_historical_only_case(),
        no_widening_while_structural_live_case(),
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
