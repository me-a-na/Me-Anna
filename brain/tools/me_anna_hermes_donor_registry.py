#!/usr/bin/env python3
"""P22 controller-owned Hermes donor registry evidence.

This module records donor mechanism, skill-pattern, trajectory, and RL/outcome
signals as compact evidence. It cannot execute donor skills, mutate state,
route semantic meaning, schedule actions, train RL, or speak for ME-ANNA.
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

HERMES_DONOR_SCHEMA_VERSION = "p22.hermes_donor_registry.v1"
HERMES_DONOR_STATE_REL = Path("brain") / "_state" / "lifecycle" / "hermes-donor-registry-state.json"
HERMES_DONOR_EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "hermes-donor-registry-events.jsonl"

OPENABLE_SURFACES = {"hermes_donor_surface"}

RECORD_KINDS = {
    "donor_mechanism_candidate",
    "donor_skill_candidate",
    "trajectory_import_record",
    "rl_evidence_signal",
}

STRUCTURED_FAMILIES = {
    "hermes_donor_candidate",
    "hermes_skill_candidate",
    "donor_mechanism_review",
    "trajectory_import_review",
    "rl_signal_review",
}

ACTION_CLASSES = {
    "hermes_donor_candidate",
    "hermes_skill_candidate",
    "trajectory_import_record",
    "rl_evidence_signal",
}

EXECUTOR_KEYS = {
    "hermes_donor_registry",
    "donor_registry",
    "main_ctl_hermes_donor_registry",
}

STATUS_CANDIDATE_ONLY = "candidate_only"
STATUS_NEEDS_EVALUATION = "needs_evaluation"
STATUS_BLOCKED_SCOPE_FORBIDDEN = "blocked_scope_forbidden"
STATUS_BLOCKED_INSUFFICIENT_EVIDENCE = "blocked_insufficient_evidence"

AUTHORITY_BOUNDARY = (
    "HermesDonorRegistry records donor mechanisms, skill candidates, "
    "trajectory examples, and RL/outcome signals as evidence only; P22 cannot "
    "execute skills, mutate code/memory/doctrine, schedule, speak, train RL, "
    "route semantic meaning, or widen authority."
)

FORBIDDEN_ACTION_TOKENS = {
    "execute",
    "run",
    "mutate",
    "patch",
    "commit",
    "write_memory",
    "write_doctrine",
    "schedule",
    "browser_submit",
    "external_action",
    "train",
    "merge",
    "delete",
    "force_push",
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
    if limit <= 0 or len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip() + "..."


def dedupe_strings(values: Any, max_items: int = 24) -> list[str]:
    out: list[str] = []
    for raw in as_list(values):
        text = compact_text(raw, 420)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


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
    return Path(text) if text else WORKSPACE_ROOT


def load_state(workspace: Path | str | None = None) -> dict[str, Any]:
    root = resolve_workspace(workspace)
    state = read_json(root / HERMES_DONOR_STATE_REL)
    if state:
        return state
    return {
        "kind": "HermesDonorRegistryState",
        "schemaVersion": HERMES_DONOR_SCHEMA_VERSION,
        "available": False,
        "lastUpdatedAt": "",
        "statePath": str(HERMES_DONOR_STATE_REL),
        "eventsPath": str(HERMES_DONOR_EVENTS_REL),
        "latestRecordIds": [],
        "recordsByDedupeKey": {},
        "recentRecords": [],
        "summary": "No Hermes donor candidates have been recorded yet.",
        "authorityBoundary": AUTHORITY_BOUNDARY,
    }


def normalize_record_kind(raw: Any) -> str:
    text = coerce_text(raw).lower()
    if text in RECORD_KINDS:
        return text
    if "trajectory" in text:
        return "trajectory_import_record"
    if text in {"rl", "reward", "rl_signal"} or "reward" in text:
        return "rl_evidence_signal"
    if "skill" in text:
        return "donor_skill_candidate"
    return "donor_mechanism_candidate"


def risk_tier(raw: Any, *, forbidden: bool = False) -> str:
    text = coerce_text(raw).lower()
    if forbidden:
        return "high"
    if text in {"low", "medium", "high"}:
        return text
    return "medium"


def forbidden_scope_reason(payload: dict[str, Any]) -> str:
    tokens: list[str] = []
    for key in ("allowedActions", "requestedActions", "actionKinds"):
        tokens.extend(dedupe_strings(payload.get(key), max_items=32))
    target_refs = as_dict(payload.get("targetRefs"))
    tokens.extend(dedupe_strings(target_refs.get("actions"), max_items=16))
    for token in tokens:
        normalized = token.lower().replace("-", "_").replace(" ", "_")
        if any(marker in normalized for marker in FORBIDDEN_ACTION_TOKENS):
            return f"donor action token {token} is outside P22 evidence-only scope"
    if bool(payload.get("executeNow")) or bool(payload.get("mutateNow")) or bool(payload.get("trainNow")):
        return "P22 payload requested execution/mutation/training"
    return ""


def downstream_hooks(record: dict[str, Any]) -> dict[str, Any]:
    record_id = coerce_text(record.get("recordId"))
    kind = coerce_text(record.get("recordKind"))
    risk = coerce_text(record.get("riskTier"))
    proof_hints = dedupe_strings(record.get("proofHints"), max_items=10)
    rollback_hints = dedupe_strings(record.get("rollbackHints"), max_items=10)
    return {
        "proposalCompiler": {
            "candidateTarget": "hermes_donor_registry",
            "candidateUpdateKind": "donor_mechanism_or_skill_evaluation",
            "sourceRef": f"hermes_donor:{record_id}",
            "recordKind": kind,
            "activatesMutation": False,
        },
        "evaluationPlan": {
            "requiredProofHints": proof_hints or ["donor_candidate_evidence_fixture"],
            "forbiddenRegressionHints": [
                "no_prompt_word_semantic_ownership",
                "no_donor_skill_execution",
                "no_authority_widening",
            ],
        },
        "commitDecision": {
            "riskTier": risk,
            "mutationBoundary": "none_p22_evidence_only",
            "approvalRequired": False,
            "rollbackRequired": False,
        },
        "operatorEvolutionContract": {
            "operatorRequestRefs": dedupe_strings(record.get("operatorRequestRefs"), max_items=8),
            "experimentHypothesis": compact_text(record.get("expectedBenefit") or "Evaluate whether this donor pattern is useful without executing it.", 260),
        },
        "imaginarium": {
            "ideaSourceRefs": [f"hermes_donor:{record_id}"],
            "disposition": "evaluate",
        },
        "temporalPrior": {
            "recurrenceKey": coerce_text(record.get("recurrenceKey")),
            "salience": 0.42 if kind in {"donor_mechanism_candidate", "donor_skill_candidate"} else 0.35,
        },
        "dreamerLite": {
            "candidateAction": {
                "action": "evaluate_donor_candidate",
                "recordKind": kind,
                "sourceRef": f"hermes_donor:{record_id}",
            },
            "activatesWorldModel": False,
        },
        "dreamerV3": {
            "experienceTupleReady": False,
            "activatesLearnedWorldModel": False,
        },
    }


def build_record(payload: dict[str, Any], *, existing: dict[str, Any] | None = None, recorded_at: str | None = None) -> dict[str, Any]:
    item = as_dict(payload)
    timestamp = recorded_at or now_iso()
    record_kind = normalize_record_kind(item.get("recordKind") or item.get("kind") or item.get("actionClass"))
    forbidden_reason = forbidden_scope_reason(item)
    source_refs = dedupe_strings(item.get("sourceRefs") or as_dict(item.get("targetRefs")).get("sourceRefs"), max_items=24)
    target_refs = as_dict(item.get("targetRefs"))
    summary = compact_text(item.get("summary") or item.get("operatorSummary") or item.get("hypothesis") or item.get("expectedBenefit"), 520)
    if not summary:
        summary = "Hermes donor candidate recorded as bounded evidence."
    dedupe_key = stable_hash(
        {
            "recordKind": record_kind,
            "source": compact_text(item.get("source") or item.get("donorSource"), 120),
            "mechanismType": compact_text(item.get("mechanismType") or item.get("skillName") or item.get("actionClass"), 160),
            "summary": summary,
            "sourceRefs": source_refs,
            "targetRefs": target_refs,
        },
        32,
    )
    prior = as_dict(existing)
    occurrence_count = int(prior.get("occurrenceCount") or 0) + 1
    status = STATUS_BLOCKED_SCOPE_FORBIDDEN if forbidden_reason else STATUS_CANDIDATE_ONLY
    if not forbidden_reason and occurrence_count >= 2:
        status = STATUS_NEEDS_EVALUATION
    record = {
        "recordId": coerce_text(prior.get("recordId")) or f"hermes-{dedupe_key[:16]}",
        "dedupeKey": dedupe_key,
        "schemaVersion": HERMES_DONOR_SCHEMA_VERSION,
        "recordKind": record_kind,
        "source": compact_text(item.get("source") or item.get("donorSource") or "operator_or_controller_structured_input", 180),
        "mechanismType": compact_text(item.get("mechanismType") or item.get("skillName") or item.get("actionClass") or record_kind, 180),
        "summary": summary,
        "expectedBenefit": compact_text(item.get("expectedBenefit") or item.get("hypothesis") or summary, 520),
        "riskTier": risk_tier(item.get("riskTier"), forbidden=bool(forbidden_reason)),
        "status": status,
        "statusReason": forbidden_reason or "recorded_as_evidence_only",
        "sourceRefs": source_refs,
        "operatorRequestRefs": dedupe_strings(item.get("operatorRequestRefs"), max_items=12),
        "targetRefs": target_refs,
        "allowedScope": dedupe_strings(item.get("allowedScope") or item.get("allowedActions"), max_items=16),
        "forbiddenScope": dedupe_strings(
            item.get("forbiddenScope")
            or [
                "execute_donor_skill",
                "mutate_code",
                "write_memory_or_doctrine",
                "schedule_or_external_action",
                "train_rl",
                "semantic_routing",
            ],
            max_items=16,
        ),
        "proofHints": dedupe_strings(item.get("proofHints") or ["donor_registry_compact_surface_fixture"], max_items=12),
        "rollbackHints": dedupe_strings(item.get("rollbackHints") or ["no_mutation_in_p22"], max_items=12),
        "recurrenceKey": compact_text(item.get("recurrenceKey") or f"hermes_donor:{record_kind}:{dedupe_key[:12]}", 180),
        "createdAt": coerce_text(prior.get("createdAt")) or timestamp,
        "lastObservedAt": timestamp,
        "occurrenceCount": occurrence_count,
        "authorityBoundary": AUTHORITY_BOUNDARY,
        "activatesDonorSkill": False,
        "executesMutation": False,
        "activatesRlTraining": False,
        "activatesDynamicDomainExpansion": False,
    }
    record["downstreamHooks"] = downstream_hooks(record)
    record["recordHash"] = stable_hash({k: v for k, v in record.items() if k != "recordHash"}, 32)
    return record


def record_summary(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "recordId": coerce_text(record.get("recordId")),
        "dedupeKey": coerce_text(record.get("dedupeKey")),
        "recordKind": coerce_text(record.get("recordKind")),
        "status": coerce_text(record.get("status")),
        "mechanismType": coerce_text(record.get("mechanismType")),
        "riskTier": coerce_text(record.get("riskTier")),
        "occurrenceCount": record.get("occurrenceCount"),
        "lastObservedAt": coerce_text(record.get("lastObservedAt")),
    }


def summarize_records(records: list[dict[str, Any]]) -> str:
    if not records:
        return "No Hermes donor candidates have been recorded yet."
    return compact_text(
        "; ".join(f"{item.get('recordId')} {item.get('status')} {item.get('recordKind')}:{item.get('mechanismType')}" for item in records[:5]),
        520,
    )


def persist_records(workspace: Path | str | None, payloads: list[dict[str, Any]], *, recorded_at: str | None = None) -> dict[str, Any]:
    root = resolve_workspace(workspace)
    if not payloads:
        return {
            "status": "SKIP",
            "reason": "no_hermes_donor_payloads",
            "authority": "evidence_only",
            "statePath": str(HERMES_DONOR_STATE_REL),
            "eventsPath": str(HERMES_DONOR_EVENTS_REL),
            "records": [],
        }
    timestamp = recorded_at or now_iso()
    state = load_state(root)
    by_key = as_dict(state.get("recordsByDedupeKey"))
    records: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    for payload in payloads:
        record = build_record(as_dict(payload), existing=as_dict(by_key.get(coerce_text(payload.get("dedupeKey")))), recorded_at=timestamp)
        # Re-read existing by computed key for first-time payloads.
        record = build_record(as_dict(payload), existing=as_dict(by_key.get(coerce_text(record.get("dedupeKey")))), recorded_at=timestamp)
        previous_hash = coerce_text(as_dict(by_key.get(coerce_text(record.get("dedupeKey")))).get("recordHash"))
        by_key[coerce_text(record.get("dedupeKey"))] = record
        records.append(record)
        if previous_hash != coerce_text(record.get("recordHash")):
            events.append(
                {
                    "eventType": "hermes_donor_recorded",
                    "schemaVersion": HERMES_DONOR_SCHEMA_VERSION,
                    "recordedAt": timestamp,
                    "record": record,
                }
            )
    recent = [
        item
        for item in as_list(state.get("recentRecords"))
        if isinstance(item, dict)
        and coerce_text(item.get("dedupeKey")) not in {coerce_text(record.get("dedupeKey")) for record in records}
    ]
    recent = [record_summary(record) for record in records] + recent
    new_state = {
        "kind": "HermesDonorRegistryState",
        "schemaVersion": HERMES_DONOR_SCHEMA_VERSION,
        "available": True,
        "lastUpdatedAt": timestamp,
        "statePath": str(HERMES_DONOR_STATE_REL),
        "eventsPath": str(HERMES_DONOR_EVENTS_REL),
        "latestRecordIds": [coerce_text(record.get("recordId")) for record in records],
        "recordsByDedupeKey": by_key,
        "recentRecords": recent[:40],
        "summary": summarize_records(records),
        "authorityBoundary": AUTHORITY_BOUNDARY,
    }
    write_json(root / HERMES_DONOR_STATE_REL, new_state)
    for event in events:
        append_jsonl(root / HERMES_DONOR_EVENTS_REL, event)
    return {
        "status": "PASS",
        "reason": "hermes_donor_records_persisted",
        "recordedAt": timestamp,
        "recordCount": len(records),
        "eventCount": len(events),
        "records": records,
        "state": new_state,
        "statePath": str(HERMES_DONOR_STATE_REL),
        "eventsPath": str(HERMES_DONOR_EVENTS_REL),
        "authority": "evidence_only",
    }


def action_request_payloads(turn_contract: dict[str, Any], *, turn_id: str = "", source_ref: str = "") -> list[dict[str, Any]]:
    item = as_dict(turn_contract)
    semantic_family = coerce_text(item.get("semanticFamily"))
    requests = [request for request in as_list(item.get("controllerActionRequests")) if isinstance(request, dict)]
    selected: list[dict[str, Any]] = []
    for request in requests:
        action_class = coerce_text(request.get("actionClass"))
        executor_key = coerce_text(request.get("executorKey"))
        if action_class in ACTION_CLASSES or executor_key in EXECUTOR_KEYS:
            selected.append(request)
    write_intents = [intent for intent in as_list(item.get("writerIntents")) if isinstance(intent, dict)]
    record_write_intents = [intent for intent in write_intents if bool(intent.get("writeRequested"))]
    if not selected and semantic_family in STRUCTURED_FAMILIES and record_write_intents:
        primary_intent = record_write_intents[0]
        selected.append(
            {
                "actionClass": semantic_family,
                "executorKey": "hermes_donor_registry",
                "operatorSummary": primary_intent.get("normalizedPayloadSummary") or item.get("answerScope") or item.get("primaryQuestion") or item.get("summary") or semantic_family,
                "targetRefs": {},
            }
        )
    payloads: list[dict[str, Any]] = []
    for request in selected[:4]:
        action_class = coerce_text(request.get("actionClass"))
        record_kind = normalize_record_kind(action_class)
        payloads.append(
            {
                "recordKind": record_kind,
                "source": "turn_understanding_contract",
                "mechanismType": coerce_text(request.get("mechanismType") or request.get("proposalAction") or action_class or record_kind),
                "summary": request.get("operatorSummary") or item.get("answerScope") or item.get("candidateVisibleAnswer") or action_class,
                "expectedBenefit": request.get("expectedBenefit") or request.get("operatorSummary") or "Evaluate this donor pattern without executing it.",
                "targetRefs": as_dict(request.get("targetRefs")),
                "sourceRefs": dedupe_strings([source_ref or "turnUnderstandingContract", turn_id], max_items=6),
                "operatorRequestRefs": dedupe_strings([turn_id], max_items=4),
                "allowedScope": ["record_evidence", "propose_evaluation"],
                "forbiddenScope": ["execute_donor_skill", "mutate_code", "write_memory_or_doctrine", "schedule_or_external_action", "train_rl"],
                "proofHints": ["hermes_donor_registry_turn_contract_fixture"],
                "rollbackHints": ["no_mutation_in_p22"],
            }
        )
    return payloads


def has_structured_record_request(turn_contract: dict[str, Any] | None) -> bool:
    item = as_dict(turn_contract)
    if not item:
        return False
    return bool(action_request_payloads(item, turn_id=coerce_text(item.get("turnId")), source_ref="record_request_check"))


def create_records_from_turn_understanding(
    workspace: Path | str | None,
    turn_contract: dict[str, Any],
    *,
    turn_id: str = "",
    source_ref: str = "",
    recorded_at: str | None = None,
) -> dict[str, Any]:
    payloads = action_request_payloads(turn_contract, turn_id=turn_id, source_ref=source_ref)
    if not payloads:
        return {
            "status": "SKIP",
            "reason": "not_hermes_donor_structured_intent",
            "authority": "evidence_only",
            "records": [],
        }
    return persist_records(workspace, payloads, recorded_at=recorded_at)


def compile_registry_from_evidence(
    workspace: Path | str | None = None,
    *,
    source_states: dict[str, dict[str, Any]] | None = None,
    compiled_at: str | None = None,
) -> dict[str, Any]:
    """Compile any already-structured donor evidence.

    P22 intentionally does not mine arbitrary text. Callers may pass typed
    source_states with `hermesDonorPayloads`; otherwise this is a no-op that
    returns the current registry state.
    """

    payloads: list[dict[str, Any]] = []
    for state in (source_states or {}).values():
        for payload in as_list(as_dict(state).get("hermesDonorPayloads")):
            if isinstance(payload, dict):
                payloads.append(payload)
    if payloads:
        return persist_records(workspace, payloads, recorded_at=compiled_at)
    return {
        "status": "SKIP",
        "reason": "no_structured_hermes_donor_evidence",
        "compiledAt": compiled_at or now_iso(),
        "state": load_state(workspace),
        "records": [],
        "authority": "evidence_only",
    }


def fact(fact_id: str, text: str, record: dict[str, Any] | None = None) -> dict[str, Any]:
    item = as_dict(record)
    return {
        "factId": fact_id,
        "factKind": "hermes_donor_evidence",
        "sourceRole": "controller",
        "sourceSurface": "hermes_donor_surface",
        "sourceRef": f"hermes_donor:{coerce_text(item.get('recordId'))}" if item else str(HERMES_DONOR_STATE_REL),
        "text": compact_text(text, 520),
        "freshnessClass": "latest_registry_state",
        "confidence": 0.86,
        "answerAllowed": True,
    }


def limitation_payload(reason: str) -> dict[str, Any]:
    payload = {
        "surfaceId": "hermes_donor_surface",
        "available": False,
        "freshnessClass": "missing",
        "sourceStateRefs": [str(HERMES_DONOR_STATE_REL), str(HERMES_DONOR_EVENTS_REL)],
        "summary": f"No compact Hermes donor evidence is available: {reason}",
        "facts": [
            {
                "factId": "hermes_donor:limitation",
                "factKind": "surface_limitation",
                "sourceRole": "controller",
                "sourceSurface": "hermes_donor_surface",
                "sourceRef": str(HERMES_DONOR_STATE_REL),
                "text": f"No compact Hermes donor evidence is available: {reason}",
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
    by_key = as_dict(state.get("recordsByDedupeKey"))
    records: list[dict[str, Any]] = []
    for summary in as_list(state.get("recentRecords"))[:8]:
        if not isinstance(summary, dict):
            continue
        record = as_dict(by_key.get(coerce_text(summary.get("dedupeKey"))))
        if record:
            records.append(record)
    if not records and by_key:
        records = [as_dict(item) for item in list(by_key.values())[-8:] if isinstance(item, dict)]
    if not records:
        return limitation_payload("registry state has no donor records")
    valid_records = [record for record in records if coerce_text(record.get("status")) not in {STATUS_BLOCKED_SCOPE_FORBIDDEN, STATUS_BLOCKED_INSUFFICIENT_EVIDENCE}]
    latest = valid_records[0] if valid_records else records[0]
    facts = [
        fact(
            "hermes_donor:latest",
            f"Latest Hermes donor record {latest.get('recordId')} is {latest.get('status')} for {latest.get('recordKind')} / {latest.get('mechanismType')}.",
            latest,
        ),
        fact("hermes_donor:authority_boundary", AUTHORITY_BOUNDARY, latest),
        fact(
            "hermes_donor:downstream_hooks",
            "P22 exposes hooks for P16/P17/P18/P19/P20/P21/P23/P24 as evidence only; no donor skill is executed.",
            latest,
        ),
    ]
    trajectory_or_rl = [record for record in records if record.get("recordKind") in {"trajectory_import_record", "rl_evidence_signal"}]
    if trajectory_or_rl:
        facts.append(
            fact(
                "hermes_donor:trajectory_rl_summary",
                "Trajectory/RL evidence records: "
                + "; ".join(f"{item.get('recordId')}:{item.get('recordKind')}:{item.get('status')}" for item in trajectory_or_rl[:4]),
                latest,
            )
        )
    payload = {
        "surfaceId": "hermes_donor_surface",
        "available": True,
        "freshnessClass": "latest_registry_state",
        "sourceStateRefs": [str(HERMES_DONOR_STATE_REL), str(HERMES_DONOR_EVENTS_REL)],
        "summary": compact_text(state.get("summary") or facts[0].get("text"), 520),
        "facts": facts,
        "recordSummaries": [record_summary(record) for record in [*valid_records, *[record for record in records if record not in valid_records]][:8]],
        "omittedRefs": [
            "hermes_donor:raw_donor_docs",
            "hermes_donor:full_trajectories",
            "hermes_donor:full_prompts",
            "hermes_donor:raw_logs",
            "hermes_donor:patches_or_code",
        ],
        "claimBoundary": AUTHORITY_BOUNDARY,
        "payloadSize": {},
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ME-ANNA P22 Hermes donor registry helper")
    sub = parser.add_subparsers(dest="command", required=True)
    create_cmd = sub.add_parser("create")
    create_cmd.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    create_cmd.add_argument("--record-kind", default="donor_mechanism_candidate", choices=sorted(RECORD_KINDS))
    create_cmd.add_argument("--source", default="manual_controller_input")
    create_cmd.add_argument("--mechanism-type", default="")
    create_cmd.add_argument("--summary", required=True)
    create_cmd.add_argument("--expected-benefit", default="")
    create_cmd.add_argument("--source-ref", action="append", default=[])
    create_cmd.add_argument("--allowed-action", action="append", default=[])
    create_cmd.add_argument("--risk-tier", default="medium")
    compile_cmd = sub.add_parser("compile")
    compile_cmd.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    surface_cmd = sub.add_parser("surface")
    surface_cmd.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    args = parser.parse_args(argv)
    if args.command == "create":
        result = persist_records(
            args.workspace,
            [
                {
                    "recordKind": args.record_kind,
                    "source": args.source,
                    "mechanismType": args.mechanism_type,
                    "summary": args.summary,
                    "expectedBenefit": args.expected_benefit,
                    "sourceRefs": args.source_ref,
                    "allowedActions": args.allowed_action,
                    "riskTier": args.risk_tier,
                }
            ],
        )
    elif args.command == "compile":
        result = compile_registry_from_evidence(args.workspace)
    else:
        result = surface_payload({"workspace": args.workspace})
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
