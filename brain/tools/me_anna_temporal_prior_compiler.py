#!/usr/bin/env python3
"""P21 controller-owned Temporal Prior Compiler for ME-ANNA.

This module aggregates existing P15-P20 evidence into compact temporal priors.
It is not the neural CfC architecture. It does not route semantic meaning,
speak, mutate, schedule, write memory/doctrine, or activate a learned world
model.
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

TEMPORAL_PRIOR_SCHEMA_VERSION = "p21.temporal_prior_compiler.v1"
TEMPORAL_PRIOR_STATE_REL = Path("brain") / "_state" / "lifecycle" / "temporal-priors-state.json"
TEMPORAL_PRIOR_EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "temporal-priors-events.jsonl"
LEGACY_CFC_STATE_REL = Path("brain") / "_state" / "lifecycle" / "cfc-temporal-priors-state.json"
LEGACY_CFC_EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "cfc-temporal-priors-events.jsonl"
# Compatibility aliases for already persisted P21 records and callers.
CFC_SCHEMA_VERSION = TEMPORAL_PRIOR_SCHEMA_VERSION
CFC_STATE_REL = TEMPORAL_PRIOR_STATE_REL
CFC_EVENTS_REL = TEMPORAL_PRIOR_EVENTS_REL

AUTHORITY_BOUNDARY = (
    "Temporal priors are advisory evidence only; they cannot route semantic "
    "meaning, own final speech, mutate memory/doctrine/code, schedule, execute "
    "actions, activate a learned world model, or claim to be a neural CfC model."
)

SOURCE_STATE_RELS = {
    "turn_trace": Path("brain") / "_state" / "lifecycle" / "turn-experience-trace-state.json",
    "outcome_awareness": Path("brain") / "_state" / "lifecycle" / "outcome-awareness-state.json",
    "proposal_candidate": Path("brain") / "_state" / "lifecycle" / "proposal-candidates-state.json",
    "evaluation_plan": Path("brain") / "_state" / "lifecycle" / "evaluation-plans-state.json",
    "commit_decision": Path("brain") / "_state" / "lifecycle" / "commit-decisions-state.json",
    "operator_evolution_contract": Path("brain") / "_state" / "lifecycle" / "operator-evolution-contracts-state.json",
    "context_attention": Path("brain") / "_state" / "lifecycle" / "context-attention-state.json",
    "imaginarium": Path("brain") / "_state" / "lifecycle" / "imaginarium-mode-state.json",
    "workbench_trajectory": Path("brain") / "_state" / "lifecycle" / "workbench-trajectory-state.json",
    "delivery_receipt": Path("brain") / "_state" / "lifecycle" / "operator-message-delivery-state.json",
}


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


def read_json(path: Path) -> dict[str, Any]:
    try:
        if not path.exists():
            return {}
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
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


def seconds_between(start: Any, end: Any) -> float | None:
    left = parse_iso(start)
    right = parse_iso(end)
    if not left or not right:
        return None
    return max(0.0, (right - left).total_seconds())


def numeric(value: Any, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = coerce_text(value).lower()
    if text in {"high", "hot", "urgent", "failed", "failure", "blocked"}:
        return 0.8
    if text in {"medium"}:
        return 0.55
    if text in {"low", "none", "not_required", "passed", "pass"}:
        return 0.1
    try:
        return float(text)
    except Exception:
        return default


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def dedupe_strings(values: Any, max_items: int = 32) -> list[str]:
    out: list[str] = []
    for value in as_list(values):
        if isinstance(value, dict):
            text = coerce_text(
                value.get("sourceRef")
                or value.get("traceId")
                or value.get("turnId")
                or value.get("id")
                or value.get("ref")
                or value.get("factId")
                or value.get("surfaceId")
            )
        else:
            text = coerce_text(value)
        if text and text not in out:
            out.append(compact_text(text, 500))
        if len(out) >= max_items:
            break
    return out


def load_state(workspace: Path | None = None) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    state = read_json(root / TEMPORAL_PRIOR_STATE_REL) or read_json(root / LEGACY_CFC_STATE_REL)
    if state:
        return state
    return {
        "kind": "TemporalPriorCompilerState",
        "schemaVersion": TEMPORAL_PRIOR_SCHEMA_VERSION,
        "available": False,
        "lastUpdatedAt": "",
        "statePath": str(TEMPORAL_PRIOR_STATE_REL),
        "eventsPath": str(TEMPORAL_PRIOR_EVENTS_REL),
        "latestPriorIds": [],
        "priorsByKey": {},
        "recentPriors": [],
        "summary": "No temporal priors have been recorded yet.",
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "activatesCfc": False,
        "activatesNeuralCfC": False,
    }


def collect_dicts_from_object(value: Any, *, limit: int = 80) -> list[dict[str, Any]]:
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
        elif isinstance(item, list):
            for child in item:
                visit(child)
                if len(out) >= limit:
                    break

    visit(value)
    return out


def load_source_states(workspace: Path) -> dict[str, dict[str, Any]]:
    return {kind: read_json(workspace / rel) for kind, rel in SOURCE_STATE_RELS.items()}


def timestamp_from(*values: Any) -> str:
    for value in values:
        text = coerce_text(value)
        if parse_iso(text):
            return text
    return ""


def signal_ref(kind: str, item: dict[str, Any], fallback: str) -> str:
    for key in (
        "traceId",
        "proposalId",
        "candidateId",
        "evaluationPlanId",
        "commitDecisionId",
        "contractId",
        "decisionId",
        "outcomeId",
        "messageId",
        "deliveryMessageId",
        "turnId",
    ):
        text = coerce_text(item.get(key))
        if text:
            return f"{kind}:{text}"
    return f"{kind}:{fallback}"


def outcome_score(value: Any) -> float:
    item = as_dict(value)
    if "rewardProxy" in item:
        return clamp(numeric(item.get("rewardProxy"), 0.0), -1.0, 1.0)
    text = " ".join(
        coerce_text(part).lower()
        for part in (
            item.get("outcomeClass"),
            item.get("resultStatus"),
            item.get("status"),
            item.get("decision"),
            item.get("validationStatus"),
        )
    )
    if any(token in text for token in ("fail", "blocked", "missing", "mismatch", "rejected", "timeout")):
        return -1.0
    if any(token in text for token in ("pass", "passed", "delivered", "completed", "resolved", "recorded")):
        return 1.0
    return 0.0


def failure_pressure_from_text(value: Any) -> float:
    text = coerce_text(value).lower()
    if not text:
        return 0.0
    if any(token in text for token in ("fail", "blocked", "missing", "mismatch", "timeout", "stale", "over_hard_cap")):
        return 0.65
    if any(token in text for token in ("deferred", "approval_required", "proof_ready", "needs_evaluation")):
        return 0.35
    return 0.0


def make_signal(
    *,
    kind: str,
    recurrence_key: str,
    source_ref: str,
    timestamp: str,
    salience: float = 0.2,
    freshness_ref: str = "",
    failure_pressure: float = 0.0,
    instability: float = 0.0,
    confidence_drift: float = 0.0,
    outcome: float = 0.0,
    outcome_class: str = "",
    source_refs: list[str] | None = None,
    summary: str = "",
) -> dict[str, Any]:
    return {
        "kind": kind,
        "recurrenceKey": recurrence_key,
        "sourceRef": source_ref,
        "sourceKind": kind,
        "timestamp": timestamp,
        "salience": round(clamp(salience), 3),
        "freshnessRef": freshness_ref or timestamp,
        "failurePressure": round(clamp(failure_pressure), 3),
        "instability": round(clamp(instability), 3),
        "confidenceDrift": round(clamp(abs(confidence_drift)), 3),
        "outcomeScore": round(clamp(outcome, -1.0, 1.0), 3),
        "outcomeClass": compact_text(outcome_class, 120),
        "sourceRefs": dedupe_strings(source_refs or [source_ref], max_items=16),
        "summary": compact_text(summary, 300),
    }


def signals_from_turn_traces(state: dict[str, Any]) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    candidates.extend(collect_dicts_from_object(state.get("latestTrace"), limit=1))
    candidates.extend(collect_dicts_from_object(state.get("recentTraces"), limit=80))
    candidates.extend([item for item in as_dict(state.get("byTurnId")).values() if isinstance(item, dict)])
    candidates.extend([item for item in as_dict(state.get("latestBySession")).values() if isinstance(item, dict)])
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in candidates:
        trace_id = coerce_text(item.get("traceId"))
        if trace_id and trace_id in seen:
            continue
        feature = as_dict(item.get("temporalPriorFeatureVector")) or as_dict(item.get("cfcFeatureVector"))
        recurrence = coerce_text(feature.get("recurrenceKey")) or coerce_text(as_dict(item.get("creditAssignment")).get("recurrenceKey"))
        if not recurrence:
            continue
        seen.add(trace_id or stable_hash(item))
        validation = as_dict(item.get("validationTrace"))
        failures = as_list(validation.get("missingEvidence")) + as_list(item.get("predictionErrors"))
        outcome = as_dict(item.get("outcomeTrace"))
        source_ref = signal_ref("turn_experience_trace", item, recurrence)
        out.append(
            make_signal(
                kind="turn_experience_trace",
                recurrence_key=recurrence,
                source_ref=source_ref,
                timestamp=timestamp_from(item.get("compiledAt"), item.get("createdAt"), feature.get("timestamp")),
                salience=numeric(feature.get("salience"), 0.2),
                failure_pressure=max(numeric(feature.get("repeatedFailurePressure"), 0.0), 0.4 if failures else 0.0, failure_pressure_from_text(outcome.get("outcomeClass"))),
                instability=numeric(feature.get("instability"), 0.0),
                confidence_drift=numeric(feature.get("confidenceDrift"), 0.0),
                outcome=outcome_score(outcome),
                outcome_class=outcome.get("outcomeClass"),
                source_refs=[source_ref, f"turn:{coerce_text(item.get('turnId'))}"],
                summary=f"Trace recurrence {recurrence} outcome {coerce_text(outcome.get('outcomeClass')) or 'unknown'}.",
            )
        )
    return out


def signals_from_future_slots(state: dict[str, Any], *, state_kind: str, records_key: str, id_key: str) -> list[dict[str, Any]]:
    raw_records = state.get(records_key)
    if isinstance(raw_records, dict):
        if "futureBacktraceSlots" in raw_records or id_key in raw_records:
            records = [raw_records]
        else:
            records = [item for item in raw_records.values() if isinstance(item, dict)]
    else:
        records = collect_dicts_from_object(raw_records, limit=100)
    if not records and state_kind == "imaginarium":
        records = collect_dicts_from_object(state.get("latestProposal"), limit=1)
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in records:
        source_id = coerce_text(item.get(id_key)) or stable_hash(item)
        if source_id in seen:
            continue
        seen.add(source_id)
        slots = as_dict(item.get("futureBacktraceSlots"))
        temporal_prior = as_dict(slots.get("temporalPrior") or slots.get("p21TemporalPrior") or slots.get("cfc") or slots.get("p21Cfc"))
        recurrence = coerce_text(temporal_prior.get("recurrenceKey") or item.get("recurrenceKey"))
        if not recurrence:
            continue
        status = coerce_text(item.get("status") or item.get("decision") or item.get("proposalAction"))
        outcome = outcome_score({"status": status, "decision": item.get("decision")})
        source_ref = signal_ref(state_kind, item, source_id)
        out.append(
            make_signal(
                kind=state_kind,
                recurrence_key=recurrence,
                source_ref=source_ref,
                timestamp=timestamp_from(item.get("lastUpdatedAt"), item.get("createdAt"), item.get("decidedAt"), temporal_prior.get("timingFreshnessRef"), temporal_prior.get("freshness")),
                salience=numeric(temporal_prior.get("salience"), numeric(item.get("salience"), 0.35)),
                failure_pressure=max(numeric(temporal_prior.get("pressure"), 0.0), failure_pressure_from_text(status), failure_pressure_from_text(item.get("failureClass"))),
                instability=numeric(temporal_prior.get("instability"), 0.0),
                confidence_drift=numeric(temporal_prior.get("confidenceDrift") or temporal_prior.get("confidenceDelta"), 0.0),
                outcome=outcome,
                outcome_class=status,
                source_refs=[source_ref] + dedupe_strings(temporal_prior.get("outcomeRefs") or temporal_prior.get("unresolvedInterestRefs"), max_items=8),
                summary=f"{state_kind} recurrence {recurrence} status {status or 'unknown'}.",
            )
        )
    return out


def signals_from_context_attention(state: dict[str, Any]) -> list[dict[str, Any]]:
    records = collect_dicts_from_object(state.get("latestDecision"), limit=1)
    records.extend(collect_dicts_from_object(state.get("recentDecisions"), limit=40))
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in records:
        decision_id = coerce_text(item.get("decisionId"))
        if not decision_id or decision_id in seen:
            continue
        seen.add(decision_id)
        recurrence = f"context_attention:{stable_hash(as_list(item.get('selectedLanes')), 12)}"
        limitation = coerce_text(item.get("limitationReason"))
        out.append(
            make_signal(
                kind="context_attention",
                recurrence_key=recurrence,
                source_ref=f"context_attention:{decision_id}",
                timestamp=timestamp_from(item.get("createdAt")),
                salience=0.35 + 0.08 * len(as_list(item.get("selectedLanes"))),
                failure_pressure=0.45 if limitation else 0.0,
                outcome=0.0,
                outcome_class="limitation" if limitation else "observed",
                source_refs=[f"context_attention:{decision_id}"] + dedupe_strings(item.get("sourceRefs"), max_items=8),
                summary=limitation or "Context attention decision observed.",
            )
        )
    return out


def signals_from_outcomes(state: dict[str, Any]) -> list[dict[str, Any]]:
    records = collect_dicts_from_object(state.get("latestOutcome"), limit=1)
    records.extend(collect_dicts_from_object(state.get("recentOutcomes"), limit=80))
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in records:
        outcome_id = coerce_text(item.get("outcomeId"))
        if outcome_id and outcome_id in seen:
            continue
        seen.add(outcome_id or stable_hash(item))
        outcome_class = coerce_text(item.get("outcomeClass") or item.get("resultStatus") or "unknown")
        recurrence = f"outcome:{outcome_class or coerce_text(item.get('turnId')) or 'unknown'}"
        out.append(
            make_signal(
                kind="outcome_awareness",
                recurrence_key=recurrence,
                source_ref=signal_ref("outcome_awareness", item, recurrence),
                timestamp=timestamp_from(item.get("createdAt")),
                salience=0.35,
                failure_pressure=failure_pressure_from_text(outcome_class),
                outcome=outcome_score(item),
                outcome_class=outcome_class,
                source_refs=[signal_ref("outcome_awareness", item, recurrence)] + dedupe_strings(item.get("evidenceRefs"), max_items=8),
                summary=coerce_text(item.get("summary")) or f"Outcome awareness recorded {outcome_class}.",
            )
        )
    return out


def signals_from_delivery(state: dict[str, Any]) -> list[dict[str, Any]]:
    ids = dedupe_strings(state.get("lastDeliveredMessageIds"), max_items=8)
    if not ids:
        return []
    timestamp = timestamp_from(state.get("lastUpdatedAt"), state.get("deliveredAt"))
    return [
        make_signal(
            kind="delivery_receipt",
            recurrence_key="delivery:telegram:delivered",
            source_ref=f"delivery_receipt:{ids[0]}",
            timestamp=timestamp,
            salience=0.35,
            failure_pressure=0.0,
            outcome=1.0,
            outcome_class="delivered",
            source_refs=[f"delivery_receipt:{item}" for item in ids],
            summary=f"Telegram delivery ids observed: {', '.join(ids)}.",
        )
    ]


def collect_signals(source_states: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    signals: list[dict[str, Any]] = []
    signals.extend(signals_from_turn_traces(as_dict(source_states.get("turn_trace"))))
    signals.extend(signals_from_outcomes(as_dict(source_states.get("outcome_awareness"))))
    signals.extend(signals_from_future_slots(as_dict(source_states.get("proposal_candidate")), state_kind="proposal_candidate", records_key="candidatesByDedupeKey", id_key="proposalId"))
    signals.extend(signals_from_future_slots(as_dict(source_states.get("evaluation_plan")), state_kind="evaluation_plan", records_key="plansByKey", id_key="evaluationPlanId"))
    signals.extend(signals_from_future_slots(as_dict(source_states.get("commit_decision")), state_kind="commit_decision", records_key="decisionsByKey", id_key="commitDecisionId"))
    signals.extend(signals_from_future_slots(as_dict(source_states.get("operator_evolution_contract")), state_kind="operator_evolution_contract", records_key="contractsByKey", id_key="contractId"))
    signals.extend(signals_from_context_attention(as_dict(source_states.get("context_attention"))))
    signals.extend(signals_from_future_slots(as_dict(source_states.get("imaginarium")), state_kind="imaginarium", records_key="latestProposal", id_key="traceId"))
    signals.extend(signals_from_future_slots(as_dict(source_states.get("workbench_trajectory")), state_kind="workbench_trajectory", records_key="trajectoriesById", id_key="trajectoryId"))
    signals.extend(signals_from_delivery(as_dict(source_states.get("delivery_receipt"))))
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for signal in signals:
        key = f"{signal.get('sourceKind')}:{signal.get('sourceRef')}:{signal.get('recurrenceKey')}"
        if key in seen or not coerce_text(signal.get("recurrenceKey")):
            continue
        seen.add(key)
        out.append(signal)
    return out


def freshness_score(last_seen_at: str, compiled_at: str) -> float:
    age = seconds_between(last_seen_at, compiled_at)
    if age is None:
        return 0.2
    if age <= 3600:
        return 1.0
    if age <= 86400:
        return 0.8
    if age <= 604800:
        return 0.5
    return 0.25


def outcome_trend(scores: list[float]) -> str:
    if not scores:
        return "unknown"
    avg = sum(scores) / len(scores)
    if avg >= 0.45:
        return "positive"
    if avg <= -0.45:
        return "negative"
    if any(score > 0 for score in scores) and any(score < 0 for score in scores):
        return "mixed"
    return "neutral"


def priority_label(failure_pressure: float, salience: float, occurrence_count: int) -> str:
    if failure_pressure >= 0.7 and occurrence_count >= 2:
        return "high"
    if failure_pressure >= 0.4 or salience >= 0.7:
        return "medium"
    if salience >= 0.35 or occurrence_count >= 2:
        return "low"
    return "none"


def attention_bias_label(failure_pressure: float, salience: float, freshness: float, trend: str) -> str:
    if trend == "negative" or failure_pressure >= 0.5:
        return "raise_attention_to_recurring_failure"
    if salience >= 0.7:
        return "keep_high_salience_available"
    if freshness < 0.4 and salience >= 0.35:
        return "refresh_before_claiming_current_truth"
    return "observe_only"


def build_prior(recurrence_key: str, signals: list[dict[str, Any]], existing: dict[str, Any], compiled_at: str) -> dict[str, Any]:
    old_refs = dedupe_strings(existing.get("sourceRefs"), max_items=120)
    new_refs = dedupe_strings(
        [signal.get("sourceRef") for signal in signals]
        + [ref for signal in signals for ref in as_list(signal.get("sourceRefs"))],
        max_items=120,
    )
    source_refs = dedupe_strings(old_refs + new_refs, max_items=120)
    source_kinds = dedupe_strings([signal.get("sourceKind") for signal in signals] + as_list(existing.get("sourceKinds")), max_items=24)
    timestamps = sorted({coerce_text(signal.get("timestamp")) for signal in signals if parse_iso(signal.get("timestamp"))})
    if coerce_text(existing.get("firstSeenAt")):
        timestamps.append(coerce_text(existing.get("firstSeenAt")))
    if coerce_text(existing.get("lastSeenAt")):
        timestamps.append(coerce_text(existing.get("lastSeenAt")))
    timestamps = sorted({item for item in timestamps if parse_iso(item)})
    first_seen = timestamps[0] if timestamps else coerce_text(existing.get("firstSeenAt")) or compiled_at
    last_seen = timestamps[-1] if timestamps else coerce_text(existing.get("lastSeenAt")) or compiled_at
    dt = None
    if len(timestamps) >= 2:
        dt = seconds_between(timestamps[-2], timestamps[-1])
    elif source_refs:
        dt = seconds_between(first_seen, last_seen)
    salience = clamp(max([numeric(existing.get("salience"), 0.0)] + [numeric(signal.get("salience"), 0.0) for signal in signals] + [0.08 * len(source_refs)]))
    failure_pressure = clamp(max([numeric(existing.get("failurePressure"), 0.0)] + [numeric(signal.get("failurePressure"), 0.0) for signal in signals]))
    instability = clamp(max([numeric(existing.get("instability"), 0.0)] + [numeric(signal.get("instability"), 0.0) for signal in signals]))
    confidence_drift = clamp(max([numeric(existing.get("confidenceDrift"), 0.0)] + [numeric(signal.get("confidenceDrift"), 0.0) for signal in signals]))
    outcomes = [numeric(signal.get("outcomeScore"), 0.0) for signal in signals]
    trend = outcome_trend(outcomes or [numeric(existing.get("outcomeScore"), 0.0)])
    freshness = freshness_score(last_seen, compiled_at)
    occurrence_count = max(len(source_refs), int(numeric(existing.get("occurrenceCount"), 0.0)))
    prior_id = coerce_text(existing.get("priorId")) or f"temporal-prior-{stable_hash(recurrence_key, 16)}"
    return {
        "kind": "TemporalPrior",
        "schemaVersion": TEMPORAL_PRIOR_SCHEMA_VERSION,
        "priorId": prior_id,
        "recurrenceKey": recurrence_key,
        "sourceRefs": source_refs,
        "sourceKinds": source_kinds,
        "firstSeenAt": first_seen,
        "lastSeenAt": last_seen,
        "dtSeconds": dt,
        "occurrenceCount": occurrence_count,
        "salience": round(salience, 3),
        "freshness": round(freshness, 3),
        "failurePressure": round(failure_pressure, 3),
        "instability": round(instability, 3),
        "confidenceDrift": round(confidence_drift, 3),
        "outcomeTrend": trend,
        "suggestedAttentionBias": attention_bias_label(failure_pressure, salience, freshness, trend),
        "suggestedProposalPriority": priority_label(failure_pressure, salience, occurrence_count),
        "latestSignalSummaries": [compact_text(signal.get("summary"), 220) for signal in signals[:8] if coerce_text(signal.get("summary"))],
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "authority": {
            "role": "temporal_prior_evidence_only",
            "semanticOwner": False,
            "maySpeak": False,
            "mayCommit": False,
            "mayMutate": False,
            "maySchedule": False,
            "mayExecuteAction": False,
        },
        "activatesCfc": False,
        "activatesNeuralCfC": False,
        "activatesLearnedWorldModel": False,
        "lastUpdatedAt": compiled_at,
    }


def compile_temporal_priors(
    workspace: Path | str | None = None,
    *,
    source_states: dict[str, dict[str, Any]] | None = None,
    compiled_at: str | None = None,
) -> dict[str, Any]:
    root = resolve_workspace(workspace)
    compiled = compiled_at or now_iso()
    current = load_state(root)
    existing_by_key = as_dict(current.get("priorsByKey"))
    states = source_states if isinstance(source_states, dict) else load_source_states(root)
    signals = collect_signals(states)
    grouped: dict[str, list[dict[str, Any]]] = {}
    for signal in signals:
        grouped.setdefault(coerce_text(signal.get("recurrenceKey")), []).append(signal)
    priors_by_key = dict(existing_by_key)
    updated: list[dict[str, Any]] = []
    for recurrence_key, items in sorted(grouped.items()):
        key = stable_hash(recurrence_key, 32)
        prior = build_prior(recurrence_key, items, as_dict(existing_by_key.get(key)), compiled)
        priors_by_key[key] = prior
        updated.append(prior)
    recent = sorted(priors_by_key.values(), key=lambda item: coerce_text(as_dict(item).get("lastSeenAt")), reverse=True)[:40]
    latest_ids = [coerce_text(as_dict(item).get("priorId")) for item in recent[:12] if coerce_text(as_dict(item).get("priorId"))]
    state = {
        "kind": "TemporalPriorCompilerState",
        "schemaVersion": TEMPORAL_PRIOR_SCHEMA_VERSION,
        "available": bool(priors_by_key),
        "lastUpdatedAt": compiled,
        "statePath": str(TEMPORAL_PRIOR_STATE_REL),
        "eventsPath": str(TEMPORAL_PRIOR_EVENTS_REL),
        "legacyStatePath": str(LEGACY_CFC_STATE_REL),
        "legacyEventsPath": str(LEGACY_CFC_EVENTS_REL),
        "latestPriorIds": latest_ids,
        "priorsByKey": priors_by_key,
        "recentPriors": [
            {
                "priorId": item.get("priorId"),
                "recurrenceKey": item.get("recurrenceKey"),
                "lastSeenAt": item.get("lastSeenAt"),
                "occurrenceCount": item.get("occurrenceCount"),
                "salience": item.get("salience"),
                "freshness": item.get("freshness"),
                "failurePressure": item.get("failurePressure"),
                "outcomeTrend": item.get("outcomeTrend"),
                "suggestedAttentionBias": item.get("suggestedAttentionBias"),
                "suggestedProposalPriority": item.get("suggestedProposalPriority"),
            }
            for item in recent
        ],
        "summary": f"Temporal priors available: {len(priors_by_key)}; updated this pass: {len(updated)}.",
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "activatesCfc": False,
        "activatesNeuralCfC": False,
    }
    write_json(root / TEMPORAL_PRIOR_STATE_REL, state)
    event = {
        "kind": "TemporalPriorCompileEvent",
        "schemaVersion": TEMPORAL_PRIOR_SCHEMA_VERSION,
        "compiledAt": compiled,
        "status": "PASS",
        "signalCount": len(signals),
        "updatedPriorIds": [item.get("priorId") for item in updated],
        "priorCount": len(priors_by_key),
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "activatesCfc": False,
        "activatesNeuralCfC": False,
    }
    append_jsonl(root / TEMPORAL_PRIOR_EVENTS_REL, event)
    return {
        "status": "PASS",
        "schemaVersion": TEMPORAL_PRIOR_SCHEMA_VERSION,
        "compiledAt": compiled,
        "signalCount": len(signals),
        "priorCount": len(priors_by_key),
        "updatedPriorCount": len(updated),
        "updatedPriors": updated,
        "state": state,
        "statePath": str(TEMPORAL_PRIOR_STATE_REL),
        "eventsPath": str(TEMPORAL_PRIOR_EVENTS_REL),
        "authority": "evidence_only",
        "activatesCfc": False,
        "activatesNeuralCfC": False,
    }


def compile_cfc_temporal_priors(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """Compatibility wrapper for pre-rename callers."""
    return compile_temporal_priors(*args, **kwargs)


def surface_fact(fact_id: str, summary: str, source: dict[str, Any] | None = None, confidence: float = 0.84) -> dict[str, Any]:
    item = as_dict(source)
    return {
        "factId": fact_id,
        "kind": "temporal_prior_fact",
        "summary": compact_text(summary, 520),
        "sourceRef": item.get("priorId") or str(TEMPORAL_PRIOR_STATE_REL),
        "confidence": confidence,
        "authority": "evidence_only",
        "evidenceRefs": dedupe_strings(item.get("sourceRefs"), max_items=12),
    }


def surface_payload(base_deck: dict[str, Any] | None = None, request: dict[str, Any] | None = None) -> dict[str, Any]:
    workspace = WORKSPACE_ROOT
    if isinstance(base_deck, dict):
        source_catalog = as_dict(base_deck.get("sourceCatalog"))
        if coerce_text(source_catalog.get("workspace")):
            workspace = Path(coerce_text(source_catalog.get("workspace")))
        elif coerce_text(base_deck.get("workspace")):
            workspace = Path(coerce_text(base_deck.get("workspace")))
        elif coerce_text(base_deck.get("workspaceRoot")):
            workspace = Path(coerce_text(base_deck.get("workspaceRoot")))
    state = load_state(workspace)
    recent = [as_dict(item) for item in as_list(state.get("recentPriors")) if isinstance(item, dict)]
    by_key = as_dict(state.get("priorsByKey"))
    latest = {}
    if recent:
        prior_id = coerce_text(recent[0].get("priorId"))
        latest = next((as_dict(item) for item in by_key.values() if coerce_text(as_dict(item).get("priorId")) == prior_id), recent[0])
    facts: list[dict[str, Any]]
    if latest:
        facts = [
            surface_fact("temporal_prior:latest", f"Latest temporal prior {latest.get('priorId')} tracks recurrence {latest.get('recurrenceKey')}.", latest),
            surface_fact("temporal_prior:recurrence", f"Occurrence count is {latest.get('occurrenceCount')} for recurrence {latest.get('recurrenceKey')}.", latest),
            surface_fact("temporal_prior:salience", f"Salience={latest.get('salience')} and suggested attention bias={latest.get('suggestedAttentionBias')}.", latest),
            surface_fact("temporal_prior:freshness", f"Freshness={latest.get('freshness')} with latest evidence at {latest.get('lastSeenAt')}.", latest),
            surface_fact("temporal_prior:failure_pressure", f"Failure pressure={latest.get('failurePressure')} and proposal priority={latest.get('suggestedProposalPriority')}.", latest),
            surface_fact("temporal_prior:outcome_trend", f"Outcome trend is {latest.get('outcomeTrend')}.", latest),
            surface_fact("temporal_prior:authority_boundary", AUTHORITY_BOUNDARY, latest, confidence=0.95),
        ]
    else:
        facts = [
            {
                "factId": "temporal_prior:latest",
                "kind": "limitation",
                "summary": "No temporal priors are available yet.",
                "sourceRef": str(TEMPORAL_PRIOR_STATE_REL),
                "confidence": 0.4,
                "authority": "evidence_only",
            },
            {
                "factId": "temporal_prior:authority_boundary",
                "kind": "temporal_prior_fact",
                "summary": AUTHORITY_BOUNDARY,
                "sourceRef": str(TEMPORAL_PRIOR_STATE_REL),
                "confidence": 0.95,
                "authority": "evidence_only",
            },
        ]
    return {
        "surfaceId": "temporal_prior_surface",
        "available": bool(latest),
        "freshnessClass": "latest_state" if latest else "missing_state",
        "summary": "Compact temporal-prior evidence. This is not a neural CfC model.",
        "facts": facts,
        "latestPrior": latest,
        "recentPriors": recent[:8],
        "omittedRefs": ["raw_traces", "raw_prompts", "full_logs", "full_lifecycle_state"],
        "payloadSize": {"jsonChars": len(canonical_json(state))},
        "claimBoundary": AUTHORITY_BOUNDARY,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ME-ANNA P21 Temporal Prior Compiler helper")
    sub = parser.add_subparsers(dest="command", required=True)
    compile_cmd = sub.add_parser("compile")
    compile_cmd.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    surface_cmd = sub.add_parser("surface")
    surface_cmd.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    args = parser.parse_args(argv)
    if args.command == "compile":
        result = compile_temporal_priors(args.workspace)
    elif args.command == "surface":
        result = surface_payload({"workspace": args.workspace})
    else:
        result = {"status": "FAIL", "reason": "unknown_command"}
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if result.get("status", "PASS") != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
