#!/usr/bin/env python3
"""P16 controller-owned ProposalCompiler.

This compiler turns existing P15 traces and outcome records into inert proposal
candidate evidence. It does not patch code, route meaning, write durable truth,
schedule actions, or speak for ME-ANNA.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import hashlib
import json


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
PROPOSAL_SCHEMA_VERSION = "p16.proposal_compiler.v1"
PROPOSAL_STATE_REL = Path("brain") / "_state" / "lifecycle" / "proposal-candidates-state.json"
PROPOSAL_EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "proposal-candidates-events.jsonl"

OPENABLE_SURFACES = {"proposal_candidates_surface"}

STATUS_CANDIDATE_ONLY = "candidate_only"
STATUS_NEEDS_EVALUATION = "needs_evaluation"
STATUS_BLOCKED_INSUFFICIENT_EVIDENCE = "blocked_insufficient_evidence"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def compact_text(value: Any, max_chars: int = 280) -> str:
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
            text = coerce_text(raw.get("id") or raw.get("ref") or raw.get("traceId") or raw.get("factId") or raw.get("surfaceId"))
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


def trace_ref(trace: dict[str, Any]) -> dict[str, str]:
    return {
        "traceId": coerce_text(trace.get("traceId")),
        "turnId": coerce_text(trace.get("turnId")),
        "sessionKey": coerce_text(trace.get("sessionKey")),
        "compiledAt": coerce_text(trace.get("compiledAt")),
    }


def trace_surface_ids(trace: dict[str, Any]) -> list[str]:
    refs = as_dict(trace.get("surfaceRefs"))
    return dedupe_strings(as_list(refs.get("openedSurfaceIds")) + as_list(refs.get("plannedSurfaceIds")), max_items=16)


def first_surface_ref(text: str, trace: dict[str, Any]) -> str:
    if ":" in text:
        maybe = text.rsplit(":", 1)[-1].strip()
        if maybe.endswith("_surface"):
            return maybe
    for surface_id in trace_surface_ids(trace):
        if surface_id and surface_id in text:
            return surface_id
    return ""


def normalize_failure_class(value: Any) -> str:
    text = coerce_text(value)
    if not text:
        return ""
    if ":" in text:
        prefix, suffix = text.split(":", 1)
        if prefix in {"open_more_required", "surface_not_openable_yet", "missing_message_id"}:
            return prefix
        if "unsupported" in prefix or "validation" in prefix:
            return prefix
        return prefix[:80]
    lowered = text.lower()
    for marker in (
        "open_more_required",
        "surface_not_openable",
        "unsupported",
        "missing",
        "validation",
        "receipt",
        "delivery",
        "external_reference",
        "budget",
        "memory",
        "doctrine",
    ):
        if marker in lowered:
            return marker
    return compact_text(text, 80).replace(" ", "_")


def collect_trace_signals(trace: dict[str, Any], outcome_record: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    prediction = as_dict(trace.get("predictionTrace"))
    validation = as_dict(trace.get("validationTrace"))
    outcome = as_dict(trace.get("outcomeTrace"))
    hooks = as_dict(trace.get("proposalHooks"))
    credit = as_dict(trace.get("creditAssignment"))
    budget = as_dict(trace.get("budget"))
    delivery = as_dict(trace.get("deliveryRefs"))
    action = as_dict(trace.get("actionTrace"))
    outcome_awareness = as_dict(outcome_record)

    raw_failures = dedupe_strings(
        as_list(outcome.get("failureClasses"))
        + as_list(prediction.get("predictionErrors"))
        + as_list(validation.get("missingEvidence"))
        + as_list(validation.get("validationIssues"))
        + as_list(hooks.get("observedReconciliation", {}).get("conflictClasses") if isinstance(hooks.get("observedReconciliation"), dict) else []),
        max_items=32,
    )
    signals: list[dict[str, Any]] = []
    for failure in raw_failures:
        failure_class = normalize_failure_class(failure)
        if not failure_class:
            continue
        signals.append(
            {
                "source": "turn_experience_trace",
                "failureText": compact_text(failure, 240),
                "failureClass": failure_class,
                "targetSurface": first_surface_ref(failure, trace),
                "targetOwner": coerce_text(credit.get("suspectedOwner")) or "unknown_structured_failure",
            }
        )

    receipt_status = coerce_text(delivery.get("status"))
    if receipt_status in {"missing_message_id", "missing", "blocked", "failed"} or (not coerce_text(delivery.get("deliveryMessageId")) and outcome.get("delivered") is False):
        signals.append(
            {
                "source": "delivery_refs",
                "failureText": f"delivery receipt status={receipt_status or 'missing'} messageId={coerce_text(delivery.get('deliveryMessageId')) or 'missing'}",
                "failureClass": "delivery_receipt_missing_or_failed",
                "targetSurface": "delivery_receipt_surface",
                "targetOwner": "transport_receipt",
                "highSeverity": True,
            }
        )

    budget_class = coerce_text(budget.get("budgetClass"))
    if "over" in budget_class or "hard" in budget_class:
        signals.append(
            {
                "source": "budget",
                "failureText": f"budget class={budget_class}",
                "failureClass": "budget_over_target",
                "targetSurface": "budget_surface",
                "targetOwner": "budget_policy",
            }
        )

    action_names = {
        coerce_text(item.get("action"))
        for item in as_list(action.get("actions"))
        if isinstance(item, dict)
    }
    external_status = coerce_text(outcome_awareness.get("externalVerificationStatus"))
    if "search_fetch" in action_names and external_status in {"not_substantively_verified", "failed", "attempted"}:
        signals.append(
            {
                "source": "outcome_awareness",
                "failureText": f"external reference outcome={external_status}",
                "failureClass": "external_reference_verification_gap",
                "targetSurface": "external_reference_surface",
                "targetOwner": "external_reference",
            }
        )

    writes = as_list(outcome_awareness.get("writeResults"))
    if any(isinstance(item, dict) and coerce_text(item.get("status")).lower() in {"fail", "failed", "missing"} for item in writes):
        signals.append(
            {
                "source": "outcome_awareness",
                "failureText": "controller write result failed or was missing",
                "failureClass": "write_contract_result_gap",
                "targetSurface": "memory_spine_surface",
                "targetOwner": "memory_write_or_doctrine_write",
                "highSeverity": True,
            }
        )

    if hooks.get("available") is True and coerce_text(hooks.get("proposedUpdateClass")):
        signals.append(
            {
                "source": "proposal_hooks",
                "failureText": coerce_text(hooks.get("proposedUpdateClass")),
                "failureClass": coerce_text(hooks.get("proposedUpdateClass")),
                "targetSurface": coerce_text(hooks.get("candidateTarget")) if coerce_text(hooks.get("candidateTarget")).endswith("_surface") else "",
                "targetOwner": coerce_text(hooks.get("candidateTarget")) or coerce_text(credit.get("suspectedOwner")) or "proposal_hook",
            }
        )

    deduped: list[dict[str, Any]] = []
    seen: set[str] = set()
    for signal in signals:
        key = stable_hash(
            {
                "failureClass": signal.get("failureClass"),
                "targetOwner": signal.get("targetOwner"),
                "targetSurface": signal.get("targetSurface"),
                "failureText": signal.get("failureText"),
            }
        )
        if key in seen:
            continue
        seen.add(key)
        deduped.append(signal)
    return deduped


def classify_candidate_update(signal: dict[str, Any]) -> str:
    failure_class = coerce_text(signal.get("failureClass"))
    target = coerce_text(signal.get("targetOwner"))
    if failure_class == "open_more_required" or "surface_requirement" in failure_class:
        return "surface_requirement_reconciliation"
    if "surface_not_openable" in failure_class:
        return "surface_adapter_or_openability"
    if "external_reference" in failure_class or target == "external_reference":
        return "external_reference_backend_or_query"
    if "delivery" in failure_class or "receipt" in failure_class or target == "transport_receipt":
        return "delivery_receipt_persistence"
    if "budget" in failure_class:
        return "budget_context_diet_advisory"
    if "write" in failure_class or "memory" in failure_class or "doctrine" in failure_class:
        return "write_contract_or_outcome_awareness"
    if "validation" in failure_class or "unsupported" in failure_class or "missing" in failure_class:
        return "support_contract_validation"
    return "trace_observed_failure_review"


def classify_risk(signal: dict[str, Any], update_kind: str) -> str:
    if signal.get("highSeverity") is True:
        return "high"
    if update_kind in {"delivery_receipt_persistence", "write_contract_or_outcome_awareness"}:
        return "high"
    if update_kind in {"external_reference_backend_or_query", "surface_adapter_or_openability", "support_contract_validation"}:
        return "medium"
    if update_kind == "budget_context_diet_advisory":
        return "low"
    return "medium"


def mutation_boundary_for_update(update_kind: str) -> str:
    if update_kind == "delivery_receipt_persistence":
        return "transport_receipt_persistence_only"
    if update_kind == "external_reference_backend_or_query":
        return "read_only_external_reference_only"
    if update_kind == "surface_requirement_reconciliation":
        return "surface_opening_policy_only"
    if update_kind == "budget_context_diet_advisory":
        return "budget_observation_and_context_pack_only"
    if update_kind == "write_contract_or_outcome_awareness":
        return "write_contract_controller_path_only"
    return "proposal_evaluation_required_before_any_mutation"


def base_confidence(signal: dict[str, Any]) -> float:
    source = coerce_text(signal.get("source"))
    if source in {"turn_experience_trace", "outcome_awareness"}:
        return 0.68
    if source == "delivery_refs":
        return 0.74
    if source == "proposal_hooks":
        return 0.62
    return 0.52


def build_candidate_from_signal(
    trace: dict[str, Any],
    signal: dict[str, Any],
    *,
    existing: dict[str, Any] | None = None,
    compiled_at: str | None = None,
) -> dict[str, Any]:
    update_kind = classify_candidate_update(signal)
    risk_tier = classify_risk(signal, update_kind)
    target_surface = coerce_text(signal.get("targetSurface"))
    target_owner = coerce_text(signal.get("targetOwner")) or "unknown_structured_failure"
    recurrence_key = coerce_text(as_dict(trace.get("creditAssignment")).get("recurrenceKey")) or stable_hash(
        {
            "failureClass": signal.get("failureClass"),
            "targetOwner": target_owner,
            "targetSurface": target_surface,
        }
    )[:24]
    dedupe_key = stable_hash(
        {
            "recurrenceKey": recurrence_key,
            "failureClass": signal.get("failureClass"),
            "targetOwner": target_owner,
            "targetSurface": target_surface,
            "updateKind": update_kind,
        }
    )[:32]
    prior = as_dict(existing)
    prior_refs = [
        item
        for item in as_list(prior.get("sourceTraceRefs"))
        if isinstance(item, dict)
    ]
    current_ref = trace_ref(trace)
    current_trace_id = coerce_text(current_ref.get("traceId"))
    already_seen = any(coerce_text(item.get("traceId")) == current_trace_id for item in prior_refs)
    source_refs = prior_refs if already_seen else [*prior_refs, current_ref]
    source_refs = source_refs[-12:]
    occurrence_count = max(len(source_refs), int(prior.get("occurrenceCount") or 0))
    if not already_seen:
        occurrence_count = max(occurrence_count, int(prior.get("occurrenceCount") or 0) + 1 if prior else 1)
    high_severity = bool(signal.get("highSeverity")) or risk_tier == "high"
    evidence_present = bool(current_trace_id or source_refs)
    if not evidence_present:
        status = STATUS_BLOCKED_INSUFFICIENT_EVIDENCE
    elif high_severity or occurrence_count >= 2:
        status = STATUS_NEEDS_EVALUATION
    else:
        status = STATUS_CANDIDATE_ONLY
    confidence = min(0.95, base_confidence(signal) + 0.08 * max(0, occurrence_count - 1) + (0.08 if high_severity else 0.0))
    target_module = target_surface or target_owner
    failure_class = coerce_text(signal.get("failureClass")) or "unknown_structured_failure"
    problem = compact_text(signal.get("failureText") or failure_class, 360)
    candidate = {
        "kind": "ProposalCandidate",
        "schemaVersion": PROPOSAL_SCHEMA_VERSION,
        "proposalId": "prop-" + dedupe_key[:16],
        "createdAt": coerce_text(prior.get("createdAt")) or (compiled_at or now_iso()),
        "lastObservedAt": compiled_at or now_iso(),
        "sourceTraceRefs": source_refs,
        "recurrenceKey": recurrence_key,
        "failureClass": failure_class,
        "targetOwner": target_owner,
        "targetSurface": target_surface,
        "targetModule": target_module,
        "candidateUpdateKind": update_kind,
        "problemStatement": problem,
        "proposedChangeSummary": compact_text(f"Evaluate a controller-owned repair for {update_kind} based on {failure_class}.", 320),
        "expectedEffect": compact_text(f"Reduce recurrence of {failure_class} without widening semantic or action authority.", 260),
        "riskTier": risk_tier,
        "authorityBoundary": "ProposalCompiler is evidence-only; EvaluationPlan and CommitDecision must approve any later mutation.",
        "approvalRequired": risk_tier in {"high"} or update_kind in {"write_contract_or_outcome_awareness"},
        "proofHints": proof_hints_for_update(update_kind, signal, trace),
        "forbiddenRegressionHints": [
            "no_prompt_word_semantic_ownership",
            "no_visible_output_contamination",
            "no_organ_speech_or_authority_widening",
            "no_unapproved_mutation",
        ],
        "rollbackRequiredHint": risk_tier in {"medium", "high"},
        "mutationBoundary": mutation_boundary_for_update(update_kind),
        "status": status,
        "confidence": round(confidence, 3),
        "dedupeKey": dedupe_key,
        "occurrenceCount": occurrence_count,
        "highSeverity": high_severity,
        "futureBacktraceSlots": {
            "evaluationPlan": {
                "requiredProofHints": proof_hints_for_update(update_kind, signal, trace),
                "forbiddenRegressionHints": [
                    "no_prompt_word_semantic_ownership",
                    "no_visible_output_contamination",
                ],
            },
            "commitDecision": {
                "riskTier": risk_tier,
                "mutationBoundary": mutation_boundary_for_update(update_kind),
                "approvalRequired": risk_tier == "high",
                "rollbackRequired": risk_tier in {"medium", "high"},
            },
            "operatorEvolutionContract": {
                "operatorRequestRefs": dedupe_strings(as_list(as_dict(trace.get("validationTrace")).get("operatorRequestRefs")), max_items=8),
                "experimentHypothesis": compact_text(f"If {update_kind} is repaired, {failure_class} should recur less often.", 220),
            },
            "imaginarium": {
                "failedTurnRefs": dedupe_strings([coerce_text(trace.get("turnId"))], max_items=4),
                "ideaSourceRefs": dedupe_strings(as_list(as_dict(trace.get("imaginariumRefs")).get("refs")), max_items=8),
                "curiosityPressureRef": "proposal_candidate:" + dedupe_key[:16],
            },
            "temporalPrior": {
                "recurrenceKey": recurrence_key,
                "salience": (as_dict(trace.get("temporalPriorFeatureVector")) or as_dict(trace.get("cfcFeatureVector"))).get("salience"),
                "pressure": (as_dict(trace.get("temporalPriorFeatureVector")) or as_dict(trace.get("cfcFeatureVector"))).get("repeatedFailurePressure"),
                "freshness": coerce_text(trace.get("compiledAt")),
                "confidenceDrift": (as_dict(trace.get("temporalPriorFeatureVector")) or as_dict(trace.get("cfcFeatureVector"))).get("confidenceDrift"),
            },
            "cfc": {
                "recurrenceKey": recurrence_key,
                "salience": (as_dict(trace.get("temporalPriorFeatureVector")) or as_dict(trace.get("cfcFeatureVector"))).get("salience"),
                "pressure": (as_dict(trace.get("temporalPriorFeatureVector")) or as_dict(trace.get("cfcFeatureVector"))).get("repeatedFailurePressure"),
                "freshness": coerce_text(trace.get("compiledAt")),
                "confidenceDrift": (as_dict(trace.get("temporalPriorFeatureVector")) or as_dict(trace.get("cfcFeatureVector"))).get("confidenceDrift"),
            },
            "dreamerLite": {
                "candidateAction": {
                    "action": "evaluate_proposal",
                    "candidateUpdateKind": update_kind,
                    "targetModule": target_module,
                },
                "worldModelTupleRef": as_dict(trace.get("worldModelTuple")).get("kind") or "",
            },
            "dreamerV3": {
                "experienceTupleReady": bool(as_dict(trace.get("worldModelTuple"))),
                "activatesLearnedWorldModel": False,
            },
        },
        "authority": {
            "role": "proposal_evidence_only",
            "maySpeak": False,
            "mayCommit": False,
            "mayMutate": False,
            "semanticOwner": False,
        },
    }
    candidate["candidateHash"] = stable_hash(
        {
            key: value
            for key, value in candidate.items()
            if key not in {"lastObservedAt", "candidateHash"}
        }
    )
    return candidate


def proof_hints_for_update(update_kind: str, signal: dict[str, Any], trace: dict[str, Any]) -> list[str]:
    hints = ["focused_regression_for_recurrence_key"]
    if update_kind == "surface_requirement_reconciliation":
        hints.append("surface_opening_required_vs_optional_fixture")
    elif update_kind == "delivery_receipt_persistence":
        hints.append("telegram_receipt_persistence_fixture")
    elif update_kind == "external_reference_backend_or_query":
        hints.append("external_reference_receipt_fetch_fixture")
    elif update_kind == "budget_context_diet_advisory":
        hints.append("budget_audit_soft_over_target_fixture")
    elif update_kind == "write_contract_or_outcome_awareness":
        hints.append("write_contract_result_fixture")
    elif update_kind == "support_contract_validation":
        hints.append("claim_ledger_support_contract_fixture")
    surface = coerce_text(signal.get("targetSurface"))
    if surface:
        hints.append(f"surface_fixture:{surface}")
    turn_id = coerce_text(trace.get("turnId"))
    if turn_id:
        hints.append(f"replay_turn:{turn_id}")
    return dedupe_strings(hints, max_items=10)


def load_state(workspace: Path | None = None) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    state = read_json(root / PROPOSAL_STATE_REL)
    if state:
        return state
    return {
        "kind": "ProposalCompilerState",
        "schemaVersion": PROPOSAL_SCHEMA_VERSION,
        "available": False,
        "lastUpdatedAt": "",
        "statePath": str(PROPOSAL_STATE_REL),
        "eventsPath": str(PROPOSAL_EVENTS_REL),
        "latestCandidateIds": [],
        "candidatesByDedupeKey": {},
        "recentCandidates": [],
        "summary": "No proposal candidates have been compiled yet.",
        "authorityBoundary": "Proposal candidates are evidence-only and cannot mutate behavior without later evaluation and commit.",
    }


def persist_proposal_candidates_from_trace(
    workspace: Path,
    trace: dict[str, Any],
    *,
    outcome_record: dict[str, Any] | None = None,
    compiled_at: str | None = None,
) -> dict[str, Any]:
    root = Path(workspace)
    trace_payload = as_dict(trace)
    signals = collect_trace_signals(trace_payload, outcome_record=outcome_record)
    if not signals:
        return {
            "status": "SKIP",
            "reason": "no_proposal_candidate_signals",
            "compiledAt": compiled_at or now_iso(),
            "candidates": [],
            "statePath": str(PROPOSAL_STATE_REL),
            "eventsPath": str(PROPOSAL_EVENTS_REL),
            "authority": "evidence_only",
        }
    compiled = compiled_at or now_iso()
    state = load_state(root)
    by_key = as_dict(state.get("candidatesByDedupeKey"))
    candidates: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    for signal in signals:
        update_kind = classify_candidate_update(signal)
        recurrence_key = coerce_text(as_dict(trace_payload.get("creditAssignment")).get("recurrenceKey")) or stable_hash(signal)[:24]
        dedupe_key = stable_hash(
            {
                "recurrenceKey": recurrence_key,
                "failureClass": signal.get("failureClass"),
                "targetOwner": signal.get("targetOwner"),
                "targetSurface": signal.get("targetSurface"),
                "updateKind": update_kind,
            }
        )[:32]
        candidate = build_candidate_from_signal(
            trace_payload,
            signal,
            existing=as_dict(by_key.get(dedupe_key)),
            compiled_at=compiled,
        )
        previous_hash = coerce_text(as_dict(by_key.get(dedupe_key)).get("candidateHash"))
        by_key[dedupe_key] = candidate
        candidates.append(candidate)
        if previous_hash != candidate.get("candidateHash"):
            events.append(
                {
                    "eventType": "proposal_candidate_compiled",
                    "schemaVersion": PROPOSAL_SCHEMA_VERSION,
                    "compiledAt": compiled,
                    "candidate": candidate,
                }
            )
    recent = [
        item
        for item in as_list(state.get("recentCandidates"))
        if isinstance(item, dict)
        and coerce_text(item.get("dedupeKey")) not in {coerce_text(candidate.get("dedupeKey")) for candidate in candidates}
    ]
    recent = [candidate_summary(candidate) for candidate in candidates] + recent
    new_state = {
        "kind": "ProposalCompilerState",
        "schemaVersion": PROPOSAL_SCHEMA_VERSION,
        "available": True,
        "lastUpdatedAt": compiled,
        "statePath": str(PROPOSAL_STATE_REL),
        "eventsPath": str(PROPOSAL_EVENTS_REL),
        "latestCandidateIds": [coerce_text(candidate.get("proposalId")) for candidate in candidates],
        "candidatesByDedupeKey": by_key,
        "recentCandidates": recent[:40],
        "summary": summarize_candidates(candidates),
        "authorityBoundary": "Proposal candidates are evidence-only and cannot mutate behavior without later EvaluationPlan and CommitDecision approval.",
    }
    write_json(root / PROPOSAL_STATE_REL, new_state)
    for event in events:
        append_jsonl(root / PROPOSAL_EVENTS_REL, event)
    return {
        "status": "PASS",
        "reason": "proposal_candidates_compiled",
        "compiledAt": compiled,
        "candidateCount": len(candidates),
        "eventCount": len(events),
        "candidates": candidates,
        "statePath": str(PROPOSAL_STATE_REL),
        "eventsPath": str(PROPOSAL_EVENTS_REL),
        "authority": "evidence_only",
    }


def candidate_summary(candidate: dict[str, Any]) -> dict[str, Any]:
    return {
        "proposalId": coerce_text(candidate.get("proposalId")),
        "dedupeKey": coerce_text(candidate.get("dedupeKey")),
        "status": coerce_text(candidate.get("status")),
        "failureClass": coerce_text(candidate.get("failureClass")),
        "targetOwner": coerce_text(candidate.get("targetOwner")),
        "targetSurface": coerce_text(candidate.get("targetSurface")),
        "candidateUpdateKind": coerce_text(candidate.get("candidateUpdateKind")),
        "riskTier": coerce_text(candidate.get("riskTier")),
        "occurrenceCount": candidate.get("occurrenceCount"),
        "confidence": candidate.get("confidence"),
        "lastObservedAt": coerce_text(candidate.get("lastObservedAt")),
    }


def summarize_candidates(candidates: list[dict[str, Any]]) -> str:
    if not candidates:
        return "No proposal candidates have been compiled yet."
    parts = []
    for candidate in candidates[:4]:
        parts.append(
            f"{candidate.get('proposalId')} {candidate.get('status')} {candidate.get('candidateUpdateKind')} for {candidate.get('failureClass')}"
        )
    return compact_text("; ".join(parts), 520)


def fact(fact_id: str, text: str, candidate: dict[str, Any] | None = None) -> dict[str, Any]:
    item = as_dict(candidate)
    return {
        "factId": fact_id,
        "factKind": "proposal_candidate_evidence",
        "sourceRole": "controller",
        "sourceSurface": "proposal_candidates_surface",
        "sourceRef": f"proposal_candidate:{coerce_text(item.get('proposalId'))}" if item else str(PROPOSAL_STATE_REL),
        "text": compact_text(text, 520),
        "freshnessClass": "latest_compiler_state",
        "confidence": item.get("confidence") if isinstance(item.get("confidence"), (int, float)) else 1.0,
        "answerAllowed": True,
    }


def limitation_payload(reason: str) -> dict[str, Any]:
    payload = {
        "surfaceId": "proposal_candidates_surface",
        "available": False,
        "freshnessClass": "missing",
        "sourceStateRefs": [str(PROPOSAL_STATE_REL), str(PROPOSAL_EVENTS_REL)],
        "summary": f"No compact proposal candidates are available: {reason}",
        "facts": [
            {
                "factId": "proposal_candidates:limitation",
                "factKind": "surface_limitation",
                "sourceRole": "controller",
                "sourceSurface": "proposal_candidates_surface",
                "sourceRef": str(PROPOSAL_STATE_REL),
                "text": f"No compact proposal candidates are available: {reason}",
                "freshnessClass": "missing",
                "confidence": 1.0,
                "answerAllowed": True,
            }
        ],
        "omittedRefs": [],
        "claimBoundary": "Proposal candidates are evidence-only; they cannot speak, commit, mutate, schedule, or widen authority.",
        "payloadSize": {},
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


def surface_payload(base_deck: dict[str, Any] | None = None, request: dict[str, Any] | None = None) -> dict[str, Any]:
    workspace = resolve_workspace(base_deck)
    state = load_state(workspace)
    by_key = as_dict(state.get("candidatesByDedupeKey"))
    recent_summaries = [
        item
        for item in as_list(state.get("recentCandidates"))
        if isinstance(item, dict)
    ]
    candidates: list[dict[str, Any]] = []
    for summary in recent_summaries[:8]:
        dedupe_key = coerce_text(summary.get("dedupeKey"))
        candidate = as_dict(by_key.get(dedupe_key))
        if candidate:
            candidates.append(candidate)
    if not candidates and by_key:
        candidates = [as_dict(item) for item in list(by_key.values())[-8:] if isinstance(item, dict)]
    if not candidates:
        return limitation_payload("compiler state has no candidates")
    latest = candidates[0]
    facts = [
        fact(
            "proposal_candidates:latest",
            f"Latest proposal candidate {latest.get('proposalId')} is {latest.get('status')} for {latest.get('candidateUpdateKind')} / {latest.get('failureClass')}.",
            latest,
        ),
        fact(
            "proposal_candidates:authority_boundary",
            "ProposalCompiler records inert candidates only; P17 EvaluationPlan and P18 CommitDecision/rollback must approve any later mutation.",
            latest,
        ),
        fact(
            "proposal_candidates:proof_hints",
            "Latest candidate proof hints: " + (", ".join(dedupe_strings(latest.get("proofHints"), max_items=8)) or "none"),
            latest,
        ),
    ]
    if len(candidates) > 1:
        facts.append(
            fact(
                "proposal_candidates:recent_summary",
                "Recent proposal candidates: "
                + "; ".join(
                    f"{item.get('proposalId')}:{item.get('status')}:{item.get('candidateUpdateKind')}"
                    for item in candidates[:5]
                ),
                latest,
            )
        )
    payload = {
        "surfaceId": "proposal_candidates_surface",
        "available": True,
        "freshnessClass": "latest_compiler_state",
        "sourceStateRefs": [str(PROPOSAL_STATE_REL), str(PROPOSAL_EVENTS_REL)],
        "summary": compact_text(state.get("summary") or facts[0].get("text"), 520),
        "facts": facts,
        "candidateSummaries": [candidate_summary(item) for item in candidates[:8]],
        "omittedRefs": ["proposal_candidates:raw_traces", "proposal_candidates:full_prompts", "proposal_candidates:full_candidate_payloads"],
        "claimBoundary": "Proposal candidates are compact evidence-only records; they cannot own meaning, speech, writes, scheduling, browser/account action, commits, CFC, Imaginarium, or world-model behavior.",
        "payloadSize": {},
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


__all__ = [
    "PROPOSAL_SCHEMA_VERSION",
    "PROPOSAL_STATE_REL",
    "PROPOSAL_EVENTS_REL",
    "build_candidate_from_signal",
    "collect_trace_signals",
    "persist_proposal_candidates_from_trace",
    "surface_payload",
]
