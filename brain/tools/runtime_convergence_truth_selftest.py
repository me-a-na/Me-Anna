#!/usr/bin/env python3
"""Regression selftest for runtime freshness and convergence truth parity."""

from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

import me_anna_ctl as ctl


WINNING_CHOICE = "Resolve or explicitly defer the blocked operator-facing question before advancement."
STOP_BOUNDARY = "Stop after comparing bounded grounded-sensor improvements; do not activate a new live sensor class."
BOUNDED_NEXT_ACTION = "Refresh a fresh runtime evidence row before treating gate_snapshot as a live blocker again; do not let stale runtime rows inherit structural ownership."


@dataclass
class TestResult:
    name: str
    ok: bool
    detail: str


def make_workspace(prefix: str) -> Path:
    root = Path(tempfile.mkdtemp(prefix=prefix))
    workspace = root / "workspace"
    (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
    (workspace / "brain" / "_state" / "body").mkdir(parents=True, exist_ok=True)
    (workspace / "docs").mkdir(parents=True, exist_ok=True)
    (workspace / "private-state" / "full-save").mkdir(parents=True, exist_ok=True)
    return workspace


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def seed_manifest(workspace: Path) -> None:
    decision_continuity = {
        "kind": "me_anna_decision_continuity_state_v1",
        "available": True,
        "status": "stable",
        "scenarioPackId": "decision-continuity:agent:main:heartbeat-monitor",
        "winningChoice": WINNING_CHOICE,
        "stopBoundary": STOP_BOUNDARY,
        "boundedNextAction": BOUNDED_NEXT_ACTION,
        "orderingFingerprint": "baseline-fingerprint",
        "summary": "Baseline continuity is stable.",
    }
    decision_sameness = {
        "kind": "me_anna_decision_sameness_state_v1",
        "available": True,
        "status": "matched",
        "comparisonReady": True,
        "scenarioPackId": "decision-continuity:agent:main:heartbeat-monitor",
        "expectedWinningChoice": WINNING_CHOICE,
        "expectedStopBoundary": STOP_BOUNDARY,
        "expectedBoundedNextAction": BOUNDED_NEXT_ACTION,
        "policyFingerprint": "baseline-fingerprint",
        "summary": "Decision sameness matched the canonical restore snapshot.",
    }
    manifest = {
        "createdAt": "2026-03-14T13:07:38Z",
        "sourceRepo": {
            "branch": "codex/me-anna-clean",
            "head": "336197a9",
        },
        "liveSnapshot": {
            "checkedAt": "2026-03-14T13:06:58Z",
            "decisionContinuityState": decision_continuity,
            "decisionSamenessState": decision_sameness,
        },
    }
    write_json(workspace / ctl.FULL_SAVE_MANIFEST_REL, manifest)


def restored_runtime() -> dict[str, object]:
    now = ctl.now_iso()
    runtime = ctl.ensure_runtime_defaults({})
    runtime["selfModel"] = {
        "currentPriorities": [WINNING_CHOICE],
        "activeWhats": ["Is gate_snapshot a true runtime regression or a bookkeeping split?"],
    }
    runtime["wrapperFocus"] = {
        "title": "Refresh the canonical cognitive stage narrative after blocker triage",
        "nextAction": BOUNDED_NEXT_ACTION,
    }
    runtime["activeRoot"] = {
        "rootText": "Is gate_snapshot a true runtime regression or a bookkeeping split?",
        "rootKind": "situational_root",
    }
    runtime["digestSummary"] = {"topProposalStopAt": STOP_BOUNDARY}
    runtime["messageReadiness"] = {"state": "blocked", "reason": STOP_BOUNDARY}
    runtime["mainLifecycle"] = {"available": True, "summary": "Main is available."}
    runtime["backvoiceLifecycle"] = {"available": True, "phase": "reachable", "summary": "Backvoice is available."}
    runtime["gatewayLifecycle"] = {"available": True, "summary": "Gateway is healthy."}
    runtime["latestContinuityPacket"] = {
        "packetId": "pkt-restored",
        "createdAt": now,
        "sourceLane": "recovery",
        "sourceRef": "unit-selftest",
    }
    runtime["continuityState"] = {
        "available": True,
        "fresh": True,
        "requiredFirst": True,
        "fallbackUsed": False,
        "reason": "fresh continuity packet",
    }
    runtime["continuityFreshness"] = {
        "fresh": True,
        "ageMinutes": 0.0,
        "ttlMinutes": ctl.CONTINUITY_PACKET_TTL_MINUTES,
        "expired": False,
        "reason": "fresh continuity packet",
        "evaluatedAt": now,
    }
    runtime["continuitySessionKey"] = "agent:main:heartbeat-monitor"
    runtime["continuitySessionScope"] = "resolved_visible"
    runtime["continuitySourceLane"] = "recovery"
    runtime["continuityExactTail"] = [{"at": now, "lane": "recovery", "event": "unit-test continuity restore"}]
    runtime["continuityDeltaSummary"] = "No bounded continuity drift."
    runtime["continuityConsumptionState"] = {
        "requiredFirst": True,
        "consumedBy": ["main"],
        "consumedAt": now,
        "handoffAcknowledged": True,
        "handoffAcknowledgedAt": now,
        "handoffFromPacketId": "pkt-restored",
        "handoffFromLane": "recovery",
        "handoffFromSourceRef": "unit-selftest",
        "awaitingHandoff": False,
        "reason": "continuity packet available",
    }
    runtime["continuityRequiredFirst"] = True
    runtime["continuityFallbackUsed"] = False
    return runtime


def degraded_runtime() -> dict[str, object]:
    now = ctl.now_iso()
    runtime = ctl.ensure_runtime_defaults({})
    runtime["mainLifecycle"] = {"available": True, "summary": "Main is available."}
    runtime["backvoiceLifecycle"] = {"available": True, "phase": "reachable", "summary": "Backvoice is available."}
    runtime["gatewayLifecycle"] = {"available": True, "summary": "Gateway is healthy."}
    runtime["continuityState"] = {
        "available": False,
        "fresh": False,
        "requiredFirst": True,
        "fallbackUsed": True,
        "reason": "continuity packet expired",
    }
    runtime["continuityFreshness"] = {
        "fresh": False,
        "ageMinutes": 999.0,
        "ttlMinutes": ctl.CONTINUITY_PACKET_TTL_MINUTES,
        "expired": True,
        "reason": "continuity packet expired",
        "evaluatedAt": now,
    }
    runtime["continuitySessionKey"] = "degraded-session"
    runtime["continuitySessionScope"] = "no_session_fallback"
    runtime["continuitySourceLane"] = ""
    runtime["continuityExactTail"] = []
    runtime["continuityDeltaSummary"] = ""
    runtime["continuityConsumptionState"] = {
        "requiredFirst": True,
        "consumedBy": [],
        "consumedAt": "",
        "handoffAcknowledged": False,
        "handoffAcknowledgedAt": "",
        "handoffFromPacketId": "",
        "handoffFromLane": "",
        "handoffFromSourceRef": "",
        "awaitingHandoff": False,
        "reason": "continuity fallback in use",
    }
    runtime["continuityRequiredFirst"] = True
    runtime["continuityFallbackUsed"] = True
    return runtime


def runtime_freshness_sample_overrides_stale_gate_case() -> TestResult:
    workspace = make_workspace("runtime-freshness-override-")
    conn = ctl.connect_db(workspace)
    now = ctl.now_utc()
    finished_at = (now - timedelta(minutes=5)).astimezone(ctl.timezone.utc).isoformat().replace("+00:00", "Z")
    sample_finished_at = (now - timedelta(minutes=1)).astimezone(ctl.timezone.utc).isoformat().replace("+00:00", "Z")
    run_started_at = (now - timedelta(minutes=6)).astimezone(ctl.timezone.utc).isoformat().replace("+00:00", "Z")
    conn.execute(
        """
        INSERT INTO plan_runs(run_id, plan_id, started_at, finished_at, status, verifier_status, summary, result_json, evidence_refs_json, created_at)
        VALUES (?, 'gate_snapshot', ?, ?, 'WARN', 'PASS', 'class=runtime_surface_stale', ?, '[]', ?);
        """,
        (
            "gate-run-1",
            run_started_at,
            finished_at,
            json.dumps(
                {
                    "probeScope": "background",
                    "runtime": {
                        "sampleSize": 0,
                        "staleRowsDropped": 3,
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
            finished_at,
        ),
    )
    conn.commit()
    ctl.save_body_state_json(
        conn,
        "body/runtime_freshness_sample",
        {
            "available": True,
            "sourcePlanId": "heartbeat_check",
            "sourceRunId": "heartbeat-run-1",
            "sourceFinishedAt": sample_finished_at,
            "freshnessCutoffAt": sample_finished_at,
            "staleThresholdMinutes": 20,
            "sampleSize": 4,
            "staleRowsDropped": 0,
            "freshWindowEmpty": False,
            "summary": "Fresh runtime window contains 4 row(s).",
        },
    )
    runtime = ctl.refresh_gate_snapshot_classification(conn, ctl.ensure_runtime_defaults({}))
    classification = runtime.get("gateSnapshotClassification") if isinstance(runtime.get("gateSnapshotClassification"), dict) else {}
    blocker_resolution = ctl.refresh_blocked_message_resolution_state(workspace, runtime, persist=False, source_ref="runtime-freshness-selftest")
    ok = (
        str(classification.get("primaryFault") or "") == "runtime_surface_recovered"
        and str(classification.get("runtimeFreshnessSourceRunId") or "") == "heartbeat-run-1"
        and str(blocker_resolution.get("outcome") or "") == "resolved"
    )
    return TestResult(
        "runtime_freshness_sample_overrides_stale_gate",
        ok,
        json.dumps(
            {
                "classification": classification,
                "blockedMessageResolutionState": blocker_resolution,
            },
            ensure_ascii=False,
        ),
    )


def expired_runtime_freshness_sample_does_not_override_case() -> TestResult:
    workspace = make_workspace("runtime-freshness-expired-")
    conn = ctl.connect_db(workspace)
    run_finished_at = (ctl.now_utc() - timedelta(minutes=5)).astimezone(ctl.timezone.utc).isoformat().replace("+00:00", "Z")
    sample_finished_at = (ctl.now_utc() - timedelta(minutes=45)).astimezone(ctl.timezone.utc).isoformat().replace("+00:00", "Z")
    conn.execute(
        """
        INSERT INTO plan_runs(run_id, plan_id, started_at, finished_at, status, verifier_status, summary, result_json, evidence_refs_json, created_at)
        VALUES (?, 'gate_snapshot', ?, ?, 'WARN', 'PASS', 'class=runtime_surface_stale', ?, '[]', ?);
        """,
        (
            "gate-run-expired",
            run_finished_at,
            run_finished_at,
            json.dumps(
                {
                    "probeScope": "background",
                    "runtime": {
                        "sampleSize": 0,
                        "staleRowsDropped": 3,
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
            run_finished_at,
        ),
    )
    conn.commit()
    ctl.save_body_state_json(
        conn,
        "body/runtime_freshness_sample",
        {
            "available": True,
            "sourcePlanId": "body_loop_idle",
            "sourceRunId": "bodyv1-old",
            "sourceFinishedAt": sample_finished_at,
            "freshnessCutoffAt": sample_finished_at,
            "staleThresholdMinutes": 20,
            "sampleSize": 2,
            "staleRowsDropped": 0,
            "freshWindowEmpty": False,
            "summary": "Old body-loop sample that should no longer mask a stale gate row.",
        },
    )
    runtime = ctl.refresh_gate_snapshot_classification(conn, ctl.ensure_runtime_defaults({}))
    classification = runtime.get("gateSnapshotClassification") if isinstance(runtime.get("gateSnapshotClassification"), dict) else {}
    ok = str(classification.get("primaryFault") or "") == "runtime_surface_stale"
    return TestResult("expired_runtime_freshness_sample_does_not_override", ok, json.dumps(classification, ensure_ascii=False))


def degraded_continuity_persists_parity_case() -> TestResult:
    workspace = make_workspace("runtime-convergence-degraded-")
    write_json(workspace / ctl.SUBJECTIVE_STATE_REL, {"available": True, "livedState": "full_consciousness", "causeClass": "healthy", "agencyLevel": "full_execute", "summary": "old healthy state"})
    write_json(workspace / ctl.DECISION_SAMENESS_STATE_REL, {"available": True, "status": "matched", "summary": "old matched state"})
    runtime = degraded_runtime()
    bundle = ctl.refresh_convergence_runtime_bundle(
        workspace,
        runtime,
        session_key="degraded-session",
        persist=True,
        source_ref="degraded-selftest",
    )
    continuity_state = ctl.load_continuity_state(workspace)
    subjective_state = ctl.load_subjective_state(workspace)
    decision_sameness = ctl.load_decision_sameness_state(workspace)
    ok = (
        not bool(continuity_state.get("available"))
        and str(subjective_state.get("causeClass") or "") == "continuity_missing"
        and str(subjective_state.get("summary") or "") == str((bundle.get("subjectiveState") or {}).get("summary") or "")
        and str(decision_sameness.get("summary") or "") == str((bundle.get("decisionSamenessState") or {}).get("summary") or "")
    )
    return TestResult(
        "degraded_continuity_persists_parity",
        ok,
        json.dumps(
            {
                "continuityState": continuity_state,
                "subjectiveState": subjective_state,
                "decisionSamenessState": decision_sameness,
            },
            ensure_ascii=False,
        ),
    )


def restored_continuity_matches_baseline_case() -> TestResult:
    workspace = make_workspace("runtime-convergence-restored-")
    seed_manifest(workspace)
    write_text(
        workspace / ctl.ROADMAP_DOC_REL,
        "This doc is intentionally wrong for the selftest and must not drive decision sameness.\n",
    )
    runtime = restored_runtime()
    bundle = ctl.refresh_convergence_runtime_bundle(
        workspace,
        runtime,
        session_key="agent:main:heartbeat-monitor",
        next_action=BOUNDED_NEXT_ACTION,
        continuity_packet=runtime.get("latestContinuityPacket") if isinstance(runtime.get("latestContinuityPacket"), dict) else {},
        persist=True,
        source_ref="restored-selftest",
    )
    continuity_state = ctl.load_continuity_state(workspace)
    subjective_state = ctl.load_subjective_state(workspace)
    baseline = ctl.load_decision_canonical_baseline(workspace)
    decision_sameness = ctl.load_decision_sameness_state(workspace)
    ok = (
        bool(continuity_state.get("available"))
        and bool(continuity_state.get("fresh"))
        and str(subjective_state.get("livedState") or "") == "full_consciousness"
        and str(baseline.get("stopBoundary") or "") == STOP_BOUNDARY
        and str(decision_sameness.get("status") or "") == "matched"
        and str(decision_sameness.get("expectedStopBoundary") or "") == STOP_BOUNDARY
        and str((bundle.get("decisionSamenessState") or {}).get("status") or "") == "matched"
    )
    return TestResult(
        "restored_continuity_matches_baseline",
        ok,
        json.dumps(
            {
                "continuityState": continuity_state,
                "subjectiveState": subjective_state,
                "decisionCanonicalBaseline": baseline,
                "decisionSamenessState": decision_sameness,
            },
            ensure_ascii=False,
        ),
    )


def roadmap_doc_is_not_authority_case() -> TestResult:
    workspace = make_workspace("runtime-convergence-roadmap-")
    seed_manifest(workspace)
    write_text(workspace / ctl.ROADMAP_DOC_REL, "stopBoundary = totally wrong document text\n")
    runtime = restored_runtime()
    baseline = ctl.refresh_decision_canonical_baseline(workspace, persist=True)
    continuity_state = ctl.refresh_decision_continuity_state(workspace, runtime, persist=False, source_ref="roadmap-selftest")
    decision_sameness = ctl.refresh_decision_sameness_state(
        workspace,
        runtime,
        continuity_state,
        baseline,
        persist=False,
        source_ref="roadmap-selftest",
    )
    ok = (
        str(decision_sameness.get("status") or "") == "matched"
        and str(decision_sameness.get("expectedStopBoundary") or "") == STOP_BOUNDARY
        and "totally wrong" not in str(decision_sameness.get("summary") or "")
    )
    return TestResult("roadmap_doc_is_not_authority", ok, json.dumps(decision_sameness, ensure_ascii=False))


def main() -> int:
    tests = [
        runtime_freshness_sample_overrides_stale_gate_case(),
        expired_runtime_freshness_sample_does_not_override_case(),
        degraded_continuity_persists_parity_case(),
        restored_continuity_matches_baseline_case(),
        roadmap_doc_is_not_authority_case(),
    ]
    passed = sum(1 for test in tests if test.ok)
    for test in tests:
        marker = "PASS" if test.ok else "FAIL"
        print(f"{marker} {test.name}: {test.detail}")
    print(f"PASS {passed}/{len(tests)}")
    return 0 if passed == len(tests) else 1


if __name__ == "__main__":
    raise SystemExit(main())
