#!/usr/bin/env python3
"""Controller-owned 11D learning engine v2."""

from __future__ import annotations

import json
import pathlib
import shutil
import uuid
from datetime import datetime, timezone
from typing import Any

from router_policy import RouteFrame


LEGACY_LEARNING_ROOT_REL = pathlib.Path("brain") / "_state" / "learning"
LEARNING_OPPORTUNITIES_REL = LEGACY_LEARNING_ROOT_REL / "opportunities.jsonl"
LEARNING_OPPORTUNITY_STATE_REL = LEGACY_LEARNING_ROOT_REL / "opportunity-state.json"
LEARNING_RECONCILE_STATE_REL = LEGACY_LEARNING_ROOT_REL / "reconcile-state.json"
LEARNING_REGISTRY_REL = LEGACY_LEARNING_ROOT_REL / "registry.json"
LEARNING_CANARY_STATE_REL = LEGACY_LEARNING_ROOT_REL / "canary-state.json"
LEARNING_SAME_SESSION_RETRY_STATE_REL = LEGACY_LEARNING_ROOT_REL / "same-session-retry-state.json"
LEARNING_ACTIVE_OVERLAYS_REL = LEGACY_LEARNING_ROOT_REL / "active-overlays.json"
PROMOTION_REVIEW_QUEUE_REL = LEGACY_LEARNING_ROOT_REL / "promotion-review-queue.json"
PROMOTION_DECISIONS_REL = LEGACY_LEARNING_ROOT_REL / "promotion-decisions.jsonl"
EXPERIMENT_QUEUE_REL = LEGACY_LEARNING_ROOT_REL / "experiment-queue.json"
REPLAY_SLICES_REL = LEGACY_LEARNING_ROOT_REL / "replay-slices.json"
LEARNING_LEDGER_CENSUS_STATE_REL = LEGACY_LEARNING_ROOT_REL / "ledger-census-state.json"
LEARNING_LEDGER_CENSUS_EVENTS_REL = LEGACY_LEARNING_ROOT_REL / "ledger-census-events.jsonl"

LEARNING_V2_ROOT_REL = pathlib.Path("brain") / "_state" / "learning_v2"
LEARNING_V2_TRACES_REL = LEARNING_V2_ROOT_REL / "traces"
LEARNING_V2_FINDINGS_REL = LEARNING_V2_ROOT_REL / "findings.jsonl"
LEARNING_V2_PROPOSALS_REL = LEARNING_V2_ROOT_REL / "proposals"
LEARNING_V2_EVALS_REL = LEARNING_V2_ROOT_REL / "evals"
LEARNING_V2_DECISION_LEDGER_REL = LEARNING_V2_ROOT_REL / "decision-ledger.jsonl"
LEARNING_V2_REPLAY_CORPUS_REL = LEARNING_V2_ROOT_REL / "replay-corpus"
LEARNING_V2_REPLAY_INDEX_REL = LEARNING_V2_REPLAY_CORPUS_REL / "index.json"
LEARNING_V2_REPLAY_CASES_REL = LEARNING_V2_REPLAY_CORPUS_REL / "cases"
LEARNING_V2_REVIEW_QUEUE_REL = LEARNING_V2_ROOT_REL / "review-queue.json"
LEARNING_V2_PROCEDURAL_ROUTINES_REL = LEARNING_V2_ROOT_REL / "procedural-routines.json"
LEARNING_V2_STATE_REL = LEARNING_V2_ROOT_REL / "state.json"
LEARNING_V2_RUNTIME_STATE_REL = LEARNING_V2_ROOT_REL / "runtime-state.json"
LEARNING_V2_BLOCKED_TRACES_REL = LEARNING_V2_ROOT_REL / "blocked" / "traces"
LEARNING_V2_PRODUCER_HEALTH_STATE_REL = LEARNING_V2_ROOT_REL / "producer-health-state.json"
LEARNING_V2_PRODUCER_HEALTH_EVENTS_REL = LEARNING_V2_ROOT_REL / "producer-health-events.jsonl"
TURN_STATE_ROOT_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "turn-state"
LEARNING_V2_SNAPSHOTS_ROOT_REL = pathlib.Path("brain") / "_state" / "learning_v2_corpus_snapshots"

TRACE_DOMAINS = ("self_shape", "procedural_routine", "routing", "consult", "execution", "prompt", "code", "other")
PROPOSAL_DOMAINS = TRACE_DOMAINS
AUTO_COMMIT_PROPOSAL_CLASSES = {"self_shape_state_update", "procedural_routine_update"}
REVIEW_PROPOSAL_CLASSES = {
    "self_shape_review",
    "procedural_routine_review",
    "routing_review",
    "consult_review",
    "execution_review",
    "review_only",
}
PROPOSAL_ONLY_CLASSES = {"prompt_update", "code_update", *REVIEW_PROPOSAL_CLASSES}
PROPOSAL_DISPOSITIONS = ("blocked_unhealthy_trace", "needs_more_evidence", "ready_for_review", "auto_commit_candidate")
LEGACY_DEPRECATED_REASON = "DEPRECATED_LEGACY_11D_COMMAND"


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def dedupe_strings(values: Any, *, max_items: int = 12) -> list[str]:
    if not isinstance(values, list):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for item in values:
        text = coerce_text(item)
        if not text:
            continue
        lowered = text.casefold()
        if lowered in seen:
            continue
        seen.add(lowered)
        out.append(text)
        if len(out) >= max_items:
            break
    return out


def coerce_string_list(value: Any, *, max_items: int = 12) -> list[str]:
    if not isinstance(value, list):
        return []
    return dedupe_strings(value, max_items=max_items)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def ensure_parent(path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json_file(path: pathlib.Path, payload: Any) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    ensure_parent(path)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def read_jsonl(path: pathlib.Path, *, limit: int = 0) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    items: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            try:
                parsed = json.loads(line)
            except Exception:
                continue
            if isinstance(parsed, dict):
                items.append(parsed)
    if limit > 0:
        return items[-limit:]
    return items


def normalize_origin_class(value: Any, default: str = "operator") -> str:
    normalized = coerce_text(value) or default
    return normalized or "operator"


def normalize_visibility_class(value: Any, default: str = "operator_visible") -> str:
    normalized = coerce_text(value) or default
    return normalized or "operator_visible"


def visible_in_normal_surfaces(origin_class: Any, visibility_class: Any, *, include_synthetic: bool = False) -> bool:
    if include_synthetic:
        return True
    return normalize_visibility_class(visibility_class) != "hidden_synthetic"


def extract_replied_message_body(value: Any) -> str:
    text = coerce_text(value)
    if not text:
        return ""
    for prefix in (
        "Replied message body (untrusted, for context):",
        "Replied message (untrusted, for context):",
    ):
        if text.startswith(prefix):
            return normalize_preview(text[len(prefix) :].strip(), 600)
    return ""


def normalize_group_prompt_identity(value: Any, *, max_chars: int = 600) -> str:
    replied = extract_replied_message_body(value)
    text = replied or coerce_text(value)
    return normalize_preview(text, max_chars)


def corpus_epoch_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"learning_v2_corpus_{stamp}_{uuid.uuid4().hex[:8]}"


def default_producer_policy() -> dict[str, Any]:
    return {
        "kind": "me_anna_11d_producer_policy_v1",
        "version": 1,
        "defaultState": "paused",
        "enabledProducerClasses": [
            "claim_ledger_self_shape_capture",
            "turn_self_runtime_underuse",
            "turn_final_answer_drift",
        ],
        "pausedProducerClasses": [],
        "consultReentryRequiredConsecutiveHealthy": 5,
        "consultAutoEnableOnThreshold": True,
        "consultAutoPauseBlockedThreshold": 2,
        "summary": "Only self-shape learning producers are enabled in the active corpus; consult auto-enables after five clean observations.",
        "lastUpdatedAt": now_iso(),
    }


def normalize_producer_policy(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    default_state = coerce_text(payload.get("defaultState")).lower() or "paused"
    if default_state not in {"enabled", "paused"}:
        default_state = "paused"
    return {
        "kind": "me_anna_11d_producer_policy_v1",
        "version": max(1, int(payload.get("version") or 1)),
        "defaultState": default_state,
        "enabledProducerClasses": dedupe_strings(payload.get("enabledProducerClasses"), max_items=64),
        "pausedProducerClasses": dedupe_strings(payload.get("pausedProducerClasses"), max_items=32),
        "consultReentryRequiredConsecutiveHealthy": max(1, int(payload.get("consultReentryRequiredConsecutiveHealthy") or 5)),
        "consultAutoEnableOnThreshold": bool(payload.get("consultAutoEnableOnThreshold", True)),
        "consultAutoPauseBlockedThreshold": max(1, int(payload.get("consultAutoPauseBlockedThreshold") or 2)),
        "summary": normalize_preview(payload.get("summary"), 220),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")) or now_iso(),
    }


def producer_policy_decision(policy: dict[str, Any] | None, producer_class: Any) -> dict[str, Any]:
    normalized_policy = normalize_producer_policy(policy)
    normalized_class = coerce_text(producer_class) or "manual_trace_ingest"
    enabled_set = set(normalized_policy.get("enabledProducerClasses") or [])
    paused_set = set(normalized_policy.get("pausedProducerClasses") or [])
    default_state = coerce_text(normalized_policy.get("defaultState")).lower() or "paused"
    if default_state == "paused":
        paused = normalized_class not in enabled_set
    else:
        paused = normalized_class in paused_set
    return {
        "producerClass": normalized_class,
        "state": "paused" if paused else "enabled",
        "reason": (
            f"producer {normalized_class} is paused by controller learning policy"
            if paused
            else f"producer {normalized_class} is enabled"
        ),
    }


def _producer_policy_summary(policy: dict[str, Any]) -> str:
    enabled = set(dedupe_strings(policy.get("enabledProducerClasses"), max_items=64))
    if "turn_consult_alignment_audit" in enabled:
        return "Self-shape learning producers and consult are enabled in the active corpus; consult auto-pauses after repeated blocked observations."
    return "Only self-shape learning producers are enabled in the active corpus; consult auto-enables after five clean observations and re-pauses after repeated blocked observations."


def _persist_producer_policy(workspace: pathlib.Path, policy: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_producer_policy(policy)
    normalized["summary"] = _producer_policy_summary(normalized)
    normalized["lastUpdatedAt"] = now_iso()
    state = read_json(workspace / LEARNING_V2_STATE_REL, default_learning_v2_state())
    state["producerPolicy"] = normalized
    state["lastUpdatedAt"] = now_iso()
    write_json_file(workspace / LEARNING_V2_STATE_REL, state)
    runtime_state = read_json(workspace / LEARNING_V2_RUNTIME_STATE_REL, default_learning_v2_runtime_state())
    runtime_state["producerPolicy"] = normalized
    runtime_state["lastUpdatedAt"] = now_iso()
    write_json_file(workspace / LEARNING_V2_RUNTIME_STATE_REL, runtime_state)
    return normalized


def default_producer_health_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_11d_producer_health_state_v1",
        "available": True,
        "byProducerClass": {},
        "consultReentryRequiredConsecutiveHealthy": 5,
        "consultAutoPauseBlockedThreshold": 2,
        "summary": "No producer-health observations yet.",
        "lastUpdatedAt": "",
    }


def default_learning_v2_state() -> dict[str, Any]:
    epoch = corpus_epoch_id()
    return {
        "kind": "me_anna_11d_state_v2",
        "available": True,
        "schemaVersion": "v2",
        "legacyImported": False,
        "legacyImportEnabled": True,
        "corpusEpoch": epoch,
        "rebuiltAt": "",
        "legacySnapshotPath": "",
        "traceCount": 0,
        "healthyTraceCount": 0,
        "blockedTraceCount": 0,
        "activeTraceCount": 0,
        "activeHealthyTraceCount": 0,
        "activeBlockedTraceCount": 0,
        "findingCount": 0,
        "proposalCount": 0,
        "decisionCount": 0,
        "producerPolicy": default_producer_policy(),
        "lastReconcileAt": "",
        "summary": "11D learning v2 is initialized.",
        "lastUpdatedAt": now_iso(),
    }


def default_learning_v2_runtime_state() -> dict[str, Any]:
    epoch = corpus_epoch_id()
    return {
        "kind": "me_anna_11d_runtime_state_v2",
        "available": True,
        "corpusEpoch": epoch,
        "rebuiltAt": "",
        "legacySnapshotPath": "",
        "traceCount": 0,
        "healthyTraceCount": 0,
        "blockedTraceCount": 0,
        "activeTraceCount": 0,
        "activeHealthyTraceCount": 0,
        "activeBlockedTraceCount": 0,
        "producerPolicy": default_producer_policy(),
        "summary": "11D runtime v2 initialized.",
        "lastUpdatedAt": now_iso(),
    }


def default_learning_gate() -> dict[str, Any]:
    return {
        "available": False,
        "healthyForLearning": False,
        "learningEligibility": "blocked",
        "blockers": [],
        "source": "none",
        "summary": "",
        "checkedAt": "",
        "turnStatus": "",
        "finalAnswerAuditStatus": "",
        "authoritativeSource": "",
        "judgeSucceeded": False,
        "fallbackUsed": False,
    }


def normalize_learning_gate(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    blockers = dedupe_strings(payload.get("blockers"), max_items=16)
    healthy = bool(payload.get("healthyForLearning")) and not blockers
    eligibility = coerce_text(payload.get("learningEligibility")).lower()
    if eligibility not in {"healthy", "blocked"}:
        eligibility = "healthy" if healthy else "blocked"
    if eligibility == "healthy" and blockers:
        eligibility = "blocked"
        healthy = False
    return {
        "available": bool(payload.get("available")) or bool(payload.get("healthyForLearning")) or bool(blockers),
        "healthyForLearning": healthy and eligibility == "healthy",
        "learningEligibility": eligibility,
        "blockers": blockers,
        "source": coerce_text(payload.get("source")) or "none",
        "summary": normalize_preview(payload.get("summary"), 220),
        "checkedAt": coerce_text(payload.get("checkedAt")) or now_iso(),
        "turnStatus": coerce_text(payload.get("turnStatus")).upper(),
        "finalAnswerAuditStatus": coerce_text(payload.get("finalAnswerAuditStatus")).upper(),
        "authoritativeSource": coerce_text(payload.get("authoritativeSource")),
        "judgeSucceeded": bool(payload.get("judgeSucceeded")),
        "fallbackUsed": bool(payload.get("fallbackUsed")),
    }


def read_producer_health_state(workspace: pathlib.Path) -> dict[str, Any]:
    return read_json(workspace / LEARNING_V2_PRODUCER_HEALTH_STATE_REL, default_producer_health_state())


def write_producer_health_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    normalized = payload if isinstance(payload, dict) else default_producer_health_state()
    write_json_file(workspace / LEARNING_V2_PRODUCER_HEALTH_STATE_REL, normalized)
    return normalized


def producer_health_observation(
    trace: dict[str, Any],
    *,
    observation_status: str,
    reason: str,
) -> dict[str, Any]:
    return {
        "observationId": f"producer-health-{uuid.uuid4().hex[:12]}",
        "producerClass": coerce_text(trace.get("producerClass")),
        "producerRef": coerce_text(trace.get("producerRef")),
        "turnId": coerce_text(trace.get("turnId")),
        "sessionKey": coerce_text(trace.get("sessionKey")),
        "domain": coerce_text(trace.get("domain")),
        "learningGate": normalize_learning_gate(trace.get("learningGate")),
        "observationStatus": coerce_text(observation_status) or "observed",
        "reason": normalize_preview(reason, 220),
        "createdAt": now_iso(),
    }


def record_producer_health_observation(
    workspace: pathlib.Path,
    trace: dict[str, Any],
    *,
    observation_status: str,
    reason: str,
) -> dict[str, Any]:
    observation = producer_health_observation(trace, observation_status=observation_status, reason=reason)
    state = read_producer_health_state(workspace)
    learning_state = read_json(workspace / LEARNING_V2_STATE_REL, default_learning_v2_state())
    producer_policy = normalize_producer_policy(learning_state.get("producerPolicy"))
    by_producer = state.get("byProducerClass") if isinstance(state.get("byProducerClass"), dict) else {}
    producer_class = coerce_text(observation.get("producerClass")) or "unknown"
    current = by_producer.get(producer_class) if isinstance(by_producer.get(producer_class), dict) else {}
    gate = normalize_learning_gate(observation.get("learningGate"))
    observation_status_value = coerce_text(observation.get("observationStatus")).lower()
    healthy = observation_status_value == "healthy"
    policy_state_before = coerce_text(producer_policy_decision(producer_policy, producer_class).get("state"))
    last_consecutive_healthy = max(0, int(current.get("consecutiveHealthyCount") or 0))
    last_consecutive_blocked = max(0, int(current.get("consecutiveBlockedCount") or 0))
    required_healthy = max(
        1,
        int(
            current.get("requiredConsecutiveHealthy")
            or state.get("consultReentryRequiredConsecutiveHealthy")
            or producer_policy.get("consultReentryRequiredConsecutiveHealthy")
            or 5
        ),
    )
    required_blocked = max(
        1,
        int(
            current.get("requiredConsecutiveBlockedToPause")
            or state.get("consultAutoPauseBlockedThreshold")
            or producer_policy.get("consultAutoPauseBlockedThreshold")
            or 2
        ),
    )
    policy_auto_enabled = False
    policy_auto_disabled = False
    if producer_class == "turn_consult_alignment_audit":
        consecutive_healthy = last_consecutive_healthy + 1 if healthy else 0
        consecutive_blocked = 0 if healthy else (last_consecutive_blocked + 1)
        eligible = bool(current.get("eligibleForReenable")) or consecutive_healthy >= required_healthy
        if (
            policy_state_before == "enabled"
            and not healthy
            and consecutive_blocked >= required_blocked
        ):
            policy_auto_disabled = True
            eligible = False
    else:
        consecutive_healthy = last_consecutive_healthy
        consecutive_blocked = last_consecutive_blocked + (0 if healthy else 1)
        eligible = bool(current.get("eligibleForReenable"))
    updated = {
        "producerClass": producer_class,
        "producerRef": coerce_text(observation.get("producerRef")),
        "lastObservedAt": coerce_text(observation.get("createdAt")),
        "lastObservationStatus": observation_status_value or "observed",
        "lastReason": coerce_text(observation.get("reason")),
        "lastTurnId": coerce_text(observation.get("turnId")),
        "totalObservedCount": max(0, int(current.get("totalObservedCount") or 0)) + 1,
        "healthyObservationCount": max(0, int(current.get("healthyObservationCount") or 0)) + (1 if healthy else 0),
        "blockedObservationCount": max(0, int(current.get("blockedObservationCount") or 0)) + (0 if healthy else 1),
        "consecutiveHealthyCount": consecutive_healthy,
        "consecutiveBlockedCount": consecutive_blocked,
        "requiredConsecutiveHealthy": required_healthy,
        "requiredConsecutiveBlockedToPause": required_blocked,
        "eligibleForReenable": eligible,
        "latestLearningGate": gate,
    }
    by_producer[producer_class] = updated
    summary_parts = []
    for key in sorted(by_producer):
        item = by_producer.get(key) if isinstance(by_producer.get(key), dict) else {}
        summary_parts.append(
            f"{key}: last={coerce_text(item.get('lastObservationStatus'))} healthy={int(item.get('healthyObservationCount') or 0)} blocked={int(item.get('blockedObservationCount') or 0)}"
        )
    next_state = {
        "kind": "me_anna_11d_producer_health_state_v1",
        "available": True,
        "byProducerClass": by_producer,
        "consultReentryRequiredConsecutiveHealthy": producer_policy.get("consultReentryRequiredConsecutiveHealthy"),
        "consultAutoPauseBlockedThreshold": producer_policy.get("consultAutoPauseBlockedThreshold"),
        "summary": normalize_preview(" / ".join(summary_parts), 220) if summary_parts else "No producer-health observations yet.",
        "lastUpdatedAt": now_iso(),
    }
    write_producer_health_state(workspace, next_state)
    append_jsonl(workspace / LEARNING_V2_PRODUCER_HEALTH_EVENTS_REL, observation)
    if (
        producer_class == "turn_consult_alignment_audit"
        and bool(producer_policy.get("consultAutoEnableOnThreshold"))
        and eligible
        and producer_policy_decision(producer_policy, producer_class).get("state") == "paused"
    ):
        producer_policy["enabledProducerClasses"] = dedupe_strings(
            [*(producer_policy.get("enabledProducerClasses") or []), producer_class],
            max_items=64,
        )
        producer_policy = _persist_producer_policy(workspace, producer_policy)
        policy_auto_enabled = True
    if policy_auto_disabled and producer_class == "turn_consult_alignment_audit":
        producer_policy["enabledProducerClasses"] = [
            item
            for item in dedupe_strings(producer_policy.get("enabledProducerClasses"), max_items=64)
            if item != producer_class
        ]
        producer_policy = _persist_producer_policy(workspace, producer_policy)
    return {
        "observation": observation,
        "producerHealthState": next_state,
        "policyAutoEnabled": policy_auto_enabled,
        "policyAutoDisabled": policy_auto_disabled,
        "producerPolicy": producer_policy,
    }


def _turn_bundle_path(workspace: pathlib.Path, turn_id: str) -> pathlib.Path:
    return workspace / TURN_STATE_ROOT_REL / f"{coerce_text(turn_id)}.json"


def _read_turn_bundle(workspace: pathlib.Path, turn_id: str) -> dict[str, Any]:
    path = _turn_bundle_path(workspace, turn_id)
    return read_json(path, {}) if path.exists() else {}


def learning_gate_from_turn_bundle(
    workspace: pathlib.Path,
    *,
    turn_id: str,
    origin_class: str,
    visibility_class: str,
) -> dict[str, Any]:
    normalized_turn_id = coerce_text(turn_id)
    bundle = _read_turn_bundle(workspace, normalized_turn_id)
    if not isinstance(bundle, dict) or not bundle:
        return normalize_learning_gate(
            {
                "available": True,
                "healthyForLearning": False,
                "learningEligibility": "blocked",
                "blockers": ["missing_turn_bundle"],
                "source": "turn_bundle",
                "summary": "Learning trace blocked because the source turn bundle is missing.",
            }
        )
    blockers: list[str] = []
    status = coerce_text(bundle.get("status")).upper()
    if status != "PASS":
        blockers.append("turn_not_pass")
    if visible_in_normal_surfaces(origin_class, visibility_class):
        if not coerce_text(bundle.get("assistantText")):
            blockers.append("assistant_text_missing")
        audit = bundle.get("finalAnswerObedienceAudit") if isinstance(bundle.get("finalAnswerObedienceAudit"), dict) else {}
        if coerce_text(audit.get("status")).upper() != "PASS":
            blockers.append("final_answer_audit_not_pass")
    if bool(bundle.get("promptEchoFailure")):
        blockers.append("prompt_echo_failure")
    if bool(bundle.get("internalTelemetryLeak")):
        blockers.append("internal_telemetry_leak")
    judge_meta = bundle.get("turnUnderstandingJudgeMeta") if isinstance(bundle.get("turnUnderstandingJudgeMeta"), dict) else {}
    rollout = bundle.get("turnUnderstandingRolloutMeta") if isinstance(bundle.get("turnUnderstandingRolloutMeta"), dict) else {}
    if judge_meta:
        if not bool(judge_meta.get("judgeSucceeded")):
            blockers.append("turn_understanding_judge_not_green")
        if bool(judge_meta.get("fallbackUsed")):
            blockers.append("semantic_fallback_used")
    authoritative_source = coerce_text(rollout.get("authoritativeSource"))
    if authoritative_source in {"legacy_fallback", "fail_closed_block"}:
        blockers.append(f"authoritative_source_{authoritative_source}")
    contract = bundle.get("turnUnderstandingContract") if isinstance(bundle.get("turnUnderstandingContract"), dict) else {}
    answer_seed = contract.get("answerSeed") if isinstance(contract.get("answerSeed"), dict) else {}
    surface_class = coerce_text(answer_seed.get("requiredSurfaceClass") or bundle.get("selfAnswerSurfaceClass")).lower()
    if surface_class in {
        "canonical_self_inventory",
        "current_self_identity",
        "current_self_runtime",
        "current_self_topology",
        "current_mission_posture",
        "current_operator_relationship",
        "current_uncertainty_posture",
        "current_self_update",
    }:
        inventory_id = (
            coerce_text(bundle.get("canonicalSelfInventoryId"))
            or coerce_text(((bundle.get("turnSelfPacket") or {}) if isinstance(bundle.get("turnSelfPacket"), dict) else {}).get("canonicalSelfInventoryId"))
            or coerce_text(((bundle.get("canonicalSelfInventory") or {}) if isinstance(bundle.get("canonicalSelfInventory"), dict) else {}).get("inventoryId"))
        )
        if not inventory_id:
            blockers.append("inventory_id_missing")
    healthy = not blockers
    summary = (
        "Learning trace is healthy and admissible."
        if healthy
        else normalize_preview(
            "Learning trace blocked because: " + ", ".join(item.replace("_", " ") for item in blockers),
            220,
        )
    )
    return normalize_learning_gate(
        {
            "available": True,
            "healthyForLearning": healthy,
            "learningEligibility": "healthy" if healthy else "blocked",
            "blockers": blockers,
            "source": "turn_bundle",
            "summary": summary,
            "turnStatus": status,
            "finalAnswerAuditStatus": coerce_text((((bundle.get("finalAnswerObedienceAudit") or {}) if isinstance(bundle.get("finalAnswerObedienceAudit"), dict) else {}).get("status"))).upper(),
            "authoritativeSource": authoritative_source,
            "judgeSucceeded": bool(judge_meta.get("judgeSucceeded")),
            "fallbackUsed": bool(judge_meta.get("fallbackUsed")),
        }
    )


def resolve_learning_gate(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    explicit_gate = normalize_learning_gate(payload.get("learningGate"))
    if bool(explicit_gate.get("available")):
        return explicit_gate
    turn_id = coerce_text(payload.get("turnId"))
    if turn_id:
        return learning_gate_from_turn_bundle(
            workspace,
            turn_id=turn_id,
            origin_class=normalize_origin_class(payload.get("originClass"), "operator"),
            visibility_class=normalize_visibility_class(payload.get("visibilityClass"), "operator_visible"),
        )
    return normalize_learning_gate(
        {
            "available": True,
            "healthyForLearning": False,
            "learningEligibility": "blocked",
            "blockers": ["missing_explicit_learning_gate"],
            "source": "none",
            "summary": "Learning trace blocked because no explicit learning gate or source turn bundle was provided.",
        }
    )


def trace_learning_eligible(trace: dict[str, Any] | None) -> bool:
    gate = normalize_learning_gate((trace or {}).get("learningGate"))
    return bool(gate.get("healthyForLearning"))


def finding_learning_eligible(finding: dict[str, Any] | None) -> bool:
    item = finding if isinstance(finding, dict) else {}
    gate = normalize_learning_gate(item.get("learningGate"))
    if bool(gate.get("available")):
        return bool(gate.get("healthyForLearning"))
    return coerce_text(item.get("learningEligibility")).lower() == "healthy"


def domain_min_healthy_findings(domain: str) -> int:
    normalized = coerce_text(domain)
    return {
        "self_shape": 2,
        "routing": 2,
        "consult": 2,
        "execution": 2,
        "procedural_routine": 2,
    }.get(normalized, 1)


def domain_review_proposal_class(domain: str) -> str:
    normalized = coerce_text(domain)
    return {
        "self_shape": "self_shape_review",
        "procedural_routine": "procedural_routine_review",
        "routing": "routing_review",
        "consult": "consult_review",
        "execution": "execution_review",
    }.get(normalized, "review_only")


def domain_required_proof_kinds(domain: str) -> list[str]:
    normalized = coerce_text(domain)
    return {
        "self_shape": ["source_role_integrity", "canonical_inventory_consistency", "replay_matrix"],
        "consult": ["consult_match_replay", "no_fallback", "clean_streak_or_live_soak"],
        "routing": ["route_match_replay", "no_shadow_conflict"],
        "execution": ["verification_integrity", "no_false_completion"],
        "procedural_routine": ["replay_matrix", "routine_safety_review"],
    }.get(normalized, ["replay_matrix"])


def domain_risk_tier(domain: str) -> str:
    normalized = coerce_text(domain)
    return {
        "self_shape": "high",
        "execution": "high",
        "consult": "medium",
        "routing": "medium",
        "procedural_routine": "medium",
    }.get(normalized, "low")


def domain_operator_approval_required(domain: str) -> bool:
    return coerce_text(domain) == "self_shape"


def proposal_disposition(
    finding: dict[str, Any] | None,
    *,
    proposal_class: str,
    healthy_findings_by_domain: dict[str, list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    item = finding if isinstance(finding, dict) else {}
    admission = proposal_admission_reason(item, healthy_findings_by_domain=healthy_findings_by_domain)
    blockers = dedupe_strings(item.get("learningBlockers"), max_items=16)
    if not finding_learning_eligible(item):
        disposition = "blocked_unhealthy_trace"
        reason = (
            f"source finding is blocked: {', '.join(blockers)}"
            if blockers
            else "source finding is blocked and unhealthy"
        )
    elif not admission.get("admitted"):
        disposition = "needs_more_evidence"
        reason = admission.get("reason")
    elif proposal_class in AUTO_COMMIT_PROPOSAL_CLASSES:
        disposition = "auto_commit_candidate"
        reason = admission.get("reason")
    else:
        disposition = "ready_for_review"
        reason = admission.get("reason")
    return {
        **admission,
        "disposition": disposition,
        "reason": reason,
    }


def build_evaluation_plan(
    *,
    domain: str,
    disposition: str,
    healthy_finding_count: int,
    minimum_healthy_finding_count: int,
    learning_blockers: list[str] | None = None,
) -> dict[str, Any]:
    normalized_domain = coerce_text(domain) or "other"
    normalized_disposition = coerce_text(disposition) or "needs_more_evidence"
    blockers = dedupe_strings(learning_blockers if isinstance(learning_blockers, list) else [], max_items=16)
    missing_evidence: list[str] = []
    if normalized_disposition == "blocked_unhealthy_trace":
        missing_evidence = blockers or ["source finding is unhealthy"]
    elif normalized_disposition == "needs_more_evidence":
        missing_count = max(0, int(minimum_healthy_finding_count) - int(healthy_finding_count))
        if missing_count > 0:
            missing_evidence.append(f"need {missing_count} more healthy {normalized_domain} finding(s)")
    review_why_now = {
        "blocked_unhealthy_trace": f"{normalized_domain} finding is blocked and should not reach review.",
        "needs_more_evidence": f"{normalized_domain} finding is healthy but does not yet meet the evidence threshold.",
        "ready_for_review": f"{normalized_domain} finding met the evidence threshold and is ready for controller review.",
        "auto_commit_candidate": f"{normalized_domain} finding met the evidence threshold and remains within the current auto-commit policy.",
    }.get(normalized_disposition, f"{normalized_domain} proposal requires controller review.")
    return {
        "requiredProofKinds": domain_required_proof_kinds(normalized_domain),
        "missingEvidence": missing_evidence,
        "reviewWhyNow": normalize_preview(review_why_now, 220),
        "operatorApprovalRequired": domain_operator_approval_required(normalized_domain),
        "riskTier": domain_risk_tier(normalized_domain),
    }


def normalize_evaluation_plan(value: Any, *, domain: str, disposition: str, healthy_finding_count: int, minimum_healthy_finding_count: int, learning_blockers: list[str] | None = None) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    default_plan = build_evaluation_plan(
        domain=domain,
        disposition=disposition,
        healthy_finding_count=healthy_finding_count,
        minimum_healthy_finding_count=minimum_healthy_finding_count,
        learning_blockers=learning_blockers,
    )
    return {
        "requiredProofKinds": dedupe_strings(payload.get("requiredProofKinds"), max_items=16) or default_plan["requiredProofKinds"],
        "missingEvidence": dedupe_strings(payload.get("missingEvidence"), max_items=16) or default_plan["missingEvidence"],
        "reviewWhyNow": normalize_preview(payload.get("reviewWhyNow"), 220) or default_plan["reviewWhyNow"],
        "operatorApprovalRequired": bool(payload.get("operatorApprovalRequired", default_plan["operatorApprovalRequired"])),
        "riskTier": coerce_text(payload.get("riskTier")) or default_plan["riskTier"],
    }


def proposal_admission_reason(
    finding: dict[str, Any] | None,
    *,
    healthy_findings_by_domain: dict[str, list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    item = finding if isinstance(finding, dict) else {}
    domain = coerce_text(item.get("domain")) or "other"
    healthy_findings = healthy_findings_by_domain.get(domain, []) if isinstance(healthy_findings_by_domain, dict) else []
    healthy_count = len(healthy_findings)
    min_required = domain_min_healthy_findings(domain)
    admitted = healthy_count >= min_required and finding_learning_eligible(item)
    return {
        "domain": domain,
        "healthyFindingCount": healthy_count,
        "minimumRequiredHealthyFindings": min_required,
        "admitted": admitted,
        "reason": (
            f"domain {domain} has {healthy_count} healthy finding(s), meeting minimum {min_required}"
            if admitted
            else f"domain {domain} has only {healthy_count} healthy finding(s), below minimum {min_required}"
        ),
    }


def ensure_learning_v2_bootstrap(
    workspace: pathlib.Path,
    *,
    state_overrides: dict[str, Any] | None = None,
    runtime_overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    root = workspace / LEARNING_V2_ROOT_REL
    root.mkdir(parents=True, exist_ok=True)
    (workspace / LEARNING_V2_TRACES_REL).mkdir(parents=True, exist_ok=True)
    (workspace / LEARNING_V2_PROPOSALS_REL).mkdir(parents=True, exist_ok=True)
    (workspace / LEARNING_V2_EVALS_REL).mkdir(parents=True, exist_ok=True)
    (workspace / LEARNING_V2_REPLAY_CASES_REL).mkdir(parents=True, exist_ok=True)
    default_state = {**default_learning_v2_state(), **(state_overrides if isinstance(state_overrides, dict) else {})}
    default_runtime_state = {
        **default_learning_v2_runtime_state(),
        **(runtime_overrides if isinstance(runtime_overrides, dict) else {}),
    }
    for path, payload in {
        workspace / LEARNING_V2_STATE_REL: default_state,
        workspace / LEARNING_V2_RUNTIME_STATE_REL: default_runtime_state,
        workspace / LEARNING_V2_REVIEW_QUEUE_REL: {"kind": "me_anna_11d_review_queue_v2", "items": [], "summary": "No review items.", "lastUpdatedAt": now_iso()},
        workspace / LEARNING_V2_PROCEDURAL_ROUTINES_REL: {"kind": "me_anna_11d_procedural_routines_v2", "items": [], "summary": "No procedural routines yet.", "lastUpdatedAt": now_iso()},
        workspace / LEARNING_V2_REPLAY_INDEX_REL: {"kind": "me_anna_11d_replay_index_v2", "cases": [], "summary": "No replay cases yet.", "lastUpdatedAt": now_iso()},
        workspace / LEARNING_V2_PRODUCER_HEALTH_STATE_REL: default_producer_health_state(),
    }.items():
        if not path.exists():
            write_json_file(path, payload)
    for path in (
        workspace / LEARNING_V2_FINDINGS_REL,
        workspace / LEARNING_V2_DECISION_LEDGER_REL,
        workspace / LEARNING_V2_PRODUCER_HEALTH_EVENTS_REL,
    ):
        ensure_parent(path)
        if not path.exists():
            path.write_text("", encoding="utf-8")
    return read_json(workspace / LEARNING_V2_STATE_REL, default_state)


def rebuild_active_corpus(workspace: pathlib.Path) -> dict[str, Any]:
    current_root = workspace / LEARNING_V2_ROOT_REL
    snapshots_root = workspace / LEARNING_V2_SNAPSHOTS_ROOT_REL
    snapshots_root.mkdir(parents=True, exist_ok=True)
    rebuilt_at = now_iso()
    epoch = corpus_epoch_id()
    snapshot_path = snapshots_root / epoch
    legacy_snapshot_rel = ""
    if current_root.exists():
        shutil.move(str(current_root), str(snapshot_path))
        legacy_snapshot_rel = str(snapshot_path.relative_to(workspace)).replace("\\", "/")
    producer_policy = default_producer_policy()
    state_payload = {
        **default_learning_v2_state(),
        "legacyImported": False,
        "legacyImportEnabled": False,
        "corpusEpoch": epoch,
        "rebuiltAt": rebuilt_at,
        "legacySnapshotPath": legacy_snapshot_rel,
        "traceCount": 0,
        "healthyTraceCount": 0,
        "blockedTraceCount": 0,
        "activeTraceCount": 0,
        "activeHealthyTraceCount": 0,
        "activeBlockedTraceCount": 0,
        "findingCount": 0,
        "proposalCount": 0,
        "decisionCount": 0,
        "producerPolicy": producer_policy,
        "summary": "11D learning v2 active corpus was rebuilt fresh.",
        "lastUpdatedAt": rebuilt_at,
    }
    runtime_payload = {
        **default_learning_v2_runtime_state(),
        "legacyImportEnabled": False,
        "corpusEpoch": epoch,
        "rebuiltAt": rebuilt_at,
        "legacySnapshotPath": legacy_snapshot_rel,
        "traceCount": 0,
        "healthyTraceCount": 0,
        "blockedTraceCount": 0,
        "activeTraceCount": 0,
        "activeHealthyTraceCount": 0,
        "activeBlockedTraceCount": 0,
        "producerPolicy": producer_policy,
        "summary": "11D learning v2 active corpus was rebuilt fresh.",
        "lastUpdatedAt": rebuilt_at,
    }
    ensure_learning_v2_bootstrap(workspace)
    write_json_file(workspace / LEARNING_V2_STATE_REL, state_payload)
    write_json_file(workspace / LEARNING_V2_RUNTIME_STATE_REL, runtime_payload)
    write_json_file(workspace / LEARNING_V2_REVIEW_QUEUE_REL, {"kind": "me_anna_11d_review_queue_v2", "items": [], "summary": "No review items.", "lastUpdatedAt": rebuilt_at})
    write_json_file(workspace / LEARNING_V2_PROCEDURAL_ROUTINES_REL, {"kind": "me_anna_11d_procedural_routines_v2", "items": [], "summary": "No procedural routines yet.", "lastUpdatedAt": rebuilt_at})
    write_json_file(workspace / LEARNING_V2_REPLAY_INDEX_REL, {"kind": "me_anna_11d_replay_index_v2", "cases": [], "summary": "No replay cases yet.", "lastUpdatedAt": rebuilt_at})
    write_json_file(workspace / LEARNING_V2_PRODUCER_HEALTH_STATE_REL, default_producer_health_state())
    for path in (
        workspace / LEARNING_V2_FINDINGS_REL,
        workspace / LEARNING_V2_DECISION_LEDGER_REL,
        workspace / LEARNING_V2_PRODUCER_HEALTH_EVENTS_REL,
    ):
        ensure_parent(path)
        path.write_text("", encoding="utf-8")
    state = state_payload
    runtime_state = runtime_payload
    return {
        "status": "PASS",
        "reason": "11D learning v2 active corpus rebuilt fresh.",
        "corpusEpoch": epoch,
        "rebuiltAt": rebuilt_at,
        "legacySnapshotPath": legacy_snapshot_rel,
        "learningState": state,
        "runtimeState": runtime_state,
    }


def _copy_legacy_eval_reports(workspace: pathlib.Path) -> list[str]:
    imported: list[str] = []
    reports_dir = workspace / "brain" / "_state" / "reports"
    for path in sorted(reports_dir.glob("learning-eval-*.json"))[:200]:
        target = workspace / LEARNING_V2_REPLAY_CASES_REL / f"legacy-eval-{path.name}"
        if not target.exists():
            shutil.copy2(path, target)
        imported.append(str(target.relative_to(workspace)).replace("\\", "/"))
    return imported


def _copy_legacy_trace_files(workspace: pathlib.Path) -> list[str]:
    imported: list[str] = []
    traces_root = workspace / LEGACY_LEARNING_ROOT_REL / "traces"
    if not traces_root.exists():
        return imported
    for path in sorted(traces_root.rglob("*.json*"))[:400]:
        relative = path.relative_to(traces_root)
        target = workspace / LEARNING_V2_REPLAY_CASES_REL / "legacy-traces" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copy2(path, target)
        imported.append(str(target.relative_to(workspace)).replace("\\", "/"))
    return imported


def import_legacy_evidence(workspace: pathlib.Path) -> dict[str, Any]:
    state = ensure_learning_v2_bootstrap(workspace)
    runtime_state = read_json(workspace / LEARNING_V2_RUNTIME_STATE_REL, default_learning_v2_runtime_state())
    if bool(runtime_state.get("rebuiltAt")) and not bool(state.get("rebuiltAt")):
        state = {
            **state,
            "legacyImported": False,
            "legacyImportEnabled": False,
            "corpusEpoch": coerce_text(runtime_state.get("corpusEpoch")) or coerce_text(state.get("corpusEpoch")),
            "rebuiltAt": coerce_text(runtime_state.get("rebuiltAt")),
            "legacySnapshotPath": coerce_text(runtime_state.get("legacySnapshotPath")),
            "producerPolicy": normalize_producer_policy(runtime_state.get("producerPolicy")),
            "summary": coerce_text(runtime_state.get("summary")) or "11D learning v2 active corpus was rebuilt fresh.",
            "lastUpdatedAt": now_iso(),
        }
        write_json_file(workspace / LEARNING_V2_STATE_REL, state)
    if not bool(state.get("legacyImportEnabled", True)):
        return state
    if bool(state.get("legacyImported")):
        return state
    imported_cases: list[str] = []
    replay_slices = read_json(workspace / REPLAY_SLICES_REL, {})
    for idx, item in enumerate((replay_slices.get("items") if isinstance(replay_slices.get("items"), list) else []), start=1):
        if not isinstance(item, dict):
            continue
        proposal_id = coerce_text(item.get("candidateId")) or f"legacy-replay-{idx:04d}"
        target = workspace / LEARNING_V2_REPLAY_CASES_REL / f"{proposal_id}.json"
        if not target.exists():
            write_json_file(
                target,
                {
                    "kind": "me_anna_11d_replay_case_v2",
                    "caseId": proposal_id,
                    "legacyImported": True,
                    "payload": item,
                },
            )
        imported_cases.append(str(target.relative_to(workspace)).replace("\\", "/"))
    imported_cases.extend(_copy_legacy_eval_reports(workspace))
    imported_cases.extend(_copy_legacy_trace_files(workspace))
    index = read_json(workspace / LEARNING_V2_REPLAY_INDEX_REL, {"kind": "me_anna_11d_replay_index_v2", "cases": []})
    cases = dedupe_strings([*coerce_string_list(index.get("cases"), max_items=2000), *imported_cases], max_items=4000)
    write_json_file(
        workspace / LEARNING_V2_REPLAY_INDEX_REL,
        {
            "kind": "me_anna_11d_replay_index_v2",
            "cases": cases,
            "summary": normalize_preview(f"{len(cases)} replay cases are available.", 220),
            "lastUpdatedAt": now_iso(),
        },
    )
    state = {
        **state,
        "legacyImported": True,
        "summary": normalize_preview(f"11D learning v2 initialized with {len(cases)} imported replay cases.", 220),
        "lastUpdatedAt": now_iso(),
    }
    write_json_file(workspace / LEARNING_V2_STATE_REL, state)
    return state


def trace_day_path(workspace: pathlib.Path) -> pathlib.Path:
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return workspace / LEARNING_V2_TRACES_REL / day / f"learning-traces-{day}.jsonl"


def blocked_trace_day_path(workspace: pathlib.Path) -> pathlib.Path:
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return workspace / LEARNING_V2_BLOCKED_TRACES_REL / day / f"blocked-learning-traces-{day}.jsonl"


def normalize_trace(payload: Any) -> dict[str, Any]:
    item = payload if isinstance(payload, dict) else {}
    domain = coerce_text(item.get("domain"))
    return {
        "traceId": coerce_text(item.get("traceId")) or f"trace-{uuid.uuid4().hex[:12]}",
        "domain": domain if domain in TRACE_DOMAINS else "other",
        "turnId": coerce_text(item.get("turnId")),
        "sessionKey": coerce_text(item.get("sessionKey")),
        "sourceLane": coerce_text(item.get("sourceLane")) or "main",
        "summary": normalize_preview(item.get("summary"), 320),
        "promptPreview": normalize_preview(item.get("promptPreview"), 320),
        "expectedBehavior": item.get("expectedBehavior") if isinstance(item.get("expectedBehavior"), dict) else {},
        "actualBehavior": item.get("actualBehavior") if isinstance(item.get("actualBehavior"), dict) else {},
        "sourceRefs": dedupe_strings(item.get("sourceRefs"), max_items=16),
        "originClass": normalize_origin_class(item.get("originClass"), "operator"),
        "visibilityClass": normalize_visibility_class(item.get("visibilityClass"), "operator_visible"),
        "producerClass": coerce_text(item.get("producerClass")) or "manual_trace_ingest",
        "producerRef": coerce_text(item.get("producerRef")) or "manual_trace_ingest",
        "learningGate": normalize_learning_gate(item.get("learningGate")),
        "producerPolicyState": coerce_text(item.get("producerPolicyState")),
        "producerPolicyReason": normalize_preview(item.get("producerPolicyReason"), 220),
        "producerObservationStatus": coerce_text(item.get("producerObservationStatus")) or "",
        "producerObservationReason": normalize_preview(item.get("producerObservationReason"), 220),
        "activeCorpusStatus": coerce_text(item.get("activeCorpusStatus")) or "written",
        "activeCorpusReason": normalize_preview(item.get("activeCorpusReason"), 220),
        "createdAt": coerce_text(item.get("createdAt")) or now_iso(),
    }


def append_trace(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    ensure_learning_v2_bootstrap(workspace)
    trace = normalize_trace(payload)
    trace["learningGate"] = resolve_learning_gate(workspace, trace)
    state = read_json(workspace / LEARNING_V2_STATE_REL, default_learning_v2_state())
    producer_policy = normalize_producer_policy(state.get("producerPolicy"))
    producer_class = coerce_text(trace.get("producerClass"))
    producer_decision = producer_policy_decision(producer_policy, producer_class)
    trace["producerPolicyState"] = producer_decision.get("state")
    trace["producerPolicyReason"] = producer_decision.get("reason")
    observation_status = coerce_text(trace.get("producerObservationStatus")).lower()
    if not observation_status:
        observation_status = "healthy" if bool(((trace.get("learningGate") or {}) if isinstance(trace.get("learningGate"), dict) else {}).get("healthyForLearning")) else "blocked"
    observation_reason = coerce_text(trace.get("producerObservationReason")) or coerce_text(producer_decision.get("reason"))
    health_result: dict[str, Any] = {}
    if producer_class == "turn_consult_alignment_audit":
        health_result = record_producer_health_observation(
            workspace,
            trace,
            observation_status=observation_status,
            reason=observation_reason,
        )
        producer_policy = normalize_producer_policy(health_result.get("producerPolicy"))
        producer_decision = producer_policy_decision(producer_policy, producer_class)
        trace["producerPolicyState"] = producer_decision.get("state")
        trace["producerPolicyReason"] = producer_decision.get("reason")
    treat_current_consult_as_enabled = (
        producer_class == "turn_consult_alignment_audit"
        and bool(health_result.get("policyAutoDisabled"))
        and not bool(((trace.get("learningGate") or {}) if isinstance(trace.get("learningGate"), dict) else {}).get("healthyForLearning"))
    )
    if coerce_text(producer_decision.get("state")) == "paused":
        if treat_current_consult_as_enabled:
            trace["producerPolicyState"] = "enabled"
            trace["producerPolicyReason"] = "producer turn_consult_alignment_audit was enabled for this observation and auto-paused after the blocked threshold"
        else:
            trace["activeCorpusStatus"] = "skipped_paused_producer"
            trace["activeCorpusReason"] = coerce_text(producer_decision.get("reason"))
            if producer_class != "turn_consult_alignment_audit":
                record_producer_health_observation(
                    workspace,
                    trace,
                    observation_status=observation_status,
                    reason=observation_reason,
                )
            return trace
    if not bool(((trace.get("learningGate") or {}) if isinstance(trace.get("learningGate"), dict) else {}).get("healthyForLearning")):
        trace["activeCorpusStatus"] = "archived_blocked_trace"
        trace["activeCorpusReason"] = (
            coerce_text(((trace.get("learningGate") or {}) if isinstance(trace.get("learningGate"), dict) else {}).get("summary"))
            or "learning trace blocked and archived outside the active corpus"
        )
        append_jsonl(blocked_trace_day_path(workspace), trace)
        return trace
    if bool(health_result.get("policyAutoEnabled")):
        trace["activeCorpusReason"] = "producer turn_consult_alignment_audit auto-enabled after reaching the clean consult threshold"
    append_jsonl(trace_day_path(workspace), trace)
    return trace


def _finding_type_for_trace(trace: dict[str, Any]) -> str:
    domain = coerce_text(trace.get("domain"))
    return {
        "self_shape": "identity_or_authority_drift",
        "procedural_routine": "procedural_gap",
        "routing": "routing_gap",
        "consult": "consult_gap",
        "execution": "execution_gap",
        "prompt": "prompt_gap",
        "code": "code_gap",
    }.get(domain, "generic_gap")


def normalize_finding(payload: Any) -> dict[str, Any]:
    item = payload if isinstance(payload, dict) else {}
    domain = coerce_text(item.get("domain"))
    learning_gate = normalize_learning_gate(item.get("learningGate"))
    return {
        "findingId": coerce_text(item.get("findingId")) or f"finding-{uuid.uuid4().hex[:12]}",
        "traceId": coerce_text(item.get("traceId")),
        "domain": domain if domain in TRACE_DOMAINS else "other",
        "findingType": coerce_text(item.get("findingType")) or _finding_type_for_trace(item),
        "summary": normalize_preview(item.get("summary"), 320),
        "evidence": item.get("evidence") if isinstance(item.get("evidence"), dict) else {},
        "status": coerce_text(item.get("status")) or ("open" if learning_gate.get("healthyForLearning") else "blocked_unhealthy_trace"),
        "learningEligibility": coerce_text(item.get("learningEligibility")) or ("healthy" if learning_gate.get("healthyForLearning") else "blocked"),
        "learningBlockers": dedupe_strings(item.get("learningBlockers"), max_items=16) or dedupe_strings(learning_gate.get("blockers"), max_items=16),
        "learningGate": learning_gate,
        "createdAt": coerce_text(item.get("createdAt")) or now_iso(),
    }


def normalize_proposal(payload: Any) -> dict[str, Any]:
    item = payload if isinstance(payload, dict) else {}
    domain = coerce_text(item.get("domain"))
    proposal_class = coerce_text(item.get("proposalClass"))
    disposition = coerce_text(item.get("disposition"))
    healthy_finding_count = max(0, int(item.get("healthyFindingCount") or 0))
    minimum_healthy_finding_count = max(1, int(item.get("minimumHealthyFindingCount") or domain_min_healthy_findings(domain)))
    learning_blockers = dedupe_strings(item.get("learningBlockers"), max_items=16)
    return {
        "proposalId": coerce_text(item.get("proposalId")) or f"proposal-{uuid.uuid4().hex[:12]}",
        "domain": domain if domain in PROPOSAL_DOMAINS else "other",
        "proposalClass": proposal_class or "review_only",
        "sourceFindingIds": dedupe_strings(item.get("sourceFindingIds"), max_items=16),
        "summary": normalize_preview(item.get("summary"), 320),
        "targetField": coerce_text(item.get("targetField")),
        "proposedValue": item.get("proposedValue"),
        "status": coerce_text(item.get("status")) or "pending",
        "admissionStatus": coerce_text(item.get("admissionStatus")) or "admitted",
        "admissionReason": normalize_preview(item.get("admissionReason"), 320),
        "minimumHealthyFindingCount": minimum_healthy_finding_count,
        "healthyFindingCount": healthy_finding_count,
        "disposition": disposition if disposition in PROPOSAL_DISPOSITIONS else "",
        "learningBlockers": learning_blockers,
        "evaluationPlan": normalize_evaluation_plan(
            item.get("evaluationPlan"),
            domain=domain,
            disposition=disposition,
            healthy_finding_count=healthy_finding_count,
            minimum_healthy_finding_count=minimum_healthy_finding_count,
            learning_blockers=learning_blockers,
        ),
        "createdAt": coerce_text(item.get("createdAt")) or now_iso(),
        "autoCommitEligible": bool(item.get("autoCommitEligible")),
    }


def normalize_eval(payload: Any) -> dict[str, Any]:
    item = payload if isinstance(payload, dict) else {}
    return {
        "proposalId": coerce_text(item.get("proposalId")),
        "status": coerce_text(item.get("status")) or "FAIL",
        "reason": normalize_preview(item.get("reason"), 320),
        "metrics": item.get("metrics") if isinstance(item.get("metrics"), dict) else {},
        "createdAt": coerce_text(item.get("createdAt")) or now_iso(),
    }


def normalize_decision(payload: Any) -> dict[str, Any]:
    item = payload if isinstance(payload, dict) else {}
    return {
        "decisionId": coerce_text(item.get("decisionId")) or f"decision-{uuid.uuid4().hex[:12]}",
        "proposalId": coerce_text(item.get("proposalId")),
        "decision": coerce_text(item.get("decision")) or "queued",
        "reason": normalize_preview(item.get("reason"), 320),
        "createdAt": coerce_text(item.get("createdAt")) or now_iso(),
    }


def _load_all_traces(workspace: pathlib.Path) -> list[dict[str, Any]]:
    root = workspace / LEARNING_V2_TRACES_REL
    out: list[dict[str, Any]] = []
    if not root.exists():
        return out
    for path in sorted(root.rglob("*.jsonl")):
        out.extend(read_jsonl(path))
    return out[-2000:]


def _load_all_blocked_traces(workspace: pathlib.Path) -> list[dict[str, Any]]:
    root = workspace / LEARNING_V2_BLOCKED_TRACES_REL
    out: list[dict[str, Any]] = []
    if not root.exists():
        return out
    for path in sorted(root.rglob("*.jsonl")):
        out.extend(read_jsonl(path))
    return out[-2000:]


def _load_findings(workspace: pathlib.Path) -> list[dict[str, Any]]:
    return [normalize_finding(item) for item in read_jsonl(workspace / LEARNING_V2_FINDINGS_REL)]


def _write_proposal(workspace: pathlib.Path, proposal: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_proposal(proposal)
    write_json_file(workspace / LEARNING_V2_PROPOSALS_REL / f"{normalized['proposalId']}.json", normalized)
    return normalized


def _load_proposals(workspace: pathlib.Path) -> list[dict[str, Any]]:
    root = workspace / LEARNING_V2_PROPOSALS_REL
    if not root.exists():
        return []
    out = []
    for path in sorted(root.glob("*.json")):
        payload = read_json(path, {})
        if isinstance(payload, dict):
            out.append(normalize_proposal(payload))
    return out


def _write_eval(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_eval(payload)
    proposal_id = coerce_text(normalized.get("proposalId")) or "unknown"
    timestamp = now_iso().replace(":", "").replace("-", "")
    path = workspace / LEARNING_V2_EVALS_REL / f"{proposal_id}-{timestamp}.json"
    write_json_file(path, normalized)
    return {**normalized, "reportPath": str(path.relative_to(workspace)).replace("\\", "/")}


def _append_decision(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_decision(payload)
    append_jsonl(workspace / LEARNING_V2_DECISION_LEDGER_REL, normalized)
    return normalized


def _load_routines(workspace: pathlib.Path) -> dict[str, Any]:
    return read_json(
        workspace / LEARNING_V2_PROCEDURAL_ROUTINES_REL,
        {"kind": "me_anna_11d_procedural_routines_v2", "items": [], "summary": "No procedural routines yet.", "lastUpdatedAt": ""},
    )


def _write_routines(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    normalized = {
        "kind": "me_anna_11d_procedural_routines_v2",
        "items": payload.get("items") if isinstance(payload.get("items"), list) else [],
        "summary": normalize_preview(payload.get("summary"), 220),
        "lastUpdatedAt": now_iso(),
    }
    write_json_file(workspace / LEARNING_V2_PROCEDURAL_ROUTINES_REL, normalized)
    return normalized


def _infer_domain_from_legacy_payload(payload: dict[str, Any]) -> str:
    opportunity_class = coerce_text(payload.get("opportunityClass"))
    candidate_class = coerce_text(payload.get("candidateClass"))
    target = coerce_text(payload.get("targetSubsystem"))
    if opportunity_class in {"route_misclassification"} or candidate_class == "route_overlay":
        return "routing"
    if opportunity_class in {"consult_fallback_miss"} or candidate_class == "consult_taxonomy_overlay":
        return "consult"
    if opportunity_class in {"execution_proof_miss", "false_completion_claim", "candidate_transport_residue"}:
        return "execution"
    if "self" in target or "identity" in target:
        return "self_shape"
    return "other"


def record_opportunity(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    trace = append_trace(
        workspace,
        {
            "domain": _infer_domain_from_legacy_payload(payload),
            "turnId": payload.get("turnId"),
            "sessionKey": payload.get("sessionKey"),
            "sourceLane": payload.get("sourceLane") or "main",
            "summary": payload.get("summary") or payload.get("rawPromptPreview"),
            "promptPreview": payload.get("rawPromptPreview"),
            "expectedBehavior": payload.get("expectedBehavior"),
            "actualBehavior": payload.get("actualBehavior"),
            "sourceRefs": payload.get("evidenceRefs"),
            "originClass": payload.get("originClass"),
            "visibilityClass": payload.get("visibilityClass"),
            "producerClass": coerce_text(payload.get("producerClass")) or "legacy_record_opportunity",
            "producerRef": coerce_text(payload.get("producerRef")) or "legacy_record_opportunity",
        },
    )
    return {
        "status": "PASS" if coerce_text(trace.get("activeCorpusStatus")) == "written" else "SKIP",
        "reason": coerce_text(trace.get("activeCorpusReason")) or coerce_text(trace.get("summary")) or "legacy opportunity recorded",
        "record": trace,
        "state": build_runtime_state(workspace),
        "demotedCandidate": {},
        "deduped": False,
        "suppressedResolved": False,
    }


def trace_ingest(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    trace = append_trace(workspace, payload if isinstance(payload, dict) else {})
    return {
        "status": "PASS" if coerce_text(trace.get("activeCorpusStatus")) == "written" else "SKIP",
        "trace": trace,
        "reason": coerce_text(trace.get("activeCorpusReason")) or coerce_text(trace.get("summary")) or "11D trace ingested",
        "state": build_runtime_state(workspace),
    }


def _finding_from_trace(trace: dict[str, Any]) -> dict[str, Any]:
    learning_gate = normalize_learning_gate(trace.get("learningGate"))
    return normalize_finding(
        {
            "traceId": coerce_text(trace.get("traceId")),
            "domain": coerce_text(trace.get("domain")),
            "summary": coerce_text(trace.get("summary")) or coerce_text((trace.get("actualBehavior") or {}).get("assistantText")),
            "evidence": {
                "promptPreview": coerce_text(trace.get("promptPreview")),
                "expectedBehavior": trace.get("expectedBehavior") if isinstance(trace.get("expectedBehavior"), dict) else {},
                "actualBehavior": trace.get("actualBehavior") if isinstance(trace.get("actualBehavior"), dict) else {},
                "sourceRefs": coerce_string_list(trace.get("sourceRefs"), max_items=16),
            },
            "status": "open" if learning_gate.get("healthyForLearning") else "blocked_unhealthy_trace",
            "learningEligibility": "healthy" if learning_gate.get("healthyForLearning") else "blocked",
            "learningBlockers": dedupe_strings(learning_gate.get("blockers"), max_items=16),
            "learningGate": learning_gate,
        }
    )


def _extract_findings_from_traces(workspace: pathlib.Path) -> list[dict[str, Any]]:
    ensure_learning_v2_bootstrap(workspace)
    existing = _load_findings(workspace)
    existing_trace_ids = {coerce_text(item.get("traceId")) for item in existing}
    new_findings: list[dict[str, Any]] = []
    for trace in [*_load_all_traces(workspace), *_load_all_blocked_traces(workspace)]:
        trace_id = coerce_text(trace.get("traceId"))
        if not trace_id or trace_id in existing_trace_ids:
            continue
        finding = _finding_from_trace(trace)
        append_jsonl(workspace / LEARNING_V2_FINDINGS_REL, finding)
        new_findings.append(finding)
    return new_findings


def _proposal_from_finding(
    workspace: pathlib.Path,
    finding: dict[str, Any],
    *,
    healthy_findings_by_domain: dict[str, list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    domain = coerce_text(finding.get("domain"))
    evidence = finding.get("evidence") if isinstance(finding.get("evidence"), dict) else {}
    actual_behavior = evidence.get("actualBehavior") if isinstance(evidence.get("actualBehavior"), dict) else {}
    prompt_preview = coerce_text(evidence.get("promptPreview"))
    proposal_class = domain_review_proposal_class(domain)
    target_field = "routines" if domain == "procedural_routine" else (domain if domain in PROPOSAL_DOMAINS else "other")
    proposed_value = {
        "promptPreview": prompt_preview,
        "summary": coerce_text(finding.get("summary")),
        "expectedBehavior": evidence.get("expectedBehavior") if isinstance(evidence.get("expectedBehavior"), dict) else {},
        "actualBehavior": actual_behavior,
    }
    summary = f"{domain} learning proposal from trace: {normalize_preview(finding.get('summary'), 180)}"
    disposition_info = proposal_disposition(
        finding,
        proposal_class=proposal_class,
        healthy_findings_by_domain=healthy_findings_by_domain,
    )
    disposition = coerce_text(disposition_info.get("disposition")) or "needs_more_evidence"
    healthy_finding_count = max(0, int(disposition_info.get("healthyFindingCount") or 0))
    minimum_healthy_finding_count = max(1, int(disposition_info.get("minimumRequiredHealthyFindings") or domain_min_healthy_findings(domain)))
    learning_blockers = dedupe_strings(finding.get("learningBlockers"), max_items=16)
    evaluation_plan = build_evaluation_plan(
        domain=domain,
        disposition=disposition,
        healthy_finding_count=healthy_finding_count,
        minimum_healthy_finding_count=minimum_healthy_finding_count,
        learning_blockers=learning_blockers,
    )
    proposal = {
        "domain": domain if domain in PROPOSAL_DOMAINS else "other",
        "proposalClass": proposal_class,
        "sourceFindingIds": [coerce_text(finding.get("findingId"))],
        "summary": summary,
        "targetField": target_field,
        "proposedValue": proposed_value,
        "status": "pending",
        "admissionStatus": (
            "admitted"
            if disposition in {"ready_for_review", "auto_commit_candidate"}
            else disposition
        ),
        "admissionReason": disposition_info.get("reason"),
        "minimumHealthyFindingCount": minimum_healthy_finding_count,
        "healthyFindingCount": healthy_finding_count,
        "disposition": disposition,
        "learningBlockers": learning_blockers,
        "evaluationPlan": evaluation_plan,
        "autoCommitEligible": disposition == "auto_commit_candidate" and proposal_class in AUTO_COMMIT_PROPOSAL_CLASSES,
    }
    return _write_proposal(workspace, proposal)


def synthesize_candidates(workspace: pathlib.Path, *, limit: int = 12) -> list[dict[str, Any]]:
    ensure_learning_v2_bootstrap(workspace)
    _extract_findings_from_traces(workspace)
    findings = [
        item
        for item in _load_findings(workspace)
        if coerce_text(item.get("status")) in {"open", "blocked_unhealthy_trace"}
    ]
    healthy_findings_by_domain: dict[str, list[dict[str, Any]]] = {}
    for item in findings:
        if not finding_learning_eligible(item):
            continue
        healthy_findings_by_domain.setdefault(coerce_text(item.get("domain")) or "other", []).append(item)
    proposals = _load_proposals(workspace)
    existing_finding_ids = {coerce_text(fid) for item in proposals for fid in coerce_string_list(item.get("sourceFindingIds"), max_items=16)}
    created: list[dict[str, Any]] = []
    for finding in findings:
        if coerce_text(finding.get("findingId")) in existing_finding_ids:
            continue
        created.append(_proposal_from_finding(workspace, finding, healthy_findings_by_domain=healthy_findings_by_domain))
        if len(created) >= max(1, int(limit)):
            break
    return created


def _review_queue_item_from_proposal(proposal: dict[str, Any]) -> dict[str, Any]:
    evaluation_plan = proposal.get("evaluationPlan") if isinstance(proposal.get("evaluationPlan"), dict) else {}
    return {
        "proposalId": coerce_text(proposal.get("proposalId")),
        "proposalClass": coerce_text(proposal.get("proposalClass")),
        "disposition": coerce_text(proposal.get("disposition")),
        "riskTier": coerce_text(evaluation_plan.get("riskTier")),
        "operatorApprovalRequired": bool(evaluation_plan.get("operatorApprovalRequired")),
        "requiredProofKinds": dedupe_strings(evaluation_plan.get("requiredProofKinds"), max_items=16),
        "missingEvidence": dedupe_strings(evaluation_plan.get("missingEvidence"), max_items=16),
        "reviewWhyNow": normalize_preview(evaluation_plan.get("reviewWhyNow"), 220),
        "summary": normalize_preview(proposal.get("summary"), 220),
        "reportPath": "",
        "domain": coerce_text(proposal.get("domain")),
    }


def evaluate_candidate(workspace: pathlib.Path, candidate_id: str) -> dict[str, Any]:
    ensure_learning_v2_bootstrap(workspace)
    proposal = next((item for item in _load_proposals(workspace) if coerce_text(item.get("proposalId")) == coerce_text(candidate_id)), {})
    if not proposal:
        return {"status": "FAIL", "reason": f"unknown proposal {candidate_id}"}
    findings_by_id = {coerce_text(item.get("findingId")): item for item in _load_findings(workspace)}
    source_finding_ids = coerce_string_list(proposal.get("sourceFindingIds"), max_items=16)
    blocked_sources = [finding_id for finding_id in source_finding_ids if not finding_learning_eligible(findings_by_id.get(finding_id))]
    replay_index = read_json(workspace / LEARNING_V2_REPLAY_INDEX_REL, {"cases": []})
    case_count = len(replay_index.get("cases") if isinstance(replay_index.get("cases"), list) else [])
    disposition = coerce_text(proposal.get("disposition"))
    evaluation_plan = proposal.get("evaluationPlan") if isinstance(proposal.get("evaluationPlan"), dict) else {}
    if disposition == "needs_more_evidence":
        eval_status = "DEFER"
        eval_reason = coerce_text(proposal.get("admissionReason")) or "proposal needs more evidence before review"
    elif disposition == "blocked_unhealthy_trace":
        eval_status = "FAIL"
        eval_reason = coerce_text(proposal.get("admissionReason")) or "proposal source trace is blocked and unhealthy"
    elif not coerce_text(proposal.get("proposalId")) or not source_finding_ids:
        eval_status = "FAIL"
        eval_reason = "proposal is missing source findings"
    elif blocked_sources:
        eval_status = "FAIL"
        eval_reason = f"proposal source findings are not healthy: {', '.join(blocked_sources)}"
    elif disposition in {"ready_for_review", "auto_commit_candidate"}:
        eval_status = "PASS"
        eval_reason = coerce_text(evaluation_plan.get("reviewWhyNow")) or "proposal is ready for controller review"
    else:
        eval_status = "FAIL"
        eval_reason = "proposal disposition is unknown"
    report = _write_eval(
        workspace,
        {
            "proposalId": coerce_text(proposal.get("proposalId")),
            "status": eval_status,
            "reason": eval_reason,
            "metrics": {
                "replayCaseCount": case_count,
                "blockedSourceFindingCount": len(blocked_sources),
                "healthyFindingCount": max(0, int(proposal.get("healthyFindingCount") or 0)),
                "minimumHealthyFindingCount": max(1, int(proposal.get("minimumHealthyFindingCount") or 1)),
                "disposition": disposition,
                "requiredProofCount": len(dedupe_strings(evaluation_plan.get("requiredProofKinds"), max_items=16)),
                "missingEvidenceCount": len(dedupe_strings(evaluation_plan.get("missingEvidence"), max_items=16)),
            },
        },
    )
    decision = _append_decision(
        workspace,
        {
            "proposalId": coerce_text(proposal.get("proposalId")),
            "decision": (
                "evaluated_pass"
                if eval_status == "PASS"
                else "evaluated_defer"
                if eval_status == "DEFER"
                else "evaluated_fail"
            ),
            "reason": coerce_text(report.get("reason")),
        },
    )
    updated = normalize_proposal(
        {
            **proposal,
            "status": (
                "evaluated_pass"
                if eval_status == "PASS"
                else "evaluated_defer"
                if eval_status == "DEFER"
                else "evaluated_fail"
            ),
        }
    )
    _write_proposal(workspace, updated)
    review_item = {}
    if eval_status == "PASS" and coerce_text(updated.get("disposition")) in {"ready_for_review", "auto_commit_candidate"}:
        review_item = _review_queue_item_from_proposal(updated)
        review_item["reportPath"] = coerce_text(report.get("reportPath"))
    return {
        "status": eval_status,
        "proposal": updated,
        "report": report,
        "reportPath": coerce_text(report.get("reportPath")),
        "decision": decision,
        "promotionReviewItem": review_item,
        "reviewItem": review_item,
    }


def _proposal_disposition_counts(proposals: list[dict[str, Any]]) -> dict[str, int]:
    counts = {
        "reviewReadyCount": 0,
        "needsMoreEvidenceCount": 0,
        "blockedProposalCount": 0,
        "autoCommitCandidateCount": 0,
    }
    for proposal in proposals:
        disposition = coerce_text((proposal or {}).get("disposition"))
        if disposition == "ready_for_review":
            counts["reviewReadyCount"] += 1
        elif disposition == "needs_more_evidence":
            counts["needsMoreEvidenceCount"] += 1
        elif disposition == "blocked_unhealthy_trace":
            counts["blockedProposalCount"] += 1
        elif disposition == "auto_commit_candidate":
            counts["autoCommitCandidateCount"] += 1
    return counts


def _latest_review_ready_proposal(proposals: list[dict[str, Any]]) -> dict[str, Any]:
    review_ready = [
        item
        for item in proposals
        if coerce_text((item or {}).get("disposition")) == "ready_for_review"
        and coerce_text((item or {}).get("status")) not in {"committed", "rolled_back", "evaluated_fail"}
    ]
    if not review_ready:
        return {}
    return review_ready[-1]


def _actionable_learning_candidates(proposals: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        item
        for item in proposals
        if coerce_text((item or {}).get("disposition")) in {"ready_for_review", "auto_commit_candidate"}
        and coerce_text((item or {}).get("status")) not in {"committed", "rolled_back", "evaluated_fail"}
    ]


def _risk_tier_rank(value: Any) -> int:
    normalized = coerce_text(value).lower()
    return {
        "critical": 4,
        "high": 3,
        "medium": 2,
        "low": 1,
    }.get(normalized, 0)


def _parse_created_at_for_sort(value: Any) -> datetime:
    text = coerce_text(value)
    if not text:
        return datetime.fromtimestamp(0, tz=timezone.utc)
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except Exception:
        return datetime.fromtimestamp(0, tz=timezone.utc)


def _select_actionable_learning_proposal(proposals: list[dict[str, Any]]) -> tuple[dict[str, Any], str, int]:
    actionable = _actionable_learning_candidates(proposals)
    if not actionable:
        return {}, "", 0
    ranked = sorted(
        actionable,
        key=lambda item: (
            _risk_tier_rank(((item.get("evaluationPlan") or {}) if isinstance(item.get("evaluationPlan"), dict) else {}).get("riskTier")),
            1 if coerce_text(item.get("disposition")) == "auto_commit_candidate" else 0,
            _parse_created_at_for_sort(item.get("createdAt")).timestamp(),
        ),
        reverse=True,
    )
    chosen = ranked[0]
    reason = normalize_preview(
        "actionable proposal selected: "
        + coerce_text(chosen.get("disposition")).replace("_", " ")
        + " / "
        + (
            coerce_text((((chosen.get("evaluationPlan") or {}) if isinstance(chosen.get("evaluationPlan"), dict) else {}).get("reviewWhyNow")))
            or coerce_text(chosen.get("summary"))
        ),
        220,
    )
    return chosen, reason, len(actionable)


def _commit_self_shape_proposal(workspace: pathlib.Path, proposal: dict[str, Any]) -> dict[str, Any]:
    import me_anna_self_shape

    state = me_anna_self_shape.read_json(workspace / me_anna_self_shape.SELF_SHAPE_STATE_REL, me_anna_self_shape.default_self_shape_state())
    normalized = me_anna_self_shape.normalize_self_shape_state(state)
    target_field = coerce_text(proposal.get("targetField"))
    proposed_value = proposal.get("proposedValue")
    if target_field == "identitySummary":
        normalized["identitySummary"] = normalize_preview(proposed_value, 420)
    normalized["summary"] = normalize_preview(
        " ".join(
            part
            for part in [
                coerce_text(normalized.get("identityStatement")),
                coerce_text(normalized.get("identitySummary")),
                coerce_text(normalized.get("missionSummary")),
            ]
            if part
        ),
        420,
    )
    normalized["lastUpdatedAt"] = now_iso()
    me_anna_self_shape.write_json_file(workspace / me_anna_self_shape.SELF_SHAPE_STATE_REL, normalized)
    return normalized


def _commit_procedural_routine_proposal(workspace: pathlib.Path, proposal: dict[str, Any]) -> dict[str, Any]:
    routines = _load_routines(workspace)
    items = routines.get("items") if isinstance(routines.get("items"), list) else []
    items.insert(
        0,
        {
            "routineId": f"routine-{uuid.uuid4().hex[:12]}",
            "proposalId": coerce_text(proposal.get("proposalId")),
            "summary": normalize_preview(proposal.get("summary"), 220),
            "payload": proposal.get("proposedValue"),
            "createdAt": now_iso(),
        },
    )
    return _write_routines(
        workspace,
        {
            "items": items[:120],
            "summary": normalize_preview(f"{len(items[:120])} procedural routine(s) are active.", 220),
        },
    )


def commit_proposal(workspace: pathlib.Path, proposal_id: str) -> dict[str, Any]:
    proposal = next((item for item in _load_proposals(workspace) if coerce_text(item.get("proposalId")) == coerce_text(proposal_id)), {})
    if not proposal:
        return {"status": "FAIL", "reason": f"unknown proposal {proposal_id}"}
    report = None
    eval_dir = workspace / LEARNING_V2_EVALS_REL
    for path in sorted(eval_dir.glob(f"{proposal_id}-*.json"), reverse=True):
        report = read_json(path, {})
        if isinstance(report, dict):
            break
    if coerce_text((report or {}).get("status")) != "PASS":
        return {"status": "FAIL", "reason": f"proposal {proposal_id} has no passing eval"}
    committed_payload: dict[str, Any] = {}
    proposal_class = coerce_text(proposal.get("proposalClass"))
    if proposal_class == "self_shape_state_update":
        committed_payload = _commit_self_shape_proposal(workspace, proposal)
    elif proposal_class == "procedural_routine_update":
        committed_payload = _commit_procedural_routine_proposal(workspace, proposal)
    else:
        return {"status": "FAIL", "reason": f"proposal {proposal_id} is not auto-commit eligible"}
    updated = normalize_proposal({**proposal, "status": "committed"})
    _write_proposal(workspace, updated)
    decision = _append_decision(
        workspace,
        {"proposalId": proposal_id, "decision": "committed", "reason": f"Committed {proposal_class}"},
    )
    return {"status": "PASS", "proposal": updated, "decision": decision, "committedPayload": committed_payload}


def rollback_candidate(workspace: pathlib.Path, candidate_id: str, *, source_ref: str = "") -> dict[str, Any]:
    proposal = next((item for item in _load_proposals(workspace) if coerce_text(item.get("proposalId")) == coerce_text(candidate_id)), {})
    if not proposal:
        return {"status": "FAIL", "reason": f"unknown proposal {candidate_id}"}
    updated = normalize_proposal({**proposal, "status": "rolled_back"})
    _write_proposal(workspace, updated)
    decision = _append_decision(
        workspace,
        {"proposalId": candidate_id, "decision": "rolled_back", "reason": coerce_text(source_ref) or "manual rollback"},
    )
    return {"status": "PASS", "proposal": updated, "decision": decision}


def canary_apply_candidate(workspace: pathlib.Path, candidate_id: str, *, source_ref: str = "", session_key: str = "", supervisor_override: bool = False) -> dict[str, Any]:
    return {"status": "FAIL", "reason": LEGACY_DEPRECATED_REASON, "replacementCommand": "11d-commit"}


def canary_finalize_candidate(workspace: pathlib.Path, candidate_id: str) -> dict[str, Any]:
    return {"status": "FAIL", "reason": LEGACY_DEPRECATED_REASON, "replacementCommand": "11d-commit"}


def reconcile(workspace: pathlib.Path, *, source_ref: str = "", session_key: str = "") -> dict[str, Any]:
    state = import_legacy_evidence(workspace)
    new_findings = _extract_findings_from_traces(workspace)
    proposals = synthesize_candidates(workspace)
    evaluated: list[dict[str, Any]] = []
    committed: list[dict[str, Any]] = []
    review_items: list[dict[str, Any]] = []
    for proposal in proposals[:12]:
        eval_result = evaluate_candidate(workspace, coerce_text(proposal.get("proposalId")))
        evaluated.append(eval_result)
        if isinstance(eval_result.get("promotionReviewItem"), dict) and coerce_text(((eval_result.get("promotionReviewItem") or {}) if isinstance(eval_result.get("promotionReviewItem"), dict) else {}).get("proposalId")):
            review_items.append(eval_result.get("promotionReviewItem"))
        if coerce_text((eval_result.get("proposal") or {}).get("proposalClass")) in AUTO_COMMIT_PROPOSAL_CLASSES and coerce_text(eval_result.get("status")) == "PASS":
            committed.append(commit_proposal(workspace, coerce_text((eval_result.get("proposal") or {}).get("proposalId"))))
    all_proposals = _load_proposals(workspace)
    disposition_counts = _proposal_disposition_counts(all_proposals)
    latest_review_ready = _latest_review_ready_proposal(all_proposals)
    actionable_learning_proposal, actionable_learning_reason, actionable_learning_count = _select_actionable_learning_proposal(all_proposals)
    traces = _load_all_traces(workspace)
    blocked_traces = _load_all_blocked_traces(workspace)
    healthy_trace_count = len([item for item in traces if trace_learning_eligible(item)])
    active_blocked_trace_count = max(0, len(traces) - healthy_trace_count)
    blocked_trace_count = len(blocked_traces)
    write_json_file(
        workspace / LEARNING_V2_REVIEW_QUEUE_REL,
        {
            "kind": "me_anna_11d_review_queue_v2",
            "items": review_items[:120],
            "summary": normalize_preview(f"{len(review_items[:120])} review item(s) are queued.", 220) if review_items else "No review items.",
            "lastUpdatedAt": now_iso(),
        },
    )
    runtime_state = {
        "kind": "me_anna_11d_runtime_state_v2",
        "available": True,
        "corpusEpoch": coerce_text(state.get("corpusEpoch")),
        "rebuiltAt": coerce_text(state.get("rebuiltAt")),
        "legacySnapshotPath": coerce_text(state.get("legacySnapshotPath")),
        "lastReconcileAt": now_iso(),
        "healthyTraceCount": healthy_trace_count,
        "blockedTraceCount": blocked_trace_count,
        "newFindingCount": len(new_findings),
        "newProposalCount": len(proposals),
        "committedCount": len(committed),
        "traceCount": len(traces) + len(blocked_traces),
        "activeTraceCount": len(traces),
        "activeHealthyTraceCount": healthy_trace_count,
        "activeBlockedTraceCount": active_blocked_trace_count,
        **disposition_counts,
        "latestReviewReadyProposal": latest_review_ready,
        "actionableLearningProposal": actionable_learning_proposal,
        "actionableLearningReason": actionable_learning_reason,
        "actionableLearningCount": actionable_learning_count,
        "producerPolicy": normalize_producer_policy(state.get("producerPolicy")),
        "summary": normalize_preview(
            f"11D learning v2 reconcile has {len(traces)} active trace(s), {len(blocked_traces)} blocked archived trace(s), extracted {len(new_findings)} finding(s), created {len(proposals)} proposal(s), and committed {len(committed)} proposal(s).",
            220,
        ),
        "lastUpdatedAt": now_iso(),
    }
    write_json_file(workspace / LEARNING_V2_RUNTIME_STATE_REL, runtime_state)
    state = {
        **state,
        "findingCount": len(_load_findings(workspace)),
        "proposalCount": len(all_proposals),
        "decisionCount": len(read_jsonl(workspace / LEARNING_V2_DECISION_LEDGER_REL)),
        "traceCount": len(traces) + len(blocked_traces),
        "healthyTraceCount": healthy_trace_count,
        "blockedTraceCount": blocked_trace_count,
        "activeTraceCount": len(traces),
        "activeHealthyTraceCount": healthy_trace_count,
        "activeBlockedTraceCount": active_blocked_trace_count,
        **disposition_counts,
        "actionableLearningCount": actionable_learning_count,
        "lastReconcileAt": now_iso(),
        "summary": runtime_state["summary"],
        "lastUpdatedAt": now_iso(),
    }
    write_json_file(workspace / LEARNING_V2_STATE_REL, state)
    return {
        "status": "PASS",
        "reason": runtime_state["summary"],
        "newFindings": new_findings,
        "proposals": proposals,
        "evaluated": evaluated,
        "committed": committed,
        "learningState": state,
        "runtimeState": runtime_state,
        "reviewQueue": read_json(workspace / LEARNING_V2_REVIEW_QUEUE_REL, {}),
    }


def build_runtime_state(workspace: pathlib.Path) -> dict[str, Any]:
    state = import_legacy_evidence(workspace)
    runtime_state = read_json(workspace / LEARNING_V2_RUNTIME_STATE_REL, {})
    review_queue = read_json(workspace / LEARNING_V2_REVIEW_QUEUE_REL, {})
    routines = _load_routines(workspace)
    producer_health_state = read_producer_health_state(workspace)
    proposals = _load_proposals(workspace)
    latest_review_ready_proposal = _latest_review_ready_proposal(proposals)
    actionable_learning_proposal, actionable_learning_reason, actionable_learning_count = _select_actionable_learning_proposal(proposals)
    disposition_counts = _proposal_disposition_counts(proposals)
    findings = _load_findings(workspace)
    replay_index = read_json(workspace / LEARNING_V2_REPLAY_INDEX_REL, {})
    traces = _load_all_traces(workspace)
    blocked_traces = _load_all_blocked_traces(workspace)
    healthy_trace_count = len([item for item in traces if trace_learning_eligible(item)])
    active_blocked_trace_count = max(0, len(traces) - healthy_trace_count)
    blocked_trace_count = len(blocked_traces)
    return {
        "learningTraceState": {
            "available": True,
            "traceCount": len(traces) + len(blocked_traces),
            "healthyTraceCount": healthy_trace_count,
            "blockedTraceCount": blocked_trace_count,
            "activeTraceCount": len(traces),
            "activeHealthyTraceCount": healthy_trace_count,
            "activeBlockedTraceCount": active_blocked_trace_count,
            "summary": normalize_preview(
                f"{len(traces)} active learning trace(s) are available; {healthy_trace_count} healthy, {active_blocked_trace_count} active-blocked, and {len(blocked_traces)} blocked archived.",
                220,
            ),
        },
        "selfShapeFindingState": {
            "available": True,
            "count": len([item for item in findings if coerce_text(item.get("domain")) == "self_shape"]),
            "summary": normalize_preview(f"{len([item for item in findings if coerce_text(item.get('domain')) == 'self_shape'])} self-shape finding(s) are open.", 220),
        },
        "learningProposalState": {
            "available": True,
            "count": len(proposals),
            "summary": normalize_preview(f"{len(proposals)} proposal(s) are available.", 220),
        },
        "learningEvalState": {
            "available": True,
            "count": len(list((workspace / LEARNING_V2_EVALS_REL).glob('*.json'))),
            "summary": normalize_preview(f"{len(list((workspace / LEARNING_V2_EVALS_REL).glob('*.json')))} eval report(s) are available.", 220),
        },
        "learningDecisionState": {
            "available": True,
            "count": len(read_jsonl(workspace / LEARNING_V2_DECISION_LEDGER_REL)),
            "summary": normalize_preview(f"{len(read_jsonl(workspace / LEARNING_V2_DECISION_LEDGER_REL))} decision(s) are recorded.", 220),
        },
        "proceduralRoutineState": routines,
        "learningReviewQueue": review_queue,
        "learningReplayCorpusState": {
            "available": True,
            "caseCount": len(replay_index.get("cases") if isinstance(replay_index.get("cases"), list) else []),
            "summary": normalize_preview(f"{len(replay_index.get('cases') if isinstance(replay_index.get('cases'), list) else [])} replay case(s) are available.", 220),
        },
        "corpusEpoch": coerce_text(state.get("corpusEpoch")),
        "rebuiltAt": coerce_text(state.get("rebuiltAt")),
        "legacySnapshotPath": coerce_text(state.get("legacySnapshotPath")),
        **disposition_counts,
        "latestReviewReadyProposal": latest_review_ready_proposal,
        "actionableLearningProposal": actionable_learning_proposal,
        "actionableLearningReason": actionable_learning_reason,
        "actionableLearningCount": actionable_learning_count,
        "producerPolicy": normalize_producer_policy(state.get("producerPolicy")),
        "producerHealthState": producer_health_state,
        "consultProducerReentry": (
            (producer_health_state.get("byProducerClass") or {}).get("turn_consult_alignment_audit")
            if isinstance(producer_health_state.get("byProducerClass"), dict)
            else {}
        ),
        "activeLearningProposal": actionable_learning_proposal,
        "learningSummary": normalize_preview(coerce_text(runtime_state.get("summary")) or coerce_text(state.get("summary")), 220),
    }


def review_state(workspace: pathlib.Path) -> dict[str, Any]:
    runtime = build_runtime_state(workspace)
    return {
        "status": "PASS",
        "reason": coerce_text(runtime.get("learningSummary")) or "11D learning v2 reviewed",
        **runtime,
    }


def route_overlay_frame(workspace: pathlib.Path, prompt: str) -> RouteFrame | None:
    return None


def directive_accept_patterns(workspace: pathlib.Path) -> list[str]:
    return []


def directive_reject_patterns(workspace: pathlib.Path) -> list[str]:
    return []


def execution_proof_policy(workspace: pathlib.Path) -> dict[str, list[str]]:
    return {
        "completionMarkers": [],
        "denialMarkers": [],
        "requireChangedPathsForTargets": [],
    }


def idle_prompt_lines(workspace: pathlib.Path, mode: str) -> list[str]:
    return []


def load_reconcile_state(workspace: pathlib.Path) -> dict[str, Any]:
    runtime = read_json(workspace / LEARNING_V2_RUNTIME_STATE_REL, {})
    return runtime if isinstance(runtime, dict) else {}


def load_opportunity_state(workspace: pathlib.Path) -> dict[str, Any]:
    return {}


def load_registry_state(workspace: pathlib.Path) -> dict[str, Any]:
    return {}


def load_canary_state(workspace: pathlib.Path) -> dict[str, Any]:
    return {}


def load_retry_state(workspace: pathlib.Path) -> dict[str, Any]:
    return {}


def active_candidates_from_registry(workspace: pathlib.Path) -> list[dict[str, Any]]:
    return []


def load_candidates(workspace: pathlib.Path) -> list[dict[str, Any]]:
    return _load_proposals(workspace)


def normalize_candidate_record(value: Any) -> dict[str, Any]:
    proposal = normalize_proposal(value)
    return {
        "candidateId": coerce_text(proposal.get("proposalId")),
        "candidateClass": coerce_text(proposal.get("proposalClass")),
        "summary": coerce_text(proposal.get("summary")),
        "status": coerce_text(proposal.get("status")),
        "authorityClass": "proposal_only" if coerce_text(proposal.get("proposalClass")) in PROPOSAL_ONLY_CLASSES else "auto_commit",
        "originClass": "operator",
        "visibilityClass": "operator_visible",
        "originRef": "",
    }


def candidate_path(workspace: pathlib.Path, candidate_id: str) -> pathlib.Path:
    return workspace / LEARNING_V2_PROPOSALS_REL / f"{coerce_text(candidate_id)}.json"


def candidate_is_superseded_by_repaired_truth(workspace: pathlib.Path, candidate: dict[str, Any] | None) -> bool:
    return False


def infer_candidate_class(item: Any) -> str:
    payload = item if isinstance(item, dict) else {}
    domain = _infer_domain_from_legacy_payload(payload)
    return {
        "self_shape": "self_shape_state_update",
        "procedural_routine": "procedural_routine_update",
        "routing": "routing_review",
        "consult": "consult_review",
        "execution": "execution_review",
    }.get(domain, "review_only")


def increment_canary_observation(workspace: pathlib.Path, *args: Any, **kwargs: Any) -> dict[str, Any]:
    return {"status": "SKIP", "reason": LEGACY_DEPRECATED_REASON, "replacementCommand": "11d-eval"}


def mutation_imperative_patterns(workspace: pathlib.Path) -> list[str]:
    return []


def mutation_subject_markers(workspace: pathlib.Path) -> list[str]:
    return []


def load_opportunity_compaction_state(workspace: pathlib.Path) -> dict[str, Any]:
    return {}


def load_candidate_compaction_state(workspace: pathlib.Path) -> dict[str, Any]:
    return {}


def build_opportunity_rollup_state(workspace: pathlib.Path) -> dict[str, Any]:
    return {}


def write_opportunity_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    return {}


def normalize_opportunity_record(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "opportunityId": coerce_text(payload.get("opportunityId")),
        "summary": normalize_preview(payload.get("summary"), 220),
        "rawPromptPreview": normalize_preview(payload.get("rawPromptPreview"), 220),
        "sourceRef": coerce_text(payload.get("sourceRef")),
        "status": coerce_text(payload.get("status")) or "open",
    }


def opportunity_record_match_key(item: dict[str, Any] | None) -> str:
    payload = item if isinstance(item, dict) else {}
    return "|".join(
        [
            coerce_text(payload.get("opportunityId")),
            coerce_text(payload.get("sourceRef")),
            coerce_text(payload.get("rawPromptPreview")),
        ]
    ).strip("|")


def latest_canonical_opportunity_records(workspace: pathlib.Path, *, include_synthetic: bool = False) -> dict[str, Any]:
    return {"rows": [], "latestByKey": {}, "latestRecords": [], "latestOpenRecords": [], "latestResolvedRecords": []}


def normalize_census_group(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return payload


def load_ledger_census_state(workspace: pathlib.Path) -> dict[str, Any]:
    return {}


def normalize_ledger_census_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return payload


def write_ledger_census_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    return payload if isinstance(payload, dict) else {}


def append_ledger_census_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    return payload if isinstance(payload, dict) else {}


def resolve_matching_opportunities(workspace: pathlib.Path, *args: Any, **kwargs: Any) -> dict[str, Any]:
    return {"status": "PASS", "resolvedRecords": [], "updatedCandidates": []}


def supersede_candidates_for_prompt(
    workspace: pathlib.Path,
    prompt: str = "",
    candidate_classes: list[str] | tuple[str, ...] | None = None,
    *,
    source_ref: str = "",
    **kwargs: Any,
) -> dict[str, Any]:
    return {"status": "PASS", "updatedCandidates": []}


def compact_opportunity_history(workspace: pathlib.Path) -> dict[str, Any]:
    return {"status": "FAIL", "reason": LEGACY_DEPRECATED_REASON, "replacementCommand": "11d-review"}


def compact_candidate_history(workspace: pathlib.Path) -> dict[str, Any]:
    return {"status": "FAIL", "reason": LEGACY_DEPRECATED_REASON, "replacementCommand": "11d-review"}
