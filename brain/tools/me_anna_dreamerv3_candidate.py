#!/usr/bin/env python3
"""P24 controller-owned DreamerV3-style candidate evidence.

This module builds a versioned world-model candidate dataset and deterministic
baseline/readiness records from existing ME-ANNA lifecycle evidence. It does
not train or activate DreamerV3, execute actions, schedule, mutate, route
semantic meaning, speak, or activate neural CfC.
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

DREAMERV3_CANDIDATE_SCHEMA_VERSION = "p24.dreamerv3_candidate.v1"
DREAMERV3_CANDIDATE_STATE_REL = Path("brain") / "_state" / "lifecycle" / "dreamerv3-candidate-state.json"
DREAMERV3_CANDIDATE_EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "dreamerv3-candidate-events.jsonl"

SOURCE_STATE_RELS = {
    "turn_trace": Path("brain") / "_state" / "lifecycle" / "turn-experience-trace-state.json",
    "outcome_awareness": Path("brain") / "_state" / "lifecycle" / "outcome-awareness-state.json",
    "proposal_candidate": Path("brain") / "_state" / "lifecycle" / "proposal-candidates-state.json",
    "evaluation_plan": Path("brain") / "_state" / "lifecycle" / "evaluation-plans-state.json",
    "commit_decision": Path("brain") / "_state" / "lifecycle" / "commit-decisions-state.json",
    "operator_evolution_contract": Path("brain") / "_state" / "lifecycle" / "operator-evolution-contracts-state.json",
    "context_attention": Path("brain") / "_state" / "lifecycle" / "context-attention-state.json",
    "imaginarium": Path("brain") / "_state" / "lifecycle" / "imaginarium-mode-state.json",
    "temporal_prior": Path("brain") / "_state" / "lifecycle" / "temporal-priors-state.json",
    "hermes_donor": Path("brain") / "_state" / "lifecycle" / "hermes-donor-registry-state.json",
    "workbench_trajectory": Path("brain") / "_state" / "lifecycle" / "workbench-trajectory-state.json",
    "dreamer_lite": Path("brain") / "_state" / "lifecycle" / "dreamer-lite-rollouts-state.json",
    "delivery_receipt": Path("brain") / "_state" / "lifecycle" / "operator-message-delivery-state.json",
}

AUTHORITY_BOUNDARY = (
    "DreamerV3-style candidate records are dataset/readiness/evaluation evidence "
    "only; P24 cannot train or activate DreamerV3, activate a learned world "
    "model, execute actions, schedule, mutate memory/doctrine/code, use "
    "browser/GitHub, route semantic meaning, speak, or activate neural CfC."
)

STATUS_DATASET_COLLECTING = "dataset_collecting"
STATUS_READY_FOR_OFFLINE_EVAL = "ready_for_offline_eval"
STATUS_BLOCKED_INSUFFICIENT_DATA = "blocked_insufficient_data"
STATUS_BLOCKED_DIRTY_LABELS = "blocked_dirty_labels"
STATUS_BASELINE_EVALUATED = "baseline_evaluated"
STATUS_NOT_READY_FOR_TRAINING = "not_ready_for_training"

MIN_EXAMPLES_FOR_EVAL = 12
MIN_TRAINABLE_TUPLES_FOR_OFFLINE_EVAL = 12
MIN_BASELINE_COMPARABLE_FOR_P25 = 8
MIN_ELIGIBLE_TUPLES_FOR_P25 = 64
DIRTY_LABEL_RATIO_LIMIT = 0.25

QUALITY_OBSERVED_TRANSITION = "observed_transition"
QUALITY_EXPECTED_VS_OBSERVED_ROLLOUT = "expected_vs_observed_rollout"
QUALITY_CONTEXT_SNAPSHOT = "context_snapshot"
QUALITY_WEAK_UNOBSERVED = "weak_unobserved"
QUALITY_DIRTY_MISSING_REQUIRED_ACTION = "dirty_missing_required_action"
QUALITY_DIRTY_MISSING_OUTCOME = "dirty_missing_outcome"
QUALITY_DIRTY_AMBIGUOUS_SOURCE = "dirty_ambiguous_source"

TRAINABLE_SOURCE_KINDS = {"turn_trace", "dreamer_lite_rollout", "workbench_trajectory"}
CONTEXT_SNAPSHOT_SOURCE_KINDS = {"context_attention", "temporal_prior", "delivery_receipt", "outcome_awareness"}
UNOBSERVED_CANDIDATE_SOURCE_KINDS = {
    "proposal_candidate",
    "evaluation_plan",
    "commit_decision",
    "operator_evolution_contract",
    "imaginarium",
    "hermes_donor",
}
MISSING_OUTCOME_STATUSES = {"", "unknown", "no_observed_outcome_yet", "pending"}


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
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def stable_hash(value: Any, length: int = 16) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()[:length]


def payload_size(value: Any) -> dict[str, int]:
    text = canonical_json(value)
    return {"jsonChars": len(text), "jsonBytes": len(text.encode("utf-8"))}


def read_json(path: Path) -> dict[str, Any]:
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}
    return {}


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(canonical_json(payload) + "\n")


def resolve_workspace(value: Any = "") -> Path:
    text = coerce_text(value)
    return Path(text).resolve() if text else WORKSPACE_ROOT


def parse_iso(value: Any) -> datetime | None:
    text = coerce_text(value)
    if not text:
        return None
    try:
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except Exception:
        return None


def timestamp_from(*values: Any) -> str:
    for value in values:
        text = coerce_text(value)
        if parse_iso(text):
            return text
    return ""


def numeric(value: Any, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = coerce_text(value).lower()
    if text in {"pass", "passed", "delivered", "success", "clean", "resolved"}:
        return 1.0
    if text in {"fail", "failed", "blocked", "dirty", "missing"}:
        return 0.0
    try:
        return float(text)
    except Exception:
        return default


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def dedupe_strings(values: Any, max_items: int = 32) -> list[str]:
    out: list[str] = []
    for raw in as_list(values):
        if isinstance(raw, dict):
            text = coerce_text(
                raw.get("sourceRef")
                or raw.get("traceId")
                or raw.get("turnId")
                or raw.get("proposalId")
                or raw.get("evaluationPlanId")
                or raw.get("commitDecisionId")
                or raw.get("contractId")
                or raw.get("recordId")
                or raw.get("rolloutId")
                or raw.get("priorId")
                or raw.get("outcomeId")
                or raw.get("id")
                or raw.get("ref")
            )
        else:
            text = coerce_text(raw)
        if text and text not in out:
            out.append(compact_text(text, 500))
        if len(out) >= max_items:
            break
    return out


def collect_dicts_from_object(value: Any, *, limit: int = 160) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[int] = set()

    def visit(item: Any) -> None:
        if len(out) >= limit:
            return
        if isinstance(item, dict):
            ident = id(item)
            if ident in seen:
                return
            seen.add(ident)
            out.append(item)
            for child in item.values():
                if isinstance(child, (dict, list)):
                    visit(child)
                    if len(out) >= limit:
                        break
        elif isinstance(item, list):
            for child in item:
                visit(child)
                if len(out) >= limit:
                    break

    visit(value)
    return out


def load_state(workspace: Path | str | None = None) -> dict[str, Any]:
    root = resolve_workspace(workspace)
    state = read_json(root / DREAMERV3_CANDIDATE_STATE_REL)
    if state:
        return state
    return {
        "kind": "WorldModelCandidateState",
        "schemaVersion": DREAMERV3_CANDIDATE_SCHEMA_VERSION,
        "available": False,
        "lastUpdatedAt": "",
        "statePath": str(DREAMERV3_CANDIDATE_STATE_REL),
        "eventsPath": str(DREAMERV3_CANDIDATE_EVENTS_REL),
        "dataset": {
            "kind": "WorldModelCandidateDataset",
            "datasetId": "world-model-candidate-empty",
            "datasetVersion": DREAMERV3_CANDIDATE_SCHEMA_VERSION,
            "exampleCount": 0,
            "examplesByKey": {},
            "recentExamples": [],
        },
        "latestEvaluation": {},
        "readinessStatus": STATUS_BLOCKED_INSUFFICIENT_DATA,
        "modelTrainingStatus": STATUS_NOT_READY_FOR_TRAINING,
        "summary": "No DreamerV3-style candidate dataset has been compiled yet.",
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "activatesDreamerV3": False,
        "activatesLearnedWorldModel": False,
        "activatesNeuralCfC": False,
    }


def load_source_states(workspace: Path) -> dict[str, dict[str, Any]]:
    return {kind: read_json(workspace / rel) for kind, rel in SOURCE_STATE_RELS.items()}


def source_ref(kind: str, item: dict[str, Any], fallback: str = "") -> str:
    mapping = {
        "turn_trace": "traceId",
        "outcome_awareness": "outcomeId",
        "proposal_candidate": "proposalId",
        "evaluation_plan": "evaluationPlanId",
        "commit_decision": "commitDecisionId",
        "operator_evolution_contract": "contractId",
        "context_attention": "decisionId",
        "imaginarium": "proposalId",
        "temporal_prior": "priorId",
        "hermes_donor": "recordId",
        "workbench_trajectory": "trajectoryId",
        "dreamer_lite": "rolloutId",
        "delivery_receipt": "deliveryMessageId",
    }
    ident = coerce_text(item.get(mapping.get(kind, "id"))) or fallback or stable_hash(item, 12)
    return f"{kind}:{ident}"


def split_for_key(key: str) -> str:
    marker = int(stable_hash({"split": key}, 8), 16) % 10
    if marker == 0:
        return "held_out"
    if marker in {1, 2}:
        return "eval"
    return "train"


def action_from_trace(trace: dict[str, Any]) -> dict[str, Any]:
    action_trace = as_dict(trace.get("actionTrace"))
    actions = as_list(action_trace.get("actions"))
    if actions and isinstance(actions[0], dict):
        first = actions[0]
        return {
            "action": coerce_text(first.get("action")) or coerce_text(first.get("actionKind")) or "answer",
            "actionKind": coerce_text(first.get("actionKind") or first.get("action")),
            "surfaceIds": dedupe_strings(first.get("surfaceIds"), max_items=8),
        }
    tuple_action = as_dict(as_dict(trace.get("worldModelTuple")).get("action"))
    if tuple_action:
        return {
            "action": coerce_text(tuple_action.get("action")) or coerce_text(tuple_action.get("kind")) or "unknown",
            "actionKind": coerce_text(tuple_action.get("kind")),
            "surfaceIds": dedupe_strings(tuple_action.get("surfaceIds"), max_items=8),
        }
    return {}


def outcome_is_observed(observed_refs: list[str], outcome_status: str) -> bool:
    status = coerce_text(outcome_status).lower()
    return bool(observed_refs) or status not in MISSING_OUTCOME_STATUSES


def quality_for_example(source_kind: str, source_refs: list[str], action: dict[str, Any], observed_refs: list[str], outcome_status: str) -> str:
    if not source_refs:
        return QUALITY_DIRTY_AMBIGUOUS_SOURCE
    kind = coerce_text(source_kind)
    has_action = bool(action and coerce_text(action.get("action")))
    has_outcome = outcome_is_observed(observed_refs, outcome_status)
    if kind in CONTEXT_SNAPSHOT_SOURCE_KINDS:
        return QUALITY_CONTEXT_SNAPSHOT
    if kind == "turn_trace":
        if not has_action:
            if not has_outcome:
                return QUALITY_CONTEXT_SNAPSHOT
            return QUALITY_DIRTY_MISSING_REQUIRED_ACTION
        if has_outcome:
            return QUALITY_OBSERVED_TRANSITION
        return QUALITY_DIRTY_MISSING_OUTCOME
    if kind == "dreamer_lite_rollout":
        if not has_action:
            return QUALITY_DIRTY_MISSING_REQUIRED_ACTION
        if has_outcome:
            return QUALITY_EXPECTED_VS_OBSERVED_ROLLOUT
        return QUALITY_WEAK_UNOBSERVED
    if kind == "workbench_trajectory":
        if not has_action:
            return QUALITY_DIRTY_MISSING_REQUIRED_ACTION
        if has_outcome:
            return QUALITY_OBSERVED_TRANSITION
        return QUALITY_DIRTY_MISSING_OUTCOME
    if kind in UNOBSERVED_CANDIDATE_SOURCE_KINDS:
        return QUALITY_CONTEXT_SNAPSHOT if has_outcome else QUALITY_WEAK_UNOBSERVED
    return QUALITY_CONTEXT_SNAPSHOT


def reward_from_validation(status_values: list[Any]) -> float:
    text = " ".join(coerce_text(item).lower() for item in status_values)
    if "fail" in text or "blocked" in text or "error" in text:
        return 0.0
    if "pass" in text or "delivered" in text or "success" in text:
        return 1.0
    return 0.5


def example_from_turn_trace(trace: dict[str, Any]) -> dict[str, Any] | None:
    trace_id = coerce_text(trace.get("traceId"))
    tuple_ref = as_dict(trace.get("worldModelTuple"))
    if not trace_id and not tuple_ref:
        return None
    action = action_from_trace(trace)
    validation = as_dict(trace.get("validationTrace"))
    outcome = as_dict(trace.get("outcomeTrace"))
    temporal = as_dict(trace.get("temporalPriorFeatureVector")) or as_dict(trace.get("cfcFeatureVector"))
    source_refs = dedupe_strings([f"turn_trace:{trace_id}"] + as_list(trace.get("sourceRefs")), max_items=20)
    observed_refs = dedupe_strings(outcome.get("outcomeRefs") or outcome.get("deliveryRefs") or validation.get("receiptRefs"), max_items=20)
    outcome_status = coerce_text(outcome.get("outcomeClass")) or coerce_text(validation.get("visibleValidation")) or "unknown"
    key = stable_hash({"kind": "turn_trace", "traceId": trace_id, "action": action}, 32)
    return build_example(
        dedupe_key=key,
        source_kind="turn_trace",
        source_refs=source_refs,
        observation_refs=dedupe_strings(tuple_ref.get("stateRefs") or trace.get("surfaceRefs"), max_items=24),
        action_descriptor=action,
        expected_outcome_class=coerce_text(tuple_ref.get("expectedOutcomeClass")) or "turn_outcome_observation",
        expected_outcome=compact_text(tuple_ref.get("expectedOutcome") or "Turn experience tuple records state/action/outcome evidence for later world-model evaluation.", 700),
        observed_outcome_status=outcome_status,
        observed_outcome_refs=observed_refs,
        reward_proxy=reward_from_validation([outcome_status, validation.get("visibleValidation"), validation.get("shadowValidation"), validation.get("universalValidation")]),
        error_signal=coerce_text(outcome.get("failureClass") or validation.get("failureClass")),
        temporal_refs=dedupe_strings([temporal.get("recurrenceKey"), temporal.get("priorId")], max_items=8),
        dt_seconds=numeric(temporal.get("dtSeconds"), 0.0),
        created_at=timestamp_from(trace.get("createdAt"), trace.get("startedAt"), trace.get("lastUpdatedAt")),
    )


def example_from_rollout(rollout: dict[str, Any]) -> dict[str, Any] | None:
    rollout_id = coerce_text(rollout.get("rolloutId"))
    if not rollout_id:
        return None
    observed_refs = dedupe_strings(rollout.get("observedOutcomeRefs"), max_items=24)
    observed_status = coerce_text(rollout.get("observedOutcomeStatus")) or "no_observed_outcome_yet"
    action = as_dict(rollout.get("candidateAction"))
    if not action:
        action = {"action": coerce_text(rollout.get("candidateDisposition")) or "evaluate"}
    key = stable_hash({"kind": "dreamer_lite", "rolloutId": rollout_id, "action": action}, 32)
    reward = 0.65 if observed_refs else 0.35
    if "failed" in observed_status.lower() or "blocked" in observed_status.lower():
        reward = 0.0
    return build_example(
        dedupe_key=key,
        source_kind="dreamer_lite_rollout",
        source_refs=dedupe_strings([f"dreamer_lite:{rollout_id}"] + as_list(rollout.get("sourceRefs")), max_items=32),
        observation_refs=dedupe_strings(rollout.get("stateRefs"), max_items=24),
        action_descriptor=action,
        expected_outcome_class=coerce_text(rollout.get("expectedOutcomeClass")) or "rollout_hypothesis",
        expected_outcome=compact_text(rollout.get("expectedOutcome"), 700),
        observed_outcome_status=observed_status,
        observed_outcome_refs=observed_refs,
        reward_proxy=reward,
        error_signal="missing_observed_outcome" if not observed_refs else "",
        temporal_refs=dedupe_strings(rollout.get("temporalPriorRefs"), max_items=16),
        dt_seconds=0.0,
        created_at=timestamp_from(rollout.get("lastUpdatedAt"), rollout.get("createdAt")),
        uncertainty=numeric(rollout.get("uncertainty"), 0.6),
    )


def example_from_lifecycle_record(kind: str, record: dict[str, Any]) -> dict[str, Any] | None:
    ident = coerce_text(
        record.get("proposalId")
        or record.get("evaluationPlanId")
        or record.get("commitDecisionId")
        or record.get("contractId")
        or record.get("recordId")
        or record.get("outcomeId")
        or record.get("priorId")
        or record.get("decisionId")
        or record.get("trajectoryId")
        or record.get("proposalId")
    )
    status = coerce_text(record.get("status") or record.get("decision") or record.get("outcomeClass") or record.get("readinessStatus"))
    if not ident and not status:
        return None
    action = as_dict(record.get("candidateAction"))
    if not action and kind == "workbench_trajectory":
        action = as_dict(as_dict(as_dict(record.get("futureBacktraceSlots")).get("dreamerLite")).get("candidateAction"))
    if not action:
        action = {
            "action": coerce_text(record.get("candidateAction") or record.get("candidateUpdateKind") or record.get("decision") or record.get("status") or kind),
            "actionKind": kind,
        }
    else:
        action = {**action, "actionKind": kind}
    observed_refs = dedupe_strings(record.get("observedOutcomeRefs") or record.get("outcomeRefs") or record.get("proofRefs") or record.get("receiptRefs"), max_items=16)
    key = stable_hash({"kind": kind, "id": ident, "status": status, "action": action}, 32)
    return build_example(
        dedupe_key=key,
        source_kind=kind,
        source_refs=dedupe_strings([source_ref(kind, record, ident)] + as_list(record.get("sourceRefs")) + as_list(record.get("sourceTraceRefs")), max_items=24),
        observation_refs=dedupe_strings(record.get("stateRefs") or record.get("evidenceRefs") or record.get("sourceRefs"), max_items=24),
        action_descriptor=action,
        expected_outcome_class=f"{kind}_evidence",
        expected_outcome=f"{kind} record contributes bounded state/action/outcome evidence for candidate world-model dataset evaluation.",
        observed_outcome_status=status or "unknown",
        observed_outcome_refs=observed_refs,
        reward_proxy=reward_from_validation([status, record.get("visibleValidation"), record.get("shadowValidation")]),
        error_signal=coerce_text(record.get("failureClass") or record.get("blockedReason") or record.get("reason")),
        temporal_refs=dedupe_strings([record.get("recurrenceKey"), record.get("priorId")], max_items=12),
        dt_seconds=numeric(record.get("dtSeconds"), 0.0),
        created_at=timestamp_from(record.get("lastUpdatedAt"), record.get("createdAt"), record.get("compiledAt")),
    )


def build_example(
    *,
    dedupe_key: str,
    source_kind: str,
    source_refs: list[str],
    observation_refs: list[str],
    action_descriptor: dict[str, Any],
    expected_outcome_class: str,
    expected_outcome: str,
    observed_outcome_status: str,
    observed_outcome_refs: list[str],
    reward_proxy: float,
    error_signal: str,
    temporal_refs: list[str],
    dt_seconds: float,
    created_at: str,
    uncertainty: float = 0.55,
) -> dict[str, Any]:
    label_quality = quality_for_example(source_kind, source_refs, action_descriptor, observed_outcome_refs, observed_outcome_status)
    example_id = f"wm-example-{dedupe_key[:16]}"
    split = split_for_key(dedupe_key)
    return {
        "kind": "WorldModelDatasetExample",
        "schemaVersion": DREAMERV3_CANDIDATE_SCHEMA_VERSION,
        "exampleId": example_id,
        "dedupeKey": dedupe_key,
        "datasetVersion": DREAMERV3_CANDIDATE_SCHEMA_VERSION,
        "sourceKind": source_kind,
        "sourceRefs": source_refs,
        "observationRefs": observation_refs,
        "actionDescriptor": action_descriptor,
        "expectedOutcomeClass": expected_outcome_class,
        "expectedOutcome": compact_text(expected_outcome, 700),
        "observedOutcomeStatus": observed_outcome_status or "unknown",
        "observedOutcomeRefs": observed_outcome_refs,
        "rewardProxy": round(clamp(reward_proxy), 3),
        "errorSignal": compact_text(error_signal, 220),
        "temporalRefs": temporal_refs,
        "dtSeconds": round(max(0.0, dt_seconds), 3),
        "split": split,
        "labelQuality": label_quality,
        "redactionBoundary": "compact_refs_only_no_raw_prompts_or_logs",
        "createdAt": created_at,
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "uncertainty": round(clamp(uncertainty), 3),
        "activatesDreamerV3": False,
        "activatesLearnedWorldModel": False,
        "activatesNeuralCfC": False,
        "mayAct": False,
        "mayMutate": False,
        "maySpeak": False,
    }


def collect_examples(source_states: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    examples: list[dict[str, Any]] = []

    turn_state = as_dict(source_states.get("turn_trace"))
    trace_items = collect_dicts_from_object(turn_state.get("latestTrace"), limit=8)
    trace_items.extend(collect_dicts_from_object(turn_state.get("byTurnId"), limit=120))
    trace_items.extend(collect_dicts_from_object(turn_state.get("recentTraces"), limit=80))
    for item in trace_items:
        example = example_from_turn_trace(item)
        if example:
            examples.append(example)

    rollout_state = as_dict(source_states.get("dreamer_lite"))
    for item in collect_dicts_from_object(rollout_state.get("rolloutsByKey"), limit=180):
        example = example_from_rollout(item)
        if example:
            examples.append(example)

    lifecycle_sources = {
        "outcome_awareness",
        "proposal_candidate",
        "evaluation_plan",
        "commit_decision",
        "operator_evolution_contract",
        "context_attention",
        "imaginarium",
        "temporal_prior",
        "hermes_donor",
        "workbench_trajectory",
        "delivery_receipt",
    }
    for kind in sorted(lifecycle_sources):
        state = as_dict(source_states.get(kind))
        if kind == "workbench_trajectory":
            by_id = as_dict(state.get("trajectoriesById"))
            items = [
                item
                for item in by_id.values()
                if isinstance(item, dict) and coerce_text(item.get("trajectoryId"))
            ][:80]
            if not items:
                items = [
                    item
                    for item in as_list(state.get("recentTrajectories"))
                    if isinstance(item, dict) and coerce_text(item.get("trajectoryId"))
                ][:24]
        else:
            items = collect_dicts_from_object(state, limit=80)
        for item in items:
            example = example_from_lifecycle_record(kind, item)
            if example:
                examples.append(example)

    by_key: dict[str, dict[str, Any]] = {}
    for example in examples:
        key = coerce_text(example.get("dedupeKey")) or stable_hash(example, 32)
        if key not in by_key:
            by_key[key] = example
    return list(by_key.values())


def example_summary(example: dict[str, Any]) -> dict[str, Any]:
    return {
        "exampleId": coerce_text(example.get("exampleId")),
        "dedupeKey": coerce_text(example.get("dedupeKey")),
        "sourceKind": coerce_text(example.get("sourceKind")),
        "expectedOutcomeClass": coerce_text(example.get("expectedOutcomeClass")),
        "observedOutcomeStatus": coerce_text(example.get("observedOutcomeStatus")),
        "labelQuality": coerce_text(example.get("labelQuality")),
        "split": coerce_text(example.get("split")),
        "rewardProxy": example.get("rewardProxy"),
        "dtSeconds": example.get("dtSeconds"),
    }


def build_dataset(examples: list[dict[str, Any]], compiled_at: str) -> dict[str, Any]:
    by_key = {coerce_text(item.get("dedupeKey")): item for item in examples if coerce_text(item.get("dedupeKey"))}
    source_counts: dict[str, int] = {}
    quality_counts: dict[str, int] = {}
    split_counts: dict[str, int] = {}
    for item in by_key.values():
        source_counts[coerce_text(item.get("sourceKind")) or "unknown"] = source_counts.get(coerce_text(item.get("sourceKind")) or "unknown", 0) + 1
        quality_counts[coerce_text(item.get("labelQuality")) or "unknown"] = quality_counts.get(coerce_text(item.get("labelQuality")) or "unknown", 0) + 1
        split_counts[coerce_text(item.get("split")) or "unknown"] = split_counts.get(coerce_text(item.get("split")) or "unknown", 0) + 1
    recent = sorted(
        by_key.values(),
        key=lambda item: (
            0 if coerce_text(item.get("sourceKind")) == "dreamer_lite_rollout" else 1,
            coerce_text(item.get("createdAt")),
        ),
        reverse=True,
    )[:40]
    dataset_hash = stable_hash(
        {
            "schema": DREAMERV3_CANDIDATE_SCHEMA_VERSION,
            "keys": sorted(by_key),
            "sourceCounts": source_counts,
            "qualityCounts": quality_counts,
        },
        16,
    )
    return {
        "kind": "WorldModelCandidateDataset",
        "schemaVersion": DREAMERV3_CANDIDATE_SCHEMA_VERSION,
        "datasetId": f"world-model-candidate-{dataset_hash}",
        "datasetVersion": DREAMERV3_CANDIDATE_SCHEMA_VERSION,
        "compiledAt": compiled_at,
        "exampleCount": len(by_key),
        "sourceCounts": source_counts,
        "qualityCounts": quality_counts,
        "splitCounts": split_counts,
        "examplesByKey": by_key,
        "recentExamples": [example_summary(item) for item in recent],
        "redactionBoundary": "examples contain compact refs and summaries only; raw prompts, logs, pages, snapshots, and full transcripts are omitted",
        "authorityBoundary": AUTHORITY_BOUNDARY,
    }


def evaluate_dataset(dataset: dict[str, Any], compiled_at: str) -> dict[str, Any]:
    examples = [as_dict(item) for item in as_dict(dataset.get("examplesByKey")).values() if isinstance(item, dict)]
    total = len(examples)
    observed = [
        item
        for item in examples
        if coerce_text(item.get("labelQuality")) in {QUALITY_OBSERVED_TRANSITION, QUALITY_EXPECTED_VS_OBSERVED_ROLLOUT}
    ]
    context_snapshots = [item for item in examples if coerce_text(item.get("labelQuality")) == QUALITY_CONTEXT_SNAPSHOT]
    weak_unobserved = [item for item in examples if coerce_text(item.get("labelQuality")) == QUALITY_WEAK_UNOBSERVED]
    dirty = [item for item in examples if coerce_text(item.get("labelQuality")).startswith("dirty_")]
    training_dirty = [item for item in dirty if coerce_text(item.get("sourceKind")) in TRAINABLE_SOURCE_KINDS]
    trainable = [
        item
        for item in examples
        if coerce_text(item.get("sourceKind")) in TRAINABLE_SOURCE_KINDS
        and coerce_text(item.get("labelQuality")) in {QUALITY_OBSERVED_TRANSITION, QUALITY_EXPECTED_VS_OBSERVED_ROLLOUT}
    ]
    rollout_comparable = [
        item
        for item in examples
        if coerce_text(item.get("sourceKind")) == "dreamer_lite_rollout"
        and coerce_text(item.get("labelQuality")) == QUALITY_EXPECTED_VS_OBSERVED_ROLLOUT
    ]
    held_out = [item for item in examples if coerce_text(item.get("split")) == "held_out"]
    rewards = [numeric(item.get("rewardProxy"), 0.5) for item in observed]
    observed_coverage = (len(observed) / total) if total else 0.0
    dirty_ratio = (len(dirty) / total) if total else 0.0
    trainable_dirty_denominator = len(trainable) + len(training_dirty)
    trainable_dirty_ratio = (len(training_dirty) / trainable_dirty_denominator) if trainable_dirty_denominator else 0.0
    mean_reward = sum(rewards) / len(rewards) if rewards else 0.0
    blocked_reasons: list[str] = []
    if total < MIN_EXAMPLES_FOR_EVAL:
        blocked_reasons.append("insufficient_total_examples")
    if len(trainable) < MIN_TRAINABLE_TUPLES_FOR_OFFLINE_EVAL:
        blocked_reasons.append("insufficient_trainable_tuples")
    if trainable_dirty_ratio > DIRTY_LABEL_RATIO_LIMIT:
        blocked_reasons.append("dirty_trainable_label_ratio_above_limit")
    if trainable_dirty_ratio > DIRTY_LABEL_RATIO_LIMIT:
        readiness = STATUS_BLOCKED_DIRTY_LABELS
    elif total < MIN_EXAMPLES_FOR_EVAL or len(trainable) < MIN_TRAINABLE_TUPLES_FOR_OFFLINE_EVAL:
        readiness = STATUS_BLOCKED_INSUFFICIENT_DATA
    elif rollout_comparable:
        readiness = STATUS_BASELINE_EVALUATED
    else:
        readiness = STATUS_READY_FOR_OFFLINE_EVAL
    p25_blockers: list[str] = []
    if len(trainable) < MIN_ELIGIBLE_TUPLES_FOR_P25:
        p25_blockers.append("insufficient_clean_temporal_action_outcome_tuples")
    if len(rollout_comparable) < MIN_BASELINE_COMPARABLE_FOR_P25:
        p25_blockers.append("insufficient_expected_vs_observed_rollout_baseline")
    if trainable_dirty_ratio > DIRTY_LABEL_RATIO_LIMIT:
        p25_blockers.append("dirty_trainable_label_ratio_above_limit")
    p25_status = STATUS_BLOCKED_DIRTY_LABELS if "dirty_trainable_label_ratio_above_limit" in p25_blockers else (
        STATUS_BLOCKED_INSUFFICIENT_DATA if p25_blockers else STATUS_READY_FOR_OFFLINE_EVAL
    )
    evaluation_id = f"world-model-eval-{stable_hash({'datasetId': dataset.get('datasetId'), 'compiledAt': compiled_at}, 16)}"
    return {
        "kind": "WorldModelEvaluationRecord",
        "schemaVersion": DREAMERV3_CANDIDATE_SCHEMA_VERSION,
        "evaluationId": evaluation_id,
        "datasetId": coerce_text(dataset.get("datasetId")),
        "compiledAt": compiled_at,
        "readinessStatus": readiness,
        "modelTrainingStatus": STATUS_NOT_READY_FOR_TRAINING,
        "blockedReasons": blocked_reasons,
        "metrics": {
            "exampleCount": total,
            "observedOutcomeCount": len(observed),
            "dirtyLabelCount": len(dirty),
            "dirtyLabelRatio": round(dirty_ratio, 3),
            "contextSnapshotCount": len(context_snapshots),
            "weakUnobservedCount": len(weak_unobserved),
            "trainableTupleCount": len(trainable),
            "trainableDirtyLabelCount": len(training_dirty),
            "trainableDirtyLabelRatio": round(trainable_dirty_ratio, 3),
            "observedCoverage": round(observed_coverage, 3),
            "heldOutCount": len(held_out),
            "baselineComparableCount": len(rollout_comparable),
            "meanObservedRewardProxy": round(mean_reward, 3),
        },
        "baseline": {
            "kind": "deterministic_readiness_baseline",
            "status": STATUS_BASELINE_EVALUATED if rollout_comparable else "baseline_not_evaluated",
            "basis": "P23 expected-vs-observed rollout refs plus P21 temporal-prior refs when present",
            "activation": "read_only_metrics",
        },
        "p25NeuralCfCBacktrace": {
            "needsDtSeconds": True,
            "needsTimingErrorRefs": True,
            "needsBaselineComparison": True,
            "providedByP24": True,
        },
        "p25NeuralCfCReadiness": {
            "status": p25_status,
            "eligibleTupleCount": len(trainable),
            "minimumEligibleTupleCount": MIN_ELIGIBLE_TUPLES_FOR_P25,
            "baselineComparableCount": len(rollout_comparable),
            "minimumBaselineComparableCount": MIN_BASELINE_COMPARABLE_FOR_P25,
            "trainableDirtyLabelRatio": round(trainable_dirty_ratio, 3),
            "blockedReasons": p25_blockers,
            "authorityBoundary": "P25 neural CfC may not start unless offline data quality and baseline requirements are met; P24 only reports readiness evidence.",
        },
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "activatesDreamerV3": False,
        "activatesLearnedWorldModel": False,
        "activatesNeuralCfC": False,
        "mayAct": False,
        "mayMutate": False,
        "maySpeak": False,
    }


def summarize_state(dataset: dict[str, Any], evaluation: dict[str, Any]) -> str:
    metrics = as_dict(evaluation.get("metrics"))
    return compact_text(
        f"DreamerV3-style candidate dataset {dataset.get('datasetId')} has "
        f"{metrics.get('exampleCount', 0)} examples, "
        f"{metrics.get('observedOutcomeCount', 0)} observed outcomes, "
        f"{metrics.get('baselineComparableCount', 0)} baseline-comparable rollouts, "
        f"readiness={evaluation.get('readinessStatus')}, "
        f"training={evaluation.get('modelTrainingStatus')}.",
        700,
    )


def compile_candidate_dataset(
    workspace: Path | str | None = None,
    *,
    source_states: dict[str, dict[str, Any]] | None = None,
    compiled_at: str | None = None,
) -> dict[str, Any]:
    root = resolve_workspace(workspace)
    compiled = compiled_at or now_iso()
    states = source_states if isinstance(source_states, dict) else load_source_states(root)
    examples = collect_examples(states)
    dataset = build_dataset(examples, compiled)
    evaluation = evaluate_dataset(dataset, compiled)
    current = load_state(root)
    prior_hash = coerce_text(current.get("stateHash"))
    state = {
        "kind": "WorldModelCandidateState",
        "schemaVersion": DREAMERV3_CANDIDATE_SCHEMA_VERSION,
        "available": bool(examples),
        "lastUpdatedAt": compiled,
        "statePath": str(DREAMERV3_CANDIDATE_STATE_REL),
        "eventsPath": str(DREAMERV3_CANDIDATE_EVENTS_REL),
        "dataset": dataset,
        "latestEvaluation": evaluation,
        "readinessStatus": coerce_text(evaluation.get("readinessStatus")),
        "modelTrainingStatus": STATUS_NOT_READY_FOR_TRAINING,
        "summary": summarize_state(dataset, evaluation),
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "activatesDreamerV3": False,
        "activatesLearnedWorldModel": False,
        "activatesNeuralCfC": False,
        "mayAct": False,
        "mayMutate": False,
        "maySpeak": False,
    }
    state["stateHash"] = stable_hash({k: v for k, v in state.items() if k != "stateHash"}, 32)
    write_json(root / DREAMERV3_CANDIDATE_STATE_REL, state)
    event_count = 0
    if prior_hash != coerce_text(state.get("stateHash")):
        append_jsonl(
            root / DREAMERV3_CANDIDATE_EVENTS_REL,
            {
                "eventType": "dreamerv3_candidate_dataset_compiled",
                "schemaVersion": DREAMERV3_CANDIDATE_SCHEMA_VERSION,
                "compiledAt": compiled,
                "datasetId": dataset.get("datasetId"),
                "evaluationId": evaluation.get("evaluationId"),
                "readinessStatus": evaluation.get("readinessStatus"),
                "metrics": evaluation.get("metrics"),
                "authority": "evidence_only",
            },
        )
        event_count = 1
    return {
        "status": "PASS" if examples else "SKIP",
        "reason": "dreamerv3_candidate_dataset_compiled" if examples else "no_world_model_candidate_examples",
        "compiledAt": compiled,
        "exampleCount": len(examples),
        "readinessStatus": evaluation.get("readinessStatus"),
        "modelTrainingStatus": STATUS_NOT_READY_FOR_TRAINING,
        "eventCount": event_count,
        "dataset": dataset,
        "evaluation": evaluation,
        "state": state,
        "statePath": str(DREAMERV3_CANDIDATE_STATE_REL),
        "eventsPath": str(DREAMERV3_CANDIDATE_EVENTS_REL),
        "authority": "evidence_only",
        "activatesDreamerV3": False,
        "activatesLearnedWorldModel": False,
        "activatesNeuralCfC": False,
    }


def fact(fact_id: str, text: str, state: dict[str, Any] | None = None) -> dict[str, Any]:
    item = as_dict(state)
    dataset = as_dict(item.get("dataset"))
    return {
        "factId": fact_id,
        "factKind": "dreamerv3_candidate_evidence",
        "sourceRole": "controller",
        "sourceSurface": "dreamerv3_candidate_surface",
        "sourceRef": f"dreamerv3_candidate:{coerce_text(dataset.get('datasetId'))}" if dataset else str(DREAMERV3_CANDIDATE_STATE_REL),
        "text": compact_text(text, 700),
        "freshnessClass": "latest_candidate_dataset",
        "confidence": 0.84,
        "answerAllowed": True,
    }


def limitation_payload(reason: str) -> dict[str, Any]:
    payload = {
        "surfaceId": "dreamerv3_candidate_surface",
        "available": False,
        "freshnessClass": "missing",
        "sourceStateRefs": [str(DREAMERV3_CANDIDATE_STATE_REL), str(DREAMERV3_CANDIDATE_EVENTS_REL)],
        "summary": f"No compact DreamerV3-style candidate evidence is available: {reason}",
        "facts": [
            {
                "factId": "dreamerv3_candidate:limitation",
                "factKind": "surface_limitation",
                "sourceRole": "controller",
                "sourceSurface": "dreamerv3_candidate_surface",
                "sourceRef": str(DREAMERV3_CANDIDATE_STATE_REL),
                "text": f"No compact DreamerV3-style candidate evidence is available: {reason}",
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
    base = as_dict(base_deck)
    workspace = resolve_workspace(as_dict(base.get("sourceCatalog")).get("workspace") or base.get("workspaceRoot") or base.get("workspace"))
    state = load_state(workspace)
    if not state.get("available"):
        return limitation_payload("candidate dataset state is missing or empty")
    dataset = as_dict(state.get("dataset"))
    evaluation = as_dict(state.get("latestEvaluation"))
    metrics = as_dict(evaluation.get("metrics"))
    facts = [
        fact("dreamerv3_candidate:latest", state.get("summary"), state),
        fact(
            "dreamerv3_candidate:dataset_size",
            f"World-model candidate dataset has {metrics.get('exampleCount', 0)} examples across {len(as_dict(dataset.get('sourceCounts')))} source classes.",
            state,
        ),
        fact(
            "dreamerv3_candidate:readiness_status",
            f"Readiness status is {evaluation.get('readinessStatus')}; model training status is {evaluation.get('modelTrainingStatus')}.",
            state,
        ),
        fact(
            "dreamerv3_candidate:baseline_metrics",
            f"Observed coverage={metrics.get('observedCoverage', 0)}, trainable tuple count={metrics.get('trainableTupleCount', 0)}, trainable dirty label ratio={metrics.get('trainableDirtyLabelRatio', 0)}, baseline comparable rollouts={metrics.get('baselineComparableCount', 0)}.",
            state,
        ),
        fact(
            "dreamerv3_candidate:p25_neural_cfc_readiness",
            f"P25 neural CfC readiness is {as_dict(evaluation.get('p25NeuralCfCReadiness')).get('status')}; blockers={', '.join(dedupe_strings(as_dict(evaluation.get('p25NeuralCfCReadiness')).get('blockedReasons'), max_items=6)) or 'none'}.",
            state,
        ),
        fact("dreamerv3_candidate:authority_boundary", AUTHORITY_BOUNDARY, state),
    ]
    payload = {
        "surfaceId": "dreamerv3_candidate_surface",
        "available": True,
        "freshnessClass": "latest_candidate_dataset",
        "sourceStateRefs": [str(DREAMERV3_CANDIDATE_STATE_REL), str(DREAMERV3_CANDIDATE_EVENTS_REL)],
        "summary": compact_text(state.get("summary"), 700),
        "facts": facts,
        "latestEvaluation": {
            "evaluationId": coerce_text(evaluation.get("evaluationId")),
            "datasetId": coerce_text(evaluation.get("datasetId")),
            "readinessStatus": coerce_text(evaluation.get("readinessStatus")),
            "modelTrainingStatus": coerce_text(evaluation.get("modelTrainingStatus")),
            "blockedReasons": dedupe_strings(evaluation.get("blockedReasons"), max_items=8),
            "metrics": metrics,
            "p25NeuralCfCReadiness": as_dict(evaluation.get("p25NeuralCfCReadiness")),
        },
        "datasetSummary": {
            "datasetId": coerce_text(dataset.get("datasetId")),
            "exampleCount": dataset.get("exampleCount"),
            "sourceCounts": as_dict(dataset.get("sourceCounts")),
            "qualityCounts": as_dict(dataset.get("qualityCounts")),
            "splitCounts": as_dict(dataset.get("splitCounts")),
            "recentExamples": as_list(dataset.get("recentExamples"))[:8],
        },
        "omittedRefs": [
            "dreamerv3_candidate:raw_prompts",
            "dreamerv3_candidate:full_trace_payloads",
            "dreamerv3_candidate:lifecycle_jsonl",
            "dreamerv3_candidate:full_examples_by_key",
            "dreamerv3_candidate:external_pages_or_logs",
            "dreamerv3_candidate:debug_output",
        ],
        "claimBoundary": AUTHORITY_BOUNDARY,
        "payloadSize": {},
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ME-ANNA P24 DreamerV3-style candidate helper")
    sub = parser.add_subparsers(dest="command", required=True)
    compile_cmd = sub.add_parser("compile")
    compile_cmd.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    surface_cmd = sub.add_parser("surface")
    surface_cmd.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    args = parser.parse_args(argv)
    if args.command == "compile":
        result = compile_candidate_dataset(args.workspace)
    else:
        result = surface_payload({"workspace": args.workspace})
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
