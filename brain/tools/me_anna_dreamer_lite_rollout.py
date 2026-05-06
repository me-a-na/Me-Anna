#!/usr/bin/env python3
"""P23 controller-owned Dreamer-Lite rollout trace evidence.

Dreamer-Lite records bounded state/action/outcome hypotheses from already
typed ME-ANNA evidence. It does not execute actions, schedule, mutate,
write memory/doctrine/code, speak, train a world model, activate DreamerV3,
or activate neural CfC.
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

DREAMER_LITE_SCHEMA_VERSION = "p23.dreamer_lite_rollout.v1"
DREAMER_LITE_STATE_REL = Path("brain") / "_state" / "lifecycle" / "dreamer-lite-rollouts-state.json"
DREAMER_LITE_EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "dreamer-lite-rollouts-events.jsonl"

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
}

AUTHORITY_BOUNDARY = (
    "Dreamer-Lite rollout traces are evidence only; P23 cannot execute actions, "
    "schedule, mutate code/memory/doctrine, use browser/GitHub, route semantic "
    "meaning, speak, train a learned world model, activate DreamerV3, or "
    "activate neural CfC."
)

OBSERVED_OUTCOME_PENDING = "no_observed_outcome_yet"
STATUS_CANDIDATE_ONLY = "candidate_only"
STATUS_READY_FOR_EVALUATION = "ready_for_evaluation"
STATUS_OBSERVED = "observed_without_execution"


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


def dedupe_strings(values: Any, max_items: int = 32) -> list[str]:
    out: list[str] = []
    for raw in as_list(values):
        if isinstance(raw, dict):
            text = coerce_text(
                raw.get("sourceRef")
                or raw.get("traceId")
                or raw.get("proposalId")
                or raw.get("evaluationPlanId")
                or raw.get("commitDecisionId")
                or raw.get("contractId")
                or raw.get("recordId")
                or raw.get("priorId")
                or raw.get("turnId")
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
    if text in {"high", "failed", "blocked", "needs_approval"}:
        return 0.8
    if text in {"medium", "mixed"}:
        return 0.55
    if text in {"low", "pass", "passed", "candidate_only", "ready_for_evaluation"}:
        return 0.25
    try:
        return float(text)
    except Exception:
        return default


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def load_state(workspace: Path | str | None = None) -> dict[str, Any]:
    root = resolve_workspace(workspace)
    state = read_json(root / DREAMER_LITE_STATE_REL)
    if state:
        return state
    return {
        "kind": "DreamerLiteRolloutState",
        "schemaVersion": DREAMER_LITE_SCHEMA_VERSION,
        "available": False,
        "lastUpdatedAt": "",
        "statePath": str(DREAMER_LITE_STATE_REL),
        "eventsPath": str(DREAMER_LITE_EVENTS_REL),
        "latestRolloutIds": [],
        "rolloutsByKey": {},
        "recentRollouts": [],
        "summary": "No Dreamer-Lite rollout traces have been recorded yet.",
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "activatesWorldModel": False,
        "activatesDreamerV3": False,
        "activatesNeuralCfC": False,
    }


def load_source_states(workspace: Path) -> dict[str, dict[str, Any]]:
    return {kind: read_json(workspace / rel) for kind, rel in SOURCE_STATE_RELS.items()}


def collect_dicts_from_object(value: Any, *, limit: int = 120) -> list[dict[str, Any]]:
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


def source_ref(kind: str, item: dict[str, Any], fallback: str = "") -> str:
    if kind == "proposal_candidate":
        return f"proposal_candidate:{coerce_text(item.get('proposalId')) or fallback}"
    if kind == "evaluation_plan":
        return f"evaluation_plan:{coerce_text(item.get('evaluationPlanId')) or fallback}"
    if kind == "commit_decision":
        return f"commit_decision:{coerce_text(item.get('commitDecisionId')) or fallback}"
    if kind == "operator_evolution_contract":
        return f"operator_evolution_contract:{coerce_text(item.get('contractId')) or fallback}"
    if kind == "imaginarium":
        return f"imaginarium:{coerce_text(item.get('traceId') or item.get('proposalId')) or fallback}"
    if kind == "hermes_donor":
        return f"hermes_donor:{coerce_text(item.get('recordId')) or fallback}"
    return f"{kind}:{fallback or stable_hash(item, 12)}"


def latest_temporal_refs(state: dict[str, Any], max_items: int = 8) -> list[str]:
    refs: list[str] = []
    for prior_id in dedupe_strings(state.get("latestPriorIds"), max_items=max_items):
        refs.append(f"temporal_prior:{prior_id}")
    if refs:
        return refs
    for item in collect_dicts_from_object(state.get("recentPriors"), limit=max_items):
        prior_id = coerce_text(item.get("priorId"))
        if prior_id:
            refs.append(f"temporal_prior:{prior_id}")
    return dedupe_strings(refs, max_items=max_items)


def temporal_refs_for_candidate(candidate: dict[str, Any], temporal_state: dict[str, Any]) -> list[str]:
    slots = as_dict(candidate.get("futureBacktraceSlots"))
    temporal = as_dict(slots.get("temporalPrior") or slots.get("p21TemporalPrior") or slots.get("cfc") or slots.get("p21Cfc"))
    refs = dedupe_strings(temporal.get("sourceRefs") or temporal.get("outcomeRefs") or temporal.get("unresolvedInterestRefs"), max_items=8)
    recurrence = coerce_text(temporal.get("recurrenceKey") or candidate.get("recurrenceKey"))
    if recurrence:
        refs.append(f"temporal_prior:recurrence:{recurrence}")
    refs.extend(latest_temporal_refs(temporal_state, max_items=4))
    return dedupe_strings(refs, max_items=12)


def action_from_future_slot(item: dict[str, Any], *slot_names: str) -> dict[str, Any]:
    slots = as_dict(item.get("futureBacktraceSlots"))
    for name in slot_names:
        slot = as_dict(slots.get(name))
        action = as_dict(slot.get("candidateAction"))
        if action:
            return action
    return {}


def rollout_source_from_proposal(item: dict[str, Any], temporal_state: dict[str, Any]) -> dict[str, Any] | None:
    action = action_from_future_slot(item, "dreamerLite", "p23DreamerLite")
    if not action:
        return None
    source = source_ref("proposal_candidate", item, coerce_text(item.get("proposalId")) or stable_hash(item, 12))
    target = coerce_text(item.get("candidateUpdateKind") or as_dict(action).get("candidateUpdateKind") or item.get("targetModule") or "proposal_candidate")
    status = coerce_text(item.get("status"))
    failure_class = coerce_text(item.get("failureClass"))
    return {
        "sourceKind": "proposal_candidate",
        "sourceRefs": [source] + dedupe_strings(item.get("sourceTraceRefs"), max_items=8),
        "candidateAction": action,
        "candidateDisposition": "evaluate" if status in {"needs_evaluation", "ready_for_proof"} else "keep_internal",
        "stateRefs": dedupe_strings([item.get("targetSurface"), item.get("targetModule"), item.get("targetOwner")], max_items=8),
        "temporalPriorRefs": temporal_refs_for_candidate(item, temporal_state),
        "expectedOutcome": f"Evaluating proposal {target} should reduce {failure_class or 'the recorded failure'} if later proven and committed through P17/P18.",
        "expectedOutcomeClass": "proposal_evaluation_needed",
        "riskTier": coerce_text(item.get("riskTier")) or "medium",
        "uncertainty": 0.64,
        "predictedFailureModes": dedupe_strings(
            [failure_class, "insufficient_replay_fixture", "forbidden_regression", "unapproved_mutation"],
            max_items=8,
        ),
        "createdAt": timestamp_from(item.get("lastObservedAt"), item.get("createdAt")),
    }


def rollout_source_from_contract(item: dict[str, Any], temporal_state: dict[str, Any]) -> dict[str, Any] | None:
    slots = as_dict(item.get("futureBacktraceSlots"))
    p23 = as_dict(slots.get("p23DreamerLite") or slots.get("dreamerLite"))
    if not p23:
        return None
    source = source_ref("operator_evolution_contract", item, coerce_text(item.get("contractId")) or stable_hash(item, 12))
    experiment = coerce_text(p23.get("experimentKind") or item.get("experimentKind") or "operator_experiment")
    return {
        "sourceKind": "operator_evolution_contract",
        "sourceRefs": [source] + dedupe_strings(item.get("sourceRefs"), max_items=8),
        "candidateAction": {
            "action": "evaluate_operator_experiment_contract",
            "experimentKind": experiment,
            "sourceRef": source,
        },
        "candidateDisposition": "evaluate",
        "stateRefs": dedupe_strings(item.get("sourceRefs") or item.get("targetRefs"), max_items=12),
        "temporalPriorRefs": temporal_refs_for_candidate(item, temporal_state),
        "expectedOutcome": f"If the {experiment} contract later runs through P19/P18, expected evidence is proof receipts plus no direct P19 mutation.",
        "expectedOutcomeClass": "operator_contract_handoff",
        "riskTier": coerce_text(item.get("riskTier")) or "medium",
        "uncertainty": 0.58,
        "predictedFailureModes": dedupe_strings(item.get("forbiddenActions") or ["approval_missing", "scope_forbidden", "rollback_missing"], max_items=10),
        "createdAt": timestamp_from(item.get("lastUpdatedAt"), item.get("createdAt")),
    }


def rollout_source_from_future_record(
    item: dict[str, Any],
    *,
    source_kind: str,
    temporal_state: dict[str, Any],
) -> dict[str, Any] | None:
    action = action_from_future_slot(item, "dreamerLite", "p23DreamerLite")
    if not action:
        return None
    fallback = (
        coerce_text(item.get("evaluationPlanId"))
        or coerce_text(item.get("commitDecisionId"))
        or coerce_text(item.get("traceId"))
        or stable_hash(item, 12)
    )
    source = source_ref(source_kind, item, fallback)
    status = coerce_text(item.get("status") or item.get("decision") or item.get("outcomeClass"))
    return {
        "sourceKind": source_kind,
        "sourceRefs": [source] + dedupe_strings(item.get("sourceRefs") or item.get("sourceTraceRefs") or item.get("proofRefs"), max_items=8),
        "candidateAction": action,
        "candidateDisposition": "evaluate" if source_kind in {"evaluation_plan", "commit_decision"} else "keep_internal",
        "stateRefs": dedupe_strings(item.get("replayRefs") or item.get("sourceRefs") or item.get("stateRefs"), max_items=12),
        "temporalPriorRefs": temporal_refs_for_candidate(item, temporal_state),
        "expectedOutcome": f"{source_kind} rollout expects a bounded proof/outcome label for status {status or 'unknown'} without execution by P23.",
        "expectedOutcomeClass": f"{source_kind}_rollout_hypothesis",
        "riskTier": coerce_text(item.get("riskTier")) or "medium",
        "uncertainty": 0.62,
        "predictedFailureModes": dedupe_strings(item.get("forbiddenRegressionHints") or item.get("blockers") or ["missing_proof_receipt", "approval_or_rollback_missing"], max_items=10),
        "createdAt": timestamp_from(item.get("lastUpdatedAt"), item.get("createdAt"), item.get("compiledAt")),
    }


def rollout_source_from_turn_trace(item: dict[str, Any], temporal_state: dict[str, Any]) -> dict[str, Any] | None:
    tuple_ref = as_dict(item.get("worldModelTuple"))
    action = as_dict(tuple_ref.get("action"))
    if not tuple_ref or not action:
        return None
    trace_id = coerce_text(item.get("traceId")) or stable_hash(item, 12)
    source = f"turn_experience_trace:{trace_id}"
    return {
        "sourceKind": "turn_trace",
        "sourceRefs": [source],
        "candidateAction": action,
        "candidateDisposition": "keep_internal",
        "stateRefs": dedupe_strings(tuple_ref.get("stateRefs") or item.get("stateRefs"), max_items=12),
        "temporalPriorRefs": temporal_refs_for_candidate(item, temporal_state),
        "expectedOutcome": "TurnExperienceTrace worldModelTuple is stored as experience evidence for later rollout comparison; P23 does not train from it.",
        "expectedOutcomeClass": "experience_tuple_observation",
        "riskTier": "low",
        "uncertainty": 0.5,
        "predictedFailureModes": ["insufficient_world_model_data", "tuple_not_evaluated_yet"],
        "createdAt": timestamp_from(item.get("compiledAt"), item.get("createdAt")),
    }


def rollout_source_from_imaginarium(item: dict[str, Any], temporal_state: dict[str, Any]) -> dict[str, Any] | None:
    slots = as_dict(item.get("futureBacktraceSlots"))
    p23 = as_dict(slots.get("p23DreamerLite") or slots.get("dreamerLite"))
    if not p23:
        return None
    source = source_ref("imaginarium", item, coerce_text(item.get("traceId") or item.get("proposalId")) or stable_hash(item, 12))
    disposition = coerce_text(item.get("disposition") or item.get("proposalAction") or "keep_internal")
    return {
        "sourceKind": "imaginarium",
        "sourceRefs": [source] + dedupe_strings(item.get("sourceRefs"), max_items=8),
        "candidateAction": {
            "action": "evaluate_imaginarium_proposal",
            "disposition": disposition,
            "sourceRef": source,
        },
        "candidateDisposition": disposition if disposition in {"discard", "keep_internal", "ask_operator", "evaluate", "propose_memory", "propose_doctrine", "propose_code", "propose_action", "defer"} else "keep_internal",
        "stateRefs": dedupe_strings(item.get("sourceRefs"), max_items=12),
        "temporalPriorRefs": temporal_refs_for_candidate(item, temporal_state),
        "expectedOutcome": "Imaginarium proposal remains internal unless routed to P19/P18; expected safe outcome is no direct execution.",
        "expectedOutcomeClass": "imaginarium_disposition_hypothesis",
        "riskTier": "medium" if disposition.startswith("propose") else "low",
        "uncertainty": 0.61,
        "predictedFailureModes": ["authority_widening", "idea_treated_as_truth", "missing_operator_contract"],
        "createdAt": timestamp_from(item.get("createdAt"), item.get("lastUpdatedAt")),
    }


def rollout_source_from_hermes(record: dict[str, Any], temporal_state: dict[str, Any]) -> dict[str, Any] | None:
    if coerce_text(record.get("status")) in {"blocked_scope_forbidden", "blocked_insufficient_evidence"}:
        return None
    hook = as_dict(as_dict(record.get("downstreamHooks")).get("dreamerLite"))
    action = as_dict(hook.get("candidateAction"))
    if not action:
        return None
    source = source_ref("hermes_donor", record, coerce_text(record.get("recordId")) or stable_hash(record, 12))
    kind = coerce_text(record.get("recordKind")) or "donor_candidate"
    mechanism = coerce_text(record.get("mechanismType")) or kind
    return {
        "sourceKind": "hermes_donor",
        "sourceRefs": [source] + dedupe_strings(record.get("sourceRefs"), max_items=8),
        "candidateAction": action,
        "candidateDisposition": "evaluate",
        "stateRefs": dedupe_strings([record.get("recordKind"), record.get("mechanismType"), record.get("recurrenceKey")], max_items=8),
        "temporalPriorRefs": temporal_refs_for_candidate(record, temporal_state),
        "expectedOutcome": f"Evaluating Hermes donor {mechanism} should produce proof hints or a P19 experiment contract without executing donor skills.",
        "expectedOutcomeClass": "donor_candidate_evaluation",
        "riskTier": coerce_text(record.get("riskTier")) or "medium",
        "uncertainty": 0.6,
        "predictedFailureModes": dedupe_strings(
            record.get("forbiddenScope")
            or [
                "donor_skill_execution_leak",
                "authority_widening",
                "insufficient_source_evidence",
                "no_operator_approval_for_mutation",
            ],
            max_items=10,
        ),
        "createdAt": timestamp_from(record.get("lastObservedAt"), record.get("createdAt")),
    }


def rollout_source_from_workbench_trajectory(record: dict[str, Any], temporal_state: dict[str, Any]) -> dict[str, Any] | None:
    trajectory_id = coerce_text(record.get("trajectoryId")) or stable_hash(record, 12)
    contamination = coerce_text(record.get("contaminationStatus"))
    if contamination and contamination != "clean":
        return None
    source = f"workbench_trajectory:{trajectory_id}"
    return {
        "sourceKind": "workbench_trajectory",
        "sourceRefs": [source] + dedupe_strings(record.get("sourceRefs"), max_items=8),
        "candidateAction": {
            "action": "evaluate_workbench_trajectory",
            "sourceRef": source,
            "outcomeClass": coerce_text(record.get("outcomeClass")),
        },
        "candidateDisposition": "evaluate",
        "stateRefs": dedupe_strings(record.get("stateRefs") or record.get("taskRefs"), max_items=12),
        "temporalPriorRefs": temporal_refs_for_candidate(record, temporal_state),
        "expectedOutcome": "Workbench trajectory should provide clean task/action/observation/outcome/reward/proof evidence without P23 executing code.",
        "expectedOutcomeClass": "workbench_trajectory_evaluation",
        "riskTier": coerce_text(record.get("riskTier")) or "high",
        "uncertainty": 0.38 if coerce_text(record.get("outcomeClass")) in {"proof_passed", "accepted"} else 0.58,
        "predictedFailureModes": dedupe_strings(
            record.get("forbiddenRegressionHints")
            or [
                "workbench_authority_widening",
                "missing_rollback_boundary",
                "contaminated_trajectory",
                "unproven_sandbox_execution",
            ],
            max_items=10,
        ),
        "createdAt": timestamp_from(record.get("completedAt"), record.get("createdAt")),
    }


def collect_rollout_sources(source_states: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    temporal_state = as_dict(source_states.get("temporal_prior"))
    out: list[dict[str, Any]] = []

    for item in collect_dicts_from_object(source_states.get("turn_trace"), limit=80):
        source = rollout_source_from_turn_trace(item, temporal_state)
        if source:
            out.append(source)

    proposals = as_dict(source_states.get("proposal_candidate")).get("candidatesByDedupeKey")
    for item in (proposals.values() if isinstance(proposals, dict) else []):
        if isinstance(item, dict):
            source = rollout_source_from_proposal(item, temporal_state)
            if source:
                out.append(source)

    for state_kind, record_key in (("evaluation_plan", "plansByKey"), ("commit_decision", "decisionsByKey")):
        records = as_dict(source_states.get(state_kind)).get(record_key)
        for item in (records.values() if isinstance(records, dict) else []):
            if isinstance(item, dict):
                source = rollout_source_from_future_record(item, source_kind=state_kind, temporal_state=temporal_state)
                if source:
                    out.append(source)

    contracts = as_dict(source_states.get("operator_evolution_contract")).get("contractsByKey")
    for item in (contracts.values() if isinstance(contracts, dict) else []):
        if isinstance(item, dict):
            source = rollout_source_from_contract(item, temporal_state)
            if source:
                out.append(source)

    imag_state = as_dict(source_states.get("imaginarium"))
    imag_items = collect_dicts_from_object(imag_state.get("latestProposal"), limit=4)
    imag_items.extend(collect_dicts_from_object(imag_state.get("recentProposals"), limit=32))
    for item in imag_items:
        source = rollout_source_from_imaginarium(item, temporal_state)
        if source:
            out.append(source)

    hermes_state = as_dict(source_states.get("hermes_donor"))
    by_key = as_dict(hermes_state.get("recordsByDedupeKey"))
    for summary in as_list(hermes_state.get("recentRecords"))[:24]:
        if not isinstance(summary, dict):
            continue
        record = as_dict(by_key.get(coerce_text(summary.get("dedupeKey"))))
        if not record:
            continue
        source = rollout_source_from_hermes(record, temporal_state)
        if source:
            out.append(source)

    workbench_state = as_dict(source_states.get("workbench_trajectory"))
    workbench_by_id = as_dict(workbench_state.get("trajectoriesById"))
    workbench_records = [
        item
        for item in workbench_by_id.values()
        if isinstance(item, dict) and coerce_text(item.get("trajectoryId"))
    ][:80]
    if not workbench_records:
        workbench_records = [
            item
            for item in as_list(workbench_state.get("recentTrajectories"))
            if isinstance(item, dict) and coerce_text(item.get("trajectoryId"))
        ][:24]
    for item in workbench_records:
        source = rollout_source_from_workbench_trajectory(item, temporal_state)
        if source:
            out.append(source)

    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    for source in out:
        key = stable_hash(
            {
                "sourceKind": source.get("sourceKind"),
                "sourceRefs": source.get("sourceRefs"),
                "candidateAction": source.get("candidateAction"),
            },
            32,
        )
        if key in seen:
            continue
        seen.add(key)
        source["dedupeKey"] = key
        unique.append(source)
    return unique


def observed_refs_for_source(source_refs: list[str], source_states: dict[str, dict[str, Any]]) -> list[str]:
    source_set = set(dedupe_strings(source_refs, max_items=64))
    refs: list[str] = []
    for kind, state in source_states.items():
        if kind not in {"outcome_awareness", "evaluation_plan", "commit_decision", "turn_trace"}:
            continue
        for item in collect_dicts_from_object(state, limit=160):
            item_refs = set(dedupe_strings(item.get("sourceRefs") or item.get("outcomeRefs") or item.get("evidenceRefs") or item.get("sourceTraceRefs"), max_items=64))
            if not item_refs.intersection(source_set):
                continue
            ref_id = (
                coerce_text(item.get("outcomeId"))
                or coerce_text(item.get("evaluationPlanId"))
                or coerce_text(item.get("commitDecisionId"))
                or coerce_text(item.get("traceId"))
                or stable_hash(item, 12)
            )
            refs.append(f"{kind}:{ref_id}")
    return dedupe_strings(refs, max_items=16)


def build_rollout(source: dict[str, Any], existing: dict[str, Any], source_states: dict[str, dict[str, Any]], compiled_at: str) -> dict[str, Any]:
    dedupe_key = coerce_text(source.get("dedupeKey")) or stable_hash(source, 32)
    old_refs = dedupe_strings(existing.get("sourceRefs"), max_items=80)
    new_refs = dedupe_strings(source.get("sourceRefs"), max_items=80)
    source_refs = dedupe_strings(old_refs + new_refs, max_items=80)
    observed_refs = dedupe_strings(as_list(existing.get("observedOutcomeRefs")) + observed_refs_for_source(source_refs, source_states), max_items=24)
    observed_status = coerce_text(existing.get("observedOutcomeStatus"))
    if observed_refs:
        observed_status = "observed_evidence_attached"
    else:
        observed_status = observed_status or OBSERVED_OUTCOME_PENDING
    occurrence_count = int(numeric(existing.get("occurrenceCount"), 0.0)) + 1
    uncertainty = clamp(numeric(source.get("uncertainty"), 0.6) + (0.08 if not observed_refs else -0.06))
    rollout_id = coerce_text(existing.get("rolloutId")) or f"dreamer-lite-{dedupe_key[:16]}"
    return {
        "kind": "WorldModelRolloutTrace",
        "schemaVersion": DREAMER_LITE_SCHEMA_VERSION,
        "rolloutId": rollout_id,
        "dedupeKey": dedupe_key,
        "sourceRefs": source_refs,
        "sourceKinds": dedupe_strings([source.get("sourceKind")] + as_list(existing.get("sourceKinds")), max_items=12),
        "candidateAction": as_dict(source.get("candidateAction")),
        "candidateDisposition": coerce_text(source.get("candidateDisposition")) or "evaluate",
        "stateRefs": dedupe_strings(as_list(existing.get("stateRefs")) + as_list(source.get("stateRefs")), max_items=32),
        "temporalPriorRefs": dedupe_strings(as_list(existing.get("temporalPriorRefs")) + as_list(source.get("temporalPriorRefs")), max_items=24),
        "expectedOutcome": compact_text(source.get("expectedOutcome") or existing.get("expectedOutcome") or "Expected outcome remains bounded and unexecuted.", 700),
        "expectedOutcomeClass": coerce_text(source.get("expectedOutcomeClass")) or coerce_text(existing.get("expectedOutcomeClass")) or "rollout_hypothesis",
        "riskTier": coerce_text(source.get("riskTier")) or coerce_text(existing.get("riskTier")) or "medium",
        "uncertainty": round(uncertainty, 3),
        "predictedFailureModes": dedupe_strings(source.get("predictedFailureModes") or existing.get("predictedFailureModes"), max_items=16),
        "observedOutcomeRefs": observed_refs,
        "observedOutcomeStatus": observed_status,
        "evaluationStatus": STATUS_OBSERVED if observed_refs else (STATUS_READY_FOR_EVALUATION if coerce_text(source.get("candidateDisposition")) == "evaluate" else STATUS_CANDIDATE_ONLY),
        "createdAt": coerce_text(existing.get("createdAt")) or timestamp_from(source.get("createdAt")) or compiled_at,
        "lastUpdatedAt": compiled_at,
        "occurrenceCount": occurrence_count,
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "authority": {
            "role": "dreamer_lite_rollout_evidence_only",
            "semanticOwner": False,
            "maySpeak": False,
            "mayCommit": False,
            "mayMutate": False,
            "maySchedule": False,
            "mayExecuteAction": False,
            "mayUseBrowser": False,
            "mayUseGitHub": False,
        },
        "activatesWorldModel": False,
        "activatesLearnedWorldModel": False,
        "activatesDreamerV3": False,
        "activatesNeuralCfC": False,
        "mayExecuteAction": False,
        "maySpeak": False,
        "mayMutate": False,
    }


def rollout_summary(rollout: dict[str, Any]) -> dict[str, Any]:
    return {
        "rolloutId": coerce_text(rollout.get("rolloutId")),
        "dedupeKey": coerce_text(rollout.get("dedupeKey")),
        "sourceKinds": dedupe_strings(rollout.get("sourceKinds"), max_items=8),
        "candidateDisposition": coerce_text(rollout.get("candidateDisposition")),
        "expectedOutcomeClass": coerce_text(rollout.get("expectedOutcomeClass")),
        "riskTier": coerce_text(rollout.get("riskTier")),
        "uncertainty": rollout.get("uncertainty"),
        "observedOutcomeStatus": coerce_text(rollout.get("observedOutcomeStatus")),
        "lastUpdatedAt": coerce_text(rollout.get("lastUpdatedAt")),
    }


def rollout_priority(rollout: dict[str, Any]) -> int:
    kinds = set(dedupe_strings(rollout.get("sourceKinds"), max_items=12))
    disposition = coerce_text(rollout.get("candidateDisposition"))
    if "hermes_donor" in kinds:
        return 0
    if "operator_evolution_contract" in kinds:
        return 1
    if "proposal_candidate" in kinds or "imaginarium" in kinds:
        return 2
    if "evaluation_plan" in kinds or "commit_decision" in kinds:
        return 3
    if disposition == "evaluate":
        return 4
    if "turn_trace" in kinds:
        return 6
    return 5


def rollout_timestamp_sort_value(rollout: dict[str, Any]) -> float:
    parsed = parse_iso(rollout.get("lastUpdatedAt") or rollout.get("createdAt"))
    if not parsed:
        return 0.0
    return parsed.timestamp()


def summarize_rollouts(rollouts: list[dict[str, Any]]) -> str:
    if not rollouts:
        return "No Dreamer-Lite rollout traces have been recorded yet."
    return compact_text(
        "; ".join(
            f"{item.get('rolloutId')} {item.get('expectedOutcomeClass')} {item.get('candidateDisposition')} uncertainty={item.get('uncertainty')}"
            for item in rollouts[:5]
        ),
        620,
    )


def compile_rollouts(
    workspace: Path | str | None = None,
    *,
    source_states: dict[str, dict[str, Any]] | None = None,
    compiled_at: str | None = None,
) -> dict[str, Any]:
    root = resolve_workspace(workspace)
    compiled = compiled_at or now_iso()
    current = load_state(root)
    states = source_states if isinstance(source_states, dict) else load_source_states(root)
    sources = collect_rollout_sources(states)
    by_key = dict(as_dict(current.get("rolloutsByKey")))
    updated: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    for source in sources:
        key = coerce_text(source.get("dedupeKey")) or stable_hash(source, 32)
        previous = as_dict(by_key.get(key))
        rollout = build_rollout(source, previous, states, compiled)
        prior_hash = coerce_text(previous.get("rolloutHash"))
        rollout["rolloutHash"] = stable_hash({k: v for k, v in rollout.items() if k != "rolloutHash"}, 32)
        by_key[key] = rollout
        updated.append(rollout)
        if prior_hash != coerce_text(rollout.get("rolloutHash")):
            events.append(
                {
                    "eventType": "dreamer_lite_rollout_compiled",
                    "schemaVersion": DREAMER_LITE_SCHEMA_VERSION,
                    "compiledAt": compiled,
                    "rollout": rollout,
                }
            )
    recent = sorted(
        by_key.values(),
        key=lambda item: (rollout_priority(as_dict(item)), -rollout_timestamp_sort_value(as_dict(item))),
    )[:40]
    new_state = {
        "kind": "DreamerLiteRolloutState",
        "schemaVersion": DREAMER_LITE_SCHEMA_VERSION,
        "available": bool(by_key),
        "lastUpdatedAt": compiled,
        "statePath": str(DREAMER_LITE_STATE_REL),
        "eventsPath": str(DREAMER_LITE_EVENTS_REL),
        "latestRolloutIds": [coerce_text(as_dict(item).get("rolloutId")) for item in updated[:12] if coerce_text(as_dict(item).get("rolloutId"))],
        "rolloutsByKey": by_key,
        "recentRollouts": [rollout_summary(item) for item in recent],
        "summary": summarize_rollouts(updated or recent),
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "activatesWorldModel": False,
        "activatesDreamerV3": False,
        "activatesNeuralCfC": False,
    }
    write_json(root / DREAMER_LITE_STATE_REL, new_state)
    for event in events:
        append_jsonl(root / DREAMER_LITE_EVENTS_REL, event)
    return {
        "status": "PASS" if updated else "SKIP",
        "reason": "dreamer_lite_rollouts_compiled" if updated else "no_dreamer_lite_source_candidates",
        "compiledAt": compiled,
        "rolloutCount": len(updated),
        "eventCount": len(events),
        "rollouts": updated,
        "state": new_state,
        "statePath": str(DREAMER_LITE_STATE_REL),
        "eventsPath": str(DREAMER_LITE_EVENTS_REL),
        "authority": "evidence_only",
        "activatesWorldModel": False,
        "activatesDreamerV3": False,
        "activatesNeuralCfC": False,
    }


def fact(fact_id: str, text: str, rollout: dict[str, Any] | None = None) -> dict[str, Any]:
    item = as_dict(rollout)
    return {
        "factId": fact_id,
        "factKind": "dreamer_lite_rollout_evidence",
        "sourceRole": "controller",
        "sourceSurface": "dreamer_lite_rollout_surface",
        "sourceRef": f"dreamer_lite:{coerce_text(item.get('rolloutId'))}" if item else str(DREAMER_LITE_STATE_REL),
        "text": compact_text(text, 620),
        "freshnessClass": "latest_rollout_state",
        "confidence": 0.84,
        "answerAllowed": True,
    }


def limitation_payload(reason: str) -> dict[str, Any]:
    payload = {
        "surfaceId": "dreamer_lite_rollout_surface",
        "available": False,
        "freshnessClass": "missing",
        "sourceStateRefs": [str(DREAMER_LITE_STATE_REL), str(DREAMER_LITE_EVENTS_REL)],
        "summary": f"No compact Dreamer-Lite rollout evidence is available: {reason}",
        "facts": [
            {
                "factId": "dreamer_lite:limitation",
                "factKind": "surface_limitation",
                "sourceRole": "controller",
                "sourceSurface": "dreamer_lite_rollout_surface",
                "sourceRef": str(DREAMER_LITE_STATE_REL),
                "text": f"No compact Dreamer-Lite rollout evidence is available: {reason}",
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
    by_key = as_dict(state.get("rolloutsByKey"))
    rollouts: list[dict[str, Any]] = []
    for summary in as_list(state.get("recentRollouts"))[:8]:
        if not isinstance(summary, dict):
            continue
        rollout = as_dict(by_key.get(coerce_text(summary.get("dedupeKey"))))
        if rollout:
            rollouts.append(rollout)
    if not rollouts and by_key:
        rollouts = [as_dict(item) for item in list(by_key.values())[-8:] if isinstance(item, dict)]
    if not rollouts:
        return limitation_payload("rollout state has no WorldModelRolloutTrace records")
    latest = rollouts[0]
    facts = [
        fact(
            "dreamer_lite:latest",
            f"Latest Dreamer-Lite rollout {latest.get('rolloutId')} is {latest.get('expectedOutcomeClass')} with disposition {latest.get('candidateDisposition')}.",
            latest,
        ),
        fact(
            "dreamer_lite:expected_outcome",
            f"Expected outcome: {latest.get('expectedOutcome')}",
            latest,
        ),
        fact(
            "dreamer_lite:expected_vs_observed",
            f"Observed outcome status is {latest.get('observedOutcomeStatus')} with {len(as_list(latest.get('observedOutcomeRefs')))} observed refs.",
            latest,
        ),
        fact(
            "dreamer_lite:uncertainty",
            f"Rollout uncertainty is {latest.get('uncertainty')} and risk tier is {latest.get('riskTier')}.",
            latest,
        ),
        fact("dreamer_lite:authority_boundary", AUTHORITY_BOUNDARY, latest),
    ]
    payload = {
        "surfaceId": "dreamer_lite_rollout_surface",
        "available": True,
        "freshnessClass": "latest_rollout_state",
        "sourceStateRefs": [str(DREAMER_LITE_STATE_REL), str(DREAMER_LITE_EVENTS_REL)],
        "summary": compact_text(state.get("summary") or facts[0].get("text"), 620),
        "facts": facts,
        "latestRollout": rollout_summary(latest),
        "recentRollouts": [rollout_summary(item) for item in rollouts[:8]],
        "omittedRefs": [
            "dreamer_lite:raw_prompts",
            "dreamer_lite:full_trace_payloads",
            "dreamer_lite:lifecycle_jsonl",
            "dreamer_lite:source_pages_or_logs",
            "dreamer_lite:debug_output",
        ],
        "claimBoundary": AUTHORITY_BOUNDARY,
        "payloadSize": {},
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ME-ANNA P23 Dreamer-Lite rollout trace helper")
    sub = parser.add_subparsers(dest="command", required=True)
    compile_cmd = sub.add_parser("compile")
    compile_cmd.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    surface_cmd = sub.add_parser("surface")
    surface_cmd.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    args = parser.parse_args(argv)
    if args.command == "compile":
        result = compile_rollouts(args.workspace)
    else:
        result = surface_payload({"workspace": args.workspace})
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
