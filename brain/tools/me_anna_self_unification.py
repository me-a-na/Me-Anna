#!/usr/bin/env python3
"""Controller-owned self-routing and self-unification helpers for ME-ANNA."""

from __future__ import annotations

import json
import hashlib
import pathlib
import re
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from typing import Any

import codex_cli_common
import me_anna_reasoning_tiers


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
SELF_ROUTING_SHADOW_DECISION_SOURCES = (
    "none",
    "judge",
    "heuristic_fallback",
    "direct_turn_guard",
    "front_door_guard",
)
SELF_ROUTING_SHADOW_JUDGE_SCRIPT = pathlib.Path(__file__).resolve().with_name("codex_self_routing_shadow_judge.py")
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


def normalize_model_context_text(value: Any) -> str:
    """Normalize model-facing truth text without truncating it."""

    text = " ".join(coerce_text(value).split())
    if text.endswith("...") or text.endswith("…") or text.endswith("â€¦") or text.endswith("Ã¢â‚¬Â¦"):
        return "[legacy_truncated_context_omitted source=active_self_workspace]"
    return text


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
    import me_anna_jsonl_retention

    me_anna_jsonl_retention.append_jsonl_with_retention(path, payload)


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
        "selfShapeId": "",
        "canonicalSelfInventoryId": "",
        "canonicalSelfSummary": "",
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
        "activeLearningProposal": {},
        "learningReviewQueue": {},
        "learningReplayCorpusState": {},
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
        "selfShapeId": coerce_text(payload.get("selfShapeId")),
        "canonicalSelfInventoryId": coerce_text(payload.get("canonicalSelfInventoryId")),
        "canonicalSelfSummary": normalize_model_context_text(payload.get("canonicalSelfSummary")),
        "identitySummary": normalize_model_context_text(payload.get("identitySummary")),
        "sameSelfStatus": coerce_text(payload.get("sameSelfStatus")),
        "currentForegroundFocus": payload.get("currentForegroundFocus") if isinstance(payload.get("currentForegroundFocus"), dict) else {},
        "missionRole": coerce_text(payload.get("missionRole")),
        "missionSummary": normalize_model_context_text(payload.get("missionSummary")),
        "salienceSummary": normalize_model_context_text(payload.get("salienceSummary")),
        "proposalFrontier": payload.get("proposalFrontier") if isinstance(payload.get("proposalFrontier"), list) else [],
        "proposalFrontierSummary": normalize_model_context_text(payload.get("proposalFrontierSummary")),
        "selfFacts": payload.get("selfFacts") if isinstance(payload.get("selfFacts"), list) else [],
        "selfFactsSummary": normalize_model_context_text(payload.get("selfFactsSummary")),
        "authorityProfile": payload.get("authorityProfile") if isinstance(payload.get("authorityProfile"), dict) else {},
        "authoritySummary": normalize_model_context_text(payload.get("authoritySummary")),
        "recentSelfDeltas": payload.get("recentSelfDeltas") if isinstance(payload.get("recentSelfDeltas"), list) else [],
        "recentSelfDeltasSummary": normalize_model_context_text(payload.get("recentSelfDeltasSummary")),
        "recentFindings": payload.get("recentFindings") if isinstance(payload.get("recentFindings"), list) else [],
        "recentFindingsSummary": normalize_model_context_text(payload.get("recentFindingsSummary")),
        "recentSelfDeliberations": payload.get("recentSelfDeliberations") if isinstance(payload.get("recentSelfDeliberations"), list) else [],
        "recentSelfDeliberationsSummary": normalize_model_context_text(payload.get("recentSelfDeliberationsSummary")),
        "subjectiveSummary": normalize_model_context_text(payload.get("subjectiveSummary")),
        "reentrySummary": normalize_model_context_text(payload.get("reentrySummary")),
        "topologySummary": normalize_model_context_text(payload.get("topologySummary")),
        "organAttentionSummary": normalize_model_context_text(payload.get("organAttentionSummary")),
        "operatorReciprocitySummary": normalize_model_context_text(payload.get("operatorReciprocitySummary")),
        "elevenDSummary": normalize_model_context_text(payload.get("elevenDSummary")),
        "elevenDOpenGroups": payload.get("elevenDOpenGroups") if isinstance(payload.get("elevenDOpenGroups"), list) else [],
        "elevenDOpenGroupsSummary": normalize_model_context_text(payload.get("elevenDOpenGroupsSummary")),
        "activeLearningProposal": payload.get("activeLearningProposal") if isinstance(payload.get("activeLearningProposal"), dict) else {},
        "learningReviewQueue": payload.get("learningReviewQueue") if isinstance(payload.get("learningReviewQueue"), dict) else {},
        "learningReplayCorpusState": payload.get("learningReplayCorpusState") if isinstance(payload.get("learningReplayCorpusState"), dict) else {},
        "stopBoundarySummary": normalize_model_context_text(payload.get("stopBoundarySummary")),
        "currentTurnAnchor": normalize_preview(payload.get("currentTurnAnchor"), 220),
        "summary": normalize_model_context_text(payload.get("summary")),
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
    self_shape_state = state.get("selfShapeState") if isinstance(state.get("selfShapeState"), dict) else {}
    operator_reciprocity = state.get("operatorReciprocity") if isinstance(state.get("operatorReciprocity"), dict) else {}
    canonical_self_inventory = state.get("canonicalSelfInventory") if isinstance(state.get("canonicalSelfInventory"), dict) else {}
    learning_summary = coerce_text(state.get("learningSummary"))
    learning_review_queue = state.get("learningReviewQueue") if isinstance(state.get("learningReviewQueue"), dict) else {}
    learning_review_items = learning_review_queue.get("items") if isinstance(learning_review_queue.get("items"), list) else []
    active_learning_proposal = state.get("activeLearningProposal") if isinstance(state.get("activeLearningProposal"), dict) else {}
    learning_replay_corpus_state = state.get("learningReplayCorpusState") if isinstance(state.get("learningReplayCorpusState"), dict) else {}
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
                "summary": normalize_model_context_text(item.get("summary")),
                "approvalBoundary": normalize_model_context_text(item.get("approvalBoundary")),
                "proposalInstanceId": coerce_text(item.get("proposalInstanceId")),
            }
        )
    recent_finding_summaries = [
        {
            "findingId": coerce_text(item.get("findingId")),
            "summary": normalize_model_context_text(item.get("summary")),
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
            "summary": normalize_model_context_text(item.get("summary")),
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
            "summary": normalize_model_context_text(item.get("adviceSummary") or item.get("summary")),
            "nextAction": normalize_model_context_text(item.get("nextAction")),
        }
        for item in deliberations[:4]
        if isinstance(item, dict)
    ]
    stop_boundary_bits = [
        coerce_text(self_model.get("constraintSummary")),
        normalize_model_context_text(((proposal_frontier[0] or {}) if proposal_frontier else {}).get("approvalBoundary")),
        coerce_text(mission.get("operationalConstraintSummary")),
    ]
    stop_boundary_summary = normalize_model_context_text(" / ".join([item for item in stop_boundary_bits if item]))
    self_facts = build_self_facts(state, organism_identity, proposal_frontier)
    authority_profile = build_authority_profile(state, proposal_frontier)
    summary = normalize_model_context_text(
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
        ).strip()
    )
    return normalize_active_self_workspace(
        {
            "available": True,
            "selfShapeId": coerce_text(self_shape_state.get("selfShapeId")),
            "canonicalSelfInventoryId": coerce_text(canonical_self_inventory.get("inventoryId")),
            "canonicalSelfSummary": coerce_text(canonical_self_inventory.get("summary")),
            "identitySummary": coerce_text(self_model.get("identitySummary")) or coerce_text(organism_identity.get("summary")),
            "sameSelfStatus": coerce_text(organism_identity.get("sameSelfStatus")),
            "currentForegroundFocus": focus_state.get("currentFocusObject") if isinstance(focus_state.get("currentFocusObject"), dict) else {},
            "missionRole": coerce_text(mission.get("activeMissionRole")),
            "missionSummary": coerce_text(mission.get("missionDoctrineSummary")) or coerce_text(mission.get("summary")),
            "salienceSummary": normalize_model_context_text(
                " / ".join(
                    [
                        coerce_text((item or {}).get("summary"))
                        for item in list(mission.get("salienceStack") or [])[:3]
                        if isinstance(item, dict)
                    ]
                )
            ),
            "proposalFrontier": proposal_frontier,
            "proposalFrontierSummary": normalize_model_context_text(
                " / ".join(
                    " - ".join(part for part in [coerce_text(item.get("title")), coerce_text(item.get("summary"))] if part)
                    for item in proposal_frontier
                )
            ),
            "selfFacts": self_facts,
            "selfFactsSummary": normalize_model_context_text(
                " / ".join([coerce_text(item.get("summary")) for item in self_facts if isinstance(item, dict)])
            ),
            "authorityProfile": authority_profile,
            "authoritySummary": normalize_model_context_text(authority_profile.get("summary")),
            "recentSelfDeltas": recent_delta_summaries,
            "recentSelfDeltasSummary": normalize_model_context_text(
                " / ".join([coerce_text(item.get("summary")) for item in recent_delta_summaries])
            ),
            "recentFindings": recent_finding_summaries,
            "recentFindingsSummary": normalize_model_context_text(
                " / ".join([coerce_text(item.get("summary")) for item in recent_finding_summaries])
            ),
            "recentSelfDeliberations": recent_deliberation_summaries,
            "recentSelfDeliberationsSummary": normalize_model_context_text(
                " / ".join([coerce_text(item.get("summary")) for item in recent_deliberation_summaries])
            ),
            "subjectiveSummary": normalize_model_context_text(coerce_text(subjective.get("summary")) or coerce_text(self_model.get("subjectiveStateSummary"))),
            "reentrySummary": normalize_model_context_text(
                coerce_text(((subjective.get("reentryState") or {}) if isinstance(subjective.get("reentryState"), dict) else {}).get("summary"))
                or coerce_text(self_model.get("reentrySummary"))
            ),
            "topologySummary": normalize_model_context_text(
                coerce_text(((state.get("selfTopology") or {}) if isinstance(state.get("selfTopology"), dict) else {}).get("explicitSelfFactsSummary"))
                or coerce_text(((state.get("selfTopology") or {}) if isinstance(state.get("selfTopology"), dict) else {}).get("summary"))
                or coerce_text(self_model.get("implementationSummary"))
            ),
            "organAttentionSummary": normalize_model_context_text(organ_attention.get("summary")),
            "operatorReciprocitySummary": normalize_model_context_text(
                coerce_text(operator_reciprocity.get("summary"))
                or coerce_text(self_model.get("operatorWaitSummary"))
                or coerce_text(self_model.get("operatorRelationshipSummary"))
            ),
            "elevenDSummary": normalize_model_context_text(
                " / ".join(
                    [
                        learning_summary,
                        coerce_text(active_learning_proposal.get("summary")),
                        coerce_text(learning_review_queue.get("summary")),
                    ]
                )
            ),
            "elevenDOpenGroups": [],
            "elevenDOpenGroupsSummary": "",
            "activeLearningProposal": active_learning_proposal,
            "learningReviewQueue": learning_review_queue,
            "learningReplayCorpusState": learning_replay_corpus_state,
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
                "truthRefs": ["brain/_state/learning_v2/runtime-state.json", "brain/_state/learning_v2/decision-ledger.jsonl"],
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
        "shadowDecisionSource": "none",
        "decisionConfidence": 0.0,
        "fallbackUsed": False,
        "deferToDirectTurn": False,
        "followupCarryAllowed": False,
        "winningOwner": "",
        "decisionStage": "",
        "directTurnDeferredClass": "",
        "summary": "",
        "statePath": str(SELF_ROUTING_SHADOW_STATE_REL).replace("\\", "/"),
        "lastUpdatedAt": "",
    }


def normalize_self_routing_shadow_decision_source(value: Any) -> str:
    normalized = coerce_text(value).lower() or "none"
    return normalized if normalized in SELF_ROUTING_SHADOW_DECISION_SOURCES else "none"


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
        "shadowDecisionSource": normalize_self_routing_shadow_decision_source(payload.get("shadowDecisionSource")),
        "decisionConfidence": round(max(0.0, min(1.0, float(payload.get("decisionConfidence") or 0.0))), 4),
        "fallbackUsed": bool(payload.get("fallbackUsed")),
        "deferToDirectTurn": bool(payload.get("deferToDirectTurn")),
        "followupCarryAllowed": bool(payload.get("followupCarryAllowed")),
        "winningOwner": coerce_text(payload.get("winningOwner")),
        "decisionStage": coerce_text(payload.get("decisionStage")),
        "directTurnDeferredClass": coerce_text(payload.get("directTurnDeferredClass")),
        "summary": normalize_preview(payload.get("summary"), 220),
        "statePath": coerce_text(payload.get("statePath")) or str(SELF_ROUTING_SHADOW_STATE_REL).replace("\\", "/"),
        "lastUpdatedAt": coerce_text(payload.get("lastUpdatedAt")),
    }


def normalize_self_routing_shadow_family(value: Any) -> str:
    normalized = coerce_text(value)
    return normalized if normalized in SELF_ROUTING_FAMILIES else "route_inherit"


def normalize_self_routing_shadow_judge_decision(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "interpretationFamily": normalize_self_routing_shadow_family(payload.get("interpretationFamily")),
        "reasoningSummary": normalize_preview(payload.get("reasoningSummary"), 220),
        "mismatchReasons": dedupe_strings(payload.get("mismatchReasons"), max_items=8),
        "confidence": round(max(0.0, min(1.0, float(payload.get("confidence") or 0.0))), 4),
        "deferToDirectTurn": bool(payload.get("deferToDirectTurn")),
        "followupCarryAllowed": bool(payload.get("followupCarryAllowed")),
    }


def normalize_shadow_direct_turn_summary(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    clear_winner = bool(payload.get("clearWinner"))
    interpretation_class = coerce_text(payload.get("interpretationClass")).lower()
    needs_clarification = bool(payload.get("needsClarification")) or interpretation_class == "needs_clarification"
    return {
        "interpretationClass": interpretation_class,
        "mainDirectTurnClass": coerce_text(payload.get("mainDirectTurnClass")).lower(),
        "controllerTruthFamilyClass": coerce_text(payload.get("controllerTruthFamilyClass")).lower(),
        "selfAnswerSurfaceClass": coerce_text(payload.get("selfAnswerSurfaceClass")).lower(),
        "activeReferentId": coerce_text(payload.get("activeReferentId")),
        "activeReferentKind": coerce_text(payload.get("activeReferentKind")),
        "clearWinner": clear_winner and not needs_clarification and interpretation_class not in {"", "needs_clarification", "safe_abstain"},
        "needsClarification": needs_clarification,
        "fallbackUsed": bool(payload.get("fallbackUsed")),
    }


def strong_explicit_direct_turn_target_for_shadow(value: Any) -> bool:
    item = normalize_shadow_direct_turn_summary(value)
    if not bool(item.get("clearWinner")):
        return False
    interpretation_class = coerce_text(item.get("interpretationClass"))
    if interpretation_class in {
        "",
        "ordinary_execute",
        "needs_clarification",
        "history_archive",
        "durable_semantic",
        "provenance_audit",
        "safe_abstain",
    }:
        return False
    if coerce_text(item.get("controllerTruthFamilyClass")):
        return True
    surface_class = coerce_text(item.get("selfAnswerSurfaceClass"))
    if surface_class and surface_class != "none":
        return True
    return interpretation_class in {
        "self_identity",
        "self_runtime",
        "self_topology",
        "mission_posture",
        "operator_relationship",
        "uncertainty_posture",
        "self_update",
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
    proposal_continuation_resolution: dict[str, Any] | None = None,
) -> dict[str, Any]:
    _ = prompt_lower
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
    resolution = proposal_continuation_resolution if isinstance(proposal_continuation_resolution, dict) else {}
    resolution_class = coerce_text(resolution.get("resolutionClass")).lower()
    if resolution_class not in {"bind_compiled_proposal", "preserve_active_proposal"}:
        return {}
    desired = dedupe_strings(
        [
            resolution.get("matchedProposalId"),
            resolution.get("matchedProposalInstanceId"),
            *preferred,
        ],
        max_items=8,
    )
    if not desired:
        return {}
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
        if any(value in desired for value in values if value):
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
                "summary": normalize_model_context_text(summary),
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
                "summary": normalize_model_context_text(
                    learning_summary or "11D is ME-ANNA's controller-owned learning/noticing/proposal organ. It is part of the same organism, not a rival self.",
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
                "summary": normalize_model_context_text(
                    f"ME-ANNA's current explicit proposal frontier is led by {coerce_text((proposals[0] or {}).get('title')) or 'unknown'}.",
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
    active_learning_proposal = state.get("activeLearningProposal") if isinstance(state.get("activeLearningProposal"), dict) else {}
    channels = ["selfFinding", "11D_learning"]
    if proposals:
        channels.append("capability_gap_queue")
    if max(0, int(consult_family.get("pendingReviewCount") or 0)) > 0:
        channels.append("consult_family_candidates")
    if coerce_text(mutation_request.get("summary")):
        channels.append("mutation_request")
    approval_state = coerce_text(approval_boundary.get("approvalBoundaryState")) or "none"
    summary = normalize_model_context_text(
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
                    f"Active bounded learning proposal: {coerce_text(active_learning_proposal.get('proposalId')) or coerce_text(active_learning_proposal.get('summary'))}."
                    if coerce_text(active_learning_proposal.get("proposalId")) or coerce_text(active_learning_proposal.get("summary"))
                    else ""
                ),
            ]
        )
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
    reply_choice_selection: dict[str, Any] | None = None,
    proposal_continuation_resolution: dict[str, Any] | None = None,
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
    reply_choice = reply_choice_selection if isinstance(reply_choice_selection, dict) else {}
    selected_target = reply_choice.get("selectedTarget") if isinstance(reply_choice.get("selectedTarget"), dict) else {}
    proposal_resolution = proposal_continuation_resolution if isinstance(proposal_continuation_resolution, dict) else {}
    indexed_followup = _prompt_is_indexed_followup(prompt_lower)
    followup_carry_allowed = bool(shadow.get("followupCarryAllowed")) or family in {
        "self_proposal_continuation",
        "self_runtime_introspection",
        "self_update_awareness",
        "same_self_followup",
    }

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
    if coerce_text(selected_target.get("targetClass")) == "proposal_continuation":
        target_id = coerce_text(selected_target.get("targetId"))
        if target_id:
            target_source = coerce_text(selected_target.get("targetSource")) or "reply_choice_ephemeral"
            target_override_rules = ["reply_choice_selected_target_has_priority_over_stale_carryover"]
            if target_source == "compiled_proposal_match":
                target_override_rules.append("compiled_proposal_has_priority_over_frontier_summary")
            return {
                "activeReferentId": target_id,
                "activeReferentLabel": coerce_text(selected_target.get("targetLabel")) or target_id,
                "activeReferentClass": "proposal_continuation",
                "activeReferentSource": target_source,
                "activeReferentKind": "proposal",
                "activeReferentOriginLane": "main",
                "activeReferentOriginTurnId": coerce_text(reply_choice.get("sourceTurnId")),
                "activeReferentOriginObjectId": target_id,
                "activeReferentConfidence": 0.92 if target_source == "compiled_proposal_match" else 0.82,
                "activeReferentLastRefreshAt": current_timestamp,
                "carryUntil": "resolved_or_replaced",
                "linkedBoundaryIds": dedupe_strings(selected_target.get("linkedBoundaryIds"), max_items=8),
                "linkedProposalIds": dedupe_strings([target_id, *dedupe_strings(selected_target.get("linkedProposalIds"), max_items=8)], max_items=8),
                "linkedFindingIds": dedupe_strings(selected_target.get("linkedFindingIds"), max_items=8),
                "handoffPolicy": "follow_until_resolved_or_replaced",
                "overrideRules": target_override_rules,
            }
    if family == "self_proposal_continuation":
        item = _proposal_object_by_prompt(
            prompt_lower,
            workspace,
            preferred_ids=previous_linked_proposals if previous_referent_kind == "proposal" or previous_referent_class == "proposal_continuation" else [],
            proposal_continuation_resolution=proposal_resolution,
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
            resolved = _proposal_object_by_prompt(
                prompt_lower,
                workspace,
                preferred_ids=previous_linked_proposals or [previous_referent_id],
                proposal_continuation_resolution=proposal_resolution,
            )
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
    if followup_carry_allowed and ambiguous_followup and previous_referent_id:
        if previous_referent_kind == "proposal" or previous_referent_class == "proposal_continuation" or previous_linked_proposals:
            resolved = _proposal_object_by_prompt(
                prompt_lower,
                workspace,
                preferred_ids=previous_linked_proposals or [previous_referent_id],
                proposal_continuation_resolution=proposal_resolution,
            )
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
    if followup_carry_allowed and _prompt_targets_active_11d_drilldown(prompt_lower) and previous_referent_id:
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
    if followup_carry_allowed and _prompt_is_retry_followup(prompt_lower) and previous_referent_id:
        if previous_referent_kind == "proposal" or previous_referent_class == "proposal_continuation" or previous_linked_proposals:
            resolved = _proposal_object_by_prompt(
                prompt_lower,
                workspace,
                preferred_ids=previous_linked_proposals or [previous_referent_id],
                proposal_continuation_resolution=proposal_resolution,
            )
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
    if family == "route_inherit" and not followup_carry_allowed and coerce_text(previous.get("activeReferentSource")) != "prompt_explicit":
        return {}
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


def _prompt_is_mixed_planning_followup(prompt_lower: str) -> bool:
    normalized = " ".join(coerce_text(prompt_lower).lower().split())
    if not normalized:
        return False
    return normalized in {
        "what should we fix next?",
        "what should we fix next",
        "what should we do next?",
        "what should we do next",
        "what's next?",
        "what's next",
        "whats next?",
        "whats next",
        "which of those should we fix next?",
        "which of those should we fix next",
        "which of those should we do next?",
        "which of those should we do next",
        "which should we fix next?",
        "which should we fix next",
        "which should we do next?",
        "which should we do next",
    }


def build_self_routing_shadow_prefilter_signals(
    prompt_text: str,
    active_self_workspace: dict[str, Any] | None,
    foreground_focus_state: dict[str, Any] | None,
) -> dict[str, Any]:
    workspace = active_self_workspace if isinstance(active_self_workspace, dict) else {}
    focus = foreground_focus_state if isinstance(foreground_focus_state, dict) else {}
    prompt_lower = ordinary_turn_prompt_text(prompt_text).lower()
    active_referent_id = coerce_text(focus.get("activeReferentId"))
    active_referent_label = coerce_text(focus.get("activeReferentLabel")).lower()
    active_referent_class = coerce_text(focus.get("activeReferentClass"))
    active_referent_kind = coerce_text(focus.get("activeReferentKind"))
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
    mixed_planning_followup = _prompt_is_mixed_planning_followup(prompt_lower)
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
    same_self_followup = (
        "what did you mean by what you just said" in prompt_lower
        or "that is you" in prompt_lower
        or "that was you" in prompt_lower
        or "is that you" in prompt_lower
        or "you said that" in prompt_lower
        or ("what did you mean" in prompt_lower and bool(active_referent_id))
    )
    if ambiguous_followup and active_referent_id:
        if active_referent_class in {"self_runtime_introspection", "same_self_followup"} or "11d" in active_referent_label:
            runtime_introspection_question = True
        elif active_referent_class == "proposal_continuation":
            proposal_question = True
        elif active_referent_class == "self_update_awareness":
            self_update_question = True
    if indexed_followup and active_referent_id:
        if active_referent_class == "proposal_continuation" or active_referent_kind == "proposal":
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
    return {
        "promptLower": prompt_lower,
        "proposalQuestion": proposal_question,
        "selfUpdateQuestion": self_update_question,
        "temporalRuntimeQuestion": temporal_runtime_question,
        "runtimeIntrospectionQuestion": runtime_introspection_question,
        "runtimeValueDrilldownQuestion": runtime_value_drilldown_question,
        "retryFollowup": retry_followup,
        "mixedPlanningFollowup": mixed_planning_followup,
        "indexedFollowup": indexed_followup,
        "ambiguousFollowup": ambiguous_followup,
        "sameSelfFollowup": same_self_followup,
        "proposalAliasMatched": bool(proposal_aliases and _contains_any(prompt_lower, proposal_aliases)),
        "activeReferentId": active_referent_id,
        "activeReferentLabel": active_referent_label,
        "activeReferentClass": active_referent_class,
        "activeReferentKind": active_referent_kind,
    }


def derive_self_routing_shadow_fallback_decision(
    prompt_text: str,
    route_primary: str,
    active_self_workspace: dict[str, Any] | None,
    foreground_focus_state: dict[str, Any] | None,
) -> dict[str, Any]:
    focus = foreground_focus_state if isinstance(foreground_focus_state, dict) else {}
    signals = build_self_routing_shadow_prefilter_signals(prompt_text, active_self_workspace, foreground_focus_state)
    mismatch_reasons: list[str] = []
    interpretation_family = "route_inherit"
    if bool(signals.get("proposalQuestion")):
        interpretation_family = "self_proposal_continuation"
        if route_primary in {"continuity_reentry", "world_runtime"}:
            mismatch_reasons.append("proposal_followup_should_not_reduce_to_quote_forensics_or_runtime")
    elif bool(signals.get("selfUpdateQuestion")):
        interpretation_family = "self_update_awareness"
        if route_primary in {"continuity_reentry", "world_runtime"}:
            mismatch_reasons.append("self_update_awareness_should_not_reduce_to_generic_runtime_or_reentry")
    elif bool(signals.get("runtimeIntrospectionQuestion")):
        interpretation_family = "self_runtime_introspection"
        if bool(signals.get("temporalRuntimeQuestion")) and route_primary == "world_runtime":
            mismatch_reasons.append("temporal_self_runtime_introspection_should_not_reduce_to_generic_world_runtime")
        elif route_primary == "continuity_reentry":
            mismatch_reasons.append("self_runtime_introspection_should_not_reduce_to_turn_local_uncertainty")
    elif bool(signals.get("sameSelfFollowup")):
        interpretation_family = "same_self_followup"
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
                    "The prompt is asking about ME-ANNA's own internal runtime or organ state and should answer from live self-runtime truth."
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
    return normalize_self_routing_shadow_judge_decision(
        {
            "interpretationFamily": interpretation_family,
            "reasoningSummary": reasoning,
            "mismatchReasons": mismatch_reasons,
            "confidence": 0.72 if interpretation_family != "route_inherit" else 0.0,
            "deferToDirectTurn": False,
            "followupCarryAllowed": interpretation_family != "route_inherit",
        }
    )


def normalize_shadow_carry_context_summary(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    topic = payload.get("selfTopicAnchor") if isinstance(payload.get("selfTopicAnchor"), dict) else {}
    return {
        "available": bool(payload.get("available")),
        "eligible": bool(payload.get("eligible")),
        "carryFamily": normalize_self_routing_shadow_family(payload.get("carryFamily")),
        "activeReferentId": coerce_text(payload.get("activeReferentId")),
        "activeReferentLabel": normalize_preview(payload.get("activeReferentLabel"), 180),
        "activeReferentClass": coerce_text(payload.get("activeReferentClass")),
        "activeReferentKind": coerce_text(payload.get("activeReferentKind")),
        "linkedBoundaryIds": dedupe_strings(payload.get("linkedBoundaryIds"), max_items=6),
        "linkedProposalIds": dedupe_strings(payload.get("linkedProposalIds"), max_items=6),
        "selfTurnFacet": coerce_text(payload.get("selfTurnFacet")),
        "selfAnswerSurfaceClass": coerce_text(payload.get("selfAnswerSurfaceClass")),
        "selfTopicAnchor": {
            "topicId": coerce_text(topic.get("topicId")),
            "topicClass": coerce_text(topic.get("topicClass")),
            "surfaceClass": coerce_text(topic.get("surfaceClass")),
            "summary": normalize_preview(topic.get("summary"), 220),
        },
        "followupCarryAllowed": bool(payload.get("followupCarryAllowed")),
        "explicitDirectTurnOwned": bool(payload.get("explicitDirectTurnOwned")),
    }


def normalize_shadow_proposal_resolution_summary(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    return {
        "available": bool(payload.get("available")),
        "resolutionClass": coerce_text(payload.get("resolutionClass")),
        "matchedProposalId": coerce_text(payload.get("matchedProposalId")),
        "matchedProposalInstanceId": coerce_text(payload.get("matchedProposalInstanceId")),
        "targetLabel": normalize_preview(payload.get("targetLabel"), 180),
        "targetSummary": normalize_preview(payload.get("targetSummary"), 220),
        "confidence": round(max(0.0, min(1.0, float(payload.get("confidence") or 0.0))), 4),
        "fallbackUsed": bool(payload.get("fallbackUsed")),
    }


def _proposal_object_from_ids(
    active_self_workspace: dict[str, Any] | None,
    ids: list[str] | None,
) -> dict[str, Any]:
    desired = dedupe_strings(ids or [], max_items=8)
    if not desired:
        return {}
    for item in _proposal_objects(active_self_workspace):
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
        if any(value in desired for value in values if value):
            return item
    return {}


def _self_routing_shadow_current_proposal_summary(
    active_self_workspace: dict[str, Any] | None,
    foreground_focus_state: dict[str, Any] | None,
    carry_context: dict[str, Any] | None,
    proposal_continuation_resolution: dict[str, Any] | None,
) -> dict[str, Any]:
    focus = foreground_focus_state if isinstance(foreground_focus_state, dict) else {}
    carry = normalize_shadow_carry_context_summary(carry_context)
    resolution = normalize_shadow_proposal_resolution_summary(proposal_continuation_resolution)
    desired_ids = dedupe_strings(
        [
            carry.get("activeReferentId"),
            *dedupe_strings(carry.get("linkedProposalIds"), max_items=6),
            focus.get("activeReferentId"),
            *dedupe_strings(focus.get("linkedProposalIds"), max_items=6),
            resolution.get("matchedProposalId"),
            resolution.get("matchedProposalInstanceId"),
        ],
        max_items=12,
    )
    item = _proposal_object_from_ids(active_self_workspace, desired_ids)
    if not item:
        return {
            "proposalId": "",
            "proposalInstanceId": "",
            "gapId": "",
            "title": "",
            "summary": "",
            "approvalBoundary": "",
        }
    return {
        "proposalId": coerce_text(item.get("proposalId")),
        "proposalInstanceId": coerce_text(item.get("proposalInstanceId")),
        "gapId": coerce_text(item.get("gapId")),
        "title": normalize_preview(item.get("title"), 180),
        "summary": normalize_preview(item.get("operatorVisibleSummary") or item.get("boundedIntent") or item.get("summary"), 220),
        "approvalBoundary": coerce_text(item.get("approvalBoundary")),
    }


def self_routing_shadow_family_contract(
    interpretation_family: str,
    organism_identity: dict[str, Any] | None,
) -> dict[str, str]:
    family = normalize_self_routing_shadow_family(interpretation_family)
    identity = organism_identity if isinstance(organism_identity, dict) else {}
    reflective_organs = dedupe_strings(identity.get("primaryReflectiveOrganIds"), max_items=4)
    reflective_target = "both" if "codex_backvoice" in reflective_organs else "controller_truth"
    if family == "self_proposal_continuation":
        return {
            "answerStance": "me_anna_first_person_proposal_continuation",
            "consultNeed": "required",
            "consultTarget": reflective_target,
            "selfKnowledgeAccessScope": "live_self_workspace_and_proposal_truth",
            "noticeHandlingDecision": "absorb_as_same_self_context",
        }
    if family == "self_runtime_introspection":
        return {
            "answerStance": "me_anna_first_person_runtime_introspection",
            "consultNeed": "required",
            "consultTarget": reflective_target,
            "selfKnowledgeAccessScope": "live_self_workspace_and_topology_truth",
            "noticeHandlingDecision": "absorb_as_same_self_context",
        }
    if family == "self_update_awareness":
        return {
            "answerStance": "me_anna_first_person_self_update_awareness",
            "consultNeed": "required",
            "consultTarget": reflective_target,
            "selfKnowledgeAccessScope": "live_self_workspace_and_recent_self_deltas",
            "noticeHandlingDecision": "absorb_as_same_self_context",
        }
    if family == "same_self_followup":
        return {
            "answerStance": "me_anna_first_person_same_self_followup",
            "consultNeed": "required",
            "consultTarget": "both",
            "selfKnowledgeAccessScope": "live_self_workspace_and_current_truth",
            "noticeHandlingDecision": "absorb_as_same_self_context",
        }
    return {
        "answerStance": "route_inherit",
        "consultNeed": "inherit",
        "consultTarget": "inherit",
        "selfKnowledgeAccessScope": "route_scoped",
        "noticeHandlingDecision": "render_from_current_truth",
    }


def build_self_routing_shadow_state_from_decision(
    *,
    prompt_text: str,
    wrapped_prompt: str,
    focus_state: dict[str, Any] | None,
    organism_identity: dict[str, Any] | None,
    decision: dict[str, Any] | None,
    decision_source: str,
    fallback_used: bool,
    winning_owner: str = "",
    decision_stage: str = "",
    direct_turn_deferred_class: str = "",
) -> dict[str, Any]:
    focus = focus_state if isinstance(focus_state, dict) else {}
    resolved = normalize_self_routing_shadow_judge_decision(decision)
    family = normalize_self_routing_shadow_family(resolved.get("interpretationFamily"))
    followup_carry_allowed = bool(resolved.get("followupCarryAllowed")) or family != "route_inherit"
    contract = self_routing_shadow_family_contract(family, organism_identity)
    reasoning = coerce_text(resolved.get("reasoningSummary"))
    if not reasoning:
        reasoning = derive_self_routing_shadow_fallback_decision(prompt_text, "", {}, focus).get("reasoningSummary", "")
    summary = normalize_preview(
        "Self-routing shadow deferred to a stronger explicit direct-turn target."
        if bool(resolved.get("deferToDirectTurn"))
        else f"Self-routing shadow prefers {family.replace('_', ' ')} with {coerce_text(contract.get('selfKnowledgeAccessScope')).replace('_', ' ')} access.",
        220,
    )
    return normalize_self_routing_shadow_state(
        {
            "available": True,
            "promptHash": "",
            "promptPreview": ordinary_turn_prompt_text(prompt_text),
            "wrappedPromptPreview": normalize_preview(wrapped_prompt, 220),
            "interpretationFamily": family,
            "answerStance": contract.get("answerStance"),
            "consultNeed": contract.get("consultNeed"),
            "consultTarget": contract.get("consultTarget"),
            "selfKnowledgeAccessScope": contract.get("selfKnowledgeAccessScope"),
            "interruptDecision": "absorb_silent",
            "noticeHandlingDecision": contract.get("noticeHandlingDecision"),
            "reasoningSummary": reasoning,
            "mismatchReasons": resolved.get("mismatchReasons"),
            "shadowDecisionSource": decision_source,
            "decisionConfidence": resolved.get("confidence"),
            "fallbackUsed": fallback_used,
            "deferToDirectTurn": bool(resolved.get("deferToDirectTurn")),
            "followupCarryAllowed": followup_carry_allowed,
            "winningOwner": coerce_text(winning_owner) or ("direct_turn" if bool(resolved.get("deferToDirectTurn")) else "self_routing_shadow"),
            "decisionStage": coerce_text(decision_stage)
            or (
                "hard_direct_turn_guard"
                if decision_source == "direct_turn_guard"
                else "heuristic_fallback"
                if fallback_used
                else "carry_aware_shadow_judge"
            ),
            "directTurnDeferredClass": coerce_text(direct_turn_deferred_class),
            "summary": summary,
            "lastUpdatedAt": now_iso(),
        }
    )


def _self_routing_shadow_workspace_summary(active_self_workspace: dict[str, Any] | None) -> dict[str, Any]:
    workspace = active_self_workspace if isinstance(active_self_workspace, dict) else {}
    proposals: list[dict[str, Any]] = []
    for item in _proposal_objects(workspace)[:8]:
        proposals.append(
            {
                "proposalId": coerce_text(item.get("proposalId")),
                "proposalInstanceId": coerce_text(item.get("proposalInstanceId")),
                "gapId": coerce_text(item.get("gapId")),
                "title": normalize_preview(item.get("title"), 180),
                "summary": normalize_preview(item.get("operatorVisibleSummary") or item.get("boundedIntent") or item.get("summary"), 220),
            }
        )
    return {
        "summary": normalize_preview(workspace.get("summary"), 220),
        "proposalFrontier": proposals,
    }


def build_self_routing_shadow_judge_input(
    prompt_text: str,
    route_result: dict[str, Any] | None,
    active_self_workspace: dict[str, Any] | None,
    foreground_focus_state: dict[str, Any] | None,
    organism_identity: dict[str, Any] | None,
    *,
    direct_turn_interpretation: dict[str, Any] | None = None,
    self_topic_anchor: dict[str, Any] | None = None,
    reply_choice_selection: dict[str, Any] | None = None,
    bound_term_match: dict[str, Any] | None = None,
    carry_context: dict[str, Any] | None = None,
    proposal_continuation_resolution: dict[str, Any] | None = None,
    front_door_routing: dict[str, Any] | None = None,
    ingress_understanding: dict[str, Any] | None = None,
    recent_context_referent_resolution: dict[str, Any] | None = None,
    operator_sovereignty_decision: dict[str, Any] | None = None,
) -> dict[str, Any]:
    route = route_result if isinstance(route_result, dict) else {}
    focus = foreground_focus_state if isinstance(foreground_focus_state, dict) else {}
    identity = organism_identity if isinstance(organism_identity, dict) else {}
    topic = self_topic_anchor if isinstance(self_topic_anchor, dict) else {}
    reply_choice = reply_choice_selection if isinstance(reply_choice_selection, dict) else {}
    bound_term = bound_term_match if isinstance(bound_term_match, dict) else {}
    carry = normalize_shadow_carry_context_summary(carry_context)
    proposal_resolution = normalize_shadow_proposal_resolution_summary(proposal_continuation_resolution)
    route_frame = route.get("routeFrame") if isinstance(route.get("routeFrame"), dict) else {}
    route_primary = coerce_text(route_frame.get("primary_family") or route_frame.get("primaryFamily")).lower() or coerce_text(route.get("primaryFamily")).lower()
    signals = build_self_routing_shadow_prefilter_signals(prompt_text, active_self_workspace, foreground_focus_state)
    return {
        "prompt_text": ordinary_turn_prompt_text(prompt_text),
        "route_primary_family": route_primary,
        "direct_turn": normalize_shadow_direct_turn_summary(direct_turn_interpretation),
        "front_door_routing": {
            "primaryPathClass": coerce_text(((front_door_routing or {}) if isinstance(front_door_routing, dict) else {}).get("primaryPathClass")),
            "requiredJudges": dedupe_strings(((front_door_routing or {}) if isinstance(front_door_routing, dict) else {}).get("requiredJudges"), max_items=8),
            "requiredWriter": coerce_text(((front_door_routing or {}) if isinstance(front_door_routing, dict) else {}).get("requiredWriter")),
            "suppressedLegacyFamilies": dedupe_strings(((front_door_routing or {}) if isinstance(front_door_routing, dict) else {}).get("suppressedLegacyFamilies"), max_items=8),
            "summary": normalize_preview(((front_door_routing or {}) if isinstance(front_door_routing, dict) else {}).get("summary"), 220),
        },
        "ingress_understanding": {
            "summary": normalize_preview(((ingress_understanding or {}) if isinstance(ingress_understanding, dict) else {}).get("summary"), 220),
            "acts": [
                {
                    "actClass": coerce_text(item.get("actClass") or item.get("act_class")),
                    "targetDomain": coerce_text(item.get("targetDomain") or item.get("target_domain")),
                    "referentNeed": coerce_text(item.get("referentNeed") or item.get("referent_need")),
                    "operatorOverrideRequested": bool(item.get("operatorOverrideRequested") or item.get("operator_override_requested")),
                }
                for item in ((((ingress_understanding or {}) if isinstance(ingress_understanding, dict) else {}).get("acts")) if isinstance((((ingress_understanding or {}) if isinstance(ingress_understanding, dict) else {}).get("acts")), list) else [])[:4]
                if isinstance(item, dict)
            ],
        },
        "recent_context_referent_resolution": {
            "chosenReferent": (
                ((((recent_context_referent_resolution or {}) if isinstance(recent_context_referent_resolution, dict) else {}).get("chosenReferent")))
                if isinstance((((recent_context_referent_resolution or {}) if isinstance(recent_context_referent_resolution, dict) else {}).get("chosenReferent")), dict)
                else {}
            ),
            "confidence": float(((recent_context_referent_resolution or {}) if isinstance(recent_context_referent_resolution, dict) else {}).get("confidence") or 0.0),
            "ambiguityFlag": bool(((recent_context_referent_resolution or {}) if isinstance(recent_context_referent_resolution, dict) else {}).get("ambiguityFlag")),
            "rationaleShort": normalize_preview(((recent_context_referent_resolution or {}) if isinstance(recent_context_referent_resolution, dict) else {}).get("rationaleShort"), 220),
        },
        "operator_sovereignty_decision": {
            "summary": normalize_preview(((operator_sovereignty_decision or {}) if isinstance(operator_sovereignty_decision, dict) else {}).get("summary"), 220),
            "operatorOverrideContract": (
                ((((operator_sovereignty_decision or {}) if isinstance(operator_sovereignty_decision, dict) else {}).get("operatorOverrideContract")))
                if isinstance((((operator_sovereignty_decision or {}) if isinstance(operator_sovereignty_decision, dict) else {}).get("operatorOverrideContract")), dict)
                else {}
            ),
        },
        "previous_focus": {
            "activeReferentId": coerce_text(focus.get("activeReferentId")),
            "activeReferentLabel": normalize_preview(focus.get("activeReferentLabel"), 180),
            "activeReferentClass": coerce_text(focus.get("activeReferentClass")),
            "activeReferentKind": coerce_text(focus.get("activeReferentKind")),
            "linkedBoundaryIds": dedupe_strings(focus.get("linkedBoundaryIds"), max_items=6),
            "linkedProposalIds": dedupe_strings(focus.get("linkedProposalIds"), max_items=6),
            "summary": normalize_preview(focus.get("summary"), 220),
        },
        "self_topic_anchor": {
            "topicId": coerce_text(topic.get("topicId")),
            "topicClass": coerce_text(topic.get("topicClass")),
            "surfaceClass": coerce_text(topic.get("surfaceClass")),
            "summary": normalize_preview(topic.get("summary"), 220),
        },
        "carry_context": carry,
        "proposal_continuation_resolution": proposal_resolution,
        "current_bound_proposal": _self_routing_shadow_current_proposal_summary(
            active_self_workspace,
            foreground_focus_state,
            carry,
            proposal_resolution,
        ),
        "active_self_workspace": _self_routing_shadow_workspace_summary(active_self_workspace),
        "organism_identity": {
            "sameSelfStatus": coerce_text(identity.get("sameSelfStatus")),
            "primaryReflectiveOrganIds": dedupe_strings(identity.get("primaryReflectiveOrganIds"), max_items=4),
            "summary": normalize_preview(identity.get("summary"), 220),
        },
        "reply_choice": {
            "active": bool(reply_choice.get("active")),
            "selectedTargetClass": coerce_text(((reply_choice.get("selectedTarget") or {}) if isinstance(reply_choice.get("selectedTarget"), dict) else {}).get("targetClass")),
            "summary": normalize_preview(reply_choice.get("summary"), 220),
        },
        "bound_term": {
            "active": bool(bound_term.get("active")),
            "needsClarification": bool(bound_term.get("needsClarification")),
            "matchedToken": normalize_preview(bound_term.get("matchedToken"), 120),
            "summary": normalize_preview(bound_term.get("summary"), 220),
        },
        "prefilter_signals": {
            key: value
            for key, value in signals.items()
            if key
            in {
                "proposalQuestion",
                "selfUpdateQuestion",
                "temporalRuntimeQuestion",
                "runtimeIntrospectionQuestion",
                "runtimeValueDrilldownQuestion",
                "retryFollowup",
                "mixedPlanningFollowup",
                "indexedFollowup",
                "ambiguousFollowup",
                "sameSelfFollowup",
                "proposalAliasMatched",
            }
        },
    }


def run_self_routing_shadow_judge(
    workspace: pathlib.Path,
    parse_input: dict[str, Any],
) -> tuple[dict[str, Any], str, int, bool]:
    script = SELF_ROUTING_SHADOW_JUDGE_SCRIPT
    if not script.exists():
        return {}, f"missing {script.name}", 0, True
    with tempfile.TemporaryDirectory(prefix="self-routing-shadow-input-") as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        input_path = tmp_dir / "self_routing_shadow.input.json"
        input_path.write_text(json.dumps(parse_input, ensure_ascii=True), encoding="utf-8")
        command = [
            sys.executable,
            str(script),
            "--workspace",
            str(workspace),
            "--input-json",
            str(input_path),
        ]
        started = time.perf_counter()
        try:
            proc = subprocess.run(
                command,
                cwd=str(workspace),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
                check=False,
                **codex_cli_common.windows_no_window_kwargs(),
            )
        except subprocess.TimeoutExpired as exc:
            proc = subprocess.CompletedProcess(
                command,
                -1,
                str(exc.stdout or ""),
                f"timeout: {exc}",
            )
        latency_ms = int((time.perf_counter() - started) * 1000)
        if proc.returncode != 0:
            return {}, coerce_text(proc.stderr) or "self-routing shadow judge failed", latency_ms, True
        try:
            payload = json.loads(coerce_text(proc.stdout))
        except Exception as exc:
            return {}, f"self-routing shadow judge output parse failed: {exc}", latency_ms, True
        if not isinstance(payload, dict):
            return {}, "self-routing shadow judge returned non-object payload", latency_ms, True
        decision = normalize_self_routing_shadow_judge_decision(payload.get("selfRoutingShadowDecision"))
        if not coerce_text(decision.get("interpretationFamily")):
            return {}, "self-routing shadow judge produced empty decision", latency_ms, True
        return decision, coerce_text(payload.get("reason")), latency_ms, bool(payload.get("fallbackUsed"))


def build_self_routing_shadow(
    prompt: str,
    route_result: dict[str, Any] | None,
    active_self_workspace: dict[str, Any] | None,
    foreground_focus_state: dict[str, Any] | None,
    organism_identity: dict[str, Any] | None,
    *,
    workspace: pathlib.Path | None = None,
    direct_turn_interpretation: dict[str, Any] | None = None,
    self_topic_anchor: dict[str, Any] | None = None,
    reply_choice_selection: dict[str, Any] | None = None,
    bound_term_match: dict[str, Any] | None = None,
    self_turn_carry_context: dict[str, Any] | None = None,
    proposal_continuation_resolution: dict[str, Any] | None = None,
    front_door_routing: dict[str, Any] | None = None,
    ingress_understanding: dict[str, Any] | None = None,
    recent_context_referent_resolution: dict[str, Any] | None = None,
    operator_sovereignty_decision: dict[str, Any] | None = None,
) -> dict[str, Any]:
    route = route_result if isinstance(route_result, dict) else {}
    workspace_state = active_self_workspace if isinstance(active_self_workspace, dict) else {}
    focus = foreground_focus_state if isinstance(foreground_focus_state, dict) else {}
    identity = organism_identity if isinstance(organism_identity, dict) else {}
    prompt_text = ordinary_turn_prompt_text(prompt)
    route_frame = route.get("routeFrame") if isinstance(route.get("routeFrame"), dict) else {}
    route_primary = coerce_text(route_frame.get("primary_family") or route_frame.get("primaryFamily")).lower() or coerce_text(route.get("primaryFamily")).lower()
    front_door_primary = coerce_text(((front_door_routing or {}) if isinstance(front_door_routing, dict) else {}).get("primaryPathClass"))
    recent_context_chosen = (
        ((((recent_context_referent_resolution or {}) if isinstance(recent_context_referent_resolution, dict) else {}).get("chosenReferent")))
        if isinstance((((recent_context_referent_resolution or {}) if isinstance(recent_context_referent_resolution, dict) else {}).get("chosenReferent")), dict)
        else {}
    )
    if front_door_primary == "recent_context_callback" and coerce_text(recent_context_chosen.get("referentClass")) in {"assistant_list_item", "assistant_answer_object_item", "prior_turn_subject"}:
        return build_self_routing_shadow_state_from_decision(
            prompt_text=prompt_text,
            wrapped_prompt=prompt,
            focus_state=focus,
            organism_identity=identity,
            decision={
                "interpretationFamily": "route_inherit",
                "reasoningSummary": "Front-door recent-context callback is the primary owner for this turn, so self-routing shadow should not seize it through carry inference.",
                "mismatchReasons": [],
                "confidence": max(0.88, float(((recent_context_referent_resolution or {}) if isinstance(recent_context_referent_resolution, dict) else {}).get("confidence") or 0.0)),
                "deferToDirectTurn": False,
                "followupCarryAllowed": False,
            },
            decision_source="front_door_guard",
            fallback_used=False,
            winning_owner="front_door_routing",
            decision_stage="front_door_guard",
        )
    fallback_decision = derive_self_routing_shadow_fallback_decision(
        prompt_text,
        route_primary,
        workspace_state,
        focus,
    )
    if workspace is None:
        return build_self_routing_shadow_state_from_decision(
            prompt_text=prompt_text,
            wrapped_prompt=prompt,
            focus_state=focus,
            organism_identity=identity,
            decision=fallback_decision,
            decision_source="heuristic_fallback",
            fallback_used=True,
            winning_owner="self_routing_shadow",
            decision_stage="heuristic_fallback",
        )
    direct_turn_summary = normalize_shadow_direct_turn_summary(direct_turn_interpretation)
    if strong_explicit_direct_turn_target_for_shadow(direct_turn_summary):
        return build_self_routing_shadow_state_from_decision(
            prompt_text=prompt_text,
            wrapped_prompt=prompt,
            focus_state=focus,
            organism_identity=identity,
            decision={
                "interpretationFamily": "route_inherit",
                "reasoningSummary": "A stronger explicit direct-turn target already owns this turn, so self-routing shadow should defer instead of inheriting stale carryover.",
                "mismatchReasons": [],
                "confidence": max(0.9, float(direct_turn_summary.get("clearWinner") or 0.0)),
                "deferToDirectTurn": True,
                "followupCarryAllowed": False,
            },
            decision_source="direct_turn_guard",
            fallback_used=False,
            winning_owner="direct_turn",
            decision_stage="hard_direct_turn_guard",
            direct_turn_deferred_class=coerce_text(direct_turn_summary.get("interpretationClass")),
        )
    judge_input = build_self_routing_shadow_judge_input(
        prompt_text,
        route_result,
        workspace_state,
        focus,
        identity,
        direct_turn_interpretation=direct_turn_summary,
        self_topic_anchor=self_topic_anchor,
        reply_choice_selection=reply_choice_selection,
        bound_term_match=bound_term_match,
        carry_context=self_turn_carry_context,
        proposal_continuation_resolution=proposal_continuation_resolution,
        front_door_routing=front_door_routing,
        ingress_understanding=ingress_understanding,
        recent_context_referent_resolution=recent_context_referent_resolution,
        operator_sovereignty_decision=operator_sovereignty_decision,
    )
    judged_decision, reason, _latency_ms, fallback_used = run_self_routing_shadow_judge(workspace, judge_input)
    if not judged_decision:
        decision = dict(fallback_decision)
        decision_source = "heuristic_fallback"
        fallback_used = True
    else:
        decision = dict(normalize_self_routing_shadow_judge_decision(judged_decision))
        if not coerce_text(decision.get("reasoningSummary")):
            decision["reasoningSummary"] = normalize_preview(reason or fallback_decision.get("reasoningSummary"), 220)
        if not decision.get("mismatchReasons") and coerce_text(decision.get("interpretationFamily")) == coerce_text(fallback_decision.get("interpretationFamily")):
            decision["mismatchReasons"] = fallback_decision.get("mismatchReasons")
        if coerce_text(decision.get("interpretationFamily")) != "route_inherit":
            decision["followupCarryAllowed"] = True
        decision_source = "judge"
    return build_self_routing_shadow_state_from_decision(
        prompt_text=prompt_text,
        wrapped_prompt=prompt,
        focus_state=focus,
        organism_identity=identity,
        decision=decision,
        decision_source=decision_source,
        fallback_used=bool(fallback_used),
        winning_owner="direct_turn" if bool(decision.get("deferToDirectTurn")) else "self_routing_shadow",
        decision_stage="heuristic_fallback" if decision_source == "heuristic_fallback" else "carry_aware_shadow_judge",
        direct_turn_deferred_class=coerce_text(direct_turn_summary.get("interpretationClass")) if bool(decision.get("deferToDirectTurn")) else "",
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
                disposition = "withdraw"
                title = "Internal repair notice withheld"
                message = normalize_preview(
                    f"Internal notice: a bounded repair candidate for {candidate_summary} is {candidate_status.replace('_', ' ')}, so it must remain internal until fresh controller truth closes it.",
                    700,
                )
                why_now = "This matters because ordinary foreground speech must not surface raw repair telemetry."
                bounded_next_action = "Keep the repair state internal until a fresher controller-owned truth closes or restates it."
                stop_boundary = "Do not surface raw repair telemetry as ordinary ME-ANNA speech."
            else:
                disposition = "withdraw"
        elif kind == "repair_notice" and candidate_status not in {"promoted"}:
            disposition = "withdraw"
            truth_status = candidate_status or "unproven"
            title = "Internal repair notice withheld"
            message = normalize_preview(
                f"Internal notice: a bounded repair candidate for {candidate_summary} is still provisional and should remain internal until promotion or fresher truth closes it.",
                700,
            )
            why_now = "This matters because candidate telemetry is not ordinary foreground speech."
            bounded_next_action = "Keep the repair state internal until it is promoted or superseded."
            stop_boundary = "Do not surface raw repair telemetry as ordinary ME-ANNA speech."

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
