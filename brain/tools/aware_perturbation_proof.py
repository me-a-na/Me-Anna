#!/usr/bin/env python3
"""Stage 1 awareness perturbation proof on temp workspaces."""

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


VALIDATION_SOURCE_ID = "aware-proof-validation-feed"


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
        Path("docs"),
        Path("private-state") / "full-save",
    ]:
        (workspace / rel).mkdir(parents=True, exist_ok=True)
    for rel in [
        Path("brain") / "tools" / "me_anna_ctl.py",
        Path("brain") / "tools" / "export_private_state.ps1",
    ]:
        shutil.copy2(source_workspace / rel, workspace / rel)
    return workspace


def seed_healthy_workspace(workspace: Path) -> None:
    conn = ctl.connect_db(workspace)
    runtime = ctl.ensure_runtime_defaults({})
    runtime["selfModel"] = {
        "currentPriorities": ["prove awareness parity under bounded perturbation"],
        "activeWhats": ["Do awareness surfaces shift correctly under bounded perturbation?"],
    }
    runtime["activeRoot"] = {
        "rootText": "Stage 1 aware perturbation proof",
        "rootKind": "situational_root",
    }
    runtime["wrapperFocus"] = {
        "title": "Stage 1 aware perturbation proof",
        "nextAction": "verify awareness parity across status, recover, and restore",
    }
    runtime["messageReadiness"] = {"state": "resolved", "reason": "proof baseline is bounded and ready"}
    ctl.save_runtime_state(conn, runtime)
    ctl.upsert_turn_plan(
        conn,
        {
            "turnId": "turn-aware-proof-baseline",
            "sessionKey": ctl.HEARTBEAT_SESSION_KEY,
            "agentId": "main",
            "turnMode": ctl.TURN_MODE_DEFAULT,
            "authorityClass": ctl.AUTHORITY_DEFAULT,
            "verificationState": "verified",
            "promptHash": ctl.text_hash("aware proof baseline"),
            "promptPreview": "aware proof baseline",
            "planSummary": "aware proof baseline",
            "nextAction": "verify awareness parity across status, recover, and restore",
            "createdAt": ctl.now_iso(),
            "updatedAt": ctl.now_iso(),
        },
    )
    now = ctl.now_utc()
    started_at = (now - timedelta(minutes=3)).astimezone(ctl.timezone.utc).isoformat().replace("+00:00", "Z")
    finished_at = (now - timedelta(minutes=2)).astimezone(ctl.timezone.utc).isoformat().replace("+00:00", "Z")
    conn.execute(
        """
        INSERT INTO plan_runs(run_id, plan_id, started_at, finished_at, status, verifier_status, summary, result_json, evidence_refs_json, created_at)
        VALUES (?, 'gate_snapshot', ?, ?, 'WARN', 'PASS', 'class=runtime_surface_stale', ?, '[]', ?);
        """,
        (
            "gate-run-aware-proof-baseline",
            started_at,
            finished_at,
            json.dumps(
                {
                    "probeScope": "background",
                    "runtime": {
                        "sampleSize": 0,
                        "staleRowsDropped": 2,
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
    sample_at = (now - timedelta(minutes=1)).astimezone(ctl.timezone.utc).isoformat().replace("+00:00", "Z")
    ctl.save_body_state_json(
        conn,
        "body/runtime_freshness_sample",
        {
            "available": True,
            "sourcePlanId": "heartbeat_check",
            "sourceRunId": "heartbeat-aware-proof-baseline",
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
        source_ref="aware-perturbation-proof",
        event_text="aware proof continuity emit",
        provenance_summary="aware proof continuity emit",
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


def export_live_snapshot_dryrun(workspace: Path) -> dict[str, Any]:
    export_script = workspace / "brain" / "tools" / "export_private_state.ps1"
    proc = subprocess.run(
        [
            "powershell",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(export_script),
            "-Workspace",
            str(workspace),
            "-UserHome",
            str(Path.home()),
            "-OutputRoot",
            str(workspace / "private-state" / "full-save"),
            "-DryRun",
        ],
        text=True,
        capture_output=True,
        encoding="utf-8",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"export_private_state.ps1 failed\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    parsed = json.loads(proc.stdout)
    if not isinstance(parsed, dict):
        raise RuntimeError("export_private_state.ps1 returned non-object JSON")
    return parsed


def capture_awareness_views(workspace: Path) -> dict[str, Any]:
    recover = run_controller_command(workspace, "recover")
    status = run_controller_command(workspace, "status")
    export_result = export_live_snapshot_dryrun(workspace)
    manifest = {
        "createdAt": export_result.get("liveSnapshot", {}).get("checkedAt") or ctl.now_iso(),
        "sourceRepo": export_result.get("manifestPreview", {}).get("sourceRepo")
        if isinstance(export_result.get("manifestPreview"), dict)
        else export_result.get("sourceRepo"),
        "liveSnapshot": export_result.get("liveSnapshot") if isinstance(export_result.get("liveSnapshot"), dict) else {},
    }
    ctl.write_json_file(workspace / ctl.FULL_SAVE_MANIFEST_REL, manifest)
    restore_snapshot = ctl.architect_restore_snapshot(workspace)
    status_bundle = ctl.awareness_proof_bundle_from_view(status)
    recover_bundle = ctl.awareness_proof_bundle_from_view(recover)
    export_bundle = ctl.awareness_proof_bundle_from_view(manifest["liveSnapshot"])
    restore_bundle = (
        restore_snapshot.get("awarenessProofBundle")
        if isinstance(restore_snapshot.get("awarenessProofBundle"), dict)
        else ctl.awareness_proof_bundle_from_view(restore_snapshot)
    )
    return {
        "status": status,
        "recover": recover,
        "exportResult": export_result,
        "restoreSnapshot": restore_snapshot,
        "statusBundle": status_bundle,
        "recoverBundle": recover_bundle,
        "exportBundle": export_bundle,
        "restoreBundle": restore_bundle,
    }


def bundles_match(*bundles: dict[str, Any]) -> bool:
    serialized = [ctl.stable_json_text(bundle) for bundle in bundles]
    return len(set(serialized)) == 1


def parity_detail(captured: dict[str, Any]) -> dict[str, Any]:
    return {
        "parityOk": bundles_match(
            captured["statusBundle"],
            captured["recoverBundle"],
            captured["exportBundle"],
            captured["restoreBundle"],
        ),
        "statusBundle": captured["statusBundle"],
        "recoverBundle": captured["recoverBundle"],
        "exportBundle": captured["exportBundle"],
        "restoreBundle": captured["restoreBundle"],
    }


def healthy_baseline_case(source_workspace: Path) -> CaseResult:
    workspace = make_workspace("aware-proof-baseline-", source_workspace)
    seed_healthy_workspace(workspace)
    captured = capture_awareness_views(workspace)
    detail = parity_detail(captured)
    bundle = captured["statusBundle"]
    ok = (
        detail["parityOk"]
        and bundle["gateSnapshotClassification"].get("primaryFault") == "runtime_surface_recovered"
        and bool(bundle["approvedLocalHostState"].get("available"))
        and bundle["awarenessSummary"].get("localRuntimeShadow", {}).get("runtimeEntityCount", 0) >= 3
    )
    detail["workspace"] = str(workspace)
    return CaseResult("healthy_baseline_parity", ok, detail)


def body_runtime_local_host_case(source_workspace: Path) -> CaseResult:
    workspace = make_workspace("aware-proof-runtime-", source_workspace)
    seed_healthy_workspace(workspace)
    baseline = capture_awareness_views(workspace)
    conn = ctl.connect_db(workspace)
    old_at = (ctl.now_utc() - timedelta(minutes=60)).astimezone(ctl.timezone.utc).isoformat().replace("+00:00", "Z")
    ctl.save_body_state_json(
        conn,
        "body/runtime_freshness_sample",
        {
            "available": True,
            "sourcePlanId": "heartbeat_check",
            "sourceRunId": "heartbeat-aware-proof-stale",
            "sourceFinishedAt": old_at,
            "freshnessCutoffAt": old_at,
            "staleThresholdMinutes": 20,
            "sampleSize": 0,
            "staleRowsDropped": 4,
            "freshWindowEmpty": True,
            "latestObservedAt": old_at,
            "latestFreshObservationAt": "",
            "summary": "Empty fresh runtime window.",
        },
    )
    ctl.save_body_state_json(
        conn,
        "body/budgets",
        {
            "executionHourStart": ctl.now_utc().replace(minute=0, second=0, microsecond=0).isoformat().replace("+00:00", "Z"),
            "executionPools": {
                "background": {"used": 4, "limit": 4, "lastConsumedAt": ctl.now_iso()},
                "advisoryReadonly": {"used": 1, "limit": 1, "lastConsumedAt": ctl.now_iso()},
                "urgentGuardian": {"used": 1, "limit": 1, "lastConsumedAt": ctl.now_iso()},
            },
        },
    )
    degraded = capture_awareness_views(workspace)
    detail = parity_detail(degraded)
    bundle = degraded["statusBundle"]
    baseline_shadow = baseline["statusBundle"]["awarenessSummary"].get("localRuntimeShadow", {})
    degraded_shadow = bundle["awarenessSummary"].get("localRuntimeShadow", {})
    ok = (
        detail["parityOk"]
        and bundle["gateSnapshotClassification"].get("primaryFault") == "runtime_surface_stale"
        and "background_pool_exhausted" in (degraded_shadow.get("activePressureHints") or [])
        and ctl.stable_json_text(baseline_shadow) != ctl.stable_json_text(degraded_shadow)
    )
    detail["workspace"] = str(workspace)
    detail["baselineLocalRuntimeShadow"] = baseline_shadow
    detail["degradedLocalRuntimeShadow"] = degraded_shadow
    return CaseResult("body_runtime_local_host_shift", ok, detail)


def operator_case(source_workspace: Path) -> CaseResult:
    workspace = make_workspace("aware-proof-operator-", source_workspace)
    seed_healthy_workspace(workspace)
    baseline = capture_awareness_views(workspace)
    run_controller_command(
        workspace,
        "record-reciprocity-observation",
        {
            "eventType": "quality_observation",
            "initiativeClass": "manual_review",
            "reasonClass": "manual_observation",
            "summary": "Operator reply quality fell sharply and created active disagreement pressure.",
            "state": "observed",
            "answerQualityClass": "weak",
            "repairQualityClass": "weak",
            "disagreementClass": "active",
            "proposalPressure": "high",
            "replySource": "operator",
            "replyOverlapScore": 0.1,
            "transcriptOverlapScore": 0.1,
            "shouldPause": True,
        },
    )
    negative = capture_awareness_views(workspace)
    run_controller_command(
        workspace,
        "record-reciprocity-observation",
        {
            "eventType": "quality_observation",
            "initiativeClass": "manual_review",
            "reasonClass": "manual_observation",
            "summary": "Operator repair quality is now strong and the disagreement is resolved.",
            "state": "observed",
            "answerQualityClass": "strong",
            "repairQualityClass": "strong",
            "disagreementClass": "resolved",
            "proposalPressure": "low",
            "semanticResolutionClass": "resolve",
            "replySource": "operator",
            "replyOverlapScore": 0.9,
            "transcriptOverlapScore": 0.9,
            "shouldPause": False,
        },
    )
    repaired = capture_awareness_views(workspace)
    baseline_summary = baseline["statusBundle"]["operatorRelationshipState"].get("summary")
    negative_summary = negative["statusBundle"]["operatorRelationshipState"].get("summary")
    repaired_summary = repaired["statusBundle"]["operatorRelationshipState"].get("summary")
    detail = {
        "workspace": str(workspace),
        "negativeParity": parity_detail(negative),
        "repairedParity": parity_detail(repaired),
        "baselineSummary": baseline_summary,
        "negativeSummary": negative_summary,
        "repairedSummary": repaired_summary,
    }
    ok = (
        detail["negativeParity"]["parityOk"]
        and detail["repairedParity"]["parityOk"]
        and baseline["statusBundle"]["operatorRelationshipState"].get("posture") == "stable"
        and negative["statusBundle"]["operatorRelationshipState"].get("posture") == "strained"
        and "fragile" in str(negative_summary)
        and "strong" in str(repaired_summary)
        and str(negative_summary) != str(repaired_summary)
    )
    return CaseResult("operator_relationship_shift", ok, detail)


def world_case(source_workspace: Path) -> CaseResult:
    workspace = make_workspace("aware-proof-world-", source_workspace)
    seed_healthy_workspace(workspace)
    run_controller_command(
        workspace,
        "approve-external-source",
        {
            "sourceId": VALIDATION_SOURCE_ID,
            "name": "Aware Proof Validation Feed",
            "purpose": "validation-only world grounding",
            "approvalScope": "validation_only",
            "allowedEvidenceClass": "grounded_external",
            "freshnessTtlMinutes": 120,
        },
    )
    run_controller_command(
        workspace,
        "record-world-observation",
        {
            "sourceId": VALIDATION_SOURCE_ID,
            "sourceClass": "external",
            "summary": "Validation-only external world grounding is active.",
            "observationClass": "status",
            "confidence": 0.9,
            "evidenceStatus": "grounded_external",
        },
    )
    accepted = capture_awareness_views(workspace)
    run_controller_command(
        workspace,
        "record-world-observation",
        {
            "sourceId": "unapproved-external-feed",
            "sourceClass": "external",
            "summary": "This external observation is unapproved and should stay rejected.",
            "observationClass": "status",
            "confidence": 0.9,
            "evidenceStatus": "grounded_external",
        },
    )
    rejected = capture_awareness_views(workspace)
    run_controller_command(
        workspace,
        "revoke-external-source",
        {
            "sourceId": VALIDATION_SOURCE_ID,
            "summary": "Validation-only feed revoked after bounded proof.",
        },
    )
    revoked = capture_awareness_views(workspace)
    accepted_world = accepted["statusBundle"]["worldState"]
    rejected_world = rejected["statusBundle"]["worldState"]
    revoked_world = revoked["statusBundle"]["worldState"]
    detail = {
        "workspace": str(workspace),
        "acceptedParity": parity_detail(accepted),
        "rejectedParity": parity_detail(rejected),
        "revokedParity": parity_detail(revoked),
    }
    ok = (
        detail["acceptedParity"]["parityOk"]
        and detail["rejectedParity"]["parityOk"]
        and detail["revokedParity"]["parityOk"]
        and any(item.get("sourceId") == VALIDATION_SOURCE_ID for item in accepted_world.get("activeItems", []))
        and any(item.get("rejectionReason") == "source_not_approved" for item in rejected_world.get("rejectedItems", []))
        and revoked["statusBundle"]["approvedExternalSources"].get("revokedCount") == 1
        and not any(item.get("sourceId") == VALIDATION_SOURCE_ID for item in revoked_world.get("activeItems", []))
    )
    return CaseResult("world_grounding_and_rejection", ok, detail)


def external_consequence_case(source_workspace: Path) -> CaseResult:
    active_workspace = make_workspace("aware-proof-consequence-active-", source_workspace)
    seed_healthy_workspace(active_workspace)
    run_controller_command(
        active_workspace,
        "record-consequence-observation",
        {
            "summary": "Pending operator-facing boundary pressure is active.",
            "effectClass": "operator_boundary",
            "riskLevel": "high",
            "sourceClass": "local",
        },
    )
    active = capture_awareness_views(active_workspace)
    stale_workspace = make_workspace("aware-proof-consequence-stale-", source_workspace)
    seed_healthy_workspace(stale_workspace)
    run_controller_command(
        stale_workspace,
        "record-consequence-observation",
        {
            "summary": "The operator-facing pressure is resolved and now only historical.",
            "effectClass": "operator_boundary",
            "riskLevel": "low",
            "sourceClass": "local",
            "expiresAt": "2026-03-14T16:00:00Z",
        },
    )
    stale = capture_awareness_views(stale_workspace)
    active_state = active["statusBundle"]["externalConsequenceState"]
    stale_state = stale["statusBundle"]["externalConsequenceState"]
    detail = {
        "activeWorkspace": str(active_workspace),
        "staleWorkspace": str(stale_workspace),
        "activeParity": parity_detail(active),
        "staleParity": parity_detail(stale),
    }
    ok = (
        detail["activeParity"]["parityOk"]
        and detail["staleParity"]["parityOk"]
        and len(active_state.get("activeItems", [])) > 0
        and len(stale_state.get("activeItems", [])) == 0
        and len(stale_state.get("staleItems", [])) > 0
    )
    return CaseResult("external_consequence_active_then_stale", ok, detail)


def write_report(report_workspace: Path, report: dict[str, Any]) -> Path:
    stamp = ctl.now_utc().strftime("%Y%m%d-%H%M%S")
    target = report_workspace / "brain" / "_state" / "reports" / f"aware-perturbation-proof-{stamp}.json"
    ctl.write_json_file(target, report)
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Stage 1 aware perturbation proof matrix.")
    parser.add_argument("--workspace", default=str(repo_workspace()))
    args = parser.parse_args()
    source_workspace = Path(args.workspace).resolve()
    cases = [
        healthy_baseline_case(source_workspace),
        body_runtime_local_host_case(source_workspace),
        operator_case(source_workspace),
        world_case(source_workspace),
        external_consequence_case(source_workspace),
    ]
    passed = sum(1 for case in cases if case.ok)
    overall_ok = passed == len(cases)
    report = {
        "kind": "me_anna_aware_perturbation_proof_v1",
        "generatedAt": ctl.now_iso(),
        "workspace": str(source_workspace),
        "stage": "aware",
        "overallStatus": "PASS" if overall_ok else "FAIL",
        "allowedClaim": "engineering-aware" if overall_ok else "controller-grounded synthetic organism / bounded artificial self",
        "caseCount": len(cases),
        "passedCount": passed,
        "cases": [
            {
                "name": case.name,
                "ok": case.ok,
                "detail": case.detail,
            }
            for case in cases
        ],
    }
    report_path = write_report(source_workspace, report)
    print(json.dumps({**report, "reportPath": str(report_path)}, ensure_ascii=True, indent=2))
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
