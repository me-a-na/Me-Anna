#!/usr/bin/env python3
"""Controller-owned self-routing and self-unification helpers for ME-ANNA."""

from __future__ import annotations

import json
import hashlib
import pathlib
import re
import uuid
from datetime import datetime, timezone
from typing import Any


ORGAN_ATTENTION_PROFILE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "organ-attention-profile.json"
ACTIVE_SELF_WORKSPACE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "active-self-workspace.json"
SELF_DELTA_BUS_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "self-delta-bus-state.json"
SELF_DELTA_BUS_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "self-delta-bus-events.jsonl"
SELF_FINDINGS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "self-findings.jsonl"
SELF_DELIBERATIONS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "self-deliberations.jsonl"
SELF_ROUTING_SHADOW_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "self-routing-shadow-state.json"
NOTICE_INTENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "notice-intents.jsonl"
FOREGROUND_FOCUS_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "foreground-focus-state.json"

ORGAN_ATTENTION_CLASSES = (
    "foreground_speaker",
    "reflective_deliberator",
    "deliberative_input",
    "symptom_only",
    "autonomic_silent",
)
FINDING_SALIENCE_CLASSES = ("low", "medium", "urgent")
INTERRUPT_DECISIONS = ("absorb_silent", "queue_after_turn", "interrupt_now")
SELF_ROUTING_FAMILIES = (
    "self_proposal_continuation",
    "self_runtime_introspection",
    "self_update_awareness",
    "same_self_followup",
    "route_inherit",
)
THINKING_ORGAN_CLASSES = {
    "cognitive_lane",
    "reflective_lane",
    "identity_core",
    "meaning_layer",
    "planner",
    "supervisory_layer",
    "cognitive_router",
}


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
    for item in values:
        text = coerce_text(item)
        if text and text not in out:
            out.append(text)
        if len(out) >= max_items:
            break
    return out


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def write_json_file(path: pathlib.Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def read_jsonl(path: pathlib.Path, *, limit: int = 0) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            try:
                parsed = json.loads(line)
            except Exception:
                continue
            if isinstance(parsed, dict):
                rows.append(parsed)
    if limit > 0:
        return rows[-limit:]
    return rows


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def stable_id(prefix: str, *parts: Any) -> str:
    raw = "|".join(coerce_text(part) for part in parts if coerce_text(part))
    digest = hashlib.sha1(raw.encode("utf-8", errors="replace")).hexdigest()[:12]
    return f"{prefix}-{digest}"


def strip_transport_residue_preview(text: Any) -> str:
    normalized = coerce_text(text).strip()
    if not normalized:
        return ""
    if normalized.lower().startswith("a new session was started via /new or /reset."):
        return ""
    metadata_block_patterns = [
        r"^Conversation info \(untrusted metadata\):\s*```json\s*\{.*?\}\s*```\s*",
        r"^Conversation info \(untrusted metadata\):\s*json\s*\{.*?\}\s*",
        r"^Sender \(untrusted metadata\):\s*```json\s*\{.*?\}\s*```\s*",
        r"^Sender \(untrusted metadata\):\s*json\s*\{.*?\}\s*",
    ]
    changed = True
    while changed:
        changed = False
        for pattern in metadata_block_patterns:
            updated = re.sub(pattern, "", normalized, flags=re.IGNORECASE | re.DOTALL).strip()
            if updated != normalized:
                normalized = updated
                changed = True
        envelope_matches = list(re.finditer(r"\[[A-Za-z]{3}\s+\d{4}-\d{2}-\d{2}[^\]]*\]\s*", normalized))
        if envelope_matches and normalized.lower().startswith("sender (untrusted metadata):"):
            normalized = normalized[envelope_matches[-1].start():].strip()
            changed = True
    return normalized


def awareness_eval_prompt_primary_text(prompt_text: Any) -> str:
    normalized = coerce_text(prompt_text).strip()
    if not normalized:
        return ""
    normalized = re.sub(r"^\[[^\]]+\]\s*", "", normalized).strip()
    lowered = normalized.lower()
    marker = "neutral restatement:"
    marker_index = lowered.find(marker)
    if marker_index >= 0:
        normalized = normalized[:marker_index].strip()
    return normalized


def strip_reply_context_residue(text: Any) -> str:
    normalized = coerce_text(text).strip()
    if not normalized:
        return ""
    reply_context_patterns = [
        r"^Replied message \(untrusted, for context\):\s*```json\s*\{.*?\}\s*```\s*",
        r"^Replied message \(untrusted, for context\):\s*json\s*\{.*?\}\s*",
        r"^Replied message body \(untrusted, for context\):\s*```(?:text)?\s*.*?```\s*",
        r"^Replied message body \(untrusted, for context\):\s*.*?(?:\n{2,}|\Z)",
    ]
    changed = True
    while changed:
        changed = False
        for pattern in reply_context_patterns:
            updated = re.sub(pattern, "", normalized, flags=re.IGNORECASE | re.DOTALL).strip()
            if updated != normalized:
                normalized = updated
                changed = True
    return normalized


def ordinary_turn_prompt_text(prompt_text: Any) -> str:
    stripped = strip_transport_residue_preview(prompt_text)
    stripped = strip_reply_context_residue(stripped or prompt_text)
    primary = awareness_eval_prompt_primary_text(stripped)
    return coerce_text(primary or stripped).strip()


def default_organ_attention_profile() -> dict[str, Any]:
    return {
        "kind": "me_anna_organ_attention_profile_v1",
        "available": False,
        "items": [],
        "counts": {},
        "summary": "",
        "statePath": str(ORGAN_ATTENTION_PROFILE_REL).replace("\\", "/"),
        "lastUpdatedAt": "",
    }


def normalize_organ_attention_profile(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    counts = payload.get("counts") if isinstance(payload.get("counts"), dict) else {}
    return {
        "kind": "me_anna_organ_attention_profile_v1",
        "available": bool(payload.get("available")),
        "items": payload.get("items") if isinstance(payload.get("items"), list) else [],
        "counts": {
            key: max(0, int(counts.get(key) or 0))
            for key in ORGAN_ATTENTION_CLASSES
            if max(0, int(counts.get(key) or 0)) or key in counts
        },
        "summary": normalize_preview(payload.get("summary"), 220),
        "statePath": coerce_text(payload.get("statePath")) or str(ORGAN_ATTENTION_PROFILE_REL).replace("\\", "/"),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def organ_attention_class_for_item(organ: dict[str, Any]) -> str:
    organ_id = coerce_text(organ.get("organId")).lower()
    organ_class = coerce_text(organ.get("organClass")).lower()
    role = coerce_text(organ.get("role")).lower()
    implementation_kind = coerce_text(organ.get("implementationKind")).lower()

    if organ_id == "main_lane":
        return "foreground_speaker"
    if organ_class == "reflective_lane" or "backvoice" in organ_id:
        return "reflective_deliberator"
    if any(token in organ_id for token in ("blink", "wake", "posture", "metabolism", "sensor")):
        return "symptom_only"
    if any(
        token in organ_id
        for token in (
            "gateway",
            "worker",
            "daemon",
            "supervisor",
            "delivery",
            "interrupt_channel",
            "temporal",
            "body_loop",
            "restart",
            "snapshotter",
        )
    ):
        return "autonomic_silent"
    if organ_class in {"identity_core", "meaning_layer", "planner", "supervisory_layer", "memory_control", "memory_store", "cognitive_router"}:
        return "deliberative_input"
    if "execution authority" in role or implementation_kind.endswith("_gateway"):
        return "autonomic_silent"
    return "deliberative_input"


def build_organ_attention_profile(
    organism_identity: dict[str, Any] | None,
    self_topology: dict[str, Any] | None,
) -> dict[str, Any]:
    identity = organism_identity if isinstance(organism_identity, dict) else {}
    topology = self_topology if isinstance(self_topology, dict) else {}
    organs = topology.get("organs") if isinstance(topology.get("organs"), list) else []
    items: list[dict[str, Any]] = []
    counts = {key: 0 for key in ORGAN_ATTENTION_CLASSES}
    for organ in organs:
        if not isinstance(organ, dict):
            continue
        attention_class = organ_attention_class_for_item(organ)
        counts[attention_class] += 1
        items.append(
            {
                "organId": coerce_text(organ.get("organId")),
                "name": coerce_text(organ.get("name")),
                "organClass": coerce_text(organ.get("organClass")),
                "currentState": coerce_text(organ.get("currentState")),
                "health": coerce_text(organ.get("health")),
                "role": normalize_preview(organ.get("role"), 180),
                "attentionClass": attention_class,
            }
        )
    summary_bits = [
        f"{key.replace('_', ' ')}={counts[key]}"
        for key in ORGAN_ATTENTION_CLASSES
        if counts.get(key)
    ]
    same_self_status = coerce_text(identity.get("sameSelfStatus")) or "unknown"
    summary = normalize_preview(
        " ".join(
            [
                f"Organ attention profile mapped {len(items)} organ(s) while same-self remains {same_self_status}.",
                ("Attention counts: " + ", ".join(summary_bits) + ".") if summary_bits else "",
            ]
        ).strip(),
        220,
    )
    return normalize_organ_attention_profile(
        {
            "available": True,
            "items": items,
            "counts": counts,
            "summary": summary,
            "lastUpdatedAt": now_iso(),
        }
    )


def default_foreground_focus_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_foreground_focus_state_v1",
        "available": False,
        "policy": "salience_gated",
        "currentFocusClass": "",
        "currentFocusObject": {},
        "currentTurnId": "",
        "currentTurnAnchor": "",
        "activeReferentId": "",
        "activeReferentLabel": "",
        "activeReferentClass": "",
        "activeReferentSource": "",
        "activeReferentKind": "",
        "activeReferentOriginLane": "",
        "activeReferentOriginTurnId": "",
        "activeReferentOriginObjectId": "",
        "activeReferentConfidence": 0.0,
        "activeReferentLastRefreshAt": "",
        "carryUntil": "",
        "linkedBoundaryIds": [],
        "linkedProposalIds": [],
        "linkedFindingIds": [],
        "handoffPolicy": "",
        "overrideRules": [],
        "activeBlockingCommitments": [],
        "queuedFindingIds": [],
        "interruptionBudget": {
            "policy": "salience_gated",
            "allowUrgentInterrupts": True,
            "queueMediumAfterTurn": True,
            "absorbLowSilently": True,
        },
        "summary": "",
        "statePath": str(FOREGROUND_FOCUS_STATE_REL).replace("\\", "/"),
        "lastUpdatedAt": "",
    }


def normalize_foreground_focus_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    interruption_budget = payload.get("interruptionBudget") if isinstance(payload.get("interruptionBudget"), dict) else {}
    return {
        "kind": "me_anna_foreground_focus_state_v1",
        "available": bool(payload.get("available")),
        "policy": coerce_text(payload.get("policy")) or "salience_gated",
        "currentFocusClass": coerce_text(payload.get("currentFocusClass")),
        "currentFocusObject": payload.get("currentFocusObject") if isinstance(payload.get("currentFocusObject"), dict) else {},
        "currentTurnId": coerce_text(payload.get("currentTurnId")),
        "currentTurnAnchor": normalize_preview(payload.get("currentTurnAnchor"), 220),
        "activeReferentId": coerce_text(payload.get("activeReferentId")),
        "activeReferentLabel": normalize_preview(payload.get("activeReferentLabel"), 220),
        "activeReferentClass": coerce_text(payload.get("activeReferentClass")),
        "activeReferentSource": coerce_text(payload.get("activeReferentSource")),
        "activeReferentKind": coerce_text(payload.get("activeReferentKind")),
        "activeReferentOriginLane": coerce_text(payload.get("activeReferentOriginLane")),
        "activeReferentOriginTurnId": coerce_text(payload.get("activeReferentOriginTurnId")),
        "activeReferentOriginObjectId": coerce_text(payload.get("activeReferentOriginObjectId")),
        "activeReferentConfidence": max(0.0, min(1.0, float(payload.get("activeReferentConfidence") or 0.0))),
        "activeReferentLastRefreshAt": coerce_text(payload.get("activeReferentLastRefreshAt")),
        "carryUntil": coerce_text(payload.get("carryUntil")),
        "linkedBoundaryIds": dedupe_strings(payload.get("linkedBoundaryIds"), max_items=8),
        "linkedProposalIds": dedupe_strings(payload.get("linkedProposalIds"), max_items=8),
        "linkedFindingIds": dedupe_strings(payload.get("linkedFindingIds"), max_items=8),
        "handoffPolicy": coerce_text(payload.get("handoffPolicy")),
        "overrideRules": dedupe_strings(payload.get("overrideRules"), max_items=8),
        "activeBlockingCommitments": dedupe_strings(payload.get("activeBlockingCommitments"), max_items=8),
        "queuedFindingIds": dedupe_strings(payload.get("queuedFindingIds"), max_items=12),
        "interruptionBudget": {
            "policy": coerce_text(interruption_budget.get("policy")) or "salience_gated",
            "allowUrgentInterrupts": bool(interruption_budget.get("allowUrgentInterrupts", True)),
            "queueMediumAfterTurn": bool(interruption_budget.get("queueMediumAfterTurn", True)),
            "absorbLowSilently": bool(interruption_budget.get("absorbLowSilently", True)),
        },
        "summary": normalize_preview(payload.get("summary"), 220),
        "statePath": coerce_text(payload.get("statePath")) or str(FOREGROUND_FOCUS_STATE_REL).replace("\\", "/"),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def build_foreground_focus_state(
    latest_turn: dict[str, Any] | None,
    self_model: dict[str, Any] | None,
    recent_findings: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    latest = latest_turn if isinstance(latest_turn, dict) else {}
    model = self_model if isinstance(self_model, dict) else {}
    findings = recent_findings if isinstance(recent_findings, list) else []
    current_turn_id = coerce_text(latest.get("turnId"))
    current_focus_object = {
        "promptPreview": normalize_preview(latest.get("promptPreview"), 220),
        "nextAction": normalize_preview(latest.get("nextAction"), 180),
    }
    active_blocking_commitments = dedupe_strings(model.get("currentPriorities"), max_items=6)
    queued_findings = [
        coerce_text(item.get("findingId"))
        for item in findings
        if isinstance(item, dict) and coerce_text(item.get("interruptDecision")) == "queue_after_turn"
    ]
    summary = normalize_preview(
        " ".join(
            [
                (
                    f"Foreground focus is the current operator turn: {coerce_text(current_focus_object.get('promptPreview'))}."
                    if current_turn_id
                    else "No active foreground turn is pinned right now."
                ),
                (
                    f"{len(queued_findings)} finding(s) are queued for after-turn review."
                    if queued_findings
                    else "No queued findings are waiting for after-turn review."
                ),
            ]
        ).strip(),
        220,
    )
    return normalize_foreground_focus_state(
        {
            "available": True,
            "policy": "salience_gated",
            "currentFocusClass": "operator_turn" if current_turn_id else "no_active_turn",
            "currentFocusObject": current_focus_object,
            "currentTurnId": current_turn_id,
            "currentTurnAnchor": coerce_text(current_focus_object.get("promptPreview")),
            "activeReferentId": "",
            "activeReferentLabel": "",
            "activeReferentClass": "",
            "activeReferentSource": "",
            "activeReferentKind": "",
            "activeReferentOriginLane": "",
            "activeReferentOriginTurnId": "",
            "activeReferentOriginObjectId": "",
            "activeReferentConfidence": 0.0,
            "activeReferentLastRefreshAt": "",
            "carryUntil": "",
            "linkedBoundaryIds": [],
            "linkedProposalIds": [],
            "linkedFindingIds": [],
            "handoffPolicy": "follow_until_resolved_or_replaced",
            "overrideRules": [],
            "activeBlockingCommitments": active_blocking_commitments,
            "queuedFindingIds": queued_findings,
            "summary": summary,
            "lastUpdatedAt": now_iso(),
        }
    )


def default_active_self_workspace() -> dict[str, Any]:
    return {
        "kind": "me_anna_active_self_workspace_v1",
        "available": False,
        "identitySummary": "",
        "sameSelfStatus": "",
        "currentForegroundFocus": {},
        "missionRole": "",
        "missionSummary": "",
        "salienceSummary": "",
        "proposalFrontier": [],
        "proposalFrontierSummary": "",
        "selfFacts": [],
        "selfFactsSummary": "",
        "authorityProfile": {},
        "authoritySummary": "",
        "recentSelfDeltas": [],
        "recentSelfDeltasSummary": "",
        "recentFindings": [],
        "recentFindingsSummary": "",
        "recentSelfDeliberations": [],
        "recentSelfDeliberationsSummary": "",
        "subjectiveSummary": "",
        "reentrySummary": "",
        "topologySummary": "",
        "organAttentionSummary": "",
        "operatorReciprocitySummary": "",
        "elevenDSummary": "",
        "elevenDOpenGroups": [],
        "elevenDOpenGroupsSummary": "",
        "stopBoundarySummary": "",
        "currentTurnAnchor": "",
        "summary": "",
        "statePath": str(ACTIVE_SELF_WORKSPACE_REL).replace("\\", "/"),
        "lastUpdatedAt": "",
    }


def normalize_active_self_workspace(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "kind": "me_anna_active_self_workspace_v1",
        "available": bool(payload.get("available")),
        "identitySummary": normalize_preview(payload.get("identitySummary"), 220),
        "sameSelfStatus": coerce_text(payload.get("sameSelfStatus")),
        "currentForegroundFocus": payload.get("currentForegroundFocus") if isinstance(payload.get("currentForegroundFocus"), dict) else {},
        "missionRole": coerce_text(payload.get("missionRole")),
        "missionSummary": normalize_preview(payload.get("missionSummary"), 220),
        "salienceSummary": normalize_preview(payload.get("salienceSummary"), 220),
        "proposalFrontier": payload.get("proposalFrontier") if isinstance(payload.get("proposalFrontier"), list) else [],
        "proposalFrontierSummary": normalize_preview(payload.get("proposalFrontierSummary"), 220),
        "selfFacts": payload.get("selfFacts") if isinstance(payload.get("selfFacts"), list) else [],
        "selfFactsSummary": normalize_preview(payload.get("selfFactsSummary"), 220),
        "authorityProfile": payload.get("authorityProfile") if isinstance(payload.get("authorityProfile"), dict) else {},
        "authoritySummary": normalize_preview(payload.get("authoritySummary"), 220),
        "recentSelfDeltas": payload.get("recentSelfDeltas") if isinstance(payload.get("recentSelfDeltas"), list) else [],
        "recentSelfDeltasSummary": normalize_preview(payload.get("recentSelfDeltasSummary"), 220),
        "recentFindings": payload.get("recentFindings") if isinstance(payload.get("recentFindings"), list) else [],
        "recentFindingsSummary": normalize_preview(payload.get("recentFindingsSummary"), 220),
        "recentSelfDeliberations": payload.get("recentSelfDeliberations") if isinstance(payload.get("recentSelfDeliberations"), list) else [],
        "recentSelfDeliberationsSummary": normalize_preview(payload.get("recentSelfDeliberationsSummary"), 220),
        "subjectiveSummary": normalize_preview(payload.get("subjectiveSummary"), 220),
        "reentrySummary": normalize_preview(payload.get("reentrySummary"), 220),
        "topologySummary": normalize_preview(payload.get("topologySummary"), 220),
        "organAttentionSummary": normalize_preview(payload.get("organAttentionSummary"), 220),
        "operatorReciprocitySummary": normalize_preview(payload.get("operatorReciprocitySummary"), 220),
        "elevenDSummary": normalize_preview(payload.get("elevenDSummary"), 220),
        "elevenDOpenGroups": payload.get("elevenDOpenGroups") if isinstance(payload.get("elevenDOpenGroups"), list) else [],
        "elevenDOpenGroupsSummary": normalize_preview(payload.get("elevenDOpenGroupsSummary"), 220),
        "stopBoundarySummary": normalize_preview(payload.get("stopBoundarySummary"), 220),
        "currentTurnAnchor": normalize_preview(payload.get("currentTurnAnchor"), 220),
        "summary": normalize_preview(payload.get("summary"), 220),
        "statePath": coerce_text(payload.get("statePath")) or str(ACTIVE_SELF_WORKSPACE_REL).replace("\\", "/"),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def build_active_self_workspace(
    runtime: dict[str, Any] | None,
    organ_attention_profile: dict[str, Any] | None,
    foreground_focus_state: dict[str, Any] | None,
    recent_findings: list[dict[str, Any]] | None,
    *,
    recent_self_deltas: list[dict[str, Any]] | None = None,
    recent_self_deliberations: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    state = runtime if isinstance(runtime, dict) else {}
    self_model = state.get("selfModel") if isinstance(state.get("selfModel"), dict) else {}
    mission = state.get("missionArbitrationState") if isinstance(state.get("missionArbitrationState"), dict) else {}
    subjective = state.get("subjectiveState") if isinstance(state.get("subjectiveState"), dict) else {}
    capability_gap_queue = state.get("capabilityGapQueue") if isinstance(state.get("capabilityGapQueue"), dict) else {}
    organism_identity = state.get("organismIdentityState") if isinstance(state.get("organismIdentityState"), dict) else {}
    learning_summary = coerce_text(state.get("learningSummary"))
    ledger_census_open_groups = state.get("ledgerCensusOpenGroups") if isinstance(state.get("ledgerCensusOpenGroups"), list) else []
    ledger_census_open_groups_summary = coerce_text(state.get("ledgerCensusOpenGroupsSummary"))
    active_learning_candidate = state.get("activeLearningCandidate") if isinstance(state.get("activeLearningCandidate"), dict) else {}
    findings = recent_findings if isinstance(recent_findings, list) else []
    deltas = (
        recent_self_deltas
        if isinstance(recent_self_deltas, list)
        else (((state.get("selfDeltaBusState") or {}) if isinstance(state.get("selfDeltaBusState"), dict) else {}).get("recentDeltas"))
        if isinstance((((state.get("selfDeltaBusState") or {}) if isinstance(state.get("selfDeltaBusState"), dict) else {}).get("recentDeltas")), list)
        else []
    )
    deliberations = recent_self_deliberations if isinstance(recent_self_deliberations, list) else []
    organ_attention = organ_attention_profile if isinstance(organ_attention_profile, dict) else {}
    focus_state = foreground_focus_state if isinstance(foreground_focus_state, dict) else {}
    entries = capability_gap_queue.get("entries") if isinstance(capability_gap_queue.get("entries"), list) else []
    proposal_frontier: list[dict[str, Any]] = []
    for item in entries[:3]:
        if not isinstance(item, dict):
            continue
        proposal_frontier.append(
            {
                "gapId": coerce_text(item.get("gapId")),
                "title": coerce_text(item.get("title")),
                "summary": normalize_preview(item.get("summary"), 180),
                "approvalBoundary": normalize_preview(item.get("approvalBoundary"), 180),
                "proposalInstanceId": coerce_text(item.get("proposalInstanceId")),
            }
        )
    recent_finding_summaries = [
        {
            "findingId": coerce_text(item.get("findingId")),
            "summary": normalize_preview(item.get("summary"), 180),
            "salienceClass": coerce_text(item.get("salienceClass")),
            "interruptDecision": coerce_text(item.get("interruptDecision")),
        }
        for item in findings[:4]
        if isinstance(item, dict)
    ]
    recent_delta_summaries = [
        {
            "deltaId": coerce_text(item.get("deltaId")),
            "deltaClass": coerce_text(item.get("deltaClass")),
            "sourceClass": coerce_text(item.get("sourceClass")),
            "summary": normalize_preview(item.get("summary"), 180),
            "salienceClass": coerce_text(item.get("salienceClass")),
            "affectedArea": coerce_text(item.get("affectedArea")),
            "suggestedConsequence": coerce_text(item.get("suggestedConsequence")),
        }
        for item in deltas[:4]
        if isinstance(item, dict)
    ]
    recent_deliberation_summaries = [
        {
            "deliberationId": coerce_text(item.get("deliberationId")),
            "decisionClass": coerce_text(item.get("decisionClass")),
            "summary": normalize_preview(item.get("adviceSummary") or item.get("summary"), 180),
            "nextAction": normalize_preview(item.get("nextAction"), 180),
        }
        for item in deliberations[:4]
        if isinstance(item, dict)
    ]
    stop_boundary_bits = [
        coerce_text(self_model.get("constraintSummary")),
        normalize_preview(((proposal_frontier[0] or {}) if proposal_frontier else {}).get("approvalBoundary"), 180),
        coerce_text(mission.get("operationalConstraintSummary")),
    ]
    stop_boundary_summary = normalize_preview(" / ".join([item for item in stop_boundary_bits if item]), 220)
    self_facts = build_self_facts(state, organism_identity, proposal_frontier)
    authority_profile = build_authority_profile(state, proposal_frontier)
    summary = normalize_preview(
        " ".join(
            [
                f"ME-ANNA active self workspace is anchored in {coerce_text(organism_identity.get('sameSelfStatus')) or 'unknown'} same-self continuity.",
                (
                    f"Foreground focus: {coerce_text(((focus_state.get('currentFocusObject') or {}) if isinstance(focus_state.get('currentFocusObject'), dict) else {}).get('promptPreview'))}."
                    if coerce_text(focus_state.get("currentTurnId"))
                    else "No active foreground turn is pinned."
                ),
                (
                    f"Top live proposal frontier: {coerce_text((proposal_frontier[0] or {}).get('title'))}."
                    if proposal_frontier
                    else "No live proposal frontier is currently active."
                ),
            ]
        ).strip(),
        220,
    )
    return normalize_active_self_workspace(
        {
            "available": True,
            "identitySummary": coerce_text(self_model.get("identitySummary")) or coerce_text(organism_identity.get("summary")),
            "sameSelfStatus": coerce_text(organism_identity.get("sameSelfStatus")),
            "currentForegroundFocus": focus_state.get("currentFocusObject") if isinstance(focus_state.get("currentFocusObject"), dict) else {},
            "missionRole": coerce_text(mission.get("activeMissionRole")),
            "missionSummary": coerce_text(mission.get("missionDoctrineSummary")) or coerce_text(mission.get("summary")),
            "salienceSummary": normalize_preview(
                " / ".join(
                    [
                        coerce_text((item or {}).get("summary"))
                        for item in list(mission.get("salienceStack") or [])[:3]
                        if isinstance(item, dict)
                    ]
                ),
                220,
            ),
            "proposalFrontier": proposal_frontier,
            "proposalFrontierSummary": normalize_preview(
                " / ".join([coerce_text(item.get("title")) or coerce_text(item.get("summary")) for item in proposal_frontier]),
                220,
            ),
            "selfFacts": self_facts,
            "selfFactsSummary": normalize_preview(
                " / ".join([coerce_text(item.get("summary")) for item in self_facts[:6] if isinstance(item, dict)]),
                220,
            ),
            "authorityProfile": authority_profile,
            "authoritySummary": normalize_preview(coerce_text(authority_profile.get("summary")), 220),
            "recentSelfDeltas": recent_delta_summaries,
            "recentSelfDeltasSummary": normalize_preview(
                " / ".join([coerce_text(item.get("summary")) for item in recent_delta_summaries]),
                220,
            ),
            "recentFindings": recent_finding_summaries,
            "recentFindingsSummary": normalize_preview(
                " / ".join([coerce_text(item.get("summary")) for item in recent_finding_summaries]),
                220,
            ),
            "recentSelfDeliberations": recent_deliberation_summaries,
            "recentSelfDeliberationsSummary": normalize_preview(
                " / ".join([coerce_text(item.get("summary")) for item in recent_deliberation_summaries]),
                220,
            ),
            "subjectiveSummary": coerce_text(subjective.get("summary")) or coerce_text(self_model.get("subjectiveStateSummary")),
            "reentrySummary": coerce_text(((subjective.get("reentryState") or {}) if isinstance(subjective.get("reentryState"), dict) else {}).get("summary")) or coerce_text(self_model.get("reentrySummary")),
            "topologySummary": coerce_text(((state.get("selfTopology") or {}) if isinstance(state.get("selfTopology"), dict) else {}).get("explicitSelfFactsSummary"))
            or coerce_text(((state.get("selfTopology") or {}) if isinstance(state.get("selfTopology"), dict) else {}).get("summary"))
            or coerce_text(self_model.get("implementationSummary")),
            "organAttentionSummary": coerce_text(organ_attention.get("summary")),
            "operatorReciprocitySummary": coerce_text(self_model.get("operatorWaitSummary")) or coerce_text(self_model.get("operatorRelationshipSummary")),
            "elevenDSummary": normalize_preview(
                " / ".join(
                    [
                        learning_summary,
                        coerce_text(active_learning_candidate.get("summary")),
                    ]
                ),
                220,
            ),
            "elevenDOpenGroups": ledger_census_open_groups[:8],
            "elevenDOpenGroupsSummary": normalize_preview(ledger_census_open_groups_summary, 220),
            "stopBoundarySummary": stop_boundary_summary,
            "currentTurnAnchor": coerce_text(((focus_state.get("currentFocusObject") or {}) if isinstance(focus_state.get("currentFocusObject"), dict) else {}).get("promptPreview")),
            "summary": summary,
            "lastUpdatedAt": now_iso(),
        }
    )


def classify_finding_salience(delta_class: str, source_class: str, summary: str) -> str:
    lowered_summary = coerce_text(summary).lower()
    lowered_delta = coerce_text(delta_class).lower()
    lowered_source = coerce_text(source_class).lower()
    if any(token in lowered_summary for token in ("violation", "continuity", "unsafe", "contradiction", "critical", "owner lease")):
        return "urgent"
    if lowered_delta in {"regression_detected", "repair_verified", "summary_contradiction", "proof_posture_change"}:
        return "medium"
    if lowered_source.startswith("11d") or lowered_delta in {"learning_notice", "runtime_topology_change", "capability_delta"}:
        return "medium"
    return "low"


def affected_area_for_delta(delta_class: str, source_class: str, summary: str) -> str:
    lowered_delta = coerce_text(delta_class).lower()
    lowered_source = coerce_text(source_class).lower()
    lowered_summary = coerce_text(summary).lower()
    if "mission" in lowered_source or "mission" in lowered_delta:
        return "mission_role"
    if "topology" in lowered_source or "organ" in lowered_delta:
        return "self_topology"
    if "11d" in lowered_source or lowered_delta in {"learning_notice", "repair_verified", "regression_detected"}:
        return "self_runtime_learning"
    if any(token in lowered_delta for token in ("wake", "blink", "posture", "metabolism", "sensor")):
        return "body_runtime"
    if "temporal" in lowered_source or "temporal" in lowered_delta:
        return "temporal_commitments"
    if "coherence" in lowered_delta or "contradiction" in lowered_summary:
        return "coherence"
    if "proof" in lowered_delta or "truth" in lowered_source:
        return "proof_posture"
    return "self_runtime"


def suggested_consequence_for_delta(delta_class: str, source_class: str, summary: str) -> str:
    salience = classify_finding_salience(delta_class, source_class, summary)
    if salience == "urgent":
        return "interrupt_and_deliberate"
    if salience == "medium":
        return "queue_for_deliberation"
    return "absorb_or_defer"


def normalize_self_delta_entry(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    salience_class = coerce_text(payload.get("salienceClass")).lower()
    if salience_class not in FINDING_SALIENCE_CLASSES:
        salience_class = classify_finding_salience(
            coerce_text(payload.get("deltaClass")),
            coerce_text(payload.get("sourceClass")),
            coerce_text(payload.get("summary")),
        )
    confidence = max(0.0, min(1.0, float(payload.get("confidence") or 0.0)))
    if confidence <= 0.0:
        confidence = 0.84 if salience_class == "urgent" else 0.72 if salience_class == "medium" else 0.58
    return {
        "deltaId": coerce_text(payload.get("deltaId")) or f"delta-{uuid.uuid4().hex[:12]}",
        "sourceClass": coerce_text(payload.get("sourceClass")),
        "sourceRef": coerce_text(payload.get("sourceRef")),
        "deltaClass": coerce_text(payload.get("deltaClass")),
        "summary": normalize_preview(payload.get("summary"), 220),
        "salienceClass": salience_class,
        "confidence": confidence,
        "affectedArea": coerce_text(payload.get("affectedArea"))
        or affected_area_for_delta(
            coerce_text(payload.get("deltaClass")),
            coerce_text(payload.get("sourceClass")),
            coerce_text(payload.get("summary")),
        ),
        "suggestedConsequence": coerce_text(payload.get("suggestedConsequence"))
        or suggested_consequence_for_delta(
            coerce_text(payload.get("deltaClass")),
            coerce_text(payload.get("sourceClass")),
            coerce_text(payload.get("summary")),
        ),
        "truthRefs": dedupe_strings(payload.get("truthRefs") or payload.get("evidencePaths"), max_items=12),
        "originClass": coerce_text(payload.get("originClass")) or "operator",
        "visibilityClass": coerce_text(payload.get("visibilityClass")) or "operator_visible",
        "createdAt": coerce_text(payload.get("createdAt")) or now_iso(),
    }


def default_self_delta_bus_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_self_delta_bus_state_v1",
        "available": False,
        "recentDeltas": [],
        "summary": "",
        "statePath": str(SELF_DELTA_BUS_STATE_REL).replace("\\", "/"),
        "eventsPath": str(SELF_DELTA_BUS_EVENTS_REL).replace("\\", "/"),
        "lastUpdatedAt": "",
    }


def normalize_self_delta_bus_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    recent = payload.get("recentDeltas") if isinstance(payload.get("recentDeltas"), list) else []
    return {
        "kind": "me_anna_self_delta_bus_state_v1",
        "available": bool(payload.get("available")),
        "recentDeltas": [
            normalize_self_delta_entry(item)
            for item in recent[:12]
            if isinstance(item, dict)
        ],
        "summary": normalize_preview(payload.get("summary"), 220),
        "statePath": coerce_text(payload.get("statePath")) or str(SELF_DELTA_BUS_STATE_REL).replace("\\", "/"),
        "eventsPath": coerce_text(payload.get("eventsPath")) or str(SELF_DELTA_BUS_EVENTS_REL).replace("\\", "/"),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")) or now_iso(),
    }


def interrupt_decision_for_salience(salience_class: str) -> str:
    normalized = coerce_text(salience_class).lower()
    if normalized == "urgent":
        return "interrupt_now"
    if normalized == "medium":
        return "queue_after_turn"
    return "absorb_silent"


def normalize_self_finding(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    salience_class = coerce_text(payload.get("salienceClass")).lower()
    if salience_class not in FINDING_SALIENCE_CLASSES:
        salience_class = "low"
    interrupt_decision = coerce_text(payload.get("interruptDecision")).lower()
    if interrupt_decision not in INTERRUPT_DECISIONS:
        interrupt_decision = interrupt_decision_for_salience(salience_class)
    return {
        "findingId": coerce_text(payload.get("findingId")) or f"finding-{uuid.uuid4().hex[:12]}",
        "sourceClass": coerce_text(payload.get("sourceClass")),
        "sourceRef": coerce_text(payload.get("sourceRef")),
        "deltaClass": coerce_text(payload.get("deltaClass")),
        "summary": normalize_preview(payload.get("summary"), 220),
        "salienceClass": salience_class,
        "interruptDecision": interrupt_decision,
        "confidence": max(0.0, min(1.0, float(payload.get("confidence") or 0.0))),
        "affectedArea": coerce_text(payload.get("affectedArea")),
        "suggestedConsequence": coerce_text(payload.get("suggestedConsequence")),
        "truthRefs": dedupe_strings(payload.get("truthRefs"), max_items=12),
        "organAttentionClass": coerce_text(payload.get("organAttentionClass")) or "deliberative_input",
        "originClass": coerce_text(payload.get("originClass")) or "operator",
        "visibilityClass": coerce_text(payload.get("visibilityClass")) or "operator_visible",
        "createdAt": coerce_text(payload.get("createdAt")) or now_iso(),
    }


def recent_deltas_from_awareness_state(value: Any, *, limit: int = 8) -> list[dict[str, Any]]:
    payload = value if isinstance(value, dict) else {}
    recent = payload.get("recentDeltas") if isinstance(payload.get("recentDeltas"), list) else []
    deltas: list[dict[str, Any]] = []
    for item in recent[: max(1, int(limit))]:
        if not isinstance(item, dict):
            continue
        deltas.append(
            normalize_self_delta_entry(
                {
                    "deltaId": coerce_text(item.get("deltaId")) or f"delta-{uuid.uuid4().hex[:12]}",
                    "sourceClass": coerce_text(item.get("sourceClass")),
                    "sourceRef": coerce_text(item.get("sourceRef")) or coerce_text(item.get("originRef")),
                    "deltaClass": coerce_text(item.get("deltaClass")),
                    "summary": coerce_text(item.get("summary")),
                    "salienceClass": classify_finding_salience(
                        coerce_text(item.get("deltaClass")),
                        coerce_text(item.get("sourceClass")),
                        coerce_text(item.get("summary")),
                    ),
                    "truthRefs": dedupe_strings(item.get("evidencePaths"), max_items=12),
                    "originClass": coerce_text(item.get("originClass")),
                    "visibilityClass": coerce_text(item.get("visibilityClass")),
                    "createdAt": coerce_text(item.get("committedAt")) or coerce_text(item.get("createdAt")),
                }
            )
        )
    return deltas


def recent_findings_from_awareness_state(value: Any, *, limit: int = 6) -> list[dict[str, Any]]:
    return [
        build_self_finding_from_delta(item, {})
        for item in recent_deltas_from_awareness_state(value, limit=limit)
        if isinstance(item, dict)
    ]


def recent_deltas_from_runtime(runtime: dict[str, Any] | None, *, limit: int = 8) -> list[dict[str, Any]]:
    state = runtime if isinstance(runtime, dict) else {}
    out: list[dict[str, Any]] = []

    def add_delta(payload: dict[str, Any]) -> None:
        out.append(normalize_self_delta_entry(payload))

    wake_state = state.get("wakeState") if isinstance(state.get("wakeState"), dict) else {}
    wake_active = max(0, int(wake_state.get("activeCount") or 0))
    if wake_active >= 2:
        add_delta(
            {
                "deltaId": stable_id("wake", wake_state.get("summary"), wake_active),
                "sourceClass": "wake_state",
                "sourceRef": "wake_state",
                "deltaClass": "wake_pressure",
                "summary": coerce_text(wake_state.get("summary")),
                "salienceClass": "medium",
                "affectedArea": "body_runtime",
                "suggestedConsequence": "queue_for_deliberation",
                "truthRefs": ["brain/_state/lifecycle/wake-state.json"],
            }
        )
    posture_state = state.get("postureState") if isinstance(state.get("postureState"), dict) else {}
    posture_summary = coerce_text(posture_state.get("summary"))
    if posture_summary and "reentry" in posture_summary.lower():
        add_delta(
            {
                "deltaId": stable_id("posture", posture_summary),
                "sourceClass": "posture_state",
                "sourceRef": "posture_state",
                "deltaClass": "posture_shift",
                "summary": posture_summary,
                "salienceClass": "medium",
                "affectedArea": "body_runtime",
                "suggestedConsequence": "queue_for_deliberation",
                "truthRefs": ["brain/_state/lifecycle/posture-state.json"],
            }
        )
    metabolism_state = state.get("metabolismState") if isinstance(state.get("metabolismState"), dict) else {}
    metabolism_summary = coerce_text(metabolism_state.get("summary"))
    if metabolism_summary and any(token in metabolism_summary.lower() for token in ("pressure", "conserving", "quiescence")):
        add_delta(
            {
                "deltaId": stable_id("metabolism", metabolism_summary),
                "sourceClass": "metabolism_state",
                "sourceRef": "metabolism_state",
                "deltaClass": "metabolism_shift",
                "summary": metabolism_summary,
                "salienceClass": "low",
                "affectedArea": "body_runtime",
                "suggestedConsequence": "absorb_or_defer",
                "truthRefs": ["brain/_state/lifecycle/metabolism-state.json"],
            }
        )
    sensor_mesh_state = state.get("sensorMeshState") if isinstance(state.get("sensorMeshState"), dict) else {}
    sensor_summary = coerce_text(sensor_mesh_state.get("summary"))
    if sensor_summary and any(token in sensor_summary.lower() for token in ("active wake", "/8 watcher", "healthy")):
        add_delta(
            {
                "deltaId": stable_id("sensor-mesh", sensor_summary),
                "sourceClass": "sensor_mesh",
                "sourceRef": "sensor_mesh",
                "deltaClass": "sensor_mesh_pressure",
                "summary": sensor_summary,
                "salienceClass": "low",
                "affectedArea": "body_runtime",
                "suggestedConsequence": "absorb_or_defer",
                "truthRefs": ["brain/_state/lifecycle/sensor-mesh-state.json"],
            }
        )
    blink_state = state.get("blinkState") if isinstance(state.get("blinkState"), dict) else {}
    blink_summary = coerce_text(blink_state.get("summary"))
    if blink_summary and "pressure changed" in blink_summary.lower():
        add_delta(
            {
                "deltaId": stable_id("blink", blink_summary),
                "sourceClass": "blink_state",
                "sourceRef": "blink_state",
                "deltaClass": "blink_change",
                "summary": blink_summary,
                "salienceClass": "low",
                "affectedArea": "body_runtime",
                "suggestedConsequence": "absorb_or_defer",
                "truthRefs": ["brain/_state/lifecycle/blink-state.json"],
            }
        )
    decision_continuity = state.get("decisionContinuityState") if isinstance(state.get("decisionContinuityState"), dict) else {}
    decision_status = coerce_text(decision_continuity.get("status")).lower()
    decision_summary = coerce_text(decision_continuity.get("summary"))
    if decision_summary and decision_status and decision_status != "stable":
        add_delta(
            {
                "deltaId": stable_id("decision-continuity", decision_status, decision_summary),
                "sourceClass": "decision_continuity",
                "sourceRef": "decision_continuity",
                "deltaClass": "continuity_risk",
                "summary": decision_summary,
                "salienceClass": "urgent",
                "affectedArea": "continuity",
                "suggestedConsequence": "interrupt_and_deliberate",
                "truthRefs": ["brain/_state/lifecycle/decision-continuity-state.json"],
            }
        )
    self_topology = state.get("selfTopology") if isinstance(state.get("selfTopology"), dict) else {}
    for event in list(self_topology.get("recentEvents") or [])[:2]:
        if not isinstance(event, dict):
            continue
        event_type = coerce_text(event.get("eventType"))
        event_summary = coerce_text(event.get("summary"))
        if not event_summary or event_type not in {"organ_registered", "organ_state_changed", "organ_health_changed"}:
            continue
        add_delta(
            {
                "deltaId": stable_id("topology", event.get("organId"), event_type, event_summary),
                "sourceClass": "self_topology",
                "sourceRef": coerce_text(event.get("organId")) or "self_topology",
                "deltaClass": "runtime_topology_change",
                "summary": event_summary,
                "salienceClass": "medium",
                "affectedArea": "self_topology",
                "suggestedConsequence": "queue_for_deliberation",
                "truthRefs": ["brain/_state/lifecycle/self-topology-state.json"],
                "createdAt": coerce_text(event.get("createdAt")),
            }
        )
    coherence_state = state.get("coherence") if isinstance(state.get("coherence"), dict) else {}
    coherence_summary = coerce_text(coherence_state.get("summary"))
    if coherence_summary and any(token in coherence_summary.lower() for token in ("contradiction", "mismatch", "drift")):
        add_delta(
            {
                "deltaId": stable_id("coherence", coherence_summary),
                "sourceClass": "coherence",
                "sourceRef": "coherence",
                "deltaClass": "coherence_contradiction",
                "summary": coherence_summary,
                "salienceClass": "medium",
                "affectedArea": "coherence",
                "suggestedConsequence": "queue_for_deliberation",
                "truthRefs": ["brain/_state/brain.db"],
            }
        )
    truth_contract_state = state.get("truthContractState") if isinstance(state.get("truthContractState"), dict) else {}
    truth_contract_summary = coerce_text(truth_contract_state.get("summary"))
    if truth_contract_summary and any(token in truth_contract_summary.lower() for token in ("violation", "blocked", "pending", "proof")):
        add_delta(
            {
                "deltaId": stable_id("truth-contract", truth_contract_summary),
                "sourceClass": "truth_contract",
                "sourceRef": "truth_contract",
                "deltaClass": "proof_posture_change",
                "summary": truth_contract_summary,
                "salienceClass": "medium",
                "affectedArea": "proof_posture",
                "suggestedConsequence": "queue_for_deliberation",
                "truthRefs": ["brain/_state/lifecycle/truth-contract-state.json"],
            }
        )
    temporal_runtime_state = state.get("temporalRuntimeState") if isinstance(state.get("temporalRuntimeState"), dict) else {}
    temporal_summary = coerce_text(temporal_runtime_state.get("summary"))
    if temporal_summary and any(token in temporal_summary.lower() for token in ("overdue", "due", "commitment", "active intent")):
        add_delta(
            {
                "deltaId": stable_id("temporal-runtime", temporal_summary),
                "sourceClass": "temporal_runtime",
                "sourceRef": "temporal_runtime",
                "deltaClass": "temporal_commitment_shift",
                "summary": temporal_summary,
                "salienceClass": "medium",
                "affectedArea": "temporal_commitments",
                "suggestedConsequence": "queue_for_deliberation",
                "truthRefs": ["brain/_state/lifecycle/temporal-runtime-state.json"],
            }
        )
    mission_state = state.get("missionArbitrationState") if isinstance(state.get("missionArbitrationState"), dict) else {}
    mission_summary = coerce_text(mission_state.get("summary")) or coerce_text(mission_state.get("missionDoctrineSummary"))
    active_role = coerce_text(mission_state.get("activeMissionRole"))
    if mission_summary and active_role:
        add_delta(
            {
                "deltaId": stable_id("mission-role", active_role, mission_summary),
                "sourceClass": "mission_arbitration",
                "sourceRef": active_role,
                "deltaClass": "mission_role_change",
                "summary": mission_summary,
                "salienceClass": "medium",
                "affectedArea": "mission_role",
                "suggestedConsequence": "queue_for_deliberation",
                "truthRefs": ["brain/_state/lifecycle/mission-arbitration-state.json"],
            }
        )
    learning_summary = (
        coerce_text(((state.get("activeSelfWorkspace") or {}) if isinstance(state.get("activeSelfWorkspace"), dict) else {}).get("elevenDSummary"))
        or coerce_text(state.get("elevenDSummary"))
        or coerce_text(state.get("learningSummary"))
        or coerce_text(state.get("ledgerCensusSummary"))
    )
    if learning_summary:
        add_delta(
            {
                "deltaId": stable_id("11d-learning", learning_summary),
                "sourceClass": "11d_learning",
                "sourceRef": "11d_learning",
                "deltaClass": "learning_notice",
                "summary": learning_summary,
                "salienceClass": "medium",
                "affectedArea": "self_runtime_learning",
                "suggestedConsequence": "queue_for_deliberation",
                "truthRefs": ["brain/_state/learning/ledger-census-state.json"],
            }
        )
    return out[: max(1, int(limit))]


def recent_findings_from_runtime(runtime: dict[str, Any] | None, *, limit: int = 6) -> list[dict[str, Any]]:
    return [
        build_self_finding_from_delta(item, {})
        for item in recent_deltas_from_runtime(runtime, limit=limit)
        if isinstance(item, dict)
    ]


def normalize_self_deliberation(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "deliberationId": coerce_text(payload.get("deliberationId")) or f"delib-{uuid.uuid4().hex[:12]}",
        "findingId": coerce_text(payload.get("findingId")),
        "status": coerce_text(payload.get("status")) or "pending",
        "decisionClass": coerce_text(payload.get("decisionClass")),
        "adviceSummary": normalize_preview(payload.get("adviceSummary"), 220),
        "nextAction": normalize_preview(payload.get("nextAction"), 220),
        "truthRefs": dedupe_strings(payload.get("truthRefs"), max_items=12),
        "sourceRef": coerce_text(payload.get("sourceRef")),
        "createdAt": coerce_text(payload.get("createdAt")) or now_iso(),
    }


def build_self_delta_bus_state(
    implementation_awareness_state: Any,
    runtime: dict[str, Any] | None,
    *,
    persisted_state: dict[str, Any] | None = None,
    limit: int = 12,
) -> dict[str, Any]:
    persisted = normalize_self_delta_bus_state(persisted_state)
    persisted_entries = persisted.get("recentDeltas") if isinstance(persisted.get("recentDeltas"), list) else []
    awareness_entries = recent_deltas_from_awareness_state(implementation_awareness_state, limit=limit)
    runtime_entries = recent_deltas_from_runtime(runtime, limit=limit)
    merged: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for item in [*awareness_entries, *runtime_entries, *persisted_entries]:
        normalized = normalize_self_delta_entry(item if isinstance(item, dict) else {})
        delta_id = coerce_text(normalized.get("deltaId"))
        if not delta_id or delta_id in seen_ids:
            continue
        seen_ids.add(delta_id)
        merged.append(normalized)
        if len(merged) >= max(1, int(limit)):
            break
    source_classes = dedupe_strings([coerce_text(item.get("sourceClass")) for item in merged], max_items=8)
    summary = normalize_preview(
        " ".join(
            [
                f"Self delta bus tracks {len(merged)} recent delta(s).",
                f"Sources: {', '.join(source_classes[:4])}." if source_classes else "",
            ]
        ).strip(),
        220,
    )
    return normalize_self_delta_bus_state(
        {
            "available": bool(merged),
            "recentDeltas": merged,
            "summary": summary,
            "lastUpdatedAt": now_iso(),
        }
    )


def build_self_finding_from_delta(
    delta: dict[str, Any] | None,
    organ_attention_profile: dict[str, Any] | None,
) -> dict[str, Any]:
    item = delta if isinstance(delta, dict) else {}
    organ_attention = organ_attention_profile if isinstance(organ_attention_profile, dict) else {}
    source_class = coerce_text(item.get("sourceClass"))
    attention_class = "deliberative_input"
    for organ in organ_attention.get("items") if isinstance(organ_attention.get("items"), list) else []:
        if not isinstance(organ, dict):
            continue
        organ_id = coerce_text(organ.get("organId"))
        if organ_id and (organ_id == source_class or organ_id == coerce_text(item.get("originRef"))):
            attention_class = coerce_text(organ.get("attentionClass")) or attention_class
            break
    return normalize_self_finding(
        {
            "findingId": coerce_text(item.get("deltaId")) or f"finding-{uuid.uuid4().hex[:12]}",
            "sourceClass": source_class,
            "sourceRef": coerce_text(item.get("sourceRef")) or coerce_text(item.get("originRef")),
            "deltaClass": coerce_text(item.get("deltaClass")),
            "summary": coerce_text(item.get("summary")),
            "salienceClass": classify_finding_salience(
                coerce_text(item.get("deltaClass")),
                source_class,
                coerce_text(item.get("summary")),
            ),
            "confidence": float(item.get("confidence") or 0.0),
            "affectedArea": coerce_text(item.get("affectedArea")),
            "suggestedConsequence": coerce_text(item.get("suggestedConsequence")),
            "truthRefs": dedupe_strings(item.get("truthRefs") or item.get("evidencePaths"), max_items=12),
            "organAttentionClass": attention_class,
            "originClass": coerce_text(item.get("originClass")),
            "visibilityClass": coerce_text(item.get("visibilityClass")),
            "createdAt": coerce_text(item.get("committedAt")) or coerce_text(item.get("createdAt")),
        }
    )


def default_self_routing_shadow_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_self_routing_shadow_state_v1",
        "available": False,
        "promptHash": "",
        "promptPreview": "",
        "wrappedPromptPreview": "",
        "interpretationFamily": "",
        "answerStance": "",
        "consultNeed": "",
        "consultTarget": "",
        "selfKnowledgeAccessScope": "",
        "interruptDecision": "",
        "noticeHandlingDecision": "",
        "reasoningSummary": "",
        "mismatchReasons": [],
        "summary": "",
        "statePath": str(SELF_ROUTING_SHADOW_STATE_REL).replace("\\", "/"),
        "lastUpdatedAt": "",
    }


def normalize_self_routing_shadow_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    interpretation_family = coerce_text(payload.get("interpretationFamily"))
    if interpretation_family not in SELF_ROUTING_FAMILIES:
        interpretation_family = "route_inherit"
    return {
        "kind": "me_anna_self_routing_shadow_state_v1",
        "available": bool(payload.get("available")),
        "promptHash": coerce_text(payload.get("promptHash")),
        "promptPreview": normalize_preview(payload.get("promptPreview"), 220),
        "wrappedPromptPreview": normalize_preview(payload.get("wrappedPromptPreview"), 220),
        "interpretationFamily": interpretation_family,
        "answerStance": coerce_text(payload.get("answerStance")),
        "consultNeed": coerce_text(payload.get("consultNeed")),
        "consultTarget": coerce_text(payload.get("consultTarget")),
        "selfKnowledgeAccessScope": coerce_text(payload.get("selfKnowledgeAccessScope")),
        "interruptDecision": coerce_text(payload.get("interruptDecision")) or "absorb_silent",
        "noticeHandlingDecision": coerce_text(payload.get("noticeHandlingDecision")),
        "reasoningSummary": normalize_preview(payload.get("reasoningSummary"), 220),
        "mismatchReasons": dedupe_strings(payload.get("mismatchReasons"), max_items=8),
        "summary": normalize_preview(payload.get("summary"), 220),
        "statePath": coerce_text(payload.get("statePath")) or str(SELF_ROUTING_SHADOW_STATE_REL).replace("\\", "/"),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def _proposal_aliases(active_self_workspace: dict[str, Any] | None) -> list[str]:
    workspace = active_self_workspace if isinstance(active_self_workspace, dict) else {}
    aliases: list[str] = []
    for item in workspace.get("proposalFrontier") if isinstance(workspace.get("proposalFrontier"), list) else []:
        if not isinstance(item, dict):
            continue
        for value in (item.get("gapId"), item.get("title"), item.get("proposalInstanceId")):
            text = coerce_text(value).lower()
            if text and text not in aliases:
                aliases.append(text)
    return aliases


def _proposal_objects(active_self_workspace: dict[str, Any] | None) -> list[dict[str, Any]]:
    workspace = active_self_workspace if isinstance(active_self_workspace, dict) else {}
    compiled = workspace.get("compiledProposalSet") if isinstance(workspace.get("compiledProposalSet"), list) else []
    frontier = workspace.get("proposalFrontier") if isinstance(workspace.get("proposalFrontier"), list) else []
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in [*compiled, *frontier]:
        if not isinstance(item, dict):
            continue
        proposal_id = coerce_text(item.get("proposalId")) or coerce_text(item.get("proposalInstanceId")) or coerce_text(item.get("gapId"))
        if not proposal_id or proposal_id in seen:
            continue
        seen.add(proposal_id)
        out.append(item)
    return out


def _proposal_object_aliases(active_self_workspace: dict[str, Any] | None) -> list[str]:
    aliases = _proposal_aliases(active_self_workspace)
    for item in _proposal_objects(active_self_workspace):
        for value in (
            item.get("proposalId"),
            item.get("proposalInstanceId"),
            item.get("gapId"),
            item.get("title"),
            item.get("operatorVisibleSummary"),
            item.get("boundedIntent"),
            item.get("expectedBenefit"),
        ):
            text = ordinary_turn_prompt_text(value).lower()
            if text and text not in aliases:
                aliases.append(text)
    return aliases


def _proposal_object_by_prompt(
    prompt_lower: str,
    active_self_workspace: dict[str, Any] | None,
    *,
    preferred_ids: list[str] | None = None,
) -> dict[str, Any]:
    preferred = dedupe_strings(preferred_ids or [], max_items=8)
    objects = _proposal_objects(active_self_workspace)
    if preferred:
        for item in objects:
            if not isinstance(item, dict):
                continue
            values = dedupe_strings(
                [
                    item.get("proposalId"),
                    item.get("proposalInstanceId"),
                    item.get("gapId"),
                ],
                max_items=6,
            )
            if any(value in preferred for value in values if value):
                return item
    for item in objects:
        if not isinstance(item, dict):
            continue
        values = [
            ordinary_turn_prompt_text(item.get("proposalId")).lower(),
            ordinary_turn_prompt_text(item.get("proposalInstanceId")).lower(),
            ordinary_turn_prompt_text(item.get("gapId")).lower(),
            ordinary_turn_prompt_text(item.get("title")).lower(),
            ordinary_turn_prompt_text(item.get("operatorVisibleSummary")).lower(),
            ordinary_turn_prompt_text(item.get("boundedIntent")).lower(),
            ordinary_turn_prompt_text(item.get("expectedBenefit")).lower(),
        ]
        if any(value and value in prompt_lower for value in values):
            return item
    return {}


def _prompt_is_indexed_followup(prompt_lower: str) -> bool:
    normalized = " ".join(coerce_text(prompt_lower).lower().split())
    return normalized in {
        "the first one?",
        "the first one",
        "first one?",
        "first one",
        "the second one?",
        "the second one",
        "second one?",
        "second one",
        "the third one?",
        "the third one",
        "third one?",
        "third one",
        "the fourth one?",
        "the fourth one",
        "fourth one?",
        "fourth one",
    }


def build_self_facts(
    runtime: dict[str, Any] | None,
    organism_identity: dict[str, Any] | None,
    proposal_frontier: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    state = runtime if isinstance(runtime, dict) else {}
    identity = organism_identity if isinstance(organism_identity, dict) else {}
    proposals = proposal_frontier if isinstance(proposal_frontier, list) else []
    topology = state.get("selfTopology") if isinstance(state.get("selfTopology"), dict) else {}
    topology_organs = topology.get("organs") if isinstance(topology.get("organs"), list) else []
    facts: list[dict[str, Any]] = []
    seen_fact_ids: set[str] = set()

    def add_fact(item: dict[str, Any]) -> None:
        fact_id = coerce_text(item.get("factId"))
        if not fact_id or fact_id in seen_fact_ids:
            return
        seen_fact_ids.add(fact_id)
        facts.append(item)

    reflective_ids = set(dedupe_strings(identity.get("primaryReflectiveOrganIds"), max_items=8))
    for organ in sorted(
        [item for item in topology_organs if isinstance(item, dict)],
        key=lambda item: (int(item.get("selfFactPriority") or 0), coerce_text(item.get("organId"))),
    ):
        if not isinstance(organ, dict):
            continue
        organ_id = coerce_text(organ.get("organId"))
        if not bool(organ.get("explicitSelfFactEligible")):
            continue
        current_state = coerce_text(organ.get("currentState")) or coerce_text(organ.get("defaultState"))
        authority_class = coerce_text(organ.get("authorityClass")) or "controller_owned"
        default_summary = (
            "Main is ME-ANNA's outward speaking and executing lane; it is not a separate self."
            if organ_id == "main_lane"
            else "Backvoice is ME-ANNA's reflective/advisory inner voice; it shares the same organism truth and self-awareness substrate."
            if organ_id in reflective_ids or organ_id == "codex_backvoice"
            else "11D is ME-ANNA's controller-owned learning/noticing/proposal organ. It is part of the same organism, not a rival self."
            if organ_id == "11d_learning"
            else "Dream, curiosity, and idle cognition are bounded reflective organs of the same ME-ANNA self."
            if organ_id in {"idle_cognition", "dream_cognition", "curiosity_cognition"}
            else f"{coerce_text(organ.get('name')) or organ_id} is a role-bounded internal organ of the same ME-ANNA organism."
        )
        summary = coerce_text(organ.get("selfFactSummary")) or coerce_text(organ.get("summary")) or default_summary
        fact_class = coerce_text(organ.get("selfFactClass")) or "thinking_organ"
        add_fact(
            {
                "factId": organ_id,
                "label": coerce_text(organ.get("name")) or organ_id.replace("_", " "),
                "class": fact_class,
                "summary": normalize_preview(summary, 220),
                "authorityClass": authority_class,
                "availability": current_state or "unknown",
                "proofStatus": "verified" if coerce_text(organ.get("lastVerifiedAt")) else "partial",
            }
        )
    if not facts:
        add_fact(
            {
                "factId": "main_lane",
                "label": "Main lane",
                "class": "speaking_lane",
                "summary": "Main is ME-ANNA's outward speaking and executing lane; it is not a separate self.",
                "authorityClass": "main_only",
                "availability": "active",
                "proofStatus": "partial",
            }
        )
        add_fact(
            {
                "factId": "codex_backvoice",
                "label": "Codex backvoice",
                "class": "reflective_lane",
                "summary": "Backvoice is ME-ANNA's reflective/advisory inner voice; it shares the same organism truth and self-awareness substrate.",
                "authorityClass": "advisory_only",
                "availability": "active" if "codex_backvoice" in reflective_ids else "unknown",
                "proofStatus": "partial",
            }
        )
    learning_summary = coerce_text(state.get("learningSummary"))
    if "11d_learning" not in seen_fact_ids:
        add_fact(
            {
                "factId": "11d_learning",
                "label": "11D learning",
                "class": "thinking_organ",
                "summary": normalize_preview(
                    learning_summary or "11D is ME-ANNA's controller-owned learning/noticing/proposal organ. It is part of the same organism, not a rival self.",
                    220,
                ),
                "authorityClass": "proposal_only",
                "availability": "active" if learning_summary else "available",
                "proofStatus": "partial",
            }
        )
    if proposals:
        add_fact(
            {
                "factId": "proposal_frontier",
                "label": "Proposal frontier",
                "class": "self_frontier",
                "summary": normalize_preview(
                    f"ME-ANNA's current explicit proposal frontier is led by {coerce_text((proposals[0] or {}).get('title')) or 'unknown'}.",
                    220,
                ),
                "authorityClass": "proposal_only",
                "availability": "active",
                "proofStatus": "verified",
            }
        )
    # Keep the full explicit self-fact surface in controller truth so newly
    # landed organs are not silently truncated out of same-self binding.
    return facts


def build_authority_profile(
    runtime: dict[str, Any] | None,
    proposal_frontier: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    state = runtime if isinstance(runtime, dict) else {}
    proposals = proposal_frontier if isinstance(proposal_frontier, list) else []
    mutation_request = state.get("mutationRequestState") if isinstance(state.get("mutationRequestState"), dict) else {}
    approval_boundary = state.get("approvalBoundaryResolutionState") if isinstance(state.get("approvalBoundaryResolutionState"), dict) else {}
    consult_family = state.get("consultFamilyCandidatesState") if isinstance(state.get("consultFamilyCandidatesState"), dict) else {}
    active_candidate = state.get("activeLearningCandidate") if isinstance(state.get("activeLearningCandidate"), dict) else {}
    channels = ["selfFinding", "11D_candidates"]
    if proposals:
        channels.append("capability_gap_queue")
    if max(0, int(consult_family.get("pendingReviewCount") or 0)) > 0:
        channels.append("consult_family_candidates")
    if coerce_text(mutation_request.get("summary")):
        channels.append("mutation_request")
    approval_state = coerce_text(approval_boundary.get("approvalBoundaryState")) or "none"
    summary = normalize_preview(
        " ".join(
            [
                "Thinking organs may notice and emit controller-owned self findings only.",
                "ME-ANNA may synthesize bounded proposals for fast paths, consult families, repair bundles, and self-awareness bindings through controller-owned proposal objects.",
                "Main remains the only execution authority.",
                (
                    f"Current approval boundary state is {approval_state}."
                    if approval_state
                    else ""
                ),
                (
                    f"Active bounded learning candidate: {coerce_text(active_candidate.get('candidateId')) or coerce_text(active_candidate.get('summary'))}."
                    if coerce_text(active_candidate.get("candidateId")) or coerce_text(active_candidate.get("summary"))
                    else ""
                ),
            ]
        ),
        220,
    )
    return {
        "noticingAuthority": "thinking_organs_may_notice_and_emit_self_findings_only",
        "proposalAuthority": "bounded_controller_owned_proposal_objects",
        "executionAuthority": "main_only",
        "approvalGateState": approval_state or "none",
        "proposalChannels": channels,
        "mutationRequestState": coerce_text(mutation_request.get("summary")),
        "summary": summary,
    }


def derive_active_referent(
    prompt: str,
    shadow_state: dict[str, Any] | None,
    active_self_workspace: dict[str, Any] | None,
    previous_focus: dict[str, Any] | None,
) -> dict[str, Any]:
    prompt_text = ordinary_turn_prompt_text(prompt)
    prompt_lower = prompt_text.lower()
    shadow = shadow_state if isinstance(shadow_state, dict) else {}
    workspace = active_self_workspace if isinstance(active_self_workspace, dict) else {}
    previous = previous_focus if isinstance(previous_focus, dict) else {}
    family = coerce_text(shadow.get("interpretationFamily"))
    current_timestamp = now_iso()
    previous_referent_id = coerce_text(previous.get("activeReferentId"))
    previous_referent_label = coerce_text(previous.get("activeReferentLabel"))
    previous_referent_class = coerce_text(previous.get("activeReferentClass"))
    previous_referent_kind = coerce_text(previous.get("activeReferentKind"))
    previous_origin_lane = coerce_text(previous.get("activeReferentOriginLane"))
    previous_origin_turn_id = coerce_text(previous.get("activeReferentOriginTurnId"))
    previous_origin_object_id = coerce_text(previous.get("activeReferentOriginObjectId"))
    previous_refresh_at = coerce_text(previous.get("activeReferentLastRefreshAt"))
    previous_linked_boundaries = dedupe_strings(previous.get("linkedBoundaryIds"), max_items=8)
    previous_linked_proposals = dedupe_strings(previous.get("linkedProposalIds"), max_items=8)
    previous_linked_findings = dedupe_strings(previous.get("linkedFindingIds"), max_items=8)
    previous_handoff_policy = coerce_text(previous.get("handoffPolicy"))
    previous_override_rules = dedupe_strings(previous.get("overrideRules"), max_items=8)
    indexed_followup = _prompt_is_indexed_followup(prompt_lower)

    if _prompt_targets_temporal_self_runtime(prompt_lower):
        referent_id = "temporal_orchestration"
        referent_label = "Temporal"
        if "temporal worker" in prompt_lower:
            referent_id = "temporal_worker"
            referent_label = "Temporal Worker"
        elif "temporal runtime" in prompt_lower:
            referent_id = "temporal_runtime"
            referent_label = "Temporal Runtime"
        return {
            "activeReferentId": referent_id,
            "activeReferentLabel": referent_label,
            "activeReferentClass": "self_runtime_introspection",
            "activeReferentSource": "prompt_explicit",
            "activeReferentKind": "organ",
            "activeReferentOriginLane": "main",
            "activeReferentOriginTurnId": "",
            "activeReferentOriginObjectId": referent_id,
            "activeReferentConfidence": 0.99,
            "activeReferentLastRefreshAt": current_timestamp,
            "carryUntil": "resolved_or_replaced",
            "linkedBoundaryIds": [],
            "linkedProposalIds": [],
            "linkedFindingIds": [],
            "handoffPolicy": "follow_until_resolved_or_replaced",
            "overrideRules": ["self_runtime_has_priority_over_stale_carryover"],
        }
    if "11d" in prompt_lower:
        return {
            "activeReferentId": "11d_learning",
            "activeReferentLabel": "11D",
            "activeReferentClass": "self_runtime_introspection",
            "activeReferentSource": "prompt_explicit",
            "activeReferentKind": "organ",
            "activeReferentOriginLane": "main",
            "activeReferentOriginTurnId": "",
            "activeReferentOriginObjectId": "11d_learning",
            "activeReferentConfidence": 0.99,
            "activeReferentLastRefreshAt": current_timestamp,
            "carryUntil": "resolved_or_replaced",
            "linkedBoundaryIds": [],
            "linkedProposalIds": [],
            "linkedFindingIds": [],
            "handoffPolicy": "follow_until_resolved_or_replaced",
            "overrideRules": ["self_runtime_has_priority_over_stale_carryover"],
        }
    if family == "self_proposal_continuation":
        item = _proposal_object_by_prompt(
            prompt_lower,
            workspace,
            preferred_ids=previous_linked_proposals if previous_referent_kind == "proposal" or previous_referent_class == "proposal_continuation" else [],
        )
        if item:
            return {
                "activeReferentId": coerce_text(item.get("proposalId")) or coerce_text(item.get("proposalInstanceId")) or coerce_text(item.get("gapId")),
                "activeReferentLabel": coerce_text(item.get("title")) or coerce_text(item.get("proposalClass")) or coerce_text(item.get("gapId")) or coerce_text(item.get("proposalId")),
                "activeReferentClass": "proposal_continuation",
                "activeReferentSource": "compiled_proposal" if coerce_text(item.get("proposalId")) else "proposal_frontier",
                "activeReferentKind": "proposal",
                "activeReferentOriginLane": "main",
                "activeReferentOriginTurnId": "",
                "activeReferentOriginObjectId": coerce_text(item.get("proposalId")) or coerce_text(item.get("proposalInstanceId")) or coerce_text(item.get("gapId")),
                "activeReferentConfidence": 0.95,
                "activeReferentLastRefreshAt": current_timestamp,
                "carryUntil": "resolved_or_replaced",
                "linkedBoundaryIds": dedupe_strings([item.get("approvalBoundary")], max_items=4),
                "linkedProposalIds": dedupe_strings([item.get("proposalId"), item.get("proposalInstanceId"), item.get("gapId")], max_items=4),
                "linkedFindingIds": dedupe_strings(item.get("sourceFindingIds"), max_items=4),
                "handoffPolicy": "follow_until_resolved_or_replaced",
                "overrideRules": ["proposal_object_has_priority_over_phrase_match", "compiled_proposal_has_priority_over_frontier_summary"],
            }
        if previous_referent_id and previous_referent_class == "proposal_continuation":
            return {
                "activeReferentId": previous_referent_id,
                "activeReferentLabel": previous_referent_label,
                "activeReferentClass": previous_referent_class,
                "activeReferentSource": "carried_forward",
                "activeReferentKind": previous_referent_kind or "proposal",
                "activeReferentOriginLane": previous_origin_lane or "main",
                "activeReferentOriginTurnId": previous_origin_turn_id,
                "activeReferentOriginObjectId": previous_origin_object_id or previous_referent_id,
                "activeReferentConfidence": 0.82,
                "activeReferentLastRefreshAt": current_timestamp,
                "carryUntil": "resolved_or_replaced",
                "linkedBoundaryIds": previous_linked_boundaries,
                "linkedProposalIds": previous_linked_proposals or dedupe_strings([previous_referent_id], max_items=4),
                "linkedFindingIds": previous_linked_findings,
                "handoffPolicy": previous_handoff_policy or "follow_until_resolved_or_replaced",
                "overrideRules": previous_override_rules or ["proposal_object_has_priority_over_phrase_match"],
            }
        if indexed_followup and previous_referent_id and (previous_referent_kind == "proposal" or previous_referent_class == "proposal_continuation" or previous_linked_proposals):
            resolved = _proposal_object_by_prompt(prompt_lower, workspace, preferred_ids=previous_linked_proposals or [previous_referent_id])
            resolved_id = coerce_text(resolved.get("proposalId")) or coerce_text(resolved.get("proposalInstanceId")) or coerce_text(resolved.get("gapId")) or previous_referent_id
            resolved_label = coerce_text(resolved.get("title")) or coerce_text(resolved.get("proposalClass")) or previous_referent_label
            return {
                "activeReferentId": resolved_id,
                "activeReferentLabel": resolved_label,
                "activeReferentClass": "proposal_continuation",
                "activeReferentSource": "indexed_followup",
                "activeReferentKind": "proposal",
                "activeReferentOriginLane": previous_origin_lane or "main",
                "activeReferentOriginTurnId": previous_origin_turn_id,
                "activeReferentOriginObjectId": resolved_id,
                "activeReferentConfidence": 0.88,
                "activeReferentLastRefreshAt": current_timestamp,
                "carryUntil": "resolved_or_replaced",
                "linkedBoundaryIds": dedupe_strings([resolved.get("approvalBoundary"), *previous_linked_boundaries], max_items=4),
                "linkedProposalIds": dedupe_strings([resolved.get("proposalId"), resolved.get("proposalInstanceId"), resolved.get("gapId"), *previous_linked_proposals, previous_referent_id], max_items=4),
                "linkedFindingIds": dedupe_strings([*(resolved.get("sourceFindingIds") if isinstance(resolved.get("sourceFindingIds"), list) else []), *previous_linked_findings], max_items=4),
                "handoffPolicy": previous_handoff_policy or "follow_until_resolved_or_replaced",
                "overrideRules": previous_override_rules or ["proposal_object_has_priority_over_phrase_match", "indexed_followup_inherits_linked_proposal_object"],
            }
    ambiguous_followup = prompt_lower in {
        "how about now, do you know?",
        "how about now do you know",
        "what about that?",
        "what about that",
        "what did you mean?",
        "what did you mean",
        "what did you mean there?",
        "what did you mean there",
    }
    if ambiguous_followup and previous_referent_id:
        if previous_referent_kind == "proposal" or previous_referent_class == "proposal_continuation" or previous_linked_proposals:
            resolved = _proposal_object_by_prompt(prompt_lower, workspace, preferred_ids=previous_linked_proposals or [previous_referent_id])
            resolved_id = coerce_text(resolved.get("proposalId")) or coerce_text(resolved.get("proposalInstanceId")) or coerce_text(resolved.get("gapId")) or previous_referent_id
            resolved_label = coerce_text(resolved.get("title")) or coerce_text(resolved.get("proposalClass")) or previous_referent_label
            return {
                "activeReferentId": resolved_id,
                "activeReferentLabel": resolved_label,
                "activeReferentClass": "proposal_continuation",
                "activeReferentSource": "followup_carryover",
                "activeReferentKind": "proposal",
                "activeReferentOriginLane": previous_origin_lane or "main",
                "activeReferentOriginTurnId": previous_origin_turn_id,
                "activeReferentOriginObjectId": resolved_id,
                "activeReferentConfidence": 0.83,
                "activeReferentLastRefreshAt": current_timestamp,
                "carryUntil": "resolved_or_replaced",
                "linkedBoundaryIds": dedupe_strings([resolved.get("approvalBoundary"), *previous_linked_boundaries], max_items=4),
                "linkedProposalIds": dedupe_strings([resolved.get("proposalId"), resolved.get("proposalInstanceId"), resolved.get("gapId"), *previous_linked_proposals, previous_referent_id], max_items=4),
                "linkedFindingIds": dedupe_strings([*(resolved.get("sourceFindingIds") if isinstance(resolved.get("sourceFindingIds"), list) else []), *previous_linked_findings], max_items=4),
                "handoffPolicy": previous_handoff_policy or "follow_until_resolved_or_replaced",
                "overrideRules": previous_override_rules or ["proposal_object_has_priority_over_phrase_match", "typed_referent_has_priority_over_phrase_guess"],
            }
        return {
            "activeReferentId": previous_referent_id,
            "activeReferentLabel": previous_referent_label,
            "activeReferentClass": previous_referent_class or "same_self_followup",
            "activeReferentSource": "followup_carryover",
            "activeReferentKind": previous_referent_kind or "referent",
            "activeReferentOriginLane": previous_origin_lane or "main",
            "activeReferentOriginTurnId": previous_origin_turn_id,
            "activeReferentOriginObjectId": previous_origin_object_id or previous_referent_id,
            "activeReferentConfidence": 0.78,
            "activeReferentLastRefreshAt": current_timestamp,
            "carryUntil": "resolved_or_replaced",
            "linkedBoundaryIds": previous_linked_boundaries,
            "linkedProposalIds": previous_linked_proposals,
            "linkedFindingIds": previous_linked_findings,
            "handoffPolicy": previous_handoff_policy or "follow_until_resolved_or_replaced",
            "overrideRules": previous_override_rules,
        }
    if _prompt_targets_active_11d_drilldown(prompt_lower) and previous_referent_id:
        if previous_referent_id == "11d_learning" or previous_referent_class == "self_runtime_introspection" or "11d" in previous_referent_label.lower():
            return {
                "activeReferentId": previous_referent_id,
                "activeReferentLabel": previous_referent_label,
                "activeReferentClass": "self_runtime_introspection",
                "activeReferentSource": "drilldown_carryover",
                "activeReferentKind": previous_referent_kind or "organ",
                "activeReferentOriginLane": previous_origin_lane or "main",
                "activeReferentOriginTurnId": previous_origin_turn_id,
                "activeReferentOriginObjectId": previous_origin_object_id or previous_referent_id,
                "activeReferentConfidence": 0.84,
                "activeReferentLastRefreshAt": current_timestamp,
                "carryUntil": "resolved_or_replaced",
                "linkedBoundaryIds": previous_linked_boundaries,
                "linkedProposalIds": previous_linked_proposals,
                "linkedFindingIds": previous_linked_findings,
                "handoffPolicy": previous_handoff_policy or "follow_until_resolved_or_replaced",
                "overrideRules": previous_override_rules or ["typed_referent_has_priority_over_phrase_guess"],
            }
    if _prompt_is_retry_followup(prompt_lower) and previous_referent_id:
        if previous_referent_kind == "proposal" or previous_referent_class == "proposal_continuation" or previous_linked_proposals:
            resolved = _proposal_object_by_prompt(prompt_lower, workspace, preferred_ids=previous_linked_proposals or [previous_referent_id])
            resolved_id = coerce_text(resolved.get("proposalId")) or coerce_text(resolved.get("proposalInstanceId")) or coerce_text(resolved.get("gapId")) or previous_referent_id
            resolved_label = coerce_text(resolved.get("title")) or coerce_text(resolved.get("proposalClass")) or previous_referent_label
            return {
                "activeReferentId": resolved_id,
                "activeReferentLabel": resolved_label,
                "activeReferentClass": "proposal_continuation",
                "activeReferentSource": "retry_followup",
                "activeReferentKind": "proposal",
                "activeReferentOriginLane": previous_origin_lane or "main",
                "activeReferentOriginTurnId": previous_origin_turn_id,
                "activeReferentOriginObjectId": resolved_id,
                "activeReferentConfidence": 0.9,
                "activeReferentLastRefreshAt": current_timestamp,
                "carryUntil": "resolved_or_replaced",
                "linkedBoundaryIds": dedupe_strings([resolved.get("approvalBoundary"), *previous_linked_boundaries], max_items=4),
                "linkedProposalIds": dedupe_strings([resolved.get("proposalId"), resolved.get("proposalInstanceId"), resolved.get("gapId"), *previous_linked_proposals, previous_referent_id], max_items=4),
                "linkedFindingIds": dedupe_strings([*(resolved.get("sourceFindingIds") if isinstance(resolved.get("sourceFindingIds"), list) else []), *previous_linked_findings], max_items=4),
                "handoffPolicy": previous_handoff_policy or "follow_until_resolved_or_replaced",
                "overrideRules": previous_override_rules or ["proposal_object_has_priority_over_phrase_match", "typed_referent_has_priority_over_phrase_guess"],
            }
        return {
            "activeReferentId": previous_referent_id,
            "activeReferentLabel": previous_referent_label,
            "activeReferentClass": previous_referent_class or family or "same_self_followup",
            "activeReferentSource": "retry_followup",
            "activeReferentKind": previous_referent_kind or "referent",
            "activeReferentOriginLane": previous_origin_lane or "main",
            "activeReferentOriginTurnId": previous_origin_turn_id,
            "activeReferentOriginObjectId": previous_origin_object_id or previous_referent_id,
            "activeReferentConfidence": 0.86,
            "activeReferentLastRefreshAt": current_timestamp,
            "carryUntil": "resolved_or_replaced",
            "linkedBoundaryIds": previous_linked_boundaries,
            "linkedProposalIds": previous_linked_proposals,
            "linkedFindingIds": previous_linked_findings,
            "handoffPolicy": previous_handoff_policy or "follow_until_resolved_or_replaced",
            "overrideRules": previous_override_rules or ["typed_referent_has_priority_over_phrase_guess"],
        }
    if family == "self_runtime_introspection" and previous_referent_id:
        return {
            "activeReferentId": previous_referent_id,
            "activeReferentLabel": previous_referent_label,
            "activeReferentClass": "self_runtime_introspection",
            "activeReferentSource": "carried_forward",
            "activeReferentKind": previous_referent_kind or "organ",
            "activeReferentOriginLane": previous_origin_lane or "main",
            "activeReferentOriginTurnId": previous_origin_turn_id,
            "activeReferentOriginObjectId": previous_origin_object_id or previous_referent_id,
            "activeReferentConfidence": 0.72,
            "activeReferentLastRefreshAt": current_timestamp,
            "carryUntil": "resolved_or_replaced",
            "linkedBoundaryIds": previous_linked_boundaries,
            "linkedProposalIds": previous_linked_proposals,
            "linkedFindingIds": previous_linked_findings,
            "handoffPolicy": previous_handoff_policy or "follow_until_resolved_or_replaced",
            "overrideRules": previous_override_rules or ["typed_referent_has_priority_over_phrase_guess"],
        }
    return {
        "activeReferentId": previous_referent_id,
        "activeReferentLabel": previous_referent_label,
        "activeReferentClass": previous_referent_class,
        "activeReferentSource": coerce_text(previous.get("activeReferentSource")),
        "activeReferentKind": previous_referent_kind,
        "activeReferentOriginLane": previous_origin_lane,
        "activeReferentOriginTurnId": previous_origin_turn_id,
        "activeReferentOriginObjectId": previous_origin_object_id,
        "activeReferentConfidence": max(0.0, min(1.0, float(previous.get("activeReferentConfidence") or 0.0))),
        "activeReferentLastRefreshAt": previous_refresh_at,
        "carryUntil": coerce_text(previous.get("carryUntil")),
        "linkedBoundaryIds": previous_linked_boundaries,
        "linkedProposalIds": previous_linked_proposals,
        "linkedFindingIds": previous_linked_findings,
        "handoffPolicy": previous_handoff_policy,
        "overrideRules": previous_override_rules,
    }


def apply_active_referent_to_focus(
    focus_state: dict[str, Any] | None,
    referent: dict[str, Any] | None,
) -> dict[str, Any]:
    focus = normalize_foreground_focus_state(focus_state)
    item = referent if isinstance(referent, dict) else {}
    focus["activeReferentId"] = coerce_text(item.get("activeReferentId"))
    focus["activeReferentLabel"] = coerce_text(item.get("activeReferentLabel"))
    focus["activeReferentClass"] = coerce_text(item.get("activeReferentClass"))
    focus["activeReferentSource"] = coerce_text(item.get("activeReferentSource"))
    focus["activeReferentKind"] = coerce_text(item.get("activeReferentKind"))
    focus["activeReferentOriginLane"] = coerce_text(item.get("activeReferentOriginLane"))
    focus["activeReferentOriginTurnId"] = coerce_text(item.get("activeReferentOriginTurnId"))
    focus["activeReferentOriginObjectId"] = coerce_text(item.get("activeReferentOriginObjectId"))
    focus["activeReferentConfidence"] = max(0.0, min(1.0, float(item.get("activeReferentConfidence") or 0.0)))
    focus["activeReferentLastRefreshAt"] = coerce_text(item.get("activeReferentLastRefreshAt"))
    focus["carryUntil"] = coerce_text(item.get("carryUntil"))
    focus["linkedBoundaryIds"] = dedupe_strings(item.get("linkedBoundaryIds"), max_items=8)
    focus["linkedProposalIds"] = dedupe_strings(item.get("linkedProposalIds"), max_items=8)
    focus["linkedFindingIds"] = dedupe_strings(item.get("linkedFindingIds"), max_items=8)
    focus["handoffPolicy"] = coerce_text(item.get("handoffPolicy"))
    focus["overrideRules"] = dedupe_strings(item.get("overrideRules"), max_items=8)
    if focus["activeReferentLabel"]:
        focus["summary"] = normalize_preview(
            f"{coerce_text(focus.get('summary'))} Active referent: {focus['activeReferentLabel']}.",
            220,
        )
    return focus


def active_referent_object_from_focus(focus_state: dict[str, Any] | None) -> dict[str, Any]:
    focus = normalize_foreground_focus_state(focus_state)
    referent_id = coerce_text(focus.get("activeReferentId"))
    if not referent_id:
        return {}
    return {
        "referentId": referent_id,
        "referentLabel": coerce_text(focus.get("activeReferentLabel")),
        "referentClass": coerce_text(focus.get("activeReferentClass")),
        "referentKind": coerce_text(focus.get("activeReferentKind")),
        "source": coerce_text(focus.get("activeReferentSource")),
        "originLane": coerce_text(focus.get("activeReferentOriginLane")),
        "originTurnId": coerce_text(focus.get("activeReferentOriginTurnId")),
        "originObjectId": coerce_text(focus.get("activeReferentOriginObjectId")),
        "confidence": max(0.0, min(1.0, float(focus.get("activeReferentConfidence") or 0.0))),
        "lastRefreshAt": coerce_text(focus.get("activeReferentLastRefreshAt")),
        "carryUntil": coerce_text(focus.get("carryUntil")),
        "linkedBoundaryIds": dedupe_strings(focus.get("linkedBoundaryIds"), max_items=8),
        "linkedProposalIds": dedupe_strings(focus.get("linkedProposalIds"), max_items=8),
        "linkedFindingIds": dedupe_strings(focus.get("linkedFindingIds"), max_items=8),
        "handoffPolicy": coerce_text(focus.get("handoffPolicy")),
        "overrideRules": dedupe_strings(focus.get("overrideRules"), max_items=8),
    }


def _contains_any(prompt_lower: str, items: list[str]) -> bool:
    return any(item and item in prompt_lower for item in items)


def _prompt_targets_active_11d_drilldown(prompt_lower: str) -> bool:
    normalized = " ".join(coerce_text(prompt_lower).lower().split())
    if not normalized:
        return False
    exact_phrases = {
        "which four?",
        "which four",
        "which 4?",
        "which 4",
        "which ones?",
        "which ones",
        "what are their names?",
        "what are their names",
        "what are the groups?",
        "what are the groups",
        "what are the latest-open canonical groups?",
        "what are the latest-open canonical groups",
        "what are the latest open canonical groups?",
        "what are the latest open canonical groups",
        "what are the 4 latest-open canonical groups?",
        "what are the 4 latest-open canonical groups",
        "what are the 4 latest open canonical groups?",
        "what are the 4 latest open canonical groups",
    }
    if normalized in exact_phrases:
        return True
    return "latest-open canonical groups" in normalized or "latest open canonical groups" in normalized


def _prompt_targets_temporal_self_runtime(prompt_lower: str) -> bool:
    normalized = " ".join(coerce_text(prompt_lower).lower().split())
    if not normalized or "temporal" not in normalized:
        return False
    exact_phrases = {
        "do you know what temporal is currently doing for you?",
        "do you know what temporal is currently doing for you",
        "what is temporal currently doing for you?",
        "what is temporal currently doing for you",
        "what is temporal doing for you?",
        "what is temporal doing for you",
        "what's temporal doing for you?",
        "what's temporal doing for you",
        "what is temporal doing right now for you?",
        "what is temporal doing right now for you",
    }
    if normalized in exact_phrases:
        return True
    return (
        "temporal is currently doing for you" in normalized
        or "temporal doing for you" in normalized
        or "temporal doing right now for you" in normalized
    )


def _prompt_is_retry_followup(prompt_lower: str) -> bool:
    normalized = " ".join(coerce_text(prompt_lower).lower().split())
    return normalized in {
        "try again",
        "try again?",
        "again",
        "again?",
        "check again",
        "check again?",
        "retry",
        "retry?",
        "ok try again",
        "ok try again?",
        "okay try again",
        "okay try again?",
        "please try again",
        "please try again?",
        "how about now try again",
        "how about now, try again",
        "how about now, try again?",
        "try now",
        "try now?",
        "try now, last time",
        "try now, last time?",
    }


def build_self_routing_shadow(
    prompt: str,
    route_result: dict[str, Any] | None,
    active_self_workspace: dict[str, Any] | None,
    foreground_focus_state: dict[str, Any] | None,
    organism_identity: dict[str, Any] | None,
) -> dict[str, Any]:
    route = route_result if isinstance(route_result, dict) else {}
    workspace = active_self_workspace if isinstance(active_self_workspace, dict) else {}
    focus = foreground_focus_state if isinstance(foreground_focus_state, dict) else {}
    identity = organism_identity if isinstance(organism_identity, dict) else {}
    prompt_text = ordinary_turn_prompt_text(prompt)
    prompt_lower = prompt_text.lower()
    route_frame = route.get("routeFrame") if isinstance(route.get("routeFrame"), dict) else {}
    route_primary = coerce_text(route_frame.get("primary_family") or route_frame.get("primaryFamily")).lower() or coerce_text(route.get("primaryFamily")).lower()
    mismatch_reasons: list[str] = []
    interpretation_family = "route_inherit"
    answer_stance = "route_inherit"
    consult_need = "inherit"
    consult_target = "inherit"
    self_knowledge_scope = "route_scoped"
    notice_handling = "render_from_current_truth"
    active_referent_id = coerce_text(focus.get("activeReferentId"))
    active_referent_label = coerce_text(focus.get("activeReferentLabel")).lower()
    active_referent_class = coerce_text(focus.get("activeReferentClass"))

    proposal_aliases = _proposal_aliases(workspace)
    proposal_question = (
        ("what do you mean by" in prompt_lower or "what did you mean by" in prompt_lower or "what can you tell me about what you said here" in prompt_lower)
        and _contains_any(prompt_lower, proposal_aliases)
    ) or ("what can you tell me about what you said here" in prompt_lower)
    self_update_question = any(
        marker in prompt_lower
        for marker in (
            "what changed in you",
            "what changed in yourself",
            "what changed in me-anna",
            "what did you realize",
            "what did you notice about yourself",
            "what changed in your self",
            "what changed in your self-model",
        )
    )
    temporal_runtime_question = _prompt_targets_temporal_self_runtime(prompt_lower)
    runtime_introspection_question = (
        "11d" in prompt_lower
        or "what organs are in you" in prompt_lower
        or "do you know what 11d is" in prompt_lower
        or "what organs are inside you" in prompt_lower
        or temporal_runtime_question
    )
    runtime_value_drilldown_question = _prompt_targets_active_11d_drilldown(prompt_lower)
    retry_followup = _prompt_is_retry_followup(prompt_lower)
    indexed_followup = _prompt_is_indexed_followup(prompt_lower)
    ambiguous_followup = prompt_lower in {
        "how about now, do you know?",
        "how about now do you know",
        "what about that?",
        "what about that",
        "what did you mean?",
        "what did you mean",
        "what did you mean there?",
        "what did you mean there",
    }
    if ambiguous_followup and active_referent_id:
        if active_referent_class in {"self_runtime_introspection", "same_self_followup"} or "11d" in active_referent_label:
            runtime_introspection_question = True
        elif active_referent_class == "proposal_continuation":
            proposal_question = True
    if indexed_followup and active_referent_id:
        if active_referent_class == "proposal_continuation" or coerce_text(focus.get("activeReferentKind")) == "proposal":
            proposal_question = True
        elif active_referent_class in {"self_runtime_introspection", "same_self_followup"} or "11d" in active_referent_label:
            runtime_introspection_question = True
        elif active_referent_class == "self_update_awareness":
            self_update_question = True
    if retry_followup and active_referent_id:
        if active_referent_id == "11d_learning" or active_referent_class == "self_runtime_introspection" or "11d" in active_referent_label:
            runtime_introspection_question = True
        elif active_referent_class == "proposal_continuation":
            proposal_question = True
        elif active_referent_class == "self_update_awareness":
            self_update_question = True
    if runtime_value_drilldown_question and active_referent_id:
        if active_referent_id == "11d_learning" or active_referent_class == "self_runtime_introspection" or "11d" in active_referent_label:
            runtime_introspection_question = True

    if proposal_question:
        interpretation_family = "self_proposal_continuation"
        answer_stance = "me_anna_first_person_proposal_continuation"
        consult_need = "required"
        consult_target = "both" if "codex_backvoice" in dedupe_strings(identity.get("primaryReflectiveOrganIds"), max_items=4) else "controller_truth"
        self_knowledge_scope = "live_self_workspace_and_proposal_truth"
        notice_handling = "absorb_as_same_self_context"
        if route_primary in {"continuity_reentry", "world_runtime"}:
            mismatch_reasons.append("proposal_followup_should_not_reduce_to_quote_forensics_or_runtime")
    elif self_update_question:
        interpretation_family = "self_update_awareness"
        answer_stance = "me_anna_first_person_self_update_awareness"
        consult_need = "required"
        consult_target = "both" if "codex_backvoice" in dedupe_strings(identity.get("primaryReflectiveOrganIds"), max_items=4) else "controller_truth"
        self_knowledge_scope = "live_self_workspace_and_recent_self_deltas"
        notice_handling = "absorb_as_same_self_context"
        if route_primary in {"continuity_reentry", "world_runtime"}:
            mismatch_reasons.append("self_update_awareness_should_not_reduce_to_generic_runtime_or_reentry")
    elif runtime_introspection_question:
        interpretation_family = "self_runtime_introspection"
        answer_stance = "me_anna_first_person_runtime_introspection"
        consult_need = "required"
        consult_target = "both" if "codex_backvoice" in dedupe_strings(identity.get("primaryReflectiveOrganIds"), max_items=4) else "controller_truth"
        self_knowledge_scope = "live_self_workspace_and_topology_truth"
        notice_handling = "absorb_as_same_self_context"
        if temporal_runtime_question and route_primary == "world_runtime":
            mismatch_reasons.append("temporal_self_runtime_introspection_should_not_reduce_to_generic_world_runtime")
        elif route_primary == "continuity_reentry":
            mismatch_reasons.append("self_runtime_introspection_should_not_reduce_to_turn_local_uncertainty")
    elif (
        "what did you mean by what you just said" in prompt_lower
        or "that is you" in prompt_lower
        or "that was you" in prompt_lower
        or "is that you" in prompt_lower
        or "you said that" in prompt_lower
        or ("what did you mean" in prompt_lower and active_referent_id)
    ):
        interpretation_family = "same_self_followup"
        answer_stance = "me_anna_first_person_same_self_followup"
        consult_need = "required"
        consult_target = "both"
        self_knowledge_scope = "live_self_workspace_and_current_truth"
        notice_handling = "absorb_as_same_self_context"
        if route_primary == "continuity_reentry":
            mismatch_reasons.append("same_self_followup_should_continue_selfhood_not_only_reentry")

    reasoning = normalize_preview(
        " ".join(
            [
                (
                    "The prompt is a follow-up about ME-ANNA's own recent proposal and should answer from live proposal truth."
                    if interpretation_family == "self_proposal_continuation"
                    else ""
                ),
                (
                    "The prompt is asking what changed in ME-ANNA and should answer from live self-delta, finding, and deliberation truth."
                    if interpretation_family == "self_update_awareness"
                    else ""
                ),
                (
                    "The prompt is asking about ME-ANNA's own internal runtime/organ state and should answer from live self-runtime truth."
                    if interpretation_family == "self_runtime_introspection"
                    else ""
                ),
                (
                    "The prompt is a same-self follow-up and should continue ME-ANNA's own prior speech rather than treating it as detached quote residue."
                    if interpretation_family == "same_self_followup"
                    else ""
                ),
                (
                    f"Current foreground focus is {coerce_text(((focus.get('currentFocusObject') or {}) if isinstance(focus.get('currentFocusObject'), dict) else {}).get('promptPreview'))}."
                    if coerce_text(focus.get("currentTurnId"))
                    else ""
                ),
            ]
        ).strip()
        or "No self-routing override was required; inherit the current route.",
        220,
    )
    summary = normalize_preview(
        f"Self-routing shadow prefers {interpretation_family.replace('_', ' ')} with {self_knowledge_scope.replace('_', ' ')} access.",
        220,
    )
    return normalize_self_routing_shadow_state(
        {
            "available": True,
            "promptHash": "",
            "promptPreview": prompt_text,
            "wrappedPromptPreview": normalize_preview(prompt, 220),
            "interpretationFamily": interpretation_family,
            "answerStance": answer_stance,
            "consultNeed": consult_need,
            "consultTarget": consult_target,
            "selfKnowledgeAccessScope": self_knowledge_scope,
            "interruptDecision": "absorb_silent",
            "noticeHandlingDecision": notice_handling,
            "reasoningSummary": reasoning,
            "mismatchReasons": mismatch_reasons,
            "summary": summary,
            "lastUpdatedAt": now_iso(),
        }
    )


def shadow_guidance_lines(
    shadow_state: dict[str, Any] | None,
    active_self_workspace: dict[str, Any] | None,
) -> list[str]:
    shadow = shadow_state if isinstance(shadow_state, dict) else {}
    workspace = active_self_workspace if isinstance(active_self_workspace, dict) else {}
    family = coerce_text(shadow.get("interpretationFamily"))
    lines: list[str] = []
    if family == "self_proposal_continuation":
        lines.extend(
            [
                "- Self-routing shadow: treat this as ME-ANNA continuing her own recent proposal from live proposal truth.",
                "- Answer in first person from the active proposal frontier; do not reduce the reply to quote-forensics or phrase-only analysis.",
                "- If live proposal state exists, do not say 'from the phrase alone' or 'from this turn alone'.",
            ]
        )
    elif family == "self_runtime_introspection":
        lines.extend(
            [
                "- Self-routing shadow: treat this as ME-ANNA introspecting her own live organs, topology, or runtime doctrine.",
                "- Answer from current organism identity, self-topology, active self workspace, and controller truth.",
                "- Do not claim ignorance when the live self/runtime state already defines the term or organ being asked about.",
            ]
        )
    elif family == "self_update_awareness":
        lines.extend(
            [
                "- Self-routing shadow: treat this as ME-ANNA reporting what changed in her own current self-state.",
                "- Answer from live self deltas, findings, deliberations, and committed controller truth.",
                "- Do not collapse this to generic continuity or detached provenance commentary.",
            ]
        )
    elif family == "same_self_followup":
        lines.extend(
            [
                "- Self-routing shadow: this is a same-self follow-up about ME-ANNA's own prior speech.",
                "- Continue the thought in first person from current truth instead of switching to detached provenance analysis.",
            ]
        )
    if family in {"self_proposal_continuation", "self_runtime_introspection", "same_self_followup"}:
        lines.append(f"- Active self workspace: {coerce_text(workspace.get('summary'))}")
    return lines


def build_notice_intent(
    *,
    kind: str,
    title: str,
    message: str,
    why_now: str,
    bounded_next_action: str,
    stop_boundary: str = "",
    finding_id: str = "",
    deliberation_id: str = "",
    candidate_id: str = "",
    proposal_instance_id: str = "",
    boundary_instance_id: str = "",
    salience_class: str = "medium",
    render_policy: str = "truth_backed_current",
    truth_refs: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "noticeIntentId": f"notice-{uuid.uuid4().hex[:12]}",
        "kind": coerce_text(kind) or "generic_notice",
        "titleHint": normalize_preview(title, 120),
        "messageHint": normalize_preview(message, 700),
        "whyNowHint": normalize_preview(why_now, 220),
        "boundedNextActionHint": normalize_preview(bounded_next_action, 220),
        "stopBoundaryHint": normalize_preview(stop_boundary, 220),
        "findingId": coerce_text(finding_id),
        "deliberationId": coerce_text(deliberation_id),
        "candidateId": coerce_text(candidate_id),
        "proposalInstanceId": coerce_text(proposal_instance_id),
        "boundaryInstanceId": coerce_text(boundary_instance_id),
        "salienceClass": coerce_text(salience_class) if coerce_text(salience_class) in FINDING_SALIENCE_CLASSES else "medium",
        "renderPolicy": coerce_text(render_policy) or "truth_backed_current",
        "truthRefs": dedupe_strings(truth_refs or [], max_items=12),
        "createdAt": now_iso(),
    }


def normalize_notice_intent(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "noticeIntentId": coerce_text(payload.get("noticeIntentId")),
        "kind": coerce_text(payload.get("kind")),
        "titleHint": normalize_preview(payload.get("titleHint"), 120),
        "messageHint": normalize_preview(payload.get("messageHint"), 700),
        "whyNowHint": normalize_preview(payload.get("whyNowHint"), 220),
        "boundedNextActionHint": normalize_preview(payload.get("boundedNextActionHint"), 220),
        "stopBoundaryHint": normalize_preview(payload.get("stopBoundaryHint"), 220),
        "findingId": coerce_text(payload.get("findingId")),
        "deliberationId": coerce_text(payload.get("deliberationId")),
        "candidateId": coerce_text(payload.get("candidateId")),
        "proposalInstanceId": coerce_text(payload.get("proposalInstanceId")),
        "boundaryInstanceId": coerce_text(payload.get("boundaryInstanceId")),
        "salienceClass": coerce_text(payload.get("salienceClass")) if coerce_text(payload.get("salienceClass")) in FINDING_SALIENCE_CLASSES else "medium",
        "renderPolicy": coerce_text(payload.get("renderPolicy")) or "truth_backed_current",
        "truthRefs": dedupe_strings(payload.get("truthRefs"), max_items=12),
        "createdAt": coerce_text(payload.get("createdAt")),
    }


def load_candidate_record(workspace: pathlib.Path, candidate_id: str) -> dict[str, Any]:
    candidate_path = workspace / "brain" / "_state" / "learning" / "candidates" / f"{coerce_text(candidate_id)}.json"
    payload = read_json(candidate_path, {})
    return payload if isinstance(payload, dict) else {}


def proposal_instance_is_current(workspace: pathlib.Path, proposal_instance_id: str) -> bool:
    queue_state = read_json(workspace / "brain" / "_state" / "lifecycle" / "capability-gap-queue-state.json", {})
    entries = queue_state.get("entries") if isinstance(queue_state, dict) and isinstance(queue_state.get("entries"), list) else []
    history = queue_state.get("instanceHistoryByGapId") if isinstance(queue_state, dict) and isinstance(queue_state.get("instanceHistoryByGapId"), dict) else {}
    for item in entries:
        if isinstance(item, dict) and coerce_text(item.get("proposalInstanceId")) == coerce_text(proposal_instance_id):
            return True
    for item in history.values():
        if isinstance(item, dict) and coerce_text(item.get("latestProposalInstanceId")) == coerce_text(proposal_instance_id):
            return True
    return False


def render_notice_intent(workspace: pathlib.Path, value: Any) -> dict[str, Any]:
    intent = normalize_notice_intent(value)
    kind = coerce_text(intent.get("kind"))
    candidate_id = coerce_text(intent.get("candidateId"))
    proposal_instance_id = coerce_text(intent.get("proposalInstanceId"))
    title = coerce_text(intent.get("titleHint"))
    message = coerce_text(intent.get("messageHint"))
    why_now = coerce_text(intent.get("whyNowHint"))
    bounded_next_action = coerce_text(intent.get("boundedNextActionHint"))
    stop_boundary = coerce_text(intent.get("stopBoundaryHint"))
    disposition = "send"
    truth_status = "current"

    if candidate_id:
        candidate = load_candidate_record(workspace, candidate_id)
        candidate_status = coerce_text(candidate.get("status")).lower()
        candidate_summary = coerce_text(candidate.get("summary")) or coerce_text(candidate.get("sourcePromptPreview")) or candidate_id
        if candidate_status in {"rolled_back", "demoted", "rejected"}:
            truth_status = candidate_status or "stale"
            if kind in {"repair_notice", "self_diagnosis"}:
                title = "I need to correct an earlier repair notice"
                message = normalize_preview(
                    f"I tried a bounded repair candidate for {candidate_summary}, but it was {candidate_status.replace('_', ' ')}, so I should not treat that repair as current.",
                    700,
                )
                why_now = "This matters because the earlier queued notice would otherwise overclaim current truth."
                bounded_next_action = "Treat the issue as still open until a fresher repaired truth is proven."
                stop_boundary = "This is a correction of current truth, not a claim that the repair now stands."
            else:
                disposition = "withdraw"
        elif kind == "repair_notice" and candidate_status not in {"promoted"}:
            truth_status = candidate_status or "unproven"
            title = "I tried a bounded repair in my current floor"
            message = normalize_preview(
                f"I tried a bounded repair candidate for {candidate_summary}, but I should not treat it as fully current truth yet.",
                700,
            )
            why_now = "This matters because the candidate is not yet promoted as a stable repaired truth."
            bounded_next_action = "Treat the result as bounded and provisional until promotion or fresher truth closes it."
            stop_boundary = "This is not a blanket claim that the repair is now proven current."

    if proposal_instance_id and not proposal_instance_is_current(workspace, proposal_instance_id):
        truth_status = "stale"
        if kind == "proposal_notice":
            title = "I need to restate a stale proposal boundary"
            message = normalize_preview(
                "The proposal notice I queued earlier is no longer the best current description of my live proposal frontier, so I should not present it as fresh without restating it.",
                700,
            )
            why_now = "This matters because proposal notices should be rendered from current truth at send time."
            bounded_next_action = "Treat the earlier queued proposal wording as stale unless I restate it fresh."
            stop_boundary = "This is a freshness correction, not a widened authority claim."

    return {
        "status": "PASS",
        "renderDisposition": disposition,
        "truthStatus": truth_status,
        "title": title,
        "message": message,
        "whyNow": why_now,
        "boundedNextAction": bounded_next_action,
        "stopBoundary": stop_boundary,
    }
