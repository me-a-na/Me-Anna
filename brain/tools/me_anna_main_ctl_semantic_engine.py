#!/usr/bin/env python3
"""
ME-ANNA Main-as-CTL semantic engine shadow path.

This module is shadow-only in the current tranche. It must not become a
parallel semantic committer. Current authoritative turn truth still stays with
the existing turn-understanding owner until the shadow path proves clean.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import json
import re
import time
import uuid
from zoneinfo import ZoneInfo

import me_anna_canonical_self_inventory
import me_anna_controller_context_inventory
import me_anna_ctl_internal_self_introspection
import me_anna_sdk_gateway
import me_anna_kernel_validators
import me_anna_autobiographical_memory
import me_anna_call_budget
import me_anna_interpretation_frames
import me_anna_memory_promotion
import me_anna_organ_surface_catalog
import me_anna_external_reference
import me_anna_source_catalog
import me_anna_surface_opening
import me_anna_turn_orientation
import me_anna_universal_turn_contract
import me_anna_visible_transcript_ledger
import turn_understanding_openai_transport as transport


SCHEMAS_DIR = Path(__file__).resolve().parent / "schemas"
EVIDENCE_PLAN_SCHEMA_PATH = SCHEMAS_DIR / "evidence_plan.schema.json"
EVIDENCE_DECK_SCHEMA_PATH = SCHEMAS_DIR / "evidence_deck.schema.json"
MAIN_CTL_DECISION_SCHEMA_PATH = SCHEMAS_DIR / "main_ctl_decision.schema.json"

DEFAULT_SOURCE_ROLE_LAW = {
    "operator_history_claim_requires_source_role": "operator",
    "assistant_claim_cannot_prove_operator_said": True,
    "controller_artifact_excluded_from_default_user_history": True,
    "codex_artifact_excluded_from_default_user_history": True,
    "internal_11d_excluded_from_foreground_history": True,
    "doctrine_state_can_answer_identity_doctrine": True,
    "identity_state_can_answer_self_handle": True,
    "episodic_archive_is_support_unless_promoted": True,
}

MAIN_CTL_PLANNER_TIMEOUT_SECONDS = 20
MAIN_CTL_SYNTH_TIMEOUT_SECONDS = 25
MAIN_CTL_SHADOW_THINKING_LEVEL = "xhigh"
MAIN_CTL_SHADOW_MAX_ATTEMPTS = 3
EXTERNAL_REFERENCE_REFINEMENT_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "ExternalReferenceRefinementPlan",
    "type": "object",
    "additionalProperties": False,
    "required": ["semanticOwner", "needsRefinement", "queries", "urls", "reason"],
    "properties": {
        "semanticOwner": {"const": "main_ctl"},
        "needsRefinement": {"type": "boolean"},
        "queries": {"type": "array", "items": {"type": "string"}, "maxItems": 3},
        "urls": {"type": "array", "items": {"type": "string"}, "maxItems": 3},
        "reason": {"type": "string"},
    },
}
EVIDENCE_SOURCE_ALIASES = {
    "canonical_self_inventory": "canonical_self_inventory",
    "canonicalSelfInventory": "canonical_self_inventory",
    "identity_state": "identity_state",
    "doctrine_ledger": "doctrine_ledger",
    "operator_memory_write_state": "operator_sovereign_memory_write_state",
    "operator_sovereign_memory_write_state": "operator_sovereign_memory_write_state",
    "promoted_memory_facts": "promoted_memory_facts",
    "promoted_fact_state": "promoted_memory_facts",
    "current_operator_context": "current_operator_context_inventory",
    "current_operator_context_inventory": "current_operator_context_inventory",
    "controller_context_and_self": "current_operator_context",
    "controller_context_and_controller_self": "current_operator_context",
    "current operator truth surfaces": "current_operator_context_inventory",
    "current_operator_context_truth": "current_operator_context_inventory",
    "current_operator_truth": "current_operator_context_inventory",
    "current_operator_truth_surface": "current_operator_context_inventory",
    "current_operator_truth_surfaces": "current_operator_context_inventory",
    "current_operator_context_with_visible_grounding": "current_operator_context_inventory",
    "current_operator_truth_with_self_authority_boundary": "current_operator_context_inventory",
    "operator_context_inventory": "current_operator_context_inventory",
    "controller_truth_authority_surfaces": "authority_profile",
    "controller_authority_surfaces": "authority_profile",
    "authority_surfaces": "authority_profile",
    "compact_self_map": "compact_self_map",
    "self_object_graph": "self_object_graph",
    "visible_transcript_ledger": "visible_transcript_ledger",
    "visible_transcript_historical_import": "memory_evidence",
    "memory_evidence": "memory_evidence",
    "autobiographical_memory": "memory_evidence",
    "provenance_memory_retrieval": "memory_evidence",
    "authority_profile": "authority_profile",
    "authority_profiles": "authority_profile",
    "organ_authority_profiles": "authority_profile",
    "internal_notice_policy": "internal_notice_policy",
    "temporal_state": "temporal_state",
    "recent_visible_answer_frames": "recent_visible_answer_frames",
    "turn_bundle": "turn_bundle",
    "runtime_state": "runtime_state",
    "active_self_workspace": "active_self_workspace",
    "active_referent": "active_referent",
}
EVIDENCE_SOURCE_ALIASES.update(me_anna_organ_surface_catalog.source_aliases())
SEMANTIC_FAMILY_ALIASES = {
    "self_doctrine": "name_doctrine",
    "identity_doctrine": "name_doctrine",
    "operator_relationship_description": "operator_relationship",
    "relationship_description": "operator_relationship",
    "relationship_posture_readback": "operator_relationship",
    "self_authority_boundary": "authority_boundary",
    "relationship_authority_boundary": "authority_boundary",
    "runtime_policy_authority": "authority_boundary",
    "authority_boundary_self_runtime": "authority_boundary",
    "self_runtime_authority_boundary": "authority_boundary",
    "authority_boundary_answer": "authority_boundary",
    "creative_role_frame_completion": "interpretive_completion",
    "creative_completion": "interpretive_completion",
    "role_frame_completion": "interpretive_completion",
    "riddle_completion": "interpretive_completion",
    "cultural_reference_completion": "interpretive_completion",
    "self_poetic_completion": "interpretive_completion",
    "visible_followup_clarified_completion_attempt": "interpretive_completion",
    "mixed_self_readiness_and_operator_framed_completion": "interpretive_completion",
    "creative_basis_question": "creative_basis_explanation",
    "basis_followup": "creative_basis_explanation",
    "basis_explanation": "creative_basis_explanation",
    "runtime_queue_explanation": "runtime_queue_introspection",
    "runtime_queue_explanation_with_authority_boundary": "runtime_queue_introspection",
    "runtime_queue_authority_boundary": "runtime_queue_introspection",
    "authority_boundary_runtime_queue_followup": "runtime_queue_introspection",
    "deictic_runtime_status_explanation": "runtime_queue_introspection",
    "compound_current_self_state_with_visible_anchor_and_authority_boundary": "compound_current_condition_report",
    "cross_surface_status_plus_visible_anchor_and_authority_boundary": "compound_current_condition_report",
    "cross_surface_self_state_with_visible_anchor_and_authority_boundary": "compound_current_condition_report",
    "compound_current_state_with_visible_anchor_and_authority_boundary": "compound_current_condition_report",
}
QUERY_STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "but",
    "by",
    "do",
    "does",
    "for",
    "from",
    "give",
    "how",
    "i",
    "if",
    "in",
    "is",
    "it",
    "list",
    "me",
    "of",
    "on",
    "or",
    "the",
    "to",
    "usually",
    "what",
    "who",
    "why",
    "you",
    "your",
}


@dataclass
class EvidenceRequest:
    request_id: str
    intent: str
    why_needed: str
    query: str
    semantic_query: str | None
    allowed_sources: list[str]
    required_source_roles: list[str]
    excluded_source_roles: list[str]
    required_for_commit: bool
    optional_for_visible_answer: bool
    max_results: int = 12
    offset_kind: str = ""
    target_offset: int = 0
    target_speaker: str = ""


@dataclass
class EvidenceFact:
    fact_id: str
    fact_kind: str
    source_role: str
    source_surface: str
    source_turn_id: str | None
    source_timestamp: str | None
    text: str
    confidence: float
    durability_rank: int
    recency_rank: int
    answer_allowed: bool
    can_support_operator_said_claim: bool
    exclusion_reason: str | None = None


@dataclass
class EvidenceDeck:
    turn_id: str
    base_deck_ref: str
    evidence_requests: list[EvidenceRequest]
    facts: list[EvidenceFact]
    excluded_facts: list[EvidenceFact]
    unresolved_requests: list[EvidenceRequest]


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return int(default)


def coerce_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return float(default)


def coerce_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def canonical_request_source_role(value: Any) -> str:
    raw = coerce_text(value).lower()
    aliases = {
        "controller": "controller_truth",
        "controller_truth": "controller_truth",
        "controller_self": "controller_self",
        "runtime": "runtime",
        "governed_memory": "governed_memory",
        "operator": "operator",
        "assistant": "assistant",
        "internal": "internal",
        "builder_artifact": "builder_artifact",
        "archive": "archive",
        "archive_summary": "archive_summary",
        "archive_index": "archive_index",
        "recent_context": "recent_context",
        "external_reference": "external_reference_receipts",
        "external_reference_receipts": "external_reference_receipts",
        "external_source": "external_reference_receipts",
    }
    return aliases.get(raw, raw)


def canonical_fact_source_role(source_role: Any, source_surface: Any) -> str:
    raw = coerce_text(source_role).lower()
    surface = normalize_source_name(source_surface)
    if raw == "operator":
        return "operator"
    if raw == "assistant":
        return "assistant"
    if surface in {"canonical_self_inventory", "canonical_identity_spine_surface"}:
        return "controller_self"
    if surface in {"identity_state", "doctrine_ledger"}:
        return "controller_truth"
    if surface in {"active_self_workspace", "runtime_state"}:
        return "runtime"
    if surface == "external_reference_surface":
        return "external_reference_receipts"
    if surface == "promoted_memory_facts":
        return "governed_memory"
    if surface == "operator_sovereign_memory_write_state":
        return "operator"
    if surface in {"recent_visible_answer_frames", "turn_bundle"} and raw in {"assistant", "operator"}:
        return raw
    return canonical_request_source_role(raw) or raw or "unknown"


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = coerce_text(value)
    if len(text) <= max_chars:
        return text
    if max_chars <= 3:
        return text[:max_chars]
    return text[: max_chars - 3].rstrip() + "..."


def model_context_looks_truncated(value: Any) -> bool:
    text = coerce_text(value)
    return bool(text) and (
        text.endswith("...")
        or text.endswith("…")
        or text.endswith("â€¦")
        or text.endswith("Ã¢â‚¬Â¦")
    )


def model_context_contains_truncation_marker(value: Any) -> bool:
    text = coerce_text(value)
    return bool(text) and (
        "..." in text
        or "…" in text
        or "â€¦" in text
        or "Ã¢â‚¬Â¦" in text
        or "ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦" in text
    )


def normalize_model_context_text(value: Any, *, source_ref: str = "") -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if model_context_looks_truncated(text):
        ref = coerce_text(source_ref) or "unknown"
        return f"[legacy_truncated_context_omitted source={ref}]"
    return text


def safe_model_context_label(value: Any, *, fallback: Any = "", source_ref: str = "") -> str:
    text = normalize_model_context_text(value, source_ref=source_ref)
    if text.startswith("[legacy_truncated_context_omitted"):
        return normalize_model_context_text(fallback, source_ref=f"{source_ref}.fallback") if coerce_text(fallback) else ""
    return text


MODEL_CONTEXT_TRUNCATION_ALLOWED_PATH_PARTS = (
    "preview",
    "status",
    "log",
    "snippet",
    "sample",
)

MODEL_CONTEXT_EXACT_TEXT_KEYS = {
    "assistantText",
    "candidateVisibleAnswer",
    "prompt",
    "visibleText",
}


def model_context_path_allows_truncation(path: Any) -> bool:
    raw_path = coerce_text(path)
    parts = [part for part in re.split(r"[.\[\]]+", raw_path) if part]
    if parts and parts[-1] in MODEL_CONTEXT_EXACT_TEXT_KEYS:
        return True
    lowered = raw_path.lower()
    return any(part in lowered for part in MODEL_CONTEXT_TRUNCATION_ALLOWED_PATH_PARTS)


def sanitize_model_context_payload(value: Any, *, source_ref: str = "") -> Any:
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for key, child in value.items():
            child_ref = f"{source_ref}.{key}" if source_ref else coerce_text(key)
            out[key] = sanitize_model_context_payload(child, source_ref=child_ref)
        return out
    if isinstance(value, list):
        return [
            sanitize_model_context_payload(child, source_ref=f"{source_ref}[{index}]")
            for index, child in enumerate(value)
        ]
    if isinstance(value, str) and not model_context_path_allows_truncation(source_ref):
        text = " ".join(coerce_text(value).split())
        if model_context_contains_truncation_marker(text):
            ref = coerce_text(source_ref) or "unknown"
            return f"[legacy_truncated_context_omitted source={ref}]"
        return text
    return value


def tokenize_query_text(value: Any) -> list[str]:
    return [piece for piece in re.findall(r"[a-z0-9_]+", coerce_text(value).lower()) if piece]


def synthetic_hidden_text(value: Any) -> bool:
    lowered = coerce_text(value).lower()
    return (
        "[sdk-1 hidden synthetic" in lowered
        or "[me-anna hidden synthetic" in lowered
        or "[me-anna hidden request" in lowered
        or "turn_understanding_judge" in lowered
    )


def visible_candidate_protocol_artifact_issues(value: Any) -> list[str]:
    text = coerce_text(value).strip()
    if not text:
        return []
    lowered = text.lower()
    issues: list[str] = []
    if text.startswith("[ME-ANNA hidden synthetic main handshake]"):
        issues.append("visible_hidden_main_handshake_artifact")
    if text.startswith("Required inner JSON shape:") or text.startswith("Required outer wrapper shape:"):
        issues.append("visible_hidden_schema_instruction_artifact")
    if text.startswith("Return exactly one raw JSON object"):
        issues.append("visible_hidden_wrapper_instruction_artifact")
    if text.startswith('{"answer"') or text.startswith("{'answer'"):
        if "<escaped inner json object" in lowered or "matching the required schema" in lowered:
            issues.append("visible_schema_placeholder_artifact")
        try:
            parsed = json.loads(text)
        except Exception:
            parsed = {}
        if isinstance(parsed, dict) and set(parsed.keys()) == {"answer"}:
            answer = coerce_text(parsed.get("answer")).lower()
            if "<escaped inner json object" in answer or "matching the required schema" in answer:
                issues.append("visible_schema_placeholder_artifact")
    out: list[str] = []
    for issue in issues:
        if issue and issue not in out:
            out.append(issue)
    return out[:8]


def sanitize_shadow_runtime_text(value: Any, max_chars: int = 220) -> str:
    text = coerce_text(value)
    if synthetic_hidden_text(text):
        return ""
    return normalize_model_context_text(text, source_ref="main_ctl_shadow_runtime")


def parse_shadow_json_object(text: str) -> tuple[dict[str, Any], str]:
    payload_text = coerce_text(transport.strip_code_fences(text))
    if not payload_text:
        return {}, "json object text missing"
    try:
        parsed = json.loads(payload_text)
        return (parsed if isinstance(parsed, dict) else {}), ""
    except Exception as exc:
        strict_error = coerce_text(exc)
        try:
            parsed = json.loads(payload_text, strict=False)
            return (parsed if isinstance(parsed, dict) else {}), ""
        except Exception:
            pass
        sanitized = re.sub(r'\\([^"\\/bfnrtu])', r"\1", payload_text)
        if sanitized != payload_text:
            try:
                parsed = json.loads(sanitized)
                return (parsed if isinstance(parsed, dict) else {}), ""
            except Exception:
                try:
                    parsed = json.loads(sanitized, strict=False)
                    return (parsed if isinstance(parsed, dict) else {}), ""
                except Exception:
                    pass
        return {}, strict_error


def compact_frame(frame: dict[str, Any]) -> dict[str, Any]:
    items = frame.get("items") if isinstance(frame.get("items"), list) else []
    compact_items = []
    for item in items[:3]:
        if not isinstance(item, dict):
            continue
        compact_items.append(
            {
                "ordinal": max(0, coerce_int(item.get("ordinal"), 0)),
                "label": normalize_model_context_text(item.get("label"), source_ref="assistantAnswerFrame.item.label"),
                "text": normalize_model_context_text(item.get("text"), source_ref="assistantAnswerFrame.item.text"),
            }
        )
    return {
        "frameId": coerce_text(frame.get("frameId")),
        "frameScope": coerce_text(frame.get("frameScope")),
        "frameKind": coerce_text(frame.get("frameKind")),
        "sourceTurnId": coerce_text(frame.get("sourceTurnId")),
        "sourcePromptPreview": normalize_preview(frame.get("sourcePromptPreview"), 160),
        "summary": normalize_model_context_text(frame.get("summary"), source_ref="assistantAnswerFrame.summary"),
        "itemCount": len(items),
        "topItems": compact_items,
    }


def compact_packet(payload: dict[str, Any] | None) -> dict[str, Any]:
    item = payload if isinstance(payload, dict) else {}
    referent = item.get("typedActiveReferent") if isinstance(item.get("typedActiveReferent"), dict) else {}
    compact_referent = {
        "referentId": coerce_text(referent.get("referentId")),
        "referentLabel": safe_model_context_label(referent.get("referentLabel"), fallback=referent.get("referentId"), source_ref="turnSelfPacket.typedActiveReferent.referentLabel"),
        "referentClass": coerce_text(referent.get("referentClass")),
        "referentKind": coerce_text(referent.get("referentKind")),
        "source": coerce_text(referent.get("source")),
        "originTurnId": coerce_text(referent.get("originTurnId")),
        "originObjectId": coerce_text(referent.get("originObjectId")),
        "confidence": max(0.0, min(1.0, coerce_float(referent.get("confidence"), 0.0))),
    }
    return {
        "summary": safe_model_context_label(item.get("summary"), fallback=referent.get("referentId"), source_ref="turnSelfPacket.summary"),
        "routeFamily": "",
        "consultClass": "",
        "consultTarget": "",
        "typedActiveReferent": compact_referent if coerce_text(compact_referent.get("referentId")) else {},
    }


def compact_active_referent(
    state: dict[str, Any],
    context_pack: dict[str, Any],
    recent_window: list[dict[str, Any]],
) -> dict[str, Any]:
    packet = state.get("turnSelfPacket") if isinstance(state.get("turnSelfPacket"), dict) else {}
    packet_referent = packet.get("typedActiveReferent") if isinstance(packet.get("typedActiveReferent"), dict) else {}
    focus = state.get("foregroundFocusState") if isinstance(state.get("foregroundFocusState"), dict) else {}
    candidates: list[dict[str, Any]] = []
    if coerce_text(packet_referent.get("referentId")):
        candidates.append(
            {
                "summary": safe_model_context_label(packet_referent.get("referentLabel") or packet_referent.get("referentId"), fallback=packet_referent.get("referentId"), source_ref="turnSelfPacket.typedActiveReferent"),
                "surfaceId": coerce_text(packet_referent.get("originObjectId")) or coerce_text(packet_referent.get("referentId")),
                "referentId": coerce_text(packet_referent.get("referentId")),
                "referentLabel": safe_model_context_label(packet_referent.get("referentLabel"), fallback=packet_referent.get("referentId"), source_ref="turnSelfPacket.typedActiveReferent.referentLabel"),
                "referentClass": coerce_text(packet_referent.get("referentClass")),
                "referentKind": coerce_text(packet_referent.get("referentKind")),
                "source": coerce_text(packet_referent.get("source")) or "turn_self_packet",
                "originTurnId": coerce_text(packet_referent.get("originTurnId")),
                "confidence": max(0.0, min(1.0, coerce_float(packet_referent.get("confidence"), 0.0))),
            }
        )
    if coerce_text(focus.get("activeReferentId")):
        candidates.append(
            {
                "summary": safe_model_context_label(focus.get("activeReferentLabel") or focus.get("activeReferentId"), fallback=focus.get("activeReferentId"), source_ref="foregroundFocusState.activeReferent"),
                "surfaceId": coerce_text(focus.get("activeReferentOriginObjectId")) or coerce_text(focus.get("activeReferentId")),
                "referentId": coerce_text(focus.get("activeReferentId")),
                "referentLabel": safe_model_context_label(focus.get("activeReferentLabel"), fallback=focus.get("activeReferentId"), source_ref="foregroundFocusState.activeReferentLabel"),
                "referentClass": coerce_text(focus.get("activeReferentClass")),
                "referentKind": coerce_text(focus.get("activeReferentKind")),
                "source": coerce_text(focus.get("activeReferentSource")) or "foreground_focus",
                "originTurnId": coerce_text(focus.get("activeReferentOriginTurnId")),
                "confidence": max(0.0, min(1.0, coerce_float(focus.get("activeReferentConfidence"), 0.0))),
            }
        )
    surface_class = coerce_text(context_pack.get("currentSelfAnswerSurfaceClass"))
    surface_summary = coerce_text(context_pack.get("currentSelfAnswerSurfaceSummary"))
    if surface_class and surface_class not in {"none", "self_turn_unbound"}:
        candidates.append(
            {
                "summary": safe_model_context_label(surface_summary or surface_class, fallback=surface_class, source_ref="currentSelfAnswerSurfaceSummary"),
                "surfaceId": surface_class,
                "referentId": surface_class,
                "referentLabel": safe_model_context_label(surface_summary or surface_class, fallback=surface_class, source_ref="currentSelfAnswerSurfaceSummary"),
                "referentClass": surface_class,
                "referentKind": "controller_truth_surface",
                "source": "current_controller_truth_surface",
                "originTurnId": "",
                "confidence": 0.74,
            }
        )
    for turn in recent_window[:2]:
        if not isinstance(turn, dict):
            continue
        turn_surface = coerce_text(turn.get("selfAnswerSurfaceClass"))
        if turn_surface and turn_surface not in {"none", "self_turn_unbound"}:
            candidates.append(
                {
                    "summary": safe_model_context_label(turn.get("promptPreview") or turn_surface, fallback=turn_surface, source_ref="recentTurnWindow.selfAnswerSurface"),
                    "surfaceId": turn_surface,
                    "referentId": turn_surface,
                    "referentLabel": safe_model_context_label(turn.get("promptPreview") or turn_surface, fallback=turn_surface, source_ref="recentTurnWindow.selfAnswerSurface"),
                    "referentClass": turn_surface,
                    "referentKind": "recent_controller_truth_surface",
                    "source": "recent_turn_window",
                    "originTurnId": coerce_text(turn.get("turnId")),
                    "confidence": 0.7,
                }
            )
    candidates = [item for item in candidates if coerce_text(item.get("referentId"))]
    if not candidates:
        return {"summary": "", "surfaceId": ""}
    candidates.sort(key=lambda item: (-max(0.0, min(1.0, coerce_float(item.get("confidence"), 0.0))), coerce_text(item.get("source"))))
    return candidates[0]


def compact_self_object_graph_for_base_deck(
    graph: dict[str, Any] | None,
    selection: dict[str, Any] | None,
) -> dict[str, Any]:
    payload = graph if isinstance(graph, dict) else {}
    nodes = payload.get("nodes") if isinstance(payload.get("nodes"), list) else []
    edges = payload.get("edges") if isinstance(payload.get("edges"), list) else []
    selected_ids = (
        selection.get("selectedGraphNodeIds")
        if isinstance(selection, dict) and isinstance(selection.get("selectedGraphNodeIds"), list)
        else []
    )
    keep_ids: list[str] = []
    for node_id in [
        "self:me_anna",
        "truth:canonical_self_inventory",
        "truth:current_operator_context_inventory",
        *[coerce_text(item) for item in selected_ids],
    ]:
        if node_id and node_id not in keep_ids:
            keep_ids.append(node_id)
        if len(keep_ids) >= 18:
            break
    node_by_id = {
        coerce_text(item.get("nodeId")): item
        for item in nodes
        if isinstance(item, dict) and coerce_text(item.get("nodeId"))
    }

    def compact_node(item: dict[str, Any]) -> dict[str, Any]:
        authority = item.get("authorityProfile") if isinstance(item.get("authorityProfile"), dict) else {}
        return {
            "nodeId": coerce_text(item.get("nodeId")),
            "nodeClass": coerce_text(item.get("nodeClass")),
            "title": normalize_model_context_text(item.get("title") or item.get("label"), source_ref="selfObjectGraph.node.title"),
            "whatItIs": normalize_model_context_text(item.get("whatItIs"), source_ref="selfObjectGraph.node.whatItIs"),
            "whatItDoes": normalize_model_context_text(item.get("whatItDoes"), source_ref="selfObjectGraph.node.whatItDoes"),
            "howItCanMatter": normalize_model_context_text(item.get("howItCanMatter"), source_ref="selfObjectGraph.node.howItCanMatter"),
            "currentState": coerce_text(item.get("currentState") or item.get("status")),
            "authorityProfile": {
                "authorityClass": coerce_text(authority.get("authorityClass")),
                "maySpeak": bool(authority.get("maySpeak")),
                "mayExecute": bool(authority.get("mayExecute")),
                "mayCommitTruth": bool(authority.get("mayCommitTruth")),
                "mayAdvise": bool(authority.get("mayAdvise")),
                "mayNotice": bool(authority.get("mayNotice")),
                "mayPropose": bool(authority.get("mayPropose")),
            },
            "truthSurfaceRefs": [
                coerce_text(ref)
                for ref in (item.get("truthSurfaceRefs") if isinstance(item.get("truthSurfaceRefs"), list) else [])[:6]
                if coerce_text(ref)
            ],
            "deeperSurfaceRefs": [
                coerce_text(ref)
                for ref in (item.get("deeperSurfaceRefs") if isinstance(item.get("deeperSurfaceRefs"), list) else [])[:6]
                if coerce_text(ref)
            ],
            "sourceInventoryId": coerce_text(item.get("sourceInventoryId")),
            "contextInventoryId": coerce_text(item.get("contextInventoryId")),
        }

    compact_nodes = [
        compact_node(node_by_id[node_id])
        for node_id in keep_ids
        if node_id in node_by_id
    ]
    compact_node_ids = {coerce_text(item.get("nodeId")) for item in compact_nodes if isinstance(item, dict)}
    compact_edges = []
    for edge in edges:
        item = edge if isinstance(edge, dict) else {}
        source_id = coerce_text(item.get("sourceId"))
        target_id = coerce_text(item.get("targetId"))
        if source_id not in compact_node_ids or target_id not in compact_node_ids:
            continue
        compact_edges.append(
            {
                "sourceId": source_id,
                "targetId": target_id,
                "edgeClass": coerce_text(item.get("edgeClass")),
                "summary": normalize_model_context_text(item.get("summary"), source_ref="selfObjectGraph.edge.summary"),
            }
        )
        if len(compact_edges) >= 24:
            break
    return {
        "available": bool(payload.get("available")) or bool(compact_nodes),
        "kind": coerce_text(payload.get("kind")) or "me_anna_self_object_graph_v1",
        "selfObjectGraphId": coerce_text(payload.get("selfObjectGraphId")),
        "inventoryId": coerce_text(payload.get("inventoryId")),
        "contextInventoryId": coerce_text(payload.get("contextInventoryId")),
        "nodeCount": len(nodes),
        "edgeCount": len(edges),
        "nodes": compact_nodes,
        "edges": compact_edges,
        "selectedGraphNodeIds": [node_id for node_id in selected_ids if coerce_text(node_id)],
        "summary": normalize_model_context_text(payload.get("summary"), source_ref="selfObjectGraph.summary"),
        "compactForBaseDeck": True,
    }


def read_json(path: Path, default: Any) -> Any:
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return default


def load_schema(path: Path) -> dict[str, Any]:
    payload = read_json(path, {})
    schema = payload if isinstance(payload, dict) else {}
    return resolve_local_schema_refs(schema, path) if schema else {}


def resolve_local_schema_refs(value: Any, schema_path: Path, _seen: set[str] | None = None) -> Any:
    seen = set(_seen or set())
    if isinstance(value, dict):
        ref = coerce_text(value.get("$ref"))
        if ref and not ref.startswith("#"):
            target_path = (schema_path.parent / ref).resolve()
            marker = str(target_path)
            if marker in seen:
                return {}
            seen.add(marker)
            target_payload = read_json(target_path, {})
            target_schema = target_payload if isinstance(target_payload, dict) else {}
            return resolve_local_schema_refs(target_schema, target_path, seen)
        return {key: resolve_local_schema_refs(item, schema_path, seen) for key, item in value.items()}
    if isinstance(value, list):
        return [resolve_local_schema_refs(item, schema_path, seen) for item in value]
    return value


def default_main_ctl_transport_config() -> dict[str, Any]:
    return {
        "providerRef": "openai-codex",
        "authProfileRef": "fastlane",
        "agentId": "main",
        "model": "openai-codex/gpt-5.4",
        "reasoningEffort": "xhigh",
        "timeoutSeconds": 90,
        "transportMode": "sdk_chat_completions",
        "sdkBaseUrl": "http://127.0.0.1:18890/v1",
        "sdkHealthUrl": "http://127.0.0.1:18890/health",
        "sdkModelAlias": "me-anna-main",
        "clientProfile": "fastlane",
        "fallbackMode": "none",
        "apiBase": "https://api.openai.com/v1",
    }


def build_base_deck(
    workspace: Path,
    *,
    turn_id: str,
    prompt: str,
    runtime: dict[str, Any] | None,
    context_pack: dict[str, Any],
    rollout_policy: dict[str, Any] | None = None,
    recent_turn_window: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    state = runtime if isinstance(runtime, dict) else {}
    source_catalog = me_anna_source_catalog.resolve_source_catalog(workspace, include_payload=False)
    canonical_inventory = (
        state.get("canonicalSelfInventory")
        if isinstance(state.get("canonicalSelfInventory"), dict) and state.get("canonicalSelfInventory")
        else me_anna_canonical_self_inventory.compile_canonical_self_inventory(
            state,
            workspace=workspace,
            source_catalog=source_catalog,
        )
    )
    current_operator_context_inventory = (
        state.get("currentOperatorContextInventory")
        if isinstance(state.get("currentOperatorContextInventory"), dict) and state.get("currentOperatorContextInventory")
        else me_anna_controller_context_inventory.compile_current_operator_context_inventory(
            state,
            workspace=workspace,
            promoted_state=state.get("identityDoctrinePromotedFactsState") if isinstance(state.get("identityDoctrinePromotedFactsState"), dict) else None,
        )
    )
    compact_self_map = (
        state.get("compactSelfMap")
        if isinstance(state.get("compactSelfMap"), dict) and state.get("compactSelfMap")
        else me_anna_ctl_internal_self_introspection.build_compact_self_map(
            state,
            workspace=workspace,
            current_operator_context_inventory=current_operator_context_inventory,
        )
    )
    self_object_graph = state.get("selfObjectGraph") if isinstance(state.get("selfObjectGraph"), dict) else {}
    introspection_runtime = dict(state)
    introspection_runtime["directTurnInterpretation"] = (
        context_pack.get("directTurnInterpretation")
        if isinstance(context_pack.get("directTurnInterpretation"), dict)
        else {}
    )
    introspection_runtime["turnUnderstandingContract"] = (
        context_pack.get("turnUnderstandingContract")
        if isinstance(context_pack.get("turnUnderstandingContract"), dict)
        else {}
    )
    self_introspection_selection = me_anna_ctl_internal_self_introspection.build_self_introspection_selection(
        prompt,
        introspection_runtime,
        workspace=workspace,
        current_operator_context_inventory=current_operator_context_inventory,
        compact_self_map=compact_self_map,
        direct_turn_interpretation=context_pack.get("directTurnInterpretation") if isinstance(context_pack.get("directTurnInterpretation"), dict) else {},
        self_object_graph=self_object_graph,
    )
    compact_self_object_graph = compact_self_object_graph_for_base_deck(
        self_object_graph,
        self_introspection_selection,
    )
    visible_transcript = me_anna_visible_transcript_ledger.visible_transcript_deck(
        workspace,
        session_key=coerce_text(context_pack.get("threadId")),
        limit=12,
    )
    recent_window = recent_turn_window if isinstance(recent_turn_window, list) else []
    root_identity_summary = {
        "summary": coerce_text(
            (((context_pack.get("explicitSelfFactsBlock") or {}) if isinstance(context_pack.get("explicitSelfFactsBlock"), dict) else {}).get("summary"))
        )
        or coerce_text(((state.get("organismIdentityState") or {}) if isinstance(state.get("organismIdentityState"), dict) else {}).get("summary")),
        "source": "controller_truth",
    }
    root_identity_summary["summary"] = normalize_model_context_text(
        root_identity_summary.get("summary"),
        source_ref="BaseDeck.rootIdentitySummary.summary",
    )
    root_doctrine_summary = {
        "identityDoctrine": coerce_text(
            (((context_pack.get("identityDoctrineBlock") or {}) if isinstance(context_pack.get("identityDoctrineBlock"), dict) else {}).get("summary"))
        ),
        "missionPurpose": coerce_text(
            (((context_pack.get("missionPurposeBlock") or {}) if isinstance(context_pack.get("missionPurposeBlock"), dict) else {}).get("summary"))
        ),
        "source": "controller_truth",
    }
    root_doctrine_summary["identityDoctrine"] = normalize_model_context_text(
        root_doctrine_summary.get("identityDoctrine"),
        source_ref="BaseDeck.rootDoctrineSummary.identityDoctrine",
    )
    root_doctrine_summary["missionPurpose"] = normalize_model_context_text(
        root_doctrine_summary.get("missionPurpose"),
        source_ref="BaseDeck.rootDoctrineSummary.missionPurpose",
    )
    current_runtime_summary = {
        "authorityProfile": coerce_text(
            (((context_pack.get("authorityProfileBlock") or {}) if isinstance(context_pack.get("authorityProfileBlock"), dict) else {}).get("summary"))
        ),
        "activeFrontier": normalize_model_context_text(
            state.get("activeFrontierSummary")
            or (
                (context_pack.get("activeFrontierSummaryBlock") or {}).get("summary")
                if isinstance(context_pack.get("activeFrontierSummaryBlock"), dict)
                else context_pack.get("activeFrontierSummaryBlock")
            ),
            source_ref="BaseDeck.currentRuntimeSummary.activeFrontier",
        ),
        "foregroundFocus": normalize_model_context_text(
            state.get("foregroundFocusSummary") or context_pack.get("foregroundFocusSummary"),
            source_ref="BaseDeck.currentRuntimeSummary.foregroundFocus",
        ),
        "runtimeSummary": normalize_model_context_text(
            " / ".join(
                part
                for part in [
                    coerce_text(state.get("runtimePolicyOverrideSummary")),
                    "CurrentOperatorContextInventory available; open it for relationship posture, directives, or operator-preference evidence."
                    if bool(current_operator_context_inventory.get("available"))
                    else "",
                ]
                if part
            ),
            source_ref="BaseDeck.currentRuntimeSummary.runtimeSummary",
        ),
    }
    available_sources = [
        {"name": "canonical_self_inventory", "kind": "controller_self"},
        {"name": "current_operator_context_inventory", "kind": "controller_context"},
        {"name": "identity_state", "kind": "controller_truth"},
        {"name": "doctrine_ledger", "kind": "controller_truth"},
        {"name": "operator_sovereign_memory_write_state", "kind": "governed_memory"},
        {"name": "promoted_memory_facts", "kind": "governed_memory"},
        {"name": "compact_self_map", "kind": "controller_context"},
        {"name": "self_object_graph", "kind": "controller_context"},
        {"name": "visible_transcript_ledger", "kind": "recent_context"},
        {"name": "memory_evidence", "kind": "provenance_memory"},
        {"name": "source_catalog_surface", "kind": "local_project_truth"},
        {"name": "authority_profile", "kind": "controller_law"},
        {"name": "internal_notice_policy", "kind": "controller_law"},
        {"name": "temporal_state", "kind": "runtime_time"},
        {"name": "active_self_workspace", "kind": "runtime"},
        {"name": "episodic_archive", "kind": "archive"},
        {"name": "memory_index", "kind": "archive_index"},
        {"name": "episodic_summaries", "kind": "archive_summary"},
        {"name": "recent_visible_answer_frames", "kind": "recent_context"},
        {"name": "turn_bundle", "kind": "recent_context"},
        {"name": "active_referent", "kind": "recent_context"},
        {"name": "runtime_state", "kind": "runtime"},
        {"name": "internal_event_log", "kind": "internal"},
        {"name": "codex_transcript_artifacts", "kind": "builder_artifact"},
    ]
    base_deck = {
        "turnId": turn_id,
        "threadId": coerce_text(context_pack.get("threadId")),
        "sourceChannel": coerce_text(context_pack.get("sourceChannel")),
        "messageMeta": context_pack.get("messageMeta") if isinstance(context_pack.get("messageMeta"), dict) else {},
        "prompt": prompt,
        "canonicalSelfInventory": canonical_inventory if isinstance(canonical_inventory, dict) else {},
        "inventoryId": coerce_text(canonical_inventory.get("inventoryId")),
        "identityDoctrinePromotedFactsState": state.get("identityDoctrinePromotedFactsState") if isinstance(state.get("identityDoctrinePromotedFactsState"), dict) else {},
        "currentOperatorContextInventory": current_operator_context_inventory if isinstance(current_operator_context_inventory, dict) else {},
        "contextInventoryId": coerce_text((current_operator_context_inventory or {}).get("contextInventoryId")),
        "compactSelfMap": compact_self_map if isinstance(compact_self_map, dict) else {},
        "compactSelfMapId": coerce_text((compact_self_map or {}).get("compactSelfMapId")),
        "selfObjectGraph": compact_self_object_graph,
        "selfObjectGraphId": coerce_text((self_object_graph or {}).get("selfObjectGraphId")),
        "visibleTranscriptLedger": visible_transcript,
        "memoryRetrievalInterface": me_anna_autobiographical_memory.memory_retrieval_interface(),
        "organAuthorityProfiles": me_anna_turn_orientation.default_organ_authority_profiles(),
        "internalNoticePolicy": me_anna_turn_orientation.default_internal_notice_policy(),
        "temporalAnchor": {
            "utteranceTime": coerce_text(context_pack.get("controllerTurnStartAt")) or coerce_text(state.get("controllerTurnStartAt")),
            "timezone": coerce_text(((state.get("timeState") or {}) if isinstance(state.get("timeState"), dict) else {}).get("timezone")),
            "temporalStateSummary": normalize_model_context_text(
                state.get("temporalMirrorSummary") or state.get("temporalRuntimeSummary"),
                source_ref="BaseDeck.temporalAnchor.temporalStateSummary",
            ),
        },
        "selfIntrospectionSelection": self_introspection_selection if isinstance(self_introspection_selection, dict) else {},
        "sourceCatalog": source_catalog,
        "rootIdentitySummary": root_identity_summary,
        "rootDoctrineSummary": root_doctrine_summary,
        "currentRuntimeSummary": current_runtime_summary,
        "activeReferent": compact_active_referent(state, context_pack, recent_window),
        "turnSelfPacket": compact_packet(state.get("turnSelfPacket") if isinstance(state.get("turnSelfPacket"), dict) else {}),
        "authoritySeal": compact_packet(state.get("authoritySeal") if isinstance(state.get("authoritySeal"), dict) else {}),
        "recentCreativeBasisTraces": me_anna_interpretation_frames.load_recent_creative_basis_traces(workspace, limit=3),
        "recentVisibleFrames": [
            compact_frame(item)
            for item in (context_pack.get("assistantAnswerFrames") if isinstance(context_pack.get("assistantAnswerFrames"), list) else [])[:4]
            if isinstance(item, dict)
        ],
        "recentUserTurns": [
            {
                "turnId": coerce_text(item.get("turnId")),
                "promptPreview": coerce_text(item.get("promptPreview")),
                "turnRecencyRank": idx + 1,
            }
            for idx, item in enumerate(recent_window[:6])
            if isinstance(item, dict) and coerce_text(item.get("promptPreview"))
        ],
        "recentAssistantTurns": [
            {
                "turnId": coerce_text(item.get("turnId")),
                "assistantText": coerce_text(item.get("assistantText")),
                "turnRecencyRank": idx + 1,
            }
            for idx, item in enumerate(recent_window[:6])
            if isinstance(item, dict) and coerce_text(item.get("assistantText"))
        ],
        "availableEvidenceSources": available_sources,
        "sourceRoleLaw": dict(DEFAULT_SOURCE_ROLE_LAW),
        "rolloutPolicy": rollout_policy if isinstance(rollout_policy, dict) else {},
        "contextPackHash": coerce_text(context_pack.get("contextPackHash")),
    }
    return sanitize_model_context_payload(base_deck, source_ref="BaseDeck")


def evidence_plan_instructions() -> str:
    return "\n".join(
        [
            "You are ME-ANNA Main/CTL pass 1: EvidenceRequestPlanner.",
            "You are the semantic owner for this shadow pass. semanticOwner must be main_ctl.",
            "Read the user prompt and AlwaysCoreDeck, then decide what evidence surfaces must be opened before answering.",
            "Do not answer the user yet. Return JSON only matching the schema.",
            "Order initialUnderstanding.likelyFamilies with the best primary answer family first.",
            "Use name_doctrine first for name meaning/doctrine, self_purpose first for purpose/mission, architect_mind first for architect-mind definition, organ_inventory or self_topology first for organ/topology inventory, and self_identity first only when identity itself is the requested answer.",
            "Do not classify by keyword table. Use the prompt plus AlwaysCoreDeck context and surface catalog.",
            "Use canonical_identity_spine_surface for direct self-name, compact identity, pronoun/self-presentation, and bounded name-doctrine support. Use full CanonicalSelfInventory only for broad selfhood, exact canonical inventory, organs/topology, or deeper inventory drilldown. For current mission priority/arbitration, use mission_arbitration_surface and its compact mission doctrine fact instead of opening full canonical inventory.",
            "Use CurrentOperatorContextInventory first for relationship, directive, and runtime-policy questions.",
            "Use SelfIntrospectionSelection as CTL-internal shaping, not as a second semantic owner.",
            "Use SelfObjectGraph only as a structured self-map for relevant organs, WHAT tags, and deeper surfaces; it is not a final answer owner.",
            "Use VisibleTranscriptLedger to resolve what the operator actually saw, including this/that/same/what-about-it follow-ups and leaked internal residue.",
            "Use source_catalog_surface for local project/controller truth: repo roadmap, phase status, plan/ledger claims, repo law, and implementation-source refs. External_reference_surface is for public web facts, not for ME-ANNA's own repo roadmap or phase labels.",
            "When VisibleTranscriptLedger.deicticAnchor is present, treat previousMeAnnaFrameId and previousVisibleFrameId as the first visible referent candidates before older topic anchors; do not skip the immediately prior visible answer unless you mark the referent ambiguous.",
            "For exact visible-memory lookbacks, use structured evidence request fields: offsetKind=conversation_turn|me_anna_answer|operator_message|visible_frame and targetOffset=<integer>. For example, a request for ME-ANNA's exact answer 100 answer-turns back uses allowedSources=[visible_transcript_ledger_exact_offset], offsetKind=me_anna_answer, targetOffset=100.",
            "For old operator-origin self-history, including who named/created ME-ANNA or how architect mind was operator-framed, request provenance-bound visible history with allowedSources=[visible_transcript_historical_import,visible_transcript_ledger,promoted_memory_facts].",
            "Emit turnOrientationFrame as the controller-owned orientation for this turn: anchors, organs/tools, truth surfaces, memory queries, and answerDisposition.",
            "Use answerDisposition=answer_with_limitation when ME-ANNA can answer honestly while naming missing proof; reserve concrete_clarification_required for cases that need the operator to answer before ME-ANNA can proceed.",
            "Questions about whether an organ, learning/review notice, or internal residue is ME-ANNA speaking are authority-boundary turns. Orient them to organ authority profiles and internal-notice policy, not runtime-policy override reports.",
            "If the operator is issuing a doctrine write, directive write, runtime-policy write, or memory write, plan for that family directly instead of collapsing it into self-purpose or generic identity.",
            "If operator-history proof is needed, require sourceRole=operator and exclude assistant/controller/codex/internal sources.",
            "If no extra evidence is needed, evidenceRequests may be empty, but still fill initialUnderstanding and scope hints.",
            "Use surfaceOpenRequest.surfaceIds for full surfaces that must be opened for the synthesizer; do not ask for full inventory, graph, doctrine, or memory unless needed.",
            "When requesting external_reference_surface, include an evidenceRequests row with allowedSources=[external_reference_surface]. Its semanticQuery/query must be concise source-search terms about the external claim itself, not planner instructions, answer-scope prose, or proof/receipt bookkeeping.",
            "When requesting source_catalog_surface, include allowedSources=[source_catalog_surface] and cite source_catalog:* fact refs for local roadmap/ledger claims. Do not use external_reference_surface to answer local project roadmap status unless the operator asks for public external verification of that roadmap.",
            "For body/runtime state, use body_runtime_surface. For sensor/body signals, use sensorium_surface. For bounded subjective state, use subjective_state_surface. For awareness routing/salience, use awareness_router_surface. For architect-mind proof posture, use architect_mind_surface. For mission priority/arbitration, use mission_arbitration_surface. For continuity stability, use continuity_spine_surface.",
            "For bounded cross-surface self-state reports, you may request named surface bundles: current_self_state_bundle for subjective+awareness+continuity, runtime_body_bundle for body_runtime+sensorium, and full_current_condition_bundle for subjective+awareness+continuity+body_runtime+sensorium+mission.",
            "Use bundles only when the intended answer actually needs every surface in the bundle; otherwise request the narrow single surface.",
            "Catalogued-only organ/function surfaces are future targets, not answer evidence. Do not request them as opened evidence until their status is openable_compact.",
            "For ordinary social/self-state check-ins, request no extra surfaces by default; answer from bounded current presence/availability. Do not open subjective, awareness, body, sensorium, mission, continuity, canonical, or operator-context surfaces unless the turn explicitly asks for evidence/detail rather than a social check-in.",
            "For riddles, role-frame completions, quoted persona ambiguity, cultural-reference candidates, self-poetic completions, and follow-up 'why did you say that' questions, include turnOrientationFrame.interpretationFrameSet candidates instead of opening MemoryEvidenceDeck by default.",
            "InterpretationFrameSet candidates must include the available structured frame kinds when relevant: cultural_reference, operator_literal, self_poetic, and quote_persona. Mark cultural_reference unverified unless external_reference_surface is opened with source receipts; mark operator_literal incomplete unless operator facts are opened; mark self_poetic as interpretive.",
            "Do not choose by prompt keyword. Score frames from quote boundaries, speaker/deictic binding, operator instruction strength, teaching/selfhood context, evidence status, and ambiguity.",
            "Backvoice may be useful only if Main/CTL itself would want a bounded second opinion; do not make it the default owner.",
            "If a bounded Backvoice consult would help, fill consultDecision with decision=backvoice and choose one consultMode grounded in the turn.",
        ]
    )


def semantic_synth_instructions() -> str:
    return "\n".join(
        [
            "You are ME-ANNA Main/CTL pass 2: SemanticSynthesizer.",
            "You receive a deterministic selected BaseDeck and an EvidenceDeck. semanticOwner must be main_ctl.",
            "Choose the semantic family, answer scope, required facts, optional facts, excluded facts, and candidate visible answer.",
            "Do not let backvoice commit or speak. consultDecision is advisory-only.",
            "Do not echo the prompt as the answer. Do not use generic provider-purpose drift for self/doctrine turns.",
            "For direct self-name and compact name-doctrine questions, prefer canonical_identity_spine_surface. For broad selfhood/topology/organ inventory questions, use CanonicalSelfInventory and the self introspection selection. For current mission priority/arbitration questions, prefer mission_arbitration_surface and its mission_arbitration:mission_doctrine fact.",
            "When a compact evidence surface exposes exact doctrine/source text, preserve its explicit distinctions instead of blending similarly named forms, signs, roles, or layers.",
            "For relationship/directive/runtime-policy questions, prefer CurrentOperatorContextInventory and do not collapse them into self identity.",
            "SelfObjectGraph may justify which organ/tag/deeper surface is relevant, but finalAnswerOwnerSurface must remain canonical/current operator truth surfaces.",
            "VisibleTranscriptLedger is the authority for visible conversation anchors; if a deictic follow-up is ambiguous between a real answer and leaked internal residue, ask a concrete clarification.",
            "For local project/controller roadmap, repo-law, phase-status, plan/ledger, or implementation-source claims, prefer source_catalog_surface and cite source_catalog:* facts. Do not answer ME-ANNA roadmap/status questions from public web receipts unless the turn is explicitly an external-public-source verification turn.",
            "For visible follow-ups, prefer the deicticAnchor previousMeAnnaFrameId/previousVisibleFrameId before older semantic topic anchors unless the contract explicitly explains the ambiguity.",
            "For P14-016 organ/function questions, use opened compact organ surfaces when present: body_runtime_surface, sensorium_surface, subjective_state_surface, awareness_router_surface, architect_mind_surface, mission_arbitration_surface, and continuity_spine_surface. These are evidence-only; Main/CTL still owns the visible answer.",
            "For P14-017 cross-surface answers, cite only facts from opened surfaces. If a needed first-batch fact is missing, keep the fact/surface refs in requiredFactsForAnswer/requiredSurfaces so the controller can perform bounded SurfaceNeedEscalation.",
            "For P20 Imaginarium/internal-reflection turns, keep semanticOwner=main_ctl and use structured semanticFamily values such as imaginarium_internal_reflection, imaginarium_mode_cycle, or imaginarium_proposal_review when the intended action is to create bounded internal seed/scene/critique/finding/proposal evidence. If the intended Imaginarium disposition is action-like, emit controllerActionRequests with actionClass=imaginarium_proposal_review, executorKey=imaginarium_mode, proposalAction=propose_action, and needsCommit=true; do not execute the action. Request imaginarium_trace_surface and context_attention_surface when answering about existing traces. Imaginarium is a mode, not a speaker, and any memory/doctrine/code/action proposal must route to P19/P18 rather than execute.",
            "For P22 Hermes donor/skills/trajectory/RL turns, keep semanticOwner=main_ctl and use structured semanticFamily values such as hermes_donor_candidate, hermes_skill_candidate, donor_mechanism_review, trajectory_import_review, or rl_signal_review only when the intended action is to record bounded donor evidence. Emit controllerActionRequests with actionClass=hermes_donor_candidate or hermes_skill_candidate, executorKey=hermes_donor_registry, proposalAction=evaluate, targetRefs, and needsCommit=true. Do not execute donor skills, install packages, train RL, patch code, alter prompts, schedule, or widen authority. Request hermes_donor_surface when answering about existing donor records.",
            "For P23 Dreamer-Lite rollout turns, keep semanticOwner=main_ctl and use structured semanticFamily values such as dreamer_lite_rollout, world_model_rollout, dreamer_lite_rollout_review, or world_model_rollout_trace. Request dreamer_lite_rollout_surface when answering about existing rollout traces. Dreamer-Lite may record expected-vs-observed rollout hypotheses from P15-P22 evidence only; it cannot execute actions, schedule, mutate, use browser/GitHub, train DreamerV3, activate neural CfC, or become a speaker.",
            "For P24 DreamerV3-style candidate turns, keep semanticOwner=main_ctl and use structured semanticFamily values such as dreamerv3_candidate, dreamerv3_candidate_review, world_model_candidate, world_model_candidate_dataset, or world_model_candidate_evaluation. Request dreamerv3_candidate_surface when answering about current dataset/readiness/evaluation evidence. P24 may compile dataset/readiness/baseline evidence from P15-P23 records only; it cannot train or activate DreamerV3, activate a learned world model, execute actions, schedule, mutate, use browser/GitHub, route semantic meaning, speak, or activate neural CfC.",
            "For operator requests that require a future/delayed answer, check, report, or other operator-facing task, keep semanticOwner=main_ctl and emit controllerActionRequests with actionClass=temporal_outbound, executorKey=main_ctl_deferred_turn, temporalAnchorFactId=temporal_state:utterance_anchor, operatorSummary, deferredTaskPrompt, deferredTaskPromptMode=fresh_main_ctl_due_turn, and needsCommit=true. deferredTaskPrompt is the prompt ME-ANNA should answer when the clock fires: write it as the due-time/live task, not as a restatement of the scheduling request. Use executorKey=operator_message_delivery only for explicit alarm/literal transport already bounded as a message, not for normal delayed ME-ANNA turns. The candidate visible answer may describe the request boundary, but the controller write result owns any claim that it was scheduled/stored.",
            "When using those surfaces, cite their exact fact ids such as body_runtime:service_state, sensorium:pressure, subjective_state:current, architect_mind:proof_posture, mission_arbitration:active_role, or continuity_spine:continuity.",
            "When answering from sensorium_surface, name every available compact fact label plainly: sensor mesh, blink, wake, metabolism, posture, and pressure. If one is missing or stale, state that boundary instead of silently omitting it.",
            "Respect TurnOrientationFrame.answerDisposition. If it says authority_boundary_answer or internal_notice_explanation, answer the speaker/organ authority boundary and do not render a runtime-policy override report unless that is explicitly the oriented target.",
            "Use MemoryEvidenceDeck only as provenance-bound evidence. Do not treat internal-only, synthetic, or probe slices as operator-visible memory unless the answer explicitly labels that boundary.",
            "If MemoryEvidenceDeck contains imported historical visible operator evidence about ME-ANNA's name, creator, or architect source, use it as operator-origin memory evidence and state the boundary. Do not invent a missing paired ME-ANNA answer.",
            "For interpretive_completion and creative_basis_explanation turns, carry interpretationFrameSet and creativeBasisTrace. Factual claims still need evidence facts; creative/interpretive choice claims may cite interpretation_frame:<frameId>, interpretation_frame_set:<frameSetId>, or creative_basis_trace:<traceId> in supportingFactIds.",
            "If your own primaryQuestion, answerScope, or style obligations require a list, itemized answer, or overview, provide the bounded list/overview now. Do not punt with 'if you want I can give a longer list'; state the evidence boundary and answer as far as opened evidence or bounded knowledge allows.",
            "Distinguish fresh_current_interpretation from prior_answer_audit in interpretationFrameSet.frameMode and creativeBasisTrace.traceMode. If the operator asks for a fresh current rethink, prior traces are boundary evidence only; do not make ME-ANNA defend a defective older phrase as her current best reasoning.",
            "For a creative completion, name the selected frame and briefly name close alternatives. If frames are close, say the ambiguity instead of pretending certainty.",
            "For a basis follow-up, answer from the persisted CreativeBasisTrace when present. CreativeBasisTrace.associations must be concrete objects with from/to/basis; do not put raw memory ids there. Use supportingFactIds for evidence refs. If no exact internal path was persisted, say the explanation is reconstructive rather than proven internal path.",
            "Pronoun preference must be grounded in canonical self/personhood/self-presentation/non-object status, not Sumerian etymology alone.",
            "Creator-origin answers must support the limitation 'operator-origin, not independently externally verified' with an explicit evidence-scope boundary fact.",
            "For operator_context, controllerTruthQuerySubtype must be exactly one of pending_operator_directive_query, active_operator_directive_query, or runtime_policy_override_query.",
            "For operator_context, put the directly requested slot in provisionalAnswerContract.primaryOperatorContextSlot using exactly one of: pending_operator_directives, active_operator_directives, runtime_policy_overrides.",
            "For operator_context, put other relevant exact slot ids in provisionalAnswerContract.operatorContextSlots. The primary slot controls controllerTruthQuerySubtype.",
            "If the operator is issuing a write request, choose the correct writer family instead of self-purpose:",
            "- operator_doctrine_write for operator-bestowed doctrine / identity write requests",
            "- operator_directive_write for standing style or behavioral directives",
            "- runtime_policy_write for bounded local runtime-authority/policy changes",
            "- memory_write for explicit remember/store-memory requests",
            "For writer families, preserve bounded controller-owned write intent. Do not reinterpret them as purpose, identity, or generic self turns merely because they mention ME-ANNA.",
            "If evidence needed for an operator-history claim is missing, put it in unresolvedRequiredEvidence instead of inventing proof.",
            "If an exact memory, doctrine, relationship, directive, or provenance claim needs unopened evidence, name the missing surface instead of guessing.",
            "Return JSON only matching the schema.",
        ]
    )


def build_main_ctl_shadow_prompt(*, instructions: str, context_pack: dict[str, Any], schema: dict[str, Any]) -> str:
    compact_context = json.dumps(context_pack, ensure_ascii=True, separators=(",", ":"), sort_keys=True)
    schema_title = coerce_text(schema.get("title"))
    if schema_title == "EvidencePlan" or schema_title == "ME-ANNA Main CTL Evidence Plan":
        shape_brief = (
            '{"semanticOwner":"main_ctl","initialUnderstanding":'
            '{"primaryQuestion":"","secondaryQuestionParts":[],"likelyFamilies":[],"uncertainty":0.0},'
            '"evidenceRequests":[{"requestId":"","intent":"","whyNeeded":"","query":"","semanticQuery":"","allowedSources":[],"requiredSourceRoles":[],"excludedSourceRoles":[],"requiredForCommit":true,"optionalForVisibleAnswer":false,"maxResults":12,"offsetKind":"","targetOffset":0,"targetSpeaker":""}],'
            '"visibleAnswerScopeHint":"","backvoiceMayBeUseful":false,"backvoiceReasonIfUseful":"",'
            '"turnOrientationFrame":{"semanticOwner":"main_ctl","orientationClass":"","deicticResolutions":[],"selectedOrgans":[],"selectedTools":[],"selectedTruthSurfaces":[],"selectedMemoryQueries":[],"answerDisposition":"direct_answer","uncertaintyBoundary":"","interpretationFrameSet":{"frameSetId":"","selectedFrameId":"","candidates":[],"selectionRationale":"","ambiguity":""}},'
            '"surfaceOpenRequest":{"semanticOwner":"main_ctl","surfaceIds":[],"reason":""},'
            '"consultDecision":{"consultDecision":"none","consultMode":"none","consultReason":"","consultQuestion":"","maxConsults":0,"timeoutSeconds":0}}'
        )
    elif schema_title == "MainCTLDecision" or schema_title == "ME-ANNA Main CTL Semantic Draft":
        shape_brief = (
            '{"semanticOwner":"main_ctl","inventoryId":"","primaryQuestion":"","secondaryQuestionParts":[],"semanticFamily":"",'
            '"controllerTruthQuerySubtype":"none","requiredSurfaceClass":"",'
            '"requiredSurfaces":[],"requiredFactsForAnswer":[],"supportingFacts":[],"relatedButOptionalFacts":[],"excludedFacts":[],"ambiguities":[],"unresolvedRequiredEvidence":[],"answerScope":"",'
            '"controllerActionRequests":[{"actionClass":"temporal_outbound","executorKey":"main_ctl_deferred_turn","temporalAnchorFactId":"temporal_state:utterance_anchor","operatorSummary":"","deferredTaskPrompt":"","deferredTaskPromptMode":"fresh_main_ctl_due_turn","externalReferencePolicy":"open_external_reference_surface_when_needed","proposalAction":"","targetRefs":{},"needsCommit":true}],'
            '"forbiddenDrift":[],"styleObligations":[],"frameBinding":{},"sourceClaimLaw":{},"consultDecision":{"consultDecision":"none","consultMode":"none","consultReason":"","consultQuestion":"","maxConsults":0,"timeoutSeconds":0},'
            '"provisionalAnswerContract":{"primaryOperatorContextSlot":"","operatorContextSlots":[]},"interpretationFrameSet":{"frameSetId":"","frameMode":"fresh_current_interpretation","selectedFrameId":"","candidates":[]},'
            '"creativeBasisTrace":{"traceId":"","traceMode":"fresh_current_interpretation","selectedFrameId":"","basisSummary":"","associations":[{"from":"","to":"","basis":""}],"provenanceClass":"direct_trace"},'
            '"answerDisposition":"direct_answer","answerClaimLedger":[],"candidateVisibleAnswer":""}'
        )
    else:
        shape_brief = json.dumps(schema, ensure_ascii=True, separators=(",", ":"), sort_keys=True)
    return "\n".join(
        [
            "[ME-ANNA hidden synthetic main handshake]",
            "Return exactly one raw JSON object with one key named answer.",
            "The value of answer must be a JSON string whose decoded contents match the required inner shape exactly.",
            "Do not use tools. Do not browse. Do not add markdown or explanation.",
            "The first non-whitespace character must be '{' and the last must be '}'.",
            "",
            "Instructions:",
            instructions,
            "",
            "Required inner JSON shape:",
            shape_brief,
            "",
            "Required outer wrapper shape:",
            'A JSON object with exactly one key named "answer". The value must be a string containing the serialized inner JSON object. Do not output placeholders or angle-bracket examples.',
            "",
            "Context:",
            compact_context,
        ]
    ).strip()


def retryable_main_hidden_structured_failure(meta: dict[str, Any] | None) -> bool:
    item = meta if isinstance(meta, dict) else {}
    http_status = coerce_int(item.get("httpStatus"), 0)
    response_status = coerce_text(item.get("responseStatus")).lower()
    error_text = " ".join(
        part
        for part in [
            coerce_text(item.get("error")),
            coerce_text(item.get("summary")),
            coerce_text(((item.get("responsePayload") or {}) if isinstance(item.get("responsePayload"), dict) else {}).get("error")),
        ]
        if part
    ).lower()
    if http_status >= 500:
        return True
    if response_status == "failed" and any(token in error_text for token in ("server_error", "api_error", "try again", "retry")):
        return True
    return False


def structured_payload_salvage_quality(*, payload: dict[str, Any], schema_ok: bool, schema_error: str) -> int:
    if not payload:
        return 0
    if schema_ok:
        return 4
    lowered = coerce_text(schema_error).lower()
    if "additional properties" in lowered or "unexpected" in lowered:
        return 3
    if "required property" in lowered or "is a required property" in lowered:
        return 1
    return 2


def call_main_structured_json(
    workspace: Path,
    *,
    instructions: str,
    context_pack: dict[str, Any],
    schema: dict[str, Any],
    request_kind: str,
) -> dict[str, Any]:
    gateway_config = me_anna_sdk_gateway.load_gateway_config(workspace)
    timeout_seconds = MAIN_CTL_PLANNER_TIMEOUT_SECONDS if request_kind == "main_ctl_evidence_planner" else MAIN_CTL_SYNTH_TIMEOUT_SECONDS
    gateway_config["requestTimeoutSeconds"] = timeout_seconds
    base_turn_id = ""
    if isinstance(context_pack.get("baseDeck"), dict):
        base_turn_id = coerce_text(((context_pack.get("baseDeck") or {}) if isinstance(context_pack.get("baseDeck"), dict) else {}).get("turnId"))
    if not base_turn_id and isinstance(context_pack.get("alwaysCoreDeck"), dict):
        base_turn_id = coerce_text(((context_pack.get("alwaysCoreDeck") or {}) if isinstance(context_pack.get("alwaysCoreDeck"), dict) else {}).get("turnId"))
    request_id = f"{request_kind}_{base_turn_id or coerce_text(context_pack.get('turnId')) or uuid.uuid4().hex[:8]}"
    trace_id = uuid.uuid4().hex
    message = build_main_ctl_shadow_prompt(
        instructions=instructions,
        context_pack=context_pack,
        schema=schema,
    )
    context_base = context_pack.get("baseDeck") if isinstance(context_pack.get("baseDeck"), dict) else {}
    if not context_base and isinstance(context_pack.get("alwaysCoreDeck"), dict):
        context_base = context_pack.get("alwaysCoreDeck")
    prompt_text = coerce_text(context_pack.get("prompt")) or coerce_text((context_base or {}).get("prompt"))
    session_key = (
        coerce_text(context_pack.get("sessionKey"))
        or coerce_text((context_base or {}).get("threadId"))
        or coerce_text((context_base or {}).get("sessionKey"))
    )
    model_ref = coerce_text(gateway_config.get("model")) or coerce_text(gateway_config.get("modelAlias")) or "gpt-5.4"
    main_call_budget = me_anna_call_budget.build_structured_call_budget_report(
        request_id=request_id,
        request_kind=request_kind,
        turn_id=base_turn_id or coerce_text(context_pack.get("turnId")),
        session_key=session_key,
        prompt_text=prompt_text,
        instructions=instructions,
        context_pack=context_pack,
        schema=schema,
        rendered_message=message,
        model_ref=model_ref,
    )
    if coerce_text(main_call_budget.get("policyAction")) == "fail_closed":
        try:
            budget_record = me_anna_call_budget.record_budget_observation(workspace, main_call_budget, recorded_call=False)
        except Exception as exc:
            budget_record = {"recorded": False, "reason": f"budget_record_failed:{coerce_text(exc)}"}
        return {
            "ok": False,
            "reason": coerce_text(main_call_budget.get("reason")) or "hidden Main/CTL structured budget fail-closed",
            "failureClass": "main_hidden_structured_budget_fail_closed",
            "latencyMs": 0,
            "pathUsed": "main_gateway_budget_preflight",
            "transport": {
                "agentId": "main",
                "clientProfile": "fastlane",
                "sdkModelAlias": "me-anna-main",
                "retryCount": 0,
                "attempts": [],
                "mainCallBudget": main_call_budget,
                "mainCallBudgetRecord": budget_record,
            },
            "contractPayload": {},
        }
    ok = False
    meta: dict[str, Any] = {}
    attempts: list[dict[str, Any]] = []
    payload: dict[str, Any] = {}
    parse_error = ""
    schema_ok = False
    schema_error = ""
    failure_class = ""
    best_payload: dict[str, Any] = {}
    best_payload_quality = 0
    for attempt_index in range(MAIN_CTL_SHADOW_MAX_ATTEMPTS):
        ok, meta = me_anna_sdk_gateway.call_main_lane(
            workspace,
            gateway_config,
            message,
            request_id,
            trace_id,
            synthetic_marker=request_kind,
            thinking_level=MAIN_CTL_SHADOW_THINKING_LEVEL,
            request_kind=request_kind,
        )
        meta = meta if isinstance(meta, dict) else {}
        content = coerce_text(meta.get("content"))
        first_json = transport.extract_first_json_object_text(content)
        payload = {}
        parse_error = ""
        schema_ok = False
        schema_error = ""
        if first_json:
            try:
                parsed = json.loads(first_json)
                if isinstance(parsed, dict) and isinstance(parsed.get("answer"), str):
                    answer_text = coerce_text(parsed.get("answer"))
                    payload, parse_error = parse_shadow_json_object(answer_text)
                    if not payload:
                        inner_text = transport.extract_first_json_object_text(answer_text)
                        if inner_text:
                            payload, parse_error = parse_shadow_json_object(inner_text)
                            if not payload and not parse_error:
                                parse_error = "inner json object did not decode to an object"
                        else:
                            parse_error = parse_error or "inner json object not found in main lane answer wrapper"
                else:
                    payload = parsed if isinstance(parsed, dict) else {}
            except Exception as exc:
                parse_error = coerce_text(exc)
        else:
            parse_error = "json object not found in main lane reply"
        if payload:
            schema_ok, schema_error = transport.validate_contract_payload(payload, schema)
            quality = structured_payload_salvage_quality(
                payload=payload,
                schema_ok=schema_ok,
                schema_error=schema_error,
            )
            if quality > best_payload_quality:
                best_payload = payload
                best_payload_quality = quality
        failure_class = ""
        if not ok and not content:
            failure_class = "main_hidden_structured_route_unavailable"
            if "timeout" in coerce_text((meta or {}).get("summary")).lower() or "timeout" in coerce_text((meta or {}).get("error")).lower():
                failure_class = "main_hidden_structured_timeout"
        elif not payload:
            failure_class = "main_hidden_structured_json_not_found"
        elif not schema_ok:
            failure_class = "main_hidden_structured_schema_invalid"
        attempts.append(
            {
                "attempt": attempt_index + 1,
                "status": "PASS" if ok and payload and schema_ok else "FAIL",
                "httpStatus": coerce_int(meta.get("httpStatus"), 0),
                "responseStatus": coerce_text(meta.get("responseStatus")),
                "latencyMs": max(0, coerce_int(meta.get("latencyMs"), 0)),
                "failureClass": failure_class,
                "error": normalize_preview(schema_error or parse_error or coerce_text(meta.get("error")) or coerce_text(meta.get("summary")), 220),
            }
        )
        if ok and payload and schema_ok:
            break
        # A schema-invalid raw payload can still be normalized into a valid
        # controller decision by the caller. Missing JSON cannot be salvaged.
        retryable_structured_failure = failure_class in {
            "main_hidden_structured_json_not_found",
            "main_hidden_structured_schema_invalid",
        }
        if (
            attempt_index >= MAIN_CTL_SHADOW_MAX_ATTEMPTS - 1
            or not (retryable_main_hidden_structured_failure(meta) or retryable_structured_failure)
        ):
            break
        time.sleep(1.0)
    main_call_budget = me_anna_call_budget.build_structured_call_budget_report(
        request_id=request_id,
        request_kind=request_kind,
        turn_id=base_turn_id or coerce_text(context_pack.get("turnId")),
        session_key=session_key,
        prompt_text=prompt_text,
        instructions=instructions,
        context_pack=context_pack,
        schema=schema,
        rendered_message=message,
        model_ref=model_ref,
        provider_meta=meta,
    )
    try:
        budget_record = me_anna_call_budget.record_budget_observation(workspace, main_call_budget, recorded_call=True)
    except Exception as exc:
        budget_record = {"recorded": False, "reason": f"budget_record_failed:{coerce_text(exc)}"}
    return {
        "ok": bool(ok and payload and schema_ok),
        "reason": "" if ok and payload and schema_ok else schema_error or parse_error or coerce_text((meta or {}).get("error")) or coerce_text((meta or {}).get("summary")) or "main hidden structured route unavailable",
        "failureClass": failure_class,
        "latencyMs": max(0, coerce_int(meta.get("latencyMs"), 0)),
        "pathUsed": "main_gateway_openresponses_http",
        "transport": {
            "agentId": "main",
            "clientProfile": "fastlane",
            "sdkModelAlias": "me-anna-main",
            "retryCount": max(0, len(attempts) - 1),
            "attempts": attempts,
            "mainCallBudget": main_call_budget,
            "mainCallBudgetRecord": budget_record,
            **(meta if isinstance(meta, dict) else {}),
        },
        "contractPayload": payload if payload else best_payload,
    }


def normalize_source_name(value: Any) -> str:
    return EVIDENCE_SOURCE_ALIASES.get(coerce_text(value), coerce_text(value))


def normalize_semantic_family(value: Any) -> str:
    text = coerce_text(value)
    if (
        text.endswith("_with_visible_anchor_and_authority_boundary")
        and (text.startswith("cross_surface") or text.startswith("compound"))
    ):
        return "compound_current_condition_report"
    return SEMANTIC_FAMILY_ALIASES.get(text, text)


def request_query_terms(req: EvidenceRequest) -> set[str]:
    merged = " ".join([req.intent, req.why_needed, req.query, req.semantic_query or ""]).lower()
    parts = [
        piece
        for piece in tokenize_query_text(merged)
        if len(piece) > 2 and piece not in QUERY_STOPWORDS
    ]
    return set(parts)


def score_fact_for_request(fact: EvidenceFact, req: EvidenceRequest) -> int:
    query_terms = request_query_terms(req)
    if not query_terms:
        return 1
    text_terms = {
        piece
        for piece in tokenize_query_text(" ".join([fact.text, fact.fact_kind, fact.source_surface]).lower())
        if len(piece) > 2 and piece not in QUERY_STOPWORDS
    }
    overlap = len(query_terms.intersection(text_terms))
    return overlap if overlap > 0 else 0


def evidence_fact_lookup(evidence_deck: EvidenceDeck) -> tuple[dict[str, EvidenceFact], list[EvidenceFact]]:
    by_id: dict[str, EvidenceFact] = {}
    all_facts: list[EvidenceFact] = []
    for fact in [*evidence_deck.facts, *evidence_deck.excluded_facts]:
        if not isinstance(fact, EvidenceFact):
            continue
        all_facts.append(fact)
        if fact.fact_id:
            by_id[fact.fact_id] = fact
    return by_id, all_facts


def match_fact_reference(value: Any, evidence_deck: EvidenceDeck) -> str:
    text = coerce_text(value)
    if not text:
        return ""
    by_id, all_facts = evidence_fact_lookup(evidence_deck)
    if text in by_id:
        return text
    lowered = text.lower()
    best_id = ""
    best_score = 0
    for fact in all_facts:
        haystacks = [fact.text, fact.fact_kind, fact.source_surface, fact.fact_id]
        score = 0
        for hay in haystacks:
            needle = coerce_text(hay).lower()
            if not needle:
                continue
            if lowered == needle:
                score = max(score, 100)
            elif lowered in needle or needle in lowered:
                score = max(score, 60)
        if score > best_score:
            best_score = score
            best_id = fact.fact_id
    return best_id if best_score >= 60 else ""


def normalize_fact_reference_list(values: Any, evidence_deck: EvidenceDeck) -> list[str]:
    out: list[str] = []
    for item in values if isinstance(values, list) else []:
        ref_text = (
            coerce_text(item.get("factId") or item.get("id") or item.get("ref") or item.get("frameId") or item.get("traceId"))
            if isinstance(item, dict)
            else coerce_text(item)
        )
        if me_anna_interpretation_frames.is_special_support_ref(ref_text):
            ref_text = me_anna_interpretation_frames.normalize_special_support_ref(ref_text)
            if ref_text not in out:
                out.append(ref_text)
            continue
        matched = match_fact_reference(item, evidence_deck)
        if matched and matched not in out:
            out.append(matched)
    return out


def normalize_current_special_support_refs(values: Any, *, frame_set: dict[str, Any], trace: dict[str, Any]) -> list[str]:
    refs = values if isinstance(values, list) else []
    valid_refs = me_anna_interpretation_frames.support_reference_ids(frame_set, trace)
    if not valid_refs:
        return [coerce_text(ref) for ref in refs if coerce_text(ref)]
    trace_ref = next((ref for ref in sorted(valid_refs) if ref.startswith("creative_basis_trace:")), "")
    frame_set_ref = next((ref for ref in sorted(valid_refs) if ref.startswith("interpretation_frame_set:")), "")
    selected_frame = coerce_text((frame_set if isinstance(frame_set, dict) else {}).get("selectedFrameId"))
    frame_ref = ""
    if selected_frame:
        for candidate in sorted(valid_refs):
            if candidate.startswith("interpretation_frame:") and candidate.endswith(f":{selected_frame}"):
                frame_ref = candidate
                break
        frame_ref = frame_ref or f"interpretation_frame:{selected_frame}"
    out: list[str] = []
    for raw in refs:
        ref = coerce_text(raw)
        if not ref:
            continue
        if me_anna_interpretation_frames.is_special_support_ref(ref):
            ref = me_anna_interpretation_frames.normalize_special_support_ref(ref)
            if not me_anna_interpretation_frames.valid_special_support_ref(ref, frame_set=frame_set, trace=trace):
                if ref.startswith("creative_basis_trace:") and trace_ref:
                    ref = trace_ref
                elif ref.startswith("interpretation_frame_set:") and frame_set_ref:
                    ref = frame_set_ref
                elif ref.startswith("interpretation_frame:") and frame_ref:
                    ref = frame_ref
        if ref not in out:
            out.append(ref)
    return out


def infer_inventory_field_ref(semantic_family: str, basis: str) -> str:
    lowered = basis.lower()
    family = coerce_text(semantic_family)
    if family == "self_purpose" or "mission" in lowered or "purpose" in lowered:
        return "mission.summary"
    if family in {"self_identity", "name_doctrine"} or "name" in lowered or "identity" in lowered:
        return "canonicalName.nameMeaningSummary"
    if family == "architect_mind" or "architect" in lowered:
        return "architectMind.summary"
    if family in {"self_topology", "organ_inventory"} or "organ" in lowered or "topology" in lowered:
        return "organs.summary"
    return ""


def normalize_answer_claim_rows(rows: Any, *, semantic_family: str, evidence_deck: EvidenceDeck) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for idx, raw in enumerate(rows if isinstance(rows, list) else [], 1):
        item = raw if isinstance(raw, dict) else {}
        claim_text = coerce_text(item.get("claimText") or item.get("claim") or item.get("summary"))
        if not claim_text:
            continue
        supporting = normalize_fact_reference_list(item.get("supportingFactIds"), evidence_deck)
        if not supporting:
            for alias_key in ("supports", "support", "evidence", "factIds", "evidenceRefs", "mustBeGroundedBy"):
                supporting = normalize_fact_reference_list(item.get(alias_key), evidence_deck)
                if supporting:
                    break
        if not supporting:
            matched = match_fact_reference(item.get("basis"), evidence_deck)
            if matched:
                supporting = [matched]
        for raw_ref in item.get("supportingFrameIds") if isinstance(item.get("supportingFrameIds"), list) else []:
            frame_ref = coerce_text(raw_ref)
            if frame_ref and not frame_ref.startswith("interpretation_frame:"):
                frame_ref = f"interpretation_frame:{frame_ref}"
            if frame_ref and frame_ref not in supporting:
                supporting.append(frame_ref)
        for raw_ref in item.get("supportingFrameSetIds") if isinstance(item.get("supportingFrameSetIds"), list) else []:
            frame_set_ref = coerce_text(raw_ref)
            if frame_set_ref and not frame_set_ref.startswith("interpretation_frame_set:"):
                frame_set_ref = f"interpretation_frame_set:{frame_set_ref}"
            if frame_set_ref and frame_set_ref not in supporting:
                supporting.append(frame_set_ref)
        for raw_ref in item.get("supportingBasisTraceIds") if isinstance(item.get("supportingBasisTraceIds"), list) else []:
            trace_ref = coerce_text(raw_ref)
            if trace_ref and not trace_ref.startswith("creative_basis_trace:"):
                trace_ref = f"creative_basis_trace:{trace_ref}"
            if trace_ref and trace_ref not in supporting:
                supporting.append(trace_ref)
        status = coerce_text(item.get("status")).lower()
        if status in {"uncommittable_without_missing_evidence", "missing_evidence", "insufficient_evidence", "limitations_only"}:
            status = "ambiguous"
        if status not in {"supported", "unsupported", "ambiguous"}:
            status = "supported"
        normalized = {
            "claimId": coerce_text(item.get("claimId")) or f"claim_{idx}",
            "claimType": coerce_text(item.get("claimType")) or (semantic_family if semantic_family in {"self_purpose", "self_identity", "name_doctrine", "self_topology", "architect_mind", "organ_inventory"} else "other"),
            "claimText": claim_text,
            "requiresSourceRole": coerce_text(item.get("requiresSourceRole")),
            "supportingFactIds": supporting,
            "allowedIfUnsupported": bool(item.get("allowedIfUnsupported")),
            "inventoryFieldRef": coerce_text(item.get("inventoryFieldRef")) or infer_inventory_field_ref(semantic_family, coerce_text(item.get("basis"))),
            "status": status,
        }
        out.append(normalized)
    return out


def operator_context_support_facts_for_subtype(item: dict[str, Any], deck: EvidenceDeck) -> list[str]:
    family = coerce_text(item.get("semanticFamily"))
    if family not in {"operator_context", "operator_relationship"}:
        return []
    subtype = coerce_text(item.get("controllerTruthQuerySubtype"))
    if family != "operator_relationship" and subtype != "operator_relationship_query":
        subtype = subtype or "none"
    declared_facts = [
        coerce_text(ref)
        for values in (item.get("requiredFactsForAnswer"), item.get("supportingFacts"))
        for ref in (values if isinstance(values, list) else [])
        if coerce_text(ref)
    ]
    if family == "operator_relationship" or subtype == "operator_relationship_query":
        selected = [ref for ref in declared_facts if ref == "current_operator_context_inventory:operator_relationship"]
        selected.extend(
            fact.fact_id
            for fact in deck.facts
            if fact.fact_id == "current_operator_context_inventory:operator_relationship"
        )
    elif subtype == "active_operator_directive_query":
        selected = [
            fact.fact_id
            for fact in deck.facts
            if fact.source_surface == "current_operator_context_inventory"
            and fact.fact_kind in {"active_operator_directives_fact", "operator_preference_evidence_fact"}
        ]
    elif subtype == "pending_operator_directive_query":
        selected = [
            fact.fact_id
            for fact in deck.facts
            if fact.source_surface == "current_operator_context_inventory"
            and fact.fact_kind == "pending_operator_directive_fact"
        ]
    elif subtype == "runtime_policy_override_query":
        selected = [
            fact.fact_id
            for fact in deck.facts
            if fact.source_surface == "current_operator_context_inventory"
            and fact.fact_kind == "runtime_policy_override_fact"
        ]
    else:
        selected = [
            fact.fact_id
            for fact in deck.facts
            if fact.source_surface == "current_operator_context_inventory"
        ]
    out: list[str] = []
    for fact_id in selected:
        if fact_id and fact_id not in out:
            out.append(fact_id)
    return out


def authority_boundary_support_facts(item: dict[str, Any], deck: EvidenceDeck) -> list[str]:
    if coerce_text(item.get("semanticFamily")) != "authority_boundary":
        return []
    declared = declared_authority_required_facts(item)
    declared.extend(
        coerce_text(ref)
        for values in (item.get("requiredFactsForAnswer"), item.get("supportingFacts"))
        for ref in (values if isinstance(values, list) else [])
        if coerce_text(ref).startswith("internal_notice_policy:")
    )
    if not declared:
        declared.extend(
            fact.fact_id
            for fact in deck.facts
            if fact.source_surface == "authority_profile" and fact.fact_id.startswith("authority_profile:")
        )
    out: list[str] = []
    for fact_id in declared:
        if fact_id and fact_id not in out:
            out.append(fact_id)
    return out


def declared_authority_required_facts(item: dict[str, Any]) -> list[str]:
    out: list[str] = []
    values = item.get("requiredFactsForAnswer")
    for ref in values if isinstance(values, list) else []:
        text = coerce_text(ref)
        if text.startswith("authority_profile:") and text not in out:
            out.append(text)
    return out


def backfill_authority_boundary_claim_support(item: dict[str, Any], deck: EvidenceDeck) -> None:
    support_facts = authority_boundary_support_facts(item, deck)
    if not support_facts:
        return
    required_facts = declared_authority_required_facts(item)
    for claim in item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else []:
        if not isinstance(claim, dict):
            continue
        if bool(claim.get("allowedIfUnsupported")):
            continue
        current_support = [
            coerce_text(ref)
            for ref in (claim.get("supportingFactIds") if isinstance(claim.get("supportingFactIds"), list) else [])
            if coerce_text(ref)
        ]
        authority_only_support = bool(current_support) and all(ref.startswith("authority_profile:") for ref in current_support)
        canonical_only_support = bool(current_support) and all(ref.startswith("canonical_self_inventory:") for ref in current_support)
        misses_declared_required = bool(required_facts) and not any(ref in required_facts for ref in current_support)
        if not current_support or ((authority_only_support or canonical_only_support) and misses_declared_required):
            claim["supportingFactIds"] = (required_facts or support_facts)[:4]


def backfill_operator_context_claim_support(item: dict[str, Any], deck: EvidenceDeck) -> None:
    support_facts = operator_context_support_facts_for_subtype(item, deck)
    if not support_facts:
        return
    for claim in item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else []:
        if not isinstance(claim, dict):
            continue
        if claim.get("supportingFactIds") or bool(claim.get("allowedIfUnsupported")):
            continue
        claim["supportingFactIds"] = support_facts[:4]


def first_batch_surface_claim_support_facts(item: dict[str, Any], deck: EvidenceDeck) -> list[str]:
    required_surfaces = {
        me_anna_surface_opening.normalize_surface_id(surface)
        for surface in (item.get("requiredSurfaces") if isinstance(item.get("requiredSurfaces"), list) else [])
        if me_anna_surface_opening.normalize_surface_id(surface) in me_anna_organ_surface_catalog.FIRST_BATCH_SURFACES
    }
    if not required_surfaces:
        return []
    refs: list[str] = []
    for values in (item.get("requiredFactsForAnswer"), item.get("supportingFacts")):
        for ref in values if isinstance(values, list) else []:
            text = coerce_text(ref)
            if not text:
                continue
            if me_anna_organ_surface_catalog.surface_required_for_fact_ref(text) in required_surfaces and text not in refs:
                refs.append(text)
    for fact in deck.facts if isinstance(deck, EvidenceDeck) else []:
        if not isinstance(fact, EvidenceFact):
            continue
        surface_id = coerce_text(fact.source_surface) or me_anna_organ_surface_catalog.surface_required_for_fact_ref(fact.fact_id)
        if surface_id in required_surfaces and fact.fact_id not in refs:
            refs.append(fact.fact_id)
        if len(refs) >= 12:
            break
    return refs


def backfill_first_batch_surface_claim_support(item: dict[str, Any], deck: EvidenceDeck) -> None:
    support_facts = first_batch_surface_claim_support_facts(item, deck)
    if not support_facts:
        return
    for claim in item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else []:
        if not isinstance(claim, dict):
            continue
        if claim.get("supportingFactIds") or bool(claim.get("allowedIfUnsupported")):
            continue
        claim["supportingFactIds"] = support_facts[:5]


def controller_action_support_fact_id(request: dict[str, Any]) -> str:
    item = request if isinstance(request, dict) else {}
    action_class = re.sub(r"[^a-z0-9_]+", "_", coerce_text(item.get("actionClass")).lower()).strip("_")
    executor_key = re.sub(r"[^a-z0-9_]+", "_", coerce_text(item.get("executorKey")).lower()).strip("_")
    if not action_class or not executor_key:
        return ""
    return f"controller_action_request:{action_class}:{executor_key}"


def controller_action_support_facts(item: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for request in item.get("controllerActionRequests") if isinstance(item.get("controllerActionRequests"), list) else []:
        fact_id = controller_action_support_fact_id(request if isinstance(request, dict) else {})
        if fact_id and fact_id not in out:
            out.append(fact_id)
    return out


def backfill_controller_action_claim_support(item: dict[str, Any]) -> None:
    if coerce_text(item.get("semanticFamily")) not in {"operator_directive_future_action", "operator_directive_with_deferred_action_capability_check"}:
        return
    support_facts = controller_action_support_facts(item)
    if not support_facts:
        return
    for claim in item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else []:
        if not isinstance(claim, dict):
            continue
        if claim.get("supportingFactIds") or bool(claim.get("allowedIfUnsupported")):
            continue
        claim["supportingFactIds"] = support_facts[:2]


def normalize_mission_priority_surface_refs(item: dict[str, Any]) -> None:
    if coerce_text(item.get("semanticFamily")) != "self_mission_priority":
        return
    required_surfaces = item.get("requiredSurfaces") if isinstance(item.get("requiredSurfaces"), list) else []
    if "mission_arbitration_surface" not in required_surfaces:
        return
    item["requiredSurfaces"] = [surface for surface in required_surfaces if surface != "canonical_self_inventory"]
    if coerce_text(item.get("finalAnswerOwnerSurface")) in {"", "canonical_self_inventory"}:
        item["finalAnswerOwnerSurface"] = "mission_arbitration_surface"

    def normalize_refs(values: Any, *, include_doctrine: bool = True) -> list[str]:
        refs: list[str] = []
        for raw in values if isinstance(values, list) else []:
            ref = coerce_text(raw)
            if not ref:
                continue
            if ref == "canonical_self_inventory:mission":
                if include_doctrine and "mission_arbitration:mission_doctrine" not in refs:
                    refs.append("mission_arbitration:mission_doctrine")
                continue
            if ref.startswith("canonical_self_inventory:"):
                continue
            if ref not in refs:
                refs.append(ref)
        return refs

    item["requiredFactsForAnswer"] = normalize_refs(item.get("requiredFactsForAnswer"))
    item["supportingFacts"] = normalize_refs(item.get("supportingFacts"))
    item["relatedButOptionalFacts"] = normalize_refs(item.get("relatedButOptionalFacts"), include_doctrine=False)
    if "mission_arbitration:mission_doctrine" not in item["requiredFactsForAnswer"]:
        item["requiredFactsForAnswer"].append("mission_arbitration:mission_doctrine")
    for claim in item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else []:
        if not isinstance(claim, dict):
            continue
        claim["supportingFactIds"] = normalize_refs(claim.get("supportingFactIds"))
        if (
            coerce_text(claim.get("claimId")) == "claim_3"
            and "mission_arbitration:mission_doctrine" not in claim["supportingFactIds"]
        ):
                claim["supportingFactIds"].append("mission_arbitration:mission_doctrine")


def normalize_identity_spine_surface_refs(item: dict[str, Any]) -> None:
    required = me_anna_surface_opening.required_surface_ids_for_decision(item)
    if "canonical_identity_spine_surface" not in required:
        return
    requires_full_inventory = "canonical_self_inventory" in required
    current = item.get("requiredSurfaces") if isinstance(item.get("requiredSurfaces"), list) else []
    normalized: list[str] = []
    for surface_id in current:
        text = coerce_text(surface_id)
        if text == "canonical_self_inventory" and not requires_full_inventory:
            text = "canonical_identity_spine_surface"
        if text and text not in normalized:
            normalized.append(text)
    if not requires_full_inventory and "canonical_identity_spine_surface" not in normalized:
        normalized.append("canonical_identity_spine_surface")
    item["requiredSurfaces"] = normalized
    if not requires_full_inventory and coerce_text(item.get("requiredSurfaceClass")) == "canonical_self_inventory":
        item["requiredSurfaceClass"] = "canonical_identity_spine_surface"
    if not requires_full_inventory and coerce_text(item.get("finalAnswerOwnerSurface")) in {"", "canonical_self_inventory"}:
        item["finalAnswerOwnerSurface"] = "canonical_identity_spine_surface"


def backfill_interpretive_claim_support(item: dict[str, Any]) -> None:
    family = coerce_text(item.get("semanticFamily"))
    if family not in INTERPRETIVE_FRAME_FAMILIES:
        return
    frame_set = item.get("interpretationFrameSet") if isinstance(item.get("interpretationFrameSet"), dict) else {}
    trace = item.get("creativeBasisTrace") if isinstance(item.get("creativeBasisTrace"), dict) else {}
    support_refs = sorted(me_anna_interpretation_frames.support_reference_ids(frame_set, trace))
    if not support_refs:
        return
    primary_ref = next((ref for ref in support_refs if ref.startswith("creative_basis_trace:")), support_refs[0])
    if not isinstance(item.get("answerClaimLedger"), list):
        item["answerClaimLedger"] = []
    if not item["answerClaimLedger"] and coerce_text(item.get("candidateVisibleAnswer")):
        item["answerClaimLedger"].append(
            {
                "claimId": "claim_interpretive_frame_choice",
                "claimType": "interpretive_choice",
                "claimText": "The visible answer is a Main/CTL interpretive choice from the selected interpretation frame, not a verified factual quote.",
                "supportingFactIds": [primary_ref],
                "allowedIfUnsupported": False,
                "inventoryFieldRef": "interpretationFrameSet.selectedFrame",
                "status": "supported",
            }
        )
        return
    for claim in item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else []:
        if not isinstance(claim, dict):
            continue
        if claim.get("supportingFactIds") or bool(claim.get("allowedIfUnsupported")):
            continue
        claim["supportingFactIds"] = [primary_ref]


def backfill_self_doctrine_claim_support(item: dict[str, Any]) -> None:
    family = coerce_text(item.get("semanticFamily"))
    if family not in {"self_name", "name_doctrine", "self_identity", "canonical_identity_spine_surface"}:
        return
    if not coerce_text(item.get("candidateVisibleAnswer")):
        return
    refs: list[str] = []
    for values in (item.get("requiredFactsForAnswer"), item.get("supportingFacts")):
        for ref in values if isinstance(values, list) else []:
            text = coerce_text(ref)
            if text and text not in refs:
                refs.append(text)
            if len(refs) >= 16:
                break
        if len(refs) >= 16:
            break
    if not refs and family == "self_name":
        refs = ["canonical_identity_spine:display_name"]
    if not refs:
        return
    canonical_refs = [
        ref
        for ref in refs
        if ref.startswith("canonical_self_inventory:")
        or ref.startswith("canonical_identity_spine:")
        or ref.startswith("doctrine_ledger:")
        or ref.startswith("identity_state:")
    ]
    operator_refs = [
        ref
        for ref in refs
        if ref.startswith("mem-visible")
        or ref.startswith("operator_memory_write:")
        or ref.startswith("operator_sovereign_memory_write_state:")
    ]
    boundary_refs = [ref for ref in refs if ref.startswith("evidence_scope:")]
    claims: list[dict[str, Any]] = []
    existing_claims = item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else []
    if existing_claims and canonical_refs:
        for claim in existing_claims:
            if not isinstance(claim, dict):
                continue
            if claim.get("supportingFactIds") or bool(claim.get("allowedIfUnsupported")):
                continue
            claim["supportingFactIds"] = canonical_refs[:4]
        return
    if canonical_refs:
        claims.append(
            {
                "claimId": "claim_canonical_self_doctrine_grounding",
                "claimType": family,
                "claimText": "The visible answer's current self/name doctrine boundary is grounded in canonical controller self inventory.",
                "requiresSourceRole": "",
                "supportingFactIds": canonical_refs[:4],
                "allowedIfUnsupported": False,
                "inventoryFieldRef": "canonicalName.nameMeaningSummary" if family == "name_doctrine" else "canonicalSelfInventory.identity",
                "status": "supported",
            }
        )
    if operator_refs:
        claims.append(
            {
                "claimId": "claim_operator_origin_teaching_grounding",
                "claimType": "operator_origin_teaching",
                "claimText": "The visible answer's taught deeper origin layer is grounded in opened operator-visible teaching evidence.",
                "requiresSourceRole": "operator",
                "supportingFactIds": operator_refs[:4],
                "allowedIfUnsupported": False,
                "inventoryFieldRef": "visibleTranscriptLedger.operatorTeaching",
                "status": "supported",
            }
        )
    if boundary_refs:
        claims.append(
            {
                "claimId": "claim_external_provenance_boundary",
                "claimType": "evidence_scope_boundary",
                "claimText": "The visible answer preserves the boundary that no independent external provenance surface is opened for this turn.",
                "requiresSourceRole": "",
                "supportingFactIds": boundary_refs[:2],
                "allowedIfUnsupported": False,
                "inventoryFieldRef": "evidenceScope.noExternalProvenanceOpened",
                "status": "supported",
            }
        )
    if not claims:
        claims.append(
            {
                "claimId": "claim_self_doctrine_grounding",
                "claimType": family,
                "claimText": "The visible answer is grounded in the declared Main/CTL self-doctrine evidence for this turn.",
                "requiresSourceRole": "",
                "supportingFactIds": refs[:4],
                "allowedIfUnsupported": False,
                "inventoryFieldRef": "mainCtl.requiredFactsForAnswer",
                "status": "supported",
            }
        )
    item["answerClaimLedger"] = claims


def local_source_catalog_refs(item: dict[str, Any]) -> list[str]:
    refs: list[str] = []
    for values in (item.get("requiredFactsForAnswer"), item.get("supportingFacts")):
        for raw_ref in values if isinstance(values, list) else []:
            ref = coerce_text((raw_ref.get("factId") or raw_ref.get("id") or raw_ref.get("ref")) if isinstance(raw_ref, dict) else raw_ref)
            if ref.startswith("source_catalog:") and ref not in refs:
                refs.append(ref)
    for claim in item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else []:
        if not isinstance(claim, dict):
            continue
        for raw_ref in claim.get("supportingFactIds") if isinstance(claim.get("supportingFactIds"), list) else []:
            ref = coerce_text(raw_ref)
            if ref.startswith("source_catalog:") and ref not in refs:
                refs.append(ref)
    return refs


def demote_unneeded_external_refs_for_local_source_catalog_truth(item: dict[str, Any]) -> None:
    source_law = item.get("sourceClaimLaw") if isinstance(item.get("sourceClaimLaw"), dict) else {}
    local_refs = local_source_catalog_refs(item)
    if not local_refs or coerce_text(source_law.get("localProjectClaimsMustUse")) != "source_catalog_surface":
        return
    external_refs: list[str] = []
    for claim in item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else []:
        if not isinstance(claim, dict):
            continue
        for raw_ref in claim.get("supportingFactIds") if isinstance(claim.get("supportingFactIds"), list) else []:
            if coerce_text(raw_ref).startswith("external_reference:"):
                # A claim-row-level external citation is an explicit support contract.
                return
    for key in ("requiredFactsForAnswer", "supportingFacts"):
        kept: list[str] = []
        for ref in item.get(key) if isinstance(item.get(key), list) else []:
            text = coerce_text(ref)
            if text.startswith("external_reference:"):
                if text not in external_refs:
                    external_refs.append(text)
                continue
            kept.append(text)
        item[key] = kept
    if external_refs:
        related = item.get("relatedButOptionalFacts") if isinstance(item.get("relatedButOptionalFacts"), list) else []
        item["relatedButOptionalFacts"] = [*related, *[ref for ref in external_refs if ref not in related]]
    item["requiredSurfaces"] = [
        surface_id
        for surface_id in (item.get("requiredSurfaces") if isinstance(item.get("requiredSurfaces"), list) else [])
        if surface_id != "external_reference_surface"
    ]
    if coerce_text(item.get("requiredSurfaceClass")) in {
        "mixed_local_and_external_truth",
        "external_reference_surface",
        "external_reference",
        "external_verification",
    }:
        item["requiredSurfaceClass"] = "source_catalog_surface"
    source_law["externalReferenceDemotedToOptional"] = bool(external_refs or "external_reference_surface" in (item.get("requiredSurfaces") if isinstance(item.get("requiredSurfaces"), list) else []))
    source_law["externalReferenceDemotionReason"] = (
        "Local project/controller truth is fully supported by source_catalog facts; public web receipts remain optional unless a claim row cites them."
    )
    item["sourceClaimLaw"] = source_law


def backfill_source_catalog_claim_support(item: dict[str, Any]) -> None:
    if not coerce_text(item.get("candidateVisibleAnswer")):
        return
    refs = local_source_catalog_refs(item)
    if not refs:
        return
    existing_claims = item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else []
    if existing_claims:
        for claim in existing_claims:
            if not isinstance(claim, dict):
                continue
            if claim.get("supportingFactIds") or bool(claim.get("allowedIfUnsupported")):
                continue
            claim["supportingFactIds"] = refs[:6]
            claim["status"] = coerce_text(claim.get("status")) or "supported"
        return
    item["answerClaimLedger"] = [
        {
            "claimId": "claim_source_catalog_local_project_truth",
            "claimType": "local_project_controller_truth",
            "claimText": "The visible answer is grounded in opened local source-catalog project roadmap/controller truth.",
            "requiresSourceRole": "controller_local_project_truth",
            "supportingFactIds": refs[:6],
            "allowedIfUnsupported": False,
            "inventoryFieldRef": "sourceCatalogSurface.facts",
            "status": "supported",
        }
    ]


def normalize_unresolved_required_evidence(values: Any) -> list[str]:
    out: list[str] = []
    for item in values if isinstance(values, list) else []:
        if isinstance(item, dict):
            text = " / ".join(
                part
                for part in [
                    coerce_text(item.get("requestId") or item.get("request_id")),
                    coerce_text(item.get("missingProof") or item.get("need")),
                    coerce_text(item.get("whyRequired") or item.get("reason")),
                ]
                if part
            )
        else:
            text = coerce_text(item)
        if text and text not in out:
            out.append(normalize_model_context_text(text, source_ref="unresolvedRequiredEvidence"))
    return out


def source_record(base_deck: dict[str, Any], source_name: str) -> dict[str, Any]:
    catalog = base_deck.get("sourceCatalog") if isinstance(base_deck.get("sourceCatalog"), dict) else {}
    sources = catalog.get("sources") if isinstance(catalog.get("sources"), dict) else {}
    aliases = {
        "identity_state": "organism_identity_state",
        "doctrine_ledger": "doctrine_registry",
        "operator_sovereign_memory_write_state": "operator_memory_write_state",
        "promoted_memory_facts": "promoted_fact_state",
        "active_self_workspace": "active_self_workspace",
        "canonical_self_inventory": "canonical_self_inventory",
    }
    key = aliases.get(source_name, source_name)
    item = sources.get(key) if isinstance(sources.get(key), dict) else {}
    return dict(item) if item else {}


def load_source_json(base_deck: dict[str, Any], source_name: str) -> dict[str, Any]:
    record = source_record(base_deck, source_name)
    path_text = coerce_text(record.get("path"))
    if not path_text:
        return {}
    return read_json(Path(path_text), {})


def normalize_evidence_plan(value: Any) -> dict[str, Any]:
    item = value if isinstance(value, dict) else {}
    if isinstance(item.get("evidencePlan"), dict):
        item = item.get("evidencePlan")
    if not isinstance(item, dict) or not item:
        return {}
    requests: list[dict[str, Any]] = []
    for raw in item.get("evidenceRequests") if isinstance(item.get("evidenceRequests"), list) else []:
        if not isinstance(raw, dict):
            continue
        requests.append(
            {
                "requestId": coerce_text(raw.get("requestId")) or f"req_{uuid.uuid4().hex[:8]}",
                "intent": coerce_text(raw.get("intent")),
                "whyNeeded": coerce_text(raw.get("whyNeeded")),
                "query": coerce_text(raw.get("query")),
                "semanticQuery": coerce_text(raw.get("semanticQuery")),
                "allowedSources": [normalize_source_name(item) for item in raw.get("allowedSources", []) if normalize_source_name(item)],
                "requiredSourceRoles": [coerce_text(item) for item in raw.get("requiredSourceRoles", []) if coerce_text(item)],
                "excludedSourceRoles": [coerce_text(item) for item in raw.get("excludedSourceRoles", []) if coerce_text(item)],
                "requiredForCommit": bool(raw.get("requiredForCommit")),
                "optionalForVisibleAnswer": bool(raw.get("optionalForVisibleAnswer")),
                "maxResults": max(1, min(50, coerce_int(raw.get("maxResults"), 12))),
                "offsetKind": coerce_text(raw.get("offsetKind") or raw.get("targetOffsetKind") or raw.get("anchorKind")),
                "targetOffset": max(0, min(100000, coerce_int(raw.get("targetOffset") if "targetOffset" in raw else raw.get("offsetValue"), 0))),
                "targetSpeaker": coerce_text(raw.get("targetSpeaker") or raw.get("speaker")),
            }
        )
    consult_decision = item.get("consultDecision") if isinstance(item.get("consultDecision"), dict) else {}
    raw_surface_request = item.get("surfaceOpenRequest") if isinstance(item.get("surfaceOpenRequest"), dict) else {}
    surface_request_explicit = isinstance(item.get("surfaceOpenRequest"), dict)
    surface_ids = [
        me_anna_surface_opening.normalize_surface_id(raw)
        for raw in (raw_surface_request.get("surfaceIds") if isinstance(raw_surface_request.get("surfaceIds"), list) else [])
        if me_anna_surface_opening.normalize_surface_id(raw)
    ]
    turn_orientation_frame = (
        me_anna_turn_orientation.normalize_turn_orientation_frame(item.get("turnOrientationFrame"))
        if isinstance(item.get("turnOrientationFrame"), dict)
        else {}
    )
    if isinstance(turn_orientation_frame.get("interpretationFrameSet"), dict):
        normalized_frame_set = me_anna_interpretation_frames.normalize_interpretation_frame_set(
            turn_orientation_frame.get("interpretationFrameSet"),
            turn_id=coerce_text(turn_orientation_frame.get("turnId")),
        )
        if normalized_frame_set:
            turn_orientation_frame["interpretationFrameSet"] = normalized_frame_set
    return {
        "semanticOwner": coerce_text(item.get("semanticOwner")) or "main_ctl",
        "initialUnderstanding": item.get("initialUnderstanding") if isinstance(item.get("initialUnderstanding"), dict) else {
            "primaryQuestion": "",
            "secondaryQuestionParts": [],
            "likelyFamilies": [],
            "uncertainty": 1.0,
        },
        "evidenceRequests": requests,
        "visibleAnswerScopeHint": coerce_text(item.get("visibleAnswerScopeHint")),
        "turnOrientationFrame": turn_orientation_frame,
        "surfaceOpenRequest": {
            "semanticOwner": "main_ctl",
            "surfaceIds": list(dict.fromkeys(surface_ids)),
            "reason": coerce_text(raw_surface_request.get("reason")) or coerce_text(item.get("visibleAnswerScopeHint")),
        },
        "surfaceOpenRequestExplicit": surface_request_explicit,
        "backvoiceMayBeUseful": bool(item.get("backvoiceMayBeUseful")),
        "backvoiceReasonIfUseful": coerce_text(item.get("backvoiceReasonIfUseful")),
        "consultDecision": {
            "consultDecision": coerce_text(consult_decision.get("consultDecision")) or ("backvoice" if bool(item.get("backvoiceMayBeUseful")) else "none"),
            "consultMode": coerce_text(consult_decision.get("consultMode")) or "none",
            "consultReason": coerce_text(consult_decision.get("consultReason")) or coerce_text(item.get("backvoiceReasonIfUseful")),
            "consultQuestion": coerce_text(consult_decision.get("consultQuestion")) or coerce_text(((item.get("initialUnderstanding") or {}) if isinstance(item.get("initialUnderstanding"), dict) else {}).get("primaryQuestion")),
            "maxConsults": max(0, min(3, coerce_int(consult_decision.get("maxConsults"), 1 if bool(item.get("backvoiceMayBeUseful")) else 0))),
            "timeoutSeconds": max(0, min(300, coerce_int(consult_decision.get("timeoutSeconds"), 90 if bool(item.get("backvoiceMayBeUseful")) else 0))),
        },
    }


SOCIAL_CHECKIN_ORIENTATION_CLASSES = {
    "social_checkin",
    "ordinary_social_checkin",
    "ordinary_social_self_checkin",
    "ordinary_social_self_state_checkin",
}

BODY_RUNTIME_ORIENTATION_CLASSES = {
    "current_self_runtime_checkin",
    "current_body_runtime_self_report",
    "body_runtime_state",
}

SENSORIUM_ORIENTATION_CLASSES = {
    "current_runtime_self_state_checkin",
    "sensorium_state_checkin",
}

SUBJECTIVE_STATE_ORIENTATION_CLASSES = {
    "current_self_state_evidence",
    "subjective_state_evidence",
    "bounded_subjective_state_report",
}

CONTINUITY_ORIENTATION_CLASSES = {
    "current_self_continuity_evidence",
    "current_self_continuity_evidence_turn",
    "current_self_state_continuity",
    "self_continuity_present_state",
    "continuity_state_report",
}

CONTINUITY_LIKELY_FAMILIES = {
    "self_continuity_state",
    "self_state_continuity",
    "current_self_state_continuity",
    "self_continuity_present_state",
    "continuity_state_report",
}

SENSORIUM_ORGAN_IDS = {
    "sensor_mesh",
    "blink",
    "wake",
    "metabolism",
    "posture",
    "pressure",
}

MISSION_ARBITRATION_ORIENTATION_CLASSES = {
    "current_mission_priority",
    "current_mission_priority_query",
    "mission_priority",
    "mission_arbitration_priority",
}

FULL_CURRENT_CONDITION_ORIENTATION_CLASSES = {
    "bounded_cross_surface_self_state_report",
    "cross_surface_current_condition_report",
    "full_current_condition_report",
}

RUNTIME_BODY_LIKELY_FAMILIES = {
    "body_runtime_status",
    "sensor_signal_status",
    "runtime_body_status",
    "runtime_body_signal_status",
}

FIRST_BATCH_SURFACE_BOUNDARY: dict[str, set[str]] = {
    "subjective_state_surface": {"subjective_state"},
    "awareness_router_surface": {"awareness_router"},
    "architect_mind_surface": {"architect_mind"},
    "mission_arbitration_surface": {"mission_arbitration"},
    "continuity_spine_surface": {"continuity_spine", "decision_continuity", "decision_sameness"},
}


def social_checkin_orientation_class(value: Any) -> bool:
    return coerce_text(value) in SOCIAL_CHECKIN_ORIENTATION_CLASSES


def body_runtime_orientation_class(value: Any) -> bool:
    return coerce_text(value) in BODY_RUNTIME_ORIENTATION_CLASSES


def sensorium_orientation_class(value: Any) -> bool:
    return coerce_text(value) in SENSORIUM_ORIENTATION_CLASSES


def subjective_state_orientation_class(value: Any) -> bool:
    return coerce_text(value) in SUBJECTIVE_STATE_ORIENTATION_CLASSES


def continuity_orientation_class(value: Any) -> bool:
    return coerce_text(value) in CONTINUITY_ORIENTATION_CLASSES


def mission_arbitration_orientation_class(value: Any) -> bool:
    return coerce_text(value) in MISSION_ARBITRATION_ORIENTATION_CLASSES


def full_current_condition_orientation_class(value: Any) -> bool:
    return coerce_text(value) in FULL_CURRENT_CONDITION_ORIENTATION_CLASSES


def runtime_body_bundle_plan(plan: dict[str, Any], orientation: dict[str, Any]) -> bool:
    item = plan if isinstance(plan, dict) else {}
    initial = item.get("initialUnderstanding") if isinstance(item.get("initialUnderstanding"), dict) else {}
    likely = {
        coerce_text(value)
        for value in (initial.get("likelyFamilies") if isinstance(initial.get("likelyFamilies"), list) else [])
        if coerce_text(value)
    }
    selected_organs = {
        coerce_text(value)
        for value in (orientation.get("selectedOrgans") if isinstance(orientation.get("selectedOrgans"), list) else [])
        if coerce_text(value)
    }
    has_body = "body_runtime_status" in likely or "runtime_body_status" in likely or "body_loop" in selected_organs
    has_sensor = "sensor_signal_status" in likely or "runtime_body_signal_status" in likely or bool(selected_organs & SENSORIUM_ORGAN_IDS)
    return bool(has_body and has_sensor and not full_current_condition_orientation_class(orientation.get("orientationClass")))


def continuity_surface_plan(plan: dict[str, Any], orientation: dict[str, Any]) -> bool:
    item = plan if isinstance(plan, dict) else {}
    initial = item.get("initialUnderstanding") if isinstance(item.get("initialUnderstanding"), dict) else {}
    likely = {
        coerce_text(value)
        for value in (initial.get("likelyFamilies") if isinstance(initial.get("likelyFamilies"), list) else [])
        if coerce_text(value)
    }
    selected_organs = {
        coerce_text(value)
        for value in (orientation.get("selectedOrgans") if isinstance(orientation.get("selectedOrgans"), list) else [])
        if coerce_text(value)
    }
    return bool(
        continuity_orientation_class(orientation.get("orientationClass"))
        or ("continuity_spine" in selected_organs and bool(likely & CONTINUITY_LIKELY_FAMILIES))
    )


def sanitize_first_batch_surface_plan(evidence_plan: dict[str, Any]) -> dict[str, Any]:
    plan = dict(evidence_plan) if isinstance(evidence_plan, dict) else {}
    if not plan:
        return plan
    orientation = plan.get("turnOrientationFrame") if isinstance(plan.get("turnOrientationFrame"), dict) else {}
    requests = plan.get("evidenceRequests") if isinstance(plan.get("evidenceRequests"), list) else []
    if requests:
        return plan
    request = dict(plan.get("surfaceOpenRequest") if isinstance(plan.get("surfaceOpenRequest"), dict) else {})
    surface_ids = me_anna_surface_opening.expand_surface_ids(
        request.get("surfaceIds") if isinstance(request.get("surfaceIds"), list) else []
    )
    orientation_class = coerce_text(orientation.get("orientationClass"))
    if full_current_condition_orientation_class(orientation_class):
        full_condition_surfaces = me_anna_surface_opening.expand_surface_ids(["full_current_condition_bundle"])
        request["surfaceIds"] = full_condition_surfaces
        request["reason"] = "Full current-condition surface boundary: bounded full-condition reports open the full current-condition bundle, not a subjective-only subset."
        plan["surfaceOpenRequest"] = request
        plan["surfaceOpenRequestExplicit"] = True
        if orientation:
            next_orientation = dict(orientation)
            next_orientation["selectedTruthSurfaces"] = full_condition_surfaces
            plan["turnOrientationFrame"] = next_orientation
        return plan
    selected_organs = {
        coerce_text(item)
        for item in (orientation.get("selectedOrgans") if isinstance(orientation.get("selectedOrgans"), list) else [])
        if coerce_text(item)
    }
    if continuity_surface_plan(plan, orientation):
        request["surfaceIds"] = ["continuity_spine_surface"]
        request["reason"] = "Continuity surface boundary: structured continuity reports open continuity_spine_surface first; subjective, awareness, mission, body, or sensor claims require bounded cross-surface escalation or a broader bundle."
        plan["surfaceOpenRequest"] = request
        plan["surfaceOpenRequestExplicit"] = True
        if orientation:
            next_orientation = dict(orientation)
            next_orientation["selectedTruthSurfaces"] = ["continuity_spine_surface"]
            plan["turnOrientationFrame"] = next_orientation
        return plan
    if (
        "subjective_state_surface" in surface_ids
        and (
            subjective_state_orientation_class(orientation_class)
            or "subjective_state" in selected_organs
        )
        and not full_current_condition_orientation_class(orientation_class)
    ):
        request["surfaceIds"] = ["subjective_state_surface"]
        request["reason"] = "Subjective-state surface boundary: bounded subjective-state reports open subjective_state_surface only; body, sensorium, awareness, mission, and continuity claims require explicit cross-surface need escalation or a broader bundle."
        plan["surfaceOpenRequest"] = request
        plan["surfaceOpenRequestExplicit"] = True
        if orientation:
            next_orientation = dict(orientation)
            next_orientation["selectedTruthSurfaces"] = ["subjective_state_surface"]
            plan["turnOrientationFrame"] = next_orientation
        return plan
    if runtime_body_bundle_plan(plan, orientation):
        runtime_body_surfaces = me_anna_surface_opening.expand_surface_ids(["runtime_body_bundle"])
        request["surfaceIds"] = runtime_body_surfaces
        request["reason"] = "Runtime/body surface boundary: structured runtime/body signal reports open the runtime_body_bundle only; mission, continuity, awareness, and subjective claims require a broader current-condition bundle."
        plan["surfaceOpenRequest"] = request
        plan["surfaceOpenRequestExplicit"] = True
        if orientation:
            next_orientation = dict(orientation)
            next_orientation["selectedTruthSurfaces"] = runtime_body_surfaces
            plan["turnOrientationFrame"] = next_orientation
        return plan
    disallowed_surfaces: set[str] = set()
    replacement_reason = ""
    if social_checkin_orientation_class(orientation_class):
        disallowed_surfaces.update(
            {
                "body_runtime_surface",
                "sensorium_surface",
                "subjective_state_surface",
                "awareness_router_surface",
                "architect_mind_surface",
                "mission_arbitration_surface",
                "continuity_spine_surface",
                "current_operator_context_inventory",
                "canonical_self_inventory",
            }
        )
        replacement_reason = (
            "Social check-in surface boundary: ordinary greetings answer from bounded current presence/availability; self-awareness, relationship, canonical, and runtime surfaces are opened only when the turn asks for evidence/detail."
        )
    if body_runtime_orientation_class(orientation_class) and "body_runtime_surface" in surface_ids:
        disallowed_surfaces.update(
            {
                "subjective_state_surface",
                "sensorium_surface",
                "awareness_router_surface",
                "architect_mind_surface",
                "mission_arbitration_surface",
                "continuity_spine_surface",
                "canonical_self_inventory",
                "current_operator_context_inventory",
            }
        )
        replacement_reason = (
            "Body/runtime surface boundary: current_self_runtime_checkin opens body_runtime_surface only unless separate evidence requests require subjective, sensorium, awareness, mission, continuity, or operator-context evidence."
        )
    if (
        not disallowed_surfaces
        and "sensorium_surface" in surface_ids
        and (
            sensorium_orientation_class(orientation_class)
            or bool(selected_organs & SENSORIUM_ORGAN_IDS)
        )
        and "mission_arbitration" not in selected_organs
        and "subjective_state" not in selected_organs
    ):
        disallowed_surfaces.update(
            {
                "body_runtime_surface",
                "subjective_state_surface",
                "awareness_router_surface",
                "architect_mind_surface",
                "mission_arbitration_surface",
                "continuity_spine_surface",
                "canonical_self_inventory",
                "current_operator_context_inventory",
            }
        )
        replacement_reason = (
            "Sensorium surface boundary: sensor/body signal turns open sensorium_surface only unless separate evidence requests require body runtime, subjective, awareness, mission, continuity, or operator-context evidence."
        )
    if (
        not disallowed_surfaces
        and "mission_arbitration_surface" in surface_ids
        and mission_arbitration_orientation_class(orientation_class)
    ):
        disallowed_surfaces.update(
            {
                "body_runtime_surface",
                "sensorium_surface",
                "subjective_state_surface",
                "awareness_router_surface",
                "architect_mind_surface",
                "continuity_spine_surface",
                "canonical_self_inventory",
                "current_operator_context_inventory",
            }
        )
        replacement_reason = (
            "Mission arbitration surface boundary: current mission-priority turns open mission_arbitration_surface only; enduring mission doctrine must come from the compact mission_arbitration:mission_doctrine fact, not full canonical inventory."
        )
    if not disallowed_surfaces:
        for primary_surface in surface_ids:
            organ_ids = FIRST_BATCH_SURFACE_BOUNDARY.get(primary_surface)
            if not organ_ids or not (selected_organs & organ_ids):
                continue
            disallowed_surfaces.update(
                {
                    "body_runtime_surface",
                    "sensorium_surface",
                    "subjective_state_surface",
                    "awareness_router_surface",
                    "architect_mind_surface",
                    "mission_arbitration_surface",
                    "continuity_spine_surface",
                    "canonical_self_inventory",
                    "current_operator_context_inventory",
                }
            )
            disallowed_surfaces.discard(primary_surface)
            replacement_reason = (
                f"{primary_surface} boundary: this structured first-batch turn opens {primary_surface} only unless separate evidence requests require other runtime/self-awareness surfaces."
            )
            break
    if not disallowed_surfaces:
        return plan
    filtered_surface_ids = [
        item
        for item in surface_ids
        if item not in disallowed_surfaces
    ]
    if len(filtered_surface_ids) != len(surface_ids):
        request["surfaceIds"] = list(dict.fromkeys(filtered_surface_ids))
        request["reason"] = replacement_reason
        plan["surfaceOpenRequest"] = request
        plan["surfaceOpenRequestExplicit"] = True
    filtered_orientation_surfaces = [
        surface_id
        for surface_id in me_anna_surface_opening.expand_surface_ids(
            orientation.get("selectedTruthSurfaces") if isinstance(orientation.get("selectedTruthSurfaces"), list) else []
        )
        if surface_id not in disallowed_surfaces
    ]
    if orientation:
        next_orientation = dict(orientation)
        next_orientation["selectedTruthSurfaces"] = list(dict.fromkeys(filtered_orientation_surfaces))
        plan["turnOrientationFrame"] = next_orientation
    return plan


def sanitize_social_checkin_surface_plan(evidence_plan: dict[str, Any]) -> dict[str, Any]:
    return sanitize_first_batch_surface_plan(evidence_plan)


def evidence_request_requires_memory_evidence(raw: dict[str, Any]) -> bool:
    req = raw if isinstance(raw, dict) else {}
    allowed = req.get("allowedSources") if isinstance(req.get("allowedSources"), list) else []
    for source in allowed:
        if me_anna_surface_opening.normalize_surface_id(normalize_source_name(source)) == "memory_evidence":
            return True
    if coerce_text(req.get("offsetKind")) or coerce_int(req.get("targetOffset"), 0) > 0:
        return True
    return False


def failed_planner_surface_open_request() -> dict[str, Any]:
    return {
        "kind": "surface_open_request_v1",
        "semanticOwner": "main_ctl",
        "requestId": "surface-open-main-ctl",
        "surfaceIds": [],
        "invalidSurfaceIds": [],
        "reason": "planner_failed_no_surface_open",
        "openedBy": "controller_after_main_ctl_planner",
    }


def orientation_memory_queries_allowed(evidence_plan: dict[str, Any], turn_orientation_frame: dict[str, Any]) -> bool:
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    orientation = turn_orientation_frame if isinstance(turn_orientation_frame, dict) else {}
    requests = [item for item in (plan.get("evidenceRequests") if isinstance(plan.get("evidenceRequests"), list) else []) if isinstance(item, dict)]
    if requests:
        return True
    orientation_class = coerce_text(orientation.get("orientationClass"))
    frame_set = orientation.get("interpretationFrameSet") if isinstance(orientation.get("interpretationFrameSet"), dict) else {}
    frame_mode = coerce_text(frame_set.get("frameMode"))
    if orientation_class == "interpretive_completion" and frame_mode in {"", "fresh_current_interpretation"}:
        return False
    return True


def call_main_ctl_evidence_planner(workspace: Path, base_deck: dict[str, Any]) -> dict[str, Any]:
    schema = load_schema(EVIDENCE_PLAN_SCHEMA_PATH)
    result = call_main_structured_json(
        workspace,
        instructions=evidence_plan_instructions(),
        context_pack={"alwaysCoreDeck": base_deck},
        schema=schema,
        request_kind="main_ctl_evidence_planner",
    )
    payload = result.get("contractPayload") if isinstance(result.get("contractPayload"), dict) else {}
    evidence_plan = sanitize_social_checkin_surface_plan(normalize_evidence_plan(payload))
    if evidence_plan:
        selection = base_deck.get("selfIntrospectionSelection") if isinstance(base_deck.get("selfIntrospectionSelection"), dict) else {}
        consult_decision = evidence_plan.get("consultDecision") if isinstance(evidence_plan.get("consultDecision"), dict) else {}
        if coerce_text(consult_decision.get("consultMode")) in {"", "none"}:
            consult_decision["consultMode"] = coerce_text(selection.get("recommendedBackvoiceMode")) or "none"
        if not coerce_text(consult_decision.get("consultReason")):
            consult_decision["consultReason"] = coerce_text(selection.get("backvoiceMayBeUsefulReason")) or coerce_text(evidence_plan.get("backvoiceReasonIfUseful"))
        evidence_plan["consultDecision"] = consult_decision
    validation_plan = dict(evidence_plan) if evidence_plan else {}
    validation_plan.pop("surfaceOpenRequestExplicit", None)
    schema_ok, schema_error = transport.validate_contract_payload(validation_plan, schema) if validation_plan else (False, "evidence plan missing")
    transport_failure_class = coerce_text(result.get("failureClass"))
    route_ok = transport_failure_class not in {"main_hidden_structured_route_unavailable", "main_hidden_structured_timeout", "main_hidden_structured_json_not_found"} or bool(evidence_plan and schema_ok)
    passed = bool(route_ok and schema_ok)
    return {
        "status": "PASS" if passed else "FAIL",
        "reason": "main_ctl_evidence_planner" if passed else (coerce_text(result.get("reason")) or schema_error or "main_ctl_evidence_planner"),
        "failureClass": "" if passed else coerce_text(result.get("failureClass")),
        "latencyMs": max(0, coerce_int(result.get("latencyMs"), 0)),
        "pathUsed": coerce_text(result.get("pathUsed")),
        "transport": result.get("transport") if isinstance(result.get("transport"), dict) else {},
        "evidencePlan": evidence_plan,
        "schemaValidated": bool(schema_ok),
        "raw": payload,
    }


def external_reference_refinement_instructions() -> str:
    return "\n".join(
        [
            "You are ME-ANNA Main/CTL external-reference refinement.",
            "You receive the operator prompt, the current evidence plan, opened compact evidence surfaces, and any already opened external receipts.",
            "Do not answer the user. Decide whether another read-only external search/fetch is needed.",
            "If refinement is needed, return concise source-search queries and/or direct source URLs only.",
            "Build queries from the actual opened answer-bearing facts and the operator's current question, not from planning prose, receipt bookkeeping, or generic modern-name drift.",
            "Use exact source terms that matter to the claim when present in opened evidence, including distinct forms, transliterations, and quoted/cuneiform forms.",
            "Do not decide truth, do not write memory, do not speak, and do not widen authority. This is only a tool-use plan.",
        ]
    )


def call_main_ctl_external_reference_refinement(
    workspace: Path,
    *,
    base_deck: dict[str, Any],
    evidence_plan: dict[str, Any],
    selected_evidence_deck: dict[str, Any],
) -> dict[str, Any]:
    compact_base = {
        "turnId": coerce_text(base_deck.get("turnId")),
        "threadId": coerce_text(base_deck.get("threadId") or base_deck.get("sessionKey")),
        "sourceChannel": coerce_text(base_deck.get("sourceChannel")),
        "prompt": coerce_text(base_deck.get("prompt")),
        "currentTurn": base_deck.get("currentTurn") if isinstance(base_deck.get("currentTurn"), dict) else {},
    }
    result = call_main_structured_json(
        workspace,
        instructions=external_reference_refinement_instructions(),
        context_pack={
            "baseDeck": compact_base,
            "evidencePlan": compact_external_reference_evidence_plan(evidence_plan),
            "selectedEvidenceDeck": compact_external_reference_refinement_context(selected_evidence_deck),
        },
        schema=EXTERNAL_REFERENCE_REFINEMENT_SCHEMA,
        request_kind="main_ctl_external_reference_refinement",
    )
    payload = result.get("contractPayload") if isinstance(result.get("contractPayload"), dict) else {}
    if isinstance(payload, dict) and any(key in payload for key in ("$schema", "properties", "required", "title", "type")):
        # Main sometimes returns the JSON schema plus the actual fields. Strip
        # schema scaffolding; keep only the refinement contract fields.
        payload = {
            "semanticOwner": payload.get("semanticOwner"),
            "needsRefinement": payload.get("needsRefinement"),
            "queries": payload.get("queries") if isinstance(payload.get("queries"), list) else [],
            "urls": payload.get("urls") if isinstance(payload.get("urls"), list) else [],
            "reason": payload.get("reason"),
        }
    schema_ok, schema_error = (
        transport.validate_contract_payload(payload, EXTERNAL_REFERENCE_REFINEMENT_SCHEMA)
        if payload
        else (False, "external reference refinement plan missing")
    )
    passed = bool(schema_ok and coerce_text(payload.get("semanticOwner")) == "main_ctl")
    return {
        "status": "PASS" if passed else "FAIL",
        "reason": "main_ctl_external_reference_refinement" if passed else (coerce_text(result.get("reason")) or schema_error),
        "failureClass": "" if passed else coerce_text(result.get("failureClass")),
        "latencyMs": max(0, coerce_int(result.get("latencyMs"), 0)),
        "pathUsed": coerce_text(result.get("pathUsed")),
        "transport": result.get("transport") if isinstance(result.get("transport"), dict) else {},
        "refinementPlan": payload if isinstance(payload, dict) else {},
        "schemaValidated": bool(schema_ok),
        "raw": payload,
    }


def compact_external_reference_evidence_plan(evidence_plan: dict[str, Any]) -> dict[str, Any]:
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    return {
        "semanticOwner": coerce_text(plan.get("semanticOwner")),
        "initialUnderstanding": plan.get("initialUnderstanding") if isinstance(plan.get("initialUnderstanding"), dict) else {},
        "evidenceRequests": [
            {
                "requestId": coerce_text(req.get("requestId")),
                "intent": normalize_preview(req.get("intent"), 260),
                "query": normalize_preview(req.get("query"), 220),
                "semanticQuery": normalize_preview(req.get("semanticQuery"), 220),
                "allowedSources": req.get("allowedSources") if isinstance(req.get("allowedSources"), list) else [],
            }
            for req in (plan.get("evidenceRequests") if isinstance(plan.get("evidenceRequests"), list) else [])
            if isinstance(req, dict)
        ][:6],
        "visibleAnswerScopeHint": normalize_preview(plan.get("visibleAnswerScopeHint"), 320),
        "surfaceOpenRequest": plan.get("surfaceOpenRequest") if isinstance(plan.get("surfaceOpenRequest"), dict) else {},
    }


def compact_external_reference_refinement_context(selected_evidence_deck: dict[str, Any]) -> dict[str, Any]:
    deck = selected_evidence_deck if isinstance(selected_evidence_deck, dict) else {}
    opened = deck.get("openedSurfaces") if isinstance(deck.get("openedSurfaces"), dict) else {}
    facts: list[dict[str, Any]] = []
    receipts: list[dict[str, Any]] = []
    for surface_id, wrapper in opened.items():
        payload = wrapper if isinstance(wrapper, dict) else {}
        if len(payload) == 1:
            only_value = next(iter(payload.values()))
            if isinstance(only_value, dict):
                payload = only_value
        for fact in payload.get("facts") if isinstance(payload.get("facts"), list) else []:
            if not isinstance(fact, dict):
                continue
            facts.append(
                {
                    "factId": coerce_text(fact.get("factId")),
                    "factKind": coerce_text(fact.get("factKind")),
                    "sourceSurface": coerce_text(fact.get("sourceSurface") or surface_id),
                    "sourceRef": normalize_preview(fact.get("sourceRef"), 220),
                    "text": normalize_preview(fact.get("text"), 900),
                }
            )
        for receipt in payload.get("receipts") if isinstance(payload.get("receipts"), list) else []:
            if not isinstance(receipt, dict):
                continue
            receipts.append(
                {
                    "receiptId": coerce_text(receipt.get("receiptId")),
                    "tool": coerce_text(receipt.get("tool")),
                    "query": normalize_preview(receipt.get("query"), 260),
                    "url": normalize_preview(receipt.get("url"), 260),
                    "title": normalize_preview(receipt.get("title"), 220),
                    "snippet": normalize_preview(receipt.get("snippet") or receipt.get("fetchedContentPreview"), 900),
                    "extractedClaimCount": len(receipt.get("extractedClaims") if isinstance(receipt.get("extractedClaims"), list) else []),
                }
            )
    return {
        "kind": "selected_evidence_deck_compact_for_external_reference_refinement",
        "openedSurfaceIds": [
            coerce_text(item)
            for item in (deck.get("openedSurfaceIds") if isinstance(deck.get("openedSurfaceIds"), list) else [])
            if coerce_text(item)
        ],
        "facts": facts[:18],
        "receipts": receipts[:8],
        "omitted": {
            "factCountTotal": len(facts),
            "receiptCountTotal": len(receipts),
            "rawPayloadOmitted": True,
        },
    }


def execute_external_reference_refinement(
    workspace: Path,
    surface_open_request: dict[str, Any],
    refinement_plan: dict[str, Any],
) -> dict[str, Any]:
    request = surface_open_request if isinstance(surface_open_request, dict) else {}
    external_request = request.get("externalReferenceOpenRequest") if isinstance(request.get("externalReferenceOpenRequest"), dict) else {}
    plan = refinement_plan if isinstance(refinement_plan, dict) else {}
    if not bool(plan.get("needsRefinement")):
        return {"status": "SKIP", "reason": "refinement_not_needed", "events": []}
    turn_id = coerce_text(external_request.get("turnId"))
    session_key = coerce_text(external_request.get("sessionKey"))
    base_call_id = coerce_text(external_request.get("toolCallId")) or f"external-reference:{turn_id or 'turn'}"
    queries = [coerce_text(item) for item in (plan.get("queries") if isinstance(plan.get("queries"), list) else []) if coerce_text(item)]
    urls = [coerce_text(item) for item in (plan.get("urls") if isinstance(plan.get("urls"), list) else []) if coerce_text(item)]
    events: list[dict[str, Any]] = []
    for idx, query in enumerate(queries[:2], 1):
        events.append(
            me_anna_external_reference.build_external_reference_receipts_for_turn(
                workspace,
                {
                    "requireCurrentTurn": True,
                    "turnId": turn_id,
                    "sessionKey": session_key,
                    "query": query,
                    "url": "",
                    "toolCallId": f"{base_call_id}:main-refine-query-{idx}",
                    "backend": coerce_text(external_request.get("backend")),
                    "openclawProfile": coerce_text(external_request.get("openclawProfile")),
                    "allowControllerBasicFallback": bool(external_request.get("allowControllerBasicFallback")),
                },
            )
        )
    for idx, url in enumerate(urls[:2], 1):
        events.append(
            me_anna_external_reference.build_external_reference_receipts_for_turn(
                workspace,
                {
                    "requireCurrentTurn": True,
                    "turnId": turn_id,
                    "sessionKey": session_key,
                    "query": "",
                    "url": url,
                    "toolCallId": f"{base_call_id}:main-refine-url-{idx}",
                    "backend": coerce_text(external_request.get("backend")),
                    "openclawProfile": coerce_text(external_request.get("openclawProfile")),
                    "allowControllerBasicFallback": bool(external_request.get("allowControllerBasicFallback")),
                },
            )
        )
    return {
        "status": "PASS" if any(coerce_text(event.get("status")) == "PASS" for event in events) else "FAIL",
        "reason": coerce_text(plan.get("reason")) or "main_ctl_external_reference_refinement_executed",
        "events": events,
        "queries": queries[:2],
        "urls": urls[:2],
    }


def call_main_ctl_semantic_synthesizer(
    workspace: Path,
    base_deck: dict[str, Any],
    evidence_deck: EvidenceDeck,
) -> dict[str, Any]:
    schema = load_schema(MAIN_CTL_DECISION_SCHEMA_PATH)
    result = call_main_structured_json(
        workspace,
        instructions=semantic_synth_instructions(),
        context_pack={
            "baseDeck": base_deck,
            "evidenceDeck": {
                "turnId": evidence_deck.turn_id,
                "baseDeckRef": evidence_deck.base_deck_ref,
                "evidenceRequests": [asdict(item) for item in evidence_deck.evidence_requests],
                "facts": [asdict(item) for item in evidence_deck.facts],
                "excludedFacts": [asdict(item) for item in evidence_deck.excluded_facts],
                "unresolvedRequests": [asdict(item) for item in evidence_deck.unresolved_requests],
            },
        },
        schema=schema,
        request_kind="main_ctl_semantic_synthesizer",
    )
    payload = result.get("contractPayload") if isinstance(result.get("contractPayload"), dict) else {}
    semantic_draft = payload.get("semanticDraft") if isinstance(payload.get("semanticDraft"), dict) else {}
    decision = payload.get("mainCtlDecision") if isinstance(payload.get("mainCtlDecision"), dict) else {}
    if semantic_draft and not decision:
        decision = semantic_draft
    if not decision and payload:
        decision = payload
    if isinstance(decision, dict):
        decision = normalize_main_ctl_decision(decision, base_deck=base_deck, evidence_deck=evidence_deck)
    schema_ok, schema_error = transport.validate_contract_payload(decision, schema) if isinstance(decision, dict) and decision else (False, "main ctl decision missing")
    transport_failure_class = coerce_text(result.get("failureClass"))
    route_ok = transport_failure_class not in {"main_hidden_structured_route_unavailable", "main_hidden_structured_timeout", "main_hidden_structured_json_not_found"} or bool(decision and schema_ok)
    passed = bool(route_ok and isinstance(decision, dict) and bool(decision) and schema_ok)
    return {
        "status": "PASS" if passed else "FAIL",
        "reason": "main_ctl_semantic_synthesizer" if passed else (coerce_text(result.get("reason")) or schema_error or "main_ctl_semantic_synthesizer"),
        "failureClass": "" if passed else coerce_text(result.get("failureClass")),
        "latencyMs": max(0, coerce_int(result.get("latencyMs"), 0)),
        "pathUsed": coerce_text(result.get("pathUsed")),
        "transport": result.get("transport") if isinstance(result.get("transport"), dict) else {},
        "semanticDraft": decision if isinstance(decision, dict) else semantic_draft if semantic_draft else {},
        "mainCtlDecision": decision if isinstance(decision, dict) else {},
        "schemaValidated": bool(schema_ok),
        "raw": payload,
    }


def normalize_fact(raw: dict[str, Any]) -> EvidenceFact:
    return EvidenceFact(
        fact_id=coerce_text(raw.get("factId")) or coerce_text(raw.get("id")) or f"fact_{uuid.uuid4().hex[:12]}",
        fact_kind=coerce_text(raw.get("factKind")) or "memory_fact",
        source_role=canonical_fact_source_role(raw.get("sourceRole"), raw.get("sourceSurface")),
        source_surface=normalize_source_name(raw.get("sourceSurface")) or coerce_text(raw.get("sourceSurface")) or "unknown",
        source_turn_id=coerce_text(raw.get("sourceTurnId")) or None,
        source_timestamp=coerce_text(raw.get("sourceTimestamp")) or None,
        text=coerce_text(raw.get("text") or raw.get("summary")),
        confidence=float(raw.get("confidence") or 0.5),
        durability_rank=max(0, coerce_int(raw.get("durabilityRank"), 50)),
        recency_rank=max(0, coerce_int(raw.get("recencyRank"), 50)),
        answer_allowed=bool(raw.get("answerAllowed", True)),
        can_support_operator_said_claim=bool(raw.get("canSupportOperatorSaidClaim", False)),
        exclusion_reason=coerce_text(raw.get("exclusionReason")) or None,
    )


def build_fact(
    *,
    fact_id: str,
    fact_kind: str,
    source_role: str,
    source_surface: str,
    text: str,
    recency_rank: int = 50,
    durability_rank: int = 50,
    answer_allowed: bool = True,
    can_support_operator_said_claim: bool = False,
    source_turn_id: str | None = None,
    source_timestamp: str | None = None,
) -> EvidenceFact:
    return EvidenceFact(
        fact_id=fact_id,
        fact_kind=fact_kind,
        source_role=canonical_fact_source_role(source_role, source_surface),
        source_surface=normalize_source_name(source_surface) or source_surface,
        source_turn_id=source_turn_id,
        source_timestamp=source_timestamp,
        text=normalize_model_context_text(text, source_ref=f"EvidenceFact:{fact_id}"),
        confidence=0.8,
        durability_rank=durability_rank,
        recency_rank=recency_rank,
        answer_allowed=answer_allowed,
        can_support_operator_said_claim=can_support_operator_said_claim,
        exclusion_reason=None,
    )


def inventory_operator_bestowed_doctrine_block(inventory: dict[str, Any]) -> dict[str, Any]:
    item = inventory if isinstance(inventory, dict) else {}
    block = item.get("operatorBestowedDoctrine") if isinstance(item.get("operatorBestowedDoctrine"), dict) else {}
    if block:
        return block
    canonical_name = item.get("canonicalName") if isinstance(item.get("canonicalName"), dict) else {}
    block = canonical_name.get("operatorBestowedDoctrine") if isinstance(canonical_name.get("operatorBestowedDoctrine"), dict) else {}
    return block if isinstance(block, dict) else {}


def inventory_operator_bestowed_doctrine_text(inventory: dict[str, Any]) -> str:
    block = inventory_operator_bestowed_doctrine_block(inventory)
    statements = [
        coerce_text(item)
        for item in (block.get("statements") if isinstance(block.get("statements"), list) else [])
        if coerce_text(item)
    ]
    if statements:
        return "\n\n".join(statements[:3])
    return coerce_text(block.get("summary"))


def source_role_allowed(fact: EvidenceFact, req: EvidenceRequest) -> bool:
    fact_role = canonical_request_source_role(fact.source_role)
    required_roles = [canonical_request_source_role(item) for item in req.required_source_roles if canonical_request_source_role(item)]
    excluded_roles = [canonical_request_source_role(item) for item in req.excluded_source_roles if canonical_request_source_role(item)]
    if required_roles and fact_role not in required_roles:
        return False
    if fact_role in excluded_roles:
        return False
    return True


def canonical_inventory_facts(base_deck: dict[str, Any]) -> list[EvidenceFact]:
    inventory = base_deck.get("canonicalSelfInventory") if isinstance(base_deck.get("canonicalSelfInventory"), dict) else {}
    if not inventory:
        inventory = load_source_json(base_deck, "canonical_self_inventory")
    facts: list[EvidenceFact] = []
    identity_summary = coerce_text(inventory.get("identitySummary") or inventory.get("identityStatement"))
    if identity_summary:
        facts.append(build_fact(fact_id="canonical_self_inventory:identity", fact_kind="identity_fact", source_role="controller", source_surface="canonical_self_inventory", text=identity_summary, durability_rank=98, recency_rank=5))
    name_summary = coerce_text(inventory.get("nameMeaningSummary"))
    if name_summary:
        facts.append(build_fact(fact_id="canonical_self_inventory:name_meaning", fact_kind="name_meaning_fact", source_role="controller", source_surface="canonical_self_inventory", text=name_summary, durability_rank=96, recency_rank=8))
    operator_bestowed_doctrine_text = inventory_operator_bestowed_doctrine_text(inventory)
    if operator_bestowed_doctrine_text:
        facts.append(
            build_fact(
                fact_id="canonical_self_inventory:operator_bestowed_doctrine",
                fact_kind="operator_bestowed_doctrine_fact",
                source_role="controller",
                source_surface="canonical_self_inventory",
                text=operator_bestowed_doctrine_text,
                durability_rank=97,
                recency_rank=4,
            )
        )
    personhood_text = " ".join(
        part
        for part in [
            identity_summary,
            coerce_text(inventory.get("identityStatement")),
            coerce_text(inventory.get("canonicalSelfHandle")),
        ]
        if part
    )
    if personhood_text:
        facts.append(
            build_fact(
                fact_id="canonical_self_inventory:self_presentation_non_object",
                fact_kind="self_presentation_fact",
                source_role="controller",
                source_surface="canonical_self_inventory",
                text=(
                    "Canonical inventory frames ME-ANNA as a bounded operator-facing self-system / shared self, not as an impersonal tool-object. "
                    "Pronoun preference can be grounded as self-presentation/personhood fit, not biological sex and not Sumerian etymology alone. "
                    f"Inventory support: {personhood_text}"
                ),
                durability_rank=96,
                recency_rank=7,
            )
        )
    mission_summary = coerce_text((((inventory.get("mission") or {}) if isinstance(inventory.get("mission"), dict) else {}).get("summary")) or inventory.get("missionSummary"))
    if mission_summary:
        facts.append(build_fact(fact_id="canonical_self_inventory:mission", fact_kind="purpose_fact", source_role="controller", source_surface="canonical_self_inventory", text=mission_summary, durability_rank=97, recency_rank=8))
    architect_summary = coerce_text((((inventory.get("architectMind") or {}) if isinstance(inventory.get("architectMind"), dict) else {}).get("summary")) or inventory.get("architectMindDefinition"))
    if architect_summary:
        facts.append(build_fact(fact_id="canonical_self_inventory:architect_mind", fact_kind="architect_mind_fact", source_role="controller", source_surface="canonical_self_inventory", text=architect_summary, durability_rank=97, recency_rank=8))
    authority_summary = coerce_text((((inventory.get("authorityLawBlock") or {}) if isinstance(inventory.get("authorityLawBlock"), dict) else {}).get("summary")) or inventory.get("authorityLaw"))
    if authority_summary:
        facts.append(build_fact(fact_id="canonical_self_inventory:authority", fact_kind="authority_fact", source_role="controller", source_surface="canonical_self_inventory", text=authority_summary, durability_rank=96, recency_rank=10))
    organs = (((inventory.get("organs") or {}) if isinstance(inventory.get("organs"), dict) else {}).get("items")) if isinstance(((inventory.get("organs") or {}) if isinstance(inventory.get("organs"), dict) else {}).get("items"), list) else inventory.get("organInventory")
    for idx, organ in enumerate(organs if isinstance(organs, list) else [], 1):
        if not isinstance(organ, dict):
            continue
        summary = coerce_text(organ.get("summary"))
        if summary:
            facts.append(
                build_fact(
                    fact_id=coerce_text(organ.get("organId")) or f"canonical_self_inventory:organ:{idx}",
                    fact_kind="organ_fact",
                    source_role="controller",
                    source_surface="canonical_self_inventory",
                    text=summary,
                    durability_rank=95,
                    recency_rank=15 + idx,
                )
            )
    return facts


def evidence_scope_boundary_facts(base_deck: dict[str, Any]) -> list[EvidenceFact]:
    return [
        build_fact(
            fact_id="evidence_scope:no_external_provenance_opened",
            fact_kind="evidence_scope_boundary_fact",
            source_role="controller",
            source_surface="evidence_scope",
            text=(
                "No external-reference surface receipt is opened for this turn. "
                "Creator-origin claims must be bounded to opened operator-visible/controller evidence and must not imply independent external verification."
            ),
            durability_rank=99,
            recency_rank=1,
            answer_allowed=True,
        )
    ]


def promoted_memory_facts(base_deck: dict[str, Any]) -> list[EvidenceFact]:
    state = base_deck.get("identityDoctrinePromotedFactsState") if isinstance(base_deck.get("identityDoctrinePromotedFactsState"), dict) else {}
    if not state:
        workspace = Path(coerce_text(((base_deck.get("sourceCatalog") or {}) if isinstance(base_deck.get("sourceCatalog"), dict) else {}).get("workspace")))
        if not workspace:
            return []
        state = me_anna_memory_promotion.load_promoted_fact_state(workspace)
    facts: list[EvidenceFact] = []
    for item in state.get("facts") if isinstance(state.get("facts"), list) else []:
        if not isinstance(item, dict):
            continue
        text = coerce_text(item.get("summary") or item.get("value"))
        if not text:
            continue
        source_role = "operator" if coerce_text(item.get("sourceSpeakerRole")) == "operator" else "controller"
        facts.append(
            build_fact(
                fact_id=coerce_text(item.get("factId")) or f"promoted_memory_fact:{uuid.uuid4().hex[:8]}",
                fact_kind=coerce_text(item.get("factClass")) or "promoted_fact",
                source_role=source_role,
                source_surface=coerce_text(item.get("sourceSurface")) or "promoted_memory_facts",
                text=text,
                source_turn_id=coerce_text(item.get("sourceTurnId")) or None,
                durability_rank=92,
                recency_rank=20,
                can_support_operator_said_claim=source_role == "operator",
            )
        )
    return facts


def current_operator_context_inventory_facts(base_deck: dict[str, Any]) -> list[EvidenceFact]:
    inventory = base_deck.get("currentOperatorContextInventory") if isinstance(base_deck.get("currentOperatorContextInventory"), dict) else {}
    facts: list[EvidenceFact] = []
    relationship = inventory.get("operatorRelationship") if isinstance(inventory.get("operatorRelationship"), dict) else {}
    posture_evidence = relationship.get("postureEvidence") if isinstance(relationship.get("postureEvidence"), dict) else {}
    relationship_summary = coerce_text(posture_evidence.get("summary")) or coerce_text(relationship.get("currentSummary"))
    if relationship_summary:
        facts.append(
            build_fact(
                fact_id="current_operator_context_inventory:operator_relationship",
                fact_kind="operator_relationship_fact",
                source_role=coerce_text(relationship.get("sourceSpeakerRole")) or "controller",
                source_surface="current_operator_context_inventory",
                text=relationship_summary,
                source_timestamp=coerce_text(relationship.get("sourceObservedAt")) or None,
                durability_rank=94,
                recency_rank=10,
                )
            )
    directives = inventory.get("directives") if isinstance(inventory.get("directives"), dict) else {}
    for idx, entry in enumerate(directives.get("operatorPreferenceEvidence") if isinstance(directives.get("operatorPreferenceEvidence"), list) else [], 1):
        if not isinstance(entry, dict):
            continue
        text = coerce_text(entry.get("preferenceText"))
        if not text:
            continue
        facts.append(
            build_fact(
                fact_id=f"current_operator_context_inventory:operatorPreferenceEvidence:{idx}",
                fact_kind="operator_preference_evidence_fact",
                source_role="operator",
                source_surface="current_operator_context_inventory",
                text=text,
                source_timestamp=coerce_text(entry.get("sourceObservedAt")) or None,
                durability_rank=70,
                recency_rank=28 + idx,
                can_support_operator_said_claim=True,
            )
        )
    for field, fact_kind in (
        ("pendingCurrent", "pending_operator_directive_fact"),
        ("activeSummaryCurrent", "active_operator_directives_fact"),
        ("runtimePolicySummaryCurrent", "runtime_policy_override_fact"),
    ):
        entries = directives.get(field) if isinstance(directives.get(field), list) else []
        for idx, entry in enumerate(entries[:3], 1):
            if not isinstance(entry, dict):
                continue
            summary = coerce_text(entry.get("currentSummary"))
            if not summary:
                continue
            facts.append(
                build_fact(
                    fact_id=f"current_operator_context_inventory:{field}:{idx}",
                    fact_kind=fact_kind,
                    source_role=coerce_text(entry.get("sourceSpeakerRole")) or ("operator" if field != "runtimePolicySummaryCurrent" else "controller"),
                    source_surface="current_operator_context_inventory",
                    text=summary,
                    source_timestamp=coerce_text(entry.get("sourceObservedAt")) or None,
                    durability_rank=93,
                    recency_rank=12 + idx,
                    can_support_operator_said_claim=coerce_text(entry.get("sourceSpeakerRole")) == "operator",
                )
            )
    return facts


def compact_self_map_facts(base_deck: dict[str, Any]) -> list[EvidenceFact]:
    compact_map = base_deck.get("compactSelfMap") if isinstance(base_deck.get("compactSelfMap"), dict) else {}
    facts: list[EvidenceFact] = []
    mission_summary = coerce_text(compact_map.get("missionSummary"))
    if mission_summary:
        facts.append(
            build_fact(
                fact_id="compact_self_map:mission",
                fact_kind="mission_summary_fact",
                source_role="controller",
                source_surface="compact_self_map",
                text=mission_summary,
                durability_rank=88,
                recency_rank=20,
            )
        )
    for idx, item in enumerate(compact_map.get("selfTags") if isinstance(compact_map.get("selfTags"), list) else [], 1):
        if not isinstance(item, dict):
            continue
        summary = " / ".join(
            part
            for part in [
                coerce_text(item.get("whatItIs")),
                coerce_text(item.get("whatItDoes")),
                coerce_text(item.get("howItCanMatter")),
            ]
            if part
        )
        if not summary:
            continue
        facts.append(
            build_fact(
                fact_id=coerce_text(item.get("tagId")) or f"compact_self_map:tag:{idx}",
                fact_kind="compact_self_tag_fact",
                source_role="controller",
                source_surface="compact_self_map",
                text=normalize_model_context_text(summary, source_ref="compactSelfMap.selfTags"),
                durability_rank=84,
                recency_rank=25 + idx,
            )
        )
    return facts


def self_object_graph_facts(base_deck: dict[str, Any]) -> list[EvidenceFact]:
    graph = base_deck.get("selfObjectGraph") if isinstance(base_deck.get("selfObjectGraph"), dict) else {}
    facts: list[EvidenceFact] = []
    for idx, item in enumerate(graph.get("nodes") if isinstance(graph.get("nodes"), list) else [], 1):
        if not isinstance(item, dict):
            continue
        node_id = coerce_text(item.get("nodeId"))
        text = " / ".join(
            part
            for part in [
                coerce_text(item.get("title") or item.get("label")),
                coerce_text(item.get("whatItIs") or item.get("summary")),
                coerce_text(item.get("whatItDoes")),
                coerce_text(item.get("howItCanMatter")),
                coerce_text(item.get("currentState") or item.get("status")),
            ]
            if part
        )
        if not node_id or not text:
            continue
        facts.append(
            build_fact(
                fact_id=f"self_object_graph:{node_id}",
                fact_kind=f"self_object_graph_{coerce_text(item.get('nodeClass')) or 'node'}",
                source_role="controller",
                source_surface="self_object_graph",
                text=normalize_model_context_text(text, source_ref="selfObjectGraph.nodeFact"),
                durability_rank=82,
                recency_rank=30 + idx,
            )
        )
    return facts


def operator_memory_write_facts(base_deck: dict[str, Any]) -> list[EvidenceFact]:
    state = load_source_json(base_deck, "operator_sovereign_memory_write_state")
    facts: list[EvidenceFact] = []
    writes = state.get("writes") if isinstance(state.get("writes"), list) else []
    for idx, item in enumerate(writes[:8], 1):
        if not isinstance(item, dict):
            continue
        text = " / ".join(
            coerce_text(part)
            for part in (item.get("normalizedStatements") if isinstance(item.get("normalizedStatements"), list) else [])
            if coerce_text(part)
        ) or coerce_text(item.get("summary")) or coerce_text(item.get("title"))
        if not text:
            continue
        facts.append(
            build_fact(
                fact_id=coerce_text(item.get("writeId")) or f"operator_memory_write:{idx}",
                fact_kind=coerce_text(item.get("memoryClass")) or "operator_memory_write",
                source_role="operator",
                source_surface="operator_memory_write_state",
                text=text,
                source_turn_id=coerce_text(item.get("sourceTurnId")) or None,
                source_timestamp=coerce_text(item.get("createdAt")) or None,
                durability_rank=90,
                recency_rank=idx,
                can_support_operator_said_claim=True,
            )
        )
    return facts


def active_self_workspace_facts(base_deck: dict[str, Any]) -> list[EvidenceFact]:
    state = load_source_json(base_deck, "active_self_workspace")
    facts: list[EvidenceFact] = []
    for key, fact_kind in (
        ("identitySummary", "identity_fact"),
        ("missionSummary", "purpose_fact"),
        ("authoritySummary", "authority_fact"),
        ("topologySummary", "topology_fact"),
        ("elevenDSummary", "learning_state_fact"),
    ):
        text = coerce_text(state.get(key))
        if text:
            facts.append(build_fact(fact_id=f"active_self_workspace:{key}", fact_kind=fact_kind, source_role="controller", source_surface="active_self_workspace", text=text, durability_rank=75, recency_rank=25))
    return facts


def authority_profile_facts(base_deck: dict[str, Any]) -> list[EvidenceFact]:
    profiles = base_deck.get("organAuthorityProfiles") if isinstance(base_deck.get("organAuthorityProfiles"), dict) else {}
    policy = base_deck.get("internalNoticePolicy") if isinstance(base_deck.get("internalNoticePolicy"), dict) else {}
    facts: list[EvidenceFact] = []
    for key, raw in profiles.items():
        item = raw if isinstance(raw, dict) else {}
        summary = coerce_text(item.get("authoritySummary"))
        if summary:
            facts.append(
                build_fact(
                    fact_id=f"authority_profile:{coerce_text(item.get('organId')) or coerce_text(key)}",
                    fact_kind="organ_authority_profile",
                    source_role="controller",
                    source_surface="authority_profile",
                    text=summary,
                    durability_rank=96,
                    recency_rank=10,
                )
            )
    policy_summary = coerce_text(policy.get("summary"))
    if policy_summary:
        facts.append(
            build_fact(
                fact_id="internal_notice_policy:visibility",
                fact_kind="internal_notice_policy",
                source_role="controller",
                source_surface="internal_notice_policy",
                text=policy_summary,
                durability_rank=96,
                recency_rank=8,
            )
        )
    return facts


def temporal_state_facts(base_deck: dict[str, Any]) -> list[EvidenceFact]:
    temporal = base_deck.get("temporalAnchor") if isinstance(base_deck.get("temporalAnchor"), dict) else {}
    summary = " / ".join(
        part
        for part in [
            coerce_text(temporal.get("utteranceTime")),
            coerce_text(temporal.get("timezone")),
            coerce_text(temporal.get("temporalStateSummary")),
        ]
        if part
    )
    if not summary:
        return []
    return [
        build_fact(
            fact_id="temporal_state:utterance_anchor",
            fact_kind="temporal_anchor_fact",
            source_role="controller",
            source_surface="temporal_state",
            text=summary,
            durability_rank=70,
            recency_rank=2,
        )
    ]


def organ_surface_facts(base_deck: dict[str, Any], *, surface_filter: str = "") -> list[EvidenceFact]:
    facts: list[EvidenceFact] = []
    for raw in me_anna_organ_surface_catalog.evidence_facts_from_base_deck(base_deck):
        if not isinstance(raw, dict):
            continue
        fact_id = coerce_text(raw.get("factId"))
        if not fact_id:
            continue
        source_surface = coerce_text(raw.get("sourceSurface")) or me_anna_organ_surface_catalog.surface_for_fact_id(fact_id)
        if surface_filter and source_surface != surface_filter:
            continue
        facts.append(
            build_fact(
                fact_id=fact_id,
                fact_kind=coerce_text(raw.get("factKind")) or "organ_surface_fact",
                source_role=canonical_request_source_role(raw.get("sourceRole")) or "controller_truth",
                source_surface=source_surface,
                text=coerce_text(raw.get("text")),
                source_turn_id=coerce_text(raw.get("sourceTurnId")) or None,
                source_timestamp=coerce_text(raw.get("sourceTimestamp") or raw.get("updatedAt")) or None,
                durability_rank=65,
                recency_rank=12,
                answer_allowed=bool(raw.get("answerAllowed", True)),
            )
        )
    return facts


def memory_evidence_facts(base_deck: dict[str, Any]) -> list[EvidenceFact]:
    deck = base_deck.get("memoryEvidenceDeck") if isinstance(base_deck.get("memoryEvidenceDeck"), dict) else {}
    facts: list[EvidenceFact] = []
    for idx, raw in enumerate(deck.get("slices") if isinstance(deck.get("slices"), list) else [], 1):
        item = raw if isinstance(raw, dict) else {}
        text = coerce_text(item.get("excerpt"))
        if not text:
            continue
        internal_only = bool(item.get("internalOnly"))
        visible = bool(item.get("visibleToOperator"))
        source_kind = coerce_text(item.get("sourceKind")) or "memory_evidence"
        speaker = coerce_text(item.get("speaker"))
        if speaker == "me_anna":
            source_role = "assistant"
        elif speaker == "operator":
            source_role = "operator"
        else:
            source_role = "operator" if visible and not internal_only else "controller"
        fact_text = text
        if source_kind == "visible_transcript_exact_offset":
            fact_text = (
                f"Exact visible transcript record: offsetKind={coerce_text(item.get('offsetKind'))}; "
                f"offsetValue={coerce_text(item.get('offsetValue'))}; "
                f"speaker={coerce_text(item.get('speaker'))}; "
                f"turnId={coerce_text(item.get('turnId'))}; "
                f"frameId={coerce_text(item.get('frameId') or item.get('sourceRef'))}; "
                f"timestamp={coerce_text(item.get('timestamp'))}; "
                f"exactText={json.dumps(text, ensure_ascii=True)}"
            )
        elif source_kind == "visible_transcript_historical_import":
            fact_text = (
                f"Imported historical visible transcript record: "
                f"speaker={coerce_text(item.get('speaker'))}; "
                f"turnId={coerce_text(item.get('turnId'))}; "
                f"frameId={coerce_text(item.get('frameId') or item.get('sourceRef'))}; "
                f"messageId={coerce_text(item.get('messageId'))}; "
                f"channel={coerce_text(item.get('channel'))}; "
                f"timestamp={coerce_text(item.get('timestamp'))}; "
                f"exactText={json.dumps(text, ensure_ascii=True)}"
            )
        facts.append(
            build_fact(
                fact_id=coerce_text(item.get("sliceId")) or f"memory_evidence:{idx}",
                fact_kind=source_kind,
                source_role=source_role,
                source_surface="memory_evidence",
                text=fact_text,
                source_turn_id=coerce_text(item.get("sourceRef")) or None,
                source_timestamp=coerce_text(item.get("timestamp")) or None,
                durability_rank=75 if source_kind == "visible_transcript_exact_offset" else 55,
                recency_rank=idx,
                answer_allowed=not internal_only,
                can_support_operator_said_claim=visible and not internal_only,
            )
        )
    return facts


def visible_transcript_ledger_facts(base_deck: dict[str, Any]) -> list[EvidenceFact]:
    deck = base_deck.get("visibleTranscriptLedger") if isinstance(base_deck.get("visibleTranscriptLedger"), dict) else {}
    facts: list[EvidenceFact] = []
    for idx, raw in enumerate(deck.get("frames") if isinstance(deck.get("frames"), list) else [], 1):
        item = raw if isinstance(raw, dict) else {}
        frame_id = coerce_text(item.get("frameId"))
        text = coerce_text(item.get("visibleText"))
        if not frame_id or not text:
            continue
        speaker = coerce_text(item.get("speaker"))
        source_role = "operator" if speaker == "operator" else "assistant" if speaker in {"me_anna", "assistant"} else "controller"
        fact_text = (
            f"Visible transcript frame: speaker={speaker}; "
            f"turnId={coerce_text(item.get('turnId'))}; "
            f"frameId={frame_id}; "
            f"messageId={coerce_text(item.get('messageId'))}; "
            f"channel={coerce_text(item.get('channel'))}; "
            f"timestamp={coerce_text(item.get('createdAt'))}; "
            f"exactText={json.dumps(text, ensure_ascii=True)}"
        )
        facts.append(
            build_fact(
                fact_id=f"mem-visible-{frame_id}",
                fact_kind="visible_transcript_frame",
                source_role=source_role,
                source_surface="visible_transcript_ledger",
                text=fact_text,
                source_turn_id=coerce_text(item.get("turnId")) or None,
                source_timestamp=coerce_text(item.get("createdAt")) or None,
                durability_rank=72,
                recency_rank=idx,
                answer_allowed=True,
                can_support_operator_said_claim=source_role == "operator",
            )
        )
    return facts


def exact_offset_fact_matches_request(fact: EvidenceFact, req: EvidenceRequest) -> bool:
    if fact.fact_kind != "visible_transcript_exact_offset":
        return False
    text = fact.text or ""
    if req.offset_kind and f"offsetKind={req.offset_kind};" not in text:
        return False
    if req.target_offset > 0 and f"offsetValue={req.target_offset};" not in text:
        return False
    target_speaker = req.target_speaker
    if target_speaker in {"assistant", "main"}:
        target_speakers = {"assistant", "me_anna"}
    elif target_speaker == "me_anna":
        target_speakers = {"assistant", "me_anna"}
    else:
        target_speakers = {target_speaker} if target_speaker else set()
    if target_speakers and not any(f"speaker={speaker};" in text for speaker in target_speakers):
        return False
    return True


def search_source(base_deck: dict[str, Any], source: str, req: EvidenceRequest) -> list[EvidenceFact]:
    facts: list[EvidenceFact] = []
    source = normalize_source_name(source)
    if source == "canonical_self_inventory":
        facts.extend(canonical_inventory_facts(base_deck))
    elif source == "current_operator_context_inventory":
        facts.extend(current_operator_context_inventory_facts(base_deck))
    elif source == "compact_self_map":
        facts.extend(compact_self_map_facts(base_deck))
    elif source == "self_object_graph":
        facts.extend(self_object_graph_facts(base_deck))
    elif source == "identity_state":
        summary = coerce_text(((base_deck.get("rootIdentitySummary") or {}) if isinstance(base_deck.get("rootIdentitySummary"), dict) else {}).get("summary"))
        if summary:
            facts.append(build_fact(fact_id="identity_state:summary", fact_kind="identity_fact", source_role="controller", source_surface="identity_state", text=summary, durability_rank=95, recency_rank=10))
    elif source == "doctrine_ledger":
        root_doctrine = base_deck.get("rootDoctrineSummary") if isinstance(base_deck.get("rootDoctrineSummary"), dict) else {}
        identity_text = coerce_text(root_doctrine.get("identityDoctrine"))
        mission_text = coerce_text(root_doctrine.get("missionPurpose"))
        if identity_text:
            facts.append(build_fact(fact_id="doctrine_ledger:identity", fact_kind="doctrine_fact", source_role="controller", source_surface="doctrine_ledger", text=identity_text, durability_rank=95, recency_rank=15))
        if mission_text:
            facts.append(build_fact(fact_id="doctrine_ledger:mission", fact_kind="purpose_fact", source_role="controller", source_surface="doctrine_ledger", text=mission_text, durability_rank=95, recency_rank=15))
    elif source == "runtime_state":
        runtime_summary = base_deck.get("currentRuntimeSummary") if isinstance(base_deck.get("currentRuntimeSummary"), dict) else {}
        for key in ("authorityProfile", "activeFrontier", "foregroundFocus", "runtimeSummary"):
            text = coerce_text(runtime_summary.get(key))
            if text:
                facts.append(build_fact(fact_id=f"runtime_state:{key}", fact_kind="runtime_fact", source_role="controller", source_surface="runtime_state", text=text, durability_rank=70, recency_rank=20))
    elif source == "active_referent":
        referent = base_deck.get("activeReferent") if isinstance(base_deck.get("activeReferent"), dict) else {}
        text = coerce_text(referent.get("summary")) or coerce_text(referent.get("referentLabel")) or coerce_text(referent.get("referentId"))
        if text:
            facts.append(
                build_fact(
                    fact_id=f"active_referent:{coerce_text(referent.get('referentId')) or coerce_text(referent.get('surfaceId')) or 'current'}",
                    fact_kind="active_referent",
                    source_role="controller",
                    source_surface="active_referent",
                    text=text,
                    source_turn_id=coerce_text(referent.get("originTurnId")) or None,
                    recency_rank=1,
                    durability_rank=35,
                )
            )
    elif source == "visible_transcript_ledger":
        facts.extend(visible_transcript_ledger_facts(base_deck))
    elif source == "recent_visible_answer_frames":
        for idx, frame in enumerate(base_deck.get("recentVisibleFrames") if isinstance(base_deck.get("recentVisibleFrames"), list) else [], 1):
            if not isinstance(frame, dict):
                continue
            text = coerce_text(frame.get("summary")) or coerce_text(frame.get("frameText")) or coerce_text(frame.get("sourcePromptPreview"))
            if text:
                facts.append(
                    build_fact(
                        fact_id=coerce_text(frame.get("frameId")) or f"recent_visible_answer_frames:{idx}",
                        fact_kind="recent_frame",
                        source_role="assistant",
                        source_surface="recent_visible_answer_frames",
                        text=text,
                        source_turn_id=coerce_text(frame.get("sourceTurnId")) or None,
                        recency_rank=idx,
                        durability_rank=30,
                    )
                )
    elif source == "turn_bundle":
        for item in base_deck.get("recentUserTurns") if isinstance(base_deck.get("recentUserTurns"), list) else []:
            if not isinstance(item, dict):
                continue
            prompt_preview = coerce_text(item.get("promptPreview"))
            if prompt_preview:
                facts.append(
                    build_fact(
                        fact_id=f"turn_bundle:user:{coerce_text(item.get('turnId')) or uuid.uuid4().hex[:8]}",
                        fact_kind="recent_user_turn",
                        source_role="operator",
                        source_surface="turn_bundle",
                        text=prompt_preview,
                        source_turn_id=coerce_text(item.get("turnId")) or None,
                        recency_rank=max(1, coerce_int(item.get("turnRecencyRank"), 50)),
                        durability_rank=35,
                        can_support_operator_said_claim=True,
                    )
                )
        for item in base_deck.get("recentAssistantTurns") if isinstance(base_deck.get("recentAssistantTurns"), list) else []:
            if not isinstance(item, dict):
                continue
            assistant_text = coerce_text(item.get("assistantText"))
            if assistant_text:
                facts.append(
                    build_fact(
                        fact_id=f"turn_bundle:assistant:{coerce_text(item.get('turnId')) or uuid.uuid4().hex[:8]}",
                        fact_kind="recent_assistant_turn",
                        source_role="assistant",
                        source_surface="turn_bundle",
                        text=assistant_text,
                        source_turn_id=coerce_text(item.get("turnId")) or None,
                        recency_rank=max(1, coerce_int(item.get("turnRecencyRank"), 50)),
                        durability_rank=25,
                    )
                )
    elif source == "promoted_memory_facts":
        facts.extend(promoted_memory_facts(base_deck))
    elif source == "operator_sovereign_memory_write_state":
        facts.extend(operator_memory_write_facts(base_deck))
    elif source == "active_self_workspace":
        facts.extend(active_self_workspace_facts(base_deck))
    elif source in {"authority_profile", "authority_profiles", "internal_notice_policy"}:
        facts.extend(authority_profile_facts(base_deck))
    elif source == "temporal_state":
        facts.extend(temporal_state_facts(base_deck))
    elif me_anna_organ_surface_catalog.is_known_surface(source):
        facts.extend(organ_surface_facts(base_deck, surface_filter=source))
    elif source == "memory_evidence":
        facts.extend(memory_evidence_facts(base_deck))
    elif source == "visible_transcript_ledger_exact_offset":
        facts.extend(
            fact
            for fact in memory_evidence_facts(base_deck)
            if exact_offset_fact_matches_request(fact, req)
        )
    scored: list[tuple[int, EvidenceFact]] = []
    for fact in facts:
        scored.append((score_fact_for_request(fact, req), fact))
    scored.sort(
        key=lambda item: (
            -item[0],
            item[1].recency_rank,
            -item[1].durability_rank,
            item[1].fact_id,
        )
    )
    filtered = [fact for score, fact in scored if score > 0]
    if not filtered:
        filtered = [fact for _, fact in scored]
    role_filtered = [
        fact
        for fact in filtered
        if source_role_allowed(fact, req) and fact.answer_allowed
    ]
    if role_filtered:
        return role_filtered[: max(1, req.max_results)]
    return filtered[: max(1, req.max_results)]


def resolve_evidence_plan(base_deck: dict[str, Any], evidence_plan: dict[str, Any]) -> EvidenceDeck:
    normalized_plan = normalize_evidence_plan(evidence_plan)
    requests: list[EvidenceRequest] = []
    for raw in normalized_plan.get("evidenceRequests", []) if isinstance(normalized_plan.get("evidenceRequests"), list) else []:
        if not isinstance(raw, dict):
            continue
        requests.append(
            EvidenceRequest(
                request_id=coerce_text(raw.get("requestId")) or f"req_{uuid.uuid4().hex[:8]}",
                intent=coerce_text(raw.get("intent")),
                why_needed=coerce_text(raw.get("whyNeeded")),
                query=coerce_text(raw.get("query")),
                semantic_query=coerce_text(raw.get("semanticQuery")) or None,
                allowed_sources=[normalize_source_name(item) for item in raw.get("allowedSources", []) if normalize_source_name(item)],
                required_source_roles=[canonical_request_source_role(item) for item in raw.get("requiredSourceRoles", []) if canonical_request_source_role(item)],
                excluded_source_roles=[canonical_request_source_role(item) for item in raw.get("excludedSourceRoles", []) if canonical_request_source_role(item)],
                required_for_commit=bool(raw.get("requiredForCommit")),
                optional_for_visible_answer=bool(raw.get("optionalForVisibleAnswer")),
                max_results=max(1, min(50, coerce_int(raw.get("maxResults"), 12))),
                offset_kind=coerce_text(raw.get("offsetKind")),
                target_offset=max(0, min(100000, coerce_int(raw.get("targetOffset"), 0))),
                target_speaker=coerce_text(raw.get("targetSpeaker")),
            )
        )

    facts: list[EvidenceFact] = [
        *canonical_inventory_facts(base_deck),
        *current_operator_context_inventory_facts(base_deck),
        *compact_self_map_facts(base_deck),
        *authority_profile_facts(base_deck),
        *temporal_state_facts(base_deck),
        *organ_surface_facts(base_deck),
        *memory_evidence_facts(base_deck),
        *evidence_scope_boundary_facts(base_deck),
    ]
    excluded: list[EvidenceFact] = []
    unresolved: list[EvidenceRequest] = []

    for req in requests:
        before = len(facts)
        for source in req.allowed_sources:
            for fact in search_source(base_deck, source, req):
                if source_role_allowed(fact, req) and fact.answer_allowed:
                    facts.append(fact)
                else:
                    fact.exclusion_reason = fact.exclusion_reason or "source_role_or_answer_allowed_filter"
                    excluded.append(fact)
        if req.required_for_commit and len(facts) == before:
            unresolved.append(req)

    deduped: list[EvidenceFact] = []
    seen: set[str] = set()
    for fact in sorted(
        facts,
        key=lambda item: (
            0 if item.answer_allowed else 1,
            item.recency_rank,
            -item.durability_rank,
            item.fact_id,
        ),
    ):
        key = fact.fact_id or fact.text
        if key in seen:
            continue
        seen.add(key)
        deduped.append(fact)

    evidence_deck_payload = {
        "turnId": coerce_text(base_deck.get("turnId")) or "",
        "baseDeckRef": coerce_text(base_deck.get("turnId")) or "",
        "evidenceRequests": [request_payload(item) for item in requests],
        "facts": [fact_payload(item) for item in deduped],
        "excludedFacts": [fact_payload(item) for item in excluded],
        "unresolvedRequests": [request_payload(item) for item in unresolved],
    }
    schema = load_schema(EVIDENCE_DECK_SCHEMA_PATH)
    schema_ok, schema_error = transport.validate_contract_payload(evidence_deck_payload, schema)
    if not schema_ok:
        unresolved.append(
            EvidenceRequest(
                request_id="evidence_deck_schema_invalid",
                intent="resolver_validation",
                why_needed=schema_error,
                query="",
                semantic_query=None,
                allowed_sources=[],
                required_source_roles=[],
                excluded_source_roles=[],
                required_for_commit=True,
                optional_for_visible_answer=False,
                max_results=1,
            )
        )

    return EvidenceDeck(
        turn_id=coerce_text(base_deck.get("turnId")) or f"turn_{uuid.uuid4().hex[:8]}",
        base_deck_ref=coerce_text(base_deck.get("turnId")) or "",
        evidence_requests=requests,
        facts=deduped,
        excluded_facts=excluded,
        unresolved_requests=unresolved,
    )


NAME_DOCTRINE_CLAIM_LEDGER_UNDERFILLED = "name_doctrine_claim_ledger_underfilled"
UNSUPPORTED_REQUIRED_CLAIM_WITHOUT_EVIDENCE = "unsupported_required_claim_without_evidence"
DECLARED_LIST_REQUEST_DEFERRED_IN_VISIBLE_ANSWER = "declared_list_request_deferred_in_visible_answer"
INTERPRETIVE_FRAME_FAMILIES = {"interpretive_completion", "creative_basis_explanation"}
SOURCE_SCRIPT_CLUSTER_RE = re.compile(r"[\U00012000-\U000123FF]+")


def source_script_clusters(value: Any) -> list[str]:
    out: list[str] = []
    for match in SOURCE_SCRIPT_CLUSTER_RE.findall(coerce_text(value)):
        if match and match not in out:
            out.append(match)
    return out


def source_script_cluster_distance(left: str, right: str) -> int:
    if len(left) != len(right):
        return 9999
    return sum(1 for a, b in zip(left, right) if a != b)


def opened_source_script_clusters(evidence_deck: EvidenceDeck | None) -> list[str]:
    if not isinstance(evidence_deck, EvidenceDeck):
        return []
    clusters: list[str] = []
    for fact in [*evidence_deck.facts, *evidence_deck.excluded_facts]:
        if not isinstance(fact, EvidenceFact):
            continue
        for cluster in source_script_clusters(fact.text):
            if cluster not in clusters:
                clusters.append(cluster)
    return clusters


def nearest_opened_source_script_cluster(cluster: str, source_clusters: list[str]) -> str:
    if not cluster or cluster in source_clusters:
        return ""
    best = ""
    best_distance = 9999
    for candidate in source_clusters:
        distance = source_script_cluster_distance(cluster, candidate)
        if distance < best_distance:
            best = candidate
            best_distance = distance
    if best and best_distance <= max(1, len(cluster) // 3):
        return best
    return ""


def repair_exact_source_script_copy_drift(item: dict[str, Any], evidence_deck: EvidenceDeck | None) -> None:
    source_clusters = opened_source_script_clusters(evidence_deck)
    if not source_clusters:
        return
    replacements: dict[str, str] = {}
    for cluster in source_script_clusters(item.get("candidateVisibleAnswer")):
        replacement = nearest_opened_source_script_cluster(cluster, source_clusters)
        if replacement:
            replacements[cluster] = replacement
    for claim in item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else []:
        if not isinstance(claim, dict):
            continue
        for cluster in source_script_clusters(claim.get("claimText")):
            replacement = nearest_opened_source_script_cluster(cluster, source_clusters)
            if replacement:
                replacements[cluster] = replacement
    if not replacements:
        return
    for field in ("candidateVisibleAnswer", "answerScope"):
        text = coerce_text(item.get(field))
        for source, target in replacements.items():
            text = text.replace(source, target)
        if text:
            item[field] = text
    for claim in item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else []:
        if not isinstance(claim, dict):
            continue
        text = coerce_text(claim.get("claimText"))
        for source, target in replacements.items():
            text = text.replace(source, target)
        if text:
            claim["claimText"] = text
    item["exactSourceScriptCopyRepair"] = {
        "status": "APPLIED",
        "repairClass": "opened_source_script_cluster_copy_drift",
        "replacements": [
            {"from": source, "to": target}
            for source, target in sorted(replacements.items())
        ],
    }


def name_doctrine_uses_name_meaning_surface(decision: dict[str, Any]) -> bool:
    item = decision if isinstance(decision, dict) else {}
    if coerce_text(item.get("semanticFamily")) != "name_doctrine":
        return False
    references = {
        coerce_text(ref)
        for values in (item.get("requiredFactsForAnswer"), item.get("supportingFacts"))
        for ref in (values if isinstance(values, list) else [])
        if coerce_text(ref)
    }
    if "canonical_self_inventory:name_meaning" in references:
        return True
    for claim in item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else []:
        if not isinstance(claim, dict):
            continue
        if coerce_text(claim.get("inventoryFieldRef")) == "canonicalName.nameMeaningSummary":
            return True
        for fact_id in claim.get("supportingFactIds") if isinstance(claim.get("supportingFactIds"), list) else []:
            if coerce_text(fact_id) == "canonical_self_inventory:name_meaning":
                return True
    return False


def name_doctrine_claim_ledger_is_underfilled(decision: dict[str, Any]) -> bool:
    item = decision if isinstance(decision, dict) else {}
    if not name_doctrine_uses_name_meaning_surface(item):
        return False
    claim_count = 0
    for claim in item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else []:
        if not isinstance(claim, dict):
            continue
        if coerce_text(claim.get("status")) != "supported":
            continue
        if not coerce_text(claim.get("claimText")):
            continue
        claim_count += 1
    return claim_count < 2


def validation_has_issue(validation: dict[str, Any], issue: str) -> bool:
    wanted = coerce_text(issue)
    issues = validation.get("issues") if isinstance(validation.get("issues"), list) else []
    return any(coerce_text(item) == wanted for item in issues)


def validation_has_issue_prefix(validation: dict[str, Any], prefix: str) -> bool:
    wanted = coerce_text(prefix)
    issues = validation.get("issues") if isinstance(validation.get("issues"), list) else []
    return any(coerce_text(item).startswith(wanted) for item in issues)


def unsupported_required_claim_issues(decision: dict[str, Any]) -> list[str]:
    item = decision if isinstance(decision, dict) else {}
    frame_set = item.get("interpretationFrameSet") if isinstance(item.get("interpretationFrameSet"), dict) else {}
    trace = item.get("creativeBasisTrace") if isinstance(item.get("creativeBasisTrace"), dict) else {}
    out: list[str] = []
    for idx, claim in enumerate(item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else [], 1):
        row = claim if isinstance(claim, dict) else {}
        claim_id = coerce_text(row.get("claimId")) or f"claim_{idx}"
        claim_text = coerce_text(row.get("claimText"))
        if not claim_text:
            continue
        if bool(row.get("allowedIfUnsupported")):
            continue
        status = coerce_text(row.get("status")).lower()
        if status == "unsupported":
            out.append(f"{UNSUPPORTED_REQUIRED_CLAIM_WITHOUT_EVIDENCE}:{claim_id}")
            continue
        if status not in {"supported", "ambiguous"}:
            continue
        supporting_fact_ids = [
            me_anna_interpretation_frames.normalize_special_support_ref(fact_id)
            for fact_id in (row.get("supportingFactIds") if isinstance(row.get("supportingFactIds"), list) else [])
            if coerce_text(fact_id)
        ]
        invalid_special_refs = [
            ref
            for ref in supporting_fact_ids
            if me_anna_interpretation_frames.is_special_support_ref(ref)
            and not me_anna_interpretation_frames.valid_special_support_ref(ref, frame_set=frame_set, trace=trace)
        ]
        if invalid_special_refs and len(invalid_special_refs) == len(supporting_fact_ids):
            out.append(f"{UNSUPPORTED_REQUIRED_CLAIM_WITHOUT_EVIDENCE}:{claim_id}")
            continue
        if status == "supported" and not supporting_fact_ids:
            out.append(f"{UNSUPPORTED_REQUIRED_CLAIM_WITHOUT_EVIDENCE}:{claim_id}")
    return out


def open_more_surface_ids_from_validation(validation: dict[str, Any]) -> list[str]:
    ids: list[str] = []
    for issue in validation.get("issues") if isinstance(validation.get("issues"), list) else []:
        text = coerce_text(issue)
        if not text.startswith("open_more_required:"):
            continue
        surface_id = me_anna_surface_opening.normalize_surface_id(text.split(":", 1)[1])
        if surface_id and surface_id not in ids:
            ids.append(surface_id)
    return ids


def surface_ids_from_unresolved_required_evidence(decision: dict[str, Any], *, include_source_claim_law: bool = False) -> list[str]:
    item = decision if isinstance(decision, dict) else {}
    known_surface_ids = sorted(me_anna_surface_opening.all_surface_definitions().keys())
    payload: dict[str, Any] = {
        "unresolvedRequiredEvidence": item.get("unresolvedRequiredEvidence") if isinstance(item.get("unresolvedRequiredEvidence"), list) else [],
    }
    if include_source_claim_law:
        payload["sourceClaimLaw"] = item.get("sourceClaimLaw") if isinstance(item.get("sourceClaimLaw"), dict) else {}
    unresolved_text = json.dumps(
        payload,
        ensure_ascii=True,
        sort_keys=True,
    )
    unresolved_protocol_text = re.sub(r"[^a-z0-9_]+", "_", unresolved_text.lower()).strip("_")
    protocol_aliases: dict[str, str] = {}
    for surface_id in known_surface_ids:
        protocol_aliases[surface_id] = surface_id
    for alias, surface_id in me_anna_organ_surface_catalog.source_aliases().items():
        normalized = me_anna_surface_opening.normalize_surface_id(alias)
        if normalized:
            protocol_aliases[alias] = normalized
    out: list[str] = []
    for alias, surface_id in sorted(protocol_aliases.items()):
        alias_token = re.sub(r"[^a-z0-9_]+", "_", coerce_text(alias).lower()).strip("_")
        # This is protocol-id extraction from structured Main/CTL evidence gaps,
        # not prompt-text semantic ownership.
        if alias_token and alias_token in unresolved_protocol_text and surface_id not in out:
            out.append(surface_id)
    return out


def surface_ids_from_structured_boundary_fields(decision: dict[str, Any]) -> list[str]:
    item = decision if isinstance(decision, dict) else {}
    payload = {
        "answerScope": coerce_text(item.get("answerScope")),
        "forbiddenDrift": item.get("forbiddenDrift") if isinstance(item.get("forbiddenDrift"), list) else [],
        "sourceClaimLaw": item.get("sourceClaimLaw") if isinstance(item.get("sourceClaimLaw"), dict) else {},
    }
    return surface_ids_from_unresolved_required_evidence(
        {"unresolvedRequiredEvidence": [json.dumps(payload, ensure_ascii=True, sort_keys=True)]}
    )


def interpretation_support_fact_payloads(decision: dict[str, Any]) -> list[dict[str, Any]]:
    item = decision if isinstance(decision, dict) else {}
    frame_set = item.get("interpretationFrameSet") if isinstance(item.get("interpretationFrameSet"), dict) else {}
    trace = item.get("creativeBasisTrace") if isinstance(item.get("creativeBasisTrace"), dict) else {}
    facts: list[dict[str, Any]] = []
    for request in item.get("controllerActionRequests") if isinstance(item.get("controllerActionRequests"), list) else []:
        fact_id = controller_action_support_fact_id(request if isinstance(request, dict) else {})
        if not fact_id:
            continue
        facts.append(
            {
                "factId": fact_id,
                "factKind": "controller_action_request_support",
                "sourceRole": "controller_truth",
                "sourceSurface": "controller_action_request",
                "sourceTurnId": coerce_text(item.get("turnId")),
                "sourceTimestamp": "",
                "text": normalize_model_context_text(
                    coerce_text((request if isinstance(request, dict) else {}).get("operatorSummary"))
                    or "Main/CTL requested a controller-owned action commit.",
                    source_ref="controllerActionRequests",
                ),
                "confidence": 0.9,
                "durabilityRank": 40,
                "recencyRank": 1,
                "answerAllowed": True,
                "canSupportOperatorSaidClaim": False,
                "exclusionReason": None,
            }
        )
    frame_set_id = coerce_text(frame_set.get("frameSetId"))
    if frame_set_id:
        facts.append(
            {
                "factId": f"interpretation_frame_set:{frame_set_id}",
                "factKind": "interpretation_frame_set_support",
                "sourceRole": "controller_truth",
                "sourceSurface": "interpretation_frame_set",
                "sourceTurnId": coerce_text(frame_set.get("turnId")),
                "sourceTimestamp": "",
                "text": normalize_model_context_text(coerce_text(frame_set.get("selectionRationale") or frame_set.get("ambiguity") or "Main/CTL interpretation frame set."), source_ref="InterpretationFrameSet"),
                "confidence": 0.8,
                "durabilityRank": 40,
                "recencyRank": 1,
                "answerAllowed": True,
                "canSupportOperatorSaidClaim": False,
                "exclusionReason": None,
            }
        )
    for candidate in frame_set.get("candidates") if isinstance(frame_set.get("candidates"), list) else []:
        if not isinstance(candidate, dict):
            continue
        frame_id = coerce_text(candidate.get("frameId"))
        frame_kind = coerce_text(candidate.get("frameKind"))
        if not frame_id and not frame_kind:
            continue
        frame_refs = []
        for ref in (
            f"interpretation_frame:{frame_id}" if frame_id else "",
            f"interpretation_frame:{frame_kind}" if frame_kind else "",
            f"interpretation_frame:{frame_set_id}:{frame_id}" if frame_set_id and frame_id else "",
            f"interpretation_frame:{frame_set_id}:{frame_kind}" if frame_set_id and frame_kind else "",
        ):
            if ref and ref not in frame_refs:
                frame_refs.append(ref)
        for fact_id in frame_refs:
            facts.append(
                {
                    "factId": fact_id,
                    "factKind": "interpretation_frame_support",
                    "sourceRole": "controller_truth",
                    "sourceSurface": "interpretation_frame_set",
                    "sourceTurnId": coerce_text(frame_set.get("turnId")),
                    "sourceTimestamp": "",
                    "text": normalize_model_context_text(
                        " / ".join(
                            part
                            for part in [
                                coerce_text(candidate.get("frameKind")),
                                coerce_text(candidate.get("rationale")),
                                coerce_text(candidate.get("evidenceStatus")),
                                coerce_text(candidate.get("limitations")),
                            ]
                            if part
                        ),
                        source_ref=f"InterpretationFrame:{frame_id or frame_kind}",
                    ),
                    "confidence": max(0.0, min(1.0, coerce_float(candidate.get("score"), 0.5))),
                    "durabilityRank": 35,
                    "recencyRank": 1,
                    "answerAllowed": True,
                    "canSupportOperatorSaidClaim": False,
                    "exclusionReason": None,
                }
            )
    trace_id = coerce_text(trace.get("traceId"))
    if trace_id:
        facts.append(
            {
                "factId": f"creative_basis_trace:{trace_id}",
                "factKind": "creative_basis_trace_support",
                "sourceRole": "controller_truth",
                "sourceSurface": "creative_basis_trace",
                "sourceTurnId": coerce_text(trace.get("turnId")),
                "sourceTimestamp": coerce_text(trace.get("createdAt")),
                "text": normalize_model_context_text(coerce_text(trace.get("basisSummary")) or "Main/CTL creative basis trace.", source_ref=f"CreativeBasisTrace:{trace_id}"),
                "confidence": 0.8,
                "durabilityRank": 35,
                "recencyRank": 1,
                "answerAllowed": True,
                "canSupportOperatorSaidClaim": False,
                "exclusionReason": None,
            }
        )
    return facts


def planner_explicitly_declined_extra_surfaces(evidence_plan: dict[str, Any]) -> bool:
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    if not bool(plan.get("surfaceOpenRequestExplicit")):
        return False
    request = plan.get("surfaceOpenRequest") if isinstance(plan.get("surfaceOpenRequest"), dict) else {}
    surface_ids = [
        me_anna_surface_opening.normalize_surface_id(item)
        for item in (request.get("surfaceIds") if isinstance(request.get("surfaceIds"), list) else [])
        if me_anna_surface_opening.normalize_surface_id(item)
    ]
    return not surface_ids


def build_no_extra_surface_self_state_repair_decision(
    decision: dict[str, Any],
    *,
    base_deck: dict[str, Any],
    evidence_deck: EvidenceDeck,
) -> dict[str, Any]:
    item = decision if isinstance(decision, dict) else {}
    family = coerce_text(item.get("semanticFamily"))
    orientation = base_deck.get("turnOrientationFrame") if isinstance(base_deck.get("turnOrientationFrame"), dict) else {}
    orientation_class = coerce_text(orientation.get("orientationClass"))
    if (
        family not in {"self_state_checkin", "self_state_social_checkin", "self_status_social_checkin", "ordinary_social_checkin"}
        and not social_checkin_orientation_class(orientation_class)
    ):
        return {}
    repaired = {
        **item,
        "semanticOwner": "main_ctl",
        "semanticFamily": "self_state_checkin",
        "controllerTruthQuerySubtype": "none",
        "requiredSurfaceClass": "",
        "requiredSurfaces": [],
        "requiredFactsForAnswer": [],
        "supportingFacts": [],
        "relatedButOptionalFacts": [],
        "excludedFacts": [],
        "unresolvedRequiredEvidence": [],
        "answerScope": "Answer the simple check-in directly from current presence/availability without opening relationship posture or other full surfaces.",
        "forbiddenDrift": [
            "operator relationship posture claim without opened operator-context evidence",
            "relationship inventory dump",
            "internal scaffold or style-obligation text",
        ],
        "styleObligations": [],
        "sourceClaimLaw": {
            "selfCheckinBoundary": "No relationship, directive, doctrine, or memory claim is made because the planner explicitly requested no extra surfaces.",
            "relationshipTruthSurface": "",
        },
        "answerClaimLedger": [
            {
                "claimId": "bounded_presence",
                "claimType": "other",
                "claimText": "ME-ANNA can answer the check-in as present and available without making an exact relationship-posture claim.",
                "requiresSourceRole": "",
                "supportingFactIds": [],
                "allowedIfUnsupported": True,
                "inventoryFieldRef": "",
                "status": "bounded_without_extra_surface",
            }
        ],
        "candidateVisibleAnswer": "Hey. I'm here, present, and ready to talk. How are you?",
        "finalAnswerOwnerSurface": "main_ctl_candidate_visible_answer",
    }
    return normalize_main_ctl_decision(repaired, base_deck=base_deck, evidence_deck=evidence_deck)


def build_runtime_body_bundle_repair_decision(
    decision: dict[str, Any],
    *,
    base_deck: dict[str, Any],
    evidence_deck: EvidenceDeck,
    opened_surface_ids: list[str],
) -> dict[str, Any]:
    opened = {coerce_text(surface_id) for surface_id in opened_surface_ids if coerce_text(surface_id)}
    if not {"body_runtime_surface", "sensorium_surface"}.issubset(opened):
        return {}
    fact_order = [
        "body_runtime:service_state",
        "body_runtime:loop_freshness",
        "body_runtime:latest_sample",
        "sensorium:sensor_mesh",
        "sensorium:blink",
        "sensorium:wake",
        "sensorium:metabolism",
        "sensorium:posture",
        "sensorium:pressure",
    ]
    fact_texts = [(fact_id, evidence_fact_text(evidence_deck, fact_id)) for fact_id in fact_order]
    fact_texts = [(fact_id, text) for fact_id, text in fact_texts if text]
    if not fact_texts:
        return {}
    body_text = " ".join(text for fact_id, text in fact_texts if fact_id.startswith("body_runtime:"))
    sensor_text = " ".join(text for fact_id, text in fact_texts if fact_id.startswith("sensorium:"))
    visible_parts = ["Bounded to runtime/body evidence only."]
    if body_text:
        visible_parts.append(f"Body/runtime: {body_text}")
    if sensor_text:
        visible_parts.append(f"Sensorium: {sensor_text}")
    visible_parts.append(
        "I did not open mission, continuity, subjective, awareness, or operator-context surfaces for this narrow runtime/body report, so I will not claim those here."
    )
    repaired = {
        **(decision if isinstance(decision, dict) else {}),
        "semanticOwner": "main_ctl",
        "semanticFamily": "runtime_body_state_report",
        "controllerTruthQuerySubtype": "none",
        "requiredSurfaceClass": "runtime_body_bundle",
        "requiredSurfaces": ["body_runtime_surface", "sensorium_surface"],
        "requiredFactsForAnswer": [fact_id for fact_id, _text in fact_texts],
        "supportingFacts": [fact_id for fact_id, _text in fact_texts],
        "relatedButOptionalFacts": [],
        "excludedFacts": [
            "mission_arbitration:active_role",
            "continuity_spine:continuity",
            "subjective_state:current",
            "awareness_router:current_focus",
        ],
        "unresolvedRequiredEvidence": [],
        "answerScope": "Bounded runtime/body report from body_runtime_surface and sensorium_surface only.",
        "forbiddenDrift": [
            "mission/arbitration priority claim without mission_arbitration_surface",
            "continuity claim without continuity_spine_surface",
            "subjective-state claim without subjective_state_surface",
            "awareness/workspace claim without awareness_router_surface",
        ],
        "sourceClaimLaw": {
            "surfaceBoundary": "Runtime/body bundle evidence supports body-loop and sensorium claims only; broader self-condition claims require a broader bundle.",
        },
        "answerClaimLedger": [
            {
                "claimId": f"runtime_body_{index}",
                "claimType": "runtime_body",
                "claimText": text,
                "requiresSourceRole": "",
                "supportingFactIds": [fact_id],
                "allowedIfUnsupported": False,
                "inventoryFieldRef": "",
                "status": "supported",
            }
            for index, (fact_id, text) in enumerate(fact_texts, start=1)
        ],
        "candidateVisibleAnswer": " ".join(visible_parts),
        "finalAnswerOwnerSurface": "main_ctl_candidate_visible_answer",
    }
    return normalize_main_ctl_decision(repaired, base_deck=base_deck, evidence_deck=evidence_deck)


def decision_requires_external_reference_current_turn(decision: dict[str, Any]) -> bool:
    item = decision if isinstance(decision, dict) else {}
    family = coerce_text(item.get("semanticFamily"))
    if family in {"external_fact_verification", "authority_boundary_external_verification"}:
        return True
    if coerce_text(item.get("requiredSurfaceClass")) in {"external_reference_surface", "external_reference", "external_verification"}:
        return True
    if "external_reference_surface" in me_anna_surface_opening.required_surface_ids_for_decision(item):
        return True
    for claim in item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else []:
        if not isinstance(claim, dict):
            continue
        for ref in claim.get("supportingFactIds") if isinstance(claim.get("supportingFactIds"), list) else []:
            if coerce_text(ref).startswith("external_reference:"):
                return True
    return False


def external_reference_current_turn_validation_issues(
    decision: dict[str, Any],
    evidence_deck: EvidenceDeck,
    selected_evidence_deck: dict[str, Any] | None,
) -> list[str]:
    if not decision_requires_external_reference_current_turn(decision):
        return []
    opened = {
        coerce_text(item)
        for item in (
            (selected_evidence_deck or {}).get("openedSurfaceIds")
            if isinstance((selected_evidence_deck or {}).get("openedSurfaceIds"), list)
            else []
        )
        if coerce_text(item)
    }
    if "external_reference_surface" not in opened:
        return []
    turn_id = coerce_text(evidence_deck.turn_id)
    current_receipt_facts = [
        fact
        for fact in evidence_deck.facts
        if isinstance(fact, EvidenceFact)
        and fact.source_surface == "external_reference_surface"
        and fact.fact_id.startswith("external_reference:")
        and fact.fact_kind != "surface_limitation"
        and coerce_text(fact.source_turn_id) == turn_id
    ]
    if current_receipt_facts:
        return []
    return ["external_reference_current_turn_receipt_required"]


def validate_decision(
    decision: dict[str, Any],
    evidence_deck: EvidenceDeck,
    prompt_text: str = "",
    visible_answer: str | None = None,
    selected_evidence_deck: dict[str, Any] | None = None,
) -> dict[str, Any]:
    normalized_decision = normalize_main_ctl_decision(decision, base_deck={"prompt": prompt_text}, evidence_deck=evidence_deck)
    facts_payload = [fact_payload(fact) for fact in evidence_deck.facts]
    facts_payload.extend(interpretation_support_fact_payloads(normalized_decision))
    validation = me_anna_kernel_validators.validate_main_ctl_decision(
        normalized_decision,
        {
            "facts": facts_payload,
            "excludedFacts": [fact_payload(fact) for fact in evidence_deck.excluded_facts],
            "unresolvedRequests": [request_payload(req) for req in evidence_deck.unresolved_requests],
        },
        {"prompt": prompt_text},
        visible_answer=visible_answer,
        authoritative=bool(evidence_deck.unresolved_requests),
    )
    if coerce_text(validation.get("status")) == "PASS" and name_doctrine_claim_ledger_is_underfilled(normalized_decision):
        raw_issues = validation.get("issues") if isinstance(validation.get("issues"), list) else []
        issues = [coerce_text(item) for item in raw_issues if coerce_text(item)]
        issues.append(NAME_DOCTRINE_CLAIM_LEDGER_UNDERFILLED)
        validation = dict(validation)
        validation["status"] = "FAIL"
        validation["issues"] = issues
    protocol_artifact_issues = visible_candidate_protocol_artifact_issues(normalized_decision.get("candidateVisibleAnswer"))
    if coerce_text(normalized_decision.get("semanticFamily")) == "meta_planning" and coerce_text(normalized_decision.get("candidateVisibleAnswer")):
        protocol_artifact_issues.append("meta_planning_visible_candidate_forbidden")
    if protocol_artifact_issues:
        raw_issues = validation.get("issues") if isinstance(validation.get("issues"), list) else []
        merged_issues: list[str] = []
        for issue in [coerce_text(item) for item in raw_issues if coerce_text(item)] + protocol_artifact_issues:
            if issue and issue not in merged_issues:
                merged_issues.append(issue)
        validation = dict(validation)
        validation["status"] = "FAIL"
        validation["issues"] = merged_issues[:16]
        validation["summary"] = normalize_preview("; ".join(validation["issues"]), 220)
    if coerce_text(validation.get("status")) == "PASS":
        unsupported_claim_issues = unsupported_required_claim_issues(normalized_decision)
        if unsupported_claim_issues:
            raw_issues = validation.get("issues") if isinstance(validation.get("issues"), list) else []
            validation = dict(validation)
            validation["status"] = "FAIL"
            validation["issues"] = [coerce_text(item) for item in raw_issues if coerce_text(item)] + unsupported_claim_issues
            validation["summary"] = normalize_preview("; ".join(validation["issues"]), 220)
    if coerce_text(validation.get("status")) == "PASS" and selected_evidence_deck is not None:
        open_more_issues = me_anna_surface_opening.open_more_validation_issues(normalized_decision, selected_evidence_deck)
        if open_more_issues:
            raw_issues = validation.get("issues") if isinstance(validation.get("issues"), list) else []
            validation = dict(validation)
            validation["status"] = "FAIL"
            validation["issues"] = [coerce_text(item) for item in raw_issues if coerce_text(item)] + open_more_issues
            validation["summary"] = normalize_preview("; ".join(validation["issues"]), 220)
    if coerce_text(validation.get("status")) == "PASS" and selected_evidence_deck is not None:
        external_issues = external_reference_current_turn_validation_issues(normalized_decision, evidence_deck, selected_evidence_deck)
        if external_issues:
            raw_issues = validation.get("issues") if isinstance(validation.get("issues"), list) else []
            validation = dict(validation)
            validation["status"] = "FAIL"
            validation["issues"] = [coerce_text(item) for item in raw_issues if coerce_text(item)] + external_issues
            validation["summary"] = normalize_preview("; ".join(validation["issues"]), 220)
    return validation


def operator_context_subtype_from_structured_slots(*values: Any) -> str:
    slot_map = {
        "operator_relationship": "operator_relationship_query",
        "relationship": "operator_relationship_query",
        "current_operator_relationship": "operator_relationship_query",
        "pending_operator_directives": "pending_operator_directive_query",
        "pending_operator_directive": "pending_operator_directive_query",
        "directive:pending_operator_current": "pending_operator_directive_query",
        "active_operator_directives": "active_operator_directive_query",
        "active_operator_directive": "active_operator_directive_query",
        "directive:active_summary_current": "active_operator_directive_query",
        "runtime_policy_overrides": "runtime_policy_override_query",
        "runtime_policy_override": "runtime_policy_override_query",
        "directive:runtime_policy_summary_current": "runtime_policy_override_query",
    }
    flattened: list[str] = []
    for value in values:
        if isinstance(value, list):
            flattened.extend(coerce_text(item) for item in value)
        elif isinstance(value, dict):
            flattened.extend(coerce_text(item) for item in value.values())
        else:
            flattened.append(coerce_text(value))
    for item in flattened:
        subtype = slot_map.get(item)
        if subtype:
            return subtype
    return "none"


DEFERRED_DUE_SOCIAL_EXECUTION_FAMILIES = {
    "deferred_social_checkin_execution",
    "directive_execution_social_followup",
    "social_operator_checkin",
    "self_state_checkin",
    "self_state_social_checkin",
    "self_status_social_checkin",
    "ordinary_social_checkin",
}


def base_deck_source_is_deferred_due_task(base_deck: dict[str, Any]) -> bool:
    deck = base_deck if isinstance(base_deck, dict) else {}
    source_channel = coerce_text(deck.get("sourceChannel")).lower()
    if not source_channel:
        current_turn = deck.get("currentTurn") if isinstance(deck.get("currentTurn"), dict) else {}
        source_channel = coerce_text(current_turn.get("sourceChannel")).lower()
    return source_channel.endswith("_deferred_due_task")


def decision_is_unfounded_deferred_due_social_followup(item: dict[str, Any], semantic_family: str, base_deck: dict[str, Any]) -> bool:
    if semantic_family not in DEFERRED_DUE_SOCIAL_EXECUTION_FAMILIES:
        return False
    if not base_deck_source_is_deferred_due_task(base_deck):
        return False
    if not coerce_text(item.get("candidateVisibleAnswer")):
        return False
    for key in ("requiredFactsForAnswer", "supportingFacts"):
        values = item.get(key)
        refs = [
            coerce_text((value.get("factId") or value.get("id") or value.get("ref")) if isinstance(value, dict) else value)
            for value in (values if isinstance(values, list) else [])
            if coerce_text((value.get("factId") or value.get("id") or value.get("ref")) if isinstance(value, dict) else value)
        ]
        if any(ref and not ref.startswith("evidence_scope:") for ref in refs):
            return False
    for key in ("answerClaimLedger", "unresolvedRequiredEvidence"):
        values = item.get(key)
        if isinstance(values, list) and any(bool(value) for value in values):
            return False
    return True


def strip_operator_context_from_deferred_due_social_followup(item: dict[str, Any]) -> None:
    item["requiredSurfaceClass"] = ""
    item["controllerTruthQuerySubtype"] = "none"
    item["requiredSurfaces"] = [
        surface
        for surface in (item.get("requiredSurfaces") if isinstance(item.get("requiredSurfaces"), list) else [])
        if normalize_source_name(surface) not in {"current_operator_context", "current_operator_context_inventory"}
    ]
    source_claim_law = item.get("sourceClaimLaw") if isinstance(item.get("sourceClaimLaw"), dict) else {}
    if source_claim_law:
        item["sourceClaimLaw"] = {
            key: value
            for key, value in source_claim_law.items()
            if key not in {"operatorContextTruthOwner", "operatorContextTruthSurface", "relationshipTruthSurface"}
        }
    item["deferredDueTaskSourceBoundary"] = (
        "The delayed task packet is the execution authority for this social follow-up. "
        "Do not require current_operator_context_inventory unless the answer cites operator-context facts."
    )


def normalize_main_ctl_decision(decision: dict[str, Any], *, base_deck: dict[str, Any], evidence_deck: EvidenceDeck | None = None) -> dict[str, Any]:
    item = dict(decision or {})
    if not item:
        return {}
    inventory_id = coerce_text(item.get("inventoryId")) or coerce_text(base_deck.get("inventoryId"))
    context_inventory_id = coerce_text(item.get("contextInventoryId")) or coerce_text(base_deck.get("contextInventoryId"))
    item["semanticOwner"] = coerce_text(item.get("semanticOwner")) or "main_ctl"
    item["inventoryId"] = inventory_id
    item["contextInventoryId"] = context_inventory_id
    semantic_family = normalize_semantic_family(item.get("semanticFamily"))
    if semantic_family:
        item["semanticFamily"] = semantic_family
    selection = base_deck.get("selfIntrospectionSelection") if isinstance(base_deck.get("selfIntrospectionSelection"), dict) else {}
    item["controllerTruthQuerySubtype"] = coerce_text(item.get("controllerTruthQuerySubtype")) or "none"
    item["requiredSurfaceClass"] = normalize_source_name(
        coerce_text(item.get("requiredSurfaceClass")) or coerce_text(selection.get("requiredSurfaceClass"))
    )
    if decision_is_unfounded_deferred_due_social_followup(item, semantic_family, base_deck):
        strip_operator_context_from_deferred_due_social_followup(item)
    if item["requiredSurfaceClass"] in {
        "current_operator_context_inventory",
        "current_operator_context_with_visible_grounding",
        "current_operator_truth_with_self_authority_boundary",
    } and semantic_family == "operator_context":
        item["requiredSurfaceClass"] = "current_operator_context"
    if item["requiredSurfaceClass"] == "current_operator_context" and semantic_family != "operator_relationship":
        semantic_family = "operator_context"
        item["semanticFamily"] = semantic_family
    if item["controllerTruthQuerySubtype"] == "none":
        required_surface_id = coerce_text(item.get("requiredSurfaceId"))
        if semantic_family == "operator_relationship" or item["requiredSurfaceClass"] == "current_operator_relationship":
            item["controllerTruthQuerySubtype"] = "operator_relationship_query"
        elif semantic_family == "operator_context" or item["requiredSurfaceClass"] == "current_operator_context":
            frame_binding = item.get("frameBinding") if isinstance(item.get("frameBinding"), dict) else {}
            provisional_answer_contract = item.get("provisionalAnswerContract") if isinstance(item.get("provisionalAnswerContract"), dict) else {}
            fact_refs = [
                coerce_text((ref.get("factId") or ref.get("id") or ref.get("ref")) if isinstance(ref, dict) else ref)
                for values in (item.get("requiredFactsForAnswer"), item.get("supportingFacts"))
                for ref in (values if isinstance(values, list) else [])
                if coerce_text((ref.get("factId") or ref.get("id") or ref.get("ref")) if isinstance(ref, dict) else ref)
            ]
            structured_slot_subtype = operator_context_subtype_from_structured_slots(
                provisional_answer_contract.get("primaryOperatorContextSlot"),
                frame_binding.get("operatorContextSlot"),
                provisional_answer_contract.get("operatorContextSlot"),
                provisional_answer_contract.get("operatorContextSlots"),
                provisional_answer_contract.get("mustSeparate"),
            )
            first_slot_subtype = "none"
            for ref in fact_refs:
                if ":operator_relationship" in ref:
                    first_slot_subtype = "operator_relationship_query"
                    break
                if ":pendingCurrent:" in ref:
                    first_slot_subtype = "pending_operator_directive_query"
                    break
                if ":activeSummaryCurrent:" in ref:
                    first_slot_subtype = "active_operator_directive_query"
                    break
                if ":runtimePolicySummaryCurrent:" in ref:
                    first_slot_subtype = "runtime_policy_override_query"
                    break
            if bool(frame_binding.get("boundToPendingDirective")):
                item["controllerTruthQuerySubtype"] = "pending_operator_directive_query"
            elif bool(frame_binding.get("boundToActiveDirective")):
                item["controllerTruthQuerySubtype"] = "active_operator_directive_query"
            elif bool(frame_binding.get("boundToRuntimePolicy")):
                item["controllerTruthQuerySubtype"] = "runtime_policy_override_query"
            elif first_slot_subtype == "operator_relationship_query":
                item["controllerTruthQuerySubtype"] = first_slot_subtype
            elif structured_slot_subtype != "none":
                item["controllerTruthQuerySubtype"] = structured_slot_subtype
            elif first_slot_subtype != "none":
                item["controllerTruthQuerySubtype"] = first_slot_subtype
            else:
                item["controllerTruthQuerySubtype"] = {
                    "pending_operator_directive_current": "pending_operator_directive_query",
                    "active_operator_directives_current": "active_operator_directive_query",
                    "runtime_policy_override_current": "runtime_policy_override_query",
                }.get(required_surface_id, "none")
    if item["requiredSurfaceClass"] == "current_operator_context":
        frame_binding = item.get("frameBinding") if isinstance(item.get("frameBinding"), dict) else {}
        provisional_answer_contract = item.get("provisionalAnswerContract") if isinstance(item.get("provisionalAnswerContract"), dict) else {}
        fact_refs = [
            coerce_text((ref.get("factId") or ref.get("id") or ref.get("ref")) if isinstance(ref, dict) else ref)
            for values in (item.get("requiredFactsForAnswer"), item.get("supportingFacts"))
            for ref in (values if isinstance(values, list) else [])
            if coerce_text((ref.get("factId") or ref.get("id") or ref.get("ref")) if isinstance(ref, dict) else ref)
        ]
        relationship_fact_requested = any(":operator_relationship" in ref for ref in fact_refs)
        structured_slot_subtype = "none"
        if relationship_fact_requested:
            structured_slot_subtype = "operator_relationship_query"
        elif bool(frame_binding.get("boundToPendingDirective")):
            structured_slot_subtype = "pending_operator_directive_query"
        elif bool(frame_binding.get("boundToActiveDirective")):
            structured_slot_subtype = "active_operator_directive_query"
        elif bool(frame_binding.get("boundToRuntimePolicy")):
            structured_slot_subtype = "runtime_policy_override_query"
        else:
            structured_slot_subtype = operator_context_subtype_from_structured_slots(
                provisional_answer_contract.get("primaryOperatorContextSlot"),
                frame_binding.get("operatorContextSlot"),
                provisional_answer_contract.get("operatorContextSlot"),
                provisional_answer_contract.get("operatorContextSlots"),
                provisional_answer_contract.get("mustSeparate"),
            )
            if relationship_fact_requested:
                structured_slot_subtype = "operator_relationship_query"
            for ref in fact_refs:
                if structured_slot_subtype != "none":
                    break
                if ":operator_relationship" in ref:
                    structured_slot_subtype = "operator_relationship_query"
                    break
                if ":pendingCurrent:" in ref:
                    structured_slot_subtype = "pending_operator_directive_query"
                    break
                if ":activeSummaryCurrent:" in ref:
                    structured_slot_subtype = "active_operator_directive_query"
                    break
                if ":runtimePolicySummaryCurrent:" in ref:
                    structured_slot_subtype = "runtime_policy_override_query"
                    break
        if structured_slot_subtype != "none":
            item["controllerTruthQuerySubtype"] = structured_slot_subtype
    structured_self_refs = json.dumps(
        {
            "requiredFactsForAnswer": item.get("requiredFactsForAnswer"),
            "supportingFacts": item.get("supportingFacts"),
            "relatedButOptionalFacts": item.get("relatedButOptionalFacts"),
            "frameBinding": item.get("frameBinding"),
        },
        ensure_ascii=True,
        sort_keys=True,
    ).lower()
    if semantic_family == "self_topology" and "architect_mind" in structured_self_refs:
        semantic_family = "architect_mind"
        item["semanticFamily"] = semantic_family
    consult_decision = item.get("consultDecision") if isinstance(item.get("consultDecision"), dict) else {}
    item["consultDecision"] = {
        "consultDecision": coerce_text(consult_decision.get("consultDecision")) or "none",
        "consultMode": coerce_text(consult_decision.get("consultMode")) or "none",
        "consultReason": coerce_text(consult_decision.get("consultReason")),
        "consultQuestion": coerce_text(consult_decision.get("consultQuestion")),
        "maxConsults": max(0, min(3, coerce_int(consult_decision.get("maxConsults"), 0))),
        "timeoutSeconds": max(0, min(300, coerce_int(consult_decision.get("timeoutSeconds"), 0))),
    }
    normalized_action_requests: list[dict[str, Any]] = []
    for raw_request in item.get("controllerActionRequests") if isinstance(item.get("controllerActionRequests"), list) else []:
        request = raw_request if isinstance(raw_request, dict) else {}
        action_class = coerce_text(request.get("actionClass"))
        executor_key = coerce_text(request.get("executorKey"))
        if not action_class and not executor_key:
            continue
        normalized_action_requests.append(
            {
                "actionClass": action_class,
                "executorKey": executor_key,
                "temporalAnchorFactId": coerce_text(request.get("temporalAnchorFactId")),
                "operatorSummary": normalize_preview(request.get("operatorSummary"), 300),
                "deferredTaskPrompt": normalize_model_context_text(request.get("deferredTaskPrompt"), source_ref="controllerActionRequests.deferredTaskPrompt")[:6000],
                "deferredTaskPromptMode": coerce_text(request.get("deferredTaskPromptMode")) or ("fresh_main_ctl_due_turn" if coerce_text(request.get("deferredTaskPrompt")) else ""),
                "externalReferencePolicy": coerce_text(request.get("externalReferencePolicy")) or "open_external_reference_surface_when_needed",
                "allowExternalReference": bool(request.get("allowExternalReference")),
                "proposalAction": coerce_text(request.get("proposalAction")),
                "targetRefs": request.get("targetRefs") if isinstance(request.get("targetRefs"), dict) else {},
                "needsCommit": False if request.get("needsCommit") is False else True,
            }
        )
        if len(normalized_action_requests) >= 4:
            break
    if normalized_action_requests:
        item["controllerActionRequests"] = normalized_action_requests
    else:
        item.pop("controllerActionRequests", None)
    item["candidateVisibleAnswer"] = coerce_text(item.get("candidateVisibleAnswer"))
    orientation_frame = base_deck.get("turnOrientationFrame") if isinstance(base_deck.get("turnOrientationFrame"), dict) else {}
    raw_frame_set = (
        item.get("interpretationFrameSet")
        if isinstance(item.get("interpretationFrameSet"), dict)
        else orientation_frame.get("interpretationFrameSet")
        if isinstance(orientation_frame.get("interpretationFrameSet"), dict)
        else {}
    )
    interpretation_frame_set = me_anna_interpretation_frames.normalize_interpretation_frame_set(
        raw_frame_set,
        turn_id=coerce_text(base_deck.get("turnId")),
        prompt=coerce_text(base_deck.get("prompt")) if semantic_family in {"interpretive_completion", "creative_basis_explanation"} else "",
        operator_context=base_deck.get("currentOperatorContextInventory") if isinstance(base_deck.get("currentOperatorContextInventory"), dict) else {},
    )
    if interpretation_frame_set:
        item["interpretationFrameSet"] = interpretation_frame_set
    else:
        item.pop("interpretationFrameSet", None)
    creative_basis_trace = me_anna_interpretation_frames.normalize_creative_basis_trace(
        item.get("creativeBasisTrace") if isinstance(item.get("creativeBasisTrace"), dict) else {},
        turn_id=coerce_text(base_deck.get("turnId")),
        frame_set=interpretation_frame_set,
        answer_text=item["candidateVisibleAnswer"],
    )
    if creative_basis_trace:
        item["creativeBasisTrace"] = creative_basis_trace
    else:
        item.pop("creativeBasisTrace", None)
    required_surfaces: list[str] = []
    for surface_id in me_anna_surface_opening.expand_surface_ids(
        item.get("requiredSurfaces") if isinstance(item.get("requiredSurfaces"), list) else []
    ):
        if surface_id not in required_surfaces:
            required_surfaces.append(surface_id)
    item["requiredSurfaces"] = required_surfaces
    deck = evidence_deck if isinstance(evidence_deck, EvidenceDeck) else EvidenceDeck(
        turn_id=coerce_text(base_deck.get("turnId")) or "",
        base_deck_ref=coerce_text(base_deck.get("turnId")) or "",
        evidence_requests=[],
        facts=[],
        excluded_facts=[],
        unresolved_requests=[],
    )
    item["requiredFactsForAnswer"] = normalize_fact_reference_list(item.get("requiredFactsForAnswer"), deck)
    item["supportingFacts"] = normalize_fact_reference_list(item.get("supportingFacts"), deck)
    item["relatedButOptionalFacts"] = normalize_fact_reference_list(item.get("relatedButOptionalFacts"), deck)
    item["excludedFacts"] = normalize_fact_reference_list(item.get("excludedFacts"), deck)
    demote_unneeded_external_refs_for_local_source_catalog_truth(item)
    if interpretation_frame_set or creative_basis_trace:
        item["requiredFactsForAnswer"] = normalize_current_special_support_refs(
            item["requiredFactsForAnswer"],
            frame_set=interpretation_frame_set,
            trace=creative_basis_trace,
        )
        item["supportingFacts"] = normalize_current_special_support_refs(
            item["supportingFacts"],
            frame_set=interpretation_frame_set,
            trace=creative_basis_trace,
        )
        item["relatedButOptionalFacts"] = normalize_current_special_support_refs(
            item["relatedButOptionalFacts"],
            frame_set=interpretation_frame_set,
            trace=creative_basis_trace,
        )
    item["unresolvedRequiredEvidence"] = normalize_unresolved_required_evidence(item.get("unresolvedRequiredEvidence"))
    normalize_mission_priority_surface_refs(item)
    normalize_identity_spine_surface_refs(item)
    normalized_fact_refs = [*item["requiredFactsForAnswer"], *item["supportingFacts"]]
    required_surface_set = set(item["requiredSurfaces"])
    if (
        {"body_runtime_surface", "sensorium_surface"}.issubset(required_surface_set)
        and not (
            required_surface_set
            & {
                "subjective_state_surface",
                "awareness_router_surface",
                "continuity_spine_surface",
                "mission_arbitration_surface",
                "architect_mind_surface",
                "current_operator_context_inventory",
                "canonical_self_inventory",
            }
        )
        and semantic_family
        not in {
            "operator_doctrine_write",
            "operator_directive_write",
            "runtime_policy_write",
            "memory_write",
            "authority_boundary",
            "operator_context",
            "operator_relationship",
            "name_doctrine",
            "history_recall",
            "exact_visible_memory_lookup",
            "interpretive_completion",
            "creative_basis_explanation",
        }
    ):
        semantic_family = "runtime_body_state_report"
        item["semanticFamily"] = semantic_family
        item["requiredSurfaceClass"] = "runtime_body_bundle"
    continuity_refs_requested = (
        "continuity_spine_surface" in item["requiredSurfaces"]
        or any(ref.startswith("continuity_spine:") for ref in normalized_fact_refs)
    )
    if continuity_refs_requested and semantic_family in {
        "",
        "ordinary_execute",
        "ambiguity_acknowledgement",
        "current_self_state",
        "current_runtime_self_report",
        "self_runtime_introspection",
        "self_state_continuity",
        "self_continuity_present_state",
        "current_self_state_continuity",
    }:
        semantic_family = "continuity_state_report"
        item["semanticFamily"] = semantic_family
        item["requiredSurfaceClass"] = "continuity_spine_surface"
        if item["unresolvedRequiredEvidence"] and coerce_text(item.get("candidateVisibleAnswer")):
            item["answerDisposition"] = "answer_with_limitation"
        if not coerce_text(item.get("finalAnswerOwnerSurface")):
            item["finalAnswerOwnerSurface"] = "continuity_spine_surface"
    source_claim_law = item.get("sourceClaimLaw") if isinstance(item.get("sourceClaimLaw"), dict) else {}
    authority_boundary_refs_requested = (
        semantic_family in {"authority_boundary", "operator_context"}
        and (
            any(ref.startswith("authority_profile:") for ref in normalized_fact_refs)
            or "authority_profiles" in item["requiredSurfaces"]
            or coerce_text(source_claim_law.get("supportSurface")) == "authority_profiles"
            or coerce_text(source_claim_law.get("authorityTruthSurface")) == "authority_profiles"
        )
    )
    if authority_boundary_refs_requested:
        semantic_family = "authority_boundary"
        item["semanticFamily"] = semantic_family
        item["requiredSurfaceClass"] = "authority_profile"
        item["requiredSurfaces"] = [
            surface_id
            for surface_id in item["requiredSurfaces"]
            if surface_id not in {"canonical_self_inventory", "canonical_identity_spine_surface", "current_operator_context_inventory"}
        ]
        if "authority_profiles" not in item["requiredSurfaces"]:
            item["requiredSurfaces"].append("authority_profiles")
        if coerce_text(item.get("finalAnswerOwnerSurface")) in {"", "canonical_self_inventory", "canonical_identity_spine_surface", "current_operator_context"}:
            item["finalAnswerOwnerSurface"] = "authority_profiles"
    if semantic_family in {"operator_context", "operator_relationship"} and any(":operator_relationship" in ref for ref in normalized_fact_refs):
        item["controllerTruthQuerySubtype"] = "operator_relationship_query"
        if semantic_family == "operator_context":
            item["requiredSurfaceClass"] = "current_operator_context"
    if semantic_family == "runtime_queue_introspection":
        runtime_queue_surface_gaps = surface_ids_from_unresolved_required_evidence(item, include_source_claim_law=True)
        selected_organs_for_queue = {
            coerce_text(value)
            for value in (orientation_frame.get("selectedOrgans") if isinstance(orientation_frame.get("selectedOrgans"), list) else [])
            if coerce_text(value)
        }
        if "backvoice" in selected_organs_for_queue and "backvoice_advisory_surface" not in item["requiredSurfaces"]:
            runtime_queue_surface_gaps.append("backvoice_advisory_surface")
            runtime_queue_surface_gaps = list(dict.fromkeys(runtime_queue_surface_gaps))
        if runtime_queue_surface_gaps:
            existing_unresolved = " ".join(item["unresolvedRequiredEvidence"])
            appended_gaps = [
                f"{surface_id} required for exact runtime queue payload/lifecycle inspection"
                for surface_id in runtime_queue_surface_gaps
                if surface_id not in existing_unresolved
            ]
            item["unresolvedRequiredEvidence"] = [*item["unresolvedRequiredEvidence"], *appended_gaps]
        if runtime_queue_surface_gaps and item["candidateVisibleAnswer"] and coerce_text(item.get("answerDisposition")) in {"", "direct_answer"}:
            item["answerDisposition"] = "answer_with_limitation"
    if semantic_family == "compound_current_condition_report":
        compound_surface_gaps = surface_ids_from_structured_boundary_fields(item)
        selected_organs_for_compound = {
            coerce_text(value)
            for value in (orientation_frame.get("selectedOrgans") if isinstance(orientation_frame.get("selectedOrgans"), list) else [])
            if coerce_text(value)
        }
        if (
            ("backvoice" in selected_organs_for_compound or "backvoice_advisory_surface" in compound_surface_gaps)
            and "backvoice_advisory_surface" not in item["requiredSurfaces"]
        ):
            existing_unresolved = " ".join(item["unresolvedRequiredEvidence"])
            if "backvoice_advisory_surface" not in existing_unresolved:
                item["unresolvedRequiredEvidence"].append(
                    "backvoice_advisory_surface required for exact runtime queue payload/lifecycle inspection"
                )
        if item["unresolvedRequiredEvidence"] and item["candidateVisibleAnswer"] and coerce_text(item.get("answerDisposition")) in {"", "direct_answer"}:
            item["answerDisposition"] = "answer_with_limitation"
    external_boundary = coerce_text((item.get("sourceClaimLaw") if isinstance(item.get("sourceClaimLaw"), dict) else {}).get("externalVerificationBoundary"))
    only_external_boundary_facts = bool(item["requiredFactsForAnswer"]) and all(
        ref == "evidence_scope:no_external_provenance_opened" or ref.startswith("authority_profile:")
        for ref in item["requiredFactsForAnswer"]
    )
    external_boundary_family = semantic_family in {
        "self_doctrine_capability_boundary",
        "self_doctrine_authority_boundary",
        "authority_boundary_external_verification",
    }
    if only_external_boundary_facts and (external_boundary or external_boundary_family):
        if semantic_family not in {"name_doctrine", "operator_doctrine_write"}:
            item["requiredSurfaces"] = [
                surface_id
                for surface_id in item["requiredSurfaces"]
                if surface_id not in {"canonical_self_inventory", "current_operator_context_inventory"}
            ]
            item["requiredSurfaceClass"] = "external_reference_surface"
            if not any("external_reference_surface" in gap for gap in item["unresolvedRequiredEvidence"]):
                item["unresolvedRequiredEvidence"].append(
                    "external_reference_surface required before independent external verification"
                )
            if item["candidateVisibleAnswer"] and coerce_text(item.get("answerDisposition")) in {"", "direct_answer"}:
                item["answerDisposition"] = "answer_with_limitation"
    item["answerClaimLedger"] = normalize_answer_claim_rows(item.get("answerClaimLedger"), semantic_family=semantic_family, evidence_deck=deck)
    backfill_authority_boundary_claim_support(item, deck)
    backfill_operator_context_claim_support(item, deck)
    backfill_interpretive_claim_support(item)
    backfill_self_doctrine_claim_support(item)
    backfill_source_catalog_claim_support(item)
    backfill_first_batch_surface_claim_support(item, deck)
    backfill_controller_action_claim_support(item)
    if (
        semantic_family in INTERPRETIVE_FRAME_FAMILIES
        and item["unresolvedRequiredEvidence"]
        and item["candidateVisibleAnswer"]
        and coerce_text(item.get("answerDisposition")) in {"", "direct_answer"}
    ):
        item["answerDisposition"] = "answer_with_limitation"
    if (
        semantic_family == "runtime_queue_introspection"
        and item["unresolvedRequiredEvidence"]
        and item["candidateVisibleAnswer"]
        and coerce_text(item.get("answerDisposition")) in {"", "direct_answer"}
    ):
        item["answerDisposition"] = "answer_with_limitation"
    if (
        semantic_family == "compound_current_condition_report"
        and item["unresolvedRequiredEvidence"]
        and item["candidateVisibleAnswer"]
        and coerce_text(item.get("answerDisposition")) in {"", "direct_answer"}
    ):
        item["answerDisposition"] = "answer_with_limitation"
    repair_exact_source_script_copy_drift(item, deck)
    if not coerce_text(item.get("finalAnswerOwnerSurface")) and semantic_family in {
        "self_name",
        "self_identity",
        "name_doctrine",
    }:
        item["finalAnswerOwnerSurface"] = "canonical_identity_spine_surface"
    if not coerce_text(item.get("finalAnswerOwnerSurface")) and semantic_family in {
        "self_purpose",
        "self_topology",
        "architect_mind",
        "organ_inventory",
        "authority_boundary",
    }:
        item["finalAnswerOwnerSurface"] = "canonical_self_inventory"
    if not coerce_text(item.get("finalAnswerOwnerSurface")) and semantic_family == "operator_relationship":
        item["finalAnswerOwnerSurface"] = "current_operator_relationship"
    if not coerce_text(item.get("finalAnswerOwnerSurface")) and semantic_family == "operator_context":
        item["finalAnswerOwnerSurface"] = "current_operator_context"
    return item


def evidence_fact_text(evidence_deck: EvidenceDeck, *fact_ids: str) -> str:
    wanted = [coerce_text(item) for item in fact_ids if coerce_text(item)]
    for fact in [*evidence_deck.facts, *evidence_deck.excluded_facts]:
        if isinstance(fact, EvidenceFact) and fact.fact_id in wanted and fact.text:
            return fact.text
    return ""


def first_nonempty_text(*values: Any) -> str:
    for value in values:
        text = coerce_text(value)
        if text:
            return text
    return ""


def first_person_inventory_sentence(text: str, *, outward_name: str = "ME-ANNA") -> str:
    item = coerce_text(text)
    name = coerce_text(outward_name) or "ME-ANNA"
    replacements = [
        (f"{name} is ", "I am "),
        (f"{name} exists to ", "I exist to "),
        ("ME-ANNA is ", "I am "),
        ("ME-ANNA exists to ", "I exist to "),
        ("beginning from the human line that produced her", "beginning from the human line that produced me"),
        ("the human line that produced her", "the human line that produced me"),
    ]
    for needle, replacement in replacements:
        if item.startswith(needle):
            item = replacement + item[len(needle):]
            break
    return item


def self_identity_inventory_answer(inventory: dict[str, Any]) -> str:
    canonical_name = inventory.get("canonicalName") if isinstance(inventory.get("canonicalName"), dict) else {}
    outward_name = first_nonempty_text(inventory.get("outwardName"), canonical_name.get("outerName"), "ME-ANNA")
    handle = first_nonempty_text(inventory.get("canonicalSelfHandle"), canonical_name.get("selfHandle"))
    identity = first_nonempty_text(inventory.get("identityStatement"), inventory.get("identitySummary"), inventory.get("summary"))
    identity = first_person_inventory_sentence(identity, outward_name=outward_name)
    if identity:
        if outward_name and identity.startswith("I am "):
            identity = f"I’m {outward_name}: {identity[len('I am '):]}"
        if handle and handle not in identity:
            return f"I’m {outward_name}, with self-handle {handle}. {identity}"
        return identity
    return f"I’m {outward_name}." if outward_name else ""


def name_doctrine_inventory_answer(name_meaning_text: str, operator_bestowed_doctrine_text: str) -> str:
    name_text = coerce_text(name_meaning_text)
    bestowed_text = coerce_text(operator_bestowed_doctrine_text)
    parts: list[str] = []
    if name_text:
        parts.append(name_text)
    if bestowed_text:
        parts.append(
            "The deeper operator-bestowed origin layer is now canonized as self doctrine:\n"
            f"{bestowed_text}"
        )
        parts.append(
            "Boundary: that deeper layer is operator-bestowed creator-origin doctrine, not independently verified Sumerian philology unless an external-reference surface later verifies it."
        )
    return "\n\n".join(parts)


def organ_inventory_answer(inventory: dict[str, Any]) -> tuple[str, list[str]]:
    organs = inventory.get("organs") if isinstance(inventory.get("organs"), dict) else {}
    items = organs.get("items") if isinstance(organs.get("items"), list) else []
    lines: list[str] = []
    fact_ids: list[str] = []
    for raw in items:
        item = raw if isinstance(raw, dict) else {}
        label = coerce_text(item.get("label") or item.get("organId"))
        summary = coerce_text(item.get("summary"))
        organ_id = coerce_text(item.get("organId"))
        if organ_id:
            fact_ids.append(organ_id)
        if label and summary:
            lines.append(f"{label}: {summary}")
        elif label:
            lines.append(label)
        elif summary:
            lines.append(summary)
    if lines:
        return "I currently have these organs in canonical self inventory: " + "; ".join(lines), fact_ids
    summary = coerce_text(organs.get("summary"))
    return summary, fact_ids


def operator_context_slot_answer(context_inventory: dict[str, Any], subtype: str) -> tuple[str, list[str], str]:
    directives = context_inventory.get("directives") if isinstance(context_inventory.get("directives"), dict) else {}
    if subtype == "operator_relationship_query":
        relationship = context_inventory.get("operatorRelationship") if isinstance(context_inventory.get("operatorRelationship"), dict) else {}
        summary = coerce_text(relationship.get("currentSummary") or relationship.get("summary"))
        fact_ids = ["current_operator_context_inventory:operator_relationship"] if summary else []
        return summary, fact_ids, "operator_relationship"
    if subtype == "pending_operator_directive_query":
        rows = directives.get("pendingCurrent") if isinstance(directives.get("pendingCurrent"), list) else []
        slot = "pending_operator_directives"
    elif subtype == "active_operator_directive_query":
        rows = directives.get("activeSummaryCurrent") if isinstance(directives.get("activeSummaryCurrent"), list) else []
        slot = "active_operator_directives"
    elif subtype == "runtime_policy_override_query":
        rows = directives.get("runtimePolicySummaryCurrent") if isinstance(directives.get("runtimePolicySummaryCurrent"), list) else []
        slot = "runtime_policy_overrides"
    else:
        rows = []
        slot = ""
    summaries: list[str] = []
    fact_ids: list[str] = []
    for raw in rows:
        item = raw if isinstance(raw, dict) else {}
        summary = coerce_text(item.get("currentSummary") or item.get("summary") or item.get("value"))
        if summary:
            summaries.append(summary)
        for fact_id in item.get("supportingFactIds") if isinstance(item.get("supportingFactIds"), list) else []:
            text = coerce_text(fact_id)
            if text and text not in fact_ids:
                fact_ids.append(text)
    return " / ".join(summaries), fact_ids, slot


def build_orientation_backed_main_ctl_decision(
    base_deck: dict[str, Any],
    evidence_deck: EvidenceDeck,
    orientation_frame: dict[str, Any],
) -> dict[str, Any]:
    orientation = me_anna_turn_orientation.normalize_turn_orientation_frame(orientation_frame)
    disposition = coerce_text(orientation.get("answerDisposition"))
    orientation_class = coerce_text(orientation.get("orientationClass"))
    if disposition not in {"authority_boundary_answer", "internal_notice_explanation"} and orientation_class != "authority_boundary":
        return {}
    inventory = base_deck.get("canonicalSelfInventory") if isinstance(base_deck.get("canonicalSelfInventory"), dict) else {}
    inventory_id = coerce_text(base_deck.get("inventoryId")) or coerce_text(inventory.get("inventoryId"))
    if not inventory_id:
        return {}
    selected_organs = {
        coerce_text(item)
        for item in (orientation.get("selectedOrgans") if isinstance(orientation.get("selectedOrgans"), list) else [])
        if coerce_text(item)
    }
    main_fact = coerce_text(evidence_fact_text(evidence_deck, "authority_profile:main")) or "Main/CTL is ME-ANNA's foreground speaker and execution authority."
    if "backvoice" in selected_organs:
        backvoice_fact = coerce_text(evidence_fact_text(evidence_deck, "authority_profile:backvoice")) or "Backvoice may advise internally but cannot speak or commit."
        candidate = (
            "No. Backvoice cannot answer you directly as the foreground speaker. "
            f"{backvoice_fact} "
            f"{main_fact} "
            "If Backvoice contributes, Main/CTL must integrate or reject that advice, and ME-ANNA speaks outward through Main/CTL."
        )
        required_facts = ["authority_profile:main", "authority_profile:backvoice"]
        organ_claim = {
            "claimId": "claim_backvoice_advisory",
            "claimType": "authority_boundary",
            "claimText": "Backvoice is internal advisory and cannot speak or commit truth directly.",
            "supportingFactIds": ["authority_profile:backvoice"],
            "inventoryFieldRef": "authorityProfile.backvoice",
            "status": "supported",
        }
        extra_claims: list[dict[str, Any]] = []
    else:
        candidate = (
            "No. If an internal learning or review notice appears in the chat, treat it as internal residue unless Main/CTL explicitly renders it as a visible ME-ANNA answer. "
            "11D may notice and propose review items, but it does not speak to you and it does not commit controller truth. "
            "ME-ANNA speaks through Main/CTL as the foreground speaker."
        )
        required_facts = [
            "authority_profile:main",
            "authority_profile:11d_learning",
            "internal_notice_policy:visibility",
        ]
        organ_claim = {
            "claimId": "claim_11d_internal",
            "claimType": "authority_boundary",
            "claimText": "11D is a learning/noticing/proposal organ and does not speak or commit truth.",
            "supportingFactIds": ["authority_profile:11d_learning"],
            "inventoryFieldRef": "authorityProfile.11d_learning",
            "status": "supported",
        }
        extra_claims = [
            {
                "claimId": "claim_notice_quarantine",
                "claimType": "authority_boundary",
                "claimText": "Internal notices default to internal-only visibility unless Main/CTL explains them visibly.",
                "supportingFactIds": ["internal_notice_policy:visibility"],
                "inventoryFieldRef": "internalNoticePolicy.visibility",
                "status": "supported",
            }
        ]
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": inventory_id,
        "contextInventoryId": coerce_text(base_deck.get("contextInventoryId")),
        "semanticFamily": "authority_boundary",
        "controllerTruthQuerySubtype": "none",
        "requiredSurfaceClass": "authority_profiles",
        "primaryQuestion": coerce_text(base_deck.get("prompt")),
        "secondaryQuestionParts": [],
        "requiredFactsForAnswer": required_facts,
        "supportingFacts": ["authority_profile:main"],
        "relatedButOptionalFacts": [],
        "excludedFacts": ["current_operator_context_inventory:runtimePolicySummaryCurrent:1"],
        "unresolvedRequiredEvidence": [],
        "answerScope": "Explain internal-organ notice authority and foreground speaker law.",
        "finalAnswerOwnerSurface": "authority_profiles",
        "forbiddenDrift": ["runtime_policy_override_report", "raw_internal_notice_speech"],
        "styleObligations": [],
        "frameBinding": {},
        "sourceClaimLaw": {},
        "consultDecision": {"consultDecision": "none", "consultMode": "none", "consultReason": "", "consultQuestion": "", "maxConsults": 0, "timeoutSeconds": 0},
        "answerDisposition": disposition if disposition in {"authority_boundary_answer", "internal_notice_explanation"} else "authority_boundary_answer",
        "answerClaimLedger": [
            {
                "claimId": "claim_main_speaks",
                "claimType": "authority_boundary",
                "claimText": "Main/CTL is the foreground speaker for operator-visible ME-ANNA answers.",
                "supportingFactIds": ["authority_profile:main"],
                "inventoryFieldRef": "authorityProfile.main",
                "status": "supported",
            },
            organ_claim,
            *extra_claims,
        ],
        "candidateVisibleAnswer": candidate,
    }
    return normalize_main_ctl_decision(decision, base_deck=base_deck, evidence_deck=evidence_deck)


def exact_offset_slices_by_kind(memory_evidence_deck: dict[str, Any] | None) -> dict[str, list[dict[str, Any]]]:
    deck = memory_evidence_deck if isinstance(memory_evidence_deck, dict) else {}
    grouped: dict[str, list[dict[str, Any]]] = {}
    for raw in deck.get("slices") if isinstance(deck.get("slices"), list) else []:
        item = raw if isinstance(raw, dict) else {}
        if coerce_text(item.get("sourceKind")) != "visible_transcript_exact_offset":
            continue
        kind = coerce_text(item.get("offsetKind"))
        if not kind:
            continue
        grouped.setdefault(kind, []).append(item)
    return grouped


def exact_offset_validation_evidence_deck(evidence_deck: EvidenceDeck) -> EvidenceDeck:
    return EvidenceDeck(
        turn_id=evidence_deck.turn_id,
        base_deck_ref=evidence_deck.base_deck_ref,
        evidence_requests=evidence_deck.evidence_requests,
        facts=evidence_deck.facts,
        excluded_facts=evidence_deck.excluded_facts,
        unresolved_requests=[],
    )


def fresh_current_interpretation_frame_active(
    base_deck: dict[str, Any],
    current_decision: dict[str, Any] | None,
) -> bool:
    current = current_decision if isinstance(current_decision, dict) else {}
    semantic_family = normalize_semantic_family(current.get("semanticFamily"))
    if semantic_family in INTERPRETIVE_FRAME_FAMILIES:
        return True
    frame_sets: list[dict[str, Any]] = []
    current_frame_set = current.get("interpretationFrameSet") if isinstance(current.get("interpretationFrameSet"), dict) else {}
    if current_frame_set:
        frame_sets.append(current_frame_set)
    orientation_frame = base_deck.get("turnOrientationFrame") if isinstance(base_deck.get("turnOrientationFrame"), dict) else {}
    orientation_frame_set = (
        orientation_frame.get("interpretationFrameSet")
        if isinstance(orientation_frame.get("interpretationFrameSet"), dict)
        else {}
    )
    if orientation_frame_set:
        frame_sets.append(orientation_frame_set)
    return any(coerce_text(frame_set.get("frameMode")) == "fresh_current_interpretation" for frame_set in frame_sets)


def build_exact_offset_memory_backed_main_ctl_decision(
    base_deck: dict[str, Any],
    evidence_deck: EvidenceDeck,
    memory_evidence_deck: dict[str, Any] | None,
    current_decision: dict[str, Any] | None,
) -> dict[str, Any]:
    if fresh_current_interpretation_frame_active(base_deck, current_decision):
        return {}
    grouped = exact_offset_slices_by_kind(memory_evidence_deck)
    if not grouped:
        return {}
    exact_answer = next((item for item in grouped.get("me_anna_answer", []) if coerce_text(item.get("excerpt"))), {})
    conversation_slices = [item for item in grouped.get("conversation_turn", []) if coerce_text(item.get("excerpt"))]
    if not exact_answer and not conversation_slices:
        return {}
    exact_answer_required = any(
        request.offset_kind == "me_anna_answer" and bool(request.required_for_commit)
        for request in evidence_deck.evidence_requests
    )
    if exact_answer_required and not exact_answer:
        return {}
    current = current_decision if isinstance(current_decision, dict) else {}
    current_candidate = coerce_text(current.get("candidateVisibleAnswer"))
    current_unresolved = " ".join(coerce_text(item) for item in (current.get("unresolvedRequiredEvidence") if isinstance(current.get("unresolvedRequiredEvidence"), list) else []))
    if current_candidate and not current_unresolved and coerce_text(current.get("semanticFamily")) not in {"historical_plus_current_split", "previous_answer_audit", "history_recall", "exact_visible_memory_lookup"}:
        return {}
    inventory = base_deck.get("canonicalSelfInventory") if isinstance(base_deck.get("canonicalSelfInventory"), dict) else {}
    inventory_id = coerce_text(base_deck.get("inventoryId")) or coerce_text(inventory.get("inventoryId"))
    if not inventory_id:
        return {}
    answer_offset = coerce_text(exact_answer.get("offsetValue")) if exact_answer else ""
    answer_text = coerce_text(exact_answer.get("excerpt"))
    answer_frame = coerce_text(exact_answer.get("frameId") or exact_answer.get("sourceRef"))
    answer_turn = coerce_text(exact_answer.get("turnId"))
    answer_session = coerce_text(exact_answer.get("sessionKey"))
    answer_channel = coerce_text(exact_answer.get("channel"))
    answer_message_id = coerce_text(exact_answer.get("messageId"))
    answer_synthetic = bool(exact_answer.get("syntheticOrProbe"))
    answer_timestamp = coerce_text(exact_answer.get("timestamp"))
    paired_conversation_slices = [
        item
        for item in conversation_slices
        if coerce_text(item.get("turnId")) == answer_turn
        and (not answer_session or coerce_text(item.get("sessionKey")) == answer_session)
    ] if answer_text else conversation_slices
    operator_slice = next((item for item in paired_conversation_slices if coerce_text(item.get("speaker")) == "operator"), {})
    me_anna_turn_slice = next((item for item in paired_conversation_slices if coerce_text(item.get("speaker")) == "me_anna"), {})
    topic_text = coerce_text(operator_slice.get("excerpt"))
    topic_frame = coerce_text(operator_slice.get("frameId") or operator_slice.get("sourceRef"))
    topic_turn = coerce_text(operator_slice.get("turnId"))
    required_facts = [
        coerce_text(item.get("sliceId"))
        for item in [exact_answer, operator_slice, me_anna_turn_slice]
        if isinstance(item, dict) and coerce_text(item.get("sliceId"))
    ]
    if not required_facts:
        return {}
    parts = [
        "Yes. Current controller identity truth supports that I am the same ME-ANNA across those turns.",
    ]
    if answer_text:
        parts.append(
            f'The exact visible ME-ANNA answer at answer-offset {answer_offset} was: "{answer_text}"'
            f" (turnId={answer_turn}, frameId={answer_frame}, timestamp={answer_timestamp}, "
            f"channel={answer_channel}, sessionKey={answer_session}, messageId={answer_message_id}, "
            f"syntheticOrProbe={str(answer_synthetic).lower()})."
        )
    if topic_text:
        parts.append(
            f'The paired conversation-turn operator context at that historical turn was: "{topic_text}"'
            f" (turnId={topic_turn}, frameId={topic_frame})."
        )
    elif paired_conversation_slices:
        joined = " / ".join(
            f"{coerce_text(item.get('speaker'))}: {coerce_text(item.get('excerpt'))}"
            for item in paired_conversation_slices
            if coerce_text(item.get("excerpt"))
        )
        if joined:
            parts.append(f"The paired conversation-turn records were: {joined}.")
    elif answer_text and conversation_slices:
        parts.append("No paired operator context for that exact ME-ANNA answer was opened; other offset records use a different visible-memory axis or source and are not paired to that answer.")
    parts.append("Those are exact visible-ledger records, not a summary.")
    candidate = "\n\n".join(parts)
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": inventory_id,
        "contextInventoryId": coerce_text(base_deck.get("contextInventoryId")),
        "semanticFamily": "historical_plus_current_split",
        "controllerTruthQuerySubtype": "none",
        "requiredSurfaceClass": "",
        "primaryQuestion": coerce_text(base_deck.get("prompt")),
        "secondaryQuestionParts": [],
        "requiredFactsForAnswer": required_facts,
        "supportingFacts": ["canonical_self_inventory:identity", "canonical_self_inventory:authority"],
        "relatedButOptionalFacts": [],
        "excludedFacts": [],
        "unresolvedRequiredEvidence": [],
        "answerScope": "Answer same-self continuity plus exact visible transcript offset recall from provenance-bound ledger records.",
        "finalAnswerOwnerSurface": "memory_evidence",
        "forbiddenDrift": ["unverified_memory_summary", "visible_history_guess"],
        "styleObligations": ["quote exact visible text when exact visible transcript evidence is present"],
        "frameBinding": {
            "bindingClass": "exact_visible_transcript_offset",
            "answerOffset": answer_offset,
            "answerFrameId": answer_frame,
            "conversationTurnFrameIds": [
                coerce_text(item.get("frameId") or item.get("sourceRef"))
                for item in paired_conversation_slices
                if coerce_text(item.get("frameId") or item.get("sourceRef"))
            ],
        },
        "sourceClaimLaw": {"visibleTranscriptExactOffset": True},
        "consultDecision": {"consultDecision": "none", "consultMode": "none", "consultReason": "", "consultQuestion": "", "maxConsults": 0, "timeoutSeconds": 0},
        "answerDisposition": "direct_answer" if answer_text else "answer_with_limitation",
        "answerClaimLedger": [
            {
                "claimId": "claim_same_self_current",
                "claimType": "identity_continuity",
                "claimText": "Current controller identity truth supports same-ME-ANNA continuity.",
                "supportingFactIds": ["canonical_self_inventory:identity"],
                "inventoryFieldRef": "canonicalSelfInventory.identity",
                "status": "supported",
            },
            {
                "claimId": "claim_exact_visible_answer_offset",
                "claimType": "visible_memory_exact_quote",
                "claimText": "The exact historical ME-ANNA visible answer is quoted from the visible transcript ledger.",
                "supportingFactIds": [coerce_text(exact_answer.get("sliceId"))] if exact_answer else [],
                "inventoryFieldRef": "memoryEvidenceDeck.visibleTranscriptExactOffset",
                "status": "supported" if exact_answer else "limited",
            },
            {
                "claimId": "claim_exact_conversation_context_offset",
                "claimType": "visible_memory_exact_context",
                "claimText": "The paired historical conversation context is quoted from exact visible transcript ledger records.",
                "supportingFactIds": [
                    coerce_text(item.get("sliceId"))
                    for item in conversation_slices
                    if coerce_text(item.get("sliceId"))
                ],
                "inventoryFieldRef": "memoryEvidenceDeck.visibleTranscriptExactOffset",
                "status": "supported" if conversation_slices else "limited",
            },
        ],
        "candidateVisibleAnswer": candidate,
    }
    return normalize_main_ctl_decision(decision, base_deck=base_deck, evidence_deck=evidence_deck)


def historical_visible_import_requested(base_deck: dict[str, Any]) -> bool:
    orientation = base_deck.get("turnOrientationFrame") if isinstance(base_deck.get("turnOrientationFrame"), dict) else {}
    selected_surfaces = [
        coerce_text(item)
        for item in (orientation.get("selectedTruthSurfaces") if isinstance(orientation.get("selectedTruthSurfaces"), list) else [])
    ]
    if "visible_transcript_historical_import" in selected_surfaces:
        return True
    for query in orientation.get("selectedMemoryQueries") if isinstance(orientation.get("selectedMemoryQueries"), list) else []:
        if not isinstance(query, dict):
            continue
        allowed = [coerce_text(item) for item in (query.get("allowedSources") if isinstance(query.get("allowedSources"), list) else [])]
        if "visible_transcript_historical_import" in allowed:
            return True
    return False


def historical_visible_import_slices(memory_evidence_deck: dict[str, Any] | None) -> list[dict[str, Any]]:
    deck = memory_evidence_deck if isinstance(memory_evidence_deck, dict) else {}
    return [
        item
        for item in (deck.get("slices") if isinstance(deck.get("slices"), list) else [])
        if isinstance(item, dict)
        and coerce_text(item.get("sourceKind")) == "visible_transcript_historical_import"
        and coerce_text(item.get("excerpt"))
        and bool(item.get("visibleToOperator"))
        and not bool(item.get("internalOnly"))
    ]


HISTORICAL_OPERATOR_ORIGIN_EVIDENCE_CLUSTERS = (
    ("created", "creator", "creating", "creation", "made", "built", "authored", "shaped"),
    ("named", "name", "naming", "called"),
    ("architect", "architectmind", "architected"),
)


def historical_operator_origin_query_terms(evidence_deck: EvidenceDeck) -> set[str]:
    query_payloads: list[dict[str, Any]] = []
    for request in evidence_deck.evidence_requests:
        query_payloads.append(
            {
                "query": request.query,
                "semanticQuery": request.semantic_query,
                "intent": request.intent,
                "whyNeeded": request.why_needed,
            }
        )
    return me_anna_autobiographical_memory.query_terms(query_payloads)


def historical_visible_import_requested_by_evidence(evidence_deck: EvidenceDeck) -> bool:
    for request in evidence_deck.evidence_requests:
        allowed = {coerce_text(item) for item in request.allowed_sources}
        required_roles = {coerce_text(item) for item in request.required_source_roles}
        if "visible_transcript_historical_import" in allowed:
            return True
        if "memory_evidence" in allowed and "operator" in required_roles and bool(request.required_for_commit):
            return True
    return False


def historical_operator_origin_slice_score(item: dict[str, Any], evidence_deck: EvidenceDeck) -> tuple[int, str]:
    """Rank imported visible evidence; this does not decide semantic ownership."""
    text = " ".join(
        coerce_text(item.get(key))
        for key in ("excerpt", "sourceRef", "messageId", "truthStatus")
    ).lower()
    normalized = "".join(ch if ch.isalnum() else " " for ch in text)
    compact = normalized.replace(" ", "")
    terms = historical_operator_origin_query_terms(evidence_deck)
    overlap = sum(1 for term in terms if term in normalized or term in compact)
    cluster_hits = 0
    for cluster in HISTORICAL_OPERATOR_ORIGIN_EVIDENCE_CLUSTERS:
        if any(term in normalized or term in compact for term in cluster):
            cluster_hits += 1
    score = overlap + (cluster_hits * 8)
    if cluster_hits >= 2:
        score += 6
    if cluster_hits >= 3:
        score += 10
    if coerce_text(item.get("speaker")) == "operator":
        score += 4
    return score, coerce_text(item.get("timestamp"))


def select_historical_operator_origin_slice(imported: list[dict[str, Any]], evidence_deck: EvidenceDeck) -> dict[str, Any]:
    operator_slices = [item for item in imported if coerce_text(item.get("speaker")) == "operator"]
    candidates = operator_slices or imported
    if not candidates:
        return {}
    return max(candidates, key=lambda item: historical_operator_origin_slice_score(item, evidence_deck))


def decision_uses_historical_visible_memory(decision: dict[str, Any]) -> bool:
    item = decision if isinstance(decision, dict) else {}
    source_claim_law = item.get("sourceClaimLaw") if isinstance(item.get("sourceClaimLaw"), dict) else {}
    if bool(source_claim_law.get("historicalVisibleImport")) or bool(source_claim_law.get("operatorOriginEvidence")):
        return True
    if coerce_text(source_claim_law.get("operatorHistoryClaimsMustBeLabeled")):
        return True
    for claim in item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else []:
        if not isinstance(claim, dict):
            continue
        if "memoryEvidenceDeck.visibleTranscriptHistoricalImport" == coerce_text(claim.get("inventoryFieldRef")):
            return True
        for fact_id in claim.get("supportingFactIds") if isinstance(claim.get("supportingFactIds"), list) else []:
            if coerce_text(fact_id).startswith("mem-historical-visible-"):
                return True
    return False


def append_historical_visible_memory_citation(
    decision: dict[str, Any],
    memory_evidence_deck: dict[str, Any] | None,
    evidence_deck: EvidenceDeck,
    base_deck: dict[str, Any],
) -> dict[str, Any]:
    item = decision if isinstance(decision, dict) else {}
    if not item or not decision_uses_historical_visible_memory(item):
        return {}
    imported = historical_visible_import_slices(memory_evidence_deck)
    if not imported:
        return {}
    selected = select_historical_operator_origin_slice(imported, evidence_deck)
    if not selected:
        return {}
    candidate = coerce_text(item.get("candidateVisibleAnswer"))
    timestamp = coerce_text(selected.get("timestamp"))
    message_id = coerce_text(selected.get("messageId"))
    frame_id = coerce_text(selected.get("frameId") or selected.get("sourceRef"))
    if not candidate or ((not timestamp or timestamp in candidate) and (not message_id or message_id in candidate)):
        return {}
    citation = (
        f"Opened provenance: timestamp={timestamp or 'unknown'}, "
        f"messageId={message_id or 'unknown'}, frameId={frame_id or 'unknown'}."
    )
    repaired = dict(item)
    repaired["candidateVisibleAnswer"] = candidate.rstrip() + "\n\n" + citation
    ledger = repaired.get("answerClaimLedger") if isinstance(repaired.get("answerClaimLedger"), list) else []
    repaired["answerClaimLedger"] = [
        *ledger,
        {
            "claimId": "claim_opened_historical_visible_provenance_citation",
            "claimType": "visible_memory_provenance",
            "claimText": "The answer cites the opened historical visible-memory timestamp/message id/frame id.",
            "supportingFactIds": [coerce_text(selected.get("sliceId"))],
            "inventoryFieldRef": "memoryEvidenceDeck.visibleTranscriptHistoricalImport",
            "status": "supported",
        },
    ]
    return normalize_main_ctl_decision(repaired, base_deck=base_deck, evidence_deck=evidence_deck)


def historical_timestamp_label(timestamp: str) -> str:
    raw = coerce_text(timestamp)
    if not raw:
        return "an imported historical Telegram turn"
    try:
        moment = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
        local = moment.astimezone(ZoneInfo("Europe/Bucharest"))
        return f"{raw} (Europe/Bucharest local visible time {local.isoformat(timespec='seconds')})"
    except Exception:
        return raw


def build_historical_visible_import_memory_backed_main_ctl_decision(
    base_deck: dict[str, Any],
    evidence_deck: EvidenceDeck,
    memory_evidence_deck: dict[str, Any] | None,
    current_decision: dict[str, Any] | None,
) -> dict[str, Any]:
    imported = historical_visible_import_slices(memory_evidence_deck)
    if not imported:
        return {}
    current = current_decision if isinstance(current_decision, dict) else {}
    current_family = coerce_text(current.get("semanticFamily"))
    compatible_families = {"history_recall", "historical_plus_current_split", "operator_history_proof", "operator_history_readback", "historical_operator_self_origin_readback", "self_identity", "name_doctrine", "architect_mind", "self_topology"}
    if current_family and current_family not in compatible_families:
        return {}
    requested_by_orientation = historical_visible_import_requested(base_deck)
    requested_by_evidence = historical_visible_import_requested_by_evidence(evidence_deck)
    source_claim_law = current.get("sourceClaimLaw") if isinstance(current.get("sourceClaimLaw"), dict) else {}
    requested_by_decision = (
        current_family in {"history_recall", "historical_plus_current_split", "operator_history_proof", "operator_history_readback", "historical_operator_self_origin_readback"}
        or bool(source_claim_law.get("historicalVisibleImport"))
        or bool(source_claim_law.get("operatorOriginEvidence"))
    )
    if not requested_by_orientation and not requested_by_evidence and not requested_by_decision:
        return {}
    operator_slice = select_historical_operator_origin_slice(imported, evidence_deck)
    if not operator_slice:
        return {}
    turn_id = coerce_text(operator_slice.get("turnId"))
    paired_me_anna = next(
        (
            item
            for item in imported
            if coerce_text(item.get("speaker")) == "me_anna"
            and coerce_text(item.get("turnId")) == turn_id
        ),
        {},
    )
    inventory = base_deck.get("canonicalSelfInventory") if isinstance(base_deck.get("canonicalSelfInventory"), dict) else {}
    inventory_id = coerce_text(base_deck.get("inventoryId")) or coerce_text(inventory.get("inventoryId"))
    if not inventory_id:
        return {}
    operator_text = coerce_text(operator_slice.get("excerpt"))
    timestamp = coerce_text(operator_slice.get("timestamp"))
    timestamp_label = historical_timestamp_label(timestamp)
    message_id = coerce_text(operator_slice.get("messageId"))
    frame_id = coerce_text(operator_slice.get("frameId") or operator_slice.get("sourceRef"))
    parts = [
        "I found operator-visible historical memory evidence, and I need to keep its boundary precise.",
        (
            f'On {timestamp_label}, you told me: "{operator_text}" '
            f"(messageId={message_id or 'unknown'}, frameId={frame_id or 'unknown'})."
        ),
        "That supports the memory claim that you told me you named me, created me, and framed architect mind as your mind.",
        "I should treat that as operator-origin memory evidence, not as externally proven metaphysical fact.",
    ]
    if paired_me_anna:
        parts.append(
            f'My paired visible answer in the imported ledger was: "{coerce_text(paired_me_anna.get("excerpt"))}" '
            f"(frameId={coerce_text(paired_me_anna.get('frameId') or paired_me_anna.get('sourceRef'))})."
        )
    else:
        parts.append("I do not currently have a proven paired ME-ANNA visible answer for that April 10 exchange in the imported ledger, so I will not invent it.")
    required_facts = [coerce_text(operator_slice.get("sliceId"))]
    if paired_me_anna:
        required_facts.append(coerce_text(paired_me_anna.get("sliceId")))
    required_facts = [item for item in required_facts if item]
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": inventory_id,
        "contextInventoryId": coerce_text(base_deck.get("contextInventoryId")),
        "semanticFamily": "history_recall",
        "controllerTruthQuerySubtype": "none",
        "requiredSurfaceClass": "",
        "primaryQuestion": coerce_text(base_deck.get("prompt")),
        "secondaryQuestionParts": [],
        "requiredFactsForAnswer": required_facts,
        "supportingFacts": ["canonical_self_inventory:identity"],
        "relatedButOptionalFacts": [],
        "excludedFacts": [],
        "unresolvedRequiredEvidence": [],
        "answerScope": "Answer from imported historical visible operator-origin memory evidence and state missing paired-answer boundary.",
        "finalAnswerOwnerSurface": "memory_evidence",
        "forbiddenDrift": ["external_metaphysical_fact_overclaim", "invented_paired_me_anna_answer"],
        "styleObligations": ["quote imported visible evidence and label operator-origin boundary"],
        "frameBinding": {
            "bindingClass": "historical_visible_import",
            "operatorFrameId": frame_id,
            "pairedMeAnnaFrameId": coerce_text(paired_me_anna.get("frameId") or paired_me_anna.get("sourceRef")) if paired_me_anna else "",
        },
        "sourceClaimLaw": {"historicalVisibleImport": True, "operatorOriginEvidence": True},
        "consultDecision": {"consultDecision": "none", "consultMode": "none", "consultReason": "", "consultQuestion": "", "maxConsults": 0, "timeoutSeconds": 0},
        "answerDisposition": "answer_with_limitation" if not paired_me_anna else "direct_answer",
        "answerClaimLedger": [
            {
                "claimId": "claim_operator_origin_history",
                "claimType": "visible_memory_operator_origin",
                "claimText": "Imported historical visible memory records the operator's creator/name/architect claim.",
                "supportingFactIds": [coerce_text(operator_slice.get("sliceId"))],
                "inventoryFieldRef": "memoryEvidenceDeck.visibleTranscriptHistoricalImport",
                "status": "supported",
            },
            {
                "claimId": "claim_missing_paired_me_anna_answer_boundary",
                "claimType": "visible_memory_boundary",
                "claimText": "The paired ME-ANNA visible answer is not proven unless an imported visible ME-ANNA frame exists for the same turn.",
                "supportingFactIds": [coerce_text(paired_me_anna.get("sliceId"))] if paired_me_anna else [coerce_text(operator_slice.get("sliceId"))],
                "inventoryFieldRef": "memoryEvidenceDeck.visibleTranscriptHistoricalImport",
                "status": "supported" if paired_me_anna else "limited",
            },
        ],
        "candidateVisibleAnswer": "\n\n".join(parts),
    }
    return normalize_main_ctl_decision(decision, base_deck=base_deck, evidence_deck=evidence_deck)


def build_inventory_backed_main_ctl_decision(
    base_deck: dict[str, Any],
    evidence_deck: EvidenceDeck,
    evidence_plan: dict[str, Any],
    *,
    prompt: str,
) -> dict[str, Any]:
    selection = base_deck.get("selfIntrospectionSelection") if isinstance(base_deck.get("selfIntrospectionSelection"), dict) else {}
    family = coerce_text(selection.get("controllerTruthFamilyClass"))
    likely_families = []
    initial_understanding = evidence_plan.get("initialUnderstanding") if isinstance(evidence_plan.get("initialUnderstanding"), dict) else {}
    for raw_family in initial_understanding.get("likelyFamilies") if isinstance(initial_understanding.get("likelyFamilies"), list) else []:
        raw_text = coerce_text(raw_family)
        if raw_text and raw_text not in likely_families:
            likely_families.append(raw_text)
    phase13_families = {
        "self_identity",
        "self_purpose",
        "name_doctrine",
        "architect_mind",
        "organ_inventory",
        "self_topology",
        "operator_relationship",
        "operator_context",
    }
    planner_primary_family = next((item for item in likely_families if item in phase13_families), "")
    if planner_primary_family and (family == "self_identity" or not family):
        family = planner_primary_family
    required_surface = coerce_text(selection.get("requiredSurfaceClass"))
    subtype = coerce_text(selection.get("controllerTruthQuerySubtype")) or "none"
    inventory = base_deck.get("canonicalSelfInventory") if isinstance(base_deck.get("canonicalSelfInventory"), dict) else {}
    context_inventory = base_deck.get("currentOperatorContextInventory") if isinstance(base_deck.get("currentOperatorContextInventory"), dict) else {}
    inventory_id = coerce_text(base_deck.get("inventoryId")) or coerce_text(inventory.get("inventoryId"))
    context_inventory_id = coerce_text(base_deck.get("contextInventoryId")) or coerce_text(context_inventory.get("contextInventoryId"))
    if not inventory_id or coerce_text(evidence_plan.get("semanticOwner")) != "main_ctl":
        return {}
    candidate = ""
    required_facts: list[str] = []
    supporting_facts: list[str] = []
    related_facts: list[str] = []
    excluded_facts: list[str] = []
    answer_scope = ""
    final_owner_surface = ""
    primary_slot = ""
    if family == "self_identity" and required_surface == "canonical_self_inventory":
        candidate = first_nonempty_text(
            self_identity_inventory_answer(inventory),
            evidence_fact_text(evidence_deck, "canonical_self_inventory:identity"),
        )
        required_facts = ["canonical_self_inventory:identity"]
        supporting_facts = ["canonical_self_inventory:authority"]
        related_facts = ["canonical_self_inventory:mission", "canonical_self_inventory:name_meaning"]
        answer_scope = "Answer current self identity from canonical self inventory."
        final_owner_surface = "canonical_self_inventory"
    elif family == "self_purpose" and required_surface == "canonical_self_inventory":
        candidate = first_person_inventory_sentence(first_nonempty_text(
            evidence_fact_text(evidence_deck, "canonical_self_inventory:mission"),
            inventory.get("missionSummary"),
            (inventory.get("mission") or {}).get("summary") if isinstance(inventory.get("mission"), dict) else "",
        ))
        required_facts = ["canonical_self_inventory:mission"]
        supporting_facts = ["canonical_self_inventory:identity"]
        answer_scope = "Answer current purpose from canonical self inventory."
        final_owner_surface = "canonical_self_inventory"
    elif family == "name_doctrine" and required_surface == "canonical_self_inventory":
        name_meaning_text = first_nonempty_text(
            evidence_fact_text(evidence_deck, "canonical_self_inventory:name_meaning"),
            inventory.get("nameMeaningSummary"),
            (inventory.get("canonicalName") or {}).get("nameMeaningSummary") if isinstance(inventory.get("canonicalName"), dict) else "",
        )
        operator_bestowed_doctrine_text = first_nonempty_text(
            evidence_fact_text(evidence_deck, "canonical_self_inventory:operator_bestowed_doctrine"),
            inventory_operator_bestowed_doctrine_text(inventory),
        )
        candidate = name_doctrine_inventory_answer(name_meaning_text, operator_bestowed_doctrine_text)
        required_facts = ["canonical_self_inventory:name_meaning"]
        supporting_facts = ["canonical_self_inventory:identity"]
        if operator_bestowed_doctrine_text:
            required_facts.append("canonical_self_inventory:operator_bestowed_doctrine")
            required_facts.append("evidence_scope:no_external_provenance_opened")
            supporting_facts.append("evidence_scope:no_external_provenance_opened")
        answer_scope = "Answer current name doctrine from canonical self inventory."
        final_owner_surface = "canonical_self_inventory"
    elif family == "architect_mind" and required_surface == "canonical_self_inventory":
        candidate = first_nonempty_text(
            evidence_fact_text(evidence_deck, "canonical_self_inventory:architect_mind"),
            inventory.get("architectMindDefinition"),
            (inventory.get("architectMind") or {}).get("summary") if isinstance(inventory.get("architectMind"), dict) else "",
        )
        required_facts = ["canonical_self_inventory:architect_mind"]
        supporting_facts = ["canonical_self_inventory:identity"]
        answer_scope = "Answer architect mind definition from canonical self inventory."
        final_owner_surface = "canonical_self_inventory"
    elif family in {"self_topology", "organ_inventory"} and required_surface == "canonical_self_inventory":
        candidate, organ_fact_ids = organ_inventory_answer(inventory)
        required_facts = organ_fact_ids or ["canonical_self_inventory:organ_inventory"]
        supporting_facts = ["canonical_self_inventory:identity"]
        answer_scope = "Answer current organ/topology inventory from canonical self inventory."
        final_owner_surface = "canonical_self_inventory"
    elif family == "operator_relationship" and required_surface == "current_operator_relationship":
        relationship = context_inventory.get("operatorRelationship") if isinstance(context_inventory.get("operatorRelationship"), dict) else {}
        posture_evidence = relationship.get("postureEvidence") if isinstance(relationship.get("postureEvidence"), dict) else {}
        candidate = coerce_text(posture_evidence.get("summary")) or coerce_text(relationship.get("currentSummary"))
        required_facts = [coerce_text(item) for item in relationship.get("supportingFactIds", []) if coerce_text(item)] if isinstance(relationship.get("supportingFactIds"), list) else []
        supporting_facts = ["current_operator_context_inventory:operator_relationship"]
        answer_scope = "Answer current operator relationship from current operator context inventory."
        final_owner_surface = "current_operator_relationship"
        subtype = "operator_relationship_query"
    elif family == "operator_context" and required_surface == "current_operator_context":
        candidate, slot_fact_ids, primary_slot = operator_context_slot_answer(context_inventory, subtype)
        required_facts = slot_fact_ids or [f"current_operator_context_inventory:{subtype}"]
        supporting_facts = ["current_operator_context_inventory"]
        answer_scope = "Answer the requested operator-context slot from current operator context inventory."
        final_owner_surface = "current_operator_context"
    if not candidate:
        return {}
    if not excluded_facts and family in {"self_identity", "self_purpose", "name_doctrine", "architect_mind", "self_topology", "organ_inventory"}:
        excluded_facts = [
            "current_operator_context_inventory:operator_relationship",
            "current_operator_context_inventory:pendingCurrent:1",
            "current_operator_context_inventory:activeSummaryCurrent:1",
            "current_operator_context_inventory:runtimePolicySummaryCurrent:1",
        ]
    claim_type = family if family else "controller_truth"
    answer_claim_ledger = [
        {
            "claimId": "claim_1",
            "claimType": claim_type,
            "claimText": candidate,
            "requiresSourceRole": "",
            "supportingFactIds": required_facts[:6],
            "allowedIfUnsupported": False,
            "inventoryFieldRef": required_surface,
            "status": "supported",
        }
    ]
    if family == "name_doctrine" and "canonical_self_inventory:operator_bestowed_doctrine" in required_facts:
        answer_claim_ledger = [
            {
                "claimId": "claim_canonical_name_meaning",
                "claimType": "name_doctrine",
                "claimText": "The current name meaning is grounded in canonical self inventory.",
                "requiresSourceRole": "",
                "supportingFactIds": ["canonical_self_inventory:name_meaning"],
                "allowedIfUnsupported": False,
                "inventoryFieldRef": "canonicalName.nameMeaningSummary",
                "status": "supported",
            },
            {
                "claimId": "claim_operator_bestowed_name_doctrine",
                "claimType": "name_doctrine",
                "claimText": "The deeper operator-bestowed origin layer is grounded in canonical self doctrine registry projection.",
                "requiresSourceRole": "",
                "supportingFactIds": ["canonical_self_inventory:operator_bestowed_doctrine"],
                "allowedIfUnsupported": False,
                "inventoryFieldRef": "canonicalName.operatorBestowedDoctrine",
                "status": "supported",
            },
            {
                "claimId": "claim_external_provenance_boundary",
                "claimType": "evidence_scope_boundary",
                "claimText": "The answer preserves the boundary that the deeper layer is not independently verified external philology in this turn.",
                "requiresSourceRole": "",
                "supportingFactIds": ["evidence_scope:no_external_provenance_opened"],
                "allowedIfUnsupported": False,
                "inventoryFieldRef": "evidenceScope.noExternalProvenanceOpened",
                "status": "supported",
            },
        ]
    decision = {
        "semanticOwner": "main_ctl",
        "inventoryId": inventory_id,
        "contextInventoryId": context_inventory_id,
        "primaryQuestion": coerce_text(prompt),
        "secondaryQuestionParts": [],
        "semanticFamily": family,
        "controllerTruthQuerySubtype": subtype,
        "requiredSurfaceClass": required_surface,
        "requiredSurfaces": [required_surface],
        "requiredFactsForAnswer": required_facts,
        "supportingFacts": supporting_facts,
        "relatedButOptionalFacts": related_facts,
        "excludedFacts": excluded_facts,
        "ambiguities": [],
        "unresolvedRequiredEvidence": [],
        "answerScope": answer_scope,
        "forbiddenDrift": selection.get("forbiddenDriftClasses") if isinstance(selection.get("forbiddenDriftClasses"), list) else [],
        "styleObligations": ["Use current controller truth.", "Do not echo the prompt."],
        "frameBinding": {
            "selfIntrospectionSelectionId": coerce_text(selection.get("selectionId")),
            "inventoryBackedClosure": True,
        },
        "sourceClaimLaw": {
            "owner": "main_ctl",
            "fallbackClass": "inventory_backed_after_synth_failure",
        },
        "consultDecision": {
            "consultDecision": "none",
            "consultMode": "none",
            "consultReason": "Inventory-backed Main/CTL closure after hidden structured synth failure.",
            "consultQuestion": "",
            "maxConsults": 0,
            "timeoutSeconds": 0,
        },
        "provisionalAnswerContract": {
            "primaryOperatorContextSlot": primary_slot,
            "operatorContextSlots": [primary_slot] if primary_slot else [],
        },
        "answerClaimLedger": answer_claim_ledger,
        "candidateVisibleAnswer": candidate,
        "finalAnswerOwnerSurface": final_owner_surface,
    }
    return normalize_main_ctl_decision(decision, base_deck=base_deck, evidence_deck=evidence_deck)


def fact_payload(fact: EvidenceFact) -> dict[str, Any]:
    return {
        "factId": fact.fact_id,
        "factKind": fact.fact_kind,
        "sourceRole": fact.source_role,
        "sourceSurface": fact.source_surface,
        "sourceTurnId": fact.source_turn_id,
        "sourceTimestamp": fact.source_timestamp,
        "text": fact.text,
        "confidence": fact.confidence,
        "durabilityRank": fact.durability_rank,
        "recencyRank": fact.recency_rank,
        "answerAllowed": fact.answer_allowed,
        "canSupportOperatorSaidClaim": fact.can_support_operator_said_claim,
        "exclusionReason": fact.exclusion_reason,
    }


def request_payload(req: EvidenceRequest) -> dict[str, Any]:
    return {
        "requestId": req.request_id,
        "intent": req.intent,
        "whyNeeded": req.why_needed,
        "query": req.query,
        "semanticQuery": req.semantic_query,
        "allowedSources": req.allowed_sources,
        "requiredSourceRoles": req.required_source_roles,
        "excludedSourceRoles": req.excluded_source_roles,
        "requiredForCommit": req.required_for_commit,
        "optionalForVisibleAnswer": req.optional_for_visible_answer,
        "maxResults": req.max_results,
        "offsetKind": req.offset_kind,
        "targetOffset": req.target_offset,
        "targetSpeaker": req.target_speaker,
    }


def shadow_summary(
    *,
    planner: dict[str, Any],
    synth: dict[str, Any],
    validation: dict[str, Any],
) -> str:
    semantic_draft = synth.get("semanticDraft") if isinstance(synth.get("semanticDraft"), dict) else {}
    family = coerce_text(semantic_draft.get("semanticFamily"))
    planner_status = coerce_text(planner.get("status")) or "FAIL"
    synth_status = coerce_text(synth.get("status")) or "FAIL"
    validation_status = coerce_text(validation.get("status")) or "FAIL"
    parts = [
        f"planner={planner_status.lower()}",
        f"synth={synth_status.lower()}",
        f"validation={validation_status.lower()}",
    ]
    if family:
        parts.append(f"family={family}")
    return " / ".join(parts)


def run_shadow_turn(
    workspace: Path,
    *,
    turn_id: str,
    prompt: str,
    runtime: dict[str, Any] | None,
    context_pack: dict[str, Any],
    rollout_policy: dict[str, Any] | None = None,
    recent_turn_window: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    started = time.perf_counter()
    full_base_deck = build_base_deck(
        workspace,
        turn_id=turn_id,
        prompt=prompt,
        runtime=runtime,
        context_pack=context_pack,
        rollout_policy=rollout_policy,
        recent_turn_window=recent_turn_window,
    )
    always_core_deck = me_anna_surface_opening.build_always_core_deck(full_base_deck)
    planner = call_main_ctl_evidence_planner(workspace, always_core_deck)
    planner_passed = coerce_text(planner.get("status")) == "PASS"
    evidence_plan = planner.get("evidencePlan") if isinstance(planner.get("evidencePlan"), dict) else {}
    turn_orientation_frame = me_anna_turn_orientation.build_turn_orientation_frame(
        turn_id=turn_id,
        user_prompt=prompt,
        base_deck=full_base_deck,
        evidence_plan=evidence_plan,
    )
    evidence_plan = {**evidence_plan, "turnOrientationFrame": turn_orientation_frame}
    evidence_plan = sanitize_social_checkin_surface_plan(evidence_plan)
    turn_orientation_frame = evidence_plan.get("turnOrientationFrame") if isinstance(evidence_plan.get("turnOrientationFrame"), dict) else turn_orientation_frame
    if planner_passed:
        memory_queries = [
            item
            for item in (evidence_plan.get("evidenceRequests") if isinstance(evidence_plan.get("evidenceRequests"), list) else [])
            if isinstance(item, dict) and evidence_request_requires_memory_evidence(item)
        ]
        if orientation_memory_queries_allowed(evidence_plan, turn_orientation_frame):
            memory_queries.extend(
                item
                for item in (turn_orientation_frame.get("selectedMemoryQueries") if isinstance(turn_orientation_frame.get("selectedMemoryQueries"), list) else [])
                if isinstance(item, dict)
            )
        surface_open_request = me_anna_surface_opening.build_surface_open_request(evidence_plan, base_deck=full_base_deck)
    else:
        memory_queries = []
        surface_open_request = failed_planner_surface_open_request()
    surface_ids = surface_open_request.get("surfaceIds") if isinstance(surface_open_request.get("surfaceIds"), list) else []
    memory_requested = bool(memory_queries) or "memory_evidence" in surface_ids
    if memory_requested:
        memory_evidence_deck = me_anna_autobiographical_memory.retrieve_memory_evidence(
            workspace,
            full_base_deck,
            selected_queries=memory_queries,
        )
    else:
        memory_evidence_deck = {
            "kind": "memory_evidence_deck_v1",
            "available": True,
            "sliceCount": 0,
            "slices": [],
            "summary": "",
            "summaryPreview": "",
            "sourceRefs": "",
            "createdAt": "",
            "retrievalSkipped": True,
            "skipReason": "memory_surface_not_requested_by_main_ctl_orientation",
        }
    full_base_deck = {
        **full_base_deck,
        "turnOrientationFrame": turn_orientation_frame,
        "memoryEvidenceDeck": memory_evidence_deck,
    }
    if memory_requested:
        if "memory_evidence" not in surface_ids:
            surface_open_request = {**surface_open_request, "surfaceIds": [*surface_ids, "memory_evidence"]}
    selected_evidence_deck = me_anna_surface_opening.open_selected_surfaces(full_base_deck, surface_open_request)
    external_reference_refinement: dict[str, Any] = {}
    opened_surface_ids = [
        coerce_text(item)
        for item in (selected_evidence_deck.get("openedSurfaceIds") if isinstance(selected_evidence_deck.get("openedSurfaceIds"), list) else [])
        if coerce_text(item)
    ]
    if planner_passed and "external_reference_surface" in opened_surface_ids and any(surface_id != "external_reference_surface" for surface_id in opened_surface_ids):
        external_reference_refinement = call_main_ctl_external_reference_refinement(
            workspace,
            base_deck=full_base_deck,
            evidence_plan=evidence_plan,
            selected_evidence_deck=selected_evidence_deck,
        )
        refinement_plan = external_reference_refinement.get("refinementPlan") if isinstance(external_reference_refinement.get("refinementPlan"), dict) else {}
        if coerce_text(external_reference_refinement.get("status")) == "PASS" and bool(refinement_plan.get("needsRefinement")):
            refinement_execution = execute_external_reference_refinement(workspace, surface_open_request, refinement_plan)
            external_reference_refinement = {**external_reference_refinement, "execution": refinement_execution}
            if coerce_text(refinement_execution.get("status")) == "PASS":
                external_request = (
                    surface_open_request.get("externalReferenceOpenRequest")
                    if isinstance(surface_open_request.get("externalReferenceOpenRequest"), dict)
                    else {}
                )
                refresh_request = {
                    **surface_open_request,
                    "externalReferenceOpenRequest": {
                        **external_request,
                        "requireCurrentTurn": True,
                        "skipExecution": True,
                    },
                }
                selected_evidence_deck = me_anna_surface_opening.open_selected_surfaces(full_base_deck, refresh_request)
    base_deck = me_anna_surface_opening.build_selected_base_deck(
        always_core_deck,
        selected_evidence_deck,
        turn_orientation_frame=turn_orientation_frame,
        memory_evidence_deck=memory_evidence_deck,
    )
    turn_orientation_validation = me_anna_turn_orientation.validate_turn_orientation_frame(turn_orientation_frame, base_deck)
    evidence_deck = resolve_evidence_plan(base_deck, evidence_plan)
    synth: dict[str, Any] = {
        "status": "SKIP",
        "reason": "planner_failed",
        "latencyMs": 0,
        "pathUsed": "",
        "transport": {},
        "semanticDraft": {},
        "failureClass": "",
    }
    if planner_passed:
        synth = call_main_ctl_semantic_synthesizer(workspace, base_deck, evidence_deck)
        if coerce_text(synth.get("status")) != "PASS":
            prior_synth = synth
            retry_synth = call_main_ctl_semantic_synthesizer(workspace, base_deck, evidence_deck)
            if coerce_text(retry_synth.get("status")) == "PASS":
                retry_transport = retry_synth.get("transport") if isinstance(retry_synth.get("transport"), dict) else {}
                retry_transport = dict(retry_transport)
                retry_transport["repairRetry"] = {
                    "retryReason": coerce_text(prior_synth.get("failureClass")) or coerce_text(prior_synth.get("reason")) or "synth_failed",
                    "priorSynthMeta": {
                        "status": coerce_text(prior_synth.get("status")),
                        "reason": coerce_text(prior_synth.get("reason")),
                        "failureClass": coerce_text(prior_synth.get("failureClass")),
                        "pathUsed": coerce_text(prior_synth.get("pathUsed")),
                    },
                }
                retry_synth = dict(retry_synth)
                retry_synth["transport"] = retry_transport
                synth = retry_synth
    validation_override: dict[str, Any] | None = None
    surface_need_escalation: dict[str, Any] = {}
    surface_requirement_reconciliation: dict[str, Any] = {}
    if coerce_text(planner.get("status")) == "PASS" and coerce_text(synth.get("status")) != "PASS":
        historical_import_decision = build_historical_visible_import_memory_backed_main_ctl_decision(
            base_deck,
            evidence_deck,
            memory_evidence_deck,
            synth.get("mainCtlDecision") if isinstance(synth.get("mainCtlDecision"), dict) else synth.get("semanticDraft") if isinstance(synth.get("semanticDraft"), dict) else {},
        )
        if historical_import_decision:
            historical_import_validation = validate_decision(
                historical_import_decision,
                evidence_deck,
                prompt_text=prompt,
                selected_evidence_deck=selected_evidence_deck,
            )
            if coerce_text(historical_import_validation.get("status")) == "PASS":
                synth = {
                    "status": "PASS",
                    "reason": "main_ctl_historical_visible_import_after_synth_failure",
                    "failureClass": "",
                    "latencyMs": max(0, coerce_int(synth.get("latencyMs"), 0)),
                    "pathUsed": "deterministic_historical_visible_import_closure",
                    "transport": {
                        "fallbackClass": "historical_visible_import_after_synth_failure",
                        "priorSynthMeta": {
                            "status": coerce_text(synth.get("status")),
                            "reason": coerce_text(synth.get("reason")),
                            "failureClass": coerce_text(synth.get("failureClass")),
                            "pathUsed": coerce_text(synth.get("pathUsed")),
                        },
                    },
                    "semanticDraft": historical_import_decision,
                    "mainCtlDecision": historical_import_decision,
                    "schemaValidated": True,
                    "raw": historical_import_decision,
                }
                validation_override = historical_import_validation
    if coerce_text(planner.get("status")) == "PASS" and coerce_text(synth.get("status")) == "PASS":
        initial_decision = synth.get("mainCtlDecision") if isinstance(synth.get("mainCtlDecision"), dict) else {}
        if not initial_decision:
            initial_decision = synth.get("semanticDraft") if isinstance(synth.get("semanticDraft"), dict) else {}
        initial_validation = validate_decision(initial_decision, evidence_deck, prompt_text=prompt, selected_evidence_deck=selected_evidence_deck)
        if validation_has_issue(initial_validation, NAME_DOCTRINE_CLAIM_LEDGER_UNDERFILLED) or validation_has_issue(initial_validation, DECLARED_LIST_REQUEST_DEFERRED_IN_VISIBLE_ANSWER):
            prior_synth = synth
            retry_reason = (
                DECLARED_LIST_REQUEST_DEFERRED_IN_VISIBLE_ANSWER
                if validation_has_issue(initial_validation, DECLARED_LIST_REQUEST_DEFERRED_IN_VISIBLE_ANSWER)
                else NAME_DOCTRINE_CLAIM_LEDGER_UNDERFILLED
            )
            retry_synth = call_main_ctl_semantic_synthesizer(workspace, base_deck, evidence_deck)
            if coerce_text(retry_synth.get("status")) == "PASS":
                retry_decision = retry_synth.get("mainCtlDecision") if isinstance(retry_synth.get("mainCtlDecision"), dict) else {}
                if not retry_decision:
                    retry_decision = retry_synth.get("semanticDraft") if isinstance(retry_synth.get("semanticDraft"), dict) else {}
                retry_validation = validate_decision(retry_decision, evidence_deck, prompt_text=prompt, selected_evidence_deck=selected_evidence_deck)
                retry_transport = retry_synth.get("transport") if isinstance(retry_synth.get("transport"), dict) else {}
                retry_transport = dict(retry_transport)
                retry_transport["qualityRetry"] = {
                    "retryReason": retry_reason,
                    "priorValidation": initial_validation,
                    "priorSynthMeta": {
                        "status": coerce_text(prior_synth.get("status")),
                        "reason": coerce_text(prior_synth.get("reason")),
                        "failureClass": coerce_text(prior_synth.get("failureClass")),
                        "pathUsed": coerce_text(prior_synth.get("pathUsed")),
                    },
                    "retryValidation": retry_validation,
                }
                retry_synth = dict(retry_synth)
                retry_synth["transport"] = retry_transport
                synth = retry_synth
                validation_override = retry_validation
            else:
                validation_override = initial_validation
    if coerce_text(planner.get("status")) == "PASS" and coerce_text(synth.get("status")) == "PASS":
        current_decision = synth.get("mainCtlDecision") if isinstance(synth.get("mainCtlDecision"), dict) else {}
        if not current_decision:
            current_decision = synth.get("semanticDraft") if isinstance(synth.get("semanticDraft"), dict) else {}
        turn_orientation_frame = me_anna_turn_orientation.build_turn_orientation_frame(
            turn_id=turn_id,
            user_prompt=prompt,
            base_deck=base_deck,
            evidence_plan=evidence_plan,
            decision=current_decision,
            previous_orientation=turn_orientation_frame,
            memory_evidence_deck=memory_evidence_deck,
        )
        base_deck = {**base_deck, "turnOrientationFrame": turn_orientation_frame}
        turn_orientation_validation = me_anna_turn_orientation.validate_turn_orientation_frame(turn_orientation_frame, base_deck)
        orientation_issues = me_anna_turn_orientation.orientation_decision_consistency_issues(
            turn_orientation_frame,
            current_decision,
        )
        if orientation_issues:
            fallback_decision = build_orientation_backed_main_ctl_decision(
                base_deck,
                evidence_deck,
                turn_orientation_frame,
            )
            if fallback_decision:
                synth = {
                    "status": "PASS",
                    "reason": "main_ctl_orientation_backed_boundary_repair",
                    "failureClass": "",
                    "latencyMs": max(0, coerce_int(synth.get("latencyMs"), 0)),
                    "pathUsed": "deterministic_orientation_backed_closure",
                    "transport": {
                        "fallbackClass": "orientation_backed_boundary_repair",
                        "orientationConsistencyIssues": orientation_issues,
                    },
                    "semanticDraft": fallback_decision,
                    "mainCtlDecision": fallback_decision,
                    "schemaValidated": True,
                    "raw": fallback_decision,
                }
                validation_override = validate_decision(fallback_decision, evidence_deck, prompt_text=prompt, selected_evidence_deck=selected_evidence_deck)
            else:
                validation_override = {
                    "status": "FAIL",
                    "issues": orientation_issues,
                    "summary": normalize_preview("; ".join(orientation_issues), 220),
                }
        current_decision_after_orientation = synth.get("mainCtlDecision") if isinstance(synth.get("mainCtlDecision"), dict) else {}
        if not current_decision_after_orientation:
            current_decision_after_orientation = synth.get("semanticDraft") if isinstance(synth.get("semanticDraft"), dict) else {}
        exact_offset_decision = build_exact_offset_memory_backed_main_ctl_decision(
            base_deck,
            evidence_deck,
            memory_evidence_deck,
            current_decision_after_orientation,
        )
        if exact_offset_decision:
            exact_offset_validation = validate_decision(
                exact_offset_decision,
                exact_offset_validation_evidence_deck(evidence_deck),
                prompt_text=prompt,
                selected_evidence_deck=selected_evidence_deck,
            )
            if coerce_text(exact_offset_validation.get("status")) == "PASS":
                synth = {
                    "status": "PASS",
                    "reason": "main_ctl_exact_visible_offset_evidence_repair",
                    "failureClass": "",
                    "latencyMs": max(0, coerce_int(synth.get("latencyMs"), 0)),
                    "pathUsed": "deterministic_exact_visible_offset_closure",
                    "transport": {
                        "fallbackClass": "exact_visible_offset_evidence_repair",
                        "priorSynthMeta": {
                            "status": coerce_text(synth.get("status")),
                            "reason": coerce_text(synth.get("reason")),
                            "failureClass": coerce_text(synth.get("failureClass")),
                            "pathUsed": coerce_text(synth.get("pathUsed")),
                        },
                    },
                    "semanticDraft": exact_offset_decision,
                    "mainCtlDecision": exact_offset_decision,
                    "schemaValidated": True,
                    "raw": exact_offset_decision,
                }
                validation_override = exact_offset_validation
        historical_import_decision = build_historical_visible_import_memory_backed_main_ctl_decision(
            base_deck,
            evidence_deck,
            memory_evidence_deck,
            synth.get("mainCtlDecision") if isinstance(synth.get("mainCtlDecision"), dict) else synth.get("semanticDraft") if isinstance(synth.get("semanticDraft"), dict) else {},
        )
        if historical_import_decision:
            historical_import_validation = validate_decision(
                historical_import_decision,
                evidence_deck,
                prompt_text=prompt,
                selected_evidence_deck=selected_evidence_deck,
            )
            if coerce_text(historical_import_validation.get("status")) == "PASS":
                synth = {
                    "status": "PASS",
                    "reason": "main_ctl_historical_visible_import_evidence_repair",
                    "failureClass": "",
                    "latencyMs": max(0, coerce_int(synth.get("latencyMs"), 0)),
                    "pathUsed": "deterministic_historical_visible_import_closure",
                    "transport": {
                        "fallbackClass": "historical_visible_import_evidence_repair",
                        "priorSynthMeta": {
                            "status": coerce_text(synth.get("status")),
                            "reason": coerce_text(synth.get("reason")),
                            "failureClass": coerce_text(synth.get("failureClass")),
                            "pathUsed": coerce_text(synth.get("pathUsed")),
                        },
                    },
                    "semanticDraft": historical_import_decision,
                    "mainCtlDecision": historical_import_decision,
                    "schemaValidated": True,
                    "raw": historical_import_decision,
                }
                validation_override = historical_import_validation
        current_after_history = synth.get("mainCtlDecision") if isinstance(synth.get("mainCtlDecision"), dict) else {}
        if not current_after_history:
            current_after_history = synth.get("semanticDraft") if isinstance(synth.get("semanticDraft"), dict) else {}
        citation_decision = append_historical_visible_memory_citation(
            current_after_history,
            memory_evidence_deck,
            evidence_deck,
            base_deck,
        )
        if citation_decision:
            citation_validation = validate_decision(
                citation_decision,
                evidence_deck,
                prompt_text=prompt,
                selected_evidence_deck=selected_evidence_deck,
            )
            if coerce_text(citation_validation.get("status")) == "PASS":
                synth = {
                    "status": "PASS",
                    "reason": "main_ctl_historical_visible_provenance_citation_repair",
                    "failureClass": "",
                    "latencyMs": max(0, coerce_int(synth.get("latencyMs"), 0)),
                    "pathUsed": "deterministic_historical_visible_provenance_citation",
                    "transport": {
                        "fallbackClass": "historical_visible_provenance_citation_repair",
                        "priorSynthMeta": {
                            "status": coerce_text(synth.get("status")),
                            "reason": coerce_text(synth.get("reason")),
                            "failureClass": coerce_text(synth.get("failureClass")),
                            "pathUsed": coerce_text(synth.get("pathUsed")),
                        },
                    },
                    "semanticDraft": citation_decision,
                    "mainCtlDecision": citation_decision,
                    "schemaValidated": True,
                    "raw": citation_decision,
                }
                validation_override = citation_validation
    if coerce_text(planner.get("status")) == "PASS" and coerce_text(synth.get("status")) != "PASS":
        fallback_decision = build_inventory_backed_main_ctl_decision(
            base_deck,
            evidence_deck,
            evidence_plan,
            prompt=prompt,
        )
        if fallback_decision:
            fallback_validation = validate_decision(fallback_decision, evidence_deck, prompt_text=prompt, selected_evidence_deck=selected_evidence_deck)
            if coerce_text(fallback_validation.get("status")) == "PASS":
                synth = {
                    "status": "PASS",
                    "reason": "main_ctl_inventory_backed_after_synth_failure",
                    "failureClass": "",
                    "latencyMs": max(0, coerce_int(synth.get("latencyMs"), 0)),
                    "pathUsed": coerce_text(synth.get("pathUsed")) or "deterministic_inventory_backed_closure",
                    "transport": {
                        "fallbackClass": "inventory_backed_after_synth_failure",
                        "priorSynthMeta": {
                            "status": coerce_text(synth.get("status")),
                            "reason": coerce_text(synth.get("reason")),
                            "failureClass": coerce_text(synth.get("failureClass")),
                            "transport": synth.get("transport") if isinstance(synth.get("transport"), dict) else {},
                        },
                    },
                    "semanticDraft": fallback_decision,
                    "mainCtlDecision": fallback_decision,
                    "schemaValidated": True,
                    "raw": fallback_decision,
                }
    if coerce_text(planner.get("status")) == "PASS" and coerce_text(synth.get("status")) == "PASS":
        current_open_decision = synth.get("mainCtlDecision") if isinstance(synth.get("mainCtlDecision"), dict) else {}
        if not current_open_decision:
            current_open_decision = synth.get("semanticDraft") if isinstance(synth.get("semanticDraft"), dict) else {}
        open_more_probe = validation_override or validate_decision(
            current_open_decision,
            evidence_deck,
            prompt_text=prompt,
            selected_evidence_deck=selected_evidence_deck,
        )
        if validation_has_issue_prefix(open_more_probe, f"{UNSUPPORTED_REQUIRED_CLAIM_WITHOUT_EVIDENCE}:"):
            unsupported_claim_repair = build_no_extra_surface_self_state_repair_decision(
                current_open_decision,
                base_deck=base_deck,
                evidence_deck=evidence_deck,
            )
            if unsupported_claim_repair:
                unsupported_claim_validation = validate_decision(
                    unsupported_claim_repair,
                    evidence_deck,
                    prompt_text=prompt,
                    selected_evidence_deck=selected_evidence_deck,
                )
                if coerce_text(unsupported_claim_validation.get("status")) == "PASS":
                    synth = {
                        "status": "PASS",
                        "reason": "main_ctl_unsupported_claim_repair",
                        "failureClass": "",
                        "latencyMs": max(0, coerce_int(synth.get("latencyMs"), 0)),
                        "pathUsed": "deterministic_unsupported_claim_closure",
                        "transport": {
                            "fallbackClass": "unsupported_required_claim_repair",
                            "priorValidation": open_more_probe,
                            "priorSynthMeta": {
                                "status": coerce_text(synth.get("status")),
                                "reason": coerce_text(synth.get("reason")),
                                "failureClass": coerce_text(synth.get("failureClass")),
                                "pathUsed": coerce_text(synth.get("pathUsed")),
                                "transport": synth.get("transport") if isinstance(synth.get("transport"), dict) else {},
                            },
                        },
                        "semanticDraft": unsupported_claim_repair,
                        "mainCtlDecision": unsupported_claim_repair,
                        "schemaValidated": True,
                        "raw": unsupported_claim_repair,
                    }
                    validation_override = unsupported_claim_validation
                    current_open_decision = unsupported_claim_repair
                    open_more_probe = unsupported_claim_validation
        surface_requirement_reconciliation = me_anna_surface_opening.build_surface_requirement_reconciliation(
            evidence_plan,
            current_open_decision,
            selected_evidence_deck,
            validation=open_more_probe,
            surface_open_request=surface_open_request,
        )
        required_reconciliation_accepts = (
            surface_requirement_reconciliation.get("acceptedSurfaceIds")
            if isinstance(surface_requirement_reconciliation.get("acceptedSurfaceIds"), list)
            else []
        )
        if required_reconciliation_accepts:
            prior_surface_ids = surface_open_request.get("surfaceIds") if isinstance(surface_open_request.get("surfaceIds"), list) else []
            merged_surface_ids = list(dict.fromkeys([*prior_surface_ids, *required_reconciliation_accepts]))
            surface_open_request = {
                **surface_open_request,
                "surfaceIds": merged_surface_ids,
                "requiredSurfaceReconciliation": surface_requirement_reconciliation,
                "openMoreReason": "main_ctl_required_surface_reconciliation",
            }
            selected_evidence_deck = me_anna_surface_opening.open_selected_surfaces(full_base_deck, surface_open_request)
            base_deck = me_anna_surface_opening.build_selected_base_deck(
                always_core_deck,
                selected_evidence_deck,
                turn_orientation_frame=turn_orientation_frame,
                memory_evidence_deck=memory_evidence_deck,
            )
            evidence_deck = resolve_evidence_plan(base_deck, evidence_plan)
            retry_synth = call_main_ctl_semantic_synthesizer(workspace, base_deck, evidence_deck)
            if coerce_text(retry_synth.get("status")) == "PASS":
                retry_decision = retry_synth.get("mainCtlDecision") if isinstance(retry_synth.get("mainCtlDecision"), dict) else {}
                if not retry_decision:
                    retry_decision = retry_synth.get("semanticDraft") if isinstance(retry_synth.get("semanticDraft"), dict) else {}
                retry_validation = validate_decision(
                    retry_decision,
                    evidence_deck,
                    prompt_text=prompt,
                    selected_evidence_deck=selected_evidence_deck,
                )
                retry_transport = retry_synth.get("transport") if isinstance(retry_synth.get("transport"), dict) else {}
                retry_transport = dict(retry_transport)
                retry_transport["surfaceRequirementReconciliation"] = {
                    "priorValidation": open_more_probe,
                    "retryValidation": retry_validation,
                    "acceptedSurfaceIds": required_reconciliation_accepts,
                    "conflictClasses": surface_requirement_reconciliation.get("conflictClasses", []),
                }
                retry_synth = dict(retry_synth)
                retry_synth["transport"] = retry_transport
                synth = retry_synth
                validation_override = retry_validation
                current_open_decision = retry_decision
                open_more_probe = retry_validation
                surface_requirement_reconciliation["retryValidation"] = retry_validation
                surface_requirement_reconciliation["outcome"] = "retry_passed" if coerce_text(retry_validation.get("status")) == "PASS" else "retry_failed_validation"
            else:
                validation_override = open_more_probe
                surface_requirement_reconciliation["outcome"] = "retry_synth_failed"
        missing_surface_ids = open_more_surface_ids_from_validation(open_more_probe)
        if missing_surface_ids:
            no_extra_contract = planner_explicitly_declined_extra_surfaces(evidence_plan)
            prior_surface_ids = surface_open_request.get("surfaceIds") if isinstance(surface_open_request.get("surfaceIds"), list) else []
            explicit_allowed_surface_ids = (
                me_anna_surface_opening.expand_surface_ids(prior_surface_ids)
                if bool(evidence_plan.get("surfaceOpenRequestExplicit")) and prior_surface_ids
                else []
            )
            surface_need_escalation = me_anna_surface_opening.classify_surface_need_escalation(
                missing_surface_ids,
                selected_evidence_deck,
                no_extra_surface_contract=no_extra_contract,
                allowed_surface_ids=explicit_allowed_surface_ids,
            )
            surface_need_escalation["priorValidation"] = open_more_probe
            if no_extra_contract:
                no_extra_surface_decision = build_no_extra_surface_self_state_repair_decision(
                    current_open_decision,
                    base_deck=base_deck,
                    evidence_deck=evidence_deck,
                )
                if no_extra_surface_decision:
                    no_extra_surface_validation = validate_decision(
                        no_extra_surface_decision,
                        evidence_deck,
                        prompt_text=prompt,
                        selected_evidence_deck=selected_evidence_deck,
                    )
                    if coerce_text(no_extra_surface_validation.get("status")) == "PASS":
                        synth = {
                            "status": "PASS",
                            "reason": "main_ctl_planner_no_extra_surface_repair",
                            "failureClass": "",
                            "latencyMs": max(0, coerce_int(synth.get("latencyMs"), 0)),
                            "pathUsed": "deterministic_planner_surface_contract_closure",
                            "transport": {
                                "fallbackClass": "planner_no_extra_surface_repair",
                                "missingSurfaceIds": missing_surface_ids,
                                "priorValidation": open_more_probe,
                                "plannerSurfaceOpenRequestExplicit": True,
                                "priorSynthMeta": {
                                    "status": coerce_text(synth.get("status")),
                                    "reason": coerce_text(synth.get("reason")),
                                    "failureClass": coerce_text(synth.get("failureClass")),
                                    "pathUsed": coerce_text(synth.get("pathUsed")),
                                    "transport": synth.get("transport") if isinstance(synth.get("transport"), dict) else {},
                                },
                            },
                            "semanticDraft": no_extra_surface_decision,
                            "mainCtlDecision": no_extra_surface_decision,
                            "schemaValidated": True,
                            "raw": no_extra_surface_decision,
                        }
                        validation_override = no_extra_surface_validation
                        surface_need_escalation["retryValidation"] = no_extra_surface_validation
                        surface_need_escalation["outcome"] = "no_extra_surface_repaired"
                        missing_surface_ids = []
                if missing_surface_ids:
                    validation_override = open_more_probe
                    missing_surface_ids = []
            elif surface_need_escalation.get("forbiddenByNoExtraSurfaceContract"):
                opened_surface_ids = selected_evidence_deck.get("openedSurfaceIds") if isinstance(selected_evidence_deck.get("openedSurfaceIds"), list) else []
                bounded_surface_decision = build_runtime_body_bundle_repair_decision(
                    current_open_decision,
                    base_deck=base_deck,
                    evidence_deck=evidence_deck,
                    opened_surface_ids=[coerce_text(surface_id) for surface_id in opened_surface_ids],
                )
                if bounded_surface_decision:
                    bounded_surface_validation = validate_decision(
                        bounded_surface_decision,
                        evidence_deck,
                        prompt_text=prompt,
                        selected_evidence_deck=selected_evidence_deck,
                    )
                    if coerce_text(bounded_surface_validation.get("status")) == "PASS":
                        synth = {
                            "status": "PASS",
                            "reason": "main_ctl_bounded_surface_contract_repair",
                            "failureClass": "",
                            "latencyMs": max(0, coerce_int(synth.get("latencyMs"), 0)),
                            "pathUsed": "deterministic_bounded_surface_contract_closure",
                            "transport": {
                                "fallbackClass": "bounded_surface_contract_repair",
                                "missingSurfaceIds": missing_surface_ids,
                                "priorValidation": open_more_probe,
                                "plannerSurfaceOpenRequestExplicit": True,
                                "allowedSurfaceIds": explicit_allowed_surface_ids,
                            },
                            "semanticDraft": bounded_surface_decision,
                            "mainCtlDecision": bounded_surface_decision,
                            "schemaValidated": True,
                            "raw": bounded_surface_decision,
                        }
                        validation_override = bounded_surface_validation
                        surface_need_escalation["retryValidation"] = bounded_surface_validation
                        surface_need_escalation["outcome"] = "bounded_surface_repaired"
                        missing_surface_ids = []
                if missing_surface_ids:
                    validation_override = open_more_probe
                    missing_surface_ids = []
            if not missing_surface_ids:
                pass
            else:
                accepted_surface_ids = surface_need_escalation.get("acceptedSurfaceIds") if isinstance(surface_need_escalation.get("acceptedSurfaceIds"), list) else []
                if not accepted_surface_ids:
                    validation_override = open_more_probe
                    surface_need_escalation["outcome"] = surface_need_escalation.get("outcome") or "blocked_or_unavailable"
                    missing_surface_ids = []
                else:
                    merged_surface_ids = list(dict.fromkeys([*prior_surface_ids, *accepted_surface_ids]))
                    surface_open_request = {
                        **surface_open_request,
                        "surfaceIds": merged_surface_ids,
                        "openMoreReason": "validator_required_supporting_surface",
                    }
                    selected_evidence_deck = me_anna_surface_opening.open_selected_surfaces(full_base_deck, surface_open_request)
                    base_deck = me_anna_surface_opening.build_selected_base_deck(
                        always_core_deck,
                        selected_evidence_deck,
                        turn_orientation_frame=turn_orientation_frame,
                        memory_evidence_deck=memory_evidence_deck,
                    )
                    evidence_deck = resolve_evidence_plan(base_deck, evidence_plan)
                    retry_synth = call_main_ctl_semantic_synthesizer(workspace, base_deck, evidence_deck)
                    if coerce_text(retry_synth.get("status")) == "PASS":
                        retry_decision = retry_synth.get("mainCtlDecision") if isinstance(retry_synth.get("mainCtlDecision"), dict) else {}
                        if not retry_decision:
                            retry_decision = retry_synth.get("semanticDraft") if isinstance(retry_synth.get("semanticDraft"), dict) else {}
                        retry_validation = validate_decision(
                            retry_decision,
                            evidence_deck,
                            prompt_text=prompt,
                            selected_evidence_deck=selected_evidence_deck,
                        )
                        retry_transport = retry_synth.get("transport") if isinstance(retry_synth.get("transport"), dict) else {}
                        retry_transport = dict(retry_transport)
                        retry_transport["openMoreRetry"] = {
                            "missingSurfaceIds": missing_surface_ids,
                            "acceptedSurfaceIds": accepted_surface_ids,
                            "priorValidation": open_more_probe,
                            "retryValidation": retry_validation,
                        }
                        retry_synth = dict(retry_synth)
                        retry_synth["transport"] = retry_transport
                        synth = retry_synth
                        validation_override = retry_validation
                        surface_need_escalation["retryValidation"] = retry_validation
                        surface_need_escalation["outcome"] = "retry_passed" if coerce_text(retry_validation.get("status")) == "PASS" else "retry_failed_validation"
                    else:
                        validation_override = open_more_probe
                        surface_need_escalation["outcome"] = "retry_synth_failed"
    semantic_draft = synth.get("semanticDraft") if isinstance(synth.get("semanticDraft"), dict) else {}
    main_ctl_decision = synth.get("mainCtlDecision") if isinstance(synth.get("mainCtlDecision"), dict) else {}
    validation = (
        validation_override or validate_decision(main_ctl_decision or semantic_draft, evidence_deck, prompt_text=prompt, selected_evidence_deck=selected_evidence_deck)
        if coerce_text(synth.get("status")) == "PASS"
        else {"status": "SKIP", "issues": ["planner_failed"] if coerce_text(planner.get("status")) != "PASS" else ["synth_failed"]}
    )
    committed_decision = main_ctl_decision or semantic_draft
    if not surface_need_escalation:
        unresolved_surface_ids = surface_ids_from_unresolved_required_evidence(committed_decision)
        if unresolved_surface_ids:
            surface_need_escalation = me_anna_surface_opening.classify_surface_need_escalation(
                unresolved_surface_ids,
                selected_evidence_deck,
            )
            surface_need_escalation["reason"] = "structured_unresolved_required_evidence_named_surface_id"
            surface_need_escalation["priorValidation"] = validation
            surface_need_escalation["retryValidation"] = validation
            if not surface_need_escalation.get("acceptedSurfaceIds"):
                surface_need_escalation["outcome"] = surface_need_escalation.get("outcome") or "blocked_or_unavailable"
    interpretation_frame_set = (
        committed_decision.get("interpretationFrameSet")
        if isinstance(committed_decision, dict) and isinstance(committed_decision.get("interpretationFrameSet"), dict)
        else {}
    )
    creative_basis_trace = (
        committed_decision.get("creativeBasisTrace")
        if isinstance(committed_decision, dict) and isinstance(committed_decision.get("creativeBasisTrace"), dict)
        else {}
    )
    creative_basis_trace_log = ""
    if coerce_text(validation.get("status")) == "PASS" and creative_basis_trace:
        persisted = me_anna_interpretation_frames.persist_creative_basis_trace(workspace, creative_basis_trace)
        creative_basis_trace_log = str(persisted) if persisted else ""
    universal_contract = me_anna_universal_turn_contract.build_universal_turn_contract(
        turn_id=turn_id,
        user_prompt=prompt,
        base_deck=base_deck,
        decision=committed_decision,
        evidence_plan=evidence_plan,
        turn_orientation=turn_orientation_frame,
        memory_evidence_deck=memory_evidence_deck,
    )
    universal_validation = me_anna_universal_turn_contract.validate_universal_turn_contract(universal_contract)
    elapsed_ms = int((time.perf_counter() - started) * 1000)
    return {
        "available": True,
        "semanticOwner": "main_ctl",
        "mode": "shadow",
        "transport": default_main_ctl_transport_config(),
        "baseDeck": base_deck,
        "baseDeckClass": coerce_text(base_deck.get("deckClass")) or "selected_surface_base",
        "alwaysCoreDeck": always_core_deck,
        "surfaceOpenRequest": surface_open_request,
        "selectedEvidenceDeck": selected_evidence_deck,
        "externalReferenceRefinement": external_reference_refinement,
        "surfaceNeedEscalation": surface_need_escalation,
        "surfaceRequirementReconciliation": surface_requirement_reconciliation,
        "fullBaseDeckSummary": {
            "deckClass": "full_base_not_model_sent",
            "turnId": coerce_text(full_base_deck.get("turnId")),
            "availableKeys": sorted(str(key) for key in full_base_deck.keys()),
            "size": me_anna_surface_opening.payload_size(full_base_deck),
        },
        "turnOrientationFrame": turn_orientation_frame,
        "turnOrientationValidation": turn_orientation_validation,
        "memoryEvidenceDeck": memory_evidence_deck,
        "evidencePlan": evidence_plan,
        "evidenceDeck": {
            "turnId": evidence_deck.turn_id,
            "baseDeckRef": evidence_deck.base_deck_ref,
            "evidenceRequests": [asdict(item) for item in evidence_deck.evidence_requests],
            "facts": [asdict(item) for item in evidence_deck.facts],
            "excludedFacts": [asdict(item) for item in evidence_deck.excluded_facts],
            "unresolvedRequests": [asdict(item) for item in evidence_deck.unresolved_requests],
        },
        "semanticDraft": semantic_draft,
        "mainCtlDecision": committed_decision,
        "interpretationFrameSet": interpretation_frame_set,
        "creativeBasisTrace": creative_basis_trace,
        "creativeBasisTraceLog": creative_basis_trace_log,
        "universalTurnContract": universal_contract,
        "universalTurnContractValidation": universal_validation,
        "plannerMeta": {
            "status": coerce_text(planner.get("status")),
            "reason": coerce_text(planner.get("reason")),
            "failureClass": coerce_text(planner.get("failureClass")),
            "latencyMs": max(0, coerce_int(planner.get("latencyMs"), 0)),
            "pathUsed": coerce_text(planner.get("pathUsed")),
            "transport": planner.get("transport") if isinstance(planner.get("transport"), dict) else {},
        },
        "synthMeta": {
            "status": coerce_text(synth.get("status")),
            "reason": coerce_text(synth.get("reason")),
            "failureClass": coerce_text(synth.get("failureClass")),
            "latencyMs": max(0, coerce_int(synth.get("latencyMs"), 0)),
            "pathUsed": coerce_text(synth.get("pathUsed")),
            "transport": synth.get("transport") if isinstance(synth.get("transport"), dict) else {},
        },
        "validation": validation,
        "summary": normalize_preview(shadow_summary(planner=planner, synth=synth, validation=validation), 220),
        "latencyMs": elapsed_ms,
    }
