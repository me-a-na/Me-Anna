#!/usr/bin/env python3
"""Phase 14d selectable surface opening for Main/CTL turns.

This module does not classify operator language. Main/CTL chooses evidence
through structured requests; this code validates handles and opens matching
controller-owned surfaces.
"""

from __future__ import annotations

from typing import Any
import json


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
            {
                "surfaceId": surface_id,
                **definition,
                "available": bool(available),
                "payloadKeys": keys,
                "openRequestShape": {
                    "surfaceId": surface_id,
                    "reason": "why Main/CTL needs this surface",
                    "maxItems": 12,
                },
            }
        )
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
            "contextPackHash": coerce_text(base_deck.get("contextPackHash")),
        },
        "currentHotState": {
            "activeFrontier": coerce_text(runtime_summary.get("activeFrontier")),
            "foregroundFocus": coerce_text(runtime_summary.get("foregroundFocus")),
            "activeReferent": base_deck.get("activeReferent") if isinstance(base_deck.get("activeReferent"), dict) else {},
        },
        "surfaceCatalog": build_surface_catalog(base_deck),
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
    return SOURCE_TO_SURFACE.get(raw, raw if raw in SURFACE_DEFINITIONS else "")


def surface_ids_from_evidence_plan(evidence_plan: dict[str, Any]) -> list[str]:
    ids: list[str] = []
    plan = evidence_plan if isinstance(evidence_plan, dict) else {}
    raw_request = plan.get("surfaceOpenRequest") if isinstance(plan.get("surfaceOpenRequest"), dict) else {}
    explicit_surface_request = bool(plan.get("surfaceOpenRequestExplicit")) or (
        isinstance(plan.get("surfaceOpenRequest"), dict) and "surfaceIds" in raw_request
    )
    for raw in raw_request.get("surfaceIds") if isinstance(raw_request.get("surfaceIds"), list) else []:
        surface_id = normalize_surface_id(raw)
        if surface_id and surface_id not in ids:
            ids.append(surface_id)
    if not explicit_surface_request:
        orientation = plan.get("turnOrientationFrame") if isinstance(plan.get("turnOrientationFrame"), dict) else {}
        for raw in orientation.get("selectedTruthSurfaces") if isinstance(orientation.get("selectedTruthSurfaces"), list) else []:
            surface_id = normalize_surface_id(raw)
            if surface_id and surface_id not in ids:
                ids.append(surface_id)
    for req in plan.get("evidenceRequests") if isinstance(plan.get("evidenceRequests"), list) else []:
        if not isinstance(req, dict):
            continue
        for raw in req.get("allowedSources") if isinstance(req.get("allowedSources"), list) else []:
            surface_id = normalize_surface_id(raw)
            if surface_id and surface_id not in ids:
                ids.append(surface_id)
    return ids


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


def build_surface_open_request(evidence_plan: dict[str, Any], *, base_deck: dict[str, Any] | None = None) -> dict[str, Any]:
    ids = surface_ids_from_evidence_plan(evidence_plan)
    if authority_boundary_surface_required(evidence_plan):
        if "authority_profiles" not in ids:
            ids.append("authority_profiles")
        if "canonical_self_inventory" in ids and not evidence_requests_explicitly_need_surface(evidence_plan, "canonical_self_inventory"):
            ids = [surface_id for surface_id in ids if surface_id != "canonical_self_inventory"]
        if "current_operator_context_inventory" in ids and not evidence_requests_explicitly_need_surface(evidence_plan, "current_operator_context_inventory"):
            ids = [surface_id for surface_id in ids if surface_id != "current_operator_context_inventory"]
    available_ids = {item["surfaceId"] for item in build_surface_catalog(base_deck or {})}
    valid = [surface_id for surface_id in ids if surface_id in available_ids]
    if evidence_requests_are_exact_offset_only(evidence_plan) and "memory_evidence" in valid:
        valid = [surface_id for surface_id in valid if surface_id != "visible_transcript_ledger"]
    invalid = [surface_id for surface_id in ids if surface_id and surface_id not in available_ids]
    return {
        "kind": "surface_open_request_v1",
        "semanticOwner": "main_ctl",
        "requestId": coerce_text((evidence_plan or {}).get("requestId")) or "surface-open-main-ctl",
        "surfaceIds": valid,
        "invalidSurfaceIds": invalid,
        "reason": compact_text((evidence_plan or {}).get("visibleAnswerScopeHint"), 240),
        "openedBy": "controller_after_main_ctl_planner",
    }


def open_selected_surfaces(base_deck: dict[str, Any], request: dict[str, Any]) -> dict[str, Any]:
    opened: dict[str, Any] = {}
    opened_meta: list[dict[str, Any]] = []
    invalid: list[str] = []
    for raw in request.get("surfaceIds") if isinstance(request.get("surfaceIds"), list) else []:
        surface_id = normalize_surface_id(raw)
        if not surface_id or surface_id not in SURFACE_DEFINITIONS:
            if coerce_text(raw):
                invalid.append(coerce_text(raw))
            continue
        payload: dict[str, Any] = {}
        for key in SURFACE_PAYLOAD_KEYS.get(surface_id, []):
            if key in base_deck:
                payload[key] = base_deck.get(key)
        opened[surface_id] = payload
        size = payload_size(payload)
        approx_cap = coerce_int(SURFACE_APPROX_TOKEN_CAPS.get(surface_id), 0)
        opened_meta.append(
            {
                "surfaceId": surface_id,
                "payloadKeys": list(payload.keys()),
                "size": size,
                "approxTokenCap": approx_cap,
                "budgetClass": "over_surface_cap" if approx_cap and coerce_int(size.get("approxTokens")) > approx_cap else "within_surface_cap",
                "authority": SURFACE_DEFINITIONS[surface_id]["authority"],
            }
        )
    raw_invalid = request.get("invalidSurfaceIds") if isinstance(request.get("invalidSurfaceIds"), list) else []
    invalid.extend([coerce_text(item) for item in raw_invalid if coerce_text(item)])
    return {
        "kind": "selected_evidence_deck_v1",
        "semanticOwner": "main_ctl",
        "openedSurfaceIds": [item["surfaceId"] for item in opened_meta],
        "openedSurfaces": opened,
        "openedSurfaceMeta": opened_meta,
        "invalidSurfaceIds": invalid,
    }


def compact_always_core_for_selected_base(always_core_deck: dict[str, Any]) -> dict[str, Any]:
    core = always_core_deck if isinstance(always_core_deck, dict) else {}
    return {
        "deckClass": coerce_text(core.get("deckClass")) or "always_core",
        "schemaVersion": coerce_text(core.get("schemaVersion")),
        "turnId": coerce_text(core.get("turnId")),
        "threadId": coerce_text(core.get("threadId")),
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
        },
        "turnId": coerce_text(always_core_deck.get("turnId")),
        "threadId": coerce_text(always_core_deck.get("threadId")),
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
    for key in ("requiredSurfaces", "requiredFactsForAnswer", "supportingFacts"):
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
    for ref in refs:
        if not ref:
            continue
        if ref.startswith("canonical_self_inventory") or ref.startswith("canonicalName") or ref.startswith("organInventory"):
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
    return required


def open_more_validation_issues(decision: dict[str, Any], selected_evidence_deck: dict[str, Any]) -> list[str]:
    opened = {
        coerce_text(item)
        for item in (
            selected_evidence_deck.get("openedSurfaceIds")
            if isinstance(selected_evidence_deck.get("openedSurfaceIds"), list)
            else []
        )
        if coerce_text(item)
    }
    required = required_surface_ids_for_decision(decision)
    missing = sorted(surface_id for surface_id in required if surface_id not in opened)
    return [f"open_more_required:{surface_id}" for surface_id in missing]
