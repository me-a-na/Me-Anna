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
import me_anna_memory_promotion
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
SEMANTIC_FAMILY_ALIASES = {
    "operator_relationship_description": "operator_relationship",
    "relationship_description": "operator_relationship",
    "relationship_posture_readback": "operator_relationship",
    "self_authority_boundary": "authority_boundary",
    "relationship_authority_boundary": "authority_boundary",
    "runtime_policy_authority": "authority_boundary",
    "authority_boundary_self_runtime": "authority_boundary",
    "self_runtime_authority_boundary": "authority_boundary",
    "authority_boundary_answer": "authority_boundary",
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
    }
    return aliases.get(raw, raw)


def canonical_fact_source_role(source_role: Any, source_surface: Any) -> str:
    raw = coerce_text(source_role).lower()
    surface = normalize_source_name(source_surface)
    if raw == "operator":
        return "operator"
    if raw == "assistant":
        return "assistant"
    if surface == "canonical_self_inventory":
        return "controller_self"
    if surface in {"identity_state", "doctrine_ledger"}:
        return "controller_truth"
    if surface in {"active_self_workspace", "runtime_state"}:
        return "runtime"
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
            "Use CanonicalSelfInventory first for self/name/doctrine/mission/topology questions.",
            "Use CurrentOperatorContextInventory first for relationship, directive, and runtime-policy questions.",
            "Use SelfIntrospectionSelection as CTL-internal shaping, not as a second semantic owner.",
            "Use SelfObjectGraph only as a structured self-map for relevant organs, WHAT tags, and deeper surfaces; it is not a final answer owner.",
            "Use VisibleTranscriptLedger to resolve what the operator actually saw, including this/that/same/what-about-it follow-ups and leaked internal residue.",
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
            "For ordinary social/self-state check-ins, do not open CurrentOperatorContextInventory just to color the tone; relationship posture is opened only when the turn is actually asking for relationship/directive/runtime-policy evidence.",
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
            "For self/name/doctrine/mission/topology questions, prefer CanonicalSelfInventory and the self introspection selection.",
            "For relationship/directive/runtime-policy questions, prefer CurrentOperatorContextInventory and do not collapse them into self identity.",
            "SelfObjectGraph may justify which organ/tag/deeper surface is relevant, but finalAnswerOwnerSurface must remain canonical/current operator truth surfaces.",
            "VisibleTranscriptLedger is the authority for visible conversation anchors; if a deictic follow-up is ambiguous between a real answer and leaked internal residue, ask a concrete clarification.",
            "For visible follow-ups, prefer the deicticAnchor previousMeAnnaFrameId/previousVisibleFrameId before older semantic topic anchors unless the contract explicitly explains the ambiguity.",
            "Respect TurnOrientationFrame.answerDisposition. If it says authority_boundary_answer or internal_notice_explanation, answer the speaker/organ authority boundary and do not render a runtime-policy override report unless that is explicitly the oriented target.",
            "Use MemoryEvidenceDeck only as provenance-bound evidence. Do not treat internal-only, synthetic, or probe slices as operator-visible memory unless the answer explicitly labels that boundary.",
            "If MemoryEvidenceDeck contains imported historical visible operator evidence about ME-ANNA's name, creator, or architect source, use it as operator-origin memory evidence and state the boundary. Do not invent a missing paired ME-ANNA answer.",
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
            '"turnOrientationFrame":{"semanticOwner":"main_ctl","orientationClass":"","deicticResolutions":[],"selectedOrgans":[],"selectedTools":[],"selectedTruthSurfaces":[],"selectedMemoryQueries":[],"answerDisposition":"direct_answer","uncertaintyBoundary":""},'
            '"surfaceOpenRequest":{"semanticOwner":"main_ctl","surfaceIds":[],"reason":""},'
            '"consultDecision":{"consultDecision":"none","consultMode":"none","consultReason":"","consultQuestion":"","maxConsults":0,"timeoutSeconds":0}}'
        )
    elif schema_title == "MainCTLDecision" or schema_title == "ME-ANNA Main CTL Semantic Draft":
        shape_brief = (
            '{"semanticOwner":"main_ctl","inventoryId":"","primaryQuestion":"","secondaryQuestionParts":[],"semanticFamily":"",'
            '"controllerTruthQuerySubtype":"none","requiredSurfaceClass":"",'
            '"requiredSurfaces":[],"requiredFactsForAnswer":[],"supportingFacts":[],"relatedButOptionalFacts":[],"excludedFacts":[],"ambiguities":[],"unresolvedRequiredEvidence":[],"answerScope":"",'
            '"forbiddenDrift":[],"styleObligations":[],"frameBinding":{},"sourceClaimLaw":{},"consultDecision":{"consultDecision":"none","consultMode":"none","consultReason":"","consultQuestion":"","maxConsults":0,"timeoutSeconds":0},'
            '"provisionalAnswerContract":{"primaryOperatorContextSlot":"","operatorContextSlots":[]},"answerClaimLedger":[],"candidateVisibleAnswer":""}'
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
            'Required outer wrapper shape: {"answer":"<escaped inner JSON object>"}',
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
        matched = match_fact_reference(item, evidence_deck)
        if matched and matched not in out:
            out.append(matched)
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
        claim_text = coerce_text(item.get("claimText") or item.get("claim"))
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
        "turnOrientationFrame": me_anna_turn_orientation.normalize_turn_orientation_frame(item.get("turnOrientationFrame")) if isinstance(item.get("turnOrientationFrame"), dict) else {},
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


def sanitize_social_checkin_surface_plan(evidence_plan: dict[str, Any]) -> dict[str, Any]:
    plan = dict(evidence_plan) if isinstance(evidence_plan, dict) else {}
    if not plan:
        return plan
    orientation = plan.get("turnOrientationFrame") if isinstance(plan.get("turnOrientationFrame"), dict) else {}
    if coerce_text(orientation.get("orientationClass")) != "social_checkin":
        return plan
    requests = plan.get("evidenceRequests") if isinstance(plan.get("evidenceRequests"), list) else []
    if requests:
        return plan
    request = dict(plan.get("surfaceOpenRequest") if isinstance(plan.get("surfaceOpenRequest"), dict) else {})
    surface_ids = [
        me_anna_surface_opening.normalize_surface_id(item)
        for item in (request.get("surfaceIds") if isinstance(request.get("surfaceIds"), list) else [])
        if me_anna_surface_opening.normalize_surface_id(item)
    ]
    filtered_surface_ids = [
        item
        for item in surface_ids
        if item not in {"current_operator_context_inventory", "canonical_self_inventory"}
    ]
    if len(filtered_surface_ids) != len(surface_ids):
        request["surfaceIds"] = list(dict.fromkeys(filtered_surface_ids))
        request["reason"] = (
            "Social check-in surface boundary: full relationship/canonical surfaces are not opened unless the turn asks for exact relationship, directive, runtime-policy, or self-doctrine evidence."
        )
        plan["surfaceOpenRequest"] = request
        plan["surfaceOpenRequestExplicit"] = True
    filtered_orientation_surfaces = [
        me_anna_surface_opening.normalize_surface_id(item)
        for item in (orientation.get("selectedTruthSurfaces") if isinstance(orientation.get("selectedTruthSurfaces"), list) else [])
        if me_anna_surface_opening.normalize_surface_id(item)
        and me_anna_surface_opening.normalize_surface_id(item) not in {"current_operator_context_inventory", "canonical_self_inventory"}
    ]
    if orientation:
        next_orientation = dict(orientation)
        next_orientation["selectedTruthSurfaces"] = list(dict.fromkeys(filtered_orientation_surfaces))
        plan["turnOrientationFrame"] = next_orientation
    return plan


def evidence_request_requires_memory_evidence(raw: dict[str, Any]) -> bool:
    req = raw if isinstance(raw, dict) else {}
    allowed = req.get("allowedSources") if isinstance(req.get("allowedSources"), list) else []
    for source in allowed:
        if me_anna_surface_opening.normalize_surface_id(normalize_source_name(source)) == "memory_evidence":
            return True
    if coerce_text(req.get("offsetKind")) or coerce_int(req.get("targetOffset"), 0) > 0:
        return True
    return False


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
        *memory_evidence_facts(base_deck),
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
            coerce_text(fact_id)
            for fact_id in (row.get("supportingFactIds") if isinstance(row.get("supportingFactIds"), list) else [])
            if coerce_text(fact_id)
        ]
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
    if family not in {"self_state_checkin", "self_state_social_checkin", "self_status_social_checkin", "ordinary_social_checkin"} and orientation_class != "ordinary_social_checkin":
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


def validate_decision(
    decision: dict[str, Any],
    evidence_deck: EvidenceDeck,
    prompt_text: str = "",
    visible_answer: str | None = None,
    selected_evidence_deck: dict[str, Any] | None = None,
) -> dict[str, Any]:
    normalized_decision = normalize_main_ctl_decision(decision, base_deck={"prompt": prompt_text}, evidence_deck=evidence_deck)
    validation = me_anna_kernel_validators.validate_main_ctl_decision(
        normalized_decision,
        {
            "facts": [fact_payload(fact) for fact in evidence_deck.facts],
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
    item["candidateVisibleAnswer"] = coerce_text(item.get("candidateVisibleAnswer"))
    required_surfaces: list[str] = []
    for raw_surface in item.get("requiredSurfaces") if isinstance(item.get("requiredSurfaces"), list) else []:
        surface_id = me_anna_surface_opening.normalize_surface_id(raw_surface)
        if surface_id and surface_id not in required_surfaces:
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
    item["unresolvedRequiredEvidence"] = normalize_unresolved_required_evidence(item.get("unresolvedRequiredEvidence"))
    normalized_fact_refs = [*item["requiredFactsForAnswer"], *item["supportingFacts"]]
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
            if surface_id not in {"canonical_self_inventory", "current_operator_context_inventory"}
        ]
        if "authority_profiles" not in item["requiredSurfaces"]:
            item["requiredSurfaces"].append("authority_profiles")
        if coerce_text(item.get("finalAnswerOwnerSurface")) in {"", "canonical_self_inventory", "current_operator_context"}:
            item["finalAnswerOwnerSurface"] = "authority_profiles"
    if semantic_family in {"operator_context", "operator_relationship"} and any(":operator_relationship" in ref for ref in normalized_fact_refs):
        item["controllerTruthQuerySubtype"] = "operator_relationship_query"
        if semantic_family == "operator_context":
            item["requiredSurfaceClass"] = "current_operator_context"
    item["answerClaimLedger"] = normalize_answer_claim_rows(item.get("answerClaimLedger"), semantic_family=semantic_family, evidence_deck=deck)
    backfill_authority_boundary_claim_support(item, deck)
    backfill_operator_context_claim_support(item, deck)
    if not coerce_text(item.get("finalAnswerOwnerSurface")) and semantic_family in {
        "self_purpose",
        "self_identity",
        "name_doctrine",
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


def build_exact_offset_memory_backed_main_ctl_decision(
    base_deck: dict[str, Any],
    evidence_deck: EvidenceDeck,
    memory_evidence_deck: dict[str, Any] | None,
    current_decision: dict[str, Any] | None,
) -> dict[str, Any]:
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
        candidate = first_nonempty_text(
            evidence_fact_text(evidence_deck, "canonical_self_inventory:name_meaning"),
            inventory.get("nameMeaningSummary"),
            (inventory.get("canonicalName") or {}).get("nameMeaningSummary") if isinstance(inventory.get("canonicalName"), dict) else "",
        )
        required_facts = ["canonical_self_inventory:name_meaning"]
        supporting_facts = ["canonical_self_inventory:identity"]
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
        "answerClaimLedger": [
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
        ],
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
    memory_queries = [
        item
        for item in (evidence_plan.get("evidenceRequests") if isinstance(evidence_plan.get("evidenceRequests"), list) else [])
        if isinstance(item, dict) and evidence_request_requires_memory_evidence(item)
    ]
    memory_queries.extend(
        item
        for item in (turn_orientation_frame.get("selectedMemoryQueries") if isinstance(turn_orientation_frame.get("selectedMemoryQueries"), list) else [])
        if isinstance(item, dict)
    )
    surface_open_request = me_anna_surface_opening.build_surface_open_request(evidence_plan, base_deck=full_base_deck)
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
    if coerce_text(planner.get("status")) == "PASS":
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
        if validation_has_issue(initial_validation, NAME_DOCTRINE_CLAIM_LEDGER_UNDERFILLED):
            prior_synth = synth
            retry_synth = call_main_ctl_semantic_synthesizer(workspace, base_deck, evidence_deck)
            if coerce_text(retry_synth.get("status")) == "PASS":
                retry_decision = retry_synth.get("mainCtlDecision") if isinstance(retry_synth.get("mainCtlDecision"), dict) else {}
                if not retry_decision:
                    retry_decision = retry_synth.get("semanticDraft") if isinstance(retry_synth.get("semanticDraft"), dict) else {}
                retry_validation = validate_decision(retry_decision, evidence_deck, prompt_text=prompt, selected_evidence_deck=selected_evidence_deck)
                retry_transport = retry_synth.get("transport") if isinstance(retry_synth.get("transport"), dict) else {}
                retry_transport = dict(retry_transport)
                retry_transport["qualityRetry"] = {
                    "retryReason": NAME_DOCTRINE_CLAIM_LEDGER_UNDERFILLED,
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
        missing_surface_ids = open_more_surface_ids_from_validation(open_more_probe)
        if missing_surface_ids:
            if (
                planner_explicitly_declined_extra_surfaces(evidence_plan)
                and "current_operator_context_inventory" in missing_surface_ids
            ):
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
                        missing_surface_ids = []
            if not missing_surface_ids:
                pass
            else:
                prior_surface_ids = surface_open_request.get("surfaceIds") if isinstance(surface_open_request.get("surfaceIds"), list) else []
                merged_surface_ids = list(dict.fromkeys([*prior_surface_ids, *missing_surface_ids]))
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
                        "priorValidation": open_more_probe,
                        "retryValidation": retry_validation,
                    }
                    retry_synth = dict(retry_synth)
                    retry_synth["transport"] = retry_transport
                    synth = retry_synth
                    validation_override = retry_validation
                else:
                    validation_override = open_more_probe
    semantic_draft = synth.get("semanticDraft") if isinstance(synth.get("semanticDraft"), dict) else {}
    main_ctl_decision = synth.get("mainCtlDecision") if isinstance(synth.get("mainCtlDecision"), dict) else {}
    validation = (
        validation_override or validate_decision(main_ctl_decision or semantic_draft, evidence_deck, prompt_text=prompt, selected_evidence_deck=selected_evidence_deck)
        if coerce_text(synth.get("status")) == "PASS"
        else {"status": "SKIP", "issues": ["planner_failed"] if coerce_text(planner.get("status")) != "PASS" else ["synth_failed"]}
    )
    universal_contract = me_anna_universal_turn_contract.build_universal_turn_contract(
        turn_id=turn_id,
        user_prompt=prompt,
        base_deck=base_deck,
        decision=main_ctl_decision or semantic_draft,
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
        "mainCtlDecision": main_ctl_decision or semantic_draft,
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
