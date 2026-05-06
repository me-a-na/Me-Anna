#!/usr/bin/env python3
"""P15 controller-owned turn experience trace compiler.

This module records compact evidence about a turn. It does not own semantic
meaning, speech, surface opening, writes, actions, or learning.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import copy
import hashlib
import json


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
TRACE_SCHEMA_VERSION = "p15.turn_experience_trace.v1"
TRACE_STATE_REL = Path("brain") / "_state" / "lifecycle" / "turn-experience-trace-state.json"
TRACE_EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "turn-experience-traces.jsonl"

TRACE_SURFACES = {
    "prediction_trace_surface",
    "attention_trace_surface",
    "turn_experience_trace_surface",
}

ALLOWED_ACTION_TAXONOMY = (
    "answer",
    "clarify",
    "open_surface",
    "search_fetch",
    "browser_inspect",
    "external_action_contract",
    "external_action_execute",
    "operator_evolution_contract",
    "context_attention",
    "imaginarium_trace",
    "write_memory",
    "write_doctrine",
    "schedule",
    "propose",
    "workbench_task_prepare",
    "workbench_trajectory_record",
    "noop",
)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return float(default)


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def compact_text(value: Any, max_chars: int = 220) -> str:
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
            text = coerce_text(raw.get("surfaceId") or raw.get("factId") or raw.get("id") or raw.get("ref") or raw.get("key"))
        else:
            text = coerce_text(raw)
        if not text or text in seen:
            continue
        seen.add(text)
        out.append(text)
        if len(out) >= max_items:
            break
    return out


def sha256_text(value: Any) -> str:
    return hashlib.sha256(coerce_text(value).encode("utf-8", errors="replace")).hexdigest()


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def stable_hash(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def payload_size(value: Any) -> dict[str, int]:
    text = canonical_json(value)
    return {"chars": len(text), "approxTokens": max(1, len(text) // 4) if text else 0}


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
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def append_jsonl(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n")


def parse_iso(value: Any) -> datetime | None:
    text = coerce_text(value)
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text).astimezone(timezone.utc)
    except Exception:
        return None


def resolve_workspace(value: Any = None) -> Path:
    base = as_dict(value)
    catalog = as_dict(base.get("sourceCatalog"))
    workspace = coerce_text(catalog.get("workspace") or base.get("workspace") or base.get("workspaceRoot"))
    return Path(workspace) if workspace else WORKSPACE_ROOT


def shadow_from_bundle(bundle: dict[str, Any]) -> dict[str, Any]:
    evidence = as_dict(bundle.get("turnUnderstandingEvidence"))
    return as_dict(evidence.get("mainCtlShadow"))


def selected_evidence_deck(bundle: dict[str, Any], shadow: dict[str, Any]) -> dict[str, Any]:
    for owner in (
        shadow,
        as_dict(bundle.get("turnUnderstandingEvidence")),
        bundle,
    ):
        deck = as_dict(owner.get("selectedEvidenceDeck"))
        if deck:
            return deck
    base_deck = as_dict(shadow.get("baseDeck"))
    return as_dict(base_deck.get("selectedEvidenceDeckMeta"))


def universal_contract(bundle: dict[str, Any], shadow: dict[str, Any]) -> dict[str, Any]:
    for owner in (
        bundle,
        as_dict(bundle.get("turnUnderstandingEvidence")),
        shadow,
    ):
        contract = as_dict(owner.get("universalTurnContract"))
        if contract:
            return contract
    return {}


def universal_validation(bundle: dict[str, Any], shadow: dict[str, Any]) -> dict[str, Any]:
    for owner in (
        bundle,
        as_dict(bundle.get("turnUnderstandingEvidence")),
        shadow,
    ):
        validation = as_dict(owner.get("universalTurnContractValidation"))
        if validation:
            return validation
    return {}


def turn_orientation(bundle: dict[str, Any], shadow: dict[str, Any]) -> dict[str, Any]:
    for owner in (bundle, as_dict(bundle.get("turnUnderstandingEvidence")), shadow):
        frame = as_dict(owner.get("turnOrientationFrame"))
        if frame:
            return frame
    return {}


def surface_open_request(shadow: dict[str, Any]) -> dict[str, Any]:
    plan = as_dict(shadow.get("evidencePlan"))
    request = as_dict(plan.get("surfaceOpenRequest"))
    if request:
        return request
    return as_dict(shadow.get("surfaceOpenRequest"))


def collect_status(value: dict[str, Any], *keys: str) -> str:
    for key in keys:
        text = coerce_text(value.get(key))
        if text:
            return text
    return ""


def collect_issues(*values: Any, max_items: int = 36) -> list[str]:
    out: list[str] = []
    for value in values:
        if isinstance(value, dict):
            for key in (
                "issues",
                "errors",
                "warnings",
                "validationIssues",
                "missingEvidence",
                "surfaceOpenFailures",
                "predictionErrors",
                "repairReasons",
            ):
                for item in as_list(value.get(key)):
                    text = coerce_text(item)
                    if text and text not in out:
                        out.append(text)
        elif isinstance(value, list):
            for item in value:
                text = coerce_text(item)
                if text and text not in out:
                    out.append(text)
        elif coerce_text(value):
            text = coerce_text(value)
            if text not in out:
                out.append(text)
        if len(out) >= max_items:
            break
    return out[:max_items]


def collect_state_refs(bundle: dict[str, Any]) -> list[str]:
    refs: list[str] = []
    for key, prefix in (
        ("turnId", "turn-state"),
        ("inventoryId", "canonical-self-inventory"),
        ("contextInventoryId", "operator-context-inventory"),
        ("selfObjectGraphId", "self-object-graph"),
        ("compactSelfMapId", "compact-self-map"),
    ):
        text = coerce_text(bundle.get(key))
        if text:
            refs.append(f"{prefix}:{text}")
    frame = as_dict(bundle.get("currentMeAnnaVisibleFrame"))
    frame_id = coerce_text(frame.get("frameId"))
    if frame_id:
        refs.append(f"visible-frame:{frame_id}")
    return dedupe_strings(refs)


def collect_surface_refs(selected_deck: dict[str, Any], request: dict[str, Any], orientation: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    requested = dedupe_strings(as_list(request.get("surfaceIds")) + as_list(request.get("requestedSurfaceIds")))
    opened = dedupe_strings(as_list(selected_deck.get("openedSurfaceIds")) + as_list(selected_deck.get("selectedSurfaceIds")))
    planned = dedupe_strings(as_list(orientation.get("selectedTruthSurfaces")) + as_list(contract.get("selectedTruthSurfaces")))
    skipped = dedupe_strings(
        as_list(selected_deck.get("invalidSurfaceIds"))
        + as_list(selected_deck.get("notOpenableSurfaceIds"))
        + as_list(request.get("invalidSurfaceIds"))
        + as_list(request.get("notOpenableSurfaceIds"))
        + as_list(selected_deck.get("surfaceOpenFailures"))
    )
    return {
        "plannedSurfaceIds": planned,
        "requestedSurfaceIds": requested,
        "openedSurfaceIds": opened,
        "skippedSurfaceRefs": skipped,
    }


def collect_delivery_refs(bundle: dict[str, Any]) -> dict[str, Any]:
    receipt = as_dict(bundle.get("telegramDeliveryReceipt"))
    frame = as_dict(bundle.get("currentMeAnnaVisibleFrame"))
    return {
        "status": coerce_text(bundle.get("deliveryReceiptStatus") or receipt.get("status")),
        "channel": coerce_text(bundle.get("sourceChannel") or receipt.get("channel") or frame.get("channel")),
        "deliveryMessageId": coerce_text(bundle.get("deliveryMessageId") or bundle.get("telegramDeliveryMessageId") or receipt.get("deliveryMessageId") or frame.get("deliveryMessageId") or frame.get("messageId")),
        "sourceMessageId": coerce_text(receipt.get("sourceMessageId") or frame.get("sourceMessageId")),
        "deliveredAt": coerce_text(receipt.get("deliveredAt") or frame.get("deliveredAt")),
        "textSha256": coerce_text(receipt.get("textSha256") or receipt.get("sentTextSha256") or bundle.get("finalVisibleTextSha256")),
    }


def collect_budget_metadata(bundle: dict[str, Any], shadow: dict[str, Any]) -> dict[str, Any]:
    planner = as_dict(shadow.get("plannerMeta"))
    synth = as_dict(shadow.get("synthMeta"))
    budget = as_dict(shadow.get("budgetAudit") or shadow.get("callBudget") or bundle.get("budgetAudit"))
    return {
        "source": "existing_turn_state_only",
        "plannerInputTokens": planner.get("inputTokens") or as_dict(planner.get("usage")).get("input"),
        "synthInputTokens": synth.get("inputTokens") or as_dict(synth.get("usage")).get("input"),
        "budgetClass": coerce_text(budget.get("budgetClass") or planner.get("budgetClass") or synth.get("budgetClass")),
        "rawUsageStored": False,
    }


def build_prediction_trace(bundle: dict[str, Any], shadow: dict[str, Any], refs: dict[str, Any]) -> dict[str, Any]:
    contract = universal_contract(bundle, shadow)
    validation = universal_validation(bundle, shadow)
    orientation = turn_orientation(bundle, shadow)
    selected_deck = selected_evidence_deck(bundle, shadow)
    request = surface_open_request(shadow)
    visible_validation = as_dict(bundle.get("visibleAnswerValidation") or shadow.get("visibleAnswerValidation"))
    source_contract = as_dict(bundle.get("finalVisibleOutputSourceContract") or shadow.get("finalVisibleOutputSourceContract"))
    main_decision = as_dict(shadow.get("mainCtlDecision"))
    intent = (
        coerce_text(contract.get("primaryIntent"))
        or coerce_text(contract.get("semanticFamily"))
        or coerce_text(orientation.get("orientationClass"))
        or coerce_text(main_decision.get("family"))
        or coerce_text(bundle.get("semanticFamily"))
    )
    prediction_errors = collect_issues(
        validation,
        visible_validation,
        as_dict(shadow.get("validation")),
        selected_deck,
        as_list(bundle.get("missingEvidence")),
        as_list(source_contract.get("issues")),
    )
    repair_actions = collect_issues(
        as_dict(bundle.get("surfaceNeedEscalation")),
        as_dict(shadow.get("surfaceNeedEscalation")),
        as_dict(bundle.get("visibleAnswerRepair")),
        as_dict(shadow.get("visibleAnswerRepair")),
        source_contract.get("replacementReason"),
        visible_validation.get("repairReason"),
    )
    predicted_source = {
        "sourceKind": coerce_text(source_contract.get("sourceKind") or bundle.get("visibleAnswerSourceKind")),
        "sourcePath": coerce_text(source_contract.get("sourcePath") or bundle.get("visibleAnswerSourcePath")),
        "textSha256": coerce_text(source_contract.get("textSha256") or bundle.get("finalVisibleTextSha256")),
    }
    referents = {
        "status": coerce_text(as_dict(contract.get("referentBinding")).get("status") or as_dict(orientation.get("referentBinding")).get("status")),
        "primaryFrameId": coerce_text(as_dict(contract.get("referentBinding")).get("primaryFrameId") or as_dict(bundle.get("activeReferent")).get("frameId")),
        "visibleHistoryFrameIds": dedupe_strings(as_list(contract.get("visibleHistoryFrameIds")) + as_list(orientation.get("visibleHistoryFrameIds")), max_items=8),
        "activeReferentId": coerce_text(as_dict(bundle.get("activeReferent")).get("referentId")),
    }
    update_candidates = [
        f"candidate:{item}"
        for item in prediction_errors[:8]
        if any(marker in item for marker in ("open_more_required", "validation", "mismatch", "unsupported", "missing"))
    ]
    trace = {
        "kind": "PredictionTrace",
        "schemaVersion": TRACE_SCHEMA_VERSION,
        "traceId": "",
        "turnId": coerce_text(bundle.get("turnId")),
        "predictedIntent": intent,
        "predictedReferents": referents,
        "predictedTruthSurfaces": refs.get("plannedSurfaceIds", []),
        "predictedAnswerSource": predicted_source,
        "validatorOutcome": {
            "universal": collect_status(validation, "status", "result", "validationStatus"),
            "visible": collect_status(visible_validation, "status", "result", "validationStatus"),
            "shadow": collect_status(as_dict(shadow.get("validation")), "status", "result", "validationStatus"),
            "finalSource": collect_status(source_contract, "status", "validationStatus"),
        },
        "predictionErrors": prediction_errors,
        "repairActions": repair_actions,
        "modelUpdateCandidates": update_candidates,
    }
    trace["traceId"] = "pred-" + stable_hash(trace)[:16]
    return trace


def build_attention_trace(bundle: dict[str, Any], shadow: dict[str, Any], refs: dict[str, Any]) -> dict[str, Any]:
    orientation = turn_orientation(bundle, shadow)
    contract = universal_contract(bundle, shadow)
    request = surface_open_request(shadow)
    selected_deck = selected_evidence_deck(bundle, shadow)
    active_workspace = as_dict(bundle.get("activeSelfWorkspace"))
    organ_profile = as_dict(bundle.get("organAttentionProfile"))
    reason = (
        coerce_text(request.get("reason") or request.get("visibleAnswerScopeHint"))
        or coerce_text(orientation.get("answerDisposition"))
        or coerce_text(contract.get("answerScope"))
        or coerce_text(as_dict(shadow.get("evidencePlan")).get("visibleAnswerScopeHint"))
    )
    outcome = "opened_required_surfaces" if refs.get("openedSurfaceIds") else "no_extra_surface_opened"
    failures = collect_issues(selected_deck.get("surfaceOpenFailures"), request.get("notOpenableSurfaceIds"), selected_deck.get("notOpenableSurfaceIds"))
    if failures:
        outcome = "surface_opening_limited"
    trace = {
        "kind": "AttentionTrace",
        "schemaVersion": TRACE_SCHEMA_VERSION,
        "traceId": "",
        "turnId": coerce_text(bundle.get("turnId")),
        "selectedSelfDomains": dedupe_strings(as_list(orientation.get("selectedSelfDomains")) + as_list(contract.get("selectedSelfDomains")) + as_list(active_workspace.get("selectedSelfDomains"))),
        "selectedOrgans": dedupe_strings(as_list(orientation.get("selectedOrgans")) + as_list(contract.get("selectedOrgans")) + as_list(organ_profile.get("selectedOrgans"))),
        "selectedWhatTags": dedupe_strings(as_list(orientation.get("selectedWhatTags")) + as_list(contract.get("selectedWhatTags")) + as_list(active_workspace.get("selectedWhatTags"))),
        "selectedGraphNodeIds": dedupe_strings(as_list(orientation.get("selectedGraphNodeIds")) + as_list(contract.get("selectedGraphNodeIds")) + as_list(selected_deck.get("selectedGraphNodeIds"))),
        "openedSurfaces": refs.get("openedSurfaceIds", []),
        "skippedSurfaces": refs.get("skippedSurfaceRefs", []),
        "attentionReason": compact_text(reason, 360),
        "attentionOutcome": outcome,
    }
    trace["traceId"] = "att-" + stable_hash(trace)[:16]
    return trace


def classify_failure_owner(failure_classes: list[str]) -> tuple[str, float]:
    if not failure_classes:
        return "none_observed", 0.0
    joined = " ".join(failure_classes)
    if "open_more_required" in joined or "surface" in joined:
        return "surface_opening_or_evidence_selection", 0.64
    if "receipt" in joined or "delivery" in joined or "telegram" in joined:
        return "transport_receipt", 0.66
    if "final" in joined or "visible" in joined or "source" in joined:
        return "final_visible_contract", 0.62
    if "claim" in joined or "unsupported" in joined or "validation" in joined:
        return "main_ctl_validation", 0.58
    return "unknown_structured_failure", 0.42


def build_action_trace(bundle: dict[str, Any], shadow: dict[str, Any], refs: dict[str, Any]) -> dict[str, Any]:
    actions: list[dict[str, Any]] = []
    opened = refs.get("openedSurfaceIds", [])
    current_turn_id = coerce_text(bundle.get("turnId"))
    if opened:
        actions.append({"action": "open_surface", "refs": opened, "status": "observed"})
    if "external_reference_surface" in opened or as_dict(bundle.get("externalReferenceResult")):
        actions.append({"action": "search_fetch", "refs": ["external_reference_surface"], "status": "observed_read_only"})
    if "browser_surface" in opened or as_dict(bundle.get("browserSurface")):
        actions.append({"action": "browser_inspect", "refs": ["browser_surface"], "status": "observed_evidence_only"})
    if "external_action_surface" in opened or as_dict(bundle.get("externalActionSurface")):
        actions.append({"action": "external_action_contract", "refs": ["external_action_surface"], "status": "observed_approval_gated"})
    if "operator_evolution_contract_surface" in opened or as_dict(bundle.get("operatorEvolutionContractResult")) or as_dict(bundle.get("operatorEvolutionContractSurface")):
        actions.append({"action": "operator_evolution_contract", "refs": ["operator_evolution_contract_surface"], "status": "observed_inert_contract"})
    if "context_attention_surface" in opened or as_dict(bundle.get("contextAttentionSurface")) or as_dict(bundle.get("contextAttentionDecision")):
        actions.append({"action": "context_attention", "refs": ["context_attention_surface"], "status": "observed_evidence_only"})
    if "imaginarium_trace_surface" in opened or as_dict(bundle.get("imaginariumTraceSurface")) or as_dict(bundle.get("imaginariumModeState")):
        actions.append({"action": "imaginarium_trace", "refs": ["imaginarium_trace_surface"], "status": "observed_evidence_only"})
    outcome_awareness = as_dict(bundle.get("outcomeAwarenessSurface"))
    if "external_action_execution" in json.dumps(outcome_awareness, ensure_ascii=True, sort_keys=True):
        actions.append({"action": "external_action_execute", "refs": ["outcome_awareness_surface", "external_action_surface"], "status": "observed_receipt"})
    memory_state = as_dict(bundle.get("operatorMemoryWriteState"))
    current_memory_writes = [
        item
        for item in as_list(memory_state.get("writes"))
        if isinstance(item, dict)
        and coerce_text(item.get("sourceTurnId")) == current_turn_id
        and coerce_text(item.get("status")) in {"committed", "stored", "written"}
    ]
    if as_dict(bundle.get("operatorMemoryWriteResult")) or current_memory_writes:
        actions.append({"action": "write_memory", "refs": ["operatorMemoryWriteResult"], "status": "observed"})
    if as_dict(bundle.get("operatorDoctrineWriteResult")):
        actions.append({"action": "write_doctrine", "refs": ["operatorDoctrineWriteResult"], "status": "observed"})
    temporal = as_dict(bundle.get("mainCtlTemporalOutboundBridge"))
    if temporal.get("accepted") is True or as_dict(bundle.get("dueTaskExecutionResult")):
        actions.append({"action": "schedule", "refs": ["mainCtlTemporalOutboundBridge"], "status": "observed"})
    if as_dict(bundle.get("proposalCandidate")) or as_dict(shadow.get("proposalCandidate")):
        actions.append({"action": "propose", "refs": ["proposalCandidate"], "status": "observed_inert"})
    if (
        "openclaw_workbench_task_surface" in opened
        or as_dict(bundle.get("openclawWorkbenchTaskSurface"))
        or as_dict(bundle.get("workbenchTaskEnvelope"))
    ):
        actions.append({"action": "workbench_task_prepare", "refs": ["openclaw_workbench_task_surface"], "status": "observed_evidence_only"})
    if (
        "workbench_trajectory_surface" in opened
        or as_dict(bundle.get("workbenchTrajectorySurface"))
        or as_dict(bundle.get("workbenchTrajectory"))
    ):
        actions.append({"action": "workbench_trajectory_record", "refs": ["workbench_trajectory_surface"], "status": "observed_evidence_only"})
    answer_text = coerce_text(bundle.get("assistantText") or bundle.get("finalVisibleAnswer") or as_dict(bundle.get("currentMeAnnaVisibleFrame")).get("text"))
    if answer_text:
        action = "clarify" if as_dict(bundle.get("visibleAnswerValidation")).get("needsClarification") is True else "answer"
        actions.append({"action": action, "textSha256": sha256_text(answer_text), "status": "observed"})
    if not actions:
        actions.append({"action": "noop", "status": "observed"})
    return {
        "kind": "ActionTrace",
        "allowedActionTaxonomy": list(ALLOWED_ACTION_TAXONOMY),
        "actions": actions,
        "authority": "observed_actions_only",
        "activatesAction": False,
    }


def build_validation_trace(bundle: dict[str, Any], shadow: dict[str, Any], prediction: dict[str, Any], refs: dict[str, Any]) -> dict[str, Any]:
    visible = as_dict(bundle.get("visibleAnswerValidation") or shadow.get("visibleAnswerValidation"))
    universal = universal_validation(bundle, shadow)
    source_contract = as_dict(bundle.get("finalVisibleOutputSourceContract") or shadow.get("finalVisibleOutputSourceContract"))
    ledger = as_dict(bundle.get("claimLedger") or shadow.get("claimLedger"))
    receipt = collect_delivery_refs(bundle)
    return {
        "kind": "ValidationTrace",
        "visibleStatus": collect_status(visible, "status", "result", "validationStatus"),
        "universalStatus": collect_status(universal, "status", "result", "validationStatus"),
        "shadowStatus": collect_status(as_dict(shadow.get("validation")), "status", "result", "validationStatus"),
        "claimLedger": {
            "status": collect_status(ledger, "status", "result", "validationStatus"),
            "claimCount": len(as_list(ledger.get("claims"))),
            "unsupportedCount": len(as_list(ledger.get("unsupportedClaims"))),
            "refs": dedupe_strings(as_list(ledger.get("claimRefs")) + as_list(ledger.get("claims")), max_items=8),
        },
        "missingEvidence": prediction.get("predictionErrors", []),
        "finalSourceContract": {
            "status": collect_status(source_contract, "status", "validationStatus"),
            "sourceKind": coerce_text(source_contract.get("sourceKind") or bundle.get("visibleAnswerSourceKind")),
            "immutableForTurnEnd": source_contract.get("immutableForTurnEnd"),
            "textSha256": coerce_text(source_contract.get("textSha256") or bundle.get("finalVisibleTextSha256")),
        },
        "receiptStatus": receipt.get("status"),
        "openedSurfaceIds": refs.get("openedSurfaceIds", []),
    }


def outcome_class(visible_pass: bool, universal_pass: bool, delivered: bool, failures: list[str]) -> str:
    if visible_pass and universal_pass and delivered:
        return "passed_and_delivered"
    if visible_pass and universal_pass:
        return "passed_without_delivery_receipt"
    if delivered and failures:
        return "delivered_with_validation_failure"
    if failures:
        return "failed_validation_or_execution"
    return "unknown_outcome"


def build_outcome_trace(bundle: dict[str, Any], validation: dict[str, Any], failures: list[str]) -> dict[str, Any]:
    receipt = collect_delivery_refs(bundle)
    delivered = bool(receipt.get("deliveryMessageId") and receipt.get("status") in {"delivered", "sent", "PASS", "pass"})
    visible_pass = validation.get("visibleStatus") == "PASS"
    universal_pass = validation.get("universalStatus") == "PASS"
    cls = outcome_class(visible_pass, universal_pass, delivered, failures)
    reward = 1.0 if cls == "passed_and_delivered" else 0.8 if cls == "passed_without_delivery_receipt" else 0.4 if delivered else 0.0
    return {
        "kind": "OutcomeTrace",
        "outcomeClass": cls,
        "visiblePass": visible_pass,
        "universalPass": universal_pass,
        "delivered": delivered,
        "deliveryMessageId": receipt.get("deliveryMessageId"),
        "userCorrectionRef": coerce_text(bundle.get("userCorrectionRef")),
        "failureClasses": failures,
        "rewardProxy": reward,
    }


def build_proposal_hooks(
    failure_classes: list[str],
    suspected_owner: str,
    refs: dict[str, Any],
    *,
    surface_requirement_reconciliation: dict[str, Any] | None = None,
) -> dict[str, Any]:
    reconciliation = as_dict(surface_requirement_reconciliation)
    reconciliation_conflicts = dedupe_strings(as_list(reconciliation.get("conflictClasses")))
    candidate_target = suspected_owner if suspected_owner != "none_observed" else ""
    missing = [item for item in failure_classes if "open_more_required" in item]
    if missing:
        candidate_target = compact_text(missing[0].split(":", 1)[-1], 120)
    if reconciliation_conflicts and not candidate_target:
        candidate_target = "surface_requirement_reconciliation"
    available = bool(failure_classes or reconciliation_conflicts)
    proposed_update = "trace_observed_failure_only" if failure_classes else ""
    if reconciliation_conflicts:
        proposed_update = "surface_requirement_not_opened"
    return {
        "kind": "ProposalHooks",
        "available": available,
        "active": False,
        "activatesProposalCompiler": False,
        "candidateTarget": candidate_target,
        "proposedUpdateClass": proposed_update,
        "riskTier": "medium" if available else "none",
        "requiredProofHint": ["focused_regression_for_recurrence_key"] if available else [],
        "forbiddenRegressionHint": ["no_semantic_ownership_shift", "no_visible_output_contamination"],
        "rollbackRequiredHint": available,
        "surfaceRefs": refs.get("openedSurfaceIds", []),
        "observedReconciliation": {
            "kind": reconciliation.get("kind"),
            "conflictClasses": reconciliation_conflicts,
            "missingRequiredSurfaceIds": as_list(reconciliation.get("missingRequiredSurfaceIds")),
            "acceptedSurfaceIds": as_list(reconciliation.get("acceptedSurfaceIds")),
            "outcome": coerce_text(reconciliation.get("outcome")),
        } if reconciliation else {},
    }


def build_imaginarium_refs(bundle: dict[str, Any]) -> dict[str, Any]:
    state = as_dict(bundle.get("imaginariumModeState") or bundle.get("imaginariumTrace") or bundle.get("imaginariumTraceSurface"))
    latest_proposal = as_dict(state.get("latestProposal"))
    latest_context = as_dict(state.get("latestContextAttentionDecision"))
    refs = dedupe_strings(
        as_list(state.get("seedRefs"))
        + as_list(state.get("sceneRefs"))
        + as_list(state.get("critiqueRefs"))
        + as_list(state.get("findingRefs"))
        + as_list(state.get("proposalRefs"))
        + as_list(state.get("latestTraceIds"))
        + [latest_proposal.get("traceId"), latest_context.get("decisionId")]
    )
    return {
        "kind": "ImaginariumRefs",
        "present": bool(refs),
        "refs": refs,
        "status": "not_opened_in_turn" if not refs else "refs_observed",
        "contextAttentionDecisionId": latest_context.get("decisionId"),
        "proposalAction": latest_proposal.get("proposalAction"),
        "requiresP19Contract": latest_proposal.get("requiresP19Contract"),
        "activatesImaginarium": False,
    }


def build_temporal_prior_feature_vector(
    bundle: dict[str, Any],
    previous_trace: dict[str, Any],
    recurrence_key: str,
    failures: list[str],
    refs: dict[str, Any],
    compiled_at: str,
) -> dict[str, Any]:
    previous_at = parse_iso(previous_trace.get("compiledAt"))
    current_at = parse_iso(compiled_at)
    dt = (current_at - previous_at).total_seconds() if previous_at and current_at else None
    prev_recurrence = coerce_text(as_dict(previous_trace.get("creditAssignment")).get("recurrenceKey"))
    salience = min(1.0, 0.15 + 0.08 * len(refs.get("openedSurfaceIds", [])) + (0.3 if failures else 0.0))
    return {
        "kind": "TemporalPriorFeatureVector",
        "timestamp": compiled_at,
        "dtSecondsSincePreviousSessionTrace": dt,
        "recurrenceKey": recurrence_key,
        "recurrenceMatchedPrevious": bool(prev_recurrence and prev_recurrence == recurrence_key),
        "salience": round(salience, 3),
        "instability": round(min(1.0, 0.18 * len(failures)), 3),
        "confidenceDrift": 0.0,
        "repeatedFailurePressure": 1 if prev_recurrence and prev_recurrence == recurrence_key and failures else 0,
        "activatesCfc": False,
        "activatesNeuralCfC": False,
    }


def build_cfc_feature_vector(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """Compatibility wrapper for pre-rename trace consumers."""
    return build_temporal_prior_feature_vector(*args, **kwargs)


def semantic_trace_hash(trace: dict[str, Any]) -> str:
    clone = copy.deepcopy(trace)
    for key in ("compiledAt", "traceHash"):
        clone.pop(key, None)
    for feature_key in ("temporalPriorFeatureVector", "cfcFeatureVector"):
        feature = as_dict(clone.get(feature_key))
        if feature:
            feature.pop("timestamp", None)
            clone[feature_key] = feature
    return stable_hash(clone)


def compile_turn_experience_trace(
    turn_state_bundle: dict[str, Any],
    *,
    previous_trace: dict[str, Any] | None = None,
    compiled_at: str | None = None,
) -> dict[str, Any]:
    bundle = as_dict(turn_state_bundle)
    shadow = shadow_from_bundle(bundle)
    selected_deck = selected_evidence_deck(bundle, shadow)
    request = surface_open_request(shadow)
    orientation = turn_orientation(bundle, shadow)
    contract = universal_contract(bundle, shadow)
    refs = collect_surface_refs(selected_deck, request, orientation, contract)
    prediction = build_prediction_trace(bundle, shadow, refs)
    attention = build_attention_trace(bundle, shadow, refs)
    validation = build_validation_trace(bundle, shadow, prediction, refs)
    failures = dedupe_strings(prediction.get("predictionErrors", []) + as_list(validation.get("missingEvidence")), max_items=24)
    suspected_owner, owner_confidence = classify_failure_owner(failures)
    recurrence_key = stable_hash(
        {
            "intent": prediction.get("predictedIntent"),
            "owner": suspected_owner,
            "failures": failures[:5],
        }
    )[:24]
    action = build_action_trace(bundle, shadow, refs)
    outcome = build_outcome_trace(bundle, validation, failures)
    credit = {
        "kind": "CreditAssignment",
        "suspectedOwner": suspected_owner,
        "confidence": owner_confidence,
        "causalRefs": failures[:12] + refs.get("skippedSurfaceRefs", [])[:6],
        "recurrenceKey": recurrence_key,
    }
    compiled = compiled_at or now_iso()
    trace = {
        "kind": "TurnExperienceTrace",
        "schemaVersion": TRACE_SCHEMA_VERSION,
        "traceId": "",
        "turnId": coerce_text(bundle.get("turnId")),
        "sessionKey": coerce_text(bundle.get("sessionKey")),
        "sourceChannel": coerce_text(bundle.get("sourceChannel") or bundle.get("channel")),
        "originClass": coerce_text(bundle.get("originClass")),
        "visibilityClass": coerce_text(bundle.get("visibilityClass")),
        "createdAt": coerce_text(bundle.get("createdAt") or bundle.get("timestamp")),
        "compiledAt": compiled,
        "prompt": {
            "preview": compact_text(bundle.get("promptText") or bundle.get("promptPreview") or bundle.get("prompt"), 180),
            "sha256": sha256_text(bundle.get("promptText") or bundle.get("promptPreview") or bundle.get("prompt")),
            "rawStored": False,
        },
        "stateRefs": collect_state_refs(bundle),
        "surfaceRefs": refs,
        "validationRefs": {
            "visibleAnswerValidation": bool(as_dict(bundle.get("visibleAnswerValidation"))),
            "universalTurnContractValidation": bool(universal_validation(bundle, shadow)),
            "finalVisibleOutputSourceContract": bool(as_dict(bundle.get("finalVisibleOutputSourceContract"))),
        },
        "deliveryRefs": collect_delivery_refs(bundle),
        "redaction": {
            "rawPromptStored": False,
            "rawLifecycleDumpStored": False,
            "fullModelContextStored": False,
        },
        "budget": collect_budget_metadata(bundle, shadow),
        "predictionTrace": prediction,
        "attentionTrace": attention,
        "actionTrace": action,
        "validationTrace": validation,
        "outcomeTrace": outcome,
        "creditAssignment": credit,
        "proposalHooks": build_proposal_hooks(
            failures,
            suspected_owner,
            refs,
            surface_requirement_reconciliation=as_dict(shadow.get("surfaceRequirementReconciliation")),
        ),
        "temporalPriorFeatureVector": build_temporal_prior_feature_vector(bundle, as_dict(previous_trace), recurrence_key, failures, refs, compiled),
        "cfcFeatureVector": build_temporal_prior_feature_vector(bundle, as_dict(previous_trace), recurrence_key, failures, refs, compiled),
        "imaginariumRefs": build_imaginarium_refs(bundle),
        "worldModelTuple": {
            "kind": "WorldModelTuple",
            "stateRefs": collect_state_refs(bundle),
            "action": as_list(action.get("actions"))[0] if as_list(action.get("actions")) else {"action": "noop"},
            "observedOutcome": outcome.get("outcomeClass"),
            "reward": outcome.get("rewardProxy"),
            "errorClasses": failures,
            "activatesWorldModel": False,
        },
        "authority": {
            "role": "evidence_only",
            "maySpeak": False,
            "mayCommit": False,
            "mayMutate": False,
            "semanticOwner": False,
        },
    }
    trace["traceId"] = "texp-" + stable_hash(
        {
            "turnId": trace.get("turnId"),
            "sessionKey": trace.get("sessionKey"),
            "prediction": prediction.get("traceId"),
            "attention": attention.get("traceId"),
            "delivery": trace.get("deliveryRefs"),
            "validation": validation,
        }
    )[:16]
    trace["traceHash"] = semantic_trace_hash(trace)
    return trace


def trace_summary(trace: dict[str, Any]) -> dict[str, Any]:
    return {
        "traceId": coerce_text(trace.get("traceId")),
        "traceHash": coerce_text(trace.get("traceHash")),
        "turnId": coerce_text(trace.get("turnId")),
        "sessionKey": coerce_text(trace.get("sessionKey")),
        "compiledAt": coerce_text(trace.get("compiledAt")),
        "predictedIntent": coerce_text(as_dict(trace.get("predictionTrace")).get("predictedIntent")),
        "openedSurfaceIds": as_dict(trace.get("surfaceRefs")).get("openedSurfaceIds", []),
        "outcomeClass": coerce_text(as_dict(trace.get("outcomeTrace")).get("outcomeClass")),
        "recurrenceKey": coerce_text(as_dict(trace.get("creditAssignment")).get("recurrenceKey")),
    }


def persist_turn_experience_trace(workspace: Path, turn_state_bundle: dict[str, Any]) -> dict[str, Any]:
    workspace = Path(workspace)
    state_path = workspace / TRACE_STATE_REL
    events_path = workspace / TRACE_EVENTS_REL
    state = read_json(state_path)
    latest_by_session = as_dict(state.get("latestBySession"))
    session_key = coerce_text(as_dict(turn_state_bundle).get("sessionKey"))
    previous_trace = as_dict(latest_by_session.get(session_key)) if session_key else as_dict(state.get("latestTrace"))
    if coerce_text(previous_trace.get("turnId")) == coerce_text(as_dict(turn_state_bundle).get("turnId")):
        previous_trace = {}
    trace = compile_turn_experience_trace(turn_state_bundle, previous_trace=previous_trace)
    previous_hash = coerce_text(as_dict(state.get("byTurnId")).get(coerce_text(trace.get("turnId")), {}).get("traceHash"))
    if previous_hash != trace.get("traceHash"):
        append_jsonl(
            events_path,
            {
                "eventType": "turn_experience_trace_compiled",
                "schemaVersion": TRACE_SCHEMA_VERSION,
                "compiledAt": trace.get("compiledAt"),
                "trace": trace,
            },
        )
    by_turn = as_dict(state.get("byTurnId"))
    by_turn[coerce_text(trace.get("turnId"))] = trace_summary(trace)
    if session_key:
        latest_by_session[session_key] = trace
    recent = [item for item in as_list(state.get("recentTraces")) if coerce_text(as_dict(item).get("traceHash")) != trace.get("traceHash")]
    recent.append(trace_summary(trace))
    new_state = {
        "kind": "TurnExperienceTraceState",
        "schemaVersion": TRACE_SCHEMA_VERSION,
        "available": True,
        "lastUpdatedAt": now_iso(),
        "statePath": str(TRACE_STATE_REL),
        "eventsPath": str(TRACE_EVENTS_REL),
        "latestTraceId": trace.get("traceId"),
        "latestTrace": trace,
        "latestBySession": latest_by_session,
        "byTurnId": by_turn,
        "recentTraces": recent[-40:],
    }
    write_json(state_path, new_state)
    return trace


def find_trace(state: dict[str, Any], turn_id: str = "", session_key: str = "") -> dict[str, Any]:
    latest = as_dict(state.get("latestTrace"))
    if turn_id and coerce_text(latest.get("turnId")) == turn_id:
        return latest
    if session_key:
        trace = as_dict(as_dict(state.get("latestBySession")).get(session_key))
        if trace:
            return trace
    if turn_id:
        summary = as_dict(as_dict(state.get("byTurnId")).get(turn_id))
        trace_id = coerce_text(summary.get("traceId"))
        if trace_id and trace_id == coerce_text(latest.get("traceId")):
            return latest
    return latest


def fact(prefix: str, fact_id: str, text: str, trace: dict[str, Any]) -> dict[str, Any]:
    return {
        "factId": f"{prefix}:{fact_id}",
        "factKind": "trace_evidence",
        "sourceRole": "controller",
        "sourceSurface": f"{prefix}_surface" if prefix != "turn_experience_trace" else "turn_experience_trace_surface",
        "sourceRef": f"turn_experience_trace:{coerce_text(trace.get('traceId'))}",
        "text": compact_text(text, 420),
        "freshnessClass": "latest_trace",
        "confidence": 0.9,
        "answerAllowed": True,
    }


def limitation_surface_payload(surface_id: str, reason: str) -> dict[str, Any]:
    prefix = surface_id.replace("_surface", "")
    payload = {
        "surfaceId": surface_id,
        "available": False,
        "freshnessClass": "missing",
        "sourceStateRefs": [str(TRACE_STATE_REL), str(TRACE_EVENTS_REL)],
        "summary": f"{surface_id} has no compact trace available: {reason}",
        "facts": [
            {
                "factId": f"{prefix}:limitation",
                "factKind": "surface_limitation",
                "sourceRole": "controller",
                "sourceSurface": surface_id,
                "sourceRef": str(TRACE_STATE_REL),
                "text": f"{surface_id} has no compact trace available: {reason}",
                "freshnessClass": "missing",
                "confidence": 1.0,
                "answerAllowed": True,
            }
        ],
        "omittedRefs": [],
        "payloadSize": {},
        "claimBoundary": "Trace surfaces are evidence-only and cannot own semantic meaning, speech, or mutation.",
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


def surface_payload(base_deck: dict[str, Any], surface_id: str, request: dict[str, Any] | None = None) -> dict[str, Any]:
    if surface_id not in TRACE_SURFACES:
        return limitation_surface_payload(surface_id, "unknown trace surface")
    workspace = resolve_workspace(base_deck)
    state = read_json(workspace / TRACE_STATE_REL)
    req = as_dict(request)
    turn_id = coerce_text(req.get("turnId") or base_deck.get("turnId"))
    session_key = coerce_text(base_deck.get("threadId") or base_deck.get("sessionKey"))
    trace = find_trace(state, turn_id=turn_id, session_key=session_key)
    if not trace:
        return limitation_surface_payload(surface_id, "trace state not found")
    prediction = as_dict(trace.get("predictionTrace"))
    attention = as_dict(trace.get("attentionTrace"))
    outcome = as_dict(trace.get("outcomeTrace"))
    credit = as_dict(trace.get("creditAssignment"))
    if surface_id == "prediction_trace_surface":
        facts = [
            fact("prediction_trace", "current", f"Prediction intent={prediction.get('predictedIntent') or 'unknown'} surfaces={', '.join(as_list(prediction.get('predictedTruthSurfaces'))[:6]) or 'none'} outcome={outcome.get('outcomeClass') or 'unknown'}.", trace),
            fact("prediction_trace", "errors", f"Prediction errors observed: {', '.join(as_list(prediction.get('predictionErrors'))[:6]) or 'none observed'}.", trace),
        ]
        summary = f"Prediction trace {prediction.get('traceId')} for turn {trace.get('turnId')}."
    elif surface_id == "attention_trace_surface":
        facts = [
            fact("attention_trace", "current", f"Attention opened={', '.join(as_list(attention.get('openedSurfaces'))[:8]) or 'none'} organs={', '.join(as_list(attention.get('selectedOrgans'))[:8]) or 'none'} outcome={attention.get('attentionOutcome') or 'unknown'}.", trace),
            fact("attention_trace", "skipped", f"Skipped/blocked attention refs: {', '.join(as_list(attention.get('skippedSurfaces'))[:8]) or 'none observed'}.", trace),
        ]
        summary = f"Attention trace {attention.get('traceId')} for turn {trace.get('turnId')}."
    else:
        facts = [
            fact("turn_experience_trace", "current", f"Turn experience {trace.get('traceId')} outcome={outcome.get('outcomeClass') or 'unknown'} action={as_dict(as_list(as_dict(trace.get('actionTrace')).get('actions'))[0] if as_list(as_dict(trace.get('actionTrace')).get('actions')) else {}).get('action') or 'unknown'} ownerHint={credit.get('suspectedOwner') or 'none'}.", trace),
            fact("turn_experience_trace", "future_slots", "Future-facing slots are present but inert: proposalHooks, temporalPriorFeatureVector, legacy cfcFeatureVector, imaginariumRefs, and worldModelTuple do not activate their future phases.", trace),
        ]
        summary = f"Turn experience trace {trace.get('traceId')} for turn {trace.get('turnId')}."
    payload = {
        "surfaceId": surface_id,
        "available": True,
        "freshnessClass": "latest_trace",
        "sourceStateRefs": [str(TRACE_STATE_REL), str(TRACE_EVENTS_REL)],
        "summary": compact_text(summary, 260),
        "facts": facts,
        "omittedRefs": ["raw_prompt", "raw_lifecycle_dump", "full_model_context", "full_trace_payload"],
        "payloadSize": {},
        "claimBoundary": "Trace surfaces are compact evidence-only records; they cannot own meaning, speech, writes, proposals, Temporal Prior Compiler, Imaginarium, or world-model behavior.",
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


__all__ = [
    "TRACE_SCHEMA_VERSION",
    "TRACE_STATE_REL",
    "TRACE_EVENTS_REL",
    "TRACE_SURFACES",
    "compile_turn_experience_trace",
    "persist_turn_experience_trace",
    "surface_payload",
]
