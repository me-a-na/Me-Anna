#!/usr/bin/env python3
"""WB-002 controller-owned OpenClaw workbench task envelope.

This module records bounded workbench task intent and scope. It is a producer
of evidence for later inspect/edit/test/diff work, not an executor. It does not
call models, run tools, patch files, schedule operator-facing messages, commit
controller truth, or speak for ME-ANNA.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import argparse
import hashlib
import json

import me_anna_procedural_schema_registry


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]

WORKBENCH_TASK_SCHEMA_VERSION = "wb002.openclaw_workbench_task_env.v1"
WORKBENCH_TASK_SURFACE_ID = "openclaw_workbench_task_surface"
STATE_REL = Path("brain") / "_state" / "lifecycle" / "openclaw-workbench-task-state.json"
EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "openclaw-workbench-task-events.jsonl"

WORKBENCH_TASK_KINDS = (
    "openclaw_workbench_task_prepare",
    "openclaw_workbench_task_execute",
)

REQUIRED_LAW_IDS = (
    "one_organism_one_controller_truth_one_foreground_speaker",
    "main_ctl_is_foreground_task_owner",
    "controller_truth_commits",
    "openclaw_first_workbench_runtime",
    "sandbox_or_worktree_required_before_execution",
    "no_lexical_semantic_ownership",
    "p24_005_all_operator_due_tasks_are_main_ctl",
    "p24_005_due_by_is_sla_only",
    "p24_005_late_due_remains_owed",
    "p24_005_no_direct_literal_due_lane",
    "no_agent_script_stdout_operator_delivery_forbidden",
    "p25_blocked_until_data_ready",
)

FORBIDDEN_SHORTCUTS = (
    "no_sidecar_speaker",
    "no_gateway_truth_owner",
    "no_temporal_speaker_or_truth_owner",
    "no_backvoice_execution_authority",
    "no_dream_or_imaginarium_execution_authority",
    "no_script_stdout_operator_facing_delivery",
    "no_literal_due_send_content_authority",
    "no_live_controller_mutation_without_p18_commit",
    "no_dreamerv3_training",
    "no_p25_activation",
)

AUTHORITY_BOUNDARY = (
    "OpenClaw workbench task envelopes are controller-owned evidence for "
    "bounded code work only. They may prepare inspect/edit/test/diff scopes, "
    "but they cannot speak, commit truth, mutate live behavior, schedule "
    "operator-facing due content, bypass P24-005, train DreamerV3, or activate "
    "P25/neural CfC."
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


def dedupe_strings(values: Any, *, max_items: int = 24) -> list[str]:
    out: list[str] = []
    for item in as_list(values):
        text = compact_text(item, 260)
        if not text or text in out:
            continue
        out.append(text)
        if len(out) >= max_items:
            break
    return out


def normalize_scope(values: Any, *, default: list[str], max_items: int = 24) -> list[str]:
    normalized = dedupe_strings(values, max_items=max_items)
    return normalized if normalized else list(default)


def default_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_openclaw_workbench_task_state_v1",
        "schemaVersion": WORKBENCH_TASK_SCHEMA_VERSION,
        "available": False,
        "lastUpdatedAt": "",
        "statePath": str(STATE_REL),
        "eventsPath": str(EVENTS_REL),
        "latestTaskEnvelope": {},
        "recentTaskEnvelopes": [],
        "summary": "No OpenClaw workbench task envelope has been recorded yet.",
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "executionEnabled": False,
    }


def load_state(workspace: Path | str | None = None) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    payload = read_json(root / STATE_REL)
    return payload if payload else default_state()


def downstream_hooks(envelope: dict[str, Any]) -> dict[str, Any]:
    task_id = coerce_text(envelope.get("workbenchTaskId"))
    recurrence_key = coerce_text(envelope.get("recurrenceKey")) or f"workbench_task:{task_id}"
    proof_hints = dedupe_strings(envelope.get("requiredTests"), max_items=12)
    verifier = coerce_text(envelope.get("verifierTarget")) or "workbench_task_env_selftest"
    return {
        "p15TurnExperienceTrace": {
            "action": "workbench_task_prepare",
            "stateRefs": [f"workbench_task:{task_id}"],
            "activatesAction": False,
        },
        "proposalCompiler": {
            "failureClass": "bounded_workbench_task_prepared",
            "targetSurface": WORKBENCH_TASK_SURFACE_ID,
            "candidateUpdateKind": "openclaw_workbench_task_env",
            "rootOwnerHint": "main_ctl_controller_truth",
            "inertUntilEvaluated": True,
        },
        "evaluationPlan": {
            "requiredProofHints": proof_hints or [verifier],
            "forbiddenRegressionHints": list(FORBIDDEN_SHORTCUTS),
            "validationArtifacts": ["workbench_task_envelope", "workbench_trajectory_record", "git_diff_check"],
        },
        "commitDecision": {
            "riskClass": coerce_text(envelope.get("riskTier")) or "high",
            "mutationBoundary": coerce_text(envelope.get("mutationBoundary")) or "no_live_mutation_in_wb002",
            "rollbackRequired": True,
            "commitAuthority": "p18_commit_decision_only",
        },
        "operatorEvolutionContract": {
            "experimentKind": "sandbox_code_action",
            "approvalBoundary": "operator_or_p18_required_before_execution",
            "allowedActionContext": ["inspect_files", "prepare_diff", "run_tests_in_bounded_workspace"],
        },
        "imaginarium": {
            "evidenceOnly": True,
            "ideaSourceRef": f"workbench_task:{task_id}",
            "maySpeak": False,
        },
        "temporalPrior": {
            "recurrenceKey": recurrence_key,
            "timestamp": coerce_text(envelope.get("createdAt")),
            "dtSeconds": 0,
            "outcomeSignal": "prepared_not_executed",
        },
        "hermesDonorRegistry": {
            "recordKind": "workbench_pattern_candidate",
            "source": "openclaw_native_workbench_task_env",
            "evidenceOnly": True,
        },
        "dreamerLite": {
            "stateRefs": [f"workbench_task:{task_id}"],
            "candidateAction": {"action": "evaluate_workbench_task", "sourceRef": f"workbench_task:{task_id}"},
            "activatesWorldModel": False,
        },
        "dreamerV3": {
            "experienceTupleReady": False,
            "requiresTrajectory": True,
            "activatesLearnedWorldModel": False,
        },
        "p25NeuralCfc": {
            "blockedUntilP24Ready": True,
            "activatesNeuralCfc": False,
        },
    }


def build_task_envelope(
    *,
    objective: str,
    operator_ref: str = "",
    request_ref: str = "",
    target_boundary_id: str = "openclaw_workbench_task_env",
    task_kind: str = "openclaw_workbench_task_prepare",
    read_scope: Any = None,
    write_scope: Any = None,
    rollback_boundary: str = "",
    required_tests: Any = None,
    verifier_target: str = "",
    risk_tier: str = "high",
    mutation_boundary: str = "no_live_mutation_in_wb002",
    created_at: str | None = None,
) -> dict[str, Any]:
    created = coerce_text(created_at) or now_iso()
    selected_task_kind = coerce_text(task_kind) if coerce_text(task_kind) in WORKBENCH_TASK_KINDS else "openclaw_workbench_task_prepare"
    read = normalize_scope(read_scope, default=["PLANS.md", "docs/**", "brain/tools/**"], max_items=32)
    write = normalize_scope(write_scope, default=["brain/tools/**", "PLANS.md", "docs/**"], max_items=32)
    tests = normalize_scope(required_tests, default=["workbench_task_env_selftest.py", "python -m py_compile", "git diff --check"], max_items=20)
    seed = {
        "objective": compact_text(objective, 700),
        "operatorRef": coerce_text(operator_ref),
        "requestRef": coerce_text(request_ref),
        "targetBoundaryId": coerce_text(target_boundary_id),
        "taskKind": selected_task_kind,
        "readScope": read,
        "writeScope": write,
        "createdAt": created,
    }
    task_id = "wbtask-" + stable_hash(seed, 16)
    envelope = {
        "kind": "OpenClawWorkbenchTaskEnvelope",
        "schemaVersion": WORKBENCH_TASK_SCHEMA_VERSION,
        "workbenchTaskId": task_id,
        "createdAt": created,
        "taskKind": selected_task_kind,
        "proceduralSchemaId": me_anna_procedural_schema_registry.workbench_task_schema_id(selected_task_kind),
        "targetBoundaryId": coerce_text(target_boundary_id),
        "objective": compact_text(objective, 700),
        "operatorRef": coerce_text(operator_ref),
        "requestRef": coerce_text(request_ref),
        "acceptedLawIds": list(REQUIRED_LAW_IDS),
        "forbiddenShortcutIds": list(FORBIDDEN_SHORTCUTS),
        "readScope": read,
        "writeScope": write,
        "rollbackBoundary": compact_text(rollback_boundary or "Rollback boundary is the bounded workspace/worktree plus P18 commit decision; WB-002 cannot install live behavior.", 700),
        "requiredTests": tests,
        "verifierTarget": coerce_text(verifier_target) or "workbench_task_env_selftest",
        "riskTier": coerce_text(risk_tier) or "high",
        "mutationBoundary": coerce_text(mutation_boundary) or "no_live_mutation_in_wb002",
        "executionEnabled": False,
        "executionEnablementBlocker": "OpenClaw sandbox/tool execution proof has not passed; local sandbox mode is currently off.",
        "recurrenceKey": f"workbench_task:{coerce_text(target_boundary_id) or 'openclaw_workbench_task_env'}",
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "authority": {
            "role": "controller_owned_workbench_task_evidence_only",
            "foregroundTaskOwner": "main_ctl",
            "truthOwner": "controller_truth",
            "maySpeak": False,
            "mayCommitTruth": False,
            "mayMutateLiveControllerTruth": False,
            "mayScheduleOperatorFacingDueContent": False,
            "mayBypassP24005": False,
            "mayTrainDreamerV3": False,
            "mayActivateP25": False,
        },
        "downstreamEvidenceHooks": {},
        "futureBacktraceSlots": {},
    }
    envelope["downstreamEvidenceHooks"] = downstream_hooks(envelope)
    envelope["futureBacktraceSlots"] = envelope["downstreamEvidenceHooks"]
    envelope["envelopeHash"] = stable_hash(envelope, 32)
    return envelope


def persist_task_envelope(workspace: Path | str, envelope: dict[str, Any]) -> dict[str, Any]:
    root = Path(workspace)
    item = as_dict(envelope)
    if not coerce_text(item.get("workbenchTaskId")):
        raise ValueError("workbench task envelope missing workbenchTaskId")
    state = load_state(root)
    updated = now_iso()
    recent = [item]
    for prior in as_list(state.get("recentTaskEnvelopes")):
        if not isinstance(prior, dict):
            continue
        if coerce_text(prior.get("workbenchTaskId")) == coerce_text(item.get("workbenchTaskId")):
            continue
        recent.append(prior)
        if len(recent) >= 32:
            break
    new_state = {
        **state,
        "available": True,
        "lastUpdatedAt": updated,
        "latestTaskEnvelope": item,
        "recentTaskEnvelopes": recent,
        "summary": f"Latest OpenClaw workbench task {item.get('workbenchTaskId')} targets {item.get('targetBoundaryId')}.",
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "executionEnabled": False,
    }
    write_json(root / STATE_REL, new_state)
    append_jsonl(
        root / EVENTS_REL,
        {
            "eventType": "openclaw_workbench_task_envelope_recorded",
            "schemaVersion": WORKBENCH_TASK_SCHEMA_VERSION,
            "recordedAt": updated,
            "taskEnvelope": item,
            "authority": "workbench_task_evidence_only_no_execution",
        },
    )
    return new_state


def fact(fact_id: str, text: str, envelope: dict[str, Any] | None = None) -> dict[str, Any]:
    item = as_dict(envelope)
    return {
        "factId": fact_id,
        "factKind": "openclaw_workbench_task_evidence",
        "sourceRole": "controller",
        "sourceSurface": WORKBENCH_TASK_SURFACE_ID,
        "sourceRef": f"workbench_task:{coerce_text(item.get('workbenchTaskId'))}" if item else str(STATE_REL),
        "text": compact_text(text, 520),
        "freshnessClass": "latest_openclaw_workbench_task_state" if item else "missing_state",
        "confidence": 0.9 if item else 0.4,
        "answerAllowed": True,
        "authority": "evidence_only",
    }


def limitation_payload(reason: str) -> dict[str, Any]:
    payload = {
        "surfaceId": WORKBENCH_TASK_SURFACE_ID,
        "available": False,
        "freshnessClass": "missing",
        "sourceStateRefs": [str(STATE_REL), str(EVENTS_REL)],
        "summary": f"No OpenClaw workbench task envelope is available: {reason}",
        "facts": [
            fact("openclaw_workbench_task:limitation", f"No OpenClaw workbench task envelope is available: {reason}"),
            fact("openclaw_workbench_task:authority_boundary", AUTHORITY_BOUNDARY),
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
    envelope = as_dict(state.get("latestTaskEnvelope"))
    if not envelope:
        return limitation_payload("no task envelope recorded")
    payload = {
        "surfaceId": WORKBENCH_TASK_SURFACE_ID,
        "available": True,
        "freshnessClass": "latest_openclaw_workbench_task_state",
        "sourceStateRefs": [str(STATE_REL), str(EVENTS_REL)],
        "summary": compact_text(state.get("summary"), 520),
        "facts": [
            fact("openclaw_workbench_task:latest", f"Latest workbench task {envelope.get('workbenchTaskId')} targets {envelope.get('targetBoundaryId')}; execution enabled={bool(envelope.get('executionEnabled'))}.", envelope),
            fact("openclaw_workbench_task:authority_boundary", AUTHORITY_BOUNDARY, envelope),
            fact("openclaw_workbench_task:downstream_hooks", "WB-002 exposes downstream hooks for P15/P16/P17/P18/P19/P20/P21/P22/P23/P24/P25 as evidence only.", envelope),
        ],
        "latestTaskEnvelope": envelope,
        "recentTaskEnvelopes": as_list(state.get("recentTaskEnvelopes"))[:8],
        "omittedRefs": ["openclaw_workbench_task:full_event_history"],
        "claimBoundary": AUTHORITY_BOUNDARY,
        "payloadSize": {},
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WB-002 OpenClaw workbench task envelope helper")
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create")
    create.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    create.add_argument("--objective", required=True)
    create.add_argument("--operator-ref", default="")
    create.add_argument("--request-ref", default="")
    create.add_argument("--target-boundary-id", default="openclaw_workbench_task_env")
    surface = sub.add_parser("surface")
    surface.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    args = parser.parse_args(argv)
    if args.command == "create":
        envelope = build_task_envelope(
            objective=args.objective,
            operator_ref=args.operator_ref,
            request_ref=args.request_ref,
            target_boundary_id=args.target_boundary_id,
        )
        state = persist_task_envelope(Path(args.workspace), envelope)
        print(json.dumps({"status": "PASS", "taskEnvelope": envelope, "statePath": str(STATE_REL), "state": state}, ensure_ascii=True, indent=2, sort_keys=True))
    else:
        print(json.dumps(surface_payload({"workspace": args.workspace}), ensure_ascii=True, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
