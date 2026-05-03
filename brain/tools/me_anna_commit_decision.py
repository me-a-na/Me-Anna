#!/usr/bin/env python3
"""P18 controller-owned CommitDecision / rollback evidence.

This module consumes P17 EvaluationPlan evidence and records a compact decision
about candidate disposition. It does not patch code, route meaning, write
durable truth, schedule actions, restart services, or perform browser/account
mutation.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import hashlib
import json

import me_anna_evaluation_plan
import me_anna_proposal_compiler


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
COMMIT_SCHEMA_VERSION = "p18.commit_decision.v1"
COMMIT_STATE_REL = Path("brain") / "_state" / "lifecycle" / "commit-decisions-state.json"
COMMIT_EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "commit-decisions-events.jsonl"

OPENABLE_SURFACES = {"commit_decision_surface"}

DECISION_RESOLVED_BY_LATER_EVIDENCE = "resolved_by_later_evidence"
DECISION_REJECTED_NO_CHANGE = "rejected_no_change"
DECISION_DEFERRED_NEEDS_MORE_PROOF = "deferred_needs_more_proof"
DECISION_BLOCKED_REQUIRES_OPERATOR_APPROVAL = "blocked_requires_operator_approval"
DECISION_APPROVED_FOR_PATCH_PREPARATION = "approved_for_patch_preparation"
DECISION_APPROVED_FOR_CONTROLLER_WRITE = "approved_for_controller_write"
DECISION_APPROVED_FOR_EXTERNAL_ACTION_CONTRACT = "approved_for_external_action_contract"
DECISION_ROLLBACK_REQUIRED = "rollback_required"
DECISION_ROLLED_BACK = "rolled_back"

STATUS_PLANNED = "planned"
STATUS_BLOCKED_MISSING_PROOF = "blocked_missing_proof"
STATUS_BLOCKED_REQUIRES_APPROVAL = "blocked_requires_approval"
STATUS_DECISION_RECORDED = "decision_recorded"
STATUS_READY_FOR_NEXT_PHASE = "ready_for_next_phase"
STATUS_ROLLBACK_PENDING = "rollback_pending"
STATUS_ROLLBACK_RECORDED = "rollback_recorded"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def compact_text(value: Any, max_chars: int = 420) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max(0, max_chars - 12)].rstrip() + " [omitted]"


def dedupe_strings(values: Any, *, max_items: int = 24) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in values if isinstance(values, list) else []:
        if isinstance(raw, dict):
            text = coerce_text(
                raw.get("id")
                or raw.get("ref")
                or raw.get("traceId")
                or raw.get("turnId")
                or raw.get("factId")
                or raw.get("surfaceId")
                or raw.get("proofId")
                or raw.get("evaluationPlanId")
                or raw.get("proposalId")
            )
        else:
            text = coerce_text(raw)
        if not text or text in seen:
            continue
        seen.add(text)
        out.append(text)
        if len(out) >= max_items:
            break
    return out


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def stable_hash(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}
    return {}


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n")


def payload_size(value: Any) -> dict[str, int]:
    text = canonical_json(value)
    return {"chars": len(text), "approxTokens": max(1, len(text) // 4) if text else 0}


def resolve_workspace(base_deck: dict[str, Any] | None = None) -> Path:
    base = base_deck if isinstance(base_deck, dict) else {}
    catalog = as_dict(base.get("sourceCatalog"))
    workspace = coerce_text(catalog.get("workspace") or base.get("workspace") or base.get("workspaceRoot"))
    return Path(workspace).resolve() if workspace else WORKSPACE_ROOT


def load_state(workspace: Path | None = None) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    state = read_json(root / COMMIT_STATE_REL)
    if state:
        return state
    return {
        "kind": "CommitDecisionState",
        "schemaVersion": COMMIT_SCHEMA_VERSION,
        "available": False,
        "lastUpdatedAt": "",
        "statePath": str(COMMIT_STATE_REL),
        "eventsPath": str(COMMIT_EVENTS_REL),
        "latestCommitDecisionIds": [],
        "decisionsByKey": {},
        "recentDecisions": [],
        "summary": "No commit decisions have been recorded yet.",
        "authorityBoundary": "CommitDecision records disposition and rollback/preflight gates only; it cannot execute mutations.",
    }


def load_evaluation_state(workspace: Path | None = None) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    return me_anna_evaluation_plan.load_state(root)


def load_proposal_state(workspace: Path | None = None) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    return me_anna_proposal_compiler.load_state(root)


def all_plans_from_state(evaluation_state: dict[str, Any]) -> list[dict[str, Any]]:
    by_key = as_dict(evaluation_state.get("plansByKey"))
    recent = [item for item in as_list(evaluation_state.get("recentPlans")) if isinstance(item, dict)]
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for summary in recent:
        key = coerce_text(summary.get("planKey"))
        plan = as_dict(by_key.get(key))
        plan_id = coerce_text(plan.get("evaluationPlanId"))
        if plan and plan_id and plan_id not in seen:
            out.append(plan)
            seen.add(plan_id)
    for plan in by_key.values():
        item = as_dict(plan)
        plan_id = coerce_text(item.get("evaluationPlanId"))
        if plan_id and plan_id not in seen:
            out.append(item)
            seen.add(plan_id)
    return out


def all_candidates_by_id(proposal_state: dict[str, Any]) -> dict[str, dict[str, Any]]:
    by_key = as_dict(proposal_state.get("candidatesByDedupeKey"))
    out: dict[str, dict[str, Any]] = {}
    for candidate in by_key.values():
        item = as_dict(candidate)
        proposal_id = coerce_text(item.get("proposalId"))
        if proposal_id:
            out[proposal_id] = item
    return out


def decision_key(plan: dict[str, Any]) -> str:
    proposal_id = coerce_text(plan.get("sourceProposalId"))
    if proposal_id:
        return stable_hash({"sourceProposalId": proposal_id})[:32]
    return stable_hash(
        {
            "evaluationPlanId": plan.get("evaluationPlanId"),
            "sourceCandidateHash": plan.get("sourceCandidateHash"),
        }
    )[:32]


def proof_freshness(plan: dict[str, Any]) -> str:
    receipts = [as_dict(item) for item in as_list(plan.get("proofRunReceipts")) if isinstance(item, dict)]
    receipt_times = [coerce_text(item.get("recordedAt")) for item in receipts if coerce_text(item.get("recordedAt"))]
    if receipt_times:
        return sorted(receipt_times)[-1]
    return coerce_text(plan.get("lastUpdatedAt"))


def read_turn_state(root: Path, rel_path: str) -> dict[str, Any]:
    if not rel_path:
        return {}
    path = root / rel_path
    data = read_json(path)
    return data if isinstance(data, dict) else {}


def delivery_evidence_from_plan(root: Path, plan: dict[str, Any]) -> dict[str, Any]:
    refs = [as_dict(item) for item in as_list(plan.get("replayRefs")) if isinstance(item, dict)]
    for ref in refs:
        rel_path = coerce_text(ref.get("turnStatePath"))
        turn_id = coerce_text(ref.get("turnId"))
        state = read_turn_state(root, rel_path)
        delivery_id = coerce_text(
            state.get("deliveryMessageId")
            or state.get("telegramDeliveryMessageId")
            or as_dict(state.get("telegramDeliveryReceipt")).get("deliveryMessageId")
            or as_dict(state.get("telegramDeliveryReceipt")).get("messageId")
        )
        status = coerce_text(state.get("deliveryReceiptStatus") or as_dict(state.get("telegramDeliveryReceipt")).get("status"))
        if delivery_id and status == "delivered":
            return {
                "available": True,
                "turnId": turn_id or coerce_text(state.get("turnId")),
                "turnStatePath": rel_path,
                "deliveryMessageId": delivery_id,
                "status": status,
                "sourceRef": f"turn_state:{turn_id or coerce_text(state.get('turnId'))}",
            }
    return {"available": False, "reason": "no_later_delivery_receipt_found"}


def operator_approval_state(plan: dict[str, Any], candidate: dict[str, Any]) -> str:
    if not bool(plan.get("approvalRequired")):
        return "not_required"
    for source in (plan, candidate):
        raw = coerce_text(source.get("operatorApprovalState") or source.get("approvalState"))
        if raw:
            return raw
    return "missing"


def rollback_plan_for(plan: dict[str, Any], candidate: dict[str, Any]) -> str:
    if not bool(plan.get("rollbackRequired")):
        return "rollback_not_required_for_current_decision"
    boundary = coerce_text(plan.get("mutationBoundary") or candidate.get("mutationBoundary"))
    if boundary == "transport_receipt_persistence_only":
        return "Before any transport patch, snapshot OpenClaw extension/controller files, prove receipt selftests, and restore previous files if delivery or final-visible contract regresses."
    if boundary == "read_only_external_reference_only":
        return "Snapshot external-reference backend config and state; rollback by restoring previous read-only search/fetch provider config and receipts path."
    if boundary == "write_contract_controller_path_only":
        return "Snapshot memory/doctrine writer state and registry; rollback by marking the attempted write candidate rejected and restoring prior writer config/state."
    if boundary == "surface_opening_policy_only":
        return "Snapshot surface-opening policy files and focused fixtures; rollback by restoring prior opener and validation contract behavior."
    return "Capture touched files/state before any future mutation, define exact restore steps, and prove no authority widening before execution."


def rollback_handle_for(plan: dict[str, Any]) -> str:
    if not bool(plan.get("rollbackRequired")):
        return ""
    return "rollback-" + stable_hash(
        {
            "evaluationPlanId": plan.get("evaluationPlanId"),
            "sourceProposalId": plan.get("sourceProposalId"),
            "mutationBoundary": plan.get("mutationBoundary"),
        }
    )[:16]


def preflight_refs_for(plan: dict[str, Any], candidate: dict[str, Any]) -> list[str]:
    refs = [
        f"evaluation_plan:{coerce_text(plan.get('evaluationPlanId'))}",
        f"proposal_candidate:{coerce_text(plan.get('sourceProposalId'))}",
        f"candidate_hash:{coerce_text(plan.get('sourceCandidateHash'))}",
    ]
    for ref in as_list(plan.get("replayRefs")):
        item = as_dict(ref)
        if coerce_text(item.get("turnStatePath")):
            refs.append(coerce_text(item.get("turnStatePath")))
    for source in as_list(candidate.get("sourceTraceRefs")):
        item = as_dict(source)
        if coerce_text(item.get("traceId")):
            refs.append(f"turn_experience_trace:{coerce_text(item.get('traceId'))}")
    return dedupe_strings(refs, max_items=24)


def forbidden_actions_for(plan: dict[str, Any], candidate: dict[str, Any]) -> list[str]:
    items = [
        "no_prompt_word_semantic_ownership",
        "no_visible_output_rewrite",
        "no_organ_speech_or_authority_widening",
        "no_unapproved_mutation",
        "no_service_restart_by_P18_001",
        "no_browser_or_account_mutation_by_P18_001",
        "no_memory_or_doctrine_write_by_P18_001",
    ]
    items.extend(dedupe_strings(plan.get("forbiddenRegressions"), max_items=16))
    items.extend(dedupe_strings(candidate.get("forbiddenRegressionHints"), max_items=16))
    if coerce_text(candidate.get("candidateUpdateKind")) == "budget_context_diet_advisory":
        items.append("budget_observation_must_not_block_answers")
    return dedupe_strings(items, max_items=32)


def classify_decision(root: Path, plan: dict[str, Any], candidate: dict[str, Any]) -> tuple[str, str, list[str], list[str], dict[str, Any]]:
    plan_status = coerce_text(plan.get("status")) or me_anna_evaluation_plan.STATUS_PLANNED
    update_kind = coerce_text(candidate.get("candidateUpdateKind") or as_dict(plan.get("sourceCandidate")).get("candidateUpdateKind"))
    approval_state = operator_approval_state(plan, candidate)
    blockers: list[str] = []
    reasons: list[str] = []
    later_delivery = delivery_evidence_from_plan(root, plan) if update_kind == "delivery_receipt_persistence" else {"available": False}

    if later_delivery.get("available") is True:
        reasons.append("later_turn_state_contains_delivered_telegram_message_id")
        return DECISION_RESOLVED_BY_LATER_EVIDENCE, STATUS_DECISION_RECORDED, blockers, reasons, later_delivery
    if plan_status == me_anna_evaluation_plan.STATUS_PROOF_FAILED:
        reasons.append("P17 proof failed; no change should be committed.")
        blockers.append("proof_failed")
        return DECISION_REJECTED_NO_CHANGE, STATUS_DECISION_RECORDED, blockers, reasons, later_delivery
    if plan_status in {
        me_anna_evaluation_plan.STATUS_BLOCKED_MISSING_FIXTURE,
        me_anna_evaluation_plan.STATUS_READY_FOR_PROOF,
        me_anna_evaluation_plan.STATUS_PLANNED,
        me_anna_evaluation_plan.STATUS_DEFERRED,
    }:
        reasons.append(f"P17 proof status is {plan_status}; P18 cannot approve mutation before proof passes.")
        blockers.append("proof_not_passed")
        return DECISION_DEFERRED_NEEDS_MORE_PROOF, STATUS_BLOCKED_MISSING_PROOF, blockers, reasons, later_delivery
    if plan_status != me_anna_evaluation_plan.STATUS_PROOF_PASSED:
        reasons.append(f"Unknown P17 proof status {plan_status}; defer for more proof.")
        blockers.append("unknown_proof_status")
        return DECISION_DEFERRED_NEEDS_MORE_PROOF, STATUS_BLOCKED_MISSING_PROOF, blockers, reasons, later_delivery

    if bool(plan.get("approvalRequired")) and approval_state not in {"approved", "not_required"}:
        reasons.append("Proof passed, but this candidate requires operator approval before any mutation or patch preparation.")
        blockers.append("operator_approval_required")
        return DECISION_BLOCKED_REQUIRES_OPERATOR_APPROVAL, STATUS_BLOCKED_REQUIRES_APPROVAL, blockers, reasons, later_delivery

    if update_kind == "write_contract_or_outcome_awareness":
        reasons.append("Proof passed; controller-write preparation may proceed only through existing write contracts.")
        return DECISION_APPROVED_FOR_CONTROLLER_WRITE, STATUS_READY_FOR_NEXT_PHASE, blockers, reasons, later_delivery
    if update_kind in {"external_action_contract", "browser_action_contract"}:
        reasons.append("Proof passed; external action may only proceed as a later P18-002 action contract.")
        return DECISION_APPROVED_FOR_EXTERNAL_ACTION_CONTRACT, STATUS_READY_FOR_NEXT_PHASE, blockers, reasons, later_delivery
    if update_kind == "budget_context_diet_advisory":
        reasons.append("Budget pressure is advisory context-diet work only; it cannot block legitimate answers.")
        return DECISION_APPROVED_FOR_PATCH_PREPARATION, STATUS_READY_FOR_NEXT_PHASE, blockers, reasons, later_delivery
    reasons.append("Proof passed and no operator approval is required; only patch/contract preparation is approved.")
    return DECISION_APPROVED_FOR_PATCH_PREPARATION, STATUS_READY_FOR_NEXT_PHASE, blockers, reasons, later_delivery


def future_backtrace_slots(decision: str, plan: dict[str, Any], candidate: dict[str, Any], later_evidence: dict[str, Any]) -> dict[str, Any]:
    source_slots = as_dict(plan.get("futureBacktraceSlots"))
    return {
        "externalActionControl": {
            "authorityDecision": decision,
            "approvalState": operator_approval_state(plan, candidate),
            "sandboxScope": "not_granted_by_P18_001",
            "preflightSnapshotRefs": [],
            "rollbackOrCompensationRequired": bool(plan.get("rollbackRequired")),
            "executionGateStatus": "closed_until_P18_002",
            "forbiddenTargetScope": ["production_accounts", "operator_personal_browser", "non_sandbox_repos"],
        },
        "operatorEvolutionContract": {
            "operatorRequestRefs": dedupe_strings(as_dict(source_slots.get("operatorEvolutionContract")).get("operatorRequestRefs"), max_items=8),
            "experimentHypothesis": compact_text(as_dict(source_slots.get("operatorEvolutionContract")).get("experimentHypothesis"), 260),
            "decisionOutcome": decision,
            "rollbackRequired": bool(plan.get("rollbackRequired")),
        },
        "imaginarium": {
            "safeDispositionTarget": "discard_or_keep_internal_or_propose_only",
            "decisionOutcome": decision,
            "ideaMayCommit": False,
        },
        "temporalPrior": {
            "decisionTiming": proof_freshness(plan),
            "proofFreshness": proof_freshness(plan),
            "recurrenceKey": (as_dict(source_slots.get("temporalPrior")) or as_dict(source_slots.get("cfc"))).get("recurrenceKey") or coerce_text(candidate.get("recurrenceKey")),
            "decisionOutcome": decision,
            "rollbackOutcome": "none",
            "confidenceDelta": 0,
        },
        "cfc": {
            "decisionTiming": proof_freshness(plan),
            "proofFreshness": proof_freshness(plan),
            "recurrenceKey": (as_dict(source_slots.get("temporalPrior")) or as_dict(source_slots.get("cfc"))).get("recurrenceKey") or coerce_text(candidate.get("recurrenceKey")),
            "decisionOutcome": decision,
            "rollbackOutcome": "none",
            "confidenceDelta": 0,
        },
        "hermes": {
            "donorSkillGate": "blocked_until_P18_P19_authority_and_rollback",
            "decisionOutcome": decision,
        },
        "dreamerLite": {
            "evaluatedDispositionLabel": decision,
            "rollbackOutcomeLabel": "none",
            "laterEvidenceAvailable": bool(later_evidence.get("available")),
        },
        "dreamerV3": {
            "experienceTupleExtended": True,
            "activatesLearnedWorldModel": False,
        },
    }


def build_commit_decision_from_plan(
    plan: dict[str, Any],
    *,
    candidate: dict[str, Any] | None = None,
    workspace: Path | None = None,
    existing: dict[str, Any] | None = None,
    decided_at: str | None = None,
) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    compiled = decided_at or now_iso()
    prior = as_dict(existing)
    source_candidate = as_dict(candidate) or as_dict(plan.get("sourceCandidate"))
    key = decision_key(plan)
    decision, status, blockers, reasons, later_evidence = classify_decision(root, plan, source_candidate)
    if (
        coerce_text(prior.get("decision")) == DECISION_RESOLVED_BY_LATER_EVIDENCE
        and as_dict(prior.get("laterEvidence")).get("available") is True
        and decision != DECISION_RESOLVED_BY_LATER_EVIDENCE
    ):
        return prior
    rollback_required = bool(plan.get("rollbackRequired")) and decision not in {
        DECISION_RESOLVED_BY_LATER_EVIDENCE,
        DECISION_REJECTED_NO_CHANGE,
        DECISION_DEFERRED_NEEDS_MORE_PROOF,
    }
    decision_record = {
        "kind": "CommitDecision",
        "schemaVersion": COMMIT_SCHEMA_VERSION,
        "commitDecisionId": "commit-" + key[:16],
        "createdAt": coerce_text(prior.get("createdAt")) or compiled,
        "lastUpdatedAt": compiled,
        "sourceProposalId": coerce_text(plan.get("sourceProposalId")),
        "sourceEvaluationPlanId": coerce_text(plan.get("evaluationPlanId")),
        "sourceCandidateHash": coerce_text(plan.get("sourceCandidateHash")),
        "sourceProofReceiptRefs": dedupe_strings(
            [
                f"proof_run_receipt:{coerce_text(item.get('proofRunReceiptId'))}"
                for item in as_list(plan.get("proofRunReceipts"))
                if isinstance(item, dict) and coerce_text(item.get("proofRunReceiptId"))
            ],
            max_items=24,
        ),
        "candidateUpdateKind": coerce_text(source_candidate.get("candidateUpdateKind")),
        "targetOwner": coerce_text(source_candidate.get("targetOwner")),
        "targetSurface": coerce_text(source_candidate.get("targetSurface")),
        "targetModule": coerce_text(source_candidate.get("targetModule") or source_candidate.get("targetSurface") or source_candidate.get("targetOwner")),
        "riskTier": coerce_text(plan.get("riskTier")) or coerce_text(source_candidate.get("riskTier")) or "unknown",
        "mutationBoundary": coerce_text(plan.get("mutationBoundary")) or coerce_text(source_candidate.get("mutationBoundary")) or "unknown",
        "proofStatus": coerce_text(plan.get("status")),
        "proofFreshness": proof_freshness(plan),
        "operatorApprovalState": operator_approval_state(plan, source_candidate),
        "rollbackRequired": rollback_required,
        "rollbackPlan": rollback_plan_for(plan, source_candidate) if rollback_required else "rollback_not_required_for_current_decision",
        "rollbackHandle": rollback_handle_for(plan) if rollback_required else "",
        "compensationPlan": "compensation_not_available_in_P18_001; future P18-002 external actions must define per-action compensation before execution",
        "preflightSnapshotRefs": preflight_refs_for(plan, source_candidate),
        "postDecisionOutcomeRefs": [f"later_delivery:{later_evidence.get('deliveryMessageId')}"] if later_evidence.get("available") else [],
        "decision": decision,
        "decisionReasons": dedupe_strings(reasons, max_items=16),
        "blockers": dedupe_strings(blockers, max_items=16),
        "forbiddenActions": forbidden_actions_for(plan, source_candidate),
        "authorityBoundary": "CommitDecision records disposition, proof, approval, and rollback gates only; it cannot execute mutation or speak for ME-ANNA.",
        "status": status,
        "laterEvidence": later_evidence,
        "futureBacktraceSlots": future_backtrace_slots(decision, plan, source_candidate, later_evidence),
        "decisionKey": key,
        "authority": {
            "role": "commit_decision_evidence_only",
            "maySpeak": False,
            "mayCommit": False,
            "mayMutate": False,
            "semanticOwner": False,
            "mayApprovePreparation": decision in {
                DECISION_APPROVED_FOR_PATCH_PREPARATION,
                DECISION_APPROVED_FOR_CONTROLLER_WRITE,
                DECISION_APPROVED_FOR_EXTERNAL_ACTION_CONTRACT,
            },
        },
    }
    decision_record["commitDecisionHash"] = stable_hash(
        {
            key: value
            for key, value in decision_record.items()
            if key not in {"lastUpdatedAt", "commitDecisionHash"}
        }
    )
    return decision_record


def decision_summary(decision: dict[str, Any]) -> dict[str, Any]:
    return {
        "commitDecisionId": coerce_text(decision.get("commitDecisionId")),
        "decisionKey": coerce_text(decision.get("decisionKey")),
        "sourceProposalId": coerce_text(decision.get("sourceProposalId")),
        "sourceEvaluationPlanId": coerce_text(decision.get("sourceEvaluationPlanId")),
        "candidateUpdateKind": coerce_text(decision.get("candidateUpdateKind")),
        "decision": coerce_text(decision.get("decision")),
        "status": coerce_text(decision.get("status")),
        "riskTier": coerce_text(decision.get("riskTier")),
        "mutationBoundary": coerce_text(decision.get("mutationBoundary")),
        "operatorApprovalState": coerce_text(decision.get("operatorApprovalState")),
        "rollbackRequired": bool(decision.get("rollbackRequired")),
        "proofStatus": coerce_text(decision.get("proofStatus")),
        "lastUpdatedAt": coerce_text(decision.get("lastUpdatedAt")),
    }


def summarize_decisions(decisions: list[dict[str, Any]]) -> str:
    if not decisions:
        return "No commit decisions have been recorded yet."
    parts = []
    for decision in decisions[:4]:
        parts.append(
            f"{decision.get('commitDecisionId')} {decision.get('decision')} for {decision.get('sourceProposalId')}"
        )
    return compact_text("; ".join(parts), 560)


def compile_commit_decisions_from_evaluations(
    workspace: Path | None = None,
    *,
    evaluation_state: dict[str, Any] | None = None,
    proposal_state: dict[str, Any] | None = None,
    decided_at: str | None = None,
) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    evaluations = as_dict(evaluation_state) if isinstance(evaluation_state, dict) else load_evaluation_state(root)
    plans = all_plans_from_state(evaluations)
    if not plans:
        return {
            "status": "SKIP",
            "reason": "no_evaluation_plans",
            "decidedAt": decided_at or now_iso(),
            "decisions": [],
            "statePath": str(COMMIT_STATE_REL),
            "eventsPath": str(COMMIT_EVENTS_REL),
            "authority": "evidence_only",
        }
    proposals = as_dict(proposal_state) if isinstance(proposal_state, dict) else load_proposal_state(root)
    candidates_by_id = all_candidates_by_id(proposals)
    compiled = decided_at or now_iso()
    state = load_state(root)
    by_key = as_dict(state.get("decisionsByKey"))
    decisions: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    for plan in plans:
        key = decision_key(plan)
        candidate = candidates_by_id.get(coerce_text(plan.get("sourceProposalId"))) or as_dict(plan.get("sourceCandidate"))
        proposal_id = coerce_text(plan.get("sourceProposalId"))
        if proposal_id:
            for existing_key, existing_decision in list(by_key.items()):
                if existing_key != key and coerce_text(as_dict(existing_decision).get("sourceProposalId")) == proposal_id:
                    by_key.pop(existing_key, None)
        decision = build_commit_decision_from_plan(
            plan,
            candidate=candidate,
            workspace=root,
            existing=as_dict(by_key.get(key)),
            decided_at=compiled,
        )
        previous_hash = coerce_text(as_dict(by_key.get(key)).get("commitDecisionHash"))
        by_key[key] = decision
        decisions.append(decision)
        if previous_hash != decision.get("commitDecisionHash"):
            events.append(
                {
                    "eventType": "commit_decision_recorded",
                    "schemaVersion": COMMIT_SCHEMA_VERSION,
                    "decidedAt": compiled,
                    "commitDecision": decision,
                }
            )
    current_keys = {coerce_text(decision.get("decisionKey")) for decision in decisions}
    recent = [
        item
        for item in as_list(state.get("recentDecisions"))
        if isinstance(item, dict) and coerce_text(item.get("decisionKey")) not in current_keys
    ]
    recent = [decision_summary(decision) for decision in decisions] + recent
    new_state = {
        "kind": "CommitDecisionState",
        "schemaVersion": COMMIT_SCHEMA_VERSION,
        "available": True,
        "lastUpdatedAt": compiled,
        "statePath": str(COMMIT_STATE_REL),
        "eventsPath": str(COMMIT_EVENTS_REL),
        "latestCommitDecisionIds": [coerce_text(decision.get("commitDecisionId")) for decision in decisions],
        "decisionsByKey": by_key,
        "recentDecisions": recent[:40],
        "summary": summarize_decisions(decisions),
        "authorityBoundary": "CommitDecision records disposition and rollback/preflight gates only; it cannot execute mutations.",
    }
    write_json(root / COMMIT_STATE_REL, new_state)
    for event in events:
        append_jsonl(root / COMMIT_EVENTS_REL, event)
    return {
        "status": "PASS",
        "reason": "commit_decisions_compiled",
        "decidedAt": compiled,
        "decisionCount": len(decisions),
        "eventCount": len(events),
        "decisions": decisions,
        "statePath": str(COMMIT_STATE_REL),
        "eventsPath": str(COMMIT_EVENTS_REL),
        "authority": "evidence_only",
    }


def fact(fact_id: str, text: str, decision: dict[str, Any] | None = None) -> dict[str, Any]:
    item = as_dict(decision)
    return {
        "factId": fact_id,
        "factKind": "commit_decision_evidence",
        "sourceRole": "controller",
        "sourceSurface": "commit_decision_surface",
        "sourceRef": f"commit_decision:{coerce_text(item.get('commitDecisionId'))}" if item else str(COMMIT_STATE_REL),
        "text": compact_text(text, 620),
        "freshnessClass": "latest_commit_decision_state",
        "confidence": 1.0,
        "answerAllowed": True,
    }


def limitation_payload(reason: str) -> dict[str, Any]:
    payload = {
        "surfaceId": "commit_decision_surface",
        "available": False,
        "freshnessClass": "missing",
        "sourceStateRefs": [str(COMMIT_STATE_REL), str(COMMIT_EVENTS_REL)],
        "summary": f"No compact commit decisions are available: {reason}",
        "facts": [
            {
                "factId": "commit_decision:limitation",
                "factKind": "surface_limitation",
                "sourceRole": "controller",
                "sourceSurface": "commit_decision_surface",
                "sourceRef": str(COMMIT_STATE_REL),
                "text": f"No compact commit decisions are available: {reason}",
                "freshnessClass": "missing",
                "confidence": 1.0,
                "answerAllowed": True,
            }
        ],
        "omittedRefs": [],
        "claimBoundary": "CommitDecision is evidence-only; it cannot speak, patch, write memory/doctrine, schedule, restart, or mutate browser/accounts.",
        "payloadSize": {},
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


def surface_payload(base_deck: dict[str, Any] | None = None, request: dict[str, Any] | None = None) -> dict[str, Any]:
    workspace = resolve_workspace(base_deck)
    state = load_state(workspace)
    by_key = as_dict(state.get("decisionsByKey"))
    recent = [item for item in as_list(state.get("recentDecisions")) if isinstance(item, dict)]
    decisions: list[dict[str, Any]] = []
    for summary in recent[:8]:
        key = coerce_text(summary.get("decisionKey"))
        decision = as_dict(by_key.get(key))
        if decision:
            decisions.append(decision)
    if not decisions and by_key:
        decisions = [as_dict(item) for item in list(by_key.values())[-8:] if isinstance(item, dict)]
    if not decisions:
        return limitation_payload("commit-decision state has no decisions")
    latest = decisions[0]
    facts = [
        fact(
            "commit_decision:latest",
            f"Latest commit decision {latest.get('commitDecisionId')} is {latest.get('decision')} for proposal {latest.get('sourceProposalId')}.",
            latest,
        ),
        fact(
            "commit_decision:authority_boundary",
            "CommitDecision records disposition, approval, preflight, and rollback gates only; it cannot execute mutation or speak for ME-ANNA.",
            latest,
        ),
        fact(
            "commit_decision:blockers",
            "Current blockers: " + (", ".join(dedupe_strings(latest.get("blockers"), max_items=10)) or "none"),
            latest,
        ),
        fact(
            "commit_decision:rollback",
            f"rollbackRequired={bool(latest.get('rollbackRequired'))}; rollbackHandle={coerce_text(latest.get('rollbackHandle')) or 'none'}; approvalState={latest.get('operatorApprovalState')}.",
            latest,
        ),
    ]
    payload = {
        "surfaceId": "commit_decision_surface",
        "available": True,
        "freshnessClass": "latest_commit_decision_state",
        "sourceStateRefs": [str(COMMIT_STATE_REL), str(COMMIT_EVENTS_REL)],
        "summary": compact_text(state.get("summary") or facts[0].get("text"), 620),
        "facts": facts,
        "decisionSummaries": [decision_summary(item) for item in decisions[:8]],
        "omittedRefs": [
            "commit_decision:raw_traces",
            "commit_decision:full_prompts",
            "commit_decision:raw_proof_logs",
            "commit_decision:full_lifecycle_events",
            "commit_decision:patch_payloads",
            "commit_decision:browser_snapshots",
        ],
        "claimBoundary": "Commit decisions are compact evidence-only records; they cannot own meaning, speech, writes, scheduling, browser/account action, commits, CFC, Imaginarium, or world-model behavior.",
        "payloadSize": {},
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


__all__ = [
    "COMMIT_SCHEMA_VERSION",
    "COMMIT_STATE_REL",
    "COMMIT_EVENTS_REL",
    "build_commit_decision_from_plan",
    "compile_commit_decisions_from_evaluations",
    "surface_payload",
    "load_state",
]
