#!/usr/bin/env python3
"""P19 controller-owned OperatorEvolutionContract evidence.

OperatorEvolutionContract turns structured P16/P17/P18 records and explicit
controller inputs into bounded experiment contracts. It is evidence and
handoff control only: it cannot speak, patch code, write memory/doctrine,
schedule tasks, run GitHub/browser actions, or own semantic meaning.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any

THIS_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = THIS_DIR.parents[1]

import me_anna_commit_decision
import me_anna_external_action_contract

CONTRACT_SCHEMA_VERSION = "p19.operator_evolution_contract.v1"
CONTRACT_STATE_REL = Path("brain") / "_state" / "lifecycle" / "operator-evolution-contracts-state.json"
CONTRACT_EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "operator-evolution-contracts-events.jsonl"

OPENABLE_SURFACES = {"operator_evolution_contract_surface"}

STATUS_DRAFT = "draft"
STATUS_BLOCKED_SCOPE_FORBIDDEN = "blocked_scope_forbidden"
STATUS_APPROVAL_REQUIRED = "approval_required"
STATUS_READY_FOR_EVALUATION = "ready_for_evaluation"
STATUS_READY_FOR_COMMIT_DECISION = "ready_for_commit_decision"
STATUS_READY_FOR_APPROVED_ACTION = "ready_for_approved_action"
STATUS_EXECUTED_WITH_RECEIPTS = "executed_with_receipts"
STATUS_COMPLETED = "completed"
STATUS_DEFERRED = "deferred"
STATUS_REJECTED = "rejected"

EXPERIMENT_KINDS = {
    "investigate",
    "propose_code",
    "sandbox_code_action",
    "memory_or_doctrine_proposal",
    "surface_policy_probe",
    "browser_or_external_action_probe",
    "imaginarium_seed_review",
    "defer",
}

APPROVED_STATES = {"operator_approved", "approved_for_execution", "approved"}
SANDBOX_REPO_FULL_NAME = me_anna_external_action_contract.SANDBOX_REPO_FULL_NAME
ALLOWED_BRANCH_PREFIXES = me_anna_external_action_contract.ALLOWED_BRANCH_PREFIXES
ALLOWED_WRITE_PREFIXES = me_anna_external_action_contract.ALLOWED_WRITE_PREFIXES

AUTHORITY_BOUNDARY = (
    "OperatorEvolutionContract records bounded experiment/evolution contracts "
    "only; P19 cannot execute mutation, speak, write memory/doctrine, schedule, "
    "or widen authority."
)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return str(value)


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return []


def compact_text(value: Any, limit: int = 600) -> str:
    text = " ".join(coerce_text(value).split())
    if limit <= 0 or len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip() + "..."


def dedupe_strings(values: Any, max_items: int = 24) -> list[str]:
    out: list[str] = []
    for value in as_list(values):
        text = compact_text(value, 500)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def stable_hash(value: Any, *, length: int = 16) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()[:length]


def payload_size(value: Any) -> dict[str, int]:
    text = canonical_json(value)
    return {"jsonChars": len(text), "jsonBytes": len(text.encode("utf-8"))}


def read_json(path: Path) -> dict[str, Any]:
    try:
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(canonical_json(payload) + "\n")


def resolve_workspace(value: Any = "") -> Path:
    text = coerce_text(value).strip()
    return Path(text) if text else WORKSPACE_ROOT


def load_state(workspace: Path | None = None) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    state = read_json(root / CONTRACT_STATE_REL)
    if state:
        return state
    return {
        "kind": "OperatorEvolutionContractState",
        "schemaVersion": CONTRACT_SCHEMA_VERSION,
        "available": False,
        "lastUpdatedAt": "",
        "statePath": str(CONTRACT_STATE_REL),
        "eventsPath": str(CONTRACT_EVENTS_REL),
        "latestContractIds": [],
        "contractsByKey": {},
        "recentContracts": [],
        "summary": "No operator evolution contracts have been recorded yet.",
        "authorityBoundary": AUTHORITY_BOUNDARY,
    }


def all_commit_decisions_from_state(commit_state: dict[str, Any]) -> list[dict[str, Any]]:
    by_key = as_dict(commit_state.get("decisionsByKey"))
    recent = [item for item in as_list(commit_state.get("recentDecisions")) if isinstance(item, dict)]
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for summary in recent:
        key = coerce_text(summary.get("decisionKey"))
        full = as_dict(by_key.get(key)) if key else {}
        item = full or summary
        decision_id = coerce_text(item.get("commitDecisionId"))
        if decision_id and decision_id not in seen:
            out.append(item)
            seen.add(decision_id)
    for value in by_key.values():
        item = as_dict(value)
        decision_id = coerce_text(item.get("commitDecisionId"))
        if decision_id and decision_id not in seen:
            out.append(item)
            seen.add(decision_id)
    return out


def normalize_experiment_kind(raw: Any, *, decision: dict[str, Any] | None = None) -> str:
    text = coerce_text(raw).strip().lower()
    if text in EXPERIMENT_KINDS:
        return text
    item = as_dict(decision)
    mutation_boundary = coerce_text(item.get("mutationBoundary")).lower()
    update_kind = coerce_text(item.get("candidateUpdateKind")).lower()
    target_owner = coerce_text(item.get("targetOwner")).lower()
    if "external_action" in mutation_boundary or "github" in update_kind or "sandbox" in update_kind:
        return "sandbox_code_action"
    if "browser" in mutation_boundary or "external_action" in target_owner:
        return "browser_or_external_action_probe"
    if "memory" in update_kind or "doctrine" in update_kind or "write" in mutation_boundary:
        return "memory_or_doctrine_proposal"
    if "surface" in update_kind or "surface" in target_owner:
        return "surface_policy_probe"
    if "imaginarium" in update_kind or "dream" in update_kind:
        return "imaginarium_seed_review"
    return "investigate"


def normalize_target_refs(target_refs: Any) -> dict[str, Any]:
    refs = as_dict(target_refs).copy()
    if "repo" in refs:
        refs["repo"] = coerce_text(refs.get("repo")).strip()
    if "branch" in refs:
        refs["branch"] = coerce_text(refs.get("branch")).strip()
    refs["paths"] = dedupe_strings(refs.get("paths"), max_items=16)
    refs["surfaces"] = dedupe_strings(refs.get("surfaces"), max_items=16)
    refs["owners"] = dedupe_strings(refs.get("owners"), max_items=16)
    refs["sourceRefs"] = dedupe_strings(refs.get("sourceRefs"), max_items=24)
    return refs


def sandbox_policy_failure(experiment_kind: str, target_refs: dict[str, Any], allowed_actions: list[str]) -> str:
    if experiment_kind not in {"sandbox_code_action", "browser_or_external_action_probe"}:
        return ""
    repo = coerce_text(target_refs.get("repo") or SANDBOX_REPO_FULL_NAME).strip()
    if repo and repo != SANDBOX_REPO_FULL_NAME:
        return f"target repo {repo} is outside sandbox scope {SANDBOX_REPO_FULL_NAME}"
    branch = coerce_text(target_refs.get("branch")).replace("\\", "/").strip()
    if branch:
        if not any(branch.startswith(prefix) for prefix in ALLOWED_BRANCH_PREFIXES):
            return f"branch {branch} is outside allowed prefixes {', '.join(ALLOWED_BRANCH_PREFIXES)}"
        if branch.startswith("/") or branch.endswith("/") or ".." in branch or " " in branch:
            return "branch name violates sandbox safety constraints"
    for path in dedupe_strings(target_refs.get("paths"), max_items=32):
        normalized = path.replace("\\", "/").lstrip("/")
        if not any(normalized.startswith(prefix) for prefix in ALLOWED_WRITE_PREFIXES):
            return f"path {normalized} is outside allowed sandbox write prefixes"
        if normalized.startswith(".github/") or "/.github/" in normalized or ".." in normalized or normalized.endswith("/"):
            return f"path {normalized} violates sandbox safety constraints"
    forbidden_action_tokens = {"delete", "force", "merge", "settings", "billing", "invite", "permission", "secret"}
    for action in allowed_actions:
        lowered = action.lower()
        if any(token in lowered for token in forbidden_action_tokens):
            return f"action {action} is forbidden in P19 sandbox contract scope"
    return ""


def default_allowed_actions(experiment_kind: str) -> list[str]:
    if experiment_kind == "sandbox_code_action":
        return ["external_action_contract_handoff"]
    if experiment_kind == "browser_or_external_action_probe":
        return ["external_action_contract_handoff", "browser_evidence_review"]
    if experiment_kind == "memory_or_doctrine_proposal":
        return ["evaluate", "ask_operator", "propose_memory_or_doctrine_write"]
    if experiment_kind == "surface_policy_probe":
        return ["evaluate", "open_compact_surface", "propose_surface_repair"]
    if experiment_kind == "imaginarium_seed_review":
        return ["discard", "keep_internal", "ask_operator", "evaluate", "propose_only"]
    if experiment_kind == "defer":
        return ["defer"]
    return ["investigate", "evaluate", "propose_only", "ask_operator"]


def default_forbidden_actions(experiment_kind: str, inherited: Any = None) -> list[str]:
    base = [
        "no_prompt_word_semantic_ownership",
        "no_direct_mutation_by_P19",
        "no_direct_gh_or_browser_execution_by_P19",
        "no_memory_or_doctrine_write_by_P19",
        "no_final_speech_ownership_by_P19",
        "no_non_sandbox_repo_mutation",
        "no_production_account_action",
        "no_secret_or_credential_capture",
    ]
    if experiment_kind in {"sandbox_code_action", "browser_or_external_action_probe"}:
        base.extend(
            [
                "no_repo_deletion",
                "no_pr_merge",
                "no_force_push",
                "no_github_workflow_mutation",
                "no_settings_or_permission_mutation",
            ]
        )
    base.extend(dedupe_strings(inherited, max_items=16))
    return dedupe_strings(base, max_items=32)


def status_for_contract(
    *,
    experiment_kind: str,
    approval_state: str,
    p17_refs: list[str],
    p18_refs: list[str],
    external_action_refs: list[str],
    outcome_refs: list[str],
    policy_failure: str,
    decision: str = "",
    p17_status: str = "",
) -> str:
    if policy_failure:
        return STATUS_BLOCKED_SCOPE_FORBIDDEN
    if experiment_kind == "defer" or decision == me_anna_commit_decision.DECISION_DEFERRED_NEEDS_MORE_PROOF:
        return STATUS_DEFERRED
    if decision in {
        me_anna_commit_decision.DECISION_REJECTED_NO_CHANGE,
        me_anna_commit_decision.DECISION_RESOLVED_BY_LATER_EVIDENCE,
    }:
        return STATUS_COMPLETED if decision == me_anna_commit_decision.DECISION_RESOLVED_BY_LATER_EVIDENCE else STATUS_REJECTED
    if experiment_kind in {"sandbox_code_action", "browser_or_external_action_probe"}:
        if approval_state not in APPROVED_STATES:
            return STATUS_APPROVAL_REQUIRED
        if p18_refs:
            return STATUS_EXECUTED_WITH_RECEIPTS if outcome_refs else STATUS_READY_FOR_APPROVED_ACTION
    if not p17_refs and p17_status not in {"proof_passed", "proof_failed"}:
        return STATUS_READY_FOR_EVALUATION
    if not p18_refs:
        return STATUS_READY_FOR_COMMIT_DECISION
    return STATUS_DRAFT


def contract_key(
    *,
    hypothesis: str,
    experiment_kind: str,
    source_proposal_refs: list[str],
    p18_refs: list[str],
    target_refs: dict[str, Any],
) -> str:
    return stable_hash(
        {
            "hypothesis": hypothesis,
            "experimentKind": experiment_kind,
            "sourceProposalRefs": source_proposal_refs,
            "p18Refs": p18_refs,
            "targetRefs": target_refs,
        },
        length=20,
    )


def build_contract(
    *,
    existing: dict[str, Any] | None = None,
    operator_request_refs: Any = None,
    hypothesis: Any = "",
    experiment_kind: Any = "",
    target_refs: Any = None,
    source_proposal_refs: Any = None,
    evaluation_plan_refs: Any = None,
    commit_decision_refs: Any = None,
    external_action_refs: Any = None,
    outcome_refs: Any = None,
    approval_state: Any = "missing",
    rollback_plan: Any = "",
    allowed_actions: Any = None,
    forbidden_actions: Any = None,
    source_refs: Any = None,
    decision: str = "",
    p17_status: str = "",
    created_at: str | None = None,
) -> dict[str, Any]:
    prior = as_dict(existing)
    compiled = created_at or now_iso()
    kind = normalize_experiment_kind(experiment_kind)
    target = normalize_target_refs(target_refs)
    hypothesis_text = compact_text(hypothesis or "bounded experiment/evolution contract", 1600)
    proposal_refs = dedupe_strings(source_proposal_refs, max_items=12)
    p17_refs = dedupe_strings(evaluation_plan_refs, max_items=12)
    p18_refs = dedupe_strings(commit_decision_refs, max_items=12)
    action_refs = dedupe_strings(external_action_refs, max_items=12)
    outcomes = dedupe_strings(outcome_refs, max_items=12)
    allowed = dedupe_strings(allowed_actions, max_items=16) or default_allowed_actions(kind)
    inherited_forbidden = dedupe_strings(forbidden_actions, max_items=24)
    forbidden = default_forbidden_actions(kind, inherited_forbidden)
    policy_failure = sandbox_policy_failure(kind, target, allowed)
    approval = coerce_text(approval_state) or "missing"
    key = contract_key(
        hypothesis=hypothesis_text,
        experiment_kind=kind,
        source_proposal_refs=proposal_refs,
        p18_refs=p18_refs,
        target_refs=target,
    )
    status = status_for_contract(
        experiment_kind=kind,
        approval_state=approval,
        p17_refs=p17_refs,
        p18_refs=p18_refs,
        external_action_refs=action_refs,
        outcome_refs=outcomes,
        policy_failure=policy_failure,
        decision=decision,
        p17_status=p17_status,
    )
    contract = {
        "kind": "OperatorEvolutionContract",
        "schemaVersion": CONTRACT_SCHEMA_VERSION,
        "contractId": coerce_text(prior.get("contractId")) or "opev-" + key[:16],
        "contractKey": key,
        "createdAt": coerce_text(prior.get("createdAt")) or compiled,
        "lastUpdatedAt": compiled,
        "operatorRequestRefs": dedupe_strings(operator_request_refs, max_items=12),
        "hypothesis": hypothesis_text,
        "experimentKind": kind,
        "targetRefs": target,
        "allowedActions": allowed,
        "forbiddenActions": forbidden,
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "approvalState": approval,
        "sourceProposalRefs": proposal_refs,
        "evaluationPlanRefs": p17_refs,
        "commitDecisionRefs": p18_refs,
        "externalActionRefs": action_refs,
        "rollbackPlan": compact_text(rollback_plan or "rollback_or_compensation_must_be_defined_by_P18_before_mutation", 700),
        "outcomeRefs": outcomes,
        "status": status,
        "blockedReason": policy_failure,
        "decisionOutcome": decision,
        "sourceRefs": dedupe_strings(source_refs, max_items=16),
        "summary": compact_text(f"{kind} contract {status}: {hypothesis_text}", 700),
        "authority": {
            "role": "operator_evolution_contract_evidence_only",
            "maySpeak": False,
            "mayMutate": False,
            "mayExecuteExternalAction": False,
            "handoffOnly": True,
            "finalCommitOwner": "Main/CTL via P18/P18-002 gates",
        },
        "futureBacktraceSlots": {
            "p20Imaginarium": {
                "safeDispositions": ["discard", "keep_internal", "ask_operator", "propose_memory", "propose_doctrine", "propose_code", "propose_action", "defer"],
                "ideaMayCommit": False,
            },
            "p21TemporalPrior": {
                "recurrenceKey": key,
                "salience": "bounded_operator_experiment",
                "pressure": "advisory_only",
                "outcomeRefs": outcomes,
            },
            "p21Cfc": {
                "recurrenceKey": key,
                "salience": "bounded_operator_experiment",
                "pressure": "advisory_only",
                "outcomeRefs": outcomes,
            },
            "p22Hermes": {
                "donorOrSkillRefs": dedupe_strings(target.get("sourceRefs"), max_items=8),
                "requiresP18ApprovalAndRollback": True,
            },
            "p23DreamerLite": {
                "stateActionOutcomeTupleRefs": outcomes,
                "experimentKind": kind,
            },
            "p24DreamerV3": {
                "collectsExperienceOnly": True,
                "activatesLearnedWorldModel": False,
            },
        },
    }
    contract["contractHash"] = stable_hash(
        {key: value for key, value in contract.items() if key not in {"lastUpdatedAt", "contractHash"}},
        length=32,
    )
    return contract


def build_contract_from_commit_decision(decision: dict[str, Any], *, existing: dict[str, Any] | None = None, created_at: str | None = None) -> dict[str, Any]:
    slots = as_dict(as_dict(decision.get("futureBacktraceSlots")).get("operatorEvolutionContract"))
    experiment_kind = normalize_experiment_kind("", decision=decision)
    target_refs = {
        "owners": [coerce_text(decision.get("targetOwner"))],
        "surfaces": [coerce_text(decision.get("targetSurface"))],
        "sourceRefs": dedupe_strings(decision.get("sourceRefs"), max_items=12),
    }
    return build_contract(
        existing=existing,
        operator_request_refs=slots.get("operatorRequestRefs"),
        hypothesis=slots.get("experimentHypothesis")
        or f"Evaluate candidate {decision.get('sourceProposalId')} with P18 decision {decision.get('decision')}.",
        experiment_kind=experiment_kind,
        target_refs=target_refs,
        source_proposal_refs=[coerce_text(decision.get("sourceProposalId"))],
        evaluation_plan_refs=[coerce_text(decision.get("sourceEvaluationPlanId"))],
        commit_decision_refs=[coerce_text(decision.get("commitDecisionId"))],
        approval_state=decision.get("operatorApprovalState"),
        rollback_plan=decision.get("rollbackPlan"),
        forbidden_actions=decision.get("forbiddenActions"),
        source_refs=[f"commit_decision:{coerce_text(decision.get('commitDecisionId'))}"],
        decision=coerce_text(decision.get("decision")),
        p17_status=coerce_text(decision.get("proofStatus")),
        created_at=created_at,
    )


def contract_summary(contract: dict[str, Any]) -> dict[str, Any]:
    return {
        "contractId": coerce_text(contract.get("contractId")),
        "contractKey": coerce_text(contract.get("contractKey")),
        "hypothesis": compact_text(contract.get("hypothesis"), 240),
        "experimentKind": coerce_text(contract.get("experimentKind")),
        "status": coerce_text(contract.get("status")),
        "approvalState": coerce_text(contract.get("approvalState")),
        "targetRefs": normalize_target_refs(contract.get("targetRefs")),
        "lastUpdatedAt": coerce_text(contract.get("lastUpdatedAt")),
    }


def summarize_contracts(contracts: list[dict[str, Any]]) -> str:
    if not contracts:
        return "No operator evolution contracts were compiled."
    parts = [
        f"{item.get('contractId')} {item.get('status')} {item.get('experimentKind')}"
        for item in contracts[:8]
    ]
    return compact_text("; ".join(parts), 700)


def compile_contracts_from_commit_decisions(
    workspace: Path | None = None,
    *,
    commit_state: dict[str, Any] | None = None,
    compiled_at: str | None = None,
) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    decisions_state = as_dict(commit_state) if isinstance(commit_state, dict) else me_anna_commit_decision.load_state(root)
    decisions = all_commit_decisions_from_state(decisions_state)
    if not decisions:
        return {
            "status": "SKIP",
            "reason": "no_commit_decisions",
            "contracts": [],
            "statePath": str(CONTRACT_STATE_REL),
            "eventsPath": str(CONTRACT_EVENTS_REL),
            "authority": "evidence_only",
        }
    compiled = compiled_at or now_iso()
    state = load_state(root)
    by_key = as_dict(state.get("contractsByKey"))
    contracts: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    for decision in decisions:
        slots = as_dict(as_dict(decision.get("futureBacktraceSlots")).get("operatorEvolutionContract"))
        if not slots and not coerce_text(decision.get("sourceProposalId")):
            continue
        key_probe = contract_key(
            hypothesis=compact_text(
                slots.get("experimentHypothesis")
                or f"Evaluate candidate {decision.get('sourceProposalId')} with P18 decision {decision.get('decision')}.",
                360,
            ),
            experiment_kind=normalize_experiment_kind("", decision=decision),
            source_proposal_refs=[coerce_text(decision.get("sourceProposalId"))],
            p18_refs=[coerce_text(decision.get("commitDecisionId"))],
            target_refs=normalize_target_refs(
                {
                    "owners": [coerce_text(decision.get("targetOwner"))],
                    "surfaces": [coerce_text(decision.get("targetSurface"))],
                    "sourceRefs": dedupe_strings(decision.get("sourceRefs"), max_items=12),
                }
            ),
        )
        previous = as_dict(by_key.get(key_probe))
        contract = build_contract_from_commit_decision(decision, existing=previous, created_at=compiled)
        previous_hash = coerce_text(previous.get("contractHash"))
        by_key[coerce_text(contract.get("contractKey"))] = contract
        contracts.append(contract)
        if previous_hash != coerce_text(contract.get("contractHash")):
            events.append(
                {
                    "eventType": "operator_evolution_contract_recorded",
                    "schemaVersion": CONTRACT_SCHEMA_VERSION,
                    "recordedAt": compiled,
                    "contract": contract,
                }
            )
    current_keys = {coerce_text(item.get("contractKey")) for item in contracts}
    recent = [
        item
        for item in as_list(state.get("recentContracts"))
        if isinstance(item, dict) and coerce_text(item.get("contractKey")) not in current_keys
    ]
    recent = [contract_summary(item) for item in contracts] + recent
    new_state = {
        "kind": "OperatorEvolutionContractState",
        "schemaVersion": CONTRACT_SCHEMA_VERSION,
        "available": bool(contracts or by_key),
        "lastUpdatedAt": compiled,
        "statePath": str(CONTRACT_STATE_REL),
        "eventsPath": str(CONTRACT_EVENTS_REL),
        "latestContractIds": [coerce_text(item.get("contractId")) for item in contracts],
        "contractsByKey": by_key,
        "recentContracts": recent[:40],
        "summary": summarize_contracts(contracts),
        "authorityBoundary": AUTHORITY_BOUNDARY,
    }
    write_json(root / CONTRACT_STATE_REL, new_state)
    for event in events:
        append_jsonl(root / CONTRACT_EVENTS_REL, event)
    return {
        "status": "PASS",
        "compiledAt": compiled,
        "contractCount": len(contracts),
        "eventCount": len(events),
        "contracts": [contract_summary(item) for item in contracts],
        "statePath": str(CONTRACT_STATE_REL),
        "eventsPath": str(CONTRACT_EVENTS_REL),
        "authority": "evidence_only",
    }


def create_contract(
    workspace: Path,
    *,
    operator_request_refs: Any = None,
    hypothesis: str,
    experiment_kind: str = "investigate",
    target_refs: dict[str, Any] | None = None,
    approval_state: str = "missing",
    source_proposal_refs: Any = None,
    evaluation_plan_refs: Any = None,
    commit_decision_refs: Any = None,
    rollback_plan: str = "",
    allowed_actions: Any = None,
    forbidden_actions: Any = None,
    source_refs: Any = None,
) -> dict[str, Any]:
    root = Path(workspace)
    state = load_state(root)
    by_key = as_dict(state.get("contractsByKey"))
    temp = build_contract(
        operator_request_refs=operator_request_refs,
        hypothesis=hypothesis,
        experiment_kind=experiment_kind,
        target_refs=target_refs or {},
        source_proposal_refs=source_proposal_refs,
        evaluation_plan_refs=evaluation_plan_refs,
        commit_decision_refs=commit_decision_refs,
        approval_state=approval_state,
        rollback_plan=rollback_plan,
        allowed_actions=allowed_actions,
        forbidden_actions=forbidden_actions,
        source_refs=source_refs,
    )
    key = coerce_text(temp.get("contractKey"))
    contract = build_contract(
        existing=as_dict(by_key.get(key)),
        operator_request_refs=operator_request_refs,
        hypothesis=hypothesis,
        experiment_kind=experiment_kind,
        target_refs=target_refs or {},
        source_proposal_refs=source_proposal_refs,
        evaluation_plan_refs=evaluation_plan_refs,
        commit_decision_refs=commit_decision_refs,
        approval_state=approval_state,
        rollback_plan=rollback_plan,
        allowed_actions=allowed_actions,
        forbidden_actions=forbidden_actions,
        source_refs=source_refs,
    )
    by_key[key] = contract
    recent = [contract_summary(contract)] + [
        item
        for item in as_list(state.get("recentContracts"))
        if isinstance(item, dict) and coerce_text(item.get("contractKey")) != key
    ]
    new_state = {
        "kind": "OperatorEvolutionContractState",
        "schemaVersion": CONTRACT_SCHEMA_VERSION,
        "available": True,
        "lastUpdatedAt": coerce_text(contract.get("lastUpdatedAt")),
        "statePath": str(CONTRACT_STATE_REL),
        "eventsPath": str(CONTRACT_EVENTS_REL),
        "latestContractIds": [coerce_text(contract.get("contractId"))],
        "contractsByKey": by_key,
        "recentContracts": recent[:40],
        "summary": summarize_contracts([contract]),
        "authorityBoundary": AUTHORITY_BOUNDARY,
    }
    write_json(root / CONTRACT_STATE_REL, new_state)
    append_jsonl(
        root / CONTRACT_EVENTS_REL,
        {
            "eventType": "operator_evolution_contract_recorded",
            "schemaVersion": CONTRACT_SCHEMA_VERSION,
            "recordedAt": coerce_text(contract.get("lastUpdatedAt")),
            "contract": contract,
        },
    )
    return contract


def create_contract_from_turn_understanding(
    workspace: Path,
    turn_contract: dict[str, Any],
    *,
    turn_id: str = "",
    source_ref: str = "",
) -> dict[str, Any]:
    """Persist a P19 draft from a structured Main/CTL turn contract.

    This deliberately consumes the controller's semantic family and answer seed
    fields. It does not inspect raw prompt words to decide ownership.
    """
    item = as_dict(turn_contract)
    if coerce_text(item.get("semanticFamily")) not in {"operator_evolution_contract_planning", "bounded_contract_drafting"}:
        return {"status": "SKIP", "reason": "not_operator_evolution_contract_planning", "authority": "evidence_only"}
    seed = as_dict(item.get("answerSeed"))
    subject = compact_text(seed.get("requiredSubject"), 700)
    must_stay_about = compact_text(seed.get("mustStayAbout"), 900)
    candidate_answer = compact_text(seed.get("candidateVisibleAnswer"), 1500)
    hypothesis_parts = [part for part in (subject, must_stay_about, candidate_answer) if part]
    hypothesis = " / ".join(hypothesis_parts) or compact_text(item.get("summary") or "Operator evolution contract draft.", 360)
    target_refs = {
        "owners": [coerce_text(item.get("primaryDomain")) or "main_ctl"],
        "surfaces": [coerce_text(seed.get("requiredSurfaceId"))],
        "sourceRefs": [
            source_ref or (f"turn_understanding_contract:{coerce_text(item.get('contractId'))}" if coerce_text(item.get("contractId")) else ""),
            f"turn_state:{turn_id}" if turn_id else "",
        ],
    }
    contract = create_contract(
        workspace,
        operator_request_refs=[
            f"turn:{turn_id}" if turn_id else "",
            f"turn_understanding_contract:{coerce_text(item.get('contractId'))}" if coerce_text(item.get("contractId")) else "",
        ],
        hypothesis=hypothesis,
        experiment_kind="investigate",
        target_refs=target_refs,
        approval_state=coerce_text(as_dict(item.get("authorityBoundary")).get("approvalGateState")) or "none",
        allowed_actions=["investigate", "evaluate", "propose_only", "ask_operator"],
        forbidden_actions=as_list(seed.get("forbiddenDriftClasses")),
        source_refs=target_refs["sourceRefs"],
    )
    return {
        "status": "PASS",
        "contract": contract_summary(contract),
        "contractId": coerce_text(contract.get("contractId")),
        "statePath": str(CONTRACT_STATE_REL),
        "eventsPath": str(CONTRACT_EVENTS_REL),
        "authority": "evidence_only",
        "summary": "Structured Main/CTL operator-evolution planning contract persisted as a bounded P19 draft.",
    }


def contract_by_id(state: dict[str, Any], contract_id: str) -> dict[str, Any]:
    wanted = coerce_text(contract_id)
    for contract in as_dict(state.get("contractsByKey")).values():
        item = as_dict(contract)
        if coerce_text(item.get("contractId")) == wanted:
            return item
    return {}


def create_external_action_handoff(
    workspace: Path,
    *,
    contract_id: str,
    action_kind: str,
    target: str = SANDBOX_REPO_FULL_NAME,
    action_details: dict[str, Any] | None = None,
    intended_effect: str = "",
    operator_approval_ref: str = "",
) -> dict[str, Any]:
    root = Path(workspace)
    state = load_state(root)
    contract = contract_by_id(state, contract_id)
    if not contract:
        return {
            "status": "BLOCKED",
            "reason": "operator_evolution_contract_not_found",
            "authority": "handoff_only",
        }
    if coerce_text(contract.get("status")) != STATUS_READY_FOR_APPROVED_ACTION:
        return {
            "status": "BLOCKED",
            "reason": f"contract_status_{coerce_text(contract.get('status'))}_not_ready_for_approved_action",
            "contractId": contract_id,
            "authority": "handoff_only",
        }
    if coerce_text(contract.get("approvalState")) not in APPROVED_STATES:
        return {
            "status": "BLOCKED",
            "reason": "operator_approval_missing",
            "contractId": contract_id,
            "authority": "handoff_only",
        }
    p18_ref = coerce_text(as_list(contract.get("commitDecisionRefs"))[0] if as_list(contract.get("commitDecisionRefs")) else "")
    action = me_anna_external_action_contract.create_contract(
        root,
        action_kind=action_kind,
        target=target,
        intended_effect=intended_effect or coerce_text(contract.get("hypothesis")),
        action_details=action_details or {},
        approval_state="operator_approved",
        operator_approval_ref=operator_approval_ref,
        p18_decision_ref=p18_ref,
        source_ref=f"operator_evolution_contract:{contract_id}",
    )
    action_id = coerce_text(action.get("actionId"))
    updated = dict(contract)
    refs = dedupe_strings(updated.get("externalActionRefs") + [f"external_action:{action_id}"] if isinstance(updated.get("externalActionRefs"), list) else [f"external_action:{action_id}"], max_items=12)
    updated["externalActionRefs"] = refs
    updated["lastUpdatedAt"] = now_iso()
    updated["summary"] = compact_text(f"P19 created P18 external action handoff {action_id}; no execution by P19.", 700)
    updated["contractHash"] = stable_hash({key: value for key, value in updated.items() if key not in {"lastUpdatedAt", "contractHash"}}, length=32)
    by_key = as_dict(state.get("contractsByKey"))
    by_key[coerce_text(updated.get("contractKey"))] = updated
    recent = [contract_summary(updated)] + [
        item
        for item in as_list(state.get("recentContracts"))
        if isinstance(item, dict) and coerce_text(item.get("contractKey")) != coerce_text(updated.get("contractKey"))
    ]
    new_state = dict(state)
    new_state.update(
        {
            "available": True,
            "lastUpdatedAt": coerce_text(updated.get("lastUpdatedAt")),
            "latestContractIds": [coerce_text(updated.get("contractId"))],
            "contractsByKey": by_key,
            "recentContracts": recent[:40],
            "summary": summarize_contracts([updated]),
        }
    )
    write_json(root / CONTRACT_STATE_REL, new_state)
    append_jsonl(
        root / CONTRACT_EVENTS_REL,
        {
            "eventType": "operator_evolution_external_action_handoff_recorded",
            "schemaVersion": CONTRACT_SCHEMA_VERSION,
            "recordedAt": coerce_text(updated.get("lastUpdatedAt")),
            "contractId": contract_id,
            "externalActionRef": f"external_action:{action_id}",
            "authority": "handoff_only",
        },
    )
    return {
        "status": "PASS",
        "contractId": contract_id,
        "externalActionId": action_id,
        "externalActionRef": f"external_action:{action_id}",
        "authority": "handoff_only",
        "summary": "P19 created a P18/P18-002 external action contract handoff and did not execute it.",
    }


def latest_contract(state: dict[str, Any]) -> dict[str, Any]:
    for contract_id in as_list(state.get("latestContractIds")):
        item = contract_by_id(state, coerce_text(contract_id))
        if item:
            return item
    recent = as_list(state.get("recentContracts"))
    if recent:
        key = coerce_text(as_dict(recent[0]).get("contractKey"))
        return as_dict(as_dict(state.get("contractsByKey")).get(key))
    return {}


def fact(fact_id: str, kind: str, text: str, contract: dict[str, Any] | None = None, *, confidence: float = 1.0) -> dict[str, Any]:
    item = as_dict(contract)
    return {
        "factId": fact_id,
        "factKind": kind,
        "sourceRole": "controller",
        "sourceSurface": "operator_evolution_contract_surface",
        "sourceRef": f"operator_evolution_contract:{coerce_text(item.get('contractId'))}" if item else str(CONTRACT_STATE_REL),
        "text": compact_text(text, 760),
        "freshnessClass": "latest_operator_evolution_contract_state",
        "confidence": confidence,
        "answerAllowed": True,
    }


def limitation_payload(reason: str) -> dict[str, Any]:
    payload = {
        "surfaceId": "operator_evolution_contract_surface",
        "available": False,
        "freshnessClass": "missing",
        "sourceStateRefs": [str(CONTRACT_STATE_REL), str(CONTRACT_EVENTS_REL)],
        "summary": f"No compact operator evolution contracts are available: {reason}",
        "facts": [
            {
                "factId": "operator_evolution_contract:limitation",
                "factKind": "surface_limitation",
                "sourceRole": "controller",
                "sourceSurface": "operator_evolution_contract_surface",
                "sourceRef": str(CONTRACT_STATE_REL),
                "text": f"No compact operator evolution contracts are available: {reason}",
                "freshnessClass": "missing",
                "confidence": 1.0,
                "answerAllowed": True,
            }
        ],
        "omittedRefs": [],
        "claimBoundary": AUTHORITY_BOUNDARY,
        "payloadSize": {},
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


def surface_payload(base_deck: dict[str, Any] | None = None, request: dict[str, Any] | None = None) -> dict[str, Any]:
    base = base_deck if isinstance(base_deck, dict) else {}
    workspace = resolve_workspace(as_dict(base.get("sourceCatalog")).get("workspace") or base.get("workspaceRoot") or base.get("workspace"))
    state = load_state(workspace)
    if not bool(state.get("available")):
        return limitation_payload("operator-evolution-contract state is unavailable")
    contract = latest_contract(state)
    if not contract:
        return limitation_payload("operator-evolution-contract state has no contracts")
    recent_summaries = [
        f"{item.get('contractId')} {item.get('status')} {item.get('experimentKind')}"
        for item in as_list(state.get("recentContracts"))[:8]
        if isinstance(item, dict)
    ]
    facts = [
        fact(
            "operator_evolution_contract:latest",
            "operator_evolution_latest",
            f"Latest operator evolution contract {contract.get('contractId')} is {contract.get('status')} for {contract.get('experimentKind')}: {contract.get('hypothesis')}.",
            contract,
        ),
        fact(
            "operator_evolution_contract:authority_boundary",
            "operator_evolution_authority",
            AUTHORITY_BOUNDARY,
            contract,
        ),
        fact(
            "operator_evolution_contract:approval_state",
            "operator_evolution_approval",
            f"approvalState={contract.get('approvalState')}; status={contract.get('status')}; blockedReason={contract.get('blockedReason') or 'none'}.",
            contract,
        ),
        fact(
            "operator_evolution_contract:allowed_forbidden",
            "operator_evolution_allowed_forbidden",
            f"allowedActions={', '.join(dedupe_strings(contract.get('allowedActions'), max_items=10))}; forbiddenActions={', '.join(dedupe_strings(contract.get('forbiddenActions'), max_items=12))}.",
            contract,
        ),
        fact(
            "operator_evolution_contract:runner_boundary",
            "operator_evolution_runner_boundary",
            "P19 may create a handoff contract for P18/P18-002 but cannot execute the action itself.",
            contract,
        ),
    ]
    if as_list(contract.get("externalActionRefs")):
        facts.append(
            fact(
                "operator_evolution_contract:external_action_handoff",
                "operator_evolution_external_action_handoff",
                f"externalActionRefs={', '.join(dedupe_strings(contract.get('externalActionRefs'), max_items=8))}.",
                contract,
            )
        )
    payload = {
        "surfaceId": "operator_evolution_contract_surface",
        "available": True,
        "freshnessClass": "latest_operator_evolution_contract_state",
        "sourceStateRefs": [str(CONTRACT_STATE_REL), str(CONTRACT_EVENTS_REL)],
        "summary": compact_text(state.get("summary") or facts[0].get("text"), 760),
        "facts": facts,
        "contractSummaries": recent_summaries,
        "omittedRefs": [
            "operator_evolution_contract:raw_operator_prompts",
            "operator_evolution_contract:raw_traces",
            "operator_evolution_contract:raw_external_action_payloads",
            "operator_evolution_contract:events_jsonl",
        ],
        "claimBoundary": AUTHORITY_BOUNDARY,
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


def target_refs_from_args(args: argparse.Namespace) -> dict[str, Any]:
    paths = [item for item in as_list(getattr(args, "target_paths", [])) if item]
    return {
        "repo": getattr(args, "target_repo", ""),
        "branch": getattr(args, "target_branch", ""),
        "paths": paths,
        "owners": [getattr(args, "target_owner", "")],
        "surfaces": [getattr(args, "target_surface", "")],
        "sourceRefs": [item for item in as_list(getattr(args, "source_refs", [])) if item],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ME-ANNA P19 OperatorEvolutionContract helper")
    sub = parser.add_subparsers(dest="command", required=True)
    compile_cmd = sub.add_parser("compile")
    compile_cmd.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    create_cmd = sub.add_parser("create")
    create_cmd.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    create_cmd.add_argument("--hypothesis", required=True)
    create_cmd.add_argument("--experiment-kind", default="investigate", choices=sorted(EXPERIMENT_KINDS))
    create_cmd.add_argument("--approval-state", default="missing")
    create_cmd.add_argument("--operator-request-ref", action="append", default=[])
    create_cmd.add_argument("--source-proposal-ref", action="append", default=[])
    create_cmd.add_argument("--evaluation-plan-ref", action="append", default=[])
    create_cmd.add_argument("--commit-decision-ref", action="append", default=[])
    create_cmd.add_argument("--target-repo", default="")
    create_cmd.add_argument("--target-branch", default="")
    create_cmd.add_argument("--target-paths", action="append", default=[])
    create_cmd.add_argument("--target-owner", default="")
    create_cmd.add_argument("--target-surface", default="")
    create_cmd.add_argument("--source-refs", action="append", default=[])
    create_cmd.add_argument("--rollback-plan", default="")
    handoff_cmd = sub.add_parser("handoff")
    handoff_cmd.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    handoff_cmd.add_argument("--contract-id", required=True)
    handoff_cmd.add_argument("--action-kind", required=True, choices=sorted(me_anna_external_action_contract.ALLOWED_ACTION_KINDS))
    handoff_cmd.add_argument("--target", default=SANDBOX_REPO_FULL_NAME)
    handoff_cmd.add_argument("--operator-approval-ref", default="")
    surface_cmd = sub.add_parser("surface")
    surface_cmd.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    args = parser.parse_args(argv)
    workspace = resolve_workspace(getattr(args, "workspace", ""))
    if args.command == "compile":
        result = compile_contracts_from_commit_decisions(workspace)
    elif args.command == "create":
        result = create_contract(
            workspace,
            operator_request_refs=args.operator_request_ref,
            hypothesis=args.hypothesis,
            experiment_kind=args.experiment_kind,
            target_refs=target_refs_from_args(args),
            approval_state=args.approval_state,
            source_proposal_refs=args.source_proposal_ref,
            evaluation_plan_refs=args.evaluation_plan_ref,
            commit_decision_refs=args.commit_decision_ref,
            rollback_plan=args.rollback_plan,
            source_refs=args.source_refs,
        )
    elif args.command == "handoff":
        result = create_external_action_handoff(
            workspace,
            contract_id=args.contract_id,
            action_kind=args.action_kind,
            target=args.target,
            operator_approval_ref=args.operator_approval_ref,
        )
    else:
        result = surface_payload({"sourceCatalog": {"workspace": str(workspace)}})
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


__all__ = [
    "CONTRACT_SCHEMA_VERSION",
    "CONTRACT_STATE_REL",
    "CONTRACT_EVENTS_REL",
    "OPENABLE_SURFACES",
    "build_contract",
    "build_contract_from_commit_decision",
    "compile_contracts_from_commit_decisions",
    "create_contract",
    "create_contract_from_turn_understanding",
    "create_external_action_handoff",
    "surface_payload",
    "load_state",
]


if __name__ == "__main__":
    raise SystemExit(main())
