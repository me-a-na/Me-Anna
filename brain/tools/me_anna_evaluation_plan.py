#!/usr/bin/env python3
"""P17 controller-owned EvaluationPlan and proof receipt evidence.

This module compiles P16 proposal candidates into inert proof plans. It may
record proof receipts, but it does not patch code, route meaning, write durable
truth, schedule actions, restart services, or speak for ME-ANNA.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import hashlib
import json

import me_anna_proposal_compiler


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
EVALUATION_SCHEMA_VERSION = "p17.evaluation_plan.v1"
EVALUATION_STATE_REL = Path("brain") / "_state" / "lifecycle" / "evaluation-plans-state.json"
EVALUATION_EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "evaluation-plans-events.jsonl"

OPENABLE_SURFACES = {"evaluation_plan_surface"}

STATUS_PLANNED = "planned"
STATUS_BLOCKED_MISSING_FIXTURE = "blocked_missing_fixture"
STATUS_READY_FOR_PROOF = "ready_for_proof"
STATUS_PROOF_PASSED = "proof_passed"
STATUS_PROOF_FAILED = "proof_failed"
STATUS_DEFERRED = "deferred"

PROOF_STATUS_PLANNED = "planned"
PROOF_STATUS_BLOCKED = "blocked_missing_fixture"
PROOF_STATUS_READY = "ready_for_proof"
PROOF_STATUS_PASSED = "proof_passed"
PROOF_STATUS_FAILED = "proof_failed"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def compact_text(value: Any, max_chars: int = 360) -> str:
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
                or raw.get("factId")
                or raw.get("surfaceId")
                or raw.get("proofId")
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
    state = read_json(root / EVALUATION_STATE_REL)
    if state:
        return state
    return {
        "kind": "EvaluationPlanState",
        "schemaVersion": EVALUATION_SCHEMA_VERSION,
        "available": False,
        "lastUpdatedAt": "",
        "statePath": str(EVALUATION_STATE_REL),
        "eventsPath": str(EVALUATION_EVENTS_REL),
        "latestEvaluationPlanIds": [],
        "plansByKey": {},
        "recentPlans": [],
        "summary": "No evaluation plans have been compiled yet.",
        "authorityBoundary": "EvaluationPlan is evidence-only and cannot mutate behavior without later CommitDecision approval.",
    }


def load_proposal_state(workspace: Path | None = None) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    return me_anna_proposal_compiler.load_state(root)


def candidate_summary(candidate: dict[str, Any]) -> dict[str, Any]:
    return {
        "proposalId": coerce_text(candidate.get("proposalId")),
        "candidateHash": coerce_text(candidate.get("candidateHash")),
        "status": coerce_text(candidate.get("status")),
        "failureClass": coerce_text(candidate.get("failureClass")),
        "targetOwner": coerce_text(candidate.get("targetOwner")),
        "targetSurface": coerce_text(candidate.get("targetSurface")),
        "candidateUpdateKind": coerce_text(candidate.get("candidateUpdateKind")),
        "riskTier": coerce_text(candidate.get("riskTier")),
        "mutationBoundary": coerce_text(candidate.get("mutationBoundary")),
        "approvalRequired": bool(candidate.get("approvalRequired")),
        "rollbackRequiredHint": bool(candidate.get("rollbackRequiredHint")),
        "recurrenceKey": coerce_text(candidate.get("recurrenceKey")),
        "occurrenceCount": candidate.get("occurrenceCount"),
        "confidence": candidate.get("confidence"),
        "lastObservedAt": coerce_text(candidate.get("lastObservedAt")),
    }


def all_candidates_from_state(proposal_state: dict[str, Any]) -> list[dict[str, Any]]:
    by_key = as_dict(proposal_state.get("candidatesByDedupeKey"))
    recent = [
        item
        for item in as_list(proposal_state.get("recentCandidates"))
        if isinstance(item, dict)
    ]
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for summary in recent:
        dedupe_key = coerce_text(summary.get("dedupeKey"))
        candidate = as_dict(by_key.get(dedupe_key))
        proposal_id = coerce_text(candidate.get("proposalId"))
        if candidate and proposal_id and proposal_id not in seen:
            out.append(candidate)
            seen.add(proposal_id)
    for candidate in by_key.values():
        item = as_dict(candidate)
        proposal_id = coerce_text(item.get("proposalId"))
        if proposal_id and proposal_id not in seen:
            out.append(item)
            seen.add(proposal_id)
    return out


def candidate_plan_key(candidate: dict[str, Any]) -> str:
    proposal_id = coerce_text(candidate.get("proposalId"))
    if proposal_id:
        return stable_hash({"proposalId": proposal_id})[:32]
    return stable_hash(candidate_summary(candidate))[:32]


def proof_command_for_hint(hint: str) -> str:
    if hint == "telegram_receipt_persistence_fixture":
        return r"python brain\tools\telegram_delivery_receipt_persistence_selftest.py"
    if hint == "external_reference_receipt_fetch_fixture":
        return r"python brain\tools\external_reference_master_surface_selftest.py"
    if hint == "surface_opening_required_vs_optional_fixture":
        return r"python brain\tools\phase15_surface_requirement_reconciliation_selftest.py"
    if hint == "budget_audit_soft_over_target_fixture":
        return r"python brain\tools\phase14g_dual_layer_budget_selftest.py"
    if hint == "write_contract_result_fixture":
        return r"python brain\tools\memory_master_control_selftest.py"
    if hint == "claim_ledger_support_contract_fixture":
        return r"python brain\tools\final_visible_output_hygiene_selftest.py"
    if hint.startswith("surface_fixture:"):
        return r"python brain\tools\phase14i_organ_surface_catalog_selftest.py"
    if hint == "focused_regression_for_recurrence_key":
        return r"python brain\tools\proposal_compiler_selftest.py"
    return ""


def proof_kind_for_hint(hint: str) -> str:
    if hint.startswith("replay_turn:"):
        return "turn_replay_fixture"
    if hint.startswith("surface_fixture:"):
        return "surface_fixture"
    return hint or "unspecified_proof"


def replay_refs_for_candidate(candidate: dict[str, Any], workspace: Path) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    for hint in dedupe_strings(candidate.get("proofHints"), max_items=24):
        if not hint.startswith("replay_turn:"):
            continue
        turn_id = hint.split(":", 1)[1].strip()
        rel_path = Path("brain") / "_state" / "lifecycle" / "turn-state" / f"{turn_id}.json"
        refs.append(
            {
                "turnId": turn_id,
                "turnStatePath": str(rel_path),
                "available": bool(turn_id and (workspace / rel_path).exists()),
                "sourceRef": f"turn_state:{turn_id}",
            }
        )
    return refs


def build_required_proof(hint: str, candidate: dict[str, Any], workspace: Path) -> dict[str, Any]:
    proof_id = "proof-" + stable_hash(
        {
            "proposalId": candidate.get("proposalId"),
            "candidateHash": candidate.get("candidateHash"),
            "proofHint": hint,
        }
    )[:16]
    status = PROOF_STATUS_READY
    artifact_refs: list[str] = []
    if hint.startswith("replay_turn:"):
        turn_id = hint.split(":", 1)[1].strip()
        rel_path = Path("brain") / "_state" / "lifecycle" / "turn-state" / f"{turn_id}.json"
        artifact_refs.append(str(rel_path))
        if not turn_id or not (workspace / rel_path).exists():
            status = PROOF_STATUS_BLOCKED
    command = proof_command_for_hint(hint)
    if not command and not hint.startswith("replay_turn:"):
        status = PROOF_STATUS_PLANNED
    return {
        "proofId": proof_id,
        "proofKind": proof_kind_for_hint(hint),
        "proofHint": hint,
        "command": command,
        "nonMutating": True,
        "requiresOperatorApproval": False,
        "status": status,
        "artifactRefs": artifact_refs,
        "expectedEvidence": expected_evidence_for_hint(hint, candidate),
    }


def expected_evidence_for_hint(hint: str, candidate: dict[str, Any]) -> list[str]:
    if hint == "telegram_receipt_persistence_fixture":
        return ["telegram_delivery_receipt_persistence_selftest", "delivery_receipt_surface", "deliveryMessageId"]
    if hint.startswith("replay_turn:"):
        return [hint, "turn_state_bundle"]
    if hint.startswith("surface_fixture:"):
        return [hint.split(":", 1)[1], "compact_surface_payload", "authority_boundary"]
    if hint == "focused_regression_for_recurrence_key":
        return [coerce_text(candidate.get("recurrenceKey")), "proposal_dedupe_state"]
    if hint == "budget_audit_soft_over_target_fixture":
        return ["budget_advisory_trace", "soft_over_target_not_answer_policy"]
    return [hint]


def plan_status_for_candidate(candidate: dict[str, Any], required_proofs: list[dict[str, Any]]) -> str:
    if not coerce_text(candidate.get("proposalId")):
        return STATUS_DEFERRED
    if any(proof.get("status") == PROOF_STATUS_BLOCKED for proof in required_proofs):
        return STATUS_BLOCKED_MISSING_FIXTURE
    if coerce_text(candidate.get("status")) == me_anna_proposal_compiler.STATUS_NEEDS_EVALUATION:
        return STATUS_READY_FOR_PROOF
    return STATUS_PLANNED


def live_proof_requirements_for_candidate(candidate: dict[str, Any]) -> list[dict[str, Any]]:
    update_kind = coerce_text(candidate.get("candidateUpdateKind"))
    requirements: list[dict[str, Any]] = []
    if update_kind == "delivery_receipt_persistence":
        requirements.append(
            {
                "kind": "telegram_receipt_persistence_live_check",
                "required": True,
                "autoRunAllowedByP17": False,
                "boundary": "P17 records this requirement; it does not send live Telegram prompts during normal turns.",
            }
        )
    if candidate.get("approvalRequired") is True:
        requirements.append(
            {
                "kind": "operator_or_P18_approval_before_mutation",
                "required": True,
                "autoRunAllowedByP17": False,
                "boundary": "High-risk candidates may be proven, but P18 must decide commit/reject/rollback.",
            }
        )
    return requirements


def expected_evidence_for_candidate(candidate: dict[str, Any], proofs: list[dict[str, Any]]) -> list[str]:
    values: list[str] = [
        "proposal_candidate:" + coerce_text(candidate.get("proposalId")),
        "candidate_hash:" + coerce_text(candidate.get("candidateHash")),
        "risk:" + coerce_text(candidate.get("riskTier")),
        "mutation_boundary:" + coerce_text(candidate.get("mutationBoundary")),
    ]
    for proof in proofs:
        values.extend(dedupe_strings(proof.get("expectedEvidence"), max_items=8))
    return dedupe_strings(values, max_items=32)


def future_backtrace_slots(candidate: dict[str, Any], plan_status: str) -> dict[str, Any]:
    p16_slots = as_dict(candidate.get("futureBacktraceSlots"))
    return {
        "commitDecision": {
            "riskTier": coerce_text(candidate.get("riskTier")),
            "mutationBoundary": coerce_text(candidate.get("mutationBoundary")),
            "approvalRequired": bool(candidate.get("approvalRequired")),
            "rollbackRequired": bool(candidate.get("rollbackRequiredHint")),
            "proofStatus": plan_status,
            "unresolvedBlockers": ["missing_replay_fixture"] if plan_status == STATUS_BLOCKED_MISSING_FIXTURE else [],
        },
        "operatorEvolutionContract": {
            "operatorRequestRefs": dedupe_strings(as_dict(p16_slots.get("operatorEvolutionContract")).get("operatorRequestRefs"), max_items=8),
            "experimentHypothesis": compact_text(
                as_dict(p16_slots.get("operatorEvolutionContract")).get("experimentHypothesis")
                or f"Evaluate whether {candidate.get('candidateUpdateKind')} reduces {candidate.get('failureClass')}.",
                260,
            ),
            "approvalRequired": bool(candidate.get("approvalRequired")),
        },
        "imaginarium": {
            "failedTurnRefs": dedupe_strings(as_dict(p16_slots.get("imaginarium")).get("failedTurnRefs"), max_items=8),
            "unresolvedContradictionRefs": dedupe_strings([coerce_text(candidate.get("failureClass"))], max_items=8),
            "whyInteresting": compact_text(f"Proof may clarify whether {candidate.get('failureClass')} is recurring or resolved.", 220),
        },
        "temporalPrior": {
            "recurrenceKey": coerce_text(candidate.get("recurrenceKey")),
            "freshness": coerce_text(candidate.get("lastObservedAt")),
            "salience": (as_dict(p16_slots.get("temporalPrior")) or as_dict(p16_slots.get("cfc"))).get("salience"),
            "failurePressure": (as_dict(p16_slots.get("temporalPrior")) or as_dict(p16_slots.get("cfc"))).get("pressure"),
            "confidenceDelta": 0,
        },
        "cfc": {
            "recurrenceKey": coerce_text(candidate.get("recurrenceKey")),
            "freshness": coerce_text(candidate.get("lastObservedAt")),
            "salience": (as_dict(p16_slots.get("temporalPrior")) or as_dict(p16_slots.get("cfc"))).get("salience"),
            "failurePressure": (as_dict(p16_slots.get("temporalPrior")) or as_dict(p16_slots.get("cfc"))).get("pressure"),
            "confidenceDelta": 0,
        },
        "dreamerLite": {
            "evaluatedCandidateAction": as_dict(as_dict(p16_slots.get("dreamerLite")).get("candidateAction")),
            "outcomeLabel": plan_status,
        },
        "dreamerV3": {
            "reliableProofOutcomeTuple": plan_status in {STATUS_PROOF_PASSED, STATUS_PROOF_FAILED},
            "activatesLearnedWorldModel": False,
        },
    }


def build_evaluation_plan_from_candidate(
    candidate: dict[str, Any],
    *,
    workspace: Path | None = None,
    existing: dict[str, Any] | None = None,
    compiled_at: str | None = None,
) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    compiled = compiled_at or now_iso()
    key = candidate_plan_key(candidate)
    prior = as_dict(existing)
    hints = dedupe_strings(candidate.get("proofHints"), max_items=24)
    required_proofs = [build_required_proof(hint, candidate, root) for hint in hints]
    replay_refs = replay_refs_for_candidate(candidate, root)
    status = plan_status_for_candidate(candidate, required_proofs)
    receipts = as_list(prior.get("proofRunReceipts"))
    if any(as_dict(item).get("status") == STATUS_PROOF_FAILED for item in receipts):
        status = STATUS_PROOF_FAILED
    elif receipts and required_proofs:
        passed_ids = {
            coerce_text(as_dict(item).get("proofId"))
            for item in receipts
            if as_dict(item).get("status") == STATUS_PROOF_PASSED
        }
        required_ids = {coerce_text(item.get("proofId")) for item in required_proofs if item.get("status") != PROOF_STATUS_BLOCKED}
        if required_ids and required_ids.issubset(passed_ids):
            status = STATUS_PROOF_PASSED
    plan = {
        "kind": "EvaluationPlan",
        "schemaVersion": EVALUATION_SCHEMA_VERSION,
        "evaluationPlanId": "eval-" + key[:16],
        "createdAt": coerce_text(prior.get("createdAt")) or compiled,
        "lastUpdatedAt": compiled,
        "sourceProposalId": coerce_text(candidate.get("proposalId")),
        "sourceCandidateHash": coerce_text(candidate.get("candidateHash")),
        "sourceCandidate": candidate_summary(candidate),
        "riskTier": coerce_text(candidate.get("riskTier")) or "unknown",
        "mutationBoundary": coerce_text(candidate.get("mutationBoundary")) or "unknown",
        "approvalRequired": bool(candidate.get("approvalRequired")),
        "rollbackRequired": bool(candidate.get("rollbackRequiredHint")),
        "requiredProofs": required_proofs,
        "forbiddenRegressions": dedupe_strings(candidate.get("forbiddenRegressionHints"), max_items=16),
        "replayRefs": replay_refs,
        "liveProofRequirements": live_proof_requirements_for_candidate(candidate),
        "expectedEvidence": expected_evidence_for_candidate(candidate, required_proofs),
        "status": status,
        "authorityBoundary": "EvaluationPlan is proof evidence only; P18 CommitDecision must decide any mutation.",
        "proofRunReceipts": receipts,
        "futureBacktraceSlots": future_backtrace_slots(candidate, status),
        "planKey": key,
        "authority": {
            "role": "evaluation_evidence_only",
            "maySpeak": False,
            "mayCommit": False,
            "mayMutate": False,
            "semanticOwner": False,
        },
    }
    plan["evaluationPlanHash"] = stable_hash(
        {
            key: value
            for key, value in plan.items()
            if key not in {"lastUpdatedAt", "evaluationPlanHash"}
        }
    )
    return plan


def plan_summary(plan: dict[str, Any]) -> dict[str, Any]:
    return {
        "evaluationPlanId": coerce_text(plan.get("evaluationPlanId")),
        "planKey": coerce_text(plan.get("planKey")),
        "sourceProposalId": coerce_text(plan.get("sourceProposalId")),
        "sourceCandidateHash": coerce_text(plan.get("sourceCandidateHash")),
        "status": coerce_text(plan.get("status")),
        "riskTier": coerce_text(plan.get("riskTier")),
        "mutationBoundary": coerce_text(plan.get("mutationBoundary")),
        "approvalRequired": bool(plan.get("approvalRequired")),
        "rollbackRequired": bool(plan.get("rollbackRequired")),
        "requiredProofCount": len(as_list(plan.get("requiredProofs"))),
        "blockedProofCount": sum(1 for item in as_list(plan.get("requiredProofs")) if as_dict(item).get("status") == PROOF_STATUS_BLOCKED),
        "lastUpdatedAt": coerce_text(plan.get("lastUpdatedAt")),
    }


def summarize_plans(plans: list[dict[str, Any]]) -> str:
    if not plans:
        return "No evaluation plans have been compiled yet."
    parts = []
    for plan in plans[:4]:
        parts.append(f"{plan.get('evaluationPlanId')} {plan.get('status')} for {plan.get('sourceProposalId')}")
    return compact_text("; ".join(parts), 520)


def compile_evaluation_plans_from_proposals(
    workspace: Path | None = None,
    *,
    proposal_state: dict[str, Any] | None = None,
    compiled_at: str | None = None,
) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    proposals = as_dict(proposal_state) if isinstance(proposal_state, dict) else load_proposal_state(root)
    candidates = [
        item
        for item in all_candidates_from_state(proposals)
        if coerce_text(item.get("status")) in {
            me_anna_proposal_compiler.STATUS_NEEDS_EVALUATION,
            me_anna_proposal_compiler.STATUS_CANDIDATE_ONLY,
            me_anna_proposal_compiler.STATUS_BLOCKED_INSUFFICIENT_EVIDENCE,
        }
    ]
    if not candidates:
        return {
            "status": "SKIP",
            "reason": "no_proposal_candidates",
            "compiledAt": compiled_at or now_iso(),
            "plans": [],
            "statePath": str(EVALUATION_STATE_REL),
            "eventsPath": str(EVALUATION_EVENTS_REL),
            "authority": "evidence_only",
        }
    compiled = compiled_at or now_iso()
    state = load_state(root)
    by_key = as_dict(state.get("plansByKey"))
    plans: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    for candidate in candidates:
        key = candidate_plan_key(candidate)
        proposal_id = coerce_text(candidate.get("proposalId"))
        if proposal_id:
            for existing_key, existing_plan in list(by_key.items()):
                if existing_key != key and coerce_text(as_dict(existing_plan).get("sourceProposalId")) == proposal_id:
                    by_key.pop(existing_key, None)
        plan = build_evaluation_plan_from_candidate(
            candidate,
            workspace=root,
            existing=as_dict(by_key.get(key)),
            compiled_at=compiled,
        )
        previous_hash = coerce_text(as_dict(by_key.get(key)).get("evaluationPlanHash"))
        by_key[key] = plan
        plans.append(plan)
        if previous_hash != plan.get("evaluationPlanHash"):
            events.append(
                {
                    "eventType": "evaluation_plan_compiled",
                    "schemaVersion": EVALUATION_SCHEMA_VERSION,
                    "compiledAt": compiled,
                    "evaluationPlan": plan,
                }
            )
    current_keys = {coerce_text(plan.get("planKey")) for plan in plans}
    recent = [
        item
        for item in as_list(state.get("recentPlans"))
        if isinstance(item, dict) and coerce_text(item.get("planKey")) not in current_keys
    ]
    recent = [plan_summary(plan) for plan in plans] + recent
    new_state = {
        "kind": "EvaluationPlanState",
        "schemaVersion": EVALUATION_SCHEMA_VERSION,
        "available": True,
        "lastUpdatedAt": compiled,
        "statePath": str(EVALUATION_STATE_REL),
        "eventsPath": str(EVALUATION_EVENTS_REL),
        "latestEvaluationPlanIds": [coerce_text(plan.get("evaluationPlanId")) for plan in plans],
        "plansByKey": by_key,
        "recentPlans": recent[:40],
        "summary": summarize_plans(plans),
        "authorityBoundary": "Evaluation plans are evidence-only and cannot mutate behavior without later CommitDecision approval.",
    }
    write_json(root / EVALUATION_STATE_REL, new_state)
    for event in events:
        append_jsonl(root / EVALUATION_EVENTS_REL, event)
    return {
        "status": "PASS",
        "reason": "evaluation_plans_compiled",
        "compiledAt": compiled,
        "planCount": len(plans),
        "eventCount": len(events),
        "plans": plans,
        "statePath": str(EVALUATION_STATE_REL),
        "eventsPath": str(EVALUATION_EVENTS_REL),
        "authority": "evidence_only",
    }


def update_plan_status_from_receipts(plan: dict[str, Any]) -> str:
    receipts = [as_dict(item) for item in as_list(plan.get("proofRunReceipts")) if isinstance(item, dict)]
    if any(item.get("status") == STATUS_PROOF_FAILED for item in receipts):
        return STATUS_PROOF_FAILED
    required = [
        item
        for item in as_list(plan.get("requiredProofs"))
        if as_dict(item).get("status") != PROOF_STATUS_BLOCKED
    ]
    if required:
        passed = {
            coerce_text(item.get("proofId"))
            for item in receipts
            if item.get("status") == STATUS_PROOF_PASSED
        }
        required_ids = {coerce_text(as_dict(item).get("proofId")) for item in required}
        if required_ids and required_ids.issubset(passed):
            return STATUS_PROOF_PASSED
    if any(as_dict(item).get("status") == PROOF_STATUS_BLOCKED for item in as_list(plan.get("requiredProofs"))):
        return STATUS_BLOCKED_MISSING_FIXTURE
    return coerce_text(plan.get("status")) or STATUS_PLANNED


def record_proof_run_receipt(
    workspace: Path | None,
    evaluation_plan_id: str,
    proof_id: str,
    *,
    proof_kind: str = "",
    command: str = "",
    exit_status: int | None = None,
    status: str,
    summary: str,
    artifact_refs: list[str] | None = None,
    recorded_at: str | None = None,
) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    state = load_state(root)
    by_key = as_dict(state.get("plansByKey"))
    target_key = ""
    target_plan: dict[str, Any] = {}
    for key, raw in by_key.items():
        plan = as_dict(raw)
        if coerce_text(plan.get("evaluationPlanId")) == evaluation_plan_id:
            target_key = coerce_text(key)
            target_plan = plan
            break
    if not target_plan:
        return {
            "status": "FAIL",
            "reason": "evaluation_plan_not_found",
            "evaluationPlanId": evaluation_plan_id,
            "authority": "evidence_only",
        }
    receipt_time = recorded_at or now_iso()
    normalized_status = status if status in {
        STATUS_PROOF_PASSED,
        STATUS_PROOF_FAILED,
        STATUS_BLOCKED_MISSING_FIXTURE,
        STATUS_DEFERRED,
        STATUS_READY_FOR_PROOF,
    } else STATUS_DEFERRED
    receipt = {
        "kind": "ProofRunReceipt",
        "schemaVersion": EVALUATION_SCHEMA_VERSION,
        "proofRunReceiptId": "prr-" + stable_hash(
            {
                "evaluationPlanId": evaluation_plan_id,
                "proofId": proof_id,
                "recordedAt": receipt_time,
                "status": normalized_status,
            }
        )[:16],
        "evaluationPlanId": evaluation_plan_id,
        "proofId": proof_id,
        "proofKind": proof_kind or proof_kind_for_hint(proof_id),
        "command": compact_text(command, 220),
        "exitStatus": exit_status,
        "status": normalized_status,
        "summary": compact_text(summary, 420),
        "artifactRefs": dedupe_strings(artifact_refs or [], max_items=16),
        "recordedAt": receipt_time,
        "rawLogStored": False,
        "authorityBoundary": "ProofRunReceipt is evidence-only; it cannot approve mutation.",
    }
    receipts = [item for item in as_list(target_plan.get("proofRunReceipts")) if isinstance(item, dict)]
    receipts = [item for item in receipts if coerce_text(item.get("proofId")) != proof_id]
    receipts.append(receipt)
    target_plan["proofRunReceipts"] = receipts[-32:]
    target_plan["lastUpdatedAt"] = receipt_time
    target_plan["status"] = update_plan_status_from_receipts(target_plan)
    target_plan["evaluationPlanHash"] = stable_hash(
        {
            key: value
            for key, value in target_plan.items()
            if key not in {"lastUpdatedAt", "evaluationPlanHash"}
        }
    )
    by_key[target_key] = target_plan
    state["plansByKey"] = by_key
    state["recentPlans"] = [plan_summary(target_plan)] + [
        item
        for item in as_list(state.get("recentPlans"))
        if isinstance(item, dict) and coerce_text(item.get("evaluationPlanId")) != evaluation_plan_id
    ][:39]
    state["latestEvaluationPlanIds"] = [evaluation_plan_id]
    state["lastUpdatedAt"] = receipt_time
    state["summary"] = summarize_plans([target_plan])
    state["available"] = True
    write_json(root / EVALUATION_STATE_REL, state)
    append_jsonl(
        root / EVALUATION_EVENTS_REL,
        {
            "eventType": "proof_run_receipt_recorded",
            "schemaVersion": EVALUATION_SCHEMA_VERSION,
            "recordedAt": receipt_time,
            "receipt": receipt,
            "evaluationPlanId": evaluation_plan_id,
            "planStatus": target_plan.get("status"),
        },
    )
    return {
        "status": "PASS",
        "reason": "proof_run_receipt_recorded",
        "receipt": receipt,
        "planStatus": target_plan.get("status"),
        "statePath": str(EVALUATION_STATE_REL),
        "eventsPath": str(EVALUATION_EVENTS_REL),
        "authority": "evidence_only",
    }


def fact(fact_id: str, text: str, plan: dict[str, Any] | None = None) -> dict[str, Any]:
    item = as_dict(plan)
    return {
        "factId": fact_id,
        "factKind": "evaluation_plan_evidence",
        "sourceRole": "controller",
        "sourceSurface": "evaluation_plan_surface",
        "sourceRef": f"evaluation_plan:{coerce_text(item.get('evaluationPlanId'))}" if item else str(EVALUATION_STATE_REL),
        "text": compact_text(text, 560),
        "freshnessClass": "latest_evaluation_plan_state",
        "confidence": 1.0,
        "answerAllowed": True,
    }


def limitation_payload(reason: str) -> dict[str, Any]:
    payload = {
        "surfaceId": "evaluation_plan_surface",
        "available": False,
        "freshnessClass": "missing",
        "sourceStateRefs": [str(EVALUATION_STATE_REL), str(EVALUATION_EVENTS_REL)],
        "summary": f"No compact evaluation plans are available: {reason}",
        "facts": [
            {
                "factId": "evaluation_plan:limitation",
                "factKind": "surface_limitation",
                "sourceRole": "controller",
                "sourceSurface": "evaluation_plan_surface",
                "sourceRef": str(EVALUATION_STATE_REL),
                "text": f"No compact evaluation plans are available: {reason}",
                "freshnessClass": "missing",
                "confidence": 1.0,
                "answerAllowed": True,
            }
        ],
        "omittedRefs": [],
        "claimBoundary": "Evaluation plans are evidence-only; they cannot speak, commit, mutate, schedule, restart services, or widen authority.",
        "payloadSize": {},
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


def surface_payload(base_deck: dict[str, Any] | None = None, request: dict[str, Any] | None = None) -> dict[str, Any]:
    workspace = resolve_workspace(base_deck)
    state = load_state(workspace)
    by_key = as_dict(state.get("plansByKey"))
    recent = [item for item in as_list(state.get("recentPlans")) if isinstance(item, dict)]
    plans: list[dict[str, Any]] = []
    for summary in recent[:8]:
        key = coerce_text(summary.get("planKey"))
        plan = as_dict(by_key.get(key))
        if plan:
            plans.append(plan)
    if not plans and by_key:
        plans = [as_dict(item) for item in list(by_key.values())[-8:] if isinstance(item, dict)]
    if not plans:
        return limitation_payload("evaluation-plan state has no plans")
    latest = plans[0]
    facts = [
        fact(
            "evaluation_plan:latest",
            f"Latest evaluation plan {latest.get('evaluationPlanId')} is {latest.get('status')} for proposal {latest.get('sourceProposalId')}.",
            latest,
        ),
        fact(
            "evaluation_plan:authority_boundary",
            "EvaluationPlan records proof plans and proof receipts only; P18 CommitDecision/rollback must decide any mutation.",
            latest,
        ),
        fact(
            "evaluation_plan:required_proofs",
            "Required proof hints: "
            + (", ".join(dedupe_strings([proof.get("proofHint") for proof in as_list(latest.get("requiredProofs")) if isinstance(proof, dict)], max_items=10)) or "none"),
            latest,
        ),
        fact(
            "evaluation_plan:proof_status",
            f"Plan status={latest.get('status')}; approvalRequired={bool(latest.get('approvalRequired'))}; rollbackRequired={bool(latest.get('rollbackRequired'))}.",
            latest,
        ),
    ]
    payload = {
        "surfaceId": "evaluation_plan_surface",
        "available": True,
        "freshnessClass": "latest_evaluation_plan_state",
        "sourceStateRefs": [str(EVALUATION_STATE_REL), str(EVALUATION_EVENTS_REL)],
        "summary": compact_text(state.get("summary") or facts[0].get("text"), 560),
        "facts": facts,
        "planSummaries": [plan_summary(item) for item in plans[:8]],
        "omittedRefs": [
            "evaluation_plan:raw_traces",
            "evaluation_plan:full_prompts",
            "evaluation_plan:raw_command_output",
            "evaluation_plan:full_lifecycle_events",
        ],
        "claimBoundary": "Evaluation plans are compact evidence-only records; they cannot own meaning, speech, writes, scheduling, browser/account action, commits, CFC, Imaginarium, or world-model behavior.",
        "payloadSize": {},
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


__all__ = [
    "EVALUATION_SCHEMA_VERSION",
    "EVALUATION_STATE_REL",
    "EVALUATION_EVENTS_REL",
    "build_evaluation_plan_from_candidate",
    "compile_evaluation_plans_from_proposals",
    "record_proof_run_receipt",
    "surface_payload",
    "load_state",
]
