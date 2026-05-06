#!/usr/bin/env python3
"""Phase 14d selectable surface opening for Main/CTL turns.

This module does not classify operator language. Main/CTL chooses evidence
through structured requests; this code validates handles and opens matching
controller-owned surfaces.
"""

from __future__ import annotations

from typing import Any
import json
import re

import me_anna_organ_surface_catalog


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return int(default)


SURFACE_DEFINITIONS: dict[str, dict[str, str]] = {
    "canonical_self_inventory": {
        "kind": "truth_surface",
        "title": "CanonicalSelfInventory",
        "whatItIs": "Controller-owned current self truth inventory.",
        "whatItDoes": "Provides identity, name, doctrine, mission, topology, organ, and authority facts.",
        "authority": "truth_index_only",
    },
    "current_operator_context_inventory": {
        "kind": "truth_surface",
        "title": "CurrentOperatorContextInventory",
        "whatItIs": "Controller-owned current operator relationship/directive/runtime-policy inventory.",
        "whatItDoes": "Provides current relationship posture, pending directives, active directives, and runtime-policy override facts.",
        "authority": "truth_index_only",
    },
    "identity_doctrine_promoted_facts": {
        "kind": "truth_surface",
        "title": "IdentityDoctrinePromotedFacts",
        "whatItIs": "Promoted memory/fact state for identity and doctrine.",
        "whatItDoes": "Provides durable promoted facts backing self/doctrine readback.",
        "authority": "evidence_only",
    },
    "visible_transcript_ledger": {
        "kind": "memory_surface",
        "title": "VisibleTranscriptLedger",
        "whatItIs": "Delivery-grounded record of what the operator and ME-ANNA visibly saw.",
        "whatItDoes": "Resolves deictic references and exact visible-memory lookbacks.",
        "authority": "visible_memory_evidence",
    },
    "memory_evidence": {
        "kind": "memory_tool",
        "title": "AutobiographicalMemoryEvidence",
        "whatItIs": "Provenance-bound retrieval deck over visible transcript, imported history, and current memory surfaces.",
        "whatItDoes": "Returns exact evidence slices with timestamps, message ids, source kind, and visibility status.",
        "authority": "evidence_only",
    },
    "self_object_graph": {
        "kind": "self_map",
        "title": "SelfObjectGraph",
        "whatItIs": "Controller-owned graph index of ME-ANNA self/organs/surfaces.",
        "whatItDoes": "Selects relevant organs, WHATs, and deeper surfaces without owning final truth.",
        "authority": "selection_evidence_only",
    },
    "compact_self_map": {
        "kind": "self_map",
        "title": "CompactSelfMap",
        "whatItIs": "Compact self map used by CTL introspection.",
        "whatItDoes": "Provides current tags, organs, and inventory hints.",
        "authority": "selection_evidence_only",
    },
    "self_introspection_selection": {
        "kind": "selection_surface",
        "title": "SelfIntrospectionSelection",
        "whatItIs": "Current structured selection of relevant self surfaces.",
        "whatItDoes": "Helps select WHAT/tag/organ/deeper evidence without owning semantic meaning.",
        "authority": "selection_evidence_only",
    },
    "temporal_state": {
        "kind": "runtime_surface",
        "title": "TemporalState",
        "whatItIs": "Current runtime time/orchestration context.",
        "whatItDoes": "Anchors time, cadence, and temporal legality.",
        "authority": "runtime_evidence_only",
    },
    "active_referent": {
        "kind": "recent_context",
        "title": "ActiveReferent",
        "whatItIs": "Current controller-bound referent from recent turn state.",
        "whatItDoes": "Carries an active target when already structurally bound.",
        "authority": "evidence_only",
    },
    "recent_turns": {
        "kind": "recent_context",
        "title": "RecentTurnBundle",
        "whatItIs": "Recent operator and assistant turn summaries.",
        "whatItDoes": "Provides bounded recent continuity references.",
        "authority": "evidence_only",
    },
    "authority_profiles": {
        "kind": "law_surface",
        "title": "OrganAuthorityProfiles",
        "whatItIs": "Role law for Main, Backvoice, 11D, Temporal, graph, and transport.",
        "whatItDoes": "Constrains which organ may advise, notice, execute, or speak.",
        "authority": "controller_law",
    },
    "internal_notice_policy": {
        "kind": "law_surface",
        "title": "InternalNoticePolicy",
        "whatItIs": "Quarantine law for 11D/review/debug/internal notices.",
        "whatItDoes": "Prevents raw internal notices from becoming ME-ANNA visible speech.",
        "authority": "controller_law",
    },
}

SOURCE_TO_SURFACE = {
    "canonical_self_inventory": "canonical_self_inventory",
    "identity_state": "identity_doctrine_promoted_facts",
    "doctrine_ledger": "identity_doctrine_promoted_facts",
    "promoted_memory_facts": "identity_doctrine_promoted_facts",
    "controller_context_and_self": "current_operator_context_inventory",
    "controller_context_and_controller_self": "current_operator_context_inventory",
    "current_operator_context": "current_operator_context_inventory",
    "current_operator_context_inventory": "current_operator_context_inventory",
    "current_operator_context_truth": "current_operator_context_inventory",
    "current_operator_truth_surface": "current_operator_context_inventory",
    "current_operator_context_with_visible_grounding": "current_operator_context_inventory",
    "current_operator_truth_with_self_authority_boundary": "current_operator_context_inventory",
    "compact_self_map": "compact_self_map",
    "self_object_graph": "self_object_graph",
    "visible_transcript_ledger": "visible_transcript_ledger",
    "visible_transcript_ledger_exact_offset": "memory_evidence",
    "visible_transcript_historical_import": "memory_evidence",
    "memory_evidence": "memory_evidence",
    "autobiographical_memory": "memory_evidence",
    "provenance_memory_retrieval": "memory_evidence",
    "authority_profile": "authority_profiles",
    "authority_profiles": "authority_profiles",
    "organ_authority_profiles": "authority_profiles",
    "internal_notice_policy": "internal_notice_policy",
    "temporal_state": "temporal_state",
    "active_referent": "active_referent",
    "recent_visible_answer_frames": "recent_turns",
    "turn_bundle": "recent_turns",
    "active_self_workspace": "canonical_self_inventory",
}
SOURCE_TO_SURFACE.update(me_anna_organ_surface_catalog.source_aliases())


SURFACE_PAYLOAD_KEYS = {
    "canonical_self_inventory": ["canonicalSelfInventory"],
    "current_operator_context_inventory": ["currentOperatorContextInventory"],
    "identity_doctrine_promoted_facts": ["identityDoctrinePromotedFactsState"],
    "visible_transcript_ledger": ["visibleTranscriptLedger"],
    "memory_evidence": ["memoryEvidenceDeck", "memoryRetrievalInterface"],
    "self_object_graph": ["selfObjectGraph", "selfObjectGraphId"],
    "compact_self_map": ["compactSelfMap", "compactSelfMapId"],
    "self_introspection_selection": ["selfIntrospectionSelection"],
    "temporal_state": ["temporalAnchor"],
    "active_referent": ["activeReferent"],
    "recent_turns": ["recentVisibleFrames", "recentUserTurns", "recentAssistantTurns"],
    "authority_profiles": ["organAuthorityProfiles", "sourceRoleLaw", "authoritySeal", "turnSelfPacket"],
    "internal_notice_policy": ["internalNoticePolicy"],
}

SURFACE_APPROX_TOKEN_CAPS = {
    "canonical_self_inventory": 12000,
    "current_operator_context_inventory": 8000,
    "identity_doctrine_promoted_facts": 12000,
    "visible_transcript_ledger": 8000,
    "memory_evidence": 16000,
    "self_object_graph": 10000,
    "compact_self_map": 4000,
    "self_introspection_selection": 4000,
    "temporal_state": 2000,
    "active_referent": 3000,
    "recent_turns": 5000,
    "authority_profiles": 6000,
    "internal_notice_policy": 4000,
}
SURFACE_APPROX_TOKEN_CAPS.update(me_anna_organ_surface_catalog.token_caps())

SURFACE_BUNDLES: dict[str, list[str]] = {
    "current_self_state_bundle": [
        "subjective_state_surface",
        "awareness_router_surface",
        "continuity_spine_surface",
    ],
    "runtime_body_bundle": [
        "body_runtime_surface",
        "sensorium_surface",
    ],
    "full_current_condition_bundle": [
        "subjective_state_surface",
        "awareness_router_surface",
        "continuity_spine_surface",
        "body_runtime_surface",
        "sensorium_surface",
        "mission_arbitration_surface",
    ],
    "imaginarium_context_bundle": [
        "imaginarium_trace_surface",
        "context_attention_surface",
        "operator_evolution_contract_surface",
    ],
        "temporal_prior_bundle": [
            "temporal_prior_surface",
            "context_attention_surface",
            "turn_experience_trace_surface",
        ],
        "world_model_candidate_bundle": [
            "dreamerv3_candidate_surface",
            "dreamer_lite_rollout_surface",
            "temporal_prior_surface",
        ],
}

IDENTITY_SPINE_FAMILIES = {
    "self_name",
    "self_identity",
    "name_doctrine",
    "self_doctrine",
    "self_doctrine_capability_boundary",
    "self_doctrine_authority_boundary",
}

IDENTITY_SPINE_ORIENTATION_CLASSES = {
    "direct_self_name_readback",
    "self_name_readback",
    "name_doctrine_readback",
    "self_identity_readback",
}

IDENTITY_SPINE_REFS = {
    "canonical_self_inventory:identity",
    "canonical_self_inventory:name_meaning",
    "canonical_self_inventory:operator_bestowed_doctrine",
    "canonical_self_inventory:self_presentation_non_object",
    "canonicalName.nameMeaningSummary",
    "canonicalName.operatorBestowedDoctrine",
    "canonicalName.outerName",
    "canonicalName.selfHandle",
    "canonicalName.fullDoctrinalName",
    "canonicalSelfInventory.identity",
}

BROAD_CANONICAL_REF_PREFIXES = (
    "organInventory",
    "canonical_self_inventory:organ",
    "canonical_self_inventory:mission",
    "canonical_self_inventory:architect_mind",
    "canonical_self_inventory:authority",
    "canonicalSelfInventory.organs",
    "canonicalSelfInventory.mission",
    "canonicalSelfInventory.topology",
    "organs.",
    "mission.",
    "architectMind.",
)


def all_surface_definitions() -> dict[str, dict[str, Any]]:
    return {**SURFACE_DEFINITIONS, **me_anna_organ_surface_catalog.surface_definitions()}


def bundle_definitions() -> dict[str, dict[str, Any]]:
    return {
        bundle_id: {
            "bundleId": bundle_id,
            "surfaceIds": list(surface_ids),
            "semanticOwner": "main_ctl",
            "authority": "surface_expansion_policy_only",
        }
        for bundle_id, surface_ids in SURFACE_BUNDLES.items()
    }


def compact_text(value: Any, max_chars: int = 900) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def payload_size(value: Any) -> dict[str, int]:
    try:
        text = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    except Exception:
        text = coerce_text(value)
    return {"chars": len(text), "approxTokens": max(1, len(text) // 4) if text else 0}


def bounded_evidence_source_handles(base_deck: dict[str, Any], max_items: int = 16) -> list[dict[str, str]]:
    raw_sources = base_deck.get("availableEvidenceSources") if isinstance(base_deck.get("availableEvidenceSources"), list) else []
    out: list[dict[str, str]] = []
    for raw in raw_sources:
        if isinstance(raw, dict):
            source_id = coerce_text(raw.get("sourceId") or raw.get("name") or raw.get("source"))
            title = coerce_text(raw.get("title") or raw.get("description") or source_id)
        else:
            source_id = coerce_text(raw)
            title = source_id
        if not source_id:
            continue
        out.append({"sourceId": source_id, "summary": compact_text(title, 180)})
        if len(out) >= max_items:
            break
    return out


def build_surface_catalog(base_deck: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for surface_id, definition in SURFACE_DEFINITIONS.items():
        keys = SURFACE_PAYLOAD_KEYS.get(surface_id, [])
        available = any(key in base_deck and base_deck.get(key) not in ({}, [], "", None) for key in keys)
        out.append(
            compact_surface_catalog_handle({
                "surfaceId": surface_id,
                **definition,
                "status": "openable_compact",
                "defaultOpenPolicy": "open_on_main_ctl_request",
                "available": bool(available),
                "freshnessClass": "available" if available else "missing",
                "payloadOmitted": True,
            })
        )
    for item in me_anna_organ_surface_catalog.catalog_handles(base_deck):
        if isinstance(item, dict):
            out.append(compact_surface_catalog_handle(item))
    return out


def compact_surface_catalog_handle(item: dict[str, Any]) -> dict[str, Any]:
    """Keep AlwaysCore surface entries as handles, not full definitions.

    Full surface definitions remain available through the catalog owner and
    opened payloads. AlwaysCore only needs enough metadata for Main/CTL to
    request a surface without pasting every source ref and boundary string
    into every turn.
    """
    source_refs = item.get("sourceStateRefs") if isinstance(item.get("sourceStateRefs"), list) else []
    handle = {
        "surfaceId": coerce_text(item.get("surfaceId")),
        "title": compact_text(item.get("title"), 80),
        "kind": compact_text(item.get("kind"), 80),
        "status": compact_text(item.get("status"), 40),
        "authority": compact_text(item.get("authority"), 70),
        "openPolicy": compact_text(item.get("defaultOpenPolicy"), 60),
        "available": bool(item.get("available")),
        "freshnessClass": compact_text(item.get("freshnessClass"), 40),
        "sourceRefs": len(source_refs),
        "payloadOmitted": True,
    }
    if handle["surfaceId"] == "source_catalog_surface":
        handle["factHandles"] = [
            "source_catalog:local_truth_refs",
            "source_catalog:p21_current_label",
            "source_catalog:p23_current_label",
            "source_catalog:p24_dreamerv3_candidate",
            "source_catalog:p24_current_label",
            "source_catalog:p25_neural_cfc_candidate",
        ]
    return handle


def compact_visible_transcript_frame(frame: Any) -> dict[str, Any]:
    item = frame if isinstance(frame, dict) else {}
    return {
        "frameId": coerce_text(item.get("frameId")),
        "turnId": coerce_text(item.get("turnId")),
        "speaker": coerce_text(item.get("speaker")),
        "channel": coerce_text(item.get("channel")),
        "createdAt": coerce_text(item.get("createdAt")),
        "messageId": coerce_text(item.get("messageId")),
        "deliveryMessageId": coerce_text(item.get("deliveryMessageId")),
        "visibilityClass": coerce_text(item.get("visibilityClass")),
        "answerFrameKind": coerce_text(item.get("answerFrameKind")),
        "truthStatus": coerce_text(item.get("truthStatus") or item.get("status")),
        "provenanceClass": coerce_text(item.get("provenanceClass")),
        "supersededBy": coerce_text(item.get("supersededBy") or item.get("supersededByFrameId")),
        "retractionReason": coerce_text(item.get("retractionReason")),
        "visibleTextPreview": compact_text(item.get("visibleTextPreview") or item.get("visibleText"), 520),
    }


def compact_visible_transcript_ledger_payload(payload: dict[str, Any], max_frames: int = 12) -> dict[str, Any]:
    ledger = payload.get("visibleTranscriptLedger") if isinstance(payload.get("visibleTranscriptLedger"), dict) else {}
    if not ledger:
        return payload
    frames = ledger.get("frames") if isinstance(ledger.get("frames"), list) else []
    deictic_center = ledger.get("deicticCenter") if isinstance(ledger.get("deicticCenter"), dict) else {}
    compact_ledger = {
        "available": bool(ledger.get("available")),
        "ledgerId": coerce_text(ledger.get("ledgerId")),
        "frameCount": coerce_int(ledger.get("frameCount"), len(frames)),
        "leakedInternalResidueCount": coerce_int(ledger.get("leakedInternalResidueCount"), 0),
        "latestFrameId": coerce_text(ledger.get("latestFrameId")),
        "summary": compact_text(ledger.get("summary"), 900),
        "summaryPreview": compact_text(ledger.get("summaryPreview"), 500),
        "deicticCenter": {
            key: compact_text(value, 180)
            for key, value in deictic_center.items()
            if key in {"currentFrameId", "currentTurnId", "currentSpeaker", "previousOperatorFrameId", "previousMeAnnaFrameId", "latestFrameId"}
        },
        "frames": [compact_visible_transcript_frame(frame) for frame in frames[:max_frames]],
        "omittedRefs": [
            "visible_transcript_ledger:ordinalAnchors",
            "visible_transcript_ledger:deicticAnchor",
            "visible_transcript_ledger:full_frames",
        ],
        "statePath": coerce_text(ledger.get("statePath")),
        "ledgerPath": coerce_text(ledger.get("ledgerPath")),
    }
    return {"visibleTranscriptLedger": compact_ledger}


def compact_opened_legacy_surface_payload(surface_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    if surface_id == "visible_transcript_ledger":
        return compact_visible_transcript_ledger_payload(payload)
    return payload


def core_text(value: Any, max_chars: int = 220) -> str:
    text = compact_text(value, max_chars)
    if text.startswith("[legacy_truncated_context_omitted"):
        return ""
    return text


def compact_core_active_referent(value: Any) -> dict[str, Any]:
    item = value if isinstance(value, dict) else {}
    if not item:
        return {}
    return {
        "summary": core_text(item.get("summary"), 160),
        "referentId": core_text(item.get("referentId"), 120),
        "referentLabel": core_text(item.get("referentLabel"), 120),
        "referentClass": core_text(item.get("referentClass"), 80),
        "referentKind": core_text(item.get("referentKind"), 80),
        "surfaceId": core_text(item.get("surfaceId"), 120),
        "confidence": item.get("confidence") if isinstance(item.get("confidence"), (int, float)) else None,
    }


def compact_core_creative_trace(value: Any) -> dict[str, Any]:
    item = value if isinstance(value, dict) else {}
    associations = []
    for raw in item.get("associations") if isinstance(item.get("associations"), list) else []:
        assoc = raw if isinstance(raw, dict) else {}
        compact_assoc = {
            "from": core_text(assoc.get("from"), 100),
            "to": core_text(assoc.get("to"), 100),
            "basis": core_text(assoc.get("basis"), 140),
        }
        if any(compact_assoc.values()):
            associations.append(compact_assoc)
        if len(associations) >= 2:
            break
    return {
        "traceId": core_text(item.get("traceId"), 120),
        "turnId": core_text(item.get("turnId"), 120),
        "traceMode": core_text(item.get("traceMode"), 80),
        "selectedFrameKind": core_text(item.get("selectedFrameKind"), 80),
        "basisSummary": core_text(item.get("basisSummary"), 140),
        "associations": associations,
        "provenanceClass": core_text(item.get("provenanceClass"), 80),
        "evidenceStatus": core_text(item.get("evidenceStatus"), 80),
    }


def compact_core_creative_traces(value: Any, max_items: int = 1) -> list[dict[str, Any]]:
    traces = value if isinstance(value, list) else []
    out: list[dict[str, Any]] = []
    for raw in traces:
        trace = compact_core_creative_trace(raw)
        if trace.get("traceId") or trace.get("basisSummary") or trace.get("associations"):
            out.append(trace)
        if len(out) >= max_items:
            break
    return out


def build_always_core_deck(base_deck: dict[str, Any]) -> dict[str, Any]:
    root_identity = base_deck.get("rootIdentitySummary") if isinstance(base_deck.get("rootIdentitySummary"), dict) else {}
    root_doctrine = base_deck.get("rootDoctrineSummary") if isinstance(base_deck.get("rootDoctrineSummary"), dict) else {}
    runtime_summary = base_deck.get("currentRuntimeSummary") if isinstance(base_deck.get("currentRuntimeSummary"), dict) else {}
    temporal = base_deck.get("temporalAnchor") if isinstance(base_deck.get("temporalAnchor"), dict) else {}
    return {
        "deckClass": "always_core",
        "schemaVersion": "phase14g.always_core.v2",
        "summaryOnly": True,
        "fullSurfaceHandlesOnly": True,
        "turnId": coerce_text(base_deck.get("turnId")),
        "threadId": coerce_text(base_deck.get("threadId")),
        "sourceChannel": coerce_text(base_deck.get("sourceChannel")),
        "prompt": coerce_text(base_deck.get("prompt")),
        "inventoryId": coerce_text(base_deck.get("inventoryId")),
        "contextInventoryId": coerce_text(base_deck.get("contextInventoryId")),
        "selfObjectGraphId": coerce_text(base_deck.get("selfObjectGraphId")),
        "compactSelfMapId": coerce_text(base_deck.get("compactSelfMapId")),
        "identitySpine": {
            "summary": coerce_text(root_identity.get("summary")),
            "canonicalName": coerce_text(root_identity.get("canonicalName")),
            "coreSelfHandle": coerce_text(root_identity.get("coreSelfHandle")),
            "missionPurpose": coerce_text(root_doctrine.get("missionPurpose")),
            "authorityProfile": coerce_text(runtime_summary.get("authorityProfile")),
        },
        "authorityLaw": {
            "semanticOwner": "main_ctl",
            "foregroundSpeaker": "main",
            "backvoiceAuthority": "advisory_only",
            "graphAuthority": "selection_evidence_only",
            "memoryAuthority": "provenance_evidence_only",
            "truthOwners": {
                "self": "canonical_self_inventory",
                "operatorContext": "current_operator_context_inventory",
                "turnMeaning": "main_ctl",
            },
        },
        "currentTurn": {
            "utteranceTime": coerce_text(temporal.get("utteranceTime")),
            "timezone": coerce_text(temporal.get("timezone")),
            "sourceChannel": coerce_text(base_deck.get("sourceChannel")),
            "contextPackHash": coerce_text(base_deck.get("contextPackHash")),
        },
        "currentHotState": {
            "activeFrontier": core_text(runtime_summary.get("activeFrontier"), 180),
            "foregroundFocus": core_text(runtime_summary.get("foregroundFocus"), 180),
            "activeReferent": compact_core_active_referent(base_deck.get("activeReferent")),
            "recentCreativeBasisTraces": compact_core_creative_traces(base_deck.get("recentCreativeBasisTraces")),
        },
        "surfaceCatalog": build_surface_catalog(base_deck),
        "surfaceBundles": bundle_definitions(),
        "availableEvidenceSources": bounded_evidence_source_handles(base_deck),
        "surfaceOpeningPolicy": {
            "fullTruthNotPastedByDefault": True,
            "exactClaimsRequireOpenedEvidence": True,
            "allowedOpenRequestOwner": "main_ctl",
        },
    }


def normalize_surface_id(value: Any) -> str:
    raw = coerce_text(value)
    if not raw:
        return ""
    definitions = all_surface_definitions()
    return SOURCE_TO_SURFACE.get(raw, raw if raw in definitions else "")


def expand_surface_ids(values: Any) -> list[str]:
    raw_values = values if isinstance(values, list) else [values]
    out: list[str] = []
    for raw in raw_values:
        text = coerce_text(raw)
        expanded = SURFACE_BUNDLES.get(text)
        if expanded:
            for surface_id in expanded:
                normalized = normalize_surface_id(surface_id)
                if normalized and normalized not in out:
                    out.append(normalized)
            continue
        surface_id = normalize_surface_id(text)
        if surface_id and surface_id not in out:
            out.append(surface_id)
    return out


PROTOCOL_DEICTIC_TOOL_SURFACES = {
    "visible_transcript_ledger",
}


def protocol_deictic_surface_ids_from_orientation(orientation: dict[str, Any]) -> list[str]:
    frame = orientation if isinstance(orientation, dict) else {}
    if not frame:
        return []
    has_visible_frame_need = bool(
        [item for item in (frame.get("selectedVisibleFrameRefs") if isinstance(frame.get("selectedVisibleFrameRefs"), list) else []) if coerce_text(item)]
        or [item for item in (frame.get("deicticResolutions") if isinstance(frame.get("deicticResolutions"), list) else []) if isinstance(item, dict)]
    )
    if not has_visible_frame_need:
        return []
    ids: list[str] = []
    for surface_id in expand_surface_ids(frame.get("selectedTools") if isinstance(frame.get("selectedTools"), list) else []):
        if surface_id in PROTOCOL_DEICTIC_TOOL_SURFACES and surface_id not in ids:
            ids.append(surface_id)
    return ids


def surface_ids_from_evidence_plan(evidence_plan: dict[str, Any]) -> list[str]:
    ids: list[str] = []
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    raw_request = plan.get("surfaceOpenRequest") if isinstance(plan.get("surfaceOpenRequest"), dict) else {}
    explicit_surface_request = bool(plan.get("surfaceOpenRequestExplicit")) or (
        isinstance(plan.get("surfaceOpenRequest"), dict) and "surfaceIds" in raw_request
    )
    orientation = plan.get("turnOrientationFrame") if isinstance(plan.get("turnOrientationFrame"), dict) else {}
    requested_ids = expand_surface_ids(raw_request.get("surfaceIds") if isinstance(raw_request.get("surfaceIds"), list) else [])
    requested_ids = prefer_compact_identity_spine_for_plan(evidence_plan, requested_ids)
    for surface_id in requested_ids:
        if surface_id not in ids:
            ids.append(surface_id)
    if not explicit_surface_request:
        for surface_id in expand_surface_ids(orientation.get("selectedTruthSurfaces") if isinstance(orientation.get("selectedTruthSurfaces"), list) else []):
            if surface_id not in ids:
                ids.append(surface_id)
    for surface_id in protocol_deictic_surface_ids_from_orientation(orientation):
        if surface_id not in ids:
            ids.append(surface_id)
    for req in plan.get("evidenceRequests") if isinstance(plan.get("evidenceRequests"), list) else []:
        if not isinstance(req, dict):
            continue
        if explicit_surface_request and bool(req.get("optionalForVisibleAnswer")) and not bool(req.get("requiredForCommit")):
            continue
        for surface_id in expand_surface_ids(req.get("allowedSources") if isinstance(req.get("allowedSources"), list) else []):
            if surface_id not in ids:
                ids.append(surface_id)
    return ids


def plan_prefers_compact_identity_spine(evidence_plan: dict[str, Any]) -> bool:
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    if evidence_requests_explicitly_need_surface(plan, "canonical_self_inventory"):
        return False
    orientation = plan.get("turnOrientationFrame") if isinstance(plan.get("turnOrientationFrame"), dict) else {}
    initial = plan.get("initialUnderstanding") if isinstance(plan.get("initialUnderstanding"), dict) else {}
    labels = {
        coerce_text(orientation.get("orientationClass")),
        coerce_text(orientation.get("answerDisposition")),
    }
    labels.update(coerce_text(item) for item in (initial.get("likelyFamilies") if isinstance(initial.get("likelyFamilies"), list) else []))
    return bool((labels & IDENTITY_SPINE_FAMILIES) or (labels & IDENTITY_SPINE_ORIENTATION_CLASSES))


def prefer_compact_identity_spine_for_plan(evidence_plan: dict[str, Any], surface_ids: list[str]) -> list[str]:
    if "canonical_self_inventory" not in surface_ids or not plan_prefers_compact_identity_spine(evidence_plan):
        return surface_ids
    out: list[str] = []
    for surface_id in surface_ids:
        replacement = "canonical_identity_spine_surface" if surface_id == "canonical_self_inventory" else surface_id
        if replacement not in out:
            out.append(replacement)
    return out


def authority_boundary_surface_required(evidence_plan: dict[str, Any]) -> bool:
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    orientation = plan.get("turnOrientationFrame") if isinstance(plan.get("turnOrientationFrame"), dict) else {}
    orientation_class = coerce_text(orientation.get("orientationClass"))
    answer_disposition = coerce_text(orientation.get("answerDisposition"))
    if orientation_class.startswith("authority_boundary"):
        return True
    if answer_disposition in {"authority_boundary_answer", "internal_notice_explanation"}:
        return True
    return False


def evidence_requests_explicitly_need_surface(evidence_plan: dict[str, Any], surface_id: str) -> bool:
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    target = normalize_surface_id(surface_id)
    if not target:
        return False
    for req in plan.get("evidenceRequests") if isinstance(plan.get("evidenceRequests"), list) else []:
        if not isinstance(req, dict):
            continue
        for raw in req.get("allowedSources") if isinstance(req.get("allowedSources"), list) else []:
            if normalize_surface_id(raw) == target:
                return True
    return False


def source_catalog_local_truth_request_present(evidence_plan: dict[str, Any]) -> bool:
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    for req in plan.get("evidenceRequests") if isinstance(plan.get("evidenceRequests"), list) else []:
        if not isinstance(req, dict):
            continue
        allowed = [normalize_surface_id(item) for item in (req.get("allowedSources") if isinstance(req.get("allowedSources"), list) else [])]
        if "source_catalog_surface" in allowed and req.get("requiredForCommit") is not False:
            return True
    return False


def source_catalog_has_roadmap_fact_handles(base_deck: dict[str, Any] | None) -> bool:
    for handle in build_surface_catalog(base_deck or {}):
        if not isinstance(handle, dict) or coerce_text(handle.get("surfaceId")) != "source_catalog_surface":
            continue
        fact_handles = [coerce_text(item) for item in (handle.get("factHandles") if isinstance(handle.get("factHandles"), list) else [])]
        return {
            "source_catalog:p21_current_label",
            "source_catalog:p25_neural_cfc_candidate",
        }.issubset(set(fact_handles))
    return False


def defer_external_reference_when_local_source_catalog_is_sufficient(
    ids: list[str],
    evidence_plan: dict[str, Any],
    *,
    base_deck: dict[str, Any] | None = None,
) -> tuple[list[str], list[str]]:
    if "source_catalog_surface" not in ids or "external_reference_surface" not in ids:
        return ids, []
    if not source_catalog_local_truth_request_present(evidence_plan):
        return ids, []
    if not source_catalog_has_roadmap_fact_handles(base_deck):
        return ids, []
    out = [surface_id for surface_id in ids if surface_id != "external_reference_surface"]
    return out, ["external_reference_surface"]


def evidence_requests_are_exact_offset_only(evidence_plan: dict[str, Any]) -> bool:
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    raw_requests = plan.get("evidenceRequests")
    requests = [item for item in raw_requests if isinstance(item, dict)] if isinstance(raw_requests, list) else []
    if not requests:
        return False
    exact_aliases = {"visible_transcript_ledger_exact_offset", "visible_transcript_exact_offset", "exact_visible_transcript_offset"}
    saw_exact = False
    for req in requests:
        raw_allowed = req.get("allowedSources")
        raw_sources = [coerce_text(item).lower() for item in raw_allowed if coerce_text(item)] if isinstance(raw_allowed, list) else []
        if not raw_sources:
            return False
        if not all(source in exact_aliases for source in raw_sources):
            return False
        saw_exact = True
    return saw_exact


URL_RE = re.compile(r"https?://[^\s<>'\"\\)\]]+", re.IGNORECASE)


def clean_url(value: Any) -> str:
    return coerce_text(value).rstrip(".,;:!?)]}'\"")


def first_http_url_from_value(value: Any) -> str:
    if isinstance(value, dict):
        for item in value.values():
            found = first_http_url_from_value(item)
            if found:
                return found
        return ""
    if isinstance(value, list):
        for item in value:
            found = first_http_url_from_value(item)
            if found:
                return found
        return ""
    match = URL_RE.search(coerce_text(value))
    return clean_url(match.group(0)) if match else ""


def external_reference_query_from_plan(evidence_plan: dict[str, Any], *, base_deck: dict[str, Any] | None = None) -> str:
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    for req in plan.get("evidenceRequests") if isinstance(plan.get("evidenceRequests"), list) else []:
        if not isinstance(req, dict):
            continue
        allowed = [normalize_surface_id(item) for item in (req.get("allowedSources") if isinstance(req.get("allowedSources"), list) else [])]
        if "external_reference_surface" not in allowed:
            continue
        for key in ("semanticQuery", "query", "intent"):
            text = coerce_text(req.get(key))
            if text:
                return compact_text(text, 260)
    # Planner questions and scope hints are controller bookkeeping, not search
    # terms. If Main/CTL selected the external surface without a dedicated
    # query, use the current visible operator request as the fallback query.
    prompt_query = coerce_text((base_deck or {}).get("prompt") if isinstance(base_deck, dict) else "")
    if prompt_query:
        return compact_text(prompt_query, 360)
    initial = plan.get("initialUnderstanding") if isinstance(plan.get("initialUnderstanding"), dict) else {}
    return compact_text(coerce_text(initial.get("primaryQuestion")) or coerce_text(plan.get("visibleAnswerScopeHint")), 360)


def build_external_reference_open_request(evidence_plan: dict[str, Any], *, base_deck: dict[str, Any] | None = None) -> dict[str, Any]:
    base = base_deck if isinstance(base_deck, dict) else {}
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    query = external_reference_query_from_plan(plan, base_deck=base)
    # URL detection is protocol extraction from the current operator prompt only.
    # The planner object may contain prior visible-frame/deictic text, so scanning
    # the whole plan can accidentally reuse an old URL and skip a required search.
    explicit_url = first_http_url_from_value(base.get("prompt"))
    return {
        "kind": "external_reference_open_request_v1",
        "requireCurrentTurn": True,
        "turnId": coerce_text(base.get("turnId")),
        "sessionKey": coerce_text(base.get("sessionKey") or base.get("threadId")),
        "query": query,
        "url": explicit_url,
        "backend": "auto",
        "toolCallId": f"external-reference:{coerce_text(base.get('turnId')) or coerce_text(plan.get('requestId')) or 'turn'}",
        "source": "main_ctl_surface_open_request",
    }


def build_browser_open_request(evidence_plan: dict[str, Any], *, base_deck: dict[str, Any] | None = None) -> dict[str, Any]:
    base = base_deck if isinstance(base_deck, dict) else {}
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    raw_request = plan.get("surfaceOpenRequest") if isinstance(plan.get("surfaceOpenRequest"), dict) else {}
    browser_request = raw_request.get("browserOpenRequest") if isinstance(raw_request.get("browserOpenRequest"), dict) else {}
    if not browser_request:
        browser_request = plan.get("browserOpenRequest") if isinstance(plan.get("browserOpenRequest"), dict) else {}
    explicit_url = first_http_url_from_value(browser_request.get("url")) or first_http_url_from_value(base.get("prompt"))
    operation = coerce_text(browser_request.get("operation")) or ("inspect_url" if explicit_url else "status")
    include_snapshot = bool(browser_request.get("includeSnapshot")) or bool(explicit_url)
    return {
        "kind": "browser_open_request_v1",
        "turnId": coerce_text(base.get("turnId")),
        "sessionKey": coerce_text(base.get("sessionKey") or base.get("threadId")),
        "profile": coerce_text(browser_request.get("profile")) or "me-anna",
        "operation": operation,
        "url": explicit_url,
        "includeSnapshot": include_snapshot,
        "includeScreenshot": bool(browser_request.get("includeScreenshot")),
        "execute": browser_request.get("execute") is not False,
        "sourceRef": coerce_text(browser_request.get("sourceRef")) or coerce_text(base.get("turnId")) or coerce_text(plan.get("requestId")),
        "timeoutSeconds": max(5, min(180, coerce_int(browser_request.get("timeoutSeconds"), 60))),
        "source": "main_ctl_surface_open_request",
    }


def build_external_action_open_request(evidence_plan: dict[str, Any], *, base_deck: dict[str, Any] | None = None) -> dict[str, Any]:
    base = base_deck if isinstance(base_deck, dict) else {}
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    raw_request = plan.get("surfaceOpenRequest") if isinstance(plan.get("surfaceOpenRequest"), dict) else {}
    action_request = raw_request.get("externalActionOpenRequest") if isinstance(raw_request.get("externalActionOpenRequest"), dict) else {}
    if not action_request:
        action_request = plan.get("externalActionOpenRequest") if isinstance(plan.get("externalActionOpenRequest"), dict) else {}
    return {
        "kind": "external_action_open_request_v1",
        "turnId": coerce_text(base.get("turnId")),
        "sessionKey": coerce_text(base.get("sessionKey") or base.get("threadId")),
        "actionId": coerce_text(action_request.get("actionId")),
        "execute": False,
        "sourceRef": coerce_text(action_request.get("sourceRef")) or coerce_text(base.get("turnId")) or coerce_text(plan.get("requestId")),
        "source": "main_ctl_surface_open_request",
    }


def build_surface_open_request(evidence_plan: dict[str, Any], *, base_deck: dict[str, Any] | None = None) -> dict[str, Any]:
    ids = surface_ids_from_evidence_plan(evidence_plan)
    ids, deferred_surface_ids = defer_external_reference_when_local_source_catalog_is_sufficient(
        ids,
        evidence_plan,
        base_deck=base_deck,
    )
    if authority_boundary_surface_required(evidence_plan):
        if "authority_profiles" not in ids:
            ids.append("authority_profiles")
        if "canonical_self_inventory" in ids and not evidence_requests_explicitly_need_surface(evidence_plan, "canonical_self_inventory"):
            ids = [surface_id for surface_id in ids if surface_id != "canonical_self_inventory"]
        if "current_operator_context_inventory" in ids and not evidence_requests_explicitly_need_surface(evidence_plan, "current_operator_context_inventory"):
            ids = [surface_id for surface_id in ids if surface_id != "current_operator_context_inventory"]
    definitions = all_surface_definitions()
    available_ids = {item["surfaceId"] for item in build_surface_catalog(base_deck or {})}
    valid = [surface_id for surface_id in ids if surface_id in available_ids and (surface_id in SURFACE_DEFINITIONS or me_anna_organ_surface_catalog.is_openable_surface(surface_id))]
    if evidence_requests_are_exact_offset_only(evidence_plan) and "memory_evidence" in valid:
        valid = [surface_id for surface_id in valid if surface_id != "visible_transcript_ledger"]
    invalid = [surface_id for surface_id in ids if surface_id and surface_id not in definitions]
    not_openable = [
        surface_id
        for surface_id in ids
        if surface_id
        and surface_id in definitions
        and surface_id not in SURFACE_DEFINITIONS
        and not me_anna_organ_surface_catalog.is_openable_surface(surface_id)
    ]
    request = {
        "kind": "surface_open_request_v1",
        "semanticOwner": "main_ctl",
        "requestId": coerce_text((evidence_plan or {}).get("requestId")) or "surface-open-main-ctl",
        "surfaceIds": valid,
        "invalidSurfaceIds": invalid,
        "notOpenableSurfaceIds": not_openable,
        "reason": compact_text((evidence_plan or {}).get("visibleAnswerScopeHint"), 240),
        "openedBy": "controller_after_main_ctl_planner",
    }
    if deferred_surface_ids:
        request["deferredSurfaceIds"] = deferred_surface_ids
        request["deferredReason"] = (
            "source_catalog_surface has local roadmap fact handles; external reference may be opened later only if claim validation requires public-source support."
        )
    if "external_reference_surface" in valid:
        request["externalReferenceOpenRequest"] = build_external_reference_open_request(evidence_plan, base_deck=base_deck)
    if "browser_surface" in valid:
        request["browserOpenRequest"] = build_browser_open_request(evidence_plan, base_deck=base_deck)
    if "external_action_surface" in valid:
        request["externalActionOpenRequest"] = build_external_action_open_request(evidence_plan, base_deck=base_deck)
    return request


def open_selected_surfaces(base_deck: dict[str, Any], request: dict[str, Any]) -> dict[str, Any]:
    opened: dict[str, Any] = {}
    opened_meta: list[dict[str, Any]] = []
    invalid: list[str] = []
    not_openable: list[str] = []
    definitions = all_surface_definitions()
    for raw in request.get("surfaceIds") if isinstance(request.get("surfaceIds"), list) else []:
        surface_id = normalize_surface_id(raw)
        if not surface_id or surface_id not in definitions:
            if coerce_text(raw):
                invalid.append(coerce_text(raw))
            continue
        if surface_id in SURFACE_DEFINITIONS:
            payload: dict[str, Any] = {}
            for key in SURFACE_PAYLOAD_KEYS.get(surface_id, []):
                if key in base_deck:
                    payload[key] = base_deck.get(key)
            payload = compact_opened_legacy_surface_payload(surface_id, payload)
        elif me_anna_organ_surface_catalog.is_openable_surface(surface_id):
            payload = me_anna_organ_surface_catalog.open_surface(base_deck, surface_id, request=request) or {}
        else:
            not_openable.append(surface_id)
            continue
        opened[surface_id] = payload
        size = payload_size(payload)
        approx_cap = coerce_int(SURFACE_APPROX_TOKEN_CAPS.get(surface_id), 0) or coerce_int(definitions.get(surface_id, {}).get("tokenCap"), 0)
        authority = coerce_text(definitions.get(surface_id, {}).get("authority"))
        opened_meta.append(
            {
                "surfaceId": surface_id,
                "payloadKeys": list(payload.keys()),
                "size": size,
                "approxTokenCap": approx_cap,
                "budgetClass": "over_surface_cap" if approx_cap and coerce_int(size.get("approxTokens")) > approx_cap else "within_surface_cap",
                "authority": authority,
            }
        )
    raw_invalid = request.get("invalidSurfaceIds") if isinstance(request.get("invalidSurfaceIds"), list) else []
    invalid.extend([coerce_text(item) for item in raw_invalid if coerce_text(item)])
    raw_not_openable = request.get("notOpenableSurfaceIds") if isinstance(request.get("notOpenableSurfaceIds"), list) else []
    not_openable.extend([coerce_text(item) for item in raw_not_openable if coerce_text(item)])
    return {
        "kind": "selected_evidence_deck_v1",
        "semanticOwner": "main_ctl",
        "openedSurfaceIds": [item["surfaceId"] for item in opened_meta],
        "openedSurfaces": opened,
        "openedSurfaceMeta": opened_meta,
        "invalidSurfaceIds": invalid,
        "notOpenableSurfaceIds": sorted(set(item for item in not_openable if item)),
        "surfaceOpenFailures": [f"surface_not_openable_yet:{item}" for item in sorted(set(item for item in not_openable if item))],
    }


def compact_always_core_for_selected_base(always_core_deck: dict[str, Any]) -> dict[str, Any]:
    core = always_core_deck if isinstance(always_core_deck, dict) else {}
    return {
        "deckClass": coerce_text(core.get("deckClass")) or "always_core",
        "schemaVersion": coerce_text(core.get("schemaVersion")),
        "turnId": coerce_text(core.get("turnId")),
        "threadId": coerce_text(core.get("threadId")),
        "sourceChannel": coerce_text(core.get("sourceChannel")),
        "prompt": coerce_text(core.get("prompt")),
        "inventoryId": coerce_text(core.get("inventoryId")),
        "contextInventoryId": coerce_text(core.get("contextInventoryId")),
        "selfObjectGraphId": coerce_text(core.get("selfObjectGraphId")),
        "compactSelfMapId": coerce_text(core.get("compactSelfMapId")),
        "identitySpine": core.get("identitySpine") if isinstance(core.get("identitySpine"), dict) else {},
        "authorityLaw": core.get("authorityLaw") if isinstance(core.get("authorityLaw"), dict) else {},
        "currentTurn": core.get("currentTurn") if isinstance(core.get("currentTurn"), dict) else {},
        "currentHotState": core.get("currentHotState") if isinstance(core.get("currentHotState"), dict) else {},
        "surfaceOpeningPolicy": core.get("surfaceOpeningPolicy") if isinstance(core.get("surfaceOpeningPolicy"), dict) else {},
    }


def compact_turn_orientation_for_selected_base(turn_orientation_frame: dict[str, Any] | None) -> dict[str, Any]:
    frame = turn_orientation_frame if isinstance(turn_orientation_frame, dict) else {}
    if not frame:
        return {}
    return {
        "orientationId": coerce_text(frame.get("orientationId")),
        "turnId": coerce_text(frame.get("turnId")),
        "semanticOwner": coerce_text(frame.get("semanticOwner")) or "main_ctl",
        "speaker": coerce_text(frame.get("speaker")),
        "addressee": coerce_text(frame.get("addressee")),
        "utteranceTime": coerce_text(frame.get("utteranceTime")),
        "orientationClass": coerce_text(frame.get("orientationClass")),
        "answerDisposition": coerce_text(frame.get("answerDisposition")),
        "uncertaintyBoundary": compact_text(frame.get("uncertaintyBoundary"), 320),
        "selectedOrgans": [coerce_text(item) for item in (frame.get("selectedOrgans") if isinstance(frame.get("selectedOrgans"), list) else []) if coerce_text(item)],
        "selectedTools": [coerce_text(item) for item in (frame.get("selectedTools") if isinstance(frame.get("selectedTools"), list) else []) if coerce_text(item)],
        "selectedTruthSurfaces": [coerce_text(item) for item in (frame.get("selectedTruthSurfaces") if isinstance(frame.get("selectedTruthSurfaces"), list) else []) if coerce_text(item)],
        "selectedMemoryQueryCount": len([item for item in (frame.get("selectedMemoryQueries") if isinstance(frame.get("selectedMemoryQueries"), list) else []) if isinstance(item, dict)]),
        "selectedVisibleFrameRefCount": len([item for item in (frame.get("selectedVisibleFrameRefs") if isinstance(frame.get("selectedVisibleFrameRefs"), list) else []) if coerce_text(item)]),
        "deicticResolutionCount": len([item for item in (frame.get("deicticResolutions") if isinstance(frame.get("deicticResolutions"), list) else []) if isinstance(item, dict)]),
        "interpretationFrameSet": frame.get("interpretationFrameSet") if isinstance(frame.get("interpretationFrameSet"), dict) else {},
        "fullOrientationOmitted": True,
        "fullOrientationLocation": "mainCtlShadow.turnOrientationFrame",
    }


def build_selected_base_deck(
    always_core_deck: dict[str, Any],
    selected_evidence_deck: dict[str, Any],
    *,
    turn_orientation_frame: dict[str, Any] | None = None,
    memory_evidence_deck: dict[str, Any] | None = None,
) -> dict[str, Any]:
    selected_meta = [
        item
        for item in (
            selected_evidence_deck.get("openedSurfaceMeta")
            if isinstance(selected_evidence_deck.get("openedSurfaceMeta"), list)
            else []
        )
        if isinstance(item, dict)
    ]
    selected = {
        "deckClass": "selected_surface_base",
        "schemaVersion": "phase14d.selected_base.v1",
        "alwaysCoreDeck": compact_always_core_for_selected_base(always_core_deck),
        "selectedEvidenceDeckMeta": {
            "kind": "selected_evidence_deck_meta_v1",
            "semanticOwner": "main_ctl",
            "openedSurfaceIds": [
                coerce_text(item)
                for item in (
                    selected_evidence_deck.get("openedSurfaceIds")
                    if isinstance(selected_evidence_deck.get("openedSurfaceIds"), list)
                    else []
                )
                if coerce_text(item)
            ],
            "openedSurfaceMeta": selected_meta,
            "invalidSurfaceIds": [
                coerce_text(item)
                for item in (
                    selected_evidence_deck.get("invalidSurfaceIds")
                    if isinstance(selected_evidence_deck.get("invalidSurfaceIds"), list)
                    else []
                )
                if coerce_text(item)
            ],
            "notOpenableSurfaceIds": [
                coerce_text(item)
                for item in (
                    selected_evidence_deck.get("notOpenableSurfaceIds")
                    if isinstance(selected_evidence_deck.get("notOpenableSurfaceIds"), list)
                    else []
                )
                if coerce_text(item)
            ],
            "surfaceOpenFailures": [
                coerce_text(item)
                for item in (
                    selected_evidence_deck.get("surfaceOpenFailures")
                    if isinstance(selected_evidence_deck.get("surfaceOpenFailures"), list)
                    else []
                )
                if coerce_text(item)
            ],
        },
        "turnId": coerce_text(always_core_deck.get("turnId")),
        "threadId": coerce_text(always_core_deck.get("threadId")),
        "sourceChannel": coerce_text(always_core_deck.get("sourceChannel")),
        "prompt": coerce_text(always_core_deck.get("prompt")),
        "inventoryId": coerce_text(always_core_deck.get("inventoryId")),
        "contextInventoryId": coerce_text(always_core_deck.get("contextInventoryId")),
        "selfObjectGraphId": coerce_text(always_core_deck.get("selfObjectGraphId")),
        "rootIdentitySummary": always_core_deck.get("identitySpine") if isinstance(always_core_deck.get("identitySpine"), dict) else {},
        "rootDoctrineSummary": {
            "missionPurpose": coerce_text(((always_core_deck.get("identitySpine") or {}) if isinstance(always_core_deck.get("identitySpine"), dict) else {}).get("missionPurpose"))
        },
        "currentRuntimeSummary": always_core_deck.get("currentHotState") if isinstance(always_core_deck.get("currentHotState"), dict) else {},
        "availableEvidenceSources": always_core_deck.get("availableEvidenceSources") if isinstance(always_core_deck.get("availableEvidenceSources"), list) else [],
        "sourceRoleLaw": {
            "operator_history_claim_requires_source_role": "operator",
            "controller_artifact_excluded_from_default_user_history": True,
            "internal_11d_excluded_from_foreground_history": True,
        },
    }
    for payload in (selected_evidence_deck.get("openedSurfaces") if isinstance(selected_evidence_deck.get("openedSurfaces"), dict) else {}).values():
        if isinstance(payload, dict):
            selected.update(payload)
    if turn_orientation_frame:
        selected["turnOrientationFrame"] = compact_turn_orientation_for_selected_base(turn_orientation_frame)
    if memory_evidence_deck is not None:
        selected["memoryEvidenceDeck"] = memory_evidence_deck
    return selected


def required_surface_ids_for_decision(decision: dict[str, Any]) -> set[str]:
    item = decision if isinstance(decision, dict) else {}
    required: set[str] = set()
    refs: list[str] = []
    for surface_id in expand_surface_ids(item.get("requiredSurfaces") if isinstance(item.get("requiredSurfaces"), list) else []):
        if surface_id:
            required.add(surface_id)
    for key in ("requiredFactsForAnswer", "supportingFacts"):
        values = item.get(key) if isinstance(item.get(key), list) else []
        refs.extend(coerce_text((ref.get("factId") or ref.get("id") or ref.get("ref")) if isinstance(ref, dict) else ref) for ref in values)
    for claim in item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else []:
        if not isinstance(claim, dict):
            continue
        refs.append(coerce_text(claim.get("inventoryFieldRef")))
        refs.extend(coerce_text(ref) for ref in (claim.get("supportingFactIds") if isinstance(claim.get("supportingFactIds"), list) else []))
    source_law = item.get("sourceClaimLaw") if isinstance(item.get("sourceClaimLaw"), dict) else {}
    if source_law.get("historicalVisibleImport") or source_law.get("operatorOriginEvidence"):
        required.add("memory_evidence")
    if coerce_text(item.get("requiredSurfaceClass")) in {"controller_context_and_self", "controller_context_and_controller_self", "current_operator_context", "current_operator_context_truth", "current_operator_truth_surface", "current_operator_relationship"}:
        required.add("current_operator_context_inventory")
    if coerce_text(item.get("requiredSurfaceClass")) in {"visible_transcript_ledger", "visible_transcript", "visible_memory_evidence"}:
        required.add("visible_transcript_ledger")
    if coerce_text(item.get("requiredSurfaceClass")) in {"external_reference_surface", "external_reference", "external_verification"}:
        required.add("external_reference_surface")
    if coerce_text(item.get("requiredSurfaceClass")) in {"browser_surface", "browser", "browser_state", "browser_evidence"}:
        required.add("browser_surface")
    if coerce_text(item.get("requiredSurfaceClass")) in {"external_action_surface", "external_action", "action_receipt", "external_action_receipt"}:
        required.add("external_action_surface")
    if coerce_text(item.get("requiredSurfaceClass")) in {"operator_evolution_contract_surface", "operator_evolution", "operator_evolution_contract", "experiment_contract", "operator_experiment"}:
        required.add("operator_evolution_contract_surface")
    if coerce_text(item.get("requiredSurfaceClass")) in {"context_attention_surface", "context_attention", "context_attention_decision", "memory_sparse_indexer", "memory_depth_selection"}:
        required.add("context_attention_surface")
    if coerce_text(item.get("requiredSurfaceClass")) in {"imaginarium_trace_surface", "imaginarium", "imaginarium_mode", "imaginarium_trace"}:
        required.add("imaginarium_trace_surface")
    if coerce_text(item.get("requiredSurfaceClass")) in {"temporal_prior_surface", "temporal_prior", "temporal_priors", "temporal_prior_compiler", "cfc_temporal_prior_surface", "cfc", "cfc_temporal", "cfc_temporal_prior", "cfc_temporal_priors"}:
        required.add("temporal_prior_surface")
    if coerce_text(item.get("requiredSurfaceClass")) in {"dreamer_lite_rollout_surface", "dreamer_lite", "dreamer_lite_rollout", "world_model_rollout", "world_model_rollout_trace", "world_model_tuple"}:
        required.add("dreamer_lite_rollout_surface")
    if coerce_text(item.get("requiredSurfaceClass")) in {"delivery_receipt_surface", "delivery_receipt", "telegram_delivery_receipt", "direct_deliver_reconcile"}:
        required.add("delivery_receipt_surface")
    if coerce_text(item.get("requiredSurfaceClass")) in {"source_catalog_surface", "source_catalog", "project_roadmap", "project_plan", "phase_ledger", "repo_law", "controller_roadmap_truth"}:
        required.add("source_catalog_surface")
    if coerce_text(item.get("requiredSurfaceClass")) in {"canonical_identity_spine_surface", "canonical_identity_spine", "canonical_name", "identity_spine"}:
        required.add("canonical_identity_spine_surface")
    for ref in refs:
        if not ref:
            continue
        bundle_surfaces = SURFACE_BUNDLES.get(ref)
        if bundle_surfaces:
            required.update(expand_surface_ids(bundle_surfaces))
            continue
        direct_required = me_anna_organ_surface_catalog.surface_required_for_fact_ref(ref)
        if direct_required:
            required.add(direct_required)
        if canonical_ref_supported_by_identity_spine(ref):
            required.add("canonical_identity_spine_surface")
        elif canonical_ref_requires_full_inventory(ref):
            required.add("canonical_self_inventory")
        if ref.startswith("authority_profile:") or ref.startswith("authorityProfile."):
            required.add("authority_profiles")
        if (
            ref.startswith("current_operator_context_inventory")
            or ref.startswith("current_operator_context")
            or ref.startswith("current_operator_relationship")
            or "operatorContext" in ref
            or "pendingCurrent" in ref
            or "activeSummaryCurrent" in ref
            or "runtimePolicySummaryCurrent" in ref
        ):
            required.add("current_operator_context_inventory")
        if "memoryEvidenceDeck" in ref or "visibleTranscript" in ref or "historical_import" in ref:
            required.add("memory_evidence")
        if "selfObjectGraph" in ref or ref.startswith("organ:") or ref.startswith("what:"):
            required.add("self_object_graph")
    if decision_prefers_compact_identity_spine(item, refs) and "canonical_self_inventory" in required:
        required.discard("canonical_self_inventory")
        required.add("canonical_identity_spine_surface")
    return required


def canonical_ref_supported_by_identity_spine(ref: Any) -> bool:
    text = coerce_text(ref)
    if not text:
        return False
    if text.startswith("canonical_identity_spine:"):
        return True
    return text in IDENTITY_SPINE_REFS


def canonical_ref_requires_full_inventory(ref: Any) -> bool:
    text = coerce_text(ref)
    if not text:
        return False
    if text.startswith(BROAD_CANONICAL_REF_PREFIXES):
        return True
    if text.startswith("canonical_self_inventory") or text.startswith("canonicalName") or text.startswith("organInventory"):
        return not canonical_ref_supported_by_identity_spine(text)
    return False


def decision_prefers_compact_identity_spine(decision: dict[str, Any], refs: list[str] | None = None) -> bool:
    item = decision if isinstance(decision, dict) else {}
    family = coerce_text(item.get("semanticFamily") or item.get("family"))
    required_class = coerce_text(item.get("requiredSurfaceClass"))
    frame_binding = item.get("frameBinding") if isinstance(item.get("frameBinding"), dict) else {}
    owner_surface = coerce_text(frame_binding.get("finalAnswerOwnerSurface") or item.get("finalAnswerOwnerSurface"))
    all_refs = [coerce_text(ref) for ref in (refs if isinstance(refs, list) else []) if coerce_text(ref)]
    all_refs.extend(
        coerce_text(item.get("inventoryFieldRef"))
        for item in (item.get("answerClaimLedger") if isinstance(item.get("answerClaimLedger"), list) else [])
        if isinstance(item, dict) and coerce_text(item.get("inventoryFieldRef"))
    )
    if any(canonical_ref_requires_full_inventory(ref) for ref in all_refs):
        return False
    if family in IDENTITY_SPINE_FAMILIES:
        return True
    if required_class == "canonical_self_inventory" and owner_surface in {"", "canonical_self_inventory", "canonical_identity_spine_surface"}:
        return any(canonical_ref_supported_by_identity_spine(ref) for ref in all_refs) or family == "self_name"
    return False


def surface_openability_class(surface_id: str) -> str:
    normalized = normalize_surface_id(surface_id)
    if not normalized:
        return "invalid"
    if normalized in SURFACE_DEFINITIONS:
        return "openable_now"
    definition = me_anna_organ_surface_catalog.surface_definitions().get(normalized)
    if not definition:
        return "invalid"
    status = coerce_text(definition.get("status"))
    policy = coerce_text(definition.get("defaultOpenPolicy"))
    authority = coerce_text(definition.get("authority"))
    if me_anna_organ_surface_catalog.is_openable_surface(normalized):
        return "openable_now"
    if status == "future_requires_approval" or policy == "approval_required" or "approval" in authority:
        return "approval_required"
    return "blocked_not_openable"


def effective_opened_surface_ids(opened_surface_ids: Any) -> set[str]:
    opened = set(expand_surface_ids(opened_surface_ids if isinstance(opened_surface_ids, list) else []))
    # Full canonical inventory is a superset of the compact identity spine. The
    # compact surface never satisfies broad canonical inventory in reverse.
    if "canonical_self_inventory" in opened:
        opened.add("canonical_identity_spine_surface")
    return opened


def classify_surface_need_escalation(
    missing_surface_ids: Any,
    selected_evidence_deck: dict[str, Any] | None = None,
    *,
    no_extra_surface_contract: bool = False,
    allowed_surface_ids: Any = None,
) -> dict[str, Any]:
    attempted = expand_surface_ids(missing_surface_ids if isinstance(missing_surface_ids, list) else [missing_surface_ids])
    allowed = set(expand_surface_ids(allowed_surface_ids if isinstance(allowed_surface_ids, list) else []))
    opened = effective_opened_surface_ids(
        (selected_evidence_deck or {}).get("openedSurfaceIds")
        if isinstance((selected_evidence_deck or {}).get("openedSurfaceIds"), list)
        else []
    )
    out = {
        "kind": "surface_need_escalation_v1",
        "semanticOwner": "main_ctl",
        "attemptedSurfaceIds": attempted,
        "alreadyOpenedSurfaceIds": sorted(opened.intersection(attempted)),
        "acceptedSurfaceIds": [],
        "blockedSurfaceIds": [],
        "approvalRequiredSurfaceIds": [],
        "invalidSurfaceIds": [],
        "forbiddenByNoExtraSurfaceContract": [],
        "reason": "validator_required_supporting_surface",
        "outcome": "none",
    }
    for surface_id in attempted:
        if surface_id in opened:
            continue
        if no_extra_surface_contract:
            out["forbiddenByNoExtraSurfaceContract"].append(surface_id)
            continue
        if allowed and surface_id not in allowed:
            out["forbiddenByNoExtraSurfaceContract"].append(surface_id)
            continue
        cls = surface_openability_class(surface_id)
        if cls == "openable_now":
            out["acceptedSurfaceIds"].append(surface_id)
        elif cls == "approval_required":
            out["approvalRequiredSurfaceIds"].append(surface_id)
        elif cls == "blocked_not_openable":
            out["blockedSurfaceIds"].append(surface_id)
        else:
            out["invalidSurfaceIds"].append(surface_id)
    if out["acceptedSurfaceIds"]:
        out["outcome"] = "retry_with_openable_surfaces"
    elif out["forbiddenByNoExtraSurfaceContract"]:
        out["outcome"] = "blocked_by_no_extra_surface_contract"
    elif out["approvalRequiredSurfaceIds"] or out["blockedSurfaceIds"] or out["invalidSurfaceIds"]:
        out["outcome"] = "blocked_or_unavailable"
    elif out["alreadyOpenedSurfaceIds"]:
        out["outcome"] = "already_opened"
    return out


def planner_explicit_empty_surface_request(evidence_plan: dict[str, Any]) -> bool:
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    if not bool(plan.get("surfaceOpenRequestExplicit")):
        return False
    request = plan.get("surfaceOpenRequest") if isinstance(plan.get("surfaceOpenRequest"), dict) else {}
    requested = expand_surface_ids(request.get("surfaceIds") if isinstance(request.get("surfaceIds"), list) else [])
    return not requested


def build_surface_requirement_reconciliation(
    evidence_plan: dict[str, Any],
    decision: dict[str, Any],
    selected_evidence_deck: dict[str, Any] | None,
    *,
    validation: dict[str, Any] | None = None,
    surface_open_request: dict[str, Any] | None = None,
) -> dict[str, Any]:
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    selected = selected_evidence_deck if isinstance(selected_evidence_deck, dict) else {}
    request = surface_open_request if isinstance(surface_open_request, dict) else {}
    orientation = plan.get("turnOrientationFrame") if isinstance(plan.get("turnOrientationFrame"), dict) else {}
    requested = expand_surface_ids(
        request.get("surfaceIds")
        if isinstance(request.get("surfaceIds"), list)
        else (plan.get("surfaceOpenRequest") or {}).get("surfaceIds")
        if isinstance(plan.get("surfaceOpenRequest"), dict)
        else []
    )
    opened = expand_surface_ids(selected.get("openedSurfaceIds") if isinstance(selected.get("openedSurfaceIds"), list) else [])
    effective_opened = effective_opened_surface_ids(opened)
    required = sorted(required_surface_ids_for_decision(decision))
    missing_required = sorted(surface_id for surface_id in required if surface_id not in effective_opened)
    explicit_empty = planner_explicit_empty_surface_request(plan)
    orientation_ids = expand_surface_ids(orientation.get("selectedTruthSurfaces") if isinstance(orientation.get("selectedTruthSurfaces"), list) else [])
    optional_blocked = sorted(
        surface_id
        for surface_id in orientation_ids
        if explicit_empty and surface_id not in required and surface_id not in requested and surface_id not in effective_opened
    )
    classification = classify_surface_need_escalation(
        missing_required,
        selected,
        no_extra_surface_contract=False,
    )
    conflicts: list[str] = []
    if explicit_empty and missing_required:
        conflicts.append("explicit_no_extra_vs_required_surface")
    if optional_blocked:
        conflicts.append("explicit_no_extra_blocks_optional_orientation_hints")
    outcome = "no_required_surfaces"
    if required and not missing_required:
        outcome = "required_surfaces_already_open"
    elif classification.get("acceptedSurfaceIds"):
        outcome = "retry_with_required_surfaces"
    elif missing_required:
        outcome = "required_surfaces_blocked_or_unavailable"
    return {
        "kind": "surface_requirement_reconciliation_v1",
        "semanticOwner": "main_ctl",
        "requestedSurfaceIds": requested,
        "orientationSelectedSurfaceIds": orientation_ids,
        "requiredSurfaceIds": required,
        "openedSurfaceIds": opened,
        "effectiveOpenedSurfaceIds": sorted(effective_opened),
        "missingRequiredSurfaceIds": missing_required,
        "acceptedSurfaceIds": classification.get("acceptedSurfaceIds", []),
        "blockedSurfaceIds": classification.get("blockedSurfaceIds", []),
        "approvalRequiredSurfaceIds": classification.get("approvalRequiredSurfaceIds", []),
        "invalidSurfaceIds": classification.get("invalidSurfaceIds", []),
        "optionalBlockedByNoExtraSurfaceContract": optional_blocked,
        "conflictClasses": conflicts,
        "priorValidationStatus": coerce_text((validation or {}).get("status")),
        "priorValidationIssues": [
            coerce_text(item)
            for item in ((validation or {}).get("issues") if isinstance((validation or {}).get("issues"), list) else [])
            if coerce_text(item)
        ][:12],
        "outcome": outcome,
        "authority": "evidence_opening_reconciliation_only",
    }


def open_more_validation_issues(decision: dict[str, Any], selected_evidence_deck: dict[str, Any]) -> list[str]:
    opened = effective_opened_surface_ids(
        selected_evidence_deck.get("openedSurfaceIds")
        if isinstance(selected_evidence_deck.get("openedSurfaceIds"), list)
        else []
    )
    required = required_surface_ids_for_decision(decision)
    missing = sorted(surface_id for surface_id in required if surface_id not in opened)
    return [f"open_more_required:{surface_id}" for surface_id in missing]
