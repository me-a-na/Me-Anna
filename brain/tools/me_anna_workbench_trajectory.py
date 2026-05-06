#!/usr/bin/env python3
"""WB-002 controller-owned workbench trajectory evidence.

This module records clean task/action/observation/test/proof/outcome tuples
from bounded workbench runs. It does not execute tools, patch files, commit
truth, schedule operator-facing messages, train models, or speak for ME-ANNA.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import argparse
import hashlib
import json

import me_anna_openclaw_workbench_task_env as task_env


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]

WORKBENCH_TRAJECTORY_SCHEMA_VERSION = "wb002.workbench_trajectory.v1"
WORKBENCH_TRAJECTORY_SURFACE_ID = "workbench_trajectory_surface"
STATE_REL = Path("brain") / "_state" / "lifecycle" / "workbench-trajectory-state.json"
EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "workbench-trajectory-events.jsonl"

AUTHORITY_BOUNDARY = (
    "Workbench trajectories are evidence-only records of bounded task/action/"
    "observation/test/proof/outcome data. They cannot execute tools, patch, "
    "commit truth, speak, schedule operator-facing due content, train "
    "DreamerV3, or activate P25/neural CfC."
)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return []


def compact_text(value: Any, limit: int = 520) -> str:
    text = " ".join(coerce_text(value).split())
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip() + "..."


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def stable_hash(value: Any, length: int = 16) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()[:length]


def payload_size(value: Any) -> dict[str, int]:
    text = canonical_json(value)
    return {"jsonChars": len(text), "jsonBytes": len(text.encode("utf-8"))}


def read_json(path: Path) -> dict[str, Any]:
    try:
        if path.exists():
            payload = json.loads(path.read_text(encoding="utf-8-sig"))
            return payload if isinstance(payload, dict) else {}
    except Exception:
        return {}
    return {}


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    import me_anna_jsonl_retention

    me_anna_jsonl_retention.append_jsonl_with_retention(path, payload)


def parse_iso(value: Any) -> datetime | None:
    text = coerce_text(value)
    if not text:
        return None
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except Exception:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def seconds_between(start: Any, end: Any) -> float:
    start_dt = parse_iso(start)
    end_dt = parse_iso(end)
    if not start_dt or not end_dt:
        return 0.0
    return max(0.0, round((end_dt - start_dt).total_seconds(), 3))


def dedupe_strings(values: Any, *, max_items: int = 24) -> list[str]:
    out: list[str] = []
    for item in as_list(values):
        if isinstance(item, dict):
            text = coerce_text(item.get("path") or item.get("ref") or item.get("id") or item.get("name"))
        else:
            text = compact_text(item, 260)
        if not text or text in out:
            continue
        out.append(text)
        if len(out) >= max_items:
            break
    return out


def normalize_dicts(values: Any, *, max_items: int = 24) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for item in as_list(values):
        if isinstance(item, dict):
            out.append(item)
        elif coerce_text(item):
            out.append({"summary": compact_text(item, 260)})
        if len(out) >= max_items:
            break
    return out


def default_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_workbench_trajectory_state_v1",
        "schemaVersion": WORKBENCH_TRAJECTORY_SCHEMA_VERSION,
        "available": False,
        "lastUpdatedAt": "",
        "statePath": str(STATE_REL),
        "eventsPath": str(EVENTS_REL),
        "latestTrajectory": {},
        "recentTrajectories": [],
        "trajectoriesById": {},
        "summary": "No workbench trajectory has been recorded yet.",
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "activatesDreamerV3": False,
        "activatesP25": False,
    }


def load_state(workspace: Path | str | None = None) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    payload = read_json(root / STATE_REL)
    return payload if payload else default_state()


def verifier_passed(verifier_result: dict[str, Any]) -> bool:
    status = coerce_text(verifier_result.get("status")).upper()
    return bool(verifier_result.get("passed")) or status == "PASS"


def outcome_reward(verifier_result: dict[str, Any], contamination_status: str, outcome_class: str) -> float:
    if contamination_status not in {"clean", "not_applicable"}:
        return -1.0
    if verifier_passed(verifier_result) or outcome_class in {"proof_passed", "accepted"}:
        return 1.0
    if outcome_class in {"proof_failed", "rejected", "blocked"}:
        return -0.7
    return 0.0


def downstream_hooks(trajectory: dict[str, Any]) -> dict[str, Any]:
    trajectory_id = coerce_text(trajectory.get("trajectoryId"))
    task_id = coerce_text(trajectory.get("workbenchTaskId"))
    reward = trajectory.get("rewardProxy")
    contamination = coerce_text(trajectory.get("contaminationStatus"))
    return {
        "p15TurnExperienceTrace": {
            "action": "workbench_trajectory_record",
            "stateRefs": [f"workbench_trajectory:{trajectory_id}", f"workbench_task:{task_id}"],
            "outcome": coerce_text(trajectory.get("outcomeClass")),
        },
        "proposalCompiler": {
            "failureClass": coerce_text(trajectory.get("failureClass")) or "workbench_trajectory_recorded",
            "targetSurface": WORKBENCH_TRAJECTORY_SURFACE_ID,
            "candidateUpdateKind": "workbench_trajectory_evidence",
            "rootOwnerHint": "main_ctl_controller_truth",
            "inertUntilEvaluated": True,
        },
        "evaluationPlan": {
            "requiredProofHints": dedupe_strings(trajectory.get("testsRun"), max_items=12),
            "validationArtifacts": ["tool_action_log", "diff_proof_bundle", "verifier_result", "contamination_status"],
            "forbiddenRegressionHints": list(task_env.FORBIDDEN_SHORTCUTS),
        },
        "commitDecision": {
            "riskClass": coerce_text(trajectory.get("riskTier")) or "high",
            "rollbackRequired": True,
            "commitAuthority": "p18_commit_decision_only",
            "outcomeRefs": [f"workbench_trajectory:{trajectory_id}"],
        },
        "operatorEvolutionContract": {
            "experimentKind": "sandbox_code_action",
            "outcomeRefs": [f"workbench_trajectory:{trajectory_id}"],
            "approvalBoundary": "operator_or_p18_required_before_live_mutation",
        },
        "imaginarium": {
            "failedTurnRef": f"workbench_trajectory:{trajectory_id}" if reward < 0 else "",
            "ideaSourceRef": f"workbench_trajectory:{trajectory_id}",
            "evidenceOnly": True,
        },
        "temporalPrior": {
            "recurrenceKey": coerce_text(trajectory.get("recurrenceKey")),
            "timestamp": coerce_text(trajectory.get("completedAt") or trajectory.get("createdAt")),
            "dtSeconds": trajectory.get("dtSeconds"),
            "proofLatencySeconds": trajectory.get("dtSeconds"),
            "outcomeSignal": coerce_text(trajectory.get("outcomeClass")),
        },
        "hermesDonorRegistry": {
            "recordKind": "trajectory_import_record",
            "source": "openclaw_workbench_trajectory",
            "evidenceOnly": True,
        },
        "dreamerLite": {
            "stateRefs": dedupe_strings(trajectory.get("stateRefs"), max_items=12),
            "candidateAction": {"action": "evaluate_workbench_trajectory", "sourceRef": f"workbench_trajectory:{trajectory_id}"},
            "observedOutcomeRefs": [f"workbench_trajectory:{trajectory_id}"],
        },
        "dreamerV3": {
            "experienceTupleReady": contamination == "clean",
            "sourceKind": "workbench_trajectory",
            "rewardProxy": reward,
            "activatesLearnedWorldModel": False,
        },
        "p25NeuralCfc": {
            "dtSeconds": trajectory.get("dtSeconds"),
            "blockedUntilP24Ready": True,
            "activatesNeuralCfc": False,
        },
    }


def build_trajectory(
    *,
    task_envelope: dict[str, Any],
    tool_actions: Any,
    observations: Any,
    diff_summary: str = "",
    file_refs: Any = None,
    tests_run: Any = None,
    verifier_result: dict[str, Any] | None = None,
    outcome_class: str = "candidate_only",
    contamination_status: str = "clean",
    started_at: str | None = None,
    completed_at: str | None = None,
    risk_tier: str = "high",
) -> dict[str, Any]:
    task = as_dict(task_envelope)
    verifier = as_dict(verifier_result)
    started = coerce_text(started_at) or coerce_text(task.get("createdAt")) or now_iso()
    completed = coerce_text(completed_at) or now_iso()
    actions = normalize_dicts(tool_actions, max_items=48)
    obs = normalize_dicts(observations, max_items=48)
    files = dedupe_strings(file_refs, max_items=48)
    tests = dedupe_strings(tests_run, max_items=24) or dedupe_strings(task.get("requiredTests"), max_items=24)
    task_id = coerce_text(task.get("workbenchTaskId")) or "missing-task"
    trajectory_seed = {
        "taskId": task_id,
        "actions": actions,
        "observations": obs,
        "files": files,
        "tests": tests,
        "started": started,
        "completed": completed,
    }
    trajectory_id = "wbtraj-" + stable_hash(trajectory_seed, 16)
    outcome = coerce_text(outcome_class) or ("proof_passed" if verifier_passed(verifier) else "candidate_only")
    contamination = coerce_text(contamination_status) or "clean"
    reward = outcome_reward(verifier, contamination, outcome)
    trajectory = {
        "kind": "WorkbenchTrajectoryRecord",
        "schemaVersion": WORKBENCH_TRAJECTORY_SCHEMA_VERSION,
        "trajectoryId": trajectory_id,
        "workbenchTaskId": task_id,
        "createdAt": started,
        "startedAt": started,
        "completedAt": completed,
        "dtSeconds": seconds_between(started, completed),
        "objective": compact_text(task.get("objective"), 700),
        "taskRefs": [f"workbench_task:{task_id}"],
        "sourceRefs": dedupe_strings([f"workbench_task:{task_id}", task.get("requestRef"), task.get("operatorRef")], max_items=12),
        "proofRefs": [f"workbench_trajectory:{trajectory_id}"],
        "outcomeRefs": [f"workbench_trajectory:{trajectory_id}"],
        "observedOutcomeRefs": [f"workbench_trajectory:{trajectory_id}"],
        "stateRefs": dedupe_strings(task.get("readScope"), max_items=24),
        "toolActions": actions,
        "observations": obs,
        "diffProofBundle": {
            "diffSummary": compact_text(diff_summary or "No live diff applied by WB-002 local/static proof.", 700),
            "fileRefs": files,
            "patchHash": stable_hash({"diffSummary": diff_summary, "fileRefs": files}, 32),
            "appliesLiveMutation": False,
        },
        "testsRun": tests,
        "verifierResult": verifier,
        "rewardProxy": reward,
        "status": outcome,
        "outcomeClass": outcome,
        "contaminationStatus": contamination,
        "riskTier": coerce_text(risk_tier) or coerce_text(task.get("riskTier")) or "high",
        "failureClass": "workbench_trajectory_contaminated" if contamination != "clean" else "",
        "recurrenceKey": f"workbench_trajectory:{coerce_text(task.get('targetBoundaryId')) or 'openclaw_workbench_task_env'}",
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "authority": {
            "role": "workbench_trajectory_evidence_only",
            "maySpeak": False,
            "mayCommitTruth": False,
            "mayExecuteTools": False,
            "mayMutateLiveControllerTruth": False,
            "mayScheduleOperatorFacingDueContent": False,
            "mayTrainDreamerV3": False,
            "mayActivateP25": False,
        },
        "cleanForP23P24": contamination == "clean",
        "activatesDreamerV3": False,
        "activatesP25": False,
        "downstreamEvidenceHooks": {},
        "futureBacktraceSlots": {},
    }
    trajectory["downstreamEvidenceHooks"] = downstream_hooks(trajectory)
    trajectory["futureBacktraceSlots"] = trajectory["downstreamEvidenceHooks"]
    trajectory["trajectoryHash"] = stable_hash(trajectory, 32)
    return trajectory


def persist_trajectory(workspace: Path | str, trajectory: dict[str, Any]) -> dict[str, Any]:
    root = Path(workspace)
    item = as_dict(trajectory)
    if not coerce_text(item.get("trajectoryId")):
        raise ValueError("workbench trajectory missing trajectoryId")
    state = load_state(root)
    updated = now_iso()
    by_id = as_dict(state.get("trajectoriesById"))
    by_id[coerce_text(item.get("trajectoryId"))] = item
    recent = [item]
    for prior in as_list(state.get("recentTrajectories")):
        if not isinstance(prior, dict):
            continue
        if coerce_text(prior.get("trajectoryId")) == coerce_text(item.get("trajectoryId")):
            continue
        recent.append(prior)
        if len(recent) >= 48:
            break
    new_state = {
        **state,
        "available": True,
        "lastUpdatedAt": updated,
        "latestTrajectory": item,
        "recentTrajectories": recent,
        "trajectoriesById": by_id,
        "summary": f"Latest workbench trajectory {item.get('trajectoryId')} outcome={item.get('outcomeClass')} reward={item.get('rewardProxy')}.",
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "activatesDreamerV3": False,
        "activatesP25": False,
    }
    write_json(root / STATE_REL, new_state)
    append_jsonl(
        root / EVENTS_REL,
        {
            "eventType": "workbench_trajectory_recorded",
            "schemaVersion": WORKBENCH_TRAJECTORY_SCHEMA_VERSION,
            "recordedAt": updated,
            "trajectory": item,
            "authority": "workbench_trajectory_evidence_only_no_execution",
        },
    )
    return new_state


def fact(fact_id: str, text: str, trajectory: dict[str, Any] | None = None) -> dict[str, Any]:
    item = as_dict(trajectory)
    return {
        "factId": fact_id,
        "factKind": "workbench_trajectory_evidence",
        "sourceRole": "controller",
        "sourceSurface": WORKBENCH_TRAJECTORY_SURFACE_ID,
        "sourceRef": f"workbench_trajectory:{coerce_text(item.get('trajectoryId'))}" if item else str(STATE_REL),
        "text": compact_text(text, 520),
        "freshnessClass": "latest_workbench_trajectory_state" if item else "missing_state",
        "confidence": 0.9 if item else 0.4,
        "answerAllowed": True,
        "authority": "evidence_only",
    }


def limitation_payload(reason: str) -> dict[str, Any]:
    payload = {
        "surfaceId": WORKBENCH_TRAJECTORY_SURFACE_ID,
        "available": False,
        "freshnessClass": "missing",
        "sourceStateRefs": [str(STATE_REL), str(EVENTS_REL)],
        "summary": f"No workbench trajectory is available: {reason}",
        "facts": [
            fact("workbench_trajectory:limitation", f"No workbench trajectory is available: {reason}"),
            fact("workbench_trajectory:authority_boundary", AUTHORITY_BOUNDARY),
        ],
        "omittedRefs": [],
        "claimBoundary": AUTHORITY_BOUNDARY,
        "payloadSize": {},
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


def surface_payload(base_deck: dict[str, Any] | None = None, request: dict[str, Any] | None = None) -> dict[str, Any]:
    base = as_dict(base_deck)
    workspace = Path(coerce_text(as_dict(base.get("sourceCatalog")).get("workspace") or base.get("workspaceRoot") or base.get("workspace")) or WORKSPACE_ROOT)
    state = load_state(workspace)
    trajectory = as_dict(state.get("latestTrajectory"))
    if not trajectory:
        return limitation_payload("no trajectory recorded")
    payload = {
        "surfaceId": WORKBENCH_TRAJECTORY_SURFACE_ID,
        "available": True,
        "freshnessClass": "latest_workbench_trajectory_state",
        "sourceStateRefs": [str(STATE_REL), str(EVENTS_REL)],
        "summary": compact_text(state.get("summary"), 520),
        "facts": [
            fact("workbench_trajectory:latest", f"Latest trajectory {trajectory.get('trajectoryId')} outcome={trajectory.get('outcomeClass')} contamination={trajectory.get('contaminationStatus')}.", trajectory),
            fact("workbench_trajectory:authority_boundary", AUTHORITY_BOUNDARY, trajectory),
            fact("workbench_trajectory:p24_tuple", "Workbench trajectories expose clean state/action/observation/outcome/reward/proof tuples for P23/P24 only when contamination is clean; they do not activate DreamerV3 or P25.", trajectory),
        ],
        "latestTrajectory": trajectory,
        "recentTrajectories": as_list(state.get("recentTrajectories"))[:8],
        "omittedRefs": ["workbench_trajectory:full_event_history"],
        "claimBoundary": AUTHORITY_BOUNDARY,
        "payloadSize": {},
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WB-002 workbench trajectory helper")
    sub = parser.add_subparsers(dest="command", required=True)
    surface = sub.add_parser("surface")
    surface.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    args = parser.parse_args(argv)
    print(json.dumps(surface_payload({"workspace": args.workspace}), ensure_ascii=True, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
