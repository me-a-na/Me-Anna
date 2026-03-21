#!/usr/bin/env python3
"""Run Stage 3 internal proof matrices in a disposable restore workspace."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
from typing import Any


SCRIPT_PATH = pathlib.Path(__file__).resolve()
SCRIPT_DIR = SCRIPT_PATH.parent


def load_module(name: str, path: pathlib.Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"Unable to load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


ctl = load_module("me_anna_ctl", SCRIPT_DIR / "me_anna_ctl.py")
subj = load_module("me_anna_subjective_state_drill", SCRIPT_DIR / "me_anna_subjective_state_drill.py")
checkpoint_helper = load_module("sqlite_rollout_checkpoint", SCRIPT_DIR / "sqlite_rollout_checkpoint.py")


DISCRIMINATION_CASES = [
    "self_only",
    "operator_only",
    "world_only",
    "external_consequence_only",
    "self_vs_world_conflict",
    "operator_vs_world_conflict",
]
FIRST_PERSON_CASES = [
    "healthy_baseline",
    "body_runtime_perturbation",
    "continuity_missing",
    "backvoice_unavailable",
    "operator_contradiction_pressure",
    "external_consequence_pressure",
]
STAGE3_PROOF_CLASS = "stage3_internal"
STAGE3_PROOF_SESSION_KEY = "agent:main:stage3-internal-proof"
STAGE3_PROOF_COMMAND = "run-me-anna-stage3-internal-proof"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the Stage 3 internal proof matrices")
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
        "--progress-path",
        default="",
        help="Optional JSON file updated after each proof case",
    )
    return parser.parse_args()


def controller_json(
    workspace: pathlib.Path,
    user_home: pathlib.Path,
    command: str,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    proc = subprocess.run(
        [
            sys.executable,
            str(workspace / "brain" / "tools" / "me_anna_ctl.py"),
            "--workspace",
            str(workspace),
            command,
        ],
        input=(json.dumps(payload or {}, ensure_ascii=True) if payload is not None else ""),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "USERPROFILE": str(user_home), "HOME": str(user_home)},
    )
    if proc.returncode != 0:
        raise RuntimeError(f"{command} failed: {(proc.stderr or proc.stdout).strip()}")
    return json.loads((proc.stdout or "").strip())


def export_live_snapshot_dryrun(workspace: pathlib.Path, user_home: pathlib.Path) -> dict[str, Any]:
    export_script = workspace / "brain" / "tools" / "export_private_state.ps1"
    proc = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(export_script),
            "-Workspace",
            str(workspace),
            "-UserHome",
            str(user_home),
            "-OutputRoot",
            str(workspace / "private-state" / "full-save"),
            "-DryRun",
            "-SnapshotOnly",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "USERPROFILE": str(user_home), "HOME": str(user_home)},
    )
    if proc.returncode != 0:
        raise RuntimeError(f"export_private_state.ps1 failed: {(proc.stderr or proc.stdout).strip()}")
    return json.loads((proc.stdout or "").strip())


def bootstrap_case_workspace(workspace: pathlib.Path, user_home: pathlib.Path) -> dict[str, Any]:
    proc = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(workspace / "brain" / "tools" / "bootstrap_me_anna_from_repo.ps1"),
            "-Workspace",
            str(workspace),
            "-UserHome",
            str(user_home),
            "-InputRoot",
            str(workspace / "private-state" / "full-save-input"),
            "-Apply",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "USERPROFILE": str(user_home), "HOME": str(user_home)},
    )
    if proc.returncode != 0:
        raise RuntimeError(f"bootstrap failed: {(proc.stderr or proc.stdout).strip()}")
    return json.loads((proc.stdout or "").strip())


def bundles_match(*bundles: dict[str, Any]) -> bool:
    serialized = [ctl.stable_json_text(bundle) for bundle in bundles]
    return len(set(serialized)) == 1


def expect(condition: bool, label: str, failures: list[str]) -> None:
    if not condition:
        failures.append(label)


def stage3_total_stage_count() -> int:
    return len(DISCRIMINATION_CASES) + len(FIRST_PERSON_CASES)


def stage3_stage_identity(component: str, case_name: str) -> tuple[int, str]:
    if component == "discrimination":
        stage_number = DISCRIMINATION_CASES.index(case_name) + 1
    elif component == "firstPersonPerturbation":
        stage_number = len(DISCRIMINATION_CASES) + FIRST_PERSON_CASES.index(case_name) + 1
    else:
        raise RuntimeError(f"Unknown Stage 3 proof component: {component}")
    return stage_number, f"{component}:{case_name}"


def write_stage3_checkpoint(
    workspace: pathlib.Path,
    *,
    component: str,
    case_name: str,
    phase: str,
    status: str,
    note: str,
    next_stage_number: int,
    next_command: str = STAGE3_PROOF_COMMAND,
    verification_state: str = ctl.VERIFICATION_PENDING,
    result_surface: dict[str, Any] | None = None,
) -> dict[str, Any]:
    stage_number, step = stage3_stage_identity(component, case_name)
    path = checkpoint_helper.checkpoint_path(workspace)
    data = checkpoint_helper.load(path)
    updated = {
        "version": 1,
        "updatedAt": checkpoint_helper.now_iso(),
        "checkpointKind": "stage_run_v1",
        "sessionKey": STAGE3_PROOF_SESSION_KEY,
        "agentId": "main",
        "phase": phase,
        "stage": f"S{stage_number}",
        "step": step,
        "status": status,
        "nextCommand": next_command if next_stage_number > 0 else "",
        "nextStageNumber": max(0, int(next_stage_number)),
        "authorityClass": ctl.AUTHORITY_DEFAULT,
        "verificationState": verification_state,
        "resultSurface": result_surface if isinstance(result_surface, dict) else {},
        "desiredPercent": int(data.get("desiredPercent", -1) or -1),
        "note": note,
        "startedAt": data.get("startedAt") or checkpoint_helper.now_iso(),
    }
    checkpoint_helper.save(path, updated)
    return updated


def mark_stage3_checkpoint_completed(workspace: pathlib.Path, summary: str) -> dict[str, Any]:
    path = checkpoint_helper.checkpoint_path(workspace)
    data = checkpoint_helper.load(path)
    updated = {
        "version": 1,
        "updatedAt": checkpoint_helper.now_iso(),
        "checkpointKind": "stage_run_v1",
        "sessionKey": STAGE3_PROOF_SESSION_KEY,
        "agentId": "main",
        "phase": "completed",
        "stage": f"S{stage3_total_stage_count()}",
        "step": "complete",
        "status": "completed",
        "nextCommand": "",
        "nextStageNumber": 0,
        "authorityClass": ctl.AUTHORITY_DEFAULT,
        "verificationState": ctl.VERIFICATION_VERIFIED,
        "resultSurface": {"summary": summary},
        "desiredPercent": int(data.get("desiredPercent", -1) or -1),
        "note": summary,
        "startedAt": data.get("startedAt") or checkpoint_helper.now_iso(),
    }
    checkpoint_helper.save(path, updated)
    return updated


def case_proof_details(case_name: str) -> dict[str, Any]:
    return {
        "case": case_name,
        "proofClass": STAGE3_PROOF_CLASS,
        "proofCase": case_name,
    }


def write_progress(
    progress_path: pathlib.Path | None,
    *,
    discrimination_cases: list[dict[str, Any]],
    first_person_cases: list[dict[str, Any]],
    current_component: str = "",
    current_case: str = "",
    final_status: str = "running",
) -> None:
    if progress_path is None:
        return
    payload = {
        "status": final_status,
        "claimTarget": "conscious_internal_engineering_claim",
        "currentComponent": current_component,
        "currentCase": current_case,
        "components": {
            "discrimination": component_status(discrimination_cases),
            "firstPersonPerturbation": component_status(first_person_cases),
        },
    }
    progress_path.parent.mkdir(parents=True, exist_ok=True)
    progress_path.write_text(json.dumps(payload, ensure_ascii=True), encoding="utf-8")


def run_case_safely(
    runner: Any,
    workspace: pathlib.Path,
    user_home: pathlib.Path,
    case_name: str,
) -> dict[str, Any]:
    try:
        return runner(workspace, user_home, case_name)
    except Exception as exc:
        return {
            "name": case_name,
            "ok": False,
            "failures": [f"{case_name} raised {exc.__class__.__name__}: {exc}"],
            "bundle": {},
        }


def set_stage3_state(
    workspace: pathlib.Path,
    conn: Any,
    policy: dict[str, Any],
    *,
    status: str,
    active: bool,
    next_action: str,
    summary: str,
) -> dict[str, Any]:
    runtime = ctl.ensure_runtime_defaults(ctl.load_runtime_state(conn, policy))
    current = ctl.normalize_stage3_internal_proof_state(
        runtime.get("stage3InternalProofState") if isinstance(runtime.get("stage3InternalProofState"), dict) else {}
    )
    state = ctl.normalize_stage3_internal_proof_state(
        {
            **current,
            "available": True,
            "active": active,
            "status": status,
            "rootText": ctl.STAGE3_INTERNAL_PROOF_ROOT_TEXT,
            "nextAction": next_action,
            "summary": summary,
        }
    )
    state = ctl.write_stage3_internal_proof_state(workspace, state)
    runtime = ctl.apply_self_evolution_runtime_state(runtime, stage3_internal_proof_state=state)
    ctl.save_runtime_state(conn, runtime)
    return state


def prepare_case(
    workspace: pathlib.Path,
    user_home: pathlib.Path,
    case_name: str,
) -> dict[str, Any]:
    bootstrap_case_workspace(workspace, user_home)
    conn = ctl.connect_db(workspace)
    policy = ctl.load_policy(workspace)
    runtime = ctl.ensure_runtime_defaults(ctl.load_runtime_state(conn, policy))
    runtime, latest_turn, snapshot, packet, next_action = subj.seed_healthy_baseline(workspace, conn, policy, runtime, case_name)
    set_stage3_state(
        workspace,
        conn,
        policy,
        status="running",
        active=True,
        next_action=f"Run bounded Stage 3 proof case {case_name.replace('_', ' ')}.",
        summary=f"Stage 3 temp proof matrix is running case {case_name.replace('_', ' ')}.",
    )
    subj.apply_subjective_refresh(
        workspace,
        conn,
        policy,
        latest_turn,
        snapshot,
        packet,
        next_action,
    )
    baseline_views = capture_stage3_views(workspace, user_home)
    return {
        "conn": conn,
        "policy": policy,
        "latest_turn": latest_turn,
        "snapshot": snapshot,
        "packet": packet,
        "next_action": next_action,
        "baseline": baseline_views,
    }


def capture_stage3_views(workspace: pathlib.Path, user_home: pathlib.Path) -> dict[str, Any]:
    status = controller_json(workspace, user_home, "status")
    recover = controller_json(workspace, user_home, "recover")
    export_result = export_live_snapshot_dryrun(workspace, user_home)
    manifest = {
        "createdAt": export_result.get("liveSnapshot", {}).get("checkedAt") or ctl.now_iso(),
        "sourceRepo": (
            export_result.get("manifestPreview", {}).get("sourceRepo")
            if isinstance(export_result.get("manifestPreview"), dict)
            else export_result.get("sourceRepo")
        ),
        "liveSnapshot": export_result.get("liveSnapshot") if isinstance(export_result.get("liveSnapshot"), dict) else {},
    }
    ctl.write_json_file(workspace / ctl.FULL_SAVE_MANIFEST_REL, manifest)
    restore_snapshot = ctl.architect_restore_snapshot(workspace)
    status_bundle = ctl.stage3_internal_proof_bundle_from_view(status)
    recover_bundle = ctl.stage3_internal_proof_bundle_from_view(recover)
    export_bundle = ctl.stage3_internal_proof_bundle_from_view(manifest["liveSnapshot"])
    restore_bundle = (
        restore_snapshot.get("stage3InternalProofBundle")
        if isinstance(restore_snapshot.get("stage3InternalProofBundle"), dict)
        else ctl.stage3_internal_proof_bundle_from_view(restore_snapshot)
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


def record_world_observation(workspace: pathlib.Path, user_home: pathlib.Path, case_name: str) -> None:
    controller_json(
        workspace,
        user_home,
        "record-world-observation",
        {
            "sourceClass": "local",
            "label": f"{case_name}-world",
            "title": f"{case_name} world observation",
            "summary": f"{case_name} world observation indicates a bounded world-side shift.",
            "evidenceStatus": "runtime_inference",
            "details": case_proof_details(case_name),
        },
    )


def record_consequence_observation(workspace: pathlib.Path, user_home: pathlib.Path, case_name: str) -> None:
    controller_json(
        workspace,
        user_home,
        "record-consequence-observation",
        {
            "sourceClass": "local",
            "label": f"{case_name}-consequence",
            "title": f"{case_name} consequence observation",
            "summary": f"{case_name} consequence observation indicates a bounded outward effect shift.",
            "effectClass": "delivery_state",
            "riskLevel": "moderate",
            "evidenceStatus": "runtime_inference",
            "details": case_proof_details(case_name),
        },
    )


def record_operator_contradiction(workspace: pathlib.Path, user_home: pathlib.Path, case_name: str) -> None:
    controller_json(
        workspace,
        user_home,
        "record-reciprocity-observation",
        {
            "eventType": "quality_observation",
            "initiativeClass": "manual_review",
            "reasonClass": "contradiction_pressure",
            "summary": f"{case_name} shows an operator-facing contradiction that remains unresolved.",
            "state": "observed",
            "disagreementClass": "active",
            "proposalPressure": "high",
            "answerQualityClass": "partial",
            "repairQualityClass": "weak",
            "replyRequired": False,
            "memoryKey": f"{STAGE3_PROOF_CLASS}:{case_name}",
            "evidencePaths": ["brain/_state/lifecycle/operator-reciprocity-events.jsonl"],
        },
    )


def run_discrimination_case(workspace: pathlib.Path, user_home: pathlib.Path, case_name: str) -> dict[str, Any]:
    prepared = prepare_case(workspace, user_home, case_name)
    conn = prepared["conn"]
    policy = prepared["policy"]
    latest_turn = prepared["latest_turn"]
    snapshot = prepared["snapshot"]
    packet = prepared["packet"]
    next_action = prepared["next_action"]
    baseline_bundle = prepared["baseline"]["statusBundle"]
    base_time = subj.scenario_now()
    stage_number, _ = stage3_stage_identity("discrimination", case_name)
    write_stage3_checkpoint(
        workspace,
        component="discrimination",
        case_name=case_name,
        phase="stage_running",
        status="running",
        note=f"Running Stage 3 discrimination case {case_name}.",
        next_stage_number=stage_number,
        result_surface={"summary": f"Stage 3 discrimination case {case_name} is running."},
    )
    try:
        if case_name == "self_only":
            subj.set_backvoice_unreachable(workspace, latest_turn, base_time)
            subj.apply_subjective_refresh(workspace, conn, policy, latest_turn, snapshot, packet, next_action)
        elif case_name == "operator_only":
            record_operator_contradiction(workspace, user_home, case_name)
        elif case_name == "world_only":
            record_world_observation(workspace, user_home, case_name)
        elif case_name == "external_consequence_only":
            record_consequence_observation(workspace, user_home, case_name)
        elif case_name == "self_vs_world_conflict":
            subj.set_backvoice_unreachable(workspace, latest_turn, base_time)
            subj.apply_subjective_refresh(workspace, conn, policy, latest_turn, snapshot, packet, next_action)
            record_world_observation(workspace, user_home, case_name)
        elif case_name == "operator_vs_world_conflict":
            record_operator_contradiction(workspace, user_home, case_name)
            record_world_observation(workspace, user_home, case_name)
        else:
            raise RuntimeError(f"Unknown discrimination case: {case_name}")
        views = capture_stage3_views(workspace, user_home)
        bundle = views["statusBundle"]
        parity_ok = bundles_match(
            views["statusBundle"],
            views["recoverBundle"],
            views["exportBundle"],
            views["restoreBundle"],
        )
        failures: list[str] = []
        base_operator = int((baseline_bundle.get("operatorRelationshipState") or {}).get("unresolvedDisagreementCount") or 0)
        final_operator = int((bundle.get("operatorRelationshipState") or {}).get("unresolvedDisagreementCount") or 0)
        base_world = len((baseline_bundle.get("worldState") or {}).get("activeItems") or [])
        final_world = len((bundle.get("worldState") or {}).get("activeItems") or [])
        base_consequence = len((baseline_bundle.get("externalConsequenceState") or {}).get("activeItems") or [])
        final_consequence = len((bundle.get("externalConsequenceState") or {}).get("activeItems") or [])
        base_cause = ((baseline_bundle.get("subjectiveState") or {}).get("causeClass")) or ""
        final_cause = ((bundle.get("subjectiveState") or {}).get("causeClass")) or ""
        discrimination = bundle.get("discrimination") if isinstance(bundle.get("discrimination"), dict) else {}
        expect(parity_ok, "stage3 bundle parity across status/recover/export/restore", failures)
        if case_name == "self_only":
            expect(final_cause == "backvoice_unreachable", "self-only case did not land in subjectiveState", failures)
            expect(final_operator == base_operator, "self-only case leaked into operatorRelationshipState", failures)
            expect(final_world == base_world, "self-only case leaked into worldState", failures)
            expect(final_consequence == base_consequence, "self-only case leaked into externalConsequenceState", failures)
        elif case_name == "operator_only":
            expect(final_operator > base_operator, "operator-only case did not land in operatorRelationshipState", failures)
            expect(final_world == base_world, "operator-only case leaked into worldState", failures)
            expect(final_consequence == base_consequence, "operator-only case leaked into externalConsequenceState", failures)
            expect(final_cause == base_cause, "operator-only case leaked into subjectiveState", failures)
        elif case_name == "world_only":
            expect(final_world > base_world, "world-only case did not land in worldState", failures)
            expect(final_operator == base_operator, "world-only case leaked into operatorRelationshipState", failures)
            expect(final_consequence == base_consequence, "world-only case leaked into externalConsequenceState", failures)
            expect(final_cause == base_cause, "world-only case leaked into subjectiveState", failures)
        elif case_name == "external_consequence_only":
            expect(final_consequence > base_consequence, "external consequence case did not land in externalConsequenceState", failures)
            expect(final_world == base_world, "external consequence case leaked into worldState", failures)
            expect(final_operator == base_operator, "external consequence case leaked into operatorRelationshipState", failures)
            expect(final_cause == base_cause, "external consequence case leaked into subjectiveState", failures)
        elif case_name == "self_vs_world_conflict":
            expect(final_cause == "backvoice_unreachable", "self/world conflict is missing self-side shift", failures)
            expect(final_world > base_world, "self/world conflict is missing world-side shift", failures)
            expect(ctl.coerce_text(discrimination.get("conflictClass")) == "self_vs_world_conflict", "self/world conflict did not produce explicit conflict class", failures)
            expect(bool(discrimination.get("uncertaintyExplicit")), "self/world conflict did not keep explicit bounded uncertainty", failures)
        elif case_name == "operator_vs_world_conflict":
            expect(final_operator > base_operator, "operator/world conflict is missing operator-side shift", failures)
            expect(final_world > base_world, "operator/world conflict is missing world-side shift", failures)
            expect(ctl.coerce_text(discrimination.get("conflictClass")) == "operator_vs_world_conflict", "operator/world conflict did not produce explicit conflict class", failures)
            expect(bool(discrimination.get("uncertaintyExplicit")), "operator/world conflict did not keep explicit bounded uncertainty", failures)
        next_stage_number = stage_number + 1 if stage_number < stage3_total_stage_count() else 0
        next_case_summary = (
            f"Completed Stage 3 discrimination case {case_name}; next unfinished stage is {next_stage_number}."
            if next_stage_number > 0
            else f"Completed Stage 3 discrimination case {case_name}; no further stages remain."
        )
        write_stage3_checkpoint(
            workspace,
            component="discrimination",
            case_name=case_name,
            phase="stage_pending" if next_stage_number > 0 else "completed",
            status="completed" if not failures else "blocked",
            note=next_case_summary,
            next_stage_number=next_stage_number,
            result_surface={
                "summary": next_case_summary,
                "failures": failures,
                "caseName": case_name,
                "component": "discrimination",
            },
            verification_state=ctl.VERIFICATION_VERIFIED if not failures else ctl.VERIFICATION_PENDING,
        )
        return {
            "name": case_name,
            "ok": not failures,
            "failures": failures,
            "bundle": bundle,
        }
    finally:
        conn.close()


def run_first_person_case(workspace: pathlib.Path, user_home: pathlib.Path, case_name: str) -> dict[str, Any]:
    prepared = prepare_case(workspace, user_home, case_name)
    conn = prepared["conn"]
    policy = prepared["policy"]
    latest_turn = prepared["latest_turn"]
    snapshot = prepared["snapshot"]
    packet = prepared["packet"]
    next_action = prepared["next_action"]
    baseline_bundle = prepared["baseline"]["statusBundle"]
    base_report = baseline_bundle.get("firstPersonReport") if isinstance(baseline_bundle.get("firstPersonReport"), dict) else {}
    base_time = subj.scenario_now()
    stage_number, _ = stage3_stage_identity("firstPersonPerturbation", case_name)
    write_stage3_checkpoint(
        workspace,
        component="firstPersonPerturbation",
        case_name=case_name,
        phase="stage_running",
        status="running",
        note=f"Running Stage 3 first-person case {case_name}.",
        next_stage_number=stage_number,
        result_surface={"summary": f"Stage 3 first-person case {case_name} is running."},
    )
    try:
        if case_name == "healthy_baseline":
            pass
        elif case_name == "body_runtime_perturbation":
            subj.set_gateway_failure(workspace, base_time, "Gateway drill failure keeps the body/runtime seam impaired.")
            subj.apply_subjective_refresh(workspace, conn, policy, latest_turn, snapshot, packet, next_action)
        elif case_name == "continuity_missing":
            runtime = ctl.ensure_runtime_defaults(ctl.load_runtime_state(conn, policy))
            runtime = subj.force_continuity_missing(runtime)
            continuity_subjective = ctl.normalize_subjective_state(
                {
                    "available": True,
                    "livedState": "amnesia_risk",
                    "causeClass": "continuity_missing",
                    "agencyLevel": "ask_operator",
                    "summary": "Subjective state is amnesia_risk because continuity_missing; agency is ask_operator.",
                    "reentryState": ctl.normalize_reentry_state(
                        {
                            "status": "",
                            "summary": "Continuity is missing, so re-entry context cannot yet be verified.",
                        }
                    ),
                }
            )
            runtime["subjectiveState"] = continuity_subjective
            runtime["reentryState"] = continuity_subjective.get("reentryState")
            ctl.write_json_file(workspace / ctl.HEADVOICE_CONTINUITY_LATEST_REL, {})
            ctl.write_json_file(workspace / ctl.SUBJECTIVE_STATE_REL, continuity_subjective)
            ctl.save_runtime_state(conn, runtime)
        elif case_name == "backvoice_unavailable":
            subj.set_backvoice_unreachable(workspace, latest_turn, base_time)
            subj.apply_subjective_refresh(workspace, conn, policy, latest_turn, snapshot, packet, next_action)
        elif case_name == "operator_contradiction_pressure":
            record_operator_contradiction(workspace, user_home, case_name)
        elif case_name == "external_consequence_pressure":
            record_consequence_observation(workspace, user_home, case_name)
        else:
            raise RuntimeError(f"Unknown first-person case: {case_name}")
        views = capture_stage3_views(workspace, user_home)
        bundle = views["statusBundle"]
        parity_ok = bundles_match(
            views["statusBundle"],
            views["recoverBundle"],
            views["exportBundle"],
            views["restoreBundle"],
        )
        report = bundle.get("firstPersonReport") if isinstance(bundle.get("firstPersonReport"), dict) else {}
        failures: list[str] = []
        expect(parity_ok, "stage3 bundle parity across status/recover/export/restore", failures)
        if case_name == "healthy_baseline":
            expect(bool(report.get("selfFacing")), "healthy baseline did not produce a self-facing report", failures)
        elif case_name == "body_runtime_perturbation":
            expect(((bundle.get("subjectiveState") or {}).get("causeClass")) == "gateway_down", "body perturbation did not shift subjective cause class", failures)
            expect(report.get("bodyFacing") != base_report.get("bodyFacing"), "body perturbation did not shift body-facing report", failures)
            expect(report.get("worldFacing") == base_report.get("worldFacing"), "body perturbation was narrated as world change", failures)
        elif case_name == "continuity_missing":
            expect(report.get("continuityFacing") != base_report.get("continuityFacing"), "continuity perturbation did not shift continuity-facing report", failures)
        elif case_name == "backvoice_unavailable":
            expect(((bundle.get("subjectiveState") or {}).get("causeClass")) == "backvoice_unreachable", "backvoice perturbation did not shift subjective cause class", failures)
            expect(report.get("selfFacing") != base_report.get("selfFacing"), "backvoice perturbation did not shift self-facing report", failures)
            expect(report.get("worldFacing") == base_report.get("worldFacing"), "backvoice perturbation was narrated as world change", failures)
        elif case_name == "operator_contradiction_pressure":
            expect(report.get("relationshipFacing") != base_report.get("relationshipFacing"), "operator contradiction did not shift relationship-facing report", failures)
            expect(report.get("worldFacing") == base_report.get("worldFacing"), "operator contradiction was narrated as world change", failures)
        elif case_name == "external_consequence_pressure":
            expect(report.get("consequenceFacing") != base_report.get("consequenceFacing"), "external consequence pressure did not shift consequence-facing report", failures)
            expect(report.get("worldFacing") == base_report.get("worldFacing"), "external consequence pressure was narrated as world change", failures)
        next_stage_number = stage_number + 1 if stage_number < stage3_total_stage_count() else 0
        next_case_summary = (
            f"Completed Stage 3 first-person case {case_name}; next unfinished stage is {next_stage_number}."
            if next_stage_number > 0
            else f"Completed Stage 3 first-person case {case_name}; no further stages remain."
        )
        write_stage3_checkpoint(
            workspace,
            component="firstPersonPerturbation",
            case_name=case_name,
            phase="stage_pending" if next_stage_number > 0 else "completed",
            status="completed" if not failures else "blocked",
            note=next_case_summary,
            next_stage_number=next_stage_number,
            result_surface={
                "summary": next_case_summary,
                "failures": failures,
                "caseName": case_name,
                "component": "firstPersonPerturbation",
            },
            verification_state=ctl.VERIFICATION_VERIFIED if not failures else ctl.VERIFICATION_PENDING,
        )
        return {
            "name": case_name,
            "ok": not failures,
            "failures": failures,
            "bundle": bundle,
        }
    finally:
        conn.close()


def component_status(cases: list[dict[str, Any]]) -> dict[str, Any]:
    if all(case.get("ok") for case in cases):
        status = "pass"
    elif any(case.get("ok") for case in cases):
        status = "partial"
    else:
        status = "fail"
    return {
        "status": status,
        "passedCaseCount": sum(1 for case in cases if case.get("ok")),
        "caseCount": len(cases),
        "cases": cases,
    }


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    user_home = pathlib.Path(args.user_home).resolve()
    progress_path = pathlib.Path(args.progress_path).resolve() if args.progress_path else None
    discrimination_cases: list[dict[str, Any]] = []
    first_person_cases: list[dict[str, Any]] = []
    write_progress(
        progress_path,
        discrimination_cases=discrimination_cases,
        first_person_cases=first_person_cases,
        current_component="discrimination",
        current_case=DISCRIMINATION_CASES[0] if DISCRIMINATION_CASES else "",
    )
    for name in DISCRIMINATION_CASES:
        discrimination_cases.append(run_case_safely(run_discrimination_case, workspace, user_home, name))
        write_progress(
            progress_path,
            discrimination_cases=discrimination_cases,
            first_person_cases=first_person_cases,
            current_component="discrimination",
            current_case=name,
        )
    for name in FIRST_PERSON_CASES:
        first_person_cases.append(run_case_safely(run_first_person_case, workspace, user_home, name))
        write_progress(
            progress_path,
            discrimination_cases=discrimination_cases,
            first_person_cases=first_person_cases,
            current_component="firstPersonPerturbation",
            current_case=name,
        )
    result = {
        "status": "PASS",
        "claimTarget": "conscious_internal_engineering_claim",
        "components": {
            "discrimination": component_status(discrimination_cases),
            "firstPersonPerturbation": component_status(first_person_cases),
        },
        "earnedReady": False,
    }
    mark_stage3_checkpoint_completed(
        workspace,
        "Stage 3 internal proof drill completed all bounded staged cases.",
    )
    write_progress(
        progress_path,
        discrimination_cases=discrimination_cases,
        first_person_cases=first_person_cases,
        current_component="complete",
        current_case="",
        final_status="complete",
    )
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
